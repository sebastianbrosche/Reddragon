"""
Tests for HOLM Guild Balance Arena Gauntlet (world.benchmark_arena).

Verifies:
  - Linear corridor L1 to L25 with adjacent Safe Rest Rooms and clean teardown
  - Neutral-resistance benchmark monsters scaling cleanly from L1 to L500
  - Standard Human bot loadout (maxed skills, average weapon, zero armor)
  - All 16 main guilds run cleanly through the arena runner
  - Zero em dashes or en dashes in arena code and report

No em dashes or en dashes appear in this file.
"""

import os
from evennia.objects.models import ObjectDB
from evennia.utils.test_resources import EvenniaTest

from world import benchmark_arena as BA, guilds as G, prestige as P


class TestBenchmarkArena(EvenniaTest):
    def test_arena_corridor_and_rest_rooms(self):
        arena = BA.build_arena_corridor(max_level=25, prefix="TestArena")
        try:
            self.assertEqual(arena["max_level"], 25)
            self.assertEqual(len(arena["tiers"]), 25)
            self.assertEqual(len(arena["rest_rooms"]), 25)
            # Entry hall leads north to Tier 1
            entry_exits = {ex.key: ex.destination for ex in arena["entry"].exits}
            self.assertEqual(entry_exits.get("north"), arena["tiers"][1])
            for lvl in range(1, 26):
                t_room = arena["tiers"][lvl]
                r_room = arena["rest_rooms"][lvl]
                self.assertTrue(t_room.db.outdoors)
                self.assertEqual(t_room.db.area_favor, "neutral")
                self.assertTrue(r_room.db.safe_room)
                self.assertTrue(r_room.db.arena_rest_room)
                t_exits = {ex.key: ex.destination for ex in t_room.exits}
                r_exits = {ex.key: ex.destination for ex in r_room.exits}
                self.assertEqual(t_exits.get("east"), r_room)
                self.assertEqual(r_exits.get("west"), t_room)
                if lvl < 25:
                    self.assertEqual(t_exits.get("north"), arena["tiers"][lvl + 1])
                if lvl > 1:
                    self.assertEqual(t_exits.get("south"), arena["tiers"][lvl - 1])
        finally:
            BA.cleanup_arena(arena)

        # Verify teardown left no arena rooms
        leftover = ObjectDB.objects.filter(db_key__startswith="TestArena ")
        self.assertEqual(leftover.count(), 0)

    def test_arena_monster_stats_neutral_and_scales_to_500(self):
        levels = [1, 5, 10, 15, 20, 25, 50, 100, 500]
        prev_hp = 0
        prev_xp = 0
        for lvl in levels:
            st = BA.arena_monster_stats(lvl)
            self.assertEqual(st["level"], lvl)
            self.assertGreater(st["hp"], prev_hp)
            self.assertGreater(st["xp"], prev_xp)
            self.assertEqual(st["resistances"], {})
            self.assertEqual(st["vulnerabilities"], {})
            self.assertEqual(st["immunities"], [])
            self.assertEqual(st["magic_resist"], 0)
            self.assertEqual(st["armor"], 0)
            self.assertEqual(st["area_favor"], "neutral")
            prev_hp = st["hp"]
            prev_xp = st["xp"]

        arena = BA.build_arena_corridor(max_level=2, prefix="MobCheck")
        try:
            mob = BA.spawn_arena_monster(arena["tiers"][2], 2)
            self.assertEqual(mob.db.level, 2)
            self.assertEqual(mob.db.hp, BA.arena_monster_stats(2)["hp"])
            self.assertEqual(mob.db.resistances, {})
            self.assertTrue(mob.db.fixed_custom_stats)
            mob.delete()
        finally:
            BA.cleanup_arena(arena)

    def test_spawn_arena_bot_loadout(self):
        arena = BA.build_arena_corridor(max_level=1, prefix="BotCheck")
        try:
            bot = BA.spawn_arena_bot("Ironbound", 10, arena["entry"], race="Human")
            try:
                self.assertEqual(bot.key, "playbot_arena_ironbound")
                self.assertEqual(bot.db.race, "Human")
                self.assertEqual(bot.db.level, 10)
                self.assertEqual(bot.db.char_class, "Ironbound")
                wielded = [o for o in bot.contents if getattr(o.db, "wielded", False)]
                worn = [o for o in bot.contents if getattr(o.db, "worn_slot", None)]
                self.assertEqual(len(wielded), 1)
                self.assertEqual(len(worn), 0)
                self.assertEqual(wielded[0].db.damage_bonus, BA.average_weapon_bonus_for_level(10))
                self.assertGreaterEqual(P.mastery(bot, "cleave"), 100)
            finally:
                for it in list(bot.contents):
                    it.delete()
                bot.delete()
        finally:
            BA.cleanup_arena(arena)

    def test_human_all_16_guilds_smoke(self):
        rows = BA.run_race_benchmark(
            race="Human",
            guilds=G.PLAYABLE_GUILDS,
            checkpoints=(10,),
            max_tier=12,
            kills_per_tier=1,
            round_cap=30,
            max_bounces=3,
            seed=7,
            fast=True,
        )
        self.assertEqual(len(rows), 16)
        guilds_seen = {r["guild"] for r in rows}
        self.assertEqual(guilds_seen, set(G.PLAYABLE_GUILDS))
        for r in rows:
            self.assertEqual(r["race"], "Human")
            self.assertEqual(r["checkpoint"], 10)
            self.assertGreaterEqual(r["highest_tier_cleared"], 1)
            self.assertGreater(r["kills_per_minute"], 0.0)
            self.assertGreater(r["xp_per_minute"], 0.0)

        md = BA.format_checkpoint_table(rows, 10)
        self.assertIn("### Level 10 Checkpoint", md)
        self.assertIn("Dawnweaver", md)
        self.assertIn("Aegisweaver", md)

        # Ensure no leftover playbot_arena_ characters
        leftover_bots = ObjectDB.objects.filter(db_key__startswith="playbot_arena_")
        self.assertEqual(leftover_bots.count(), 0)

    def test_persistent_runner_still_completes(self):
        arena = BA.build_arena_corridor(max_level=1, prefix="PersistentCheck")
        try:
            row = BA.run_guild_checkpoint(arena, "Ironbound", 5, max_tier=1, kills_per_tier=1)
            self.assertEqual(row["highest_tier_cleared"], 1)
            self.assertEqual(row["total_kills"], 1)
            self.assertEqual(row["deaths"], 0)
        finally:
            BA.cleanup_arena(arena)

    def test_zero_em_or_en_dashes(self):
        paths = [
            "/workspace/reddragon/game/world/benchmark_arena.py",
            "/workspace/reddragon/game/world/test_benchmark_arena.py",
            "/workspace/reddragon/docs/arena_benchmark_human.md",
        ]
        for p in paths:
            if not os.path.exists(p):
                continue
            with open(p, encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("\u2014", text, f"Em dash found in {p}")
            self.assertNotIn("\u2013", text, f"En dash found in {p}")


    def test_fast_pool_resets_state_and_restores_hooks(self):
        from evennia.typeclasses.attributes import ModelAttributeBackend
        from world import combat

        original_death = combat.monster_died
        original_update = ModelAttributeBackend.do_update_attribute
        original_get = ModelAttributeBackend.get
        arena = BA.build_arena_corridor(max_level=3, prefix="FastCheck")
        pool = {}
        arena["_pool"] = pool
        try:
            with BA._arena_attribute_visibility():
                first = BA.spawn_arena_bot("Dawnweaver", 20, arena["entry"], pool=pool)
                self.assertIn("arrow of light", dict(first.db.mastery))
                first.db.hp = 1
                first.db.carryover_test = "old"
                second = BA.spawn_arena_bot("Ironbound", 5, arena["entry"], pool=pool)
                self.assertEqual(first.pk, second.pk)
                self.assertIsNone(second.db.carryover_test)
                self.assertFalse(second.attributes.has("carryover_test"))
                self.assertEqual(second.db.hp, second.db.max_hp)
                self.assertEqual(second.db.char_class, "Ironbound")
                self.assertNotIn("arrow of light", dict(second.db.mastery))
                second.db.carryover_test = "new"
                self.assertEqual(second.db.carryover_test, "new")

                row = BA.run_guild_checkpoint(
                    arena, "Ironbound", 5, max_tier=2, kills_per_tier=2, fast=True
                )
                self.assertEqual(row["highest_tier_cleared"], 2)
                self.assertEqual(row["total_kills"], 2)
                mob_pk = pool["mob"].pk
                row = BA.run_guild_checkpoint(
                    arena, "Arcane Evoker", 5, max_tier=2, kills_per_tier=1,
                    start_tier=2, fast=True,
                )
                self.assertEqual(row["total_kills"], 1)
                self.assertEqual(pool["mob"].pk, mob_pk)
            BA._delete_arena_pool(pool)
        finally:
            BA._delete_arena_pool(pool)
            BA.cleanup_arena(arena)
        self.assertIs(combat.monster_died, original_death)
        self.assertIs(ModelAttributeBackend.do_update_attribute, original_update)
        self.assertIs(ModelAttributeBackend.get, original_get)

    def test_arena_bot_uses_real_racial_baseline(self):
        from world import races
        arena = BA.build_arena_corridor(max_level=1, prefix="RaceCheck")
        try:
            troll = BA.spawn_arena_bot("Ironbound", 10, arena["entry"], race="Troll")
            spec = races.find_race("Troll")
            self.assertEqual(dict(troll.db.stats), dict(spec["stats"]))
            with self.assertRaises(ValueError):
                BA.spawn_arena_bot("Ironbound", 10, arena["entry"], race="not a race")
        finally:
            BA.cleanup_arena(arena)


    def test_pass2_rebalance_mechanics(self):
        from world import combat, monster_grading as MG, spells as S

        # 1. Monster hit caps stay gentle L1 to L10 and scale smoothly L11 to L74
        self.assertEqual(MG.monster_hit_cap(10), 12)
        self.assertEqual(MG.monster_hit_cap(15), 22)
        self.assertEqual(MG.monster_hit_cap(20), 34)
        self.assertEqual(MG.monster_hit_cap(30), 64)
        self.assertEqual(MG.monster_hit_cap(40), 102)
        self.assertIsNone(MG.monster_hit_cap(75))

        # 2. Default arena corridor is L40
        self.assertEqual(BA.DEFAULT_MAX_LEVEL, 40)

        # 3. Resting HP regen multiplier and pure fighter melee-kill second wind
        arena = BA.build_arena_corridor(max_level=1, prefix="RebalCheck")
        try:
            fighter = BA.spawn_arena_bot("Ironbound", 10, arena["entry"], race="Human")
            try:
                fighter.db.posture = "standing"
                self.assertEqual(combat.hp_posture_mult(fighter), 1.0)
                fighter.db.posture = "resting"
                self.assertEqual(combat.hp_posture_mult(fighter), combat.HP_REST_REGEN_MULT)
                fighter.db.hp = 50
                gained = combat.apply_fighter_kill_sustain(fighter, via_spell=False)
                self.assertGreater(gained, 0)
                self.assertEqual(combat.apply_fighter_kill_sustain(fighter, via_spell=True), 0)
            finally:
                fighter.delete()

            # 4. Base support offense flag
            dawn = BA.spawn_arena_bot("Dawnweaver", 10, arena["entry"], race="Human")
            evoker = BA.spawn_arena_bot("Arcane Evoker", 10, arena["entry"], race="Human")
            try:
                self.assertTrue(S.is_base_support_guild(dawn))
                self.assertFalse(S.is_base_support_guild(evoker))
            finally:
                dawn.delete()
                evoker.delete()
        finally:
            BA.cleanup_arena(arena)

    def test_optional_full_pass1_export(self):
        if os.environ.get("HOLM_RUN_ARENA_PASS1") != "1":
            return
        import json, sys, time
        cps = [int(x) for x in os.environ.get("HOLM_ARENA_CP", "5,10,15,20").split(",") if x.strip()]
        kpt = int(os.environ.get("HOLM_ARENA_KPT", "2"))
        t0 = time.time()
        guilds = list(G.PLAYABLE_GUILDS)
        shard = os.environ.get("HOLM_ARENA_SHARD")
        if shard:
            index, count = [int(x) for x in shard.split("/")]
            guilds = guilds[index::count]
        rows = BA.run_race_benchmark(
            race=os.environ.get("HOLM_ARENA_RACE", "Human"),
            guilds=guilds,
            checkpoints=cps,
            max_tier=int(os.environ.get("HOLM_ARENA_MAX_TIER", "40")),
            kills_per_tier=kpt,
            round_cap=35,
            max_bounces=5,
            seed=42,
            fast=True,
        )
        out_path = os.environ.get("HOLM_ARENA_OUT", "/tmp/arena_human_pass1.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=2)
        sys.stderr.write(f"PASS1 TOTAL: {len(rows)} rows in {time.time() - t0:.1f}s -> {out_path}\n")
        sys.stderr.flush()
        self.assertEqual(len(rows), len(guilds) * len(cps))

    def test_pass3_int_wis_scaling_elf_instant_and_effective_xp(self):
        from unittest.mock import patch
        from world import races, spell_chant as SC, spells as S, stat_engine as SE

        arena = BA.build_arena_corridor(max_level=3, prefix="Pass3Check")
        try:
            human = BA.spawn_arena_bot("Arcane Evoker", 20, arena["entry"], race="Human")
            troll = BA.spawn_arena_bot("Arcane Evoker", 20, arena["entry"], race="Troll")
            elf = BA.spawn_arena_bot("Grovekeeper", 20, arena["entry"], race="Elf")

            # Human 10/10 stays exact 1.00x baseline
            self.assertAlmostEqual(SE.spell_multiplier(human, "fire wave"), 1.00)
            self.assertAlmostEqual(SE.sp_pool_multiplier(human), 1.00)
            self.assertAlmostEqual(SE.sp_regen_multiplier(human), 1.00)
            self.assertEqual(int(human.db.max_sp), S.max_sp_for_level(20))

            # Troll 6/6 gets steep caster penalty
            self.assertAlmostEqual(SE.spell_multiplier(troll, "fire wave"), 0.72)
            self.assertAlmostEqual(SE.sp_pool_multiplier(troll), 0.68)
            self.assertAlmostEqual(SE.sp_regen_multiplier(troll), 0.66)
            self.assertLess(int(troll.db.max_sp), int(human.db.max_sp))
            self.assertLess(SE.sp_regen_amount(troll), SE.sp_regen_amount(human))

            # Elf (WIS 13, INT 10) gets WIS spell boost, larger SP pool, faster SP regen
            self.assertAlmostEqual(SE.spell_multiplier(elf, "hurl boulder"), 1.21)
            self.assertAlmostEqual(SE.spell_multiplier(elf, "fire wave"), 1.00)
            self.assertAlmostEqual(SE.sp_pool_multiplier(elf), 1.15)
            self.assertAlmostEqual(SE.sp_regen_multiplier(elf), 1.18)
            self.assertGreater(int(elf.db.max_sp), int(human.db.max_sp))
            self.assertGreater(SE.sp_regen_amount(elf), SE.sp_regen_amount(human))

            # Elf +5% innate instant-cast fires in spell_chant.start() even with 0 quick chant
            elf.db.mastery = {}
            fired = []
            with patch("world.spell_chant.random.random", return_value=0.01):
                ok = SC.start(elf, "hurl boulder", {"chant": "terra"}, lambda: fired.append("hit"))
            self.assertTrue(ok)
            self.assertEqual(fired, ["hit"])
            self.assertIsNone(SC.pending(elf))

            # Effective XP/min applies racial XP multiplier
            row = BA.run_guild_checkpoint(
                arena, "Grovekeeper", 5, race="Elf", max_tier=2, kills_per_tier=1, fast=True
            )
            self.assertAlmostEqual(row["race_exp_multiplier"], races.exp_multiplier(elf))
            self.assertAlmostEqual(
                row["effective_xp_per_minute"],
                round(row["xp_per_minute"] * row["race_exp_multiplier"], 1),
                places=1,
            )
            table = BA.format_checkpoint_table([row], 5)
            self.assertIn("Eff. XP/min", table)
        finally:
            BA.cleanup_arena(arena)
