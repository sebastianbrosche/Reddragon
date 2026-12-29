"""
Unit tests for HOLM High-Tier Bestiary, Named Elites, and Anchor Bosses.

Verifies counts, schema integrity, 2-round (6 second) telegraphed intents,
Scope-Narrowing Rule, party scaling math, lookup helpers, and hard-lock
constraints (zero em/en dashes, zero banned capital name, zero banned measurement clichés).
"""

import os
import re
import sys
import unittest

GAME_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if GAME_ROOT not in sys.path:
    sys.path.insert(0, GAME_ROOT)

from world.content import bestiary_high_bosses as bhb
from world.content.bestiary_high_bosses import (
    ANCHOR_BOSSES,
    BESTIARY_HIGH,
    HIGH_DOMAINS,
    NAMED_ELITES,
    VALID_COUNTERS,
    VALID_TELEGRAPH_INTENTS,
    bosses_by_level_range,
    get_boss,
    get_elite,
    get_high_monster,
    scale_boss_for_party,
)


class TestBestiaryHighCountsAndKeys(unittest.TestCase):
    def test_minimum_counts(self):
        self.assertGreaterEqual(len(BESTIARY_HIGH), 200)
        self.assertEqual(len(NAMED_ELITES), 25)
        self.assertEqual(len(ANCHOR_BOSSES), 12)

    def test_zero_duplicate_keys_across_all_registries(self):
        all_keys = list(BESTIARY_HIGH.keys()) + list(NAMED_ELITES.keys()) + list(ANCHOR_BOSSES.keys())
        self.assertEqual(len(all_keys), len(set(all_keys)), "Duplicate key found across registries")

    def test_dict_keys_match_entry_key_fields(self):
        for registry in (BESTIARY_HIGH, NAMED_ELITES, ANCHOR_BOSSES):
            for k, entry in registry.items():
                self.assertEqual(k, entry["key"])


class TestHighTierMonsters(unittest.TestCase):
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
        "loot_table",
        "attack_verbs",
        "behaviour_adaptation",
        "road_leak_cue",
        "desc",
        "localized_gimmick",
    )

    def test_monster_schema_and_stat_bounds(self):
        for key, m in BESTIARY_HIGH.items():
            for field in self.REQUIRED_FIELDS:
                self.assertIn(field, m, "Missing field %s on %s" % (field, key))
            self.assertGreaterEqual(m["level"], 36)
            self.assertLessEqual(m["level"], 100)
            self.assertIn(m["domain"], HIGH_DOMAINS)
            self.assertGreater(m["hp"], 0)
            self.assertGreater(m["xp"], 0)
            self.assertGreater(m["min_dmg"], 0)
            self.assertGreaterEqual(m["max_dmg"], m["min_dmg"])
            self.assertGreaterEqual(m["armor"], 0)
            self.assertGreater(m["coin_min_copper"], 0)
            self.assertGreaterEqual(m["coin_max_copper"], m["coin_min_copper"])
            self.assertGreaterEqual(len(m["loot_table"]), 1)
            self.assertGreaterEqual(len(m["attack_verbs"]), 3)
            self.assertTrue(m["road_leak_cue"])
            self.assertTrue(m["desc"])
            adapt = m["behaviour_adaptation"]
            self.assertLessEqual(adapt["max_situational_resist_pct"], 10)
            self.assertTrue(adapt["pressure_response"])

    def test_level_tier_and_domain_distribution(self):
        tiers = {
            "36-50": [m for m in BESTIARY_HIGH.values() if 36 <= m["level"] <= 50],
            "51-70": [m for m in BESTIARY_HIGH.values() if 51 <= m["level"] <= 70],
            "71-85": [m for m in BESTIARY_HIGH.values() if 71 <= m["level"] <= 85],
            "86-100": [m for m in BESTIARY_HIGH.values() if 86 <= m["level"] <= 100],
        }
        for label, group in tiers.items():
            self.assertGreaterEqual(len(group), 40, "Tier %s underpopulated: %d" % (label, len(group)))

        for domain in HIGH_DOMAINS:
            count = sum(1 for m in BESTIARY_HIGH.values() if m["domain"] == domain)
            self.assertGreaterEqual(count, 20, "Domain %s underpopulated: %d" % (domain, count))

    def test_scope_narrowing_rule(self):
        with_gimmick = [m for m in BESTIARY_HIGH.values() if m["localized_gimmick"] is not None]
        without_gimmick = [m for m in BESTIARY_HIGH.values() if m["localized_gimmick"] is None]
        # Most monsters stay clean; only narrow dungeon families use localized gimmicks.
        self.assertGreater(len(without_gimmick), int(len(BESTIARY_HIGH) * 0.85))
        self.assertGreaterEqual(len(with_gimmick), 6)
        crucible = [m for m in with_gimmick if m["family"] == "crucible_mutant"]
        self.assertGreaterEqual(len(crucible), 5)
        for m in crucible:
            self.assertEqual(m["localized_gimmick"]["id"], "crucible_elemental_shift")


class TestNamedElites(unittest.TestCase):
    def test_elite_schema_and_telegraphs(self):
        for key, e in NAMED_ELITES.items():
            self.assertGreaterEqual(e["level"], 20)
            self.assertLessEqual(e["level"], 95)
            self.assertTrue(e["title"])
            self.assertTrue(e["territory"])
            self.assertGreaterEqual(len(e["successor_titles"]), 2)
            self.assertIn("{killer}", e["chronicle_headline"])
            self.assertEqual(e["rare_loot_chance"], 1.0)
            self.assertGreaterEqual(len(e["rare_loot_table"]), 2)

            intents = e["telegraphed_intents"]
            self.assertGreaterEqual(len(intents), 1, "Elite %s missing telegraphed intents" % key)
            self.assertLessEqual(len(intents), 2, "Elite %s has too many intents" % key)
            for intent in intents:
                self.assertIn(intent["intent"], VALID_TELEGRAPH_INTENTS)
                self.assertEqual(intent["windup_rounds"], 2)
                self.assertEqual(intent["windup_seconds"], 6)
                self.assertIn(intent["recommended_counter"], VALID_COUNTERS)
                self.assertGreater(intent["damage_mult"], 1.0)
                self.assertTrue(intent["telegraph_prose"])


class TestAnchorBossesAndScaling(unittest.TestCase):
    def test_anchor_boss_schema_and_signature_bosses(self):
        for key, b in ANCHOR_BOSSES.items():
            self.assertGreaterEqual(b["level"], 30)
            self.assertLessEqual(b["level"], 100)
            self.assertTrue(b["arena"])
            self.assertTrue(b["pedigree_family"])
            self.assertGreaterEqual(len(b["legendary_loot_ids"]), 2)
            self.assertIn("{killer}", b["chronicle_headline"])
            self.assertIn("\n", b["chronicle_verse"])
            self.assertTrue(b["localized_gimmick"]["id"])
            self.assertGreaterEqual(len(b["localized_gimmick"]["rules"]), 2)

            intents = b["telegraphed_intents"]
            self.assertGreaterEqual(len(intents), 3, "Boss %s needs 3-5 intents" % key)
            self.assertLessEqual(len(intents), 5, "Boss %s needs 3-5 intents" % key)
            names = [it["name"] for it in intents]
            self.assertEqual(len(names), len(set(names)), "Boss %s has duplicate intent names" % key)
            for it in intents:
                self.assertIn(it["intent"], VALID_TELEGRAPH_INTENTS)
                self.assertEqual(it["windup_rounds"], 2)
                self.assertEqual(it["windup_seconds"], 6)
                self.assertIn(it["recommended_counter"], VALID_COUNTERS)
                self.assertTrue(it["block_effect"])
                self.assertTrue(it["dodge_effect"])

        self.assertEqual(
            ANCHOR_BOSSES["mutated_crucible_warden"]["localized_gimmick"]["id"],
            "crucible_elemental_shift",
        )
        self.assertEqual(
            ANCHOR_BOSSES["sky_castle_archon"]["localized_gimmick"]["id"],
            "wind_bridge_positioning",
        )
        self.assertEqual(
            ANCHOR_BOSSES["abyssal_leviathan"]["spawn_condition"],
            "low_tide_or_last_night",
        )

    def test_party_scaling_adds_telegraphs_not_hp_sponges(self):
        solo = scale_boss_for_party("sky_castle_archon", party_size=1, max_kept_skills=0)
        small = scale_boss_for_party("sky_castle_archon", party_size=3, max_kept_skills=2)
        full = scale_boss_for_party("sky_castle_archon", party_size=6, max_kept_skills=5)

        self.assertEqual(solo["tier"], "solo")
        self.assertEqual(small["tier"], "small_party")
        self.assertEqual(full["tier"], "full_party")

        # Telegraph pressure escalates with party size and kept skills.
        self.assertLess(solo["intents_per_cycle"], small["intents_per_cycle"])
        self.assertLessEqual(small["intents_per_cycle"], full["intents_per_cycle"])
        self.assertLess(len(solo["active_intents"]), len(full["active_intents"]))
        self.assertGreater(solo["telegraph_cadence_rounds"], full["telegraph_cadence_rounds"])
        self.assertLess(solo["concurrent_targets"], full["concurrent_targets"])

        # HP scaling stays strictly bounded (never bloated linear HP sponge).
        self.assertEqual(solo["hp_multiplier"], 1.0)
        self.assertLessEqual(full["hp_multiplier"], 2.5)
        self.assertEqual(full["windup_rounds"], 2)
        self.assertEqual(full["windup_seconds"], 6)

        # Even solo veterans with many kept skills face extra telegraphs without huge HP bloat.
        solo_vet = scale_boss_for_party("sky_castle_archon", party_size=1, max_kept_skills=5)
        self.assertGreater(solo_vet["intents_per_cycle"], solo["intents_per_cycle"])
        self.assertLessEqual(solo_vet["hp_multiplier"], 1.2)

    def test_lookup_helpers(self):
        self.assertIsNotNone(get_high_monster("cloudreach_gale_hound"))
        self.assertIsNone(get_high_monster("nonexistent_monster_xyz"))
        self.assertIsNotNone(get_elite("krell_redjaw"))
        self.assertIsNone(get_elite("nonexistent_elite_xyz"))
        self.assertIsNotNone(get_boss("abyssal_leviathan"))
        self.assertIsNone(get_boss("nonexistent_boss_xyz"))

        with self.assertRaises(KeyError):
            scale_boss_for_party("nonexistent_boss_xyz", party_size=2)

        mid_bosses = bosses_by_level_range(50, 80)
        self.assertGreaterEqual(len(mid_bosses), 4)
        levels = [b["level"] for b in mid_bosses]
        self.assertEqual(levels, sorted(levels))
        for lvl in levels:
            self.assertGreaterEqual(lvl, 50)
            self.assertLessEqual(lvl, 80)


class TestHardLocks(unittest.TestCase):
    def test_zero_banned_strings_in_module_source(self):
        src_path = os.path.abspath(bhb.__file__)
        with open(src_path, "r", encoding="utf-8") as fh:
            text = fh.read()

        self.assertNotIn("\u2014", text, "Em dash found in bestiary_high_bosses.py")
        self.assertNotIn("\u2013", text, "En dash found in bestiary_high_bosses.py")
        self.assertIsNone(
            re.search(r"ill" + r"ium", text, re.IGNORECASE),
            "Banned old capital name found in bestiary_high_bosses.py",
        )
        self.assertIsNone(
            re.search(r"0\.9\s*m\b", text, re.IGNORECASE),
            "Banned 0.9 m measurement found in bestiary_high_bosses.py",
        )
        self.assertIsNone(
            re.search(r"(tight|narrow)\s+crevice", text, re.IGNORECASE),
            "Banned crevice cliche found in bestiary_high_bosses.py",
        )


if __name__ == "__main__":
    unittest.main()
