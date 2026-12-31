"""Unit tests for the DaranMadrox equipment catalog."""

from __future__ import annotations

import json
import os
import re
import sys
import unittest

GAME_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if GAME_DIR not in sys.path:
    sys.path.insert(0, GAME_DIR)

from world.content.daran_equipment import (
    DARAN_EQUIPMENT,
    SOURCE_STATS,
    VALID_SLOTS,
    get_daran_item,
    items_by_slot,
    items_by_source_hint,
    items_by_tier,
)

CATALOG_FILE = os.path.join(GAME_DIR, "world", "content", "daran_equipment.py")
REFERENCE_JSON = "/workspace/reddragon/reference/daranmadrox/parsed/equipment.json"
VALID_CLASSES = {"ordinary", "living", "antique"}


class TestDaranEquipmentCatalog(unittest.TestCase):
    def test_source_completeness_against_reference_json(self) -> None:
        with open(REFERENCE_JSON, "r", encoding="utf-8") as fh:
            ref = json.load(fh)
        raw_rows = ref["eqstats"]["item_rows"]
        self.assertEqual(raw_rows, SOURCE_STATS["eqstats_raw_rows"])
        expected_eqstats = raw_rows - SOURCE_STATS["eqstats_continuation_rows_merged"]
        self.assertEqual(expected_eqstats, SOURCE_STATS["eqstats_distinct_items"])
        self.assertEqual(
            len(DARAN_EQUIPMENT),
            SOURCE_STATS["eqstats_distinct_items"] + SOURCE_STATS["eqs_daran_extra_items"],
        )
        self.assertGreaterEqual(len(DARAN_EQUIPMENT), 2150)

    def test_unique_keys_and_unique_descriptions(self) -> None:
        keys = [item["key"] for item in DARAN_EQUIPMENT.values()]
        descs = [item["desc"] for item in DARAN_EQUIPMENT.values()]
        self.assertEqual(len(keys), len(set(keys)), "Duplicate item keys detected")
        self.assertEqual(len(descs), len(set(descs)), "Duplicate item descriptions detected")
        for dict_key, item in DARAN_EQUIPMENT.items():
            self.assertEqual(dict_key, item["key"])
            self.assertRegex(dict_key, r"^[a-z0-9_]+$")

    def test_required_fields_slots_weights_and_tiers(self) -> None:
        valid_slot_set = set(VALID_SLOTS)
        required = {
            "key",
            "name",
            "slot",
            "item_class",
            "zero_durability_preserves_traits",
            "level_tier",
            "weight_kg",
            "stats",
            "source_mob_hint",
            "value_silver",
            "desc",
        }
        tiers = []
        for key, item in DARAN_EQUIPMENT.items():
            self.assertTrue(required.issubset(item.keys()), f"Missing keys on {key}")
            self.assertIn(item["slot"], valid_slot_set, f"Invalid slot on {key}")
            self.assertIn(item["item_class"], VALID_CLASSES, f"Invalid item_class on {key}")
            self.assertIsInstance(item["level_tier"], int)
            self.assertGreaterEqual(item["level_tier"], 1)
            self.assertLessEqual(item["level_tier"], 1000)
            tiers.append(item["level_tier"])
            self.assertIsInstance(item["weight_kg"], (int, float))
            self.assertGreater(item["weight_kg"], 0.0)
            self.assertIsInstance(item["value_silver"], int)
            self.assertGreater(item["value_silver"], 0)
            self.assertIsInstance(item["stats"], dict)
            self.assertTrue(item["source_mob_hint"].strip())
            self.assertGreaterEqual(len(item["desc"]), 60)
            if item["item_class"] in ("living", "antique"):
                self.assertTrue(item["zero_durability_preserves_traits"])
            else:
                self.assertFalse(item["zero_durability_preserves_traits"])
        self.assertLessEqual(min(tiers), 15)
        self.assertGreaterEqual(max(tiers), 900)

    def test_hard_locks_no_em_en_dashes_no_illium_no_09m(self) -> None:
        with open(CATALOG_FILE, "r", encoding="utf-8") as fh:
            source_text = fh.read()
        self.assertNotIn("\u2014", source_text, "Em dash found in daran_equipment.py")
        self.assertNotIn("\u2013", source_text, "En dash found in daran_equipment.py")
        self.assertIsNone(
            re.search(r"illium", source_text, re.IGNORECASE),
            "Forbidden Valenholm reference found in daran_equipment.py",
        )
        self.assertIsNone(
            re.search(r"\b0\.9\s*m\b", source_text, re.IGNORECASE),
            "Forbidden 0.9 m cliche found in daran_equipment.py",
        )

    def test_lookup_helpers(self) -> None:
        akubra = get_daran_item("akubra_of_the_ranger")
        self.assertIsNotNone(akubra)
        self.assertEqual(akubra["slot"], "helm")
        self.assertIsNone(get_daran_item("nonexistent_item_key_xyz"))

        weapons = items_by_slot("weapon")
        self.assertGreater(len(weapons), 400)
        self.assertTrue(all(w["slot"] == "weapon" for w in weapons))

        mid_tier = items_by_tier(100, 300)
        self.assertGreater(len(mid_tier), 100)
        self.assertTrue(all(100 <= i["level_tier"] <= 300 for i in mid_tier))

        valenholm_guard = items_by_source_hint("Valenholm City Guard")
        self.assertEqual(len(valenholm_guard), 2)
        self.assertEqual(items_by_source_hint(""), [])

        star = get_daran_item("star_of_valenholm")
        self.assertIsNotNone(star)
        self.assertEqual(star["name"], "Star of Valenholm")


if __name__ == "__main__":
    unittest.main()
