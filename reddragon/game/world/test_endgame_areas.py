"""
Tests for the three mid-to-upper-mid tier areas (levels 30 to 50):
  1. Shattered Astral Wastes (L30 to L38, 100k to 450k XP)
  2. Blackspire Abyss (L36 to L44, 350k to 1.1M XP)
  3. Crown of the Storm Titans (L42 to L50, 800k to 3.0M XP)

Verifies room counts, graph connectivity, strict zero 2x2 grid blocks, all 39
monster species (XP scaling, vulnerabilities, resistances, stolen mechanics),
quests, achievements, magic loot, idempotent world building, and zero em/en
dashes across every module.
"""

from pathlib import Path

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import achievements
from world import area_blackspire_abyss as bsa
from world import area_shattered_astral_wastes as saw
from world import area_storm_titan_crown as stc
from world import monster_grading as mg


ALL_AREAS = [
    (saw, "ensure_shattered_astral_wastes_area", (30, 38), (100000, 450000)),
    (bsa, "ensure_blackspire_abyss_area", (36, 44), (350000, 1100000)),
    (stc, "ensure_storm_titan_crown_area", (42, 50), (800000, 3000000)),
]

CANONICAL_ELEMENTS = {
    "fire",
    "cold",
    "lightning",
    "acid",
    "poison",
    "holy",
    "psionic",
    "physical",
}


class _FixedRng:
    def __init__(self, roll=0.05):
        self.roll = roll

    def random(self):
        return self.roll

    def choice(self, seq):
        return seq[0]


class TestMidToUpperMidAreas(EvenniaTest):
    def test_room_counts_connectivity_and_zero_2x2_grids(self):
        total_rooms = 0
        for mod, _fn, _lvls, _xps in ALL_AREAS:
            report = mod.verify_graph()
            self.assertEqual(report["problems"], [], f"{mod.AREA_ID}: {report['problems']}")
            self.assertEqual(report["grid_blocks"], [], f"{mod.AREA_ID} had 2x2 grid blocks")
            self.assertGreaterEqual(report["total_rooms"], 50, mod.AREA_ID)
            self.assertLessEqual(report["total_rooms"], 70, mod.AREA_ID)
            self.assertEqual(report["reachable"], report["total_rooms"], mod.AREA_ID)
            self.assertGreaterEqual(len(report["by_region"]), 5, mod.AREA_ID)
            total_rooms += report["total_rooms"]

        self.assertGreaterEqual(total_rooms, 150)
        self.assertLessEqual(total_rooms, 210)

    def test_monster_roster_xp_elements_and_mechanics(self):
        total_species = 0
        seen_mechanics = set()
        for mod, _fn, (lvl_min, lvl_max), (xp_min, xp_max) in ALL_AREAS:
            self.assertGreaterEqual(len(mod.MONSTER_SPECS), 12, mod.AREA_ID)
            total_species += len(mod.MONSTER_SPECS)

            for mob_id, spec in mod.MONSTER_SPECS.items():
                self.assertGreaterEqual(spec["level"], lvl_min, mob_id)
                self.assertLessEqual(spec["level"], lvl_max, mob_id)
                self.assertGreaterEqual(spec["xp_reward"], xp_min, mob_id)
                self.assertLessEqual(spec["xp_reward"], xp_max, mob_id)
                self.assertGreater(spec["max_hp"], 1000, mob_id)

                vulns = spec.get("vulnerabilities") or {}
                resists = spec.get("resistances") or {}
                self.assertTrue(vulns, f"{mob_id} missing vulnerabilities")
                self.assertTrue(resists, f"{mob_id} missing resistances")
                for el, mult in vulns.items():
                    self.assertIn(el, CANONICAL_ELEMENTS, mob_id)
                    self.assertGreater(mult, 1.0, mob_id)
                for el, red in resists.items():
                    self.assertIn(el, CANONICAL_ELEMENTS, mob_id)
                    self.assertGreater(red, 0.0, mob_id)
                    self.assertLess(red, 1.0, mob_id)

                mechs = spec.get("mechanics") or []
                self.assertTrue(mechs, f"{mob_id} missing mechanics")
                for m in mechs:
                    self.assertIn(m, mod.MECHANIC_SPECS, f"{mob_id} unknown mechanic {m}")
                    seen_mechanics.add(m)

        self.assertGreaterEqual(total_species, 36)
        for required_mech in (
            "chain_lightning",
            "meteor_telegraph",
            "fear",
            "healer_priority",
            "spell_reflect",
            "conviction_aura",
            "mana_burn",
            "frost_nova_on_death",
            "extra_fast",
            "multishot",
            "volatile_flameblood",
            "bleeding_stacks",
            "proximity_shield",
            "delayed_overhead_slam",
            "poise_break_stagger",
            "grab_toss",
        ):
            self.assertIn(required_mech, seen_mechanics)

    def test_stolen_mechanics_and_grading_protection(self):
        rng = _FixedRng(roll=0.05)

        # 1. Shattered Astral Wastes boss: meteor telegraph, conviction, poise break, grading lock
        kalyx = saw.spawn_monster("archon_kalyx_unmoored", self.room1)
        self.assertTrue(kalyx.db.fixed_custom_stats)
        self.assertEqual(kalyx.db.xp_reward, 450000)
        mg.grade_monster(kalyx, area_id=saw.AREA_ID)
        mg.ensure_transition_grade(kalyx)
        self.assertEqual(kalyx.db.xp_reward, 450000)

        ev1 = saw.trigger_combat_round(kalyx, self.char1, party=[self.char1, self.char2], rng=rng)
        self.assertTrue(any(e["mechanic"] == "meteor_telegraph" and e.get("phase") == "telegraph" for e in ev1))
        ev2 = saw.trigger_combat_round(kalyx, self.char1, party=[self.char1, self.char2], rng=rng)
        self.assertTrue(any(e["mechanic"] == "meteor_telegraph" and e.get("phase") == "impact" for e in ev2))

        # Vulnerability vs resistance & poise break
        holy_hit = saw.trigger_on_damaged(kalyx, self.char1, 2000, dmg_type="holy")
        self.assertGreater(holy_hit["final_damage"], 2000)
        self.assertTrue(holy_hit["poise_broken"])
        stagger_hit = saw.trigger_on_damaged(kalyx, self.char1, 1000, dmg_type="fire")
        self.assertGreater(stagger_hit["final_damage"], 1000)

        # 2. Blackspire Abyss: bleeding stacks, proximity shield, spell reflect, volatile death
        knight = bsa.spawn_monster("furnace_mirror_knight", self.room1)
        bsa.trigger_combat_round(knight, self.char1, rng=rng)
        ranged = bsa.trigger_on_damaged(knight, self.char1, 200, dmg_type="fire", is_ranged=True)
        self.assertLess(ranged["final_damage"], 200)
        self.assertGreater(ranged["reflected_damage"], 0)

        flayer = bsa.spawn_monster("chain_flayer", self.room1)
        ev_bleed = bsa.trigger_combat_round(flayer, self.char1, rng=rng)
        self.assertTrue(any(e["mechanic"] == "bleeding_stacks" and e["stacks"] >= 1 for e in ev_bleed))

        imp = bsa.spawn_monster("cinder_imp_pack", self.room1)
        death_ev = bsa.trigger_on_death(imp, killer=self.char1)
        self.assertTrue(any(e["mechanic"] == "volatile_flameblood" for e in death_ev))

        # 3. Crown of the Storm Titans: delayed overhead slam, chain lightning, frost nova on death
        vornak = stc.spawn_monster("vornak_colosseum_champion", self.room1)
        slam1 = stc.trigger_combat_round(vornak, self.char1, rng=rng)
        self.assertTrue(any(e["mechanic"] == "delayed_overhead_slam" and e.get("phase") == "telegraph" for e in slam1))
        slam2 = stc.trigger_combat_round(vornak, self.char1, rng=rng)
        self.assertTrue(any(e["mechanic"] == "delayed_overhead_slam" and e.get("phase") == "impact" for e in slam2))

        squall = stc.spawn_monster("frost_squall_elemental", self.room1)
        squall_death = stc.trigger_on_death(squall, killer=self.char1)
        self.assertTrue(any(e["mechanic"] == "frost_nova_on_death" for e in squall_death))

    def test_quests_achievements_and_loot(self):
        total_quests = 0
        total_ach = 0
        rng = _FixedRng(roll=0.05)

        for mod, _fn, _lvls, _xps in ALL_AREAS:
            self.assertGreaterEqual(len(mod.QUESTS), 2, mod.AREA_ID)
            self.assertGreaterEqual(len(mod.ACHIEVEMENTS), 3, mod.AREA_ID)
            total_quests += len(mod.QUESTS)
            total_ach += len(mod.ACHIEVEMENTS)

            mod.register_achievements()
            for slug in mod.ACHIEVEMENTS:
                self.assertIn(slug, achievements.ACHIEVEMENTS)

            for mob_id in mod.MONSTER_SPECS:
                drops = mod.roll_loot(mob_id, rng=rng)
                self.assertTrue(drops, f"{mob_id} rolled no loot at roll=0.05")
                for slug in drops:
                    self.assertIn(slug, mod.ITEMS)
                    item = mod.spawn_item(slug, self.room1)
                    self.assertIsNotNone(item)
                    self.assertEqual(item.db.area_id, mod.AREA_ID)

        self.assertGreaterEqual(total_quests, 6)
        self.assertGreaterEqual(total_ach, 9)

    def test_idempotent_area_builders_and_outer_world_links(self):
        for mod, fn_name, _lvls, _xps in ALL_AREAS:
            anchor = create_object("typeclasses.rooms.Room", key=f"Anchor for {mod.AREA_ID}")
            anchor.db.room_id = mod.EXTERNAL_ANCHOR_IDS[0]

            builder = getattr(mod, fn_name)
            first = builder(anchor_room=anchor, batch_size=30, spawn_mobs=True, spawn_npcs=True)
            self.assertEqual(first["total_rooms"], len(mod.ROOMS))
            self.assertEqual(first["created_rooms"], len(mod.ROOMS))
            self.assertTrue(first["entry_linked"])
            self.assertGreater(first["spawned_mobs"], 30)
            self.assertEqual(first["npcs_spawned"], len(mod.NPC_SPECS))

            # Second call must be strictly idempotent
            second = builder(anchor_room=anchor, batch_size=30, spawn_mobs=True, spawn_npcs=True)
            self.assertEqual(second["created_rooms"], 0)
            self.assertEqual(second["updated_rooms"], len(mod.ROOMS))
            self.assertEqual(second["spawned_mobs"], 0)
            self.assertEqual(second["npcs_spawned"], 0)

    def test_zero_em_en_dashes_and_banned_tropes_across_files(self):
        world_dir = Path(__file__).resolve().parent
        for fname in (
            "area_shattered_astral_wastes.py",
            "area_blackspire_abyss.py",
            "area_storm_titan_crown.py",
            "test_endgame_areas.py",
        ):
            src = (world_dir / fname).read_text(encoding="utf-8")
            self.assertNotIn("\u2014", src, f"em dash found in {fname}")
            self.assertNotIn("\u2013", src, f"en dash found in {fname}")

        for mod, _fn, _lvls, _xps in ALL_AREAS:
            prose_chunks = []
            for spec in mod.ROOMS.values():
                prose_chunks.extend([spec["title"], spec["desc"]])
            for spec in mod.MONSTER_SPECS.values():
                prose_chunks.extend([spec["key"], spec["short_name"], spec["desc"]])
            for spec in mod.ITEMS.values():
                prose_chunks.extend([spec["key"], spec["attrs"]["desc"]])
            for spec in mod.QUESTS.values():
                prose_chunks.extend([spec["name"], spec["summary"]])
            for spec in mod.NPC_SPECS.values():
                prose_chunks.extend([spec["key"], spec["desc"]])
            for spec in mod.ACHIEVEMENTS.values():
                prose_chunks.extend([spec["name"], spec["how"], *spec["lines"]])

            for text in prose_chunks:
                low = text.lower()
                self.assertNotIn("0.9 m", low, f"banned measurement in {mod.AREA_ID}")
                self.assertNotIn("tight crevice", low, f"banned trope in {mod.AREA_ID}")
                self.assertNotIn("endgame", low, f"misframed 'endgame' in {mod.AREA_ID}")
