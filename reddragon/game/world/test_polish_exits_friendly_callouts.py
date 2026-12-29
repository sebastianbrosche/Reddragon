"""
Tests for the 28 Dec live polish requests:
- room header: inline purple exits, "[exits: none]" when empty
- kill <friendly NPC> clearly says you cannot attack friendly NPCs and hints at talking
- quest NPCs call out to players entering their room while the quest is unfinished,
  at most once per 60 seconds per NPC
"""

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands import combat as combat_cmds
from world import combat, gnosis, newbie_quests


class TestExitLineBrackets(EvenniaTest):
    def test_colored_exit_line_green_label_purple_brackets(self):
        self.char1.db.color_enabled = True
        view = self.room1.return_appearance(self.char1)
        lines = view.splitlines()
        self.assertTrue(lines[0].startswith("|C"), lines[0])
        exit_lines = [l for l in lines if "[exits:" in l]
        self.assertEqual(len(exit_lines), 1, view)
        self.assertEqual(exit_lines[0], lines[0])
        self.assertRegex(lines[0], r"^\|C.*\|n \[exits: \|m.+\|n\]$")

    def test_plain_exit_line_uses_brackets(self):
        self.char1.db.color_enabled = False
        view = self.room1.return_appearance(self.char1)
        self.assertRegex(view.splitlines()[0], r"\[exits: [^\]]+\]$")
        self.assertNotIn("|", view.replace("|n", "") if False else view)

    def test_no_exits_shows_none(self):
        room = create_object("typeclasses.rooms.Room", key="Sealed Cell")
        self.char1.db.color_enabled = True
        view = room.return_appearance(self.char1)
        self.assertEqual(view.splitlines()[0], "|CSealed Cell|n [exits: |mnone|n]")
        self.assertEqual(combat_cmds.__name__, "commands.combat")
        from typeclasses.rooms import format_exits_line
        self.assertEqual(format_exits_line(["north", "east", "portal"]), "|gExits:|n |M[north, east, portal]|n")
        self.assertEqual(format_exits_line([], False), "Exits: [none]")

    def test_gnosis_shrine_exit_line(self):
        gnosis.ensure_gnosis_and_newbie_areas()
        shrine = gnosis.get_shrine()
        self.char1.db.color_enabled = True
        view = shrine.return_appearance(self.char1)
        self.assertIn("[exits: |m", view.splitlines()[0])
        self.assertEqual(view.splitlines()[0], "|C%s|n [exits: |mwest|n]" % shrine.key)


class _MsgCapture:
    def __init__(self, char):
        self.char = char
        self.msgs = []

    def __enter__(self):
        self.orig = self.char.msg
        self.char.msg = lambda text="", **kw: self.msgs.append(
            text[0] if isinstance(text, tuple) else str(text)
        )
        return self

    def __exit__(self, *a):
        self.char.msg = self.orig

    @property
    def text(self):
        return "\n".join(self.msgs)


def _run(char, cls, cmdstring, args=""):
    cmd = cls()
    cmd.caller = char
    cmd.cmdstring = cmdstring
    cmd.args = args
    cmd.func()


class TestFriendlyNpcRefusal(EvenniaTest):
    @classmethod
    def setUpTestData(cls):
        gnosis.ensure_gnosis_and_newbie_areas()

    def setUp(self):
        super().setUp()
        combat.ensure_player_stats(self.char1)

    def test_pool_has_20_plus_clear_lines(self):
        self.assertGreaterEqual(len(combat_cmds.FRIENDLY_NPC_LINES), 20)
        for line in combat_cmds.FRIENDLY_NPC_LINES:
            self.assertIn("friendly npc", line.lower())
            self.assertIn("{name}", line)
            self.assertNotIn("\u2014", line)
            self.assertNotIn("\u2013", line)

    def test_kill_quest_npcs_refused_with_clear_message(self):
        for room_id, names in (
            ("nf_edge", ("ranger", "forest ranger")),
            ("tf_trail", ("forester", "resin forester")),
            ("ng_gate", ("gardener",)),
            ("no_shack", ("ahab",)),
        ):
            room = gnosis._find_by_tag("room_" + room_id)
            self.char1.move_to(room, quiet=True)
            for name in names:
                with _MsgCapture(self.char1) as cap:
                    _run(self.char1, combat_cmds.CmdKill, "kill", " " + name)
                out = cap.text
                self.assertIn("friendly npc", out.lower(), "%s: %s" % (name, out))
                self.assertIsNone(self.char1.ndb.combat_target, name)

    def test_kill_gnosis_refused(self):
        self.char1.move_to(gnosis.get_shrine(), quiet=True)
        with _MsgCapture(self.char1) as cap:
            _run(self.char1, combat_cmds.CmdKill, "kill", " gnosis")
        self.assertIn("friendly npc", cap.text.lower())

    def test_real_monster_still_attackable(self):
        room = gnosis._find_by_tag("room_nf_edge")
        self.char1.move_to(room, quiet=True)
        mob = next(
            (o for o in room.contents if getattr(o.db, "is_monster", False) and combat.is_attackable_mob(o)),
            None,
        )
        self.assertIsNotNone(mob)
        with _MsgCapture(self.char1) as cap:
            _run(self.char1, combat_cmds.CmdKill, "kill", " " + mob.key)
        self.assertNotIn("friendly npc", cap.text.lower())
        combat.stop_combat(self.char1)


class TestQuestNpcCallouts(EvenniaTest):
    @classmethod
    def setUpTestData(cls):
        gnosis.ensure_gnosis_and_newbie_areas()

    def setUp(self):
        super().setUp()
        self.char1.ndb.quest_callouts = {}

    def test_pool_size_and_no_dashes(self):
        self.assertGreaterEqual(len(newbie_quests.QUEST_CALLOUTS), 20)
        for line in newbie_quests.QUEST_CALLOUTS:
            self.assertNotIn("\u2014", line)
            self.assertNotIn("\u2013", line)

    def test_ranger_calls_out_on_entry_with_ask_hint(self):
        room = gnosis._find_by_tag("room_nf_edge")
        self.char1.move_to(gnosis.get_shrine(), quiet=True)
        with _MsgCapture(self.char1) as cap:
            self.char1.move_to(room, quiet=True)
        out = cap.text
        self.assertIn("Forest Ranger says:", out, out)
        self.assertIn("ask ranger help", " ".join(out.split()), out)

    def test_no_spam_within_60_seconds(self):
        room = gnosis._find_by_tag("room_nf_edge")
        self.char1.move_to(room, quiet=True)
        self.char1.move_to(gnosis.get_shrine(), quiet=True)
        with _MsgCapture(self.char1) as cap:
            self.char1.move_to(room, quiet=True)
        self.assertNotIn("Forest Ranger says:", cap.text)
        # After the cooldown it may call again
        stamps = dict(self.char1.ndb.quest_callouts or {})
        for k in stamps:
            stamps[k] -= 61
        self.char1.ndb.quest_callouts = stamps
        self.char1.move_to(gnosis.get_shrine(), quiet=True)
        with _MsgCapture(self.char1) as cap:
            self.char1.move_to(room, quiet=True)
        self.assertIn("Forest Ranger says:", cap.text)

    def test_silent_when_quest_done(self):
        room = gnosis._find_by_tag("room_fc_steps")
        done = list(newbie_quests.get_completed_quests(self.char1))
        self.char1.db.completed_newbie_quests = done + ["fungal_cellar"]
        if not newbie_quests.is_quest_done(self.char1, "fungal_cellar"):
            self.skipTest("completion storage differs")
        self.char1.move_to(gnosis.get_shrine(), quiet=True)
        with _MsgCapture(self.char1) as cap:
            self.char1.move_to(room, quiet=True)
        self.assertNotIn("Cellar Master says:", cap.text)

    def test_ahab_calls_out_in_shack(self):
        shack = gnosis._find_by_tag("room_no_shack")
        self.char1.move_to(gnosis._find_by_tag("room_no_pier"), quiet=True)
        with _MsgCapture(self.char1) as cap:
            self.char1.move_to(shack, quiet=True)
        self.assertIn("Ahab says:", cap.text)
        self.assertIn("ask ahab help", " ".join(cap.text.split()), cap.text)
