"""Tests for island trading towns and hidden shops."""

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands import autowalk
from typeclasses.rooms import illium_exit_names
from world import island_shops as I
from world import onboarding, shop_economy as SE


class TestIslandShops(EvenniaTest):
    def setUp(self):
        super().setUp()
        made = {}

        def anchor(spec):
            key = tuple(spec[:2])
            if key not in made:
                room = create_object("typeclasses.rooms.Room", key=spec[2])
                room.tags.add(spec[1], category=spec[0])
                made[key] = room
            return made[key]

        for island in I.ISLANDS.values():
            anchor(island["anchor"])
        for hidden in I.HIDDEN.values():
            anchor(hidden["anchor"])
        self.report = I.setup_island_shops()

    def test_every_island_offers_every_trade_without_duplicates(self):
        self.assertFalse(self.report["missing"])
        for iid, island in I.ISLANDS.items():
            if island["size"] == "main":
                continue
            town = I._find("town:" + iid)
            covered = set()
            count = 0
            for ex in town.exits:
                for obj in ex.destination.contents:
                    kinds = obj.attributes.get("shop_kinds")
                    if kinds:
                        count += 1
                        covered.update(kinds)
                        self.assertTrue(obj.db.buys)
            self.assertEqual(covered, set(I.ALL), iid)
            self.assertEqual(count, len(I.LAYOUTS[island["size"]]), iid)
        before = ObjectDB.objects.count()
        again = I.setup_island_shops()
        self.assertEqual(again["merchants"], 0)
        self.assertEqual(again["hidden"], 0)
        self.assertEqual(ObjectDB.objects.count(), before)

    def test_hidden_shops_stay_hidden_and_keep_exclusive_goods(self):
        public = I._find("merchant:gnosis:all")
        for hid, hidden in I.HIDDEN.items():
            room = I._find("hidden:" + hid)
            anchor = I._resolve(hidden["anchor"])
            entry = I._find("exit:hidden:" + hid)
            self.assertNotIn(entry.key, illium_exit_names(anchor))
            self.assertNotIn(entry, autowalk.real_exits(anchor))
            self.assertIsNone(I.public_map(room))
            self.assertNotIn(hidden["room"], I.public_map(anchor) or "")
            self.assertIsNone(onboarding.bfs_path(anchor, room))
            merchant = I._find("merchant:hidden:" + hid)
            rows = {r["name"] for r in SE.stock_rows(merchant)}
            for name, _kind, _desc in hidden["items"]:
                self.assertIn(name.lower(), rows)
                self.assertEqual(I.exclusive_owner(name.lower()), hid)
            self.assertTrue(I.search_hidden(self._at(anchor)))
        public_names = {r["name"] for r in SE.stock_rows(public)}
        exclusive = {n.lower() for h in I.HIDDEN.values() for n, _k, _d in h["items"]}
        self.assertFalse(public_names & exclusive)

    def _at(self, room):
        self.char1.location = room
        return self.char1

    def test_saturation_is_separate_for_each_merchant(self):
        a = I._find("merchant:gnosis:all")
        b = I._find("merchant:frostmere:arms")
        item = create_object("typeclasses.items.GameItem", key="Iron shortsword", location=self.char1)
        item.db.category = "weapon"
        item.db.value = 65
        first = SE.calculate_sell_price(a, item)
        SE.add_buyback(a, item)
        second = SE.calculate_sell_price(a, item)
        self.assertLess(second, first)
        self.assertEqual(SE.calculate_sell_price(b, item), first)
