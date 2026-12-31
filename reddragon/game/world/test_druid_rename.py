"""Tests for Druid/Thornblade rename, race lines, druid crafting and shop stock."""
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.druid_gather import CmdGatherDruid, is_forest
from world import druid_craft as DR
from world import druid_rename, guild_display, guild_lineup as GL, shop_economy


class DruidRenameTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.key = "playbot_druid"
        self.msgs = []
        self.char.msg = lambda text=None, **kw: self.msgs.append(str(text))

    def test_display_names(self):
        self.assertEqual(GL.display("Shapeshifter"), "Druid")
        self.assertEqual(GL.display("Grovekeeper"), "Thornblade")
        self.assertEqual(guild_display.rename_text("Shapeshifter Guild Hall"), "Druid Guild Hall")
        self.assertEqual(guild_display.rename_text("beast forms: Shapeshifter"), "beast forms: Shapeshifter")
        self.assertEqual(guild_display.rename_text("Shapeshifting Dragon"), "Shapeshifting Dragon")

    def test_aliases(self):
        from world import guilds
        self.assertEqual(guilds.resolve_guild("druid"), "Shapeshifter")
        self.assertEqual(guilds.resolve_guild("thornblade"), "Grovekeeper")
        self.assertEqual(guilds.resolve_guild("shapeshifter"), "Shapeshifter")
        self.assertEqual(guilds.resolve_guild("grovekeeper"), "Grovekeeper")

    def test_migration_repairs_display_keys(self):
        c = self.char
        c.db.char_class = "Druid"
        c.db.main_guilds = ["Thornblade"]
        c.db.main_guild_levels = {"Druid": 4}
        druid_rename.migrate_character(c)
        self.assertEqual(c.db.char_class, "Shapeshifter")
        self.assertEqual(list(c.db.main_guilds), ["Grovekeeper"])
        self.assertEqual(dict(c.db.main_guild_levels), {"Shapeshifter": 4})
        c.db.char_class = "Shapeshifter"
        self.assertEqual(druid_rename.migrate_character(c), [])

    def test_race_lines(self):
        lines = GL.race_lines("Elf")
        self.assertTrue(lines[0].startswith("Can join:"))
        joined = " ".join(lines)
        self.assertIn("Cannot join: Heathen", joined)
        self.assertIn("Druid", joined)
        self.assertTrue(all(len(x) <= 36 for x in lines))
        g = " ".join(GL.guild_race_lines("Heathen"))
        self.assertIn("Can join:", g)
        self.assertIn("Cannot join:", g)
        self.assertIn("Elf", g)
        self.assertEqual(GL.guild_race_lines("Grovekeeper"),
                         ["Can join: all races.", "Cannot join: none."])

    def test_shop_stock(self):
        stock = shop_economy.SHOP_STOCK["sys_weaponsmith"]
        self.assertNotIn("leaf blade", stock)
        self.assertNotIn("wooden staff", stock)
        self.assertIn("brass knuckles", stock)

    def test_thornblade_weapon_check(self):
        c = self.char
        c.db.char_class = "Grovekeeper"
        self.assertGreaterEqual(len(GL.THORNBLADE_REFUSALS), 20)
        sword = create_object("typeclasses.items.GameItem", key="Iron shortsword", location=c)
        sword.db.wielded = True
        self.assertTrue(GL.nature_attack_refusal(c))
        sword.db.wielded = False
        staff = create_object("typeclasses.items.GameItem", key="Root staff", location=c)
        staff.db.druid_weapon = "root staff"
        staff.db.wielded = True
        self.assertIsNone(GL.nature_attack_refusal(c))

    def test_gather_and_crafter(self):
        room = self.char.location
        room.key = "Old Growth Grove"
        self.assertTrue(is_forest(room))
        cmd = CmdGatherDruid()
        cmd.caller = self.char
        cmd.args = ""
        cmd.cmdstring = "gather roots"
        cmd.func()
        roots = [o for o in self.char.contents if o.tags.has("druid root", category="crafting_material")]
        self.assertEqual(len(roots), 1)
        self.char.db.char_class = "Ironbound"
        self.char.db.main_guilds = ["Ironbound"]
        self.assertFalse(DR.is_druid_crafter(self.char))
        self.char.db.char_class = "Shapeshifter"
        self.assertTrue(DR.is_druid_crafter(self.char))
        self.assertGreaterEqual(len(DR.CRAFT_LINES), 20)
        self.assertGreaterEqual(len(DR.NOT_DRUID_LINES), 20)


class DruidOfflineWalkTest(EvenniaTest):
    """Short command walk in the isolated test database; never reloads a server."""

    def setUp(self):
        super().setUp()
        from typeclasses.characters import Character
        self.c = create_object("typeclasses.characters.Character", key="playbot_druidwalk",
                               location=self.room1, home=self.room1)
        self.out = []
        sent = self.out

        def capture(text=None, from_obj=None, **kwargs):
            if text is None:
                text = kwargs.get("text")
            if text is not None:
                value = text[0] if isinstance(text, tuple) else text
                sent.append(guild_display.rename_text(str(value)))

        self.c.msg = capture

    def run_cmd(self, cls, command, args=""):
        self.out.clear()
        cmd = cls()
        cmd.caller = self.c
        cmd.cmdstring = command
        cmd.args = (" " + args) if args else ""
        cmd.raw_string = command + cmd.args
        cmd.session = None
        cmd.parse()
        cmd.func()
        text = "\n".join(self.out)
        print("\nWALK >>> %s %s\n%s" % (command, args, text))
        return text

    def test_walk(self):
        from commands.races import CmdPickRace, CmdAcceptRace, CmdRace
        from commands.prestige import CmdGuild, CmdGuilds
        from commands.unlearn import CmdUnlearn
        from commands.v5_commands import CmdCraft
        from world import guild_menu as GM, guild_reveal, races

        # Existing saved world names.
        halls = {}
        masters = {}
        for guild, master_name in (("Shapeshifter", "Master Fenris"), ("Grovekeeper", "Master Elowen")):
            hall = create_object("typeclasses.rooms.Room", key=guild + " Guild Hall")
            hall.db.guild_hall_for = guild
            hall.db.desc = "The hall of %s." % guild
            hall.tags.add(guild, category=GM.HALL_TAG_CATEGORY)
            master = create_object("typeclasses.cityfolk.CityNPC",
                                   key="%s, %s Master" % (master_name, guild), location=hall)
            master.db.guild_master_for = guild
            master.db.desc = "%s stands beneath the banner of %s." % (master_name, guild)
            plaque = create_object("typeclasses.items.GameItem", key="a huge white marble plaque", location=hall)
            plaque.db.plaque_guild = guild
            plaque.db.desc = "The highest ranked members of %s:" % guild
            halls[guild] = hall
            masters[guild] = master

        self.c.db.char_class = "Adventurer"
        self.c.db.level = 3
        picked = self.run_cmd(CmdPickRace, "pick", "elf")
        self.assertIn("Cannot join: Heathen", picked)
        accepted = self.run_cmd(CmdAcceptRace, "accept")
        self.assertIn("Cannot join: Heathen", accepted)

        druid_rename.migrate_world_names()
        self.assertEqual(druid_rename.migrate_world_names(), [])
        self.assertEqual(GM._find_hall("Shapeshifter"), halls["Shapeshifter"])
        self.assertEqual(GM._find_hall("Grovekeeper"), halls["Grovekeeper"])
        self.assertEqual(GM._hall_key("Shapeshifter"), "Druid Guild Hall")
        self.assertEqual(GM._hall_key("Grovekeeper"), "Thornblade Guild Hall")

        for guild, shown in (("Shapeshifter", "Druid"), ("Grovekeeper", "Thornblade")):
            self.c.location = halls[guild]
            self.assertEqual(self.c.location.key, shown + " Guild Hall")
            self.assertIn(shown + " Master", masters[guild].key)
            appearance = self.c.location.return_appearance(self.c)
            print("\nWALK >>> look\n" + appearance)
            self.assertIn(shown + " Guild Hall", appearance)
            self.assertIn(shown + " Master", appearance)
            self.assertNotIn(guild, appearance)
            self.assertIn(guild.lower() + " master", [a.lower().replace("master " + guild.lower(), guild.lower() + " master")
                                                      for a in masters[guild].aliases.all()])

        race = self.run_cmd(CmdRace, "race")
        self.assertIn("Cannot join: Heathen", race)
        roster = self.run_cmd(CmdGuilds, "guilds")
        self.assertIn("Druid", roster)
        self.assertIn("Cannot join:", roster)
        self.assertIn("Cromagnon", roster)
        info = self.run_cmd(CmdGuild, "guild", "heathen")
        self.assertIn("Cannot join:", info)
        self.assertIn("Elf", info)

        menu = guild_display.rename_text(GM.menu_text("Heathen"))
        print("\nWALK >>> guild master menu\n" + menu)
        self.assertIn("Cannot join:", menu)
        self.assertTrue(guild_reveal.join_refusal(self.c, "Heathen"))
        self.assertIn("rangers are not taking anyone yet", guild_reveal.join_refusal(self.c, "Sylvan Warden"))

        self.c.location = halls["Shapeshifter"]
        joined = guild_display.rename_text(GM.join_guild(self.c, "Shapeshifter", masters["Shapeshifter"]))
        print("\nWALK >>> join druid\n" + joined)
        self.assertEqual(self.c.db.char_class, "Shapeshifter")
        self.assertIn("Can join: all races.", joined)

        forest = create_object("typeclasses.rooms.Room", key="Old Growth Grove")
        self.c.location = forest
        self.run_cmd(CmdGatherDruid, "gather", "roots")
        self.assertFalse(is_forest(halls["Shapeshifter"]))
        craft = self.run_cmd(CmdCraft, "craft", "root staff")
        for material in ("roots",):
            self.c.db.druid_gather_at = 0
            self.run_cmd(CmdGatherDruid, "gather", material)
        self.run_cmd(CmdCraft, "craft", "root staff")
        for material in ("leaves", "leaves", "binding"):
            self.c.db.druid_gather_at = 0
            self.run_cmd(CmdGatherDruid, "gather", material)
        self.run_cmd(CmdCraft, "craft", "leaf blade")
        inventory = [o.key for o in self.c.contents]
        self.assertIn("Root staff", inventory)
        self.assertIn("Leaf blade", inventory)
        for obj in self.c.contents:
            if obj.key in ("Root staff", "Leaf blade"):
                self.c.db.char_class = "Grovekeeper"
                obj.db.wielded = True
                self.assertIsNone(GL.nature_attack_refusal(self.c))
                obj.db.wielded = False
        self.c.db.char_class = "Shapeshifter"

        unlearn = self.run_cmd(CmdUnlearn, "unlearn")
        self.assertIn("Wayfarer", unlearn)

        for i, guild in enumerate(GL.BASE_GUILDS):
            other = create_object("typeclasses.characters.Character",
                                  key="playbot_base%d" % i, location=self.room1, home=self.room1)
            other.db.race = "Human"
            other.db.char_class = "Adventurer"
            other.db.level = 3
            result = guild_display.rename_text(GM.join_guild(other, guild))
            self.assertEqual(other.db.char_class, guild, result)
            self.assertIn("Cannot join:", result)
            print("WALK joined", GL.display(guild), sorted(GM.learned_set(other, guild)))
            other.delete()
