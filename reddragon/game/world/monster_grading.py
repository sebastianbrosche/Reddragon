"""
Monster grading, area favor tags, Diablo 2 style surges, and power spikes for HOLM.

Design rules:
  - About 25 same-level kills per level (Adv + Guild sub_total / 25).
  - Levels 1 to 5 keep their current 125 to 540 XP. Above Level 5, monster XP
    follows world.canonical_levels.sub_total_xp_for_level(level + 1) / 25,
    with a smooth monotonic bridge for Levels 6 to 9 so XP never dips below
    Level 5 (540 XP).
  - Fair same-level fights: a Mind Flayer kills a same-level standard monster
    in 2 casts (with room for 1 misfire), and casters survive 3 to 4 rounds.
  - About one third of areas favor fighters (magic resist, swarms), one third
    favor casters (heavy armor, slow hard hitters), and one third are neutral.
  - Diablo 2 style surges: packs, elites, and dragons pay bonus XP and become
    cleanly killable at the power spikes (Level 15 area attacks, then Levels
    30, 60, and 100).
  - Built on Evennia native contrib systems (BuffHandler / BaseBuff and
    CooldownHandler) where applicable.

No em dashes or en dashes appear in this file.
"""

from __future__ import annotations

import hashlib
import random
from typing import Dict, Optional, Tuple

from evennia.contrib.game_systems.cooldowns import CooldownHandler
from evennia.contrib.rpg.buffs import BaseBuff, Mod

from world import canonical_levels as CL

# ---------------------------------------------------------------------------
# 1. Monster XP Curve (25 same-level kills per level above Lv 5)
# ---------------------------------------------------------------------------

KILLS_PER_LEVEL_TARGET = 25

# Levels 1 to 5 keep their current 125 to 540 XP baseline.
# Levels 6 to 9 smoothly bridge from 540 XP to Level 10's 808 XP (sub_total/25)
# so monster XP is strictly monotonic and never drops after graduating Gnosis.
FIXED_MONSTER_XP = {
    1: 125,
    2: 185,
    3: 303,
    4: 422,
    5: 540,
    6: 590,
    7: 640,
    8: 695,
    9: 750,
}

# Diablo 2 style surge tiers.
SURGE_TIERS = {
    "standard": {
        "label": "standard",
        "xp_mult": 1.0,
        "hp_mult": 1.0,
        "dmg_mult": 1.0,
        "recommended_spike": 1,
    },
    "pack": {
        "label": "pack",
        "xp_mult": 0.60,   # A 3 to 4 mob pack pays 1.8x to 2.4x total XP.
        "hp_mult": 0.65,
        "dmg_mult": 0.70,
        "recommended_spike": 15,
    },
    "elite": {
        "label": "elite",
        "xp_mult": 2.50,
        "hp_mult": 2.20,
        "dmg_mult": 1.25,
        "recommended_spike": 30,
    },
    "dragon": {
        "label": "dragon",
        "xp_mult": 4.00,
        "hp_mult": 3.40,
        "dmg_mult": 1.45,
        "recommended_spike": 60,
    },
}

DRAGON_KEYWORDS = (
    "dragon", "wyrm", "drake", "wyvern", "hydra", "leviathan",
    "chromatic", "elder wyrm", "red dragon", "blue dragon",
)
ELITE_KEYWORDS = (
    "king", "queen", "lord", "chief", "captain", "champion", "commander",
    "overlord", "warlord", "archmage", "lich", "titan", "colossus",
    "monarch", "high priest", "brood queen", "barrow king", "elder",
    "ancient", "guardian", "boss", "general", "emperor", "warden",
)
PACK_KEYWORDS = (
    "swarm", "pack", "flock", "brood", "hive", "mob", "band", "gang",
    "raider", "kobold", "goblin", "rat", "spider", "termite", "ant",
    "wolf", "hound", "imp", "roach", "cockroach",
)


def classify_surge_tier(mob_or_name, explicit_tier: Optional[str] = None) -> str:
    """Classify a monster into standard, pack, elite, or dragon."""
    if explicit_tier and explicit_tier in SURGE_TIERS:
        return explicit_tier
    if not isinstance(mob_or_name, str) and mob_or_name is not None:
        db = getattr(mob_or_name, "db", None)
        if db is not None:
            st = getattr(db, "surge_tier", None)
            if st in SURGE_TIERS:
                return st
            if getattr(db, "is_boss", False) or getattr(db, "boss", False):
                return "elite"
            original = getattr(db, "species_original_name", None)
            if original:
                text = " ".join(
                    str(x or "").lower()
                    for x in (
                        original,
                        getattr(db, "species_original_short_name", None) or "",
                        getattr(db, "monster_id", ""),
                    )
                )
            else:
                text = " ".join(
                    str(x or "").lower()
                    for x in (
                        getattr(mob_or_name, "key", ""),
                        getattr(db, "short_name", ""),
                        getattr(db, "monster_id", ""),
                    )
                )
        else:
            text = str(mob_or_name).lower()
    else:
        text = str(mob_or_name or "").lower()
    if any(k in text for k in DRAGON_KEYWORDS):
        return "dragon"
    if any(k in text for k in ELITE_KEYWORDS):
        return "elite"
    return "standard"


def monster_xp_for_level(level: int, surge: str = "standard") -> int:
    """Canonical monster XP for a given level and surge tier."""
    lvl = max(1, int(level or 1))
    if lvl in FIXED_MONSTER_XP:
        base = FIXED_MONSTER_XP[lvl]
    else:
        step_xp = CL.sub_total_xp_for_level(lvl + 1)
        base = max(FIXED_MONSTER_XP[9], int(round(step_xp / float(KILLS_PER_LEVEL_TARGET))))
    mult = float(SURGE_TIERS.get(surge, SURGE_TIERS["standard"])["xp_mult"])
    return max(1, int(round(base * mult)))


def kills_per_level_at(level: int) -> float:
    """Exact same-level standard kills needed for one Adv + Guild level step."""
    lvl = max(1, int(level or 1))
    need = CL.sub_total_xp_for_level(lvl + 1)
    xp = monster_xp_for_level(lvl, "standard")
    return float(need) / float(max(1, xp))


# ---------------------------------------------------------------------------
# 2. Fair Same-Level HP and Damage (Mind Flayer 2-cast kill, 3 to 4 rounds)
# ---------------------------------------------------------------------------

# Mind Flayer baseline HP (CON=8, hp_bonus=-6, +10/lvl, +5/guild_lvl up to 20).
def caster_baseline_hp(level: int) -> int:
    lvl = max(1, int(level or 1))
    gl = min(20, lvl)
    return max(30, 60 + 10 * (lvl - 1) + 5 * gl - 6)


# Mind Flayer baseline single-target spell damage at 50% mastery (no power spike).
# Matches world.spells._spell_damage with balanced spell base (low=11, high=17 -> mid 14)
# and Mind Flayer INT/WIS=14 (mod +2 -> 1.12x) + 50% spell mastery (1.25x) + 50% spellcraft (1.075x).
def mindflayer_baseline_cast(level: int) -> float:
    lvl = max(1, int(level or 1))
    raw_mid = 14.0 + 1.5 * lvl
    # 1.25 (50% spell mastery) * 1.075 (50% spellcraft) * 1.12 (INT 14) = 1.505
    return raw_mid * 1.505


# Gentle starter HP and damage for Levels 1 to 5 (keeps Gnosis newbie areas welcoming).
# Each spawn rolls independently. Ranges overlap between adjacent levels.
STARTER_HP_RANGES = {1: (12, 20), 2: (20, 30), 3: (25, 35), 4: (32, 45), 5: (40, 58)}
STARTER_HP = {1: 16, 2: 25, 3: 30, 4: 38, 5: 49}


def roll_starter_hp(level: int, rng=None) -> int:
    low, high = STARTER_HP_RANGES[int(level)]
    return (rng or random).randint(low, high)


def grade_starter_hp(mob, force: bool = False) -> bool:
    # Change only HP. Existing monsters keep their current wound proportion.
    if mob is None or not hasattr(mob, "db"):
        return False
    db = mob.db
    if db.fixed_cockroach or db.companion_growth:
        return False
    try:
        lvl = int(db.level or 1)
    except (TypeError, ValueError):
        return False
    if lvl not in STARTER_HP_RANGES or db.city_guard:
        return False
    old_max = int(db.max_hp or 0)
    old_hp = db.hp
    if old_hp is not None and int(old_hp) <= 0:
        return False
    saved = db.starter_hp_grade
    low, high = STARTER_HP_RANGES[lvl]
    if not force and saved and list(saved) == [lvl, old_max] and low <= old_max <= high:
        return False
    hp = roll_starter_hp(lvl)
    new_hp = hp
    if old_hp is not None and old_max > 0 and int(old_hp) < old_max:
        new_hp = max(1, min(hp, int(round(hp * int(old_hp) / float(old_max)))))
    db.max_hp = hp
    db.hp = new_hp
    db.starter_hp_grade = [lvl, hp]
    return True


def regrade_live_starter_monsters() -> dict:
    from django.db import transaction
    from evennia.objects.models import ObjectDB

    counts = {}
    with transaction.atomic():
        for mob in ObjectDB.objects.filter(db_typeclass_path="typeclasses.monsters.Monster"):
            lvl = int(mob.db.level or 1)
            if lvl in STARTER_HP_RANGES and not mob.db.city_guard:
                grade_starter_hp(mob)
                counts[lvl] = counts.get(lvl, 0) + 1
    return counts
STARTER_DMG = {1: (1, 3), 2: (2, 4), 3: (2, 5), 4: (3, 6), 5: (3, 7)}

# Hard maximum for one monster hit. Levels 1 to 10 stay gentle for Gnosis and
# newbie zones; above Level 10 caps scale smoothly so same-level neutral mobs
# are manageable, +5 levels are dangerous, and +10 levels require a party.
MONSTER_HIT_CAPS = {1: 3, 2: 4, 3: 5, 4: 6, 5: 7, 6: 8, 7: 10, 8: 10, 9: 10, 10: 12}
GRADED_TRANSITION_DMG = {6: (4, 8), 7: (5, 9), 8: (5, 10), 9: (6, 10), 10: (6, 12)}


def monster_hit_cap(level):
    try:
        lvl = max(1, int(level or 1))
    except (TypeError, ValueError):
        lvl = 1
    if lvl in MONSTER_HIT_CAPS:
        return MONSTER_HIT_CAPS[lvl]
    if lvl < 75:
        delta = lvl - 10
        return int(round(12.0 + 1.8 * delta + 0.04 * (delta ** 2)))
    return None


# Player swing caps for character Levels 10 to 20 (Sebastian 29 Dec: the
# second guild spike must let a trained guild member solo 100 to 200 HP
# monsters). Below 10 and above 20 this is the old monster hit cap.
PLAYER_SWING_CAPS = {10: 13, 11: 14, 12: 15, 13: 16, 14: 16, 15: 17,
                    16: 18, 17: 18, 18: 19, 19: 20, 20: 20}


def player_swing_cap(level):
    """Most damage one normal player swing can do at this character level."""
    try:
        lvl = max(1, int(level or 1))
    except (TypeError, ValueError):
        lvl = 1
    if lvl in PLAYER_SWING_CAPS:
        return PLAYER_SWING_CAPS[lvl]
    return monster_hit_cap(lvl)


def monster_round_cap(level):
    cap = monster_hit_cap(level)
    if cap is None:
        return None
    return int(cap * 3 // 2)


def clamp_damage_range(level, low, high):
    """Scale an oversized damage range down while keeping weaker foes weaker."""
    low, high = int(low or 1), int(high or 2)
    high = max(low, high)
    cap = monster_hit_cap(level)
    if cap is None or high <= cap:
        return low, high
    new_hi = cap
    new_lo = max(1, min(cap, int(round(low * cap / float(high)))))
    if new_lo == new_hi and cap > 1:
        new_lo = cap - 1
    return new_lo, new_hi


def limit_monster_damage(mob):
    """Bring stored monster damage within the cap without changing HP or XP."""
    if mob is None or not hasattr(mob, "db"):
        return False
    db = mob.db
    if db.city_guard or monster_hit_cap(db.level) is None:
        return False
    if db.dmg_min is None and db.dmg_max is None:
        return False
    old = (int(db.dmg_min or 1), int(db.dmg_max or 2))
    lo, hi = clamp_damage_range(db.level, old[0], old[1])
    changed = False
    if old != (lo, hi):
        db.dmg_min, db.dmg_max = lo, hi
        changed = True
    for field, val in (("damage_min", lo), ("damage_max", hi)):
        current = getattr(db, field, None)
        if current is not None and int(current) != val:
            setattr(db, field, val)
            changed = True
    return changed


def monster_hp_for_level(level: int, surge: str = "standard") -> int:
    """Same-level monster HP, calibrated for high levels from level 41."""
    lvl = max(1, int(level or 1))
    old = legacy_monster_hp(lvl, surge)
    if lvl <= 40:
        return old
    from world import high_combat
    standard = legacy_monster_hp(lvl, "standard")
    base = high_combat.standard_hp(lvl, standard)
    tier = SURGE_TIERS.get(surge, SURGE_TIERS["standard"])
    mult = float(tier["hp_mult"])
    if surge in ("elite", "dragon"):
        fitted = high_combat.tier_hp_ratio(lvl, surge, float(tier["xp_mult"]))
        mult = max(mult, mult + (fitted - mult) * high_combat.blend(lvl))
    return max(old, int(round(base * mult)))


def legacy_monster_hp(level: int, surge: str = "standard") -> int:
    """Fair same-level monster HP: Mind Flayer kills in 2 casts (1.85x cast dmg)."""
    lvl = max(1, int(level or 1))
    if lvl in STARTER_HP:
        base = STARTER_HP[lvl]
    else:
        base = int(round(1.85 * mindflayer_baseline_cast(lvl)))
    mult = float(SURGE_TIERS.get(surge, SURGE_TIERS["standard"])["hp_mult"])
    return max(8, int(round(base * mult)))


def _standard_damage(lvl: int) -> Tuple[int, int]:
    avg = caster_baseline_hp(lvl) / 3.5
    lo = max(1, int(round(avg * 0.85)))
    hi = max(lo + 1, int(round(avg * 1.15)))
    return lo, hi


def monster_damage_for_level(level: int, surge: str = "standard") -> Tuple[int, int]:
    """Fair same-level monster damage: casters survive 3 to 4 rounds (3.5 avg)."""
    lvl = max(1, int(level or 1))
    if lvl in STARTER_DMG:
        lo, hi = STARTER_DMG[lvl]
    elif lvl in GRADED_TRANSITION_DMG:
        lo, hi = GRADED_TRANSITION_DMG[lvl]
    elif monster_hit_cap(lvl) is not None:
        hi = monster_hit_cap(lvl)
        lo = max(1, int(round(hi * 0.6)))
    else:
        lo, hi = _standard_damage(lvl)
    mult = float(SURGE_TIERS.get(surge, SURGE_TIERS["standard"])["dmg_mult"])
    lo = max(1, int(round(lo * mult)))
    hi = max(lo + 1, int(round(hi * mult)))
    cap = monster_hit_cap(lvl)
    if cap is not None:
        hi = min(hi, cap)
        lo = min(lo, hi)
    return lo, hi


MARTIAL_GUILDS = {
    "Ironbound", "Ashen Fist", "Nightblade", "Shapeshifter", "Skinchanger", "Sylvan Warden",
    "Gilded Troupe", "Paladin", "warrior", "rogue",
}


def graded_martial_range(char, low: int, high: int) -> Tuple[int, int]:
    """Scale martial guild swings from Level 6 to match the graded monster HP."""
    lvl = max(1, int(char.db.level or 1))
    # Sebastian 29 Dec: the HP-based scaling below made Level 6+ martial swings
    # hit for 38% of a monster's HP (a Level 7 Paladin hit for 22 to 31).
    # Player swings now keep their normal range, clamped to the level hit cap.
    cap = player_swing_cap(lvl)
    if cap is None:
        return low, high
    high = min(high, cap)
    return min(low, high), high
    guild = str(char.db.char_class or "Adventurer")
    if guild not in MARTIAL_GUILDS:
        return low, high
    hp = monster_hp_for_level(lvl, "standard")
    bonus = 0
    armed = False
    for obj in char.contents:
        if getattr(obj.db, "wielded", False):
            armed = True
            try:
                bonus += max(1, int(obj.db.damage_bonus or 0))
            except (TypeError, ValueError):
                bonus += 1
    weapon_mult = 1.0 + min(0.30, max(0, bonus - 2) * 0.03)
    if not armed:
        weapon_mult = 0.65
    avg = hp * 0.38 * weapon_mult
    return max(low, int(round(avg * 0.82))), max(high, int(round(avg * 1.18)))


# ---------------------------------------------------------------------------
# 3. Power Spikes (Levels 15, 30, 60, 100) using Evennia BaseBuff + Cooldowns
# ---------------------------------------------------------------------------

POWER_SPIKE_LEVELS = (15, 30, 60, 100)

POWER_SPIKE_MULT = (
    (100, 1.65, "Legend Surge"),
    (60, 1.40, "Master Surge"),
    (30, 1.20, "Veteran Surge"),
    (15, 1.00, "Area Mastery"),
)


class PowerSpikeBuff(BaseBuff):
    """Evennia contrib BaseBuff representing a character's active power-spike tier."""

    key = "power_spike"
    name = "Power Spike"
    flavor = "Your battle rhythm breaks through tougher foes."
    duration = -1
    maxstacks = 1
    mods = [Mod(stat="damage_mult", modifier="mul", value=1.0)]


def power_spike_tier(level: int) -> Tuple[int, float, str]:
    """Return (spike_level, damage_multiplier, title) for character level."""
    lvl = max(1, int(level or 1))
    for req, mult, title in POWER_SPIKE_MULT:
        if lvl >= req:
            return req, mult, title
    return 0, 1.0, "Novice"


def power_spike_mult(char) -> float:
    """Combat and spell potency multiplier from Level 30, 60, and 100 power spikes."""
    if char is None or not hasattr(char, "db"):
        return 1.0
    lvl = max(
        int(getattr(char.db, "level", 1) or 1),
        int(getattr(char.db, "guild_level", 1) or 1),
    )
    _, mult, _ = power_spike_tier(lvl)
    return mult


def aoe_cooldown_ready(char, key: str, seconds: float = 3.0) -> Tuple[bool, float]:
    """Check and set an Evennia CooldownHandler timer for physical AoE skills."""
    if char is None or not hasattr(char, "attributes"):
        return True, 0.0
    cd = CooldownHandler(char, db_attribute="aoe_cooldowns")
    cd_key = "aoe_" + str(key).replace(" ", "_")
    if not cd.ready(cd_key):
        rem = float(cd.time_left(cd_key) or 0.0)
        return False, rem
    cd.add(cd_key, seconds)
    return True, 0.0


# ---------------------------------------------------------------------------
# 4. Area Favor Tags (1/3 fighter, 1/3 caster, 1/3 neutral)
# ---------------------------------------------------------------------------

FAVOR_FIGHTER = "fighter"   # Magic resist (30%), swarms
FAVOR_CASTER = "caster"     # Heavy armor (30% physical resist), slow hard hitters
FAVOR_NEUTRAL = "neutral"   # Balanced

FIGHTER_AREA_MAGIC_RESIST = 0.30
CASTER_AREA_PHYSICAL_RESIST = 0.30

# Exact 8 / 8 / 8 split across the 24 Gnosis newbie areas.
GNOSIS_AREA_TAGS: Dict[str, str] = {
    # 8 Fighter-favored (magic resist, swarms)
    "jensid_land": FAVOR_FIGHTER,
    "kobold_village": FAVOR_FIGHTER,
    "cat_world": FAVOR_FIGHTER,
    "spider_cave": FAVOR_FIGHTER,
    "termite_forest": FAVOR_FIGHTER,
    "fungal_cellar": FAVOR_FIGHTER,
    "mill_creek": FAVOR_FIGHTER,
    "abandoned_bakery": FAVOR_FIGHTER,
    # 8 Caster-favored (heavy armor, slow hard hitters)
    "troll_cave": FAVOR_CASTER,
    "clockwork_attic": FAVOR_CASTER,
    "peat_bog": FAVOR_CASTER,
    "salt_flats": FAVOR_CASTER,
    "dusty_belfry": FAVOR_CASTER,
    "bone_quarry": FAVOR_CASTER,
    "ember_kiln": FAVOR_CASTER,
    "frost_hollow": FAVOR_CASTER,
    # 8 Neutral (balanced)
    "newbie_garden": FAVOR_NEUTRAL,
    "newbie_valley": FAVOR_NEUTRAL,
    "newbie_forest": FAVOR_NEUTRAL,
    "newbie_ocean": FAVOR_NEUTRAL,
    "strawberry_fields": FAVOR_NEUTRAL,
    "circus": FAVOR_NEUTRAL,
    "old_orchard": FAVOR_NEUTRAL,
    "glass_greenhouse": FAVOR_NEUTRAL,
}

# Explicit tags for Wave 1, Wave 2 islands, and Hell.
CORE_AREA_TAGS: Dict[str, str] = {
    "coastlines": FAVOR_NEUTRAL,
    "cockroach_lair": FAVOR_FIGHTER,
    "illium_outskirts": FAVOR_NEUTRAL,
    "ravenmoor": FAVOR_CASTER,
    "verdant_holm": FAVOR_FIGHTER,
    "frostmere": FAVOR_CASTER,
    "sunward_twinned": FAVOR_NEUTRAL,
    "hell": FAVOR_CASTER,
}

_FIGHTER_HINTS = (
    "spider", "insect", "mound", "swarm", "kobold", "goblin", "orc", "cat",
    "magic", "mage", "wizard", "mindflayer", "demon", "witch", "menagerie",
    "roach", "ant", "termite", "jungle", "forest", "grove",
)
_CASTER_HINTS = (
    "troll", "giant", "golem", "dragon", "wyvern", "keep", "castle", "fort",
    "fortress", "mountain", "ice", "frost", "fire", "volcano", "quarry",
    "mine", "mines", "necropolis", "inferno", "iron", "stone", "crystal",
    "pyramid", "tower", "crypt",
)


def area_favor_tag(area_id: Optional[str]) -> str:
    """Return 'fighter', 'caster', or 'neutral' for any area id."""
    if not area_id:
        return FAVOR_NEUTRAL
    key = str(area_id).strip().lower()
    if key in GNOSIS_AREA_TAGS:
        return GNOSIS_AREA_TAGS[key]
    if key in CORE_AREA_TAGS:
        return CORE_AREA_TAGS[key]
    # Deterministic, balanced 1/3 split across all sub-areas while respecting theme.
    digest = int(hashlib.md5(key.encode("utf-8")).hexdigest()[:8], 16)
    f_hit = any(w in key for w in _FIGHTER_HINTS)
    c_hit = any(w in key for w in _CASTER_HINTS)
    if f_hit and not c_hit:
        return FAVOR_FIGHTER if (digest % 3 != 0) else FAVOR_NEUTRAL
    if c_hit and not f_hit:
        return FAVOR_CASTER if (digest % 3 != 0) else FAVOR_NEUTRAL
    return (FAVOR_FIGHTER, FAVOR_CASTER, FAVOR_NEUTRAL)[digest % 3]


def area_favor_short_code(tag: str) -> str:
    """Single-letter badge for compact 38-column menus."""
    return {
        FAVOR_FIGHTER: "F",
        FAVOR_CASTER: "C",
        FAVOR_NEUTRAL: "N",
    }.get(tag, "N")


def area_favor_blurb(tag: str) -> str:
    """Plain-English explanation of an area tag for Gnosis."""
    if tag == FAVOR_FIGHTER:
        return "Favors fighters (magic-resistant foes and swarms)."
    if tag == FAVOR_CASTER:
        return "Favors casters (heavy-armored, slow hard hitters)."
    return "Neutral ground (fair for fighters and casters)."


def monster_area_tag(monster) -> str:
    """Resolve the area favor tag for a monster from its attributes or room."""
    if monster is None:
        return FAVOR_NEUTRAL
    db = getattr(monster, "db", None)
    if db is not None:
        tag = getattr(db, "area_favor", None)
        if tag in (FAVOR_FIGHTER, FAVOR_CASTER, FAVOR_NEUTRAL):
            return tag
    loc = getattr(monster, "location", None)
    if loc is not None and hasattr(loc, "db"):
        rtag = getattr(loc.db, "area_favor", None)
        if rtag in (FAVOR_FIGHTER, FAVOR_CASTER, FAVOR_NEUTRAL):
            return rtag
        aid = getattr(loc.db, "area_id", None) or getattr(loc.db, "gnosis_area", None)
        if aid:
            return area_favor_tag(aid)
    return FAVOR_NEUTRAL


def area_magic_resist(monster) -> float:
    """Spell resistance fraction for a monster in a fighter-favored area."""
    if monster is None:
        return 0.0
    db = getattr(monster, "db", None)
    if db is not None and getattr(db, "magic_resist", None) is not None:
        return max(0.0, min(0.50, float(db.magic_resist)))
    if monster_area_tag(monster) == FAVOR_FIGHTER:
        return FIGHTER_AREA_MAGIC_RESIST
    return 0.0


def area_physical_resist(monster) -> float:
    """Heavy-armor physical mitigation fraction for a monster in a caster-favored area."""
    if monster is None:
        return 0.0
    db = getattr(monster, "db", None)
    if db is not None and getattr(db, "physical_resist", None) is not None:
        return max(0.0, min(0.50, float(db.physical_resist)))
    if monster_area_tag(monster) == FAVOR_CASTER:
        return CASTER_AREA_PHYSICAL_RESIST
    return 0.0


def all_area_tag_counts() -> Dict[str, int]:
    """Count fighter, caster, and neutral tags across Gnosis + registry areas."""
    from world.areas import subareas_registry as SR

    counts = {FAVOR_FIGHTER: 0, FAVOR_CASTER: 0, FAVOR_NEUTRAL: 0}
    seen = set()
    for k in list(GNOSIS_AREA_TAGS.keys()) + list(CORE_AREA_TAGS.keys()) + SR.list_keys():
        if k in seen:
            continue
        seen.add(k)
        counts[area_favor_tag(k)] += 1
    return counts


# ---------------------------------------------------------------------------
# 5. Live Monster Grading & Startup Sync
# ---------------------------------------------------------------------------

def grade_monster(mob, area_id: Optional[str] = None, preserve_newbie_l1_5: bool = True) -> dict:
    """Apply canonical XP, HP, damage, surge tier, and area favor tag to one Monster."""
    if mob is None or not hasattr(mob, "db"):
        return {}
    if mob.db.companion_growth:
        return {"level": int(mob.db.level or 1), "xp": int(mob.db.xp_reward or 0),
                "hp": int(mob.db.max_hp or 1)}
    if mob.db.fixed_cockroach:
        return {"level": 1, "xp": int(mob.db.xp_reward or 50), "hp": int(mob.db.max_hp or 3),
                "surge": "standard", "tag": area_favor_tag(area_id) if area_id else monster_area_tag(mob)}
    if mob.db.fixed_custom_stats:
        return {"level": int(mob.db.level or 1), "xp": int(mob.db.xp_reward or 0),
                "hp": int(mob.db.max_hp or 1), "dmg": (int(mob.db.dmg_min or 1), int(mob.db.dmg_max or 2)),
                "surge": "custom", "tag": area_favor_tag(area_id) if area_id else monster_area_tag(mob)}
    lvl = max(1, int(getattr(mob.db, "level", 1) or 1))
    surge = classify_surge_tier(mob)
    tag = area_favor_tag(area_id) if area_id else monster_area_tag(mob)
    mob.db.surge_tier = surge
    mob.db.area_favor = tag
    if tag == FAVOR_FIGHTER:
        mob.db.magic_resist = FIGHTER_AREA_MAGIC_RESIST
        mob.db.physical_resist = 0.0
    elif tag == FAVOR_CASTER:
        mob.db.physical_resist = CASTER_AREA_PHYSICAL_RESIST
        mob.db.magic_resist = 0.0
    else:
        mob.db.magic_resist = 0.0
        mob.db.physical_resist = 0.0

    # Keep Levels 1 to 5 Gnosis/starter mobs at their existing 125 to 540 XP and gentle stats.
    if preserve_newbie_l1_5 and lvl <= 5:
        grade_starter_hp(mob)
        limit_monster_damage(mob)
        cur_xp = int(getattr(mob.db, "xp_reward", 0) or 0)
        if cur_xp <= 0:
            mob.db.xp_reward = monster_xp_for_level(lvl, surge)
        return {
            "level": lvl,
            "xp": int(mob.db.xp_reward or 0),
            "hp": int(mob.db.max_hp or 0),
            "surge": surge,
            "tag": tag,
        }

    xp = monster_xp_for_level(lvl, surge)
    hp = monster_hp_for_level(lvl, surge)
    if lvl in STARTER_HP_RANGES and not mob.db.city_guard:
        grade_starter_hp(mob)
        hp = int(mob.db.max_hp)
    lo, hi = monster_damage_for_level(lvl, surge)
    # Heavy armor caster-favored foes hit slightly harder per blow.
    if tag == FAVOR_CASTER:
        lo = max(1, int(round(lo * 1.10)))
        hi = max(lo + 1, int(round(hi * 1.10)))
    cap = monster_hit_cap(lvl)
    if cap is not None and not mob.db.city_guard:
        hi = min(hi, cap)
        lo = min(lo, hi)
    mob.db.holm_warlock_calibrated = False
    if lvl > 40 and not mob.db.city_guard:
        from world import high_combat
        special = high_combat.calibrated_values(mob, lvl, surge)
        if special:
            hp, xp = special
            mob.db.holm_warlock_calibrated = high_combat.archetype(mob) == "warlock"
        if mob.db.hp is not None and int(mob.db.hp) <= 0:
            mob.db.holm_spawn_roll = None
        hp, xp = high_combat.spawn_values(mob, lvl, hp, xp)
    old_max = int(mob.db.max_hp or 0)
    old_hp = mob.db.hp
    new_hp = hp
    if 6 <= lvl <= 9 and old_hp is not None and old_max > 0 and int(old_hp) < old_max:
        # Keep an injured transition monster injured across a reload.
        new_hp = max(1, int(round(hp * int(old_hp) / float(old_max)))) if int(old_hp) > 0 else 0
    mob.db.xp_reward = xp
    mob.db.max_hp = hp
    mob.db.hp = new_hp
    mob.db.damage_min = lo
    mob.db.damage_max = hi
    mob.db.dmg_min = lo
    mob.db.dmg_max = hi
    if 6 <= lvl <= 9:
        mob.db.transition_graded_level = lvl
        mob.db.transition_graded_stats = [lvl, hp, lo, hi]
    return {"level": lvl, "xp": xp, "hp": hp, "dmg": (lo, hi), "surge": surge, "tag": tag}


def ensure_transition_grade(mob) -> None:
    """Grade freshly spawned or evolved Level 6 to 9 monsters before they fight."""
    if mob is None or not hasattr(mob, "db"):
        return
    if mob.db.companion_growth or mob.db.fixed_custom_stats:
        return
    lvl = int(mob.db.level or 1)
    if lvl in STARTER_HP_RANGES:
        if mob.is_typeclass("typeclasses.monsters.Monster", exact=False):
            grade_starter_hp(mob)
        limit_monster_damage(mob)
        return
    if mob.db.city_guard:
        return
    if not 6 <= lvl <= 9:
        if lvl > 40:
            from world import high_combat
            high_combat.migrate(mob)
        limit_monster_damage(mob)
        return
    saved = mob.db.transition_graded_stats
    current = [lvl, int(mob.db.max_hp or 0), int(mob.db.dmg_min or 0), int(mob.db.dmg_max or 0)]
    if saved and list(saved) == current:
        return
    if mob.db.hp is not None and int(mob.db.hp) <= 0:
        return
    grade_monster(mob)


def sync_all_monsters() -> dict:
    """Idempotently grade all live Monster objects in the DB and stamp area tags."""
    from evennia.objects.models import ObjectDB

    graded = 0
    tagged_l1_5 = 0
    for mob in ObjectDB.objects.filter(db_typeclass_path__contains="monsters.Monster"):
        lvl = max(1, int(getattr(mob.db, "level", 1) or 1))
        loc = getattr(mob, "location", None)
        aid = None
        if loc is not None and hasattr(loc, "db"):
            aid = getattr(loc.db, "area_id", None) or getattr(loc.db, "gnosis_area", None)
            if aid:
                loc.db.area_favor = area_favor_tag(aid)
        grade_monster(mob, area_id=aid, preserve_newbie_l1_5=True)
        if lvl <= 5:
            tagged_l1_5 += 1
        else:
            graded += 1
    return {"graded_l6_plus": graded, "tagged_l1_5": tagged_l1_5}
