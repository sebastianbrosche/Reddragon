"""
Unit tests for world.wildchild_guild_tree.

Verifies 100% Wildchild guild tree coverage, Snoop Necromancer mechanics,
every mastery link from 0% to 100%, cross-skill synergies, Lava Mage
reboot-bound gear expiration, NPC Guild Master fallback vs. player pricing,
live-Healer-only reincarnate/reborn, and HOLM hard locks.
"""

from __future__ import annotations

import pathlib
import re
import sys
import unittest

GAME_DIR = pathlib.Path(__file__).resolve().parents[2]
if str(GAME_DIR) not in sys.path:
    sys.path.insert(0, str(GAME_DIR))

from world import wildchild_guild_tree as WGT


class TestWildchildGuildTree(unittest.TestCase):
    def test_hierarchy_and_non_empty_abilities(self):
        self.assertGreaterEqual(len(WGT.WILDCHILD_GUILDS), 130)
        for slug, g in WGT.WILDCHILD_GUILDS.items():
            self.assertIn(g["tier"], (1, 2, 3, 4), f"Invalid tier on {slug}")
            if g["parent"] is not None:
                self.assertIn(g["parent"], WGT.WILDCHILD_GUILDS, f"Missing parent {g['parent']} for {slug}")
            abilities = g["skills"] + g["spells"]
            self.assertTrue(abilities, f"Guild {slug} has no skills or spells")
            for sk in g["skills"]:
                self.assertIn(sk, WGT.WILDCHILD_SKILLS, f"Guild {slug} references unknown skill {sk}")
            for sp in g["spells"]:
                self.assertIn(sp, WGT.WILDCHILD_SPELLS, f"Guild {slug} references unknown spell {sp}")
            for m in g["masteries"]:
                self.assertIn(m, WGT.WILDCHILD_SKILLS, f"Guild {slug} references unknown mastery {m}")
                self.assertTrue(WGT.WILDCHILD_SKILLS[m]["is_mastery"], f"{m} is not flagged is_mastery")
                self.assertIn(m, WGT.MASTERY_LINKS, f"Mastery {m} missing from MASTERY_LINKS")

    def test_key_guilds_and_all_alpha_trees_present(self):
        required = [
            # 15 Alpha roots
            "warrior", "martial_artist", "woodsman", "elemental", "druid",
            "shapeshifter", "evoker", "cosmologist", "abjurer", "weaver",
            "necromancer", "unraveller", "psychics", "acrobat", "lurker",
            # Signature sub-guilds
            "lava_mage", "mist_mage", "nether_mage", "healer", "paladin",
            "bone_mage", "necroscope", "voodooist", "dreadlord", "embalmer",
            "scourge", "stygian_sorcerer", "blood_brother", "lords_of_undeath", "high_lich",
            "witch", "sorcerer", "dragon_master", "dragon_lord", "champion_of_the_crown",
            # Freestanding & Trap Assassin
            "blacksmith", "enchanter", "master_enchanter", "navigator",
            "master_navigator", "traveler", "cartographers_guild",
            "bartender", "alchemist", "poisoncraft", "order_of_the_trap_assassin",
        ]
        for slug in required:
            self.assertIn(slug, WGT.WILDCHILD_GUILDS, f"Required guild missing: {slug}")

    def test_snoop_necromancer_mechanics(self):
        spec = WGT.SNOOP_NECROMANCER_SPEC
        self.assertEqual(len(spec["familiars"]), 8)
        self.assertEqual(spec["familiars"]["zombie"]["max_level"], 60)
        self.assertEqual(spec["familiars"]["abomination"]["max_level"], 75)
        self.assertEqual(spec["familiars"]["mummy"]["max_level"], 75)
        self.assertEqual(spec["familiars"]["wraith"]["max_level"], 75)
        self.assertEqual(spec["familiars"]["vampire"]["max_level"], 75)
        self.assertEqual(len(spec["flesh_molding_rituals"]), 7)
        for ritual in ("parenga", "roro", "torkaha", "kaha_o_tunana", "pupuhi", "tauoranga", "tumatarau"):
            self.assertIn(ritual, spec["flesh_molding_rituals"])
            self.assertIn(ritual, WGT.WILDCHILD_SPELLS)
        for secret in spec["high_lich"]["secret_spells"]:
            self.assertIn(secret, WGT.WILDCHILD_SPELLS)

    def test_every_mastery_link_measurably_changes_evaluate_ability(self):
        self.assertGreaterEqual(len(WGT.MASTERY_LINKS), 45)
        for mastery_slug, link in WGT.MASTERY_LINKS.items():
            self.assertIn(mastery_slug, WGT.WILDCHILD_SKILLS, f"Mastery {mastery_slug} not in WILDCHILD_SKILLS")
            self.assertTrue(link["targets"], f"Mastery {mastery_slug} has no targets")
            changed_any = False
            for target in link["targets"]:
                # Confirm target exists
                WGT.get_ability(target)
                base_eval = WGT.evaluate_ability(target, {target: 70.0, mastery_slug: 0.0})
                max_eval = WGT.evaluate_ability(target, {target: 70.0, mastery_slug: 100.0})
                diffs = (
                    max_eval["effective_power"] != base_eval["effective_power"]
                    or max_eval["effective_mana_cost"] != base_eval["effective_mana_cost"]
                    or max_eval["effective_cast_rounds"] != base_eval["effective_cast_rounds"]
                    or max_eval["effective_duration_rounds"] != base_eval["effective_duration_rounds"]
                    or max_eval["resist_penetration"] != base_eval["resist_penetration"]
                    or max_eval["crit_chance"] != base_eval["crit_chance"]
                    or max_eval["misfire_chance"] != base_eval["misfire_chance"]
                )
                if diffs:
                    changed_any = True
            self.assertTrue(
                changed_any,
                f"Mastery {mastery_slug} did not measurably alter evaluate_ability() from 0% to 100%",
            )

    def test_over_cap_scaling_above_100_percent(self):
        at_100 = WGT.evaluate_ability("eruption", {"eruption": 100.0, "mastery_of_lava": 100.0})
        at_110 = WGT.evaluate_ability("eruption", {"eruption": 110.0, "mastery_of_lava": 110.0})
        self.assertGreater(at_110["effective_power"], at_100["effective_power"])
        self.assertGreater(at_110["resist_penetration"], at_100["resist_penetration"])

    def test_cross_skill_synergies(self):
        self.assertGreaterEqual(len(WGT.CROSS_SKILL_SYNERGIES), 10)
        # Mist Form + Body of Air + Body of Water
        solo = WGT.evaluate_ability("mist_form", {"mist_form": 60.0})
        synergized = WGT.evaluate_ability(
            "mist_form",
            {"mist_form": 60.0, "body_of_air": 60.0, "body_of_water": 60.0},
        )
        self.assertIn("body_of_air_water_mist_form", synergized["active_synergies"])
        self.assertGreater(synergized["effective_power"], solo["effective_power"])
        self.assertGreater(synergized["effective_duration_rounds"], solo["effective_duration_rounds"])

        # Necromancer Touch of Decay + Corpse Explosion
        base_ce = WGT.evaluate_ability("corpse_explosion", {"corpse_explosion": 70.0})
        syn_ce = WGT.evaluate_ability("corpse_explosion", {"corpse_explosion": 70.0, "touch_of_decay": 70.0})
        self.assertIn("touch_of_decay_corpse_explosion", syn_ce["active_synergies"])
        self.assertGreater(syn_ce["effective_power"], base_ce["effective_power"])

    def test_lava_mage_reboot_bound_gear_expires_on_reboot(self):
        self.assertTrue(WGT.WILDCHILD_SKILLS["mold_lava"]["reboot_bound"])
        sword = WGT.create_reboot_gear("lava_greatsword", mastery_pct=100.0)
        plate = WGT.create_reboot_gear("lava_breastplate", mastery_pct=80.0)
        steel_dagger = {"slug": "steel_dagger", "name": "Steel Dagger", "reboot_bound": False}

        self.assertTrue(sword["reboot_bound"])
        self.assertTrue(sword["usable_in_mist_form"])
        self.assertGreater(sword["damage_bonus"], WGT.REBOOT_BOUND_GEAR["lava_greatsword"]["damage_bonus"])

        surviving, crumbled = WGT.expire_reboot_gear([sword, steel_dagger, plate])
        self.assertEqual([i["slug"] for i in surviving], ["steel_dagger"])
        self.assertEqual({i["slug"] for i in crumbled}, {"lava_greatsword", "lava_breastplate"})

    def test_guild_services_npc_fallback_vs_player_and_live_healer_lock(self):
        for slug, svc in WGT.GUILD_SERVICES.items():
            player_q = WGT.quote_guild_service(slug, provider="player", player_skill_pct=85.0)
            self.assertTrue(player_q["allowed"])
            friend_q = WGT.quote_guild_service(slug, provider="player", player_skill_pct=85.0, friend_discount=True)
            self.assertEqual(friend_q["gold_cost"], 0)

            npc_q = WGT.quote_guild_service(slug, provider="npc")
            if svc["npc_fallback"]:
                self.assertTrue(npc_q["allowed"])
                self.assertGreater(npc_q["gold_cost"], player_q["gold_cost"], f"NPC must cost more than player for {slug}")
            else:
                self.assertFalse(npc_q["allowed"])
                self.assertIsNone(npc_q["gold_cost"])

        # Explicit check for reincarnate and reborn
        self.assertFalse(WGT.quote_guild_service("healer_reincarnate", provider="npc")["allowed"])
        self.assertFalse(WGT.quote_guild_service("healer_reborn", provider="npc")["allowed"])

    def test_audit_guild_tree_coverage(self):
        audit = WGT.audit_guild_tree_coverage()
        self.assertEqual(audit["total_guilds"], len(WGT.WILDCHILD_GUILDS))
        self.assertEqual(audit["skills_count"], len(WGT.WILDCHILD_SKILLS))
        self.assertEqual(audit["spells_count"], len(WGT.WILDCHILD_SPELLS))
        self.assertEqual(audit["mastery_links_count"], len(WGT.MASTERY_LINKS))
        self.assertEqual(audit["snoop_necromancer_guilds_count"], 11)
        self.assertGreaterEqual(audit["alpha_root_guilds"], 15)
        self.assertGreaterEqual(audit["freestanding_guilds"], 10)

    def test_hard_locks_zero_dashes_forbidden_terms_and_evennia(self):
        module_path = GAME_DIR / "world" / "wildchild_guild_tree.py"
        test_path = pathlib.Path(__file__).resolve()
        for path in (module_path, test_path):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"Em dash found in {path.name}")
            self.assertNotIn("\u2013", text, f"En dash found in {path.name}")
            forbidden_city = "ill" + "ium"
            self.assertIsNone(re.search(forbidden_city, text, re.IGNORECASE), f"Forbidden city name found in {path.name}")
            forbidden_dim = "0\\." + "9\\s*m"
            self.assertIsNone(re.search(forbidden_dim, text, re.IGNORECASE), f"Forbidden measurement found in {path.name}")
        mod_text = module_path.read_text(encoding="utf-8")
        self.assertNotIn("import evennia", mod_text)
        self.assertNotIn("from evennia", mod_text)


if __name__ == "__main__":
    unittest.main()
