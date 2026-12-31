"""Focused tests for Guild Master spare weapons and guild-specific slot prizes."""
from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.equipment import CmdWield, inventory_text
from commands.quests import CmdTalk
from world import guild_menu as GM, guild_weapons as GW, guilds, prestige, shop_economy, slot_machine as sm


class GuildWeaponsTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.key = "playbot_guildweapon"
        self.char.db.char_class = "Paladin"
        self.char.db.level = 3
        for obj in list(self.char.contents):
            obj.delete()
        self.hall = create_object("typeclasses.rooms.Room", key="Test Paladin Hall")
        self.master = self.make_master("Paladin", self.hall)
        self.msgs = []

    def make_master(self, guild, room):
        master = create_object("typeclasses.cityfolk.CityNPC", key=guild + " Guild Master", location=room)
        master.db.guild_master_for = guild
        return master

    def capture(self):
        p = mock.patch.object(self.char, "msg", side_effect=lambda text=None, **kw: self.msgs.append(str(text)))
        p.start()
        self.addCleanup(p.stop)

    def run_cmd(self, cls, args, cs):
        cmd = cls()
        cmd.caller = self.char
        cmd.args = args
        cmd.cmdstring = cs
        cmd.raw_string = cs + args
        cmd.session = None
        cmd.func()

    def spares(self):
        return [o for o in self.char.contents if o.db.guild_spare]

    def weapon(self, name, kind, wielded=True):
        obj = create_object("typeclasses.items.GameItem", key=name, location=self.char)
        obj.db.category = "weapon"
        obj.db.slot = "weapon"
        obj.db.weapon_type = kind
        obj.db.wielded = wielded
        return obj

    def test_every_guild_has_a_mapping(self):
        self.assertEqual(set(guilds.GUILDS) - {"Adventurer"}, set(GW.GUILD_WEAPONS))
        for guild, data in guilds.GUILDS.items():
            if "mace mastery" in data["skills"]:
                self.assertEqual(GW.signature_weapon(guild), "mace")
        self.assertEqual(GW.signature_weapon("rogue"), "dagger")

    def test_enter_with_wrong_weapon_gives_one_wieldable_mace(self):
        axe = self.weapon("a notched handaxe", "axe")
        self.make_master("Paladin", self.hall)
        self.capture()
        self.char.move_to(self.hall)
        gifts = self.spares()
        self.assertEqual(len(gifts), 1, self.msgs)
        gift = gifts[0]
        self.assertTrue(gift.is_typeclass("typeclasses.items.GameItem", exact=True))
        self.assertEqual(gift.db.damage_bonus, 1)
        self.assertFalse(gift.db.wielded)
        self.assertIn(gift.key, inventory_text(self.char))
        appearance = gift.return_appearance(self.char)
        self.assertIn("lightweight", appearance)
        self.assertNotIn("0.8 kg", appearance)
        speech = [m for m in self.msgs if "says:" in m and "Paladins should use a mace." in m]
        self.assertEqual(len(speech), 1, self.msgs)
        self.assertFalse(any("|" in m for m in speech))

        self.char.move_to(self.room1)
        self.char.move_to(self.hall)
        self.assertEqual(len(self.spares()), 1)
        self.msgs.clear()
        self.char.cooldowns.reset(GW.COOLDOWN)
        GW.check(self.char, self.master)
        self.assertEqual(len(self.spares()), 1)
        self.assertEqual(len(self.msgs), 1, self.msgs)

        axe.db.wielded = False
        self.run_cmd(CmdWield, " mace", "wield")
        self.assertTrue(gift.db.wielded, self.msgs)
        self.assertTrue(prestige.wields_blunt(self.char))
        self.char.cooldowns.reset(GW.COOLDOWN)
        self.assertIsNone(GW.check(self.char, self.master))

    def test_talk_without_weapon(self):
        self.char.location = self.hall
        self.capture()
        with mock.patch.object(GM, "open_guild_menu", return_value=True):
            self.run_cmd(CmdTalk, " to Paladin Guild Master", "talk")
        self.assertEqual(len(self.spares()), 1, self.msgs)
        expected = [line.format(guild="Paladins", weapon="mace", Weapon="Mace") for line in GW.NO_WEAPON]
        self.assertTrue(any(line in m for m in self.msgs for line in expected), self.msgs)

    def test_skipped_cases(self):
        other = self.make_master("Nightblade", self.hall)
        self.assertIsNone(GW.check(self.char, other))
        self.weapon("an iron hammer", "blunt")
        self.assertIsNone(GW.check(self.char, self.master))
        self.char.db.char_class = "Ashen Fist"
        monk = self.make_master("Ashen Fist", self.hall)
        knuckle = self.weapon("a pair of brass knuckles", "blunt")
        self.assertIsNone(GW.check(self.char, monk))
        self.assertEqual(self.spares(), [])

    def test_secondary_guild_does_not_take_the_gift(self):
        self.char.db.freestanding_guild = "Travelers' Guild"
        self.char.db.freestanding_levels = {"Travelers' Guild": 1}
        traveler = self.make_master("Travelers' Guild", self.hall)
        self.assertIsNone(GW.check(self.char, traveler))
        GW.check(self.char, self.master)
        self.assertEqual(self.spares()[0].db.weapon_family, "mace")

    def test_joining_offers_spare(self):
        self.char.db.char_class = "Adventurer"
        self.char.location = self.hall
        self.char.ndb.guild_menu = {"mode": "menu", "guild": "Paladin", "master": self.master, "page": "", "notice": ""}
        with mock.patch("evennia.utils.utils.delay") as delay:
            GM._handle(self.char, "e")
        self.assertEqual(self.char.db.char_class, "Paladin")
        self.assertTrue(delay.called)
        GW.after_join(self.char, self.master)
        self.assertEqual(len(self.spares()), 1)

    def test_gift_for_every_armed_guild(self):
        for guild, family in GW.GUILD_WEAPONS.items():
            if not family:
                continue
            with self.subTest(guild=guild):
                self.char.db.guild_spare_weapon = None
                obj = GW.make_spare(self.char, family, guild)
                self.assertTrue(GW.fits(obj, family))
                obj.delete()

    def test_slot_weapons_fit_every_guild_and_tier(self):
        for guild, family in GW.GUILD_WEAPONS.items():
            self.char.db.char_class = guild
            self.char.db.freestanding_guild = None
            family = family or "knuckles"
            for tier in range(3):
                with self.subTest(guild=guild, tier=tier):
                    obj = sm._give(self.char, "weapon", tier)
                    self.assertEqual(obj.key, GW.WEAPONS[family][2][tier])
                    self.assertTrue(GW.fits(obj, family))
                    self.assertEqual(obj.db.damage_bonus, (0, 1, 2)[tier] if family == "wand" else (1, 2, 4)[tier])
                    self.assertEqual(obj.db.slot_starter, "weapon")
                    self.assertTrue(any(line in obj.db.desc for line in sm.FIFTH_HAND))
                    self.assertEqual(bool(obj.db.magic), tier == 2)
                    if family == "mace":
                        self.assertIn("mace", obj.aliases.all())
                    obj.delete()

    def test_slot_default_without_guild(self):
        for guild in ("Adventurer", None):
            self.char.db.char_class = guild
            self.char.db.freestanding_guild = None
            for tier, name in enumerate(sm.STARTER_SET["weapon"][1:4]):
                obj = sm._give(self.char, "weapon", tier)
                self.assertEqual(obj.key, name)
                self.assertEqual(obj.db.weapon_type, "slash")

    def test_slot_roll_after_guild_gift(self):
        GW.check(self.char, self.master)
        self.assertEqual(len(self.spares()), 1)
        machine = create_object("typeclasses.objects.Object", key="slot machine", location=self.hall)
        machine.db.slot_machine = True
        self.char.location = self.hall
        shop_economy.add_purse(self.char, 100)
        tasks = []
        self.capture()
        with mock.patch.object(sm, "delay", side_effect=lambda seconds, cb, *a, **kw: tasks.append((cb, a))):
            with mock.patch.object(sm, "spin_wheels", return_value=(["SWORD"] * 3, "weapon", 0)):
                sm.pull(self.char)
        for cb, args in tasks:
            cb(*args)
        self.assertIn("[MACE] [MACE] [MACE]", self.msgs)
        self.assertTrue(any(o.db.slot_starter == "weapon" and o.key == "Iron mace" for o in self.char.contents), self.msgs)

    def test_dialogue_pools_are_plain(self):
        for pool in (GW.WRONG_WEAPON, GW.NO_WEAPON, GW.REMINDERS):
            self.assertGreaterEqual(len(pool), 20)
            for line in pool:
                text = line.format(guild="Paladins", weapon="mace", Weapon="Mace")
                for bad in ("\n", "|", "\u2014", "\u2013"):
                    self.assertNotIn(bad, text)
                self.assertNotIn("a a ", text)


class GuildWeaponRevisionTest(GuildWeaponsTest):
    def setUp(self):
        super().setUp()
        from world import combat

        self.combat = combat

    def give(self, guild):
        self.char.db.char_class = guild
        self.char.db.guild_spare_weapon = None
        master = self.make_master(guild, self.hall)
        self.capture()
        line = GW.check(self.char, master)
        gifts = self.spares()
        self.assertEqual(len(gifts), 1, self.msgs)
        return gifts[0], line

    def test_revised_weapon_table(self):
        expected = {
            "wand": {"Arcane Evoker", "Stormbinder"},
            "staff": {"Aegisweaver", "Dawnweaver", "Ossuary", "Coven of Mind", "Cosmologist", "Travelers' Guild"},
            "mace": {"Paladin", "Inquisitor of Dusk", "Grovekeeper"},
            "sword": {"Ironbound", "Navigators' Guild"},
            "dagger": {"Nightblade", "Gilded Troupe", "Cartographers' Guild", "Order of the Trap Assassin"},
            "spear": {"Shapeshifter"},
            "bow": {"Sylvan Warden"},
            "knuckles": {"Ashen Fist"},
        }
        for family, names in expected.items():
            for guild in names:
                self.assertEqual(GW.signature_weapon(guild), family, guild)
        self.assertEqual(set().union(*expected.values()), set(GW.GUILD_WEAPONS))

    def test_wand_is_light_and_distinct_from_staff(self):
        wand, line = self.give("Arcane Evoker")
        self.assertEqual(wand.key, "Spare ash wand")
        self.assertIn("should use a wand", line)
        self.assertLess(wand.db.weight, 0.5)
        self.assertTrue(GW.fits(wand, "wand"))
        self.assertFalse(GW.fits(wand, "staff"))
        old_wand = self.weapon("a carved wand", "pierce", wielded=False)
        self.assertTrue(GW.fits(old_wand, "wand"))
        self.assertFalse(GW.fits(old_wand, "staff"))
        staff = GW.make_spare(self.char, "staff", "Ossuary")
        self.assertFalse(GW.fits(staff, "wand"))
        self.run_cmd(CmdWield, " wand", "wield")
        self.assertFalse(staff.db.wielded)
        for obj in self.char.contents:
            obj.db.wielded = False
        self.run_cmd(CmdWield, " spare wand", "wield")
        self.assertTrue(wand.db.wielded, self.msgs)
        self.assertEqual(self.combat.weapon_damage_type(self.char), "pierce")
        from world import stat_engine

        self.assertEqual(stat_engine.weapon_style(self.char), "finesse")
        self.char.db.level = 10
        low_w, high_w = self.combat.player_damage_range(self.char)
        wand.db.wielded = False
        staff.db.wielded = True
        low_s, high_s = self.combat.player_damage_range(self.char)
        self.assertLessEqual(low_w, low_s)
        self.assertLess(high_w, high_s)
        self.assertEqual(sm.display_symbol(self.char, "SWORD"), "WAND")

    def test_traveler_staff_bonus_only_while_wielded(self):
        from world import traveler_guild as TG, traveler_autowalk as TA

        self.char.db.char_class = "Adventurer"
        self.char.db.freestanding_guild = "Travelers' Guild"
        self.char.db.freestanding_levels = {"Travelers' Guild": 1}
        master = self.make_master("Travelers' Guild", self.hall)
        self.capture()
        GW.check(self.char, master)
        gifts = self.spares()
        self.assertEqual(len(gifts), 1, self.msgs)
        staff = gifts[0]
        self.assertEqual(staff.key, "Traveler's staff")
        self.assertTrue(any("gives you a traveler's staff." in m for m in self.msgs), self.msgs)
        self.assertIn("Walking with it, you find your way a little more easily.", staff.return_appearance(self.char))
        before = TG._chance(self.char, "forage", 0.65)
        self.run_cmd(CmdWield, " staff", "wield")
        self.assertTrue(staff.db.wielded, self.msgs)
        self.assertAlmostEqual(TG._chance(self.char, "forage", 0.65), before + 0.10)
        with mock.patch.object(TA, "find_path", return_value=[]) as find:
            TA.character_path(self.char, self.hall, set())
            self.assertEqual(find.call_args.kwargs["limit"], 4400)
            staff.db.wielded = False
            TA.character_path(self.char, self.hall, set())
            self.assertEqual(find.call_args.kwargs["limit"], 4000)
        self.assertAlmostEqual(TG._chance(self.char, "forage", 0.65), before)

    def test_ashen_fist_brass_knuckles_keep_unarmed_skills(self):
        from world import combat_prose, stat_engine

        fist, line = self.give("Ashen Fist")
        self.assertEqual(fist.key, "Brass knuckles")
        self.assertEqual(fist.db.damage_bonus, 1)
        self.assertIn("brass knuckles", line)
        self.assertNotIn("a brass knuckles", line)
        self.assertTrue(any("gives you brass knuckles." in m for m in self.msgs), self.msgs)
        self.char.db.guild_level = 10
        self.char.db.mastery = {"unarmed strike": 50}
        bare = prestige.melee_damage_mult(self.char)
        self.run_cmd(CmdWield, " brass knuckles", "wield")
        self.assertTrue(fist.db.wielded, self.msgs)
        self.assertTrue(GW.counts_as_unarmed(self.char))
        self.assertEqual(prestige.melee_damage_mult(self.char), bare)
        self.assertEqual(stat_engine.weapon_style(self.char), "unarmed")
        self.assertEqual(combat_prose.weapon_category(self.char), "unarmed")
        self.assertEqual(sm.display_symbol(self.char, "SWORD"), "BRASS KNUCKLES")
        for pool in (GW.WRONG_WEAPON, GW.NO_WEAPON, GW.REMINDERS):
            for template in pool:
                text = GW.dialogue(template, {"guild": "Ashen Fists", "weapon": "x", "Weapon": "brass knuckles"}, "knuckles")
                if "{weapon}" in template or "{Weapon}" in template:
                    self.assertIn("brass knuckles", text.lower())
                self.assertNotIn("a brass", text)
        master = self.make_master("Ashen Fist", self.hall)
        self.assertIsNone(GW.check(self.char, master))

    def test_dawnweaver_mastery_migrates_with_trained_level(self):
        from world import guild_rename

        self.char.db.char_class = "Dawnweaver"
        self.char.db.main_guilds = ["Dawnweaver"]
        self.char.db.guild_level = 10
        self.char.db.mastery = {"mace mastery": 35, "minor heal": 10}
        self.char.db.mastery_spent = {"mace mastery": 1200}
        self.char.db.practice_uses = {"mace mastery": 4}
        self.char.db.guild_menu_learned = {"Dawnweaver": ["mace mastery", "minor heal"]}
        guild_rename.migrate_all()
        self.assertEqual(dict(self.char.db.mastery), {"staff mastery": 35, "minor heal": 10})
        self.assertEqual(self.char.db.mastery_spent["staff mastery"], 1200)
        self.assertEqual(self.char.db.practice_uses["staff mastery"], 4)
        self.assertIn("staff mastery", list(self.char.db.guild_menu_learned["Dawnweaver"]))
        self.assertTrue(prestige.knows(self.char, "staff mastery"))
        self.assertFalse(prestige.knows(self.char, "mace mastery"))
        staff = GW.make_spare(self.char, "staff", "Dawnweaver")
        staff.db.wielded = True
        self.assertAlmostEqual(prestige.melee_damage_mult(self.char), 1.0 + 0.30 * (0.35 + 0.13 * 2) * 0.35)
        self.assertEqual(guild_rename.migrate_character(self.char), [])

        self.char2.db.char_class = "Paladin"
        self.char2.db.mastery = {"mace mastery": 20}
        guild_rename.migrate_character(self.char2)
        self.assertEqual(dict(self.char2.db.mastery), {"mace mastery": 20})

        self.char2.db.main_guilds = ["Paladin", "Dawnweaver"]
        guild_rename.migrate_character(self.char2)
        self.assertEqual(dict(self.char2.db.mastery), {"mace mastery": 20, "staff mastery": 20})

    def test_skinchanger_character_and_world_migrate(self):
        from world import guild_rename

        self.char.db.char_class = "Skinchanger"
        self.char.db.main_guilds = ["Skinchanger"]
        self.char.db.main_guild_levels = {"Skinchanger": 7}
        self.char.db.guild_menu_learned = {"Skinchanger": ["feral claw"]}
        hall = create_object("typeclasses.rooms.Room", key="Skinchanger Guild Hall")
        hall.db.guild_hall_for = "Skinchanger"
        hall.tags.add("Skinchanger", category=GM.HALL_TAG_CATEGORY)
        master = self.make_master("Skinchanger", hall)
        master.key = "Master Fenris, Skinchanger Master"
        master.db.desc = "Master Fenris stands beneath the banner of Skinchanger."
        ex = create_object("typeclasses.exits.Exit", key="shifter", location=self.room1, destination=hall)
        ex.aliases.add("skinchanger")

        self.assertEqual(GM._find_hall("Shapeshifter"), hall)
        self.assertEqual(guilds.resolve_guild("skinchanger"), "Shapeshifter")
        self.assertEqual(prestige.char_class(create_legacy(self)), "Shapeshifter")

        guild_rename.migrate_all()
        self.assertEqual(self.char.db.char_class, "Shapeshifter")
        self.assertEqual(list(self.char.db.main_guilds), ["Shapeshifter"])
        self.assertEqual(self.char.db.main_guild_levels["Shapeshifter"], 7)
        self.assertEqual(hall.key, "Shapeshifter Guild Hall")
        self.assertEqual(master.key, "Master Fenris, Shapeshifter Master")
        from world import druid_rename
        druid_rename.migrate_world_names()
        self.assertEqual(hall.key, "Druid Guild Hall")
        self.assertEqual(master.key, "Master Fenris, Druid Master")
        self.assertEqual(GM.guild_master_guild(master), "Shapeshifter")
        self.assertNotIn("Skinchanger", master.db.desc)
        self.assertIn("shapeshifter", list(hall.tags.get(category=GM.HALL_TAG_CATEGORY, return_list=True)))
        self.assertIn("skinchanger", list(ex.aliases.all()))
        self.assertIn("shapeshifter", list(ex.aliases.all()))
        text = guilds.guilds_roster_text()
        self.assertIn("Shapeshifter", text)
        self.assertNotIn("Skinchanger", text)
        self.assertEqual(guild_rename.migrate_all(), {})


def create_legacy(test):
    test.char2.db.char_class = "Skinchanger"
    return test.char2


# Run the original tests only once, in their own class.
for _test_name in list(GuildWeaponsTest.__dict__):
    if _test_name.startswith("test_"):
        setattr(GuildWeaponRevisionTest, _test_name, None)
