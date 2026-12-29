import time
from unittest.mock import patch
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import combat, monsters, scuffles as sc
from typeclasses.rooms import format_grouped_characters


class FixedRandom:
    def __init__(self, threshold=0.55):
        self.threshold = threshold
    def random(self):
        return 0.9
    def uniform(self, a, b):
        return self.threshold
    def shuffle(self, x):
        pass
    def choice(self, x):
        return x[0]


class ScuffleTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        sc._active.clear()
        self.c = self.char1
        self.c.key = "playbot_scuffle"
        self.room = create_object("typeclasses.rooms.Room", key="Test Alley")
        self.north = create_object("typeclasses.rooms.Room", key="Test North")
        for a, b, k in ((self.room, self.north, "north"), (self.north, self.room, "south")):
            create_object("typeclasses.exits.Exit", key=k, location=a, destination=b)
        self.c.location = self.room
        self.cat = self.mob("lean alley cat", 20)
        self.rat = self.mob("sewer rat", 20)
        self.messages = []
        self.watched = {self.room.id: (self.room, [self.c])}
        self.rng = FixedRandom()
        self.now = time.time()

        def capture(room, text=None, **kw):
            self.messages.append((room.id, str(text)))
        from typeclasses.rooms import Room
        self.patches = [
            patch.object(sc, "_players", side_effect=lambda: dict(self.watched)),
            patch.object(Room, "msg_contents", autospec=True, side_effect=capture),
        ]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(sc._active.clear)

    def mob(self, key, hp):
        m = create_object("typeclasses.monsters.Monster", key=key, location=self.room)
        m.db.is_monster = True
        m.db.short_name = key
        m.db.hp = m.db.max_hp = hp
        m.db.level = 1
        m.db.dmg_min, m.db.dmg_max = 2, 3
        m.db.xp_reward = 100
        m.db.stationary = True
        m.db.home_room = self.room
        m.db.starter_hp_grade = [1, hp]
        return m

    def begin(self):
        with patch.object(sc, "CHANCE", 1.0):
            return sc.start(self.room, now=self.now, rng=self.rng)

    def finish(self):
        for i in range(1, 4):
            sc.tick(now=self.now + i * 5, rng=self.rng)

    def escape_cooldown(self):
        self.room.attributes.remove("scuffle_cooldowns")

    def test_scuffle_flees_returns_and_remembers(self):
        self.watched = {}
        self.assertFalse(self.begin())
        self.watched = {self.room.id: (self.room, [self.c])}
        self.assertFalse(sc.start(self.room, now=self.now, rng=self.rng))
        self.assertTrue(self.begin())
        self.finish()

        print("SCUFFLE EXAMPLE")
        for rid, msg in self.messages:
            if rid == self.room.id:
                print(msg)
        self.assertEqual(self.rat.location, self.north)
        self.assertEqual(self.cat.location, self.room)
        self.assertGreaterEqual(self.rat.db.hp, 8)
        self.assertLessEqual(self.rat.db.hp, 16)
        origin = [m for r, m in self.messages if r == self.room.id]
        self.assertEqual(len(origin), 4)
        self.assertIn("The rat squeals and bolts north.", origin[-1])
        self.assertTrue(all("|" not in m for _, m in self.messages))

        listing = format_grouped_characters([self.cat, self.rat], self.c, False)
        look = self.rat.return_appearance(self.c)
        print("ROOM EXAMPLE", listing)
        print("LOOK EXAMPLE", look)
        self.assertIn("sewer rat (wounded)", listing)
        self.assertIn("claw marks from a lost scuffle with the cat", " ".join(look.split()))

        # No wandering while away, and no return before five minutes.
        self.rat.db.stationary = False
        self.rat.db.wanders = True
        self.assertFalse(monsters.wander_monster(self.rat, now=self.now + 100, force=True))
        self.rat.db.stationary = True
        self.rat.db.wanders = False
        sc.tick(now=self.now + 120, rng=self.rng)
        self.assertEqual(self.rat.location, self.north)
        healed = int(self.rat.db.hp)
        self.assertGreater(healed, 11)

        self.c.location = self.north
        self.c.ndb.combat_target = self.rat
        sc.tick(now=self.now + 400, rng=self.rng)
        self.assertEqual(self.rat.location, self.north)
        self.assertEqual(int(self.rat.db.hp), healed)
        self.c.ndb.combat_target = None
        sc.tick(now=self.now + 405, rng=self.rng)
        self.assertEqual(self.rat.location, self.room)

        for i in range(1, 30):
            sc.tick(now=self.now + 405 + i * 60, rng=self.rng)
        self.assertEqual(self.rat.db.hp, self.rat.db.max_hp)
        self.assertEqual(sc.condition_word(self.rat), "")
        self.assertEqual(sc.injury_line(self.rat), "")

        self.escape_cooldown()
        self.assertTrue(sc.fought(self.cat, self.rat))
        self.assertFalse(self.begin())

    def test_room_cooldown(self):
        self.mob("pier gull", 20)
        self.assertTrue(self.begin())
        self.finish()
        self.assertFalse(self.begin())
        self.assertFalse(sc._cooldown(self.room).ready("scuffle"))

    def test_thresholds(self):
        import random
        rng = random.Random(4)
        for mx in (5, 8, 12, 16, 20, 35, 100):
            m = self.mob("test rat", mx)
            for _ in range(30):
                hp = sc._final_hp(m, rng.uniform(.4, .8))
                self.assertGreaterEqual(hp / mx, .4)
                self.assertLessEqual(hp / mx, .8)

    def test_player_interrupts_and_wounds(self):
        self.assertTrue(self.begin())
        self.c.ndb.combat_target = self.rat
        sc.tick(now=self.now + 5, rng=self.rng)
        self.assertFalse(sc._active)
        self.assertEqual(self.rat.location, self.room)
        self.c.ndb.combat_target = None
        self.rat.db.hp = 6
        sc.record_player_wound(self.c, self.rat, "slash")
        colored = format_grouped_characters([self.cat, self.rat], self.c, True)
        self.assertTrue(any(line.endswith("|n (badly hurt)") for line in colored))
        self.assertIn("fresh cut from a fight with playbot_scuffle", " ".join(self.rat.return_appearance(self.c).split()))
        self.assertEqual(sc.condition_word(self.cat), "")

    def test_friendly_fire_never_kills(self):
        self.cat.db.dmg_min = self.cat.db.dmg_max = 500
        killed = []
        for _ in range(5):
            sc.swarm_friendly_fire(self.cat, self.rat, 500)
            self.assertGreater(int(self.rat.db.hp), 0)
            self.assertLess(int(self.rat.db.hp), 20)
        self.rat.db.hp = 20
        with patch("world.combat.random.random", side_effect=[0.05, 0.05, 0.05, 0.05] * 5):
            combat._monster_attacks(self.c, self.cat, self._settings(), all_engaged=[self.cat, self.rat], ff_killed=killed)
        self.assertGreater(int(self.rat.db.hp), 0)
        self.assertEqual(killed, [])

        sc.remember(self.cat, self.rat)
        self.rat.db.hp = 20
        with patch("world.combat.random.random", side_effect=[0.05, 0.05, 0.05, 0.05] * 5):
            combat._monster_attacks(self.c, self.cat, self._settings(), all_engaged=[self.cat, self.rat], ff_killed=killed)
        self.assertEqual(int(self.rat.db.hp), 20)

    def _settings(self):
        combat.ensure_player_stats(self.c)
        return combat.settings(self.c)

    def test_no_exit_no_scuffle_and_pets_excluded(self):
        self.cat.db.following_char_id = self.c.id
        self.assertFalse(self.begin())
        self.cat.db.following_char_id = None
        for ex in list(self.room.exits):
            ex.delete()
        self.assertFalse(self.begin())

    def test_connected_players_only(self):
        self.patches[0].stop()
        class S:
            def __init__(self, p): self.p = p
            def get_puppet(self): return self.p
        with patch("evennia.server.sessionhandler.SESSION_HANDLER.get_sessions", return_value=[S(self.c), S(None)]):
            rooms = sc._players()
        self.assertIn(self.room.id, rooms)
