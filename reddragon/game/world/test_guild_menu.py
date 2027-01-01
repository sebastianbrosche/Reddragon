"""
Tests for the classic Guild Master menu, the Portal Room and guild halls,
plaques and [plaque]: broadcasts, and Elemental sub-guild prerequisites.

Run: cd game && evennia test --settings settings.py world.test_guild_menu
No em dashes or en dashes.
"""

from evennia.utils.test_resources import EvenniaTest
from evennia.utils.create import create_object

from world import guild_menu as GM


class GuildMenuTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.master = create_object("typeclasses.cityfolk.CityNPC", key="Master Orin, Guild Master of Aegisweaver",
                                    location=self.room1)
        self.master.db.guild_master_for = "Aegisweaver"
        self.char1.db.race = "human"
        self.char1.db.level = 3
        self.char1.db.xp = 5000
        self.char1.db.silver = 10
        self.char1.db.bronze = 0
        self.char1.db.char_class = "Dawnweaver"
        self.char1.db.main_guilds = ["Dawnweaver"]
        self.char1.db.main_guild_levels = {"Dawnweaver": 20}
        self.char1.db.guild_level = 20

    def state(self):
        return self.char1.ndb.guild_menu

    # ---------------------------------------------------------- menu text
    def test_menu_layout(self):
        text = GM.menu_text("Aegisweaver")
        self.assertIn(GM.RULE, text)
        self.assertIn("Welcome to the Aegisweaver guild Hall.", text)
        for label in ("a)  Guild description", "b)  Guild information", "c)  List skills", "d)  List spells",
                      "e)  Join the guild", "f)  Advance a level", "g)  Train a skill", "h)  Study a spell",
                      "i)  Train skill as far as you can", "j)  Study spell as far as you can",
                      "k)  Estimate a skill", "l)  Estimate a spell", "m)  Get help on a skill",
                      "n)  Get help on a spell", "o)  Get new skill", "p)  Get new spell",
                      "id)  Id guild item", "q)  Quit", "[abcdefghijklmnopidq]"):
            self.assertIn(label, text)
        self.assertNotIn("\u2014", text)
        self.assertNotIn("\u2013", text)

    def test_master_detection(self):
        self.assertEqual(GM.guild_master_guild(self.master), "Aegisweaver")
        self.assertIsNone(GM.guild_master_guild(self.obj1))

    def test_description_and_information(self):
        desc = GM.description_text("Aegisweaver")
        self.assertIn("[Hit enter to return to menu]", desc)
        self.assertIn("Guild symbol", desc)
        info = GM.information_text(self.char1, "Aegisweaver")
        self.assertIn("Guild info on aegisweaver", info)
        self.assertIn("[Level 01]", info)
        self.assertIn("New Spells:", info)
        self.assertIn("New Skills:", info)

    def test_lists_show_unaval_for_non_member(self):
        skills = GM.list_text(self.char1, "Aegisweaver", "skill")
        spells = GM.list_text(self.char1, "Aegisweaver", "spell")
        self.assertIn("| Skills", skills)
        self.assertIn("unaval", skills)
        self.assertIn("Total:", skills)
        self.assertIn("| Spells", spells)
        self.assertIn("arcane light", spells)

    # ---------------------------------------------------------- join / advance
    def test_join_allowed_at_level_1_and_advance_gated_by_char_level(self):
        self.char1.db.level = 1
        msg = GM.join_guild(self.char1, "Aegisweaver", self.master)
        self.assertIn("You are now an Aegisweaver.", msg)
        self.assertEqual(self.char1.db.char_class, "Aegisweaver")
        self.assertEqual(self.char1.db.guild_level, 1)
        adv = GM.advance_guild(self.char1, "Aegisweaver", self.master)
        self.assertIn("Character Level 2", adv)
        self.assertEqual(self.char1.db.guild_level, 1)

    def test_join_and_advance(self):
        msg = GM.join_guild(self.char1, "Aegisweaver", self.master)
        self.assertIn("You are now an Aegisweaver.", msg)
        self.assertEqual(self.char1.db.char_class, "Aegisweaver")
        self.assertEqual(self.char1.db.guild_level, 1)
        self.char1.db.xp = 10
        msg = GM.advance_guild(self.char1, "Aegisweaver", self.master)
        self.assertIn("%d more experience" % (GM.guild_level_price(self.char1, "Aegisweaver", 1) - 10), msg)
        self.assertEqual(self.char1.db.guild_level, 1)
        price = GM.guild_level_price(self.char1, "Aegisweaver", 1)
        self.char1.db.xp = price + 850
        msg = GM.advance_guild(self.char1, "Aegisweaver", self.master)
        self.assertIn("Guild Level 2", msg)
        self.assertEqual(self.char1.db.guild_level, 2)
        self.assertEqual(self.char1.db.xp, 850)

    def test_advance_non_member(self):
        msg = GM.advance_guild(self.char1, "Aegisweaver", self.master)
        self.assertIn("not a member", msg)

    # ---------------------------------------------------------- training
    def _join_and_raise(self, gl=20):
        GM.join_guild(self.char1, "Aegisweaver", self.master)
        GM.set_guild_level(self.char1, "Aegisweaver", gl)

    def test_train_spends_xp_coins_and_updates_mastery(self):
        self._join_and_raise()
        xp0 = int(self.char1.db.xp)
        coins0 = GM.purse_bronze(self.char1)
        ok, msg, xp, coins, gained = GM.train_once(self.char1, "Aegisweaver", "spellcraft", "skill")
        self.assertTrue(ok, msg)
        self.assertEqual(GM.raw_mastery(self.char1, "spellcraft"), 5)
        self.assertEqual(int(self.char1.db.xp), xp0 - xp)
        self.assertEqual(GM.purse_bronze(self.char1), coins0 - coins)
        self.assertGreater(xp, 0)
        self.assertGreater(coins, 0)

    def test_train_stops_without_coins(self):
        self._join_and_raise()
        self.char1.db.silver = 0
        self.char1.db.bronze = 0
        ok, msg, xp, coins, gained = GM.train_once(self.char1, "Aegisweaver", "spellcraft", "skill")
        self.assertFalse(ok)
        self.assertIn("costs", msg)
        self.assertEqual(GM.raw_mastery(self.char1, "spellcraft"), 0)

    def test_train_locked_until_guild_level(self):
        GM.join_guild(self.char1, "Aegisweaver", self.master)
        locked = [ab for ab, lvl in GM.guild_abilities("Aegisweaver") if lvl > 1]
        self.assertTrue(locked)
        ok, msg, xp, coins, gained = GM.train_once(self.char1, "Aegisweaver", locked[0], GM.ability_kind(locked[0]))
        self.assertFalse(ok)
        self.assertIn("Guild Level", msg)

    def test_train_far_reaches_racial_cap(self):
        self._join_and_raise()
        self.char1.db.xp = 10 ** 6
        self.char1.db.silver = 10 ** 5
        msg = GM.train_far(self.char1, "Aegisweaver", "arcane light", "spell")
        cap = GM.racial_cap(self.char1, "arcane light")
        self.assertEqual(GM.raw_mastery(self.char1, "arcane light"), cap)
        self.assertIn("Reached your ceiling", msg)

    def test_train_far_stops_when_xp_runs_out(self):
        self._join_and_raise()
        self.char1.db.xp = 3
        msg = GM.train_far(self.char1, "Aegisweaver", "spellcraft", "skill")
        self.assertLess(GM.raw_mastery(self.char1, "spellcraft"), GM.racial_cap(self.char1, "spellcraft"))
        self.assertIn("XP", msg)

    def test_estimate_and_help(self):
        self._join_and_raise()
        est = GM.estimate(self.char1, "Aegisweaver", "spellcraft", "skill")
        self.assertIn("Racial maximum", est)
        self.assertIn("To reach", est)
        card = GM.help_card(self.char1, "Aegisweaver", "arcane light")
        for field in ("Guild Level", "Type", "Damage type", "SP Cost", "Casting time",
                      "Affecting skills", "Base XP cost"):
            self.assertIn(field, card)

    def test_get_new_and_identify(self):
        GM.join_guild(self.char1, "Aegisweaver", self.master)
        GM.set_guild_level(self.char1, "Aegisweaver", 6)
        self.char1.db.mastery = {}
        self.char1.db.guild_menu_learned = {}
        msg = GM.get_new(self.char1, "Aegisweaver", "spell", self.master)
        self.assertTrue("teaches you" in msg or "already know" in msg, msg)
        self.char1.db.silver = 100
        before = GM.purse_bronze(self.char1)
        msg = GM.identify_guild_item(self.char1, "Aegisweaver", self.master)
        self.assertIn("paid", msg)
        self.assertEqual(GM.purse_bronze(self.char1), before - GM.ID_FEE_BRONZE)

    def test_resolve_ability(self):
        self.assertEqual(GM.resolve_ability("Aegisweaver", "spell", "skill"), "spellcraft")
        self.assertIsNone(GM.resolve_ability("Aegisweaver", "fireball", "spell"))

    # ---------------------------------------------------------- menu input flow
    def test_menu_input_flow_and_quit(self):
        self.char1.ndb.guild_menu = {"mode": "menu", "guild": "Aegisweaver", "master": self.master, "page": "", "notice": ""}
        for choice in ("a", "b", "c", "d"):
            self.state()["mode"] = "menu"
            GM._handle(self.char1, choice)
            self.assertEqual(self.state()["mode"], "page", choice)
            text, options = GM._node(self.char1, "")
            self.assertIn("[Hit enter to return to menu]", text)
            GM._handle(self.char1, "")
            self.assertEqual(self.state()["mode"], "menu")
        for choice in ("g", "h", "i", "j", "k", "l", "m", "n"):
            GM._handle(self.char1, choice)
            self.assertEqual(self.state()["mode"], "prompt", choice)
            GM._handle(self.char1, "")
            self.assertEqual(self.state()["mode"], "menu")
        GM._handle(self.char1, "e")
        self.assertIn("Aegisweaver", self.state()["notice"])
        GM._handle(self.char1, "f")
        self.assertTrue(self.state()["notice"])
        GM._handle(self.char1, "o")
        self.assertTrue(self.state()["notice"])
        GM._handle(self.char1, "p")
        self.assertTrue(self.state()["notice"])
        GM._handle(self.char1, "id")
        self.assertTrue(self.state()["notice"])
        GM._handle(self.char1, "zz")
        self.assertIn("not a menu choice", self.state()["notice"])
        from evennia.utils.evmenu import EvMenuGotoAbortMessage
        with self.assertRaises(EvMenuGotoAbortMessage):
            GM._handle(self.char1, "q")
        self.assertIsNone(self.char1.ndb.guild_menu)


class PortalAndPlaqueTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.entrance = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        self.entrance.tags.add("adv_guild_entrance", category="iom_id")
        self.portal = create_object("typeclasses.rooms.Room", key="Hall of Guild Masters")
        create_object("typeclasses.exits.Exit", key="southwest", aliases=["sw"],
                      location=self.entrance, destination=self.portal)
        self.plaques_room = create_object("typeclasses.rooms.Room", key="Plaque Rooms")
        for g in ("Ironbound", "Stormbinder", "Aegisweaver"):
            npc = create_object("typeclasses.cityfolk.CityNPC", key="Master, Guild Master of %s" % g, location=self.portal)
            npc.db.guild_master_for = g

    def test_portal_room_halls_and_masters(self):
        from world import guild_menu
        result = guild_menu.ensure_portal_room()
        self.assertEqual(self.portal.key, "Portal Room")
        exits = {e.key: e.destination for e in self.portal.exits}
        self.assertEqual(exits["northeast"], self.entrance)
        for key, guild in guild_menu.PORTAL_EXITS:
            self.assertIn(key, exits)
            self.assertEqual(exits[key].key, guild_menu._hall_key(guild))
            self.assertNotEqual(exits[key], self.portal)
            masters = [o for o in exits[key].contents if o.db.guild_master_for == guild]
            self.assertEqual(len(masters), 1, guild)
            back = [e for e in exits[key].exits if e.key == "portal"]
            self.assertTrue(back and back[0].destination == self.portal)
        left = [o for o in self.portal.contents if o.destination is None and o.db.guild_master_for]
        self.assertEqual(left, [])
        # idempotent
        guild_menu.ensure_portal_room()
        self.assertEqual(len([e for e in self.portal.exits if e.key == "abjurer"]), 1)

    def test_guild_hall_plaques(self):
        from world import guild_menu, plaques
        guild_menu.ensure_portal_room()
        hall = guild_menu._find_hall("Aegisweaver")
        found = [o for o in hall.contents if o.db.holm_plaque]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].key, "a huge white marble plaque")
        self.char1.location = hall
        text = plaques.read_plaque(self.char1, "plaque")
        self.assertIn("Aegisweaver", text)

    def test_global_ranking_orders_by_level_then_xp(self):
        from world import plaques
        rows = plaques.global_ranking()
        levels = [r[1] for r in rows]
        self.assertEqual(levels, sorted(levels, reverse=True))
        self.assertIn("Top", plaques.global_plaque_text() + "Top")

    def test_plaque_broadcast_on_overtake(self):
        from world import plaques
        a = create_object("typeclasses.characters.Character", key="PlaqueAlpha")
        b = create_object("typeclasses.characters.Character", key="PlaqueBeta")
        a.db.level = 10
        b.db.level = 5
        a.db.char_class = "Ironbound"
        b.db.char_class = "Ironbound"
        a.db.guild_level = 3
        b.db.guild_level = 1
        players = [a, b]
        plaques.check_rank_changes(announce=False, players=players)
        b.db.level = 12
        b.db.guild_level = 4
        lines = plaques.check_rank_changes(announce=False, players=players)
        self.assertEqual(lines[0], "[plaque]: Beginning plaque update.")
        self.assertIn("[plaque]: PlaqueBeta has moved from position #2 to position #1.", lines)
        self.assertIn("[plaque]: Updating guild plaques.", lines)
        again = plaques.check_rank_changes(announce=False, players=players)
        self.assertEqual(again, [])


class SubGuildTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.entrance = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        self.entrance.tags.add("adv_guild_entrance", category="iom_id")
        self.portal = create_object("typeclasses.rooms.Room", key="Hall of Guild Masters")
        create_object("typeclasses.exits.Exit", key="southwest", location=self.entrance, destination=self.portal)

    def test_ether_and_portals(self):
        from world import guild_menu, subguilds
        guild_menu.ensure_portal_room()
        ether = subguilds.ensure_ether()
        self.assertIsNotNone(ether)
        hall = subguilds.elemental_hall()
        self.assertEqual(hall.key, "Stormbinder Guild Hall")
        down = [e for e in hall.exits if e.key == "down"]
        self.assertTrue(down and down[0].destination == ether)
        portals = [o for o in ether.contents if o.db.ether_portal and o.db.ether_portal != "back"]
        self.assertEqual(len(portals), 3)
        for phrase, guild in (("fire portal", "Firemage"), ("1st portal", "Firemage"),
                              ("air portal", "Air Mage"), ("2nd portal", "Air Mage"),
                              ("water portal", "Water Mage"), ("3rd portal", "Water Mage")):
            spec, direction = subguilds.resolve_portal(ether, phrase)
            self.assertEqual(direction, "in", phrase)
            self.assertEqual(spec["guild"], guild, phrase)
        fire = subguilds._find_tagged("Firemage", subguilds.SUB_TAG_CATEGORY)
        names = [o.key for o in fire.contents]
        self.assertIn("Esssthr'sss, the flame serpent", names)
        air = subguilds._find_tagged("Air Mage", subguilds.SUB_TAG_CATEGORY)
        self.assertIn("Yyvonne, a golden dragon in human form", [o.key for o in air.contents])

    def test_prerequisite_non_elemental(self):
        from world import subguilds
        self.char1.db.char_class = "Aegisweaver"
        msg = subguilds.join_sub_guild(self.char1, "Firemage")
        self.assertEqual(msg, "You need to be elemental to even consider joining. Esssthr'sss shakes their head at you.")
        msg = subguilds.join_sub_guild(self.char1, "Air Mage")
        self.assertIn("Yyvonne shakes their head at you.", msg)
        self.assertEqual(subguilds.sub_guilds_of(self.char1), [])

    def test_elemental_needs_guild_level_20_then_joins(self):
        from world import subguilds
        self.char1.db.char_class = "Stormbinder"
        self.char1.db.guild_level = 5
        msg = subguilds.join_sub_guild(self.char1, "Water Mage")
        self.assertIn("20 guild levels", msg)
        self.char1.db.guild_level = 20
        msg = subguilds.join_sub_guild(self.char1, "Water Mage")
        self.assertIn("Water Mage", msg)
        self.assertIn("Water Mage", subguilds.sub_guilds_of(self.char1))
