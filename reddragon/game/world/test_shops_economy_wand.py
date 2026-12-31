"""Tests for the HOLM shop, economy, keep/sell all, Haggle and Wand Shop overhaul."""

import os
import random

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaCommandTest

from commands import equipment as eq
from commands import systems
from world import evennia_systems as sysmod
from world import shop_economy as SE
from world import wands

GAME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _merchant(room, sid="sys_weaponsmith", sells=None, key="Test Merchant"):
    m = create_object("typeclasses.cityfolk.CityNPC", key=key, location=room)
    m.db.system_role = "merchant"
    m.db.system_id = sid
    m.db.sells = sells if sells is not None else [[n, SE.CATALOG[n]["price"] if n in SE.CATALOG else 2] for n in SE.SHOP_STOCK[sid]]
    m.db.buys = True
    return m


def _item(holder, key="Rusty sword", **attrs):
    obj = create_object("typeclasses.items.GameItem", key=key, location=holder)
    for k, v in attrs.items():
        obj.attributes.add(k, v)
    return obj


class ShopBase(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        SE.register_goods()
        self.char1.db.silver = 1000
        self.char1.db.gold = 0
        self.char1.db.starter_purse_given = True
        self.merchant = _merchant(self.room1)


class TestMobileList(ShopBase):
    def test_every_row_is_38_chars_or_less(self):
        rows = SE.stock_rows(self.merchant, self.char1)
        lines = SE.format_list(rows)
        self.assertGreater(len(lines), 5)
        for line in lines:
            self.assertLessEqual(SE.visible_len(line), 38, repr(line))
        out = self.call(systems.CmdList(), "")
        for line in out.splitlines():
            if line[:2].strip().isdigit() or line.startswith(" #"):
                self.assertLessEqual(SE.visible_len(line), 38, repr(line))

    def test_long_names_and_big_prices_still_fit(self):
        rows = [{"label": "An extremely long magical item name indeed", "price": 1234567,
                 "qty": 250, "magic": True}]
        for line in SE.format_list(rows):
            self.assertLessEqual(SE.visible_len(line), 38, repr(line))

    def test_magic_items_are_cyan(self):
        rows = SE.stock_rows(self.merchant, self.char1)
        text = "\n".join(SE.format_list(rows))
        self.assertIn("|cCoral Blade|n", text)
        self.assertNotIn("|cWooden dagger", text)
        plain = [r for r in rows if r["label"] == "Wooden dagger"][0]
        self.assertFalse(plain["magic"])

    def test_prices_are_ten_times_smaller(self):
        want = {"wooden dagger": 19, "iron dagger": 35, "bone longsword": 48,
                "iron longsword": 85, "bronze two-handed sword": 108,
                "red dragon shield": 385, "coral blade": 445}
        for name, price in want.items():
            self.assertEqual(SE.CATALOG[name]["price"], price, name)


class TestKeepSellAll(ShopBase):
    def test_keep_lists_and_marks_inventory(self):
        sword = _item(self.char1, "Iron dagger", category="weapon", value=35)
        out = self.call(eq.CmdKeep(), "dagger")
        self.assertTrue(sword.db.kept)
        out = self.call(eq.CmdKeep(), "")
        self.assertIn("[kept]", out)
        inv = eq.inventory_text(self.char1)
        self.assertIn("[kept]", inv)
        self.call(eq.CmdUnkeep(), "dagger")
        self.assertFalse(sword.db.kept)

    def test_sell_all_respects_kept_and_equipped(self):
        kept = _item(self.char1, "Kept gem", value=20, kept=True)
        worn = _item(self.char1, "Worn vest", category="armor", value=30, worn_slot="torso")
        wielded = _item(self.char1, "Wielded blade", category="weapon", value=40, wielded=True)
        a = _item(self.char1, "Bone longsword", category="weapon", shop_good="bone longsword")
        b = _item(self.char1, "Wooden club", category="weapon", shop_good="wooden club")
        before = SE.purse(self.char1)
        out = self.call(systems.CmdSell(), "all")
        self.assertIn("You sell", out)
        self.assertIn("gold", out)
        self.assertIsNone(a.pk and type(a).objects.filter(pk=a.pk).first())
        self.assertIsNotNone(type(kept).objects.filter(pk=kept.pk).first())
        self.assertIsNotNone(type(worn).objects.filter(pk=worn.pk).first())
        self.assertIsNotNone(type(wielded).objects.filter(pk=wielded.pk).first())
        self.assertGreater(SE.purse(self.char1), before)
        self.assertIsNone(type(b).objects.filter(pk=b.pk).first())

    def test_single_sell_refuses_kept(self):
        _item(self.char1, "Kept gem", value=20, kept=True)
        out = self.call(systems.CmdSell(), "gem")
        self.assertIn("kept", out)


class TestBuybackAndStock(ShopBase):
    def test_sold_item_can_be_bought_back(self):
        _item(self.char1, "Old trophy blade", category="weapon", value=50, magic=True)
        self.call(systems.CmdSell(), "trophy")
        stock = list(self.merchant.db.buyback_stock or [])
        self.assertEqual(len(stock), 1)
        self.assertEqual(stock[0]["key"], "Old trophy blade")
        rows = SE.stock_rows(self.merchant, self.char1)
        back = [r for r in rows if r["label"] == "Old trophy blade"][0]
        self.assertTrue(back["magic"])
        paid_before = SE.purse(self.char1)
        out = self.call(systems.CmdBuy(), "trophy")
        self.assertIn("You buy Old trophy blade", out)
        self.assertLess(SE.purse(self.char1), paid_before)
        self.assertTrue(any(o.key == "Old trophy blade" for o in self.char1.contents))
        self.assertFalse(list(self.merchant.db.buyback_stock or []))

    def test_buyback_costs_more_than_sale(self):
        for cha in (3, 10, 18, 30):
            self.char1.db.stats = {"CHA": cha}
            for rep in (-100, 0, 100):
                self.char1.db.reputation = rep
                for hag in (0, 50, 100):
                    self.char1.db.mastery = {"haggle": hag}
                    for base in (1, 5, 19, 48, 85, 445, 5000):
                        self.assertLess(SE.sell_price(self.char1, base), SE.buy_price(self.char1, base),
                                        (cha, rep, hag, base))

    def test_standard_magic_stocked_and_boss_drops_excluded(self):
        rows = SE.stock_rows(self.merchant, self.char1)
        labels = [r["label"] for r in rows]
        self.assertIn("Coral Blade", labels)
        self.assertIn("Glowing runesword", labels)
        boss = _item(self.room1, "Crown of the Boss", is_boss_drop=True)
        artifact = _item(self.room1, "Ancient artifact", tier="artifact")
        normal = _item(self.room1, "Glowing runesword", magic=True)
        self.assertFalse(SE.can_randomly_stock(boss))
        self.assertFalse(SE.can_randomly_stock(artifact))
        self.assertTrue(SE.can_randomly_stock(normal))
        self.assertTrue(SE.can_randomly_stock("coral blade"))


class TestPricingAndHaggle(ShopBase):
    def test_charisma_reputation_haggle_improve_prices(self):
        self.char1.db.stats = {"CHA": 10}
        self.char1.db.reputation = 0
        self.char1.db.mastery = {}
        base_buy = SE.buy_price(self.char1, 100)
        base_sell = SE.sell_price(self.char1, 100)
        self.char1.db.stats = {"CHA": 18}
        self.assertLess(SE.buy_price(self.char1, 100), base_buy)
        self.assertGreater(SE.sell_price(self.char1, 100), base_sell)
        self.char1.db.stats = {"CHA": 10}
        self.char1.db.reputation = 60
        self.assertLess(SE.buy_price(self.char1, 100), base_buy)
        self.char1.db.reputation = 0
        self.char1.db.mastery = {"haggle": 100}
        self.assertLess(SE.buy_price(self.char1, 100), base_buy)
        self.assertGreater(SE.sell_price(self.char1, 100), base_sell)

    def test_traveler_haggle_skill_exists(self):
        from world import freestanding_guilds as FG
        from world import prestige
        from world import guild_menu as GM

        self.assertIn("haggle", FG.FREESTANDING_GUILDS["Travelers' Guild"]["skills"])
        self.assertIn("haggle", FG.FREESTANDING_ABILITIES)
        self.assertTrue(FG.FREESTANDING_GUILDS["Travelers' Guild"].get("freestanding"))
        self.assertIn("haggle", prestige.SKILLS)
        self.char1.db.freestanding_guild = "Travelers' Guild"
        self.char1.db.freestanding_levels = {"Travelers' Guild": 1}
        self.assertLessEqual(GM.unlock_level("Travelers' Guild", "haggle"), 2)
        self.char1.db.freestanding_levels = {"Travelers' Guild": 2}
        self.assertTrue(prestige.knows(self.char1, "haggle"))
        self.assertIn("haggle", [ab for ab, _lvl in GM.guild_abilities("Travelers' Guild")])

    def test_passive_haggle_caps_at_50(self):
        self.char1.db.freestanding_guild = "Travelers' Guild"
        self.char1.db.mastery = {"haggle": 50}

        class Always:
            def random(self):
                return 0.0
        self.assertFalse(SE.maybe_passive_haggle(self.char1, rng=Always()))
        self.char1.db.mastery = {"haggle": 10}
        self.assertTrue(SE.maybe_passive_haggle(self.char1, rng=Always()))
        self.assertEqual(SE.haggle_pct(self.char1), 11)
        self.char1.db.freestanding_guild = None
        self.assertFalse(SE.maybe_passive_haggle(self.char1, rng=Always()))


class TestGoldDrops(ShopBase):
    def test_thirty_kills_buy_a_solid_weapon(self):
        from world import monsters

        rng = random.Random(7)
        total = 0
        for _ in range(3000):
            bronze, silver, gold = monsters.coin_drops_for_level(rng.randint(1, 5), rng=rng)
            self.assertEqual((bronze, silver), (0, 0))
            total += gold
        avg = total / 3000.0
        self.assertGreaterEqual(avg, 1.0)
        self.assertLessEqual(avg, 3.5)
        thirty = avg * 30
        self.assertGreaterEqual(thirty, SE.CATALOG["bone longsword"]["price"])
        self.assertLessEqual(thirty, SE.CATALOG["iron longsword"]["price"] * 1.3)

    def test_drops_scale_with_level(self):
        from world import monsters

        self.assertLess(monsters.average_gold_drop(1), monsters.average_gold_drop(20))
        self.assertLess(monsters.average_gold_drop(20), monsters.average_gold_drop(60))

    def test_purse_and_text_are_gold(self):
        self.assertEqual(sysmod.coin_text(3), "3 silver")  # legacy helper untouched
        self.assertEqual(SE.gold_text(1234), "1,234 gold")
        out = self.call(systems.CmdPurse(), "")
        self.assertIn("gold", out)
        self.assertNotIn("silver", out)


class TestApothecary(ShopBase):
    def test_potions_cheap_stocked_and_short_named(self):
        apoth = _merchant(self.room1, "sys_apothecary", key="Apothecary")
        rows = SE.stock_rows(apoth, self.char1)
        potions = [r for r in rows if SE.CATALOG.get(r["name"], {}).get("extra", {}).get("shop_potion")]
        self.assertEqual(len([r for r in potions if not SE.is_masterwork(r["name"])]), 9)
        for r in potions:
            self.assertGreaterEqual(r["qty"], 20)
            self.assertLessEqual(len(r["label"]), SE.NAME_WIDTH)
        prices = {r["name"]: r["base"] for r in potions}
        for n in ("hp healing potion", "sp mana potion", "ep stamina potion"):
            self.assertTrue(15 <= prices[n] <= 35, n)
        for n in ("potion of strength", "potion of dexterity", "potion of constitution",
                  "potion of intelligence", "potion of wisdom", "potion of stamina"):
            self.assertTrue(25 <= prices[n] <= 45, n)
        for line in SE.format_list(rows):
            self.assertLessEqual(SE.visible_len(line), 38)

    def test_healing_potion_heals(self):
        pot = SE.spawn_row(self.merchant, {"name": "hp healing potion", "qty": 5}, self.char1)
        self.char1.db.max_hp = 100
        self.char1.db.hp = 10
        self.assertTrue(wands.drink_shop_potion(self.char1, pot))
        self.assertEqual(int(self.char1.db.hp), 70)


class TestWandShop(ShopBase):
    def test_wand_shop_stock_and_zap_charges(self):
        shop = _merchant(self.room1, "sys_wandshop", key="Perrin the Wand Seller")
        rows = SE.stock_rows(shop, self.char1)
        labels = [r["label"] for r in rows]
        for name in ("Wand of Spark", "Wand of Frostbite", "Wand of Ember",
                     "Wand of Mending", "Wand of Light", "Wand of Recall"):
            self.assertIn(name, labels)
        self.assertTrue(all(r["magic"] for r in rows))
        wand = SE.spawn_row(shop, {"name": "wand of mending", "qty": 5}, self.char1)
        self.assertTrue(wands.is_wand(wand))
        self.char1.db.max_hp = 100
        self.char1.db.hp = 20
        before = wands.charges_left(wand)
        self.call(eq.CmdZap(), "wand of mending")
        self.assertEqual(wands.charges_left(wand), before - 1)
        self.assertGreater(int(self.char1.db.hp), 20)

    def test_offensive_wand_hits_monster(self):
        shop = _merchant(self.room1, "sys_wandshop", key="Perrin the Wand Seller")
        wand = SE.spawn_row(shop, {"name": "wand of spark", "qty": 5}, self.char1)
        mob = create_object("typeclasses.monsters.Monster", key="sewer rat", location=self.room1)
        mob.db.is_monster = True
        mob.db.hp = 500
        mob.db.max_hp = 500
        mob.db.level = 1
        before = wands.charges_left(wand)
        out = self.call(eq.CmdZap(), "spark rat")
        self.assertEqual(wands.charges_left(wand), before - 1, out)
        self.assertLess(int(mob.db.hp), 500)

    def test_spent_wand_does_nothing(self):
        shop = _merchant(self.room1, "sys_wandshop", key="Perrin the Wand Seller")
        wand = SE.spawn_row(shop, {"name": "wand of light", "qty": 5}, self.char1)
        wand.db.charges = 0
        out = self.call(eq.CmdZap(), "light")
        self.assertIn("spent", out)

    def test_toy_store_renamed_in_data(self):
        path = "/workspace/reddragon/data/illium_city.json"
        text = open(path, encoding="utf-8").read()
        self.assertIn("Illium Wand Shop", text)
        self.assertNotIn("Toy Store", text)


class TestStatPotionCooldown(ShopBase):
    def test_stat_potion_cooldown_equals_duration(self):
        from world import evennia_systems as sysmod

        for name, stat in (("potion of strength", "STR"), ("potion of dexterity", "DEX"),
                           ("potion of stamina", "STA")):
            pot = SE.spawn_row(self.merchant, {"name": name, "qty": 5}, self.char1)
            duration = wands.stat_potion_duration(pot)
            self.assertTrue(wands.drink_shop_potion(self.char1, pot))
            buff = sysmod.buffs_of(self.char1).get("potion_%s" % stat.lower())
            self.assertIsNotNone(buff, name)
            cd_left = float(sysmod.cooldowns_of(self.char1).time_left("potion_%s" % stat.lower()))
            self.assertAlmostEqual(float(buff.timeleft), cd_left, delta=2.0, msg=name)
            self.assertAlmostEqual(cd_left, duration, delta=2.0, msg=name)
            self.assertGreater(wands.potion_stat_bonus(self.char1, stat), 0)

    def test_second_stat_potion_blocked_during_cooldown(self):
        pot1 = SE.spawn_row(self.merchant, {"name": "potion of strength", "qty": 5}, self.char1)
        pot2 = SE.spawn_row(self.merchant, {"name": "potion of strength", "qty": 5}, self.char1)
        self.assertTrue(wands.drink_shop_potion(self.char1, pot1))
        self.assertFalse(wands.drink_shop_potion(self.char1, pot2))
        self.assertIsNotNone(type(pot2).objects.filter(pk=pot2.pk).first())

    def test_custom_duration_sets_same_cooldown(self):
        from world import evennia_systems as sysmod

        pot = SE.spawn_row(self.merchant, {"name": "potion of wisdom", "qty": 5}, self.char1)
        pot.db.buff_duration = 120
        wands.drink_shop_potion(self.char1, pot)
        cd_left = float(sysmod.cooldowns_of(self.char1).time_left("potion_wis"))
        buff = sysmod.buffs_of(self.char1).get("potion_wis")
        self.assertAlmostEqual(cd_left, 120, delta=2.0)
        self.assertAlmostEqual(float(buff.timeleft), 120, delta=2.0)


class TestNoDashes(ShopBase):
    def test_no_em_or_en_dashes(self):
        files = [
            "world/shop_economy.py", "world/wands.py", "world/test_shops_economy_wand.py",
            "commands/systems.py", "commands/equipment.py", "commands/combat.py",
            "commands/v5_commands.py", "world/evennia_systems.py", "world/monsters.py",
            "world/freestanding_guilds.py", "world/guild_mastery.py", "typeclasses/items.py", "world/stat_engine.py",
            "typeclasses/monsters.py",
        ]
        for rel in files:
            text = open(os.path.join(GAME, rel), encoding="utf-8").read()
            self.assertNotIn("\u2014", text, rel)
            self.assertNotIn("\u2013", text, rel)
