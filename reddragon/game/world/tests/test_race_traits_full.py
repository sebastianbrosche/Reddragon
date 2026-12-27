"""Unit tests for the full Wildchild race traits of HOLM."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world import race_traits_full as RT  # noqa: E402
from world import races  # noqa: E402
from world import potions_and_scrolls as PS  # noqa: E402

MODULE_PATH = os.path.join(GAME, "world", "race_traits_full.py")
TEST_PATH = os.path.abspath(__file__)

STARTER_27 = (
    "cromagnon", "drow", "dwarf", "elf", "ent", "faerie", "gargoyle", "giant",
    "gnome", "goblin", "grorrark", "halfelf", "hobbit", "human", "kobold",
    "leprechaun", "lizardman", "mindflayer", "minotaur", "ogier", "phoenix",
    "snakeman", "thrikhren", "troll", "vampire", "vinnipier", "xorn",
)
QUEST_3 = ("celestial mage", "ghyrdon", "gnoll")


class PresenceTests(unittest.TestCase):
    def test_all_27_starter_races_present(self):
        self.assertEqual(len(STARTER_27), 27)
        for key in STARTER_27:
            self.assertIn(key, RT.FULL_RACE_TRAITS)
            self.assertFalse(RT.FULL_RACE_TRAITS[key]["quest_only"])
        self.assertEqual(tuple(RT.STARTER_RACE_KEYS), STARTER_27)

    def test_keys_match_races_py(self):
        self.assertEqual(set(RT.FULL_RACE_TRAITS), set(races.RACES))
        for key in QUEST_3:
            self.assertIn(key, RT.FULL_RACE_TRAITS)
            self.assertTrue(RT.FULL_RACE_TRAITS[key]["quest_only"])
            self.assertTrue(RT.FULL_RACE_TRAITS[key]["estimated"])

    def test_every_starter_has_valid_fields(self):
        for key in STARTER_27:
            p = RT.get_race_full_profile(key)
            self.assertIsInstance(p["xp_rate_pct"], int, key)
            self.assertTrue(70 <= p["xp_rate_pct"] <= 130, key)
            self.assertIsInstance(p["height_cm"], int, key)
            self.assertTrue(50 <= p["height_cm"] <= 350, key)
            self.assertIsInstance(p["mass_kg"], float, key)
            self.assertTrue(5.0 <= p["mass_kg"] <= 300.0, key)
            self.assertIn(p["charisma_label"], RT.CHARISMA_SCALE, key)
            self.assertIsInstance(p["charisma_mod"], int, key)
            self.assertTrue(-20 <= p["charisma_mod"] <= 20, key)
            self.assertIn(p["skill_learn_label"], RT.LEARN_SPEED_SCALE, key)
            self.assertIn(p["spell_learn_label"], RT.LEARN_SPEED_SCALE, key)
            self.assertTrue(0.5 <= p["skill_learn_speed"] <= 1.5, key)
            self.assertTrue(0.5 <= p["spell_learn_speed"] <= 1.5, key)
            self.assertIsInstance(p["special_traits"], tuple, key)
            self.assertIsInstance(p["resistances"], dict, key)
            self.assertIsInstance(p["vulnerabilities"], dict, key)
            self.assertEqual(len(p["stat_labels"]), 12, key)
            self.assertTrue(p["description"], key)

    def test_metric_conversion_matches_page_units(self):
        for key in STARTER_27:
            p = RT.FULL_RACE_TRAITS[key]
            self.assertAlmostEqual(p["mass_kg"], round(p["source_mass_lb"] * 0.45359237, 1), places=1, msg=key)
        self.assertEqual(RT.FULL_RACE_TRAITS["kobold"]["source_height"], "3 feet 10 inches")
        self.assertEqual(RT.FULL_RACE_TRAITS["kobold"]["height_cm"], 117)
        self.assertEqual(RT.FULL_RACE_TRAITS["kobold"]["mass_kg"], 38.6)
        self.assertEqual(RT.FULL_RACE_TRAITS["giant"]["height_cm"], 305)
        self.assertEqual(RT.FULL_RACE_TRAITS["faerie"]["height_cm"], 71)
        self.assertEqual(RT.FULL_RACE_TRAITS["faerie"]["mass_kg"], 7.3)

    def test_training_caps_align_with_potions_module(self):
        for key in RT.FULL_RACE_TRAITS:
            caps = PS.get_racial_caps(key)
            p = RT.FULL_RACE_TRAITS[key]
            self.assertEqual(p["skill_max_pct"], caps["skill_max_pct"], key)
            self.assertEqual(p["spell_max_pct"], caps["spell_max_pct"], key)
        self.assertEqual(RT.FULL_RACE_TRAITS["mindflayer"]["spell_max_pct"], 110)
        self.assertEqual(RT.FULL_RACE_TRAITS["mindflayer"]["page_spell_max_pct"], 100)
        self.assertEqual(RT.FULL_RACE_TRAITS["troll"]["spell_max_pct"], 10)
        self.assertEqual(RT.FULL_RACE_TRAITS["giant"]["spell_max_pct"], 20)
        self.assertEqual(RT.FULL_RACE_TRAITS["dwarf"]["skill_max_pct"], 100)
        self.assertEqual(RT.FULL_RACE_TRAITS["dwarf"]["spell_max_pct"], 85)


class KoboldPageTests(unittest.TestCase):
    def setUp(self):
        self.k = RT.get_race_full_profile("kobold")

    def test_kobold_numbers(self):
        self.assertEqual(self.k["xp_rate_pct"], 119)
        self.assertEqual(self.k["skill_max_pct"], 90)
        self.assertEqual(self.k["spell_max_pct"], 75)
        self.assertEqual(self.k["height_cm"], 117)
        self.assertEqual(self.k["mass_kg"], 38.6)

    def test_kobold_charisma_quite_repulsive(self):
        self.assertEqual(self.k["charisma_label"], "quite repulsive")
        self.assertLess(self.k["charisma_mod"], 0)
        self.assertEqual(RT.get_racial_charisma_mod("kobold"), -15)

    def test_kobold_learn_speeds(self):
        self.assertEqual(self.k["skill_learn_speed"], 1.0)
        self.assertEqual(self.k["spell_learn_speed"], 0.85)

    def test_kobold_traits(self):
        for tag in ("darkvision", "eat_corpses", "cowardly_flee"):
            self.assertTrue(RT.has_racial_trait("kobold", tag), tag)
        self.assertFalse(RT.has_racial_trait("kobold", "flight"))

    def test_kobold_six_vulnerabilities(self):
        expected = {"asphyxiation", "fire", "cold", "psionic", "magical", "physical"}
        self.assertEqual(set(self.k["vulnerabilities"]), expected)
        for dt in expected:
            self.assertEqual(self.k["vulnerabilities"][dt], 0.20)
        self.assertEqual(self.k["resistances"], {})

    def test_kobold_stat_labels(self):
        s = self.k["stat_labels"]
        self.assertEqual(s["strength"], "Below Ave")
        self.assertEqual(s["dexterity"], "Good")
        self.assertEqual(s["intelligence"], "Poor")
        self.assertEqual(s["sp_regen"], "Bad")


class PageDataSpotCheckTests(unittest.TestCase):
    def test_experience_rates_follow_individual_pages(self):
        expected = {
            "cromagnon": 106, "drow": 84, "dwarf": 88, "elf": 95, "ent": 90,
            "faerie": 97, "gargoyle": 90, "giant": 85, "gnome": 106, "goblin": 104,
            "grorrark": 88, "halfelf": 90, "hobbit": 99, "human": 100, "kobold": 119,
            "leprechaun": 118, "lizardman": 87, "mindflayer": 89, "minotaur": 92,
            "ogier": 87, "phoenix": 102, "snakeman": 98, "thrikhren": 87, "troll": 89,
            "vampire": 82, "vinnipier": 94, "xorn": 94,
        }
        for key, xp in expected.items():
            self.assertEqual(RT.FULL_RACE_TRAITS[key]["xp_rate_pct"], xp, key)

    def test_resistances_and_vulnerabilities(self):
        t = RT.FULL_RACE_TRAITS
        self.assertEqual(t["dwarf"]["resistances"], {"poison": 0.40, "physical": 0.20})
        self.assertEqual(t["vampire"]["vulnerabilities"], {"holy": 0.35})
        self.assertEqual(t["vampire"]["resistances"], {"unholy": 0.20, "magical": 0.20})
        self.assertEqual(t["phoenix"]["resistances"], {"fire": 0.40})
        self.assertEqual(t["phoenix"]["vulnerabilities"], {"cold": 0.35})
        self.assertEqual(t["mindflayer"]["resistances"], {"psionic": 0.40})
        self.assertEqual(t["thrikhren"]["resistances"], {"poison": 0.20, "acid": 0.20, "physical": 0.20})
        self.assertEqual(t["ent"]["vulnerabilities"], {"fire": 0.35})
        self.assertEqual(t["human"]["resistances"], {})
        self.assertEqual(t["human"]["vulnerabilities"], {})

    def test_page_traits(self):
        self.assertTrue(RT.has_racial_trait("phoenix", "flight"))
        self.assertTrue(RT.has_racial_trait("phoenix", "fire_rebirth"))
        self.assertFalse(RT.has_racial_trait("faerie", "flight"))
        self.assertTrue(RT.has_racial_trait("faerie", "wings_cannot_fly"))
        for key in ("drow", "vampire"):
            self.assertTrue(RT.has_racial_trait(key, "heal_only_in_dark"), key)
        self.assertTrue(RT.has_racial_trait("vampire", "sunlight_vulnerability"))
        self.assertTrue(RT.has_racial_trait("vampire", "blood_drinker"))
        self.assertTrue(RT.has_racial_trait("lizardman", "aquatic"))
        self.assertTrue(RT.has_racial_trait("gargoyle", "stone_skin"))
        self.assertFalse(RT.has_racial_trait("human", "darkvision"))

    def test_learn_speeds(self):
        self.assertEqual(RT.get_racial_learn_speeds("human"), (1.0, 1.0))
        self.assertEqual(RT.get_racial_learn_speeds("cromagnon"), (1.30, 0.85))
        self.assertEqual(RT.get_racial_learn_speeds("mindflayer"), (0.55, 1.30))
        self.assertEqual(RT.get_racial_learn_speeds("grorrark"), (1.15, 0.55))
        self.assertEqual(RT.get_racial_learn_speeds("dwarf"), (1.30, 0.70))


class AliasTests(unittest.TestCase):
    def test_friendly_aliases(self):
        cases = {
            "mindflayer": "mindflayer", "mind flayer": "mindflayer", "Mind Flayer": "mindflayer",
            "mind-flayer": "mindflayer", "half-elf": "halfelf", "half elf": "halfelf",
            "dark elf": "drow", "halfling": "hobbit", "snake man": "snakeman",
            "cro-magnon": "cromagnon", "KOBOLD": "kobold", "celestial": "celestial mage",
        }
        for alias, key in cases.items():
            self.assertEqual(RT.normalize_race_key(alias), key, alias)
            self.assertEqual(RT.get_race_full_profile(alias)["key"], key, alias)

    def test_unknown_race_raises(self):
        with self.assertRaises(KeyError):
            RT.get_race_full_profile("dragonborn")
        with self.assertRaises(KeyError):
            RT.apply_racial_xp_rate("", 100)

    def test_profile_is_a_copy(self):
        p = RT.get_race_full_profile("kobold")
        p["vulnerabilities"]["fire"] = 9
        self.assertEqual(RT.FULL_RACE_TRAITS["kobold"]["vulnerabilities"]["fire"], 0.20)


class GameplayMathTests(unittest.TestCase):
    def test_resistance_lowers_damage(self):
        self.assertEqual(RT.apply_racial_damage_modifiers("giant", "physical", 100), 60)
        self.assertEqual(RT.apply_racial_damage_modifiers("dwarf", "physical", 100), 80)
        self.assertEqual(RT.apply_racial_damage_modifiers("dwarf", "poison", 100), 60)
        self.assertEqual(RT.apply_racial_damage_modifiers("leprechaun", "magic", 50), 30)

    def test_vulnerability_raises_damage(self):
        self.assertEqual(RT.apply_racial_damage_modifiers("kobold", "fire", 100), 120)
        self.assertEqual(RT.apply_racial_damage_modifiers("kobold", "asphyxiation", 50), 60)
        self.assertEqual(RT.apply_racial_damage_modifiers("vampire", "holy", 100), 135)
        self.assertEqual(RT.apply_racial_damage_modifiers("ent", "fire", 200), 270)

    def test_neutral_damage_unchanged(self):
        self.assertEqual(RT.apply_racial_damage_modifiers("human", "fire", 77), 77)
        self.assertEqual(RT.apply_racial_damage_modifiers("kobold", "holy", 77), 77)
        self.assertEqual(RT.apply_racial_damage_modifiers("kobold", "fire", 0), 0)

    def test_damage_returns_int(self):
        d = RT.apply_racial_damage_modifiers("kobold", "cold", 33)
        self.assertIsInstance(d, int)
        self.assertEqual(d, 40)

    def test_xp_rate_math(self):
        self.assertEqual(RT.apply_racial_xp_rate("human", 1000), 1000)
        self.assertEqual(RT.apply_racial_xp_rate("kobold", 1000), 1190)
        self.assertEqual(RT.apply_racial_xp_rate("leprechaun", 1000), 1180)
        self.assertEqual(RT.apply_racial_xp_rate("vampire", 1000), 820)
        self.assertEqual(RT.apply_racial_xp_rate("kobold", 0), 0)
        self.assertIsInstance(RT.apply_racial_xp_rate("kobold", 333), int)

    def test_charisma_high_vs_repulsive(self):
        high = [RT.get_racial_charisma_mod(k) for k in ("elf", "faerie", "drow", "vinnipier")]
        low = [RT.get_racial_charisma_mod(k) for k in ("kobold", "troll", "mindflayer", "snakeman", "xorn")]
        self.assertTrue(all(v > 0 for v in high), high)
        self.assertTrue(all(v < 0 for v in low), low)
        self.assertGreater(min(high), max(low))
        self.assertEqual(RT.get_racial_charisma_mod("elf"), 20)
        self.assertEqual(RT.get_racial_charisma_mod("faerie"), 10)
        self.assertEqual(RT.get_racial_charisma_mod("mindflayer"), -20)
        self.assertEqual(RT.get_racial_charisma_mod("human"), 0)
        # The Vampire page says "rather unattractive", so its modifier is negative.
        self.assertEqual(RT.FULL_RACE_TRAITS["vampire"]["charisma_label"], "rather unattractive")
        self.assertEqual(RT.get_racial_charisma_mod("vampire"), -10)

    def test_format_lines_are_metric(self):
        lines = RT.format_race_traits_lines("mind flayer")
        text = " ".join(lines)
        self.assertIn("cm", text)
        self.assertIn("kg", text)
        self.assertIn("110%", text)
        self.assertNotIn("feet", text)


class HardLockTests(unittest.TestCase):
    def _sources(self):
        out = []
        for path in (MODULE_PATH, TEST_PATH):
            with open(path, encoding="utf-8") as fh:
                out.append((path, fh.read()))
        return out

    def test_no_em_or_en_dashes(self):
        for path, text in self._sources():
            self.assertNotIn("\u2014", text, path)
            self.assertNotIn("\u2013", text, path)

    def test_no_banned_words_or_cliches(self):
        for path, text in self._sources():
            low = text.lower()
            self.assertNotIn("ill" + "ium", low, path)
            self.assertNotIn("0.9" + " m", low, path)
            self.assertNotIn("crev" + "ice", low, path)

    def test_no_imperial_units_in_output(self):
        for key in RT.FULL_RACE_TRAITS:
            text = " ".join(RT.format_race_traits_lines(key)).lower()
            for bad in ("feet", "inch", " lb", "pound"):
                self.assertNotIn(bad, text, key)

    def test_no_evennia_import(self):
        with open(MODULE_PATH, encoding="utf-8") as fh:
            text = fh.read()
        self.assertNotIn("import evennia", text)
        self.assertNotIn("from evennia", text)


if __name__ == "__main__":
    unittest.main()
