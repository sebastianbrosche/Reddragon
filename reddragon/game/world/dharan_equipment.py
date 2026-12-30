"""
Dharan (DaranMadrox) Islands of Myth Equipment Registry for HOLM.

Normalizes all 2,152 equipment pieces from the local DaranMadrox mirror
(world.content.daran_equipment.DARAN_EQUIPMENT: 2,128 distinct eqstats rows
across 34 sections plus 24 named pieces from eqs_daran.txt) into:

1. Authentic Islands of Myth wear slots with full paired/split left-right
   support (left_foot/right_foot/feet, left_leg/right_leg/legs,
   left_arm/right_arm/arms, left_hand/right_hand/hands,
   left_finger/right_finger/finger), plus distinct eyes and neck slots and
   explicit multi-slot coverage tuples for all 100 multislot items.
2. Normalized HOLM stat dictionaries with guaranteed keys:
   sp_regen, hp_regen, ep_regen, int, wis, str, dex, con, cha, ac,
   spellpower, tier (plus preserved resistances, weapon damage, and
   special_effects).
3. Top-slot lookup helpers (get_all_dharan_items, get_items_by_slot,
   get_top_slot_items) for INT, WIS, and SP-regen BiS loadout assembly.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

from world.content.daran_equipment import DARAN_EQUIPMENT, SOURCE_STATS

# Authentic IoM normalized wear slots (single, paired/split, weapon, utility).
SINGLE_BODY_SLOTS: tuple[str, ...] = (
    "head",
    "eyes",
    "neck",
    "cloak",
    "amulet",
    "torso",
    "belt",
)

PAIRED_SLOT_GROUPS: dict[str, tuple[str, str, str]] = {
    # group_name: (left_slot, right_slot, paired_or_either_slot)
    "arms": ("left_arm", "right_arm", "arms"),
    "hands": ("left_hand", "right_hand", "hands"),
    "fingers": ("left_finger", "right_finger", "finger"),
    "legs": ("left_leg", "right_leg", "legs"),
    "feet": ("left_foot", "right_foot", "feet"),
}

# For fingers, a "finger" item occupies ONE finger (left or right).
# For arms/hands/legs/feet, a paired item occupies BOTH left and right.
PAIR_OCCUPIES_BOTH: frozenset[str] = frozenset({"arms", "hands", "legs", "feet"})

WEAPON_SLOTS: tuple[str, ...] = ("weapon", "shield", "offhand")
UTILITY_SLOTS: tuple[str, ...] = ("multislot", "trinket", "potion")

NORMALIZED_SLOTS: tuple[str, ...] = (
    SINGLE_BODY_SLOTS
    + (
        "left_arm",
        "right_arm",
        "arms",
        "left_hand",
        "right_hand",
        "hands",
        "left_finger",
        "right_finger",
        "finger",
        "left_leg",
        "right_leg",
        "legs",
        "left_foot",
        "right_foot",
        "feet",
    )
    + WEAPON_SLOTS
    + UTILITY_SLOTS
)

# Canonical 19 wearable body + combat slots for a full BiS loadout.
CANONICAL_LOADOUT_SLOTS: tuple[str, ...] = (
    "head",
    "eyes",
    "neck",
    "cloak",
    "amulet",
    "torso",
    "left_arm",
    "right_arm",
    "left_hand",
    "right_hand",
    "left_finger",
    "right_finger",
    "belt",
    "left_leg",
    "right_leg",
    "left_foot",
    "right_foot",
    "weapon",
    "shield",
)

# Map original DaranMadrox daran_section -> normalized slot.
SECTION_TO_NORMALIZED_SLOT: dict[str, str] = {
    "head": "head",
    "eyes": "eyes",
    "neck": "neck",
    "cloak": "cloak",
    "amulet": "amulet",
    "torso": "torso",
    "belt": "belt",
    "arms": "arms",
    "larm": "left_arm",
    "rarm": "right_arm",
    "hands": "hands",
    "lhand": "left_hand",
    "rhand": "right_hand",
    "finger": "finger",
    "lfinger": "left_finger",
    "rfinger": "right_finger",
    "legs": "legs",
    "lleg": "left_leg",
    "rleg": "right_leg",
    "feet": "feet",
    "foot": "feet",
    "lfoot": "left_foot",
    "rfoot": "right_foot",
    "slashing": "weapon",
    "blunt": "weapon",
    "piercing": "weapon",
    "whipping": "weapon",
    "shield": "shield",
    "multislot": "multislot",
    "general": "trinket",
    "gaccessory": "trinket",
    "gmastery": "trinket",
    "raceleader": "trinket",
    "potions": "potion",
}

WEAPON_SECTIONS: frozenset[str] = frozenset({"slashing", "blunt", "piercing", "whipping"})

# Aliases accepted by get_items_by_slot (legacy 14-slot names and spaced forms).
SLOT_ALIASES: dict[str, str] = {
    "helm": "head",
    "chest": "torso",
    "body": "torso",
    "bracers": "arms",
    "gloves": "hands",
    "ring": "finger",
    "boots": "feet",
    "foot": "feet",
    "larm": "left_arm",
    "rarm": "right_arm",
    "lhand": "left_hand",
    "rhand": "right_hand",
    "lfinger": "left_finger",
    "rfinger": "right_finger",
    "lleg": "left_leg",
    "rleg": "right_leg",
    "lfoot": "left_foot",
    "rfoot": "right_foot",
    "left_boot": "left_foot",
    "right_boot": "right_foot",
    "left_legging": "left_leg",
    "right_legging": "right_leg",
    "left_ring": "left_finger",
    "right_ring": "right_finger",
    "left_wrist": "left_arm",
    "right_wrist": "right_arm",
    "left_glove": "left_hand",
    "right_glove": "right_hand",
    "potions": "potion",
}

# Explicit slot coverage for all 100 DaranMadrox multislot items.
MULTISLOT_COVERAGE: dict[str, tuple[str, ...]] = {
    "amons_demon_armor": ("torso", "arms", "legs"),
    "ancient_robes_of_the_vampire": ("head", "neck", "cloak", "torso", "arms", "hands", "legs"),
    "ancient_wrappings": ("head", "neck", "torso", "arms", "hands", "legs", "feet"),
    "anubian_deathmask": ("head", "neck"),
    "barons_battlesuit": ("torso", "arms", "legs"),
    "black_gloves_of_sight": ("hands", "finger"),
    "black_leather_gloves_chest": ("hands", "finger"),
    "black_squid_tentacle": ("left_arm", "left_hand"),
    "bronze_battle_harness": ("neck", "torso", "arms", "legs"),
    "cap_of_visions": ("head", "neck"),
    "ceremonial_wrappings": ("head", "eyes"),
    "chainmail_chest": ("torso", "arms", "belt"),
    "chainmail_coif": ("head", "neck"),
    "chainmail_leggings_chest": ("legs", "feet"),
    "clean_white_apron": ("belt", "legs"),
    "clean_white_apron_chest": ("belt", "legs"),
    "coral_gauntlets": ("arms", "hands"),
    "court_robes": ("torso", "arms", "legs"),
    "cow_hide_suit": ("cloak", "torso", "arms", "legs"),
    "damien_the_protector": ("right_arm", "right_hand", "right_finger"),
    "darian_the_destroyer": ("left_arm", "left_hand", "left_finger"),
    "dark_leopard_hide": ("head", "torso"),
    "dark_plate_suit": ("head", "neck", "cloak", "torso", "arms", "belt", "legs", "feet"),
    "deer_cloak": ("head", "neck", "cloak"),
    "demon_skin_suit": ("cloak", "torso", "arms", "hands", "legs"),
    "dog_head_of_cerberus": ("head", "neck"),
    "dragon_skin_suit": ("neck", "amulet", "torso", "belt", "legs", "feet"),
    "dull_brown_robe": ("torso", "legs"),
    "eagle_boots": ("legs", "feet"),
    "eel_skin_suit": ("neck", "torso", "arms", "legs"),
    "elven_chainmail_suit": ("head", "neck", "torso", "arms", "legs"),
    "elvish_robes": ("torso", "legs"),
    "emperor_shihuang_royal_robe": ("torso", "arms", "legs"),
    "fancy_black_tuxedo": ("neck", "torso", "arms", "legs"),
    "frankensteins_hooded_cloak": ("head", "cloak"),
    "full_plate_battlesuit": ("head", "neck", "torso", "arms", "hands", "legs", "feet"),
    "giant_tunic": ("torso", "arms", "legs"),
    "glimmering_evening_dress": ("torso", "legs"),
    "glove_of_souls": ("right_hand",),
    "gnosis_armor": ("neck", "torso", "legs"),
    "green_robe_of_raena": ("torso", "belt"),
    "green_robes": ("torso", "arms"),
    "green_robes_chest": ("torso", "arms"),
    "green_squid_tentacle": ("right_leg", "right_foot"),
    "grey_robes": ("torso", "arms", "legs"),
    "grey_robes_of_the_prisoner": ("cloak", "arms", "legs"),
    "grey_squid_tentacle": ("left_leg", "left_foot"),
    "halloween_tuxedo": ("torso", "arms", "legs"),
    "helm_of_vannheim": ("head", "eyes", "neck"),
    "hobbes_head": ("head", "eyes"),
    "horns_of_gore": ("head", "eyes"),
    "huge_black_scalemail_tunic": ("torso", "belt"),
    "leather_jerkin_chest_3": ("torso", "arms"),
    "lion_head_of_cerberus": ("head", "neck"),
    "long_grey_robes": ("torso", "arms", "legs"),
    "long_red_robes": ("torso", "arms", "legs"),
    "long_red_robes_chest": ("torso", "arms", "legs"),
    "long_white_robe": ("torso", "arms", "legs"),
    "mithril_battlesuit": ("head", "torso", "arms", "legs"),
    "mithril_leg_protectors": ("legs", "feet"),
    "mithril_suit_of_dragon_slayer": ("torso", "arms", "hands", "legs"),
    "mummified_wrappings": ("eyes", "cloak", "belt"),
    "nimrodels_robes": ("torso", "arms"),
    "old_ceremonial_robe": ("torso", "legs"),
    "platemail_war_armor": ("torso", "arms", "hands", "legs", "feet"),
    "red_armani_suit": ("torso", "arms", "legs"),
    "riveted_shoulder_pad": ("neck", "arms"),
    "robe_of_the_high_priest": ("torso", "arms"),
    "robes_of_an_abjurer": ("torso", "arms"),
    "robes_of_the_priest": ("cloak", "torso"),
    "rotting_robes_of_the_wraith": ("head", "eyes", "neck", "cloak", "torso", "arms", "legs"),
    "royal_guard_chainmail": ("torso", "arms", "legs"),
    "royal_guard_chainmail_chest": ("torso", "arms", "legs"),
    "shimmering_white_robe": ("head", "torso"),
    "shiny_steel_chainmail": ("torso", "arms", "legs"),
    "shiny_steel_helmet": ("head", "neck"),
    "silken_gown": ("torso", "arms", "legs"),
    "skull_of_displacement_beast": ("head", "neck"),
    "small_warhide": ("torso", "arms", "legs"),
    "steel_wool_fleece": ("torso", "arms", "legs"),
    "stone_cold_suit_of_armor": ("torso", "arms", "legs"),
    "stone_cold_suit_of_armor_chest": ("torso", "arms", "legs"),
    "suit_of_chainmail": ("torso",),
    "suit_of_chainmail_chest": ("torso",),
    "suit_of_feathers": ("torso", "amulet"),
    "suit_of_full_platemail_armor": ("head", "neck", "torso", "arms", "legs", "feet"),
    "suit_of_platemail_armor": ("head", "neck", "torso", "arms", "legs", "feet"),
    "suit_of_skin": ("torso", "arms", "legs"),
    "suit_of_synchronicity": ("torso", "arms", "legs"),
    "thick_white_smock": ("torso", "belt"),
    "three_piece_suit": ("neck", "torso", "arms", "legs"),
    "torgs_armor": ("torso", "arms", "legs"),
    "torn_robes_of_the_zombie": ("head", "neck", "torso", "arms", "hands", "legs"),
    "torturers_thumb_screws": ("finger",),
    "war_helmet": ("head", "neck"),
    "white_robes_of_a_healer": ("torso", "arms"),
    "wizards_robes": ("torso", "arms"),
    "wolf_head_of_cerberus": ("head", "neck"),
    "wolfhide_suit": ("torso", "arms", "legs", "neck", "belt"),
    "wyvernskin_gloves": ("arms", "hands"),
}

# Caster special-effect keywords that contribute to normalized spellpower.
_SPELLPOWER_PATTERNS: tuple[tuple[re.Pattern[str], float], ...] = (
    (re.compile(r"\bquick\s+chant\s*\+?(\d+)", re.I), 3.0),
    (re.compile(r"\bhigh\s+energy\s+focus\s*\+?(\d+)", re.I), 3.5),
    (re.compile(r"\bmastery\s+of\s+\w+\s*\+?(\d+)", re.I), 3.0),
    (re.compile(r"\bevocation\s*\+?(\d+)", re.I), 3.0),
    (re.compile(r"\bcasting(?:\s+efficiency)?\s*\+?(\d+)", re.I), 2.5),
    (re.compile(r"\benhance\s+\w+\s*\+?(\d+)", re.I), 2.5),
    (re.compile(r"\bstrand\s+weaving\s*\+?(\d+)", re.I), 3.5),
    (re.compile(r"\ball\s+skills\s*\+?(\d+)", re.I), 3.0),
    (re.compile(r"\b(?:heal|healing|abjuration|elemental|spell)\s*\+?(\d+)", re.I), 2.0),
)

_SPELLPOWER_FLAG_KEYWORDS: tuple[tuple[str, int], ...] = (
    ("freecast", 8),
    ("instacast", 8),
    ("+dmg spells", 10),
    ("boosts", 5),
    ("dmg boost", 6),
    ("healing boost", 6),
)


def to_wear_slot(slot_name: str) -> str:
    """Convert a Dharan underscore slot key to HOLM's spaced wear slot name."""
    from typeclasses.items import normalize_slot_name
    return normalize_slot_name(slot_name)


def _tier_from_level_tier(level_tier: int) -> int:
    """Map Daran level_tier (1..1000) to HOLM gear tier 1..6."""
    if level_tier <= 80:
        return 1
    if level_tier <= 200:
        return 2
    if level_tier <= 360:
        return 3
    if level_tier <= 560:
        return 4
    if level_tier <= 780:
        return 5
    return 6


def _compute_spellpower(raw_stats: dict[str, Any]) -> int:
    """Derive normalized spellpower from caster special effects and stats."""
    sp = 0.0
    effects = raw_stats.get("special_effects") or []
    for eff in effects:
        text = str(eff)
        matched_num = False
        for pat, weight in _SPELLPOWER_PATTERNS:
            m = pat.search(text)
            if m:
                sp += int(m.group(1)) * weight
                matched_num = True
        if not matched_num:
            low = text.lower()
            for kw, bonus in _SPELLPOWER_FLAG_KEYWORDS:
                if kw in low:
                    sp += bonus
    # Subtle baseline spellpower from pure caster stat synergy (INT/WIS/SPR).
    int_val = int(raw_stats.get("int", 0) or 0)
    wis_val = int(raw_stats.get("wis", 0) or 0)
    spr_val = int(raw_stats.get("spr", 0) or 0)
    if int_val > 0 or wis_val > 0 or spr_val > 0:
        sp += max(int_val, wis_val) * 0.5 + spr_val * 0.25
    return int(round(sp))


def _resolve_normalized_slot(key: str, rec: dict[str, Any]) -> str:
    """Return normalized slot preserving paired/split left-right slots."""
    sec = str(rec.get("daran_section") or "").strip().lower()
    if sec in SECTION_TO_NORMALIZED_SLOT:
        return SECTION_TO_NORMALIZED_SLOT[sec]
    legacy = str(rec.get("slot") or "trinket").strip().lower()
    return SLOT_ALIASES.get(legacy, legacy if legacy in NORMALIZED_SLOTS else "trinket")


def _resolve_covers_slots(key: str, norm_slot: str) -> tuple[str, ...]:
    """Return the canonical slots occupied when this item is worn."""
    if norm_slot == "multislot":
        return MULTISLOT_COVERAGE.get(key, ("torso",))
    if norm_slot in PAIR_OCCUPIES_BOTH:
        left_s, right_s, _ = PAIRED_SLOT_GROUPS[norm_slot]
        return (left_s, right_s)
    return (norm_slot,)


def _normalize_record(key: str, rec: dict[str, Any]) -> dict[str, Any]:
    """Convert one DARAN_EQUIPMENT entry into a normalized Dharan record."""
    raw_stats = dict(rec.get("stats") or {})
    level_tier = int(rec.get("level_tier") or 10)
    tier = _tier_from_level_tier(level_tier)
    norm_slot = _resolve_normalized_slot(key, rec)
    covers = _resolve_covers_slots(key, norm_slot)
    sec = str(rec.get("daran_section") or "").strip().lower()

    stats: dict[str, Any] = {
        "sp_regen": int(raw_stats.get("spr", 0) or 0),
        "hp_regen": int(raw_stats.get("hpr", 0) or 0),
        "ep_regen": int(raw_stats.get("epr", 0) or 0),
        "int": int(raw_stats.get("int", 0) or 0),
        "wis": int(raw_stats.get("wis", 0) or 0),
        "str": int(raw_stats.get("str", 0) or 0),
        "dex": int(raw_stats.get("dex", 0) or 0),
        "con": int(raw_stats.get("con", 0) or 0),
        "cha": int(raw_stats.get("cha", 0) or 0),
        "ac": int(raw_stats.get("armor", 0) or 0),
        "spellpower": _compute_spellpower(raw_stats),
        "tier": tier,
    }
    if raw_stats.get("spmax"):
        stats["sp_max"] = int(raw_stats["spmax"])
    if raw_stats.get("hpmax"):
        stats["hp_max"] = int(raw_stats["hpmax"])
    if raw_stats.get("min_dmg") or raw_stats.get("max_dmg"):
        stats["min_dmg"] = int(raw_stats.get("min_dmg", 0) or 0)
        stats["max_dmg"] = int(raw_stats.get("max_dmg", 0) or 0)
    if raw_stats.get("resistances"):
        stats["resistances"] = dict(raw_stats["resistances"])
    if raw_stats.get("special_effects"):
        stats["special_effects"] = list(raw_stats["special_effects"])
    for bonus_key in ("parry_bonus", "dodge_bonus", "block_bonus"):
        if raw_stats.get(bonus_key):
            stats[bonus_key] = int(raw_stats[bonus_key])

    is_paired_side = norm_slot.startswith("left_") or norm_slot.startswith("right_")
    return {
        "key": key,
        "name": str(rec.get("name") or key),
        "slot": norm_slot,
        "legacy_slot": str(rec.get("slot") or "trinket"),
        "covers_slots": covers,
        "is_paired_side": is_paired_side,
        "is_pair_item": norm_slot in PAIR_OCCUPIES_BOTH,
        "daran_section": sec,
        "weapon_type": sec if sec in WEAPON_SECTIONS else None,
        "item_class": str(rec.get("item_class") or "ordinary"),
        "zero_durability_preserves_traits": bool(
            rec.get("zero_durability_preserves_traits", False)
        ),
        "level_tier": level_tier,
        "tier": tier,
        "weight_kg": float(rec.get("weight_kg") or 0.5),
        "value_silver": int(rec.get("value_silver") or 0),
        "source_mob_hint": str(rec.get("source_mob_hint") or ""),
        "desc": str(rec.get("desc") or ""),
        "stats": stats,
    }


@lru_cache(maxsize=1)
def _build_registry() -> dict[str, dict[str, Any]]:
    return {key: _normalize_record(key, rec) for key, rec in DARAN_EQUIPMENT.items()}


def normalize_slot_name(slot: str) -> str:
    """Normalize a user or caller slot string into a canonical slot name."""
    cleaned = re.sub(r"[\s\-]+", "_", str(slot or "").strip().lower())
    return SLOT_ALIASES.get(cleaned, cleaned)


def get_all_dharan_items() -> dict[str, dict[str, Any]]:
    """Return all 2,152 normalized Dharan/IoM equipment items keyed by item key."""
    return _build_registry()


def get_dharan_item(key: str) -> dict[str, Any] | None:
    """Return a single normalized Dharan item by key, or None."""
    return _build_registry().get(key)


def get_items_by_slot(
    slot: str,
    include_compatible: bool = False,
) -> list[dict[str, Any]]:
    """
    Return normalized Dharan items matching a slot.

    Accepts canonical normalized slots (left_foot, right_foot, feet, eyes,
    neck, etc.), spaced forms ("left foot"), and legacy aliases (boots, helm,
    chest, gloves, bracers, ring).

    When include_compatible=True:
    - left_finger / right_finger also include either-hand "finger" items.
    - paired groups (arms, hands, legs, feet) also include their left/right
      split pieces.
    - finger also includes left_finger and right_finger items.
    """
    target = normalize_slot_name(slot)
    reg = _build_registry()
    if not include_compatible:
        return [item for item in reg.values() if item["slot"] == target]

    allowed: set[str] = {target}
    for group_name, (left_s, right_s, pair_s) in PAIRED_SLOT_GROUPS.items():
        if target == pair_s:
            allowed.update({left_s, right_s, pair_s})
        elif target in (left_s, right_s) and pair_s == "finger":
            allowed.add("finger")
    return [item for item in reg.values() if item["slot"] in allowed]


def _score_item_for_focus(item: dict[str, Any], stat_focus: str) -> tuple[float, int, int, int]:
    """Deterministic ranking key for an item under int, wis, or sp_regen focus."""
    s = item["stats"]
    focus = stat_focus.lower().strip()
    if focus == "int":
        # Top-slot caster INT sets value both INT and SP regen heavily.
        primary = s["int"] * 1.35 + s["sp_regen"] * 1.15 + s["spellpower"] * 0.25 + s["wis"] * 0.10
        return (round(primary, 3), s["int"], s["sp_regen"], s["spellpower"])
    if focus == "wis":
        primary = s["wis"] * 1.35 + s["sp_regen"] * 1.15 + s["spellpower"] * 0.25 + s["int"] * 0.10
        return (round(primary, 3), s["wis"], s["sp_regen"], s["spellpower"])
    if focus in ("sp_regen", "spr", "regen"):
        primary = s["sp_regen"] * 2.0 + max(s["int"], s["wis"]) * 0.55 + s["spellpower"] * 0.20
        return (round(primary, 3), s["sp_regen"], max(s["int"], s["wis"]), s["spellpower"])
    raise ValueError(f"Unsupported stat_focus: {stat_focus!r}. Expected 'int', 'wis', or 'sp_regen'.")


def _sum_stats(items: list[dict[str, Any]]) -> dict[str, int]:
    keys = (
        "sp_regen",
        "hp_regen",
        "ep_regen",
        "int",
        "wis",
        "str",
        "dex",
        "con",
        "cha",
        "ac",
        "spellpower",
    )
    totals = {k: 0 for k in keys}
    for it in items:
        s = it["stats"]
        for k in keys:
            totals[k] += int(s.get(k, 0) or 0)
    return totals


def get_top_slot_items(
    stat_focus: str = "int",
    limit_per_slot: int = 5,
    include_multislot: bool = False,
) -> dict[str, Any]:
    """
    Return top-ranked Dharan items per normalized slot plus an optimal
    non-overlapping BiS loadout comparing paired left+right pieces against
    combined pair items (arms, hands, fingers, legs, feet).

    Args:
        stat_focus: "int", "wis", or "sp_regen".
        limit_per_slot: Max ranked items to return per slot (default 5).
        include_multislot: Include top multislot suit benchmarks when True.
    """
    focus = stat_focus.lower().strip()
    if focus not in ("int", "wis", "sp_regen", "spr", "regen"):
        raise ValueError(f"Unsupported stat_focus: {stat_focus!r}. Expected 'int', 'wis', or 'sp_regen'.")

    reg = _build_registry()
    by_slot: dict[str, list[dict[str, Any]]] = {s: [] for s in NORMALIZED_SLOTS}
    for item in reg.values():
        by_slot.setdefault(item["slot"], []).append(item)

    ranked_by_slot: dict[str, list[dict[str, Any]]] = {}
    for slot_name, items in by_slot.items():
        if slot_name in ("potion", "trinket"):
            continue
        if slot_name == "multislot" and not include_multislot:
            continue
        ranked = sorted(
            items,
            key=lambda it: (_score_item_for_focus(it, focus), it["name"]),
            reverse=True,
        )
        ranked_by_slot[slot_name] = ranked[:limit_per_slot]

    # Assemble legal non-overlapping BiS loadout across single + paired + weapon slots.
    recommended_loadout: dict[str, dict[str, Any]] = {}
    paired_decisions: dict[str, dict[str, Any]] = {}

    for slot_name in SINGLE_BODY_SLOTS + ("weapon", "shield"):
        top_list = ranked_by_slot.get(slot_name) or []
        if top_list:
            recommended_loadout[slot_name] = top_list[0]

    # Compare split left+right vs paired item for arms, hands, legs, feet.
    for group_name in ("arms", "hands", "legs", "feet"):
        left_s, right_s, pair_s = PAIRED_SLOT_GROUPS[group_name]
        best_left = (ranked_by_slot.get(left_s) or [None])[0]
        best_right = (ranked_by_slot.get(right_s) or [None])[0]
        best_pair = (ranked_by_slot.get(pair_s) or [None])[0]

        split_score = (
            (_score_item_for_focus(best_left, focus)[0] if best_left else 0.0)
            + (_score_item_for_focus(best_right, focus)[0] if best_right else 0.0)
        )
        pair_score = _score_item_for_focus(best_pair, focus)[0] if best_pair else 0.0

        if split_score >= pair_score and best_left and best_right:
            recommended_loadout[left_s] = best_left
            recommended_loadout[right_s] = best_right
            winner = "split_left_right"
        elif best_pair:
            recommended_loadout[pair_s] = best_pair
            winner = "combined_pair"
        else:
            winner = "none"

        paired_decisions[group_name] = {
            "winner": winner,
            "split_score": round(split_score, 2),
            "pair_score": round(pair_score, 2),
            "best_left": best_left["key"] if best_left else None,
            "best_right": best_right["key"] if best_right else None,
            "best_pair": best_pair["key"] if best_pair else None,
        }

    # Fingers: each finger slot accepts its side-specific ring OR any generic "finger" ring.
    finger_pool_left = sorted(
        by_slot.get("left_finger", []) + by_slot.get("finger", []),
        key=lambda it: (_score_item_for_focus(it, focus), it["name"]),
        reverse=True,
    )
    finger_pool_right = sorted(
        by_slot.get("right_finger", []) + by_slot.get("finger", []),
        key=lambda it: (_score_item_for_focus(it, focus), it["name"]),
        reverse=True,
    )
    if finger_pool_left:
        left_ring = finger_pool_left[0]
        recommended_loadout["left_finger"] = left_ring
        # Pick distinct second ring if available (two identical generic rings allowed in IoM,
        # but distinct top-2 avoids duplicate-key confusion in loadout dicts).
        right_ring = next(
            (r for r in finger_pool_right if r["key"] != left_ring["key"]),
            finger_pool_right[0] if finger_pool_right else None,
        )
        if right_ring:
            recommended_loadout["right_finger"] = right_ring
        paired_decisions["fingers"] = {
            "winner": "dual_finger",
            "best_left": left_ring["key"],
            "best_right": right_ring["key"] if right_ring else None,
        }

    loadout_items = list(recommended_loadout.values())
    totals = _sum_stats(loadout_items)

    result: dict[str, Any] = {
        "stat_focus": focus,
        "per_slot": ranked_by_slot,
        "recommended_loadout": recommended_loadout,
        "loadout_item_count": len(loadout_items),
        "loadout_totals": totals,
        "paired_vs_single_decisions": paired_decisions,
    }
    if include_multislot:
        result["multislot_benchmarks"] = ranked_by_slot.get("multislot", [])
    return result


def get_paired_slot_coverage() -> dict[str, dict[str, int]]:
    """Return item counts for each paired left/right slot group."""
    reg = _build_registry()
    counts: dict[str, int] = {}
    for item in reg.values():
        counts[item["slot"]] = counts.get(item["slot"], 0) + 1

    out: dict[str, dict[str, int]] = {}
    for group_name, (left_s, right_s, pair_s) in PAIRED_SLOT_GROUPS.items():
        l_n = counts.get(left_s, 0)
        r_n = counts.get(right_s, 0)
        p_n = counts.get(pair_s, 0)
        out[group_name] = {
            "left_slot": l_n,
            "right_slot": r_n,
            "pair_slot": p_n,
            "total": l_n + r_n + p_n,
        }
    return out


def get_dharan_catalog_summary() -> dict[str, Any]:
    """Return full audit summary of the normalized Dharan equipment registry."""
    reg = _build_registry()
    slot_counts: dict[str, int] = {}
    tier_counts: dict[int, int] = {t: 0 for t in range(1, 7)}
    sp_regen_items = 0
    int_items = 0
    wis_items = 0
    for item in reg.values():
        slot_counts[item["slot"]] = slot_counts.get(item["slot"], 0) + 1
        tier_counts[item["tier"]] = tier_counts.get(item["tier"], 0) + 1
        if item["stats"]["sp_regen"] > 0:
            sp_regen_items += 1
        if item["stats"]["int"] > 0:
            int_items += 1
        if item["stats"]["wis"] > 0:
            wis_items += 1

    return {
        "total_items": len(reg),
        "source_stats": dict(SOURCE_STATS),
        "normalized_slot_count": len(slot_counts),
        "slot_counts": dict(sorted(slot_counts.items())),
        "paired_slot_coverage": get_paired_slot_coverage(),
        "tier_counts": tier_counts,
        "items_with_sp_regen": sp_regen_items,
        "items_with_int": int_items,
        "items_with_wis": wis_items,
        "multislot_coverage_mapped": len(MULTISLOT_COVERAGE),
    }
