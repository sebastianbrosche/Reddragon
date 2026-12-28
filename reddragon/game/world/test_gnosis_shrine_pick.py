"""Picking in Gnosis's Shrine selects a newbie portal, not a race."""

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.nomatch import CmdReddragonNoMatch
from commands.races import CmdPickRace, CmdRaceNumber
from world import gnosis


class TestGnosisShrinePick(EvenniaTest):
    def setUp(self):
        super().setUp()
        gnosis.ensure_gnosis_and_newbie_areas()
        self.shrine = gnosis.get_shrine()
        self.char1.db.race = "Xorn"
        self.char1.location = self.shrine
        self.msgs = []
        self.char1.msg = lambda text=None, **kw: self.msgs.append(str(text or ""))

    def _run(self, cmd_cls, verb, args=""):
        self.msgs.clear()
        cmd = cmd_cls()
        cmd.caller = self.char1
        cmd.cmdstring = verb
        cmd.args = args
        cmd.raw_string = ("%s %s" % (verb, args)).strip()
        cmd.func()
        return " ".join(self.msgs)

    def _fungal(self):
        area = gnosis.resolve_area("13")
        return gnosis._find_by_tag("room_" + area["entry"])

    def test_pick_13_in_gnosis_shrine_teleports(self):
        for verb, arg in (("pick", "13"), ("choose", "13"), ("select", "13"), ("pick", "fungal")):
            self.char1.location = self.shrine
            out = self._run(CmdPickRace, verb, arg)
            self.assertEqual(self.char1.location, self._fungal(), out)
            self.assertNotIn("Reincarnate", out)
            self.assertEqual(self.char1.db.race, "Xorn")

    def test_bare_number_in_gnosis_shrine_teleports(self):
        cmd = CmdReddragonNoMatch()
        cmd.caller = self.char1
        cmd.raw_string = "13"
        cmd.args = ""
        cmd.func()
        self.assertEqual(self.char1.location, self._fungal())
        self.char1.location = self.shrine
        self._run(CmdRaceNumber, "13")
        self.assertEqual(self.char1.location, self._fungal())

    def test_pick_outside_shrine_still_uses_race_picker(self):
        room = create_object("typeclasses.rooms.Room", key="Quiet Test Room")
        self.char1.location = room
        out = self._run(CmdPickRace, "pick", "13")
        self.assertEqual(self.char1.location, room)
        self.assertIn("Reincarnate", out)

    def test_return_portal_commands_are_unambiguous(self):
        from commands.gnosis import CmdGnosisTeleport, CmdGnosisReturn
        from evennia.commands.cmdset import CmdSet
        from server.conf.cmdparser import cmdparser

        gate = self._fungal()
        self.char1.location = gate
        cmdset = CmdSet(key="GnosisReturnTest")
        cmdset.add(CmdGnosisTeleport())
        cmdset.add(CmdGnosisReturn())
        for ex in gate.exits:
            cmdset.add(ex.create_exit_cmdset(ex).commands[0])
        for word in ("portal", "return"):
            matches = cmdparser(word, cmdset, self.char1)
            self.assertEqual(len(matches), 1, (word, matches))
            self.assertEqual(matches[0][2].obj.destination, self.shrine)
