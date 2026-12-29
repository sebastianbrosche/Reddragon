"""Wave 3 tests: telegraphed intents, tunnel positions, open-sky guard, and the 5 math fixes.

Run from the repo root:
    /workspace/reddragon/venv/bin/python game/world/tests/test_wave3_combat_and_fixes.py
"""

import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(GAME)
sys.path.insert(0, GAME)

from world import sensory_geometry as sg  # noqa: E402
from world import tactical_combat as tc  # noqa: E402
from world import darwinism as dw  # noqa: E402


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PX = load("pantheon_expanded", os.path.join(GAME, "world", "content_packs", "pantheon_expanded.py"))
AX = load("ascendancy_exiles", os.path.join(GAME, "world", "content_packs", "ascendancy_exiles.py"))


class TestTelegraphs(unittest.TestCase):
    def test_all_intents_have_prose(self):
        for it in ("SWEEP", "OVERHEAD_CRUSH", "ACID_SPIT", "CHARGE", "SHOCKWAVE"):
            text = tc.telegraph(it, "The Bog Tyrant")
            self.assertIn("The Bog Tyrant", text)
            self.assertGreater(len(text), 60)

    def test_aliases(self):
        self.assertEqual(tc.normalize_intent("acid spit"), "ACID_SPIT")
        self.assertEqual(tc.normalize_action("take cover"), "take_cover")

    def test_unknown_intent_rejected(self):
        with self.assertRaises(ValueError):
            tc.resolve_telegraphed_round("DANCE", "brace")


class TestCounters(unittest.TestCase):
    def test_brace_cuts_impact_55_and_stops_knockback(self):
        for it in ("SWEEP", "OVERHEAD_CRUSH", "CHARGE", "SHOCKWAVE"):
            r = tc.resolve_telegraphed_round(it, "brace")
            self.assertAlmostEqual(r.damage_multiplier, 0.45)
            self.assertFalse(r.knockback)
            self.assertEqual(r.outcome, "braced")

    def test_brace_does_not_stop_acid(self):
        r = tc.resolve_telegraphed_round("ACID_SPIT", "brace")
        self.assertEqual(r.damage_multiplier, 1.0)

    def test_duck_evades_sweep_and_spit(self):
        for it in ("SWEEP", "ACID_SPIT"):
            r = tc.resolve_telegraphed_round(it, "duck")
            self.assertEqual(r.damage, 0)
            self.assertTrue(r.evaded)

    def test_duck_vulnerable_to_shockwave(self):
        r = tc.resolve_telegraphed_round("SHOCKWAVE", "duck")
        self.assertGreater(r.damage_multiplier, 1.0)
        self.assertEqual(r.outcome, "vulnerable")
        self.assertIn("knocked_down", r.statuses)

    def test_shove_interrupts_charge_and_channel(self):
        for it in ("CHARGE", "ACID_SPIT", "SHOCKWAVE"):
            r = tc.resolve_telegraphed_round(it, "shove")
            self.assertTrue(r.interrupted)
            self.assertEqual(r.damage, 0)

    def test_shove_does_not_stop_sweep(self):
        r = tc.resolve_telegraphed_round("SWEEP", "shove")
        self.assertFalse(r.interrupted)
        self.assertEqual(r.damage_multiplier, 1.0)

    def test_shove_ally_out_of_danger(self):
        r = tc.resolve_telegraphed_round("SWEEP", "shove", shove_target="ally")
        self.assertTrue(r.ally_saved)
        self.assertLess(r.damage_multiplier, 1.0)

    def test_take_cover_negates_spit_with_pillars(self):
        r = tc.resolve_telegraphed_round("ACID_SPIT", "take_cover", {"features": ["pillars", "alcoves"]})
        self.assertEqual(r.damage, 0)
        self.assertEqual(r.outcome, "covered")

    def test_take_cover_without_cover_fails(self):
        r = tc.resolve_telegraphed_round("ACID_SPIT", "take_cover", {"features": []})
        self.assertEqual(r.outcome, "no_cover")
        self.assertGreater(r.damage, 0)

    def test_no_action_takes_full_hit_and_knockback(self):
        r = tc.resolve_telegraphed_round("CHARGE", None)
        self.assertEqual(r.damage_multiplier, 1.0)
        self.assertTrue(r.knockback)

    def test_custom_base_damage(self):
        r = tc.resolve_telegraphed_round("SWEEP", "brace", base_damage=100)
        self.assertEqual(r.damage, 45)

    def test_result_dict_and_text(self):
        d = tc.resolve_telegraphed_round("SWEEP", "duck").to_dict()
        self.assertTrue(d["text"])
        self.assertTrue(d["telegraph"])


class TestTunnelPositions(unittest.TestCase):
    def party(self):
        return tc.new_party(["Aria", "Bram", "Cass", "Dorn"], torch_bearer="Cass")

    def test_positions(self):
        p = self.party()
        self.assertEqual(tc.position_of(p, "Aria"), "front")
        self.assertEqual(tc.position_of(p, "Bram"), "middle")
        self.assertEqual(tc.position_of(p, "Dorn"), "rear")

    def test_set_position(self):
        p = self.party()
        tc.set_position(p, "Dorn", "front")
        self.assertEqual(tc.marching_order(p)[0], "Dorn")
        tc.set_position(p, "Dorn", "rear")
        self.assertEqual(tc.marching_order(p)[-1], "Dorn")
        tc.set_position(p, "Aria", "middle")
        self.assertEqual(tc.position_of(p, "Aria"), "middle")

    def test_bad_position(self):
        with self.assertRaises(ValueError):
            tc.set_position(self.party(), "Aria", "sky")

    def test_swap(self):
        p = self.party()
        tc.swap_positions(p, "Aria", "Dorn")
        self.assertEqual(tc.marching_order(p), ["Dorn", "Bram", "Cass", "Aria"])

    def test_pass_torch_forward_and_back_keeps_light(self):
        p = self.party()
        r = tc.pass_torch(p, "Aria")
        self.assertTrue(r["passed"])
        self.assertEqual(r["direction"], "forward")
        self.assertEqual(p["light"], "lit")
        r = tc.pass_torch(p, "Dorn")
        self.assertEqual(r["direction"], "back")
        self.assertEqual(p["torch"], "Dorn")
        self.assertEqual(p["light"], "lit")

    def test_pass_torch_wrong_giver(self):
        p = self.party()
        r = tc.pass_torch(p, "Aria", giver="Bram")
        self.assertFalse(r["passed"])
        self.assertEqual(p["torch"], "Cass")

    def test_narrow_passage_enforces_formation(self):
        v = tc.validate_tunnel_formation(self.party(), 1.2)
        self.assertTrue(v["formation_enforced"])
        self.assertTrue(v["valid"])
        self.assertEqual(v["positions"]["Aria"], "front")
        self.assertIn("strikes first", v["roles"]["Aria"])

    def test_wide_room_free_formation(self):
        v = tc.validate_tunnel_formation(self.party(), 6.0)
        self.assertFalse(v["formation_enforced"])
        self.assertTrue(v["valid"])

    def test_threshold_is_1_5_m(self):
        self.assertTrue(tc.is_tunnel_width(1.5))
        self.assertFalse(tc.is_tunnel_width(1.6))

    def test_targets_and_ambush(self):
        p = self.party()
        self.assertEqual(tc.tunnel_target(p, 1.2), "Aria")
        self.assertEqual(tc.tunnel_target(p, 1.2, "behind"), "Dorn")
        self.assertIsNone(tc.tunnel_target(p, 8.0))
        self.assertEqual(tc.strike_order(p, 1.2)[0], "Aria")

    def test_torch_bearer_must_be_member(self):
        with self.assertRaises(ValueError):
            tc.new_party(["Aria"], torch_bearer="Ghost")


class TestOpenSky(unittest.TestCase):
    def test_none_ceiling_allowed(self):
        room = sg.RoomGeometry(30.0, None, "open")
        self.assertTrue(room.open_sky)
        self.assertIsNone(room.to_tags()["ceiling_m"])

    def test_wide_arc_under_open_sky(self):
        room = sg.RoomGeometry(30.0, None, "open")
        r = sg.resolve_geometry(room, skill="whirlwind")
        self.assertFalse(r.blocked)
        self.assertEqual(r.damage_multiplier, 1.0)

    def test_narrow_open_sky_only_width_matters(self):
        room = sg.RoomGeometry(0.8, None, "open")
        r = sg.resolve_geometry(room, skill="cleave")
        self.assertTrue(r.blocked)

    def test_tags_explicit_none(self):
        g = sg.geometry_from_tags({"width_m": 20.0, "ceiling_m": None, "enclosure": "open"})
        self.assertIsNone(g.ceiling_m)
        sg.resolve_geometry(g, weapon="greatsword")

    def test_tags_missing_ceiling_uses_default(self):
        g = sg.geometry_from_tags({"width_m": 20.0})
        self.assertEqual(g.ceiling_m, sg.OPEN_PLAZA.ceiling_m)

    def test_zero_ceiling_still_rejected(self):
        with self.assertRaises(ValueError):
            sg.RoomGeometry(5.0, 0.0, "enclosed")

    def test_room_object_open_sky(self):
        class Db:
            width_m = 25.0
            ceiling_m = None
            enclosure = "open"
            sound_mask = None
            sight_mask = None
            open_sky = True

        class Room:
            db = Db()
            key = "Cliff Meadow"

        g = sg.geometry_from_room(Room())
        self.assertIsNotNone(g)
        self.assertIsNone(g.ceiling_m)
        sg.resolve_geometry(g, skill="blade dance")

    def test_existing_low_ceiling_still_blocks(self):
        r = sg.resolve_geometry(sg.COCKROACH_TUNNEL, skill="whirlwind")
        self.assertTrue(r.blocked)


class TestPrestigeUniqueLock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ok = False
        try:
            import django
            os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.conf.settings")
            sys.path.insert(0, GAME)
            import evennia
            django.setup()
            from world import prestige
            cls.P = prestige
            cls.ok = True
        except Exception as exc:  # pragma: no cover
            cls.err = exc

    def test_unique_blocked(self):
        if not self.ok:
            self.skipTest("evennia not initialised: %s" % self.err)
        for key in ("crown of the red dragon", "eye of the eclipsed sun"):
            self.assertFalse(self.P.legacy_allowed(key))
            self.assertIn("unique", self.P.legacy_block_reason(key))

    def test_quest_and_item_blocked(self):
        if not self.ok:
            self.skipTest("evennia not initialised")
        self.assertFalse(self.P.legacy_allowed("sunfire lance"))
        self.assertFalse(self.P.legacy_allowed("blink step"))

    def test_main_allowed(self):
        if not self.ok:
            self.skipTest("evennia not initialised")
        self.assertTrue(self.P.legacy_allowed("cleave"))
        self.assertIsNone(self.P.legacy_block_reason("fire wave"))

    def test_command_filters_eligibility(self):
        src = open(os.path.join(GAME, "commands", "prestige.py"), encoding="utf-8").read()
        self.assertIn("P.legacy_allowed(k)", src)
        self.assertIn("P.legacy_block_reason(key)", src)


class TestShareOfBelief(unittest.TestCase):
    def test_share_not_raw_counts(self):
        small = {"solarius": 2, "vexis": 1}
        inflated = {"solarius": 200, "vexis": 100}
        self.assertEqual(PX.god_power_tier("solarius", small)["tier"],
                         PX.god_power_tier("solarius", inflated)["tier"])

    def test_three_players_work(self):
        tiers = PX.all_god_power_tiers({"solarius": 2, "pippin": 1})
        self.assertEqual(tiers["solarius"]["tier"], "major")
        self.assertIn(tiers["pippin"]["tier"], ("rising", "small"))
        self.assertEqual(tiers["vexis"]["tier"], "starving")

    def test_bots_do_not_count_as_worshippers(self):
        recs = [{"god": "vexis", "name": "Ann"},
                {"god": "solarius", "name": "bot_1", "is_bot": True},
                {"god": "solarius", "name": "bot_2", "is_bot": True}]
        counts = PX.real_worshipper_counts(recs)
        self.assertEqual(counts.get("solarius", 0), 0)
        self.assertEqual(counts["vexis"], 1)

    def test_floor(self):
        shares = PX.belief_shares({"pippin": 1})
        self.assertAlmostEqual(shares["pippin"], round(1 / 3, 4))


class TestBotVotes(unittest.TestCase):
    def test_bots_zero_weight(self):
        votes = [{"voter": "bot_%d" % i, "choice": "jester", "is_bot": True} for i in range(50)]
        votes += [{"voter": "Ann", "choice": "warlord"}, {"voter": "Ben", "choice": "warlord"}]
        r = AX.tally_crown_votes(votes)
        self.assertEqual(r["winner"], "warlord")
        self.assertEqual(r["tally"]["jester"], 0.0)
        self.assertEqual(r["bot_votes_ignored"], 50)

    def test_only_bots_no_winner(self):
        r = AX.tally_crown_votes([{"voter": "swarm_3", "choice": "gossip"}])
        self.assertIsNone(r["winner"])
        self.assertEqual(r["total_weight"], 0.0)

    def test_agenda_votes(self):
        r = AX.tally_agenda_votes([("tithe", True), ("levy", False)])
        self.assertEqual(r["winner"], "levy")

    def test_pair_form(self):
        r = AX.tally_crown_votes([("butcher", False), ("gossip", True)])
        self.assertEqual(r["winner"], "butcher")


class TestDarwinism(unittest.TestCase):
    def test_starter_ward_exempt_by_level(self):
        resist, _, adapted = dw.record_adaptation({}, "slash", 1000.0, monster_level=3)
        self.assertFalse(adapted)
        self.assertEqual(resist, {})

    def test_starter_ward_flag(self):
        self.assertTrue(dw.is_starter_ward(monster_level=40, starter_ward=True))
        self.assertTrue(dw.is_starter_ward(monster_level=40, zone_max_level=5))
        self.assertFalse(dw.is_starter_ward(monster_level=6))

    def test_higher_levels_adapt(self):
        resist, _, adapted = dw.record_adaptation({}, "fire", 0.0, monster_level=12)
        self.assertTrue(adapted)
        self.assertEqual(resist["fire"], 0.5)
        resist, _, _ = dw.record_adaptation(resist, "fire", 1.0, monster_level=12)
        self.assertEqual(resist["fire"], 0.75)

    def test_starter_resistance_never_applies(self):
        self.assertEqual(dw.effective_resistance({"slash": 0.75}, "slash", 0.0, 10.0, monster_level=2), 0.0)

    def test_fade_after_two_hours(self):
        self.assertEqual(dw.DARWIN_FADE_SECONDS, 7200)
        self.assertEqual(dw.effective_resistance({"slash": 0.75}, "slash", 0.0, 7199.0, monster_level=12), 0.75)
        self.assertEqual(dw.effective_resistance({"slash": 0.75}, "slash", 0.0, 7200.0, monster_level=12), 0.0)

    def test_fade_slot(self):
        slot = {"darwin_resist": {"slash": 0.5}, "darwin_last_combat_at": 0.0}
        self.assertFalse(dw.fade_slot(slot, 100.0))
        self.assertTrue(dw.fade_slot(slot, 8000.0))
        self.assertEqual(slot["darwin_resist"], {})

    def test_wired_into_monsters_and_combat(self):
        m = open(os.path.join(GAME, "world", "monsters.py"), encoding="utf-8").read()
        c = open(os.path.join(GAME, "world", "combat.py"), encoding="utf-8").read()
        self.assertIn("darwinism.is_starter_ward", m)
        self.assertIn("darwinism.effective_resistance", c)


class TestBrandFairness(unittest.TestCase):
    def test_tax_cap(self):
        self.assertEqual(AX.capped_brand_tax(2.0), 1.5)
        self.assertEqual(AX.capped_brand_tax(1.5), 1.5)
        self.assertEqual(AX.capped_brand_tax(0.0), 0.0)

    def test_blood_feud_limited_and_expires(self):
        ps = AX.new_player_state("Ann")
        res = {"outcome": "blood_feud", "tax_multiplier": 2.0}
        lim = AX.limit_brand_debuff(res, ps, reboot_index=3, now=100.0)
        self.assertEqual(lim["tax_multiplier"], 1.5)
        self.assertFalse(lim["permanent"])
        self.assertEqual(lim["expires_after_reboot"], 5)
        ps["marks"].append("blood_feud")
        ps["blood_feuds"].append("jester")
        self.assertEqual(AX.expire_brand_debuffs(ps, reboot_index=4)["expired"], [])
        self.assertEqual(AX.expire_brand_debuffs(ps, reboot_index=5)["expired"], ["blood_feud"])
        self.assertEqual(ps["blood_feuds"], [])

    def test_time_expiry(self):
        ps = AX.new_player_state("Ann")
        AX.limit_brand_debuff({"outcome": "traitors_mark", "tax_multiplier": 1.5}, ps, 0, now=0.0)
        self.assertEqual(AX.expire_brand_debuffs(ps, 0, now=AX.BRAND_DEBUFF_SECONDS)["expired"], ["traitors_mark"])

    def test_cleanse(self):
        ps = AX.new_player_state("Ann")
        ps["marks"] = ["traitors_mark", "blood_feud"]
        ps["blood_feuds"] = ["jester"]
        r = AX.cleanse_sovereign_brand(ps)
        self.assertEqual(ps["marks"], [])
        self.assertEqual(ps["blood_feuds"], [])
        self.assertIn("blood_feud", r["cleansed_marks"])

    def test_royal_favor_untouched(self):
        lim = AX.limit_brand_debuff({"outcome": "royal_favor", "tax_multiplier": 0.0})
        self.assertEqual(lim["tax_multiplier"], 0.0)


class TestWeightOfTheCrown(unittest.TestCase):
    def test_rises_each_reign(self):
        w1 = AX.weight_of_the_crown(1)
        w2 = AX.weight_of_the_crown(2)
        w6 = AX.weight_of_the_crown(6)
        self.assertEqual(w1["upkeep_multiplier"], 1.0)
        self.assertGreater(w2["upkeep_multiplier"], w1["upkeep_multiplier"])
        self.assertGreater(w6["fracture_risk"], w2["fracture_risk"])
        self.assertLessEqual(w6["fracture_risk"], AX.CROWN_FRACTURE_MAX)
        self.assertTrue(AX.weight_of_the_crown(6)["cracked"])

    def test_bad_reigns(self):
        with self.assertRaises(AX.AscendancyError):
            AX.weight_of_the_crown(0)


class TestEmptyChair(unittest.TestCase):
    def test_under_24h_closed(self):
        s = AX.empty_chair_status(0.0, 23 * 3600)
        self.assertFalse(s["empty_chair"])

    def test_24h_opens(self):
        s = AX.empty_chair_status(0.0, 24 * 3600)
        self.assertTrue(s["empty_chair"])
        self.assertTrue(s["challenge_open"])

    def test_claim(self):
        self.assertTrue(AX.claim_empty_chair(0.0, 90000.0, "Ann")["claimed"])
        self.assertFalse(AX.claim_empty_chair(0.0, 100.0, "Ann")["claimed"])
        self.assertFalse(AX.claim_empty_chair(0.0, 90000.0, "bot_1", challenger_is_bot=True)["claimed"])


class TestNoDashes(unittest.TestCase):
    def test_no_em_or_en_dashes(self):
        files = [
            os.path.join(GAME, "world", "tactical_combat.py"),
            os.path.join(GAME, "world", "darwinism.py"),
            os.path.join(GAME, "world", "sensory_geometry.py"),
            os.path.join(GAME, "world", "prestige.py"),
            os.path.join(GAME, "commands", "prestige.py"),
            os.path.join(GAME, "world", "monsters.py"),
            os.path.join(GAME, "world", "combat.py"),
            os.path.join(GAME, "world", "content_packs", "pantheon_expanded.py"),
            os.path.join(GAME, "world", "content_packs", "ascendancy_exiles.py"),
            os.path.abspath(__file__),
        ]
        for f in files:
            src = open(f, encoding="utf-8").read()
            self.assertNotIn("\u2014", src, f)
            self.assertNotIn("\u2013", src, f)

    def test_no_repeated_narrow_space_trope(self):
        src = open(os.path.join(GAME, "world", "tactical_combat.py"), encoding="utf-8").read()
        self.assertNotIn("0.9 m", src)
        self.assertNotIn("crevice", src.lower())


if __name__ == "__main__":
    unittest.main(verbosity=1)
