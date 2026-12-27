"""Comprehensive unit tests for world.last_night and world.living_roads.

Run:
    /workspace/reddragon/venv/bin/python -m unittest discover -s /workspace/reddragon/game/world/tests -p test_last_night_and_roads.py -v
"""

import os
import random
import sys
import unittest

WORLD_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME_DIR = os.path.dirname(WORLD_DIR)
if GAME_DIR not in sys.path:
    sys.path.insert(0, GAME_DIR)

from world import last_night as ln  # noqa: E402
from world import living_roads as lr  # noqa: E402


class _FixedRng:
    def __init__(self, values):
        self._values = list(values)

    def random(self):
        return self._values.pop(0)


# ================================================================ PART 1: LAST NIGHT

class TestLastNightScheduleAndChapters(unittest.TestCase):
    def test_weekly_reset_hour_rotates_across_time_zones(self):
        hours = [ln.get_weekly_reset_hour_utc(r) for r in range(6)]
        # +8 hours mod 24 hits 3 distinct time-zone windows before repeating.
        self.assertEqual(len(set(hours[:3])), 3)
        self.assertEqual(hours[0], hours[3])
        self.assertEqual((hours[1] - hours[0]) % 24, 8)
        self.assertEqual((hours[2] - hours[1]) % 24, 8)

    def test_submersion_schedule_payload(self):
        sched = ln.get_submersion_schedule(reboot_number=4)
        self.assertEqual(sched["reboot_number"], 4)
        self.assertEqual(sched["duration_minutes"], 15.0)
        self.assertTrue(sched["last_night_start_utc"].endswith(":45 UTC"))
        self.assertTrue(sched["submersion_utc"].endswith(":00 UTC"))

    def test_should_trigger_final_15_minutes_only(self):
        self.assertFalse(ln.LastNightDirector.should_trigger(0.0))
        self.assertFalse(ln.LastNightDirector.should_trigger(167.5))
        self.assertTrue(ln.LastNightDirector.should_trigger(167.75))
        self.assertTrue(ln.LastNightDirector.should_trigger(167.99))

    def test_four_chapter_weekly_narrative_rhythm(self):
        ch1 = ln.get_weekly_chapter(10.0)
        ch2 = ln.get_weekly_chapter(60.0)
        ch3 = ln.get_weekly_chapter(110.0)
        ch4 = ln.get_weekly_chapter(155.0)

        self.assertEqual(ch1["name"], "The Awakening")
        self.assertEqual(ch2["name"], "The Unsettling")
        self.assertEqual(ch3["name"], "The Reckoning")
        self.assertEqual(ch4["name"], "The Gathering Waters")
        for ch in (ch1, ch2, ch3, ch4):
            self.assertFalse(ch["mandatory_xp_sprint"])


class TestLastNightClimbingFloodAndBonfires(unittest.TestCase):
    def _sample_rooms(self):
        return {
            "seabed_crossing": {"elevation_m": -2.4, "terrain": "seabed"},
            "harbour_dock": {"elevation_m": 4.0, "terrain": "dock"},
            "low_market": {"elevation_m": 14.0, "terrain": "street"},
            "green_hill": {"elevation_m": 22.0, "terrain": "hill"},
            "watch_tower": {"elevation_m": 32.0, "terrain": "tower"},
            "sky_citadel": {"elevation_m": 45.0, "terrain": "summit", "is_summit": True},
        }

    def test_water_climbs_9m_per_wave_and_rescues_with_zero_xp_penalty(self):
        rooms = self._sample_rooms()
        players = {
            "p1": {"id": "p1", "name": "Alden", "room": "harbour_dock", "level": 18, "in_combat": True},
            "p2": {"id": "p2", "name": "Bryn", "room": "sky_citadel", "level": 24, "in_combat": False},
        }
        director = ln.LastNightDirector(reboot_number=5, rooms=rooms)
        director.start()

        # Minute 3 -> Wave 1 -> 9 m (floods seabed + harbour_dock, rescues Alden).
        res1 = director.advance_to_minute(3.0, players)
        self.assertEqual(res1["wave"], 1)
        self.assertEqual(res1["water_level_m"], 9.0)
        self.assertIn("harbour_dock", res1["newly_flooded_rooms"])
        self.assertEqual(len(res1["rescued_players"]), 1)
        self.assertEqual(res1["rescued_players"][0]["player_id"], "p1")
        self.assertEqual(res1["rescued_players"][0]["xp_penalty_pct"], 0.0)
        self.assertEqual(players["p1"]["room"], ln.HELL_ASHEN_CROSSROADS)
        self.assertFalse(players["p1"]["in_combat"])

        # Minute 12 -> Wave 4 -> 36 m (sky_citadel at 45 m remains dry!).
        res4 = director.advance_to_minute(12.0, players)
        self.assertEqual(res4["water_level_m"], 36.0)
        self.assertFalse(director.is_room_flooded("sky_citadel"))
        self.assertEqual(players["p2"]["room"], "sky_citadel")

    def test_summit_bonfire_name_deed_and_hell_broadcast_and_chronicle_page1(self):
        rooms = self._sample_rooms()
        players = {
            "p1": {"id": "p1", "name": "Alden", "room": "harbour_dock", "level": 15},
            "p2": {"id": "p2", "name": "Bryn", "room": "sky_citadel", "level": 30},
        }
        director = ln.LastNightDirector(reboot_number=7, rooms=rooms)
        director.start()
        director.advance_to_minute(3.0, players)  # Alden rescued to Hell

        # Non-summit player cannot name a deed.
        bad = director.name_deed({"id": "p3", "name": "Cora", "room": "low_market"}, "Held the gate alone.")
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["reason"], "not_at_summit_bonfire")

        # Summit survivor names a deed; Hell listener receives it live.
        ok = director.name_deed(players["p2"], "Slew the Mire-Matriarch in the flooded quarry.")
        self.assertTrue(ok["ok"])
        self.assertEqual(ok["hell_listeners_notified"], 1)
        self.assertEqual(len(director.hell_listeners["p1"]["heard_stories"]), 1)
        self.assertIn("Bryn", director.hell_listeners["p1"]["heard_stories"][0])

        # Second deed from same player rejected.
        dup = director.name_deed(players["p2"], "Another boast.")
        self.assertFalse(dup["ok"])
        self.assertEqual(dup["reason"], "deed_already_named")

        # Chronicle front page includes both deeds and 4-line rhyming verse.
        front = director.build_chronicle_front_page()
        self.assertEqual(front["publication"], "The Valenholm Chronicle")
        self.assertEqual(front["page"], 1)
        self.assertEqual(len(front["rhyming_verse"]), 4)
        self.assertEqual(len(front["summit_deeds"]), 1)
        self.assertEqual(front["summit_deeds"][0]["player_name"], "Bryn")

    def test_tide_risen_boss_scales_cleanly_from_1_to_15_players(self):
        solo = ln.build_scaled_boss(reboot_number=2, summit_room="sky_citadel", survivor_levels=[20])
        party5 = ln.build_scaled_boss(reboot_number=2, summit_room="sky_citadel", survivor_levels=[20] * 5)
        raid15 = ln.build_scaled_boss(reboot_number=2, summit_room="sky_citadel", survivor_levels=[20] * 15)
        over20 = ln.build_scaled_boss(reboot_number=2, summit_room="sky_citadel", survivor_levels=[20] * 20)

        self.assertEqual(solo.party_size, 1)
        self.assertEqual(party5.party_size, 5)
        self.assertEqual(raid15.party_size, 15)
        self.assertEqual(over20.party_size, 15)  # clamped cleanly at 15
        self.assertLess(solo.max_hp, party5.max_hp)
        self.assertLess(party5.max_hp, raid15.max_hp)
        self.assertEqual(solo.telegraph_seconds, 6)

    def test_boss_combat_and_defeat_broadcast(self):
        rooms = self._sample_rooms()
        players = {
            "p1": {"id": "p1", "name": "Alden", "room": "harbour_dock", "level": 12},
            "p2": {"id": "p2", "name": "Bryn", "room": "sky_citadel", "level": 22},
        }
        director = ln.LastNightDirector(reboot_number=3, rooms=rooms)
        director.start()
        director.advance_to_minute(3.0, players)
        boss = director.spawn_final_boss("sky_citadel", players)
        self.assertEqual(boss.party_size, 1)

        hit = director.record_boss_damage("p2", boss.max_hp + 50)
        self.assertTrue(hit["ok"])
        self.assertTrue(hit["defeated"])
        self.assertTrue(hit["just_defeated"])
        self.assertEqual(hit["remaining_hp"], 0)
        # Hell listener heard boss spawn + boss defeat.
        self.assertGreaterEqual(len(director.hell_listeners["p1"]["heard_stories"]), 2)


class TestSubmersionTransitionContract(unittest.TestCase):
    def test_all_seven_edge_cases_and_post_verification(self):
        world_state = {
            "rooms": {
                "valenholm_high_plaza": {"elevation_m": 25.0, "terrain": "plaza", "flooded": False},
                "deep_crypt_03": {"elevation_m": 5.0, "terrain": "dungeon", "is_dungeon": True, "flooded": True},
                "seabed_02": {"elevation_m": -2.4, "terrain": "seabed", "nearest_dry_room": "valenholm_high_plaza"},
                "flooded_quay": {"elevation_m": 2.0, "terrain": "dock", "flooded": True},
            },
            "players": {
                # 1. Online in combat + carrying unused Moon-Silt + real gear.
                "fighter": {
                    "online": True,
                    "room": "valenholm_high_plaza",
                    "in_combat": True,
                    "combat_target": "goblin_01",
                    "combat_lock": "lock_99",
                    "moon_silt": 14,
                    "equipped": [{"name": "Iron Broadsword", "kind": "weapon"}],
                    "inventory": [
                        {"name": "Moon-Silt Pouch", "kind": "moon_silt", "qty": 6},
                        {"name": "Healing Salve", "kind": "consumable", "qty": 2},
                    ],
                },
                # 2. Online inside a dungeon.
                "delver": {
                    "online": True,
                    "room": "deep_crypt_03",
                    "in_dungeon": True,
                    "moon_silt": 3,
                    "inventory": [{"name": "Antique Lantern", "kind": "antique"}],
                },
                # 6. Offline in a flooded room.
                "sleeper": {
                    "online": False,
                    "room": "flooded_quay",
                    "moon_silt": 2,
                    "inventory": [],
                },
                # 7. Online caught on the seabed.
                "diver": {
                    "online": True,
                    "room": "seabed_02",
                    "on_seabed": True,
                    "moon_silt": 0,
                    "inventory": [],
                },
            },
            # 4. Ground loot vs permanent landmarks/Cairns/Waystones.
            "ground_items": [
                {"name": "Rusty Dagger", "kind": "loot"},
                {"name": "Copper Pile", "kind": "loot"},
                {"name": "Traveller Cairn", "kind": "cairn"},
                {"name": "North Waystone", "kind": "waystone"},
            ],
            # 5. Active quests vs permanent discoveries.
            "quests": {
                "q_wolf_pelts": {"status": "active", "progress": 4, "active_players": ["fighter"], "permanent_discovery": False},
                "disc_sunken_vault": {"status": "completed", "progress": 1, "permanent_discovery": True},
            },
        }

        contract = ln.SubmersionContract()
        post_state, audit = contract.execute_transition(world_state, reboot_number=10)

        # Edge case 1: combat cleanly disengaged.
        self.assertIn("fighter", audit["combat_disengaged"])
        self.assertFalse(post_state["players"]["fighter"]["in_combat"])
        self.assertIsNone(post_state["players"]["fighter"]["combat_lock"])

        # Edge case 2: dungeon player evacuated safely.
        self.assertEqual(post_state["players"]["delver"]["room"], ln.VALENHOLM_HIGH_PLAZA)
        self.assertFalse(post_state["players"]["delver"]["in_dungeon"])

        # Edge case 3: unused Moon-Silt washed away; gear/items preserved.
        self.assertEqual(audit["moon_silt_washed"]["fighter"], 20)
        self.assertEqual(post_state["players"]["fighter"]["moon_silt"], 0)
        self.assertEqual(len(post_state["players"]["fighter"]["inventory"]), 1)
        self.assertEqual(post_state["players"]["fighter"]["inventory"][0]["name"], "Healing Salve")
        self.assertEqual(len(post_state["players"]["delver"]["inventory"]), 1)

        # Edge case 4: loose ground loot swept; Cairns/Waystones preserved.
        self.assertEqual(audit["ground_loot_swept"], 2)
        self.assertEqual(audit["permanent_landmarks_kept"], 2)
        self.assertEqual(len(post_state["ground_items"]), 2)

        # Edge case 5: repeatable quest reset; permanent discovery preserved.
        self.assertIn("q_wolf_pelts", audit["quests_reset"])
        self.assertEqual(post_state["quests"]["q_wolf_pelts"]["status"], "available")
        self.assertIn("disc_sunken_vault", audit["discoveries_preserved"])
        self.assertEqual(post_state["quests"]["disc_sunken_vault"]["status"], "completed")

        # Edge case 6: offline player queued for safe relocate on next login.
        self.assertEqual(post_state["players"]["sleeper"]["relocate_on_login"], ln.VALENHOLM_HIGH_PLAZA)

        # Edge case 7: seabed player moved to nearest dry room with 0% XP penalty.
        self.assertEqual(post_state["players"]["diver"]["room"], "valenholm_high_plaza")
        self.assertEqual(post_state["players"]["diver"]["last_xp_penalty_pct"], 0.0)

        # Verify contract passes with zero violations.
        check = contract.verify_contract(post_state)
        self.assertTrue(check["ok"], check["violations"])


# ================================================================ PART 2: LIVING ROADS

class TestSubAreaLeakEngine(unittest.TestCase):
    def test_register_from_area_pack_and_project_sensory_leaks(self):
        engine = lr.SubAreaLeakEngine()
        fake_pack = {
            "pack_id": "everrest_spider_cave",
            "name": "Spider Cave",
            "level_band": [1, 12],
            "rooms": [
                {"terrain": "cave", "monsters": [{"name": "Silk-Weaver"}, {"name": "Cave Broodling"}]},
            ],
        }
        engine.register_from_area_pack(fake_pack, adjacent_roads=["north_road_04", "north_road_05"])

        day_leaks = engine.get_road_leaks("north_road_04", reboot_number=3, time_of_day="day", local_pressure=0.2)
        self.assertEqual(len(day_leaks), 1)
        self.assertEqual(day_leaks[0]["biome"], "cave")
        self.assertIsNone(day_leaks[0]["stray_hunter"])

        # High pressure or night brings a stray hunter onto the road verge.
        night_leaks = engine.get_road_leaks("north_road_04", reboot_number=3, time_of_day="night", local_pressure=0.7)
        self.assertIsNotNone(night_leaks[0]["stray_hunter"])
        self.assertIn("Spider Cave", night_leaks[0]["text"])


class TestLivingRoadsAndEncounters(unittest.TestCase):
    def test_busy_vs_quiet_road_states_and_post_flood_twist(self):
        tracker = lr.LivingRoadTracker(window_seconds=3600, quiet_threshold=3, busy_threshold=10)

        # Quiet road -> wilder + named beast + rare find bonus.
        tracker.record_travel("marsh_lane", "p1", timestamp=1000.0)
        quiet = tracker.get_road_status("marsh_lane", now=1050.0)
        self.assertEqual(quiet["state"], lr.ROAD_STATE_QUIET)
        self.assertGreater(quiet["danger_modifier"], 1.0)
        self.assertIsNotNone(quiet["named_beast"])
        self.assertIsNone(quiet["amenity"])

        # Busy road -> safer + travelling merchant or shrine.
        for i in range(12):
            tracker.record_travel("kings_highway", f"p{i}", timestamp=2000.0 + i)
        busy = tracker.get_road_status("kings_highway", now=2100.0)
        self.assertEqual(busy["state"], lr.ROAD_STATE_BUSY)
        self.assertLess(busy["danger_modifier"], 1.0)
        self.assertIsNotNone(busy["amenity"])
        self.assertIsNone(busy["named_beast"])

        # Post-flood twist is deterministic per (road, reboot).
        t1 = tracker.apply_post_flood_twist("kings_highway", reboot_number=6)
        t2 = tracker.apply_post_flood_twist("kings_highway", reboot_number=6)
        self.assertEqual(t1["key"], t2["key"])
        self.assertEqual(tracker.get_road_status("kings_highway", now=2100.0)["post_flood_twist"]["key"], t1["key"])

    def test_six_category_encounter_director_weights_and_cooldown(self):
        director = lr.TravellingEncounterDirector(base_trigger_chance=0.25, cooldown_seconds=120.0)
        w_crimson = director.compute_weights(
            region="valenholm",
            time_of_day="night",
            dominant_moon="crimson",
            local_pressure=0.8,
            reboot_law="blood_tide",
            road_state=lr.ROAD_STATE_QUIET,
        )
        w_silver = director.compute_weights(
            region="valenholm",
            time_of_day="day",
            dominant_moon="silver",
            local_pressure=0.1,
            reboot_law="merchants_peace",
            road_state=lr.ROAD_STATE_BUSY,
        )
        self.assertEqual(set(w_crimson.keys()), set(lr.ENCOUNTER_CATEGORIES))
        self.assertGreater(w_crimson["threat"], w_silver["threat"])
        self.assertGreater(w_silver["social"], w_crimson["social"])

        # First roll triggers, immediate second roll hits cooldown (controlled surprise).
        hit = director.evaluate("p1", "road_01", now=500.0, rng=_FixedRng([0.01, 0.5, 0.0]))
        self.assertTrue(hit["triggered"])
        self.assertIn(hit["category"], lr.ENCOUNTER_CATEGORIES)

        cd = director.evaluate("p1", "road_02", now=530.0, rng=_FixedRng([0.01, 0.5, 0.0]))
        self.assertFalse(cd["triggered"])
        self.assertEqual(cd["reason"], "cooldown")

        # Quiet roll after cooldown does not fire.
        quiet = director.evaluate("p1", "road_03", now=700.0, rng=_FixedRng([0.99]))
        self.assertFalse(quiet["triggered"])
        self.assertEqual(quiet["reason"], "quiet_stretch")


class TestPlayerCairnsAndWaystones(unittest.TestCase):
    def test_stack_weather_and_cartographer_waystone_elevation(self):
        reg = lr.CairnRegistry()

        # Reject multi-line text.
        bad = reg.stack_cairn("ridge_path", "Alden", "Line one\nLine two", reboot_number=1)
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["reason"], "must_be_single_line")

        c1 = reg.stack_cairn("ridge_path", "Alden", "Dry spring twenty paces east of the ash tree.", reboot_number=1)
        c2 = reg.stack_cairn("ridge_path", "Bryn", "Beware the briar-boar after dusk.", reboot_number=1)
        self.assertTrue(c1["ok"] and c2["ok"])
        cid1 = c1["cairn"]["cairn_id"]
        cid2 = c2["cairn"]["cairn_id"]

        # Non-cartographer cannot elevate.
        denied = reg.elevate_to_waystone(cid1, "Alden", reboot_number=2, is_cartographer=False)
        self.assertFalse(denied["ok"])
        self.assertEqual(denied["reason"], "cartographer_required")

        # Cartographer elevates c1 into permanent Waystone.
        elev = reg.elevate_to_waystone(cid1, "Sera the Cartographer", reboot_number=2, is_cartographer=True)
        self.assertTrue(elev["ok"])
        self.assertTrue(elev["waystone"]["is_waystone"])
        self.assertGreater(elev["waystone"]["discovery_bonus_pct"], 0)
        self.assertGreater(elev["waystone"]["mapping_bonus_xp"], 0)

        # Weather through 3 floods: ordinary c2 weathers away, Waystone c1 endures.
        for r in (2, 3, 4):
            reg.apply_flood_weathering(reboot_number=r)

        remaining = reg.read_cairns("ridge_path", reader_is_cartographer=True, current_reboot=4)
        self.assertEqual(len(remaining), 1)
        self.assertEqual(remaining[0]["cairn_id"], cid1)
        self.assertIn("Permanent Waystone", remaining[0]["cartographer_note"])


class TestOrganicUnlocks(unittest.TestCase):
    def test_three_stage_unlock_with_single_account_limit_and_last_night_gate(self):
        tracker = lr.OrganicUnlockTracker()
        tracker.register_unlock("guild_runesmiths", "Order of Runesmiths", kind="guild", base_threshold=5)

        # On a 5-player server, account A finishes FIND.
        r1 = tracker.contribute("guild_runesmiths", "acct_A", amount=5, active_player_count=5)
        self.assertTrue(r1["ok"] and r1["stage_completed"])
        self.assertEqual(r1["stage"], lr.UNLOCK_STAGE_PROVE)

        # Account A cannot finish a second stage alone on a multi-player server.
        blocked = tracker.contribute("guild_runesmiths", "acct_A", amount=5, active_player_count=5)
        self.assertFalse(blocked["ok"])
        self.assertEqual(blocked["reason"], "single_account_stage_limit")

        # Account B finishes PROVE.
        r2 = tracker.contribute("guild_runesmiths", "acct_B", amount=5, active_player_count=5)
        self.assertTrue(r2["ok"] and r2["stage_completed"])
        self.assertEqual(r2["stage"], lr.UNLOCK_STAGE_STRIKE)

        # STRIKE fails outside Last Night.
        no_ln = tracker.contribute("guild_runesmiths", "acct_C", amount=5, active_player_count=5, is_last_night=False)
        self.assertFalse(no_ln["ok"])
        self.assertEqual(no_ln["reason"], "requires_last_night")

        # Account C finishes STRIKE on Last Night -> unlocked + Founders rewarded!
        r3 = tracker.contribute("guild_runesmiths", "acct_C", amount=5, active_player_count=5, is_last_night=True)
        self.assertTrue(r3["ok"] and r3["unlocked"])
        self.assertEqual(r3["unlocked_via"], "organic_three_stage")
        self.assertEqual(r3["founders"], ["acct_A", "acct_B", "acct_C"])
        self.assertEqual(r3["rewards"]["founder_title"], "Founder of Order of Runesmiths")

    def test_solo_server_can_complete_all_three_stages_and_two_week_auto_open(self):
        tracker = lr.OrganicUnlockTracker()
        tracker.register_unlock("race_tideborn", "Tideborn", kind="race", base_threshold=10, opened_day=1, opened_reboot=1)

        # Solo server scales threshold down and allows one player to finish all 3 stages.
        for is_ln in (False, False, True):
            res = tracker.contribute("race_tideborn", "solo_acct", amount=2, active_player_count=1, is_last_night=is_ln)
            self.assertTrue(res["ok"])
        self.assertTrue(tracker.get_unlock("race_tideborn")["unlocked"])

        # Separate stalled unlock auto-opens after 14 days (2 weeks).
        tracker.register_unlock("area_glass_isle", "Glass Isle", kind="area", base_threshold=10, opened_day=1, opened_reboot=1)
        early = tracker.check_auto_open("area_glass_isle", current_day=10, current_reboot=2)
        self.assertFalse(early["auto_opened"])
        opened = tracker.check_auto_open("area_glass_isle", current_day=15, current_reboot=3)
        self.assertTrue(opened["auto_opened"])
        self.assertEqual(opened["unlocked_via"], "auto_open_fallback")


class TestChronicleSplitAndNpcChatter(unittest.TestCase):
    def test_fact_rumour_prediction_split_and_verification(self):
        board = lr.ChronicleEditorialBoard(issue_number=12)
        board.add_fact("Summit Boss Fallen", "Defenders broke the Leviathan at midnight.")
        board.add_prediction("Crimson Moon Rising", "Harbour alchemists expect stronger predators on Day 4.")
        sub = board.submit_player_rumour("Alden", "Saw a hidden stone door behind the north waterfall.")
        self.assertTrue(sub["ok"])
        self.assertEqual(sub["entry"]["entry_type"], lr.ENTRY_RUMOUR)
        self.assertFalse(sub["entry"]["verified"])

        sections = board.build_issue_sections()
        self.assertEqual(len(sections[lr.ENTRY_FACT]), 1)
        self.assertEqual(len(sections[lr.ENTRY_RUMOUR]), 1)
        self.assertEqual(len(sections[lr.ENTRY_PREDICTION]), 1)

        # Promote rumour to FACT.
        ver = board.verify_rumour(sub["entry"]["entry_id"], editor_note="Confirmed by Cartographer Sera.")
        self.assertTrue(ver["ok"])
        self.assertEqual(ver["entry"]["entry_type"], lr.ENTRY_FACT)
        self.assertTrue(ver["entry"]["verified"])

    def test_npc_chatter_one_story_per_npc_per_issue(self):
        chatter = lr.NpcChatterDirector()
        first = chatter.speak("npc_marta", "innkeeper", "player_1", issue_number=4, active_event_tags=["boss_slain"])
        self.assertTrue(first["told_story"])
        self.assertEqual(first["event_tag"], "boss_slain")

        # Same NPC, same player, same issue -> cooldown greeting.
        second = chatter.speak("npc_marta", "innkeeper", "player_1", issue_number=4, active_event_tags=["boss_slain"])
        self.assertFalse(second["told_story"])
        self.assertEqual(second["reason"], "issue_cooldown")

        # Next Chronicle issue resets cooldown for the same NPC and player.
        next_issue = chatter.speak("npc_marta", "innkeeper", "player_1", issue_number=5, active_event_tags=["waystone_raised"])
        self.assertTrue(next_issue["told_story"])
        self.assertEqual(next_issue["event_tag"], "waystone_raised")


class TestMandatoryHardLocks(unittest.TestCase):
    def test_zero_banned_dashes_names_and_cliches(self):
        files = [
            os.path.join(WORLD_DIR, "last_night.py"),
            os.path.join(WORLD_DIR, "living_roads.py"),
            os.path.abspath(__file__),
        ]
        banned_measure = "0." + "9 m"
        banned_crevice = "tight " + "crevice"
        banned_cap = "ill" + "ium"
        for path in files:
            with open(path, encoding="utf-8") as fh:
                content = fh.read()
            self.assertNotIn("\u2014", content, f"Em dash found in {path}")
            self.assertNotIn("\u2013", content, f"En dash found in {path}")
            self.assertNotIn(banned_measure, content, f"Banned measure cliche found in {path}")
            self.assertNotIn(banned_crevice, content.lower(), f"Banned crevice cliche found in {path}")
            self.assertNotIn(banned_cap, content.lower(), f"Retired capital name found in {path}")

    def test_real_subarea_pack_integration(self):
        from world.areas.subareas.everrest import spider_cave
        engine = lr.SubAreaLeakEngine()
        reg = engine.register_from_area_pack(spider_cave.AREA_PACK, adjacent_roads=["fm_north_road"])
        self.assertEqual(reg["biome"], "cave")
        leaks = engine.get_road_leaks("fm_north_road", reboot_number=1, time_of_day="day")
        self.assertEqual(len(leaks), 1)
        self.assertEqual(leaks[0]["subarea_name"], "Spider Cave")

    def test_seabed_fallback_to_hell_when_no_dry_room_available(self):
        world_state = {
            "rooms": {
                "deep_trench": {"elevation_m": -4.0, "terrain": "seabed", "flooded": True},
            },
            "players": {
                "diver": {"online": True, "room": "deep_trench", "on_seabed": True, "moon_silt": 1, "inventory": []},
            },
            "ground_items": [],
            "quests": {},
        }
        contract = ln.SubmersionContract()
        post, audit = contract.execute_transition(world_state, reboot_number=1)
        self.assertEqual(post["players"]["diver"]["room"], ln.HELL_ASHEN_CROSSROADS)
        self.assertEqual(audit["seabed_rescues"][0]["xp_penalty_pct"], 0.0)
        self.assertTrue(contract.verify_contract(post)["ok"])


if __name__ == "__main__":
    unittest.main()
