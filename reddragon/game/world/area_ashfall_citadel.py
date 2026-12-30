"""
Ashfall Citadel (Levels 15 to 23, 56 non-grid rooms).

Inspired by Islands of Myth's Hyboria Fireworld and Valley Fortress, expanded
into a multi-level volcanic basalt citadel branching northeast from Bandit Camp.

Features:
- 5 distinct non-grid sub-zones with elevation, loops, shortcuts, and dead ends.
- 12 monster species (12,000 to 95,000 XP) with explicit vulnerabilities and
  resistances plus stolen mechanics from Diablo 2, WoW, PoE, and Dark Souls.
- 2 quests, 3 achievements, and non-Gnosis volcanic magic loot.

Zero em dashes or en dashes. Metric units.
"""

from __future__ import annotations

from typing import Any

from world import midhigh_engine as ME

AREA_ID = "ashfall_citadel"
AREA_NAME = "Ashfall Citadel"
LEVEL_RANGE = (15, 23)
ENTRY_ROOM_ID = "ac_cinder_road"
EXTERNAL_ENTRY_ROOM_ID = "io_bandit_camp"
EXTERNAL_ENTRY_KEY = "Bandit Camp"
EXTERNAL_ENTRY_DIR = "northeast"
EXTERNAL_RETURN_DIR = "southwest"

REGIONS = {
    "approach": "Cinder Approach and Ash-Gate",
    "foundries": "The Slag Foundries",
    "ramparts": "Basalt Ramparts and Bell-Spire",
    "cloister": "The Ash-Priest Cloister",
    "keep": "The Crucible Keep",
}


# ---------------------------------------------------------------------------
# 1. Non-Gnosis Loot and Quest Items
# ---------------------------------------------------------------------------

LOOT_ITEMS: dict[str, dict[str, Any]] = {
    "slag_glass_ring": {
        "key": "a slag-glass ring",
        "aliases": ["ring", "slag ring", "slag-glass ring"],
        "attrs": {
            "desc": "A heavy band of smoked volcanic glass veined with dull copper. It stays warm against the knuckles.",
            "slot": "finger",
            "item_type": "armor",
            "ac": 3,
            "bonus_con": 2,
            "resist_fire": 10,
            "value": 420,
        },
    },
    "cinder_etched_dagger": {
        "key": "a cinder-etched dagger",
        "aliases": ["dagger", "cinder dagger"],
        "attrs": {
            "desc": "A wicked obsidian-edged dirk whose fuller glows faint orange when drawn.",
            "slot": "wield",
            "item_type": "weapon",
            "dmg_min": 14,
            "dmg_max": 24,
            "dmg_type": "fire",
            "bonus_dex": 2,
            "value": 680,
        },
    },
    "ash_priest_censer": {
        "key": "an ash-priest brass censer",
        "aliases": ["censer", "charm", "brass censer"],
        "attrs": {
            "desc": "A perforated brass sphere humming with trapped hearth-heat. Casters clip it to their belt for steady focus.",
            "slot": "neck",
            "item_type": "armor",
            "ac": 2,
            "bonus_int": 3,
            "bonus_sp": 18,
            "value": 750,
        },
    },
    "basalt_tower_shield": {
        "key": "a basalt-plated tower shield",
        "aliases": ["shield", "tower shield", "basalt shield"],
        "attrs": {
            "desc": "Layered volcanic slate bolted over iron ribs. Heavy enough to anchor a frontline against charging knights.",
            "slot": "offhand",
            "item_type": "armor",
            "ac": 7,
            "bonus_con": 3,
            "bonus_hp": 20,
            "value": 920,
        },
    },
    "krels_cinder_gauntlets": {
        "key": "Krel's cinder-forged gauntlets",
        "aliases": ["gauntlets", "cinder gauntlets", "krels gauntlets"],
        "attrs": {
            "desc": "Articulated furnace-iron gauntlets hammered by Forge-Warden Krel. Sparks skitter off the knuckles.",
            "slot": "hands",
            "item_type": "armor",
            "ac": 6,
            "bonus_str": 4,
            "bonus_con": 2,
            "value": 1650,
        },
    },
    "slag_breaker_maul": {
        "key": "the Slag-Breaker Maul",
        "aliases": ["maul", "slag-breaker", "hammer"],
        "attrs": {
            "desc": "A twin-faced foundry hammer balanced for shattering heavy armor and stone poise alike.",
            "slot": "wield",
            "item_type": "weapon",
            "dmg_min": 22,
            "dmg_max": 38,
            "dmg_type": "physical",
            "bonus_str": 4,
            "value": 1900,
        },
    },
    "regents_obsidian_mantle": {
        "key": "the Regent's obsidian mantle",
        "aliases": ["mantle", "cloak", "obsidian mantle"],
        "attrs": {
            "desc": "A sweeping cloak sewn with overlapping scales of polished volcanic glass that drink in stray embers.",
            "slot": "back",
            "item_type": "armor",
            "ac": 8,
            "bonus_int": 4,
            "bonus_wis": 3,
            "bonus_sp": 30,
            "resist_fire": 20,
            "value": 2800,
        },
    },
    "ashfall_scepter": {
        "key": "the Ashfall Scepter",
        "aliases": ["scepter", "ashfall scepter", "staff"],
        "attrs": {
            "desc": "A charcoal-black rod crowned with a caged coal that refuses to die even in freezing rain.",
            "slot": "wield",
            "item_type": "weapon",
            "dmg_min": 20,
            "dmg_max": 34,
            "dmg_type": "fire",
            "bonus_int": 5,
            "bonus_sp": 25,
            "value": 2950,
        },
    },
    "quenched_slag_core": {
        "key": "a quenched slag core",
        "aliases": ["slag core", "core"],
        "attrs": {
            "desc": "A dense metallic sphere cooled from the foundry troughs. Forge-Scribe Orin pays well for these.",
            "item_type": "quest",
            "value": 40,
        },
    },
    "charred_reliquary_seal": {
        "key": "a charred reliquary seal",
        "aliases": ["seal", "reliquary seal"],
        "attrs": {
            "desc": "A blackened silver sigil pried from an Ash-Priest inquisitor. Sister Vaelen tracks every missing seal.",
            "item_type": "quest",
            "value": 60,
        },
    },
}


# ---------------------------------------------------------------------------
# 2. Monster Roster (12 species, L15 to L23, 12,000 to 95,000 XP)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    "cinder_imp": {
        "key": "a cinder imp",
        "short_name": "cinder imp",
        "aliases": ["imp", "cinder imp"],
        "level": 15,
        "max_hp": 460,
        "dmg_min": 20,
        "dmg_max": 34,
        "xp_reward": 12000,
        "gold_min": 55,
        "gold_max": 95,
        "aggro": True,
        "attack_verb": "scorches",
        "vulnerabilities": ["cold", "holy"],
        "resistances": ["fire"],
        "mechanics": ["volatile_blood"],
        "loot_chance": 0.22,
        "loot_pool": ["slag_glass_ring", "cinder_etched_dagger"],
        "desc": "A hunched, soot-skinned fiend whose veins glow bright orange beneath blistered hide. It cackles even as its body swells toward bursting.",
    },
    "ash_shambler": {
        "key": "an ash shambler",
        "short_name": "ash shambler",
        "aliases": ["shambler", "ash shambler"],
        "level": 16,
        "max_hp": 540,
        "dmg_min": 22,
        "dmg_max": 36,
        "xp_reward": 13500,
        "gold_min": 65,
        "gold_max": 110,
        "aggro": True,
        "attack_verb": "bludgeons",
        "vulnerabilities": ["cold", "lightning"],
        "resistances": ["fire", "poison"],
        "mechanics": ["corpse_exploder"],
        "loot_chance": 0.24,
        "loot_pool": ["slag_glass_ring", "ash_priest_censer"],
        "desc": "A towering husk of packed cinders and fused bone that drags glowing embers across the flagstones. It loves fighting beside fresh corpses.",
    },
    "slag_hound": {
        "key": "a slag hound",
        "short_name": "slag hound",
        "aliases": ["hound", "slag hound"],
        "level": 16,
        "max_hp": 510,
        "dmg_min": 24,
        "dmg_max": 38,
        "xp_reward": 14000,
        "gold_min": 65,
        "gold_max": 115,
        "aggro": True,
        "attack_verb": "mauls",
        "vulnerabilities": ["cold", "acid"],
        "resistances": ["fire"],
        "mechanics": ["pack_patrol"],
        "loot_chance": 0.22,
        "loot_pool": ["slag_glass_ring", "cinder_etched_dagger"],
        "desc": "A hairless forge-mastiff with iron-flecked jaws and molten drool. When one locks onto prey, its kennel-mates close from the flanks.",
    },
    "cinder_shaman": {
        "key": "a cinder shaman",
        "short_name": "cinder shaman",
        "aliases": ["shaman", "cinder shaman"],
        "level": 17,
        "max_hp": 590,
        "dmg_min": 24,
        "dmg_max": 40,
        "xp_reward": 16000,
        "gold_min": 80,
        "gold_max": 135,
        "aggro": True,
        "attack_verb": "sears",
        "vulnerabilities": ["cold", "physical"],
        "resistances": ["fire", "psionic"],
        "mechanics": ["fallen_reviver", "ally_heal"],
        "revive_mob_id": "cinder_imp",
        "loot_chance": 0.26,
        "loot_pool": ["ash_priest_censer", "cinder_etched_dagger"],
        "desc": "A wiry ash-cultist draped in charred goat skulls, waving a smouldering rattle. Leave it standing and it will mend its allies and raise fallen imps.",
    },
    "obsidian_gargoyle": {
        "key": "an obsidian gargoyle",
        "short_name": "obsidian gargoyle",
        "aliases": ["gargoyle", "obsidian gargoyle"],
        "level": 18,
        "max_hp": 680,
        "dmg_min": 28,
        "dmg_max": 44,
        "xp_reward": 18500,
        "gold_min": 90,
        "gold_max": 150,
        "aggro": True,
        "attack_verb": "rakes",
        "vulnerabilities": ["lightning", "acid"],
        "resistances": ["physical", "fire"],
        "mechanics": ["ambush_gargoyle"],
        "loot_chance": 0.26,
        "loot_pool": ["basalt_tower_shield", "cinder_etched_dagger"],
        "desc": "A winged sentinel carved from razor-sharp volcanic glass. It stays motionless on the stonework until an intruder steps beneath its perch.",
    },
    "furnace_construct": {
        "key": "a furnace construct",
        "short_name": "furnace construct",
        "aliases": ["construct", "furnace construct", "golem"],
        "level": 19,
        "max_hp": 790,
        "dmg_min": 30,
        "dmg_max": 46,
        "xp_reward": 21000,
        "gold_min": 105,
        "gold_max": 170,
        "aggro": True,
        "attack_verb": "smashes",
        "vulnerabilities": ["cold", "lightning"],
        "resistances": ["fire", "poison", "physical"],
        "mechanics": ["thorns_aura"],
        "quest_drop": ("quenched_slag_core", 0.65),
        "loot_chance": 0.28,
        "loot_pool": ["basalt_tower_shield", "slag_glass_ring"],
        "desc": "A riveted iron boiler walking on piston legs, studded with glowing slag-spikes that punish careless melee strikes.",
    },
    "ash_inquisitor": {
        "key": "an ash inquisitor",
        "short_name": "ash inquisitor",
        "aliases": ["inquisitor", "ash inquisitor", "priest"],
        "level": 20,
        "max_hp": 840,
        "dmg_min": 32,
        "dmg_max": 50,
        "xp_reward": 24000,
        "gold_min": 120,
        "gold_max": 190,
        "aggro": True,
        "attack_verb": "brands",
        "vulnerabilities": ["cold", "holy"],
        "resistances": ["fire", "psionic"],
        "mechanics": ["telegraphed_aoe", "fear_silence"],
        "aoe_name": "Firestorm",
        "aoe_element": "fire",
        "quest_drop": ("charred_reliquary_seal", 0.60),
        "loot_chance": 0.30,
        "loot_pool": ["ash_priest_censer", "cinder_etched_dagger"],
        "desc": "A tall zealot in soot-stiffened vestments carrying a branding staff. When it lifts both hands, the air shimmers before a firestorm drops.",
    },
    "basalt_juggernaut": {
        "key": "a basalt juggernaut",
        "short_name": "basalt juggernaut",
        "aliases": ["juggernaut", "knight", "basalt juggernaut"],
        "level": 20,
        "max_hp": 960,
        "dmg_min": 34,
        "dmg_max": 52,
        "xp_reward": 26000,
        "gold_min": 130,
        "gold_max": 210,
        "aggro": True,
        "attack_verb": "crushes",
        "vulnerabilities": ["lightning", "acid"],
        "resistances": ["physical", "fire"],
        "mechanics": ["poise_break"],
        "max_poise": 110,
        "loot_chance": 0.30,
        "loot_pool": ["basalt_tower_shield", "slag_glass_ring"],
        "desc": "An armored giant encased in slabbed basalt plate and wielding a cleaved anvil-blade. Break its poise with heavy blows or it will shrug off light cuts.",
    },
    "pyre_basilisk": {
        "key": "a pyre basilisk",
        "short_name": "pyre basilisk",
        "aliases": ["basilisk", "pyre basilisk"],
        "level": 21,
        "max_hp": 920,
        "dmg_min": 35,
        "dmg_max": 54,
        "xp_reward": 29000,
        "gold_min": 140,
        "gold_max": 225,
        "aggro": True,
        "attack_verb": "snaps at",
        "vulnerabilities": ["cold", "holy"],
        "resistances": ["poison", "fire"],
        "mechanics": ["poison_basilisk"],
        "loot_chance": 0.30,
        "loot_pool": ["cinder_etched_dagger", "ash_priest_censer"],
        "desc": "An eight-legged lizard with smouldering yellow eyes and a throat pouch swollen with blistering ash-venom.",
    },
    "cinder_drake": {
        "key": "a cinder drake",
        "short_name": "cinder drake",
        "aliases": ["drake", "cinder drake", "dragon"],
        "level": 22,
        "max_hp": 1150,
        "dmg_min": 38,
        "dmg_max": 60,
        "xp_reward": 36000,
        "gold_min": 180,
        "gold_max": 280,
        "aggro": True,
        "attack_verb": "rends",
        "vulnerabilities": ["cold", "physical"],
        "resistances": ["fire", "lightning"],
        "mechanics": ["lightning_enchanted", "telegraphed_aoe"],
        "aoe_name": "Cinder Breath",
        "aoe_element": "fire",
        "loot_chance": 0.35,
        "loot_pool": ["basalt_tower_shield", "ash_priest_censer"],
        "desc": "A sleek volcanic drake whose scales crackle with dry ash-lightning. Every blow against its hide throws live sparks across the stones.",
    },
    "forge_warden_krel": {
        "key": "Forge-Warden Krel",
        "short_name": "Forge-Warden Krel",
        "aliases": ["krel", "warden", "forge warden", "forge-warden krel"],
        "level": 22,
        "max_hp": 1850,
        "dmg_min": 44,
        "dmg_max": 68,
        "xp_reward": 58000,
        "gold_min": 320,
        "gold_max": 480,
        "aggro": True,
        "is_miniboss": True,
        "attack_verb": "hammers",
        "vulnerabilities": ["cold", "lightning"],
        "resistances": ["fire", "physical"],
        "mechanics": ["thorns_aura", "telegraphed_aoe"],
        "aoe_name": "Molten Slam",
        "aoe_element": "fire",
        "guaranteed_loot": ["krels_cinder_gauntlets", "slag_breaker_maul"],
        "desc": "A broad-shouldered smith-colossus wearing an apron of linked slag-plates and hefting a red-hot foundry maul.",
    },
    "cinder_regent_malakor": {
        "key": "Cinder Regent Malakor",
        "short_name": "Cinder Regent Malakor",
        "aliases": ["malakor", "regent", "cinder regent", "boss"],
        "level": 23,
        "max_hp": 2600,
        "dmg_min": 50,
        "dmg_max": 78,
        "xp_reward": 95000,
        "gold_min": 550,
        "gold_max": 850,
        "aggro": True,
        "is_boss": True,
        "attack_verb": "incinerates",
        "vulnerabilities": ["cold", "holy"],
        "resistances": ["fire", "poison", "psionic"],
        "mechanics": ["telegraphed_aoe", "fallen_reviver", "volatile_blood"],
        "aoe_name": "Ashfall Firestorm",
        "aoe_element": "fire",
        "revive_mob_id": "cinder_imp",
        "guaranteed_loot": ["regents_obsidian_mantle", "ashfall_scepter"],
        "desc": "A gaunt sovereign wrapped in obsidian scales, floating a hand-span above a brazier throne. Embers orbit his crown like obedient wasps.",
    },
}


# ---------------------------------------------------------------------------
# 3. Quests, NPCs, and Achievements
# ---------------------------------------------------------------------------

NPC_SPECS: dict[str, dict[str, Any]] = {
    "forge_scribe_orin": {
        "key": "Forge-Scribe Orin",
        "aliases": ["orin", "scribe", "forge-scribe orin"],
        "room_id": "ac_smelters_rest",
        "desc": "A soot-streaked metallurgist nursing a cracked ledger beside a cold anvil. He knows which furnace valves still hold pressure.",
    },
    "sister_vaelen": {
        "key": "Sister Vaelen",
        "aliases": ["vaelen", "sister", "sister vaelen"],
        "room_id": "ac_censer_vestibule",
        "desc": "A quiet ex-archivist in travel-worn grey wool, marking the fallen names of the cloister onto slate tablets.",
    },
}

AREA_QUESTS: dict[str, dict[str, Any]] = {
    "ac_quench_the_foundries": {
        "title": "Quench the Foundries",
        "npc": "forge_scribe_orin",
        "summary": "Collect 3 quenched slag cores from furnace constructs and defeat Forge-Warden Krel in the Quenching Vault.",
        "required_items": {"quenched_slag_core": 3},
        "required_kills": {"forge_warden_krel": 1},
        "xp_reward": 45000,
        "gold_reward": 900,
        "reward_item": "slag_glass_ring",
    },
    "ac_extinguish_the_regent": {
        "title": "Extinguish the Cinder Regent",
        "npc": "sister_vaelen",
        "summary": "Recover 2 charred reliquary seals from ash inquisitors and slay Cinder Regent Malakor atop the Crucible Keep.",
        "required_items": {"charred_reliquary_seal": 2},
        "required_kills": {"cinder_regent_malakor": 1},
        "xp_reward": 85000,
        "gold_reward": 1600,
        "reward_item": "ash_priest_censer",
    },
}

AREA_ACHIEVEMENTS: dict[str, dict[str, Any]] = {
    "ashfall_trailblazer": {
        "name": "Ashfall Trailblazer",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Slay 10 monsters inside Ashfall Citadel.",
        "boon": "+5% fire resistance",
        "lines": [
            "You marched up the basalt switchbacks of Ashfall Citadel and held your ground against its garrison.",
            "Valenholm marks {name} as a veteran of the cinder frontier.",
        ],
    },
    "forge_warden_breaker": {
        "name": "Breaker of the Slag Forge",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The High Marshal of Valenholm",
        "how": "Defeat Forge-Warden Krel in the Quenching Vault.",
        "boon": "+3% melee and spell damage against constructs",
        "lines": [
            "The great hammers of the Slag Foundries fell silent when {name} toppled {foe}.",
            "Take this decree in honor of iron broken by grit.",
        ],
    },
    "cinder_regent_bane": {
        "name": "Bane of the Cinder Regent",
        "lifespan": "legendary",
        "tier": "Legendary",
        "issuer": "High Sovereign Valen",
        "how": "Slay Cinder Regent Malakor atop the Crucible Keep.",
        "boon": "+2% spell and weapon critical chance",
        "lines": [
            "Atop the Crucible Keep, {name} snuffed the ember crown of {foe}.",
            "The ash clouds over the eastern ridge parted for the first time in an age.",
        ],
    },
}

ACHIEVEMENT_TRIGGERS: dict[str, dict[str, Any]] = {
    "ashfall_trailblazer": {"type": "total_kills", "count": 10},
    "forge_warden_breaker": {"type": "kill_mob", "mob_id": "forge_warden_krel"},
    "cinder_regent_bane": {"type": "kill_mob", "mob_id": "cinder_regent_malakor"},
}


# ---------------------------------------------------------------------------
# 4. 56 Non-Grid Rooms (Zero 2x2 Grid Blocks)
# ---------------------------------------------------------------------------

def _build_rooms() -> dict[str, dict[str, Any]]:
    R = ME.make_room
    L = ME.link_rooms
    rooms: dict[str, dict[str, Any]] = {}

    def add(spec):
        rooms[spec["id"]] = spec

    # Sub-zone 1: Cinder Approach and Ash-Gate (10 rooms)
    add(R("ac_cinder_road", "The Cinder Road", "approach",
          "Crushed black basalt crunches underfoot as the track climbs away from Bandit Camp toward a smoking ridge. Warm grey ash drifts lazily across the ruts.",
          landmark="Basalt road marker", elevation=0))
    add(R("ac_basalt_switchback", "Basalt Switchback", "approach",
          "The road doubles back around a sheer volcanic outcrop where iron chains once anchored supply wagons. Heat shimmers off the dark cliff face.",
          mobs=["cinder_imp", "slag_hound"], elevation=1))
    add(R("ac_charred_milestones", "Fork of Charred Milestones", "approach",
          "Three heat-cracked milestones lean at crooked angles beside a dry culvert. The smell of sulfur and quenched iron rolls down from the fortress above.",
          mobs=["cinder_imp"], elevation=1))
    add(R("ac_ash_watch_brazier", "The Ash-Watch Brazier", "approach",
          "A wide stone spur juts over the valley, crowned by a dead iron brazier big enough to roast an ox. From here the whole smoking silhouette of Ashfall Citadel looms.",
          mobs=["cinder_imp", "cinder_shaman"], landmark="Overlook brazier", elevation=2))
    add(R("ac_smelters_rest", "Smelter's Rest", "approach",
          "A recessed stone overhang shelters a cold field anvil and stacked dry firewood. Adventurers catch their breath here before challenging the Ash-Gate.",
          safe_camp=True, landmark="Safe camp overhang", elevation=1))
    add(R("ac_broken_aqueduct", "Beneath the Broken Aqueduct", "approach",
          "Collapsed basalt arches straddle a trickle of rusty runoff water. Soot-stained ferns cling to the damp masonry.",
          mobs=["ash_shambler"], elevation=1))
    add(R("ac_slag_ditch", "The Outer Slag Ditch", "approach",
          "A trench brimming with cooled glassy slag forces travelers along a narrow rim of baked clay. Half-melted shields jut from the crust.",
          mobs=["slag_hound", "slag_hound"], elevation=1))
    add(R("ac_ash_gate_plaza", "Plaza of the Ash-Gate", "approach",
          "Twin blackened obelisks flank the fortress entrance where iron gates stand wedged ajar by fallen rubble. Narrow stone steps climb directly onto the gatehouse arch.",
          mobs=["ash_shambler", "cinder_shaman"], landmark="Blackened obelisks", elevation=2))
    add(R("ac_portcullis_yard", "Inner Portcullis Yard", "approach",
          "Murder-holes gape in the ceiling overhead while rusted winch chains dangle like iron vines. To the east, orange furnace light spills from the foundries.",
          mobs=["slag_hound", "obsidian_gargoyle"], elevation=2))
    add(R("ac_gatehouse_arch", "Crown of the Gatehouse Arch", "approach",
          "A windswept stone platform bridges the twin gate towers above the entry plaza. Piles of fire-pots sit stacked beside cracked battlements.",
          mobs=["obsidian_gargoyle"], elevation=3))

    # Sub-zone 2: The Slag Foundries (12 rooms)
    add(R("ac_foundry_intake", "Foundry Ore Intake", "foundries",
          "Rusted ore carts sit derailed beside wide iron chutes descending into the foundry floor. Every breath tastes of hot copper and coal dust.",
          mobs=["cinder_imp", "furnace_construct"], elevation=2))
    add(R("ac_ore_crushers", "Hall of Ore Crushers", "foundries",
          "Counterweighted stamp-hammers hang frozen above troughs of pulverized volcanic rock. Heavy vibrations still thrum through the stone floor.",
          mobs=["furnace_construct"], elevation=2))
    add(R("ac_bellows_hall", "The Great Bellows Hall", "foundries",
          "Leather-and-iron bellows the size of cottages wheeze in slow rhythm, feeding drafts into the main furnaces. A steep iron ladder drops into the ash sump below.",
          mobs=["cinder_shaman", "cinder_imp"], elevation=2))
    add(R("ac_molten_trough", "The Molten Trough", "foundries",
          "A sunken channel of bright orange slag bisects the chamber, crossed by a ribbed iron footbridge. Waves of dry heat blister exposed skin.",
          mobs=["furnace_construct", "ash_shambler"], hazard="radiant_heat", elevation=2))
    add(R("ac_quenching_vault", "The Quenching Vault", "foundries",
          "Hissing clouds of steam rise from three stone vats filled with oil-slick black water. At the center stands Forge-Warden Krel beside his glowing anvil.",
          mobs=["forge_warden_krel"], landmark="Quenching vats", elevation=2))
    add(R("ac_casting_floor", "The Grand Casting Floor", "foundries",
          "Sand-molds for giant spearheads and armor plates stretch across a scorched floor. An iron stair spirals up toward the overhead catwalks.",
          mobs=["basalt_juggernaut"], elevation=2))
    add(R("ac_crucible_gallery", "Crucible Gallery", "foundries",
          "Suspended iron crucibles hang from ceiling cranes like blackened bells. Ash drifts down whenever the rafters groan.",
          mobs=["ash_shambler", "slag_hound"], elevation=2))
    add(R("ac_overhead_catwalk", "Overhead Foundry Catwalk", "foundries",
          "Perforated iron grates sway lightly above the glowing casting floor. Sparks ride the updrafts right past your boots.",
          mobs=["obsidian_gargoyle"], elevation=3))
    add(R("ac_soot_rafters", "The Soot Rafters", "foundries",
          "Thick black soot coats the riveted trusses where foundry hawks once nested. A narrow maintenance plank leads north toward the chimney ledge.",
          mobs=["cinder_imp", "obsidian_gargoyle"], elevation=3))
    add(R("ac_chimney_ledge", "The Chimney Ledge", "foundries",
          "A stone collar wraps around the main furnace stack where hot smoke curls into the open sky. Weather-worn steps link the foundry roof to the eastern rampart.",
          mobs=["pyre_basilisk"], landmark="Main furnace stack", elevation=4))
    add(R("ac_ash_pit_sump", "Ash-Pit Sump", "foundries",
          "Knee-deep drifts of warm grey ash fill a vaulted cellar beneath the bellows. Glowing coals wink like eyes when disturbed.",
          mobs=["ash_shambler", "pyre_basilisk"], elevation=1))
    add(R("ac_slag_drain_culvert", "Slag-Drain Culvert", "foundries",
          "Cooled rivers of rainbow-sheened glass seal the far end of this drainage tunnel. Forgotten smiths stashed salvage crates behind the slag pillars.",
          mobs=["furnace_construct", "cinder_shaman"], landmark="Glass slag pillars", elevation=1))

    # Sub-zone 3: Basalt Ramparts and Bell-Spire (12 rooms)
    add(R("ac_west_parapet", "Western Basalt Parapet", "ramparts",
          "Wind whistles through crenellations notched like dragon teeth along the western wall. Far below, the Cinder Road winds back toward the lowlands.",
          mobs=["obsidian_gargoyle"], elevation=3))
    add(R("ac_collapsed_merlon", "Collapsed Merlon Overhang", "ramparts",
          "Half the parapet has sheared away into the gorge, leaving a jagged stone shelf littered with old arrow shafts and scorched buckles.",
          mobs=["pyre_basilisk"], elevation=3))
    add(R("ac_ember_bastion", "The Ember Bastion", "ramparts",
          "A circular corner tower anchors the northwestern wall, its floor inlaid with a faded brass compass rose. A spiral stair ascends into the Bell-Spire.",
          mobs=["basalt_juggernaut"], landmark="Brass compass floor", elevation=3))
    add(R("ac_spire_stairs_low", "Lower Bell-Spire Stairs", "ramparts",
          "Tightly wound basalt steps hug a hollow central shaft where drafts howl upward like a forge chimney.",
          mobs=["cinder_imp", "cinder_shaman"], elevation=4))
    add(R("ac_spire_stairs_mid", "Upper Bell-Spire Stairs", "ramparts",
          "Arrow loops frame sweeping views of smoking crags and distant plains. Charred talon marks score the window ledges.",
          mobs=["obsidian_gargoyle"], elevation=5))
    add(R("ac_cracked_belfry", "The Cracked Belfry", "ramparts",
          "A bronze war-bell split clean down one flank hangs from charred oak beams. A cinder drake has claimed the open loft as its roaring perch.",
          mobs=["cinder_drake"], landmark="Split bronze war-bell", elevation=6))
    add(R("ac_archer_walk", "High Archer Walk", "ramparts",
          "Iron-shuttered firing slits line the northern curtain wall, each blackened from generations of pitch-arrows.",
          mobs=["slag_hound", "ash_inquisitor"], elevation=3))
    add(R("ac_signal_beacon", "The Signal Beacon Spur", "ramparts",
          "An iron cage packed with tarred pine logs hangs over the abyss on a counterweighted boom. Ash settles like grey snow on the chains.",
          mobs=["cinder_drake"], landmark="Tarred beacon cage", elevation=4))
    add(R("ac_east_parapet", "Eastern Basalt Parapet", "ramparts",
          "Heat from the foundry chimney rises along the inner face of this wall, keeping the flagstones dry even when storm clouds gather.",
          mobs=["basalt_juggernaut"], elevation=4))
    add(R("ac_gargoyle_perch", "Gargoyle Perch", "ramparts",
          "Four sculpted fiends crouch along the cornice here, though only three of them are actually stone.",
          mobs=["obsidian_gargoyle", "obsidian_gargoyle"], elevation=4))
    add(R("ac_cloister_bridge", "Bridge to the Cloister", "ramparts",
          "A slender stone viaduct spans a steaming fissure between the outer ramparts and the Ash-Priest Cloister. Iron lanterns swing empty in the hot breeze.",
          mobs=["ash_inquisitor"], landmark="Steaming fissure viaduct", elevation=4))
    add(R("ac_parapet_alcove", "Watchman's Cinder Alcove", "ramparts",
          "A recessed guard niche holds rusted halberd racks and a bench scorched by careless brazier coals.",
          mobs=["slag_hound"], elevation=3))

    # Sub-zone 4: The Ash-Priest Cloister (11 rooms)
    add(R("ac_censer_vestibule", "The Censer Vestibule", "cloister",
          "Bronze incense chains hang from a domed ceiling painted with faded solar wheels. Sister Vaelen keeps a quiet vigil near the dry font.",
          safe_camp=True, landmark="Solar wheel dome", elevation=4))
    add(R("ac_ash_nave", "Nave of the Ash-Priests", "cloister",
          "Rows of carved basalt pews face an altar cracked by rising magma vents. The air hums with dry, bitter incense.",
          mobs=["ash_inquisitor", "cinder_shaman"], elevation=4))
    add(R("ac_collapsed_scriptorium", "Collapsed Scriptorium", "cloister",
          "Toppled stone lecterns and carbonized scrolls lie under a fallen rib-vault. A few fire-proof brass cylinders still glint among the rubble.",
          mobs=["ash_shambler", "ash_inquisitor"], elevation=4))
    add(R("ac_charred_choir", "The Charred Choir", "cloister",
          "Tiered stone stalls rise behind the broken altar, stained dark from decades of burning resin.",
          mobs=["ash_inquisitor", "pyre_basilisk"], elevation=4))
    add(R("ac_reliquary_alcove", "Ash-Priest Reliquary Alcove", "cloister",
          "Glass-fronted niches display gilded bones and sealed brass urns. Several locks have been forced from the inside.",
          mobs=["ash_shambler"], elevation=4))
    add(R("ac_penitents_walk", "The Penitent's Walk", "cloister",
          "Flagstones etched with kneeling depressions curve around a sunken courtyard filled with white ash.",
          mobs=["basalt_juggernaut"], elevation=4))
    add(R("ac_incense_cistern", "The Incense Cistern", "cloister",
          "A deep stone basin holds hardened resin that smells sharply of myrrh and burnt cedar.",
          mobs=["pyre_basilisk", "cinder_shaman"], elevation=4))
    add(R("ac_sanctum_vestry", "Sanctum Vestry", "cloister",
          "Iron-bound robe chests line the walls beside a spiral trapdoor descending to the ossuary cellar. Northward, an obsidian causeway leads to the Keep.",
          mobs=["ash_inquisitor", "basalt_juggernaut"], elevation=4))
    add(R("ac_ossuary_cellar", "The Ossuary Cellar", "cloister",
          "Thousands of fire-blackened skulls sit stacked in neat arches around a damp basalt pillar. The air feels unnaturally heavy.",
          mobs=["ash_shambler", "ash_shambler", "cinder_shaman"], elevation=3))
    add(R("ac_obsidian_causeway", "The Obsidian Causeway", "cloister",
          "A mirror-smooth span of volcanic glass crosses a glowing magma vent toward the Crucible Keep. Every footstep rings like struck crystal.",
          mobs=["cinder_drake"], landmark="Volcanic glass bridge", elevation=4))
    add(R("ac_cloister_bell_niche", "Cloister Chime Niche", "cloister",
          "Three small iron hand-bells rest on a velvet cushion turned stiff with soot.",
          mobs=["cinder_imp"], elevation=4))

    # Sub-zone 5: The Crucible Keep (11 rooms)
    add(R("ac_keep_barbican", "Crucible Keep Barbican", "keep",
          "Slotted basalt pillars flank the inner keep's heavy bronze doors, embossed with crowned flames. Glowing veins pulse deep inside the masonry.",
          mobs=["basalt_juggernaut", "ash_inquisitor"], elevation=4))
    add(R("ac_heat_vent_hall", "Hall of Heat Vents", "keep",
          "Iron floor grates vent steady plumes of dry volcanic air that whip cloaks toward the vaulted ceiling.",
          mobs=["furnace_construct", "pyre_basilisk"], hazard="radiant_heat", elevation=4))
    add(R("ac_magma_siphon", "The Magma Siphon", "keep",
          "Thick bronze pipes draw molten rock from a glowing shaft to power the keep's hearths. The roar of subterranean pressure fills the cellar.",
          mobs=["furnace_construct", "cinder_drake"], elevation=3))
    add(R("ac_armory_of_cinders", "Armory of Cinders", "keep",
          "Racks of obsidian-edged halberds and scorched kite shields stand in disciplined rows. A wrought-iron stair climbs to the high gallery.",
          mobs=["basalt_juggernaut"], elevation=4))
    add(R("ac_high_gallery", "High Keep Gallery", "keep",
          "Slender arches overlook the barbican below, hung with singed crimson tapestries depicting the citadel's founding.",
          mobs=["obsidian_gargoyle", "ash_inquisitor"], elevation=5))
    add(R("ac_banner_balcony", "The Banner Balcony", "keep",
          "Iron standards fly tattered pennants stiffened by volcanic grit. A narrow stair drops down into the war council vault.",
          mobs=["cinder_drake"], elevation=5))
    add(R("ac_war_council_vault", "War Council Vault", "keep",
          "A massive relief map of the surrounding valleys sits carved into a central slab of black granite, marked with iron campaign pins.",
          mobs=["basalt_juggernaut", "cinder_shaman"], landmark="Granite war-map", elevation=4))
    add(R("ac_ashen_antechamber", "The Ashen Antechamber", "keep",
          "Braziers burn with smokeless white coals on either side of a grand obsidian staircase ascending to the throne. Silence presses down hard here.",
          mobs=["ash_inquisitor", "basalt_juggernaut"], elevation=4))
    add(R("ac_regents_treasury", "The Regent's Treasury", "keep",
          "Smashed iron coffers and melted silver ingots litter a reinforced vault behind a sprung trap-plate.",
          mobs=["furnace_construct", "obsidian_gargoyle"], elevation=4))
    add(R("ac_cinder_throne", "Throne of the Cinder Regent", "keep",
          "A circular obsidian hall open to the ash-lit sky. At its heart floats Cinder Regent Malakor above a roaring hearth-pit, crowned in living embers.",
          mobs=["cinder_regent_malakor"], landmark="Throne of living embers", elevation=6))
    add(R("ac_vent_overlook", "Caldera Vent Overlook", "keep",
          "A narrow stone balcony behind the throne reveals the glowing throat of the mountain itself.",
          mobs=["pyre_basilisk"], elevation=6))

    # --- Exits (carefully non-grid: zero 2x2 cardinal squares!) ---
    # Sub-zone 1
    L(rooms, "ac_cinder_road", "northeast", "ac_basalt_switchback")
    L(rooms, "ac_basalt_switchback", "east", "ac_charred_milestones")
    L(rooms, "ac_charred_milestones", "southeast", "ac_ash_watch_brazier")
    L(rooms, "ac_charred_milestones", "north", "ac_smelters_rest")
    L(rooms, "ac_smelters_rest", "northwest", "ac_broken_aqueduct")
    L(rooms, "ac_broken_aqueduct", "north", "ac_ash_gate_plaza")
    L(rooms, "ac_smelters_rest", "east", "ac_slag_ditch")
    L(rooms, "ac_slag_ditch", "north", "ac_portcullis_yard")
    L(rooms, "ac_portcullis_yard", "west", "ac_ash_gate_plaza")
    L(rooms, "ac_ash_gate_plaza", "up", "ac_gatehouse_arch")

    # Sub-zone 2 (Foundries)
    L(rooms, "ac_portcullis_yard", "east", "ac_foundry_intake")
    L(rooms, "ac_foundry_intake", "east", "ac_ore_crushers")
    L(rooms, "ac_ore_crushers", "southeast", "ac_bellows_hall")
    L(rooms, "ac_bellows_hall", "east", "ac_molten_trough")
    L(rooms, "ac_molten_trough", "south", "ac_quenching_vault")
    L(rooms, "ac_molten_trough", "north", "ac_casting_floor")
    L(rooms, "ac_casting_floor", "northwest", "ac_crucible_gallery")
    L(rooms, "ac_crucible_gallery", "west", "ac_ore_crushers")
    L(rooms, "ac_casting_floor", "up", "ac_overhead_catwalk")
    L(rooms, "ac_overhead_catwalk", "west", "ac_soot_rafters")
    L(rooms, "ac_soot_rafters", "north", "ac_chimney_ledge")
    L(rooms, "ac_bellows_hall", "down", "ac_ash_pit_sump")
    L(rooms, "ac_ash_pit_sump", "east", "ac_slag_drain_culvert")

    # Sub-zone 3 (Ramparts & Bell-Spire)
    L(rooms, "ac_gatehouse_arch", "north", "ac_west_parapet")
    L(rooms, "ac_west_parapet", "west", "ac_collapsed_merlon")
    L(rooms, "ac_west_parapet", "east", "ac_parapet_alcove")
    L(rooms, "ac_west_parapet", "northeast", "ac_ember_bastion")
    L(rooms, "ac_ember_bastion", "up", "ac_spire_stairs_low")
    L(rooms, "ac_spire_stairs_low", "up", "ac_spire_stairs_mid")
    L(rooms, "ac_spire_stairs_mid", "up", "ac_cracked_belfry")
    L(rooms, "ac_ember_bastion", "east", "ac_archer_walk")
    L(rooms, "ac_archer_walk", "north", "ac_signal_beacon")
    L(rooms, "ac_archer_walk", "southeast", "ac_east_parapet")
    L(rooms, "ac_east_parapet", "south", "ac_chimney_ledge")
    L(rooms, "ac_east_parapet", "east", "ac_gargoyle_perch")
    L(rooms, "ac_gargoyle_perch", "north", "ac_cloister_bridge")

    # Sub-zone 4 (Ash-Priest Cloister)
    L(rooms, "ac_cloister_bridge", "northeast", "ac_censer_vestibule")
    L(rooms, "ac_censer_vestibule", "east", "ac_cloister_bell_niche")
    L(rooms, "ac_censer_vestibule", "north", "ac_ash_nave")
    L(rooms, "ac_ash_nave", "west", "ac_collapsed_scriptorium")
    L(rooms, "ac_ash_nave", "east", "ac_charred_choir")
    L(rooms, "ac_charred_choir", "south", "ac_reliquary_alcove")
    L(rooms, "ac_reliquary_alcove", "southwest", "ac_censer_vestibule")
    L(rooms, "ac_ash_nave", "northwest", "ac_penitents_walk")
    L(rooms, "ac_penitents_walk", "north", "ac_incense_cistern")
    L(rooms, "ac_incense_cistern", "east", "ac_sanctum_vestry")
    L(rooms, "ac_sanctum_vestry", "south", "ac_charred_choir")
    L(rooms, "ac_sanctum_vestry", "down", "ac_ossuary_cellar")
    L(rooms, "ac_sanctum_vestry", "north", "ac_obsidian_causeway")

    # Sub-zone 5 (Crucible Keep)
    L(rooms, "ac_obsidian_causeway", "north", "ac_keep_barbican")
    L(rooms, "ac_keep_barbican", "northwest", "ac_heat_vent_hall")
    L(rooms, "ac_heat_vent_hall", "down", "ac_magma_siphon")
    L(rooms, "ac_heat_vent_hall", "north", "ac_armory_of_cinders")
    L(rooms, "ac_armory_of_cinders", "east", "ac_war_council_vault")
    L(rooms, "ac_war_council_vault", "southwest", "ac_keep_barbican")
    L(rooms, "ac_armory_of_cinders", "up", "ac_high_gallery")
    L(rooms, "ac_high_gallery", "east", "ac_banner_balcony")
    L(rooms, "ac_banner_balcony", "down", "ac_war_council_vault")
    L(rooms, "ac_war_council_vault", "north", "ac_ashen_antechamber")
    L(rooms, "ac_ashen_antechamber", "west", "ac_regents_treasury")
    L(rooms, "ac_ashen_antechamber", "up", "ac_cinder_throne")
    L(rooms, "ac_cinder_throne", "north", "ac_vent_overlook")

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
