"""Tests for the HOLM Hell death realm (world/areas/hell.py)."""

import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world.areas import hell  # noqa: E402

HELL_FILE = os.path.join(GAME, "world", "areas", "hell.py")


def soul(**kw):
    base = {"level": 10, "xp": 5000, "max_hp": 200, "hp": 0, "max_sp": 80, "sp": 0,
            "location": "vh_fen", "race": "human", "inventory": ["iron sword", "leather cloak"],
            "prestige_rank": 2, "prestige_legacies": ["cleave"], "task_points": 17,
            "wishes": {"lesser": 1}, "moon_silt": 0}
    base.update(kw)
    return base


class FakeDb:
    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)


class FakeChar:
    """Minimal stand-in for an Evennia character with attributes on .db."""

    def __init__(self, **kw):
        self.db = FakeDb(**kw)


class PackTests(unittest.TestCase):
    def test_validate_clean(self):
        self.assertEqual(hell.validate(), [])

    def test_room_count_and_hidden(self):
        self.assertTrue(14 <= len(hell.ROOMS) <= 24)
        hidden = hell.hidden_rooms()
        self.assertEqual(len(hidden), 2)
        for r in hidden:
            self.assertEqual(r["task_points_on_discovery"], 5)
            self.assertEqual(r["discovery_source"], "hidden_room")
            self.assertTrue(r["hidden_hint"])

    def test_named_rooms_present(self):
        titles = " | ".join(r["title"] for r in hell.ROOMS)
        for name in ("HELL", "Hall of Resurrection", "Hall of Reincarnation",
                     "Docks of the River Acheron", "Edge of Life", "Tunnel of Flame", "Ember Causeway", "Vault of Unpaid Oaths",
                     "Bridge of Ash", "Sunken Reliquary", "Ferryman's Pier",
                     "Pit of Quiet Regret", "Cleric's Cloister", "Loom of Second Skins"):
            self.assertIn(name, titles)

    def test_hub_directions(self):
        hub = hell.rooms_by_id()["hell_hub"]["exits"]
        self.assertEqual(hub["east"], "hell_resurrection")
        self.assertEqual(hub["west"], "hell_reincarnate")
        self.assertEqual(hub["south"], "hell_ferry")

    def test_exits_bidirectional_and_known(self):
        rooms = hell.rooms_by_id()
        for r in hell.ROOMS:
            for d, dest in r["exits"].items():
                self.assertIn(dest, rooms, "%s %s" % (r["id"], d))
                self.assertEqual(rooms[dest]["exits"].get(hell.OPPOSITE[d]), r["id"])

    def test_all_rooms_reachable(self):
        rooms = hell.rooms_by_id()
        seen, stack = set(), ["hell_hub", "hell_edge_of_life"]
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(rooms[cur]["exits"].values())
        self.assertEqual(seen, set(rooms))

    def test_room_schema(self):
        for r in hell.ROOMS:
            for field in ("id", "key", "title", "desc", "exits", "width_m", "ceiling_m",
                          "enclosure", "sound_mask", "sight_mask", "monsters", "zone",
                          "island", "terrain", "ambient", "hidden", "source_map", "log_slot"):
                self.assertIn(field, r, "%s missing %s" % (r["id"], field))
            self.assertGreater(r["width_m"], 0)
            self.assertEqual(r["log_slot"], "hell/%s" % r["id"])

    def test_npcs_quests_guardians(self):
        self.assertTrue(3 <= len(hell.NPCS) <= 5)
        names = [n["short"] for n in hell.NPCS]
        for n in ("Soul-Mender", "Loom-Keeper", "Charon"):
            self.assertIn(n, names + [a for m in hell.NPCS for a in m['aliases']] + [m['short'] for m in hell.NPCS])
        self.assertEqual(len(hell.QUESTS), 2)
        self.assertGreaterEqual(len(hell.GUARDIANS), 3)
        rooms = hell.rooms_by_id()
        for m in hell.MONSTERS:
            self.assertIn(m["id"], rooms[m["room"]]["monsters"])

    def test_no_sea_theme(self):
        text = " ".join(r["title"] + " " + r["desc"] for r in hell.ROOMS).lower()
        for word in ("pirate", "ocean", "sailor"):
            self.assertNotIn(word, text)

    def test_loader_accepts_pack(self):
        try:
            from world.areas import loader
        except Exception:
            self.skipTest("loader not importable")
        norm = getattr(loader, "normalize_pack", None)
        if norm is None:
            self.skipTest("no normalize_pack")
        pack = norm(hell.AREA)
        self.assertEqual(len(pack["rooms"]), len(hell.ROOMS))


class TextRulesTests(unittest.TestCase):
    def test_no_dashes_or_imperial_units(self):
        for path in (HELL_FILE, os.path.abspath(__file__)):
            with open(path, encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn(chr(0x2014), text, path)
            self.assertNotIn(chr(0x2013), text, path)
            self.assertIsNone(re.search(r"\b\d+(\.\d+)?\s*(feet|foot|ft|inch|inches|yards?|miles?)\b", text, re.I), path)

    def test_no_live_site(self):
        with open(HELL_FILE, encoding="utf-8") as f:
            self.assertNotIn("islandsofmyth.org", f.read())


class DeathLoopTests(unittest.TestCase):
    def test_enter_hell(self):
        s = soul()
        res = hell.enter_hell(s, killer="bog basilisk")
        self.assertTrue(res["ok"])
        self.assertTrue(s["in_hell"])
        self.assertTrue(s["dead"])
        self.assertEqual(s["location"], "hell_hub")
        self.assertEqual(s["death_site"], "vh_fen")
        self.assertEqual(s["deaths"], 1)
        self.assertEqual(s["inventory"], ["iron sword", "leather cloak"])
        self.assertEqual(len(res["options"]["options"]), 3)

    def test_enter_hell_uses_location_when_no_site(self):
        s = soul(location="fm_peak")
        hell.enter_hell(s)
        self.assertEqual(s["death_site"], "fm_peak")

    def test_resurrect(self):
        s = soul()
        hell.enter_hell(s)
        res = hell.resurrect_soul(s)
        self.assertTrue(res["ok"])
        # level 10 needs 100 * 100 = 10000 xp, 5 percent is 500
        self.assertEqual(res["xp_lost"], 500)
        self.assertEqual(s["xp"], 4500)
        self.assertEqual(s["level"], 10)
        self.assertEqual(s["location"], hell.RETURN_ROOM)
        self.assertIn("valenholm", s["location"])
        self.assertFalse(s["in_hell"])
        self.assertFalse(s["dead"])
        self.assertEqual(s["hp"], 200)
        self.assertTrue(res["gear_intact"])
        self.assertEqual(s["inventory"], ["iron sword", "leather cloak"])

    def test_resurrect_never_delevels(self):
        s = soul(xp=120)
        hell.enter_hell(s)
        res = hell.resurrect_soul(s)
        self.assertEqual(res["xp_planned"], 500)
        self.assertEqual(res["xp_lost"], 120)
        self.assertEqual(s["xp"], 0)
        self.assertEqual(s["level"], 10)

    def test_resurrect_requires_hell(self):
        s = soul()
        res = hell.resurrect_soul(s)
        self.assertFalse(res["ok"])
        self.assertEqual(s["xp"], 5000)

    def test_reincarnate_new_race(self):
        s = soul()
        hell.enter_hell(s)
        res = hell.reincarnate_soul(s, "Dwarf")
        self.assertTrue(res["ok"], res)
        self.assertEqual(s["race"], "dwarf")
        self.assertEqual(res["old_race"], "human")
        self.assertEqual(res["xp_lost"], 1000)  # 10 percent of 10000
        self.assertEqual(s["xp"], 4000)
        self.assertEqual(s["location"], hell.RETURN_ROOM)
        self.assertEqual(s["prestige_rank"], 2)
        self.assertEqual(s["prestige_legacies"], ["cleave"])
        self.assertEqual(s["task_points"], 17)
        self.assertEqual(s["wishes"], {"lesser": 1})
        self.assertEqual(s["inventory"], ["iron sword", "leather cloak"])
        self.assertEqual(s["reincarnations"], 1)

    def test_reincarnate_fresh_vessel(self):
        s = soul()
        hell.enter_hell(s)
        res = hell.reincarnate_soul(s)
        self.assertTrue(res["ok"])
        self.assertTrue(res["fresh_vessel"])
        self.assertEqual(s["race"], "human")

    def test_reincarnate_preserves_legacy_items(self):
        legacy = {"id": "antique_blade", "legacy": True}
        s = soul(inventory=[legacy, "rope"])
        hell.enter_hell(s)
        res = hell.reincarnate_soul(s, "elf")
        self.assertIn(legacy, res["preserved"]["legacy_items"])
        self.assertIn(legacy, s["inventory"])

    def test_reincarnate_invalid_race(self):
        s = soul()
        hell.enter_hell(s)
        res = hell.reincarnate_soul(s, "space marine")
        self.assertFalse(res["ok"])
        self.assertTrue(s["in_hell"])
        self.assertEqual(s["xp"], 5000)
        self.assertEqual(s["race"], "human")

    def test_reincarnate_quest_race_locked_then_unlocked(self):
        s = soul()
        hell.enter_hell(s)
        res = hell.reincarnate_soul(s, "gnoll")
        self.assertFalse(res["ok"])
        s["unlocked_races"] = ["Gnoll"]
        res = hell.reincarnate_soul(s, "gnoll")
        self.assertTrue(res["ok"], res)
        self.assertEqual(s["race"], "gnoll")

    def test_ferry_full_price(self):
        s = soul()
        hell.enter_hell(s)
        res = hell.take_ferry(s)
        self.assertTrue(res["ok"])
        self.assertEqual(res["penalty_pct"], 15)
        self.assertEqual(res["xp_lost"], 1500)
        self.assertEqual(s["xp"], 3500)
        self.assertEqual(s["location"], "vh_fen")
        self.assertFalse(s["in_hell"])

    def test_ferry_moon_silt_discount(self):
        s = soul(moon_silt=3)
        hell.enter_hell(s)
        res = hell.take_ferry(s, 3)
        self.assertEqual(res["moon_silt_used"], 3)
        self.assertEqual(res["penalty_pct"], 12)
        self.assertEqual(res["xp_lost"], 1200)
        self.assertEqual(s["moon_silt"], 0)

    def test_ferry_floor_and_no_waste(self):
        s = soul(moon_silt=9)
        hell.enter_hell(s)
        res = hell.take_ferry(s, 9)
        self.assertEqual(res["moon_silt_used"], 5)
        self.assertEqual(res["penalty_pct"], 10)
        self.assertEqual(res["xp_lost"], 1000)
        self.assertEqual(s["moon_silt"], 4)

    def test_ferry_only_uses_carried_silt(self):
        s = soul(moon_silt=1)
        hell.enter_hell(s)
        res = hell.take_ferry(s, 5)
        self.assertEqual(res["moon_silt_used"], 1)
        self.assertEqual(res["penalty_pct"], 14)

    def test_ferry_silt_items_in_inventory(self):
        s = soul(inventory=["a crystal of Moon-Silt", {"id": "moon_silt"}, "rope"])
        self.assertEqual(hell.count_moon_silt(s), 2)
        hell.enter_hell(s)
        res = hell.take_ferry(s, 2)
        self.assertEqual(res["moon_silt_used"], 2)
        self.assertEqual(res["penalty_pct"], 13)
        self.assertEqual(s["inventory"], ["rope"])

    def test_ferry_never_delevels(self):
        s = soul(xp=300)
        hell.enter_hell(s)
        res = hell.take_ferry(s)
        self.assertEqual(res["xp_lost"], 300)
        self.assertEqual(s["level"], 10)
        self.assertEqual(s["xp"], 0)

    def test_ferry_without_death_site_goes_to_guild(self):
        s = soul(location="hell_hub", death_site=None)
        hell.enter_hell(s)
        res = hell.take_ferry(s)
        self.assertEqual(res["destination"], hell.RETURN_ROOM)

    def test_ferry_requires_hell(self):
        s = soul(moon_silt=2)
        res = hell.take_ferry(s, 2)
        self.assertFalse(res["ok"])
        self.assertEqual(s["moon_silt"], 2)

    def test_options(self):
        s = soul(moon_silt=2)
        hell.enter_hell(s)
        opts = hell.get_hell_options(s)
        self.assertTrue(opts["in_hell"])
        by = {o["key"]: o for o in opts["options"]}
        self.assertEqual(by["resurrect"]["xp_cost"], 500)
        self.assertEqual(by["reincarnate"]["xp_cost"], 1000)
        self.assertEqual(by["ferry"]["xp_cost"], 1500)
        self.assertEqual(by["ferry"]["penalty_pct_with_silt"], 13)
        self.assertEqual(by["ferry"]["destination"], "vh_fen")
        self.assertIn("dwarf", by["reincarnate"]["races"])
        self.assertNotIn("gnoll", by["reincarnate"]["races"])

    def test_evennia_style_character(self):
        c = FakeChar(level=5, xp=2000, max_hp=90, hp=0, location="rm_moor", moon_silt=1,
                     inventory=[], race="elf")
        hell.enter_hell(c)
        self.assertEqual(c.db.location, "hell_hub")
        self.assertEqual(c.db.death_site, "rm_moor")
        res = hell.take_ferry(c, 1)
        self.assertTrue(res["ok"])
        # level 5 needs 2500 xp, 14 percent is 350
        self.assertEqual(res["penalty_pct"], 14)
        self.assertEqual(res["xp_lost"], 350)
        self.assertEqual(c.db.xp, 1650)
        self.assertEqual(c.db.location, "rm_moor")
        self.assertEqual(c.db.hp, 90)
        self.assertFalse(c.db.in_hell)

    def test_evennia_style_resurrect_and_reincarnate(self):
        c = FakeChar(level=4, xp=1000, location="x", race="human", prestige_rank=1)
        hell.enter_hell(c)
        res = hell.resurrect_soul(c)
        self.assertEqual(res["xp_lost"], 80)  # 5 percent of 1600
        self.assertEqual(c.db.location, hell.RETURN_ROOM)
        hell.enter_hell(c)
        res = hell.reincarnate_soul(c, "troll")
        self.assertTrue(res["ok"], res)
        self.assertEqual(c.db.race, "troll")
        self.assertEqual(c.db.prestige_rank, 1)


if __name__ == "__main__":
    unittest.main()
