"""
Tests for HOLM Optimal-Party Boss Raid Simulator and party_buffs integration
wiring in raid_mechanics.py and spells.py.
"""

from __future__ import annotations

import random

from evennia.utils.create import create_object
from evennia.utils.search import search_object
from evennia.utils.test_resources import EvenniaTest

from world import boss_lairs, party_buffs, party_system, raid_mechanics, raid_party_sim, spells


class TestRaidPartyIntegrationAndSim(EvenniaTest):
    """Verify party_buffs <-> raid_mechanics/spells wiring and 5-boss simulations."""

    def test_raid_aoe_routes_through_party_buffs_ward(self):
        room = create_object("typeclasses.rooms.Room", key="playbot_raid_test_ward_room")
        boss = boss_lairs.spawn_lair_monster("iron_warden_vaelor", room)
        abj = create_object("typeclasses.characters.Character", key="playbot_raid_test_abj", location=room)
        tank = create_object("typeclasses.characters.Character", key="playbot_raid_test_tank", location=room)
        try:
            for ch in (abj, tank):
                ch.db.level = 20
                ch.db.max_hp = 500
                ch.db.hp = 500
                ch.db.max_sp = 200
                ch.db.sp = 200
            abj.db.main_guilds = ["Aegisweaver"]
            abj.db.mastery = {"party ward": 100}

            party_system.create_party(abj)
            party_system.invite(abj, tank)
            party_system.join_party(tank, abj.key)
            party_system.set_position(abj, tank, 1)

            # Position 1 tank must be returned even though abj is party leader
            self.assertEqual(raid_mechanics.get_tank([abj, tank]), tank)

            ok, _ = party_buffs.cast_party_ward(abj)
            self.assertTrue(ok)
            self.assertAlmostEqual(party_buffs.ward_reduction(tank), 0.75, places=2)
            self.assertAlmostEqual(raid_mechanics.get_aoe_ward_reduction(tank), 0.75, places=2)

            enc = raid_mechanics.RaidEncounter(boss, [abj, tank], room=room, rng=random.Random(7))
            # Step round 1 starts telegraph, round 2 resolves it
            ev1 = enc.step_round()
            self.assertIsNotNone(ev1["telegraph_started"])
            ev2 = enc.step_round()
            self.assertIsNotNone(ev2["aoe_resolved"])
            for hit in ev2["aoe_resolved"]["hits"]:
                self.assertAlmostEqual(hit["ward_reduction"], 0.75, places=2)
                self.assertGreater(hit["mitigated"], 0)
                self.assertLess(hit["damage"], hit["raw"])
        finally:
            for o in (boss, abj, tank, room):
                if o and o.pk:
                    o.delete()

    def test_spells_wire_blades_and_weaken_resistance_mult(self):
        room = create_object("typeclasses.rooms.Room", key="playbot_raid_test_spell_room")
        bard = create_object("typeclasses.characters.Character", key="playbot_raid_test_bard", location=room)
        caster = create_object("typeclasses.characters.Character", key="playbot_raid_test_caster", location=room)
        abj = create_object("typeclasses.characters.Character", key="playbot_raid_test_abj2", location=room)
        witch = create_object("typeclasses.characters.Character", key="playbot_raid_test_witch2", location=room)
        mob = boss_lairs.spawn_lair_monster("iron_warden_vaelor", room)
        try:
            for ch in (bard, caster, abj, witch):
                ch.db.level = 20
                ch.db.max_hp = 400
                ch.db.hp = 400
                ch.db.max_sp = 200
                ch.db.sp = 200
            bard.db.main_guilds = ["Gilded Troupe"]
            bard.db.mastery = {"song of blades": 100}
            caster.db.main_guilds = ["Arcane Evoker"]
            abj.db.main_guilds = ["Aegisweaver"]
            abj.db.mastery = {"weaken": 100}
            witch.db.main_guilds = ["Coven of Mind"]
            witch.db.mastery = {"weaken": 100}

            party_system.create_party(bard)
            for m in (caster, abj, witch):
                party_system.invite(bard, m)
                party_system.join_party(m, bard.key)

            # Pick any registered offensive attack spell
            atk_key = next(k for k, sp in spells.SPELLS.items() if sp.get("kind") == "attack")
            base_scaled = spells._scaled(caster, 100, atk_key)

            ok_s, _ = party_buffs.sing(bard, "blades")
            self.assertTrue(ok_s)
            buffed_scaled = spells._scaled(caster, 100, atk_key)
            self.assertGreater(buffed_scaled, base_scaled)

            # Stacked weaken lowers resistance_mult and softens magic resist in spells._hit
            mob.db.area_magic_resist = 0.40
            hp_before_unweak = int(mob.db.hp)
            spells._hit(caster, mob, 100, atk_key)
            dmg_unweak = hp_before_unweak - int(mob.db.hp)

            party_buffs.weaken(abj, mob.key)
            party_buffs.weaken(witch, mob.key)
            self.assertLess(party_buffs.resistance_mult(mob), 0.75)

            mob.db.hp = hp_before_unweak
            spells._hit(caster, mob, 100, atk_key)
            dmg_weak = hp_before_unweak - int(mob.db.hp)
            self.assertGreaterEqual(dmg_weak, dmg_unweak)
        finally:
            for o in (mob, bard, caster, abj, witch, room):
                if o and o.pk:
                    o.delete()

    def test_all_five_boss_optimal_vs_naive_benchmarks(self):
        rows = raid_party_sim.run_all_boss_benchmarks(seed=42)
        self.assertEqual(len(rows), 5)

        for r in rows:
            opt = r["optimal"]
            naive = r["naive"]
            # Optimal coordinated party must clear every boss cleanly
            self.assertEqual(opt["outcome"], "WIN", f"Optimal party failed on {r['boss_name']}")
            self.assertEqual(opt["party_deaths"], 0, f"Optimal party had deaths on {r['boss_name']}")
            self.assertGreaterEqual(opt["aoe_mitigation_pct"], 65.0)
            self.assertGreaterEqual(opt["song_uptime_pct"], 95.0)
            self.assertGreaterEqual(opt["weaken_uptime_pct"], 80.0)
            self.assertLessEqual(opt["weaken_uptime_pct"], 100.0)
            self.assertGreater(r["dps_gain_pct"], 100.0)

            if r["tier"] == 1:
                # Tier 1 naive party struggles hard (3x+ slower than optimal)
                self.assertGreaterEqual(naive["rounds"], opt["rounds"] * 3)
            else:
                # Tiers 2 to 5 naive parties must wipe
                self.assertEqual(naive["outcome"], "WIPE", f"Naive party unexpectedly beat {r['boss_name']}")

        # Verify Witch re-probing across phase shifts & Tiamat's 5 chromatic heads
        xyl = next(r for r in rows if r["boss_mob_id"] == "xylaroth_sovereign")
        tia = next(r for r in rows if r["boss_mob_id"] == "tiamat_wyrm_queen")
        self.assertGreaterEqual(xyl["optimal"]["probe_casts"], 3)
        self.assertGreaterEqual(tia["optimal"]["probe_casts"], 4)
        self.assertEqual(tia["optimal"]["adds_killed"], 6)

        # Verify zero leftover playbot_raid_ objects
        leftovers = [o for o in search_object("playbot_raid_") if o.key.startswith("playbot_raid_")]
        self.assertEqual(leftovers, [])

    def test_markdown_table_contains_no_em_or_en_dashes(self):
        rows = raid_party_sim.run_all_boss_benchmarks(seed=42)
        md = raid_party_sim.format_benchmark_markdown(rows)
        self.assertNotIn("\u2014", md)
        self.assertNotIn("\u2013", md)
        self.assertIn("Tiamat, Queen of Chromatic Chaos", md)
