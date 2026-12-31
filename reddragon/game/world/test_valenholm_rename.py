"""Tests for unifying Illium and Valenholm and renaming the city's streets."""
import os
from pathlib import Path

from evennia.help.models import HelpEntry
from evennia.server.models import ServerConfig
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import illium, valenholm_rename as V


class TestValenholmRename(EvenniaTest):
    def setUp(self):
        super().setUp()
        ServerConfig.objects.filter(db_key=V.VERSION_KEY).delete()
        self.square = create_object("typeclasses.rooms.Room", key="Central Square")
        self.square.tags.add("I_15_26", category="illium_id")
        self.square.db.map_zone = "illium"
        self.square.db.desc = "The heart of Illium, Central Square, beside the Gossamer River."
        self.bank = create_object("typeclasses.rooms.Room", key="Illium City Bank")
        self.bank.tags.add("landmark_bk", category="illium_id")
        self.exit = create_object(
            "typeclasses.exits.Exit", key="Illium City Bank",
            location=self.square, destination=self.bank,
            aliases=["bank of illium", "central square bank"],
        )
        # Use an alias that is itself a generic street name.
        self.exit.aliases.add("central square")
        self.npc = create_object("typeclasses.objects.Object", key="The Postmaster", location=self.bank)
        self.npc.db.home_name = "Illium City Bank"
        self.other = create_object("typeclasses.rooms.Room", key="Central Square")
        self.other.db.desc = "The central square of another town."
        self.npc_away = create_object("typeclasses.objects.Object", key="A travelling clerk", location=self.other)
        self.npc_away.home = self.square
        self.npc_away.save()
        self.npc_away.db.home_room_name = "Cloud Road"
        self.char1.db.home_name = "Central Square"
        self.char1.db.notes = {
            "places": ["Illium City", "Cloud Road"],
            "route": ("Heart of Illium", self.bank),
            "zone": "illium",
        }

    def test_migrates_saved_world_in_place(self):
        help_entry = HelpEntry.objects.create(
            db_key="valenholm rename test",
            db_entrytext="Meet at the Fiery Flagon on Cloud Road.",
        )
        report = V.migrate_all(startup=True)
        self.assertGreater(report["objects"], 0)
        self.assertEqual(self.square.key, "Tidebell Square")
        self.assertEqual(self.bank.key, "Valenholm City Bank")
        self.assertEqual(self.square.db.desc, "The heart of Valenholm, Tidebell Square, beside the Selvar River.")
        self.assertEqual(self.exit.key, "Valenholm City Bank")
        self.assertEqual(self.exit.destination, self.bank)
        aliases = set(self.exit.aliases.all())
        self.assertIn("bank of valenholm", aliases)
        self.assertIn("tidebell square", aliases)
        self.assertNotIn("bank of illium", aliases)
        self.assertEqual(self.npc.db.home_name, "Valenholm City Bank")
        self.assertEqual(self.npc_away.db.home_room_name, "Longship Row")
        self.assertEqual(self.char1.db.home_name, "Tidebell Square")
        notes = self.char1.db.notes
        self.assertEqual(list(notes["places"]), ["Valenholm", "Longship Row"])
        self.assertEqual(tuple(notes["route"]), ("Heart of Valenholm", self.bank))
        self.assertEqual(notes["zone"], "illium")
        self.assertEqual(self.square.db.map_zone, "illium")
        self.assertTrue(self.square.tags.has("I_15_26", category="illium_id"))
        self.assertEqual(self.other.key, "Central Square")
        help_entry.refresh_from_db()
        self.assertEqual(help_entry.db_entrytext, "Meet at the Drowned Dragon on Longship Row.")

    def test_runs_once_and_is_idempotent(self):
        V.migrate_all(startup=True)
        self.assertEqual(V.migrate_all(startup=True), {"skipped": True})
        again = V.migrate_all()
        self.assertEqual(again, {"objects": 0, "attributes": 0, "aliases": 0, "other": 0})

    def test_startup_hook_runs_before_world_builders(self):
        from server.conf import at_server_startstop
        at_server_startstop.at_server_init()
        self.assertEqual(self.square.key, "Tidebell Square")
        self.assertTrue(ServerConfig.objects.conf(V.VERSION_KEY))

    def test_fresh_build_uses_new_names_without_duplicates(self):
        path = Path(illium.__file__).resolve().parents[2] / "data" / "illium_city.json"
        data = illium.load_data(str(path))
        self.assertEqual(data["area"], "Valenholm")
        self.assertEqual(data["rooms"]["I_15_26"]["title"], "Tidebell Square")
        self.assertEqual(data["rooms"]["landmark_bk"]["title"], "Valenholm City Bank")
        text = path.read_text(encoding="utf8")
        self.assertNotRegex(text, r"\bIllium\b")
        for old in ("Central Square", "Cloud Road", "Fiery Flagon", "Veldren", "Greasy Spoon"):
            self.assertNotIn(old, text)

        from unittest import mock
        with mock.patch.object(illium, "load_data", return_value=data):
            illium.sync_illium()
            illium.sync_illium()
        from evennia.objects.models import ObjectDB
        self.assertEqual(ObjectDB.objects.filter(db_key="Tidebell Square").count(), 1)
        self.bank.refresh_from_db()
        self.assertEqual(self.bank.db_key, "Valenholm City Bank")
        self.assertEqual(ObjectDB.objects.filter(db_key="Valenholm City Bank").count(), 1)
        self.square.refresh_from_db()
        self.assertEqual(self.square.db_key, "Tidebell Square")
