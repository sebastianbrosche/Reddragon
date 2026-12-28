"""
Wave D regression tests:
  - 10 canonical persistent named adventurers in autologin (no Wanderer-XXXX)
  - Cloud Road fresh starter replenishment uses distinct slot (never blocked by evolved mob)
  - Wandering mob movement emits short 'leaves <dir>.' and 'arrives from the <dir>.' lines
  - Corpse scavenge grace period >= 30 seconds so players can loot/eat/bury/purify
  - score_text displays Race (Unchosen, never Ghost)
  - No em dashes or en dashes in Wave D modified files
"""

import os
import unittest
from types import SimpleNamespace

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from server.conf import autologin
from world import combat, corpse_ecosystem as eco, monsters, races


class TestWaveDNamedAdventurersAndFixes(EvenniaTest):
    def test_autologin_named_adventurers_no_wanderer(self):
        expected = (
            "Kaelen", "Bram", "Lyra", "Torin", "Vesper",
            "Doran", "Sera", "Mirek", "Orla", "Fenris",
        )
        self.assertEqual(autologin.NAMED_ADVENTURERS, expected)
        cand = autologin._unique_temp_name()
        self.assertFalse(cand.lower().startswith("wanderer"))
        self.assertIn(cand, autologin.NAMED_ADVENTURERS + autologin.FALLBACK_ADVENTURERS)

    def test_score_text_displays_unchosen_and_chosen_race(self):
        self.char1.db.race = None
        races.ensure_race(self.char1)
        out = combat.score_text(self.char1)
        self.assertIn("Race", out)
        self.assertIn("Unchosen", out)
        self.assertNotIn("Ghost", out)

        self.char1.db.race = "Human"
        out2 = combat.score_text(self.char1)
        self.assertIn("Human", out2)

    def test_corpse_scavenge_grace_period(self):
        self.assertGreaterEqual(eco.CORPSE_SCAVENGE_MIN_AGE, 30.0)

    def test_wander_monster_short_movement_lines(self):
        room_a = create_object("typeclasses.rooms.Room", key="Cloud Road")
        room_b = create_object("typeclasses.rooms.Room", key="Titan Street")
        room_a.db.illium_room = True
        room_a.db.illium_kind = "street"
        room_b.db.illium_room = True
        room_b.db.illium_kind = "street"
        create_object("typeclasses.exits.Exit", key="south", location=room_a, destination=room_b)
        create_object("typeclasses.exits.Exit", key="north", location=room_b, destination=room_a)
        create_object("typeclasses.exits.Exit", key="east", location=room_b, destination=room_a)

        cat = create_object("typeclasses.monsters.Monster", key="a lean alley cat", location=room_a)
        cat.db.is_monster = True
        cat.db.monster_id = "alley_tom"
        cat.db.short_name = "lean alley cat"
        cat.db.level = 1

        seen_a = []
        seen_b = []
        orig_a = room_a.msg_contents
        orig_b = room_b.msg_contents
        room_a.msg_contents = lambda text, **kw: seen_a.append(text)
        room_b.msg_contents = lambda text, **kw: seen_b.append(text)
        try:
            moved = monsters.wander_monster(cat, force=True)
        finally:
            room_a.msg_contents = orig_a
            room_b.msg_contents = orig_b

        self.assertTrue(moved)
        self.assertEqual(cat.location, room_b)
        self.assertTrue(any("leaves south." in m for m in seen_a), seen_a)
        self.assertTrue(any("arrives from the north." in m for m in seen_b), seen_b)

        cat.delete()
        room_a.delete()
        room_b.delete()

    def test_fresh_cloud_road_starter_uses_distinct_slot(self):
        cloud = create_object("typeclasses.rooms.Room", key="On Cloud Road")
        cloud.db.illium_room = True
        cloud.db.illium_id = monsters.CLOUD_ROAD_ID
        cloud.tags.add(monsters.CLOUD_ROAD_ID, category="illium_id")
        cloud.db.illium_kind = "street"
        roster = {s["id"]: s for s in monsters.load_roster()["monsters"]}
        spec = roster["sewer_rat"]

        mon = monsters.spawn_fresh_cloud_road_starter(spec)
        self.assertIsNotNone(mon)
        self.assertEqual(mon.db.spawn_slot_id, "fresh_sewer_rat")
        self.assertTrue(mon.db.cloud_road_fresh)
        self.assertEqual(int(mon.db.level), 1)
        mon.delete()
        cloud.delete()


class TestWaveDNoDashes(unittest.TestCase):
    def test_no_em_or_en_dashes(self):
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for rel in (
            "server/conf/autologin.py",
            "world/monsters.py",
            "world/corpse_ecosystem.py",
            "world/combat.py",
            "world/setup_named_adventurers.py",
            "world/overnight_playtest.py",
            "world/test_wave_d_named_adventurers.py",
        ):
            path = os.path.join(base, rel)
            with open(path, "r", encoding="utf-8") as fh:
                content = fh.read()
            self.assertNotIn("\u2014", content, "em dash found in %s" % rel)
            self.assertNotIn("\u2013", content, "en dash found in %s" % rel)
