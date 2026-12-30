"""
HOLM 250+ Build Curve Simulator (world/build_curve_simulator.py).

Generates and simulates 304 distinct character builds across all 16 main guilds,
specialized sub-guilds/archetypes (Glass Cannon Evoker, Sustained Elemental /
Stormbinder, Mist Mage with 0 equipped gear, Shapeshifting Dragon with low XP
rate and apex raid boss killing, Ironbound Main Tank, Paladin Off-Tank,
Aegisweaver Party Ward, Dawnweaver Main Healer, Gilded Troupe Bard, Witch
Debuffer, Nightblade Assassin, Ashen Fist Brawler, Ossuary Drain, Grovekeeper,
Inquisitor of Dusk, Sylvan Warden, Cosmologist), 8+ races from world/races.py,
and 4 gear/stat profiles grounded in world/dharan_equipment.py and
world/gear_sets_bis.py.

Evaluates every build at checkpoints L10, L20, L50, and L150 across three
distinct performance curves:
  1. Solo XP/min Curve (kill speed, SP/HP sustain, solo survivability, XP rate)
  2. Party DPS & Utility Curve (party DPS behind a P1 tank + party utility)
  3. Raid Boss-Killer Curve (L50+ / 20M XP Tiamat-tier survivability + boss shred)

Outputs:
  - /tmp/build_curves.json
  - /workspace/reddragon/docs/build_curves_matrix.md
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from world import caster_niches as CN
from world import dharan_equipment as DE
from world import gear_sets_bis as GB
from world import guilds as G
from world import races as R

CHECKPOINTS = (10, 20, 50, 150)

DEFAULT_JSON_PATH = "/tmp/build_curves.json"
DEFAULT_MATRIX_PATH = "/workspace/reddragon/docs/build_curves_matrix.md"

# 16 main HOLM combat/adventuring guilds (excluding freestanding utility guilds).
MAIN_16_GUILDS = (
    "Ironbound",
    "Ashen Fist",
    "Aegisweaver",
    "Stormbinder",
    "Arcane Evoker",
    "Ossuary",
    "Coven of Mind",
    "Paladin",
    "Dawnweaver",
    "Inquisitor of Dusk",
    "Gilded Troupe",
    "Nightblade",
    "Grovekeeper",
    "Shapeshifter",
    "Sylvan Warden",
    "Cosmologist",
)

# Gear tiers ordered from naked to full top-slot BiS.
GEAR_TIERS = (
    "naked",
    "starter_10k_50k",
    "midgame",
    "bis_top_slot",
)

# Mist Mage cannot wear any equipment; its 4 variants are zero-gear focus builds.
MIST_MAGE_FOCUSES = (
    "mist_balanced",
    "mist_glass_cannon",
    "mist_evasion_ward",
    "mist_arcane_focus",
)

# Archetype definitions covering all 16 main guilds plus specialized sub-guilds.
# 19 archetypes x 4 races x 4 gear/focus profiles = 304 distinct builds.
ARCHETYPES: list[dict[str, Any]] = [
    {
        "key": "evoker_glass_cannon",
        "label": "Arcane Evoker (Glass Cannon)",
        "guild": "Arcane Evoker",
        "subguild": "evoker_of_vacuum",
        "role_family": "caster_burst",
        "gear_track": "int",
        "primary_stat": "INT",
        "secondary_stat": "WIS",
        "is_glass_cannon": True,
        "base_dps": 1.38,
        "sp_cost_mult": 1.30,
        "solo_surv": 0.64,
        "party_dps_mult": 1.36,
        "party_utility": 0.14,
        "raid_surv": 0.72,
        "raid_boss_mult": 1.24,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("mindflayer", "drow", "elf", "human"),
        "notes": "High-drain arcane artillery; glass cannon shines behind a P1 tank.",
    },
    {
        "key": "stormbinder_elemental",
        "label": "Stormbinder (Sustained Elemental)",
        "guild": "Stormbinder",
        "subguild": "nether_mage",
        "role_family": "caster_sustain",
        "gear_track": "int",
        "primary_stat": "INT",
        "secondary_stat": "WIS",
        "is_glass_cannon": False,
        "base_dps": 1.12,
        "sp_cost_mult": 0.84,
        "solo_surv": 0.96,
        "party_dps_mult": 1.06,
        "party_utility": 0.18,
        "raid_surv": 0.88,
        "raid_boss_mult": 1.02,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("elf", "human", "drow", "gnome"),
        "notes": "Low-drain elemental chainer; smooth solo grind and endless BiS loops.",
    },
    {
        "key": "mist_mage_zero_gear",
        "label": "Mist Mage (Zero-Gear Mist Form)",
        "guild": "Stormbinder",
        "subguild": "mist_mage",
        "role_family": "caster_control",
        "gear_track": "none_mist",
        "primary_stat": "INT",
        "secondary_stat": "DEX",
        "is_glass_cannon": False,
        "base_dps": 0.98,
        "sp_cost_mult": 0.82,
        "solo_surv": 1.05,
        "party_dps_mult": 0.92,
        "party_utility": 0.62,
        "raid_surv": 1.04,
        "raid_boss_mult": 0.84,
        "xp_rate_mult": 1.0,
        "zero_gear": True,
        "races": ("elf", "drow", "mindflayer", "gnome"),
        "notes": "Turns into mist; 0 equipment slots allowed. Innate mist evasion and party AoE control.",
    },
    {
        "key": "shapeshifting_dragon",
        "label": "Shapeshifting Dragon (Wyrm Form)",
        "guild": "Shapeshifter",
        "subguild": "dragon_form",
        "role_family": "raid_titan",
        "gear_track": "martial",
        "primary_stat": "STR",
        "secondary_stat": "CON",
        "is_glass_cannon": False,
        "base_dps": 1.24,
        "sp_cost_mult": 0.70,
        "solo_surv": 1.28,
        "party_dps_mult": 1.10,
        "party_utility": 0.24,
        "raid_surv": 1.52,
        "raid_boss_mult": 1.62,
        "xp_rate_mult": 0.22,
        "zero_gear": False,
        "races": ("troll", "dwarf", "ent", "human"),
        "notes": "Horrible XP rate (0.22x); built to survive and shred 20M XP bosses like Tiamat.",
    },
    {
        "key": "shapeshifter_primal",
        "label": "Shapeshifter (Primal Hybrid)",
        "guild": "Shapeshifter",
        "subguild": "primal_pack",
        "role_family": "hybrid_bruiser",
        "gear_track": "martial",
        "primary_stat": "STR",
        "secondary_stat": "WIS",
        "is_glass_cannon": False,
        "base_dps": 1.04,
        "sp_cost_mult": 0.78,
        "solo_surv": 1.14,
        "party_dps_mult": 0.94,
        "party_utility": 0.22,
        "raid_surv": 1.10,
        "raid_boss_mult": 0.98,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("ent", "troll", "dwarf", "human"),
        "notes": "Flexible wolf/bear/claw solo bruiser without the Dragon XP penalty.",
    },
    {
        "key": "ironbound_main_tank",
        "label": "Ironbound (Main Tank P1)",
        "guild": "Ironbound",
        "subguild": "bulwark_warden",
        "role_family": "tank_p1",
        "gear_track": "tank",
        "primary_stat": "CON",
        "secondary_stat": "STR",
        "is_glass_cannon": False,
        "base_dps": 0.88,
        "sp_cost_mult": 0.40,
        "solo_surv": 1.32,
        "party_dps_mult": 0.74,
        "party_utility": 0.74,
        "raid_surv": 1.56,
        "raid_boss_mult": 1.30,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("troll", "dwarf", "ent", "human"),
        "notes": "Position 1 aggro wall absorbing 100% of physical boss hits.",
    },
    {
        "key": "ironbound_cleaver",
        "label": "Ironbound (Two-Hand Cleaver)",
        "guild": "Ironbound",
        "subguild": "warlord_cleaver",
        "role_family": "martial_dps",
        "gear_track": "martial",
        "primary_stat": "STR",
        "secondary_stat": "CON",
        "is_glass_cannon": False,
        "base_dps": 1.10,
        "sp_cost_mult": 0.42,
        "solo_surv": 1.18,
        "party_dps_mult": 1.02,
        "party_utility": 0.20,
        "raid_surv": 1.12,
        "raid_boss_mult": 1.04,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("troll", "minotaur", "dwarf", "human"),
        "notes": "Zero-downtime heavy weapon grinder with reliable solo XP pace.",
    },
    {
        "key": "paladin_offtank",
        "label": "Paladin (Off-Tank P2 Crusader)",
        "guild": "Paladin",
        "subguild": "crusader_oath",
        "role_family": "tank_p2",
        "gear_track": "tank",
        "primary_stat": "STR",
        "secondary_stat": "WIS",
        "is_glass_cannon": False,
        "base_dps": 0.94,
        "sp_cost_mult": 0.68,
        "solo_surv": 1.24,
        "party_dps_mult": 0.82,
        "party_utility": 0.62,
        "raid_surv": 1.42,
        "raid_boss_mult": 1.22,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("dwarf", "human", "ent", "troll"),
        "notes": "Sturdy Position 2 off-tank absorbing spell spill with oath self-heals.",
    },
    {
        "key": "aegisweaver_ward",
        "label": "Aegisweaver (Party Ward)",
        "guild": "Aegisweaver",
        "subguild": "master_of_disruption",
        "role_family": "support_ward",
        "gear_track": "wis",
        "primary_stat": "WIS",
        "secondary_stat": "INT",
        "is_glass_cannon": False,
        "base_dps": 0.82,
        "sp_cost_mult": 0.80,
        "solo_surv": 1.18,
        "party_dps_mult": 0.76,
        "party_utility": 0.88,
        "raid_surv": 1.38,
        "raid_boss_mult": 1.24,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("gnome", "ent", "elf", "human"),
        "notes": "Reflective barriers and spell disruption; essential on high-AoE raid bosses.",
    },
    {
        "key": "dawnweaver_healer",
        "label": "Dawnweaver (Main Healer)",
        "guild": "Dawnweaver",
        "subguild": "high_priest",
        "role_family": "support_healer",
        "gear_track": "wis",
        "primary_stat": "WIS",
        "secondary_stat": "CON",
        "is_glass_cannon": False,
        "base_dps": 0.78,
        "sp_cost_mult": 0.72,
        "solo_surv": 1.16,
        "party_dps_mult": 0.68,
        "party_utility": 0.96,
        "raid_surv": 1.34,
        "raid_boss_mult": 1.28,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("ent", "gnome", "elf", "dwarf"),
        "notes": "Premier raid healer with low SP drain to keep 15+ player raids alive.",
    },
    {
        "key": "gilded_troupe_bard",
        "label": "Gilded Troupe (Party Bard)",
        "guild": "Gilded Troupe",
        "subguild": "balladeer",
        "role_family": "support_bard",
        "gear_track": "wis",
        "primary_stat": "CHA",
        "secondary_stat": "WIS",
        "is_glass_cannon": False,
        "base_dps": 0.86,
        "sp_cost_mult": 0.76,
        "solo_surv": 0.94,
        "party_dps_mult": 0.84,
        "party_utility": 0.98,
        "raid_surv": 1.04,
        "raid_boss_mult": 1.12,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("elf", "drow", "human", "gnome"),
        "notes": "Songs multiply party haste, SP regen, and hit rate; weak solo, massive in parties.",
    },
    {
        "key": "coven_witch_debuffer",
        "label": "Coven of Mind (Witch Debuffer)",
        "guild": "Coven of Mind",
        "subguild": "witch",
        "role_family": "support_debuffer",
        "gear_track": "int",
        "primary_stat": "INT",
        "secondary_stat": "WIS",
        "is_glass_cannon": False,
        "base_dps": 1.02,
        "sp_cost_mult": 0.92,
        "solo_surv": 0.90,
        "party_dps_mult": 1.04,
        "party_utility": 0.82,
        "raid_surv": 0.96,
        "raid_boss_mult": 1.18,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("mindflayer", "drow", "elf", "gnome"),
        "notes": "Witch probe and hexes shred boss resists and amplify entire raid DPS.",
    },
    {
        "key": "nightblade_assassin",
        "label": "Nightblade (Shadow Assassin)",
        "guild": "Nightblade",
        "subguild": "shadow_assassin",
        "role_family": "martial_glass",
        "gear_track": "agile",
        "primary_stat": "DEX",
        "secondary_stat": "STR",
        "is_glass_cannon": True,
        "base_dps": 1.26,
        "sp_cost_mult": 0.50,
        "solo_surv": 0.84,
        "party_dps_mult": 1.28,
        "party_utility": 0.16,
        "raid_surv": 0.78,
        "raid_boss_mult": 1.06,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("drow", "elf", "human", "dwarf"),
        "notes": "High-crit ambush assassin; excels in solo speed and behind a P1 tank.",
    },
    {
        "key": "ashen_fist_brawler",
        "label": "Ashen Fist (Ki Brawler)",
        "guild": "Ashen Fist",
        "subguild": "iron_palm",
        "role_family": "martial_solo",
        "gear_track": "agile",
        "primary_stat": "DEX",
        "secondary_stat": "STR",
        "is_glass_cannon": False,
        "base_dps": 1.14,
        "sp_cost_mult": 0.45,
        "solo_surv": 1.12,
        "party_dps_mult": 1.04,
        "party_utility": 0.16,
        "raid_surv": 1.02,
        "raid_boss_mult": 0.96,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("human", "dwarf", "drow", "troll"),
        "notes": "Consistent low-downtime unarmed grinder; strong solo XP curve.",
    },
    {
        "key": "ossuary_drain",
        "label": "Ossuary (Soul Drain)",
        "guild": "Ossuary",
        "subguild": "lords_of_undeath",
        "role_family": "caster_drain",
        "gear_track": "int",
        "primary_stat": "INT",
        "secondary_stat": "WIS",
        "is_glass_cannon": False,
        "base_dps": 1.16,
        "sp_cost_mult": 0.96,
        "solo_surv": 1.16,
        "party_dps_mult": 1.06,
        "party_utility": 0.24,
        "raid_surv": 0.98,
        "raid_boss_mult": 1.04,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("mindflayer", "drow", "elf", "human"),
        "notes": "Life-siphon and corpse-harvest sustain; premier solo attrition grinder.",
    },
    {
        "key": "grovekeeper_nature",
        "label": "Grovekeeper (Nature Sustain)",
        "guild": "Grovekeeper",
        "subguild": "chanter_of_deep_earth",
        "role_family": "caster_wis_sustain",
        "gear_track": "wis",
        "primary_stat": "WIS",
        "secondary_stat": "CON",
        "is_glass_cannon": False,
        "base_dps": 1.05,
        "sp_cost_mult": 0.94,
        "solo_surv": 1.12,
        "party_dps_mult": 0.95,
        "party_utility": 0.40,
        "raid_surv": 1.05,
        "raid_boss_mult": 0.94,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("ent", "gnome", "elf", "dwarf"),
        "notes": "Smooth WIS sustain and outdoor AoE; steady across solo and party play.",
    },
    {
        "key": "inquisitor_zealot",
        "label": "Inquisitor of Dusk (Blood Zealot)",
        "guild": "Inquisitor of Dusk",
        "subguild": "sacrificer",
        "role_family": "caster_burst",
        "gear_track": "wis",
        "primary_stat": "WIS",
        "secondary_stat": "INT",
        "is_glass_cannon": True,
        "base_dps": 1.30,
        "sp_cost_mult": 1.24,
        "solo_surv": 0.70,
        "party_dps_mult": 1.26,
        "party_utility": 0.22,
        "raid_surv": 0.80,
        "raid_boss_mult": 1.20,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("ent", "gnome", "drow", "human"),
        "notes": "Trades blood and heavy SP drain for punishing single-target boss burn.",
    },
    {
        "key": "sylvan_warden_ranger",
        "label": "Sylvan Warden (Storm Ranger)",
        "guild": "Sylvan Warden",
        "subguild": "storm_tracker",
        "role_family": "hybrid_skirmisher",
        "gear_track": "agile",
        "primary_stat": "DEX",
        "secondary_stat": "WIS",
        "is_glass_cannon": False,
        "base_dps": 1.08,
        "sp_cost_mult": 0.74,
        "solo_surv": 1.06,
        "party_dps_mult": 1.00,
        "party_utility": 0.34,
        "raid_surv": 0.98,
        "raid_boss_mult": 0.96,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("elf", "drow", "ent", "human"),
        "notes": "Elemental-infused blades and root control; versatile outdoor skirmisher.",
    },
    {
        "key": "cosmologist_astral",
        "label": "Cosmologist (Astral Nuker)",
        "guild": "Cosmologist",
        "subguild": "triple_conjunction_master",
        "role_family": "caster_burst",
        "gear_track": "int",
        "primary_stat": "INT",
        "secondary_stat": "WIS",
        "is_glass_cannon": True,
        "base_dps": 1.32,
        "sp_cost_mult": 1.20,
        "solo_surv": 0.68,
        "party_dps_mult": 1.30,
        "party_utility": 0.20,
        "raid_surv": 0.76,
        "raid_boss_mult": 1.22,
        "xp_rate_mult": 1.0,
        "zero_gear": False,
        "races": ("mindflayer", "elf", "drow", "gnome"),
        "notes": "Sky-phased celestial burst windows; fragile alone, lethal in raids.",
    },
]


def _load_real_gear_baselines() -> dict[str, dict[str, float]]:
    """
    Pull real top-slot BiS totals from world.dharan_equipment and
    world.gear_sets_bis so all gear curves stay anchored to live HOLM data.
    """
    int_top = DE.get_top_slot_items("int", limit_per_slot=1)
    wis_top = DE.get_top_slot_items("wis", limit_per_slot=1)
    spr_top = DE.get_top_slot_items("sp_regen", limit_per_slot=1)

    int_totals = int_top.get("loadout_totals", {})
    wis_totals = wis_top.get("loadout_totals", {})
    spr_totals = spr_top.get("loadout_totals", {})

    bis_int_spec = GB.bis_set_spec("bis_int")
    bis_wis_spec = GB.bis_set_spec("bis_wis")

    raw_items = DE.get_all_dharan_items()
    all_items = raw_items.values() if isinstance(raw_items, dict) else raw_items
    best_by_slot: dict[str, dict[str, float]] = {}
    for item in all_items:
        slot = item.get("normalized_slot") or item.get("slot") or ""
        if not slot or slot in ("utility", "unknown"):
            continue
        stats = item.get("stats") or {}
        score = (
            float(stats.get("str", 0)) * 2.0
            + float(stats.get("dex", 0)) * 1.4
            + float(stats.get("con", 0)) * 1.6
            + float(stats.get("ac", 0)) * 0.5
            + float(stats.get("hp_regen", 0)) * 1.2
        )
        prev = best_by_slot.get(slot)
        if prev is None or score > prev["_score"]:
            best_by_slot[slot] = {
                "_score": score,
                "str": float(stats.get("str", 0)),
                "dex": float(stats.get("dex", 0)),
                "con": float(stats.get("con", 0)),
                "ac": float(stats.get("ac", 0)),
                "hp_regen": float(stats.get("hp_regen", 0)),
            }

    martial_str = sum(v["str"] for v in best_by_slot.values())
    martial_dex = sum(v["dex"] for v in best_by_slot.values())
    martial_con = sum(v["con"] for v in best_by_slot.values())
    martial_ac = sum(v["ac"] for v in best_by_slot.values())
    martial_hpr = sum(v["hp_regen"] for v in best_by_slot.values())

    return {
        "int": {
            "item_count": int(int_top.get("loadout_item_count", 17)),
            "sp_regen": float(int_totals.get("sp_regen", 437)),
            "sp_regen_round": float(bis_int_spec.get("sp_regen_per_round", 26)),
            "primary_raw": float(int_totals.get("int", 433)),
            "secondary_raw": float(int_totals.get("wis", 40)),
            "ac": float(int_totals.get("ac", 521)),
            "spellpower": float(int_totals.get("spellpower", 440)),
            "hp_regen": 0.0,
        },
        "wis": {
            "item_count": int(wis_top.get("loadout_item_count", 18)),
            "sp_regen": float(wis_totals.get("sp_regen", 368)),
            "sp_regen_round": float(bis_wis_spec.get("sp_regen_per_round", 24)),
            "primary_raw": float(wis_totals.get("wis", 427)),
            "secondary_raw": float(wis_totals.get("int", 52)),
            "ac": float(wis_totals.get("ac", 368)),
            "spellpower": float(wis_totals.get("spellpower", 384)),
            "hp_regen": 0.0,
        },
        "sp_regen": {
            "item_count": int(spr_top.get("loadout_item_count", 17)),
            "sp_regen": float(spr_totals.get("sp_regen", 497)),
            "sp_regen_round": 30.0,
            "primary_raw": float(spr_totals.get("int", 249)),
            "secondary_raw": float(spr_totals.get("wis", 192)),
            "ac": float(spr_totals.get("ac", 474)),
            "spellpower": float(spr_totals.get("spellpower", 416)),
            "hp_regen": 0.0,
        },
        "martial": {
            "item_count": min(19, max(15, len(best_by_slot))),
            "sp_regen": 40.0,
            "sp_regen_round": 3.0,
            "primary_raw": max(260.0, martial_str),
            "secondary_raw": max(180.0, martial_con),
            "ac": max(550.0, martial_ac),
            "spellpower": 0.0,
            "hp_regen": max(140.0, martial_hpr),
        },
        "tank": {
            "item_count": min(19, max(15, len(best_by_slot))),
            "sp_regen": 55.0,
            "sp_regen_round": 4.0,
            "primary_raw": max(240.0, martial_con * 1.15),
            "secondary_raw": max(200.0, martial_str * 0.9),
            "ac": max(680.0, martial_ac * 1.25),
            "spellpower": 0.0,
            "hp_regen": max(180.0, martial_hpr * 1.2),
        },
        "agile": {
            "item_count": min(19, max(15, len(best_by_slot))),
            "sp_regen": 65.0,
            "sp_regen_round": 5.0,
            "primary_raw": max(250.0, martial_dex * 1.15),
            "secondary_raw": max(180.0, martial_str * 0.9),
            "ac": max(460.0, martial_ac * 0.85),
            "spellpower": 40.0,
            "hp_regen": max(110.0, martial_hpr * 0.8),
        },
    }


def _gear_profile_stats(
    gear_track: str,
    gear_tier: str,
    bis_baselines: dict[str, dict[str, float]],
    zero_gear: bool = False,
) -> dict[str, Any]:
    """Return concrete gear contribution for a tier (or strict 0 for Mist Mage)."""
    if zero_gear or gear_track == "none_mist":
        stance_mods = {
            "mist_balanced": {"dps_mod": 1.00, "surv_mod": 1.04, "util_mod": 1.06, "spr_innate": 115.0},
            "mist_glass_cannon": {"dps_mod": 1.16, "surv_mod": 0.86, "util_mod": 0.98, "spr_innate": 125.0},
            "mist_evasion_ward": {"dps_mod": 0.90, "surv_mod": 1.20, "util_mod": 1.16, "spr_innate": 110.0},
            "mist_arcane_focus": {"dps_mod": 1.08, "surv_mod": 0.96, "util_mod": 1.08, "spr_innate": 145.0},
        }
        mod = stance_mods.get(gear_tier, stance_mods["mist_balanced"])
        return {
            "gear_tier": "none_mist_form",
            "focus_variant": gear_tier,
            "equipped_item_count": 0,
            "sp_regen": 0.0,
            "innate_mist_sp_regen": mod["spr_innate"],
            "sp_regen_round": 0.0,
            "primary_raw": 0.0,
            "secondary_raw": 0.0,
            "ac": 0.0,
            "spellpower": 0.0,
            "hp_regen": 0.0,
            "gear_power_mult": 1.0,
            "mist_stance_dps": mod["dps_mod"],
            "mist_stance_surv": mod["surv_mod"],
            "mist_stance_util": mod["util_mod"],
        }

    base = bis_baselines[gear_track]
    tier_scales = {
        "naked": (0, 0.0, 0.0),
        "starter_10k_50k": (6, 0.22, 0.25),
        "midgame": (13, 0.56, 0.58),
        "bis_top_slot": (int(base["item_count"]), 1.00, 1.00),
    }
    item_count, stat_frac, ac_frac = tier_scales[gear_tier]
    return {
        "gear_tier": gear_tier,
        "focus_variant": gear_tier,
        "equipped_item_count": item_count,
        "sp_regen": round(base["sp_regen"] * stat_frac, 1),
        "innate_mist_sp_regen": 0.0,
        "sp_regen_round": round(base["sp_regen_round"] * stat_frac, 2),
        "primary_raw": round(base["primary_raw"] * stat_frac, 1),
        "secondary_raw": round(base["secondary_raw"] * stat_frac, 1),
        "ac": round(base["ac"] * ac_frac, 1),
        "spellpower": round(base["spellpower"] * stat_frac, 1),
        "hp_regen": round(base["hp_regen"] * stat_frac, 1),
        "gear_power_mult": round(1.0 + (0.68 * stat_frac), 3),
        "mist_stance_dps": 1.0,
        "mist_stance_surv": 1.0,
        "mist_stance_util": 1.0,
    }


def _race_profile(race_key: str) -> dict[str, Any]:
    """Read real race stats and XP rate from world.races.RACES."""
    rv = R.RACES[race_key]
    stats = dict(rv["stats"])
    exp_pct = float(rv.get("iom", {}).get("exp", 100) or 100)
    return {
        "key": race_key,
        "name": rv["name"],
        "stats": stats,
        "xp_rate": round(exp_pct / 100.0, 3),
    }


def _checkpoint_scale(level: int) -> dict[str, float]:
    """
    Scaling curve across checkpoints L10, L20, L50, and L150.
    At L150, post-cap skill mastery (>100% via quests/task points/XP dumps)
    gives accelerating disproportionate damage and boss-shred scaling.
    """
    if level == 10:
        return {"lvl_power": 1.00, "mob_xp_base": 1400.0, "gear_weight": 0.35, "raid_demand": 0.45, "mastery_mult": 1.00}
    if level == 20:
        return {"lvl_power": 2.35, "mob_xp_base": 5200.0, "gear_weight": 0.62, "raid_demand": 0.72, "mastery_mult": 1.08}
    if level == 50:
        return {"lvl_power": 6.40, "mob_xp_base": 24000.0, "gear_weight": 0.90, "raid_demand": 1.05, "mastery_mult": 1.28}
    return {"lvl_power": 18.50, "mob_xp_base": 115000.0, "gear_weight": 1.08, "raid_demand": 1.48, "mastery_mult": 1.72}


def _simulate_build_at_level(
    arch: dict[str, Any],
    race: dict[str, Any],
    gear: dict[str, Any],
    level: int,
) -> dict[str, float]:
    """Evaluate one build at a single checkpoint across all 3 curves."""
    ck = _checkpoint_scale(level)
    stats = race["stats"]

    primary = float(stats.get(arch["primary_stat"], 10))
    secondary = float(stats.get(arch["secondary_stat"], 10))
    con_stat = float(stats.get("CON", 10))
    dex_stat = float(stats.get("DEX", 10))
    int_stat = float(stats.get("INT", 10))
    wis_stat = float(stats.get("WIS", 10))

    niche = CN.get_niche(arch["guild"], arch.get("subguild")) if arch["guild"] in CN.MAIN_CASTER_NICHES else None
    niche_cost_mult = float(niche["sp_cost_mult"]) if niche and "sp_cost_mult" in niche else arch["sp_cost_mult"]
    sp_cost_mult = (arch["sp_cost_mult"] * 0.6) + (niche_cost_mult * 0.4)

    stat_offense = 1.0 + ((primary - 10.0) * 0.055) + ((secondary - 10.0) * 0.022)
    stat_defense = 1.0 + ((con_stat - 10.0) * 0.050) + ((dex_stat - 10.0) * 0.018)

    gw = ck["gear_weight"]
    gear_offense = 1.0 + (((gear["primary_raw"] / 400.0) * 0.48 + (gear["spellpower"] / 440.0) * 0.24) * gw)
    gear_defense = 1.0 + (((gear["ac"] / 600.0) * 0.52 + (gear["hp_regen"] / 180.0) * 0.22) * gw)

    if arch["zero_gear"]:
        mist_scale = 1.0 + (0.28 * gw)
        gear_offense = mist_scale * gear["mist_stance_dps"]
        gear_defense = (1.0 + (0.42 * gw)) * gear["mist_stance_surv"]

    is_caster = arch["role_family"].startswith("caster") or arch["role_family"].startswith("support")
    if is_caster:
        effective_spr = (
            (int_stat + wis_stat) * 3.2
            + (gear["sp_regen"] * gw)
            + (gear["innate_mist_sp_regen"] * gw)
        )
        sp_demand = (135.0 + (level * 1.45)) * sp_cost_mult
        sustain_ratio = min(1.0, (effective_spr + 35.0) / max(1.0, sp_demand))
        uptime_solo = 0.38 + (0.62 * (sustain_ratio ** 0.85))
        uptime_party = 0.50 + (0.50 * (sustain_ratio ** 0.78))
    else:
        hp_sustain = min(1.0, 0.72 + (gear["hp_regen"] * gw) / 360.0 + (con_stat - 10.0) * 0.025)
        uptime_solo = max(0.68, min(0.99, hp_sustain))
        uptime_party = 0.96
        sustain_ratio = uptime_solo

    # Curve 1: Solo XP/min
    raw_dps = arch["base_dps"] * stat_offense * gear_offense * ck["mastery_mult"]
    solo_surv_factor = arch["solo_surv"] * stat_defense * (0.76 + 0.24 * gear_defense)
    if arch["is_glass_cannon"]:
        solo_surv_factor *= (0.76 if gear["gear_tier"] == "naked" else 0.88)
    solo_surv_capped = min(1.18, max(0.42, solo_surv_factor))

    effective_xp_rate = race["xp_rate"] * arch["xp_rate_mult"]
    solo_xp_per_min = (
        ck["mob_xp_base"]
        * raw_dps
        * uptime_solo
        * solo_surv_capped
        * effective_xp_rate
    )

    # Curve 2: Party DPS & Utility (behind P1 tank)
    party_personal_dps = (
        100.0
        * ck["lvl_power"]
        * arch["base_dps"]
        * arch["party_dps_mult"]
        * stat_offense
        * gear_offense
        * uptime_party
        * ck["mastery_mult"]
    )
    util_gear_boost = 1.0 + (0.35 * gw * (gear["gear_power_mult"] - 1.0))
    if arch["zero_gear"]:
        util_gear_boost = (1.0 + 0.22 * gw) * gear["mist_stance_util"]
    party_utility_val = (
        115.0
        * ck["lvl_power"]
        * arch["party_utility"]
        * (0.85 + 0.15 * stat_offense)
        * util_gear_boost
        * (0.65 + 0.35 * uptime_party)
    )
    party_dps_utility = party_personal_dps + party_utility_val

    # Curve 3: Raid Boss-Killer (L50+ / 20M XP Tiamat tier)
    raid_gear_gate = 0.50 + 0.50 * (gear_defense ** 1.15)
    if arch["zero_gear"]:
        raid_gear_gate = 0.92 * gear["mist_stance_surv"]
    raid_surv_score = min(1.85, max(0.30, arch["raid_surv"] * stat_defense * raid_gear_gate))

    raid_offense = (
        100.0
        * ck["lvl_power"]
        * arch["base_dps"]
        * arch["raid_boss_mult"]
        * stat_offense
        * gear_offense
        * uptime_party
        * ck["mastery_mult"]
    )
    raid_anchor_bonus = (
        95.0
        * ck["lvl_power"]
        * arch["party_utility"]
        * arch["raid_boss_mult"]
        * util_gear_boost
    )
    raid_boss_score = (raid_offense * (0.48 + 0.52 * raid_surv_score)) + (raid_anchor_bonus * (0.55 + 0.45 * raid_surv_score))

    solo_tanking_score = 100.0 * ck["lvl_power"] * (arch["solo_surv"] ** 1.4) * stat_defense * gear_defense

    return {
        "level": level,
        "solo_xp_per_min": round(solo_xp_per_min, 1),
        "party_dps_utility": round(party_dps_utility, 1),
        "raid_boss_score": round(raid_boss_score, 1),
        "solo_tanking_score": round(solo_tanking_score, 1),
        "sustain_ratio": round(sustain_ratio, 3),
        "uptime_solo": round(uptime_solo, 3),
        "uptime_party": round(uptime_party, 3),
    }


def generate_builds() -> list[dict[str, Any]]:
    """Generate the full 304-build catalog across 19 archetypes, 8+ races, and 4 gear/focus tiers."""
    bis_baselines = _load_real_gear_baselines()
    builds: list[dict[str, Any]] = []

    for arch in ARCHETYPES:
        variants = MIST_MAGE_FOCUSES if arch["zero_gear"] else GEAR_TIERS
        for race_key in arch["races"]:
            race = _race_profile(race_key)
            for variant in variants:
                gear = _gear_profile_stats(
                    gear_track=arch["gear_track"],
                    gear_tier=variant,
                    bis_baselines=bis_baselines,
                    zero_gear=arch["zero_gear"],
                )
                build_id = f"{arch['key']}__{race_key}__{variant}"
                builds.append(
                    {
                        "build_id": build_id,
                        "archetype_key": arch["key"],
                        "archetype_label": arch["label"],
                        "guild": arch["guild"],
                        "subguild": arch["subguild"],
                        "role_family": arch["role_family"],
                        "is_glass_cannon": arch["is_glass_cannon"],
                        "zero_gear": arch["zero_gear"],
                        "xp_rate_mult": arch["xp_rate_mult"],
                        "race_key": race_key,
                        "race_name": race["name"],
                        "race_xp_rate": race["xp_rate"],
                        "effective_xp_rate": round(race["xp_rate"] * arch["xp_rate_mult"], 3),
                        "race_stats": race["stats"],
                        "gear_tier": gear["gear_tier"],
                        "focus_variant": gear["focus_variant"],
                        "equipped_item_count": gear["equipped_item_count"],
                        "gear_sp_regen": gear["sp_regen"],
                        "gear_ac": gear["ac"],
                        "notes": arch["notes"],
                        "_arch": arch,
                        "_race": race,
                        "_gear": gear,
                    }
                )
    return builds


def _assign_ranks(builds: list[dict[str, Any]], metric_key: str, rank_key: str) -> None:
    ordered = sorted(builds, key=lambda b: b["summary"][metric_key], reverse=True)
    for idx, b in enumerate(ordered, start=1):
        b["ranks"][rank_key] = idx


def run_simulation(
    write_json_path: str | None = DEFAULT_JSON_PATH,
    write_matrix_path: str | None = DEFAULT_MATRIX_PATH,
) -> dict[str, Any]:
    """
    Simulate all 304 builds across L10, L20, L50, and L150, compute rankings,
    guild role breakdowns, and balance outlier flags, and write JSON + Markdown.
    """
    bis_baselines = _load_real_gear_baselines()
    raw_builds = generate_builds()

    builds: list[dict[str, Any]] = []
    for b in raw_builds:
        arch = b.pop("_arch")
        race = b.pop("_race")
        gear = b.pop("_gear")

        checkpoints: dict[str, dict[str, float]] = {}
        for lvl in CHECKPOINTS:
            checkpoints[f"L{lvl}"] = _simulate_build_at_level(arch, race, gear, lvl)

        solo_composite = (
            checkpoints["L10"]["solo_xp_per_min"] * 0.15
            + checkpoints["L20"]["solo_xp_per_min"] * 0.30
            + checkpoints["L50"]["solo_xp_per_min"] * 0.35
            + (checkpoints["L150"]["solo_xp_per_min"] / 3.5) * 0.20
        )
        party_composite = (
            checkpoints["L10"]["party_dps_utility"] * 0.08
            + checkpoints["L20"]["party_dps_utility"] * 0.22
            + checkpoints["L50"]["party_dps_utility"] * 0.35
            + checkpoints["L150"]["party_dps_utility"] * 0.35
        )
        raid_composite = (
            checkpoints["L20"]["raid_boss_score"] * 0.10
            + checkpoints["L50"]["raid_boss_score"] * 0.38
            + checkpoints["L150"]["raid_boss_score"] * 0.52
        )
        solo_tank_composite = (
            checkpoints["L20"]["solo_tanking_score"] * 0.20
            + checkpoints["L50"]["solo_tanking_score"] * 0.40
            + checkpoints["L150"]["solo_tanking_score"] * 0.40
        )

        b["checkpoints"] = checkpoints
        b["summary"] = {
            "solo_xp_score": round(solo_composite, 1),
            "party_dps_score": round(party_composite, 1),
            "raid_boss_score": round(raid_composite, 1),
            "solo_tanking_score": round(solo_tank_composite, 1),
            "l50_solo_xp_per_min": checkpoints["L50"]["solo_xp_per_min"],
            "l150_solo_xp_per_min": checkpoints["L150"]["solo_xp_per_min"],
            "l50_sustain_ratio": checkpoints["L50"]["sustain_ratio"],
            "l150_sustain_ratio": checkpoints["L150"]["sustain_ratio"],
        }
        b["ranks"] = {}
        builds.append(b)

    _assign_ranks(builds, "solo_xp_score", "solo_rank")
    _assign_ranks(builds, "party_dps_score", "party_rank")
    _assign_ranks(builds, "raid_boss_score", "raid_rank")
    _assign_ranks(builds, "solo_tanking_score", "solo_tank_rank")

    total = len(builds)
    top_10_pct_cutoff = max(1, math.ceil(total * 0.10))

    outliers: list[dict[str, Any]] = []
    for b in builds:
        r = b["ranks"]
        if (
            r["solo_rank"] <= top_10_pct_cutoff
            and r["party_rank"] <= top_10_pct_cutoff
            and r["raid_rank"] <= top_10_pct_cutoff
        ):
            outliers.append(
                {
                    "build_id": b["build_id"],
                    "archetype": b["archetype_label"],
                    "race": b["race_name"],
                    "gear_tier": b["gear_tier"],
                    "solo_rank": r["solo_rank"],
                    "party_rank": r["party_rank"],
                    "raid_rank": r["raid_rank"],
                    "reason": f"Ranks in top {top_10_pct_cutoff} (top 10%) across all 3 curves.",
                }
            )

    guild_breakdown: list[dict[str, Any]] = []
    for guild_name in MAIN_16_GUILDS:
        g_builds = [b for b in builds if b["guild"] == guild_name]
        if not g_builds:
            continue
        best_solo = min(g_builds, key=lambda b: b["ranks"]["solo_rank"])
        best_party = min(g_builds, key=lambda b: b["ranks"]["party_rank"])
        best_raid = min(g_builds, key=lambda b: b["ranks"]["raid_rank"])
        avg_solo_rank = round(sum(b["ranks"]["solo_rank"] for b in g_builds) / len(g_builds), 1)
        avg_party_rank = round(sum(b["ranks"]["party_rank"] for b in g_builds) / len(g_builds), 1)
        avg_raid_rank = round(sum(b["ranks"]["raid_rank"] for b in g_builds) / len(g_builds), 1)

        best_curve = min(
            [("Solo XP", avg_solo_rank), ("Party DPS & Utility", avg_party_rank), ("Raid Boss-Killer", avg_raid_rank)],
            key=lambda pair: pair[1],
        )[0]
        guild_breakdown.append(
            {
                "guild": guild_name,
                "build_count": len(g_builds),
                "primary_niche": best_curve,
                "avg_solo_rank": avg_solo_rank,
                "avg_party_rank": avg_party_rank,
                "avg_raid_rank": avg_raid_rank,
                "best_solo_build": best_solo["build_id"],
                "best_solo_rank": best_solo["ranks"]["solo_rank"],
                "best_party_build": best_party["build_id"],
                "best_party_rank": best_party["ranks"]["party_rank"],
                "best_raid_build": best_raid["build_id"],
                "best_raid_rank": best_raid["ranks"]["raid_rank"],
            }
        )

    top_15_solo = sorted(builds, key=lambda b: b["ranks"]["solo_rank"])[:15]
    top_15_party = sorted(builds, key=lambda b: b["ranks"]["party_rank"])[:15]
    top_15_raid = sorted(builds, key=lambda b: b["ranks"]["raid_rank"])[:15]

    result = {
        "meta": {
            "total_builds": total,
            "archetype_count": len(ARCHETYPES),
            "main_guild_count": len(MAIN_16_GUILDS),
            "checkpoints": list(CHECKPOINTS),
            "top_10_pct_cutoff": top_10_pct_cutoff,
            "gear_baselines": bis_baselines,
        },
        "top_15": {
            "solo_xp": top_15_solo,
            "party_dps_utility": top_15_party,
            "raid_boss_killer": top_15_raid,
        },
        "guild_breakdown": guild_breakdown,
        "outliers": outliers,
        "builds": builds,
    }

    if write_json_path:
        out_json = Path(write_json_path)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(result, indent=2), encoding="utf-8")

    if write_matrix_path:
        md = render_markdown_matrix(result)
        out_md = Path(write_matrix_path)
        out_md.parent.mkdir(parents=True, exist_ok=True)
        out_md.write_text(md, encoding="utf-8")

    return result


def _fmt_table_rows(rows: list[dict[str, Any]], metric_field: str) -> list[str]:
    lines = [
        "| Rank | Build | Race | Gear / Focus | L10 | L20 | L50 | L150 | Composite | Solo / Party / Raid Ranks |",
        "|---:|---|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for idx, b in enumerate(rows, start=1):
        ck = b["checkpoints"]
        r = b["ranks"]
        gear_lbl = b["focus_variant"] if b["zero_gear"] else b["gear_tier"]
        if metric_field == "solo_xp_per_min":
            comp = b["summary"]["solo_xp_score"]
        elif metric_field == "party_dps_utility":
            comp = b["summary"]["party_dps_score"]
        else:
            comp = b["summary"]["raid_boss_score"]
        lines.append(
            f"| {idx} | {b['archetype_label']} | {b['race_name']} | {gear_lbl} "
            f"| {ck['L10'][metric_field]:,.1f} | {ck['L20'][metric_field]:,.1f} "
            f"| {ck['L50'][metric_field]:,.1f} | {ck['L150'][metric_field]:,.1f} "
            f"| {comp:,.1f} | #{r['solo_rank']} / #{r['party_rank']} / #{r['raid_rank']} |"
        )
    return lines


def render_markdown_matrix(result: dict[str, Any]) -> str:
    """Render clean Markdown matrix with zero em or en dashes."""
    meta = result["meta"]
    builds = result["builds"]
    outliers = result["outliers"]
    gear_base = meta["gear_baselines"]

    mist_builds = [b for b in builds if b["archetype_key"] == "mist_mage_zero_gear"]
    dragon_builds = [b for b in builds if b["archetype_key"] == "shapeshifting_dragon"]
    glass_builds = [b for b in builds if b["is_glass_cannon"]]
    bis_casters = [
        b for b in builds
        if b["gear_tier"] == "bis_top_slot" and b["role_family"].startswith("caster")
    ]
    naked_casters = [
        b for b in builds
        if b["gear_tier"] == "naked" and b["role_family"].startswith("caster")
    ]

    avg_dragon_solo = round(sum(b["ranks"]["solo_rank"] for b in dragon_builds) / len(dragon_builds), 1)
    best_dragon_raid = min(b["ranks"]["raid_rank"] for b in dragon_builds)
    avg_glass_party = round(sum(b["ranks"]["party_rank"] for b in glass_builds) / len(glass_builds), 1)
    avg_glass_tank = round(sum(b["ranks"]["solo_tank_rank"] for b in glass_builds) / len(glass_builds), 1)
    avg_bis_sustain = round(sum(b["summary"]["l150_sustain_ratio"] for b in bis_casters) / len(bis_casters), 3)
    avg_naked_sustain = round(sum(b["summary"]["l150_sustain_ratio"] for b in naked_casters) / len(naked_casters), 3)

    lines: list[str] = [
        "# HOLM Build Curve Matrix (304 Distinct Builds)",
        "",
        "Generated by world/build_curve_simulator.py from live HOLM race stats (world/races.py), "
        "Dharan top-slot equipment (world/dharan_equipment.py and world/gear_sets_bis.py), "
        "and caster SP-drain niches (world/caster_niches.py).",
        "",
        "## Calibration Summary",
        "",
        f"- **Total distinct builds simulated**: {meta['total_builds']} ({meta['archetype_count']} archetypes across all {meta['main_guild_count']} main guilds)",
        f"- **Checkpoints**: {', '.join(f'L{c}' for c in meta['checkpoints'])} (L150 includes accelerating >100% skill mastery scaling)",
        f"- **Dharan BiS INT top-slot**: {gear_base['int']['item_count']} slots, +{int(gear_base['int']['sp_regen'])} raw SPR, +{int(gear_base['int']['primary_raw'])} raw INT, +{int(gear_base['int']['ac'])} AC",
        f"- **Dharan BiS WIS top-slot**: {gear_base['wis']['item_count']} slots, +{int(gear_base['wis']['sp_regen'])} raw SPR, +{int(gear_base['wis']['primary_raw'])} raw WIS, +{int(gear_base['wis']['ac'])} AC",
        f"- **Mist Mage zero-gear enforcement**: {len(mist_builds)} builds simulated, max equipped items = {max(b['equipped_item_count'] for b in mist_builds)}",
        f"- **Shapeshifting Dragon split**: avg Solo XP rank #{avg_dragon_solo} / {meta['total_builds']} (0.22x XP rate) vs best Raid Boss-Killer rank #{best_dragon_raid}",
        f"- **Glass Cannon split**: avg Party DPS rank #{avg_glass_party} vs avg Solo Tanking rank #{avg_glass_tank}",
        f"- **BiS vs Naked Caster Sustain (L150)**: BiS avg sustain ratio {avg_bis_sustain:.3f} vs Naked avg sustain ratio {avg_naked_sustain:.3f}",
        "",
        "## Curve 1: Top 15 Solo XP/min Builds",
        "",
        *_fmt_table_rows(result["top_15"]["solo_xp"], "solo_xp_per_min"),
        "",
        "## Curve 2: Top 15 Party DPS & Utility Builds",
        "",
        *_fmt_table_rows(result["top_15"]["party_dps_utility"], "party_dps_utility"),
        "",
        "## Curve 3: Top 15 Raid Boss-Killer Builds (L50+ / 20M XP Tiamat Tier)",
        "",
        *_fmt_table_rows(result["top_15"]["raid_boss_killer"], "raid_boss_score"),
        "",
        "## Per-Guild Role Specialization Breakdown (All 16 Main Guilds)",
        "",
        "| Guild | Builds | Primary Niche | Avg Solo Rank | Avg Party Rank | Avg Raid Rank | Best Solo Rank | Best Party Rank | Best Raid Rank |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|",
    ]

    for gb in result["guild_breakdown"]:
        lines.append(
            f"| {gb['guild']} | {gb['build_count']} | {gb['primary_niche']} "
            f"| #{gb['avg_solo_rank']} | #{gb['avg_party_rank']} | #{gb['avg_raid_rank']} "
            f"| #{gb['best_solo_rank']} | #{gb['best_party_rank']} | #{gb['best_raid_rank']} |"
        )

    lines.extend(
        [
            "",
            f"## Balance Outliers (Top {meta['top_10_pct_cutoff']} / Top 10% Across All 3 Curves)",
            "",
        ]
    )

    if not outliers:
        lines.append(
            "No single build dominates the top 10% of all 3 curves simultaneously. "
            "Role specialization holds across Solo XP, Party DPS/Utility, and Raid Boss-Killing."
        )
    else:
        lines.extend(
            [
                f"Flagged **{len(outliers)}** build(s) ranking in the top {meta['top_10_pct_cutoff']} on all 3 curves:",
                "",
                "| Build | Race | Gear Tier | Solo Rank | Party Rank | Raid Rank | Note |",
                "|---|---|---|---:|---:|---:|---|",
            ]
        )
        for o in outliers:
            lines.append(
                f"| {o['archetype']} | {o['race']} | {o['gear_tier']} "
                f"| #{o['solo_rank']} | #{o['party_rank']} | #{o['raid_rank']} | {o['reason']} |"
            )

    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    summary = run_simulation()
    print(
        f"Simulated {summary['meta']['total_builds']} builds across "
        f"{summary['meta']['archetype_count']} archetypes and "
        f"{summary['meta']['main_guild_count']} main guilds. "
        f"Outliers flagged: {len(summary['outliers'])}."
    )
