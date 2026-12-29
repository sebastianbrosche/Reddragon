"""Expanded Cat World map (HOLM newbie area 8).

Isolated data module. Exports AREA and MOBS in the same schema as
world.gnosis.NEWBIE_AREAS / NEWBIE_MOBS. Not wired in yet.
"""

MOBS = {
    # Original species
    "alley_tom": {
        "key": "alley tom",
        "short": "alley tom",
        "aliases": ["tom", "cat"],
        "level": 1, "hp": 25, "dmg_min": 1, "dmg_max": 3, "xp": 128,
        "attack": "rakes", "weight_kg": 5.2,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A notch-eared tabby tomcat lounging on a crate and judging your posture.",
    },
    "rooftop_tabby": {
        "key": "rooftop tabby",
        "short": "rooftop tabby",
        "aliases": ["tabby", "cat"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "claws", "weight_kg": 5.8,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A sleek orange cat balancing along a 2 m timber rail, tail flicking.",
    },
    "catfolk_pickpocket": {
        "key": "catfolk pickpocket",
        "short": "catfolk pickpocket",
        "aliases": ["catfolk", "pickpocket"],
        "level": 3, "hp": 48, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "stabs", "weight_kg": 46.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A nimble 1.5 m feline rogue checking pockets with theatrical innocence.",
    },
    # New species
    "milk_thief_kitten": {
        "key": "milk thief kitten",
        "short": "milk thief kitten",
        "aliases": ["kitten", "cat", "thief"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 2, "xp": 122,
        "attack": "pounces on", "weight_kg": 1.2,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A 25 cm grey kitten with a milk moustache and the nerve of a highwayman.",
    },
    "mangy_alley_cat": {
        "key": "mangy alley cat",
        "short": "alley cat",
        "aliases": ["cat", "alley cat"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "scratches", "weight_kg": 4.1,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A thin grey alley cat with half an ear missing, guarding a gutter full of fish heads.",
    },
    "young_lynx": {
        "key": "tufted young lynx",
        "short": "young lynx",
        "aliases": ["lynx", "cat"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "pounces on", "weight_kg": 9.5,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A young lynx with black ear tufts, crouched over a stolen sprat and daring anyone to argue.",
    },
    "cellar_mouse_swarm": {
        "key": "bold cellar mouse",
        "short": "cellar mouse",
        "aliases": ["mouse", "cellar mouse"],
        "level": 1, "hp": 16, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "nibbles", "weight_kg": 0.2,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A 10 cm brown mouse, cat prey that keeps slipping out of the mousery shed.",
    },
    "chimney_pigeon": {
        "key": "sooty chimney pigeon",
        "short": "chimney pigeon",
        "aliases": ["pigeon", "bird"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 125,
        "attack": "flaps at", "weight_kg": 0.5,
        "sentient": False, "anatomy": "avian",
        "desc": "A pigeon blackened by chimney soot, cat prey that the rooftop cats watch from the eaves.",
    },
    "calico_queen_guard": {
        "key": "calico queen's guard",
        "short": "calico guard",
        "aliases": ["catfolk", "guard", "calico"],
        "level": 3, "hp": 54, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "slashes", "weight_kg": 52.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A tall calico catfolk in a quilted vest, holding a hooked staff and yawning on duty.",
    },
    "catfolk_fishmonger": {
        "key": "surly catfolk fishmonger",
        "short": "catfolk fishmonger",
        "aliases": ["catfolk", "fishmonger", "monger"],
        "level": 2, "hp": 40, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "swats with a fish", "weight_kg": 50.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A broad catfolk in a stained apron swinging a 2 kg cod like a club and daring you to haggle.",
    },
    "mouser_hound": {
        "key": "lost mouser hound",
        "short": "mouser hound",
        "aliases": ["hound", "dog"],
        "level": 3, "hp": 50, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "snaps at", "weight_kg": 26.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A confused 65 cm hound that wandered into the cat quarter and has been hissed at ever since.",
    },
    "attic_tom": {
        "key": "one-eyed attic tom",
        "short": "attic tom",
        "aliases": ["tom", "cat"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "claws", "weight_kg": 5.5,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A heavy black tom with one eye, sprawled across an old trunk and claiming the whole attic.",
    },
    "belfry_owl": {
        "key": "belfry owl",
        "short": "belfry owl",
        "aliases": ["owl", "bird"],
        "level": 3, "hp": 46, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "talons", "weight_kg": 2.2,
        "sentient": False, "anatomy": "avian",
        "desc": "A barn owl with a 90 cm wingspan, a rival hunter glaring down at the cats from a beam beside the bell.",
    },
    "catnip_tom": {
        "key": "catnip-drunk tom",
        "short": "catnip tom",
        "aliases": ["tom", "cat"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "swats", "weight_kg": 5.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A fat ginger tom rolling in the catnip, purring loudly and swatting at anything that blocks the sun.",
    },
    "pantry_cat": {
        "key": "cream-stealing pantry cat",
        "short": "pantry cat",
        "aliases": ["cat", "pantry cat"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "claws", "weight_kg": 6.4,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A plump white cat with cream on its whiskers, sitting between you and the last full milk pan.",
    },
}


def _r(rid, title, desc, exits, mobs):
    return {"id": rid, "title": title, "desc": desc, "exits": exits, "mobs": mobs}


AREA = {
    "id": "cat_world",
    "name": "Cat World",
    "short": "Cat World",
    "aliases": ["cat", "cats", "cat world", "catfolk", "8"],
    "level_band": "1-3",
    "blurb": "Milk-crate alleys, scratching trees, rogues.",
    "entry": "cw_alley",
    "rooms": [
        _r("cw_alley", "Cat World Entry Alley",
           "Sun-warmed brick walls smell of salt fish and dry timber. A "
           "return portal hums beside a stack of milk crates (type "
           "|wportal|n to return to Gnosis).",
           {"north": "cw_tree", "east": "cw_roofs", "south": "cw_gutter", "west": "cw_crates"},
           ["alley_tom"]),
        _r("cw_tree", "Great Scratching Tree",
           "A broad elm trunk is shredded 2 m up by generations of claws, "
           "with wooden platforms nailed into the lower boughs.",
           {"south": "cw_alley", "east": "cw_market", "north": "cw_laundry",
            "west": "cw_garden", "up": "cw_loft"},
           ["rooftop_tabby"]),
        _r("cw_roofs", "Sunlit Timber Walk",
           "Narrow 1 m plank bridges connect low tile roofs overlooking "
           "the bustling feline quarter.",
           {"west": "cw_alley", "north": "cw_market", "east": "cw_chimney", "south": "cw_sunledge"},
           ["rooftop_tabby"]),
        _r("cw_market", "Fishbone Square",
           "Striped awnings shade barrels of dried sprats while nimble "
           "catfolk eye every passing coin purse.",
           {"west": "cw_tree", "south": "cw_roofs", "east": "cw_fishstall", "north": "cw_shrine"},
           ["catfolk_pickpocket"]),
        _r("cw_gutter", "South Gutter Run",
           "Rainwater trickles along a stone gutter between leaning houses. "
           "Fish heads bob in the slow current, and paw prints in the mud "
           "all point toward the smell of lunch.",
           {"north": "cw_alley", "east": "cw_sunledge"},
           ["mangy_alley_cat"]),
        _r("cw_crates", "Milk Crate Stacks",
           "Wooden milk crates rise in crooked towers, some empty, some "
           "holding sleeping cats curled like commas. A chalk sign offers "
           "CRATES FOR RENT, NO DOGS.",
           {"east": "cw_alley", "north": "cw_garden", "west": "cw_barrel"},
           ["milk_thief_kitten", "alley_tom"]),
        _r("cw_barrel", "Rain Barrel Corner",
           "Three rain barrels stand under a dripping downpipe. The water "
           "is green, the lids are chewed, and a small paw has left a "
           "perfect print on the dust of the nearest lid.",
           {"east": "cw_crates", "north": "cw_mousery"},
           ["milk_thief_kitten", "mangy_alley_cat"]),
        _r("cw_mousery", "Mousery Shed",
           "A shed stacked with tiny cages, all open and all empty. A "
           "painted board lists the mice by name, with a sad line drawn "
           "through every one.",
           {"south": "cw_barrel", "east": "cw_garden"},
           ["cellar_mouse_swarm", "mouser_hound"]),
        _r("cw_garden", "Catnip Garden",
           "Raised beds of catnip and valerian fill a walled garden. The "
           "air is sweet and slightly suspicious. Several cats lie flat "
           "among the leaves, smiling at nothing.",
           {"south": "cw_crates", "east": "cw_tree", "west": "cw_mousery", "north": "cw_wallwalk"},
           ["catnip_tom", "alley_tom"]),
        _r("cw_wallwalk", "Garden Wall Walk",
           "The top of the garden wall is wide enough for a cat and barely "
           "wide enough for you. Ivy spills over both sides, and the view "
           "north ends at a squat bell tower.",
           {"east": "cw_laundry", "south": "cw_garden", "north": "cw_belfry"},
           ["rooftop_tabby"]),
        _r("cw_laundry", "Laundry Lines",
           "Lines of washing stretch between poles: small shirts, long "
           "scarves, and one enormous sock. Claw holes decorate most of "
           "the linen in neat rows.",
           {"south": "cw_tree", "east": "cw_shrine", "west": "cw_wallwalk", "up": "cw_attic"},
           ["alley_tom", "milk_thief_kitten"]),
        _r("cw_shrine", "Shrine of the First Purr",
           "A stone alcove holds a carved cat with closed eyes and a bowl "
           "of offerings: fish bones, ribbons, and a single silver bell. "
           "Visitors are expected to whisper. The cats do not.",
           {"south": "cw_market", "west": "cw_laundry", "east": "cw_tailor", "north": "cw_queen"},
           ["calico_queen_guard"]),
        _r("cw_queen", "Cushion Hall of the Calico Queen",
           "Hundreds of cushions cover the floor of a long hall. At the far "
           "end, an empty velvet seat waits under a canopy. The queen is "
           "out. A note says she is napping, which is the same thing.",
           {"south": "cw_shrine", "east": "cw_cushion"},
           ["calico_queen_guard", "catfolk_pickpocket"]),
        _r("cw_cushion", "Cushion Store",
           "Shelves sag under spare cushions, feather pillows, and folded "
           "blankets. A ladder leans against the highest shelf, where "
           "something purrs in its sleep.",
           {"west": "cw_queen", "south": "cw_tailor"},
           ["rooftop_tabby"]),
        _r("cw_tailor", "Catfolk Tailor's Shop",
           "Bolts of cloth and tiny brass bells cover a workbench. Half "
           "finished cloaks hang from hooks, each with a slit cut neatly "
           "for a tail.",
           {"west": "cw_shrine", "south": "cw_fishstall", "north": "cw_cushion"},
           ["catfolk_pickpocket"]),
        _r("cw_fishstall", "Sprat Seller's Stall",
           "A counter of wet slate holds rows of silver sprats on ice. "
           "Scales glitter on the ground, and the smell draws every cat "
           "within three streets.",
           {"west": "cw_market", "south": "cw_chimney", "north": "cw_tailor"},
           ["catfolk_fishmonger", "young_lynx"]),
        _r("cw_chimney", "Chimney Pot Row",
           "A line of clay chimney pots stands along a roof ridge, each "
           "puffing a thin thread of smoke. Soot streaks the tiles, and "
           "iron rungs climb toward the eaves.",
           {"west": "cw_roofs", "south": "cw_dock", "north": "cw_fishstall",
            "east": "cw_rainspout", "up": "cw_eaves"},
           ["chimney_pigeon"]),
        _r("cw_rainspout", "Rainspout Ledge",
           "A narrow ledge ends at a carved stone spout shaped like a "
           "yawning cat. Rainwater drips from its mouth into a barrel far "
           "below, one patient drop at a time.",
           {"west": "cw_chimney"},
           ["chimney_pigeon", "young_lynx"]),
        _r("cw_sunledge", "Sunlit Ledge",
           "A wide stone ledge catches the afternoon sun. Cats lie in "
           "warm patches, arranged so that none of them touches another, "
           "which appears to be a matter of principle.",
           {"north": "cw_roofs", "west": "cw_gutter", "east": "cw_dock"},
           ["alley_tom", "rooftop_tabby"]),
        _r("cw_dock", "Fish Barrel Dock",
           "A small wooden dock juts over a canal where barges unload "
           "barrels of salted fish. Ropes coil on the planks, and a cellar "
           "hatch stands open beside the mooring post.",
           {"west": "cw_sunledge", "north": "cw_chimney", "down": "cw_cellar"},
           ["young_lynx", "mangy_alley_cat"]),
        _r("cw_cellar", "Canal Cellar",
           "Damp steps lead down into a brick cellar stacked with fish "
           "barrels. The air is cold and salty, and small claws tick "
           "somewhere behind the barrels.",
           {"up": "cw_dock", "east": "cw_milk"},
           ["cellar_mouse_swarm", "pantry_cat"]),
        _r("cw_milk", "Milk Pantry",
           "Shallow pans of milk cool on stone shelves, each covered with "
           "a cloth weighted by a pebble. Several cloths have been pushed "
           "aside with great care.",
           {"west": "cw_cellar"},
           ["milk_thief_kitten", "pantry_cat"]),
        _r("cw_loft", "Scratching Tree Loft",
           "A platform high in the elm holds a nest of blankets and a "
           "basket of stolen ribbons. From here the quarter spreads out "
           "in tiles, chimneys, and sleeping cats.",
           {"down": "cw_tree", "north": "cw_attic", "east": "cw_bridge"},
           ["rooftop_tabby"]),
        _r("cw_bridge", "Rope and Plank Bridge",
           "A swaying bridge of rope and short planks links the tree loft "
           "to the rooftops. It dips in the middle, and every plank has "
           "been scratched by someone testing their grip.",
           {"west": "cw_loft", "east": "cw_eaves"},
           ["rooftop_tabby"]),
        _r("cw_eaves", "High Eaves",
           "The highest eaves of the quarter meet under a carved ridge "
           "beam. Pigeons shuffle along the gutter, and the wind carries "
           "the smell of fish and woodsmoke.",
           {"west": "cw_bridge", "down": "cw_chimney"},
           ["chimney_pigeon", "young_lynx"]),
        _r("cw_attic", "Dusty Attic",
           "An attic under the laundry roof holds old trunks, broken "
           "spinning wheels, and cobwebs thick as lace. Light falls "
           "through gaps in the tiles in thin bright stripes.",
           {"down": "cw_laundry", "west": "cw_belfry", "south": "cw_loft"},
           ["attic_tom"]),
        _r("cw_belfry", "Bell Tower Belfry",
           "A cracked bronze bell hangs in an open tower. Droppings and "
           "old feathers cover the floor, and the beams above are quiet "
           "in a way that feels deliberate.",
           {"south": "cw_wallwalk", "east": "cw_attic", "west": "cw_nook"},
           ["belfry_owl"]),
        _r("cw_nook", "Bell Keeper's Nook",
           "A small room off the belfry holds a cot, a cold stove, and a "
           "shelf of bell ropes coiled like sleeping snakes. The keeper "
           "left years ago. The cats moved in the same afternoon.",
           {"east": "cw_belfry"},
           ["alley_tom", "attic_tom"]),
    ],
}
