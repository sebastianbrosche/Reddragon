"""
Regression tests for the 30 Dec 2026 HOLM audit fixes:
1. Equipment slot stacking, underscore/space normalization, and empty-slot safety.
2. Shapeshifting Dragon and race XP multipliers in party_xp and xp_lottery.
3. Typed starter/mid weapon_procs wired into live combat alongside weapon_proc.
4. Ghost/dead room-lock exemption and brief corpse-recovery/unengaged grace.
5. Zero cross-curve balance outliers in build_curve_simulator.
"""

from __future__ import annotations

import random

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands import equipment as eq_cmd
from typeclasses.items import normalize_slot_name
from world import build_curve_simulator as BCS
from world import dharan_equipment as de
from world import global_events as GE
from world import party_xp
from world import room_lock as RL
from world import weapon_proc, weapon_procs


class _AlwaysProcRng(random.Random):
    def random(self):
        return 0.01

    def randint(self, a, b):
        return a

    def choice(self, seq):
        return seq[0]


class TestAuditFixesDec30(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.room = create_object("typeclasses.rooms.Room", key="Audit Arena")
        self.safe_room = create_object("typeclasses.rooms.Room", key="Audit Safe Room")
        self.exit_n = create_object(
            "typeclasses.exits.Exit",
            key="north",
            location=self.room,
            destination=self.safe_room,
        )
        self.hero = create_object("typeclasses.characters.Character", key="AuditHero", location=self.room)
        self.hero.db.level = 30
        self.hero.db.hp = 500
        self.hero.db.max_hp = 500
        self.hero.db.sp = 200
        self.hero.db.max_sp = 200
        self.hero.db.xp = 0
        self.hero.db.race = "human"

    def _make_armor(self, key, slot):
        obj = create_object("typeclasses.items.GameItem", key=key, location=self.hero)
        obj.db.category = "armor"
        obj.db.slot = slot
        return obj

    def test_slot_normalization_and_paired_split_exclusion(self):
        self.assertEqual(normalize_slot_name("left_foot"), "left foot")
        self.assertEqual(normalize_slot_name("right_leg"), "right leg")
        self.assertEqual(normalize_slot_name("left_hand"), "left hand")
        self.assertEqual(normalize_slot_name("right_arm"), "right arm")
        self.assertEqual(normalize_slot_name("left_finger"), "left finger")
        self.assertEqual(de.to_wear_slot("left_foot"), "left foot")

        # Wearing left_foot (underscore) normalizes to "left foot" and blocks "feet".
        lboot = self._make_armor("left silk boot", "left_foot")
        rboot = self._make_armor("right silk boot", "right_foot")
        pboots = self._make_armor("paired iron boots", "feet")

        self.assertTrue(eq_cmd.do_wear(self.hero, lboot))
        self.assertEqual(lboot.db.worn_slot, "left foot")
        self.assertTrue(eq_cmd.do_wear(self.hero, rboot))
        self.assertEqual(rboot.db.worn_slot, "right foot")
        # Paired boots must be blocked while split boots are worn.
        self.assertFalse(eq_cmd.do_wear(self.hero, pboots))

        # Reverse direction: wearing paired legs blocks left_leg and right_leg.
        plegs = self._make_armor("plate greaves", "legs")
        lleg = self._make_armor("left silk legging", "left_leg")
        rleg = self._make_armor("right silk legging", "right leg")
        self.assertTrue(eq_cmd.do_wear(self.hero, plegs))
        self.assertFalse(eq_cmd.do_wear(self.hero, lleg))
        self.assertFalse(eq_cmd.do_wear(self.hero, rleg))

        # Same for hands and arms.
        phands = self._make_armor("iron gauntlets", "hands")
        lhand = self._make_armor("left silk glove", "left_hand")
        self.assertTrue(eq_cmd.do_wear(self.hero, phands))
        self.assertFalse(eq_cmd.do_wear(self.hero, lhand))

        larm = self._make_armor("left bracer", "left_arm")
        parms = self._make_armor("steel vambraces", "arms")
        self.assertTrue(eq_cmd.do_wear(self.hero, larm))
        self.assertFalse(eq_cmd.do_wear(self.hero, parms))

    def test_empty_slot_does_not_crash_do_wear(self):
        broken = self._make_armor("slotless trinket", "")
        self.assertFalse(eq_cmd.do_wear(self.hero, broken))
        broken_none = self._make_armor("none trinket", None)
        self.assertFalse(eq_cmd.do_wear(self.hero, broken_none))

    def test_dragon_and_race_xp_multipliers_in_party_xp_and_lottery(self):
        mob = create_object("typeclasses.monsters.Monster", key="Swamp Troll", location=self.room)
        mob.db.is_monster = True
        mob.db.hp = 100
        mob.db.short_name = "swamp troll"

        dragon = create_object("typeclasses.characters.Character", key="ScaleMate", location=self.room)
        dragon.db.hp = 500
        dragon.db.level = 30
        dragon.db.xp = 0
        dragon.db.race = "human"
        dragon.db.char_class = "Shapeshifting Dragon"
        dragon.db.guild = "Shapeshifter"
        dragon.db.dragon_form = True

        human_mate = create_object("typeclasses.characters.Character", key="HumanMate", location=self.room)
        human_mate.db.hp = 500
        human_mate.db.level = 30
        human_mate.db.xp = 0
        human_mate.db.race = "human"

        self.hero.ndb.combat_target = mob
        dragon.ndb.combat_target = mob
        human_mate.ndb.combat_target = mob

        party_xp.share_kill_xp(self.hero, mob, 1000)
        # Human mate gets 1000 * 0.50 * 1.20 = 600; Dragon gets 600 * 0.28 = 168.
        self.assertEqual(int(human_mate.db.xp), 600)
        self.assertLess(int(dragon.db.xp), 200)
        self.assertGreater(int(dragon.db.xp), 140)

        # XP lottery also applies Dragon XP multiplier.
        scr = GE.ensure_global_event_script()
        res_h = GE._run_xp_lottery(scr, candidates=[human_mate], rng=random.Random(1))
        res_d = GE._run_xp_lottery(scr, candidates=[dragon], rng=random.Random(1))
        self.assertLess(res_d["xp_awarded"], int(res_h["xp_awarded"] * 0.35))

    def test_weapon_procs_wired_into_live_combat_alongside_weapon_proc(self):
        mob = create_object("typeclasses.monsters.Monster", key="Copper Drake", location=self.room)
        mob.db.is_monster = True
        mob.db.hp = 500
        mob.db.max_hp = 500
        self.hero.ndb.combat_target = mob

        spark_blade = create_object("typeclasses.items.GameItem", key="sparkling shortblade", location=self.hero)
        spark_blade.db.category = "weapon"
        spark_blade.db.wielded = True
        spark_blade.db.proc_type = "spark_arc"
        spark_blade.db.proc_chance = 1.0
        spark_blade.db.proc_power = 1.0

        res = weapon_procs.proc_combat_hit(self.hero, mob, rng=_AlwaysProcRng())
        self.assertIsNotNone(res)
        self.assertTrue(res["triggered"])
        self.assertEqual(res["proc_type"], "spark_arc")
        self.assertLess(int(mob.db.hp), 500)

        # Unwielding typed proc weapon and wielding a legacy magic weapon still allows weapon_proc.
        spark_blade.db.wielded = False
        legacy = create_object("typeclasses.items.GameItem", key="runed sword", location=self.hero)
        legacy.db.category = "weapon"
        legacy.db.wielded = True
        legacy.db.magic = True
        self.assertIsNone(weapon_procs.proc_combat_hit(self.hero, mob, rng=_AlwaysProcRng()))
        self.assertEqual(weapon_proc.magic_weapon(self.hero), legacy)

    def test_room_lock_exempts_dead_ghost_and_allows_unengaged_corpse_recovery(self):
        boss = create_object("typeclasses.monsters.Monster", key="Sealed Wyrm", location=self.room)
        boss.db.is_monster = True
        boss.db.level = 100
        boss.db.hp = 50000
        boss.db.max_hp = 50000
        boss.db.xp_reward = 20_000_000
        RL.apply_boss_room_lock(boss, RL.LOCK_SEALED)

        # Living hero without corpse/grace is sealed in.
        ok_alive, _ = RL.can_walk_out(self.hero, self.room)
        self.assertFalse(ok_alive)

        # Dead / ghost hero bypasses room lock cleanly.
        self.hero.db.is_dead = True
        ok_dead, _ = RL.can_walk_out(self.hero, self.room)
        self.assertTrue(ok_dead)
        self.hero.db.is_dead = False

        self.hero.db.hp = 0
        ok_zero_hp, _ = RL.can_walk_out(self.hero, self.room)
        self.assertTrue(ok_zero_hp)
        self.hero.db.hp = 500

        # Unengaged hero with their own corpse in the room can walk out cleanly before pulling.
        corpse = create_object("typeclasses.objects.Object", key="corpse of AuditHero", location=self.room)
        corpse.db.corpse_owner = "AuditHero"
        ok_corpse, _ = RL.can_walk_out(self.hero, self.room)
        self.assertTrue(ok_corpse)

        # Once the hero engages the boss, the lock snaps shut even with corpse present.
        self.hero.ndb.combat_target = boss
        ok_engaged, _ = RL.can_walk_out(self.hero, self.room)
        self.assertFalse(ok_engaged)

    def test_build_curve_simulator_zero_cross_curve_outliers(self):
        result = BCS.run_simulation()
        self.assertEqual(
            len(result["outliers"]),
            0,
            f"Expected 0 cross-curve outliers, found: {result['outliers']}",
        )
