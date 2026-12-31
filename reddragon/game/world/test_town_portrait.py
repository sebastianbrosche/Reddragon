"""Tests for the portrait town redesign of Valenholm (29 Dec 2026)."""

import json
import re

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands import mapcmd
from world import illium, onboarding

MAX_WIDTH = 38

LANDMARKS = {
    "Tidebell Square": ("key", "Tidebell Square"),
    "Weaponsmith": ("tag", "landmark_wea", "illium_id"),
    "Armorer": ("tag", "landmark_ar", "illium_id"),
    "General Store": ("tag", "landmark_gen", "illium_id"),
    "Bank": ("tag", "landmark_bk", "illium_id"),
    "Gnosis's Shrine": ("key", "Gnosis's Shrine"),
    "Newbie Guild Entrance": ("key", "Newbie Guild Entrance"),
    "Fountain of Healing": ("onboarding", "fountain_of_healing"),
    "Lucky Lever Room": ("onboarding", "slot_machine_room"),
}

ALL_LANDMARK_TAGS = (
    "landmark_wea", "landmark_ar", "landmark_p", "landmark_pv", "landmark_mh", "landmark_vt",
    "landmark_mag", "landmark_gen", "landmark_ap", "landmark_fd", "landmark_bk", "landmark_rs",
    "landmark_ca", "landmark_ff", "landmark_toy", "landmark_rm", "landmark_blk", "landmark_a",
    "landmark_fig", "landmark_tr", "landmark_ms", "landmark_cl", "landmark_gsp", "landmark_bm",
    "landmark_cc", "heart_of_illium",
)


def _strip(text):
    return re.sub(r"\|\|[a-zA-Z]|\|.", "", text or "")


class PortraitTownTest(EvenniaTest):
    def link(self, a, b, direction, back):
        create_object("typeclasses.exits.Exit", key=direction, location=a, destination=b)
        create_object("typeclasses.exits.Exit", key=back, location=b, destination=a)

    def setUp(self):
        super().setUp()
        self.guild = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        self.guild.tags.add("adv_guild_entrance", category="iom_id")
        nge = create_object("typeclasses.rooms.Room", key="Newbie Guild Entrance")
        nge.tags.add("newbie_guild_entrance", category="iom_id")
        illium.sync_illium()
        # Build only the small newbie cluster by hand. Calling
        # ensure_gnosis_and_newbie_areas() would build all 24 newbie areas
        # and make every test take minutes.
        shrine = create_object("typeclasses.rooms.Room", key="Gnosis's Shrine")
        shrine.tags.add("gnosis_shrine", category="gnosis_newbie")
        self.link(self.guild, nge, "southeast", "northwest")
        self.link(nge, shrine, "east", "west")
        from world.build_onboarding import build_onboarding

        build_onboarding()
        self.msgs = []
        self.char1.msg = lambda text=None, **kw: self.msgs.append(text[0] if isinstance(text, tuple) else text)

    def test_json_is_small_and_portrait(self):
        data = illium.load_data()
        self.assertTrue(data.get("portrait"))
        self.assertLessEqual(len(data["rooms"]), 45)
        self.assertLessEqual(max(len(line) for line in data["map"]), MAX_WIDTH)
        rows = [r["map_pos"][0] for r in data["rooms"].values()]
        cols = [r["map_pos"][1] for r in data["rooms"].values()]
        self.assertGreater(max(rows) - min(rows), max(cols) - min(cols))
        for spec in data["rooms"].values():
            for dest in spec["exits"].values():
                self.assertIn(dest, data["rooms"])

    def test_map_fits_phone_width(self):
        self.char1.location = self.guild
        cmd = mapcmd.CmdMap()
        cmd.caller = self.char1
        cmd.args = ""
        cmd.cmdstring = "map"
        cmd.session = None
        cmd.func()
        out = "\n".join(str(m) for m in self.msgs if m is not None)
        self.assertIn("Map of Valenholm", out)
        for line in out.splitlines():
            self.assertLessEqual(len(_strip(line)), MAX_WIDTH, line)
        self.assertIn("@", _strip(out))

    def test_landmarks_reachable_from_guild(self):
        for label, spec in LANDMARKS.items():
            goal = onboarding.resolve_room(spec)
            self.assertIsNotNone(goal, label)
            self.assertIsNotNone(onboarding.bfs_path(self.guild, goal), label)
        for tag in ALL_LANDMARK_TAGS:
            goal = onboarding.resolve_room(("tag", tag, "illium_id"))
            self.assertIsNotNone(goal, tag)
            self.assertIsNotNone(onboarding.bfs_path(self.guild, goal), tag)

    def test_shops_on_the_road_to_the_square(self):
        weapon = onboarding.resolve_room(("tag", "landmark_wea", "illium_id"))
        armor = onboarding.resolve_room(("tag", "landmark_ar", "illium_id"))
        square = onboarding.resolve_room(("key", "Tidebell Square"))
        self.assertEqual(onboarding.format_path(onboarding.bfs_path(self.guild, weapon)), "2n")
        self.assertEqual(onboarding.format_path(onboarding.bfs_path(self.guild, armor)), "n, nw")
        path = [step[0] for step in onboarding.bfs_path(self.guild, square)]
        self.assertEqual(path, ["n", "n", "n"])
        # The weapon shop sits on the direct road: north from it reaches the square.
        north = [ex for ex in weapon.exits if ex.key == "north"]
        self.assertTrue(north and north[0].destination == square)

    def test_old_street_rooms_are_gone(self):
        from evennia.objects.models import ObjectDB

        data = illium.load_data()
        kept = {k.upper() for k in data["rooms"]}
        for room in ObjectDB.objects.filter(db_tags__db_category="illium_id", db_location__isnull=True):
            if room.destination is not None:
                continue
            iid = str(room.attributes.get("illium_id") or "").upper()
            self.assertIn(iid, kept, room.key)

    def test_no_long_dashes_in_map(self):
        text = json.dumps(illium.load_data()["map"], ensure_ascii=False)
        self.assertNotIn("\u2014", text)
        self.assertNotIn("\u2013", text)
