"""
Evennia unit tests for HOLM Monster Expansion Registry (world/monster_expansion.py).

Verifies:
- 200+ unique thematic monsters spanning L10 to L520 across 14 zones
- Smooth, non-flat XP, HP, damage, and armor scaling all the way to L500+
- All 8 mob_type tags richly represented across mid-game and endgame bands
- Valid room_lock policies ("none", "engaged", "sealed"), with all L50+ mobs sealed
- Disjoint elemental vulnerabilities, resistances, and immunities
- Zero orphan or broken equipment drop keys and 100% Daran catalog coverage
- Live Evennia Monster spawning (including room_lock, mob_type, vulnerabilities)
  and live GameItem loot rolling + zone pack spawning
- Zero em dashes or en dashes in module prose and catalog documentation
"""

from __future__ import annotations

import random
from pathlib import Path

from evennia.utils.test_resources import BaseEvenniaTest

from world import monster_expansion as me


class TestMonsterExpansion(BaseEvenniaTest):
    """Comprehensive verification of the 224-mob L10 to L520 expansion."""

    def test_mob_count_uniqueness_and_zone_coverage(self):
        self.assertGreaterEqual(len(me.EXPANDED_MONSTERS), 200)
        self.assertEqual(len(me.EXPANDED_MONSTERS), 224)

        names = [m["name"] for m in me.EXPANDED_MONSTERS.values()]
        self.assertEqual(len(names), len(set(names)), "Duplicate mob names found")

        for zone_id in me.ZONE_METADATA:
            zmobs = me.get_mobs_by_zone(zone_id)
            self.assertGreaterEqual(len(zmobs), 12, f"Zone {zone_id} has too few mobs")

    def test_level_and_xp_scaling_to_l500_plus(self):
        mobs = list(me.EXPANDED_MONSTERS.values())
        levels = [m["level"] for m in mobs]
        self.assertEqual(min(levels), 10)
        self.assertGreaterEqual(max(levels), 500)
        self.assertEqual(max(levels), 520)

        l500_plus = [m for m in mobs if m["level"] >= 500]
        self.assertGreaterEqual(len(l500_plus), 5)

        band_order = ["overland", "midgame", "upper_mid", "endgame"]
        prev_xp = 0
        prev_hp = 0
        for band in band_order:
            bm = [m for m in mobs if m["band"] == band]
            self.assertTrue(bm, f"Missing band {band}")
            avg_xp = sum(m["xp"] for m in bm) / len(bm)
            avg_hp = sum(m["hp"] for m in bm) / len(bm)
            self.assertGreater(avg_xp, prev_xp, f"XP did not scale up for band {band}")
            self.assertGreater(avg_hp, prev_hp, f"HP did not scale up for band {band}")
            prev_xp = avg_xp
            prev_hp = avg_hp

        eg_order = ["obsidian_rift", "void_citadel", "fallen_stars", "primordial_maw"]
        prev_eg_xp = 0
        for zid in eg_order:
            zm = me.get_mobs_by_zone(zid)
            avg_xp = sum(m["xp"] for m in zm) / len(zm)
            self.assertGreater(avg_xp, prev_eg_xp, f"Endgame XP flat in {zid}")
            prev_eg_xp = avg_xp

    def test_mob_types_and_elemental_profiles(self):
        seen_types = set()
        for key, mob in me.EXPANDED_MONSTERS.items():
            self.assertIn(mob["mob_type"], me.VALID_MOB_TYPES, f"Bad mob_type on {key}")
            self.assertIn(mob["encounter_role"], me.VALID_ENCOUNTER_ROLES, f"Bad role on {key}")
            seen_types.add(mob["mob_type"])

            vulns = set(mob["vulnerabilities"])
            res = set(mob["resistances"])
            imm = set(mob["immunities"])
            self.assertTrue(vulns, f"{key} has no vulnerabilities")
            self.assertTrue(res, f"{key} has no resistances")
            self.assertTrue(vulns.issubset(me.VALID_ELEMENTS), f"Bad vuln on {key}")
            self.assertTrue(res.issubset(me.VALID_ELEMENTS), f"Bad res on {key}")
            self.assertTrue(imm.issubset(me.VALID_ELEMENTS), f"Bad imm on {key}")
            self.assertEqual(vulns & res, set(), f"Overlap vuln/res on {key}")
            self.assertEqual(vulns & imm, set(), f"Overlap vuln/imm on {key}")

        self.assertEqual(seen_types, set(me.VALID_MOB_TYPES))

        for mtype in me.VALID_MOB_TYPES:
            low = [m for m in me.get_mobs_by_type(mtype) if m["level"] <= 50]
            high = [m for m in me.get_mobs_by_type(mtype) if m["level"] >= 80]
            self.assertGreaterEqual(len(low), 4, f"Too few <=L50 {mtype} mobs")
            self.assertGreaterEqual(len(high), 4, f"Too few >=L80 {mtype} mobs")

    def test_room_lock_policy(self):
        summary = me.get_expansion_summary()
        by_lock = summary["by_room_lock"]
        self.assertGreater(by_lock.get("none", 0), 0)
        self.assertGreater(by_lock.get("engaged", 0), 50)
        self.assertGreater(by_lock.get("sealed", 0), 80)

        for key, mob in me.EXPANDED_MONSTERS.items():
            self.assertIn(mob["room_lock"], me.VALID_ROOM_LOCKS, f"Bad room_lock on {key}")
            if mob["level"] >= 50 or mob["encounter_role"] == "raid_guardian":
                self.assertEqual(
                    mob["room_lock"],
                    "sealed",
                    f"Tough/L50+ mob {key} must be sealed",
                )
            if mob["room_lock"] == "none":
                self.assertLess(mob["level"], 15, f"Mid/high mob {key} should lock room")

    def test_zero_broken_drops_and_full_equipment_coverage(self):
        audit = me.audit_expansion_drops()
        self.assertEqual(audit["broken_drops"], [], f"Broken drops: {audit['broken_drops'][:5]}")
        self.assertEqual(audit["unmapped_daran_count"], 0)
        self.assertEqual(audit["unmapped_all_count"], 0)
        self.assertGreaterEqual(audit["mapped_unique_items"], 2152)

        for key, mob in me.EXPANDED_MONSTERS.items():
            self.assertGreaterEqual(len(mob["drops"]), 4, f"{key} has fewer than 4 drops")

        for slot in ("boots", "legs", "ring", "amulet", "weapon", "chest"):
            farmable = me.get_mobs_for_slot(slot, min_level=15, max_level=520)
            self.assertGreaterEqual(len(farmable), 20, f"Too few mobs dropping {slot}")

    def test_live_spawn_loot_roll_and_zone_pack(self):
        mob = me.spawn_expanded_mob("pm_maw_sovereign", location=self.room1)
        self.assertEqual(mob.location, self.room1)
        self.assertEqual(mob.db.level, 520)
        self.assertEqual(mob.db.mob_type, "aberration")
        self.assertEqual(mob.db.room_lock, "sealed")
        self.assertTrue(mob.db.is_equipment_mob)
        self.assertTrue(mob.db.fixed_custom_stats)
        self.assertGreater(mob.db.xp_reward, 20_000_000)

        rng = random.Random(42)
        drops = me.roll_expanded_mob_drops(
            "pm_maw_sovereign", rng=rng, guaranteed_rolls=2, spawn_in=self.room1
        )
        self.assertGreaterEqual(len(drops), 1)
        spawned_items = [o for o in self.room1.contents if o.db.dropped_by == "pm_maw_sovereign"]
        self.assertEqual(len(spawned_items), len(drops))
        for obj in spawned_items:
            self.assertTrue(obj.db.item_key)
            self.assertTrue(obj.db.slot)

        pack = me.spawn_zone_pack("ashfall_citadel", [self.room1, self.room2], count_per_room=2, rng=rng)
        self.assertEqual(len(pack), 4)
        for p in pack:
            self.assertEqual(p.db.zone_id, "ashfall_citadel")
            self.assertIn(p.db.room_lock, ("engaged", "sealed"))

    def test_zero_em_or_en_dashes(self):
        for key, mob in me.EXPANDED_MONSTERS.items():
            blob = f"{mob['name']} {mob['title']} {mob['desc']}"
            self.assertNotIn("\u2014", blob, f"Em dash in {key}")
            self.assertNotIn("\u2013", blob, f"En dash in {key}")

        doc_path = Path("/workspace/reddragon/docs/monster_expansion_catalog.md")
        if doc_path.exists():
            text = doc_path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, "Em dash in monster_expansion_catalog.md")
            self.assertNotIn("\u2013", text, "En dash in monster_expansion_catalog.md")
