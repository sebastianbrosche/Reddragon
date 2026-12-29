"""
Mill Creek (Gnosis newbie area 18), expanded map.

Isolated data module. Exports AREA (same schema as EXTRA_NEWBIE_AREAS entries)
and MOBS (same schema as EXTRA_NEWBIE_MOBS). Not wired in yet.
Original rooms mc_bridge, mc_bank, mc_wheel, mc_pond and original mobs
water_vole, creek_crayfish, river_otter, snap_turtle are preserved.
Quest NPC: Grumpy Miller at mc_bridge. Quest rooms mc_bank and mc_wheel kept.
"""

AREA = {
    "id": "mill_creek",
    "name": "Mill Creek",
    "short": "Mill Creek",
    "aliases": ["mill", "creek", "mill creek", "18"],
    "level_band": "1-2",
    "blurb": "Mossy waterwheel, millraces, stone bridges, weir pools, otters, turtles.",
    "entry": "mc_bridge",
    "rooms": [
        {
            "id": "mc_bridge",
            "title": "Plank Footbridge",
            "desc": (
                "Clear creek water chuckles under wet cedar planks beside a "
                "return portal (|wportal|n). The path continues south along the "
                "bank, and stepping stones lead west across a side channel."
            ),
            "exits": {"north": "mc_bank", "east": "mc_wheel", "south": "mc_path", "west": "mc_stones"},
            "mobs": ["water_vole"],
        },
        {
            "id": "mc_bank",
            "title": "Pebble Shallows",
            "desc": (
                "Smooth stones glint under 30 cm of rushing creek where blue "
                "crayfish scuttle into willow roots. The shallows widen north "
                "toward a gravel bar."
            ),
            "exits": {"south": "mc_bridge", "east": "mc_pond", "north": "mc_gravel", "west": "mc_willow"},
            "mobs": ["creek_crayfish", "water_vole"],
        },
        {
            "id": "mc_wheel",
            "title": "Jammed Millwheel",
            "desc": (
                "A 4 m mossy paddlewheel groans against a wedged driftwood log "
                "while an iron release lever sits rusted on the wall. The mill "
                "house door stands open to the east."
            ),
            "exits": {"west": "mc_bridge", "north": "mc_pond", "east": "mc_millhouse", "south": "mc_tailrace"},
            "mobs": ["river_otter"],
        },
        {
            "id": "mc_pond",
            "title": "Millpond Eddy",
            "desc": (
                "Deep green water swirls behind the stone weir, patrolled by "
                "otters and bad-tempered snapping turtles. Spray drifts over "
                "the weir crest to the north."
            ),
            "exits": {"west": "mc_bank", "south": "mc_wheel", "north": "mc_weir", "east": "mc_sluice"},
            "mobs": ["snap_turtle", "creek_crayfish"],
        },
        {
            "id": "mc_weir",
            "title": "Stone Weir Crest",
            "desc": (
                "A broad stone weir holds back the millpond, and water slides "
                "over its lip in a smooth green sheet. The crest is slick, and "
                "crossing it requires care and a certain lack of imagination."
            ),
            "exits": {"south": "mc_pond", "west": "mc_gravel", "east": "mc_headrace", "north": "mc_upper"},
            "mobs": ["river_otter", "creek_minnow"],
        },
        {
            "id": "mc_gravel",
            "title": "Gravel Bar",
            "desc": (
                "A long bar of pale gravel splits the creek above the shallows. "
                "Kingfishers dive from the overhanging alder, and small fish "
                "flash in the riffles."
            ),
            "exits": {"south": "mc_bank", "east": "mc_weir", "north": "mc_alder"},
            "mobs": ["kingfisher", "creek_minnow"],
        },
        {
            "id": "mc_alder",
            "title": "Alder Shade",
            "desc": (
                "Old alders lean over the creek, their roots gripping the bank "
                "like knotted fingers. The shade is cool and green, and voles "
                "have dug burrows all along the waterline."
            ),
            "exits": {"south": "mc_gravel", "east": "mc_upper", "west": "mc_heron"},
            "mobs": ["water_vole", "water_vole"],
        },
        {
            "id": "mc_upper",
            "title": "Upper Creek Reach",
            "desc": (
                "The creek runs wide and slow above the weir, reflecting the "
                "alders on its banks. Dragonflies skim the surface, and a "
                "sunken log offers turtles a place to bask."
            ),
            "exits": {"south": "mc_weir", "west": "mc_alder", "east": "mc_ford"},
            "mobs": ["snap_turtle", "dragonfly"],
        },
        {
            "id": "mc_ford",
            "title": "Old Cattle Ford",
            "desc": (
                "Flat stones make a ford across the upper creek, worn smooth "
                "by generations of cattle. The water is knee deep and cold "
                "enough to make anyone reconsider the crossing."
            ),
            "exits": {"west": "mc_upper", "south": "mc_headrace"},
            "mobs": ["creek_crayfish", "river_otter"],
        },
        {
            "id": "mc_headrace",
            "title": "Mill Headrace",
            "desc": (
                "A stone-lined channel carries water from above the weir toward "
                "the mill. The current runs fast and straight, and moss grows "
                "thick on the channel walls."
            ),
            "exits": {"west": "mc_weir", "north": "mc_ford", "south": "mc_sluice"},
            "mobs": ["creek_minnow", "dragonfly"],
        },
        {
            "id": "mc_sluice",
            "title": "Headrace Sluice",
            "desc": (
                "An iron sluice gate regulates the headrace, its wheel stiff "
                "with rust. Water roars beneath it, and spray beads on every "
                "surface like cold sweat."
            ),
            "exits": {"west": "mc_pond", "north": "mc_headrace", "south": "mc_millrace"},
            "mobs": ["river_otter"],
        },
        {
            "id": "mc_millrace",
            "title": "Rushing Millrace",
            "desc": (
                "The millrace narrows between high stone walls and gathers "
                "speed toward the wheel. A narrow ledge runs along the wall, "
                "wet and treacherous underfoot."
            ),
            "exits": {"north": "mc_sluice", "south": "mc_millhouse"},
            "mobs": ["creek_crayfish", "water_snake"],
        },
        {
            "id": "mc_millhouse",
            "title": "Flour-Dusty Mill House",
            "desc": (
                "Great millstones sit silent in the middle of the room, dusted "
                "with old flour. Sacks are stacked against the wall, and a "
                "ladder climbs to the grain loft overhead."
            ),
            "exits": {"west": "mc_wheel", "north": "mc_millrace", "up": "mc_loft", "down": "mc_gears"},
            "mobs": ["creek_mill_rat", "creek_mill_rat"],
        },
        {
            "id": "mc_loft",
            "title": "Mill Grain Loft",
            "desc": (
                "The loft is stacked with sacks of barley, some split open and "
                "spilling grain across the boards. Rats have grown fat here, "
                "and pigeons have grown bold."
            ),
            "exits": {"down": "mc_millhouse"},
            "mobs": ["creek_mill_rat", "mill_pigeon", "mill_pigeon"],
        },
        {
            "id": "mc_gears",
            "title": "Mill Gear Pit",
            "desc": (
                "Below the mill floor, huge wooden gears wait in the dark, "
                "their teeth furred with moss. The pit smells of damp oak and "
                "old grease, and something slithers between the spokes."
            ),
            "exits": {"up": "mc_millhouse"},
            "mobs": ["water_snake", "creek_mill_rat"],
        },
        {
            "id": "mc_tailrace",
            "title": "Mill Tailrace",
            "desc": (
                "Water pours out below the wheel into a foaming channel that "
                "rejoins the creek. Foam gathers in the corners, and otters "
                "slide down the current for sport."
            ),
            "exits": {"north": "mc_wheel", "south": "mc_eel", "east": "mc_sack"},
            "mobs": ["river_otter", "creek_eel"],
        },
        {
            "id": "mc_sack",
            "title": "Sack Loading Dock",
            "desc": (
                "A wooden dock beside the tailrace where flour sacks were "
                "loaded onto barges. The mooring rings are rusted, and a "
                "rotted barge lies half sunk in the mud."
            ),
            "exits": {"west": "mc_tailrace"},
            "mobs": ["creek_mill_rat", "snap_turtle"],
        },
        {
            "id": "mc_eel",
            "title": "Eel Weir Baskets",
            "desc": (
                "Wicker eel baskets are staked across the lower channel, most "
                "of them torn. Eels still lurk in the shadows beneath, fat and "
                "unhurried."
            ),
            "exits": {"north": "mc_tailrace", "west": "mc_path"},
            "mobs": ["creek_eel", "creek_eel"],
        },
        {
            "id": "mc_path",
            "title": "Willow Bank Path",
            "desc": (
                "A muddy path follows the south bank beneath trailing willows. "
                "Frog spawn clings to the reeds, and dragonflies hover over "
                "the slow water."
            ),
            "exits": {"north": "mc_bridge", "east": "mc_eel", "south": "mc_marsh", "west": "mc_reeds"},
            "mobs": ["dragonfly", "creek_frog"],
        },
        {
            "id": "mc_marsh",
            "title": "Marshy Backwater",
            "desc": (
                "The creek spills into a marshy backwater of reeds and mud. "
                "Frogs croak from every tussock, and the mud sucks at boots "
                "with quiet enthusiasm."
            ),
            "exits": {"north": "mc_path", "west": "mc_heronhide"},
            "mobs": ["creek_frog", "creek_frog", "water_snake"],
        },
        {
            "id": "mc_heronhide",
            "title": "Heron Reed Bed",
            "desc": (
                "Tall reeds hide a shallow pool where herons stand motionless "
                "on one leg, waiting for fish. They watch visitors with the "
                "cold patience of unpaid creditors."
            ),
            "exits": {"east": "mc_marsh"},
            "mobs": ["grey_heron", "creek_frog"],
        },
        {
            "id": "mc_reeds",
            "title": "Reed-Lined Channel",
            "desc": (
                "A narrow side channel winds west through dense reeds. Voles "
                "swim across it with tiny wakes, and the reeds whisper in the "
                "breeze like gossiping neighbors."
            ),
            "exits": {"east": "mc_path", "north": "mc_stones"},
            "mobs": ["water_vole", "creek_crayfish"],
        },
        {
            "id": "mc_stones",
            "title": "Creek Stepping Stones",
            "desc": (
                "A line of broad stepping stones crosses the side channel, "
                "each one slick with algae. Crayfish hide in the gaps between "
                "them, claws raised at passing feet."
            ),
            "exits": {"east": "mc_bridge", "south": "mc_reeds", "west": "mc_pool"},
            "mobs": ["creek_crayfish", "creek_frog"],
        },
        {
            "id": "mc_pool",
            "title": "Deep Weir Pool",
            "desc": (
                "A deep pool lies below a small natural weir, its water dark "
                "and turning slowly. Trout rise to sip insects from the "
                "surface, and otters watch them with interest."
            ),
            "exits": {"east": "mc_stones", "north": "mc_stonebridge"},
            "mobs": ["river_otter", "snap_turtle"],
        },
        {
            "id": "mc_stonebridge",
            "title": "Old Stone Bridge",
            "desc": (
                "A single arch of grey stone spans the creek, its parapets "
                "furred with moss. Carts once crossed here, and the ruts in "
                "the stones still show their passing."
            ),
            "exits": {"south": "mc_pool", "north": "mc_willow"},
            "mobs": ["kingfisher"],
        },
        {
            "id": "mc_willow",
            "title": "Willow Hollow",
            "desc": (
                "A hollow beneath a huge old willow, its hanging branches "
                "forming a green curtain. The ground is soft with fallen "
                "leaves, and otter tracks lead down to the water."
            ),
            "exits": {"east": "mc_bank", "south": "mc_stonebridge"},
            "mobs": ["river_otter", "water_vole"],
        },
        {
            "id": "mc_heron",
            "title": "Kingfisher Bank",
            "desc": (
                "A steep clay bank rises above the upper creek, pocked with "
                "nest holes. Kingfishers flash blue and orange as they dart "
                "in and out, shrill and busy."
            ),
            "exits": {"east": "mc_alder"},
            "mobs": ["kingfisher", "kingfisher"],
        },
    ],
}

MOBS = {
    "water_vole": {
        "key": "water vole",
        "short": "water vole",
        "aliases": ["vole", "water"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "nibbles", "weight_kg": 0.4,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A damp 20 cm riverbank vole defending a reed burrow.",
    },
    "creek_crayfish": {
        "key": "creek crayfish",
        "short": "creek crayfish",
        "aliases": ["crayfish", "crawdad"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "pinches", "weight_kg": 0.7,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A blue-shelled 18 cm crayfish backing away with twin pincers raised.",
    },
    "river_otter": {
        "key": "river otter",
        "short": "river otter",
        "aliases": ["otter", "river"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "nips", "weight_kg": 7.2,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A sleek 85 cm brown otter juggling a smooth creek pebble.",
    },
    "snap_turtle": {
        "key": "snapping turtle",
        "short": "snapping turtle",
        "aliases": ["turtle", "snapper"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "snaps at", "weight_kg": 6.5,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A moss-backed 40 cm turtle with a beak built for removing fingers.",
    },
    "creek_minnow": {
        "key": "creek minnow shoal",
        "short": "creek minnow shoal",
        "aliases": ["minnow", "shoal", "fish"],
        "level": 1, "hp": 16, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "nips", "weight_kg": 0.4,
        "sentient": False, "anatomy": "aquatic",
        "desc": "A glittering shoal of 8 cm minnows that nibble anything dangling.",
    },
    "kingfisher": {
        "key": "creek kingfisher",
        "short": "creek kingfisher",
        "aliases": ["kingfisher", "bird"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "dives at", "weight_kg": 0.2,
        "sentient": False, "anatomy": "avian",
        "desc": "A brilliant blue and orange 17 cm bird guarding its clay bank.",
    },
    "dragonfly": {
        "key": "giant dragonfly",
        "short": "giant dragonfly",
        "aliases": ["dragonfly", "fly"],
        "level": 1, "hp": 16, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "buzzes at", "weight_kg": 0.1,
        "sentient": False, "anatomy": "avian",
        "desc": "A 14 cm dragonfly with glassy wings and an unreasonable grudge.",
    },
    "water_snake": {
        "key": "creek water snake",
        "short": "creek water snake",
        "aliases": ["snake", "water snake"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "strikes", "weight_kg": 1.5,
        "sentient": False, "anatomy": "serpent",
        "desc": "A dark 1 m water snake sliding between wet stones.",
    },
    "creek_mill_rat": {
        "key": "mill rat",
        "short": "mill rat",
        "aliases": ["rat", "mill"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 125,
        "attack": "bites", "weight_kg": 0.7,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A flour-dusted 32 cm rat grown bold on stolen barley.",
    },
    "mill_pigeon": {
        "key": "mill pigeon",
        "short": "mill pigeon",
        "aliases": ["pigeon", "bird"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "pecks", "weight_kg": 0.4,
        "sentient": False, "anatomy": "avian",
        "desc": "A plump grey 33 cm pigeon nesting among the grain sacks.",
    },
    "creek_eel": {
        "key": "creek eel",
        "short": "creek eel",
        "aliases": ["eel", "creek"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "bites", "weight_kg": 2.0,
        "sentient": False, "anatomy": "serpent",
        "desc": "A slick 1 m eel lurking beneath a torn wicker basket.",
    },
    "creek_frog": {
        "key": "marsh frog",
        "short": "marsh frog",
        "aliases": ["frog", "marsh"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "rams", "weight_kg": 0.3,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A fat green 13 cm frog croaking threats from a muddy tussock.",
    },
    "grey_heron": {
        "key": "grey heron",
        "short": "grey heron",
        "aliases": ["heron", "bird"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "stabs", "weight_kg": 1.8,
        "sentient": False, "anatomy": "avian",
        "desc": "A tall 1 m grey heron with a dagger beak and endless patience.",
    },
}
