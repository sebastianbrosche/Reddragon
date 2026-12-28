"""
Extra Gnosis newbie areas (13 to 24), redesigned Newbie Ocean (Area 5),
and deadpan once-a-minute idle emotes for all 24 Gnosis newbie areas.

Every vermin/beast mob has sentient=False (zero coins, zero forged gear)
and a valid anatomy archetype from world.anatomy.
All idle emotes wrap cleanly inside 36 columns with zero em or en dashes.
"""

# Redesigned Area 5 (Newbie Ocean) mobs:
# Beach/shore only: crabs, seagulls, sandpiper, tidepool snail.
# Underwater only: guppies, lobsters, octopuses, and reef fish.
OCEAN_NEWBIE_MOBS = {
    # Beach / shore mobs (never underwater)
    "seagull": {
        "key": "seagull",
        "short": "seagull",
        "aliases": ["gull", "bird"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 55,
        "attack": "pecks", "weight_kg": 1.1,
        "sentient": False, "anatomy": "avian",
        "desc": "A loud 42 cm coastal gull eyeing your pockets for unguarded snacks.",
    },
    "greedy_seagull": {
        "key": "greedy seagull",
        "short": "greedy seagull",
        "aliases": ["gull", "seagull", "greedy"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 65,
        "attack": "pecks", "weight_kg": 1.4,
        "sentient": False, "anatomy": "avian",
        "desc": "A broad-winged 46 cm gull with a stolen sardine tail poking from its beak.",
    },
    "plump_seagull": {
        "key": "plump seagull",
        "short": "plump seagull",
        "aliases": ["gull", "seagull", "plump"],
        "level": 2, "hp": 28, "dmg_min": 2, "dmg_max": 4, "xp": 90,
        "attack": "buffets", "weight_kg": 1.9,
        "sentient": False, "anatomy": "avian",
        "desc": "A well-fed 48 cm pier gull that refuses to yield an inch of beach.",
    },
    "shore_crab": {
        "key": "shore crab",
        "short": "shore crab",
        "aliases": ["crab", "shore"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 60,
        "attack": "pinches", "weight_kg": 0.9,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A mottled green 18 cm crab scuttling sideways across wet pebbles.",
    },
    "hermit_crab": {
        "key": "hermit crab",
        "short": "hermit crab",
        "aliases": ["crab", "hermit"],
        "level": 1, "hp": 24, "dmg_min": 1, "dmg_max": 3, "xp": 70,
        "attack": "snips", "weight_kg": 1.2,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A cautious 16 cm crab hauling a chipped whelk shell like rent-free armor.",
    },
    "sand_crab": {
        "key": "sand crab",
        "short": "sand crab",
        "aliases": ["crab", "sand"],
        "level": 2, "hp": 28, "dmg_min": 2, "dmg_max": 4, "xp": 85,
        "attack": "pinches", "weight_kg": 1.1,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A pale 20 cm crab bursting out of warm beach sand with raised claws.",
    },
    "sandpiper": {
        "key": "sandpiper",
        "short": "sandpiper",
        "aliases": ["piper", "bird"],
        "level": 1, "hp": 16, "dmg_min": 1, "dmg_max": 2, "xp": 50,
        "attack": "jabs", "weight_kg": 0.3,
        "sentient": False, "anatomy": "avian",
        "desc": "A 22 cm wading bird sprinting ahead of every wave on twig-thin legs.",
    },
    "tidepool_snail": {
        "key": "tidepool snail",
        "short": "tidepool snail",
        "aliases": ["snail", "tidepool"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 2, "xp": 55,
        "attack": "rasps", "weight_kg": 0.6,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A thick-shelled 14 cm sea snail clinging stubbornly to a wet boulder.",
    },
    # Underwater ocean mobs (zero crabs!)
    "silver_guppy": {
        "key": "silver guppy",
        "short": "silver guppy",
        "aliases": ["guppy", "fish", "silver"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 60,
        "attack": "nips", "weight_kg": 0.2,
        "sentient": False, "anatomy": "serpent",
        "desc": "A quick 10 cm flash of silver scales darting through sunlit water.",
    },
    "bright_guppy": {
        "key": "bright guppy",
        "short": "bright guppy",
        "aliases": ["guppy", "fish", "bright"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 65,
        "attack": "nips", "weight_kg": 0.25,
        "sentient": False, "anatomy": "serpent",
        "desc": "A neon-finned 12 cm guppy with far more attitude than body mass.",
    },
    "reef_perch": {
        "key": "reef perch",
        "short": "reef perch",
        "aliases": ["perch", "fish"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 95,
        "attack": "bites", "weight_kg": 1.6,
        "sentient": False, "anatomy": "serpent",
        "desc": "A spiny 32 cm reef fish patrolling a coral ledge with glaring yellow eyes.",
    },
    "striped_minnow": {
        "key": "striped minnow",
        "short": "striped minnow",
        "aliases": ["minnow", "fish"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 55,
        "attack": "darts at", "weight_kg": 0.3,
        "sentient": False, "anatomy": "serpent",
        "desc": "A sleek 15 cm banded fish weaving in and out of swaying kelp.",
    },
    "pufferfish": {
        "key": "pufferfish",
        "short": "pufferfish",
        "aliases": ["puffer", "fish"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 115,
        "attack": "pricks", "weight_kg": 2.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A round 25 cm spiny fish inflated into a grumpy floating pincushion.",
    },
    "razor_sardine": {
        "key": "razor sardine",
        "short": "razor sardine",
        "aliases": ["sardine", "fish"],
        "level": 2, "hp": 26, "dmg_min": 2, "dmg_max": 4, "xp": 90,
        "attack": "nips", "weight_kg": 0.5,
        "sentient": False, "anatomy": "serpent",
        "desc": "A sharp-finned 20 cm silver fish that swims like a thrown knife.",
    },
    "spiny_lobster": {
        "key": "spiny lobster",
        "short": "spiny lobster",
        "aliases": ["lobster", "spiny"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 5, "xp": 130,
        "attack": "snaps at", "weight_kg": 2.8,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A crimson 38 cm reef lobster waving two long antennae and heavy claws.",
    },
    "reef_lobster": {
        "key": "reef lobster",
        "short": "reef lobster",
        "aliases": ["lobster", "reef"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 5, "xp": 160,
        "attack": "clamps", "weight_kg": 3.4,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A scarred 44 cm lobster guarding a crevice under the coral shelf.",
    },
    "ink_octopus": {
        "key": "ink octopus",
        "short": "ink octopus",
        "aliases": ["octopus", "ink"],
        "level": 2, "hp": 38, "dmg_min": 2, "dmg_max": 5, "xp": 140,
        "attack": "lashes", "weight_kg": 3.8,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A coiled 65 cm octopus shifting colors and clouding the kelp with dark ink.",
    },
    "spotted_octopus": {
        "key": "spotted octopus",
        "short": "spotted octopus",
        "aliases": ["octopus", "spotted"],
        "level": 3, "hp": 48, "dmg_min": 3, "dmg_max": 6, "xp": 185,
        "attack": "whips", "weight_kg": 4.9,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A clever 80 cm ringed octopus wrapped around a sunken iron anchor.",
    },
}

# 48 brand-new distinct species across Areas 13 to 24 (Lv 1 to 3, 50 to 200 XP).
EXTRA_NEWBIE_MOBS = {
    # 13. Fungal Cellar (Lv 1-2)
    "cap_shroomling": {
        "key": "cap shroomling",
        "short": "cap shroomling",
        "aliases": ["shroomling", "mushroom", "shroom"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 60,
        "attack": "headbutts", "weight_kg": 2.5,
        "sentient": False, "anatomy": "construct",
        "desc": "A waddling 40 cm spotted mushroom with stubborn stubby roots.",
    },
    "cellar_slug": {
        "key": "cellar slug",
        "short": "cellar slug",
        "aliases": ["slug"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 2, "xp": 55,
        "attack": "slimes", "weight_kg": 1.8,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A glistening 35 cm grey slug leaving silver trails over wine barrels.",
    },
    "cork_beetle": {
        "key": "cork beetle",
        "short": "cork beetle",
        "aliases": ["beetle", "cork"],
        "level": 1, "hp": 24, "dmg_min": 1, "dmg_max": 3, "xp": 70,
        "attack": "nips", "weight_kg": 0.9,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A shiny brown 18 cm beetle drunk on leaking elderberry casks.",
    },
    "mold_puff": {
        "key": "mold puff",
        "short": "mold puff",
        "aliases": ["puff", "mold", "spore"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 110,
        "attack": "chokes", "weight_kg": 3.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A floating 45 cm ball of green cellar fuzz that sneezes spores.",
    },

    # 14. Clockwork Attic (Lv 1-2)
    "tin_mouse": {
        "key": "tin mouse",
        "short": "tin mouse",
        "aliases": ["mouse", "tin"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 55,
        "attack": "bumps", "weight_kg": 0.7,
        "sentient": False, "anatomy": "construct",
        "desc": "A 15 cm wind-up mouse with a spinning brass key stuck in its back.",
    },
    "windup_soldier": {
        "key": "wind-up soldier",
        "short": "wind-up soldier",
        "aliases": ["soldier", "windup", "toy"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 115,
        "attack": "prods", "weight_kg": 3.2,
        "sentient": False, "anatomy": "construct",
        "desc": "A 45 cm painted tin grenadier marching stiffly with a blunt bayonet.",
    },
    "brass_beetle": {
        "key": "brass beetle",
        "short": "brass beetle",
        "aliases": ["beetle", "brass"],
        "level": 1, "hp": 24, "dmg_min": 1, "dmg_max": 3, "xp": 75,
        "attack": "clamps", "weight_kg": 1.6,
        "sentient": False, "anatomy": "construct",
        "desc": "A ticking 22 cm clockwork scarab snapping at stray shoelaces.",
    },
    "velvet_moth": {
        "key": "velvet moth",
        "short": "velvet moth",
        "aliases": ["moth", "velvet"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 60,
        "attack": "flutters at", "weight_kg": 0.4,
        "sentient": False, "anatomy": "avian",
        "desc": "A dusty 30 cm attic moth with an appetite for expensive cloaks.",
    },

    # 15. Peat Bog (Lv 1-2)
    "plump_toad": {
        "key": "plump toad",
        "short": "plump toad",
        "aliases": ["toad", "frog"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 60,
        "attack": "slaps", "weight_kg": 1.5,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A warty 25 cm bog toad blinking slowly with pure disdain.",
    },
    "peat_leech": {
        "key": "peat leech",
        "short": "peat leech",
        "aliases": ["leech", "peat"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 65,
        "attack": "latches onto", "weight_kg": 0.8,
        "sentient": False, "anatomy": "serpent",
        "desc": "A slick 40 cm black leech undulating through tea-dark bog water.",
    },
    "marsh_newt": {
        "key": "marsh newt",
        "short": "marsh newt",
        "aliases": ["newt", "marsh"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 60,
        "attack": "nips", "weight_kg": 0.6,
        "sentient": False, "anatomy": "quadruped",
        "desc": "An orange-bellied 28 cm newt perched on a rotting tussock.",
    },
    "bog_wisp": {
        "key": "bog wisp",
        "short": "bog wisp",
        "aliases": ["wisp", "bog"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 120,
        "attack": "singes", "weight_kg": 0.2,
        "sentient": False, "anatomy": "spectral",
        "desc": "A pale blue lantern of swamp gas bobbing mockingly over deep mud.",
    },

    # 16. Salt Flats (Lv 1-2)
    "salt_lizard": {
        "key": "salt lizard",
        "short": "salt lizard",
        "aliases": ["lizard", "salt"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 65,
        "attack": "whips", "weight_kg": 1.4,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A crusty white 45 cm lizard darting between cracked salt polygons.",
    },
    "glass_scorpion": {
        "key": "glass scorpion",
        "short": "glass scorpion",
        "aliases": ["scorpion", "glass"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 115,
        "attack": "stings", "weight_kg": 1.1,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A translucent 26 cm scorpion clicking its stinger in the glare.",
    },
    "brine_beetle": {
        "key": "brine beetle",
        "short": "brine beetle",
        "aliases": ["beetle", "brine"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 60,
        "attack": "bites", "weight_kg": 0.8,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A salt-frosted 16 cm beetle rolling a crusted pellet across the flat.",
    },
    "alkali_fox": {
        "key": "alkali fox",
        "short": "alkali fox",
        "aliases": ["fox", "alkali"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 120,
        "attack": "snaps at", "weight_kg": 4.5,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A big-eared 60 cm pale fox squinting through the salt haze.",
    },

    # 17. Old Orchard (Lv 1-2)
    "cider_wasp": {
        "key": "cider wasp",
        "short": "cider wasp",
        "aliases": ["wasp", "cider"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 60,
        "attack": "stings", "weight_kg": 0.2,
        "sentient": False, "anatomy": "avian",
        "desc": "A tipsy 12 cm yellowjacket orbiting a pile of fermenting apples.",
    },
    "orchard_crow": {
        "key": "orchard crow",
        "short": "orchard crow",
        "aliases": ["crow", "bird"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 65,
        "attack": "pecks", "weight_kg": 0.9,
        "sentient": False, "anatomy": "avian",
        "desc": "A glossy 45 cm crow cawing insults from a crooked apple bough.",
    },
    "prickle_hedgehog": {
        "key": "prickle hedgehog",
        "short": "prickle hedgehog",
        "aliases": ["hedgehog", "prickle"],
        "level": 1, "hp": 26, "dmg_min": 1, "dmg_max": 3, "xp": 75,
        "attack": "spikes", "weight_kg": 1.3,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A round 25 cm hedgehog bristling with needles and windfall leaves.",
    },
    "apple_worm": {
        "key": "giant apple worm",
        "short": "giant apple worm",
        "aliases": ["worm", "apple worm"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 110,
        "attack": "gnaws", "weight_kg": 2.2,
        "sentient": False, "anatomy": "serpent",
        "desc": "A plump 60 cm orchard grub wriggling out of a hollowed cider barrel.",
    },

    # 18. Mill Creek (Lv 1-2)
    "creek_crayfish": {
        "key": "creek crayfish",
        "short": "creek crayfish",
        "aliases": ["crayfish", "crawdad"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 60,
        "attack": "pinches", "weight_kg": 0.7,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A blue-shelled 18 cm crayfish backing away with twin pincers raised.",
    },
    "snap_turtle": {
        "key": "snapping turtle",
        "short": "snapping turtle",
        "aliases": ["turtle", "snapper"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 4, "xp": 120,
        "attack": "snaps at", "weight_kg": 6.5,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A moss-backed 40 cm turtle with a beak built for removing fingers.",
    },
    "river_otter": {
        "key": "river otter",
        "short": "river otter",
        "aliases": ["otter", "river"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 110,
        "attack": "nips", "weight_kg": 7.2,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A sleek 85 cm brown otter juggling a smooth creek pebble.",
    },
    "water_vole": {
        "key": "water vole",
        "short": "water vole",
        "aliases": ["vole", "water"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 2, "xp": 50,
        "attack": "nibbles", "weight_kg": 0.4,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A damp 20 cm riverbank vole defending a reed burrow.",
    },

    # 19. Dusty Belfry (Lv 2-3)
    "belfry_bat": {
        "key": "belfry bat",
        "short": "belfry bat",
        "aliases": ["bat", "belfry"],
        "level": 2, "hp": 28, "dmg_min": 2, "dmg_max": 4, "xp": 100,
        "attack": "swoops at", "weight_kg": 0.9,
        "sentient": False, "anatomy": "avian",
        "desc": "A leathery 45 cm tower bat hanging upside down and shrieking.",
    },
    "soot_owl": {
        "key": "soot owl",
        "short": "soot owl",
        "aliases": ["owl", "soot"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 5, "xp": 125,
        "attack": "rakes", "weight_kg": 2.4,
        "sentient": False, "anatomy": "avian",
        "desc": "A grey-feathered 52 cm barn owl rotating its head at an unsettling angle.",
    },
    "chalk_gargoyle": {
        "key": "chalk gargoyle",
        "short": "chalk gargoyle",
        "aliases": ["gargoyle", "chalk"],
        "level": 3, "hp": 46, "dmg_min": 3, "dmg_max": 5, "xp": 165,
        "attack": "claws", "weight_kg": 28.0,
        "sentient": False, "anatomy": "construct",
        "desc": "A chipped 90 cm limestone imp that hops off its ledge to bite.",
    },
    "bell_gremlin": {
        "key": "bell gremlin",
        "short": "bell gremlin",
        "aliases": ["gremlin", "bell"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 6, "xp": 175,
        "attack": "whacks", "weight_kg": 18.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A lanky 95 cm belfry pest swinging a stolen bronze clapper.",
    },

    # 20. Glass Greenhouse (Lv 2-3)
    "snap_vine": {
        "key": "snapping vine",
        "short": "snapping vine",
        "aliases": ["vine", "snap"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 115,
        "attack": "lashes", "weight_kg": 4.0,
        "sentient": False, "anatomy": "serpent",
        "desc": "A 1.4 m thorny creeper coiling out of a cracked terracotta pot.",
    },
    "dew_slime": {
        "key": "dew slime",
        "short": "dew slime",
        "aliases": ["slime", "dew", "ooze"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 4, "xp": 120,
        "attack": "splashes", "weight_kg": 5.5,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A clear green 50 cm blob full of trapped petals and bad intentions.",
    },
    "thorn_mantis": {
        "key": "thorn mantis",
        "short": "thorn mantis",
        "aliases": ["mantis", "thorn"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 6, "xp": 170,
        "attack": "slashes", "weight_kg": 2.6,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A razor-armed 55 cm praying mantis disguised as a rose stem.",
    },
    "pollen_hornet": {
        "key": "pollen hornet",
        "short": "pollen hornet",
        "aliases": ["hornet", "pollen"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 5, "xp": 115,
        "attack": "stings", "weight_kg": 0.4,
        "sentient": False, "anatomy": "avian",
        "desc": "A fuzzy gold 18 cm hornet humming like a tiny angry saw.",
    },

    # 21. Abandoned Bakery (Lv 2-3)
    "dough_lump": {
        "key": "risen dough golem",
        "short": "risen dough lump",
        "aliases": ["dough", "lump", "slime"],
        "level": 2, "hp": 38, "dmg_min": 2, "dmg_max": 4, "xp": 125,
        "attack": "smothers", "weight_kg": 8.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A yeasty 60 cm mound of sourdough that refuses to stay in its pan.",
    },
    "flour_pigeon": {
        "key": "flour pigeon",
        "short": "flour pigeon",
        "aliases": ["pigeon", "flour", "bird"],
        "level": 2, "hp": 28, "dmg_min": 2, "dmg_max": 4, "xp": 95,
        "attack": "pecks", "weight_kg": 0.9,
        "sentient": False, "anatomy": "avian",
        "desc": "A chalk-white 35 cm bakery pigeon coughing puffs of rye flour.",
    },
    "yeast_imp": {
        "key": "yeast imp",
        "short": "yeast imp",
        "aliases": ["imp", "yeast"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 5, "xp": 165,
        "attack": "swats", "weight_kg": 15.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A flour-caked 85 cm oven imp brandishing a charred rolling pin.",
    },
    "crust_beetle": {
        "key": "crust beetle",
        "short": "crust beetle",
        "aliases": ["beetle", "crust"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 110,
        "attack": "crunches", "weight_kg": 1.2,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A bread-brown 20 cm pantry beetle chewing through hardtack tins.",
    },

    # 22. Bone Quarry (Lv 2-3)
    "chalk_skeleton": {
        "key": "chalk skeleton",
        "short": "chalk skeleton",
        "aliases": ["skeleton", "chalk"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 5, "xp": 135,
        "attack": "clatters at", "weight_kg": 16.0,
        "sentient": False, "anatomy": "skeletal",
        "desc": "A dusty 1.6 m quarry skeleton missing two ribs and its temper.",
    },
    "marrow_hound": {
        "key": "marrow hound",
        "short": "marrow hound",
        "aliases": ["hound", "marrow", "dog"],
        "level": 3, "hp": 46, "dmg_min": 3, "dmg_max": 6, "xp": 175,
        "attack": "snaps at", "weight_kg": 14.0,
        "sentient": False, "anatomy": "skeletal",
        "desc": "A rattling 75 cm bone dog that still chases anything that moves.",
    },
    "quarry_vulture": {
        "key": "quarry vulture",
        "short": "quarry vulture",
        "aliases": ["vulture", "quarry", "bird"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 5, "xp": 125,
        "attack": "tears at", "weight_kg": 4.2,
        "sentient": False, "anatomy": "avian",
        "desc": "A bald-headed 70 cm vulture waiting optimistically for you to trip.",
    },
    "rib_crawler": {
        "key": "rib crawler",
        "short": "rib crawler",
        "aliases": ["crawler", "rib"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 110,
        "attack": "scratches", "weight_kg": 5.0,
        "sentient": False, "anatomy": "skeletal",
        "desc": "A scuttling ribcage walking briskly on six crooked finger bones.",
    },

    # 23. Ember Kiln (Lv 3)
    "cinder_newt": {
        "key": "cinder newt",
        "short": "cinder newt",
        "aliases": ["newt", "cinder", "salamander"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 5, "xp": 165,
        "attack": "scorches", "weight_kg": 2.4,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A glowing 42 cm fire salamander basking on warm kiln bricks.",
    },
    "ash_beetle": {
        "key": "ash beetle",
        "short": "ash beetle",
        "aliases": ["beetle", "ash"],
        "level": 3, "hp": 42, "dmg_min": 3, "dmg_max": 5, "xp": 155,
        "attack": "sears", "weight_kg": 1.8,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A charcoal-shelled 25 cm beetle crackling with live embers.",
    },
    "soot_imp": {
        "key": "soot imp",
        "short": "soot imp",
        "aliases": ["imp", "soot"],
        "level": 3, "hp": 48, "dmg_min": 3, "dmg_max": 6, "xp": 185,
        "attack": "pokes", "weight_kg": 17.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A grinning 90 cm chimney imp waving a hot iron poker.",
    },
    "kiln_elemental": {
        "key": "kiln ember sprite",
        "short": "kiln spark",
        "aliases": ["spark", "kiln", "elemental"],
        "level": 3, "hp": 52, "dmg_min": 3, "dmg_max": 6, "xp": 195,
        "attack": "blisters", "weight_kg": 12.0,
        "sentient": False, "anatomy": "construct",
        "desc": "A compact 80 cm stack of red-hot bricks animated by leftover heat.",
    },

    # 24. Frost Hollow (Lv 3)
    "rime_hare": {
        "key": "rime hare",
        "short": "rime hare",
        "aliases": ["hare", "rime", "rabbit"],
        "level": 3, "hp": 40, "dmg_min": 3, "dmg_max": 5, "xp": 155,
        "attack": "kicks", "weight_kg": 3.8,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A frost-furred 48 cm snow hare thumping the ice with frozen heels.",
    },
    "icicle_sprite": {
        "key": "icicle sprite",
        "short": "icicle sprite",
        "aliases": ["sprite", "icicle"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 6, "xp": 175,
        "attack": "chills", "weight_kg": 0.5,
        "sentient": False, "anatomy": "spectral",
        "desc": "A sharp-tongued 55 cm shimmer of cold mist tossing frost needles.",
    },
    "frost_fox": {
        "key": "frost fox",
        "short": "frost fox",
        "aliases": ["fox", "frost"],
        "level": 3, "hp": 46, "dmg_min": 3, "dmg_max": 6, "xp": 180,
        "attack": "bites", "weight_kg": 5.6,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A white-pelted 65 cm hollow fox with breath like freezer fog.",
    },
    "glacier_cub": {
        "key": "glacier cub",
        "short": "glacier cub",
        "aliases": ["cub", "glacier", "bear"],
        "level": 3, "hp": 54, "dmg_min": 3, "dmg_max": 6, "xp": 200,
        "attack": "mauls", "weight_kg": 32.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A stocky 1.1 m pale bear cub annoyed that you woke its nap.",
    },
}

# Redesigned Area 5: Newbie Ocean (Guppy Island)
NEWBIE_OCEAN_AREA = {
    "id": "newbie_ocean",
    "name": "Newbie Ocean",
    "short": "Newbie Ocean",
    "aliases": ["ocean", "newbie ocean", "guppy", "island", "shore", "5"],
    "level_band": "1-3",
    "blurb": "Beach crabs, seagulls, Ahab's shack, underwater reef.",
    "entry": "no_pier",
    "rooms": [
        {
            "id": "no_pier",
            "title": "Weathered Timber Pier",
            "desc": (
                "Salt-bleached planks creak 2 m above clear surf around Guppy Island. "
                "A crooked shack sits by the pilings (|wenter shack|n), and a portal "
                "hums by the bollard (|wportal|n)."
            ),
            "exits": {
                "north": "no_north_beach",
                "east": "no_east_beach",
                "south": "no_south_beach",
                "shack": "no_shack",
            },
            "mobs": ["seagull", "greedy_seagull"],
        },
        {
            "id": "no_shack",
            "title": "Ahab's Weathered Shack",
            "desc": (
                "Driftwood walls smell of tar, dried kelp, and old brine. Coiled "
                "nets hang beside a brass barometer. Type |wout|n for the pier."
            ),
            "exits": {"out": "no_pier"},
            "mobs": [],
            "peaceful": True,
        },
        {
            "id": "no_north_beach",
            "title": "North Pebble Beach",
            "desc": (
                "Wet shingle rings the north shore, noisy with gulls and scuttling "
                "crabs. Clear water drops off to the reef (|wdive|n)."
            ),
            "exits": {
                "south": "no_pier",
                "east": "no_east_beach",
                "dive": "no_reef",
            },
            "mobs": ["shore_crab", "plump_seagull", "sandpiper"],
        },
        {
            "id": "no_east_beach",
            "title": "East Shell Shore",
            "desc": (
                "Sun-warmed sand and crushed shells line the eastern beach, thick "
                "with crabs and wheeling gulls. Dark kelp sways offshore (|wdive|n)."
            ),
            "exits": {
                "west": "no_pier",
                "north": "no_north_beach",
                "south": "no_south_beach",
                "dive": "no_kelp",
            },
            "mobs": ["hermit_crab", "sand_crab", "seagull"],
        },
        {
            "id": "no_south_beach",
            "title": "South Driftwood Cove",
            "desc": (
                "Bleached driftwood piles along the southern beach where crabs "
                "click over tidal rocks and gulls squabble overhead."
            ),
            "exits": {
                "north": "no_pier",
                "east": "no_east_beach",
                "shack": "no_shack",
            },
            "mobs": ["shore_crab", "tidepool_snail", "greedy_seagull"],
        },
        {
            "id": "no_reef",
            "title": "Shallow Reef",
            "desc": (
                "Sunbeams slice through 4 m of cool blue seawater teeming with "
                "darting guppies and reef perch. Swim |wup|n to surface."
            ),
            "exits": {
                "up": "no_north_beach",
                "east": "no_kelp",
                "south": "no_coral",
            },
            "mobs": ["silver_guppy", "bright_guppy", "reef_perch"],
            "underwater": True,
            "surface_room": "no_north_beach",
        },
        {
            "id": "no_kelp",
            "title": "Kelp Bed",
            "desc": (
                "Tall ribbons of brown kelp sway in the underwater current, "
                "hiding spiny lobsters, minnows, and coiled octopuses."
            ),
            "exits": {
                "up": "no_east_beach",
                "west": "no_reef",
                "south": "no_anchor",
            },
            "mobs": ["spiny_lobster", "striped_minnow", "ink_octopus"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
        {
            "id": "no_coral",
            "title": "Coral Shelf",
            "desc": (
                "Jagged pink coral shelves drop into deeper blue water where "
                "pufferfish, sardines, and scarred lobsters patrol."
            ),
            "exits": {
                "north": "no_reef",
                "east": "no_anchor",
            },
            "mobs": ["pufferfish", "reef_lobster", "razor_sardine"],
            "underwater": True,
            "surface_room": "no_north_beach",
        },
        {
            "id": "no_anchor",
            "title": "Sunken Anchor",
            "desc": (
                "A barnacle-crusted iron anchor lies 6 m down on pale sand, "
                "circled by guppies and a watchful spotted octopus."
            ),
            "exits": {
                "north": "no_kelp",
                "west": "no_coral",
            },
            "mobs": ["spotted_octopus", "silver_guppy"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
    ],
}

# Areas 13 to 24 (12 fresh original Gnosis starter areas)
EXTRA_NEWBIE_AREAS = [
    {
        "id": "fungal_cellar",
        "name": "Fungal Cellar",
        "short": "Fungal Cellar",
        "aliases": ["fungal", "cellar", "fungal cellar", "mushroom", "13"],
        "level_band": "1-2",
        "blurb": "Damp monastery casks, slugs, shroomlings.",
        "entry": "fc_steps",
        "rooms": [
            {
                "id": "fc_steps",
                "title": "Cellar Steps",
                "desc": (
                    "Slick stone stairs descend into cool air smelling of wet oak "
                    "and elderberry wine. A return portal glows here (|wportal|n)."
                ),
                "exits": {"north": "fc_racks", "east": "fc_vats"},
                "mobs": ["cellar_slug"],
            },
            {
                "id": "fc_racks",
                "title": "Dusty Bottle Racks",
                "desc": (
                    "Sagging pine racks hold cobwebbed bottles while spotted "
                    "mushrooms sprout straight out of the mortar."
                ),
                "exits": {"south": "fc_steps", "east": "fc_vault"},
                "mobs": ["cap_shroomling", "cork_beetle"],
            },
            {
                "id": "fc_vats",
                "title": "Leaking Cask Row",
                "desc": (
                    "Three enormous oak casks drip purple puddles across the flagstone "
                    "floor, drawing tipsy beetles."
                ),
                "exits": {"west": "fc_steps", "north": "fc_vault"},
                "mobs": ["cork_beetle", "cellar_slug"],
            },
            {
                "id": "fc_vault",
                "title": "Spore Vault",
                "desc": (
                    "Velvety green mold blankets the brick ceiling, drifting lazily "
                    "down around forgotten vintage barrels."
                ),
                "exits": {"west": "fc_racks", "south": "fc_vats"},
                "mobs": ["mold_puff", "cap_shroomling"],
            },
        ],
    },
    {
        "id": "clockwork_attic",
        "name": "Clockwork Attic",
        "short": "Clockwork Attic",
        "aliases": ["clockwork", "attic", "clockwork attic", "toys", "14"],
        "level_band": "1-2",
        "blurb": "Escaped brass toys, moths, ticking gears.",
        "entry": "ca_landing",
        "rooms": [
            {
                "id": "ca_landing",
                "title": "Dusty Attic Landing",
                "desc": (
                    "Clogged gears and cedar trunks crowd the loft beneath pitched "
                    "rafters. A return portal ticks softly here (|wportal|n)."
                ),
                "exits": {"north": "ca_bench", "east": "ca_rafters"},
                "mobs": ["tin_mouse"],
            },
            {
                "id": "ca_bench",
                "title": "Watchmaker's Bench",
                "desc": (
                    "A 3 m oak workbench overflows with coiled springs, lenses, and "
                    "unruly brass scarabs."
                ),
                "exits": {"south": "ca_landing", "east": "ca_clock"},
                "mobs": ["brass_beetle", "tin_mouse"],
            },
            {
                "id": "ca_rafters",
                "title": "Moth-Eaten Rafters",
                "desc": (
                    "Old winter coats dangle from iron hooks while dusty moths "
                    "circle a cracked dormer window."
                ),
                "exits": {"west": "ca_landing", "north": "ca_clock"},
                "mobs": ["velvet_moth"],
            },
            {
                "id": "ca_clock",
                "title": "Great Gear Alcove",
                "desc": (
                    "A stalled 2 m brass clock face leans against the chimney, "
                    "guarded by marching tin soldiers."
                ),
                "exits": {"west": "ca_bench", "south": "ca_rafters"},
                "mobs": ["windup_soldier", "brass_beetle"],
            },
        ],
    },
    {
        "id": "peat_bog",
        "name": "Peat Bog",
        "short": "Peat Bog",
        "aliases": ["peat", "bog", "peat bog", "swamp", "15"],
        "level_band": "1-2",
        "blurb": "Squelchy moor, plump toads, leeches, wisps.",
        "entry": "pb_plank",
        "rooms": [
            {
                "id": "pb_plank",
                "title": "Sunken Boardwalk",
                "desc": (
                    "Half-rotted planks float over dark peat moss that smells of "
                    "wet smoke. A return portal hovers by a post (|wportal|n)."
                ),
                "exits": {"north": "pb_reed", "east": "pb_pool"},
                "mobs": ["plump_toad"],
            },
            {
                "id": "pb_reed",
                "title": "Tussock Flats",
                "desc": (
                    "Spongy clumps of sedge give underfoot while bright-bellied "
                    "newts dart into tea-colored puddles."
                ),
                "exits": {"south": "pb_plank", "east": "pb_cairn"},
                "mobs": ["marsh_newt", "plump_toad"],
            },
            {
                "id": "pb_pool",
                "title": "Black Peat Pool",
                "desc": (
                    "Still black water reflects the grey sky, broken only by slow "
                    "bubbles and hungry leeches."
                ),
                "exits": {"west": "pb_plank", "north": "pb_cairn"},
                "mobs": ["peat_leech"],
            },
            {
                "id": "pb_cairn",
                "title": "Mossy Bog Cairn",
                "desc": (
                    "A tilted stack of grey fieldstones marks an old crossing where "
                    "pale wisps drift lazily over the mire."
                ),
                "exits": {"west": "pb_reed", "south": "pb_pool"},
                "mobs": ["bog_wisp", "peat_leech"],
            },
        ],
    },
    {
        "id": "salt_flats",
        "name": "Salt Flats",
        "short": "Salt Flats",
        "aliases": ["salt", "flats", "salt flats", "16"],
        "level_band": "1-2",
        "blurb": "Glaring white crust, lizards, scorpions.",
        "entry": "sf2_edge",
        "rooms": [
            {
                "id": "sf2_edge",
                "title": "Crusty Salt Rim",
                "desc": (
                    "Blinding white salt crunches underfoot across an endless dry "
                    "lakebed. A return portal shimmers here (|wportal|n)."
                ),
                "exits": {"north": "sf2_pans", "east": "sf2_crust"},
                "mobs": ["brine_beetle"],
            },
            {
                "id": "sf2_pans",
                "title": "Evaporation Pans",
                "desc": (
                    "Low mud dikes frame shallow pink brine pools where pale lizards "
                    "bask on wooden sluice gates."
                ),
                "exits": {"south": "sf2_edge", "east": "sf2_cairn"},
                "mobs": ["salt_lizard", "brine_beetle"],
            },
            {
                "id": "sf2_crust",
                "title": "Mirror Salt Crust",
                "desc": (
                    "Hexagonal ridges of hard salt glare under the sun, sheltering "
                    "glass scorpions in every crack."
                ),
                "exits": {"west": "sf2_edge", "north": "sf2_cairn"},
                "mobs": ["glass_scorpion"],
            },
            {
                "id": "sf2_cairn",
                "title": "Smuggler's Salt Cairn",
                "desc": (
                    "Stacked blocks of raw salt form a windbreak beside a faded "
                    "canvas marker and watchful alkali foxes."
                ),
                "exits": {"west": "sf2_pans", "south": "sf2_crust"},
                "mobs": ["alkali_fox", "salt_lizard"],
            },
        ],
    },
    {
        "id": "old_orchard",
        "name": "Old Orchard",
        "short": "Old Orchard",
        "aliases": ["orchard", "old orchard", "apples", "17"],
        "level_band": "1-2",
        "blurb": "Cider trees, crows, wasps, hedgehogs.",
        "entry": "oo_stile",
        "rooms": [
            {
                "id": "oo_stile",
                "title": "Orchard Stile",
                "desc": (
                    "Mossy stone steps cross a low wall into crooked rows of apple "
                    "trees. A return portal hangs by the gate (|wportal|n)."
                ),
                "exits": {"north": "oo_row", "east": "oo_press"},
                "mobs": ["orchard_crow"],
            },
            {
                "id": "oo_row",
                "title": "Windfall Row",
                "desc": (
                    "Knee-deep grass hides bruised apples, bristling hedgehogs, and "
                    "tipsy yellowjackets."
                ),
                "exits": {"south": "oo_stile", "east": "oo_tree"},
                "mobs": ["prickle_hedgehog", "cider_wasp"],
            },
            {
                "id": "oo_press",
                "title": "Rotting Cider Press",
                "desc": (
                    "A wooden screw press drips sweet, sharp juice onto the gravel, "
                    "buzzing with wasps."
                ),
                "exits": {"west": "oo_stile", "north": "oo_tree"},
                "mobs": ["cider_wasp", "orchard_crow"],
            },
            {
                "id": "oo_tree",
                "title": "Hollow Pippin Tree",
                "desc": (
                    "A gnarled 5 m apple tree splits down the trunk, spilling pulp "
                    "and oversized orchard worms."
                ),
                "exits": {"west": "oo_row", "south": "oo_press"},
                "mobs": ["apple_worm", "prickle_hedgehog"],
            },
        ],
    },
    {
        "id": "mill_creek",
        "name": "Mill Creek",
        "short": "Mill Creek",
        "aliases": ["mill", "creek", "mill creek", "18"],
        "level_band": "1-2",
        "blurb": "Mossy waterwheel, otters, turtles, crayfish.",
        "entry": "mc_bridge",
        "rooms": [
            {
                "id": "mc_bridge",
                "title": "Plank Footbridge",
                "desc": (
                    "Clear creek water chuckles under wet cedar planks beside a "
                    "return portal (|wportal|n)."
                ),
                "exits": {"north": "mc_bank", "east": "mc_wheel"},
                "mobs": ["water_vole"],
            },
            {
                "id": "mc_bank",
                "title": "Pebble Shallows",
                "desc": (
                    "Smooth stones glint under 30 cm of rushing creek where blue "
                    "crayfish scuttle into willow roots."
                ),
                "exits": {"south": "mc_bridge", "east": "mc_pond"},
                "mobs": ["creek_crayfish", "water_vole"],
            },
            {
                "id": "mc_wheel",
                "title": "Jammed Millwheel",
                "desc": (
                    "A 4 m mossy paddlewheel groans against a wedged driftwood log "
                    "while an iron release lever sits rusted on the wall."
                ),
                "exits": {"west": "mc_bridge", "north": "mc_pond"},
                "mobs": ["river_otter"],
            },
            {
                "id": "mc_pond",
                "title": "Millpond Eddy",
                "desc": (
                    "Deep green water swirls behind the stone weir, patrolled by "
                    "otters and bad-tempered snapping turtles."
                ),
                "exits": {"west": "mc_bank", "south": "mc_wheel"},
                "mobs": ["snap_turtle", "creek_crayfish"],
            },
        ],
    },
    {
        "id": "dusty_belfry",
        "name": "Dusty Belfry",
        "short": "Dusty Belfry",
        "aliases": ["belfry", "dusty belfry", "tower", "19"],
        "level_band": "2-3",
        "blurb": "Leaning bell tower, bats, owls, gremlins.",
        "entry": "db_door",
        "rooms": [
            {
                "id": "db_door",
                "title": "Belfry Threshold",
                "desc": (
                    "Cracked oak doors open onto spiral stairs dusted with pigeon "
                    "feathers. A return portal hums by the arch (|wportal|n)."
                ),
                "exits": {"up": "db_stairs", "east": "db_nave"},
                "mobs": ["belfry_bat"],
            },
            {
                "id": "db_nave",
                "title": "Rope Loft",
                "desc": (
                    "Frayed bell ropes dangle from the dark ceiling while soot owls "
                    "glare down from the crossbeams."
                ),
                "exits": {"west": "db_door", "up": "db_bells"},
                "mobs": ["soot_owl", "belfry_bat"],
            },
            {
                "id": "db_stairs",
                "title": "Chalk Gargoyle Ledge",
                "desc": (
                    "Narrow arrow slits let cold wind whistle past a graffiti-scrawled "
                    "stone plaque and irritable chalk gargoyles."
                ),
                "exits": {"down": "db_door", "east": "db_bells"},
                "mobs": ["chalk_gargoyle"],
            },
            {
                "id": "db_bells",
                "title": "Cracked Bell Chamber",
                "desc": (
                    "Three green-patina bronze bells hang overhead, ringing off-key "
                    "whenever a bell gremlin kicks them."
                ),
                "exits": {"down": "db_nave", "west": "db_stairs"},
                "mobs": ["bell_gremlin", "soot_owl"],
            },
        ],
    },
    {
        "id": "glass_greenhouse",
        "name": "Glass Greenhouse",
        "short": "Glass Greenhouse",
        "aliases": ["greenhouse", "glass", "glass greenhouse", "20"],
        "level_band": "2-3",
        "blurb": "Overgrown conservatory, vines, mantises.",
        "entry": "gg_door",
        "rooms": [
            {
                "id": "gg_door",
                "title": "Conservatory Arch",
                "desc": (
                    "Steamy air rolls through broken glass panes smelling of crushed "
                    "mint and wet soil. Return portal here (|wportal|n)."
                ),
                "exits": {"north": "gg_ferns", "east": "gg_roses"},
                "mobs": ["pollen_hornet"],
            },
            {
                "id": "gg_ferns",
                "title": "Dripstone Fern Walk",
                "desc": (
                    "Condensation patters off iron ribs onto giant ferns and clear "
                    "green slimes."
                ),
                "exits": {"south": "gg_door", "east": "gg_dome"},
                "mobs": ["dew_slime", "snap_vine"],
            },
            {
                "id": "gg_roses",
                "title": "Thorny Rose Trellis",
                "desc": (
                    "Tangled crimson briars climb the cracked glass walls, hiding "
                    "hornets and razor-armed mantises."
                ),
                "exits": {"west": "gg_door", "north": "gg_dome"},
                "mobs": ["thorn_mantis", "pollen_hornet"],
            },
            {
                "id": "gg_dome",
                "title": "Shattered Glass Dome",
                "desc": (
                    "Sunlight pours through a 3 m hole in the roof onto a jungle "
                    "of snapping vines and overturned seed benches."
                ),
                "exits": {"west": "gg_ferns", "south": "gg_roses"},
                "mobs": ["snap_vine", "thorn_mantis"],
            },
        ],
    },
    {
        "id": "abandoned_bakery",
        "name": "Abandoned Bakery",
        "short": "Abandoned Bakery",
        "aliases": ["bakery", "abandoned bakery", "bread", "21"],
        "level_band": "2-3",
        "blurb": "Flour clouds, dough lumps, yeast imps.",
        "entry": "ab_shop",
        "rooms": [
            {
                "id": "ab_shop",
                "title": "Dusty Counter Front",
                "desc": (
                    "A thick snow of rye flour coats the bread shelves and brass "
                    "scales. A return portal glows by the door (|wportal|n)."
                ),
                "exits": {"north": "ab_pantry", "east": "ab_ovens"},
                "mobs": ["flour_pigeon"],
            },
            {
                "id": "ab_pantry",
                "title": "Sack Pantry",
                "desc": (
                    "Chewed burlap sacks leak oats and hardtack crumbs across the "
                    "boards while crust beetles scatter."
                ),
                "exits": {"south": "ab_shop", "east": "ab_cellar"},
                "mobs": ["crust_beetle", "flour_pigeon"],
            },
            {
                "id": "ab_ovens",
                "title": "Cold Brick Ovens",
                "desc": (
                    "Three soot-stained baking hearths yawn open beside wooden "
                    "peels and wobbling mounds of runaway dough."
                ),
                "exits": {"west": "ab_shop", "north": "ab_cellar"},
                "mobs": ["dough_lump"],
            },
            {
                "id": "ab_cellar",
                "title": "Proofing Room",
                "desc": (
                    "Warm yeasty air lingers around stacked proofing trays where "
                    "oven imps duel with rolling pins."
                ),
                "exits": {"west": "ab_pantry", "south": "ab_ovens"},
                "mobs": ["yeast_imp", "dough_lump"],
            },
        ],
    },
    {
        "id": "bone_quarry",
        "name": "Bone Quarry",
        "short": "Bone Quarry",
        "aliases": ["quarry", "bone", "bone quarry", "22"],
        "level_band": "2-3",
        "blurb": "Chalk pit, skeletons, marrow hounds, vultures.",
        "entry": "bq_rim",
        "rooms": [
            {
                "id": "bq_rim",
                "title": "Chalk Quarry Rim",
                "desc": (
                    "White limestone terraces step down into a fossil-strewn pit. "
                    "A return portal hums beside a surveyor stake (|wportal|n)."
                ),
                "exits": {"north": "bq_pit", "east": "bq_ridge"},
                "mobs": ["rib_crawler"],
            },
            {
                "id": "bq_pit",
                "title": "Excavation Pit",
                "desc": (
                    "Abandoned wheelbarrows and chalk dust surround half-dug fossil "
                    "beds where restless skeletons rattle."
                ),
                "exits": {"south": "bq_rim", "east": "bq_shelf"},
                "mobs": ["chalk_skeleton", "rib_crawler"],
            },
            {
                "id": "bq_ridge",
                "title": "Vulture Ridge",
                "desc": (
                    "Jagged chalk ledges overlook the quarry floor, littered with "
                    "picked-clean bones and glaring vultures."
                ),
                "exits": {"west": "bq_rim", "north": "bq_shelf"},
                "mobs": ["quarry_vulture"],
            },
            {
                "id": "bq_shelf",
                "title": "Marrow Shelf",
                "desc": (
                    "Deeply cut limestone blocks shelter rattling bone hounds "
                    "chewing noisily on ancient femurs."
                ),
                "exits": {"west": "bq_pit", "south": "bq_ridge"},
                "mobs": ["marrow_hound", "chalk_skeleton"],
            },
        ],
    },
    {
        "id": "ember_kiln",
        "name": "Ember Kiln",
        "short": "Ember Kiln",
        "aliases": ["ember", "kiln", "ember kiln", "23"],
        "level_band": "3",
        "blurb": "Smoldering brickyard, cinder newts, soot imps.",
        "entry": "ek_yard",
        "rooms": [
            {
                "id": "ek_yard",
                "title": "Brickyard Gate",
                "desc": (
                    "Heat waves shimmer over stacked red bricks and a cold iron "
                    "signal brazier. Return portal here (|wportal|n)."
                ),
                "exits": {"north": "ek_ash", "east": "ek_flue"},
                "mobs": ["ash_beetle"],
            },
            {
                "id": "ek_ash",
                "title": "Ash Heap",
                "desc": (
                    "Warm grey cinders crunch underfoot beside a second unlit "
                    "brazier and glowing salamanders."
                ),
                "exits": {"south": "ek_yard", "east": "ek_hearth"},
                "mobs": ["cinder_newt", "ash_beetle"],
            },
            {
                "id": "ek_flue",
                "title": "Chimney Flue",
                "desc": (
                    "Blackened brick arches channel dry kiln heat past a third "
                    "cold brazier and cackling soot imps."
                ),
                "exits": {"west": "ek_yard", "north": "ek_hearth"},
                "mobs": ["soot_imp"],
            },
            {
                "id": "ek_hearth",
                "title": "Kiln Heart",
                "desc": (
                    "The domed brick furnace still radiates fierce warmth, waking "
                    "stacks of glowing kiln sparks."
                ),
                "exits": {"west": "ek_ash", "south": "ek_flue"},
                "mobs": ["kiln_elemental", "cinder_newt"],
            },
        ],
    },
    {
        "id": "frost_hollow",
        "name": "Frost Hollow",
        "short": "Frost Hollow",
        "aliases": ["frost", "hollow", "frost hollow", "ice", "24"],
        "level_band": "3",
        "blurb": "Chilled sinkhole, frost foxes, glacier cubs.",
        "entry": "fh_lip",
        "rooms": [
            {
                "id": "fh_lip",
                "title": "Rim of Frost Hollow",
                "desc": (
                    "Rime-crusted pines ring a sudden cold sinkhole where breath "
                    "turns to fog. Return portal here (|wportal|n)."
                ),
                "exits": {"north": "fh_drift", "east": "fh_glade"},
                "mobs": ["rime_hare"],
            },
            {
                "id": "fh_drift",
                "title": "Blue Snowdrift",
                "desc": (
                    "Packed drifts squeak underfoot while pale hares and shimmering "
                    "icicle sprites dart between boulders."
                ),
                "exits": {"south": "fh_lip", "east": "fh_den"},
                "mobs": ["icicle_sprite", "rime_hare"],
            },
            {
                "id": "fh_glade",
                "title": "Frozen Birch Glade",
                "desc": (
                    "Glass-clear ice sheaths every birch twig, clinking softly as "
                    "frost foxes prowl the crust."
                ),
                "exits": {"west": "fh_lip", "north": "fh_den"},
                "mobs": ["frost_fox"],
            },
            {
                "id": "fh_den",
                "title": "Glacier Cub Den",
                "desc": (
                    "A low limestone overhang lined with frozen pine boughs shelters "
                    "a grumpy glacier cub."
                ),
                "exits": {"west": "fh_drift", "south": "fh_glade"},
                "mobs": ["glacier_cub", "frost_fox"],
            },
        ],
    },
]

# Once-a-minute idle emotes (every line <= 36 columns, zero em/en dashes).
# Template "{name}" is replaced with the capitalized short name (e.g. "The calico cat").
IDLE_EMOTES_BY_KEYWORD = {
    "cat": [
        "{name} twirls around\nchasing its own tail.",
        "{name} pounces at a mouse\nand misses completely.",
        "{name} grooms one paw\nand ignores you pointedly.",
    ],
    "kitten": [
        "{name} bats at a loose\npebble, then acts offended.",
        "{name} twirls in a circle\nchasing its own tail.",
    ],
    "crab": [
        "{name} clacks its claws\nat your boots.",
        "{name} scuttles sideways\nthree steps and freezes.",
        "{name} blows a tiny\njudgmental bubble.",
    ],
    "gull": [
        "{name} eyes your pockets\nhungrily.",
        "{name} lets out a loud,\nunnecessary squawk.",
        "{name} edges closer like\nyou owe it lunch.",
    ],
    "guppy": [
        "{name} darts in a tight\nsilver circle.",
        "{name} blows a chain of\ntiny bubbles at your mask.",
    ],
    "lobster": [
        "{name} snaps both claws\nin slow rhythm.",
        "{name} backs under a rock\nwith wounded dignity.",
    ],
    "octopus": [
        "{name} shifts color twice\njust to show off.",
        "{name} pokes a tentacle\ntoward your shiny gear.",
    ],
    "fish": [
        "{name} flicks its tail\nand hovers in the current.",
        "{name} stares blankly with\none round eye.",
    ],
    "toad": [
        "{name} blinks one eye,\njudging your life choices.",
        "{name} puffs its throat\nwith a dull croak.",
    ],
    "kobold": [
        "{name} polishes a bent\nspoon with pride.",
        "{name} mutters about\nshinies and kicks a stone.",
    ],
    "goblin": [
        "{name} counts its fingers\nand gets a different total.",
        "{name} sharpens a rusty\nnail on its boot.",
    ],
    "spider": [
        "{name} plucks a silk strand\nlike a harp string.",
        "{name} cleans its mandibles\nwith unnerving care.",
    ],
    "slime": [
        "{name} wobbles softly and\nburps a tiny bubble.",
        "{name} oozes 2 cm left,\nthen changes its mind.",
    ],
    "rat": [
        "{name} twitches its whiskers\nand sniffs the air.",
        "{name} gnaws on something\nyou hope is wood.",
    ],
    "mouse": [
        "{name} stands on hind legs\nto inspect your ankles.",
        "{name} squeaks once and\nchecks its seed stash.",
    ],
    "troll": [
        "{name} scratches its ear\nwith a chunk of gravel.",
        "{name} grunts at a shadow\nand loses the argument.",
    ],
    "termite": [
        "{name} clicks its jaws\nin rapid Morse code.",
        "{name} chews a fresh groove\ninto a fallen log.",
    ],
    "skeleton": [
        "{name} adjusts a loose rib\nwith a dry clack.",
        "{name} rattles its jaw\nin silent commentary.",
    ],
    "imp": [
        "{name} cackles at a joke\nnobody else heard.",
        "{name} juggles two pebbles\nand drops both.",
    ],
    "fox": [
        "{name} flicks its tail\nand cocks one ear at you.",
        "{name} sniffs the wind\nwith mild suspicion.",
    ],
    "owl": [
        "{name} rotates its head\nway too far to the left.",
        "{name} hoots once in dry\ndisapproval.",
    ],
    "hare": [
        "{name} thumps one hind foot\non the ground.",
        "{name} twitches its nose\nat your approach.",
    ],
}

IDLE_EMOTES_BY_ARCHETYPE = {
    "quadruped": [
        "{name} sniffs the ground\nand flicks its ears.",
        "{name} shifts its weight\nand watches you closely.",
    ],
    "avian": [
        "{name} ruffles its feathers\nand tilts its head.",
        "{name} hops twice and\ngives a sharp chirp.",
    ],
    "arachnid": [
        "{name} taps two legs on\nthe floor in warning.",
        "{name} skitters 10 cm\nand stops dead.",
    ],
    "amorphous": [
        "{name} quivers silently\nand settles into a puddle.",
        "{name} jiggles with quiet\nmenace.",
    ],
    "serpent": [
        "{name} coils tighter and\nflicks its tongue.",
        "{name} glides in a slow\nfigure eight.",
    ],
    "construct": [
        "{name} emits a dry click\nand resets its stance.",
        "{name} whirs softly,\nwaiting for trouble.",
    ],
    "skeletal": [
        "{name} shifts with a dry\nrattle of bone.",
        "{name} stares through\nempty sockets.",
    ],
    "spectral": [
        "{name} flickers dimly in\nthe still air.",
        "{name} drifts 15 cm\ncloser without a sound.",
    ],
    "humanoid": [
        "{name} checks its pockets\nand scowls at nothing.",
        "{name} mutters under its\nbreath and spits.",
    ],
}
