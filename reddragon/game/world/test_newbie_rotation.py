import random
from unittest import mock

from django.test import override_settings
from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.gnosis import CmdNewbieRotate
from world import first_steps, gnosis, level_up_cheers, onboarding
from world import newbie_rotation as nr


class TestNewbieRotation(EvenniaTest):
    def setUp(self):
        super().setUp()
        nr._conf().conf(nr.STATE_KEY, delete=True)
        nr._conf().conf(nr.CAP_KEY, delete=True)
        self.areas = gnosis.NEWBIE_AREAS
        self.shrine = create_object("typeclasses.rooms.Room", key="Gnosis's Shrine")
        self.shrine.tags.add(gnosis.SHRINE_TAG, category=gnosis.GNOSIS_TAG_CAT)
        self.shrine.db.area_id = "gnosis_shrine"
        self.shrine.db.safe = True
        self.npc = create_object("typeclasses.objects.Object", key="Gnosis", location=self.shrine)
        self.npc.db.is_gnosis = True
        self.rooms = {}
        for area in self.areas:
            room = create_object("typeclasses.rooms.Room", key=area["name"] + " Gate")
            room.tags.add("room_" + area["entry"], category=gnosis.GNOSIS_TAG_CAT)
            room.db.area_id = area["id"]
            room.db.has_gnosis_return_portal = True
            self.rooms[area["id"]] = room
        self.player = create_object("typeclasses.characters.Character", key="playbot_rotation", location=self.shrine)
        from world import combat
        combat.ensure_player_stats(self.player)
        self.msgs = []
        self.player.msg = lambda text="", **kw: self.msgs.append(str(text))

    def closed(self):
        opened = {a["id"] for a in nr.open_areas()}
        return [a for a in self.areas if a["id"] not in opened]

    def run_cmd(self, caller, args=""):
        cmd = CmdNewbieRotate()
        cmd.caller = caller
        cmd.cmdstring = "newbierotate"
        cmd.args = args
        cmd.func()

    def test_selection_limits_spread_and_coverage(self):
        self.assertEqual(len(self.areas), 24)
        rng = random.Random(290)
        previous = []
        last = {}
        seen = []
        byid = {a["id"]: a for a in self.areas}
        for generation in range(1, 31):
            chosen = nr.select_areas(self.areas, previous, last, cap=8, rng=rng)
            self.assertEqual(len(chosen), 8)
            self.assertEqual(len(set(chosen)), 8)
            self.assertFalse(set(chosen) & set(previous))
            bands = [nr.band(byid[aid]) for aid in chosen]
            self.assertGreaterEqual(sum(lo == 1 for lo, hi in bands), 2)
            self.assertTrue(any(lo == 1 and hi <= 2 for lo, hi in bands))
            self.assertGreaterEqual(sum(lo in (2, 3) for lo, hi in bands), 2)
            for aid in chosen:
                last[aid] = generation
            seen.extend(chosen)
            previous = chosen
        self.assertEqual(set(seen), set(byid))

    def test_selection_with_other_caps(self):
        rng = random.Random(1)
        for cap in (1, 2, 3, 4, 7, 12, 16, 20, 24, 40):
            first = nr.select_areas(self.areas, cap=cap, rng=rng)
            second = nr.select_areas(self.areas, previous=first, cap=cap, rng=rng)
            self.assertEqual(len(second), min(cap, 24))
            self.assertEqual(len(set(second)), len(second))
            self.assertTrue(any(nr.band(gnosis.AREAS_BY_ID[aid])[0] == 1 for aid in second))
        self.assertEqual(nr.select_areas([], cap=8), [])

    def test_rotation_persists_and_moves_players_to_shrine(self):
        first = nr.rotate(rng=random.Random(2))
        self.assertEqual(len(first["open"]), 8)
        self.assertEqual(nr.state()["open"], first["open"])
        second_rng = random.Random(3)
        target = first["open"][0]
        room = self.rooms[target]
        self.player.location = room
        item = create_object("typeclasses.items.GameItem", key="test keepsake", location=self.player)
        monster = create_object("typeclasses.monsters.Monster", key="test monster", location=room)
        pet = create_object("typeclasses.monsters.Monster", key="test dog", location=room)
        pet.db.following_char_id = self.player.id
        stayer = create_object("typeclasses.characters.Character", key="playbot_stayer", location=self.rooms[first["open"][1]])

        # Keep one previously open area open to verify players there stay put.
        keep = first["open"][1]
        others = [a["id"] for a in self.areas if a["id"] not in first["open"]]
        next_open = [keep] + others[:7]
        with mock.patch.object(nr, "select_areas", return_value=next_open):
            second = nr.rotate(rng=second_rng)
        self.assertEqual(second["previous"], first["open"])
        self.assertEqual(self.player.location, self.shrine)
        self.assertEqual(item.location, self.player)
        self.assertEqual(pet.location, self.shrine)
        self.assertEqual(monster.location, room)
        self.assertEqual(stayer.location, self.rooms[keep])
        self.assertTrue(ObjectDB.objects.filter(id=room.id).exists())
        self.assertEqual(self.player.db.newbie_rotation_notice, nr.MOVED_MESSAGE)
        nr.on_login(self.player)
        self.assertIn(nr.MOVED_MESSAGE, self.msgs)
        self.assertFalse(self.player.db.newbie_rotation_notice)


    def test_closed_areas_block_teleports_and_direct_moves(self):
        nr.rotate(rng=random.Random(4))
        closed = self.closed()[0]
        room = self.rooms[closed["id"]]
        self.assertFalse(gnosis.teleport_to_area(self.player, closed["id"]))
        self.assertEqual(self.player.location, self.shrine)
        self.assertIn(nr.CLOSED_MESSAGE, self.msgs)
        self.assertNotIn("|", nr.CLOSED_MESSAGE)
        self.assertFalse(self.player.move_to(room, quiet=True))
        self.assertEqual(self.player.location, self.shrine)
        self.assertFalse(gnosis.teleport_to_area(self.player, "9"))

        opened = nr.open_areas()
        for idx, area in enumerate(opened, 1):
            self.assertEqual(gnosis.resolve_player_area(str(idx))["id"], area["id"])
        self.assertTrue(gnosis.try_gnosis_say(self.player, "1"))
        self.assertEqual(self.player.location, self.rooms[opened[0]["id"]])
        gnosis.return_to_gnosis(self.player)
        self.assertEqual(self.player.location, self.shrine)

        # A player left in a closed area can still leave it.
        self.player.location = room
        self.assertTrue(self.player.move_to(self.shrine, quiet=True))
        self.player.location = room
        nr.on_login(self.player)
        self.assertEqual(self.player.location, self.shrine)

    @override_settings(LOCK_FUNC_MODULES=("evennia.locks.lockfuncs", "server.conf.lockfuncs"))
    def test_physical_entrances_are_hidden_and_restored(self):
        nr.rotate(rng=random.Random(5))
        closed = self.closed()[0]
        ex = create_object("typeclasses.exits.Exit", key="closedgate", location=self.shrine, destination=self.rooms[closed["id"]])
        ex.locks.add("view:all();traverse:all()")
        out = create_object("typeclasses.exits.Exit", key="portal", location=self.rooms[closed["id"]], destination=self.shrine)
        out.locks.add("view:all();traverse:all()")
        original = str(ex.locks.get())
        nr.apply_exit_locks()
        nr.apply_exit_locks()
        self.assertFalse(ex.access(self.player, "view"))
        self.assertFalse(ex.access(self.player, "traverse"))
        self.assertEqual(ex.db.err_traverse, nr.CLOSED_MESSAGE)
        from typeclasses.rooms import _visible_exit_names
        self.assertNotIn("closedgate", _visible_exit_names(self.shrine, self.player))
        self.assertTrue(out.access(self.player, "view"))
        self.assertTrue(out.access(self.player, "traverse"))

        st = nr.state()
        st["open"] = [closed["id"]] + st["open"][1:]
        nr._save(st)
        nr.apply_exit_locks()
        self.assertTrue(ex.access(self.player, "view"))
        self.assertTrue(ex.access(self.player, "traverse"))
        self.assertIn("closedgate", _visible_exit_names(self.shrine, self.player))

        ex.destination = self.shrine
        nr.apply_exit_locks()
        self.assertEqual(str(ex.locks.get()), original)

    def test_lists_hints_maps_and_guide_show_open_areas(self):
        from commands.mapcmd import CmdMap
        nr.rotate(rng=random.Random(6))
        opened = nr.open_areas()

        cmd = CmdMap()
        cmd.caller = self.player
        cmd.args = ""
        cmd.func()
        maps = self.msgs[-1]

        for text in (gnosis.gnosis_menu_text(), first_steps.newbie_help_text(), maps):
            for area in opened:
                self.assertIn(area["short"] if text == gnosis.gnosis_menu_text() else area["name"], text)
            for area in self.closed():
                self.assertNotIn(area["name"], text)

        candidates = set()
        for level in range(1, 6):
            candidates.update(c["id"] for c in level_up_cheers._newbie_candidates(level))
        self.assertTrue(candidates)
        self.assertTrue(candidates <= {a["id"] for a in opened})

        closed = self.closed()[0]
        self.assertEqual(gnosis.gnosis_talk_text(closed["name"]), nr.CLOSED_MESSAGE)
        self.assertEqual(onboarding.where_text(self.player, closed["name"]), nr.CLOSED_MESSAGE)
        number, area = nr.starter_suggestion()
        self.assertEqual(opened[number - 1]["id"], area["id"])
        self.assertEqual(nr.band(area)[0], 1)

    def test_wizard_command_and_configurable_cap(self):
        initial = nr.rotate(rng=random.Random(7))
        self.run_cmd(self.player, "")
        self.assertEqual(nr.state()["generation"], initial["generation"])
        self.assertIn("Only wizards can use newbierotate.", self.msgs)

        self.player.permissions.add("Admin")
        self.run_cmd(self.player, "list")
        self.assertEqual(nr.state()["generation"], initial["generation"])
        self.run_cmd(self.player, "")
        self.assertEqual(nr.state()["generation"], initial["generation"] + 1)

        self.run_cmd(self.player, "cap 4")
        self.assertEqual(nr.get_cap(), 4)
        self.assertEqual(len(nr.open_areas()), 4)
        self.run_cmd(self.player, "cap 9")
        self.assertEqual(nr.get_cap(), 4)
        self.run_cmd(self.player, "cap banana")
        self.assertEqual(nr.get_cap(), 4)
        nr.rotate()
        self.assertEqual(len(nr.open_areas()), 4)
        with override_settings(HOLM_NEWBIE_AREA_CAP=5):
            self.run_cmd(self.player, "cap default")
            self.assertEqual(nr.get_cap(), 5)
            self.assertEqual(len(nr.open_areas()), 5)

    def test_autowalk_does_not_enter_closed_area(self):
        from world import traveler_autowalk as ta
        nr.rotate(rng=random.Random(8))
        closed = self.closed()[0]
        with mock.patch.object(ta, "traveler_level", return_value=100), mock.patch.object(ta, "resolve_area", return_value=closed["id"]):
            self.assertFalse(ta.start(self.player, closed["name"]))
        self.assertIn(nr.CLOSED_MESSAGE, self.msgs)
