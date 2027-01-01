"""
Tests for Islands of Myth visual cues cloned into HOLM:
channel colors and 'Name [channel]: text' format, green {login} broadcasts,
leading '*' on soul emotes plus 'hi', short floor-item lines and inline exits,
the IOM spell casting flow, and classic speedwalking.
"""

from unittest.mock import patch

from evennia.comms.models import ChannelDB
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaCommandTest

from commands.emotes import try_emote
from commands.speedwalk import parse_speedwalk
from world import channels, floor_item_prose, login_channel, spells


def _capture(obj):
    msgs = []
    orig = obj.msg

    def fake(text=None, **kw):
        if isinstance(text, tuple):
            text = text[0]
        msgs.append(str(text or ""))

    obj.msg = fake
    return msgs, orig


def _finish_test_chant(char, rounds=None):
    """Advance a pending chant for tests concerned with the spell's result."""
    from world import spell_chant

    st = spell_chant.pending(char)
    if st is None:
        return
    count = st["remaining"] if rounds is None else rounds
    for _ in range(count):
        if st.get("done"):
            break
        spell_chant._stop_timer(st)
        st["mode"] = None
        spell_chant._advance(st)


class TestChannelColors(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        channels.ensure_default_channels()
        channels.subscribe_to_default_channels(self.char1)
        channels.subscribe_to_default_channels(self.char2)

    def _say(self, raw):
        got = []

        def cap(inst, message, channel, **kw):
            if isinstance(message, tuple):
                message = message[0]
            if inst.id == self.char2.id:
                got.append(str(message))

        with patch.object(type(self.char1), "channel_msg", autospec=True, side_effect=cap):
            self.char1.execute_cmd(raw)
        return got

    def test_channel_prefix_is_empty(self):
        for name in ("Public", "Newbie", "Trade", "OOC", "Plaque"):
            chan = channels.get_channel(name)
            self.assertEqual(chan.channel_prefix(), "", name)

    def test_format_lines(self):
        expect = {
            "Public": "Sebbe [|rholm|n]: hello",
            "Trade": "Sebbe [|gsales|n]: hello",
            "OOC": "Sebbe [|ychat|n]: hello",
            "Newbie": "Sebbe [|cnewbie|n]: hello",
            "Plaque": "Sebbe [|Yplaque|n]: hello",
        }
        for name, line in expect.items():
            chan = channels.get_channel(name)
            self.assertEqual(channels.format_channel_line(chan, "Sebbe", "hello"), line)

    def test_typed_channel_commands(self):
        cases = [
            ("holm hello", " [|rholm|n]: hello"),
            ("home hello", " [|rholm|n]: hello"),
            ("sales wts sword", " [|gsales|n]: wts sword"),
            ("trade wts sword", " [|gsales|n]: wts sword"),
            ("chat hi all", " [|ychat|n]: hi all"),
            ("ooc hi all", " [|ychat|n]: hi all"),
            ("public hi all", " [|ychat|n]: hi all"),
            ("newbie test", " [|cnewbie|n]: test"),
        ]
        for raw, tail in cases:
            got = self._say(raw)
            want = "%s%s" % (self.char1.key, tail)
            self.assertTrue(any(m == want for m in got), "%s -> %r" % (raw, got))


class TestLoginBroadcast(EvenniaCommandTest):
    def test_lines(self):
        self.char1.db.race = "Gnoll"
        self.char1.db.level = 680
        self.assertEqual(login_channel.entered_line(self.char1),
                         "{|glogin|n}: %s has entered HOLM (Gnoll level 680)." % self.char1.key)
        self.assertEqual(login_channel.reconnected_line(self.char1),
                         "{|glogin|n}: %s has reconnected (Gnoll level 680)." % self.char1.key)
        self.assertEqual(login_channel.left_line(self.char1),
                         "{|glogin|n}: %s has left HOLM." % self.char1.key)

    def test_first_login_then_reconnect(self):
        self.char1.db.holm_login_seen = False
        account = self.char1.account
        with patch.object(login_channel, "character_for_account", return_value=self.char1):
            first = login_channel.announce_login(account)
            second = login_channel.announce_login(account)
        self.assertIn("has entered HOLM", first)
        self.assertIn("has reconnected", second)

    def test_account_hooks_exist(self):
        from typeclasses.accounts import Account

        self.assertIn("login_channel", Account.__dict__["at_post_login"].__code__.co_names)
        self.assertIn("login_channel", Account.__dict__["at_disconnect"].__code__.co_names)


class TestSoulEmotes(EvenniaCommandTest):
    def test_hi_waves(self):
        self.char2.location = self.char1.location
        msgs, orig = _capture(self.char1)
        try:
            self.assertTrue(try_emote(self.char1, "hi %s" % self.char2.key))
        finally:
            self.char1.msg = orig
        self.assertIn("*You wave Hi! to %s." % self.char2.key, msgs)

    def test_hi_target_sees_to_you(self):
        self.char2.location = self.char1.location
        msgs, orig = _capture(self.char2)
        try:
            try_emote(self.char1, "hi %s" % self.char2.key)
        finally:
            self.char2.msg = orig
        self.assertIn("%s waves Hi! to you." % self.char1.key, msgs)

    def test_smile_has_no_asterisk(self):
        msgs, orig = _capture(self.char1)
        try:
            self.assertTrue(try_emote(self.char1, "smile"))
        finally:
            self.char1.msg = orig
        # Same-room emotes have no asterisk (Sebastian 29 Dec).
        self.assertTrue(msgs and not msgs[0].startswith("*"), msgs)

    def test_missing_target_has_no_asterisk(self):
        msgs, orig = _capture(self.char1)
        try:
            try_emote(self.char1, "hi nobodyhere")
        finally:
            self.char1.msg = orig
        self.assertTrue(msgs and not msgs[0].startswith("*"), msgs)


class TestFloorItemProse(EvenniaCommandTest):
    def test_pool_is_24_short_lines(self):
        pool = floor_item_prose.FLOOR_ITEM_LINES
        self.assertEqual(len(pool), 24)
        self.assertEqual(len(set(pool)), 24)
        for line in pool:
            self.assertNotIn("\u2014", line)
            self.assertNotIn("\u2013", line)
            self.assertNotIn("someone", line.lower())
            self.assertNotIn("it seems", line.lower())
            self.assertLessEqual(len(line.format(item="")), 32, line)

    def test_stack_of_identical_items_varies(self):
        items = ["small lodestone (violet glow)"] * 4
        lines = floor_item_prose.floor_item_lines(items)
        self.assertEqual(len(set(lines)), 4, lines)
        for line in lines:
            self.assertTrue(line.startswith("A small lodestone"), line)

    def test_articles(self):
        self.assertEqual(floor_item_prose.with_article("iron sword"), "an iron sword")
        self.assertEqual(floor_item_prose.with_article("a rusty key"), "a rusty key")
        self.assertEqual(floor_item_prose.with_article("the crown"), "the crown")

    def test_inline_exits(self):
        f = floor_item_prose.format_inline_exits
        self.assertEqual(
            f("Adventurer Guild Entrance",
              ["west", "south", "southeast", "northeast", "north", "southwest", "east"]),
            "Adventurer Guild Entrance |w[exits: |mwest, south, southeast, northeast, north, southwest and east|w]|n",
        )
        self.assertEqual(f("Hall", ["north", "south"]), "Hall |w[exits: |mnorth and south|w]|n")
        self.assertEqual(f("Hall", ["north"]), "Hall |w[exits: |mnorth|w]|n")
        self.assertEqual(f("Cell", []), "Cell |w[exits: |mnone|w]|n")
        self.assertEqual(f("Cell", [], colored=False), "Cell [exits: none]")


    def test_room_views_use_inline_exits_and_short_floor_lines(self):
        for kind in ("standard", "illium", "hell"):
            room = create_object("typeclasses.rooms.Room", key="Test Hall")
            if kind == "illium":
                room.db.illium_room = True
            elif kind == "hell":
                room.tags.add("test_hall", category="hell_id")
            create_object("typeclasses.exits.Exit", key="north", location=room, destination=self.room1)
            create_object("typeclasses.exits.Exit", key="south", location=room, destination=self.room1)
            item = create_object("typeclasses.items.GameItem", key="small lodestone", location=room)
            item.db.glow = True
            self.char1.db.color_enabled = True
            view = room.return_appearance(self.char1)
            self.assertEqual(view.splitlines()[0], "|wTest Hall|n |w[exits: |mnorth and south|w]|n", kind)
            self.assertTrue(any(
                "|w" + line.format(item="A small lodestone (glowing)") + "|n" in view
                for line in floor_item_prose.FLOOR_ITEM_LINES
            ), (kind, view))
            self.assertNotIn("It seems that someone", view)
            self.char1.db.color_enabled = False
            plain = room.return_appearance(self.char1)
            self.assertEqual(plain.splitlines()[0], "Test Hall [exits: north and south]", kind)


class TestSpellCastingCues(EvenniaCommandTest):
    def _cast(self, args):
        msgs, orig = _capture(self.char1)
        try:
            spells.cast(self.char1, args)
            _finish_test_chant(self.char1)
        finally:
            self.char1.msg = orig
        return msgs

    def test_unknown_spell(self):
        msgs = self._cast("florble")
        self.assertIn("The spell 'florble' does not exist.", msgs)

    def test_empty_room_aoe_pool(self):
        self.assertGreaterEqual(len(spells.EMPTY_AOE_LINES), 20)
        self.assertEqual(len(set(spells.EMPTY_AOE_LINES)), len(spells.EMPTY_AOE_LINES))
        self.assertIn(
            "You look a bit like a fool as you unleash your area spell against no one in particular.",
            spells.EMPTY_AOE_LINES,
        )
        for line in spells.EMPTY_AOE_LINES:
            self.assertNotIn("\u2014", line)
            self.assertNotIn("\u2013", line)

    def test_fire_wave_release_and_chant(self):
        self.assertEqual(spells.SPELLS["fire wave"]["chant"], "phoson keraios")
        self.assertEqual(spells.release_line("fire wave", spells.SPELLS["fire wave"]),
                         "You unleash a terrible wave of fire energy!")

    def test_focused_mind_chance_scales(self):
        c = spells.focused_mind_chance(self.char1, "fire wave")
        self.assertGreater(c, 0.0)
        self.assertLessEqual(c, 0.60)

    def test_chants_are_distinct(self):
        from world import chant_data
        chants = [spec["chant"] for key, spec in spells.SPELLS.items() if not chant_data.is_skill(key)
                  and (key in chant_data.SPELL_CHANTS)]
        self.assertEqual(len(chants), len(set(chants)))
        for key, spec in spells.SPELLS.items():
            if key not in chant_data.SPELL_CHANTS:
                self.assertEqual(spec["chant"], "", key)


class TestSpeedwalk(EvenniaCommandTest):
    def _chain(self, direction, alias, n):
        rooms = [self.room1]
        prev = self.room1
        for i in range(n):
            room = create_object("typeclasses.rooms.Room", key="Speed %s %d" % (direction, i))
            create_object("typeclasses.exits.Exit", key=direction, aliases=[alias],
                          location=prev, destination=room)
            rooms.append(room)
            prev = room
        self.char1.location = self.room1
        return rooms

    def test_parse(self):
        self.assertEqual(parse_speedwalk("S"), ("south", 50, False))
        self.assertEqual(parse_speedwalk("NE"), ("northeast", 50, False))
        self.assertEqual(parse_speedwalk("NORTH"), ("north", 50, False))
        self.assertIsNone(parse_speedwalk("s"))
        self.assertIsNone(parse_speedwalk("n"))
        self.assertEqual(parse_speedwalk("10 west"), ("west", 10, True))
        self.assertEqual(parse_speedwalk("3 se"), ("southeast", 3, True))
        self.assertEqual(parse_speedwalk("99 w"), ("west", 50, True))
        self.assertIsNone(parse_speedwalk("10 gold"))

    def test_capital_run_goes_to_end(self):
        rooms = self._chain("south", "s", 4)
        self.char1.execute_cmd("S")
        self.assertEqual(self.char1.location, rooms[-1])

    def test_lowercase_moves_one_room(self):
        rooms = self._chain("south", "s", 4)
        self.char1.execute_cmd("s")
        self.assertEqual(self.char1.location, rooms[1])

    def test_capital_northeast(self):
        rooms = self._chain("northeast", "ne", 3)
        self.char1.execute_cmd("NE")
        self.assertEqual(self.char1.location, rooms[-1])

    def test_counted_walk(self):
        rooms = self._chain("west", "w", 12)
        self.char1.execute_cmd("10 west")
        self.assertEqual(self.char1.location, rooms[10])

    def test_counted_short_direction(self):
        rooms = self._chain("west", "w", 5)
        self.char1.execute_cmd("3 w")
        self.assertEqual(self.char1.location, rooms[3])

    def test_counted_stops_at_dead_end(self):
        rooms = self._chain("north", "n", 2)
        msgs, orig = _capture(self.char1)
        try:
            self.char1.execute_cmd("10 n")
        finally:
            self.char1.msg = orig
        self.assertEqual(self.char1.location, rooms[-1])
        self.assertTrue(any("You walked 2 of 10 steps north." in m for m in msgs), msgs)

    def test_loop_stops(self):
        rooms = self._chain("east", "e", 2)
        create_object("typeclasses.exits.Exit", key="east", aliases=["e"],
                      location=rooms[-1], destination=self.room1)
        self.char1.execute_cmd("E")
        self.assertEqual(self.char1.location, rooms[-1])
