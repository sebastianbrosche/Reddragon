"""Standalone tests for world.freestanding_guilds. Run from the game folder:

    ../venv/bin/python -m unittest discover -s ../tests -p 'test_freestanding_guilds.py' -v
"""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "game"))

from world import guilds as G  # noqa: E402
from world import freestanding_guilds as F  # noqa: E402

MODULE_PATH = os.path.join(HERE, "..", "game", "world", "freestanding_guilds.py")
DASHES = ("\u2012", "\u2013", "\u2014", "\u2015", "\u2212")


class DataShapeTests(unittest.TestCase):
    def test_four_guilds_present(self):
        self.assertEqual(F.FREESTANDING_GUILD_ORDER, [
            "Cartographers' Guild", "Travelers' Guild", "Navigators' Guild", "Order of the Trap Assassin"])
        self.assertEqual(set(F.FREESTANDING_GUILD_ORDER), set(F.FREESTANDING_GUILDS))

    def test_guild_fields_match_guilds_py(self):
        for name, spec in F.FREESTANDING_GUILDS.items():
            for field in ("order", "aliases", "role", "desc", "skills", "tree", "requirements", "compatible_guilds"):
                self.assertIn(field, spec, "%s missing %s" % (name, field))
            self.assertGreater(len(spec["desc"]), 300, name)
            for node in spec["tree"]:
                for field in ("tier", "name", "prereq", "grants"):
                    self.assertIn(field, node)
                for g in node["grants"]:
                    self.assertIn(g, spec["skills"], "%s tree grants unlisted skill %s" % (name, g))

    def test_every_skill_defined(self):
        for name, spec in F.FREESTANDING_GUILDS.items():
            for s in spec["skills"]:
                self.assertTrue(s in F.FREESTANDING_ABILITIES or s in G.ABILITIES, "%s: %s undefined" % (name, s))

    def test_every_tree_covers_guild_skills(self):
        for name, spec in F.FREESTANDING_GUILDS.items():
            granted = {g for node in spec["tree"] for g in node["grants"]}
            self.assertEqual(set(spec["skills"]), granted, name)

    def test_ability_fields(self):
        for key, ab in F.FREESTANDING_ABILITIES.items():
            for field in ("kind", "origin", "style", "cost", "power", "desc", "max_pct", "requires"):
                self.assertIn(field, ab, "%s missing %s" % (key, field))
            self.assertIn(ab["kind"], ("skill", "spell"))
            self.assertIn(ab["origin"], ("main", "quest", "item", "unique"))
            self.assertEqual(ab["max_pct"], 100)
            self.assertIn(ab["requires"]["guild"], F.FREESTANDING_GUILDS)
            self.assertIn(key, F.FREESTANDING_GUILDS[ab["requires"]["guild"]]["skills"])
            if ab["kind"] == "spell":
                self.assertGreater(ab["cost"], 0, key)

    def test_no_collision_with_existing_abilities(self):
        clash = set(F.FREESTANDING_ABILITIES) & set(G.ABILITIES)
        self.assertEqual(clash, set())

    def test_alpha_mirror_matches_guilds_py(self):
        live = {g: G.GUILDS[g]["order"] for g in G.PLAYABLE_GUILDS}
        self.assertEqual(F.ALPHA_GUILD_ORDERS, live)

    def test_no_dashes_in_module_or_test(self):
        for path in (MODULE_PATH, os.path.abspath(__file__)):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            for d in DASHES:
                self.assertNotIn(d, text, "%s contains %r" % (path, d))


class CompatibilityTests(unittest.TestCase):
    def test_cartographer_and_traveler_open_to_every_alpha_guild(self):
        for guild in ("Cartographers' Guild", "Travelers' Guild"):
            for alpha in G.PLAYABLE_GUILDS:
                ok, reason = F.can_join(guild, alpha, 30)
                self.assertTrue(ok, "%s / %s: %s" % (guild, alpha, reason))

    def test_level_requirements(self):
        self.assertFalse(F.can_join("cartographer", "Ironbound", 9)[0])
        self.assertTrue(F.can_join("cartographer", "Ironbound", 10)[0])
        self.assertFalse(F.can_join("traveler", "Nightblade", 19)[0])
        self.assertTrue(F.can_join("traveller", "Nightblade", 20)[0])

    def test_adventurer_cannot_join_freestanding(self):
        self.assertFalse(F.can_join("traveler", "Adventurer", 50)[0])
        self.assertFalse(F.can_join("cartographer", None, 50)[0])

    def test_navigator_casters_only(self):
        for alpha in ("Arcane Evoker", "Dawnweaver", "Cosmologist", "Grovekeeper", "Stormbinder",
                      "Aegisweaver", "Paladin", "Ossuary", "Inquisitor of Dusk", "Coven of Mind"):
            self.assertTrue(F.can_join("navigator", alpha, 10)[0], alpha)
        for alpha in ("Ironbound", "Ashen Fist", "Sylvan Warden", "Skinchanger", "Nightblade", "Gilded Troupe"):
            self.assertFalse(F.can_join("navigator", alpha, 30)[0], alpha)
        self.assertTrue(F.can_join("navigator", "mage", 10)[0])
        self.assertTrue(F.can_join("navigator", "cleric", 10)[0])
        self.assertTrue(F.can_join("navigator", "druid", 10)[0])
        self.assertEqual(set(F.CASTER_TRADITIONS.values()), {"Mage", "Cleric", "Cosmologist", "Druid"})

    def test_one_freestanding_guild_at_a_time(self):
        self.assertFalse(F.can_join("traveler", "Ironbound", 30, current_freestanding="Cartographers' Guild")[0])
        self.assertFalse(F.can_join("cartographer", "Ironbound", 30, current_freestanding="cartographer")[0])

    def test_trap_assassin_is_shadows_guild(self):
        spec = F.FREESTANDING_GUILDS["Order of the Trap Assassin"]
        self.assertEqual(spec["order"], "Order of Shadows")
        self.assertFalse(spec["freestanding"])

    def test_training_gates(self):
        self.assertTrue(F.can_train("blade_sentinel", "trap assassin", 1)[0])
        self.assertFalse(F.can_train("death_sentry", "trap assassin", 20)[0])
        self.assertTrue(F.can_train("death sentry", "Order of the Trap Assassin", 25)[0])
        self.assertFalse(F.can_train("campfire", "Cartographers' Guild", 20)[0])
        self.assertFalse(F.can_train("campfire", "Travelers' Guild", 5, mastery_pct=100)[0])
        self.assertEqual(F.resolve_ability("cloak_of_shadows"), "cloak of shadows")
        self.assertEqual(F.resolve_ability("wake_of_fire"), "wake of fire")


class TravelerTests(unittest.TestCase):
    def test_campfire_speeds_party_recovery(self):
        self.assertEqual(F.campfire_recovery_multiplier(0, near_fire=False), 1.0)
        self.assertGreater(F.campfire_recovery_multiplier(0), 1.0)
        self.assertGreater(F.campfire_recovery_multiplier(100), F.campfire_recovery_multiplier(0))
        res = F.campfire_party_recovery(["a", "b", "c"], 10, 6, mastery_pct=100)
        self.assertEqual(set(res), {"a", "b", "c"})
        for hp, sp in res.values():
            self.assertEqual((hp, sp), (20, 12))

    def test_campfire_needs_wood(self):
        self.assertIn("error", F.campfire_party_recovery(["a"], 10, 6, wood=0))

    def test_cook_and_rations(self):
        meal = F.cook("fish", mastery_pct=100)
        self.assertGreater(meal["hp"], F.cook("fish", mastery_pct=0)["hp"])
        self.assertIn("error", F.cook("fish", has_fire=False))
        self.assertIn("error", F.cook("boot"))
        r = F.trail_rations(meal, mastery_pct=60)
        self.assertEqual(r["portions"], 3)
        self.assertLess(r["hp"], meal["hp"])

    def test_weather_endurance(self):
        self.assertEqual(F.weather_penalty_multiplier(0, "clear"), 0.0)
        self.assertLess(F.weather_penalty_multiplier(100, "storm"), F.weather_penalty_multiplier(0, "storm"))


class CartographerTests(unittest.TestCase):
    def test_secret_doors_and_counter_navigation(self):
        self.assertGreater(F.secret_door_chance(100), F.secret_door_chance(0))
        self.assertGreater(F.counter_navigate_chance(80, "fog", has_chart=True), F.counter_navigate_chance(0, "fog"))
        self.assertLessEqual(F.counter_navigate_chance(100, "darkness", has_chart=True), 0.98)

    def test_scout_warning(self):
        self.assertIn("does not come back", F.scout_report("pigeon", returns=False))

    def test_map_value_and_copies(self):
        partial = F.make_chart("Sea Caves", 4, 10)
        full = F.make_chart("Sea Caves", 10, 10)
        island = F.make_chart("Holm of Gulls", 10, 10, island=True)
        self.assertLess(F.map_value(partial), F.map_value(full))
        self.assertLess(F.map_value(full), F.map_value(island))
        self.assertLess(F.map_value(full, current_reboot=2), F.map_value(full, current_reboot=1))
        c = F.copy_map(full)
        self.assertEqual(full["copies"], 1)
        self.assertEqual(c["rooms_charted"], 10)


class NavigatorTests(unittest.TestCase):
    def test_beacon_lifetime(self):
        b = F.place_beacon("Mira", "Harbor Steps", now=10)
        self.assertTrue(F.beacon_active(b, 10 + F.BEACON_LIFETIME_TICKS - 1))
        self.assertFalse(F.beacon_active(b, 10 + F.BEACON_LIFETIME_TICKS))

    def test_portal_and_summon(self):
        self.assertTrue(F.portal_allowed("Illium", "Misty Holm")[0])
        self.assertFalse(F.portal_allowed("Illium", "Illium")[0])
        self.assertFalse(F.portal_allowed("Illium", "Misty Holm", mastery_pct=20, storm=True)[0])
        self.assertTrue(F.portal_allowed("Illium", "Misty Holm", mastery_pct=20, storm=True, rift_read=True)[0])
        self.assertTrue(F.summon_allowed("Mira", "Tomas")[0])
        self.assertFalse(F.summon_allowed("Mira", "Tomas", target_willing=False)[0])
        self.assertFalse(F.summon_allowed("Mira", "Stranger", same_party=False)[0])


class TrapAssassinTests(unittest.TestCase):
    OPEN = {"width_m": 12.0, "ceiling_m": 20.0, "enclosure": "open"}
    TUNNEL = {"width_m": 0.9, "ceiling_m": 1.8, "enclosure": "confined"}

    def test_requested_traps_exist(self):
        for k in ("blade_sentinel", "wake_of_fire", "lightning_sentry", "death_sentry",
                  "cloak_of_shadows", "burst_of_speed"):
            self.assertIn(F.resolve_ability(k), F.FREESTANDING_ABILITIES)

    def test_narrow_tunnels_are_devastating(self):
        self.assertEqual(F.trap_geometry_multiplier(self.OPEN), 1.0)
        self.assertEqual(F.trap_geometry_multiplier(None), 1.0)
        self.assertGreaterEqual(F.trap_geometry_multiplier(self.TUNNEL), 1.9)
        for trap in ("blade sentinel", "wake of fire", "lightning sentry"):
            self.assertGreater(F.trap_damage(trap, self.TUNNEL), F.trap_damage(trap, self.OPEN) * 1.5, trap)

    def test_room_trap_cap(self):
        self.assertTrue(F.can_place_trap(self.OPEN, ["a", "b"])[0])
        self.assertFalse(F.can_place_trap(self.OPEN, ["a", "b", "c"])[0])
        self.assertEqual(F.trap_limit_for_room(self.TUNNEL), 2)
        self.assertFalse(F.can_place_trap(self.TUNNEL, ["a", "b"])[0])

    def test_death_sentry_needs_corpses(self):
        self.assertEqual(F.trap_damage("death sentry", self.OPEN, corpses=0), 0)
        one = F.trap_damage("death sentry", self.OPEN, corpses=1)
        three = F.trap_damage("death sentry", self.OPEN, corpses=3)
        self.assertGreater(one, 0)
        self.assertEqual(three, one * 3)
        self.assertEqual(F.trap_damage("death sentry", self.OPEN, corpses=9), three)

    def test_mastery_scales_damage(self):
        self.assertGreater(F.trap_damage("blade sentinel", self.OPEN, mastery_pct=100),
                           F.trap_damage("blade sentinel", self.OPEN, mastery_pct=0))

    def test_remote_trigger_rules(self):
        self.assertTrue(F.remote_trigger_allowed(linked_wire=True)[0])
        self.assertTrue(F.remote_trigger_allowed(scout_ping=True)[0])
        self.assertTrue(F.remote_trigger_allowed(line_of_sight=True, projectile=True)[0])
        self.assertFalse(F.remote_trigger_allowed(line_of_sight=True)[0])
        self.assertFalse(F.remote_trigger_allowed(projectile=True)[0])

    def test_cloak_and_burst(self):
        c = F.cloak_of_shadows("fog", 100)
        self.assertTrue(c["masked_room"])
        self.assertFalse(c["assassin_blinded"])
        self.assertLess(c["enemy_sight_radius"], F.cloak_of_shadows("fog", 0)["enemy_sight_radius"] + 1)
        b = F.burst_of_speed(100)
        self.assertGreater(b["move_speed"], 1.0)
        self.assertGreater(b["trap_lay_speed"], F.burst_of_speed(0)["trap_lay_speed"])


class ViewTests(unittest.TestCase):
    def test_views_render(self):
        roster = F.freestanding_roster_text()
        for g in F.FREESTANDING_GUILD_ORDER:
            self.assertIn(g, roster)
            detail = F.freestanding_detail_text(g)
            self.assertIn("Guild Progression Tree:", detail)
        self.assertIsNone(F.freestanding_detail_text("bakers"))


if __name__ == "__main__":
    unittest.main()
