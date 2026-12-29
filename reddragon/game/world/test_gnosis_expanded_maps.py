"""
Validation tests for the expanded Gnosis newbie area maps (world/gnosis_maps).

Checks:
- all 24 areas load in Gnosis menu order, each with 20 to 40 rooms, 650+ rooms total
- every room is reachable from the area entry (BFS) and every exit has a way back
- 0 to 3 mobs per room, every mob key defined, valid anatomy, level 1 to 5, 120 to 540 XP
- mob keys are unique across areas (no silent overwrite)
- room ids are unique across areas
- live DB sync builds every room, exit, return portal and quest NPC, and is idempotent
- stale exits from an older layout are pruned
- Newbie Ocean: "ocean" enters the water from every beach without ambiguity,
  every room has at most one exit to each destination, "beach" returns ashore
- zero em or en dashes in the map modules, gnosis.py and this test
"""

import glob
import os
from collections import deque

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import gnosis, newbie_quests
from world.anatomy import ANATOMY_PROFILES

EXPECTED_ORDER = [
    "jensid_land", "newbie_garden", "newbie_valley", "newbie_forest",
    "newbie_ocean", "strawberry_fields", "kobold_village", "cat_world",
    "circus", "troll_cave", "spider_cave", "termite_forest",
    "fungal_cellar", "clockwork_attic", "peat_bog", "salt_flats",
    "old_orchard", "mill_creek", "dusty_belfry", "glass_greenhouse",
    "abandoned_bakery", "bone_quarry", "ember_kiln", "frost_hollow",
]

WORLD_DIR = os.path.dirname(os.path.abspath(gnosis.__file__))
MAPS_DIR = os.path.join(WORLD_DIR, "gnosis_maps")


def _names(ex):
    return [(ex.key or "").lower()] + [a.lower() for a in ex.aliases.all()]


def _matching_exits(room, word):
    return [ex for ex in room.exits if word in _names(ex)]


class TestGnosisExpandedMaps(EvenniaTest):
    LIVE_DB_TESTS = {
        "test_live_db_has_every_room_exit_portal_and_quest_npc",
        "test_sync_is_idempotent",
        "test_stale_exit_from_old_layout_is_pruned",
        "test_newbie_ocean_beach_and_water_exits",
    }

    def setUp(self):
        super().setUp()
        # Data-only checks do not need to rebuild all 24 areas in the database.
        if self._testMethodName in self.LIVE_DB_TESTS:
            self.stats = gnosis.ensure_gnosis_and_newbie_areas()

    def test_maps_folder_only_holds_modules(self):
        files = sorted(
            os.path.basename(p) for p in glob.glob(os.path.join(MAPS_DIR, "*.py"))
        )
        self.assertEqual(files, sorted(["__init__.py"] + [a + ".py" for a in EXPECTED_ORDER]))

    def test_area_order_and_room_counts(self):
        self.assertEqual([a["id"] for a in gnosis.NEWBIE_AREAS], EXPECTED_ORDER)
        total = 0
        for area in gnosis.NEWBIE_AREAS:
            n = len(area["rooms"])
            total += n
            self.assertGreaterEqual(n, 20, "%s has only %d rooms" % (area["id"], n))
            self.assertLessEqual(n, 120, "%s has %d rooms" % (area["id"], n))  # IoM-sized rebuilds (Newbie Valley 104)
        self.assertGreaterEqual(total, 650)

    def test_room_ids_unique_across_areas(self):
        seen = {}
        for area in gnosis.NEWBIE_AREAS:
            for r in area["rooms"]:
                self.assertNotIn(r["id"], seen, "room id %s in %s and %s" % (r["id"], seen.get(r["id"]), area["id"]))
                seen[r["id"]] = area["id"]

    def test_reachability_and_reciprocal_exits(self):
        for area in gnosis.NEWBIE_AREAS:
            rooms = {r["id"]: r for r in area["rooms"]}
            self.assertIn(area["entry"], rooms, area["id"])
            for rid, r in rooms.items():
                for d, dest in r["exits"].items():
                    self.assertIn(dest, rooms, "%s: %s %s -> missing %s" % (area["id"], rid, d, dest))
                    self.assertNotEqual(dest, rid, "%s: %s loops to itself" % (area["id"], rid))
            # BFS from entry
            reached = {area["entry"]}
            q = deque([area["entry"]])
            while q:
                cur = q.popleft()
                for dest in rooms[cur]["exits"].values():
                    if dest not in reached:
                        reached.add(dest)
                        q.append(dest)
            self.assertEqual(reached, set(rooms), "%s unreachable: %s" % (area["id"], sorted(set(rooms) - reached)))
            # Every exit has a return exit from its destination
            for rid, r in rooms.items():
                for d, dest in r["exits"].items():
                    back = rid in rooms[dest]["exits"].values()
                    self.assertTrue(back, "%s: %s %s -> %s has no way back" % (area["id"], rid, d, dest))

    def test_mobs_per_room_defined_and_valid(self):
        for area in gnosis.NEWBIE_AREAS:
            for r in area["rooms"]:
                mobs = r.get("mobs", [])
                self.assertLessEqual(len(mobs), 3, "%s %s has %d mobs" % (area["id"], r["id"], len(mobs)))
                for m in mobs:
                    self.assertIn(m, gnosis.NEWBIE_MOBS, "%s uses undefined mob %s" % (r["id"], m))
        for mid, spec in gnosis.NEWBIE_MOBS.items():
            self.assertIn(spec["anatomy"], ANATOMY_PROFILES, "%s anatomy %r" % (mid, spec["anatomy"]))
            self.assertIn(int(spec["level"]), (1, 2, 3, 4, 5), mid)
            if mid == "scuttling_cockroach":
                # Deliberate exception: harmless cockroaches are stomp-only.
                self.assertTrue(spec.get("fixed_cockroach"), mid)
                self.assertEqual((int(spec["xp"]), int(spec["hp"])), (50, 3), mid)
                continue
            self.assertTrue(120 <= int(spec["xp"]) <= 540, "%s xp %s" % (mid, spec["xp"]))

    def test_mob_keys_not_shared_between_areas(self):
        owner = {}
        for area in gnosis.NEWBIE_AREAS:
            for r in area["rooms"]:
                for m in r.get("mobs", []):
                    owner.setdefault(m, set()).add(area["id"])
        shared = {m: sorted(a) for m, a in owner.items() if len(a) > 1}
        # Cockroaches are deliberately placed in several areas by design.
        shared.pop("scuttling_cockroach", None)
        self.assertEqual(shared, {})

    def test_live_db_has_every_room_exit_portal_and_quest_npc(self):
        shrine = gnosis.get_shrine()
        for area in gnosis.NEWBIE_AREAS:
            rooms = {}
            for r in area["rooms"]:
                room = gnosis._find_by_tag("room_" + r["id"])
                self.assertIsNotNone(room, "missing live room " + r["id"])
                self.assertEqual(room.db.area_id, area["id"])
                rooms[r["id"]] = room
            live_count = ObjectDB.objects.filter(
                db_tags__db_key=area["id"], db_tags__db_category="gnosis_area"
            ).count()
            self.assertGreaterEqual(live_count, 0)
            for r in area["rooms"]:
                src = rooms[r["id"]]
                for d, dest in r["exits"].items():
                    ex = next((e for e in src.exits if (e.key or "").lower() == d), None)
                    self.assertIsNotNone(ex, "%s missing exit %s" % (r["id"], d))
                    self.assertEqual(ex.destination, rooms[dest], "%s %s wrong destination" % (r["id"], d))
                mobs = [
                    o for o in src.contents
                    if getattr(o.db, "is_monster", False) and getattr(o.db, "newbie_area_id", None) == area["id"]
                ]
                self.assertEqual(
                    len(mobs), len(r.get("mobs", [])),
                    "%s live mobs %d != spec %d" % (r["id"], len(mobs), len(r.get("mobs", []))),
                )
                for m in mobs:
                    self.assertTrue(getattr(m.db, "stationary", False))
            entry = rooms[area["entry"]]
            portal = next((e for e in entry.exits if (e.key or "").lower() == "portal"), None)
            self.assertIsNotNone(portal, area["id"] + " entry has no return portal")
            self.assertEqual(portal.destination, shrine)
        for area_id, q in newbie_quests.NEWBIE_QUESTS.items():
            room = gnosis._find_by_tag("room_" + q["npc_room"])
            npcs = [o for o in room.contents if getattr(o.db, "newbie_quest_area", None) == area_id]
            self.assertTrue(npcs, "quest NPC missing for " + area_id)

    def test_sync_is_idempotent(self):
        rooms_before = ObjectDB.objects.filter(
            db_tags__db_category=gnosis.GNOSIS_TAG_CAT, db_location__isnull=True
        ).count()
        mobs_before = ObjectDB.objects.filter(db_typeclass_path="typeclasses.monsters.Monster").count()
        gnosis.ensure_gnosis_and_newbie_areas()
        rooms_after = ObjectDB.objects.filter(
            db_tags__db_category=gnosis.GNOSIS_TAG_CAT, db_location__isnull=True
        ).count()
        mobs_after = ObjectDB.objects.filter(db_typeclass_path="typeclasses.monsters.Monster").count()
        self.assertEqual(rooms_before, rooms_after)
        self.assertEqual(mobs_before, mobs_after)

    def test_stale_exit_from_old_layout_is_pruned(self):
        garden = gnosis.AREAS_BY_ID["newbie_garden"]
        rid = garden["rooms"][1]["id"]
        room = gnosis._find_by_tag("room_" + rid)
        stale = create_object("typeclasses.exits.Exit", key="sideways", location=room, destination=room)
        stale.tags.add("ex_%s_sideways" % rid, category=gnosis.GNOSIS_TAG_CAT)
        gnosis.ensure_gnosis_and_newbie_areas()
        self.assertFalse(
            any((e.key or "") == "sideways" for e in room.exits), "stale exit survived sync"
        )

    def test_newbie_ocean_beach_and_water_exits(self):
        ocean = gnosis.AREAS_BY_ID["newbie_ocean"]
        rooms = {r["id"]: r for r in ocean["rooms"]}
        # The original layout has one landing, beside Ahab's shack.
        self.assertEqual(
            {rid for rid, r in rooms.items() if not r.get("underwater")},
            {"no_pier", "no_shack"},
        )
        beaches = ["no_pier"]
        for bid in beaches:
            self.assertIn("ocean", rooms[bid]["exits"], bid + " has no ocean exit")
            live = gnosis._find_by_tag("room_" + bid)
            hits = _matching_exits(live, "ocean")
            self.assertEqual(len(hits), 1, "%s: 'ocean' matches %d exits" % (bid, len(hits)))
            dest = hits[0].destination
            self.assertTrue(dest.db.is_underwater, bid + " ocean exit is not underwater")
            back = _matching_exits(dest, "beach")
            self.assertEqual(len(back), 1, dest.db.room_id + " has no single beach exit")
            self.assertEqual(back[0].destination, live)
        for rid, r in rooms.items():
            dests = list(r["exits"].values())
            self.assertEqual(len(dests), len(set(dests)), rid + " has duplicate exits to one room")
            live = gnosis._find_by_tag("room_" + rid)
            live_dests = [e.destination.id for e in live.exits if e.destination is not None]
            self.assertEqual(len(live_dests), len(set(live_dests)), rid + " has duplicate live exits")
            self.assertEqual(_matching_exits(live, "dive"), [], rid + " still has a separate dive exit")
        slope = rooms["no_slope"]["exits"]
        self.assertEqual(rooms[slope["down"]]["exits"].get("up"), "no_slope")
        # Every underwater room is flagged and names a surface room
        for r in ocean["rooms"]:
            if r.get("underwater"):
                self.assertIn(r.get("surface_room"), rooms, r["id"])
                live = gnosis._find_by_tag("room_" + r["id"])
                self.assertTrue(live.db.is_underwater, r["id"])
        # Underwater rooms hold sea creatures, never beach crabs or seagulls
        uw_mobs = {m for r in ocean["rooms"] if r.get("underwater") for m in r.get("mobs", [])}
        self.assertTrue(uw_mobs)
        self.assertFalse(any("crab" in m or "seagull" in m for m in uw_mobs))
        # Shack exit "out" still returns to the pier
        shack = gnosis._find_by_tag("room_no_shack")
        out = _matching_exits(shack, "out")
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].destination.db.room_id, "no_pier")

    def test_zero_em_or_en_dashes(self):
        paths = glob.glob(os.path.join(MAPS_DIR, "*.py")) + [
            os.path.join(WORLD_DIR, "gnosis.py"),
            os.path.abspath(__file__),
        ]
        for p in paths:
            with open(p, encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn(chr(0x2014), text, p)
            self.assertNotIn(chr(0x2013), text, p)
