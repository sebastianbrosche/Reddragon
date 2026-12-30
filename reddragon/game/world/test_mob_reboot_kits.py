"""
Tests for per-reboot monster guild kits, special effects, scouting, and party targeting.
"""

import copy
import random
from types import SimpleNamespace

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from typeclasses.characters import Character
from typeclasses.monsters import Monster
from typeclasses.rooms import Room
from world import combat, mob_reboot_kits, party_system


class TestMobRebootKits(EvenniaTest):
    def setUp(self):
        super().setUp()
        mob_reboot_kits.set_reboot_seed("test-seed-initial")
        self.arena = create_object(Room, key="Reboot Kit Test Room")
        self.fighter = create_object(Monster, key="Ironbound Captain", location=self.arena)
        self.fighter.db.level = 25
        self.fighter.db.hp = 500
        self.fighter.db.max_hp = 500
        self.fighter.db.dmg_min = 12
        self.fighter.db.dmg_max = 18
        self.fighter.db.archetype = "fighter"
        self.fighter.db.wielded = "runed longsword"
        self.fighter.db.equipment = [("runed longsword", "right hand"), ("steel breastplate", "torso")]
        self.fighter.db.loot = ["runed longsword", "captain signet ring"]

        self.caster = create_object(Monster, key="Archmage Vex", location=self.arena)
        self.caster.db.level = 30
        self.caster.db.hp = 420
        self.caster.db.max_hp = 420
        self.caster.db.dmg_min = 14
        self.caster.db.dmg_max = 22
        self.caster.db.archetype = "caster"
        self.caster.db.loot = ["silk starlight robe", "sapphire focus wand"]

    def test_fighter_stays_fighter_and_rolls_varied_guilds_across_20_reboots(self):
        seen_guilds = set()
        seen_effects = set()
        expected_pool = set(mob_reboot_kits.ARCHETYPE_GUILDS["fighter"])
        loot_before = copy.deepcopy(list(self.fighter.db.loot))
        eq_before = copy.deepcopy(list(self.fighter.db.equipment))
        wielded_before = self.fighter.db.wielded

        for i in range(20):
            mob_reboot_kits.set_reboot_seed("fighter-reboot-%d" % i)
            profile = mob_reboot_kits.get_mob_reboot_profile(self.fighter)
            self.assertEqual(profile["archetype"], "fighter")
            self.assertIn(profile["guild"], expected_pool)
            self.assertGreaterEqual(len(profile["abilities"]), 3)
            self.assertEqual(len(profile["effects"]), 2)
            seen_guilds.add(profile["guild"])
            for fx in profile["effect_keys"]:
                seen_effects.add(fx)
            # Loot and equipment must be 100% untouched every reboot.
            self.assertEqual(list(self.fighter.db.loot), loot_before)
            self.assertEqual(list(self.fighter.db.equipment), eq_before)
            self.assertEqual(self.fighter.db.wielded, wielded_before)

        self.assertGreaterEqual(len(seen_guilds), 3)
        self.assertGreaterEqual(len(seen_effects), 6)

    def test_caster_stays_caster_and_rolls_varied_spell_kits(self):
        seen_guilds = set()
        seen_abilities = set()
        expected_pool = set(mob_reboot_kits.ARCHETYPE_GUILDS["caster"])
        loot_before = copy.deepcopy(list(self.caster.db.loot))

        for i in range(20):
            mob_reboot_kits.set_reboot_seed("caster-reboot-%d" % i)
            profile = mob_reboot_kits.get_mob_reboot_profile(self.caster)
            self.assertEqual(profile["archetype"], "caster")
            self.assertIn(profile["guild"], expected_pool)
            seen_guilds.add(profile["guild"])
            for ab in profile["abilities"]:
                seen_abilities.add(ab["key"])
            self.assertEqual(list(self.caster.db.loot), loot_before)

        self.assertGreaterEqual(len(seen_guilds), 3)
        self.assertGreaterEqual(len(seen_abilities), 8)

    def test_deterministic_within_same_reboot_and_fresh_on_rotate(self):
        mob_reboot_kits.set_reboot_seed("stable-reboot-42")
        p1 = mob_reboot_kits.get_mob_reboot_profile(self.fighter)
        p2 = mob_reboot_kits.get_mob_reboot_profile(self.fighter)
        self.assertEqual(p1["guild"], p2["guild"])
        self.assertEqual(p1["effect_keys"], p2["effect_keys"])

        mob_reboot_kits.rotate_reboot_seed("stable-reboot-43")
        p3 = mob_reboot_kits.get_mob_reboot_profile(self.fighter)
        self.assertEqual(p3["reboot_seed"], "stable-reboot-43")

    def test_auto_archetype_inference(self):
        swordsman = create_object(Monster, key="Bandit Swordsman", location=self.arena)
        swordsman.db.level = 12
        swordsman.db.wielded = "iron broadsword"
        self.assertEqual(mob_reboot_kits.infer_mob_archetype(swordsman), "fighter")

        necro = create_object(Monster, key="Crypt Necromancer", location=self.arena)
        necro.db.level = 18
        self.assertEqual(mob_reboot_kits.infer_mob_archetype(necro), "caster")

        wyrm = create_object(Monster, key="Ash Wyrm", location=self.arena)
        wyrm.db.level = 35
        self.assertEqual(mob_reboot_kits.infer_mob_archetype(wyrm), "primal")

    def test_scouting_surfaces_guild_and_effects_in_look_and_consider(self):
        mob_reboot_kits.set_reboot_seed("scout-seed-1")
        profile = mob_reboot_kits.get_mob_reboot_profile(self.fighter)

        brief = "\n".join(mob_reboot_kits.format_mob_scout_lines(self.fighter, detailed=False))
        detailed = "\n".join(mob_reboot_kits.format_mob_scout_lines(self.fighter, detailed=True))
        self.assertIn(profile["guild"], brief)
        self.assertIn(profile["guild"], detailed)
        for fx in profile["effects"]:
            self.assertIn(fx["name"], detailed)

        look_out = self.fighter.return_appearance(self.char1)
        self.assertIn(profile["guild"], look_out)

        self.char1.db.level = 20
        self.char1.db.hp = 300
        self.char1.db.max_hp = 300
        con_out = combat.consider_text(self.char1, self.fighter)
        self.assertIn(profile["guild"], con_out)
        self.assertIn("Special effects:", con_out)
        self.assertNotIn(chr(0x2014), look_out)
        self.assertNotIn(chr(0x2013), look_out)
        self.assertNotIn(chr(0x2014), con_out)
        self.assertNotIn(chr(0x2013), con_out)

    def test_combat_execution_and_reactive_special_effects(self):
        hero = create_object(Character, key="TestHero", location=self.arena)
        hero.db.level = 25
        hero.db.hp = 400
        hero.db.max_hp = 400
        hero.db.sp = 150
        hero.db.max_sp = 150

        # Run forced turn on caster and verify damage + lines.
        res = mob_reboot_kits.execute_mob_reboot_turn(
            self.caster, hero, room=self.arena, rng=random.Random(7), force_trigger=True
        )
        self.assertTrue(res["triggered"])
        self.assertIsNotNone(res["ability"])
        self.assertGreater(res["total_damage"], 0)
        self.assertLess(int(hero.db.hp), 400)
        self.assertTrue(len(res["lines"]) > 0)

        # Explicitly test reactive special effects by pinning profile on ndb.
        self.fighter.ndb._reboot_profile = {
            "reboot_seed": mob_reboot_kits.get_reboot_seed(),
            "archetype": "fighter",
            "guild": "Ironbound",
            "abilities": mob_reboot_kits.GUILD_ABILITIES["Ironbound"][:3],
            "effects": [
                {"key": "molten_thorns", "name": "Molten Thorns", "look_clue": "", "scout_tell": ""},
                {"key": "static_discharge", "name": "Static Discharge", "look_clue": "", "scout_tell": ""},
            ],
            "effect_keys": ("molten_thorns", "static_discharge"),
            "tier": "boss",
            "aura_clue": "",
        }
        hp_before = int(hero.db.hp)
        melee_fx = mob_reboot_kits.on_mob_hit_effects(self.fighter, hero, dmg=40, is_spell=False, room=self.arena)
        self.assertIn("molten_thorns", melee_fx["effects_fired"])
        self.assertGreater(melee_fx["retaliation_damage"], 0)
        self.assertLess(int(hero.db.hp), hp_before)

        hp_before_spell = int(hero.db.hp)
        spell_fx = mob_reboot_kits.on_mob_hit_effects(self.fighter, hero, dmg=40, is_spell=True, room=self.arena)
        self.assertIn("static_discharge", spell_fx["effects_fired"])
        self.assertGreater(spell_fx["retaliation_damage"], 0)
        self.assertLess(int(hero.db.hp), hp_before_spell)

    def test_party_targeting_rules_p1_physical_p1_p2_spell_full_aoe(self):
        p1 = create_object(Character, key="TankOne", location=self.arena)
        p2 = create_object(Character, key="OffTankTwo", location=self.arena)
        p3 = create_object(Character, key="MageThree", location=self.arena)
        for ch in (p1, p2, p3):
            ch.db.hp = 500
            ch.db.max_hp = 500
            ch.db.sp = 200
            ch.db.max_sp = 200
            ch.db.level = 25

        ok, _ = party_system.create_party(p1, name="Vanguard", open_party=True)
        self.assertTrue(ok)
        party_system.join_party(p2, "Vanguard")
        party_system.join_party(p3, "Vanguard")
        party_system.set_position(p1, p1, 1)
        party_system.set_position(p1, p2, 2)
        party_system.set_position(p1, p3, 3)

        # Physical: ALWAYS hits Position 1 (even if triggered from P3's combat call).
        for i in range(25):
            targets = mob_reboot_kits._resolve_party_targets(
                self.fighter, p3, self.arena, "physical", rng=random.Random(i)
            )
            self.assertEqual(targets, [p1])

        # Single-target spell: ~75% P1, ~25% P2, NEVER P3 while P1/P2 alive.
        counts = {p1: 0, p2: 0, p3: 0}
        rng = random.Random(12345)
        for _ in range(200):
            targets = mob_reboot_kits._resolve_party_targets(
                self.caster, p3, self.arena, "single_spell", rng=rng
            )
            self.assertEqual(len(targets), 1)
            counts[targets[0]] += 1
        self.assertEqual(counts[p3], 0)
        self.assertGreater(counts[p1], 120)
        self.assertGreater(counts[p2], 25)

        # AoE spell: ALWAYS hits entire alive party in room.
        aoe_targets = mob_reboot_kits._resolve_party_targets(
            self.caster, p1, self.arena, "aoe_spell", rng=random.Random(1)
        )
        self.assertEqual(set(aoe_targets), {p1, p2, p3})

        # Full turn with an AoE ability damages all three party members.
        self.caster.ndb._reboot_profile = {
            "reboot_seed": mob_reboot_kits.get_reboot_seed(),
            "archetype": "caster",
            "guild": "Arcane Evoker",
            "abilities": [mob_reboot_kits.GUILD_ABILITIES["Arcane Evoker"][0]],  # Fireball (aoe_spell)
            "effects": [
                {"key": "blood_enrage", "name": "Blood Enrage", "look_clue": "", "scout_tell": ""},
            ],
            "effect_keys": ("blood_enrage",),
            "tier": "boss",
            "aura_clue": "",
        }
        res = mob_reboot_kits.execute_mob_reboot_turn(
            self.caster, p1, room=self.arena, rng=random.Random(9), force_trigger=True
        )
        self.assertTrue(res["triggered"])
        self.assertEqual(res["target_kind"], "aoe_spell")
        self.assertEqual(set(res["targets"]), {p1, p2, p3})
        for ch in (p1, p2, p3):
            self.assertLess(int(ch.db.hp), 500)
