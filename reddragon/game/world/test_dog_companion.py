import time
from unittest.mock import patch
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest
from world import combat, ecosystem, dog_companion as dc, monsters, corpse_ecosystem
from world import achievements, city_quests, reboot_meta


class Rng:
    def __init__(self, value=0.9, interval=3):
        self.value = value
        self.interval = interval
        self.ranges = []

    def randint(self, a, b):
        self.ranges.append((a, b))
        if (a, b) == (3, 8):
            return self.interval
        return a

    def random(self):
        return self.value

    def choice(self, seq):
        return seq[0]


class DogCompanionTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.c = self.char1
        self.c.key = "playbot_dog"
        self.other = self.char2
        self.other.key = "playbot_dog_other"
        self.room = create_object("typeclasses.rooms.Room", key="Test Dog Alley")
        self.north = create_object("typeclasses.rooms.Room", key="Test Dog North")
        for ch in (self.c, self.other):
            ch.location = self.room
            combat.ensure_player_stats(ch)
        self.dog = self.mob("a scruffy street dog", 30)
        self.dog.db.eco_species = "dog"
        self.messages = []
        self.traces = []

    def tearDown(self):
        for ch in (self.c, self.other):
            combat.stop_combat(ch)
        super().tearDown()

    def mob(self, key, hp=30, level=1):
        m = create_object("typeclasses.monsters.Monster", key=key, location=self.room)
        m.db.is_monster = True
        m.db.short_name = key
        m.db.hp = m.db.max_hp = hp
        m.db.level = level
        m.db.dmg_min, m.db.dmg_max = 1, 2
        m.db.xp_reward = 100
        return m

    def feed(self):
        scrap = create_object("typeclasses.objects.Object", key="a bundle of butcher scraps", location=self.c)
        scrap.db.is_food_scrap = True
        return ecosystem.feed_dog(self.c, self.dog)

    def loyal(self):
        self.feed()
        self.feed()

    def fight(self, target):
        self.c.ndb.combat_target = target
        self.c.ndb.engaged_mobs = [target]

    def run_round(self, rng):
        original = dc.combat_assist
        with patch.object(combat, "_player_attacks", return_value=([], 0)), \
             patch.object(combat, "_monster_attacks", return_value=([], 0)), \
             patch.object(dc, "combat_assist", side_effect=lambda ch: original(ch, rng=rng)), \
             patch.object(type(self.c), "msg", autospec=True,
                          side_effect=lambda obj, text=None, **kw: self.messages.append(str(text))), \
             patch("evennia.utils.logger.log_trace", side_effect=lambda *a, **kw: self.traces.append("trace")):
            combat.combat_round(self.c)

    def due(self, rng):
        self.c.ndb.dog_assist_rounds = 1
        return self.run_round(rng)

    def test_two_feeds_and_follow(self):
        goblin = self.mob("goblin")
        self.fight(goblin)
        self.feed()
        self.assertFalse(dc.is_loyal(self.dog, self.c))
        self.due(Rng())
        self.assertEqual(goblin.db.hp, 30)
        self.feed()
        self.assertEqual(self.dog.db.loyal_to, self.c.id)
        self.assertTrue(dc.is_loyal(self.dog, self.c))
        self.c.location = self.north
        ecosystem.on_player_move(self.c, self.room)
        from world import delayed_followers
        self.assertEqual(self.dog.location, self.room)
        delayed_followers.arrive(self.dog.pk)
        self.assertEqual(self.dog.location, self.north)
        self.dog.db.wanders = True
        self.assertFalse(monsters.wander_monster(self.dog, now=time.time() + 1000, force=True))
        self.assertFalse(corpse_ecosystem.aggro_attack(self.dog, self.c))

    def test_mongrel_follows(self):
        self.dog.delete()
        self.dog = self.mob("a scrawny stray mongrel", 30, 2)
        self.dog.db.monster_id = "stray_mongrel"
        self.loyal()
        self.assertIn(self.dog, ecosystem.following_dogs(self.c))
        self.c.location = self.north
        ecosystem.on_player_move(self.c, self.room)
        from world import delayed_followers
        self.assertEqual(self.dog.location, self.room)
        delayed_followers.arrive(self.dog.pk)
        self.assertEqual(self.dog.location, self.north)

    def test_bite_timing_and_damage(self):
        self.loyal()
        goblin = self.mob("goblin", 100, 7)
        self.fight(goblin)
        rng = Rng(interval=3)
        self.run_round(rng)
        self.run_round(rng)
        self.assertEqual(goblin.db.hp, 100)
        player_hp = self.c.db.hp
        self.run_round(rng)
        self.assertEqual(goblin.db.hp, 99)
        self.assertEqual(self.c.db.hp, player_hp)
        self.assertEqual(self.c.ndb.dog_assist_rounds, 3)
        self.assertEqual([r for r in rng.ranges if r == (3, 8)], [(3, 8), (3, 8)])
        dog_lines = [m for m in self.messages if "street dog" in m.lower()]
        self.assertTrue(dog_lines, self.messages)
        self.assertTrue(all("|" not in m for m in dog_lines), dog_lines)
        self.dog.db.level = 10
        self.assertGreater(dc.bite_damage(self.dog, rng), 1)
        self.dog.location = self.north
        self.due(rng)
        self.assertEqual(goblin.db.hp, 99)
        self.assertFalse(self.traces)

    def test_swallow_keeps_xp_and_credit(self):
        self.loyal()
        rat = self.mob("sewer rat", 20)
        rat.db.weight_kg = 1.1
        create_object("typeclasses.objects.Object", key="rat trinket", location=rat)
        self.fight(rat)
        player_hp = self.c.db.hp
        xp = int(self.c.db.xp or 0)
        kills = int(self.c.db.kills or 0)
        self.c.db.quest_bounty_status = "active"
        with patch.object(city_quests, "on_monster_kill", wraps=city_quests.on_monster_kill) as quest, \
             patch.object(achievements, "on_kill", wraps=achievements.on_kill) as ach, \
             patch("commands.wave3_commands.maybe_moon_crystal_drop") as moon, \
             patch.object(monsters, "on_monster_death", wraps=monsters.on_monster_death) as death:
            self.due(Rng(value=0.1))
            self.assertEqual(quest.call_count, 1)
            self.assertEqual(ach.call_count, 1)
            self.assertEqual(death.call_count, 1)
            moon.assert_not_called()
        self.assertFalse(rat.pk)
        self.assertFalse(combat.in_combat(self.c))
        self.assertGreaterEqual(int(self.c.db.xp), xp + 200)
        self.assertEqual(int(self.c.db.kills), kills + 1)
        self.assertTrue(list(self.c.db.reboot_species_kills["species"]))
        self.assertEqual(self.c.db.hp, player_hp)
        self.assertEqual(set(self.room.contents), {self.c, self.other, self.dog})
        from evennia.objects.models import ObjectDB
        self.assertFalse(ObjectDB.objects.filter(db_key="rat trinket").exists())
        self.assertTrue(any("swallows" in m for m in self.messages), self.messages)
        self.assertFalse(self.traces)
        print("SWALLOW OUTPUT:")
        pass

    def test_lethal_bite_and_normal_kill_leave_corpse(self):
        self.loyal()
        goblin = self.mob("goblin", 1, 7)
        self.fight(goblin)
        xp = int(self.c.db.xp or 0)
        self.due(Rng())
        self.assertFalse(goblin.pk)
        self.assertGreater(int(self.c.db.xp), xp)
        self.assertTrue(any(o.db.is_corpse for o in self.room.contents))
        self.assertFalse(self.traces)

    def test_dungeon_swallow(self):
        from world import undercroft
        self.loyal()
        rat = self.mob("dungeon rat", 20)
        self.fight(rat)
        with patch.object(undercroft, "is_dungeon_monster", return_value=True), \
             patch("world.monster_respawn.add") as respawn:
            self.due(Rng(value=0.1))
            self.assertEqual(respawn.call_count, 1)
        self.assertFalse(rat.pk)
        self.assertFalse(any(o.db.is_corpse for o in self.room.contents))
        self.assertFalse(self.traces)

    def test_friendly_players_and_other_owners(self):
        self.loyal()
        for flag in ("is_peaceful", "is_friendly", "is_shopkeeper", "city_guard", "is_quest_npc", "no_attack"):
            npc = self.mob("goblin", 20)
            setattr(npc.db, flag, True)
            self.fight(npc)
            self.due(Rng(value=0.1))
            self.assertEqual(npc.db.hp, 20, flag)
        other_dog = self.mob("another street dog", 20)
        other_dog.db.eco_species = "dog"
        self.fight(other_dog)
        self.due(Rng(value=0.1))
        self.assertEqual(other_dog.db.hp, 20)
        hp = self.other.db.hp
        self.assertFalse(dc.eligible_target(self.c, self.dog, self.other))
        dc_target = self.other
        self.c.ndb.combat_target = dc_target
        self.c.ndb.dog_assist_rounds = 1
        dc.combat_assist(self.c, rng=Rng(value=0.1))
        self.assertEqual(self.other.db.hp, hp)
        self.other.db.is_monster = True
        self.assertFalse(dc.eligible_target(self.c, self.dog, self.other))
        self.other.db.is_monster = False
        rat = self.mob("rat", 20)
        self.other.ndb.combat_target = rat
        self.other.ndb.dog_assist_rounds = 1
        self.assertIsNone(dc.combat_assist(self.other, rng=Rng(value=0.1)))
        self.assertEqual(rat.db.hp, 20)

    def test_pools_and_tiny_rules(self):
        self.assertGreaterEqual(len(set(dc.SWALLOW_LINES)), 20)
        self.assertGreaterEqual(len(set(dc.BITE_LINES)), 20)
        for line in dc.BITE_LINES + dc.SWALLOW_LINES:
            self.assertNotIn("|", line)
            rendered = line.format(d="The street dog", t="the rat", T="The rat", p="")
            self.assertLessEqual(len(rendered), 100, rendered)
        for name in ("sewer rat", "field mouse", "pale moth", "cockroach", "hornet"):
            self.assertTrue(dc.is_swallowable(self.mob(name)), name)
        for name, level in (("goblin", 1), ("pirate", 1), ("giant rat", 2), ("rat", 8), ("wolf", 2)):
            self.assertFalse(dc.is_swallowable(self.mob(name, level=level)), name)
