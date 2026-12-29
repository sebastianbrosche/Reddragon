"""Comprehensive unit tests for HOLM Multi-Tier Boss Roster, Champion Packs, and Drop Matrix.

Run via:
    /workspace/reddragon/venv/bin/python -m unittest discover -s /workspace/reddragon/game/world/tests -p test_boss_roster_and_drops.py -v
"""

import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(os.path.dirname(HERE))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world.content import boss_roster_and_drops as brd  # noqa: E402

MODULE_PATH = os.path.join(GAME, "world", "content", "boss_roster_and_drops.py")


class TestHardLocks(unittest.TestCase):
    def test_zero_forbidden_strings_in_module_source(self):
        with open(MODULE_PATH, "r", encoding="utf-8") as f:
            src = f.read()
        self.assertNotIn("\u2014", src, "Em dash found in boss_roster_and_drops.py")
        self.assertNotIn("\u2013", src, "En dash found in boss_roster_and_drops.py")
        self.assertNotIn("illium", src.lower(), "Forbidden old capital name found in boss_roster_and_drops.py")
        self.assertNotIn("0.9 m", src, "Forbidden 0.9 m trope found in boss_roster_and_drops.py")
        self.assertNotIn("0.9m", src, "Forbidden 0.9m trope found in boss_roster_and_drops.py")


class TestBossRosterStructure(unittest.TestCase):
    def test_minimum_boss_count_and_seven_tiers(self):
        self.assertGreaterEqual(len(brd.BOSS_ROSTER), 220)
        expected_tiers = (
            "champion_pack",
            "lesser",
            "lair",
            "warlord",
            "anchor",
            "mythic",
            "apex",
        )
        self.assertEqual(brd.BOSS_TIERS, expected_tiers)
        for tier in expected_tiers:
            tb = brd.bosses_by_tier(tier)
            self.assertGreaterEqual(len(tb), 20, f"Tier {tier} has too few bosses: {len(tb)}")

    def test_level_span_and_landmark_bosses(self):
        levels = [b["level"] for b in brd.BOSS_ROSTER.values()]
        self.assertEqual(min(levels), 10)
        self.assertEqual(max(levels), 1000)

        # Level 1,000 World-Ender Apex boss
        apex_1000 = [b for b in brd.BOSS_ROSTER.values() if b["level"] == 1000 and b["tier"] == "apex"]
        self.assertGreaterEqual(len(apex_1000), 1)

        # Throne-Room Monarch for Player Usurpation
        monarchs = [b for b in brd.BOSS_ROSTER.values() if b.get("is_throne_monarch")]
        self.assertEqual(len(monarchs), 1)
        self.assertEqual(monarchs[0]["lair_name"], "Valenholm Throne Room")

    def test_tier_level_bounds(self):
        bounds = {
            "champion_pack": (10, 40),
            "lesser": (10, 50),
            "lair": (51, 120),
            "warlord": (121, 250),
            "anchor": (251, 450),
            "mythic": (451, 750),
            "apex": (751, 1000),
        }
        for key, b in brd.BOSS_ROSTER.items():
            lo, hi = bounds[b["tier"]]
            self.assertTrue(lo <= b["level"] <= hi, f"{key} level {b['level']} outside {b['tier']} ({lo}..{hi})")

    def test_every_boss_record_fields_and_telegraphs(self):
        valid_intents = set(brd.TELEGRAPH_INTENTS)
        for key, b in brd.BOSS_ROSTER.items():
            self.assertEqual(b["key"], key)
            self.assertTrue(b["name"])
            self.assertIn(" the ", b["name"], f"Boss name missing Diablo II epithet: {b['name']}")
            self.assertGreater(b["hp"], 0)
            self.assertGreater(b["xp"], 0)
            self.assertLessEqual(b["min_dmg"], b["max_dmg"])
            self.assertGreaterEqual(b["armor"], 0)
            self.assertLessEqual(b["coin_min_gold"], b["coin_max_gold"])
            self.assertTrue(b["domain"])
            self.assertTrue(b["lair_name"])
            self.assertTrue(b["family"])

            tels = b["telegraphs"]
            self.assertTrue(2 <= len(tels) <= 5, f"{key} has {len(tels)} telegraphs")
            seen_intents = set()
            for t in tels:
                self.assertIn(t["intent"], valid_intents)
                self.assertNotIn(t["intent"], seen_intents)
                seen_intents.add(t["intent"])
                self.assertEqual(t["windup_rounds"], 2)
                self.assertEqual(t["windup_seconds"], 6)
                self.assertIn(t["counter"], ("dodge", "block"))
                self.assertIn(b["name"], t["prose"])

            mech = b["localized_mechanic"]
            self.assertIsInstance(mech, dict)
            self.assertTrue(mech.get("key") and mech.get("name") and mech.get("effect"))

            succ = b["successor_titles"]
            self.assertTrue(2 <= len(succ) <= 3)
            self.assertTrue(b["chronicle_headline"])
            self.assertGreater(len(b["desc"]), 60)


class TestDiabloNameGeneratorAndChampionPacks(unittest.TestCase):
    def test_d2_boss_name_generator_deterministic_and_varied(self):
        n1 = brd.generate_d2_boss_name("seed_alpha", "draconic")
        n2 = brd.generate_d2_boss_name("seed_alpha", "draconic")
        n3 = brd.generate_d2_boss_name("seed_beta", "draconic")
        self.assertEqual(n1, n2)
        self.assertNotEqual(n1, n3)
        self.assertIn(" the ", n1)

    def test_champion_archetypes_complete(self):
        expected = {"Berserker", "Ghostly", "Fanatic", "Possessed", "Ironhide", "Hasted"}
        self.assertEqual(set(brd.CHAMPION_ARCHETYPES.keys()), expected)

    def test_spawn_champion_pack_rules(self):
        rng = random.Random(42)
        pack = brd.spawn_champion_pack("marsh_gnoll", 24, rng=rng, family="goblinoid")
        self.assertIn(pack["archetype"], brd.CHAMPION_ARCHETYPES)
        self.assertTrue(2 <= pack["pack_size"] <= 5)
        self.assertEqual(len(pack["members"]), pack["pack_size"])
        self.assertTrue(3.0 <= pack["xp_multiplier"] <= 4.0)
        self.assertGreater(pack["coin_multiplier"], 2.0)
        self.assertGreater(pack["drop_rate_multiplier"], 2.0)
        for m in pack["members"]:
            self.assertIn(" the ", m["name"])
            self.assertGreater(m["hp"], 0)
            self.assertGreater(m["xp"], 0)


class TestDropMatrixAndHelpers(unittest.TestCase):
    def test_drop_matrix_integrity_and_coverage(self):
        self.assertEqual(set(brd.BOSS_DROP_MATRIX.keys()), set(brd.BOSS_ROSTER.keys()))
        total_drops = 0
        daran_count = 0
        for bkey, drops in brd.BOSS_DROP_MATRIX.items():
            self.assertIn(bkey, brd.BOSS_ROSTER)
            self.assertGreaterEqual(len(drops), 1, f"Boss {bkey} has no drops")
            for d in drops:
                total_drops += 1
                if d.get("source") == "daranmadrox":
                    daran_count += 1
                self.assertTrue(0.0 < d["drop_rate"] <= 1.0, f"Invalid drop_rate on {bkey}: {d}")
                self.assertIn(d["rarity"], brd.VALID_RARITIES)
                self.assertGreaterEqual(d["min_party_size"], 1)
                self.assertTrue(d["item_key"] and d["item_name"])
        self.assertGreaterEqual(daran_count, 2000, "Expected full DaranMadrox equipment catalog mapped")
        self.assertGreaterEqual(total_drops, 2100)

    def test_lookup_helpers(self):
        self.assertIsNotNone(brd.get_boss("vaelgoth_the_world_ender"))
        self.assertIsNone(brd.get_boss("nonexistent_boss_xyz"))

        mid = brd.bosses_by_level_range(50, 150)
        self.assertGreater(len(mid), 30)
        self.assertTrue(all(50 <= b["level"] <= 150 for b in mid))

        asmo_drops = brd.drops_for_boss("asmodeus_the_doomcaller")
        self.assertGreater(len(asmo_drops), 5)
        sample_item = asmo_drops[0]["item_key"]
        droppers = brd.bosses_dropping_item(sample_item)
        self.assertTrue(any(x["boss_key"] == "asmodeus_the_doomcaller" for x in droppers))

    def test_scale_boss_uses_extra_intents_not_hp_sponges(self):
        solo = brd.scale_boss("vaelgoth_the_world_ender", party_size=1, strongest_kept_skills=0)
        raid = brd.scale_boss("vaelgoth_the_world_ender", party_size=6, strongest_kept_skills=5)
        self.assertEqual(solo["intents_per_cycle"], 1)
        self.assertEqual(raid["intents_per_cycle"], 3)
        self.assertEqual(raid["windup_rounds"], 2)
        self.assertEqual(raid["windup_seconds"], 6)
        # Sub-linear HP scaling (no 6x HP sponge)
        self.assertLess(raid["hp"], solo["hp"] * 2.5)
        self.assertGreater(raid["hp"], solo["hp"])


if __name__ == "__main__":
    unittest.main()
