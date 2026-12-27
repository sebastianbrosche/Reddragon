"""Tests for HOLM world memory and the Valenholm Chronicle newspaper."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, GAME)

from world import world_memory as wm  # noqa: E402
from world import newspaper as np  # noqa: E402

WORLD_DIR = os.path.join(GAME, "world")
FILES = [
    os.path.join(WORLD_DIR, "world_memory.py"),
    os.path.join(WORLD_DIR, "newspaper.py"),
    os.path.abspath(__file__),
]


class TestLayers(unittest.TestCase):
    def test_three_layers_separate(self):
        s = wm.new_state()
        for layer in (wm.LAYER_WEEKLY, wm.LAYER_CARRIED, wm.LAYER_LEGACY):
            self.assertIn(layer, s)
        self.assertFalse(wm.PERSISTENCE_LAYERS[wm.LAYER_WEEKLY]["survives_submersion"])
        self.assertTrue(wm.PERSISTENCE_LAYERS[wm.LAYER_CARRIED]["survives_submersion"])
        self.assertTrue(wm.PERSISTENCE_LAYERS[wm.LAYER_LEGACY]["survives_submersion"])

    def test_layer_of(self):
        self.assertEqual(wm.layer_of("quest_progress"), wm.LAYER_WEEKLY)
        self.assertEqual(wm.layer_of("politics"), wm.LAYER_CARRIED)
        self.assertEqual(wm.layer_of("true_prestige"), wm.LAYER_LEGACY)
        self.assertEqual(wm.layer_of("first_discoverers"), wm.LAYER_LEGACY)
        with self.assertRaises(KeyError):
            wm.layer_of("nonsense")


class TestSuccession(unittest.TestCase):
    def test_founding_leader(self):
        s = wm.new_state()
        cur = wm.current_leader(s, "pinewood_pack")
        self.assertEqual(cur["leader"], "Greyfang, Alpha of the Pinewood Pack")
        self.assertEqual(cur["territory"], "the Pinewood")

    def test_no_kill_same_leader_next_reboot(self):
        s = wm.new_state()
        nxt = wm.resolve_next_reboot_leader(s, "pinewood_pack")
        self.assertFalse(nxt["succession"])
        self.assertEqual(nxt["leader"], "Greyfang, Alpha of the Pinewood Pack")

    def test_kill_promotes_named_successor_same_territory(self):
        s = wm.new_state()
        wm.record_leader_kill(s, "pinewood_pack", killer="Bram")
        # Same reboot: the pack is not removed and the leader record stands until submersion.
        self.assertTrue(wm.current_leader(s, "pinewood_pack")["slain_this_reboot"])
        nxt = wm.resolve_next_reboot_leader(s, "pinewood_pack")
        self.assertTrue(nxt["succession"])
        self.assertEqual(nxt["leader"], "Scar-Ear, Heir of Greyfang")
        self.assertEqual(nxt["territory"], "the Pinewood")
        self.assertEqual(nxt["territory_rooms"], ["Pinewood Edge", "Pinewood Hollow", "Old Wolf Den"])
        self.assertIn("remembers the blades that felled Greyfang", nxt["memory"])
        self.assertTrue(nxt["tweak"])

    def test_double_kill_does_not_stack(self):
        s = wm.new_state()
        wm.record_leader_kill(s, "pinewood_pack")
        again = wm.record_leader_kill(s, "pinewood_pack")
        self.assertTrue(again["already_recorded"])
        wm.apply_great_submersion(s)
        self.assertEqual(wm.current_leader(s, "pinewood_pack")["generation"], 1)

    def test_submersion_applies_succession_and_clears_weekly(self):
        s = wm.new_state(reboot_number=3)
        wm.record_leader_kill(s, "pinewood_pack", killer="Bram")
        summary = wm.apply_great_submersion(s)
        self.assertEqual(summary["new_reboot"], 4)
        self.assertEqual(len(summary["successions"]), 1)
        cur = wm.current_leader(s, "pinewood_pack")
        self.assertEqual(cur["leader"], "Scar-Ear, Heir of Greyfang")
        self.assertFalse(cur["slain_this_reboot"])
        self.assertEqual(s[wm.LAYER_WEEKLY]["leader_kills"], {})
        # Other packs unchanged.
        self.assertEqual(wm.current_leader(s, "saltmarsh_brood")["leader"],
                         "Old Snapjaw, Matriarch of the Saltmarsh Brood")

    def test_chain_never_empties_zone(self):
        s = wm.new_state()
        seen = []
        for _ in range(12):
            wm.record_leader_kill(s, "saltmarsh_brood")
            wm.apply_great_submersion(s)
            cur = wm.current_leader(s, "saltmarsh_brood")
            self.assertTrue(cur["leader"])
            self.assertEqual(cur["territory"], "the Saltmarsh Reeds")
            seen.append(cur["leader"])
        self.assertTrue(any("Litter" in n for n in seen))

    def test_unknown_pack(self):
        with self.assertRaises(KeyError):
            wm.record_leader_kill(wm.new_state(), "no_such_pack")


class TestPolitics(unittest.TestCase):
    def test_help_carries_over(self):
        s = wm.new_state()
        wm.record_political_deed(s, "House Bram", "exiled_king", "helped")
        wm.record_political_deed(s, "House Bram", "exiled_king", "saved")
        wm.apply_great_submersion(s)
        carried = wm.carry_over_politics(s)
        rec = carried["House Bram|exiled_king"]
        self.assertEqual(rec["reputation"], 30)
        self.assertEqual(rec["standing"], "ally")
        self.assertEqual(rec["dynasty_bonus_pct"], 1)
        self.assertIn("friend", rec["memory"])

    def test_betrayal_remembered(self):
        s = wm.new_state()
        wm.record_political_deed(s, "Vessa", "valenholm_crown", "betrayed")
        wm.apply_great_submersion(s)
        rec = wm.carry_over_politics(s)["Vessa|valenholm_crown"]
        self.assertEqual(rec["standing"], "traitor")
        self.assertIn("betrayed", rec["memory"])
        self.assertIn("Vessa Named Traitor", wm.politics_headlines(s)[0])

    def test_unknown_deed(self):
        with self.assertRaises(ValueError):
            wm.record_political_deed(wm.new_state(), "A", "exiled_king", "danced")

    def test_bonus_capped(self):
        self.assertEqual(wm.dynasty_bonus_pct(1000), 5)
        self.assertEqual(wm.dynasty_bonus_pct(-50), 0)


class TestWeapons(unittest.TestCase):
    def test_pedigree_and_trait(self):
        s = wm.new_state()
        wm.record_weapon_owner(s, "ember_blade", "Aldric", weapon_name="Ember Blade")
        wm.record_weapon_owner(s, "ember_blade", "Mira")
        wm.record_weapon_owner(s, "ember_blade", "Mira")
        rec = wm.record_weapon_boss_kill(s, "ember_blade", "the Ash-Wyrm", family="ash wyrm", wielder="Mira")
        self.assertEqual(len(rec["owners"]), 2)
        self.assertEqual(rec["traits"][0]["name"], "Bane of the Ash-Wyrm")
        self.assertEqual(wm.weapon_damage_bonus_pct(s, "ember_blade", "ash wyrm"), 3)
        self.assertEqual(wm.weapon_damage_bonus_pct(s, "ember_blade", "wolf"), 0)
        text = wm.format_weapon_pedigree(s, "ember_blade")
        self.assertIn("Borne by: Aldric, Mira.", text)
        self.assertIn("Bane of the Ash-Wyrm", text)

    def test_trait_not_duplicated(self):
        s = wm.new_state()
        wm.record_weapon_boss_kill(s, "w", "Ash-Wyrm", family="ash wyrm")
        rec = wm.record_weapon_boss_kill(s, "w", "Elder Ash-Wyrm", family="ash wyrm")
        self.assertEqual(len(rec["traits"]), 1)

    def test_antique_mirrored_to_legacy_and_survives(self):
        s = wm.new_state()
        wm.record_weapon_owner(s, "kings_sword", "Old King", antique=True)
        wm.apply_great_submersion(s)
        self.assertIn("kings_sword", s[wm.LAYER_LEGACY]["antique_gear"])
        self.assertIn("kings_sword", s[wm.LAYER_CARRIED]["weapons"])

    def test_unknown_weapon(self):
        self.assertIn("no recorded history", wm.format_weapon_pedigree(wm.new_state(), "x"))


class TestQuests(unittest.TestCase):
    def test_deterministic(self):
        for q in wm.QUEST_SKELETONS:
            a = wm.generate_cycle_quest_instance(q, 5)
            b = wm.generate_cycle_quest_instance(q, 5)
            self.assertEqual(a, b)

    def test_skeleton_constant_particular_rotates(self):
        particulars = set()
        for n in range(1, 30):
            inst = wm.generate_cycle_quest_instance("shrine_offering", n)
            self.assertEqual(inst["skeleton"], ["talk", "find", "deliver"])
            self.assertEqual(len(inst["steps"]), 3)
            self.assertTrue(inst["steps"][0].startswith("Talk to Sister Alenne"))
            self.assertIn(inst["particular"], inst["steps"][1])
            self.assertIn("Moon Shrine", inst["steps"][2])
            particulars.add(inst["particular"])
        self.assertGreater(len(particulars), 1)

    def test_unknown_quest(self):
        with self.assertRaises(KeyError):
            wm.generate_cycle_quest_instance("nope", 1)


class TestLegacyAndSubmersion(unittest.TestCase):
    def test_legacy_never_wiped_weekly_wiped(self):
        s = wm.new_state()
        wm.record_legacy(s, "true_prestige", "Bram", 2)
        wm.record_legacy(s, "task_points", "Bram", 140)
        wm.record_first_discovery(s, "sunken_gate", "Mira")
        again = wm.record_first_discovery(s, "sunken_gate", "Bram")
        self.assertTrue(again["already_claimed"])
        s[wm.LAYER_WEEKLY]["quest_progress"]["shrine_offering"] = 2
        s[wm.LAYER_WEEKLY]["ground_loot"].append("rusty sword")
        wm.apply_great_submersion(s)
        self.assertEqual(s[wm.LAYER_LEGACY]["true_prestige"]["Bram"], 2)
        self.assertEqual(s[wm.LAYER_LEGACY]["task_points"]["Bram"], 140)
        self.assertEqual(s[wm.LAYER_LEGACY]["first_discoverers"]["sunken_gate"]["discoverer"], "Mira")
        self.assertEqual(s[wm.LAYER_WEEKLY]["quest_progress"], {})
        self.assertEqual(s[wm.LAYER_WEEKLY]["ground_loot"], [])

    def test_legacy_rejects_non_legacy(self):
        with self.assertRaises(ValueError):
            wm.record_legacy(wm.new_state(), "politics", "x", 1)

    def test_summary(self):
        m = wm.memory_summary(wm.new_state())
        self.assertIn("packs", m[wm.LAYER_CARRIED])


class TestNewspaper(unittest.TestCase):
    def _state(self):
        mem = wm.new_state(reboot_number=2)
        wm.record_leader_kill(mem, "pinewood_pack", killer="Bram")
        return {
            "memory": mem,
            "day_in_cycle": 2,
            "moon_silt": {"supply": "scarce", "price_copper": 42, "trend": "rising"},
        }

    def test_submit_and_verify(self):
        ps = np.new_paper_state()
        r = np.submit_rumour(ps, "Mira", "A pale wolf was seen near the Old Wolf Den.", "sighting")
        self.assertTrue(r["accepted"])
        self.assertEqual(r["rumour"]["reward_copper"], 0)
        dup = np.submit_rumour(ps, "Bram", "A pale wolf was seen near the Old Wolf Den.")
        self.assertFalse(dup["accepted"])
        v = np.verify_rumour(ps, r["rumour"]["id"])
        self.assertEqual(v["reward_copper"], np.RUMOUR_REWARD_COPPER)
        self.assertEqual(np.verify_rumour(ps, r["rumour"]["id"])["reward_copper"], 0)

    def test_submit_rejections(self):
        ps = np.new_paper_state()
        self.assertFalse(np.submit_rumour(ps, "Mira", "short")["accepted"])
        self.assertFalse(np.submit_rumour(ps, "Mira", "x" * 300)["accepted"])
        self.assertFalse(np.submit_rumour(ps, "Mira", "Let us delve into the tapestry of fate.")["accepted"])
        self.assertFalse(np.submit_rumour(ps, "Mira", "Something happened at the docks.", "gossip")["accepted"])

    def test_issue_sections(self):
        st = self._state()
        np.submit_rumour(st.setdefault("paper", np.new_paper_state()), "Mira",
                         "The eel-seller pays double for marsh pearls.", "tip", verified=True)
        np.submit_rumour(st["paper"], "Bram", "An unverified whisper from the docks.")
        issue = np.publish_issue(st)
        self.assertEqual(issue["issue_number"], 1)
        self.assertTrue(any("Scar-Ear, Heir of Greyfang" in l for l in issue["pack_watch"]))
        self.assertTrue(any("remembers the blades that felled Greyfang" in l for l in issue["pack_watch"]))
        self.assertEqual(issue["front_page"]["headline"], "Greyfang Falls in the Pinewood")
        self.assertTrue(any("scarce" in l for l in issue["market"]))
        self.assertTrue(any("42 copper" in l for l in issue["market"]))
        self.assertTrue(any("Lowest tide comes in 2 days" in l for l in issue["tide"]))
        self.assertTrue(any("5 days remain until the Great Submersion" in l for l in issue["tide"]))
        joined = " ".join(issue["rumours"])
        self.assertIn("marsh pearls", joined)
        self.assertNotIn("unverified whisper", joined)
        issue2 = np.publish_issue(st)
        self.assertEqual(issue2["issue_number"], 2)

    def test_headline_sources(self):
        st = self._state()
        st["anchor_boss_fallen"] = {"name": "The Ash-Wyrm", "slayer": "Mira"}
        self.assertEqual(np.publish_issue(st)["front_page"]["headline"], "Ash-Wyrm Falls")
        st2 = self._state()
        wm.record_political_deed(st2["memory"], "Vessa", "valenholm_crown", "betrayed")
        self.assertIn("Vessa Named Traitor", np.publish_issue(st2)["front_page"]["headline"])
        st3 = {"day_in_cycle": 1}
        self.assertEqual(np.publish_issue(st3)["front_page"]["headline"], "Quiet Week in Valenholm")

    def test_tide_edges(self):
        low = np.publish_issue({"day_in_cycle": 4})
        self.assertTrue(any("Lowest tide is today" in l for l in low["tide"]))
        last = np.publish_issue({"day_in_cycle": 7})
        self.assertTrue(any("align tonight" in l for l in last["tide"]))
        self.assertTrue(any("Lowest tide comes in 4 days" in l for l in last["tide"]))

    def test_format_width_and_sections(self):
        st = self._state()
        np.submit_rumour(st.setdefault("paper", np.new_paper_state()), "Mira",
                         "A very long tip " + "about the tide pools and the silt gatherers " * 6, "tip", verified=True)
        text = np.format_newspaper_issue(np.publish_issue(st))
        for line in text.split("\n"):
            self.assertLessEqual(len(line), 78, line)
        for heading in ("The Valenholm Chronicle", "FRONT PAGE", "WILDERNESS AND PACK WATCH",
                        "MARKET AND MOON-SILT WIRE", "LUNAR AND TIDE FORECAST",
                        "TAVERN RUMOURS AND PLAYER TIPS"):
            self.assertIn(heading, text)

    def test_commands(self):
        st = self._state()
        out = np.handle_paper_command(st, "Mira", "")
        self.assertIn("The Valenholm Chronicle", out)
        out = np.handle_paper_command(st, "Mira", "submit tip The ferry master hides a spare oar.")
        self.assertIn("editors", out)
        self.assertEqual(st["paper"]["rumours"][0]["category"], "tip")
        self.assertIn("Submit what?", np.handle_paper_command(st, "Mira", "submit"))
        self.assertIn("news", np.COMMAND_ALIASES)
        self.assertIn("read paper", np.COMMAND_ALIASES)

    def test_submitted_dashes_cleaned(self):
        ps = np.new_paper_state()
        dash = chr(0x2014)
        r = np.submit_rumour(ps, "Mira", "The old mill is quiet" + dash + "too quiet by far.")
        self.assertTrue(r["accepted"])
        self.assertNotIn(dash, r["rumour"]["text"])


class TestStyle(unittest.TestCase):
    def test_no_long_dashes(self):
        for path in FILES:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn(chr(0x2014), text, path)
            self.assertNotIn(chr(0x2013), text, path)

    def test_no_imperial_units(self):
        import re
        for path in FILES[:2]:
            with open(path, encoding="utf-8") as fh:
                text = fh.read().lower()
            for word in ("feet", "foot", "inch", "pound", "mile", "yard"):
                self.assertIsNone(re.search(r"\b" + word + r"s?\b", text), (path, word))


if __name__ == "__main__":
    unittest.main()
