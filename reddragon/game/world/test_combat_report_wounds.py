"""Combat round reports and wound penalties."""

import random
from contextlib import ExitStack
from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands import combat as cmd_combat
from world import combat


class TestCombatReportWounds(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.location = self.room1
        self.char.db.level = 5
        combat.ensure_player_stats(self.char)
        self.char.db.combat_settings = dict(combat.DEFAULT_COMBAT_SETTINGS)
        self.set_hp(self.char, 100)
        self.msgs = []
        self.char.msg = lambda text=None, **kw: self.msgs.append(text[0] if isinstance(text, tuple) else text)
        state = random.getstate()
        self.addCleanup(random.setstate, state)
        random.seed(29)

    def tearDown(self):
        combat.stop_combat(self.char)
        super().tearDown()

    def set_hp(self, obj, hp, maximum=100):
        obj.db.max_hp = maximum
        obj.db.hp = hp

    def mob(self, name="frog"):
        m = create_object("typeclasses.monsters.Monster", key="a " + name, location=self.room1)
        m.db.is_monster = True
        m.db.short_name = name
        m.db.level = 5
        self.set_hp(m, 100)
        m.db.dmg_min = 10
        m.db.dmg_max = 10
        m.db.xp_reward = 5
        return m

    def text(self):
        return "\n".join(str(m) for m in self.msgs if m is not None)

    def command(self, args=""):
        self.msgs.clear()
        cmd = cmd_combat.CmdCombat()
        cmd.caller = self.char
        cmd.args = args
        cmd.cmdstring = "combat"
        cmd.func()
        return self.text()

    def play_round(self, foes, report=None):
        self.char.ndb.combat_target = foes[0]
        self.char.ndb.engaged_mobs = list(foes)
        self.msgs.clear()
        with mock.patch.object(combat, "_player_attacks", return_value=(["Player swing."], 1)), \
                mock.patch.object(combat, "_monster_attacks", return_value=(["Monster swing."], 0)), \
                mock.patch("world.hell_overhaul.check_wimpy", return_value=False):
            combat._combat_round(self.char)
        return self.text()

    def test_default_on_for_new_and_existing_characters(self):
        self.char.db.combat_settings = None
        self.assertTrue(combat.settings(self.char)["report"])
        self.char.db.combat_settings = {"attack": True, "blocks": False, "reporter": False}
        self.assertTrue(combat.settings(self.char)["report"])
        self.assertIn("Combat status", self.command())

    def test_all_command_aliases_toggle_same_report(self):
        for word in ("report", "reporting", "reporter", "status", "hp", "percentage"):
            for value in ("off", "on"):
                out = self.command(" %s %s" % (word, value))
                self.assertEqual(combat.settings(self.char)["report"], value == "on", (word, value, out))
                shown = self.command()
                self.assertTrue(shown.startswith("Combat settings:"))
                row = [line for line in shown.splitlines() if line.startswith("Combat status")][0]
                self.assertTrue(row.endswith("On" if value == "on" else "Off"), shown)
        self.command(" REPORT   OFF ")
        self.assertFalse(combat.settings(self.char)["report"])

    def test_command_is_registered(self):
        from commands.default_cmdsets import CharacterCmdSet
        cs = CharacterCmdSet()
        cs.at_cmdset_creation()
        found = [c for c in cs if c.key == "combat"]
        self.assertTrue(found)
        self.assertIsInstance(found[0], cmd_combat.CmdCombat)

    def test_report_single_multiple_and_ladder(self):
        frog, goose = self.mob("frog"), self.mob("goose")
        self.set_hp(self.char, 54, 80)
        frog.db.hp = 20
        lines = combat.combat_report_line(self.char, [frog]).splitlines()
        self.assertTrue(lines[0].startswith("HP: 54||80 SP: "), lines)
        self.assertEqual(lines[1:], [
            "[%s]: |bhas some minor cuts and bruises.|n" % self.char.key,
            "[Frog]: |mis in bad shape.|n",
        ])
        goose.db.hp = 100
        lines = combat.combat_report_line(self.char, [frog, goose]).splitlines()
        self.assertEqual(lines[2:], [
            "[Frog]: |mis in bad shape.|n",
            "[Goose]: |gis in excellent condition.|n",
        ])
        goose.db.hp = 3
        self.assertIn("[Goose]: |ris in awful condition.|n", combat.combat_report_line(self.char, [goose]))
        goose.db.hp = 0
        self.assertNotIn("Goose", combat.combat_report_line(self.char, [frog, goose]))

    def test_report_follows_round_and_can_be_disabled(self):
        foes = [self.mob("frog"), self.mob("goose")]
        out = self.play_round(foes)
        self.assertEqual(out.count("HP: "), 1, out)
        self.assertLess(out.index("Player swing."), out.index("HP: 100||100"))
        self.assertLess(out.index("Monster swing."), out.index("[Frog]:"))
        self.assertIn("[Frog]: |gis in excellent condition.|n\n[Goose]: |gis in excellent condition.|n", out)
        self.command(" report off")
        out = self.play_round(foes)
        self.assertNotIn("[Frog]:", out)

    def test_heal_nudge_and_critical_warning(self):
        frog = self.mob()
        self.set_hp(self.char, 40)
        self.assertFalse(any(n in combat.combat_report_line(self.char, [frog]) for n in combat.HEAL_NUDGES))
        self.set_hp(self.char, 39)
        self.assertTrue(any(n in combat.combat_report_line(self.char, [frog]) for n in combat.HEAL_NUDGES))
        for enabled in ("on", "off"):
            self.command(" report " + enabled)
            self.set_hp(self.char, 10)
            self.assertNotIn("|WDIE|n", self.play_round([frog]))
            self.set_hp(self.char, 9)
            for _ in range(2):
                out = self.play_round([frog])
                self.assertEqual(out.count("|WDIE|n"), 1, out)
                self.assertEqual("[Frog]:" in out, enabled == "on", out)

    def test_penalty_curve_for_players_and_monsters(self):
        for obj in (self.char, self.mob()):
            for hp, expected in (
                (100, 0), (60, 0), (40, 0), (39, 0.01), (25, 0.15),
                (10, 0.30), (5, 0.45), (1, 0.57), (0, 0.60),
            ):
                self.set_hp(obj, hp)
                self.assertAlmostEqual(combat.wound_penalty(obj), expected, places=4)
                self.assertEqual(combat.wound_damage(obj, 100), int(round(100 * (1 - expected))))

    def attack(self, side, frog, rolls, damage_range=(20, 20)):
        """Run one swing with a controlled sequence of random rolls."""
        seq = list(rolls)

        def roll():
            return seq.pop(0) if seq else 0.99

        with ExitStack() as st:
            st.enter_context(mock.patch.object(combat, "player_swing_count", return_value=1))
            st.enter_context(mock.patch.object(combat, "player_damage_range", return_value=damage_range))
            st.enter_context(mock.patch.object(combat, "armor_reduction", return_value=0))
            st.enter_context(mock.patch("world.prestige.melee_damage_mult", return_value=1.0))
            st.enter_context(mock.patch.object(combat, "_ach_damage", return_value=1.0))
            st.enter_context(mock.patch("world.prestige.cleave_chance", return_value=0))
            st.enter_context(mock.patch("world.pantheon.try_divine_smite", return_value=(0, [])))
            st.enter_context(mock.patch.object(combat, "apply_exhaustion", side_effect=lambda c, d: d))
            st.enter_context(mock.patch.object(combat.random, "random", side_effect=roll))
            st.enter_context(mock.patch.object(combat.random, "choice", side_effect=lambda x: x[0]))
            if side == "player":
                before = int(frog.db.hp)
                lines, hits = combat._player_attacks(self.char, frog, combat.settings(self.char))
                return before - int(frog.db.hp), hits, "\n".join(lines)
            before = int(self.char.db.hp)
            lines, hits = combat._monster_attacks(self.char, frog, combat.settings(self.char))
            return before - int(self.char.db.hp), hits, "\n".join(lines)

    def test_actual_player_hits_and_misses(self):
        frog = self.mob()
        self.set_hp(frog, 1000, 1000)
        full, hits, _ = self.attack("player", frog, [0.99])
        self.assertEqual(hits, 1)
        self.assertGreater(full, 0)
        for hp in (25, 10, 5):
            self.set_hp(self.char, hp)
            dmg, hits, out = self.attack("player", frog, [0.99, 0.99])
            self.assertEqual(hits, 1, out)
            self.assertEqual(dmg, combat.wound_damage(self.char, full), out)
            dmg, hits, out = self.attack("player", frog, [0.99, 0.0])
            self.assertEqual((dmg, hits), (0, 0), out)
            pool = combat.WOUND_MISS_HARSH_LINES if hp < 10 else combat.WOUND_MISS_LINES
            self.assertIn(out, pool)
            dmg, hits, out = self.attack("player", frog, [0.99, combat.wound_penalty(self.char) + 0.01])
            self.assertEqual(hits, 1, out)

    def test_actual_monster_hits_and_misses(self):
        frog = self.mob()
        self.set_hp(self.char, 1000, 1000)
        full, hits, _ = self.attack("monster", frog, [0.99])
        self.assertEqual(hits, 1)
        self.assertGreater(full, 0)
        monster_lines = [line.format(A="The frog") for line in combat.MONSTER_WOUND_MISS_LINES]
        for hp in (25, 10, 5):
            frog.db.hp = hp
            dmg, hits, out = self.attack("monster", frog, [0.99, 0.99])
            self.assertEqual(hits, 1, out)
            self.assertEqual(dmg, combat.wound_damage(frog, full), out)
            dmg, hits, out = self.attack("monster", frog, [0.99, 0.0, 0.0])
            self.assertEqual((dmg, hits), (0, 0), out)
            self.assertTrue(any(line in out for line in monster_lines), out)
            dmg, hits, out = self.attack("monster", frog, [0.99, combat.wound_penalty(frog) + 0.01])
            self.assertEqual(hits, 1, out)

    def test_weak_player_hit_explains_wound(self):
        frog = self.mob()
        for hp, pool in ((25, combat.WOUND_WEAK_LINES), (5, combat.WOUND_WEAK_HARSH_LINES)):
            self.set_hp(self.char, hp)
            self.set_hp(frog, 100)
            _, hits, out = self.attack("player", frog, [0.99] * 60, damage_range=(6, 6))
            self.assertEqual(hits, 1)
            self.assertTrue(any(line.rstrip(".") in out for line in pool), out)

    def test_healthy_hits_keep_affectionate_lines(self):
        from world import combat_prose
        frog = self.mob()
        self.set_hp(self.char, 100)
        with mock.patch.object(combat_prose, "format_affectionate_graze", return_value="You pet the frog. Why tho?"):
            _, hits, out = self.attack("player", frog, [0.99, 0.99, 0.99, 0.99, 0.99, 0.0], damage_range=(1, 1))
        self.assertEqual(hits, 1)
        self.assertFalse(any(line.rstrip(".") in out for line in combat.WOUND_WEAK_LINES), out)

    def test_flavor_pools(self):
        pools = (
            combat.WOUND_MISS_LINES, combat.WOUND_MISS_HARSH_LINES,
            combat.WOUND_WEAK_LINES, combat.WOUND_WEAK_HARSH_LINES,
            combat.MONSTER_WOUND_MISS_LINES, combat.HEAL_NUDGES,
        )
        for pool in pools:
            self.assertGreaterEqual(len(set(pool)), 20)
            for line in pool:
                self.assertNotIn("|", line)
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)
        frog = self.mob()
        self.assertTrue(combat.wound_monster_line(frog).startswith("The frog "))
        frog.attributes.add("proper_name", True)
        frog.db.short_name = "Grak"
        self.assertTrue(combat.wound_monster_line(frog).startswith("Grak "))
        for line in combat.DYING_WARNINGS:
            self.assertEqual(line.count("|WDIE|n"), 1)
            self.assertNotIn("|", line.replace("|WDIE|n", ""))
