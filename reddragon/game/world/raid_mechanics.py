"""
HOLM Raid Mechanics Engine (standalone module).

Reusable boss AI hooks and raid encounter controller for the 5 hidden
equipment-boss lairs (50,000 XP to 20,000,000 XP), designed for both live
combat integration and automated optimal-party raid simulations:
  - Position 1 tank targeting (even if Position 1 is not the party leader)
  - Telegraphed AoE spells (1-round warning -> resolves next round, reduced by
    Abjurer party AoE ward)
  - Phase transitions at HP thresholds (add spawns, enrages, elemental shifts)
  - Shifting elemental vulnerabilities & immunities (exposed by Witch probe,
    amplified by Abjurer and Witch weaken)
  - Tank-buster cleaves with armor sunder stacks
  - Molten floor DoT ticks (mitigated by fire ward or Abjurer ward)
  - Mana drain pulses targeting casters
  - 5-head chromatic breath rotation for Tiamat

Evennia built-ins and contrib first. No em dashes or en dashes.
Plain uncolored flavor text; color reserved strictly for boss warnings,
telegraphs, and rare loot. Mobile-friendly prose with no hard line wraps.
"""

from __future__ import annotations

import random
import time
from typing import Any

from evennia.contrib.game_systems.cooldowns import CooldownHandler


# ---------------------------------------------------------------------------
# Constants & Balance Tuning
# ---------------------------------------------------------------------------

ELEMENTS = ("fire", "cold", "lightning", "poison", "acid", "shadow", "holy", "psionic", "physical")

DEFAULT_ABJURER_WARD_REDUCTION = 0.60   # 60% AoE reduction when warded
DEFAULT_FIRE_WARD_REDUCTION = 0.55      # 55% molten floor DoT reduction
DEFAULT_VULN_MULTIPLIER = 1.50          # +50% damage on elemental vulnerability
DEFAULT_RESIST_MULTIPLIER = 0.50        # -50% damage on resistance
DEFAULT_IMMUNE_MULTIPLIER = 0.0         # 0% damage on immunity
PROBE_BONUS_MULTIPLIER = 0.20           # +20% extra when Witch probed weakness
WEAKEN_BONUS_PER_SOURCE = 0.15          # +15% per distinct weaken source (abjurer, witch)
MAX_WEAKEN_BONUS = 0.35                 # cap total weaken amplification
SUNDER_PCT_PER_STACK = 0.12             # +12% tank-buster damage per sunder stack
MAX_SUNDER_STACKS = 5

# Bard party song durations: 5 to 8 minutes (300 to 480 seconds)
BARD_SONG_MIN_SECONDS = 300
BARD_SONG_MAX_SECONDS = 480


# ---------------------------------------------------------------------------
# 1. Party Positioning, Wards, Songs, Probe & Weaken Helpers
# ---------------------------------------------------------------------------

def get_party_members(party) -> list[Any]:
    """Return ordered list of living party members from a list or party object."""
    if party is None:
        return []
    members = getattr(party, "members", party)
    if not isinstance(members, (list, tuple)):
        members = list(members)
    return [m for m in members if m is not None and _is_alive(m)]


def _is_alive(obj) -> bool:
    if obj is None:
        return False
    db = getattr(obj, "db", None)
    if db is not None:
        hp = getattr(db, "hp", None)
        if hp is not None:
            return int(hp) > 0
    hp = getattr(obj, "hp", None)
    if hp is not None:
        return int(hp) > 0
    return True


def _get_hp(obj) -> tuple[int, int]:
    db = getattr(obj, "db", None)
    if db is not None and getattr(db, "max_hp", None) is not None:
        max_hp = max(1, int(getattr(db, "max_hp", 1) or 1))
        hp = max(0, int(getattr(db, "hp", max_hp) or 0))
        return hp, max_hp
    max_hp = max(1, int(getattr(obj, "max_hp", 100) or 100))
    hp = max(0, int(getattr(obj, "hp", max_hp) or 0))
    return hp, max_hp


def _set_hp(obj, new_hp: int) -> int:
    new_hp = max(0, int(new_hp))
    db = getattr(obj, "db", None)
    if db is not None:
        db.hp = new_hp
    else:
        setattr(obj, "hp", new_hp)
    return new_hp


def _get_sp(obj) -> tuple[int, int]:
    db = getattr(obj, "db", None)
    if db is not None and getattr(db, "max_sp", None) is not None:
        max_sp = max(0, int(getattr(db, "max_sp", 0) or 0))
        sp = max(0, int(getattr(db, "sp", max_sp) or 0))
        return sp, max_sp
    max_sp = max(0, int(getattr(obj, "max_sp", 0) or 0))
    sp = max(0, int(getattr(obj, "sp", max_sp) or 0))
    return sp, max_sp


def _set_sp(obj, new_sp: int) -> int:
    new_sp = max(0, int(new_sp))
    db = getattr(obj, "db", None)
    if db is not None:
        db.sp = new_sp
    else:
        setattr(obj, "sp", new_sp)
    return new_sp


def _get_state_bag(obj) -> dict[str, Any]:
    """Store transient raid state on ndb when available, else on object dict."""
    ndb = getattr(obj, "ndb", None)
    if ndb is not None:
        bag = getattr(ndb, "raid_state", None)
        if not isinstance(bag, dict):
            bag = {}
            ndb.raid_state = bag
        return bag
    bag = getattr(obj, "_raid_state", None)
    if not isinstance(bag, dict):
        bag = {}
        setattr(obj, "_raid_state", bag)
    return bag


def _obj_name(obj) -> str:
    return str(getattr(obj, "key", None) or getattr(obj, "name", None) or "Someone")


def _broadcast(room, text: str, targets: list[Any] | None = None) -> None:
    if room is not None and hasattr(room, "msg_contents"):
        room.msg_contents(text)
    elif targets:
        for t in targets:
            if hasattr(t, "msg"):
                t.msg(text)


def _pb_module():
    try:
        from world import party_buffs
        return party_buffs
    except Exception:
        return None


def _ps_module():
    try:
        from world import party_system
        return party_system
    except Exception:
        return None


def _member_position(member) -> int | None:
    db = getattr(member, "db", None)
    pos = getattr(db, "party_position", None) if db is not None else getattr(member, "party_position", None)
    if pos is not None:
        try:
            return int(pos)
        except Exception:
            pass
    ps = _ps_module()
    if ps is not None:
        try:
            party_rec = ps.party_of(member)
            p = ps.position_of(party_rec, member) if party_rec else None
            if p is not None:
                return int(p)
        except Exception:
            pass
    return None


def get_tank(party) -> Any:
    """
    Return the Position 1 tank from a party, even if not the party leader.
    Checks explicit party_position == 1 and party_system.position_of first,
    then falls back to index 0.
    """
    members = get_party_members(party)
    if not members:
        return None
    for m in members:
        if _member_position(m) == 1:
            return m
    return members[0]


def _party_targeting():
    """Canonical P1/P2/AoE targeting helpers (world/party.py)."""
    from world import party as _pt
    return _pt


def boss_physical_target(party, room=None) -> Any:
    """Boss physical attacks: alive Position 1 in room, else lowest alive position."""
    try:
        return _party_targeting().get_physical_target(party, room=room)
    except Exception:
        return get_tank(party)


def boss_spell_target(party, room=None, rng=None) -> Any:
    """Boss single-target spells: Position 1 about 75%, Position 2 about 25%."""
    try:
        return _party_targeting().get_spell_target(party, room=room, rng=rng)
    except Exception:
        return get_tank(party)


def boss_aoe_targets(party, room=None) -> list[Any]:
    """Boss area spells: every alive party member in the room."""
    try:
        pt = _party_targeting()
    except Exception:
        return get_party_members(party)
    return list(pt.get_aoe_targets(party, room=room))


def get_offtank(party) -> Any:
    """Return Position 2 member if alive, used for cleave overflow."""
    members = get_party_members(party)
    tank = get_tank(party)
    for m in members:
        if m is tank:
            continue
        db = getattr(m, "db", None)
        pos = getattr(db, "party_position", None) if db is not None else getattr(m, "party_position", None)
        if pos == 2:
            return m
    for m in members:
        if m is not tank:
            return m
    return None


def apply_abjurer_ward(
    party,
    reduction: float = DEFAULT_ABJURER_WARD_REDUCTION,
    duration_rounds: int = 6,
    caster=None,
) -> dict[str, Any]:
    """Apply an Abjurer party AoE ward to all living members."""
    reduction = max(0.0, min(0.85, float(reduction)))
    members = get_party_members(party)
    for m in members:
        bag = _get_state_bag(m)
        bag["abjurer_ward_reduction"] = reduction
        bag["abjurer_ward_rounds"] = max(1, int(duration_rounds))
    return {
        "warded_count": len(members),
        "reduction": reduction,
        "duration_rounds": max(1, int(duration_rounds)),
        "caster": _obj_name(caster) if caster else "Abjurer",
    }


def _local_aoe_ward_reduction(target) -> float:
    """Return raid-local AoE reduction fraction (0.0 to 0.85) on a character."""
    bag = _get_state_bag(target)
    if int(bag.get("abjurer_ward_rounds", 0)) > 0:
        return max(0.0, min(0.85, float(bag.get("abjurer_ward_reduction", 0.0))))
    db = getattr(target, "db", None)
    if db is not None and getattr(db, "abjurer_ward_pct", None):
        return max(0.0, min(0.85, float(db.abjurer_ward_pct)))
    return 0.0


def _pb_aoe_ward_reduction(target) -> float:
    """Return party_buffs Aegis Dome ward reduction (0.0 to 0.85) if active."""
    pb = _pb_module()
    if pb is None:
        return 0.0
    try:
        return max(0.0, min(0.85, float(pb.ward_reduction(target) or 0.0)))
    except Exception:
        return 0.0


def get_aoe_ward_reduction(target) -> float:
    """Return active AoE reduction fraction (0.0 to 0.85) on a character."""
    return max(_local_aoe_ward_reduction(target), _pb_aoe_ward_reduction(target))


def apply_fire_ward(target, reduction: float = DEFAULT_FIRE_WARD_REDUCTION, duration_rounds: int = 10) -> None:
    """Apply a fire ward (for Surtur's molten floor and lava-tube crossing)."""
    bag = _get_state_bag(target)
    bag["fire_ward_reduction"] = max(0.0, min(0.85, float(reduction)))
    bag["fire_ward_rounds"] = max(1, int(duration_rounds))


def has_fire_ward(target) -> bool:
    """Return True if target has an active fire ward, Abjurer ward, or fire-ward item."""
    if target is None:
        return False
    bag = _get_state_bag(target)
    if int(bag.get("fire_ward_rounds", 0)) > 0:
        return True
    if int(bag.get("abjurer_ward_rounds", 0)) > 0 or _pb_aoe_ward_reduction(target) > 0:
        return True
    db = getattr(target, "db", None)
    if db is not None and getattr(db, "fire_warded", False):
        return True
    for item in getattr(target, "contents", []) or []:
        idb = getattr(item, "db", None)
        if idb is not None and getattr(idb, "fire_ward", False):
            return True
    return False


def apply_bard_song(
    party,
    song_key: str,
    bonuses: dict[str, float],
    duration_seconds: int = 360,
    now: float | None = None,
) -> dict[str, Any]:
    """
    Apply a 5 to 8 minute Bard party song to all living party members.
    Duration is clamped to [300, 480] seconds per HOLM party rules.
    """
    now = time.time() if now is None else float(now)
    clamped = max(BARD_SONG_MIN_SECONDS, min(BARD_SONG_MAX_SECONDS, int(duration_seconds)))
    expires_at = now + clamped
    members = get_party_members(party)
    for m in members:
        bag = _get_state_bag(m)
        songs = bag.setdefault("bard_songs", {})
        songs[song_key] = {"bonuses": dict(bonuses), "expires_at": expires_at}
    return {"song": song_key, "duration_seconds": clamped, "expires_at": expires_at, "members": len(members)}


def get_active_bard_bonuses(target, now: float | None = None) -> dict[str, float]:
    """Aggregate all non-expired Bard song bonuses on a character."""
    now = time.time() if now is None else float(now)
    bag = _get_state_bag(target)
    songs = bag.get("bard_songs") or {}
    totals: dict[str, float] = {}
    for _key, entry in list(songs.items()):
        if float(entry.get("expires_at", 0)) <= now:
            songs.pop(_key, None)
            continue
        for stat, val in (entry.get("bonuses") or {}).items():
            totals[stat] = totals.get(stat, 0.0) + float(val)
    return totals


def apply_weaken(
    caster,
    boss,
    source: str = "abjurer",
    bonus: float = WEAKEN_BONUS_PER_SOURCE,
    duration_rounds: int = 5,
) -> dict[str, Any]:
    """
    Apply Abjurer or Witch weaken to a boss. Distinct sources stack up to MAX_WEAKEN_BONUS.
    """
    source = str(source or "abjurer").strip().lower()
    bag = _get_state_bag(boss)
    weakens = bag.setdefault("weakens", {})
    weakens[source] = {
        "bonus": max(0.0, float(bonus)),
        "rounds": max(1, int(duration_rounds)),
        "caster": _obj_name(caster),
    }
    total = min(MAX_WEAKEN_BONUS, sum(float(w["bonus"]) for w in weakens.values() if int(w["rounds"]) > 0))
    return {
        "source": source,
        "total_weaken_bonus": total,
        "active_sources": sorted(k for k, w in weakens.items() if int(w["rounds"]) > 0),
    }


def get_boss_elemental_profile(boss) -> dict[str, Any]:
    """Return the boss's current active vulnerabilities, resistances, and immunities."""
    bag = _get_state_bag(boss)
    db = getattr(boss, "db", None)
    vulns = list(bag.get("vulnerabilities") or (getattr(db, "vulnerabilities", None) if db else None) or [])
    resists = list(bag.get("resistances") or (getattr(db, "resistances", None) if db else None) or [])
    immunes = list(bag.get("immunities") or (getattr(db, "immunities", None) if db else None) or [])
    active_head = bag.get("active_head") or (getattr(db, "active_head", None) if db else None)
    return {
        "vulnerabilities": [str(e).lower() for e in vulns],
        "resistances": [str(e).lower() for e in resists],
        "immunities": [str(e).lower() for e in immunes],
        "active_head": active_head,
    }


def probe_boss_vulnerability(witch, boss) -> dict[str, Any]:
    """
    Witch 'probe' ability: reveals the boss's current elemental vulnerability,
    resistance, and immunity (crucial on Xylaroth and Tiamat) and marks the
    boss probed for extra elemental damage until the boss shifts phase/head.
    """
    profile = get_boss_elemental_profile(boss)
    bag = _get_state_bag(boss)
    bag["probed_vulnerabilities"] = list(profile["vulnerabilities"])
    bag["probed_by"] = _obj_name(witch)
    vulns = profile["vulnerabilities"]
    immunes = profile["immunities"]
    vuln_text = ", ".join(vulns) if vulns else "none"
    immune_text = ", ".join(immunes) if immunes else "none"
    head_note = f" (active head: {profile['active_head']})" if profile["active_head"] else ""
    msg = (
        f"|c[Probe]|n {_obj_name(boss)}{head_note} is vulnerable to {vuln_text}. "
        f"Immune to: {immune_text}."
    )
    if witch is not None and hasattr(witch, "msg"):
        witch.msg(msg)
    return {
        "boss": _obj_name(boss),
        "vulnerabilities": vulns,
        "resistances": profile["resistances"],
        "immunities": immunes,
        "active_head": profile["active_head"],
        "message": msg,
    }


def calculate_player_spell_damage(
    base_damage: float,
    element: str,
    boss,
    probed: bool | None = None,
    caster=None,
) -> dict[str, Any]:
    """
    Calculate outgoing player spell/skill damage against a raid boss,
    accounting for immunities, resistances, vulnerabilities, Witch probe,
    stacked Abjurer/Witch weaken debuffs, and Bard Song of Blades.
    """
    element = str(element or "physical").strip().lower()
    profile = get_boss_elemental_profile(boss)
    bag = _get_state_bag(boss)
    pb = _pb_module()

    if element in profile["immunities"]:
        return {"damage": 0, "multiplier": 0.0, "relation": "immune"}

    pb_res_mult = 1.0
    pb_resist_down = 0.0
    if pb is not None:
        try:
            pb_res_mult = float(pb.resistance_mult(boss))
            pb_resist_down = float(pb.weaken_resist_down(boss))
        except Exception:
            pb_res_mult = 1.0
            pb_resist_down = 0.0

    mult = 1.0
    relation = "neutral"
    if element in profile["vulnerabilities"]:
        mult = DEFAULT_VULN_MULTIPLIER
        relation = "vulnerable"
        is_probed = probed if probed is not None else (element in (bag.get("probed_vulnerabilities") or []))
        if is_probed:
            mult += PROBE_BONUS_MULTIPLIER
    elif element in profile["resistances"]:
        # Weakening a resistant boss softens its elemental resistance.
        eff_resist = (1.0 - DEFAULT_RESIST_MULTIPLIER) * pb_res_mult
        mult = 1.0 - eff_resist
        relation = "resistant"

    weakens = bag.get("weakens") or {}
    local_weaken = min(
        MAX_WEAKEN_BONUS,
        sum(float(w["bonus"]) for w in weakens.values() if int(w.get("rounds", 0)) > 0),
    )
    weaken_bonus = min(max(MAX_WEAKEN_BONUS, pb_resist_down), max(local_weaken, pb_resist_down))
    mult *= (1.0 + weaken_bonus)
    if caster is not None and pb is not None:
        try:
            mult *= float(pb.blades_damage_mult(caster))
        except Exception:
            pass
    final_dmg = max(1, int(round(float(base_damage) * mult)))
    return {
        "damage": final_dmg,
        "multiplier": round(mult, 3),
        "relation": relation,
        "weaken_bonus": round(weaken_bonus, 3),
    }


def tick_party_and_boss_durations(party, boss) -> None:
    """Decrement round-based wards and weaken debuffs at the end of a raid round."""
    for m in get_party_members(party):
        bag = _get_state_bag(m)
        if int(bag.get("abjurer_ward_rounds", 0)) > 0:
            bag["abjurer_ward_rounds"] = int(bag["abjurer_ward_rounds"]) - 1
        if int(bag.get("fire_ward_rounds", 0)) > 0:
            bag["fire_ward_rounds"] = int(bag["fire_ward_rounds"]) - 1
    if boss is not None:
        bag = _get_state_bag(boss)
        weakens = bag.get("weakens") or {}
        for src in list(weakens.keys()):
            weakens[src]["rounds"] = int(weakens[src].get("rounds", 0)) - 1
            if weakens[src]["rounds"] <= 0:
                weakens.pop(src, None)


# ---------------------------------------------------------------------------
# 2. Boss Raid Kits (WoW, Dark Souls, Diablo 2, Path of Exile, EverQuest)
# ---------------------------------------------------------------------------

TIAMAT_HEADS: list[dict[str, Any]] = [
    {
        "head": "Red",
        "breath_name": "Cinderstorm Breath",
        "element": "fire",
        "vulnerabilities": ["cold"],
        "immunities": ["fire"],
        "resistances": ["poison"],
        "telegraph": "|r[WARNING] Tiamat's Red head draws a furnace breath! Abjurer ward up!|n",
        "resolve": "|rTiamat unleashes Cinderstorm Breath across the sanctum!|n",
    },
    {
        "head": "Blue",
        "breath_name": "Fulminating Arc",
        "element": "lightning",
        "vulnerabilities": ["acid"],
        "immunities": ["lightning"],
        "resistances": ["cold"],
        "telegraph": "|Y[WARNING] Tiamat's Blue head crackles with violet lightning!|n",
        "resolve": "|YTiamat discharges a Fulminating Arc across the party!|n",
    },
    {
        "head": "Green",
        "breath_name": "Venomous Miasma",
        "element": "poison",
        "vulnerabilities": ["fire"],
        "immunities": ["poison"],
        "resistances": ["acid"],
        "telegraph": "|Y[WARNING] Tiamat's Green head swells with emerald bile!|n",
        "resolve": "|YTiamat floods the sanctum with Venomous Miasma!|n",
    },
    {
        "head": "Black",
        "breath_name": "Corrosive Deluge",
        "element": "acid",
        "vulnerabilities": ["lightning"],
        "immunities": ["acid"],
        "resistances": ["shadow"],
        "telegraph": "|r[WARNING] Tiamat's Black head hisses as black vitriol pools in her jaws!|n",
        "resolve": "|rTiamat sprays a Corrosive Deluge over the chamber!|n",
    },
    {
        "head": "White",
        "breath_name": "Glacial Ruin",
        "element": "cold",
        "vulnerabilities": ["fire"],
        "immunities": ["cold"],
        "resistances": ["lightning"],
        "telegraph": "|c[WARNING] Tiamat's White head inhales a shrieking blizzard!|n",
        "resolve": "|cTiamat blasts the sanctum with Glacial Ruin!|n",
    },
]

XYLAROTH_PHASES: list[dict[str, Any]] = [
    {"hp_pct": 100, "phase": 1, "vulnerabilities": ["fire"], "immunities": ["psionic"], "resistances": ["shadow"]},
    {"hp_pct": 75, "phase": 2, "vulnerabilities": ["cold"], "immunities": ["psionic", "fire"], "resistances": ["shadow"]},
    {"hp_pct": 50, "phase": 3, "vulnerabilities": ["lightning"], "immunities": ["psionic", "cold"], "resistances": ["shadow"]},
    {"hp_pct": 25, "phase": 4, "vulnerabilities": ["holy"], "immunities": ["psionic", "lightning"], "resistances": ["shadow"]},
]

BOSS_RAID_KITS: dict[str, dict[str, Any]] = {
    "iron_warden_vaelor": {
        "name": "Iron Warden Vaelor",
        "tier": 1,
        "telegraph_aoe": {
            "name": "Vault Shockwave",
            "element": "physical",
            "cooldown_rounds": 4,
            "dmg_min": 55,
            "dmg_max": 80,
            "telegraph_msg": "|Y[WARNING] Iron Warden Vaelor raises his tower shield to slam the flagstones!|n",
            "resolve_msg": "|rIron Warden Vaelor slams the floor, sending a Vault Shockwave through the party!|n",
        },
        "tank_buster": {
            "name": "Sundering Cleave",
            "cooldown_rounds": 3,
            "dmg_min": 45,
            "dmg_max": 68,
            "applies_sunder": True,
            "cleaves_offtank_pct": 0.40,
            "msg": "|rIron Warden Vaelor drives a Sundering Cleave into {tank} (armor sundered x{stacks})!|n",
        },
        "phases": [],
    },
    "arch_lich_malakor": {
        "name": "Arch-Lich Malakor",
        "tier": 2,
        "telegraph_aoe": {
            "name": "Frost-Shadow Nova",
            "element": "cold",
            "cooldown_rounds": 3,
            "dmg_min": 90,
            "dmg_max": 130,
            "telegraph_msg": "|c[WARNING] Arch-Lich Malakor draws rime and graveyard shadow inward!|n",
            "resolve_msg": "|rArch-Lich Malakor detonates a Frost-Shadow Nova across the ossuary!|n",
        },
        "tank_buster": {
            "name": "Grave-Touch Scythe",
            "cooldown_rounds": 3,
            "dmg_min": 65,
            "dmg_max": 95,
            "applies_sunder": False,
            "cleaves_offtank_pct": 0.0,
            "msg": "|rArch-Lich Malakor carves {tank} with a Grave-Touch Scythe!|n",
        },
        "phases": [
            {
                "hp_pct": 60,
                "key": "skeleton_adds_60",
                "add_mob_id": "risen_phalanx_skeleton",
                "add_count": 2,
                "msg": "|r[PHASE] Malakor bangs his staff! Two Risen Phalanx Skeletons claw from the bone piles!|n",
            },
        ],
    },
    "ignis_world_forger": {
        "name": "Ignis the World-Forger",
        "tier": 3,
        "telegraph_aoe": {
            "name": "Magma Eruption",
            "element": "fire",
            "cooldown_rounds": 3,
            "dmg_min": 150,
            "dmg_max": 215,
            "telegraph_msg": "|r[WARNING] Ignis strikes the forge anvil! Magma swells beneath your boots!|n",
            "resolve_msg": "|rMagma Eruption bursts across the forge floor!|n",
        },
        "tank_buster": {
            "name": "Anvil Breaker",
            "cooldown_rounds": 3,
            "dmg_min": 115,
            "dmg_max": 160,
            "applies_sunder": True,
            "cleaves_offtank_pct": 0.35,
            "msg": "|rIgnis brings Anvil Breaker down on {tank} (armor sundered x{stacks})!|n",
        },
        "molten_floor_dot": {
            "dmg_min": 28,
            "dmg_max": 42,
            "element": "fire",
            "msg": "|YThe molten forge floor sears the party!|n",
        },
        "phases": [
            {
                "hp_pct": 25,
                "key": "enrage_25",
                "enrage_mult": 1.45,
                "msg": "|r[ENRAGE] Ignis roars like a bellows! His forge-fire burns white-hot (+45% damage)!|n",
            },
        ],
    },
    "xylaroth_sovereign": {
        "name": "Xylaroth, Sovereign of Echoes",
        "tier": 4,
        "telegraph_aoe": {
            "name": "Psionic Mind-Shatter",
            "element": "psionic",
            "cooldown_rounds": 3,
            "dmg_min": 210,
            "dmg_max": 290,
            "telegraph_msg": "|c[WARNING] Xylaroth's crown fractures into echoing rings of psionic static!|n",
            "resolve_msg": "|rXylaroth unleashes Psionic Mind-Shatter across every mind in the spire!|n",
        },
        "tank_buster": {
            "name": "Void Lance",
            "cooldown_rounds": 3,
            "dmg_min": 165,
            "dmg_max": 225,
            "applies_sunder": False,
            "cleaves_offtank_pct": 0.0,
            "msg": "|rXylaroth impales {tank} with a Void Lance!|n",
        },
        "mana_drain": {
            "cooldown_rounds": 2,
            "drain_min": 25,
            "drain_max": 45,
            "msg": "|c[DRAIN] Xylaroth's echo pulse siphons spell points from the party's casters!|n",
        },
        "shifting_phases": XYLAROTH_PHASES,
        "phases": [],
    },
    "tiamat_wyrm_queen": {
        "name": "Tiamat, Queen of Chromatic Chaos",
        "tier": 5,
        "chromatic_heads": TIAMAT_HEADS,
        "telegraph_aoe": {
            "name": "Chromatic Breath",
            "element": "fire",
            "cooldown_rounds": 3,
            "dmg_min": 310,
            "dmg_max": 430,
            "telegraph_msg": "|r[WARNING] Tiamat inhales for a Chromatic Breath!|n",
            "resolve_msg": "|rTiamat unleashes Chromatic Breath!|n",
        },
        "tank_buster": {
            "name": "Five-Headed Bite and Tail Sweep",
            "cooldown_rounds": 2,
            "dmg_min": 240,
            "dmg_max": 330,
            "applies_sunder": True,
            "cleaves_offtank_pct": 0.45,
            "msg": "|rTiamat tears into {tank} with Five-Headed Bite and Tail Sweep (sunder x{stacks})!|n",
        },
        "phases": [
            {
                "hp_pct": 65,
                "key": "whelps_65",
                "add_mob_id": "chromatic_whelp",
                "add_count": 3,
                "msg": "|r[PHASE] Tiamat's five heads shriek! Three Chromatic Whelps swoop from the vault ledges!|n",
            },
            {
                "hp_pct": 30,
                "key": "whelps_30",
                "add_mob_id": "chromatic_whelp",
                "add_count": 3,
                "enrage_mult": 1.25,
                "msg": "|r[PHASE] Tiamat enters Chromatic Fury (+25% damage) and summons three more Chromatic Whelps!|n",
            },
        ],
    },
}


# ---------------------------------------------------------------------------
# 3. RaidEncounter Controller (Live Hooks + Automated Party Simulator API)
# ---------------------------------------------------------------------------

class RaidEncounter:
    """
    Stateful round-by-round raid encounter driver for any boss in BOSS_RAID_KITS.

    Works with real Evennia Monster/Character objects as well as lightweight
    mock party members in automated simulations.
    """

    def __init__(
        self,
        boss,
        party,
        boss_kit_id: str | None = None,
        room=None,
        add_spawner=None,
        rng: random.Random | None = None,
    ):
        self.boss = boss
        self.party = party
        self.room = room if room is not None else getattr(boss, "location", None)
        self.add_spawner = add_spawner
        self.rng = rng or random.Random()

        db = getattr(boss, "db", None)
        inferred = getattr(db, "raid_kit_id", None) if db is not None else getattr(boss, "raid_kit_id", None)
        self.kit_id = boss_kit_id or inferred
        if self.kit_id not in BOSS_RAID_KITS:
            raise KeyError(f"Unknown boss raid kit: {self.kit_id}")
        self.kit = BOSS_RAID_KITS[self.kit_id]

        self.round_num = 0
        self.pending_telegraph: dict[str, Any] | None = None
        self.triggered_phases: set[str] = set()
        self.enrage_mult: float = 1.0
        self.sunder_stacks: int = 0
        self.head_index: int = 0
        self.shifting_phase_index: int = 0
        self.active_adds: list[Any] = []
        self._last_aoe_round: int = -10
        self._last_buster_round: int = -10
        self._last_drain_round: int = -10

        # Use Evennia's native CooldownHandler when backed by an Evennia object.
        self.cooldowns = CooldownHandler(boss, db_attribute="raid_cooldowns") if hasattr(boss, "attributes") else None

        # Initialize shifting / chromatic elemental state on the boss.
        if self.kit.get("chromatic_heads"):
            self._apply_head_profile(0)
        elif self.kit.get("shifting_phases"):
            self._apply_shifting_phase(0)

    def _apply_head_profile(self, idx: int) -> dict[str, Any]:
        heads = self.kit["chromatic_heads"]
        idx = idx % len(heads)
        self.head_index = idx
        h = heads[idx]
        bag = _get_state_bag(self.boss)
        bag["active_head"] = h["head"]
        bag["vulnerabilities"] = list(h["vulnerabilities"])
        bag["immunities"] = list(h["immunities"])
        bag["resistances"] = list(h["resistances"])
        bag["probed_vulnerabilities"] = []  # requires fresh Witch probe on rotation
        return h

    def _apply_shifting_phase(self, idx: int) -> dict[str, Any]:
        phases = self.kit["shifting_phases"]
        idx = max(0, min(len(phases) - 1, idx))
        self.shifting_phase_index = idx
        p = phases[idx]
        bag = _get_state_bag(self.boss)
        bag["vulnerabilities"] = list(p["vulnerabilities"])
        bag["immunities"] = list(p["immunities"])
        bag["resistances"] = list(p["resistances"])
        bag["probed_vulnerabilities"] = []  # requires fresh Witch probe on shift
        return p

    def boss_hp_pct(self) -> float:
        hp, max_hp = _get_hp(self.boss)
        return 100.0 * hp / float(max_hp)

    def _spawn_adds(self, add_mob_id: str, count: int) -> list[Any]:
        spawned = []
        for i in range(count):
            if callable(self.add_spawner):
                add = self.add_spawner(add_mob_id, self.room)
            else:
                add = {
                    "mob_id": add_mob_id,
                    "key": f"{add_mob_id}_{len(self.active_adds) + i + 1}",
                    "hp": 450,
                    "max_hp": 450,
                }
            if add is not None:
                self.active_adds.append(add)
                spawned.append(add)
        return spawned

    def check_phase_transitions(self) -> list[dict[str, Any]]:
        """Check HP thresholds for phase events, add spawns, enrages, and shifts."""
        events: list[dict[str, Any]] = []
        pct = self.boss_hp_pct()

        # Standard threshold phases (adds / enrage)
        for p in self.kit.get("phases", []):
            pkey = p["key"]
            if pkey in self.triggered_phases:
                continue
            if pct <= float(p["hp_pct"]):
                self.triggered_phases.add(pkey)
                ev: dict[str, Any] = {"phase": pkey, "hp_pct": round(pct, 1), "msg": p["msg"]}
                if p.get("enrage_mult"):
                    self.enrage_mult = max(self.enrage_mult, float(p["enrage_mult"]))
                    ev["enrage_mult"] = self.enrage_mult
                if p.get("add_mob_id") and int(p.get("add_count", 0)) > 0:
                    adds = self._spawn_adds(p["add_mob_id"], int(p["add_count"]))
                    ev["adds_spawned"] = len(adds)
                _broadcast(self.room, p["msg"], get_party_members(self.party))
                events.append(ev)

        # Xylaroth-style shifting elemental vulnerability phases
        shifting = self.kit.get("shifting_phases")
        if shifting:
            target_idx = self.shifting_phase_index
            for i, sp in enumerate(shifting):
                if pct <= float(sp["hp_pct"]):
                    target_idx = i
            if target_idx > self.shifting_phase_index:
                sp = self._apply_shifting_phase(target_idx)
                msg = (
                    f"|c[PHASE SHIFT] Xylaroth's astral shell refracts into Phase {sp['phase']}! "
                    f"Its elemental vulnerability has shifted.|n"
                )
                _broadcast(self.room, msg, get_party_members(self.party))
                events.append({
                    "phase": f"shift_{sp['phase']}",
                    "hp_pct": round(pct, 1),
                    "new_vulnerabilities": list(sp["vulnerabilities"]),
                    "msg": msg,
                })

        return events

    def _boss_outgoing_mult(self) -> float:
        pb = _pb_module()
        if pb is not None:
            try:
                return float(pb.outgoing_damage_mult(self.boss))
            except Exception:
                pass
        return 1.0

    def _resolve_pending_telegraph(self) -> dict[str, Any] | None:
        if not self.pending_telegraph:
            return None
        tele = self.pending_telegraph
        self.pending_telegraph = None
        boss_ndb = getattr(self.boss, "ndb", None)
        if boss_ndb is not None and int(getattr(boss_ndb, "stunned_rounds", 0) or 0) > 0:
            _broadcast(self.room, "The stun breaks the boss's attack.", get_party_members(self.party))
            return None
        members = boss_aoe_targets(self.party, room=self.room)
        pb = _pb_module()
        out_mult = self._boss_outgoing_mult()
        hits = []
        for m in members:
            raw = self.rng.randint(int(tele["dmg_min"]), int(tele["dmg_max"]))
            scaled = max(1, int(round(raw * self.enrage_mult * out_mult)))
            pb_red = _pb_aoe_ward_reduction(m)
            local_red = _local_aoe_ward_reduction(m)
            if pb is not None and hasattr(m, "db") and hasattr(m, "msg") and pb_red >= local_red:
                final = pb.apply_aoe_damage(m, scaled, source=self.boss)
                ward_red = pb_red
                rem_hp = max(0, int(getattr(m.db, "hp", 0) or 0))
            else:
                ward_red = max(local_red, pb_red)
                final = max(1, int(round(scaled * (1.0 - ward_red))))
                hp, _ = _get_hp(m)
                _set_hp(m, hp - final)
                rem_hp = max(0, hp - final)
            hits.append({
                "target": _obj_name(m),
                "raw": scaled,
                "ward_reduction": ward_red,
                "mitigated": max(0, scaled - final),
                "damage": final,
                "remaining_hp": rem_hp,
            })
        _broadcast(self.room, tele["resolve_msg"], members)
        return {
            "name": tele["name"],
            "element": tele["element"],
            "head": tele.get("head"),
            "hits": hits,
            "msg": tele["resolve_msg"],
        }

    def _maybe_start_telegraph(self) -> dict[str, Any] | None:
        aoe = self.kit.get("telegraph_aoe")
        if not aoe or self.pending_telegraph is not None:
            return None
        cd = int(aoe.get("cooldown_rounds", 3))
        if (self.round_num - self._last_aoe_round) < cd:
            return None
        self._last_aoe_round = self.round_num

        if self.kit.get("chromatic_heads"):
            head = self._apply_head_profile((self.head_index + (0 if self.round_num == 1 else 1)))
            tele = {
                "name": head["breath_name"],
                "element": head["element"],
                "head": head["head"],
                "dmg_min": aoe["dmg_min"],
                "dmg_max": aoe["dmg_max"],
                "telegraph_msg": head["telegraph"],
                "resolve_msg": head["resolve"],
            }
        else:
            tele = {
                "name": aoe["name"],
                "element": aoe["element"],
                "dmg_min": aoe["dmg_min"],
                "dmg_max": aoe["dmg_max"],
                "telegraph_msg": aoe["telegraph_msg"],
                "resolve_msg": aoe["resolve_msg"],
            }
        self.pending_telegraph = tele
        _broadcast(self.room, tele["telegraph_msg"], get_party_members(self.party))
        return {
            "name": tele["name"],
            "element": tele["element"],
            "head": tele.get("head"),
            "msg": tele["telegraph_msg"],
        }

    def _maybe_tank_buster(self) -> dict[str, Any] | None:
        tb = self.kit.get("tank_buster")
        if not tb:
            return None
        cd = int(tb.get("cooldown_rounds", 3))
        if (self.round_num - self._last_buster_round) < cd:
            return None
        tank = boss_physical_target(self.party, room=self.room)
        if tank is None:
            return None
        self._last_buster_round = self.round_num

        if tb.get("applies_sunder"):
            self.sunder_stacks = min(MAX_SUNDER_STACKS, self.sunder_stacks + 1)

        raw = self.rng.randint(int(tb["dmg_min"]), int(tb["dmg_max"]))
        sunder_mult = 1.0 + (self.sunder_stacks * SUNDER_PCT_PER_STACK if tb.get("applies_sunder") else 0.0)
        out_mult = self._boss_outgoing_mult()
        pb = _pb_module()
        iron_red = 0.0
        if pb is not None:
            try:
                iron_red = float(pb.iron_reduction(tank) or 0.0)
            except Exception:
                iron_red = 0.0
        dmg = max(1, int(round(raw * self.enrage_mult * sunder_mult * out_mult * (1.0 - iron_red))))
        hp, _ = _get_hp(tank)
        _set_hp(tank, hp - dmg)

        msg = tb["msg"].format(tank=_obj_name(tank), stacks=self.sunder_stacks)
        _broadcast(self.room, msg, get_party_members(self.party))

        # Physical hits all land on the Position 1 tank (Sebastian, 30 Dec 2026),
        # so the cleave follow-through strikes the same physical target.
        cleave_hit = None
        cleave_pct = float(tb.get("cleaves_offtank_pct", 0.0))
        if cleave_pct > 0 and _is_alive(tank):
            cdmg = max(1, int(round(dmg * cleave_pct)))
            thp, _ = _get_hp(tank)
            _set_hp(tank, thp - cdmg)
            cleave_hit = {"target": _obj_name(tank), "damage": cdmg, "remaining_hp": max(0, thp - cdmg)}

        return {
            "name": tb["name"],
            "tank": _obj_name(tank),
            "damage": dmg,
            "sunder_stacks": self.sunder_stacks,
            "remaining_hp": max(0, hp - dmg),
            "cleave_hit": cleave_hit,
            "msg": msg,
        }

    def _maybe_molten_floor_dot(self) -> dict[str, Any] | None:
        dot = self.kit.get("molten_floor_dot")
        if not dot:
            return None
        members = boss_aoe_targets(self.party, room=self.room)
        ticks = []
        pb = _pb_module()
        out_mult = self._boss_outgoing_mult()
        for m in members:
            raw = self.rng.randint(int(dot["dmg_min"]), int(dot["dmg_max"]))
            scaled = max(1, int(round(raw * self.enrage_mult * out_mult)))
            pb_red = _pb_aoe_ward_reduction(m)
            fire_red = DEFAULT_FIRE_WARD_REDUCTION if has_fire_ward(m) else 0.0
            if pb is not None and hasattr(m, "db") and hasattr(m, "msg") and pb_red >= fire_red and pb_red > 0:
                final = pb.apply_aoe_damage(m, scaled, source=self.boss)
                red = pb_red
                rem_hp = max(0, int(getattr(m.db, "hp", 0) or 0))
            else:
                red = max(fire_red, pb_red)
                final = max(1, int(round(scaled * (1.0 - red))))
                hp, _ = _get_hp(m)
                _set_hp(m, hp - final)
                rem_hp = max(0, hp - final)
            ticks.append({
                "target": _obj_name(m),
                "raw": scaled,
                "mitigated": max(0, scaled - final),
                "damage": final,
                "warded": red > 0,
                "remaining_hp": rem_hp,
            })
        _broadcast(self.room, dot["msg"], members)
        return {"element": dot["element"], "ticks": ticks, "msg": dot["msg"]}

    def _maybe_mana_drain(self) -> dict[str, Any] | None:
        md = self.kit.get("mana_drain")
        if not md:
            return None
        cd = int(md.get("cooldown_rounds", 2))
        if (self.round_num - self._last_drain_round) < cd:
            return None
        self._last_drain_round = self.round_num
        members = get_party_members(self.party)
        drains = []
        for m in members:
            sp, max_sp = _get_sp(m)
            if max_sp <= 0:
                continue
            amt = self.rng.randint(int(md["drain_min"]), int(md["drain_max"]))
            actual = min(sp, amt)
            _set_sp(m, sp - actual)
            drains.append({"target": _obj_name(m), "drained": actual, "remaining_sp": sp - actual})
        if drains:
            _broadcast(self.room, md["msg"], members)
        return {"drains": drains, "msg": md["msg"]} if drains else None

    def single_target_spell(self, name: str = "Boss Spell", dmg_min: int = 1, dmg_max: int = 1,
                            element: str = "shadow") -> dict[str, Any] | None:
        """Cast a single-target boss spell using the P1/P2 spell targeting rule."""
        victim = boss_spell_target(self.party, room=self.room, rng=self.rng)
        if victim is None:
            return None
        raw = self.rng.randint(int(dmg_min), int(dmg_max))
        dmg = max(1, int(round(raw * self.enrage_mult * self._boss_outgoing_mult())))
        hp, _ = _get_hp(victim)
        _set_hp(victim, hp - dmg)
        return {
            "name": name,
            "element": element,
            "target": _obj_name(victim),
            "damage": dmg,
            "remaining_hp": max(0, hp - dmg),
        }

    def _maybe_single_target_spell(self) -> dict[str, Any] | None:
        st = self.kit.get("single_target_spell")
        if not st:
            return None
        cd = int(st.get("cooldown_rounds", 2))
        last = getattr(self, "_last_st_spell_round", -99)
        if (self.round_num - last) < cd:
            return None
        self._last_st_spell_round = self.round_num
        return self.single_target_spell(
            st.get("name", "Boss Spell"),
            st.get("dmg_min", 1),
            st.get("dmg_max", 1),
            st.get("element", "shadow"),
        )

    def step_round(self) -> dict[str, Any]:
        """
        Execute one full boss AI round:
          1. Resolve any telegraphed AoE from the previous round
          2. Check HP phase transitions (adds, enrage, elemental shifts)
          3. Start next telegraphed AoE if off cooldown
          4. Execute tank-buster against Position 1 tank if off cooldown
          5. Apply molten floor DoT / mana drain pulses if present
          6. Tick down round-based wards and weaken debuffs
        """
        if not _is_alive(self.boss):
            return {"round": self.round_num, "boss_alive": False}

        self.round_num += 1
        aoe_resolved = self._resolve_pending_telegraph()
        phase_events = self.check_phase_transitions()
        telegraph_started = self._maybe_start_telegraph() if aoe_resolved is None else None
        tank_buster = self._maybe_tank_buster()
        single_spell = self._maybe_single_target_spell()
        dot_event = self._maybe_molten_floor_dot()
        drain_event = self._maybe_mana_drain()
        tick_party_and_boss_durations(self.party, self.boss)

        return {
            "round": self.round_num,
            "boss_alive": _is_alive(self.boss),
            "boss_hp_pct": round(self.boss_hp_pct(), 1),
            "enrage_mult": self.enrage_mult,
            "aoe_resolved": aoe_resolved,
            "telegraph_started": telegraph_started,
            "phase_events": phase_events,
            "tank_buster": tank_buster,
            "single_target_spell": single_spell,
            "dot_event": dot_event,
            "drain_event": drain_event,
            "elemental_profile": get_boss_elemental_profile(self.boss),
        }
