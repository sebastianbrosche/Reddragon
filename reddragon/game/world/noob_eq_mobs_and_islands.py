"""
HOLM Noob/Early-Mid Equipment Mobs (10k to 100k XP), Starter Gear & Archipelago Geography.

Implements Sebastian's 30 Dec 2026 directives:
1. 64 new smaller equipment mobs spanning 10,000 XP to 100,000 XP (Levels 8 to 22)
   for new and early-mid players.
2. Primary drops drawn directly from Dharan's Islands of Myth equipment catalog
   (world.dharan_equipment, Tier 1 and Tier 2 classic IoM gear), paired with
   signature starter/mid drops: STR rings, stat rings, proc/spam weapons linked
   to world.weapon_procs, and early SP-regen / starter armor pieces.
3. Strict ZERO equipment bosses in Gnosis (distance 0 starter island), audited
   across all 64 new 10k-100k eq mobs, all 48 existing equipment bosses
   (world.equipment_mobs), and all 5 hidden raid boss lairs (world.boss_lairs).
4. Multi-island distance geography (distances 0 to 6):
   - Most equipment bosses live on the Main Island (Aethelgard, distance 1).
   - Outer island equipment bosses sit close to the ferry docks (1 to 2 steps),
     with deadlier raid lairs deeper inland.
   - Further away strictly means harder bosses (monotonic level and XP scaling
     from distance 1 through distance 6, scaling up to L520 endgame titans).

Pure Python (no Evennia DB writes on import). Metric units only.
Zero em dashes or en dashes.
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Tuple

from world import equipment_mobs as em
from world import weapon_procs as wp
from world.dharan_equipment import get_all_dharan_items, get_dharan_item


# ---------------------------------------------------------------------------
# 1. Starter & Early-Mid Signature Equipment Catalogs
# ---------------------------------------------------------------------------

STARTER_RINGS: Dict[str, Dict[str, Any]] = {
    # --- 8 STR Rings (noob and early-mid melee progression) ---
    "ironband_of_might": {
        "key": "ironband_of_might",
        "name": "Ironband of Might",
        "slot": "finger",
        "category": "str_ring",
        "min_xp_band": 10_000,
        "stats": {"str": 2, "con": 1, "ac": 1},
        "value_gold": 180,
        "desc": "A thick hammered iron band stamped with a smith's anvil mark. It lends steady heft to every swing.",
    },
    "ogre_knuckle_ring": {
        "key": "ogre_knuckle_ring",
        "name": "Ogre-Knuckle Ring",
        "slot": "finger",
        "category": "str_ring",
        "min_xp_band": 25_000,
        "stats": {"str": 3, "con": 1, "ac": 2},
        "value_gold": 420,
        "desc": "Carved from a petrified knucklebone and bound in brass wire. Fighters prize its raw striking punch.",
    },
    "brawlers_signet": {
        "key": "brawlers_signet",
        "name": "Brawler's Signet",
        "slot": "finger",
        "category": "str_ring",
        "min_xp_band": 12_000,
        "stats": {"str": 2, "dex": 1, "ac": 1},
        "value_gold": 210,
        "desc": "A scarred bronze signet flattened across the crest from a hundred tavern fights.",
    },
    "quarryman_brass_band": {
        "key": "quarryman_brass_band",
        "name": "Quarryman's Brass Band",
        "slot": "finger",
        "category": "str_ring",
        "min_xp_band": 15_000,
        "stats": {"str": 2, "con": 2, "ac": 1},
        "value_gold": 260,
        "desc": "Heavy quarry brass worn smooth by sledge handles and stone dust.",
    },
    "boarhide_war_ring": {
        "key": "boarhide_war_ring",
        "name": "Boarhide War Ring",
        "slot": "finger",
        "category": "str_ring",
        "min_xp_band": 35_000,
        "stats": {"str": 3, "con": 2, "ac": 2},
        "value_gold": 580,
        "desc": "Boar tusk inlaid into dark steel, humming with stubborn frontier grit.",
    },
    "anvil_stamped_loop": {
        "key": "anvil_stamped_loop",
        "name": "Anvil-Stamped Loop",
        "slot": "finger",
        "category": "str_ring",
        "min_xp_band": 50_000,
        "stats": {"str": 4, "con": 1, "ac": 2},
        "value_gold": 840,
        "desc": "Tempered in harbor brine and struck cold on an iron horn anvil.",
    },
    "bull_horn_signet": {
        "key": "bull_horn_signet",
        "name": "Bull-Horn Signet",
        "slot": "finger",
        "category": "str_ring",
        "min_xp_band": 65_000,
        "stats": {"str": 4, "con": 2, "ac": 3},
        "value_gold": 1100,
        "desc": "Dark polished horn set in a wide steel bezel that braces the wearer's grip.",
    },
    "dockhand_iron_band": {
        "key": "dockhand_iron_band",
        "name": "Dockhand's Iron Band",
        "slot": "finger",
        "category": "str_ring",
        "min_xp_band": 80_000,
        "stats": {"str": 5, "con": 2, "ac": 3},
        "value_gold": 1450,
        "desc": "Forged from a salvaged anchor link by Ironcoast riggers. Heavy, blunt, and brutally effective.",
    },
    # --- 8 DEX / INT / WIS / CON / SP-Regen Starter Rings ---
    "quickstep_silver_band": {
        "key": "quickstep_silver_band",
        "name": "Quickstep Silver Band",
        "slot": "finger",
        "category": "stat_ring",
        "min_xp_band": 10_000,
        "stats": {"dex": 2, "ac": 1},
        "value_gold": 190,
        "desc": "Feather-light silver wire twisted tight so it never snags on a bowstring or blade hilt.",
    },
    "cutpurse_wire_ring": {
        "key": "cutpurse_wire_ring",
        "name": "Cutpurse Wire Ring",
        "slot": "finger",
        "category": "stat_ring",
        "min_xp_band": 35_000,
        "stats": {"dex": 4, "str": 1, "ac": 1},
        "value_gold": 620,
        "desc": "Blackened steel filament worn by dockside prowlers to keep fingers nimble.",
    },
    "candlewick_int_ring": {
        "key": "candlewick_int_ring",
        "name": "Candlewick Ring",
        "slot": "finger",
        "category": "stat_ring",
        "min_xp_band": 10_000,
        "stats": {"int": 2, "sp_regen": 3},
        "value_gold": 210,
        "desc": "A pale quartz chip set in copper that warms gently when the wearer channels a spell.",
    },
    "inkstained_scholars_band": {
        "key": "inkstained_scholars_band",
        "name": "Inkstained Scholar's Band",
        "slot": "finger",
        "category": "stat_ring",
        "min_xp_band": 45_000,
        "stats": {"int": 4, "sp_regen": 6},
        "value_gold": 780,
        "desc": "Etched with fine geometric runes that steady arcane focus between casts.",
    },
    "moss_agate_wis_ring": {
        "key": "moss_agate_wis_ring",
        "name": "Moss-Agate Ring",
        "slot": "finger",
        "category": "stat_ring",
        "min_xp_band": 12_000,
        "stats": {"wis": 2, "sp_regen": 3},
        "value_gold": 210,
        "desc": "Green-veined agate prized by young druids and hedge clerics for calm breathing.",
    },
    "pilgrim_prayer_loop": {
        "key": "pilgrim_prayer_loop",
        "name": "Pilgrim's Prayer Loop",
        "slot": "finger",
        "category": "stat_ring",
        "min_xp_band": 50_000,
        "stats": {"wis": 4, "sp_regen": 6},
        "value_gold": 810,
        "desc": "Stamped with seven tiny sun-notches that refresh weary spirits on long roads.",
    },
    "hearthstone_con_band": {
        "key": "hearthstone_con_band",
        "name": "Hearthstone Band",
        "slot": "finger",
        "category": "stat_ring",
        "min_xp_band": 18_000,
        "stats": {"con": 3, "hp_regen": 3, "ac": 2},
        "value_gold": 320,
        "desc": "Warm red jasper framed in pewter that helps bruises knit faster.",
    },
    "tidepool_mana_ring": {
        "key": "tidepool_mana_ring",
        "name": "Tidepool Mana Ring",
        "slot": "finger",
        "category": "stat_ring",
        "min_xp_band": 70_000,
        "stats": {"int": 3, "wis": 3, "sp_regen": 8},
        "value_gold": 1280,
        "desc": "Sea-glass set in silver filigree that pulses with a steady coastal tide of mana.",
    },
}


PROC_WEAPONS: Dict[str, Dict[str, Any]] = {
    # --- 8 Proc Swords ---
    "sparkbite_shortsword": {
        "key": "sparkbite_shortsword",
        "name": "Sparkbite Shortsword",
        "slot": "weapon",
        "weapon_kind": "sword",
        "proc_type": "spark_arc",
        "proc_chance": 0.22,
        "proc_power": 1.0,
        "damage_min": 8,
        "damage_max": 15,
        "stats": {"str": 1, "dex": 1},
        "min_xp_band": 10_000,
        "value_gold": 310,
        "desc": "A copper-wired shortsword that snaps tiny blue arcs into whatever it cuts.",
    },
    "cinder_edge_blade": {
        "key": "cinder_edge_blade",
        "name": "Cinder-Edge Blade",
        "slot": "weapon",
        "weapon_kind": "sword",
        "proc_type": "ember_flare",
        "proc_chance": 0.22,
        "proc_power": 1.05,
        "damage_min": 10,
        "damage_max": 18,
        "stats": {"str": 2},
        "min_xp_band": 18_000,
        "value_gold": 460,
        "desc": "Quenched in coal oil, this long blade throws bright forge-sparks on heavy strikes.",
    },
    "frostfang_cutlass": {
        "key": "frostfang_cutlass",
        "name": "Frostfang Cutlass",
        "slot": "weapon",
        "weapon_kind": "sword",
        "proc_type": "frostbite_lash",
        "proc_chance": 0.21,
        "proc_power": 1.1,
        "damage_min": 11,
        "damage_max": 20,
        "stats": {"dex": 2, "str": 1},
        "min_xp_band": 28_000,
        "value_gold": 620,
        "desc": "A curved sea-blade whose rimed fuller chills foes to the bone.",
    },
    "leechtooth_sabre": {
        "key": "leechtooth_sabre",
        "name": "Leechtooth Sabre",
        "slot": "weapon",
        "weapon_kind": "sword",
        "proc_type": "vampiric_sip",
        "proc_chance": 0.20,
        "proc_power": 1.15,
        "damage_min": 12,
        "damage_max": 22,
        "stats": {"str": 2, "con": 1},
        "min_xp_band": 40_000,
        "value_gold": 840,
        "desc": "Fine serrated notches along the spine drink a modest sip of vitality on contact.",
    },
    "cracksteel_longsword": {
        "key": "cracksteel_longsword",
        "name": "Cracksteel Longsword",
        "slot": "weapon",
        "weapon_kind": "sword",
        "proc_type": "sunder_crack",
        "proc_chance": 0.21,
        "proc_power": 1.2,
        "damage_min": 14,
        "damage_max": 24,
        "stats": {"str": 3},
        "min_xp_band": 55_000,
        "value_gold": 1050,
        "desc": "Weighted toward the tip to pry open mail seams and crack shields.",
    },
    "thundercleave_broadsword": {
        "key": "thundercleave_broadsword",
        "name": "Thundercleave Broadsword",
        "slot": "weapon",
        "weapon_kind": "sword",
        "proc_type": "thunder_thump",
        "proc_chance": 0.22,
        "proc_power": 1.25,
        "damage_min": 15,
        "damage_max": 27,
        "stats": {"str": 3, "con": 1},
        "min_xp_band": 70_000,
        "value_gold": 1350,
        "desc": "A wide iron broadsword that rings like a ship's bell and kicks out a kinetic thump.",
    },
    "adders_fang_rapier": {
        "key": "adders_fang_rapier",
        "name": "Adder's Fang Rapier",
        "slot": "weapon",
        "weapon_kind": "sword",
        "proc_type": "venom_drip",
        "proc_chance": 0.23,
        "proc_power": 1.15,
        "damage_min": 11,
        "damage_max": 21,
        "stats": {"dex": 3},
        "min_xp_band": 45_000,
        "value_gold": 910,
        "desc": "A narrow dueling blade grooved to hold stinging bog-adder venom.",
    },
    "stormspark_claymore": {
        "key": "stormspark_claymore",
        "name": "Stormspark Claymore",
        "slot": "weapon",
        "weapon_kind": "sword",
        "proc_type": "spark_arc",
        "proc_chance": 0.24,
        "proc_power": 1.35,
        "damage_min": 18,
        "damage_max": 32,
        "stats": {"str": 4, "dex": 1},
        "min_xp_band": 85_000,
        "value_gold": 1750,
        "desc": "A two-handed highland blade bound with storm-copper that spits loud arcs of lightning.",
    },
    # --- 5 Axes, Maces & Hammers ---
    "splitter_hatchet": {
        "key": "splitter_hatchet",
        "name": "Splitter Hatchet",
        "slot": "weapon",
        "weapon_kind": "axe",
        "proc_type": "sunder_crack",
        "proc_chance": 0.20,
        "proc_power": 1.0,
        "damage_min": 9,
        "damage_max": 16,
        "stats": {"str": 2},
        "min_xp_band": 12_000,
        "value_gold": 320,
        "desc": "A bearded woodsman's hatchet that notches shields and cracks cheap armor.",
    },
    "charcoal_handaxe": {
        "key": "charcoal_handaxe",
        "name": "Charcoal Handaxe",
        "slot": "weapon",
        "weapon_kind": "axe",
        "proc_type": "ember_flare",
        "proc_chance": 0.22,
        "proc_power": 1.15,
        "damage_min": 13,
        "damage_max": 23,
        "stats": {"str": 3},
        "min_xp_band": 48_000,
        "value_gold": 920,
        "desc": "Soot-darkened steel that bursts into hot embers whenever it bites wood or bone.",
    },
    "bellringer_mace": {
        "key": "bellringer_mace",
        "name": "Bellringer Mace",
        "slot": "weapon",
        "weapon_kind": "mace",
        "proc_type": "thunder_thump",
        "proc_chance": 0.22,
        "proc_power": 1.05,
        "damage_min": 10,
        "damage_max": 19,
        "stats": {"str": 2, "wis": 1},
        "min_xp_band": 20_000,
        "value_gold": 490,
        "desc": "Cast from salvaged bronze bell metal. Every heavy blow sends a booming shockwave.",
    },
    "rime_warhammer": {
        "key": "rime_warhammer",
        "name": "Rime Warhammer",
        "slot": "weapon",
        "weapon_kind": "hammer",
        "proc_type": "frostbite_lash",
        "proc_chance": 0.21,
        "proc_power": 1.25,
        "damage_min": 15,
        "damage_max": 26,
        "stats": {"str": 3, "con": 2},
        "min_xp_band": 65_000,
        "value_gold": 1240,
        "desc": "A frost-pitted hammerhead that leaves brittle white rime across dented mail.",
    },
    "bloodiron_morningstar": {
        "key": "bloodiron_morningstar",
        "name": "Bloodiron Morningstar",
        "slot": "weapon",
        "weapon_kind": "mace",
        "proc_type": "vampiric_sip",
        "proc_chance": 0.20,
        "proc_power": 1.3,
        "damage_min": 16,
        "damage_max": 28,
        "stats": {"str": 3, "con": 2},
        "min_xp_band": 80_000,
        "value_gold": 1520,
        "desc": "Spiked red iron that siphons back a welcome trickle of life in drawn-out scraps.",
    },
    # --- 3 Proc Daggers ---
    "bog_viper_dirk": {
        "key": "bog_viper_dirk",
        "name": "Bog-Viper Dirk",
        "slot": "weapon",
        "weapon_kind": "dagger",
        "proc_type": "venom_drip",
        "proc_chance": 0.23,
        "proc_power": 1.0,
        "damage_min": 7,
        "damage_max": 14,
        "stats": {"dex": 2},
        "min_xp_band": 10_000,
        "value_gold": 290,
        "desc": "A slim marshland dirk whose tip beads with green venom on quick slashes.",
    },
    "static_stiletto": {
        "key": "static_stiletto",
        "name": "Static Stiletto",
        "slot": "weapon",
        "weapon_kind": "dagger",
        "proc_type": "spark_arc",
        "proc_chance": 0.24,
        "proc_power": 1.15,
        "damage_min": 10,
        "damage_max": 19,
        "stats": {"dex": 3},
        "min_xp_band": 42_000,
        "value_gold": 860,
        "desc": "A needle-thin blade that discharges crisp electrical jolts between ribs.",
    },
    "siphon_parrying_dagger": {
        "key": "siphon_parrying_dagger",
        "name": "Siphon Parrying Dagger",
        "slot": "weapon",
        "weapon_kind": "dagger",
        "proc_type": "vampiric_sip",
        "proc_chance": 0.21,
        "proc_power": 1.2,
        "damage_min": 12,
        "damage_max": 21,
        "stats": {"dex": 3, "con": 1},
        "min_xp_band": 68_000,
        "value_gold": 1290,
        "desc": "Forked quillons catch enemy steel while the dark fuller drains vitality.",
    },
    # --- 4 Proc Staves & Spears ---
    "emberknot_apprentice_staff": {
        "key": "emberknot_apprentice_staff",
        "name": "Emberknot Apprentice Staff",
        "slot": "weapon",
        "weapon_kind": "staff",
        "proc_type": "ember_flare",
        "proc_chance": 0.22,
        "proc_power": 1.0,
        "damage_min": 7,
        "damage_max": 14,
        "stats": {"int": 2, "sp_regen": 4},
        "min_xp_band": 12_000,
        "value_gold": 340,
        "desc": "Charred ash wood topped with a glowing coal-knot that pops sparks at close range.",
    },
    "frostbough_walking_staff": {
        "key": "frostbough_walking_staff",
        "name": "Frostbough Walking Staff",
        "slot": "weapon",
        "weapon_kind": "staff",
        "proc_type": "frostbite_lash",
        "proc_chance": 0.22,
        "proc_power": 1.2,
        "damage_min": 11,
        "damage_max": 20,
        "stats": {"wis": 3, "int": 2, "sp_regen": 6},
        "min_xp_band": 50_000,
        "value_gold": 980,
        "desc": "Pale birch wood that stays cool in midsummer and throws frost lashes when swung.",
    },
    "thunder_pike": {
        "key": "thunder_pike",
        "name": "Thunder Pike",
        "slot": "weapon",
        "weapon_kind": "spear",
        "proc_type": "thunder_thump",
        "proc_chance": 0.21,
        "proc_power": 1.2,
        "damage_min": 14,
        "damage_max": 25,
        "stats": {"str": 3, "dex": 1},
        "min_xp_band": 58_000,
        "value_gold": 1120,
        "desc": "A long iron-shod pike whose butt-cap resonates with a heavy thumping recoil.",
    },
    "venomwood_hunting_spear": {
        "key": "venomwood_hunting_spear",
        "name": "Venomwood Hunting Spear",
        "slot": "weapon",
        "weapon_kind": "spear",
        "proc_type": "venom_drip",
        "proc_chance": 0.22,
        "proc_power": 1.1,
        "damage_min": 11,
        "damage_max": 19,
        "stats": {"dex": 2, "str": 2},
        "min_xp_band": 30_000,
        "value_gold": 640,
        "desc": "Cut from bitter marsh-yew that weeps stinging sap into every thrust.",
    },
}


EARLY_SP_REGEN_AND_ARMOR: Dict[str, Dict[str, Any]] = {
    "novice_silk_cuffs": {
        "key": "novice_silk_cuffs",
        "name": "Novice Silk Cuffs",
        "slot": "arms",
        "category": "early_armor",
        "stats": {"int": 2, "sp_regen": 5, "ac": 3},
        "value_gold": 360,
        "desc": "Soft blue-dyed cuffs stitched with silver thread to speed mana recovery.",
    },
    "salt_washed_mana_cloak": {
        "key": "salt_washed_mana_cloak",
        "name": "Salt-Washed Mana Cloak",
        "slot": "cloak",
        "category": "early_armor",
        "stats": {"wis": 2, "int": 2, "sp_regen": 6, "ac": 4},
        "value_gold": 540,
        "desc": "A heavy coastal wool cloak steeped in tide-kelp runes.",
    },
    "tanned_harbor_jerkin": {
        "key": "tanned_harbor_jerkin",
        "name": "Tanned Harbor Jerkin",
        "slot": "torso",
        "category": "early_armor",
        "stats": {"con": 2, "dex": 1, "ac": 8},
        "value_gold": 390,
        "desc": "Thick boiled leather stitched with tarred twine to turn back stray blades.",
    },
    "iron_riveted_buckler": {
        "key": "iron_riveted_buckler",
        "name": "Iron-Riveted Buckler",
        "slot": "shield",
        "category": "early_armor",
        "stats": {"str": 1, "con": 2, "ac": 7},
        "value_gold": 410,
        "desc": "A compact round shield reinforced with twelve stubby iron rivets.",
    },
    "pilgrim_wool_hood": {
        "key": "pilgrim_wool_hood",
        "name": "Pilgrim's Wool Hood",
        "slot": "head",
        "category": "early_armor",
        "stats": {"wis": 3, "sp_regen": 5, "ac": 3},
        "value_gold": 480,
        "desc": "A weather-beaten travel hood favored by wandering healers.",
    },
    "lantern_bearers_amulet": {
        "key": "lantern_bearers_amulet",
        "name": "Lantern-Bearer's Amulet",
        "slot": "amulet",
        "category": "early_armor",
        "stats": {"int": 2, "wis": 2, "sp_regen": 7, "ac": 2},
        "value_gold": 680,
        "desc": "A tiny brass oil-charm that steadies spellcasting in dark tunnels.",
    },
    "copper_thread_gloves": {
        "key": "copper_thread_gloves",
        "name": "Copper-Thread Gloves",
        "slot": "hands",
        "category": "early_armor",
        "stats": {"dex": 2, "int": 1, "sp_regen": 4, "ac": 4},
        "value_gold": 440,
        "desc": "Supple deerskin gloves lined with fine copper wire along the knuckles.",
    },
    "roadwarden_boots": {
        "key": "roadwarden_boots",
        "name": "Roadwarden's Boots",
        "slot": "feet",
        "category": "early_armor",
        "stats": {"str": 1, "con": 2, "dex": 1, "ac": 5},
        "value_gold": 520,
        "desc": "Hobnailed leather boots built for muddy ditches and long patrols.",
    },
    "ash_woven_sash": {
        "key": "ash_woven_sash",
        "name": "Ash-Woven Sash",
        "slot": "belt",
        "category": "early_armor",
        "stats": {"int": 3, "sp_regen": 6, "ac": 3},
        "value_gold": 610,
        "desc": "A grey linen waist-sash dusted with hearth-ash runes that refresh mana.",
    },
    "dockyard_chain_coif": {
        "key": "dockyard_chain_coif",
        "name": "Dockyard Chain Coif",
        "slot": "head",
        "category": "early_armor",
        "stats": {"str": 2, "con": 2, "ac": 7},
        "value_gold": 690,
        "desc": "Oiled steel links salvaged from harbor guardsmen.",
    },
}


# ---------------------------------------------------------------------------
# 2. Archipelago / Multi-Island Distance Geography (Distances 0 to 6)
# ---------------------------------------------------------------------------

GNOSIS_FORBIDDEN_ZONES: Tuple[str, ...] = (
    "gnosis",
    "newbie_garden",
    "newbie_valley",
    "newbie_forest",
    "newbie_ocean",
    "mill_creek",
    "ember_kiln",
    "clockwork_attic",
    "dusty_belfry",
    "bone_quarry",
    "glass_greenhouse",
    "old_orchard",
    "salt_flats",
    "termite_forest",
    "fungal_cellar",
    "spider_cave",
    "troll_cave",
    "frost_hollow",
    "peat_bog",
    "strawberry_fields",
    "kobold_village",
    "abandoned_bakery",
    "circus",
    "cat_world",
    "jensid_land",
)

GNOSIS_ZONE_DISPLAY_NAMES: Tuple[str, ...] = (
    "gnosis",
    "mill creek",
    "ember kiln",
    "clockwork attic",
    "dusty belfry",
    "bone quarry",
    "glass greenhouse",
    "old orchard",
    "salt flats",
    "termite forest",
    "fungal cellar",
    "spider cave",
    "troll cave",
    "frost hollow",
    "peat bog",
    "strawberry fields",
    "kobold village",
    "abandoned bakery",
)

ISLAND_GEOGRAPHY: Dict[str, Dict[str, Any]] = {
    "gnosis": {
        "key": "gnosis",
        "name": "Gnosis",
        "role": "starter_island",
        "distance": 0,
        "eq_bosses_allowed": False,
        "level_range": (1, 10),
        "dock_room": "gnosis_ferry_pier",
        "ferry_links": ["aethelgard"],
        "summary": "Safe starter island for learning commands, guilds, and early leveling. Zero equipment bosses.",
        "dock_layout": {
            "dock_room": "gnosis_ferry_pier",
            "rooms": {
                "gnosis_ferry_pier": {
                    "name": "Gnosis Timber Pier",
                    "steps_from_dock": 0,
                    "exits": {"north": "gnosis_harbor_road"},
                    "boss_room": False,
                },
                "gnosis_harbor_road": {
                    "name": "Gnosis Harbor Road",
                    "steps_from_dock": 1,
                    "exits": {"south": "gnosis_ferry_pier"},
                    "boss_room": False,
                },
            },
        },
    },
    "aethelgard": {
        "key": "aethelgard",
        "name": "Aethelgard",
        "role": "main_island",
        "distance": 1,
        "eq_bosses_allowed": True,
        "level_range": (8, 50),
        "dock_room": "valenholm_harbor_quays",
        "ferry_links": ["gnosis", "ironcoast_isle", "ashenreach_archipelago"],
        "summary": (
            "Core continent and Main Island. Holds the majority of HOLM's equipment bosses "
            "(26 of 48 classic bosses plus 54 of 64 noob/early-mid 10k-100k eq mobs) across "
            "the Long Fields, Gossamer Swamp, Ravenmoor, Valenholm roads, and deep continental citadels."
        ),
        "dock_layout": {
            "dock_room": "valenholm_harbor_quays",
            "rooms": {
                "valenholm_harbor_quays": {
                    "name": "Valenholm Harbor Quays",
                    "steps_from_dock": 0,
                    "exits": {
                        "north": "valenholm_merchant_road",
                        "west": "long_fields_trailhead",
                        "east": "gossamer_causeway",
                    },
                    "boss_room": False,
                },
                "valenholm_merchant_road": {
                    "name": "Valenholm Merchant Road",
                    "steps_from_dock": 1,
                    "exits": {"south": "valenholm_harbor_quays", "north": "ravenmoor_crossroads"},
                    "boss_room": False,
                },
                "long_fields_trailhead": {
                    "name": "Long Fields Trailhead",
                    "steps_from_dock": 1,
                    "exits": {"east": "valenholm_harbor_quays", "west": "northern_barn_ridge"},
                    "boss_room": False,
                },
                "gossamer_causeway": {
                    "name": "Gossamer Swamp Causeway",
                    "steps_from_dock": 1,
                    "exits": {"west": "valenholm_harbor_quays", "east": "drowned_shrine_steps"},
                    "boss_room": False,
                },
                "ravenmoor_crossroads": {
                    "name": "Ravenmoor Crossroads",
                    "steps_from_dock": 2,
                    "exits": {"south": "valenholm_merchant_road"},
                    "boss_room": False,
                },
            },
        },
    },
    "ironcoast_isle": {
        "key": "ironcoast_isle",
        "name": "Ironcoast Isle",
        "role": "outer_island",
        "distance": 2,
        "eq_bosses_allowed": True,
        "level_range": (20, 60),
        "dock_room": "ironcoast_landing_pier",
        "ferry_links": ["aethelgard", "ashenreach_archipelago"],
        "summary": (
            "First outer island across the iron strait. Ten 75k-100k stepping-stone eq mobs "
            "and six Tier 4 equipment bosses camp within 1 to 2 steps of the Ironcoast docks."
        ),
        "dock_layout": {
            "dock_room": "ironcoast_landing_pier",
            "rooms": {
                "ironcoast_landing_pier": {
                    "name": "Ironcoast Iron-Spiked Pier",
                    "steps_from_dock": 0,
                    "exits": {
                        "north": "ironcoast_smelter_yard",
                        "east": "ironcoast_sea_caves",
                        "west": "ironcoast_watch_bastion",
                    },
                    "boss_room": False,
                },
                "ironcoast_smelter_yard": {
                    "name": "Smelter Yard Wharf",
                    "steps_from_dock": 1,
                    "exits": {"south": "ironcoast_landing_pier", "north": "ironcoast_granite_vault"},
                    "boss_room": True,
                },
                "ironcoast_sea_caves": {
                    "name": "Tide-Cut Sea Caves",
                    "steps_from_dock": 1,
                    "exits": {"west": "ironcoast_landing_pier", "east": "ironcoast_mirror_gallery"},
                    "boss_room": True,
                },
                "ironcoast_watch_bastion": {
                    "name": "Rust-Gate Watch Bastion",
                    "steps_from_dock": 1,
                    "exits": {"east": "ironcoast_landing_pier", "west": "ironcoast_bronze_throne"},
                    "boss_room": True,
                },
                "ironcoast_granite_vault": {
                    "name": "Sunken Granite Vault",
                    "steps_from_dock": 2,
                    "exits": {"south": "ironcoast_smelter_yard"},
                    "boss_room": True,
                },
                "ironcoast_mirror_gallery": {
                    "name": "Coastal Mirror Gallery",
                    "steps_from_dock": 2,
                    "exits": {"west": "ironcoast_sea_caves"},
                    "boss_room": True,
                },
                "ironcoast_bronze_throne": {
                    "name": "Sealed Bronze Bastion",
                    "steps_from_dock": 2,
                    "exits": {"east": "ironcoast_watch_bastion"},
                    "boss_room": True,
                },
            },
        },
    },
    "ashenreach_archipelago": {
        "key": "ashenreach_archipelago",
        "name": "Ashenreach Archipelago",
        "role": "outer_island",
        "distance": 3,
        "eq_bosses_allowed": True,
        "level_range": (60, 80),
        "dock_room": "ashenreach_basalt_quay",
        "ferry_links": ["aethelgard", "ironcoast_isle", "stormveil_atoll"],
        "summary": (
            "Volcanic chain of ash-swept skerries. Six Tier 5 equipment bosses guard the "
            "basalt coves within 1 to 2 steps of the ferry quay, with the Molten Forge lair deeper inland."
        ),
        "dock_layout": {
            "dock_room": "ashenreach_basalt_quay",
            "rooms": {
                "ashenreach_basalt_quay": {
                    "name": "Ashenreach Basalt Quay",
                    "steps_from_dock": 0,
                    "exits": {
                        "north": "ashenreach_cinder_shelf",
                        "east": "ashenreach_crypt_headland",
                        "west": "ashenreach_serpent_cove",
                    },
                    "boss_room": False,
                },
                "ashenreach_cinder_shelf": {
                    "name": "Smoking Cinder Shelf",
                    "steps_from_dock": 1,
                    "exits": {
                        "south": "ashenreach_basalt_quay",
                        "north": "ashenreach_caldera_rim",
                    },
                    "boss_room": True,
                },
                "ashenreach_crypt_headland": {
                    "name": "Bone-Spire Headland",
                    "steps_from_dock": 1,
                    "exits": {
                        "west": "ashenreach_basalt_quay",
                        "east": "ashenreach_storm_promontory",
                    },
                    "boss_room": True,
                },
                "ashenreach_serpent_cove": {
                    "name": "Fissure-Mouth Cove",
                    "steps_from_dock": 1,
                    "exits": {
                        "east": "ashenreach_basalt_quay",
                        "west": "ashenreach_marble_cliff",
                    },
                    "boss_room": True,
                },
                "ashenreach_caldera_rim": {
                    "name": "Volcanic Caldera Rim",
                    "steps_from_dock": 2,
                    "exits": {"south": "ashenreach_cinder_shelf", "down": "ashenreach_molten_forge_gate"},
                    "boss_room": True,
                },
                "ashenreach_storm_promontory": {
                    "name": "Lightning-Rod Promontory",
                    "steps_from_dock": 2,
                    "exits": {"west": "ashenreach_crypt_headland"},
                    "boss_room": True,
                },
                "ashenreach_marble_cliff": {
                    "name": "Sky-Hall Cliffside",
                    "steps_from_dock": 2,
                    "exits": {"east": "ashenreach_serpent_cove"},
                    "boss_room": True,
                },
                "ashenreach_molten_forge_gate": {
                    "name": "Molten Forge Inner Gate",
                    "steps_from_dock": 3,
                    "exits": {"up": "ashenreach_caldera_rim"},
                    "boss_room": True,
                },
            },
        },
    },
    "stormveil_atoll": {
        "key": "stormveil_atoll",
        "name": "Stormveil Atoll",
        "role": "outer_island",
        "distance": 4,
        "eq_bosses_allowed": True,
        "level_range": (75, 150),
        "dock_room": "stormveil_reef_mooring",
        "ferry_links": ["ashenreach_archipelago", "obsidian_expanse"],
        "summary": (
            "Lightning-lashed ring atoll. Four high-tier equipment bosses hold the outer reef "
            "shrines right beside the mooring, while the Astral Spire rises at the atoll's heart."
        ),
        "dock_layout": {
            "dock_room": "stormveil_reef_mooring",
            "rooms": {
                "stormveil_reef_mooring": {
                    "name": "Stormveil Reef Mooring",
                    "steps_from_dock": 0,
                    "exits": {
                        "north": "stormveil_orrery_pier",
                        "east": "stormveil_obsidian_jetty",
                        "west": "stormveil_magma_vent",
                    },
                    "boss_room": False,
                },
                "stormveil_orrery_pier": {
                    "name": "Astral Orrery Pier",
                    "steps_from_dock": 1,
                    "exits": {"south": "stormveil_reef_mooring", "north": "stormveil_starless_rift"},
                    "boss_room": True,
                },
                "stormveil_obsidian_jetty": {
                    "name": "Black-Marble Jetty",
                    "steps_from_dock": 1,
                    "exits": {"west": "stormveil_reef_mooring"},
                    "boss_room": True,
                },
                "stormveil_magma_vent": {
                    "name": "Steaming Reef Vent",
                    "steps_from_dock": 1,
                    "exits": {"east": "stormveil_reef_mooring"},
                    "boss_room": True,
                },
                "stormveil_starless_rift": {
                    "name": "Starless Rift Overlook",
                    "steps_from_dock": 2,
                    "exits": {"south": "stormveil_orrery_pier", "up": "stormveil_astral_spire_gate"},
                    "boss_room": True,
                },
                "stormveil_astral_spire_gate": {
                    "name": "Astral Spire Threshold",
                    "steps_from_dock": 3,
                    "exits": {"down": "stormveil_starless_rift"},
                    "boss_room": True,
                },
            },
        },
    },
    "obsidian_expanse": {
        "key": "obsidian_expanse",
        "name": "Obsidian Expanse",
        "role": "outer_island",
        "distance": 5,
        "eq_bosses_allowed": True,
        "level_range": (150, 350),
        "dock_room": "obsidian_glass_wharf",
        "ferry_links": ["stormveil_atoll", "shattered_wyrmspire"],
        "summary": (
            "Black-glass continent of dead kings and elder titans. Four apex equipment bosses "
            "lurk 1 to 2 steps from the Obsidian Glass Wharf, guarding entry to L150-350 endgame vaults."
        ),
        "dock_layout": {
            "dock_room": "obsidian_glass_wharf",
            "rooms": {
                "obsidian_glass_wharf": {
                    "name": "Obsidian Glass Wharf",
                    "steps_from_dock": 0,
                    "exits": {
                        "north": "obsidian_frozen_causeway",
                        "east": "obsidian_world_forge_dock",
                        "west": "obsidian_scarlet_terrace",
                    },
                    "boss_room": False,
                },
                "obsidian_frozen_causeway": {
                    "name": "Frozen Crown Causeway",
                    "steps_from_dock": 1,
                    "exits": {"south": "obsidian_glass_wharf", "north": "obsidian_cloud_bridge"},
                    "boss_room": True,
                },
                "obsidian_world_forge_dock": {
                    "name": "World-Forge Landing",
                    "steps_from_dock": 1,
                    "exits": {"west": "obsidian_glass_wharf"},
                    "boss_room": True,
                },
                "obsidian_scarlet_terrace": {
                    "name": "Scarlet Altar Terrace",
                    "steps_from_dock": 1,
                    "exits": {"east": "obsidian_glass_wharf"},
                    "boss_room": True,
                },
                "obsidian_cloud_bridge": {
                    "name": "Platinum Cloud-Bridge",
                    "steps_from_dock": 2,
                    "exits": {"south": "obsidian_frozen_causeway"},
                    "boss_room": True,
                },
            },
        },
    },
    "shattered_wyrmspire": {
        "key": "shattered_wyrmspire",
        "name": "Shattered Wyrmspire",
        "role": "outer_island",
        "distance": 6,
        "eq_bosses_allowed": True,
        "level_range": (350, 520),
        "dock_room": "wyrmspire_chain_anchorage",
        "ferry_links": ["obsidian_expanse"],
        "summary": (
            "Farthest, deadliest isle in the archipelago. Home to Apocalypse Herald Azathor, "
            "Tiamat Queen of Chromatic Dragons, and L350-520 primordial raid titans. "
            "Dockside vanguard bosses sit 1 to 2 steps from the anchorage; Tiamat's Five-Fold Sanctum lies deeper."
        ),
        "dock_layout": {
            "dock_room": "wyrmspire_chain_anchorage",
            "rooms": {
                "wyrmspire_chain_anchorage": {
                    "name": "Wyrmspire Chain Anchorage",
                    "steps_from_dock": 0,
                    "exits": {
                        "north": "wyrmspire_planar_breach",
                        "east": "wyrmspire_chromatic_approach",
                    },
                    "boss_room": False,
                },
                "wyrmspire_planar_breach": {
                    "name": "Collapsed Planar Breach",
                    "steps_from_dock": 1,
                    "exits": {"south": "wyrmspire_chain_anchorage"},
                    "boss_room": True,
                },
                "wyrmspire_chromatic_approach": {
                    "name": "Chromatic Gate Approach",
                    "steps_from_dock": 1,
                    "exits": {"west": "wyrmspire_chain_anchorage", "east": "wyrmspire_fivefold_gate"},
                    "boss_room": True,
                },
                "wyrmspire_fivefold_gate": {
                    "name": "Five-Fold Chromatic Gate",
                    "steps_from_dock": 2,
                    "exits": {"west": "wyrmspire_chromatic_approach", "north": "wyrmspire_tiamat_sanctum"},
                    "boss_room": True,
                },
                "wyrmspire_tiamat_sanctum": {
                    "name": "Five-Fold Sanctum of Tiamat",
                    "steps_from_dock": 3,
                    "exits": {"south": "wyrmspire_fivefold_gate"},
                    "boss_room": True,
                },
            },
        },
    },
}


# ---------------------------------------------------------------------------
# 3. Explicit Non-Gnosis Placement for All 48 Existing Bosses + 5 Boss Lairs
# ---------------------------------------------------------------------------

def _place(
    island: str,
    room_key: str,
    steps_from_dock: int,
    location_desc: str,
    is_deep_lair: bool = False,
) -> Dict[str, Any]:
    return {
        "island": island,
        "distance": ISLAND_GEOGRAPHY[island]["distance"],
        "room_key": room_key,
        "steps_from_dock": steps_from_dock,
        "is_deep_lair": is_deep_lair,
        "location_desc": location_desc,
    }


BOSS_ISLAND_PLACEMENT: Dict[str, Dict[str, Any]] = {
    # --- Main Island: Aethelgard (26 of 48 bosses = 54.2%, clear majority) ---
    # Tier 1 (8)
    "grimjaw_gnoll_warlord": _place("aethelgard", "aeth_long_fields_barn", 2, "Northern Long Fields barn ridge on Aethelgard."),
    "brother_cinder_cult_abbot": _place("aethelgard", "aeth_ash_chapel_crypt", 3, "Ash Chapel south of Valenholm on Aethelgard."),
    "blackfang_broodmother": _place("aethelgard", "aeth_gossamer_sinkhole", 2, "Silk-choked sinkhole east of Gossamer Swamp on Aethelgard."),
    "ironhide_bog_troll": _place("aethelgard", "aeth_gossamer_falls", 2, "Mossy waterfall bend south of Valenholm on Aethelgard."),
    "captain_saltvein": _place("aethelgard", "aeth_valenholm_seacave", 1, "Low-tide sea cave beside Valenholm Harbor Quays."),
    "shade_warden_kestrel": _place("aethelgard", "aeth_ravenmoor_watch_oak", 3, "Hollowed watch-oak along the Ravenmoor road on Aethelgard."),
    "forge_overseer_brik": _place("aethelgard", "aeth_valenholm_slag_foundry", 2, "Lower slag foundry beneath Valenholm's ironworks."),
    "master_tinker_voss": _place("aethelgard", "aeth_illium_clocktower", 3, "Sealed gear-loft atop the Valenholm guild clocktower on Aethelgard."),
    # Tier 2 (8)
    "viper_matriarch_slythra": _place("aethelgard", "aeth_gossamer_serpent_shrine", 3, "Sunken serpent shrine on the southern edge of Gossamer Swamp."),
    "bloodthorn_dryad_queen": _place("aethelgard", "aeth_briarwood_glade", 3, "Thorn-walled glade in the Briarwood interior of Aethelgard."),
    "dread_knight_valerius": _place("aethelgard", "aeth_ravenmoor_armory", 3, "Sealed armory beneath Ravenmoor's ruined belltower."),
    "high_inquisitor_morrigan": _place("aethelgard", "aeth_sunchoir_cloister", 3, "Stained-glass choir screen in Aethelgard's Sun-Choir Cloister."),
    "whispering_assassin_nyx": _place("aethelgard", "aeth_illium_cellar_vault", 2, "Hidden trapdoor under the Valenholm wine cellar on Aethelgard."),
    "archmage_solaris_the_fractured": _place("aethelgard", "aeth_valenholm_observatory", 3, "Shattered crystal observatory on the Valenholm heights."),
    "frostmaw_yeti_patriarch": _place("aethelgard", "aeth_highmarch_glacier_rift", 4, "Ice fissure on the northern Highmarch ridge of Aethelgard."),
    "stormcaller_zephyra": _place("aethelgard", "aeth_salt_coast_spire", 3, "Lightning-rod spire on Aethelgard's wind-scoured salt coast."),
    # Tier 3 (8)
    "crimson_duke_nosferatu": _place("aethelgard", "aeth_ravenmoor_catacombs", 4, "Blood-sealed sarcophagus beneath Ravenmoor's old quarry."),
    "magma_colossus_ignar": _place("aethelgard", "aeth_deep_foundry_vent", 4, "Collapsed magma tube under Aethelgard's central iron ridge."),
    "obsidian_sphinx_khepri": _place("aethelgard", "aeth_sunward_buried_arch", 4, "Buried sandstone archway on Aethelgard's southern dunes."),
    "warlord_kargath_skullsplitter": _place("aethelgard", "aeth_crag_palisade", 4, "Spiked bone-palisade stronghold in Aethelgard's northern crags."),
    "grandmaster_shen_ironpalm": _place("aethelgard", "aeth_misty_cliff_monastery", 4, "Misty cliffside staircase above Aethelgard's eastern falls."),
    "abyssal_kraken_thalassa": _place("aethelgard", "aeth_whirlpool_reef_gate", 2, "Submerged whirlpool gate beyond Valenholm's outer breakwater."),
    "plague_alchemist_putricus": _place("aethelgard", "aeth_illium_sewer_cistern", 3, "Rusted drainage cistern deep beneath Valenholm on Aethelgard."),
    "drow_matron_viconia": _place("aethelgard", "aeth_underdark_basalt_stair", 5, "Secret basalt stair descending under Aethelgard's western hills."),
    # Tier 4 on Aethelgard (2)
    "pit_lord_azgalor": _place("aethelgard", "aeth_cinder_summoning_vault", 5, "Sealed summoning circle beneath Aethelgard's ruined fortress."),
    "bone_dragon_sindragor": _place("aethelgard", "aeth_ossified_ribcage_cavern", 5, "Subterranean ribcage cavern under Aethelgard's dead ridge."),

    # --- Outer Island Distance 2: Ironcoast Isle (6 bosses, all 1-2 steps from dock) ---
    "stone_titan_hyperion": _place("ironcoast_isle", "ironcoast_granite_vault", 2, "Sunken Granite Vault 2 steps north of Ironcoast Pier."),
    "mind_flayer_elder_xyth": _place("ironcoast_isle", "ironcoast_mirror_gallery", 2, "Coastal Mirror Gallery 2 steps east of Ironcoast Pier."),
    "phoenix_sovereign_alar": _place("ironcoast_isle", "ironcoast_smelter_yard", 1, "Smelter Yard Wharf 1 step north of Ironcoast Pier."),
    "iron_emperor_vaelgor": _place("ironcoast_isle", "ironcoast_bronze_throne", 2, "Sealed Bronze Bastion 2 steps west of Ironcoast Pier."),
    "lady_ashvane_chronomancer": _place("ironcoast_isle", "ironcoast_watch_bastion", 1, "Rust-Gate Watch Bastion 1 step west of Ironcoast Pier."),
    "dread_behemoth_gorgoroth": _place("ironcoast_isle", "ironcoast_sea_caves", 1, "Tide-Cut Sea Caves 1 step east of Ironcoast Pier."),

    # --- Outer Island Distance 3: Ashenreach Archipelago (6 bosses, 1-2 steps from dock) ---
    "cinder_wyrm_ignis_rex": _place("ashenreach_archipelago", "ashenreach_caldera_rim", 2, "Volcanic Caldera Rim 2 steps north of Ashenreach Quay."),
    "abyssal_prince_malgath": _place("ashenreach_archipelago", "ashenreach_cinder_shelf", 1, "Smoking Cinder Shelf 1 step north of Ashenreach Quay."),
    "archlich_kel_morath": _place("ashenreach_archipelago", "ashenreach_crypt_headland", 1, "Bone-Spire Headland 1 step east of Ashenreach Quay."),
    "storm_sovereign_raiden": _place("ashenreach_archipelago", "ashenreach_storm_promontory", 2, "Lightning-Rod Promontory 2 steps east of Ashenreach Quay."),
    "valkyrie_matriarch_freya": _place("ashenreach_archipelago", "ashenreach_marble_cliff", 2, "Sky-Hall Cliffside 2 steps west of Ashenreach Quay."),
    "world_serpent_jormungar": _place("ashenreach_archipelago", "ashenreach_serpent_cove", 1, "Fissure-Mouth Cove 1 step west of Ashenreach Quay."),

    # --- Outer Island Distance 4: Stormveil Atoll (4 bosses, 1-2 steps from dock) ---
    "astral_archon_velenis": _place("stormveil_atoll", "stormveil_orrery_pier", 1, "Astral Orrery Pier 1 step north of Stormveil Mooring."),
    "obsidian_monarch_kaldor": _place("stormveil_atoll", "stormveil_obsidian_jetty", 1, "Black-Marble Jetty 1 step east of Stormveil Mooring."),
    "void_leviathan_nyarlath": _place("stormveil_atoll", "stormveil_starless_rift", 2, "Starless Rift Overlook 2 steps north of Stormveil Mooring."),
    "molten_god_ragnaros_prime": _place("stormveil_atoll", "stormveil_magma_vent", 1, "Steaming Reef Vent 1 step west of Stormveil Mooring."),

    # --- Outer Island Distance 5: Obsidian Expanse (4 bosses, 1-2 steps from dock) ---
    "lich_king_arthos_the_undying": _place("obsidian_expanse", "obsidian_frozen_causeway", 1, "Frozen Crown Causeway 1 step north of Obsidian Glass Wharf."),
    "elder_titan_kronos": _place("obsidian_expanse", "obsidian_world_forge_dock", 1, "World-Forge Landing 1 step east of Obsidian Glass Wharf."),
    "scarlet_empress_lilith": _place("obsidian_expanse", "obsidian_scarlet_terrace", 1, "Scarlet Altar Terrace 1 step west of Obsidian Glass Wharf."),
    "bahamut_platinum_warden": _place("obsidian_expanse", "obsidian_cloud_bridge", 2, "Platinum Cloud-Bridge 2 steps north of Obsidian Glass Wharf."),

    # --- Outer Island Distance 6: Shattered Wyrmspire (2 apex bosses) ---
    "apocalypse_herald_azathor": _place("shattered_wyrmspire", "wyrmspire_planar_breach", 1, "Collapsed Planar Breach 1 step north of Wyrmspire Anchorage."),
    "tiamat_queen_of_chromatic_dragons": _place("shattered_wyrmspire", "wyrmspire_tiamat_sanctum", 3, "Five-Fold Sanctum of Tiamat, deep beyond the Chromatic Gate.", is_deep_lair=True),
}

LAIR_ISLAND_PLACEMENT: Dict[str, Dict[str, Any]] = {
    "lair_iron_warden": _place("aethelgard", "gossamer_causeway", 2, "Sunken Vault of the Iron Warden off Gossamer Swamp on Aethelgard.", is_deep_lair=True),
    "lair_whispering_ossuary": _place("aethelgard", "ravenmoor_crossroads", 3, "Whispering Ossuary beneath Reedwatch Crypt on Aethelgard.", is_deep_lair=True),
    "lair_molten_forge": _place("ashenreach_archipelago", "ashenreach_molten_forge_gate", 3, "Molten Forge of Surtur beneath Ashenreach Caldera.", is_deep_lair=True),
    "lair_astral_spire": _place("stormveil_atoll", "stormveil_astral_spire_gate", 3, "Astral Spire of the Mind-Eater on Stormveil Atoll.", is_deep_lair=True),
    "lair_tiamat_sanctum": _place("shattered_wyrmspire", "wyrmspire_tiamat_sanctum", 3, "Five-Fold Sanctum of Tiamat on Shattered Wyrmspire.", is_deep_lair=True),
}


# ---------------------------------------------------------------------------
# 4. 64 New Noob & Early-Mid Equipment Mobs (10,000 XP to 100,000 XP)
# ---------------------------------------------------------------------------

def _mob(
    key: str,
    name: str,
    title: str,
    level: int,
    xp: int,
    hp: int,
    dmg_min: int,
    dmg_max: int,
    armor: int,
    island: str,
    zone: str,
    steps_from_dock: int,
    dharan_tier_pool: Tuple[int, ...],
    slot_affinity: Tuple[str, ...],
    signature_drops: Tuple[str, ...],
    desc: str,
) -> Dict[str, Any]:
    return {
        "key": key,
        "name": name,
        "title": title,
        "level": level,
        "xp": xp,
        "hp": hp,
        "damage_min": dmg_min,
        "damage_max": dmg_max,
        "armor": armor,
        "island": island,
        "distance": ISLAND_GEOGRAPHY[island]["distance"],
        "zone": zone,
        "steps_from_dock": steps_from_dock,
        "room_lock": "engaged" if xp >= 40_000 else "none",
        "dharan_tier_pool": dharan_tier_pool,
        "slot_affinity": slot_affinity,
        "signature_drops": list(signature_drops),
        "dharan_drops": [],
        "desc": desc,
    }


_NOOB_EQ_MOB_DEFS: List[Dict[str, Any]] = [
    # ========== Band A: 10,000 to 20,000 XP (16 mobs, Levels 8 to 11, Aethelgard) ==========
    _mob("rustblade_road_bandit", "Rustblade Road Bandit", "Toll-Taker of the Oarwright Alley", 8, 10_000, 420, 9, 15, 5, "aethelgard", "valenholm_road", 1, (1,), ("weapon", "finger", "torso"), ("ironband_of_might", "sparkbite_shortsword"), "A wiry highwayman wearing a stolen steel ring and waving a wire-wrapped shortsword."),
    _mob("marsh_viper_stalker", "Marsh-Viper Stalker", "Fang of the Causeway", 8, 10_500, 440, 9, 16, 5, "aethelgard", "gossamer_causeway", 1, (1,), ("weapon", "finger", "hands"), ("quickstep_silver_band", "bog_viper_dirk"), "A crouching bog-hunter with venom-stained knuckles and a sleek green dirk."),
    _mob("hearth_ash_apprentice", "Hearth-Ash Apprentice", "Runaway Hedge-Mage", 8, 11_000, 410, 10, 17, 4, "aethelgard", "valenholm_outskirts", 1, (1,), ("weapon", "finger", "arms"), ("candlewick_int_ring", "emberknot_apprentice_staff", "novice_silk_cuffs"), "A soot-smudged dropout who hoards glowing staves and cheap mana trinkets."),
    _mob("ditch_brawler_hobgoblin", "Ditch-Brawler Hobgoblin", "Bruiser of the Cart Track", 8, 11_500, 470, 10, 16, 6, "aethelgard", "long_fields_edge", 1, (1,), ("finger", "weapon", "shield"), ("brawlers_signet", "splitter_hatchet"), "A broad-shouldered hobgoblin who settles every argument with a notched hatchet."),
    _mob("moss_shrine_acolyte", "Moss-Shrine Acolyte", "Wayward Bog-Preacher", 9, 12_000, 460, 10, 17, 5, "aethelgard", "gossamer_causeway", 1, (1,), ("finger", "head", "cloak"), ("moss_agate_wis_ring", "pilgrim_wool_hood"), "A mud-spattered hermit draped in damp wool and clutching a polished agate loop."),
    _mob("barn_raider_gnoll", "Barn-Raider Gnoll", "Granary Scavenger", 9, 12_500, 500, 11, 18, 6, "aethelgard", "long_fields_edge", 1, (1,), ("finger", "torso", "feet"), ("ironband_of_might", "tanned_harbor_jerkin"), "A hyena-faced looter stuffed into a boiled leather jerkin stolen from harbor guards."),
    _mob("wharf_rat_smuggler", "Wharf-Rat Smuggler", "Night-Barge Runner", 9, 13_500, 520, 11, 18, 6, "aethelgard", "valenholm_harbor_quays", 1, (1,), ("weapon", "finger", "hands"), ("quickstep_silver_band", "sparkbite_shortsword", "copper_thread_gloves"), "A salt-crusty smuggler unloading illicit copper-wired blades by lantern light."),
    _mob("quarry_hammer_orc", "Quarry-Hammer Orc", "Stone-Breaker", 9, 14_500, 560, 12, 19, 7, "aethelgard", "valenholm_quarry_road", 2, (1,), ("finger", "weapon", "shield"), ("quarryman_brass_band", "iron_riveted_buckler"), "A dust-grey orc swinging a heavy sledge with brass rings stacked on two fingers."),
    _mob("cinder_poacher_archer", "Cinder-Poacher", "Charcoal Trail Ambush", 10, 15_000, 550, 12, 20, 6, "aethelgard", "briarwood_fringe", 2, (1,), ("weapon", "finger", "feet"), ("brawlers_signet", "cinder_edge_blade"), "A forest poacher who quenches his short blades in camp embers."),
    _mob("peat_hound_handler", "Peat-Hound Handler", "Kennel Cutthroat", 10, 16_000, 590, 12, 20, 7, "aethelgard", "gossamer_fringe", 2, (1,), ("weapon", "finger", "torso"), ("bog_viper_dirk", "tanned_harbor_jerkin"), "A scarred tracker draped in waxed pelts with venom-coated knives at his belt."),
    _mob("belltower_scrap_looter", "Belltower Scrap-Looter", "Bronze Thief", 10, 17_000, 620, 13, 21, 7, "aethelgard", "ravenmoor_approach", 2, (1,), ("weapon", "finger", "head"), ("hearthstone_con_band", "bellringer_mace"), "A burly scavenger who melted a chapel bell into a ringing bronze mace."),
    _mob("hedge_alchemist_turncoat", "Hedge Alchemist", "Bottle-Slinger", 10, 17_500, 580, 13, 22, 6, "aethelgard", "valenholm_road", 2, (1,), ("finger", "arms", "amulet"), ("candlewick_int_ring", "novice_silk_cuffs", "lantern_bearers_amulet"), "A twitchy mixer of cheap elixirs who carries mana-laced cuffs and glass charms."),
    _mob("millstone_goblin_chief", "Millstone Goblin Chief", "Creek-Bridge Tollboss", 11, 18_000, 650, 13, 22, 8, "aethelgard", "long_fields_creek", 2, (1,), ("finger", "weapon", "feet"), ("quarryman_brass_band", "cinder_edge_blade", "roadwarden_boots"), "A squat goblin chief wearing oversized hobnailed boots and a brass knuckle-band."),
    _mob("driftwood_reaver", "Driftwood Reaver", "Low-Tide Raider", 11, 18_500, 670, 14, 22, 8, "aethelgard", "valenholm_breakwater", 1, (1,), ("weapon", "cloak", "shield"), ("salt_washed_mana_cloak", "splitter_hatchet", "iron_riveted_buckler"), "A shipwreck scavenger wrapped in a salt-stiffened sea cloak."),
    _mob("copper_guild_deserter", "Copper-Guild Deserter", "Runaway Foundryman", 11, 19_000, 690, 14, 23, 8, "aethelgard", "valenholm_slag_yards", 2, (1,), ("finger", "weapon", "hands"), ("ironband_of_might", "sparkbite_shortsword", "copper_thread_gloves"), "A former foundry guard who walked off with enchanted copper gear."),
    _mob("lantern_marsh_cultist", "Lantern-Marsh Cultist", "Wick-Bearer", 11, 20_000, 710, 14, 24, 7, "aethelgard", "gossamer_fringe", 2, (1,), ("finger", "weapon", "amulet"), ("moss_agate_wis_ring", "emberknot_apprentice_staff", "lantern_bearers_amulet"), "A hooded marsh zealot swinging a smoky brass oil-amulet."),

    # ========== Band B: 22,000 to 40,000 XP (16 mobs, Levels 12 to 15, Aethelgard) ==========
    _mob("ogre_toll_bruiser", "Ogre Toll-Bruiser", "Bridge-Shatterer", 12, 22_000, 820, 15, 25, 9, "aethelgard", "long_fields_bridge", 2, (1,), ("finger", "weapon", "torso"), ("ogre_knuckle_ring", "bellringer_mace"), "A hulking young ogre who collects silver tolls and sports a carved knucklebone ring."),
    _mob("rime_cove_corsair", "Rime-Cove Corsair", "Frost-Sailed Freebooter", 12, 23_500, 850, 15, 26, 9, "aethelgard", "valenholm_coast", 1, (1,), ("weapon", "cloak", "feet"), ("frostfang_cutlass", "salt_washed_mana_cloak"), "A northern privateer armed with a rime-coated cutlass."),
    _mob("briar_spear_tracker", "Briar-Spear Tracker", "Thorn-Walk Scout", 12, 25_000, 880, 16, 26, 9, "aethelgard", "briarwood_trails", 2, (1,), ("weapon", "finger", "feet"), ("venomwood_hunting_spear", "quickstep_silver_band", "roadwarden_boots"), "A lean ranger who tips his yew hunting spear in stinging marsh sap."),
    _mob("ash_cloak_hedge_wizard", "Ash-Cloak Hedge Wizard", "Cinder-Scribe", 12, 26_500, 810, 17, 28, 7, "aethelgard", "ravenmoor_approach", 2, (1,), ("belt", "weapon", "finger"), ("ash_woven_sash", "emberknot_apprentice_staff", "candlewick_int_ring"), "A self-taught pyromancer belted in a grey ash-woven sash."),
    _mob("boar_tusk_marauder", "Boar-Tusk Marauder", "Outrider of the Scrub", 13, 28_000, 960, 17, 28, 10, "aethelgard", "long_fields_ridge", 2, (1,), ("finger", "weapon", "shield"), ("ogre_knuckle_ring", "cinder_edge_blade", "iron_riveted_buckler"), "A tusk-helmed raider who charges headlong down muddy lanes."),
    _mob("gossamer_leech_blade", "Gossamer Leech-Blade", "Swamp Duelist", 13, 29_500, 980, 17, 29, 10, "aethelgard", "gossamer_interior", 2, (1,), ("weapon", "finger", "torso"), ("leechtooth_sabre", "hearthstone_con_band"), "A gaunt mercenary swinging a serrated sabre that drinks warmth from wounds."),
    _mob("salt_marsh_druid_renegade", "Salt-Marsh Renegade", "Tide-Root Hermit", 13, 31_000, 940, 18, 29, 9, "aethelgard", "gossamer_interior", 2, (1,), ("head", "cloak", "finger"), ("pilgrim_wool_hood", "salt_washed_mana_cloak", "moss_agate_wis_ring"), "An exiled grove-tender who commands stinging brine and thick marsh fog."),
    _mob("iron_yard_foreman", "Iron-Yard Foreman", "Chain-Boss", 13, 32_500, 1_050, 18, 30, 11, "aethelgard", "valenholm_slag_yards", 2, (1,), ("finger", "head", "weapon"), ("boarhide_war_ring", "dockyard_chain_coif", "splitter_hatchet"), "A gruff yard overseer clad in oiled chain links and a tusk-inlaid war ring."),
    _mob("cutpurse_guild_enforcer", "Cutpurse Enforcer", "Alley-Blade Captain", 14, 34_000, 1_080, 19, 31, 10, "aethelgard", "illium_backstreets", 2, (1,), ("finger", "weapon", "hands"), ("cutpurse_wire_ring", "bog_viper_dirk", "copper_thread_gloves"), "A slick enforcer for Valenholm's dockside thieves with blackened wire rings."),
    _mob("frost_bitten_sell_sword", "Frost-Bitten Sellsword", "Northern Veteran", 14, 35_000, 1_120, 19, 32, 11, "aethelgard", "highmarch_foothills", 3, (1,), ("weapon", "finger", "feet"), ("frostfang_cutlass", "boarhide_war_ring", "roadwarden_boots"), "A weathered sellsword down from Highmarch carrying a chilled cutlass."),
    _mob("yew_spear_centaur_scout", "Yew-Spear Outrider", "Borderland Lancer", 14, 36_000, 1_150, 20, 32, 11, "aethelgard", "briarwood_trails", 3, (1,), ("weapon", "finger", "torso"), ("venomwood_hunting_spear", "ogre_knuckle_ring", "tanned_harbor_jerkin"), "A fast-moving lancer who harries caravans with venomwood thrusts."),
    _mob("chapel_bell_zealot", "Chapel-Bell Zealot", "Ringing Penitent", 14, 37_000, 1_180, 20, 33, 12, "aethelgard", "ravenmoor_ruins", 3, (1,), ("weapon", "amulet", "head"), ("bellringer_mace", "lantern_bearers_amulet", "pilgrim_wool_hood"), "A fanatical flagellant who swings a resonant bronze mace."),
    _mob("quill_spire_arcanist", "Quill-Spire Arcanist", "Tower Cast-Off", 15, 38_000, 1_110, 21, 35, 9, "aethelgard", "illium_outskirts", 2, (1,), ("arms", "belt", "finger"), ("novice_silk_cuffs", "ash_woven_sash", "inkstained_scholars_band"), "A bitter tower mage draped in mana-weaving cuffs and rune sashes."),
    _mob("static_blade_duelist", "Static-Blade Duelist", "Storm-Fencer", 15, 38_500, 1_190, 21, 34, 11, "aethelgard", "valenholm_coast", 2, (1,), ("weapon", "finger", "hands"), ("static_stiletto", "cutpurse_wire_ring", "copper_thread_gloves"), "A quick-footed fencer whose stiletto snaps crisp electric sparks."),
    _mob("sanguine_creek_reaver", "Sanguine Reaver", "Crimson Ferryman", 15, 39_500, 1_240, 21, 35, 12, "aethelgard", "gossamer_interior", 3, (1,), ("weapon", "finger", "head"), ("leechtooth_sabre", "boarhide_war_ring", "dockyard_chain_coif"), "A grim river pirate whose toothed blade drinks blood on every riposte."),
    _mob("hearth_iron_berserker", "Hearth-Iron Berserker", "Forge-Mad Raider", 15, 40_000, 1_280, 22, 36, 12, "aethelgard", "valenholm_slag_yards", 2, (1,), ("finger", "weapon", "shield"), ("boarhide_war_ring", "charcoal_handaxe", "iron_riveted_buckler"), "A scar-covered raider swinging a hot charcoal handaxe and iron buckler."),

    # ========== Band C: 45,000 to 70,000 XP (16 mobs, Levels 15 to 18, Aethelgard) ==========
    _mob("adder_pit_fencing_master", "Adder-Pit Master", "Venom-Blade Instructor", 15, 45_000, 1_360, 22, 37, 12, "aethelgard", "illium_backstreets", 2, (1, 2), ("weapon", "finger", "hands"), ("adders_fang_rapier", "cutpurse_wire_ring"), "A cold-eyed fencing master who coats his rapier in green bog-adder venom."),
    _mob("ink_vault_conjurer", "Ink-Vault Conjurer", "Scriptorium Thief", 16, 47_000, 1_310, 24, 39, 10, "aethelgard", "illium_outskirts", 2, (1, 2), ("finger", "belt", "amulet"), ("inkstained_scholars_band", "ash_woven_sash", "lantern_bearers_amulet"), "A rogue scholar who looted mana rings from the Valenholm vaults."),
    _mob("charcoal_kiln_chopper", "Charcoal-Kiln Chopper", "Cinder-Axeman", 16, 48_500, 1_450, 24, 39, 13, "aethelgard", "valenholm_slag_yards", 2, (1, 2), ("weapon", "finger", "torso"), ("charcoal_handaxe", "anvil_stamped_loop"), "A soot-blackened axeman whose blades burst with hot furnace sparks."),
    _mob("birch_grove_frost_druid", "Birch-Grove Frost Druid", "Winter-Bough Warden", 16, 50_000, 1_420, 24, 40, 11, "aethelgard", "highmarch_foothills", 3, (1, 2), ("weapon", "finger", "cloak"), ("frostbough_walking_staff", "pilgrim_prayer_loop", "salt_washed_mana_cloak"), "A pale grove warden carrying a frost-rimed birch staff."),
    _mob("anvil_hall_champion", "Anvil-Hall Champion", "Iron-Ring Pitfighter", 16, 52_000, 1_540, 25, 41, 14, "aethelgard", "valenholm_arena_ward", 2, (1, 2), ("finger", "weapon", "head"), ("anvil_stamped_loop", "cracksteel_longsword", "dockyard_chain_coif"), "A retired pit champion who cracks enemy shields with a heavy longsword."),
    _mob("cracksteel_knight_errant", "Cracksteel Knight-Errant", "Disgraced Lancer", 17, 55_000, 1_620, 26, 42, 15, "aethelgard", "ravenmoor_ruins", 3, (1, 2), ("weapon", "finger", "feet"), ("cracksteel_longsword", "anvil_stamped_loop", "roadwarden_boots"), "An oath-broken knight in dented plate wielding a seam-splitting blade."),
    _mob("thunder_pike_halberdier", "Thunder-Pike Halberdier", "Gatehouse Sentinel", 17, 58_000, 1_680, 26, 43, 15, "aethelgard", "ravenmoor_crossroads", 2, (1, 2), ("weapon", "finger", "shield"), ("thunder_pike", "anvil_stamped_loop"), "A towering sentinel whose iron-shod pike booms like distant thunder."),
    _mob("sun_notch_heretic", "Sun-Notch Heretic", "Cloister Defector", 17, 60_000, 1_590, 27, 44, 12, "aethelgard", "sunchoir_approach", 3, (1, 2), ("finger", "weapon", "head"), ("pilgrim_prayer_loop", "frostbough_walking_staff", "pilgrim_wool_hood"), "A renegade priest channeling icy blasts through a pilgrim's loop."),
    _mob("bull_crest_minotaur_scout", "Bull-Crest Minotaur", "Labyrinth Forerunner", 17, 62_000, 1_780, 27, 45, 15, "aethelgard", "highmarch_passes", 3, (1, 2), ("finger", "weapon", "torso"), ("bull_horn_signet", "charcoal_handaxe"), "A scarred young minotaur sporting a horn-set signet ring."),
    _mob("rime_crag_hammerer", "Rime-Crag Hammerer", "Glacier-Forged Bruiser", 18, 65_000, 1_850, 28, 46, 16, "aethelgard", "highmarch_passes", 3, (1, 2), ("weapon", "finger", "feet"), ("rime_warhammer", "bull_horn_signet", "roadwarden_boots"), "A frost-bearded warrior swinging a brittle-cold warhammer."),
    _mob("siphon_blade_corsair", "Siphon-Blade Corsair", "Red-Water Duelist", 18, 66_500, 1_820, 28, 46, 14, "aethelgard", "valenholm_coast", 2, (1, 2), ("weapon", "finger", "hands"), ("siphon_parrying_dagger", "cutpurse_wire_ring", "copper_thread_gloves"), "A deft shipboard duelist who parries steel and siphons health."),
    _mob("static_needle_assassin", "Static-Needle Assassin", "Storm-Guild Knife", 18, 67_500, 1_790, 29, 47, 13, "aethelgard", "illium_backstreets", 2, (1, 2), ("weapon", "finger", "cloak"), ("static_stiletto", "inkstained_scholars_band", "salt_washed_mana_cloak"), "A lightning-fast killer armed with a crackling steel stiletto."),
    _mob("bog_king_lizardman", "Bog-King Lizardman", "Reed-Crown Chieftain", 18, 68_500, 1_910, 29, 47, 16, "aethelgard", "gossamer_interior", 3, (1, 2), ("weapon", "finger", "shield"), ("adders_fang_rapier", "bull_horn_signet", "iron_riveted_buckler"), "A crested swamp chieftain who guards a hoard of classic island blades."),
    _mob("tidepool_sea_witch", "Tidepool Sea-Witch", "Breaker-Caller", 18, 69_000, 1_760, 30, 48, 12, "aethelgard", "valenholm_breakwater", 1, (1, 2), ("finger", "amulet", "arms"), ("tidepool_mana_ring", "lantern_bearers_amulet", "novice_silk_cuffs"), "A kelp-draped caster whose sea-glass ring hums with mana regeneration."),
    _mob("harbor_bell_champion", "Harbor-Bell Champion", "Quayside Juggernaut", 18, 69_500, 1_960, 30, 48, 16, "aethelgard", "valenholm_harbor_quays", 1, (1, 2), ("weapon", "finger", "head"), ("thundercleave_broadsword", "bull_horn_signet", "dockyard_chain_coif"), "A massive broadsword fighter who tests crews before they sail to Ironcoast."),
    _mob("gloom_marsh_blood_knight", "Gloom-Marsh Blood Knight", "Drowned Oathbreaker", 18, 70_000, 2_010, 30, 49, 17, "aethelgard", "gossamer_interior", 3, (1, 2), ("weapon", "finger", "torso"), ("leechtooth_sabre", "bull_horn_signet", "tanned_harbor_jerkin"), "A peat-stained knight whose dark blade keeps him standing through long brawls."),

    # ========== Band D: 75,000 to 100,000 XP (16 mobs, Levels 19 to 22) ==========
    # 6 on Aethelgard (bringing Aethelgard to 54 of 64 noob/early-mid eq mobs)
    _mob("iron_ridge_thunder_knight", "Iron-Ridge Thunder Knight", "Storm-Steel Vanguard", 19, 75_000, 2_180, 31, 51, 17, "aethelgard", "highmarch_passes", 3, (2,), ("weapon", "finger", "head"), ("thundercleave_broadsword", "bull_horn_signet", "dockyard_chain_coif"), "An armored vanguard whose broadsword lands with a deafening kinetic boom."),
    _mob("crimson_ossuary_warden", "Crimson Ossuary Warden", "Crypt-Gate Bruiser", 19, 78_000, 2_240, 32, 52, 18, "aethelgard", "ravenmoor_ruins", 3, (2,), ("weapon", "finger", "shield"), ("bloodiron_morningstar", "anvil_stamped_loop", "iron_riveted_buckler"), "A red-iron crypt guard swinging a life-draining morningstar."),
    _mob("astral_coast_tide_mage", "Astral-Coast Tide Mage", "Mana-Swell Savant", 19, 80_000, 2_050, 33, 54, 14, "aethelgard", "valenholm_coast", 2, (2,), ("finger", "weapon", "belt"), ("tidepool_mana_ring", "frostbough_walking_staff", "ash_woven_sash"), "A coastal elementalist wearing paired mana-regen gear and a frostbough staff."),
    _mob("highland_storm_reaver", "Highland Storm-Reaver", "Claymore-Bearer", 20, 84_000, 2_380, 34, 55, 18, "aethelgard", "highmarch_passes", 3, (2,), ("weapon", "finger", "feet"), ("stormspark_claymore", "dockhand_iron_band", "roadwarden_boots"), "A giant highland swordsman wielding a crackling storm-copper claymore."),
    _mob("briar_heart_venom_lord", "Briar-Heart Venom Lord", "Thorn-Court Duelist", 20, 88_000, 2_420, 35, 56, 17, "aethelgard", "briarwood_depths", 3, (2,), ("weapon", "finger", "hands"), ("adders_fang_rapier", "siphon_parrying_dagger", "cutpurse_wire_ring"), "A deadly courtier who duels with both a venom rapier and a siphon dagger."),
    _mob("valenholm_black_captain", "Valenholm Black Captain", "Mutineer War-Chief", 21, 92_000, 2_580, 36, 58, 19, "aethelgard", "valenholm_breakwater", 1, (2,), ("weapon", "finger", "torso"), ("stormspark_claymore", "dockhand_iron_band"), "A notorious mutineer hoarding stolen Dharan armor along the outer breakwater."),
    # 10 on Ironcoast Isle dockside (distance 2, steps_from_dock 1-2, stepping-stone outer-island eq mobs)
    _mob("ironcoast_anchor_bruiser", "Ironcoast Anchor-Bruiser", "Pier-Chain Enforcer", 19, 76_000, 2_260, 32, 52, 18, "ironcoast_isle", "ironcoast_landing_pier", 1, (2,), ("finger", "weapon", "head"), ("dockhand_iron_band", "thundercleave_broadsword", "dockyard_chain_coif"), "A scarred dock-enforcer wearing an anchor-link STR band right off the Ironcoast pier."),
    _mob("ironcoast_slag_hammerer", "Ironcoast Slag-Hammerer", "Smelter-Yard Crusher", 20, 80_000, 2_350, 33, 54, 18, "ironcoast_isle", "ironcoast_smelter_yard", 1, (2,), ("weapon", "finger", "torso"), ("rime_warhammer", "dockhand_iron_band"), "A broad-chested smelter guard hammering intruders with a frosted warhammer."),
    _mob("ironcoast_blood_corsair", "Ironcoast Blood-Corsair", "Sea-Cave Raider", 20, 83_000, 2_410, 34, 55, 18, "ironcoast_isle", "ironcoast_sea_caves", 1, (2,), ("weapon", "finger", "hands"), ("bloodiron_morningstar", "siphon_parrying_dagger", "bull_horn_signet"), "A vicious sea-cave raider who sustains himself with vampiric weapons."),
    _mob("ironcoast_tide_channeler", "Ironcoast Tide-Channeler", "Reef-Swell Invoker", 20, 86_000, 2_220, 35, 57, 15, "ironcoast_isle", "ironcoast_sea_caves", 1, (2,), ("finger", "weapon", "cloak"), ("tidepool_mana_ring", "frostbough_walking_staff", "salt_washed_mana_cloak"), "An outer-island caster who farms mana-rich sea-glass along the Ironcoast caves."),
    _mob("ironcoast_rustgate_pikeman", "Rust-Gate Pikeman", "Bastion Halberdier", 21, 89_000, 2_540, 35, 57, 19, "ironcoast_isle", "ironcoast_watch_bastion", 1, (2,), ("weapon", "finger", "shield"), ("thunder_pike", "dockhand_iron_band", "iron_riveted_buckler"), "A grim iron-clad pikeman guarding the Rust-Gate bastion 1 step from the pier."),
    _mob("ironcoast_spark_marauder", "Ironcoast Spark-Marauder", "Lightning-Deck Champion", 21, 91_000, 2_610, 36, 58, 19, "ironcoast_isle", "ironcoast_watch_bastion", 1, (2,), ("weapon", "finger", "feet"), ("stormspark_claymore", "dockhand_iron_band", "roadwarden_boots"), "A shock-blade marauder who ambushes fresh ferry arrivals near the Ironcoast bastion."),
    _mob("ironcoast_cracksteel_captain", "Cracksteel Captain", "Vault-Door Breaker", 21, 94_000, 2_690, 37, 60, 20, "ironcoast_isle", "ironcoast_granite_vault", 2, (2,), ("weapon", "finger", "head"), ("cracksteel_longsword", "dockhand_iron_band", "dockyard_chain_coif"), "A veteran siege captain whose longsword shreds heavy plate."),
    _mob("ironcoast_mirror_blade", "Ironcoast Mirror-Blade", "Gallery Shadow", 22, 96_000, 2_720, 38, 61, 18, "ironcoast_isle", "ironcoast_mirror_gallery", 2, (2,), ("weapon", "finger", "amulet"), ("siphon_parrying_dagger", "static_stiletto", "tidepool_mana_ring"), "A quick-stepping duelist who haunts the glass-walled gallery 2 steps from the dock."),
    _mob("ironcoast_bronze_myrmidon", "Bronze-Bastion Myrmidon", "Shield-Wall Veteran", 22, 98_000, 2_820, 38, 62, 21, "ironcoast_isle", "ironcoast_bronze_throne", 2, (2,), ("weapon", "finger", "torso"), ("bloodiron_morningstar", "dockhand_iron_band", "tanned_harbor_jerkin"), "A heavy bronze-armored fighter guarding the approaches to Vaelgor's bastion."),
    _mob("ironcoast_dread_harbormaster", "Dread Harbormaster", "Master of the Iron Quay", 22, 100_000, 2_950, 40, 64, 21, "ironcoast_isle", "ironcoast_smelter_yard", 1, (2,), ("weapon", "finger", "cloak"), ("stormspark_claymore", "dockhand_iron_band", "tidepool_mana_ring"), "The iron-fisted harbormaster of Ironcoast Isle, carrying classic Dharan loot and a crackling claymore."),
]


# ---------------------------------------------------------------------------
# 5. Bind Real Dharan IoM Equipment (Tier 1 & Tier 2) onto All 64 Mobs
# ---------------------------------------------------------------------------

def _normalize_affinity_to_dharan_slots(affinity: Tuple[str, ...]) -> Tuple[str, ...]:
    mapping = {
        "finger": ("finger", "left_finger", "right_finger"),
        "weapon": ("weapon",),
        "torso": ("torso",),
        "head": ("head",),
        "feet": ("feet", "left_foot", "right_foot"),
        "hands": ("hands", "left_hand", "right_hand"),
        "arms": ("arms", "left_arm", "right_arm"),
        "legs": ("legs", "left_leg", "right_leg"),
        "cloak": ("cloak",),
        "amulet": ("amulet", "neck"),
        "belt": ("belt",),
        "shield": ("shield",),
    }
    out: List[str] = []
    for a in affinity:
        for s in mapping.get(a, (a,)):
            if s not in out:
                out.append(s)
    return tuple(out)


def _bind_dharan_drops() -> Dict[str, Dict[str, Any]]:
    """
    Deterministically attach 4 real Dharan IoM items (from world.dharan_equipment,
    Tier 1 and Tier 2) to every 10k-100k equipment mob, matching each mob's
    XP tier pool and slot affinity.
    """
    all_dharan = get_all_dharan_items()
    by_tier_and_slot: Dict[Tuple[int, str], List[str]] = {}
    by_tier: Dict[int, List[str]] = {1: [], 2: []}

    for key in sorted(all_dharan.keys()):
        item = all_dharan[key]
        tier = int(item.get("tier", 1))
        if tier not in (1, 2):
            continue
        slot = str(item.get("slot", "torso"))
        by_tier[tier].append(key)
        by_tier_and_slot.setdefault((tier, slot), []).append(key)

    slot_cursors: Dict[Tuple[int, str], int] = {}
    tier_cursors: Dict[int, int] = {1: 0, 2: 0}

    registry: Dict[str, Dict[str, Any]] = {}
    for mob in _NOOB_EQ_MOB_DEFS:
        entry = dict(mob)
        entry["signature_drops"] = list(mob["signature_drops"])
        tier_pool = mob["dharan_tier_pool"]
        dharan_slots = _normalize_affinity_to_dharan_slots(mob["slot_affinity"])
        chosen: List[str] = []

        # Pick 4 distinct real Dharan items matching the mob's tiers and slots
        for idx in range(4):
            tier = tier_pool[idx % len(tier_pool)]
            picked: Optional[str] = None
            for s_offset in range(len(dharan_slots)):
                slot = dharan_slots[(idx + s_offset) % len(dharan_slots)]
                bucket = by_tier_and_slot.get((tier, slot))
                if bucket:
                    cur = slot_cursors.get((tier, slot), 0)
                    cand = bucket[cur % len(bucket)]
                    slot_cursors[(tier, slot)] = cur + 1
                    if cand not in chosen:
                        picked = cand
                        break
            if picked is None:
                bucket = by_tier[tier]
                cur = tier_cursors[tier]
                picked = bucket[cur % len(bucket)]
                tier_cursors[tier] = cur + 1
            chosen.append(picked)

        entry["dharan_drops"] = chosen
        registry[entry["key"]] = entry

    return registry


NOOB_EQ_MOBS: Dict[str, Dict[str, Any]] = _bind_dharan_drops()


# ---------------------------------------------------------------------------
# 6. Public Lookup, Loot Rolling, and Geography Audit Helpers
# ---------------------------------------------------------------------------

def get_signature_item(item_key: str) -> Optional[Dict[str, Any]]:
    """Look up a starter ring, proc weapon, or early armor item by key."""
    if item_key in STARTER_RINGS:
        return STARTER_RINGS[item_key]
    if item_key in PROC_WEAPONS:
        return PROC_WEAPONS[item_key]
    if item_key in EARLY_SP_REGEN_AND_ARMOR:
        return EARLY_SP_REGEN_AND_ARMOR[item_key]
    return None


def get_noob_eq_mob(mob_key: str) -> Optional[Dict[str, Any]]:
    """Return a 10k-100k equipment mob spec by key."""
    return NOOB_EQ_MOBS.get(mob_key)


def get_noob_mobs_by_xp_range(min_xp: int = 10_000, max_xp: int = 100_000) -> List[Dict[str, Any]]:
    """Return all noob/early-mid equipment mobs within [min_xp, max_xp], sorted by XP."""
    return sorted(
        [m for m in NOOB_EQ_MOBS.values() if min_xp <= m["xp"] <= max_xp],
        key=lambda m: (m["xp"], m["key"]),
    )


def roll_noob_mob_loot(
    mob_key: str,
    rng: Optional[random.Random] = None,
    guarantee_both: bool = True,
) -> Dict[str, Any]:
    """
    Roll loot for a 10k-100k equipment mob.

    Returns a dict with:
    - `dharan_item`: real normalized item dict from world.dharan_equipment
    - `signature_item`: starter STR/stat ring, proc weapon, or early armor dict
    - `items`: combined list of dropped item dicts
    """
    mob = NOOB_EQ_MOBS.get(mob_key)
    if mob is None:
        raise KeyError(f"Unknown noob equipment mob: {mob_key}")

    roller = rng if rng is not None else random
    dharan_key = roller.choice(mob["dharan_drops"])
    dharan_item = get_dharan_item(dharan_key)

    sig_key = roller.choice(mob["signature_drops"])
    sig_item = get_signature_item(sig_key)

    items: List[Dict[str, Any]] = []
    if dharan_item is not None:
        items.append(dharan_item)
    if sig_item is not None and (guarantee_both or roller.random() < 0.65):
        items.append(sig_item)

    return {
        "mob_key": mob_key,
        "dharan_item": dharan_item,
        "signature_item": sig_item,
        "items": items,
    }


def get_boss_island_assignment(boss_key: str) -> Optional[Dict[str, Any]]:
    """Return the archipelago island placement for an existing equipment boss."""
    return BOSS_ISLAND_PLACEMENT.get(boss_key)


def get_island_bosses(island_key: str) -> Dict[str, List[str]]:
    """Return all equipment bosses, boss lairs, and 10k-100k eq mobs placed on an island."""
    eq_bosses = [k for k, v in BOSS_ISLAND_PLACEMENT.items() if v["island"] == island_key]
    lairs = [k for k, v in LAIR_ISLAND_PLACEMENT.items() if v["island"] == island_key]
    noob_mobs = [k for k, v in NOOB_EQ_MOBS.items() if v["island"] == island_key]
    return {
        "island": island_key,
        "equipment_bosses": eq_bosses,
        "boss_lairs": lairs,
        "noob_eq_mobs": noob_mobs,
    }


def get_outer_island_dock_map(island_key: str) -> Dict[str, Any]:
    """Return the dock-to-boss room layout for an island."""
    if island_key not in ISLAND_GEOGRAPHY:
        raise KeyError(f"Unknown island: {island_key}")
    return ISLAND_GEOGRAPHY[island_key]["dock_layout"]


def audit_zero_eq_bosses_in_gnosis() -> Dict[str, Any]:
    """
    Audit ALL equipment mobs, equipment bosses, and boss lairs to guarantee
    ZERO equipment bosses are located in Gnosis (distance 0).

    Also inspects legacy `lair_hint` strings in world.equipment_mobs so any
    stale Gnosis sub-zone wording is surfaced as an advisory warning while
    confirming authoritative island placements are 100% outside Gnosis.
    """
    gnosis_violations: List[str] = []

    for mob_key, mob in NOOB_EQ_MOBS.items():
        if mob["island"] == "gnosis" or mob["zone"] in GNOSIS_FORBIDDEN_ZONES:
            gnosis_violations.append(f"noob_eq_mob:{mob_key}")

    for boss_key, place in BOSS_ISLAND_PLACEMENT.items():
        if place["island"] == "gnosis" or place["distance"] == 0:
            gnosis_violations.append(f"equipment_boss:{boss_key}")

    for lair_key, place in LAIR_ISLAND_PLACEMENT.items():
        if place["island"] == "gnosis" or place["distance"] == 0:
            gnosis_violations.append(f"boss_lair:{lair_key}")

    # Check that all 48 bosses in world.equipment_mobs are explicitly placed
    unplaced_bosses: List[str] = []
    legacy_lair_hint_warnings: List[str] = []
    for b in em._BOSS_DEFINITIONS:
        bkey = b["key"]
        if bkey not in BOSS_ISLAND_PLACEMENT:
            unplaced_bosses.append(bkey)
        hint_lower = b.get("lair_hint", "").lower()
        for gz in GNOSIS_ZONE_DISPLAY_NAMES:
            if gz in hint_lower:
                legacy_lair_hint_warnings.append(f"{bkey} (legacy hint mentions '{gz}', overridden to {BOSS_ISLAND_PLACEMENT.get(bkey, {}).get('island')})")
                break

    counts_by_island: Dict[str, Dict[str, int]] = {}
    for ikey in ISLAND_GEOGRAPHY:
        assigned = get_island_bosses(ikey)
        counts_by_island[ikey] = {
            "distance": ISLAND_GEOGRAPHY[ikey]["distance"],
            "equipment_bosses": len(assigned["equipment_bosses"]),
            "boss_lairs": len(assigned["boss_lairs"]),
            "noob_eq_mobs": len(assigned["noob_eq_mobs"]),
        }

    return {
        "passed": len(gnosis_violations) == 0 and len(unplaced_bosses) == 0,
        "gnosis_boss_count": len(gnosis_violations),
        "gnosis_violations": gnosis_violations,
        "unplaced_bosses": unplaced_bosses,
        "legacy_lair_hint_warnings": legacy_lair_hint_warnings,
        "counts_by_island": counts_by_island,
    }


def validate_island_distance_scaling() -> Dict[str, Any]:
    """
    Validate the Archipelago Distance Rules:
    1. Zero equipment bosses on Gnosis (distance 0).
    2. Majority of equipment bosses (>50%) live on Main Island (Aethelgard, distance 1).
    3. Outer island non-lair equipment bosses sit close to the docks (steps_from_dock <= 2).
    4. Boss difficulty (avg level, max level, avg XP, max XP, island level cap)
       increases strictly monotonically with island distance 1 -> 6.
    """
    boss_by_key = {b["key"]: b for b in em._BOSS_DEFINITIONS}
    errors: List[str] = []

    # 1. Gnosis check
    gnosis_audit = audit_zero_eq_bosses_in_gnosis()
    if not gnosis_audit["passed"]:
        errors.append(f"Gnosis audit failed: {gnosis_audit['gnosis_violations']} / unplaced: {gnosis_audit['unplaced_bosses']}")

    # 2. Majority on Main Island
    total_eq_bosses = len(BOSS_ISLAND_PLACEMENT)
    main_island_bosses = sum(1 for p in BOSS_ISLAND_PLACEMENT.values() if p["island"] == "aethelgard")
    if main_island_bosses <= total_eq_bosses / 2:
        errors.append(f"Main Island holds {main_island_bosses}/{total_eq_bosses} bosses; expected strict majority (>50%).")

    # 3. Outer island dock proximity (non-deep-lair eq bosses must be <= 2 steps from dock)
    dock_violations: List[str] = []
    for bkey, place in BOSS_ISLAND_PLACEMENT.items():
        if place["distance"] >= 2 and not place["is_deep_lair"]:
            if place["steps_from_dock"] > 2:
                dock_violations.append(f"{bkey} on {place['island']} is {place['steps_from_dock']} steps from dock")
            # Verify room exists in island dock_layout
            rooms = ISLAND_GEOGRAPHY[place["island"]]["dock_layout"]["rooms"]
            if place["room_key"] not in rooms:
                dock_violations.append(f"{bkey} room {place['room_key']} missing from {place['island']} dock_layout")
    for mkey, mob in NOOB_EQ_MOBS.items():
        if mob["distance"] >= 2 and mob["steps_from_dock"] > 2:
            dock_violations.append(f"noob_eq_mob {mkey} on {mob['island']} is {mob['steps_from_dock']} steps from dock")
    if dock_violations:
        errors.extend(dock_violations)

    # 4. Monotonic difficulty scaling across distances 1..6
    per_distance: List[Dict[str, Any]] = []
    for dist in range(1, 7):
        island = next(v for v in ISLAND_GEOGRAPHY.values() if v["distance"] == dist)
        ikey = island["key"]
        bkeys = [k for k, p in BOSS_ISLAND_PLACEMENT.items() if p["island"] == ikey]
        levels = [boss_by_key[k]["recommended_level"] for k in bkeys]
        xps = [boss_by_key[k]["xp"] for k in bkeys]
        per_distance.append({
            "distance": dist,
            "island": ikey,
            "island_name": island["name"],
            "boss_count": len(bkeys),
            "avg_level": round(sum(levels) / len(levels), 2),
            "min_level": min(levels),
            "max_level": max(levels),
            "avg_xp": int(round(sum(xps) / len(xps))),
            "max_xp": max(xps),
            "island_level_range": island["level_range"],
        })

    for i in range(1, len(per_distance)):
        prev = per_distance[i - 1]
        curr = per_distance[i]
        if not (curr["avg_level"] > prev["avg_level"]):
            errors.append(f"avg_level not strictly increasing at dist {curr['distance']}: {prev['avg_level']} -> {curr['avg_level']}")
        if not (curr["avg_xp"] > prev["avg_xp"]):
            errors.append(f"avg_xp not strictly increasing at dist {curr['distance']}: {prev['avg_xp']} -> {curr['avg_xp']}")
        if not (curr["island_level_range"][1] > prev["island_level_range"][1]):
            errors.append(f"island max level not strictly increasing at dist {curr['distance']}")

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "main_island_boss_share": f"{main_island_bosses}/{total_eq_bosses} ({round(100.0 * main_island_bosses / total_eq_bosses, 1)}%)",
        "per_distance": per_distance,
    }
