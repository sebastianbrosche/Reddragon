"""Tests for first-time player onboarding (BBSB-260)."""

from evennia.utils.test_resources import EvenniaCommandTest

from commands.first_steps import CmdHints
from world import first_steps as fs


class TestRewrite(EvenniaCommandTest):
    def test_rewrites(self):
        cases = {
            "go north": "north",
            "walk n": "north",
            "head east": "east",
            "go to the south": "south",
            "pick up sword": "get sword",
            "pick up the rusty sword": "get rusty sword",
            "pick sword up": "get sword",
            "look at rat": "look rat",
            "look at the rat": "look rat",
            "examine rat": "look rat",
            "talk to maren": "talk maren",
            "fight rat": "kill rat",
            "what am i carrying": "inventory",
            "where am i": "look",
            "pick human": "pick human",
            "say go north": "say go north",
            "go with human": "go with human",
            "n": "n",
        }
        for raw, want in cases.items():
            self.assertEqual(fs.rewrite_plain_english(raw), want, raw)


class TestHints(EvenniaCommandTest):
    def test_new_character_marked(self):
        self.assertTrue(self.char1.db.first_steps_active)

    def test_hints_progress_and_toggle(self):
        c = self.char1
        c.db.first_steps_active = True
        self.assertIsNotNone(fs.next_hint(c))
        fs.note_input(c, "look")
        self.assertIn("look", fs._done(c))
        fs.note_input(c, "n")
        self.assertIn("move", fs._done(c))
        self.call(CmdHints(), "off", "Hints are off.")
        self.assertFalse(fs.active(c))
        self.call(CmdHints(), "on", "Hints are on.")
        self.assertTrue(fs.active(c))

    def test_suggest(self):
        c = self.char1
        s = fs.suggest(c, "nroth")
        self.assertTrue(s and "north" in s, s)
        s = fs.suggest(c, "invntory")
        self.assertTrue(s and "inventory" in s, s)
        self.assertIsNone(fs.suggest(c, "look"))

    def _run(self, raw):
        msgs = []
        orig = self.char1.msg

        def rec(text=None, *a, **kw):
            if isinstance(text, tuple):
                text = text[0]
            if isinstance(text, str):
                msgs.append(text)
            return orig(text, *a, **kw)

        self.char1.msg = rec
        try:
            self.char1.execute_cmd(raw)
        finally:
            self.char1.msg = orig
        return "\n".join(msgs)

    def test_plain_english_and_typos_live_path(self):
        c = self.char1
        out = self._run("look at Char2")
        self.assertNotIn("no at", out.lower(), out)
        out = self._run("nroth")
        self.assertIn("north?", out, out)
        out = self._run("invntory")
        self.assertIn("inventory", out, out)
        out = self._run("pick up Obj")
        self.assertNotIn("race", out.lower(), out)
        out = self._run("help newbie")
        self.assertIn("HOLM FOR FIRST-TIME PLAYERS", out, out)
        out = self._run("hints")
        self.assertIn("Hints are", out, out)

    def test_line_lengths(self):
        lines = list(fs.WELCOME_LINES) + [x for p in fs.HINTS.values() for x in p]
        lines += [fs.HINT_TAIL] + list(fs.NEWBIE_HELP)
        for line in lines:
            self.assertLessEqual(len(line), 38, line)
            self.assertNotIn("\u2014", line)
            self.assertNotIn("\u2013", line)

class TestLiveInput(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        from evennia.utils.create import create_object

        self.room1.key = "playbot room"
        c = create_object(
            "typeclasses.characters.Character",
            key="playbot_fstest",
            location=self.room1,
            home=self.room1,
        )
        self.c = c
        self.out = []
        orig = c.msg

        def rec(text=None, *a, **kw):
            if isinstance(text, tuple):
                self.out.append(str(text[0]))
            elif isinstance(text, str):
                self.out.append(text)
            return orig(text, *a, **kw)

        c.msg = rec
        from unittest import mock

        self.session.puppet = c

    def send(self, raw):
        from unittest import mock
        from server.conf import inputfuncs

        # Use the real client input function. Route the command handler to
        # the test character as the session's puppet.
        from evennia.server import inputfuncs as base
        from evennia.commands.cmdhandler import cmdhandler

        self.out.clear()

        class FakeSession:
            logged_in = True
            puppet = self.c

        def handler(session, *args, **kwargs):
            return base.cmdhandler(self.c, args[0], callertype="object")

        with mock.patch.object(inputfuncs, "_default_text", handler):
            inputfuncs.text(FakeSession(), raw)
        return "\n".join(self.out)

    def test_client_input_shows_and_retires_hints(self):
        c = self.c
        c.db.first_steps_active = True
        out = self.send("hints")
        self.assertIn("Hints are on", out)
        out = self.send("xyzzyabc")
        self.assertEqual(fs.next_hint(c), "look")
        self.assertTrue(any(h in out for h in fs.HINTS["look"]), out)
        out = self.send("look around")
        self.assertIn("look", fs._done(c))
        self.assertEqual(fs.next_hint(c), "move")
        self.assertIn("out", out)
        self.assertFalse(any(h in out for h in fs.HINTS["look"]), out)
        out = self.send("go out")
        self.assertIn("move", fs._done(c), out)
        self.assertEqual(c.location, self.room2)
        out = self.send("prompt")
        self.assertIn("hp is your health", out)
        self.send("hints off")
        out = self.send("xyzzyabc")
        for pool in fs.HINTS.values():
            for h in pool:
                self.assertNotIn(h, out)
        self.assertFalse(c.ndb._first_steps_live)

    def test_welcome_text(self):
        from server.conf.connection_screens import CONNECTION_SCREEN

        self.assertTrue(CONNECTION_SCREEN.strip().endswith("and your choices actually matter."))
        self.assertIn("|wN|n", CONNECTION_SCREEN)
        self.assertNotIn("\u2014", CONNECTION_SCREEN)
        self.assertNotIn("\u2013", CONNECTION_SCREEN)
