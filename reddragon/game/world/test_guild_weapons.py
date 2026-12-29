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
                    self.assertEqual(obj.db.damage_bonus, (1, 2, 4)[tier])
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
