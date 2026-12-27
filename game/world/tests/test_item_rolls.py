"""Tests for the HOLM Diablo II style item stat roller."""

import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(os.path.dirname(HERE))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world import item_rolls as ir  # noqa: E402
from world.content.daran_equipment import DARAN_EQUIPMENT  # noqa: E402
from world.content.loot_economy import ITEMS_CATALOG  # noqa: E402

MODULE_FILE = os.path.join(GAME, "world", "item_rolls.py")
TEST_FILE = os.path.abspath(__file__)

ALL_KEYS = list(DARAN_EQUIPMENT.keys()) + list(ITEMS_CATALOG.keys())


class CatalogCoverageTests(unittest.TestCase):
    def test_catalog_sizes(self):
        self.assertEqual(len(DARAN_EQUIPMENT), 2152)
        self.assertEqual(len(ITEMS_CATALOG), 374)
        self.assertEqual(set(DARAN_EQUIPMENT) & set(ITEMS_CATALOG), set())

    def test_all_2526_items_registered(self):
        keys = ir.all_item_keys()
        self.assertEqual(len(keys), 2526)
        self.assertEqual(set(keys), set(ALL_KEYS))
        self.assertEqual(ir.catalog_counts()["total"], 2526)

    def test_all_items_resolve_ranges_and_rolls(self):
        rng = random.Random(20261227)
        resolved = 0
        for key in ALL_KEYS:
            ranges = ir.get_stat_ranges(key)
            self.assertIsInstance(ranges, dict, key)
            base = ir.baseline_stats(key)
            self.assertEqual(set(ranges), set(base), key)
            for stat, (low, baseline, high) in ranges.items():
                self.assertEqual(baseline, base[stat], (key, stat))
                self.assertLessEqual(low, baseline, (key, stat))
                self.assertLessEqual(baseline, high, (key, stat))
                if baseline > 0:
                    self.assertGreaterEqual(low, 1, (key, stat))
            inst = ir.roll_item_instance(key, rng)
            self.assertEqual(inst["item_key"], key)
            self.assertEqual(inst["baseline_stats"], base)
            self.assertIn(inst["variance_band"], ir.VARIANCE_BANDS)
            self.assertGreaterEqual(inst["roll_percentile"], 0.0)
            self.assertLessEqual(inst["roll_percentile"], 100.0)
            self.assertIn(
                inst["quality"], ("Worn", "Standard", "Fine", "Masterwork", "Perfect")
            )
            look = ir.format_rolled_item_look(inst)
            self.assertIn(inst["name"], look)
            resolved += 1
        self.assertEqual(resolved, 2526)

    def test_baseline_matches_imported_stats(self):
        for key, item in DARAN_EQUIPMENT.items():
            base = ir.baseline_stats(key)
            for stat, value in item["stats"].items():
                if isinstance(value, int) and not isinstance(value, bool):
                    self.assertEqual(base[stat], value, (key, stat))
            for element, value in item["stats"].get("resistances", {}).items():
                self.assertEqual(base["resist_" + element], value, (key, element))
        for key, item in ITEMS_CATALOG.items():
            base = ir.baseline_stats(key)
            for stat, value in (item.get("stats") or {}).items():
                self.assertEqual(base[stat], value, (key, stat))

    def test_unknown_key_raises(self):
        with self.assertRaises(KeyError):
            ir.get_stat_ranges("no_such_item_key")
        with self.assertRaises(KeyError):
            ir.roll_item_instance("no_such_item_key")


class VarianceBandTests(unittest.TestCase):
    def test_all_three_bands_represented(self):
        counts = ir.band_breakdown()
        for band in ("tight", "medium", "wide"):
            self.assertGreater(counts[band], 0, band)
        self.assertEqual(sum(counts.values()), 2526)

    def test_band_percentages_inside_declared_bounds(self):
        for key in ALL_KEYS:
            band = ir.get_variance_band(key)
            low, high = ir.VARIANCE_BANDS[band]
            pct = ir.get_variance_pct(key)
            self.assertGreaterEqual(pct, low, key)
            self.assertLessEqual(pct, high, key)

    def test_band_assignment_is_deterministic(self):
        first = {k: (ir.get_variance_band(k), ir.get_variance_pct(k)) for k in ALL_KEYS}
        second = {k: (ir.get_variance_band(k), ir.get_variance_pct(k)) for k in ALL_KEYS}
        self.assertEqual(first, second)

    def test_antiques_and_legendaries_are_wide(self):
        antiques = [k for k, v in DARAN_EQUIPMENT.items() if v["item_class"] == "antique"]
        self.assertGreater(len(antiques), 0)
        for key in antiques:
            self.assertEqual(ir.get_variance_band(key), "wide", key)
        chase = [
            k
            for k, v in ITEMS_CATALOG.items()
            if v.get("rarity") in ("antique", "legendary")
        ]
        self.assertGreater(len(chase), 0)
        for key in chase:
            self.assertEqual(ir.get_variance_band(key), "wide", key)

    def test_explicit_override_wins(self):
        key = next(k for k in ALL_KEYS if ir.get_variance_band(k) == "tight")
        ir.BAND_OVERRIDES[key] = "wide"
        try:
            self.assertEqual(ir.get_variance_band(key), "wide")
            self.assertGreaterEqual(ir.get_variance_pct(key), 30)
        finally:
            del ir.BAND_OVERRIDES[key]
        self.assertEqual(ir.get_variance_band(key), "tight")

    def test_newbie_gear_mostly_tight(self):
        newbie = [k for k, v in ITEMS_CATALOG.items() if v.get("tier_group") == "newbie"]
        tight = sum(1 for k in newbie if ir.get_variance_band(k) == "tight")
        self.assertGreater(tight, len(newbie) * 0.6)


class RollBehaviourTests(unittest.TestCase):
    def test_rolls_stay_in_range_and_damage_ordered(self):
        rng = random.Random(7)
        rolls = 0
        damage_pairs = 0
        while rolls < 1200:
            for key in ALL_KEYS[::-1]:
                inst = ir.roll_item_instance(key, rng)
                ranges = inst["stat_ranges"]
                rolled = inst["rolled_stats"]
                for stat, value in rolled.items():
                    low, _base, high = ranges[stat]
                    self.assertGreaterEqual(value, low, (key, stat))
                    self.assertLessEqual(value, high, (key, stat))
                if "min_dmg" in rolled and "max_dmg" in rolled:
                    damage_pairs += 1
                    self.assertLessEqual(rolled["min_dmg"], rolled["max_dmg"], key)
                rolls += 1
                if rolls >= 1200:
                    break
        self.assertGreaterEqual(rolls, 1200)
        self.assertGreater(damage_pairs, 0)

    def test_damage_invariant_on_every_weapon_many_times(self):
        rng = random.Random(99)
        weapons = [
            k
            for k in ALL_KEYS
            if "min_dmg" in ir.baseline_stats(k) and "max_dmg" in ir.baseline_stats(k)
        ]
        self.assertGreater(len(weapons), 100)
        checked = 0
        for key in weapons:
            for _ in range(4):
                rolled = ir.roll_item_instance(key, rng)["rolled_stats"]
                self.assertLessEqual(rolled["min_dmg"], rolled["max_dmg"], key)
                checked += 1
        self.assertGreaterEqual(checked, 400)

    def test_same_item_rolled_twice_varies(self):
        rng = random.Random(42)
        varied_items = 0
        candidates = 0
        for key in ALL_KEYS:
            ranges = ir.get_stat_ranges(key)
            if not any(high > low for low, _b, high in ranges.values()):
                continue
            candidates += 1
            seen = set()
            for _ in range(12):
                inst = ir.roll_item_instance(key, rng)
                seen.add(tuple(sorted(inst["rolled_stats"].items())))
            if len(seen) > 1:
                varied_items += 1
        self.assertGreater(candidates, 2000)
        self.assertEqual(varied_items, candidates)

    def test_wide_items_vary_more_than_tight_items(self):
        def spread(band):
            widths = []
            for key in ALL_KEYS[::-1]:
                if ir.get_variance_band(key) != band:
                    continue
                for low, base, high in ir.get_stat_ranges(key).values():
                    if base >= 10:
                        widths.append((high - low) / float(base))
            return sum(widths) / len(widths)

        self.assertLess(spread("tight"), spread("medium"))
        self.assertLess(spread("medium"), spread("wide"))

    def test_seeded_rng_is_reproducible(self):
        key = "akubra_of_the_ranger"
        a = ir.roll_item_instance(key, random.Random(5))
        b = ir.roll_item_instance(key, random.Random(5))
        self.assertEqual(a["rolled_stats"], b["rolled_stats"])
        self.assertEqual(a["roll_percentile"], b["roll_percentile"])

    def test_roll_signature_has_no_player_influence(self):
        import inspect

        params = list(inspect.signature(ir.roll_item_instance).parameters)
        self.assertEqual(params, ["item_key", "rng"])

    def test_percentile_extremes(self):
        ranges = {"armor": (10, 20, 30), "dex": (1, 2, 3)}
        self.assertEqual(ir._compute_percentile({"armor": 10, "dex": 1}, ranges), 0.0)
        self.assertEqual(ir._compute_percentile({"armor": 30, "dex": 3}, ranges), 100.0)
        self.assertEqual(ir._compute_percentile({"armor": 20, "dex": 2}, ranges), 50.0)
        self.assertEqual(ir._compute_percentile({}, {}), 50.0)

    def test_quality_thresholds(self):
        self.assertEqual(ir.quality_for_percentile(0.0), "Worn")
        self.assertEqual(ir.quality_for_percentile(14.99), "Worn")
        self.assertEqual(ir.quality_for_percentile(15.0), "Standard")
        self.assertEqual(ir.quality_for_percentile(84.99), "Standard")
        self.assertEqual(ir.quality_for_percentile(85.0), "Fine")
        self.assertEqual(ir.quality_for_percentile(94.99), "Fine")
        self.assertEqual(ir.quality_for_percentile(95.0), "Masterwork")
        self.assertEqual(ir.quality_for_percentile(99.0), "Masterwork")
        self.assertEqual(ir.quality_for_percentile(99.49), "Masterwork")
        self.assertEqual(ir.quality_for_percentile(99.5), "Perfect")
        self.assertEqual(ir.quality_for_percentile(100.0), "Perfect")

    def test_quality_distribution_reaches_notable_tiers(self):
        rng = random.Random(11)
        seen = set()
        wide = [k for k in ALL_KEYS if ir.get_variance_band(k) == "wide"]
        for key in wide:
            for _ in range(20):
                seen.add(ir.roll_item_instance(key, rng)["quality"])
        for quality in ("Worn", "Standard", "Fine"):
            self.assertIn(quality, seen)


class LookFormatTests(unittest.TestCase):
    def test_lines_fit_78_columns(self):
        rng = random.Random(3)
        for key in ALL_KEYS:
            inst = ir.roll_item_instance(key, rng)
            for show in (False, True):
                text = ir.format_rolled_item_look(inst, show_ranges=show)
                for line in text.split("\n"):
                    self.assertLessEqual(len(line), 78, (key, line))

    def test_standard_quality_is_not_shown(self):
        inst = ir.roll_item_instance("rusty_harbor_dirk", random.Random(1))
        inst["quality"] = "Standard"
        look = ir.format_rolled_item_look(inst)
        self.assertNotIn("Standard", look)
        inst["quality"] = "Masterwork"
        self.assertIn("(Masterwork)", ir.format_rolled_item_look(inst))

    def test_sage_ranges_only_when_requested(self):
        inst = ir.roll_item_instance("akubra_of_the_ranger", random.Random(2))
        plain = ir.format_rolled_item_look(inst)
        sage = ir.format_rolled_item_look(inst, show_ranges=True)
        self.assertNotIn("range ", plain)
        self.assertNotIn("Sage appraisal", plain)
        self.assertIn("range ", sage)
        self.assertIn("Sage appraisal", sage)
        self.assertIn("kg", plain)

    def test_description_present(self):
        inst = ir.roll_item_instance("rusty_harbor_dirk", random.Random(1))
        look = ir.format_rolled_item_look(inst)
        self.assertIn(inst["desc"].split()[0], look)


class StyleLockTests(unittest.TestCase):
    def _read(self, path):
        with open(path, encoding="utf-8") as handle:
            return handle.read()

    def test_no_em_or_en_dashes(self):
        for path in (MODULE_FILE, TEST_FILE):
            text = self._read(path)
            self.assertNotIn("\u2014", text, path)
            self.assertNotIn("\u2013", text, path)

    def test_no_banned_words_or_cliches(self):
        for path in (MODULE_FILE, TEST_FILE):
            text = self._read(path)
            self.assertNotIn("Ill" + "ium", text, path)
            self.assertNotIn("0.9" + " m", text, path)

    def test_rendered_output_clean(self):
        rng = random.Random(8)