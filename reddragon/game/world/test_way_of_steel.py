"""
Tests for Way of Steel branches, specialties, stances and endurance.

Run: cd game && evennia test --settings settings.py world.test_way_of_steel
No em dashes or en dashes.
"""

import random

from evennia.utils.test_resources import EvenniaTest
from evennia.utils.create import create_object

from world import way_of_steel as WS


class WayOfSteelTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        c = self.char1
        c.db.char_class = "Ironbound"
        c.db.level = 40
        c.db.guild_level = 20
        c.db.main_guild_levels = {"Ironbound": 20}
        c.db.xp = 10 ** 12
        c.db.max_ep = 100
        c.db.ep = 10
        c.db.max_hp = 200
        c.db.hp = 100

    def sword(self, name="Iron longsword"):
        w = create_object("typeclasses.objects.Object", key=name, location=self.char1)
        w.db.wielded = True
        return w

    def mob(self, name="a skeleton"):
        m = create_object("typeclasses.objects.Object", key=name, location=self.room1)
        m.db.hp = 100
        m.db.max_hp = 100
        m.db.is_monster = True
        return m

    def test_branch_names_map_to_iom(self):
        self.assertEqual(WS.resolve_branch("knight"), "oathknight")
        self.assertEqual(WS.resolve_branch("defender"), "bulwark")
        self.assertEqual(WS.resolve_branch("berserker"), "bloodreaver")
        self.assertEqual(WS.resolve_branch("champion of the crown"), "crown_sovereign")
        self.assertEqual(WS.resolve_branch("thruster"), "spearbreaker")

    def test_first_branches_need_guild_level_20(self):
        self.char1.db.guild_level = 12
        self.char1.db.main_guild_levels = {"Ironbound": 12}
        msg = WS.join_branch(self.char1, "oathknight")
        self.assertIn("Guild Level 20", msg)
        self.assertEqual(WS.paths(self.char1), {})

    def test_join_and_advance_follow_iom_order(self):
        self.assertIn("Oathknight", WS.join_branch(self.char1, "knight"))
        msg = WS.advance_branch(self.char1, "oathknight")
        self.assertIn("level 2", msg)
        self.assertTrue(WS.has_skill(self.char1, "biofeedback"))
        self.assertFalse(WS.has_skill(self.char1, "multiweapons"))
        text = WS.branch_skills_text("bulwark")
        self.assertIn("Level 10: shield deflection, defensive stance", text)

    def test_non_steel_refused(self):
        self.char1.db.char_class = "Arcane Evoker"
        self.assertIn("Way of Steel", WS.join_branch(self.char1, "knight"))

    def test_existing_character_unaffected_until_joining(self):
        self.assertEqual(WS.paths(self.char1), {})
        self.assertEqual(WS.stance(self.char1), "balanced")
        self.assertEqual(WS.parry_mult(self.char1), 1.0)
        self.assertEqual(WS.outgoing_mult(self.char1), 1.0)

    def _set(self, **kw):
        data = WS.paths(self.char1)
        data.update(kw)
        self.char1.db.steel_paths = data

    def test_specialty_requirements(self):
        self._set(oathknight=10)
        self.assertIn("another first branch", WS.join_check(self.char1, "spearbreaker"))
        self._set(bulwark=5)
        self.assertIn("another first branch", WS.join_check(self.char1, "spearbreaker"))
        self._set(bulwark=10)
        self.assertIsNone(WS.join_check(self.char1, "spearbreaker"))
        self.assertIn("Bloodreaver", WS.join_check(self.char1, "wildlander"))

    def test_capstone_requirements_and_cost(self):
        self.assertIn("Crown Sovereign needs", WS.join_check(self.char1, "crown_sovereign"))
        self._set(oathknight=10, bulwark=10, bloodreaver=10, spearbreaker=10)
        self.assertIsNone(WS.join_check(self.char1, "crown_sovereign"))
        self.assertGreater(WS.advance_cost("crown_sovereign", 2), WS.advance_cost("spearbreaker", 2))
        self.assertGreater(WS.advance_cost("spearbreaker", 2), WS.advance_cost("oathknight", 2))
        WS.join_branch(self.char1, "crown_sovereign")
        self._set(crown_sovereign=2, spearbreaker=5)
        self.assertIn("specialties", WS.advance_branch(self.char1, "crown_sovereign"))

    def test_stance_tradeoff(self):
        self.assertIn("Bloodreaver", WS.set_stance(self.char1, "aggressive"))
        self._set(bloodreaver=10, bulwark=10)
        self.assertIn("aggressive", WS.set_stance(self.char1, "aggressive"))
        self.assertLess(WS.parry_mult(self.char1), 1.0)
        self.assertGreater(WS.outgoing_mult(self.char1), 1.0)
        self.assertGreater(WS.crit_bonus(self.char1), 0.0)
        WS.set_stance(self.char1, "defensive")
        self.assertGreater(WS.parry_mult(self.char1), 1.0)
        self.assertLess(WS.incoming_mult(self.char1), 1.0)

    def test_endurance_from_hits(self):
        gained = WS.restore_endurance(self.char1, 2)
        self.assertGreater(gained, 0)
        self.assertEqual(int(self.char1.db.ep), 10 + gained)
        self.char1.db.char_class = "Arcane Evoker"
        self.assertEqual(WS.restore_endurance(self.char1, 2), 0)

    def test_weapon_families(self):
        w = self.sword("Steel hunting spear")
        self.assertEqual(WS.weapon_family(self.char1), "spear")
        w.key = "Battle axe"
        self.assertEqual(WS.weapon_family(self.char1), "axe")
        w.key = "Flanged steel mace"
        self.assertEqual(WS.weapon_family(self.char1), "mace")
        w.key = "Leather whip"
        self.assertEqual(WS.weapon_family(self.char1), "whip")

    def test_spear_bleed_and_first_strike(self):
        self.sword("Steel hunting spear")
        self._set(spearbreaker=10)
        m = self.mob("a wolf")
        rng = random.Random(1)
        lines = WS.after_hit(self.char1, m, 10, first_round=True, rng=rng)
        self.assertTrue(lines)
        self.assertLess(int(m.db.hp), 100)

    def test_stun_is_percentage_and_uses_dr(self):
        self.sword("Flanged steel mace")
        self._set(wildlander=8, bloodreaver=5)
        stunned = 0
        for seed in range(60):
            m = self.mob("a goblin %d" % seed)
            WS.after_hit(self.char1, m, 10, rng=random.Random(seed))
            if int(getattr(m.ndb, "stunned_rounds", 0) or 0) > 0:
                stunned += 1
                self.assertLessEqual(int(m.ndb.stunned_rounds), 2)
        self.assertLess(stunned, 60)

    def test_paladin_lay_hands(self):
        self.char1.db.char_class = "Paladin"
        self.char1.db.main_guild_levels = {"Paladin": 10}
        self.char1.db.guild_level = 10
        self.assertGreaterEqual(WS.branch_level(self.char1, "paladin"), 4)
        msg = WS.lay_hands(self.char1)
        self.char1.db.ep = 60
        msg = WS.lay_hands(self.char1)
        self.assertIn("lay hands", msg)
        self.assertGreater(int(self.char1.db.hp), 100)

    def test_prose_pools_are_deep_and_plain(self):
        for name, pool in WS.PROSE_POOLS.items():
            self.assertGreaterEqual(len(pool), 20, name)
            self.assertEqual(len(set(pool)), len(pool), name)
            for line in pool:
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)
                self.assertNotIn("|", line)

    def test_commands_registered(self):
        from commands.way_of_steel_cmds import way_of_steel_commands
        keys = {c.key for c in way_of_steel_commands()}
        self.assertEqual(keys, {"branch", "stance", "warcry", "layhands"})
