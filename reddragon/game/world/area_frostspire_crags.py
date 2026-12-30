"""
Frostspire Crags (Levels 22 to 30, 60 non-grid rooms).

Inspired by Islands of Myth's Hyboria Iceworld and Troll Mountainside,
expanded into glacial ridges, blue-ice caverns, twin howling watchtowers,
frost-troll steppes, and a frost-giant summit branching north from Bandit Camp.

Features:
- 5 distinct non-grid sub-zones with dramatic elevation, loops, shortcuts, and dead ends.
- 13 monster species (32,000 to 245,000 XP) with explicit vulnerabilities and
  resistances plus stolen mechanics from Diablo 2, WoW, PoE, and Dark Souls.
- 2 quests, 3 achievements, and non-Gnosis glacial magic loot.

Zero em dashes or en dashes. Metric units.
"""

from __future__ import annotations

from typing import Any

from world import midhigh_engine as ME

AREA_ID = "frostspire_crags"
AREA_NAME = "Frostspire Crags"
LEVEL_RANGE = (22, 30)
ENTRY_ROOM_ID = "fc_rime_trail"
EXTERNAL_ENTRY_ROOM_ID = "io_bandit_camp"
EXTERNAL_ENTRY_KEY = "Bandit Camp"
EXTERNAL_ENTRY_DIR = "north"
EXTERNAL_RETURN_DIR = "south"

REGIONS = {
    "timberline": "The Rime Trail and Timberline",
    "crevasse": "Glacier Crevasse and Blue-Ice Tunnels",
    "watchtowers": "The Howling Watchtowers",
    "steppes": "Frost-Troll Steppes",
    "summit": "The Pale Summit and Spire-Crown",
}


# ---------------------------------------------------------------------------
# 1. Non-Gnosis Loot and Quest Items
# ---------------------------------------------------------------------------

LOOT_ITEMS: dict[str, dict[str, Any]] = {
    "amber_ice_band": {
        "key": "an amber-ice ring",
        "aliases": ["ring", "amber ring", "amber-ice ring"],
        "attrs": {
            "desc": "A pale gold ring set with ancient glacier amber that never fogs with frost.",
            "slot": "finger",
            "item_type": "armor",
            "ac": 5,
            "bonus_con": 3,
            "bonus_hp": 25,
            "resist_cold": 15,
            "value": 980,
        },
    },
    "rime_iron_greataxe": {
        "key": "a rime-iron greataxe",
        "aliases": ["greataxe", "axe", "rime axe"],
        "attrs": {
            "desc": "A frost-tempered two-handed axe whose bearded edge bites deep into heavy shields.",
            "slot": "wield",
            "item_type": "weapon",
            "dmg_min": 26,
            "dmg_max": 44,
            "dmg_type": "cold",
            "bonus_str": 4,
            "value": 1850,
        },
    },
    "storm_valkyr_torc": {
        "key": "a storm-valkyr silver torc",
        "aliases": ["torc", "amulet", "valkyr torc"],
        "attrs": {
            "desc": "Braided silver wire humming with mountain static. It sharpens reflexes in biting wind.",
            "slot": "neck",
            "item_type": "armor",
            "ac": 5,
            "bonus_dex": 4,
            "bonus_int": 3,
            "resist_lightning": 15,
            "value": 1950,
        },
    },
    "glacier_plate_greaves": {
        "key": "glacier-plate greaves",
        "aliases": ["greaves", "leggings", "glacier greaves"],
        "attrs": {
            "desc": "Fluted steel greaves lined with thick snow-bear fleece and etched with footing runes.",
            "slot": "legs",
            "item_type": "armor",
            "ac": 10,
            "bonus_con": 4,
            "bonus_hp": 30,
            "value": 2100,
        },
    },
    "skalds_frost_warhorn": {
        "key": "Skald's frost-iron warhorn",
        "aliases": ["warhorn", "horn", "frost warhorn"],
        "attrs": {
            "desc": "A curved iron horn bound in wolf-hide that carries a deep rallying note across mountain ridges.",
            "slot": "neck",
            "item_type": "armor",
            "ac": 6,
            "bonus_str": 4,
            "bonus_wis": 4,
            "bonus_sp": 35,
            "value": 3400,
        },
    },
    "rime_link_hauberk": {
        "key": "a rime-link hauberk",
        "aliases": ["hauberk", "armor", "rime hauberk"],
        "attrs": {
            "desc": "Double-riveted cold-iron mail forged for giant-kin skirmishers.",
            "slot": "chest",
            "item_type": "armor",
            "ac": 13,
            "bonus_con": 5,
            "bonus_hp": 45,
            "resist_cold": 20,
            "value": 3800,
        },
    },
    "skadis_glacial_prism": {
        "key": "Skadi's glacial prism",
        "aliases": ["prism", "glacial prism", "skadi prism"],
        "attrs": {
            "desc": "A six-sided crystal of eternal blue ice that splits stray arcane light into razor focus.",
            "slot": "offhand",
            "item_type": "armor",
            "ac": 7,
            "bonus_int": 6,
            "bonus_wis": 4,
            "bonus_sp": 55,
            "value": 4900,
        },
    },
    "hoarfrost_longbow": {
        "key": "the Hoarfrost Longbow",
        "aliases": ["longbow", "bow", "hoarfrost bow"],
        "attrs": {
            "desc": "Carved from fossilized mountain yew and strung with sinew that hums in sub-zero gales.",
            "slot": "wield",
            "item_type": "weapon",
            "dmg_min": 30,
            "dmg_max": 52,
            "dmg_type": "cold",
            "bonus_dex": 6,
            "value": 5100,
        },
    },
    "hrimthurs_world_cleaver": {
        "key": "Hrimthur's World-Cleaver",
        "aliases": ["world-cleaver", "cleaver", "greatsword", "hrimthur weapon"],
        "attrs": {
            "desc": "A colossal cold-iron blade notched from centuries of mountain sieges. Frost crawls along every edge.",
            "slot": "wield",
            "item_type": "weapon",
            "dmg_min": 36,
            "dmg_max": 62,
            "dmg_type": "cold",
            "bonus_str": 7,
            "bonus_con": 4,
            "value": 7500,
        },
    },
    "mantle_of_the_pale_summit": {
        "key": "the Mantle of the Pale Summit",
        "aliases": ["mantle", "cloak", "summit mantle"],
        "attrs": {
            "desc": "A heavy white-pelt war cloak clasped with blue glacier-crystal. Blizzards break harmlessly over its shoulders.",
            "slot": "back",
            "item_type": "armor",
            "ac": 12,
            "bonus_con": 6,
            "bonus_wis": 5,
            "bonus_hp": 55,
            "bonus_sp": 40,
            "resist_cold": 30,
            "value": 7800,
        },
    },
    "frost_troll_totem": {
        "key": "a carved frost-troll totem",
        "aliases": ["totem", "troll totem"],
        "attrs": {
            "desc": "A mammoth-ivory fetish lashed with sinew. Scout-Captain Bjorn tracks troll raids with these.",
            "item_type": "quest",
            "value": 110,
        },
    },
    "cracked_summit_rune": {
        "key": "a cracked summit rune-stone",
        "aliases": ["rune-stone", "rune", "summit rune"],
        "attrs": {
            "desc": "A cold-iron tablet etched with giant-kin storm wards. Rune-Carver Astrid needs them to read the summit seals.",
            "item_type": "quest",
            "value": 140,
        },
    },
}


# ---------------------------------------------------------------------------
# 2. Monster Roster (13 species, L22 to L30, 32,000 to 245,000 XP)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    "rime_wolf_alpha": {
        "key": "a rime-wolf alpha",
        "short_name": "rime-wolf alpha",
        "aliases": ["wolf", "alpha", "rime-wolf"],
        "level": 22,
        "max_hp": 1050,
        "dmg_min": 36,
        "dmg_max": 56,
        "xp_reward": 32000,
        "gold_min": 150,
        "gold_max": 240,
        "aggro": True,
        "attack_verb": "savages",
        "vulnerabilities": ["fire", "acid"],
        "resistances": ["cold"],
        "mechanics": ["pack_patrol"],
        "loot_chance": 0.24,
        "loot_pool": ["amber_ice_band"],
        "desc": "A snow-white timberline wolf with icicles matted into its ruff. One sharp bark brings every packmate within earshot.",
    },
    "glacier_stalker": {
        "key": "a glacier stalker",
        "short_name": "glacier stalker",
        "aliases": ["stalker", "glacier stalker"],
        "level": 23,
        "max_hp": 1180,
        "dmg_min": 38,
        "dmg_max": 60,
        "xp_reward": 36000,
        "gold_min": 175,
        "gold_max": 280,
        "aggro": True,
        "attack_verb": "slashes",
        "vulnerabilities": ["fire", "lightning"],
        "resistances": ["cold", "physical"],
        "mechanics": ["ambush_gargoyle"],
        "loot_chance": 0.25,
        "loot_pool": ["amber_ice_band", "storm_valkyr_torc"],
        "desc": "A translucent ice-limbed predator clinging motionless to frozen overhangs until travelers pass underneath.",
    },
    "frost_troll_bruiser": {
        "key": "a frost-troll bruiser",
        "short_name": "frost-troll bruiser",
        "aliases": ["troll", "bruiser", "frost-troll"],
        "level": 24,
        "max_hp": 1420,
        "dmg_min": 42,
        "dmg_max": 66,
        "xp_reward": 42000,
        "gold_min": 210,
        "gold_max": 330,
        "aggro": True,
        "attack_verb": "clubs",
        "vulnerabilities": ["fire", "acid"],
        "resistances": ["cold", "physical"],
        "mechanics": ["poise_break"],
        "max_poise": 135,
        "quest_drop": ("frost_troll_totem", 0.60),
        "loot_chance": 0.27,
        "loot_pool": ["rime_iron_greataxe", "glacier_plate_greaves"],
        "desc": "A three-metre mountain troll coated in blue rime-crust, swinging a mammoth femur wrapped in iron bands.",
    },
    "hoarfrost_shaman": {
        "key": "a hoarfrost shaman",
        "short_name": "hoarfrost shaman",
        "aliases": ["shaman", "hoarfrost shaman"],
        "level": 25,
        "max_hp": 1360,
        "dmg_min": 42,
        "dmg_max": 66,
        "xp_reward": 48000,
        "gold_min": 240,
        "gold_max": 370,
        "aggro": True,
        "attack_verb": "freezes",
        "vulnerabilities": ["fire", "physical"],
        "resistances": ["cold", "psionic"],
        "mechanics": ["fallen_reviver", "ally_heal"],
        "revive_mob_id": "rime_wolf_alpha",
        "loot_chance": 0.28,
        "loot_pool": ["storm_valkyr_torc", "amber_ice_band"],
        "desc": "A bent frost-troll mystic wrapped in snow-owl feathers, chanting to mend wounded kin and summon dead wolves back to the snow.",
    },
    "shatter_wisp": {
        "key": "a shatter wisp",
        "short_name": "shatter wisp",
        "aliases": ["wisp", "shatter wisp"],
        "level": 25,
        "max_hp": 1240,
        "dmg_min": 44,
        "dmg_max": 70,
        "xp_reward": 50000,
        "gold_min": 250,
        "gold_max": 390,
        "aggro": True,
        "attack_verb": "lances",
        "vulnerabilities": ["fire", "holy"],
        "resistances": ["cold", "physical"],
        "mechanics": ["volatile_blood"],
        "loot_chance": 0.28,
        "loot_pool": ["amber_ice_band", "storm_valkyr_torc"],
        "desc": "A spinning core of pressurized glacier crystals that explodes into razor-sharp shrapnel the instant it breaks.",
    },
    "icicle_basilisk": {
        "key": "an icicle basilisk",
        "short_name": "icicle basilisk",
        "aliases": ["basilisk", "icicle basilisk"],
        "level": 26,
        "max_hp": 1520,
        "dmg_min": 46,
        "dmg_max": 72,
        "xp_reward": 55000,
        "gold_min": 275,
        "gold_max": 420,
        "aggro": True,
        "attack_verb": "fangs",
        "vulnerabilities": ["fire", "lightning"],
        "resistances": ["cold", "poison"],
        "mechanics": ["poison_basilisk"],
        "loot_chance": 0.29,
        "loot_pool": ["glacier_plate_greaves", "amber_ice_band"],
        "desc": "A pale frost-scaled reptile whose venom numbs limbs and turns leather brittle in seconds.",
    },
    "storm_valkyr": {
        "key": "a storm valkyr",
        "short_name": "storm valkyr",
        "aliases": ["valkyr", "storm valkyr"],
        "level": 27,
        "max_hp": 1680,
        "dmg_min": 50,
        "dmg_max": 78,
        "xp_reward": 62000,
        "gold_min": 310,
        "gold_max": 480,
        "aggro": True,
        "attack_verb": "impales",
        "vulnerabilities": ["fire", "acid"],
        "resistances": ["cold", "lightning"],
        "mechanics": ["lightning_enchanted", "fear_silence"],
        "quest_drop": ("cracked_summit_rune", 0.65),
        "loot_chance": 0.31,
        "loot_pool": ["storm_valkyr_torc", "rime_iron_greataxe"],
        "desc": "A winged cold-iron sentinel bearing a forked storm-spear. Striking her armor releases white mountain arcs.",
    },
    "rime_colossus": {
        "key": "a rime colossus",
        "short_name": "rime colossus",
        "aliases": ["colossus", "rime colossus", "golem"],
        "level": 27,
        "max_hp": 1920,
        "dmg_min": 52,
        "dmg_max": 80,
        "xp_reward": 68000,
        "gold_min": 340,
        "gold_max": 520,
        "aggro": True,
        "attack_verb": "crushes",
        "vulnerabilities": ["fire", "lightning"],
        "resistances": ["cold", "physical", "poison"],
        "mechanics": ["thorns_aura"],
        "loot_chance": 0.32,
        "loot_pool": ["glacier_plate_greaves", "rime_iron_greataxe"],
        "desc": "A walking spire of jagged blue glacier ice whose razor facets punish every close-quarters blow.",
    },
    "bone_chill_necromancer": {
        "key": "a bone-chill necromancer",
        "short_name": "bone-chill necromancer",
        "aliases": ["necromancer", "bone-chill necromancer"],
        "level": 28,
        "max_hp": 1760,
        "dmg_min": 54,
        "dmg_max": 84,
        "xp_reward": 76000,
        "gold_min": 380,
        "gold_max": 590,
        "aggro": True,
        "attack_verb": "blights",
        "vulnerabilities": ["fire", "holy"],
        "resistances": ["cold", "psionic"],
        "mechanics": ["corpse_exploder", "telegraphed_aoe"],
        "aoe_name": "Grave Blizzard",
        "aoe_element": "cold",
        "loot_chance": 0.34,
        "loot_pool": ["storm_valkyr_torc", "amber_ice_band"],
        "desc": "A frostbitten sorcerer in ragged fur robes who turns frozen corpses into shrapnel bombs and calls down localized blizzards.",
    },
    "wyvern_of_the_crag": {
        "key": "a crag wyvern",
        "short_name": "crag wyvern",
        "aliases": ["wyvern", "crag wyvern", "dragon"],
        "level": 29,
        "max_hp": 2150,
        "dmg_min": 58,
        "dmg_max": 90,
        "xp_reward": 88000,
        "gold_min": 450,
        "gold_max": 700,
        "aggro": True,
        "attack_verb": "rends",
        "vulnerabilities": ["fire", "lightning"],
        "resistances": ["cold", "poison"],
        "mechanics": ["telegraphed_aoe"],
        "aoe_name": "Glacial Gale",
        "aoe_element": "cold",
        "loot_chance": 0.35,
        "loot_pool": ["rime_iron_greataxe", "glacier_plate_greaves"],
        "desc": "A broad-winged mountain wyvern with ice-crusted pinions that can sweep an entire party off a ridge in one freezing downdraft.",
    },
    "frost_giant_skald": {
        "key": "Frost-Giant Skald Ulfrik",
        "short_name": "Frost-Giant Skald Ulfrik",
        "aliases": ["ulfrik", "skald", "frost-giant skald"],
        "level": 29,
        "max_hp": 2950,
        "dmg_min": 62,
        "dmg_max": 96,
        "xp_reward": 115000,
        "gold_min": 620,
        "gold_max": 950,
        "aggro": True,
        "is_miniboss": True,
        "attack_verb": "batters",
        "vulnerabilities": ["fire", "acid"],
        "resistances": ["cold", "psionic"],
        "mechanics": ["fear_silence", "poise_break", "ally_heal"],
        "max_poise": 160,
        "guaranteed_loot": ["skalds_frost_warhorn", "rime_link_hauberk"],
        "desc": "A giant war-chanter wearing double-riveted cold-iron mail and carrying a warhorn loud enough to crack stone.",
    },
    "blizzard_matriarch_skadi": {
        "key": "Blizzard Matriarch Skadi",
        "short_name": "Blizzard Matriarch Skadi",
        "aliases": ["skadi", "matriarch", "blizzard matriarch"],
        "level": 30,
        "max_hp": 3600,
        "dmg_min": 68,
        "dmg_max": 106,
        "xp_reward": 165000,
        "gold_min": 900,
        "gold_max": 1400,
        "aggro": True,
        "is_miniboss": True,
        "attack_verb": "pierces",
        "vulnerabilities": ["fire", "holy"],
        "resistances": ["cold", "lightning"],
        "mechanics": ["lightning_enchanted", "volatile_blood", "telegraphed_aoe"],
        "aoe_name": "Whiteout Tempest",
        "aoe_element": "cold",
        "guaranteed_loot": ["skadis_glacial_prism", "hoarfrost_longbow"],
        "desc": "A tall frost-witch crowned in spinning blue crystals, drawing arrows of solid sleet from a quiver of storm-clouds.",
    },
    "rime_jarl_hrimthur": {
        "key": "Rime-Jarl Hrimthur",
        "short_name": "Rime-Jarl Hrimthur",
        "aliases": ["hrimthur", "jarl", "rime-jarl", "boss"],
        "level": 30,
        "max_hp": 4800,
        "dmg_min": 76,
        "dmg_max": 118,
        "xp_reward": 245000,
        "gold_min": 1400,
        "gold_max": 2200,
        "aggro": True,
        "is_boss": True,
        "attack_verb": "cleaves",
        "vulnerabilities": ["fire", "holy"],
        "resistances": ["cold", "physical", "poison"],
        "mechanics": ["poise_break", "telegraphed_aoe", "thorns_aura", "fallen_reviver"],
        "max_poise": 200,
        "aoe_name": "Summit Avalanche",
        "aoe_element": "cold",
        "revive_mob_id": "shatter_wisp",
        "guaranteed_loot": ["hrimthurs_world_cleaver", "mantle_of_the_pale_summit"],
        "desc": "The towering frost-giant lord of the Pale Summit, cloaked in white war-pelts and gripping World-Cleaver as thunder rolls around his peak.",
    },
}


# ---------------------------------------------------------------------------
# 3. Quests, NPCs, and Achievements
# ---------------------------------------------------------------------------

NPC_SPECS: dict[str, dict[str, Any]] = {
    "scout_captain_bjorn": {
        "key": "Scout-Captain Bjorn",
        "aliases": ["bjorn", "captain", "scout-captain bjorn"],
        "room_id": "fc_hearth_shelter",
        "desc": "A frost-bitten mountain ranger warming his mittens over a peat fire. He tracks frost-troll raids descending from the steppes.",
    },
    "rune_carver_astrid": {
        "key": "Rune-Carver Astrid",
        "aliases": ["astrid", "carver", "rune-carver astrid"],
        "room_id": "fc_watch_post_shelter",
        "desc": "A steady-handed dwarven-trained runemaster chiseling warm-wards onto cold-iron stakes for climbers heading to the Pale Summit.",
    },
}

AREA_QUESTS: dict[str, dict[str, Any]] = {
    "fc_break_the_troll_raid": {
        "title": "Break the Frost-Troll Raid",
        "npc": "scout_captain_bjorn",
        "summary": "Collect 3 carved frost-troll totems from frost-troll bruisers and defeat Frost-Giant Skald Ulfrik atop the East Watchtower.",
        "required_items": {"frost_troll_totem": 3},
        "required_kills": {"frost_giant_skald": 1},
        "xp_reward": 95000,
        "gold_reward": 1900,
        "reward_item": "amber_ice_band",
    },
    "fc_crown_of_the_pale_summit": {
        "title": "Topple the Rime-Jarl",
        "npc": "rune_carver_astrid",
        "summary": "Recover 3 cracked summit rune-stones from storm valkyr and slay Rime-Jarl Hrimthur in his Pale Summit aerie.",
        "required_items": {"cracked_summit_rune": 3},
        "required_kills": {"rime_jarl_hrimthur": 1},
        "xp_reward": 180000,
        "gold_reward": 3500,
        "reward_item": "storm_valkyr_torc",
    },
}

AREA_ACHIEVEMENTS: dict[str, dict[str, Any]] = {
    "frostspire_climber": {
        "name": "Climber of Frostspire Crags",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 10 monsters across Frostspire Crags.",
        "boon": "+5% fire damage against cold-attuned foes",
        "lines": [
            "Where lesser scouts turned back at the timberline, {name} climbed into the teeth of Frostspire Crags.",
            "Valenholm records your grit in frozen ink.",
        ],
    },
    "skadi_and_skald_slayer": {
        "name": "Breaker of the Twin Storms",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Defeat both Frost-Giant Skald Ulfrik and Blizzard Matriarch Skadi.",
        "boon": "+4% lightning and cold resistance",
        "lines": [
            "Both the war-chanter of the watchtowers and the matriarch of the blizzard bowl fell before {name}.",
            "The high passes stand open once more.",
        ],
    },
    "rime_jarl_bane": {
        "name": "Bane of the Rime-Jarl",
        "lifespan": "legendary",
        "tier": "Legendary",
        "issuer": "High Sovereign Valen",
        "how": "Slay Rime-Jarl Hrimthur atop the Pale Summit.",
        "boon": "+3% maximum hit points",
        "lines": [
            "At the roof of the northern crags, {name} broke the winter reign of {foe}.",
            "No storm can erase a feat carved at the Pale Summit.",
        ],
    },
}

ACHIEVEMENT_TRIGGERS: dict[str, dict[str, Any]] = {
    "frostspire_climber": {"type": "total_kills", "count": 10},
    "skadi_and_skald_slayer": {
        "type": "kill_set",
        "mob_ids": ("frost_giant_skald", "blizzard_matriarch_skadi"),
    },
    "rime_jarl_bane": {"type": "kill_mob", "mob_id": "rime_jarl_hrimthur"},
}


# ---------------------------------------------------------------------------
# 4. 60 Non-Grid Rooms (Zero 2x2 Grid Blocks)
# ---------------------------------------------------------------------------

def _build_rooms() -> dict[str, dict[str, Any]]:
    R = ME.make_room
    L = ME.link_rooms
    rooms: dict[str, dict[str, Any]] = {}

    def add(spec):
        rooms[spec["id"]] = spec

    # Sub-zone 1: The Rime Trail and Timberline (12 rooms)
    add(R("fc_rime_trail", "The Rime Trail", "timberline",
          "Frost-stiffened grass gives way to packed snow as a rocky mountain path climbs north out of Bandit Camp. Jagged white peaks pierce the clouds ahead.",
          landmark="Timberline trailhead", elevation=0))
    add(R("fc_frozen_switchback", "Frozen Switchback", "timberline",
          "The trail zigzags up a slate slope glazed with clear melt-ice. Cold pine resin sharpens every breath.",
          mobs=["rime_wolf_alpha"], elevation=1))
    add(R("fc_avalanche_cairn", "The Avalanche Cairn", "timberline",
          "Stacked granite boulders mark the edge of an old snow-slide, hung with frayed wool prayer-ribbons.",
          mobs=["rime_wolf_alpha", "rime_wolf_alpha"], landmark="Prayer-ribbon cairn", elevation=1))
    add(R("fc_hearth_shelter", "Hearth-Stone Shelter", "timberline",
          "A wind-shielded stone lean-to glows with a steady peat fire. Scout-Captain Bjorn keeps warm rations and trail maps here.",
          safe_camp=True, landmark="Peat fire lean-to", elevation=1))
    add(R("fc_pine_windbreak", "Gnarled Pine Windbreak", "timberline",
          "Stunted mountain pines bend permanently southward under relentless gales, forming a dim snowy corridor.",
          mobs=["glacier_stalker"], elevation=2))
    add(R("fc_icicle_overhang", "The Icicle Overhang", "timberline",
          "Spear-thick icicles hang like crystal portcullises from a jutting limestone brow. Claw marks score the frozen dirt below.",
          mobs=["glacier_stalker", "rime_wolf_alpha"], elevation=2))
    add(R("fc_frost_brook_ford", "Frost-Brook Ford", "timberline",
          "Black meltwater rushes beneath a shelf of cracking ice along a shallow boulder ford.",
          mobs=["icicle_basilisk"], elevation=1))
    add(R("fc_hunter_blind", "Abandoned Hunter's Blind", "timberline",
          "Woven spruce boughs hide a quiet perch overlooking the ford, littered with frost-rimed fletching and wolf pelts.",
          mobs=["rime_wolf_alpha"], elevation=2))
    add(R("fc_timberline_ridge", "The Timberline Ridge", "timberline",
          "The last stunted trees die out here, revealing the twin Howling Watchtowers rising from a granite spur to the northwest.",
          mobs=["frost_troll_bruiser"], landmark="Last timberline pines", elevation=2))
    add(R("fc_wolf_den_hollow", "Wolf-Den Hollow", "timberline",
          "A dry limestone pocket carpeted in gnawed elk bones smells strongly of wet fur and winter musk.",
          mobs=["rime_wolf_alpha", "hoarfrost_shaman"], elevation=2))
    add(R("fc_glacier_toe", "Toe of the Blue Glacier", "timberline",
          "A wall of ancient compressed ice grinds slowly down the eastern valley, cracking with low rifle-shot booms.",
          mobs=["shatter_wisp", "glacier_stalker"], landmark="Wall of blue ice", elevation=2))
    add(R("fc_blue_ice_mouth", "Mouth of the Blue-Ice Tunnels", "timberline",
          "A scalloped archway melted into the glacier front exhales frigid blue mist from the crevasse below.",
          mobs=["shatter_wisp"], elevation=2))

    # Sub-zone 2: Glacier Crevasse and Blue-Ice Tunnels (12 rooms)
    add(R("fc_crevasse_descent", "Crevasse Ice-Steps", "crevasse",
          "Chopped footholds spiral down a translucent wall of blue ice into the glacier's quiet heart.",
          mobs=["glacier_stalker"], elevation=0))
    add(R("fc_blue_ice_hall", "The Blue-Ice Hall", "crevasse",
          "Pale daylight diffuses through ten metres of solid ice overhead, turning every weapon blade sapphire.",
          mobs=["shatter_wisp", "rime_colossus"], landmark="Sapphire ice vault", elevation=-1))
    add(R("fc_mammoth_ribs", "Hall of Frozen Mammoth Ribs", "crevasse",
          "Immense prehistoric bones jut halfway out of the glacier wall, preserved intact in clear ice.",
          mobs=["frost_troll_bruiser", "hoarfrost_shaman"], landmark="Preserved mammoth skeleton", elevation=-1))
    add(R("fc_amber_ice_vault", "The Amber-Ice Vault", "crevasse",
          "A pocket of golden glacier amber glows softly at the end of a dead-end gallery, encasing ancient bronze weapons.",
          mobs=["rime_colossus", "shatter_wisp"], landmark="Golden glacier amber", elevation=-1))
    add(R("fc_prism_gallery", "The Prism Gallery", "crevasse",
          "Faceted ice pillars split torchlight into dazzling rainbows that hide lurking stalkers.",
          mobs=["glacier_stalker", "shatter_wisp"], elevation=-1))
    add(R("fc_frozen_waterfall", "The Frozen Waterfall", "crevasse",
          "A twenty-metre cascade hangs frozen mid-plunge, its translucent curtains humming softly in the cold draft.",
          mobs=["icicle_basilisk"], landmark="Frozen subterranean cascade", elevation=-1))
    add(R("fc_subglacial_pool", "Subglacial Brine Pool", "crevasse",
          "An unfrozen black pool steams faintly beside a narrow rim of hoarfrost-covered gravel.",
          mobs=["icicle_basilisk", "shatter_wisp"], hazard="biting_cold", elevation=-1))
    add(R("fc_shatter_chasm", "The Shatter Chasm", "crevasse",
          "A yawning fracture splits the glacier floor, echoing with the groan of shifting ice sheets.",
          mobs=["shatter_wisp", "bone_chill_necromancer"], elevation=-1))
    add(R("fc_ice_bridge_deep", "Deep Ice Arch", "crevasse",
          "A slender natural bridge of solid blue ice spans the chasm, worn smooth by giant footsteps.",
          mobs=["rime_colossus"], elevation=-1))
    add(R("fc_frost_ossuary", "The Frost-Locked Ossuary", "crevasse",
          "Frozen explorers and mountain raiders sit entombed in clear alcoves, their weapons still clutched in stiff gauntlets.",
          mobs=["bone_chill_necromancer", "shatter_wisp"], elevation=-1))
    add(R("fc_steam_chimney", "Geothermal Steam Chimney", "crevasse",
          "Warm volcanic vapor rises up a natural stone flue, carving a climbing shortcut straight up to the Frost-Troll Steppes.",
          mobs=["frost_troll_bruiser"], landmark="Warm steam flue", elevation=0))
    add(R("fc_glacier_exit_ramp", "Upper Glacier Exit Ramp", "crevasse",
          "A sloped tunnel of ribbed ice ascends back into blinding mountain snow near the watchtower spur.",
          mobs=["glacier_stalker", "rime_wolf_alpha"], elevation=1))

    # Sub-zone 3: The Howling Watchtowers (12 rooms)
    add(R("fc_west_tower_base", "Base of the West Watchtower", "watchtowers",
          "Thick granite blocks mortared with iron cramps resist the mountain gale. A barred timber door hangs off one hinge.",
          mobs=["frost_troll_bruiser", "rime_wolf_alpha"], elevation=2))
    add(R("fc_garrison_kennel", "Frozen Garrison Kennel", "watchtowers",
          "Snapped iron leashes dangle from stone rings in a snow-drifted courtyard beside the western tower.",
          mobs=["rime_wolf_alpha", "rime_wolf_alpha"], elevation=2))
    add(R("fc_frozen_armory", "The Ice-Sealed Armory", "watchtowers",
          "Racks of cold-iron spears and frost-bitten shields line a vaulted storeroom behind a battered portcullis.",
          mobs=["rime_colossus"], elevation=2))
    add(R("fc_west_tower_mid", "West Watchtower Mid-Tier", "watchtowers",
          "Wind howls through narrow arrow slits, piling snowdrifts across an old stone hearth.",
          mobs=["storm_valkyr"], elevation=3))
    add(R("fc_west_tower_parapet", "West Watchtower Parapet", "watchtowers",
          "Rime-coated battlements overlook the entire timberline valley. Heavy iron chains span eastward to the twin tower.",
          mobs=["storm_valkyr", "glacier_stalker"], landmark="Rime-coated battlements", elevation=4))
    add(R("fc_chain_span", "The Howling Chain-Span", "watchtowers",
          "Frost-slick oak planks bounce between twin iron cables above a dizzying granite gorge.",
          mobs=["storm_valkyr"], landmark="Gorge chain-bridge", elevation=4))
    add(R("fc_east_tower_parapet", "East Watchtower Parapet", "watchtowers",
          "Banners of wolf-hide snap violently in the gale around Frost-Giant Skald Ulfrik, who chants beside a bronze war-brazier.",
          mobs=["frost_giant_skald"], landmark="Giant war-brazier", elevation=4))
    add(R("fc_signal_pyre", "The High Signal Pyre", "watchtowers",
          "An iron watch-cage atop the eastern spire holds oil-soaked timber ready to warn the lowlands of giant raids.",
          mobs=["wyvern_of_the_crag"], elevation=5))
    add(R("fc_east_tower_mid", "East Watchtower Mid-Tier", "watchtowers",
          "Carved giant runes glow faint blue along the lintels of this circular guardroom.",
          mobs=["frost_troll_bruiser", "hoarfrost_shaman"], elevation=3))
    add(R("fc_east_tower_base", "Base of the East Watchtower", "watchtowers",
          "Heavy stone arches open toward a sheltered wind-tunnel and the high boulder plateau of the steppes.",
          mobs=["frost_troll_bruiser"], elevation=2))
    add(R("fc_wind_tunnel_walk", "The Wind-Tunnel Walk", "watchtowers",
          "A covered stone gallery shields travelers from crosswinds while linking the eastern tower to the rune-carver's camp.",
          mobs=["glacier_stalker"], elevation=2))
    add(R("fc_watch_post_shelter", "Astrid's Rune-Carved Post", "watchtowers",
          "Glowing warm-wards hammered into the floorboards keep this small stone chamber dry and calm. Rune-Carver Astrid works here.",
          safe_camp=True, landmark="Warm-ward floor", elevation=2))

    # Sub-zone 4: Frost-Troll Steppes (12 rooms)
    add(R("fc_boulder_plateau", "The Boulder Plateau", "steppes",
          "Wind-scoured granite slabs break through waist-deep snowdrifts across an exposed high shelf.",
          mobs=["frost_troll_bruiser", "rime_wolf_alpha"], elevation=3))
    add(R("fc_troll_midden", "Frost-Troll Midden", "steppes",
          "Piles of splintered wagon wheels, frozen elk carcasses, and bent shields mark a troll raiding camp.",
          mobs=["frost_troll_bruiser", "hoarfrost_shaman"], elevation=3))
    add(R("fc_mammoth_boneyard", "The Mammoth Boneyard", "steppes",
          "Curved tusks three metres long jut from the snow like bleached ribs of a sunken ship.",
          mobs=["bone_chill_necromancer", "frost_troll_bruiser"], landmark="Towering mammoth tusks", elevation=3))
    add(R("fc_hot_spring_hollow", "The Hot-Spring Hollow", "steppes",
          "Mineral-rich thermal pools steam against the snow, fed by the geothermal chimney rising from the glacier below.",
          mobs=["icicle_basilisk"], landmark="Steaming thermal pools", elevation=3))
    add(R("fc_rime_monolith", "The Rime Monolith", "steppes",
          "A single six-metre obelisk of black basalt stands cased in clear ice, humming with ancient giant wards.",
          mobs=["rime_colossus", "storm_valkyr"], landmark="Ice-cased black obelisk", elevation=3))
    add(R("fc_shaman_circle", "The Hoarfrost Shaman Circle", "steppes",
          "Twelve ivory totems encircle a frozen fire-pit where frost-troll mystics bind winter spirits.",
          mobs=["hoarfrost_shaman", "hoarfrost_shaman", "frost_troll_bruiser"], elevation=3))
    add(R("fc_frozen_scree", "Slope of Frozen Scree", "steppes",
          "Loose slate shards locked in black ice make every footstep loud enough to wake predators.",
          mobs=["glacier_stalker", "icicle_basilisk"], elevation=3))
    add(R("fc_basilisk_warren", "The Basilisk Warren", "steppes",
          "Cracked stone burrows exude a sharp chemical tang where icicle basilisks hoard frozen prey.",
          mobs=["icicle_basilisk", "icicle_basilisk"], elevation=3))
    add(R("fc_cliff_ledge_north", "Northern Cliff Ledge", "steppes",
          "A breathless shelf hugs the northern cliff face, offering a sweeping view of the Blizzard Bowl.",
          mobs=["wyvern_of_the_crag"], elevation=4))
    add(R("fc_blizzard_bowl", "The Blizzard Bowl", "steppes",
          "A natural amphitheater of blue ice traps a permanent howling whiteout around Blizzard Matriarch Skadi.",
          mobs=["blizzard_matriarch_skadi"], landmark="Perpetual whiteout bowl", elevation=4))
    add(R("fc_glacial_moraine", "The Glacial Moraine", "steppes",
          "A jumbled ridge of boulders pushed up by the glacier funnels climbers toward the Pale Summit gates.",
          mobs=["rime_colossus", "bone_chill_necromancer"], elevation=4))
    add(R("fc_spire_approach", "Approach to the Pale Summit", "steppes",
          "Twin giant-carved stone braziers mark the final climb toward the obsidian-ice gates of the summit.",
          mobs=["storm_valkyr", "frost_troll_bruiser"], elevation=4))

    # Sub-zone 5: The Pale Summit and Spire-Crown (12 rooms)
    add(R("fc_obsidian_ice_gate", "The Obsidian-Ice Gate", "summit",
          "Colossal slabs of black stone fused with permanent blue glacier ice frame the entrance to Rime-Jarl Hrimthur's domain.",
          mobs=["rime_colossus", "storm_valkyr"], landmark="Obsidian-ice monoliths", elevation=5))
    add(R("fc_razor_ridge_west", "Western Razor Ridge", "summit",
          "A knife-edge granite crest drops away into cloud-filled chasms on both sides. Wind tears at cloaks with vicious force.",
          mobs=["storm_valkyr", "wyvern_of_the_crag"], hazard="gale_wind", elevation=5))
    add(R("fc_razor_ridge_east", "Eastern Razor Ridge", "summit",
          "Frost-rimed iron chains bolted to the rock steady climbers crossing the exposed eastern crest.",
          mobs=["bone_chill_necromancer", "shatter_wisp"], elevation=5))
    add(R("fc_storm_altar", "The Storm-Crowned Altar", "summit",
          "Static electricity crackles around a flat slab of iron-veined stone struck repeatedly by mountain lightning.",
          mobs=["storm_valkyr", "storm_valkyr"], landmark="Lightning-scarred altar", elevation=5))
    add(R("fc_valkyr_roost", "The Valkyr Roost", "summit",
          "A high stone gallery overlooks the summit gates, lined with spear-racks and wind-chimes of cold iron.",
          mobs=["storm_valkyr", "wyvern_of_the_crag"], elevation=6))
    add(R("fc_wyvern_eyrie", "Crag Wyvern Eyrie", "summit",
          "A saucer-shaped nest of splintered pines and frozen bones perches on the highest western crag.",
          mobs=["wyvern_of_the_crag", "wyvern_of_the_crag"], elevation=6))
    add(R("fc_hall_of_hoarfrost", "Hall of Hoarfrost", "summit",
          "Pillars carved to resemble frozen pines support a high vaulted roof glittering with crystal frost.",
          mobs=["rime_colossus", "hoarfrost_shaman"], elevation=5))
    add(R("fc_frozen_feast_hall", "The Giant's Feast Hall", "summit",
          "Long stone tables set with iron flagons big as buckets surround a sunken hearth filled with blue witch-ice.",
          mobs=["frost_troll_bruiser", "bone_chill_necromancer"], landmark="Giant stone feast tables", elevation=5))
    add(R("fc_jarls_trophy_vault", "The Jarl's Trophy Vault", "summit",
          "Captured standards, frost-locked chests, and dragon-bone horns fill a guarded alcove off the feast hall.",
          mobs=["rime_colossus", "storm_valkyr"], elevation=5))
    add(R("fc_summit_stairs", "Stairs of the Pale Summit", "summit",
          "Broad ice-glazed steps ascend into the open storm clouds where thunder rolls directly overhead.",
          mobs=["storm_valkyr", "rime_colossus"], elevation=6))
    add(R("fc_rime_jarl_aerie", "Aerie of the Rime-Jarl", "summit",
          "An open circular crown of black granite ringed by howling gales. Rime-Jarl Hrimthur rises from his glacier throne, World-Cleaver gleaming with bitter frost.",
          mobs=["rime_jarl_hrimthur"], landmark="Glacier summit throne", elevation=7))
    add(R("fc_world_edge_overlook", "The World-Edge Overlook", "summit",
          "Behind the throne, the mountain drops sheer into a sea of white clouds stretching to the distant horizon.",
          mobs=["wyvern_of_the_crag"], landmark="Cloud-sea horizon", elevation=7))

    # --- Exits (zero 2x2 cardinal squares!) ---
    # Sub-zone 1 (Timberline)
    L(rooms, "fc_rime_trail", "north", "fc_frozen_switchback")
    L(rooms, "fc_frozen_switchback", "northeast", "fc_avalanche_cairn")
    L(rooms, "fc_avalanche_cairn", "east", "fc_hearth_shelter")
    L(rooms, "fc_hearth_shelter", "southeast", "fc_frost_brook_ford")
    L(rooms, "fc_frost_brook_ford", "east", "fc_hunter_blind")
    L(rooms, "fc_hearth_shelter", "north", "fc_pine_windbreak")
    L(rooms, "fc_pine_windbreak", "northwest", "fc_icicle_overhang")
    L(rooms, "fc_icicle_overhang", "west", "fc_timberline_ridge")
    L(rooms, "fc_timberline_ridge", "southwest", "fc_avalanche_cairn")
    L(rooms, "fc_timberline_ridge", "west", "fc_wolf_den_hollow")
    L(rooms, "fc_pine_windbreak", "east", "fc_glacier_toe")
    L(rooms, "fc_glacier_toe", "north", "fc_blue_ice_mouth")

    # Sub-zone 2 (Glacier Crevasse)
    L(rooms, "fc_blue_ice_mouth", "down", "fc_crevasse_descent")
    L(rooms, "fc_crevasse_descent", "north", "fc_blue_ice_hall")
    L(rooms, "fc_blue_ice_hall", "east", "fc_mammoth_ribs")
    L(rooms, "fc_mammoth_ribs", "southeast", "fc_amber_ice_vault")
    L(rooms, "fc_mammoth_ribs", "north", "fc_prism_gallery")
    L(rooms, "fc_prism_gallery", "west", "fc_frozen_waterfall")
    L(rooms, "fc_frozen_waterfall", "southwest", "fc_blue_ice_hall")
    L(rooms, "fc_frozen_waterfall", "north", "fc_subglacial_pool")
    L(rooms, "fc_subglacial_pool", "east", "fc_shatter_chasm")
    L(rooms, "fc_shatter_chasm", "east", "fc_frost_ossuary")
    L(rooms, "fc_shatter_chasm", "north", "fc_ice_bridge_deep")
    L(rooms, "fc_ice_bridge_deep", "up", "fc_steam_chimney")
    L(rooms, "fc_ice_bridge_deep", "west", "fc_glacier_exit_ramp")

    # Sub-zone 3 (Howling Watchtowers)
    L(rooms, "fc_timberline_ridge", "north", "fc_west_tower_base")
    L(rooms, "fc_glacier_exit_ramp", "west", "fc_east_tower_base")
    L(rooms, "fc_west_tower_base", "west", "fc_garrison_kennel")
    L(rooms, "fc_garrison_kennel", "north", "fc_frozen_armory")
    L(rooms, "fc_west_tower_base", "up", "fc_west_tower_mid")
    L(rooms, "fc_west_tower_mid", "up", "fc_west_tower_parapet")
    L(rooms, "fc_west_tower_parapet", "east", "fc_chain_span")
    L(rooms, "fc_chain_span", "east", "fc_east_tower_parapet")
    L(rooms, "fc_east_tower_parapet", "up", "fc_signal_pyre")
    L(rooms, "fc_east_tower_parapet", "down", "fc_east_tower_mid")
    L(rooms, "fc_east_tower_mid", "down", "fc_east_tower_base")
    L(rooms, "fc_east_tower_base", "south", "fc_wind_tunnel_walk")
    L(rooms, "fc_wind_tunnel_walk", "west", "fc_watch_post_shelter")

    # Sub-zone 4 (Frost-Troll Steppes)
    L(rooms, "fc_east_tower_base", "north", "fc_boulder_plateau")
    L(rooms, "fc_steam_chimney", "up", "fc_hot_spring_hollow")
    L(rooms, "fc_boulder_plateau", "northeast", "fc_troll_midden")
    L(rooms, "fc_troll_midden", "east", "fc_mammoth_boneyard")
    L(rooms, "fc_mammoth_boneyard", "south", "fc_hot_spring_hollow")
    L(rooms, "fc_boulder_plateau", "west", "fc_rime_monolith")
    L(rooms, "fc_rime_monolith", "north", "fc_shaman_circle")
    L(rooms, "fc_shaman_circle", "east", "fc_troll_midden")
    L(rooms, "fc_shaman_circle", "northwest", "fc_frozen_scree")
    L(rooms, "fc_frozen_scree", "west", "fc_basilisk_warren")
    L(rooms, "fc_frozen_scree", "north", "fc_cliff_ledge_north")
    L(rooms, "fc_cliff_ledge_north", "east", "fc_blizzard_bowl")
    L(rooms, "fc_blizzard_bowl", "southeast", "fc_glacial_moraine")
    L(rooms, "fc_mammoth_boneyard", "north", "fc_glacial_moraine")
    L(rooms, "fc_glacial_moraine", "north", "fc_spire_approach")

    # Sub-zone 5 (Pale Summit)
    L(rooms, "fc_spire_approach", "north", "fc_obsidian_ice_gate")
    L(rooms, "fc_obsidian_ice_gate", "northwest", "fc_razor_ridge_west")
    L(rooms, "fc_razor_ridge_west", "up", "fc_valkyr_roost")
    L(rooms, "fc_valkyr_roost", "west", "fc_wyvern_eyrie")
    L(rooms, "fc_razor_ridge_west", "north", "fc_storm_altar")
    L(rooms, "fc_obsidian_ice_gate", "northeast", "fc_razor_ridge_east")
    L(rooms, "fc_razor_ridge_east", "north", "fc_hall_of_hoarfrost")
    L(rooms, "fc_storm_altar", "east", "fc_hall_of_hoarfrost")
    L(rooms, "fc_hall_of_hoarfrost", "north", "fc_frozen_feast_hall")
    L(rooms, "fc_frozen_feast_hall", "east", "fc_jarls_trophy_vault")
    L(rooms, "fc_frozen_feast_hall", "up", "fc_summit_stairs")
    L(rooms, "fc_summit_stairs", "up", "fc_rime_jarl_aerie")
    L(rooms, "fc_rime_jarl_aerie", "north", "fc_world_edge_overlook")

    return rooms


ROOMS = _build_rooms()


def verify_graph() -> dict[str, Any]:
    import sys
    return ME.verify_area_graph(sys.modules[__name__])


def sync_world(batch_size: int = 40, spawn_mobs: bool = True, spawn_npcs: bool = True) -> dict[str, Any]:
    import sys
    return ME.sync_area_world(
        sys.modules[__name__],
        batch_size=batch_size,
        spawn_mobs=spawn_mobs,
        spawn_npcs=spawn_npcs,
    )


ME.register_area_achievements(__import__(__name__, fromlist=["*"]))
