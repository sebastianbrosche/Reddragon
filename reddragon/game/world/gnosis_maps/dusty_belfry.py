"""Dusty Belfry (Gnosis newbie area 19), expanded to 28 rooms.

Isolated map module. Exports AREA (same schema as EXTRA_NEWBIE_AREAS in
world/gnosis_extra.py) and MOBS (same schema as EXTRA_NEWBIE_MOBS).
Original room ids, titles, quest rooms (db_door, db_nave, db_stairs) and
original mob keys are preserved. Every exit is bidirectional.
"""

import copy

AREA = {
    "id": "dusty_belfry",
    "name": "Dusty Belfry",
    "short": "Dusty Belfry",
    "aliases": ["belfry", "dusty belfry", "tower", "19"],
    "level_band": "2-3",
    "blurb": "Leaning bell tower, spiral stairs, owl rafters, bellfounder's crypt, bats, owls, gremlins.",
    "entry": "db_door",
    "rooms": [
        # ---------------- Ground floor ----------------
        {
            "id": "db_door",
            "title": "Belfry Threshold",
            "desc": (
                "Cracked oak doors open onto spiral stairs dusted with pigeon "
                "feathers. A return portal hums by the arch (|wportal|n). A low "
                "passage south breathes cold, earthy air from the crypts."
            ),
            "exits": {"up": "db_stairs", "east": "db_nave", "west": "db_porch", "south": "db_cryptstair", "north": "db_vestry"},
            "mobs": ["belfry_bat"],
        },
        {
            "id": "db_porch",
            "title": "Leaning Porch",
            "desc": (
                "The tower leans a full degree to the west, and rainwater has "
                "pooled in the sag of the flagstones. Ivy has pried the mortar "
                "apart with the patience of a tax collector."
            ),
            "exits": {"east": "db_door", "north": "db_cloister"},
            "mobs": ["belfry_pigeon"],
        },
        {
            "id": "db_cloister",
            "title": "Ruined Cloister Walk",
            "desc": (
                "A covered walk of broken arches runs along the tower's west "
                "flank. Fallen roof slates lie in neat rows, as if someone once "
                "tried to catalogue the disaster and gave up halfway."
            ),
            "exits": {"south": "db_porch", "east": "db_vestry"},
            "mobs": ["belfry_pigeon", "tower_rat"],
        },
        {
            "id": "db_vestry",
            "title": "Sexton's Vestry",
            "desc": (
                "Cassocks hang on pegs beside a ledger of bell repairs that "
                "stops abruptly in the year the tower began to lean. A bucket "
                "of lye soap sits under the bench, recently used and still damp."
            ),
            "exits": {"south": "db_door", "west": "db_cloister", "north": "db_font", "east": "db_scriptorium"},
            "mobs": [],
        },
        {
            "id": "db_font",
            "title": "Dry Font Chapel",
            "desc": (
                "A stone font stands bone dry beneath a cracked lancet window. "
                "Someone has left a single copper coin at the bottom, either as "
                "an offering or as a very small complaint."
            ),
            "exits": {"south": "db_vestry", "southeast": "db_scriptorium"},
            "mobs": ["dust_wight"],
        },
        {
            "id": "db_scriptorium",
            "title": "Scriptorium of Hymnals",
            "desc": (
                "Shelves of warped hymnals sag under a century of damp. Mice "
                "have eaten the margins of every page that mentioned patience, "
                "which suggests a certain critical taste."
            ),
            "exits": {"west": "db_vestry", "south": "db_choir", "northwest": "db_font"},
            "mobs": ["tower_rat"],
        },
        {
            "id": "db_choir",
            "title": "Collapsed Choir Loft",
            "desc": (
                "Half the choir loft has dropped into the nave below, leaving "
                "a row of pews tilted like a queue of bored petitioners. Dust "
                "hangs in the light from a high round window."
            ),
            "exits": {"west": "db_nave", "north": "db_scriptorium"},
            "mobs": ["soot_owl"],
        },
        {
            "id": "db_nave",
            "title": "Rope Loft",
            "desc": (
                "Frayed bell ropes dangle from the dark ceiling while soot owls "
                "glare down from the crossbeams. A coil of spare rope lies by "
                "the east arch, and a trapdoor in the boards leads down."
            ),
            "exits": {"west": "db_door", "up": "db_bells", "east": "db_choir", "down": "db_cryptstair"},
            "mobs": ["soot_owl", "belfry_bat"],
        },
        # ---------------- Crypts ----------------
        {
            "id": "db_cryptstair",
            "title": "Crypt Stair",
            "desc": (
                "Worn stone steps spiral down into a chill that smells of old "
                "tallow and older stone. Names are scratched into the wall at "
                "knee height, most of them belonging to bell ringers."
            ),
            "exits": {"north": "db_door", "up": "db_nave", "down": "db_crypt"},
            "mobs": ["belfry_bat"],
        },
        {
            "id": "db_crypt",
            "title": "Bellfounder's Crypt",
            "desc": (
                "The tomb of the master who cast the tower's bells rests under "
                "a bronze effigy holding a tiny bell in each hand. The plaque "
                "boasts that he never cast a bell that cracked. The bells upstairs disagree."
            ),
            "exits": {"up": "db_cryptstair", "east": "db_ossuary", "west": "db_vault"},
            "mobs": ["dust_wight"],
        },
        {
            "id": "db_ossuary",
            "title": "Ossuary of Cracked Clappers",
            "desc": (
                "Niches of stacked bones share the walls with broken bronze "
                "clappers, laid out like relics. A bone beetle picks its way "
                "along a shelf with the air of a curator on inspection."
            ),
            "exits": {"west": "db_crypt", "south": "db_niche"},
            "mobs": ["crypt_bone_beetle", "crypt_bone_beetle"],
        },
        {
            "id": "db_niche",
            "title": "Mourning Niche",
            "desc": (
                "A narrow chapel alcove holds a stone bench and a candle stub "
                "burned down to a black coin of wax. The silence here is so "
                "complete that your own breathing sounds rude."
            ),
            "exits": {"north": "db_ossuary", "west": "db_sump"},
            "mobs": ["dust_wight"],
        },
        {
            "id": "db_sump",
            "title": "Flooded Bell Pit",
            "desc": (
                "Black water fills a round casting pit where a bell mould once "
                "stood. Something pale drifts just below the surface, and the "
                "smell suggests it has been there since the last flood."
            ),
            "exits": {"north": "db_vault", "east": "db_niche"},
            "mobs": ["bell_pit_slime"],
        },
        {
            "id": "db_vault",
            "title": "Rope Vault",
            "desc": (
                "Coils of bell rope, some thick as a man's wrist, hang from "
                "iron hooks along the vaulted ceiling. Rats have nested in the "
                "oldest coils and resent visitors with small, sharp opinions."
            ),
            "exits": {"east": "db_crypt", "south": "db_sump"},
            "mobs": ["tower_rat", "tower_rat"],
        },
        # ---------------- Spiral stairs ----------------
        {
            "id": "db_stairs",
            "title": "Chalk Gargoyle Ledge",
            "desc": (
                "Narrow arrow slits let cold wind whistle past a graffiti-scrawled "
                "stone plaque and irritable chalk gargoyles. The spiral stair "
                "continues west around the tower's inner wall."
            ),
            "exits": {"down": "db_door", "east": "db_bells", "west": "db_spiral"},
            "mobs": ["chalk_gargoyle"],
        },
        {
            "id": "db_spiral",
            "title": "Lower Spiral Stair",
            "desc": (
                "The stair winds around a central stone pillar worn "
                "smooth by generations of bell ringers' shoulders. Each step "
                "is a slightly different height, a small cruelty of old masons."
            ),
            "exits": {"east": "db_stairs", "up": "db_turn"},
            "mobs": ["belfry_bat", "belfry_pigeon"],
        },
        {
            "id": "db_turn",
            "title": "Mid Spiral Turn",
            "desc": (
                "The stair pauses at a half landing where a slit window frames "
                "the rooftops below. A chalk arrow on the wall points up, and "
                "a second, ruder arrow points at whoever drew the first."
            ),
            "exits": {"down": "db_spiral", "up": "db_landing", "north": "db_alcove"},
            "mobs": ["belfry_bat"],
        },
        {
            "id": "db_alcove",
            "title": "Gargoyle Alcove",
            "desc": (
                "Three stone gargoyles crouch in a recess above the stair, "
                "their mouths open as rain spouts. One of them has a pigeon "
                "nest in its jaws and looks thoroughly humiliated."
            ),
            "exits": {"south": "db_turn"},
            "mobs": ["chalk_gargoyle", "belfry_pigeon"],
        },
        {
            "id": "db_landing",
            "title": "Bellringer's Landing",
            "desc": (
                "A wooden landing creaks underfoot, hung with a duty roster "
                "listing ringers who have not reported for work in eighty years. "
                "A ladder climbs north toward the crown of the tower."
            ),
            "exits": {"down": "db_turn", "north": "db_crown"},
            "mobs": ["bell_gremlin"],
        },
        # ---------------- Bell chamber and upper tower ----------------
        {
            "id": "db_bells",
            "title": "Cracked Bell Chamber",
            "desc": (
                "Three green-patina bronze bells hang overhead, ringing off-key "
                "whenever a bell gremlin kicks them. Open arches to the north "
                "and east lead onto galleries and dusty rafters."
            ),
            "exits": {"down": "db_nave", "west": "db_stairs", "north": "db_gallery", "east": "db_rafters", "up": "db_crown"},
            "mobs": ["bell_gremlin", "soot_owl"],
        },
        {
            "id": "db_gallery",
            "title": "Bell Gallery",
            "desc": (
                "A stone gallery circles the outside of the bell chamber behind "
                "a waist-high parapet. Wind tugs at your cloak, and the view "
                "stretches over fields that look much smaller than they should."
            ),
            "exits": {"south": "db_bells", "up": "db_vane", "southeast": "db_louvre"},
            "mobs": ["belfry_pigeon", "belfry_pigeon"],
        },
        {
            "id": "db_rafters",
            "title": "Lower Rafters",
            "desc": (
                "Heavy oak beams cross above the bell chamber, furred with "
                "cobwebs and owl pellets. The planks are grey with droppings, "
                "and every step raises a small, indignant cloud of dust."
            ),
            "exits": {"west": "db_bells", "up": "db_crossbeam", "east": "db_louvre"},
            "mobs": ["soot_owl", "tower_rat"],
        },
        {
            "id": "db_crossbeam",
            "title": "Owl Crossbeam",
            "desc": (
                "A single broad beam spans the tower, polished by owl talons "
                "along its upper edge. Below, the bells hang like sleeping "
                "bronze fruit, and the floor is a long way down."
            ),
            "exits": {"down": "db_rafters", "east": "db_nest"},
            "mobs": ["soot_owl", "soot_owl"],
        },
        {
            "id": "db_nest",
            "title": "Soot Nest",
            "desc": (
                "A sprawling nest of twigs, rope ends, and stolen ribbons fills "
                "the corner where two beams meet. Shiny buttons and a brass "
                "thimble are tucked into the lining like treasure."
            ),
            "exits": {"west": "db_crossbeam", "south": "db_louvre", "up": "db_clock"},
            "mobs": ["soot_owl", "belfry_bat"],
        },
        {
            "id": "db_louvre",
            "title": "Slatted Louvre",
            "desc": (
                "Angled wooden slats cover the tower's sound windows, letting "
                "the bells be heard for miles while keeping out most of the "
                "rain. Pigeons squeeze through anyway, out of spite."
            ),
            "exits": {"west": "db_rafters", "north": "db_nest", "northwest": "db_gallery"},
            "mobs": ["belfry_pigeon"],
        },
        {
            "id": "db_crown",
            "title": "Open Belfry Crown",
            "desc": (
                "The top of the tower opens to the sky through a ring of stone "
                "arches. The wind is loud enough to steal words from your mouth, "
                "and the bells below hum faintly even when nothing touches them."
            ),
            "exits": {"down": "db_bells", "south": "db_landing", "north": "db_vane", "east": "db_clock"},
            "mobs": ["bell_gremlin", "storm_jackdaw"],
        },
        {
            "id": "db_vane",
            "title": "Weathervane Walk",
            "desc": (
                "A narrow stone walk rings the tower's peak beneath a rusted "
                "iron rooster that has pointed firmly east for as long as "
                "anyone remembers. Jackdaws argue over the best perch."
            ),
            "exits": {"south": "db_crown", "down": "db_gallery"},
            "mobs": ["storm_jackdaw", "storm_jackdaw"],
        },
        {
            "id": "db_clock",
            "title": "Stopped Clock Alcove",
            "desc": (
                "A clock face stares out over the town with both hands frozen "
                "at a quarter past three. Behind it, gears the size of cartwheels "
                "sit locked with rust, and gremlins have chalked rude sums on the casing."
            ),
            "exits": {"west": "db_crown", "down": "db_nest"},
            "mobs": ["bell_gremlin", "clockwork_bell_sprite"],
        },
    ],
}

MOBS = {
    "belfry_bat": {
        "key": "belfry bat",
        "short": "belfry bat",
        "aliases": ["bat", "belfry"],
        "level": 2, "hp": 28, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "swoops at", "weight_kg": 0.9,
        "sentient": False, "anatomy": "avian",
        "desc": "A leathery 45 cm tower bat hanging upside down and shrieking.",
    },
    "soot_owl": {
        "key": "soot owl",
        "short": "soot owl",
        "aliases": ["owl", "soot"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "rakes", "weight_kg": 2.4,
        "sentient": False, "anatomy": "avian",
        "desc": "A grey-feathered 52 cm barn owl rotating its head at an unsettling angle.",
    },
    "chalk_gargoyle": {
        "key": "chalk gargoyle",
        "short": "chalk gargoyle",
        "aliases": ["gargoyle", "chalk"],
        "level": 3, "hp": 46, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "claws", "weight_kg": 28.0,
        "sentient": False, "anatomy": "construct",
        "desc": "A chipped 90 cm limestone imp that hops off its ledge to bite.",
    },
    "bell_gremlin": {
        "key": "bell gremlin",
        "short": "bell gremlin",
        "aliases": ["gremlin", "bell"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "whacks", "weight_kg": 18.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A lanky 95 cm belfry pest swinging a stolen bronze clapper.",
    },
    "belfry_pigeon": {
        "key": "belfry pigeon",
        "short": "belfry pigeon",
        "aliases": ["pigeon", "bird"],
        "level": 2, "hp": 26, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "pecks", "weight_kg": 0.5,
        "sentient": False, "anatomy": "avian",
        "desc": "A plump 34 cm pigeon grey with tower dust, guarding a nest of stolen twine.",
    },
    "tower_rat": {
        "key": "tower rat",
        "short": "tower rat",
        "aliases": ["rat", "tower"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "bites", "weight_kg": 0.7,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A lean 38 cm rat that has grown fat on candle tallow and hymn margins.",
    },
    "dust_wight": {
        "key": "dust wight",
        "short": "dust wight",
        "aliases": ["wight", "dust"],
        "level": 3, "hp": 42, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "chills", "weight_kg": 3.0,
        "sentient": False, "anatomy": "spectral",
        "desc": "A grey 1.7 m haze in the shape of a long-dead sexton, still clutching a ring of keys.",
    },
    "crypt_bone_beetle": {
        "key": "crypt bone beetle",
        "short": "crypt bone beetle",
        "aliases": ["beetle", "bone beetle", "crypt"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "pinches", "weight_kg": 1.5,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A pale 24 cm beetle with a shell like polished ivory, fond of old bones.",
    },
    "bell_pit_slime": {
        "key": "bell pit slime",
        "short": "bell pit slime",
        "aliases": ["slime", "pit slime", "ooze"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "engulfs", "weight_kg": 12.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A murky 70 cm ooze risen from the flooded casting pit, flecked with bronze flakes.",
    },
    "storm_jackdaw": {
        "key": "storm jackdaw",
        "short": "storm jackdaw",
        "aliases": ["jackdaw", "daw", "storm"],
        "level": 3, "hp": 36, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "dives at", "weight_kg": 0.3,
        "sentient": False, "anatomy": "avian",
        "desc": "A sleek 36 cm black jackdaw with silver eyes, nesting high on the windy crown.",
    },
    "clockwork_bell_sprite": {
        "key": "clockwork bell sprite",
        "short": "clockwork bell sprite",
        "aliases": ["sprite", "clockwork", "automaton"],
        "level": 3, "hp": 48, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "clangs at", "weight_kg": 9.0,
        "sentient": False, "anatomy": "construct",
        "desc": "A 60 cm brass automaton built to strike the clock bell, now striking anything that moves.",
    },
}
