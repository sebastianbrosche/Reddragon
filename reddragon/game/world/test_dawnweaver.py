"""Tests for the Dawnweaver deepening: healer, martyr, abjurer paths and IoM unlock order."""

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import dawnweaver as D


class DawnweaverTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        D.install()
        self.msgs = []
        c = self.char1
        c.msg = lambda text=None, **kw: self.msgs.append(text[0] if isinstance(text, tuple) else text)
        c.db.char_class = "Dawnweaver"
        c.db.main_guilds = ["Dawnweaver"]
        c.db.guild_level = 1
        c.db.main_guild_levels = {"Dawnweaver": 1}
        c.db.level = 20
        c.db.max_hp = 300
        c.db.hp = 150
        c.db.max_sp = 500
        c.db.sp = 500
        c.db.max_ep = 100
        c.db.ep = 20
        c.db.xp = 0
        c.db.sub_guild_levels = {}
        self.ally = self.char2
        self.ally.location = self.room1
        c.location = self.room1
        self.ally.db.max_hp = 300
        self.ally.db.hp = 100
        self.ally.db.max_ep = 100
        self.ally.db.ep = 10

    def _gl(self, guild, lvl):
        self.char1.db.guild_level = lvl
        self.char1.db.main_guild_levels = {guild: lvl}

    def test_weaver_order_follows_iom(self):
        rows = D.base_unlocks("Dawnweaver")
        names = [ab for ab, _ in rows]
        iom = [ab for ab, _ in D.WEAVER_ORDER]
        positions = [names.index(ab) for ab in iom]
        self.assertEqual(positions, sorted(positions))
        d = dict(rows)
        self.assertEqual(d["arcane light"], 1)
        self.assertEqual(d["hand of balance"], 2)
        self.assertEqual(d["cure light wounds"], 4)
        self.assertEqual(d["cure critical wounds"], 19)
        # Two at once: same IoM level.
        self.assertEqual(d["know alignment"], d["hand of balance"])

    def test_abjurer_order_follows_iom(self):
        d = dict(D.base_unlocks("Aegisweaver"))
        self.assertEqual(d["magic dart"], 2)
        self.assertEqual(d["lesser magical shield"], 12)
        self.assertEqual(d["lesser physical shield"], 20)
        self.assertEqual(d["lesser cold shield"], d["iron will"])

    def test_early_holy_attack_and_legacy(self):
        known = D.known_abilities(self.char1)
        self.assertIn("dawn judgment", known)
        self._gl("Dawnweaver", 3)
        # Old plan gave cure light wounds at GL 3; legacy keeps it.
        self.assertIn("cure light wounds", D.known_abilities(self.char1))

    def test_ranged_heal_on_ally(self):
        self._gl("Dawnweaver", 13)
        self.char1.db.sub_guild_levels = {"sun_mender": 1}
        before = self.ally.db.hp
        self.assertTrue(D.handle_cast(self.char1, "heal %s" % self.ally.key))
        self.assertGreater(self.ally.db.hp, before)

    def test_refresh_restores_endurance(self):
        self.char1.db.sub_guild_levels = {"sun_mender": 6}
        before = self.ally.db.ep
        D.handle_cast(self.char1, "refresh %s" % self.ally.key)
        self.assertGreater(self.ally.db.ep, before)

    def test_martyr_party_heal(self):
        self.char1.db.sub_guild_levels = {"vow_martyr": 1}
        before = self.ally.db.hp
        D.handle_cast(self.char1, "heal companions")
        self.assertGreaterEqual(self.ally.db.hp, before)

    def test_branch_gates(self):
        ok, _ = D.can_join_branch(self.char1, "sun_mender")
        self.assertFalse(ok)
        self._gl("Dawnweaver", 20)
        ok, why = D.can_join_branch(self.char1, "sun_mender")
        self.assertTrue(ok, why)
        D.join_branch(self.char1, "sun_mender")
        self.assertEqual(D.branch_level(self.char1, "sun_mender"), 1)
        self.assertIn("heal", D.known_abilities(self.char1))
        ok, _ = D.can_join_branch(self.char1, "high_prelate")
        self.assertFalse(ok)
        ok, _ = D.can_join_branch(self.char1, "living_avatar")
        self.assertFalse(ok)

    def test_branch_advance_costs_xp(self):
        self._gl("Dawnweaver", 20)
        D.join_branch(self.char1, "vow_martyr")
        self.char1.db.xp = 10
        msg = D.advance_branch(self.char1, "vow_martyr")
        self.assertIn("need", msg)
        self.char1.db.xp = 10 ** 9
        D.advance_branch(self.char1, "vow_martyr")
        self.assertEqual(D.branch_level(self.char1, "vow_martyr"), 2)

    def _abjurer(self, branch=None, lvl=0):
        self.char1.db.char_class = "Aegisweaver"
        self.char1.db.main_guilds = ["Aegisweaver"]
        self._gl("Aegisweaver", 20)
        if branch:
            self.char1.db.sub_guild_levels = {branch: lvl}

    def test_shield_reduces_matching_damage(self):
        self._abjurer()
        D.handle_cast(self.char1, "lesser fire shield")
        self.assertGreater(D.shield_reduction(self.char1, "fire"), 0.1)
        self.assertEqual(D.shield_reduction(self.char1, "physical"), 0.0)
        mob = create_object("typeclasses.objects.Object", key="fire imp", location=self.room1)
        mob.db.is_monster = True
        self.char1.db.hp = 200
        D.reconcile({self.char1: 300}, mob)
        self.assertGreater(self.char1.db.hp, 200)

    def test_reflection_hurts_attacker_without_protecting(self):
        self._abjurer("irrifletta", 1)
        D.handle_cast(self.char1, "hsieb")
        self.assertGreater(D.reflect_fraction(self.char1, "physical"), 0)
        mob = create_object("typeclasses.objects.Object", key="orc", location=self.room1)
        mob.db.is_monster = True
        mob.db.hp = 500
        self.char1.db.hp = 200
        D.reconcile({self.char1: 300}, mob)
        self.assertEqual(self.char1.db.hp, 200)
        self.assertLess(mob.db.hp, 500)

    def test_curse_makes_boss_more_vulnerable(self):
        self._abjurer("harbinger_of_anguish", 8)
        mob = create_object("typeclasses.objects.Object", key="stone boss", location=self.room1)
        mob.db.is_monster = True
        mob.db.hp = 9000
        mob.db.max_hp = 9000
        mob.db.boss = True
        D.handle_cast(self.char1, "boiling blood boss")
        self.assertGreater(D.curse_bonus(mob, "fire"), 0.2)
        self.assertEqual(D.curse_bonus(mob, "cold"), 0.0)

    def test_tip_moves_gold(self):
        from world import shop_economy

        shop_economy.add_purse(self.ally, 100)
        shop_economy.add_purse(self.char1, -shop_economy.purse(self.char1))
        out = D.tip(self.ally, "%s 25" % self.char1.key)
        self.assertEqual(shop_economy.purse(self.char1), 25)

    def test_no_dashes_in_prose(self):
        for pool in (D.HEAL_LINES, D.REFRESH_LINES, D.SHIELD_LINES, D.CURSE_LINES, D.HOLY_LINES):
            self.assertGreaterEqual(len(pool), 20)
            for line in pool:
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)
