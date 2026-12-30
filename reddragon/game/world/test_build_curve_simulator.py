"""Tests for world.build_curve_simulator (304-build curve matrix)."""

import json
from pathlib import Path
from unittest import TestCase

from world import build_curve_simulator as BCS


class TestBuildCurveSimulator(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.result = BCS.run_simulation(
            write_json_path=BCS.DEFAULT_JSON_PATH,
            write_matrix_path=BCS.DEFAULT_MATRIX_PATH,
        )
        cls.builds = cls.result["builds"]

    def test_at_least_250_distinct_builds_and_all_16_main_guilds(self):
        self.assertGreaterEqual(len(self.builds), 250)
        ids = {b["build_id"] for b in self.builds}
        self.assertEqual(len(ids), len(self.builds))
        guilds_seen = {b["guild"] for b in self.builds}
        for g in BCS.MAIN_16_GUILDS:
            self.assertIn(g, guilds_seen)

    def test_all_four_checkpoints_present(self):
        expected = {"L10", "L20", "L50", "L150"}
        for b in self.builds:
            self.assertEqual(set(b["checkpoints"].keys()), expected)

    def test_glass_cannons_rank_much_higher_on_party_dps_than_solo_tanking(self):
        glass = [b for b in self.builds if b["is_glass_cannon"]]
        self.assertGreaterEqual(len(glass), 48)
        avg_party_rank = sum(b["ranks"]["party_rank"] for b in glass) / len(glass)
        avg_tank_rank = sum(b["ranks"]["solo_tank_rank"] for b in glass) / len(glass)
        # Lower rank number = better performance; glass cannons must beat their solo tank rank by 100+ slots.
        self.assertLess(avg_party_rank + 100.0, avg_tank_rank)
        evoker_bis = [
            b for b in glass
            if b["archetype_key"] == "evoker_glass_cannon" and b["gear_tier"] == "bis_top_slot"
        ]
        self.assertTrue(evoker_bis)
        for b in evoker_bis:
            self.assertLessEqual(b["ranks"]["party_rank"], 15)
            self.assertGreaterEqual(b["ranks"]["solo_tank_rank"], 150)

    def test_mist_mage_enforces_zero_equipped_gear(self):
        mist = [b for b in self.builds if b["archetype_key"] == "mist_mage_zero_gear"]
        self.assertGreaterEqual(len(mist), 16)
        for b in mist:
            self.assertTrue(b["zero_gear"])
            self.assertEqual(b["equipped_item_count"], 0)
            self.assertEqual(b["gear_sp_regen"], 0.0)
            self.assertEqual(b["gear_ac"], 0.0)
            self.assertEqual(b["gear_tier"], "none_mist_form")

    def test_shapeshifting_dragon_bottom_solo_xp_and_top_raid_boss_killer(self):
        dragons = [b for b in self.builds if b["archetype_key"] == "shapeshifting_dragon"]
        self.assertGreaterEqual(len(dragons), 16)
        total = len(self.builds)
        avg_solo_rank = sum(b["ranks"]["solo_rank"] for b in dragons) / len(dragons)
        best_raid_rank = min(b["ranks"]["raid_rank"] for b in dragons)
        # Near bottom of Solo XP/min (bottom 15% of all builds).
        self.assertGreater(avg_solo_rank, total * 0.85)
        # Near top of Raid Boss-Killer (top 5 overall).
        self.assertLessEqual(best_raid_rank, 5)
        for b in dragons:
            self.assertLess(b["xp_rate_mult"], 0.30)

    def test_bis_gear_meaningfully_separates_from_naked_on_sustain_and_endgame(self):
        bis_casters = [
            b for b in self.builds
            if b["gear_tier"] == "bis_top_slot" and b["role_family"].startswith("caster")
        ]
        naked_casters = [
            b for b in self.builds
            if b["gear_tier"] == "naked" and b["role_family"].startswith("caster")
        ]
        self.assertTrue(bis_casters and naked_casters)
        avg_bis_sustain = sum(b["summary"]["l150_sustain_ratio"] for b in bis_casters) / len(bis_casters)
        avg_naked_sustain = sum(b["summary"]["l150_sustain_ratio"] for b in naked_casters) / len(naked_casters)
        self.assertGreater(avg_bis_sustain - avg_naked_sustain, 0.45)

        bis_all = [b for b in self.builds if b["gear_tier"] == "bis_top_slot"]
        naked_all = [b for b in self.builds if b["gear_tier"] == "naked"]
        avg_bis_raid = sum(b["summary"]["raid_boss_score"] for b in bis_all) / len(bis_all)
        avg_naked_raid = sum(b["summary"]["raid_boss_score"] for b in naked_all) / len(naked_all)
        self.assertGreater(avg_bis_raid, avg_naked_raid * 1.8)

    def test_outputs_written_and_no_em_or_en_dashes(self):
        json_path = Path(BCS.DEFAULT_JSON_PATH)
        md_path = Path(BCS.DEFAULT_MATRIX_PATH)
        self.assertTrue(json_path.exists())
        self.assertTrue(md_path.exists())

        data = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(data["meta"]["total_builds"], len(self.builds))
        self.assertEqual(len(data["top_15"]["solo_xp"]), 15)
        self.assertEqual(len(data["top_15"]["party_dps_utility"]), 15)
        self.assertEqual(len(data["top_15"]["raid_boss_killer"]), 15)

        md = md_path.read_text(encoding="utf-8")
        self.assertIn("Curve 1: Top 15 Solo XP/min Builds", md)
        self.assertIn("Curve 2: Top 15 Party DPS & Utility Builds", md)
        self.assertIn("Curve 3: Top 15 Raid Boss-Killer Builds", md)
        self.assertIn("Per-Guild Role Specialization Breakdown", md)
        self.assertIn("Balance Outliers", md)
        self.assertNotIn("\u2014", md)
        self.assertNotIn("\u2013", md)
