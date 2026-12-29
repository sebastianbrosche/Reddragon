"""
HOLM v4.0 Loot Economy, Item Compendium, and Drop Tables.

Global vs. Niche Rule (Sebastian's architecture lock):
  - Global systems: copper/silver/gold conversion (100 copper = 1 silver,
    100 silver = 1 gold), smooth coin drop curves across levels 1 to 100,
    repair sinks, Moon-Silt safety valves, ordinary / Living / Antique item
    identities, and 0-durability Living gear protection.
  - Niche systems: quirky or rule-bending item mechanics live strictly on
    specific memorable named Antiques and Legendaries, never as global
    world rules.

Capital city: Valenholm.
All measurements use metric units (kg, m, cm).
"""

from __future__ import annotations

import copy
import random
from typing import Any

# ---------------------------------------------------------------------------
# Currency Constants (Global)
# ---------------------------------------------------------------------------

COPPER_PER_SILVER = 100
SILVER_PER_GOLD = 100
COPPER_PER_GOLD = COPPER_PER_SILVER * SILVER_PER_GOLD

TIER_MULTIPLIERS = {
    "vermin": 0.55,
    "normal": 1.0,
    "champion": 1.8,
    "elite": 3.2,
    "boss": 6.0,
    "anchor_boss": 10.0,
}

# ---------------------------------------------------------------------------
# Moon-Silt Economy Policy (Global)
# ---------------------------------------------------------------------------

NEWBIE_MAX_LEVEL = 15
MOON_SILT_DAILY_HIGH_RATE_CAP = 20
MOON_SILT_HIGH_DROP_RATE = 0.25
MOON_SILT_LOW_DROP_RATE = 0.05
MOON_SILT_NPC_FLOOR_SILVER = 15
MOON_SILT_NPC_FLOOR_COPPER = MOON_SILT_NPC_FLOOR_SILVER * COPPER_PER_SILVER
MOON_SILT_EMERGENCY_WEEKLY_CAP = 5
MOON_SILT_EMERGENCY_PRICE_SILVER = 45
MOON_SILT_EMERGENCY_PRICE_COPPER = MOON_SILT_EMERGENCY_PRICE_SILVER * COPPER_PER_SILVER
MOON_SILT_WASHES_AT_SUBMERSION = True


def copper_to_coins(total_copper: int) -> dict[str, int]:
    """Convert raw copper into gold, silver, and copper denominations."""
    amount = max(0, int(total_copper))
    gold = amount // COPPER_PER_GOLD
    rem = amount % COPPER_PER_GOLD
    silver = rem // COPPER_PER_SILVER
    copper = rem % COPPER_PER_SILVER
    return {
        "gold": gold,
        "silver": silver,
        "copper": copper,
        "total_copper": amount,
    }


def coins_to_copper(gold: int = 0, silver: int = 0, copper: int = 0) -> int:
    """Convert gold, silver, and copper counts into total copper."""
    return max(
        0,
        int(gold) * COPPER_PER_GOLD
        + int(silver) * COPPER_PER_SILVER
        + int(copper),
    )


def format_coins(total_copper: int) -> str:
    """Return a clean human-readable coin string."""
    parts = copper_to_coins(total_copper)
    tokens = []
    if parts["gold"]:
        tokens.append(f"{parts['gold']}g")
    if parts["silver"]:
        tokens.append(f"{parts['silver']}s")
    if parts["copper"] or not tokens:
        tokens.append(f"{parts['copper']}c")
    return " ".join(tokens)


def _clamp_level(level: int) -> int:
    return max(1, min(100, int(level)))


def base_coin_drop_copper(level: int) -> float:
    """Smooth quadratic copper baseline for levels 1 to 100 (no exponential blowup)."""
    lvl = _clamp_level(level)
    return 12.0 + (4.5 * lvl) + (0.62 * (lvl ** 2))


def roll_coin_drop(
    level: int,
    tier: str = "normal",
    rng: random.Random | None = None,
) -> dict[str, Any]:
    """
    Roll a copper/silver/gold coin drop for a monster kill.

    Returns a dict with gold, silver, copper, total_copper, formatted, level, and tier.
    """
    if tier not in TIER_MULTIPLIERS:
        raise ValueError(f"Unknown coin drop tier: {tier!r}")
    gen = rng if rng is not None else random
    lvl = _clamp_level(level)
    mult = TIER_MULTIPLIERS[tier]
    base = base_coin_drop_copper(lvl) * mult
    variance = gen.uniform(0.80, 1.20)
    total_copper = max(1, int(round(base * variance)))
    result = copper_to_coins(total_copper)
    result["formatted"] = format_coins(total_copper)
    result["level"] = lvl
    result["tier"] = tier
    return result


# ---------------------------------------------------------------------------
# Moon-Silt Safety Valves (Global)
# ---------------------------------------------------------------------------

def moon_crystal_drop_chance(is_newbie_eligible: bool, daily_crystals_found: int = 0) -> float:
    """
    Return the drop probability for a Moon Crystal.
    Newbie-eligible characters (Lv 1 to 15, Prestige 0) get 25% for the first
    20 crystals per day, then 5% thereafter. Non-eligible characters get 0%.
    """
    if not is_newbie_eligible:
        return 0.0
    found = max(0, int(daily_crystals_found))
    if found < MOON_SILT_DAILY_HIGH_RATE_CAP:
        return MOON_SILT_HIGH_DROP_RATE
    return MOON_SILT_LOW_DROP_RATE


def roll_moon_crystal(
    is_newbie_eligible: bool,
    daily_crystals_found: int = 0,
    rng: random.Random | None = None,
) -> dict[str, Any]:
    """Roll whether a kill yields a Moon Crystal (crushable into Moon-Silt)."""
    gen = rng if rng is not None else random
    chance = moon_crystal_drop_chance(is_newbie_eligible, daily_crystals_found)
    dropped = chance > 0.0 and gen.random() < chance
    return {
        "dropped": dropped,
        "item_key": "moon_crystal" if dropped else None,
        "chance": chance,
        "daily_crystals_found_after": int(daily_crystals_found) + (1 if dropped else 0),
        "rate_tier": (
            "ineligible"
            if not is_newbie_eligible
            else ("high_25pct" if int(daily_crystals_found) < MOON_SILT_DAILY_HIGH_RATE_CAP else "capped_5pct")
        ),
    }


def sell_moon_silt_to_npc(quantity: int) -> dict[str, Any]:
    """
    Valenholm Tide Factor buys Moon-Silt at the guaranteed minimum price floor
    so newbies never face a dead market.
    """
    qty = max(0, int(quantity))
    total_copper = qty * MOON_SILT_NPC_FLOOR_COPPER
    return {
        "quantity_sold": qty,
        "unit_price_silver": MOON_SILT_NPC_FLOOR_SILVER,
        "payout": copper_to_coins(total_copper),
        "formatted": format_coins(total_copper),
        "buyer": "Valenholm Tide Factor",
    }


def buy_emergency_moon_silt(
    quantity: int,
    newbies_online: int,
    bought_this_week: int = 0,
) -> dict[str, Any]:
    """
    Emergency Moon-Silt vendor sells up to 5 Silt per week ONLY when 0 newbies
    are online, at a premium price so buying from live newbies is always cheaper.
    """
    qty = max(0, int(quantity))
    online = max(0, int(newbies_online))
    used = max(0, int(bought_this_week))
    if online > 0:
        return {
            "allowed": False,
            "purchased": 0,
            "remaining_weekly_allowance": max(0, MOON_SILT_EMERGENCY_WEEKLY_CAP - used),
            "cost": copper_to_coins(0),
            "reason": "Newbies are online in Valenholm. Trade with live players first.",
        }
    remaining = max(0, MOON_SILT_EMERGENCY_WEEKLY_CAP - used)
    if qty <= 0 or remaining <= 0:
        return {
            "allowed": False,
            "purchased": 0,
            "remaining_weekly_allowance": remaining,
            "cost": copper_to_coins(0),
            "reason": "Weekly emergency allowance of 5 Moon-Silt is exhausted.",
        }
    actual = min(qty, remaining)
    total_copper = actual * MOON_SILT_EMERGENCY_PRICE_COPPER
    return {
        "allowed": True,
        "purchased": actual,
        "remaining_weekly_allowance": remaining - actual,
        "unit_price_silver": MOON_SILT_EMERGENCY_PRICE_SILVER,
        "cost": copper_to_coins(total_copper),
        "formatted_cost": format_coins(total_copper),
        "vendor": "Harbor Quartermaster (Emergency Reserve)",
    }


def wash_unused_moon_silt_at_submersion(inventory_silt: int) -> dict[str, Any]:
    """
    Unused Moon-Silt dissolves and washes away when the Great Submersion hits,
    preventing infinite hoarding across reboots.
    """
    held = max(0, int(inventory_silt))
    return {
        "washed_away": held if MOON_SILT_WASHES_AT_SUBMERSION else 0,
        "remaining": 0 if MOON_SILT_WASHES_AT_SUBMERSION else held,
        "message": (
            f"The Great Submersion dissolves {held} unused Moon-Silt back into the sea."
            if held > 0
            else "No unused Moon-Silt was lost to the flood."
        ),
    }


# ---------------------------------------------------------------------------
# Economy Simulator (Levels 1 to 100)
# ---------------------------------------------------------------------------

def expected_kills_per_hour(level: int) -> int:
    """Realistic kills per hour decreases smoothly as monsters grow tougher."""
    lvl = _clamp_level(level)
    return max(18, int(round(46 - (0.28 * lvl))))


def expected_repair_copper_per_hour(level: int) -> int:
    """Gear repair sink scales smoothly from ~18% at Lv 1 to ~28% at Lv 100."""
    lvl = _clamp_level(level)
    gross = base_coin_drop_copper(lvl) * expected_kills_per_hour(lvl)
    sink_ratio = 0.18 + (0.10 * (lvl / 100.0))
    return int(round(gross * sink_ratio))


def simulate_economy(
    levels: list[int] | None = None,
    hours_per_level: float = 1.0,
    rng: random.Random | None = None,
) -> dict[str, Any]:
    """
    Simulate coin income, repair sinks, and newbie Moon-Silt income across
    representative levels to confirm smooth progression and zero runaway inflation.
    """
    sample_levels = list(levels) if levels is not None else [1, 5, 10, 15, 25, 40, 60, 80, 100]
    gen = rng if rng is not None else random.Random(4042)
    hours = max(0.25, float(hours_per_level))
    rows = []

    for lvl in sample_levels:
        c_lvl = _clamp_level(lvl)
        kph = expected_kills_per_hour(c_lvl)
        total_kills = max(1, int(round(kph * hours)))
        gross_copper = 0
        crystals_found = 0
        is_newbie = c_lvl <= NEWBIE_MAX_LEVEL
        for _ in range(total_kills):
            gross_copper += roll_coin_drop(c_lvl, tier="normal", rng=gen)["total_copper"]
            if is_newbie:
                mc = roll_moon_crystal(True, crystals_found, rng=gen)
                if mc["dropped"]:
                    crystals_found += 1

        gross_cph = int(round(gross_copper / hours))
        repair_cph = expected_repair_copper_per_hour(c_lvl)
        net_cph = max(0, gross_cph - repair_cph)
        silt_per_hour = round(crystals_found / hours, 2)
        silt_floor_silver_hr = round(silt_per_hour * MOON_SILT_NPC_FLOOR_SILVER, 2)

        rows.append(
            {
                "level": c_lvl,
                "kills_per_hour": kph,
                "gross_copper_per_hour": gross_cph,
                "gross_silver_per_hour": round(gross_cph / COPPER_PER_SILVER, 2),
                "gross_gold_per_hour": round(gross_cph / COPPER_PER_GOLD, 3),
                "repair_copper_per_hour": repair_cph,
                "net_copper_per_hour": net_cph,
                "net_silver_per_hour": round(net_cph / COPPER_PER_SILVER, 2),
                "net_gold_per_hour": round(net_cph / COPPER_PER_GOLD, 3),
                "newbie_eligible": is_newbie,
                "newbie_silt_per_hour": silt_per_hour,
                "newbie_silt_floor_silver_per_hour": silt_floor_silver_hr,
                "total_silver_per_hour_with_silt": round(
                    (net_cph / COPPER_PER_SILVER) + silt_floor_silver_hr, 2
                ),
            }
        )

    gross_vals = [r["gross_copper_per_hour"] for r in rows]
    net_vals = [r["net_copper_per_hour"] for r in rows]
    monotonic_gross = all(gross_vals[i] <= gross_vals[i + 1] for i in range(len(gross_vals) - 1))
    monotonic_net = all(net_vals[i] <= net_vals[i + 1] for i in range(len(net_vals) - 1))
    ratio = round(gross_vals[-1] / max(1, gross_vals[0]), 2) if gross_vals else 1.0
    inflation_safe = monotonic_gross and monotonic_net and (ratio < 250.0) and all(r["net_copper_per_hour"] > 0 for r in rows)

    return {
        "levels": rows,
        "summary": {
            "monotonic_gross": monotonic_gross,
            "monotonic_net": monotonic_net,
            "max_to_min_gross_ratio": ratio,
            "inflation_safe": inflation_safe,
            "moon_silt_policy": {
                "daily_high_rate_cap": MOON_SILT_DAILY_HIGH_RATE_CAP,
                "high_drop_rate": MOON_SILT_HIGH_DROP_RATE,
                "low_drop_rate": MOON_SILT_LOW_DROP_RATE,
                "npc_floor_silver": MOON_SILT_NPC_FLOOR_SILVER,
                "emergency_weekly_cap": MOON_SILT_EMERGENCY_WEEKLY_CAP,
                "emergency_price_silver": MOON_SILT_EMERGENCY_PRICE_SILVER,
                "washes_at_submersion": MOON_SILT_WASHES_AT_SUBMERSION,
            },
        },
    }


# ---------------------------------------------------------------------------
# Living Gear & 0-Durability Protection (Global)
# ---------------------------------------------------------------------------

def create_living_item_instance(item_key: str, owner_name: str | None = None) -> dict[str, Any]:
    """Instantiate a Living or Antique item with full durability and pedigree tracking."""
    spec = ITEMS_CATALOG[item_key]
    max_dur = int(spec.get("max_durability", 100))
    return {
        "item_key": item_key,
        "name": spec["name"],
        "living_gear": bool(spec.get("living_gear", False)),
        "durability": max_dur,
        "max_durability": max_dur,
        "active": True,
        "zero_durability_preserves_traits": True,
        "permanent_traits": list(spec.get("permanent_traits", [])),
        "pedigree_history": [f"Claimed by {owner_name}"] if owner_name else [],
        "kills_recorded": 0,
    }


def apply_durability_damage(instance: dict[str, Any], amount: int) -> dict[str, Any]:
    """
    Damage an item's durability. At 0 durability, Living gear becomes disabled
    (active=False) but NEVER loses its permanent_traits or pedigree_history.
    """
    dmg = max(0, int(amount))
    instance["durability"] = max(0, int(instance["durability"]) - dmg)
    if instance["durability"] == 0:
        instance["active"] = False
    return instance


def repair_living_item(instance: dict[str, Any], moon_silt_spent: int = 1) -> dict[str, Any]:
    """Restore a disabled Living item to full durability with all traits intact."""
    if int(moon_silt_spent) < 1 and instance.get("living_gear"):
        raise ValueError("Living gear stabilization requires at least 1 Moon-Silt.")
    instance["durability"] = int(instance["max_durability"])
    instance["active"] = True
    return instance


def _item(
    key: str,
    name: str,
    level: int,
    slot: str,
    category: str,
    material: str,
    weight_kg: float,
    value_copper: int,
    desc: str,
    *,
    rarity: str = "common",
    stats: dict[str, int] | None = None,
    length_cm: int | None = None,
    uses: int | None = None,
    tier_group: str = "newbie",
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "key": key,
        "name": name,
        "level": level,
        "slot": slot,
        "category": category,
        "material": material,
        "weight_kg": round(float(weight_kg), 2),
        "value_copper": int(value_copper),
        "desc": desc,
        "rarity": rarity,
        "stats": dict(stats or {}),
        "tier_group": tier_group,
        "living_gear": False,
        "max_durability": 60 + (level * 2),
    }
    if length_cm is not None:
        entry["length_cm"] = int(length_cm)
    if uses is not None:
        entry["uses"] = int(uses)
    return entry

NEWBIE_ITEMS: dict[str, dict[str, Any]] = {
    "rusty_harbor_dirk": _item("rusty_harbor_dirk", "Rusty Harbor Dirk", 1, "weapon", "dagger", "iron", 0.45, 28, "A pitted dockhand knife with a twine-wrapped tang.", stats={"damage": 4, "speed": 2}, tier_group="newbie", length_cm=26),
    "ashwood_cudgel": _item("ashwood_cudgel", "Ashwood Cudgel", 1, "weapon", "mace", "ashwood", 1.2, 22, "A knotted ash branch shaved smooth at the grip.", stats={"damage": 5}, tier_group="newbie", length_cm=65),
    "bent_copper_shortsword": _item("bent_copper_shortsword", "Bent Copper Shortsword", 2, "weapon", "sword", "copper", 1.1, 45, "Soft copper hammered straight after too many cellar fights.", stats={"damage": 6}, tier_group="newbie", length_cm=62),
    "wharf_fillet_knife": _item("wharf_fillet_knife", "Wharf Fillet Knife", 2, "weapon", "dagger", "steel", 0.35, 52, "Thin fishmonger steel that slips cleanly past leather.", stats={"damage": 6, "crit": 2}, tier_group="newbie", length_cm=28),
    "shepherd_oak_staff": _item("shepherd_oak_staff", "Shepherd Oak Staff", 2, "weapon", "staff", "oak", 1.5, 48, "Seasoned oak scarred by rocky coastal paths.", stats={"damage": 5, "focus": 2}, tier_group="newbie", length_cm=165),
    "peasant_billhook": _item("peasant_billhook", "Peasant Billhook", 3, "weapon", "axe", "iron", 1.8, 70, "A curved brush-clearing blade bolted to a stout haft.", stats={"damage": 8}, tier_group="newbie", length_cm=95),
    "tanned_leather_sling": _item("tanned_leather_sling", "Tanned Leather Sling", 3, "weapon", "bow", "leather", 0.25, 60, "Braided calfskin cords built for smooth beach pebbles.", stats={"damage": 7, "range": 2}, tier_group="newbie", length_cm=80),
    "dockside_boarding_hatchet": _item("dockside_boarding_hatchet", "Dockside Boarding Hatchet", 4, "weapon", "axe", "iron", 1.4, 95, "Short, heavy, and notched from prying salt-swollen crates.", stats={"damage": 9}, tier_group="newbie", length_cm=48),
    "valenholm_militia_spear": _item("valenholm_militia_spear", "Valenholm Militia Spear", 4, "weapon", "spear", "iron", 2.1, 110, "Standard ash-shafted pike issued to harbor watch recruits.", stats={"damage": 10, "parry": 1}, tier_group="newbie", length_cm=195),
    "reed_fletched_shortbow": _item("reed_fletched_shortbow", "Reed-Fletched Shortbow", 5, "weapon", "bow", "yew", 0.9, 130, "Light coastal yew strung with waxed hemp cord.", stats={"damage": 10, "crit": 2}, tier_group="newbie", length_cm=115),
    "cobbler_spiked_mallet": _item("cobbler_spiked_mallet", "Cobbler Spiked Mallet", 5, "weapon", "mace", "iron", 1.7, 125, "Weighted hammerhead fitted with a blunt brass spike.", stats={"damage": 11}, tier_group="newbie", length_cm=58),
    "goblin_notched_cleaver": _item("goblin_notched_cleaver", "Goblin Notched Cleaver", 6, "weapon", "axe", "iron", 1.6, 155, "Crude butcher iron balanced solely by stubbornness.", stats={"damage": 12}, tier_group="newbie", length_cm=52),
    "marsh_hunter_javelin": _item("marsh_hunter_javelin", "Marsh Hunter Javelin", 6, "weapon", "spear", "ashwood", 1.3, 160, "Fire-hardened point tipped with a barbed bronze sleeve.", stats={"damage": 12, "range": 1}, tier_group="newbie", length_cm=155),
    "watchman_iron_broadsword": _item("watchman_iron_broadsword", "Watchman Iron Broadsword", 7, "weapon", "sword", "iron", 1.5, 210, "Dependable straight blade stamped with the Valenholm anchor.", stats={"damage": 14, "parry": 2}, tier_group="newbie", length_cm=88),
    "trench_rat_stiletto": _item("trench_rat_stiletto", "Trench Rat Stiletto", 8, "weapon", "dagger", "steel", 0.4, 240, "Triangular needle blade built for narrow alley brawls.", stats={"damage": 13, "crit": 4}, tier_group="newbie", length_cm=31),
    "salt_cured_quarterstaff": _item("salt_cured_quarterstaff", "Salt-Cured Quarterstaff", 8, "weapon", "staff", "driftwood", 1.6, 230, "Dense tidal timber bound with copper ferrules.", stats={"damage": 13, "parry": 3}, tier_group="newbie", length_cm=180),
    "smuggler_cutlass": _item("smuggler_cutlass", "Smuggler Cutlass", 9, "weapon", "sword", "steel", 1.35, 290, "Broad curved steel with a basket guard that smells of tar.", stats={"damage": 16, "dodge": 1}, tier_group="newbie", length_cm=78),
    "ironbound_flanged_mace": _item("ironbound_flanged_mace", "Ironbound Flanged Mace", 10, "weapon", "mace", "iron", 2, 340, "Six blunt flanges welded tight to dent goblin helms.", stats={"damage": 18}, tier_group="newbie", length_cm=68),
    "fen_stalker_recurve": _item("fen_stalker_recurve", "Fen Stalker Recurve", 11, "weapon", "bow", "horn", 1.1, 390, "Laminated horn limbs that stay taut in coastal fog.", stats={"damage": 18, "crit": 3}, tier_group="newbie", length_cm=125),
    "crypt_breaker_morningstar": _item("crypt_breaker_morningstar", "Crypt Breaker Morningstar", 12, "weapon", "mace", "steel", 2.2, 460, "Studded iron ball on a riveted oak shaft built to shatter bone.", stats={"damage": 20}, tier_group="newbie", length_cm=74),
    "harbor_warden_halberd": _item("harbor_warden_halberd", "Harbor Warden Halberd", 13, "weapon", "spear", "steel", 2.8, 520, "Long poleaxe used to hold pier gates during storm surges.", stats={"damage": 22, "parry": 3}, tier_group="newbie", length_cm=215),
    "brigand_twin_edge_falchion": _item("brigand_twin_edge_falchion", "Brigand Twin-Edge Falchion", 14, "weapon", "sword", "steel", 1.7, 590, "Heavy chopping blade favored by road ambushers.", stats={"damage": 24}, tier_group="newbie", length_cm=84),
    "tide_forged_bastard_sword": _item("tide_forged_bastard_sword", "Tide-Forged Bastard Sword", 15, "weapon", "sword", "steel", 1.9, 680, "Quenched in cold harbor brine for a dark, resilient edge.", stats={"damage": 26, "parry": 2}, tier_group="newbie", length_cm=104),
    "apprentice_ash_battleaxe": _item("apprentice_ash_battleaxe", "Apprentice Ash Battleaxe", 15, "weapon", "axe", "steel", 2.3, 660, "Bearded steel head pinned through an oiled ash haft.", stats={"damage": 27}, tier_group="newbie", length_cm=92),
    "patched_linen_tunic": _item("patched_linen_tunic", "Patched Linen Tunic", 1, "chest", "armor", "linen", 0.9, 24, "Coarse sailcloth stitched double across the shoulders.", stats={"armor": 3}, tier_group="newbie"),
    "woven_rush_cap": _item("woven_rush_cap", "Woven Rush Cap", 1, "helm", "armor", "linen", 0.3, 18, "Tightly plaited marsh reeds padded with wool scraps.", stats={"armor": 2}, tier_group="newbie"),
    "cracked_barrel_buckler": _item("cracked_barrel_buckler", "Cracked Barrel Buckler", 1, "shield", "shield", "oak", 1.8, 30, "A herring-cask lid nailed to an iron strap handle.", stats={"armor": 4, "block": 3}, tier_group="newbie"),
    "rope_soled_sandals": _item("rope_soled_sandals", "Rope-Soled Sandals", 1, "boots", "armor", "hemp", 0.5, 20, "Braided dock cord that grips wet cobblestones.", stats={"armor": 2, "dodge": 1}, tier_group="newbie"),
    "worn_canvas_trousers": _item("worn_canvas_trousers", "Worn Canvas Trousers", 2, "legs", "armor", "canvas", 0.8, 34, "Heavy cargo canvas stiffened with beeswax.", stats={"armor": 4}, tier_group="newbie"),
    "fisherman_wool_mitts": _item("fisherman_wool_mitts", "Fisherman Wool Mitts", 2, "gloves", "armor", "wool", 0.25, 26, "Thick oiled wool that keeps salt spray off the knuckles.", stats={"armor": 2}, tier_group="newbie"),
    "faded_harbor_cloak": _item("faded_harbor_cloak", "Faded Harbor Cloak", 2, "cloak", "armor", "wool", 1, 38, "A gray storm wrap patched along the hem.", stats={"armor": 3}, tier_group="newbie"),
    "boiled_hide_jerkin": _item("boiled_hide_jerkin", "Boiled Hide Jerkin", 3, "chest", "armor", "leather", 2.2, 75, "Stiffened goat hide laced tight down the ribs.", stats={"armor": 7}, tier_group="newbie"),
    "cured_leather_cap": _item("cured_leather_cap", "Cured Leather Cap", 3, "helm", "armor", "leather", 0.6, 55, "Snug skullcap with ear flaps against sea wind.", stats={"armor": 4}, tier_group="newbie"),
    "tarred_oak_roundshield": _item("tarred_oak_roundshield", "Tarred Oak Roundshield", 4, "shield", "shield", "oak", 2.9, 95, "Planked oak sealed in black pitch and ringed in copper.", stats={"armor": 7, "block": 5}, tier_group="newbie"),
    "mud_stained_hide_boots": _item("mud_stained_hide_boots", "Mud-Stained Hide Boots", 4, "boots", "armor", "leather", 1.1, 80, "Ankle-high calfskin boots reinforced at the heel.", stats={"armor": 5, "dodge": 1}, tier_group="newbie"),
    "studded_leather_leggings": _item("studded_leather_leggings", "Studded Leather Leggings", 5, "legs", "armor", "leather", 1.8, 120, "Soft hide plates riveted with flat iron tacks.", stats={"armor": 8}, tier_group="newbie"),
    "rat_catcher_gauntlets": _item("rat_catcher_gauntlets", "Rat-Catcher Gauntlets", 5, "gloves", "armor", "leather", 0.6, 105, "Thick forearm cuffs stitched to stop cellar bites.", stats={"armor": 5, "parry": 1}, tier_group="newbie"),
    "peat_dyed_ranger_cloak": _item("peat_dyed_ranger_cloak", "Peat-Dyed Ranger Cloak", 6, "cloak", "armor", "wool", 1.1, 140, "Mottled brown weave that blends into coastal scrub.", stats={"armor": 6, "dodge": 2}, tier_group="newbie"),
    "copper_ring_coif": _item("copper_ring_coif", "Copper-Ring Coif", 6, "helm", "armor", "copper", 1.6, 150, "Hood of butted copper links worn over felt padding.", stats={"armor": 8}, tier_group="newbie"),
    "iron_rimmed_kite_shield": _item("iron_rimmed_kite_shield", "Iron-Rimmed Kite Shield", 7, "shield", "shield", "iron", 3.8, 195, "Teardrop shield painted with faded Valenholm waves.", stats={"armor": 11, "block": 7}, tier_group="newbie"),
    "watch_recruit_hauberk": _item("watch_recruit_hauberk", "Watch Recruit Hauberk", 8, "chest", "armor", "iron", 6.5, 260, "Knee-length iron chain shirt kept oiled against rust.", stats={"armor": 14}, tier_group="newbie"),
    "goblin_hide_greaves": _item("goblin_hide_greaves", "Goblin-Hide Greaves", 8, "legs", "armor", "leather", 1.9, 210, "Layered wolfskin straps bound with bone buckles.", stats={"armor": 10, "dodge": 2}, tier_group="newbie"),
    "hobnailed_road_boots": _item("hobnailed_road_boots", "Hobnailed Road Boots", 9, "boots", "armor", "leather", 1.5, 235, "Iron-pegged soles made for long marches past the dike.", stats={"armor": 9}, tier_group="newbie"),
    "iron_knuckle_gloves": _item("iron_knuckle_gloves", "Iron-Knuckle Gloves", 9, "gloves", "armor", "iron", 0.9, 225, "Hardened leather sewn with overlapping iron bars.", stats={"armor": 8, "damage": 1}, tier_group="newbie"),
    "storm_waxed_mantle": _item("storm_waxed_mantle", "Storm-Waxed Mantle", 10, "cloak", "armor", "canvas", 1.3, 270, "Heavy rain cape treated with tallow and pine resin.", stats={"armor": 10}, tier_group="newbie"),
    "kettle_brim_helm": _item("kettle_brim_helm", "Kettle-Brim Helm", 10, "helm", "armor", "iron", 2.1, 310, "Wide-brimmed iron hat that turns overhead blows.", stats={"armor": 13, "block": 1}, tier_group="newbie"),
    "valenholm_tower_targe": _item("valenholm_tower_targe", "Valenholm Tower Targe", 11, "shield", "shield", "steel", 4.6, 370, "Curved steel-faced board built to hold narrow stairways.", stats={"armor": 16, "block": 9}, tier_group="newbie"),
    "brigandine_scout_vest": _item("brigandine_scout_vest", "Brigandine Scout Vest", 11, "chest", "armor", "steel", 4.8, 390, "Small steel plates riveted inside dark canvas.", stats={"armor": 17, "dodge": 2}, tier_group="newbie"),
    "chain_linked_chausses": _item("chain_linked_chausses", "Chain-Linked Chausses", 12, "legs", "armor", "iron", 4.2, 410, "Riveted iron mesh strapped over quilted linen.", stats={"armor": 16}, tier_group="newbie"),
    "steel_toed_march_boots": _item("steel_toed_march_boots", "Steel-Toed March Boots", 12, "boots", "armor", "steel", 1.9, 395, "Sturdy patrol boots plated across the instep.", stats={"armor": 13}, tier_group="newbie"),
    "riveted_splint_vambraces": _item("riveted_splint_vambraces", "Riveted Splint Vambraces", 13, "gloves", "armor", "steel", 1.4, 440, "Vertical steel strips laced along tough oxhide.", stats={"armor": 13, "parry": 2}, tier_group="newbie"),
    "sable_trimmed_watch_cloak": _item("sable_trimmed_watch_cloak", "Sable-Trimmed Watch Cloak", 13, "cloak", "armor", "wool", 1.4, 455, "Warm officer wrap lined with dark marsh fur.", stats={"armor": 14}, tier_group="newbie"),
    "nasal_steel_spangenhelm": _item("nasal_steel_spangenhelm", "Nasal Steel Spangenhelm", 14, "helm", "armor", "steel", 2.3, 510, "Segmented steel dome with a solid nose guard.", stats={"armor": 17}, tier_group="newbie"),
    "harbor_knight_mail_shirt": _item("harbor_knight_mail_shirt", "Harbor Knight Mail Shirt", 14, "chest", "armor", "steel", 7.4, 560, "Tightly riveted steel rings proof against bandit arrows.", stats={"armor": 22}, tier_group="newbie"),
    "reinforced_buckler_of_oak": _item("reinforced_buckler_of_oak", "Reinforced Buckler of Oak", 15, "shield", "shield", "steel", 3.1, 610, "Compact steel-bossed shield prized by nimble duelists.", stats={"armor": 18, "parry": 4, "block": 6}, tier_group="newbie"),
    "seawall_sentinel_cuirass": _item("seawall_sentinel_cuirass", "Seawall Sentinel Cuirass", 15, "chest", "armor", "steel", 8.2, 650, "Beat-iron breastplate stamped for dike-gate veterans.", stats={"armor": 25, "block": 2}, tier_group="newbie"),
    "tallow_pitch_torch": _item("tallow_pitch_torch", "Tallow Pitch Torch", 1, "light", "tool", "pine", 0.6, 8, "Burns steady for forty minutes in damp cellar air.", stats={"light": 2}, tier_group="newbie", length_cm=55, uses=1),
    "braided_hemp_rope_10m": _item("braided_hemp_rope_10m", "Braided Hemp Rope (10 m)", 1, "tool", "tool", "hemp", 1.6, 25, "Ten meters of tarred dock rope that holds two armored adults.", stats={"utility": 2}, tier_group="newbie"),
    "flint_and_pyrite_striker": _item("flint_and_pyrite_striker", "Flint and Pyrite Striker", 1, "tool", "tool", "iron", 0.2, 16, "Throws fat orange sparks even in coastal mist.", stats={"utility": 1}, tier_group="newbie"),
    "white_limestone_chalk": _item("white_limestone_chalk", "White Limestone Chalk", 1, "tool", "tool", "stone", 0.1, 6, "Marks turns and dead ends along dungeon masonry.", stats={"utility": 1}, tier_group="newbie", uses=10),
    "oiled_skin_waterskin": _item("oiled_skin_waterskin", "Oiled Skin Waterskin", 1, "tool", "tool", "leather", 1.2, 18, "Holds two liters of sweet cistern water.", stats={"utility": 1}, tier_group="newbie", uses=4),
    "shuttered_brass_lantern": _item("shuttered_brass_lantern", "Shuttered Brass Lantern", 3, "light", "tool", "brass", 1.1, 65, "Sliding shutter lets scouts hide their flame in a heartbeat.", stats={"light": 4}, tier_group="newbie", length_cm=22),
    "iron_climbing_pitons": _item("iron_climbing_pitons", "Iron Climbing Pitons", 4, "tool", "tool", "iron", 1.4, 58, "Half a dozen wedge spikes for slick cavern ledges.", stats={"utility": 3}, tier_group="newbie", uses=6),
    "carpenter_crowbar": _item("carpenter_crowbar", "Carpenter Crowbar", 5, "tool", "tool", "iron", 1.9, 72, "Forked iron prybar for jammed crypt lids and crates.", stats={"utility": 3}, tier_group="newbie", length_cm=60),
    "tinker_lockpick_roll": _item("tinker_lockpick_roll", "Tinker Lockpick Roll", 6, "tool", "tool", "steel", 0.3, 120, "Waxed leather pouch holding six tempered tension picks.", stats={"lockpick": 3}, tier_group="newbie", uses=8),
    "cartographer_compass": _item("cartographer_compass", "Cartographer Compass", 8, "tool", "tool", "brass", 0.25, 190, "Magnetized needle floating in clear lamp oil.", stats={"navigation": 4}, tier_group="newbie"),
    "stormproof_oil_lamp": _item("stormproof_oil_lamp", "Stormproof Oil Lamp", 10, "light", "tool", "copper", 1.3, 240, "Baffled chimney stays lit in gale-force harbor squalls.", stats={"light": 6}, tier_group="newbie", length_cm=26),
    "whetstone_repair_kit": _item("whetstone_repair_kit", "Whetstone Repair Kit", 12, "tool", "tool", "stone", 0.9, 280, "Fine sandstone block, tallow rag, and spare rivets for field upkeep.", stats={"repair": 4}, tier_group="newbie", uses=5),
    "salted_hardtack_loaf": _item("salted_hardtack_loaf", "Salted Hardtack Loaf", 1, "consumable", "ration", "grain", 0.3, 5, "Twice-baked ship biscuit that keeps through any damp trek.", stats={"heal_hp": 15}, tier_group="newbie", uses=2),
    "smoked_harbor_herring": _item("smoked_harbor_herring", "Smoked Harbor Herring", 1, "consumable", "ration", "fish", 0.25, 8, "Oily silver fish cured over alder smoke.", stats={"heal_hp": 20}, tier_group="newbie", uses=1),
    "baked_oat_and_onion_cake": _item("baked_oat_and_onion_cake", "Baked Oat and Onion Cake", 2, "consumable", "ration", "grain", 0.3, 11, "Warm travel cake wrapped in dockleaf.", stats={"heal_hp": 25, "stamina": 10}, tier_group="newbie", uses=1),
    "bog_moss_salve": _item("bog_moss_salve", "Bog-Moss Salve", 2, "consumable", "salve", "herb", 0.15, 22, "Cool green paste that closes shallow cuts fast.", stats={"heal_hp": 35}, tier_group="newbie", uses=2),
    "yarrow_wound_poultice": _item("yarrow_wound_poultice", "Yarrow Wound Poultice", 3, "consumable", "salve", "herb", 0.15, 30, "Crushed yarrow leaf bound in clean linen to stop bleeding.", stats={"heal_hp": 45, "cleanse_bleed": 1}, tier_group="newbie", uses=2),
    "spiced_mutton_jerky": _item("spiced_mutton_jerky", "Spiced Mutton Jerky", 4, "consumable", "ration", "meat", 0.2, 26, "Pepper-rubbed strips that restore steady travel vigor.", stats={"heal_hp": 40, "stamina": 20}, tier_group="newbie", uses=2),
    "tide_mint_infusion": _item("tide_mint_infusion", "Tide-Mint Infusion", 4, "consumable", "potion", "herb", 0.3, 38, "Sharp coastal tea that clears a foggy mind.", stats={"heal_mana": 30}, tier_group="newbie", uses=1),
    "elderberry_fever_draught": _item("elderberry_fever_draught", "Elderberry Fever Draught", 5, "consumable", "potion", "herb", 0.3, 46, "Tart dark syrup brewed to break swamp chills.", stats={"heal_hp": 55, "cleanse_poison": 1}, tier_group="newbie", uses=1),
    "honeyed_barley_biscuit": _item("honeyed_barley_biscuit", "Honeyed Barley Biscuit", 6, "consumable", "ration", "grain", 0.25, 34, "Dense sweet ration baked for long watch shifts.", stats={"heal_hp": 50, "stamina": 25}, tier_group="newbie", uses=2),
    "nettle_stamina_broth": _item("nettle_stamina_broth", "Nettle Stamina Broth", 6, "consumable", "potion", "herb", 0.35, 52, "Bitter green flask that banishes leg cramps.", stats={"stamina": 45}, tier_group="newbie", uses=1),
    "chamomile_focus_vial": _item("chamomile_focus_vial", "Chamomile Focus Vial", 7, "consumable", "potion", "herb", 0.25, 64, "Golden tincture prized by apprentice casters.", stats={"heal_mana": 50}, tier_group="newbie", uses=1),
    "salted_venison_pack": _item("salted_venison_pack", "Salted Venison Pack", 8, "consumable", "ration", "meat", 0.4, 58, "Lean forest venison cured with juniper berries.", stats={"heal_hp": 75, "stamina": 30}, tier_group="newbie", uses=2),
    "sea_kelp_burn_balm": _item("sea_kelp_burn_balm", "Sea-Kelp Burn Balm", 8, "consumable", "salve", "herb", 0.2, 74, "Slick amber gel that takes the sting out of fire wounds.", stats={"heal_hp": 80, "fire_ward": 2}, tier_group="newbie", uses=2),
    "bitter_wormwood_antidote": _item("bitter_wormwood_antidote", "Bitter Wormwood Antidote", 9, "consumable", "potion", "herb", 0.25, 88, "Sour herbal shot that purges spider and rat venoms.", stats={"cleanse_poison": 2, "heal_hp": 30}, tier_group="newbie", uses=1),
    "valenholm_spiced_cider": _item("valenholm_spiced_cider", "Valenholm Spiced Cider", 10, "consumable", "ration", "fruit", 0.5, 68, "Crisp orchard cider warming the chest against sea fog.", stats={"heal_hp": 65, "morale": 2}, tier_group="newbie", uses=2),
    "willow_bark_pain_balm": _item("willow_bark_pain_balm", "Willow-Bark Pain Balm", 11, "consumable", "salve", "herb", 0.2, 110, "Thick ointment that dulls bruises between skirmishes.", stats={"heal_hp": 115}, tier_group="newbie", uses=2),
    "silverleaf_mana_tonic": _item("silverleaf_mana_tonic", "Silverleaf Mana Tonic", 12, "consumable", "potion", "herb", 0.3, 130, "Pale sparkling draught distilled from cliffside silverleaf.", stats={"heal_mana": 95}, tier_group="newbie", uses=1),
    "smoked_eel_travel_roll": _item("smoked_eel_travel_roll", "Smoked Eel Travel Roll", 13, "consumable", "ration", "fish", 0.35, 96, "Rich coastal fare that keeps delvers moving all night.", stats={"heal_hp": 110, "stamina": 45}, tier_group="newbie", uses=2),
    "marsh_alchemist_mending_flask": _item("marsh_alchemist_mending_flask", "Marsh Alchemist Mending Flask", 14, "consumable", "potion", "herb", 0.3, 165, "Clear crimson brew that knits deep cuts in seconds.", stats={"heal_hp": 155}, tier_group="newbie", uses=1),
    "three_herb_delver_elixir": _item("three_herb_delver_elixir", "Three-Herb Delver Elixir", 15, "consumable", "potion", "herb", 0.3, 195, "Balanced tonic of yarrow, silverleaf, and tide-mint.", stats={"heal_hp": 130, "heal_mana": 80}, tier_group="newbie", uses=1),
    "carved_driftwood_wand": _item("carved_driftwood_wand", "Carved Driftwood Wand", 1, "focus", "focus", "driftwood", 0.2, 32, "Salt-bleached twig etched with three basic tide runes.", stats={"spell_power": 3}, tier_group="newbie", length_cm=32),
    "sea_glass_focus_lens": _item("sea_glass_focus_lens", "Sea-Glass Focus Lens", 2, "focus", "focus", "glass", 0.15, 48, "Frosted green glass bound in copper wire.", stats={"spell_power": 4, "mana_regen": 1}, tier_group="newbie"),
    "woven_bone_fetish": _item("woven_bone_fetish", "Woven Bone Fetish", 3, "amulet", "charm", "bone", 0.15, 62, "Tiny gull bones knotted with red fishing thread.", stats={"spell_power": 5, "spirit": 1}, tier_group="newbie"),
    "copper_prayer_chime": _item("copper_prayer_chime", "Copper Prayer Chime", 4, "focus", "focus", "copper", 0.3, 85, "Clear ringing bell used by novice healers to steady hymns.", stats={"heal_power": 6}, tier_group="newbie"),
    "peat_smoke_censer": _item("peat_smoke_censer", "Peat-Smoke Censer", 5, "focus", "focus", "iron", 0.7, 115, "Perforated iron sphere that burns dried marsh sage.", stats={"spell_power": 6, "spirit": 2}, tier_group="newbie"),
    "amber_moth_pendant": _item("amber_moth_pendant", "Amber Moth Pendant", 6, "amulet", "charm", "amber", 0.1, 145, "Warm Baltic amber trapping a tiny coastal moth.", stats={"mana_max": 15, "spell_power": 5}, tier_group="newbie"),
    "tide_stone_rosary": _item("tide_stone_rosary", "Tide-Stone Rosary", 7, "amulet", "charm", "stone", 0.2, 175, "Twelve smooth black pebbles drilled and strung on sinew.", stats={"heal_power": 8, "spirit": 2}, tier_group="newbie"),
    "etched_quartz_rod": _item("etched_quartz_rod", "Etched Quartz Rod", 8, "focus", "focus", "quartz", 0.5, 220, "Cloudy crystal cylinder that hums near ley currents.", stats={"spell_power": 9}, tier_group="newbie", length_cm=38),
    "silver_moon_wax_seal": _item("silver_moon_wax_seal", "Silver Moon Wax Seal", 9, "ring", "charm", "silver", 0.08, 260, "Simple silver band stamped with the crescent of the first moon.", stats={"mana_regen": 3, "spell_power": 6}, tier_group="newbie"),
    "novice_herbalist_satchel": _item("novice_herbalist_satchel", "Novice Herbalist Satchel", 10, "cloak", "focus", "leather", 0.8, 290, "Segmented belt pouch keeping dry reagents potent.", stats={"heal_power": 10, "utility": 2}, tier_group="newbie"),
    "marsh_fire_lantern_orb": _item("marsh_fire_lantern_orb", "Marsh-Fire Lantern Orb", 11, "focus", "focus", "glass", 0.6, 340, "Sealed glass sphere containing luminous bog spores.", stats={"spell_power": 11, "light": 3}, tier_group="newbie"),
    "crimson_glass_signet": _item("crimson_glass_signet", "Crimson Glass Signet", 12, "ring", "charm", "glass", 0.06, 385, "Faceted red cabochon set in pewter for apprentice pyromancers.", stats={"spell_power": 12, "crit": 2}, tier_group="newbie"),
    "sanctified_ash_totem": _item("sanctified_ash_totem", "Sanctified Ash Totem", 14, "focus", "focus", "ashwood", 0.55, 490, "Charred ash baton blessed at the Valenholm shrine.", stats={"heal_power": 14, "spirit": 4}, tier_group="newbie", length_cm=40),
    "apprentice_tri_moon_astrolabe": _item("apprentice_tri_moon_astrolabe", "Apprentice Tri-Moon Astrolabe", 15, "focus", "focus", "brass", 0.9, 580, "Three nested brass rings tracking the Silver, Crimson, and Umbral moons.", stats={"spell_power": 15, "mana_regen": 4}, tier_group="newbie"),
    "tarnished_harbor_token": _item("tarnished_harbor_token", "Tarnished Harbor Token", 1, "curio", "curio", "bronze", 0.05, 18, "Old dock-toll disk still redeemed by Valenholm coinchangers.", stats={}, tier_group="newbie"),
    "cracked_rat_king_fang": _item("cracked_rat_king_fang", "Cracked Rat-King Fang", 2, "curio", "curio", "bone", 0.08, 28, "Yellow incisor prized by cellar bounty clerks.", stats={}, tier_group="newbie"),
    "barnacle_crusted_brooch": _item("barnacle_crusted_brooch", "Barnacle-Crusted Brooch", 3, "curio", "curio", "silver", 0.1, 45, "Salt-eaten cloak pin washed up after high tide.", stats={}, tier_group="newbie"),
    "carved_goblin_knuckle_dice": _item("carved_goblin_knuckle_dice", "Carved Goblin Knuckle Dice", 4, "curio", "curio", "bone", 0.06, 52, "Slightly weighted bone cubes lifted from a goblin campfire.", stats={}, tier_group="newbie"),
    "moss_stained_merchant_signet": _item("moss_stained_merchant_signet", "Moss-Stained Merchant Signet", 5, "curio", "curio", "brass", 0.08, 74, "Bears a defunct spice-house crest; collectors pay silver for it.", stats={}, tier_group="newbie"),
    "tide_worn_amber_chunk": _item("tide_worn_amber_chunk", "Tide-Worn Amber Chunk", 6, "curio", "curio", "amber", 0.15, 95, "Uncut honey-colored resin ready for a jeweler's wheel.", stats={}, tier_group="newbie"),
    "rusted_smuggler_manifest": _item("rusted_smuggler_manifest", "Rusted Smuggler Manifest", 7, "curio", "curio", "copper", 0.2, 118, "Sealed copper scroll tube carrying old cove shipping tallies.", stats={}, tier_group="newbie"),
    "silver_fishhook_earring": _item("silver_fishhook_earring", "Silver Fishhook Earring", 8, "curio", "curio", "silver", 0.04, 140, "Lucky sailor trinket traded freely in tavern dice games.", stats={}, tier_group="newbie"),
    "chipped_jade_chess_pawn": _item("chipped_jade_chess_pawn", "Chipped Jade Chess Pawn", 9, "curio", "curio", "jade", 0.12, 175, "Smooth green stone piece dropped by a fleeing bandit.", stats={}, tier_group="newbie"),
    "fossilized_kelp_ammonite": _item("fossilized_kelp_ammonite", "Fossilized Kelp Ammonite", 10, "curio", "curio", "stone", 0.35, 210, "Spiral shell turned to dark marble in coastal shale.", stats={}, tier_group="newbie"),
    "cracked_crypt_censer_lid": _item("cracked_crypt_censer_lid", "Cracked Crypt Censer Lid", 11, "curio", "curio", "silver", 0.4, 245, "Filigree silver dome blackened by centuries of tomb smoke.", stats={}, tier_group="newbie"),
    "bandit_bounty_brass_tag": _item("bandit_bounty_brass_tag", "Bandit Bounty Brass Tag", 12, "curio", "curio", "brass", 0.09, 280, "Stamped proof of a road-warden's mark, redeemable at the guildhall.", stats={}, tier_group="newbie"),
    "pale_coral_figurine": _item("pale_coral_figurine", "Pale Coral Figurine", 13, "curio", "curio", "coral", 0.25, 320, "Delicate carving of a three-masted caravel in white reef stone.", stats={}, tier_group="newbie"),
    "engraved_whaler_scrimshaw": _item("engraved_whaler_scrimshaw", "Engraved Whaler Scrimshaw", 14, "curio", "curio", "bone", 0.3, 365, "Polished rib etching depicting the Great Submersion beacon.", stats={}, tier_group="newbie"),
    "sunken_mint_silver_ingot": _item("sunken_mint_silver_ingot", "Sunken Mint Silver Ingot", 15, "curio", "curio", "silver", 0.5, 450, "Small bar stamped with pre-flood Valenholm crown marks.", stats={}, tier_group="newbie"),
    "moon_crystal": _item("moon_crystal", "Moon Crystal", 5, "reagent", "reagent", "crystal", 0.1, 1500, "Pale tidal crystal found only by newcomers (Lv 1 to 15). Crushes into Moon-Silt.", stats={}, tier_group="newbie"),
    "moon_silt": _item("moon_silt", "Moon-Silt", 5, "reagent", "reagent", "powder", 0.05, 1500, "Luminous silver powder used to stabilize Living gear and discount Hell's return roads.", stats={}, tier_group="newbie"),
    "brine_pearl": _item("brine_pearl", "Brine Pearl", 10, "reagent", "reagent", "pearl", 0.05, 3200, "Iridescent salt-formed pearl gathered in post-flood tide pools.", stats={}, tier_group="newbie"),
}

MID_HIGH_ITEMS: dict[str, dict[str, Any]] = {
    "tempered_dike_longsword": _item("tempered_dike_longsword", "Tempered Dike Longsword", 18, "weapon", "sword", "steel", 1.6, 950, "Well-balanced cruciform steel forged in Valenholm's outer smithies.", stats={"damage": 32, "parry": 3}, tier_group="mid_high", length_cm=98),
    "blackavar_saber": _item("blackavar_saber", "Blackavar Saber", 30, "weapon", "sword", "steel", 1.4, 2400, "Swept cavalry blade hardened with bog-iron carbon.", stats={"damage": 48, "crit": 4}, tier_group="mid_high", length_cm=90),
    "frost_quenched_claymore": _item("frost_quenched_claymore", "Frost-Quenched Claymore", 44, "weapon", "sword", "steel", 2.9, 5100, "Two-handed greatsword cooled in mountain meltwater.", stats={"damage": 68, "parry": 4}, tier_group="mid_high", length_cm=138),
    "sun_gilded_estoc": _item("sun_gilded_estoc", "Sun-Gilded Estoc", 58, "weapon", "sword", "mithril", 1.3, 9400, "Rigid thrusting blade designed to pierce plate seams.", stats={"damage": 84, "crit": 6}, tier_group="mid_high", length_cm=108),
    "abyssal_bronze_gladius": _item("abyssal_bronze_gladius", "Abyssal Bronze Gladius", 72, "weapon", "sword", "bronze", 1.5, 15800, "Dense sunken-alloy leaf blade that never pits in salt water.", stats={"damage": 102, "parry": 5}, tier_group="mid_high", length_cm=76),
    "sky_iron_greatsword": _item("sky_iron_greatsword", "Sky-Iron Greatsword", 86, "weapon", "sword", "star_iron", 3.1, 24500, "Dark meteoric steel that rings like an anvil on impact.", stats={"damage": 124, "crit": 5}, tier_group="mid_high", length_cm=142),
    "sovereign_steel_arming_sword": _item("sovereign_steel_arming_sword", "Sovereign Steel Arming Sword", 96, "weapon", "sword", "star_iron", 1.6, 36000, "Masterwork knightly blade balanced to the millimeter.", stats={"damage": 142, "parry": 8}, tier_group="mid_high", length_cm=96),
    "ironwood_bearded_axe": _item("ironwood_bearded_axe", "Ironwood Bearded Axe", 19, "weapon", "axe", "steel", 2.1, 1020, "Hooked beard pulls enemy shields clear of the ribs.", stats={"damage": 34}, tier_group="mid_high", length_cm=86),
    "marsh_reaver_cleaver": _item("marsh_reaver_cleaver", "Marsh Reaver Cleaver", 32, "weapon", "axe", "steel", 2.6, 2750, "Broad twin-bolted head built for heavy downward chops.", stats={"damage": 52}, tier_group="mid_high", length_cm=94),
    "crag_splitter_greataxe": _item("crag_splitter_greataxe", "Crag-Splitter Greataxe", 46, "weapon", "axe", "steel", 3.8, 5600, "Double-bitted mountain iron swung with full shoulder weight.", stats={"damage": 74}, tier_group="mid_high", length_cm=128),
    "crimson_steel_francisca": _item("crimson_steel_francisca", "Crimson-Steel Francisca", 60, "weapon", "axe", "crimson_steel", 1.5, 10200, "Forward-weighted war hatchet balanced for close hacking.", stats={"damage": 88, "crit": 5}, tier_group="mid_high", length_cm=56),
    "deep_trench_boarding_axe": _item("deep_trench_boarding_axe", "Deep-Trench Boarding Axe", 74, "weapon", "axe", "bronze", 2.7, 16900, "Backed with a curved armor-piercing fluke.", stats={"damage": 108}, tier_group="mid_high", length_cm=88),
    "storm_forged_daneaxe": _item("storm_forged_daneaxe", "Storm-Forged Daneaxe", 88, "weapon", "axe", "star_iron", 3.4, 26400, "Long crescent blade forged thin for blistering reach.", stats={"damage": 130, "crit": 4}, tier_group="mid_high", length_cm=136),
    "wyrm_bone_executioner": _item("wyrm_bone_executioner", "Wyrm-Bone Executioner", 97, "weapon", "axe", "dragonbone", 3.9, 37800, "Laminated dragon-rib haft carrying a mirror-ground wedge.", stats={"damage": 148}, tier_group="mid_high", length_cm=132),
    "ash_shaft_partisan": _item("ash_shaft_partisan", "Ash-Shaft Partisan", 20, "weapon", "spear", "steel", 2.2, 1100, "Broad-winged spearhead that catches sliding blades.", stats={"damage": 35, "parry": 4}, tier_group="mid_high", length_cm=205),
    "reef_hunter_trident": _item("reef_hunter_trident", "Reef-Hunter Trident", 33, "weapon", "spear", "steel", 2.5, 2900, "Three barbed prongs tempered for slick cavern footing.", stats={"damage": 53, "parry": 4}, tier_group="mid_high", length_cm=198),
    "highland_boar_spear": _item("highland_boar_spear", "Highland Boar Spear", 47, "weapon", "spear", "steel", 2.6, 5900, "Heavy crossbar lugs halt charging beasts cold.", stats={"damage": 73, "block": 3}, tier_group="mid_high", length_cm=210),
    "valenholm_lancer_glaive": _item("valenholm_lancer_glaive", "Valenholm Lancer Glaive", 61, "weapon", "spear", "mithril", 2.4, 10600, "Swept pole-blade favored by gatehouse champions.", stats={"damage": 91, "parry": 6}, tier_group="mid_high", length_cm=220),
    "coral_tipped_harpoonspear": _item("coral_tipped_harpoonspear", "Coral-Tipped Harpoonspear", 75, "weapon", "spear", "coral_steel", 2.3, 17400, "Serrated shaft engineered to anchor thrashing sea drakes.", stats={"damage": 110, "crit": 5}, tier_group="mid_high", length_cm=202),
    "aether_spire_pike": _item("aether_spire_pike", "Aether-Spire Pike", 87, "weapon", "spear", "star_iron", 2.7, 25800, "Slender fluted point that punches clean through wards.", stats={"damage": 128, "parry": 6}, tier_group="mid_high", length_cm=228),
    "titan_spine_halberd": _item("titan_spine_halberd", "Titan-Spine Halberd", 95, "weapon", "spear", "dragonbone", 3.5, 35200, "Massive poleaxe combining axe edge, spike, and hook.", stats={"damage": 144, "parry": 7}, tier_group="mid_high", length_cm=230),
    "gutter_steel_poniard": _item("gutter_steel_poniard", "Gutter-Steel Poniard", 17, "weapon", "dagger", "steel", 0.4, 880, "Slim cross-guarded knife made for quick parries.", stats={"damage": 28, "crit": 5, "dodge": 2}, tier_group="mid_high", length_cm=32),
    "venomed_fang_kris": _item("venomed_fang_kris", "Venomed Fang Kris", 31, "weapon", "dagger", "steel", 0.45, 2550, "Wavy double edge grooved to hold alchemical oils.", stats={"damage": 46, "crit": 7}, tier_group="mid_high", length_cm=34),
    "nightwatch_rondel": _item("nightwatch_rondel", "Nightwatch Rondel", 45, "weapon", "dagger", "steel", 0.5, 5300, "Disk-guarded spike built to slip between visor plates.", stats={"damage": 64, "crit": 8}, tier_group="mid_high", length_cm=36),
    "silver_edge_parrying_dagger": _item("silver_edge_parrying_dagger", "Silver-Edge Parrying Dagger", 59, "weapon", "dagger", "silver_steel", 0.55, 9800, "Wide swept quillons trap and twist heavier weapons.", stats={"damage": 80, "parry": 8, "dodge": 3}, tier_group="mid_high", length_cm=38),
    "obsidian_flint_stiletto": _item("obsidian_flint_stiletto", "Obsidian-Flint Stiletto", 73, "weapon", "dagger", "obsidian", 0.35, 16200, "Volcanic glass blade honed to a surgical line.", stats={"damage": 98, "crit": 10}, tier_group="mid_high", length_cm=30),
    "umbral_shard_dirk": _item("umbral_shard_dirk", "Umbral-Shard Dirk", 85, "weapon", "dagger", "star_iron", 0.4, 24000, "Matte-black steel that refuses to catch torchlight.", stats={"damage": 116, "crit": 11, "dodge": 4}, tier_group="mid_high", length_cm=33),
    "sovereign_mercy_misericorde": _item("sovereign_mercy_misericorde", "Sovereign Mercy Misericorde", 94, "weapon", "dagger", "mithril", 0.42, 34000, "Featherweight needle blade for finishing downed giants.", stats={"damage": 132, "crit": 13}, tier_group="mid_high", length_cm=35),
    "rowan_runed_staff": _item("rowan_runed_staff", "Rowan Runed Staff", 18, "weapon", "staff", "rowan", 1.4, 960, "Twisted red rowan wood inlaid with copper tide-lines.", stats={"damage": 24, "spell_power": 22}, tier_group="mid_high", length_cm=172),
    "bog_oak_conduit": _item("bog_oak_conduit", "Bog-Oak Conduit", 32, "weapon", "staff", "bog_oak", 1.7, 2700, "Blackened ancient oak pulled from peat marshes.", stats={"damage": 38, "spell_power": 38}, tier_group="mid_high", length_cm=178),
    "glacial_quartz_crozier": _item("glacial_quartz_crozier", "Glacial Quartz Crozier", 46, "weapon", "staff", "quartz", 1.8, 5650, "Crowned with a cold clear prism that sharpens frost spells.", stats={"damage": 52, "spell_power": 56}, tier_group="mid_high", length_cm=182),
    "crimson_moon_spire_staff": _item("crimson_moon_spire_staff", "Crimson Moon Spire Staff", 60, "weapon", "staff", "crimson_steel", 1.9, 10300, "Capped with a twin-horned crescent of burnished copper.", stats={"damage": 68, "spell_power": 76}, tier_group="mid_high", length_cm=185),
    "sunken_coral_scepter_staff": _item("sunken_coral_scepter_staff", "Sunken Coral Scepter-Staff", 74, "weapon", "staff", "coral", 1.6, 17000, "Calcified reef pillar humming with deep-water mana.", stats={"damage": 84, "spell_power": 96}, tier_group="mid_high", length_cm=176),
    "astral_glass_grandstaff": _item("astral_glass_grandstaff", "Astral-Glass Grandstaff", 88, "weapon", "staff", "astral_glass", 1.5, 26500, "Translucent spire holding a slow-turning mote of starlight.", stats={"damage": 102, "spell_power": 120}, tier_group="mid_high", length_cm=188),
    "tri_moon_archmage_rod": _item("tri_moon_archmage_rod", "Tri-Moon Archmage Rod", 98, "weapon", "staff", "star_iron", 1.8, 39200, "Three interlocking lunar rings orbit its silent finial.", stats={"damage": 118, "spell_power": 142}, tier_group="mid_high", length_cm=190),
    "coastal_yew_longbow": _item("coastal_yew_longbow", "Coastal Yew Longbow", 19, "weapon", "bow", "yew", 1.2, 1050, "Tall sapwood bow with a steady draw in salty air.", stats={"damage": 33, "crit": 4}, tier_group="mid_high", length_cm=168),
    "sinew_backed_warbow": _item("sinew_backed_warbow", "Sinew-Backed Warbow", 33, "weapon", "bow", "horn", 1.3, 2850, "Layered horn and elk sinew with heavy armor punch.", stats={"damage": 51, "crit": 5}, tier_group="mid_high", length_cm=145),
    "crag_hawk_composite": _item("crag_hawk_composite", "Crag-Hawk Composite", 47, "weapon", "bow", "horn", 1.25, 5850, "Built for high-cliff windage and long valley shots.", stats={"damage": 71, "crit": 6}, tier_group="mid_high", length_cm=148),
    "silver_strung_arbalest": _item("silver_strung_arbalest", "Silver-Strung Arbalest", 61, "weapon", "bow", "steel", 3.4, 10500, "Crank-drawn steel prod launching heavy bodkin bolts.", stats={"damage": 92, "crit": 6}, tier_group="mid_high", length_cm=95),
    "whalebone_greatbow": _item("whalebone_greatbow", "Whalebone Greatbow", 75, "weapon", "bow", "bone", 1.8, 17300, "Massive curved rib limbs capable of downing sky drakes.", stats={"damage": 112, "crit": 7}, tier_group="mid_high", length_cm=178),
    "storm_tendon_recurve": _item("storm_tendon_recurve", "Storm-Tendon Recurve", 87, "weapon", "bow", "dragon_sinew", 1.3, 25900, "Snaps flat with a crack like splitting timber.", stats={"damage": 130, "crit": 9}, tier_group="mid_high", length_cm=150),
    "star_iron_windlance_bow": _item("star_iron_windlance_bow", "Star-Iron Windlance Bow", 96, "weapon", "bow", "star_iron", 1.6, 36400, "Laminated meteoric laths that drive arrows through stone.", stats={"damage": 146, "crit": 10}, tier_group="mid_high", length_cm=162),
    "harbor_smith_warhammer": _item("harbor_smith_warhammer", "Harbor-Smith Warhammer", 20, "weapon", "mace", "steel", 2.3, 1120, "Square hammer face paired with a stout crow's-beak spike.", stats={"damage": 36, "block": 2}, tier_group="mid_high", length_cm=76),
    "iron_flail_of_the_dike": _item("iron_flail_of_the_dike", "Iron Flail of the Dike", 34, "weapon", "mace", "steel", 2.6, 3050, "Linked iron head that wraps cleanly around raised shields.", stats={"damage": 55}, tier_group="mid_high", length_cm=88),
    "granite_headed_maul": _item("granite_headed_maul", "Granite-Headed Maul", 48, "weapon", "mace", "stone", 4.4, 6100, "Banded basalt block mounted on a steel-sleeved haft.", stats={"damage": 78}, tier_group="mid_high", length_cm=122),
    "sanctuary_silver_mace": _item("sanctuary_silver_mace", "Sanctuary Silver Mace", 62, "weapon", "mace", "silver_steel", 2.1, 10900, "Flanged silver head consecrated against crypt undead.", stats={"damage": 94, "spirit": 5}, tier_group="mid_high", length_cm=78),
    "abyssal_anchor_hammer": _item("abyssal_anchor_hammer", "Abyssal Anchor Hammer", 76, "weapon", "mace", "bronze", 4.8, 17900, "Forged from a salvaged ship fluke; crushes carapace and plate.", stats={"damage": 115}, tier_group="mid_high", length_cm=118),
    "thunder_bronze_warmace": _item("thunder_bronze_warmace", "Thunder-Bronze Warmace", 89, "weapon", "mace", "star_iron", 3, 27200, "Hollow resonant head that rattles armor seams on contact.", stats={"damage": 134, "block": 4}, tier_group="mid_high", length_cm=86),
    "world_pillar_greatmaul": _item("world_pillar_greatmaul", "World-Pillar Greatmaul", 99, "weapon", "mace", "star_iron", 5.2, 40500, "Colossal octagonal warhammer built for Anchor Boss battles.", stats={"damage": 154}, tier_group="mid_high", length_cm=134),
    "iron_barbute_helm": _item("iron_barbute_helm", "Iron Barbute Helm", 16, "helm", "armor", "iron", 2.2, 740, "Open-faced T-visor helm offering clear sightlines.", stats={"armor": 20}, tier_group="mid_high"),
    "cured_wyvern_hood": _item("cured_wyvern_hood", "Cured Wyvern Hood", 26, "helm", "armor", "leather", 0.9, 1750, "Supple scale-lined cowl that sheds rain and sparks.", stats={"armor": 26, "dodge": 3}, tier_group="mid_high"),
    "valenholm_sallet": _item("valenholm_sallet", "Valenholm Sallet", 36, "helm", "armor", "steel", 2.4, 3400, "Swept tail protects the neck from rear strikes.", stats={"armor": 36, "block": 2}, tier_group="mid_high"),
    "silversmith_circlet": _item("silversmith_circlet", "Silversmith Circlet", 46, "helm", "armor", "silver", 0.35, 5500, "Engraved brow band favored by guild scholars.", stats={"armor": 22, "spell_power": 28}, tier_group="mid_high"),
    "blackavar_greathelm": _item("blackavar_greathelm", "Blackavar Greathelm", 56, "helm", "armor", "steel", 3.1, 8600, "Flat-topped barrel steel padded with quilted horsehair.", stats={"armor": 54, "block": 4}, tier_group="mid_high"),
    "fey_woven_hood": _item("fey_woven_hood", "Fey-Woven Hood", 66, "helm", "armor", "astral_silk", 0.3, 12800, "Shimmering green cowl that keeps vision sharp in fog.", stats={"armor": 38, "dodge": 6, "spell_power": 36}, tier_group="mid_high"),
    "abyssal_shell_casque": _item("abyssal_shell_casque", "Abyssal Shell Casque", 76, "helm", "armor", "coral_steel", 2.6, 17800, "Fluted sea-chitin crest reinforced with bronze ribs.", stats={"armor": 72, "block": 5}, tier_group="mid_high"),
    "rift_touched_diadem": _item("rift_touched_diadem", "Rift-Touched Diadem", 84, "helm", "armor", "mithril", 0.4, 23200, "Cool pale alloy band humming softly near mana storms.", stats={"armor": 46, "spell_power": 54}, tier_group="mid_high"),
    "sky_iron_armet": _item("sky_iron_armet", "Sky-Iron Armet", 92, "helm", "armor", "star_iron", 2.9, 31400, "Hinged cheekplates lock tight against dragonfire.", stats={"armor": 88, "block": 7}, tier_group="mid_high"),
    "sovereign_crest_helm": _item("sovereign_crest_helm", "Sovereign Crest Helm", 98, "helm", "armor", "star_iron", 2.8, 39000, "Fluted parade-grade combat helm of Valenholm's royal guard.", stats={"armor": 98, "parry": 6}, tier_group="mid_high"),
    "tempered_scale_hauberk": _item("tempered_scale_hauberk", "Tempered Scale Hauberk", 17, "chest", "armor", "steel", 8.5, 860, "Overlapping steel scales sewn onto heavy linen.", stats={"armor": 30}, tier_group="mid_high"),
    "marsh_stalker_cuirass": _item("marsh_stalker_cuirass", "Marsh Stalker Cuirass", 27, "chest", "armor", "leather", 3.6, 1950, "Boiled bog-elk leather shaped tight for agile hunters.", stats={"armor": 36, "dodge": 4}, tier_group="mid_high"),
    "valenholm_plate_corselet": _item("valenholm_plate_corselet", "Valenholm Plate Corselet", 37, "chest", "armor", "steel", 9.8, 3750, "Fluted breastplate built to deflect lances and claws.", stats={"armor": 52, "block": 4}, tier_group="mid_high"),
    "cosmologist_star_robe": _item("cosmologist_star_robe", "Cosmologist Star Robe", 47, "chest", "armor", "velvet", 1.6, 5900, "Deep indigo wool embroidered with the three lunar tracks.", stats={"armor": 30, "spell_power": 38, "mana_regen": 6}, tier_group="mid_high"),
    "blackavar_full_breastplate": _item("blackavar_full_breastplate", "Blackavar Full Breastplate", 57, "chest", "armor", "steel", 11.2, 9100, "Heavy matte steel forged for cavern vanguard tanks.", stats={"armor": 76, "block": 6}, tier_group="mid_high"),
    "shadow_silk_brigandine": _item("shadow_silk_brigandine", "Shadow-Silk Brigandine", 67, "chest", "armor", "astral_silk", 4.1, 13400, "Mithril plates hidden inside silent dark silk.", stats={"armor": 68, "dodge": 8}, tier_group="mid_high"),
    "sunken_bronze_lorica": _item("sunken_bronze_lorica", "Sunken-Bronze Lorica", 77, "chest", "armor", "bronze", 10.4, 18600, "Segmented sea-bronze bands articulated at the waist.", stats={"armor": 98, "block": 7}, tier_group="mid_high"),
    "rift_weaver_vestments": _item("rift_weaver_vestments", "Rift-Weaver Vestments", 85, "chest", "armor", "astral_silk", 1.5, 24400, "Layered silver thread that grounds stray lightning arcs.", stats={"armor": 58, "spell_power": 68, "mana_regen": 10}, tier_group="mid_high"),
    "drake_scale_harness": _item("drake_scale_harness", "Drake-Scale Harness", 93, "chest", "armor", "dragonscale", 9.2, 32800, "Interlocking crimson scales backed by quilted silk.", stats={"armor": 118, "block": 8}, tier_group="mid_high"),
    "valenholm_bastion_plate": _item("valenholm_bastion_plate", "Valenholm Bastion Plate", 100, "chest", "armor", "star_iron", 12, 42000, "Pinnacle articulated war-plate forged for the Last Night.", stats={"armor": 132, "block": 10, "parry": 5}, tier_group="mid_high"),
    "riveted_iron_greaves": _item("riveted_iron_greaves", "Riveted Iron Greaves", 16, "legs", "armor", "iron", 4, 720, "Stout shin and knee plates buckled over boiled hide.", stats={"armor": 22}, tier_group="mid_high"),
    "wolfskin_ranger_leggings": _item("wolfskin_ranger_leggings", "Wolfskin Ranger Leggings", 26, "legs", "armor", "leather", 2.1, 1700, "Supple fur-lined breeches silent in dry bracken.", stats={"armor": 27, "dodge": 3}, tier_group="mid_high"),
    "steel_cuisse_and_poleyns": _item("steel_cuisse_and_poleyns", "Steel Cuisse and Poleyns", 36, "legs", "armor", "steel", 5.2, 3300, "Articulated thigh guards with winged knee cops.", stats={"armor": 40, "block": 2}, tier_group="mid_high"),
    "indigo_scholar_trousers": _item("indigo_scholar_trousers", "Indigo Scholar Trousers", 46, "legs", "armor", "velvet", 0.9, 5400, "Reinforced hem stitched with copper grounding wire.", stats={"armor": 24, "spell_power": 24}, tier_group="mid_high"),
    "blackavar_plate_tassets": _item("blackavar_plate_tassets", "Blackavar Plate Tassets", 56, "legs", "armor", "steel", 6.1, 8400, "Laminated hip plates guarding against sweeping claws.", stats={"armor": 60, "block": 4}, tier_group="mid_high"),
    "night_stride_chausses": _item("night_stride_chausses", "Night-Stride Chausses", 66, "legs", "armor", "leather", 2.4, 12500, "Flexible wyvern-hide legs built for rapid sidesteps.", stats={"armor": 54, "dodge": 7}, tier_group="mid_high"),
    "coral_plated_greaves": _item("coral_plated_greaves", "Coral-Plated Greaves", 76, "legs", "armor", "coral_steel", 5.8, 17600, "Salt-hardened shin armor resistant to crushing jaws.", stats={"armor": 78, "block": 5}, tier_group="mid_high"),
    "astral_threaded_leggings": _item("astral_threaded_leggings", "Astral-Threaded Leggings", 84, "legs", "armor", "astral_silk", 1.1, 22900, "Featherlight weave that warms automatically in frost.", stats={"armor": 48, "spell_power": 46}, tier_group="mid_high"),
    "sky_iron_war_greaves": _item("sky_iron_war_greaves", "Sky-Iron War Greaves", 92, "legs", "armor", "star_iron", 6.4, 31000, "Full-wrap meteoric steel fitted with articulated ankles.", stats={"armor": 94, "block": 6}, tier_group="mid_high"),
    "dragonscale_leg_guards": _item("dragonscale_leg_guards", "Dragonscale Leg Guards", 97, "legs", "armor", "dragonscale", 5.6, 37500, "Shingled crimson scales riveted onto dark leather.", stats={"armor": 104, "dodge": 5}, tier_group="mid_high"),
    "iron_shod_patrol_boots": _item("iron_shod_patrol_boots", "Iron-Shod Patrol Boots", 17, "boots", "armor", "leather", 1.8, 790, "Reinforced toe caps and thick oak-tanned soles.", stats={"armor": 18}, tier_group="mid_high"),
    "soft_fen_moccasins": _item("soft_fen_moccasins", "Soft Fen Moccasins", 27, "boots", "armor", "leather", 0.7, 1820, "Whisper-quiet deerhide soles that grip mossy stone.", stats={"armor": 22, "dodge": 4}, tier_group="mid_high"),
    "steel_sabatons": _item("steel_sabatons", "Steel Sabatons", 37, "boots", "armor", "steel", 2.9, 3550, "Overlapping foot plates built to hold ground in a shield wall.", stats={"armor": 34, "block": 3}, tier_group="mid_high"),
    "tide_walker_leather_boots": _item("tide_walker_leather_boots", "Tide-Walker Leather Boots", 47, "boots", "armor", "leather", 1.4, 5700, "Waxed thigh-high boots that shed freezing surf.", stats={"armor": 32, "dodge": 5}, tier_group="mid_high"),
    "blackavar_iron_treads": _item("blackavar_iron_treads", "Blackavar Iron Treads", 57, "boots", "armor", "steel", 3.4, 8800, "Cleated steel soles that refuse to slip on wet shale.", stats={"armor": 50, "block": 4}, tier_group="mid_high"),
    "fey_step_slippers": _item("fey_step_slippers", "Fey-Step Slippers", 67, "boots", "armor", "astral_silk", 0.45, 13000, "Soft moss-green shoes that barely leave footprints.", stats={"armor": 36, "dodge": 8, "spell_power": 22}, tier_group="mid_high"),
    "sunken_bronze_sabatons": _item("sunken_bronze_sabatons", "Sunken-Bronze Sabatons", 77, "boots", "armor", "bronze", 3.2, 18100, "Weighted sea-bronze boots for steady footing in surge currents.", stats={"armor": 66, "block": 5}, tier_group="mid_high"),
    "rift_runner_boots": _item("rift_runner_boots", "Rift-Runner Boots", 85, "boots", "armor", "leather", 1.2, 23800, "Elastic sinew lacing springs back on every stride.", stats={"armor": 58, "dodge": 10}, tier_group="mid_high"),
    "sky_iron_greave_boots": _item("sky_iron_greave_boots", "Sky-Iron Greave Boots", 93, "boots", "armor", "star_iron", 3.5, 32100, "Meteoric steel footgear that sparks on basalt.", stats={"armor": 80, "block": 6}, tier_group="mid_high"),
    "sovereign_stride_sabatons": _item("sovereign_stride_sabatons", "Sovereign Stride Sabatons", 96, "boots", "armor", "star_iron", 3.1, 36200, "Balanced masterwork sabatons forged for tireless marches.", stats={"armor": 86, "parry": 4}, tier_group="mid_high"),
    "chain_backed_gloves": _item("chain_backed_gloves", "Chain-Backed Gloves", 18, "gloves", "armor", "iron", 1.1, 880, "Fine iron rings sewn across supple goatskin palms.", stats={"armor": 18, "parry": 2}, tier_group="mid_high"),
    "archer_horn_bracers": _item("archer_horn_bracers", "Archer Horn Bracers", 28, "gloves", "armor", "horn", 0.6, 1980, "Polished horn finger tabs and wrist guards.", stats={"armor": 22, "crit": 4}, tier_group="mid_high"),
    "fluted_steel_gauntlets": _item("fluted_steel_gauntlets", "Fluted Steel Gauntlets", 38, "gloves", "armor", "steel", 2.1, 3850, "Articulated steel fingers that lock firmly around a hilt.", stats={"armor": 36, "parry": 3}, tier_group="mid_high"),
    "alchemist_asbestos_gloves": _item("alchemist_asbestos_gloves", "Alchemist Asbestos Gloves", 48, "gloves", "armor", "linen", 0.5, 6050, "Fire-resistant woven cuffs for handling volatile flasks.", stats={"armor": 24, "spell_power": 28}, tier_group="mid_high"),
    "blackavar_crusher_gauntlets": _item("blackavar_crusher_gauntlets", "Blackavar Crusher Gauntlets", 58, "gloves", "armor", "steel", 2.4, 9300, "Weighted knuckle ridges built for brawlers and knights.", stats={"armor": 52, "damage": 5}, tier_group="mid_high"),
    "silk_lined_duelist_gloves": _item("silk_lined_duelist_gloves", "Silk-Lined Duelist Gloves", 68, "gloves", "armor", "leather", 0.55, 13600, "Razor-thin grip sensitivity with hidden mithril cuffs.", stats={"armor": 44, "parry": 7, "crit": 5}, tier_group="mid_high"),
    "coral_ribbed_vambraces": _item("coral_ribbed_vambraces", "Coral-Ribbed Vambraces", 78, "gloves", "armor", "coral_steel", 2.2, 18900, "Curved forearm plates that deflect serrated fangs.", stats={"armor": 68, "block": 5}, tier_group="mid_high"),
    "astral_channeler_wraps": _item("astral_channeler_wraps", "Astral Channeler Wraps", 86, "gloves", "armor", "astral_silk", 0.35, 24800, "Silver-stitched hand wraps that steady complex gestures.", stats={"armor": 42, "spell_power": 56}, tier_group="mid_high"),
    "drake_claw_gauntlets": _item("drake_claw_gauntlets", "Drake-Claw Gauntlets", 94, "gloves", "armor", "dragonscale", 2, 33600, "Tipped with trimmed drake talons for ferocious parries.", stats={"armor": 82, "parry": 8, "damage": 6}, tier_group="mid_high"),
    "star_iron_lock_gauntlets": _item("star_iron_lock_gauntlets", "Star-Iron Lock Gauntlets", 99, "gloves", "armor", "star_iron", 2.5, 40200, "Masterwork gauntlets that never lose grip even under giant blows.", stats={"armor": 92, "block": 7, "parry": 7}, tier_group="mid_high"),
    "oiled_sea_otter_cloak": _item("oiled_sea_otter_cloak", "Oiled Sea-Otter Cloak", 19, "cloak", "armor", "fur", 1.5, 990, "Sheds freezing harbor spray without gaining weight.", stats={"armor": 18, "dodge": 2}, tier_group="mid_high"),
    "moss_camo_stalker_cape": _item("moss_camo_stalker_cape", "Moss-Camo Stalker Cape", 29, "cloak", "armor", "wool", 1.1, 2150, "Dappled forest weave favored by overworld scouts.", stats={"armor": 24, "dodge": 4}, tier_group="mid_high"),
    "valenholm_guard_mantle": _item("valenholm_guard_mantle", "Valenholm Guard Mantle", 39, "cloak", "armor", "wool", 1.7, 4100, "Heavy blue wool clasped with a cast-iron anchor pin.", stats={"armor": 34, "block": 2}, tier_group="mid_high"),
    "silver_moon_shawl": _item("silver_moon_shawl", "Silver Moon Shawl", 49, "cloak", "armor", "silk", 0.6, 6300, "Pale lunar silk that shimmers under twilight clouds.", stats={"armor": 26, "spell_power": 32, "mana_regen": 5}, tier_group="mid_high"),
    "wyvern_wing_greatcloak": _item("wyvern_wing_greatcloak", "Wyvern-Wing Greatcloak", 59, "cloak", "armor", "leather", 2.2, 9600, "Tough leathery membrane that turns glancing arrows.", stats={"armor": 52, "dodge": 4}, tier_group="mid_high"),
    "mist_woven_drape": _item("mist_woven_drape", "Mist-Woven Drape", 69, "cloak", "armor", "astral_silk", 0.5, 14100, "Soft gray veil that blurs the wearer's silhouette.", stats={"armor": 46, "dodge": 9}, tier_group="mid_high"),
    "abyssal_kelp_mantle": _item("abyssal_kelp_mantle", "Abyssal Kelp Mantle", 79, "cloak", "armor", "coral_steel", 1.8, 19400, "Cured deep-sea fronds braided with fine bronze wire.", stats={"armor": 66, "spirit": 8}, tier_group="mid_high"),
    "rift_wind_shroud": _item("rift_wind_shroud", "Rift-Wind Shroud", 87, "cloak", "armor", "astral_silk", 0.55, 25600, "Billows slightly even in dead-still dungeon air.", stats={"armor": 56, "spell_power": 58, "dodge": 6}, tier_group="mid_high"),
    "crimson_drake_pelisse": _item("crimson_drake_pelisse", "Crimson Drake Pelisse", 95, "cloak", "armor", "dragonscale", 2.4, 34800, "Shoulder-draped hide that shrugs off scorching breath.", stats={"armor": 82, "block": 5}, tier_group="mid_high"),
    "sovereign_hearth_mantle": _item("sovereign_hearth_mantle", "Sovereign Hearth Mantle", 98, "cloak", "armor", "astral_silk", 1.6, 39400, "Warm crimson wool edged with silver-moon bullion.", stats={"armor": 88, "spirit": 12, "dodge": 5}, tier_group="mid_high"),
    "banded_oak_heater": _item("banded_oak_heater", "Banded Oak Heater", 18, "shield", "shield", "oak", 3.6, 940, "Flat-topped cavalry shield braced with iron straps.", stats={"armor": 24, "block": 11}, tier_group="mid_high"),
    "iron_spiked_targe": _item("iron_spiked_targe", "Iron-Spiked Targe", 28, "shield", "shield", "iron", 3.9, 2100, "Central boss ends in a blunt eight-centimeter punch spike.", stats={"armor": 34, "block": 14, "damage": 4}, tier_group="mid_high"),
    "valenholm_pavise": _item("valenholm_pavise", "Valenholm Pavise", 38, "shield", "shield", "steel", 6.2, 4000, "Tall rectangular shield built to shelter crossbowmen.", stats={"armor": 48, "block": 18}, tier_group="mid_high"),
    "silver_faced_buckler": _item("silver_faced_buckler", "Silver-Faced Buckler", 48, "shield", "shield", "silver_steel", 2.2, 6200, "Small gleaming disk that turns undead claws and spells.", stats={"armor": 38, "parry": 10, "block": 12}, tier_group="mid_high"),
    "blackavar_bulwark": _item("blackavar_bulwark", "Blackavar Bulwark", 58, "shield", "shield", "steel", 6.8, 9500, "Thick riveted wall-shield scarred by cavern trolls.", stats={"armor": 68, "block": 24}, tier_group="mid_high"),
    "mithril_rimmed_roundshield": _item("mithril_rimmed_roundshield", "Mithril-Rimmed Roundshield", 68, "shield", "shield", "mithril", 3.1, 13900, "Featherlight rim lets tanks snap blocks with minimal fatigue.", stats={"armor": 64, "block": 22, "parry": 8}, tier_group="mid_high"),
    "abyssal_carapace_aegis": _item("abyssal_carapace_aegis", "Abyssal Carapace Aegis", 78, "shield", "shield", "coral_steel", 5.4, 19200, "Domed shell of a giant trench crab bound in bronze.", stats={"armor": 88, "block": 28}, tier_group="mid_high"),
    "rift_ward_mirror_shield": _item("rift_ward_mirror_shield", "Rift-Ward Mirror Shield", 86, "shield", "shield", "astral_glass", 3.8, 25200, "Polished arcane surface disperses incoming bolt trajectories.", stats={"armor": 82, "block": 26, "spell_power": 24}, tier_group="mid_high"),
    "dragon_scale_tower_shield": _item("dragon_scale_tower_shield", "Dragon-Scale Tower Shield", 94, "shield", "shield", "dragonscale", 6.5, 34200, "Massive curved plate shingled in heat-proof scales.", stats={"armor": 108, "block": 34}, tier_group="mid_high"),
    "star_iron_citadel_shield": _item("star_iron_citadel_shield", "Star-Iron Citadel Shield", 100, "shield", "shield", "star_iron", 7, 42500, "Unflinching meteoric wall-shield forged for Valenholm's bravest.", stats={"armor": 120, "block": 40}, tier_group="mid_high"),
    "iron_band_of_steadiness": _item("iron_band_of_steadiness", "Iron Band of Steadiness", 16, "ring", "jewelry", "iron", 0.04, 650, "Heavy plain hoop that settles a trembling sword arm.", stats={"parry": 3}, tier_group="mid_high"),
    "amber_seal_of_the_marsh": _item("amber_seal_of_the_marsh", "Amber Seal of the Marsh", 22, "ring", "jewelry", "amber", 0.04, 1250, "Warm resin stone set in braided copper.", stats={"health_max": 25}, tier_group="mid_high"),
    "silver_harbor_signet": _item("silver_harbor_signet", "Silver Harbor Signet", 28, "ring", "jewelry", "silver", 0.05, 2000, "Stamped with an anchor; worn by veteran caravan guards.", stats={"armor": 8, "block": 3}, tier_group="mid_high"),
    "garnet_spark_ring": _item("garnet_spark_ring", "Garnet Spark Ring", 35, "ring", "jewelry", "gold", 0.04, 3150, "Deep red cabochon that sharpens offensive spells.", stats={"spell_power": 20, "crit": 3}, tier_group="mid_high"),
    "jade_viper_coil": _item("jade_viper_coil", "Jade Viper Coil", 42, "ring", "jewelry", "jade", 0.04, 4600, "Carved green serpent winding twice around the finger.", stats={"dodge": 5, "crit": 4}, tier_group="mid_high"),
    "quartz_tide_loop": _item("quartz_tide_loop", "Quartz Tide Loop", 50, "ring", "jewelry", "quartz", 0.04, 6500, "Clear stone ring that steadies mana flow.", stats={"mana_max": 45, "mana_regen": 6}, tier_group="mid_high"),
    "blackavar_iron_signet": _item("blackavar_iron_signet", "Blackavar Iron Signet", 58, "ring", "jewelry", "steel", 0.06, 9200, "Square-faced iron ring worn by mountain delvers.", stats={"damage": 8, "armor": 12}, tier_group="mid_high"),
    "moonstone_crescent_band": _item("moonstone_crescent_band", "Moonstone Crescent Band", 66, "ring", "jewelry", "silver", 0.04, 12600, "Glows faintly blue whenever the Silver Moon rises.", stats={"heal_power": 38, "spirit": 8}, tier_group="mid_high"),
    "crimson_ruby_knuckle_ring": _item("crimson_ruby_knuckle_ring", "Crimson Ruby Knuckle Ring", 74, "ring", "jewelry", "gold", 0.05, 16800, "Heavy gold band carrying a rough-cut ruby.", stats={"damage": 14, "crit": 6}, tier_group="mid_high"),
    "abyssal_pearl_ring": _item("abyssal_pearl_ring", "Abyssal Pearl Ring", 80, "ring", "jewelry", "pearl", 0.04, 20400, "Dark sea-pearl mounted in salt-proof bronze.", stats={"mana_regen": 11, "spell_power": 42}, tier_group="mid_high"),
    "mithril_duelist_loop": _item("mithril_duelist_loop", "Mithril Duelist Loop", 86, "ring", "jewelry", "mithril", 0.03, 24900, "Light as wire, etched for razor-fast blade turns.", stats={"parry": 10, "dodge": 8}, tier_group="mid_high"),
    "rift_crystal_signet": _item("rift_crystal_signet", "Rift-Crystal Signet", 91, "ring", "jewelry", "astral_glass", 0.04, 29800, "Refracts candle flame into seven sharp needles.", stats={"spell_power": 62, "crit": 7}, tier_group="mid_high"),
    "drake_tooth_gold_band": _item("drake_tooth_gold_band", "Drake-Tooth Gold Band", 95, "ring", "jewelry", "gold", 0.06, 35000, "Tiny polished talon set into thick hammered gold.", stats={"damage": 20, "health_max": 90}, tier_group="mid_high"),
    "sovereign_three_moon_ring": _item("sovereign_three_moon_ring", "Sovereign Three-Moon Ring", 98, "ring", "jewelry", "star_iron", 0.05, 39500, "Three tiny gemstones representing Silver, Crimson, and Umbral moons.", stats={"damage": 16, "spell_power": 55, "armor": 20}, tier_group="mid_high"),
    "copper_tide_medallion": _item("copper_tide_medallion", "Copper Tide Medallion", 17, "amulet", "jewelry", "copper", 0.09, 720, "Engraved with wave lines to calm rough crossings.", stats={"spirit": 4, "health_max": 20}, tier_group="mid_high"),
    "wolf_fang_torc": _item("wolf_fang_torc", "Wolf-Fang Torc", 23, "amulet", "jewelry", "bone", 0.12, 1380, "Braided iron collar strung with three alpha fangs.", stats={"damage": 5, "crit": 3}, tier_group="mid_high"),
    "valenholm_beacon_pendant": _item("valenholm_beacon_pendant", "Valenholm Beacon Pendant", 29, "amulet", "jewelry", "silver", 0.08, 2200, "Miniature lighthouse charm favored by harbor watchmen.", stats={"armor": 10, "light": 2}, tier_group="mid_high"),
    "emerald_fern_brooch": _item("emerald_fern_brooch", "Emerald Fern Brooch", 36, "amulet", "jewelry", "emerald", 0.07, 3400, "Leaf-shaped clasp carrying the scent of rain-washed pine.", stats={"heal_power": 24, "mana_regen": 4}, tier_group="mid_high"),
    "obsidian_ward_locket": _item("obsidian_ward_locket", "Obsidian Ward Locket", 43, "amulet", "jewelry", "obsidian", 0.1, 4850, "Dark glass disk that drinks stray hex sparks.", stats={"armor": 16, "spirit": 7}, tier_group="mid_high"),
    "silver_compass_charm": _item("silver_compass_charm", "Silver Compass Charm", 51, "amulet", "jewelry", "silver", 0.09, 6800, "Tiny gimbaled rose that keeps delvers oriented underground.", stats={"dodge": 6, "navigation": 5}, tier_group="mid_high"),
    "crimson_ember_talisman": _item("crimson_ember_talisman", "Crimson Ember Talisman", 59, "amulet", "jewelry", "gold", 0.1, 9600, "Warm red stone that quickens offensive casting.", stats={"spell_power": 36, "crit": 5}, tier_group="mid_high"),
    "sunken_gold_gorget": _item("sunken_gold_gorget", "Sunken-Gold Gorget", 67, "amulet", "jewelry", "gold", 0.35, 13200, "Broad hammered collar recovered from pre-flood wrecks.", stats={"armor": 28, "block": 6}, tier_group="mid_high"),
    "fey_amber_choker": _item("fey_amber_choker", "Fey-Amber Choker", 75, "amulet", "jewelry", "amber", 0.08, 17400, "Golden resin holding a frost-white fern frond.", stats={"mana_max": 80, "spell_power": 46}, tier_group="mid_high"),
    "abyssal_nautilus_pendant": _item("abyssal_nautilus_pendant", "Abyssal Nautilus Pendant", 81, "amulet", "jewelry", "pearl", 0.11, 21200, "Chambered shell lined in dark mother-of-pearl.", stats={"heal_power": 58, "spirit": 12}, tier_group="mid_high"),
    "sky_iron_oath_torc": _item("sky_iron_oath_torc", "Sky-Iron Oath Torc", 87, "amulet", "jewelry", "star_iron", 0.28, 25800, "Twisted meteoric neck-ring worn by frontline champions.", stats={"health_max": 110, "parry": 8}, tier_group="mid_high"),
    "rift_prism_amulet": _item("rift_prism_amulet", "Rift-Prism Amulet", 92, "amulet", "jewelry", "astral_glass", 0.09, 31200, "Three-sided crystal focusing raw mana without heat.", stats={"spell_power": 68, "mana_regen": 14}, tier_group="mid_high"),
    "wyrm_heart_pendant": _item("wyrm_heart_pendant", "Wyrm-Heart Pendant", 96, "amulet", "jewelry", "dragonbone", 0.14, 36600, "Carved drake bone cradling a glowing coal-red ruby.", stats={"damage": 22, "health_max": 130}, tier_group="mid_high"),
    "tri_moon_sovereign_medallion": _item("tri_moon_sovereign_medallion", "Tri-Moon Sovereign Medallion", 100, "amulet", "jewelry", "star_iron", 0.15, 42800, "Ceremonial chain of the Valenholm high watch.", stats={"health_max": 150, "mana_max": 120, "armor": 26}, tier_group="mid_high"),
    "crimson_mending_draught": _item("crimson_mending_draught", "Crimson Mending Draught", 18, "consumable", "potion", "herb", 0.3, 240, "Strong red tonic that closes deep lacerations.", stats={"heal_hp": 220}, tier_group="mid_high", uses=1),
    "azure_focus_elixir": _item("azure_focus_elixir", "Azure Focus Elixir", 20, "consumable", "potion", "herb", 0.3, 260, "Cool blue distillation restoring depleted casting reserves.", stats={"heal_mana": 160}, tier_group="mid_high", uses=1),
    "ironbark_skin_tonic": _item("ironbark_skin_tonic", "Ironbark Skin Tonic", 24, "consumable", "potion", "herb", 0.3, 340, "Thick bitter sap that toughens skin for ten minutes.", stats={"armor_buff": 15}, tier_group="mid_high", uses=1),
    "wind_stride_tincture": _item("wind_stride_tincture", "Wind-Stride Tincture", 28, "consumable", "potion", "herb", 0.25, 420, "Light herbal draft sharpening footwork and balance.", stats={"dodge_buff": 8}, tier_group="mid_high", uses=1),
    "sea_salt_purging_phial": _item("sea_salt_purging_phial", "Sea-Salt Purging Phial", 32, "consumable", "potion", "mineral", 0.25, 490, "Flushes venoms, rot, and bog fevers in one swallow.", stats={"cleanse_poison": 4, "cleanse_bleed": 2}, tier_group="mid_high", uses=1),
    "deep_red_vitality_flask": _item("deep_red_vitality_flask", "Deep-Red Vitality Flask", 38, "consumable", "potion", "herb", 0.35, 680, "Concentrated surgeon's brew for mid-tier dungeon pushes.", stats={"heal_hp": 420}, tier_group="mid_high", uses=1),
    "silver_moon_mana_phial": _item("silver_moon_mana_phial", "Silver Moon Mana Phial", 42, "consumable", "potion", "herb", 0.3, 760, "Luminous silver liquid brewed under the full Silver Moon.", stats={"heal_mana": 320}, tier_group="mid_high", uses=1),
    "frost_ward_oil": _item("frost_ward_oil", "Frost-Ward Oil", 46, "consumable", "oil", "herb", 0.25, 860, "Warming clove balm rubbed onto armor against glacial cold.", stats={"cold_ward": 15}, tier_group="mid_high", uses=1),
    "flame_ward_oil": _item("flame_ward_oil", "Flame-Ward Oil", 50, "consumable", "oil", "herb", 0.25, 960, "Chalky salamander paste that blunts fire breath.", stats={"fire_ward": 15}, tier_group="mid_high", uses=1),
    "whetstone_viper_coating": _item("whetstone_viper_coating", "Viper-Bile Blade Oil", 54, "consumable", "oil", "venom", 0.2, 1120, "Tacky green poison brushed along steel edges before a boss pull.", stats={"poison_damage": 18}, tier_group="mid_high", uses=1),
    "grand_crimson_restorative": _item("grand_crimson_restorative", "Grand Crimson Restorative", 60, "consumable", "potion", "herb", 0.35, 1450, "Master apothecary elixir that knits shattered ribs.", stats={"heal_hp": 740}, tier_group="mid_high", uses=1),
    "grand_azure_restorative": _item("grand_azure_restorative", "Grand Azure Restorative", 64, "consumable", "potion", "herb", 0.35, 1580, "Refined astral distillate prized by raid healers.", stats={"heal_mana": 560}, tier_group="mid_high", uses=1),
    "stone_blood_vanguard_brew": _item("stone_blood_vanguard_brew", "Stone-Blood Vanguard Brew", 68, "consumable", "potion", "mineral", 0.4, 1820, "Heavy chalky draught that steadies a tank against knockbacks.", stats={"block_buff": 14, "armor_buff": 25}, tier_group="mid_high", uses=1),
    "quicksilver_reflex_vial": _item("quicksilver_reflex_vial", "Quicksilver Reflex Vial", 72, "consumable", "potion", "mineral", 0.25, 2050, "Sharp metallic tonic that heightens parry and dodge timing.", stats={"dodge_buff": 12, "parry_buff": 12}, tier_group="mid_high", uses=1),
    "abyssal_breath_draught": _item("abyssal_breath_draught", "Abyssal Breath Draught", 76, "consumable", "potion", "herb", 0.3, 2300, "Kelp-distilled tonic letting delvers breathe cleanly in flooded vaults.", stats={"water_breathing": 1}, tier_group="mid_high", uses=1),
    "sun_gold_panacea": _item("sun_gold_panacea", "Sun-Gold Panacea", 80, "consumable", "potion", "herb", 0.3, 2750, "Clears curses, poisons, and fatigue in a single burning sip.", stats={"cleanse_all": 1, "heal_hp": 500}, tier_group="mid_high", uses=1),
    "rift_clarity_elixir": _item("rift_clarity_elixir", "Rift-Clarity Elixir", 84, "consumable", "potion", "astral", 0.3, 3200, "Clear violet fluid that widens arcane focus.", stats={"spell_power_buff": 35, "heal_mana": 680}, tier_group="mid_high", uses=1),
    "sovereign_crimson_flask": _item("sovereign_crimson_flask", "Sovereign Crimson Flask", 88, "consumable", "potion", "herb", 0.35, 3800, "Royal-grade restorative carried into endgame vaults.", stats={"heal_hp": 1150}, tier_group="mid_high", uses=1),
    "dragon_blood_fury_tonic": _item("dragon_blood_fury_tonic", "Dragon-Blood Fury Tonic", 92, "consumable", "potion", "dragon", 0.35, 4400, "Fiery spiced liquor that drives strike force through the roof.", stats={"damage_buff": 28, "crit_buff": 8}, tier_group="mid_high", uses=1),
    "tri_moon_convergence_brew": _item("tri_moon_convergence_brew", "Tri-Moon Convergence Brew", 96, "consumable", "potion", "astral", 0.35, 5200, "Swirls with silver, red, and black eddies inside crystal glass.", stats={"heal_hp": 1000, "heal_mana": 850}, tier_group="mid_high", uses=1),
    "last_night_summit_cordial": _item("last_night_summit_cordial", "Last Night Summit Cordial", 98, "consumable", "potion", "herb", 0.4, 5800, "Warming alpine elixir saved for the final climb before Submersion.", stats={"heal_hp": 1350, "stamina": 100}, tier_group="mid_high", uses=1),
    "bog_iron_ingot": _item("bog_iron_ingot", "Bog-Iron Ingot", 16, "material", "material", "iron", 1.5, 180, "Dense dark iron smelted from coastal peat ore.", stats={}, tier_group="mid_high"),
    "cured_marsh_wyvern_hide": _item("cured_marsh_wyvern_hide", "Cured Marsh-Wyvern Hide", 22, "material", "material", "leather", 1.2, 320, "Tough pebbled leather prized by Valenholm armorers.", stats={}, tier_group="mid_high"),
    "tempered_harbor_steel_bar": _item("tempered_harbor_steel_bar", "Tempered Harbor-Steel Bar", 26, "material", "material", "steel", 1.6, 460, "Clean crucible steel ready for swordsmithing.", stats={}, tier_group="mid_high"),
    "arachnid_silk_spool": _item("arachnid_silk_spool", "Arachnid Silk Spool", 30, "material", "material", "silk", 0.3, 620, "Tensile cavern thread stronger than hemp of triple thickness.", stats={}, tier_group="mid_high"),
    "silver_vein_ore": _item("silver_vein_ore", "Silver-Vein Ore", 35, "material", "material", "silver", 1.8, 840, "Unrefined highland quartz veined with bright silver.", stats={}, tier_group="mid_high"),
    "cold_iron_rivets": _item("cold_iron_rivets", "Cold-Iron Rivets", 40, "material", "material", "iron", 0.8, 1080, "Hand-forged fasteners that unsettle fey creatures.", stats={}, tier_group="mid_high"),
    "sunken_bronze_plate": _item("sunken_bronze_plate", "Sunken-Bronze Plate", 45, "material", "material", "bronze", 2, 1420, "Salt-cured alloy recovered from drowned sea vaults.", stats={}, tier_group="mid_high"),
    "alchemical_quicksilver_vial": _item("alchemical_quicksilver_vial", "Alchemical Quicksilver Vial", 50, "material", "material", "mineral", 0.5, 1850, "Heavy liquid silver used to bind high-tier potions.", stats={}, tier_group="mid_high"),
    "mithril_filigree_wire": _item("mithril_filigree_wire", "Mithril Filigree Wire", 55, "material", "material", "mithril", 0.25, 2400, "Fine silvery wire spun for runic inlays.", stats={}, tier_group="mid_high"),
    "wyvern_wing_sinew": _item("wyvern_wing_sinew", "Wyvern-Wing Sinew", 60, "material", "material", "bone", 0.35, 3100, "Elastic tendon prized by master bowyers.", stats={}, tier_group="mid_high"),
    "abyssal_coral_shard": _item("abyssal_coral_shard", "Abyssal Coral Shard", 65, "material", "material", "coral", 0.9, 3900, "Razor-hard reef stone grown in crushing trench depths.", stats={}, tier_group="mid_high"),
    "crimson_steel_billet": _item("crimson_steel_billet", "Crimson-Steel Billet", 70, "material", "material", "crimson_steel", 1.8, 4900, "Red-sheened alloy folded under the Crimson Moon.", stats={}, tier_group="mid_high"),
    "storm_glass_dust": _item("storm_glass_dust", "Storm-Glass Dust", 74, "material", "material", "glass", 0.2, 5800, "Crushed lightning-fused sand humming with static.", stats={}, tier_group="mid_high"),
    "astral_silk_bolt": _item("astral_silk_bolt", "Astral-Silk Bolt", 78, "material", "material", "astral_silk", 0.7, 7100, "Cool iridescent fabric woven in high sky-temples.", stats={}, tier_group="mid_high"),
    "umbral_obsidian_core": _item("umbral_obsidian_core", "Umbral Obsidian Core", 82, "material", "material", "obsidian", 1.1, 8600, "Jet-black volcanic heart that absorbs stray light.", stats={}, tier_group="mid_high"),
    "rift_crystal_prism": _item("rift_crystal_prism", "Rift-Crystal Prism", 86, "material", "material", "astral_glass", 0.6, 10400, "Resonant shard harvested from unstable planar tears.", stats={}, tier_group="mid_high"),
    "star_iron_ingot": _item("star_iron_ingot", "Star-Iron Ingot", 90, "material", "material", "star_iron", 2.1, 13200, "Heavy meteoric metal worked only in white-hot forges.", stats={}, tier_group="mid_high"),
    "elder_dragon_scale": _item("elder_dragon_scale", "Elder Dragon Scale", 93, "material", "material", "dragonscale", 1.4, 16500, "Palm-sized crimson scale impervious to ordinary fire.", stats={}, tier_group="mid_high"),
    "wyrm_marrow_flask": _item("wyrm_marrow_flask", "Wyrm-Marrow Flask", 95, "material", "material", "dragon", 0.4, 19200, "Smoldering golden catalyst for apex alchemy.", stats={}, tier_group="mid_high"),
    "sovereign_wax_catalyst": _item("sovereign_wax_catalyst", "Sovereign Wax Catalyst", 97, "material", "material", "reagent", 0.2, 22400, "Rare binder used by Valenholm master artificers.", stats={}, tier_group="mid_high"),
    "three_moon_ambergris": _item("three_moon_ambergris", "Three-Moon Ambergris", 99, "material", "material", "reagent", 0.3, 26000, "Waxy sea treasure washed ashore only after convergence.", stats={}, tier_group="mid_high"),
    "anchor_boss_heartstone": _item("anchor_boss_heartstone", "Anchor-Boss Heartstone", 100, "material", "material", "crystal", 0.8, 32000, "Crystallized trophy pulled from a fallen Anchor Boss.", stats={}, tier_group="mid_high"),
}

# ---------------------------------------------------------------------------
# Sage-Appraisal Unidentified Items (34 items)
# ---------------------------------------------------------------------------

UNIDENTIFIED_ITEMS: dict[str, dict[str, Any]] = {
    "unid_salt_caked_blade": {
        "key": "unid_salt_caked_blade",
        "name": "Salt-Caked Straight Blade",
        "unidentified_name": "Salt-Caked Straight Blade",
        "true_name": "Harbor-Master's Cutwater",
        "sage_fee_silver": 4,
        "level": 12,
        "slot": "weapon",
        "category": "sword",
        "material": "steel",
        "weight_kg": 1.45,
        "value_copper": 980,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 104,
        "origin_lore": "Forged for the Valenholm customs cutters who chased smugglers through harbor fog.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 4 silver.",
        "properties": {"damage":24,"parry":4,"note":"Edge resists rust in flooded rooms."},
    },
    "unid_tarnished_signet": {
        "key": "unid_tarnished_signet",
        "name": "Tarnished Lead-Gray Signet",
        "unidentified_name": "Tarnished Lead-Gray Signet",
        "true_name": "Ring of the Tide-Scribe",
        "sage_fee_silver": 5,
        "level": 16,
        "slot": "ring",
        "category": "jewelry",
        "material": "silver",
        "weight_kg": 0.05,
        "value_copper": 1450,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 112,
        "origin_lore": "Worn by an early Valenholm hydrographer who charted the first Abyssal Low Tide.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 5 silver.",
        "properties": {"mana_regen":4,"navigation":4},
    },
    "unid_cracked_amber_orb": {
        "key": "unid_cracked_amber_orb",
        "name": "Cracked Amber Sphere",
        "unidentified_name": "Cracked Amber Sphere",
        "true_name": "Fen-Keeper's Ember Focus",
        "sage_fee_silver": 6,
        "level": 20,
        "slot": "focus",
        "category": "focus",
        "material": "amber",
        "weight_kg": 0.45,
        "value_copper": 2100,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 120,
        "origin_lore": "Seals a spark of marsh methane that flares cleanly when the holder speaks a ward.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 6 silver.",
        "properties": {"spell_power":28,"light":4},
    },
    "unid_verdigris_buckler": {
        "key": "unid_verdigris_buckler",
        "name": "Verdigris-Encrusted Disk",
        "unidentified_name": "Verdigris-Encrusted Disk",
        "true_name": "Sea-Bronze Parrying Buckler",
        "sage_fee_silver": 7,
        "level": 24,
        "slot": "shield",
        "category": "shield",
        "material": "bronze",
        "weight_kg": 2.3,
        "value_copper": 2650,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 128,
        "origin_lore": "Salvaged from a sunken merchant galley off Southcape after a storm surge.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 7 silver.",
        "properties": {"armor":30,"parry":8,"block":12},
    },
    "unid_wax_sealed_dirk": {
        "key": "unid_wax_sealed_dirk",
        "name": "Wax-Sealed Bone-Hilt Dirk",
        "unidentified_name": "Wax-Sealed Bone-Hilt Dirk",
        "true_name": "Quiet-Pier Stiletto",
        "sage_fee_silver": 8,
        "level": 28,
        "slot": "weapon",
        "category": "dagger",
        "material": "steel",
        "weight_kg": 0.38,
        "value_copper": 3200,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 136,
        "origin_lore": "Issued to undercover tax agents who audited Valenholm's night docks.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 8 silver.",
        "properties": {"damage":45,"crit":8,"dodge":3},
    },
    "unid_soot_stained_coif": {
        "key": "unid_soot_stained_coif",
        "name": "Soot-Stained Mail Coif",
        "unidentified_name": "Soot-Stained Mail Coif",
        "true_name": "Foundry-Guard Spark Hood",
        "sage_fee_silver": 9,
        "level": 30,
        "slot": "helm",
        "category": "armor",
        "material": "steel",
        "weight_kg": 1.9,
        "value_copper": 3500,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 140,
        "origin_lore": "Double-riveted iron links tempered in oil to shed forge cinders and fire bolts.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 9 silver.",
        "properties": {"armor":34,"fire_ward":8},
    },
    "unid_charred_ash_rod": {
        "key": "unid_charred_ash_rod",
        "name": "Charred Ashwood Baton",
        "unidentified_name": "Charred Ashwood Baton",
        "true_name": "Wand of the First Beacon",
        "sage_fee_silver": 10,
        "level": 34,
        "slot": "focus",
        "category": "focus",
        "material": "ashwood",
        "weight_kg": 0.4,
        "value_copper": 4200,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 148,
        "origin_lore": "Cut from the lightning-struck signal tower that stood above Valenholm's north bluff.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 10 silver.",
        "properties": {"spell_power":44,"crit":5},
    },
    "unid_dented_silver_gorget": {
        "key": "unid_dented_silver_gorget",
        "name": "Dented Silver Collar",
        "unidentified_name": "Dented Silver Collar",
        "true_name": "Warden's Throat-Guard",
        "sage_fee_silver": 11,
        "level": 36,
        "slot": "amulet",
        "category": "jewelry",
        "material": "silver",
        "weight_kg": 0.32,
        "value_copper": 4700,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 152,
        "origin_lore": "Carried by a Blackavar pass sentry who held a bridge against cavern wyverns.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 11 silver.",
        "properties": {"armor":22,"block":6,"health_max":40},
    },
    "unid_stained_silk_cape": {
        "key": "unid_stained_silk_cape",
        "name": "Mildewed Gray Cape",
        "unidentified_name": "Mildewed Gray Cape",
        "true_name": "Mist-Runner's Cloak",
        "sage_fee_silver": 12,
        "level": 40,
        "slot": "cloak",
        "category": "armor",
        "material": "silk",
        "weight_kg": 0.65,
        "value_copper": 5600,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 160,
        "origin_lore": "Woven with spidersilk weft from the upper hills so dew rolls off without sound.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 12 silver.",
        "properties": {"armor":36,"dodge":8},
    },
    "unid_notched_broadaxe": {
        "key": "unid_notched_broadaxe",
        "name": "Notched Timber-Hewing Axe",
        "unidentified_name": "Notched Timber-Hewing Axe",
        "true_name": "Dike-Breaker's Cleaver",
        "sage_fee_silver": 13,
        "level": 42,
        "slot": "weapon",
        "category": "axe",
        "material": "steel",
        "weight_kg": 2.9,
        "value_copper": 6200,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 164,
        "origin_lore": "Used to smash jammed floodgates before the waters could crest Valenholm's lower ward.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 13 silver.",
        "properties": {"damage":69,"block":4},
    },
    "unid_clouded_quartz_ring": {
        "key": "unid_clouded_quartz_ring",
        "name": "Clouded Quartz Hoop",
        "unidentified_name": "Clouded Quartz Hoop",
        "true_name": "Band of Calm Tides",
        "sage_fee_silver": 14,
        "level": 45,
        "slot": "ring",
        "category": "jewelry",
        "material": "quartz",
        "weight_kg": 0.04,
        "value_copper": 7100,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 170,
        "origin_lore": "Polished by a healer who worked three straight Submersions without losing a patient.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 14 silver.",
        "properties": {"heal_power":34,"mana_regen":7},
    },
    "unid_pewter_astrolabe": {
        "key": "unid_pewter_astrolabe",
        "name": "Bent Pewter Dial",
        "unidentified_name": "Bent Pewter Dial",
        "true_name": "Cosmologist's Lunar Sight",
        "sage_fee_silver": 15,
        "level": 48,
        "slot": "focus",
        "category": "focus",
        "material": "silver",
        "weight_kg": 0.75,
        "value_copper": 8200,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 176,
        "origin_lore": "Measures the exact angular drift between the Silver and Crimson Moons.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 15 silver.",
        "properties": {"spell_power":58,"mana_max":65},
    },
    "unid_blackened_greaves": {
        "key": "unid_blackened_greaves",
        "name": "Blackened Plate Shins",
        "unidentified_name": "Blackened Plate Shins",
        "true_name": "Basalt-Walker Greaves",
        "sage_fee_silver": 16,
        "level": 50,
        "slot": "legs",
        "category": "armor",
        "material": "steel",
        "weight_kg": 5.4,
        "value_copper": 8900,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 180,
        "origin_lore": "Quenched in volcanic brine so the steel shrugs off acid bog pools.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 16 silver.",
        "properties": {"armor":58,"block":5},
    },
    "unid_wrapped_yew_bow": {
        "key": "unid_wrapped_yew_bow",
        "name": "Tar-Wrapped Bowstave",
        "unidentified_name": "Tar-Wrapped Bowstave",
        "true_name": "Gale-Piercer Longbow",
        "sage_fee_silver": 17,
        "level": 52,
        "slot": "weapon",
        "category": "bow",
        "material": "yew",
        "weight_kg": 1.3,
        "value_copper": 9500,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 184,
        "origin_lore": "Strung by cliff-wardens who hunted storm-rocs above Everrest.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 17 silver.",
        "properties": {"damage":82,"crit":7},
    },
    "unid_engraved_iron_mace": {
        "key": "unid_engraved_iron_mace",
        "name": "Pitted Iron Scepter",
        "unidentified_name": "Pitted Iron Scepter",
        "true_name": "Crypt-Shatterer Flanged Mace",
        "sage_fee_silver": 18,
        "level": 55,
        "slot": "weapon",
        "category": "mace",
        "material": "silver_steel",
        "weight_kg": 2.2,
        "value_copper": 10800,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 190,
        "origin_lore": "Inlaid with hairline silver wire beneath centuries of tomb grime.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 18 silver.",
        "properties": {"damage":86,"spirit":9},
    },
    "unid_stiff_hide_gloves": {
        "key": "unid_stiff_hide_gloves",
        "name": "Salt-Stiffened Gauntlets",
        "unidentified_name": "Salt-Stiffened Gauntlets",
        "true_name": "Hawser-Grip Duelist Gloves",
        "sage_fee_silver": 19,
        "level": 58,
        "slot": "gloves",
        "category": "armor",
        "material": "leather",
        "weight_kg": 0.7,
        "value_copper": 11800,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 196,
        "origin_lore": "Tanned from deep-water eel hide so a wet hilt never slips.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 19 silver.",
        "properties": {"armor":46,"parry":8,"damage":5},
    },
    "unid_cracked_coral_helm": {
        "key": "unid_cracked_coral_helm",
        "name": "Calcified Sea-Helm",
        "unidentified_name": "Calcified Sea-Helm",
        "true_name": "Trench-Diver's Crest",
        "sage_fee_silver": 20,
        "level": 60,
        "slot": "helm",
        "category": "armor",
        "material": "coral_steel",
        "weight_kg": 2.4,
        "value_copper": 12900,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 200,
        "origin_lore": "Grown around an iron frame left twenty meters down during a full cycle.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 20 silver.",
        "properties": {"armor":64,"water_breathing":1},
    },
    "unid_green_velvet_robe": {
        "key": "unid_green_velvet_robe",
        "name": "Tattered Moss-Green Robe",
        "unidentified_name": "Tattered Moss-Green Robe",
        "true_name": "Vestments of the Quiet Glade",
        "sage_fee_silver": 22,
        "level": 64,
        "slot": "chest",
        "category": "armor",
        "material": "astral_silk",
        "weight_kg": 1.3,
        "value_copper": 14800,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 208,
        "origin_lore": "Spun from night-blooming nettle fibers gifted by an Emerald Isle envoy.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 22 silver.",
        "properties": {"armor":52,"heal_power":54,"mana_regen":10},
    },
    "unid_heavy_bronze_lance": {
        "key": "unid_heavy_bronze_lance",
        "name": "Barnacled Bronze Pole",
        "unidentified_name": "Barnacled Bronze Pole",
        "true_name": "Leviathan-Spit Pike",
        "sage_fee_silver": 24,
        "level": 66,
        "slot": "weapon",
        "category": "spear",
        "material": "bronze",
        "weight_kg": 2.9,
        "value_copper": 15900,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 212,
        "origin_lore": "Recovered from a coastal watchtower that stood against a deep-trench kraken.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 24 silver.",
        "properties": {"damage":102,"parry":7},
    },
    "unid_dull_obsidian_locket": {
        "key": "unid_dull_obsidian_locket",
        "name": "Dull Black Glass Locket",
        "unidentified_name": "Dull Black Glass Locket",
        "true_name": "Umbral Ward Pendant",
        "sage_fee_silver": 26,
        "level": 70,
        "slot": "amulet",
        "category": "jewelry",
        "material": "obsidian",
        "weight_kg": 0.11,
        "value_copper": 17800,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 220,
        "origin_lore": "Holds a grain of volcanic ash cooled during an Umbral Moon eclipse.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 26 silver.",
        "properties": {"armor":26,"spell_power":48,"spirit":11},
    },
    "unid_scratched_mithril_boots": {
        "key": "unid_scratched_mithril_boots",
        "name": "Scratched Pale Boots",
        "unidentified_name": "Scratched Pale Boots",
        "true_name": "Sky-Step Sabatons",
        "sage_fee_silver": 28,
        "level": 72,
        "slot": "boots",
        "category": "armor",
        "material": "mithril",
        "weight_kg": 1.6,
        "value_copper": 19200,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 224,
        "origin_lore": "Forged for couriers who ran messages across the high stone arches of Valenholm.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 28 silver.",
        "properties": {"armor":62,"dodge":10},
    },
    "unid_sealed_crystal_vial": {
        "key": "unid_sealed_crystal_vial",
        "name": "Waxed Violet Ampoule",
        "unidentified_name": "Waxed Violet Ampoule",
        "true_name": "Distillate of the Second Moon",
        "sage_fee_silver": 30,
        "level": 75,
        "slot": "consumable",
        "category": "potion",
        "material": "astral",
        "weight_kg": 0.25,
        "value_copper": 21000,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 230,
        "origin_lore": "Brewed by an eccentric Valenholm alchemist who refused to label his best flasks.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 30 silver.",
        "properties": {"heal_hp":950,"heal_mana":750,"spell_power_buff":40},
    },
    "unid_rusted_tower_shield": {
        "key": "unid_rusted_tower_shield",
        "name": "Red-Rusted Wall Shield",
        "unidentified_name": "Red-Rusted Wall Shield",
        "true_name": "Crimson-Steel Bulwark",
        "sage_fee_silver": 32,
        "level": 78,
        "slot": "shield",
        "category": "shield",
        "material": "crimson_steel",
        "weight_kg": 6.1,
        "value_copper": 23400,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 236,
        "origin_lore": "The red sheen is not rust at all, but rare Crimson-Moon forge temper.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 32 silver.",
        "properties": {"armor":94,"block":32},
    },
    "unid_ivory_handled_estoc": {
        "key": "unid_ivory_handled_estoc",
        "name": "Cracked Ivory-Hilt Rapier",
        "unidentified_name": "Cracked Ivory-Hilt Rapier",
        "true_name": "Duelist's Needle of Valenholm",
        "sage_fee_silver": 34,
        "level": 80,
        "slot": "weapon",
        "category": "sword",
        "material": "mithril",
        "weight_kg": 1.25,
        "value_copper": 25200,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 240,
        "origin_lore": "Carried by a fencing master who defeated seven challengers in one afternoon.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 34 silver.",
        "properties": {"damage":118,"parry":11,"crit":9},
    },
    "unid_charred_scale_vest": {
        "key": "unid_charred_scale_vest",
        "name": "Scorched Scale Jerkin",
        "unidentified_name": "Scorched Scale Jerkin",
        "true_name": "Cinder-Drake Mail",
        "sage_fee_silver": 36,
        "level": 82,
        "slot": "chest",
        "category": "armor",
        "material": "dragonscale",
        "weight_kg": 7.8,
        "value_copper": 27100,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 244,
        "origin_lore": "Pieced together from shed scales gathered around a caldera ridge.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 36 silver.",
        "properties": {"armor":106,"fire_ward":22},
    },
    "unid_hum_ring_of_iron": {
        "key": "unid_hum_ring_of_iron",
        "name": "Humming Dark Iron Band",
        "unidentified_name": "Humming Dark Iron Band",
        "true_name": "Star-Iron Focus Ring",
        "sage_fee_silver": 38,
        "level": 85,
        "slot": "ring",
        "category": "jewelry",
        "material": "star_iron",
        "weight_kg": 0.05,
        "value_copper": 29400,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 250,
        "origin_lore": "Turns warm when a rift creature enters the same room.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 38 silver.",
        "properties": {"spell_power":60,"damage":14,"crit":7},
    },
    "unid_frayed_astral_shroud": {
        "key": "unid_frayed_astral_shroud",
        "name": "Frayed Silver Shroud",
        "unidentified_name": "Frayed Silver Shroud",
        "true_name": "Mantle of the High Archivist",
        "sage_fee_silver": 40,
        "level": 88,
        "slot": "cloak",
        "category": "armor",
        "material": "astral_silk",
        "weight_kg": 0.55,
        "value_copper": 31800,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 256,
        "origin_lore": "Stolen from the upper vault of Valenholm's Chronicle hall two centuries ago.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 40 silver.",
        "properties": {"armor":72,"spell_power":64,"mana_regen":14},
    },
    "unid_split_horn_bow": {
        "key": "unid_split_horn_bow",
        "name": "Weathered Twin-Horn Bow",
        "unidentified_name": "Weathered Twin-Horn Bow",
        "true_name": "Summit-Wind Greatbow",
        "sage_fee_silver": 42,
        "level": 90,
        "slot": "weapon",
        "category": "bow",
        "material": "dragon_sinew",
        "weight_kg": 1.4,
        "value_copper": 34000,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 260,
        "origin_lore": "Drawn only by rangers who kept watch on the highest peaks during Submersion.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 42 silver.",
        "properties": {"damage":138,"crit":11},
    },
    "unid_pitted_gold_crownlet": {
        "key": "unid_pitted_gold_crownlet",
        "name": "Pitted Gilded Circlet",
        "unidentified_name": "Pitted Gilded Circlet",
        "true_name": "Diadem of the Tidespeaker",
        "sage_fee_silver": 45,
        "level": 92,
        "slot": "helm",
        "category": "armor",
        "material": "star_iron",
        "weight_kg": 0.45,
        "value_copper": 36500,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 264,
        "origin_lore": "Worn by an ancient harbor magistrate who brokered peace between guilds.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 45 silver.",
        "properties": {"armor":68,"heal_power":76,"spirit":16},
    },
    "unid_wrapped_obsidian_staff": {
        "key": "unid_wrapped_obsidian_staff",
        "name": "Linen-Wrapped Black Rod",
        "unidentified_name": "Linen-Wrapped Black Rod",
        "true_name": "Rift-Spire Conduit",
        "sage_fee_silver": 48,
        "level": 94,
        "slot": "weapon",
        "category": "staff",
        "material": "astral_glass",
        "weight_kg": 1.7,
        "value_copper": 39200,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 268,
        "origin_lore": "Wrapped in ordinary linen by a nervous merchant who feared its quiet static.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 48 silver.",
        "properties": {"damage":114,"spell_power":136,"crit":9},
    },
    "unid_stained_plate_gauntlets": {
        "key": "unid_stained_plate_gauntlets",
        "name": "Oil-Stained Steel Fists",
        "unidentified_name": "Oil-Stained Steel Fists",
        "true_name": "Anchor-Breaker Gauntlets",
        "sage_fee_silver": 50,
        "level": 95,
        "slot": "gloves",
        "category": "armor",
        "material": "star_iron",
        "weight_kg": 2.3,
        "value_copper": 41000,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 270,
        "origin_lore": "Forged to grip heavy warhammers through bone-jarring boss impacts.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 50 silver.",
        "properties": {"armor":90,"block":10,"damage":12},
    },
    "unid_salt_etched_amulet": {
        "key": "unid_salt_etched_amulet",
        "name": "Salt-Etched Bronze Disk",
        "unidentified_name": "Salt-Etched Bronze Disk",
        "true_name": "Medallion of the Deep Crossing",
        "sage_fee_silver": 52,
        "level": 96,
        "slot": "amulet",
        "category": "jewelry",
        "material": "bronze",
        "weight_kg": 0.14,
        "value_copper": 43200,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 272,
        "origin_lore": "Grants calm breath and steady nerves when crossing the Exposed Seabed.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 52 silver.",
        "properties": {"health_max":140,"water_breathing":1,"armor":24},
    },
    "unid_heavy_meteoric_greataxe": {
        "key": "unid_heavy_meteoric_greataxe",
        "name": "Soot-Caked Twin Axe",
        "unidentified_name": "Soot-Caked Twin Axe",
        "true_name": "Sky-Fall Cleaver",
        "sage_fee_silver": 55,
        "level": 98,
        "slot": "weapon",
        "category": "axe",
        "material": "star_iron",
        "weight_kg": 4,
        "value_copper": 46000,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 276,
        "origin_lore": "Hammered from a sky-stone that plunged into the Valenholm bay at midnight.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 55 silver.",
        "properties": {"damage":156,"crit":8},
    },
    "unid_sealed_sovereign_case": {
        "key": "unid_sealed_sovereign_case",
        "name": "Wax-Sealed Iron Reliquary",
        "unidentified_name": "Wax-Sealed Iron Reliquary",
        "true_name": "Signet of the First Chronicle",
        "sage_fee_silver": 60,
        "level": 100,
        "slot": "ring",
        "category": "jewelry",
        "material": "star_iron",
        "weight_kg": 0.06,
        "value_copper": 49500,
        "rarity": "unidentified",
        "tier_group": "unidentified",
        "appraised": False,
        "living_gear": False,
        "max_durability": 280,
        "origin_lore": "Kept locked for generations; its inner rim lists three forgotten kings of Valenholm.",
        "desc": "Mysterious unappraised find. Bring to a Valenholm Sage for 60 silver.",
        "properties": {"damage":22,"spell_power":70,"armor":28,"health_max":120},
    },
}

def appraise_item(item_key: str, silver_offered: int) -> dict[str, Any]:
    """Identify an unappraised find at a Valenholm Sage for its sage_fee_silver."""
    if item_key not in UNIDENTIFIED_ITEMS:
        raise KeyError(f"Unknown unidentified item: {item_key!r}")
    spec = copy.deepcopy(UNIDENTIFIED_ITEMS[item_key])
    fee = int(spec["sage_fee_silver"])
    offered = int(silver_offered)
    if offered < fee:
        return {
            "appraised": False,
            "required_silver": fee,
            "offered_silver": offered,
            "message": f"The Valenholm Sage requires {fee} silver to appraise {spec['unidentified_name']}.",
        }
    spec["appraised"] = True
    spec["name"] = spec["true_name"]
    return {
        "appraised": True,
        "fee_paid_silver": fee,
        "change_silver": offered - fee,
        "item": spec,
        "message": f"The Valenholm Sage reveals {spec['true_name']}: {spec['origin_lore']}",
    }

# ---------------------------------------------------------------------------
# 5 Named Multi-Piece Item Sets & 30 Handcrafted Antiques / Legendaries
# (Localized/quirky mechanics live strictly here per Global vs. Niche Rule)
# ---------------------------------------------------------------------------

ITEM_SETS: dict[str, dict[str, Any]] = {
    "valenholm_tide_warden": {
        "set_id": "valenholm_tide_warden",
        "name": "Regalia of the Valenholm Tide-Warden",
        "theme": "Hold the dike against flood and siege; rewards disciplined shield blocks.",
        "pieces": ["leg_seawall_aegis","leg_breakwater_helm","leg_harbor_oath_cuirass"],
        "bonuses": {
            2: {"title": "Braced Against the Surge", "effect": "Standing block stance reduces knockback and adds +12 armor.", "stats": {"armor":12,"block":10}},
            3: {"title": "Unbroken Seawall", "effect": "A timed one-round block override grants a guaranteed counter-strike window.", "stats": {"armor":28,"block":20,"health_max":160}},
        },
    },
    "three_moon_cosmologist": {
        "set_id": "three_moon_cosmologist",
        "name": "Vestments of the Three-Moon Cosmologist",
        "theme": "Channels lunar phase shifts without relying on global rule bloat.",
        "pieces": ["leg_silver_moon_astrolabe","leg_crimson_eclipse_robe","leg_umbral_horizon_ring"],
        "bonuses": {
            2: {"title": "Lunar Alignment", "effect": "Spell costs drop by 8% during Abyssal Low Tide or Convergence Warning.", "stats": {"spell_power":35,"mana_regen":12}},
            3: {"title": "Tri-Moon Resonance", "effect": "First spell after entering combat echoes for 20% bonus arcane damage.", "stats": {"spell_power":75,"mana_max":180,"crit":8}},
        },
    },
    "ashen_ferryman": {
        "set_id": "ashen_ferryman",
        "name": "Relics of the Ashen Ferryman",
        "theme": "Forged on the banks of Hell's Cinder Ferry; turns close brushes with death into power.",
        "pieces": ["leg_cinder_oar_halberd","leg_ferryman_lantern_mantle","leg_charon_toll_amulet"],
        "bonuses": {
            2: {"title": "Toll Paid in Advance", "effect": "Reduces Moon-Silt cost on Hell's Cinder Ferry by 1 Silt.", "stats": {"spirit":18,"health_max":120}},
            3: {"title": "Refusal of the Crossing", "effect": "Once per hour, surviving a lethal hit leaves you at 15% HP with 3 seconds of ward.", "stats": {"damage":24,"armor":25,"spirit":28}},
        },
    },
    "shadow_of_blackavar": {
        "set_id": "shadow_of_blackavar",
        "name": "Shroud of the Blackavar Stalker",
        "theme": "Precision dodge, parry, and first-strike mobility for rogues and martial artists.",
        "pieces": ["leg_whisper_fang_stiletto","leg_blackavar_mist_boots","leg_silk_parry_gloves"],
        "bonuses": {
            2: {"title": "Silent Footing", "effect": "Dodge stance reduces stamina drain and raises crit chance.", "stats": {"dodge":14,"crit":8}},
            3: {"title": "Phantom Riposte", "effect": "Every successful one-round dodge override boosts your next strike by 25%.", "stats": {"dodge":24,"parry":16,"crit":14}},
        },
    },
    "last_night_summit_king": {
        "set_id": "last_night_summit_king",
        "name": "Panoply of the Last Night Summit",
        "theme": "Apex Anchor Boss war-gear crafted for the final 15-minute climb before Great Submersion.",
        "pieces": ["leg_summit_bonfire_greatsword","leg_floodcrest_war_plate","leg_sovereign_ember_crown"],
        "bonuses": {
            2: {"title": "Climb Above the Flood", "effect": "Party members in the same room gain +10 morale and +15 armor.", "stats": {"armor":30,"damage":22}},
            3: {"title": "Chronicle's Witness", "effect": "During The Last Night event, all attacks ignite for 15% bonus fire damage and heal allies for 4% of damage dealt.", "stats": {"damage":45,"armor":45,"health_max":240}},
        },
    },
}

LEGENDARY_ITEMS: dict[str, dict[str, Any]] = {
    "leg_seawall_aegis": {
        "key": "leg_seawall_aegis",
        "name": "Seawall Aegis of Captain Halvorsen",
        "level": 65,
        "slot": "shield",
        "category": "shield",
        "rarity": "antique",
        "material": "star_iron",
        "weight_kg": 6.4,
        "value_copper": 52000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 240,
        "zero_durability_preserves_traits": True,
        "set_id": "valenholm_tide_warden",
        "stats": {"armor":96,"block":38,"parry":8},
        "permanent_traits": ["Salt-Proof Rivets","Bulwark Memory","Pedigree of the North Dike"],
        "origin_lore": "Hammered from the prow-plate of Valenholm's oldest icebreaker after Captain Halvorsen wedged it into a breached sea-gate for six hours.",
        "desc": "Hammered from the prow-plate of Valenholm's oldest icebreaker after Captain Halvorsen wedged it into a breached sea-gate for six hours.",
        "quirky_effect": "When you block three consecutive blows in one fight, the shield emits a harbor-horn boom that staggers surrounding foes for 1 round.",
    },
    "leg_breakwater_helm": {
        "key": "leg_breakwater_helm",
        "name": "Breakwater Helm of the Dike Watch",
        "level": 62,
        "slot": "helm",
        "category": "armor",
        "rarity": "antique",
        "material": "star_iron",
        "weight_kg": 2.9,
        "value_copper": 46000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 220,
        "zero_durability_preserves_traits": True,
        "set_id": "valenholm_tide_warden",
        "stats": {"armor":74,"block":12,"spirit":10},
        "permanent_traits": ["Clear Storm-Visor","Iron Resolve"],
        "origin_lore": "Passed down among the Valenholm harbor sergeants who refuse to abandon the quay until the last fishing boat clears the bar.",
        "desc": "Passed down among the Valenholm harbor sergeants who refuse to abandon the quay until the last fishing boat clears the bar.",
        "quirky_effect": "Prevents blind and sea-spray vision penalties, and announces incoming boss wind-ups in bold lantern light.",
    },
    "leg_harbor_oath_cuirass": {
        "key": "leg_harbor_oath_cuirass",
        "name": "Harbor-Oath Cuirass",
        "level": 68,
        "slot": "chest",
        "category": "armor",
        "rarity": "legendary",
        "material": "star_iron",
        "weight_kg": 11.4,
        "value_copper": 58000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 260,
        "zero_durability_preserves_traits": True,
        "set_id": "valenholm_tide_warden",
        "stats": {"armor":112,"block":16,"health_max":140},
        "permanent_traits": ["Riveted Oath-Plate","Surge Anchor"],
        "origin_lore": "Etched on the inner chest with the names of forty-two dockworkers saved during the Winter Submersion of Reboot Three.",
        "desc": "Etched on the inner chest with the names of forty-two dockworkers saved during the Winter Submersion of Reboot Three.",
        "quirky_effect": "While standing still for two rounds without moving rooms, your armor rating rises by 15% until you step away.",
    },
    "leg_silver_moon_astrolabe": {
        "key": "leg_silver_moon_astrolabe",
        "name": "Silver Moon Astrolabe of Arch-Seer Maren",
        "level": 78,
        "slot": "focus",
        "category": "focus",
        "rarity": "legendary",
        "material": "astral_glass",
        "weight_kg": 0.95,
        "value_copper": 64000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 200,
        "zero_durability_preserves_traits": True,
        "set_id": "three_moon_cosmologist",
        "stats": {"spell_power":118,"mana_regen":18,"crit":9},
        "permanent_traits": ["Silver Orbit","Tide-Chart Engraving"],
        "origin_lore": "Arch-Seer Maren spent eleven years atop Valenholm's observatory calibrating its three brass rings to predict Abyssal Low Tide to the minute.",
        "desc": "Arch-Seer Maren spent eleven years atop Valenholm's observatory calibrating its three brass rings to predict Abyssal Low Tide to the minute.",
        "quirky_effect": "Tapping the astrolabe prints the exact minutes until the next tide shift and grants +10% spell power while outdoors under open sky.",
    },
    "leg_crimson_eclipse_robe": {
        "key": "leg_crimson_eclipse_robe",
        "name": "Crimson Eclipse Mantle",
        "level": 80,
        "slot": "chest",
        "category": "armor",
        "rarity": "legendary",
        "material": "astral_silk",
        "weight_kg": 1.4,
        "value_copper": 68000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 190,
        "zero_durability_preserves_traits": True,
        "set_id": "three_moon_cosmologist",
        "stats": {"armor":64,"spell_power":108,"mana_max":160},
        "permanent_traits": ["Eclipse Weave","Blood-Moon Hem"],
        "origin_lore": "Dyed in crushed cinnabar and reef-ink during the sole night the Crimson Moon hung directly above Valenholm's spire.",
        "desc": "Dyed in crushed cinnabar and reef-ink during the sole night the Crimson Moon hung directly above Valenholm's spire.",
        "quirky_effect": "Whenever you cast three different spell schools in a row, your fourth spell costs zero mana.",
    },
    "leg_umbral_horizon_ring": {
        "key": "leg_umbral_horizon_ring",
        "name": "Umbral Horizon Signet",
        "level": 76,
        "slot": "ring",
        "category": "jewelry",
        "rarity": "antique",
        "material": "obsidian",
        "weight_kg": 0.05,
        "value_copper": 59000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 210,
        "zero_durability_preserves_traits": True,
        "set_id": "three_moon_cosmologist",
        "stats": {"spell_power":72,"mana_regen":14,"dodge":8},
        "permanent_traits": ["Umbral Refraction","Quiet Horizon"],
        "origin_lore": "Carved from a single pebble of volcanic glass found on the Exposed Seabed where no volcano has ever stood.",
        "desc": "Carved from a single pebble of volcanic glass found on the Exposed Seabed where no volcano has ever stood.",
        "quirky_effect": "Absorbs one stray area-of-effect spell tick every 45 seconds and converts it directly into mana.",
    },
    "leg_cinder_oar_halberd": {
        "key": "leg_cinder_oar_halberd",
        "name": "Cinder-Oar Halberd",
        "level": 84,
        "slot": "weapon",
        "category": "spear",
        "rarity": "legendary",
        "material": "star_iron",
        "weight_kg": 3.3,
        "length_cm": 224,
        "value_copper": 74000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 250,
        "zero_durability_preserves_traits": True,
        "set_id": "ashen_ferryman",
        "stats": {"damage":138,"parry":12,"spirit":16},
        "permanent_traits": ["Ashen Pole","River-Flame Edge"],
        "origin_lore": "Fashioned from a snapped iron steering oar pulled out of Hell's south dock by a paladin who fought her way back on foot.",
        "desc": "Fashioned from a snapped iron steering oar pulled out of Hell's south dock by a paladin who fought her way back on foot.",
        "quirky_effect": "Deals 18% bonus damage to undead and spirits, and leaves faint glowing embers that mark your trail through dark dungeons.",
    },
    "leg_ferryman_lantern_mantle": {
        "key": "leg_ferryman_lantern_mantle",
        "name": "Ferryman's Lantern Mantle",
        "level": 82,
        "slot": "cloak",
        "category": "armor",
        "rarity": "antique",
        "material": "astral_silk",
        "weight_kg": 1.5,
        "value_copper": 69000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 220,
        "zero_durability_preserves_traits": True,
        "set_id": "ashen_ferryman",
        "stats": {"armor":78,"spirit":20,"dodge":10},
        "permanent_traits": ["Cinder-Proof Weave","Guide's Glow"],
        "origin_lore": "Smells faintly of woodsmoke and cold river fog; worn by guides who escort lost souls back from The Ashen Crossroads.",
        "desc": "Smells faintly of woodsmoke and cold river fog; worn by guides who escort lost souls back from The Ashen Crossroads.",
        "quirky_effect": "Grants a warm dim aura that reveals invisible spirits in the room without alerting living sentries.",
    },
    "leg_charon_toll_amulet": {
        "key": "leg_charon_toll_amulet",
        "name": "Coin-Weight of the South Crossing",
        "level": 80,
        "slot": "amulet",
        "category": "jewelry",
        "rarity": "antique",
        "material": "bronze",
        "weight_kg": 0.16,
        "value_copper": 65000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 230,
        "zero_durability_preserves_traits": True,
        "set_id": "ashen_ferryman",
        "stats": {"health_max":135,"spirit":22,"armor":22},
        "permanent_traits": ["Weighed in Ash","Ferryman's Favor"],
        "origin_lore": "A heavy octagonal bronze coin stamped on one side with an oar and on the other with Valenholm's gate.",
        "desc": "A heavy octagonal bronze coin stamped on one side with an oar and on the other with Valenholm's gate.",
        "quirky_effect": "When a live Healer casts Reincarnate or Reborn on you, the Healer gains an extra 10% bonus XP bounty.",
    },
    "leg_whisper_fang_stiletto": {
        "key": "leg_whisper_fang_stiletto",
        "name": "Whisper-Fang of the Blackavar Guild",
        "level": 72,
        "slot": "weapon",
        "category": "dagger",
        "rarity": "legendary",
        "material": "mithril",
        "weight_kg": 0.36,
        "length_cm": 33,
        "value_copper": 61000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 210,
        "zero_durability_preserves_traits": True,
        "set_id": "shadow_of_blackavar",
        "stats": {"damage":112,"crit":18,"parry":10,"dodge":8},
        "permanent_traits": ["Zero-Glint Polish","Silent Sheath"],
        "origin_lore": "Commissioned by a retired Blackavar locksmith who believed a blade should make less noise than a turned key.",
        "desc": "Commissioned by a retired Blackavar locksmith who believed a blade should make less noise than a turned key.",
        "quirky_effect": "First strike from stealth or immediately after a dodge ignores 35% of target armor.",
    },
    "leg_blackavar_mist_boots": {
        "key": "leg_blackavar_mist_boots",
        "name": "Blackavar Mist-Tread Boots",
        "level": 70,
        "slot": "boots",
        "category": "armor",
        "rarity": "antique",
        "material": "leather",
        "weight_kg": 0.75,
        "value_copper": 55000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 200,
        "zero_durability_preserves_traits": True,
        "set_id": "shadow_of_blackavar",
        "stats": {"armor":58,"dodge":18,"crit":6},
        "permanent_traits": ["Soft-Silt Soles","Spring-Heel Lacing"],
        "origin_lore": "Stitched from highland lynx hide so scouts could cross dry shale ridges without kicking loose a single stone.",
        "desc": "Stitched from highland lynx hide so scouts could cross dry shale ridges without kicking loose a single stone.",
        "quirky_effect": "Moving out of a combat room reduces Winded recovery duration by 15 seconds.",
    },
    "leg_silk_parry_gloves": {
        "key": "leg_silk_parry_gloves",
        "name": "Duelist's Silk-Steel Gloves",
        "level": 74,
        "slot": "gloves",
        "category": "armor",
        "rarity": "antique",
        "material": "mithril",
        "weight_kg": 0.6,
        "value_copper": 58000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 210,
        "zero_durability_preserves_traits": True,
        "set_id": "shadow_of_blackavar",
        "stats": {"armor":54,"parry":18,"dodge":10},
        "permanent_traits": ["Mithril Palm-Mesh","Feather-Grip"],
        "origin_lore": "Worn by an undefeated street fencer who caught an opponent's rapier bare-handed in Valenholm's fish market.",
        "desc": "Worn by an undefeated street fencer who caught an opponent's rapier bare-handed in Valenholm's fish market.",
        "quirky_effect": "Allows setting parry percentage 10 points higher without slowing weapon attack cadence.",
    },
    "leg_summit_bonfire_greatsword": {
        "key": "leg_summit_bonfire_greatsword",
        "name": "Kindler of the Summit Bonfire",
        "level": 98,
        "slot": "weapon",
        "category": "sword",
        "rarity": "legendary",
        "material": "star_iron",
        "weight_kg": 3.1,
        "length_cm": 144,
        "value_copper": 98000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 300,
        "zero_durability_preserves_traits": True,
        "set_id": "last_night_summit_king",
        "stats": {"damage":162,"parry":14,"crit":12},
        "permanent_traits": ["Bonfire Temper","Chronicle Blade","Pedigree of the Peak"],
        "origin_lore": "Tempered in the embers of Valenholm's first Summit Bonfire as the floodwaters stopped two meters below the ridge.",
        "desc": "Tempered in the embers of Valenholm's first Summit Bonfire as the floodwaters stopped two meters below the ridge.",
        "quirky_effect": "Killing an Anchor Boss engraves the boss's name into the fuller, permanently adding +1 damage (capped at +15 across lives).",
    },
    "leg_floodcrest_war_plate": {
        "key": "leg_floodcrest_war_plate",
        "name": "Floodcrest War-Plate",
        "level": 99,
        "slot": "chest",
        "category": "armor",
        "rarity": "legendary",
        "material": "star_iron",
        "weight_kg": 12.2,
        "value_copper": 105000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 320,
        "zero_durability_preserves_traits": True,
        "set_id": "last_night_summit_king",
        "stats": {"armor":146,"block":22,"health_max":220},
        "permanent_traits": ["High-Water Crest","Unbending Steel"],
        "origin_lore": "Forged by three rival guildsmiths who laid down their feud to arm the champion holding the summit path.",
        "desc": "Forged by three rival guildsmiths who laid down their feud to arm the champion holding the summit path.",
        "quirky_effect": "Whenever water level rises in your room during The Last Night, your armor and healing received increase by 12%.",
    },
    "leg_sovereign_ember_crown": {
        "key": "leg_sovereign_ember_crown",
        "name": "Ember-Crown of the Last Watch",
        "level": 100,
        "slot": "helm",
        "category": "armor",
        "rarity": "legendary",
        "material": "star_iron",
        "weight_kg": 1.4,
        "value_copper": 115000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 300,
        "zero_durability_preserves_traits": True,
        "set_id": "last_night_summit_king",
        "stats": {"armor":108,"spirit":26,"damage":18,"spell_power":68},
        "permanent_traits": ["Sovereign Witness","Undying Ember"],
        "origin_lore": "Not the Bound Crown of the throne room, but the field circlet worn by commanders who refused to surrender the heights.",
        "desc": "Not the Bound Crown of the throne room, but the field circlet worn by commanders who refused to surrender the heights.",
        "quirky_effect": "Lighting a Summit Bonfire while wearing this crown grants every ally in the room a 30-minute Chronicle blessing.",
    },
    "leg_cartographer_waystone_compass": {
        "key": "leg_cartographer_waystone_compass",
        "name": "Cartographer's Living Compass",
        "level": 35,
        "slot": "tool",
        "category": "tool",
        "rarity": "antique",
        "material": "brass",
        "weight_kg": 0.3,
        "value_copper": 24000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 200,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"navigation":15,"dodge":5},
        "permanent_traits": ["True-North Needle","Cairn Memory"],
        "origin_lore": "Belonged to Master Cartographer Brann, who walked every road of Valenholm's islands and built forty stone cairns.",
        "desc": "Belonged to Master Cartographer Brann, who walked every road of Valenholm's islands and built forty stone cairns.",
        "quirky_effect": "Needle spins toward the nearest undiscovered '?' sub-area or player-built Cairn within three rooms.",
    },
    "leg_rat_king_silver_bell": {
        "key": "leg_rat_king_silver_bell",
        "name": "Silver Bell of the Old Sewers",
        "level": 15,
        "slot": "focus",
        "category": "focus",
        "rarity": "antique",
        "material": "silver",
        "weight_kg": 0.35,
        "value_copper": 9500,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 180,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"heal_power":22,"spirit":8},
        "permanent_traits": ["Clear Chime","Vermin Bane"],
        "origin_lore": "Rung by Valenholm's first cellar-wardens to drive plague rats out of the harbor grain vaults.",
        "desc": "Rung by Valenholm's first cellar-wardens to drive plague rats out of the harbor grain vaults.",
        "quirky_effect": "Ringing the bell causes level 1 to 10 vermin in the room to hesitate for one round while healing allies for 25 HP.",
    },
    "leg_salt_wife_lantern": {
        "key": "leg_salt_wife_lantern",
        "name": "The Salt-Wife's Storm Lantern",
        "level": 42,
        "slot": "light",
        "category": "tool",
        "rarity": "antique",
        "material": "brass",
        "weight_kg": 1.2,
        "length_cm": 28,
        "value_copper": 31000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 220,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"light":12,"spirit":14,"armor":12},
        "permanent_traits": ["Unquenchable Wick","Harbor Flame"],
        "origin_lore": "Kept burning on Southcape Head for forty winters by a widow waiting for a ship that finally returned in Reboot Two.",
        "desc": "Kept burning on Southcape Head for forty winters by a widow waiting for a ship that finally returned in Reboot Two.",
        "quirky_effect": "Stays lit underwater and halves the accuracy penalty of dense fog or darkness for your entire party.",
    },
    "leg_goblin_kings_iron_skillet": {
        "key": "leg_goblin_kings_iron_skillet",
        "name": "Iron Skillet of Chief Grak",
        "level": 25,
        "slot": "weapon",
        "category": "mace",
        "rarity": "antique",
        "material": "iron",
        "weight_kg": 2.8,
        "length_cm": 52,
        "value_copper": 16500,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 210,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"damage":46,"block":10},
        "permanent_traits": ["Seasoned Cast-Iron","Clang of Legend"],
        "origin_lore": "Chief Grak used this cast-iron pan to fry marsh eels at dusk and flatten rival chieftains at dawn.",
        "desc": "Chief Grak used this cast-iron pan to fry marsh eels at dusk and flatten rival chieftains at dawn.",
        "quirky_effect": "Critical hits ring out with a loud metallic clang that interrupts low-tier goblin spellcasters, and doubles ration healing when you cook at a campfire.",
    },
    "leg_oakheart_warden_bow": {
        "key": "leg_oakheart_warden_bow",
        "name": "Oakheart's Living Longbow",
        "level": 54,
        "slot": "weapon",
        "category": "bow",
        "rarity": "legendary",
        "material": "yew",
        "weight_kg": 1.35,
        "length_cm": 174,
        "value_copper": 44000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 230,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"damage":88,"crit":12,"dodge":6},
        "permanent_traits": ["Sprouting Grain","Quiet Draw"],
        "origin_lore": "Carved from a storm-felled bough of the oldest oak on Emerald Isle; small green buds still appear along its grip in spring.",
        "desc": "Carved from a storm-felled bough of the oldest oak on Emerald Isle; small green buds still appear along its grip in spring.",
        "quirky_effect": "Regenerates 1 durability per hour spent in forest rooms and fires arrows that deal bonus damage to corrupted beasts.",
    },
    "leg_alchemist_bottomless_flask": {
        "key": "leg_alchemist_bottomless_flask",
        "name": "Vial of the Patient Apothecary",
        "level": 48,
        "slot": "consumable",
        "category": "potion",
        "rarity": "antique",
        "material": "glass",
        "weight_kg": 0.3,
        "value_copper": 38000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 200,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"heal_hp":360,"cleanse_poison":3},
        "permanent_traits": ["Self-Refilling Stopper","Clean Glass"],
        "origin_lore": "Blown from quartz sand and enchanted by a Valenholm healer who hated running dry mid-expedition.",
        "desc": "Blown from quartz sand and enchanted by a Valenholm healer who hated running dry mid-expedition.",
        "quirky_effect": "Refills itself once every 30 minutes of real time instead of shattering on use.",
    },
    "leg_sunken_bell_hammer": {
        "key": "leg_sunken_bell_hammer",
        "name": "Clapper of the Sunken Bell",
        "level": 66,
        "slot": "weapon",
        "category": "mace",
        "rarity": "legendary",
        "material": "bronze",
        "weight_kg": 4.9,
        "length_cm": 118,
        "value_copper": 56000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 260,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"damage":108,"block":10},
        "permanent_traits": ["Deep-Bronze Resonance","Tide-Worn Handle"],
        "origin_lore": "Wrenched free from Valenholm's drowned cathedral bell during an Abyssal Low Tide by a crew of six divers.",
        "desc": "Wrenched free from Valenholm's drowned cathedral bell during an Abyssal Low Tide by a crew of six divers.",
        "quirky_effect": "Heavy blows ring with a low underwater chime that reduces enemy armor by 10% for two rounds.",
    },
    "leg_fey_bargain_mirror": {
        "key": "leg_fey_bargain_mirror",
        "name": "Mirror-Buckler of the Green Bargain",
        "level": 58,
        "slot": "shield",
        "category": "shield",
        "rarity": "legendary",
        "material": "silver_steel",
        "weight_kg": 2.1,
        "value_copper": 49000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 210,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"armor":62,"parry":16,"block":18},
        "permanent_traits": ["Silvered Face","Fey Reflection"],
        "origin_lore": "Won from a marsh courtier in a riddle contest that lasted three tides.",
        "desc": "Won from a marsh courtier in a riddle contest that lasted three tides.",
        "quirky_effect": "Once every 60 seconds, a timed block reflects 25% of an incoming single-target spell back at the caster.",
    },
    "leg_ledger_of_lost_debts": {
        "key": "leg_ledger_of_lost_debts",
        "name": "Iron-Bound Ledger of the Harbor Mint",
        "level": 50,
        "slot": "focus",
        "category": "focus",
        "rarity": "antique",
        "material": "iron",
        "weight_kg": 1.8,
        "value_copper": 41000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 220,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"spell_power":68,"spirit":14},
        "permanent_traits": ["Stamped Margins","True Count"],
        "origin_lore": "Records every unpaid customs tariff in Valenholm's history; merchants still flinch when it opens.",
        "desc": "Records every unpaid customs tariff in Valenholm's history; merchants still flinch when it opens.",
        "quirky_effect": "Adds 8% extra coin drop from humanoid bandits and cultists, and grants a 10% discount on Sage appraisal fees.",
    },
    "leg_wyvern_scale_harp_bow": {
        "key": "leg_wyvern_scale_harp_bow",
        "name": "Wind-Harp Recurve of Everrest",
        "level": 76,
        "slot": "weapon",
        "category": "bow",
        "rarity": "legendary",
        "material": "dragon_sinew",
        "weight_kg": 1.4,
        "length_cm": 154,
        "value_copper": 67000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 240,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"damage":122,"crit":14,"spirit":10},
        "permanent_traits": ["Singing String","Cliff-Wind Balance"],
        "origin_lore": "Its sinew string hums in a clear fifth whenever mountain winds blow off Everrest Ridge.",
        "desc": "Its sinew string hums in a clear fifth whenever mountain winds blow off Everrest Ridge.",
        "quirky_effect": "Firing two arrows in consecutive rounds grants your party +8% dodge on the third round from the harmonic chord.",
    },
    "leg_clockwork_construct_heart": {
        "key": "leg_clockwork_construct_heart",
        "name": "Brass Pendulum of the Sunken Forge",
        "level": 70,
        "slot": "amulet",
        "category": "jewelry",
        "rarity": "antique",
        "material": "brass",
        "weight_kg": 0.42,
        "value_copper": 59000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 250,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"armor":30,"block":12,"mana_regen":12},
        "permanent_traits": ["Steady Escapement","Oil-Sealed Casing"],
        "origin_lore": "Ticked unbroken at the bottom of a flooded vault for eighty years without losing a single second.",
        "desc": "Ticked unbroken at the bottom of a flooded vault for eighty years without losing a single second.",
        "quirky_effect": "Smooths combat round timing: reduces your personal skill cooldowns by 1 round once per minute.",
    },
    "leg_abyssal_kraken_harpoon": {
        "key": "leg_abyssal_kraken_harpoon",
        "name": "Trench-Cleaver Harpoon",
        "level": 86,
        "slot": "weapon",
        "category": "spear",
        "rarity": "legendary",
        "material": "coral_steel",
        "weight_kg": 3,
        "length_cm": 218,
        "value_copper": 79000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 260,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"damage":142,"crit":12,"parry":10},
        "permanent_traits": ["Barbed Reef-Steel","Chain-Ring Butt"],
        "origin_lore": "Forged for the whalers who drove a leviathan back from Valenholm's outer breakwater.",
        "desc": "Forged for the whalers who drove a leviathan back from Valenholm's outer breakwater.",
        "quirky_effect": "Deals 20% bonus damage against aquatic and abyssal monsters and prevents fleeing targets from leaving the room for 1 round.",
    },
    "leg_rift_glass_cleaver": {
        "key": "leg_rift_glass_cleaver",
        "name": "Edge of the Shattered Rift",
        "level": 90,
        "slot": "weapon",
        "category": "axe",
        "rarity": "legendary",
        "material": "astral_glass",
        "weight_kg": 2.9,
        "length_cm": 126,
        "value_copper": 86000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 270,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"damage":150,"crit":13,"spell_power":45},
        "permanent_traits": ["Prism Edge","Static Hum"],
        "origin_lore": "Chipped from a stabilized planar tear and bound in meteoric iron straps.",
        "desc": "Chipped from a stabilized planar tear and bound in meteoric iron straps.",
        "quirky_effect": "Every fourth swing splits its damage evenly between physical steel and pure arcane force, bypassing physical-only shields.",
    },
    "leg_elder_wyrm_signet": {
        "key": "leg_elder_wyrm_signet",
        "name": "Signet of the Ash-Crowned Wyrm",
        "level": 94,
        "slot": "ring",
        "category": "jewelry",
        "rarity": "legendary",
        "material": "dragonbone",
        "weight_kg": 0.07,
        "value_copper": 92000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 280,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"damage":26,"armor":28,"health_max":145},
        "permanent_traits": ["Wyrm-Heat Core","Unmelting Band"],
        "origin_lore": "Recovered from the hoard of an elder wyrm that slept beneath Blackavar's volcanic vents.",
        "desc": "Recovered from the hoard of an elder wyrm that slept beneath Blackavar's volcanic vents.",
        "quirky_effect": "Reduces incoming fire breath damage by 20% and warms the wearer against all alpine frost effects.",
    },
    "leg_valenholm_chronicle_quill": {
        "key": "leg_valenholm_chronicle_quill",
        "name": "Silver Quill of the First Chronicler",
        "level": 92,
        "slot": "focus",
        "category": "focus",
        "rarity": "legendary",
        "material": "silver",
        "weight_kg": 0.12,
        "length_cm": 24,
        "value_copper": 88000,
        "tier_group": "legendary",
        "living_gear": True,
        "max_durability": 240,
        "zero_durability_preserves_traits": True,
        "set_id": None,
        "stats": {"spell_power":126,"heal_power":118,"spirit":24},
        "permanent_traits": ["Inkless Nib","Memory of Valenholm"],
        "origin_lore": "Used to pen the opening verse of the Valenholm Chronicle on vellum that survived three Great Submersions.",
        "desc": "Used to pen the opening verse of the Valenholm Chronicle on vellum that survived three Great Submersions.",
        "quirky_effect": "Automatically logs notable boss kills into your item pedigree and boosts party XP earned from first-time dungeon discoveries by 5%.",
    },
}

def evaluate_set_bonuses(equipped_item_keys: list[str] | set[str]) -> list[dict[str, Any]]:
    """Return all active multi-piece Item Set bonuses for the given equipped keys."""
    equipped = set(equipped_item_keys)
    active: list[dict[str, Any]] = []
    for set_id, spec in ITEM_SETS.items():
        matched = [k for k in spec["pieces"] if k in equipped]
        count = len(matched)
        unlocked = []
        for threshold, bonus in sorted(spec["bonuses"].items()):
            if count >= int(threshold):
                unlocked.append({"pieces_required": int(threshold), **bonus})
        if unlocked:
            active.append(
                {
                    "set_id": set_id,
                    "set_name": spec["name"],
                    "pieces_equipped": count,
                    "pieces_total": len(spec["pieces"]),
                    "unlocked_bonuses": unlocked,
                }
            )
    return active


# ---------------------------------------------------------------------------
# Unified Item Catalog (374 unique handcrafted items)
# ---------------------------------------------------------------------------

ITEMS_CATALOG: dict[str, dict[str, Any]] = {}
for _group in (NEWBIE_ITEMS, MID_HIGH_ITEMS, UNIDENTIFIED_ITEMS, LEGENDARY_ITEMS):
    for _k, _v in _group.items():
        if _k in ITEMS_CATALOG:
            raise ValueError(f"Duplicate item key in ITEMS_CATALOG: {_k!r}")
        ITEMS_CATALOG[_k] = _v

# ---------------------------------------------------------------------------
# Weighted Drop Tables (18 tables matching bestiary_low_mid & bestiary_high_bosses)
# ---------------------------------------------------------------------------

LOOT_TABLES: dict[str, dict[str, Any]] = {
    "newbie_vermin": {
        "table_id": "newbie_vermin",
        "tier": "vermin",
        "level_range": (1, 6),
        "drop_rolls": (1, 1),
        "item_chance": 0.45,
        "entries": [
            {"item_key": "cracked_rat_king_fang", "weight": 28},
            {"item_key": "tarnished_harbor_token", "weight": 22},
            {"item_key": "salted_hardtack_loaf", "weight": 18},
            {"item_key": "tallow_pitch_torch", "weight": 16},
            {"item_key": "bog_moss_salve", "weight": 14},
            {"item_key": "rusty_harbor_dirk", "weight": 10},
            {"item_key": "woven_rush_cap", "weight": 10},
            {"item_key": "white_limestone_chalk", "weight": 12},
        ],
    },
    "newbie_beast": {
        "table_id": "newbie_beast",
        "tier": "normal",
        "level_range": (1, 12),
        "drop_rolls": (1, 2),
        "item_chance": 0.55,
        "entries": [
            {"item_key": "boiled_hide_jerkin", "weight": 14},
            {"item_key": "cured_leather_cap", "weight": 16},
            {"item_key": "mud_stained_hide_boots", "weight": 15},
            {"item_key": "spiced_mutton_jerky", "weight": 18},
            {"item_key": "salted_venison_pack", "weight": 14},
            {"item_key": "yarrow_wound_poultice", "weight": 16},
            {"item_key": "tide_worn_amber_chunk", "weight": 12},
            {"item_key": "fen_stalker_recurve", "weight": 8},
            {"item_key": "peat_dyed_ranger_cloak", "weight": 10},
        ],
    },
    "newbie_goblin": {
        "table_id": "newbie_goblin",
        "tier": "normal",
        "level_range": (3, 14),
        "drop_rolls": (1, 2),
        "item_chance": 0.60,
        "entries": [
            {"item_key": "goblin_notched_cleaver", "weight": 18},
            {"item_key": "carved_goblin_knuckle_dice", "weight": 20},
            {"item_key": "goblin_hide_greaves", "weight": 14},
            {"item_key": "tanned_leather_sling", "weight": 14},
            {"item_key": "flint_and_pyrite_striker", "weight": 16},
            {"item_key": "tinker_lockpick_roll", "weight": 10},
            {"item_key": "bitter_wormwood_antidote", "weight": 12},
            {"item_key": "ironbound_flanged_mace", "weight": 8},
            {"item_key": "leg_goblin_kings_iron_skillet", "weight": 1},
        ],
    },
    "newbie_undead": {
        "table_id": "newbie_undead",
        "tier": "normal",
        "level_range": (4, 15),
        "drop_rolls": (1, 2),
        "item_chance": 0.58,
        "entries": [
            {"item_key": "cracked_crypt_censer_lid", "weight": 18},
            {"item_key": "woven_bone_fetish", "weight": 16},
            {"item_key": "tide_stone_rosary", "weight": 14},
            {"item_key": "crypt_breaker_morningstar", "weight": 12},
            {"item_key": "silverleaf_mana_tonic", "weight": 14},
            {"item_key": "sanctified_ash_totem", "weight": 10},
            {"item_key": "unid_salt_caked_blade", "weight": 6},
            {"item_key": "leg_rat_king_silver_bell", "weight": 1},
        ],
    },
    "newbie_bandit": {
        "table_id": "newbie_bandit",
        "tier": "normal",
        "level_range": (5, 15),
        "drop_rolls": (1, 2),
        "item_chance": 0.65,
        "entries": [
            {"item_key": "smuggler_cutlass", "weight": 16},
            {"item_key": "brigand_twin_edge_falchion", "weight": 12},
            {"item_key": "brigandine_scout_vest", "weight": 14},
            {"item_key": "bandit_bounty_brass_tag", "weight": 20},
            {"item_key": "rusted_smuggler_manifest", "weight": 14},
            {"item_key": "valenholm_spiced_cider", "weight": 15},
            {"item_key": "sunken_mint_silver_ingot", "weight": 10},
            {"item_key": "unid_salt_caked_blade", "weight": 5},
        ],
    },
    "mid_beast": {
        "table_id": "mid_beast",
        "tier": "normal",
        "level_range": (16, 45),
        "drop_rolls": (1, 2),
        "item_chance": 0.60,
        "entries": [
            {"item_key": "cured_marsh_wyvern_hide", "weight": 20},
            {"item_key": "marsh_stalker_cuirass", "weight": 14},
            {"item_key": "wolfskin_ranger_leggings", "weight": 14},
            {"item_key": "wolf_fang_torc", "weight": 12},
            {"item_key": "sinew_backed_warbow", "weight": 10},
            {"item_key": "highland_boar_spear", "weight": 10},
            {"item_key": "crimson_mending_draught", "weight": 16},
            {"item_key": "unid_wrapped_yew_bow", "weight": 4},
        ],
    },
    "mid_undead": {
        "table_id": "mid_undead",
        "tier": "normal",
        "level_range": (18, 55),
        "drop_rolls": (1, 2),
        "item_chance": 0.62,
        "entries": [
            {"item_key": "silver_vein_ore", "weight": 18},
            {"item_key": "sanctuary_silver_mace", "weight": 12},
            {"item_key": "silver_faced_buckler", "weight": 12},
            {"item_key": "obsidian_ward_locket", "weight": 12},
            {"item_key": "silver_moon_mana_phial", "weight": 16},
            {"item_key": "unid_engraved_iron_mace", "weight": 6},
            {"item_key": "unid_tarnished_signet", "weight": 6},
            {"item_key": "leg_salt_wife_lantern", "weight": 1},
        ],
    },
    "mid_arachnid": {
        "table_id": "mid_arachnid",
        "tier": "normal",
        "level_range": (20, 52),
        "drop_rolls": (1, 2),
        "item_chance": 0.62,
        "entries": [
            {"item_key": "arachnid_silk_spool", "weight": 26},
            {"item_key": "venomed_fang_kris", "weight": 14},
            {"item_key": "jade_viper_coil", "weight": 12},
            {"item_key": "sea_salt_purging_phial", "weight": 16},
            {"item_key": "whetstone_viper_coating", "weight": 12},
            {"item_key": "nightwatch_rondel", "weight": 10},
            {"item_key": "unid_stained_silk_cape", "weight": 5},
        ],
    },
    "mid_cultist": {
        "table_id": "mid_cultist",
        "tier": "normal",
        "level_range": (24, 60),
        "drop_rolls": (1, 2),
        "item_chance": 0.65,
        "entries": [
            {"item_key": "cosmologist_star_robe", "weight": 14},
            {"item_key": "crimson_moon_spire_staff", "weight": 12},
            {"item_key": "crimson_ember_talisman", "weight": 14},
            {"item_key": "garnet_spark_ring", "weight": 14},
            {"item_key": "azure_focus_elixir", "weight": 18},
            {"item_key": "alchemical_quicksilver_vial", "weight": 16},
            {"item_key": "unid_pewter_astrolabe", "weight": 6},
            {"item_key": "leg_ledger_of_lost_debts", "weight": 1},
        ],
    },
    "mid_construct": {
        "table_id": "mid_construct",
        "tier": "normal",
        "level_range": (26, 65),
        "drop_rolls": (1, 2),
        "item_chance": 0.64,
        "entries": [
            {"item_key": "tempered_harbor_steel_bar", "weight": 20},
            {"item_key": "sunken_bronze_plate", "weight": 18},
            {"item_key": "cold_iron_rivets", "weight": 18},
            {"item_key": "blackavar_full_breastplate", "weight": 10},
            {"item_key": "blackavar_bulwark", "weight": 10},
            {"item_key": "granite_headed_maul", "weight": 10},
            {"item_key": "unid_blackened_greaves", "weight": 6},
            {"item_key": "leg_clockwork_construct_heart", "weight": 1},
        ],
    },
    "mid_fey": {
        "table_id": "mid_fey",
        "tier": "normal",
        "level_range": (28, 68),
        "drop_rolls": (1, 2),
        "item_chance": 0.64,
        "entries": [
            {"item_key": "fey_woven_hood", "weight": 14},
            {"item_key": "fey_step_slippers", "weight": 14},
            {"item_key": "emerald_fern_brooch", "weight": 16},
            {"item_key": "mist_woven_drape", "weight": 12},
            {"item_key": "mithril_filigree_wire", "weight": 18},
            {"item_key": "wind_stride_tincture", "weight": 16},
            {"item_key": "unid_green_velvet_robe", "weight": 6},
            {"item_key": "leg_fey_bargain_mirror", "weight": 1},
            {"item_key": "leg_oakheart_warden_bow", "weight": 1},
        ],
    },
    "high_sky": {
        "table_id": "high_sky",
        "tier": "champion",
        "level_range": (65, 92),
        "drop_rolls": (1, 3),
        "item_chance": 0.72,
        "entries": [
            {"item_key": "storm_glass_dust", "weight": 20},
            {"item_key": "astral_silk_bolt", "weight": 18},
            {"item_key": "sky_iron_greatsword", "weight": 12},
            {"item_key": "sky_iron_armet", "weight": 12},
            {"item_key": "aether_spire_pike", "weight": 12},
            {"item_key": "storm_tendon_recurve", "weight": 12},
            {"item_key": "unid_scratched_mithril_boots", "weight": 8},
            {"item_key": "unid_split_horn_bow", "weight": 6},
            {"item_key": "leg_wyvern_scale_harp_bow", "weight": 2},
        ],
    },
    "high_rift": {
        "table_id": "high_rift",
        "tier": "champion",
        "level_range": (70, 96),
        "drop_rolls": (1, 3),
        "item_chance": 0.74,
        "entries": [
            {"item_key": "rift_crystal_prism", "weight": 20},
            {"item_key": "umbral_obsidian_core", "weight": 18},
            {"item_key": "rift_weaver_vestments", "weight": 12},
            {"item_key": "rift_ward_mirror_shield", "weight": 12},
            {"item_key": "rift_clarity_elixir", "weight": 16},
            {"item_key": "astral_glass_grandstaff", "weight": 10},
            {"item_key": "unid_hum_ring_of_iron", "weight": 8},
            {"item_key": "unid_wrapped_obsidian_staff", "weight": 6},
            {"item_key": "leg_rift_glass_cleaver", "weight": 2},
            {"item_key": "leg_umbral_horizon_ring", "weight": 2},
        ],
    },
    "high_abyss": {
        "table_id": "high_abyss",
        "tier": "champion",
        "level_range": (68, 95),
        "drop_rolls": (1, 3),
        "item_chance": 0.74,
        "entries": [
            {"item_key": "abyssal_coral_shard", "weight": 20},
            {"item_key": "abyssal_bronze_gladius", "weight": 14},
            {"item_key": "abyssal_carapace_aegis", "weight": 12},
            {"item_key": "abyssal_anchor_hammer", "weight": 12},
            {"item_key": "abyssal_breath_draught", "weight": 16},
            {"item_key": "abyssal_nautilus_pendant", "weight": 12},
            {"item_key": "unid_cracked_coral_helm", "weight": 8},
            {"item_key": "unid_salt_etched_amulet", "weight": 6},
            {"item_key": "leg_abyssal_kraken_harpoon", "weight": 2},
            {"item_key": "leg_sunken_bell_hammer", "weight": 2},
        ],
    },
    "high_temple": {
        "table_id": "high_temple",
        "tier": "champion",
        "level_range": (72, 98),
        "drop_rolls": (1, 3),
        "item_chance": 0.75,
        "entries": [
            {"item_key": "sovereign_wax_catalyst", "weight": 18},
            {"item_key": "tri_moon_archmage_rod", "weight": 10},
            {"item_key": "tri_moon_sovereign_medallion", "weight": 10},
            {"item_key": "tri_moon_convergence_brew", "weight": 16},
            {"item_key": "sun_gold_panacea", "weight": 14},
            {"item_key": "sovereign_steel_arming_sword", "weight": 12},
            {"item_key": "unid_pitted_gold_crownlet", "weight": 8},
            {"item_key": "unid_frayed_astral_shroud", "weight": 8},
            {"item_key": "leg_silver_moon_astrolabe", "weight": 2},
            {"item_key": "leg_valenholm_chronicle_quill", "weight": 2},
        ],
    },
    "high_dragon": {
        "table_id": "high_dragon",
        "tier": "elite",
        "level_range": (82, 100),
        "drop_rolls": (2, 3),
        "item_chance": 0.85,
        "entries": [
            {"item_key": "elder_dragon_scale", "weight": 22},
            {"item_key": "wyrm_marrow_flask", "weight": 18},
            {"item_key": "drake_scale_harness", "weight": 14},
            {"item_key": "dragon_scale_tower_shield", "weight": 12},
            {"item_key": "wyrm_bone_executioner", "weight": 12},
            {"item_key": "dragon_blood_fury_tonic", "weight": 16},
            {"item_key": "unid_charred_scale_vest", "weight": 8},
            {"item_key": "unid_heavy_meteoric_greataxe", "weight": 6},
            {"item_key": "leg_elder_wyrm_signet", "weight": 3},
        ],
    },
    "elite_cache": {
        "table_id": "elite_cache",
        "tier": "elite",
        "level_range": (35, 98),
        "drop_rolls": (2, 4),
        "item_chance": 0.90,
        "entries": [
            {"item_key": "star_iron_ingot", "weight": 18},
            {"item_key": "crimson_steel_billet", "weight": 16},
            {"item_key": "sovereign_crimson_flask", "weight": 16},
            {"item_key": "unid_rusted_tower_shield", "weight": 10},
            {"item_key": "unid_ivory_handled_estoc", "weight": 10},
            {"item_key": "unid_sealed_crystal_vial", "weight": 10},
            {"item_key": "leg_cartographer_waystone_compass", "weight": 4},
            {"item_key": "leg_alchemist_bottomless_flask", "weight": 4},
            {"item_key": "leg_whisper_fang_stiletto", "weight": 3},
            {"item_key": "leg_blackavar_mist_boots", "weight": 3},
            {"item_key": "leg_silk_parry_gloves", "weight": 3},
            {"item_key": "leg_seawall_aegis", "weight": 3},
            {"item_key": "leg_breakwater_helm", "weight": 3},
        ],
    },
    "anchor_boss_hoard": {
        "table_id": "anchor_boss_hoard",
        "tier": "anchor_boss",
        "level_range": (75, 100),
        "drop_rolls": (3, 5),
        "item_chance": 1.0,
        "entries": [
            {"item_key": "anchor_boss_heartstone", "weight": 24},
            {"item_key": "three_moon_ambergris", "weight": 18},
            {"item_key": "last_night_summit_cordial", "weight": 16},
            {"item_key": "valenholm_bastion_plate", "weight": 12},
            {"item_key": "star_iron_citadel_shield", "weight": 12},
            {"item_key": "world_pillar_greatmaul", "weight": 12},
            {"item_key": "unid_sealed_sovereign_case", "weight": 10},
            {"item_key": "unid_stained_plate_gauntlets", "weight": 10},
            {"item_key": "leg_summit_bonfire_greatsword", "weight": 5},
            {"item_key": "leg_floodcrest_war_plate", "weight": 5},
            {"item_key": "leg_sovereign_ember_crown", "weight": 5},
            {"item_key": "leg_cinder_oar_halberd", "weight": 4},
            {"item_key": "leg_ferryman_lantern_mantle", "weight": 4},
            {"item_key": "leg_charon_toll_amulet", "weight": 4},
            {"item_key": "leg_crimson_eclipse_robe", "weight": 4},
            {"item_key": "leg_harbor_oath_cuirass", "weight": 4},
        ],
    },
}


def _weighted_pick(entries: list[dict[str, Any]], rng: random.Random) -> str:
    total = sum(int(e["weight"]) for e in entries)
    roll = rng.uniform(0, total)
    cursor = 0.0
    for e in entries:
        cursor += int(e["weight"])
        if roll <= cursor:
            return str(e["item_key"])
    return str(entries[-1]["item_key"])


def roll_loot(
    table_id: str,
    level: int,
    is_newbie_eligible: bool = False,
    daily_crystals_found: int = 0,
    rng: random.Random | None = None,
) -> dict[str, Any]:
    """
    Roll a complete loot drop: coins, weighted item drops, and Moon Crystal roll.
    """
    if table_id not in LOOT_TABLES:
        raise KeyError(f"Unknown loot table: {table_id!r}")
    gen = rng if rng is not None else random
    table = LOOT_TABLES[table_id]
    lvl = _clamp_level(level)

    coins = roll_coin_drop(lvl, tier=table["tier"], rng=gen)

    min_r, max_r = table["drop_rolls"]
    roll_count = gen.randint(int(min_r), int(max_r))
    dropped_items: list[dict[str, Any]] = []
    for _ in range(roll_count):
        if gen.random() <= float(table["item_chance"]):
            key = _weighted_pick(table["entries"], gen)
            spec = ITEMS_CATALOG[key]
            dropped_items.append(
                {
                    "item_key": key,
                    "name": spec["name"],
                    "rarity": spec["rarity"],
                    "slot": spec["slot"],
                    "level": spec["level"],
                    "value_copper": spec["value_copper"],
                }
            )

    moon_crystal = roll_moon_crystal(
        is_newbie_eligible=is_newbie_eligible,
        daily_crystals_found=daily_crystals_found,
        rng=gen,
    )

    return {
        "table_id": table_id,
        "level": lvl,
        "coins": coins,
        "items": dropped_items,
        "moon_crystal": moon_crystal,
    }
