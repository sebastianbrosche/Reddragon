"""
Tests for HOLM Extreme Class Rules (Mist Mage & Shapeshifting Dragon) and
Brutal 20M XP Raid Boss Lethality (Tiamat 6-man vs 15-man vs 10-Dragon).

Zero em dashes or en dashes.
"""

from __future__ import annotations

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands import equipment as eq_cmd
from world import boss_lairs, combat, extreme_classes, gear_sets_bis, raid_scale, spells


class TestExtremeClassesAndRaidLethality(EvenniaTest):
    """Verify Mist Mage zero-gear lock, Dragon 0.28x XP + boss slayer mult, and Tiamat lethality."""

    def _make_char(self, name: str, level: int = 50, **db_attrs):
        ch = create_object("typeclasses.characters.Character", key=name)
        ch.db.level = level
        ch.db.max_hp = 2000
        ch.db.hp = 2000
        ch.db.max_sp = 800
        ch.db.sp = 400
        for k, v in db_attrs.items():
            setattr(ch.db, k, v)
        return ch

    def _make_item(self, name: str, location, slot: str = "body", category: str = "armor", **db_attrs):
        it = create_object("typeclasses.items.GameItem", key=name, location=location)
        it.db.slot = slot
        it.db.category = category
        for k, v in db_attrs.items():
            setattr(it.db, k, v)
        return it

    def test_mist_mage_blocked_from_wearing_or_wielding_any_equipment(self):
        mist = self._make_char("TestMistMage", level=50, main_guilds=["Mist Mage"])
        normal = self._make_char("TestHumanFighter", level=50, main_guilds=["Ironbound"])
        robe = self._make_item("Silk Robe", mist, slot="body", category="armor", armor_bonus=6, stats={"spr": 25})
        ring = self._make_item("Ring of Power", mist, slot="ring", category="armor", armor_bonus=2, stats={"spr": 15})
        staff = self._make_item("Arcane Staff", mist, slot="weapon", category="weapon", damage_bonus=12, stats={"spr": 30})
        normal_robe = self._make_item("Iron Breastplate", normal, slot="body", category="armor", armor_bonus=5)
        try:
            self.assertTrue(extreme_classes.is_mist_mage(mist))
            self.assertFalse(extreme_classes.is_mist_mage(normal))

            ok, reason = extreme_classes.can_equip_item(mist, robe)
            self.assertFalse(ok)
            self.assertIn("drifting mist", reason.lower())

            # Wear and wield attempts are refused cleanly
            self.assertFalse(eq_cmd.do_wear(mist, robe))
            self.assertFalse(eq_cmd.do_wear(mist, ring))
            self.assertFalse(eq_cmd.do_wield(mist, staff))
            self.assertIsNone(robe.db.worn_slot)
            self.assertIsNone(ring.db.worn_slot)
            self.assertFalse(bool(staff.db.wielded))

            # Normal character can still wear gear
            self.assertTrue(eq_cmd.do_wear(normal, normal_robe))
            self.assertEqual(normal_robe.db.worn_slot, "body")

            # Entering mist form auto-strips previously worn/wielded gear back to inventory
            stripped = extreme_classes.enter_mist_form(normal, notify=False)
            self.assertIn(normal_robe, stripped)
            self.assertIsNone(normal_robe.db.worn_slot)
            self.assertEqual(normal_robe.location, normal)

            # Even if flags are forced on a Mist Mage, combat & BiS gear bonuses stay blocked
            robe.db.worn_slot = "body"
            staff.db.wielded = True
            self.assertEqual(combat.weapon_bonus(mist), 0)
            self.assertEqual(combat.armor_reduction(mist), 0)
            bis_totals = gear_sets_bis.sum_equipped_regen(mist)
            self.assertEqual(bis_totals["slot_count"], 0)
            self.assertEqual(bis_totals["sp_regen_round"], 0)

            # Innate mist-form compensation is active
            self.assertGreater(extreme_classes.mist_evasion_bonus(mist), 0.20)
            self.assertGreater(extreme_classes.mist_spell_focus_mult(mist), 1.15)
            self.assertGreater(extreme_classes.mist_innate_sp_regen_per_round(mist), 30)
            gained = spells.regen_combat_gear_sp(mist)
            self.assertEqual(gained, extreme_classes.mist_innate_sp_regen_per_round(mist))
        finally:
            for obj in (robe, ring, staff, normal_robe, mist, normal):
                if obj and obj.pk:
                    obj.delete()

    def test_shapeshifting_dragon_horrible_xp_rate_and_huge_boss_multiplier(self):
        dragon = self._make_char("TestDragon", level=50, main_guilds=["Shapeshifting Dragon"])
        fighter = self._make_char("TestFighter", level=50, main_guilds=["Ironbound"])
        try:
            self.assertTrue(extreme_classes.is_shapeshifting_dragon(dragon))
            self.assertFalse(extreme_classes.is_shapeshifting_dragon(fighter))

            # Horrible XP rate: 0.28x
            self.assertAlmostEqual(extreme_classes.dragon_xp_multiplier(dragon), 0.28, places=4)
            self.assertAlmostEqual(extreme_classes.dragon_xp_multiplier(fighter), 1.0, places=4)

            # Normal mob (< 500k XP) gets NO boss multiplier
            normal_mob = {"xp_reward": 25_000}
            self.assertFalse(extreme_classes.is_huge_boss(normal_mob))
            self.assertAlmostEqual(extreme_classes.dragon_boss_damage_mult(dragon, normal_mob), 1.0, places=4)

            # Huge boss (>= 500k XP) gets 2.40x, scaling up to 3.00x on 20M Tiamat
            mid_boss = {"xp_reward": 500_000}
            tiamat_boss = {"xp_reward": 20_000_000}
            self.assertTrue(extreme_classes.is_huge_boss(mid_boss))
            self.assertAlmostEqual(extreme_classes.dragon_boss_damage_mult(dragon, mid_boss), 2.40, places=2)
            self.assertAlmostEqual(extreme_classes.dragon_boss_damage_mult(dragon, tiamat_boss), 3.00, places=2)
            self.assertAlmostEqual(extreme_classes.dragon_boss_damage_mult(fighter, tiamat_boss), 1.0, places=4)

            # Dragon HP pool and innate dragonscale armor
            self.assertGreaterEqual(extreme_classes.dragon_hp_multiplier(dragon), 2.0)
            self.assertGreaterEqual(extreme_classes.dragon_scale_armor_reduction(dragon), 0.35)
        finally:
            for obj in (dragon, fighter):
                if obj and obj.pk:
                    obj.delete()

    def test_tiamat_boss_lair_spec_scaled_to_brutal_20m_tier(self):
        spec = boss_lairs.MONSTER_SPECS["tiamat_wyrm_queen"]
        self.assertEqual(spec["xp_reward"], 20_000_000)
        self.assertGreaterEqual(spec["max_hp"], 1_400_000)
        self.assertGreaterEqual(spec["dmg_min"], 500)
        lair = boss_lairs.LAIRS["lair_tiamat_sanctum"]
        self.assertIn("15", lair["party_size"])

    def test_tiamat_6man_wipes_while_15man_and_10_dragons_clear_with_casualties(self):
        matrix = raid_scale.run_tiamat_lethality_matrix(seed=42)

        six = matrix["six_man"]
        fifteen = matrix["fifteen_man"]
        dragons = matrix["ten_dragons"]

        # Rule 1: 6 maxed players MUST wipe decisively with Tiamat >55% HP remaining
        self.assertEqual(six["outcome"], "WIPE")
        self.assertEqual(six["deaths"], 6)
        self.assertEqual(six["survivors"], 0)
        self.assertGreater(six["boss_hp_remaining_pct"], 55.0)

        # Rule 2: 15 maxed players clear Tiamat, suffering multiple deaths (3 to 7)
        self.assertEqual(fifteen["outcome"], "WIN")
        self.assertEqual(fifteen["boss_hp_remaining"], 0)
        self.assertGreaterEqual(fifteen["deaths"], 3)
        self.assertLessEqual(fifteen["deaths"], 7)
        self.assertGreater(fifteen["survivors"], 0)

        # Rule 3: 10 Shapeshifting Dragons clear Tiamat, suffering multiple deaths (2 to 5)
        self.assertEqual(dragons["outcome"], "WIN")
        self.assertEqual(dragons["boss_hp_remaining"], 0)
        self.assertGreaterEqual(dragons["deaths"], 2)
        self.assertLessEqual(dragons["deaths"], 5)
        self.assertGreater(dragons["survivors"], 0)

        # Report formatting contains zero em or en dashes
        report = raid_scale.format_tiamat_report(matrix)
        self.assertNotIn("\u2014", report)
        self.assertNotIn("\u2013", report)
        self.assertIn("6 Maxed Players", report)
        self.assertIn("15 Maxed Players", report)
        self.assertIn("10 Shapeshifting Dragons", report)
