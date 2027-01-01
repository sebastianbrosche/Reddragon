"""Tests for the Ettin race and the Elemental lava golem."""

import time
from unittest.mock import patch

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands import equipment as eq
from world import combat, delayed_followers, ettin, gear_sets_bis, guild_lineup
from world import guild_menu, island_species, island_species_runtime, lava_golem
from world import newbie_onboarding, prestige, race_quirks, races, spells


class TestEttinAndLavaGolem(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.p = self.char1
        self.p.location = self.room1
        for o in list(self.p.contents):
            o.delete()
        self.p.db.race = "Ettin"
        self.p.db.stats = dict(races.RACES["ettin"]["stats"])
        self.guild("Ashen Fist", 20)
        self.p.db.hp = self.p.db.max_hp = 1000
        self.p.db.sp = self.p.db.max_sp = 1000
        self.msgs = []
        self.p.msg = lambda text=None, **kw: self.msgs.append(str(text[0] if isinstance(text, tuple) else text))
        ettin._farms.clear()

    def tearDown(self):
        combat.stop_combat(self.p)
        super().tearDown()

    def guild(self, name, level):
        self.p.db.char_class = name
        self.p.db.level = 30
        self.p.db.guild_level = level
        self.p.db.main_guilds = [name]
        self.p.db.main_guild_levels = {name: level}

    def helm(self, key, **attrs):
        o = create_object("typeclasses.items.GameItem", key=key, location=self.p)
        o.db.category = "armor"
        o.db.slot = "head"
        for k, v in attrs.items():
            setattr(o.db, k, v)
        return o

    def monster(self, key="goblin", damage=30):
        m = create_object("typeclasses.objects.Object", key=key, location=self.p.location)
        m.tier_name = lambda: m.key
        m.db.is_monster = True
        m.db.level = 20
        m.db.fixed_custom_stats = True
        m.db.hp = m.db.max_hp = 500
        m.db.dmg_min = m.db.dmg_max = damage
        m.db.short_name = key
        return m

    def elemental(self):
        self.p.db.race = "Human"
        self.guild("Stormbinder", 20)
        self.p.db.level = 45

    def test_race_creation_drawbacks_and_guilds(self):
        r = races.find_race("ettin")
        self.assertIn(r, races.ordered_starter_races())
        self.assertTrue(races.can_pick(self.p, r))
        self.assertLess(r["stats"]["DEX"], 10)
        self.assertGreater(r["stats"]["STR"], 10)
        sheet = races.format_qualitative_race_sheet(self.p, r)
        self.assertIn("Frostmere", sheet)
        self.assertNotIn("flank", sheet)
        self.guild("Ironbound", 20)
        for g in ("Ashen Fist", "Mage", "Arcane Evoker"):
            self.assertTrue(guild_lineup.race_bar(self.p, g), g)
        self.assertFalse(guild_lineup.race_bar(self.p, "Ironbound"))
        self.assertIn("ettin", newbie_onboarding._build_playable_races())

    def test_two_helmets_both_count(self):
        a = self.helm("Iron helm", armor_bonus=2, stats={"int": 8}, covers_slots=["head", "eyes"])
        b = self.helm("Silver helm", armor_bonus=3, stats={"int": 8, "wis": 8}, covers_slots=["head", "eyes"])
        c = self.helm("Bronze helm", armor_bonus=1)
        self.assertTrue(eq.do_wear(self.p, a))
        one = combat.armor_reduction(self.p)
        first = gear_sets_bis.sum_equipped_regen(self.p)
        self.msgs.clear()
        self.assertTrue(eq.do_wear(self.p, b))
        self.assertEqual((a.db.worn_slot, b.db.worn_slot), ("head", "second head"))
        self.assertIn("You feel witty.", "\n".join(self.msgs).splitlines())
        self.assertTrue(any("Your brain" in m for m in self.msgs), self.msgs)
        both = gear_sets_bis.sum_equipped_regen(self.p)
        self.assertEqual(both["raw_int"], first["raw_int"] + 8)
        self.assertEqual(both["raw_wis"], 8)
        self.assertEqual(combat.armor_reduction(self.p), one + 4)
        self.assertIn("second head", eq.equipment_box(self.p))
        self.assertFalse(eq.do_wear(self.p, c))
        races.reset_to_ghost(self.p)
        self.assertFalse(b.db.worn_slot)
        self.assertEqual(b.location, self.p)

    def test_other_races_wear_one_helmet(self):
        self.p.db.race = "Human"
        a, b = self.helm("Iron helm"), self.helm("Silver helm")
        self.assertTrue(eq.do_wear(self.p, a))
        self.assertFalse(eq.do_wear(self.p, b))

    def test_rare_flavour_and_cooldown(self):
        with patch("world.ettin.random.random", return_value=0.99):
            self.assertIsNone(ettin.maybe_disagree(self.p))
        with patch("world.ettin.random.random", return_value=0.0):
            self.assertIsNotNone(ettin.maybe_disagree(self.p, now=1000))
            self.assertIsNone(ettin.maybe_disagree(self.p, now=1010))
            self.assertIsNotNone(ettin.maybe_disagree(self.p, now=1400))
        for line in ettin.DISAGREEMENTS:
            self.assertLessEqual(len(line), 36, line)

    def test_head_crits_synergy_and_adaptation(self):
        m = self.monster()
        with patch("world.ettin.random.random", return_value=0.01):
            self.assertEqual(ettin.monster_crit(self.p, m, False), (True, True))
        for _ in range(ettin.ADAPT_AFTER - 1):
            combat.stop_combat(self.p)
            other = self.monster()
            ettin.remember(self.p, other)
        self.assertTrue(other.ndb.ettin_ambush)
        self.assertEqual(ettin.synergy(self.p, 100), 100)
        self.guild("Ironbound", 20)
        eq.do_wear(self.p, self.helm("Iron helm"))
        eq.do_wear(self.p, self.helm("Silver helm"))
        self.assertEqual(ettin.synergy(self.p, 100), 94)
        self.assertIn("Your heads guard each other's flank.", self.msgs)
        self.assertIn("ettin", ettin.ADAPTIVE_FEATURES)

    def test_frostmere_home(self):
        self.assertEqual(island_species.classify("an ettin warrior"), "ettin")
        self.assertTrue(island_species.allowed("ettin", "frostmere"))
        self.assertFalse(island_species.allowed("ettin", "misty_islands"))
        self.room1.tags.add("fm_pines", category="frostmere_id")
        self.assertTrue(island_species_runtime.ensure_ettin_home())
        self.assertFalse(island_species_runtime.ensure_ettin_home())
        home = island_species_runtime.home_room("et_gate")
        self.assertEqual(island_species_runtime.island_of(home), "frostmere")
        self.assertIn(home, [e.destination for e in self.room1.exits])
        yard = island_species_runtime.home_room("et_longhouse")
        self.assertTrue(any(o.db.is_monster and "ettin" in o.key for o in yard.contents))

    def test_golem_unlock_and_cast(self):
        self.elemental()
        for level in (10, 44):
            self.p.db.level = level
            self.assertNotIn("lava golem", spells.known_spells(self.p))
            self.assertEqual(lava_golem.problem(self.p), "Lava golem unlocks at level 45.")
        self.assertIn("character level 45", guild_menu.information_text(self.p, "Stormbinder").replace("\n", " "))
        self.assertIn("Character Level  : 45", guild_menu.help_card(self.p, "Stormbinder", "lava golem"))
        self.guild("Stormbinder", 1)
        self.p.db.level = 45
        self.assertIn("lava golem", spells.known_spells(self.p))
        self.elemental()
        self.assertIn("lava golem", spells.known_spells(self.p))
        self.assertIn(("lava golem", 45), guild_menu.guild_abilities("Stormbinder", "spell"))
        self.p.db.sp = 1000
        with patch("world.spell_chant.start", side_effect=lambda char, key, spec, cb, **kw: cb()) as start:
            spells.cast(self.p, "lava golem")
        start.assert_called_once()
        golem = lava_golem.active(self.p)
        self.assertIsNotNone(golem, self.msgs)
        self.assertLess(int(self.p.db.sp), 600)
        self.assertIn(lava_golem.SUMMON_LINE, self.msgs)
        self.assertFalse(combat.is_monster(golem))
        from world import chant_data
        self.assertEqual(chant_data.line("lava golem"), "You chant: ignatum terrens")
        for line in (chant_data.line("lava golem"), lava_golem.SUMMON_LINE, lava_golem.CRUMBLE_LINE):
            self.assertLessEqual(len(line), 36)

    def test_golem_restricted_cost_cooldown_expiry(self):
        self.elemental()
        self.p.db.max_sp = 1000
        self.p.db.sp = 499
        self.assertIsNone(lava_golem.summon(self.p))
        self.assertEqual(int(self.p.db.sp), 499)
        self.p.db.sp = 1000
        g = lava_golem.summon(self.p)
        self.assertEqual(int(self.p.db.sp), 500)
        self.assertTrue(30 <= float(g.db.lava_golem_expires) - time.time() <= 60)
        self.assertIsNone(lava_golem.summon(self.p))
        g.db.lava_golem_expires = time.time() - 1
        lava_golem.expire(g.pk)
        self.assertIsNone(lava_golem.active(self.p))
        self.assertIn(lava_golem.CRUMBLE_LINE, self.msgs)
        self.p.db.sp = 1000
        self.assertIsNone(lava_golem.summon(self.p))
        self.p.db.lava_golem_ready_at = 0
        self.assertIsNotNone(lava_golem.summon(self.p))
        self.guild("Arcane Evoker", 20)
        self.assertNotIn("lava golem", spells.known_spells(self.p))

    def test_golem_tanks_monster_attacks(self):
        self.elemental()
        self.p.db.sp = self.p.db.max_sp = 1000
        g = lava_golem.summon(self.p)
        m = self.monster()
        start = int(g.db.hp)
        for _ in range(20):
            lines, hits = combat._monster_attacks(self.p, m, combat.settings(self.p))
            self.assertEqual(hits, 0)
        self.assertEqual(int(self.p.db.hp), 1000)
        self.assertIsNotNone(lava_golem.active(self.p))
        self.assertGreater(int(g.db.max_hp), int(self.p.db.max_hp) * 5)
        self.assertLess(int(g.db.hp), int(g.db.max_hp))
        self.assertGreaterEqual(start, 8000)
        g.db.hp = 1
        combat._monster_attacks(self.p, m, combat.settings(self.p))
        self.assertIsNone(lava_golem.active(self.p))
        self.assertIn(lava_golem.CRUMBLE_LINE, self.msgs)

    def test_golem_follows_with_pet_delay(self):
        self.elemental()
        self.p.db.sp = self.p.db.max_sp = 1000
        g = lava_golem.summon(self.p)
        with patch("world.delayed_followers.random.randint", return_value=4):
            self.p.move_to(self.room2, quiet=True)
        self.assertEqual(g.location, self.room1)
        self.assertTrue(delayed_followers.pending(g))
        self.assertEqual(delayed_followers._pending[g.pk]["kind"], "lava")
        m = self.monster()
        self.assertFalse(lava_golem.intercept(self.p, m))
        self.assertTrue(delayed_followers.arrive(g.pk))
        self.assertEqual(g.location, self.room2)
        self.assertTrue(lava_golem.intercept(self.p, m))

    def test_farming_gets_monster_counter_without_nerf(self):
        self.elemental()
        self.p.db.max_sp = 1000
        stats = []
        for i in range(lava_golem.FARM_AFTER):
            old = lava_golem.active(self.p)
            if old:
                lava_golem.crumble(old)
            self.p.db.lava_golem_ready_at = 0
            self.p.db.sp = 1000
            g = lava_golem.summon(self.p)
            stats.append((int(g.db.max_hp), bool(g.db.lava_golem_adapted)))
        self.assertEqual([s[1] for s in stats], [False, False, True])
        self.assertEqual(len({s[0] for s in stats}), 1)
        m = self.monster()
        self.assertTrue(lava_golem.intercept(self.p, m))
        self.assertFalse(lava_golem.intercept(self.p, m))
        lava_golem.crumble(g)
        self.p.db.lava_golem_ready_at = 0
        self.p.db.sp = 1000
        self.p.location = self.room2
        fresh = lava_golem.summon(self.p)
        self.assertFalse(fresh.db.lava_golem_adapted)


