"""Focused tests for The Long Fields Farmland (level 10 to 20 area)."""

from collections import Counter, deque
import random

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import achievements, farmland, farmland_data, farmland_loot, farmland_quests, monster_grading


class TestFarmlandGraph(EvenniaTest):
    def test_graph_connectivity_and_zone_counts(self):
        rooms = farmland_data.build_farmland_graph()
        self.assertGreaterEqual(len(rooms), 350)
        zones = Counter(r["zone"] for r in rooms.values())
        # Pastures redesigned 31 Dec 2026: a network of about 69 named rooms, not a grid.
        self.assertGreaterEqual(zones["pastures"], 60)
        self.assertLessEqual(zones["pastures"], 120)
        self.assertGreaterEqual(zones["farmstead"], 35)
        self.assertGreaterEqual(zones["poultry"], 70)
        self.assertGreaterEqual(zones["livestock"], 75)
        self.assertGreaterEqual(zones["warren"], 50)
        self.assertGreaterEqual(zones["cursed"], 40)

        # BFS from farm_gate: 0 orphans
        seen = {"farm_gate"}
        q = deque(["farm_gate"])
        while q:
            cur = q.popleft()
            for d, dst in rooms[cur]["exits"].items():
                self.assertIn(dst, rooms, f"Broken exit {cur} -> {d} -> {dst}")
                if dst not in seen:
                    seen.add(dst)
                    q.append(dst)
        self.assertEqual(len(seen), len(rooms), "Found orphan rooms in farmland")

        # Every exit paired bidirectionally
        for k, r in rooms.items():
            for d, dst in r["exits"].items():
                self.assertIn(k, rooms[dst]["exits"].values(), f"Unpaired exit {k} -({d})-> {dst}")

        # Far southeast edge room exists and is reachable
        self.assertIn(farmland_data.SE_SWAMP_EDGE_KEY, seen)

    def test_pastures_are_not_a_square_grid(self):
        from world.farmland_pasture_layout import NEW_PASTURE_LANDMARKS, PASTURE_ROOMS

        rooms = farmland_data.build_farmland_graph()
        pasture = {k: r for k, r in rooms.items() if r["zone"] == "pastures"}
        self.assertEqual(set(pasture), set(PASTURE_ROOMS))
        # Every pasture title is its own
        titles = Counter(r["title"] for r in pasture.values())
        self.assertEqual([t for t, c in titles.items() if c > 1], [])
        # Not a grid: fewer than half the rooms have four exits, and dead ends exist
        four = sum(1 for r in pasture.values() if len(r["exits"]) >= 4)
        self.assertLess(four, len(pasture) / 2)
        dead_ends = [k for k, r in pasture.items() if len(r["exits"]) == 1]
        self.assertGreaterEqual(len(dead_ends), 6)
        # Rewarding dead ends: each is a landmark or the swamp edge
        for k in dead_ends:
            self.assertTrue(PASTURE_ROOMS[k][5], k)
        for k in NEW_PASTURE_LANDMARKS:
            self.assertIn(k, pasture)
        # Loops exist (more links than a tree)
        links = sum(len(r["exits"]) for r in pasture.values()) / 2
        self.assertGreater(links, len(pasture) - 1 + 5)

    def test_prose_hygiene_no_dashes_or_hard_wraps(self):
        rooms = farmland_data.build_farmland_graph()
        for r in rooms.values():
            for text in (r["title"], r["desc"]):
                self.assertNotIn("\u2014", text)
                self.assertNotIn("\u2013", text)
                self.assertNotIn("\n", text)
        for m in farmland_data.MOBS.values():
            for text in [m["key"], m["desc"]] + list(m.get("taunts") or []):
                self.assertNotIn("\u2014", text)
                self.assertNotIn("\u2013", text)


class TestFarmlandMobsLootQuests(EvenniaTest):
    def test_mob_xp_hp_bands_and_grading_protection(self):
        mobs = farmland_data.MOBS
        # Check horse stats: 5k-6k XP, 100-200 HP for standard pasture horses
        for hk in ("grazing_mare", "dappled_gelding", "chestnut_ploughhorse", "iron_shod_stallion"):
            spec = mobs[hk]
            self.assertGreaterEqual(spec["xp"], 5000)
            self.assertLessEqual(spec["xp"], 6000)
            self.assertGreaterEqual(spec["hp"], 100)
            self.assertLessEqual(spec["hp"], 200)

        # Check goblin XP around 12k
        for gk in ("goblin_chicken_thief", "goblin_pitchfork_raider", "goblin_hex_slinger", "goblin_iron_pot_bruiser"):
            self.assertGreaterEqual(mobs[gk]["xp"], 11500)
            self.assertLessEqual(mobs[gk]["xp"], 12500)

        # Spawn a horse and verify monster_grading does NOT overwrite fixed stats
        mon = farmland.spawn_farmland_mob("dappled_gelding", location=self.room1, slot_id="test_slot_1")
        self.assertEqual(mon.db.xp_reward, 5400)
        self.assertEqual(mon.db.max_hp, 145)
        monster_grading.grade_monster(mon, area_id="farmland")
        self.assertEqual(mon.db.xp_reward, 5400)
        self.assertEqual(mon.db.max_hp, 145)

    def test_magical_loot_drops_and_gnosis_exclusion(self):
        # Boss guarantees Tier 3 magical charm/ring/amulet
        boss = farmland.spawn_farmland_mob("warboss_grubsnout", location=self.room1)
        corpse = create_object("typeclasses.monsters.Corpse", key="corpse of Warboss Grubsnout", location=self.room1)
        item = farmland_loot.drop_farm_loot_in_corpse(boss, corpse, rng=random.Random(42))
        self.assertIsNotNone(item)
        self.assertTrue(item.db.magic)
        self.assertTrue(item.db.jewelry)
        self.assertIn(item.db.jewelry_kind, ("ring", "amulet", "charm"))
        self.assertTrue(dict(item.db.jewel_bonuses))

        # Gnosis mob NEVER gets farmland magical loot
        gnosis_mob = farmland.spawn_farmland_mob("warboss_grubsnout", location=self.room1)
        gnosis_mob.db.newbie_area_id = "newbie_forest"
        corpse2 = create_object("typeclasses.monsters.Corpse", key="corpse of gnosis mob", location=self.room1)
        item2 = farmland_loot.drop_farm_loot_in_corpse(gnosis_mob, corpse2, rng=random.Random(42))
        self.assertIsNone(item2)

    def test_all_four_quests_and_achievements(self):
        # Register check for all 7 achievements
        for slug in (
            "farm_poultry_menace",
            "farm_chicken_centurion",
            "farm_horse_breaker",
            "farm_horse_centurion",
            "farm_goblin_exterminator",
            "farm_warboss_slayer",
            "farm_reaper_banisher",
        ):
            self.assertIn(slug, achievements.ACHIEVEMENTS)

        room_map = {
            "farm_porch": self.room1,
            "farm_kitchen": self.room1,
            "farm_horse_gate": self.room1,
            "warren_livestock_pen": self.room1,
        }
        farmland_quests.ensure_quest_npcs(room_map)
        npcs = {o.db.farmland_npc_id: o for o in self.room1.contents if o.db.farmland_npc_id}
        self.assertEqual(len(npcs), 4)

        char = self.char1
        char.db.xp = 0
        char.db.gold = 0

        # Quest 1: Missing Prize Ram
        self.assertTrue(farmland_quests.try_farmland_talk(char, npcs["farmer_bramwell"]))
        self.assertEqual(char.db.quest_farm_ram_status, "active")
        self.assertTrue(farmland_quests.try_farmland_talk(char, npcs["prize_ram_barnaby"]))
        self.assertTrue(char.db.quest_farm_ram_rescued)
        self.assertTrue(farmland_quests.try_farmland_talk(char, npcs["farmer_bramwell"]))
        self.assertEqual(char.db.quest_farm_ram_status, "complete")
        self.assertEqual(char.db.xp, 8000)

        # Quest 2: Clear the Goblin Warren
        self.assertTrue(farmland_quests.try_farmland_talk(char, npcs["farmer_bramwell"], topic="goblin"))
        self.assertEqual(char.db.quest_farm_warren_status, "active")
        gob = farmland.spawn_farmland_mob("goblin_pitchfork_raider", location=self.room1)
        boss = farmland.spawn_farmland_mob("warboss_grubsnout", location=self.room1)
        for _ in range(farmland_quests.GOBLIN_KILL_TARGET):
            farmland_quests.on_mob_killed(char, gob)
        farmland_quests.on_mob_killed(char, boss)
        self.assertTrue(farmland_quests.try_farmland_talk(char, npcs["farmer_bramwell"]))
        self.assertEqual(char.db.quest_farm_warren_status, "complete")

        # Quest 3: The Cursed Furrow
        self.assertTrue(farmland_quests.try_farmland_talk(char, npcs["hilda_bramwell"]))
        crow = farmland.spawn_farmland_mob("blight_crow", location=self.room1)
        reaper = farmland.spawn_farmland_mob("hollow_reaper", location=self.room1)
        for _ in range(farmland_quests.BLIGHT_KILL_TARGET):
            farmland_quests.on_mob_killed(char, crow)
        farmland_quests.on_mob_killed(char, reaper)
        self.assertTrue(farmland_quests.try_farmland_talk(char, npcs["hilda_bramwell"]))
        self.assertEqual(char.db.quest_farm_cursed_status, "complete")

        # Quest 4: The Iron-Shod Stallion
        self.assertTrue(farmland_quests.try_farmland_talk(char, npcs["stablehand_joric"]))
        horse = farmland.spawn_farmland_mob("grazing_mare", location=self.room1)
        th = farmland.spawn_farmland_mob("old_thunderhoof", location=self.room1)
        for _ in range(farmland_quests.HORSE_KILL_TARGET):
            farmland_quests.on_mob_killed(char, horse)
        farmland_quests.on_mob_killed(char, th)
        self.assertTrue(farmland_quests.try_farmland_talk(char, npcs["stablehand_joric"]))
        self.assertEqual(char.db.quest_farm_stallion_status, "complete")

        # Quest log lines render all 4
        log = farmland_quests.farmland_quest_log_lines(char)
        self.assertEqual(len(log), 4)
