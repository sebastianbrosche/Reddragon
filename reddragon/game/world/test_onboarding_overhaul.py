"""Tests for the newbie onboarding overhaul and death care (29 Dec 2026)."""

import time
from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands import movement as cmd_movement
from commands import onboarding as cmd_onb
from commands import quests as cmd_quests
from commands import chat as cmd_chat
from commands import equipment as cmd_equipment
from world import (build_onboarding, gnosis_care, hell_overhaul, onboarding,
                   onboarding_hints, onboarding_quests, shop_economy, sisong)
from world.areas import hell


class Base(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.location = self.room1
        self.char.db.level = 3
        self.msgs = []
        self.char.msg = lambda text=None, **kw: self.msgs.append(text[0] if isinstance(text, tuple) else text)

    def text(self):
        return "\n".join(str(m) for m in self.msgs if m is not None)

    def run_cmd(self, cls, args="", cmdstring=None, raw=None):
        cmd = cls()
        cmd.caller = self.char
        cmd.args = args
        cmd.cmdstring = cmdstring or cls.key
        cmd.raw_string = raw if raw is not None else (cmd.cmdstring + args)
        cmd.session = None
        self.msgs = []
        cmd.func()
        return self.text()

    def link(self, a, b, direction, back):
        from commands.movement import DIRECTIONS
        e1 = create_object("typeclasses.exits.Exit", key=direction, location=a, destination=b,
                           aliases=DIRECTIONS.get(direction, []))
        e2 = create_object("typeclasses.exits.Exit", key=back, location=b, destination=a,
                           aliases=DIRECTIONS.get(back, []))
        return e1, e2


class TestWhere(Base):
    def test_comma_path(self):
        self.link(self.room1, self.room2, "north", "south")
        self.room2.db.healing_fountain = True
        path = onboarding.bfs_path(self.room1, self.room2)
        self.assertEqual(onboarding.format_path(path), "then type out")
        r3 = create_object("typeclasses.rooms.Room", key="Third")
        self.link(self.room2, r3, "east", "west")
        self.assertEqual(onboarding.format_path(onboarding.bfs_path(self.room1, r3)), "then type out; e")

    def test_repeated_steps_compressed(self):
        self.assertEqual(onboarding.format_path([("n", "north")] * 3 + [("e", "east")]), "3n, e")

    def test_where_lists_places(self):
        out = self.run_cmd(cmd_onb.CmdWhere, "")
        self.assertIn("where weapons", out)

    def test_where_unknown(self):
        out = self.run_cmd(cmd_onb.CmdWhere, " atlantis")
        self.assertIn("No place", out)


class TestWarp(Base):
    def test_warp_level_gate(self):
        self.char.db.level = 26
        self.assertFalse(onboarding.warp_gate(self.char)[0])
        self.char.db.level = 24
        ok, msg = onboarding.warp_gate(self.char)
        self.assertTrue(ok)
        self.assertIn("after level 25", msg)
        self.char.db.level = 25
        self.assertIn("Warning", onboarding.warp_gate(self.char)[1])
        self.char.db.level = 10
        self.assertEqual(onboarding.warp_gate(self.char), (True, None))

    def test_warp_prints_room_once(self):
        guild = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        self.char.db.level = 2
        self.run_cmd(cmd_movement.CmdWarp, "")
        self.assertEqual(self.char.location, guild)
        self.assertEqual(self.text().count("Adventurer Guild Entrance"), 1)

    def test_warp_refused_above_25(self):
        create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        self.char.db.level = 30
        out = self.run_cmd(cmd_movement.CmdWarp, "")
        self.assertIn("faded away", out)
        self.assertEqual(self.char.location, self.room1)


class TestFountain(Base):
    def setUp(self):
        super().setUp()
        self.room1.db.healing_fountain = True
        self.char.db.max_hp = 100
        self.char.db.hp = 10
        self.char.db.max_sp = 50
        self.char.db.sp = 1
        self.char.db.max_ep = 60
        self.char.db.ep = 2

    def test_phrases(self):
        for verb, args in (("drink", "from fountain"), ("drink", "water"), ("sip", "fountain"),
                           ("drink", "from the fountain"), ("drink", "")):
            self.assertTrue(onboarding.is_fountain_phrase(verb, args), (verb, args))
        self.assertFalse(onboarding.is_fountain_phrase("drink", "potion"))

    def test_drink_restores_and_cooldown(self):
        cmd = cmd_equipment.CmdConsumeVerb(key="drink")
        self.run_cmd_obj(cmd, " from fountain", "drink")
        self.assertEqual(self.char.db.hp, 100)
        self.assertEqual(self.char.db.sp, self.char.db.max_sp)
        self.assertEqual(self.char.db.ep, 60)
        self.char.db.hp = 5
        self.run_cmd_obj(cmd_equipment.CmdConsumeVerb(key="drink"), " water", "drink")
        self.assertEqual(self.char.db.hp, 5)
        self.assertIn("5 min", self.text())

    def run_cmd_obj(self, cmd, args, cmdstring):
        cmd.caller = self.char
        cmd.args = args
        cmd.cmdstring = cmdstring
        cmd.raw_string = cmdstring + args
        cmd.session = None
        self.msgs = []
        cmd.func()
        return self.text()

    def test_flavor_pool(self):
        self.assertGreaterEqual(len(onboarding.FOUNTAIN_LINES), 20)


class TestChecklist(Base):
    def test_newbie_checklist(self):
        out = onboarding_quests.checklist_text(self.char)
        self.assertIn("[Newbie] Your checklist", out)
        self.assertIn("[ ] Buy a weapon", out)
        self.assertIn("n, n, list", out)

    def test_mark_step_pays_once(self):
        shop_economy.add_purse(self.char, 0)
        before = shop_economy.purse(self.char)
        self.assertTrue(onboarding_quests.mark_step(self.char, "fountain"))
        self.assertFalse(onboarding_quests.mark_step(self.char, "fountain"))
        self.assertEqual(shop_economy.purse(self.char), before + 100)


class TestDeathAndScars(Base):
    def test_no_penalty_through_level_10(self):
        self.char.db.level = 10
        self.assertEqual(hell.level_penalty(self.char, 25), (0, 0))
        self.char.db.level = 11
        self.assertGreater(hell.level_penalty(self.char, 25)[0], 0)

    def test_scar_added_and_shown(self):
        killer = create_object("typeclasses.monsters.Monster", key="a frog", location=self.room1)
        onboarding.add_scar(self.char, killer, "Frog Pond")
        onboarding.add_scar(self.char, killer, "Frog Pond")
        self.assertEqual(onboarding.scar_count(self.char), 2)
        self.assertEqual(self.char.db.scars, 2)
        lines = onboarding.score_scar_lines(self.char)
        self.assertIn("Scars: 2", lines[0])
        from world.score_sheet import render_score
        self.assertIn("Scars: 2", render_score(self.char))

    def test_healer_removes_scar_for_gold(self):
        onboarding.add_scar(self.char, None, "Somewhere")
        out = self.run_cmd(cmd_onb.CmdHealScar, "", "heal scar")
        self.assertIn("No scar healer", out)
        healer = create_object("typeclasses.cityfolk.CityNPC", key="Sister Aldith", location=self.room1)
        healer.db.scar_healer = True
        shop_economy.add_purse(self.char, 10000)
        before = shop_economy.purse(self.char)
        self.run_cmd(cmd_onb.CmdHealScar, "", "heal scar")
        self.assertEqual(onboarding.scar_count(self.char), 0)
        self.assertEqual(shop_economy.purse(self.char), before - onboarding.scar_price(self.char))
        self.assertGreaterEqual(len(onboarding.SCAR_REMOVED_LINES), 20)

    def test_hell_banner_compact_and_colored(self):
        from evennia.utils import ansi
        art = hell_overhaul.HELL_ASCII
        for line in art.split("\n"):
            self.assertLessEqual(len(str(ansi.ANSIString(line).clean())), 38)
        self.assertIn("|530", art)
        self.assertIn("|r", art)
        self.assertIn("|y", art.lower())
        self.assertLessEqual(len(art.split("\n")), 4)


class TestGnosisCare(Base):
    def test_potion_limit_and_level(self):
        self.char.db.level = 5
        for i in range(5):
            gnosis_care.request_potion(self.char)
        self.assertEqual(len([o for o in self.char.contents if "potion" in o.key.lower()]), 5)
        out = gnosis_care.request_potion(self.char)
        self.assertEqual(len([o for o in self.char.contents if "potion" in o.key.lower()]), 5)
        self.char.db.level = 26
        self.char.db.gnosis_potion_times = []
        gnosis_care.request_potion(self.char)
        self.assertEqual(len([o for o in self.char.contents if "potion" in o.key.lower()]), 5)
        old = time.time() - 3700
        self.char.db.level = 5
        self.char.db.gnosis_potion_times = [old] * 5
        gnosis_care.request_potion(self.char)
        self.assertEqual(len([o for o in self.char.contents if "potion" in o.key.lower()]), 6)

    def test_scar_notice_once_per_death_and_free_potion(self):
        onboarding.add_scar(self.char, None, "Pit")
        self.msgs = []
        lines = gnosis_care.scar_notice(self.char)
        self.assertIsNotNone(lines)
        self.assertIn("died there", " ".join(lines))
        self.assertIsNone(gnosis_care.scar_notice(self.char))
        self.msgs = []
        self.assertIsNotNone(gnosis_care.free_after_death(self.char))
        self.assertIsNone(gnosis_care.free_after_death(self.char))

    def test_pools(self):
        for pool in (gnosis_care.SCAR_OPENERS, gnosis_care.REFUSE_LIMIT, gnosis_care.REFUSE_OVER_LEVEL):
            self.assertGreaterEqual(len(pool), 20)


class TestHints(Base):
    def test_loot_hint_and_fade(self):
        pile = create_object("typeclasses.objects.Object", key="pile of coins (3 gold)", location=self.room1)
        pile.db.is_coin_pile = True
        self.msgs = []
        onboarding_hints.on_enter(self.char)
        self.assertIn("loot", self.text().lower())
        onboarding_hints.note_command(self.char, "loot")
        self.assertTrue(onboarding_hints.learned(self.char, "loot"))
        self.char.db.hint_state = dict(self.char.db.hint_state, last_any=0)
        self.msgs = []
        self.assertIsNone(onboarding_hints.send_hint(self.char, "loot"))

    def test_repeated_failure_hint(self):
        self.msgs = []
        for _ in range(3):
            onboarding_hints.note_command(self.char, "blargh", failed=True)
        self.assertIn("Gnosis", self.text())

    def test_idle_hint(self):
        now = time.time()
        self.char.ndb.hint_room_id = self.room1.id
        self.char.ndb.hint_room_since = now - 500
        self.char.ndb.hint_last_cmd = now - 500
        self.msgs = []
        self.assertIsNotNone(onboarding_hints.check_idle(self.char, now))

    def test_pools(self):
        for pool in onboarding_hints.POOLS.values():
            self.assertGreaterEqual(len(pool), 20)


class TestTalkAndSisong(Base):
    def test_talk_to_sisong(self):
        npc = create_object("typeclasses.cityfolk.CityNPC", key="Sisong", location=self.room1)
        npc.db.is_sisong = True
        npc.aliases.add("sisong")
        for raw in ("talk to sisong", "talk sisong", "speak to sisong", "speak with sisong"):
            verb, args = raw.split(" ", 1)
            out = self.run_cmd(cmd_quests.CmdTalk, " " + args, verb, raw)
            self.assertIn("Sisong says", out, raw)
            self.assertNotIn("no to", out)

    def test_sisong_greets_and_heals(self):
        npc = create_object("typeclasses.cityfolk.CityNPC", key="Sisong", location=self.room1)
        npc.db.is_sisong = True
        self.char.db.max_hp = 100
        self.char.db.hp = 20
        self.msgs = []
        sisong.greet_on_enter(self.char, self.room1, now=1000)
        self.assertEqual(self.char.db.hp, 100)
        self.assertIn("Sisong", self.text())
        self.msgs = []
        sisong.greet_on_enter(self.char, self.room1, now=1010)
        self.assertEqual(self.text(), "")
        self.assertGreaterEqual(len(sisong.GREET_LINES), 20)
        self.assertGreaterEqual(len(sisong.HEAL_LINES), 20)


class TestWimpyAndChannel(Base):
    def test_default_wimpy_25(self):
        self.char.attributes.remove("wimpy")
        self.assertEqual(hell_overhaul.get_wimpy(self.char), 25)
        self.char.db.wimpy = 0
        self.assertEqual(hell_overhaul.get_wimpy(self.char), 0)

    def test_wimpy_flees_without_shock_and_hints_once(self):
        self.link(self.room1, self.room2, "north", "south")
        self.char.db.max_hp = 100
        self.char.db.hp = 20
        self.char.attributes.remove("wimpy")
        with mock.patch("random.random", return_value=0.0):
            self.assertTrue(hell_overhaul.check_wimpy(self.char))
        self.assertEqual(self.char.location, self.room2)
        self.assertIn("wimpy <percent>", self.text())

    def test_channel_format(self):
        src = open("world/channels.py").read()
        self.assertIn('"Gnosis %s: %s"', src)
        self.assertNotIn("Gnosis says:|n", src)


class TestSavedPaths(Base):
    def test_spw_alias(self):
        from commands.speedwalk import CmdSpeedwalk
        self.assertIn("spw", CmdSpeedwalk.aliases)
        self.assertNotIn("sw", CmdSpeedwalk.aliases)

    def test_save_list_delete(self):
        from world import saved_paths
        ok, msg = saved_paths.save_path(self.char, "bank", "n,n,e,2w")
        self.assertTrue(ok, msg)
        self.assertIn("bank", saved_paths.list_paths(self.char))
        self.assertIn("Deleted", saved_paths.delete_path(self.char, "bank"))

    def test_reject_collisions(self):
        from world import saved_paths
        self.assertIn("direction", saved_paths.name_problem(self.char, "sw"))
        self.assertIsNotNone(saved_paths.name_problem(self.char, "look"))
        self.assertIsNone(saved_paths.name_problem(self.char, "bank"))
        ok, msg = saved_paths.save_path(self.char, "bank", "banana")
        self.assertFalse(ok)

    def test_cap(self):
        from world import saved_paths
        self.char.db.saved_paths = {"route%02d" % i: "n,s" for i in range(30)}
        ok, msg = saved_paths.save_path(self.char, "extra", "n,s")
        self.assertFalse(ok)
        self.assertIn("30", msg)

    def test_walk_saved_route(self):
        from world import saved_paths
        self.link(self.room1, self.room2, "north", "south")
        saved_paths.save_path(self.char, "trip", "n")
        self.assertTrue(saved_paths.try_walk_saved(self.char, "trip"))
        self.assertEqual(self.char.location, self.room2)
        self.assertFalse(saved_paths.try_walk_saved(self.char, "nothing"))

    def test_repeat_hint_once_and_fades(self):
        from world import saved_paths
        self.char.ndb.step_history = []
        out = None
        for _ in range(3):
            for d in ("north", "east", "south", "west"):
                r = saved_paths.record_step(self.char, d)
                out = out or r
        self.assertIsNotNone(out)
        self.assertIn("Gnosis [", out)
        self.assertIn("[|cnewbie|n]", out)
        self.char.db.used_dir = True
        self.char.ndb.step_history = []
        again = None
        for _ in range(3):
            for d in ("north", "east", "south", "west"):
                again = saved_paths.record_step(self.char, d) or again
        self.assertIsNone(again)
        self.assertGreaterEqual(len(saved_paths.REPEAT_HINTS), 20)


class TestCombatReportAndWounds(Base):
    def mob(self, name, hp=100):
        m = create_object("typeclasses.monsters.Monster", key="a " + name, location=self.room1)
        m.db.is_monster = True
        m.db.short_name = name
        m.db.hp = hp
        m.db.max_hp = hp
        return m

    def test_wound_curve(self):
        from world import combat
        m = self.mob("frog", hp=100)
        m.db.max_hp = 100
        for hp, want in ((100, 0.0), (40, 0.0), (25, 0.15), (10, 0.30), (5, 0.45), (0, 0.60)):
            m.db.hp = hp
            self.assertAlmostEqual(combat.wound_penalty(m), want, places=3, msg=hp)
        self.char.db.max_hp = 100
        self.char.db.hp = 10
        self.assertAlmostEqual(combat.wound_penalty(self.char), 0.30, places=3)

    def test_report_toggle_forms(self):
        from commands import combat as cc
        from world import combat
        for raw in (" report on", " reporting off", " status on", " hp off", " percentage on"):
            self.run_cmd(cc.CmdCombat, raw, "combat")
            want = raw.endswith("on")
            self.assertEqual(combat.settings(self.char).get("report", True), want, raw)
        self.char.db.combat_settings = {}
        self.assertTrue(combat.settings(self.char).get("report", True))

    def test_report_line(self):
        from world import combat
        self.char.db.max_hp = 80
        self.char.db.hp = 54
        frog = self.mob("frog", hp=20)
        frog.db.max_hp = 100
        line = combat.combat_report_line(self.char, [frog])
        self.assertIn("You: |g54/80 HP|n.", line)
        self.assertIn("bad shape.", line)
        self.assertNotIn("|Y", line)
        self.assertNotIn("|r", line)

    def test_heal_nudge_and_pools(self):
        from world import combat
        self.char.db.max_hp = 80
        self.char.db.hp = 22
        line = combat.combat_report_line(self.char, [])
        self.assertTrue(any(n in line for n in combat.HEAL_NUDGES), line)
        total = len(combat.WOUND_MISS_LINES) + len(combat.WOUND_MISS_HARSH_LINES)
        self.assertGreaterEqual(total, 20)
        for w in combat.DYING_WARNINGS:
            self.assertIn("|WDIE|n", w)


class TestSlotMachine(Base):
    def setUp(self):
        super().setUp()
        self.shrine = create_object("typeclasses.rooms.Room", key="Gnosis's Shrine")
        self.fountain = build_onboarding.ensure_fountain()
        self.slot = build_onboarding.ensure_slot_room()
        shop_economy.add_purse(self.char, 1000)

    def exits(self, room):
        return {e.key: e.destination for e in room.exits}

    def test_placement(self):
        self.assertEqual(self.exits(self.shrine).get("north"), self.fountain)
        self.assertEqual(self.exits(self.shrine).get("south"), self.slot)
        self.assertEqual(self.exits(self.fountain).get("south"), self.shrine)
        self.assertEqual(self.exits(self.slot).get("north"), self.shrine)
        self.assertTrue(any(getattr(o.db, "slot_machine", False) for o in self.slot.contents))
        self.assertIn("slot", onboarding_quests.STEP_IDS)

    def test_verbs_pull(self):
        from commands import newbie_quests as nq, races, hexing
        self.char.location = self.slot
        for cls, args, cs in ((cmd_onb.CmdSlotPull, "", "spin"), (cmd_onb.CmdSlotPull, "", "gamble"),
                              (cmd_onb.CmdSlotPull, " button", "press"), (cmd_onb.CmdSlotPull, " lever", "pull"),
                              (nq.CmdNewbieQuestAction, " lever", "pull"), (races.CmdPickRace, "", "play"),
                              (hexing.CmdSmear, " button", "press")):
            self.char.ndb.slot_last_pull = 0
            before = shop_economy.purse(self.char)
            out = self.run_cmd(cls, args, cs)
            reward = 50 if "Gnosis pays 50" in out else 0
            self.assertEqual(shop_economy.purse(self.char), before - 10 + self._refund(out) + reward, (cs, args, out))

    def _refund(self, out):
        import re
        m = re.search(r"(\d+) gold rattles", out)
        return int(m.group(1)) if m else 0

    def test_outcomes(self):
        from world import slot_machine
        self.char.location = self.slot

        class R:
            def __init__(self, v):
                self.v = v
            def random(self):
                return self.v
            def choice(self, seq):
                return seq[0]
            def randint(self, a, b):
                return a
        for v, want in ((0.10, "junk"), (0.60, "gold"), (0.80, "gear"), (0.95, "better"), (0.995, "jackpot")):
            self.char.ndb.slot_last_pull = 0
            self.assertEqual(slot_machine.pull(self.char, R(v)), want)
        inv = [o for o in self.char.contents]
        self.assertGreaterEqual(len(inv), 3)
        self.assertTrue(any(o.db.magic for o in inv))
        self.assertIn("slot", self.char.db.onboarding_steps or [])
        self.assertGreaterEqual(len(slot_machine.JUNK_LINES), 20)

    def test_cost_rate_and_elsewhere(self):
        from world import slot_machine
        self.char.location = self.slot
        self.char.ndb.slot_last_pull = 0
        slot_machine.pull(self.char)
        before = shop_economy.purse(self.char)
        slot_machine.pull(self.char)
        self.assertEqual(shop_economy.purse(self.char), before)
        self.assertIn("still spinning", self.text())
        self.char.location = self.shrine
        self.char.ndb.slot_last_pull = 0
        self.assertIsNone(slot_machine.pull(self.char))
        self.assertEqual(shop_economy.purse(self.char), before)
