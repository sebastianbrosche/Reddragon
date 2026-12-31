"""Tests for HOLM typing and English progress (typing, words)."""

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from evennia.utils.test_resources import EvenniaCommandTest  # noqa: E402

from world import literacy_stats as L  # noqa: E402
from commands.literacy import CmdTyping, CmdWords  # noqa: E402

T0 = 1_800_000_000.0


class LiteracyTests(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        L.install()
        self.char1.attributes.add(L.ATTR, None)
        self.char1.ndb.literacy_pending = None

    def test_counts_commands_chars_and_typos(self):
        c = self.char1
        c.execute_cmd("look")
        c.execute_cmd("flurbnax the thing")
        d = L.snapshot(c)
        self.assertEqual(d["commands"], 2)
        self.assertEqual(d["chars"], len("look") + len("flurbnax the thing"))
        self.assertEqual(d["bad"], 1)
        self.assertEqual(d["ok"], 1)

    def test_chat_speed_sample(self):
        c = self.char1
        L.note_prompt(c, now=T0)
        L.note_input(c, "say the old lighthouse keeper waves at you", now=T0 + 10)
        L.note_result(c, False)
        d = L.snapshot(c)
        self.assertEqual(len(d["speed"]), 1)
        expected = (len("say the old lighthouse keeper waves at you") / 5.0) / (10 / 60.0)
        self.assertAlmostEqual(d["speed"][0], round(expected, 1), places=1)
        self.assertIn("lighthouse", d["used"])

    def test_short_lines_not_timed(self):
        c = self.char1
        L.note_prompt(c, now=T0)
        L.note_input(c, "n", now=T0 + 3)
        self.assertEqual(L.snapshot(c)["speed"], [])

    def test_batch_flush(self):
        c = self.char1
        for i in range(3):
            c.execute_cmd("look")
        self.assertIsNone(c.attributes.get(L.ATTR))
        for i in range(7):
            c.execute_cmd("look")
        self.assertIsNotNone(c.attributes.get(L.ATTR))

    def test_words_read_from_room(self):
        c = self.char1
        c.location.db.desc = "A crumbling parapet overlooks the brackish lagoon."
        c.execute_cmd("look")
        d = L.snapshot(c)
        self.assertIn("parapet", d["read"])
        self.assertIn("brackish", L.recent_uncommon_words(c, 5))

    def test_commands_output_and_width(self):
        out1 = self.call(CmdTyping(), "")
        out2 = self.call(CmdWords(), "")
        for out in (out1, out2):
            for line in out.strip().splitlines():
                self.assertLessEqual(len(line), 38, line)
            self.assertNotIn("\u2014", out)
            self.assertNotIn("\u2013", out)
        print("TYPING:\n" + out1)
        print("WORDS:\n" + out2)

class SessionInputTests(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        L.install()
        c = self.char1
        c.account = self.account
        c.attributes.add(L.ATTR, None)
        c.ndb.literacy_pending = None
        c.ndb._literacy_depth = 0
        self.session.puppet = c

    def send(self, line):
        from evennia.server import inputfuncs

        inputfuncs.text(self.session, line)

    def test_live_client_input_is_tracked(self):
        c = self.char1
        self.send("look")
        self.send("flurbnax the thing")
        L.note_prompt(c, now=time.time() - 10)
        self.send("say the old lighthouse keeper waves at you")
        d = L.snapshot(c)
        self.assertEqual(d["commands"], 3)
        self.assertEqual(d["ok"], 2)
        self.assertEqual(d["bad"], 1)
        self.assertEqual(len(d["speed"]), 1)
        self.assertIn("lighthouse", d["used"])
        out = L.format_words(c)
        self.assertIn("define <word> save", out)
        for line in out.splitlines():
            self.assertLessEqual(len(line), 38, line)
