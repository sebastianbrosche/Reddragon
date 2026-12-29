"""
Salt Flats (Gnosis newbie area 16), expanded map.

Isolated data module. Exports AREA (same schema as EXTRA_NEWBIE_AREAS entries)
and MOBS (same schema as EXTRA_NEWBIE_MOBS). Not wired in yet.
Original rooms sf2_edge, sf2_pans, sf2_crust, sf2_cairn and original mobs
brine_beetle, salt_lizard, glass_scorpion, alkali_fox are preserved.
Quest NPCs: Salt Smuggler at sf2_edge, Cairn Lookout at sf2_cairn.
"""

AREA = {
    "id": "salt_flats",
    "name": "Salt Flats",
    "short": "Salt Flats",
    "aliases": ["salt", "flats", "salt flats", "16"],
    "level_band": "1-2",
    "blurb": "Glaring white crust, brine ponds, salt rakers, lizards, scorpions.",
    "entry": "sf2_edge",
    "rooms": [
        {
            "id": "sf2_edge",
            "title": "Crusty Salt Rim",
            "desc": (
                "Blinding white salt crunches underfoot across an endless dry "
                "lakebed. A return portal shimmers here (|wportal|n). A cart "
                "track runs south toward the old weighing station, and pale "
                "reeds mark the western margin."
            ),
            "exits": {"north": "sf2_pans", "east": "sf2_crust", "south": "sf2_track", "west": "sf2_reeds"},
            "mobs": ["brine_beetle"],
        },
        {
            "id": "sf2_pans",
            "title": "Evaporation Pans",
            "desc": (
                "Low mud dikes frame shallow pink brine pools where pale lizards "
                "bask on wooden sluice gates. The brine smells faintly of old "
                "coins and bad decisions."
            ),
            "exits": {"south": "sf2_edge", "east": "sf2_cairn", "north": "sf2_dike", "west": "sf2_pond"},
            "mobs": ["salt_lizard", "brine_beetle"],
        },
        {
            "id": "sf2_crust",
            "title": "Mirror Salt Crust",
            "desc": (
                "Hexagonal ridges of hard salt glare under the sun, sheltering "
                "glass scorpions in every crack. The surface reflects the sky so "
                "well that walking feels like trespassing on a cloud."
            ),
            "exits": {"west": "sf2_edge", "north": "sf2_cairn", "east": "sf2_crack", "south": "sf2_mirage"},
            "mobs": ["glass_scorpion"],
        },
        {
            "id": "sf2_cairn",
            "title": "Smuggler's Salt Cairn",
            "desc": (
                "Stacked blocks of raw salt form a windbreak beside a faded "
                "canvas marker and watchful alkali foxes. A rope ladder climbs "
                "to a lookout platform built on top of the cairn."
            ),
            "exits": {"west": "sf2_pans", "south": "sf2_crust", "east": "sf2_burrow", "north": "sf2_terrace", "up": "sf2_platform"},
            "mobs": ["alkali_fox", "salt_lizard"],
        },
        {
            "id": "sf2_platform",
            "title": "Cairn Lookout Platform",
            "desc": (
                "A plank platform 3 m above the flats gives a view of every "
                "brine pond, cart track, and tax collector within a long walk. "
                "Someone has scratched 'TAXES ARE THEFT' into the salt, then "
                "scratched it out again, presumably after paying."
            ),
            "exits": {"down": "sf2_cairn"},
            "mobs": ["salt_hawk"],
        },
        {
            "id": "sf2_dike",
            "title": "North Mud Dike",
            "desc": (
                "A packed mud wall separates the brine pans, topped by a path "
                "wide enough for one wheelbarrow and no arguments. Salt rakers "
                "have left their wooden rakes leaning in a neat row."
            ),
            "exits": {"south": "sf2_pans", "west": "sf2_sluice", "east": "sf2_terrace", "north": "sf2_rakers"},
            "mobs": ["salt_lizard", "brine_shrimp"],
        },
        {
            "id": "sf2_pond",
            "title": "Rose Brine Pond",
            "desc": (
                "A wide pond of rose-colored brine lies still as glass. Tiny "
                "red shrimp drift in lazy clouds beneath the surface, and a "
                "crust of salt rings the shore like a bathtub nobody cleaned."
            ),
            "exits": {"east": "sf2_pans", "north": "sf2_sluice", "south": "sf2_reeds", "west": "sf2_channel"},
            "mobs": ["brine_shrimp", "brine_shrimp"],
        },
        {
            "id": "sf2_sluice",
            "title": "Timber Sluice Gate",
            "desc": (
                "A heavy timber sluice gate controls the flow between two pans. "
                "It is jammed half open, and brine trickles through with the "
                "patience of a clerk stamping forms."
            ),
            "exits": {"east": "sf2_dike", "south": "sf2_pond", "north": "sf2_shed"},
            "mobs": ["brine_beetle", "salt_lizard"],
        },
        {
            "id": "sf2_terrace",
            "title": "Stepped Salt Terraces",
            "desc": (
                "Shallow terraces step down toward the cairn, each one crusted "
                "with a different shade of white. Workers once graded the salt "
                "here by color, which must have been a thrilling career."
            ),
            "exits": {"south": "sf2_cairn", "west": "sf2_dike", "east": "sf2_oven", "north": "sf2_heap"},
            "mobs": ["glass_scorpion", "brine_beetle"],
        },
        {
            "id": "sf2_rakers",
            "title": "Salt Rakers' Yard",
            "desc": (
                "A flat yard where salt was raked into cones to dry. A few "
                "cones still stand, weathered into lumpy ghosts, and a kettle "
                "hangs over a cold fire pit."
            ),
            "exits": {"south": "sf2_dike", "west": "sf2_shed", "east": "sf2_heap"},
            "mobs": ["alkali_fox", "salt_hare"],
        },
        {
            "id": "sf2_heap",
            "title": "Salt Brick Heap",
            "desc": (
                "Hundreds of salt bricks are stacked in tidy cubes, each one "
                "stamped with a merchant's mark. A ladder leads up to a drying "
                "rack where the freshest bricks cure in the wind."
            ),
            "exits": {"south": "sf2_terrace", "west": "sf2_rakers", "east": "sf2_weigh", "up": "sf2_rack"},
            "mobs": ["brine_beetle"],
        },
        {
            "id": "sf2_rack",
            "title": "Salt Drying Rack",
            "desc": (
                "Woven reed racks hold rows of damp salt bricks 2 m above the "
                "heap. The wind whistles through them and carries the sharp "
                "smell of brine across the whole northern flat."
            ),
            "exits": {"down": "sf2_heap"},
            "mobs": ["salt_hawk", "brine_beetle"],
        },
        {
            "id": "sf2_shed",
            "title": "Leaning Salt Shed",
            "desc": (
                "A plank shed leans north as if trying to escape the sun. "
                "Inside, empty sacks and a broken scale suggest a business "
                "that ended suddenly. Loose boards in the floor hide a pit."
            ),
            "exits": {"south": "sf2_sluice", "east": "sf2_rakers", "down": "sf2_pit"},
            "mobs": ["glass_scorpion"],
        },
        {
            "id": "sf2_pit",
            "title": "Smuggler Cache Pit",
            "desc": (
                "A cool pit dug under the shed floor, lined with salt blocks. "
                "Wrapped bricks sit in the corners, each one carefully free of "
                "any tax stamp. The air is dry and smells of conspiracy."
            ),
            "exits": {"up": "sf2_shed"},
            "mobs": ["glass_scorpion", "salt_viper"],
        },
        {
            "id": "sf2_weigh",
            "title": "Abandoned Weigh House",
            "desc": (
                "A stone weigh house with a great iron balance beam, now rusted "
                "stiff. Ledgers rot on a desk, and every page lists salt that "
                "was sold and salt that was, officially, never here."
            ),
            "exits": {"west": "sf2_heap", "south": "sf2_oven"},
            "mobs": ["alkali_fox"],
        },
        {
            "id": "sf2_oven",
            "title": "Sun Oven Hollow",
            "desc": (
                "A shallow hollow where the sun bakes the salt into hard cakes. "
                "The heat rises in visible waves, and the stones are warm "
                "enough to fry an egg, should anyone bring an egg."
            ),
            "exits": {"north": "sf2_weigh", "west": "sf2_terrace", "south": "sf2_burrow"},
            "mobs": ["salt_viper", "glass_scorpion"],
        },
        {
            "id": "sf2_burrow",
            "title": "Alkali Fox Den",
            "desc": (
                "Several burrow mouths open in a low salt bank, ringed with "
                "beetle shells and small bones. The foxes here have clearly "
                "eaten well and resent visitors who might change that."
            ),
            "exits": {"west": "sf2_cairn", "north": "sf2_oven", "south": "sf2_crack"},
            "mobs": ["alkali_fox", "alkali_fox", "salt_hare"],
        },
        {
            "id": "sf2_crack",
            "title": "Split Crust Gully",
            "desc": (
                "The salt crust has split into a shallow gully where the ground "
                "sank long ago. Pale vipers coil in the shade of the raised "
                "plates, which is the only shade for a kilometer."
            ),
            "exits": {"west": "sf2_crust", "north": "sf2_burrow", "south": "sf2_bones"},
            "mobs": ["salt_viper", "glass_scorpion"],
        },
        {
            "id": "sf2_reeds",
            "title": "Alkali Reed Margin",
            "desc": (
                "Stiff grey reeds grow where the brine meets a little fresh "
                "water seeping from below. It is the greenest place on the "
                "flats, which is not saying much."
            ),
            "exits": {"east": "sf2_edge", "north": "sf2_pond", "south": "sf2_bridge"},
            "mobs": ["salt_hare", "brine_shrimp"],
        },
        {
            "id": "sf2_channel",
            "title": "Cut Brine Channel",
            "desc": (
                "A straight channel cut by hand carries brine from the outer "
                "flats into the ponds. Salt crystals cling to the banks in "
                "glittering shelves, sharp enough to cut a careless hand."
            ),
            "exits": {"east": "sf2_pond", "south": "sf2_well"},
            "mobs": ["brine_shrimp", "brine_beetle"],
        },
        {
            "id": "sf2_well",
            "title": "Bitter Alkali Well",
            "desc": (
                "A stone well stands at the end of the channel, its water "
                "cloudy and bitter. A wooden sign warns travelers not to drink, "
                "and a second sign below it says 'WE MEAN IT'."
            ),
            "exits": {"north": "sf2_channel", "east": "sf2_bridge"},
            "mobs": ["salt_hare"],
        },
        {
            "id": "sf2_bridge",
            "title": "Salt Block Footbridge",
            "desc": (
                "Blocks of salt laid end to end form a low bridge over a dry "
                "gully. The blocks are worn smooth by boots and hooves, and "
                "one has been replaced with plain wood by someone in a hurry."
            ),
            "exits": {"north": "sf2_reeds", "west": "sf2_well", "east": "sf2_track"},
            "mobs": ["brine_beetle"],
        },
        {
            "id": "sf2_track",
            "title": "Ox Cart Track",
            "desc": (
                "Deep wheel ruts run south across the crust, packed hard by "
                "years of salt carts. Ox bones lie beside the track, a quiet "
                "reminder that the carts did not always arrive."
            ),
            "exits": {"north": "sf2_edge", "west": "sf2_bridge", "east": "sf2_mirage", "south": "sf2_post"},
            "mobs": ["salt_lizard"],
        },
        {
            "id": "sf2_mirage",
            "title": "Shimmering Mirage Flat",
            "desc": (
                "Heat shimmer turns the horizon into a lake of blue water that "
                "retreats with every step. Thirsty travelers have chased it "
                "for generations, and the flats have never once apologized."
            ),
            "exits": {"north": "sf2_crust", "west": "sf2_track", "east": "sf2_bones"},
            "mobs": ["salt_lizard", "salt_hawk"],
        },
        {
            "id": "sf2_bones",
            "title": "Sun-Bleached Ribs",
            "desc": (
                "The ribcage of some enormous beast rises from the crust, "
                "bleached white as the salt around it. Hawks perch on the "
                "highest rib and watch the ground for anything that moves."
            ),
            "exits": {"north": "sf2_crack", "west": "sf2_mirage"},
            "mobs": ["salt_hawk", "alkali_fox"],
        },
        {
            "id": "sf2_post",
            "title": "Empty Tax Post",
            "desc": (
                "A small stone booth once housed the salt tax collector. The "
                "door hangs open, the stamp lies in the dust, and a note on "
                "the wall reads 'GONE TO LUNCH' in faded ink."
            ),
            "exits": {"north": "sf2_track"},
            "mobs": ["glass_scorpion"],
        },
    ],
}

MOBS = {
    "brine_beetle": {
        "key": "brine beetle",
        "short": "brine beetle",
        "aliases": ["beetle", "brine"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "bites", "weight_kg": 0.8,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A salt-frosted 16 cm beetle rolling a crusted pellet across the flat.",
    },
    "salt_lizard": {
        "key": "salt lizard",
        "short": "salt lizard",
        "aliases": ["lizard", "salt"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 125,
        "attack": "whips", "weight_kg": 1.4,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A crusty white 45 cm lizard darting between cracked salt polygons.",
    },
    "glass_scorpion": {
        "key": "glass scorpion",
        "short": "glass scorpion",
        "aliases": ["scorpion", "glass"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "stings", "weight_kg": 1.1,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A translucent 26 cm scorpion clicking its stinger in the glare.",
    },
    "alkali_fox": {
        "key": "alkali fox",
        "short": "alkali fox",
        "aliases": ["fox", "alkali"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "snaps at", "weight_kg": 4.5,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A big-eared 60 cm pale fox squinting through the salt haze.",
    },
    "brine_shrimp": {
        "key": "brine shrimp swarm",
        "short": "brine shrimp swarm",
        "aliases": ["shrimp", "swarm", "brine shrimp"],
        "level": 1, "hp": 16, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "swarms", "weight_kg": 0.3,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A swirling pink cloud of tiny shrimp that bites as one rude crowd.",
    },
    "salt_hare": {
        "key": "salt hare",
        "short": "salt hare",
        "aliases": ["hare", "rabbit"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "kicks", "weight_kg": 2.1,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A dusty grey 40 cm hare with salt crusted whiskers and a short temper.",
    },
    "salt_hawk": {
        "key": "salt hawk",
        "short": "salt hawk",
        "aliases": ["hawk", "bird"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "dives at", "weight_kg": 1.2,
        "sentient": False, "anatomy": "avian",
        "desc": "A pale 50 cm hawk circling the glare, talons ready for anything slow.",
    },
    "salt_viper": {
        "key": "salt viper",
        "short": "salt viper",
        "aliases": ["viper", "snake"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "strikes", "weight_kg": 1.8,
        "sentient": False, "anatomy": "serpent",
        "desc": "A chalk-white 90 cm viper coiled in the shade of a raised salt plate.",
    },
}
