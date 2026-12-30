"""
Tests for HOLM retention features: Explorer Rank, LFG and helper,
Double XP celebrations, session summary and fortunes, prompt helper,
screen-reader toggle. No em dashes or en dashes.
"""

import time
from unittest.mock import patch

from evennia.utils.test_resources import EvenniaTest
from evennia.utils import create

from world import explorer_rank, session_summary as S
from commands import retention_cmds as RC


class FakeSession:
    def __init__(self, puppet=None):
        self.protocol_flags = {}
        self.puppet = puppet
        self.sent = []
        self.sessionhandler = None

    def get_puppet(self):
        return self.puppet

    def msg(self, text=None, **kwargs):
        self.sent.append(text)


def _capture(char):
    out = []
    char.msg = lambda text=None, *a, **k: out.append(text[0] if isinstance(text, tuple) else text)
    return out


class RetentionBase(EvenniaTest):
    def setUp(self):
        super().setUp()
        S.clear_double_xp()


class ExplorerRankTests(RetentionBase):
    def test_tracking_counts_unique_rooms(self):
        c = self.char1
        c.db.rooms_explored = None
        c.db.explored_rooms = None
        c.location = self.room1
        explorer_rank.sync(c)
        c.location = self.room2
        explorer_rank.sync(c)
        explorer_rank.sync(c)
        ids = explorer_rank.explored_ids(c)
        self.assertIn(self.room1.id, ids)
        self.assertIn(self.room2.id, ids)
        self.assertEqual(sorted(c.db.explored_rooms), sorted(ids))

    def test_rank_tiers(self):
        self.assertEqual(explorer_rank.rank_for(0), "Lost Tourist")
        self.assertEqual(explorer_rank.rank_for(25), "Pathfinder")
        self.assertEqual(explorer_rank.rank_for(5000), "Legend of the Roads")
        self.assertEqual(explorer_rank.next_milestone(26)[0], 50)

    def test_milestone_reward_once(self):
        c = self.char1
        c.db.gold = 0
        c.db.xp = 0
        c.db.explorer_milestones = None
        c.db.rooms_explored = list(range(100000, 100030))
        c.db.explored_rooms = None
        out = _capture(c)
        awarded = explorer_rank.check_milestones(c)
        self.assertEqual(awarded, [25])
        self.assertEqual(c.db.gold, 5)
        self.assertGreater(c.db.xp, 0)
        self.assertEqual(explorer_rank.check_milestones(c), [])
        self.assertEqual(c.db.gold, 5)
        self.assertTrue(any("Explorer milestone" in str(x) for x in out))

    def test_explore_command_text(self):
        c = self.char1
        text = explorer_rank.explore_text(c)
        for bit in ("EXPLORER RANK", "Unique rooms visited", "World explored", "Rank:"):
            self.assertIn(bit, text)
        out = _capture(c)
        cmd = RC.CmdExplore()
        cmd.caller = c
        cmd.args = ""
        cmd.func()
        self.assertTrue(any("EXPLORER RANK" in str(x) for x in out))

    def test_leaderboard_sorted(self):
        a, b = self.char1, self.char2
        a.db.rooms_explored = list(range(1, 40))
        a.db.explored_rooms = None
        b.db.rooms_explored = list(range(1, 90))
        b.db.explored_rooms = None
        rows = explorer_rank.leaderboard()
        names = [n for _, n in rows]
        self.assertLess(names.index(b.key), names.index(a.key))
        text = explorer_rank.leaderboard_text(a)
        self.assertIn("EXPLORERS OF HOLM", text)
        self.assertIn("(you)", text)


class SocialTests(RetentionBase):
    def _online(self, *chars):
        return patch("evennia.server.sessionhandler.SESSIONS.get_sessions",
                     return_value=[FakeSession(c) for c in chars])

    def test_lfg_toggle_and_note(self):
        c = self.char1
        S.set_lfg(c, "Gossamer Swamp L18")
        self.assertTrue(c.db.lfg)
        self.assertEqual(c.db.lfg_note, "Gossamer Swamp L18")
        S.set_lfg(c, "")
        self.assertFalse(c.db.lfg)
        S.set_lfg(c, "on")
        self.assertTrue(c.db.lfg)
        S.set_lfg(c, "off")
        self.assertFalse(c.db.lfg)

    def test_helper_toggle(self):
        c = self.char1
        c.db.helper = False
        S.set_helper(c, "")
        self.assertTrue(c.db.helper)
        S.set_helper(c, "")
        self.assertFalse(c.db.helper)
        S.set_helper(c, "on")
        self.assertTrue(c.db.helper)
        S.set_helper(c, "off")
        self.assertFalse(c.db.helper)

    def test_who_filters(self):
        a, b = self.char1, self.char2
        a.db.lfg = True
        a.db.lfg_note = "Swamp L18"
        a.db.helper = False
        b.db.lfg = False
        b.db.helper = True
        with self._online(a, b):
            lfg = S.who_filtered("lfg")
            hlp = S.who_filtered("helper")
        self.assertIn(a.key, lfg)
        self.assertNotIn(b.key, lfg)
        self.assertIn("Swamp L18", lfg)
        self.assertIn(b.key, hlp)
        self.assertNotIn(a.key + ",", hlp)

    def test_who_command_routes_filters(self):
        a = self.char1
        a.db.lfg = True
        cmd = RC.CmdWho()
        cmd.caller = a
        cmd.args = " lfg"
        out = []
        cmd.msg = lambda text=None, **k: out.append(text)
        with self._online(a):
            cmd.func()
        self.assertIn("LOOKING FOR GROUP", str(out[0]))


class DoubleXpTests(RetentionBase):
    def test_start_and_multiplier(self):
        self.assertEqual(S.xp_multiplier(), 1.0)
        sent = []
        with patch.object(S, "broadcast", side_effect=lambda t: sent.append(t)):
            S.start_double_xp(self.char1, "reached level 10")
        self.assertEqual(S.xp_multiplier(), 2.0)
        self.assertEqual(S.apply_xp_multiplier(50), 100)
        self.assertIn("Double XP", sent[0])
        self.assertIn("reached level 10", S.double_xp_status())
        self.assertFalse(S.double_xp_active(time.time() + S.DOUBLE_XP_SECONDS + 5))

    def test_level_milestones(self):
        c = self.char1
        c.db.level = 3
        c.db.doublexp_levels_seen = None
        self.assertEqual(S.check_level_milestones(c), [])
        c.db.level = 10
        with patch.object(S, "broadcast"):
            self.assertEqual(S.check_level_milestones(c), [10])
            self.assertEqual(S.check_level_milestones(c), [])
        self.assertTrue(S.double_xp_active())

    def test_first_boss_kill(self):
        boss = create.create_object("typeclasses.characters.Character", key="Test Boss", location=self.room1)
        boss.db.is_boss = True
        c = self.char1
        c.db.bosses_slain = None
        with patch.object(S, "broadcast"):
            self.assertTrue(S.check_boss_kill(c, boss))
            self.assertFalse(S.check_boss_kill(c, boss))
        self.assertFalse(S.is_boss(self.char2))

    def test_wrapper_doubles_kill_xp(self):
        c = self.char1
        c.db.xp = 100

        def fake(char, target, *a, **k):
            char.db.xp = int(char.db.xp) + 40

        _capture(c)
        with patch.object(S, "broadcast"):
            S.start_double_xp(c, "reached level 20")
        with patch.object(S, "_online_characters", return_value=[c]):
            S.on_monster_died(fake, c, self.char2, (), {})
        self.assertEqual(c.db.xp, 180)


class SessionSummaryTests(RetentionBase):
    def test_fortune_pool(self):
        self.assertGreaterEqual(len(S.FORTUNES), 24)
        self.assertEqual(len(set(S.FORTUNES)), len(S.FORTUNES))
        for f in S.FORTUNES:
            self.assertNotIn("|", f)

    def test_summary_lines(self):
        c = self.char1
        now = time.time()
        c.db.kills = 2
        c.db.gold = 10
        S.start_session(c, now=now - 600)
        c.db.kills = 5
        c.db.gold = 17
        c.db.xp_history = [(now - 300, 120), (now - 5000, 999)]
        text = S.session_summary(c, now=now)
        self.assertIn("SESSION SUMMARY", text)
        self.assertIn("Time played: 10m 00s", text)
        self.assertIn("XP earned: 120", text)
        self.assertIn("Gold earned: 7", text)
        self.assertIn("Monsters slain: 3", text)
        self.assertIn("New rooms explored:", text)
        self.assertTrue(any(f in text for f in S.FORTUNES))


class PromptAndScreenreaderTests(RetentionBase):
    def test_zone_tags(self):
        r = self.room1
        r.db.safe = True
        self.assertEqual(S.zone_tag(r), "[SAFE]")
        r.db.safe = False
        r.db.area_id = "somewhere"
        self.assertEqual(S.zone_tag(r), "[WILD]")
        r.db.area_id = "gossamer_swamp"
        self.assertEqual(S.zone_tag(r), "[PARTY]")
        r.db.area_id = "cockroach_lair"
        self.assertEqual(S.zone_tag(r), "[LAIR]")

    def test_tnl_and_prompt(self):
        from world import combat

        c = self.char1
        combat.ensure_player_stats(c)
        c.db.level = 5
        need = combat.xp_to_next(5)
        c.db.xp = need // 2
        self.assertAlmostEqual(S.tnl_pct(c), 100.0 * (need // 2) / need, places=3)
        p = S.prompt_text(c)
        self.assertIn("%tnl", p)
        self.assertTrue(p.startswith("["))
        self.assertLessEqual(len(p), 38)

    def test_screenreader_toggle(self):
        sess = FakeSession()
        cmd = RC.CmdScreenreader()
        cmd.caller = self.char1
        cmd.session = sess
        out = _capture(self.char1)
        cmd.args = " on"
        cmd.func()
        self.assertTrue(sess.protocol_flags["SCREENREADER"])
        self.assertIn("on", str(out[-1]))
        cmd.args = " off"
        cmd.func()
        self.assertFalse(sess.protocol_flags["SCREENREADER"])

    def test_commands_registered(self):
        from commands.default_cmdsets import CharacterCmdSet

        cs = CharacterCmdSet()
        keys = set(c.key for c in cs.commands)
        for k in ("explore", "explorers", "lfg", "helper", "who", "doublexp", "session", "prompt", "screenreader"):
            self.assertIn(k, keys)


class DashTests(RetentionBase):
    def test_no_em_or_en_dashes(self):
        import os

        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for rel in ("world/explorer_rank.py", "world/session_summary.py",
                    "commands/retention_cmds.py", "world/test_retention_features.py"):
            with open(os.path.join(base, rel), encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn("\u2014", text, rel)
            self.assertNotIn("\u2013", text, rel)
        for f in S.FORTUNES:
            self.assertNotIn("\u2014", f)
            self.assertNotIn("\u2013", f)
