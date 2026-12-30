"""
The Drowned Reliquary (Levels 18 to 26, 58 non-grid rooms).

Inspired by Islands of Myth's Underwater Madesco City and sunken shrines,
expanded into a flooded coastal cathedral, barnacle catacombs, twin bell-towers,
and abyssal chancel branching south from Bandit Camp.

Features:
- 5 distinct non-grid sub-zones with vertical tiers, loops, shortcuts, and dead ends.
- 12 monster species (18,000 to 155,000 XP) with explicit vulnerabilities and
  resistances plus stolen mechanics from Diablo 2, WoW, PoE, and Dark Souls.
- 2 quests, 3 achievements, and non-Gnosis tidal/abyssal magic loot.

Zero em dashes or en dashes. Metric units.
"""

from __future__ import annotations

from typing import Any

from world import midhigh_engine as ME

AREA_ID = "drowned_reliquary"
AREA_NAME = "The Drowned Reliquary"
LEVEL_RANGE = (18, 26)
ENTRY_ROOM_ID = "dr_salt_stair"
EXTERNAL_ENTRY_ROOM_ID = "io_bandit_camp"
EXTERNAL_ENTRY_KEY = "Bandit Camp"
EXTERNAL_ENTRY_DIR = "south"
EXTERNAL_RETURN_DIR = "north"

REGIONS = {
    "sea_gate": "The Salt Stair and Sea-Gate",
    "nave": "The Flooded Nave",
    "catacombs": "Barnacle Catacombs",
    "belfries": "The Bell-Tower Spires",
    "chancel": "The Abyssal Chancel",
}


# ---------------------------------------------------------------------------
# 1. Non-Gnosis Loot and Quest Items
# ---------------------------------------------------------------------------

LOOT_ITEMS: dict[str, dict[str, Any]] = {
    "brine_pearl_ring": {
        "key": "a brine-pearl ring",
        "aliases": ["ring", "pearl ring", "brine-pearl ring"],
        "attrs": {
            "desc": "A tarnished silver band holding a grey sea-pearl that hums softly when tides shift.",
            "slot": "finger",
            "item_type": "armor",
            "ac": 4,
            "bonus_wis": 3,
            "bonus_sp": 20,
            "resist_cold": 12,
            "value": 640,
        },
    },
    "coral_spined_buckler": {
        "key": "a coral-spined buckler",
        "aliases": ["buckler", "shield", "coral buckler"],
        "attrs": {
            "desc": "Hardened reef-coral riveted over bronze. Razor polyps bristle along its outer rim.",
            "slot": "offhand",
            "item_type": "armor",
            "ac": 8,
            "bonus_con": 3,
            "bonus_hp": 25,
            "value": 1050,
        },
    },
    "abyssal_templar_blade": {
        "key": "an abyssal templar longsword",
        "aliases": ["longsword", "sword", "templar blade"],
        "attrs": {
            "desc": "A salt-pitted steel blade etched with wave-prayers. Water beads off its keen edge without leaving rust.",
            "slot": "wield",
            "item_type": "weapon",
            "dmg_min": 20,
            "dmg_max": 34,
            "dmg_type": "cold",
            "bonus_str": 3,
            "value": 1250,
        },
    },
    "tide_singer_amulet": {
        "key": "a tide-singer silver amulet",
        "aliases": ["amulet", "tide amulet", "silver amulet"],
        "attrs": {
            "desc": "A miniature bronze bell hung on a salt-washed chain. It steadies a caster's voice against silencing magic.",
            "slot": "neck",
            "item_type": "armor",
            "ac": 3,
            "bonus_int": 3,
            "bonus_wis": 3,
            "bonus_sp": 24,
            "value": 1180,
        },
    },
    "veressas_bell_charm": {
        "key": "Veressa's resonance bell-charm",
        "aliases": ["bell-charm", "charm", "veressa charm"],
        "attrs": {
            "desc": "A tuned bronze chime taken from Cantor Veressa. Every spell cast nearby rings with crisp harmonic clarity.",
            "slot": "neck",
            "item_type": "armor",
            "ac": 5,
            "bonus_int": 4,
            "bonus_wis": 4,
            "bonus_sp": 35,
            "value": 2400,
        },
    },
    "choir_silk_vestments": {
        "key": "choir-silk vestments",
        "aliases": ["vestments", "robe", "choir vestments"],
        "attrs": {
            "desc": "Water-repellent sea-silk robes embroidered with silver musical staves.",
            "slot": "chest",
            "item_type": "armor",
            "ac": 9,
            "bonus_wis": 5,
            "bonus_sp": 30,
            "resist_cold": 18,
            "value": 2550,
        },
    },
    "thalassors_brine_halberd": {
        "key": "Thalassor's brine-forged halberd",
        "aliases": ["halberd", "brine halberd", "thalassor halberd"],
        "attrs": {
            "desc": "A towering polearm forged from pressure-tempered bronze and whalebone, heavy enough to cleave plate.",
            "slot": "wield",
            "item_type": "weapon",
            "dmg_min": 28,
            "dmg_max": 48,
            "dmg_type": "cold",
            "bonus_str": 5,
            "bonus_con": 3,
            "value": 4200,
        },
    },
    "crown_of_the_sunken_choir": {
        "key": "the Crown of the Sunken Choir",
        "aliases": ["crown", "sunken crown", "choir crown"],
        "attrs": {
            "desc": "A salt-encrusted silver circlet set with luminous trench pearls. Its cold light pierces the deepest gloom.",
            "slot": "head",
            "item_type": "armor",
            "ac": 10,
            "bonus_int": 5,
            "bonus_wis": 5,
            "bonus_sp": 45,
            "resist_cold": 25,
            "value": 4600,
        },
    },
    "tarnished_bell_clapper": {
        "key": "a tarnished bronze bell-clapper",
        "aliases": ["clapper", "bell-clapper"],
        "attrs": {
            "desc": "A heavy bronze striker snapped from a haunted belfry. Bell-Keeper Tomas collects them to quiet the spires.",
            "item_type": "quest",
            "value": 75,
        },
    },
    "salted_hymn_plate": {
        "key": "a salted hymn plate",
        "aliases": ["hymn plate", "plate"],
        "attrs": {
            "desc": "An engraved lead sheet preserving the lost liturgy of the drowned cathedral. Diver-Scholar Maren needs these.",
            "item_type": "quest",
            "value": 90,
        },
    },
}


# ---------------------------------------------------------------------------
# 2. Monster Roster (12 species, L18 to L26, 18,000 to 155,000 XP)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    "tide_ghoul": {
        "key": "a tide ghoul",
        "short_name": "tide ghoul",
        "aliases": ["ghoul", "tide ghoul"],
        "level": 18,
        "max_hp": 650,
        "dmg_min": 26,
        "dmg_max": 42,
        "xp_reward": 18000,
        "gold_min": 85,
        "gold_max": 145,
        "aggro": True,
        "attack_verb": "claws",
        "vulnerabilities": ["holy", "fire"],
        "resistances": ["cold", "poison"],
        "mechanics": ["volatile_blood"],
        "loot_chance": 0.24,
        "loot_pool": ["brine_pearl_ring"],
        "desc": "A bloated, seawater-bleached corpse swollen with pressurized acidic brine. Striking the killing blow guarantees a messy splash.",
    },
    "barnacle_stalker": {
        "key": "a barnacle stalker",
        "short_name": "barnacle stalker",
        "aliases": ["stalker", "barnacle stalker"],
        "level": 19,
        "max_hp": 740,
        "dmg_min": 29,
        "dmg_max": 46,
        "xp_reward": 20000,
        "gold_min": 95,
        "gold_max": 160,
        "aggro": True,
        "attack_verb": "ambushes",
        "vulnerabilities": ["lightning", "acid"],
        "resistances": ["physical", "cold"],
        "mechanics": ["ambush_gargoyle"],
        "loot_chance": 0.25,
        "loot_pool": ["coral_spined_buckler", "brine_pearl_ring"],
        "desc": "A crustacean predator disguised under a crust of cathedral stone and white barnacles. It drops from arches onto passing shoulders.",
    },
    "choir_siren": {
        "key": "a choir siren",
        "short_name": "choir siren",
        "aliases": ["siren", "choir siren"],
        "level": 20,
        "max_hp": 810,
        "dmg_min": 31,
        "dmg_max": 48,
        "xp_reward": 23000,
        "gold_min": 115,
        "gold_max": 185,
        "aggro": True,
        "attack_verb": "shrieks at",
        "vulnerabilities": ["physical", "lightning"],
        "resistances": ["psionic", "cold"],
        "mechanics": ["fear_silence"],
        "loot_chance": 0.27,
        "loot_pool": ["tide_singer_amulet", "brine_pearl_ring"],
        "desc": "A translucent drowned chorister trailing wet sea-silk. Its high note rattles teeth and cuts spells off mid-chant.",
    },
    "drowned_acolyte": {
        "key": "a drowned acolyte",
        "short_name": "drowned acolyte",
        "aliases": ["acolyte", "drowned acolyte"],
        "level": 20,
        "max_hp": 840,
        "dmg_min": 30,
        "dmg_max": 48,
        "xp_reward": 24500,
        "gold_min": 120,
        "gold_max": 195,
        "aggro": True,
        "attack_verb": "scourges",
        "vulnerabilities": ["holy", "fire"],
        "resistances": ["cold", "poison"],
        "mechanics": ["ally_heal"],
        "quest_drop": ("salted_hymn_plate", 0.55),
        "loot_chance": 0.27,
        "loot_pool": ["tide_singer_amulet", "brine_pearl_ring"],
        "desc": "A sodden priest clutching a salt-crusted prayer rod, tirelessly knitting the torn flesh of nearby undead.",
    },
    "coral_golem": {
        "key": "a coral golem",
        "short_name": "coral golem",
        "aliases": ["golem", "coral golem"],
        "level": 21,
        "max_hp": 980,
        "dmg_min": 34,
        "dmg_max": 52,
        "xp_reward": 27000,
        "gold_min": 135,
        "gold_max": 220,
        "aggro": True,
        "attack_verb": "batters",
        "vulnerabilities": ["acid", "lightning"],
        "resistances": ["physical", "cold", "poison"],
        "mechanics": ["thorns_aura"],
        "loot_chance": 0.28,
        "loot_pool": ["coral_spined_buckler", "abyssal_templar_blade"],
        "desc": "A lumbering statue grown thick with razor-edged staghorn coral. Bare fists and swords alike come away bleeding.",
    },
    "brine_basilisk": {
        "key": "a brine basilisk",
        "short_name": "brine basilisk",
        "aliases": ["basilisk", "brine basilisk"],
        "level": 22,
        "max_hp": 1040,
        "dmg_min": 36,
        "dmg_max": 56,
        "xp_reward": 31000,
        "gold_min": 150,
        "gold_max": 240,
        "aggro": True,
        "attack_verb": "bites",
        "vulnerabilities": ["fire", "lightning"],
        "resistances": ["poison", "cold"],
        "mechanics": ["poison_basilisk"],
        "loot_chance": 0.29,
        "loot_pool": ["brine_pearl_ring", "coral_spined_buckler"],
        "desc": "A sea-green reptilian horror paddling through flooded aisles, spitting caustic brine-venom that eats through leather and mail.",
    },
    "abyssal_templar": {
        "key": "an abyssal templar",
        "short_name": "abyssal templar",
        "aliases": ["templar", "knight", "abyssal templar"],
        "level": 23,
        "max_hp": 1220,
        "dmg_min": 40,
        "dmg_max": 62,
        "xp_reward": 35000,
        "gold_min": 175,
        "gold_max": 280,
        "aggro": True,
        "attack_verb": "cleaves",
        "vulnerabilities": ["lightning", "holy"],
        "resistances": ["physical", "cold"],
        "mechanics": ["poise_break"],
        "max_poise": 125,
        "loot_chance": 0.30,
        "loot_pool": ["abyssal_templar_blade", "coral_spined_buckler"],
        "desc": "A towering drowned paladin sealed in riveted bronze diving plate. Its steady stance holds until heavy blows shatter its poise.",
    },
    "bell_wraith": {
        "key": "a bell wraith",
        "short_name": "bell wraith",
        "aliases": ["wraith", "bell wraith"],
        "level": 23,
        "max_hp": 1160,
        "dmg_min": 40,
        "dmg_max": 64,
        "xp_reward": 38000,
        "gold_min": 190,
        "gold_max": 300,
        "aggro": True,
        "attack_verb": "shocks",
        "vulnerabilities": ["holy", "fire"],
        "resistances": ["physical", "cold", "lightning"],
        "mechanics": ["lightning_enchanted"],
        "quest_drop": ("tarnished_bell_clapper", 0.65),
        "loot_chance": 0.31,
        "loot_pool": ["tide_singer_amulet", "brine_pearl_ring"],
        "desc": "A storm-charged apparition bound to bronze bell-chains. Every strike against it rings a blinding arc of static.",
    },
    "carrion_eel_brood": {
        "key": "a carrion eel brood",
        "short_name": "carrion eel brood",
        "aliases": ["eel", "eels", "brood", "carrion eel"],
        "level": 24,
        "max_hp": 1280,
        "dmg_min": 42,
        "dmg_max": 66,
        "xp_reward": 42000,
        "gold_min": 210,
        "gold_max": 330,
        "aggro": True,
        "attack_verb": "tears into",
        "vulnerabilities": ["lightning", "fire"],
        "resistances": ["cold", "poison"],
        "mechanics": ["corpse_exploder", "pack_patrol"],
        "loot_chance": 0.32,
        "loot_pool": ["abyssal_templar_blade", "coral_spined_buckler"],
        "desc": "A knot of pale abyssal eels hunting in packs through the flooded vaults, bursting any nearby corpse in a necrotic cloud.",
    },
    "trench_leviathan_spawn": {
        "key": "a trench leviathan spawn",
        "short_name": "trench leviathan spawn",
        "aliases": ["leviathan", "spawn", "trench leviathan"],
        "level": 25,
        "max_hp": 1520,
        "dmg_min": 46,
        "dmg_max": 72,
        "xp_reward": 48000,
        "gold_min": 245,
        "gold_max": 380,
        "aggro": True,
        "attack_verb": "slams",
        "vulnerabilities": ["lightning", "acid"],
        "resistances": ["cold", "physical"],
        "mechanics": ["telegraphed_aoe"],
        "aoe_name": "Tidal Crush",
        "aoe_element": "cold",
        "loot_chance": 0.34,
        "loot_pool": ["abyssal_templar_blade", "tide_singer_amulet"],
        "desc": "A young sea-serpent coiled around sunken pillars, rearing high before slamming a crushing wave across the whole chamber.",
    },
    "cantor_veressa": {
        "key": "Cantor Veressa",
        "short_name": "Cantor Veressa",
        "aliases": ["veressa", "cantor", "cantor veressa"],
        "level": 25,
        "max_hp": 2300,
        "dmg_min": 50,
        "dmg_max": 78,
        "xp_reward": 82000,
        "gold_min": 450,
        "gold_max": 700,
        "aggro": True,
        "is_miniboss": True,
        "attack_verb": "smites",
        "vulnerabilities": ["holy", "physical"],
        "resistances": ["psionic", "cold"],
        "mechanics": ["fear_silence", "ally_heal", "telegraphed_aoe"],
        "aoe_name": "Sonic Bell-Toll",
        "aoe_element": "psionic",
        "guaranteed_loot": ["veressas_bell_charm", "choir_silk_vestments"],
        "desc": "The drowned choir-mistress floating beneath the northern bell-crown, conducting phantom voices with a bronze baton.",
    },
    "archdeacon_thalassor": {
        "key": "Archdeacon Thalassor",
        "short_name": "Archdeacon Thalassor",
        "aliases": ["thalassor", "archdeacon", "boss"],
        "level": 26,
        "max_hp": 3400,
        "dmg_min": 58,
        "dmg_max": 90,
        "xp_reward": 155000,
        "gold_min": 800,
        "gold_max": 1250,
        "aggro": True,
        "is_boss": True,
        "attack_verb": "drowns",
        "vulnerabilities": ["lightning", "holy"],
        "resistances": ["cold", "poison", "psionic"],
        "mechanics": ["telegraphed_aoe", "corpse_exploder", "poise_break"],
        "max_poise": 160,
        "aoe_name": "Tidal Maelstrom",
        "aoe_element": "cold",
        "guaranteed_loot": ["thalassors_brine_halberd", "crown_of_the_sunken_choir"],
        "desc": "An immense crowned prelate clad in barnacle-fused bronze, gripping a halberd of trench-tempered metal as seawater spirals around his altar.",
    },
}


# ---------------------------------------------------------------------------
# 3. Quests, NPCs, and Achievements
# ---------------------------------------------------------------------------

NPC_SPECS: dict[str, dict[str, Any]] = {
    "bell_keeper_tomas": {
        "key": "Bell-Keeper Tomas",
        "aliases": ["tomas", "keeper", "bell-keeper tomas"],
        "room_id": "dr_dry_alcove",
        "desc": "A salt-bearded campanologist wrapping dry oilcloth around his ears. The haunted bells in the spires have kept him awake for three seasons.",
    },
    "diver_scholar_maren": {
        "key": "Diver-Scholar Maren",
        "aliases": ["maren", "scholar", "diver-scholar maren"],
        "room_id": "dr_air_pocket_vault",
        "desc": "A sharp-eyed historian wearing waxed leather and carrying a brass diving lantern. She is piecing together how the cathedral sank.",
    },
}

AREA_QUESTS: dict[str, dict[str, Any]] = {
    "dr_silence_the_spires": {
        "title": "Silence the Haunted Spires",
        "npc": "bell_keeper_tomas",
        "summary": "Collect 3 tarnished bronze bell-clappers from bell wraiths and defeat Cantor Veressa in the North Belfry Crown.",
        "required_items": {"tarnished_bell_clapper": 3},
        "required_kills": {"cantor_veressa": 1},
        "xp_reward": 65000,
        "gold_reward": 1300,
        "reward_item": "tide_singer_amulet",
    },
    "dr_liturgy_of_the_deep": {
        "title": "Liturgy of the Deep",
        "npc": "diver_scholar_maren",
        "summary": "Recover 3 salted hymn plates from drowned acolytes and defeat Archdeacon Thalassor in the Salt-Crowned Sanctum.",
        "required_items": {"salted_hymn_plate": 3},
        "required_kills": {"archdeacon_thalassor": 1},
        "xp_reward": 120000,
        "gold_reward": 2400,
        "reward_item": "brine_pearl_ring",
    },
}

AREA_ACHIEVEMENTS: dict[str, dict[str, Any]] = {
    "reliquary_diver": {
        "name": "Diver of the Drowned Reliquary",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 10 monsters inside The Drowned Reliquary.",
        "boon": "+5% cold resistance",
        "lines": [
            "You waded into the sunken aisles of The Drowned Reliquary and emerged unbroken.",
            "Valenholm honors {name} for braving the tidal crypts.",
        ],
    },
    "choir_silencer": {
        "name": "Silencer of the Sunken Choir",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Defeat Cantor Veressa atop the twin belfries.",
        "boon": "+5% resistance against silence and fear",
        "lines": [
            "The haunting bells fell quiet when {name} ended the dirge of {foe}.",
            "Sailors along the coast sleep easier tonight.",
        ],
    },
    "thalassor_bane": {
        "name": "Bane of the Salt-Crowned",
        "lifespan": "legendary",
        "tier": "Legendary",
        "issuer": "High Sovereign Valen",
        "how": "Slay Archdeacon Thalassor in the Abyssal Chancel.",
        "boon": "+3% maximum spell points",
        "lines": [
            "Beneath the weight of the sea, {name} shattered the brine-forged guard of {foe}.",
            "The Crown records this feat in permanent ink.",
        ],
    },
}

ACHIEVEMENT_TRIGGERS: dict[str, dict[str, Any]] = {
    "reliquary_diver": {"type": "total_kills", "count": 10},
    "choir_silencer": {"type": "kill_mob", "mob_id": "cantor_veressa"},
    "thalassor_bane": {"type": "kill_mob", "mob_id": "archdeacon_thalassor"},
}


# ---------------------------------------------------------------------------
# 4. 58 Non-Grid Rooms (Zero 2x2 Grid Blocks)
# ---------------------------------------------------------------------------

def _build_rooms() -> dict[str, dict[str, Any]]:
    R = ME.make_room
    L = ME.link_rooms
    rooms: dict[str, dict[str, Any]] = {}

    def add(spec):
        rooms[spec["id"]] = spec

    # Sub-zone 1: The Salt Stair and Sea-Gate (10 rooms)
    add(R("dr_salt_stair", "The Salt Stair", "sea_gate",
          "Broad limestone steps slick with sea-spray descend southward from Bandit Camp toward a sunken coastal basin. Broken stone spires rise from the tide below.",
          landmark="Limestone descent", elevation=0))
    add(R("dr_barnacle_arch", "The Barnacle Arch", "sea_gate",
          "A weathered sea-arch encrusted with white shells frames the drowned cathedral ahead. Cold salt mist clings to cloaks and armor.",
          mobs=["tide_ghoul"], elevation=-1))
    add(R("dr_tide_pool_landing", "Tide-Pool Landing", "sea_gate",
          "Ankle-deep tidal pools mirror the overcast sky between mossy flagstones. Crabs scuttle under sunken votive statues.",
          mobs=["tide_ghoul", "barnacle_stalker"], elevation=-1))
    add(R("dr_dry_alcove", "Bell-Keeper's Dry Alcove", "sea_gate",
          "A vaulted stone recess above the high-water mark shelters dry bedrolls and a glowing oil lantern. Bell-Keeper Tomas watches the bell-towers from here.",
          safe_camp=True, landmark="Dry lantern alcove", elevation=0))
    add(R("dr_driftwood_jetty", "Shattered Driftwood Jetty", "sea_gate",
          "Rotted pilings jut into churning surf where pilgrim barges once moored. Tangled fishing nets hold tarnished coins.",
          mobs=["barnacle_stalker"], elevation=-1))
    add(R("dr_sea_gate_causeway", "Sea-Gate Causeway", "sea_gate",
          "A raised stone walkway threads between foaming tidal channels toward the cathedral's main bronze doors.",
          mobs=["tide_ghoul", "drowned_acolyte"], elevation=-1))
    add(R("dr_flooded_vestibule", "The Flooded Vestibule", "sea_gate",
          "Knee-deep black water laps against carved maritime reliefs inside the cathedral entrance. Distant bell-chimes echo off wet vaults.",
          mobs=["drowned_acolyte"], elevation=-1))
    add(R("dr_kelp_buttress", "Kelp-Draped Buttress", "sea_gate",
          "Heavy flying buttresses drip curtains of dark kelp along the outer wall, offering a damp shortcut around the main doors.",
          mobs=["barnacle_stalker", "coral_golem"], elevation=-1))
    add(R("dr_sunken_narthex", "The Sunken Narthex", "sea_gate",
          "Tall marble columns stand waist-deep in calm seawater, their capitals choked with mussels. The vast Flooded Nave opens to the south.",
          mobs=["choir_siren", "tide_ghoul"], landmark="Mussel-choked columns", elevation=-1))
    add(R("dr_font_of_brine", "Font of Bitter Brine", "sea_gate",
          "An octagonal stone basin brims with luminescent seawater that smells sharply of ozone and kelp.",
          mobs=["brine_basilisk"], elevation=-1))

    # Sub-zone 2: The Flooded Nave (12 rooms)
    add(R("dr_submerged_aisle", "The Submerged Aisle", "nave",
          "Sunken mosaic tiles depicting leaping dolphins shimmer beneath clear cold water. Ripples spread whenever something large shifts behind the pillars.",
          mobs=["tide_ghoul", "drowned_acolyte"], elevation=-1))
    add(R("dr_broken_pews", "Gallery of Broken Pews", "nave",
          "Waterlogged oak benches float at crooked angles, snagged on iron candle-stands. A wet stone staircase climbs to the western choir loft.",
          mobs=["choir_siren", "barnacle_stalker"], elevation=-1))
    add(R("dr_west_choir_loft", "Western Choir Loft", "nave",
          "Dry timber walkways overlook the flooded nave below, littered with sodden hymnals and brass music stands.",
          mobs=["choir_siren", "bell_wraith"], elevation=1))
    add(R("dr_stained_glass_dome", "Beneath the Stained-Glass Dome", "nave",
          "Blue and emerald sea-light filters through salt-crusted rose windows high overhead, turning the rafters into a lantern.",
          mobs=["bell_wraith"], landmark="Emerald rose window", elevation=1))
    add(R("dr_east_choir_loft", "Eastern Choir Loft", "nave",
          "Rusted iron railings border a narrow balcony linking the dome to the cathedral's eastern transept.",
          mobs=["choir_siren", "drowned_acolyte"], elevation=1))
    add(R("dr_organ_gallery", "The Salt-Choked Organ Gallery", "nave",
          "Towering bronze organ pipes wheeze hollow chords whenever sea-swell pushes air through the lower chambers.",
          mobs=["bell_wraith", "choir_siren"], landmark="Wheezing bronze organ", elevation=1))
    add(R("dr_coral_pulpit", "The Coral Pulpit", "nave",
          "Bright pink reef-coral has swallowed the carved stone pulpit, turning it into a jagged fortress in the center of the nave.",
          mobs=["coral_golem", "brine_basilisk"], landmark="Coral-swallowed pulpit", elevation=-1))
    add(R("dr_transept_west", "Western Transept", "nave",
          "A tilted rose-marble arch leans over a collapsed side chapel where a spiral stair drops into the Barnacle Catacombs.",
          mobs=["abyssal_templar"], elevation=-1))
    add(R("dr_silver_vestry", "Vestry of Silver Chalices", "nave",
          "Behind a swollen oak door sit rows of tarnished liturgical chests and coral-encrusted chalices.",
          mobs=["coral_golem", "drowned_acolyte"], elevation=-1))
    add(R("dr_transept_east", "Eastern Transept", "nave",
          "Hanging bronze censers sway in the draft from the southern bell-tower archway. Water drips steadily from cracked ribs overhead.",
          mobs=["abyssal_templar", "choir_siren"], elevation=-1))
    add(R("dr_lantern_pier", "The Lantern Pier", "nave",
          "A dry stone dais juts into the eastern floodwater, marked by three glass storm-lanterns still glowing with pale witch-light.",
          mobs=["brine_basilisk"], elevation=-1))
    add(R("dr_sunken_baptistry", "The Sunken Baptistry", "nave",
          "Submerged marble steps descend into a circular chamber where schools of blind silver fish dart past submerged reliquaries.",
          mobs=["carrion_eel_brood", "tide_ghoul"], elevation=-2))

    # Sub-zone 3: Barnacle Catacombs (12 rooms)
    add(R("dr_ossuary_descent", "Ossuary Descent", "catacombs",
          "Slick spiral stairs plunge beneath the nave floor into cold subterranean silence broken only by dripping brine.",
          mobs=["tide_ghoul", "barnacle_stalker"], elevation=-2))
    add(R("dr_shell_crypt", "Crypt of Pearled Shells", "catacombs",
          "Burial niches sealed with mother-of-pearl mortar line both walls. Several slabs lie cracked open on the floor.",
          mobs=["drowned_acolyte", "carrion_eel_brood"], elevation=-2))
    add(R("dr_smugglers_siphon", "The Smugglers' Siphon", "catacombs",
          "Iron grating covers a roaring tidal drain where old coastal smugglers once floated casks beneath the church.",
          mobs=["brine_basilisk"], elevation=-2))
    add(R("dr_air_pocket_vault", "The Air-Pocket Vault", "catacombs",
          "Trapped beneath an arched sandstone ceiling, this dry cellar holds crates of diving wax and Diver-Scholar Maren's camp.",
          safe_camp=True, landmark="Trapped air-pocket cellar", elevation=-2))
    add(R("dr_bone_arcade", "The Bone Arcade", "catacombs",
          "Ribs of ancient whales form natural arches supporting the sagging catacomb roof.",
          mobs=["abyssal_templar", "tide_ghoul"], landmark="Whale-rib arches", elevation=-2))
    add(R("dr_reliquary_niches", "Flooded Reliquary Niches", "catacombs",
          "Glass urns chained to iron hooks sway gently in the slow underground current.",
          mobs=["carrion_eel_brood", "drowned_acolyte"], elevation=-2))
    add(R("dr_drowned_scriptorium", "The Drowned Scriptorium", "catacombs",
          "Lead-bound hymn plates rest on stone tables impervious to seawater, guarded by jealous spirits.",
          mobs=["drowned_acolyte", "bell_wraith"], elevation=-2))
    add(R("dr_eel_cistern", "The Eel Cistern", "catacombs",
          "Waist-deep brackish water churns with pale serpentine shapes weaving around collapsed sarcophagi.",
          mobs=["carrion_eel_brood", "carrion_eel_brood"], hazard="tidal_undertow", elevation=-2))
    add(R("dr_salt_embalming_room", "Salt-Embalming Chamber", "catacombs",
          "Caked white salt crusts every slab and bronze basin in this grim preparation room.",
          mobs=["coral_golem"], elevation=-2))
    add(R("dr_flooded_columbarium", "Flooded Columbarium", "catacombs",
          "Hundreds of square urn-cubbies honeycombing the walls hum softly when the tide surges.",
          mobs=["choir_siren", "barnacle_stalker"], elevation=-2))
    add(R("dr_tidal_sluice", "The Tidal Sluice", "catacombs",
          "A massive bronze wheel controls a corroded sluice gate between the catacombs and the Abyssal Chancel.",
          mobs=["trench_leviathan_spawn"], landmark="Bronze sluice wheel", elevation=-2))
    add(R("dr_smugglers_shortcut", "Smugglers' Rope Chimney", "catacombs",
          "Knotted hemp ropes dangle down a dry ventilation shaft leading straight back up into the Sunken Baptistry.",
          mobs=["barnacle_stalker"], elevation=-2))

    # Sub-zone 4: The Bell-Tower Spires (12 rooms)
    add(R("dr_south_belfry_base", "Base of the South Belfry", "belfries",
          "Thick hemp bell-ropes hang like dead vines down a towering stone well. Salt crystals sparkle on the spiral steps.",
          mobs=["barnacle_stalker", "bell_wraith"], elevation=-1))
    add(R("dr_bell_rope_well", "The Bell-Rope Well", "belfries",
          "Coiled spare cables and cracked bronze pulleys crowd a damp storage room beside the tower base.",
          mobs=["tide_ghoul", "coral_golem"], elevation=-1))
    add(R("dr_south_belfry_mid", "Mid-Tier of the South Belfry", "belfries",
          "Open stone louvers let stiff ocean gales whip through the stair landing. Gulls wheel noisily outside.",
          mobs=["choir_siren", "bell_wraith"], elevation=1))
    add(R("dr_gull_roost", "Wind-Scoured Gull Roost", "belfries",
          "A jutting stone gargoyle ledge outside the louver holds tangled silver trinkets dropped by sea-birds.",
          mobs=["barnacle_stalker"], elevation=1))
    add(R("dr_south_belfry_crown", "Crown of the South Belfry", "belfries",
          "A huge verdigris-green bell hangs silent in its oak frame while a heavy chain-walkway stretches north to the twin spire.",
          mobs=["bell_wraith", "abyssal_templar"], landmark="Verdigris sea-bell", elevation=3))
    add(R("dr_chain_walkway", "The High Chain-Walkway", "belfries",
          "Tarred planks lashed to twin iron chains sway high above the flooded cathedral roof. Salt wind tugs fiercely at every step.",
          mobs=["choir_siren"], landmark="Suspended belfry bridge", elevation=3))
    add(R("dr_north_belfry_crown", "Crown of the North Belfry", "belfries",
          "Three tuned bronze bells ring by themselves in eerie harmony above Cantor Veressa, who floats serenely at the center of the loft.",
          mobs=["cantor_veressa"], landmark="Three singing bells", elevation=3))
    add(R("dr_clapper_loft", "The Upper Clapper Loft", "belfries",
          "Narrow beams above the bells give a dizzying view of the coast and hold spare silver-inlaid bell strikers.",
          mobs=["bell_wraith"], elevation=4))
    add(R("dr_north_belfry_mid", "Mid-Tier of the North Belfry", "belfries",
          "Resonant vibrations hum through the stone walls so strongly that loose pebbles dance on the stairs.",
          mobs=["abyssal_templar", "choir_siren"], elevation=1))
    add(R("dr_north_belfry_base", "Base of the North Belfry", "belfries",
          "Flooded arched doors open toward the resonance chamber and the pressure-locked entrance to the Abyssal Chancel.",
          mobs=["coral_golem"], elevation=-1))
    add(R("dr_resonance_chamber", "The Resonance Chamber", "belfries",
          "Curved acoustic walls amplify every splash and whisper into a rolling chorus.",
          mobs=["choir_siren", "drowned_acolyte"], elevation=-1))
    add(R("dr_bronze_foundry_niche", "Bell-Caster's Niche", "belfries",
          "Cracked clay bell-molds and green copper ingots sit submerged beneath clear brine.",
          mobs=["coral_golem"], elevation=-1))

    # Sub-zone 5: The Abyssal Chancel (12 rooms)
    add(R("dr_pressure_lock", "The Pressure-Lock Doors", "chancel",
          "Thick bronze flood-doors wedged open by coral growth mark the threshold of the cathedral's deepest sanctum.",
          mobs=["abyssal_templar", "drowned_acolyte"], landmark="Bronze flood-doors", elevation=-2))
    add(R("dr_coral_choir", "The Coral-Choked Choir", "chancel",
          "Tall stalls of petrified driftwood face inward beneath glowing anemones that light the hall in pale turquoise.",
          mobs=["coral_golem", "choir_siren"], elevation=-2))
    add(R("dr_trench_balcony", "The Trench Balcony", "chancel",
          "A carved stone balustrade overlooks a sheer dark drop where the seabed falls away into ink.",
          mobs=["trench_leviathan_spawn"], landmark="Abyssal drop-off", elevation=-2))
    add(R("dr_salt_altar_steps", "Steps of the Salt Altar", "chancel",
          "Seven broad stairs inlaid with mother-of-pearl lead toward the inner ambulatory. Cold currents tug at your knees.",
          mobs=["abyssal_templar", "brine_basilisk"], elevation=-2))
    add(R("dr_abyssal_ambulatory_w", "Western Abyssal Ambulatory", "chancel",
          "A curving pillared passage hugs the western flank of the chancel, lined with barnacle-masked saint statues.",
          mobs=["carrion_eel_brood", "abyssal_templar"], elevation=-2))
    add(R("dr_abyssal_ambulatory_e", "Eastern Abyssal Ambulatory", "chancel",
          "Luminous kelp fronds sway between bronze braziers that somehow still burn with cold blue witch-fire.",
          mobs=["bell_wraith", "drowned_acolyte"], elevation=-2))
    add(R("dr_sunken_treasury", "The Sunken Reliquary Treasury", "chancel",
          "Watertight silver coffers bolted to the floor surround a pearl-encrusted reliquary chest.",
          mobs=["coral_golem", "trench_leviathan_spawn"], elevation=-2))
    add(R("dr_leviathan_rib_arch", "Arch of Leviathan Ribs", "chancel",
          "Colossal curved bones frame the passage between the ambulatory and the chanting gallery.",
          mobs=["trench_leviathan_spawn"], elevation=-2))
    add(R("dr_chanting_gallery", "The Drowned Chanting Gallery", "chancel",
          "An upper stone ring circles the chancel, echoing with wordless tidal hymns.",
          mobs=["choir_siren", "bell_wraith"], elevation=-1))
    add(R("dr_chancel_antechamber", "Antechamber of the Salt-Crowned", "chancel",
          "Two towering bronze censers flank a wide archway where seawater swirls inward without ever spilling out.",
          mobs=["abyssal_templar", "drowned_acolyte"], elevation=-2))
    add(R("dr_salt_crowned_sanctum", "Sanctum of the Salt-Crowned Choir", "chancel",
          "A grand circular apse ringed by glowing trench pearls. At the altar stands Archdeacon Thalassor, gripping his brine-forged halberd amidst a slow-spinning vortex.",
          mobs=["archdeacon_thalassor"], landmark="Trench-pearl altar", elevation=-2))
    add(R("dr_abyssal_oculus", "The Abyssal Oculus", "chancel",
          "A crystal viewport behind the altar looks out into the silent midnight ocean where colossal silhouettes drift past.",
          mobs=["brine_basilisk"], landmark="Oceanic crystal viewport", elevation=-2))

    # --- Exits (zero 2x2 cardinal squares!) ---
    # Sub-zone 1 (Sea-Gate)
    L(rooms, "dr_salt_stair", "south", "dr_barnacle_arch")
    L(rooms, "dr_barnacle_arch", "southwest", "dr_tide_pool_landing")
    L(rooms, "dr_tide_pool_landing", "west", "dr_driftwood_jetty")
    L(rooms, "dr_tide_pool_landing", "up", "dr_dry_alcove")
    L(rooms, "dr_tide_pool_landing", "southeast", "dr_sea_gate_causeway")
    L(rooms, "dr_sea_gate_causeway", "south", "dr_flooded_vestibule")
    L(rooms, "dr_barnacle_arch", "east", "dr_kelp_buttress")
    L(rooms, "dr_kelp_buttress", "south", "dr_sunken_narthex")
    L(rooms, "dr_flooded_vestibule", "east", "dr_sunken_narthex")
    L(rooms, "dr_flooded_vestibule", "west", "dr_font_of_brine")

    # Sub-zone 2 (Flooded Nave)
    L(rooms, "dr_sunken_narthex", "south", "dr_submerged_aisle")
    L(rooms, "dr_submerged_aisle", "southwest", "dr_broken_pews")
    L(rooms, "dr_broken_pews", "up", "dr_west_choir_loft")
    L(rooms, "dr_west_choir_loft", "east", "dr_stained_glass_dome")
    L(rooms, "dr_stained_glass_dome", "north", "dr_organ_gallery")
    L(rooms, "dr_stained_glass_dome", "east", "dr_east_choir_loft")
    L(rooms, "dr_east_choir_loft", "down", "dr_transept_east")
    L(rooms, "dr_broken_pews", "south", "dr_transept_west")
    L(rooms, "dr_transept_west", "west", "dr_silver_vestry")
    L(rooms, "dr_transept_west", "east", "dr_coral_pulpit")
    L(rooms, "dr_coral_pulpit", "northeast", "dr_transept_east")
    L(rooms, "dr_transept_east", "east", "dr_lantern_pier")
    L(rooms, "dr_coral_pulpit", "down", "dr_sunken_baptistry")

    # Sub-zone 3 (Barnacle Catacombs)
    L(rooms, "dr_transept_west", "down", "dr_ossuary_descent")
    L(rooms, "dr_ossuary_descent", "south", "dr_shell_crypt")
    L(rooms, "dr_shell_crypt", "west", "dr_smugglers_siphon")
    L(rooms, "dr_smugglers_siphon", "south", "dr_air_pocket_vault")
    L(rooms, "dr_air_pocket_vault", "east", "dr_bone_arcade")
    L(rooms, "dr_bone_arcade", "northeast", "dr_shell_crypt")
    L(rooms, "dr_bone_arcade", "south", "dr_reliquary_niches")
    L(rooms, "dr_reliquary_niches", "west", "dr_drowned_scriptorium")
    L(rooms, "dr_reliquary_niches", "east", "dr_eel_cistern")
    L(rooms, "dr_eel_cistern", "north", "dr_salt_embalming_room")
    L(rooms, "dr_salt_embalming_room", "northwest", "dr_smugglers_shortcut")
    L(rooms, "dr_smugglers_shortcut", "up", "dr_sunken_baptistry")
    L(rooms, "dr_eel_cistern", "southeast", "dr_flooded_columbarium")
    L(rooms, "dr_flooded_columbarium", "east", "dr_tidal_sluice")

    # Sub-zone 4 (Bell-Tower Spires)
    L(rooms, "dr_transept_east", "south", "dr_south_belfry_base")
    L(rooms, "dr_south_belfry_base", "east", "dr_bell_rope_well")
    L(rooms, "dr_south_belfry_base", "up", "dr_south_belfry_mid")
    L(rooms, "dr_south_belfry_mid", "east", "dr_gull_roost")
    L(rooms, "dr_south_belfry_mid", "up", "dr_south_belfry_crown")
    L(rooms, "dr_south_belfry_crown", "north", "dr_chain_walkway")
    L(rooms, "dr_chain_walkway", "north", "dr_north_belfry_crown")
    L(rooms, "dr_north_belfry_crown", "up", "dr_clapper_loft")
    L(rooms, "dr_north_belfry_crown", "down", "dr_north_belfry_mid")
    L(rooms, "dr_north_belfry_mid", "down", "dr_north_belfry_base")
    L(rooms, "dr_north_belfry_base", "west", "dr_resonance_chamber")
    L(rooms, "dr_resonance_chamber", "north", "dr_bronze_foundry_niche")
    L(rooms, "dr_north_belfry_base", "down", "dr_pressure_lock")

    # Sub-zone 5 (Abyssal Chancel)
    L(rooms, "dr_tidal_sluice", "east", "dr_pressure_lock")
    L(rooms, "dr_pressure_lock", "south", "dr_coral_choir")
    L(rooms, "dr_coral_choir", "east", "dr_trench_balcony")
    L(rooms, "dr_coral_choir", "southwest", "dr_salt_altar_steps")
    L(rooms, "dr_salt_altar_steps", "west", "dr_abyssal_ambulatory_w")
    L(rooms, "dr_abyssal_ambulatory_w", "south", "dr_sunken_treasury")
    L(rooms, "dr_abyssal_ambulatory_w", "southeast", "dr_chancel_antechamber")
    L(rooms, "dr_salt_altar_steps", "east", "dr_abyssal_ambulatory_e")
    L(rooms, "dr_abyssal_ambulatory_e", "south", "dr_leviathan_rib_arch")
    L(rooms, "dr_leviathan_rib_arch", "up", "dr_chanting_gallery")
    L(rooms, "dr_leviathan_rib_arch", "west", "dr_chancel_antechamber")
    L(rooms, "dr_chancel_antechamber", "south", "dr_salt_crowned_sanctum")
    L(rooms, "dr_salt_crowned_sanctum", "south", "dr_abyssal_oculus")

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
