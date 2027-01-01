"""Tests for two-round spells and quick chant."""

from unittest import mock

from evennia.utils.create import create_object

from commands import combat as cmd_combat
from commands import smart_help
from world import combat, guild_menu, guilds, prestige, spell_chant, spells
from world import test_multitarget_combat_wave as base


class TestSpellChant(base._Base):
    def setUp(self):
        super().setUp()
        spell_chant.ACTIVE.clear()
        spell_chant.RESOLVING.clear()
        spell_chant.IN_ROUND.clear()
        prestige.ensure(self.char)
        combat.ensure_player_stats(self.char)
        self.char.db.char_class = "Arcane Evoker"
        self.char.db.level = 12
        self.char.db.guild_level = 12
        self.char.db.main_guilds = ["Arcane Evoker"]
        self.char.db.mastery = {}
        self.char.db.practice_uses = {}
        self.char.db.prestige_legacies = []
        spells.ensure_sp(self.char)
        self.char.db.max_sp = 500
        self.char.db.sp = 500
        self.char.db.max_hp = 1000
        self.char.db.hp = 1000
        patcher = mock.patch.object(combat, "_monster_attacks", return_value=([], 0))
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        for st in list(spell_chant.ACTIVE.values()):
            spell_chant._clear(st)
        super().tearDown()

    def mob(self, name, hp=500, level=12):
        m = super().mob(name, hp=hp, level=level)
        m.db.fixed_custom_stats = True
        m.db.hp = hp
        m.db.max_hp = hp
        return m

    def uses(self, key):
        return int((self.char.db.practice_uses or {}).get(key, 0) or 0)

    def set_quick(self, pct):
        self.char.db.mastery = {"quick chant": pct}

    def advance_timer(self):
        st = spell_chant.pending(self.char)
        self.assertIsNotNone(st, self.text())
        self.assertEqual(st["mode"], "timer")
        timer = st["timer"]
        token = st["token"]
        timer.cancel()
        spell_chant._timer_tick(st, token)

    def fleeing(self):
        # No exits: fleeing still breaks off the fight.
        cmd = cmd_combat.CmdFlee()
        cmd.caller = self.char
        cmd.args = ""
        cmd.func()

    def test_two_rounds_in_combat(self):
        mob = self.mob("frog", hp=5000)
        combat.start_combat(self.char, mob, announce=False)
        with mock.patch.object(self.room1, "msg_contents", wraps=self.room1.msg_contents) as room:
            spells.cast(self.char, "spark frog")
        from world import chant_data
        self.assertTrue(any(("chants: " + chant_data.words("spark")) in str(c) for c in room.call_args_list))
        self.assertEqual(sum(chant_data.line("spark") == m for m in self.msgs), 1, self.text())
        self.assertEqual(int(self.char.db.sp), 500)
        self.assertEqual(spell_chant.pending(self.char)["mode"], "combat")

        with mock.patch.object(combat, "_player_attacks", return_value=([], 0)):
            combat.combat_round(self.char)
            self.assertEqual(int(mob.db.hp), 5000)
            self.assertEqual(int(self.char.db.sp), 500)
            self.assertIsNotNone(spell_chant.pending(self.char))
            combat.combat_round(self.char)
        self.assertLess(int(mob.db.hp), 5000)
        self.assertLess(int(self.char.db.sp), 500)
        self.assertIsNone(spell_chant.pending(self.char))
        self.assertEqual(self.uses("spark"), 1)
        self.assertEqual(self.uses("quick chant"), 1)

    def test_healing_out_of_combat_uses_same_interval(self):
        self.char.db.char_class = "Dawnweaver"
        self.char.db.main_guilds = ["Dawnweaver"]
        self.char.db.hp = 500
        with mock.patch("evennia.utils.delay", wraps=__import__("evennia").utils.delay) as delayed:
            spells.cast(self.char, "minor heal")
        self.assertEqual(delayed.call_args[0][0], combat.ROUND_SECONDS)
        self.assertEqual(int(self.char.db.hp), 500)
        self.advance_timer()
        self.assertEqual(int(self.char.db.hp), 500)
        self.assertEqual(int(self.char.db.sp), 500)
        self.advance_timer()
        self.assertGreater(int(self.char.db.hp), 500)
        self.assertLess(int(self.char.db.sp), 500)

    def test_quick_chant_chances(self):
        for mastery, expected in ((0, 0.0), (50, 0.50), (100, 1.0)):
            self.set_quick(mastery)
            self.assertAlmostEqual(spell_chant.quick_chance(self.char), expected)
            for roll in (0.0, 0.30, 0.499, 0.50, 0.749, 0.75, 0.99):
                real = spell_chant.random.random
                with mock.patch.object(spell_chant.random, "random", return_value=roll):
                    spells.cast(self.char, "arcane light")
                st = spell_chant.pending(self.char)
                self.assertIsNotNone(st, self.text())
                want = 1 if roll < expected else 2
                self.assertEqual(st["remaining"], want, (mastery, roll))
                spell_chant._clear(st)

    def test_successful_quick_chant_resolves_in_one_round(self):
        self.set_quick(100)
        with mock.patch.object(spell_chant.random, "random", return_value=0.1):
            spells.cast(self.char, "aether surge")
        self.assertEqual(spell_chant.pending(self.char)["remaining"], 1)
        self.advance_timer()
        self.assertIsNone(spell_chant.pending(self.char))
        self.assertEqual(self.uses("aether surge"), 1, self.text())
        lines = [m for m in self.msgs if isinstance(m, str) and m.startswith("You chant: ")]
        self.assertEqual(len(lines), 1, self.text())
        self.assertNotIn("|", lines[0])

    def test_mastery_above_100_gives_instant_chance(self):
        for mastery, want in ((100, 0.0), (105, 0.05), (110, 0.10), (115, 0.15)):
            self.set_quick(mastery)
            self.assertAlmostEqual(spell_chant.quick_chance(self.char), 1.0)
            self.assertAlmostEqual(spell_chant.instant_chance(self.char), want)
        self.set_quick(130)
        self.assertEqual(prestige.mastery(self.char, "quick chant"), 115)
        self.assertAlmostEqual(spell_chant.instant_chance(self.char), 0.15)
        self.char.db.mastery = {"spark": 115}
        self.assertEqual(prestige.mastery(self.char, "spark"), 100)

        mob = self.mob("frog", hp=5000)
        self.set_quick(115)
        self.msgs.clear()
        with mock.patch.object(spell_chant.random, "random", return_value=0.149):
            with mock.patch("evennia.utils.delay") as delayed:
                spells.cast(self.char, "spark frog")
        delayed.assert_not_called()
        self.assertLess(int(mob.db.hp), 5000)
        self.assertLess(int(self.char.db.sp), 500)
        self.assertIsNone(spell_chant.pending(self.char))
        self.assertEqual(self.uses("spark"), 1)
        lines = [m for m in self.msgs if m in spell_chant.INSTANT_LINES]
        self.assertEqual(len(lines), 1, self.text())
        self.assertFalse(any(line in str(m) for m in self.msgs for line in spell_chant.START_LINES), self.text())
        self.assertNotIn("You begin to chant.", self.msgs)
        self.assertNotIn("You finish the chant.", self.msgs)

        self.char.db.sp = 500
        with mock.patch.object(spell_chant.random, "random", return_value=0.15):
            spells.cast(self.char, "arcane light")
        self.assertEqual(spell_chant.pending(self.char)["remaining"], 1)
        pending = spell_chant.pending(self.char)
        with mock.patch.object(spell_chant.random, "random", return_value=0.0):
            spells.cast(self.char, "spark frog")
        self.assertIs(spell_chant.pending(self.char), pending)
        self.assertIn("You are already chanting.", self.msgs)
        self.assertEqual(int(self.char.db.sp), 500)

    def test_quick_chant_trains_to_115(self):
        self.char.db.race = "human"
        self.char.db.xp = 10 ** 12
        self.set_quick(110)
        self.assertEqual(prestige.racial_mastery_cap(self.char, "quick chant"), 115)
        self.assertLessEqual(prestige.racial_mastery_cap(self.char, "spellcraft"), 100)
        with mock.patch.object(guild_menu, "purse_bronze", return_value=10 ** 12), \
             mock.patch.object(guild_menu, "spend_bronze", return_value=None):
            ok, msg, xp, coins, gained = guild_menu.train_once(self.char, "Arcane Evoker", "quick chant", "skill")
            self.assertTrue(ok, msg)
            self.assertGreater(xp, 0)
            self.assertEqual(prestige.mastery(self.char, "quick chant"), 115)
            ok, msg, xp, coins, gained = guild_menu.train_once(self.char, "Arcane Evoker", "quick chant", "skill")
            self.assertFalse(ok, msg)
        self.assertEqual(prestige.mastery(self.char, "quick chant"), 115)

    def test_flavor_pools(self):
        for pool in (spell_chant.START_LINES, spell_chant.QUICK_LINES, spell_chant.INSTANT_LINES):

            self.assertGreaterEqual(len(set(pool)), 20)
            for line in pool:
                self.assertNotIn("|", line)
                self.assertNotIn("\n", line)

    def test_cannot_start_second_spell(self):
        mob = self.mob("frog", hp=5000)
        spells.cast(self.char, "spark frog")
        first = spell_chant.pending(self.char)
        spells.cast(self.char, "fire wave")
        self.assertIn("You are already chanting.", self.msgs)
        self.assertIs(spell_chant.pending(self.char), first)
        self.assertEqual(int(self.char.db.sp), 500)
        spells.cast(self.char, "thunderhead")
        self.assertIs(spell_chant.pending(self.char), first)
        self.advance_timer()
        self.advance_timer()
        self.assertEqual(self.uses("spark"), 1)
        self.assertEqual(self.uses("fire wave"), 0)

    def test_flee_cancels_without_spending(self):
        mob = self.mob("frog", hp=5000)
        combat.start_combat(self.char, mob, announce=False)
        spells.cast(self.char, "spark frog")
        self.fleeing()
        self.assertIsNone(spell_chant.pending(self.char))
        self.assertEqual(int(self.char.db.sp), 500)
        self.assertEqual(int(mob.db.hp), 5000)
        self.assertTrue(any(line in self.msgs for line in spell_chant.CANCEL_LINES["flee"]), self.text())

    def test_target_death_cancels(self):
        mob = self.mob("frog", hp=5000)
        other = self.mob("toad", hp=5000)
        combat.start_combat(self.char, other, announce=False)
        spells.cast(self.char, "spark frog")
        mob.db.hp = 0
        combat.monster_died(self.char, mob, keep_engaged=True)
        self.assertIsNone(spell_chant.pending(self.char))
        self.assertEqual(int(self.char.db.sp), 500)
        self.assertTrue(any(line in self.msgs for line in spell_chant.CANCEL_LINES["dead"]), self.text())
        with mock.patch.object(combat, "_player_attacks", return_value=([], 0)):
            combat.combat_round(self.char)
            combat.combat_round(self.char)
        self.assertEqual(int(other.db.hp), 5000)

    def test_moving_and_knockout_cancel(self):
        spells.cast(self.char, "arcane light")
        self.char.move_to(self.room2, quiet=True)
        self.assertIsNone(spell_chant.pending(self.char))
        self.assertEqual(int(self.char.db.sp), 500)

        mob = create_object("typeclasses.monsters.Monster", key="a frog", location=self.room2)
        mob.db.is_monster = True
        mob.db.hp = 500
        spells.cast(self.char, "arcane light")
        self.assertIsNotNone(spell_chant.pending(self.char))
        self.char.db.hp = 0
        combat.player_died(self.char, mob)
        self.assertIsNone(spell_chant.pending(self.char))
        self.assertTrue(any(line in self.msgs for line in spell_chant.CANCEL_LINES["down"]), self.text())

    def test_entering_combat_transfers_chant_to_combat_rounds(self):
        mob = self.mob("frog", hp=5000)
        spells.cast(self.char, "arcane light")
        st = spell_chant.pending(self.char)
        stale = (st, st["token"])
        self.advance_timer()
        combat.start_combat(self.char, mob, announce=False)
        self.assertEqual(st["mode"], "combat")
        self.assertEqual(st["remaining"], 1)
        spell_chant._timer_tick(*stale)
        self.assertIsNotNone(spell_chant.pending(self.char))
        with mock.patch.object(combat, "_player_attacks", return_value=([], 0)):
            combat.combat_round(self.char)
        self.assertIsNone(spell_chant.pending(self.char))
        self.assertEqual(self.uses("arcane light"), 1)

    def test_combat_ending_keeps_unrelated_chant(self):
        mob = self.mob("frog", hp=5000)
        combat.start_combat(self.char, mob, announce=False)
        spells.cast(self.char, "arcane light")
        with mock.patch.object(combat, "_player_attacks", return_value=([], 0)):
            combat.combat_round(self.char)
        mob.db.hp = 0
        combat.monster_died(self.char, mob)
        st = spell_chant.pending(self.char)
        self.assertIsNotNone(st, self.text())
        self.assertEqual(st["mode"], "timer")
        self.advance_timer()
        self.assertEqual(self.uses("arcane light"), 1)

    def test_other_monster_death_during_round_counts_that_round(self):
        mob = self.mob("frog", hp=5000)
        combat.start_combat(self.char, mob, announce=False)
        spells.cast(self.char, "arcane light")

        def kill(char, target, s, room_out=None):
            target.db.hp = 0
            return [], 0

        with mock.patch.object(combat, "_player_attacks", side_effect=kill):
            combat.combat_round(self.char)
        st = spell_chant.pending(self.char)
        self.assertIsNotNone(st, self.text())
        self.assertEqual(st["remaining"], 1)
        self.assertEqual(st["mode"], "timer")

    def test_explicit_instant_spell(self):
        with mock.patch.dict(spells.SPELLS["arcane light"], {"instant": True}):
            spells.cast(self.char, "arcane light")
        self.assertIsNone(spell_chant.pending(self.char))
        self.assertLess(int(self.char.db.sp), 500)

    def test_insufficient_sp_at_resolution(self):
        spells.cast(self.char, "arcane light")
        self.char.db.sp = 0
        self.advance_timer()
        self.advance_timer()
        self.assertEqual(int(self.char.db.sp), 0)
        self.assertEqual(self.uses("arcane light"), 0)
        self.assertEqual(self.uses("quick chant"), 0)
        self.assertIsNone(spell_chant.pending(self.char))

    def test_clouds_are_delayed(self):
        self.char.db.char_class = "Grovekeeper"
        self.char.db.main_guilds = ["Grovekeeper"]
        from world import druid_clouds

        spells.cast(self.char, "squall")
        self.assertFalse(druid_clouds.get_active_cloud(self.room1))
        self.advance_timer()
        self.advance_timer()
        self.assertTrue(druid_clouds.get_active_cloud(self.room1))
        self.assertLess(int(self.char.db.sp), 500)

    def test_primary_cast_command_delays_clouds(self):
        self.char.db.char_class = "Grovekeeper"
        self.char.db.main_guilds = ["Grovekeeper"]
        from commands import v5_commands
        from world import druid_clouds

        cmd = v5_commands.CmdCast()
        cmd.caller = self.char
        cmd.args = "squall"
        cmd.func()
        self.assertFalse(druid_clouds.get_active_cloud(self.room1))
        self.assertEqual(int(self.char.db.sp), 500)
        self.advance_timer()
        self.assertFalse(druid_clouds.get_active_cloud(self.room1))
        self.advance_timer()
        self.assertTrue(druid_clouds.get_active_cloud(self.room1))
        self.assertLess(int(self.char.db.sp), 500)

    def test_bloodmancer_spell_is_delayed(self):
        from commands import bloodmancer as cmd_blood
        from world import bloodmancer

        mob = self.mob("frog", hp=5000)
        cmd = cmd_blood.CmdHemorrhage()
        cmd.caller = self.char
        cmd.args = "frog"
        with mock.patch.object(bloodmancer, "_require_bloodmancer", return_value=(True, "")):
            with mock.patch.object(cmd_blood, "_find_target_mob", return_value=mob):
                cmd.func()
            self.assertIsNotNone(spell_chant.pending(self.char), self.text())
            self.assertEqual(int(self.char.db.sp), 500)
            self.advance_timer()
            self.advance_timer()
        self.assertEqual(int(self.char.db.sp), 494, self.text())

    def test_guilds_teach_quick_chant(self):
        expected = {
            "Arcane Evoker", "Stormbinder", "Coven of Mind", "Cosmologist", "Ossuary",
            "Aegisweaver", "Dawnweaver", "Grovekeeper", "Inquisitor of Dusk", "Navigators' Guild",
        }
        self.assertEqual(set(guilds.QUICK_CHANT_GUILDS), expected)
        self.assertEqual(guilds.ABILITIES["quick chant"]["kind"], "skill")
        self.assertNotIn("quick chant", spells.SPELLS)
        for guild in expected:
            self.assertEqual(guild_menu.unlock_level(guild, "quick chant"), 12)
        self.assertTrue(prestige.knows(self.char, "quick chant"))
        self.char.db.guild_level = 11
        self.assertFalse(prestige.knows(self.char, "quick chant"))
        self.char.db.char_class = "Ironbound"
        self.char.db.main_guilds = ["Ironbound"]
        self.char.db.guild_level = 20
        self.char.db.level = 20
        self.assertFalse(prestige.knows(self.char, "quick chant"))

    def test_help(self):
        for topic, want in (("quick chant", "100% gives 100%"), ("casting time", "two combat rounds")):
            self.msgs.clear()
            cmd = smart_help.CmdSmartHelp()
            cmd.caller = self.char
            cmd.args = topic
            cmd.cmdstring = "help"
            cmd.func()
            self.assertIn(want, self.text())
