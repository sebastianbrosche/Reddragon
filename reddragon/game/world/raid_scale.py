"""
Brutal 20M XP raid boss scaling & Tiamat lethality simulator (Sebastian, 30 Dec 2026).

Design lock:
- A 20M XP boss like Tiamat MUST NEVER be killable by 6 players.
- 6 maxed players wipe decisively (Tiamat retains >55% HP when the 6-man falls).
- 15 maxed players (multi-tank rotation, healers, abjurers, bard, witch, and
  glass-cannon DPS including Mist Mage) can defeat Tiamat, suffering multiple
  player deaths (3 to 7 deaths) along the way.
- 10 Shapeshifting Dragons can also bring Tiamat down with multiple deaths
  (2 to 5 deaths), proving their niche as huge-monster slayers despite their
  0.28x XP rate.

Party targeting lock honored in simulation:
- Physical hits target Position 1 (front tank) 100% while alive, with cleave
  splash onto Position 2 (off-tank).
- Single-target chromatic spells hit Position 1 (~75%) and Position 2 (~25%).
- Area / AoE chromatic breaths hit every living raider in the sanctum.

Kept cleanly separate from world/party.py and world/raid_mechanics.py.
Zero em dashes or en dashes.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any

from world import extreme_classes


# ---------------------------------------------------------------------------
# 20M XP Raid Boss Scaling Table
# ---------------------------------------------------------------------------

TIAMAT_RAID_SPEC: dict[str, Any] = {
    "mob_id": "tiamat_wyrm_queen",
    "name": "Tiamat, Queen of Chromatic Chaos",
    "xp_reward": 20_000_000,
    "level": 50,
    "max_hp": 1_450_000,
    "dmg_min": 540,
    "dmg_max": 780,
    "recommended_players": 15,
    "recommended_dragons": 10,
    "min_viable_players": 12,
    "physical_swings_per_round": 2,
    "cleave_p2_fraction": 0.42,
    "single_spell_min": 680,
    "single_spell_max": 980,
    "breath_base_min": 1_550,
    "breath_base_max": 2_250,
    "breath_cadence_normal": 3,
    "breath_cadence_fury": 2,
    "execution_bite_cadence": 5,
    "execution_bite_min": 3_850,
    "execution_bite_max": 4_850,
    "fury_hp_threshold": 0.35,
    "fury_damage_mult": 1.32,
    "whelp_thresholds": (0.75, 0.50, 0.25),
    "whelp_count_per_wave": 3,
    "whelp_hp": 22_000,
    "whelp_dmg": 260,
    "heads": (
        {"name": "Red Head", "element": "fire", "vuln": "cold", "effect": "molten_burn"},
        {"name": "Blue Head", "element": "lightning", "vuln": "earth", "effect": "chain_arc"},
        {"name": "Green Head", "element": "poison", "vuln": "fire", "effect": "heal_decay"},
        {"name": "Black Head", "element": "acid", "vuln": "holy", "effect": "armor_sunder"},
        {"name": "White Head", "element": "cold", "vuln": "fire", "effect": "frost_slow"},
    ),
}

RAID_BOSS_TIERS: dict[str, dict[str, Any]] = {
    "tier_500k": {
        "xp_floor": 500_000,
        "recommended_players": 5,
        "hp_mult": 1.25,
        "dmg_mult": 1.15,
    },
    "tier_6m": {
        "xp_floor": 6_000_000,
        "recommended_players": 10,
        "hp_mult": 3.5,
        "dmg_mult": 1.55,
    },
    "tier_20m": {
        "xp_floor": 20_000_000,
        "recommended_players": 15,
        "recommended_dragons": 10,
        "hp_mult": 7.84,
        "dmg_mult": 2.30,
    },
}


def raid_tier_for_xp(xp_reward: int) -> dict[str, Any]:
    """Return the raid scaling tier metadata for a given boss XP value."""
    xp = int(xp_reward or 0)
    if xp >= 20_000_000:
        return dict(RAID_BOSS_TIERS["tier_20m"])
    if xp >= 6_000_000:
        return dict(RAID_BOSS_TIERS["tier_6m"])
    return dict(RAID_BOSS_TIERS["tier_500k"])


# ---------------------------------------------------------------------------
# Raider Data Model & Roster Builders
# ---------------------------------------------------------------------------

class _FakeDb:
    """Minimal db namespace so extreme_classes helpers work identically on sim raiders."""

    def __init__(self, **kwargs: Any) -> None:
        for k, v in kwargs.items():
            setattr(self, k, v)


@dataclass
class SimRaider:
    name: str
    guild: str
    role: str  # tank, healer, abjurer, bard, witch, dps, mist_mage, dragon
    position: int
    level: int
    max_hp: int
    hp: int
    max_sp: int
    sp: int
    sp_regen_round: int
    base_dps: float
    phys_mitigation: float
    spell_mitigation: float
    evasion: float = 0.08
    single_heal: int = 0
    group_heal: int = 0
    self_heal: int = 0
    self_heal_cd: int = 0
    self_heal_ready_round: int = 1
    sunder_stacks: int = 0
    alive: bool = True
    death_round: int | None = None
    killed_by: str = ""
    damage_done: int = 0
    healing_done: int = 0
    db: Any = field(default_factory=lambda: _FakeDb())

    def __post_init__(self) -> None:
        if not getattr(self.db, "level", None):
            self.db.level = self.level


def _make_raider(
    name: str,
    guild: str,
    role: str,
    position: int,
    level: int = 50,
) -> SimRaider:
    """Create a maxed L50 BiS raider (or naked Mist Mage / Shapeshifting Dragon)."""
    if role == "tank":
        return SimRaider(
            name=name,
            guild=guild,
            role="tank",
            position=position,
            level=level,
            max_hp=5_400,
            hp=5_400,
            max_sp=420,
            sp=420,
            sp_regen_round=18,
            base_dps=1_420.0,
            phys_mitigation=0.46,
            spell_mitigation=0.22,
            evasion=0.14,
            self_heal=380,
            self_heal_cd=4,
            db=_FakeDb(level=level, main_guilds=[guild]),
        )
    if role == "healer":
        return SimRaider(
            name=name,
            guild=guild,
            role="healer",
            position=position,
            level=level,
            max_hp=2_950,
            hp=2_950,
            max_sp=1_650,
            sp=1_650,
            sp_regen_round=62,
            base_dps=420.0,
            phys_mitigation=0.18,
            spell_mitigation=0.28,
            evasion=0.08,
            single_heal=1_650,
            group_heal=540,
            db=_FakeDb(level=level, main_guilds=[guild]),
        )
    if role == "abjurer":
        return SimRaider(
            name=name,
            guild=guild,
            role="abjurer",
            position=position,
            level=level,
            max_hp=3_050,
            hp=3_050,
            max_sp=1_580,
            sp=1_580,
            sp_regen_round=58,
            base_dps=780.0,
            phys_mitigation=0.20,
            spell_mitigation=0.34,
            evasion=0.09,
            db=_FakeDb(level=level, main_guilds=[guild]),
        )
    if role == "bard":
        return SimRaider(
            name=name,
            guild=guild,
            role="bard",
            position=position,
            level=level,
            max_hp=3_200,
            hp=3_200,
            max_sp=1_350,
            sp=1_350,
            sp_regen_round=52,
            base_dps=1_050.0,
            phys_mitigation=0.22,
            spell_mitigation=0.24,
            evasion=0.14,
            db=_FakeDb(level=level, main_guilds=[guild]),
        )
    if role == "witch":
        return SimRaider(
            name=name,
            guild=guild,
            role="witch",
            position=position,
            level=level,
            max_hp=2_850,
            hp=2_850,
            max_sp=1_620,
            sp=1_620,
            sp_regen_round=60,
            base_dps=1_850.0,
            phys_mitigation=0.16,
            spell_mitigation=0.30,
            evasion=0.10,
            db=_FakeDb(level=level, main_guilds=[guild]),
        )
    if role == "mist_mage":
        db = _FakeDb(level=level, main_guilds=["Mist Mage"], mist_form=True)
        stub = type("_Stub", (), {"db": db})()
        return SimRaider(
            name=name,
            guild="Mist Mage",
            role="mist_mage",
            position=position,
            level=level,
            max_hp=2_550,
            hp=2_550,
            max_sp=1_480,
            sp=1_480,
            sp_regen_round=extreme_classes.mist_innate_sp_regen_per_round(stub),
            base_dps=2_750.0 * extreme_classes.mist_spell_focus_mult(stub),
            phys_mitigation=extreme_classes.mist_physical_mitigation(stub),
            spell_mitigation=0.22,
            evasion=0.10 + extreme_classes.mist_evasion_bonus(stub),
            db=db,
        )
    if role == "dragon":
        db = _FakeDb(level=level, main_guilds=["Shapeshifting Dragon"], dragon_form=True)
        stub = type("_Stub", (), {"db": db})()
        hp_pool = int(round(3_600 * extreme_classes.dragon_hp_multiplier(stub)))
        return SimRaider(
            name=name,
            guild="Shapeshifting Dragon",
            role="dragon",
            position=position,
            level=level,
            max_hp=hp_pool,
            hp=hp_pool,
            max_sp=1_200,
            sp=1_200,
            sp_regen_round=44,
            base_dps=3_050.0,
            phys_mitigation=extreme_classes.dragon_scale_armor_reduction(stub),
            spell_mitigation=extreme_classes.dragon_scale_armor_reduction(stub),
            evasion=0.10,
            self_heal=1_860,
            self_heal_cd=3,
            db=db,
        )
    # Default: glass-cannon caster DPS (Arcane Evoker, Stormbinder, Ossuary)
    return SimRaider(
        name=name,
        guild=guild,
        role="dps",
        position=position,
        level=level,
        max_hp=2_600,
        hp=2_600,
        max_sp=1_720,
        sp=1_720,
        sp_regen_round=66,
        base_dps=3_450.0,
        phys_mitigation=0.14,
        spell_mitigation=0.22,
        evasion=0.09,
        db=_FakeDb(level=level, main_guilds=[guild]),
    )


def build_6man_maxed_party() -> list[SimRaider]:
    """Build an optimal 6-player maxed L50 BiS party (must wipe on Tiamat)."""
    return [
        _make_raider("Vaelor", "Ironbound", "tank", 1),
        _make_raider("Lyra", "Gilded Troupe", "bard", 2),
        _make_raider("Theron", "Aegisweaver", "abjurer", 3),
        _make_raider("Seraphina", "Dawnweaver", "healer", 4),
        _make_raider("Morgath", "Coven of Mind", "witch", 5),
        _make_raider("Kaelen", "Arcane Evoker", "dps", 6),
    ]


def build_15man_maxed_raid() -> list[SimRaider]:
    """Build an optimal 15-player maxed L50 raid (3 tanks, 3 healers, 2 abjurers,
    1 bard, 1 witch, 5 glass-cannon DPS including 1 Mist Mage)."""
    return [
        _make_raider("Vaelor", "Ironbound", "tank", 1),
        _make_raider("Bram", "Ironbound", "tank", 2),
        _make_raider("Aldric", "Paladin", "tank", 3),
        _make_raider("Seraphina", "Dawnweaver", "healer", 4),
        _make_raider("Elowen", "Grovekeeper", "healer", 5),
        _make_raider("Miriel", "Dawnweaver", "healer", 6),
        _make_raider("Theron", "Aegisweaver", "abjurer", 7),
        _make_raider("Cassian", "Aegisweaver", "abjurer", 8),
        _make_raider("Lyra", "Gilded Troupe", "bard", 9),
        _make_raider("Morgath", "Coven of Mind", "witch", 10),
        _make_raider("Kaelen", "Arcane Evoker", "dps", 11),
        _make_raider("Vespera", "Arcane Evoker", "dps", 12),
        _make_raider("Orin", "Stormbinder", "dps", 13),
        _make_raider("Malrik", "Ossuary", "dps", 14),
        _make_raider("Zephyra", "Mist Mage", "mist_mage", 15),
    ]


def build_10_dragon_raid() -> list[SimRaider]:
    """Build a 10-Dragon Shapeshifting Dragon raid squad."""
    names = [
        "Ignisyr", "Cindermaw", "Aurelion", "Veyrath", "Obsidrax",
        "Stormscale", "Ashenwing", "Kaeldris", "Frostfang", "Pyreborn",
    ]
    return [
        _make_raider(name, "Shapeshifting Dragon", "dragon", idx + 1)
        for idx, name in enumerate(names)
    ]


# ---------------------------------------------------------------------------
# Tiamat 20M Encounter Simulator
# ---------------------------------------------------------------------------

def _living_sorted(roster: list[SimRaider]) -> list[SimRaider]:
    return sorted([r for r in roster if r.alive], key=lambda r: r.position)


def _apply_damage(raider: SimRaider, dmg: int, round_num: int, source: str, death_log: list[dict[str, Any]]) -> int:
    if not raider.alive:
        return 0
    actual = max(1, int(dmg))
    raider.hp = max(0, raider.hp - actual)
    if raider.hp <= 0:
        raider.alive = False
        raider.death_round = round_num
        raider.killed_by = source
        death_log.append({
            "round": round_num,
            "raider": raider.name,
            "guild": raider.guild,
            "role": raider.role,
            "killed_by": source,
        })
    return actual


def simulate_tiamat_encounter(
    roster: list[SimRaider],
    scenario_name: str = "custom",
    seed: int = 42,
    max_rounds: int = 120,
    spec: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run a deterministic, round-by-round brutal Tiamat (20M XP) encounter."""
    rng = random.Random(seed)
    cfg = dict(TIAMAT_RAID_SPEC if spec is None else spec)

    boss_hp_start = int(cfg["max_hp"])
    boss_hp = boss_hp_start
    boss_xp = int(cfg["xp_reward"])
    boss_stub = {"xp_reward": boss_xp, "is_raid_boss": True}

    heads = cfg["heads"]
    whelp_thresholds = list(cfg["whelp_thresholds"])
    whelps_spawned_flags = [False] * len(whelp_thresholds)
    active_whelps: list[int] = []
    whelps_killed = 0

    total_player_dmg = 0
    total_boss_dmg = 0
    total_healing = 0
    death_log: list[dict[str, Any]] = []
    head_idx = 0
    molten_burn_rounds = 0
    heal_decay_rounds = 0
    rounds_run = 0

    for rnum in range(1, max_rounds + 1):
        living = _living_sorted(roster)
        if not living or boss_hp <= 0:
            break
        rounds_run = rnum

        # Rotate chromatic head every 4 rounds
        if rnum > 1 and (rnum - 1) % 4 == 0:
            head_idx = (head_idx + 1) % len(heads)
        active_head = heads[head_idx]

        # Check active support buffs from living specialists
        has_bard = any(m.role == "bard" for m in living)
        living_abjurers = [m for m in living if m.role == "abjurer"]
        has_witch = any(m.role == "witch" for m in living)

        # Bard songs: +18% DPS, +12% mitigation
        bard_dps_mult = 1.18 if has_bard else 1.0
        bard_mit = 0.12 if has_bard else 0.0

        # Witch probe + weaken: +16% raid DPS, -14% boss damage
        witch_dps_mult = 1.16 if has_witch else 1.0
        witch_weaken = 0.14 if has_witch else 0.0

        # Abjurer Aegis Dome ward: 1 abjurer = 48% AoE ward, 2+ overlapping = 62% AoE ward
        # Plus -10% boss damage from Abjurer weaken
        if len(living_abjurers) >= 2:
            aoe_ward = 0.62
            abj_weaken = 0.10
        elif len(living_abjurers) == 1:
            aoe_ward = 0.48
            abj_weaken = 0.08
        else:
            aoe_ward = 0.0
            abj_weaken = 0.0

        boss_weaken_mult = max(0.72, 1.0 - witch_weaken - abj_weaken)
        in_fury = (boss_hp / float(boss_hp_start)) <= float(cfg["fury_hp_threshold"])
        fury_mult = float(cfg["fury_damage_mult"]) if in_fury else 1.0

        # ------------------------------------------------------------------
        # Phase 1: Raiders act (SP regen, heals, DPS on whelps then Tiamat)
        # ------------------------------------------------------------------
        heal_mult = 0.72 if heal_decay_rounds > 0 else 1.0

        for m in living:
            m.sp = min(m.max_sp, m.sp + m.sp_regen_round)

        # Healers triage lowest HP % allies (prioritizing P1 tank)
        for m in living:
            if m.role == "healer" and m.sp >= 55:
                m.sp -= 55
                injured = [x for x in living if x.hp < x.max_hp]
                if not injured:
                    continue
                # Group heal if >= 4 allies below 78% HP
                wounded_many = [x for x in injured if x.hp < int(x.max_hp * 0.78)]
                if len(wounded_many) >= 4:
                    for ally in wounded_many[:8]:
                        amt = int(round(m.group_heal * heal_mult * rng.uniform(0.92, 1.08)))
                        before = ally.hp
                        ally.hp = min(ally.max_hp, ally.hp + amt)
                        healed = ally.hp - before
                        m.healing_done += healed
                        total_healing += healed
                else:
                    target_ally = min(injured, key=lambda x: x.hp / float(x.max_hp))
                    amt = int(round(m.single_heal * heal_mult * rng.uniform(0.92, 1.08)))
                    before = target_ally.hp
                    target_ally.hp = min(target_ally.max_hp, target_ally.hp + amt)
                    healed = target_ally.hp - before
                    m.healing_done += healed
                    total_healing += healed

        # Self-heals (Dragons & Tanks on cooldown when injured)
        for m in living:
            if m.self_heal > 0 and rnum >= m.self_heal_ready_round and m.hp < int(m.max_hp * 0.72):
                amt = int(round(m.self_heal * heal_mult * rng.uniform(0.92, 1.08)))
                before = m.hp
                m.hp = min(m.max_hp, m.hp + amt)
                healed = m.hp - before
                m.healing_done += healed
                total_healing += healed
                m.self_heal_ready_round = rnum + m.self_heal_cd

        # Offensive actions
        for m in living:
            sp_cost = 48 if m.role in ("dps", "mist_mage", "witch", "abjurer") else 24
            if m.sp >= sp_cost:
                m.sp -= sp_cost
                sp_factor = 1.0
            else:
                sp_factor = 0.45

            dragon_mult = extreme_classes.dragon_boss_damage_mult(m, boss_stub)
            raw_dmg = m.base_dps * bard_dps_mult * witch_dps_mult * sp_factor * dragon_mult
            dmg = max(1, int(round(raw_dmg * rng.uniform(0.88, 1.12))))

            # Clear chromatic whelps first if spawned
            if active_whelps:
                active_whelps[0] -= dmg
                m.damage_done += dmg
                total_player_dmg += dmg
                if active_whelps[0] <= 0:
                    active_whelps.pop(0)
                    whelps_killed += 1
            else:
                boss_hp = max(0, boss_hp - dmg)
                m.damage_done += dmg
                total_player_dmg += dmg
                if boss_hp <= 0:
                    break

        if boss_hp <= 0:
            break

        # Spawn whelp waves at 75%, 50%, 25% HP
        hp_frac = boss_hp / float(boss_hp_start)
        for idx, thresh in enumerate(whelp_thresholds):
            if not whelps_spawned_flags[idx] and hp_frac <= thresh:
                whelps_spawned_flags[idx] = True
                for _ in range(int(cfg["whelp_count_per_wave"])):
                    active_whelps.append(int(cfg["whelp_hp"]))

        # ------------------------------------------------------------------
        # Phase 2: Tiamat & Whelps strike back (P1 physical, P1/P2 spell, AoE)
        # ------------------------------------------------------------------
        living = _living_sorted(roster)
        if not living:
            break

        p1 = living[0]
        p2 = living[1] if len(living) > 1 else p1

        # 2a. Two physical swings on Position 1 (100% P1), cleave splash to P2
        for _ in range(int(cfg["physical_swings_per_round"])):
            if not p1.alive:
                living = _living_sorted(roster)
                if not living:
                    break
                p1 = living[0]
                p2 = living[1] if len(living) > 1 else p1

            if rng.random() >= p1.evasion:
                sunder_pen = min(0.28, p1.sunder_stacks * 0.07)
                eff_mit = max(0.05, min(0.75, p1.phys_mitigation + bard_mit - sunder_pen))
                raw = rng.randint(int(cfg["dmg_min"]), int(cfg["dmg_max"])) * boss_weaken_mult * fury_mult
                dealt = int(round(raw * (1.0 - eff_mit)))
                total_boss_dmg += _apply_damage(p1, dealt, rnum, "Chromatic Rend", death_log)

                # Cleave splash to Position 2 if distinct
                if p2 is not p1 and p2.alive:
                    eff_mit_2 = max(0.05, min(0.75, p2.phys_mitigation + bard_mit))
                    splash = int(round(raw * float(cfg["cleave_p2_fraction"]) * (1.0 - eff_mit_2)))
                    total_boss_dmg += _apply_damage(p2, splash, rnum, "Tail Cleave", death_log)

        # 2b. Single-target chromatic spell: 75% P1, 25% P2
        living = _living_sorted(roster)
        if not living:
            break
        p1 = living[0]
        p2 = living[1] if len(living) > 1 else p1
        spell_target = p1 if (rng.random() < 0.75 or p2 is p1) else p2
        raw_sp = rng.randint(int(cfg["single_spell_min"]), int(cfg["single_spell_max"])) * boss_weaken_mult * fury_mult
        sp_mit = min(0.70, spell_target.spell_mitigation + bard_mit * 0.5)
        sp_dealt = int(round(raw_sp * (1.0 - sp_mit)))
        total_boss_dmg += _apply_damage(
            spell_target, sp_dealt, rnum, f"{active_head['name']} Bolt", death_log
        )
        if active_head["effect"] == "armor_sunder" and spell_target.alive:
            spell_target.sunder_stacks = min(4, spell_target.sunder_stacks + 1)

        # 2c. Chromatic Execution Bite (tank-buster every 5 rounds)
        if rnum % int(cfg["execution_bite_cadence"]) == 0:
            living = _living_sorted(roster)
            if living:
                tank_t = living[0]
                sunder_pen = min(0.30, tank_t.sunder_stacks * 0.08)
                eff_mit = max(0.04, min(0.70, tank_t.phys_mitigation + bard_mit - sunder_pen))
                raw_exec = rng.randint(int(cfg["execution_bite_min"]), int(cfg["execution_bite_max"])) * boss_weaken_mult * fury_mult
                exec_dealt = int(round(raw_exec * (1.0 - eff_mit)))
                total_boss_dmg += _apply_damage(
                    tank_t, exec_dealt, rnum, "Five-Headed Execution Bite", death_log
                )
                if tank_t.alive:
                    tank_t.sunder_stacks = min(4, tank_t.sunder_stacks + 1)

        # 2d. Five-Headed Cataclysmic Breath (raid-wide AoE)
        cadence = int(cfg["breath_cadence_fury"]) if in_fury else int(cfg["breath_cadence_normal"])
        if rnum % cadence == 0:
            living = _living_sorted(roster)
            if active_head["effect"] == "molten_burn":
                molten_burn_rounds = 2
            elif active_head["effect"] == "heal_decay":
                heal_decay_rounds = 2
            for raider in living:
                raw_aoe = rng.randint(int(cfg["breath_base_min"]), int(cfg["breath_base_max"])) * boss_weaken_mult * fury_mult
                # Dragons rely on dragonscale; standard raids rely on Abjurer ward + spell mitigation
                if raider.role == "dragon":
                    mit = min(0.74, raider.spell_mitigation + 0.24)
                else:
                    mit = min(0.78, aoe_ward + raider.spell_mitigation * 0.35)
                aoe_dealt = int(round(raw_aoe * (1.0 - mit)))
                total_boss_dmg += _apply_damage(
                    raider, aoe_dealt, rnum, f"Cataclysmic {active_head['element'].title()} Breath", death_log
                )

            # Chromatic Snipe: 2 of Tiamat's heads snap at backline targets (pierces ward partially)
            backline = [x for x in _living_sorted(roster)[1:] if x.role != "dragon"]
            if backline:
                snipe_count = 2
                for target_b in rng.sample(backline, k=min(snipe_count, len(backline))):
                    raw_snipe = rng.randint(2_090, 2_690) * boss_weaken_mult * fury_mult
                    snipe_mit = min(0.42, target_b.spell_mitigation * 0.7 + aoe_ward * 0.25)
                    snipe_dealt = int(round(raw_snipe * (1.0 - snipe_mit)))
                    total_boss_dmg += _apply_damage(
                        target_b, snipe_dealt, rnum, f"{active_head['name']} Chromatic Snipe", death_log
                    )

        # 2e. Molten floor burn tick
        if molten_burn_rounds > 0:
            molten_burn_rounds -= 1
            for raider in _living_sorted(roster):
                burn_mit = min(0.65, aoe_ward * 0.5 + raider.spell_mitigation)
                burn_dealt = int(round(280 * fury_mult * (1.0 - burn_mit)))
                total_boss_dmg += _apply_damage(raider, burn_dealt, rnum, "Molten Sanctum Burn", death_log)

        if heal_decay_rounds > 0:
            heal_decay_rounds -= 1

        # 2f. Active whelp attacks (split between P1 and random backline)
        for _ in active_whelps:
            living = _living_sorted(roster)
            if not living:
                break
            w_target = living[0] if rng.random() < 0.65 else rng.choice(living)
            w_dealt = int(round(int(cfg["whelp_dmg"]) * (1.0 - min(0.55, w_target.phys_mitigation))))
            total_boss_dmg += _apply_damage(w_target, w_dealt, rnum, "Chromatic Whelp", death_log)

    living_end = _living_sorted(roster)
    deaths = sum(1 for r in roster if not r.alive)
    outcome = "WIN" if boss_hp <= 0 else "WIPE"
    hp_rem_pct = round(100.0 * boss_hp / float(boss_hp_start), 2)

    return {
        "scenario": scenario_name,
        "boss_name": cfg["name"],
        "boss_xp": boss_xp,
        "party_size": len(roster),
        "outcome": outcome,
        "rounds": rounds_run,
        "deaths": deaths,
        "survivors": len(living_end),
        "boss_hp_start": boss_hp_start,
        "boss_hp_remaining": boss_hp,
        "boss_hp_remaining_pct": hp_rem_pct,
        "total_player_damage": total_player_dmg,
        "total_boss_damage": total_boss_dmg,
        "total_healing": total_healing,
        "whelps_killed": whelps_killed,
        "death_log": death_log,
    }


def run_tiamat_lethality_matrix(seed: int = 42) -> dict[str, dict[str, Any]]:
    """Run all three benchmark scenarios against 20M XP Tiamat."""
    return {
        "six_man": simulate_tiamat_encounter(
            build_6man_maxed_party(), scenario_name="6 Maxed Players", seed=seed
        ),
        "fifteen_man": simulate_tiamat_encounter(
            build_15man_maxed_raid(), scenario_name="15 Maxed Players", seed=seed
        ),
        "ten_dragons": simulate_tiamat_encounter(
            build_10_dragon_raid(), scenario_name="10 Shapeshifting Dragons", seed=seed
        ),
    }


def format_tiamat_report(matrix: dict[str, dict[str, Any]]) -> str:
    """Format a plain-text / markdown summary table with zero em or en dashes."""
    lines = [
        "| Scenario | Roster | Outcome | Rounds | Deaths | Survivors | Tiamat HP Left |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for key in ("six_man", "fifteen_man", "ten_dragons"):
        r = matrix[key]
        hp_str = f"{r['boss_hp_remaining']:,} ({r['boss_hp_remaining_pct']:.1f}%)"
        lines.append(
            f"| {r['scenario']} | {r['party_size']} | {r['outcome']} | "
            f"{r['rounds']} | {r['deaths']} | {r['survivors']} | {hp_str} |"
        )
    return "\n".join(lines)
