from unittest import mock

from evennia.utils.test_resources import EvenniaTest

from commands.default_cmdsets import CharacterCmdSet
from commands.glossary import CmdDefine, CmdMyWords
from world import glossary as G


class GlossaryTests(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char1.key = "builder"
        self.char2.key = "playbot_glossary"
        self.char1.attributes.add(G.ATTR, [])
        self.char2.attributes.add(G.ATTR, [])

    def run_cmd(self, cls, arg="", char=None):
        char = char or self.char1
        out = []
        cmd = cls()
        cmd.caller = char
        cmd.obj = char
        cmd.args = arg
        cmd.cmdstring = cmd.key
        with mock.patch.object(type(char), "msg", lambda _self, text=None, **kw: out.append(text)):
            # Evennia's parse method is not needed for these commands.
            cmd.parse()
            cmd.func()
        return "\n".join(str(x) for x in out)

    def test_commands_registered(self):
        keys = {c.key for c in CharacterCmdSet()}
        self.assertIn("define", keys)
        self.assertIn("mywords", keys)

    def test_english_and_inflections(self):
        self.assertIn("lantern (noun)", self.run_cmd(CmdDefine, "lantern"))
        self.assertEqual(G.lookup("ran")["key"], "run")
        self.assertEqual(G.lookup("mice")["key"], "mouse")
        self.assertEqual(G.lookup("lanterns")["key"], "lantern")

    def test_holm_lexicon(self):
        self.assertEqual(G.lookup("Gnosis")["source"], "holm")
        self.assertEqual(G.lookup("kobolds")["key"], "kobold")
        self.assertNotEqual(G.lookup("ghost", english_only=True)["source"], "holm")
        for key, e in G.lexicon().items():
            self.assertTrue(e["pos"] and e["meaning"] and e["example"], key)
            text = G.render(G.lookup(key))
            self.assertNotIn("|", text)
            self.assertNotIn("\u2013", text)
            self.assertNotIn("\u2014", text)

    def test_cache(self):
        G.lookup("ancient")
        before = G._lookup.cache_info().hits
        G.lookup("Ancient")
        self.assertGreater(G._lookup.cache_info().hits, before)

    def test_save_list_remove_and_privacy(self):
        self.assertIn("Saved", self.run_cmd(CmdDefine, "lantern save"))
        self.assertIn("already", self.run_cmd(CmdDefine, "lantern save"))
        self.run_cmd(CmdDefine, "save save")
        self.run_cmd(CmdDefine, "Gnosis save")
        self.assertEqual(G.saved(self.char1), ["gnosis", "save", "lantern"])
        self.assertEqual(G.saved(self.char2), [])
        self.assertIn("Your saved words (3)", self.run_cmd(CmdMyWords))
        self.assertIn("Removed", self.run_cmd(CmdMyWords, "remove lantern"))
        self.assertNotIn("lantern", G.saved(self.char1))
        self.assertIn("Page 1 of 2", (self._fill_and_show()))

    def _fill_and_show(self):
        for w in ["sword", "dragon", "gold", "river"]:
            G.save(self.char1, w)
        return self.run_cmd(CmdMyWords)

    def test_unknown_and_markup(self):
        self.assertIn("never met", self.run_cmd(CmdDefine, "zzzzqq save"))
        self.assertEqual(G.saved(self.char1), [])
        out = self.run_cmd(CmdDefine, "|rzzzzqq")
        self.assertNotIn("|", out)
        self.assertIn("Type define", self.run_cmd(CmdDefine))

    def test_recent_words(self):
        import sys
        import types
        mod = types.ModuleType("world.literacy_stats")
        mod.recent_uncommon_words = lambda char, limit=5: ["ominous", "willow", "crypt", "moss"]
        with mock.patch.dict(sys.modules, {"world.literacy_stats": mod}):
            out = self.run_cmd(CmdMyWords)
        self.assertIn("Words you met recently:", out)
        for w in ["ominous", "willow", "crypt"]:
            self.assertIn(w, out)
        self.assertNotIn("moss", out)
        empty = types.ModuleType("world.literacy_stats")
        with mock.patch.dict(sys.modules, {"world.literacy_stats": empty}):
            self.assertNotIn("Words you met recently", self.run_cmd(CmdMyWords))

    def test_parser_dispatch(self):
        self.char1.cmdset.add_default(CharacterCmdSet, permanent=False)
        for raw in ["define sword", "define lantern save", "mywords", "words learned", "mywords remove lantern"]:
            with mock.patch.object(type(self.char1), "msg") as msg:
                self.char1.execute_cmd(raw)
                out = "\n".join(str(c.args[0]) if c.args else str(c.kwargs.get("text", "")) for c in msg.call_args_list)
            if raw == "define sword":
                self.assertIn("sword (noun)", out)
            elif raw == "define lantern save":
                self.assertIn("Saved to your words", out)
            elif raw in ("mywords", "words learned"):
                self.assertIn("Your saved words", out)
            else:
                self.assertIn("Removed lantern", out)
