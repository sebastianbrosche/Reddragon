"""Audit checks (31 Dec 2026): quest log command, socials alias, say guard, Task Points from quests."""

import json

from evennia.utils.test_resources import EvenniaTest


class TestQuestsSocialAudit(EvenniaTest):
    def _keys(self):
        from commands.default_cmdsets import CharacterCmdSet
        cs = CharacterCmdSet()
        cs.at_cmdset_creation()
        names = set()
        for c in cs.commands:
            names.add(c.key)
            names.update(c.aliases)
        return cs, names

    def test_quests_command_present(self):
        cs, names = self._keys()
        self.assertIn("quests", names)
        self.assertIn("quest", names)
        owner = [c for c in cs.commands if c.key == "quests"]
        self.assertEqual(owner[0].__class__.__name__, "CmdQuests")

    def test_socials_alias(self):
        cs, names = self._keys()
        self.assertIn("socials", names)

    def test_say_survives_missing_gnosis_hook(self):
        from world import gnosis
        hook = getattr(gnosis, "try_gnosis_say", None)
        if hook is not None:
            delattr(gnosis, "try_gnosis_say")
        try:
            self.char1.execute_cmd("say hello there")
        finally:
            if hook is not None:
                gnosis.try_gnosis_say = hook

    def test_quest_tp_once(self):
        from world.quest_tp import award_quest, award_exploration
        self.assertEqual(award_quest(self.char1, "newbie_jensid_land", "minor"), 2)
        self.assertEqual(award_quest(self.char1, "newbie_jensid_land", "minor"), 0)
        self.assertEqual(award_exploration(self.char1, 3), 3)
        rec = json.loads(self.char1.db.tp_record)
        self.assertEqual(rec["tp"], 5)
        self.assertEqual(rec["tp_earned_total"], 5)

    def test_newbie_completion_pays_tp(self):
        from world import newbie_quests
        newbie_quests._complete_quest(self.char1, "jensid_land")
        rec = json.loads(self.char1.db.tp_record)
        self.assertGreater(rec["tp"], 0)
