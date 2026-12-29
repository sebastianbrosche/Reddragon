"""
Expanded Strawberry Fields (Gnosis newbie area 6) for HOLM.

Isolated map module for the 20 to 40 room expansion. Exports AREA and MOBS
in the exact schema used by world.gnosis. Nothing here edits gnosis.py.

Original rooms kept with their IDs and titles:
  sf_path (entry, Jam Brewer quest NPC), sf_patch (ripe strawberry),
  sf_shed (bag of sugar), sf_press (fresh mint sprig).
Original mob keys kept: orchard_wasp, berry_weevil, field_vole, strawberry_slime.
"""

AREA = {
    "id": "strawberry_fields",
    "name": "Strawberry Fields",
    "short": "Strawberry Fields",
    "aliases": ["strawberry", "strawberries", "strawberry fields", "fields", "6"],
    "level_band": "1-2",
    "blurb": "Overgrown berry rows, wasps, jam slimes, and a jam kitchen.",
    "entry": "sf_path",
    "rooms": [
        {
            "id": "sf_path",
            "title": "Strawberry Field Path",
            "desc": (
                "Sweet red berries sprawl over low straw beds for 40 m in "
                "every direction. A pale return portal shimmers beside a wooden "
                "crate (type |wportal|n to return to Gnosis)."
            ),
            "exits": {
                "north": "sf_patch",
                "east": "sf_shed",
                "west": "sf_gate",
                "south": "sf_lane",
            },
            "mobs": ["field_vole"],
        },
        {
            "id": "sf_patch",
            "title": "Ripe Berry Patch",
            "desc": (
                "Sun-warmed fruit perfumes the air while buzzing wasps patrol "
                "the split berries."
            ),
            "exits": {
                "south": "sf_path",
                "east": "sf_press",
                "north": "sf_rows",
                "west": "sf_scarecrow",
            },
            "mobs": ["orchard_wasp", "berry_weevil"],
        },
        {
            "id": "sf_shed",
            "title": "Pickers' Basket Shed",
            "desc": (
                "Stacked wicker baskets sit stained bright red beneath a "
                "corrugated tin roof."
            ),
            "exits": {
                "west": "sf_path",
                "north": "sf_press",
                "east": "sf_kitchen",
                "south": "sf_well",
                "down": "sf_cellar",
            },
            "mobs": ["berry_weevil"],
        },
        {
            "id": "sf_press",
            "title": "Overturned Jam Press",
            "desc": (
                "A cracked oak press leaks thick red syrup onto the grass, "
                "and some of the syrup has started moving back."
            ),
            "exits": {
                "west": "sf_patch",
                "south": "sf_shed",
                "north": "sf_beehives",
                "east": "sf_greenhouse",
            },
            "mobs": ["strawberry_slime"],
        },
        {
            "id": "sf_gate",
            "title": "Strawberry Field Gate",
            "desc": (
                "A white wooden gate hangs crooked between two posts painted "
                "with faded strawberries. Bees drift lazily through the gap."
            ),
            "exits": {"east": "sf_path", "north": "sf_scarecrow", "south": "sf_meadow", "west": "sf_orchard"},
            "mobs": ["bumblebee"],
        },
        {
            "id": "sf_lane",
            "title": "Cart Lane",
            "desc": (
                "Two wheel ruts run south between the berry beds, sticky with "
                "dropped fruit squashed flat by cart wheels."
            ),
            "exits": {"north": "sf_path", "east": "sf_well", "south": "sf_pond", "west": "sf_meadow"},
            "mobs": ["field_vole", "berry_weevil"],
        },
        {
            "id": "sf_scarecrow",
            "title": "Scarecrow Crossroads",
            "desc": (
                "A straw scarecrow in a patched coat stands where four paths "
                "meet. Crows sit on its arms as if it were a friend."
            ),
            "exits": {"east": "sf_patch", "south": "sf_gate", "north": "sf_rows", "west": "sf_trellis"},
            "mobs": ["field_crow", "field_vole"],
        },
        {
            "id": "sf_rows",
            "title": "Long Berry Rows",
            "desc": (
                "Straight rows of strawberry plants run north for 60 m, each "
                "plant heavy with fruit under a net meant to stop birds."
            ),
            "exits": {"south": "sf_patch", "west": "sf_scarecrow", "east": "sf_beehives", "north": "sf_netting"},
            "mobs": ["orchard_wasp", "field_vole"],
        },
        {
            "id": "sf_netting",
            "title": "Tangled Bird Netting",
            "desc": (
                "The protective netting has collapsed into a sticky tangle over "
                "the end of the rows, and something buzzes angrily inside it."
            ),
            "exits": {"south": "sf_rows", "east": "sf_compost"},
            "mobs": ["orchard_wasp", "field_crow"],
        },
        {
            "id": "sf_beehives",
            "title": "Straw Bee Skeps",
            "desc": (
                "Domed straw hives sit on a wooden bench north of the jam press. "
                "The air hums, and the smell of honey mixes with ripe berries."
            ),
            "exits": {"south": "sf_press", "west": "sf_rows", "east": "sf_compost", "north": "sf_hill"},
            "mobs": ["bumblebee", "orchard_wasp"],
        },
        {
            "id": "sf_compost",
            "title": "Compost Heap",
            "desc": (
                "A steaming heap of rotten berries, straw, and kitchen scraps "
                "draws flies, beetles, and worse."
            ),
            "exits": {"west": "sf_beehives", "south": "sf_greenhouse", "north": "sf_hollow", "northwest": "sf_netting"},
            "mobs": ["dung_beetle", "strawberry_slime"],
        },
        {
            "id": "sf_hollow",
            "title": "Wild Strawberry Hollow",
            "desc": (
                "Tiny wild strawberries hide under leaves in a shaded hollow, "
                "sweeter than any of the farmed fruit."
            ),
            "exits": {"south": "sf_compost", "west": "sf_hill"},
            "mobs": ["field_vole", "garden_snake"],
        },
        {
            "id": "sf_hill",
            "title": "Picnic Hill",
            "desc": (
                "A grassy hill overlooks the whole farm, scattered with old "
                "picnic blankets and forgotten jam jars. A broad oak grows on top."
            ),
            "exits": {"south": "sf_beehives", "east": "sf_hollow", "up": "sf_oak"},
            "mobs": ["field_rabbit"],
        },
        {
            "id": "sf_oak",
            "title": "Climbing Oak Branches",
            "desc": (
                "Thick oak branches make a natural seat 5 m above the hill. "
                "From here the berry rows look like stripes on a red quilt."
            ),
            "exits": {"down": "sf_hill"},
            "mobs": ["field_crow"],
        },
        {
            "id": "sf_greenhouse",
            "title": "Glass Greenhouse",
            "desc": (
                "Warm, damp air fills a glass greenhouse where mint and "
                "strawberries grow side by side in clay pots."
            ),
            "exits": {"west": "sf_press", "north": "sf_compost", "south": "sf_kitchen", "east": "sf_mint"},
            "mobs": ["berry_weevil", "garden_snake"],
        },
        {
            "id": "sf_mint",
            "title": "Mint Garden",
            "desc": (
                "Spearmint and peppermint grow in wild green beds, and every "
                "step releases a cool, sharp scent."
            ),
            "exits": {"west": "sf_greenhouse"},
            "mobs": ["garden_snail_sf", "bumblebee"],
        },
        {
            "id": "sf_kitchen",
            "title": "Jam Kitchen",
            "desc": (
                "Copper pans hang over a long stove, and shelves of empty jars "
                "line the walls. Red splatters cover every surface."
            ),
            "exits": {"west": "sf_shed", "north": "sf_greenhouse", "up": "sf_loft", "east": "sf_pantry"},
            "mobs": ['strawberry_slime', 'sugar_ant', 'scuttling_cockroach'],
        },
        {
            "id": "sf_loft",
            "title": "Jam Jar Loft",
            "desc": (
                "A dusty loft above the kitchen stores crates of jars, some "
                "still sealed, some burst and furred with mould."
            ),
            "exits": {"down": "sf_kitchen"},
            "mobs": ["sugar_ant", "pantry_mouse"],
        },
        {
            "id": "sf_pantry",
            "title": "Sugar Pantry",
            "desc": (
                "Sacks of sugar lean against the pantry wall, several chewed "
                "open at the bottom. A trail of white grains leads into a corner."
            ),
            "exits": {"west": "sf_kitchen"},
            "mobs": ["sugar_ant", "pantry_mouse"],
        },
        {
            "id": "sf_cellar",
            "title": "Cool Storage Cellar",
            "desc": (
                "Stone steps descend into a cool cellar beneath the basket shed, "
                "where preserves sit in rows on slate shelves."
            ),
            "exits": {"up": "sf_shed", "east": "sf_cellar_deep"},
            "mobs": ["strawberry_slime"],
        },
        {
            "id": "sf_cellar_deep",
            "title": "Forgotten Preserve Vault",
            "desc": (
                "The cellar continues into an older vault where jars from "
                "forgotten summers glow faintly red in the dark."
            ),
            "exits": {"west": "sf_cellar"},
            "mobs": ["strawberry_slime", "pantry_mouse"],
        },
        {
            "id": "sf_well",
            "title": "Stone Well",
            "desc": (
                "A round stone well with a wooden roof stands beside the cart "
                "lane, its bucket rope frayed and green with moss."
            ),
            "exits": {"west": "sf_lane", "north": "sf_shed", "east": "sf_barn"},
            "mobs": ["field_vole"],
        },
        {
            "id": "sf_barn",
            "title": "Red Picker's Barn",
            "desc": (
                "A red barn smells of hay, dust, and dried fruit. Ladders and "
                "picking crates lean against the walls."
            ),
            "exits": {"west": "sf_well", "up": "sf_hayloft", "south": "sf_fence"},
            "mobs": ["barn_goose", "pantry_mouse"],
        },
        {
            "id": "sf_hayloft",
            "title": "Barn Hayloft",
            "desc": (
                "Bales of hay fill the loft under the barn roof, warm and "
                "golden in the light from a small round window."
            ),
            "exits": {"down": "sf_barn"},
            "mobs": ["pantry_mouse", "field_crow"],
        },
        {
            "id": "sf_fence",
            "title": "Broken Fence Line",
            "desc": (
                "A split-rail fence runs along the south edge of the farm, "
                "with several rails knocked loose by something large."
            ),
            "exits": {"north": "sf_barn", "west": "sf_pond"},
            "mobs": ["field_rabbit", "garden_snake"],
        },
        {
            "id": "sf_pond",
            "title": "Duck Pond",
            "desc": (
                "A small pond reflects the sky at the south end of the cart "
                "lane, fringed with reeds and loud with frogs."
            ),
            "exits": {"north": "sf_lane", "east": "sf_fence", "west": "sf_reeds"},
            "mobs": ["pond_frog", "barn_goose"],
        },
        {
            "id": "sf_reeds",
            "title": "Reed Bank",
            "desc": (
                "Tall reeds rustle along the western bank of the pond, hiding "
                "nests and the occasional startled splash."
            ),
            "exits": {"east": "sf_pond", "north": "sf_meadow"},
            "mobs": ["pond_frog", "barn_goose"],
        },
        {
            "id": "sf_meadow",
            "title": "Clover Margin",
            "desc": (
                "A strip of clover meadow borders the western fields, thick "
                "with bees and the smell of warm grass."
            ),
            "exits": {"north": "sf_gate", "east": "sf_lane", "south": "sf_reeds", "west": "sf_ditch"},
            "mobs": ["bumblebee", "field_rabbit"],
        },
        {
            "id": "sf_ditch",
            "title": "Irrigation Ditch",
            "desc": (
                "A shallow ditch carries water along the field edge, crossed "
                "by a single plank slick with mud."
            ),
            "exits": {"east": "sf_meadow", "north": "sf_orchard"},
            "mobs": ["pond_frog", "garden_snail_sf"],
        },
        {
            "id": "sf_orchard",
            "title": "Old Plum Orchard",
            "desc": (
                "Gnarled plum trees stand in uneven rows west of the gate, "
                "their fallen fruit buzzing with wasps."
            ),
            "exits": {"east": "sf_gate", "south": "sf_ditch", "north": "sf_trellis"},
            "mobs": ["orchard_wasp", "plum_weevil"],
        },
        {
            "id": "sf_trellis",
            "title": "Bean Trellis",
            "desc": (
                "Tall poles strung with twine hold climbing beans beside the "
                "orchard, their leaves rustling with hidden insects."
            ),
            "exits": {"east": "sf_scarecrow", "south": "sf_orchard"},
            "mobs": ["plum_weevil", "berry_weevil"],
        },
    ],
}

MOBS = {
    'scuttling_cockroach': {'key': 'a scuttling cockroach', 'short': 'scuttling cockroach', 'aliases': ['cockroach', 'roach'], 'level': 1, 'hp': 3, 'dmg_min': 1, 'dmg_max': 2, 'xp': 50, 'attack': 'nibbles', 'weight_kg': 0.002, 'sentient': False, 'anatomy': 'arachnid', 'fixed_cockroach': True, 'desc': 'A small brown cockroach hurries along as if late for a very dull appointment. It regards your boots as a temporary inconvenience.'},
    # Original Strawberry Fields species
    "orchard_wasp": {
        "key": "orchard wasp",
        "short": "orchard wasp",
        "aliases": ["wasp"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "stings", "weight_kg": 0.4,
        "sentient": False, "anatomy": "avian",
        "desc": "A 15 cm black-and-gold wasp drunk on split strawberries and furious about it.",
    },
    "berry_weevil": {
        "key": "berry weevil",
        "short": "berry weevil",
        "aliases": ["weevil"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 125,
        "attack": "bores into", "weight_kg": 0.9,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A snouted crimson beetle chewing methodically through the ripest berry patch.",
    },
    "field_vole": {
        "key": "field vole",
        "short": "field vole",
        "aliases": ["vole"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 2, "xp": 122,
        "attack": "nips", "weight_kg": 0.5,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A round-eared vole with red berry juice smeared all over its whiskers.",
    },
    "strawberry_slime": {
        "key": "strawberry slime",
        "short": "strawberry slime",
        "aliases": ["slime", "jam slime"],
        "level": 2, "hp": 38, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "smears", "weight_kg": 6.5,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A quivering heap of seed-flecked jam that refuses to stay in a jar.",
    },
    # New Strawberry Fields species
    "bumblebee": {
        "key": "bumblebee",
        "short": "bumblebee",
        "aliases": ["bee"],
        "level": 1, "hp": 14, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "stings", "weight_kg": 0.1,
        "sentient": False, "anatomy": "avian",
        "desc": "A fat 3 cm bumblebee dusted with pollen and deeply offended by visitors.",
    },
    "field_crow": {
        "key": "field crow",
        "short": "field crow",
        "aliases": ["crow", "bird"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "pecks", "weight_kg": 0.5,
        "sentient": False, "anatomy": "avian",
        "desc": "A glossy black crow with berry juice on its beak and theft on its mind.",
    },
    "dung_beetle": {
        "key": "dung beetle",
        "short": "dung beetle",
        "aliases": ["beetle", "dung"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "shoves", "weight_kg": 0.2,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A shiny 4 cm beetle rolling a ball of compost twice its own size.",
    },
    "garden_snake": {
        "key": "garden snake",
        "short": "garden snake",
        "aliases": ["snake"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "bites", "weight_kg": 0.8,
        "sentient": False, "anatomy": "serpent",
        "desc": "A 70 cm green grass snake that hisses like a leaking kettle.",
    },
    "field_rabbit": {
        "key": "field rabbit",
        "short": "field rabbit",
        "aliases": ["rabbit", "bunny"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 125,
        "attack": "kicks", "weight_kg": 1.8,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A brown rabbit with berry-stained paws and a powerful back kick.",
    },
    "garden_snail_sf": {
        "key": "strawberry snail",
        "short": "strawberry snail",
        "aliases": ["snail"],
        "level": 1, "hp": 24, "dmg_min": 1, "dmg_max": 2, "xp": 122,
        "attack": "rasps", "weight_kg": 0.3,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A striped snail leaving a silver trail across half-eaten berries.",
    },
    "sugar_ant": {
        "key": "sugar ant swarm",
        "short": "sugar ant swarm",
        "aliases": ["ant", "ants", "swarm"],
        "level": 1, "hp": 16, "dmg_min": 1, "dmg_max": 3, "xp": 122,
        "attack": "bites", "weight_kg": 0.2,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A seething carpet of red ants marching stolen sugar crystals in formation.",
    },
    "pantry_mouse": {
        "key": "pantry mouse",
        "short": "pantry mouse",
        "aliases": ["mouse"],
        "level": 1, "hp": 16, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "nibbles", "weight_kg": 0.2,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A grey mouse with sugar on its whiskers and crumbs in its fur.",
    },
    "barn_goose": {
        "key": "barn goose",
        "short": "barn goose",
        "aliases": ["goose", "bird"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "honks and bites", "weight_kg": 4.5,
        "sentient": False, "anatomy": "avian",
        "desc": "A white goose with a 1.5 m wingspan and the temper of a gate guard.",
    },
    "pond_frog": {
        "key": "pond frog",
        "short": "pond frog",
        "aliases": ["frog"],
        "level": 1, "hp": 18, "dmg_min": 1, "dmg_max": 2, "xp": 120,
        "attack": "slaps", "weight_kg": 0.3,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A bright green frog that croaks loudly and leaps at anything that moves.",
    },
    "plum_weevil": {
        "key": "plum weevil",
        "short": "plum weevil",
        "aliases": ["weevil", "plum"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "bores into", "weight_kg": 0.3,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A purple-brown beetle with a long snout, busy ruining the fallen plums.",
    },
}
