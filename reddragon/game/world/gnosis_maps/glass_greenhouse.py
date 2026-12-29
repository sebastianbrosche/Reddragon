"""Glass Greenhouse (Gnosis newbie area 20), expanded to 28 rooms.

Isolated map module. Exports AREA (same schema as EXTRA_NEWBIE_AREAS in
world/gnosis_extra.py) and MOBS (same schema as EXTRA_NEWBIE_MOBS).
Original room ids, titles, quest rooms (gg_door, gg_dome) and original mob
keys are preserved. Every exit is bidirectional.
"""

AREA = {
    "id": "glass_greenhouse",
    "name": "Glass Greenhouse",
    "short": "Glass Greenhouse",
    "aliases": ["greenhouse", "glass", "glass greenhouse", "20"],
    "level_band": "2-3",
    "blurb": "Overgrown conservatory wings, tropical fern domes, lily pond, iron rib bridge, vines, mantises.",
    "entry": "gg_door",
    "rooms": [
        # ---------------- Entrance and south court ----------------
        {
            "id": "gg_door",
            "title": "Conservatory Arch",
            "desc": (
                "Steamy air rolls through broken glass panes smelling of crushed "
                "mint and wet soil. Return portal here (|wportal|n). Gravel paths "
                "lead west to the potting shed and south to a dry fountain."
            ),
            "exits": {"north": "gg_ferns", "east": "gg_roses", "west": "gg_potting", "south": "gg_fountain"},
            "mobs": ["pollen_hornet"],
        },
        {
            "id": "gg_fountain",
            "title": "Dry Fountain Court",
            "desc": (
                "A marble fountain shaped like a bored cherub stands in the "
                "middle of a tiled court, its basin filled with dead leaves "
                "instead of water. Moss has written its own opinion across the rim."
            ),
            "exits": {"north": "gg_door", "west": "gg_herb", "east": "gg_glassworks"},
            "mobs": ["glass_frog"],
        },
        {
            "id": "gg_herb",
            "title": "Herb Bench Walk",
            "desc": (
                "Long wooden benches hold rows of clay pots labelled in fading "
                "ink: sage, thyme, rue, and one marked simply DO NOT. The DO NOT "
                "pot is the largest and the most recently watered."
            ),
            "exits": {"east": "gg_fountain", "north": "gg_potting"},
            "mobs": ["fern_moth", "glasswing_butterfly"],
        },
        {
            "id": "gg_glassworks",
            "title": "Broken Pane Store",
            "desc": (
                "Crates of spare glass panes lean against the wall, most of them "
                "cracked into glittering maps of nowhere. Walking here requires "
                "care and a certain respect for one's boots."
            ),
            "exits": {"west": "gg_fountain", "north": "gg_roses", "east": "gg_aviary"},
            "mobs": ["pollen_hornet"],
        },
        # ---------------- West wing: potting and boiler ----------------
        {
            "id": "gg_potting",
            "title": "Potting Shed",
            "desc": (
                "A cluttered shed of potting tables, twine balls, and stacked "
                "terracotta pots. Soil spills from every surface, and a pair of "
                "gloves lies abandoned mid-task, fingers still curled."
            ),
            "exits": {"east": "gg_door", "south": "gg_herb", "north": "gg_seed", "west": "gg_tools"},
            "mobs": ["dew_slime"],
        },
        {
            "id": "gg_tools",
            "title": "Tool Alcove",
            "desc": (
                "Rakes, hoes, and watering cans hang from iron hooks in a narrow "
                "alcove. One watering can has rusted through at the bottom and "
                "drips steadily onto a very smug patch of moss."
            ),
            "exits": {"east": "gg_potting", "north": "gg_boiler"},
            "mobs": ["orchid_spider"],
        },
        {
            "id": "gg_boiler",
            "title": "Old Boiler Room",
            "desc": (
                "A squat iron boiler squats among cold pipes that once carried "
                "heat to every wing of the conservatory. The gauge reads zero, "
                "yet the pipes tick softly, as if remembering warmer days."
            ),
            "exits": {"south": "gg_tools", "east": "gg_seed"},
            "mobs": ["brass_boiler_sprite"],
        },
        {
            "id": "gg_seed",
            "title": "Seed Library",
            "desc": (
                "Hundreds of tiny labelled drawers line the walls, each once "
                "holding seeds from a different corner of the world. Most are "
                "empty now, plundered by mice with excellent taste."
            ),
            "exits": {"south": "gg_potting", "west": "gg_boiler", "east": "gg_ferns"},
            "mobs": ["fern_moth"],
        },
        # ---------------- Fern walk and dome ----------------
        {
            "id": "gg_ferns",
            "title": "Dripstone Fern Walk",
            "desc": (
                "Condensation patters off iron ribs onto giant ferns and clear "
                "green slimes. The path continues north into a shaded grotto "
                "where the ferns grow taller than a tall man."
            ),
            "exits": {"south": "gg_door", "east": "gg_dome", "west": "gg_seed", "north": "gg_grotto"},
            "mobs": ["dew_slime", "snap_vine"],
        },
        {
            "id": "gg_grotto",
            "title": "Fern Grotto",
            "desc": (
                "A hollow of stacked stones shelters ferns with fronds like "
                "green lace. Water trickles down the rock face into a shallow "
                "pool, and frogs watch from the rim with judicial calm."
            ),
            "exits": {"south": "gg_ferns", "north": "gg_mist", "west": "gg_compost"},
            "mobs": ["glass_frog", "glass_frog"],
        },
        {
            "id": "gg_compost",
            "title": "Compost Court",
            "desc": (
                "Heaps of rotting leaves and kitchen scraps steam gently behind "
                "a low brick wall. The smell is honest, agricultural, and "
                "entirely unwilling to leave your clothes."
            ),
            "exits": {"east": "gg_grotto", "north": "gg_cistern"},
            "mobs": ["compost_grub", "dew_slime"],
        },
        {
            "id": "gg_cistern",
            "title": "Rain Cistern",
            "desc": (
                "A brick cistern collects rain from the glass roof through a "
                "copper pipe green with age. The water is dark and still, and "
                "something beneath it moves whenever a drop falls."
            ),
            "exits": {"south": "gg_compost", "east": "gg_mist"},
            "mobs": ["cistern_eel"],
        },
        {
            "id": "gg_mist",
            "title": "Mist House",
            "desc": (
                "A fine warm mist hangs in this glass chamber, beading on every "
                "leaf and on your eyelashes. Shapes loom and vanish a few paces "
                "ahead, most of them plants, and one or two of them not."
            ),
            "exits": {"east": "gg_tropical", "south": "gg_grotto", "west": "gg_cistern", "north": "gg_vine"},
            "mobs": ["snap_vine", "dew_slime"],
        },
        {
            "id": "gg_roses",
            "title": "Thorny Rose Trellis",
            "desc": (
                "Tangled crimson briars climb the cracked glass walls, hiding "
                "hornets and razor-armed mantises. A gravel path leads east "
                "toward a drier wing where the glass is still mostly whole."
            ),
            "exits": {"west": "gg_door", "north": "gg_dome", "south": "gg_glassworks", "east": "gg_cactus"},
            "mobs": ["thorn_mantis", "pollen_hornet"],
        },
        {
            "id": "gg_cactus",
            "title": "Dry Glass Wing",
            "desc": (
                "Barrel cacti and spiny aloes sit in sand beds under glass that "
                "has stayed miraculously intact. The air is hot and dry, and "
                "every plant here looks personally offended by visitors."
            ),
            "exits": {"west": "gg_roses", "north": "gg_lily", "south": "gg_aviary"},
            "mobs": ["glass_scorpion_imp", "thorn_mantis"],
        },
        {
            "id": "gg_aviary",
            "title": "Empty Aviary Cage",
            "desc": (
                "A tall wire cage fills the corner of the wing, its door hanging "
                "open on one hinge. Whatever birds lived here left long ago, "
                "though the moths seem to consider it a fine inheritance."
            ),
            "exits": {"north": "gg_cactus", "west": "gg_glassworks"},
            "mobs": ["fern_moth", "glasswing_butterfly"],
        },
        {
            "id": "gg_dome",
            "title": "Shattered Glass Dome",
            "desc": (
                "Sunlight pours through a 3 m hole in the roof onto a jungle "
                "of snapping vines and overturned seed benches. An iron ladder "
                "climbs to a bridge among the roof ribs overhead."
            ),
            "exits": {"west": "gg_ferns", "south": "gg_roses", "north": "gg_tropical", "east": "gg_lily", "up": "gg_bridge"},
            "mobs": ["snap_vine", "thorn_mantis"],
        },
        # ---------------- Tropical domes ----------------
        {
            "id": "gg_tropical",
            "title": "Tropical Fern Dome",
            "desc": (
                "A soaring dome shelters tree ferns with trunks like hairy "
                "pillars and fronds that brush the glass 8 m above. The heat "
                "is thick enough to lean on, and the air tastes of green."
            ),
            "exits": {"south": "gg_dome", "east": "gg_banana", "west": "gg_mist", "north": "gg_palm"},
            "mobs": ["snap_vine", "orchid_spider"],
        },
        {
            "id": "gg_palm",
            "title": "Palm House",
            "desc": (
                "Tall palms rise from tiled beds, their crowns rattling faintly "
                "in a draft from a broken pane. Fallen coconuts lie about like "
                "cannonballs nobody bothered to collect."
            ),
            "exits": {"south": "gg_tropical", "east": "gg_orchid", "west": "gg_vine"},
            "mobs": ["pollen_hornet", "glasswing_butterfly"],
        },
        {
            "id": "gg_vine",
            "title": "Vine Tunnel",
            "desc": (
                "A tunnel of woven willow hoops is completely swallowed by "
                "climbing vines, turning the passage into a green throat. "
                "Leaves brush your face with unwelcome familiarity."
            ),
            "exits": {"east": "gg_palm", "south": "gg_mist"},
            "mobs": ["snap_vine", "snap_vine"],
        },
        {
            "id": "gg_orchid",
            "title": "Orchid Alcove",
            "desc": (
                "Rare orchids hang in baskets from the ceiling, their blooms "
                "shaped like tiny slippers, moths, and open mouths. A brass "
                "label warns that several of them bite, without specifying which."
            ),
            "exits": {"west": "gg_palm", "south": "gg_banana"},
            "mobs": ["orchid_spider", "thorn_mantis"],
        },
        {
            "id": "gg_banana",
            "title": "Banana Walk",
            "desc": (
                "Broad banana leaves arch over a brick path, dripping warm "
                "water onto the stones. Green fruit hangs in heavy hands "
                "overhead, guarded by insects with proprietary feelings."
            ),
            "exits": {"west": "gg_tropical", "south": "gg_lily", "north": "gg_orchid", "east": "gg_nursery"},
            "mobs": ["pollen_hornet", "fern_moth"],
        },
        {
            "id": "gg_lily",
            "title": "Lily Pond Gallery",
            "desc": (
                "A long rectangular pond runs the length of this gallery, "
                "covered with lily pads the size of shields. White blooms "
                "float among them, and dragonflies stitch the air above."
            ),
            "exits": {"west": "gg_dome", "north": "gg_banana", "south": "gg_cactus", "east": "gg_pondedge"},
            "mobs": ["glass_frog", "pond_dragonfly"],
        },
        {
            "id": "gg_pondedge",
            "title": "Pond Edge Steps",
            "desc": (
                "Worn stone steps descend to the water's edge, slick with "
                "algae. A rusted watering scoop hangs from a nail, and tadpoles "
                "flicker in the shallows like commas in a hurried sentence."
            ),
            "exits": {"west": "gg_lily", "north": "gg_nursery"},
            "mobs": ["cistern_eel", "glass_frog"],
        },
        {
            "id": "gg_nursery",
            "title": "Seedling Nursery",
            "desc": (
                "Trays of seedlings crowd every shelf, some sprouted into "
                "leggy green threads reaching for the light. Tiny wooden labels "
                "name each tray, and several names have been scratched out."
            ),
            "exits": {"south": "gg_pondedge", "west": "gg_banana"},
            "mobs": ["compost_grub", "dew_slime"],
        },
        # ---------------- Overhead ----------------
        {
            "id": "gg_bridge",
            "title": "Iron Rib Bridge",
            "desc": (
                "A narrow iron walkway runs between the curved ribs of the "
                "dome, 6 m above the jungle floor. The metal is warm from the "
                "sun and rings faintly underfoot like a struck bell."
            ),
            "exits": {"down": "gg_dome", "north": "gg_roofwalk"},
            "mobs": ["pond_dragonfly", "pollen_hornet"],
        },
        {
            "id": "gg_roofwalk",
            "title": "Gutter Walk",
            "desc": (
                "The walkway follows the roof gutter, where leaves and rainwater "
                "have gathered into a thin black soup. Through the glass below, "
                "the ferns look like a green sea seen from a very small ship."
            ),
            "exits": {"south": "gg_bridge", "west": "gg_lantern"},
            "mobs": ["orchid_spider"],
        },
        {
            "id": "gg_lantern",
            "title": "Lantern Orchid Niche",
            "desc": (
                "A small platform at the roof's peak holds a hanging lantern "
                "and a cluster of pale orchids that only bloom up here. The "
                "view through the cracked glass is all sky and rust."
            ),
            "exits": {"east": "gg_roofwalk"},
            "mobs": ["glasswing_butterfly"],
        },
    ],
}

MOBS = {
    "snap_vine": {
        "key": "snapping vine",
        "short": "snapping vine",
        "aliases": ["vine", "snap"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "lashes", "weight_kg": 4.0,
        "sentient": False, "anatomy": "serpent",
        "desc": "A 1.4 m thorny creeper coiling out of a cracked terracotta pot.",
    },
    "dew_slime": {
        "key": "dew slime",
        "short": "dew slime",
        "aliases": ["slime", "dew", "ooze"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "splashes", "weight_kg": 5.5,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A clear green 50 cm blob full of trapped petals and bad intentions.",
    },
    "thorn_mantis": {
        "key": "thorn mantis",
        "short": "thorn mantis",
        "aliases": ["mantis", "thorn"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "slashes", "weight_kg": 2.6,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A razor-armed 55 cm praying mantis disguised as a rose stem.",
    },
    "pollen_hornet": {
        "key": "pollen hornet",
        "short": "pollen hornet",
        "aliases": ["hornet", "pollen"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "stings", "weight_kg": 0.4,
        "sentient": False, "anatomy": "avian",
        "desc": "A fuzzy gold 18 cm hornet humming like a tiny angry saw.",
    },
    "glass_frog": {
        "key": "glass frog",
        "short": "glass frog",
        "aliases": ["frog", "glass frog"],
        "level": 2, "hp": 26, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "headbutts", "weight_kg": 0.2,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A translucent 6 cm frog whose skin shows its tiny beating heart.",
    },
    "fern_moth": {
        "key": "fern moth",
        "short": "fern moth",
        "aliases": ["moth", "fern"],
        "level": 2, "hp": 24, "dmg_min": 2, "dmg_max": 3, "xp": 185,
        "attack": "buffets", "weight_kg": 0.1,
        "sentient": False, "anatomy": "avian",
        "desc": "A 20 cm moth with wings patterned like fern fronds, shedding itchy scales.",
    },
    "glasswing_butterfly": {
        "key": "glasswing butterfly",
        "short": "glasswing butterfly",
        "aliases": ["butterfly", "glasswing"],
        "level": 2, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 185,
        "attack": "slices", "weight_kg": 0.1,
        "sentient": False, "anatomy": "avian",
        "desc": "A 16 cm butterfly with clear wings edged like cut glass, sharper than they look.",
    },
    "orchid_spider": {
        "key": "orchid spider",
        "short": "orchid spider",
        "aliases": ["spider", "orchid"],
        "level": 3, "hp": 38, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "bites", "weight_kg": 0.3,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A pink and white 12 cm spider that sits perfectly still among orchid petals.",
    },
    "compost_grub": {
        "key": "compost grub",
        "short": "compost grub",
        "aliases": ["grub", "compost", "worm"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "gnaws", "weight_kg": 2.0,
        "sentient": False, "anatomy": "serpent",
        "desc": "A pale 60 cm grub fattened on a decade of greenhouse compost.",
    },
    "cistern_eel": {
        "key": "cistern eel",
        "short": "cistern eel",
        "aliases": ["eel", "cistern"],
        "level": 3, "hp": 40, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "shocks", "weight_kg": 3.5,
        "sentient": False, "anatomy": "aquatic",
        "desc": "A slick 1.2 m eel that has claimed the rain cistern and resents all callers.",
    },
    "pond_dragonfly": {
        "key": "pond dragonfly",
        "short": "pond dragonfly",
        "aliases": ["dragonfly", "pond"],
        "level": 2, "hp": 28, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "dives at", "weight_kg": 0.1,
        "sentient": False, "anatomy": "avian",
        "desc": "A 14 cm dragonfly with wings like stained glass and a temper like a wasp.",
    },
    "glass_scorpion_imp": {
        "key": "glasswing scorpion",
        "short": "glasswing scorpion",
        "aliases": ["scorpion", "glasswing scorpion"],
        "level": 3, "hp": 42, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "stings", "weight_kg": 0.6,
        "sentient": False, "anatomy": "arachnid",
        "desc": "An amber 15 cm scorpion basking among the cacti, tail curled like a question mark.",
    },
    "brass_boiler_sprite": {
        "key": "brass boiler sprite",
        "short": "brass boiler sprite",
        "aliases": ["sprite", "boiler", "automaton"],
        "level": 3, "hp": 48, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "scalds", "weight_kg": 14.0,
        "sentient": False, "anatomy": "construct",
        "desc": "A 1 m brass tending automaton that still tries to water everything, including you.",
    },
}
