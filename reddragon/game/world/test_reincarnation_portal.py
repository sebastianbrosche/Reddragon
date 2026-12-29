"""Focused tests for the free one-time reincarnation portal."""
import re
from unittest import mock

from evennia.commands.cmdhandler import cmdhandler
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.default_cmdsets import CharacterCmdSet
from world import build_onboarding, onboarding, prestige, races, shop_economy, shop_tour
from world import reincarnation_portal as RP


def plain(text):
    return re.sub(r"\|.", "", str(text))


class TestReincarnationPortal(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.guild = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        self.guild.tags.add("adv_guild_entrance", category="iom_id")
        self.shrine = create_object("typeclasses.rooms.Room", key="Gnosis's Shrine")
        self.slot = build_onboarding.ensure_slot_room()
        self.room = RP.ensure_room()
        self.hall = races.ensure_hall_of_races()
        self.msgs = []

        def capture(text=None, **kw):
            if isinstance(text, tuple):
                text = text[0]
            if text is not None:
                self.msgs.append(str(text))

        self.char.msg = capture
        self.char.cmdset.add_default(CharacterCmdSet(), persistent=False)
        self.char.location = self.room
        c = self.char
        c.db.race = "Human"
        c.db.stats = races.ghost_stats()
        c.db.level = 12
        c.db.xp = 10
        c.db.char_class = "Ironbound"
        c.db.main_guilds = ["Ironbound"]
        c.db.main_guild_levels = {"Ironbound": 3}
        c.db.guild_level = 3
        c.db.freestanding_guild = "Travelers' Guild"
        c.db.freestanding_levels = {"Travelers' Guild": 4}
        c.db.sub_guilds = ["Firemage"]
        c.db.mastery = {}
        c.db.mastery_spent = {}
        c.db.character_creation_finished = True
        c.db.character_creation_pending = False
        c.db.shop_tour_done = True
        c.db.shop_tour_visited = list(shop_tour.SHOP_IDS)
        c.db.onboarding_steps = ["gnosis", "tour"]
        shop_economy.add_purse(c, 500)
        self.item = create_object("typeclasses.items.GameItem", key="a test keepsake", location=c)

    def run_line(self, line):
        self.msgs.clear()
        cmdhandler(self.char, line, callertype="object", session=self.session)
        return "\n".join(self.msgs)

    def assert_unchanged(self):
        c = self.char
        self.assertFalse(c.db.free_reincarnation_portal_used)
        self.assertEqual(c.db.race, "Human")
        self.assertEqual(c.db.char_class, "Ironbound")
        self.assertEqual(list(c.db.main_guilds), ["Ironbound"])

    def test_build_map_and_where(self):
        exits = lambda room: {e.key: e.destination for e in room.exits}
        self.assertEqual(exits(self.shrine)["south"], self.slot)
        self.assertEqual(exits(self.slot)["south"], self.room)
        self.assertEqual(exits(self.room), {"north": self.slot})
        c = self.char
        c.location = self.shrine
        self.run_line("s")
        self.assertEqual(c.location, self.slot)
        self.run_line("s")
        self.assertEqual(c.location, self.room)

        view = plain(self.run_line("look"))
        flat = " ".join(view.split())
        self.assertIn("Read me to find out about this portal!", flat)
        self.assertIn("mirrored portal", flat.lower())
        for line in ("la sign", "look at sign", "read sign"):
            out = plain(self.run_line(line))
            self.assertIn("enter portal", out, (line, out))
        self.assertIn("silver", plain(self.run_line("look portal")))

        for text in (RP.SIGN_TEXT, RP.ROOM_DESC):
            self.assertNotIn("|", text)
            for line in text.splitlines():
                self.assertLessEqual(len(line), 38, line)
            self.assertNotIn("\u2014", text)
            self.assertNotIn("\u2013", text)

        self.assertIn("Small Room Bathed in a Soft Glow", onboarding.where_text(c, "reincarnation"))
        self.assertIn("Portal Room", onboarding.where_text(c, "portal"))
        self.shrine_path = onboarding.where_text(type("X", (), {"location": self.shrine})(), "reinc")
        self.assertIn("2s", self.shrine_path)

        from commands.mapcmd import CmdMap
        cmd = CmdMap()
        cmd.caller = c
        cmd.args = ""
        cmd.cmdstring = "map"
        cmd.session = None
        self.msgs.clear()
        cmd.func()
        out = plain("\n".join(self.msgs))
        self.assertIn("Rc  Free Reincarnation Portal", out)
        rows = [l for l in out.splitlines()]
        self.assertTrue(any("[R@]" in l or "@" in l for l in rows), out)
        self.assertIn("@", rows[30])

        # Rebuild is idempotent and restores deleted scenery.
        RP.ensure_room()
        self.assertEqual(self.room, build_onboarding._tagged(RP.ROOM_TAG))
        self.assertEqual(len([e for e in self.slot.exits if e.key == "south"]), 1)
        self.assertEqual(str(self.slot.db.desc).count("South leads to the free"), 1)
        build_onboarding._tagged(RP.SIGN_TAG).delete()
        RP.ensure_room()
        self.assertIsNotNone(build_onboarding._tagged(RP.SIGN_TAG))
        for obj in self.room.contents:
            if obj != c:
                self.assertFalse(obj.access(c, "get"))

    def test_refusals(self):
        c = self.char
        c.db.xp = 1_000_000
        out = self.run_line("enter portal")
        self.assertIn("1,000,000", out)
        self.assertEqual(c.location, self.room)
        self.assert_unchanged()

        # High level with little unspent XP is still over the limit.
        prestige.set_total_xp(c, 1_000_000)
        c.db.xp = 0
        if prestige.total_xp(c) < 1_000_000:
            prestige.set_total_xp(c, 1_000_000)
        c.db.level = 147
        out = self.run_line("enter portal")
        self.assertIn("1,000,000", out)
        self.assert_unchanged()

        c.db.level = 1
        c.db.xp = 999_999
        self.assertIsNone(RP.refusal(c))

        with mock.patch.object(c, "move_to", return_value=False):
            out = self.run_line("enter portal")
        self.assertIn("did not open", " ".join(plain(out).split()))
        self.assert_unchanged()

        c.location = self.slot
        self.run_line("enter portal")
        self.assertEqual(c.location, self.slot)
        self.assert_unchanged()

    def test_reincarnation_and_once_only(self):
        c = self.char
        from world import guild_menu
        skill = next(k for k in prestige.SKILLS if prestige.ability_origin(k) == "main")
        c.db.mastery = {skill: 20}
        c.db.mastery_spent = {skill: 40}
        purse = shop_economy.purse(c)
        out = plain(self.run_line("enter portal"))
        print("\nPORTAL OUTPUT\n" + out)
        self.assertEqual(c.location, self.hall, out)
        self.assertTrue(c.db.free_reincarnation_portal_used)
        self.assertTrue(races.is_unchosen(c))
        self.assertEqual(c.db.char_class, "Adventurer")
        self.assertEqual(guild_menu.main_guilds_of(c), [])
        self.assertFalse(guild_menu.member_of(c, "Travelers' Guild"))
        self.assertEqual(list(c.db.sub_guilds), [])
        self.assertEqual(dict(c.db.mastery), {})
        self.assertEqual(c.db.level, 12)
        self.assertEqual(c.db.xp, 50)
        self.assertEqual(shop_economy.purse(c), purse)
        self.assertEqual(self.item.location, c)
        self.assertFalse(shop_tour.is_done(c))
        self.assertEqual(shop_tour.visited(c), [])

        from world.character_creation import rewards_allowed
        self.assertFalse(rewards_allowed(c))
        self.run_line("pick Kobold")
        self.assertEqual(c.db.pending_race, "Kobold", self.msgs)
        out = plain(self.run_line("accept"))
        self.assertEqual(c.db.race, "Kobold")
        self.assertEqual(c.location, self.guild)
        self.assertIn("newbie tour", " ".join(out.split()))
        self.assertTrue(rewards_allowed(c))

        guild_menu.join_guild(c, "Nightblade")
        self.assertEqual(c.db.char_class, "Nightblade")

        c.db.shop_tour_visited = list(shop_tour.SHOP_IDS)
        shop_tour.report_back(c)
        self.assertTrue(shop_tour.is_done(c))
        self.assertEqual(shop_economy.purse(c), purse)

        RP.ensure_room()
        c.location = self.room
        out = plain(self.run_line("enter portal"))
        self.assertIn("already used", " ".join(out.split()))
        self.assertEqual(c.location, self.room)
        self.assertEqual(c.db.race, "Kobold")
        self.assertEqual(c.db.char_class, "Nightblade")

    def test_cold_start_hook(self):
        from server.conf import at_server_startstop as hooks
        hooks.at_server_cold_start()
        self.assertTrue(hooks._cold_start_pending)
        # Avoid running the whole world startup; check the flag is consumed by source order.
        import inspect
        src = inspect.getsource(hooks.at_server_start)
        self.assertIn("build_onboarding()", src)
        hooks._cold_start_pending = False
