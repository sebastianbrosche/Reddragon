from unittest import mock

from evennia.accounts.accounts import DefaultAccount
from evennia.objects.objects import DefaultCharacter
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.quests import CmdTalk
from commands.smart_help import CmdSmartHelp
from commands.targeting import match_candidates
from world import guild_display as GD, guild_reveal, guild_trees_200 as G2
from world import way_of_steel as WS


class BoringOldFighterTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.c = self.char1
        self.c.key = "playbot_boring"
        self.c.db.char_class = "Ironbound"
        self.c.db.level = 40
        self.c.db.guild_level = 20
        self.c.db.main_guild_levels = {"Ironbound": 20}
        self.c.db.xp = 10 ** 12
        self.c.db.steel_paths = {"oathknight": 10, "bulwark": 5}

    def sent(self, fn):
        with mock.patch.object(DefaultCharacter, "msg") as m:
            fn()
        return "\n".join(str(call.kwargs.get("text", call.args[0] if call.args else "")) for call in m.call_args_list)

    def test_display_names(self):
        self.assertEqual(GD.rename_text("Steel Dancer"), "Boring Old Fighter")
        self.assertEqual(GD.rename_text("Blade Dancers"), "Boring Old Fighters")
        self.assertEqual(GD.rename_text("|wSTEEL DANCER|n"), "|wBORING OLD FIGHTER|n")
        self.assertEqual(GD.rename_text("steel dancer"), "boring old fighter")
        self.assertEqual(GD.rename_text("Shapeshifter and Steel Dancer"), "Druid and Boring Old Fighter")
        for old in ("Steel Dancer", "Blade Dancer"):
            self.assertNotIn(old, GD.rename_text(old))
        tree = GD.rename_text(WS.tree_text(self.c))
        self.assertIn("Boring Old Fighter", tree)
        self.assertNotIn("Steel Dancer", tree)
        self.assertIn("Boring Old Fighter", GD.rename_text(G2.format_guild_tree("warrior")))

    def test_unrelated_names_and_keys(self):
        for text in ("Warrior", "Fighter", "Way of Steel", "Dragonfist Fighter", "Ironbound",
                     "Berserker", "blade dance", "an elven blade-dancer", "silent blade-dancers",
                     "steel_dancer", "blade_dancer"):
            self.assertEqual(GD.rename_text(text), text)
        self.assertEqual(GD.rename_text(GD.BEAST_MARK + "Shapeshifter"), "Shapeshifter")

    def test_aliases_and_progress(self):
        for alias in ("Boring Old Fighter", "boring_old_fighter", "Steel Dancer", "Blade Dancer"):
            self.assertEqual(WS.resolve_branch(alias), "steel_dancer")
            self.assertEqual(G2.resolve_guild_key(alias), "blade_dancer")
        self.assertEqual(guild_reveal.tree_key_for("Boring Old Fighter"), "blade_dancer")
        self.assertEqual(WS.resolve_branch("b"), "bulwark")
        self.c.db.steel_paths = {"oathknight": 10, "bulwark": 5, "steel_dancer": 4}
        self.assertEqual(WS.branch_level(self.c, WS.resolve_branch("Boring Old Fighter")), 4)
        self.assertIn("Boring Old Fighter (level 4/", GD.rename_text(WS.tree_text(self.c)))
        self.assertEqual(dict(self.c.db.steel_paths), {"oathknight": 10, "bulwark": 5, "steel_dancer": 4})

    def test_join(self):
        out = self.sent(lambda: self.c.msg(WS.join_branch(self.c, WS.resolve_branch("boring old fighter"))))
        self.assertIn("Boring Old Fighter", out)
        self.assertIn(GD.ZENA_LINES[0], out)
        self.assertEqual(self.c.db.steel_paths["steel_dancer"], 1)
        self.assertNotIn("Boring Old Fighter", dict(self.c.db.steel_paths))

    def test_zena_talk_and_help(self):
        zena = create_object("typeclasses.monsters.Monster", key="Zena, Blade Dancer GM",
                             location=self.c.location)
        self.assertEqual(match_candidates([zena], "boring old fighter"), [zena])
        cmd = CmdTalk()
        cmd.caller = self.c
        cmd.args = "Zena"
        cmd.cmdstring = "talk"
        out = self.sent(cmd.func)
        for line in GD.ZENA_LINES:
            self.assertIn(line, out)
        self.assertEqual(zena.key, "Zena, Blade Dancer GM")

        h = CmdSmartHelp()
        h.caller = self.c
        h.args = "boring old fighter"
        h.cmdstring = "help"
        h.session = self.session
        out = self.sent(h.func)
        self.assertIn("Boring Old Fighter is a Way of Steel weapon specialty", out)

    def test_account_output(self):
        with mock.patch.object(DefaultAccount, "msg") as m:
            self.account.msg("playbot_boring, Steel Dancer")
        self.assertEqual(m.call_args.kwargs["text"], "playbot_boring, Boring Old Fighter")
