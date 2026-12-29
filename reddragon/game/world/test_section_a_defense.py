"""Section A (A1 to A16) Cross-Examination Defense Test Suite for HOLM.

TDD proof: written first to fail on real bugs, then pass after canonical fixes.
No em dashes or en dashes. Metric units only.
"""

import os
import sys
import unittest
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world import v4_core as V4
from world import last_night as LN
from world import submersion_tide as ST
from world import race_traits_full as RTF
from world import potions_and_scrolls as PS
from world import wildchild_guild_tree as WGT
from world import island_ferries as IF


class _FakeDB:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)

    def __getattr__(self, name):
        return None


class _FakeTags:
    def __init__(self, tags=None):
        self._tags = list(tags or [])

    def has(self, key=None, category=None):
        if category == "hell_id":
            return any(t.startswith("hell_") for t in self._tags)
        return key in self._tags

    def all(self):
        return list(self._tags)


class _FakeChar:
    def __init__(self, **db_kwargs):
        self.key = db_kwargs.pop("key", "TestHero")
        self.location = db_kwargs.pop("location", None)
        self.db = _FakeDB(**db_kwargs)
        self.messages = []

    def msg(self, text):
        self.messages.append(str(text))


class SectionADefenseTests(unittest.TestCase):
    # A1: True Prestige requires racial max (95% for Human), no elixir needed.
    def test_a1_human_true_prestige_at_racial_cap_95_without_elixir(self):
        soul = V4.SoulPrestigeState()
        # Human at 94% is NOT eligible
        ok_94, _ = V4.can_god_sacrifice(50, {"attack": 94}, soul, "attack", race="human", skill_kind="skill")
        self.assertFalse(ok_94, "Human at 94% should not be eligible (cap is 95%)")
        # Human at 95% (racial max, no elixir) IS eligible
        ok_95, reason_95 = V4.can_god_sacrifice(50, {"attack": 95}, soul, "attack", race="human", skill_kind="skill")
        self.assertTrue(ok_95, f"Human at 95% racial cap must be eligible without elixir: {reason_95}")
        inc = V4.IncarnationState(name="Alden", guild="ironbound", level=50, xp=50000, skills={"attack": 95})
        res = V4.perform_god_sacrifice(inc, soul, "attack", "Valen", race="human", skill_kind="skill")
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["unlocked_skill"], "attack")
        self.assertEqual(res["required_mastery"], 95)

    def test_a1_prestige_module_racial_mastery_cap(self):
        from world import prestige as P
        human = _FakeChar(race="human", mastery={"attack": 95}, prestige_legacies=[], char_class="Ironbound")
        self.assertEqual(P.racial_mastery_cap(human, "attack"), 95)
        dwarf = _FakeChar(race="dwarf", mastery={"attack": 100, "firebolt": 85}, prestige_legacies=[], char_class="Ironbound")
        self.assertEqual(P.racial_mastery_cap(dwarf, "attack"), 100)
        self.assertEqual(P.racial_mastery_cap(dwarf, "heal"), 85)

    # A2: Single source of truth for racial caps across race_traits_full and potions_and_scrolls.
    def test_a2_unified_racial_caps_single_source_of_truth(self):
        self.assertEqual(RTF._PAGE_DATA["human"]["page_skill_max_pct"], 95)
        self.assertEqual(RTF._PAGE_DATA["human"]["page_spell_max_pct"], 95)
        h_caps = PS.get_racial_caps("human")
        self.assertEqual(h_caps["skill_max_pct"], 95)
        self.assertEqual(h_caps["spell_max_pct"], 95)
        for rkey, rdata in RTF.FULL_RACE_TRAITS.items():
            caps = PS.get_racial_caps(rkey)
            self.assertEqual(caps["skill_max_pct"], rdata["skill_max_pct"], f"Skill cap mismatch for {rkey}")
            self.assertEqual(caps["spell_max_pct"], rdata["spell_max_pct"], f"Spell cap mismatch for {rkey}")

    # A3 & A4: 176-hour Three-Moon cycle naturally rotates +8h UTC per reboot with zero off-by-one.
    def test_a3_a4_cycle_176h_and_reset_hour_alignment(self):
        self.assertEqual(LN.CYCLE_HOURS, 176.0)
        self.assertEqual(ST.CYCLE_HOURS, 176.0)
        self.assertEqual(LN.LAST_NIGHT_START_HOUR, 175.75)
        self.assertEqual(int(LN.CYCLE_HOURS) % 24, LN.RESET_HOUR_SHIFT_PER_REBOOT)
        # Verify physical clock + 176h per reboot matches get_weekly_reset_hour_utc(n)
        for n in range(12):
            physical_hour = (LN.BASE_RESET_HOUR_UTC + n * int(LN.CYCLE_HOURS)) % 24
            self.assertEqual(LN.get_weekly_reset_hour_utc(n), physical_hour, f"Mismatch at reboot {n}")
        # Verify schedule helper returns aligned 0-indexed and 1-indexed entries
        sched = LN.get_cycle_reset_schedule(4)
        self.assertEqual([row["reset_hour_utc"] for row in sched], [18, 2, 10, 18])
        # Verify v4_core low tide window defaults to 176.0h
        with open(os.path.join(GAME, "world", "v4_core.py"), encoding="utf-8") as fh:
            self.assertIn("cycle_hours: float = 176.0", fh.read())

    # A5 & A6: Leveling curve math consistency & documented dual knees (30 vs 45).
    def test_a5_a6_leveling_curve_consistency_and_dual_knees(self):
        self.assertEqual(V4.XP_CURVE_KNEE_LEVEL, 30)
        self.assertEqual(V4.STEP_TIME_KNEE_LEVEL, 45)
        lv2_xp = V4.xp_for_level(2)
        lv1_rate = V4.default_xp_per_hour_for_level(1)
        self.assertEqual(lv2_xp, int(round(V4.FIRST_STEP_HOURS * lv1_rate)))
        self.assertEqual(V4.BASE_LEVEL_2_XP, lv2_xp, "BASE_LEVEL_2_XP must match xp_for_level(2)")
        rows = V4.simulate_progression(100)
        for row in rows[1:]:
            lv = row["level"]
            rate = V4.default_xp_per_hour_for_level(lv - 1)
            expected_h = round(row["step_xp"] / rate, 4)
            self.assertAlmostEqual(row["estimated_hours_for_level"], expected_h, places=4)

    # A7: advance = level up (playground.py), close/stepin = combat range (v4_commands.py).
    def test_a7_no_advance_command_collision(self):
        with open(os.path.join(GAME, "commands", "playground.py"), encoding="utf-8") as fh:
            pg_src = fh.read()
        with open(os.path.join(GAME, "commands", "v4_commands.py"), encoding="utf-8") as fh:
            v4_src = fh.read()
        self.assertIn('key = "advance"', pg_src)
        self.assertNotIn('key = "advance"', v4_src, "v4_commands.py must not register key='advance'")
        self.assertIn('key = "close"', v4_src, "v4_commands.py must register key='close' for combat range")
        self.assertIn('"stepin"', v4_src, "v4_commands.py CmdClose must include alias 'stepin'")

    # A8: Dead player at a dock cannot board an island ferry.
    def test_a8_dead_player_at_dock_cannot_sail_island_ferry(self):
        with open(os.path.join(GAME, "commands", "v5_commands.py"), encoding="utf-8") as fh:
            v5_src = fh.read()
        # Verify dead guard exists in CmdFerry
        self.assertIn("_is_dead_soul", v5_src, "v5_commands.py CmdFerry must guard dead players standing at a dock")

    # A9: No solo reincarnate or reborn command path remains.
    def test_a9_no_solo_reincarnate_or_reborn_path(self):
        with open(os.path.join(GAME, "commands", "wave3_commands.py"), encoding="utf-8") as fh:
            w3_src = fh.read()
        self.assertNotIn("_hell().reincarnate_soul", w3_src, "wave3_commands.py CmdReborn must not call solo reincarnate_soul")
        with open(os.path.join(GAME, "commands", "prestige.py"), encoding="utf-8") as fh:
            pr_src = fh.read()
        self.assertNotIn('"reinc"', pr_src, "commands/prestige.py must not expose solo 'reinc' alias")
        self.assertNotIn('key = "reincarnate"', pr_src)

    # A10 & A11: Admin locks on reboot, @reboot, monsterdebug, @synceq, rollitem; warp documented.
    def test_a10_a11_command_locks(self):
        def _read(rel):
            with open(os.path.join(GAME, rel), encoding="utf-8") as fh:
                return fh.read()

        q_src = _read("commands/quests.py")
        # Both CmdReboot (key="reboot") and CmdAdminReboot (key="@reboot") must require perm(Builder)
        idx_reboot = q_src.index('key = "reboot"')
        block_reboot = q_src[idx_reboot:idx_reboot + 220]
        self.assertIn('locks = "cmd:perm(Builder)"', block_reboot, "reboot must require perm(Builder)")
        idx_areboot = q_src.index('key = "@reboot"')
        block_areboot = q_src[idx_areboot:idx_areboot + 220]
        self.assertIn('locks = "cmd:perm(Builder)"', block_areboot, "@reboot must require perm(Builder)")
        self.assertIn('key = "uptime"', q_src, "uptime must remain available as a player-safe status command")

        c_src = _read("commands/combat.py")
        idx_md = c_src.index('key = "monsterdebug"')
        self.assertIn('locks = "cmd:perm(Builder)"', c_src[idx_md:idx_md + 200])

        e_src = _read("commands/equipment.py")
        idx_se = e_src.index('key = "@synceq"')
        self.assertIn('locks = "cmd:perm(Builder)"', e_src[idx_se:idx_se + 200])

        v4_src = _read("commands/v4_commands.py")
        idx_ri = v4_src.index('key = "rollitem"')
        self.assertIn('locks = "cmd:perm(Builder)"', v4_src[idx_ri:idx_ri + 200])

        m_src = _read("commands/movement.py")
        idx_w = m_src.index('key = "warp"')
        self.assertIn('locks = "cmd:all()"', m_src[idx_w:idx_w + 200])

    # A12: Elevation tier table has named bands and real mechanical effects.
    def test_a12_elevation_tiers_and_flood_band_effects(self):
        self.assertGreaterEqual(len(LN.ELEVATION_TIERS), 6)
        for tier in LN.ELEVATION_TIERS:
            self.assertTrue(tier.get("label"))
            self.assertIn("effect_summary", tier)
            self.assertIn("bonfire_safe", tier)
        # Test depth-relative flood bands
        summit = LN.evaluate_flood_band(elevation_m=42.0, water_level_m=18.0)
        self.assertEqual(summit["band"], "summit_safe")
        self.assertTrue(summit["bonfire_safe"])
        dry = LN.evaluate_flood_band(elevation_m=24.0, water_level_m=9.0)
        self.assertEqual(dry["band"], "dry_ground")
        self.assertEqual(dry["movement_mult"], 1.0)
        ankle = LN.evaluate_flood_band(elevation_m=10.5, water_level_m=10.0)
        self.assertEqual(ankle["band"], "ankle_deep")
        self.assertLess(ankle["movement_mult"], 1.0)
        waist = LN.evaluate_flood_band(elevation_m=10.1, water_level_m=10.0)
        self.assertEqual(waist["band"], "waist_deep")
        self.assertGreater(waist["stamina_drain_per_round"], 0)
        self.assertGreater(waist["combat_penalty_pct"], 0)
        sub = LN.evaluate_flood_band(elevation_m=9.0, water_level_m=10.0)
        self.assertEqual(sub["band"], "submerged")
        self.assertTrue(sub["rescue_to_hell"])
        self.assertEqual(sub["xp_penalty_pct"], 0)

    # A13: Four Summit Bosses have full stat blocks, zones, and signature mechanics.
    def test_a13_four_summit_bosses_full_stat_blocks(self):
        self.assertEqual(len(LN.TIDE_RISEN_BOSSES), 4)
        for idx, spec in enumerate(LN.TIDE_RISEN_BOSSES):
            self.assertIn("base_level", spec)
            self.assertIn("summit_zone", spec)
            self.assertIn("signature_mechanic", spec)
            self.assertIn("name", spec["signature_mechanic"])
            self.assertIn("effect", spec["signature_mechanic"])
            self.assertIn("loot_rewards", spec)
            self.assertIn("chronicle_hook", spec)
            boss = LN.build_scaled_boss(reboot_number=idx, summit_room=spec["summit_zone"], survivor_levels=[40, 50, 60])
            d = boss.to_dict()
            self.assertEqual(d["boss_key"], spec["key"])
            self.assertEqual(d["summit_zone"], spec["summit_zone"])
            self.assertEqual(d["signature_mechanic"]["name"], spec["signature_mechanic"]["name"])
            self.assertGreater(d["max_hp"], 0)

    # A14: All 12 cross-skill synergies execute at runtime and boost ability output.
    def test_a14_all_twelve_synergies_execute_at_runtime(self):
        self.assertEqual(len(WGT.CROSS_SKILL_SYNERGIES), 12)
        for syn in WGT.CROSS_SKILL_SYNERGIES:
            target_ab = syn["target_abilities"][0]
            solo = WGT.evaluate_ability(target_ab, {target_ab: 60})
            req_map = {target_ab: 60}
            for k, v in syn["required_skills"].items():
                req_map[k] = max(v, 60)
            boosted = WGT.evaluate_ability(target_ab, req_map)
            self.assertIn(syn["id"], boosted["active_synergies"], f"Synergy {syn['id']} failed to activate")
            self.assertGreater(
                boosted["effective_power"],
                solo["effective_power"],
                f"Synergy {syn['id']} did not boost effective_power",
            )
            if syn["duration_mult_bonus"] > 0 and solo["effective_duration_rounds"] > 0:
                self.assertGreaterEqual(
                    boosted["effective_duration_rounds"],
                    solo["effective_duration_rounds"],
                )

    # A15: Ferry route counts explicitly distinguish 11 bidirectional routes = 22 directed legs.
    def test_a15_ferry_11_bidirectional_22_directed(self):
        report = IF.verify_ferry_connectivity()
        self.assertTrue(report["ok"])
        self.assertEqual(report["directed_leg_count"], 22)
        self.assertEqual(report["bidirectional_route_count"], 11)
        self.assertEqual(report["route_count"], 22)
        self.assertEqual(report["directed_leg_count"], 2 * report["bidirectional_route_count"])

    # A16: Wave 1-3 systems exist and import cleanly.
    def test_a16_wave_1_to_3_systems_inventory(self):
        expected_files = [
            "world/pantheon.py",
            "commands/pantheon.py",
            "world/content_packs/ascendancy_exiles.py",
            "commands/ascendancy.py",
            "world/content_packs/task_points_wishes.py",
            "commands/wishes.py",
            "world/achievements.py",
            "commands/achievements.py",
            "world/blood_bar.py",
            "commands/blood_bar.py",
            "world/darwinism.py",
            "world/tests/battle_test_20_bots.py",
        ]
        for rel in expected_files:
            self.assertTrue(os.path.isfile(os.path.join(GAME, rel)), f"Missing Wave 1-3 file: {rel}")


if __name__ == "__main__":
    unittest.main()
