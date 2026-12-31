"""Tests for the HOLM lore quest chains."""
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.quests import CmdQuests, CmdTalk
from world import lore_quest_engine as LQ


def run(char, cmd, args="", cmdstring=None):
    msgs = []
    char.msg = lambda text=None, **kw: msgs.append(text[0] if isinstance(text, tuple) else text)
    c = cmd()
    c.caller = char
    c.args = args
    c.cmdstring = cmdstring or cmd.key
    c.raw_string = "%s %s" % (c.cmdstring, args)
    c.func()
    return "\n".join(str(m) for m in msgs if m)


class TestLoreQuests(EvenniaTest):
    def setUp(self):
        super().setUp()
        LQ.load(force=True)
        self.c = self.char1
        self.c.db.level = 5
        self.guild = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        self.maren = create_object("typeclasses.characters.Character", key="Maren Vale, Keeper of the Guild Hearth",
                                   location=self.guild)
        self.cathedral = create_object("typeclasses.rooms.Room", key="Cathedral of Valenholm")
        self.aldric = create_object("typeclasses.characters.Character", key="Prelate Aldric", location=self.cathedral)
        self.c.location = self.guild

    def test_loads_builtin_and_lore_yaml(self):
        quests = LQ.load(force=True)
        self.assertIn("steel_harbour_guard", quests)
        lore = [k for k in quests if k.startswith("q_")]
        self.assertGreaterEqual(len(lore), 40)
        for q in quests.values():
            self.assertTrue(q["steps"], q["key"])
            for s in q["steps"]:
                self.assertIn(s["type"], LQ.STEP_TYPES)

    def test_steel_chain_hints_paladin_master(self):
        out = run(self.c, CmdTalk, "maren about harbour guard")
        self.assertEqual(LQ.quest_status(self.c, "steel_harbour_guard"), "active")
        self.c.move_to(self.cathedral, quiet=True)
        LQ.on_enter(self.c, self.cathedral)
        run(self.c, CmdTalk, "aldric about the guard")
        self.assertEqual(LQ.quest_status(self.c, "steel_harbour_guard"), "complete")
        self.assertIn("way_of_steel", LQ.unlocked_lore(self.c))
        self.assertEqual(LQ.quest_status(self.c, "steel_paladin_vigil"), "active")
        run(self.c, CmdTalk, "aldric about vigil")
        LQ.on_say(self.c, "light returns")
        run(self.c, CmdTalk, "aldric")
        self.assertEqual(LQ.quest_status(self.c, "steel_paladin_vigil"), "complete")
        self.assertIn("way_of_steel", LQ.unlocked_lore(self.c))
        journal = " ".join(run(self.c, CmdQuests, "", "journal").split())
        self.assertIn("Ser Aldric Vance", journal)
        self.assertIn("Paladin Guild Hall", journal)
        detail = run(self.c, CmdQuests, "paladin vigil", "quest")
        self.assertIn("complete", detail)
        log = run(self.c, CmdQuests, "", "quests")
        self.assertIn("Lore quests", log)

    def test_lore_yaml_quest_unlocks_lore(self):
        callen = create_object("typeclasses.characters.Character",
                               key="Master Callen Mere, Cartographers' Guild Master", location=self.guild)
        run(self.c, CmdTalk, "callen about the flood")
        self.assertIn(LQ.quest_status(self.c, "q_flood_breath"), ("active", "complete"))
        for _ in range(6):
            run(self.c, CmdTalk, "callen about the flood")
            run(self.c, CmdTalk, "callen")
        self.assertEqual(LQ.quest_status(self.c, "q_flood_breath"), "complete")
        self.assertIn("flood", LQ.unlocked_lore(self.c))
        self.assertTrue(LQ.hints(self.c))
        from commands.lore import CmdLore

        text = run(self.c, CmdLore, "flood", "lore")
        self.assertIn("What you learned:", text)

    def test_xp_never_a_shortcut(self):
        from world import combat

        q = {"rewards": {"xp": 10 ** 9}}
        self.assertLessEqual(LQ._xp_reward(self.c, q), combat.xp_to_next(5) * LQ.XP_SHARE)

    def test_no_dashes_and_phone_width(self):
        self.c.db.lore_hints = [{"id": "x", "kind": "guild_master", "quest": "q",
                                 "text": "Ser Aldric Vance trains the Paladins in the Paladin Guild Hall off the Portal Room."}]
        text = LQ.journal_text(self.c)
        self.assertNotIn("\u2014", text)
        self.assertNotIn("\u2013", text)
        for line in text.split("\n"):
            self.assertLessEqual(len(line), 40)

    def test_missing_giver_falls_back_to_valenholm_storyteller(self):
        # The ogre exile giver does not exist in the world, so Maren tells it.
        self.c.db.lore_quest_state = {"q_verdant_garden": {"status": "complete", "step": 3, "count": 0}}
        run(self.c, CmdTalk, "maren about ogre feud")
        self.assertIn(LQ.quest_status(self.c, "q_ogre_feud"), ("active", "complete"))
        for _ in range(4):
            run(self.c, CmdTalk, "maren")
        self.assertEqual(LQ.quest_status(self.c, "q_ogre_feud"), "complete")
        self.assertIn("ogres", LQ.unlocked_lore(self.c))

    def test_every_lore_topic_has_a_quest(self):
        from world import lore

        covered = set()
        for q in LQ.load(force=True).values():
            covered.update(q["rewards"].get("lore", []))
        missing = [k for k in lore.ENTRIES if k not in covered]
        self.assertEqual(missing, [])
