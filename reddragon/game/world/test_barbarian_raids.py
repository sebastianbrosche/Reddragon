"""Tests for barbarian longship raids on coastal towns."""

import random

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import barbarian_raids as BR
from world import shop_economy, town_reputation


class TestBarbarianRaids(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.dock = create_object("typeclasses.rooms.Room", key="Ravenmoor Wharf")
        self.dock.tags.add("ravenmoor_wharf", category="ferry_service")
        self.dock.db.ferry_service_dock = "ravenmoor_wharf"
        self.lane = create_object("typeclasses.rooms.Room", key="Lantern Row")
        self.lane.db.shop_island = "ravenmoor"
        self.square = create_object("typeclasses.rooms.Room", key="Ravenmoor Harbor Square")
        self.square.db.shop_island = "ravenmoor"
        self.square.tags.add("town:ravenmoor", category="island_shop")
        self._link(self.dock, self.lane, "north", "south")
        self._link(self.lane, self.square, "north", "south")
        import time
        self.t0 = time.time()
        self.scr = BR.ensure_raid_script(now=self.t0)
        self.scr.db.raids = {}
        self.scr.db.occupied = {}
        self.scr.db.next_raid_at = 10 ** 12
        self.char1.location = self.square
        self.char1.db.level = 25

    def _link(self, a, b, there, back):
        create_object("typeclasses.exits.Exit", key=there, location=a, destination=b)
        create_object("typeclasses.exits.Exit", key=back, location=b, destination=a)

    def start(self, now=None):
        now = self.t0 if now is None else now
        raid = BR.start_raid("ravenmoor", now=now, rng=random.Random(3), script=self.scr,
                             horn_lead=10, march=1200)
        self.assertIsNotNone(raid)
        return raid

    def land(self, raid, now=None):
        now = self.t0 + 10 if now is None else now
        BR.tick(now=now, script=self.scr, rng=random.Random(4))
        return BR._raids(self.scr)[raid["id"]]

    def test_town_names(self):
        self.assertEqual(BR.resolve_town("ravenmoor"), "ravenmoor")
        self.assertEqual(BR.resolve_town("Ravenmoor"), "ravenmoor")
        self.assertIsNone(BR.resolve_town("atlantis"))
        self.assertNotIn("gnosis", set(BR.DOCK_TOWNS.values()))

    def test_horn_then_landing(self):
        raid = self.start()
        self.assertEqual(raid["phase"], "horn")
        self.assertEqual(raid["path"], [self.dock.id, self.lane.id, self.square.id])
        raid = self.land(raid)
        self.assertEqual(raid["phase"], "march")
        warband = BR._living(BR._warband_ids(raid))
        self.assertTrue(8 <= len(warband) <= 20)
        self.assertEqual(len(warband), raid["size"])
        roles = [m.db.raid_role for m in warband]
        self.assertEqual(roles.count("chieftain"), 1)
        self.assertIn(roles.count("champion"), (2, 3))
        self.assertTrue(all(m.location == self.dock for m in warband))
        self.assertTrue(BR._living(raid["levy"]))
        self.assertTrue(BR.shop_closed(self._merchant())[0])

    def _merchant(self):
        m = create_object("typeclasses.cityfolk.CityNPC", key="Soren the Trader", location=self.square)
        m.db.shop_island = "ravenmoor"
        m.db.sells = [("torch", 5)]
        return m

    def test_march_reaches_square(self):
        raid = self.land(self.start())
        BR.tick(now=self.t0 + 10 + 601, script=self.scr, rng=random.Random(1))
        raid = BR._raids(self.scr)[raid["id"]]
        self.assertGreaterEqual(raid["step"], 1)
        BR.tick(now=self.t0 + 10 + 1201, script=self.scr, rng=random.Random(1))
        raid = BR._raids(self.scr)[raid["id"]]
        self.assertEqual(raid["step"], 2)

    def _slay_warband(self, raid, killer):
        from world import combat
        BR.install_hooks()
        for mob in BR._living(BR._warband_ids(raid)):
            mob.db.hp = 0
            combat.monster_died(killer, mob)

    def test_town_victory_rewards(self):
        raid = self.land(self.start())
        BR.join_side(self.char1, BR.SIDE_TOWN, script=self.scr)
        before_gold = shop_economy.purse(self.char1)
        before_rep = town_reputation.score_of(self.char1, "ravenmoor")
        self._slay_warband(raid, self.char1)
        raid = BR._raids(self.scr)[raid["id"]]
        from evennia.objects.models import ObjectDB
        gear = [o for o in self.square.contents if getattr(o.db, "raid_gear", None)]
        self.assertGreaterEqual(len(gear), 4)
        self.assertTrue(any(getattr(o.db, "proc_type", None) for o in gear))
        self.assertGreater(shop_economy.purse(self.char1), before_gold)
        self.assertGreater(town_reputation.score_of(self.char1, "ravenmoor"), before_rep)
        self.assertFalse(BR._living(raid["levy"]))
        self.assertIsNone(BR.shop_closed(self._merchant()))

    def test_raiders_win_occupation_and_retake(self):
        raid = self.land(self.start())
        self.char1.location = self.dock
        BR.join_side(self.char1, BR.SIDE_RAIDERS, script=self.scr)
        self.assertTrue(town_reputation.is_outlaw(self.char1, "ravenmoor"))
        raids = BR._raids(self.scr)
        raid = raids[raid["id"]]
        raid["step"] = len(raid["path"]) - 1
        raids[raid["id"]] = raid
        BR._save_raids(self.scr, raids)
        for guard in BR._living(raid["levy"]):
            guard.delete()
        BR.tick(now=self.t0 + 20, script=self.scr, rng=random.Random(2))
        raid = BR._raids(self.scr)[raid["id"]]
        self.assertEqual(raid.get("result"), "raiders")
        self.assertIn("ravenmoor", BR._occupied(self.scr))
        merchant = self._merchant()
        self.assertAlmostEqual(BR.price_multiplier(merchant), BR.RAIDER_PRICE_MULT)
        self.assertIsNotNone(BR.occupation_line(self.square))
        self.assertIsNotNone(BR.npc_line(merchant))
        garrison = BR._living(BR._occupied(self.scr)["ravenmoor"]["garrison"])
        self.assertTrue(garrison)
        from world import combat
        BR.install_hooks()
        for mob in garrison:
            mob.db.hp = 0
            combat.monster_died(self.char1, mob)
        self.assertNotIn("ravenmoor", BR._occupied(self.scr))

    def test_great_flood_clears_occupation(self):
        self.scr.db.occupied = {"ravenmoor": {"since": 1, "garrison": [], "raid": "x", "room": None}}
        self.assertEqual(BR.on_great_flood(), 1)
        self.assertEqual(BR._occupied(self.scr), {})

    def test_gear_procs_and_armor(self):
        axe = BR.spawn_gear("bearded_war_axe", self.char1)
        self.assertEqual(axe.db.slot, "weapon")
        self.assertEqual(axe.db.proc_type, "sunder_crack")
        shield = BR.spawn_gear("painted_round_shield", self.char1)
        self.assertEqual(shield.db.slot, "shield")
        self.assertEqual(shield.db.armor_proc, "shield_bash")

    def test_ruler_effects_light(self):
        for eff in BR.RULER_EFFECTS.values():
            self.assertTrue(0.5 <= eff["levy"] <= 1.5)
            self.assertTrue(0.5 <= eff["raid"] <= 1.5)

    def test_no_dashes_in_text(self):
        import inspect
        src = inspect.getsource(BR)
        self.assertNotIn("\u2014", src)
        self.assertNotIn("\u2013", src)
