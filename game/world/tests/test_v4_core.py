"""Comprehensive unit tests for HOLM v4.0 Core Mechanics (world/v4_core.py)."""

import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world import v4_core as V4  # noqa: E402

V4_CORE_PATH = os.path.join(GAME, "world", "v4_core.py")
V4_TEST_PATH = os.path.abspath(__file__)


class HardLockHygieneTests(unittest.TestCase):
    """Verify zero em/en dashes, zero legacy capital names, and zero banned measurements."""

    def _read(self, path):
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()

    def test_no_em_or_en_dashes(self):
        for path in (V4_CORE_PATH, V4_TEST_PATH):
            text = self._read(path)
            self.assertNotIn("\u2014", text, f"Found em dash in {path}")
            self.assertNotIn("\u2013", text, f"Found en dash in {path}")

    def test_no_legacy_capital_or_banned_measurement(self):
        # Build forbidden tokens dynamically so this test file stays clean too
        old_cap = "Ill" + "ium"
        cliche = "0." + "9 m"
        cliche_tight = "0." + "9m"
        for path in (V4_CORE_PATH, V4_TEST_PATH):
            text = self._read(path)
            self.assertNotIn(old_cap.lower(), text.lower(), f"Found forbidden capital in {path}")
            self.assertNotIn(cliche, text.lower(), f"Found forbidden measurement in {path}")
            self.assertNotIn(cliche_tight, text.lower(), f"Found forbidden measurement in {path}")


class LongLevelingCurveTests(unittest.TestCase):
    """Long pacing: 5 minutes to Level 2, 60 to 80 h to Level 50, 260 to 350 h to Level 100."""

    def test_level_1_to_2_takes_about_five_minutes(self):
        self.assertEqual(V4.xp_for_level(1), 0)
        hours = V4.estimate_hours_to_level(2)
        self.assertAlmostEqual(hours, 5.0 / 60.0, delta=0.01)
        self.assertGreater(hours, 0.06)
        self.assertLess(hours, 0.11)

    def test_level_50_takes_sixty_to_eighty_hours(self):
        hours = V4.estimate_hours_to_level(50)
        self.assertGreaterEqual(hours, 60.0)
        self.assertLessEqual(hours, 80.0)

    def test_level_100_takes_260_to_350_hours(self):
        hours = V4.estimate_hours_to_level(100)
        self.assertGreaterEqual(hours, 260.0)
        self.assertLessEqual(hours, 350.0)
        after_50 = hours - V4.estimate_hours_to_level(50)
        self.assertGreaterEqual(after_50, 200.0)
        self.assertLessEqual(after_50, 275.0)

    def test_newbie_band_takes_a_few_hours(self):
        hours = V4.estimate_hours_to_level(15)
        self.assertGreater(hours, 1.0)
        self.assertLess(hours, 5.0)

    def test_strictly_monotonic_step_time_and_xp_to_level_1000(self):
        prev_xp = 0
        prev_hours = 0.0
        for lv in range(2, 1001):
            step_xp = V4.xp_for_level(lv)
            step_hours = step_xp / V4.default_xp_per_hour_for_level(lv - 1)
            self.assertGreater(step_xp, prev_xp, f"XP step not increasing at level {lv}")
            self.assertGreater(step_hours, prev_hours, f"Step time not increasing at level {lv}")
            prev_xp = step_xp
            prev_hours = step_hours

    def test_no_cliff_between_steps(self):
        # No single level may cost more than 1.35x the step time of the level before.
        prev = V4.hours_for_level_step(2)
        for lv in range(3, 1001):
            cur = V4.hours_for_level_step(lv)
            self.assertLess(cur / prev, 1.35, f"Cliff at level {lv}")
            prev = cur

    def test_level_lookup_round_trip_including_high_tiers(self):
        self.assertEqual(V4.total_xp_to_level(1), 0)
        for lv in (2, 15, 50, 100, 250, 500, 1000):
            self.assertEqual(V4.level_for_total_xp(V4.total_xp_to_level(lv)), lv)

    def test_custom_rate_function_is_respected(self):
        base = V4.estimate_hours_to_level(50)
        double = V4.estimate_hours_to_level(50, lambda lv: 2.0 * V4.default_xp_per_hour_for_level(lv))
        self.assertAlmostEqual(double, base / 2.0, places=3)

    def test_simulate_progression_table(self):
        table = V4.simulate_progression(100)
        self.assertEqual(len(table), 100)
        self.assertEqual(table[0]["level"], 1)
        self.assertEqual(table[49]["level"], 50)
        self.assertEqual(table[99]["level"], 100)
        self.assertGreater(table[99]["total_xp"], table[49]["total_xp"])
        self.assertAlmostEqual(table[99]["cumulative_hours"], V4.estimate_hours_to_level(100), delta=0.1)


class TruePrestigeV4Tests(unittest.TestCase):
    """True Prestige v4: no rank cap, Lv 50 + 5*n floor, 0% XP refill, EffectResolver."""

    def test_escalating_level_floor_and_no_cap(self):
        soul = V4.SoulPrestigeState()
        self.assertEqual(soul.required_level_for_next_sacrifice(), 50)
        char = V4.IncarnationState(name="Torin", guild="ironbound", level=49, xp=99999, skills={"cleave": 100})
        ok, _ = V4.can_god_sacrifice(char.level, char.skills, soul, "cleave")
        self.assertFalse(ok)

        # Perform 12 sacrifices across guilds to prove no Prestige rank or 10-skill cap
        for idx in range(12):
            req_lv = 50 + 5 * idx
            skill = f"master_skill_{idx}"
            char.level = req_lv
            char.skills[skill] = 100
            res = V4.perform_god_sacrifice(char, soul, skill, god_name="Vaelor", new_guild=f"guild_{idx}")
            self.assertTrue(res["ok"])
            self.assertEqual(char.level, 1)
            self.assertEqual(char.xp, 0)
            # Every kept skill starts at 0% (XP refill rule)
            for k in soul.kept_skills:
                self.assertEqual(char.skills[k], 0)
            self.assertEqual(soul.required_level_for_next_sacrifice(), 50 + 5 * (idx + 1))

        self.assertEqual(len(soul.kept_skills), 12)

    def test_requires_100_percent_mastery_and_no_duplicate(self):
        soul = V4.SoulPrestigeState()
        char = V4.IncarnationState(name="Mira", level=50, skills={"fireball": 99})
        res = V4.perform_god_sacrifice(char, soul, "fireball", god_name="Solara")
        self.assertFalse(res["ok"])
        char.skills["fireball"] = 100
        res2 = V4.perform_god_sacrifice(char, soul, "fireball", god_name="Solara")
        self.assertTrue(res2["ok"])
        # Attempting to sacrifice the same skill again fails
        char.level = 55
        char.skills["fireball"] = 100
        res3 = V4.perform_god_sacrifice(char, soul, "fireball", god_name="Solara")
        self.assertFalse(res3["ok"])

    def test_xp_refill_training_in_new_incarnation(self):
        soul = V4.SoulPrestigeState(kept_skills=["backstab"])
        char = V4.IncarnationState(name="Mira", guild="dawnweaver", level=5, xp=2000, skills={"backstab": 0})
        res = V4.train_kept_skill(char, soul, "backstab", step=10)
        self.assertTrue(res["ok"])
        self.assertEqual(char.skills["backstab"], 10)
        self.assertLess(char.xp, 2000)

        # Cannot train a skill not on soul
        bad = V4.train_kept_skill(char, soul, "meteor", step=10)
        self.assertFalse(bad["ok"])

    def test_effect_resolver_non_stacking_and_cc_immunity(self):
        er = V4.EffectResolver()
        # Two wards in the same category: strongest wins, never stacks additively
        r1 = er.apply_effect(V4.ActiveEffect("Minor Ward", "ward", 20.0, 5))
        self.assertTrue(r1["applied"])
        self.assertEqual(er.effective_bonus("ward"), 20.0)

        r2 = er.apply_effect(V4.ActiveEffect("Weaker Ward", "ward", 12.0, 5))
        self.assertFalse(r2["applied"])
        self.assertEqual(er.effective_bonus("ward"), 20.0)

        r3 = er.apply_effect(V4.ActiveEffect("Aegis Ward", "ward", 35.0, 4))
        self.assertTrue(r3["applied"])
        self.assertEqual(er.effective_bonus("ward"), 35.0)  # NOT 55.0

        # Stat-scaled effect uses CURRENT character stats
        scaled = V4.ActiveEffect("Arcane Shell", "damage_shield", 5.0, 3, scale_stat="int", scale_factor=0.5)
        er.apply_effect(scaled, current_stats={"int": 10})
        self.assertEqual(er.effective_bonus("damage_shield"), 10.0)

        # Crowd control grants 3-round immunity after breaking free
        cc = er.apply_effect(V4.ActiveEffect("Frost Bind", "crowd_control", 1.0, 2))
        self.assertTrue(cc["applied"])
        self.assertTrue(er.break_crowd_control())
        self.assertEqual(er.cc_immunity_rounds, 3)
        blocked = er.apply_effect(V4.ActiveEffect("Stun", "crowd_control", 1.0, 2))
        self.assertFalse(blocked["applied"])
        self.assertEqual(blocked["reason"], "cc_immune")
        for _ in range(3):
            er.tick_round()
        self.assertEqual(er.cc_immunity_rounds, 0)
        after = er.apply_effect(V4.ActiveEffect("Stun", "crowd_control", 1.0, 1))
        self.assertTrue(after["applied"])


class DefensiveStanceAndCombatTests(unittest.TestCase):
    """Trainable defense, standing stance, IoM parry, 1-round override, telegraphs."""

    def test_standing_stance_and_one_round_override_with_aliases(self):
        st = V4.CombatDefenseState()
        V4.set_standing_stance(st, "dodge")
        self.assertEqual(st.stance, "dodge")

        # Alias brace -> block for next round ONLY, then reverts to dodge
        self.assertEqual(V4.queue_override(st, "brace"), "block")
        act1, ov1 = V4.consume_round_action(st)
        self.assertEqual((act1, ov1), ("block", True))
        act2, ov2 = V4.consume_round_action(st)
        self.assertEqual((act2, ov2), ("dodge", False))

        # Check all aliases
        for alias, expected in (("shove", "block"), ("duck", "dodge"), ("cover", "dodge")):
            self.assertEqual(V4.queue_override(st, alias), expected)
            a, o = V4.consume_round_action(st)
            self.assertEqual((a, o), (expected, True))

    def test_iom_parry_percent_tradeoff(self):
        st = V4.CombatDefenseState(skills={"dodge": 50, "block": 50, "parry": 100})
        V4.set_parry_percent(st, 60)
        self.assertEqual(st.parry_percent, 60)
        self.assertLess(V4.parry_offense_multiplier(60), V4.parry_offense_multiplier(0))
        self.assertGreater(V4.parry_damage_reduction(st), 0.20)
        with self.assertRaises(ValueError):
            V4.set_parry_percent(st, 95)

    def test_boss_telegraph_rules_and_windup(self):
        st = V4.CombatDefenseState(stance="balanced", skills={"dodge": 50, "block": 50, "parry": 50})
        st.spell_windup_rounds = 2

        # SWEEP + block -> counters and preserves spell wind-up
        V4.queue_override(st, "block")
        r_sweep = V4.resolve_boss_telegraph(st, "SWEEP", 200.0)
        self.assertEqual(r_sweep["outcome"], "countered")
        self.assertTrue(r_sweep["counter_window"])
        self.assertFalse(r_sweep["windup_delayed"])
        self.assertEqual(st.spell_windup_rounds, 2)
        self.assertEqual(r_sweep["telegraph_seconds"], 6.0)

        # CRUSH + dodge -> avoids and delays spell wind-up by 1 round
        V4.queue_override(st, "dodge")
        r_crush = V4.resolve_boss_telegraph(st, "CRUSH", 200.0)
        self.assertEqual(r_crush["outcome"], "avoided")
        self.assertTrue(r_crush["windup_delayed"])
        self.assertEqual(st.spell_windup_rounds, 3)

        # SHOCKWAVE + block -> interrupts; SHOCKWAVE + dodge -> full hit
        V4.queue_override(st, "block")
        r_shock_b = V4.resolve_boss_telegraph(st, "SHOCKWAVE", 200.0)
        self.assertTrue(r_shock_b["interrupted_boss"])
        V4.queue_override(st, "dodge")
        r_shock_d = V4.resolve_boss_telegraph(st, "SHOCKWAVE", 200.0)
        self.assertEqual(r_shock_d["damage_multiplier"], 1.0)

    def test_winded_and_monster_regen_60s(self):
        st = V4.CombatDefenseState()
        ok1, rem1 = V4.trigger_burst_ability(st, now=100.0)
        self.assertTrue(ok1)
        self.assertEqual(rem1, 0.0)
        ok2, rem2 = V4.trigger_burst_ability(st, now=130.0)
        self.assertFalse(ok2)
        self.assertEqual(rem2, 30.0)
        ok3, _ = V4.trigger_burst_ability(st, now=160.0)
        self.assertTrue(ok3)

        self.assertFalse(V4.can_monster_regenerate(last_damaged_at=100.0, now=159.0))
        self.assertTrue(V4.can_monster_regenerate(last_damaged_at=100.0, now=160.0))

    def test_idle_vs_active_simulation_bounds(self):
        sim = V4.simulate_idle_vs_active(1200)
        self.assertGreaterEqual(sim["active_gain_pct"], 10.0)
        self.assertLessEqual(sim["active_gain_pct"], 20.0)
        self.assertLessEqual(sim["perfect_gain_pct"], 25.0)
        self.assertGreater(sim["perfect_xp_hr"], sim["active_xp_hr"])


class LocalPressureTests(unittest.TestCase):
    """Single LocalPressure value (0 to 100) + behavioural adaptation (<=10% resist)."""

    def test_pressure_escalation_behaviour_and_resist_cap(self):
        lp = V4.LocalPressure("fen_marsh")
        self.assertEqual(lp.aggression_tier(), "calm")
        for _ in range(15):
            lp.record_hunt("fire", amount=10.0)
        self.assertEqual(lp.pressure, 100.0)
        self.assertEqual(lp.aggression_tier(), "warpath")
        adapt = lp.behavioural_adaptation()
        self.assertEqual(adapt["dominant_tactic"], "fire")
        self.assertEqual(adapt["behavior"], "seek_water_and_flank")
        # Strictly <= 10% globally (no 50% to 75% immunity)
        self.assertLessEqual(adapt["situational_resist"], 0.10)
        self.assertEqual(adapt["situational_resist"], 0.10)

        # Decay back to calm
        lp.decay(hours_idle=20.0)
        self.assertEqual(lp.pressure, 0.0)
        self.assertEqual(lp.behavioural_adaptation()["behavior"], "standard")

    def test_all_five_playstyle_adaptations(self):
        expected = {
            "fire": "seek_water_and_flank",
            "ranged": "use_cover_and_close_gap",
            "heavy_melee": "flank_and_harass",
            "healing_party": "target_healer",
            "ambush": "heightened_alert",
        }
        for tactic, beh in expected.items():
            lp = V4.LocalPressure(f"zone_{tactic}")
            for _ in range(4):
                lp.record_hunt(tactic, amount=10.0)
            self.assertEqual(lp.behavioural_adaptation()["behavior"], beh)


class HealerAndHellTests(unittest.TestCase):
    """Healer-only Reincarnate/Reborn + Hell Moon-Silt discounts + dry Ferry."""

    def test_healer_only_reincarnate_and_reborn_no_npc(self):
        npc_priest = V4.PlayerRecord(
            name="Hell Priest", is_player=False, guild="dawnweaver", level=50,
            skills={"reincarnate": 100, "reborn": 100},
        )
        live_healer = V4.PlayerRecord(
            name="Elin", is_player=True, guild="dawnweaver", level=35, xp=10000,
            skills={"reincarnate": 80, "reborn": 75},
        )
        fallen = V4.PlayerRecord(name="Bram", level=25, xp=100000, race="human", is_dead=True)

        # NPC fallback is strictly forbidden
        r_npc = V4.cast_reincarnate(npc_priest, fallen)
        self.assertFalse(r_npc["ok"])
        r_npc2 = V4.cast_reborn(npc_priest, fallen, "dwarf")
        self.assertFalse(r_npc2["ok"])

        # Live Healer Reincarnate: 10% lost (10,000), Healer gets 50% (5,000)
        r_live = V4.cast_reincarnate(live_healer, fallen)
        self.assertTrue(r_live["ok"])
        self.assertEqual(r_live["target_xp_lost"], 10000)
        self.assertEqual(r_live["healer_xp_gained"], 5000)
        self.assertEqual(live_healer.xp, 15000)
        self.assertFalse(fallen.is_dead)

        # Live Healer Reborn: 25% lost (22,500), Healer gets 65% (14,625)
        fallen.is_dead = True
        r_reb = V4.cast_reborn(live_healer, fallen, "elf")
        self.assertTrue(r_reb["ok"])
        self.assertEqual(r_reb["target_xp_lost"], 22500)
        self.assertEqual(r_reb["healer_xp_gained"], 14625)
        self.assertEqual(fallen.race, "elf")
        self.assertEqual(live_healer.xp, 15000 + 14625)

    def test_hell_resurrect_and_ferry_moon_silt_and_dry_room(self):
        p1 = V4.PlayerRecord(name="A", xp=10000, is_dead=True, moon_silt=0)
        r_no_silt = V4.hell_resurrect(p1)
        self.assertEqual(r_no_silt["xp_lost"], 500)  # 5%
        self.assertEqual(r_no_silt["moon_silt_spent"], 0)

        p2 = V4.PlayerRecord(name="B", xp=10000, is_dead=True, moon_silt=4)
        r_silt = V4.hell_resurrect(p2)
        self.assertEqual(r_silt["xp_lost"], 200)  # 2%
        self.assertEqual(r_silt["moon_silt_spent"], 3)
        self.assertEqual(p2.moon_silt, 1)

        graph = {
            "seabed_vault": {"is_underwater": True, "exits": ["seabed_shelf"]},
            "seabed_shelf": {"is_underwater": True, "exits": ["seabed_vault", "harbor_pier"]},
            "harbor_pier": {"is_underwater": False, "exits": ["seabed_shelf", "valenholm_square"]},
            "valenholm_square": {"is_underwater": False, "exits": ["harbor_pier"]},
        }
        p3 = V4.PlayerRecord(name="C", xp=10000, is_dead=True, moon_silt=5)
        rf = V4.hell_ferry(p3, graph, death_room="seabed_vault", now=500.0)
        self.assertTrue(rf["ok"])
        self.assertEqual(rf["xp_lost"], 1000)  # 10% with 5 Moon-Silt
        self.assertEqual(rf["moon_silt_spent"], 5)
        self.assertEqual(rf["landing_room"], "harbor_pier")  # Nearest dry room!
        self.assertEqual(p3.safe_until, 560.0)  # 60s safety

        p4 = V4.PlayerRecord(name="D", xp=10000, is_dead=True, moon_silt=0)
        rf2 = V4.hell_ferry(p4, graph, death_room="seabed_vault", now=100.0)
        self.assertEqual(rf2["xp_lost"], 1500)  # 15% without Moon-Silt


class PlayerUsurpationTests(unittest.TestCase):
    """Claiming the Throne of Valenholm + Player-Only Empty Chair Regicide."""

    def test_claim_edict_and_empty_chair_regicide(self):
        throne = V4.ThroneState()
        # NPC Sovereign is exempt from Empty Chair Regicide
        npc_chk = throne.check_empty_chair_regicide(now=10_000_000.0)
        self.assertFalse(npc_chk["triggered"])
        self.assertEqual(npc_chk["reason"], "npc_monarch_exempt")

        # Fails below deed threshold or without Throne Room kill
        self.assertFalse(throne.claim_throne("Kael", 999, True, now=1000.0)["ok"])
        self.assertFalse(throne.claim_throne("Kael", 1200, False, now=1000.0)["ok"])

        # Valid usurpation
        res = throne.claim_throne("Kael", 1250, True, now=1000.0)
        self.assertTrue(res["ok"])
        self.assertTrue(throne.monarch_is_player)
        self.assertEqual(throne.bound_crown_holder, "Kael")
        self.assertEqual(len(throne.hall_of_legends), 1)

        # Issue 1 weekly deterministic Realm Edict (second in same reboot blocked)
        e1 = throne.issue_realm_edict("Kael", "TAX_HOLIDAY", current_reboot=4)
        self.assertTrue(e1["ok"])
        e2 = throne.issue_realm_edict("Kael", "MONSTER_BOUNTY", current_reboot=4)
        self.assertFalse(e2["ok"])

        # Active player keeps throne before 24h; loses throne at 24h inactivity
        self.assertFalse(throne.check_empty_chair_regicide(now=1000.0 + 23 * 3600)["triggered"])
        reg = throne.check_empty_chair_regicide(now=1000.0 + 24 * 3600)
        self.assertTrue(reg["triggered"])
        self.assertFalse(throne.monarch_is_player)
        self.assertIsNone(throne.bound_crown_holder)


class RemainingRound2BugFixTests(unittest.TestCase):
    """Bugs #1, #2, #5, #7, #8 and Living Gear 0-Durability Protection."""

    def test_bug1_low_tide_phase_shift_plus_8h_per_reboot(self):
        w0 = V4.low_tide_windows_for_reboot(0)
        w1 = V4.low_tide_windows_for_reboot(1)
        w2 = V4.low_tide_windows_for_reboot(2)
        self.assertEqual(len(w0), 7)
        self.assertEqual((w1[0]["clock_hour"] - w0[0]["clock_hour"]) % 24.0, 8.0)
        self.assertEqual((w2[0]["clock_hour"] - w1[0]["clock_hour"]) % 24.0, 8.0)
        # Across 3 reboots, windows cover morning, afternoon, and night clock bands
        all_clocks = [w["clock_hour"] for w in (w0 + w1 + w2)]
        self.assertTrue(any(0.0 <= h < 8.0 for h in all_clocks))
        self.assertTrue(any(8.0 <= h < 16.0 for h in all_clocks))
        self.assertTrue(any(16.0 <= h < 24.0 for h in all_clocks))

    def test_bug2_and_bug8_unified_newbie_cap_mentor_and_party_balance(self):
        self.assertTrue(V4.is_newbie(15, []))
        self.assertFalse(V4.is_newbie(16, []))
        self.assertFalse(V4.is_newbie(10, ["cleave"]))

        # Mentor entry allowed with 0 Moon Crystals
        ent_vet = V4.newbie_zone_entry(10, ["cleave"])
        self.assertTrue(ent_vet["allowed"])
        self.assertEqual(ent_vet["role"], "mentor")
        self.assertFalse(ent_vet["moon_crystal_drops_enabled"])

        ent_new = V4.newbie_zone_entry(12, [])
        self.assertEqual(ent_new["role"], "newbie")
        self.assertTrue(ent_new["moon_crystal_drops_enabled"])

        # Party Balance checks
        ok = V4.evaluate_party_balance(30, [], "acct_vet", 12, [], "acct_new", newbie_active_rounds=5)
        self.assertTrue(ok["active"])
        self.assertEqual(ok["veteran_xp_bonus"], 0.10)
        self.assertEqual(ok["newbie_xp_bonus"], 0.15)
        self.assertGreater(ok["newbie_survival_ward"], 0.0)

        # Fails on same account or <5 active rounds
        same = V4.evaluate_party_balance(30, [], "acct_1", 12, [], "acct_1", newbie_active_rounds=8)
        self.assertFalse(same["active"])
        afk = V4.evaluate_party_balance(30, [], "acct_vet", 12, [], "acct_new", newbie_active_rounds=4)
        self.assertFalse(afk["active"])

    def test_bug5_brand_expiry_at_submersion(self):
        brand = V4.SovereignBrand(target_name="Vex", brand_type="outlaw", issued_reboot=7)
        self.assertTrue(brand.is_active(current_reboot=7))
        self.assertFalse(brand.is_active(current_reboot=8))

    def test_bug7_overcap_three_step_ladder(self):
        self.assertFalse(V4.check_overcap_advancement(95, "cleave")["can_advance"])
        self.assertTrue(V4.check_overcap_advancement(95, "cleave", completed_guild_trial=True)["can_advance"])
        self.assertFalse(V4.check_overcap_advancement(100, "cleave", completed_guild_trial=True)["can_advance"])
        self.assertTrue(V4.check_overcap_advancement(100, "cleave", slain_anchor_boss=True)["can_advance"])
        self.assertFalse(V4.check_overcap_advancement(105, "cleave", slain_anchor_boss=True, slain_anchor_boss_with_skill="bash")["can_advance"])
        self.assertTrue(V4.check_overcap_advancement(105, "cleave", slain_anchor_boss_with_skill="cleave")["can_advance"])
        self.assertFalse(V4.check_overcap_advancement(110, "cleave", slain_anchor_boss_with_skill="cleave")["can_advance"])

    def test_living_gear_zero_durability_protection(self):
        blade = V4.LivingGearItem(
            name="Tidebreaker", durability=10, max_durability=100, weight_kg=2.4,
            level=7, traits=["salt_bane", "echoing_edge"], pedigree=["Forged by Kael", "Slew Deep Maw"],
        )
        broken = blade.damage_durability(50)
        self.assertEqual(broken["durability"], 0)
        self.assertFalse(broken["is_active"])
        # Permanent traits, pedigree, and level are NEVER lost at 0 durability
        self.assertEqual(blade.traits, ["salt_bane", "echoing_edge"])
        self.assertEqual(blade.pedigree, ["Forged by Kael", "Slew Deep Maw"])
        self.assertEqual(blade.level, 7)

        repaired = blade.repair()
        self.assertTrue(repaired["is_active"])
        self.assertEqual(repaired["durability"], 100)
        self.assertEqual(repaired["traits"], ["salt_bane", "echoing_edge"])


class LayeredMonsterAssessmentTests(unittest.TestCase):
    """Guild-layered monster assessment: baseline, scout, arcane, and psychic."""

    def setUp(self):
        self.boss = V4.MonsterAssessmentState(
            name="Brinehorn Matriarch",
            level=42,
            hp=1850,
            max_hp=4000,
            aggression="hostile",
            weakness_clue="Salt-crusted seams hiss and steam whenever dry heat brushes her flank.",
            armor_gap="split carapace plates beneath the left foreleg",
            physical_weak_spot="soft gill-hinges behind the collar",
            behavioural_adaptation="seek_water_and_flank",
            dominant_element="tide",
            active_wards=["Tidal Shell", "Mire Aegis"],
            live_resistances={"frost": 0.25, "slash": 0.15},
            live_weaknesses={"fire": 0.30, "lightning": 0.20},
            next_telegraphed_intent="SWEEP",
        )

    def test_coarse_health_bands(self):
        self.assertEqual(V4.coarse_health_band(950, 1000), "unscratched")
        self.assertEqual(V4.coarse_health_band(700, 1000), "bruised")
        self.assertEqual(V4.coarse_health_band(500, 1000), "bloodied")
        self.assertEqual(V4.coarse_health_band(200, 1000), "staggering")
        self.assertEqual(V4.coarse_health_band(100, 1000), "near death")

    def test_baseline_tank_warrior_ironbound_hides_numbers(self):
        for guild in ("tank", "warrior", "ironbound", "adventurer"):
            res = V4.assess_monster(guild, self.boss, viewer_level=40)
            self.assertEqual(res["tier"], "baseline")
            self.assertEqual(res["health_band"], "bloodied")
            self.assertEqual(res["threat"], "even match")
            self.assertIn("hiss and steam", res["weakness_clue"])
            self.assertNotIn("exact_hp", res)
            self.assertNotIn("live_resistances", res)
            self.assertNotIn("armor_gap", res)
            self.assertNotIn("active_wards", res)
            self.assertNotIn("next_telegraphed_intent", res)

    def test_scout_guilds_see_armor_gap_weak_spot_and_adaptation(self):
        for guild in ("rogue", "nightblade", "ranger", "cartographer"):
            res = V4.assess_monster(guild, self.boss, viewer_level=40)
            self.assertEqual(res["tier"], "scout")
            self.assertEqual(res["armor_gap"], "split carapace plates beneath the left foreleg")
            self.assertEqual(res["physical_weak_spot"], "soft gill-hinges behind the collar")
            self.assertEqual(res["behavioural_adaptation"], "seek_water_and_flank")
            self.assertNotIn("exact_hp", res)
            self.assertNotIn("live_resistances", res)
            self.assertNotIn("active_wards", res)

    def test_arcane_guilds_see_element_and_wards_only(self):
        for guild in ("mage", "cosmologist", "cleric", "healer", "dawnweaver"):
            res = V4.assess_monster(guild, self.boss, viewer_level=40)
            self.assertEqual(res["tier"], "arcane")
            self.assertEqual(res["dominant_element"], "tide")
            self.assertEqual(res["active_wards"], ["Tidal Shell", "Mire Aegis"])
            self.assertNotIn("exact_hp", res)
            self.assertNotIn("live_resistances", res)
            self.assertNotIn("armor_gap", res)

    def test_psychic_only_gets_full_spectrum_and_live_local_pressure(self):
        lp = V4.LocalPressure("brine_shelf")
        for _ in range(10):
            lp.record_hunt("fire", amount=10.0)
        res = V4.assess_monster("psychic", self.boss, viewer_level=35, local_pressure=lp)
        self.assertEqual(res["tier"], "psychic")
        self.assertEqual(res["threat"], "deadly")
        self.assertEqual(res["exact_hp"], 1850)
        self.assertEqual(res["exact_max_hp"], 4000)
        self.assertEqual(res["live_resistances"]["frost"], 0.25)
        self.assertEqual(res["live_resistances"]["fire"], 0.10)
        self.assertEqual(res["live_weaknesses"]["fire"], 0.30)
        self.assertEqual(res["active_wards"], ["Tidal Shell", "Mire Aegis"])
        self.assertEqual(res["next_telegraphed_intent"], "SWEEP")
        self.assertEqual(res["behavioural_adaptation"], "seek_water_and_flank")



class GuildAbilityKitTests(unittest.TestCase):
    """Emergent idle vs active throughput from guild kits, no XP multiplier."""

    GUILDS = ("evoker", "fighter", "knight", "rogue", "martial_artist", "psychic", "healer", "ranger")

    def test_every_core_guild_has_predictable_and_volatile_abilities(self):
        for guild in self.GUILDS:
            kit = V4.guild_ability_kit(guild)
            kinds = {a.archetype for a in kit}
            self.assertIn(V4.AbilityArchetype.PREDICTABLE, kinds, guild)
            self.assertIn(V4.AbilityArchetype.VOLATILE_UPKEEP, kinds, guild)
        keys = {a.key for g in self.GUILDS for a in V4.guild_ability_kit(g)}
        for expected in ("firebolt", "volatile_weave", "steady_slash", "telegraph_riposte",
                         "quick_stab", "shifting_expose", "mind_lance", "polarity_shatter",
                         "calm_smite", "triage_surge"):
            self.assertIn(expected, keys)

    def test_idle_predictable_is_about_half_of_active_reactive(self):
        for guild in self.GUILDS:
            idle = V4.simulate_combat_throughput(guild, "idle_predictable", rounds=500, seed=42)
            active = V4.simulate_combat_throughput(guild, "active_reactive", rounds=500, seed=42)
            ratio = idle["throughput_per_round"] / active["throughput_per_round"]
            self.assertGreaterEqual(ratio, 0.45, f"{guild} idle ratio {ratio:.3f} too low")
            self.assertLessEqual(ratio, 0.55, f"{guild} idle ratio {ratio:.3f} too high")

    def test_ratio_holds_across_seeds(self):
        for guild in self.GUILDS:
            for seed in (1, 7, 42, 99, 2026):
                c = V4.compare_guild_playstyles(guild, rounds=500, seed=seed)
                self.assertGreaterEqual(c["idle_to_active_ratio"], 0.45, f"{guild} seed {seed}")
                self.assertLessEqual(c["idle_to_active_ratio"], 0.55, f"{guild} seed {seed}")

    def test_blind_spam_volatile_is_worse_than_active_and_punished(self):
        for guild in self.GUILDS:
            blind = V4.simulate_combat_throughput(guild, "blind_spam_volatile", rounds=500, seed=42)
            active = V4.simulate_combat_throughput(guild, "active_reactive", rounds=500, seed=42)
            self.assertLess(blind["throughput_per_round"], active["throughput_per_round"], guild)
            punished = blind["fizzles"] + blind["backfires"] + blind["resource_starved_rounds"]
            self.assertGreater(punished, 0, f"{guild} blind spam was not punished")
            self.assertEqual(active["fizzles"] + active["backfires"], 0, guild)

    def test_no_artificial_active_play_multiplier_exists(self):
        with open(V4_CORE_PATH, "r", encoding="utf-8") as fh:
            text = fh.read()
        self.assertNotIn("active_play_multiplier", text)
        self.assertFalse(hasattr(V4, "active_play_multiplier"))
        with self.assertRaises(ValueError):
            V4.simulate_combat_throughput("evoker", "turbo")
        with self.assertRaises(ValueError):
            V4.simulate_combat_throughput("bard", "idle_predictable")

    def test_simulation_is_deterministic(self):
        a = V4.simulate_combat_throughput("evoker", "blind_spam_volatile", 500, 42)
        b = V4.simulate_combat_throughput("evoker", "blind_spam_volatile", 500, 42)
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
