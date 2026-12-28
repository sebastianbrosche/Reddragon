"""
Comprehensive unit tests for HOLM Wave F (all 7 systems):
  1. Bloodmancer Playable Sub-Guild (12 skills/spells) & Lure Graffiti + Apex Over-Juice
  2. Alchemist Hydra Potion (plant-and-return monster multiplication)
  3. Rogue/Assassin shadow_eye + Shifting Secret Entrances
  4. Infrared + Witch/Psychic Weak-Spot Targeting + Living World Memory Adaptation + Snakeman IR
  5. Data-Driven Hexing, Dwarf/Troll Workshop, Mechanical Blender, Oddworld Spider -> Spider Sludge,
     pour on grave, hex_experiments.jsonl telemetry, Alchemy Journal, Insulated Boots
  6. Data-Driven King's Grace / Sovereign's Whim lowering Dud Tooltip & Wave E Help thresholds
  7. Two Playable KoL-Inspired Puzzle Rooms (The Still Room & The Shattered Mirror Chamber)
"""

import json
import os
import time

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from world import (
    bloodmancer,
    environment,
    hexing,
    kings_grace,
    mastery_help,
    puzzles_kol,
    secret_entrances,
    vision,
    weakspots,
)


def _make_char(key, location, cls="Adventurer", race="human"):
    c = create_object("typeclasses.characters.Character", key=key, location=location)
    c.db.level = 5
    c.db.hp = 80
    c.db.max_hp = 80
    c.db.sp = 80
    c.db.max_sp = 80
    c.db.coins = 500
    c.db.race = race
    c.db.char_class = cls
    c.db.prestige_class = cls
    c.db.mastery = {}
    return c


def _make_mob(key, location, level=2, hp=40, monster_id=None):
    m = create_object("typeclasses.characters.Character", key=key, location=location)
    m.db.is_monster = True
    m.db.level = level
    m.db.hp = hp
    m.db.max_hp = hp
    m.db.dmg_min = 2
    m.db.dmg_max = 5
    m.db.xp_reward = 30
    m.db.monster_id = monster_id or key.lower().replace(" ", "_")
    return m


def _make_corpse(key, location, mob_key="sewer rat", mob_level=2):
    c = create_object("typeclasses.objects.Object", key=key, location=location)
    c.db.is_corpse = True
    c.db.mob_key = mob_key
    c.db.mob_level = mob_level
    return c


class TestWaveFSystems(EvenniaTest):
    def setUp(self):
        super().setUp()
        weakspots.reset_world_memory()
        bloodmancer.reset_juice_memory()
        self.test_room = create_object("typeclasses.rooms.Room", key="Valenholm Test Lane")
        self.alt_room_1 = create_object("typeclasses.rooms.Room", key="Harbor Alley")
        self.alt_room_2 = create_object("typeclasses.rooms.Room", key="Old Market Street")
        self.alt_room_3 = create_object("typeclasses.rooms.Room", key="North Gate Road")

    def tearDown(self):
        weakspots.reset_world_memory()
        bloodmancer.reset_juice_memory()
        super().tearDown()

    # ------------------------------------------------------------------
    # 1. BLOODMANCER SUB-GUILD (12 SKILLS/SPELLS) + MAP JUICING + APEX
    # ------------------------------------------------------------------
    def test_bloodmancer_join_and_all_12_arts(self):
        warrior = _make_char("TestWarrior", self.test_room, cls="Ironbound")
        ok, _ = bloodmancer.join_bloodmancer(warrior)
        self.assertFalse(ok)

        necro = _make_char("TestNecro", self.test_room, cls="Ossuary")
        ok, msg = bloodmancer.join_bloodmancer(necro)
        self.assertTrue(ok)
        self.assertTrue(bloodmancer.is_bloodmancer(necro))
        self.assertIn("12 Bloodmancer arts", msg)

        # 1. extract blood (tiered)
        c_rat = _make_corpse("corpse of sewer rat", self.test_room, mob_key="sewer rat", mob_level=1)
        ok, _, v1 = bloodmancer.extract_blood(necro)
        self.assertTrue(ok)
        self.assertEqual(v1.db.blood_tier, "beast_blood")

        c_demon = _make_corpse("corpse of elder demon", self.test_room, mob_key="elder demon", mob_level=14)
        ok, _, v2 = bloodmancer.extract_blood(necro, "elder demon")
        self.assertTrue(ok)
        self.assertEqual(v2.db.blood_tier, "abyssal_blood")

        # 2. inscribe lure + complete_lure_pop + Apex over-juice
        ok, msg = bloodmancer.inscribe_lure(necro, delay_seconds=0)
        self.assertTrue(ok)
        spawned1 = bloodmancer.complete_lure_pop(self.test_room.id, blood_power=1)
        self.assertGreaterEqual(len(spawned1), 2)
        bloodmancer.complete_lure_pop(self.test_room.id, blood_power=1)
        spawned3 = bloodmancer.complete_lure_pop(self.test_room.id, blood_power=1)
        self.assertTrue(any(getattr(m.db, "is_apex_predator", False) for m in spawned3))

        # 3. blood curse + Holy Dread + Paladin purify
        paladin = _make_char("TestPaladin", self.test_room, cls="Paladin")
        holy_mob = _make_mob("temple acolyte", self.test_room, level=3)
        create_object("typeclasses.exits.Exit", key="north", location=self.test_room, destination=self.alt_room_1)
        ok, _ = bloodmancer.blood_curse(necro)
        self.assertTrue(ok)
        self.assertTrue(bloodmancer.is_room_blood_cursed(self.test_room))
        self.assertTrue(bloodmancer.holy_dread_penalty(paladin))
        self.assertEqual(holy_mob.location, self.alt_room_1)
        ok, _ = bloodmancer.purify_blood_curse(paladin)
        self.assertTrue(ok)
        self.assertFalse(bloodmancer.is_room_blood_cursed(self.test_room))

        # 4. corpse rite + acceleration + demon rise
        c_rite = _make_corpse("corpse of goblin", self.test_room, mob_key="goblin", mob_level=3)
        c_vet = _make_corpse("corpse of veteran orc", self.test_room, mob_key="veteran orc", mob_level=6)
        bloodmancer.extract_blood(necro, "veteran orc")
        ok, _ = bloodmancer.corpse_rite(necro, delay_seconds=120)
        self.assertTrue(ok)
        acc, demons = bloodmancer.accelerate_corpse_rite(self.test_room, seconds=130)
        self.assertTrue(acc)
        self.assertGreaterEqual(len(demons), 1)
        self.assertTrue(any(getattr(d.db, "is_blood_demon", False) for d in demons))

        # 5 to 11. Combat spells
        foe = _make_mob("goblin brute", self.test_room, level=4, hp=60)
        ok, _ = bloodmancer.crimson_tether(necro, foe)
        self.assertTrue(ok)
        reduced, tmsg = bloodmancer.apply_tether_redirect(necro, 20)
        self.assertLess(reduced, 20)
        self.assertIn("Crimson Tether", tmsg)

        ok, _ = bloodmancer.hemorrhage(necro, foe)
        self.assertTrue(ok)
        self.assertEqual(foe.db.hemorrhage_stacks, 1)
        bdmg, bmsg = bloodmancer.tick_hemorrhage(foe)
        self.assertGreater(bdmg, 0)

        ok, _, hits = bloodmancer.blood_boil(necro)
        self.assertTrue(ok)
        self.assertGreaterEqual(len(hits), 1)

        necro.db.hp = 80
        necro.db.sp = 10
        ok, _ = bloodmancer.sanguine_pact(necro)
        self.assertTrue(ok)
        self.assertGreater(necro.db.sp, 10)

        ok, _, ldmg = bloodmancer.arterial_lance(necro, foe)
        self.assertTrue(ok)
        self.assertGreater(ldmg, 0)

        ok, _ = bloodmancer.coagulate(necro)
        self.assertTrue(ok)
        self.assertGreater(bloodmancer.coagulate_armor_bonus(necro), 0)

        foe.db.hp = 5
        ok, _, sup_vial = bloodmancer.exsanguinate(necro, foe)
        self.assertTrue(ok)
        self.assertIsNotNone(sup_vial)

        # 12. crimson distillation -> Sanguine Elixir
        ok, _, elixir = bloodmancer.crimson_distillation(necro)
        self.assertTrue(ok)
        self.assertIsNotNone(elixir)
        ok, dmsg = bloodmancer.drink_sanguine_elixir(necro, elixir)
        self.assertTrue(ok)
        self.assertIn("Sanguine Elixir", dmsg)

    # ------------------------------------------------------------------
    # 2. HYDRA POTION (PLANT-AND-RETURN MONSTER MULTIPLICATION)
    # ------------------------------------------------------------------
    def test_hydra_potion_multiplication_and_apex(self):
        alch = _make_char("TestAlch", self.alt_room_2, cls="Arcane Evoker")
        potion, _ = hexing.spawn_workshop_item("hydra potion", alch)
        corpse = _make_corpse("corpse of cobble goblin", self.alt_room_2, mob_key="cobble goblin", mob_level=3)
        ok, msg = bloodmancer.pour_hydra_potion(alch, potion, corpse, delay_seconds=0)
        self.assertTrue(ok)
        self.assertIn("three mutated copies", msg.lower())

        pop1 = bloodmancer.complete_hydra_pop(self.alt_room_2.id, "cobble goblin", base_level=3)
        self.assertEqual(len(pop1), 3)
        bloodmancer.complete_hydra_pop(self.alt_room_2.id, "cobble goblin", base_level=3)
        pop3 = bloodmancer.complete_hydra_pop(self.alt_room_2.id, "cobble goblin", base_level=3)
        self.assertEqual(len(pop3), 4)  # 3 mutated + 1 Apex Hydra-Stalker
        self.assertTrue(any(getattr(m.db, "is_apex_predator", False) for m in pop3))

    # ------------------------------------------------------------------
    # 3. SHADOW EYE + SHIFTING SECRET ENTRANCES
    # ------------------------------------------------------------------
    def test_shadow_eye_and_shifting_secret_entrances(self):
        pool = [self.test_room, self.alt_room_1, self.alt_room_2, self.alt_room_3]
        anchors1 = secret_entrances.shift_secret_entrances(candidate_rooms=pool)
        self.assertEqual(len(anchors1), 3)

        # Pick the room where sunken_vault is anchored
        vault_anchor_id = anchors1["sunken_vault"]
        anchor_room = next(r for r in pool if r.id == vault_anchor_id)

        normie = _make_char("NormalJoe", anchor_room, cls="Ironbound")
        ok, _ = secret_entrances.train_shadow_eye(normie)
        self.assertFalse(ok)
        self.assertEqual(secret_entrances.shadow_eye_room_line(anchor_room, normie), "")

        rogue = _make_char("ShadowRogue", anchor_room, cls="Nightblade")
        ok, _ = secret_entrances.train_shadow_eye(rogue)
        self.assertTrue(ok)
        tell = secret_entrances.shadow_eye_room_line(anchor_room, rogue)
        self.assertIn("Shadow Eye", tell)
        self.assertIn("The Sunken Vault", tell)

        ok, rmsg = secret_entrances.reveal_secret_entrance(rogue, duration=0)
        self.assertTrue(ok)
        self.assertIn("The Sunken Vault", rmsg)
        self.assertTrue(any(o.key == "vault" for o in anchor_room.contents))

        # Shift on reboot -> anchors relocate
        anchors2 = secret_entrances.shift_secret_entrances(candidate_rooms=pool)
        self.assertNotEqual(anchors2["sunken_vault"], anchors1["sunken_vault"])

    # ------------------------------------------------------------------
    # 4. INFRARED WEAK-SPOT TARGETING + WORLD MEMORY ADAPTATION + SNAKEMAN
    # ------------------------------------------------------------------
    def test_weakspots_snakeman_and_world_memory_adaptation(self):
        snake = _make_char("Sssyl", self.test_room, cls="Coven of Mind", race="snakeman")
        can_ir, _ = vision.can_use_ir(snake)
        self.assertTrue(can_ir)
        vision.toggle_ir(snake, "on")
        self.assertTrue(weakspots.can_sense_weakspot(snake))

        rat = _make_mob("sewer rat", self.test_room, level=2, hp=30, monster_id="sewer_rat")
        undead = _make_mob("skeletal warrior", self.test_room, level=4, hp=50, monster_id="skeleton")

        line_rat = weakspots.inspect_weakspot_line(rat, snake)
        self.assertIn("Infrared Weak Spot", line_rat)
        self.assertIn("belly", line_rat)
        line_undead = weakspots.inspect_weakspot_line(undead, snake)
        self.assertIn("Cold thermal profile", line_undead)

        # Aim at belly during Golden Age -> +40% dmg, +25% crit
        weakspots.set_aim(snake, "belly")
        res_gold = weakspots.resolve_aimed_attack(snake, rat, 10)
        self.assertTrue(res_gold["hit_weakspot"])
        self.assertEqual(res_gold["dmg"], 14)
        self.assertAlmostEqual(res_gold["crit_bonus"], 0.25)

        # Farm past GOLDEN_AGE_KILLS -> global species adaptation!
        for _ in range(weakspots.GOLDEN_AGE_KILLS):
            weakspots.record_weakspot_kill(snake, rat)

        res_adapt = weakspots.resolve_aimed_attack(snake, rat, 10)
        self.assertTrue(res_adapt["adapted_glance"])
        self.assertLess(res_adapt["dmg"], 10)
        self.assertIn("glances off", res_adapt["notice"])
        self.assertIn("Infrared Adaptation", weakspots.inspect_weakspot_line(rat, snake))

    # ------------------------------------------------------------------
    # 5. WORKSHOP, BLENDER, SPIDER SLUDGE, POUR ON GRAVE, TELEMETRY, JOURNAL
    # ------------------------------------------------------------------
    def test_workshop_hexing_duds_journal_and_telemetry(self):
        workshop = hexing.ensure_workshop_room()
        alch = _make_char("HexWitch", workshop, cls="Coven of Mind")
        alch.db.coins = 500

        ok, _, blender = hexing.buy_workshop_item(alch, "dwarven mechanical blender")
        self.assertTrue(ok)
        ok, _, boots = hexing.buy_workshop_item(alch, "insulated rubber boots")
        self.assertTrue(ok)
        self.assertTrue(getattr(boots.db, "insulated", False))
        boots.db.worn = True
        self.assertTrue(environment.has_insulated_boots(alch))

        ok, _, spider = hexing.buy_workshop_item(alch, "oddworld spider")
        self.assertTrue(ok)

        # Blend oddworld spider -> spider sludge
        ok, bmsg, sludge = hexing.blend_items(alch, "oddworld spider")
        self.assertTrue(ok)
        self.assertEqual(sludge.key, "spider sludge")

        # Progressive tooltips by Alchemy Mastery
        alch.db.alchemy_mastery = 10
        low_tip = sludge.return_appearance(alch)
        self.assertIn("wet cellar", low_tip)
        self.assertNotIn("pouring it on a grave", low_tip)

        alch.db.alchemy_mastery = 55
        mid_tip = sludge.return_appearance(alch)
        self.assertIn("too many legs", mid_tip)

        alch.db.alchemy_mastery = 85
        master_tip = sludge.return_appearance(alch)
        self.assertIn("pouring it on a grave", master_tip)

        # Pour spider sludge on grave -> summons bound grave-spider + updates journal
        grave = create_object("typeclasses.objects.Object", key="fresh grave mound", location=workshop)
        grave.db.is_grave = True
        ok, pmsg = hexing.apply_hex_interaction(alch, "pour", "spider sludge", "grave")
        self.assertTrue(ok)
        self.assertIn("grave-spider", pmsg.lower())
        self.assertTrue(any(o.key == "bound grave-spider" for o in workshop.contents))
        jtext = hexing.render_alchemy_journal(alch)
        self.assertIn("spider sludge", jtext)
        self.assertIn("Secret Use Discovered", jtext)

        # Telemetry file exists and has valid JSONL entries
        self.assertTrue(os.path.exists(hexing.TELEMETRY_PATH))
        with open(hexing.TELEMETRY_PATH, "r", encoding="utf-8") as fh:
            lines = [ln.strip() for ln in fh if ln.strip()]
        self.assertGreaterEqual(len(lines), 2)
        last = json.loads(lines[-1])
        self.assertEqual(last["command"], "pour")

    # ------------------------------------------------------------------
    # 6. KING'S GRACE / SOVEREIGN'S WHIM LOWERING TOOLTIP & HELP THRESHOLDS
    # ------------------------------------------------------------------
    def test_kings_grace_lowers_dud_and_help_thresholds(self):
        self.assertGreaterEqual(len(kings_grace.all_whims()), 15)
        whim = kings_grace.rotate_active_whim("barefoot_rat_stomp")
        self.assertEqual(whim["id"], "barefoot_rat_stomp")

        showman = _make_char("ShowmanCarl", self.test_room, cls="Adventurer")
        showman.db.alchemy_mastery = 50
        sludge = hexing.create_dud_object("spider_sludge", showman)

        # At 0 favor and 50% mastery -> Mid tier (no grave hint yet)
        self.assertNotIn("pouring it on a grave", sludge.return_appearance(showman))
        # Record active whim -> gains favor
        gained, fav, matched = kings_grace.record_whim_action(showman, "barefoot_rat_kill", notify=False)
        self.assertTrue(matched)
        self.assertGreater(gained, 0)

        # At 100 favor -> -35% threshold discount: 50% + 35% = 85% -> Master tier unlocked!
        kings_grace.set_favor(showman, 100)
        tip = sludge.return_appearance(showman)
        self.assertIn("pouring it on a grave", tip)
        self.assertIn("King's Grace", tip)

        # Also unlocks Wave E mastery_help Master Secrets early (60% + 35% = 95% >= 90%)
        showman.db.mastery = {"lightning bolt": 60}
        htext = mastery_help.render_mastery_help(showman, "lightning bolt")
        self.assertIn("[Master Secrets]", htext)
        self.assertIn("King's Grace", htext)

        # Pure Mastery still unlocks everything at 0 favor
        scholar = _make_char("PureScholar", self.test_room, cls="Adventurer")
        scholar.db.alchemy_mastery = 90
        scholar.db.mastery = {"lightning bolt": 95}
        self.assertIn("pouring it on a grave", sludge.return_appearance(scholar))
        self.assertIn("[Master Secrets]", mastery_help.render_mastery_help(scholar, "lightning bolt"))

    # ------------------------------------------------------------------
    # 7. TWO PLAYABLE KOL-INSPIRED PUZZLE ROOMS
    # ------------------------------------------------------------------
    def test_kol_puzzle_rooms_still_and_mirror(self):
        still, mirror = puzzles_kol.ensure_kol_puzzles()
        hero = _make_char("PuzzleHero", still, cls="Adventurer", race="mindflayer")
        hero.db.coins = 0

        # Still Room: too early -> fails; disturb resets; after 10s -> solves!
        t0 = time.time()
        puzzles_kol.begin_still_wait(hero, now=t0)
        ok, _ = puzzles_kol.check_still_room(hero, required_seconds=10.0, now=t0 + 3.0)
        self.assertFalse(ok)
        ok, smsg = puzzles_kol.check_still_room(hero, required_seconds=10.0, now=t0 + 12.0)
        self.assertTrue(ok)
        self.assertIn("Silence wins", smsg)
        self.assertGreaterEqual(hero.db.coins, 40)

        # Shattered Mirror Chamber: UV clue + Riddle path + Brute-force Smash path
        hero.location = mirror
        vision.toggle_uv(hero, "on")
        uv_lines = vision.uv_room_lines(mirror, hero, colored=False)
        self.assertTrue(any("WODAHS" in ln for ln in uv_lines))

        ok, _ = puzzles_kol.turn_mirror(hero, "east")
        self.assertTrue(ok)
        ok, rmsg = puzzles_kol.solve_mirror(hero, "wodahs")
        self.assertTrue(ok)
        self.assertIn("Lunar Clarity", rmsg)

        # Brute-force alternative
        ok, bmsg = puzzles_kol.smash_mirror(hero)
        self.assertTrue(ok)
        self.assertIn("Seven Moons' Luck", bmsg)
        self.assertGreater(float(hero.db.mirror_cursed_until or 0), time.time())
