"""Tests for the Wave 3 live integration tweaks and registries.

Run:
    /workspace/reddragon/venv/bin/python -m unittest discover -s /workspace/reddragon/game/world/tests
"""

import os
import random
import sys
import unittest

WORLD_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME_DIR = os.path.dirname(WORLD_DIR)
sys.path.insert(0, GAME_DIR)

from world import newbie_economy as ne  # noqa: E402
from world import submersion_tide as st  # noqa: E402
from world.areas import log_import, subareas_registry as reg  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


class TestValenholmRename(unittest.TestCase):
    def test_canonical_key_is_valenholm(self):
        self.assertIn("valenholm", st.ISLANDS)
        self.assertNotIn("illium_holm", st.ISLANDS)
        self.assertEqual(st.ISLANDS["valenholm"]["name"], "Valenholm")

    def test_old_alias_still_resolves_but_shows_valenholm(self):
        self.assertEqual(st.resolve_island("illium"), "valenholm")
        self.assertEqual(st.resolve_island("capital"), "valenholm")
        spawns = st.get_post_flood_spawns("illium")
        self.assertTrue(spawns)
        for s in spawns:
            self.assertEqual(s["island_name"], "Valenholm")

    def test_no_illium_in_tide_module(self):
        with open(os.path.join(WORLD_DIR, "submersion_tide.py"), encoding="utf-8") as fh:
            text = fh.read()
        # Only the two silent lookup aliases may still mention the retired name.
        hits = [ln for ln in text.splitlines() if "illium" in ln.lower()]
        self.assertEqual(len(hits), 2, hits)
        for ln in hits:
            self.assertIn("valenholm", ln)


class _Fixed:
    def __init__(self, values):
        self.values = list(values)

    def random(self):
        return self.values.pop(0)


class TestNaturalMoonCrystalDrops(unittest.TestCase):
    def test_drop_in_newbie_area(self):
        res = ne.roll_newbie_area_moon_crystal_drop(8, 3, 0, rng=_Fixed([0.01, 0.99]))
        self.assertTrue(res["dropped"])
        self.assertEqual(res["moon_crystals"], 1)
        self.assertEqual(res["brine_pearls"], 0)

    def test_pearl_sometimes(self):
        res = ne.roll_newbie_area_moon_crystal_drop(15, 15, 0, rng=_Fixed([0.01, 0.0]))
        self.assertEqual(res["brine_pearls"], 1)

    def test_no_drop_roll(self):
        res = ne.roll_newbie_area_moon_crystal_drop(8, 3, 0, rng=_Fixed([0.99]))
        self.assertFalse(res["dropped"])
        self.assertEqual(res["reason"], "no_drop")

    def test_area_above_cap_never_drops(self):
        res = ne.roll_newbie_area_moon_crystal_drop(30, 3, 0, rng=_Fixed([0.0, 0.0]))
        self.assertFalse(res["dropped"])
        self.assertEqual(res["reason"], "not_newbie_area")

    def test_veterans_get_nothing(self):
        for level, prestige in ((16, 0), (5, 1), (40, 3)):
            res = ne.roll_newbie_area_moon_crystal_drop(10, level, prestige, rng=_Fixed([0.0, 0.0]))
            self.assertFalse(res["dropped"])
            self.assertEqual(res["reason"], "not_newbie")

    def test_random_module_default(self):
        random.seed(7)
        hits = sum(ne.roll_newbie_area_moon_crystal_drop(8, 2, 0)["dropped"] for _ in range(400))
        self.assertTrue(40 < hits < 160, hits)


class TestRegistry(unittest.TestCase):
    def test_counts(self):
        c = reg.counts()
        self.assertEqual(c["wave2_islands"], 5)
        self.assertEqual(c["hell"], 1)
        self.assertEqual(c["subareas"], 220, c)
        self.assertIn("underwater", reg.OUTER_REALM_DOMAINS)
        self.assertTrue(reg.load_pack("underwater/madesco_city")["rooms"])

    def test_lazy_and_load(self):
        pack = reg.load_pack("hell")
        self.assertEqual(len(pack["rooms"]), 19)
        sub = reg.load_pack("emerald/newbie_forest")
        self.assertTrue(sub["rooms"])
        outer = reg.load_pack("gossamer/aviary")
        self.assertTrue(outer["rooms"])
        self.assertIsNone(reg.load_pack("no/such_pack"))

    def test_index_has_no_loaded_modules_at_import(self):
        idx = reg.index()
        self.assertIn("ravenmoor", idx)
        self.assertIn("southcape_twin/twin_islands_volcano", idx)


SAMPLE_LOG = """
> look
Newbie Forest 1
Young oaks and silver birches stand close together here.
[ Exits: n, out ]
> n
Newbie Forest 2
A narrow deer trail winds between mossy stumps.
Obvious exits: east, west, south, north
> e
Newbie Forest 5
Ferns and brambles.
Exits: west
"""


class TestLogImport(unittest.TestCase):
    def test_parse_rooms(self):
        rooms = log_import.parse_walk_log(SAMPLE_LOG)
        self.assertEqual([r["title"] for r in rooms], ["Newbie Forest 1", "Newbie Forest 2", "Newbie Forest 5"])
        self.assertEqual(rooms[1]["exits"], ["east", "west", "south", "north"])
        self.assertEqual(rooms[1]["moved_by"], "north")

    def test_map_to_log_slots(self):
        res = log_import.import_walk_log(SAMPLE_LOG, area_key="emerald/newbie_forest")
        slots = [m["log_slot"] for m in res["matched"]]
        self.assertEqual(slots, ["emerald/newbie_forest/em_nf_01", "emerald/newbie_forest/em_nf_02",
                                 "emerald/newbie_forest/em_nf_05"])
        self.assertEqual(res["unmatched"], [])

    def test_guess_area_without_key(self):
        res = log_import.import_walk_log(SAMPLE_LOG)
        self.assertEqual(len(res["matched"]), 3)
        self.assertTrue(res["area_key"].startswith("emerald/"))

    def test_unknown_room_is_unmatched(self):
        res = log_import.import_walk_log("> look\nA Room That Does Not Exist\nExits: north\n",
                                         area_key="emerald/newbie_forest")
        self.assertEqual(res["matched"], [])
        self.assertEqual(len(res["unmatched"]), 1)


class TestStyle(unittest.TestCase):
    def test_no_long_dashes_or_crevice_trope(self):
        paths = [
            os.path.join(WORLD_DIR, "submersion_tide.py"),
            os.path.join(WORLD_DIR, "newbie_economy.py"),
            os.path.join(WORLD_DIR, "newspaper.py"),
            os.path.join(WORLD_DIR, "areas", "subareas_registry.py"),
            os.path.join(WORLD_DIR, "areas", "log_import.py"),
            os.path.join(GAME_DIR, "commands", "wave3_commands.py"),
        ]
        for path in paths:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn("\u2014", text, path)
            self.assertNotIn("\u2013", text, path)
            self.assertNotIn("crevice", text.lower(), path)
            self.assertNotIn("0.9 m", text, path)


if __name__ == "__main__":
    unittest.main()
