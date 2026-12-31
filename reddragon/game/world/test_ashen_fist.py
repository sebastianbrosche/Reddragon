"""Tests for Ashen Fist stances, grappling, dagger branch and stun chance."""

import random
import time

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest
from evennia.utils import create

from world import ashen_fist as AF, ashen_fist_prose as PROSE, combat_control, guilds, guild_menu


class AshenFistTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.p = self.char1
        self.p.location = self.room1
        self.p.db.char_class = "Ashen Fist"
        self.p.db.level = 20
        self.p.db.guild_level = 20
        self.p.db.main_guilds = ["Ashen Fist"]
        self.p.db.main_guild_levels = {"Ashen Fist": 20}
        self.p.db.hp = self.p.db.max_hp = 500
        self.p.db.ep = self.p.db.max_ep = 500
        self.mob = self._mob("a goblin guard", "humanoid")

    def _mob(self, key, profile):
        m = create_object("typeclasses.objects.Object", key=key, location=self.room1)
        m.db.is_monster = True
        m.db.level = 5
        m.db.hp = m.db.max_hp = 5000
        m.db.dmg_min, m.db.dmg_max = 2, 4
        m.db.xp_value = 100
        m.db.anatomy_profile = profile
        m.db.short_name = key
        return m


class TestUnlockOrder(AshenFistTest):
    def test_attack_first_dodge_second(self):
        table = dict(guild_menu.guild_abilities("Ashen Fist"))
        self.assertEqual(table["attack"], 1)
        self.assertEqual(table["dodge"], 2)

    def test_shared_root_before_branches(self):
        table = dict(guild_menu.guild_abilities("Ashen Fist"))
        for s in ("unarmed strike", "martial arts", "punch", "flying kick", "tanking"):
            self.assertIn(s, table)
            self.assertLessEqual(table[s], 5, s)
        for s in ("clinch", "hip toss", "body slam", "armbar", "choke", "tiger stance", "dragon stance"):
            self.assertGreater(table[s], 5, s)
        # grappling chain order
        self.assertLessEqual(table["clinch"], table["hip toss"])
        self.assertLessEqual(table["hip toss"], table["body slam"])
        self.assertLessEqual(table["body slam"], table["armbar"])
        self.assertLessEqual(table["armbar"], table["choke"])

    def test_iom_fist_order_kept(self):
        table = dict(guild_menu.guild_abilities("Ashen Fist"))
        # Shared root stays inside levels 1 to 5, before either branch.
        self.assertLessEqual(table["punch"], 5)
        self.assertLessEqual(table["flying kick"], 5)

    def test_dagger_branch(self):
        table = dict(guild_menu.guild_abilities("Nightblade"))
        for s in ("stealth", "stab", "bleed", "backstab", "venom coat"):
            self.assertIn(s, table)
        self.assertEqual(table["attack"], 1)
        self.assertEqual(table["dodge"], 2)
        self.assertLessEqual(table["stab"], table["stealth"])

    def test_existing_skills_not_delayed(self):
        table = dict(guild_menu.guild_abilities("Ashen Fist"))
        old = {"unarmed strike": 3, "flying kick": 3, "focus breath": 4, "tiger claw": 5, "whirlwind": 6,
               "iron palm": 7, "wyrm palm": 10, "shockwave palm": 15, "fists of legend": 20}
        for s, lvl in old.items():
            self.assertLessEqual(table[s], lvl, s)


class TestProse(AshenFistTest):
    def test_pools_have_20_lines(self):
        for move in ("clinch", "hip toss", "body slam", "armbar", "choke", "stance", "counter",
                     "interrupt", "stealth", "stab", "poison"):
            self.assertGreaterEqual(len(PROSE.PROSE[move]), 20, move)
            self.assertEqual(len(set(PROSE.PROSE[move])), len(PROSE.PROSE[move]), move)

    def test_no_dashes(self):
        for pool in PROSE.PROSE.values():
            for line in pool:
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)


class TestGrappling(AshenFistTest):
    def test_clinch_then_takedown(self):
        AF.do_clinch(self.p, self.mob)
        self.assertTrue(AF.clinched_by(self.mob, self.p))
        before = self.mob.db.hp
        AF.do_hip_toss(self.p, self.mob)
        self.assertLess(self.mob.db.hp, before)
        self.assertTrue(AF.is_down(self.mob))
        res = AF.on_mob_turn(self.mob)
        self.assertTrue(res["blocked"])

    def test_takedown_needs_clinch(self):
        out = AF.do_body_slam(self.p, self.mob)
        self.assertIn("clinch", " ".join(out))
        self.assertFalse(AF.is_down(self.mob))

    def test_submission_needs_clinch_or_down(self):
        out = AF.do_armbar(self.p, self.mob)
        self.assertIn("needs a clinch or knockdown", " ".join(out))
        AF.do_clinch(self.p, self.mob)
        AF.do_armbar(self.p, self.mob)
        self.assertEqual(AF.broken_arm_mult(self.mob), 0.5)

    def test_choke_unconscious_and_wake_on_hit(self):
        AF.do_clinch(self.p, self.mob)
        AF.do_body_slam(self.p, self.mob)
        AF.do_choke(self.p, self.mob)
        self.assertTrue(AF.is_unconscious(self.mob))
        AF._hit(self.p, self.mob, 1.0)
        self.assertFalse(AF.is_unconscious(self.mob))

    def test_only_humanoids(self):
        wolf = self._mob("a grey wolf", "quadruped")
        out = AF.do_clinch(self.p, wolf)
        self.assertIn("humanoid", " ".join(out))
        self.assertFalse(AF.clinched_by(wolf, self.p))
        slime = self._mob("a green slime", "amorphous")
        self.assertFalse(AF.grapple_ok(slime)[0])

    def test_bosses_resist(self):
        self.mob.db.xp_value = 20_000_000
        self.assertGreater(AF.boss_resist(self.mob), 0.5)

    def test_moves_cost_endurance(self):
        self.p.db.ep = 0
        AF.do_clinch(self.p, self.mob)
        self.assertFalse(AF.clinched_by(self.mob, self.p))


class TestStances(AshenFistTest):
    def test_stance_sets_buff(self):
        AF.do_stance(self.p, "tiger")
        self.assertEqual(AF.current_stance(self.p), "tiger")
        AF.do_stance(self.p, "crane")
        self.assertEqual(AF.current_stance(self.p), "crane")
        AF.do_stance(self.p, "none")
        self.assertIsNone(AF.current_stance(self.p))

    def test_stance_tradeoffs(self):
        self.assertGreater(AF.STANCES["tiger"]["damage"], 1.0)
        self.assertLess(AF.STANCES["toad"]["taken"], 1.0)
        self.assertGreater(AF.STANCES["crane"]["dodge"], 0.0)
        self.assertGreater(AF.STANCES["snake"]["crit"], 0.0)
        self.assertGreater(AF.STANCES["dragon"]["interrupt"], 0.0)


class TestDagger(AshenFistTest):
    def test_repeated_stabs_bleed(self):
        self.p.db.char_class = "Nightblade"
        self.p.db.main_guilds = ["Nightblade"]
        self.p.db.main_guild_levels = {"Nightblade": 20}
        dagger = create_object("typeclasses.objects.Object", key="a dagger", location=self.p)
        dagger.db.wielded = True
        AF.do_stab(self.p, self.mob)
        self.assertFalse(int(getattr(self.mob.ndb, "ashen_bleed_rounds", 0) or 0))
        AF.do_stab(self.p, self.mob)
        self.assertGreater(int(self.mob.ndb.ashen_bleed_rounds or 0), 0)
        before = self.mob.db.hp
        AF.on_mob_turn(self.mob)
        self.assertLess(self.mob.db.hp, before)

    def test_stealth(self):
        self.p.db.char_class = "Nightblade"
        self.p.db.main_guilds = ["Nightblade"]
        self.p.db.main_guild_levels = {"Nightblade": 20}
        AF.do_stealth(self.p)
        self.assertTrue(AF.is_hidden(self.p))


class TestStunPercent(AshenFistTest):
    def test_crit_stun_is_percentage(self):
        self.p.db.char_class = "Ashen Fist"
        c = combat_control.compute_stun_chance(self.p, self.mob, is_crit=True)
        self.assertLess(c, 1.0)
        n = combat_control.compute_stun_chance(self.p, self.mob, is_crit=False)
        self.assertGreater(c, n)

    def test_ashen_fist_stuns_more(self):
        self.p.db.char_class = "Ashen Fist"
        a = combat_control.compute_stun_chance(self.p, self.mob, is_crit=True)
        self.p.db.char_class = "Adventurer"
        b = combat_control.compute_stun_chance(self.p, self.mob, is_crit=True)
        self.assertGreater(a, b)
