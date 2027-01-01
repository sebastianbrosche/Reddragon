"""
Comprehensive tests for the HOLM Canonical Mechanics Wave (BBSB-154).

Covers:
  1. Real DaranMadrox Levels 1-147 table + tapered post-148 curve (1B cap) + split Adv/Guild.
  2. Monster XP scaling across all tiers (rat ~120-130 XP to 200k+ endgame).
  3. 7 stats including Stamina (STA), 10 exact stat formulas, race-weighted random
     level-up stat rolls, and DaranMadrox racial skill/spell learning cost %.
  4. Canonical IOM combat format, 200k XP multi-attack calibration, and full combat <arg>.
  5. Two-Tree Mastery and 6-Foundation-Trunk Portal Room (sw from Adventurer Guild Entrance).
  6. 7 Hunger bands, Eje Reinc Tax, 10 health phrases, 9 EQ condition steps,
     la mob gear box, rub <lodestone>, gp/ep guild portal, regen full-pool lines,
     and terrain-specific blocked-exit messages.
"""

import json
import random
import re

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from commands.combat import CmdCombat
from commands.movement import CmdMove, blocked_exit_message
from commands.stats_commands import CmdLookAt
from commands.travel_canon import CmdEnterPortal, CmdGuildPortal, CmdRub
from world import (
    canonical_levels as CL,
    combat,
    core_scales_and_artifacts as CSA,
    guild_menu as GM,
    monsters,
    player_stats as PS,
    prestige as P,
    races,
    score_sheet,
    spells,
    stat_engine as SE,
    v4_core,
)

from evennia.utils.ansi import strip_ansi


def plain(text):
    return strip_ansi(str(text or ""))


def run_cmd(char, cmdcls, args=""):
    cmd = cmdcls()
    cmd.caller = char
    cmd.args = args
    cmd.cmdstring = cmd.key
    cmd.session = None
    cmd.account = getattr(char, "account", None)
    out = []
    orig_msg = char.msg
    char.msg = lambda text=None, **kw: out.append(text[0] if isinstance(text, tuple) else text)
    try:
        cmd.func()
    finally:
        char.msg = orig_msg
    return "\n".join(str(o) for o in out if o is not None)


class TestCanonicalLevels(EvenniaTest):
    def test_exact_1_to_147_table_and_split_payments(self):
        self.assertEqual(CL.adv_xp_for_level(1), 0)
        self.assertEqual(CL.guild_xp_for_level(1), 9)
        self.assertEqual(CL.sub_total_xp_for_level(1), 9)
        self.assertEqual(CL.adv_xp_for_level(2), 27)
        self.assertEqual(CL.guild_xp_for_level(2), 27)
        self.assertEqual(CL.sub_total_xp_for_level(2), 54)
        self.assertEqual(CL.adv_xp_for_level(10), 7285)
        self.assertEqual(CL.grand_total_xp_to_level(10), 40295)
        self.assertEqual(CL.adv_xp_for_level(30), 290199)
        self.assertEqual(CL.grand_total_xp_to_level(30), 4328931)
        self.assertEqual(CL.adv_xp_for_level(147), 99632480)
        # Arithmetic typos in source table fixed: sub_total always == adv + guild
        for lvl in (49, 87, 121, 136, 137):
            row = CL.level_row(lvl)
            self.assertEqual(row["sub_total"], row["adv_level"] + row["guild_level"])

    def test_tapered_post_148_curve_to_1b_cap(self):
        c147 = CL.adv_xp_for_level(147)
        c148 = CL.adv_xp_for_level(148)
        c150 = CL.adv_xp_for_level(150)
        c200 = CL.adv_xp_for_level(200)
        c400 = CL.adv_xp_for_level(400)
        # Never flat 100M at 148+
        self.assertGreater(c148, c147)
        self.assertNotEqual(c148, 100_000_000)
        self.assertGreater(c150, c148)
        self.assertGreater(c200, c150)
        self.assertLessEqual(c200, CL.LEVEL_CAP_XP)
        self.assertEqual(c400, 1_000_000_000)
        # Wired into v4_core, combat, guild_menu, score_sheet
        self.assertEqual(v4_core.xp_for_level(2), 27)
        self.assertEqual(combat.xp_to_next(1), 27)
        self.assertEqual(GM.guild_xp_to_next(0), 9)
        self.assertEqual(GM.guild_xp_to_next(1), 27)


class TestMonsterXpScaling(EvenniaTest):
    def test_starter_rats_and_all_tiers(self):
        from world.monsters import DATA_PATH as roster_path
        with open(roster_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        rat = [m for m in data["monsters"] if m["id"] == "sewer_rat"][0]
        self.assertGreaterEqual(rat["xp"], 120)
        self.assertLessEqual(rat["xp"], 130)

        self.assertGreaterEqual(monsters.canonical_monster_xp(1), 120)
        self.assertLessEqual(monsters.canonical_monster_xp(1), 130)
        self.assertGreaterEqual(monsters.canonical_monster_xp(10), 1500)
        self.assertGreaterEqual(monsters.canonical_monster_xp(50), 85000)
        self.assertLessEqual(monsters.canonical_monster_xp(65), 135000)
        self.assertGreaterEqual(monsters.canonical_monster_xp(85), 200000)


class TestSevenStatsAndRacialCosts(EvenniaTest):
    def test_stamina_and_10_stat_formulas(self):
        self.assertIn("STA", races.STATS)
        self.assertEqual(len(races.STATS), 7)
        base = {"STR": 10, "DEX": 10, "CON": 10, "STA": 10, "INT": 10, "WIS": 10, "CHA": 10}
        p0 = SE.stat_pool_contributions(base)
        # +2 STR -> +1.0 HP; +2 CON -> +5.0 HP; +2 DEX -> +1.0 EP; +2 STA -> +5.0 EP
        # +1 INT -> +2.0 SP; +1 WIS -> +2.0 SP; +1 HP/SP/EP Max -> +5 each
        p_str = SE.stat_pool_contributions({**base, "STR": 12})
        self.assertAlmostEqual(p_str["hp"] - p0["hp"], 1.0)
        p_con = SE.stat_pool_contributions({**base, "CON": 12})
        self.assertAlmostEqual(p_con["hp"] - p0["hp"], 5.0)
        p_dex = SE.stat_pool_contributions({**base, "DEX": 12})
        self.assertAlmostEqual(p_dex["ep"] - p0["ep"], 1.0)
        p_sta = SE.stat_pool_contributions({**base, "STA": 12})
        self.assertAlmostEqual(p_sta["ep"] - p0["ep"], 5.0)
        p_int = SE.stat_pool_contributions({**base, "INT": 11})
        self.assertAlmostEqual(p_int["sp"] - p0["sp"], 2.0)
        p_wis = SE.stat_pool_contributions({**base, "WIS": 11})
        self.assertAlmostEqual(p_wis["sp"] - p0["sp"], 2.0)
        p_max = SE.stat_pool_contributions(base, hp_max_pts=1, sp_max_pts=1, ep_max_pts=1)
        self.assertAlmostEqual(p_max["hp"] - p0["hp"], 5.0)
        self.assertAlmostEqual(p_max["sp"] - p0["sp"], 5.0)
        self.assertAlmostEqual(p_max["ep"] - p0["ep"], 5.0)
        # Mount Olympus training cost level 1
        t1 = SE.stat_training_cost(1)
        self.assertEqual(t1["exp"], 200000)
        self.assertEqual(t1["gold"], 30000)

    def test_random_race_weighted_level_up_rolls(self):
        rng = random.Random(42)
        troll_totals = {s: 0 for s in races.STATS}
        elf_totals = {s: 0 for s in races.STATS}
        rolls_seen = set()
        for _ in range(120):
            g_t = races.roll_level_up_stats(self.char1, race_name="Troll", points=3, rng=rng, apply=False)
            rolls_seen.add(tuple(sorted(g_t.items())))
            for k, v in g_t.items():
                troll_totals[k] += v
            g_e = races.roll_level_up_stats(self.char1, race_name="Elf", points=3, rng=rng, apply=False)
            for k, v in g_e.items():
                elf_totals[k] += v
        # Never identical every level
        self.assertGreater(len(rolls_seen), 5)
        # Troll strongly favors STR+CON over INT+WIS
        self.assertGreater(troll_totals["STR"] + troll_totals["CON"], (troll_totals["INT"] + troll_totals["WIS"]) * 3)
        # Elf strongly favors DEX+INT+WIS over STR+CON
        self.assertGreater(elf_totals["DEX"] + elf_totals["INT"] + elf_totals["WIS"], elf_totals["STR"] + elf_totals["CON"])

    def test_racial_learning_cost_percentages(self):
        self.assertEqual(races.racial_learning_pct("Human", "skill"), 80)
        self.assertEqual(races.racial_learning_pct("Human", "spell"), 80)
        self.assertEqual(races.racial_learning_pct("Giant", "skill"), 100)
        self.assertEqual(races.racial_learning_pct("Giant", "spell"), 160)
        self.assertEqual(races.racial_learning_pct("Dwarf", "skill"), 72)
        self.assertEqual(races.racial_learning_pct("Dwarf", "spell"), 92)
        # Applied in prestige.step_cost_5pct
        self.char1.db.race = "Human"
        self.char1.db.stats = {s: 10 for s in races.STATS}
        human_spell = P.step_cost_5pct(10, ability="spark", char=self.char1)
        self.char1.db.race = "Giant"
        giant_spell = P.step_cost_5pct(10, ability="spark", char=self.char1)
        self.assertAlmostEqual(giant_spell / float(human_spell), 2.0, delta=0.1)


class TestCanonicalCombatAndCommand(EvenniaTest):
    def test_combat_status_defaults_and_all_toggles(self):
        self.char1.db.combat_settings = None
        out = run_cmd(self.char1, CmdCombat, "status")
        self.assertTrue(out.startswith("Combat settings:\n"))
        self.assertIn("Attacking                    : On", out)
        self.assertIn("Defending                    : On", out)
        self.assertIn("Tanking                      : On", out)
        self.assertIn("Percent                      : On", out)
        self.assertIn("Blocks                       : On", out)
        self.assertIn("Reporter                     : On", out)
        self.assertIn("Number                       : On", out)
        self.assertIn("Silent (generic)             : Off", out)
        self.assertIn("Silent (round)               : Off", out)
        self.assertIn("Silent (skill action other)  : Off", out)

        # Help output
        help_out = run_cmd(self.char1, CmdCombat, "help")
        self.assertIn("USAGE: combat <arg>", help_out)
        self.assertIn("'silent round'", help_out)

        # Toggle individual flags & silent on/off
        run_cmd(self.char1, CmdCombat, "blocks")
        self.assertFalse(combat.settings(self.char1)["blocks"])
        run_cmd(self.char1, CmdCombat, "blocks")
        self.assertTrue(combat.settings(self.char1)["blocks"])
        run_cmd(self.char1, CmdCombat, "silent on")
        s = combat.settings(self.char1)
        self.assertTrue(all(s[k] for k in combat.SILENT_SETTING_KEYS))
        run_cmd(self.char1, CmdCombat, "silent off")
        s = combat.settings(self.char1)
        self.assertFalse(any(s[k] for k in combat.SILENT_SETTING_KEYS))
        run_cmd(self.char1, CmdCombat, "silent round")
        self.assertTrue(combat.settings(self.char1)["silent_round"])

    def test_new_round_format_prefixes_and_200k_multi_attack(self):
        room = create_object("typeclasses.rooms.Room", key="Ruined City")
        self.char1.location = room
        combat.ensure_player_stats(self.char1)
        self.char1.db.max_hp = 300
        self.char1.db.hp = 300
        self.char1.db.combat_settings = dict(combat.DEFAULT_COMBAT_SETTINGS)

        dragon = create_object("typeclasses.monsters.Monster", key="Undead Blue Dragon", location=room)
        dragon.db.is_monster = True
        dragon.db.level = 85
        dragon.db.hp = 5000
        dragon.db.max_hp = 5000
        dragon.db.xp_reward = 215000
        dragon.db.dmg_min = 14
        dragon.db.dmg_max = 16
        dragon.db.attack_verb = "bites"

        prof = combat.endgame_multi_attack_profile(dragon)
        self.assertIsNotNone(prof)
        self.assertEqual(prof["min_swings"], 6)
        self.assertEqual(prof["max_swings"], 9)

        # Prefix with number + percent + blocks
        s_blocks = dict(combat.DEFAULT_COMBAT_SETTINGS)
        s_blocks["blocks"] = True
        pref = plain(combat._prefix(15, 300, s_blocks, attacker=dragon, defender=self.char1))
        self.assertEqual(pref, "[ 5] A/D (  5%) ")
        self.assertIn("[ 5]", pref)
        self.assertIn("(  5%)", pref)

        # Run one combat round and verify --------| New Round |--------
        self.char1.ndb.combat_target = dragon
        self.char1.ndb.engaged_mobs = [dragon]
        msgs = []
        orig_msg = self.char1.msg
        self.char1.msg = lambda text=None, **kw: msgs.append(plain(text[0] if isinstance(text, tuple) else text))
        try:
            combat._combat_round(self.char1)
        finally:
            self.char1.msg = orig_msg
            combat.stop_combat(self.char1)
        joined = "\n".join(msgs)
        self.assertIn("--------| New Round |--------", joined)
        # Damage taken from 6-9 swings should stay calibrated (not a 300-dmg one-shot)
        self.assertGreater(int(self.char1.db.hp), 120)


class TestTwoTreeMasteryAndPortalRoom(EvenniaTest):
    def test_two_tree_mastery_and_standalone_guilds(self):
        self.char1.db.level = 25
        self.char1.db.char_class = "Adventurer"
        self.char1.db.main_guilds = []
        self.char1.db.main_guild_levels = {}

        # Join 1st main guild tree
        r1 = GM.join_guild(self.char1, "Ironbound")
        self.assertTrue(GM.member_of(self.char1, "Ironbound"))

        # Blocked from joining 2nd main tree before maxing 1st capstone (GL 20)
        r_block = GM.join_guild(self.char1, "Arcane Evoker")
        self.assertIn("must max out your first guild tree", r_block)
        self.assertFalse(GM.member_of(self.char1, "Arcane Evoker"))

        # Standalone guild freely joinable even before maxing 1st tree
        r_stand = GM.join_guild(self.char1, "Travelers' Guild")
        self.assertTrue(GM.member_of(self.char1, "Travelers' Guild"))

        # Max out 1st tree to GL 20 -> can now join 2nd main guild tree
        GM.set_guild_level(self.char1, "Ironbound", GM.MAX_GUILD_LEVEL)
        r2 = GM.join_guild(self.char1, "Arcane Evoker")
        self.assertTrue(GM.member_of(self.char1, "Arcane Evoker"))
        self.assertEqual(len(GM.main_guilds_of(self.char1)), 2)

        # Blocked from joining 3rd main guild tree
        GM.set_guild_level(self.char1, "Arcane Evoker", GM.MAX_GUILD_LEVEL)
        r3 = GM.join_guild(self.char1, "Nightblade")
        self.assertIn("Two-Tree Mastery allows at most 2 main guild trees", r3)
        self.assertFalse(GM.member_of(self.char1, "Nightblade"))

    def test_six_foundation_trunks_and_portal_room_sw(self):
        self.assertEqual(len(GM.FOUNDATION_TRUNKS), 6)
        ge = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        portal = create_object("typeclasses.rooms.Room", key="Hall of Guild Masters")
        portal.tags.add("guild_masters_room", category="playground_room")
        ge.tags.add("guild_entrance", category="playground_room")
        create_object("typeclasses.exits.Exit", key="southwest", aliases=["sw"], location=ge, destination=portal)
        res = GM.ensure_portal_room()
        self.assertEqual(portal.key, "Portal Room")
        sw_exits = [ex for ex in ge.exits if ex.key.lower() == "southwest" or "sw" in [a.lower() for a in ex.aliases.all()]]
        self.assertTrue(any(ex.destination == portal for ex in sw_exits))


class TestAuditGapsAndPlaytestMechanics(EvenniaTest):
    def test_seven_exact_hunger_bands_and_regen(self):
        expected = [
            (0, "Starved", 0.0),
            (2, "Starved", 0.0),
            (5, "Craving", 0.55),
            (15, "Hungry", 0.75),
            (35, "Peckish", 0.90),
            (60, "Content", 1.00),
            (85, "Full", 0.85),
            (98, "Stuffed", 0.70),
        ]
        for pct, tier, mult in expected:
            row = CSA.get_hunger_tier(pct)
            self.assertEqual(row["tier"], tier, pct)
            self.assertAlmostEqual(row["regen_multiplier"], mult)

        # Starved stops HP regen completely
        combat.ensure_player_stats(self.char1)
        self.char1.db.max_hp = 100
        self.char1.db.hp = 50
        self.char1.db.hunger_pct = 1
        gained = combat._regen_one(self.char1, 1000.0)
        self.assertEqual(gained, 0)

    def test_eje_reinc_tax_formula_and_daily_decay(self):
        # 1,000,000 gold halves tax when tax > 0.5%
        self.assertAlmostEqual(P.eje_tax_after_gold(0.10, 1_000_000), 0.05, places=6)
        self.assertAlmostEqual(P.eje_tax_after_gold(0.10, 2_000_000), 0.025, places=6)
        # Daily natural decay lowers tax
        self.char1.db.reinc_tax = 0.10
        dec = P.apply_reinc_tax_daily_decay(self.char1, days=1)
        self.assertLess(dec["after"], dec["before"])
        # Eje sacrifice deducts gold and lowers tax
        self.char1.db.reinc_tax = 0.10
        self.char1.db.gold = 1_000_000
        sac = P.sacrifice_to_eje(self.char1, gold=1_000_000)
        self.assertTrue(sac["ok"])
        self.assertAlmostEqual(self.char1.db.reinc_tax, 0.05, places=6)
        self.assertEqual(self.char1.db.gold, 0)

    def test_nine_eq_condition_steps_and_ten_health_phrases(self):
        self.assertEqual(len(CSA.EQUIPMENT_CONDITION_SCALE), 9)
        self.assertEqual(CSA.EQUIPMENT_CONDITION_SCALE[0]["current"], "Mint")
        self.assertEqual(CSA.EQUIPMENT_CONDITION_SCALE[-1]["current"], "Broken")
        self.assertEqual(len(PS.HEALTH_PHRASE_BANDS), 10)
        self.assertEqual(PS.health_condition_for_pct(100), "in excellent shape")
        self.assertEqual(PS.health_condition_for_pct(2), "in awful shape")

    def test_la_mob_gear_box_and_lodestone_rub_and_gp_ep(self):
        ge = create_object("typeclasses.rooms.Room", key="Adventurer Guild Entrance")
        cave = create_object("typeclasses.rooms.Room", key="Network of caves")
        self.char1.location = cave
        spells.ensure_sp(self.char1)
        self.char1.db.sp = 100

        # la <mob> with dashed equipment box + canonical health phrase
        dryad = create_object("typeclasses.monsters.Monster", key="An alluring dryad", location=cave)
        dryad.db.is_monster = True
        dryad.db.gender = "female"
        dryad.db.hp = 100
        dryad.db.max_hp = 100
        dryad.db.equipment = [("Small stick", "right hand")]
        la_mob = run_cmd(self.char1, CmdLookAt, "dryad")
        self.assertIn("Small stick (right hand)", la_mob)
        self.assertIn("------------------------------------------------------------------------", la_mob)
        self.assertIn("She is in excellent shape.", la_mob)

        # la <lodestone> + rub <lodestone>
        stone = create_object("typeclasses.objects.Object", key="a small lodestone", aliases=["lodestone"], location=self.char1)
        stone.db.is_lodestone = True
        stone.db.destination_room = ge
        stone.db.destination_name = "Adventurer Guild Entrance"
        stone.db.charges = 2
        la_stone = run_cmd(self.char1, CmdLookAt, "lodestone")
        self.assertIn("Under the surface of the stone, you can see the letters: Adventurer Guild Entrance", la_stone)
        rub_out = run_cmd(self.char1, CmdRub, "lodestone")
        self.assertIn("You rub a small lodestone. You start to get fuzzy, and then fade from view completely.", rub_out)
        self.assertEqual(self.char1.location, ge)
        self.assertEqual(stone.db.charges, 1)

        # gp + ep from cave back to Adventurer Guild Entrance
        self.char1.location = cave
        gp_out = run_cmd(self.char1, CmdGuildPortal, "")
        self.assertIn("You chant: " + __import__("world.chant_data", fromlist=["words"]).words("adventurers guild portal"), gp_out)
        self.assertNotIn("You begin to chant.", gp_out)
        self.assertIn("You create a magical portal to the adventurers guild.", gp_out)
        ep_out = run_cmd(self.char1, CmdEnterPortal, "")
        self.assertEqual(self.char1.location, ge)

        # Terrain-specific blocked-exit lines
        self.assertEqual(blocked_exit_message(cave), "Solid rock blocks your way.")
        city = create_object("typeclasses.rooms.Room", key="On Onyx Lane")
        self.assertEqual(blocked_exit_message(city), "You can't go that way.")
