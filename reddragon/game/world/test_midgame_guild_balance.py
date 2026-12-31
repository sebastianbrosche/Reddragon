"""Regression tests for mid-game caster SP limits and hybrid spell balance."""
from world import caster_niches as CN, gear_sets_bis as GSB, prestige as P, spells as S, stat_engine as SE
from world import test_bis_sp_regen_niches as bis_tests
from evennia.utils.test_resources import EvenniaTest


class TestMidgameGuildBalance(EvenniaTest):
    _prep_caster = bis_tests.TestBisSpRegenAndCasterNiches._prep_caster

    def test_l20_caster_sp_limit_and_top_gear_restore(self):
        for guild, spell in (("Stormbinder", "cataclysm"), ("Grovekeeper", "worldroot quake")):
            c = self._prep_caster(guild, level=20)
            cost, regen = CN.midgame_caster_sp(c)
            self.assertGreater(cost, 1.0)
            self.assertLess(regen, 0.25)
            naked = SE.sp_regen_amount(c)
            for gear in ("bis_int", "bis_wis"):
                c = self._prep_caster(guild, level=50, bis_set=gear)
                self.assertEqual(CN.midgame_caster_sp(c), (1.0, 1.0))
                sim = GSB.simulate_chain_casting(c, spell, max_rounds=200)
                self.assertTrue(sim["sustainable"], (guild, gear, sim))
                self.assertGreaterEqual(sim["net_sp_per_cast"], 0)
                self.assertGreater(SE.sp_regen_amount(c), naked)

    def test_early_levels_and_other_guilds_unchanged(self):
        c = self._prep_caster("Arcane Evoker", level=10)
        self.assertEqual(CN.midgame_caster_sp(c), (1.0, 1.0))
        for guild in ("Ironbound", "Sylvan Warden", "Shapeshifter", "Paladin", "Gilded Troupe"):
            c = self._prep_caster(guild, level=20)
            self.assertEqual(CN.midgame_caster_sp(c), (1.0, 1.0), guild)
        c = self._prep_caster("Sylvan Warden", level=20)
        self.assertEqual(S.hybrid_midgame_mult(c), 1.0)

    def test_caster_cost_changes_without_spell_damage_change(self):
        from unittest import mock

        c = self._prep_caster("Arcane Evoker", level=20)
        base = S.SPELLS["void disintegration"]["cost"]
        tuned_cost = P.spell_cost(c, "void disintegration", base)
        tuned_damage = [S._scaled(c, 40, "void disintegration")]
        with mock.patch.object(CN, "midgame_caster_sp", return_value=(1.0, 1.0)):
            old_cost = P.spell_cost(c, "void disintegration", base)
            old_damage = [S._scaled(c, 40, "void disintegration")]
        self.assertGreater(tuned_cost, old_cost)
        self.assertEqual(tuned_damage, old_damage)

    def test_hybrid_midgame_spell_lift(self):
        for guild, level in (("Shapeshifter", 15), ("Paladin", 20), ("Gilded Troupe", 20)):
            c = self._prep_caster(guild, level=level)
            self.assertGreater(S.hybrid_midgame_mult(c), 1.0)
        for guild in ("Shapeshifter", "Paladin", "Gilded Troupe"):
            c = self._prep_caster(guild, level=10)
            self.assertEqual(S.hybrid_midgame_mult(c), 1.0)
