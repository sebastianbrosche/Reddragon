"""
Tests for Elf Forest of Misty Islands (world/area_elf_forest.py) and
Dynamic Merchant Stock Saturation (world/shop_economy.py + commands/systems.py).

Zero em dashes or en dashes.
"""

from __future__ import annotations

import time

from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag
from evennia.utils.test_resources import EvenniaCommandTest, EvenniaTest

from commands import systems
from world import area_elf_forest as ef
from world import midhigh_engine as me
from world import shop_economy as SE


def _assert_clean_text(tc: EvenniaTest, text: str, label: str) -> None:
    tc.assertNotIn("\u2014", text, f"Em dash in {label}")
    tc.assertNotIn("\u2013", text, f"En dash in {label}")
    low = text.lower()
    tc.assertNotIn("0.9 m", low, f"Banned 0.9 m cliche in {label}")
    tc.assertNotIn("tight crevice", low, f"Banned tight crevice cliche in {label}")


class TestElfForestArea(EvenniaTest):
    def test_graph_size_connectivity_and_zero_2x2_grids(self):
        rep = ef.verify_graph()
        self.assertEqual(rep["problems"], [], f"Graph problems: {rep['problems']}")
        self.assertGreaterEqual(rep["total_rooms"], 65)
        self.assertLessEqual(rep["total_rooms"], 75)
        self.assertEqual(rep["reachable"], rep["total_rooms"])
        self.assertEqual(rep["grid_blocks"], 0, "Elf Forest must have zero 2x2 square grids")
        self.assertEqual(len(rep["by_region"]), 5)

        for rid, spec in ef.ROOMS.items():
            for fld in ("title", "desc", "examine"):
                _assert_clean_text(self, str(spec.get(fld, "")), f"room.{rid}.{fld}")
        for mid, spec in ef.MONSTER_SPECS.items():
            for fld in ("key", "short_name", "desc"):
                _assert_clean_text(self, str(spec.get(fld, "")), f"mob.{mid}.{fld}")
        for slug, spec in ef.LOOT_ITEMS.items():
            _assert_clean_text(self, spec["key"], f"item.{slug}.key")
            _assert_clean_text(self, spec["attrs"]["desc"], f"item.{slug}.desc")
        for slug, spec in ef.MERCHANT_SPECS.items():
            _assert_clean_text(self, spec["key"], f"merchant.{slug}.key")
            _assert_clean_text(self, spec["desc"], f"merchant.{slug}.desc")
        for qid, spec in ef.AREA_QUESTS.items():
            _assert_clean_text(self, spec["title"], f"quest.{qid}.title")
            _assert_clean_text(self, spec["summary"], f"quest.{qid}.summary")

    def test_gold_farming_balance_and_loot_values(self):
        self.assertGreaterEqual(len(ef.MONSTER_SPECS), 12)
        xp_vals = []
        for mid, spec in ef.MONSTER_SPECS.items():
            lvl = int(spec["level"])
            xp = int(spec["xp_reward"])
            xp_vals.append(xp)
            self.assertGreaterEqual(lvl, 10, mid)
            self.assertLessEqual(lvl, 24, mid)
            # Modest XP tuning: not a power-XP grind spot
            self.assertGreaterEqual(xp, 150, mid)
            self.assertLessEqual(xp, 1000, mid)
            # Coin drops + high loot chance
            self.assertGreaterEqual(int(spec["gold_min"]), 40, mid)
            self.assertGreaterEqual(int(spec["gold_max"]), int(spec["gold_min"]), mid)
            self.assertGreaterEqual(float(spec["loot_chance"]), 0.45, mid)
            pool = spec.get("loot_pool") or []
            self.assertTrue(pool, f"{mid} missing loot_pool")
            for slug in pool:
                self.assertIn(slug, ef.LOOT_ITEMS, f"{mid} unknown loot {slug}")
                val = int(ef.LOOT_ITEMS[slug]["attrs"]["value"])
                self.assertGreaterEqual(val, 500, f"{slug} value below 500")
                self.assertLessEqual(val, 2000, f"{slug} value above 2000")

        avg_xp = sum(xp_vals) / len(xp_vals)
        self.assertLess(avg_xp, 600, f"Average XP {avg_xp} too high for gold-farming zone")

        for slug, spec in ef.LOOT_ITEMS.items():
            val = int(spec["attrs"]["value"])
            self.assertGreaterEqual(val, 500, slug)
            self.assertLessEqual(val, 2000, slug)

    def test_world_sync_merchants_and_external_link(self):
        ext = create_object("typeclasses.rooms.Room", key="Mists Waystone Clearing")
        ext.db.room_id = ef.EXTERNAL_ENTRY_ROOM_ID

        res1 = ef.sync_world(spawn_mobs=True, spawn_npcs=True)
        self.assertEqual(res1["created_rooms"], len(ef.ROOMS))
        self.assertTrue(res1["entry_linked"])
        self.assertEqual(res1["merchants_created"], 2)

        dock_rooms = search_object_by_tag("ef_misty_dock", category="elf_forest_room")
        self.assertEqual(len(dock_rooms), 1)
        dock = dock_rooms[0]
        self.assertTrue(any(ex.destination == dock for ex in ext.exits))
        self.assertTrue(any(ex.destination == ext for ex in dock.exits))

        brannock = search_object_by_tag("sys_misty_armorer", category="systems_id")
        vespera = search_object_by_tag("sys_misty_fence", category="systems_id")
        self.assertEqual(len(brannock), 1)
        self.assertEqual(len(vespera), 1)
        self.assertEqual(brannock[0].location, dock)
        self.assertTrue(brannock[0].db.buys)
        self.assertTrue(vespera[0].db.buys)

        # Idempotent re-sync
        res2 = ef.sync_world(spawn_mobs=True, spawn_npcs=True)
        self.assertEqual(res2["created_rooms"], 0)
        self.assertEqual(res2["merchants_created"], 0)


class TestMerchantStockSaturation(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        SE.register_goods()
        self.char1.db.stats = {"CHA": 10}
        self.char1.db.reputation = 0
        self.char1.db.mastery = {}
        self.char1.db.gold = 0
        self.char1.db.silver = 0
        self.char1.db.starter_purse_given = True

        self.armorer = create_object(
            "typeclasses.cityfolk.CityNPC",
            key="Brannock the Dockside Armorer",
            location=self.room1,
        )
        self.armorer.db.system_role = "merchant"
        self.armorer.db.system_id = "sys_misty_armorer"
        self.armorer.db.buys = True
        self.armorer.db.sells = []

        self.fence = create_object(
            "typeclasses.cityfolk.CityNPC",
            key="Vespera the Traveling Fence",
            location=self.room2,
        )
        self.fence.db.system_role = "merchant"
        self.fence.db.system_id = "sys_misty_fence"
        self.fence.db.buys = True
        self.fence.db.sells = []

    def _spawn_elven_item(self, slug: str, loc):
        return me.spawn_area_item(ef, slug, loc)

    def test_identical_item_saturation_drops_monotonically_and_fresh_merchant_pays_full(self):
        base_item = self._spawn_elven_item("elven_silk_cloak", self.char1)
        base_buyback = SE.sell_price(self.char1, SE.base_value(base_item))
        base_item.delete()

        paid = []
        outputs = []
        for _ in range(7):
            self._spawn_elven_item("elven_silk_cloak", self.char1)
            before = SE.purse(self.char1)
            out = self.call(systems.CmdSell(), "cloak")
            gained = SE.purse(self.char1) - before
            paid.append(gained)
            outputs.append(out)

        # First sale gets 100% of normal buyback rate
        self.assertEqual(paid[0], base_buyback)
        # Strictly decreasing across 0->1->2->3->4->5->6 copies
        for i in range(6):
            self.assertGreater(paid[i], paid[i + 1], f"Expected drop at step {i}: {paid}")
        # Floor around 25% of base_buyback
        self.assertEqual(paid[6], max(1, int(round(base_buyback * SE.SATURATION_FLOOR))))

        # Saturated sale includes plain-text merchant remark
        self.assertIn("rack full", outputs[2])
        self.assertNotIn("|", outputs[2].splitlines()[-1])

        # Value command shows saturated offer before selling
        extra = self._spawn_elven_item("elven_silk_cloak", self.char1)
        val_out = self.call(systems.CmdValue(), "cloak")
        self.assertIn("overflowing", val_out)
        extra.delete()

        # Fresh merchant with 0 stock still pays full buyback price
        self.char1.location = self.room2
        fresh_item = self._spawn_elven_item("elven_silk_cloak", self.char1)
        self.assertEqual(
            SE.calculate_sell_price(self.fence, fresh_item, base_buyback=base_buyback),
            base_buyback,
        )
        before_fresh = SE.purse(self.char1)
        self.call(systems.CmdSell(), "cloak")
        self.assertEqual(SE.purse(self.char1) - before_fresh, base_buyback)

    def test_category_saturation_and_time_decay(self):
        # Fill armorer with 6 distinct armor items to trigger mild category saturation
        armor_slugs = [
            "elven_silk_cloak",
            "silver_stitched_gloves",
            "birchweave_boots",
            "mist_woven_mantle",
            "elven_mithril_bracers",
            "moonwell_silk_robe",
        ]
        for slug in armor_slugs:
            it = self._spawn_elven_item(slug, self.char1)
            SE.add_buyback(self.armorer, it)
            it.delete()

        # A brand-new armor item (0 identical copies, 6 other armor items) gets mild category discount
        new_armor = create_object("typeclasses.items.GameItem", key="an elven silver helm", location=self.char1)
        new_armor.db.category = "armor"
        new_armor.db.value = 1000
        offer_sat = SE.appraise_sell_offer(self.armorer, new_armor, base_buyback=400)
        self.assertEqual(offer_sat["same_item_qty"], 0)
        self.assertEqual(offer_sat["category_other_qty"], 6)
        self.assertLess(offer_sat["multiplier"], 1.0)
        self.assertLess(offer_sat["price"], 400)
        self.assertIn("armor stock", offer_sat["remark"])

        # After enough time passes, stock decays and full price returns
        future = time.time() + SE.SATURATION_DECAY_SECONDS * 2
        offer_decayed = SE.appraise_sell_offer(self.armorer, new_armor, base_buyback=400, now=future)
        self.assertEqual(offer_decayed["price"], 400)
        self.assertEqual(offer_decayed["multiplier"], 1.0)
        self.assertEqual(offer_decayed["remark"], "")

        # Force reset also clears stock cleanly
        it2 = self._spawn_elven_item("elven_silk_cloak", self.char1)
        SE.add_buyback(self.armorer, it2)
        it2.delete()
        SE.decay_merchant_stock(self.armorer, force_reset=True)
        self.assertEqual(list(self.armorer.db.buyback_stock or []), [])
