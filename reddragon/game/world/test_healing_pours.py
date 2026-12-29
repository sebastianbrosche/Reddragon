from unittest.mock import patch

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.combat import CmdLoot
from commands.hexing import CmdPour
from world import combat, corpse_ecosystem, healing_pours as hp, monsters, shop_economy, wands
from world import gnosis_care


class Fixed:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


class HealingPoursTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.c = self.char1
        self.c.key = "playbot_potion"
        self.other = self.char2
        self.other.key = "playbot_potion_other"
        self.room = create_object("typeclasses.rooms.Room", key="Test Potion Alley")
        for ch in (self.c, self.other):
            ch.location = self.room
            combat.ensure_player_stats(ch)
            ch.db.max_hp = 100
            ch.db.hp = 20
        self.dog = self.mob("a scruffy street dog", 30)
        self.dog.db.eco_species = "dog"
        self.dog.db.following_char_id = self.c.id
        self.dog.db.loyal_to = self.c.id
        self.dog.db.max_hp = 100
        self.dog.db.hp = 10
        self.messages = []

    def tearDown(self):
        for ch in (self.c, self.other):
            combat.stop_combat(ch)
        super().tearDown()

    def mob(self, key, health=30, level=5):
        m = create_object("typeclasses.monsters.Monster", key=key, location=self.room)
        m.db.is_monster = True
        m.db.short_name = key
        m.db.hp = m.db.max_hp = health
        m.db.level = level
        m.db.dmg_min, m.db.dmg_max = 1, 2
        m.db.xp_reward = 100
        return m

    def potion(self, who=None):
        return gnosis_care.give_healing_potion(who or self.c)

    def pour(self, args):
        cmd = CmdPour()
        cmd.caller = self.c
        cmd.obj = self.c
        cmd.cmdstring = "pour"
        cmd.args = args
        cmd.raw_string = "pour " + args
        cmd.session = None

        def capture(obj, text=None, **kw):
            if obj == self.c:
                self.messages.append(str(text if text is not None else kw.get("text", "")))

        with patch.object(type(self.c), "msg", autospec=True, side_effect=capture):
            cmd.parse()
            cmd.func()
        return self.messages

    def potions_in(self, obj):
        return [o for o in obj.contents if o.db.dropped_healing_potion]

    def kill(self, m, roll=0.0, **kwargs):
        m.db.hp = 0
        before = {o.pk for o in self.room.contents if o.db.is_corpse}
        with patch.object(hp, "_rng", Fixed(roll)):
            combat.monster_died(self.c, m, **kwargs)
        return [o for o in self.room.contents if o.db.is_corpse and o.pk not in before]

    def test_drop_rates_and_exclusions(self):
        normal = self.mob("goblin")
        boss = self.mob("goblin")
        boss.db.is_boss = True
        rat = self.mob("sewer rat", 10, 1)
        roach = self.mob("cockroach", 3, 1)
        roach.db.fixed_cockroach = True
        risen = self.mob("shambling zombie")
        risen.db.is_reanimated = True
        risen.db.is_undead = True
        nothing = self.mob("goblin")
        nothing.db.no_corpse = True
        self.assertEqual(hp.drop_chance(normal), 0.06)
        self.assertEqual(hp.drop_chance(boss), 0.15)
        for m in (rat, roach, risen, nothing):
            self.assertEqual(hp.drop_chance(m), 0.0, m.key)
        self.assertEqual(hp.drop_chance(normal, None), 0.0)
        self.assertEqual(hp.drop_chance(self.mob("pirate", 30, 1)), 0.06)

        corpses = self.kill(normal, 0.059)
        self.assertEqual(len(self.potions_in(corpses[0])), 1)
        self.assertEqual(self.potions_in(self.c), [])
        self.assertIn("HP Healing Potion", corpses[0].return_appearance(self.c))
        corpses = self.kill(self.mob("goblin"), 0.061)
        self.assertEqual(self.potions_in(corpses[0]), [])
        corpses = self.kill(boss, 0.149)
        self.assertEqual(len(self.potions_in(corpses[0])), 1)
        for m in (rat, roach, risen, nothing):
            for c in self.kill(m):
                self.assertEqual(self.potions_in(c), [])
        swallowed = self.mob("goblin")
        self.assertEqual(self.kill(swallowed, swallowed=True), [])

    def test_loot_spill_sell_and_drink(self):
        corpse = self.kill(self.mob("goblin"))[0]
        dropped = self.potions_in(corpse)[0]
        loot = CmdLoot()
        loot.caller = self.c
        loot.args = ""
        loot.func()
        self.assertEqual(dropped.location, self.c)
        shop = self.potion()
        self.assertEqual(shop_economy.base_value(dropped), 5)
        self.assertLessEqual(shop_economy.sell_price(self.c, shop_economy.base_value(dropped)), 3)
        self.assertEqual(shop_economy.base_value(shop), 20)
        wands.drink_shop_potion(self.c, dropped)
        self.assertEqual(self.c.db.hp, 80)

        corpse = self.kill(self.mob("goblin"))[0]
        dropped = self.potions_in(corpse)[0]
        corpse_ecosystem.spill_corpse_loot(corpse)
        self.assertEqual(dropped.location, self.room)

    def test_dungeon_boss_corpse(self):
        from world import undercroft
        boss = self.mob("dungeon warden")
        boss.db.undercroft_monster_id = "test_boss"
        boss.db.undercroft_boss = True
        with patch.object(undercroft, "_make_loot", side_effect=lambda kind, loc: create_object("typeclasses.items.GameItem", key=kind, location=loc)):
            self.assertTrue(boss.db.undercroft_boss)
            with patch.object(hp, "_rng", Fixed(0.149)):
                undercroft.on_dungeon_death(boss, killer=self.c)
        corpses = [o for o in self.room.contents if o.db.is_corpse]
        self.assertEqual(sum(len(self.potions_in(c)) for c in corpses), 1)

    def test_pour_syntax_on_companion(self):
        for args in ("HP Healing Potion on dog", "potion on dog", "potion dog",
                     "healing potion street dog", "potion ON my dog", "potion onto dog"):
            self.dog.db.hp = 10
            p = self.potion()
            self.pour(args)
            self.assertEqual(self.dog.db.hp, 70, (args, self.messages))
            self.assertFalse(p.pk, args)

    def test_prefer_companion_and_cap(self):
        stray = self.mob("a starving dog", 30)
        self.dog.db.hp = 90
        self.pour("potion on dog")
        # No potion: nothing changes.
        self.assertEqual(self.dog.db.hp, 90)
        self.potion()
        self.pour("potion on dog")
        self.assertEqual(self.dog.db.hp, 100)
        self.assertEqual(stray.db.hp, 30)

    def test_enemy_players_and_self(self):
        goblin = self.mob("goblin", 100)
        goblin.db.hp = 10
        self.c.ndb.combat_target = goblin
        p = self.potion()
        with patch.object(hp.random, "choice", side_effect=lambda seq: seq[0]):
            self.pour("potion on goblin")
        self.assertEqual(goblin.db.hp, 70)
        self.assertFalse(p.pk)
        self.assertIn("grateful", " ".join(self.messages))

        self.potion()
        self.pour("potion on playbot_potion_other")
        self.assertEqual(self.other.db.hp, 80)

        self.potion()
        self.pour("potion on me")
        self.assertEqual(self.c.db.hp, 80)

        self.potion()
        self.pour("potion on goblin")
        self.assertEqual(goblin.db.hp, 100)
        p = self.potion()
        self.pour("potion on goblin")
        self.assertEqual(goblin.db.hp, 100)
        self.assertFalse(p.pk)

    def test_objects_and_legacy(self):
        rock = create_object("typeclasses.items.GameItem", key="a grey rock", location=self.room)
        sword = create_object("typeclasses.items.GameItem", key="iron sword", location=self.c)
        corpse = create_object("typeclasses.monsters.Corpse", key="corpse of wolf", location=self.room)
        corpse.db.short_name = "wolf"
        for args in ("potion on rock", "potion on sword", "potion on corpse",
                     "potion on ground", "potion on imaginary statue"):
            p = self.potion()
            self.pour(args)
            self.assertFalse(p.pk, args)
        self.assertEqual(rock.location, self.room)
        self.assertEqual(sword.location, self.c)
        self.assertEqual(corpse.location, self.room)

        from world import evennia_systems
        shop_economy.register_goods()
        mana = evennia_systems.spawn_good("sp mana potion", self.c)
        p = self.potion()
        self.pour("potion on dog")
        self.assertFalse(p.pk)
        self.assertTrue(mana.pk)
        with patch("world.hexing.apply_hex_interaction", return_value=(False, "legacy")) as legacy:
            self.pour("mana potion on dog")
            legacy.assert_called_once()
        self.assertTrue(mana.pk)

        p = self.potion()
        self.pour("potion on " + "HP Healing Potion")
        self.assertFalse(p.pk)

    def test_catalog_potion_and_lines(self):
        p = create_object("typeclasses.items.GameItem", key="Greater Healing Potion", location=self.c)
        p.db.consumable_id = "greater_healing_potion"
        self.dog.db.hp = 1
        self.pour("greater healing potion on dog")
        self.assertEqual(self.dog.db.hp, 100)
        self.assertFalse(p.pk)
        for pool in (hp.DOG_LINES, hp.ENEMY_LINES, hp.OBJECT_LINES, hp.SELF_LINES, hp.FRIEND_LINES):
            self.assertGreaterEqual(len(set(pool)), 20)
            for line in pool:
                self.assertNotIn("|", line)
                self.assertNotIn("\u2013", line)
                self.assertNotIn("\u2014", line)
        self.potion()
        self.messages.clear()
        self.pour("potion on dog")
        for msg in self.messages:
            for line in msg.splitlines():
                self.assertLessEqual(len(line), 38, line)
