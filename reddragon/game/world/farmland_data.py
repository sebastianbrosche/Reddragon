"""
Complete room graph, mob roster, and deterministic pasture generator for
The Long Fields Farmland (levels 10 to 20, southeast of Illium).

Inspired by the classic Islands of Myth Gossamer Farm layout (split pastures,
farmhouse house/out and backdoor/out, barn stall/out, hayloft and cellar u/d)
and extended into six interconnected zones (~1,860 rooms):

  1. farmstead   - The Farmstead & Yards (farmhouse, hay barn, windmill, pond, yards)
  2. poultry     - Poultry & Barnyard Fields (coops, granaries, goose marsh, ditch loops)
  3. livestock   - Livestock Pastures & Orchards (sheep meadows, pig hollows, goat crags, cider orchard)
  4. warren      - The Sunken Goblin Warren (under the Great Hay Barn to East Ditch culvert)
  5. cursed      - The Cursed Furrow (blighted west acre and Toppled Boundary Stone)
  6. pastures    - The Great Horse Pastures (~1,540 rooms across a 42x40 irregular footprint
                   with split-rail fences, gates, Millstone Creek with fords/bridges, 7 landmarks,
                   one horse per room, and farm_se_edge ready for the far-southeast party swamp)
"""

from __future__ import annotations

import hashlib
import re

AREA_ID = "farmland"
AREA_NAME = "The Long Fields Farmland"
CONNECT_BANDIT_CAMP_ID = 2543  # #2543 Bandit Camp (illium_outskirts)
SE_SWAMP_EDGE_KEY = "farm_se_edge"

# Opposite exit map for bidirectional pairing
OPPOSITE = {
    "north": "south",
    "south": "north",
    "east": "west",
    "west": "east",
    "northeast": "southwest",
    "southwest": "northeast",
    "northwest": "southeast",
    "southeast": "northwest",
    "up": "down",
    "down": "up",
    "in": "out",
    "out": "in",
    "house": "out",
    "backdoor": "out",
    "stall": "out",
}

# ---------------------------------------------------------------------------
# Mob Roster (explicit XP per Sebastian: 2k-8k animals, 5k-6k horses, ~12k goblins)
# ---------------------------------------------------------------------------

MOBS = {
    # --- Small Animals & Poultry (2,000 to 4,500 XP) ---
    "barn_rat": {
        "key": "barn rat",
        "aliases": ["rat", "barn rat", "fat rat"],
        "species": "rat",
        "family": "vermin",
        "level": 10,
        "hp": 58,
        "dmg": (4, 8),
        "xp": 2000,
        "loot_tier": 1,
        "desc": (
            "A grain-fed barn rat the size of a loaf of rye bread. Its whiskers twitch with the "
            "confidence of an animal that has never once paid rent."
        ),
        "taunts": [
            "The barn rat bares two yellow chisels and refuses to surrender its grain sack.",
            "The barn rat skitters sideways, sizing up your bootlaces.",
        ],
    },
    "scratching_hen": {
        "key": "scratching hen",
        "aliases": ["hen", "scratching hen", "chicken"],
        "species": "chicken",
        "family": "poultry",
        "level": 10,
        "hp": 62,
        "dmg": (4, 8),
        "xp": 2200,
        "loot_tier": 1,
        "desc": (
            "A speckled brown hen pecking furiously at gravel and beetle shells. She regards "
            "every passing boot as a personal insult."
        ),
        "taunts": [
            "The scratching hen ruffles her neck feathers and lets out an indignant squawk.",
            "The scratching hen flaps half a meter off the dirt, talons first.",
        ],
    },
    "farm_chicken": {
        "key": "plump farm chicken",
        "aliases": ["chicken", "farm chicken", "plump chicken"],
        "species": "chicken",
        "family": "poultry",
        "level": 10,
        "hp": 68,
        "dmg": (5, 9),
        "xp": 2500,
        "loot_tier": 1,
        "desc": (
            "A heavy, oat-fattened farm chicken with bright beady eyes and a surprising turn of "
            "speed when anyone looks hungry."
        ),
        "taunts": [
            "The plump farm chicken charges in a blizzard of loose down.",
            "The plump farm chicken delivers a sharp, unhurried peck toward your shin.",
        ],
    },
    "belligerent_rooster": {
        "key": "belligerent rooster",
        "aliases": ["rooster", "belligerent rooster", "cockerel"],
        "species": "rooster",
        "family": "poultry",
        "level": 11,
        "hp": 82,
        "dmg": (6, 11),
        "xp": 3400,
        "loot_tier": 1,
        "desc": (
            "A crimson-combed rooster armed with curved horn spurs and the conviction that he "
            "owns every square meter of dirt he can see."
        ),
        "taunts": [
            "The belligerent rooster crows loud enough to rattle the coop latch.",
            "The belligerent rooster leaps spur-first, furious that you exist in his yard.",
        ],
    },
    "barnyard_goose": {
        "key": "barnyard goose",
        "aliases": ["goose", "barnyard goose"],
        "species": "goose",
        "family": "poultry",
        "level": 11,
        "hp": 90,
        "dmg": (7, 12),
        "xp": 3800,
        "loot_tier": 1,
        "desc": (
            "A broad-chested grey goose with a neck like a whip handle and zero respect for "
            "armed adventurers."
        ),
        "taunts": [
            "The barnyard goose lowers its head to knee height and hisses like a leaking boiler.",
            "The barnyard goose beats its wings with a hollow clap.",
        ],
    },
    "hissing_gander": {
        "key": "hissing gander",
        "aliases": ["gander", "hissing gander", "goose"],
        "species": "goose",
        "family": "poultry",
        "level": 12,
        "hp": 102,
        "dmg": (8, 13),
        "xp": 4500,
        "loot_tier": 1,
        "desc": (
            "A veteran white gander scarred from years of chasing farm dogs off the pond bank. "
            "Its orange beak snaps shut with a sound like garden shears."
        ),
        "taunts": [
            "The hissing gander spreads both wings and advances without a hint of self-preservation.",
            "The hissing gander honks a flat war cry across the reeds.",
        ],
    },

    # --- Livestock (4,200 to 8,000 XP) ---
    "woolly_ewe": {
        "key": "woolly ewe",
        "aliases": ["ewe", "sheep", "woolly ewe"],
        "species": "sheep",
        "family": "livestock",
        "level": 11,
        "hp": 95,
        "dmg": (6, 11),
        "xp": 4200,
        "loot_tier": 2,
        "desc": (
            "A stout lowland ewe wrapped in a dense winter fleece that turns light blades as "
            "well as boiled leather."
        ),
        "taunts": [
            "The woolly ewe drops her head and trots straight at your knees.",
            "The woolly ewe bleats once, then plants all four hooves in the turf.",
        ],
    },
    "stubborn_billy_goat": {
        "key": "stubborn billy goat",
        "aliases": ["goat", "billy goat", "stubborn billy goat"],
        "species": "goat",
        "family": "livestock",
        "level": 12,
        "hp": 112,
        "dmg": (8, 14),
        "xp": 5200,
        "loot_tier": 2,
        "desc": (
            "A bearded billy goat with swept-back ridged horns and rectangular yellow eyes that "
            "have never once reconsidered a bad idea."
        ),
        "taunts": [
            "The stubborn billy goat rears up on its hind legs and brings its horns down hard.",
            "The stubborn billy goat chews a tuft of thistle while plotting your bruised ribs.",
        ],
    },
    "mud_caked_sow": {
        "key": "mud-caked sow",
        "aliases": ["sow", "pig", "mud-caked sow"],
        "species": "pig",
        "family": "livestock",
        "level": 13,
        "hp": 128,
        "dmg": (9, 15),
        "xp": 6000,
        "loot_tier": 2,
        "desc": (
            "A hundred-kilogram brood sow armored in dried clay and bad temper. She has broken "
            "through three oak fences this season alone."
        ),
        "taunts": [
            "The mud-caked sow grunts low in her throat and shoves forward like a rolling barrel.",
            "The mud-caked sow kicks up clods of black mire.",
        ],
    },
    "tusker_farm_hog": {
        "key": "tusker farm hog",
        "aliases": ["hog", "boar", "pig", "tusker hog", "tusker farm hog"],
        "species": "hog",
        "family": "livestock",
        "level": 14,
        "hp": 152,
        "dmg": (10, 17),
        "xp": 7200,
        "loot_tier": 2,
        "desc": (
            "A bristled, half-feral farm hog whose lower tusks have grown into curved ivory "
            "hooks. The farmhands toss its slop over the fence and leave immediately."
        ),
        "taunts": [
            "The tusker farm hog whets its lower tusks with a dry clack.",
            "The tusker farm hog lowers its heavy snout and charges.",
        ],
    },
    "bellwether_ram": {
        "key": "bellwether ram",
        "aliases": ["ram", "bellwether", "bellwether ram", "sheep"],
        "species": "ram",
        "family": "livestock",
        "level": 14,
        "hp": 165,
        "dmg": (11, 18),
        "xp": 7800,
        "loot_tier": 2,
        "desc": (
            "A heavy-shouldered flock leader crowned with spiral horns thick as a blacksmith's "
            "wrist. A dented brass bell hangs silent against its matted chest."
        ),
        "taunts": [
            "The bellwether ram scrapes the turf twice and launches itself forward.",
            "The bellwether ram shakes its coiled horns with a dull brass clank.",
        ],
    },
    "prized_highland_bull": {
        "key": "prized highland bull",
        "aliases": ["bull", "highland bull", "prized bull"],
        "species": "bull",
        "family": "livestock",
        "level": 15,
        "hp": 185,
        "dmg": (12, 19),
        "xp": 8000,
        "loot_tier": 2,
        "desc": (
            "A shaggy rust-red bull with wide sweeping horns and a brass nose-ring that only "
            "serves as a decoration. Half a tonne of muscle and grievance."
        ),
        "taunts": [
            "The prized highland bull snorts steam into the cool air and paws a trench in the grass.",
            "The prized highland bull swings its wide horns in a slow, lethal arc.",
        ],
    },

    # --- Great Horse Pastures (5,000 to 6,000 XP, 100 to 200 HP, soloable ~Lv 15) ---
    "grazing_mare": {
        "key": "grazing mare",
        "aliases": ["mare", "horse", "grazing mare"],
        "species": "horse",
        "family": "horse",
        "level": 14,
        "hp": 125,
        "dmg": (9, 15),
        "xp": 5000,
        "loot_tier": 2,
        "desc": (
            "A bay pasture mare chewing mouthfuls of sweet oats beside a splintered feed trough. "
            "Her ears pin flat the instant you step inside kicking range."
        ),
        "taunts": [
            "The grazing mare whips her hind quarters around and lashes out with both hooves.",
            "The grazing mare snorts oat dust and snaps her teeth.",
        ],
    },
    "dappled_gelding": {
        "key": "dappled gelding",
        "aliases": ["gelding", "horse", "dappled gelding"],
        "species": "horse",
        "family": "horse",
        "level": 15,
        "hp": 145,
        "dmg": (10, 16),
        "xp": 5400,
        "loot_tier": 2,
        "desc": (
            "A tall grey dappled gelding with heavy feathered fetlocks and a mouth stained green "
            "from pasture clover. Fast on the turn and careless with its iron shoes."
        ),
        "taunts": [
            "The dappled gelding rears high and brings both forehooves hammering down.",
            "The dappled gelding circles on springy turf, ears flattened back.",
        ],
    },
    "chestnut_ploughhorse": {
        "key": "chestnut ploughhorse",
        "aliases": ["ploughhorse", "horse", "chestnut horse", "chestnut ploughhorse"],
        "species": "horse",
        "family": "horse",
        "level": 15,
        "hp": 165,
        "dmg": (11, 17),
        "xp": 5700,
        "loot_tier": 2,
        "desc": (
            "A broad-backed chestnut draught horse built to haul double-share iron ploughs "
            "through wet clay. Its shoulders are wider than a tavern door."
        ),
        "taunts": [
            "The chestnut ploughhorse drops its massive shoulder and drives forward.",
            "The chestnut ploughhorse stamps hard enough to rattle the fence rails.",
        ],
    },
    "iron_shod_stallion": {
        "key": "iron-shod stallion",
        "aliases": ["stallion", "horse", "iron-shod stallion"],
        "species": "horse",
        "family": "horse",
        "level": 16,
        "hp": 190,
        "dmg": (12, 18),
        "xp": 6000,
        "loot_tier": 2,
        "desc": (
            "A glossy black stallion fresh from the farrier's anvil, sporting thick iron shoes "
            "that strike sparks off pasture flint. It defends its feed trough like a throne."
        ),
        "taunts": [
            "The iron-shod stallion screams a challenge and pivots to kick.",
            "Sparks fly as the iron-shod stallion slams its hooves into the stones.",
        ],
    },
    "old_thunderhoof": {
        "key": "Old Thunderhoof",
        "aliases": ["thunderhoof", "old thunderhoof", "stallion", "horse"],
        "species": "horse",
        "family": "horse",
        "level": 17,
        "hp": 240,
        "dmg": (14, 21),
        "xp": 8500,
        "loot_tier": 3,
        "guaranteed_loot": True,
        "desc": (
            "A towering roan stallion with a white blaze down his nose and double-weight iron "
            "shoes hammered onto plates like dinner platters. Three stablehands have retired "
            "because of Old Thunderhoof."
        ),
        "taunts": [
            "Old Thunderhoof shakes his scarred mane and charges across the corral.",
            "The ground thuds beneath Old Thunderhoof's heavy iron shoes.",
        ],
    },

    # --- Raiding Goblins (~12,000 XP, sturdy, party-tuned) ---
    "goblin_chicken_thief": {
        "key": "goblin chicken-thief",
        "aliases": ["goblin", "chicken-thief", "thief", "goblin chicken-thief"],
        "species": "goblin",
        "family": "goblin",
        "level": 16,
        "hp": 260,
        "dmg": (14, 22),
        "xp": 11500,
        "loot_tier": 3,
        "desc": (
            "A wiry green-skinned goblin draped in stolen feed sacks and clutching a serrated "
            "shearing knife. Chicken feathers are tucked behind both pointed ears."
        ),
        "taunts": [
            "The goblin chicken-thief cackles and slashes low toward your hamstring.",
            "The goblin chicken-thief spits a feather and lunges in.",
        ],
    },
    "goblin_pitchfork_raider": {
        "key": "goblin pitchfork raider",
        "aliases": ["goblin", "raider", "pitchfork raider", "goblin pitchfork raider"],
        "species": "goblin",
        "family": "goblin",
        "level": 17,
        "hp": 295,
        "dmg": (15, 24),
        "xp": 12000,
        "loot_tier": 3,
        "desc": (
            "A scarred warren goblin wearing a dented milking pail as a helmet and wielding a "
            "three-tined iron pitchfork sharpened on barn stone. Much sturdier than any farm beast."
        ),
        "taunts": [
            "The goblin pitchfork raider jabs all three tines at your ribs.",
            "The goblin pitchfork raider bangs its bucket helm and grins crookedly.",
        ],
    },
    "goblin_hex_slinger": {
        "key": "goblin hex-slinger",
        "aliases": ["goblin", "hex-slinger", "shaman", "goblin hex-slinger"],
        "species": "goblin",
        "family": "goblin",
        "level": 17,
        "hp": 270,
        "dmg": (16, 25),
        "xp": 12200,
        "loot_tier": 3,
        "desc": (
            "A hunched goblin draped in copper wire, chicken skulls, and stolen brass bells. "
            "Green sparks crackle along its crooked ash staff."
        ),
        "taunts": [
            "The goblin hex-slinger rattles its bone charms and hurls a spit of sour green fire.",
            "The goblin hex-slinger mutters a curse that smells of burnt turnips.",
        ],
    },
    "goblin_iron_pot_bruiser": {
        "key": "goblin iron-pot bruiser",
        "aliases": ["goblin", "bruiser", "iron-pot bruiser", "goblin iron-pot bruiser"],
        "species": "goblin",
        "family": "goblin",
        "level": 18,
        "hp": 340,
        "dmg": (16, 25),
        "xp": 12500,
        "loot_tier": 3,
        "desc": (
            "A squat, broad-shouldered goblin strapped into hammered soup kettles and carrying "
            "an iron fence-post maul. Built to hold a warren tunnel against a whole party."
        ),
        "taunts": [
            "The goblin iron-pot bruiser swings its fence-post maul in a bone-rattling arc.",
            "Blows clang off the goblin iron-pot bruiser's kettle-plate breast.",
        ],
    },
    "warboss_grubsnout": {
        "key": "Warboss Grubsnout",
        "aliases": ["grubsnout", "warboss", "warboss grubsnout", "goblin"],
        "species": "goblin",
        "family": "goblin",
        "level": 19,
        "hp": 440,
        "dmg": (18, 28),
        "xp": 15000,
        "loot_tier": 3,
        "guaranteed_loot": True,
        "desc": (
            "A hulking goblin warboss crowned with a stolen brass weathercock and armored in "
            "riveted ploughshares. He drags a notched butcher's cleaver nearly as long as his "
            "own arm and rules the Sunken Warren by sheer unpleasantness."
        ),
        "taunts": [
            "Warboss Grubsnout roars loud enough to shake dirt from the tunnel timbers.",
            "Warboss Grubsnout hefts his ploughshare cleaver and sneers: 'Mine! All farm mine!'",
        ],
    },

    # --- Cursed Furrow / Blighted West Acre ---
    "blight_crow": {
        "key": "blight crow",
        "aliases": ["crow", "blight crow"],
        "species": "crow",
        "family": "blight",
        "level": 12,
        "hp": 92,
        "dmg": (7, 13),
        "xp": 4000,
        "loot_tier": 2,
        "desc": (
            "An oversized black crow with frost-rimmed pinions and pale, milk-white eyes. It "
            "dives without a sound."
        ),
        "taunts": [
            "The blight crow drops straight from the grey sky toward your face.",
            "The blight crow lets out a single flat croak like cracking ice.",
        ],
    },
    "straw_scarecrow": {
        "key": "straw-stuffed scarecrow",
        "aliases": ["scarecrow", "straw scarecrow", "straw-stuffed scarecrow"],
        "species": "scarecrow",
        "family": "blight",
        "level": 14,
        "hp": 155,
        "dmg": (11, 17),
        "xp": 6500,
        "loot_tier": 2,
        "desc": (
            "A lanky cross-pole scarecrow that stepped down from its post when the boundary "
            "stone fell. Rusted sickle blades jut from its burlap sleeves."
        ),
        "taunts": [
            "The straw-stuffed scarecrow lurches forward with a dry rustle of frozen husks.",
            "The straw-stuffed scarecrow swings a rusted sickle arm in a wide sweep.",
        ],
    },
    "ploughland_wight": {
        "key": "ploughland wight",
        "aliases": ["wight", "ploughland wight", "undead"],
        "species": "wight",
        "family": "blight",
        "level": 16,
        "hp": 235,
        "dmg": (14, 22),
        "xp": 9500,
        "loot_tier": 3,
        "desc": (
            "A frost-bitten figure in rotted yeoman wool, trailing grey soil and wielding a "
            "broken iron hoe. Its breath turns to pale needles in the air."
        ),
        "taunts": [
            "The ploughland wight drags its iron hoe across the frozen clods and lunges.",
            "A wave of cellar-cold air rolls off the ploughland wight.",
        ],
    },
    "hollow_reaper": {
        "key": "The Hollow Reaper",
        "aliases": ["reaper", "hollow reaper", "the hollow reaper", "wight"],
        "species": "wight",
        "family": "blight",
        "level": 18,
        "hp": 380,
        "dmg": (17, 26),
        "xp": 13500,
        "loot_tier": 3,
        "guaranteed_loot": True,
        "desc": (
            "A tall, gaunt harvest spirit stitched from frost, charred wheat stalks, and old "
            "boundary-iron. A gleaming long-handled scythe hangs effortlessly from its skeletal "
            "grip beside the toppled stone."
        ),
        "taunts": [
            "The Hollow Reaper sweeps its frost-rimed scythe in a whispering arc.",
            "Hoarfrost races across the furrows wherever The Hollow Reaper steps.",
        ],
    },
}


# ---------------------------------------------------------------------------
# Graph Builder Helpers
# ---------------------------------------------------------------------------

def _pick(pool: list[str], key: str, salt: int = 0) -> str:
    h = int(hashlib.md5(("%s:%d" % (key, salt)).encode("utf-8")).hexdigest()[:8], 16)
    return pool[h % len(pool)]


def _add_room(rooms: dict, key: str, title: str, desc: str, zone: str, mobs=None,
              safe: bool = False, enclosure: str = "open"):
    rooms[key] = {
        "key": key,
        "title": title,
        "desc": desc,
        "zone": zone,
        "exits": {},
        "mobs": list(mobs or []),
        "safe": bool(safe),
        "enclosure": enclosure,
    }


CARDINAL_ORDER = ("north", "east", "south", "west", "northeast", "southeast", "southwest", "northwest")

def _link(rooms: dict, a: str, d_ab: str, b: str, d_ba: str | None = None):
    if d_ba is None:
        d_ba = OPPOSITE[d_ab]
    if d_ab in rooms[a]["exits"] or d_ba in rooms[b]["exits"]:
        # Pick the first mutually free direction so exits never collide or orphan rooms
        for cand in CARDINAL_ORDER:
            opp = OPPOSITE[cand]
            if cand not in rooms[a]["exits"] and opp not in rooms[b]["exits"]:
                d_ab, d_ba = cand, opp
                break
        else:
            raise ValueError("No free direction between %s and %s" % (a, b))
    rooms[a]["exits"][d_ab] = b
    rooms[b]["exits"][d_ba] = a


# ---------------------------------------------------------------------------
# Zone 1: The Farmstead & Yards (~58 handcrafted rooms)
# ---------------------------------------------------------------------------

def _build_farmstead(rooms: dict):
    z = "farmstead"
    specs = [
        ("farm_gate", "Long Fields Gate",
         "Two squat stone gateposts mark the boundary between the Bandit Camp road to the northwest "
         "and the sprawling acreage of the Long Fields Farmland. A hand-painted plank nailed to the "
         "left post warns travellers to shut the gate behind them, keep an eye out for raiding "
         "goblins, and stay clear of the west acre after dusk.", [], True),
        ("farm_lane_1", "Rutted Cart Lane",
         "Deep wagon ruts score the clay track running southeast toward the farmstead roofs. "
         "Hawthorn hedges hem both sides, speckled with snagged tufts of sheep wool and loose "
         "chicken feathers.", ["scratching_hen"], False),
        ("farm_lane_2", "Milestone Bend",
         "The cart lane bends past a mossy stone milestone whose carvings have worn smooth. "
         "To the south stands the main farmyard; to the east a dirt track skirts the poultry coops; "
         "to the west a stone stile opens toward the livestock meadows.", ["farm_chicken"], False),
        ("farm_yard_center", "Bramwell Farmyard",
         "A broad circle of packed earth forms the working heart of the farmstead. The timber "
         "farmhouse rises on the west side with its porch steps, the Great Hay Barn looms to the "
         "east, a stone well sits in the middle, and the wide road to the Great Horse Pastures "
         "leads south.", [], True),
        ("farm_well", "Stone Well Courtyard",
         "A waist-high ring of mortared river stone surrounds a deep farm well. An oak windlass "
         "groans lightly in the breeze, and a mossy water trough overflows into a puddle prized "
         "by dusty hens.", ["scratching_hen"], False),

        # Farmhouse (IoM Gossamer Farm homage: house/out, backdoor/out, u/d)
        ("farm_porch", "Bramwell Farmhouse Porch",
         "Wide planks sag slightly beneath a shingled roof overhanging the front of the farmhouse. "
         "Muddy boots line the wall in strict size order, and a heavy oak door marked 'house' "
         "leads inside. From here you can survey the whole farmyard.", [], True),
        ("farm_parlour", "Farmhouse Parlour",
         "A low-beamed parlour smelling of beeswax, wool grease, and old woodsmoke. Quilts drape "
         "over two settle benches, a brass clock ticks slowly on the mantel, and a doorway opens "
         "north into the kitchen. The front door leads 'out' to the porch.", [], True),
        ("farm_kitchen", "Farmhouse Kitchen",
         "Heat rolls from a black iron range where a copper kettle simmers day and night. Strings "
         "of dried onions and smoked sausage hang from the rafters. A narrow stair climbs up to "
         "the attic, a trapdoor drops down to the cellar, and a latched 'backdoor' opens out to "
         "the kitchen yard.", [], True),
        ("farm_kitchen_yard", "Kitchen Herb Yard",
         "Raised beds of sage, thyme, and stubborn cabbages border a cobbled wash-yard behind the "
         "farmhouse. Washed milk pails dry upside down on fence posts. The 'backdoor' leads back "
         "into the kitchen.", ["farm_chicken"], False),
        ("farm_cellar", "Farmhouse Root Cellar",
         "Cool stone walls sweat faintly around slatted bins of potatoes, turnips, and waxed "
         "cheddar wheels. Something has chewed neat half-moon holes through the bottom of the "
         "barley sacks.", ["barn_rat", "barn_rat"], False),
        ("farm_attic", "Farmhouse Storage Attic",
         "Sloping eaves crowd stacked trunks, spare harness leather, and bundles of lavender hung "
         "to discourage moths. A gable window looks out across the western fields.", ["barn_rat"], False),

        # Great Hay Barn (IoM homage: stall/out, u/d, trapdoor down to Goblin Warren)
        ("farm_barn_yard", "Great Barn Apron",
         "Chaff and spilled oats carpet the cobbles outside the towering double doors of the Great "
         "Hay Barn. Wagon tongues lean against the siding, and sparrows bicker in the eaves.", ["belligerent_rooster"], False),
        ("farm_barn_floor", "Great Hay Barn Threshing Floor",
         "Timber rafters soar twelve meters overhead, dusted golden with hay motes. Flails, grain "
         "scoops, and bundled sheaves line the walls. A timber ladder climbs up to the hayloft, "
         "a narrow doorway opens into the tack room, and the back 'stall' stands half-ajar.", ["barn_rat"], False),
        ("farm_barn_stall", "Back Milking Stall",
         "Straw covers the flagstones of an old milking stall that smells of wet earth and goblin "
         "grease instead of cattle. Someone has chewed and pried open a jagged trapdoor in the "
         "floorboards leading straight down into darkness. The stall door leads 'out' to the barn floor.", ["goblin_chicken_thief"], False),
        ("farm_hayloft_w", "West Hayloft",
         "Bales of sweet meadow hay stack three deep beneath the western gable. A pulley beam "
         "juts through the loft hatch, and rats rustle boldly between the bales.", ["barn_rat", "barn_rat"], False),
        ("farm_hayloft_e", "East Hayloft",
         "Dusty shafts of sunlight slant through gaps in the barn siding onto mounds of loose "
         "clover hay. A discarded goblin knife lies wedged beside a chewed rope.", ["barn_rat"], False),
        ("farm_tack_room", "Barn Tack Room",
         "Bridles, leather collars, curry combs, and coils of hemp rope hang from iron pegs along "
         "the plank walls. The room smells sharply of neat's-foot oil and dry leather.", [], False),
        ("farm_milking_shed", "Milking Shed",
         "Three wooden stanchions stand empty along a sloped stone gutter. Scoured tin pails stack "
         "neatly beside a three-legged stool.", ["scratching_hen"], False),

        # Outbuildings & Windmill (3 vertical floors)
        ("farm_smokehouse", "Brick Smokehouse",
         "A squat domed brick shed reeking pleasantly of applewood smoke and cured bacon. Iron "
         "hooks dangle from an overhead wheel, most of them suspiciously bare since the raids began.", ["barn_rat"], False),
        ("farm_wheelwright", "Wheelwright's Shed",
         "Half-spoked ash wheels lean against a timber workbench littered with wood shavings and "
         "iron tire rims. A drawknife rests buried in a block of seasoned oak.", ["barn_rat"], False),
        ("farm_smithy_lean", "Farm Smithy Lean-To",
         "A cold stone forge sits beneath a corrugated timber roof, flanked by a stubby anvil and "
         "a barrel of rust-red quench water. Spare horseshoes hang in neat graduated rows.", [], False),
        ("farm_mill_path", "Windmill Rise",
         "A gravelled path climbs a low grassy knoll where the farm's stone windmill catches every "
         "gust off the coastal plains. Its canvas-rigged sails creak softly overhead.", ["belligerent_rooster"], False),
        ("farm_mill_base", "Old Windmill Grinding Floor",
         "Twin grey millstones sit idle inside a circular stone tower thick with white flour dust. "
         "Empty linen sacks hang from wooden chutes, and a steep stair spirals upward.", ["barn_rat"], False),
        ("farm_mill_mid", "Old Windmill Bin Floor",
         "Hoppers and timber grain bins crowd the middle story of the windmill. Gears of oiled "
         "applewood wait frozen above the central shaft.", ["barn_rat", "scratching_hen"], False),
        ("farm_mill_top", "Old Windmill Sail Gallery",
         "The wind whistles through narrow shutters at the top of the stone tower. Looking out, "
         "you can see the whole farmstead, the blighted west acre, the sprawling horse pastures "
         "to the south, and dark marshland gleaming far to the southeast.", ["blight_crow"], False),

        # Duck Pond & Farmstead Yards
        ("farm_pond_n", "Duck Pond North Bank",
         "Willows trail green tips into a muddy farm pond ringed with cattails. Feathers drift "
         "slowly across the brown water while geese patrol the bank like bad-tempered sentries.", ["barnyard_goose"], False),
        ("farm_pond_e", "Duck Pond Reed Bank",
         "Tall reeds hiss in the breeze along the eastern edge of the pond. Webbed tracks crisscross "
         "the soft mud down to a sunken rowboat.", ["hissing_gander"], False),
        ("farm_pond_s", "Duck Pond Stepping Stones",
         "Flat slate stepping stones lead across the shallow neck of the pond toward a grassy "
         "islet in the center. Geese watch your footing with open hostility.", ["barnyard_goose"], False),
        ("farm_pond_w", "Duck Pond Mud Flats",
         "Trampled mud slopes into the western shallows where pigs and ducks have argued over "
         "drainage rights for decades.", ["barnyard_goose"], False),
        ("farm_duck_island", "Grassy Duck Islet",
         "A small tussock island in the middle of the farm pond, matted with down feathers and "
         "broken reeds. A weathered wooden nesting box sits half-hidden under a willow root.", ["hissing_gander"], False),

        # Connecting Yard Lanes & Gates
        ("farm_south_road_1", "Pasture Approach Road",
         "Broad wagon tracks run south from the central farmyard between whitewashed rail fences. "
         "The smell of sweet hay and warm horsehide drifts up on the southerly breeze.", ["farm_chicken"], False),
        ("farm_south_road_2", "Hay-Wain Turnaround",
         "A wide gravelled turnout where hay wagons swing around before hauling feed down into "
         "the pastures. Loose clover spills from a parked cart.", ["belligerent_rooster"], False),
        ("farm_horse_gate", "Great Horse Barn Gate",
         "Heavy timber gateposts stand open before the vast sweep of the Great Horse Pastures to "
         "the south. Beyond the rails, dozens of paddocks stretch toward Millstone Creek and the "
         "distant horizon, dotted with grazing horses and wooden feed troughs.", [], True),
        ("farm_coop_gate", "Poultry Yard Gate",
         "A wire-strung wooden wicket opens east into the clucking chaos of the poultry yards "
         "and grain silos. Feathers drift across the latch.", ["scratching_hen"], False),
        ("farm_sheep_gate", "West Meadow Stile",
         "A dry-stone stile steps over the western farmstead wall into the rolling livestock "
         "pastures. Snagged tufts of white merino wool cling to the top rail.", ["woolly_ewe"], False),
        ("farm_pig_lane", "Slop Cart Lane",
         "A mud-rutted alley skirts the south side of the kitchen yard toward the pigsties and "
         "orchard hollows. The aroma is honest and unforgettable.", ["mud_caked_sow"], False),
        ("farm_orchard_gate", "Cider Orchard Gate",
         "Mossy stone posts frame a sagging wooden gate leading southwest into gnarled apple "
         "trees and grazing paddocks.", ["stubborn_billy_goat"], False),
        ("farm_ditch_lane", "East Drainage Lane",
         "A grassy track follows a stone-lined drainage ditch east of the Great Hay Barn toward "
         "the lower poultry fields and granaries.", ["barn_rat"], False),
        ("farm_grain_pad", "Threshing Pad",
         "A circular floor of beaten clay where autumn oats are winnowed in the wind. Pigeons "
         "and hens fight over every stray kernel.", ["farm_chicken", "belligerent_rooster"], False),
        ("farm_woodpile", "Farmstead Woodyard",
         "Cordwood stacks two meters high surround a scarred oak chopping block. A split-handled "
         "maul leans against the nearest stack.", ["barn_rat"], False),
        ("farm_cistern", "Rainwater Cistern",
         "Slate gutters from the barn roof channel rainwater into a covered brick cistern. "
         "Moss carpets the shaded mortar.", ["scratching_hen"], False),
        ("farm_cart_shed", "Open Cart Shed",
         "Three timber bays shelter a hay wain, a dung cart, and a rusted iron harrow. Swallows "
         "dart in and out of mud nests tucked under the ridge beam.", ["barn_rat"], False),
    ]
    for key, title, desc, mobs, safe in specs:
        encl = "confined" if key in ("farm_cellar", "farm_attic", "farm_smokehouse") else "open"
        _add_room(rooms, key, title, desc, z, mobs=mobs, safe=safe, enclosure=encl)

    links = [
        ("farm_gate", "southeast", "farm_lane_1"),
        ("farm_lane_1", "southeast", "farm_lane_2"),
        ("farm_lane_2", "south", "farm_well"),
        ("farm_well", "south", "farm_yard_center"),
        ("farm_lane_2", "east", "farm_coop_gate"),
        ("farm_lane_2", "west", "farm_sheep_gate"),
        ("farm_yard_center", "west", "farm_porch"),
        ("farm_yard_center", "east", "farm_barn_yard"),
        ("farm_yard_center", "south", "farm_south_road_1"),
        ("farm_well", "west", "farm_woodpile"),
        ("farm_well", "east", "farm_grain_pad"),
        ("farm_porch", "house", "farm_parlour", "out"),
        ("farm_parlour", "north", "farm_kitchen"),
        ("farm_kitchen", "backdoor", "farm_kitchen_yard", "out"),
        ("farm_kitchen", "down", "farm_cellar", "up"),
        ("farm_kitchen", "up", "farm_attic", "down"),
        ("farm_kitchen_yard", "north", "farm_woodpile"),
        ("farm_kitchen_yard", "south", "farm_pig_lane"),
        ("farm_kitchen_yard", "west", "farm_smokehouse"),
        ("farm_barn_yard", "east", "farm_barn_floor"),
        ("farm_barn_yard", "north", "farm_grain_pad"),
        ("farm_barn_yard", "south", "farm_cart_shed"),
        ("farm_barn_floor", "stall", "farm_barn_stall", "out"),
        ("farm_barn_floor", "up", "farm_hayloft_w", "down"),
        ("farm_hayloft_w", "east", "farm_hayloft_e"),
        ("farm_barn_floor", "north", "farm_tack_room"),
        ("farm_barn_floor", "south", "farm_milking_shed"),
        ("farm_barn_floor", "east", "farm_cistern"),
        ("farm_cistern", "east", "farm_ditch_lane"),
        ("farm_cart_shed", "east", "farm_wheelwright"),
        ("farm_wheelwright", "east", "farm_smithy_lean"),
        ("farm_smithy_lean", "south", "farm_pond_n"),
        ("farm_pond_n", "east", "farm_pond_e"),
        ("farm_pond_n", "west", "farm_pond_w"),
        ("farm_pond_e", "southwest", "farm_pond_s"),
        ("farm_pond_w", "southeast", "farm_pond_s"),
        ("farm_pond_s", "in", "farm_duck_island", "out"),
        ("farm_pond_w", "west", "farm_south_road_2"),
        ("farm_south_road_1", "south", "farm_south_road_2"),
        ("farm_south_road_1", "west", "farm_pig_lane"),
        ("farm_south_road_2", "south", "farm_horse_gate"),
        ("farm_pig_lane", "west", "farm_orchard_gate"),
        ("farm_grain_pad", "northeast", "farm_mill_path"),
        ("farm_mill_path", "in", "farm_mill_base", "out"),
        ("farm_mill_base", "up", "farm_mill_mid", "down"),
        ("farm_mill_mid", "up", "farm_mill_top", "down"),
        ("farm_mill_path", "southeast", "farm_coop_gate"),
    ]
    for item in links:
        if len(item) == 3:
            _link(rooms, item[0], item[1], item[2])
        else:
            _link(rooms, item[0], item[1], item[2], item[3])


# ---------------------------------------------------------------------------
# Zone 2: Poultry & Barnyard Fields (~80 rooms, non-grid winding lanes & loops)
# ---------------------------------------------------------------------------

def _build_poultry(rooms: dict):
    z = "poultry"
    titles = [
        "Clucking Coop Row", "Feather-Strewn Run", "Oat Silo Yard", "Goose Reed Marsh",
        "Barnyard Feed Alley", "Nettle Hedgerow", "Timber Nesting Shed", "Muddy Drainage Run",
        "Chaff-Blown Track", "Rooster Perch Lane", "Granary Loading Ramp", "Duckweed Ditch",
        "Woven Hurdle Pen", "Scratch-Dirt Clearing", "Straw-Bale Corner", "Gander's Meadow",
    ]
    descs = [
        "Low chicken coops of tarred pine line a dusty lane carpeted in cracked corn and white feathers. Hens scatter indignantly at every footstep.",
        "Wire hurdles and split-rail pens divide this stretch of barnyard into crooked runs. Feed pans clatter whenever a bird decides to fight its reflection.",
        "Tall timber grain silos cast long shadows across spilled oats and barley husks. Fat barn rats dart between the foundation stones.",
        "Shallow drainage ditches seep into a boggy reed-bed claimed entirely by farm geese. Webbed footprints pit every meter of mud.",
        "Packed clay winds past stacked straw bales and overturned watering troughs. The air rings with crowing roosters and indignant honks.",
        "A tangle of bramble and hawthorn borders the eastern yard, sheltering dust-bathing hens and the occasional bold goblin scout.",
        "Weathered nesting boxes sag along a timber fence where feathers cling to every nail head. Grain dust hangs gold in the slanting light.",
        "Rusted tin feeders and wooden water channels flank a narrow barnyard path that loops back toward the silos and duck pond.",
    ]
    mob_pools = [
        ["scratching_hen", "farm_chicken"],
        ["farm_chicken", "belligerent_rooster"],
        ["belligerent_rooster"],
        ["barnyard_goose"],
        ["hissing_gander"],
        ["barn_rat", "scratching_hen"],
        ["farm_chicken", "barnyard_goose"],
        ["goblin_chicken_thief"],
    ]

    # Build 4 curved, interlocking rings / branches totaling 80 rooms
    # Ring A (north coop lanes): p_a00..p_a23 (24 rooms)
    # Ring B (granary & silo loop): p_b00..p_b21 (22 rooms)
    # Ring C (goose marsh & east ditch): p_c00..p_c21 (22 rooms)
    # Set-pieces & dead-end corners: 12 rooms
    def mk(rk, idx, mob_idx=None, title=None, desc=None):
        t = title or _pick(titles, rk, 1)
        d = desc or _pick(descs, rk, 2)
        m = mob_pools[mob_idx if mob_idx is not None else (idx % len(mob_pools))]
        _add_room(rooms, rk, t, d, z, mobs=m)

    for i in range(24):
        mk("p_a%02d" % i, i, i % 6)
    for i in range(22):
        mk("p_b%02d" % i, i + 24, (i + 2) % 7)
    for i in range(22):
        mk("p_c%02d" % i, i + 46, (i + 3) % 8)

    # 12 named set-pieces / corners
    specials = [
        ("poultry_rooster_ring", "The Rooster's Dust Ring",
         "A sunken circle of fine grey dust ringed by upturned wheelbarrows. The farm's fiercest "
         "roosters treat this hollow as a dueling ground.", ["belligerent_rooster", "belligerent_rooster"]),
        ("poultry_old_silo", "Collapsed Oat Silo",
         "One side of this round timber silo has burst outward, pouring a miniature dune of oats "
         "across the yard. Rats and hens feast side by side in tense truce.", ["barn_rat", "barn_rat", "farm_chicken"]),
        ("poultry_gander_pool", "The Gander's Reed Pool",
         "A dark, willow-shaded pool at the far edge of the goose marsh. Half a dozen shredded "
         "goblin caps float among the reeds.", ["hissing_gander", "barnyard_goose"]),
        ("poultry_east_ditch", "East Ditch Culvert",
         "A mossy brick drainage culvert yawns beneath the eastern bank, its iron grate pried "
         "clean off its hinges. Small muddy bootprints lead straight down into the Sunken Goblin Warren.", ["goblin_chicken_thief"]),
        ("poultry_egg_shed", "Abandoned Egg-Sorting Shed",
         "Wicker baskets and splintered wooden crates clutter a lean-to shed smelling of straw and "
         "broken shells. Something has raided every nest box.", ["goblin_chicken_thief", "barn_rat"]),
        ("poultry_feed_mill", "Hand-Crank Feed Mill",
         "A cast-iron corn crusher sits bolted to a heavy oak stump, surrounded by burlap bags "
         "gnawed open at the corners.", ["barn_rat", "belligerent_rooster"]),
        ("poultry_hedgerow_nook", "Bramble Roost Nook",
         "A sheltered dead-end alcove carved into the thick eastern hawthorn hedge, littered with "
         "molted tail feathers and a rusted lantern.", ["belligerent_rooster"]),
        ("poultry_granary_loft", "Granary Loft",
         "Rough planks span the upper beams of the main poultry granary, stacked with bulging "
         "sacks of winter wheat.", ["barn_rat", "barn_rat"]),
        ("poultry_goose_bridge", "Plank Footbridge",
         "Two slick oak planks span a knee-deep drainage run choked with duckweed. Geese hiss "
         "from both banks.", ["barnyard_goose"]),
        ("poultry_feather_pit", "Plucking Hollow",
         "A wind-sheltered dip ankle-deep in old down feathers behind the sorting sheds.", ["farm_chicken", "scratching_hen"]),
        ("poultry_watch_stump", "The Hollow Oak Stump",
         "A lightning-split oak stump broad enough to seat three people overlooks the entire "
         "eastern poultry yard.", ["belligerent_rooster"]),
        ("poultry_south_stile", "Poultry-to-Pasture Stile",
         "A low wooden stile crosses the southern poultry fence, dropping down toward the "
         "northeastern corner of the Great Horse Pastures.", ["barnyard_goose"]),
    ]
    for rk, t, d, m in specials:
        _add_room(rooms, rk, t, d, z, mobs=m)

    # Wire Ring A (irregular loop)
    dirs_a = ["east", "east", "northeast", "east", "southeast", "south",
              "east", "south", "southwest", "south", "west", "west",
              "southwest", "west", "northwest", "west", "west", "north",
              "northwest", "north", "northeast", "north", "east", "north"]
    for i in range(23):
        _link(rooms, "p_a%02d" % i, dirs_a[i], "p_a%02d" % (i + 1))
    _link(rooms, "p_a23", "west", "p_a00")

    # Wire Ring B (granary loop)
    dirs_b = ["east", "southeast", "east", "south", "southeast", "south",
              "southwest", "west", "south", "west", "west", "northwest",
              "west", "north", "northwest", "north", "northeast", "north",
              "east", "northeast", "east", "south"]
    for i in range(21):
        _link(rooms, "p_b%02d" % i, dirs_b[i], "p_b%02d" % (i + 1))
    _link(rooms, "p_b21", "west", "p_b00")

    # Wire Ring C (goose marsh & east ditch loop)
    dirs_c = ["south", "southeast", "south", "east", "southeast", "south",
              "southwest", "west", "west", "northwest", "west", "south",
              "southwest", "west", "northwest", "north", "north", "northeast",
              "north", "east", "northeast", "north"]
    for i in range(21):
        _link(rooms, "p_c%02d" % i, dirs_c[i], "p_c%02d" % (i + 1))
    _link(rooms, "p_c21", "south", "p_c00")

    # Cross-links between rings and Farmstead
    _link(rooms, "farm_coop_gate", "east", "p_a00")
    _link(rooms, "farm_ditch_lane", "east", "p_b00")
    _link(rooms, "farm_pond_e", "east", "p_c15")
    _link(rooms, "p_a06", "south", "p_b03")
    _link(rooms, "p_a12", "south", "p_b10")
    _link(rooms, "p_b07", "south", "p_c00")
    _link(rooms, "p_b14", "south", "p_c18")

    # Wire specials onto rings
    _link(rooms, "p_a03", "north", "poultry_rooster_ring")
    _link(rooms, "p_a09", "east", "poultry_hedgerow_nook")
    _link(rooms, "p_a16", "north", "poultry_watch_stump")
    _link(rooms, "p_b04", "east", "poultry_old_silo")
    _link(rooms, "p_b09", "up", "poultry_granary_loft", "down")
    _link(rooms, "p_b12", "south", "poultry_feed_mill")
    _link(rooms, "p_b17", "west", "poultry_feather_pit")
    _link(rooms, "p_c03", "east", "poultry_egg_shed")
    _link(rooms, "p_c05", "east", "poultry_east_ditch")
    _link(rooms, "p_c08", "south", "poultry_gander_pool")
    _link(rooms, "p_c11", "south", "poultry_goose_bridge")
    _link(rooms, "poultry_goose_bridge", "south", "poultry_south_stile")


# ---------------------------------------------------------------------------
# Zone 3: Livestock Pastures & Orchards (~85 rooms)
# ---------------------------------------------------------------------------

def _build_livestock(rooms: dict):
    z = "livestock"
    titles = [
        "Stone-Walled Sheep Meadow", "Clover Slope", "Muddy Pig Hollow", "Goat Crag Rise",
        "Gnarled Apple Orchard", "Sheep-Dip Run", "Bramble Pasture Lane", "Mossy Stile Crossing",
        "Trough-Side Clearing", "Cider Press Track", "Willow Brook Bank", "Thistle Knoll",
        "Wool-Snagged Fence Line", "Oak-Shaded Paddock", "Bull-Ring Meadow", "Hawthorn Hollow",
    ]
    descs = [
        "Low dry-stone walls divide lush clover pastures where sheep graze with stubborn disregard for anyone passing through. Tufts of wool flutter from the brambles.",
        "The ground dips into a cool, churned hollow of dark mud and trampled roots. Broad pig tracks lead toward a cedar trough half-buried in mire.",
        "Outcrops of grey limestone break through the turf, giving bearded billy goats high ground from which to glare down at trespassers.",
        "Old apple trees bend under lichen-crusted boughs, dropping bruised windfalls into the long grass. Wasps hum lazily over sweet fermented cider mash.",
        "A shallow farm brook chuckles over flat pebbles between willow roots. Hoofprints pack both banks into slick shelves of clay.",
        "Rolling grassland climbs toward a wind-scoured ridge lined with hawthorn hedges. Across the wall to the west, the air turns strangely cold.",
        "Heavy oak fence posts reinforced with iron wire enclose a wide bull meadow. Deep scrapes in the turf mark where hooves have dug in.",
    ]
    mob_pools = [
        ["woolly_ewe"],
        ["woolly_ewe", "bellwether_ram"],
        ["stubborn_billy_goat"],
        ["mud_caked_sow"],
        ["tusker_farm_hog"],
        ["bellwether_ram"],
        ["prized_highland_bull"],
        ["woolly_ewe", "stubborn_billy_goat"],
    ]

    # 3 interlocking zones: Sheep Meadows (l_s00..l_s25), Pig & Goat Hollows (l_p00..l_p24),
    # Cider Orchard & Bull Range (l_o00..l_o21) + 12 set-pieces = 85 rooms
    def mk(rk, idx, mob_idx=None):
        _add_room(rooms, rk, _pick(titles, rk, 3), _pick(descs, rk, 4), z,
                  mobs=mob_pools[mob_idx if mob_idx is not None else (idx % len(mob_pools))])

    for i in range(26):
        mk("l_s%02d" % i, i, i % 3)
    for i in range(25):
        mk("l_p%02d" % i, i + 26, 2 + (i % 4))
    for i in range(22):
        mk("l_o%02d" % i, i + 51, 3 + (i % 5))

    specials = [
        ("live_shearing_shed", "Open-Sided Shearing Shed",
         "A timber pavilion with oiled plank floors, rusted hand shears hanging from rafters, "
         "and burlap wool sacks piled neatly against the lee wall.", ["bellwether_ram"]),
        ("live_sheep_dip", "Stone Sheep-Dip Trough",
         "A sunken channel of mortared stone filled with cloudy rainwater and floating bits of "
         "fleece. Narrow timber chutes funnel flocks in one end and out the other.", ["woolly_ewe", "woolly_ewe"]),
        ("live_cider_press", "Old Cider Press House",
         "A massive oak screw-press dominates this open-walled stone house, sticky with last "
         "autumn's apple pomace. Barrels wait along the shaded wall.", ["stubborn_billy_goat"]),
        ("live_boar_wallow", "The Great Mud Wallow",
         "A wide clay depression churned to thick soup by generations of heavy hogs. Rotted "
         "oak troughs lie half-swallowed in the mire.", ["tusker_farm_hog", "mud_caked_sow"]),
        ("live_goat_crag", "Billy Goat Tor",
         "A three-meter shelf of weathered limestone crowned with hardy grass and chewed gorse. "
         "Every goat on the farm considers this summit sacred.", ["stubborn_billy_goat", "stubborn_billy_goat"]),
        ("live_bull_ring", "The Highland Bull Meadow",
         "Triple-railed oak fencing encircles a broad, trampled pasture where the farm's prized "
         "highland bulls roam unchallenged.", ["prized_highland_bull"]),
        ("live_brook_ford", "Willow Brook Ford",
         "Clear water rushes ankle-deep over smooth cobbles between mossy banks. Mint grows "
         "wild among the stones.", ["woolly_ewe"]),
        ("live_frost_stile", "Frost-Rimed West Stile",
         "A stone stile straddles the western boundary wall. On the farm side the clover is "
         "green; one step west, rime frost coats every blade of grass in silence.", ["blight_crow"]),
        ("live_orchard_cellar", "Orchard Cider Vault",
         "A turf-roofed stone dugout tucked into the orchard slope, cool and dark, stacked with "
         "hooped cider casks.", ["barn_rat", "goblin_chicken_thief"]),
        ("live_salt_trough", "Weathered Salt Trough",
         "A hollowed elm log filled with rain-pitted blocks of grey rock salt, licked smooth by "
         "sheep and goats.", ["bellwether_ram"]),
        ("live_south_gate", "South Livestock Gate",
         "A heavy iron-hinged gate opens south from the cider orchard toward the northwestern "
         "paddocks of the Great Horse Pastures.", ["prized_highland_bull"]),
        ("live_shepherd_hut", "Wheeled Shepherd's Hut",
         "A tiny plank hut mounted on cast-iron wheels, containing a narrow bunk, a tin stove, "
         "and a tally slate tracking missing sheep.", ["goblin_chicken_thief"]),
    ]
    for rk, t, d, m in specials:
        encl = "confined" if rk in ("live_orchard_cellar", "live_shepherd_hut") else "open"
        _add_room(rooms, rk, t, d, z, mobs=m, enclosure=encl)

    dirs_s = ["west", "west", "southwest", "west", "south", "southwest",
              "south", "southeast", "south", "east", "southeast", "east",
              "east", "northeast", "east", "north", "northeast", "north",
              "northwest", "north", "west", "northwest", "west", "south", "west"]
    for i in range(25):
        _link(rooms, "l_s%02d" % i, dirs_s[i], "l_s%02d" % (i + 1))
    _link(rooms, "l_s25", "north", "l_s00")

    dirs_p = ["west", "southwest", "south", "west", "south", "southeast",
              "south", "east", "southeast", "east", "northeast", "east",
              "north", "east", "north", "northwest", "west", "north",
              "west", "southwest", "west", "north", "northeast", "east"]
    for i in range(24):
        _link(rooms, "l_p%02d" % i, dirs_p[i], "l_p%02d" % (i + 1))
    _link(rooms, "l_p24", "south", "l_p00")

    dirs_o = ["southwest", "south", "west", "south", "southeast", "south",
              "east", "southeast", "east", "east", "northeast", "north",
              "east", "north", "northwest", "north", "west", "northwest",
              "west", "west", "southwest"]
    for i in range(21):
        _link(rooms, "l_o%02d" % i, dirs_o[i], "l_o%02d" % (i + 1))
    _link(rooms, "l_o21", "north", "l_o00")

    # Connect to Farmstead & cross-link
    _link(rooms, "farm_sheep_gate", "west", "l_s00")
    _link(rooms, "farm_orchard_gate", "west", "l_o00")
    _link(rooms, "l_s08", "south", "l_p00")
    _link(rooms, "l_s15", "south", "l_p12")
    _link(rooms, "l_p06", "south", "l_o05")
    _link(rooms, "l_p11", "south", "l_o13")

    # Wire specials
    _link(rooms, "l_s02", "north", "live_shearing_shed")
    _link(rooms, "l_s06", "west", "live_sheep_dip")
    _link(rooms, "l_s19", "north", "live_salt_trough")
    _link(rooms, "l_s22", "north", "live_shepherd_hut")
    _link(rooms, "l_p03", "west", "live_goat_crag")
    _link(rooms, "l_p08", "south", "live_boar_wallow")
    _link(rooms, "l_p16", "north", "live_brook_ford")
    _link(rooms, "l_p20", "west", "live_frost_stile")
    _link(rooms, "l_o02", "west", "live_cider_press")
    _link(rooms, "l_o04", "down", "live_orchard_cellar", "up")
    _link(rooms, "l_o08", "east", "live_bull_ring")
    _link(rooms, "l_o06", "south", "live_south_gate")


# ---------------------------------------------------------------------------
# Zone 4: The Sunken Goblin Warren (~55 rooms, under Hay Barn to East Ditch)
# ---------------------------------------------------------------------------

def _build_warren(rooms: dict):
    z = "warren"
    titles = [
        "Timber-Propped Goblin Tunnel", "Chicken-Bone Corridor", "Damp Clay Crawlway",
        "Stolen-Pail Guardpost", "Soot-Blackened Alcove", "Root-Tangled Passage",
        "Goblin Skirmish Gallery", "Seeping Drainage Gallery", "Rough-Hewn Crossroads",
        "Smoky Torch Tunnel",
    ]
    descs = [
        "Crude pine props brace a low clay tunnel dug straight beneath the farmland. gnawed chicken bones and bent iron nails crunch underfoot.",
        "Tallow-dipped rush torches hiss in rusted sconces, casting greasy light over chalked goblin tally marks and stolen farm tools.",
        "Water seeps down tangled tree roots hanging from the earthen ceiling. Somewhere deeper in the warren, goblins bang iron pots in raucous argument.",
        "The tunnel widens around a fire pit ringed with cracked bricks. Sacks of purloined oats and chewed leather bridles lean against the clay walls.",
        "Sharp gravel and splinters of broken fence rail litter this cramped passage. Lookouts have carved arrow-slits into the timber partition.",
    ]
    mob_pools = [
        ["goblin_chicken_thief"],
        ["goblin_pitchfork_raider"],
        ["goblin_hex_slinger"],
        ["goblin_iron_pot_bruiser"],
        ["goblin_chicken_thief", "goblin_pitchfork_raider"],
    ]

    # 45 winding tunnel rooms (w_00..w_44) + 10 handcrafted set-pieces = 55 rooms
    for i in range(45):
        rk = "w_%02d" % i
        _add_room(rooms, rk, _pick(titles, rk, 5), _pick(descs, rk, 6), z,
                  mobs=mob_pools[i % len(mob_pools)], enclosure="tight")

    specials = [
        ("warren_entry", "Chewed Trapdoor Landing",
         "A rickety ladder of wired fence rails drops from the Great Hay Barn's back stall into "
         "a damp earthen landing. Snagged merino wool and tiny muddy bootprints trail deeper "
         "into the Sunken Goblin Warren.", ["goblin_chicken_thief"]),
        ("warren_livestock_pen", "Stolen Livestock Pen",
         "Hurriedly lashed hurdles fence off a broad clay chamber smelling strongly of wet wool "
         "and cabbage. Iron stakes hold stolen farm beasts waiting for the goblin stewpot.", ["goblin_pitchfork_raider"]),
        ("warren_larder", "The Chicken-Feather Larder",
         "Dozens of plucked carcasses, smoked hams, and raided egg baskets hang from ceiling "
         "hooks. The stench of tallow and garlic is thick enough to slice.", ["goblin_chicken_thief", "goblin_chicken_thief"]),
        ("warren_mushroom_sump", "Glowing Mushroom Sump",
         "Black seepage pools across a sunken chamber where fist-sized pale fungi sprout along "
         "rotted beams. Hex-slingers harvest spores here in clay bowls.", ["goblin_hex_slinger"]),
        ("warren_smithy", "Goblin Kettle-Smithy",
         "A smoky charcoal pit bellows beneath an overturned wagon hub used as an anvil. "
         "Half-beaten soup kettles and sharpened pitchforks litter the dirt floor.", ["goblin_iron_pot_bruiser"]),
        ("warren_barracks_n", "North Warren Barracks",
         "Straw-stuffed feed sacks serve as pallets along both walls of a noisy bunk cave. "
         "Dice carved from knucklebones scatter across an overturned crate.", ["goblin_pitchfork_raider", "goblin_chicken_thief"]),
        ("warren_barracks_s", "South Warren Barracks",
         "Hammocks knotted from stolen plough-lines crisscross this humid cavern. Iron pots "
         "clatter against wooden spears.", ["goblin_iron_pot_bruiser", "goblin_hex_slinger"]),
        ("warren_trophy_nook", "Weathercock Trophy Nook",
         "A dead-end shrine piled with shiny junk looted from the farmstead: brass bells, "
         "silver spoons, wagon reflectors, and half a dozen tin lanterns.", ["goblin_hex_slinger"]),
        ("warren_boss_hall", "Grubsnout's Snatch-Hall",
         "The largest chamber in the warren, braced by stolen barn rafters and lit by four "
         "blazing lard braziers. A throne cobbled together from broken cider barrels and a "
         "cast-iron ploughshare dominates the far wall.", ["warboss_grubsnout", "goblin_iron_pot_bruiser"]),
        ("warren_culvert_exit", "East Culvert Climb",
         "Daylight filters down through a mossy brick drainage shaft choked with nettles. "
         "Climbing up exits into the eastern poultry ditch.", ["goblin_chicken_thief"]),
    ]
    for rk, t, d, m in specials:
        _add_room(rooms, rk, t, d, z, mobs=m, enclosure="tight")

    # Build a rich multi-loop dungeon graph from warren_entry to warren_boss_hall and warren_culvert_exit
    _link(rooms, "farm_barn_stall", "down", "warren_entry", "up")
    _link(rooms, "warren_entry", "east", "w_00")
    # Main spine loop 0..19
    sp_dirs = ["east", "southeast", "east", "south", "east", "northeast", "east",
               "south", "southeast", "south", "west", "south", "west", "northwest",
               "west", "north", "west", "southwest", "west"]
    for i in range(19):
        _link(rooms, "w_%02d" % i, sp_dirs[i], "w_%02d" % (i + 1))
    _link(rooms, "w_19", "north", "w_00")

    # Deep warren loop 20..34
    dp_dirs = ["south", "east", "southeast", "south", "east", "south", "southwest",
               "west", "west", "northwest", "west", "north", "northeast", "north"]
    for i in range(14):
        _link(rooms, "w_%02d" % (20 + i), dp_dirs[i], "w_%02d" % (21 + i))
    _link(rooms, "w_34", "east", "w_20")

    # East culvert branch 35..44
    ec_dirs = ["east", "east", "northeast", "east", "southeast", "east", "north", "northeast", "east"]
    for i in range(9):
        _link(rooms, "w_%02d" % (35 + i), ec_dirs[i], "w_%02d" % (36 + i))

    # Connect loops and set-pieces
    _link(rooms, "w_03", "south", "warren_livestock_pen")
    _link(rooms, "warren_livestock_pen", "east", "w_20")
    _link(rooms, "w_06", "north", "warren_larder")
    _link(rooms, "w_10", "south", "w_24")
    _link(rooms, "w_14", "south", "warren_mushroom_sump")
    _link(rooms, "warren_mushroom_sump", "east", "w_30")
    _link(rooms, "w_22", "north", "warren_barracks_n")
    _link(rooms, "w_26", "south", "warren_barracks_s")
    _link(rooms, "w_28", "south", "warren_smithy")
    _link(rooms, "warren_smithy", "east", "warren_boss_hall")
    _link(rooms, "w_32", "west", "warren_trophy_nook")
    _link(rooms, "w_08", "east", "w_35")
    _link(rooms, "w_44", "east", "warren_culvert_exit")
    _link(rooms, "warren_culvert_exit", "up", "poultry_east_ditch", "down")


# ---------------------------------------------------------------------------
# Zone 5: The Cursed Furrow / Blighted West Acre (~45 rooms)
# ---------------------------------------------------------------------------

def _build_cursed(rooms: dict):
    z = "cursed"
    titles = [
        "Frost-Rimed Furrow", "Crow-Haunted Corn Shocks", "Blackened Fallow Ridge",
        "Silent Plough Track", "Ash-Caked Ditch", "Blighted Wheat Row",
        "Frozen Clod Hollow", "Rusted Harrow Verge",
    ]
    descs = [
        "Hard white frost coats every turned clod of earth even when the sun stands high. Not a single cricket sings in the withered stalks.",
        "Tied shocks of blackened corn stand like hunched sentinels in the mist. Pale-eyed crows watch silently from the cross-poles.",
        "Deep plough furrows freeze into ridges sharp as broken slate. A cold wind smells of iron, wet ash, and turned grave dirt.",
        "Dead wheat rattles dryly against your shins. Footprints in the hoarfrost appear beside yours, then stop abruptly.",
    ]
    mob_pools = [
        ["blight_crow"],
        ["straw_scarecrow"],
        ["ploughland_wight"],
        ["blight_crow", "straw_scarecrow"],
        ["ploughland_wight"],
    ]

    # 38 winding cursed-acre rooms (c_00..c_37) + 7 set-pieces = 45 rooms
    for i in range(38):
        rk = "c_%02d" % i
        _add_room(rooms, rk, _pick(titles, rk, 7), _pick(descs, rk, 8), z,
                  mobs=mob_pools[i % len(mob_pools)])

    specials = [
        ("cursed_entry", "The Frost Line",
         "Just west of the stone stile, green clover gives way in a ruler-straight edge to "
         "silver hoarfrost. Your breath plumes white as you step onto the blighted acre.", ["blight_crow"]),
        ("cursed_dry_well", "The Dry Field Well",
         "A collapsed ring of fieldstones surrounds a bone-dry shaft choked with dead crow "
         "feathers. Cold air rises steadily from the dark.", ["ploughland_wight"]),
        ("cursed_scarecrow_cross", "Scarecrow Crossroads",
         "Four crooked ash-wood posts stand at the meeting of the blighted lanes. Three of them "
         "are empty, their rope bindings chewed cleanly through.", ["straw_scarecrow", "straw_scarecrow"]),
        ("cursed_sunken_cairn", "Sunken Yeoman Cairn",
         "A moss-choked pile of boundary stones half-swallowed by frozen turf. Someone has "
         "scratched a ward-mark into the capstone, now cracked down the middle.", ["ploughland_wight"]),
        ("cursed_charred_barn", "Ruins of the West Hay-Shed",
         "Charred oak beams lean over a frost-glazed stone foundation where a field shed burned "
         "thirty winters back.", ["straw_scarecrow", "blight_crow"]),
        ("cursed_iron_plough", "The Abandoned Iron Plough",
         "A heavy double-share plough stands frozen upright mid-furrow, its team traces cut "
         "clean as if whoever drove it ran without looking back.", ["ploughland_wight"]),
        ("cursed_boundary_stone", "The Toppled Boundary Stone",
         "At the bleak heart of the western acre lies a two-meter granite obelisk carved with "
         "old harvest runes, knocked flat on its side in a ring of black frost. Cold radiates "
         "from the broken socket like an open cellar door.", ["hollow_reaper"]),
    ]
    for rk, t, d, m in specials:
        _add_room(rooms, rk, t, d, z, mobs=m)

    _link(rooms, "live_frost_stile", "west", "cursed_entry")
    _link(rooms, "cursed_entry", "west", "c_00")

    # Outer loop c_00..c_23
    c_dirs = ["west", "northwest", "west", "southwest", "west", "south",
              "southwest", "south", "southeast", "south", "east", "southeast",
              "east", "east", "northeast", "north", "northeast", "north",
              "northwest", "north", "west", "northwest", "west"]
    for i in range(23):
        _link(rooms, "c_%02d" % i, c_dirs[i], "c_%02d" % (i + 1))
    _link(rooms, "c_23", "south", "c_00")

    # Inner loop c_24..c_37
    ci_dirs = ["west", "south", "southwest", "south", "east", "southeast",
               "east", "north", "northeast", "north", "west", "northwest", "west"]
    for i in range(13):
        _link(rooms, "c_%02d" % (24 + i), ci_dirs[i], "c_%02d" % (25 + i))
    _link(rooms, "c_37", "south", "c_24")

    # Cross-links & set-pieces
    _link(rooms, "c_03", "south", "c_24")
    _link(rooms, "c_11", "north", "c_29")
    _link(rooms, "c_17", "west", "c_33")
    _link(rooms, "c_05", "west", "cursed_dry_well")
    _link(rooms, "c_08", "south", "cursed_charred_barn")
    _link(rooms, "c_14", "south", "cursed_iron_plough")
    _link(rooms, "c_26", "west", "cursed_scarecrow_cross")
    _link(rooms, "cursed_scarecrow_cross", "south", "cursed_boundary_stone")
    _link(rooms, "c_31", "north", "cursed_sunken_cairn")


# ---------------------------------------------------------------------------
# Zone 6: The Great Horse Pastures (~1,540 rooms across a 42x40 irregular field)
# ---------------------------------------------------------------------------

PASTURE_W = 42
PASTURE_H = 40

PADDOCK_NAMES = {
    "north_clover": "North Clover Paddock",
    "windmill_flats": "Windmill Flats",
    "creekside": "Creekside Meadow",
    "oat_bottoms": "Oat-Trough Bottoms",
    "iron_range": "Iron-Shod Range",
    "south_dike": "South Dike Paddock",
}

PADDOCK_DESCS = {
    "north_clover": [
        "Thick red clover blankets this fenced paddock, trampled around a timber feed trough brimming with rolled oats. Split-rail fences gleam silver-grey in the breeze.",
        "Hoofprints score the rich turf beside a low hay rack and a mossy water butt. Pasture horses lift their heads briefly from their feed to size you up.",
        "Sweet meadow grass sways knee-high between scattered hawthorn bushes. Spilled grain coats the packed earth beside a scarred wooden trough.",
        "Whitewashed fence posts mark the northern run of the pastures, smelling of warm horsehide, crushed clover, and dry oat chaff.",
    ],
    "windmill_flats": [
        "Open, wind-combed pasture stretches beneath the turning shadow of the old pasture windmill. Heavy feed boxes sit staked into the clay.",
        "Short springy grass covers this breezy flat, crisscrossed by beaten horse trails leading toward water troughs and salt blocks.",
        "Dandelions and wild timothy tuft the fence corners around a cedar oat crib. The steady creak of windmill sails carries on the wind.",
        "Wide grazing ground rolls gently southward, pitted with iron-shod hoofprints around a splintered hay crib.",
    ],
    "creekside": [
        "Lush willow-shaded grass borders the winding banks of Millstone Creek. Clear water murmurs over gravel while horses crop sweet sedge.",
        "Damp black loam holds deep hoofprints along the creekside meadow. Reed warblers chatter in the rushes beside a sunken drinking trough.",
        "Cool air rises off Millstone Creek, keeping the pasture clover bright green. Flat river stones peek through the turf along the bank.",
        "Weeping willows dip their branches over a muddy bend where pasture horses gather to drink and chew spilled oats.",
    ],
    "oat_bottoms": [
        "Rich bottomland turf surrounds long wooden feed troughs bolted to oak sleepers. The air smells strongly of sweet hay, bruised oats, and damp earth.",
        "Low ground holds pockets of mud around sturdy timber hay racks. Heavy draught horses stand flank-deep in lush pasture grass.",
        "Wagon ruts from the morning feed-cart cut across the clover, leaving golden ribbons of spilled grain along the track.",
        "Broad bottomland meadows stretch between split-rail divisions, dotted with salt licks and battered wooden cribs.",
    ],
    "iron_range": [
        "Tough, flint-strewn turf marks the eastern range where the farm's fiercest iron-shod stallions graze. Fence rails here are doubled and bolted with iron.",
        "Sparks occasionally flash where heavy iron shoes strike pasture flint. Battered oak feed troughs bear deep chew marks along every rim.",
        "Wind sweeps off the eastern rise across tall, coarse meadow grass. Stallions patrol their troughs with flattened ears and quick heels.",
        "Stout oak posts and scarred cross-rails enclose this rugged eastern paddock, where the largest horses on the farm hold court.",
    ],
    "south_dike": [
        "A raised turf dike skirts the southern edge of the horse pastures, holding back the damp reeds and mist creeping up from the far southeast.",
        "Coarse coastal grass and sweet clover mingle along the southern pasture verge. Wooden feed troughs stand on raised gravel pads above the damp.",
        "Tall reeds rustle beyond the southern drainage ditch, contrasting with the warm, oat-scented grazing ground inside the fences.",
        "The southern paddock slopes gently toward the marsh-edge sluices, dotted with sturdy water troughs and weathered rail gates.",
    ],
}

LANDMARK_COORDS = {
    (20, 7): (
        "pasture_windmill",
        "The Old Pasture Windmill",
        "A stout timber-framed pump windmill clanks steadily in the center of the northern flats, "
        "drawing clear cold water into a ring of six stone troughs. Horses crowd the lee side "
        "for shade and spilled oats.",
        ["dappled_gelding"],
        False,
    ),
    (3, 18): (
        "pasture_salt_lick",
        "The Salt-Lick Hollow",
        "A tucked-away corner of the western pastures ringed by old hawthorn trees and giant "
        "rain-carved blocks of pink rock salt. A glossy stallion guards the hollow jealously.",
        ["iron_shod_stallion"],
        False,
    ),
    (20, 19): (
        "pasture_hay_barn",
        "The Timber Hay Barn",
        "An open-gabled feed barn stands at the crossroads of the Great Horse Pastures, stacked "
        "to the rafters with dry timothy bales and sacks of rolled oats. A sheltered bench and "
        "a clean rainwater butt make this a quiet spot to catch your breath.",
        [],
        True,
    ),
    (9, 31): (
        "pasture_pond",
        "The Sunken Drinking Pond",
        "A wide, spring-fed watering hole lined with trampled gravel and ringed by weeping "
        "alders. Dragonflies skim the dark surface while ploughhorses drink elbow-deep.",
        ["chestnut_ploughhorse"],
        False,
    ),
    (35, 21): (
        "pasture_iron_corral",
        "The Iron-Shod Corral",
        "Double-thick oak rails bound with iron bands enclose a scarred dirt ring deep in the "
        "eastern pastures. Broken bridle straps hang from the gatepost, and heavy hoofprints "
        "the size of soup plates circle the central oat trough.",
        ["old_thunderhoof"],
        False,
    ),
    (18, 36): (
        "pasture_ruined_forge",
        "The Farrier's Ruined Forge",
        "Half-collapsed fieldstone walls shelter a mossy outdoor shoeing forge at the southern "
        "corner of the pastures. Rusted rasps, tongs, and a cracked iron anvil sit half-buried "
        "in clover.",
        ["iron_shod_stallion"],
        False,
    ),
}


def _in_pasture(x: int, y: int) -> bool:
    """Irregular perimeter across 42x40 yielding ~1,540 rooms (NOT a sterile square)."""
    if not (0 <= x < PASTURE_W and 0 <= y < PASTURE_H):
        return False
    # Carve irregular corners & curves
    if x + y < 6:  # NW rocky rise
        return False
    if (PASTURE_W - 1 - x) + y < 5:  # NE ditch bend
        return False
    if x + (PASTURE_H - 1 - y) < 6:  # SW bramble bluff
        return False
    if (PASTURE_W - 1 - x) + (PASTURE_H - 1 - y) < 4:  # SE marsh curve (leaves room for sluice edge)
        return False
    # Irregular west indentation (rocky outcrop)
    if x <= 1 and 8 <= y <= 14:
        return False
    if x == 0 and 24 <= y <= 29:
        return False
    # Irregular east bend
    if x >= PASTURE_W - 2 and 12 <= y <= 16:
        return False
    if x == PASTURE_W - 1 and 26 <= y <= 31:
        return False
    # Small scenic pond cutout next to the Sunken Drinking Pond
    if (x, y) in ((8, 31), (8, 32), (10, 32)):
        return False
    # Small rocky knoll cutout inside the eastern range
    if (x, y) in ((31, 14), (32, 14), (31, 15)):
        return False
    return True


def _creek_x(y: int) -> int:
    """Winding north-south course of Millstone Creek across the pastures."""
    # Curves gently from x=27 near the top to x=25 mid, swinging to x=30 south
    offsets = [0, 0, -1, -1, -1, -2, -2, -2, -2, -1,
               -1, -1, 0, 0, 1, 1, 2, 2, 2, 2,
               1, 1, 0, 0, -1, -1, 0, 0, 1, 1,
               2, 2, 3, 3, 3, 4, 4, 4, 5, 5]
    return 27 + offsets[y % len(offsets)]


def _paddock_id(x: int, y: int) -> str:
    cx = _creek_x(y)
    if abs(x - cx) <= 1:
        return "creekside"
    if y < 13:
        return "north_clover" if x < 20 else "windmill_flats"
    if y < 27:
        return "oat_bottoms" if x < cx else "iron_range"
    return "south_dike"


def _horse_for_coord(x: int, y: int) -> str:
    """Pick a pasture horse species deterministically by paddock difficulty."""
    p = _paddock_id(x, y)
    h = (x * 37 + y * 17) % 100
    if p in ("north_clover", "windmill_flats"):
        if h < 45:
            return "grazing_mare"
        if h < 80:
            return "dappled_gelding"
        return "chestnut_ploughhorse"
    if p in ("creekside", "oat_bottoms"):
        if h < 20:
            return "grazing_mare"
        if h < 55:
            return "dappled_gelding"
        if h < 85:
            return "chestnut_ploughhorse"
        return "iron_shod_stallion"
    # iron_range and south_dike: tougher horses
    if h < 20:
        return "dappled_gelding"
    if h < 55:
        return "chestnut_ploughhorse"
    return "iron_shod_stallion"


def _build_pastures(rooms: dict):
    z = "pastures"
    valid = set()
    for y in range(PASTURE_H):
        for x in range(PASTURE_W):
            if _in_pasture(x, y):
                valid.add((x, y))

    # Ensure all landmark coordinates are present
    for coord in LANDMARK_COORDS:
        valid.add(coord)

    # Map coordinates to room keys
    coord_key = {}
    for (x, y) in sorted(valid):
        if (x, y) in LANDMARK_COORDS:
            rk, title, desc, mobs, safe = LANDMARK_COORDS[(x, y)]
            coord_key[(x, y)] = rk
            _add_room(rooms, rk, title, desc, z, mobs=mobs, safe=safe)
        else:
            rk = "hp_%02d_%02d" % (x, y)
            coord_key[(x, y)] = rk
            pid = _paddock_id(x, y)
            cx = _creek_x(y)
            if x == cx:
                if y in (6, 13, 19, 25, 31, 36):
                    title = "Millstone Creek Stone Ford"
                    desc = (
                        "Flat stepping slabs carry the pasture lane across ankle-deep Millstone "
                        "Creek. Clear water swirls around a grazing horse drinking at the verge."
                    )
                elif y in (10, 28):
                    title = "Millstone Creek Timber Bridge"
                    desc = (
                        "Stout oak planks span Millstone Creek with rail-guards scarred by wagon "
                        "hubs. Horses pause along the bank to chew willow shoots and spilled oats."
                    )
                else:
                    title = "Millstone Creek Bank"
                    desc = _pick(PADDOCK_DESCS["creekside"], rk, 9)
            else:
                title = PADDOCK_NAMES[pid]
                desc = _pick(PADDOCK_DESCS[pid], rk, 10)
            _add_room(rooms, rk, title, desc, z, mobs=[_horse_for_coord(x, y)])

    # Add far-southeast edge room for the separate party swamp worker!
    _add_room(
        rooms,
        SE_SWAMP_EDGE_KEY,
        "Marsh-Edge Sluice Gate",
        "A timber drainage sluice marks the far southeast corner of the Long Fields Farmland. "
        "Behind you to the northwest stretch the Great Horse Pastures; ahead to the southeast, "
        "a sunken plank causeway disappears into reeds, dark peat water, and drifting marsh mist.",
        z,
        mobs=["iron_shod_stallion"],
        safe=False,
    )

    creek_cross_ys = {6, 10, 13, 19, 25, 28, 31, 36}
    h_gate_xs = {6, 13, 20, 27, 34}
    v_gate_ys = {3, 7, 11}

    for (x, y) in sorted(valid):
        rk = coord_key[(x, y)]
        if (x + 1, y) in valid:
            blocked = False
            if x == 19 and y < 13 and y not in v_gate_ys:
                blocked = True
            if x == _creek_x(y) and y not in creek_cross_ys:
                blocked = True
            if (x, y) == (2, 18):
                blocked = True
            if (x, y) in ((17, 36), (18, 36)):
                blocked = True
            if not blocked:
                _link(rooms, rk, "east", coord_key[(x + 1, y)])

        if (x, y + 1) in valid:
            blocked = False
            if y in (12, 26) and x not in h_gate_xs:
                blocked = True
            if (x, y) in ((3, 17), (3, 18)):
                blocked = True
            if (x, y) == (18, 36):
                blocked = True
            if not blocked:
                _link(rooms, rk, "south", coord_key[(x, y + 1)])

    _link(rooms, "farm_horse_gate", "south", coord_key[(20, 0)])
    _link(rooms, "live_south_gate", "south", coord_key[(10, 0)])
    _link(rooms, "poultry_south_stile", "south", coord_key[(33, 0)])

    se_anchor = max(valid, key=lambda c: (c[0] + c[1], c[0], c[1]))
    _link(rooms, coord_key[se_anchor], "southeast", SE_SWAMP_EDGE_KEY)


def build_farmland_graph() -> dict:
    """Build and return the complete deterministic room dict for The Long Fields Farmland."""
    rooms: dict = {}
    _build_farmstead(rooms)
    _build_poultry(rooms)
    _build_livestock(rooms)
    _build_warren(rooms)
    _build_cursed(rooms)
    _build_pastures(rooms)
    return rooms


# ---------------------------------------------------------------------------
# Unique pasture and yard descriptions (world audit, 31 Dec 2026)
# ---------------------------------------------------------------------------
# The generator above draws every repeated room from a pool of 4 to 8 texts, so
# about 1,780 farmland rooms shared a description with another room. The pass
# below keeps the base text and adds one deterministic, room-specific sentence
# built from the room's own exits and a zone detail, so every farmland room
# reads differently. No em or en dashes, metric only.

_UA_DETAIL = {
    "pastures": [
        "A rusted horseshoe hangs from a fence post, nailed there by someone who believed in luck.",
        "Thistle heads nod along the rail, gone to seed and silver.",
        "A salt block sits in a hollowed stump, licked into a smooth bowl.",
        "Crows pick through the dung for beetles and complain about the competition.",
        "A broken halter rope lies coiled in the grass where a horse won an argument.",
        "Clover grows thickest where the feed cart stops, and the bees know it.",
        "An old water butt leans against the fence, green with rain and patience.",
        "Skylarks go up from the grass and come down somewhere else entirely.",
        "A gate chain clinks in the wind, unlocked, as usual.",
        "Dock leaves crowd the fence line, which is fortunate for anyone kicked.",
        "The grass here has been grazed short in neat crescents.",
        "A scarecrow in a borrowed coat watches the paddock with no authority at all.",
        "Hoofprints fill slowly with rainwater and reflect a grey sky.",
        "A coil of baling twine hangs on a post, saved for a day that never comes.",
        "Buttercups spread in a bright patch that the horses politely avoid.",
        "An overturned bucket serves as a seat for whoever mended this fence last.",
        "Molehills rise in a crooked line across the turf.",
        "A weathered sign warns riders about stallions, and the stallions ignore it.",
        "Dandelion clocks drift across the paddock whenever the wind remembers them.",
        "A lichen-covered boulder sits in the grass, older than the farm and less impressed.",
        "Swallows skim low over the pasture, hunting flies above the horses' backs.",
        "The fence rails are chewed pale at horse-head height.",
        "A hay net hangs empty from a post, swinging slightly.",
        "Nettles fill the ditch corner where nobody swings a scythe.",
    ],
    "poultry": [
        "A hen sits in a feed pan and dares anyone to move her.",
        "Feathers drift along the fence like slow snow.",
        "A cracked egg lies in the dust, and something small got away with it.",
        "The rooster on the gatepost watches the yard like a tax collector.",
        "Grain spills from a split sack and disappears one beak at a time.",
        "A goose stands guard over nothing in particular and resents visitors anyway.",
        "Broken eggshells crunch underfoot beside a tipped water dish.",
        "Chicks scatter under a coop whenever a shadow crosses the yard.",
        "A broom leans by the fence, losing its argument with the straw.",
        "Dust hangs where hens have been bathing and arguing about it.",
    ],
    "livestock": [
        "A sheep stares through the fence with the calm of an animal that owes nothing.",
        "Wool tufts cling to the barbed wire like small grey flags.",
        "A pig has rooted a trench along the wall and looks proud of it.",
        "Goat droppings scatter across the stones like spilled shot.",
        "Apple windfalls rot sweetly in the grass, and the wasps have opinions.",
        "A salt lick on a post has been worn into a saddle shape.",
        "The gate latch is tied shut with twine, which fools nobody with horns.",
        "A lamb bleats somewhere nearby and is answered by something less innocent.",
        "Muddy hoofprints circle a trough and stop where the water ran out.",
        "A shepherd's crook leans forgotten against a dry-stone wall.",
    ],
    "warren": [
        "Goblin chalk marks count something on the wall, badly.",
        "A stolen cooking pot lies dented beside the tunnel wall.",
        "Roots dangle from the ceiling and drip cold water down the neck.",
        "Small bones crunch underfoot, picked clean and left without ceremony.",
        "A guttering stub of candle sits in a niche, recently blown out.",
        "Scratch marks score the clay where something dug in a hurry.",
        "The smell of burnt fat and wet fur hangs in the still air.",
        "A crude snare of wire and twine waits at ankle height.",
    ],
    "cursed": [
        "Frost feathers across a broken sickle left standing in the soil.",
        "A crow lands on a fence post, looks at you, and decides to stay.",
        "The mist lies low over the furrows and does not move with the wind.",
        "Dead stalks lean all one way, as if listening.",
        "A child's wooden toy lies half buried in the ash, untouched by rot.",
        "The soil is cold through boot leather.",
        "Hoarfrost outlines footprints that are not yours.",
        "A rusted bell hangs from a post and makes no sound at all.",
    ],
    "farmstead": [
        "A bucket stands by the wall, half full of rain.",
        "Boot scrapes mark the threshold where farmhands pause to complain.",
        "A lantern hook sits empty beside the door.",
    ],
}

_UA_DIR_ORDER = ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest", "up", "down", "in", "out")


def _ua_hash(text: str, salt: int = 0) -> int:
    return int(hashlib.md5(("ua:%s:%d" % (text, salt)).encode("utf-8")).hexdigest()[:8], 16)


def _ua_join(items):
    items = list(items)
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def _ua_sentence(key: str, spec: dict, rooms: dict) -> str:
    zone = spec.get("zone", "pastures")
    pool = _UA_DETAIL.get(zone) or _UA_DETAIL["pastures"]
    detail = pool[_ua_hash(key, 1) % len(pool)]
    exits = spec.get("exits") or {}
    by_title = collections_od()
    for d in list(_UA_DIR_ORDER) + [d for d in exits if d not in _UA_DIR_ORDER]:
        dst = exits.get(d)
        if dst and dst in rooms:
            by_title.setdefault(rooms[dst]["title"], []).append(d)
    parts = []
    for title, dirs in by_title.items():
        if len(dirs) == 1:
            parts.append("%s to %s" % (dirs[0], title))
        elif len(dirs) == 2:
            parts.append("%s and %s to %s" % (dirs[0], dirs[1], title))
        else:
            parts.append("%s to %s" % (_ua_join(dirs), title))
    if parts:
        lead = ("The way leads ", "From here the path runs ", "Tracks lead ", "The ground opens ")[_ua_hash(key, 2) % 4]
        ways = lead + _ua_join(parts) + "."
    else:
        ways = ""
    if _ua_hash(key, 3) % 2 and ways:
        return ways + " " + detail
    return (detail + " " + ways).strip()


def collections_od():
    from collections import OrderedDict

    return OrderedDict()


_UA_FALLBACK = [
    "A crooked fence post leans here, split by lightning years ago.",
    "Someone has stacked flat stones into a cairn no taller than a boot.",
    "A horseshoe is wedged in the fork of the nearest post.",
    "Rain has worn a shallow channel across the ground here.",
    "An old cartwheel lies half sunk in the earth, moss on its rim.",
    "Wild mint grows in a patch beside the path and smells sharp when trodden.",
    "A weathered milestone stump marks nothing anyone remembers.",
    "Bramble has swallowed a broken gate and kept it.",
    "A rusted bucket hangs from a nail, catching rain for the birds.",
    "Lichen maps pale continents across the nearest stone.",
    "A coil of old rope hangs stiff with age on a post.",
    "Thistles stand guard over a patch of bare earth.",
]


def _ua_fallback(key: str, spec: dict) -> str:
    base = _UA_FALLBACK[_ua_hash(key, 7) % len(_UA_FALLBACK)]
    m = re.match(r"hp_(\d+)_(\d+)$", key)
    if m:
        x, y = int(m.group(1)), int(m.group(2))
        cx = _creek_x(y)
        if x < cx:
            where = "west of Millstone Creek"
        elif x > cx:
            where = "east of Millstone Creek"
        else:
            where = "beside Millstone Creek"
        band = "toward the northern fences" if y < 13 else ("in the middle pastures" if y < 27 else "toward the southern dike")
        near = _ua_nearest_landmark(x, y)
        side = where.split()[0]
        side_txt = "on the bank of Millstone Creek" if side == "beside" else "%s of Millstone Creek" % side
        return "%s %s, %s, %s. Here %s." % (base, near, side_txt, band, _ua_stride(x, y))
    return base


def _ua_nearest_landmark(x: int, y: int) -> str:
    best = None
    for (lx, ly), spec in LANDMARK_COORDS.items():
        dist = abs(lx - x) + abs(ly - y)
        if best is None or dist < best[0]:
            best = (dist, lx, ly, spec[1])
    dist, lx, ly, title = best
    dx, dy = lx - x, ly - y
    ns = "north" if dy < 0 else ("south" if dy > 0 else "")
    ew = "east" if dx > 0 else ("west" if dx < 0 else "")
    direction = (ns + ew) or "here"
    if dist == 0:
        return "This is %s" % title
    if dist <= 2:
        pace = "A short walk"
    elif dist <= 5:
        pace = "A few minutes' walk"
    elif dist <= 10:
        pace = "A fair walk"
    else:
        pace = "A long walk"
    return "%s %s lies %s" % (pace, direction, title)


def _ua_stride(x: int, y: int) -> str:
    # deterministic small variation so two rooms in the same band still differ
    opts = (
        "the ground slopes gently here",
        "the turf is springy underfoot",
        "the fence line runs straight and true",
        "the wind has combed the grass flat",
        "the air smells of hay and horse",
        "the light falls open across the field",
        "the rails are grey with weather",
    )
    return opts[(x * 7 + y * 3) % len(opts)]


def uniquify_farmland_descs(rooms: dict) -> int:
    """Append a room-specific sentence to every farmland room whose description
    is shared with another room. Returns the number of rooms changed."""
    from collections import Counter

    counts = Counter(spec["desc"] for spec in rooms.values())
    changed = 0
    for key, spec in rooms.items():
        if counts[spec["desc"]] > 1:
            spec["desc"] = spec["desc"].rstrip() + " " + _ua_sentence(key, spec, rooms)
            changed += 1
    # second pass: if exit-based sentences still collide, add the room key ordinal
    counts = Counter(spec["desc"] for spec in rooms.values())
    for key, spec in sorted(rooms.items()):
        if counts[spec["desc"]] > 1:
            spec["desc"] += " " + _ua_fallback(key, spec)
    return changed


_ua_original_build_farmland_graph = build_farmland_graph


def build_farmland_graph() -> dict:  # noqa: F811
    rooms = _ua_original_build_farmland_graph()
    uniquify_farmland_descs(rooms)
    return rooms
