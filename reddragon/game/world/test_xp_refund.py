"""Tests for the XP refund perk (unlearn)."""
from evennia.utils.test_resources import EvenniaTest

from commands.unlearn import CmdUnlearn
from world import xp_refund as XR


class UnlearnPerkTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.key = "playbot_unlearn"
        self.char.db.char_class = "Wayfarer"
        self.char.db.main_guilds = ["Wayfarer"]
        self.char.db.main_guild_levels = {"Wayfarer": 10}
        self.char.db.guild_level = 10
        self.char.db.level = 12
        self.char.db.xp = 1000
        self.char.db.mastery = {"dodge": 40, "warsong": 20}
        self.char.db.mastery_spent = {"dodge": 800, "warsong": 400}
        self.char.db.guild_menu_learned = {"Wayfarer": ["dodge", "warsong"]}
        self.msgs = []
        self.char.msg = lambda text=None, **kw: self.msgs.append(str(text))

    def run_cmd(self, args):
        cmd = CmdUnlearn()
        cmd.caller = self.char
        cmd.args = args
        cmd.cmdstring = "unlearn"
        cmd.raw_string = "unlearn " + args
        cmd.func()
        return "\n".join(self.msgs)

    def clear_cooldown(self):
        self.char.cooldowns.reset(XR.COOLDOWN_KEY)

    def test_preview_changes_nothing(self):
        out = self.run_cmd("dodge")
        self.assertIn("confirm", out)
        self.assertEqual(self.char.db.mastery["dodge"], 40)
        self.assertEqual(self.char.db.xp, 1000)

    def test_confirm_refunds_75_percent_to_floor(self):
        self.run_cmd("dodge confirm")
        self.assertEqual(self.char.db.mastery["dodge"], 1)
        self.assertEqual(self.char.db.xp, 1000 + 600)
        self.assertNotIn("dodge", self.char.db.mastery_spent)
        self.assertIn("dodge", self.char.db.guild_menu_learned["Wayfarer"])

    def test_cooldown_blocks_second_refund(self):
        self.run_cmd("dodge confirm")
        xp = self.char.db.xp
        out = self.run_cmd("warsong confirm")
        self.assertIn("recently", out)
        self.assertEqual(self.char.db.xp, xp)
        self.assertEqual(self.char.db.mastery["warsong"], 20)

    def test_repeat_cycle_loses_xp(self):
        self.run_cmd("dodge confirm")
        # Train dodge again for the same 800 XP.
        self.char.db.xp -= 800
        self.char.db.mastery["dodge"] = 40
        self.char.db.mastery_spent = {"dodge": 800}
        before = self.char.db.xp
        self.run_cmd("dodge confirm")
        self.assertEqual(self.char.db.xp, before)
        self.clear_cooldown()
        self.run_cmd("dodge confirm")
        # Each cycle gives back 600 of the 800 spent: 200 XP lost.
        self.assertEqual(self.char.db.xp, before + 600)
        self.assertEqual(before + 600, 1600 - 200)

    def test_low_guild_level_refused(self):
        self.char.db.main_guild_levels = {"Wayfarer": 9}
        self.char.db.guild_level = 9
        out = self.run_cmd("dodge confirm")
        self.assertIn("Guild Level 10", out)
        self.assertEqual(self.char.db.mastery["dodge"], 40)

    def test_other_guilds_refused(self):
        for guild in ("Ironbound", "Ashen Fist", "Dawnweaver", "Shapeshifter"):
            self.char.db.char_class = guild
            self.char.db.main_guilds = [guild]
            self.char.db.main_guild_levels = {guild: 20}
            self.char.db.guild_level = 20
            self.assertFalse(XR.has_perk(self.char), guild)
        self.run_cmd("dodge confirm")
        self.assertEqual(self.char.db.xp, 1000)

    def test_mage_and_heathen_at_12(self):
        for guild in ("Arcane Evoker", "Heathen"):
            self.char.db.char_class = guild
            self.char.db.main_guilds = [guild]
            self.char.db.main_guild_levels = {guild: 11}
            self.char.db.guild_level = 11
            self.assertFalse(XR.has_perk(self.char), guild)
            self.char.db.main_guild_levels = {guild: 12}
            self.char.db.guild_level = 12
            self.assertTrue(XR.has_perk(self.char), guild)

    def test_free_practice_gains_not_refunded(self):
        self.char.db.mastery["attack"] = 30
        out = self.run_cmd("attack confirm")
        self.assertIn("practice", out)
        self.assertEqual(self.char.db.xp, 1000)

    def test_floor_blocks_refund(self):
        self.char.db.mastery["dodge"] = 1
        out = self.run_cmd("dodge confirm")
        self.assertIn("lowest", out)
        self.assertEqual(self.char.db.xp, 1000)

    def test_legacy_refused(self):
        self.char.db.prestige_legacies = ["dodge"]
        out = self.run_cmd("dodge confirm")
        self.assertIn("Legacy", out)
        self.assertEqual(self.char.db.mastery["dodge"], 40)

    def test_status_and_pool(self):
        out = self.run_cmd("")
        self.assertIn("75%", out)
        self.assertGreaterEqual(len(XR.UNLEARN_LINES), 20)
        self.assertEqual(len(set(XR.UNLEARN_LINES)), len(XR.UNLEARN_LINES))
        for line in XR.UNLEARN_LINES:
            self.assertNotIn("\u2014", line)
            self.assertNotIn("\u2013", line)
            self.assertEqual(line.count("%s"), 1)
