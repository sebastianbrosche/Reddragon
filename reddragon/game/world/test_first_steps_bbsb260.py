"""Tests for first-time player onboarding (BBSB-260)."""

from evennia.utils.test_resources import EvenniaCommandTest

from commands.first_steps import CmdHints
from world import first_steps as fs
from world import first_steps_pacing as pacing
from world import level_up_cheers as cheers


class TestRewrite(EvenniaCommandTest):
    def test_rewrites(self):
        cases = {
            "go north": "north",
            "walk n": "north",
            "head east": "east",
            "go to the south": "south",
            "pick up sword": "get sword",
            "pick up the rusty sword": "get rusty sword",
            "pick sword up": "get sword",
            "look at rat": "look rat",
            "look at the rat": "look rat",
            "examine rat": "look rat",
            "talk to maren": "talk maren",
            "fight rat": "kill rat",
            "what am i carrying": "inventory",
            "where am i": "look",
            "pick human": "pick human",
            "say go north": "say go north",
            "go with human": "go with human",
            "n": "n",
        }
        for raw, want in cases.items():
            self.assertEqual(fs.rewrite_plain_english(raw), want, raw)


class TestHints(EvenniaCommandTest):
    def test_new_character_marked(self):
        self.assertTrue(self.char1.db.first_steps_active)

    def test_hints_progress_and_toggle(self):
        c = self.char1
        c.db.first_steps_active = True
        self.assertIsNotNone(fs.next_hint(c))
        fs.note_input(c, "look")
        self.assertIn("look", fs._done(c))
        fs.note_input(c, "n")
        self.assertIn("move", fs._done(c))
        self.call(CmdHints(), "off", "Hints are off.")
        self.assertFalse(fs.active(c))
        self.call(CmdHints(), "on", "Hints are on.")
        self.assertTrue(fs.active(c))

    def test_suggest(self):
        c = self.char1
        s = fs.suggest(c, "nroth")
        self.assertTrue(s and "north" in s, s)
        s = fs.suggest(c, "invntory")
        self.assertTrue(s and "inventory" in s, s)
        self.assertIsNone(fs.suggest(c, "look"))

    def _run(self, raw):
        msgs = []
        orig = self.char1.msg

        def rec(text=None, *a, **kw):
            if isinstance(text, tuple):
                text = text[0]
            if isinstance(text, str):
                msgs.append(text)
            return orig(text, *a, **kw)

        self.char1.msg = rec
        try:
            self.char1.execute_cmd(raw)
        finally:
            self.char1.msg = orig
        return "\n".join(msgs)

    def test_plain_english_and_typos_live_path(self):
        c = self.char1
        out = self._run("look at Char2")
        self.assertNotIn("no at", out.lower(), out)
        out = self._run("nroth")
        self.assertIn("north?", out, out)
        out = self._run("invntory")
        self.assertIn("inventory", out, out)
        out = self._run("pick up Obj")
        self.assertNotIn("race", out.lower(), out)
        out = self._run("help newbie")
        self.assertIn("HOLM FOR FIRST-TIME PLAYERS", out, out)
        out = self._run("hints")
        self.assertIn("Hints are", out, out)

    def test_line_lengths(self):
        lines = list(fs.WELCOME_LINES) + [x for p in fs.HINTS.values() for x in p]
        lines += [fs.HINT_TAIL] + list(fs.NEWBIE_HELP)
        for line in lines:
            self.assertLessEqual(len(line), 38, line)
            self.assertNotIn("\u2014", line)
            self.assertNotIn("\u2013", line)

class TestLiveInput(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        from evennia.utils.create import create_object

        self.room1.key = "playbot room"
        c = create_object(
            "typeclasses.characters.Character",
            key="playbot_fstest",
            location=self.room1,
            home=self.room1,
        )
        self.c = c
        self.out = []
        orig = c.msg

        def rec(text=None, *a, **kw):
            if isinstance(text, tuple):
                self.out.append(str(text[0]))
            elif isinstance(text, str):
                self.out.append(text)
            return orig(text, *a, **kw)

        c.msg = rec
        from unittest import mock

        self.session.puppet = c

    def send(self, raw):
        from unittest import mock
        from server.conf import inputfuncs

        # Use the real client input function. Route the command handler to
        # the test character as the session's puppet.
        from evennia.server import inputfuncs as base
        from evennia.commands.cmdhandler import cmdhandler

        self.out.clear()

        class FakeSession:
            logged_in = True
            puppet = self.c

        def handler(session, *args, **kwargs):
            return base.cmdhandler(self.c, args[0], callertype="object")

        with mock.patch.object(inputfuncs, "_default_text", handler):
            inputfuncs.text(FakeSession(), raw)
        return "\n".join(self.out)

    def test_client_input_shows_and_retires_hints(self):
        c = self.c
        c.db.first_steps_active = True
        out = self.send("hints")
        self.assertIn("Hints are on", out)
        out = self.send("xyzzyabc")
        self.assertEqual(fs.next_hint(c), "look")
        self.assertFalse(any(h in out for h in fs.HINTS["look"]), out)
        c.cooldowns.reset(pacing.COOLDOWN)
        out = pacing.timed(c) or ""
        self.assertTrue(any(h in out for h in fs.HINTS["look"]), out)
        out = self.send("look around")
        self.assertIn("look", fs._done(c))
        self.assertEqual(fs.next_hint(c), "move")
        self.assertIn("out", out)
        self.assertFalse(any(h in out for h in fs.HINTS["look"]), out)
        out = self.send("go out")
        self.assertIn("move", fs._done(c), out)
        self.assertEqual(c.location, self.room2)
        out = self.send("prompt")
        self.assertIn("hp is your health", out)
        self.send("hints off")
        out = self.send("xyzzyabc")
        for pool in fs.HINTS.values():
            for h in pool:
                self.assertNotIn(h, out)
        self.assertFalse(c.ndb._first_steps_live)

    def test_welcome_text(self):
        from server.conf.connection_screens import CONNECTION_SCREEN

        self.assertTrue(CONNECTION_SCREEN.strip().endswith("and your choices actually matter."))
        self.assertIn("|wN|n", CONNECTION_SCREEN)
        self.assertNotIn("\u2014", CONNECTION_SCREEN)
        self.assertNotIn("\u2013", CONNECTION_SCREEN)


class TestPacingAndLevels(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        from evennia.utils.create import create_object

        self.create = create_object
        start = create_object("typeclasses.rooms.Room", key="playbot start")
        self.c = create_object("typeclasses.characters.Character", key="playbot_fstest",
                               location=start, home=start)
        self.c.db.first_steps_active = True
        self.out = []
        orig = self.c.msg

        def rec(text=None, *a, **kw):
            if isinstance(text, tuple):
                self.out.append(str(text[0]))
            elif isinstance(text, str):
                self.out.append(text)
            return orig(text, *a, **kw)

        self.c.msg = rec
        fs.install()

    def room(self, name="playbot room"):
        return self.create("typeclasses.rooms.Room", key=name)

    def go(self, room):
        self.out.clear()
        self.c.move_to(room, quiet=True)
        pacing.flush(self.c)
        return chr(10).join(self.out)

    def hints(self):
        pools = list(fs.HINTS.values()) + list(pacing.ROOM_HINTS.values())
        return [m for m in self.out if m.split(chr(10))[0] in [x for p in pools for x in p]]

    def test_timer_and_commands(self):
        c = self.c
        pacing.start_cooldown(c)
        self.assertFalse(pacing.ready(c))
        self.assertGreater(pacing.INTERVAL, 119)
        self.assertIsNone(pacing.timed(c))
        self.out.clear()
        fs.after_command(c, "xyzzyabc")
        self.assertEqual(self.hints(), [])
        c.cooldowns.reset(pacing.COOLDOWN)
        self.assertTrue(pacing.timed(c))
        self.assertIsNone(pacing.timed(c))

        fake = type("Ticker", (), {})
        from unittest import mock
        with mock.patch("evennia.scripts.tickerhandler.TICKER_HANDLER.add") as add:
            old = pacing._ticker
            pacing._ticker = False
            try:
                pacing.ensure_ticker(force=True)
                self.assertEqual(add.call_args[0][1], pacing.tick)
            finally:
                pacing._ticker = old

    def test_new_rooms_services_learning_and_off(self):
        c = self.c
        shop = self.room("playbot shop")
        m = self.create("typeclasses.characters.Character", key="playbot merchant", location=shop)
        m.db.system_role = "merchant"
        m.db.sells = ["bread"]
        m.db.buys = True
        pacing.start_cooldown(c)
        out = self.go(shop)
        self.assertTrue(any(h in out for h in pacing.ROOM_HINTS["shop_list"]), out)
        self.go(shop)
        self.assertEqual(self.hints(), [])

        fs.note_input(c, "list")
        self.assertIn("shop_list", fs._done(c))
        shop2 = self.room("playbot other shop")
        m.move_to(shop2, quiet=True)
        out = self.go(shop2)
        self.assertFalse(any(h in out for h in pacing.ROOM_HINTS["shop_list"]), out)
        self.assertIn("buy", out)

        cases = [
            ("bank", None, "bank"),
            ("smith", "gear_repairer", "smith"),
            ("fountain", None, "fountain"),
            ("portal", None, "portal"),
            ("quest", "is_quest_npc", "quest"),
            ("trainer", "is_trainer", "trainer"),
            ("guild", None, "guilds"),
            ("bar", None, "bar"),
        ]
        for kind, flag, hid in cases:
            r = self.room("Hall of Guild Masters" if kind == "guild" else "playbot " + kind)
            if flag:
                o = self.create("typeclasses.characters.Character", key="playbot " + kind, location=r)
                setattr(o.db, flag, True)
            if kind == "bank":
                o = self.create("typeclasses.characters.Character", key="playbot clerk", location=r)
                o.db.system_id = "sys_bank_clerk"
            if kind == "fountain":
                r.db.healing_fountain = True
            if kind == "portal":
                r.db.has_gnosis_return_portal = True
            if kind == "bar":
                o = self.create("typeclasses.characters.Character", key="playbot bartender", location=r)
                o.db.system_role = "bartender"
                o.db.sells = ["ale"]
            out = self.go(r)
            expected = list(pacing.ROOM_HINTS[hid])
            found = any(h.split("<")[0] in out for h in expected)
            self.assertTrue(found, (kind, out))

        fs.toggle_text(c, "off")
        r = self.room("playbot silent")
        r.db.has_gnosis_return_portal = True
        self.go(r)
        self.assertEqual(self.hints(), [])
        c.cooldowns.reset(pacing.COOLDOWN)
        self.assertIsNone(pacing.timed(c))
        self.assertIsNone(__import__("world.onboarding_hints", fromlist=["x"]).send_hint(c, "idle"))

    def test_level_up(self):
        c = self.c
        c.db.level = 1
        c.db.max_hp = 100
        c.db.max_sp = 30
        recommendations = {}
        from world import gnosis

        real = {a["name"]: a for a in gnosis.NEWBIE_AREAS}
        for guild in ("Adventurer", "Ironbound", "Arcane Evoker", "Ashen Fist", "Heathen"):
            c.db.char_class = guild
            c.db.level = 1
            before = cheers.snapshot(c)
            c.db.level = 2
            c.db.max_hp = 110
            self.out.clear()
            msg = cheers.celebrate(c, before)
            self.assertIn("Congratulations, playbot_fstest! You reached level 2!", msg)
            self.assertIn("Gnosis:", msg)
            recommendations[guild] = msg
            body = chr(10).join(msg.split(chr(10))[1:])
            self.assertNotIn("|", body)
        fighter = recommendations["Ironbound"]
        caster = recommendations["Arcane Evoker"]
        self.assertNotEqual(fighter.split(chr(10))[-1], caster.split(chr(10))[-1])

        from world.monster_grading import area_favor_tag
        import random

        for level in list(range(2, 31)) + [40, 60, 100, 200, 400, 500]:
            c.db.level = level
            for guild in ("Ironbound", "Arcane Evoker"):
                c.db.char_class = guild
                rec = cheers.recommend(c, random.Random(level))
                self.assertIsNotNone(rec, (level, guild))
                self.assertTrue(rec["mobs"])
                if level <= 5:
                    self.assertIn(rec["name"], real)
                    lo, hi = cheers._band(real[rec["name"]])
                    self.assertTrue(lo <= level <= hi, (level, rec))

        c.db.char_class = "Arcane Evoker"
        c.db.level = 3
        c.db.level_up_last_area = None
        rec = cheers.recommend(c, random.Random(1))
        self.assertEqual(area_favor_tag(rec["id"]), "caster", rec)

    def test_actual_advance_and_quest_level(self):
        from unittest import mock
        from commands.playground import CmdAdvance
        from world import combat, city_quests

        c = self.c
        combat.ensure_player_stats(c)
        c.db.level = 1
        c.db.xp = combat.xp_to_next(1)
        with mock.patch("world.playground.is_in_achman_room", return_value=True):
            CmdAdvance()._advance_level(c)
        self.assertEqual(int(c.db.level), 2)
        self.assertTrue(any("Congratulations, playbot_fstest! You reached level 2!" in m for m in self.out), self.out)

        self.out.clear()
        c.db.xp = 0
        with mock.patch("world.character_creation.rewards_allowed", return_value=True):
            city_quests.grant_xp(c, combat.xp_to_next(2))
        self.assertEqual(int(c.db.level), 3)
        self.assertTrue(any("Congratulations, playbot_fstest! You reached level 3!" in m for m in self.out), self.out)

    def test_new_line_lengths(self):
        self.assertGreaterEqual(len(set(cheers.ENCOURAGEMENT)), 20)
        for pool in pacing.ROOM_HINTS.values():
            for line in pool:
                self.assertLessEqual(len(line), 38, line)
                self.assertNotIn("|", line)
        from pathlib import Path

        for name in ("first_steps.py", "first_steps_pacing.py", "level_up_cheers.py"):
            text = (Path(__file__).parent / name).read_text()
            self.assertNotIn(chr(0x2014), text)
            self.assertNotIn(chr(0x2013), text)
