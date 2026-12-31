"""Tests for first-session benefit asides."""

import textwrap
import time
from types import SimpleNamespace
from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaCommandTest

from commands.smart_help import CmdSmartHelp
from world import benefit_asides as ba
from world import first_steps


class TestBenefitAsides(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        first_steps.install()
        ba.install()
        self.hall = create_object("typeclasses.rooms.Room", key="Hall of Races")
        self.hall.tags.add("hall_of_races", category="holm_id")
        self.start = self.room("Playbot mapped square", mapped=True)
        self.c = create_object("typeclasses.characters.Character", key="playbot_asides",
                               location=self.hall, home=self.start)
        self.c.db.race = "Unchosen"
        self.c.db.character_creation_pending = True
        self.out = []
        orig = self.c.msg

        def rec(text=None, *a, **kw):
            if isinstance(text, tuple):
                self.out.append(str(text[0]))
            elif isinstance(text, str):
                self.out.append(text)
            return orig(text, *a, **kw)

        self.c.msg = rec
        ba.on_puppet(self.c)

    def room(self, name, mapped=False):
        r = create_object("typeclasses.rooms.Room", key=name)
        r.db.short_desc = "A lichen covered lantern hangs in %s." % name
        if mapped:
            r.db.map_zone = "illium"
            r.db.map_pos = [1, 1]
        return r

    def output(self):
        return "\n".join(self.out)

    def enter(self):
        self.c.db.race = "Human"
        self.out.clear()
        self.c.move_to(self.start, quiet=True)

    def advance(self, seconds=ba.SPACING + 1):
        cd = ba.CooldownHandler(self.c, db_attribute="benefit_asides_cooldown")
        data = self.c.attributes.get(cd.db_attribute)
        if data:
            self.c.attributes.add(cd.db_attribute, {k: v - seconds for k, v in data.items()})

    def seen(self):
        return list(self.c.db.benefit_asides["seen"])

    def look(self):
        self.c.msg(self.c.at_look(self.c.location))

    def test_spread_through_first_session_once(self):
        self.assertNotIn(ba.ASIDES["open"], self.output())
        self.enter()
        out = self.output()
        self.assertIn(ba.ASIDES["open"], out)
        self.assertLess(out.index(ba.ASIDES["open"]), out.index(self.start.key))
        self.assertIn("|154", out)

        wild = self.room("Playbot wild one")
        self.c.move_to(wild, quiet=True)
        self.c.move_to(self.room("Playbot wild two"), quiet=True)
        self.look()
        self.assertEqual(self.seen(), ["open"])

        self.advance()
        self.c.move_to(wild, quiet=True)
        self.assertEqual(self.seen(), ["open", "spatial"])

        self.c.execute_cmd("xyzzyabc")
        self.assertNotIn("typing", self.seen())

        self.advance()
        self.c.move_to(self.room("Playbot wild three"), quiet=True)
        if "words" not in self.seen():
            self.look()
            for i in range(3):
                if "words" in self.seen():
                    break
                self.c.move_to(self.room("Playbot reading %d" % i, mapped=True), quiet=True)
                self.look()
        self.assertIn("words", self.seen())

        self.advance()
        self.out.clear()
        self.c.execute_cmd("xyzzyabc")
        self.assertIn(ba.ASIDES["typing"], self.output())
        self.assertEqual(self.seen(), ["open", "spatial", "words", "typing"])

        self.out.clear()
        self.advance()
        self.c.move_to(self.hall, quiet=True)
        self.c.db.character_creation_pending = True
        self.c.move_to(wild, quiet=True)
        self.look()
        self.c.execute_cmd("xyzzyabc")
        for text in ba.ASIDES.values():
            self.assertNotIn(text, self.output())
        self.assertEqual(len(self.seen()), 4)

    def test_disconnect_grace_and_expiry(self):
        self.enter()
        ba.on_unpuppet(self.c)
        self.assertIsNotNone(self.c.db.benefit_asides["disconnected"])
        ba.on_puppet(self.c)
        self.assertTrue(self.c.db.benefit_asides["active"])

        ba.on_unpuppet(self.c)
        later = time.time() + ba.GRACE + 1
        with mock.patch.object(ba.time, "time", return_value=later):
            ba.on_puppet(self.c)
        self.assertFalse(self.c.db.benefit_asides["active"])
        self.advance()
        self.out.clear()
        self.c.move_to(self.room("Playbot after return"), quiet=True)
        self.c.execute_cmd("xyzzyabc")
        self.assertEqual(self.seen(), ["open"])
        self.assertNotIn("|154", self.output())

    def test_quit_ends_immediately(self):
        from commands.retention_cmds import CmdQuit

        self.enter()
        self.session.puppet = self.c
        self.c.sessions.add(self.session)

        cmd = CmdQuit()
        cmd.session = self.session
        cmd.caller = self.c
        cmd.switches = []

        def disconnect(session, reason=None):
            from evennia.server.signals import SIGNAL_OBJECT_POST_UNPUPPET

            self.c.sessions.remove(session)
            SIGNAL_OBJECT_POST_UNPUPPET.send(sender=self.c, session=session, account=self.account)

        with mock.patch.object(CmdQuit, "account", self.account, create=True),              mock.patch.object(self.account, "disconnect_session_from_account", side_effect=disconnect):
            cmd.func()
        self.assertFalse(self.c.db.benefit_asides["active"])
        ba.on_puppet(self.c)
        self.assertFalse(self.c.db.benefit_asides["active"])
        self.out.clear()
        self.c.cmdset.add_default("commands.default_cmdsets.CharacterCmdSet", persistent=False)
        self.c.execute_cmd("help why")
        for text in ba.ASIDES.values():
            self.assertIn(text, self.output())

    def test_logout_during_creation_prevents_later_opener(self):
        ba.on_unpuppet(self.c)
        with mock.patch.object(ba.time, "time", return_value=time.time() + ba.GRACE + 1):
            ba.on_puppet(self.c)
        self.enter()
        self.assertEqual(self.seen(), [])

    def test_existing_character_not_enrolled(self):
        old = create_object("typeclasses.characters.Character", key="playbot_old", location=self.start)
        old.db.race = "Human"
        old.db.character_creation_finished = True
        ba.on_puppet(old)
        self.assertIsNone(old.db.benefit_asides)

    def test_help_and_text(self):
        self.out.clear()
        helper = CmdSmartHelp()
        helper.caller = self.c
        helper.args = "why"
        helper.func()
        out = self.output()
        for text in ba.ASIDES.values():
            self.assertIn(text, out)
        for text in ba.ASIDES.values():
            lines = textwrap.wrap(text, 38)
            self.assertGreaterEqual(len(lines), 2, text)
            self.assertLessEqual(len(lines), 4, text)
            self.assertNotIn("\n", text)
            self.assertNotIn("\u2014", text)
        self.assertNotIn("\u2013", ba.help_text())
        self.assertEqual(ba.help_dict()["key"], "why")
        self.assertEqual(self.seen(), [])
