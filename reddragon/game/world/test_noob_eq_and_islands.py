"""
Evennia unit tests for HOLM 10k-100k Equipment Mobs, Weapon Procs & Archipelago Geography.

Verifies:
- 64 noob/early-mid equipment mobs spanning 10,000 XP to 100,000 XP (Levels 8 to 22)
- Every 10k-100k mob drops real, verified Dharan Islands of Myth items (world.dharan_equipment)
  alongside STR rings, stat rings, proc weapons, and early SP-regen/armor
- All 7 weapon proc types fire real damage/effects via world.weapon_procs.roll_weapon_proc
  with 28 plain-text flavor lines (no color codes, no em/en dashes)
- ZERO equipment bosses in Gnosis (distance 0) across all 64 new mobs, 48 classic bosses, and 5 lairs
- Strict majority of equipment bosses on Main Island (Aethelgard, distance 1)
- Outer island equipment bosses positioned close to ferry docks (1 to 2 steps)
- Strictly increasing boss difficulty (avg level, avg XP, island level cap) with island distance 1 to 6
- Zero em dashes or en dashes across all prose and docstrings
"""

from __future__ import annotations

import random

from evennia.utils.test_resources import BaseEvenniaTest

from world import dharan_equipment as de
from world import noob_eq_mobs_and_islands as nei
from world import weapon_procs as wp


class TestWeaponProcs(BaseEvenniaTest):
    """Verify starter/mid weapon procs, effects, and plain-text flavor lines."""

    def test_proc_types_and_flavor_pool(self):
        expected = {
            "spark_arc",
            "frostbite_lash",
            "ember_flare",
            "vampiric_sip",
            "sunder_crack",
            "thunder_thump",
            "venom_drip",
        }
        self.assertEqual(set(wp.list_proc_types()), expected)
        self.assertGreaterEqual(len(wp.ALL_PROC_FLAVOR_LINES), 20)
        for line in wp.ALL_PROC_FLAVOR_LINES:
            self.assertNotIn("|", line, f"Color code found in flavor line: {line}")
            self.assertNotIn("\u2014", line)
            self.assertNotIn("\u2013", line)

    def test_all_proc_weapons_fire_real_procs_and_apply_effects(self):
        rng = random.Random(42)
        self.assertGreaterEqual(len(nei.PROC_WEAPONS), 15)
        for wkey, weapon in nei.PROC_WEAPONS.items():
            attacker = {"name": "TestFighter", "hp": 80, "max_hp": 120}
            target = {"name": "BogGoblin", "hp": 200, "max_hp": 200}
            res = wp.roll_weapon_proc(attacker, target, weapon, rng=rng, force=True)
            self.assertIsNotNone(res, f"Proc failed to trigger for {wkey}")
            self.assertTrue(res["triggered"])
            self.assertGreater(res["damage"], 0)
            self.assertIn(weapon["name"], res["message"])
            self.assertNotIn("\u2014", res["message"])
            self.assertNotIn("\u2013", res["message"])

            applied = wp.apply_weapon_proc_effects(attacker, target, res)
            self.assertTrue(applied["applied"])
            self.assertEqual(target["hp"], 200 - res["damage"])
            if weapon["proc_type"] == "vampiric_sip":
                self.assertGreater(res["heal_amount"], 0)
                self.assertGreater(attacker["hp"], 80)
            if weapon["proc_type"] == "sunder_crack":
                self.assertGreater(target.get("ac_shred_active", 0), 0)
            if weapon["proc_type"] == "venom_drip":
                self.assertGreater(target.get("poison_dot_damage", 0), 0)
            if weapon["proc_type"] == "frostbite_lash":
                self.assertGreater(target.get("chill_slow_rounds", 0), 0)

    def test_zero_chance_or_non_proc_weapon_returns_none(self):
        attacker = {"name": "Hero", "hp": 100, "max_hp": 100}
        target = {"name": "Rat", "hp": 50, "max_hp": 50}
        plain_sword = {"name": "Plain Iron Sword", "damage_min": 5, "damage_max": 9}
        self.assertIsNone(wp.roll_weapon_proc(attacker, target, plain_sword, force=True))


class TestNoobEqMobsAndDharanDrops(BaseEvenniaTest):
    """Verify 60+ 10k-100k equipment mobs, real Dharan drops, STR rings, and proc weapons."""

    def test_sixty_plus_mobs_in_10k_to_100k_xp_band(self):
        mobs = nei.get_noob_mobs_by_xp_range(10_000, 100_000)
        self.assertGreaterEqual(len(mobs), 60)
        self.assertEqual(len(mobs), len(nei.NOOB_EQ_MOBS))
        min_xp = min(m["xp"] for m in mobs)
        max_xp = max(m["xp"] for m in mobs)
        self.assertEqual(min_xp, 10_000)
        self.assertEqual(max_xp, 100_000)
        # Verify coverage across both 10k-50k and 50k-100k sub-bands
        sub_50k = [m for m in mobs if m["xp"] <= 50_000]
        over_50k = [m for m in mobs if m["xp"] > 50_000]
        self.assertGreaterEqual(len(sub_50k), 32)
        self.assertGreaterEqual(len(over_50k), 20)

    def test_every_mob_drops_real_dharan_iom_items_plus_signature_gear(self):
        all_dharan = de.get_all_dharan_items()
        rng = random.Random(1337)
        str_rings_seen = set()
        proc_weapons_seen = set()

        for mkey, mob in nei.NOOB_EQ_MOBS.items():
            self.assertGreaterEqual(len(mob["dharan_drops"]), 3, f"{mkey} missing Dharan drops")
            for dkey in mob["dharan_drops"]:
                self.assertIn(dkey, all_dharan, f"{mkey} references unknown Dharan item {dkey}")
                ditem = de.get_dharan_item(dkey)
                self.assertIsNotNone(ditem)
                self.assertIn(ditem["tier"], (1, 2), f"{mkey} Dharan drop {dkey} not Tier 1/2")

            self.assertGreaterEqual(len(mob["signature_drops"]), 1, f"{mkey} missing signature drops")
            for skey in mob["signature_drops"]:
                sitem = nei.get_signature_item(skey)
                self.assertIsNotNone(sitem, f"{mkey} unknown signature drop {skey}")
                if skey in nei.STARTER_RINGS and nei.STARTER_RINGS[skey]["category"] == "str_ring":
                    str_rings_seen.add(skey)
                if skey in nei.PROC_WEAPONS:
                    proc_weapons_seen.add(skey)

            rolled = nei.roll_noob_mob_loot(mkey, rng=rng, guarantee_both=True)
            self.assertIsNotNone(rolled["dharan_item"])
            self.assertIsNotNone(rolled["signature_item"])
            self.assertEqual(len(rolled["items"]), 2)

        # Every STR ring and every proc weapon must actually be dropped by at least one mob
        expected_str_rings = {k for k, v in nei.STARTER_RINGS.items() if v["category"] == "str_ring"}
        self.assertGreaterEqual(len(expected_str_rings), 6)
        self.assertEqual(str_rings_seen, expected_str_rings)
        self.assertEqual(proc_weapons_seen, set(nei.PROC_WEAPONS.keys()))


class TestArchipelagoGeographyAndGnosisExclusion(BaseEvenniaTest):
    """Verify ZERO equipment bosses in Gnosis, Main Island majority, dock proximity, and scaling."""

    def test_zero_equipment_bosses_in_gnosis(self):
        audit = nei.audit_zero_eq_bosses_in_gnosis()
        self.assertTrue(audit["passed"], f"Gnosis audit failed: {audit}")
        self.assertEqual(audit["gnosis_boss_count"], 0)
        self.assertEqual(audit["unplaced_bosses"], [])
        gnosis_counts = audit["counts_by_island"]["gnosis"]
        self.assertEqual(gnosis_counts["equipment_bosses"], 0)
        self.assertEqual(gnosis_counts["boss_lairs"], 0)
        self.assertEqual(gnosis_counts["noob_eq_mobs"], 0)

    def test_main_island_majority_and_strict_distance_scaling(self):
        report = nei.validate_island_distance_scaling()
        self.assertTrue(report["passed"], f"Distance scaling errors: {report['errors']}")

        # Main Island Aethelgard holds majority of 48 classic bosses AND majority of 64 noob/mid mobs
        aeth = nei.get_island_bosses("aethelgard")
        self.assertGreater(len(aeth["equipment_bosses"]), len(nei.BOSS_ISLAND_PLACEMENT) / 2)
        self.assertGreater(len(aeth["noob_eq_mobs"]), len(nei.NOOB_EQ_MOBS) / 2)

        # Strictly increasing avg level and avg XP from distance 1 to 6
        rows = report["per_distance"]
        self.assertEqual(len(rows), 6)
        for i in range(1, len(rows)):
            self.assertGreater(rows[i]["avg_level"], rows[i - 1]["avg_level"])
            self.assertGreater(rows[i]["avg_xp"], rows[i - 1]["avg_xp"])
            self.assertGreater(rows[i]["island_level_range"][1], rows[i - 1]["island_level_range"][1])

    def test_outer_island_eq_bosses_near_docks(self):
        for bkey, place in nei.BOSS_ISLAND_PLACEMENT.items():
            if place["distance"] >= 2 and not place["is_deep_lair"]:
                self.assertLessEqual(
                    place["steps_from_dock"],
                    2,
                    f"Outer island boss {bkey} on {place['island']} too far from dock",
                )
        for mkey, mob in nei.NOOB_EQ_MOBS.items():
            if mob["distance"] >= 2:
                self.assertLessEqual(
                    mob["steps_from_dock"],
                    2,
                    f"Outer island mob {mkey} on {mob['island']} too far from dock",
                )

    def test_zero_em_or_en_dashes_in_all_prose(self):
        texts = []
        for d in nei.STARTER_RINGS.values():
            texts.extend([d["name"], d["desc"]])
        for d in nei.PROC_WEAPONS.values():
            texts.extend([d["name"], d["desc"]])
        for d in nei.EARLY_SP_REGEN_AND_ARMOR.values():
            texts.extend([d["name"], d["desc"]])
        for m in nei.NOOB_EQ_MOBS.values():
            texts.extend([m["name"], m["title"], m["desc"]])
        for isl in nei.ISLAND_GEOGRAPHY.values():
            texts.extend([isl["name"], isl["summary"]])
        for p in nei.BOSS_ISLAND_PLACEMENT.values():
            texts.append(p["location_desc"])
        for t in texts:
            self.assertNotIn("\u2014", t, f"Em dash found in: {t}")
            self.assertNotIn("\u2013", t, f"En dash found in: {t}")
