"""
HOLM Starter and Early-Mid Weapon Proc / Spam Effects.

Provides punchy, readable combat proc effects for starter and mid-tier weapons
dropped by 10k to 100k XP equipment mobs across Aethelgard and Ironcoast Isle.

Complements world.weapon_proc (generic magic weapon ping) with typed elemental,
leech, armor-shred, kinetic, and poison procs.

Rules:
- Plain uncolored prose for flavor lines (Sebastian's color rule).
- Zero em dashes or en dashes.
- Pure Python with duck-typed support for both Evennia objects and plain dicts.
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Proc Type Definitions
# ---------------------------------------------------------------------------

WEAPON_PROC_TYPES: Dict[str, Dict[str, Any]] = {
    "spark_arc": {
        "key": "spark_arc",
        "name": "Spark Arc",
        "damage_type": "electric",
        "chance": 0.22,
        "damage_range": (6, 15),
        "heal_ratio": 0.0,
        "ac_shred": 0,
        "ac_shred_rounds": 0,
        "dot_damage": 0,
        "dot_rounds": 0,
        "slow_rounds": 0,
        "summary": "Snaps a bright arc of lightning into the target for extra electric damage.",
    },
    "frostbite_lash": {
        "key": "frostbite_lash",
        "name": "Frostbite Lash",
        "damage_type": "frost",
        "chance": 0.20,
        "damage_range": (5, 14),
        "heal_ratio": 0.0,
        "ac_shred": 0,
        "ac_shred_rounds": 0,
        "dot_damage": 0,
        "dot_rounds": 0,
        "slow_rounds": 2,
        "summary": "Bursts with bitter rime, dealing frost damage and chilling the foe.",
    },
    "ember_flare": {
        "key": "ember_flare",
        "name": "Ember Flare",
        "damage_type": "fire",
        "chance": 0.22,
        "damage_range": (7, 17),
        "heal_ratio": 0.0,
        "ac_shred": 0,
        "ac_shred_rounds": 0,
        "dot_damage": 0,
        "dot_rounds": 0,
        "slow_rounds": 0,
        "summary": "Flares with hot forge-sparks for an extra burst of fire damage.",
    },
    "vampiric_sip": {
        "key": "vampiric_sip",
        "name": "Vampiric Sip",
        "damage_type": "dark",
        "chance": 0.18,
        "damage_range": (5, 13),
        "heal_ratio": 0.50,
        "ac_shred": 0,
        "ac_shred_rounds": 0,
        "dot_damage": 0,
        "dot_rounds": 0,
        "slow_rounds": 0,
        "summary": "Draws a small trickle of vitality from the target to mend the wielder.",
    },
    "sunder_crack": {
        "key": "sunder_crack",
        "name": "Sunder Crack",
        "damage_type": "physical",
        "chance": 0.19,
        "damage_range": (5, 12),
        "heal_ratio": 0.0,
        "ac_shred": 4,
        "ac_shred_rounds": 3,
        "dot_damage": 0,
        "dot_rounds": 0,
        "slow_rounds": 0,
        "summary": "Cracks plates and hides, shredding target AC briefly while landing bonus damage.",
    },
    "thunder_thump": {
        "key": "thunder_thump",
        "name": "Thunder Thump",
        "damage_type": "blunt",
        "chance": 0.20,
        "damage_range": (8, 18),
        "heal_ratio": 0.0,
        "ac_shred": 0,
        "ac_shred_rounds": 0,
        "dot_damage": 0,
        "dot_rounds": 0,
        "slow_rounds": 0,
        "summary": "Delivers a ringing kinetic follow-up thump that rattles the target's bones.",
    },
    "venom_drip": {
        "key": "venom_drip",
        "name": "Venom Drip",
        "damage_type": "poison",
        "chance": 0.21,
        "damage_range": (4, 10),
        "heal_ratio": 0.0,
        "ac_shred": 0,
        "ac_shred_rounds": 0,
        "dot_damage": 4,
        "dot_rounds": 3,
        "slow_rounds": 0,
        "summary": "Coats the wound in stinging venom for immediate and lingering poison damage.",
    },
}


# ---------------------------------------------------------------------------
# 28 Plain-Text Flavor Proc Lines (4 per proc type, no colors, no em/en dashes)
# ---------------------------------------------------------------------------

PROC_FLAVOR_LINES: Dict[str, Tuple[str, ...]] = {
    "spark_arc": (
        "Blue static jumps off your {weapon} and snaps straight into {target} for {damage} shock damage.",
        "Your {weapon} crackles like a dry storm, stinging {target} with a {damage} damage spark arc.",
        "A jagged thread of lightning leaps from your {weapon} and jolts {target} for {damage} damage.",
        "Sparks hiss along the edge of your {weapon}, zapping {target} for an extra {damage} damage.",
    ),
    "frostbite_lash": (
        "White rime bursts off your {weapon}, biting {target} for {damage} frost damage and slowing their guard.",
        "A cold lash spills from your {weapon}, numbing {target} for {damage} damage.",
        "Frost feathers across your {weapon} and cracks against {target} for {damage} chill damage.",
        "Winter air snaps off your {weapon}, stiffening {target}'s stance for {damage} frost damage.",
    ),
    "ember_flare": (
        "Your {weapon} spits a bright fan of forge embers across {target} for {damage} fire damage.",
        "A hot flare blooms along your {weapon}, scorching {target} for an extra {damage} damage.",
        "Cinders pop and hiss off your {weapon}, burning {target} for {damage} fire damage.",
        "Your {weapon} flashes furnace-orange and sears {target} for {damage} bonus damage.",
    ),
    "vampiric_sip": (
        "A dark thread coils back from {target} into your {weapon}, dealing {damage} damage and healing you for {heal}.",
        "Your {weapon} drinks a thin sip of warmth from {target} ({damage} damage, +{heal} HP).",
        "Shadow clings to your {weapon} as it drains {damage} from {target} and mends you for {heal} HP.",
        "Your {weapon} hums with a hungry pull, biting {target} for {damage} and returning {heal} HP to you.",
    ),
    "sunder_crack": (
        "Your {weapon} bites deep with a sharp crunch, dealing {damage} damage and cracking {target}'s armor.",
        "A heavy shudder runs down your {weapon}, splitting {target}'s guard for {damage} damage and shredding AC.",
        "Metal and bone groan as your {weapon} sunders {target}'s defense for {damage} extra damage.",
        "Your {weapon} wedges into a seam and pries {target}'s armor open for {damage} damage.",
    ),
    "thunder_thump": (
        "Your {weapon} lands with a hollow boom, rattling {target} for an extra {damage} kinetic damage.",
        "A dull thunderclap rolls off your {weapon}, thumping {target} backward for {damage} damage.",
        "The impact of your {weapon} rings like a harbor bell, hammering {target} for {damage} bonus damage.",
        "A heavy shockwave kicks out from your {weapon}, staggering {target} for {damage} extra damage.",
    ),
    "venom_drip": (
        "Green bile beads along your {weapon} and stings {target} for {damage} poison damage.",
        "Your {weapon} leaves a foul, weeping scratch on {target} for {damage} immediate venom damage.",
        "A sharp drop of toxin flicks off your {weapon} into {target}, burning for {damage} poison damage.",
        "Bitter venom hisses off your {weapon}, seeping into {target} for {damage} damage.",
    ),
}

ALL_PROC_FLAVOR_LINES: Tuple[str, ...] = tuple(
    line for lines in PROC_FLAVOR_LINES.values() for line in lines
)


# ---------------------------------------------------------------------------
# Internal Duck-Typed Helpers
# ---------------------------------------------------------------------------

def _entity_name(entity: Any, fallback: str) -> str:
    if entity is None:
        return fallback
    if isinstance(entity, dict):
        return str(entity.get("name") or entity.get("key") or fallback)
    return str(getattr(entity, "key", None) or getattr(entity, "name", None) or fallback)


def _read_weapon_field(weapon: Any, field: str, default: Any = None) -> Any:
    if weapon is None:
        return default
    if isinstance(weapon, dict):
        if field in weapon:
            return weapon[field]
        stats = weapon.get("stats")
        if isinstance(stats, dict) and field in stats:
            return stats[field]
        return default
    db = getattr(weapon, "db", None)
    if db is not None:
        val = getattr(db, field, None)
        if val is not None:
            return val
    return getattr(weapon, field, default)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def list_proc_types() -> List[str]:
    """Return all registered weapon proc type keys in deterministic order."""
    return list(WEAPON_PROC_TYPES.keys())


def get_proc_spec(proc_type: str) -> Optional[Dict[str, Any]]:
    """Return the specification dict for a registered proc type, or None."""
    return WEAPON_PROC_TYPES.get(proc_type)


def roll_weapon_proc(
    attacker: Any,
    target: Any,
    weapon: Any,
    rng: Optional[random.Random] = None,
    force: bool = False,
) -> Optional[Dict[str, Any]]:
    """
    Roll a starter/mid-tier weapon proc on a melee or staff hit.

    Reads `proc_type`, optional `proc_chance`, and optional `proc_power`
    from `weapon` (supports dict specs and Evennia GameItem objects).

    Returns a structured proc result dict when the proc triggers, or None
    when the weapon has no proc or the chance roll misses.
    """
    if weapon is None or target is None:
        return None

    proc_type = _read_weapon_field(weapon, "proc_type")
    if not proc_type or proc_type not in WEAPON_PROC_TYPES:
        return None

    spec = WEAPON_PROC_TYPES[proc_type]
    roller = rng if rng is not None else random

    chance = float(_read_weapon_field(weapon, "proc_chance", spec["chance"]))
    chance = max(0.0, min(1.0, chance))
    if not force and roller.random() >= chance:
        return None

    power = float(_read_weapon_field(weapon, "proc_power", 1.0))
    power = max(0.5, min(3.0, power))

    lo, hi = spec["damage_range"]
    base_dmg = roller.randint(lo, hi)
    damage = max(1, int(round(base_dmg * power)))

    heal_ratio = float(spec.get("heal_ratio", 0.0))
    heal_amount = max(1, int(round(damage * heal_ratio))) if heal_ratio > 0 else 0

    ac_shred = int(spec.get("ac_shred", 0))
    ac_shred_rounds = int(spec.get("ac_shred_rounds", 0))
    dot_damage = int(round(spec.get("dot_damage", 0) * power)) if spec.get("dot_damage", 0) else 0
    dot_rounds = int(spec.get("dot_rounds", 0))
    slow_rounds = int(spec.get("slow_rounds", 0))

    weapon_name = _entity_name(weapon, "weapon")
    attacker_name = _entity_name(attacker, "Someone")
    target_name = _entity_name(target, "the foe")

    templates = PROC_FLAVOR_LINES[proc_type]
    template = roller.choice(templates)
    message = template.format(
        attacker=attacker_name,
        target=target_name,
        weapon=weapon_name,
        damage=damage,
        heal=heal_amount,
    )
    room_message = (
        f"{attacker_name}'s {weapon_name} triggers {spec['name']} on "
        f"{target_name} for {damage} {spec['damage_type']} damage."
    )

    return {
        "triggered": True,
        "proc_type": proc_type,
        "proc_name": spec["name"],
        "damage": damage,
        "damage_type": spec["damage_type"],
        "heal_amount": heal_amount,
        "ac_shred": ac_shred,
        "ac_shred_rounds": ac_shred_rounds,
        "dot_damage": dot_damage,
        "dot_rounds": dot_rounds,
        "slow_rounds": slow_rounds,
        "weapon_name": weapon_name,
        "message": message,
        "room_message": room_message,
    }


def apply_weapon_proc_effects(
    attacker: Any,
    target: Any,
    proc_result: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Safely apply a rolled proc result to duck-typed attacker and target objects.

    Supports both Evennia objects (using .db.hp / .db.max_hp) and plain dicts
    (using ["hp"] / ["max_hp"]). Returns a compact summary of applied changes.
    """
    if not proc_result or not proc_result.get("triggered"):
        return {"applied": False, "damage_dealt": 0, "healed": 0}

    dmg = int(proc_result.get("damage", 0))
    heal = int(proc_result.get("heal_amount", 0))
    healed = 0

    # Apply damage to target
    if isinstance(target, dict) and "hp" in target:
        target["hp"] = max(0, int(target["hp"]) - dmg)
        if proc_result.get("ac_shred", 0) > 0:
            target["ac_shred_active"] = proc_result["ac_shred"]
            target["ac_shred_rounds"] = proc_result["ac_shred_rounds"]
        if proc_result.get("dot_damage", 0) > 0:
            target["poison_dot_damage"] = proc_result["dot_damage"]
            target["poison_dot_rounds"] = proc_result["dot_rounds"]
        if proc_result.get("slow_rounds", 0) > 0:
            target["chill_slow_rounds"] = proc_result["slow_rounds"]
    elif hasattr(target, "db") and getattr(target.db, "hp", None) is not None:
        target.db.hp = max(0, int(target.db.hp) - dmg)
        ndb = getattr(target, "ndb", None)
        if ndb is not None:
            if proc_result.get("ac_shred", 0) > 0:
                ndb.ac_shred_active = proc_result["ac_shred"]
                ndb.ac_shred_rounds = proc_result["ac_shred_rounds"]
            if proc_result.get("dot_damage", 0) > 0:
                ndb.poison_dot_damage = proc_result["dot_damage"]
                ndb.poison_dot_rounds = proc_result["dot_rounds"]
            if proc_result.get("slow_rounds", 0) > 0:
                ndb.chill_slow_rounds = proc_result["slow_rounds"]

    # Apply heal to attacker
    if heal > 0 and attacker is not None:
        if isinstance(attacker, dict) and "hp" in attacker:
            max_hp = int(attacker.get("max_hp", attacker["hp"] + heal))
            before = int(attacker["hp"])
            attacker["hp"] = min(max_hp, before + heal)
            healed = attacker["hp"] - before
        elif hasattr(attacker, "db") and getattr(attacker.db, "hp", None) is not None:
            max_hp = int(getattr(attacker.db, "max_hp", attacker.db.hp + heal))
            before = int(attacker.db.hp)
            attacker.db.hp = min(max_hp, before + heal)
            healed = attacker.db.hp - before

    return {
        "applied": True,
        "damage_dealt": dmg,
        "healed": healed,
        "proc_type": proc_result["proc_type"],
    }


def wielded_proc_weapon(char: Any) -> Any:
    """Return the first wielded weapon on char with a typed proc_type, or None."""
    if char is None:
        return None
    for obj in getattr(char, "contents", None) or []:
        db = getattr(obj, "db", None)
        if db is None:
            continue
        if not getattr(db, "wielded", False):
            continue
        proc_type = getattr(db, "proc_type", None)
        if proc_type and str(proc_type).strip().lower() in WEAPON_PROC_TYPES:
            return obj
    return None


def proc_combat_hit(char: Any, target: Any = None, rng: Optional[random.Random] = None) -> Optional[Dict[str, Any]]:
    """Roll and apply typed starter/mid weapon procs during live combat.

    Returns the proc result dict if a typed proc weapon was wielded, or None if
    char is not wielding a typed proc weapon (allowing generic weapon_proc fallback).
    """
    from world import combat

    if char is None or getattr(char, "location", None) is None or getattr(char.db, "is_monster", False):
        return None
    if int(getattr(char.db, "hp", 0) or 0) <= 0:
        return None
    weapon = wielded_proc_weapon(char)
    if weapon is None:
        return None
    foe = target if target is not None else getattr(char.ndb, "combat_target", None)
    if foe is None or not combat._alive_foe(char, foe):
        return None

    res = roll_weapon_proc(char, foe, weapon, rng=rng)
    if not res or not res.get("triggered"):
        return {"triggered": False}

    apply_weapon_proc_effects(char, foe, res)
    try:
        from world import combat_output
        ptype = str(res.get("proc_type") or "weapon")
        combat_output.emit(char, "weapon:" + ptype, "weapon " + ptype.replace("_", " "), res["message"])
        if int(res.get("damage_dealt") or 0) > 0:
            char.msg("Weapon damage: %d." % int(res["damage_dealt"]))
        if int(res.get("healed") or 0) > 0:
            char.msg("You recover %d HP." % int(res["healed"]))
    except Exception:
        pass
    try:
        if char.location is not None:
            char.location.msg_contents(res["room_message"], exclude=[char])
    except Exception:
        pass
    if int(getattr(foe.db, "hp", 0) or 0) <= 0:
        try:
            combat.monster_died(char, foe)
        except Exception:
            pass
    return res
