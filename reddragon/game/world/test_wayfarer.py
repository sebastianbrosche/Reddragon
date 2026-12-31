"""Tests for the Wayfarer guild deepening (31 Dec 2026).

Run: cd game && evennia test --settings settings.py world.test_wayfarer
No em dashes or en dashes.
"""

import time
from unittest import mock

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import wayfarer as W
from world import guild_menu as GM


def make_wayfarer(char, level, path=None):
    char.db.char_class = "Wayfarer"
    char.db.main_guilds = ["Wayfarer"]
    char.db.main_guild_levels = {"Wayfarer": level}
    char.db.guild_level = level
    char.db.level = max(level, 1)
    char.db.sp = 5000
    char.db.max_sp = 5000
    char.db.hp = 100
    char.db.max_hp = 100
    if path:
        char.db.wayfarer_path = path


class WayfarerOrderTest(EvenniaTest):
    def test_acrobat_order_matches_iom(self):
        rows = [ab for ab, lvl in W.unlock_table("bard") if lvl <= 20]
        iom = ["light", "attack", "darkness", "sleight of hand", "punch",
               "piercing weapons", "honor of the gods", "essence eye",
               "leaping attack", "acrobat stance", "stealth", "limber up",
               "trick punch", "tumbling"]
        positions = [rows.index(x) for x in iom]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(W.unlock_level("light"), 1)
        self.assertEqual(W.unlock_level("attack"), 1)

    def test_bard_order_matches_iom(self):
        rows = [ab for ab, lvl in W.unlock_table("bard")]
        iom = ["storytelling", "disillusionment", "eye of the beholder",
               "song of the streets", "demoralize", "legend of arabidopsis",
               "grithmals chant", "hymn to mitra", "song of sinbad",
               "mithrens warsong", "epic of endowment", "song of spirit",
               "hymn of honor", "recent performances", "history"]
        positions = [rows.index(x) for x in iom]
        self.assertEqual(positions, sorted(positions))

    def test_party_song_around_30(self):
        self.assertEqual(W.unlock_level("hymn of rawknrhol"), 30)

    def test_bartender_order(self):
        rows = [ab for ab, lvl in W.unlock_table("bard")]
        iom = ["appraisal", "drink of inspiration", "hearty feast", "putrid drink",
               "drink of motivation", "foul drink", "bartering", "bartending"]
        positions = [rows.index(x) for x in iom]
        self.assertEqual(positions, sorted(positions))
        self.assertGreater(W.unlock_level("appraisal"), W.unlock_level("history"))

    def test_cosmologist_borrowed_order(self):
        rows = [ab for ab, lvl in W.unlock_table("cosmologist")]
        nav = ["heavy weight", "mastery of navigation", "create navigation stone",
               "guild portal", "word of recall", "star recall", "relocate", "summon"]
        ench = ["identify", "shrink weapon", "enlarge weapon", "mystifying levitation",
                "flame coating", "weapon enchanting", "freezing touch",
                "remove enchantment", "armor enchanting", "strengthen armor",
                "empower weapon", "enchant armor", "protect armor"]
        for seq in (nav, ench):
            positions = [rows.index(x) for x in seq]
            self.assertEqual(positions, sorted(positions))
        self.assertGreater(W.unlock_level("create enchantment stone"), W.unlock_level("protect armor"))

    def test_menu_uses_wayfarer_table(self):
        rows = GM.guild_abilities("Wayfarer")
        self.assertEqual(rows[:2], [("light", 1), ("attack", 1)])
        self.assertIn(("tumbling", 20), rows)

    def test_no_dashes(self):
        import inspect
        src = inspect.getsource(W)
        self.assertNotIn("\u2014", src)
        self.assertNotIn("\u2013", src)


class WayfarerPlayTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.bard = self.char1
        self.bard.key = "playbot_wayfarer"
        self.friend = self.char2
        self.friend.key = "playbot_friend"
        make_wayfarer(self.bard, 30, "bard")
        self.msgs = []
        self.bard.msg = lambda text=None, **kw: self.msgs.append(str(text))

    def test_path_choice(self):
        self.bard.db.wayfarer_path = None
        make_wayfarer(self.bard, 4)
        self.assertIn("opens", W.choose_path(self.bard, "bard"))
        make_wayfarer(self.bard, 10)
        self.assertIn("choose", W.choose_path(self.bard, "cosmologist").lower())
        self.assertEqual(W.path_of(self.bard), "cosmologist")
        self.assertFalse(W.knows(self.bard, "eye of the beholder"))

    def test_single_song_and_refresh(self):
        handled, msg = W.sing(self.bard, "eye of the beholder playbot_friend")
        self.assertTrue(handled)
        self.assertEqual(len(W.active_songs(self.friend)), 1)
        out = W.refresh_songs(self.bard)
        self.assertIn("refresh", out)

    def test_party_song_hits_room_party(self):
        handled, msg = W.sing(self.bard, "hymn of rawknrhol")
        self.assertTrue(handled)
        self.assertGreater(W.blades_bonus(self.bard), 0)

    def test_party_song_locked_before_30(self):
        make_wayfarer(self.bard, 20, "bard")
        handled, msg = W.sing(self.bard, "hymn of rawknrhol")
        self.assertIn("guild level 30", msg)

    def test_brew_and_sell_value(self):
        make_wayfarer(self.bard, 40, "bard")
        out = W.brew(self.bard, "inspiration")
        self.assertIn("inspiration", out)
        flask = [o for o in self.bard.contents if getattr(o.db, "wayfarer_drink", None)][0]
        from world import evennia_systems
        self.assertGreater(evennia_systems.sell_value(flask), 0)
        msg = W.drink_item(self.friend, flask)
        self.assertIn("inspiration", msg)

    def test_fragile_agile(self):
        make_wayfarer(self.bard, 3)
        self.assertGreater(W.acrobat_dodge_bonus(self.bard), 0)
        self.assertGreater(W.acrobat_taken_mult(self.bard), 1.0)


class WayfarerCosmoTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.c = self.char1
        self.c.key = "playbot_cosmo"
        make_wayfarer(self.c, 60, "cosmologist")

    def item(self, name, weapon=True):
        obj = create_object("typeclasses.items.GameItem", key=name, location=self.c)
        obj.db.category = "weapon" if weapon else "armor"
        return obj

    def test_enchant_slots_do_not_stack(self):
        sword = self.item("a test sword")
        self.assertIn("flame coating", W.enchant_item(self.c, sword, "flame coating"))
        again = W.enchant_item(self.c, sword, "freezing touch")
        self.assertIn("already", again)
        self.assertIn("empower weapon", W.enchant_item(self.c, sword, "empower weapon"))
        slots = W.active_enchants(sword)
        self.assertEqual(set(slots), {"coating", "power"})
        self.assertFalse(slots["power"]["permanent"])

    def test_temporary_expires(self):
        sword = self.item("a test blade")
        W.enchant_item(self.c, sword, "empower weapon")
        self.assertEqual(W.active_enchants(sword, now=time.time() + W.TEMP_ENCHANT_SECONDS + 5), {})

    def test_permanent_only_late(self):
        self.assertFalse(W.knows(self.c, "create enchantment stone"))
        make_wayfarer(self.c, 80, "cosmologist")
        self.assertTrue(W.knows(self.c, "create enchantment stone"))

    def test_lodestone_and_locked_room(self):
        out = W.make_lodestone(self.c, "")
        self.assertIn("lodestone", out)
        stone = [o for o in self.c.contents if getattr(o.db, "is_lodestone", False)][0]
        self.assertEqual(stone.db.charges, 3)
        with mock.patch("world.room_lock.can_recall_out", return_value=(False, "locked")):
            self.assertFalse(W._teleport(self.c, self.room2, "x"))
        self.assertEqual(self.c.location, self.room1)

    def test_bard_cannot_use_cosmo(self):
        make_wayfarer(self.c, 60, "bard")
        self.assertFalse(W.knows(self.c, "identify"))
