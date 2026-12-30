"""
Evennia unit tests for HOLM Equipment Boss Registry (world/equipment_mobs.py).

Verifies:
- 100% equipment coverage (0 unmapped items across all catalogs and live DB)
- 48 named bosses across 6 XP tiers spanning 50,000 XP to 20,000,000 XP
- Thematic lore mapping (all 7 Tiamat items on Tiamat, iconic DB items pinned)
- Valid vulnerabilities, resistances, lair hints, and structured boss mechanics
- Live Evennia Monster spawning and GameItem loot rolling
- No em dashes or en dashes in boss prose or mechanics
"""

from __future__ import annotations

import random

from evennia.utils.test_resources import BaseEvenniaTest

from world import equipment_mobs as em


class TestEquipmentMobsRegistry(BaseEvenniaTest):
    """Comprehensive verification of the 50k to 20M XP equipment mob registry."""

    def test_zero_unmapped_equipment(self):
        unmapped = em.audit_unmapped_equipment(include_live_db=True)
        self.assertEqual(unmapped, [], f"Found unmapped equipment: {unmapped[:10]}")
        summary = em.get_audit_summary(include_live_db=True)
        self.assertEqual(summary["unmapped_count"], 0)
        self.assertGreaterEqual(summary["total_items_audited"], 2500)

    def test_boss_count_and_xp_tiers(self):
        self.assertGreaterEqual(len(em.EQUIPMENT_MOBS), 40)
        self.assertEqual(len(em.EQUIPMENT_MOBS), 48)
        xps = [b["xp"] for b in em.EQUIPMENT_MOBS.values()]
        self.assertEqual(min(xps), 50_000)
        self.assertEqual(max(xps), 20_000_000)
        for tier in range(1, 7):
            tier_bosses = [b for b in em.EQUIPMENT_MOBS.values() if b["tier"] == tier]
            self.assertGreaterEqual(len(tier_bosses), 6, f"Tier {tier} needs more bosses")
            lo = em.XP_TIERS[tier]["min_xp"]
            hi = em.XP_TIERS[tier]["max_xp"]
            for b in tier_bosses:
                self.assertGreaterEqual(b["xp"], lo)
                self.assertLessEqual(b["xp"], hi)

    def test_tiamat_and_iconic_thematic_mapping(self):
        tiamat = em.EQUIPMENT_MOBS["tiamat_queen_of_chromatic_dragons"]
        self.assertEqual(tiamat["xp"], 20_000_000)
        self.assertEqual(tiamat["tier"], 6)
        tiamat_items = [
            "mithril_breastplate_of_tiamat",
            "mithril_bplate_of_tiamat_sd",
            "leather_armshields_of_tiamat",
            "leather_tiamat_armshields_d_c",
            "magical_leggings_of_tiamat",
            "magic_legs_of_tiamat_frayed",
            "tiamat_leggings",
        ]
        for key in tiamat_items:
            mob = em.get_mob_for_item(key)
            self.assertIsNotNone(mob, f"Missing mob for {key}")
            self.assertEqual(mob["key"], "tiamat_queen_of_chromatic_dragons")

        # Iconic DB items by name lookup
        self.assertEqual(
            em.get_mob_for_item("Dark ring of Nosferatu")["key"],
            "crimson_duke_nosferatu",
        )
        self.assertEqual(
            em.get_mob_for_item("Apocalypse staff")["key"],
            "apocalypse_herald_azathor",
        )
        self.assertEqual(
            em.get_mob_for_item("Cloak of the Ages")["key"],
            "lady_ashvane_chronomancer",
        )
        self.assertEqual(
            em.get_mob_for_item("Vaelgor's bronze glaive")["key"],
            "iron_emperor_vaelgor",
        )
        self.assertEqual(
            em.get_mob_for_item("Royal Blaze Breastplate")["key"],
            "molten_god_ragnaros_prime",
        )

    def test_every_boss_has_drops_vulnerabilities_and_mechanics(self):
        for key, boss in em.EQUIPMENT_MOBS.items():
            drops = em.get_drops_for_mob(key)
            self.assertGreater(len(drops), 0, f"Boss {key} has no drops")
            self.assertGreater(len(boss["vulnerabilities"]), 0, f"Boss {key} has no vulnerabilities")
            self.assertGreater(len(boss["resistances"]), 0, f"Boss {key} has no resistances")
            self.assertGreaterEqual(len(boss["mechanics"]), 3, f"Boss {key} needs at least 3 mechanics")
            self.assertTrue(boss["lair_hint"], f"Boss {key} missing lair_hint")
            self.assertGreaterEqual(boss["recommended_party_size"], 2)
            self.assertGreaterEqual(boss["recommended_level"], 15)
            for m in boss["mechanics"]:
                for field in ("name", "inspiration", "trigger", "telegraph", "counterplay"):
                    self.assertTrue(m.get(field), f"Boss {key} mechanic missing {field}")
            # Verify no em dashes or en dashes
            blob = " ".join(
                [boss["name"], boss["title"], boss["desc"], boss["lair_hint"]]
                + [m["telegraph"] + " " + m["counterplay"] for m in boss["mechanics"]]
            )
            self.assertNotIn("\u2014", blob, f"Em dash found in {key}")
            self.assertNotIn("\u2013", blob, f"En dash found in {key}")

    def test_spawn_equipment_mob_and_roll_loot(self):
        mob = em.spawn_equipment_mob("tiamat_queen_of_chromatic_dragons", location=self.room1)
        self.assertEqual(mob.location, self.room1)
        self.assertEqual(mob.db.xp_reward, 20_000_000)
        self.assertTrue(mob.db.is_boss)
        self.assertTrue(mob.db.is_equipment_mob)
        self.assertIn("holy", mob.db.vulnerabilities)
        self.assertGreaterEqual(len(mob.db.mechanics), 4)

        rng = random.Random(42)
        rolled = em.roll_equipment_mob_drops(
            "tiamat_queen_of_chromatic_dragons",
            rng=rng,
            guaranteed_rolls=2,
            spawn_in=self.room1,
        )
        self.assertGreaterEqual(len(rolled), 1)
        spawned_items = [
            obj for obj in self.room1.contents
            if obj.is_typeclass("typeclasses.items.GameItem", exact=False)
        ]
        self.assertEqual(len(spawned_items), len(rolled))
        for item_obj in spawned_items:
            self.assertEqual(item_obj.db.dropped_by, "tiamat_queen_of_chromatic_dragons")
            self.assertTrue(item_obj.db.slot)

        # Also test entry-tier 50k XP boss
        entry = em.spawn_equipment_mob("grimjaw_gnoll_warlord", location=self.room1)
        self.assertEqual(entry.db.xp_reward, 50_000)
        self.assertEqual(entry.db.boss_tier, 1)
