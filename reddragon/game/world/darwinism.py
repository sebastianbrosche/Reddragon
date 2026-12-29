"""
Darwinistic adaptation rules for HOLM monsters (pure Python, no Evennia).

Monsters remember the damage type that killed them and respawn with resistance
to it (50 percent, stacking to 75 percent). Two fairness rules live here:

1. Starter-Ward exemption. Newbie zones for Levels 1 to 5 never gain harsh
   Darwinistic mutations, so new players are never locked out of the early
   hunting grounds.
2. Two hour fade. Adaptation stacks fade away after 2 hours without combat,
   so no hunting ground stays hardened forever.

world.monsters and world.combat call these helpers. No em dashes or en dashes.
"""

DARWIN_FADE_SECONDS = 2 * 60 * 60
STARTER_WARD_MAX_LEVEL = 5
DARWIN_FIRST_STACK = 0.50
DARWIN_MAX_STACK = 0.75


def is_starter_ward(monster_level=None, zone_max_level=None, starter_ward=False):
    """True for Starter-Ward or newbie zones (Levels 1 to 5)."""
    if starter_ward:
        return True
    if zone_max_level is not None:
        try:
            return int(zone_max_level) <= STARTER_WARD_MAX_LEVEL
        except (TypeError, ValueError):
            return False
    if monster_level is None:
        return False
    try:
        return int(monster_level) <= STARTER_WARD_MAX_LEVEL
    except (TypeError, ValueError):
        return False


def next_stack(current):
    """Resistance after one more kill by the same damage type."""
    cur = float(current or 0.0)
    if cur <= 0.0:
        return DARWIN_FIRST_STACK
    return min(DARWIN_MAX_STACK, round(cur + 0.25, 2))


def record_adaptation(resist, dmg_type, now, monster_level=None, zone_max_level=None, starter_ward=False):
    """Return (new_resist, last_combat_at, adapted) after a monster dies.

    Starter-Ward monsters refresh their combat timer but gain no resistance.
    Old stacks that already faded are cleared before the new stack is added.
    """
    resist = dict(resist or {})
    if is_starter_ward(monster_level, zone_max_level, starter_ward):
        return {}, float(now), False
    if not dmg_type:
        return resist, float(now), False
    resist[dmg_type] = next_stack(resist.get(dmg_type, 0.0))
    return resist, float(now), True


def faded(last_combat_at, now):
    """True when 2 hours or more passed since the last combat."""
    if last_combat_at is None:
        return False
    try:
        return float(now) - float(last_combat_at) >= DARWIN_FADE_SECONDS
    except (TypeError, ValueError):
        return False


def effective_resistance(resist, dmg_type, last_combat_at, now, monster_level=None,
                         zone_max_level=None, starter_ward=False):
    """Resistance that actually applies right now (0.0 if exempt or faded)."""
    if not dmg_type or not hasattr(resist, "get"):
        return 0.0
    if is_starter_ward(monster_level, zone_max_level, starter_ward):
        return 0.0
    if faded(last_combat_at, now):
        return 0.0
    return float(resist.get(dmg_type, 0.0) or 0.0)


def fade_slot(slot, now):
    """Clear a spawn slot's adaptation stacks if they have faded. Returns True if cleared."""
    if not slot:
        return False
    last = slot.get("darwin_last_combat_at")
    if slot.get("darwin_resist") and faded(last, now):
        slot["darwin_resist"] = {}
        return True
    return False
