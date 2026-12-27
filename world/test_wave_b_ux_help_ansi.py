"""
Unit tests for HOLM Overnight Wave B:
  1. ANSI color hierarchy and color on/off toggle
  2. Short classic movement lines
  3. Meaningful, slower, toggleable ambient messages
  4. Smart natural-language help <question>
  5. Global chat <msg> channel (and chat off/on)
  6. wield weapon / wield a weapon
  7. Plural ground item article fix
  8. Guild Hall & Portal polish (join guild, Guild Master names, no double portal print, la <guildmaster>)
"""

from unittest.mock import patch
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest


class TestWaveBUxHelpAnsi(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char1.db.level = 1
        self.char1.db.xp = 0
        self.char1.db.hp = 60
        self.char1.db.max_hp = 60
        self.char1.db.sp = 30
        self.char1.db.max_sp = 40
        self.char1.db.color_enabled = True
        self.char1.db.ambient_enabled = True
        self.char1.db.chat_enabled = True
        self.char1.db.race = "human"
        self.char2.db.color_enabled = True
        self.char2.db.ambient_enabled = True
        self.char2.db.chat_enabled = True
        self.char2.db.race = "human"

    def _run(self, cmd_cls, args="", caller=None, cmdstring=None):
        caller = caller or self.char1
        msgs = []
        orig_msg = caller.msg

        def capture(text=None, **kwargs):
            if isinstance(text, tuple):
                msgs.append(str(text[0]))
            elif text is not None:
                msgs.append(str(text))
            return orig_msg(text=text, **kwargs)

        cmd = cmd_cls()
        cmd.caller = caller
        cmd.args = args
        cmd.cmdstring = cmdstring or cmd.key
        cmd.raw_string = "%s %s" % (cmd.cmdstring, args) if args else cmd.cmdstring
        cmd.session = None
        with patch.object(caller, "msg", side_effect=capture):
            cmd.func()
        return "\n".join(msgs)

    # ------------------------------------------------------------------ 1. ANSI colors
    def test_ansi_room_hierarchy_and_color_toggle(self):
        from commands.preferences import CmdColor

        room = create_object("typeclasses.rooms.Room", key="Cloud Road")
        room.db.illium_room = True
        room.db.desc = "A wide cobbled street."
        dest = create_object("typeclasses.rooms.Room", key="Guild Entrance")
        create_object("typeclasses.exits.Exit", key="south", location=room, destination=dest)
        item = create_object("typeclasses.items.GameItem", key="an iron dagger", location=room)
        item.db.category = "weapon"
        mon = create_object("typeclasses.monsters.Monster", key="sewer rat", location=room)
        mon.db.is_monster = True
        npc = create_object("typeclasses.cityfolk.CityNPC", key="Maren Vale", location=room)
        self.char1.location = room

        colored = room.return_appearance(self.char1)
        self.assertIn("|CCloud Road|n", colored)
        self.assertIn("|g[exits: south]|n", colored)
        self.assertIn("|yan iron dagger lies here.|n", colored)
        self.assertIn("|rsewer rat|n", colored)
        self.assertIn("|mMaren Vale|n", colored)

        # Turn colors off
        self._run(CmdColor, "off")
        self.assertFalse(self.char1.db.color_enabled)
        plain = room.return_appearance(self.char1)
        self.assertNotIn("|C", plain)
        self.assertNotIn("|g", plain)
        self.assertNotIn("|y", plain)
        self.assertNotIn("|r", plain)
        self.assertNotIn("|m", plain)
        self.assertIn("Cloud Road [exits: south]", plain)

        # Character.msg also strips ANSI markup when color is OFF
        captured = []
        with patch("evennia.objects.objects.DefaultCharacter.msg", side_effect=lambda text=None, **kw: captured.append(text)):
            self.char1.msg("|c[chat]|n |mKaelen|n: hello")
        self.assertEqual(captured[-1], "[chat] Kaelen: hello")

        # Turn colors back on
        self._run(CmdColor, "on")
        self.assertTrue(self.char1.db.color_enabled)

    def test_ansi_combat_hit_lines(self):
        from world import combat

        s = {"number": True, "percent": True}
        p_hit = combat._hit_line("You", "sewer rat", "hits", "chest", 3, 20, s, False)
        p_crit = combat._hit_line("You", "sewer rat", "slashes", "head", 6, 20, s, True)
        m_hit = combat._hit_line("Sewer rat", "you", "bites", "hand", 2, 60, s, False)
        self.assertTrue(p_hit.startswith("|G") and p_hit.endswith("|n"))
        self.assertTrue(p_crit.startswith("|Y") and p_crit.endswith("|n"))
        self.assertTrue(m_hit.startswith("|r") and m_hit.endswith("|n"))

    # ------------------------------------------------------------------ 2. Short movement lines
    def test_short_classic_movement_lines(self):
        north_room = create_object("typeclasses.rooms.Room", key="On Cloud Road between Gossamer and Titan")
        south_room = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        portal_room = create_object("typeclasses.rooms.Room", key="Paladin Guild Hall")
        ex_south = create_object("typeclasses.exits.Exit", key="south", location=north_room, destination=south_room)
        ex_portal = create_object("typeclasses.exits.Exit", key="paladin", location=south_room, destination=portal_room)

        self.char1.location = north_room
        self.char2.location = north_room
        watcher_dest = create_object("typeclasses.characters.Character", key="WatcherDest", location=south_room)

        leave_msgs = []
        arrive_msgs = []
        with patch.object(self.char2, "msg", side_effect=lambda text=None, **kw: leave_msgs.append(text[0] if isinstance(text, tuple) else str(text))):
            with patch.object(watcher_dest, "msg", side_effect=lambda text=None, **kw: arrive_msgs.append(text[0] if isinstance(text, tuple) else str(text))):
                ex_south.at_traverse(self.char1, south_room)

        leave_joined = " ".join(leave_msgs)
        arrive_joined = " ".join(arrive_msgs)
        self.assertIn("%s|n leaves south." % self.char1.key, leave_joined)
        self.assertNotIn("heading for", leave_joined)
        self.assertIn("%s|n arrives from the north." % self.char1.key, arrive_joined)
        self.assertNotIn("arrives to", arrive_joined)

        # Non-compass portal exit
        watcher_portal = create_object("typeclasses.characters.Character", key="WatcherPortal", location=portal_room)
        portal_msgs = []
        with patch.object(watcher_portal, "msg", side_effect=lambda text=None, **kw: portal_msgs.append(text[0] if isinstance(text, tuple) else str(text))):
            ex_portal.at_traverse(self.char1, portal_room)
        self.assertIn("%s|n arrives." % self.char1.key, " ".join(portal_msgs))

    # ------------------------------------------------------------------ 3. Meaningful toggleable ambients
    def test_meaningful_toggleable_ambients(self):
        from commands.preferences import CmdAmbient, ambient_enabled
        from world import illium

        self.assertGreaterEqual(illium.AMBIENT_INTERVAL, 60)

        room = create_object("typeclasses.rooms.Room", key="Cloud Road Test")
        room.db.illium_room = True
        room.db.ambient = [
            "The periwinkles dance in the wind.",
            "Several multi-colored wisps swirl and twirl around you.",
            "A Lorling creaks and groans as it moves slightly to the right of where it was.",
        ]
        for _ in range(25):
            msg, _ = illium.meaningful_ambient_for_room(room)
            low = msg.lower()
            self.assertNotIn("periwinkle", low)
            self.assertNotIn("wisp", low)
            self.assertNotIn("lorling", low)

        self._run(CmdAmbient, "off", caller=self.char1)
        self.assertFalse(ambient_enabled(self.char1))
        self._run(CmdAmbient, "on", caller=self.char1)
        self.assertTrue(ambient_enabled(self.char1))

    # ------------------------------------------------------------------ 4. Smart natural-language help
    def test_smart_natural_language_help(self):
        from commands.smart_help import CmdSmartHelp, answer_natural_help

        race_ans = answer_natural_help("how do I pick a race")
        self.assertIsNotNone(race_ans)
        self.assertIn("pickrace", race_ans.lower())

        warp_ans = answer_natural_help("how do I teleport back to the start")
        self.assertIsNotNone(warp_ans)
        self.assertIn("warp", warp_ans.lower())

        guild_ans = answer_natural_help("how do I join a guild")
        self.assertIsNotNone(guild_ans)
        self.assertIn("portal room", guild_ans.lower())

        level_ans = answer_natural_help("how do I level up")
        self.assertIsNotNone(level_ans)
        self.assertIn("advance", level_ans.lower())

        save_ans = answer_natural_help("how do I save")
        self.assertIsNotNone(save_ans)
        self.assertIn("automatically", save_ans.lower())

        heal_ans = answer_natural_help("how do I heal")
        self.assertIsNotNone(heal_ans)
        self.assertIn("eat", heal_ans.lower())

        death_ans = answer_natural_help("how does death work")
        self.assertIsNotNone(death_ans)
        self.assertIn("hell", death_ans.lower())

        for topic in ("hell", "bloodburn", "wimpy", "chat", "plaques", "color", "ambient"):
            out = self._run(CmdSmartHelp, topic)
            self.assertTrue(len(out) > 20, "Expected helpful output for help %s" % topic)

        # Natural language via CmdSmartHelp directly
        out_race = self._run(CmdSmartHelp, "how do I pick a race")
        self.assertIn("pickrace", out_race.lower())
        out_warp = self._run(CmdSmartHelp, "how do I teleport back to the start")
        self.assertIn("warp", out_warp.lower())

    # ------------------------------------------------------------------ 5. Global chat
    def test_global_chat_channel_and_mute(self):
        from commands.chat import CmdChat

        got1, got2 = [], []
        with patch("commands.chat._online_characters", return_value=[self.char1, self.char2]):
            with patch.object(self.char2, "msg", side_effect=lambda text=None, **kw: got2.append(str(text))):
                out1 = self._run(CmdChat, "hello world", caller=self.char1)
                got1.append(out1)

        self.assertIn("[chat]", got1[0])
        self.assertIn("hello world", got1[0])
        self.assertTrue(any("hello world" in m and "[chat]" in m for m in got2))

        # Mute char2
        self._run(CmdChat, "off", caller=self.char2)
        got2.clear()
        with patch("commands.chat._online_characters", return_value=[self.char1, self.char2]):
            with patch.object(self.char2, "msg", side_effect=lambda text=None, **kw: got2.append(str(text))):
                self._run(CmdChat, "secret ping", caller=self.char1)
        self.assertEqual(got2, [])

        # Unmute char2
        self._run(CmdChat, "on", caller=self.char2)
        self.assertTrue(self.char2.db.chat_enabled)

    # ------------------------------------------------------------------ 6. wield weapon / wield a weapon
    def test_wield_weapon_and_wield_a_weapon(self):
        from commands.equipment import CmdWield, CmdUnwield

        sword = create_object("typeclasses.items.GameItem", key="a rusty shortsword", location=self.char1)
        sword.db.category = "weapon"
        sword.db.weapon_type = "short blade"

        out = self._run(CmdWield, "a weapon")
        self.assertIn("You wield a rusty shortsword", out)
        self.assertTrue(sword.is_wielded)

        self._run(CmdUnwield, "all")
        self.assertFalse(sword.is_wielded)

        out2 = self._run(CmdWield, "weapon")
        self.assertIn("You wield a rusty shortsword", out2)
        self.assertTrue(sword.is_wielded)

    # ------------------------------------------------------------------ 7. Plural ground item articles
    def test_plural_ground_items_strip_articles(self):
        from typeclasses.rooms import ground_lines

        room = create_object("typeclasses.rooms.Room", key="Weapon Floor")
        for _ in range(2):
            a = create_object("typeclasses.items.GameItem", key="a notched handaxe", location=room)
            a.db.category = "weapon"
        for _ in range(6):
            d = create_object("typeclasses.items.GameItem", key="an iron dagger", location=room)
            d.db.category = "weapon"

        self.char1.db.color_enabled = False
        lines = ground_lines(room, self.char1)
        joined = "\n".join(lines)
        self.assertIn("Two notched handaxes lie here.", joined)
        self.assertIn("Six iron daggers lie here.", joined)
        self.assertNotIn("Two a notched", joined)
        self.assertNotIn("Six an iron", joined)

    # ------------------------------------------------------------------ 8. Guild Hall & Portal polish
    def test_guild_hall_join_names_la_and_portal_single_print(self):
        from commands.playground import CmdJoinGuild as CmdJoin
        from commands.stats_commands import CmdLookAt
        from world import guild_menu, playground, subguilds

        # Every guild in PORTAL_EXITS has a real personal name (no "Master of <Guild>")
        for _, gname in guild_menu.PORTAL_EXITS:
            personal = playground.GUILD_MASTER_NAMES.get(gname)
            self.assertIsNotNone(personal, "Missing GUILD_MASTER_NAMES entry for %s" % gname)
            self.assertFalse(personal.startswith("Master of "), "Placeholder name for %s: %s" % (gname, personal))

        # Join guild / bare join inside Paladin Guild Hall
        hall = create_object("typeclasses.rooms.Room", key="Paladin Guild Hall")
        hall.db.guild_hall_for = "Paladin"
        master = create_object(
            "typeclasses.cityfolk.CityNPC",
            key="Ser Aldric Vance, Guild Master of Paladin",
            location=hall,
        )
        master.db.guild_master_for = "Paladin"
        master.db.desc = "Ser Aldric Vance stands beneath the silver banner of Paladin."
        master.aliases.add("aldric")
        master.aliases.add("vance")

        self.char1.location = hall
        self.char1.db.level = 3
        self.char1.db.char_class = "Adventurer"

        out = self._run(CmdJoin, "guild")
        self.assertNotIn("There is no playable guild called 'guild'", out)
        self.assertEqual(self.char1.db.char_class, "Paladin")

        # la <guildmaster> shows Guild Master's own description, not generic Adventurer sheet
        la_out = self._run(CmdLookAt, "aldric")
        self.assertIn("Ser Aldric Vance stands beneath the silver banner of Paladin.", la_out)
        self.assertNotIn("member of the", la_out)

        # Sub-guild portal entry prints destination room ONCE, not twice
        ether = create_object("typeclasses.rooms.Room", key="Ether")
        ether.tags.add(subguilds.ETHER_TAG, category=subguilds.SUB_TAG_CATEGORY)
        ether.db.subguild_key = subguilds.ETHER_TAG
        fire_room = create_object("typeclasses.rooms.Room", key="Hall of the Firemages")
        fire_room.tags.add("Firemage", category=subguilds.SUB_TAG_CATEGORY)
        fire_room.db.subguild_key = "Firemage"
        portal_obj = create_object("typeclasses.items.GameItem", key="a fiery red portal", location=ether)
        portal_obj.db.ether_portal = "Firemage"

        self.char2.location = ether
        seen = []
        orig_msg = self.char2.msg

        def cap2(text=None, **kw):
            seen.append(text[0] if isinstance(text, tuple) else str(text))
            return orig_msg(text=text, **kw)

        with patch.object(self.char2, "msg", side_effect=cap2):
            ok = subguilds.enter_portal(self.char2, "fire portal")
        self.assertTrue(ok)
        self.assertEqual(self.char2.location, fire_room)
        room_prints = [m for m in seen if "Hall of the Firemages" in m]
        self.assertEqual(len(room_prints), 1, "Expected 1 room print on portal entry, got %d: %r" % (len(room_prints), seen))
