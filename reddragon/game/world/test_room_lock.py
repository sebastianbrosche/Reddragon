"""
Tests for HOLM tiered equipment-mob room-lock and escape system (world/room_lock.py).
"""

from __future__ import annotations

import pathlib
import random

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.combat import CmdFlee
from commands.movement import CmdWarp
from commands.travel_canon import CmdGuildPortal, CmdRub
from world import boss_lairs as BL
from world import equipment_mobs as EM
from world import room_lock as RL


class _FixedRng(random.Random):
    def __init__(self, val: float):
        super().__init__(42)
        self._val = val

    def random(self) -> float:
        return self._val

    def randint(self, a: int, b: int) -> int:
        return (a + b) // 2

    def choice(self, seq):
        return seq[0]


def _make_player(name: str, location, hp: int = 1000, dex: int = 10, skills=None):
    char = create_object("typeclasses.characters.Character", key=name, location=location)
    char.db.max_hp = hp
    char.db.hp = hp
    char.db.max_sp = 400
    char.db.sp = 400
    char.db.dex = dex
    char.db.skills = dict(skills or {})
    return char


def _make_mob(
    name: str,
    location,
    hp: int = 500,
    level: int = 20,
    xp: int = 1000,
    room_lock: str = "none",
    dmg_min: int = 20,
    dmg_max: int = 30,
):
    mob = create_object("typeclasses.monsters.Monster", key=name, location=location)
    mob.db.is_monster = True
    mob.db.level = level
    mob.db.max_hp = hp
    mob.db.hp = hp
    mob.db.xp_reward = xp
    mob.db.damage_min = dmg_min
    mob.db.damage_max = dmg_max
    mob.db.dmg_min = dmg_min
    mob.db.dmg_max = dmg_max
    RL.apply_boss_room_lock(mob, room_lock)
    return mob


def _run_cmd(cmd_cls, caller, args: str = "", cmdstring: str = ""):
    cmd = cmd_cls()
    cmd.caller = caller
    cmd.args = args
    cmd.cmdstring = cmdstring or cmd_cls.key
    cmd.raw_string = (cmd.cmdstring + " " + args).strip()
    cmd.parse()
    cmd.func()
    return cmd


class TestRoomLockSystem(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.arena = create_object("typeclasses.rooms.Room", key="Lock Test Arena")
        self.hallway = create_object("typeclasses.rooms.Room", key="Safe Hallway")
        self.guild_entrance = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        self.exit_north = create_object(
            "typeclasses.exits.Exit",
            key="north",
            aliases=["n"],
            location=self.arena,
            destination=self.hallway,
        )
        self.player = _make_player("TesterHero", self.arena, hp=1000, dex=10)

    def test_no_em_or_en_dashes_and_prose_pool_size(self):
        base = pathlib.Path(__file__).resolve().parent
        for fname in ("room_lock.py", "test_room_lock.py"):
            text = (base / fname).read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"Found em dash in {fname}")
            self.assertNotIn("\u2013", text, f"Found en dash in {fname}")
        total_lines = (
            len(RL.LOCK_ACTIVATION_LINES)
            + len(RL.BLOCKED_WALKOUT_ENGAGED_LINES)
            + len(RL.BLOCKED_WALKOUT_SEALED_LINES)
            + len(RL.BLOCKED_RECALL_LINES)
            + len(RL.FAILED_ESCAPE_LINES)
            + len(RL.NARROW_BREAKOUT_LINES)
        )
        self.assertGreaterEqual(total_lines, 20)

    def test_normal_mob_allows_walkout_and_recall_freely(self):
        mob = _make_mob("Sewer Rat", self.arena, hp=100, level=5, xp=250, room_lock="none")
        self.player.ndb.combat_target = mob

        state = RL.get_room_lock_state(self.arena, self.player)
        self.assertFalse(state["locked"])
        self.assertEqual(state["tier"], RL.LOCK_NONE)

        can_walk, msg = RL.can_walk_out(self.player, self.arena)
        self.assertTrue(can_walk)
        self.assertEqual(msg, "")

        can_rec, rec_msg = RL.can_recall_out(self.player, self.arena)
        self.assertTrue(can_rec)
        self.assertEqual(rec_msg, "")

        self.exit_north.at_traverse(self.player, self.hallway)
        self.assertEqual(self.player.location, self.hallway)

    def test_engaged_eq_mob_blocks_walkout_moderated_flee_and_punishes_fail(self):
        boss = _make_mob(
            "Grimjaw Warlord",
            self.arena,
            hp=1200,
            level=18,
            xp=80_000,
            room_lock="engaged",
            dmg_min=40,
            dmg_max=60,
        )
        # Before engagement and full HP (not aggressive), player can still walk out
        ok_before, _ = RL.can_walk_out(self.player, self.arena)
        self.assertTrue(ok_before)

        # Once engaged in combat, casual walkout is blocked
        self.player.ndb.combat_target = boss
        state = RL.get_room_lock_state(self.arena, self.player)
        self.assertTrue(state["locked"])
        self.assertEqual(state["tier"], RL.LOCK_ENGAGED)
        self.assertTrue(state["blocks_walk"])
        self.assertFalse(state["blocks_recall"])

        self.exit_north.at_traverse(self.player, self.hallway)
        self.assertEqual(self.player.location, self.arena)

        # Failed flee keeps player in room and deals punish damage
        hp_before = int(self.player.db.hp)
        fail_res = RL.attempt_locked_flee(self.player, self.arena, rng=_FixedRng(0.99))
        self.assertFalse(fail_res["escaped"])
        self.assertGreater(fail_res["punish_damage"], 0)
        self.assertLess(int(self.player.db.hp), hp_before)
        self.assertEqual(self.player.location, self.arena)

        # Statistical check over 400 seeded rolls (~55% base for DEX 10, 0 escape skill)
        rng = random.Random(1337)
        escapes = 0
        for _ in range(400):
            self.player.db.hp = 1000
            r = RL.attempt_locked_flee(self.player, self.arena, rng=rng)
            if r["escaped"]:
                escapes += 1
        rate = escapes / 400.0
        self.assertGreaterEqual(rate, 0.48, f"Expected engaged escape rate >= 48%, got {rate:.3f}")
        self.assertLessEqual(rate, 0.65, f"Expected engaged escape rate <= 65%, got {rate:.3f}")

        # Higher DEX + escape skill raises breakout chance cleanly
        agile = _make_player("AgileRogue", self.arena, hp=1000, dex=30, skills={"escape": 90})
        agile.ndb.combat_target = boss
        base_chance = RL.compute_breakout_chance(self.player, state)
        agile_chance = RL.compute_breakout_chance(agile, RL.get_room_lock_state(self.arena, agile))
        self.assertGreater(agile_chance, base_chance)
        self.assertLessEqual(agile_chance, RL.ENGAGED_MAX_CHANCE)

        # Successful CmdFlee moves player out of the room
        orig_attempt = RL.attempt_locked_flee
        try:
            RL.attempt_locked_flee = lambda m, r=None, rng=None: orig_attempt(m, r, rng=_FixedRng(0.01))
            _run_cmd(CmdFlee, self.player)
        finally:
            RL.attempt_locked_flee = orig_attempt
        self.assertEqual(self.player.location, self.hallway)

    def test_sealed_boss_blocks_walk_and_recall_rare_flee_and_releases_on_death(self):
        boss = _make_mob(
            "Tiamat, Queen of Chromatic Dragons",
            self.arena,
            hp=50000,
            level=100,
            xp=20_000_000,
            room_lock="sealed",
            dmg_min=80,
            dmg_max=100,
        )
        # Sealed boss locks the room immediately while alive
        state = RL.get_room_lock_state(self.arena, self.player)
        self.assertTrue(state["locked"])
        self.assertEqual(state["tier"], RL.LOCK_SEALED)
        self.assertTrue(state["blocks_walk"])
        self.assertTrue(state["blocks_recall"])

        # Casual walkout blocked
        self.exit_north.at_traverse(self.player, self.hallway)
        self.assertEqual(self.player.location, self.arena)

        # Recall / warp / lodestone / guild portal blocked
        rec_ok, rec_msg = RL.can_recall_out(self.player, self.arena)
        self.assertFalse(rec_ok)
        self.assertIn("RECALL SEALED", rec_msg)

        _run_cmd(CmdWarp, self.player)
        self.assertEqual(self.player.location, self.arena)

        stone = create_object("typeclasses.objects.Object", key="a lodestone", location=self.player)
        stone.db.is_lodestone = True
        stone.db.destination_room = self.guild_entrance
        _run_cmd(CmdRub, self.player, args="lodestone")
        self.assertEqual(self.player.location, self.arena)

        _run_cmd(CmdGuildPortal, self.player)
        portals = [o for o in self.arena.contents if getattr(o.db, "is_guild_portal", False)]
        self.assertEqual(len(portals), 0)

        # Statistical check over 400 seeded rolls (~22% base for DEX 10)
        rng = random.Random(2026)
        escapes = 0
        for _ in range(400):
            self.player.db.hp = 1000
            r = RL.attempt_locked_flee(self.player, self.arena, rng=rng)
            if r["escaped"]:
                escapes += 1
        rate = escapes / 400.0
        self.assertGreaterEqual(rate, 0.16, f"Expected sealed escape rate >= 16%, got {rate:.3f}")
        self.assertLessEqual(rate, 0.30, f"Expected sealed escape rate <= 30%, got {rate:.3f}")

        # Stun / channeling window raises sealed breakout chance
        normal_chance = RL.compute_breakout_chance(self.player, state)
        boss.ndb.stunned = True
        stun_chance = RL.compute_breakout_chance(self.player, state)
        boss.ndb.stunned = False
        self.assertGreater(stun_chance, normal_chance)

        # Failed CmdFlee keeps player in the room and deals punish damage
        self.player.db.hp = 1000
        orig_attempt = RL.attempt_locked_flee
        try:
            RL.attempt_locked_flee = lambda m, r=None, rng=None: orig_attempt(m, r, rng=_FixedRng(0.99))
            _run_cmd(CmdFlee, self.player)
        finally:
            RL.attempt_locked_flee = orig_attempt
        self.assertEqual(self.player.location, self.arena)
        self.assertLess(int(self.player.db.hp), 1000)

        # Killing the boss immediately releases the lock
        boss.db.hp = 0
        state_after = RL.get_room_lock_state(self.arena, self.player)
        self.assertFalse(state_after["locked"])
        self.assertEqual(state_after["tier"], RL.LOCK_NONE)
        self.exit_north.at_traverse(self.player, self.hallway)
        self.assertEqual(self.player.location, self.hallway)

    def test_superuser_bypasses_room_lock(self):
        _make_mob("Apex Guardian", self.arena, hp=50000, level=90, xp=15_000_000, room_lock="sealed")
        # self.char1 in EvenniaTest is puppeted by superuser self.account
        self.char1.location = self.arena
        state = RL.get_room_lock_state(self.arena, self.char1)
        self.assertTrue(state["bypassed"])
        self.assertFalse(state["locked"])
        self.exit_north.at_traverse(self.char1, self.hallway)
        self.assertEqual(self.char1.location, self.hallway)

    def test_all_48_equipment_bosses_and_5_lair_bosses_tagged(self):
        self.assertEqual(len(EM.EQUIPMENT_MOBS), 48)
        engaged_count = 0
        sealed_count = 0
        for key, boss in EM.EQUIPMENT_MOBS.items():
            expected = "sealed" if (boss["xp"] >= 500_000 or boss["recommended_level"] >= 50) else "engaged"
            self.assertEqual(boss.get("room_lock"), expected, f"Mismatch for eq boss {key}")
            if expected == "engaged":
                engaged_count += 1
            else:
                sealed_count += 1
        self.assertEqual(engaged_count, 14)
        self.assertEqual(sealed_count, 34)

        # Verify spawn_equipment_mob applies room_lock on live mob
        m_low = EM.spawn_equipment_mob("grimjaw_gnoll_warlord", location=self.arena)
        m_high = EM.spawn_equipment_mob("tiamat_queen_of_chromatic_dragons", location=self.arena)
        self.assertEqual(m_low.db.room_lock, "engaged")
        self.assertEqual(m_high.db.room_lock, "sealed")

        # Verify all 5 hidden lair bosses in world/boss_lairs.py
        expected_lair_bosses = {
            "iron_warden_vaelor": "engaged",
            "arch_lich_malakor": "engaged",
            "ignis_world_forger": "sealed",
            "xylaroth_sovereign": "sealed",
            "tiamat_wyrm_queen": "sealed",
        }
        for bid, expected_tier in expected_lair_bosses.items():
            spec = BL.MONSTER_SPECS[bid]
            self.assertEqual(spec.get("room_lock"), expected_tier, f"Mismatch for lair boss {bid}")
            spawned = BL.spawn_lair_monster(bid, self.arena)
            self.assertEqual(spawned.db.room_lock, expected_tier)
