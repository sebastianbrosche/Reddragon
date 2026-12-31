"""Tests for the Necromancer branch of Heathen: corpses, minions, lichdom."""

import time

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import necromancer as necro


class NecromancerTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.c = self.char1
        self.c.db.char_class = "Ossuary"
        self.c.db.main_guilds = ["Ossuary"]
        self.c.db.main_guild_levels = {"Ossuary": 20}
        self.c.db.guild_level = 20
        self.c.db.level = 60
        self.c.db.race = "Human"
        self.c.db.sp = 500
        self.c.db.silver = 1000
        self.c.db.necro_minions = []

    def corpse(self, name="goblin", level=5, age=0):
        c = create_object("typeclasses.monsters.Corpse", key="corpse of %s" % name, location=self.c.location)
        c.db.is_corpse = True
        c.db.short_name = name
        c.db.mob_level = level
        c.db.created_at = time.time() - age
        c.db.rise_at = time.time() - age + 120
        return c

    def test_membership_and_race_bars(self):
        self.assertTrue(necro.is_necromancer(self.c))
        elf = self.char2
        elf.db.char_class = "Adventurer"
        elf.db.main_guilds = []
        elf.db.race = "Elf"
        self.assertFalse(necro.is_necromancer(elf))
        self.assertIsNotNone(necro.access_refusal(elf))
        # Heathen branch opens at Heathen guild level 5.
        h = self.char2
        h.db.char_class = "Heathen"
        h.db.main_guilds = ["Heathen"]
        h.db.main_guild_levels = {"Heathen": 4}
        h.db.guild_level = 4
        self.assertFalse(necro.is_necromancer(h))
        h.db.main_guild_levels = {"Heathen": 5}
        h.db.guild_level = 5
        self.assertTrue(necro.is_necromancer(h))
        self.assertEqual(necro.branch_level(h), 1)

    def test_unlock_order_follows_iom(self):
        names = [row[0] for row in necro.UNLOCK_ORDER]
        self.assertEqual(names[:3], ["light", "darkness", "animate dead"])
        self.assertLess(names.index("corpse explosion"), names.index("release undead"))
        self.assertLess(names.index("release undead"), names.index("death rites"))
        self.assertLess(names.index("death rites"), names.index("minion control"))
        self.assertLess(names.index("minion control"), names.index("animate skeletal warrior"))
        self.assertLess(names.index("repair undead"), names.index("mould body"))
        self.assertEqual(names[-1], "lich status")
        # Two at once: corpse explosion shares Necromancer level 6 with spectral push.
        rows = {row[0]: row for row in necro.UNLOCK_ORDER}
        self.assertEqual(rows["corpse explosion"][2], rows["spectral push"][2])
        self.assertEqual(rows["death rites"][2], rows["weapon skill blunt"][2])

    def test_raise_uses_corpse_and_limit(self):
        self.c.db.main_guild_levels = {"Ossuary": 1}
        self.c.db.guild_level = 1
        self.assertIn("no corpse", necro.raise_minion(self.c))
        self.corpse()
        msg = necro.raise_minion(self.c)
        self.assertIn("skeleton", msg)
        self.assertEqual(necro.active_count(self.c), 1)
        self.assertEqual(necro.room_corpses(self.c), [])
        self.corpse()
        self.assertIn("control is full", necro.raise_minion(self.c))
        self.assertEqual(necro.control_limit(self.c), 1)

    def test_locked_type_refused(self):
        self.c.db.level = 10
        self.corpse()
        self.assertIn("abomination", necro.raise_minion(self.c, "abomination").lower())
        self.assertEqual(necro.active_count(self.c), 0)

    def test_concentration_tradeoff(self):
        self.assertEqual(necro.spell_power_mult(self.c), 1.0)
        for _ in range(3):
            self.corpse()
            necro.raise_minion(self.c)
        self.assertEqual(necro.active_count(self.c), 3)
        self.assertAlmostEqual(necro.spell_power_mult(self.c), 1.0 - 0.12)
        necro.store(self.c, "1")
        self.assertEqual(necro.active_count(self.c), 2)

    def test_preserve_and_freshness(self):
        c = self.corpse(age=100)
        self.assertLess(necro.corpse_freshness(c), 0.5)
        msg = necro.preserve(self.c, "")
        self.assertIn("preserving", msg)
        self.assertTrue(necro.is_preserved(c))
        self.assertEqual(necro.corpse_freshness(c), 1.0)

    def test_repair_upgrade_explode(self):
        self.corpse()
        necro.raise_minion(self.c)
        rec = necro.records(self.c)[0]
        obj = necro._find_obj(rec["obj_id"])
        obj.db.hp = 5
        self.corpse("wolf", 8)
        self.assertIn("recovers", necro.repair(self.c, rec["name"]))
        self.assertGreater(int(obj.db.hp), 5)
        before = int(obj.db.max_hp)
        self.corpse("bear", 10)
        self.assertIn("Upgrade 1", necro.upgrade(self.c, rec["name"]))
        self.assertGreater(int(obj.db.max_hp), before)
        mob = create_object("typeclasses.monsters.Monster", key="a cave rat", location=self.c.location)
        mob.db.is_monster = True
        mob.db.hp = 5000
        mob.db.max_hp = 5000
        self.corpse("orc", 9)
        msg = necro.explode(self.c, "")
        self.assertIn("Shards strike", msg)
        self.assertLess(int(mob.db.hp), 5000)

    def test_gear_rules(self):
        self.corpse()
        necro.raise_minion(self.c)
        rec = necro.records(self.c)[0]
        sword = create_object("typeclasses.objects.Object", key="iron sword", location=self.c)
        sword.db.category = "weapon"
        armor = create_object("typeclasses.objects.Object", key="leather vest", location=self.c)
        armor.db.category = "armor"
        armor.db.slot = "chest"
        self.assertIn("only wear weapons", necro.equip(self.c, rec["name"], "leather vest"))
        self.assertIn("give", necro.equip(self.c, rec["name"], "iron sword"))
        obj = necro._find_obj(rec["obj_id"])
        self.assertEqual(sword.location, obj)
        self.assertEqual(necro.gear_bonus(obj)[0], 1)
        necro.release(self.c, rec["name"])
        self.assertEqual(sword.location, self.c)
        self.assertEqual(necro.records(self.c), [])

    def test_fallen_recovery_limit(self):
        self.corpse()
        necro.raise_minion(self.c)
        rec = necro.records(self.c)[0]
        for i in range(necro.RECOVERY_LIMIT):
            obj = necro._find_obj(necro.records(self.c)[0]["obj_id"])
            necro.minion_fell(obj)
            self.assertEqual(necro.records(self.c)[0]["state"], "fallen")
            msg = necro.recover(self.c, rec["name"])
            self.assertIn("knits", msg)
            # clear the cooldown between recoveries
            self.c.attributes.remove("necro_cooldowns")
        obj = necro._find_obj(necro.records(self.c)[0]["obj_id"])
        necro.minion_fell(obj)
        self.assertIn("stays down", necro.recover(self.c, rec["name"]))

    def test_solo_front_minion_takes_hits_party_does_not(self):
        from world import party
        self.corpse()
        necro.raise_minion(self.c)
        mob = create_object("typeclasses.monsters.Monster", key="a cave rat", location=self.c.location)
        mob.db.is_monster = True
        mob.db.hp = 50
        mob.db.dmg_min = 2
        mob.db.dmg_max = 3
        hp = int(self.c.db.hp or 0)
        self.assertTrue(necro.absorb_physical(self.c, mob))
        self.assertEqual(int(self.c.db.hp or 0), hp)
        orig = party.in_party
        party.in_party = lambda ch: True
        try:
            self.assertFalse(necro.absorb_physical(self.c, mob))
        finally:
            party.in_party = orig

    def test_lichdom_gate_and_ritual(self):
        self.c.db.level = 60
        self.assertIn("character level 100", necro.lichdom(self.c))
        self.c.db.level = 100
        self.assertIn("preserved corpse", necro.lichdom(self.c))
        c = self.corpse()
        necro.preserve(self.c, "")
        self.assertIn("begin", necro.lichdom(self.c))
        self.assertAlmostEqual(necro.spell_power_mult(self.c), 0.5)
        self.assertIn("not finished", necro.lichdom(self.c))
        self.c.db.necro_lich_ritual_at = time.time() - necro.LICH_WEAKNESS_SECONDS - 1
        self.assertIn("You are a lich", necro.lichdom(self.c))
        self.assertTrue(necro.is_lich(self.c))
        self.assertGreater(necro.spell_power_mult(self.c), 1.0)

    def test_prose_pools(self):
        for pool in (necro.RAISE_LINES, necro.REPAIR_LINES, necro.UPGRADE_LINES,
                     necro.EXPLODE_LINES, necro.MINION_HIT_LINES, necro.ARCHER_HIT_LINES, necro.WRAITH_HIT_LINES, necro.TANK_LINES,
                     necro.MINION_FALL_LINES):
            self.assertGreaterEqual(len(pool), 20)
            for line in pool:
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)
