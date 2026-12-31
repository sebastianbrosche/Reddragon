"""Tests for NPC role hints, town reputation, rulers and outlaws."""

from unittest.mock import patch

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import town_reputation as TR


class TestTownReputation(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.street = create_object("typeclasses.rooms.Room", key="West Cloud Lane")
        self.street.tags.add("I_12_30", category="illium_id")
        self.char1.location = self.street
        self.char1.db.level = 12
        self.shop = create_object("typeclasses.cityfolk.CityNPC", key="Merchant Bram", location=self.street)
        self.shop.db.system_role = "merchant"
        self.shop.db.sells = [("torch", 5)]
        self.shop.db.buys = True
        self.guard = create_object("typeclasses.cityfolk.CityNPC", key="A Valenholm City Guard", location=self.street)
        self.guard.db.illium_kind = "guard"

    def dog(self, name="a wiry street dog"):
        d = create_object("typeclasses.monsters.Monster", key=name, location=self.street)
        d.db.is_monster = True
        d.db.eco_species = "dog"
        return d

    def test_town_detection(self):
        self.assertEqual(TR.town_of(self.street), "valenholm")
        self.assertEqual(TR.town_of(self.shop), "valenholm")
        isle = create_object("typeclasses.rooms.Room", key="Ravenmoor Harbor Square")
        isle.db.shop_island = "ravenmoor"
        self.assertEqual(TR.town_of(isle), "ravenmoor")

    def test_tiers(self):
        self.assertEqual(TR.tier_for(60), "honoured")
        self.assertEqual(TR.tier_for(20), "liked")
        self.assertEqual(TR.tier_for(0), "neutral")
        self.assertEqual(TR.tier_for(-20), "disliked")
        self.assertEqual(TR.tier_for(-60), "despised")

    def test_role_hints_once_per_type(self):
        self.char1.db.level = 3
        self.assertEqual(TR.npc_role(self.shop), "shopkeeper")
        first = TR.maybe_hint(self.char1, self.shop)
        self.assertIn("list", first)
        self.assertIsNone(TR.maybe_hint(self.char1, self.shop))
        self.assertIn("list", TR.maybe_hint(self.char1, self.shop, repeat=True))
        other = create_object("typeclasses.cityfolk.CityNPC", key="Broker Vesper", location=self.street)
        other.db.sells = [("torch", 5)]
        self.assertIsNone(TR.maybe_hint(self.char1, other))
        self.char1.db.level = 10
        self.assertIsNone(TR.maybe_hint(self.char1, self.shop, repeat=True))

    def test_roles(self):
        gm = create_object("typeclasses.cityfolk.CityNPC", key="Master Helena", location=self.street)
        gm.db.guild_master_for = "Dawnweaver"
        bank = create_object("typeclasses.cityfolk.CityNPC", key="A Bank Clerk", location=self.street)
        bank.db.system_role = "mail"
        self.assertEqual(TR.npc_role(gm), "guild_master")
        self.assertEqual(TR.npc_role(bank), "banker")
        self.assertEqual(TR.npc_role(self.guard), "guard")
        self.assertIsNone(TR.npc_role(self.dog()))

    def test_dog_kills_lower_reputation(self):
        before = TR.score_of(self.char1, "valenholm")
        TR.on_kill(self.char1, self.dog())
        self.assertLess(TR.score_of(self.char1, "valenholm"), before)

    def test_outlaw_after_threshold_under_dog_lover(self):
        ruler = {"name": "Queen Maren", "taste": "dog_lover", "taste_label": "a dog lover", "key": "valenholm:T:starseed"}
        with patch.object(TR, "ruler_of", return_value=ruler):
            for _ in range(9):
                TR.on_kill(self.char1, self.dog())
            self.assertFalse(TR.is_outlaw(self.char1, "valenholm"))
            TR.on_kill(self.char1, self.dog())
            self.assertTrue(TR.is_outlaw(self.char1, "valenholm"))
            self.assertEqual(TR.standing(self.char1, "valenholm"), "outlaw")
            self.assertIsNotNone(TR.service_refusal(self.char1, self.shop))
            self.assertIn("Outlaw of Valenholm", TR.look_suffix(self.char2, self.char1))
        # ruler changes: outlawry ends
        new_ruler = dict(ruler, key="valenholm:T2:butcher", taste="cat_hater")
        with patch.object(TR, "ruler_of", return_value=new_ruler):
            self.assertFalse(TR.is_outlaw(self.char1, "valenholm"))

    def test_no_outlaw_under_cat_hater(self):
        ruler = {"name": "King Aldric", "taste": "cat_hater", "taste_label": "a cat hater", "key": "k"}
        with patch.object(TR, "ruler_of", return_value=ruler):
            for _ in range(12):
                TR.on_kill(self.char1, self.dog())
            self.assertFalse(TR.is_outlaw(self.char1, "valenholm"))

    def test_effects_only_from_level_10(self):
        TR.adjust(self.char1, "valenholm", -60)
        self.assertEqual(TR.tier_of(self.char1, "valenholm"), "despised")
        self.assertIsNotNone(TR.service_refusal(self.char1, self.shop))
        self.assertGreater(TR.price_factor(self.char1, self.shop), 1.0)
        self.char1.db.level = 5
        self.assertIsNone(TR.service_refusal(self.char1, self.shop))
        self.assertEqual(TR.price_factor(self.char1, self.shop), 1.0)

    def test_disliked_prices_and_curt(self):
        TR.adjust(self.char1, "valenholm", -20)
        self.assertAlmostEqual(TR.price_factor(self.char1, self.shop), 1.15)
        self.assertAlmostEqual(TR.price_factor(self.char1, self.shop, selling=True), 0.85)
        self.assertIsNone(TR.service_refusal(self.char1, self.shop))
        self.assertIsNotNone(TR.curt_line(self.char1, self.shop))

    def test_donation_and_pardon_fine(self):
        TR.adjust(self.char1, "valenholm", -60)
        self.char1.db.gold = 5000
        TR.donate(self.char1, 100)
        self.assertEqual(TR.score_of(self.char1, "valenholm"), -50)
        TR.make_outlaw(self.char1, "valenholm")
        TR.pardon(self.char1, "fine")
        self.assertFalse(TR.is_outlaw(self.char1, "valenholm"))

    def test_pardon_quest(self):
        TR.make_outlaw(self.char1, "valenholm")
        TR.pardon(self.char1, "quest")
        for i in range(TR.PARDON_QUEST_GOAL):
            self.assertTrue(TR.is_outlaw(self.char1, "valenholm") or i == TR.PARDON_QUEST_GOAL)
            TR.on_quest_complete(self.char1, "q%d" % i)
        self.assertFalse(TR.is_outlaw(self.char1, "valenholm"))

    def test_guards_react(self):
        TR.make_outlaw(self.char1, "valenholm")
        self.assertEqual(TR.on_enter(self.char1, self.street), "outlaw")

    def test_line_pools(self):
        for pool in (TR.DISLIKED_LINES, TR.DESPISED_LINES, TR.OUTLAW_LINES):
            self.assertGreaterEqual(len(pool), 20)
            for line in pool:
                self.assertLessEqual(len(line), 38)
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)

    def test_reputation_text(self):
        text = TR.reputation_text(self.char1)
        self.assertIn("Valenholm", text)
        self.assertIn("Ruler:", text)
