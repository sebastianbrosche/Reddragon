"""
Tests for HOLM stun, paralyze, and L80+ tunable Blood Burn (world/combat_control.py).
"""

import random
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.blood_bar import CmdBloodBurn
from world import blood_bar, combat_control, room_lock


class TestCombatControl(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.room = self.room1
        self.player = self.char1
        self.player.location = self.room
        self.player.db.level = 30
        self.player.db.hp = 500
        self.player.db.max_hp = 500
        self.player.db.sp = 200
        self.player.db.max_sp = 200
        self.player.db.dex = 10
        self.player.db.str = 12
        self.player.db.int = 10
        self.player.db.wis = 10
        self.player.db.skills = {}
        self.player.db.char_class = "Adventurer"
        self.player.db.guild = None
        self.player.db.blood_bar = 0
        self.player.db.blood_burn_skill = None

        self.mob = create_object("typeclasses.objects.Object", key="Iron Golem", location=self.room)
        self.mob.db.is_monster = True
        self.mob.db.level = 30
        self.mob.db.hp = 1000
        self.mob.db.max_hp = 1000
        self.mob.db.xp_value = 25000
        self.mob.db.short_name = "iron golem"

        self.raid_boss = create_object("typeclasses.objects.Object", key="Tiamat", location=self.room)
        self.raid_boss.db.is_monster = True
        self.raid_boss.db.level = 500
        self.raid_boss.db.hp = 500000
        self.raid_boss.db.max_hp = 500000
        self.raid_boss.db.xp_value = 20_000_000
        self.raid_boss.db.short_name = "Tiamat"

    def test_critical_hit_always_triggers_stun_and_room_lock_window(self):
        rng = random.Random(42)
        for _ in range(25):
            self.mob.ndb.stunned_rounds = 0
            self.mob.ndb.stunned = False
            res = combat_control.check_stun_on_hit(self.player, self.mob, is_crit=True, rng=rng)
            self.assertTrue(res["applied"])
            self.assertGreaterEqual(int(self.mob.ndb.stunned_rounds), 1)
            self.assertTrue(self.mob.ndb.stunned)
            self.assertTrue(room_lock._mob_in_escape_window(self.mob))

        # Consuming the stun turn blocks the mob and clears the room_lock flag when rounds hit 0.
        ctrl = combat_control.consume_control_turn(self.mob, attacker=self.player)
        self.assertTrue(ctrl["blocked"])
        self.assertEqual(ctrl["kind"], "stun")
        self.assertEqual(int(self.mob.ndb.stunned_rounds), 0)
        self.assertFalse(self.mob.ndb.stunned)
        self.assertFalse(room_lock._mob_in_escape_window(self.mob))

    def test_raid_boss_crit_stun_has_diminishing_returns_immunity(self):
        res1 = combat_control.check_stun_on_hit(self.player, self.raid_boss, is_crit=True)
        self.assertTrue(res1["applied"])
        self.assertEqual(res1["rounds"], 1)

        # Boss loses its turn, then enters a brief post-stun immunity window.
        ctrl = combat_control.consume_control_turn(self.raid_boss, attacker=self.player)
        self.assertTrue(ctrl["blocked"])
        self.assertGreater(int(self.raid_boss.ndb.stun_immune_rounds or 0), 0)

        # Immediate follow-up crit stun is resisted during immunity window.
        res2 = combat_control.check_stun_on_hit(self.player, self.raid_boss, is_crit=True)
        self.assertFalse(res2["applied"])
        self.assertTrue(res2["resisted_dr"])

    def test_innate_stun_chance_without_skill(self):
        rng = random.Random(1337)
        trials = 2000
        stuns = 0
        for _ in range(trials):
            self.mob.ndb.stunned_rounds = 0
            self.mob.ndb.stunned = False
            res = combat_control.check_stun_on_hit(self.player, self.mob, is_crit=False, rng=rng)
            if res["applied"]:
                stuns += 1
        rate = stuns / float(trials)
        # Expected ~4.0% innate stun rate without skill or martial guild.
        self.assertGreater(rate, 0.025)
        self.assertLess(rate, 0.060)

    def test_guild_stun_scaling_ashen_fist_warrior_berserker(self):
        self.player.db.level = 50
        self.player.db.dex = 10
        self.player.db.skills = {}

        # Standard guild baseline
        self.player.db.char_class = "Arcane Evoker"
        std_chance = combat_control.compute_stun_chance(self.player, self.mob, is_crit=False)

        # Ironbound (Warrior)
        self.player.db.char_class = "Ironbound"
        war_chance = combat_control.compute_stun_chance(self.player, self.mob, is_crit=False)

        # Berserker
        self.player.db.char_class = "Berserker"
        zerk_chance = combat_control.compute_stun_chance(self.player, self.mob, is_crit=False)

        # Ashen Fist (Martial Artist) with high DEX and stun mastery
        self.player.db.char_class = "Ashen Fist"
        self.player.db.dex = 26
        self.player.db.skills = {"stun": 100}
        ma_chance = combat_control.compute_stun_chance(self.player, self.mob, is_crit=False)

        self.assertAlmostEqual(std_chance, 0.04, places=3)
        self.assertGreater(war_chance, std_chance + 0.10)
        self.assertGreater(zerk_chance, war_chance)
        self.assertGreater(ma_chance, zerk_chance + 0.20)

        # Verify simulated non-crit stun uptime over seeded trials.
        rng = random.Random(2026)
        trials = 1000
        ma_hits = 0
        for _ in range(trials):
            self.mob.ndb.stunned_rounds = 0
            if combat_control.check_stun_on_hit(self.player, self.mob, is_crit=False, rng=rng)["applied"]:
                ma_hits += 1
        self.assertGreater(ma_hits / float(trials), 0.45)

    def test_paralyze_applies_1_to_4_rounds_and_blocks_turns(self):
        rng = random.Random(77)
        res = combat_control.try_apply_paralyze(self.player, self.mob, "frost prison", rng=rng, force=True)
        self.assertTrue(res["applied"])
        rounds = res["rounds"]
        self.assertGreaterEqual(rounds, 1)
        self.assertLessEqual(rounds, 4)
        self.assertEqual(int(self.mob.ndb.paralyzed_rounds), rounds)

        # Mob is blocked for exactly 'rounds' turns.
        for _ in range(rounds):
            ctrl = combat_control.consume_control_turn(self.mob, attacker=self.player)
            self.assertTrue(ctrl["blocked"])
            self.assertEqual(ctrl["kind"], "paralyze")

        # Next turn is free.
        ctrl_after = combat_control.consume_control_turn(self.mob, attacker=self.player)
        self.assertFalse(ctrl_after["blocked"])
        self.assertEqual(int(self.mob.ndb.paralyzed_rounds), 0)

    def test_blood_burn_tuning_requires_l80_and_fires_custom_skills(self):
        # Below L80 must refuse tuning.
        self.player.db.level = 79
        ok, msg = combat_control.set_tuned_blood_burn(self.player, "stunning_palm")
        self.assertFalse(ok)
        self.assertIn("80", msg)
        self.assertIsNone(combat_control.get_tuned_blood_burn(self.player))

        # At L80+, tuning succeeds and fires on full Blood Bar.
        self.player.db.level = 85
        ok, msg = combat_control.set_tuned_blood_burn(self.player, "stunning_palm")
        self.assertTrue(ok)
        self.assertEqual(combat_control.get_tuned_blood_burn(self.player), "stunning_palm")

        self.player.db.blood_bar = 100
        self.player.ndb.combat_target = self.mob
        hp_before = int(self.mob.db.hp)
        res = combat_control.trigger_tuned_blood_burn(self.player, self.mob, auto=True, rng=random.Random(9))
        self.assertTrue(res["fired"])
        self.assertEqual(res["skill"], "stunning_palm")
        self.assertEqual(int(self.player.db.blood_bar), 0)
        self.assertLess(int(self.mob.db.hp), hp_before)
        self.assertGreaterEqual(int(self.mob.ndb.stunned_rounds or 0), 1)

        # Test Crimson Siphon restores HP/SP.
        ok, _ = combat_control.set_tuned_blood_burn(self.player, "crimson_siphon")
        self.assertTrue(ok)
        self.player.db.blood_bar = 100
        self.player.db.hp = 200
        self.player.db.sp = 50
        res2 = combat_control.trigger_tuned_blood_burn(self.player, self.mob, auto=False, rng=random.Random(11))
        self.assertTrue(res2["fired"])
        self.assertGreater(int(self.player.db.hp), 200)
        self.assertGreater(int(self.player.db.sp), 50)

        # Clear returns to None.
        ok, _ = combat_control.clear_tuned_blood_burn(self.player)
        self.assertTrue(ok)
        self.assertIsNone(combat_control.get_tuned_blood_burn(self.player))

    def _run_cmd(self, args):
        cmd = CmdBloodBurn()
        cmd.caller = self.player
        cmd.args = args
        cmd.func()

    def test_cmd_blood_burn_subcommands(self):
        self.player.db.level = 80
        self.assertIn("bburn", CmdBloodBurn.aliases)
        self._run_cmd("set titan_rend")
        self.assertEqual(combat_control.get_tuned_blood_burn(self.player), "titan_rend")
        self._run_cmd("status")
        self._run_cmd("list")
        self._run_cmd("clear")
        self.assertIsNone(combat_control.get_tuned_blood_burn(self.player))
