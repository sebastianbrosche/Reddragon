"""Comprehensive unittest suite for HOLM v4.0 loot economy and item compendium."""

import os
import random
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(os.path.dirname(HERE))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world.content import loot_economy as le  # noqa: E402

LOOT_FILE = os.path.join(GAME, "world", "content", "loot_economy.py")
TEST_FILE = os.path.abspath(__file__)

EXPECTED_LOOT_TABLES = (
    "newbie_vermin",
    "newbie_beast",
    "newbie_goblin",
    "newbie_undead",
    "newbie_bandit",
    "mid_beast",
    "mid_undead",
    "mid_arachnid",
    "mid_cultist",
    "mid_construct",
    "mid_fey",
    "high_sky",
    "high_rift",
    "high_abyss",
    "high_temple",
    "high_dragon",
    "elite_cache",
    "anchor_boss_hoard",
)


class TestItemCatalogCountsAndIntegrity(unittest.TestCase):
    def test_minimum_item_counts(self):
        self.assertGreaterEqual(len(le.ITEMS_CATALOG), 350)
        self.assertGreaterEqual(len(le.NEWBIE_ITEMS), 110)
        self.assertGreaterEqual(len(le.MID_HIGH_ITEMS), 180)
        self.assertGreaterEqual(len(le.UNIDENTIFIED_ITEMS), 30)
        self.assertEqual(len(le.LEGENDARY_ITEMS), 30)
        self.assertEqual(len(le.ITEM_SETS), 5)

        total = (
            len(le.NEWBIE_ITEMS)
            + len(le.MID_HIGH_ITEMS)
            + len(le.UNIDENTIFIED_ITEMS)
            + len(le.LEGENDARY_ITEMS)
        )
        self.assertEqual(len(le.ITEMS_CATALOG), total)

    def test_newbie_and_mid_high_level_bands(self):
        for key, item in le.NEWBIE_ITEMS.items():
            self.assertGreaterEqual(item["level"], 1, key)
            self.assertLessEqual(item["level"], 15, key)
            self.assertGreater(item["weight_kg"], 0, key)
            self.assertGreater(item["value_copper"], 0, key)

        for key, item in le.MID_HIGH_ITEMS.items():
            self.assertGreaterEqual(item["level"], 16, key)
            self.assertLessEqual(item["level"], 100, key)
            self.assertGreater(item["weight_kg"], 0, key)
            self.assertGreater(item["value_copper"], 0, key)

    def test_unidentified_items_and_sage_appraisal(self):
        for key, item in le.UNIDENTIFIED_ITEMS.items():
            for field in (
                "unidentified_name",
                "sage_fee_silver",
                "true_name",
                "origin_lore",
                "properties",
            ):
                self.assertIn(field, item, f"{key} missing {field}")
            self.assertGreater(item["sage_fee_silver"], 0, key)
            self.assertFalse(item["appraised"], key)

        sample_key = next(iter(le.UNIDENTIFIED_ITEMS))
        sample = le.UNIDENTIFIED_ITEMS[sample_key]
        too_low = le.appraise_item(sample_key, sample["sage_fee_silver"] - 1)
        self.assertFalse(too_low["appraised"])

        ok = le.appraise_item(sample_key, sample["sage_fee_silver"] + 5)
        self.assertTrue(ok["appraised"])
        self.assertEqual(ok["change_silver"], 5)
        self.assertEqual(ok["item"]["name"], sample["true_name"])
        self.assertTrue(ok["item"]["appraised"])

    def test_legendaries_and_item_sets(self):
        for key, item in le.LEGENDARY_ITEMS.items():
            self.assertTrue(item["living_gear"], key)
            self.assertTrue(item["zero_durability_preserves_traits"], key)
            self.assertGreaterEqual(len(item["permanent_traits"]), 2, key)
            self.assertTrue(item["origin_lore"].strip(), key)
            self.assertTrue(item["quirky_effect"].strip(), key)
            self.assertIn(item["rarity"], ("antique", "legendary"), key)

        for set_id, sdef in le.ITEM_SETS.items():
            self.assertGreaterEqual(len(sdef["pieces"]), 3, set_id)
            for piece_key in sdef["pieces"]:
                self.assertIn(piece_key, le.LEGENDARY_ITEMS, piece_key)
                self.assertEqual(le.LEGENDARY_ITEMS[piece_key]["set_id"], set_id)

        warden_pieces = le.ITEM_SETS["valenholm_tide_warden"]["pieces"]
        self.assertEqual(le.evaluate_set_bonuses(warden_pieces[:1]), [])
        two = le.evaluate_set_bonuses(warden_pieces[:2])
        self.assertEqual(len(two), 1)
        self.assertEqual(len(two[0]["unlocked_bonuses"]), 1)
        three = le.evaluate_set_bonuses(warden_pieces)
        self.assertEqual(len(three[0]["unlocked_bonuses"]), 2)


class TestCurrencyAndEconomySimulator(unittest.TestCase):
    def test_currency_conversion_exact(self):
        self.assertEqual(le.COPPER_PER_SILVER, 100)
        self.assertEqual(le.SILVER_PER_GOLD, 100)
        self.assertEqual(le.COPPER_PER_GOLD, 10000)

        total = le.coins_to_copper(gold=3, silver=47, copper=89)
        self.assertEqual(total, 34789)
        coins = le.copper_to_coins(total)
        self.assertEqual((coins["gold"], coins["silver"], coins["copper"]), (3, 47, 89))
        self.assertEqual(le.format_coins(total), "3g 47s 89c")
        self.assertEqual(le.format_coins(0), "0c")

    def test_coin_drop_scales_by_level_and_tier(self):
        rng_a = random.Random(101)
        rng_b = random.Random(101)
        low = le.roll_coin_drop(1, tier="normal", rng=rng_a)
        high = le.roll_coin_drop(100, tier="normal", rng=rng_b)
        self.assertGreater(high["total_copper"], low["total_copper"] * 100)

        rng_c = random.Random(202)
        rng_d = random.Random(202)
        norm = le.roll_coin_drop(50, tier="normal", rng=rng_c)
        boss = le.roll_coin_drop(50, tier="anchor_boss", rng=rng_d)
        self.assertGreater(boss["total_copper"], norm["total_copper"] * 8)

        with self.assertRaises(ValueError):
            le.roll_coin_drop(10, tier="nonexistent")

    def test_economy_simulator_sane_curves(self):
        sim = le.simulate_economy(levels=[1, 5, 10, 15, 25, 40, 60, 80, 100], hours_per_level=4.0)
        rows = sim["levels"]
        summary = sim["summary"]

        self.assertEqual(len(rows), 9)
        self.assertTrue(summary["monotonic_gross"])
        self.assertTrue(summary["monotonic_net"])
        self.assertTrue(summary["inflation_safe"])
        self.assertLess(summary["max_to_min_gross_ratio"], 250.0)

        for r in rows:
            self.assertGreater(r["gross_copper_per_hour"], 0)
            self.assertGreater(r["repair_copper_per_hour"], 0)
            self.assertGreater(r["net_copper_per_hour"], 0)
            self.assertLess(r["repair_copper_per_hour"], r["gross_copper_per_hour"])
            if r["level"] <= 15:
                self.assertTrue(r["newbie_eligible"])
                self.assertGreater(r["newbie_silt_per_hour"], 0)
            else:
                self.assertFalse(r["newbie_eligible"])
                self.assertEqual(r["newbie_silt_per_hour"], 0)


class TestMoonSiltSafetyValves(unittest.TestCase):
    def test_daily_cap_25pct_then_5pct(self):
        self.assertEqual(le.moon_crystal_drop_chance(False, 0), 0.0)
        self.assertEqual(le.moon_crystal_drop_chance(True, 0), 0.25)
        self.assertEqual(le.moon_crystal_drop_chance(True, 19), 0.25)
        self.assertEqual(le.moon_crystal_drop_chance(True, 20), 0.05)
        self.assertEqual(le.moon_crystal_drop_chance(True, 50), 0.05)

    def test_npc_minimum_price_floor(self):
        sale = le.sell_moon_silt_to_npc(4)
        self.assertEqual(sale["unit_price_silver"], 15)
        self.assertEqual(sale["payout"]["total_copper"], 6000)
        self.assertEqual(sale["formatted"], "60s")

    def test_emergency_vendor_only_when_zero_newbies_online(self):
        blocked = le.buy_emergency_moon_silt(3, newbies_online=2, bought_this_week=0)
        self.assertFalse(blocked["allowed"])
        self.assertEqual(blocked["purchased"], 0)

        ok = le.buy_emergency_moon_silt(3, newbies_online=0, bought_this_week=0)
        self.assertTrue(ok["allowed"])
        self.assertEqual(ok["purchased"], 3)
        self.assertEqual(ok["remaining_weekly_allowance"], 2)

        capped = le.buy_emergency_moon_silt(5, newbies_online=0, bought_this_week=3)
        self.assertTrue(capped["allowed"])
        self.assertEqual(capped["purchased"], 2)
        self.assertEqual(capped["remaining_weekly_allowance"], 0)

        exhausted = le.buy_emergency_moon_silt(1, newbies_online=0, bought_this_week=5)
        self.assertFalse(exhausted["allowed"])

    def test_submersion_washes_unused_silt(self):
        res = le.wash_unused_moon_silt_at_submersion(17)
        self.assertEqual(res["washed_away"], 17)
        self.assertEqual(res["remaining"], 0)


class TestLivingGearZeroDurabilityProtection(unittest.TestCase):
    def test_zero_durability_disables_without_losing_traits(self):
        inst = le.create_living_item_instance("leg_summit_bonfire_greatsword", owner_name="Torvald")
        original_traits = list(inst["permanent_traits"])
        inst["pedigree_history"].append("Slew the Tide-Bane Leviathan")
        inst["kills_recorded"] = 42

        le.apply_durability_damage(inst, 9999)
        self.assertEqual(inst["durability"], 0)
        self.assertFalse(inst["active"])
        self.assertEqual(inst["permanent_traits"], original_traits)
        self.assertEqual(len(inst["pedigree_history"]), 2)
        self.assertEqual(inst["kills_recorded"], 42)

        with self.assertRaises(ValueError):
            le.repair_living_item(inst, moon_silt_spent=0)

        le.repair_living_item(inst, moon_silt_spent=2)
        self.assertEqual(inst["durability"], inst["max_durability"])
        self.assertTrue(inst["active"])
        self.assertEqual(inst["permanent_traits"], original_traits)
        self.assertEqual(inst["kills_recorded"], 42)


class TestLootTablesAndRolling(unittest.TestCase):
    def test_all_18_tables_exist_and_resolve_real_items(self):
        for tid in EXPECTED_LOOT_TABLES:
            self.assertIn(tid, le.LOOT_TABLES, f"Missing loot table: {tid}")
            table = le.LOOT_TABLES[tid]
            self.assertIn(table["tier"], le.TIER_MULTIPLIERS)
            self.assertGreater(len(table["entries"]), 0, tid)
            for entry in table["entries"]:
                self.assertIn(entry["item_key"], le.ITEMS_CATALOG, f"{tid} -> {entry['item_key']}")
                self.assertGreater(entry["weight"], 0, tid)

    def test_roll_loot_across_all_tables(self):
        rng = random.Random(777)
        for tid in EXPECTED_LOOT_TABLES:
            min_l, max_l = le.LOOT_TABLES[tid]["level_range"]
            mid_l = (min_l + max_l) // 2
            res = le.roll_loot(
                tid,
                level=mid_l,
                is_newbie_eligible=(mid_l <= 15),
                daily_crystals_found=5,
                rng=rng,
            )
            self.assertEqual(res["table_id"], tid)
            self.assertGreater(res["coins"]["total_copper"], 0)
            for it in res["items"]:
                self.assertIn(it["item_key"], le.ITEMS_CATALOG)
            self.assertIn("dropped", res["moon_crystal"])

        with self.assertRaises(KeyError):
            le.roll_loot("unknown_table", level=10)


class TestMandatoryHardLocks(unittest.TestCase):
    def test_zero_em_en_dashes_illium_and_cliches(self):
        for path in (LOOT_FILE, TEST_FILE):
            with open(path, encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("\u2014", text, f"Em dash found in {path}")
            self.assertNotIn("\u2013", text, f"En dash found in {path}")
            forbidden_city = "ill" + "ium"
            if path == LOOT_FILE:
                self.assertNotIn(forbidden_city, text.lower(), f"Forbidden capital name in {path}")
            if path == LOOT_FILE:
                self.assertIsNone(re.search(r"0\.9\s*m", text, re.IGNORECASE), f"Forbidden measurement found in {path}")
                self.assertIsNone(re.search(r"tight\s+crevice", text, re.IGNORECASE), f"Forbidden trope found in {path}")

    def test_metric_only_in_item_prose(self):
        imperial = re.compile(r"(\b\d+\s*(ft|foot|feet|in|inch|inches|lb|lbs|pound|pounds|yd|yard|yards|mi|mile|miles|oz|ounce|ounces)\b|\b(inches|pounds|yards|miles|ounces)\b)", re.IGNORECASE)
        for key, item in le.ITEMS_CATALOG.items():
            for field in ("name", "desc", "origin_lore", "quirky_effect"):
                val = item.get(field)
                if isinstance(val, str):
                    self.assertIsNone(imperial.search(val), f"Imperial unit in {key}.{field}: {val}")


if __name__ == "__main__":
    unittest.main()
