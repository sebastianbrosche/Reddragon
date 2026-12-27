"""
Unit tests for HOLM Level 0 to 10 newbie onboarding, post-kill hint engine,
Achman the Judge, and universal help (pure Python, no Evennia runtime).
"""

import pathlib
import sys
import unittest

GAME_DIR = pathlib.Path(__file__).resolve().parents[2]
if str(GAME_DIR) not in sys.path:
    sys.path.insert(0, str(GAME_DIR))

from world.achman_judge import (
    ACHMAN_PROFILE,
    HELP_TOPICS,
    ask_achman,
    greet_player,
    render_help,
)
from world.content.bestiary_low_mid import BESTIARY_LOW_MID as LOW_MID_MONSTERS
from world.content.dungeons_flagship import FLAGSHIP_DUNGEONS
from world.newbie_onboarding import (
    FEATURED_RACE_KEYS,
    MUD_WIDTH,
    NEWBIE_ROUTES,
    PLAYABLE_RACES,
    POST_KILL_HINTS,
    choose_race,
    format_arrival_brief,
    format_race_menu,
    newbie_route_for_level,
    post_kill_feedback,
    starter_kit_for_race,
)
from world.races import STARTER_RACES


class TestRacePickerAndStarterKit(unittest.TestCase):
    def test_playable_races_match_canonical_starter_races(self):
        canonical_keys = {r["name"].strip().lower() for r in STARTER_RACES}
        self.assertEqual(set(PLAYABLE_RACES.keys()), canonical_keys)
        self.assertGreaterEqual(len(PLAYABLE_RACES), 20)
        for key in FEATURED_RACE_KEYS:
            self.assertIn(key, PLAYABLE_RACES)

    def test_format_race_menu_is_concise_and_within_78_chars(self):
        quick = format_race_menu(show_all=False)
        quick_lines = quick.splitlines()
        self.assertLessEqual(len(quick_lines), 20)
        self.assertGreaterEqual(len(quick_lines), 14)
        for line in quick_lines:
            self.assertLessEqual(len(line), MUD_WIDTH, f"Line too wide: {line!r}")
        self.assertIn("Human", quick)
        self.assertIn("Dwarf", quick)
        self.assertIn("races all", quick)

        full = format_race_menu(show_all=True)
        full_lines = full.splitlines()
        self.assertLessEqual(len(full_lines), 36)
        for line in full_lines:
            self.assertLessEqual(len(line), MUD_WIDTH, f"Line too wide: {line!r}")

    def test_choose_race_and_prefix_resolution(self):
        res = choose_race("human")
        self.assertEqual(res["race_key"], "human")
        self.assertEqual(res["race_name"], "Human")
        self.assertEqual(res["starter_kit"]["copper"], 25)
        self.assertIn("Human", res["confirmation"])

        # Unambiguous prefix
        pref = choose_race("mind")
        self.assertEqual(pref["race_key"], "mindflayer")
        self.assertEqual(pref["starter_kit"]["weapon"]["name"], "Ashwood Focus Staff")

        # Unknown race raises ValueError
        with self.assertRaises(ValueError):
            choose_race("martian")

        # Ambiguous prefix ('g' matches gargoyle, giant, gnome, goblin, grorrark)
        with self.assertRaises(ValueError):
            choose_race("g")

    def test_starter_kit_and_arrival_brief(self):
        kit = starter_kit_for_race("troll")
        self.assertEqual(kit["level"], 1)
        self.assertEqual(kit["copper"], 25)
        self.assertIn("Adventurers' Guild Entrance", kit["start_room"])
        self.assertEqual(kit["weapon"]["name"], "Iron Handaxe")
        self.assertTrue(kit["light"]["lit"])

        brief = format_arrival_brief("Bram", "dwarf")
        lines = brief.splitlines()
        self.assertEqual(len(lines), 4)
        self.assertIn("Valenholm", brief)
        self.assertIn("Bram", brief)
        self.assertIn("Dwarf", brief)
        self.assertIn("25 copper", brief)
        self.assertIn("ask achman", brief.lower())
        self.assertIn("help", brief.lower())
        self.assertIn("kill <mob>", brief)


class TestNewbieRoutes(unittest.TestCase):
    def test_five_bands_cover_levels_0_to_10_with_real_bestiary_mobs(self):
        self.assertEqual(len(NEWBIE_ROUTES), 5)
        bands = [r["band"] for r in NEWBIE_ROUTES]
        self.assertEqual(bands, ["0-2", "3-4", "5-6", "7-8", "9-10"])

        bestiary_by_key = {
            (m.get("key") or m.get("id")): m for m in (LOW_MID_MONSTERS.values() if isinstance(LOW_MID_MONSTERS, dict) else LOW_MID_MONSTERS)
        }
        ossuary_gate = FLAGSHIP_DUNGEONS["sunken_ossuary"]["entrance_key"]

        for route in NEWBIE_ROUTES:
            self.assertEqual(route["escape_command"], "warp")
            self.assertIn("Moon-Crystal", route["moon_crystal_note"])
            self.assertGreaterEqual(len(route["targets"]), 3)
            for target in route["targets"]:
                key = target["key"]
                self.assertIn(key, bestiary_by_key, f"Missing bestiary mob: {key}")
                real_mob = bestiary_by_key[key]
                self.assertEqual(target["name"], real_mob["name"])
                self.assertEqual(target["level"], real_mob["level"])
                self.assertGreaterEqual(real_mob["level"], 1)
                self.assertLessEqual(real_mob["level"], 10)
            if route.get("dungeon_entry"):
                self.assertEqual(route["dungeon_entry"]["entrance_key"], ossuary_gate)
                self.assertIn("Sunken Ossuary", route["dungeon_entry"]["name"])

    def test_newbie_route_for_level_mapping_and_graduation(self):
        self.assertEqual(newbie_route_for_level(0)["band"], "0-2")
        self.assertEqual(newbie_route_for_level(2)["band"], "0-2")
        self.assertEqual(newbie_route_for_level(3)["band"], "3-4")
        self.assertEqual(newbie_route_for_level(5)["band"], "5-6")
        self.assertEqual(newbie_route_for_level(8)["band"], "7-8")
        self.assertEqual(newbie_route_for_level(10)["band"], "9-10")

        grad12 = newbie_route_for_level(12)
        self.assertTrue(grad12.get("graduated"))
        self.assertIn("Sunken Ossuary", grad12["graduation_note"])

        grad25 = newbie_route_for_level(25)
        self.assertTrue(grad25.get("graduated"))
        self.assertIn("Korvath", grad25["graduation_note"])


class TestPostKillFeedbackEngine(unittest.TestCase):
    def test_every_contextual_event_triggers_exact_hint(self):
        cases = [
            ("first_kill", {"level": 1, "kills": 1}, {"first_kill": True}, "loot corpse"),
            ("low_hp_after_kill", {"level": 2, "hp": 12, "max_hp": 50}, {}, "rest"),
            ("reached_level_2", {"level": 2}, {"leveled_up_to": 2}, "ask achman where to hunt"),
            ("reached_level_5", {"level": 5}, {"leveled_up_to": 5}, "Sunken Ossuary"),
            ("first_gear_drop", {"level": 3}, {"gear_dropped": True}, "appraise"),
            ("first_moon_crystal", {"level": 4}, {"moon_crystal_dropped": True}, "Moon-Crystal"),
            ("first_volatile_skill", {"level": 6}, {"used_volatile_skill": True}, "cast stop"),
            ("first_champion_or_boss", {"level": 10}, {"is_champion": True}, "assess"),
            ("reached_level_10", {"level": 10}, {"leveled_up_to": 10}, "Champion Packs"),
        ]
        for expected_id, pstate, ectx, expected_phrase in cases:
            seen = set()
            out = post_kill_feedback("Gutter Vole", pstate, ectx, seen)
            self.assertTrue(out.startswith("Gutter Vole falls to the ground dead."))
            self.assertIn(expected_phrase, out, f"Failed for {expected_id}: {out}")
            self.assertIn(expected_id, seen)
            self.assertEqual(len(out.splitlines()), 2)

    def test_at_most_one_hint_per_kill_and_never_repeats(self):
        seen = set()
        # Both first_kill and low_hp_after_kill fire on kill 1; only first_kill shows first.
        out1 = post_kill_feedback(
            "Dockyard Wharf Rat",
            {"level": 1, "kills": 1, "hp": 10, "max_hp": 50},
            {"first_kill": True, "gear_dropped": True},
            seen,
        )
        self.assertEqual(len(out1.splitlines()), 2)
        self.assertIn("loot corpse", out1)
        self.assertEqual(seen, {"first_kill"})

        # Next kill with low HP and gear drop shows low_hp_after_kill (never repeats first_kill).
        out2 = post_kill_feedback(
            "Dockyard Wharf Rat",
            {"level": 1, "kills": 2, "hp": 10, "max_hp": 50},
            {"first_kill": True, "gear_dropped": True},
            seen,
        )
        self.assertEqual(len(out2.splitlines()), 2)
        self.assertIn("warp", out2)
        self.assertEqual(seen, {"first_kill", "low_hp_after_kill"})

        # Third kill shows first_gear_drop.
        out3 = post_kill_feedback(
            "Alley Mongrel",
            {"level": 2, "kills": 3, "hp": 10, "max_hp": 50},
            {"gear_dropped": True},
            seen,
        )
        self.assertEqual(len(out3.splitlines()), 2)
        self.assertIn("appraise", out3)
        self.assertEqual(seen, {"first_kill", "low_hp_after_kill", "first_gear_drop"})

        # Fourth kill with all same conditions goes completely quiet (only the death line).
        out4 = post_kill_feedback(
            "Alley Mongrel",
            {"level": 2, "kills": 4, "hp": 10, "max_hp": 50},
            {"first_kill": True, "gear_dropped": True},
            seen,
        )
        self.assertEqual(out4, "Alley Mongrel falls to the ground dead.")

    def test_seen_hint_ids_works_with_list_and_stays_quiet_when_all_seen(self):
        seen_list = []
        out1 = post_kill_feedback(
            "Mossback Hare",
            {"level": 1, "kills": 1},
            {"first_kill": True},
            seen_list,
        )
        self.assertIn("loot corpse", out1)
        self.assertEqual(seen_list, ["first_kill"])

        out2 = post_kill_feedback(
            "Mossback Hare",
            {"level": 1, "kills": 1},
            {"first_kill": True},
            seen_list,
        )
        self.assertEqual(out2, "Mossback Hare falls to the ground dead.")
        self.assertEqual(seen_list, ["first_kill"])

        all_ids = {h["id"] for h in POST_KILL_HINTS}
        quiet = post_kill_feedback(
            "Nightsoil Goblin",
            {"level": 10, "kills": 1, "hp": 5, "max_hp": 100},
            {
                "first_kill": True,
                "gear_dropped": True,
                "moon_crystal_dropped": True,
                "used_volatile_skill": True,
                "is_boss": True,
                "leveled_up_to": 10,
            },
            all_ids,
        )
        self.assertEqual(quiet, "Nightsoil Goblin falls to the ground dead.")


class TestAchmanTheJudge(unittest.TestCase):
    def test_profile_and_level_aware_greetings(self):
        self.assertEqual(ACHMAN_PROFILE["name"], "Achman the Judge")
        g1 = greet_player({"name": "Nora", "level": 1, "race": "Human"})
        self.assertIn("Nora", g1)
        self.assertIn("Level 1", g1)
        self.assertIn("advance", g1)

        g7 = greet_player({"name": "Nora", "level": 7, "race": "Human", "guild": "Evoker"})
        self.assertIn("Level 7", g7)
        self.assertIn("Evoker", g7)
        self.assertIn("Sunken Ossuary", g7)

        g20 = greet_player({"name": "Nora", "level": 20, "race": "Human", "guild": "Evoker"})
        self.assertIn("Level 20", g20)

    def test_level_aware_where_to_hunt(self):
        a1 = ask_achman("where should I hunt?", {"level": 1})
        self.assertIn("Gutter Vole", a1)
        self.assertIn("0-2", a1)

        a5 = ask_achman("where do I go next to grind?", {"level": 5})
        self.assertIn("Sunken Ossuary", a5)
        self.assertIn("Crypt Marrow Skeleton", a5)

        a9 = ask_achman("where to hunt", {"level": 9})
        self.assertIn("Nightsoil Goblin", a9)
        self.assertIn("9-10", a9)

        a20 = ask_achman("where to hunt next", {"level": 20})
        self.assertIn("Korvath", a20)

    def test_twenty_plus_solo_beginner_questions(self):
        pstate = {"name": "Tor", "level": 3, "race": "Dwarf", "guild": "", "copper": 10, "has_weapon": True}
        questions = [
            ("what should I prioritize right now?", "1."),
            ("which race is best for a beginner?", "Ghost"),
            ("tell me about the guilds", "Evoker"),
            ("how does combat work?", "6-second"),
            ("what are stable and volatile skills?", "cast stop"),
            ("how does cs work if my spell misfires?", "cs"),
            ("explain combat distance and range bands", "stepback"),
            ("how do item stat rolls and appraisal work?", "Sage"),
            ("what are Moon-Crystals and Moon-Silt?", "15 silver"),
            ("what happens when I die in Hell?", "Cinder Ferry"),
            ("how do Healers reincarnate or reborn?", "Reincarnate"),
            ("tell me about the Three Moons and Submersion", "Silver Moon"),
            ("what is the Exposed Seabed at low tide?", "Exposed Seabed"),
            ("tell me the lore and history of Valenholm", "Valenholm Chronicle"),
            ("how does player killing and outlaw manslaughter work?", "town guards"),
            ("what if I get stuck or have low hp?", "warp"),
            ("can I play solo by myself?", "solo"),
            ("tell me about the Sunken Ossuary and bosses", "Marrow-Cantor"),
            ("how do I advance and how long does leveling take?", "advance"),
            ("what are the basic commands?", "help"),
            ("how do Champion Packs work?", "Champion Packs"),
        ]
        self.assertGreaterEqual(len(questions), 20)
        for q, expected in questions:
            ans = ask_achman(q, pstate)
            self.assertIn(expected, ans, f"Question {q!r} missed {expected!r} in:\n{ans}")

    def test_unmatched_question_returns_five_level_tailored_suggestions(self):
        fb_low = ask_achman("xyzzy purple banana", {"name": "Tor", "level": 2})
        self.assertIn("1.", fb_low)
        self.assertIn("5.", fb_low)
        self.assertIn("Level 2", fb_low)

        fb_mid = ask_achman("", {"name": "Tor", "level": 7})
        self.assertIn("Sunken Ossuary", fb_mid)
        self.assertIn("5.", fb_mid)

        fb_high = ask_achman("tell me about muffins", {"name": "Tor", "level": 25})
        self.assertIn("Outlaws", fb_high)
        self.assertIn("5.", fb_high)


class TestUniversalHelp(unittest.TestCase):
    def test_help_index_and_all_required_topics(self):
        index = render_help(None)
        self.assertIn("HOLM HELP INDEX", index)
        for line in index.splitlines():
            self.assertLessEqual(len(line), MUD_WIDTH, f"Help index line too wide: {line!r}")

        required = [
            "combat",
            "newbie",
            "achman",
            "guilds",
            "loot",
            "death",
            "moons",
            "commands",
            "range",
            "volatile",
        ]
        for topic in required:
            self.assertIn(topic, HELP_TOPICS)
            page = render_help(topic)
            self.assertIn("HELP:", page)
            for line in page.splitlines():
                self.assertLessEqual(
                    len(line), MUD_WIDTH, f"Help '{topic}' line too wide: {line!r}"
                )

    def test_help_aliases_and_unknown_topic(self):
        self.assertIn("CAST STOP", render_help("cs"))
        self.assertIn("RANGE BANDS", render_help("distance"))
        self.assertIn("DEATH & HELL", render_help("hell"))

        missing = render_help("nonexistent_topic")
        self.assertIn("Available topics:", missing)


class TestHardLocks(unittest.TestCase):
    def test_zero_em_en_dashes_zero_old_capital_zero_09m(self):
        files = [
            GAME_DIR / "world" / "newbie_onboarding.py",
            GAME_DIR / "world" / "achman_judge.py",
            pathlib.Path(__file__).resolve(),
        ]
        em_dash = "\u2014"
        en_dash = "\u2013"
        banned_cap = "Ill" + "ium"
        banned_meas = "0.9" + " m"
        for path in files:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn(em_dash, text, f"Em dash found in {path.name}")
            self.assertNotIn(en_dash, text, f"En dash found in {path.name}")
            self.assertNotIn(banned_cap.lower(), text.lower(), f"Banned city name in {path.name}")
            self.assertNotIn(banned_meas, text.lower(), f"Banned measurement in {path.name}")


if __name__ == "__main__":
    unittest.main()
