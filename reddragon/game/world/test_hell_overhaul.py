"""
Tests for the HOLM death and Hell overhaul (Islands of Myth death procedure,
27 Dec 2026): HELL banner, Lucifer, Charon crossing, Tunnel of Flame return,
[death] broadcast, wimpy auto-flee and guard recognition.

No em dashes or en dashes.
"""

import os
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from evennia.utils import create  # noqa: E402
from evennia.utils.test_resources import EvenniaTest  # noqa: E402

from world import hell_overhaul as ho  # noqa: E402
from world.areas import hell  # noqa: E402


class FakeScheduler:
    def __init__(self):
        self.calls = []

    def __call__(self, secs, func, *args):
        self.calls.append((secs, func, args))

    def run(self):
        for secs, func, args in sorted(self.calls, key=lambda c: c[0]):
            func(*args)


class HellWorldMixin:
    def build_hell(self):
        rooms = {}
        for rid, title in (("hell_hub", "HELL"), ("hell_resurrection", "Hall of Resurrection"),
                           ("hell_reincarnate", "Hall of Reincarnation"), ("hell_ferry", "Docks of the River Acheron"),
                           ("hell_edge_of_life", "Edge of Life"), ("hell_tunnel_1", "Tunnel of Flame"),
                           ("hell_tunnel_2", "Tunnel of Flame"), ("hell_tunnel_3", "Tunnel of Flame"),
                           ("hell_tunnel_4", "Tunnel of Flame")):
            room = create.create_object("typeclasses.rooms.Room", key=title)
            room.tags.add(rid, category="hell_id")
            rooms[rid] = room
        self.guild = create.create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        links = [("hell_hub", "east", "hell_resurrection"), ("hell_hub", "west", "hell_reincarnate"),
                 ("hell_hub", "south", "hell_ferry"), ("hell_edge_of_life", "east", "hell_tunnel_1"),
                 ("hell_tunnel_1", "east", "hell_tunnel_2"), ("hell_tunnel_2", "east", "hell_tunnel_3"),
                 ("hell_tunnel_3", "east", "hell_tunnel_4")]
        opp = {"east": "west", "west": "east", "south": "north"}
        for a, d, b in links:
            create.create_object("typeclasses.exits.Exit", key=d, location=rooms[a], destination=rooms[b])
            create.create_object("typeclasses.exits.Exit", key=opp[d], location=rooms[b], destination=rooms[a])
        create.create_object("typeclasses.exits.Exit", key="east", location=rooms["hell_tunnel_4"], destination=self.guild)
        self.rooms = rooms
        self.lucifer = create.create_object("typeclasses.objects.Object", key="Lucifer Morningstar",
                                            location=rooms["hell_hub"])
        self.lucifer.db.desc = ho.LUCIFER_DESC
        self.boat = create.create_object("typeclasses.objects.Object", key="a longboat", location=rooms["hell_ferry"])
        self.boat.tags.add("hell_longboat", category="hell_prop")
        self.charon = create.create_object("typeclasses.objects.Object", key="Charon, the Ferryman",
                                           location=rooms["hell_ferry"])
        self.charon.aliases.add(["ferryman", "charon"])
        self.charon.db.desc = ho.CHARON_DESC
        self.charon.db.hell_npc = True
        self.charon.db.stands_on_longboat = True

    def make_dead(self, char, room="hell_hub"):
        char.db.level = 10
        char.db.xp = 5000
        char.db.max_hp = 100
        char.db.hp = 100
        hell.enter_hell(char, killer="test")
        char.move_to(self.rooms[room], quiet=True)

    def capture(self, char):
        msgs = []
        orig = char.msg

        def fake(text=None, **kwargs):
            if isinstance(text, tuple):
                text = text[0]
            msgs.append(str(text))
        char.msg = fake
        return msgs, orig


class TestHellContent(unittest.TestCase):
    def test_hub_is_hell_with_ascii_and_iom_exits(self):
        hub = hell.rooms_by_id()["hell_hub"]
        self.assertEqual(hub["title"], "HELL")
        self.assertIn("Hot FLAMES welcome you to", hub["desc"])
        self.assertIn("___ ______________.____    .____", hub["desc"])
        self.assertEqual(hub["exits"], {"east": "hell_resurrection", "west": "hell_reincarnate", "south": "hell_ferry"})

    def test_return_walk_rooms(self):
        rooms = hell.rooms_by_id()
        self.assertEqual(rooms["hell_edge_of_life"]["exits"], {"east": "hell_tunnel_1"})
        self.assertIn("creaking dock", rooms["hell_edge_of_life"]["desc"])
        self.assertIn("Vines of red death", rooms["hell_tunnel_1"]["desc"])
        self.assertIn("faint screaming", rooms["hell_tunnel_2"]["desc"])
        self.assertIn("cool here", rooms["hell_tunnel_3"]["desc"])
        self.assertIn("radiates evil", rooms["hell_tunnel_4"]["desc"])
        self.assertEqual(rooms["hell_tunnel_4"]["exits"], {"west": "hell_tunnel_3"})

    def test_descriptions(self):
        self.assertIn("bat-like wings", ho.LUCIFER_DESC)
        self.assertIn("skull covered with a film of skin", ho.CHARON_DESC)
        rooms = hell.rooms_by_id()
        self.assertIn("This hall is filled with the souls", rooms["hell_resurrection"]["desc"])
        self.assertIn("This is the hall for souls", rooms["hell_reincarnate"]["desc"])

    def test_no_dash_characters(self):
        for rel in ("world/hell_overhaul.py", "commands/hell_commands.py", "world/areas/hell.py"):
            with open(os.path.join(GAME, rel), encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn(chr(0x2014), text, rel)
            self.assertNotIn(chr(0x2013), text, rel)


class TestDeathBroadcast(EvenniaTest, HellWorldMixin):
    def setUp(self):
        super().setUp()
        self.build_hell()

    def test_death_broadcast_line(self):
        guard = create.create_object("typeclasses.objects.Object", key="A Valenholm City Guard")
        self.assertEqual(ho.death_broadcast_line(self.char1, guard), "[death]: %s died (A Valenholm City Guard)." % self.char1.key)
        self.assertEqual(ho.death_broadcast_line(self.char1, None), "[death]: %s died (Misadventure)." % self.char1.key)

    def test_player_died_sends_iom_lines_and_banner(self):
        from world import combat

        hub = self.rooms["hell_hub"]
        self.char1.move_to(self.rooms["hell_resurrection"], quiet=True)
        self.char1.move_to(hub, quiet=True)
        self.char1.db.max_hp = 50
        msgs, orig = self.capture(self.char1)
        try:
            combat.player_died(self.char1, None)
        finally:
            self.char1.msg = orig
        text = "\n".join(msgs)
        self.assertIn("You fall to the ground DEAD!", text)
        self.assertIn("|r[Death]|n %s " % self.char1.key, text)
        self.assertIn("You drop to the ground with an audible Thump.", text)
        self.assertIn("Your corpse is sucked away.", text)
        self.assertIn("You land in HELL.", text)
        self.assertIn("Hot FLAMES welcome you to", text)
        self.assertTrue(self.char1.db.in_hell)


class TestCharon(EvenniaTest, HellWorldMixin):
    def setUp(self):
        super().setUp()
        self.build_hell()

    def test_talk_explains_toll(self):
        self.make_dead(self.char1, "hell_ferry")
        text = ho.charon_talk(self.char1)
        self.assertIn("Charon tells you: I am capable of returning you to the Land of the Living", text)
        self.assertIn("enter or board my boat", text)
        self.assertIn("15%", text)

    def test_talk_command_does_not_board(self):
        from commands.v5_commands import try_ferryman_request

        self.make_dead(self.char1, "hell_ferry")
        msgs, orig = self.capture(self.char1)
        try:
            self.assertTrue(try_ferryman_request(self.char1, ""))
        finally:
            self.char1.msg = orig
        self.assertIn("Charon tells you", "\n".join(msgs))
        self.assertEqual(ho._hell_id(self.char1.location), "hell_ferry")

    def test_crossing_charges_once_and_lands_at_edge(self):
        self.make_dead(self.char1, "hell_ferry")
        before = int(self.char1.db.xp)
        msgs, orig = self.capture(self.char1)
        sched = FakeScheduler()
        try:
            self.assertTrue(ho.start_crossing(self.char1, 0, scheduler=sched))
            self.assertFalse(ho.start_crossing(self.char1, 0, scheduler=sched))  # no double boarding
            sched.run()
        finally:
            self.char1.msg = orig
        text = "\n".join(msgs)
        for line in ("You step onto the longboat.", "The boat drifts off slowly into the fog.",
                     "Charon, the Ferryman leans on his rowing stick.",
                     "The fog begins to thin as you near the other side.",
                     "You feel a slight bump as the boat comes to rest.",
                     "Until we meet again, mortal...", "You shiver.", "You feel drained.",
                     "You step from the boat."):
            self.assertIn(line, text)
        self.assertLess(int(self.char1.db.xp), before)
        self.assertEqual(ho._hell_id(self.char1.location), "hell_edge_of_life")
        self.assertTrue(self.char1.db.in_hell)
        self.assertTrue(self.char1.db.hell_returning)
        self.assertLessEqual(max(c[0] for c in sched.calls), 5.0)

    def test_moon_silt_discount(self):
        self.make_dead(self.char1, "hell_ferry")
        self.char1.db.moon_silt = 5
        pct, lost, used = ho.charge_ferry_toll(self.char1, 5)
        self.assertEqual((pct, used), (10, 5))

    def test_boarding_commands_exist(self):
        from commands.hell_commands import CmdBoardBoat, hell_overhaul_commands
        from commands.v5_commands import CmdFerryAlias

        for verb in ("embark", "board"):
            self.assertIn(verb, list(CmdFerryAlias.aliases) + [CmdBoardBoat.key] + CmdBoardBoat.aliases)
        self.assertIn("enter boat", CmdBoardBoat.aliases)
        self.assertEqual(len(hell_overhaul_commands()), 2)

    def test_board_away_from_docks(self):
        self.make_dead(self.char1, "hell_hub")
        msgs, orig = self.capture(self.char1)
        try:
            ho.start_crossing(self.char1)
        finally:
            self.char1.msg = orig
        self.assertIn("Docks of the River Acheron", "\n".join(msgs))

    def test_docks_appearance(self):
        self.make_dead(self.char1, "hell_ferry")
        from evennia.utils.ansi import parse_ansi

        text = parse_ansi(self.rooms["hell_ferry"].return_appearance(self.char1), strip_ansi=True)
        self.assertIn("Docks of the River Acheron [exits: north]", text)
        self.assertIn("A longboat floating at the end of the dock.", text)
        self.assertIn("Standing on the longboat:", text)
        self.assertIn("Charon, the Ferryman", text)

    def test_lucifer_sneer_on_return_to_hub(self):
        self.make_dead(self.char1, "hell_resurrection")
        msgs, orig = self.capture(self.char1)
        try:
            self.char1.move_to(self.rooms["hell_hub"], quiet=True)
        finally:
            self.char1.msg = orig
        self.assertIn(ho.LUCIFER_SNEER, "\n".join(msgs))
        look = self.lucifer.db.desc
        self.assertIn("golden curls", look)


class TestReturnWalk(EvenniaTest, HellWorldMixin):
    def setUp(self):
        super().setUp()
        self.build_hell()

    def test_walk_east_to_guild_restores_life(self):
        char = self.char1
        self.make_dead(char, "hell_ferry")
        ho.start_crossing(char, 0, instant=True)
        self.assertEqual(ho._hell_id(char.location), "hell_edge_of_life")
        char.db.hp = 1
        for rid in ("hell_tunnel_1", "hell_tunnel_2", "hell_tunnel_3", "hell_tunnel_4"):
            ex = [e for e in char.location.exits if e.key == "east"][0]
            ex.at_traverse(char, ex.destination)
            self.assertEqual(ho._hell_id(char.location), rid)
            self.assertTrue(char.db.in_hell, "still a soul inside the tunnel")
        msgs, orig = self.capture(char)
        try:
            ex = [e for e in char.location.exits if e.key == "east"][0]
            ex.at_traverse(char, ex.destination)
        finally:
            char.msg = orig
        self.assertEqual(char.location, self.guild)
        self.assertIn("You enter the land of the living once more.", "\n".join(msgs))
        self.assertFalse(char.db.in_hell)
        self.assertFalse(char.db.dead)
        self.assertFalse(char.db.hell_returning)
        self.assertEqual(int(char.db.hp), int(char.db.max_hp))


class TestWimpy(EvenniaTest, HellWorldMixin):
    def setUp(self):
        super().setUp()
        self.build_hell()

    def run_wimpy(self, arg):
        from commands.hell_commands import CmdWimpy

        cmd = CmdWimpy()
        cmd.caller = self.char1
        cmd.args = arg
        cmd.cmdstring = "wimpy"
        msgs, orig = self.capture(self.char1)
        try:
            cmd.func()
        finally:
            self.char1.msg = orig
        return "\n".join(msgs)

    def test_wimpy_command(self):
        out = self.run_wimpy(" 50")
        self.assertIn("Wimpy now set to: 50%", out)
        self.assertEqual(self.char1.db.wimpy, 50)
        out = self.run_wimpy(" 0")
        self.assertIn("Wimpy now set to: 0%", out)
        self.assertIn("You never flee.", out)
        out = self.run_wimpy(" 500")
        self.assertIn("0 to 100", out)

    def test_wimpy_threshold(self):
        c = self.char1
        c.db.max_hp = 100
        c.db.hp = 50
        c.db.wimpy = 50
        self.assertTrue(ho.wimpy_threshold_hit(c))
        c.db.hp = 51
        self.assertFalse(ho.wimpy_threshold_hit(c))
        c.db.wimpy = 0
        c.db.hp = 1
        self.assertFalse(ho.wimpy_threshold_hit(c))

    def test_wimpy_flees_through_exit(self):
        c = self.char1
        room = self.rooms["hell_hub"]
        c.move_to(room, quiet=True)
        c.db.max_hp = 100
        c.db.hp = 30
        c.db.wimpy = 50
        msgs, orig = self.capture(c)
        try:
            fled = ho.check_wimpy(c, shock_chance=0.0)
        finally:
            c.msg = orig
        self.assertTrue(fled)
        self.assertNotEqual(c.location, room)
        text = "\n".join(msgs)
        self.assertIn("You yell 'Exit stage ", text)
        self.assertIn("You run away!", text)
        self.assertIn("You run into the room huffing and puffing.", text)

    def test_wimpy_shock(self):
        c = self.char1
        room = self.rooms["hell_hub"]
        c.move_to(room, quiet=True)
        c.db.max_hp = 100
        c.db.hp = 30
        c.db.wimpy = 50
        msgs, orig = self.capture(c)
        try:
            fled = ho.check_wimpy(c, shock_chance=1.0)
        finally:
            c.msg = orig
        self.assertFalse(fled)
        self.assertEqual(c.location, room)
        self.assertIn("You are in SHOCK and CAN NOT MOVE!", "\n".join(msgs))


class TestGuardMemory(EvenniaTest, HellWorldMixin):
    def setUp(self):
        super().setUp()
        self.build_hell()

    def test_guard_recognizes_attacker(self):
        from world import combat

        street = create.create_object("typeclasses.rooms.Room", key="Tidebell Square")
        away = create.create_object("typeclasses.rooms.Room", key="Side Street")
        create.create_object("typeclasses.exits.Exit", key="north", location=street, destination=away)
        guard = create.create_object("typeclasses.cityfolk.CityNPC", key="A Valenholm City Guard", location=street)
        self.assertTrue(ho.is_city_guard(guard))
        ho.make_guard_fightable(guard)
        self.assertTrue(combat.is_monster(guard))
        c = self.char1
        c.move_to(street, quiet=True)
        c.db.max_hp = 500
        c.db.hp = 500
        combat.start_combat(c, guard)
        self.assertIn(str(c.id), dict(guard.db.guard_memory or {}))
        combat.stop_combat(c)
        c.move_to(away, quiet=True)
        msgs, orig = self.capture(c)
        try:
            c.move_to(street, quiet=True)
        finally:
            c.msg = orig
        self.assertIn("%s recognizes %s and attacks!" % (guard.key, c.key), "\n".join(msgs))
        self.assertEqual(c.ndb.combat_target, guard)
        combat.stop_combat(c)

    def test_guard_forgets_after_five_minutes(self):
        street = create.create_object("typeclasses.rooms.Room", key="Tidebell Square")
        guard = create.create_object("typeclasses.cityfolk.CityNPC", key="A Valenholm City Guard", location=street)
        c = self.char1
        guard.db.guard_memory = {str(c.id): time.time() - 301}
        c.location = None
        c.move_to(street, quiet=True)
        self.assertIsNone(c.ndb.combat_target)
        self.assertNotIn(str(c.id), dict(guard.db.guard_memory or {}))
