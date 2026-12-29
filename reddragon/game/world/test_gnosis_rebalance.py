"""
Targeted tests for the Gnosis newbie XP and gold rebalance (29 Dec 2026).

- Gnosis newbie monsters sit on the canonical XP curve (L1 120 to 130, L2 185,
  L3 303), and Ember Kiln plus Frost Hollow are Level 4 to 5 (422 / 540).
- Every risen undead uses the 115 + 15 * level XP rule.
- Beast and vermin kills leave a sellable body part worth 40 to 60 gold.
- Sisong, Gnosis's sister, buys parts in the Newbie Guild Entrance.
- Gnosis's Shop Tour pays 2,000 gold once.
"""

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest, EvenniaCommandTest

from commands import combat as combatcmd
from commands import equipment as eq
from commands import quests as questcmd
from commands import systems
from world import beast_parts as BP
from world import combat
from world import corpse_ecosystem
from world import gnosis
from world import gnosis_nudge
from world import monsters
from world import shop_economy as SE
from world import shop_tour
from world import sisong


def _used_mobs():
    out = {}
    for area in gnosis.NEWBIE_AREAS:
        for room in area["rooms"]:
            for mob_id in room.get("mobs", []):
                out.setdefault(area["id"], []).append(mob_id)
    return out


class TestGnosisXpCurve(EvenniaTest):
    def test_every_gnosis_mob_is_on_the_curve(self):
        for area_id, mobs in _used_mobs().items():
            for mob_id in mobs:
                spec = gnosis.NEWBIE_MOBS[mob_id]
                lvl = int(spec["level"])
                xp = int(spec["xp"])
                if area_id in ("ember_kiln", "frost_hollow"):
                    self.assertIn(lvl, (4, 5), mob_id)
                    self.assertEqual(xp, {4: 422, 5: 540}[lvl], mob_id)
                    continue
                self.assertIn(lvl, (1, 2, 3), mob_id)
                if lvl == 1:
                    self.assertTrue(120 <= xp <= 130, "%s xp %d" % (mob_id, xp))
                elif lvl == 2:
                    self.assertEqual(xp, 185, mob_id)
                else:
                    self.assertEqual(xp, 303, mob_id)

    def test_hard_areas_have_both_level_4_and_5_and_tougher_stats(self):
        for area in gnosis.NEWBIE_AREAS:
            if area["id"] not in ("ember_kiln", "frost_hollow"):
                continue
            self.assertEqual(area["level_band"], "4-5")
            levels = set()
            for room in area["rooms"]:
                for mob_id in room.get("mobs", []):
                    spec = gnosis.NEWBIE_MOBS[mob_id]
                    levels.add(int(spec["level"]))
                    self.assertGreaterEqual(int(spec["dmg_min"]), 4, mob_id)
                    self.assertGreaterEqual(int(spec["hp"]), 40, mob_id)
            self.assertEqual(levels, {4, 5}, area["id"])

    def test_spawned_live_mob_gets_curve_xp_and_sync_updates_old_ones(self):
        gnosis.ensure_gnosis_and_newbie_areas()
        mobs = [
            m for m in gnosis.ObjectDB.objects.filter(db_typeclass_path__iendswith="Monster")
            if getattr(m.db, "newbie_area_id", None)
        ]
        self.assertGreater(len(mobs), 1000)
        target = mobs[0]
        spec = gnosis.NEWBIE_MOBS[target.db.monster_id]
        self.assertEqual(int(target.db.xp_reward), int(spec["xp"]))
        # Simulate an old spawn with stale numbers.
        target.db.xp_reward = 30
        target.db.level = 1
        self.assertTrue(gnosis.sync_newbie_mob_stats(target, spec))
        self.assertEqual(int(target.db.xp_reward), int(spec["xp"]))
        self.assertEqual(int(target.db.level), int(spec["level"]))


class TestRisenUndeadXp(EvenniaTest):
    def _risen(self, key, xp, reanimated=True):
        mob = create_object("typeclasses.monsters.Monster", key=key, location=self.room1)
        mob.db.is_monster = True
        mob.db.is_undead = True
        mob.db.is_reanimated = reanimated
        mob.db.level = 1
        mob.db.xp_reward = xp
        return mob

    def test_formula(self):
        self.assertEqual(corpse_ecosystem.risen_undead_xp(1), 130)
        self.assertEqual(corpse_ecosystem.risen_undead_xp(3), 160)
        self.assertEqual(corpse_ecosystem.risen_undead_xp(99), corpse_ecosystem.RISEN_XP_CAP)

    def test_new_risen_ghoul_gets_130(self):
        corpse = create_object("typeclasses.monsters.Corpse", key="corpse of fox", location=self.room1)
        corpse.db.is_corpse = True
        corpse.db.short_name = "fox"
        corpse.db.mob_level = 1
        mob = corpse_ecosystem.reanimate_corpse(corpse)
        self.assertIsNotNone(mob)
        self.assertGreaterEqual(int(mob.db.xp_reward), 130)

    def test_sync_bumps_old_risen_undead(self):
        old = [
            self._risen("ghoul fox", 35),
            self._risen("skeletal runt", 40),
            self._risen("undead hare", 30),
            self._risen("ghostly crab", 30),
            self._risen("zombie caterpillar", 30),
        ]
        fixed = corpse_ecosystem.sync_risen_undead_xp()
        self.assertGreaterEqual(fixed, 5)
        for mob in old:
            self.assertEqual(int(mob.db.xp_reward), 130, mob.key)


class PartBase(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        SE.register_goods()
        self.char1.db.gold = 0
        self.char1.db.silver = 0
        self.char1.db.reputation = 0

    def beast(self, key="barn rat", monster_id="barn_rat", sentient=False, anatomy="quadruped"):
        mob = create_object("typeclasses.monsters.Monster", key=key, location=self.room1)
        mob.db.is_monster = True
        mob.db.short_name = key
        mob.db.monster_id = monster_id
        mob.db.sentient = sentient
        mob.db.anatomy_profile = anatomy
        mob.db.level = 1
        mob.db.hp = 0
        mob.db.max_hp = 10
        return mob


class TestBeastParts(PartBase):
    def test_pool_has_20_plus_parts_selling_40_to_60(self):
        self.assertGreaterEqual(len(BP.PARTS), 20)
        for pid, (key, base, weight, desc) in BP.PARTS.items():
            price = SE.sell_price(self.char1, base)
            self.assertTrue(40 <= price <= 60, "%s sells for %d" % (pid, price))

    def test_species_get_fitting_parts(self):
        want = {
            "barn_rat": "rat_tail", "stray_pup": "wolf_pelt", "potting_spider": "spider_fang",
            "cave_bat": "bat_wing", "ash_beetle": "beetle_shell", "mossy_slime": "slime_jelly",
            "termite_soldier": "termite_mandible", "shore_crab": "crab_claw",
        }
        for mid, part in want.items():
            mob = self.beast(mid.replace("_", " "), mid)
            self.assertEqual(BP.part_for_monster(mob), part, mid)

    def test_every_gnosis_beast_has_a_part_and_sentient_do_not(self):
        parts = set()
        for mobs in _used_mobs().values():
            for mob_id in set(mobs):
                spec = gnosis.NEWBIE_MOBS[mob_id]
                mob = self.beast(spec["key"], mob_id, spec["sentient"], spec["anatomy"])
                part = BP.part_for_monster(mob)
                if spec["sentient"]:
                    self.assertIsNone(part, mob_id)
                else:
                    self.assertIn(part, BP.PARTS, mob_id)
                    parts.add(part)
        self.assertGreaterEqual(len(parts), 20)

    def test_kill_leaves_part_in_corpse_and_loot_takes_it(self):
        mob = self.beast()
        corpse = monsters.drop_corpse(mob)
        parts = [o for o in corpse.contents if getattr(o.db, "beast_part", False)]
        self.assertEqual(len(parts), 1)
        self.assertEqual(parts[0].key, "a rat tail")
        out = self.call(combatcmd.CmdLoot(), "")
        self.assertIn("rat tail", out)
        self.assertIn(parts[0], self.char1.contents)

    def test_autoloot_takes_part(self):
        mob = self.beast()
        corpse = monsters.drop_corpse(mob)
        self.char1.db.autoloot = True
        corpse_ecosystem.after_kill(self.char1, corpse)
        self.assertTrue(any(getattr(o.db, "beast_part", False) for o in self.char1.contents))

    def test_general_store_buys_part_for_40_to_60(self):
        merchant = create_object("typeclasses.cityfolk.CityNPC", key="Merchant Bram", location=self.room1)
        merchant.db.system_role = "merchant"
        merchant.db.buys = True
        merchant.db.sells = []
        part = BP.make_part("rat_tail", self.char1)
        before = SE.purse(self.char1)
        out = self.call(systems.CmdSell(), "tail")
        gained = SE.purse(self.char1) - before
        self.assertTrue(40 <= gained <= 60, out)
        self.assertIsNone(type(part).objects.filter(pk=part.pk).first())

    def test_sell_all_sells_parts_but_not_kept_parts(self):
        merchant = create_object("typeclasses.cityfolk.CityNPC", key="Merchant Bram", location=self.room1)
        merchant.db.system_role = "merchant"
        merchant.db.buys = True
        merchant.db.sells = []
        a = BP.make_part("wolf_pelt", self.char1)
        b = BP.make_part("spider_fang", self.char1)
        kept = BP.make_part("bat_wing", self.char1)
        kept.db.kept = True
        before = SE.purse(self.char1)
        self.call(systems.CmdSell(), "all")
        gained = SE.purse(self.char1) - before
        self.assertTrue(80 <= gained <= 120, gained)
        self.assertIsNotNone(type(kept).objects.filter(pk=kept.pk).first())
        self.assertIsNone(type(a).objects.filter(pk=a.pk).first())
        self.assertIsNone(type(b).objects.filter(pk=b.pk).first())


class TestSisong(PartBase):
    def setUp(self):
        super().setUp()
        self.room1.key = "Newbie Guild Entrance"
        self.sisong = sisong.ensure_sisong()

    def test_sisong_stands_in_newbie_guild_with_desc(self):
        self.assertIsNotNone(self.sisong)
        self.assertEqual(self.sisong.location, self.room1)
        self.assertIn("sister", self.sisong.db.desc)
        self.assertTrue(sisong.is_sisong(self.sisong))
        self.assertIs(sisong.ensure_sisong(), self.sisong)

    def test_buy_remarks_pool(self):
        self.assertGreaterEqual(len(sisong.BUY_REMARKS), 20)
        self.assertEqual(len(set(sisong.BUY_REMARKS)), len(sisong.BUY_REMARKS))
        self.assertTrue(any("Gnosis" in r for r in sisong.BUY_REMARKS))

    def test_sell_part_to_sisong_pays_40_to_60_with_remark(self):
        BP.make_part("cat_whiskers", self.char1)
        before = SE.purse(self.char1)
        out = self.call(systems.CmdSell(), "whiskers")
        gained = SE.purse(self.char1) - before
        self.assertTrue(40 <= gained <= 60, out)
        self.assertIn("Sisong", out)

    def test_sisong_refuses_non_parts(self):
        sword = create_object("typeclasses.items.GameItem", key="Iron dagger", location=self.char1)
        sword.db.value = 35
        out = self.call(systems.CmdSell(), "dagger")
        self.assertIn("only buy beast parts", out)
        self.assertIn(sword, self.char1.contents)

    def test_sell_all_at_sisong_sells_only_unkept_parts(self):
        a = BP.make_part("rat_tail", self.char1)
        b = BP.make_part("wolf_pelt", self.char1)
        kept = BP.make_part("crab_claw", self.char1)
        kept.db.kept = True
        sword = create_object("typeclasses.items.GameItem", key="Iron dagger", location=self.char1)
        sword.db.value = 35
        before = SE.purse(self.char1)
        self.call(systems.CmdSell(), "all")
        gained = SE.purse(self.char1) - before
        self.assertTrue(80 <= gained <= 120, gained)
        self.assertIn(kept, self.char1.contents)
        self.assertIn(sword, self.char1.contents)
        self.assertIsNone(type(a).objects.filter(pk=a.pk).first())
        self.assertIsNone(type(b).objects.filter(pk=b.pk).first())

    def test_list_and_value(self):
        BP.make_part("rat_tail", self.char1)
        BP.make_part("rat_tail", self.char1)
        BP.make_part("spider_fang", self.char1)
        out = self.call(systems.CmdList(), "")
        self.assertIn("Sisong buys beast parts", out)
        self.assertIn("rat tail", out)
        self.assertIn("x2", out)
        for line in out.splitlines():
            if line[:2].strip().isdigit() or line.startswith(" #"):
                self.assertLessEqual(SE.visible_len(line), 38, repr(line))
        out = self.call(systems.CmdValue(), "fang")
        self.assertIn("50 gold", out)
        out = self.call(systems.CmdValue(), "")
        self.assertIn("Value what", out)


class TestShopTour(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        gnosis.ensure_gnosis_and_newbie_areas()
        self.gnosis = gnosis.get_gnosis()
        self.char1.db.gold = 0
        self.char1.db.silver = 0
        # Skip the one time 50 silver starter purse so the reward is exact.
        self.char1.db.starter_purse_given = True

    def _room(self, rid):
        from evennia.utils.search import search_object_by_tag

        found = search_object_by_tag(key=rid, category="illium_id")
        if found:
            return found[0]
        room = create_object("typeclasses.rooms.Room", key=rid)
        room.db.illium_id = rid
        return room

    def test_tour_pays_2000_once(self):
        self.char1.move_to(self.gnosis.location, quiet=True)
        out = self.call(questcmd.CmdTalk(), "gnosis quest")
        self.assertIn("2,000 gold", out)
        for rid in ("landmark_gen", "landmark_ar", "landmark_ap", "landmark_rs", "landmark_toy"):
            self.char1.move_to(self._room(rid), quiet=True)
        self.assertEqual(len(shop_tour.visited(self.char1)), 5)
        # Not finished until Sisong's stop is visited.
        self.char1.move_to(self.gnosis.location, quiet=True)
        self.call(questcmd.CmdTalk(), "gnosis")
        self.assertEqual(SE.purse(self.char1), 0)
        self.char1.move_to(sisong.find_room(), quiet=True)
        self.assertEqual(len(shop_tour.visited(self.char1)), 6)
        self.char1.move_to(self.gnosis.location, quiet=True)
        out = self.call(questcmd.CmdTalk(), "gnosis")
        self.assertIn("Quest Complete", out)
        self.assertEqual(SE.purse(self.char1), 2000)
        self.call(questcmd.CmdTalk(), "gnosis")
        self.assertEqual(SE.purse(self.char1), 2000)
        log = self.call(questcmd.CmdQuests(), "")
        self.assertIn("Shop Tour: completed", log)

    def test_quest_log_shows_progress(self):
        self.char1.move_to(self._room("landmark_gen"), quiet=True)
        log = self.call(questcmd.CmdQuests(), "")
        self.assertIn("Shop Tour: active (1 of 6 stops found)", log)


class TestGnosisNudge(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        gnosis.ensure_gnosis_and_newbie_areas()
        sisong.ensure_sisong()
        self.guild = sisong.find_room()
        self.char1.location.db.area_id = "circus"

    def _parts(self, n, pid="rat_tail"):
        return [BP.make_part(pid, self.char1) for _ in range(n)]

    def test_pool_and_seed_spirit(self):
        self.assertGreaterEqual(len(gnosis_nudge.NUDGES), 20)
        self.assertEqual(len(set(gnosis_nudge.NUDGES)), len(gnosis_nudge.NUDGES))
        for line in gnosis_nudge.NUDGES:
            self.assertIn("{count}", line)
            self.assertIn("{part}", line)
            self.assertIn("Sisong", line)
            self.assertNotIn(chr(0x2014), line)
            self.assertNotIn(chr(0x2013), line)

    def test_entering_guild_nudges_with_real_part_and_count(self):
        self._parts(4)
        # Picking the parts up may already have nudged, so clear that cooldown.
        self.char1.attributes.remove(gnosis_nudge.ATTR_LAST)
        self.char1.msg = lambda text=None, **kw: seen.append(text)
        seen = []
        self.char1.move_to(self.guild, quiet=True)
        self.assertIsNone(gnosis_nudge.maybe_nudge(self.char1, reason="pickup"))
        self.char1.move_to(gnosis.get_shrine(), quiet=True)
        text = "\n".join(str(t[0] if isinstance(t, tuple) else t) for t in seen)
        text = " ".join(text.split())
        self.assertIn("4 rat tails", text)
        self.assertIn("Sisong", text)

    def test_needs_three_parts_and_respects_cooldown(self):
        self._parts(2)
        self.assertIsNone(gnosis_nudge.maybe_nudge(self.char1, reason="pickup"))
        self._parts(1)
        # The third pickup may already have nudged. Reset so this checks the cooldown clock.
        self.char1.attributes.remove(gnosis_nudge.ATTR_LAST)
        line = gnosis_nudge.maybe_nudge(self.char1, reason="pickup", now=1000.0)
        self.assertIsNotNone(line)
        # Lines are random: some say "3 rat tails", others "rat tails there. 3, to be exact".
        self.assertIn("rat tails", line)
        self.assertIn("3", line)
        self.assertIsNone(gnosis_nudge.maybe_nudge(self.char1, reason="pickup", now=1200.0))
        self.assertIsNotNone(gnosis_nudge.maybe_nudge(self.char1, reason="pickup", now=1601.0))

    def test_pickup_hook_fires_on_inventory_gain(self):
        self._parts(2)
        self.char1.msg = lambda text=None, **kw: seen.append(text)
        seen = []
        BP.make_part("wolf_pelt", self.char1)
        text = "\n".join(str(t[0] if isinstance(t, tuple) else t) for t in seen)
        text = " ".join(text.split())
        self.assertIn("Sisong", text)

    def test_muted_newbie_channel_gets_no_nudge(self):
        from world import channels

        chans = channels.ensure_default_channels()
        chan = chans.get("Newbie") if isinstance(chans, dict) else None
        if chan is None:
            from evennia.comms.models import ChannelDB
            chan = ChannelDB.objects.filter(db_key__iexact="Newbie").first()
        self.assertIsNotNone(chan)
        self._parts(3)
        target = self.char1.account or self.char1
        chan.mute(target)
        self.assertTrue(gnosis_nudge.newbie_tips_muted(self.char1))
        self.assertIsNone(gnosis_nudge.maybe_nudge(self.char1, reason="pickup"))

    def test_nudge_stops_after_first_sale_to_sisong(self):
        self._parts(3)
        self.char1.attributes.remove(gnosis_nudge.ATTR_LAST)
        self.assertIsNotNone(gnosis_nudge.maybe_nudge(self.char1, reason="pickup", now=1000.0))
        self.char1.move_to(self.guild, quiet=True)
        self.call(systems.CmdSell(), "tail")
        self.assertTrue(self.char1.db.sold_to_sisong)
        self._parts(4)
        self.assertIsNone(gnosis_nudge.maybe_nudge(self.char1, reason="pickup", now=9000.0))
        self.assertIsNone(gnosis_nudge.maybe_nudge(self.char1, reason="enter", now=99000.0))

    def test_sisong_answers_to_seesong(self):
        npc = sisong.ensure_sisong()
        aliases = [a.lower() for a in npc.aliases.all()]
        self.assertIn("seesong", aliases)
        self.assertIn("sister", aliases)

    def test_plural_forms(self):
        self.assertEqual(gnosis_nudge.plural("a rat tail", 3), "rat tails")
        self.assertEqual(gnosis_nudge.plural("a tuft of cat whiskers", 2), "tufts of cat whiskers")
        self.assertEqual(gnosis_nudge.plural("a hare foot", 2), "hare feet")


class TestCommaSpeedwalk(EvenniaTest):
    def _line(self, start, direction, alias, n):
        from evennia.utils.create import create_object

        rooms = []
        prev = start
        back = {"north": "south", "south": "north", "east": "west", "west": "east",
                "northeast": "southwest"}[direction]
        for i in range(n):
            room = create_object("typeclasses.rooms.Room", key="%s %d" % (direction, i))
            create_object("typeclasses.exits.Exit", key=direction, aliases=[alias],
                          location=prev, destination=room)
            create_object("typeclasses.exits.Exit", key=back, location=room, destination=prev)
            rooms.append(room)
            prev = room
        return rooms

    def _feed(self, raw):
        """Feed one raw input line through the game's own command parser and run it."""
        from commands.default_cmdsets import CharacterCmdSet
        from server.conf.cmdparser import cmdparser

        cmdset = CharacterCmdSet()
        cmdset.at_cmdset_creation()
        matches = cmdparser(raw, cmdset, self.char1)
        self.assertEqual(len(matches), 1, (raw, matches))
        cmd = matches[0][2]
        cmd.caller = self.char1
        cmd.cmdstring = matches[0][0]
        cmd.args = matches[0][1]
        cmd.raw_string = raw
        cmd.session = None
        cmd.cmdset = cmdset
        cmd.func()
        return cmd

    def test_parse_chains(self):
        from commands.speedwalk import parse_speedwalk_chain

        self.assertEqual(parse_speedwalk_chain("north, south, 3 west"),
                         [("north", 1), ("south", 1), ("west", 3)])
        self.assertEqual(parse_speedwalk_chain("n,s,3w"),
                         [("north", 1), ("south", 1), ("west", 3)])
        self.assertEqual(parse_speedwalk_chain("north,2 east, ne"),
                         [("north", 1), ("east", 2), ("northeast", 1)])
        self.assertEqual(parse_speedwalk_chain("2e, 3 w"), [("east", 2), ("west", 3)])
        self.assertIsNone(parse_speedwalk_chain("north"))
        self.assertIsNone(parse_speedwalk_chain("say hello, friend"))
        self.assertIsNone(parse_speedwalk_chain("n,,s"))

    def test_parser_routes_whole_comma_line_to_speedwalk(self):
        from evennia.commands.cmdset import CmdSet
        from commands.default_cmdsets import CharacterCmdSet
        from server.conf.cmdparser import cmdparser

        cmdset = CharacterCmdSet()
        cmdset.at_cmdset_creation()
        for raw in ("north, south, 3 west", "n,s,3w", "north,2 east, ne"):
            matches = cmdparser(raw, cmdset, self.char1)
            self.assertEqual(len(matches), 1, (raw, matches))
            self.assertEqual(matches[0][2].key, "speedwalk", raw)

    def test_full_line_walks_chain(self):
        # north, south, 3 west: north to A, south from A to B, then 3 west.
        a = create_object("typeclasses.rooms.Room", key="chain A")
        b = create_object("typeclasses.rooms.Room", key="chain B")
        create_object("typeclasses.exits.Exit", key="north", aliases=["n"], location=self.room1, destination=a)
        create_object("typeclasses.exits.Exit", key="south", aliases=["s"], location=a, destination=b)
        west = self._line(b, "west", "w", 4)
        self._feed("north, south, 3 west")
        self.assertEqual(self.char1.location, west[2])
        self.char1.location = self.room1
        self._feed("n,s,3w")
        self.assertEqual(self.char1.location, west[2])

    def test_compact_chain(self):
        east = self._line(self.room1, "east", "e", 3)
        ne = self._line(east[1], "northeast", "ne", 1)
        self._feed("north,2 east, ne")
        # no north exit: stops at the first blocked direction
        self.assertEqual(self.char1.location, self.room1)
        self._feed("2e, ne")
        self.assertEqual(self.char1.location, ne[0])

    def test_chain_stops_at_blocked_exit(self):
        east = self._line(self.room1, "east", "e", 1)
        msgs = []
        orig = self.char1.msg
        self.char1.msg = lambda text=None, **kw: msgs.append(text)
        try:
            self._feed("e,3e,n")
        finally:
            self.char1.msg = orig
        self.assertEqual(self.char1.location, east[0])
        text = " ".join(str(m) for m in msgs)
        self.assertTrue("possible" in text or "blocks" in text, text)

    def test_existing_speedwalk_still_works(self):
        west = self._line(self.room1, "west", "w", 12)
        self._feed("10 west")
        self.assertEqual(self.char1.location, west[9])
        self.char1.location = self.room1
        self._feed("w")
        self.assertEqual(self.char1.location, west[0])

    def test_chain_caps_at_50_steps(self):
        east = self._line(self.room1, "east", "e", 60)
        self._feed("30 e, 30 e")
        self.assertEqual(self.char1.location, east[49])


class TestNoDashes(EvenniaTest):
    def test_new_text_has_no_em_or_en_dashes(self):
        import os

        here = os.path.dirname(os.path.abspath(__file__))
        for name in ("beast_parts.py", "shop_tour.py", "sisong.py", "gnosis_nudge.py", "test_gnosis_rebalance.py"):
            with open(os.path.join(here, name), encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn(chr(0x2014), text, name)
            self.assertNotIn(chr(0x2013), text, name)
        for remark in sisong.BUY_REMARKS:
            self.assertNotIn(chr(0x2014), remark)
            self.assertNotIn(chr(0x2013), remark)
