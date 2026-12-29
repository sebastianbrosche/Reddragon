"""Comprehensive unit tests for HOLM's 4 flagship multi-floor mega-dungeons."""

import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world.content import dungeons_flagship as df  # noqa: E402

DUNGEON_FILE = os.path.join(GAME, "world", "content", "dungeons_flagship.py")

EXPECTED_DUNGEON_IDS = [
    "sunken_ossuary",
    "weeping_spider_halls",
    "cloud_spire_aethelgard",
    "crucible_first_tide",
]

REQUIRED_ROOM_FIELDS = (
    "key",
    "dungeon_id",
    "floor",
    "name",
    "desc",
    "exits",
    "elevation_m",
    "monsters",
    "loot_table",
    "env_clue",
    "is_hidden_tp",
    "source_map",
    "log_slot",
)


class FlagshipDungeonStructureTests(unittest.TestCase):
    def test_four_dungeons_exist_with_100_plus_rooms_each(self):
        self.assertEqual(len(df.FLAGSHIP_DUNGEONS), 4)
        total = 0
        for did in EXPECTED_DUNGEON_IDS:
            d = df.get_dungeon(did)
            self.assertIsNotNone(d, f"Missing dungeon {did}")
            self.assertEqual(d["floors"], 4)
            room_count = len(d["rooms"])
            self.assertGreaterEqual(room_count, 100, f"{did} has only {room_count} rooms")
            total += room_count
        self.assertGreaterEqual(total, 400)
        self.assertEqual(len(df.all_dungeon_rooms()), total)

    def test_zero_duplicate_room_keys_and_lookup_helpers(self):
        seen_keys = set()
        for did, d in df.FLAGSHIP_DUNGEONS.items():
            for rkey, rec in d["rooms"].items():
                self.assertEqual(rkey, rec["key"])
                self.assertEqual(did, rec["dungeon_id"])
                self.assertNotIn(rkey, seen_keys, f"Duplicate room key {rkey}")
                seen_keys.add(rkey)
                self.assertIs(df.get_dungeon_room(rkey), rec)
        self.assertIsNone(df.get_dungeon("nonexistent_dungeon"))
        self.assertIsNone(df.get_dungeon_room("nonexistent_room"))

    def test_required_fields_and_four_floors_populated(self):
        for did, d in df.FLAGSHIP_DUNGEONS.items():
            floors_seen = set()
            for rkey, rec in d["rooms"].items():
                for field in REQUIRED_ROOM_FIELDS:
                    self.assertIn(field, rec, f"{rkey} missing field {field}")
                self.assertIn(rec["floor"], (1, 2, 3, 4))
                floors_seen.add(rec["floor"])
                self.assertTrue(isinstance(rec["name"], str) and len(rec["name"]) >= 4)
                self.assertTrue(isinstance(rec["desc"], str) and len(rec["desc"]) >= 60)
                self.assertTrue(isinstance(rec["env_clue"], str) and len(rec["env_clue"]) >= 15)
                self.assertIsInstance(rec["elevation_m"], (int, float))
                self.assertIsInstance(rec["monsters"], list)
                self.assertIsInstance(rec["is_hidden_tp"], bool)
                self.assertTrue(rec["source_map"].startswith("holm/original/dungeons_flagship/"))
                self.assertTrue(rec["log_slot"].startswith(f"dungeons_flagship/{did}/"))
            self.assertEqual(floors_seen, {1, 2, 3, 4}, f"{did} does not span all 4 floors")


class FlagshipConnectivityTests(unittest.TestCase):
    def test_every_exit_valid_and_bfs_passes(self):
        for did in EXPECTED_DUNGEON_IDS:
            report = df.validate_dungeon_connectivity(did)
            self.assertTrue(report["ok"], f"Connectivity failed for {did}: {report}")
            self.assertEqual(report["broken_exits"], [])
            self.assertEqual(report["unreachable_non_hidden"], [])
            self.assertEqual(report["reachable_non_hidden"], report["non_hidden_rooms"])
            self.assertEqual(report["reachable_all"], report["total_rooms"])

    def test_unknown_dungeon_connectivity_returns_false(self):
        report = df.validate_dungeon_connectivity("unknown_place")
        self.assertFalse(report["ok"])


class FlagshipDesignFeaturesTests(unittest.TestCase):
    def test_hidden_tp_puzzles_traps_cartographer_and_gimmicks(self):
        for did in EXPECTED_DUNGEON_IDS:
            d = df.get_dungeon(did)
            rooms = list(d["rooms"].values())

            hidden_tp = [r for r in rooms if r["is_hidden_tp"]]
            puzzles = [r for r in rooms if r.get("puzzle")]
            traps = [r for r in rooms if r.get("trap")]
            cartographer = [r for r in rooms if r.get("cartographer_secret")]

            self.assertGreaterEqual(len(hidden_tp), 3, f"{did} needs at least 3 hidden TP rooms")
            self.assertGreaterEqual(len(puzzles), 2, f"{did} needs at least 2 puzzles")
            self.assertGreaterEqual(len(traps), 2, f"{did} needs at least 2 traps")
            self.assertGreaterEqual(len(cartographer), 4, f"{did} needs Cartographer secrets")

            gimmick = d["localized_gimmick"]
            self.assertEqual(gimmick["scope"], "dungeon_only")
            self.assertTrue(len(gimmick["name"]) > 0 and len(gimmick["summary"]) > 20)

            boss = d["anchor_boss"]
            self.assertIn(boss["room_key"], d["rooms"])
            self.assertEqual(boss["telegraph_seconds"], 6)
            self.assertIn(boss["key"], d["rooms"][boss["room_key"]]["monsters"])

    def test_specific_dungeon_requirements(self):
        # 1. Sunken Ossuary newbie crystal zone and Mentor rule
        ossuary = df.get_dungeon("sunken_ossuary")
        self.assertTrue(ossuary["newbie_crystal_zone"])
        self.assertTrue(ossuary["mentor_entry_allowed"])
        self.assertEqual(ossuary["mentor_crystal_drop_rate"], 0.0)
        self.assertEqual(ossuary["localized_gimmick"]["id"], "candlelight_wards")

        # 2. Weeping Spider-Halls silk vibration network and Broodmother
        korvath = df.get_dungeon("weeping_spider_halls")
        self.assertFalse(korvath["newbie_crystal_zone"])
        self.assertEqual(korvath["localized_gimmick"]["id"], "silk_vibration_network")
        self.assertIn("Broodmother", korvath["anchor_boss"]["name"])

        # 3. Cloud-Spire of Aethelgard sky elevation, Organic Unlock clues, Sky-Archon
        aethelgard = df.get_dungeon("cloud_spire_aethelgard")
        self.assertEqual(aethelgard["localized_gimmick"]["id"], "gale_bridges_high_ground")
        self.assertIn("organic_unlock_clue", aethelgard)
        for ckey in aethelgard["organic_unlock_clue"]["clue_rooms"]:
            self.assertIn(ckey, aethelgard["rooms"])
        elevs = [r["elevation_m"] for r in aethelgard["rooms"].values()]
        self.assertGreaterEqual(min(elevs), 600.0)
        self.assertGreaterEqual(max(elevs), 800.0)

        # 4. Crucible of the First Tide localized elemental shift and Legendary Antique vault
        crucible = df.get_dungeon("crucible_first_tide")
        self.assertEqual(crucible["localized_gimmick"]["id"], "elemental_shift_chambers")
        self.assertIn("legendary_vault", crucible)
        self.assertIn(crucible["legendary_vault"]["room_key"], crucible["rooms"])
        self.assertEqual(crucible["anchor_boss"]["level"], 100)


class FlagshipHardLockTests(unittest.TestCase):
    def test_zero_em_en_dashes_illium_or_crevice_cliches(self):
        with open(DUNGEON_FILE, "r", encoding="utf-8") as fh:
            source = fh.read()
        self.assertNotIn("\u2014", source, "Em dash found in dungeons_flagship.py")
        self.assertNotIn("\u2013", source, "En dash found in dungeons_flagship.py")
        self.assertIsNone(re.search(r"\bIllium\b", source, re.IGNORECASE), "Illium found in dungeons_flagship.py")
        self.assertIsNone(re.search(r"0\.9\s*m", source, re.IGNORECASE), "0.9 m cliche found in dungeons_flagship.py")
        self.assertIsNone(re.search(r"crevice", source, re.IGNORECASE), "crevice cliche found in dungeons_flagship.py")


if __name__ == "__main__":
    unittest.main()
