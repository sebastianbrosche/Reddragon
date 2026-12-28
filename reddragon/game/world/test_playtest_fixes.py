"""Live playtest UX fixes (telnet session of 27 Dec 2026).

1. Cinder Ferryman answers ask/talk/pay and the verbs embark, board, cross, ride, passage.
2. wear all / equip all / don all work (wear was hidden by the combat 'hold' command).
3. No Illium guard names remain in the city folk data.
4. Starter street monsters escalate at most +1 level.
5. Hell arrival text points to resurrect, ferry, or a live Healer.
6. Level 2 XP prompt uses the canonical curve (2200).
7. Adaptation text prints once per fight per damage type.
8. Starter mobs never crit and never burst a Level 1 player.
9. resurrect answers to res, revive and rise.

No em dashes or en dashes.
"""

import json
import os
import sys
import unittest
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from evennia.utils.test_resources import EvenniaTest  # noqa: E402


def read(rel):
    with open(os.path.join(GAME, rel), encoding="utf-8") as f:
        return f.read()


class FakeCaller:
    def __init__(self, in_hell=False):
        self.db = SimpleNamespace(in_hell=in_hell, dead=False, hp=10)
        self.ndb = SimpleNamespace()
        self.location = None
        self.msgs = []

    def msg(self, text=None, **kwargs):
        self.msgs.append(text)


class TestFerrymanVerbs(unittest.TestCase):
    def test_ferry_aliases_cover_natural_verbs(self):
        from commands.v5_commands import CmdFerryAlias, CmdPayFerryman

        for verb in ("embark", "cross", "ride", "passage"):
            self.assertIn(verb, CmdFerryAlias.aliases)
        self.assertNotIn("board", CmdFerryAlias.aliases)

    def test_ferry_survives_charon_board_command(self):
        from commands.default_cmdsets import CharacterCmdSet

        cs = CharacterCmdSet()
        found = {}
        for c in cs.commands:
            for n in [c.key] + list(c.aliases or []):
                found.setdefault(n, c.__class__.__name__)
        self.assertEqual(found.get("ferry"), "CmdFerryAlias")
        for verb in ("embark", "cross", "ride", "passage"):
            self.assertEqual(found.get(verb), "CmdFerryAlias", verb)
        self.assertEqual(found.get("board"), "CmdBoardBoat")
        self.assertEqual(found.get("pay"), "CmdPayFerryman")

    def test_ferry_alias_delegates_to_hell_ferry_when_dead(self):
        from commands.v5_commands import CmdFerryAlias, _at_cinder_ferry

        self.assertTrue(_at_cinder_ferry(FakeCaller(in_hell=True)))
        self.assertFalse(_at_cinder_ferry(FakeCaller(in_hell=False)))
        self.assertEqual(CmdFerryAlias.key, "ferry")

    def test_talk_and_ask_route_to_ferryman(self):
        src = read("commands/quests.py")
        self.assertIn("try_ferryman_request", src)
        self.assertIn('"ferryman" in (target.key or "").lower()', src)

    def test_landing_description_mentions_ferry(self):
        src = read("world/areas/hell.py")
        self.assertIn("To cross at once, type ferry (or ask the Ferryman for passage).", src)
        self.assertNotIn("To cross at once, ask the Ferryman for passage.", src)

    def test_pay_outside_hell_is_polite(self):
        from commands.v5_commands import CmdPayFerryman

        cmd = CmdPayFerryman()
        cmd.caller = FakeCaller(in_hell=False)
        cmd.args = " ferryman"
        cmd.cmdstring = "pay"
        cmd.func()
        self.assertIn("Pay whom?", cmd.caller.msgs[-1])


class TestResurrectAliases(unittest.TestCase):
    def test_aliases(self):
        from commands.wave3_commands import CmdResurrect

        for verb in ("res", "revive", "rise"):
            self.assertIn(verb, CmdResurrect.aliases)


class TestWearAll(EvenniaTest):
    def _run(self, raw):
        from commands.equipment import CmdWear

        verb, _, args = raw.partition(" ")
        cmd = CmdWear()
        cmd.caller = self.char1
        cmd.args = (" " + args) if args else ""
        cmd.cmdstring = verb
        cmd.session = None
        cmd.raw_string = raw
        self.char1.msg_contents = lambda *a, **k: None
        got = []
        orig = self.char1.msg
        self.char1.msg = lambda text=None, **kw: got.append(str(text[0] if isinstance(text, tuple) else text))
        try:
            cmd.func()
        finally:
            self.char1.msg = orig
        return "\n".join(got)

    def test_wear_is_registered_and_not_shadowed(self):
        from commands.default_cmdsets import CharacterCmdSet

        cs = CharacterCmdSet()
        keys = {}
        for c in cs.commands:
            keys[c.key] = c
            for a in c.aliases or []:
                keys.setdefault(a, c)
        self.assertIn("wear", keys)
        self.assertEqual(keys["wear"].__class__.__name__, "CmdWear")
        for alias in ("equip", "don"):
            self.assertIn(alias, keys)
        self.assertEqual(keys["hold"].__class__.__name__, "CmdHold")

    def test_wear_all_with_only_weapons_is_understood(self):
        from evennia.utils.create import create_object

        sword = create_object("typeclasses.items.GameItem", key="a rusty shortsword", location=self.char1)
        sword.db.category = "weapon"
        out = self._run("wear all")
        self.assertIn("not carrying anything you can wear", out)

    def test_wear_all_puts_on_armor(self):
        from evennia.utils.create import create_object

        helm = create_object("typeclasses.items.GameItem", key="a leather cap", location=self.char1)
        helm.db.category = "armor"
        helm.db.slot = "head"
        out = self._run("equip all")
        self.assertNotIn("doesn't understand", out)
        self.assertTrue(helm.is_worn, out)


class TestIlliumNames(unittest.TestCase):
    def test_city_folk_data_uses_valenholm(self):
        path = "/workspace/reddragon/data/illium_city.json"
        if not os.path.exists(path):
            self.skipTest("city data not present")
        data = json.load(open(path, encoding="utf-8"))
        for npc in data["npcs"]:
            self.assertNotIn("Illium", npc["key"])
            self.assertNotIn("An Valenholm", npc["key"])
            for a in npc.get("aliases", []):
                self.assertNotIn("illium", a.lower())
        for room in data["rooms"].values():
            for line in room.get("ambient") or []:
                self.assertNotIn("Illium City Guard", line)
                self.assertNotIn("Watchman of Illium", line)


class TestStarterEscalation(unittest.TestCase):
    def test_starter_rat_scales_through_rebirths(self):
        from world import monsters

        spec = {"id": "sewer_rat", "hp": 13, "dmg": [1, 3], "xp": 30, "playground": True, "home": "S_12_31"}
        base = monsters.scaled_stats(spec, 0)
        lv2 = monsters.scaled_stats(spec, 1)
        later = monsters.scaled_stats(spec, 4)
        self.assertEqual(base["level"], 1)
        self.assertEqual(lv2["level"], 2)
        self.assertEqual(later["level"], 5)
        self.assertGreater(later["xp"], lv2["xp"])
        self.assertGreater(later["coin_value"], lv2["coin_value"])

    def test_non_starter_still_escalates(self):
        from world import monsters

        spec = {"id": "deep", "hp": 24, "dmg": [2, 4], "xp": 30, "home": "X_1_1"}
        self.assertEqual(monsters.scaled_stats(spec, 8)["level"], 9)


class TestHellText(unittest.TestCase):
    def test_arrival_text(self):
        src = read("world/combat.py")
        self.assertNotIn("or resurrect, reborn or ferry.", src)
        self.assertIn("Type hell to see your roads back: resurrect, ferry, or wait for a live Healer to cast reborn.", src)

    def test_hell_command_mentions_healer(self):
        src = read("commands/wave3_commands.py")
        self.assertIn("Reincarnation (reborn) is done only by a live experienced Healer.", src)


class TestLevelTwoXp(unittest.TestCase):
    def test_curve_matches_canonical(self):
        from world import combat
        from world.v4_core import xp_for_level

        self.assertEqual(combat.xp_to_next(1), xp_for_level(2))
        self.assertEqual(combat.xp_to_next(1), 2200)
        for lv in range(1, 60):
            self.assertEqual(combat.xp_to_next(lv), xp_for_level(lv + 1))


class TestAdaptationSpam(unittest.TestCase):
    def test_notice_once_per_fight_and_type(self):
        from world import combat

        attacker = SimpleNamespace(ndb=SimpleNamespace())
        rat = SimpleNamespace(id=7)
        first = combat.adaptation_notice(attacker, rat, "slash", " adapted slash")
        second = combat.adaptation_notice(attacker, rat, "slash", " adapted slash")
        other = combat.adaptation_notice(attacker, rat, "fire", " adapted fire")
        self.assertEqual(first, " adapted slash")
        self.assertEqual(second, "")
        self.assertEqual(other, " adapted fire")
        attacker.ndb.darwin_notice_seen = set()
        self.assertEqual(combat.adaptation_notice(attacker, rat, "slash", " adapted slash"), " adapted slash")


class TestStarterCrits(unittest.TestCase):
    def test_gentle_starter_detection(self):
        from world import combat

        starter = SimpleNamespace(db=SimpleNamespace(starter_ward=True, level=2, is_monster=True))
        tough = SimpleNamespace(db=SimpleNamespace(starter_ward=False, level=9, is_monster=True))
        low = SimpleNamespace(db=SimpleNamespace(starter_ward=False, level=2, is_monster=True))
        self.assertTrue(combat.is_gentle_starter(starter))
        self.assertTrue(combat.is_gentle_starter(low))
        self.assertFalse(combat.is_gentle_starter(tough))

    def test_monster_attack_code_blocks_starter_crits(self):
        src = read("world/combat.py")
        self.assertIn("if crit and is_gentle_starter(target):", src)
        self.assertIn("int(char.db.max_hp or 60) // 5", src)


class TestNoDashes(unittest.TestCase):
    def test_changed_files_have_no_long_dashes(self):
        for rel in ("commands/equipment.py", "commands/quests.py", "commands/v5_commands.py",
                    "commands/wave3_commands.py", "world/combat.py", "world/monsters.py",
                    "world/spells.py", "world/areas/hell.py", "world/test_playtest_fixes.py"):
            src = read(rel)
            self.assertNotIn(chr(0x2014), src, rel)
            self.assertNotIn(chr(0x2013), src, rel)
