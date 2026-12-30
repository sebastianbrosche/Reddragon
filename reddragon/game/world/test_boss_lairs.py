"""
Tests for HOLM hidden equipment-boss lairs (world/boss_lairs.py)
and raid mechanics engine (world/raid_mechanics.py).
"""

from __future__ import annotations

import pathlib
import random

from evennia.utils.create import create_object
from evennia.utils.test_resources import EvenniaTest

from typeclasses.rooms import _visible_exit_names
from world import boss_lairs as BL
from world import raid_mechanics as RM


class _DeterministicRng(random.Random):
    def randint(self, a, b):
        return (a + b) // 2

    def choice(self, seq):
        return seq[0]


def _make_party_member(name: str, pos: int, hp: int = 1200, sp: int = 400, location=None):
    char = create_object("typeclasses.characters.Character", key=name, location=location)
    char.db.party_position = pos
    char.db.max_hp = hp
    char.db.hp = hp
    char.db.max_sp = sp
    char.db.sp = sp
    return char


class TestBossLairsAndRaidMechanics(EvenniaTest):
    def test_no_em_or_en_dashes_anywhere(self):
        base = pathlib.Path(__file__).resolve().parent
        for fname in ("raid_mechanics.py", "boss_lairs.py", "test_boss_lairs.py"):
            text = (base / fname).read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"Found em dash in {fname}")
            self.assertNotIn("\u2013", text, f"Found en dash in {fname}")

    def test_all_five_lair_graphs_connected_and_valid(self):
        report = BL.verify_lair_graphs()
        self.assertTrue(report["ok"], f"Graph problems: {report['problems']}")
        self.assertEqual(len(report["lairs"]), 5)
        expected_xp = {
            "lair_iron_warden": 50000,
            "lair_whispering_ossuary": 250000,
            "lair_molten_forge": 1500000,
            "lair_astral_spire": 6000000,
            "lair_tiamat_sanctum": 20000000,
        }
        for lid, xp in expected_xp.items():
            self.assertEqual(report["lairs"][lid]["boss_xp"], xp)
            self.assertGreaterEqual(report["lairs"][lid]["rooms"], 8)
            self.assertLessEqual(report["lairs"][lid]["rooms"], 15)

    def test_secret_passage_hidden_until_discovered_and_fire_ward_check(self):
        # Tier 1: search discovers flooded masonry seam
        built1 = BL.build_lair("lair_iron_warden")
        anchor = built1["anchor_room"]
        secret_ex = built1["secret_exit"]
        player = _make_party_member("Scout", 1, hp=600, location=anchor)

        self.assertFalse(bool(secret_ex.db.discovered))
        self.assertNotIn("seam", _visible_exit_names(anchor, player))

        # Cannot traverse blindly before discovery
        secret_ex.at_traverse(player, secret_ex.destination)
        self.assertEqual(player.location, anchor)

        # Search reveals secret passage
        found, _msg = BL.discover_secret_passage(anchor, actor=player, method="search")
        self.assertTrue(found)
        self.assertTrue(bool(secret_ex.db.discovered))
        self.assertIn("seam", _visible_exit_names(anchor, player))

        secret_ex.at_traverse(player, secret_ex.destination)
        self.assertEqual(player.location, built1["rooms"]["iw_sluice_drop"])

        # Tier 2: lever-gated secret passage
        built2 = BL.build_lair("lair_whispering_ossuary")
        anchor2 = built2["anchor_room"]
        secret2 = built2["secret_exit"]
        player2 = _make_party_member("Delver", 1, hp=600, location=anchor2)
        found_clue, clue_msg = BL.discover_secret_passage(anchor2, actor=player2, method="search")
        self.assertTrue(found_clue)
        self.assertIn("lever", clue_msg.lower())
        self.assertFalse(bool(secret2.db.discovered))
        found_open, _ = BL.discover_secret_passage(anchor2, actor=player2, method="lever")
        self.assertTrue(found_open)
        self.assertTrue(bool(secret2.db.discovered))

        # Tier 3: Surtur lava-tube requires fire ward after discovery
        built3 = BL.build_lair("lair_molten_forge")
        anchor3 = built3["anchor_room"]
        secret3 = built3["secret_exit"]
        player3 = _make_party_member("ForgeWalker", 1, hp=600, location=anchor3)
        BL.discover_secret_passage(anchor3, actor=player3, method="search")
        self.assertTrue(bool(secret3.db.discovered))

        # Without fire ward: blocked & takes scorch damage
        secret3.at_traverse(player3, secret3.destination)
        self.assertEqual(player3.location, anchor3)
        self.assertLess(int(player3.db.hp), 600)

        # With fire ward: crosses cleanly
        RM.apply_fire_ward(player3)
        secret3.at_traverse(player3, secret3.destination)
        self.assertEqual(player3.location, built3["rooms"]["mf_basalt_throat"])

    def test_guard_gate_locking_and_unlocking_for_tier1_and_tiamat(self):
        # Tier 1: 2 Shield-Bearers must die to unseal vault
        built = BL.build_lair("lair_iron_warden")
        staging = built["rooms"]["iw_staging_alcove"]
        sanctum = built["rooms"]["iw_vaelor_vault"]
        gate = built["sealed_exit"]
        hero = _make_party_member("Tank", 1, hp=1000, location=staging)

        self.assertFalse(gate.is_unsealed())
        self.assertEqual(len(gate.living_guards()), 2)
        gate.at_traverse(hero, sanctum)
        self.assertEqual(hero.location, staging)

        # Slay first guard -> still sealed (1 seal holds)
        guards = gate.living_guards()
        guards[0].db.hp = 0
        self.assertFalse(gate.is_unsealed())
        gate.at_traverse(hero, sanctum)
        self.assertEqual(hero.location, staging)

        # Slay second guard -> unsealed!
        guards[1].db.hp = 0
        self.assertTrue(gate.is_unsealed())
        gate.at_traverse(hero, sanctum)
        self.assertEqual(hero.location, sanctum)

        # Tier 5: Tiamat requires all 5 chromatic Dragonkin guards slain
        t_built = BL.build_lair("lair_tiamat_sanctum")
        t_staging = t_built["rooms"]["ts_staging_alcove"]
        t_sanctum = t_built["rooms"]["ts_tiamat_sanctum"]
        t_gate = t_built["sealed_exit"]
        raider = _make_party_member("DragonTank", 1, hp=2500, location=t_staging)

        self.assertEqual(len(t_gate.living_guards()), 5)
        t_gate.at_traverse(raider, t_sanctum)
        self.assertEqual(raider.location, t_staging)

        for g in t_gate.living_guards():
            g.db.hp = 0
        self.assertTrue(t_gate.is_unsealed())
        t_gate.at_traverse(raider, t_sanctum)
        self.assertEqual(raider.location, t_sanctum)

    def test_all_five_bosses_xp_and_tiamat_iconic_drops(self):
        built_all = BL.build_all_lairs()
        expected = {
            "lair_iron_warden": ("iron_warden_vaelor", 50000),
            "lair_whispering_ossuary": ("arch_lich_malakor", 250000),
            "lair_molten_forge": ("ignis_world_forger", 1500000),
            "lair_astral_spire": ("xylaroth_sovereign", 6000000),
            "lair_tiamat_sanctum": ("tiamat_wyrm_queen", 20000000),
        }
        for lid, (boss_id, xp) in expected.items():
            sanctum = built_all[lid]["rooms"][BL.LAIRS[lid]["sanctum_room_id"]]
            bosses = [o for o in sanctum.contents if getattr(o.db, "lair_mob_id", None) == boss_id]
            self.assertEqual(len(bosses), 1, f"Expected 1 {boss_id} in {lid}")
            self.assertEqual(int(bosses[0].db.xp_reward), xp)
            self.assertTrue(bool(bosses[0].db.fixed_custom_stats))

        # Verify Tiamat drops Leggings of Tiamat, Crown of Five Breaths, Scaleplate of the Wyrm Queen
        t_sanctum = built_all["lair_tiamat_sanctum"]["rooms"]["ts_tiamat_sanctum"]
        tiamat = [o for o in t_sanctum.contents if getattr(o.db, "lair_mob_id", None) == "tiamat_wyrm_queen"][0]
        drops = BL.drop_boss_loot(tiamat, t_sanctum, guaranteed_all=False, rng=_DeterministicRng())
        drop_keys = {d.key for d in drops}
        self.assertIn("Leggings of Tiamat", drop_keys)
        self.assertIn("Crown of Five Breaths", drop_keys)
        self.assertIn("Scaleplate of the Wyrm Queen", drop_keys)

    def test_raid_telegraph_abjurer_ward_and_position_1_tank_targeting(self):
        built = BL.build_lair("lair_iron_warden")
        sanctum = built["rooms"]["iw_vaelor_vault"]
        boss = [o for o in sanctum.contents if getattr(o.db, "lair_mob_id", None) == "iron_warden_vaelor"][0]

        # Leader is index 0 with pos 2; real Tank is index 1 with pos 1!
        leader = _make_party_member("LeaderBard", 2, hp=1000, location=sanctum)
        tank = _make_party_member("PosOneTank", 1, hp=1500, location=sanctum)
        abjurer = _make_party_member("Abjurer", 3, hp=900, location=sanctum)
        party = [leader, tank, abjurer]

        self.assertEqual(RM.get_tank(party), tank)

        enc = RM.RaidEncounter(boss, party, room=sanctum, rng=_DeterministicRng())
        # Round 1: starts telegraph & fires Sundering Cleave on Position 1 tank
        r1 = enc.step_round()
        self.assertIsNotNone(r1["telegraph_started"])
        self.assertIsNotNone(r1["tank_buster"])
        self.assertEqual(r1["tank_buster"]["tank"], "PosOneTank")
        self.assertEqual(r1["tank_buster"]["sunder_stacks"], 1)

        # Apply Abjurer party AoE ward before Round 2 resolves the telegraph
        RM.apply_abjurer_ward(party, reduction=0.60, duration_rounds=4, caster=abjurer)
        r2 = enc.step_round()
        self.assertIsNotNone(r2["aoe_resolved"])
        for hit in r2["aoe_resolved"]["hits"]:
            self.assertAlmostEqual(hit["ward_reduction"], 0.60)
            self.assertLess(hit["damage"], hit["raw"])

    def test_malakor_adds_ignis_enrage_xylaroth_shift_and_tiamat_heads(self):
        # 1. Malakor: summons 2 skeleton adds at <= 60% HP
        b2 = BL.build_lair("lair_whispering_ossuary")
        s2 = b2["rooms"]["wo_malakor_sanctum"]
        malakor = [o for o in s2.contents if getattr(o.db, "lair_mob_id", None) == "arch_lich_malakor"][0]
        p2 = [_make_party_member("P2Tank", 1, hp=2000, location=s2)]
        enc2 = RM.RaidEncounter(malakor, p2, room=s2, add_spawner=BL.spawn_lair_monster, rng=_DeterministicRng())
        malakor.db.hp = int(malakor.db.max_hp * 0.55)
        r_mal = enc2.step_round()
        self.assertTrue(any(ev["phase"] == "skeleton_adds_60" and ev["adds_spawned"] == 2 for ev in r_mal["phase_events"]))
        self.assertEqual(len(enc2.active_adds), 2)

        # 2. Ignis: molten floor DoT + enrage at <= 25% HP + cold vulnerability
        b3 = BL.build_lair("lair_molten_forge")
        s3 = b3["rooms"]["mf_ignis_anvil"]
        ignis = [o for o in s3.contents if getattr(o.db, "lair_mob_id", None) == "ignis_world_forger"][0]
        p3 = [_make_party_member("P3Tank", 1, hp=3000, location=s3)]
        enc3 = RM.RaidEncounter(ignis, p3, room=s3, rng=_DeterministicRng())
        ignis.db.hp = int(ignis.db.max_hp * 0.20)
        r_ign = enc3.step_round()
        self.assertIsNotNone(r_ign["dot_event"])
        self.assertAlmostEqual(enc3.enrage_mult, 1.45)
        fire_res = RM.calculate_player_spell_damage(100, "fire", ignis)
        cold_res = RM.calculate_player_spell_damage(100, "cold", ignis)
        self.assertEqual(fire_res["damage"], 0)
        self.assertGreater(cold_res["damage"], 100)

        # 3. Xylaroth: mana drain + shifting elemental vulnerability exposed by Witch probe + weaken stack
        b4 = BL.build_lair("lair_astral_spire")
        s4 = b4["rooms"]["as_xylaroth_crown"]
        xyl = [o for o in s4.contents if getattr(o.db, "lair_mob_id", None) == "xylaroth_sovereign"][0]
        tank4 = _make_party_member("P4Tank", 1, hp=4000, sp=0, location=s4)
        witch4 = _make_party_member("P4Witch", 2, hp=2500, sp=500, location=s4)
        abj4 = _make_party_member("P4Abjurer", 3, hp=2500, sp=500, location=s4)
        enc4 = RM.RaidEncounter(xyl, [tank4, witch4, abj4], room=s4, rng=_DeterministicRng())

        # Phase 1: vulnerable to fire
        probe1 = RM.probe_boss_vulnerability(witch4, xyl)
        self.assertEqual(probe1["vulnerabilities"], ["fire"])
        RM.apply_weaken(abj4, xyl, source="abjurer")
        RM.apply_weaken(witch4, xyl, source="witch")
        dmg_boosted = RM.calculate_player_spell_damage(100, "fire", xyl)
        self.assertGreater(dmg_boosted["damage"], 200)

        # Drop to 70% HP -> shifts to Phase 2 (vulnerable to cold, immune to fire) + drains caster SP
        xyl.db.hp = int(xyl.db.max_hp * 0.70)
        r_xyl = enc4.step_round()
        self.assertIsNotNone(r_xyl["drain_event"])
        self.assertLess(int(witch4.db.sp), 500)
        probe2 = RM.probe_boss_vulnerability(witch4, xyl)
        self.assertEqual(probe2["vulnerabilities"], ["cold"])
        self.assertIn("fire", probe2["immunities"])

        # 4. Tiamat: 5-head chromatic rotation + whelp adds at 65% & 30% + Bard 5-8 min song
        b5 = BL.build_lair("lair_tiamat_sanctum")
        s5 = b5["rooms"]["ts_tiamat_sanctum"]
        tiamat = [o for o in s5.contents if getattr(o.db, "lair_mob_id", None) == "tiamat_wyrm_queen"][0]
        p5 = [
            _make_party_member("T5Tank", 1, hp=6000, sp=100, location=s5),
            _make_party_member("T5Bard", 2, hp=4000, sp=600, location=s5),
            _make_party_member("T5Witch", 3, hp=3500, sp=700, location=s5),
        ]
        song = RM.apply_bard_song(p5, "war_hymn", {"damage_pct": 0.15}, duration_seconds=420, now=1000.0)
        self.assertEqual(song["duration_seconds"], 420)
        self.assertAlmostEqual(RM.get_active_bard_bonuses(p5[0], now=1200.0)["damage_pct"], 0.15)

        enc5 = RM.RaidEncounter(tiamat, p5, room=s5, add_spawner=BL.spawn_lair_monster, rng=_DeterministicRng())
        r_t1 = enc5.step_round()
        self.assertEqual(r_t1["telegraph_started"]["head"], "Red")
        tiamat.db.hp = int(tiamat.db.max_hp * 0.60)
        r_t2 = enc5.step_round()
        self.assertEqual(r_t2["aoe_resolved"]["head"], "Red")
        self.assertEqual(len(enc5.active_adds), 3)
        # Advance to next telegraph (Blue head)
        enc5.step_round()
        r_t4 = enc5.step_round()
        self.assertEqual(r_t4["telegraph_started"]["head"], "Blue")
        self.assertEqual(RM.probe_boss_vulnerability(p5[2], tiamat)["active_head"], "Blue")
