"""Offline tests for Christmas and birthday presents."""
import datetime
import time
from unittest import mock

from evennia.comms.models import Msg
from evennia.utils.create import create_account, create_object
from evennia.utils.test_resources import EvenniaTest

from commands.default_cmdsets import CharacterCmdSet
from world import combat, gifts as G, reincarnation_portal, shop_economy
from world.gift_dialogue import POSTMASTER, SANTA


def day(y, m, d):
    return datetime.date(y, m, d)


class TestGifts(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.square = create_object("typeclasses.rooms.Room", key="Tidebell Square")
        self.square.tags.add("i_15_26", category="illium_id")
        self.bank = create_object("typeclasses.rooms.Room", key="Valenholm City Bank")
        self.bank.tags.add("landmark_bk", category="illium_id")
        self.elsewhere = create_object("typeclasses.rooms.Room", key="A quiet lane")
        self.acc = create_account("playbot_gifts", "gifts@example.invalid", "test-password-123")
        self.acc2 = create_account("playbot_gifts_two", "gifts2@example.invalid", "test-password-123")
        self.c = self.make_char("playbot_gifts", self.acc)
        self.alt = self.make_char("playbot_gifts_alt", self.acc)
        self.other = self.make_char("playbot_gifts_two", self.acc2)
        self.messages = []

        def capture(text=None, **kwargs):
            if isinstance(text, tuple):
                text = text[0]
            if text is not None:
                self.messages.append(str(text))

        self.c.msg = capture
        self.date = day(2027, 12, 25)
        p = mock.patch("world.gifts.today", side_effect=lambda: self.date)
        p.start()
        self.addCleanup(p.stop)
        G.startup()

    def make_char(self, name, acc):
        c = create_object("typeclasses.characters.Character", key=name, location=self.square)
        c.db_account = acc
        c.save(update_fields=["db_account"])
        acc.characters.add(c)
        c.db.race = "Human"
        from world import races
        c.db.stats = races.ghost_stats()
        c.db.level = 12
        c.db.xp = 10
        c.db.hp = 100
        c.db.max_hp = 100
        c.db.sp = 50
        c.db.max_sp = 50
        c.db.char_class = "Ironbound"
        c.db.mastery = {}
        c.db.mastery_spent = {}
        c.db.character_creation_finished = True
        c.db.character_creation_pending = False
        self.set_created(c, day(2025, 3, 10))
        return c

    def set_created(self, c, d):
        dt = datetime.datetime(d.year, d.month, d.day, 12, 0).astimezone()
        type(c).objects.filter(pk=c.pk) if False else None
        from evennia.objects.models import ObjectDB
        ObjectDB.objects.filter(pk=c.pk).update(db_date_created=dt)
        c.db_date_created = dt

    def run_cmd(self, name, args="", caller=None):
        from commands import gifts as commands
        from commands.systems import CmdReddragonMail, CmdSell
        from commands.equipment import CmdDrop, CmdGive
        from commands.quests import CmdTalk
        from commands.v5_commands import CmdUse

        mapping = {
            "christmas": commands.CmdChristmas, "tickets": commands.CmdTickets,
            "birthday": commands.CmdBirthday, "collect": commands.CmdCollect,
            "giftadmin": commands.CmdGiftAdmin, "mail": CmdReddragonMail,
            "sell": CmdSell, "drop": CmdDrop, "give": CmdGive,
            "talk": CmdTalk, "ask": CmdTalk, "use": CmdUse,
        }
        cmd = mapping[name]()
        cmd.caller = caller or self.c
        cmd.cmdstring = name
        cmd.args = args
        cmd.session = self.session
        cmd.raw_string = name + " " + args
        cmd.switches = []
        cmd.lhs = args
        cmd.rhs = ""
        cmd.account = self.acc
        if name == "mail":
            cmd.caller_is_account = False
        result = cmd.func()
        if result is not None:
            list(result)

    def text(self):
        return " ".join("\n".join(self.messages).split())

    def test_world_is_idempotent(self):
        before = {k: G.find(k).pk for k in ("tree", "santa", "postmaster")}
        G.ensure_world()
        self.assertEqual(before, {k: G.find(k).pk for k in before})
        self.assertEqual(G.find("tree").location, self.square)
        self.assertEqual(G.find("santa").location, self.square)
        self.assertEqual(G.find("postmaster").location, self.bank)

    def test_christmas_window_and_account_limit(self):
        self.date = day(2027, 12, 24)
        self.assertEqual(G.claim(self.c), [])
        self.date = day(2027, 12, 26)
        self.assertEqual(G.claim(self.c), [])
        self.date = day(2027, 12, 25)
        self.c.location = self.elsewhere
        self.assertEqual(G.claim(self.c), [])
        self.c.location = self.square
        self.run_cmd("ask", "santa for a present")
        self.assertEqual(len(G.tickets_of(self.c, "life")), 1)
        self.assertEqual(len(G.tickets_of(self.c, "reincarnation")), 1)
        gear = [o for o in self.c.contents if o.db.holm_gift == "christmas"]
        self.assertEqual(len(gear), 5)
        self.assertTrue(any(o.db.category == "weapon" for o in gear))
        self.assertGreaterEqual(sum(o.db.category == "armor" for o in gear), 3)
        self.assertEqual(G.claim(self.c), [])
        self.assertEqual(G.claim(self.alt), [])
        self.assertTrue(G.claim(self.other))
        self.date = day(2028, 12, 25)
        self.assertTrue(G.claim(self.alt))

    def test_equipment_is_level_appropriate(self):
        for level in (1, 5, 10, 25, 30, 60, 100, 200, 350, 500):
            self.c.db.level = level
            pool = {p["id"]: p for p in G.equipment_pool(level)}
            rolled = G.roll_equipment(self.c, 5)
            self.assertEqual(len(rolled), 5, level)
            for p in rolled:
                self.assertLessEqual(p["level"], level)
                self.assertIn(p["id"], pool)

    def test_wizard_controls(self):
        from commands.gifts import CmdGiftAdmin

        self.date = day(2027, 7, 1)
        self.run_cmd("giftadmin", "open")
        self.assertFalse(G.is_open())
        self.acc.permissions.add("Admin")
        self.assertTrue(CmdGiftAdmin().access(self.c, "cmd"))
        self.run_cmd("giftadmin", "open")
        self.assertTrue(G.is_open())
        self.run_cmd("giftadmin", "close")
        self.assertFalse(G.is_open())
        self.run_cmd("giftadmin", "auto")
        self.assertFalse(G.is_open())
        self.run_cmd("giftadmin", "window 12-24 01-02")
        self.date = day(2028, 1, 1)
        self.assertTrue(G.is_open())
        self.assertEqual(G.claim_year("christmas"), 2027)
        self.run_cmd("giftadmin", "window 02-30 03-01")
        self.assertEqual(G.window(), ("12-24", "01-02"))
        self.run_cmd("giftadmin", "life 15")
        self.assertEqual(G.life_minutes(), 15)
        self.run_cmd("giftadmin", "test playbot_gifts")
        self.assertEqual(len(G.tickets_of(self.c, "life")), 1)
        self.assertFalse(G.claimed(self.c, "christmas", 2027))

    def test_life_ticket_refills_and_does_not_stack(self):
        G.award(self.c, "christmas")
        G.award(self.c, "birthday")
        self.run_cmd("use", "ticket of life")
        self.assertEqual(len(G.tickets_of(self.c, "life")), 1)
        remaining = G.life_remaining(self.c)
        self.assertGreater(remaining, 590)
        self.assertLessEqual(remaining, 600)
        self.run_cmd("use", "ticket of life")
        self.assertEqual(len(G.tickets_of(self.c, "life")), 1)
        self.assertLessEqual(G.life_remaining(self.c), remaining)
        self.c.db.hp = 40
        self.assertEqual(self.c.db.hp, 40)
        self.c.db.hp = 0
        self.assertEqual(self.c.db.hp, 100)
        self.c.db.hp = -500
        self.assertEqual(self.c.db.hp, 100)
        combat.player_died(self.c, None)
        self.assertEqual(self.c.location, self.square)
        self.messages.clear()
        self.run_cmd("tickets")
        self.assertIn("Ticket of Life is active", self.text())

        handler = self.c.buffs
        buff = dict(handler.buffcache[G.LIFE_KEY])
        buff["start"] = time.time() - 601
        handler.buffcache[G.LIFE_KEY] = buff
        self.assertEqual(G.life_remaining(self.c), 0)
        self.c.db.hp = 0
        self.assertEqual(self.c.db.hp, 0)
        self.c.db.hp = 100
        self.run_cmd("use", "ticket of life")
        self.assertEqual(G.tickets_of(self.c, "life"), [])

    def test_tickets_cannot_be_transferred_or_sold(self):
        from evennia.contrib.game_systems.barter import barter

        G.award(self.c, "christmas")
        for ticket in G.tickets_of(self.c):
            self.assertEqual(shop_economy.sellable_reason(ticket), "bound")
            self.assertFalse(ticket.move_to(self.other, quiet=True, move_type="give"))
            ticket.location = self.square
            self.assertEqual(ticket.location, self.c)
            ticket.location = self.other
            self.assertEqual(ticket.location, self.c)
            bag = create_object("typeclasses.items.GameItem", key="a bag", location=self.c)
            ticket.location = bag
            self.assertEqual(ticket.location, self.c)
        self.run_cmd("drop", "all")
        self.assertEqual(len(G.tickets_of(self.c)), 2)
        self.other.location = self.square
        self.run_cmd("give", "ticket of life = playbot_gifts_two")
        self.assertEqual(len(G.tickets_of(self.c, "life")), 1)

        cls = next(c for c in vars(barter).values()
                   if isinstance(c, type) and "finish" in c.__dict__ and "offer" in c.__dict__)
        trade = mock.Mock()
        ticket = G.tickets_of(self.c, "life")[0]
        gift = create_object("typeclasses.items.GameItem", key="a copper", location=self.other)
        trade.part_a, trade.part_b = self.c, self.other
        trade.part_a_offers, trade.part_b_offers = [ticket], [gift]
        trade.trade_started = True
        trade.cmdset = None
        with mock.patch.object(cls, "__init__", lambda self, *a, **k: None):
            real = cls.__new__(cls)
        for attr in ("part_a", "part_b", "part_a_offers", "part_b_offers", "trade_started"):
            setattr(real, attr, getattr(trade, attr))
        real.part_a_accepted = real.part_b_accepted = True
        self.assertFalse(cls.finish(real))
        self.assertEqual(ticket.location, self.c)
        self.assertEqual(gift.location, self.other)

    def test_free_reincarnation_ticket(self):
        from world import races

        self.c.db.level = 80
        self.c.db.xp = 5_000_000
        self.c.db.free_reincarnation_portal_used = True
        G.award(self.c, "christmas")
        hall = races.ensure_hall_of_races()
        self.run_cmd("use", "reincarnation ticket")
        self.assertEqual(self.c.db.race, "Human")
        self.assertEqual(len(G.tickets_of(self.c, "reincarnation")), 1)
        self.run_cmd("use", "reincarnation ticket confirm")
        self.assertEqual(self.c.location, hall)
        self.assertEqual(self.c.db.race, races.GHOST)
        self.assertEqual(self.c.db.level, 80)
        self.assertEqual(G.tickets_of(self.c, "reincarnation"), [])
        self.assertEqual(len(G.tickets_of(self.c, "life")), 1)

    def test_birthday_mail_waits_until_collected(self):
        self.set_created(self.c, day(2026, 6, 3))
        self.date = day(2027, 6, 2)
        self.assertEqual(G.check_birthday(self.c), 0)
        self.date = day(2027, 6, 3)
        self.assertEqual(G.check_birthday(self.c), 1)
        self.assertEqual(G.check_birthday(self.c), 0)
        self.assertEqual(G.tickets_of(self.c), [])
        parcel = G.pending(self.c)[0]
        msg = Msg.objects.get(id=parcel["mail"])
        self.assertIn(self.c, list(msg.db_receivers_objects.all()))
        self.assertTrue(msg.tags.has("new", category="mail"))

        # Deleting the notification does not delete the parcel.
        msg.delete()
        self.date = day(2028, 1, 5)
        self.messages.clear()
        G.on_login(self.c)
        self.assertEqual(len(self.messages), 1)
        self.assertIn("waiting", self.messages[0])
        self.run_cmd("collect")
        self.assertEqual(len(G.pending(self.c)), 1)
        self.c.location = self.bank
        self.run_cmd("collect")
        self.assertEqual(G.pending(self.c), [])
        self.assertEqual(len(G.tickets_of(self.c, "life")), 1)
        self.assertEqual(len([o for o in self.c.contents if o.db.holm_gift == "birthday"]), 3)
        self.run_cmd("collect")
        self.assertEqual(len(G.tickets_of(self.c, "life")), 1)

    def test_missed_birthdays_and_mail_collection(self):
        self.set_created(self.c, day(2024, 2, 29))
        self.date = day(2025, 2, 27)
        self.assertEqual(G.check_birthday(self.c), 0)
        self.date = day(2025, 2, 28)
        self.assertEqual(G.check_birthday(self.c), 1)
        self.date = day(2028, 2, 28)
        self.assertEqual(G.check_birthday(self.c), 2)
        self.date = day(2028, 2, 29)
        self.assertEqual(G.check_birthday(self.c), 1)
        self.assertEqual([p["year"] for p in G.pending(self.c)], [2025, 2026, 2027, 2028])
        self.c.location = self.bank
        with mock.patch.object(type(self.acc), "options", new=mock.Mock(get=mock.Mock(return_value=datetime.timezone.utc)), create=True):
            self.run_cmd("mail")
        self.assertEqual(G.pending(self.c), [])
        self.assertEqual(len(G.tickets_of(self.c, "life")), 4)

    def test_birthday_command_is_read_only(self):
        self.set_created(self.c, day(2026, 12, 31))
        self.date = day(2027, 12, 31)
        self.run_cmd("birthday", "01-01")
        self.assertEqual(G.created_date(self.c), day(2026, 12, 31))
        self.assertIn("cannot be changed", self.text())
        self.assertIn("Today is your birthday", self.text())
        self.assertIn("waiting", self.text())

    def test_commands_registered(self):
        keys = {c.key for c in CharacterCmdSet()}
        for key in ("christmas", "tickets", "birthday", "collect", "giftadmin"):
            self.assertIn(key, keys)

    def test_dialogue(self):
        self.assertGreaterEqual(len(set(SANTA)), 20)
        self.assertGreaterEqual(len(set(POSTMASTER)), 20)
        for line in SANTA + POSTMASTER:
            self.assertNotIn("|", line)
            self.assertNotIn(chr(0x2014), line)
            self.assertNotIn(chr(0x2013), line)
