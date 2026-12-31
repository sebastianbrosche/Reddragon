"""Tests for HOLM timed global events and Grand Ticket Lottery."""

import random
import time

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.equipment import take_coin_piles
from commands.events_cmd import CmdEvents, CmdLottery
from world import combat, combat_control, global_events as GE, prestige, shop_economy, stat_engine


class TestGlobalEvents(EvenniaTest):
    def setUp(self):
        super().setUp()
        # Ensure clean script state per test.
        existing = GE._find_script()
        if existing is not None:
            existing.delete()
        GE._sync_cache(None)
        GE._CACHE["loaded"] = False
        self.scr = GE.ensure_global_event_script()
        self.char1.db.level = 10
        self.char1.db.xp = 0
        self.char1.db.stats = {"STR": 12, "DEX": 11, "CON": 10, "STA": 10, "INT": 14, "WIS": 13, "CHA": 10}
        self.char1.db.skills = {"double_hit": 75, "stun": 5, "parry": 0}
        prestige.ensure(self.char1)
        self.char1.db.mastery = {"spark": 80, "dodge": 4, "meditate": 0}

    def tearDown(self):
        GE.expire_active_event(announce=False)
        existing = GE._find_script()
        if existing is not None:
            existing.delete()
        GE._sync_cache(None)
        GE._CACHE["loaded"] = False
        super().tearDown()

    def test_script_creation_and_interval(self):
        self.assertIsNotNone(self.scr)
        self.assertEqual(self.scr.key, GE.SCRIPT_KEY)
        self.assertEqual(int(self.scr.interval), GE.DEFAULT_INTERVAL)
        self.assertTrue(self.scr.persistent)

        updated = GE.set_event_interval(900)
        self.assertEqual(updated, 900)
        self.assertEqual(int(self.scr.interval), 900)

        # Clamped to minimum 30s
        clamped = GE.set_event_interval(5)
        self.assertEqual(clamped, GE.MIN_INTERVAL)

    def test_golden_rain_spawns_collectible_gold_in_city_rooms(self):
        r1 = create_object("typeclasses.rooms.Room", key="Heart of Valenholm")
        r1.db.illium_id = "test_heart_of_illium"
        r1.tags.add("test_heart_of_illium", category="illium_id")
        r2 = create_object("typeclasses.rooms.Room", key="Valenholm Market Square")
        r2.db.illium_id = "test_market_square"
        r2.tags.add("test_market_square", category="illium_id")

        res = GE.trigger_event("golden_rain", rooms=[r1, r2], rng=random.Random(42))
        self.assertEqual(res["key"], "golden_rain")
        self.assertEqual(res["rooms_hit"], 2)
        self.assertGreater(res["total_gold"], 0)

        piles_r1 = [o for o in r1.contents if getattr(o.db, "is_coin_pile", False)]
        piles_r2 = [o for o in r2.contents if getattr(o.db, "is_coin_pile", False)]
        self.assertEqual(len(piles_r1), 1)
        self.assertEqual(len(piles_r2), 1)
        pile_gold = int(piles_r1[0].db.gold)
        self.assertGreaterEqual(pile_gold, GE.GOLDEN_RAIN_MIN_GOLD)

        before = shop_economy.purse(self.char1)
        take_coin_piles(self.char1, piles_r1)
        self.assertEqual(shop_economy.purse(self.char1), before + pile_gold)

    def test_stat_surge_multiplies_10x_and_reverts_cleanly(self):
        base_str = stat_engine.stat(self.char1, "STR")
        base_int = stat_engine.stat(self.char1, "INT")
        raw_db_before = dict(self.char1.db.stats)

        # Monsters should not get the player surge.
        mob = create_object("typeclasses.objects.Object", key="Goblin Grunt", location=self.room1)
        mob.db.is_monster = True
        mob.db.stats = {"STR": 10, "DEX": 10, "CON": 10, "STA": 10, "INT": 10, "WIS": 10, "CHA": 10}
        mob_base_str = stat_engine.stat(mob, "STR")

        res = GE.trigger_event("stat_surge", duration=180, multiplier=10)
        self.assertEqual(res["key"], "stat_surge")
        self.assertEqual(GE.stat_multiplier(), 10)
        self.assertEqual(stat_engine.stat(self.char1, "STR"), base_str * 10)
        self.assertEqual(stat_engine.stat(self.char1, "INT"), base_int * 10)
        self.assertEqual(stat_engine.stat(mob, "STR"), mob_base_str)
        # Permanent DB stats untouched.
        self.assertEqual(dict(self.char1.db.stats), raw_db_before)

        # Simulate expiry.
        active = dict(self.scr.db.active_event)
        active["expires_at"] = time.time() - 1
        self.scr.db.active_event = active
        GE._sync_cache(active)

        self.assertIsNone(GE.get_active_event())
        self.assertEqual(GE.stat_multiplier(), 1)
        self.assertEqual(stat_engine.stat(self.char1, "STR"), base_str)
        self.assertEqual(stat_engine.stat(self.char1, "INT"), base_int)

    def test_skills_maxed_boosts_to_100_and_reverts(self):
        self.assertEqual(prestige.mastery(self.char1, "spark"), 80)
        self.assertEqual(prestige.mastery(self.char1, "meditate"), 0)
        self.assertEqual(combat._trained_skill_pct(self.char1, "double_hit"), 75)
        self.assertEqual(combat_control._skill_pct(self.char1, "parry"), 0.0)

        GE.trigger_event("skills_maxed", duration=180)
        self.assertEqual(prestige.mastery(self.char1, "spark"), 100)
        self.assertEqual(prestige.mastery(self.char1, "meditate"), 100)
        self.assertEqual(combat._trained_skill_pct(self.char1, "double_hit"), 100)
        self.assertEqual(combat_control._skill_pct(self.char1, "parry"), 100.0)

        # Expire and confirm exact baseline restored.
        GE.expire_active_event(announce=False)
        self.assertEqual(prestige.mastery(self.char1, "spark"), 80)
        self.assertEqual(prestige.mastery(self.char1, "meditate"), 0)
        self.assertEqual(combat._trained_skill_pct(self.char1, "double_hit"), 75)
        self.assertEqual(combat_control._skill_pct(self.char1, "parry"), 0.0)

    def test_skills_reversed_flips_trained_and_untrained_and_reverts(self):
        GE.trigger_event("skills_reversed", duration=180)
        # Trained (>5) -> 5
        self.assertEqual(prestige.mastery(self.char1, "spark"), 5)
        self.assertEqual(combat._trained_skill_pct(self.char1, "double_hit"), 5)
        # Untrained (<=5) -> 100
        self.assertEqual(prestige.mastery(self.char1, "dodge"), 100)
        self.assertEqual(prestige.mastery(self.char1, "meditate"), 100)
        self.assertEqual(combat_control._skill_pct(self.char1, "stun"), 100.0)
        self.assertEqual(combat_control._skill_pct(self.char1, "parry"), 100.0)

        GE.expire_active_event(announce=False)
        self.assertEqual(prestige.mastery(self.char1, "spark"), 80)
        self.assertEqual(prestige.mastery(self.char1, "dodge"), 4)
        self.assertEqual(prestige.mastery(self.char1, "meditate"), 0)
        self.assertEqual(combat._trained_skill_pct(self.char1, "double_hit"), 75)
        self.assertEqual(combat_control._skill_pct(self.char1, "stun"), 5.0)

    def test_xp_lottery_awards_online_player(self):
        xp_before = int(self.char1.db.xp or 0)
        res = GE.trigger_event("xp_lottery", candidates=[self.char1], rng=random.Random(7))
        self.assertEqual(res["key"], "xp_lottery")
        self.assertEqual(res["winner"], self.char1)
        self.assertGreaterEqual(res["xp_awarded"], 5000)
        self.assertEqual(int(self.char1.db.xp), xp_before + res["xp_awarded"])

    def test_ticket_lottery_buy_draw_payout_and_reset(self):
        # Empty draw rolls over pot
        rollover = GE.trigger_event("ticket_lottery")
        self.assertTrue(rollover["rollover"])
        self.assertEqual(rollover["pot"], GE.LOTTERY_SEED_POT + GE.LOTTERY_ROLLOVER_BONUS)

        # Give char1 gold and buy 3 tickets
        shop_economy.add_purse(self.char1, 2000)
        purse_before_buy = shop_economy.purse(self.char1)
        buy = GE.buy_lottery_tickets(self.char1, count=3)
        self.assertTrue(buy["ok"])
        self.assertEqual(buy["cost"], 3 * GE.TICKET_PRICE)
        self.assertEqual(buy["player_tickets"], 3)
        self.assertEqual(shop_economy.purse(self.char1), purse_before_buy - 3 * GE.TICKET_PRICE)

        expected_pot = GE.LOTTERY_SEED_POT + GE.LOTTERY_ROLLOVER_BONUS + 3 * (GE.TICKET_PRICE - GE.TICKET_PRICE * GE.LOTTERY_HOUSE_PERCENT // 100)
        st = GE.get_lottery_status(self.char1)
        self.assertEqual(st["pot"], expected_pot)
        self.assertEqual(st["total_tickets"], 3)

        # Insufficient gold rejected
        fail = GE.buy_lottery_tickets(self.char2, count=1)
        self.assertFalse(fail["ok"])

        # Draw winner -> char1 holds all tickets, must win full pot, then pot resets
        purse_before_draw = shop_economy.purse(self.char1)
        draw = GE.trigger_event("ticket_lottery", rng=random.Random(1))
        self.assertFalse(draw["rollover"])
        self.assertEqual(draw["winner"], self.char1)
        self.assertEqual(draw["pot"], expected_pot)
        self.assertEqual(shop_economy.purse(self.char1), purse_before_draw + expected_pot)

        after = GE.get_lottery_status(self.char1)
        self.assertEqual(after["pot"], GE.LOTTERY_SEED_POT)
        self.assertEqual(after["total_tickets"], 0)
        self.assertEqual(after["player_tickets"], 0)
        self.assertIsNotNone(after["last_winner"])
        self.assertEqual(after["last_winner"]["char_key"], self.char1.key)

    def test_events_and_lottery_commands(self):
        shop_economy.add_purse(self.char1, 1000)
        cmd_l = CmdLottery()
        cmd_l.caller = self.char1
        cmd_l.args = "buy 2"
        cmd_l.func()
        self.assertEqual(GE.get_lottery_status(self.char1)["player_tickets"], 2)

        cmd_e = CmdEvents()
        cmd_e.caller = self.char1
        cmd_e.args = ""
        cmd_e.func()
