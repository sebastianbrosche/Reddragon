"""Unit tests for HOLM Alchemy, Poisoncraft, and Bartender crafting engine."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world import alchemy_crafting as AC  # noqa: E402

MODULE_PATH = os.path.join(GAME, "world", "alchemy_crafting.py")
TEST_PATH = os.path.abspath(__file__)


class DisciplineAndCatalogTests(unittest.TestCase):
    def test_three_crafting_guilds_defined(self):
        self.assertEqual(set(AC.CRAFTING_GUILDS.keys()), {"bartender", "alchemy", "poisoncraft"})
        for gkey, guild in AC.CRAFTING_GUILDS.items():
            self.assertEqual(guild["key"], gkey)
            self.assertIn("Valenholm", guild["hall_location"])
            self.assertGreaterEqual(len(guild["recipes"]), 6)
            for rkey in guild["recipes"]:
                self.assertIn(rkey, AC.CRAFT_RECIPES)
                self.assertEqual(AC.CRAFT_RECIPES[rkey]["guild"], gkey)

    def test_all_recipe_reagents_exist_in_catalog(self):
        for rkey, recipe in AC.CRAFT_RECIPES.items():
            self.assertGreater(len(recipe["reagents"]), 0, rkey)
            for reg_key, qty in recipe["reagents"].items():
                self.assertIn(reg_key, AC.REAGENTS, f"{rkey} references missing reagent {reg_key}")
                self.assertGreater(qty, 0)

    def test_list_guild_recipes_and_cards(self):
        bartender_recipes = AC.list_guild_recipes("bartender")
        self.assertGreaterEqual(len(bartender_recipes), 6)
        card = AC.format_recipe_card("undead_bomb")
        self.assertIn("Holy Splash Undead Bomb", card)
        self.assertIn("Sanctified Salt", card)
        with self.assertRaises(KeyError):
            AC.list_guild_recipes("blacksmith")


class CraftConcoctionTests(unittest.TestCase):
    def test_reagent_consumption_and_missing_reagents(self):
        inv = {"silverleaf_herb": 1, "crystal_water": 1, "glass_vial": 1}
        fail = AC.craft_concoction("healing_potion", inv, skill_pct=60)
        self.assertFalse(fail["ok"])
        self.assertEqual(fail["reason"], "missing_reagents")
        self.assertEqual(fail["missing"], {"silverleaf_herb": 1})
        # Inventory must remain untouched on missing reagents.
        self.assertEqual(inv["silverleaf_herb"], 1)

        inv["silverleaf_herb"] = 3
        ok = AC.craft_concoction("healing_potion", inv, skill_pct=50, mastery_pct=0, rng_roll=0.5)
        self.assertTrue(ok["ok"])
        self.assertEqual(ok["quality"], "standard")
        self.assertEqual(ok["consumed"], {"silverleaf_herb": 2, "crystal_water": 1, "glass_vial": 1})
        self.assertEqual(inv.get("silverleaf_herb"), 1)
        self.assertNotIn("crystal_water", inv)

    def test_mastery_scaling_standard_vs_masterwork(self):
        inv_std = {"valenholm_malt": 2, "oak_aged_rum": 1, "golden_hops": 1}
        inv_mw = dict(inv_std)

        std = AC.craft_concoction("ironbelly_stout", inv_std, skill_pct=45, mastery_pct=0, rng_roll=0.5)
        mw = AC.craft_concoction("ironbelly_stout", inv_mw, skill_pct=95, mastery_pct=90, rng_roll=0.5)

        self.assertTrue(std["ok"])
        self.assertTrue(mw["ok"])
        self.assertEqual(std["quality"], "standard")
        self.assertEqual(mw["quality"], "masterwork")
        self.assertGreater(mw["item"]["potency"], std["item"]["potency"])
        self.assertGreater(mw["item"]["duration_sec"], std["item"]["duration_sec"])
        self.assertIn("Masterwork", mw["item"]["name"])

    def test_craft_across_all_three_disciplines(self):
        # Bartender
        inv_b = {"ginger_root": 1, "mint_sprig": 1, "crystal_water": 1, "charcoal_dust": 1}
        res_b = AC.craft_concoction("morning_clear_tonic", inv_b, skill_pct=60, mastery_pct=15)
        self.assertTrue(res_b["ok"])
        self.assertEqual(res_b["guild"], "bartender")
        self.assertIn("hangover", res_b["item"]["effects"]["clears"])

        # Alchemy legendary catalyst
        inv_a = {"hellfire_cinder": 1, "moon_dew": 2, "void_shard": 1, "reinforced_flask": 1}
        res_a = AC.craft_concoction("hell_kissed_catalyst", inv_a, skill_pct=95, mastery_pct=60)
        self.assertTrue(res_a["ok"])
        self.assertEqual(res_a["guild"], "alchemy")
        self.assertTrue(res_a["item"]["effects"]["legendary"])

        # Poisoncraft refined wyvern venom
        inv_p = {"wyvern_stinger": 1, "widow_silk_sac": 1, "corrosive_bile": 1, "glass_vial": 1}
        res_p = AC.craft_concoction("refined_wyvern_venom", inv_p, skill_pct=85, mastery_pct=40)
        self.assertTrue(res_p["ok"])
        self.assertEqual(res_p["guild"], "poisoncraft")
        self.assertEqual(res_p["item"]["effects"]["debuff"], "wyvern_rot")

    def test_botch_and_backfire(self):
        inv = {"corrosive_bile": 2, "sulfur_powder": 1, "reinforced_flask": 1}
        res = AC.craft_concoction("volatile_acid_flask", inv, skill_pct=10, mastery_pct=0, rng_roll=0.05)
        self.assertFalse(res["ok"])
        self.assertEqual(res["reason"], "botch")
        self.assertIsNotNone(res["backfire"])
        self.assertGreater(res["backfire"]["self_damage"], 0)
        # Reagents were still consumed on the failed attempt.
        self.assertEqual(inv, {})

    def test_unknown_recipe_raises(self):
        with self.assertRaises(KeyError):
            AC.craft_concoction("nonexistent_brew", {}, skill_pct=50)


class GraftingEngineTests(unittest.TestCase):
    def test_healing_potion_plus_sanctified_salt_to_undead_bomb(self):
        res = AC.graft_concoction("healing_potion", "sanctified_salt", skill_pct=65, mastery_pct=20)
        self.assertTrue(res["ok"])
        self.assertEqual(res["output_key"], "undead_bomb")
        self.assertEqual(res["item"]["item_key"], "undead_bomb")
        self.assertTrue(res["item"]["throwable"])
        self.assertTrue(res["item"]["aoe"])
        self.assertEqual(res["item"]["damage_type"], "holy")

    def test_healing_potion_plus_silver_filings_to_undead_bomb(self):
        res = AC.graft_concoction("healing_potion", "silver_filings", skill_pct=70, mastery_pct=25)
        self.assertTrue(res["ok"])
        self.assertEqual(res["output_key"], "undead_bomb")

    def test_all_signature_grafts(self):
        cases = [
            ("healing_potion", "frost_moss", "chilled_restorative_tonic"),
            ("mana_draft", "void_shard", "volatile_void_draught"),
            ("viper_venom", "shadow_ash", "soul_rot_blade_oil"),
            ("spiced_valenholm_ale", "ember_pepper", "dragonbreath_shot"),
        ]
        for base, cat, expected in cases:
            res = AC.graft_concoction(base, cat, skill_pct=75, mastery_pct=30)
            self.assertTrue(res["ok"], f"{base}+{cat} failed")
            self.assertEqual(res["output_key"], expected)
            self.assertEqual(res["item"]["grafted_from"], (base, cat))

    def test_void_draught_instability_reduced_by_mastery(self):
        low_m = AC.graft_concoction("mana_draft", "void_shard", skill_pct=70, mastery_pct=0)
        high_m = AC.graft_concoction("mana_draft", "void_shard", skill_pct=70, mastery_pct=80)
        self.assertTrue(low_m["ok"] and high_m["ok"])
        self.assertGreater(low_m["item"]["instability_pct"], high_m["item"]["instability_pct"])

    def test_graft_inventory_consumption_and_incompatible(self):
        inv = {"healing_potion": 1, "sanctified_salt": 1}
        res = AC.graft_concoction("healing_potion", "sanctified_salt", skill_pct=60, inventory=inv)
        self.assertTrue(res["ok"])
        self.assertEqual(inv, {})

        bad = AC.graft_concoction("spiced_valenholm_ale", "wyvern_stinger", skill_pct=80)
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["reason"], "incompatible_graft")


class ThrowConsumableTests(unittest.TestCase):
    def test_healing_potion_thrown_at_undead_deals_holy_damage(self):
        skeleton = {"name": "Skeletal Spearman", "is_undead": True, "tags": ["skeleton"]}
        res_minor = AC.throw_consumable("minor_healing_potion", skeleton, skill_pct=50)
        res_greater = AC.throw_consumable("greater_healing_potion", skeleton, skill_pct=50)

        self.assertTrue(res_minor["ok"])
        self.assertEqual(res_minor["damage_type"], "holy")
        self.assertGreater(res_minor["total_damage"], 0)
        self.assertEqual(res_minor["total_healed"], 0)
        self.assertIn("white light", res_minor["message"])
        # Higher tier healing potion deals more holy damage to undead.
        self.assertGreater(res_greater["total_damage"], res_minor["total_damage"])

    def test_healing_potion_thrown_at_living_ally_heals(self):
        ally = {"name": "Bram the Guard", "is_undead": False}
        res = AC.throw_consumable("healing_potion", ally, skill_pct=60)
        self.assertTrue(res["ok"])
        self.assertEqual(res["total_damage"], 0)
        self.assertGreater(res["total_healed"], 100)
        self.assertEqual(len(res["heals"]), 1)

        res_chilled = AC.throw_consumable("chilled_restorative_tonic", ally, skill_pct=60)
        self.assertTrue(res_chilled["ok"])
        self.assertGreater(res_chilled["total_healed"], 100)
        self.assertEqual(res_chilled["buffs_applied"][0]["buff"], "fire_resist")

    def test_undead_bomb_aoe_hits_undead_and_mists_living_allies(self):
        ghoul = {"name": "Crypt Ghoul", "is_undead": True}
        wraith = {"name": "Cursed Wraith", "is_undead": True, "is_cursed": True}
        tank = {"name": "Hilda the Dwarf", "is_undead": False, "is_ally": True}
        mage = {"name": "Vex the Mindflayer", "is_undead": False, "is_ally": True}

        res = AC.throw_consumable(
            "undead_bomb",
            target_profile=ghoul,
            room_targets=[ghoul, wraith, tank, mage],
            skill_pct=70,
        )
        self.assertTrue(res["ok"])
        self.assertEqual(res["mode"], "aoe")
        self.assertEqual(res["damage_type"], "holy")
        self.assertEqual(res["undead_hit_count"], 2)
        self.assertEqual(res["living_misted_count"], 2)

        hit_map = {h["target"]: h for h in res["hits"]}
        self.assertIn("Crypt Ghoul", hit_map)
        self.assertIn("Cursed Wraith", hit_map)
        self.assertNotIn("Hilda the Dwarf", hit_map)
        self.assertNotIn("Vex the Mindflayer", hit_map)
        # Cursed undead takes bonus holy damage compared to normal undead.
        self.assertGreater(hit_map["Cursed Wraith"]["damage"], hit_map["Crypt Ghoul"]["damage"])
        self.assertTrue(hit_map["Cursed Wraith"]["fragile_or_cursed_bonus"])

        heal_map = {h["target"]: h["healed"] for h in res["heals"]}
        self.assertGreater(heal_map["Hilda the Dwarf"], 0)
        self.assertGreater(heal_map["Vex the Mindflayer"], 0)

    def test_throw_acid_poison_smoke_and_fire_flasks(self):
        orc = {"name": "Orc Bruiser", "is_undead": False}
        shaman = {"name": "Orc Shaman", "is_undead": False}

        acid = AC.throw_consumable("volatile_acid_flask", orc, skill_pct=60)
        self.assertTrue(acid["ok"])
        self.assertEqual(acid["damage_type"], "acid")
        self.assertEqual(acid["debuffs_applied"][0]["debuff"], "armor_shred")

        smoke = AC.throw_consumable("choking_miasma_vial", orc, room_targets=[orc, shaman], skill_pct=60)
        self.assertTrue(smoke["ok"])
        self.assertEqual(smoke["mode"], "aoe")
        self.assertEqual(len(smoke["debuffs_applied"]), 2)
        self.assertEqual(smoke["debuffs_applied"][0]["debuff"], "blind_and_choke")

        rot = AC.throw_consumable("soul_rot_blade_oil", orc, skill_pct=65)
        self.assertTrue(rot["ok"])
        self.assertEqual(rot["debuffs_applied"][0]["debuff"], "soul_rot")
        self.assertEqual(rot["debuffs_applied"][0]["heal_reduction_pct"], 60)

        fire = AC.throw_consumable("dragonbreath_shot", orc, room_targets=[orc, shaman], skill_pct=55)
        self.assertTrue(fire["ok"])
        self.assertEqual(fire["damage_type"], "fire")
        self.assertEqual(len(fire["hits"]), 2)

    def test_non_throwable_item_returns_clean_error(self):
        orc = {"name": "Orc Bruiser", "is_undead": False}
        res = AC.throw_consumable("mana_draft", orc, skill_pct=50)
        self.assertFalse(res["ok"])
        self.assertEqual(res["reason"], "not_throwable")


class HardLockComplianceTests(unittest.TestCase):
    def test_zero_forbidden_strings_in_module_and_tests(self):
        forbidden = [
            "\u2014",
            "\u2013",
            "Ill" + "ium",
            "0.9" + " m",
            "islandsof" + "myth.org",
        ]
        for path in (MODULE_PATH, TEST_PATH):
            with open(path, "r", encoding="utf-8") as fh:
                text = fh.read()
            for bad in forbidden:
                self.assertNotIn(bad, text, f"Forbidden token {bad!r} found in {path}")


if __name__ == "__main__":
    unittest.main()
