import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
WORLD = os.path.dirname(HERE)
GAME = os.path.dirname(WORLD)
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world import island_ferries as F  # noqa: E402
from world import core_scales_and_artifacts as CS  # noqa: E402

MODULE_PATH = os.path.join(WORLD, "island_ferries.py")
TEST_PATH = os.path.abspath(__file__)
AREAS = os.path.join(WORLD, "areas")


def _area_sources():
    texts = []
    for root, _dirs, files in os.walk(AREAS):
        for name in files:
            if name.endswith(".py"):
                with open(os.path.join(root, name), encoding="utf-8") as fh:
                    texts.append(fh.read())
    return "\n".join(texts)


class FerryDockTests(unittest.TestCase):
    def test_named_islands_have_docks(self):
        islands = {d["island"] for d in F.FERRY_DOCKS.values()}
        for island in ("valenholm", "verdant_holm", "ravenmoor", "sunward_cape",
                       "north_twin_holm", "frostmere"):
            self.assertIn(island, islands)

    def test_lodestone_dock_rooms_match(self):
        by_island = {d["island"]: d for d in F.FERRY_DOCKS.values()}
        for island, info in CS.ISLAND_DOCKS.items():
            self.assertIn(island, by_island)
            self.assertEqual(by_island[island]["lodestone_dock_room"], info["dock_room"])

    def test_landing_rooms_exist_in_area_packs(self):
        src = _area_sources()
        for dock in F.FERRY_DOCKS.values():
            key = dock["area_room_key"]
            self.assertTrue(('"%s"' % key) in src or ("'%s'" % key) in src,
                            "missing area room %s" % key)
            self.assertEqual(dock["landing_room"], "%s:%s" % (dock["area_pack"], key))

    def test_central_square_room_is_real(self):
        hits = []
        for root, _dirs, files in os.walk(WORLD):
            for name in files:
                if name.endswith(".py") and name != "island_ferries.py":
                    with open(os.path.join(root, name), encoding="utf-8") as fh:
                        if F.CENTRAL_SQUARE_ROOM_KEY in fh.read():
                            hits.append(name)
        self.assertTrue(hits)


class FerryRouteTests(unittest.TestCase):
    def test_route_fields(self):
        required = ("origin_dock", "destination_dock", "destination_room_key", "fare_copper",
                    "crossing_seconds", "captain_name", "vessel_name", "prose")
        for rid, route in F.FERRY_ROUTES.items():
            for field in required:
                self.assertIn(field, route, "%s lacks %s" % (rid, field))
            self.assertIn(route["origin_dock"], F.FERRY_DOCKS)
            self.assertIn(route["destination_dock"], F.FERRY_DOCKS)
            self.assertGreater(route["fare_copper"], 0)
            self.assertGreater(route["crossing_seconds"], 0)
            self.assertTrue(route["prose"].strip())
            self.assertEqual(route["destination_room_key"],
                             F.FERRY_DOCKS[route["destination_dock"]]["landing_room"])

    def test_every_island_dock_has_two_way_valenholm_route(self):
        for dock in F.FERRY_DOCKS:
            if dock == F.VALENHOLM_DOCK:
                continue
            self.assertIsNotNone(F.find_route(F.VALENHOLM_DOCK, dock), dock)
            self.assertIsNotNone(F.find_route(dock, F.VALENHOLM_DOCK), dock)

    def test_full_connectivity(self):
        report = F.verify_ferry_connectivity()
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["dock_count"], len(F.FERRY_DOCKS))

    def test_departures_from_valenholm_reach_every_island(self):
        deps = F.get_ferry_departures("Valenholm Docks", level=10)
        dests = {d["destination_dock"] for d in deps}
        self.assertEqual(dests, set(F.FERRY_DOCKS) - {F.VALENHOLM_DOCK})

    def test_newbie_departures_are_free(self):
        for level in (1, 3, 5):
            for dock in F.FERRY_DOCKS:
                for dep in F.get_ferry_departures(dock, level=level):
                    self.assertEqual(dep["fare_due_copper"], 0)
        for dep in F.get_ferry_departures(F.VALENHOLM_DOCK, level=6):
            self.assertGreater(dep["fare_due_copper"], 0)

    def test_board_round_trip_for_every_island(self):
        for dock in F.FERRY_DOCKS:
            if dock == F.VALENHOLM_DOCK:
                continue
            traveller = {"dock": F.VALENHOLM_DOCK, "level": 12, "copper": 1000}
            out = F.board_ferry(traveller, dock)
            self.assertTrue(out["ok"], out)
            self.assertEqual(traveller["dock"], dock)
            self.assertEqual(traveller["location"], F.FERRY_DOCKS[dock]["landing_room"])
            self.assertEqual(traveller["copper"], 1000 - out["fare_paid_copper"])
            back = F.board_ferry(traveller, "valenholm")
            self.assertTrue(back["ok"], back)
            self.assertEqual(traveller["dock"], F.VALENHOLM_DOCK)

    def test_newbie_boards_free(self):
        traveller = {"dock": F.VALENHOLM_DOCK, "level": 5, "copper": 0}
        res = F.board_ferry(traveller, "frostmere")
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["fare_paid_copper"], 0)
        self.assertEqual(traveller["copper"], 0)

    def test_board_refusals(self):
        poor = {"dock": F.VALENHOLM_DOCK, "level": 20, "copper": 1}
        res = F.board_ferry(poor, "ravenmoor")
        self.assertFalse(res["ok"])
        self.assertEqual(res["reason"], "not_enough_copper")
        self.assertEqual(poor["copper"], 1)
        same = F.board_ferry({"dock": F.VALENHOLM_DOCK, "level": 3}, F.VALENHOLM_DOCK)
        self.assertEqual(same["reason"], "same_dock")
        unknown = F.board_ferry({"dock": F.VALENHOLM_DOCK, "level": 3}, "moon")
        self.assertEqual(unknown["reason"], "unknown_destination")
        lost = F.board_ferry({"level": 3}, "ravenmoor")
        self.assertEqual(lost["reason"], "not_at_dock")
        hop = F.board_ferry({"dock": "ravenmoor_dock", "level": 3}, "frostmere")
        self.assertEqual(hop["reason"], "no_direct_route")


class GuildPlazaTests(unittest.TestCase):
    def test_all_guild_masters_at_central_square(self):
        masters = F.list_central_square_masters()
        present = {m["guild"] for m in masters}
        for slug in F.ALPHA_GUILD_SLUGS + F.SIDE_GUILD_SLUGS:
            self.assertIn(slug, present)
        self.assertEqual(len(F.ALPHA_GUILD_SLUGS), 14)
        for m in masters:
            self.assertEqual(m["room_key"], F.CENTRAL_SQUARE_ROOM_KEY)
            self.assertEqual(m["room_name"], "Valenholm Central Square")
            self.assertTrue(m["master_name"])

    def test_guild_masters_match_wildchild_tree(self):
        from world import wildchild_guild_tree as W
        classic = {g["name"] for g in W.WILDCHILD_GUILDS.values()}
        for slug in F.ALPHA_GUILD_SLUGS:
            self.assertIn(F.CENTRAL_SQUARE_GUILD_MASTERS[slug]["guild_name"], classic)

    def _train_to(self, guild, skill, start, target):
        player = {"level": 20, "copper": 100000, "skills": {skill: start}}
        return player, F.train_at_guild_master(player, guild, skill, target - start)

    def test_navigation_60_unlock(self):
        player, res = self._train_to("navigator", "navigation", 55, 60)
        self.assertTrue(res["ok"], res)
        self.assertEqual(len(res["announcements"]), 1)
        ann = res["announcements"][0]
        self.assertEqual(ann["unlock"], "chalk_sigil_lodestone_anchor")
        self.assertIn("Congratulations", ann["message"])
        self.assertIn("chalk", ann["message"])
        self.assertIn("lodestone", ann["message"])
        self.assertIn("chalk_sigil_lodestone_anchor", player["unlocks"])

    def test_alchemy_50_unlock(self):
        _p, res = self._train_to("alchemist", "alchemy", 45, 52)
        self.assertEqual([a["unlock"] for a in res["announcements"]], ["undead_bomb_grafting"])

    def test_trap_assassin_60_unlock(self):
        _p, res = self._train_to("Order of the Trap Assassin", "trap making", 50, 60)
        self.assertEqual([a["unlock"] for a in res["announcements"]], ["corrupted_trap_lodestone"])

    def test_lava_mage_70_unlock(self):
        _p, res = self._train_to("lava mage", "mastery of lava", 65, 70)
        self.assertEqual([a["unlock"] for a in res["announcements"]], ["reboot_bound_volcanic_armor"])
        self.assertIn("reboot", res["announcements"][0]["message"])

    def test_no_unlock_below_or_after_threshold(self):
        _p, res = self._train_to("navigator", "navigation", 40, 59)
        self.assertEqual(res["announcements"], [])
        _p, res = self._train_to("navigator", "navigation", 60, 70)
        self.assertEqual(res["announcements"], [])

    def test_training_refusals_and_cost(self):
        newbie = {"level": 2, "copper": 0, "skills": {}}
        res = F.train_at_guild_master(newbie, "warrior", "parry", 5)
        self.assertTrue(res["ok"])
        self.assertEqual(res["cost_copper"], 0)
        wrong = F.train_at_guild_master(newbie, "warrior", "alchemy", 5)
        self.assertEqual(wrong["reason"], "skill_not_taught")
        unknown = F.train_at_guild_master(newbie, "basket weaver", "parry", 5)
        self.assertEqual(unknown["reason"], "unknown_guild")
        broke = {"level": 30, "copper": 0, "skills": {}}
        res = F.train_at_guild_master(broke, "warrior", "parry", 5)
        self.assertEqual(res["reason"], "not_enough_copper")
        maxed = {"level": 30, "copper": 100, "skills": {"parry": 100}}
        self.assertEqual(F.train_at_guild_master(maxed, "warrior", "parry")["reason"], "already_maxed")


class GuildServiceTests(unittest.TestCase):
    def test_npc_fallback_costs_more_than_player(self):
        for service, svc in F.GUILD_MASTER_SERVICES.items():
            if not svc["npc_fallback"]:
                continue
            npc = F.request_guild_master_service(service, "npc")
            player = F.request_guild_master_service(service, "player")
            self.assertTrue(npc["allowed"], service)
            self.assertTrue(player["allowed"], service)
            self.assertGreater(npc["cost_copper"], player["cost_copper"], service)

    def test_repair_identify_temper_available_from_npc(self):
        for service in ("repair", "identify", "temper"):
            res = F.request_guild_master_service(service)
            self.assertTrue(res["ok"], service)

    def test_reincarnate_and_reborn_refuse_npc(self):
        for service in ("reincarnate", "reborn", "healer_reincarnate"):
            res = F.request_guild_master_service(service, "npc")
            self.assertFalse(res["allowed"])
            self.assertEqual(res["reason"], "live_healer_required")
            live = F.request_guild_master_service(service, "player")
            self.assertTrue(live["allowed"])

    def test_friend_service_free_and_payment(self):
        free = F.request_guild_master_service("repair", "player", friend=True)
        self.assertEqual(free["cost_copper"], 0)
        buyer = {"copper": 5000}
        res = F.request_guild_master_service("blacksmith_repair", "npc", player=buyer)
        self.assertTrue(res["ok"])
        self.assertEqual(buyer["copper"], 5000 - res["cost_copper"])
        broke = {"copper": 10}
        res = F.request_guild_master_service("temper", "npc", player=broke)
        self.assertFalse(res["ok"])
        self.assertEqual(broke["copper"], 10)
        self.assertEqual(F.request_guild_master_service("teleport")["reason"], "unknown_service")


class StyleLockTests(unittest.TestCase):
    def test_no_banned_characters_or_words(self):
        for path in (MODULE_PATH, TEST_PATH):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn("\u2014", text, path)
            self.assertNotIn("\u2013", text, path)
            self.assertIsNone(re.search("Ill" + "ium", text), path)
            self.assertIsNone(re.search("0\\.9" + " m\\b", text), path)
        for route in F.FERRY_ROUTES.values():
            self.assertNotRegex(route["prose"], "Ill" + "ium")


if __name__ == "__main__":
    unittest.main()
