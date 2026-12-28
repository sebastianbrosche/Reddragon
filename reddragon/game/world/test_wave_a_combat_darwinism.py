"""
Unit tests for HOLM Overnight Wave A:
  1. Race selection on new character creation + no Ghost default
  2. True Level 1 combat pacing (1 swing untrained, 5 to 10 round unarmed TTK, weapon step up, crit cap)
  3. Spectator room-broadcast combat in third person (no New Round divider spam)
  4. Bloodburn (bb) command wired + [BLOOD BAR 100%] formatting
  5. Multi-target kill (rat and slime, rat, slime, rat, kill slime)
  6. Darwinism rebirth leveling (titles Lv 2 to 8+, XP + gold/coin scaling, adjacent streets)
  7. Wandering vs stationary starter mobs (rats/slimes stay; cats/dogs/goblins roam streets only)
"""

import json
import os
import random
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import blood_bar, combat, monsters, races


GAME_ROOT = "/workspace/reddragon/game"


def _read_game_file(rel):
    with open(os.path.join(GAME_ROOT, rel), encoding="utf-8") as f:
        return f.read()


class TestRaceCreationAndDefault(EvenniaTest):
    def test_new_character_never_defaults_to_ghost(self):
        self.char1.db.race = None
        races.ensure_race(self.char1)
        self.assertEqual(races.current_race(self.char1), races.UNCHOSEN)
        self.assertNotEqual(races.current_race(self.char1).lower(), "ghost")

        # Legacy Ghost value is normalized to Unchosen
        self.char1.db.race = "Ghost"
        races.ensure_race(self.char1)
        self.assertEqual(races.current_race(self.char1), races.UNCHOSEN)

    def test_race_creation_prompt_lists_numbered_starters(self):
        prompt = races.format_race_creation_prompt()
        self.assertIn("Choose Your Race", prompt)
        self.assertIn("1.", prompt)
        self.assertIn("Human", prompt)
        self.assertIn("race <name>", prompt)
        first = races.find_race("1")
        self.assertIsNotNone(first)
        self.assertEqual(first["name"], races.ordered_starter_races()[0]["name"])

    def test_unchosen_race_command_picks_and_accepts(self):
        from commands.races import CmdAcceptRace, CmdRace

        self.char1.db.race = None
        races.ensure_race(self.char1)
        msgs = []
        self.char1.msg = lambda text=None, **kw: msgs.append(str(text or ""))

        cmd = CmdRace()
        cmd.caller = self.char1
        cmd.cmdstring = "race"
        cmd.args = " human"
        cmd.func()
        self.assertEqual(self.char1.db.pending_race, "Human")

        acc = CmdAcceptRace()
        acc.caller = self.char1
        acc.cmdstring = "accept"
        acc.args = ""
        acc.func()
        self.assertEqual(races.current_race(self.char1), "Human")


class TestLevel1CombatPacing(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char1.db.level = 1
        self.char1.db.xp = 0
        self.char1.db.kills = 0
        self.char1.db.max_hp = 60
        self.char1.db.hp = 60
        self.char1.db.skills = {}
        self.char1.db.race = "Unchosen"
        for obj in list(self.char1.contents):
            obj.db.wielded = False

    def test_untrained_level1_strictly_one_swing_per_round(self):
        rng = random.Random(42)
        for _ in range(200):
            self.assertEqual(combat.player_swing_count(self.char1, rng=rng), 1)

    def test_trained_double_hit_and_multi_hit_unlock_extra_swings(self):
        rng = random.Random(42)
        self.char1.db.skills = {"double_hit": 80}
        rolls_dh = [combat.player_swing_count(self.char1, rng=rng) for _ in range(100)]
        self.assertIn(2, rolls_dh)
        self.assertNotIn(3, rolls_dh)

        self.char1.db.skills = {"double_hit": 80, "multi_hit": 80}
        rolls_mh = [combat.player_swing_count(self.char1, rng=rng) for _ in range(100)]
        self.assertIn(3, rolls_mh)

    def test_level1_damage_and_crit_tuning(self):
        low, high = combat.player_damage_range(self.char1)
        self.assertEqual((low, high), (1, 3))
        self.assertEqual(combat.player_crit_mult(self.char1), 1.5)

        dagger = create_object("typeclasses.items.GameItem", key="an iron dagger", location=self.char1)
        dagger.db.wielded = True
        dagger.db.damage_bonus = 2
        dagger.db.stats = {"tp": 5}
        w_low, w_high = combat.player_damage_range(self.char1)
        self.assertEqual((w_low, w_high), (2, 5))
        self.assertLessEqual(int(round(w_high * combat.player_crit_mult(self.char1))), 9)

    def test_unarmed_untrained_level1_ttk_is_5_to_10_rounds(self):
        roster = monsters.load_roster()["monsters"]
        by_id = {m["id"]: m for m in roster}
        s = combat.settings(self.char1)

        for mid in ("sewer_rat", "guild_yard_slime", "stray_mongrel", "cobble_goblin"):
            spec = by_id[mid]
            totals = []
            random.seed(1000 + sum(ord(ch) for ch in mid))
            for _ in range(80):
                self.char1.db.hp = 60
                self.char1.db.skills = {}
                mon = create_object("typeclasses.monsters.Monster", key=spec["key"], location=self.room1)
                mon.db.is_monster = True
                mon.db.short_name = spec["short"]
                mon.db.level = 1
                mon.db.base_level = 1
                mon.db.starter_ward = True
                mon.db.max_hp = spec["hp"]
                mon.db.hp = spec["hp"]
                mon.db.dmg_min = spec["dmg"][0]
                mon.db.dmg_max = spec["dmg"][1]
                rounds = 0
                while int(mon.db.hp) > 0 and rounds < 30:
                    rounds += 1
                    combat._player_attacks(self.char1, mon, s)
                mon.delete()
                totals.append(rounds)
            avg_rounds = sum(totals) / float(len(totals))
            self.assertGreaterEqual(avg_rounds, 5.0, "%s avg TTK %.2f too fast" % (mid, avg_rounds))
            self.assertLessEqual(avg_rounds, 10.0, "%s avg TTK %.2f too slow" % (mid, avg_rounds))


class TestSpectatorCombatBroadcast(EvenniaTest):
    def test_bystander_sees_third_person_combat_without_round_dividers(self):
        self.char1.location = self.room1
        self.char2.location = self.room1
        self.char1.db.level = 1
        self.char1.db.hp = 60
        self.char1.db.max_hp = 60
        self.char1.db.skills = {}

        rat = create_object("typeclasses.monsters.Monster", key="a sewer rat", location=self.room1)
        rat.db.is_monster = True
        rat.db.short_name = "sewer rat"
        rat.db.level = 1
        rat.db.base_level = 1
        rat.db.starter_ward = True
        rat.db.max_hp = 30
        rat.db.hp = 30
        rat.db.dmg_min = 1
        rat.db.dmg_max = 2
        rat.db.xp_reward = 30

        self.char1.ndb.combat_target = rat
        p1_msgs = []
        p2_msgs = []
        self.char1.msg = lambda text=None, **kw: p1_msgs.append(str(text or ""))
        self.char2.msg = lambda text=None, **kw: p2_msgs.append(str(text or ""))

        random.seed(7)
        combat._combat_round(self.char1)

        p1_joined = "\n".join(p1_msgs)
        p2_joined = "\n".join(p2_msgs)
        self.assertIn("New Round", p1_joined)
        self.assertNotIn("New Round", p2_joined)
        self.assertIn(self.char1.key, p2_joined)
        self.assertIn("sewer rat", p2_joined.lower())
        self.assertNotIn("You ", p2_joined)
        combat.stop_combat(self.char1)
        rat.delete()


class TestBloodburnCommand(EvenniaTest):
    def test_bloodburn_command_registered_with_bb_alias(self):
        from commands.blood_bar import blood_bar_commands

        cmds = blood_bar_commands()
        self.assertEqual(len(cmds), 1)
        self.assertEqual(cmds[0].key, "bloodburn")
        self.assertIn("bb", cmds[0].aliases)

    def test_blood_bar_100_percent_no_double_percent(self):
        msgs = []
        self.char1.msg = lambda text=None, **kw: msgs.append(str(text or ""))
        self.char1.db.blood_bar = 80
        blood_bar.add_blood_on_kill(self.char1)
        joined = "\n".join(msgs)
        self.assertIn("[BLOOD BAR 100%]", joined)
        self.assertNotIn("100%%", joined)

    def test_bloodburn_executes_in_combat_and_drains_bar(self):
        rat = create_object("typeclasses.monsters.Monster", key="a sewer rat", location=self.room1)
        rat.db.is_monster = True
        rat.db.short_name = "sewer rat"
        rat.db.level = 1
        rat.db.max_hp = 30
        rat.db.hp = 30
        msgs = []
        self.char1.msg = lambda text=None, **kw: msgs.append(str(text or ""))
        self.char1.ndb.combat_target = rat
        self.char1.db.blood_bar = 100
        ok, msg = blood_bar.execute_bloodburn(self.char1)
        self.assertTrue(ok, msg)
        self.assertIn("BLOOD BURN (100%)", "\n".join(msgs))
        self.assertEqual(int(self.char1.db.blood_bar), 0)
        self.assertLess(int(rat.db.hp), 30)
        combat.stop_combat(self.char1)
        rat.delete()


class TestMultiTargetKill(EvenniaTest):
    def test_split_kill_targets_variants(self):
        from commands.combat import _split_kill_targets

        self.assertEqual(_split_kill_targets("rat and slime"), ["rat", "slime"])
        self.assertEqual(_split_kill_targets("rat, slime"), ["rat", "slime"])
        self.assertEqual(_split_kill_targets("rat, kill slime"), ["rat", "slime"])
        self.assertEqual(_split_kill_targets("rat and kill slime"), ["rat", "slime"])

    def test_multi_kill_queues_second_target_and_advances_on_death(self):
        from commands.combat import CmdKill

        rat = create_object("typeclasses.monsters.Monster", key="a sewer rat", location=self.room1)
        rat.db.is_monster = True
        rat.db.short_name = "sewer rat"
        rat.db.level = 1
        rat.db.max_hp = 10
        rat.db.hp = 10
        rat.db.xp_reward = 20

        slime = create_object("typeclasses.monsters.Monster", key="a pale gutter slime", location=self.room1)
        slime.db.is_monster = True
        slime.db.short_name = "pale gutter slime"
        slime.db.level = 1
        slime.db.max_hp = 10
        slime.db.hp = 10
        slime.db.xp_reward = 20

        cmd = CmdKill()
        cmd.caller = self.char1
        cmd.cmdstring = "kill"
        cmd.args = " rat and slime"
        cmd.func()

        self.assertEqual(self.char1.ndb.combat_target, rat)
        self.assertEqual(self.char1.ndb.combat_queue, [slime])

        with patch("world.monsters.on_monster_death", return_value=0.5):
            combat.monster_died(self.char1, rat)

        self.assertEqual(self.char1.ndb.combat_target, slime)
        self.assertEqual(self.char1.ndb.combat_queue, [])
        combat.stop_combat(self.char1)
        rat.delete()
        slime.delete()


class TestDarwinismRebirthAndGoldScaling(unittest.TestCase):
    def test_tier_words_distinct_per_rebirth_level(self):
        from typeclasses.monsters import tier_word

        expected = {
            1: "",
            2: "seasoned",
            3: "hardened",
            4: "experienced",
            5: "veteran",
            6: "battle-scarred",
            7: "grizzled",
            8: "relentless",
            12: "dreaded",
        }
        for lvl, word in expected.items():
            self.assertEqual(tier_word(lvl), word)

    def test_rebirth_scales_level_xp_and_coins(self):
        spec = {"id": "sewer_rat", "hp": 13, "dmg": [1, 3], "xp": 30, "playground": True, "home": "S_12_31"}
        prev = None
        for kills in range(0, 8):
            st = monsters.scaled_stats(spec, kills)
            self.assertEqual(st["level"], kills + 1)
            if prev is not None:
                self.assertGreater(st["xp"], prev["xp"])
                self.assertGreater(st["max_hp"], prev["max_hp"])
                self.assertGreater(st["coin_value"], prev["coin_value"])
            prev = st

        rng = random.Random(12)
        b1, s1, g1 = monsters.coin_drops_for_level(1, rng=rng)
        b5, s5, g5 = monsters.coin_drops_for_level(5, rng=rng)
        self.assertGreater(b5 + s5 * 10 + g5 * 100, b1 + s1 * 10 + g1 * 100)
        self.assertGreaterEqual(g5, 1)


class TestWanderingVsStationaryMobs(EvenniaTest):
    def test_stationary_vs_wandering_classification(self):
        def _fake(mid, short, guard=False):
            return SimpleNamespace(
                key="a " + short,
                db=SimpleNamespace(is_monster=True, monster_id=mid, short_name=short, city_guard=guard, stationary=False, wanders=False),
            )

        self.assertFalse(monsters.is_wandering_monster(_fake("sewer_rat", "sewer rat")))
        self.assertFalse(monsters.is_wandering_monster(_fake("guild_yard_slime", "pale gutter slime")))
        self.assertFalse(monsters.is_wandering_monster(_fake("guard", "Watchman of Valenholm", guard=True)))

        self.assertTrue(monsters.is_wandering_monster(_fake("alley_tom", "lean alley cat")))
        self.assertTrue(monsters.is_wandering_monster(_fake("stray_mongrel", "stray mongrel")))
        self.assertTrue(monsters.is_wandering_monster(_fake("street_dog", "scruffy street dog")))
        self.assertTrue(monsters.is_wandering_monster(_fake("cobble_goblin", "cobble goblin")))

    def test_wandering_mob_moves_to_street_room_not_safe_room_and_not_in_combat(self):
        street_a = create_object("typeclasses.rooms.Room", key="Cloud Road")
        street_b = create_object("typeclasses.rooms.Room", key="Titan Street")
        safe_guild = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        street_a.db.illium_room = True
        street_a.db.illium_kind = "street"
        street_b.db.illium_room = True
        street_b.db.illium_kind = "street"
        safe_guild.db.illium_room = True
        safe_guild.db.illium_kind = "street"

        create_object("typeclasses.exits.Exit", key="east", location=street_a, destination=street_b)
        create_object("typeclasses.exits.Exit", key="west", location=street_b, destination=street_a)
        create_object("typeclasses.exits.Exit", key="south", location=street_a, destination=safe_guild)
        create_object("typeclasses.exits.Exit", key="north", location=street_b, destination=street_a)

        goblin = create_object("typeclasses.monsters.Monster", key="a cobble goblin", location=street_a)
        goblin.db.is_monster = True
        goblin.db.monster_id = "cobble_goblin"
        goblin.db.short_name = "cobble goblin"
        goblin.db.level = 1

        # In combat -> must NOT wander
        self.char1.location = street_a
        self.char1.ndb.combat_target = goblin
        self.assertFalse(monsters.wander_monster(goblin, force=True))
        self.assertEqual(goblin.location, street_a)

        # Out of combat -> wanders to street_b, never to Adventurer Guild Entrance
        self.char1.ndb.combat_target = None
        moved = monsters.wander_monster(goblin, force=True)
        self.assertTrue(moved)
        self.assertEqual(goblin.location, street_b)

        goblin.delete()
        street_a.delete()
        street_b.delete()
        safe_guild.delete()


class TestWaveANoDashes(unittest.TestCase):
    def test_no_em_or_en_dashes(self):
        for rel in (
            "world/combat.py",
            "commands/combat.py",
            "world/monsters.py",
            "typeclasses/monsters.py",
            "world/races.py",
            "commands/races.py",
            "commands/blood_bar.py",
            "world/blood_bar.py",
            "server/conf/autologin.py",
            "typeclasses/characters.py",
            "world/test_wave_a_combat_darwinism.py",
        ):
            src = _read_game_file(rel)
            self.assertNotIn(chr(0x2014), src, rel)
            self.assertNotIn(chr(0x2013), src, rel)
