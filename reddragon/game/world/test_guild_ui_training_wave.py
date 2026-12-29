"""
Tests for HOLM guild UI overhaul, live transcript logging, Character Level vs
score single source of truth, Character Level -> Guild Level gate, progressive
Guild Level 1-10 skill/spell unlocks, mobile <= 36-col formatting, and
Wildchild-calibrated 5% steep training cost curve.

No em dashes or en dashes.
"""

import os
import tempfile

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.playground import CmdAdvance, CmdJoinGuild
from commands.prestige import CmdSkills, CmdTrain
from commands.spells import CmdSpells
from commands.systems import CmdList
from world import combat, guild_menu as GM, guilds as G, live_log, prestige as P, spells


def _max_visible_width(text):
    clean = live_log.strip_all_ansi(text)
    lines = clean.splitlines()
    return max((len(ln) for ln in lines), default=0)


class GuildUITrainingWaveTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char1.db.race = "human"
        self.char1.db.level = 1
        self.char1.db.xp = 0
        self.char1.db.kills = 0
        self.char1.db.silver = 20
        self.char1.db.bronze = 0
        self.char1.db.char_class = "Adventurer"
        self.char1.db.guild_level = 0
        self.char1.db.mastery = {}
        self.char1.db.mastery_spent = {}

        # Guild Hall + Master for Paladin
        self.paladin_hall = create_object("typeclasses.rooms.Room", key="Paladin Guild Hall")
        self.paladin_hall.db.guild_hall_for = "Paladin"
        self.paladin_master = create_object(
            "typeclasses.cityfolk.CityNPC",
            key="Ser Aldric Vance, Guild Master of Paladin",
            location=self.paladin_hall,
        )
        self.paladin_master.db.guild_master_for = "Paladin"

        # Achman's Level Room
        self.achman_room = create_object("typeclasses.rooms.Room", key="Level Room")
        self.achman = create_object(
            "typeclasses.cityfolk.CityNPC",
            key="Achman the Judge",
            location=self.achman_room,
        )
        self.achman.tags.add("achman_judge", category="playground_npc")

    # ---------------------------------------------------------- 1. Live transcript logging
    def test_live_transcript_logging_strips_ansi(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            prev = os.environ.get("HOLM_LIVE_LOG_DIR")
            os.environ["HOLM_LIVE_LOG_DIR"] = tmpdir
            try:
                self.char1.ndb._force_live_log = True
                live_log.log_command(self.char1, "skills")
                self.char1.msg("|gYou are now a |wPaladin|n.\n|cOrder of the Protectors|n")

                comb = live_log.combined_log_path()
                sess = live_log.session_log_path(self.char1.key)
                self.assertTrue(os.path.exists(comb))
                self.assertTrue(os.path.exists(sess))
                with open(comb, "r", encoding="utf-8") as fh:
                    c_txt = fh.read()
                with open(sess, "r", encoding="utf-8") as fh:
                    s_txt = fh.read()
                self.assertIn("> skills", c_txt)
                self.assertIn("< You are now a Paladin.", c_txt)
                self.assertIn("< Order of the Protectors", c_txt)
                self.assertNotIn("|g", c_txt)
                self.assertNotIn("|w", c_txt)
                self.assertNotIn("\x1b[", c_txt)
                self.assertIn("> skills", s_txt)
                self.assertIn("< You are now a Paladin.", s_txt)
            finally:
                if prev is None:
                    os.environ.pop("HOLM_LIVE_LOG_DIR", None)
                else:
                    os.environ["HOLM_LIVE_LOG_DIR"] = prev

    # ---------------------------------------------------------- 2. Level vs score & no train de-level
    def test_score_matches_level_after_advance_and_train(self):
        self.char1.location = self.achman_room
        self.char1.db.level = 1
        self.char1.db.xp = 12000

        # Advance twice: Level 1 -> 2 -> 3
        for _ in range(2):
            cmd = CmdAdvance()
            cmd.caller = self.char1
            cmd.args = ""
            cmd.func()

        self.assertEqual(int(self.char1.db.level), 3)
        sc = combat.score_text(self.char1)
        self.assertRegex(sc, r"Level\s+:\s+3\b")

        # Join Paladin and train attack several times; Character Level must stay 3!
        self.char1.location = self.paladin_hall
        jcmd = CmdJoinGuild()
        jcmd.caller = self.char1
        jcmd.args = "guild"
        jcmd.func()

        for _ in range(4):
            tcmd = CmdTrain()
            tcmd.caller = self.char1
            tcmd.args = "attack"
            tcmd.func()

        self.assertEqual(int(self.char1.db.level), 3)
        self.assertEqual(P.mastery(self.char1, "attack"), 20)
        sc_after = combat.score_text(self.char1)
        self.assertRegex(sc_after, r"Level\s+:\s+3\b")

    # ---------------------------------------------------------- 3. Level 1 join & Guild Level gate + 1-10 unlocks
    def test_join_at_level_1_and_guild_level_gated_by_char_level(self):
        self.char1.location = self.paladin_hall
        self.char1.db.level = 1
        self.char1.db.xp = 500

        # Join at Character Level 1 works and only unlocks Guild Level 1 starter(s)
        msg = GM.join_guild(self.char1, "Paladin", self.paladin_master)
        self.assertEqual(self.char1.db.char_class, "Paladin")
        self.assertEqual(int(self.char1.db.guild_level), 1)
        self.assertIn("You are now a Paladin.", msg)
        self.assertNotIn("(Guild Level 1)", msg)
        self.assertLessEqual(_max_visible_width(msg), 36, "join guild exceeded 36 cols:\n" + msg)

        gl1_skills = P.class_skills(self.char1)
        self.assertGreaterEqual(len(gl1_skills), 1)
        self.assertLessEqual(len(gl1_skills), 2)
        self.assertLess(len(gl1_skills), len(G.GUILDS["Paladin"]["skills"]))

        # Cannot advance to Guild Level 2 while Character Level is still 1
        adv_blocked = GM.advance_guild(self.char1, "Paladin", self.paladin_master)
        self.assertIn("Character Level 2", adv_blocked)
        self.assertEqual(int(self.char1.db.guild_level), 1)
        self.assertLessEqual(_max_visible_width(adv_blocked), 36)

        # Once Character Level is 2, advance guild succeeds and unlocks GL 2 skill
        self.char1.db.level = 2
        adv_ok = GM.advance_guild(self.char1, "Paladin", self.paladin_master)
        self.assertEqual(int(self.char1.db.guild_level), 2)
        self.assertIn("Paladin Guild Level 2!", adv_ok)
        self.assertLessEqual(_max_visible_width(adv_ok), 36, "advance guild exceeded 36 cols:\n" + adv_ok)
        self.assertIn("mace mastery", P.class_skills(self.char1))

    def test_all_guilds_spread_unlocks_across_guild_levels_1_to_10(self):
        for gname, spec in G.GUILDS.items():
            if gname == "Adventurer":
                continue
            rows = GM.guild_abilities(gname)
            self.assertEqual(len(rows), len(set(spec["skills"])), gname)
            gl1 = [ab for ab, lvl in rows if lvl == 1]
            self.assertGreaterEqual(len(gl1), 1, gname)
            self.assertLessEqual(len(gl1), 2, "%s gave too many GL1 starters: %s" % (gname, gl1))
            max_lvl = max(lvl for _, lvl in rows)
            self.assertLessEqual(max_lvl, 10, gname)
            self.assertGreaterEqual(max_lvl, 5, gname)

    # ---------------------------------------------------------- 4 & 5. skills vs spells & list skills/spells <= 36 cols
    def test_skills_and_spells_strictly_separated_and_36_cols(self):
        self.char1.location = self.paladin_hall
        self.char1.db.level = 10
        GM.join_guild(self.char1, "Paladin", self.paladin_master)
        self.char1.db.guild_level = 10

        sk_txt = P.skills_text(self.char1)
        sp_txt = spells.spells_text(self.char1)

        # Skills output has skills and NO spells
        self.assertIn("attack", sk_txt)
        self.assertIn("mace mastery", sk_txt)
        self.assertNotIn("sanctify", sk_txt)
        self.assertNotIn("dawn judgment", sk_txt)
        self.assertLessEqual(_max_visible_width(sk_txt), 36, "skills exceeded 36 cols:\n" + sk_txt)

        # Spells output has spells and NO skills
        self.assertIn("sanctify", sp_txt)
        self.assertIn("dawn judgment", sp_txt)
        self.assertNotIn("attack", sp_txt)
        self.assertNotIn("mace mastery", sp_txt)
        self.assertLessEqual(_max_visible_width(sp_txt), 36, "spells exceeded 36 cols:\n" + sp_txt)

    def test_list_skills_and_list_spells_at_guild_master_36_cols(self):
        self.char1.location = self.paladin_hall
        self.char1.db.level = 1
        self.char1.db.xp = 100
        GM.join_guild(self.char1, "Paladin", self.paladin_master)

        ls_sk = GM.list_mobile_text(self.char1, "Paladin", "skill")
        ls_sp = GM.list_mobile_text(self.char1, "Paladin", "spell")

        self.assertIn("attack", ls_sk)
        self.assertIn("Locked", ls_sk)
        self.assertIn("GL2", ls_sk)
        self.assertNotIn("sanctify", ls_sk)
        self.assertLessEqual(_max_visible_width(ls_sk), 36, "list skills exceeded 36 cols:\n" + ls_sk)

        self.assertIn("sanctify", ls_sp)
        self.assertNotIn("attack", ls_sp)
        self.assertLessEqual(_max_visible_width(ls_sp), 36, "list spells exceeded 36 cols:\n" + ls_sp)

        # Command dispatch via CmdList
        sent = []
        self.char1.msg = lambda text="", **kw: sent.append(str(text))
        lcmd = CmdList()
        lcmd.caller = self.char1
        lcmd.args = "skills"
        lcmd.func()
        self.assertTrue(sent and "Paladin Skills" in sent[-1])

    # ---------------------------------------------------------- 6. Wildchild 5% steep training curve
    def test_wildchild_5pct_steep_training_curve(self):
        self.assertEqual(P.TRAIN_STEP, 5)
        c0 = P.step_cost_5pct(0, ability="attack")
        c50 = P.step_cost_5pct(50, ability="attack")
        c95 = P.step_cost_5pct(95, ability="attack")
        tot_attack = P.full_cost(ability="attack")
        tot_fire_wave = P.full_cost(ability="fire wave")
        tot_dawn = P.full_cost(ability="dawn judgment")

        # Early step affordable at Level 1 (starter rat = 30 XP)
        self.assertGreaterEqual(c0, 20)
        self.assertLessEqual(c0, 40)
        # Steep exponential growth
        self.assertGreater(c50, c0 * 20)
        self.assertGreater(c95, c50 * 15)
        # Total to 100% attack in Level 20-30 range (100K to 250K XP, not 330 XP!)
        self.assertGreaterEqual(tot_attack, 100000)
        self.assertLessEqual(tot_attack, 250000)
        # Higher power tier costs more than basic attack
        self.assertGreater(tot_fire_wave, tot_attack * 2)
        self.assertGreater(tot_dawn, tot_fire_wave)
