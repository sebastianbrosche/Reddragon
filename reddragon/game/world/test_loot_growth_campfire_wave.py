"""
Focused unit tests for the realistic loot, short attack openers, Longship Row
spawn/wander dwell cap, Tidebell Square cleanup + campfire regen/stoking,
Hall of Races natural verbs, character aging/growth + dynamic 1H/2H handedness,
and first-kill-only species XP bonus wave.
"""

import re
import time
from unittest.mock import patch

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.campfire import CmdRest, CmdSit, CmdStand, CmdStokeFire
from commands.corpse import CmdPurifyCorpse
from commands.equipment import CmdEquipment, CmdFeed, CmdWield, equipment_box
from commands.nomatch import CmdReddragonNoMatch, UNKNOWN_MSG
from commands.races import CmdPickRace
from world import (
    campfire,
    combat,
    combat_prose,
    monsters,
    playground,
    races,
    reboot_meta,
    spells,
    stat_engine as SE,
)

ANSI = re.compile(r"\|[^\|]")


def plain(text):
    return ANSI.sub("", str(text))


class WaveTestBase(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.yard = create_object("typeclasses.rooms.Room", key="Test Yard")
        self.hero = create_object("typeclasses.characters.Character", key="WaveHero", location=self.yard)
        combat.ensure_player_stats(self.hero)
        spells.ensure_sp(self.hero)
        self.hero.db.screen_width = 36
        self.msgs = []
        self.hero.msg = lambda text=None, **kw: self.msgs.append(text[0] if isinstance(text, tuple) else text)


class TestRealisticLootAndOpeners(WaveTestBase):
    def test_vermin_drop_no_coins_and_sentient_mobs_drop_coins(self):
        rat = create_object("typeclasses.monsters.Monster", key="a sewer rat", location=self.yard)
        rat.db.monster_id = "sewer_rat"
        rat.db.short_name = "sewer rat"
        rat.db.level = 2
        rat_corpse = monsters.drop_corpse(rat)
        self.assertEqual(int(rat_corpse.db.bronze or 0), 0)
        self.assertEqual(int(rat_corpse.db.silver or 0), 0)
        self.assertEqual(int(rat_corpse.db.gold or 0), 0)
        self.assertFalse(monsters.is_sentient_monster(rat))

        gob = create_object("typeclasses.monsters.Monster", key="a sneaky cobble goblin", location=self.yard)
        gob.db.monster_id = "cobble_goblin"
        gob.db.short_name = "sneaky cobble goblin"
        gob.db.level = 2
        self.assertTrue(monsters.is_sentient_monster(gob))
        gob_corpse = monsters.drop_corpse(gob)
        total = int(gob_corpse.db.bronze or 0) + int(gob_corpse.db.silver or 0) + int(gob_corpse.db.gold or 0)
        self.assertGreater(total, 0)

    def test_no_loose_starter_weapons_scattered(self):
        self.assertEqual(playground.ensure_playground_weapons(), 0)
        self.assertEqual(playground.replenish_floor_weapons(), 0)

    def test_short_attack_opener_name_keeps_look_verbose(self):
        slime = create_object("typeclasses.monsters.Monster", key="a pale gutter slime", location=self.yard)
        slime.db.short_name = "pale gutter slime"
        slime.db.level = 2
        self.assertEqual(combat_prose.short_attack_name(slime), "seasoned slime")
        self.assertIn("pale gutter slime", slime.tier_name())
        slime.db.level = 5
        self.assertEqual(combat_prose.short_attack_name(slime), "veteran slime")
        rat = create_object("typeclasses.monsters.Monster", key="a sewer rat", location=self.yard)
        rat.db.short_name = "sewer rat"
        rat.db.level = 1
        self.assertEqual(combat_prose.short_attack_name(rat), "rat")


class TestCloudRoadDwellAndSpawnCap(WaveTestBase):
    def test_wandering_mob_does_not_leave_before_120_seconds(self):
        road_a = create_object("typeclasses.rooms.Room", key="On Longship Row West")
        road_b = create_object("typeclasses.rooms.Room", key="On Longship Row East")
        road_c = create_object("typeclasses.rooms.Room", key="On Longship Row Far East")
        for r, iid in ((road_a, "S_12_31"), (road_b, "S_12_32"), (road_c, "S_12_33")):
            r.db.illium_id = iid
            r.db.illium_room = True
            r.db.illium_kind = "street"
        create_object("typeclasses.exits.Exit", key="east", location=road_a, destination=road_b)
        create_object("typeclasses.exits.Exit", key="west", location=road_b, destination=road_a)
        create_object("typeclasses.exits.Exit", key="east", location=road_b, destination=road_c)

        gob = create_object("typeclasses.monsters.Monster", key="a sneaky cobble goblin", location=road_a)
        gob.db.monster_id = "cobble_goblin"
        gob.db.short_name = "sneaky cobble goblin"
        gob.db.is_monster = True
        t0 = 10000.0
        gob.ndb.entered_room_at = t0
        gob.ndb.next_wander_at = t0 + 10.0  # even if due is early, 120s dwell must block

        self.assertFalse(monsters.wander_monster(gob, now=t0 + 60.0))
        self.assertEqual(gob.location, road_a)
        self.assertFalse(monsters.wander_monster(gob, now=t0 + 119.0))
        self.assertEqual(gob.location, road_a)

        # In combat blocks wandering even past 240s
        gob.ndb.combat_target = self.hero
        self.assertFalse(monsters.wander_monster(gob, now=t0 + 300.0))
        self.assertEqual(gob.location, road_a)

        # Out of combat and past 120s + due allows moving
        gob.ndb.combat_target = None
        gob.ndb.next_wander_at = t0 + 120.0
        self.assertTrue(monsters.wander_monster(gob, now=t0 + 125.0))
        self.assertEqual(gob.location, road_b)


class TestCentralSquareAndCampfire(WaveTestBase):
    def test_central_square_cleanup_and_campfire(self):
        cs = create_object("typeclasses.rooms.Room", key="Tidebell Square")
        bday = create_object("typeclasses.objects.Object", key="A Birthday Machine", location=cs)
        gm = create_object("typeclasses.cityfolk.CityNPC", key="Master of Paladin, Guild Master of Paladin", location=cs)
        gm.db.guild_master_for = "Paladin"

        playground.cleanup_central_square()
        keys = [o.key for o in cs.contents]
        self.assertNotIn("A Birthday Machine", keys)
        self.assertFalse(any("Guild Master" in k for k in keys))
        self.assertTrue(campfire.has_campfire(cs))
        self.assertEqual(playground.guild_master_title("Paladin"), "Ser Aldric Vance, Paladin Master")
        self.assertNotIn("Master of Paladin", playground.guild_master_title("Paladin"))

    def test_campfire_regen_boost_and_wood_stoking(self):
        cs = create_object("typeclasses.rooms.Room", key="Tidebell Square")
        campfire.ensure_central_square_campfire(room=cs)
        self.hero.location = cs
        self.hero.db.max_hp = 100
        self.hero.db.hp = 40
        self.hero.db.max_sp = 100
        self.hero.db.sp = 40
        self.hero.db.stats = {s: 10 for s in races.STATS}

        # Standing at campfire: +75%
        self.assertAlmostEqual(campfire.regen_multiplier(self.hero), 1.75)
        base_hp = SE.hp_regen_amount(self.hero)
        hp_gained = combat._regen_one(self.hero, time.time())
        self.assertTrue(5 <= hp_gained <= 15, f'Expected 5..15 campfire HP gain, got {hp_gained}')

        # Sitting at campfire: +100%
        cmd_sit = CmdSit()
        cmd_sit.caller = self.hero
        cmd_sit.func()
        self.assertAlmostEqual(campfire.regen_multiplier(self.hero), 2.0)
        self.hero.db.hp = 40
        hp_sit = combat._regen_one(self.hero, time.time())
        self.assertTrue(5 <= hp_sit <= 15, f'Expected 5..15 campfire HP gain while sitting, got {hp_sit}')

        # Warmth regen line <= 36 cols
        line = plain(SE.regen_line(8, 10, 48, 100, 50, 100, campfire_warmth=True))
        self.assertIn("[fire]", line)
        self.assertLessEqual(len(line), 36, line)

        # Wood stoking consumes driftwood, bumps civic_reputation, respects cooldown
        wood1 = create_object("typeclasses.items.GameItem", key="dry driftwood", location=self.hero)
        wood2 = create_object("typeclasses.items.GameItem", key="pine branch", location=self.hero)
        ok1, msg1 = campfire.stoke_campfire(self.hero, wood1, now=5000.0)
        self.assertTrue(ok1)
        self.assertEqual(int(self.hero.db.civic_reputation or 0), 1)
        for ln in plain(msg1).splitlines():
            self.assertLessEqual(len(ln), 36, ln)

        # Second stoke within 60s cooldown burns wood but does not double-bump rep
        ok2, msg2 = campfire.stoke_campfire(self.hero, wood2, now=5010.0)
        self.assertTrue(ok2)
        self.assertEqual(int(self.hero.db.civic_reputation or 0), 1)


class TestHallOfRacesAndNoEcho(WaveTestBase):
    def test_unknown_number_does_not_echo_you_5(self):
        cmd = CmdReddragonNoMatch()
        cmd.caller = self.hero
        cmd.raw_string = "5"
        cmd.func()
        joined = " ".join(plain(m) for m in self.msgs)
        self.assertNotIn("You 5", joined)
        self.assertIn("doesn't understand", joined)

    def test_hall_of_races_no_numbers_and_natural_verbs(self):
        hall = races.ensure_hall_of_races()
        self.hero.location = hall
        self.hero.db.race = races.UNCHOSEN
        prompt = plain(races.format_race_creation_prompt(self.hero))
        self.assertNotRegex(prompt, r"\b1\.\s+Human")

        # Natural verb: go with giant
        cmd = CmdPickRace()
        cmd.caller = self.hero
        cmd.cmdstring = "go with"
        cmd.args = "giant"
        cmd.func()
        self.assertEqual(self.hero.db.pending_race, "Giant")

        # Bare race name via nomatch in Hall of Races
        self.hero.db.pending_race = None
        nm = CmdReddragonNoMatch()
        nm.caller = self.hero
        nm.raw_string = "troll"
        nm.func()
        self.assertEqual(self.hero.db.pending_race, "Troll")


class TestGrowthAndDynamicHandedness(WaveTestBase):
    def test_day1_giant_cannot_one_hand_greatsword_but_adult_giant_can(self):
        self.hero.db.race = "Giant"
        self.hero.db.stats = {"STR": 18, "DEX": 10, "CON": 14, "INT": 10, "WIS": 10, "CHA": 10}
        self.hero.db.level = 1
        self.hero.db.age_days = 0.0

        gs = create_object("typeclasses.items.GameItem", key="steel greatsword", location=self.hero)
        gs.db.category = "weapon"
        gs.db.two_handed = True
        gs.db.weight = 3.5

        # Day 1 juvenile Giant: ~55% weight, effective size Large, needs 2H for greatsword
        self.assertLess(SE.maturity_factor(self.hero), 0.60)
        self.assertEqual(SE.effective_size(self.hero), "Large")
        grip_young = SE.weapon_handedness(self.hero, gs)
        self.assertTrue(grip_young["can_wield"])
        self.assertEqual(grip_young["hands"], 2)

        # 30-day mature Giant: full Huge size, CON growth +3, can 1-hand greatsword!
        self.hero.db.age_days = 30.0
        self.hero.db.level = 25
        self.assertGreaterEqual(SE.maturity_factor(self.hero), 0.95)
        self.assertEqual(SE.effective_size(self.hero), "Huge")
        self.assertEqual(SE.con_growth_bonus(self.hero), 3)
        grip_adult = SE.weapon_handedness(self.hero, gs)
        self.assertTrue(grip_adult["can_wield"])
        self.assertEqual(grip_adult["hands"], 1)
        self.assertEqual(grip_adult["label"], "1H")

        # Wield greatsword in 1H + iron shield in off-hand
        cmd_w = CmdWield()
        cmd_w.caller = self.hero
        cmd_w.args = "greatsword"
        cmd_w.func()
        self.assertTrue(gs.db.wielded)
        self.assertEqual(gs.db.wield_hands, 1)
        eq_out = plain(equipment_box(self.hero))
        self.assertIn("[1H]", eq_out)
        for ln in eq_out.splitlines():
            self.assertLessEqual(len(ln), 36, ln)

    def test_tiny_faerie_two_hands_longsword_and_refused_greatsword(self):
        self.hero.db.race = "Faerie"
        self.hero.db.stats = {"STR": 7, "DEX": 15, "CON": 8, "INT": 14, "WIS": 12, "CHA": 14}
        self.hero.db.age_days = 30.0

        ls = create_object("typeclasses.items.GameItem", key="iron longsword", location=self.hero)
        ls.db.category = "weapon"
        ls.db.two_handed = False
        ls.db.weight = 1.6
        grip_ls = SE.weapon_handedness(self.hero, ls)
        self.assertTrue(grip_ls["can_wield"])
        self.assertEqual(grip_ls["hands"], 2)

        gs = create_object("typeclasses.items.GameItem", key="steel greatsword", location=self.hero)
        gs.db.category = "weapon"
        gs.db.two_handed = True
        gs.db.weight = 3.5
        grip_gs = SE.weapon_handedness(self.hero, gs)
        self.assertFalse(grip_gs["can_wield"])


class TestSpeciesFirstKillBonus(WaveTestBase):
    def test_first_kill_only_gets_100_percent_bonus(self):
        rat1 = create_object("typeclasses.monsters.Monster", key="a sewer rat", location=self.yard)
        rat1.db.monster_id = "sewer_rat"
        rat1.db.short_name = "sewer rat"

        b1 = reboot_meta.species_first_kill_bonus(self.hero, rat1)
        self.assertEqual(b1, 1.0)
        b2 = reboot_meta.species_first_kill_bonus(self.hero, rat1)
        self.assertEqual(b2, 0.0)
        b3 = reboot_meta.species_first_kill_bonus(self.hero, rat1)
        self.assertEqual(b3, 0.0)

        # Rotating reboot_id does not reset the lifetime bonus
        reboot_meta.rotate(reason="test")
        b_next = reboot_meta.species_first_kill_bonus(self.hero, rat1)
        self.assertEqual(b_next, 0.0)
