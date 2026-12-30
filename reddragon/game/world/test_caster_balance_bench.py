import random
from unittest import mock
from world import combat, guild_menu as GM, guilds as G, prestige as P, spell_chant as SC, spells as S, stat_engine, celestial
from world import test_all_guilds_kit as kit
from commands import prestige as cmd_prestige

GROUPS = {
    "fighter": ["Ironbound", "Ashen Fist", "Shapeshifter", "Nightblade"],
    "hybrid": ["Sylvan Warden", "Paladin", "Gilded Troupe"],
    "caster": ["Stormbinder", "Grovekeeper", "Arcane Evoker", "Cosmologist", "Aegisweaver",
                "Dawnweaver", "Ossuary", "Inquisitor of Dusk", "Coven of Mind"],
}
AREAS = (("farm", 12, 112), ("swamp", 18, 420))


def castable(ab):
    if ab in celestial.PHASE_GATES:
        return bool(celestial.gate_check(ab)[0])
    return True


class CasterBalanceBench(kit.TestAllGuildsKit):
    def setup_guild(self, guild, lvl, qc):
        for st in list(SC.ACTIVE.values()):
            SC._clear(st)
        c = self.char
        c.db.char_class = guild
        c.db.main_guilds = [guild]
        c.db.main_guild_levels = {guild: lvl}
        c.db.guild_level = lvl
        c.db.level = lvl
        c.db.race = "Human"
        c.db.max_sp = None
        c.db.posture = "standing"
        combat.ensure_player_stats(c)
        S.ensure_sp(c)
        c.db.hp = c.db.max_hp
        c.db.sp = c.db.max_sp
        unlocked = [ab for ab, req in GM.guild_abilities(guild) if req <= lvl]
        GM.mark_learned(c, guild, unlocked)
        for ab in unlocked:
            GM.set_mastery(c, ab, 75)
        GM.set_mastery(c, "quick chant", qc)
        cands = [ab for ab in unlocked if G.ALL_ABILITIES[ab]["kind"] == "spell"
                 and G.ALL_ABILITIES[ab].get("style") in ("attack", "drain") and castable(ab)]
        # Best nuke: highest average base damage (Stormbinder's cheap shocking grasp
        # is unlocked after lightning bolt, so "last unlocked" picks badly).
        spell = max(cands, key=lambda ab: (S.SPELLS[ab]["low"] + S.SPELLS[ab]["high"], S.SPELLS[ab]["cost"])) if cands else None
        strike = next((ab for ab in reversed(unlocked) if G.ALL_ABILITIES[ab]["kind"] == "skill"
                       and G.ALL_ABILITIES[ab].get("style") == "strike"), None)
        aoe = next((ab for ab in reversed(unlocked) if G.ALL_ABILITIES[ab]["kind"] == "spell"
                    and G.ALL_ABILITIES[ab].get("style") == "aoe" and castable(ab)), None)
        return spell, strike, aoe

    def fight(self, mob, spell, strike):
        c = self.char
        rounds = 0
        casts = 0
        hits = []
        oom = False
        while int(mob.db.hp or 0) > 0 and rounds < 80:
            rounds += 1
            before = int(mob.db.hp or 0)
            st = SC.before_combat_round(c)
            if st is not None:
                SC.after_combat_round(c, st)
            elif spell and int(c.db.sp or 0) >= P.spell_cost(c, spell, S.SPELLS[spell]["cost"]):
                sp0 = int(c.db.sp)
                S.cast(c, "%s %s" % (spell, mob.key))
                if int(c.db.sp) < sp0 or SC.pending(c) is not None:
                    casts += 1
                st2 = SC.before_combat_round(c)
                if st2 is not None:
                    SC.after_combat_round(c, st2)
            elif spell and not strike:
                oom = True
                break
            elif strike:
                m = P.mastery(c, strike)
                bp = float(G.ALL_ABILITIES[strike].get("power", 1.5))
                cmd_prestige._special_strike(c, mob, strike, bp + 1.0 * m / 100.0, 0.12 + 0.18 * m / 100.0, False)
            dealt = max(0, before - int(mob.db.hp or 0))
            if dealt:
                hits.append(dealt)
        return rounds, casts, hits, oom, int(mob.db.hp or 0) <= 0

    def regen_seconds(self, posture):
        c = self.char
        c.db.posture = posture
        c.db.sp = 0
        c.ndb.last_combat_time = None
        t = 1000000.0
        secs = 0
        while int(c.db.sp) < int(c.db.max_sp) and secs < 3000:
            secs += 25
            S.regen_sp_one(c, now=t + secs)
        c.db.posture = "standing"
        return secs

    def test_bench(self):
        random.seed(11)
        for label, lvl, hp in AREAS:
            for group, guilds in GROUPS.items():
                for guild in guilds:
                    for qc in ((0, 100) if group != "fighter" else (0,)):
                        spell, strike, aoe = self.setup_guild(guild, lvl, qc)
                        c = self.char
                        pool = int(c.db.max_sp)
                        kills = 0
                        rounds_total = 0
                        casts_total = 0
                        sp_total = 0
                        all_hits = []
                        first = None
                        while kills < 30:
                            if spell and int(c.db.sp) < P.spell_cost(c, spell, S.SPELLS[spell]["cost"]):
                                break
                            mob = self._fresh_mob("bench_mob", hp=hp, level=lvl)
                            sp0 = int(c.db.sp)
                            r, casts, hits, oom, won = self.fight(mob, spell, strike)
                            try:
                                if mob.pk:
                                    mob.delete()
                            except Exception:
                                pass
                            combat.stop_combat(c)
                            if not won:
                                break
                            kills += 1
                            rounds_total += r
                            casts_total += casts
                            sp_total += sp0 - int(c.db.sp)
                            all_hits += hits
                            if first is None:
                                first = (r, casts, max(hits or [0]), sp0 - int(c.db.sp))
                            if not spell:
                                if kills >= 3:
                                    break
                        avg_rounds = rounds_total / max(1, kills if spell else 3)
                        rest = self.regen_seconds("resting") if spell else 0
                        stand = self.regen_seconds("standing") if spell else 0
                        # sustained kills per minute: kill time plus rest to refill after OOM
                        kill_secs = avg_rounds * combat.ROUND_SECONDS
                        if spell and kills:
                            cycle = kills * kill_secs + rest
                            kpm = 60.0 * kills / cycle
                            kpm_stand = 60.0 * kills / (kills * kill_secs + stand)
                        else:
                            kpm = 60.0 / kill_secs
                            kpm_stand = kpm
                        aoe_avg = 0
                        if aoe:
                            spec = S.SPELLS[aoe]
                            aoe_avg = sum(S._scaled(c, S._spell_damage(c, spec["low"], spec["high"]), aoe) for _ in range(100)) / 100.0
                        st_avg = sum(all_hits) / max(1, len(all_hits))
                        print("BENCH2 %-7s %-18s %-5s qc=%-3d kit=%-18s first_rds=%s casts=%s max=%s sp1=%s | avg_rds=%.1f avg_hit=%.0f aoe_avg=%.0f sp/kill=%.1f pool=%d kills_oom=%s rest=%ss stand=%ss kpm_rest=%.1f kpm_stand=%.1f" % (
                            group, guild, label, qc, spell or strike, first[0] if first else "-", first[1] if first else "-",
                            first[2] if first else "-", first[3] if first else "-", avg_rounds, st_avg, aoe_avg,
                            sp_total / max(1, kills), pool, kills if spell else "-", rest, stand, kpm, kpm_stand))


class CasterBalanceRules(kit.TestAllGuildsKit):
    setup_guild = CasterBalanceBench.setup_guild
    regen_seconds = CasterBalanceBench.regen_seconds
    def test_spell_cap_lifted_and_aoe_lower_than_single_target(self):
        c = self.char
        self.setup_guild("Arcane Evoker", 12, 0)
        single = S._scaled(c, 60, "magic blast")
        self.assertGreater(single, int(round(guild_spike_crit(12) * 1.65)))
        self.setup_guild("Arcane Evoker", 18, 0)
        random.seed(5)
        st = [S._scaled(c, S._spell_damage(c, 17, 25), "concussive force") for _ in range(200)]
        random.seed(5)
        ao = [S._scaled(c, S._spell_damage(c, 17, 25), "dissolving spray") for _ in range(200)]
        self.assertLess(sum(ao), sum(st) * 0.8)

    def test_rest_and_meditate_regen_faster_than_standing(self):
        c = self.char
        self.setup_guild("Arcane Evoker", 12, 0)
        stand = self.regen_seconds("standing")
        rest = self.regen_seconds("resting")
        med = self.regen_seconds("meditating")
        self.assertEqual(rest, med)
        self.assertLess(rest, stand)
        self.assertGreaterEqual(rest, 50)
        self.assertLessEqual(rest, 100)
        self.assertGreaterEqual(stand, 150)

    def test_no_sp_regen_in_combat_and_meditate_command(self):
        from commands.campfire import CmdMeditate

        c = self.char
        self.setup_guild("Arcane Evoker", 12, 0)
        cmd = CmdMeditate()
        cmd.caller = c
        cmd.func()
        self.assertEqual(c.db.posture, "meditating")
        mob = self._fresh_mob("regen_mob", hp=5000, level=12)
        combat.start_combat(c, mob, announce=False)
        self.assertEqual(c.db.posture, "standing")
        c.db.sp = 0
        self.assertEqual(S.regen_sp_one(c, now=10**9), 0)
        combat.stop_combat(c)

    def test_offensive_costs_rise_and_heals_unchanged(self):
        c = self.char
        c.db.level = 12
        c.db.mastery = {}
        self.assertGreater(P.spell_cost(c, "magic blast", 10), 10)
        self.assertEqual(P.spell_cost(c, "minor heal", 6), 6)

    def test_deep_pool_from_level_13(self):
        self.assertEqual(S.max_sp_for_level(12), 106)
        self.assertEqual(S.max_sp_for_level(18), 190)


def guild_spike_crit(lvl):
    from world import guild_spike

    return guild_spike.crit_cap(lvl)
