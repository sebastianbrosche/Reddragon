"""Unit tests for the HOLM Low and Mid-Tier Bestiary (world/content/bestiary_low_mid.py)."""

from __future__ import annotations

import os
import re
import statistics
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world.content import bestiary_low_mid as blm  # noqa: E402

BESTIARY_FILE = os.path.join(GAME, "world", "content", "bestiary_low_mid.py")

REQUIRED_FIELDS = (
    "key",
    "name",
    "level",
    "domain",
    "biome",
    "family",
    "hp",
    "xp",
    "min_dmg",
    "max_dmg",
    "armor",
    "coin_min_copper",
    "coin_max_copper",
    "newbie_crystal_eligible",
    "loot_table",
    "attack_verbs",
    "behaviour_adaptation",
    "road_leak_cue",
    "desc",
)

EXPECTED_DOMAINS = (
    "valenholm_outskirts_sewers",
    "emerald_forests",
    "highland_hills",
    "misty_marshes_swamps",
    "coastal_beaches_coves",
    "subterranean_caverns",
    "goblin_warrens",
    "ancient_crypts",
    "spider_hollows",
    "bandit_highways",
    "mountain_passes",
)

EXPECTED_ADAPT_KEYS = ("fire", "ranged", "heavy_melee", "healing_party")


class BestiaryLowMidTests(unittest.TestCase):
    def test_total_count_and_uniqueness(self):
        roster = blm.BESTIARY_LOW_MID
        self.assertGreaterEqual(len(roster), 260)

        seen_keys = set()
        seen_names = set()
        for dict_key, mob in roster.items():
            self.assertEqual(dict_key, mob["key"])
            self.assertRegex(mob["key"], r"^[a-z0-9_]+$")
            self.assertNotIn(mob["key"], seen_keys)
            self.assertNotIn(mob["name"].lower(), seen_names)
            seen_keys.add(mob["key"])
            seen_names.add(mob["name"].lower())

    def test_domain_and_tier_coverage(self):
        roster = list(blm.BESTIARY_LOW_MID.values())
        newbie = [m for m in roster if 1 <= m["level"] <= 15]
        mid = [m for m in roster if 16 <= m["level"] <= 35]

        self.assertGreaterEqual(len(newbie), 120)
        self.assertGreaterEqual(len(mid), 140)
        self.assertEqual(len(newbie) + len(mid), len(roster))

        for domain in EXPECTED_DOMAINS:
            dom_mobs = blm.monsters_by_domain(domain)
            self.assertGreaterEqual(len(dom_mobs), 20, f"Domain {domain} underpopulated")
            dom_newbie = [m for m in dom_mobs if m["level"] <= 15]
            dom_mid = [m for m in dom_mobs if m["level"] >= 16]
            self.assertGreaterEqual(len(dom_newbie), 10, f"Domain {domain} newbie band thin")
            self.assertGreaterEqual(len(dom_mid), 10, f"Domain {domain} mid band thin")

        # Every single level 1..35 must be represented
        levels_present = {m["level"] for m in roster}
        self.assertEqual(levels_present, set(range(1, 36)))

    def test_schema_and_field_validity(self):
        for key, mob in blm.BESTIARY_LOW_MID.items():
            for field in REQUIRED_FIELDS:
                self.assertIn(field, mob, f"{key} missing {field}")

            self.assertIsInstance(mob["level"], int)
            self.assertTrue(1 <= mob["level"] <= 35, f"{key} invalid level")
            self.assertIn(mob["domain"], blm.DOMAINS)
            self.assertIn(mob["biome"], blm.BIOMES)
            self.assertIn(mob["family"], blm.FAMILIES)
            self.assertIn(mob["loot_table"], blm.LOOT_TABLES)

            # Strictly newbie_crystal_eligible == (level <= 15)
            self.assertIs(mob["newbie_crystal_eligible"], mob["level"] <= 15)

            # Loot table tier matches level band
            if mob["level"] <= 15:
                self.assertTrue(mob["loot_table"].startswith("newbie_"), key)
            else:
                self.assertTrue(mob["loot_table"].startswith("mid_"), key)

            # Attack verbs
            self.assertIsInstance(mob["attack_verbs"], list)
            self.assertTrue(2 <= len(mob["attack_verbs"]) <= 3, key)
            for verb in mob["attack_verbs"]:
                self.assertIsInstance(verb, str)
                self.assertTrue(len(verb.strip()) > 0)

            # Behavioural adaptation (no 50% immunity!)
            adapt = mob["behaviour_adaptation"]
            self.assertIsInstance(adapt, dict)
            for tactic in EXPECTED_ADAPT_KEYS:
                self.assertIn(tactic, adapt, f"{key} missing adaptation {tactic}")
                text = adapt[tactic]
                self.assertIsInstance(text, str)
                self.assertTrue(len(text.strip()) >= 15, f"{key} adaptation too short")
                self.assertNotRegex(text.lower(), r"\b(50%|75%|immune|immunity)\b", key)

            # Road leak cue and literary description
            self.assertIsInstance(mob["road_leak_cue"], str)
            self.assertTrue(len(mob["road_leak_cue"].strip()) >= 20, key)
            self.assertIsInstance(mob["desc"], str)
            self.assertTrue(len(mob["desc"].strip()) >= 50, key)
            self.assertNotRegex(mob["name"], r"\d", f"{key} name contains clunky number")

    def test_monotonic_and_sane_stat_curves(self):
        # Individual sanity checks
        for key, mob in blm.BESTIARY_LOW_MID.items():
            self.assertGreater(mob["hp"], 0, key)
            self.assertGreater(mob["xp"], 0, key)
            self.assertGreater(mob["min_dmg"], 0, key)
            self.assertGreater(mob["max_dmg"], mob["min_dmg"], key)
            self.assertGreaterEqual(mob["armor"], 0, key)
            self.assertGreater(mob["coin_min_copper"], 0, key)
            self.assertGreater(mob["coin_max_copper"], mob["coin_min_copper"], key)

        # Monotonic 5-level band averages across Lv 1..35
        bands = [(1, 5), (6, 10), (11, 15), (16, 20), (21, 25), (26, 30), (31, 35)]
        prev = None
        for lo, hi in bands:
            mobs = blm.monsters_by_level_range(lo, hi)
            self.assertTrue(len(mobs) > 0)
            avg = {
                "hp": statistics.mean(m["hp"] for m in mobs),
                "xp": statistics.mean(m["xp"] for m in mobs),
                "dmg": statistics.mean((m["min_dmg"] + m["max_dmg"]) / 2 for m in mobs),
                "armor": statistics.mean(m["armor"] for m in mobs),
                "coin": statistics.mean((m["coin_min_copper"] + m["coin_max_copper"]) / 2 for m in mobs),
            }
            if prev is not None:
                for stat in ("hp", "xp", "dmg", "armor", "coin"):
                    self.assertGreater(
                        avg[stat],
                        prev[stat],
                        f"Band {lo}-{hi} {stat} ({avg[stat]:.1f}) not > prev ({prev[stat]:.1f})",
                    )
            prev = avg

    def test_helper_lookup_functions(self):
        sample = blm.get_monster("gutter_vole")
        self.assertIsNotNone(sample)
        self.assertEqual(sample["name"], "Gutter Vole")
        # Shallow copy protection
        sample["hp"] = 999999
        self.assertNotEqual(blm.get_monster("gutter_vole")["hp"], 999999)
        self.assertIsNone(blm.get_monster("nonexistent_mob_key"))

        newbies = blm.newbie_monsters()
        self.assertGreaterEqual(len(newbies), 120)
        self.assertTrue(all(m["level"] <= 15 and m["newbie_crystal_eligible"] for m in newbies))

        lv10_15 = blm.monsters_by_level_range(10, 15)
        self.assertTrue(len(lv10_15) > 0)
        self.assertTrue(all(10 <= m["level"] <= 15 for m in lv10_15))

        undead = blm.monsters_by_family("undead")
        self.assertTrue(len(undead) >= 15)
        self.assertTrue(all(m["family"] == "undead" for m in undead))

    def test_hard_locks_in_source_file(self):
        with open(BESTIARY_FILE, "r", encoding="utf-8") as fh:
            raw = fh.read()

        self.assertNotIn("\u2014", raw, "Em dash found in bestiary_low_mid.py")
        self.assertNotIn("\u2013", raw, "En dash found in bestiary_low_mid.py")
        self.assertNotRegex(raw, re.compile(r"illium", re.IGNORECASE), "Illium found in bestiary_low_mid.py")
        self.assertNotRegex(raw, re.compile(r"0\.9\s*m", re.IGNORECASE), "0.9 m found in bestiary_low_mid.py")
        self.assertNotRegex(raw, re.compile(r"crevice", re.IGNORECASE), "crevice cliche found")
        self.assertNotRegex(
            raw,
            re.compile(r"\b\d+\s*(ft|feet|inch|inches|lb|lbs|pound|pounds|yard|yards|mile|miles)\b", re.IGNORECASE),
            "Imperial measurement found",
        )


if __name__ == "__main__":
    unittest.main()
