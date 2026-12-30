"""
Evennia unit tests for the normalized Dharan (DaranMadrox) IoM Equipment
Registry (world/dharan_equipment.py) and its HOLM registry integration.
"""

from __future__ import annotations

import os
import re

from evennia.utils.test_resources import BaseEvenniaTest

from typeclasses.items import SLOT_CHOICES, SLOT_ORDER
from world import dharan_equipment as de
from world import equipment_mobs as em

GAME_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DHARAN_FILE = os.path.join(GAME_DIR, "world", "dharan_equipment.py")

REQUIRED_STAT_KEYS = (
    "sp_regen",
    "hp_regen",
    "ep_regen",
    "int",
    "wis",
    "str",
    "dex",
    "con",
    "cha",
    "ac",
    "spellpower",
    "tier",
)


class TestDharanEquipmentRegistry(BaseEvenniaTest):
    """Verify full 2,152-item integration, paired slots, stats, and BiS helpers."""

    def test_all_2152_items_integrated(self):
        items = de.get_all_dharan_items()
        self.assertEqual(len(items), 2152)
        summary = de.get_dharan_catalog_summary()
        self.assertEqual(summary["total_items"], 2152)
        self.assertGreaterEqual(summary["items_with_sp_regen"], 550)
        self.assertGreaterEqual(summary["items_with_int"], 350)
        self.assertGreaterEqual(summary["items_with_wis"], 400)
        self.assertEqual(summary["multislot_coverage_mapped"], 100)

    def test_normalized_stat_dict_schema(self):
        items = de.get_all_dharan_items()
        valid_slots = set(de.NORMALIZED_SLOTS)
        for key, item in items.items():
            self.assertEqual(item["key"], key)
            self.assertIn(item["slot"], valid_slots, f"Invalid slot on {key}: {item['slot']}")
            self.assertIsInstance(item["covers_slots"], tuple)
            self.assertGreaterEqual(len(item["covers_slots"]), 1)
            stats = item["stats"]
            for stat_key in REQUIRED_STAT_KEYS:
                self.assertIn(stat_key, stats, f"Missing {stat_key} on {key}")
                self.assertIsInstance(stats[stat_key], int, f"Non-int {stat_key} on {key}")
            self.assertGreaterEqual(stats["tier"], 1)
            self.assertLessEqual(stats["tier"], 6)
            self.assertGreaterEqual(stats["spellpower"], 0)

    def test_paired_and_split_slots_coverage(self):
        coverage = de.get_paired_slot_coverage()
        for group_name in ("arms", "hands", "fingers", "legs", "feet"):
            self.assertIn(group_name, coverage)
            grp = coverage[group_name]
            self.assertGreater(grp["left_slot"], 10, f"Low left_slot count for {group_name}")
            self.assertGreater(grp["right_slot"], 10, f"Low right_slot count for {group_name}")
            self.assertGreater(grp["pair_slot"], 40, f"Low pair_slot count for {group_name}")
            self.assertEqual(grp["total"], grp["left_slot"] + grp["right_slot"] + grp["pair_slot"])

        # Distinct eyes and neck slots must not be collapsed into head or amulet.
        self.assertEqual(len(de.get_items_by_slot("eyes")), 77)
        self.assertEqual(len(de.get_items_by_slot("neck")), 89)
        self.assertEqual(len(de.get_items_by_slot("head")), 125)
        self.assertEqual(len(de.get_items_by_slot("amulet")), 89)

        # Left/right foot and leg slots must be directly queryable.
        self.assertEqual(len(de.get_items_by_slot("left_foot")), 15)
        self.assertEqual(len(de.get_items_by_slot("right_foot")), 17)
        self.assertEqual(len(de.get_items_by_slot("left_leg")), 19)
        self.assertEqual(len(de.get_items_by_slot("right_leg")), 17)

    def test_slot_aliases_and_compatible_lookup(self):
        # Legacy aliases and spaced forms resolve cleanly.
        self.assertEqual(
            len(de.get_items_by_slot("left boot")),
            len(de.get_items_by_slot("left_foot")),
        )
        self.assertEqual(
            len(de.get_items_by_slot("left legging")),
            len(de.get_items_by_slot("left_leg")),
        )
        self.assertEqual(
            len(de.get_items_by_slot("boots")),
            len(de.get_items_by_slot("feet")),
        )

        # Compatible lookup includes split pieces for paired slots and generic rings for fingers.
        all_feet = de.get_items_by_slot("feet", include_compatible=True)
        self.assertEqual(len(all_feet), 15 + 17 + 107)

        left_finger_compat = de.get_items_by_slot("left_finger", include_compatible=True)
        self.assertEqual(len(left_finger_compat), 18 + 143)

    def test_multislot_coverage_preserved(self):
        dark_plate = de.get_dharan_item("dark_plate_suit")
        self.assertIsNotNone(dark_plate)
        self.assertEqual(dark_plate["slot"], "multislot")
        self.assertIn("torso", dark_plate["covers_slots"])
        self.assertIn("head", dark_plate["covers_slots"])
        self.assertGreaterEqual(len(dark_plate["covers_slots"]), 6)
        self.assertEqual(dark_plate["stats"]["sp_regen"], 125)
        self.assertEqual(dark_plate["stats"]["int"], 100)

        demon_suit = de.get_dharan_item("demon_skin_suit")
        self.assertIsNotNone(demon_suit)
        self.assertEqual(demon_suit["slot"], "multislot")
        self.assertIn("torso", demon_suit["covers_slots"])
        self.assertIn("legs", demon_suit["covers_slots"])

    def test_top_slot_items_int_wis_and_sp_regen(self):
        int_bis = de.get_top_slot_items(stat_focus="int", limit_per_slot=5, include_multislot=True)
        wis_bis = de.get_top_slot_items(stat_focus="wis", limit_per_slot=5, include_multislot=True)
        spr_bis = de.get_top_slot_items(stat_focus="sp_regen", limit_per_slot=5)

        # Verify non-overlapping slot coverage in each recommended loadout.
        for res in (int_bis, wis_bis, spr_bis):
            covered: set[str] = set()
            for slot_key, item in res["recommended_loadout"].items():
                for cslot in item["covers_slots"]:
                    target = slot_key if cslot == "finger" else cslot
                    self.assertNotIn(
                        target,
                        covered,
                        f"Overlapping slot {target} in {res['stat_focus']} loadout",
                    )
                    covered.add(target)

        # Verify authentic high-end caster BiS totals.
        self.assertGreaterEqual(int_bis["loadout_totals"]["int"], 400)
        self.assertGreaterEqual(int_bis["loadout_totals"]["sp_regen"], 400)
        self.assertGreaterEqual(wis_bis["loadout_totals"]["wis"], 400)
        self.assertGreaterEqual(wis_bis["loadout_totals"]["sp_regen"], 340)
        self.assertGreaterEqual(spr_bis["loadout_totals"]["sp_regen"], 480)
        self.assertGreaterEqual(len(int_bis["multislot_benchmarks"]), 5)

        # Verify invalid focus raises ValueError.
        with self.assertRaises(ValueError):
            de.get_top_slot_items(stat_focus="luck")

    def test_typeclasses_and_equipment_mobs_integration(self):
        self.assertIn("left foot", SLOT_ORDER)
        self.assertIn("right foot", SLOT_ORDER)
        self.assertEqual(SLOT_CHOICES["foot"], ["left foot", "right foot"])

        audited = em.get_all_audited_equipment(include_live_db=False)
        self.assertGreaterEqual(len(audited), 2500)
        sample = audited["legendary_focus_crystal"]
        self.assertEqual(sample["normalized_slot"], "eyes")
        self.assertEqual(sample["normalized_stats"]["int"], 35)
        self.assertEqual(sample["normalized_stats"]["sp_regen"], 35)

    def test_no_em_en_dashes_or_illium(self):
        with open(DHARAN_FILE, "r", encoding="utf-8") as fh:
            src = fh.read()
        self.assertNotIn("\u2014", src, "Em dash found in dharan_equipment.py")
        self.assertNotIn("\u2013", src, "En dash found in dharan_equipment.py")
        self.assertIsNone(re.search(r"illium", src, re.IGNORECASE))
