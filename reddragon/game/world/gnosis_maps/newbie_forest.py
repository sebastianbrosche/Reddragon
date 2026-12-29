"""
Expanded Newbie Forest (Gnosis newbie area 4) for HOLM.

Isolated map module for the 20 to 40 room expansion. Exports AREA and MOBS
in the exact schema used by world.gnosis. Nothing here edits gnosis.py.

Original rooms kept with their IDs and titles:
  nf_edge (entry, Forest Ranger quest NPC), nf_bramble (feed badger),
  nf_camp, nf_clearing (search for wild honeycomb).
Original mob keys kept: mossy_slime, bramble_badger, orc_runt.
"""

AREA = {
    "id": "newbie_forest",
    "name": "Newbie Forest",
    "short": "Newbie Forest",
    "aliases": ["forest", "newbie forest", "4"],
    "level_band": "1-3",
    "blurb": "Mossy trails, badgers, tree forts, and an orc runt camp.",
    "entry": "nf_edge",
    "rooms": [
        {
            "id": "nf_edge",
            "title": "Newbie Forest Edge",
            "desc": (
                "Tall pines filter the daylight into cool green bands over a "
                "needle-strewn trail. A return portal shimmers by a mossy stump "
                "(type |wportal|n to return to Gnosis)."
            ),
            "exits": {
                "north": "nf_bramble",
                "east": "nf_camp",
                "west": "nf_fern",
                "south": "nf_brook",
            },
            "mobs": ["mossy_slime"],
        },
        {
            "id": "nf_bramble",
            "title": "Bramble Bend",
            "desc": (
                "Thorny blackberry canes narrow the track to 2 m wide. Fresh "
                "claw marks score the dirt outside a root den."
            ),
            "exits": {
                "south": "nf_edge",
                "east": "nf_clearing",
                "north": "nf_badger",
                "west": "nf_birch",
            },
            "mobs": ["bramble_badger"],
        },
        {
            "id": "nf_camp",
            "title": "Orc Runt Camp",
            "desc": (
                "A lopsided lean-to of bark and wet sticks surrounds a smoky "
                "firepit littered with stolen turnip peels."
            ),
            "exits": {
                "west": "nf_edge",
                "north": "nf_clearing",
                "east": "nf_midden",
                "south": "nf_stumps",
            },
            "mobs": ["orc_runt"],
        },
        {
            "id": "nf_clearing",
            "title": "Pine Needle Clearing",
            "desc": (
                "A 10 m sun-dappled glade opens beneath an ancient spruce, "
                "smelling sharply of resin and damp earth. Wild bees drone "
                "somewhere high in the branches."
            ),
            "exits": {
                "west": "nf_bramble",
                "south": "nf_camp",
                "north": "nf_beetree",
                "east": "nf_deadfall",
            },
            "mobs": ["mossy_slime", "bramble_badger"],
        },
        {
            "id": "nf_fern",
            "title": "Fern Hollow",
            "desc": (
                "Waist-high ferns fill a shallow dip in the forest floor, and "
                "something small rustles away the moment you stop walking."
            ),
            "exits": {
                "east": "nf_edge",
                "north": "nf_birch",
                "west": "nf_mushroom",
                "south": "nf_willow",
            },
            "mobs": ["red_squirrel"],
        },
        {
            "id": "nf_birch",
            "title": "Silver Birch Stand",
            "desc": (
                "Pale birch trunks rise like candle wax, their bark peeling in "
                "papery curls. Woodpecker holes pepper the oldest tree."
            ),
            "exits": {
                "east": "nf_bramble",
                "south": "nf_fern",
                "north": "nf_badger",
                "west": "nf_owlroost",
            },
            "mobs": ["red_squirrel", "green_woodpecker"],
        },
        {
            "id": "nf_badger",
            "title": "Badger Sett Entrance",
            "desc": (
                "A heap of fresh sand spills from a burrow mouth under a bank "
                "of roots. The smell of badger is unmistakable and unfriendly."
            ),
            "exits": {
                "south": "nf_bramble",
                "east": "nf_beetree",
                "west": "nf_birch",
                "down": "nf_sett",
            },
            "mobs": ["bramble_badger", "forest_boar"],
        },
        {
            "id": "nf_sett",
            "title": "Badger Sett Tunnels",
            "desc": (
                "Low earthen tunnels wind between knotted roots, lined with dry "
                "grass bedding and gnawed bones. Daylight falls in a pale shaft "
                "from the entrance above."
            ),
            "exits": {"up": "nf_badger", "east": "nf_sett_deep"},
            "mobs": ["bramble_badger"],
        },
        {
            "id": "nf_sett_deep",
            "title": "Deep Sett Chamber",
            "desc": (
                "The tunnel ends in a round chamber where generations of badgers "
                "have slept. Claw grooves stripe the walls like tally marks."
            ),
            "exits": {"west": "nf_sett"},
            "mobs": ["bramble_badger", "mossy_slime"],
        },
        {
            "id": "nf_beetree",
            "title": "Hollow Bee Tree",
            "desc": (
                "A lightning-split oak hums with a wild hive. Golden honeycomb "
                "glints inside the crack, guarded by a cloud of busy bees."
            ),
            "exits": {
                "south": "nf_clearing",
                "west": "nf_badger",
                "north": "nf_ridge",
                "east": "nf_foxden",
            },
            "mobs": ["wild_honeybee", "pine_marten"],
        },
        {
            "id": "nf_ridge",
            "title": "Pine Ridge",
            "desc": (
                "The ground climbs to a stony ridge where the pines thin out "
                "and the wind carries the smell of distant woodsmoke."
            ),
            "exits": {
                "south": "nf_beetree",
                "west": "nf_owlroost",
                "east": "nf_foxden",
                "up": "nf_platform",
            },
            "mobs": ["pine_marten"],
        },
        {
            "id": "nf_owlroost",
            "title": "Owl Roost",
            "desc": (
                "Pellets of fur and tiny bones litter the ground beneath a dead "
                "pine. Round yellow eyes blink down from a high hollow."
            ),
            "exits": {"east": "nf_birch", "north": "nf_ridge"},
            "mobs": ["tawny_owl"],
        },
        {
            "id": "nf_foxden",
            "title": "Fox Earth",
            "desc": (
                "A sandy burrow opens beneath a fallen trunk, ringed with "
                "feathers and the faint musk of fox."
            ),
            "exits": {"west": "nf_beetree", "north": "nf_ridge", "south": "nf_deadfall"},
            "mobs": ["red_fox"],
        },
        {
            "id": "nf_platform",
            "title": "Ranger's Tree Platform",
            "desc": (
                "A plank platform lashed 8 m up a pine gives a view over the "
                "whole forest canopy. A rope ladder drops back to the ridge."
            ),
            "exits": {"down": "nf_ridge", "east": "nf_canopy"},
            "mobs": [],
        },
        {
            "id": "nf_canopy",
            "title": "Canopy Rope Bridge",
            "desc": (
                "A swaying rope bridge strung between two giant pines creaks "
                "underfoot, with nothing but green air below."
            ),
            "exits": {"west": "nf_platform", "east": "nf_fort"},
            "mobs": ["green_woodpecker"],
        },
        {
            "id": "nf_fort",
            "title": "Abandoned Tree Fort",
            "desc": (
                "A crooked tree fort of salvaged boards sits in the crown of an "
                "old pine, its rope swing dangling over empty space."
            ),
            "exits": {"west": "nf_canopy", "down": "nf_deadfall"},
            "mobs": ["pine_marten", "red_squirrel"],
        },
        {
            "id": "nf_deadfall",
            "title": "Mossy Deadfall",
            "desc": (
                "A toppled spruce lies across the path, furred with moss and "
                "shelf fungus. A knotted rope hangs down from the tree fort above."
            ),
            "exits": {
                "west": "nf_clearing",
                "north": "nf_foxden",
                "up": "nf_fort",
                "south": "nf_midden",
                "east": "nf_ravine",
            },
            "mobs": ["stag_beetle", "mossy_slime"],
        },
        {
            "id": "nf_midden",
            "title": "Orc Runt Midden",
            "desc": (
                "A stinking heap of bones, turnip tops, and broken crockery "
                "marks where the orc runts dump their leavings."
            ),
            "exits": {"west": "nf_camp", "north": "nf_deadfall", "east": "nf_palisade"},
            "mobs": ["orc_runt", "forest_boar"],
        },
        {
            "id": "nf_palisade",
            "title": "Orc Runt Palisade",
            "desc": (
                "Sharpened stakes lashed with vine form a crooked fence around "
                "a second, larger camp. Crude boasts are scratched into the wood."
            ),
            "exits": {"west": "nf_midden", "north": "nf_ravine", "south": "nf_watch"},
            "mobs": ["orc_runt", "orc_runt_scout"],
        },
        {
            "id": "nf_watch",
            "title": "Orc Runt Watch Post",
            "desc": (
                "A rickety platform of poles overlooks the southern trails. "
                "Whoever was meant to be watching has clearly wandered off."
            ),
            "exits": {"north": "nf_palisade", "west": "nf_stumps"},
            "mobs": ["orc_runt_scout"],
        },
        {
            "id": "nf_stumps",
            "title": "Logging Stumps",
            "desc": (
                "Sawed stumps stand in rows like squat stools, and wood chips "
                "crunch underfoot. Someone has been cutting here without asking."
            ),
            "exits": {"north": "nf_camp", "east": "nf_watch", "west": "nf_brook"},
            "mobs": ["stag_beetle"],
        },
        {
            "id": "nf_brook",
            "title": "Forest Brook",
            "desc": (
                "A clear brook chatters over brown stones, cold enough to ache "
                "the teeth. Deer tracks dimple the muddy bank."
            ),
            "exits": {
                "north": "nf_edge",
                "east": "nf_stumps",
                "west": "nf_willow",
                "south": "nf_pool",
            },
            "mobs": ["forest_toad"],
        },
        {
            "id": "nf_pool",
            "title": "Brook Pool",
            "desc": (
                "The brook widens into a still brown pool beneath overhanging "
                "hazel. Dragonflies stitch the air above the water."
            ),
            "exits": {"north": "nf_brook"},
            "mobs": ["forest_toad", "mossy_slime"],
        },
        {
            "id": "nf_willow",
            "title": "Willow Marsh",
            "desc": (
                "Old willows trail their leaves into black, sucking mud. The "
                "ground squelches and sighs with every step."
            ),
            "exits": {"east": "nf_brook", "north": "nf_fern"},
            "mobs": ["forest_toad", "mossy_slime"],
        },
        {
            "id": "nf_mushroom",
            "title": "Mushroom Ring",
            "desc": (
                "A ring of red-capped toadstools circles a patch of darker "
                "grass. The air smells of wet earth and old secrets."
            ),
            "exits": {"east": "nf_fern", "down": "nf_rootcellar"},
            "mobs": ["mossy_slime"],
        },
        {
            "id": "nf_rootcellar",
            "title": "Old Root Cellar",
            "desc": (
                "Stone steps descend into a forgotten root cellar, its shelves "
                "furred with mold and its jars long since burst."
            ),
            "exits": {"up": "nf_mushroom"},
            "mobs": ["mossy_slime", "stag_beetle"],
        },
        {
            "id": "nf_ravine",
            "title": "Fern Ravine",
            "desc": (
                "A narrow ravine cuts through the eastern forest, its slopes "
                "thick with ferns and slick with leaf mold."
            ),
            "exits": {
                "west": "nf_deadfall",
                "south": "nf_palisade",
                "down": "nf_cave",
                "east": "nf_hermit",
            },
            "mobs": ["red_fox"],
        },
        {
            "id": "nf_cave",
            "title": "Ravine Cave",
            "desc": (
                "A dry cave opens under the ravine wall, cool and echoing. "
                "Small shapes flutter overhead whenever a stone is kicked."
            ),
            "exits": {"up": "nf_ravine", "north": "nf_cave_deep"},
            "mobs": ["cave_bat_pup"],
        },
        {
            "id": "nf_cave_deep",
            "title": "Bat Hollow",
            "desc": (
                "The cave narrows into a hollow where bats hang in clusters "
                "from the ceiling, squeaking in their sleep."
            ),
            "exits": {"south": "nf_cave"},
            "mobs": ["cave_bat_pup", "mossy_slime"],
        },
        {
            "id": "nf_hermit",
            "title": "Hermit's Hut",
            "desc": (
                "A turf-roofed hut leans against the ravine's far slope, its "
                "door hanging open and its garden gone wild with mint."
            ),
            "exits": {"west": "nf_ravine"},
            "mobs": [],
            "peaceful": True,
        },
    ],
}

MOBS = {
    # Original Newbie Forest species
    "mossy_slime": {
        "key": "mossy slime",
        "short": "mossy slime",
        "aliases": ["slime", "mossy"],
        "level": 1, "hp": 26, "dmg_min": 1, "dmg_max": 3, "xp": 130,
        "attack": "engulfs", "weight_kg": 7.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A damp green blob studded with pine needles and half-digested twigs.",
    },
    "bramble_badger": {
        "key": "bramble badger",
        "short": "bramble badger",
        "aliases": ["badger"],
        "level": 2, "hp": 40, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "claws", "weight_kg": 11.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A grumpy 70 cm striped badger that treats the entire footpath as a personal insult.",
    },
    "orc_runt": {
        "key": "orc runt",
        "short": "orc runt",
        "aliases": ["orc", "runt"],
        "level": 3, "hp": 52, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "clubs", "weight_kg": 58.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A scrawny 1.4 m orc clutching a splintered branch and bragging to nobody.",
    },
    # New Newbie Forest species
    "red_squirrel": {
        "key": "red squirrel",
        "short": "red squirrel",
        "aliases": ["squirrel"],
        "level": 1, "hp": 16, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "bites", "weight_kg": 0.4,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A 25 cm tuft-eared squirrel that throws pine cones with real malice.",
    },
    "green_woodpecker": {
        "key": "green woodpecker",
        "short": "green woodpecker",
        "aliases": ["woodpecker", "bird"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "pecks", "weight_kg": 0.3,
        "sentient": False, "anatomy": "avian",
        "desc": "A 32 cm green bird with a red crown and a beak like a carpenter's chisel.",
    },
    "forest_boar": {
        "key": "young forest boar",
        "short": "young boar",
        "aliases": ["boar", "pig"],
        "level": 3, "hp": 50, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "gores", "weight_kg": 45.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A bristly 90 cm boar with small tusks and a habit of charging first.",
    },
    "wild_honeybee": {
        "key": "wild honeybee swarm",
        "short": "honeybee swarm",
        "aliases": ["bee", "bees", "honeybee", "swarm"],
        "level": 1, "hp": 14, "dmg_min": 1, "dmg_max": 3, "xp": 122,
        "attack": "stings", "weight_kg": 0.2,
        "sentient": False, "anatomy": "avian",
        "desc": "A buzzing knot of wild bees that treats every visitor as a bear.",
    },
    "pine_marten": {
        "key": "pine marten",
        "short": "pine marten",
        "aliases": ["marten"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "bites", "weight_kg": 1.6,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A sleek 50 cm marten with a cream throat and quick, clever paws.",
    },
    "tawny_owl": {
        "key": "tawny owl",
        "short": "tawny owl",
        "aliases": ["owl", "bird"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "rakes", "weight_kg": 0.6,
        "sentient": False, "anatomy": "avian",
        "desc": "A round-headed owl with a 90 cm wingspan and talons built for mice.",
    },
    "red_fox": {
        "key": "red fox",
        "short": "red fox",
        "aliases": ["fox"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "snaps at", "weight_kg": 6.5,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A russet fox with a white-tipped brush and a thief's easy confidence.",
    },
    "stag_beetle": {
        "key": "stag beetle",
        "short": "stag beetle",
        "aliases": ["beetle", "stag"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 125,
        "attack": "pinches", "weight_kg": 0.3,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A glossy 8 cm beetle whose antler-shaped jaws look far too ambitious.",
    },
    "orc_runt_scout": {
        "key": "orc runt scout",
        "short": "orc runt scout",
        "aliases": ["scout", "orc", "runt"],
        "level": 3, "hp": 48, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "jabs", "weight_kg": 52.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A wiry 1.3 m orc with a sharpened stick and a stolen cooking pot for a helmet.",
    },
    "forest_toad": {
        "key": "forest toad",
        "short": "forest toad",
        "aliases": ["toad"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 2, "xp": 122,
        "attack": "slaps", "weight_kg": 0.7,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A warty brown toad squatting in the mud like a disapproving landlord.",
    },
    "cave_bat_pup": {
        "key": "cave bat",
        "short": "cave bat",
        "aliases": ["bat"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "bites", "weight_kg": 0.2,
        "sentient": False, "anatomy": "avian",
        "desc": "A small brown bat with a 30 cm wingspan and a shrill, offended squeak.",
    },
}
