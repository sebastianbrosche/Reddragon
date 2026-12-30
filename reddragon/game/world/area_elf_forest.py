"""
Elf Forest of Misty Islands (world/area_elf_forest.py)

A 68-room non-grid gold-farming woodland on Misty Islands (L10 to L24).
Designed for lucrative gold farming rather than power-XP grinding:
- 5 distinct regions with winding misty forest paths, silver-birch glades,
  elevated rope tree-bridges, misty brook crossings, mossy stone archways,
  ruined elven watchtowers, hunter encampments, and the Moonwell Clearing.
- ZERO 2x2 cardinal square grids (verified by midhigh_engine.verify_graph).
- 14 thematic elven forest mob species (L10 to L24) with modest XP rewards
  and high drop rates of sellable elven valuables, silk armor, moonstone
  brooches, and filigree weapons valued between 500 and 2,000 gold each.
- Two local merchants (Brannock the Dockside Armorer at Misty Islands Dock
  and Vespera the Traveling Fence in a hidden hunter hollow) wired into
  HOLM's dynamic merchant stock saturation economy.

Zero em dashes or en dashes. Metric units only.
"""

from __future__ import annotations

import sys
from typing import Any

from world import midhigh_engine as ME

AREA_ID = "elf_forest"
AREA_NAME = "Elf Forest of Misty Islands"
ISLAND_ID = "misty_islands"
LEVEL_RANGE = (10, 24)
ENTRY_ROOM_ID = "ef_misty_dock"
EXTERNAL_ENTRY_ROOM_ID = "mis_overworld"
EXTERNAL_ENTRY_KEY = "Mists Waystone Clearing"
EXTERNAL_ENTRY_DIR = "east"
EXTERNAL_RETURN_DIR = "west"

REGIONS = {
    "misty_dock": "The Misty Islands Dock and Birch Landing",
    "silver_glades": "Silver-Birch Glades and Misty Brook",
    "canopy_bridges": "Elevated Rope Tree-Bridges and Watchtowers",
    "hunter_camps": "Elven Hunter Encampments and Pavilion Ruins",
    "moonwell_sanctum": "The Moonwell Clearing and Noble Patrol Grounds",
}


# ---------------------------------------------------------------------------
# 1. Sellable Elven Valuables and Gear (500 to 2,000 gold each)
# ---------------------------------------------------------------------------

LOOT_ITEMS: dict[str, dict[str, Any]] = {
    # Silverwork and jewelry (category: valuable)
    "elven_silver_brooch": {
        "key": "an elven silver brooch",
        "aliases": ["brooch", "silver brooch", "elven brooch"],
        "attrs": {
            "desc": "A leaf-shaped brooch of hammered elven silver, etched with fine mist-vein filigree.",
            "category": "valuable",
            "item_type": "valuable",
            "slot": "neck",
            "bonus_cha": 1,
            "value": 520,
        },
    },
    "moonstone_clasp": {
        "key": "a moonstone cloak clasp",
        "aliases": ["clasp", "moonstone clasp"],
        "attrs": {
            "desc": "A pale cabochon moonstone set in braided white silver. Merchants on every island pay well for it.",
            "category": "valuable",
            "item_type": "valuable",
            "slot": "neck",
            "bonus_wis": 1,
            "value": 680,
        },
    },
    "filigree_silver_circlet": {
        "key": "a filigree silver circlet",
        "aliases": ["circlet", "silver circlet", "filigree circlet"],
        "attrs": {
            "desc": "An open-work brow circlet spun from bright elven silver wire and set with tiny river pearls.",
            "category": "valuable",
            "item_type": "valuable",
            "slot": "head",
            "bonus_int": 1,
            "value": 850,
        },
    },
    "mist_opal_pendant": {
        "key": "a mist-opal pendant",
        "aliases": ["pendant", "opal pendant", "mist-opal pendant"],
        "attrs": {
            "desc": "A milky blue opal suspended on a fine silver chain, swirling with faint grey fire in lantern light.",
            "category": "valuable",
            "item_type": "valuable",
            "slot": "neck",
            "bonus_int": 2,
            "value": 1150,
        },
    },
    "gilded_elven_chalice": {
        "key": "a gilded elven chalice",
        "aliases": ["chalice", "elven chalice", "gilded chalice"],
        "attrs": {
            "desc": "A slender ceremonial cup of silver washed in pale gold, chased with leaping stags and birch leaves.",
            "category": "valuable",
            "item_type": "valuable",
            "value": 1480,
        },
    },
    "starlight_moonstone_brooch": {
        "key": "a starlight moonstone brooch",
        "aliases": ["starlight brooch", "moonstone brooch", "brooch"],
        "attrs": {
            "desc": "A noble house emblem carved from flawless moonstone and framed in mirror-bright silver filigree.",
            "category": "valuable",
            "item_type": "valuable",
            "slot": "neck",
            "bonus_wis": 2,
            "bonus_cha": 2,
            "magic": True,
            "value": 1850,
        },
    },
    # Silk and elven armor (category: armor)
    "elven_silk_cloak": {
        "key": "an elven silk cloak",
        "aliases": ["cloak", "silk cloak", "elven cloak"],
        "attrs": {
            "desc": "A mist-grey cloak woven from dense forest silk that sheds drizzle and catches silver light along its hem.",
            "category": "armor",
            "item_type": "armor",
            "slot": "cloak",
            "ac": 4,
            "bonus_dex": 1,
            "value": 620,
        },
    },
    "silver_stitched_gloves": {
        "key": "silver-stitched archery gloves",
        "aliases": ["gloves", "archery gloves", "silver gloves"],
        "attrs": {
            "desc": "Supple doe-leather gloves reinforced with silver thread along the drawing fingers and cuffs.",
            "category": "armor",
            "item_type": "armor",
            "slot": "hands",
            "ac": 3,
            "bonus_dex": 2,
            "value": 740,
        },
    },
    "birchweave_boots": {
        "key": "a pair of birchweave boots",
        "aliases": ["boots", "birchweave boots", "elven boots"],
        "attrs": {
            "desc": "Quiet, high-laced woodland boots of pale oiled leather inlaid with slender silver buckles.",
            "category": "armor",
            "item_type": "armor",
            "slot": "feet",
            "ac": 4,
            "bonus_dex": 2,
            "value": 900,
        },
    },
    "mist_woven_mantle": {
        "key": "a mist-woven silk mantle",
        "aliases": ["mantle", "silk mantle", "mist mantle"],
        "attrs": {
            "desc": "A layered shoulder mantle of shimmering grey-green silk prized by tailors and armorers alike.",
            "category": "armor",
            "item_type": "armor",
            "slot": "cloak",
            "ac": 5,
            "bonus_wis": 2,
            "magic": True,
            "value": 1280,
        },
    },
    "elven_mithril_bracers": {
        "key": "elven silver-mithril bracers",
        "aliases": ["bracers", "mithril bracers", "elven bracers"],
        "attrs": {
            "desc": "Feather-light forearm guards forged from pale mithril alloy and chased with interlocking vine motifs.",
            "category": "armor",
            "item_type": "armor",
            "slot": "arms",
            "ac": 6,
            "bonus_dex": 2,
            "magic": True,
            "value": 1620,
        },
    },
    "moonwell_silk_robe": {
        "key": "a moonwell silk robe",
        "aliases": ["robe", "silk robe", "moonwell robe"],
        "attrs": {
            "desc": "A flowing ceremonial robe of pearl-grey elven silk threaded with spun silver that hums faintly with lunar sheen.",
            "category": "armor",
            "item_type": "armor",
            "slot": "torso",
            "ac": 7,
            "bonus_int": 3,
            "bonus_wis": 2,
            "magic": True,
            "value": 1950,
        },
    },
    # Filigree weapons (category: weapon)
    "elven_filigree_dagger": {
        "key": "an elven filigree dagger",
        "aliases": ["dagger", "filigree dagger", "elven dagger"],
        "attrs": {
            "desc": "A needle-sharp leaf-bladed dagger with a silver wire hilt and a cabochon green agate pommel.",
            "category": "weapon",
            "item_type": "weapon",
            "slot": "weapon",
            "weapon_type": "pierce",
            "dmg_min": 8,
            "dmg_max": 14,
            "value": 580,
        },
    },
    "silver_inlaid_shortbow": {
        "key": "a silver-inlaid yew shortbow",
        "aliases": ["shortbow", "bow", "yew shortbow"],
        "attrs": {
            "desc": "A recurved woodland bow of seasoned silver-birch and yew, inlaid with bright silver tips.",
            "category": "weapon",
            "item_type": "weapon",
            "slot": "weapon",
            "weapon_type": "pierce",
            "dmg_min": 10,
            "dmg_max": 17,
            "value": 980,
        },
    },
    "moonblade_rapier": {
        "key": "a moonblade filigree rapier",
        "aliases": ["rapier", "moonblade", "filigree rapier"],
        "attrs": {
            "desc": "A slender dueling rapier whose basket guard is worked into silver birch branches around a pale moonstone.",
            "category": "weapon",
            "item_type": "weapon",
            "slot": "weapon",
            "weapon_type": "pierce",
            "dmg_min": 12,
            "dmg_max": 20,
            "magic": True,
            "value": 1420,
        },
    },
    "silverwarden_longblade": {
        "key": "a Silverwarden filigree longblade",
        "aliases": ["longblade", "sword", "silverwarden blade"],
        "attrs": {
            "desc": "A gleaming curved elven longblade etched from ricasso to tip with silver script. Coveted by collectors across the archipelago.",
            "category": "weapon",
            "item_type": "weapon",
            "slot": "weapon",
            "weapon_type": "slash",
            "dmg_min": 15,
            "dmg_max": 24,
            "magic": True,
            "value": 2000,
        },
    },
}


# ---------------------------------------------------------------------------
# 2. Elven Forest Mob Species (14 species, L10 to L24, modest XP, rich gold)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    "elven_scout": {
        "key": "an elven forest scout",
        "short_name": "Elven Forest Scout",
        "aliases": ["scout", "elf", "elven scout"],
        "desc": "A lean elven outrider draped in damp silver-grey silk, peering through the birch mist with a silver brooch pinned at the collar.",
        "level": 10,
        "max_hp": 190,
        "dmg_min": 8,
        "dmg_max": 15,
        "xp_reward": 180,
        "gold_min": 45,
        "gold_max": 95,
        "aggro": False,
        "attack_verb": "slashes",
        "vulnerabilities": ["fire"],
        "resistances": ["cold"],
        "mechanics": [],
        "loot_chance": 0.48,
        "loot_pool": ["elven_silver_brooch", "elven_filigree_dagger", "elven_silk_cloak"],
    },
    "mist_forager": {
        "key": "an elven mist-forager",
        "short_name": "Elven Mist-Forager",
        "aliases": ["forager", "elf", "mist-forager"],
        "desc": "An elven gatherer carrying a woven wicker satchel packed with silver moss, moonstone trinkets, and a gleaming pruning knife.",
        "level": 11,
        "max_hp": 215,
        "dmg_min": 9,
        "dmg_max": 16,
        "xp_reward": 210,
        "gold_min": 50,
        "gold_max": 105,
        "aggro": False,
        "attack_verb": "stabs",
        "vulnerabilities": ["fire"],
        "resistances": ["poison"],
        "mechanics": [],
        "loot_chance": 0.50,
        "loot_pool": ["elven_silver_brooch", "moonstone_clasp", "elven_silk_cloak"],
    },
    "silver_bowman": {
        "key": "a silver-birch bowman",
        "short_name": "Silver-Birch Bowman",
        "aliases": ["bowman", "archer", "elf"],
        "desc": "A sharp-eyed elven archer in silver-stitched gloves, resting a yew shortbow across a mossy branch.",
        "level": 12,
        "max_hp": 240,
        "dmg_min": 10,
        "dmg_max": 18,
        "xp_reward": 240,
        "gold_min": 55,
        "gold_max": 115,
        "aggro": False,
        "attack_verb": "shoots",
        "vulnerabilities": ["lightning"],
        "resistances": ["cold"],
        "mechanics": [],
        "loot_chance": 0.52,
        "loot_pool": ["silver_stitched_gloves", "silver_inlaid_shortbow", "moonstone_clasp"],
    },
    "birch_skirmisher": {
        "key": "a birch-glade skirmisher",
        "short_name": "Birch-Glade Skirmisher",
        "aliases": ["skirmisher", "elf", "birch skirmisher"],
        "desc": "A swift woodland blade-fighter wearing quiet birchweave boots and twin filigree daggers at the hip.",
        "level": 13,
        "max_hp": 270,
        "dmg_min": 11,
        "dmg_max": 20,
        "xp_reward": 280,
        "gold_min": 60,
        "gold_max": 125,
        "aggro": False,
        "attack_verb": "cuts",
        "vulnerabilities": ["acid"],
        "resistances": ["cold"],
        "mechanics": [],
        "loot_chance": 0.52,
        "loot_pool": ["elven_filigree_dagger", "birchweave_boots", "filigree_silver_circlet"],
    },
    "brook_strider": {
        "key": "a misty brook strider",
        "short_name": "Misty Brook Strider",
        "aliases": ["strider", "elf", "brook strider"],
        "desc": "A tall elven ranger wading silently through shallow fog-veiled water, a silver circlet glinting beneath a wet hood.",
        "level": 14,
        "max_hp": 300,
        "dmg_min": 12,
        "dmg_max": 21,
        "xp_reward": 310,
        "gold_min": 65,
        "gold_max": 135,
        "aggro": False,
        "attack_verb": "lunges at",
        "vulnerabilities": ["lightning"],
        "resistances": ["cold"],
        "mechanics": [],
        "loot_chance": 0.54,
        "loot_pool": ["birchweave_boots", "filigree_silver_circlet", "elven_silk_cloak"],
    },
    "canopy_sentinel": {
        "key": "a canopy rope-bridge sentinel",
        "short_name": "Canopy Sentinel",
        "aliases": ["sentinel", "elf", "canopy sentinel"],
        "desc": "A poised elven watchman balanced effortlessly on swaying hemp cables, silver-inlaid bow strung and ready.",
        "level": 15,
        "max_hp": 335,
        "dmg_min": 13,
        "dmg_max": 23,
        "xp_reward": 360,
        "gold_min": 75,
        "gold_max": 150,
        "aggro": False,
        "attack_verb": "pierces",
        "vulnerabilities": ["fire"],
        "resistances": ["cold"],
        "mechanics": [],
        "loot_chance": 0.55,
        "loot_pool": ["silver_inlaid_shortbow", "silver_stitched_gloves", "mist_opal_pendant"],
    },
    "veil_dancer": {
        "key": "an elven veil-dancer",
        "short_name": "Elven Veil-Dancer",
        "aliases": ["veil-dancer", "dancer", "elf"],
        "desc": "A whirling blade-dancer swathed in ribbons of mist-woven silk that trail silver sparks with every sidestep.",
        "level": 16,
        "max_hp": 365,
        "dmg_min": 14,
        "dmg_max": 25,
        "xp_reward": 410,
        "gold_min": 80,
        "gold_max": 160,
        "aggro": False,
        "attack_verb": "whirls past",
        "vulnerabilities": ["psionic"],
        "resistances": ["cold"],
        "mechanics": [],
        "loot_chance": 0.56,
        "loot_pool": ["mist_woven_mantle", "moonblade_rapier", "mist_opal_pendant"],
    },
    "silver_blade": {
        "key": "an elven silver-blade",
        "short_name": "Elven Silver-Blade",
        "aliases": ["silver-blade", "duelist", "elf"],
        "desc": "An aristocratic elven duelist in polished mithril bracers, resting one gloved hand on a filigree rapier hilt.",
        "level": 17,
        "max_hp": 405,
        "dmg_min": 15,
        "dmg_max": 27,
        "xp_reward": 460,
        "gold_min": 90,
        "gold_max": 175,
        "aggro": False,
        "attack_verb": "ripostes",
        "vulnerabilities": ["lightning"],
        "resistances": ["poison"],
        "mechanics": [],
        "loot_chance": 0.58,
        "loot_pool": ["moonblade_rapier", "elven_mithril_bracers", "gilded_elven_chalice"],
    },
    "elven_fletcher": {
        "key": "a master elven fletcher",
        "short_name": "Master Elven Fletcher",
        "aliases": ["fletcher", "elf", "master fletcher"],
        "desc": "A veteran bowyer wearing heavy silver-stitched gauntlets and a belt pouch jingling with gold sovereigns.",
        "level": 18,
        "max_hp": 440,
        "dmg_min": 16,
        "dmg_max": 29,
        "xp_reward": 510,
        "gold_min": 95,
        "gold_max": 190,
        "aggro": False,
        "attack_verb": "looses an arrow at",
        "vulnerabilities": ["fire"],
        "resistances": ["cold"],
        "mechanics": [],
        "loot_chance": 0.60,
        "loot_pool": ["silver_inlaid_shortbow", "elven_mithril_bracers", "mist_opal_pendant"],
    },
    "mist_weaver": {
        "key": "an elven mist-weaver",
        "short_name": "Elven Mist-Weaver",
        "aliases": ["mist-weaver", "weaver", "mage", "elf"],
        "desc": "A pale elven spellcaster cloaked in pearl-grey silk, winding ribbons of chill forest fog around silver-ringed fingers.",
        "level": 19,
        "max_hp": 470,
        "dmg_min": 18,
        "dmg_max": 31,
        "xp_reward": 570,
        "gold_min": 105,
        "gold_max": 205,
        "aggro": False,
        "attack_verb": "blasts",
        "vulnerabilities": ["fire"],
        "resistances": ["cold", "psionic"],
        "mechanics": [],
        "loot_chance": 0.62,
        "loot_pool": ["mist_woven_mantle", "moonwell_silk_robe", "mist_opal_pendant"],
    },
    "moonwell_acolyte": {
        "key": "a Moonwell silver acolyte",
        "short_name": "Moonwell Acolyte",
        "aliases": ["acolyte", "moonwell acolyte", "elf"],
        "desc": "A serene attendant of the Moonwell bearing a gilded chalice and draped in moonstone-clasped vestments.",
        "level": 20,
        "max_hp": 515,
        "dmg_min": 19,
        "dmg_max": 33,
        "xp_reward": 630,
        "gold_min": 115,
        "gold_max": 220,
        "aggro": False,
        "attack_verb": "smites",
        "vulnerabilities": ["poison"],
        "resistances": ["holy", "cold"],
        "mechanics": [],
        "loot_chance": 0.64,
        "loot_pool": ["gilded_elven_chalice", "moonwell_silk_robe", "starlight_moonstone_brooch"],
    },
    "canopy_warden": {
        "key": "a high canopy warden",
        "short_name": "Canopy Warden",
        "aliases": ["warden", "canopy warden", "elf"],
        "desc": "An armored elven watchtower commander in gleaming silver-mithril bracers and a mist-woven cloak.",
        "level": 21,
        "max_hp": 565,
        "dmg_min": 21,
        "dmg_max": 36,
        "xp_reward": 700,
        "gold_min": 130,
        "gold_max": 240,
        "aggro": False,
        "attack_verb": "cleaves",
        "vulnerabilities": ["lightning"],
        "resistances": ["cold", "physical"],
        "mechanics": [],
        "loot_chance": 0.66,
        "loot_pool": ["elven_mithril_bracers", "moonblade_rapier", "starlight_moonstone_brooch"],
    },
    "noble_patrol_captain": {
        "key": "a noble elven patrol captain",
        "short_name": "Noble Patrol Captain",
        "aliases": ["captain", "patrol captain", "noble captain", "elf"],
        "desc": "A haughty house captain inspecting the forest lanes in spotless silk and silver filigree, carrying a heavy coin purse and ceremonial valuables.",
        "level": 22,
        "max_hp": 640,
        "dmg_min": 23,
        "dmg_max": 39,
        "xp_reward": 790,
        "gold_min": 150,
        "gold_max": 270,
        "aggro": False,
        "is_miniboss": True,
        "attack_verb": "strikes",
        "vulnerabilities": ["fire"],
        "resistances": ["cold", "holy"],
        "mechanics": [],
        "loot_chance": 1.0,
        "loot_pool": ["gilded_elven_chalice", "starlight_moonstone_brooch", "silverwarden_longblade"],
    },
    "silverwarden_lord": {
        "key": "Lord Thaelen, the Silverwarden",
        "short_name": "Lord Thaelen",
        "aliases": ["thaelen", "lord thaelen", "silverwarden", "lord"],
        "desc": "The sovereign guardian of the Moonwell Clearing, clad in pearl-grey moonwell silk and wielding a longblade of mirror-bright silver filigree.",
        "level": 24,
        "max_hp": 780,
        "dmg_min": 26,
        "dmg_max": 44,
        "xp_reward": 950,
        "gold_min": 180,
        "gold_max": 320,
        "aggro": False,
        "is_boss": True,
        "attack_verb": "carves into",
        "vulnerabilities": ["fire", "acid"],
        "resistances": ["cold", "holy", "psionic"],
        "mechanics": [],
        "loot_chance": 1.0,
        "loot_pool": ["silverwarden_longblade", "moonwell_silk_robe", "starlight_moonstone_brooch"],
    },
}


# ---------------------------------------------------------------------------
# 3. Quests, NPCs, Merchants, and Achievements
# ---------------------------------------------------------------------------

AREA_QUESTS: dict[str, dict[str, Any]] = {
    "ef_silver_ledger": {
        "title": "The Dockside Silver Ledger",
        "summary": "Clear 6 elven patrols in the Silver-Birch Glades so Brannock's salvage runners can map the forest trails.",
        "required_kills": {"elven_scout": 3, "silver_bowman": 3},
        "required_items": {},
        "xp_reward": 600,
        "gold_reward": 1200,
        "reward_item": "moonstone_clasp",
    },
    "ef_moonwell_tribute": {
        "title": "Tribute of the Moonwell",
        "summary": "Defeat a Noble Patrol Captain and Lord Thaelen in the Moonwell Clearing to claim their silverwork.",
        "required_kills": {"noble_patrol_captain": 1, "silverwarden_lord": 1},
        "required_items": {},
        "xp_reward": 1100,
        "gold_reward": 2000,
        "reward_item": "starlight_moonstone_brooch",
    },
}

NPC_SPECS: dict[str, dict[str, Any]] = {
    "harbor_pilot_mira": {
        "key": "Mira the Fog-Pilot",
        "aliases": ["mira", "pilot", "fog-pilot"],
        "room_id": "ef_lantern_pier",
        "desc": "A weathered ferry pilot coiling hemp hawser beside the dock lanterns. She knows every shoal around Misty Islands and tips off adventurers about the rich silverwork carried by the forest elves.",
    },
}

MERCHANT_SPECS: dict[str, dict[str, Any]] = {
    "sys_misty_armorer": {
        "key": "Brannock the Dockside Armorer",
        "aliases": ["brannock", "armorer", "armourer", "merchant", "dockside armorer"],
        "room_id": "ef_misty_dock",
        "desc": "A broad-shouldered island armorer behind a canvas-roofed timber stall piled with sea-chests and armor racks. He buys elven silk, silverwork, and blades fresh from the forest, though his offers drop fast once his racks fill with duplicates.",
        "sells": [
            ["leather vest", 30],
            ["iron chain shirt", 120],
            ["iron shortsword", 65],
            ["iron longsword", 85],
            ["small wooden shield", 46],
        ],
    },
    "sys_misty_fence": {
        "key": "Vespera the Traveling Fence",
        "aliases": ["vespera", "fence", "jeweler", "jeweller", "merchant"],
        "room_id": "ef_fence_hollow",
        "desc": "A sharp-eyed trader perched beside a low brass lantern and a velvet-lined jeweler's roll. She buys moonstone brooches, chalices, and elven gear deep inside the woods when the dockside armorer's shelves are already saturated.",
        "sells": [
            ["iron dagger", 35],
            ["bronze long dagger", 38],
        ],
    },
}

AREA_ACHIEVEMENTS: dict[str, dict[str, Any]] = {
    "ef_first_haul": {
        "name": "Silver-Birch Collector",
        "desc": "Slay 10 forest elves in the Elf Forest of Misty Islands.",
        "category": "exploration",
        "points": 15,
    },
    "ef_canopy_walker": {
        "name": "Rope-Bridge Runner",
        "desc": "Defeat a Canopy Sentinel and a Canopy Warden high above the Elf Forest.",
        "category": "combat",
        "points": 20,
    },
    "ef_moonwell_plunder": {
        "name": "Lord of the Moonwell",
        "desc": "Defeat Lord Thaelen, the Silverwarden, in the Moonwell Clearing.",
        "category": "boss",
        "points": 30,
    },
}

ACHIEVEMENT_TRIGGERS: dict[str, dict[str, Any]] = {
    "ef_first_haul": {"type": "total_kills", "count": 10},
    "ef_canopy_walker": {"type": "kill_set", "mob_ids": ("canopy_sentinel", "canopy_warden")},
    "ef_moonwell_plunder": {"type": "kill_mob", "mob_id": "silverwarden_lord"},
}


# ---------------------------------------------------------------------------
# 4. 68-Room Non-Grid Topology (ZERO 2x2 cardinal square grids)
# ---------------------------------------------------------------------------

def _build_rooms() -> dict[str, dict[str, Any]]:
    R: dict[str, dict[str, Any]] = {}

    def add(
        rid: str,
        title: str,
        region: str,
        desc: str,
        mobs: list[str] | None = None,
        safe_camp: bool = False,
        landmark: str = "",
        elevation: int = 0,
    ) -> None:
        R[rid] = ME.make_room(
            rid=rid,
            title=title,
            region=region,
            desc=desc,
            mobs=mobs,
            safe_camp=safe_camp,
            landmark=landmark,
            elevation=elevation,
        )

    # --- Region 1: misty_dock (8 rooms) ---
    add(
        "ef_misty_dock",
        "Misty Islands Dock and Trading Quay",
        "misty_dock",
        "Heavy cedar pilings rise from pale green harbor water wrapped in drifting sea fog. Brass storm lanterns sway above a wide plank quay where island ferries unload crates beside Brannock's canvas-roofed armor stall. To the northeast, a misty boardwalk climbs toward the white trunks of the Elf Forest.",
        safe_camp=True,
        landmark="Misty Islands Dock",
    )
    add(
        "ef_lantern_pier",
        "Harbor Lantern Pier",
        "misty_dock",
        "Weathered pine planks stretch 20 m out into the fog-shrouded cove, lined with iron bollards and glass lanterns that cast amber halos onto the swell. Sea gulls wheel silently through the grey air above moored skiffs.",
        safe_camp=True,
    )
    add(
        "ef_salt_tidepool",
        "Fog-Bound Tidepool Shelf",
        "misty_dock",
        "Low basalt ledges hold mirror-calm tidepools ringed with kelp and white shells. Silver mist curls across the wet stone, and driftwood crates from old elven barges lie wedged among the boulders.",
        mobs=["elven_scout"],
    )
    add(
        "ef_fog_boardwalk",
        "Mist-Drifted Birch Boardwalk",
        "misty_dock",
        "Split birch planks wind uphill over damp coastal fern beds, slick with salt spray and morning dew. Tall silver-birch saplings lean inward from both sides, framing the inland approach.",
        mobs=["elven_scout"],
    )
    add(
        "ef_ferry_causeway",
        "Moss-Slick Causeway",
        "misty_dock",
        "A raised causeway of fitted river cobbles bridges a shallow reed marsh between the harbor bluff and the woodland fringe. Faint silver chimes hang from gnarled willow boughs overhead.",
        mobs=["mist_forager"],
    )
    add(
        "ef_shore_watch",
        "Overgrown Sea-Bluff Overlook",
        "misty_dock",
        "A wind-scoured granite spur juts 12 m above the surf, offering a veiled glimpse of Misty Islands harbor through breaks in the fog. A weathered elven boundary stone stands half-buried in heather.",
        mobs=["silver_bowman"],
    )
    add(
        "ef_archway_gate",
        "Mossy Stone Archway of the Elf Forest",
        "misty_dock",
        "Two leaning pillars of pale granite support a carved stone archway draped in emerald moss and trailing ivy. Beyond the threshold, silver-barked birches tower into a luminous ceiling of drifting forest mist.",
        mobs=["elven_scout", "mist_forager"],
        landmark="Mossy Stone Archway",
    )
    add(
        "ef_birch_threshold",
        "Silver-Birch Threshold",
        "misty_dock",
        "The coastal breeze drops away as the canopy closes overhead, leaving cool quiet filled with the rustle of pale leaves. Narrow deer paths fork into the misty glades to the north and east.",
        mobs=["elven_scout"],
    )

    # --- Region 2: silver_glades (16 rooms) ---
    add(
        "ef_glade_entry",
        "First Silver-Birch Glade",
        "silver_glades",
        "Slender white birch trunks stand in airy clusters across a carpet of soft wood sorrel. Pearly mist hangs knee-deep between the roots, parting whenever an elven patrol steps through the ferns.",
        mobs=["elven_scout", "silver_bowman"],
    )
    add(
        "ef_birch_bend",
        "Winding Birch Trail",
        "silver_glades",
        "A needle-strewn footpath curves gently around a mossy outcrop before dipping toward the murmur of running water. Fallen birch bark curls like parchment along the trail edge.",
        mobs=["mist_forager"],
    )
    add(
        "ef_silver_clearing",
        "Sun-Dappled Silver Clearing",
        "silver_glades",
        "Pale shafts of filtered daylight pierce the mist to illuminate a wide ring of silver birches. Elven scouts use the mossy boulders here as a staging ground between patrols.",
        mobs=["birch_skirmisher", "silver_bowman"],
        landmark="Silver-Birch Clearing",
    )
    add(
        "ef_brook_crossing",
        "Misty Brook Crossing",
        "silver_glades",
        "A clear woodland stream 5 m wide chatters over pale granite pebbles, sending up curls of cool spray that blend into the forest fog. Flat mossy slabs form a natural crossing.",
        mobs=["brook_strider"],
        landmark="Misty Brook",
    )
    add(
        "ef_stepping_stones",
        "Glade Stepping-Stones",
        "silver_glades",
        "Seven broad river stones lead diagonally across a widening pool where silver trout dart beneath floating birch leaves. The bank on the far side rises into dense bracken.",
        mobs=["brook_strider", "mist_forager"],
    )
    add(
        "ef_moss_hollow",
        "Moss-Draped Root Hollow",
        "silver_glades",
        "An ancient hollow birch has toppled into a sheltered bowl of velvet moss, forming a dry alcove where elven foragers stash baskets of silver herbs and stray coin.",
        mobs=["mist_forager", "birch_skirmisher"],
    )
    add(
        "ef_fern_trail",
        "Chest-High Fern Path",
        "silver_glades",
        "Waist-high silver ferns brush against your knees along a winding track that threads between moss-sheathed boulders. Every few paces, a carved wooden wind-marker dangles from a branch.",
        mobs=["elven_scout", "birch_skirmisher"],
    )
    add(
        "ef_whisper_grove",
        "Whispering Birch Grove",
        "silver_glades",
        "Tall white birches grow close enough that their upper limbs knock softly together in the mist. Thin silver ribbons tied around the trunks mark an elven patrol circuit.",
        mobs=["silver_bowman", "veil_dancer"],
    )
    add(
        "ef_brook_bend",
        "Willow Bend on the Misty Brook",
        "silver_glades",
        "Weeping willows trail green whips into the slow curve of the brook, creating a curtained alcove shrouded in cool vapor. Boot prints glint faintly in the wet silt.",
        mobs=["brook_strider", "silver_bowman"],
    )
    add(
        "ef_fallen_birch",
        "The Fallen Birch Bridge",
        "silver_glades",
        "A massive lightning-felled birch spans a damp ravine 4 m deep, its bark worn smooth by decades of silent elven boots. Pale shelf fungi step down its mossy flank.",
        mobs=["birch_skirmisher"],
    )
    add(
        "ef_mist_ford",
        "Shallow Silver Ford",
        "silver_glades",
        "The brook spreads ankle-deep across a gravel bar strewn with quartz pebbles that shine through the ripples. Mist pools thickly where the stream bends north.",
        mobs=["brook_strider", "veil_dancer"],
    )
    add(
        "ef_deer_run",
        "Misty Deer Run",
        "silver_glades",
        "A narrow game track weaves diagonally beneath low hazel branches, keeping clear of boggy ground. Faint hoofprints cross fresh silver-studded boot tracks.",
        mobs=["elven_scout", "mist_forager"],
    )
    add(
        "ef_silver_knoll",
        "Silver-Moss Knoll",
        "silver_glades",
        "A gentle rise of pale grass and birch roots lifts 6 m above the surrounding fog, offering a clear view of rope ladders hanging from the giant trees to the north.",
        mobs=["silver_bowman", "birch_skirmisher"],
    )
    add(
        "ef_amber_pool",
        "Hidden Amber Pool",
        "silver_glades",
        "Tucked behind a curtain of ferns lies a quiet spring stained warm gold by fallen birch leaves. A small stone shrine beside the water holds offerings of silver pins.",
        mobs=["veil_dancer", "silver_blade"],
    )
    add(
        "ef_south_trail",
        "Southern Birch Loop",
        "silver_glades",
        "The woodland path swings wide along the southern glade edge, carpeted with dry leaves that crunch underfoot despite the mist. Patrol banners flutter faintly from high limbs.",
        mobs=["birch_skirmisher", "elven_scout"],
    )
    add(
        "ef_loop_junction",
        "Lantern-Stone Trail Fork",
        "silver_glades",
        "A waist-high cairn of pale stones topped with an unlit silver lantern marks the meeting of three forest trails. From here, paths lead toward the canopy ladders, the hunter camps, and the glade loop.",
        mobs=["silver_bowman"],
    )

    # --- Region 3: canopy_bridges (16 rooms) ---
    add(
        "ef_rope_ladder_west",
        "Western Rope-Ladder Base",
        "canopy_bridges",
        "Braided hemp ladders with silver-birch rungs hang down the trunk of a towering ancient oak, disappearing into the mist 10 m overhead. Knotted guide ropes sway gently in the breeze.",
        mobs=["canopy_sentinel"],
    )
    add(
        "ef_west_bough",
        "Western Canopy Platform",
        "canopy_bridges",
        "Fitted cedar planks form a sturdy ring platform 12 m above the forest floor, lashed cleanly around colossal limbs. Mist drifts lazily beneath the railings.",
        mobs=["canopy_sentinel", "silver_bowman"],
        elevation=1,
    )
    add(
        "ef_rope_bridge_north",
        "Northern Swaying Rope Tree-Bridge",
        "canopy_bridges",
        "A narrow suspension bridge of woven hemp and birch slats stretches 18 m between two giant crowns, dipping gently with every step. Silver bells tied to the handrails chime softly in the fog.",
        mobs=["canopy_sentinel"],
        landmark="Rope Tree-Bridge",
        elevation=1,
    )
    add(
        "ef_central_canopy",
        "Grand Canopy Hub",
        "canopy_bridges",
        "Three massive branches converge into a broad octagonal tree-deck 14 m off the ground, hung with pale silk pennants. Rope bridges radiate outward toward the ruined watchtower and eastern boughs.",
        mobs=["canopy_sentinel", "veil_dancer"],
        landmark="Canopy Hub",
        elevation=1,
    )
    add(
        "ef_ruined_watchtower_base",
        "Base of the Ruined Elven Watchtower",
        "canopy_bridges",
        "Curved walls of white limestone rise out of a tangle of birch roots, half-collapsed on one side where an ancient trunk grew straight through the masonry. A spiral stair climbs into the mist.",
        mobs=["silver_blade", "canopy_sentinel"],
        landmark="Ruined Elven Watchtower",
    )
    add(
        "ef_ruined_watchtower_top",
        "Ruined Watchtower Belfry",
        "canopy_bridges",
        "Open to the drifting white fog 20 m above the glades, the broken stone crown of the watchtower still holds carved arrow slits and a tarnished silver brazier. Noble patrol captains often stash spare regalia here.",
        mobs=["canopy_warden", "noble_patrol_captain"],
        elevation=2,
    )
    add(
        "ef_rope_bridge_east",
        "Eastern Rope Tree-Bridge",
        "canopy_bridges",
        "Tightly lashed rope cables carry narrow cedar boards across a misty ravine of treetops. Looking down reveals only silver leaves and swirling white vapor.",
        mobs=["canopy_sentinel", "elven_fletcher"],
        elevation=1,
    )
    add(
        "ef_east_bough",
        "Eastern Canopy Deck",
        "canopy_bridges",
        "A crescent platform built into the fork of a vast silver-barked elm. Quivers of fletched arrows hang from pegs beside a lookout bench.",
        mobs=["elven_fletcher", "canopy_sentinel"],
        elevation=1,
    )
    add(
        "ef_high_walkway",
        "Moss-Rail Canopy Walkway",
        "canopy_bridges",
        "A winding timber catwalk hugs the curve of an enormous horizontal bough, its side ropes fuzzy with damp lichen. Pale mist curls around your boots.",
        mobs=["veil_dancer", "canopy_sentinel"],
        elevation=1,
    )
    add(
        "ef_lookout_nest",
        "High Crow's-Nest Blind",
        "canopy_bridges",
        "Woven willow screens conceal a lofty sniper's blind 18 m above the hunter trails. Stacked arrow bundles and a silver spyglass case sit on a narrow shelf.",
        mobs=["canopy_warden"],
        elevation=2,
    )
    add(
        "ef_swaying_span",
        "The Mist-Veiled Sky Span",
        "canopy_bridges",
        "Long hemp cables sway in the updraft as this elevated bridge arcs gracefully toward a broken stone parapet. Every board is polished smooth by generations of elven sentries.",
        mobs=["silver_blade", "canopy_sentinel"],
        elevation=1,
    )
    add(
        "ef_broken_spire",
        "Broken Spire Landing",
        "canopy_bridges",
        "The sheared-off upper chamber of a secondary stone watchtower merges cleanly with the surrounding canopy walkways. Carved silver-leaf reliefs still cling to the damp arch.",
        mobs=["canopy_warden", "mist_weaver"],
        elevation=1,
    )
    add(
        "ef_canopy_landing",
        "Eastern Descent Platform",
        "canopy_bridges",
        "A square landing deck fitted with a pulley hoist for lifting supply crates up from the hunter encampments below. A sturdy rope ladder drops into the mist.",
        mobs=["canopy_sentinel"],
        elevation=1,
    )
    add(
        "ef_rope_ladder_east",
        "Eastern Rope-Ladder Base",
        "canopy_bridges",
        "Thick anchor stakes hold the lower end of a canopy rope ladder beside a stack of empty fletching crates. A worn path leads south into the hunter camps.",
        mobs=["elven_fletcher"],
    )
    add(
        "ef_ivy_parapet",
        "Ivy-Hung Stone Parapet",
        "canopy_bridges",
        "A crumbling stone bridge once linked two watchtowers here; now ivy-wrapped masonry and lashed birch poles carry travelers safely above the ferns.",
        mobs=["silver_blade", "veil_dancer"],
        elevation=1,
    )
    add(
        "ef_mist_perch",
        "Northern Mist Perch",
        "canopy_bridges",
        "A small triangular lookout jutting out from the high walkway into open fog. Elven mist-weavers meditate here to read the shifting air currents.",
        mobs=["mist_weaver"],
        elevation=1,
    )

    # --- Region 4: hunter_camps (14 rooms) ---
    add(
        "ef_camp_trail",
        "Hunter's Banner Trail",
        "hunter_camps",
        "Green-and-silver cloth pennants mark a brisk patrol lane cut cleanly through the birch undergrowth. The faint scent of pine smoke drifts from the east.",
        mobs=["silver_bowman", "birch_skirmisher"],
    )
    add(
        "ef_hunter_outpost",
        "Elven Hunter Encampment",
        "hunter_camps",
        "Peaked tents of waxed pale silk circle a low stone fire-ring where smokeless charcoal glows beneath an iron kettle. Weapon racks gleam with silver-inlaid bows and filigree blades.",
        mobs=["elven_fletcher", "silver_blade"],
        landmark="Hunter Encampment",
    )
    add(
        "ef_fletching_yard",
        "Silver-Feather Fletching Yard",
        "hunter_camps",
        "Long cedar workbenches stand beneath a canvas awning, piled with white goose quills, yew staves, and small trays of silver arrowheads.",
        mobs=["elven_fletcher", "silver_bowman"],
    )
    add(
        "ef_silver_forge_tent",
        "Field Silver-Forge Pavilion",
        "hunter_camps",
        "A portable bellows hearth and small anvil sit inside an open-sided pavilion where elven smiths repair filigree guards, silver clasps, and mithril bracers.",
        mobs=["silver_blade", "canopy_warden"],
    )
    add(
        "ef_pavilion_arch",
        "Carved Pavilion Archway",
        "hunter_camps",
        "A mossy stone archway carved with hunting horns stands at the edge of the camp, its keystone bright with fresh silver leaf. Trails fork toward a quiet hollow and the Moonwell road.",
        mobs=["veil_dancer"],
    )
    add(
        "ef_fence_hollow",
        "Vespera's Hidden Smuggler Hollow",
        "hunter_camps",
        "Sheltered beneath an overhang of moss-covered granite and tangled birch roots, a quiet alcove hides a hooded brass lantern and velvet-lined trade chests. Vespera the Traveling Fence deals briskly here, far from the dockside armorer's crowded shelves.",
        safe_camp=True,
        landmark="Vespera's Hollow",
    )
    add(
        "ef_arrow_butt",
        "Misty Archery Butts",
        "hunter_camps",
        "Straw targets ringed in faded blue paint stand 25 m apart down a mist-filled shooting lane. Narrow silver-tipped shafts bristle from the center rings.",
        mobs=["silver_bowman", "elven_fletcher"],
    )
    add(
        "ef_elk_rack",
        "Antler-Hung Provision Yard",
        "hunter_camps",
        "Tall timber frames hold cured venison, coiled silk rope, and locked strongboxes stamped with noble elven crests.",
        mobs=["birch_skirmisher", "elven_fletcher"],
    )
    add(
        "ef_scout_hearth",
        "Outrider's Cold Hearth",
        "hunter_camps",
        "A ring of river stones surrounds grey ash beneath an open birch canopy. Folded silk bedrolls and polished leather satchels lie stacked beside a mossy log.",
        mobs=["elven_scout", "veil_dancer"],
    )
    add(
        "ef_briar_shortcut",
        "Silver-Briar Cut-Through",
        "hunter_camps",
        "A cleverly pruned tunnel through flowering white briars lets hunters slip between the camp outskirts and the misty brook without crossing open ground.",
        mobs=["brook_strider", "birch_skirmisher"],
    )
    add(
        "ef_moss_cache",
        "Sunken Silver Cache",
        "hunter_camps",
        "Half-buried stone steps descend into a dry root cellar roofed with moss. Cracked amphorae and tarnished silver chests glint in the dim fog.",
        mobs=["silver_blade", "noble_patrol_captain"],
    )
    add(
        "ef_east_camp_rim",
        "Eastern Camp Perimeter",
        "hunter_camps",
        "Sharpened birch stakes woven with silver wire mark the outer boundary of the hunter camp. Beyond the line, the trees grow taller and the mist shines faintly pale.",
        mobs=["canopy_warden"],
    )
    add(
        "ef_trophy_glade",
        "Glade of Silver Pennants",
        "hunter_camps",
        "A circular turf arena where elven duelists spar beneath hanging silk banners. Trampled moss rings the perimeter beside gilded spectator benches.",
        mobs=["silver_blade", "veil_dancer"],
    )
    add(
        "ef_patrol_trail",
        "Noble Patrol Causeway",
        "hunter_camps",
        "Flagstones laid flush with the forest floor form a dry, straight avenue leading toward the Moonwell archway. Silver lantern hooks line the birches on either side.",
        mobs=["canopy_warden", "mist_weaver"],
    )

    # --- Region 5: moonwell_sanctum (14 rooms) ---
    add(
        "ef_moon_archway",
        "Ancient Moonwell Stone Archway",
        "moonwell_sanctum",
        "A towering mossy stone archway spans the flagstone avenue, inlaid with crescents of pale moonstone that catch the fog in a soft silver glow. The air beyond feels hushed and cool.",
        mobs=["moonwell_acolyte", "mist_weaver"],
        landmark="Moonwell Archway",
    )
    add(
        "ef_silverleaf_walk",
        "Silver-Leaf Promenade",
        "moonwell_sanctum",
        "Ancient silver birches arch overhead like cathedral ribs above a paved walk bordered with white lilies. Elven acolytes pace the flagstones in quiet pairs.",
        mobs=["moonwell_acolyte", "silver_blade"],
    )
    add(
        "ef_moonwell_clearing",
        "The Moonwell Clearing",
        "moonwell_sanctum",
        "A broad ring of white marble encircles a still basin 10 m wide whose luminous water mirrors the sky even through thick island mist. Silver filigree lanterns float along the rim.",
        mobs=["moonwell_acolyte", "mist_weaver"],
        landmark="The Moonwell Clearing",
    )
    add(
        "ef_reflecting_basin",
        "Eastern Moonwell Basin",
        "moonwell_sanctum",
        "Shallow overflow from the Moonwell spills down three terraced marble steps into a quiet lily pool. Gilded chalices rest along the carved stone coping.",
        mobs=["moonwell_acolyte", "canopy_warden"],
    )
    add(
        "ef_amphitheater_rim",
        "Silver-Leaf Amphitheater",
        "moonwell_sanctum",
        "Curved tiers of moss-cushioned limestone overlook the Moonwell Clearing from the north. Noble patrols gather here at dusk to receive silver tokens and orders.",
        mobs=["noble_patrol_captain", "silver_blade"],
    )
    add(
        "ef_noble_pavilion",
        "Pavilion of the Silver Houses",
        "moonwell_sanctum",
        "An open-sided marble pavilion hung with billowing mist-grey silk curtains shelters carved cedar tables set with silver goblets and moonstone seals.",
        mobs=["noble_patrol_captain", "mist_weaver"],
    )
    add(
        "ef_waterfall_ledge",
        "Misty Waterfall Ledge",
        "moonwell_sanctum",
        "A slender ribbon of brook water tumbles 8 m down a moss-clad granite cliff, filling the clearing with cool spray and a steady silver hush.",
        mobs=["mist_weaver", "brook_strider"],
    )
    add(
        "ef_misty_grotto",
        "Moonstone Waterfall Grotto",
        "moonwell_sanctum",
        "Behind the shimmering veil of falling water lies a dry granite cavern glittering with veins of pale quartz and an ornate elven reliquary chest.",
        mobs=["moonwell_acolyte", "noble_patrol_captain"],
    )
    add(
        "ef_warden_approach",
        "Avenue of Silver Wardens",
        "moonwell_sanctum",
        "Six weathered marble statues of cloaked elven swordsmen flank the rising flagstones toward the innermost sanctum. Mist coils thickly around their plinths.",
        mobs=["canopy_warden", "silver_blade"],
    )
    add(
        "ef_silverwarden_glade",
        "The Silverwarden's Glade",
        "moonwell_sanctum",
        "A serene circular dais of pale stone stands beneath the largest silver birch on Misty Islands, its canopy dripping luminous dew. Here Lord Thaelen keeps watch over the forest's finest treasures.",
        mobs=["silverwarden_lord", "moonwell_acolyte"],
        landmark="Silverwarden's Glade",
    )
    add(
        "ef_east_moon_path",
        "Eastern Moon-Fern Loop",
        "moonwell_sanctum",
        "A winding mossy footpath curves around the eastern flank of the sanctum, bordered by silver-tipped ferns and crumbling boundary stones.",
        mobs=["mist_weaver", "veil_dancer"],
    )
    add(
        "ef_ruined_colonnade",
        "Ruined Silver Colonnade",
        "moonwell_sanctum",
        "Fluted white columns stand in broken rows beneath climbing birch boughs, casting long shadows through the drifting mist. Fallen capitals make natural ambushes for elven blades.",
        mobs=["silver_blade", "canopy_warden"],
    )
    add(
        "ef_star_terrace",
        "Overgrown Starlight Terrace",
        "moonwell_sanctum",
        "A cantilevered stone terrace overlooks the mist-blanketed treetops of the eastern shore. A brass astrolabe and velvet satchel rest beside the low parapet.",
        mobs=["mist_weaver", "moonwell_acolyte"],
    )
    add(
        "ef_sanctum_return",
        "Birch-Arch Return Trail",
        "moonwell_sanctum",
        "A sloped forest lane descends gently under intertwined birch boughs, carrying travelers smoothly back from the Moonwell sanctum toward the hunter camps and glades.",
        mobs=["veil_dancer", "canopy_warden"],
    )

    # -----------------------------------------------------------------------
    # Non-Grid Paired Exits (ZERO 2x2 cardinal squares!)
    # -----------------------------------------------------------------------
    L = lambda a, d, b: ME.link_rooms(R, a, d, b)

    # Region 1: misty_dock
    L("ef_misty_dock", "south", "ef_lantern_pier")
    L("ef_misty_dock", "southeast", "ef_salt_tidepool")
    L("ef_misty_dock", "northeast", "ef_fog_boardwalk")
    L("ef_fog_boardwalk", "east", "ef_ferry_causeway")
    L("ef_fog_boardwalk", "northwest", "ef_shore_watch")
    L("ef_ferry_causeway", "northeast", "ef_archway_gate")
    L("ef_archway_gate", "north", "ef_birch_threshold")

    # Region 2: silver_glades (winding paths + clean farming loops, zero 2x2 grids)
    L("ef_birch_threshold", "northeast", "ef_glade_entry")
    L("ef_glade_entry", "north", "ef_birch_bend")
    L("ef_birch_bend", "northeast", "ef_silver_clearing")
    L("ef_silver_clearing", "east", "ef_brook_crossing")
    L("ef_brook_crossing", "southeast", "ef_stepping_stones")
    L("ef_stepping_stones", "southwest", "ef_moss_hollow")  # rewarding dead end
    L("ef_stepping_stones", "east", "ef_fern_trail")
    L("ef_fern_trail", "south", "ef_south_trail")
    L("ef_south_trail", "west", "ef_deer_run")
    L("ef_deer_run", "northwest", "ef_glade_entry")  # closes southern glade loop
    L("ef_silver_clearing", "northwest", "ef_whisper_grove")
    L("ef_whisper_grove", "northeast", "ef_brook_bend")
    L("ef_brook_bend", "east", "ef_fallen_birch")
    L("ef_fallen_birch", "southeast", "ef_mist_ford")
    L("ef_mist_ford", "south", "ef_brook_crossing")  # closes northern brook loop (6-cycle, non-grid)
    L("ef_brook_bend", "north", "ef_silver_knoll")
    L("ef_mist_ford", "northeast", "ef_amber_pool")  # rewarding dead end
    L("ef_fern_trail", "northeast", "ef_loop_junction")

    # Region 3: canopy_bridges (vertical climbs + diagonal rope bridges + watchtower)
    L("ef_silver_knoll", "northeast", "ef_rope_ladder_west")
    L("ef_rope_ladder_west", "up", "ef_west_bough")
    L("ef_west_bough", "northeast", "ef_rope_bridge_north")
    L("ef_rope_bridge_north", "east", "ef_central_canopy")
    L("ef_central_canopy", "down", "ef_ruined_watchtower_base")
    L("ef_ruined_watchtower_base", "west", "ef_fallen_birch")  # ground link back to glades
    L("ef_central_canopy", "up", "ef_ruined_watchtower_top")  # rewarding miniboss dead end
    L("ef_central_canopy", "southeast", "ef_rope_bridge_east")
    L("ef_rope_bridge_east", "east", "ef_east_bough")
    L("ef_east_bough", "northeast", "ef_high_walkway")
    L("ef_high_walkway", "up", "ef_lookout_nest")  # rewarding dead end
    L("ef_high_walkway", "northwest", "ef_mist_perch")
    L("ef_mist_perch", "southwest", "ef_swaying_span")
    L("ef_swaying_span", "west", "ef_central_canopy")  # closes upper canopy loop
    L("ef_east_bough", "southeast", "ef_ivy_parapet")
    L("ef_ivy_parapet", "east", "ef_broken_spire")
    L("ef_broken_spire", "south", "ef_canopy_landing")
    L("ef_canopy_landing", "down", "ef_rope_ladder_east")

    # Region 4: hunter_camps (encampments + traveling fence + loop back to glades)
    L("ef_loop_junction", "east", "ef_camp_trail")
    L("ef_camp_trail", "northeast", "ef_hunter_outpost")
    L("ef_rope_ladder_east", "south", "ef_hunter_outpost")  # connects canopy to hunter camp
    L("ef_hunter_outpost", "east", "ef_fletching_yard")
    L("ef_fletching_yard", "southeast", "ef_silver_forge_tent")
    L("ef_silver_forge_tent", "south", "ef_pavilion_arch")
    L("ef_pavilion_arch", "southwest", "ef_fence_hollow")  # Vespera's safe camp!
    L("ef_hunter_outpost", "south", "ef_arrow_butt")
    L("ef_arrow_butt", "southeast", "ef_elk_rack")
    L("ef_elk_rack", "east", "ef_pavilion_arch")  # closes camp loop
    L("ef_arrow_butt", "southwest", "ef_scout_hearth")
    L("ef_scout_hearth", "west", "ef_briar_shortcut")
    L("ef_briar_shortcut", "northwest", "ef_loop_junction")  # shortcut loop
    L("ef_elk_rack", "down", "ef_moss_cache")  # rewarding miniboss dead end
    L("ef_fletching_yard", "northeast", "ef_east_camp_rim")
    L("ef_east_camp_rim", "southeast", "ef_trophy_glade")
    L("ef_trophy_glade", "south", "ef_patrol_trail")
    L("ef_patrol_trail", "west", "ef_silver_forge_tent")  # closes outer camp loop

    # Region 5: moonwell_sanctum (Moonwell + Noble Patrols + Silverwarden Boss)
    L("ef_patrol_trail", "east", "ef_moon_archway")
    L("ef_moon_archway", "northeast", "ef_silverleaf_walk")
    L("ef_silverleaf_walk", "east", "ef_moonwell_clearing")
    L("ef_moonwell_clearing", "southeast", "ef_reflecting_basin")
    L("ef_moonwell_clearing", "north", "ef_amphitheater_rim")
    L("ef_amphitheater_rim", "northeast", "ef_noble_pavilion")
    L("ef_noble_pavilion", "east", "ef_warden_approach")
    L("ef_warden_approach", "northeast", "ef_silverwarden_glade")  # Boss glade
    L("ef_reflecting_basin", "east", "ef_east_moon_path")
    L("ef_east_moon_path", "north", "ef_ruined_colonnade")
    L("ef_ruined_colonnade", "northwest", "ef_warden_approach")  # closes sanctum loop
    L("ef_ruined_colonnade", "east", "ef_star_terrace")  # rewarding dead end
    L("ef_moonwell_clearing", "southwest", "ef_waterfall_ledge")
    L("ef_waterfall_ledge", "in", "ef_misty_grotto")  # rewarding miniboss dead end
    L("ef_waterfall_ledge", "west", "ef_sanctum_return")
    L("ef_sanctum_return", "southwest", "ef_pavilion_arch")  # smooth return loop to Vespera!

    return R


ROOMS: dict[str, dict[str, Any]] = _build_rooms()


def verify_graph() -> dict[str, Any]:
    return ME.verify_area_graph(sys.modules[__name__])


def ensure_area_merchants(room_objs: dict[str, Any] | None = None) -> int:
    """Idempotently spawn Elf Forest merchants wired into shop_economy."""
    from django.db import transaction
    from evennia.utils.create import create_object
    from evennia.utils.search import search_object_by_tag
    from world import shop_economy as SE

    SE.register_goods()
    created = 0
    room_cat = f"{AREA_ID}_room"
    with transaction.atomic():
        for sid, spec in MERCHANT_SPECS.items():
            rid = spec["room_id"]
            room = (room_objs or {}).get(rid)
            if room is None:
                found_r = search_object_by_tag(rid, category=room_cat)
                room = found_r[0] if found_r else None
            if room is None:
                continue
            existing = search_object_by_tag(sid, category="systems_id")
            if existing:
                npc = existing[0]
                if npc.location != room:
                    npc.location = room
            else:
                npc = create_object(
                    "typeclasses.cityfolk.CityNPC",
                    key=spec["key"],
                    location=room,
                    aliases=list(spec.get("aliases", [])),
                )
                npc.tags.add(sid, category="systems_id")
                created += 1
            npc.key = spec["key"]
            npc.db.desc = spec["desc"]
            npc.db.system_role = "merchant"
            npc.db.system_id = sid
            npc.db.buys = True
            npc.db.sells = [list(x) for x in spec.get("sells", [])]
            npc.db.area_id = AREA_ID
            npc.locks.add("get:false()")
            npc.locks.add("puppet:false()")
    return created


def sync_world(batch_size: int = 40, spawn_mobs: bool = True, spawn_npcs: bool = True) -> dict[str, Any]:
    res = ME.sync_area_world(
        sys.modules[__name__],
        batch_size=batch_size,
        spawn_mobs=spawn_mobs,
        spawn_npcs=spawn_npcs,
    )
    if spawn_npcs:
        res["merchants_created"] = ensure_area_merchants()
    return res
