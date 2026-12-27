"""Tests for HOLM guild mastery, bound guild items, and exploration rewards."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, GAME)

from world import guild_mastery as gm  # noqa: E402
from world import guilds as G  # noqa: E402
from world import freestanding_guilds as FG  # noqa: E402

WORLD_DIR = os.path.join(GAME, "world")
FILES = [
    os.path.join(WORLD_DIR, "guild_mastery.py"),
    os.path.abspath(__file__),
]


def train_all(state, guild, pct=100):
    for s in gm.guild_skills(guild):
        state["skills"][s] = pct


class TestCanon(unittest.TestCase):
    def test_every_canon_guild_has_bound_item(self):
        canon = set(G.GUILD_ORDER) | set(FG.FREESTANDING_GUILD_ORDER)
        self.assertEqual(canon, set(gm.BOUND_GUILD_ITEMS.keys()))
        self.assertEqual(len(canon), 21)

    def test_six_orders_and_cosmologist_covered(self):
        orders = {gm.guild_order_of(g) for g in gm.BOUND_GUILD_ITEMS}
        for name, _ in G.ALPHA_ORDERS:
            self.assertIn(name, orders)
        self.assertIn("Cosmologist", gm.BOUND_GUILD_ITEMS)
        for g in ("Cartographers' Guild", "Travelers' Guild", "Navigators' Guild",
                  "Order of the Trap Assassin"):
            self.assertIn(g, gm.BOUND_GUILD_ITEMS)

    def test_skills_match_canon(self):
        for g in gm.BOUND_GUILD_ITEMS:
            self.assertEqual(gm.guild_skills(g), list(G.GUILDS[g]["skills"]))

    def test_cartographer_tiers_match_tree(self):
        tree = FG.FREESTANDING_GUILDS["Cartographers' Guild"]["tree"]
        for node in tree:
            for skill in node["grants"]:
                self.assertIn(skill, gm.CARTOGRAPHER_SKILL_TIERS)
                if node["tier"] < 4:
                    self.assertEqual(gm.CARTOGRAPHER_SKILL_TIERS[skill], node["tier"], skill)

    def test_aliases(self):
        self.assertEqual(gm.resolve_guild_key("rogue"), "Nightblade")
        self.assertEqual(gm.resolve_guild_key("cartographer"), "Cartographers' Guild")
        self.assertEqual(gm.resolve_guild_key("trap assassin"), "Order of the Trap Assassin")
        self.assertIsNone(gm.resolve_guild_key("banana"))


class TestExploration(unittest.TestCase):
    def setUp(self):
        self.s = gm.new_player_state("Ana", "Ironbound")
        gm.register_area(self.s, "Ravenmoor", 8)

    def test_new_room_grants_xp_revisit_does_not(self):
        r = gm.record_room_discovery(self.s, "moor1", "Ravenmoor")
        self.assertTrue(r["new"])
        self.assertEqual(r["xp"], gm.XP_PER_NEW_ROOM)
        r2 = gm.record_room_discovery(self.s, "moor1", "Ravenmoor")
        self.assertFalse(r2["new"])
        self.assertEqual(r2["xp"], 0)
        self.assertEqual(self.s["exploration"]["xp"], gm.XP_PER_NEW_ROOM)

    def test_dungeon_rooms_pay_more(self):
        r = gm.record_room_discovery(self.s, "crypt1", "Old Crypt", is_dungeon=True)
        self.assertEqual(r["xp"], gm.XP_PER_NEW_DUNGEON_ROOM)

    def test_first_discoverer_bonus(self):
        r = gm.record_room_discovery(self.s, "moor1", "Ravenmoor", first_discoverer=True)
        self.assertEqual(r["xp"], 2 * gm.XP_PER_NEW_ROOM)

    def test_area_milestones(self):
        seen = []
        for i in range(1, 9):
            r = gm.record_room_discovery(self.s, "moor%d" % i, "Ravenmoor")
            seen.extend(r["milestones"])
        self.assertEqual(seen, [25, 50, 75, 100])
        exp = self.s["exploration"]
        self.assertEqual(exp["task_points"], 1 + 2 + 3 + 5)
        self.assertIn("Wanderer of Ravenmoor", exp["titles"])
        self.assertIn("Cartographer of Ravenmoor", exp["titles"])
        self.assertEqual(gm.area_completion_pct(self.s, "Ravenmoor"), 100)

    def test_total_rooms_argument(self):
        s = gm.new_player_state()
        gm.record_room_discovery(s, "a", "Isle", area_total_rooms=4)
        r = gm.record_room_discovery(s, "b", "Isle")
        self.assertEqual(r["area_pct"], 50)
        self.assertIn(50, r["milestones"])

    def test_summary(self):
        gm.record_room_discovery(self.s, "moor1", "Ravenmoor")
        summ = gm.exploration_summary(self.s)
        self.assertEqual(summ["rooms_discovered"], 1)
        self.assertEqual(summ["areas_visited"], 1)


class TestCartographerGate(unittest.TestCase):
    def setUp(self):
        self.s = gm.new_player_state("Map", "Sylvan Warden", "cartographer")
        gm.register_area(self.s, "Kobold Cave", 20, is_dungeon=True)
        gm.register_area(self.s, "Lizardman Temple", 20, is_dungeon=True)
        gm.register_area(self.s, "Mountain Temple", 20, is_dungeon=True)
        gm.register_area(self.s, "El Tajin Pyramid", 20, is_dungeon=True)

    def map_dungeon(self, name, count, prefix=None):
        prefix = prefix or name
        for i in range(count):
            gm.record_room_discovery(self.s, "%s-%d" % (prefix, i), name, is_dungeon=True)

    def test_tier1_trains_with_xp(self):
        r = gm.train_skill_with_xp(self.s, "survey", 1000)
        self.assertFalse(r["blocked"])
        self.assertEqual(r["pct"], 100)

    def test_tier2_blocked_without_dungeon_depth(self):
        r = gm.train_skill_with_xp(self.s, "read terrain", 100000)
        self.assertTrue(r["blocked"])
        self.assertEqual(r["pct"], 0)
        self.assertEqual(r["xp_used"], 0)
        self.assertIn("dungeon", r["reason"])

    def test_surface_rooms_do_not_count(self):
        gm.register_area(self.s, "Ravenmoor", 40)
        for i in range(40):
            gm.record_room_discovery(self.s, "moor%d" % i, "Ravenmoor")
        r = gm.train_skill_with_xp(self.s, "sense shift", 100000)
        self.assertTrue(r["blocked"])

    def test_tier2_opens_with_depth(self):
        self.map_dungeon("Kobold Cave", 20)
        self.assertEqual(gm.dungeon_depth_pct(self.s), 25)
        self.assertEqual(gm.dungeons_fully_charted(self.s), 1)
        r = gm.train_skill_with_xp(self.s, "counter navigate", 100000)
        self.assertFalse(r["blocked"])
        self.assertEqual(r["pct"], 100)

    def test_tier3_needs_full_dungeon_and_half_depth(self):
        self.map_dungeon("Kobold Cave", 20)
        r = gm.train_skill_with_xp(self.s, "send scout", 100000)
        self.assertTrue(r["blocked"])
        self.map_dungeon("Lizardman Temple", 20)
        r = gm.train_skill_with_xp(self.s, "send scout", 100000)
        self.assertFalse(r["blocked"])

    def test_master_rank_gate(self):
        for d in ("Kobold Cave", "Lizardman Temple"):
            self.map_dungeon(d, 20)
        r = gm.train_skill_with_xp(self.s, "chart island", 100000)
        self.assertEqual(r["pct"], gm.CARTOGRAPHER_MASTER_PCT)
        self.assertTrue(r["blocked"])
        self.map_dungeon("Mountain Temple", 20)
        self.map_dungeon("El Tajin Pyramid", 20)
        prog = gm.cartographer_progress(self.s)
        self.assertEqual(prog["tiers_unlocked"], [1, 2, 3, 4])
        r = gm.train_skill_with_xp(self.s, "chart island", 100000)
        self.assertEqual(r["pct"], 95)  # chart island is a rare skill


class TestTrainingAndDeeds(unittest.TestCase):
    def setUp(self):
        self.s = gm.new_player_state("Kai", "Nightblade")

    def test_standard_trains_to_100(self):
        r = gm.train_skill_with_xp(self.s, "backstab", 100000)
        self.assertEqual(r["pct"], 100)
        self.assertFalse(r["rare"])

    def test_partial_xp(self):
        r = gm.train_skill_with_xp(self.s, "dodge", 3)
        self.assertGreater(r["pct"], 0)
        self.assertLess(r["pct"], 100)
        self.assertEqual(r["xp_used"] + r["xp_left"], 3)

    def test_rare_caps_at_95(self):
        r = gm.train_skill_with_xp(self.s, "throat strike", 100000)
        self.assertTrue(r["rare"])
        self.assertEqual(r["pct"], 95)
        r = gm.train_skill_with_xp(self.s, "throat strike", 100000)
        self.assertEqual(r["pct"], 95)

    def test_deed_before_95_does_nothing(self):
        gm.train_skill_with_xp(self.s, "throat strike", 20)
        r = gm.record_skill_deed(self.s, "throat strike", "notable_kill")
        self.assertFalse(r["advanced"])

    def test_deed_chain_to_110(self):
        gm.train_skill_with_xp(self.s, "throat strike", 100000)
        r = gm.record_skill_deed(self.s, "throat strike", "guild trial")
        self.assertTrue(r["advanced"])
        self.assertEqual(r["pct"], 100)
        # XP still cannot push past 100 on a rare skill
        gm.train_skill_with_xp(self.s, "throat strike", 100000)
        self.assertEqual(gm.skill_mastery(self.s, "throat strike"), 100)
        # a weak deed does not reach 105
        r = gm.record_skill_deed(self.s, "throat strike", "notable_kill")
        self.assertFalse(r["advanced"])
        r = gm.record_skill_deed(self.s, "throat strike", "live_combat_uses", count=100)
        self.assertFalse(r["advanced"])
        r = gm.record_skill_deed(self.s, "throat strike", "anchor_boss")
        self.assertTrue(r["advanced"])
        self.assertEqual(r["pct"], 105)
        # 110 needs an Anchor Boss plus heavy use or a charted deep dungeon
        r = gm.record_skill_deed(self.s, "throat strike", "anchor_boss")
        self.assertFalse(r["advanced"])
        for _ in range(500):
            gm.record_skill_use(self.s, "throat strike", in_combat=True)
        r = gm.record_skill_deed(self.s, "throat strike", "deep_dungeon_charted")
        self.assertFalse(r["advanced"])
        r = gm.record_skill_deed(self.s, "throat strike", "anchor_boss")
        self.assertTrue(r["advanced"])
        self.assertEqual(r["pct"], 110)
        r = gm.record_skill_deed(self.s, "throat strike", "anchor_boss")
        self.assertFalse(r["advanced"])
        self.assertEqual(gm.skill_mastery(self.s, "throat strike"), 110)

    def test_110_with_charted_dungeon(self):
        s = gm.new_player_state("Map", "Sylvan Warden", "cartographer")
        s["skills"]["chart island"] = 105
        gm.register_area(s, "Kobold Cave", 3, is_dungeon=True)
        for i in range(3):
            gm.record_room_discovery(s, "kc%d" % i, "Kobold Cave", is_dungeon=True)
        r = gm.record_skill_deed(s, "chart island", "anchor_boss")
        self.assertEqual(r["pct"], 110)

    def test_standard_skill_ignores_deeds(self):
        gm.train_skill_with_xp(self.s, "backstab", 100000)
        r = gm.record_skill_deed(self.s, "backstab", "anchor_boss")
        self.assertFalse(r["advanced"])
        self.assertEqual(gm.skill_mastery(self.s, "backstab"), 100)

    def test_mark_rare(self):
        gm.mark_rare_skill(self.s, "venom coat")
        r = gm.train_skill_with_xp(self.s, "venom coat", 100000)
        self.assertEqual(r["pct"], 95)


class TestBoundItems(unittest.TestCase):
    def test_emblem_slot_for_most(self):
        for g, spec in gm.BOUND_GUILD_ITEMS.items():
            if g in ("Nightblade", "Order of the Trap Assassin"):
                continue
            self.assertEqual(spec["slot"], gm.EMBLEM_SLOT, g)
            item = gm.bound_item_for(g)
            self.assertFalse(item["uses_regular_slot"])
            self.assertFalse(item["can_drop"])
            self.assertFalse(item["can_unequip"])

    def test_dagger_in_off_hand(self):
        for g in ("Nightblade", "Order of the Trap Assassin"):
            spec = gm.BOUND_GUILD_ITEMS[g]
            self.assertEqual(spec["slot"], gm.DAGGER_SLOT)
            self.assertEqual(spec["noun"], "dagger")
        s = gm.new_player_state("R", "rogue")
        slots = gm.equipment_slots(s)
        self.assertEqual(slots["off_hand"], "Nightblade Guild Dagger")
        self.assertIsNone(slots["main_hand"])
        self.assertEqual(slots["guild_emblem"], [])

    def test_alpha_plus_freestanding_both_bound(self):
        s = gm.new_player_state("R", "Nightblade", "Order of the Trap Assassin")
        self.assertEqual(len(s["bound_items"]), 2)
        s2 = gm.new_player_state("M", "Arcane Evoker", "Cartographers' Guild")
        self.assertEqual(sorted(gm.equipment_slots(s2)["guild_emblem"]),
                         ["Cartographers' Brass Compass", "Evoker's Sigil"])

    def test_cannot_drop_or_unequip(self):
        s = gm.new_player_state("R", "Nightblade")
        ok, msg = gm.unequip_bound_item(s)
        self.assertFalse(ok)
        self.assertIn("off hand", msg)
        ok, msg = gm.drop_bound_item(s)
        self.assertFalse(ok)
        self.assertIn("bound", msg)
        self.assertIn("Nightblade", s["bound_items"])

    def test_set_guild_binds(self):
        s = gm.new_player_state()
        gm.set_guild(s, "cleric", "traveler")
        self.assertIn("Dawnweaver", s["bound_items"])
        self.assertIn("Travelers' Guild", s["bound_items"])
        with self.assertRaises(KeyError):
            gm.set_guild(s, "banana")


class TestGuildLevel(unittest.TestCase):
    def test_curve(self):
        self.assertEqual(gm.uses_required_for_guild_level(1), 0)
        self.assertEqual(gm.uses_required_for_guild_level(2), 25)
        self.assertGreaterEqual(gm.uses_required_for_guild_level(30), 10000)
        vals = [gm.uses_required_for_guild_level(i) for i in range(1, 31)]
        self.assertEqual(vals, sorted(vals))
        self.assertEqual(len(set(vals)), 30)

    def test_use_counting_and_spam(self):
        s = gm.new_player_state("R", "Nightblade")
        self.assertTrue(gm.record_skill_use(s, "backstab", tick=10)["counted"])
        self.assertFalse(gm.record_skill_use(s, "backstab", tick=11)["counted"])
        self.assertTrue(gm.record_skill_use(s, "backstab", tick=11, in_combat=True)["counted"])
        self.assertTrue(gm.record_skill_use(s, "backstab", tick=13)["counted"])
        self.assertFalse(gm.record_skill_use(s, "dodge", meaningful=False)["counted"])
        self.assertFalse(gm.record_skill_use(s, "fire wave")["counted"])
        self.assertFalse(gm.record_skill_use(s, "survey")["counted"])
        self.assertEqual(gm.guild_uses(s, "Nightblade"), 3)
        self.assertEqual(s["combat_uses"]["backstab"], 1)

    def test_freestanding_uses_separate(self):
        s = gm.new_player_state("M", "Arcane Evoker", "cartographer")
        gm.record_skill_use(s, "survey")
        gm.record_skill_use(s, "spark")
        self.assertEqual(gm.guild_uses(s, "Cartographers' Guild"), 1)
        self.assertEqual(gm.guild_uses(s, "Arcane Evoker"), 1)

    def test_level_needs_uses_and_training(self):
        s = gm.new_player_state("R", "Nightblade")
        self.assertEqual(gm.calculate_guild_level(s), 1)
        for _ in range(25):
            gm.record_skill_use(s, "backstab", in_combat=True)
        # uses met for GL 2 but guild not trained
        self.assertEqual(gm.calculate_guild_level(s), 1)
        train_all(s, "Nightblade", 100)
        self.assertGreaterEqual(gm.calculate_guild_level(s), 2)
        s["guild_uses"]["Nightblade"] = 12000
        self.assertEqual(gm.calculate_guild_level(s), 30)
        train_all(s, "Nightblade", 50)
        self.assertLess(gm.calculate_guild_level(s), 30)
        self.assertGreater(gm.calculate_guild_level(s), 1)

    def test_thousands_of_uses_for_max(self):
        s = gm.new_player_state("R", "Nightblade")
        train_all(s, "Nightblade", 100)
        s["guild_uses"]["Nightblade"] = 5000
        self.assertLess(gm.calculate_guild_level(s), 30)

    def test_bonuses_grow(self):
        s = gm.new_player_state("R", "Nightblade")
        low = gm.get_guild_level_bonuses(s)
        self.assertEqual(low["guild_level"], 1)
        self.assertEqual(low["stats"]["dexterity"], 0)
        train_all(s, "Nightblade", 100)
        s["guild_uses"]["Nightblade"] = 12000
        high = gm.get_guild_level_bonuses(s)
        self.assertEqual(high["guild_level"], 30)
        self.assertGreater(high["stats"]["dexterity"], 5)
        self.assertGreater(high["crit_pct"], 5)
        self.assertGreater(high["stamina_regen_pct"], 5)
        self.assertEqual(len(high["perks"]), 6)
        c = gm.new_player_state("E", "Arcane Evoker")
        train_all(c, "Arcane Evoker", 100)
        c["guild_uses"]["Arcane Evoker"] = 12000
        self.assertGreater(gm.get_guild_level_bonuses(c)["spellpower_pct"],
                           gm.get_guild_level_bonuses(c)["stamina_regen_pct"])

    def test_next_milestone(self):
        s = gm.new_player_state("R", "Nightblade")
        nxt = gm.next_guild_level_milestone(s)
        self.assertEqual(nxt["next_level"], 2)
        self.assertEqual(nxt["uses_required"], 25)
        train_all(s, "Nightblade", 100)
        s["guild_uses"]["Nightblade"] = 12000
        self.assertIsNone(gm.next_guild_level_milestone(s))


class TestLook(unittest.TestCase):
    def test_look_dagger(self):
        s = gm.new_player_state("R", "Nightblade")
        train_all(s, "Nightblade", 60)
        for _ in range(300):
            gm.record_skill_use(s, "backstab", in_combat=True)
        text = gm.format_guild_item_look(s, "rogue")
        for needle in ("Nightblade Guild Dagger", "off hand", "main hand stays free",
                       "Guild Level:", "Guild Trained:", "Skill/Spell Uses:", "300",
                       "Active Bonuses:", "Next: Guild Level"):
            self.assertIn(needle, text)
        for line in text.split("\n"):
            self.assertLessEqual(len(line), 78, line)

    def test_look_emblem_every_guild(self):
        for g in gm.BOUND_GUILD_ITEMS:
            s = gm.new_player_state("X", g if gm.guild_order_of(g) != "Freestanding" else "Ironbound",
                                    g if gm.guild_order_of(g) == "Freestanding" else None)
            text = gm.format_guild_item_look(s, g)
            self.assertIn(gm.BOUND_GUILD_ITEMS[g]["name"], text)
            for line in text.split("\n"):
                self.assertLessEqual(len(line), 78, line)

    def test_look_max_level(self):
        s = gm.new_player_state("X", "Cosmologist")
        train_all(s, "Cosmologist", 100)
        s["guild_uses"]["Cosmologist"] = 12000
        text = gm.format_guild_item_look(s)
        self.assertIn("Guild Level:        30 of 30", text)
        self.assertIn("highest Guild Level", text)

    def test_look_unknown(self):
        s = gm.new_player_state()
        self.assertIn("no bound guild item", gm.format_guild_item_look(s, "banana"))


class TestHygiene(unittest.TestCase):
    def test_no_em_or_en_dashes(self):
        for path in FILES:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn("\u2014", text, path)
            self.assertNotIn("\u2013", text, path)

    def test_no_tight_space_trope(self):
        for path in FILES:
            with open(path, encoding="utf-8") as fh:
                text = fh.read().lower()
            self.assertNotIn("0." + "9 m", text, path)
            self.assertNotIn("cre" + "vic", text, path)
            self.assertNotIn("cre" + "vass", text, path)


if __name__ == "__main__":
    unittest.main()
