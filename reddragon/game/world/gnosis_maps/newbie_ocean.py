"""
Expanded Newbie Ocean (Gnosis newbie area 5, Guppy Island) for HOLM.

Isolated map module for the 20 to 40 room expansion. Exports AREA and MOBS
in the exact schema used by world.gnosis and world.gnosis_extra. Nothing
here edits gnosis.py or gnosis_extra.py.

Original rooms kept with their IDs and titles:
  no_pier (entry), no_shack (Ahab's Weathered Shack, Ahab quest NPC,
  ask ahab story gives the Ring of Underwater Action), no_north_beach,
  no_east_beach, no_south_beach, no_reef, no_kelp, no_coral,
  no_anchor (search for the sunken brass compass).
Original exits kept, including the "dive" exits the ocean quest test uses.
Beach rooms that enter the water also carry an "ocean" exit, and the
matching underwater rooms carry "beach" back.

Every submerged room has "underwater": True and a "surface_room".
Beach mobs never appear underwater, and fish never appear on the beach.
"""

AREA = {
    "id": "newbie_ocean",
    "name": "Newbie Ocean",
    "short": "Newbie Ocean",
    "aliases": ["ocean", "newbie ocean", "guppy", "island", "shore", "5"],
    "level_band": "1-3",
    "blurb": "Beach crabs, seagulls, Ahab's shack, and a weird underwater reef.",
    "entry": "no_pier",
    "rooms": [
        # ---------------- Beach and shore (dry) ----------------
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
                "west": "no_west_beach",
                "shack": "no_shack",
            },
            "mobs": ["seagull", "greedy_seagull"],
        },
        {
            "id": "no_shack",
            "title": "Ahab's Weathered Shack",
            "desc": (
                "Driftwood walls smell of tar, dried kelp, and old brine. Coiled "
                "nets hang beside a brass barometer. Type |wout|n for the pier, "
                "or |wcove|n for the south beach."
            ),
            "exits": {"out": "no_pier", "cove": "no_south_beach"},
            "mobs": [],
            "peaceful": True,
        },
        {
            "id": "no_north_beach",
            "title": "North Pebble Beach",
            "desc": (
                "Wet shingle rings the north shore, noisy with gulls and scuttling "
                "crabs. Clear water drops off to the reef (|wdive|n or |wocean|n)."
            ),
            "exits": {
                "south": "no_pier",
                "east": "no_east_beach",
                "west": "no_west_beach",
                "north": "no_headland",
                "dive": "no_reef",
                "ocean": "no_reef",
            },
            "mobs": ["shore_crab", "plump_seagull", "sandpiper"],
        },
        {
            "id": "no_east_beach",
            "title": "East Shell Shore",
            "desc": (
                "Sun-warmed sand and crushed shells line the eastern beach, thick "
                "with crabs and wheeling gulls. Dark kelp sways offshore (|wdive|n "
                "or |wocean|n)."
            ),
            "exits": {
                "west": "no_pier",
                "north": "no_north_beach",
                "south": "no_south_beach",
                "east": "no_jetty",
                "dive": "no_kelp",
                "ocean": "no_kelp",
            },
            "mobs": ["hermit_crab", "sand_crab", "seagull"],
        },
        {
            "id": "no_south_beach",
            "title": "South Driftwood Cove",
            "desc": (
                "Bleached driftwood piles along the southern beach where crabs "
                "click over tidal rocks and gulls squabble overhead. A back door "
                "leads into Ahab's shack (|wshack|n)."
            ),
            "exits": {
                "north": "no_pier",
                "east": "no_east_beach",
                "west": "no_west_beach",
                "south": "no_dunes",
                "shack": "no_shack",
                "ocean": "no_meadow",
            },
            "mobs": ["shore_crab", "tidepool_snail", "greedy_seagull"],
        },
        {
            "id": "no_west_beach",
            "title": "West Tidepool Flats",
            "desc": (
                "A broad shelf of dark rock holds dozens of warm tidepools, each "
                "a tiny world of snails, weed, and sideways eyes."
            ),
            "exits": {
                "east": "no_pier",
                "north": "no_north_beach",
                "south": "no_south_beach",
                "west": "no_rockpools",
                "ocean": "no_anemone",
            },
            "mobs": ["tidepool_snail", "hermit_crab", "sandpiper"],
        },
        {
            "id": "no_rockpools",
            "title": "Deep Rock Pools",
            "desc": (
                "The pools here are deeper and colder, fringed with pink weed. "
                "Anemones close like fists when a shadow passes over them."
            ),
            "exits": {"east": "no_west_beach", "north": "no_sealrock"},
            "mobs": ["tidepool_snail", "shore_crab"],
        },
        {
            "id": "no_sealrock",
            "title": "Seal Rock",
            "desc": (
                "A flat black rock juts into the surf, polished smooth by years "
                "of basking seals. Gulls argue over the best spot."
            ),
            "exits": {"south": "no_rockpools", "east": "no_headland"},
            "mobs": ["plump_seagull", "seagull"],
        },
        {
            "id": "no_headland",
            "title": "Rocky Headland",
            "desc": (
                "The north shore rises into a wind-scoured headland of grey stone. "
                "Spray bursts up through cracks whenever a wave hits below."
            ),
            "exits": {
                "south": "no_north_beach",
                "west": "no_sealrock",
                "up": "no_lighthouse",
                "east": "no_gullcliff",
            },
            "mobs": ["sand_crab", "greedy_seagull"],
        },
        {
            "id": "no_lighthouse",
            "title": "Old Lighthouse Top",
            "desc": (
                "A squat stone lighthouse stands on the headland, its lamp long "
                "cold. From the top the whole reef shows as pale shapes under blue water."
            ),
            "exits": {"down": "no_headland"},
            "mobs": ["seagull"],
        },
        {
            "id": "no_gullcliff",
            "title": "Gull Cliff",
            "desc": (
                "White streaks paint the cliff face where hundreds of gulls nest "
                "on narrow ledges. The noise is constant and personal."
            ),
            "exits": {"west": "no_headland", "south": "no_jetty"},
            "mobs": ["plump_seagull", "greedy_seagull", "seagull"],
        },
        {
            "id": "no_jetty",
            "title": "Barnacled Stone Jetty",
            "desc": (
                "A low stone jetty runs out from the east shore, crusted with "
                "barnacles and slick weed. Clear water laps both sides (|wocean|n)."
            ),
            "exits": {
                "west": "no_east_beach",
                "north": "no_gullcliff",
                "ocean": "no_sandbar",
            },
            "mobs": ["hermit_crab", "sandpiper"],
        },
        {
            "id": "no_dunes",
            "title": "Sea Grass Dunes",
            "desc": (
                "Low dunes roll behind the south beach, tufted with stiff grass "
                "that hisses in the wind. Rabbit tracks cross the sand."
            ),
            "exits": {"north": "no_south_beach", "east": "no_boathouse", "west": "no_wreckshore"},
            "mobs": ["sand_crab", "sandpiper"],
        },
        {
            "id": "no_boathouse",
            "title": "Collapsed Boathouse",
            "desc": (
                "A tarred boathouse sags into the dunes, its roof open to the sky. "
                "Broken oars and a rusted anchor chain lie in the sand."
            ),
            "exits": {"west": "no_dunes"},
            "mobs": ["greedy_seagull"],
        },
        {
            "id": "no_wreckshore",
            "title": "Wreck Timber Shore",
            "desc": (
                "Ribs of an old ship stick out of the sand like the bones of some "
                "beached giant. The tide has filled the hull with pebbles."
            ),
            "exits": {"east": "no_dunes"},
            "mobs": ["shore_crab", "hermit_crab"],
        },
        # ---------------- Underwater ----------------
        {
            "id": "no_reef",
            "title": "Shallow Reef",
            "desc": (
                "Sunbeams slice through 4 m of cool blue seawater teeming with "
                "darting guppies and reef perch. Swim |wup|n or |wbeach|n to surface."
            ),
            "exits": {
                "up": "no_north_beach",
                "beach": "no_north_beach",
                "east": "no_kelp",
                "south": "no_coral",
                "west": "no_anemone",
                "north": "no_arch",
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
                "beach": "no_east_beach",
                "west": "no_reef",
                "south": "no_anchor",
                "east": "no_sandbar",
                "north": "no_kelpforest",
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
                "south": "no_meadow",
                "west": "no_clam",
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
                "east": "no_rowboat",
                "south": "no_pillar",
            },
            "mobs": ["spotted_octopus", "silver_guppy"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
        {
            "id": "no_anemone",
            "title": "Anemone Garden",
            "desc": (
                "A garden of swaying anemones carpets the rock in pink, green, "
                "and violet. Clownfish dart in and out of the stinging arms unharmed."
            ),
            "exits": {"east": "no_reef", "south": "no_clam", "north": "no_grotto", "beach": "no_west_beach"},
            "mobs": ["clownfish", "sea_urchin"],
            "underwater": True,
            "surface_room": "no_north_beach",
        },
        {
            "id": "no_arch",
            "title": "Coral Arch",
            "desc": (
                "A great arch of pale coral curves overhead, hung with soft fans "
                "that wave like laundry. Seahorses cling to the fans by their tails."
            ),
            "exits": {"south": "no_reef", "east": "no_kelpforest", "west": "no_grotto"},
            "mobs": ["seahorse", "nudibranch"],
            "underwater": True,
            "surface_room": "no_north_beach",
        },
        {
            "id": "no_grotto",
            "title": "Pearl Grotto",
            "desc": (
                "A domed grotto glows faintly where light filters through a hole "
                "in its roof. Oyster shells lie open on the floor like dropped coins."
            ),
            "exits": {"south": "no_anemone", "east": "no_arch"},
            "mobs": ["giant_clam", "cuttlefish"],
            "underwater": True,
            "surface_room": "no_north_beach",
        },
        {
            "id": "no_kelpforest",
            "title": "Kelp Forest",
            "desc": (
                "Kelp towers rise 10 m toward the bright surface, a green cathedral "
                "of swaying stalks. Something long and dark slides between them."
            ),
            "exits": {
                "south": "no_kelp",
                "west": "no_arch",
                "east": "no_sandbar",
                "up": "no_kelpcanopy",
            },
            "mobs": ["moray_eel", "striped_minnow"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
        {
            "id": "no_kelpcanopy",
            "title": "Kelp Canopy",
            "desc": (
                "The tops of the kelp spread into a floating roof just below the "
                "surface, where sunlight turns the water gold and green."
            ),
            "exits": {"down": "no_kelpforest"},
            "mobs": ["seahorse", "bright_guppy", "nudibranch"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
        {
            "id": "no_sandbar",
            "title": "Sunlit Sandbar",
            "desc": (
                "A pale sandbar ripples under 3 m of clear water. Flat shapes "
                "lie half buried in the sand, and only their eyes give them away."
            ),
            "exits": {
                "west": "no_kelp",
                "north": "no_kelpforest",
                "south": "no_rowboat",
                "beach": "no_jetty",
                "up": "no_jetty",
            },
            "mobs": ["stingray", "ghost_shrimp"],
            "underwater": True,
            "surface_room": "no_jetty",
        },
        {
            "id": "no_rowboat",
            "title": "Sunken Rowboat",
            "desc": (
                "A small rowboat rests upside down on the seabed, its planks "
                "furred with weed. Something with folded arms waits beneath it."
            ),
            "exits": {"west": "no_anchor", "north": "no_sandbar", "south": "no_hollow"},
            "mobs": ["mantis_shrimp", "reef_perch"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
        {
            "id": "no_hollow",
            "title": "Octopus Hollow",
            "desc": (
                "A hollow under a slab of rock is decorated with shells, bottle "
                "glass, and one very smug octopus."
            ),
            "exits": {"north": "no_rowboat", "west": "no_pillar"},
            "mobs": ["ink_octopus", "pistol_shrimp"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
        {
            "id": "no_pillar",
            "title": "Coral Pillar",
            "desc": (
                "A pillar of brain coral rises from the sand, drilled with holes "
                "where moray eels and small fish make their homes."
            ),
            "exits": {"north": "no_anchor", "east": "no_hollow", "west": "no_meadow", "down": "no_slope"},
            "mobs": ["moray_eel", "lionfish"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
        {
            "id": "no_meadow",
            "title": "Seagrass Meadow",
            "desc": (
                "Long green seagrass ripples like a field in the wind. Slow, "
                "lumpy shapes crawl between the blades. Swim |wbeach|n or |wup|n "
                "to reach the south shore."
            ),
            "exits": {
                "north": "no_coral",
                "east": "no_pillar",
                "west": "no_starfish",
                "beach": "no_south_beach",
                "up": "no_south_beach",
            },
            "mobs": ["sea_cucumber", "seahorse", "starfish"],
            "underwater": True,
            "surface_room": "no_south_beach",
        },
        {
            "id": "no_starfish",
            "title": "Starfish Shelf",
            "desc": (
                "A flat rock shelf is crowded with starfish in orange, red, and "
                "purple, clinging as if the sea might try to steal them."
            ),
            "exits": {"east": "no_meadow", "north": "no_clam"},
            "mobs": ["starfish", "sea_urchin", "sea_cucumber"],
            "underwater": True,
            "surface_room": "no_south_beach",
        },
        {
            "id": "no_clam",
            "title": "Giant Clam Bed",
            "desc": (
                "Giant clams sit half sunk in the sand, their mantles glowing "
                "blue and green. Each shell is wide enough to sit in."
            ),
            "exits": {"east": "no_coral", "south": "no_starfish", "north": "no_anemone"},
            "mobs": ["giant_clam", "pistol_shrimp"],
            "underwater": True,
            "surface_room": "no_north_beach",
        },
        {
            "id": "no_slope",
            "title": "Reef Dropoff",
            "desc": (
                "The reef ends here in a steep slope falling into blue darkness. "
                "Jellyfish drift past like slow, glowing lanterns."
            ),
            "exits": {"up": "no_pillar", "down": "no_trench", "east": "no_wreck"},
            "mobs": ["jellyfish", "nautilus"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
        {
            "id": "no_wreck",
            "title": "Broken Fishing Wreck",
            "desc": (
                "A fishing boat lies broken on the slope, its nets drifting like "
                "cobwebs. Cuttlefish hover over the deck, changing colour."
            ),
            "exits": {"west": "no_slope"},
            "mobs": ["cuttlefish", "reef_lobster"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
        {
            "id": "no_trench",
            "title": "Twilight Trench",
            "desc": (
                "The water turns cold and dim in the trench, a blue dusk where "
                "the sun barely reaches. Pale shapes glimmer far below."
            ),
            "exits": {"up": "no_slope", "north": "no_trenchdeep", "east": "no_vent"},
            "mobs": ["nautilus", "jellyfish"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
        {
            "id": "no_trenchdeep",
            "title": "Anglerfish Deep",
            "desc": (
                "Near darkness fills the bottom of the trench. A small light "
                "bobs in the black, and it is attached to something with teeth."
            ),
            "exits": {"south": "no_trench"},
            "mobs": ["anglerfish", "moray_eel"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
        {
            "id": "no_vent",
            "title": "Warm Seabed Vent",
            "desc": (
                "Warm water shimmers up from a crack in the trench floor, and "
                "strange pale creatures crowd around the heat."
            ),
            "exits": {"west": "no_trench"},
            "mobs": ["ghost_shrimp", "sea_cucumber"],
            "underwater": True,
            "surface_room": "no_east_beach",
        },
    ],
}

MOBS = {
    # Beach / shore mobs (never underwater)
    "seagull": {
        "key": "seagull",
        "short": "seagull",
        "aliases": ["gull", "bird"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 122,
        "attack": "pecks", "weight_kg": 1.1,
        "sentient": False, "anatomy": "avian",
        "desc": "A loud 42 cm coastal gull eyeing your pockets for unguarded snacks.",
    },
    "greedy_seagull": {
        "key": "greedy seagull",
        "short": "greedy seagull",
        "aliases": ["gull", "seagull", "greedy"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 125,
        "attack": "pecks", "weight_kg": 1.4,
        "sentient": False, "anatomy": "avian",
        "desc": "A broad-winged 46 cm gull with a stolen sardine tail poking from its beak.",
    },
    "plump_seagull": {
        "key": "plump seagull",
        "short": "plump seagull",
        "aliases": ["gull", "seagull", "plump"],
        "level": 2, "hp": 28, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "buffets", "weight_kg": 1.9,
        "sentient": False, "anatomy": "avian",
        "desc": "A well-fed 48 cm pier gull that refuses to yield an inch of beach.",
    },
    "shore_crab": {
        "key": "shore crab",
        "short": "shore crab",
        "aliases": ["crab", "shore"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "pinches", "weight_kg": 0.9,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A mottled green 18 cm crab scuttling sideways across wet pebbles.",
    },
    "hermit_crab": {
        "key": "hermit crab",
        "short": "hermit crab",
        "aliases": ["crab", "hermit"],
        "level": 1, "hp": 24, "dmg_min": 1, "dmg_max": 3, "xp": 127,
        "attack": "snips", "weight_kg": 1.2,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A cautious 16 cm crab hauling a chipped whelk shell like rent-free armor.",
    },
    "sand_crab": {
        "key": "sand crab",
        "short": "sand crab",
        "aliases": ["crab", "sand"],
        "level": 2, "hp": 28, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "pinches", "weight_kg": 1.1,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A pale 20 cm crab bursting out of warm beach sand with raised claws.",
    },
    "sandpiper": {
        "key": "sandpiper",
        "short": "sandpiper",
        "aliases": ["piper", "bird"],
        "level": 1, "hp": 16, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "jabs", "weight_kg": 0.3,
        "sentient": False, "anatomy": "avian",
        "desc": "A 22 cm wading bird sprinting ahead of every wave on twig-thin legs.",
    },
    "tidepool_snail": {
        "key": "tidepool snail",
        "short": "tidepool snail",
        "aliases": ["snail", "tidepool"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 2, "xp": 122,
        "attack": "rasps", "weight_kg": 0.6,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A thick-shelled 14 cm sea snail clinging stubbornly to a wet boulder.",
    },
    # Underwater ocean mobs (zero crabs!)
    "silver_guppy": {
        "key": "silver guppy",
        "short": "silver guppy",
        "aliases": ["guppy", "fish", "silver"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "nips", "weight_kg": 0.2,
        "sentient": False, "anatomy": "serpent",
        "desc": "A quick 10 cm flash of silver scales darting through sunlit water.",
    },
    "bright_guppy": {
        "key": "bright guppy",
        "short": "bright guppy",
        "aliases": ["guppy", "fish", "bright"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 125,
        "attack": "nips", "weight_kg": 0.25,
        "sentient": False, "anatomy": "serpent",
        "desc": "A neon-finned 12 cm guppy with far more attitude than body mass.",
    },
    "reef_perch": {
        "key": "reef perch",
        "short": "reef perch",
        "aliases": ["perch", "fish"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "bites", "weight_kg": 1.6,
        "sentient": False, "anatomy": "serpent",
        "desc": "A spiny 32 cm reef fish patrolling a coral ledge with glaring yellow eyes.",
    },
    "striped_minnow": {
        "key": "striped minnow",
        "short": "striped minnow",
        "aliases": ["minnow", "fish"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 122,
        "attack": "darts at", "weight_kg": 0.3,
        "sentient": False, "anatomy": "serpent",
        "desc": "A sleek 15 cm banded fish weaving in and out of swaying kelp.",
    },
    "pufferfish": {
        "key": "pufferfish",
        "short": "pufferfish",
        "aliases": ["puffer", "fish"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "pricks", "weight_kg": 2.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A round 25 cm spiny fish inflated into a grumpy floating pincushion.",
    },
    "razor_sardine": {
        "key": "razor sardine",
        "short": "razor sardine",
        "aliases": ["sardine", "fish"],
        "level": 2, "hp": 26, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "nips", "weight_kg": 0.5,
        "sentient": False, "anatomy": "serpent",
        "desc": "A sharp-finned 20 cm silver fish that swims like a thrown knife.",
    },
    "spiny_lobster": {
        "key": "spiny lobster",
        "short": "spiny lobster",
        "aliases": ["lobster", "spiny"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "snaps at", "weight_kg": 2.8,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A crimson 38 cm reef lobster waving two long antennae and heavy claws.",
    },
    "reef_lobster": {
        "key": "reef lobster",
        "short": "reef lobster",
        "aliases": ["lobster", "reef"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "clamps", "weight_kg": 3.4,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A scarred 44 cm lobster guarding a hollow under the coral shelf.",
    },
    "ink_octopus": {
        "key": "ink octopus",
        "short": "ink octopus",
        "aliases": ["octopus", "ink"],
        "level": 2, "hp": 38, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "lashes", "weight_kg": 3.8,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A coiled 65 cm octopus shifting colors and clouding the kelp with dark ink.",
    },
    "spotted_octopus": {
        "key": "spotted octopus",
        "short": "spotted octopus",
        "aliases": ["octopus", "spotted"],
        "level": 3, "hp": 48, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "whips", "weight_kg": 4.9,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A clever 80 cm ringed octopus wrapped around a sunken iron anchor.",
    },
    # New weird sea animals (underwater only)
    "sea_cucumber": {
        "key": "sea cucumber",
        "short": "sea cucumber",
        "aliases": ["cucumber"],
        "level": 1, "hp": 24, "dmg_min": 1, "dmg_max": 2, "xp": 122,
        "attack": "bumps", "weight_kg": 1.5,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A lumpy 30 cm sausage of the seabed that looks harmless and mostly is.",
    },
    "mantis_shrimp": {
        "key": "mantis shrimp",
        "short": "mantis shrimp",
        "aliases": ["mantis", "shrimp"],
        "level": 3, "hp": 40, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "punches", "weight_kg": 0.8,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A 20 cm rainbow shrimp with club arms that strike faster than a blink.",
    },
    "pistol_shrimp": {
        "key": "pistol shrimp",
        "short": "pistol shrimp",
        "aliases": ["pistol", "shrimp"],
        "level": 2, "hp": 26, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "snaps at", "weight_kg": 0.2,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A 5 cm shrimp whose oversized claw snaps loud enough to stun small fish.",
    },
    "ghost_shrimp": {
        "key": "ghost shrimp",
        "short": "ghost shrimp",
        "aliases": ["ghost", "shrimp"],
        "level": 1, "hp": 16, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "pinches", "weight_kg": 0.1,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A nearly invisible 4 cm shrimp, betrayed only by its tiny dark eyes.",
    },
    "moray_eel": {
        "key": "moray eel",
        "short": "moray eel",
        "aliases": ["moray", "eel"],
        "level": 3, "hp": 50, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "bites", "weight_kg": 6.0,
        "sentient": False, "anatomy": "serpent",
        "desc": "A 1.5 m mottled eel gaping from a coral hole, showing rows of needle teeth.",
    },
    "seahorse": {
        "key": "seahorse",
        "short": "seahorse",
        "aliases": ["horse"],
        "level": 1, "hp": 14, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "headbutts", "weight_kg": 0.1,
        "sentient": False, "anatomy": "aquatic",
        "desc": "A 12 cm seahorse with a curled tail and the dignity of a tiny knight.",
    },
    "sea_urchin": {
        "key": "sea urchin",
        "short": "sea urchin",
        "aliases": ["urchin"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "pricks", "weight_kg": 0.5,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A purple ball of spines 10 cm across, rolling slowly over the rock.",
    },
    "starfish": {
        "key": "starfish",
        "short": "starfish",
        "aliases": ["star"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "clings to", "weight_kg": 0.6,
        "sentient": False, "anatomy": "amorphous",
        "desc": "An orange 25 cm starfish that grips with hundreds of tiny tube feet.",
    },
    "jellyfish": {
        "key": "jellyfish",
        "short": "jellyfish",
        "aliases": ["jelly"],
        "level": 2, "hp": 28, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "stings", "weight_kg": 1.2,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A translucent bell 40 cm wide trailing stinging threads like pale ribbons.",
    },
    "nudibranch": {
        "key": "sea slug",
        "short": "sea slug",
        "aliases": ["slug", "nudibranch"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 2, "xp": 122,
        "attack": "oozes on", "weight_kg": 0.3,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A 9 cm nudibranch in electric blue and yellow, far too pretty to be trusted.",
    },
    "cuttlefish": {
        "key": "cuttlefish",
        "short": "cuttlefish",
        "aliases": ["cuttle"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "grabs", "weight_kg": 2.5,
        "sentient": False, "anatomy": "aquatic",
        "desc": "A 45 cm cuttlefish whose skin ripples through colours like a living mood ring.",
    },
    "stingray": {
        "key": "stingray",
        "short": "stingray",
        "aliases": ["ray"],
        "level": 3, "hp": 46, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "lashes", "weight_kg": 9.0,
        "sentient": False, "anatomy": "aquatic",
        "desc": "A 1.2 m wide ray gliding over the sand, its barbed tail held ready.",
    },
    "nautilus": {
        "key": "nautilus",
        "short": "nautilus",
        "aliases": ["shell"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "bites", "weight_kg": 1.8,
        "sentient": False, "anatomy": "aquatic",
        "desc": "A striped spiral shell 25 cm across, propelled by a fringe of small tentacles.",
    },
    "giant_clam": {
        "key": "giant clam",
        "short": "giant clam",
        "aliases": ["clam"],
        "level": 2, "hp": 44, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "clamps", "weight_kg": 40.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A 1 m clam with a rippling blue mantle and a shell that shuts like a trap.",
    },
    "clownfish": {
        "key": "clownfish",
        "short": "clownfish",
        "aliases": ["clown", "fish"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "nips", "weight_kg": 0.2,
        "sentient": False, "anatomy": "aquatic",
        "desc": "An orange 11 cm fish with white bands, fiercely guarding its anemone.",
    },
    "lionfish": {
        "key": "lionfish",
        "short": "lionfish",
        "aliases": ["lion", "fish"],
        "level": 3, "hp": 42, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "stings", "weight_kg": 1.1,
        "sentient": False, "anatomy": "aquatic",
        "desc": "A striped 35 cm fish fanning venomous spines like a proud feathered collar.",
    },
    "anglerfish": {
        "key": "anglerfish",
        "short": "anglerfish",
        "aliases": ["angler", "fish"],
        "level": 3, "hp": 54, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "gulps", "weight_kg": 5.5,
        "sentient": False, "anatomy": "aquatic",
        "desc": "A 60 cm deep-sea horror with a glowing lure and a mouth built like a bear trap.",
    },
}
