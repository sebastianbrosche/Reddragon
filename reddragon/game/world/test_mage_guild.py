"""
Tests for HOLM Mage deepening: Evoker and Elemental branches, IoM unlock order,
resistance study, amulet, stored spell, forms, Mist Mage conjured gear.

Run: cd game && evennia test --settings settings.py world.test_mage_guild
No em dashes or en dashes.
"""

from evennia.utils.test_resources import EvenniaTest
from evennia.utils.create import create_object

from world import guild_menu as GM
from world import mage_guild as MG


def _subseq(order, wanted):
    it = iter(order)
    return all(w in it for w in wanted)


class MageOrderTest(EvenniaTest):
    def test_evoker_base_follows_iom_order(self):
        names = [ab for ab, lvl in GM.guild_abilities("Arcane Evoker")]
        wanted = ["arcane light" if ab == "light" else ab for _, ab, _ in MG.IOM_ORDER["evoker"]]
        self.assertTrue(_subseq(names, wanted), names)

    def test_elemental_base_follows_iom_order(self):
        names = [ab for ab, lvl in GM.guild_abilities("Stormbinder")]
        wanted = ["arcane light" if ab == "light" else ab for _, ab, _ in MG.IOM_ORDER["elemental"]]
        self.assertTrue(_subseq(names, wanted), names)

    def test_branch_orders_match_listed_levels(self):
        for branch, rows in MG.IOM_ORDER.items():
            levels = [gl for gl, ab, kind in rows]
            self.assertEqual(levels, sorted(levels), branch)

    def test_abilities_registered(self):
        from world import spells
        for key in ("fire bolt", "store spell", "mist form", "body of nether", "stone rain"):
            self.assertIn(key, spells.SPELLS, key)


class MageBranchTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        c = self.char1
        c.db.race = "human"
        c.db.char_class = "Arcane Evoker"
        c.db.level = 60
        c.db.xp = 10 ** 10
        c.db.guild_level = 20
        c.db.main_guild_levels = {"Arcane Evoker": 20}
        c.db.sp = c.db.max_sp = 500
        c.db.hp = c.db.max_hp = 300

    def test_join_requires_base_20(self):
        self.char1.db.guild_level = 10
        self.char1.db.main_guild_levels = {"Arcane Evoker": 10}
        msg = MG.join_branch(self.char1, "evoker of elements")
        self.assertIn("needs", msg)

    def test_join_and_advance_branch(self):
        msg = MG.join_branch(self.char1, "evoker of elements")
        self.assertIn("join", msg.lower())
        self.assertEqual(MG.branch_level(self.char1, "evoker_of_elements"), 1)
        self.assertIn("fire bolt", MG.known_branch_abilities(self.char1))
        msg = MG.advance_branch(self.char1, "evoker of elements")
        self.assertEqual(MG.branch_level(self.char1, "evoker_of_elements"), 2)
        MG.join_branch(self.char1, "evoker of ether")
        msg = MG.join_branch(self.char1, "evoker of acid")
        self.assertIn("needs", msg)

    def test_wrong_side_blocked(self):
        msg = MG.join_branch(self.char1, "fire mage")
        self.assertIn("Elemental", msg)

    def test_tempo(self):
        self.assertEqual(MG.tempo_rounds("acidic ray"), 4)
        self.assertEqual(MG.tempo_rounds("dissolving spray"), 1)
        self.assertEqual(MG.tempo_rounds("corrosive cloud"), 4)


class MageMechanicsTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        c = self.char1
        c.db.char_class = "Arcane Evoker"
        c.db.level = 40
        c.db.guild_level = 20
        c.db.sp = c.db.max_sp = 500
        self.mob = create_object("typeclasses.monsters.Monster", key="test drake", location=self.room1)
        self.mob.db.is_monster = True
        self.mob.db.hp = self.mob.db.max_hp = 500
        self.mob.db.resistances = ["fire"]
        self.mob.db.vulnerabilities = ["cold"]
        c.move_to(self.room1, quiet=True)

    def test_study_reads_resistances(self):
        text = MG.study(self.char1, self.mob)
        self.assertIn("fire: small", text)
        self.assertIn("cold: weak spot", text)

    def test_amulet_charge_and_focus(self):
        MG.charge_amulet(self.char1)
        self.assertEqual(MG.amulet_charge(self.char1), 1)
        MG.focus_amulet(self.char1, "acid")
        self.assertEqual(MG.amulet_focus(self.char1), "acid")

    def test_store_spell(self):
        self.char1.db.mastery = {"magic dart": 10}
        msg = MG.store_or_release(self.char1, "with magic dart")
        self.assertEqual(MG.stored_spell(self.char1), "magic dart")

    def test_mist_allows_conjured_only(self):
        from world import extreme_classes
        self.char1.db.sub_guild_levels = {"mist_mage": 9}
        self.char1.db.sub_guilds = ["Mist Mage"]
        robe = create_object("typeclasses.items.GameItem", key="plain robe", location=self.char1)
        ok, reason = extreme_classes.can_equip_item(self.char1, robe)
        self.assertFalse(ok)
        MG.conjure(self.char1, "flame blade")
        blade = [o for o in self.char1.contents if getattr(o.db, "conjured", False)][0]
        ok, reason = extreme_classes.can_equip_item(self.char1, blade)
        self.assertTrue(ok)

    def test_no_dashes_in_prose(self):
        for pool in (MG.EVOKE_LINES, MG.ELEMENT_LINES, MG.AMULET_LINES, MG.MIST_LINES):
            self.assertGreaterEqual(len(pool), 20)
            for line in pool:
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)
