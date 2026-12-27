"""Unit tests for HOLM potions, scrolls and racial training caps."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world import potions_and_scrolls as PS  # noqa: E402
from world import races  # noqa: E402

MODULE_PATH = os.path.join(GAME, "world", "potions_and_scrolls.py")
TEST_PATH = os.path.abspath(__file__)


def fresh_state(race="human", **kw):
    s = {"race": race, "hp": 10, "max_hp": 600, "mana": 5, "max_mana": 300,
         "stamina": 5, "max_stamina": 200, "skills": {}, "spells": {}, "conditions": []}
    s.update(kw)
    return s


class RacialCapTests(unittest.TestCase):
    def test_every_race_resolves(self):
        self.assertGreaterEqual(len(races.RACES), 30)
        for key, race in races.RACES.items():
            caps = PS.get_racial_caps(key)
            self.assertEqual(caps["race"], race["name"])
            for field in ("skill_max_pct", "spell_max_pct", "mana_regen_mult", "hp_regen_mult", "note"):
                self.assertIn(field, caps)
            self.assertGreater(caps["skill_max_pct"], 0)
            self.assertGreater(caps["spell_max_pct"], 0)
            self.assertTrue(caps["note"].strip())
            self.assertNotIn("\n", caps["note"])

    def test_aliases(self):
        self.assertEqual(PS.get_racial_caps("Mind Flayer")["race"], "Mindflayer")
        self.assertEqual(PS.get_racial_caps("dark elf")["race"], "Drow")
        self.assertEqual(PS.get_racial_caps("halfling")["race"], "Hobbit")
        self.assertEqual(PS.get_racial_caps("Ghost")["skill_max_pct"], 95)
        with self.assertRaises(KeyError):
            PS.get_racial_caps("dragonborn")

    def test_mindflayer_110_vs_tanks(self):
        self.assertEqual(PS.get_racial_caps("mindflayer")["spell_max_pct"], 110)
        for tank in ("dwarf", "giant", "troll", "ogier", "minotaur", "xorn"):
            self.assertLess(PS.get_racial_caps(tank)["spell_max_pct"], 90, tank)
        self.assertEqual(PS.get_racial_caps("giant")["spell_max_pct"], 20)
        self.assertEqual(PS.get_racial_caps("troll")["spell_max_pct"], 10)
        self.assertEqual(PS.get_racial_caps("dwarf")["spell_max_pct"], 85)
        mf = PS.get_racial_caps("mindflayer")
        self.assertGreater(mf["mana_regen_mult"], PS.get_racial_caps("human")["mana_regen_mult"])
        self.assertLess(mf["hp_regen_mult"], PS.get_racial_caps("troll")["hp_regen_mult"])
        self.assertEqual(PS.get_racial_caps("troll")["hp_regen_mult"], 2.0)

    def test_matches_wildchild_table(self):
        table = {"leprechaun": (80, 90), "snakeman": (95, 100), "hobbit": (100, 75),
                 "minotaur": (100, 50), "human": (95, 95), "goblin": (95, 60)}
        for key, (skm, spm) in table.items():
            c = PS.get_racial_caps(key)
            self.assertEqual((c["skill_max_pct"], c["spell_max_pct"]), (skm, spm), key)

    def test_effective_cap(self):
        self.assertEqual(PS.compute_effective_cap("mindflayer", "spell"), 110)
        self.assertEqual(PS.compute_effective_cap("mindflayer", "spell", 10), 120)
        self.assertEqual(PS.compute_effective_cap("dwarf", "spell", 10), 95)
        self.assertEqual(PS.compute_effective_cap("mindflayer", "spells", 999), PS.LEGENDARY_HARD_CAP_PCT)
        self.assertEqual(PS.compute_effective_cap("mindflayer", "skill", -5), 90)
        with self.assertRaises(ValueError):
            PS.compute_effective_cap("human", "luck")


class CatalogTests(unittest.TestCase):
    def test_required_items_exist(self):
        for k in ("minor_healing_potion", "lesser_healing_potion", "greater_healing_potion",
                  "superior_healing_potion", "mana_draft", "greater_mana_elixir",
                  "stamina_tonic", "venombane_antidote"):
            self.assertEqual(PS.POTIONS_CATALOG[k]["category"], "potion")
        for k in ("scroll_of_mending", "scroll_of_greater_healing", "scroll_of_cleansing",
                  "scroll_of_restoration", "scroll_of_valenholm_recall", "scroll_of_stone_ward"):
            self.assertEqual(PS.SCROLLS_CATALOG[k]["category"], "scroll")
        for k in ("hell_kissed_elixir", "moon_forged_draught", "archon_ichor"):
            self.assertEqual(PS.LEGENDARY_ELIXIRS[k]["category"], "legendary_elixir")
        self.assertEqual(PS.LEGENDARY_ELIXIRS["hell_kissed_elixir"]["name"], "Hell-Kissed Potion")
        self.assertEqual(len(PS.ALL_CONSUMABLES),
                         len(PS.POTIONS_CATALOG) + len(PS.SCROLLS_CATALOG) + len(PS.LEGENDARY_ELIXIRS))

    def test_item_fields(self):
        for k, item in PS.ALL_CONSUMABLES.items():
            self.assertEqual(item["key"], k)
            for f in ("name", "desc", "weight_kg", "category", "base_cooldown_s", "effects", "copper_value"):
                self.assertIn(f, item, k)
            self.assertIn(item["category"], ("potion", "scroll", "legendary_elixir"))
            self.assertGreater(item["weight_kg"], 0)
            self.assertLess(item["weight_kg"], 2)
            self.assertGreater(item["base_cooldown_s"], 0)
            self.assertGreater(item["copper_value"], 0)
            self.assertTrue(item["effects"])
            self.assertGreater(len(item["desc"]), 40)

    def test_find_consumable(self):
        self.assertEqual(PS.find_consumable("Hell-Kissed Potion")["key"], "hell_kissed_elixir")
        self.assertEqual(PS.find_consumable("scroll of mending")["key"], "scroll_of_mending")
        self.assertIsNone(PS.find_consumable("banana"))


class CooldownTests(unittest.TestCase):
    def test_separate_lanes(self):
        tr = PS.ConsumableCooldownTracker()
        st = fresh_state()
        r1 = PS.use_consumable("healing_potion", tr, st, 100.0)
        self.assertTrue(r1["ok"])
        self.assertEqual(r1["lane"], "potion")
        r2 = PS.use_consumable("lesser_healing_potion", tr, st, 101.0)
        self.assertFalse(r2["ok"])
        self.assertEqual(r2["reason"], "cooldown")
        r3 = PS.use_consumable("scroll_of_mending", tr, st, 101.0)
        self.assertTrue(r3["ok"], r3["message"])
        self.assertEqual(r3["lane"], "scroll")
        r4 = PS.use_consumable("scroll_of_greater_healing", tr, st, 102.0)
        self.assertEqual(r4["reason"], "cooldown")
        r5 = PS.use_consumable("healing_potion", tr, st, 100.0 + r1["cooldown_s"])
        self.assertTrue(r5["ok"])

    def test_buffs_reduce_and_debuffs_increase(self):
        base = PS.POTIONS_CATALOG["healing_potion"]["base_cooldown_s"]
        tr = PS.ConsumableCooldownTracker()
        self.assertEqual(tr.effective_cooldown("potion", base, 0), base)
        tr.add_modifier(PS.make_modifier("alchemist_satchel"))
        reduced = tr.effective_cooldown("potion", base, 0)
        self.assertAlmostEqual(reduced, base * 0.8)
        tr.add_modifier(PS.make_modifier("quick_hands_buff"))
        self.assertAlmostEqual(tr.effective_cooldown("potion", base, 0), base * 0.65)
        # satchel does not touch scrolls
        sbase = PS.SCROLLS_CATALOG["scroll_of_mending"]["base_cooldown_s"]
        self.assertAlmostEqual(tr.effective_cooldown("scroll", sbase, 0), sbase * 0.85)
        tr2 = PS.ConsumableCooldownTracker()
        tr2.add_modifier(PS.make_modifier("frost_chill_debuff"))
        self.assertAlmostEqual(tr2.effective_cooldown("potion", base, 0), base * 1.3)
        tr2.add_modifier(PS.make_modifier("potion_sickness"))
        self.assertAlmostEqual(tr2.effective_cooldown("potion", base, 0), base * 1.7)
        tr2.add_modifier(PS.make_modifier("boss_ward_suppression"))
        self.assertGreater(tr2.effective_cooldown("potion", base, 0), base * 1.7)

    def test_floor_ceiling_and_expiry(self):
        tr = PS.ConsumableCooldownTracker()
        for key in ("alchemist_satchel", "quick_hands_buff", "scribe_focus_buff"):
            tr.add_modifier(PS.make_modifier(key))
        tr.add_modifier(PS.CooldownModifier("haste_aura", -80))
        self.assertEqual(tr.effective_cooldown("potion", 12.0, 0), PS.COOLDOWN_FLOOR_S)
        tr2 = PS.ConsumableCooldownTracker()
        tr2.add_modifier(PS.CooldownModifier("doom", 2000))
        self.assertEqual(tr2.effective_cooldown("scroll", 30.0, 0), PS.COOLDOWN_CEILING_S)
        self.assertEqual(tr2.effective_cooldown("legendary_elixir", 240.0, 0), PS.COOLDOWN_CEILING_S)
        tr3 = PS.ConsumableCooldownTracker()
        tr3.add_modifier(PS.make_modifier("frost_chill_debuff", now=10.0, duration_s=5.0))
        self.assertGreater(tr3.effective_cooldown("potion", 20.0, 12.0), 20.0)
        self.assertEqual(tr3.effective_cooldown("potion", 20.0, 16.0), 20.0)

    def test_modifier_changes_started_cooldown(self):
        tr = PS.ConsumableCooldownTracker()
        tr.add_modifier(PS.make_modifier("quick_hands_buff"))
        st = fresh_state()
        r = PS.use_consumable("mana_draft", tr, st, 0.0)
        self.assertAlmostEqual(r["cooldown_s"], 15.0 * 0.85)
        self.assertIn("ready in", " ".join(tr.status_lines(1.0)))


class UseTests(unittest.TestCase):
    def test_heal_caps_at_max(self):
        tr = PS.ConsumableCooldownTracker()
        st = fresh_state(hp=580)
        r = PS.use_consumable("superior_healing_potion", tr, st, 0)
        self.assertEqual(st["hp"], 600)
        self.assertEqual(r["applied"]["healed_hp"], 20)
        self.assertIn("Superior Healing Potion", r["message"])

    def test_antidote_and_cleansing(self):
        tr = PS.ConsumableCooldownTracker()
        st = fresh_state(conditions=["poison", "curse"])
        PS.use_consumable("venombane_antidote", tr, st, 0)
        self.assertEqual(st["conditions"], ["curse"])
        PS.use_consumable("scroll_of_cleansing", tr, st, 0)
        self.assertEqual(st["conditions"], [])

    def test_recall_blocked_in_combat(self):
        tr = PS.ConsumableCooldownTracker()
        st = fresh_state(in_combat=True, location="Sunken Ossuary")
        r = PS.use_consumable("scroll_of_valenholm_recall", tr, st, 0)
        self.assertFalse(r["ok"])
        self.assertTrue(tr.is_ready("scroll", 0))
        st["in_combat"] = False
        r = PS.use_consumable("scroll_of_valenholm_recall", tr, st, 0)
        self.assertTrue(r["ok"])
        self.assertEqual(st["location"], "Valenholm")

    def test_unknown_item(self):
        r = PS.use_consumable("rock", PS.ConsumableCooldownTracker(), fresh_state(), 0)
        self.assertEqual(r["reason"], "unknown_item")


class OvercapTests(unittest.TestCase):
    def test_hell_kissed_pushes_mindflayer_past_110(self):
        tr = PS.ConsumableCooldownTracker()
        st = fresh_state("mindflayer", spells={"mind lance": 110})
        r = PS.use_consumable("hell_kissed_elixir", tr, st, 0, target_skill="mind lance")
        self.assertTrue(r["ok"], r["message"])
        info = r["applied"]["overcap"]
        self.assertEqual(info["racial_cap_pct"], 110)
        self.assertEqual(info["new_cap_pct"], 120)
        self.assertEqual(st["spells"]["mind lance"], 120)
        self.assertEqual(info["duration"], "permanent")
        self.assertIn("Hell-Kissed Potion", r["message"])

    def test_hell_kissed_dwarf_spell(self):
        st = fresh_state("dwarf", spells={"spark": 85})
        r = PS.use_consumable("hell_kissed_elixir", PS.ConsumableCooldownTracker(), st, 0, target_skill="spark")
        self.assertTrue(r["ok"])
        self.assertEqual(st["spells"]["spark"], 95)

    def test_hard_cap_never_explodes(self):
        st = fresh_state("mindflayer", spells={"mind lance": 110})
        for i in range(5):
            PS.use_consumable("hell_kissed_elixir", PS.ConsumableCooldownTracker(), st, i * 10000,
                              target_skill="mind lance")
        self.assertLessEqual(st["spells"]["mind lance"], PS.LEGENDARY_HARD_CAP_PCT)
        self.assertEqual(st["spells"]["mind lance"], 125)

    def test_needs_target(self):
        tr = PS.ConsumableCooldownTracker()
        r = PS.use_consumable("hell_kissed_elixir", tr, fresh_state(), 0)
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"], "needs_target")
        self.assertTrue(tr.is_ready("legendary_elixir", 0))

    def test_moon_forged_skill_only_and_reboot(self):
        st = fresh_state("hobbit", skills={"backstab": 100}, spells={"spark": 10})
        r = PS.use_consumable("moon_forged_draught", PS.ConsumableCooldownTracker(), st, 0, target_skill="spark")
        self.assertTrue(r["ok"])
        self.assertEqual(r["applied"]["overcap"]["kind"], "skill")
        self.assertEqual(st["overcaps"]["skill"]["spark"], 5)
        st2 = fresh_state("hobbit", skills={"backstab": 100})
        PS.use_consumable("moon_forged_draught", PS.ConsumableCooldownTracker(), st2, 0, target_skill="backstab")
        self.assertEqual(st2["skills"]["backstab"], 105)
        PS.expire_reboot_overcaps(st2)
        self.assertEqual(st2["skills"]["backstab"], 100)

    def test_archon_ichor_spell_and_surge(self):
        st = fresh_state("snakeman", spells={"firebolt": 100})
        r = PS.use_consumable("archon_ichor", PS.ConsumableCooldownTracker(), st, 50, target_skill="firebolt")
        self.assertTrue(r["ok"])
        self.assertEqual(st["spells"]["firebolt"], 105)
        self.assertEqual(st["buffs"]["mana_surge"]["mult"], 2.0)

    def test_legendary_lane_separate(self):
        tr = PS.ConsumableCooldownTracker()
        st = fresh_state("human", skills={"slash": 95})
        PS.use_consumable("hell_kissed_elixir", tr, st, 0, target_skill="slash")
        self.assertTrue(PS.use_consumable("healing_potion", tr, st, 1)["ok"])
        self.assertEqual(PS.use_consumable("archon_ichor", tr, st, 2, target_skill="slash")["reason"], "cooldown")


class HygieneTests(unittest.TestCase):
    def test_no_banned_text(self):
        for path in (MODULE_PATH, TEST_PATH):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn("\u2014", text, path)
            self.assertNotIn("\u2013", text, path)
            self.assertNotIn("Ill" + "ium", text, path)
            self.assertNotIn("0.9" + " m", text, path)
            self.assertNotIn("islandsofmyth" + ".org", text, path)
        for item in PS.ALL_CONSUMABLES.values():
            self.assertNotRegex(item["desc"], r"\b(feet|foot|inch|inches|lb|lbs|pound)\b")

    def test_pure_python(self):
        with open(MODULE_PATH, encoding="utf-8") as fh:
            text = fh.read()
        self.assertNotIn("import evennia", text)
        self.assertNotIn("from evennia", text)


if __name__ == "__main__":
    unittest.main()
