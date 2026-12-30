"""
Focused tests for the six-stat and body-size engine, the nerfed organ
plucking eat corpse, and the 25 second passive regen tick with reporting.
"""

import random
import re
import time

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.corpse import CmdEatCorpse
from commands.equipment import CmdInventory
from world import combat, corpse_ecosystem as eco, monsters, races, spells, stat_engine as SE

ANSI = re.compile(r"\|[^\|]")


def plain(text):
    return ANSI.sub("", str(text))


def visible_len(line):
    return len(plain(line))


class StatBase(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.room2 = create_object("typeclasses.rooms.Room", key="Stat Test Yard")
        self.hero = create_object("typeclasses.characters.Character", key="StatHero", location=self.room2)
        combat.ensure_player_stats(self.hero)
        spells.ensure_sp(self.hero)
        self.msgs = []
        self.hero.msg = lambda text=None, **kw: self.msgs.append(text[0] if isinstance(text, tuple) else text)

    def set_stats(self, race, **stats):
        self.hero.db.race = race
        base = {s: 10 for s in races.STATS}
        base.update(stats)
        self.hero.db.stats = base


class TestCarryCapacity(StatBase):
    def test_giant_carries_vastly_more_than_mind_flayer_or_hobbit(self):
        giant = SE.carry_capacity_kg("Giant")
        flayer = SE.carry_capacity_kg("Mindflayer")
        hobbit = SE.carry_capacity_kg("Hobbit")
        faerie = SE.carry_capacity_kg("Faerie")
        self.assertEqual(SE.body_size("Giant"), "Huge")
        self.assertEqual(SE.body_size("Mindflayer"), "Medium")
        self.assertEqual(SE.body_size("Hobbit"), "Small")
        self.assertEqual(SE.body_size("Faerie"), "Tiny")
        self.assertGreater(giant, flayer * 4)
        self.assertGreater(giant, hobbit * 4)
        self.assertGreater(flayer, faerie)
        # Medium STR 10 baseline is about 68 kg.
        self.assertAlmostEqual(SE.carry_capacity_kg("Human"), 68.0, places=1)

    def test_every_race_has_a_size(self):
        for key in races.RACES:
            self.assertIn(SE.body_size(key), SE.SIZE_MULTIPLIER, key)

    def test_inventory_and_score_show_kg_within_36_columns(self):
        self.set_stats("Giant", STR=14)
        self.hero.db.age_days = 30.0
        self.hero.db.level = 30
        item = create_object("typeclasses.items.GameItem", key="iron ingot", location=self.hero)
        item.db.weight = 3.5
        from commands.equipment import inventory_text

        inv = plain(inventory_text(self.hero))
        self.assertIn("kg", inv)
        self.assertIn("/380.8 kg", inv)
        for line in inv.splitlines():
            self.assertLessEqual(len(line), 36, line)
        self.hero.db.screen_width = 36
        score = plain(combat.score_text(self.hero))
        self.assertRegex(score, r"Weight\s+:\s+[\d.]+ kg")
        self.assertIn("kg", score)
        sheet = plain(races.format_stats(self.hero))
        self.assertIn("Size: Huge", sheet)
        for line in sheet.splitlines():
            self.assertLessEqual(len(line), 38, line)

    def test_get_refuses_over_capacity(self):
        from commands.equipment import CmdGet

        self.set_stats("Faerie", STR=7)
        cap = SE.carry_capacity_kg(self.hero)
        rock = create_object("typeclasses.items.GameItem", key="millstone", location=self.room2)
        rock.db.weight = cap + 10
        cmd = CmdGet()
        cmd.caller = self.hero
        cmd.args = "millstone"
        cmd.cmdstring = "get"
        cmd.func()
        self.assertEqual(rock.location, self.room2)
        self.assertTrue(any("too heavy" in plain(m).lower() for m in self.msgs), self.msgs)


class TestCombatStats(StatBase):
    def test_str_scales_melee_damage(self):
        self.set_stats("Human", STR=10)
        low_a, high_a = combat.player_damage_range(self.hero)
        self.set_stats("Human", STR=16)
        low_b, high_b = combat.player_damage_range(self.hero)
        self.set_stats("Human", STR=6)
        low_c, high_c = combat.player_damage_range(self.hero)
        self.assertGreater(low_b, low_a)
        self.assertGreater(high_b, high_a)
        self.assertLess(high_c, high_a)
        self.assertGreaterEqual(low_c, 1)

    def test_dex_scales_dodge(self):
        self.set_stats("Human", DEX=8)
        low = SE.dodge_chance(self.hero)
        self.set_stats("Human", DEX=10)
        mid = SE.dodge_chance(self.hero)
        self.set_stats("Human", DEX=18)
        high = SE.dodge_chance(self.hero)
        self.assertAlmostEqual(mid, 0.28)
        self.assertLess(low, mid)
        self.assertGreater(high, mid)

    def test_finesse_uses_dex(self):
        self.set_stats("Hobbit", STR=8, DEX=16)
        dagger = create_object("typeclasses.objects.Object", key="sharp dagger", location=self.hero)
        dagger.db.wielded = True
        self.assertEqual(SE.weapon_style(self.hero), "finesse")
        self.assertEqual(SE.melee_damage_bonus(self.hero), 3)


class TestMindAndRegen(StatBase):
    def test_wis_drives_max_sp_bonus(self):
        self.assertEqual(races.sp_bonus({"WIS": 14, "INT": 6}), 8)
        self.assertEqual(races.sp_bonus({"WIS": 6, "INT": 18}), -8)

    def test_wis_and_int_spell_scaling(self):
        self.assertEqual(SE.spell_school_stat("sunlit mend"), "WIS")
        self.assertEqual(SE.spell_school_stat("earthen touch"), "WIS")
        self.assertEqual(SE.spell_school_stat("fire wave"), "INT")
        self.assertEqual(SE.spell_school_stat("mind lance"), "INT")
        self.assertEqual(SE.spell_school_stat("blood boil"), "INT")
        self.set_stats("Elf", WIS=18, INT=8)
        self.assertGreater(SE.spell_multiplier(self.hero, "sunlit mend"), 1.0)
        self.assertLess(SE.spell_multiplier(self.hero, "fire wave"), 1.0)
        self.set_stats("Mindflayer", WIS=8, INT=18)
        self.assertLess(SE.spell_multiplier(self.hero, "sunlit mend"), 1.0)
        self.assertGreater(SE.spell_multiplier(self.hero, "fire wave"), 1.0)
        random.seed(3)
        self.set_stats("Human", INT=10)
        base = spells._scaled(self.hero, 100, "fire wave")
        self.set_stats("Human", INT=18)
        smart = spells._scaled(self.hero, 100, "fire wave")
        self.assertGreater(smart, base)

    def test_int_training_efficiency_and_cha_prices(self):
        self.set_stats("Human", INT=18, CHA=16)
        self.assertLess(SE.training_cost(self.hero, 100), 100)
        self.assertLess(SE.buy_price(self.hero, 100), 100)
        self.assertGreater(SE.sell_price(self.hero, 100), 100)
        self.set_stats("Human", INT=6, CHA=6)
        self.assertGreater(SE.training_cost(self.hero, 100), 100)
        self.assertGreater(SE.buy_price(self.hero, 100), 100)

    def test_con_scales_hp_regen_and_wis_scales_sp_regen(self):
        self.hero.db.max_hp = 90
        self.hero.db.max_sp = 40
        self.set_stats("Human", CON=8, WIS=8)
        hp_low, sp_low = SE.hp_regen_amount(self.hero), SE.sp_regen_amount(self.hero)
        self.set_stats("Human", CON=16, WIS=16)
        self.assertGreater(SE.hp_regen_amount(self.hero), hp_low)
        self.assertGreater(SE.sp_regen_amount(self.hero), sp_low)

    def test_regen_tick_cadence_25s_and_reporting(self):
        self.assertGreaterEqual(combat.REGEN_TICK_SECONDS, 20)
        self.assertLessEqual(combat.REGEN_TICK_SECONDS, 30)
        self.hero.db.account = self.hero.db.account  # keep attribute access harmless
        self.set_stats("Human", CON=10, WIS=10)
        self.hero.db.max_hp = 90
        self.hero.db.hp = 50
        self.hero.db.max_sp = 40
        self.hero.db.sp = 20
        orig = combat.ObjectDB_players
        combat.ObjectDB_players = lambda: [self.hero]
        try:
            t0 = 1000000.0
            combat._LAST_REGEN["at"] = None
            combat.regen_tick(now=t0)
            hp1, sp1 = int(self.hero.db.hp), int(self.hero.db.sp)
            self.assertGreater(hp1, 50)
            self.assertGreater(sp1, 20)
            self.assertEqual(len(self.msgs), 1)
            line = plain(self.msgs[0])
            self.assertIn("+", line)
            self.assertIn("HP", line)
            self.assertIn("SP", line)
            self.assertLessEqual(len(line), 36, line)
            # 10 seconds later: no tick.
            combat.regen_tick(now=t0 + 10)
            self.assertEqual(int(self.hero.db.hp), hp1)
            self.assertEqual(len(self.msgs), 1)
            # 25 seconds later: next tick.
            combat.regen_tick(now=t0 + 25)
            self.assertGreater(int(self.hero.db.hp), hp1)
            self.assertEqual(len(self.msgs), 2)
            # Full pools stay quiet.
            self.hero.db.hp = 90
            self.hero.db.sp = 40
            combat.regen_tick(now=t0 + 50)
            self.assertEqual(len(self.msgs), 2)
        finally:
            combat.ObjectDB_players = orig


    def test_pass3_int_wis_baseline_troll_and_elf(self):
        self.set_stats("Human", INT=10, WIS=10)
        self.assertAlmostEqual(SE.spell_multiplier(self.hero, "fire wave"), 1.00)
        self.assertAlmostEqual(SE.spell_multiplier(self.hero, "sunlit mend"), 1.00)
        self.assertAlmostEqual(SE.sp_pool_multiplier(self.hero), 1.00)
        self.assertAlmostEqual(SE.sp_regen_multiplier(self.hero), 1.00)
        self.assertEqual(SE.max_sp(self.hero, 218), 218)

        self.set_stats("Troll", INT=6, WIS=6)
        self.assertAlmostEqual(SE.spell_multiplier(self.hero, "fire wave"), 0.72)
        self.assertAlmostEqual(SE.sp_pool_multiplier(self.hero), 0.68)
        self.assertAlmostEqual(SE.sp_regen_multiplier(self.hero), 0.66)
        self.assertEqual(SE.max_sp(self.hero, 218), 148)

        self.set_stats("Elf", INT=10, WIS=13)
        self.assertAlmostEqual(SE.spell_multiplier(self.hero, "sunlit mend"), 1.21)
        self.assertAlmostEqual(SE.spell_multiplier(self.hero, "fire wave"), 1.00)
        self.assertAlmostEqual(SE.sp_pool_multiplier(self.hero), 1.15)
        self.assertAlmostEqual(SE.sp_regen_multiplier(self.hero), 1.18)
        self.assertEqual(SE.max_sp(self.hero, 218), 251)


class TestEatCorpseNerf(StatBase):
    def _corpse(self, level=1, key="goblin corpse"):
        mon = create_object("typeclasses.monsters.Monster", key=key.replace(" corpse", ""), location=self.room2)
        mon.db.level = level
        corpse = monsters.drop_corpse(mon)
        corpse.db.mob_level = level
        return corpse

    def test_level_one_heal_is_small(self):
        self.hero.db.race = "Troll"
        self.hero.db.level = 1
        self.hero.db.max_hp = 90
        self.hero.db.hp = 40
        corpse = self._corpse(1)
        ok, msg = eco.eat_corpse(self.hero, corpse)
        self.assertTrue(ok)
        gain = int(self.hero.db.hp) - 40
        self.assertGreaterEqual(gain, 5)
        self.assertLessEqual(gain, 10)
        self.assertIn("devour", msg.lower())

    def test_high_level_corpse_never_full_heals(self):
        self.hero.db.race = "Troll"
        self.hero.db.level = 30
        self.hero.db.max_hp = 400
        self.hero.db.hp = 100
        corpse = self._corpse(40)
        eco.eat_corpse(self.hero, corpse)
        self.assertLessEqual(int(self.hero.db.hp) - 100, 14)

    def test_organ_and_snark_variety_and_corpse_removed(self):
        self.assertGreaterEqual(len(eco.ORGAN_COMMENTS), 20)
        self.assertGreaterEqual(len(eco.ORGANS), 10)
        for c in eco.ORGAN_COMMENTS:
            self.assertNotIn(chr(0x2014), c)
            self.assertNotIn(chr(0x2013), c)
            self.assertNotIn("whole", c)
        self.hero.db.race = "Goblin"
        seen_comments = set()
        seen_organs = set()
        rng = random.Random(7)
        for i in range(60):
            self.hero.db.hp = 10
            corpse = self._corpse(2, "kobold corpse")
            ok, msg = eco.eat_corpse(self.hero, corpse, rng=rng)
            self.assertTrue(ok)
            first = plain(msg).splitlines()[0]
            seen_comments.add(first)
            for organ in eco.ORGANS:
                if organ in plain(msg):
                    seen_organs.add(organ)
            self.assertFalse(any(getattr(o.db, "is_corpse", False) for o in self.room2.contents))
        self.assertGreaterEqual(len(seen_comments), 15)
        self.assertGreaterEqual(len(seen_organs), 6)

    def test_human_still_refused(self):
        self.hero.db.race = "Human"
        corpse = self._corpse(1)
        ok, msg = eco.eat_corpse(self.hero, corpse)
        self.assertFalse(ok)
        self.assertEqual(corpse.location, self.room2)
