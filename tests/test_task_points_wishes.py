"""Standalone tests for HOLM Task Points, Wishes, and Equipment Sacrifice.

Run from the repo root:
    /workspace/reddragon/venv/bin/python tests/test_task_points_wishes.py
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "game"))

from world.content_packs import task_points_wishes as tp  # noqa: E402

MODULE_PATH = os.path.join(ROOT, "game", "world", "content_packs", "task_points_wishes.py")


class TestPolicy(unittest.TestCase):
    def test_no_pay_to_win(self):
        self.assertFalse(tp.PAY_TO_WIN_ALLOWED)
        self.assertFalse(tp.TASK_POINTS_PURCHASABLE)
        with self.assertRaises(tp.TaskPointPurchaseForbidden):
            tp.purchase_task_points(amount=100, money="real")

    def test_sources(self):
        self.assertEqual(set(tp.TP_SOURCES), {"quest", "exploration_milestone", "hidden_room", "equipment_sacrifice"})


class TestQuests(unittest.TestCase):
    def test_tiers_increase(self):
        vals = [tp.quest_tp_reward(t) for t in ("trivial", "minor", "standard", "major", "epic", "legendary")]
        self.assertEqual(vals, sorted(vals))
        self.assertEqual(tp.quest_tp_reward("newbie"), 1)
        self.assertEqual(tp.quest_tp_reward("highbie"), 10)

    def test_party_bonus(self):
        self.assertEqual(tp.quest_tp_reward("epic", party=True), 25)

    def test_unknown_tier(self):
        with self.assertRaises(ValueError):
            tp.quest_tp_reward("mythic")

    def test_award_once(self):
        r = tp.award_quest_tp(None, "prince_forrester", "lowbie")
        self.assertEqual(r["awarded"], 2)
        r2 = tp.award_quest_tp(r["record"], "prince_forrester", "lowbie")
        self.assertEqual(r2["awarded"], 0)
        self.assertEqual(r2["record"]["tp"], 2)


class TestExploration(unittest.TestCase):
    def test_milestones(self):
        self.assertEqual([m for m, _ in tp.EXPLORATION_MILESTONES], [5, 10, 25, 50, 75, 90, 100])

    def test_award_crossed(self):
        r = tp.award_exploration_tp(None, discovered_rooms=120, total_rooms=1000)
        self.assertEqual(r["awarded"], 15)
        r2 = tp.award_exploration_tp(r["record"], percent=26)
        self.assertEqual(r2["awarded"], 20)
        r3 = tp.award_exploration_tp(r2["record"], percent=100)
        self.assertEqual(r3["record"]["exploration_milestones"], [5, 10, 25, 50, 75, 90, 100])
        r4 = tp.award_exploration_tp(r3["record"], percent=100)
        self.assertEqual(r4["awarded"], 0)

    def test_hidden_rooms_once(self):
        r = tp.award_exploration_tp(None, percent=0, hidden_rooms=["smugglers_ledge"], secret_rooms=["sealed_vault"])
        self.assertEqual(r["awarded"], tp.HIDDEN_ROOM_TP + tp.SECRET_ROOM_TP)
        r2 = tp.award_exploration_tp(r["record"], percent=0, hidden_rooms=["smugglers_ledge"])
        self.assertEqual(r2["awarded"], 0)

    def test_percent_helper(self):
        self.assertEqual(tp.exploration_percent(50, 200), 25.0)
        self.assertEqual(tp.exploration_percent(5, 0), 0.0)

    def test_missing_args(self):
        with self.assertRaises(ValueError):
            tp.award_exploration_tp(None)


class TestSacrifice(unittest.TestCase):
    def test_common_ineligible(self):
        r = tp.calculate_sacrifice_tp({"name": "Rusty sword", "rarity": "common"})
        self.assertFalse(r["eligible"])
        self.assertEqual(r["tp"], 0)

    def test_rarity_scales(self):
        vals = [tp.calculate_sacrifice_tp({"name": "x", "rarity": k})["tp"]
                for k in ("uncommon", "rare", "set", "unique", "relic")]
        self.assertEqual(vals, sorted(vals))
        self.assertLess(vals[0], vals[-1])

    def test_age_raises_value(self):
        fresh = tp.calculate_sacrifice_tp({"name": "Blade", "rarity": "rare", "reboots_survived": 0})["tp"]
        old = tp.calculate_sacrifice_tp({"name": "Blade", "rarity": "rare", "reboots_survived": 4})["tp"]
        ancient = tp.calculate_sacrifice_tp({"name": "Blade", "rarity": "rare", "reboots_survived": 40})["tp"]
        self.assertGreater(old, fresh)
        self.assertEqual(ancient, int(3 * (1 + tp.AGE_BONUS_CAP)))

    def test_antique_flag(self):
        a = tp.calculate_sacrifice_tp({"name": "Buckle", "rarity": "set", "antique": True})["tp"]
        b = tp.calculate_sacrifice_tp({"name": "Buckle", "rarity": "set", "reboots_survived": 3})["tp"]
        self.assertEqual(a, b)

    def test_history(self):
        base = tp.calculate_sacrifice_tp({"name": "Axe", "rarity": "unique"})["tp"]
        marked = tp.calculate_sacrifice_tp({"name": "Axe", "rarity": "unique",
                                            "inscriptions": ["Slew the Brood Queen"], "famous_kills": 2})["tp"]
        self.assertEqual(marked, base + 3)
        capped = tp.calculate_sacrifice_tp({"name": "Axe", "rarity": "unique", "famous_kills": 99})["tp"]
        self.assertEqual(capped, base + tp.INSCRIPTION_CAP)

    def test_living(self):
        r = tp.calculate_sacrifice_tp({"name": "Whispering cloak", "rarity": "rare", "living": True, "bonded": True})
        self.assertEqual(r["rarity"], "living")
        self.assertEqual(r["tp"], 8 + tp.LIVING_BOND_BONUS)

    def test_quest_item(self):
        self.assertFalse(tp.calculate_sacrifice_tp({"name": "Crown", "rarity": "relic", "quest_item": True})["eligible"])

    def test_needs_altar_and_confirm(self):
        item = {"id": "u1", "name": "Relic blade", "rarity": "unique"}
        self.assertFalse(tp.sacrifice_equipment(None, [item], at_altar=False, confirm=True)["ok"])
        preview = tp.sacrifice_equipment(None, [item], confirm=False)
        self.assertFalse(preview["ok"])
        self.assertEqual(preview["preview_tp"], 8)
        self.assertEqual(preview["record"]["tp"], 0)

    def test_sacrifice_destroys(self):
        items = [{"id": "u1", "name": "Relic blade", "rarity": "unique"},
                 {"id": "c1", "name": "Stick", "rarity": "common"}]
        r = tp.sacrifice_equipment(None, items, confirm=True)
        self.assertTrue(r["ok"])
        self.assertEqual(r["destroyed"], ["u1"])
        self.assertEqual(r["record"]["tp"], 8)
        self.assertEqual(len(r["record"]["sacrificed_items"]), 1)

    def test_complete_set_bonus(self):
        pieces = [{"id": "s%d" % i, "name": "Azarian piece", "rarity": "set", "set_id": "azarian", "set_size": 3}
                  for i in range(3)]
        r = tp.sacrifice_equipment(None, pieces, confirm=True)
        self.assertEqual(r["awarded"], 3 * (5 + tp.SET_COMPLETE_BONUS))
        partial = tp.sacrifice_equipment(None, pieces[:2], confirm=True)
        self.assertEqual(partial["awarded"], 10)


class TestWishes(unittest.TestCase):
    CLASSIC = [
        "Greater XP Rate", "Greater Regeneration", "Greater Skill Max", "Greater Spell Max", "Greater Stats",
        "Greater HP", "Greater SP", "Greater EP", "Greater Critical", "Giant Size", "Midget Size",
        "Lesser XP Rate", "Lesser Regeneration", "Lesser Skill Max", "Lesser Spell Max", "Lesser Stats",
        "Lesser HP", "Lesser SP", "Lesser EP", "Lesser Critical", "Infravision", "Never Hungry",
        "Free Reincarnation",
    ]

    def test_classic_wishes_present(self):
        names = {w["name"] for w in tp.list_wishes()}
        for n in self.CLASSIC:
            self.assertIn(n, names)
        self.assertEqual(sum(1 for w in tp.WISHES.values() if w["name"].startswith("Greater Stat: ")), 7)
        self.assertIn("All Skills (Greater)", names)
        self.assertIn("All Spells (Lesser)", names)

    def test_holm_wishes_present(self):
        for k in ("tunnel_slip", "sea_legs", "antique_preservation", "prestige_echo", "pack_mule",
                  "deep_vault", "soft_landing", "soul_attunement", "keen_cartographer", "storm_lungs"):
            self.assertIn(k, tp.WISHES)

    def test_classic_costs(self):
        self.assertEqual(tp.GREATER_COSTS, (40, 90, 160, 250, 380, 530, 700, 900))
        self.assertEqual(tp.LESSER_COSTS, (20, 50, 90, 150, 230, 340, 470, 600))
        self.assertEqual(tp.wish_cost("free_reinc"), 25)

    def test_escalating_grant(self):
        rec = tp.new_character_record()
        rec["tp"] = 1000
        r1 = tp.grant_wish(rec, "greater_exp_rate")
        self.assertTrue(r1["ok"])
        self.assertEqual(r1["cost"], 40)
        r2 = tp.grant_wish(r1["record"], "greater_stats")
        self.assertEqual(r2["cost"], 90)
        r3 = tp.grant_wish(r2["record"], "lesser_hp")
        self.assertEqual(r3["cost"], 20)
        self.assertEqual(r3["record"]["tp"], 1000 - 150)
        self.assertEqual(rec["tp"], 1000)  # input not mutated

    def test_not_enough_tp(self):
        r = tp.grant_wish(None, "giant_size")
        self.assertFalse(r["ok"])

    def test_one_time_limit(self):
        rec = tp.new_character_record()
        rec["tp"] = 500
        r = tp.grant_wish(rec, "never_hungry")
        self.assertTrue(r["ok"])
        self.assertFalse(tp.grant_wish(r["record"], "never_hungry")["ok"])

    def test_giant_excludes_midget(self):
        rec = tp.new_character_record()
        rec["tp"] = 500
        r = tp.grant_wish(rec, "giant_size")
        self.assertFalse(tp.grant_wish(r["record"], "midget_size")["ok"])

    def test_prestige_prerequisite(self):
        rec = tp.new_character_record()
        rec["tp"] = 500
        self.assertFalse(tp.grant_wish(rec, "prestige_echo")["ok"])
        rec["prestige_rank"] = 1
        self.assertTrue(tp.grant_wish(rec, "prestige_echo")["ok"])

    def test_class_limit(self):
        rec = tp.new_character_record()
        rec["tp"] = 100000
        for _ in range(8):
            r = tp.grant_wish(rec, "greater_hp")
            self.assertTrue(r["ok"])
            rec = r["record"]
        self.assertFalse(tp.grant_wish(rec, "greater_hp")["ok"])

    def test_unknown(self):
        self.assertFalse(tp.grant_wish(None, "flying_carpet")["ok"])

    def test_list_filters(self):
        greaters = tp.list_wishes("greater")
        self.assertTrue(all(w["tier"] == "greater" for w in greaters))
        self.assertEqual(greaters[0]["next_cost"], 40)


class TestGeometry(unittest.TestCase):
    TUNNEL = {"width_m": 0.9, "ceiling_m": 1.6, "enclosure": "tunnel"}
    HALL = {"width_m": 8.0, "ceiling_m": 5.0, "enclosure": "enclosed"}

    def _giant(self, ranks):
        rec = tp.new_character_record()
        rec["wishes"]["giant_size"] = ranks
        return rec

    def test_metrics_metric(self):
        b = tp.body_metrics(self._giant(2))
        self.assertEqual(b["height_cm"], 175 + 60)
        self.assertEqual(b["carry_kg"], 60 + 80)

    def test_normal_fits_hall(self):
        self.assertEqual(tp.geometry_fit(None, self.HALL)["stance"], "standing")

    def test_giant_blocked_in_tunnel(self):
        r = tp.geometry_fit(self._giant(3), self.TUNNEL)
        self.assertFalse(r["can_enter"])

    def test_midget_fits_tunnel(self):
        rec = tp.new_character_record()
        rec["wishes"]["midget_size"] = 2
        self.assertTrue(tp.geometry_fit(rec, self.TUNNEL)["can_enter"])

    def test_giant_stoops_low_ceiling(self):
        room = {"width_m": 3.0, "ceiling_m": 2.2, "enclosure": "enclosed"}
        r = tp.geometry_fit(self._giant(2), room)
        self.assertTrue(r["can_enter"])
        self.assertIn(r["stance"], ("stooping", "crawling"))
        self.assertGreater(r["combat_penalty"], 0)


class TestNoDashes(unittest.TestCase):
    def test_module_source(self):
        with open(MODULE_PATH, encoding="utf-8") as fh:
            src = fh.read()
        self.assertEqual(src.count("\u2014"), 0)
        self.assertEqual(src.count("\u2013"), 0)

    def test_catalog_text(self):
        for w in tp.list_wishes():
            for field in ("name", "description"):
                self.assertNotIn("\u2014", w[field])
                self.assertNotIn("\u2013", w[field])


if __name__ == "__main__":
    unittest.main(verbosity=2)
