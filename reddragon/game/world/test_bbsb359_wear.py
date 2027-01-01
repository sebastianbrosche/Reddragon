"""Tests for equipment messages in the Islands of Myth style."""

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands import equipment as eq
from world import equipment_display as display
from world.formatting import apply_mud_green


class TestWearMessages(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.location = self.room1
        self.char.db.level = 30
        for obj in list(self.char.contents):
            obj.delete()
        self.msgs = []
        self.char.msg = lambda text=None, **kw: self.msgs.append(str(text[0] if isinstance(text, tuple) else text))

    def item(self, key, slot="torso", **attrs):
        obj = create_object("typeclasses.items.GameItem", key=key, location=self.char)
        obj.db.category = attrs.pop("category", "armor")
        obj.db.slot = slot
        for k, v in attrs.items():
            setattr(obj.db, k, v)
        return obj

    def run_cmd(self, cls, args=""):
        self.msgs.clear()
        cmd = cls()
        cmd.caller = self.char
        cmd.args = args
        cmd.cmdstring = cls.key
        cmd.func()
        return list(self.msgs)

    def lines(self):
        return "\n".join(self.msgs).splitlines()

    def test_single_item_stats_flavour_and_colour(self):
        self.item("Legendary Focus Crystal", "held",
                  stats={"int": 35, "spr": 35, "source": "Schizomycetes", "tp": "10"},
                  wear_message="The crystal begins to hover.")
        out = self.run_cmd(eq.CmdWear, "crystal")
        self.assertEqual(self.lines(), [
            "Your brain feels like a sponge.",
            "Your brain pulses.",
            "The crystal begins to hover.",
            "|g[ Legendary Focus Crystal ]|n: Worn.",
            "You wear Legendary Focus Crystal.",
        ])
        coloured = apply_mud_green(out[0])
        self.assertIn("|g[ Legendary Focus Crystal ]|n|w: Worn.", coloured)

        self.run_cmd(eq.CmdWear, "crystal")
        self.assertFalse(any("]: Worn." in line for line in self.lines()))

        self.run_cmd(eq.CmdRemove, "crystal")
        self.assertEqual(self.lines(), [
            "You are a little confused.",
            "Your brain slows down.",
            "You remove Legendary Focus Crystal.",
        ])

    def test_wear_all_has_one_final_summary(self):
        self.item("Blue satin sleeve", "left arm", stats={"wis": 22, "spr": 9})
        self.item("Plain cloak", "cloak", stats={"base": "no stat bonuses"})
        self.item("Iron belt", "belt", stats={"STR": 2, "DEX": 1, "CON": 0})
        self.item("Second cloak", "cloak", stats={"cha": 4})
        self.run_cmd(eq.CmdWear, "all")
        lines = self.lines()
        worn = [line for line in lines if line.endswith(": Worn.")]
        summaries = [line for line in lines if line.startswith("You wear ")]
        self.assertEqual(len(summaries), 1)
        self.assertEqual(lines[-1], summaries[0])
        self.assertEqual(len(worn), sum(1 for o in self.char.contents if getattr(o, "is_worn", False)))
        self.assertIn("You feel witty.", lines)
        idx = lines.index("|g[ Plain cloak ]|n: Worn.")
        if idx:
            self.assertTrue(lines[idx - 1].endswith(": Worn."), lines)
        for obj in self.char.contents:
            self.assertEqual(("|g[ %s ]|n: Worn." % obj.key) in worn, bool(obj.is_worn))
            if obj.is_worn:
                self.assertIn(obj.key, summaries[0])
        self.assertIn(" and ", summaries[0])

        self.run_cmd(eq.CmdWear, "all")
        self.assertFalse(any("]: Worn." in line or line.startswith("You wear ") for line in self.lines()))

    def test_two_items_summary(self):
        self.item("Silk hat", "head")
        self.item("Silk sash", "belt")
        self.run_cmd(eq.CmdWear, "all")
        summary = self.lines()[-1]
        self.assertIn(summary, ["You wear Silk hat and Silk sash.", "You wear Silk sash and Silk hat."])

    def test_wield_and_unwield(self):
        sword = self.item("Iron sword", "weapon", category="weapon", weapon_type="short blade",
                          damage_bonus=5, stats={"str": 3}, wield_message="The blade rings.")
        self.run_cmd(eq.CmdWield, "sword")
        self.assertTrue(sword.is_wielded, self.msgs)
        self.assertEqual(self.lines(), [
            "You feel stronger.",
            "You feel ready to strike.",
            "The blade rings.",
            "|g[ Iron sword ]|n: Worn.",
            "You wear Iron sword.",
        ])
        self.run_cmd(eq.CmdUnwield, "sword")
        self.assertEqual(self.lines(), [
            "You feel weaker.",
            "You feel less ready to strike.",
            "You unwield Iron sword.",
        ])
        self.run_cmd(eq.CmdWield, "all")
        self.assertEqual(self.lines()[-1], "You wear Iron sword.")
        self.run_cmd(eq.CmdRemove, "all")
        self.assertIn("You feel weaker.", self.lines())

    def test_jewelry_resistances_duplicates_and_penalties(self):
        coat = self.item("Leather coat", stats={
            "armor": 4, "resistances": {"fire": 2, "cold": 1}, "cha": -2,
            "hpmax": 5, "spmax": 3,
        }, armor=4, armor_bonus=4, jewel_bonuses={"STR": 1})
        self.run_cmd(eq.CmdWear, "coat")
        self.assertEqual(self.lines()[:-2], [
            "You feel protected.",
            display.MESSAGES["resist_fire"][0],
            display.MESSAGES["resist_cold"][0],
            display.MESSAGES["cha"][1],
            "Your blood runs warmer.",
            "Your mind hums.",
            "You feel stronger.",
        ])
        self.run_cmd(eq.CmdRemove, "coat")
        self.assertFalse(coat.is_worn)
        self.assertIn(display.MESSAGES["cha"][0], self.lines())
        self.assertEqual(self.lines().count("You feel exposed."), 1)

    def test_every_stat_line_is_short_plain_and_distinct(self):
        required = ["str", "dex", "con", "sta", "int", "wis", "cha", "hp", "sp", "ep",
                    "hpr", "spr", "epr", "armor", "damage", "parry", "dodge", "block"]
        for key in required:
            self.assertIn(key, display.MESSAGES)
        for side in (0, 1):
            seen = set()
            for key, pair in display.MESSAGES.items():
                line = pair[side]
                with self.subTest(stat=key, side=side):
                    self.assertLessEqual(len(line), 36)
                    self.assertFalse(any(c in line for c in "-\u2013\u2014|\x1b"))
                    self.assertNotIn(line, seen)
                    seen.add(line)

    def test_keep_and_unkeep(self):
        a = self.item("Small lodestone", "held", category="general")
        b = self.item("Blue satin sleeve", "arms")
        c = self.item("Old rag", "head")
        self.run_cmd(eq.CmdKeep, "lodestone")
        self.assertEqual(self.lines(), ["|g[ Small lodestone ]|n: Marked kept."])
        self.run_cmd(eq.CmdKeep, "all")
        self.assertEqual(len(self.lines()), 3)
        self.assertIn("|g[ Blue satin sleeve ]|n: Marked kept.", self.lines())
        self.run_cmd(eq.CmdUnkeep, "rag")
        self.assertEqual(self.lines(), ["|g[ Old rag ]|n: No longer kept."])
        self.run_cmd(eq.CmdDrop, "all")
        self.assertEqual(a.location, self.char)
        self.assertEqual(b.location, self.char)
        self.assertEqual(c.location, self.room1)
