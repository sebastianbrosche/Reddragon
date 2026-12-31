"""
Extreme class rules for HOLM (Sebastian, 30 Dec 2026).

Implements two asymmetric endgame class identities:

1. Mist Mage (mist form):
   - Cannot wear or wield ANY physical equipment while in Mist Mage / mist form.
   - Attempting to wear or wield gear is refused cleanly ("Your body is drifting
     mist; physical gear falls straight through you.").
   - Entering mist form auto-strips any worn or wielded gear back into inventory
     and suppresses all gear stat/armor/weapon/SP-regen bonuses.
   - Compensated by authentic innate mist-form traits: high physical phase dodge
     (+28% evasion), glancing physical phase-through (30% physical mitigation),
     innate mist SP flow (in-combat and passive SP regen), and innate spell focus
     (+22% spell power).

2. Shapeshifting Dragon:
   - Horrible XP rate (0.28x XP multiplier) so solo leveling and normal mob
     grinding are deliberately slow and painful.
   - Massive raid boss-killer power: huge innate HP pool (2.35x), innate
     dragonscale armor (38% physical/elemental mitigation), and a 2.40x to 3.00x
     breath/rend damage multiplier specifically against huge/raid/boss monsters
     worth >= 500,000 XP (reaching 3.00x on 20M XP bosses like Tiamat).

Zero em dashes or en dashes.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from typing import Any


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MIST_MAGE_REFUSAL_MSG = (
    "Your body is drifting mist; physical gear falls straight through you."
)

MIST_MAGE_TOKENS = frozenset({
    "mist_mage",
    "mist mage",
    "vapor_shaper",
    "vapor shaper",
})

MIST_EVASION_BONUS = 0.28
MIST_PHYSICAL_MITIGATION = 0.30
MIST_SPELL_FOCUS_MULT = 1.22

DRAGON_TOKENS = frozenset({
    "shapeshifting_dragon",
    "shapeshifting dragon",
    "dragon_shifter",
    "dragon shifter",
    "dragon",
    "dragon_lord",
    "dragon lord",
})

DRAGON_XP_MULTIPLIER = 0.28
DRAGON_HP_MULTIPLIER = 2.35
DRAGON_SCALE_ARMOR_REDUCTION = 0.38

HUGE_BOSS_XP_THRESHOLD = 500_000
TIAMAT_XP_CEILING = 20_000_000
DRAGON_HUGE_BOSS_MIN_MULT = 2.40
DRAGON_HUGE_BOSS_MAX_MULT = 3.00


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _norm(value: Any) -> str:
    return str(value or "").strip().lower().replace("-", "_").replace("  ", " ")


def _iter_guild_tokens(char: Any) -> set[str]:
    """Collect normalized guild names/keys from a character's db attributes."""
    tokens: set[str] = set()
    if char is None:
        return tokens
    db = getattr(char, "db", None)
    if db is None:
        return tokens

    for attr in ("guild", "active_guild", "sub_guild", "capstone_guild"):
        val = getattr(db, attr, None)
        if isinstance(val, str) and val.strip():
            n = _norm(val)
            tokens.add(n)
            tokens.add(n.replace("_", " "))

    for attr in ("main_guilds", "sub_guilds", "guilds", "joined_guilds"):
        val = getattr(db, attr, None)
        if isinstance(val, Mapping):
            for entry in val.keys():
                if isinstance(entry, str) and entry.strip():
                    n = _norm(entry)
                    tokens.add(n)
                    tokens.add(n.replace("_", " "))
        elif isinstance(val, Iterable) and not isinstance(val, (str, bytes)):
            for entry in val:
                if isinstance(entry, str) and entry.strip():
                    n = _norm(entry)
                    tokens.add(n)
                    tokens.add(n.replace("_", " "))

    return tokens


def _char_level(char: Any) -> int:
    if char is None:
        return 1
    db = getattr(char, "db", None)
    try:
        return max(1, int(getattr(db, "level", 1) or 1))
    except Exception:
        return 1


# ---------------------------------------------------------------------------
# Mist Mage rules
# ---------------------------------------------------------------------------

def is_mist_mage(char: Any) -> bool:
    """Return True if char is a Mist Mage or currently shifted into mist form."""
    if char is None:
        return False
    db = getattr(char, "db", None)
    if db is None:
        return False
    if bool(getattr(db, "mist_form", False)):
        return True
    active_form = _norm(getattr(db, "active_form", ""))
    if active_form in ("mist", "mist_form", "mist form"):
        return True
    tokens = _iter_guild_tokens(char)
    return bool(tokens & MIST_MAGE_TOKENS)


def can_equip_item(char: Any, item: Any = None) -> tuple[bool, str]:
    """Check whether char is allowed to wear or wield an item.

    Mist Mages cannot wear or wield any physical equipment at all.
    """
    if is_mist_mage(char):
        try:
            from world import mage_guild

            if item is not None and mage_guild.is_conjured(item):
                return True, ""
        except Exception:
            pass
        return False, MIST_MAGE_REFUSAL_MSG
    return True, ""


def strip_mist_mage_equipment(char: Any, notify: bool = True) -> list[Any]:
    """Remove all worn and wielded gear from a Mist Mage back into inventory.

    Items remain safely carried in inventory; only worn_slot and wielded flags
    are cleared so zero equipment slots remain active in mist form.
    """
    stripped: list[Any] = []
    if char is None:
        return stripped
    contents = getattr(char, "contents", None) or []
    for obj in contents:
        odb = getattr(obj, "db", None)
        if odb is None:
            continue
        changed = False
        try:
            from world import mage_guild

            if mage_guild.is_conjured(obj):
                continue
        except Exception:
            pass
        if getattr(odb, "worn_slot", None):
            odb.worn_slot = None
            changed = True
        if getattr(odb, "wielded", False):
            odb.wielded = False
            odb.wield_hands = None
            changed = True
        if changed:
            stripped.append(obj)
    if stripped and notify and hasattr(char, "msg"):
        names = ", ".join(str(getattr(o, "key", "item")) for o in stripped[:6])
        if len(stripped) > 6:
            names += f" (+{len(stripped) - 6} more)"
        char.msg(
            f"Your form dissolves into drifting mist; physical gear slips loose ({names})."
        )
    return stripped


def enter_mist_form(char: Any, notify: bool = True) -> list[Any]:
    """Shift a character into mist form and strip all worn/wielded equipment."""
    if char is None or getattr(char, "db", None) is None:
        return []
    char.db.mist_form = True
    char.db.active_form = "mist"
    return strip_mist_mage_equipment(char, notify=notify)


def leave_mist_form(char: Any) -> None:
    """Exit explicit mist form (a Mist Mage guild member remains mist-bound)."""
    if char is None or getattr(char, "db", None) is None:
        return
    char.db.mist_form = False
    if _norm(getattr(char.db, "active_form", "")) in ("mist", "mist_form", "mist form"):
        char.db.active_form = None


def gear_bonuses_blocked(char: Any) -> bool:
    """Return True if all worn/wielded gear stat and regen bonuses are blocked."""
    return is_mist_mage(char)


def mist_evasion_bonus(char: Any) -> float:
    """Innate physical phase-dodge bonus for Mist Mages (zero gear compensation)."""
    return MIST_EVASION_BONUS if is_mist_mage(char) else 0.0


def mist_physical_mitigation(char: Any) -> float:
    """Innate physical phase-through damage reduction for Mist Mages."""
    return MIST_PHYSICAL_MITIGATION if is_mist_mage(char) else 0.0


def mist_innate_sp_regen_per_round(char: Any) -> int:
    """Innate in-combat mist SP flow per 3s round (offsets zero BiS SPR gear)."""
    if not is_mist_mage(char):
        return 0
    lvl = _char_level(char)
    return max(8, int(round(10 + lvl * 0.85)))


def mist_innate_sp_regen_tick(char: Any) -> int:
    """Innate out-of-combat passive SP regen bonus per tick for Mist Mages."""
    if not is_mist_mage(char):
        return 0
    lvl = _char_level(char)
    return max(12, int(round(16 + lvl * 1.4)))


def mist_spell_focus_mult(char: Any) -> float:
    """Innate spell power focus multiplier for Mist Mages."""
    return MIST_SPELL_FOCUS_MULT if is_mist_mage(char) else 1.0


def mist_profile(char: Any) -> dict[str, Any]:
    """Return a structured summary of Mist Mage rules for inspection or sims."""
    active = is_mist_mage(char)
    return {
        "is_mist_mage": active,
        "can_equip": not active,
        "gear_bonuses_blocked": active,
        "evasion_bonus": mist_evasion_bonus(char),
        "physical_mitigation": mist_physical_mitigation(char),
        "combat_sp_regen_per_round": mist_innate_sp_regen_per_round(char),
        "passive_sp_regen_tick": mist_innate_sp_regen_tick(char),
        "spell_focus_mult": mist_spell_focus_mult(char),
    }


# ---------------------------------------------------------------------------
# Shapeshifting Dragon rules
# ---------------------------------------------------------------------------

def is_shapeshifting_dragon(char: Any) -> bool:
    """Return True if char is a Shapeshifting Dragon or in dragon form."""
    if char is None:
        return False
    db = getattr(char, "db", None)
    if db is None:
        return False
    if bool(getattr(db, "dragon_form", False)):
        return True
    for attr in ("active_form", "shapeshift_form"):
        val = _norm(getattr(db, attr, ""))
        if val in ("dragon", "dragon_form", "shapeshifting_dragon", "shapeshifting dragon"):
            return True
    for attr in ("druid_form", "v5_form"):
        if _norm(getattr(db, attr, "")) == "dragon":
            return True
    cls = _norm(getattr(db, "char_class", ""))
    if cls in ("dragon_lord", "shapeshifting_dragon", "dragon_shifter"):
        return True
    tokens = _iter_guild_tokens(char)
    return bool(tokens & DRAGON_TOKENS)


def enter_dragon_form(char: Any) -> None:
    """Shift a character into Shapeshifting Dragon form."""
    if char is None or getattr(char, "db", None) is None:
        return
    char.db.dragon_form = True
    char.db.active_form = "dragon"
    if getattr(char.db, "holm_party_id", None) is not None:
        from world import party_system

        if party_system.party_of(char):
            party_system.leave_party(char)
            char.msg(party_system.DRAGON_PARTY_LINE)


def leave_dragon_form(char: Any) -> None:
    """Leave explicit dragon form."""
    if char is None or getattr(char, "db", None) is None:
        return
    char.db.dragon_form = False
    if _norm(getattr(char.db, "active_form", "")) == "dragon":
        char.db.active_form = None


def dragon_xp_multiplier(char: Any) -> float:
    """XP multiplier for Shapeshifting Dragons (0.28x: horrible leveling rate)."""
    return DRAGON_XP_MULTIPLIER if is_shapeshifting_dragon(char) else 1.0


def target_xp_value(target: Any) -> int:
    """Extract a monster's XP reward from an Evennia object, stub, or dict."""
    if target is None:
        return 0
    if isinstance(target, dict):
        for key in ("xp_reward", "xp", "boss_xp"):
            val = target.get(key)
            if val is not None:
                try:
                    return max(0, int(val))
                except Exception:
                    pass
        return 0
    db = getattr(target, "db", None)
    if db is not None:
        for attr in ("xp_reward", "xp"):
            val = getattr(db, attr, None)
            if val is not None:
                try:
                    return max(0, int(val))
                except Exception:
                    pass
    for attr in ("xp_reward", "xp"):
        val = getattr(target, attr, None)
        if val is not None:
            try:
                return max(0, int(val))
            except Exception:
                pass
    return 0


def is_huge_boss(target: Any) -> bool:
    """Return True if target qualifies as a huge / raid boss (>= 500k XP)."""
    if target is None:
        return False
    if target_xp_value(target) >= HUGE_BOSS_XP_THRESHOLD:
        return True
    if isinstance(target, dict):
        return bool(target.get("is_raid_boss", False))
    db = getattr(target, "db", None)
    if db is not None and bool(getattr(db, "is_raid_boss", False)):
        return True
    return bool(getattr(target, "is_raid_boss", False))


def dragon_boss_damage_mult(char: Any, target: Any) -> float:
    """Return Dragon breath/rend damage multiplier against target.

    - Non-Dragons: 1.0x
    - Normal monsters (< 500,000 XP): 1.0x (keeps solo XP grinding awful)
    - Huge/raid bosses (>= 500,000 XP): scales smoothly on a log curve from
      2.40x at 500,000 XP up to 3.00x at 20,000,000+ XP (Tiamat).
    """
    if not is_shapeshifting_dragon(char) or target is None:
        return 1.0
    if not is_huge_boss(target):
        return 1.0
    xp = max(HUGE_BOSS_XP_THRESHOLD, target_xp_value(target))
    if xp >= TIAMAT_XP_CEILING:
        return DRAGON_HUGE_BOSS_MAX_MULT
    span = math.log10(float(TIAMAT_XP_CEILING) / float(HUGE_BOSS_XP_THRESHOLD))
    progress = math.log10(float(xp) / float(HUGE_BOSS_XP_THRESHOLD)) / span
    progress = min(1.0, max(0.0, progress))
    mult = DRAGON_HUGE_BOSS_MIN_MULT + (
        DRAGON_HUGE_BOSS_MAX_MULT - DRAGON_HUGE_BOSS_MIN_MULT
    ) * progress
    return round(mult, 4)


def dragon_live_boss_rend(char: Any, target: Any) -> float:
    """Additional live physical damage for Dragons tearing into huge bosses.

    Keeps the Dragon ahead of a full Necromancer horde on huge bosses only.
    The separate raid simulation keeps its own calibrated numbers.
    """
    if not is_shapeshifting_dragon(char) or target is None or not is_huge_boss(target):
        return 1.0
    base = dragon_boss_damage_mult(char, target)
    span = DRAGON_HUGE_BOSS_MAX_MULT - DRAGON_HUGE_BOSS_MIN_MULT
    frac = max(0.0, min(1.0, (base - DRAGON_HUGE_BOSS_MIN_MULT) / span)) if span else 1.0
    return 4.0 + 2.0 * frac


def dragon_hp_multiplier(char: Any) -> float:
    """Innate HP pool multiplier for Shapeshifting Dragons."""
    return DRAGON_HP_MULTIPLIER if is_shapeshifting_dragon(char) else 1.0


def dragon_scale_armor_reduction(char: Any) -> float:
    """Innate dragonscale damage mitigation for Shapeshifting Dragons."""
    return DRAGON_SCALE_ARMOR_REDUCTION if is_shapeshifting_dragon(char) else 0.0


def dragon_profile(char: Any) -> dict[str, Any]:
    """Return a structured summary of Shapeshifting Dragon rules."""
    active = is_shapeshifting_dragon(char)
    return {
        "is_dragon": active,
        "xp_multiplier": dragon_xp_multiplier(char),
        "hp_multiplier": dragon_hp_multiplier(char),
        "scale_armor_reduction": dragon_scale_armor_reduction(char),
        "huge_boss_xp_threshold": HUGE_BOSS_XP_THRESHOLD,
        "boss_mult_min": DRAGON_HUGE_BOSS_MIN_MULT if active else 1.0,
        "boss_mult_max": DRAGON_HUGE_BOSS_MAX_MULT if active else 1.0,
    }
