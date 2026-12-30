"""
Tests for HOLM 200-level guild trees, 1B / 10B XP scale, Apex Sorcerer, and Over-100% Mastery.
"""

import os
from types import SimpleNamespace
from unittest import TestCase

from world import guild_trees_200 as g200


def _fake_char(sub_levels=None, main_levels=None, tree_order=None, task_points=0, skill_caps=None):
    db = SimpleNamespace(
        sub_guild_levels=dict(sub_levels or {}),
        main_guild_levels=dict(main_levels or {}),
        tree_order=list(tree_order or []),
        task_points=int(task_points),
        skill_caps=dict(skill_caps or {}),
    )
    return SimpleNamespace(db=db)


def _max_tree_levels(tree_key):
    """Return a dict of {guild_key: level_cap} that maxes a complete valid path in tree_key."""
    tk = g200.resolve_tree_key(tree_key)
    tdata = g200.TREES_200[tk]
    out = {}
    excluded = set()
    for gk in tdata["guilds"]:
        if gk in excluded:
            continue
        out[gk] = int(g200.GUILDS_200[gk]["level_cap"])
        for ex in g200.GUILDS_200[gk].get("excludes") or []:
            excluded.add(ex)
    return out


class TestGuildTrees200(TestCase):
    def test_all_trees_and_guilds_valid(self):
        main_trees = [k for k, v in g200.TREES_200.items() if v["is_main_tree"]]
        self.assertGreaterEqual(len(main_trees), 16)
        self.assertIn("utility", g200.TREES_200)
        self.assertIn("omega_sorcerer", g200.TREES_200)
        self.assertGreaterEqual(len(g200.GUILDS_200), 140)

        # Verify HOLM aliases resolve cleanly
        self.assertEqual(g200.resolve_tree_key("Ironbound"), "warrior")
        self.assertEqual(g200.resolve_tree_key("Arcane Evoker"), "evoker")
        self.assertEqual(g200.resolve_tree_key("Stormbinder"), "elemental")
        self.assertEqual(g200.resolve_tree_key("Paladin"), "paladin")
        self.assertEqual(g200.resolve_tree_key("Cosmologist"), "cosmologist")
        self.assertEqual(g200.resolve_guild_key("Champion of the Crown"), "champion_of_the_crown")
        self.assertEqual(g200.resolve_guild_key("Master Enchanter"), "master_enchanter")
        self.assertEqual(g200.resolve_guild_key("Master Navigators"), "master_navigators")

        # Every guild referenced by a tree exists and has valid level_cap >= 1
        for tk, tdata in g200.TREES_200.items():
            for gk in tdata["guilds"]:
                self.assertIn(gk, g200.GUILDS_200, "Missing guild %s in tree %s" % (gk, tk))
                self.assertGreaterEqual(g200.GUILDS_200[gk]["level_cap"], 1)

    def test_l1_to_l20_cumulative_xp_matches_canonical(self):
        tot = g200.guild_total_level_xp("warrior", tree_slot=1)
        self.assertEqual(tot, 386_158)
        self.assertAlmostEqual(tot, 386_149, delta=20)
        # Slot 2 is exact 10x
        self.assertEqual(g200.guild_total_level_xp("warrior", tree_slot=2), tot * 10)

    def test_first_tree_1b_and_second_tree_10b(self):
        # Champion of the Crown (Warrior / Ironbound) benchmark: ~1B slot 1, ~10B slot 2
        w1 = g200.tree_total_xp("warrior", tree_slot=1)
        w2 = g200.tree_total_xp("warrior", tree_slot=2)
        self.assertGreaterEqual(w1["total_xp"], 950_000_000)
        self.assertLessEqual(w1["total_xp"], 1_050_000_000)
        self.assertEqual(w2["total_xp"], w1["total_xp"] * 10)
        self.assertGreaterEqual(w2["total_xp"], 9_500_000_000)
        self.assertLessEqual(w2["total_xp"], 10_500_000_000)

        # Average across all 16 main trees is within 5% of 1B for slot 1 and exact 10x for slot 2
        main_keys = [k for k, v in g200.TREES_200.items() if v["is_main_tree"]]
        slot1_totals = []
        for tk in main_keys:
            t1 = g200.tree_total_xp(tk, tree_slot=1)
            t2 = g200.tree_total_xp(tk, tree_slot=2)
            self.assertEqual(t2["total_xp"], t1["total_xp"] * 10)
            slot1_totals.append(t1["total_xp"])
        avg_slot1 = sum(slot1_totals) / len(slot1_totals)
        self.assertGreaterEqual(avg_slot1, 950_000_000)
        self.assertLessEqual(avg_slot1, 1_050_000_000)

    def test_prerequisites_and_one_of_rules(self):
        # Fresh char can join warrior, cannot join knight
        c = _fake_char()
        ok, _ = g200.can_join_subguild(c, "warrior")
        self.assertTrue(ok)
        ok, _ = g200.can_join_subguild(c, "knight")
        self.assertFalse(ok)

        # Warrior L19 still cannot join knight; Warrior L20 can
        c.db.sub_guild_levels["warrior"] = 19
        self.assertFalse(g200.can_join_subguild(c, "knight")[0])
        c.db.sub_guild_levels["warrior"] = 20
        self.assertTrue(g200.can_join_subguild(c, "knight")[0])

        # Blade Dancer needs Knight maxed PLUS one of (Berserker or Defender of the Crown)
        c.db.sub_guild_levels["knight"] = 10
        self.assertFalse(g200.can_join_subguild(c, "blade_dancer")[0])
        c.db.sub_guild_levels["berserker"] = 10
        self.assertTrue(g200.can_join_subguild(c, "blade_dancer")[0])

        # Champion of the Crown needs all 3 gammas maxed
        self.assertFalse(g200.can_join_subguild(c, "champion_of_the_crown")[0])
        c.db.sub_guild_levels["defender_of_the_crown"] = 10
        self.assertTrue(g200.can_join_subguild(c, "champion_of_the_crown")[0])

    def test_mutual_exclusions_unraveller_capstones(self):
        base_unrav = {
            "unraveller": 20,
            "harmer": 10,
            "sacrificer": 10,
            "magical_torturer": 10,
            "servant_of_mordulak": 10,
            "servant_of_shirija": 10,
            "servant_of_talakh": 10,
            "servant_of_lloth": 10,
        }
        c = _fake_char(sub_levels=base_unrav)
        self.assertTrue(g200.can_join_subguild(c, "elder_of_mordulak")[0])
        c.db.sub_guild_levels["elder_of_mordulak"] = 1
        # Other three Unraveller omicron capstones are now blocked
        for excl in ("patriarch_of_shirija", "primate_of_lloth", "sword_of_talakh"):
            ok, reason = g200.can_join_subguild(c, excl)
            self.assertFalse(ok)
            self.assertIn("Cannot join", reason)

    def test_max_two_main_trees(self):
        c = _fake_char(sub_levels={"warrior": 15})
        # Cannot start second tree before maxing first base guild
        self.assertFalse(g200.can_join_subguild(c, "evoker")[0])
        c.db.sub_guild_levels["warrior"] = 20
        self.assertTrue(g200.can_join_subguild(c, "evoker")[0])
        c.db.sub_guild_levels["evoker"] = 19
        # Cannot start a third main tree
        ok, reason = g200.can_join_subguild(c, "elemental")
        self.assertFalse(ok)
        self.assertIn("maximum of 2", reason)

    def test_sorcerer_unlock_gate(self):
        evoker_max = _max_tree_levels("evoker")
        elem_max = _max_tree_levels("elemental")

        # Only Evoker maxed -> blocked
        c1 = _fake_char(sub_levels=evoker_max)
        self.assertTrue(g200.is_tree_maxed(c1, "evoker"))
        self.assertFalse(g200.is_tree_maxed(c1, "elemental"))
        self.assertFalse(g200.can_join_subguild(c1, "sorcerer")[0])

        # Only Stormbinder maxed -> blocked
        c2 = _fake_char(sub_levels=elem_max)
        self.assertFalse(g200.can_join_subguild(c2, "sorcerer")[0])

        # Both Arcane Evoker AND Stormbinder maxed -> eligible!
        both = dict(evoker_max)
        both.update(elem_max)
        c3 = _fake_char(sub_levels=both, tree_order=["evoker", "elemental"])
        ok, _ = g200.can_join_subguild(c3, "sorcerer")
        self.assertTrue(ok)
        prog = g200.get_tree_progress(c3)
        self.assertTrue(prog["sorcerer_eligible"])
        self.assertEqual(len(prog["main_trees"]), 2)
        self.assertEqual(prog["main_trees"][0]["xp_multiplier"], 1)
        self.assertEqual(prog["main_trees"][1]["xp_multiplier"], 10)

    def test_iom_ability_cap_tables_loaded(self):
        total_tables = sum(len(g.get("ability_caps") or {}) for g in g200.GUILDS_200.values())
        self.assertGreaterEqual(total_tables, 290)
        # Check Adept of the Stones -> Crystal binding progressive table (2:25, 3:50, 4:75, 5:100)
        c = _fake_char(sub_levels={"adept_of_the_stones": 3})
        self.assertEqual(g200.get_skill_cap(c, "crystal_binding", guild_key="adept_of_the_stones"), 50)
        c.db.sub_guild_levels["adept_of_the_stones"] = 5
        self.assertEqual(g200.get_skill_cap(c, "crystal_binding", guild_key="adept_of_the_stones"), 100)

    def test_overcap_mastery_and_task_point_caps(self):
        c = _fake_char(task_points=1000)
        self.assertEqual(g200.get_skill_cap(c, "attack"), 100)

        # Cannot skip from 100% directly to 110%
        self.assertFalse(g200.can_raise_skill_cap(c, "attack", target_cap_pct=110)[0])

        # Raise 100% -> 105% via Task Points
        tp_105 = g200.overcap_tp_cost(105)
        ok, _ = g200.raise_skill_cap_with_tp(c, "attack")
        self.assertTrue(ok)
        self.assertEqual(g200.get_skill_cap(c, "attack"), 105)
        self.assertEqual(c.db.task_points, 1000 - tp_105)

        # Raise 105% -> 110% via quest reward
        new_cap = g200.grant_quest_skill_cap(c, "attack", bonus_pct=5)
        self.assertEqual(new_cap, 110)
        self.assertEqual(g200.get_skill_cap(c, "attack"), 110)

        # Overcap training costs hundreds of millions of XP per +5% tier
        xp_100_105 = g200.skill_train_xp_cost("attack", 100, 105, tree_slot=1)
        xp_105_110 = g200.skill_train_xp_cost("attack", 105, 110, tree_slot=1)
        self.assertGreaterEqual(xp_100_105, 100_000_000)
        self.assertGreater(xp_105_110, xp_100_105)
        self.assertEqual(g200.skill_train_xp_cost("attack", 100, 105, tree_slot=2), xp_100_105 * 10)

        # Disproportionate / convex accelerating multiplier above 100%
        self.assertAlmostEqual(g200.mastery_overcap_multiplier(50), 0.50, places=4)
        self.assertAlmostEqual(g200.mastery_overcap_multiplier(100), 1.00, places=4)
        m105 = g200.mastery_overcap_multiplier(105)
        m110 = g200.mastery_overcap_multiplier(110)
        m115 = g200.mastery_overcap_multiplier(115)
        m120 = g200.mastery_overcap_multiplier(120)
        m130 = g200.mastery_overcap_multiplier(130)
        m150 = g200.mastery_overcap_multiplier(150)
        self.assertAlmostEqual(m105, 1.18, delta=0.03)
        self.assertAlmostEqual(m110, 1.44, delta=0.05)
        self.assertAlmostEqual(m115, 1.78, delta=0.08)
        self.assertAlmostEqual(m120, 2.23, delta=0.10)
        self.assertAlmostEqual(m130, 3.46, delta=0.15)
        self.assertAlmostEqual(m150, 7.50, delta=0.30)
        # Strictly accelerating gains per +5% tier
        self.assertGreater(m110 - m105, m105 - 1.0)
        self.assertGreater(m115 - m110, m110 - m105)
        self.assertGreater(m120 - m115, m115 - m110)

    def test_format_guild_tree_and_no_em_or_en_dashes(self):
        for tk in g200.TREES_200:
            rendered = g200.format_guild_tree(tk)
            self.assertNotIn("\u2014", rendered)
            self.assertNotIn("\u2013", rendered)
            self.assertIn("+--", rendered)

        # Verify zero em/en dashes across module, test file, and design doc
        paths = [
            os.path.abspath(g200.__file__),
            os.path.abspath(__file__),
            "/workspace/reddragon/docs/guild_200_design.md",
        ]
        for p in paths:
            if os.path.exists(p):
                txt = open(p, "r", encoding="utf-8").read()
                self.assertNotIn("\u2014", txt, "Found em dash in %s" % p)
                self.assertNotIn("\u2013", txt, "Found en dash in %s" % p)
