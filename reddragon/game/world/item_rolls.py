"""
Diablo II style item stat roller for HOLM (Evennia 6.1.0).

Every equipment and loot item in HOLM keeps its imported stats as the
baseline default. On drop, each numeric stat rolls independently inside a
variance band that belongs to the item:

* tight  (+-5% to +-10%):  reliable workhorse gear with little variety.
* medium (+-15% to +-25%): meaningful upgrades on a good roll.
* wide   (+-30% to +-45%): chase, boss, rare, antique and legendary items
  where a top percentile roll becomes a server trophy.

The roll is pure drop RNG. No player skill, crafting, or stat can influence
it. Sources:

* world.content.daran_equipment.DARAN_EQUIPMENT (2,152 items)
* world.content.loot_economy.ITEMS_CATALOG (374 items)

Total: 2,526 items. All units are metric (kg, cm).
"""

from __future__ import annotations

import hashlib
import random
import textwrap
from typing import Any

try:
    from world.content.daran_equipment import DARAN_EQUIPMENT
    from world.content.loot_economy import ITEMS_CATALOG
except ImportError:  # pragma: no cover - fallback when world/ is on sys.path
    from content.daran_equipment import DARAN_EQUIPMENT  # type: ignore
    from content.loot_economy import ITEMS_CATALOG  # type: ignore


LINE_WIDTH = 78

VARIANCE_BANDS: dict[str, tuple[int, int]] = {
    "tight": (5, 10),
    "medium": (15, 25),
    "wide": (30, 45),
}

# Explicit overrides for iconic pieces. Empty by default; the deterministic
# rules below already send every antique and legendary to the wide band.
# Callers may add entries such as {"some_key": "wide"}.
BAND_OVERRIDES: dict[str, str] = {}

# Quality callout thresholds on the 0 to 100 roll percentile.
QUALITY_WORN_BELOW = 15.0
QUALITY_FINE_FROM = 85.0
QUALITY_MASTERWORK_FROM = 95.0
QUALITY_PERFECT_FROM = 99.5

RESISTANCE_PREFIX = "resist_"

_STAT_LABELS: dict[str, str] = {
    "str": "Strength",
    "dex": "Dexterity",
    "con": "Constitution",
    "int": "Intelligence",
    "wis": "Wisdom",
    "cha": "Charisma",
    "spr": "Spirit",
    "epr": "Energy regen",
    "hpr": "Health regen",
    "hpmax": "Max health",
    "spmax": "Max energy",
    "armor": "Armor",
    "min_dmg": "Min damage",
    "max_dmg": "Max damage",
    "damage": "Damage",
    "dodge_bonus": "Dodge",
    "parry_bonus": "Parry",
    "block_bonus": "Block",
    "dodge": "Dodge",
    "parry": "Parry",
    "block": "Block",
    "crit": "Critical",
    "spell_power": "Spell power",
    "heal_power": "Heal power",
    "heal_hp": "Heals health",
    "heal_mana": "Restores energy",
    "mana_regen": "Energy regen",
    "mana_max": "Max energy",
    "health_max": "Max health",
    "spirit": "Spirit",
    "speed": "Speed",
    "stamina": "Stamina",
}


def _stable_hash(text: str) -> int:
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


def _source_of(item_key: str) -> str | None:
    if item_key in DARAN_EQUIPMENT:
        return "daran"
    if item_key in ITEMS_CATALOG:
        return "loot"
    return None


def get_item(item_key: str) -> dict[str, Any]:
    """Return the raw catalog record for an item from either source."""
    source = _source_of(item_key)
    if source == "daran":
        return DARAN_EQUIPMENT[item_key]
    if source == "loot":
        return ITEMS_CATALOG[item_key]
    raise KeyError(f"Unknown item key: {item_key}")


def all_item_keys() -> list[str]:
    """Every item key from both catalogs, DaranMadrox first."""
    return list(DARAN_EQUIPMENT.keys()) + list(ITEMS_CATALOG.keys())


def baseline_stats(item_key: str) -> dict[str, int]:
    """Imported numeric stats, flattened, always the default template.

    Nested resistance dicts become resist_<element> entries.
    """
    item = get_item(item_key)
    flat: dict[str, int] = {}
    for name, value in (item.get("stats") or {}).items():
        if isinstance(value, bool):
            continue
        if isinstance(value, (int, float)):
            flat[name] = int(value)
        elif isinstance(value, dict):
            for sub, sub_value in value.items():
                if isinstance(sub_value, (int, float)) and not isinstance(sub_value, bool):
                    prefix = RESISTANCE_PREFIX if name == "resistances" else f"{name}_"
                    flat[f"{prefix}{sub}"] = int(sub_value)
    return flat


def _is_chase_item(item_key: str, item: dict[str, Any], source: str) -> bool:
    if source == "daran":
        return item.get("item_class") == "antique"
    if item.get("rarity") in ("antique", "legendary"):
        return True
    if item.get("tier_group") == "legendary":
        return True
    if item.get("rarity") == "unidentified":
        return True
    return False


def get_variance_band(item_key: str) -> str:
    """Deterministic band for an item: tight, medium, or wide."""
    item = get_item(item_key)
    override = BAND_OVERRIDES.get(item_key)
    if override in VARIANCE_BANDS:
        return override
    source = _source_of(item_key)
    assert source is not None
    if _is_chase_item(item_key, item, source):
        return "wide"
    bucket = _stable_hash("band:" + item_key) % 100
    if source == "daran":
        if item.get("item_class") == "living":
            # Living gear: mostly medium, a quarter tight.
            return "tight" if bucket < 25 else "medium"
        # Ordinary DaranMadrox gear: mostly tight workhorses, some medium.
        return "medium" if bucket < 30 else "tight"
    tier = item.get("tier_group")
    if tier == "newbie":
        # Newbie gear stays predictable, a few pieces vary more.
        return "medium" if bucket < 15 else "tight"
    # Mid and high common loot: mostly medium, with tight and wide outliers.
    if bucket < 20:
        return "tight"
    if bucket < 85:
        return "medium"
    return "wide"


def get_variance_pct(item_key: str) -> int:
    """Deterministic variance percentage inside the item's band."""
    band = get_variance_band(item_key)
    low, high = VARIANCE_BANDS[band]
    span = high - low + 1
    return low + (_stable_hash("pct:" + item_key) % span)


def _range_for(base: int, pct: int) -> tuple[int, int, int]:
    if base == 0:
        return (0, 0, 0)
    magnitude = abs(base)
    delta = int(round(magnitude * pct / 100.0))
    if delta < 1:
        delta = 1
    low = magnitude - delta
    high = magnitude + delta
    if base > 0:
        low = max(1, low)
        return (low, base, high)
    # Negative base stats (none in the current catalogs) mirror the band.
    return (-high, base, -low)


def get_stat_ranges(item_key: str) -> dict[str, tuple[int, int, int]]:
    """Return {stat: (min_val, baseline_val, max_val)} for every numeric stat."""
    base = baseline_stats(item_key)
    pct = get_variance_pct(item_key)
    ranges = {name: _range_for(value, pct) for name, value in base.items()}
    if "min_dmg" in ranges and "max_dmg" in ranges:
        lo_min, b_min, hi_min = ranges["min_dmg"]
        lo_max, b_max, hi_max = ranges["max_dmg"]
        # Keep the damage window ordered: the lowest possible min damage
        # never exceeds the lowest possible max damage, and likewise at top.
        ranges["min_dmg"] = (min(lo_min, lo_max), b_min, min(hi_min, hi_max))
        ranges["max_dmg"] = (max(lo_min, lo_max), b_max, max(hi_min, hi_max))
    return ranges


def can_roll_perfect(variance_band: str, stat_count: int) -> bool:
    """Perfect is a Diablo II trophy: wide-band items or items with 3+ rolled stats."""
    return variance_band == "wide" or stat_count >= 3


def quality_for_percentile(
    percentile: float,
    variance_band: str | None = None,
    stat_count: int | None = None,
) -> str:
    if percentile >= QUALITY_PERFECT_FROM:
        if (
            variance_band is not None
            and stat_count is not None
            and not can_roll_perfect(variance_band, stat_count)
        ):
            return "Masterwork"
        return "Perfect"
    if percentile >= QUALITY_MASTERWORK_FROM:
        return "Masterwork"
    if percentile >= QUALITY_FINE_FROM:
        return "Fine"
    if percentile < QUALITY_WORN_BELOW:
        return "Worn"
    return "Standard"


def _compute_percentile(
    rolled: dict[str, int], ranges: dict[str, tuple[int, int, int]]
) -> float:
    positions: list[float] = []
    for name, value in rolled.items():
        low, _base, high = ranges[name]
        if high > low:
            positions.append((value - low) / float(high - low))
    if not positions:
        return 50.0
    pct = 100.0 * sum(positions) / len(positions)
    return round(max(0.0, min(100.0, pct)), 2)


def roll_item_instance(item_key: str, rng: random.Random | None = None) -> dict[str, Any]:
    """Roll one dropped instance of an item with pure drop RNG."""
    item = get_item(item_key)
    roller = rng if rng is not None else random.Random()
    ranges = get_stat_ranges(item_key)
    rolled: dict[str, int] = {}
    for name, (low, _base, high) in ranges.items():
        rolled[name] = roller.randint(low, high) if high > low else low
    if "min_dmg" in rolled and "max_dmg" in rolled and rolled["min_dmg"] > rolled["max_dmg"]:
        rolled["min_dmg"], rolled["max_dmg"] = rolled["max_dmg"], rolled["min_dmg"]
    band = get_variance_band(item_key)
    rolled_stat_count = sum(1 for _name, (low, _base, high) in ranges.items() if high > low)
    percentile = _compute_percentile(rolled, ranges)
    quality = quality_for_percentile(percentile, variance_band=band, stat_count=rolled_stat_count)
    return {
        "item_key": item_key,
        "name": item.get("name", item_key),
        "desc": item.get("desc", ""),
        "source": _source_of(item_key),
        "slot": item.get("slot"),
        "weight_kg": item.get("weight_kg"),
        "length_cm": item.get("length_cm"),
        "variance_band": get_variance_band(item_key),
        "variance_pct": get_variance_pct(item_key),
        "baseline_stats": baseline_stats(item_key),
        "stat_ranges": ranges,
        "rolled_stats": rolled,
        "roll_percentile": percentile,
        "quality": quality,
        "roll_seed": roller.randrange(1 << 30),
    }


def stat_label(stat_name: str) -> str:
    if stat_name in _STAT_LABELS:
        return _STAT_LABELS[stat_name]
    if stat_name.startswith(RESISTANCE_PREFIX):
        element = stat_name[len(RESISTANCE_PREFIX):].replace("_", " ")
        return f"{element.capitalize()} resist"
    return stat_name.replace("_", " ").capitalize()


def _rule(char: str = "-") -> str:
    return char * LINE_WIDTH


def _wrap(text: str) -> list[str]:
    lines: list[str] = []
    for paragraph in str(text).split("\n"):
        if paragraph.strip():
            lines.extend(textwrap.wrap(paragraph.strip(), width=LINE_WIDTH) or [""])
    return lines


def _signed(value: int) -> str:
    return f"+{value}" if value > 0 else str(value)


def format_rolled_item_look(instance: dict[str, Any], show_ranges: bool = False) -> str:
    """Crisp 78-character MUD inspection block for a rolled instance."""
    name = str(instance.get("name", instance.get("item_key", "Unknown item")))
    quality = instance.get("quality", "Standard")
    header = name if quality == "Standard" else f"{name} ({quality})"
    band = instance.get("variance_band", "tight")
    pct = instance.get("variance_pct", 0)
    lines: list[str] = [_rule("=")]
    lines.extend(_wrap(header))
    meta = []
    if instance.get("slot"):
        meta.append(f"Slot: {instance['slot']}")
    if instance.get("weight_kg") is not None:
        meta.append(f"Weight: {instance['weight_kg']} kg")
    if instance.get("length_cm") is not None:
        meta.append(f"Length: {instance['length_cm']} cm")
    if meta:
        lines.extend(_wrap(" | ".join(meta)))
    lines.append(_rule("-"))
    lines.extend(_wrap(instance.get("desc", "")))
    rolled = instance.get("rolled_stats", {})
    ranges = instance.get("stat_ranges", {})
    baseline = instance.get("baseline_stats", {})
    if rolled:
        lines.append(_rule("-"))
        for stat, value in rolled.items():
            text = f"  {stat_label(stat)}: {_signed(value)}"
            if show_ranges and stat in ranges:
                low, base, high = ranges[stat]
                text += f"  (range {_signed(low)} to {_signed(high)}, default {_signed(base)})"
            elif stat in baseline and baseline[stat] != value:
                pass
            lines.extend(_wrap(text) if len(text) > LINE_WIDTH else [text])
    if show_ranges:
        lines.append(_rule("-"))
        lines.extend(
            _wrap(
                f"Sage appraisal: {band} variance, up to {pct}% either way. "
                f"Roll quality {instance.get('roll_percentile', 50.0):.1f} of 100."
            )
        )
    lines.append(_rule("="))
    return "\n".join(lines)


def band_breakdown() -> dict[str, int]:
    """Count of items in each variance band across both catalogs."""
    counts = {band: 0 for band in VARIANCE_BANDS}
    for key in all_item_keys():
        counts[get_variance_band(key)] += 1
    return counts


def catalog_counts() -> dict[str, int]:
    return {
        "daran": len(DARAN_EQUIPMENT),
        "loot": len(ITEMS_CATALOG),
        "total": len(DARAN_EQUIPMENT) + len(ITEMS_CATALOG),
    }
