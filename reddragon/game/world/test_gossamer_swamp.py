"""
Tests for The Gossamer Fen (far southeast party swamp, levels 15 to 20).
"""

import random
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import achievements
from world import gossamer_swamp as gs
from world import gossamer_swamp_map as sm
from world import gossamer_swamp_quests as gsq
from world import jeweler
from world import monster_grading as mg
from world import quests as main_quests


class _FixedRng:
    """Deterministic RNG for testing probabilistic swamp mechanics."""
    def __init__(self, roll=0.01):
        self.roll = roll

    def random(self):
        return self.roll

    def randint(self, a, b):
        return (a + b) // 2

    def choice(self, seq):
        return seq[0]


class TestGossamerSwamp(EvenniaTest):
    def test_map_graph_connectivity_and_no_dashes(self):
        report = sm.verify_graph()
        self.assertEqual(report["total_rooms"], 212)
        self.assertEqual(report["reachable"], 212)
        self.assertEqual(report["problems"], [])
        self.assertEqual(len(report["by_region"]), 8)

        # Ensure zero em/en dashes across mobs, items, NPCs, and swamp achievements
        for spec in gs.MONSTER_SPECS.values():
            for fld in ("key", "short_name", "desc"):
                self.assertNotIn("\u2014", str(spec.get(fld, "")))
                self.assertNotIn("\u2013", str(spec.get(fld, "")))
        for spec in gs.SWAMP_ITEMS.values():
            self.assertNotIn("\u2014", spec["key"])
            self.assertNotIn("\u2013", spec["key"])
            self.assertNotIn("\u2014", spec["attrs"]["desc"])
            self.assertNotIn("\u2013", spec["attrs"]["desc"])
        for slug in (
            "fen_wayfarer", "wisp_proof", "classic_trio_slayer",
            "bog_breaker", "drowned_sovereign_bane", "first_drowned_sovereign",
        ):
            self.assertIn(slug, achievements.ACHIEVEMENTS)
            spec = achievements.ACHIEVEMENTS[slug]
            for line in spec["lines"]:
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)

    def test_monster_xp_and_grading_protection(self):
        self.assertEqual(len(gs.MONSTER_SPECS), 16)
        for mob_id, spec in gs.MONSTER_SPECS.items():
            self.assertGreaterEqual(spec["level"], 15, mob_id)
            self.assertLessEqual(spec["level"], 20, mob_id)
            self.assertGreaterEqual(spec["xp_reward"], 10000, mob_id)
            self.assertLessEqual(spec["xp_reward"], 20000, mob_id)
            self.assertGreaterEqual(spec["max_hp"], 420, mob_id)

        mob = gs.spawn_swamp_monster("vaelgrath_drowned_sovereign", self.room1)
        self.assertTrue(mob.db.fixed_custom_stats)
        self.assertEqual(mob.db.xp_reward, 20000)
        self.assertEqual(mob.db.max_hp, 2200)
        mg.grade_monster(mob, area_id="gossamer_swamp")
        mg.ensure_transition_grade(mob)
        self.assertEqual(mob.db.xp_reward, 20000)
        self.assertEqual(mob.db.max_hp, 2200)
        self.assertEqual(mob.db.dmg_min, 44)
        self.assertEqual(mob.db.dmg_max, 66)

    def test_sync_world_idempotent_and_external_link(self):
        # Create a stand-in Bandit Camp room in the test DB
        bandit = create_object("typeclasses.rooms.Room", key="Bandit Camp")
        bandit.db.room_id = "io_bandit_camp"

        res1 = gs.sync_swamp_world(batch_size=40, spawn_mobs=True, spawn_npcs=True)
        self.assertEqual(res1["total_rooms"], 212)
        self.assertEqual(res1["created_rooms"], 212)
        self.assertTrue(res1["entry_linked"])
        self.assertEqual(res1["npcs_spawned"], 3)
        self.assertGreater(res1["spawned_mobs"], 200)

        # Verify Bandit Camp connects southeast -> Head of the Sunken Causeway -> northwest -> Bandit Camp
        se_exits = [e for e in bandit.exits if e.key == "southeast"]
        self.assertEqual(len(se_exits), 1)
        head = se_exits[0].destination
        self.assertEqual(head.db.room_id, "gs_causeway_head")
        nw_exits = [e for e in head.exits if e.key == "northwest"]
        self.assertEqual(len(nw_exits), 1)
        self.assertEqual(nw_exits[0].destination, bandit)

        # Re-sync must be idempotent
        res2 = gs.sync_swamp_world(batch_size=40, spawn_mobs=True, spawn_npcs=True)
        self.assertEqual(res2["created_rooms"], 0)
        self.assertEqual(res2["updated_rooms"], 212)
        self.assertEqual(res2["spawned_mobs"], 0)
        self.assertEqual(res2["npcs_spawned"], 0)

    def test_special_mechanics_poison_drain_drag_wisp_and_tank(self):
        # 1. Poison Bog + Antivenom Charm
        bog_room = create_object("typeclasses.rooms.Room", key="Test Poison Bog")
        bog_room.db.area_id = sm.AREA_ID
        bog_room.db.poison_bog = True
        bog_room.db.swamp_region = "hummocks"

        self.char1.db.hp = 200
        self.char1.db.max_hp = 200
        self.char1.db.con = 12
        gs.on_room_enter(self.char1, bog_room)
        dmg_without = 200 - self.char1.db.hp
        self.assertGreaterEqual(dmg_without, 4)

        gs.spawn_swamp_item("tamsin_antivenom_charm", self.char1)
        self.assertTrue(gs.has_antivenom_charm(self.char1))

        # 2. Blood Drain
        leech = gs.spawn_swamp_monster("fen_leech_swarm", self.room1)
        leech.db.hp = 300
        self.char1.location = self.room1
        self.char1.db.hp = 200
        self.char1.db.ep = 100
        lines = gs.on_swamp_monster_round(self.char1, leech, rng=_FixedRng(0.05))
        self.assertTrue(any("Blood Drain" in ln for ln in lines))
        self.assertLess(self.char1.db.hp, 200)
        self.assertLess(self.char1.db.ep, 100)
        self.assertGreater(leech.db.hp, 300)

        # 3. Drag Under (solo pins, party breaks free!)
        lurker = gs.spawn_swamp_monster("mire_lurker", self.room1)
        self.char2.location = self.room2  # solo first
        self.char1.db.hp = 200
        lines_solo = gs.on_swamp_monster_round(self.char1, lurker, rng=_FixedRng(0.05))
        self.assertTrue(any("Drag Under" in ln for ln in lines_solo))
        self.assertTrue(gs.is_dragged_under(self.char1))

        # Now bring party ally into room
        self.char1.ndb.swamp_dragged_until = 0
        self.char2.location = self.room1
        self.char2.db.hp = 200
        lines_party = gs.on_swamp_monster_round(self.char1, lurker, rng=_FixedRng(0.05))
        self.assertTrue(any("party hauls you back" in ln for ln in lines_party))
        self.assertFalse(gs.is_dragged_under(self.char1))

        # 4. Will-o'-Wisp Mislead (deflects without lantern, safe with lantern)
        wisp_room = create_object("typeclasses.rooms.Room", key="Test Lantern Flat")
        wisp_room.db.area_id = sm.AREA_ID
        wisp_room.db.wisp_zone = True
        dest_a = create_object("typeclasses.rooms.Room", key="Dest A")
        dest_a.db.area_id = sm.AREA_ID
        dest_b = create_object("typeclasses.rooms.Room", key="Dest B")
        dest_b.db.area_id = sm.AREA_ID
        ex_a = create_object("typeclasses.exits.Exit", key="north", location=wisp_room, destination=dest_a)
        create_object("typeclasses.exits.Exit", key="east", location=wisp_room, destination=dest_b)
        gs.spawn_swamp_monster("fen_will_o_wisp", wisp_room)

        self.char1.db.wis = 12
        redirected = gs.maybe_wisp_mislead(self.char1, ex_a, dest_a, rng=_FixedRng(0.05))
        self.assertEqual(redirected, dest_b)

        gs.spawn_swamp_item("marsh_lantern", self.char1)
        safe_dest = gs.maybe_wisp_mislead(self.char1, ex_a, dest_a, rng=_FixedRng(0.05))
        self.assertEqual(safe_dest, dest_a)

    def test_magic_loot_jeweler_compatibility_and_boss_drops(self):
        charm = gs.spawn_swamp_item("cypress_heart_charm", self.char1)
        self.assertTrue(jeweler.is_charm(charm))
        self.assertIn(charm, jeweler.carried_charms(self.char1))
        self.assertGreaterEqual(jeweler.charm_bonus(self.char1, "CON"), 2)

        boss = gs.spawn_swamp_monster("vaelgrath_drowned_sovereign", self.room1)
        self.char1.db.gold = 0
        drops = gs.on_swamp_monster_death(self.char1, boss, self.room1, corpse=self.room1, rng=_FixedRng(0.01))
        self.assertGreater(self.char1.db.gold, 400)
        slugs = [d.db.swamp_loot_slug for d in drops]
        self.assertIn("silt_stained_signet", slugs)
        self.assertGreaterEqual(len(drops), 3)  # magic drop + bonus boss treasure + signet

    def test_four_quests_and_six_achievements(self):
        # Create minimal rooms for the 3 NPCs
        r_hut = create_object("typeclasses.rooms.Room", key="Warden's Toll Hut")
        r_hut.db.room_id = "gs_toll_hut_inside"
        r_hut.tags.add("gs_toll_hut_inside", category=gs.ROOM_TAG_CAT)
        r_verge = create_object("typeclasses.rooms.Room", key="Verge of the Old Toll Hut")
        r_verge.db.room_id = "gs_toll_hut_verge"
        r_verge.tags.add("gs_toll_hut_verge", category=gs.ROOM_TAG_CAT)
        r_over = create_object("typeclasses.rooms.Room", key="Surveyor's Overlook")
        r_over.db.room_id = "gs_causeway_overlook"
        r_over.tags.add("gs_causeway_overlook", category=gs.ROOM_TAG_CAT)

        gsq.ensure_swamp_npcs({
            "gs_toll_hut_inside": r_hut,
            "gs_toll_hut_verge": r_verge,
            "gs_causeway_overlook": r_over,
        })
        corvus = [o for o in r_hut.contents if o.db.swamp_npc_id == "warden_corvus"][0]
        tamsin = [o for o in r_verge.contents if o.db.swamp_npc_id == "herbalist_tamsin"][0]
        brann = [o for o in r_over.contents if o.db.swamp_npc_id == "cartographer_brann"][0]

        self.char1.db.xp = 0
        self.char1.db.gold = 0

        # Quest 1 & 4: Start with Corvus
        self.assertTrue(gsq.try_talk(self.char1, corvus))
        self.assertEqual(self.char1.db.quest_swamp_toll, "active")
        self.assertEqual(self.char1.db.quest_swamp_crown, "active")
        self.assertIn("The Gossamer Fen", main_quests.quest_log(self.char1))

        for _ in range(3):
            gs.spawn_swamp_item("rusted_toll_key", self.char1)
        gs.spawn_swamp_item("marsh_lantern", self.char1)
        self.assertTrue(gsq.try_talk(self.char1, corvus))
        self.assertEqual(self.char1.db.quest_swamp_toll, "complete")

        # Complete Crown of Silt
        gs.spawn_swamp_item("silt_stained_signet", self.char1)
        self.assertTrue(gsq.try_talk(self.char1, corvus))
        self.assertEqual(self.char1.db.quest_swamp_crown, "complete")

        # Quest 2: Venom and Reed
        self.assertTrue(gsq.try_talk(self.char1, tamsin))
        for _ in range(4):
            gs.spawn_swamp_item("mire_venom_gland", self.char1)
        for _ in range(3):
            gs.spawn_swamp_item("pale_bog_orchid", self.char1)
        self.assertTrue(gsq.try_talk(self.char1, tamsin))
        self.assertEqual(self.char1.db.quest_swamp_venom, "complete")

        # Quest 3: Three Shadows of Gossamer + classic_trio_slayer achievement
        self.assertTrue(gsq.try_talk(self.char1, brann))
        for mid in gsq.CLASSIC_TRIO_IDS:
            m = gs.spawn_swamp_monster(mid, self.room1)
            gsq.on_swamp_mob_killed(self.char1, m)
        self.assertTrue(achievements.has(self.char1, "classic_trio_slayer"))
        self.assertTrue(gsq.try_talk(self.char1, brann))
        self.assertEqual(self.char1.db.quest_swamp_shadows, "complete")

        # Remaining achievements
        for reg in sm.REGIONS:
            gsq.on_region_visited(self.char1, reg)
        self.assertTrue(achievements.has(self.char1, "fen_wayfarer"))

        wisp = gs.spawn_swamp_monster("fen_will_o_wisp", self.room1)
        for _ in range(10):
            gsq.on_swamp_mob_killed(self.char1, wisp)
        self.assertTrue(achievements.has(self.char1, "wisp_proof"))

        lurker = gs.spawn_swamp_monster("mire_lurker", self.room1)
        self.char1.ndb.swamp_was_dragged_by = lurker.id
        gsq.on_swamp_mob_killed(self.char1, lurker)
        self.assertTrue(achievements.has(self.char1, "bog_breaker"))

        boss = gs.spawn_swamp_monster("vaelgrath_drowned_sovereign", self.room1)
        gsq.on_swamp_mob_killed(self.char1, boss)
        self.assertTrue(achievements.has(self.char1, "drowned_sovereign_bane"))
        self.assertTrue(achievements.has(self.char1, "first_drowned_sovereign"))
