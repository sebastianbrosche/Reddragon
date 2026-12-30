"""
Tests for HOLM's 4 true endgame high-tier zones (Levels 80 to 520, 1.5M to 25M XP):
- The Obsidian Rift (L80 to L150)
- The Void-Torn Citadel (L150 to L260)
- Throne of Fallen Stars (L260 to L380)
- The Primordial Maw (L380 to L520)

Verifies room counts, graph connectivity, paired exits, zero 2x2 cardinal grid
blocks, 40+ monster species scaling to L500+ and 20M+ XP, explicit vulnerabilities
and resistances, stolen endgame combat mechanics, 8 Task-Point overcap quests,
12 achievements, idempotent DB builders, and zero em/en dashes.
"""

from pathlib import Path
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import area_obsidian_rift as zone1
from world import area_void_citadel as zone2
from world import area_fallen_stars as zone3
from world import area_primordial_maw as zone4

ALL_ZONES = (
    (zone1, "ensure_obsidian_rift_area", "on_rift_monster_round", 44, 80, 150, 1500000, 4000000),
    (zone2, "ensure_void_citadel_area", "on_citadel_monster_round", 45, 150, 260, 3500000, 8000000),
    (zone3, "ensure_fallen_stars_area", "on_stars_monster_round", 45, 260, 380, 7000000, 14000000),
    (zone4, "ensure_primordial_maw_area", "on_maw_monster_round", 46, 380, 520, 12000000, 25000000),
)


class _DeterministicRng:
    def random(self):
        return 0.05

    def randint(self, a, b):
        return (a + b) // 2


class TestL500EndgameZones(EvenniaTest):
    def test_graphs_connectivity_and_zero_2x2_grids(self):
        total_rooms = 0
        for mod, _, _, expected_rooms, _, _, _, _ in ALL_ZONES:
            report = mod.verify_graph()
            self.assertEqual(report["problems"], [], f"{mod.AREA_ID} problems: {report['problems']}")
            self.assertEqual(report["total_rooms"], expected_rooms)
            self.assertEqual(report["reachable"], expected_rooms)
            self.assertEqual(report["grid_blocks"], 0)
            self.assertEqual(len(report["by_region"]), 6)
            total_rooms += report["total_rooms"]
        self.assertGreaterEqual(total_rooms, 160)
        self.assertLessEqual(total_rooms, 200)
        self.assertEqual(total_rooms, 180)

    def test_monster_roster_l500_ceiling_and_20m_xp(self):
        total_species = 0
        max_level = 0
        max_xp = 0
        l500_plus = []
        xp_20m_plus = []
        required_mechanics = {
            "phase_shift",
            "telegraphed_aoe",
            "elemental_vuln_rotation",
            "tank_buster_cleave",
            "reflect_aura",
            "corpse_detonation",
            "healer_summoner_pack",
            "enrage_timer",
        }
        seen_mechanics = set()

        for mod, _, _, _, lvl_min, lvl_max, xp_min, xp_max in ALL_ZONES:
            specs = mod.MONSTER_SPECS
            total_species += len(specs)
            zone_lvls = [s["level"] for s in specs.values()]
            zone_xps = [s["xp"] for s in specs.values()]
            self.assertGreaterEqual(min(zone_lvls), lvl_min)
            self.assertLessEqual(max(zone_lvls), lvl_max)
            self.assertGreaterEqual(min(zone_xps), xp_min)
            self.assertLessEqual(max(zone_xps), xp_max)

            for mid, spec in specs.items():
                self.assertTrue(spec["vulnerabilities"], f"{mid} missing vulnerabilities")
                self.assertTrue(spec["resistances"], f"{mid} missing resistances")
                self.assertTrue(spec["mechanics"], f"{mid} missing mechanics")
                self.assertEqual(spec["xp"], spec["xp_reward"])
                seen_mechanics.update(spec["mechanics"])
                max_level = max(max_level, spec["level"])
                max_xp = max(max_xp, spec["xp"])
                if spec["level"] >= 500:
                    l500_plus.append((mid, spec["level"], spec["xp"]))
                if spec["xp"] >= 20000000:
                    xp_20m_plus.append((mid, spec["level"], spec["xp"]))

        self.assertGreaterEqual(total_species, 40)
        self.assertEqual(total_species, 45)
        self.assertGreaterEqual(max_level, 500)
        self.assertGreaterEqual(max_xp, 20000000)
        self.assertGreaterEqual(len(l500_plus), 3)
        self.assertGreaterEqual(len(xp_20m_plus), 3)
        self.assertTrue(required_mechanics.issubset(seen_mechanics))

    def test_task_point_quests_and_achievements(self):
        total_quests = 0
        total_achievements = 0
        total_tp = 0

        self.char1.db.xp = 0
        self.char1.db.gold = 0
        self.char1.db.task_points = 0
        self.char1.db.completed_endgame_quests = []

        for mod, _, _, _, _, _, _, _ in ALL_ZONES:
            self.assertEqual(len(mod.QUESTS), 2)
            self.assertEqual(len(mod.ACHIEVEMENTS), 3)
            total_quests += len(mod.QUESTS)
            total_achievements += len(mod.ACHIEVEMENTS)

            for qid, qspec in mod.QUESTS.items():
                self.assertIn(qspec["giver_room"], mod.ROOMS)
                tp = qspec["rewards"]["task_points"]
                self.assertGreater(tp, 0)
                res1 = mod.grant_quest_completion(self.char1, qid)
                self.assertTrue(res1["awarded"])
                self.assertEqual(res1["task_points_gained"], tp)
                # Idempotent: cannot claim twice
                res2 = mod.grant_quest_completion(self.char1, qid)
                self.assertFalse(res2["awarded"])
                total_tp += tp

            for aslug, aspec in mod.ACHIEVEMENTS.items():
                self.assertTrue(aspec["name"])
                self.assertTrue(aspec["lines"])
                self.assertGreater(aspec["task_points"], 0)

        self.assertEqual(total_quests, 8)
        self.assertEqual(total_achievements, 12)
        self.assertEqual(self.char1.db.task_points, total_tp)
        self.assertGreaterEqual(total_tp, 300)

    def test_idempotent_builders_and_combat_mechanics(self):
        rng = _DeterministicRng()
        for mod, builder_name, hook_name, expected_rooms, _, _, _, _ in ALL_ZONES:
            builder = getattr(mod, builder_name)
            first = builder(spawn_mobs=True)
            self.assertEqual(first["rooms_total"], expected_rooms)
            self.assertEqual(first["created_rooms"], expected_rooms)
            self.assertGreater(first["created_exits"], expected_rooms)
            self.assertGreater(first["created_mobs"], 20)

            # Second run must be 100% idempotent
            second = builder(spawn_mobs=True)
            self.assertEqual(second["rooms_total"], expected_rooms)
            self.assertEqual(second["created_rooms"], 0)
            self.assertEqual(second["created_exits"], 0)
            self.assertEqual(second["created_mobs"], 0)

            # Exercise boss combat mechanics (Abjurer ward vs unwarded + Witch vuln rotation)
            boss_id = next(mid for mid, s in mod.MONSTER_SPECS.items() if s.get("is_boss"))
            boss = create_object("typeclasses.monsters.Monster", key=mod.MONSTER_SPECS[boss_id]["key"])
            boss.db.short_name = mod.MONSTER_SPECS[boss_id]["short_name"]
            boss.db.max_hp = mod.MONSTER_SPECS[boss_id]["max_hp"]
            boss.db.hp = boss.db.max_hp // 3  # Trigger phase shift
            boss.db.mechanics = list(mod.MONSTER_SPECS[boss_id]["mechanics"])
            boss.db.vulnerabilities = list(mod.MONSTER_SPECS[boss_id]["vulnerabilities"])

            self.char1.db.hp = 50000
            self.char1.ndb.abjurer_ward_active = True
            hook = getattr(mod, hook_name)
            all_lines = []
            for _ in range(4):
                all_lines.extend(hook(self.char1, boss, rng=rng))
            joined = " ".join(all_lines)
            self.assertIn("Phase 2", joined)
            self.assertIn("Witch probe", joined)
            self.assertIn("Abjurer ward", joined)
            boss.delete()

    def test_zero_em_or_en_dashes_in_source_files(self):
        world_dir = Path(__file__).resolve().parent
        for fname in (
            "area_obsidian_rift.py",
            "area_void_citadel.py",
            "area_fallen_stars.py",
            "area_primordial_maw.py",
            "test_l500_zones.py",
        ):
            content = (world_dir / fname).read_text(encoding="utf-8")
            self.assertNotIn("\u2014", content, f"Em dash found in {fname}")
            self.assertNotIn("\u2013", content, f"En dash found in {fname}")
        # Check all prose fields across rooms, monsters, quests, and achievements for banned cliches
        for mod, _, _, _, _, _, _, _ in ALL_ZONES:
            for rid, spec in mod.ROOMS.items():
                for fld in ("title", "desc", "examine"):
                    low = str(spec.get(fld, "")).lower()
                    self.assertNotIn("0.9 m", low, f"Banned cliche in {rid}.{fld}")
                    self.assertNotIn("tight crevice", low, f"Banned cliche in {rid}.{fld}")
            for mid, spec in mod.MONSTER_SPECS.items():
                low = str(spec.get("desc", "")).lower()
                self.assertNotIn("0.9 m", low, f"Banned cliche in {mid}")
                self.assertNotIn("tight crevice", low, f"Banned cliche in {mid}")
