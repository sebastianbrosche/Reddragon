"""
Unit tests for HOLM Ruler Ascendancy World Events and the Clover Masquerade.

Zero em dashes or en dashes.
"""

from __future__ import annotations

import random

from evennia.utils.test_resources import EvenniaTest

from world import room_lock as RL
from world import ruler_archetypes as RA
from world import ruler_ascendancy as ASC
from world import ruler_masquerade as MASQ


class TestRulerAscendancy(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.scr = ASC.ensure_ascendancy_script()
        self.scr.db.action_cooldown = 0
        self.scr.db.crisis_cooldown = 7200
        from world import shop_economy as SE
        SE.add_purse(self.char1, 1000)
        SE.add_purse(self.char2, 1000)

    def test_archetype_count_prose_pools_and_no_dashes(self):
        self.assertGreaterEqual(len(RA.ARCHETYPES), 15)
        for key in ("calculating_lord", "old_ways_snob", "peacemaker_queen", "dog_lover", "tyrant"):
            self.assertIn(key, RA.ARCHETYPES)
        for pool in (
            RA.TOWN_CRIER_POOL,
            RA.NPC_GOSSIP_POOL,
            RA.CALCULATING_LORD_NOTICES,
            RA.CRISIS_CHATTER_POOL,
            RA.OLD_WAYS_PROCLAMATIONS,
            RA.PEACEMAKER_PROCLAMATIONS,
        ):
            self.assertGreaterEqual(len(pool), 20)
            for line in pool:
                self.assertNotIn("\u2014", line)
                self.assertNotIn("\u2013", line)
                self.assertNotIn("|", line)  # uncoloured flavour

    def test_coronation_interface_and_distinct_rival(self):
        seen = []
        ASC.register_coronation_listener(lambda r, t, reason: seen.append((r["name"], reason)))
        ruler = ASC.on_coronation(archetype="dog_lover", reason="test", announced=False)
        rival = ASC.get_rival()
        self.assertEqual(ASC.get_ruler()["name"], ruler["name"])
        self.assertEqual(ruler["archetype"], "dog_lover")
        self.assertIn("street_dogs", ruler["likes"])
        self.assertNotEqual(ruler["name"], rival["name"])
        self.assertNotEqual(ruler["archetype"], rival["archetype"])
        self.assertTrue(any(r == "test" for _, r in seen))

    def test_calculating_lord_double_cross_and_expose(self):
        ASC.on_coronation(archetype="calculating_lord", announced=False)
        ok, _ = ASC.choose_side(self.char1, "people")
        self.assertTrue(ok)
        # Before exposing, people's petition secretly feeds the Lord's ledger
        ok, msg = ASC.perform_action(self.char1, "petition")
        self.assertTrue(ok)
        self.assertIn("palace", msg.lower())
        self.assertGreater(self.scr.db.side_scores["ruler"], 0)
        # Exposing uncovers the palace seal and reveals the double-cross
        ok, msg = ASC.perform_action(self.char1, "expose")
        self.assertTrue(ok)
        self.assertIn("exposed", msg.lower())
        self.assertTrue(ASC.get_state()["double_cross_revealed"])

    def test_old_ways_snob_restoration_closes_shops_and_auto_recovers(self):
        t0 = 100000.0
        ASC.on_coronation(archetype="old_ways_snob", announced=False, now=t0)
        eff = ASC.trigger_crisis(kind="old_ways_restoration", duration=99999, force=True, now=t0)
        self.assertEqual(eff["max_duration"], ASC.HARD_MAX_EFFECT_DURATION)
        closed, reason = ASC.is_shops_closed(now=t0 + 60)
        self.assertTrue(closed)
        self.assertIn("Restoration of the Old Ways", reason)
        # After 1 hour hard cap, automatically recovers
        closed_after, _ = ASC.is_shops_closed(now=t0 + ASC.HARD_MAX_EFFECT_DURATION + 5)
        self.assertFalse(closed_after)

    def test_ferry_strike_hard_cap_and_recovery(self):
        t0 = 200000.0
        ASC.on_coronation(archetype="merchant_prince", announced=False, now=t0)
        ASC.trigger_crisis(kind="ferry_strike", duration=7200, force=True, now=t0)
        halted, reason = ASC.is_ferry_strike(now=t0 + 100)
        self.assertTrue(halted)
        self.assertIn("strike", reason.lower())
        halted_after, _ = ASC.is_ferry_strike(now=t0 + ASC.HARD_MAX_EFFECT_DURATION + 1)
        self.assertFalse(halted_after)

    def test_peacemaker_queen_laws_and_great_gathering(self):
        t0 = 300000.0
        ASC.on_coronation(archetype="peacemaker_queen", announced=False, now=t0)
        vegan, items = ASC.is_vegan_edict_active()
        self.assertTrue(vegan)
        self.assertGreaterEqual(len(items), 4)
        self.assertGreater(ASC.vegan_item_price_multiplier("roast beef"), 1.2)
        self.assertLess(ASC.vegan_item_price_multiplier("warm lentil stew"), 1.0)
        self.assertTrue(ASC.is_outlaw_amnesty_active())
        self.assertGreater(ASC.town_violence_fine(), 0)

        # High harmony -> peace succeeds with deterministic rng
        self.scr.db.gathering_harmony = 30.0
        outcome, eff = ASC.resolve_great_gathering(now=t0, rng=random.Random(1))
        self.assertEqual(outcome, "peace")
        self.assertEqual(eff["kind"], "great_gathering_peace")
        self.assertLess(ASC.shop_price_multiplier(now=t0 + 10), 0.90)

    def test_masquerade_subdue_and_boon(self):
        t0 = 400000.0
        ASC.on_coronation(archetype="peacemaker_queen", announced=False, now=t0)
        st = MASQ.start_masquerade(duration=600, room=self.room1, now=t0, rng=random.Random(7))
        self.assertTrue(st["active"])
        ok, _ = MASQ.join_masquerade(self.char1, rng=random.Random(7))
        self.assertTrue(ok)
        ok, _ = MASQ.pledge_trust(self.char1, 100)
        self.assertTrue(ok)
        ok, msg = MASQ.watch_crowd(self.char1, rng=random.Random(7))
        self.assertTrue(ok)
        self.assertIn("masked crowd", msg.lower())

        # Unmask and eject the hidden traitor
        ok, msg = MASQ.unmask_suspect(self.char1, "envoy_traitor")
        self.assertTrue(ok)
        self.assertIn("blade", msg.lower())
        ok, _ = MASQ.eject_suspect(self.char1, "envoy_traitor")
        self.assertTrue(ok)

        # Another player attempts to break the truce; char1 subdues them within 30s!
        ok, _ = MASQ.attempt_breach(char=self.char2, now=t0 + 100)
        self.assertTrue(ok)
        self.assertEqual(MASQ.get_masquerade()["status"], "warning")
        ok, _ = MASQ.subdue_breaker(self.char1, now=t0 + 110)
        self.assertTrue(ok)
        self.assertEqual(MASQ.get_masquerade()["status"], "truce")

        # Ball concludes peacefully -> boon + pledge dividend + outcome logged
        res = MASQ.tick_masquerade(now=t0 + 605, rng=random.Random(7))
        self.assertEqual(res, "boon")
        self.assertEqual(self.char1.db.realm_title, "Keeper of the Velvet Truce")
        self.assertTrue(any(l["outcome"] == "boon" for l in (self.scr.db.masquerade_log or [])))

    def test_masquerade_shatter_locks_room_and_rewards_breaker(self):
        t0 = 500000.0
        ASC.on_coronation(archetype="peacemaker_queen", announced=False, now=t0)
        MASQ.start_masquerade(duration=600, room=self.room1, now=t0, rng=random.Random(3))
        MASQ.pledge_trust(self.char2, 100)
        MASQ.attempt_breach(char=self.char2, now=t0 + 50)
        # Nobody subdues within 30s -> pact shatters!
        res = MASQ.tick_masquerade(now=t0 + 85, rng=random.Random(3))
        self.assertEqual(res, "shattered")
        self.assertEqual(self.room1.db.room_lock_tier, RL.LOCK_SEALED)
        self.assertEqual(self.char2.db.realm_title, "Breaker of the Clover Truce")
        self.assertTrue(any(o.key == MASQ.BREAKER_ITEM for o in self.char2.contents))
        self.assertTrue(any(l["outcome"] == "shattered" for l in (self.scr.db.masquerade_log or [])))

    def test_reign_resolution_rival_crowned_and_rewards(self):
        ASC.on_coronation(archetype="tyrant", announced=False)
        rival_name = ASC.get_rival()["name"]
        ASC.choose_side(self.char1, "rival")
        ASC.perform_action(self.char1, "sabotage")
        ASC.perform_action(self.char1, "spy")
        res = ASC.resolve_reign()
        self.assertEqual(res["winner"], "rival")
        self.assertEqual(res["next_ruler"]["name"], rival_name)
        self.assertEqual(ASC.get_ruler()["name"], rival_name)
        self.assertTrue(bool(self.char1.db.realm_title))
        self.assertGreaterEqual(len(res["rewarded"]), 1)
