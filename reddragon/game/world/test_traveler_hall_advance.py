from unittest.mock import patch
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest
from commands.playground import CmdAdvance, CmdJoinGuild
from world import guild_menu as GM, playground as PG, traveler_guild as TG, prestige as P

class TravelerHallTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        c = self.char1
        c.key = "playbot_trav"
        c.db.race = "human"
        c.db.level = 3
        c.db.xp = 0
        c.db.char_class = "Adventurer"
        c.db.guild_level = 0
        c.db.freestanding_guild = None
        c.db.freestanding_levels = {}
        c.db.main_guilds = []
        c.db.main_guild_levels = {}
        self.out = []
        self.portal = create_object("typeclasses.rooms.Room", key="Portal Room")
        self.portal.tags.add("portal_room", category="guild_hall")
        self.halls = {}
        for ex, g in GM.PORTAL_EXITS:
            h = create_object("typeclasses.rooms.Room", key=GM._hall_key(g))
            h.tags.add(g, category="guild_hall")
            h.db.guild_hall_for = g
            self.halls[g] = h
        self.hall = self.halls[TG.GUILD]
        self.old = create_object("typeclasses.exits.Exit", key="travelers", location=self.portal,
                                 destination=self.hall, aliases=["traveler", "travellers"])
        create_object("typeclasses.exits.Exit", key="portal", location=self.hall, destination=self.portal)
        self.corin = TG.ensure_guild_master()
        self.achman = create_object("typeclasses.rooms.Room", key="Level Room")

    def run_cmd(self, cls, args=""):
        cmd = cls()
        cmd.caller = self.char1
        cmd.args = args
        cmd.raw_string = args
        cmd.cmdstring = cmd.key
        start = len(self.out)
        def capture(text=None, **kwargs):
            if isinstance(text, tuple):
                text = text[0]
            self.out.append(str(text))
        with patch.object(type(self.char1), "msg", side_effect=capture):
            cmd.func()
        return "\n".join(self.out[start:])

    def move(self, dest):
        start = len(self.out)
        def capture(text=None, **kwargs):
            if isinstance(text, tuple):
                text = text[0]
            self.out.append(str(text))
        with patch.object(type(self.char1), "msg", side_effect=capture):
            self.char1.move_to(dest)
        return "\n".join(self.out[start:])

    def flat(self, text):
        return " ".join(text.split())

    def assert_phone(self, text):
        self.assertNotIn("|", text)
        self.assertNotIn("\u2014", text)
        self.assertNotIn("\u2013", text)
        for line in text.splitlines():
            self.assertLessEqual(len(line), 38, text)

    def test_exit_rename_and_traversal(self):
        entrance = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        entrance.tags.add("adv_guild_entrance", category="iom_id")
        create_object("typeclasses.exits.Exit", key="southwest", location=entrance, destination=self.portal)
        for _ in range(2):
            GM.ensure_portal_room()
            TG.ensure_guild_master()
        exits = [e for e in self.portal.exits if e.destination == self.hall]
        self.assertEqual(len(exits), 1)
        ex = exits[0]
        self.assertEqual(ex.id, self.old.id)
        self.assertEqual(ex.key, "traveler")
        self.assertIn("travelers", ex.aliases.all())
        view = self.portal.return_appearance(self.char1)
        self.assertIn("traveler,", view)
        self.assertNotIn("travelers", view)
        commands = ex.create_exit_cmdset(ex).commands
        for command in ("traveler", "travelers", "traveler guild"):
            self.char1.location = self.portal
            found = [cmd for cmd in commands if command == cmd.key or command in cmd.aliases]
            self.assertEqual(len(found), 1, command)
            cmd = found[0]
            cmd.caller = self.char1
            cmd.obj = ex
            cmd.session = None
            cmd.args = ""
            cmd.func()
            self.assertEqual(self.char1.location, self.hall)
        self.assertIn("Traveler Guild", self.hall.return_appearance(self.char1))
        self.assertIn("Traveler Guild", self.hall.get_display_name(self.char1))
        from world import onboarding
        for q in ("traveler", "travelers"):
            self.assertIn("warp, sw, traveler", onboarding.find_place(q)[0])

    def test_join_advance_and_greetings(self):
        c = self.char1
        c.location = self.portal
        entry = self.move(self.hall)
        self.assertNotIn("Corin Vale says", entry)
        msg = self.run_cmd(CmdAdvance)
        self.assertIn("join guild", msg)
        self.assertNotIn("Achman", msg)

        joined = self.run_cmd(CmdJoinGuild, "guild")
        print("WELCOME\n" + joined)
        self.assertIn("Welcome to the Traveler Guild", self.flat(joined))
        self.assertIn("Type advance whenever you have an open guild level.", self.flat(joined))
        self.assert_phone(joined)
        self.assertTrue(TG.is_member(c))
        self.assertNotIn("Welcome to the Traveler Guild", self.flat(self.run_cmd(CmdJoinGuild, "guild")))

        c.db.level = 1
        c.db.xp = 0
        msg = self.run_cmd(CmdAdvance)
        self.assertIn("No open Traveler guild level", msg)
        self.assertIn("Character Level 2", self.flat(msg))
        self.assertEqual(TG.guild_level(c), 1)

        c.db.level = 12
        c.db.xp = 1000000
        self.move(self.portal)
        entry = self.move(self.hall)
        print("ENTRY\n" + entry)
        self.assertEqual(entry.count("Corin Vale says"), 1)
        self.assertIn("Hey playbot_trav, welcome back. I see you have an open guild level.", self.flat(entry))
        self.assertLess(entry.index("Traveler Guild"), entry.index("Corin Vale says"))

        for lvl in range(2, 11):
            need = PG.guild_xp_to_next(lvl - 1)
            before = int(c.db.xp)
            msg = self.run_cmd(CmdAdvance, "guild" if lvl == 3 else "")
            if lvl == 2:
                print("ADVANCE\n" + msg)
            self.assertEqual(TG.guild_level(c), lvl, msg)
            self.assertEqual(int(c.db.xp), before - need)
            self.assertIn("Corin Vale taught you", msg)
            self.assert_phone(msg)
            self.assertNotIn("Achman", msg)
        self.assertEqual(int(c.db.level), 12)
        self.assertEqual(int(c.db.guild_level or 0), 0)
        before = int(c.db.xp)
        self.assertIn("maximum", self.run_cmd(CmdAdvance))
        self.assertEqual(int(c.db.xp), before)
        self.move(self.portal)
        entry = self.move(self.hall)
        self.assertIn("welcome back", entry)
        self.assertNotIn("open guild level", entry)
        self.assertEqual(entry.count("Corin Vale says"), 1)

        c.location = self.room1
        self.assertIn("Visit Achman", self.run_cmd(CmdAdvance))
        c.location = self.achman
        self.run_cmd(CmdAdvance)
        self.assertEqual(int(c.db.level), 13)

    def test_alpha_and_other_halls(self):
        c = self.char1
        for ex, g in GM.PORTAL_EXITS:
            if GM.is_freestanding(g):
                continue
            c.db.char_class = "Adventurer"
            c.db.main_guilds = []
            c.db.main_guild_levels = {}
            c.db.guild_level = 0
            c.location = self.halls[g]
            msg = self.run_cmd(CmdAdvance)
            self.assertIn("join guild", self.flat(msg))
            self.assertNotIn("Achman", msg)
            GM.join_guild(c, g)
            c.db.xp = 1000000
            need = PG.guild_xp_to_next(1)
            msg = self.run_cmd(CmdAdvance)
            self.assertEqual(int(c.db.guild_level), 2, msg)
            self.assertEqual(GM.guild_level_of(c, g), 2, msg)
            self.assertEqual(int(c.db.xp), 1000000 - need)

        # Previous main guild advances in its own hall.
        c.db.main_guilds = ["Ironbound", "Nightblade"]
        c.db.main_guild_levels = {"Ironbound": 2, "Nightblade": 2}
        c.location = self.halls["Ironbound"]
        self.run_cmd(CmdAdvance)
        self.assertEqual(GM.guild_level_of(c, "Ironbound"), 3)
        self.assertEqual(GM.guild_level_of(c, "Nightblade"), 2)

        # Dual membership: Traveler hall advances only Traveler.
        self.run_cmd(CmdJoinGuild, "traveler")
        c.location = self.hall
        self.run_cmd(CmdAdvance)
        self.assertEqual(TG.guild_level(c), 2)
        self.assertEqual(GM.guild_level_of(c, "Nightblade"), 2)

        from world import subguilds
        subguilds.ensure_ether()
        c.location = subguilds._find_tagged("Firemage", subguilds.SUB_TAG_CATEGORY)
        msg = self.run_cmd(CmdAdvance)
        self.assertNotIn("Achman", msg)
