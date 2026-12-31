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
        self.assertIn("Heathen", lines[1])
        self.assertIn("Druid", lines[0])
        g = GL.guild_race_lines("Heathen")
        self.assertIn("Elf", g[0])
        self.assertEqual(GL.guild_race_lines("Grovekeeper"), ["Races: all races may join Thornblade."])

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
