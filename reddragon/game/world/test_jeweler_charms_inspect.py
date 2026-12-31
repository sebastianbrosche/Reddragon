"""Tests for the Valenholm Jeweler, gem + gold forging, Diablo-style charms and inspect."""

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaCommandTest

from commands import look as lookcmd
from commands import quests
from commands import stats_commands
from commands import systems
from world import evennia_systems as sysmod
from world import jeweler as JW
from world import shop_economy as SE
from world import stat_engine


def _gem(holder, gem):
    obj = create_object("typeclasses.items.GameItem", key=JW.GEMS[gem]["key"], location=holder)
    obj.tags.add(gem, category="crafting_material")
    obj.db.is_gem = True
    return obj


class JewelerBase(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        self.room1.tags.add(JW.JEWELER_ROOM, category="illium_id")
        SE.register_goods()
        JW.setup_jeweler()
        self.jeweler = JW.jeweler_here(self.char1)
        self.char1.db.silver = 2000
        self.char1.db.gold = 0
        self.char1.db.starter_purse_given = True
        self.char1.db.max_hp = 100
        self.char1.db.hp = 100
        self.char1.db.max_sp = 50
        self.char1.db.sp = 50
        self.char1.db.max_ep = 50
        self.char1.db.ep = 50


class TestJewelerCatalog(JewelerBase):
    def test_ring_shop_became_jeweler(self):
        self.assertIsNotNone(self.jeweler)
        self.assertEqual(self.jeweler.key, "Daphne the Master Jeweler")
        self.assertEqual(self.room1.key, "Valenholm Jeweler")
        self.assertIn("jeweler", [a.lower() for a in self.jeweler.aliases.all()])
        bench = [o for o in self.room1.contents if o.tags.has("jeweler_bench", category="crafting_tool")]
        self.assertEqual(len(bench), 1)
        JW.setup_jeweler()
        bench = [o for o in self.room1.contents if o.tags.has("jeweler_bench", category="crafting_tool")]
        self.assertEqual(len(bench), 1)

    def test_catalog_has_every_kind_and_build(self):
        kinds = {}
        for name, spec in JW.JEWELRY.items():
            kinds.setdefault(spec["extra"]["jewelry_kind"], []).append(name)
        self.assertGreaterEqual(len(JW.JEWELRY), 24)
        for kind in ("ring", "necklace", "amulet", "charm"):
            self.assertGreaterEqual(len(kinds.get(kind, [])), 3, kind)
        tiers = {s["extra"].get("charm_tier") for s in JW.JEWELRY.values() if s["extra"].get("is_charm")}
        self.assertEqual(tiers, {"small", "grand", "relic"})
        allb = set()
        for spec in JW.JEWELRY.values():
            allb |= set(spec["extra"]["jewel_bonuses"])
        for b in ("STR", "CON", "AC", "HP", "INT", "WIS", "SP", "DEX", "STA", "EP", "CHA",
                  "haggle", "infravision", "waterwalking", "light", "regen"):
            self.assertIn(b, allb, b)
        for spec in JW.JEWELRY.values():
            self.assertTrue(40 <= spec["price"] <= 350, spec["key"])
        self.assertGreaterEqual(len(JW.GEMS), 8)

    def test_list_rows_fit_mobile(self):
        rows = SE.stock_rows(self.jeweler, self.char1)
        self.assertGreaterEqual(len([r for r in rows if r["name"] in JW.JEWELRY]), 24)
        out = self.call(systems.CmdList(), "")
        self.assertIn("Daphne the Master Jeweler sells", out)
        checked = 0
        for line in out.splitlines():
            if line[:2].strip().isdigit() or line.startswith(" #"):
                self.assertLessEqual(SE.visible_len(line), 38, repr(line))
                checked += 1
        self.assertGreaterEqual(checked, 24)
        for line in SE.format_list(rows):
            self.assertLessEqual(SE.visible_len(line), 38, repr(line))

    def test_buy_charm_and_ring(self):
        rows = SE.stock_rows(self.jeweler, self.char1)
        n = [r["name"] for r in rows].index("small might charm") + 1
        out = self.call(systems.CmdBuy(), str(n))
        self.assertIn("You buy Small Might Charm", out)
        charm = [o for o in self.char1.contents if o.key == "Small Might Charm"][0]
        self.assertTrue(charm.db.is_charm)
        self.assertEqual(charm.db.slot, None)


class TestInspect(JewelerBase):
    def _num(self, name):
        rows = SE.stock_rows(self.jeweler, self.char1)
        return [r["name"] for r in rows].index(name) + 1

    def test_inspect_shows_stats_slot_weight_price(self):
        n = self._num("bear amulet")
        out = self.call(systems.CmdInspect(), str(n))
        self.assertIn("Bear Amulet", out)
        self.assertIn("Type: Amulet", out)
        self.assertIn("Slot: Amulet", out)
        self.assertIn("+1 CON", out)
        self.assertIn("+6 max HP", out)
        self.assertIn("kg", out)
        row = SE.stock_rows(self.jeweler, self.char1)[n - 1]
        self.assertIn("Price: %d gold" % row["price"], out)

    def test_inspect_charm_says_passive(self):
        out = self.call(systems.CmdInspect(), "grand bulwark charm")
        self.assertIn("Passive Inventory Charm (grand)", out)
        self.assertIn("+1 AC", out)

    def test_look_and_la_number_in_shop(self):
        n = self._num("silver ring")
        out = self.call(lookcmd.CmdReddragonLook(), str(n))
        self.assertIn("Silver Ring", out)
        self.assertIn("+1 INT", out)
        out = self.call(stats_commands.CmdLookAt(), str(n))
        self.assertIn("Silver Ring", out)
        self.assertIn("Price:", out)

    def test_inspect_in_any_shop(self):
        self.char1.location = self.room2
        m = create_object("typeclasses.cityfolk.CityNPC", key="Test Weaponsmith", location=self.room2)
        m.db.system_role = "merchant"
        m.db.sells = [["iron dagger", 35]]
        m.db.buys = True
        out = self.call(systems.CmdInspect(), "1")
        self.assertIn("Iron dagger", out)
        self.assertIn("Type: Weapon", out)
        self.assertIn("Price:", out)


class TestFilters(JewelerBase):
    def _check_width(self, out):
        for line in out.splitlines():
            if line[:2].strip().isdigit() or line.startswith(" #"):
                self.assertLessEqual(SE.visible_len(line), 38, repr(line))

    def test_list_filters(self):
        out = self.call(systems.CmdList(), "tank")
        self.assertIn("Bear Amulet", out)
        self.assertIn("Granite Ring", out)
        self.assertNotIn("Scholar Necklace", out)
        self._check_width(out)
        out = self.call(systems.CmdList(), "strength")
        self.assertIn("Iron Band Ring", out)
        self.assertIn("Small Might Charm", out)
        self.assertNotIn("Moon Ring", out)
        out = self.call(systems.CmdList(), "constitution")
        self.assertIn("Oakheart Ring", out)
        self.assertNotIn("Copper Ring", out)
        out = self.call(systems.CmdList(), "caster")
        self.assertIn("Sage Amulet", out)
        self.assertNotIn("Bear Amulet", out)
        out = self.call(systems.CmdList(), "charms")
        self.assertIn("Small Might Charm", out)
        self.assertIn("Relic Tide Charm", out)
        self.assertNotIn("Iron Band Ring", out)
        self._check_width(out)

    def test_ask_jeweler(self):
        out = self.call(quests.CmdTalk(), "jeweler tank", cmdstring="ask")
        self.assertIn("Bear Amulet", out)
        self.assertIn("Gem forging for tank", out)
        self._check_width(out)
        out = self.call(quests.CmdTalk(), "jeweler strength", cmdstring="ask")
        self.assertIn("Iron Band Ring", out)
        out = self.call(quests.CmdTalk(), "daphne charms", cmdstring="ask")
        self.assertIn("Relic Sovereign Charm", out)
        out = self.call(quests.CmdTalk(), "jeweler gems", cmdstring="ask")
        self.assertIn("amethyst ring", out)
        self.assertIn("diamond charm", out)
        out = self.call(systems.CmdRecipes(), "")
        self.assertIn("Daphne forges gems", out)


class TestForging(JewelerBase):
    def test_recipes_are_native_crafting_recipes(self):
        from evennia.contrib.game_systems.crafting import CraftingRecipe
        from evennia.contrib.game_systems.crafting import crafting as cmod

        cmod._RECIPE_CLASSES = {}
        cmod._load_recipes()
        for name in ("amethyst ring", "ruby amulet", "sapphire necklace", "emerald charm"):
            self.assertIn(name, cmod._RECIPE_CLASSES)
            self.assertTrue(issubclass(cmod._RECIPE_CLASSES[name], CraftingRecipe))
        self.assertEqual(len(JW.jeweler_recipes()), len(JW.GEMS) * 4)

    def test_forge_amethyst_ring(self):
        gem = _gem(self.char1, "amethyst")
        before = SE.purse(self.char1)
        out = self.call(systems.CmdForge(), "amethyst ring")
        self.assertIn("Amethyst Ring", out)
        ring = [o for o in self.char1.contents if o.key == "Amethyst Ring"]
        self.assertEqual(len(ring), 1)
        self.assertEqual(ring[0].db.slot, "finger")
        self.assertEqual(dict(ring[0].db.jewel_bonuses), JW.forged_bonuses("amethyst", "ring"))
        self.assertEqual(SE.purse(self.char1), before - JW.forge_fee("amethyst", "ring"))
        self.assertFalse(gem.pk and gem.location == self.char1)

    def test_craft_ruby_amulet_and_emerald_charm(self):
        _gem(self.char1, "ruby")
        out = self.call(systems.CmdReddragonCraft(), "ruby amulet")
        amulet = [o for o in self.char1.contents if o.key == "Ruby Amulet"]
        self.assertEqual(len(amulet), 1, out)
        self.assertEqual(amulet[0].db.slot, "amulet")
        self.assertEqual(amulet[0].db.jewel_bonuses.get("STR"), 2)
        _gem(self.char1, "emerald")
        out = self.call(systems.CmdForge(), "charm emerald")
        charm = [o for o in self.char1.contents if o.key == "Emerald Charm"]
        self.assertEqual(len(charm), 1, out)
        self.assertTrue(charm[0].db.is_charm)
        self.assertEqual(charm[0].db.charm_tier, "grand")

    def test_refuse_without_gem(self):
        before = SE.purse(self.char1)
        out = self.call(systems.CmdForge(), "sapphire necklace")
        self.assertIn("You need a sapphire", out)
        self.assertFalse([o for o in self.char1.contents if o.key == "Sapphire Necklace"])
        self.assertEqual(SE.purse(self.char1), before)

    def test_refuse_without_gold(self):
        gem = _gem(self.char1, "diamond")
        self.char1.db.silver = 10
        out = self.call(systems.CmdForge(), "diamond ring")
        self.assertIn("Daphne asks", out)
        self.assertFalse([o for o in self.char1.contents if o.key == "Diamond Ring"])
        self.assertEqual(gem.location, self.char1)
        self.assertEqual(SE.purse(self.char1), 10)

    def test_refuse_away_from_jeweler(self):
        _gem(self.char1, "ruby")
        self.char1.location = self.room2
        out = self.call(systems.CmdForge(), "ruby ring")
        self.assertIn("Only the Jeweler", out)


class TestCharms(JewelerBase):
    def _charm(self, name):
        from world import evennia_systems as sysmod

        SE.register_goods()
        return sysmod.spawn_good(name, self.char1)

    def test_passive_charm_bonus_from_inventory(self):
        base_str = stat_engine.stat(self.char1, "STR")
        charm = self._charm("small might charm")
        self.assertIsNone(charm.db.worn_slot)
        self.assertEqual(stat_engine.stat(self.char1, "STR"), base_str + 1)
        charm.location = self.room1
        self.assertEqual(stat_engine.stat(self.char1, "STR"), base_str)

    def test_pool_and_ac_bonus(self):
        stat_engine.stat(self.char1, "STR")
        self._charm("grand bulwark charm")
        stat_engine.stat(self.char1, "STR")
        self.assertEqual(int(self.char1.db.max_hp), 108)
        self.assertEqual(JW.charm_ac_bonus(self.char1), 1)
        stat_engine.stat(self.char1, "STR")
        self.assertEqual(int(self.char1.db.max_hp), 108)

    def test_active_cap_of_five(self):
        base_str = stat_engine.stat(self.char1, "STR")
        charms = [self._charm("small might charm") for _ in range(7)]
        self.assertEqual(len(JW.active_charms(self.char1)), 5)
        self.assertEqual(stat_engine.stat(self.char1, "STR"), base_str + 5)
        # A kept relic beats unkept small charms for an active slot.
        relic = self._charm("relic sovereign charm")
        relic.db.kept = True
        active = JW.active_charms(self.char1)
        self.assertIn(relic, active)
        self.assertEqual(len(active), 5)
        self.assertEqual(stat_engine.stat(self.char1, "STR"), base_str + 5)
        out = self.call(systems.CmdCharms(), "")
        self.assertIn("5 of 5 active", out)
        self.assertIn("inactive", out)
        self.assertIn("(charm inactive)", charms[0].inventory_label() + relic.inventory_label() + "".join(c.inventory_label() for c in charms))

    def test_worn_ring_bonus(self):
        base = stat_engine.stat(self.char1, "INT")
        ring = sysmod.spawn_good("silver ring", self.char1)
        self.assertEqual(stat_engine.stat(self.char1, "INT"), base)
        ring.db.worn_slot = "left finger"
        self.assertEqual(stat_engine.stat(self.char1, "INT"), base + 1)


class TestNoDashes(JewelerBase):
    def test_no_em_or_en_dashes(self):
        import os

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        files = ["world/jeweler.py", "world/jeweler_recipes.py", "world/shop_economy.py", "commands/systems.py",
                 "world/stat_engine.py", "typeclasses/items.py", "commands/look.py",
                 "commands/stats_commands.py", "commands/quests.py",
                 "world/test_jeweler_charms_inspect.py"]
        for f in files:
            text = open(os.path.join(root, f), encoding="utf-8").read()
            self.assertNotIn("\u2014", text, f)
            self.assertNotIn("\u2013", text, f)
