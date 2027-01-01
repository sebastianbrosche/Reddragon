from unittest.mock import patch
from evennia.utils.test_resources import EvenniaTest
from world import overcap_play as OC
from world import guild_trees_200 as G2


class OvercapPlayTest(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.c = self.char1
        self.c.db.race = "human"
        self.c.db.mastery = {"attack": 95}
        self.c.db.kills = 0

    def test_locked_before_tree_maxed(self):
        ok, msg = OC.buy_step(self.c, "attack")
        self.assertFalse(ok)
        self.assertIn("guild tree", msg)

    def test_costs_rise(self):
        self.assertEqual(OC.tp_cost(100), G2.overcap_tp_cost(105))
        self.assertEqual(OC.tp_cost(105), 250)
        self.assertGreater(OC.tp_cost(110), OC.tp_cost(105))
        self.assertEqual(G2.overcap_train_xp_cost("attack", 100, 105), 150_000_000)
        self.assertEqual(G2.overcap_train_xp_cost("attack", 105, 110), 240_000_000)
        self.assertGreater(OC.power_pct(110) - OC.power_pct(105), OC.power_pct(105) - 100)

    def test_deed_and_tp_unlock(self):
        location = patch("world.guild_master_training.location_check", return_value=(True, ""))
        location.start()
        self.addCleanup(location.stop)
        self.addCleanup(setattr, OC, 'tree_gate', OC.tree_gate)
        self._gate = OC.tree_gate
        OC.tree_gate = lambda char, key=None: (True, "")
        ok, msg = OC.start_deed(self.c, "attack")
        self.assertTrue(ok, msg)
        ok, msg = OC.finish_deed(self.c, "attack")
        self.assertFalse(ok)
        self.c.db.kills = OC.deed_kills_needed(100)
        ok, msg = OC.finish_deed(self.c, "attack")
        self.assertTrue(ok, msg)
        self.assertEqual(OC.skill_cap(self.c, "attack"), 100)
        self.c.db.mastery = {"attack": 100}
        from world import quest_tp
        rec = quest_tp._load(self.c)
        rec["tp"] = 1000
        quest_tp._save(self.c, rec)
        ok, msg = OC.buy_step(self.c, "attack")
        self.assertTrue(ok, msg)
        self.assertEqual(OC.skill_cap(self.c, "attack"), 105)
        self.assertEqual(OC.tp_balance(self.c), 750)
        OC.tree_gate = self._gate
