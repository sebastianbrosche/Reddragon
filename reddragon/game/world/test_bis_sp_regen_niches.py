"""
Tests for BiS INT and WIS gear SP regen, chain-casting sustain calibration,
and caster guild / sub-guild niches (Sebastian 30 Dec 2026 directive).
"""

from evennia import create_object
from evennia.utils.test_resources import EvenniaTest
from world import (
    caster_niches as CN,
    combat,
    gear_sets_bis as GSB,
    guild_menu as GM,
    prestige as P,
    spells as S,
    stat_engine as SE,
)
from typeclasses.items import GameItem
from typeclasses.monsters import Monster


class TestBisSpRegenAndCasterNiches(EvenniaTest):
    def _fresh_mob(self, name, hp=2000, level=20):
        mob = create_object(Monster, key=name, location=self.room1)
        mob.db.level = level
        mob.db.max_hp = hp
        mob.db.hp = hp
        return mob

    def _prep_caster(self, guild, level=50, sub_guild=None, spellcraft=100, bis_set=None):
        c = self.char1
        for obj in list(c.contents):
            obj.delete()
        c.db.char_class = guild
        c.db.main_guilds = [guild]
        c.db.main_guild_levels = {guild: min(20, level)}
        c.db.guild_level = min(20, level)
        c.db.level = level
        c.db.race = "Human"
        c.db.stats = {"STR": 10, "DEX": 10, "CON": 10, "STA": 10, "INT": 10, "WIS": 10, "CHA": 10}
        c.db.sub_guild = sub_guild or ""
        c.db.bis_gear_set = None
        c.db.max_sp = None
        c.db.posture = "standing"
        unlocked = [ab for ab, req in GM.guild_abilities(guild) if req <= min(20, level)]
        GM.mark_learned(c, guild, unlocked)
        for ab in unlocked:
            GM.set_mastery(c, ab, 100)
        GM.set_mastery(c, "spellcraft", spellcraft)
        GM.set_mastery(c, "quick chant", 100)
        if bis_set:
            GSB.equip_bis_set_items(c, bis_set)
        combat.ensure_player_stats(c)
        S.ensure_sp(c)
        c.db.hp = c.db.max_hp
        c.db.sp = c.db.max_sp
        return c

    def test_bis_int_and_wis_split_sets_exact_totals(self):
        int_spec = GSB.bis_set_spec("bis_int")
        wis_spec = GSB.bis_set_spec("bis_wis")
        self.assertEqual(int_spec["slot_count"], 19)
        self.assertEqual(wis_spec["slot_count"], 19)

        int_slots = {r["slot"] for r in int_spec["rows"]}
        wis_slots = {r["slot"] for r in wis_spec["rows"]}
        for required in ("left arm", "right arm", "left hand", "right hand",
                         "left finger", "right finger", "left leg", "right leg",
                         "left foot", "right foot", "weapon", "offhand"):
            self.assertIn(required, int_slots)
            self.assertIn(required, wis_slots)

        self.assertEqual(int_spec["raw_spr"], 433)
        self.assertEqual(int_spec["raw_int"], 405)
        self.assertEqual(int_spec["sp_regen_per_tick"], 260)
        self.assertEqual(int_spec["sp_regen_per_round"], 31)
        self.assertEqual(int_spec["int_bonus"], 10)
        self.assertGreater(int_spec["sp_pool_bonus"], 200)

        self.assertEqual(wis_spec["raw_spr"], 392)
        self.assertEqual(wis_spec["raw_wis"], 387)
        self.assertEqual(wis_spec["sp_regen_per_tick"], 235)
        self.assertEqual(wis_spec["sp_regen_per_round"], 28)
        self.assertEqual(wis_spec["wis_bonus"], 9)
        self.assertGreater(wis_spec["sp_pool_bonus"], 200)

    def test_live_worn_gear_wires_into_stat_engine_and_slot_dedup(self):
        c = self._prep_caster("Stormbinder", level=20, bis_set=None)
        naked_sp_regen = SE.sp_regen_amount(c)
        naked_int = SE.stat(c, "INT")
        naked_max_sp = int(c.db.max_sp)
        self.assertEqual(GSB.equipped_combat_sp_regen_per_round(c), 0)

        items = GSB.equip_bis_set_items(c, "bis_int")
        self.assertEqual(len(items), 19)
        agg = GSB.sum_equipped_regen(c)
        self.assertEqual(agg["slot_count"], 19)
        self.assertEqual(agg["raw_spr"], 433)
        self.assertEqual(agg["sp_regen_tick"], 260)
        self.assertEqual(agg["sp_regen_round"], 31)

        c.db.max_sp = None
        S.ensure_sp(c)
        self.assertGreater(SE.sp_regen_amount(c), naked_sp_regen + 200)
        self.assertGreater(SE.stat(c, "INT"), naked_int)
        self.assertGreater(int(c.db.max_sp), naked_max_sp + 200)
        self.assertEqual(GSB.equipped_combat_sp_regen_per_round(c), 31)

        # Wearing a paired 'legs' item on top of occupied left/right leg must not double-count
        dup = create_object(GameItem, key="extra silk leggings", location=c)
        dup.db.worn_slot = "legs"
        dup.db.stats = {"spr": 50, "int": 50}
        self.assertEqual(GSB.sum_equipped_regen(c)["raw_spr"], 433)

    def test_naked_goes_oom_while_bis_elemental_and_grovekeeper_chain_sustainably(self):
        c = self._prep_caster("Stormbinder", level=50, bis_set=None)
        naked_sim = GSB.simulate_chain_casting(c, "cataclysm", max_rounds=120)
        self.assertFalse(naked_sim["sustainable"])
        self.assertEqual(naked_sim["combat_regen_per_round"], 0)
        self.assertLess(naked_sim["casts_completed"], 40)

        c = self._prep_caster("Stormbinder", level=50, bis_set="bis_int")
        bis_elem = GSB.simulate_chain_casting(c, "cataclysm", max_rounds=200)
        self.assertTrue(bis_elem["sustainable"])
        self.assertGreaterEqual(bis_elem["net_sp_per_cast"], 0)
        self.assertEqual(bis_elem["casts_completed"], 200)

        c = self._prep_caster("Grovekeeper", level=50, bis_set="bis_wis")
        bis_druid = GSB.simulate_chain_casting(c, "worldroot quake", max_rounds=200)
        self.assertTrue(bis_druid["sustainable"])
        self.assertGreaterEqual(bis_druid["net_sp_per_cast"], 0)
        self.assertEqual(bis_druid["casts_completed"], 200)

    def test_evoker_more_drainy_than_elemental_with_higher_burst(self):
        c_ev = self._prep_caster("Arcane Evoker", level=50, bis_set="bis_int")
        ev_cost = P.spell_cost(c_ev, "void disintegration", S.SPELLS["void disintegration"]["cost"])
        ev_dmg = S._scaled(c_ev, 50, "void disintegration")
        ev_sim = GSB.simulate_chain_casting(c_ev, "void disintegration", max_rounds=200)

        c_el = self._prep_caster("Stormbinder", level=50, bis_set="bis_int")
        el_cost = P.spell_cost(c_el, "cataclysm", S.SPELLS["cataclysm"]["cost"])
        el_dmg = S._scaled(c_el, 50, "cataclysm")
        el_sim = GSB.simulate_chain_casting(c_el, "cataclysm", max_rounds=200)

        self.assertGreater(ev_cost, el_cost)
        self.assertLess(ev_sim["net_sp_per_cast"], el_sim["net_sp_per_cast"])
        self.assertGreater(ev_dmg, el_dmg)

        c_ev_naked = self._prep_caster("Arcane Evoker", level=50, bis_set=None)
        ev_naked_sim = GSB.simulate_chain_casting(c_ev_naked, "void disintegration", max_rounds=200)
        self.assertFalse(ev_naked_sim["sustainable"])
        self.assertGreater(ev_sim["casts_completed"], ev_naked_sim["casts_completed"] * 4)

    def test_combat_gear_sp_regen_helper_naked_vs_bis(self):
        c = self._prep_caster("Arcane Evoker", level=20, bis_set=None)
        c.db.sp = 50
        self.assertEqual(S.regen_combat_gear_sp(c), 0)
        self.assertEqual(int(c.db.sp), 50)

        c = self._prep_caster("Arcane Evoker", level=20, bis_set="bis_int")
        c.db.sp = 50
        gained = S.regen_combat_gear_sp(c)
        self.assertEqual(gained, 31)
        self.assertEqual(int(c.db.sp), 81)

    def test_caster_subguild_niches_and_mob_type_bonuses(self):
        lich = self._fresh_mob("ancient crypt lich", hp=5000, level=40)
        golem = self._fresh_mob("ironclad stone golem", hp=4000, level=40)
        demon = self._fresh_mob("abyssal pit lord", hp=5000, level=40)
        wolf = self._fresh_mob("dire timber wolf", hp=1200, level=20)

        self.assertIn("undead", CN.classify_mob_tags(lich))
        self.assertIn("boss", CN.classify_mob_tags(lich))
        self.assertIn("construct", CN.classify_mob_tags(golem))
        self.assertIn("armored", CN.classify_mob_tags(golem))
        self.assertIn("demon", CN.classify_mob_tags(demon))
        self.assertIn("beast", CN.classify_mob_tags(wolf))

        c = self._prep_caster("Dawnweaver", level=20, sub_guild="exorcist")
        mult_undead, tags_u = CN.target_damage_mult(c, lich, "solar flare")
        mult_wolf, tags_w = CN.target_damage_mult(c, wolf, "solar flare")
        self.assertEqual(mult_undead, 1.25)
        self.assertIn("undead", tags_u)
        self.assertEqual(mult_wolf, 1.0)
        self.assertEqual(tags_w, ())

        c = self._prep_caster("Coven of Mind", level=20, sub_guild="telekinetics")
        mult_golem, tags_g = CN.target_damage_mult(c, golem, "mental collapse")
        self.assertEqual(mult_golem, 1.18)
        self.assertTrue("construct" in tags_g or "armored" in tags_g)

        c = self._prep_caster("Stormbinder", level=20, sub_guild="water_mage")
        self.assertEqual(CN.spell_cost_mult(c, "cataclysm"), 0.82)
        mult_demon, tags_d = CN.target_damage_mult(c, demon, "cataclysm")
        self.assertEqual(mult_demon, 1.18)
        self.assertIn("demon", tags_d)
