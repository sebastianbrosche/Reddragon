"""Unit tests for HOLM combat depth (world/combat_depth.py)."""

import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world import combat_depth as CD  # noqa: E402

MODULE_PATH = os.path.join(GAME, "world", "combat_depth.py")
TEST_PATH = os.path.abspath(__file__)

STABLE_KEYS = [k for k, a in CD.DEPTH_ABILITIES.items() if a.style == CD.CombatStyle.STABLE]
VOLATILE_KEYS = [k for k, a in CD.DEPTH_ABILITIES.items() if a.style == CD.CombatStyle.VOLATILE]


class RangeBandTests(unittest.TestCase):
    def test_three_bands_metric_flavor(self):
        self.assertEqual([b.value for b in CD.BAND_ORDER], ["close", "mid", "far"])
        self.assertEqual(CD.band_distance_m(CD.RangeBand.CLOSE), (1, 2))
        self.assertEqual(CD.band_distance_m("mid"), (3, 7))
        self.assertEqual(CD.band_distance_m("far"), (8, 20))
        for b in CD.BAND_ORDER:
            self.assertIn(" m", CD.describe_band(b))

    def test_unknown_band_raises(self):
        with self.assertRaises(ValueError):
            CD.normalize_band("orbit")

    def test_advance_and_stepback(self):
        d = CD.CombatDistance(CD.RangeBand.FAR)
        CD.advance(d)
        self.assertEqual(d.band, CD.RangeBand.MID)
        CD.advance(d)
        self.assertEqual(d.band, CD.RangeBand.CLOSE)
        msg = CD.advance(d)
        self.assertEqual(d.band, CD.RangeBand.CLOSE)
        self.assertIn("no closer", msg)
        CD.stepback(d)
        self.assertEqual(d.band, CD.RangeBand.MID)
        CD.stepback(d)
        self.assertEqual(d.band, CD.RangeBand.FAR)
        msg = CD.stepback(d)
        self.assertEqual(d.band, CD.RangeBand.FAR)
        self.assertIn("as far", msg)

    def test_hold_resists_one_monster_shift(self):
        d = CD.CombatDistance(CD.RangeBand.MID)
        CD.hold(d)
        self.assertTrue(d.steady)
        ai = CD.MonsterRangeAI("brute", "the cave brute")
        res = ai.shift(d, random.Random(3))
        self.assertTrue(res["resisted"])
        self.assertEqual(d.band, CD.RangeBand.MID)
        self.assertFalse(d.steady)
        res2 = ai.shift(d, random.Random(3))
        self.assertFalse(res2["resisted"])
        self.assertNotEqual(d.band, CD.RangeBand.MID)

    def test_monster_range_shifting_moves_one_band_and_changes_band(self):
        rng = random.Random(11)
        ai = CD.MonsterRangeAI("skirmisher", "the marsh lurker")
        intents = set()
        moved = 0
        for start in CD.BAND_ORDER:
            for _ in range(200):
                d = CD.CombatDistance(start)
                res = ai.shift(d, rng)
                intents.add(res["intent"])
                self.assertLessEqual(CD.band_gap(res["before"], res["after"]), 1)
                if res["moved"]:
                    moved += 1
                    self.assertNotEqual(res["before"], res["after"])
        self.assertEqual(moved, 600)
        self.assertTrue({"lunge", "circle"} <= intents)
        self.assertTrue(intents & {"stalk", "retreat"})

    def test_monster_reaches_all_bands_over_a_fight(self):
        rng = random.Random(5)
        ai = CD.MonsterRangeAI("boss", "the warden")
        d = CD.CombatDistance(CD.RangeBand.MID)
        seen = {d.band}
        for _ in range(60):
            ai.shift(d, rng)
            seen.add(d.band)
        self.assertEqual(seen, set(CD.BAND_ORDER))

    def test_volatile_sweet_spot_surge_range(self):
        low = CD.evaluate_range_fit("far", "far", True, charge_ratio=0.0)
        high = CD.evaluate_range_fit("far", CD.RangeBand.FAR, True, charge_ratio=1.0)
        self.assertTrue(low["sweet_spot"])
        self.assertAlmostEqual(low["multiplier"], 1.35)
        self.assertAlmostEqual(high["multiplier"], 1.60)
        self.assertEqual(high["whiff_risk"], 0.0)

    def test_volatile_off_band_penalty(self):
        one = CD.evaluate_range_fit("close", "mid", True)
        two = CD.evaluate_range_fit("close", "far", True)
        self.assertEqual(one["bands_off"], 1)
        self.assertTrue(0.35 <= one["multiplier"] <= 0.55)
        self.assertEqual(two["bands_off"], 2)
        self.assertTrue(0.35 <= two["multiplier"] <= 0.55)
        self.assertLess(two["multiplier"], one["multiplier"])
        self.assertGreater(one["whiff_risk"], 0.0)
        self.assertGreater(two["whiff_risk"], one["whiff_risk"])

    def test_stable_reliable_across_bands(self):
        for cur in CD.BAND_ORDER:
            fit = CD.evaluate_range_fit("close", cur, False)
            self.assertGreaterEqual(fit["multiplier"], 0.90)
            self.assertEqual(fit["whiff_risk"], 0.0)


class VolatileUpkeepTests(unittest.TestCase):
    def test_guild_resources(self):
        expect = {
            "Evoker of the Void": "void_charge",
            "knight": "battle_momentum",
            "fighter": "battle_momentum",
            "rogue": "shadow_rhythm",
            "martial artist": "shadow_rhythm",
            "psychic": "mental_polarity",
        }
        for guild, res in expect.items():
            self.assertEqual(CD.new_volatile_state(guild).spec.resource, res)

    def test_void_flicker_and_dropout_warn_in_prose(self):
        rng = random.Random(7)
        flick, drop = [], []
        for _ in range(400):
            st = CD.new_volatile_state("void_evoker")
            out = CD.tick_volatile_upkeep(st, rng, acted=True)
            if out["event"] == "flicker":
                flick.append(out)
            elif out["event"] == "dropout":
                drop.append((st, out))
        self.assertTrue(flick)
        self.assertTrue(drop)
        self.assertTrue(any("flickers" in m for o in flick for m in o["messages"]))
        st, out = drop[0]
        self.assertTrue(st.dropped_out)
        self.assertFalse(st.crystal_stable)
        self.assertFalse(st.is_maintained())
        self.assertTrue(any("goes dark" in m and "channel_void" in m for m in out["messages"]))

    def test_fast_refill_restores_crystal(self):
        st = CD.new_volatile_state("void_evoker", charge=0.0)
        st.dropped_out = True
        st.crystal_stable = False
        mana_before = st.mana
        r1 = CD.channel_void(st)
        self.assertTrue(r1["ok"])
        self.assertLess(st.mana, mana_before)
        self.assertEqual(st.charge, 45.0)
        self.assertTrue(st.is_maintained())
        st.charge = 10.0
        st.dropped_out = True
        st.crystal_stable = False
        r2 = CD.stabilize_crystal(st)
        self.assertTrue(r2["ok"])
        self.assertTrue(st.crystal_stable)
        self.assertTrue(st.is_maintained())

    def test_wrong_refill_command_rejected(self):
        st = CD.new_volatile_state("knight")
        self.assertFalse(CD.refill_volatile(st, "channel_void")["ok"])
        self.assertTrue(CD.build_momentum(st)["ok"])

    def test_momentum_decays_when_idle(self):
        st = CD.new_volatile_state("knight")
        rng = random.Random(1)
        for _ in range(3):
            CD.tick_volatile_upkeep(st, rng, acted=False)
        self.assertLess(st.charge, 100.0)
        self.assertEqual(st.idle_rounds, 3)

    def test_psychic_polarity_shift_warns(self):
        st = CD.new_volatile_state("psychic")
        out = CD.tick_volatile_upkeep(st, random.Random(2), acted=True, boss_polarity="pull")
        self.assertFalse(st.is_maintained())
        self.assertTrue(any("flips to pull" in m for m in out["messages"]))
        CD.refill_volatile(st, "attune")
        self.assertEqual(st.polarity, "pull")
        self.assertTrue(st.is_maintained())


class ConsequenceTests(unittest.TestCase):
    def test_stable_never_backfires_or_splashes_500_rolls(self):
        rng = random.Random(99)
        bands = list(CD.BAND_ORDER)
        for i in range(500):
            key = STABLE_KEYS[i % len(STABLE_KEYS)]
            res = CD.resolve_ability_cast(
                key, bands[i % 3], rng=rng,
                party_member_ids=["ally"], room_bystander_ids=["stranger"],
                blind_spam=bool(i % 2), is_sanctuary=bool(i % 5 == 0))
            self.assertEqual(res["outcome"], "CLEAN_HIT")
            self.assertEqual(res["caster_damage"], 0.0)
            self.assertEqual(res["splash_damage"], {})
            self.assertGreater(res["target_damage"], 0.0)

    def test_maintained_volatile_in_sweet_spot_surges(self):
        st = CD.new_volatile_state("void_evoker")
        res = CD.resolve_ability_cast("void_lance", "far", st, random.Random(1),
                                     party_member_ids=["ally"], room_bystander_ids=["stranger"])
        self.assertEqual(res["outcome"], "SWEET_SPOT_SURGE")
        self.assertAlmostEqual(res["target_damage"], 70.0 * 1.6, places=1)
        self.assertEqual(res["splash_damage"], {})
        st.charge = 50.0
        res2 = CD.resolve_ability_cast("void_lance", "far", st, random.Random(1))
        self.assertEqual(res2["outcome"], "CLEAN_HIT")
        self.assertGreater(res2["target_damage"], 70.0)

    def _neglected_outcomes(self, **kw):
        rng = random.Random(2026)
        counts = {}
        victims = set()
        for _ in range(1500):
            st = CD.new_volatile_state("void_evoker", charge=0.0)
            st.dropped_out = True
            st.crystal_stable = False
            res = CD.resolve_ability_cast("void_lance", kw.pop("band", "far"), st, rng, **kw)
            counts[res["outcome"]] = counts.get(res["outcome"], 0) + 1
            victims.update(res["splash_damage"])
            if res["outcome"] != "ROOM_SPLASH_BACKFIRE":
                self.assertEqual(res["splash_damage"], {})
        return counts, victims

    def test_neglected_volatile_whiff_backfire_and_room_splash(self):
        counts, victims = self._neglected_outcomes(
            party_member_ids=["ally"], room_bystander_ids=["stranger_a", "stranger_b"])
        self.assertGreater(counts.get("WHIFF", 0), 0)
        self.assertGreater(counts.get("SELF_BACKFIRE", 0), 0)
        self.assertGreater(counts.get("ROOM_SPLASH_BACKFIRE", 0), 0)
        self.assertIn("ally", victims)
        self.assertTrue({"stranger_a", "stranger_b"} & victims,
                        "Strangers in a combat room must be splashable")
        self.assertTrue(victims <= {"ally", "stranger_a", "stranger_b"})
        self.assertNotIn("caster", victims)

    def test_stranger_only_room_still_splashes_stranger(self):
        counts, victims = self._neglected_outcomes(room_bystander_ids=["wanderer"])
        self.assertGreater(counts.get("ROOM_SPLASH_BACKFIRE", 0), 0)
        self.assertEqual(victims, {"wanderer"})

    def test_wrong_band_and_blind_spam_count_as_neglect(self):
        st = CD.new_volatile_state("void_evoker")
        wrong = CD.resolve_ability_cast("void_lance", "close", st, random.Random(4))
        self.assertTrue(wrong["neglected"])
        self.assertIn(wrong["outcome"], {"WHIFF", "SELF_BACKFIRE", "ROOM_SPLASH_BACKFIRE"})
        spam = CD.resolve_ability_cast("void_lance", "far", st, random.Random(4), blind_spam=True)
        self.assertTrue(spam["neglected"])

    def test_alone_in_room_never_splashes(self):
        counts, victims = self._neglected_outcomes(party_member_ids=["caster"])
        self.assertEqual(counts.get("ROOM_SPLASH_BACKFIRE", 0), 0)
        self.assertEqual(victims, set())

    def test_sanctuary_blocks_volatile_casts(self):
        rng = random.Random(8)
        for i in range(500):
            st = CD.new_volatile_state("void_evoker", charge=0.0 if i % 2 else 100.0)
            st.dropped_out = bool(i % 2)
            res = CD.resolve_ability_cast(
                VOLATILE_KEYS[i % len(VOLATILE_KEYS)], ["close", "mid", "far"][i % 3], st, rng,
                party_member_ids=["ally"], room_bystander_ids=["afk_newbie"],
                blind_spam=bool(i % 3), is_sanctuary=True)
            self.assertEqual(res["outcome"], "BLOCKED_SANCTUARY")
            self.assertEqual(res["target_damage"], 0.0)
            self.assertEqual(res["caster_damage"], 0.0)
            self.assertEqual(res["splash_damage"], {})

    def test_deterministic_with_seed(self):
        def run():
            rng = random.Random(42)
            st = CD.new_volatile_state("rogue", charge=5.0)
            return [CD.resolve_ability_cast("shadow_flurry", "close", st, rng,
                                           room_bystander_ids=["x"])["outcome"]
                    for _ in range(50)]
        self.assertEqual(run(), run())


class DisplayTests(unittest.TestCase):
    def test_party_table_78_chars_and_warnings(self):
        dropped = CD.new_volatile_state("void_evoker", charge=0.0)
        dropped.dropped_out = True
        members = [
            CD.PartyMember("Mira", style="VOLATILE", resource=CD.new_volatile_state("void_evoker")),
            CD.PartyMember("Kael", style="VOLATILE", resource=dropped),
            {"name": "Torvald", "style": "STABLE"},
        ]
        text = CD.format_party_loadout_status(members)
        for line in text.splitlines():
            self.assertLessEqual(len(line), 78)
        self.assertIn("VOLATILE", text)
        self.assertIn("STABLE", text)
        self.assertIn("Void Charge DROPPED", text)

    def test_room_warning_helper(self):
        w = CD.format_volatile_room_warning("Mira", "Void Charge")
        self.assertIn("Mira", w)
        self.assertIn("Void Charge", w)
        self.assertIn("crackling", w)
        self.assertIn("anyone in this room", w)
        self.assertIn("Step back out", w)
        self.assertEqual(CD.format_volatile_room_warning("Mira", "Void Charge", is_sanctuary=True), "")

    def test_room_entry_warning_only_hot_volatile(self):
        occ = [
            {"name": "Mira", "style": "VOLATILE", "resource": CD.new_volatile_state("void_evoker")},
            {"name": "Torvald", "style": "STABLE"},
        ]
        w = CD.room_entry_warning(occ)
        self.assertIn("Mira", w)
        self.assertNotIn("Torvald", w)
        self.assertEqual(CD.room_entry_warning(occ, is_sanctuary=True), "")
        self.assertEqual(CD.room_entry_warning([{"name": "Torvald", "style": "STABLE"}]), "")


class HardLockHygieneTests(unittest.TestCase):
    def _read(self, path):
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()

    def test_no_em_or_en_dashes(self):
        for path in (MODULE_PATH, TEST_PATH):
            text = self._read(path)
            self.assertNotIn("\u2014", text)
            self.assertNotIn("\u2013", text)

    def test_no_legacy_capital_or_banned_measurement(self):
        old_cap = "Ill" + "ium"
        cliche = "0." + "9 m"
        cliche_tight = "0." + "9m"
        for path in (MODULE_PATH, TEST_PATH):
            text = self._read(path).lower()
            self.assertNotIn(old_cap.lower(), text)
            self.assertNotIn(cliche, text)
            self.assertNotIn(cliche_tight, text)

    def test_no_evennia_imports(self):
        text = self._read(MODULE_PATH)
        self.assertNotIn("import evennia", text)
        self.assertNotIn("from evennia", text)




class CastStopCounterplayTests(unittest.TestCase):
    def test_cast_stop_aborts_imminent_misfire(self):
        caster = {"id": "mira", "name": "Mira"}
        res = CD.new_volatile_state("void_evoker", charge=50.0)
        hazard = CD.trigger_imminent_hazard(
            caster,
            kind="misfire",
            ability="void_lance",
            party_member_ids=["mira", "healer_sara"],
            room_bystander_ids=["stranger_bob"],
            now=100.0,
        )
        self.assertTrue(hazard.active)
        self.assertIn("cs", hazard.warning)

        stopped = CD.cast_stop(caster, now=101.5, resource_state=res)
        self.assertTrue(stopped["aborted"])
        self.assertEqual(stopped["outcome"], CD.CastOutcome.ABORTED_BY_CAST_STOP)
        self.assertEqual(stopped["splash_damage"], 0.0)
        self.assertEqual(stopped["ally_damage"], 0.0)
        self.assertEqual(stopped["recovery_cost"], CD.CAST_STOP_RECOVERY_COST)
        self.assertAlmostEqual(res.charge, 50.0 - CD.CAST_STOP_RECOVERY_COST)
        self.assertIsNone(caster["imminent_hazard"])

    def test_missed_misfire_window_splashes_room(self):
        caster = {"id": "mira", "name": "Mira"}
        CD.trigger_imminent_hazard(
            caster,
            kind="misfire",
            ability="void_nova",
            party_member_ids=["mira", "healer_sara"],
            room_bystander_ids=["stranger_bob"],
            now=100.0,
        )
        late = CD.cast_stop(caster, now=105.0)
        self.assertFalse(late["aborted"])
        self.assertEqual(late["outcome"], "WINDOW_EXPIRED")

        outcome = CD.resolve_imminent_hazard(caster, rng=random.Random(7))
        self.assertTrue(outcome["resolved"])
        self.assertEqual(outcome["outcome"], CD.CastOutcome.ROOM_SPLASH_BACKFIRE)
        self.assertGreater(outcome["splash_damage"], 0.0)
        self.assertIn(outcome["target_hit"], ("healer_sara", "stranger_bob"))

    def test_berserker_slip_aborted_before_hitting_healer(self):
        caster = {"id": "torvald", "name": "Torvald"}
        hazard = CD.trigger_imminent_hazard(
            caster,
            kind="berserker_slip",
            unintended_target="Healer Sara",
            ability="death_blow",
            base_damage=90.0,
            now=200.0,
        )
        self.assertIn("Healer Sara", hazard.warning)
        stopped = CD.cs(caster, now=201.0)
        self.assertTrue(stopped["aborted"])
        self.assertEqual(stopped["outcome"], CD.CastOutcome.ABORTED_BY_CAST_STOP)
        self.assertEqual(stopped["ally_damage"], 0.0)
        self.assertIn("Healer Sara", stopped["message"])

    def test_berserker_slip_missed_hits_healer(self):
        caster = {"id": "torvald", "name": "Torvald"}
        CD.trigger_imminent_hazard(
            caster,
            kind="berserker_slip",
            unintended_target="Healer Sara",
            ability="death_blow",
            base_damage=90.0,
            now=200.0,
        )
        outcome = CD.resolve_imminent_hazard(caster)
        self.assertTrue(outcome["resolved"])
        self.assertEqual(outcome["outcome"], CD.CastOutcome.BERSERKER_ALLY_HIT)
        self.assertEqual(outcome["target_hit"], "Healer Sara")
        self.assertAlmostEqual(outcome["ally_damage"], 76.5)
        self.assertIn("Healer Sara", outcome["message"])

    def test_cast_stop_with_no_hazard(self):
        caster = {"id": "idle_bot", "name": "Idle"}
        res = CD.cast_stop(caster)
        self.assertFalse(res["aborted"])
        self.assertEqual(res["outcome"], "NO_ACTIVE_HAZARD")


if __name__ == "__main__":
    unittest.main()
