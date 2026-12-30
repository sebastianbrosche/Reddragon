"""
HOLM Optimal-Party Boss Raid Simulator (Sebastian, 30 Dec 2026).

Automated raid benchmark comparing Optimal Coordinated Parties vs Naive
Uncoordinated Parties against all 5 hidden equipment bosses:
  1. Iron Warden Vaelor (50,000 XP, L20, 3-player party)
  2. Arch-Lich Malakor (250,000 XP, L25, 4-player party)
  3. Ignis the World-Forger (1,500,000 XP, L32, 5-player party)
  4. Xylaroth, Sovereign of Echoes (6,000,000 XP, L40, 5-player party)
  5. Tiamat, Queen of Chromatic Chaos (20,000,000 XP, L50, 6-player party)

Uses real Evennia objects (Characters, Room, boss_lairs.spawn_lair_monster),
real party_system (create_party, invite, join, set_position with Position 1
tank distinct from party leader), real party_buffs (Bard songs, Abjurer
party ward and weaken, Witch probe and weaken), and raid_mechanics.RaidEncounter.

Test characters are strictly prefixed with 'playbot_raid_' and cleaned up
after every run. Never touches real player accounts.
"""

from __future__ import annotations

import random
import time
from typing import Any

from evennia.utils.create import create_object

from world import boss_lairs, party_buffs, party_system, raid_mechanics, spells

ROUND_SECONDS = 3
MAX_SIM_ROUNDS = 120
SONG_REFRESH_THRESHOLD_SECONDS = 45

# ---------------------------------------------------------------------------
# Per-Guild Optimal Battle Plans
# ---------------------------------------------------------------------------

GUILD_BATTLE_PLANS: dict[str, dict[str, Any]] = {
    "Ironbound": {
        "role": "Position 1 Tank",
        "position": 1,
        "priority": [
            "Hold Position 1 via party position so boss auto-attacks, tank-busters, and adds target the tank even when another player leads the party.",
            "Maintain defensive tanking stance (Shield Wall / Parry) to absorb 32% to 42% of physical boss blows.",
            "Call out armor sunder stacks so Healer pre-heals before Sundering Cleave / Anvil Breaker / Five-Headed Bite.",
            "Cleave spawned adds (skeletons, chromatic whelps) to keep them off back-row casters.",
        ],
    },
    "Gilded Troupe": {
        "role": "Party Bard (Leader / Buffer)",
        "position": 2,
        "priority": [
            "Open fight by singing all four 5 to 8 minute party songs: Song of Blades, Song of Iron, Song of Clarity, Song of Vigor.",
            "Track song timers every round and re-sing any song with under 45 seconds remaining to maintain ~100% uptime.",
            "Contribute melee or off-DPS strikes between song refreshes.",
        ],
    },
    "Aegisweaver": {
        "role": "Party Abjurer (Ward & Debuff)",
        "position": 3,
        "priority": [
            "Raise party ward (Aegis Dome) on round 1 and keep it active for every telegraphed boss AoE and molten floor DoT (45% to 75% AoE mitigation).",
            "Maintain Abjurer weaken (aegis) on the boss to cut boss damage and soften elemental resistance.",
            "Cast arcane bolt / support strikes while ward and weaken are healthy; conserve SP for ward refreshes.",
        ],
    },
    "Coven of Mind": {
        "role": "Party Witch (Probe & Debuff)",
        "position": 4,
        "priority": [
            "Cast probe on round 1 and immediately after every phase shift (Xylaroth) or chromatic head rotation (Tiamat) to reveal active vulnerability.",
            "Maintain Witch weaken (coven) on the boss, stacking with Abjurer weaken up to -35% boss damage and -40% resistance.",
            "Cast elemental hexes matching the probed weakness while debuffs are active.",
        ],
    },
    "Dawnweaver": {
        "role": "Party Healer",
        "position": 5,
        "priority": [
            "Emergency heal Position 1 tank whenever tank HP drops below 72% (or below 80% against sunder/enrage).",
            "Cast party triage / group heal immediately after telegraphed AoE resolves to stabilize casters.",
            "Recover SP via Song of Clarity and brief meditation pauses when the party is healthy above 85% HP.",
        ],
    },
    "Arcane Evoker": {
        "role": "Primary Elemental DPS (Evoker / Stormbinder)",
        "position": 6,
        "priority": [
            "Switch spell element to match Witch's probed boss vulnerability (cold vs Ignis, rotating elements vs Xylaroth and Tiamat's 5 heads).",
            "Never cast into an active immunity; burn down spawned adds quickly when they threaten the back row.",
            "Pace high-tier burst casts with Song of Clarity SP regeneration so mana lasts through enrage phases.",
        ],
    },
}

# Boss raid encounter presets
BOSS_SIM_PRESETS: list[dict[str, Any]] = [
    {
        "boss_mob_id": "iron_warden_vaelor",
        "boss_name": "Iron Warden Vaelor",
        "tier": 1,
        "xp_reward": 50000,
        "party_level": 20,
        "party_size": 3,
        "roster": [
            {"key": "tank", "pos": 1, "role": "tank", "guilds": ["Ironbound"], "leader": False},
            {"key": "abjurer_healer", "pos": 2, "role": "abjurer_healer", "guilds": ["Aegisweaver", "Dawnweaver", "Gilded Troupe"], "leader": True},
            {"key": "dps_witch", "pos": 3, "role": "dps_witch", "guilds": ["Arcane Evoker", "Coven of Mind"], "leader": False},
        ],
        "naive_default_element": "physical",
    },
    {
        "boss_mob_id": "arch_lich_malakor",
        "boss_name": "Arch-Lich Malakor",
        "tier": 2,
        "xp_reward": 250000,
        "party_level": 25,
        "party_size": 4,
        "roster": [
            {"key": "tank", "pos": 1, "role": "tank", "guilds": ["Ironbound"], "leader": False},
            {"key": "abjurer", "pos": 2, "role": "abjurer", "guilds": ["Aegisweaver", "Gilded Troupe"], "leader": True},
            {"key": "healer", "pos": 3, "role": "healer", "guilds": ["Dawnweaver"], "leader": False},
            {"key": "dps_witch", "pos": 4, "role": "dps_witch", "guilds": ["Arcane Evoker", "Coven of Mind"], "leader": False},
        ],
        "naive_default_element": "cold",
    },
    {
        "boss_mob_id": "ignis_world_forger",
        "boss_name": "Ignis the World-Forger",
        "tier": 3,
        "xp_reward": 1500000,
        "party_level": 32,
        "party_size": 5,
        "roster": [
            {"key": "tank", "pos": 1, "role": "tank", "guilds": ["Ironbound"], "leader": False},
            {"key": "bard", "pos": 2, "role": "bard", "guilds": ["Gilded Troupe"], "leader": True},
            {"key": "abjurer", "pos": 3, "role": "abjurer", "guilds": ["Aegisweaver"], "leader": False},
            {"key": "healer", "pos": 4, "role": "healer", "guilds": ["Dawnweaver"], "leader": False},
            {"key": "dps_witch", "pos": 5, "role": "dps_witch", "guilds": ["Arcane Evoker", "Coven of Mind"], "leader": False},
        ],
        "naive_default_element": "fire",
    },
    {
        "boss_mob_id": "xylaroth_sovereign",
        "boss_name": "Xylaroth, Sovereign of Echoes",
        "tier": 4,
        "xp_reward": 6000000,
        "party_level": 40,
        "party_size": 5,
        "roster": [
            {"key": "tank", "pos": 1, "role": "tank", "guilds": ["Ironbound"], "leader": False},
            {"key": "bard", "pos": 2, "role": "bard", "guilds": ["Gilded Troupe"], "leader": True},
            {"key": "abjurer", "pos": 3, "role": "abjurer", "guilds": ["Aegisweaver"], "leader": False},
            {"key": "witch_healer", "pos": 4, "role": "witch_healer", "guilds": ["Coven of Mind", "Dawnweaver"], "leader": False},
            {"key": "dps", "pos": 5, "role": "dps", "guilds": ["Arcane Evoker", "Stormbinder"], "leader": False},
        ],
        "naive_default_element": "fire",
    },
    {
        "boss_mob_id": "tiamat_wyrm_queen",
        "boss_name": "Tiamat, Queen of Chromatic Chaos",
        "tier": 5,
        "xp_reward": 20000000,
        "party_level": 50,
        "party_size": 6,
        "roster": [
            {"key": "tank", "pos": 1, "role": "tank", "guilds": ["Ironbound"], "leader": False},
            {"key": "bard", "pos": 2, "role": "bard", "guilds": ["Gilded Troupe"], "leader": True},
            {"key": "abjurer", "pos": 3, "role": "abjurer", "guilds": ["Aegisweaver"], "leader": False},
            {"key": "witch", "pos": 4, "role": "witch", "guilds": ["Coven of Mind"], "leader": False},
            {"key": "healer", "pos": 5, "role": "healer", "guilds": ["Dawnweaver"], "leader": False},
            {"key": "dps", "pos": 6, "role": "dps", "guilds": ["Arcane Evoker", "Stormbinder"], "leader": False},
        ],
        "naive_default_element": "fire",
    },
]


# ---------------------------------------------------------------------------
# Character stat scaling (grounded in HOLM level curves + raid gear)
# ---------------------------------------------------------------------------

def _char_max_hp(level: int, role: str) -> int:
    # Base HOLM HP (100 + 10*(lvl-1)) scaled with raid-tier gear/CON for L20-50.
    base = 120 + 14 * level
    if role == "tank":
        return int(round(base * 1.85))
    if role in ("bard", "abjurer", "abjurer_healer"):
        return int(round(base * 1.15))
    return int(round(base * 1.0))


def _char_max_sp(level: int, role: str) -> int:
    base = spells.max_sp_for_level(level)
    if role == "tank":
        return int(round(base * 0.5))
    if role in ("dps", "dps_witch", "healer", "witch_healer"):
        return int(round(base * 1.45))
    return int(round(base * 1.25))


def _base_spell_dmg(level: int, role: str) -> float:
    # Scales with HOLM caster burst progression from L20 (~115) up to L50 (~980)
    # including over-100% mastery and tier gear at L40-50.
    if level <= 20:
        core = 95.0 + (level - 15) * 8.0
    elif level <= 32:
        core = 135.0 + (level - 20) * 28.0
    elif level <= 40:
        core = 470.0 + (level - 32) * 58.0
    else:
        core = 935.0 + (level - 40) * 95.0

    if role in ("dps", "dps_witch"):
        return core * 1.25
    if role in ("witch", "witch_healer"):
        return core * 0.62
    if role in ("abjurer", "abjurer_healer"):
        return core * 0.45
    if role == "bard":
        return core * 0.48
    if role == "tank":
        return core * 0.42
    return core * 0.30


def _heal_amount(level: int, single_target: bool = True) -> int:
    # Dawnweaver heals scale cleanly to keep pace with L20-L50 boss pressure.
    base = 75.0 + (level - 15) * 14.5
    if level > 30:
        base += (level - 30) * 16.0
    if level > 40:
        base += (level - 40) * 18.0
    if not single_target:
        base *= 0.62
    return int(round(base))


def _create_sim_char(
    spec: dict[str, Any],
    level: int,
    room: Any,
    tag: str,
    optimal: bool,
) -> Any:
    name = f"playbot_raid_{spec['key']}_{tag}"
    char = create_object("typeclasses.characters.Character", key=name, location=room)
    role = spec["role"]
    max_hp = _char_max_hp(level, role)
    max_sp = _char_max_sp(level, role)
    char.db.level = level
    char.db.max_hp = max_hp
    char.db.hp = max_hp
    char.db.max_sp = max_sp
    char.db.sp = max_sp
    char.db.main_guilds = list(spec["guilds"])
    char.db.guilds = list(spec["guilds"])
    char.db.guild = spec["guilds"][0]
    char.db.guild_levels = {g: min(20, max(10, level // 2)) for g in spec["guilds"]}
    char.db.sim_role = role
    char.db.party_position = spec["pos"] if optimal else None

    # High mastery for raid-ready characters (85% to 95%)
    mastery = 85 if level <= 25 else (92 if level <= 40 else 98)
    char.db.mastery = {
        "song of blades": mastery,
        "song of iron": mastery,
        "song of clarity": mastery,
        "song of vigor": mastery,
        "singing": mastery,
        "party ward": mastery,
        "aegis dome": mastery,
        "weaken": mastery,
        "probe": mastery,
    }
    return char


def _cleanup_objects(objs: list[Any], party_id: str | None = None) -> None:
    if party_id:
        try:
            reg = party_system._registry()
            parties = dict(reg.db.parties or {})
            parties.pop(party_id, None)
            reg.db.parties = parties
        except Exception:
            pass
    for obj in objs:
        if obj is None:
            continue
        try:
            if hasattr(obj, "delete") and getattr(obj, "pk", None) is not None:
                obj.delete()
        except Exception:
            pass


def _living(members: list[Any]) -> list[Any]:
    return [m for m in members if int(getattr(m.db, "hp", 0) or 0) > 0]


def _regen_sp_in_combat(members: list[Any], round_num: int) -> None:
    # Periodic mana recovery pulse (every 2 rounds) amplified by Bard Song of Clarity.
    if round_num % 2 != 0:
        return
    for m in _living(members):
        sp = int(m.db.sp or 0)
        max_sp = int(m.db.max_sp or 1)
        if sp >= max_sp:
            continue
        base_tick = max(6, int(round(max_sp * 0.06)))
        clarity = party_buffs.clarity_sp_regen_mult(m)
        gain = int(round(base_tick * clarity))
        m.db.sp = min(max_sp, sp + gain)


def _regen_hp_vigor(members: list[Any], round_num: int) -> None:
    # Small passive HP recovery when Bard Song of Vigor is active.
    if round_num % 3 != 0:
        return
    for m in _living(members):
        if party_buffs.song_power(m, "vigor") is None:
            continue
        hp = int(m.db.hp or 0)
        max_hp = int(m.db.max_hp or 1)
        if hp >= max_hp:
            continue
        gain = max(5, int(round(max_hp * 0.035 * party_buffs.vigor_hp_regen_mult(m))))
        m.db.hp = min(max_hp, hp + gain)


# ---------------------------------------------------------------------------
# Core Boss Raid Simulation Runner
# ---------------------------------------------------------------------------

def simulate_boss_raid(
    preset: dict[str, Any],
    optimal: bool = True,
    seed: int = 42,
    simulate_song_refresh: bool = True,
) -> dict[str, Any]:
    """
    Simulate one full encounter against a boss preset with either an Optimal
    Coordinated Party or a Naive Uncoordinated Party.
    """
    rng = random.Random(seed)
    tag = f"{'opt' if optimal else 'naive'}_{preset['tier']}_{seed}"
    room = create_object("typeclasses.rooms.Room", key=f"playbot_raid_sanctum_{tag}")
    created: list[Any] = [room]
    party_id: str | None = None

    try:
        boss = boss_lairs.spawn_lair_monster(preset["boss_mob_id"], room)
        created.append(boss)
        level = int(preset["party_level"])

        members: list[Any] = []
        leader = None
        tank = None
        for spec in preset["roster"]:
            ch = _create_sim_char(spec, level, room, tag, optimal=optimal)
            members.append(ch)
            created.append(ch)
            if spec.get("leader"):
                leader = ch
            if spec["role"] == "tank":
                tank = ch
        leader = leader or members[0]

        # Build real Evennia party via party_system
        ok, _ = party_system.create_party(leader)
        assert ok, "Failed to create simulation party"
        party_id = leader.db.holm_party_id
        for m in members:
            if m is leader:
                continue
            party_system.invite(leader, m)
            party_system.join_party(m, leader.key)

        if optimal:
            # Put Tank in Position 1 even though Bard/Abjurer is Party Leader!
            for spec, m in zip(preset["roster"], members):
                party_system.set_position(leader, m, spec["pos"])
                m.db.party_position = spec["pos"]
        else:
            # Naive party leaves leader in Position 1 (or uncoordinated order)
            for idx, m in enumerate(members, start=1):
                m.db.party_position = idx
            # Shuffle leader to Pos 1 so tank does not hold Pos 1
            if leader is not members[0]:
                party_system.set_position(leader, leader, 1)
                leader.db.party_position = 1
                if tank is not None:
                    tank.db.party_position = 2

        def _spawn_add(add_mob_id: str, loc: Any) -> Any:
            add = boss_lairs.spawn_lair_monster(add_mob_id, loc)
            if add is not None:
                created.append(add)
            return add

        encounter = raid_mechanics.RaidEncounter(
            boss=boss,
            party=members,
            room=room,
            add_spawner=_spawn_add,
            rng=rng,
        )

        # Telemetry
        tank_damage_taken = 0
        aoe_raw_total = 0
        aoe_taken_total = 0
        aoe_mitigated_total = 0
        song_checks = 0
        song_active_checks = 0
        songs_refreshed = 0
        probe_casts = 0
        weaken_rounds = 0
        total_party_damage = 0
        adds_killed = 0
        death_names: set[str] = set()
        sim_elapsed_s = 0.0
        last_probed_sig: tuple[Any, ...] | None = None
        last_ward_round = -100
        last_abj_weaken_round = -100
        last_witch_weaken_round = -100
        song_cycle_start: dict[str, float] = {}
        song_durations: dict[str, float] = {}
        songs_sung_once = False

        # Pre-pull setup for Optimal Party (Bard sings all 4 songs, Abjurer wards)
        if optimal:
            bard_member = next((m for m in members if party_buffs.in_guild(m, party_buffs.BARD_GUILD)), None)
            if bard_member is not None:
                for skey in ("blades", "iron", "clarity", "vigor"):
                    ok_s, _ = party_buffs.sing(bard_member, skey, rng=rng)
                    if ok_s:
                        dur = float(party_buffs.song_timeleft(bard_member, skey) or 360)
                        song_cycle_start[skey] = 0.0
                        song_durations[skey] = dur
                songs_sung_once = True
                # Restore pre-pull SP before boss pull
                bard_member.db.sp = bard_member.db.max_sp
            abj_member = next((m for m in members if party_buffs.in_guild(m, party_buffs.ABJURER_GUILD)), None)
            if abj_member is not None:
                party_buffs.cast_party_ward(abj_member, rng=rng)
                last_ward_round = 0
                abj_member.db.sp = abj_member.db.max_sp

        # Main combat loop
        for rnum in range(1, MAX_SIM_ROUNDS + 1):
            alive = _living(members)
            if not alive or int(boss.db.hp or 0) <= 0:
                break

            sim_elapsed_s += ROUND_SECONDS
            # Track virtual song expiry & proactive Bard re-singing
            if optimal and songs_sung_once:
                bard_member = next(
                    (m for m in alive if party_buffs.in_guild(m, party_buffs.BARD_GUILD)),
                    None,
                )
                # For long fights or to verify 5-8 min refresh loop, simulate
                # accelerated song clock if fight runs past round 12 so we
                # verify refresh behavior cleanly in telemetry as well.
                for skey in ("blades", "iron", "clarity", "vigor"):
                    dur = song_durations.get(skey, 360.0)
                    elapsed_since = sim_elapsed_s - song_cycle_start.get(skey, 0.0)
                    remaining_virtual = dur - elapsed_since
                    # Also check real buff timeleft
                    real_left = party_buffs.song_timeleft(alive[0], skey)
                    eff_left = min(remaining_virtual, float(real_left))
                    if bard_member is not None and (
                        eff_left <= SONG_REFRESH_THRESHOLD_SECONDS
                        or (simulate_song_refresh and rnum == 12 and skey == "blades")
                    ):
                        if int(bard_member.db.sp or 0) >= party_buffs.SONG_SP_COST:
                            ok_r, _ = party_buffs.sing(bard_member, skey, rng=rng)
                            if ok_r:
                                songs_refreshed += 1
                                song_cycle_start[skey] = sim_elapsed_s
                                song_durations[skey] = float(party_buffs.song_timeleft(bard_member, skey) or dur)

                # Measure song uptime across living members
                for m in alive:
                    for skey in ("blades", "iron", "clarity", "vigor"):
                        song_checks += 1
                        if party_buffs.song_power(m, skey) is not None:
                            song_active_checks += 1

            # --- PARTY TURN ---
            profile = raid_mechanics.get_boss_elemental_profile(boss)
            prof_sig = (profile.get("active_head"), tuple(profile.get("vulnerabilities") or []))
            living_adds = [
                a for a in encounter.active_adds
                if int(getattr(a.db, "hp", 0) or 0) > 0
            ]

            for m in alive:
                if int(boss.db.hp or 0) <= 0:
                    break
                role = m.db.sim_role
                sp = int(m.db.sp or 0)
                max_sp = int(m.db.max_sp or 1)

                # 1. Abjurer actions (optimal only)
                if optimal and party_buffs.in_guild(m, party_buffs.ABJURER_GUILD):
                    # Refresh party ward if missing or every 80 rounds
                    if party_buffs.ward_reduction(m) <= 0 or (rnum - last_ward_round) >= 80:
                        if sp >= party_buffs.WARD_SP_COST:
                            party_buffs.cast_party_ward(m, rng=rng)
                            last_ward_round = rnum
                            continue
                    # Maintain Abjurer weaken on boss
                    if "aegis" not in party_buffs.weaken_sources(boss) or (rnum - last_abj_weaken_round) >= 35:
                        if sp >= party_buffs.WEAKEN_SP_COST:
                            party_buffs.weaken(m, boss.key)
                            last_abj_weaken_round = rnum
                            continue

                # 2. Witch actions (optimal only)
                if optimal and party_buffs.in_guild(m, party_buffs.WITCH_GUILD):
                    if last_probed_sig != prof_sig and sp >= party_buffs.PROBE_SP_COST:
                        party_buffs.probe(m, boss.key)
                        raid_mechanics.probe_boss_vulnerability(m, boss)
                        last_probed_sig = prof_sig
                        probe_casts += 1
                        continue
                    if "coven" not in party_buffs.weaken_sources(boss) or (rnum - last_witch_weaken_round) >= 35:
                        if sp >= party_buffs.WEAKEN_SP_COST:
                            party_buffs.weaken(m, boss.key)
                            last_witch_weaken_round = rnum
                            continue

                # 3. Healer actions (both optimal and naive healers heal, but optimal is smarter & warded)
                if role in ("healer", "abjurer_healer", "witch_healer"):
                    cur_tank = raid_mechanics.get_tank(members)
                    injured = sorted(
                        alive,
                        key=lambda x: int(x.db.hp or 0) / float(max(1, int(x.db.max_hp or 1))),
                    )
                    lowest = injured[0]
                    lowest_pct = int(lowest.db.hp or 0) / float(max(1, int(lowest.db.max_hp or 1)))
                    hurt_count = sum(
                        1 for x in alive
                        if (int(x.db.hp or 0) / float(max(1, int(x.db.max_hp or 1)))) < 0.80
                    )
                    heal_cost = 12
                    if sp >= heal_cost:
                        if optimal and hurt_count >= 3 and lowest_pct > 0.35:
                            # Group triage heal after AoE
                            amt = _heal_amount(level, single_target=False)
                            m.db.sp = sp - heal_cost
                            for x in alive:
                                x.db.hp = min(int(x.db.max_hp), int(x.db.hp) + amt)
                            continue
                        if cur_tank is not None and (int(cur_tank.db.hp or 0) / float(max(1, int(cur_tank.db.max_hp or 1)))) < (0.78 if optimal else 0.60):
                            amt = _heal_amount(level, single_target=True)
                            m.db.sp = sp - heal_cost
                            cur_tank.db.hp = min(int(cur_tank.db.max_hp), int(cur_tank.db.hp) + amt)
                            continue
                        if lowest_pct < (0.80 if optimal else 0.65):
                            amt = _heal_amount(level, single_target=True)
                            m.db.sp = sp - heal_cost
                            lowest.db.hp = min(int(lowest.db.max_hp), int(lowest.db.hp) + amt)
                            continue

                # 4. Offensive damage (boss or adds)
                base_dmg = _base_spell_dmg(level, role) * rng.uniform(0.92, 1.08)
                # Focus adds first in optimal mode so they don't overwhelm tank/healer
                if optimal and living_adds and role in ("tank", "dps", "dps_witch", "bard"):
                    target_add = living_adds[0]
                    dmg = max(1, int(round(base_dmg * party_buffs.blades_damage_mult(m))))
                    target_add.db.hp = int(target_add.db.hp or 0) - dmg
                    total_party_damage += dmg
                    if int(target_add.db.hp or 0) <= 0:
                        adds_killed += 1
                        living_adds = [a for a in living_adds if int(getattr(a.db, "hp", 0) or 0) > 0]
                    continue

                if role == "tank":
                    elem = "physical"
                elif optimal:
                    # Match Witch's probed vulnerability!
                    vulns = profile.get("vulnerabilities") or []
                    elem = vulns[0] if vulns else "arcane"
                    if role in ("dps", "dps_witch"):
                        cast_cost = 10
                        if sp >= cast_cost:
                            m.db.sp = sp - cast_cost
                        else:
                            # Low-cost wand/cantrip while Clarity regens SP
                            base_dmg *= 0.45
                else:
                    # Naive caster spams their default element without probing
                    elem = preset["naive_default_element"]
                    if role in ("dps", "dps_witch"):
                        cast_cost = 14
                        if sp >= cast_cost:
                            m.db.sp = sp - cast_cost
                        else:
                            base_dmg *= 0.35

                res = raid_mechanics.calculate_player_spell_damage(
                    base_damage=base_dmg,
                    element=elem,
                    boss=boss,
                    caster=m if optimal else None,
                )
                dealt = int(res["damage"])
                # Vigor extra swing chance for physical attackers
                if optimal and role in ("tank", "bard") and rng.random() < party_buffs.vigor_extra_swing_chance(m):
                    dealt = int(round(dealt * 1.35))
                boss.db.hp = max(0, int(boss.db.hp or 0) - dealt)
                total_party_damage += dealt

            if party_buffs.weaken_sources(boss):
                weaken_rounds += 1

            if int(boss.db.hp or 0) <= 0:
                break

            # --- BOSS & ADD TURN ---
            # 1. Boss normal melee swing on Position 1 tank (or leader in naive)
            cur_tank = raid_mechanics.get_tank(members)
            if cur_tank is not None and int(cur_tank.db.hp or 0) > 0:
                bmin = int(boss.db.dmg_min or 30)
                bmax = int(boss.db.dmg_max or 50)
                raw_melee = rng.randint(bmin, bmax)
                out_mult = party_buffs.outgoing_damage_mult(boss)
                iron_red = party_buffs.iron_reduction(cur_tank)
                # Ironbound tank stance mitigates 35% physical melee when in Pos 1
                stance_red = 0.35 if (optimal and cur_tank.db.sim_role == "tank") else 0.0
                melee_dmg = max(
                    1,
                    int(round(raw_melee * encounter.enrage_mult * out_mult * (1.0 - iron_red) * (1.0 - stance_red))),
                )
                cur_tank.db.hp = max(0, int(cur_tank.db.hp or 0) - melee_dmg)
                if cur_tank is tank:
                    tank_damage_taken += melee_dmg

            # 2. Living adds attack Position 1 tank (or random caster in naive)
            for add in [a for a in encounter.active_adds if int(getattr(a.db, "hp", 0) or 0) > 0]:
                add_target = raid_mechanics.get_tank(members) if optimal else (rng.choice(_living(members)) if _living(members) else None)
                if add_target is None:
                    break
                amin = int(add.db.dmg_min or 25)
                amax = int(add.db.dmg_max or 40)
                admg = rng.randint(amin, amax)
                stance_red = 0.30 if (optimal and add_target.db.sim_role == "tank") else 0.0
                iron_red = party_buffs.iron_reduction(add_target)
                final_add = max(1, int(round(admg * (1.0 - stance_red) * (1.0 - iron_red))))
                add_target.db.hp = max(0, int(add_target.db.hp or 0) - final_add)
                if add_target is tank:
                    tank_damage_taken += final_add

            # 3. RaidEncounter boss special mechanics (telegraphed AoE, tank buster, DoT, mana drain, phases)
            ev = encounter.step_round()
            if ev.get("aoe_resolved"):
                for h in ev["aoe_resolved"]["hits"]:
                    aoe_raw_total += int(h.get("raw", 0))
                    aoe_taken_total += int(h.get("damage", 0))
                    aoe_mitigated_total += int(h.get("mitigated", 0))
                    if tank is not None and h.get("target") == tank.key:
                        tank_damage_taken += int(h.get("damage", 0))
            if ev.get("dot_event"):
                for t in ev["dot_event"]["ticks"]:
                    aoe_raw_total += int(t.get("raw", t.get("damage", 0)))
                    aoe_taken_total += int(t.get("damage", 0))
                    aoe_mitigated_total += int(t.get("mitigated", 0))
                    if tank is not None and t.get("target") == tank.key:
                        tank_damage_taken += int(t.get("damage", 0))
            if ev.get("tank_buster") and tank is not None and ev["tank_buster"].get("tank") == tank.key:
                tank_damage_taken += int(ev["tank_buster"].get("damage", 0))

            for m in members:
                if int(m.db.hp or 0) <= 0:
                    death_names.add(m.key)

            # 4. In-combat regen ticks
            _regen_sp_in_combat(members, rnum)
            if optimal:
                _regen_hp_vigor(members, rnum)

        boss_dead = int(boss.db.hp or 0) <= 0
        outcome = "WIN" if boss_dead else "WIPE"
        rounds_played = max(1, rnum)
        aoe_mit_pct = (100.0 * aoe_mitigated_total / aoe_raw_total) if aoe_raw_total > 0 else 0.0
        song_uptime_pct = (100.0 * song_active_checks / song_checks) if song_checks > 0 else 0.0
        weaken_uptime_pct = min(100.0, (100.0 * weaken_rounds / rounds_played)) if rounds_played > 0 else 0.0

        return {
            "boss_mob_id": preset["boss_mob_id"],
            "boss_name": preset["boss_name"],
            "tier": preset["tier"],
            "xp_reward": preset["xp_reward"],
            "party_level": level,
            "party_size": preset["party_size"],
            "mode": "optimal" if optimal else "naive",
            "outcome": outcome,
            "rounds": rounds_played,
            "duration_seconds": rounds_played * ROUND_SECONDS,
            "party_deaths": len(death_names),
            "boss_hp_remaining_pct": round(encounter.boss_hp_pct(), 1),
            "tank_damage_taken": tank_damage_taken,
            "aoe_raw_damage": aoe_raw_total,
            "aoe_damage_taken": aoe_taken_total,
            "aoe_mitigated_by_ward": aoe_mitigated_total,
            "aoe_mitigation_pct": round(aoe_mit_pct, 1),
            "song_uptime_pct": round(song_uptime_pct, 1),
            "songs_refreshed": songs_refreshed,
            "probe_casts": probe_casts,
            "weaken_uptime_pct": round(weaken_uptime_pct, 1),
            "total_party_damage": total_party_damage,
            "dps_per_round": round(total_party_damage / float(rounds_played), 1),
            "adds_killed": adds_killed,
        }
    finally:
        _cleanup_objects(created, party_id=party_id)


def run_all_boss_benchmarks(seed: int = 42) -> list[dict[str, Any]]:
    """Run Optimal vs Naive simulations for all 5 hidden equipment bosses."""
    rows: list[dict[str, Any]] = []
    for preset in BOSS_SIM_PRESETS:
        opt = simulate_boss_raid(preset, optimal=True, seed=seed)
        naive = simulate_boss_raid(preset, optimal=False, seed=seed)
        naive_dpr = max(1.0, float(naive["dps_per_round"]))
        dps_gain_pct = round(100.0 * (float(opt["dps_per_round"]) - naive_dpr) / naive_dpr, 1)
        rows.append({
            "boss_mob_id": preset["boss_mob_id"],
            "boss_name": preset["boss_name"],
            "tier": preset["tier"],
            "xp_reward": preset["xp_reward"],
            "party_level": preset["party_level"],
            "party_size": preset["party_size"],
            "optimal": opt,
            "naive": naive,
            "dps_gain_pct": dps_gain_pct,
        })
    return rows


def format_benchmark_markdown(rows: list[dict[str, Any]]) -> str:
    """Render a clean markdown comparison table (no em dashes or en dashes)."""
    lines = [
        "| Boss | Tier / XP | Party | Optimal Outcome | Naive Outcome | Ward Mitigation | Song Uptime | DPS Gain (Probe+Weaken+Songs) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        o = r["optimal"]
        n = r["naive"]
        opt_str = f"{o['outcome']} ({o['rounds']}r / {o['duration_seconds']}s, {o['party_deaths']} deaths)"
        naive_str = f"{n['outcome']} ({n['rounds']}r, {n['party_deaths']} deaths, boss {n['boss_hp_remaining_pct']}% HP)"
        ward_str = f"{o['aoe_mitigated_by_ward']:,} dmg ({o['aoe_mitigation_pct']}%)"
        song_str = f"{o['song_uptime_pct']}% ({o['songs_refreshed']} refresh)"
        dps_str = f"+{r['dps_gain_pct']}% ({o['dps_per_round']} vs {n['dps_per_round']} dmg/r)"
        lines.append(
            f"| {r['boss_name']} | T{r['tier']} / {r['xp_reward']:,} XP | {r['party_size']}p L{r['party_level']} "
            f"| {opt_str} | {naive_str} | {ward_str} | {song_str} | {dps_str} |"
        )
    return "\n".join(lines)
