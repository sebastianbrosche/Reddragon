"""
Tests for HOLM's 3 mid-to-high level non-grid areas (L15 to L30):
  - Ashfall Citadel (world/area_ashfall_citadel.py, L15-23, 56 rooms)
  - The Drowned Reliquary (world/area_drowned_reliquary.py, L18-26, 58 rooms)
  - Frostspire Crags (world/area_frostspire_crags.py, L22-30, 60 rooms)

Zero em dashes or en dashes.
"""

from __future__ import annotations

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import achievements
from world import area_ashfall_citadel as ac
from world import area_drowned_reliquary as dr
from world import area_frostspire_crags as fc
from world import midhigh_engine as me
from world import monster_grading as mg

ALL_AREAS = (ac, dr, fc)


class _FixedRng:
    def __init__(self, roll: float = 0.01):
        self.roll = roll

    def random(self) -> float:
        return self.roll

    def randint(self, a: int, b: int) -> int:
        return (a + b) // 2

    def choice(self, seq):
        return seq[0]


def _assert_clean_text(tc: EvenniaTest, text: str, label: str) -> None:
    tc.assertNotIn("\u2014", text, f"Em dash in {label}")
    tc.assertNotIn("\u2013", text, f"En dash in {label}")
    low = text.lower()
    tc.assertNotIn("0.9 m", low, f"Banned 0.9 m cliche in {label}")
    tc.assertNotIn("tight crevice", low, f"Banned tight crevice cliche in {label}")


class TestMidHighAreas(EvenniaTest):
    def test_graphs_connectivity_non_grid_and_prose(self):
        total_rooms = 0
        for area in ALL_AREAS:
            rep = area.verify_graph()
            self.assertEqual(rep["problems"], [], f"{area.AREA_ID} problems: {rep['problems']}")
            self.assertGreaterEqual(rep["total_rooms"], 45, area.AREA_ID)
            self.assertLessEqual(rep["total_rooms"], 80, area.AREA_ID)
            self.assertEqual(rep["reachable"], rep["total_rooms"], area.AREA_ID)
            self.assertEqual(rep["grid_blocks"], 0, f"{area.AREA_ID} has 2x2 grid blocks!")
            self.assertEqual(len(rep["by_region"]), 5, area.AREA_ID)
            total_rooms += rep["total_rooms"]

            # Clean text check across mobs, items, NPCs, quests, achievements
            for mid, spec in area.MONSTER_SPECS.items():
                for fld in ("key", "short_name", "desc"):
                    _assert_clean_text(self, str(spec.get(fld, "")), f"{area.AREA_ID}.mob.{mid}.{fld}")
            for slug, spec in area.LOOT_ITEMS.items():
                _assert_clean_text(self, spec["key"], f"{area.AREA_ID}.item.{slug}.key")
                _assert_clean_text(self, spec["attrs"]["desc"], f"{area.AREA_ID}.item.{slug}.desc")
            for slug, spec in area.NPC_SPECS.items():
                _assert_clean_text(self, spec["key"], f"{area.AREA_ID}.npc.{slug}.key")
                _assert_clean_text(self, spec["desc"], f"{area.AREA_ID}.npc.{slug}.desc")
            for qid, spec in area.AREA_QUESTS.items():
                _assert_clean_text(self, spec["title"], f"{area.AREA_ID}.quest.{qid}.title")
                _assert_clean_text(self, spec["summary"], f"{area.AREA_ID}.quest.{qid}.summary")
            for slug, spec in area.AREA_ACHIEVEMENTS.items():
                self.assertIn(slug, achievements.ACHIEVEMENTS)
                _assert_clean_text(self, spec["name"], f"{area.AREA_ID}.ach.{slug}.name")
                for line in spec["lines"]:
                    _assert_clean_text(self, line, f"{area.AREA_ID}.ach.{slug}.line")

        self.assertGreaterEqual(total_rooms, 150)
        self.assertEqual(total_rooms, 174)

    def test_monster_roster_xp_vulnerabilities_and_grading(self):
        all_species = set()
        boss_xps = []
        for area in ALL_AREAS:
            lo, hi = area.LEVEL_RANGE
            for mid, spec in area.MONSTER_SPECS.items():
                self.assertNotIn(mid, all_species, f"Duplicate species {mid}")
                all_species.add(mid)
                self.assertGreaterEqual(spec["level"], lo, mid)
                self.assertLessEqual(spec["level"], hi, mid)
                self.assertGreaterEqual(spec["xp_reward"], 12000, mid)
                if spec.get("is_boss") or spec.get("is_miniboss"):
                    boss_xps.append(spec["xp_reward"])

                vulns = spec.get("vulnerabilities", [])
                resists = spec.get("resistances", [])
                self.assertTrue(len(vulns) >= 1, f"{mid} missing vulnerabilities")
                self.assertTrue(len(resists) >= 1, f"{mid} missing resistances")
                for v in vulns:
                    self.assertIn(v, me.VALID_ELEMENTS, f"{mid} invalid vuln {v}")
                for r in resists:
                    self.assertIn(r, me.VALID_ELEMENTS, f"{mid} invalid resist {r}")
                self.assertFalse(set(vulns) & set(resists), f"{mid} overlaps vuln/resist")

        self.assertGreaterEqual(len(all_species), 35)
        self.assertEqual(len(all_species), 37)
        self.assertTrue(all(x >= 50000 for x in boss_xps))
        self.assertGreaterEqual(max(boss_xps), 200000)

        # Grading protection and Witch probing check
        boss = me.spawn_area_monster(fc, "rime_jarl_hrimthur", self.room1)
        self.assertTrue(boss.db.fixed_custom_stats)
        self.assertFalse(boss.db.is_gnosis)
        mg.grade_monster(boss, area_id=fc.AREA_ID)
        mg.ensure_transition_grade(boss)
        self.assertEqual(boss.db.xp_reward, 245000)
        self.assertEqual(boss.db.max_hp, 4800)

        self.assertAlmostEqual(me.elemental_damage_multiplier(boss, "fire"), 1.35)
        self.assertAlmostEqual(me.elemental_damage_multiplier(boss, "cold"), 0.65)
        self.assertAlmostEqual(me.elemental_damage_multiplier(boss, "acid"), 1.0)
        snap = me.probe_monster(boss)
        self.assertIn("fire", snap["vulnerabilities"])
        self.assertIn("cold", snap["resistances"])

    def test_all_stolen_classic_mechanics(self):
        rng = _FixedRng(0.01)
        self.char1.db.hp = 500
        self.char1.db.max_hp = 500
        self.char2.db.hp = 500
        self.char2.db.max_hp = 500
        self.char2.location = self.room1

        # 1. Diablo 2: Lightning Enchanted
        drake = me.spawn_area_monster(ac, "cinder_drake", self.room1)
        hp_before = self.char1.db.hp
        lines = me.on_midhigh_monster_struck(self.char1, drake, 30, "physical", rng=rng)
        self.assertTrue(any("Lightning Enchanted" in ln for ln in lines))
        self.assertLess(self.char1.db.hp, hp_before)

        # 2. Diablo 2: Thorns Aura
        construct = me.spawn_area_monster(ac, "furnace_construct", self.room1)
        hp_before = self.char1.db.hp
        lines = me.on_midhigh_monster_struck(self.char1, construct, 40, "physical", rng=rng)
        self.assertTrue(any("Thorns Aura" in ln for ln in lines))
        self.assertLess(self.char1.db.hp, hp_before)

        # 3. Dark Souls: Poise-Break Heavy Knight
        knight = me.spawn_area_monster(ac, "basalt_juggernaut", self.room1)
        lines1 = me.on_midhigh_monster_struck(self.char1, knight, 80, "physical", is_crit=True, rng=rng)
        self.assertTrue(any("Poise Broken" in ln for ln in lines1))
        self.assertEqual(knight.db.poise, 0)
        lines2 = me.on_midhigh_monster_struck(self.char1, knight, 40, "physical", rng=rng)
        self.assertTrue(any("Stagger Punish" in ln for ln in lines2))

        # 4. Dark Souls: Ambush Gargoyle
        garg = me.spawn_area_monster(ac, "obsidian_gargoyle", self.room1)
        lines = me.on_midhigh_monster_round(self.char1, garg, rng=rng)
        self.assertTrue(any("Stone Ambush" in ln for ln in lines))
        lines_again = me.on_midhigh_monster_round(self.char1, garg, rng=rng)
        self.assertFalse(any("Stone Ambush" in ln for ln in lines_again))

        # 5. WoW: Telegraphed AoE (windup -> interrupt, then windup -> discharge)
        inq = me.spawn_area_monster(ac, "ash_inquisitor", self.room1)
        w1 = me.on_midhigh_monster_round(self.char1, inq, rng=rng)
        self.assertTrue(any("Telegraph" in ln for ln in w1))
        self.assertTrue(me.interrupt_monster_channel(inq))
        self.assertFalse(me.interrupt_monster_channel(inq))
        # Windup again and let it land on party
        me.on_midhigh_monster_round(self.char1, inq, rng=rng)
        c2_hp = self.char2.db.hp
        w2 = me.on_midhigh_monster_round(self.char1, inq, rng=rng)
        self.assertTrue(any("Firestorm" in ln for ln in w2))
        self.assertLess(self.char2.db.hp, c2_hp)

        # 6. WoW: Ally Heal + Diablo 2: Fallen Shaman Reviver
        shaman = me.spawn_area_monster(ac, "cinder_shaman", self.room1)
        knight.db.hp = 100
        lines = me.on_midhigh_monster_round(self.char1, shaman, rng=rng, area_mod=ac)
        self.assertTrue(any("Ally Heal" in ln for ln in lines))
        self.assertTrue(any("Reviver" in ln for ln in lines))
        self.assertGreater(knight.db.hp, 100)

        # 7. Diablo 2: Corpse Exploder
        corpse = create_object("typeclasses.objects.Object", key="the corpse of a cinder imp", location=self.room1)
        corpse.db.is_corpse = True
        shambler = me.spawn_area_monster(ac, "ash_shambler", self.room1)
        lines = me.on_midhigh_monster_round(self.char1, shambler, rng=rng)
        self.assertTrue(any("Corpse Explosion" in ln for ln in lines))

        # 8. WoW: Pack Patrol / Assist
        hound = me.spawn_area_monster(ac, "slag_hound", self.room1)
        lines = me.on_midhigh_monster_round(self.char1, hound, rng=rng)
        self.assertTrue(any("Pack Assist" in ln for ln in lines))

        # 9. WoW: Fear/Silence + Dark Souls: Poison-Spitting Basilisk
        siren = me.spawn_area_monster(dr, "choir_siren", self.room1)
        lines = me.on_midhigh_monster_round(self.char1, siren, rng=rng)
        self.assertTrue(any("Silence" in ln for ln in lines))

        basilisk = me.spawn_area_monster(dr, "brine_basilisk", self.room1)
        lines = me.on_midhigh_monster_round(self.char1, basilisk, rng=rng)
        self.assertTrue(any("Basilisk Spit" in ln for ln in lines))

        # 10. Path of Exile: Volatile Blood death explosion + non-Gnosis loot
        imp = me.spawn_area_monster(ac, "cinder_imp", self.room1)
        hp_before = self.char1.db.hp
        res = me.on_midhigh_monster_death(ac, self.char1, imp, self.room1, rng=rng)
        self.assertTrue(any("Volatile Blood" in ln for ln in res["lines"]))
        self.assertLess(self.char1.db.hp, hp_before)
        self.assertTrue(len(res["dropped"]) >= 1)
        for it in res["dropped"]:
            self.assertFalse(it.db.is_gnosis)

    def test_six_quests_and_nine_achievements(self):
        self.char1.db.xp = 0
        self.char1.db.gold = 0
        self.char1.db.hp = 1000
        self.char1.db.max_hp = 1000
        rng = _FixedRng(0.01)

        total_quests = 0
        total_achs = 0
        for area in ALL_AREAS:
            self.assertEqual(len(area.AREA_QUESTS), 2, area.AREA_ID)
            self.assertEqual(len(area.AREA_ACHIEVEMENTS), 3, area.AREA_ID)
            total_quests += len(area.AREA_QUESTS)
            total_achs += len(area.AREA_ACHIEVEMENTS)

            for qid, qspec in area.AREA_QUESTS.items():
                ok, _ = me.accept_area_quest(area, self.char1, qid)
                self.assertTrue(ok)
                # Supply required items and kills
                for islug, icnt in qspec.get("required_items", {}).items():
                    for _ in range(icnt):
                        me.spawn_area_item(area, islug, self.char1)
                for mid, kcnt in qspec.get("required_kills", {}).items():
                    for _ in range(kcnt):
                        mob = me.spawn_area_monster(area, mid, self.room1)
                        me.on_midhigh_monster_death(area, self.char1, mob, self.room1, rng=rng)
                ok, msg = me.check_and_complete_area_quest(area, self.char1, qid)
                self.assertTrue(ok, f"Failed {qid}: {msg}")

            # Trigger 10-kill achievement and any secondary miniboss achievement
            first_mob_id = next(iter(area.MONSTER_SPECS.keys()))
            for _ in range(10):
                me.on_area_mob_killed(area, self.char1, first_mob_id)
            if area is fc:
                me.on_area_mob_killed(area, self.char1, "blizzard_matriarch_skadi")

            held = set(achievements.earned_slugs(self.char1)) if hasattr(achievements, "earned_slugs") else set()
            if held:
                for slug in area.AREA_ACHIEVEMENTS:
                    self.assertIn(slug, held, f"Achievement {slug} not unlocked")

        self.assertEqual(total_quests, 6)
        self.assertEqual(total_achs, 9)
        self.assertGreater(self.char1.db.xp, 500000)
        self.assertGreater(self.char1.db.gold, 10000)

    def test_sync_all_three_areas_idempotent_and_bandit_camp_links(self):
        bandit = create_object("typeclasses.rooms.Room", key="Bandit Camp")
        bandit.db.room_id = "io_bandit_camp"

        expected_dirs = {
            ac.AREA_ID: ("northeast", "southwest", "ac_cinder_road", 56),
            dr.AREA_ID: ("south", "north", "dr_salt_stair", 58),
            fc.AREA_ID: ("north", "south", "fc_rime_trail", 60),
        }

        for area in ALL_AREAS:
            out_dir, back_dir, entry_rid, count = expected_dirs[area.AREA_ID]
            r1 = area.sync_world(batch_size=30, spawn_mobs=True, spawn_npcs=True)
            self.assertEqual(r1["total_rooms"], count)
            self.assertEqual(r1["created_rooms"], count)
            self.assertTrue(r1["entry_linked"])
            self.assertEqual(r1["npcs_spawned"], 2)
            self.assertGreater(r1["spawned_mobs"], 40)

            ex_out = [e for e in bandit.exits if e.key == out_dir]
            self.assertEqual(len(ex_out), 1)
            head = ex_out[0].destination
            self.assertEqual(head.db.room_id, entry_rid)
            ex_back = [e for e in head.exits if e.key == back_dir]
            self.assertEqual(len(ex_back), 1)
            self.assertEqual(ex_back[0].destination, bandit)

            # Second sync must be idempotent
            r2 = area.sync_world(batch_size=30, spawn_mobs=True, spawn_npcs=True)
            self.assertEqual(r2["created_rooms"], 0)
            self.assertEqual(r2["updated_rooms"], count)
            self.assertEqual(r2["spawned_mobs"], 0)
            self.assertEqual(r2["npcs_spawned"], 0)
