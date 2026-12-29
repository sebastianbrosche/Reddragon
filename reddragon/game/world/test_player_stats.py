"""Tests for HOLM player statistics (la, xpwho, summary)."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from evennia.utils.test_resources import EvenniaTest  # noqa: E402

from world import player_stats as PS  # noqa: E402

T0 = 1_800_000_000.0


class StatsTestBase(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char1.db.race = "snakeman"
        self.char1.db.lifetime_stats = None
        self.char1.db.xp_history = []
        self.char2.db.lifetime_stats = None
        PS.record_login(self.char1, now=T0)
        PS.record_login(self.char2, now=T0)


class HelperTests(StatsTestBase):
    def test_login_resets_session_keeps_lifetime(self):
        PS.record_xp(self.char1, 500, now=T0 + 10)
        PS.record_login(self.char1, now=T0 + 100)
        life, sess = PS.ensure(self.char1, T0 + 100)
        self.assertEqual(life["exp_earned"], 500)
        self.assertEqual(sess["exp_earned"], 0)
        self.assertEqual(sess["login_ts"], T0 + 100)

    def test_xp_counts_session_and_lifetime_and_history(self):
        PS.record_xp(self.char1, 300, now=T0 + 5)
        PS.record_xp(self.char1, 0, now=T0 + 6)
        PS.record_xp(self.char1, -5, now=T0 + 6)
        life, sess = PS.ensure(self.char1)
        self.assertEqual((life["exp_earned"], sess["exp_earned"]), (300, 300))
        self.assertEqual(len(self.char1.db.xp_history), 1)

    def test_crit_dodge_stun_death_reinc(self):
        PS.record_crit(self.char1, self.char2)
        PS.record_stun(self.char2, self.char1)
        PS.record_dodge(self.char1)
        PS.record_death(self.char1)
        PS.record_reinc(self.char1)
        l1, s1 = PS.ensure(self.char1)
        l2, _ = PS.ensure(self.char2)
        self.assertEqual(l1["crits_inflicted"], 1)
        self.assertEqual(l2["crits_taken"], 1)
        self.assertEqual(l1["stuns_taken"], 1)
        self.assertEqual(l2["stuns_inflicted"], 1)
        self.assertEqual(s1["dodges"], 1)
        self.assertEqual(l1["deaths"], 1)
        self.assertEqual(l1["reincs"], 1)

    def test_monster_side_is_not_tracked(self):
        class Db:
            is_monster = True

        class Mob:
            db = Db()
            has_account = False

        PS.record_crit(self.char1, Mob())
        PS.record_crit(Mob(), self.char1)
        life, _ = PS.ensure(self.char1)
        self.assertEqual(life["crits_inflicted"], 1)
        self.assertEqual(life["crits_taken"], 1)

    def test_playtime_accumulates_on_logout(self):
        PS.record_logout(self.char1, now=T0 + 600)
        self.assertEqual(PS.lifetime_seconds(self.char1, T0 + 900), 600)
        PS.record_logout(self.char1, now=T0 + 999)  # second call does not double count
        self.assertEqual(PS.lifetime_seconds(self.char1, T0 + 999), 600)
        PS.record_login(self.char1, now=T0 + 1000)
        self.assertEqual(PS.session_seconds(self.char1, T0 + 1060), 60)
        self.assertEqual(PS.lifetime_seconds(self.char1, T0 + 1060), 660)


class XpWhoTests(StatsTestBase):
    def test_rolling_buckets(self):
        c = self.char1
        now = T0 + 10000
        PS.record_xp(c, 10, now=now - 600)     # 10 min ago
        PS.record_xp(c, 20, now=now - 2400)    # 40 min ago
        PS.record_xp(c, 40, now=now - 4000)    # ~67 min ago
        PS.record_xp(c, 80, now=now - 6000)    # 100 min ago
        PS.record_xp(c, 999, now=now - 8000)   # older than 2 hours, pruned
        self.assertEqual(PS.xp_buckets(c, now), [10, 30, 70, 150])
        self.assertNotIn(999, [a for _, a in c.db.xp_history])

    def test_rows_sorted_by_120_minutes(self):
        now = T0 + 10000
        PS.record_xp(self.char1, 100, now=now - 60)
        PS.record_xp(self.char2, 5000, now=now - 5000)
        rows = PS.get_xpwho_rows([self.char1, self.char2], now)
        self.assertEqual([r[0] for r in rows], [self.char2.key, self.char1.key])

    def test_format(self):
        now = T0 + 10000
        PS.record_xp(self.char1, 16384, now=now - 60)
        text = PS.format_xpwho([self.char1], now)
        self.assertIn("Exp earned over the last 2 hours", text)
        self.assertIn("30 Minutes", text)
        self.assertIn("120 Minutes", text)
        self.assertIn("16,384", text)
        self.assertIn("+=+=+=", text)
        self.assertRegex(text, r"Next update in \d+m\d\ds\.")

    def test_next_update_countdown(self):
        self.assertEqual(PS.next_update_seconds(1800 * 100 + 579), 1800 - 579)


class SummaryTests(StatsTestBase):
    def test_summary_rows_and_format(self):
        c = self.char1
        PS.record_xp(c, 1200, now=T0 + 60)
        PS.record_crit(c, self.char2)
        PS.record_dodge(c)
        PS.record_death(c)
        data = PS.get_summary_rows(c, T0 + 600)
        labels = [r[0] for r in data["rows"]]
        self.assertEqual(labels, [
            "Experience per minute", "Criticals inflicted", "Criticals taken",
            "Stuns inflicted", "Stuns taken", "Dodges performed", "# deaths", "# reincs",
        ])
        rows = {r[0]: (r[1], r[2]) for r in data["rows"]}
        self.assertEqual(rows["Experience per minute"], (120, 120))
        self.assertEqual(rows["Criticals inflicted"], (1, 1))
        self.assertEqual(rows["# deaths"], (1, 1))
        self.assertEqual(data["login_seconds"], 600)
        text = PS.format_summary(c, T0 + 600)
        self.assertIn("SUMMARY", text)
        self.assertIn("Login time: 10m00s  Exp Earned: 1,200", text)
        self.assertIn("Today's session", text)
        self.assertIn("Total to date", text)
        widths = {len(line) for line in text.split("\n")[2:]}
        self.assertEqual(len(widths), 1, text)


class LookAtTests(StatsTestBase):
    def test_la_me_sheet(self):
        c = self.char1
        c.db.gender = "female"
        c.db.clan = "Loyal Order Of Moose"
        c.db.scars = 1
        c.db.bio = "im in it for the double exp, man."
        text = PS.format_la(c)
        self.assertTrue(text.startswith(PS.LA_BAR))
        self.assertIn("%s the Snakeman" % c.key, text)
        self.assertIn("She is a member of the snakeman race.", text)
        self.assertIn("im in it for the double exp, man.", text)
        self.assertIn("(wearing nothing notable)", text)
        self.assertIn("She has 1 scar.", text)
        self.assertIn("She wears a tattoo of Loyal Order Of Moose.", text)
        self.assertIn("She is in excellent shape.", text)

    def test_health_bands_and_neutral_pronoun(self):
        c = self.char1
        c.db.max_hp = 100
        for hp, phrase in ((100, "excellent shape"), (85, "good shape"), (70, "minor cuts and bruises"),
                           (55, "somewhat hurt"), (40, "not in good shape"), (25, "bad shape"),
                           (10, "very bad shape"), (2, "awful shape")):
            c.db.hp = hp
            self.assertIn(phrase, PS.health_phrase(c, PS._pronouns(c)))
        self.assertEqual(PS._pronouns(c), "They")
        self.assertIn("They are in awful shape.", PS.health_phrase(c, "They"))

    def test_scars_fall_back_to_deaths(self):
        PS.record_death(self.char1)
        PS.record_death(self.char1)
        self.assertIn("have 2 scars.", PS.format_la(self.char1))


class CommandTests(StatsTestBase):
    def _run(self, cmdcls, args=""):
        from evennia.utils import create
        cmd = cmdcls()
        cmd.caller = self.char1
        cmd.args = args
        cmd.cmdstring = cmd.key
        cmd.session = None
        cmd.account = self.account
        out = []
        self.char1.msg = lambda text=None, **kw: out.append(text[0] if isinstance(text, tuple) else text)
        cmd.func()
        return "\n".join(str(o) for o in out)

    def test_commands_registered(self):
        from commands.default_cmdsets import CharacterCmdSet
        from commands.stats_commands import CmdLookAt

        cs = CharacterCmdSet()
        cs.at_cmdset_creation()
        keys = [c.key for c in cs.commands]
        for k in ("la", "xpwho", "summary"):
            self.assertEqual(keys.count(k), 1, k)
        la = [c for c in cs.commands if c.key == "la"][0]
        self.assertIsInstance(la, CmdLookAt)

    def test_la_commands(self):
        from commands.stats_commands import CmdLookAt, CmdSummary, CmdXpWhoStats

        self.assertIn("member of the", self._run(CmdLookAt, ""))
        self.assertIn("member of the", self._run(CmdLookAt, " me"))
        self.char2.db.race = "human"
        self.char2.location = self.char1.location
        self.assertIn("%s the Human" % self.char2.key, self._run(CmdLookAt, " " + self.char2.key))
        self.assertIn("Exp earned over the last 2 hours", self._run(CmdXpWhoStats))
        self.assertIn("SUMMARY", self._run(CmdSummary))


class CombatHookTests(StatsTestBase):
    def test_hooks_present_in_runtime_paths(self):
        import inspect
        from world import combat

        src = inspect.getsource(combat)
        for call in ("record_crit(char, target)", "record_crit(target, char)",
                     "record_dodge(char)", "record_xp(char, xp)", "record_death(char)"):
            self.assertIn(call, src)

    def test_player_death_increments(self):
        from world import combat

        c = self.char1
        combat.ensure_player_stats(c)
        before = PS.ensure(c)[0]["deaths"]
        combat.player_died(c, None)
        self.assertEqual(PS.ensure(c)[0]["deaths"], before + 1)

    def test_monster_kill_records_xp(self):
        from evennia.utils import create
        from world import combat

        mob = create.create_object("typeclasses.monsters.Monster", key="a test rat", location=self.char1.location)
        mob.db.is_monster = True
        mob.db.hp = 0
        mob.db.xp_reward = 77
        mob.db.level = 1
        combat.ensure_player_stats(self.char1)
        before = PS.ensure(self.char1)[0]["exp_earned"]
        combat.monster_died(self.char1, mob)
        after = PS.ensure(self.char1)[0]["exp_earned"]
        self.assertGreater(after, before)
        self.assertTrue(self.char1.db.xp_history)
