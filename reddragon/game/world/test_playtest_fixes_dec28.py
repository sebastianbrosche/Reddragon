"""
Regression tests for live playtest fixes (28 Dec 2026):
  - King's Grace is rare and only rewards deliberate eccentric acts
  - Longship Row sewer rats level up on every rebirth and pay more XP
  - Miss and dodge lines fit a 36 column phone line
  - Mob movement and respawn lines are '<Short> enters.' / '<Short> leaves.'
  - Crit damage numbers are bold bright white, with a report crit toggle
"""

import random
import time

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import combat, combat_prose, kings_grace, monsters


def _cloud_road():
    cloud = create_object("typeclasses.rooms.Room", key="On Longship Row")
    cloud.db.illium_room = True
    cloud.db.illium_id = monsters.CLOUD_ROAD_ID
    cloud.tags.add(monsters.CLOUD_ROAD_ID, category="illium_id")
    cloud.db.illium_kind = "street"
    return cloud


def _item(char, key, slot=None, category="armor"):
    obj = create_object("typeclasses.items.GameItem", key=key, location=char)
    obj.db.slot = slot
    obj.db.category = category
    return obj


class TestKingsGraceRareAndDeliberate(EvenniaTest):
    def setUp(self):
        super().setUp()
        kings_grace.rotate_active_whim("barefoot_rat_stomp")

    def _rat(self, level=1):
        rat = create_object("typeclasses.monsters.Monster", key="a sewer rat", location=self.room1)
        rat.db.is_monster = True
        rat.db.short_name = "sewer rat"
        rat.db.level = level
        return rat

    def test_level_one_axe_kill_without_boots_gives_no_grace(self):
        char = self.char1
        kings_grace.set_favor(char, 0)
        axe = _item(char, "a notched handaxe", slot="weapon", category="weapon")
        axe.db.wielded = True
        for _ in range(3):
            kings_grace.check_combat_kill_whims(char, self._rat(), unarmed=False)
        self.assertEqual(kings_grace.get_favor(char), 0)

    def test_worn_boots_are_detected_by_worn_slot(self):
        char = self.char2
        kings_grace.set_favor(char, 0)
        boots = _item(char, "a pair of leather boots", slot="feet")
        boots.db.worn_slot = "feet"
        kings_grace.check_combat_kill_whims(char, self._rat(), unarmed=True)
        self.assertEqual(kings_grace.get_favor(char), 0)

    def test_deliberate_barefoot_unarmed_rat_kill_is_applauded(self):
        char = self.char1
        kings_grace.set_favor(char, 0)
        boots = _item(char, "a pair of leather boots", slot="feet")
        kings_grace.note_equipment_change(char, boots, "unequipped")
        kings_grace.check_combat_kill_whims(char, self._rat(), unarmed=True)
        favor = kings_grace.get_favor(char)
        self.assertGreaterEqual(favor, 5)
        self.assertLessEqual(favor, 8)

    def test_barefoot_with_axe_is_not_a_stomp(self):
        char = self.char1
        kings_grace.set_favor(char, 0)
        boots = _item(char, "a pair of leather boots", slot="feet")
        kings_grace.note_equipment_change(char, boots, "unequipped")
        axe = _item(char, "a notched handaxe", slot="weapon", category="weapon")
        axe.db.wielded = True
        kings_grace.check_combat_kill_whims(char, self._rat(), unarmed=False)
        self.assertEqual(kings_grace.get_favor(char), 0)

    def test_cooldown_and_no_repeat_of_same_whim(self):
        char = self.char1
        kings_grace.set_favor(char, 0)
        t0 = time.time()
        g1, _, _ = kings_grace.record_whim_action(char, "barefoot_rat_kill", notify=False, now=t0)
        self.assertGreater(g1, 0)
        g2, _, _ = kings_grace.record_whim_action(char, "drink_dud", notify=False, now=t0 + 30)
        self.assertEqual(g2, 0)
        later = t0 + kings_grace.GRACE_COOLDOWN_SECONDS + 1
        g3, _, _ = kings_grace.record_whim_action(char, "barefoot_rat_kill", notify=False, now=later)
        self.assertEqual(g3, 0)
        g4, _, matched = kings_grace.record_whim_action(char, "drink_dud", notify=False, now=later)
        self.assertGreater(g4, 0)
        self.assertFalse(matched)
        self.assertEqual(g4, kings_grace.OFF_WHIM_GAIN)

    def test_every_whim_pays_a_small_rare_burst(self):
        for w in kings_grace.all_whims():
            self.assertLessEqual(int(w["favor_gain"]), 8, w["id"])

    def test_grace_status_explains_rarity(self):
        text = kings_grace.render_grace_status(self.char1)
        self.assertIn("12 minutes", text)
        self.assertIn("deliberate", text)


class TestCloudRoadDarwinismXP(EvenniaTest):
    def test_sewer_rat_levels_and_xp_rise_each_kill(self):
        cloud = _cloud_road()
        roster = {s["id"]: s for s in monsters.load_roster()["monsters"]}
        spec = roster["sewer_rat"]
        scr, slots = monsters.get_slots()
        slots.pop("slot_sewer_rat", None)
        monsters._save_slots(scr, slots)

        seen = []
        rat = monsters.spawn_fresh_cloud_road_starter(spec)
        for _ in range(4):
            seen.append((int(rat.db.level), int(rat.db.xp_reward)))
            monsters.advance_cloud_road_generation("sewer_rat")
            rat.delete()
            rat = monsters.spawn_fresh_cloud_road_starter(spec)
        self.assertEqual([lvl for lvl, _ in seen], [1, 2, 3, 4])
        xps = [xp for _, xp in seen]
        self.assertEqual(xps[0], 30)
        for a, b in zip(xps, xps[1:]):
            self.assertGreater(b, a, seen)
        self.assertEqual(xps, [30, 38, 47, 59])
        rat.delete()
        cloud.delete()

    def test_cloud_road_death_advances_generation(self):
        cloud = _cloud_road()
        roster = {s["id"]: s for s in monsters.load_roster()["monsters"]}
        spec = roster["sewer_rat"]
        scr, slots = monsters.get_slots()
        slots.pop("slot_sewer_rat", None)
        monsters._save_slots(scr, slots)
        rat = monsters.spawn_fresh_cloud_road_starter(spec)
        before = monsters.cloud_road_generation("sewer_rat")
        monsters.on_monster_death(rat)
        self.assertEqual(monsters.cloud_road_generation("sewer_rat"), before + 1)
        nxt = monsters._do_fresh_starter_respawn("sewer_rat")
        self.assertEqual(int(nxt.db.level), 2)
        self.assertEqual(int(nxt.db.xp_reward), 38)
        nxt.delete()
        cloud.delete()

    def test_respawn_arrival_line_is_short(self):
        cloud = _cloud_road()
        roster = {s["id"]: s for s in monsters.load_roster()["monsters"]}
        rat = monsters.spawn_fresh_cloud_road_starter(roster["sewer_rat"])
        self.assertEqual(monsters.respawn_arrival_line(rat), "A rat enters.")
        rat.delete()
        cloud.delete()


class TestMobileCombatLines(EvenniaTest):
    def test_split_dodge_line(self):
        lines = [p for p, _ in combat.DODGE_LINES]
        self.assertIn("{D} does a split and dodges it.", lines)
        self.assertFalse(any("splits legs" in p for p in lines))

    def test_blink_miss_line(self):
        players = [p for p, _ in combat_prose.QUIRKY_MISSES]
        self.assertIn("You blink and lose track of {D}.", players)

    def test_miss_and_dodge_lines_fit_36_columns(self):
        for mob in ("rat", "wolf", "goblin"):
            for p, r in combat_prose.QUIRKY_MISSES:
                self.assertLessEqual(len(p.format(A="You", D=mob)), 36, p)
                self.assertLessEqual(len(r.format(A="Kaelen", D=mob)), 36, r)
            for p, r in combat_prose.MONSTER_MISSES:
                self.assertLessEqual(len(p.format(A=mob.capitalize(), D="you")), 36, p)
            for mob_dodges, you_dodge in combat.DODGE_LINES:
                self.assertLessEqual(len(mob_dodges.format(A="you", D=mob.capitalize())), 36, mob_dodges)
                self.assertLessEqual(len(you_dodge.format(A=mob, D="You")), 36, you_dodge)

    def test_mob_wander_lines_have_no_directions(self):
        room_a = create_object("typeclasses.rooms.Room", key="Longship Row")
        room_b = create_object("typeclasses.rooms.Room", key="Titan Street")
        for rm in (room_a, room_b):
            rm.db.illium_room = True
            rm.db.illium_kind = "street"
        create_object("typeclasses.exits.Exit", key="east", location=room_a, destination=room_b)
        create_object("typeclasses.exits.Exit", key="west", location=room_b, destination=room_a)
        create_object("typeclasses.exits.Exit", key="north", location=room_b, destination=room_a)
        cat = create_object("typeclasses.monsters.Monster", key="a scrawny stray mongrel", location=room_a)
        cat.db.is_monster = True
        cat.db.monster_id = "stray_mongrel"
        cat.db.short_name = "scrawny stray mongrel"
        cat.db.level = 1
        seen_a, seen_b = [], []
        oa, ob = room_a.msg_contents, room_b.msg_contents
        room_a.msg_contents = lambda text, **kw: seen_a.append(text)
        room_b.msg_contents = lambda text, **kw: seen_b.append(text)
        try:
            monsters.wander_monster(cat, force=True)
        finally:
            room_a.msg_contents, room_b.msg_contents = oa, ob
        self.assertIn("Mongrel leaves.", seen_a)
        self.assertIn("Mongrel enters.", seen_b)
        cat.delete()


class TestCritDisplay(EvenniaTest):
    def test_crit_number_is_bold_white(self):
        s = {"number": True, "percent": True}
        line = combat._hit_line("You", "rat", "slashes", "head", 6, 20, s, True)
        self.assertIn("[|w 6|n|Y]", line)
        self.assertIn("You score a CRITICAL hit!", line)
        plain = combat._hit_line("You", "rat", "hits", "head", 3, 20, s, False)
        self.assertNotIn("|w", plain)

    def test_report_crit_off_hides_suffix_keeps_bold(self):
        s = {"number": True, "percent": True, "crit_report": False}
        line = combat._hit_line("You", "rat", "slashes", "head", 6, 20, s, True)
        self.assertNotIn("CRITICAL", line)
        self.assertIn("|w 6|n", line)
        mline = combat._hit_line("Rat", "you", "bites", "hand", 4, 60, s, True)
        self.assertNotIn("CRITICAL", mline)
        self.assertIn("|w 4|n", mline)

    def test_settings_read_report_crit(self):
        self.char1.db.report_crit = False
        self.assertFalse(combat.settings(self.char1)["crit_report"])
        self.char1.db.report_crit = True
        self.assertTrue(combat.settings(self.char1)["crit_report"])
