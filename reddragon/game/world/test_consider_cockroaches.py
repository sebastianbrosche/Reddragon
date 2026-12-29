import time
from unittest.mock import patch
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.combat import CmdConsider
from world import combat, combat_prose, monsters, corpse_ecosystem as ce
from world import monster_grading, spells, gnosis


class ConsiderCockroachTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.c = self.char1
        self.c.key = "playbot_roach"
        self.room = create_object("typeclasses.rooms.Room", key="Test Cellar")
        self.c.location = self.room
        for o in list(self.c.contents):
            o.delete()
        self.c.db.level = 1
        self.c.db.race = "human"
        combat.ensure_player_stats(self.c)
        self.c.db.hp = self.c.db.max_hp = 60
        self.out = []

    def mob(self, key="a test rat", hp=20, dmg=(1, 3), level=1, room=None):
        m = create_object("typeclasses.monsters.Monster", key=key, location=room or self.room)
        m.db.is_monster = True
        m.db.short_name = key
        m.db.hp = m.db.max_hp = hp
        m.db.level = level
        m.db.dmg_min, m.db.dmg_max = dmg
        m.db.xp_reward = 100
        return m

    def roach(self):
        r = monsters.create_corpse_cockroach(self.room, time.time() + 600)
        r.db.no_corpse = False
        return r

    def run_consider(self, args):
        cmd = CmdConsider()
        cmd.caller = self.c
        cmd.args = args
        cmd.raw_string = args
        cmd.cmdstring = "consider"
        start = len(self.out)
        def cap(text=None, **kw):
            if isinstance(text, tuple):
                text = text[0]
            self.out.append(str(text))
        with patch.object(type(self.c), "msg", side_effect=cap):
            cmd.func()
        return "\n".join(self.out[start:])

    def flat(self, s):
        return " ".join(s.split())

    def tune(self, ratio):
        m = self.mob(hp=10, dmg=(4, 4), level=3)
        m.db.base_level = 10
        m.db.starter_ward = False
        base = combat.fight_estimate(self.c, m)
        # Increase monster HP until the desired ratio is reached.
        m.db.hp = m.db.max_hp = max(1, int(round(10 * base["ratio"] / ratio)))
        return m

    def test_consider_estimates_real_fight(self):
        examples = {}
        weak = self.mob("a tiny mouse", hp=3, dmg=(1, 1))
        examples["weak"] = combat.consider_text(self.c, weak)
        even = self.tune(1.0)
        examples["even"] = combat.consider_text(self.c, even)
        strong = self.tune(0.65)
        examples["strong"] = combat.consider_text(self.c, strong)
        very = self.tune(0.4)
        examples["very strong"] = combat.consider_text(self.c, very)
        deadly = self.mob("a huge dragon", hp=5000, dmg=(100, 120), level=80, room=self.room)
        deadly.db.xp_reward = 300000
        examples["deadly"] = combat.consider_text(self.c, deadly)
        for k, v in examples.items():
            print("EXAMPLE", k, ":", self.flat(v))
        self.assertIn("much weaker", examples["weak"])
        self.assertIn("An even fight", examples["even"])
        self.assertIn("It seems stronger", examples["strong"])
        self.assertIn("much stronger", examples["very strong"])
        self.assertIn("Run.", examples["deadly"])
        self.assertIn("It is level 1. You are level 1.", examples["weak"])
        weak.db.darwin_resist = {"slash": 0.2}
        t = combat.consider_text(self.c, weak)
        self.assertIn("Darwinistic adaptation: resistant to slash (20%)", t)
        self.assertIsNone(weak.db.last_damage_type)

        # Current health changes the verdict even at the same level.
        even.db.hp = 1
        self.assertIn("weaker", combat.consider_text(self.c, even))

    def test_consider_npc_targets(self):
        strong = self.mob("a strong wolf", hp=80, level=5)
        weak = self.mob("a weak rat", hp=10, level=1)
        self.assertIn("weak rat", self.run_consider("npc"))
        self.assertIn("weak rat", self.run_consider("monster"))
        npc = create_object("typeclasses.cityfolk.CityNPC", key="Corin Vale", location=self.room,
                            aliases=["corin"])
        self.assertIn("Corin Vale is a friendly NPC, not a fight.", self.flat(self.run_consider("corin")))
        gn = create_object("typeclasses.objects.Object", key="Gnosis", location=self.room)
        gn.db.is_gnosis = True
        self.assertIn("friendly NPC", self.run_consider("gnosis"))
        strong.delete()
        weak.delete()
        self.assertIn("friendly NPC", self.run_consider("npc"))
        self.assertIn("You see no nobody here.", self.run_consider("nobody"))
        self.assertNotIn("|", self.run_consider("corin"))

    def test_spawns_and_fixed_stats(self):
        rooms = {}
        for spec in monsters.load_roster()["monsters"]:
            if spec.get("fixed_cockroach"):
                r = create_object("typeclasses.rooms.Room", key="Home " + spec["id"])
                if spec.get("home_tag_category"):
                    r.tags.add(spec["home"], category=spec["home_tag_category"])
                else:
                    r.tags.add(spec["home"], category="illium_id")
                    r.db.illium_id = spec["home"]
                rooms[spec["id"]] = r
        scr, slots = monsters.get_slots()
        for mid, r in rooms.items():
            sid = "slot_" + mid
            slots[sid] = {"slot_id": sid, "monster_id": mid, "home_room_key": "",
                          "kill_count": 0, "current_room_key": "", "respawn_at": None,
                          "pending_delay": None, "monster_id_dbref": None, "darwin_resist": {}}
            slots[sid]["home_room_key"] = next(s["home"] for s in monsters.load_roster()["monsters"] if s["id"] == mid)
        monsters._save_slots(scr, slots)
        for mid, r in rooms.items():
            m = monsters.spawn_slot("slot_" + mid)
            self.assertIsNotNone(m, mid)
            self.assertEqual(m.location, r)
            monster_grading.grade_monster(m)
            monster_grading.grade_starter_hp(m, force=True)
            monster_grading.ensure_transition_grade(m)
            self.assertEqual((m.db.hp, m.db.max_hp, m.db.level, m.db.xp_reward), (3, 3, 1, 50))
            self.assertIn("cockroach", m.aliases.all())
            self.assertIn("roach", m.aliases.all())
            self.assertTrue(combat_prose.is_tiny_critter(m))
        mid = next(iter(rooms))
        m = monsters._monster_for_slot("slot_" + mid)
        m.db.hp = 2
        monsters.spawn_slot("slot_" + mid)
        self.assertEqual(m.db.hp, 2)
        nearby = create_object("typeclasses.rooms.Room", key="Nearby cellar")
        rooms[mid].db.area_id = nearby.db.area_id = "test_cockroach_area"
        create_object("typeclasses.exits.Exit", key="east", location=rooms[mid], destination=nearby)
        with patch.object(monsters, "_schedule"):
            monsters.on_monster_death(m)
        again = monsters.do_respawn("slot_" + mid)
        self.assertEqual(again.location, nearby)
        self.assertEqual((again.db.hp, again.db.level, again.db.xp_reward), (3, 1, 50))

        found = 0
        for area in gnosis.NEWBIE_AREAS:
            for rs in area["rooms"]:
                if "scuttling_cockroach" in rs.get("mobs", []):
                    found += 1
                    m = gnosis._spawn_newbie_mob(area["id"], rs["id"], "scuttling_cockroach", self.room)
                    monster_grading.grade_monster(m)
                    gnosis.sync_newbie_mob_stats(m, gnosis.NEWBIE_MOBS["scuttling_cockroach"])
                    self.assertEqual((m.db.hp, m.db.max_hp, m.db.level, m.db.xp_reward), (3, 3, 1, 50))
        self.assertEqual(found, 4)

    def test_stomp_all_attacks(self):
        r = self.roach()
        s = dict(combat.settings(self.c))
        all_lines = (combat_prose.ROACH_STOMP_MISS + combat_prose.ROACH_STOMP_LOW +
                     combat_prose.ROACH_STOMP_HEAVY + combat_prose.ROACH_STOMP_KILL)
        self.assertGreaterEqual(len(all_lines), 20)
        for text in all_lines:
            self.assertNotIn("|", text)
            self.assertNotIn("\u2014", text)
            self.assertNotIn("\u2013", text)
            for line in text.splitlines():
                self.assertLessEqual(len(line), 38, line)

        def capture(text=None, **kw):
            self.out.append(str(text))

        # Give the test roach extra health only to exercise surviving hits.
        r.db.hp = r.db.max_hp = 100
        with patch.object(combat, "player_damage_range", return_value=(1, 2)), \
             patch.object(combat, "player_swing_count", return_value=1):
            for roll in (0.0, 0.12, 0.99, 0.99, 0.99):
                with patch("world.combat.random.random", return_value=roll):
                    lines, _ = combat._player_attacks(self.c, r, s, room_out=[])
                text = "\n".join(lines)
                self.assertTrue("stomp" in text or "boot" in text or "heel" in text or "sole" in text or "stamp" in text, text)
                self.assertNotIn("|", text.replace("|YNew best hit!|n", ""), text)

        self.assertIn("stomp", combat_prose.format_attack_opener(r, player=self.c))
        with patch.object(type(self.c), "msg", side_effect=capture):
            with patch.object(combat, "start_combat"), patch.object(combat, "engage_additional_mob"):
                single = next(k for k, v in spells.SPELLS.items() if v["kind"] == "attack")
                aoe = next(k for k, v in spells.SPELLS.items() if v["kind"] == "aoe")
                spells.ensure_sp(self.c)
                self.c.db.sp = 1000
                spells._cast_single_target(self.c, single, spells.SPELLS[single], "cockroach")
                spells._cast_aoe(self.c, aoe, spells.SPELLS[aoe], "")
                from commands.prestige import _special_strike
                _special_strike(self.c, r, "backstab", 1.0, 0, False)
                from world import blood_bar, bloodmancer
                self.c.ndb.combat_target = r
                with patch.object(blood_bar, "blood_pct", return_value=100):
                    ok, msg = blood_bar.execute_bloodburn(self.c)
                    self.assertTrue(ok, msg)
                self.c.ndb.combat_target = None
                with patch.object(bloodmancer, "_require_bloodmancer", return_value=(True, "")), patch.object(bloodmancer, "_sp_check_and_spend", return_value=(True, "")):
                    for fn in (bloodmancer.hemorrhage, bloodmancer.arterial_lance, bloodmancer.exsanguinate):
                        res = fn(self.c, r)
                        self.assertTrue(res[0], res)
                        self.assertNotIn("|", res[1])
                        self.out.append(res[1])
                    r.db.hp = 100
                    res = bloodmancer.blood_boil(self.c)
                    self.assertTrue(res[0], res)
                    self.out.append(res[1])
        text = "\n".join(self.out)
        print("STOMP OUTPUT:\n" + text)
        self.assertNotIn("You hit ", text)
        self.assertNotIn("backstab", text)

        r.db.hp = 1
        with patch.object(type(self.c), "msg", side_effect=capture):
            before = len(self.out)
            spells._hit(self.c, r, 5, "fire bolt")
        last = "\n".join(self.out[before:])
        print("KILL OUTPUT:\n" + last)
        self.assertTrue(any(k in last for k in combat_prose.ROACH_STOMP_KILL), last)

    def test_corpse_parts_and_eating(self):
        r = self.roach()
        corpse = monsters.drop_corpse(r)
        parts = [o.key for o in corpse.contents]
        self.assertEqual(parts, ["a cockroach shell"])
        self.assertIn("cockroach", corpse.return_appearance(self.c))
        with patch("world.races.can_eat_corpse", return_value=True):
            ok, msg = ce.eat_corpse(self.c, corpse)
        self.assertTrue(ok, msg)
        self.assertIsNone(corpse.pk)

        rat = self.mob()
        corpse2 = monsters.drop_corpse(rat)
        ce.scavenger_feed_tick(force=True)
        self.assertIsNone(corpse2.pk)

    def test_corpse_fates_caps_and_expiry(self):
        def corpse(room=None):
            m = self.mob(room=room)
            c = monsters.drop_corpse(m)
            m.delete()
            return c

        def roaches(room=None):
            room = room or self.room
            return [o for o in room.contents if o.db.corpse_roach_expires_at]

        class Pick:
            def __init__(self, v): self.v = v
            def choice(self, seq):
                assert tuple(seq) == ce.CORPSE_FATES
                return self.v

        c = corpse()
        self.assertEqual(ce.resolve_corpse_fate(c, rng=Pick("rot")), "rot")
        self.assertIsNone(c.pk)
        self.assertEqual(roaches(), [])

        c = corpse()
        ce.resolve_corpse_fate(c, rng=Pick("roaches"))
        self.assertEqual(len(roaches()), 5)
        c = corpse()
        ce.resolve_corpse_fate(c, rng=Pick("roaches"))
        self.assertEqual(len(roaches()), 10)
        c = corpse()
        ce.resolve_corpse_fate(c, rng=Pick("roaches"))
        self.assertEqual(len(roaches()), 10)
        self.assertIsNone(c.pk)

        for r in roaches():
            monster_grading.grade_monster(r)
            self.assertEqual(r.db.hp, 3)
            self.assertTrue(r.db.no_corpse)
        monsters.dedupe_cloud_road_starters()
        self.assertEqual(len(roaches()), 10)

        self.assertEqual(ce.expire_corpse_roaches(time.time() + 590), 0)
        ce.reanimation_tick(time.time() + 601)
        self.assertEqual(len(roaches()), 0)

        c = corpse()
        self.assertEqual(ce.resolve_corpse_fate(c, rng=Pick("undead")), "undead")
        undead = [o for o in self.room.contents if o.db.is_reanimated]
        self.assertEqual(len(undead), 1)

        c = corpse()
        c.db.rise_at = time.time() - 1
        with patch("world.corpse_ecosystem.random.choice", return_value="rot"):
            ce.reanimation_tick(time.time())
        self.assertIsNone(c.pk)

        for flag in ("safe", "undercroft_room", "no_corpse"):
            room = create_object("typeclasses.rooms.Room", key="Excluded " + flag)
            setattr(room.db, flag, True)
            c = corpse(room)
            self.assertIsNone(ce.resolve_corpse_fate(c, rng=Pick("roaches")))
            self.assertEqual(roaches(room), [])
