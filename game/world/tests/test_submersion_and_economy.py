"""Tests for the HOLM Three-Moon Submersion, seabed crossing and newbie economy."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, GAME)

from world import celestial  # noqa: E402
from world import newbie_economy as ne  # noqa: E402
from world import submersion_tide as st  # noqa: E402

FILES = [
    os.path.join(GAME, "world", "submersion_tide.py"),
    os.path.join(GAME, "world", "newbie_economy.py"),
    os.path.abspath(__file__),
]


class TestMoons(unittest.TestCase):
    def test_moon_names_match_celestial(self):
        self.assertEqual(tuple(m["name"] for m in celestial.MOONS), st.MOON_NAMES)
        self.assertEqual(st.MOON_NAMES, ("Silver Moon", "Crimson Moon", "Umbral Moon"))

    def test_seven_low_tide_windows_about_two_hours(self):
        wins = st.low_tide_windows()
        self.assertEqual(len(wins), 7)
        for s, e in wins:
            self.assertAlmostEqual(e - s, 2.0, delta=0.1)
            self.assertGreaterEqual(s, st.POST_FLOOD_HOURS)
            self.assertLessEqual(e, st.CYCLE_HOURS - st.CONVERGENCE_WARNING_HOURS)

    def test_windows_follow_opposition(self):
        for s, e in st.low_tide_windows():
            self.assertTrue(st.moons_opposed((s + e) / 2.0))


class TestPhases(unittest.TestCase):
    def test_phase_sequence(self):
        self.assertEqual(st.get_phase(0), st.POST_FLOOD_DRAIN)
        self.assertEqual(st.get_phase(5.99), st.POST_FLOOD_DRAIN)
        self.assertEqual(st.get_phase(6), st.NORMAL_TIDE)
        s, e = st.low_tide_windows()[0]
        self.assertEqual(st.get_phase((s + e) / 2.0), st.ABYSSAL_LOW_TIDE)
        self.assertEqual(st.get_phase(164), st.CONVERGENCE_WARNING)
        self.assertEqual(st.get_phase(175.7), st.CONVERGENCE_WARNING)
        self.assertEqual(st.get_phase(175.8), st.GREAT_SUBMERSION)
        self.assertEqual(st.get_phase(176), st.POST_FLOOD_DRAIN)
        self.assertEqual(st.get_phase(-0.1), st.GREAT_SUBMERSION)

    def test_every_phase_is_known(self):
        seen = set()
        h = 0.0
        while h < 176:
            seen.add(st.get_phase(h))
            h += 1.0 / 12.0
        self.assertEqual(seen, set(st.PHASES))

    def test_state_fields_and_metric(self):
        state = st.get_tide_state(17.0)
        for key in ("phase", "sea_level_m", "seabed_open", "hours_until_submersion", "description"):
            self.assertIn(key, state)
        self.assertEqual(state["sea_level_m"], -2.4)
        self.assertAlmostEqual(st.get_tide_state(0)["sea_level_m"], 3.1)

    def test_seabed_open_only_at_low_tide(self):
        self.assertFalse(st.is_seabed_open(2))
        self.assertFalse(st.is_seabed_open(30))
        self.assertFalse(st.is_seabed_open(160))
        s, e = st.low_tide_windows()[3]
        self.assertTrue(st.is_seabed_open(s))
        self.assertTrue(st.is_seabed_open(e - 0.01))
        self.assertFalse(st.is_seabed_open(e))


class TestPostFlood(unittest.TestCase):
    def test_spawns_for_each_island_and_alias(self):
        for key in ("ravenmoor", "blackavar", "emerald", "verdant_holm", "everrest", "southcape", "illium"):
            spawns = st.get_post_flood_spawns(key)
            self.assertTrue(spawns, key)
            kinds = {s["kind"] for s in spawns}
            self.assertIn("creature", kinds)
            self.assertIn("loot", kinds)
        self.assertEqual(st.get_post_flood_spawns("atlantis"), [])

    def test_spawn_copies_are_independent(self):
        a = st.get_post_flood_spawns("emerald")
        a[0]["name"] = "changed"
        self.assertNotEqual(st.get_post_flood_spawns("emerald")[0]["name"], "changed")


class TestSeabed(unittest.TestCase):
    def test_room_count(self):
        rooms = st.get_seabed_rooms()
        self.assertGreaterEqual(len(rooms), 10)
        self.assertLessEqual(len(rooms), 14)

    def test_exits_valid_and_connected(self):
        rooms = st.get_seabed_rooms()
        shores = set()
        for key, room in rooms.items():
            for dest in room["exits"].values():
                if dest.startswith("shore:"):
                    shores.add(dest.split(":", 1)[1])
                else:
                    self.assertIn(dest, rooms, (key, dest))
        self.assertEqual(shores, {"ravenmoor", "verdant_holm", "frostmere", "sunward_cape"})
        start = next(iter(rooms))
        seen = {start}
        stack = [start]
        while stack:
            cur = stack.pop()
            for dest in rooms[cur]["exits"].values():
                if not dest.startswith("shore:") and dest not in seen:
                    seen.add(dest)
                    stack.append(dest)
        self.assertEqual(seen, set(rooms))

    def test_features_present(self):
        feats = set()
        monsters = 0
        for room in st.get_seabed_rooms().values():
            feats.update(room["features"])
            monsters += len(room["monsters"])
            self.assertLess(room["seabed_depth_m"], 0)
        for f in ("kelp beds", "tide pools", "sunken loot cache", "low tide event"):
            self.assertIn(f, feats)
        self.assertGreaterEqual(monsters, 3)


class TestWarnings(unittest.TestCase):
    def test_warning_levels(self):
        s, e = st.low_tide_windows()[1]
        self.assertIsNone(st.check_tide_warning(s + 0.1)["warning_level"])
        self.assertEqual(st.check_tide_warning(e - 25.0 / 60)["warning_level"], 30)
        self.assertEqual(st.check_tide_warning(e - 8.0 / 60)["warning_level"], 10)
        self.assertEqual(st.check_tide_warning(e - 1.0 / 60)["warning_level"], 2)
        closed = st.check_tide_warning(e + 0.5)
        self.assertFalse(closed["seabed_open"])
        self.assertIsNone(closed["warning_level"])

    def test_tide_return_outcomes(self):
        swept = st.resolve_tide_return(80, 100, "emerald")
        self.assertEqual(swept["outcome"], "swept_ashore")
        self.assertEqual(swept["destination"], "verdant_holm")
        self.assertGreater(swept["damage"], 0)
        self.assertGreater(swept["hp_after"], 0)
        drowned = st.resolve_tide_return(15, 100)
        self.assertEqual(drowned["outcome"], "drowned")
        self.assertEqual(drowned["destination"], "hell")

    def test_forecast(self):
        text = st.format_tide_forecast(30)
        self.assertIn("LUNAR TIDE FORECAST", text)
        self.assertIn("Next Abyssal Low Tide", text)
        self.assertIn("Great Submersion in", text)
        self.assertIn(" m.", text)
        s, e = st.low_tide_windows()[0]
        self.assertIn("Exposed Seabed Crossing is open", st.format_tide_forecast(s + 0.5))


class TestZoneGate(unittest.TestCase):
    def test_gate(self):
        self.assertTrue(ne.can_enter_moon_crystal_zone(1, 0))
        self.assertTrue(ne.can_enter_moon_crystal_zone(15, 0))
        self.assertFalse(ne.can_enter_moon_crystal_zone(16, 0))
        self.assertFalse(ne.can_enter_moon_crystal_zone(10, 1))
        self.assertFalse(ne.can_enter_moon_crystal_zone(0, 0))

    def test_no_astral_weight(self):
        for path in FILES[:2]:
            with open(path, encoding="utf-8") as fh:
                self.assertNotIn("astral weight", fh.read().lower())

    def test_highbie_message_points_to_trade(self):
        res = ne.check_harvest_eligibility({"level": 40, "prestige": 2})
        self.assertFalse(res["eligible"])
        self.assertEqual(res["reason"], "zone_gate")
        self.assertIn("trade", res["message"].lower())


class TestHarvest(unittest.TestCase):
    def test_newbie_harvests(self):
        res = ne.harvest_moon_silt({"name": "Pip", "level": 5, "prestige": 0},
                                   "post_flood_tide_pool", "POST_FLOOD_DRAIN")
        self.assertTrue(res["success"])
        self.assertGreater(res["moon_silt"], 0)

    def test_wrong_tide(self):
        res = ne.harvest_moon_silt({"level": 5, "prestige": 0}, "seabed_shallow_flat", "NORMAL_TIDE")
        self.assertFalse(res["success"])
        self.assertEqual(res["reason"], "wrong_tide")
        ok = ne.harvest_moon_silt({"level": 5, "prestige": 0}, "low_tide_seabed_flat", "ABYSSAL_LOW_TIDE")
        self.assertTrue(ok["success"])

    def test_highbie_cannot_harvest(self):
        res = ne.harvest_moon_silt({"level": 16, "prestige": 0}, "post_flood_tide_pool", "POST_FLOOD_DRAIN")
        self.assertFalse(res["success"])
        self.assertEqual(res["moon_silt"], 0)

    def test_daily_cap(self):
        res = ne.harvest_moon_silt({"level": 5, "prestige": 0}, harvests_done=6)
        self.assertEqual(res["reason"], "picked_clean")

    def test_pearl_sometimes(self):
        pearls = sum(ne.harvest_moon_silt({"level": 5, "prestige": 0}, seed=s)["brine_pearls"] for s in range(8))
        self.assertGreater(pearls, 0)
        self.assertLess(pearls, 8)


class TestSinks(unittest.TestCase):
    def test_stabilize(self):
        res = ne.stabilize_living_gear(55, 3)
        self.assertEqual(res["durability_after"], 85)
        self.assertEqual(res["moon_silt_used"], 3)
        self.assertEqual(res["shatter_risk"], 0.0)
        capped = ne.stabilize_living_gear(95, 5)
        self.assertEqual(capped["durability_after"], 100)
        self.assertEqual(capped["moon_silt_used"], 1)
        self.assertEqual(capped["moon_silt_left"], 4)

    def test_ritual(self):
        self.assertEqual(ne.fuel_lunar_ritual(0)["potency"], 1.0)
        self.assertAlmostEqual(ne.fuel_lunar_ritual(4)["potency_bonus"], 0.2)
        self.assertAlmostEqual(ne.fuel_lunar_ritual(50)["potency_bonus"], 0.5)

    def test_ferry(self):
        res = ne.soften_ferry_penalty(3, 0.20)
        self.assertAlmostEqual(res["penalty_after"], 0.14)
        floor = ne.soften_ferry_penalty(20, 0.20)
        self.assertAlmostEqual(floor["penalty_after"], 0.08)

    def test_brand(self):
        self.assertFalse(ne.inscribe_sovereign_brand_reagent(2)["success"])
        ok = ne.inscribe_sovereign_brand_reagent(4)
        self.assertTrue(ok["success"])
        self.assertEqual(ok["brine_pearls_left"], 1)


class TestMarket(unittest.TestCase):
    def test_gold_trade(self):
        m = ne.new_market()
        post = ne.post_silt_offer(m, "Pip", 5, "gold", 50)
        self.assertTrue(post["success"])
        oid = post["offer"]["id"]
        self.assertEqual(len(ne.list_silt_market(m)), 1)
        poor = ne.fill_silt_offer(m, oid, "Veteran", gold_paid=10)
        self.assertFalse(poor["success"])
        buy = ne.fill_silt_offer(m, oid, "Veteran", gold_paid=60)
        self.assertTrue(buy["success"])
        self.assertEqual(buy["buyer_receives"], {"goods": "moon_silt", "qty": 5})
        self.assertEqual(buy["seller_receives"], {"kind": "gold", "amount": 50})
        self.assertEqual(buy["change"], 10)
        self.assertEqual(ne.list_silt_market(m), [])
        self.assertFalse(ne.fill_silt_offer(m, oid, "Other", gold_paid=60)["success"])

    def test_barter_and_cancel(self):
        m = ne.new_market()
        post = ne.post_silt_offer(m, "Pip", 2, "escort", payment_detail="escort to the seabed", goods="brine pearl")
        self.assertTrue(post["success"])
        oid = post["offer"]["id"]
        self.assertIn("escort", ne.format_silt_market(m))
        self.assertFalse(ne.cancel_silt_offer(m, oid, "Stranger")["success"])
        buy = ne.fill_silt_offer(m, oid, "Veteran")
        self.assertEqual(buy["seller_receives"]["kind"], "escort")
        post2 = ne.post_silt_offer(m, "Pip", 1, "starter_gear", payment_detail="a leather jerkin")
        cancel = ne.cancel_silt_offer(m, post2["offer"]["id"], "Pip")
        self.assertTrue(cancel["success"])
        self.assertEqual(cancel["returned"]["qty"], 1)

    def test_bad_offers(self):
        m = ne.new_market()
        self.assertFalse(ne.post_silt_offer(m, "Pip", 0)["success"])
        self.assertFalse(ne.post_silt_offer(m, "Pip", 3, "gold", 0)["success"])
        self.assertFalse(ne.post_silt_offer(m, "Pip", 3, "escort")["success"])
        self.assertFalse(ne.post_silt_offer(m, "Pip", 3, "gold", 5, goods="sword")["success"])
        own = ne.post_silt_offer(m, "Pip", 3, "gold", 5)
        self.assertFalse(ne.fill_silt_offer(m, own["offer"]["id"], "Pip", gold_paid=5)["success"])


class TestPartyBalance(unittest.TestCase):
    def test_mixed_party_active(self):
        res = ne.evaluate_party_balance([
            {"name": "Pip", "level": 12, "prestige": 0},
            {"name": "Old Guard", "level": 45, "prestige": 2},
        ])
        self.assertTrue(res["active"])
        self.assertAlmostEqual(res["shrine_favour_bonus"], 0.12)
        self.assertGreater(res["party_spell_bonus"], 0)
        self.assertGreater(res["harmony_bonus"], 0)
        self.assertTrue(res["anchor_boss_witness_seals"])
        self.assertIn("Pip", res["mentor_xp_share"])
        self.assertIn("Pip", res["survival_ward"])

    def test_prestige_veteran_counts(self):
        res = ne.evaluate_party_balance([
            {"name": "Pip", "level": 18, "prestige": 0},
            {"name": "Returned", "level": 9, "prestige": 1},
        ])
        self.assertTrue(res["active"])

    def test_inactive_parties(self):
        only_new = ne.evaluate_party_balance([{"name": "A", "level": 3, "prestige": 0}])
        self.assertFalse(only_new["active"])
        only_vet = ne.evaluate_party_balance([{"name": "B", "level": 50, "prestige": 0}])
        self.assertFalse(only_vet["active"])
        self.assertEqual(only_vet["shrine_favour_bonus"], 0.0)
        self.assertFalse(ne.evaluate_party_balance([])["active"])

    def test_witness_alias(self):
        res = ne.evaluate_witness_bonus([
            {"name": "Pip", "level": 20, "prestige": 0},
            {"name": "Vet", "level": 30, "prestige": 0},
        ])
        self.assertTrue(res["fresh_blood_witness"])


class TestStyle(unittest.TestCase):
    def test_no_long_dashes(self):
        for path in FILES:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn("\u2014", text, path)
            self.assertNotIn("\u2013", text, path)

    def test_no_crevice_trope(self):
        for path in FILES[:2]:
            with open(path, encoding="utf-8") as fh:
                text = fh.read().lower()
            self.assertNotIn("0.9 m", text)
            self.assertNotIn("crevice", text)


if __name__ == "__main__":
    unittest.main()
