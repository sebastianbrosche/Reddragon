"""Islands of Myth combat blocks and reporter."""

import os
import re

from evennia.utils import ansi
from evennia.utils.create import create_object

from commands.preferences import strip_ansi_markup
from world import combat, spells
from world import test_combat_report_wounds as base
from world.formatting import apply_mud_green


def rendered(text):
    return ansi.parse_ansi(apply_mud_green(text))


def visible(text):
    return ansi.strip_raw_ansi(rendered(text))


class TestIoMCombatDisplay(base.TestCombatReportWounds):
    # The inherited tests are removed below to avoid running them twice.
    pass


for _name in list(vars(base.TestCombatReportWounds)):
    if _name.startswith("test_"):
        setattr(TestIoMCombatDisplay, _name, None)


class TestCombatDisplay(TestIoMCombatDisplay):
    def setUp(self):
        super().setUp()
        self.char.key = "Sebbe"
        self.char.db.sp = self.char.db.max_sp = 100
        self.char.db.ep = self.char.db.max_ep = 100

    def test_defaults_and_independent_persistence(self):
        fresh = create_object("typeclasses.characters.Character", key="Newfighter", location=self.room1)
        for obj in (fresh, self.char):
            if obj is self.char:
                obj.db.combat_settings = {"attack": False, "report": False, "blocks": False, "reporter": False}
            s = combat.settings(obj)
            self.assertTrue(s["blocks"])
            self.assertTrue(s["report"])
            self.assertTrue(s["reporter"])
        self.assertFalse(combat.settings(self.char)["attack"])

        self.command("blocks off")
        s = combat.settings(self.char)
        self.assertFalse(s["blocks"])
        self.assertTrue(s["reporter"])
        self.command("reporting off")
        self.command("blocks on")
        s = combat.settings(self.char)
        self.assertTrue(s["blocks"])
        self.assertFalse(s["reporter"])
        self.command("status on")
        self.assertTrue(combat.settings(self.char)["reporter"])

    def test_all_condition_colors(self):
        frog = self.mob()
        cases = [
            (100, "|g", "is in excellent condition"),
            (99, "|g", "is in good condition"),
            (80, "|g", "is in good condition"),
            (79, "|b", "has some minor cuts"),
            (65, "|b", "has some minor cuts"),
            (64, "|y", "is somewhat hurt"),
            (50, "|y", "is somewhat hurt"),
            (49, "|y", "is not in good shape"),
            (35, "|y", "is not in good shape"),
            (34, "|m", "is in bad shape"),
            (20, "|m", "is in bad shape"),
            (19, "|r", "is in very bad shape"),
            (5, "|r", "is in very bad shape"),
            (4, "|r", "is in awful condition"),
        ]
        s = combat.settings(self.char)
        for hp, color, phrase in cases:
            with self.subTest(hp=hp):
                self.set_hp(self.char, hp)
                self.set_hp(frog, hp)
                hit = combat._hit_line("You", "frog", "hits", "", 6, 120, s, False,
                                       attacker=self.char, defender=frog)
                self.assertIn("|rA|n", hit)
                self.assertIn("/|bD|n", hit)
                self.assertTrue(visible(hit).startswith("[ 4] A/D (  6%) You "), visible(hit))
                report = combat.combat_report_line(self.char, [frog])
                self.assertIn("[Sebbe]: %s%s.|n" % (color, phrase), report)
                self.assertIn("[Frog]: %s%s.|n" % (color, phrase), report)

    def test_actual_outgoing_and_incoming_hits(self):
        frog = self.mob()
        self.set_hp(self.char, 70)
        self.set_hp(frog, 1000, 1000)
        _, hits, out = self.attack("player", frog, [0.99])
        self.assertEqual(hits, 1)
        self.assertIn("|rA|n", out)
        self.assertIn("/|bD|n", out)

        _, hits, out = self.attack("monster", frog, [0.99])
        self.assertEqual(hits, 1)
        self.assertIn("A/D", visible(out))

        for kind in ("player", "monster"):
            self.set_hp(self.char, 5)
            _, hits, out = self.attack(kind, frog, [0.99, 0.0])
            if kind == "monster" and "hits you" in visible(out):
                self.assertIn("A/D", visible(out))
            else:
                self.assertNotIn("A/D", visible(out))

        self.set_hp(self.char, 100)
        self.set_hp(frog, 1000, 1000)
        spell = spells._damage_line(self.char, frog, 10, "fire wave")
        self.assertRegex(visible(spell), r"^\[ 5\] A/D \(\s*1%\) You hit ")

        self.command("blocks off")
        self.set_hp(frog, 1000, 1000)
        _, hits, out = self.attack("player", frog, [0.99])
        self.assertEqual(hits, 1)
        self.assertNotIn("A/D", visible(out))
        self.assertNotIn("A/D", visible(spells._damage_line(self.char, frog, 10, "fire wave")))

    def test_rendered_resources_and_plain_names(self):
        frog = self.mob()
        self.set_hp(self.char, 1844, 2234)
        self.char.db.sp = 7598
        self.char.db.max_sp = 7598
        self.char.db.ep = 1802
        self.char.db.max_ep = 1802
        report = combat.combat_report_line(self.char, [frog])
        text = "Before.\n" + report + "\nAfter."
        out = rendered(text)
        plain = ansi.strip_raw_ansi(out)
        self.assertIn("HP: 1844|2234 SP: 7598|7598 EP: 1802|1802\n[Sebbe]: ", plain)
        self.assertIn("\x1b[0m[Sebbe]: \x1b[1m\x1b[32m", out)
        self.assertTrue(plain.endswith("After."))
        self.assertIn("HP: 1844|2234 SP: 7598|7598 EP: 1802|1802", strip_ansi_markup(text))
        self.assertIn("HP: 1844|2234 SP: 7598|7598 EP: 1802|1802", strip_ansi_markup(apply_mud_green(text)))

    def test_two_rounds_sample(self):
        frog = self.mob("sheep")
        self.set_hp(self.char, 120, 120)
        self.set_hp(frog, 100, 100)
        frog.db.dmg_min = frog.db.dmg_max = 20
        samples = []
        for i in range(2):
            if i == 1:
                self.set_hp(self.char, 72, 120)
                frog.db.hp = 30
                frog.db.dmg_min = frog.db.dmg_max = 20
            self.char.ndb.combat_target = frog
            self.char.ndb.engaged_mobs = [frog]
            self.msgs.clear()
            s = combat.settings(self.char)
            dmg = 22
            frog.db.hp = int(frog.db.hp) - dmg
            own = combat._hit_line("You", "sheep", "lightly hits", "", dmg, 100, s, False,
                                   target=frog, attacker=self.char, defender=frog)
            self.char.db.hp = int(self.char.db.hp) - 10
            incoming = combat._hit_line("Sheep", "you", "scratches", "", 10, 120, s, False,
                                        attacker=frog, defender=self.char)
            from unittest import mock
            with mock.patch.object(combat, "_player_attacks", return_value=([own], 1)), \
                 mock.patch.object(combat, "_monster_attacks", return_value=([incoming], 1)), \
                 mock.patch("world.hell_overhaul.check_wimpy", return_value=False):
                combat._combat_round(self.char)
            samples.append(visible(self.text()))
        sample = "\n".join(samples)
        self.assertEqual(sample.count("A/D"), 4, sample)
        self.assertEqual(sample.count("[Sebbe]:"), 2, sample)
        path = os.environ.get("COMBAT_SAMPLE_PATH")
        if path:
            with open(path, "w") as f:
                f.write(sample)
