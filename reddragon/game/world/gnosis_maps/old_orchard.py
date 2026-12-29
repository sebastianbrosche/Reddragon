"""
Old Orchard (Gnosis newbie area 17), expanded map.

Isolated data module. Exports AREA (same schema as EXTRA_NEWBIE_AREAS entries)
and MOBS (same schema as EXTRA_NEWBIE_MOBS). Not wired in yet.
Original rooms oo_stile, oo_row, oo_press, oo_tree and original mobs
orchard_crow, prickle_hedgehog, cider_wasp, apple_worm are preserved.
Quest NPC: Stuck Bard at oo_stile.
"""

AREA = {
    "id": "old_orchard",
    "name": "Old Orchard",
    "short": "Old Orchard",
    "aliases": ["orchard", "old orchard", "apples", "17"],
    "level_band": "1-2",
    "blurb": "Cider trees, press barns, tree canopies, crows, wasps, hedgehogs.",
    "entry": "oo_stile",
    "rooms": [
        {
            "id": "oo_stile",
            "title": "Orchard Stile",
            "desc": (
                "Mossy stone steps cross a low wall into crooked rows of apple "
                "trees. A return portal hangs by the gate (|wportal|n). A grassy "
                "lane runs south along the wall, and the old boundary wall "
                "continues west."
            ),
            "exits": {"north": "oo_row", "east": "oo_press", "south": "oo_lane", "west": "oo_wall"},
            "mobs": ["orchard_crow"],
        },
        {
            "id": "oo_row",
            "title": "Windfall Row",
            "desc": (
                "Knee-deep grass hides bruised apples, bristling hedgehogs, and "
                "tipsy yellowjackets. The apples smell sweet enough to forgive "
                "the bruises."
            ),
            "exits": {"south": "oo_stile", "east": "oo_tree", "north": "oo_perry", "west": "oo_meadow"},
            "mobs": ["prickle_hedgehog", "cider_wasp"],
        },
        {
            "id": "oo_press",
            "title": "Rotting Cider Press",
            "desc": (
                "A wooden screw press drips sweet, sharp juice onto the gravel, "
                "buzzing with wasps. A larger press barn stands to the east, "
                "its doors sagging open."
            ),
            "exits": {"west": "oo_stile", "north": "oo_tree", "east": "oo_barn", "south": "oo_compost"},
            "mobs": ["cider_wasp", "orchard_crow"],
        },
        {
            "id": "oo_tree",
            "title": "Hollow Pippin Tree",
            "desc": (
                "A gnarled 5 m apple tree splits down the trunk, spilling pulp "
                "and oversized orchard worms. Stubs of old branches make a "
                "rough ladder up into the canopy."
            ),
            "exits": {"west": "oo_row", "south": "oo_press", "north": "oo_scarecrow", "east": "oo_beehives", "up": "oo_canopy"},
            "mobs": ["apple_worm", "prickle_hedgehog"],
        },
        {
            "id": "oo_canopy",
            "title": "Pippin Tree Canopy",
            "desc": (
                "The crown of the pippin tree spreads into a tangle of boughs "
                "heavy with red apples. Thick limbs reach east and west to "
                "neighboring trees, forming a walkway for anyone brave or foolish."
            ),
            "exits": {"down": "oo_tree", "east": "oo_nest", "west": "oo_branch"},
            "mobs": ["orchard_crow", "cider_wasp"],
        },
        {
            "id": "oo_branch",
            "title": "High Branch Walk",
            "desc": (
                "A long limb of a perry pear bends underfoot, 4 m above the "
                "grass. Below, hedgehogs trundle through windfalls, blissfully "
                "unaware of the wobbling overhead."
            ),
            "exits": {"east": "oo_canopy", "down": "oo_perry"},
            "mobs": ["apple_magpie"],
        },
        {
            "id": "oo_nest",
            "title": "Crow Nest Fork",
            "desc": (
                "A wide fork in an old apple tree holds a crow nest built of "
                "twigs, ribbon, and one stolen spoon. The owners regard the "
                "spoon as a family heirloom."
            ),
            "exits": {"west": "oo_canopy", "down": "oo_beehives"},
            "mobs": ["orchard_crow", "apple_magpie"],
        },
        {
            "id": "oo_lane",
            "title": "Cider Cart Lane",
            "desc": (
                "A grassy lane runs between the orchard wall and a row of plum "
                "trees. Cart ruts filled with fallen plums have fermented into "
                "a purple mud that smells like a tavern floor."
            ),
            "exits": {"north": "oo_stile", "east": "oo_compost", "west": "oo_gate", "south": "oo_brook"},
            "mobs": ["cider_wasp", "orchard_plum_weevil"],
        },
        {
            "id": "oo_wall",
            "title": "Mossy Orchard Wall",
            "desc": (
                "A dry stone wall, furred with moss, marks the western edge of "
                "the orchard. Lizards sun themselves on the warm stones and "
                "vanish into the gaps when boots approach."
            ),
            "exits": {"east": "oo_stile", "north": "oo_meadow", "south": "oo_gate"},
            "mobs": ["orchard_lizard"],
        },
        {
            "id": "oo_gate",
            "title": "Fallen Orchard Gate",
            "desc": (
                "An iron gate lies flat in the grass, its hinges rusted through "
                "years ago. Nobody bothered to lift it, and now ivy has claimed "
                "it as a trellis."
            ),
            "exits": {"north": "oo_wall", "east": "oo_lane", "south": "oo_spring"},
            "mobs": ["prickle_hedgehog"],
        },
        {
            "id": "oo_meadow",
            "title": "Wasp Meadow",
            "desc": (
                "Long grass and wild flowers fill a clearing west of the apple "
                "rows. Wasps drift between the blooms with the lazy menace of "
                "tax collectors at a fair."
            ),
            "exits": {"east": "oo_row", "south": "oo_wall", "north": "oo_hive"},
            "mobs": ["cider_wasp", "cider_wasp", "prickle_hedgehog"],
        },
        {
            "id": "oo_hive",
            "title": "Paper Wasp Nest Tree",
            "desc": (
                "A dead pear tree holds a grey paper nest the size of a barrel, "
                "humming steadily. The ground beneath is littered with chewed "
                "bark and the hats of previous visitors."
            ),
            "exits": {"south": "oo_meadow", "east": "oo_perry"},
            "mobs": ["cider_hornet", "cider_hornet"],
        },
        {
            "id": "oo_perry",
            "title": "Perry Pear Rows",
            "desc": (
                "Tall pear trees stand in straight rows, their fruit small, "
                "hard, and famously better pressed than eaten. A thick limb "
                "overhead can be reached by climbing the lowest bough."
            ),
            "exits": {"south": "oo_row", "west": "oo_hive", "east": "oo_scarecrow", "up": "oo_branch"},
            "mobs": ["orchard_crow", "orchard_plum_weevil"],
        },
        {
            "id": "oo_scarecrow",
            "title": "Leaning Scarecrow",
            "desc": (
                "A scarecrow in a moth-eaten coat leans at a tired angle, its "
                "straw arms spread wide. The crows sit on its shoulders, which "
                "rather defeats the purpose."
            ),
            "exits": {"south": "oo_tree", "west": "oo_perry", "east": "oo_ruin", "north": "oo_shed"},
            "mobs": ["orchard_crow", "apple_magpie"],
        },
        {
            "id": "oo_shed",
            "title": "Orchard Tool Shed",
            "desc": (
                "A small shed stacked with ladders, baskets, and pruning hooks. "
                "A dormouse has made a nest in a basket of dried apples and "
                "clearly considers the shed its own."
            ),
            "exits": {"south": "oo_scarecrow"},
            "mobs": ["orchard_dormouse", "orchard_dormouse"],
        },
        {
            "id": "oo_ruin",
            "title": "Ruined Cider House",
            "desc": (
                "The roof of the old cider house has fallen in, leaving beams "
                "open to the sky. Broken jugs crunch underfoot, and the smell "
                "of old cider lingers like a fond memory."
            ),
            "exits": {"west": "oo_scarecrow", "south": "oo_beehives"},
            "mobs": ["apple_worm", "orchard_dormouse"],
        },
        {
            "id": "oo_beehives",
            "title": "Abandoned Apiary",
            "desc": (
                "Rows of straw skeps sit on stone slabs, most of them empty. "
                "One still hums, and the bees inside sound organized and "
                "deeply unimpressed by strangers."
            ),
            "exits": {"west": "oo_tree", "north": "oo_ruin", "up": "oo_nest"},
            "mobs": ["orchard_bee", "orchard_bee"],
        },
        {
            "id": "oo_barn",
            "title": "Cider Press Barn",
            "desc": (
                "A timber barn houses a great stone cider mill and a press the "
                "size of a cart. Straw and pomace cover the floor, and a ladder "
                "climbs to the hay loft above."
            ),
            "exits": {"west": "oo_press", "east": "oo_vat", "up": "oo_loft"},
            "mobs": ["cider_wasp", "orchard_rat"],
        },
        {
            "id": "oo_loft",
            "title": "Press Barn Loft",
            "desc": (
                "The hay loft above the press barn is warm and dusty, stacked "
                "with apple crates. Dormice rustle in the straw, and pigeons "
                "mutter on the rafters."
            ),
            "exits": {"down": "oo_barn"},
            "mobs": ["orchard_dormouse", "orchard_crow"],
        },
        {
            "id": "oo_vat",
            "title": "Fermenting Vat Room",
            "desc": (
                "Huge oak vats stand in a cool stone room, their lids crusted "
                "with foam. The fumes are strong enough to make a sober man "
                "sing, and a trapdoor leads down to the cellar."
            ),
            "exits": {"west": "oo_barn", "down": "oo_cellar"},
            "mobs": ["orchard_rat", "cider_wasp"],
        },
        {
            "id": "oo_cellar",
            "title": "Cider Cellar",
            "desc": (
                "Barrels line the damp cellar walls, some still sealed, most "
                "long since tapped by someone thirsty. Slugs glide across the "
                "flagstones, leaving silver trails."
            ),
            "exits": {"up": "oo_vat"},
            "mobs": ["cider_slug", "orchard_rat", "apple_worm"],
        },
        {
            "id": "oo_compost",
            "title": "Pomace Compost Heap",
            "desc": (
                "A steaming heap of pressed apple pulp rises beside the lane. "
                "It is warm, sweet, and alive with worms and beetles, a feast "
                "that nobody sensible would attend."
            ),
            "exits": {"north": "oo_press", "west": "oo_lane", "east": "oo_windfall"},
            "mobs": ["apple_worm", "orchard_plum_weevil"],
        },
        {
            "id": "oo_windfall",
            "title": "Deep Windfall Hollow",
            "desc": (
                "A hollow where generations of windfalls have rotted into soft "
                "black earth. Hedgehogs root through the leaves, and the air "
                "is thick with the smell of vinegar."
            ),
            "exits": {"west": "oo_compost", "south": "oo_bridge"},
            "mobs": ["prickle_hedgehog", "apple_worm"],
        },
        {
            "id": "oo_brook",
            "title": "Orchard Brook",
            "desc": (
                "A clear brook runs along the southern edge of the orchard, "
                "carrying the odd apple downstream. Willow roots trail in the "
                "water, and frogs croak from the bank."
            ),
            "exits": {"north": "oo_lane", "west": "oo_spring", "east": "oo_bridge"},
            "mobs": ["orchard_frog", "orchard_snake"],
        },
        {
            "id": "oo_bridge",
            "title": "Plank Bridge over the Brook",
            "desc": (
                "Two mossy planks span the brook, bowing slightly in the "
                "middle. Someone has carved initials into the rail, then "
                "crossed them out with considerable feeling."
            ),
            "exits": {"west": "oo_brook", "north": "oo_windfall"},
            "mobs": ["orchard_frog"],
        },
        {
            "id": "oo_spring",
            "title": "Cider House Spring",
            "desc": (
                "A stone-lined spring bubbles up at the corner of the orchard, "
                "cold and clear. An old dipper hangs on a chain, green with age "
                "but still serviceable."
            ),
            "exits": {"north": "oo_gate", "east": "oo_brook"},
            "mobs": ["orchard_snake", "orchard_frog"],
        },
    ],
}

MOBS = {
    "orchard_crow": {
        "key": "orchard crow",
        "short": "orchard crow",
        "aliases": ["crow", "bird"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 125,
        "attack": "pecks", "weight_kg": 0.9,
        "sentient": False, "anatomy": "avian",
        "desc": "A glossy 45 cm crow cawing insults from a crooked apple bough.",
    },
    "prickle_hedgehog": {
        "key": "prickle hedgehog",
        "short": "prickle hedgehog",
        "aliases": ["hedgehog", "prickle"],
        "level": 1, "hp": 26, "dmg_min": 1, "dmg_max": 3, "xp": 128,
        "attack": "spikes", "weight_kg": 1.3,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A round 25 cm hedgehog bristling with needles and windfall leaves.",
    },
    "cider_wasp": {
        "key": "cider wasp",
        "short": "cider wasp",
        "aliases": ["wasp", "cider"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "stings", "weight_kg": 0.2,
        "sentient": False, "anatomy": "avian",
        "desc": "A tipsy 12 cm yellowjacket orbiting a pile of fermenting apples.",
    },
    "apple_worm": {
        "key": "giant apple worm",
        "short": "giant apple worm",
        "aliases": ["worm", "apple worm"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "gnaws", "weight_kg": 2.2,
        "sentient": False, "anatomy": "serpent",
        "desc": "A plump 60 cm orchard grub wriggling out of a hollowed cider barrel.",
    },
    "apple_magpie": {
        "key": "apple magpie",
        "short": "apple magpie",
        "aliases": ["magpie", "bird"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "pecks", "weight_kg": 0.4,
        "sentient": False, "anatomy": "avian",
        "desc": "A sharp-eyed 44 cm magpie with a beak full of stolen apple seeds.",
    },
    "orchard_plum_weevil": {
        "key": "plum weevil",
        "short": "plum weevil",
        "aliases": ["weevil", "beetle"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "bites", "weight_kg": 0.1,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A coppery 6 cm weevil with a long snout and a taste for ripe plums.",
    },
    "orchard_lizard": {
        "key": "wall lizard",
        "short": "wall lizard",
        "aliases": ["lizard", "wall"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 122,
        "attack": "nips", "weight_kg": 0.3,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A quick green 20 cm lizard basking on warm mossy stones.",
    },
    "cider_hornet": {
        "key": "cider hornet",
        "short": "cider hornet",
        "aliases": ["hornet", "wasp"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "stings", "weight_kg": 0.3,
        "sentient": False, "anatomy": "avian",
        "desc": "A heavy 4 cm hornet humming like a tiny, furious saw.",
    },
    "orchard_dormouse": {
        "key": "orchard dormouse",
        "short": "orchard dormouse",
        "aliases": ["dormouse", "mouse"],
        "level": 1, "hp": 16, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "nibbles", "weight_kg": 0.2,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A golden 15 cm dormouse guarding a hoard of dried apple slices.",
    },
    "orchard_bee": {
        "key": "orchard bee swarm",
        "short": "orchard bee swarm",
        "aliases": ["bee", "bees", "swarm"],
        "level": 2, "hp": 28, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "swarms", "weight_kg": 0.5,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A buzzing golden cloud of bees defending a straw skep with zeal.",
    },
    "orchard_rat": {
        "key": "cider barn rat",
        "short": "cider barn rat",
        "aliases": ["rat", "barn rat"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 125,
        "attack": "bites", "weight_kg": 0.6,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A plump brown 30 cm rat, glossy from a diet of spilled cider.",
    },
    "cider_slug": {
        "key": "cellar slug",
        "short": "cellar slug",
        "aliases": ["slug", "cellar"],
        "level": 1, "hp": 24, "dmg_min": 1, "dmg_max": 2, "xp": 122,
        "attack": "slimes", "weight_kg": 0.4,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A glossy black 18 cm slug sliding over damp cellar flagstones.",
    },
    "orchard_frog": {
        "key": "brook frog",
        "short": "brook frog",
        "aliases": ["frog", "brook"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "rams", "weight_kg": 0.3,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A speckled 12 cm frog that leaps at ankles with surprising confidence.",
    },
    "orchard_snake": {
        "key": "grass snake",
        "short": "grass snake",
        "aliases": ["snake", "grass"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "strikes", "weight_kg": 1.1,
        "sentient": False, "anatomy": "serpent",
        "desc": "A sleek olive 1 m grass snake sliding through the brookside reeds.",
    },
}
