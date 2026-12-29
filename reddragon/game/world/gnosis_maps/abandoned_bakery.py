"""Abandoned Bakery (Gnosis newbie area 21), expanded to 28 rooms.

Isolated map module. Exports AREA (same schema as EXTRA_NEWBIE_AREAS in
world/gnosis_extra.py) and MOBS (same schema as EXTRA_NEWBIE_MOBS).
Original room ids, titles, quest rooms (ab_shop, ab_pantry, ab_ovens) and
original mob keys are preserved. Every exit is bidirectional.
"""

AREA = {
    "id": "abandoned_bakery",
    "name": "Abandoned Bakery",
    "short": "Abandoned Bakery",
    "aliases": ["bakery", "abandoned bakery", "bread", "21"],
    "level_band": "2-3",
    "blurb": "Flour clouds, brick oven halls, flour cellars, sack lofts, dough lumps, yeast imps.",
    "entry": "ab_shop",
    "rooms": [
        # ---------------- Shop front ----------------
        {
            "id": "ab_shop",
            "title": "Dusty Counter Front",
            "desc": (
                "A thick snow of rye flour coats the bread shelves and brass "
                "scales. A return portal glows by the door (|wportal|n). A "
                "floury office door stands west, and the shop window faces south."
            ),
            "exits": {"north": "ab_pantry", "east": "ab_ovens", "west": "ab_office", "south": "ab_window"},
            "mobs": ["flour_pigeon"],
        },
        {
            "id": "ab_window",
            "title": "Shop Window Alcove",
            "desc": (
                "A wide bow window looks out onto the street through glass "
                "fogged with flour dust. A display stand holds three loaves "
                "hard enough to be used as doorstops, and probably have been."
            ),
            "exits": {"north": "ab_shop", "west": "ab_display", "east": "ab_stable"},
            "mobs": ["flour_pigeon"],
        },
        {
            "id": "ab_display",
            "title": "Display Alcove",
            "desc": (
                "Glass cases line this corner alcove, each labelled for cakes "
                "that vanished years ago. A single petrified bun sits under a "
                "dome, displayed like a crown jewel of stubbornness."
            ),
            "exits": {"east": "ab_window", "north": "ab_office"},
            "mobs": ["pastry_moth"],
        },
        {
            "id": "ab_office",
            "title": "Baker's Office",
            "desc": (
                "A roll-top desk sags under account books and unpaid flour "
                "bills. The last entry reads, in a shaky hand, that the dough "
                "has begun to rise on its own and shows no sign of stopping."
            ),
            "exits": {"east": "ab_shop", "south": "ab_display", "north": "ab_mill", "west": "ab_well"},
            "mobs": [],
        },
        {
            "id": "ab_well",
            "title": "Bakery Well",
            "desc": (
                "A stone well stands in a small yard behind the office, its "
                "bucket rope frayed but whole. The water below smells faintly "
                "of yeast, which is either convenient or deeply alarming."
            ),
            "exits": {"east": "ab_office", "northeast": "ab_mill"},
            "mobs": ["flour_mouse"],
        },
        {
            "id": "ab_mill",
            "title": "Hand Mill Room",
            "desc": (
                "Two round millstones sit one atop the other, the upper stone "
                "fitted with a worn wooden handle. Flour dust coats the floor "
                "so thickly that every footstep leaves a perfect print."
            ),
            "exits": {"south": "ab_office", "southwest": "ab_well", "east": "ab_pantry"},
            "mobs": ["flour_weevil", "flour_mouse"],
        },
        {
            "id": "ab_stable",
            "title": "Cart Stable",
            "desc": (
                "A delivery cart with one missing wheel leans in a stable "
                "that smells of old hay and horse. Bread baskets are stacked "
                "in the corner, chewed through at every seam."
            ),
            "exits": {"west": "ab_window", "north": "ab_ovens", "east": "ab_ash"},
            "mobs": ["flour_mouse", "crust_beetle"],
        },
        # ---------------- Pantry and flour cellars ----------------
        {
            "id": "ab_pantry",
            "title": "Sack Pantry",
            "desc": (
                "Chewed burlap sacks leak oats and hardtack crumbs across the "
                "boards while crust beetles scatter. Stone steps to the north "
                "lead down into the flour cellars."
            ),
            "exits": {"south": "ab_shop", "east": "ab_cellar", "west": "ab_mill", "north": "ab_flourstair"},
            "mobs": ['crust_beetle', 'flour_pigeon', 'scuttling_cockroach'],
        },
        {
            "id": "ab_flourstair",
            "title": "Flour Cellar Stair",
            "desc": (
                "Steep steps descend into cool darkness, each tread softened "
                "by a drift of flour. The air grows drier and dustier with "
                "every step, and sneezes echo back from below."
            ),
            "exits": {"south": "ab_pantry", "down": "ab_flourcellar"},
            "mobs": ["flour_weevil"],
        },
        {
            "id": "ab_flourcellar",
            "title": "Flour Cellar",
            "desc": (
                "A vaulted cellar holds flour in bins and barrels stacked to "
                "the ceiling. The dust hangs so thick that the lamplight turns "
                "it into a pale fog, and something large has rolled through it."
            ),
            "exits": {"up": "ab_flourstair", "west": "ab_bin", "east": "ab_sack"},
            "mobs": ['dough_lump', 'flour_weevil', 'scuttling_cockroach'],
        },
        {
            "id": "ab_bin",
            "title": "Grain Bin",
            "desc": (
                "A deep wooden bin of wheat grain fills most of this room, "
                "its surface rippled where small things have burrowed. A "
                "scoop stands upright in the grain like a flag of surrender."
            ),
            "exits": {"east": "ab_flourcellar", "north": "ab_rye"},
            "mobs": ["flour_weevil", "flour_weevil", "flour_mouse"],
        },
        {
            "id": "ab_rye",
            "title": "Rye Store",
            "desc": (
                "Sacks of dark rye flour are stacked against the walls, each "
                "stamped with a miller's mark of three wheat stalks. The air "
                "smells sour and earthy, like bread that has opinions."
            ),
            "exits": {"south": "ab_bin", "east": "ab_larder"},
            "mobs": ["rye_rat"],
        },
        {
            "id": "ab_sack",
            "title": "Sack Corridor",
            "desc": (
                "A corridor barely wide enough for a loaded handcart runs "
                "between walls of flour sacks. Several sacks have split, and "
                "their contents spill across the floor in pale dunes."
            ),
            "exits": {"west": "ab_flourcellar", "north": "ab_larder"},
            "mobs": ["crust_beetle", "rye_rat"],
        },
        {
            "id": "ab_larder",
            "title": "Honey Larder",
            "desc": (
                "Shelves of honey jars, butter crocks, and dried fruit line "
                "this cool larder. Most jars are empty, licked clean by "
                "visitors who left sticky prints on every shelf."
            ),
            "exits": {"south": "ab_sack", "west": "ab_rye", "southwest": "ab_yeast"},
            "mobs": ["pastry_moth", "rye_rat"],
        },
        {
            "id": "ab_yeast",
            "title": "Yeast Vat Room",
            "desc": (
                "Wooden vats of starter dough bubble slowly in the gloom, "
                "releasing sighs of warm, sour air. The starter has been fed "
                "by nobody for years and yet seems healthier than ever."
            ),
            "exits": {"south": "ab_cellar", "northeast": "ab_larder"},
            "mobs": ["yeast_imp", "sourdough_slime"],
        },
        {
            "id": "ab_cellar",
            "title": "Proofing Room",
            "desc": (
                "Warm yeasty air lingers around stacked proofing trays where "
                "oven imps duel with rolling pins. A ladder in the east wall "
                "of the kneading hall climbs to the flour lofts."
            ),
            "exits": {"west": "ab_pantry", "south": "ab_ovens", "east": "ab_knead", "north": "ab_yeast"},
            "mobs": ["yeast_imp", "dough_lump"],
        },
        {
            "id": "ab_knead",
            "title": "Kneading Hall",
            "desc": (
                "Long flour-dusted tables run down the hall, scarred by years "
                "of kneading and the occasional rolling pin duel. Dough clings "
                "to the undersides of the tables in pale stalactites."
            ),
            "exits": {"west": "ab_cellar", "east": "ab_icing", "up": "ab_stair"},
            "mobs": ["dough_lump", "yeast_imp"],
        },
        # ---------------- Oven halls ----------------
        {
            "id": "ab_ovens",
            "title": "Cold Brick Ovens",
            "desc": (
                "Three soot-stained baking hearths yawn open beside wooden "
                "peels and wobbling mounds of runaway dough. An archway east "
                "opens into a longer hall of brick ovens."
            ),
            "exits": {"west": "ab_shop", "north": "ab_cellar", "east": "ab_ovenhall", "south": "ab_stable"},
            "mobs": ["dough_lump"],
        },
        {
            "id": "ab_ovenhall",
            "title": "Brick Oven Hall",
            "desc": (
                "A vaulted hall lined with domed brick ovens, their mouths "
                "black with soot. The bricks still hold a faint warmth, as if "
                "the last fire went out only yesterday and resents the fact."
            ),
            "exits": {"west": "ab_ovens", "east": "ab_hearth", "north": "ab_peel", "south": "ab_ash"},
            "mobs": ["oven_brick_golem", "dough_lump"],
        },
        {
            "id": "ab_ash",
            "title": "Ash Pit",
            "desc": (
                "A sunken pit collects the ash raked from the ovens, grey and "
                "fine as flour. Footprints cross it in every direction, none "
                "of them quite the shape of a boot."
            ),
            "exits": {"west": "ab_stable", "north": "ab_ovenhall"},
            "mobs": ["ash_sprite"],
        },
        {
            "id": "ab_peel",
            "title": "Peel Rack",
            "desc": (
                "Long wooden bread peels hang in a rack along the wall, their "
                "blades scorched at the edges. One peel has been snapped in "
                "half, apparently in a disagreement with something doughy."
            ),
            "exits": {"south": "ab_ovenhall", "east": "ab_chimney"},
            "mobs": ["yeast_imp"],
        },
        {
            "id": "ab_hearth",
            "title": "Great Hearth",
            "desc": (
                "The largest oven in the bakery dominates this room, a brick "
                "dome wide enough to bake forty loaves at once. Its iron door "
                "hangs open, and a warm draft sighs out of the dark inside."
            ),
            "exits": {"west": "ab_ovenhall", "east": "ab_cooling", "north": "ab_chimney"},
            "mobs": ["oven_brick_golem", "ash_sprite"],
        },
        {
            "id": "ab_chimney",
            "title": "Chimney Nook",
            "desc": (
                "A nook at the base of the great chimney, where soot has "
                "drifted into soft black piles. Daylight falls down the flue "
                "in a thin grey column, full of floating ash."
            ),
            "exits": {"south": "ab_hearth", "west": "ab_peel"},
            "mobs": ["ash_sprite", "flour_pigeon"],
        },
        {
            "id": "ab_cooling",
            "title": "Cooling Racks",
            "desc": (
                "Tall wooden racks of wire shelves stand in rows, built to "
                "cool fresh bread. A few loaves remain, hard as bricks and "
                "furred with grey mould in delicate patterns."
            ),
            "exits": {"west": "ab_hearth", "north": "ab_icing"},
            "mobs": ["crust_beetle", "pastry_moth"],
        },
        {
            "id": "ab_icing",
            "title": "Icing Room",
            "desc": (
                "Marble slabs for rolling pastry sit beneath shelves of sugar "
                "jars and piping bags gone stiff with age. A ladder hatch in "
                "the ceiling leads up to the sack lofts."
            ),
            "exits": {"south": "ab_cooling", "west": "ab_knead", "up": "ab_sackloft"},
            "mobs": ["sourdough_slime", "pastry_moth"],
        },
        # ---------------- Lofts ----------------
        {
            "id": "ab_stair",
            "title": "Back Stair",
            "desc": (
                "A narrow wooden stair climbs from the kneading hall to the "
                "lofts, each step groaning a different note. Flour sifts down "
                "from the boards above whenever anyone moves upstairs."
            ),
            "exits": {"down": "ab_knead", "up": "ab_loft"},
            "mobs": ["flour_mouse"],
        },
        {
            "id": "ab_loft",
            "title": "Flour Loft",
            "desc": (
                "A dusty loft under the rafters, stacked with empty flour "
                "sacks and broken bread baskets. Gaps in the roof tiles let "
                "in thin blades of light and the occasional pigeon."
            ),
            "exits": {"down": "ab_stair", "east": "ab_sackloft"},
            "mobs": ["flour_pigeon", "flour_pigeon", "rye_rat"],
        },
        {
            "id": "ab_sackloft",
            "title": "Hanging Sack Loft",
            "desc": (
                "Flour sacks hang from the rafters on ropes, hoisted up to "
                "keep them from the rats below. The sacks sway gently, and "
                "one of them is swaying in a rhythm all its own."
            ),
            "exits": {"west": "ab_loft", "down": "ab_icing"},
            "mobs": ["dough_lump", "yeast_imp"],
        },
    ],
}

MOBS = {
    'scuttling_cockroach': {'key': 'a scuttling cockroach', 'short': 'scuttling cockroach', 'aliases': ['cockroach', 'roach'], 'level': 1, 'hp': 3, 'dmg_min': 1, 'dmg_max': 2, 'xp': 50, 'attack': 'nibbles', 'weight_kg': 0.002, 'sentient': False, 'anatomy': 'arachnid', 'fixed_cockroach': True, 'desc': 'A small brown cockroach hurries along as if late for a very dull appointment. It regards your boots as a temporary inconvenience.'},
    "dough_lump": {
        "key": "risen dough golem",
        "short": "risen dough lump",
        "aliases": ["dough", "lump", "slime"],
        "level": 2, "hp": 38, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "smothers", "weight_kg": 8.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A yeasty 60 cm mound of sourdough that refuses to stay in its pan.",
    },
    "flour_pigeon": {
        "key": "flour pigeon",
        "short": "flour pigeon",
        "aliases": ["pigeon", "flour", "bird"],
        "level": 2, "hp": 28, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "pecks", "weight_kg": 0.9,
        "sentient": False, "anatomy": "avian",
        "desc": "A chalk-white 35 cm bakery pigeon coughing puffs of rye flour.",
    },
    "yeast_imp": {
        "key": "yeast imp",
        "short": "yeast imp",
        "aliases": ["imp", "yeast"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "swats", "weight_kg": 15.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A flour-caked 85 cm oven imp brandishing a charred rolling pin.",
    },
    "crust_beetle": {
        "key": "crust beetle",
        "short": "crust beetle",
        "aliases": ["beetle", "crust"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "crunches", "weight_kg": 1.2,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A bread-brown 20 cm pantry beetle chewing through hardtack tins.",
    },
    "flour_mouse": {
        "key": "flour mouse",
        "short": "flour mouse",
        "aliases": ["mouse", "flour mouse"],
        "level": 2, "hp": 24, "dmg_min": 1, "dmg_max": 3, "xp": 185,
        "attack": "nibbles", "weight_kg": 0.1,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A small 9 cm mouse powdered white from whiskers to tail.",
    },
    "rye_rat": {
        "key": "rye rat",
        "short": "rye rat",
        "aliases": ["rat", "rye"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "bites", "weight_kg": 0.8,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A plump 40 cm rat grown bold on stolen rye and butter.",
    },
    "flour_weevil": {
        "key": "flour weevil",
        "short": "flour weevil",
        "aliases": ["weevil", "flour weevil"],
        "level": 2, "hp": 26, "dmg_min": 2, "dmg_max": 3, "xp": 185,
        "attack": "nibbles", "weight_kg": 0.1,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A rust-brown weevil barely 1 cm long, travelling in hungry crowds.",
    },
    "pastry_moth": {
        "key": "pastry moth",
        "short": "pastry moth",
        "aliases": ["moth", "pastry"],
        "level": 2, "hp": 24, "dmg_min": 2, "dmg_max": 3, "xp": 185,
        "attack": "flutters at", "weight_kg": 0.1,
        "sentient": False, "anatomy": "avian",
        "desc": "A dusty 3 cm moth that lays its eggs in forgotten cake tins.",
    },
    "sourdough_slime": {
        "key": "sourdough slime",
        "short": "sourdough slime",
        "aliases": ["slime", "sourdough", "ooze"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "engulfs", "weight_kg": 10.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A bubbling 65 cm blob of overfed starter that smells sharply of vinegar.",
    },
    "oven_brick_golem": {
        "key": "oven brick golem",
        "short": "oven brick golem",
        "aliases": ["golem", "brick", "oven golem"],
        "level": 3, "hp": 52, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "slams", "weight_kg": 60.0,
        "sentient": False, "anatomy": "construct",
        "desc": "A squat 1.1 m figure of loose oven bricks held together by old mortar and spite.",
    },
    "ash_sprite": {
        "key": "ash sprite",
        "short": "ash sprite",
        "aliases": ["sprite", "ash"],
        "level": 3, "hp": 36, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "chokes", "weight_kg": 1.0,
        "sentient": False, "anatomy": "spectral",
        "desc": "A swirling 80 cm wisp of warm ash that drifts out of cold ovens.",
    },
}
