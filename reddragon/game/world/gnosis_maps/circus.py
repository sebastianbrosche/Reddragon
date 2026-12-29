"""Expanded Circus map (HOLM newbie area 9).

Isolated data module. Exports AREA and MOBS in the same schema as
world.gnosis.NEWBIE_AREAS / NEWBIE_MOBS. Not wired in yet.
"""

MOBS = {
    # Original species
    "circus_flea": {
        "key": "performing flea",
        "short": "performing flea",
        "aliases": ["flea"],
        "level": 1, "hp": 22, "dmg_min": 1, "dmg_max": 3, "xp": 128,
        "attack": "bites", "weight_kg": 0.7,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A 20 cm flea wearing a tiny paper ruff and hopping 2 m at a time.",
    },
    "sawdust_rat": {
        "key": "sawdust rat",
        "short": "sawdust rat",
        "aliases": ["rat"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "gnaws", "weight_kg": 1.3,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A bold circus rat dusted in ring sawdust and living off dropped popcorn.",
    },
    "juggling_imp": {
        "key": "juggling imp",
        "short": "juggling imp",
        "aliases": ["imp", "juggler"],
        "level": 3, "hp": 50, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "pelts", "weight_kg": 22.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A soot-faced 90 cm imp juggling three dull wooden pins and aiming the fourth at you.",
    },
    # New species
    "circus_monkey": {
        "key": "trained circus monkey",
        "short": "circus monkey",
        "aliases": ["monkey"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "throws peanuts at", "weight_kg": 6.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A 50 cm monkey in a red fez, trained to collect coins and unwilling to give them back.",
    },
    "sulking_clown": {
        "key": "sulking clown",
        "short": "sulking clown",
        "aliases": ["clown"],
        "level": 2, "hp": 40, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "honks a horn at", "weight_kg": 70.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A clown with smeared white paint and a brass horn, sulking because nobody laughed at the bucket routine.",
    },
    "strongman_imp": {
        "key": "strongman imp",
        "short": "strongman imp",
        "aliases": ["imp", "strongman"],
        "level": 3, "hp": 58, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "swings a dumbbell at", "weight_kg": 45.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A squat 1.1 m imp in a striped leotard lifting a painted dumbbell marked 200 kg, which weighs 4 kg.",
    },
    "knife_thrower_imp": {
        "key": "knife thrower imp",
        "short": "knife thrower",
        "aliases": ["imp", "thrower", "knife thrower"],
        "level": 3, "hp": 48, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "hurls a knife at", "weight_kg": 24.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A lean imp with a bandolier of dull knives and a painted target board full of misses.",
    },
    "menagerie_hyena": {
        "key": "menagerie hyena",
        "short": "hyena",
        "aliases": ["hyena"],
        "level": 3, "hp": 52, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "snaps at", "weight_kg": 55.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A spotted hyena that escaped its cage and now laughs at the audience from the shadows.",
    },
    "dancing_bear_cub": {
        "key": "dancing bear cub",
        "short": "bear cub",
        "aliases": ["bear", "cub"],
        "level": 3, "hp": 56, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "swats", "weight_kg": 60.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A young brown bear in a tiny vest, swaying on its hind legs and hoping for honey.",
    },
    "tent_pole_bat": {
        "key": "tent pole bat",
        "short": "tent bat",
        "aliases": ["bat"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "swoops at", "weight_kg": 0.8,
        "sentient": False, "anatomy": "avian",
        "desc": "A small bat hanging from the rigging ropes, startled awake by every drum roll.",
    },
    "popcorn_pigeon": {
        "key": "popcorn pigeon",
        "short": "popcorn pigeon",
        "aliases": ["pigeon", "bird"],
        "level": 1, "hp": 20, "dmg_min": 1, "dmg_max": 3, "xp": 123,
        "attack": "pecks", "weight_kg": 0.4,
        "sentient": False, "anatomy": "avian",
        "desc": "A fat pigeon waddling through spilled popcorn, too round to fly far and too greedy to try.",
    },
    "ring_snake": {
        "key": "performer's ring snake",
        "short": "ring snake",
        "aliases": ["snake", "python"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "coils around", "weight_kg": 14.0,
        "sentient": False, "anatomy": "serpent",
        "desc": "A 3 m patterned snake that slipped out of its wicker basket and is enjoying the freedom.",
    },
    "greasepaint_ooze": {
        "key": "greasepaint ooze",
        "short": "greasepaint ooze",
        "aliases": ["ooze", "greasepaint", "slime"],
        "level": 2, "hp": 38, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "smears", "weight_kg": 9.0,
        "sentient": False, "anatomy": "amorphous",
        "desc": "A blob of melted white and red greasepaint that crawled out of a makeup tin and wants a face.",
    },
    "puppet_marionette": {
        "key": "runaway marionette",
        "short": "marionette",
        "aliases": ["puppet", "marionette"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "clacks at", "weight_kg": 3.0,
        "sentient": False, "anatomy": "construct",
        "desc": "A wooden marionette whose strings trail loose behind it, dancing badly and hitting hard.",
    },
    "fortune_teller_spider": {
        "key": "fortune teller spider",
        "short": "fortune spider",
        "aliases": ["spider"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "bites", "weight_kg": 1.7,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A 25 cm spider living in the folds of a fortune teller's tent, spinning webs shaped like bad omens.",
    },
}


def _r(rid, title, desc, exits, mobs):
    return {"id": rid, "title": title, "desc": desc, "exits": exits, "mobs": mobs}


AREA = {
    "id": "circus",
    "name": "Circus",
    "short": "Circus",
    "aliases": ["circus", "big top", "tent", "9"],
    "level_band": "1-3",
    "blurb": "Tattered striped canvas, fleas, juggling imps.",
    "entry": "ci_gate",
    "rooms": [
        _r("ci_gate", "Circus Midway",
           "Faded red-and-cream pennants sag above trampled sawdust and "
           "unattended ticket booths. A return portal glows beside the "
           "turnstile (type |wportal|n to return to Gnosis).",
           {"north": "ci_ring", "east": "ci_wagons", "west": "ci_sideshow", "south": "ci_ticket"},
           ["circus_flea"]),
        _r("ci_ring", "Sawdust Center Ring",
           "A 12 m painted wood curb encircles deep sawdust beneath a "
           "patched canvas dome.",
           {"south": "ci_gate", "east": "ci_backstage", "west": "ci_bleachers",
            "north": "ci_bandstand", "up": "ci_rigging"},
           ["juggling_imp"]),
        _r("ci_wagons", "Painted Caravan Row",
           "Creaking wooden wagons lean on chocked wheels while bold rats "
           "raid the popcorn bins.",
           {"west": "ci_gate", "north": "ci_backstage", "east": "ci_stables", "south": "ci_cookfire"},
           ["sawdust_rat"]),
        _r("ci_backstage", "Prop Tent",
           "Wooden juggling pins, ripped hoops, and tin megaphones pile "
           "around a sputtering lantern.",
           {"west": "ci_ring", "south": "ci_wagons", "east": "ci_costume", "north": "ci_tunnel"},
           ["circus_flea", "sawdust_rat"]),
        _r("ci_ticket", "Ticket Booth Row",
           "Two ticket booths stand with their shutters half closed. A "
           "price board lists ADULTS, CHILDREN, and THINGS WITH HORNS, "
           "each crossed out and rewritten higher.",
           {"north": "ci_gate", "west": "ci_fortune", "east": "ci_cookfire"},
           ["popcorn_pigeon"]),
        _r("ci_sideshow", "Side-Show Stalls",
           "Canvas stalls line the west midway, each promising wonders: "
           "the smallest giant, the politest snake, and a mirror that "
           "shows you as you were last Tuesday.",
           {"east": "ci_gate", "north": "ci_clown_alley", "south": "ci_fortune", "west": "ci_oddities"},
           ["circus_monkey", "circus_flea"]),
        _r("ci_oddities", "Oddities Tent",
           "Jars of cloudy liquid line plank shelves, holding things with "
           "too many fins or not enough heads. A sign asks visitors not "
           "to tap the glass. The things inside tap back.",
           {"east": "ci_sideshow"},
           ["puppet_marionette"]),
        _r("ci_fortune", "Fortune Teller's Tent",
           "Purple drapes close around a small round table and a crystal "
           "ball the size of a melon. Tarot cards lie face down, and the "
           "chair opposite is pulled out, waiting.",
           {"north": "ci_sideshow", "east": "ci_ticket", "west": "ci_mirror"},
           ["fortune_teller_spider"]),
        _r("ci_mirror", "Hall of Mirrors",
           "Tall mirrors lean at odd angles in a narrow tent. Your "
           "reflection stretches, squashes, and in one glass appears to "
           "be walking away without you.",
           {"east": "ci_fortune"},
           ["greasepaint_ooze"]),
        _r("ci_clown_alley", "Clown Alley",
           "A muddy lane behind the side-shows where clowns practise "
           "pratfalls on a mattress. Buckets, pies, and a single enormous "
           "shoe lie scattered in the order they were thrown.",
           {"south": "ci_sideshow", "north": "ci_bleachers"},
           ["sulking_clown"]),
        _r("ci_bleachers", "West Bleachers",
           "Tiered wooden benches rise along the west side of the ring. "
           "Peanut shells crunch underfoot, and a forgotten parasol leans "
           "against the rail like a tired spectator.",
           {"south": "ci_clown_alley", "east": "ci_ring", "north": "ci_banner"},
           ["popcorn_pigeon", "sawdust_rat"]),
        _r("ci_banner", "Banner Pole Base",
           "The base of the great centre pole is wrapped in guy ropes and "
           "faded banners. Iron pegs as long as your arm pin the canvas "
           "to the ground, and one peg is missing.",
           {"south": "ci_bleachers", "east": "ci_bandstand"},
           ["tent_pole_bat"]),
        _r("ci_bandstand", "Bandstand Platform",
           "A raised platform holds a dented tuba, a drum with a split "
           "skin, and three music stands. The sheet music is upside down, "
           "which explains a great deal about the last performance.",
           {"south": "ci_ring", "west": "ci_banner", "east": "ci_tunnel"},
           ["juggling_imp", "circus_monkey"]),
        _r("ci_tunnel", "Performers' Tunnel",
           "A canvas tunnel leads from backstage toward the ring, hung "
           "with spare costumes and a cracked hand mirror. The floor "
           "slopes to a trapdoor used for surprise entrances.",
           {"south": "ci_backstage", "west": "ci_bandstand", "east": "ci_rope_store", "down": "ci_pit"},
           ["sulking_clown", "sawdust_rat"]),
        _r("ci_pit", "Under-Ring Pit",
           "A low space beneath the ring floor, braced with timber posts. "
           "Springs, pulleys, and a painted trapdoor mechanism crowd the "
           "dark, smelling of oil and old sawdust.",
           {"up": "ci_tunnel", "east": "ci_lost_found"},
           ["sawdust_rat", "circus_flea", "ring_snake"]),
        _r("ci_lost_found", "Lost and Found Tent",
           "Boxes of lost belongings fill a small tent: gloves, hats, a "
           "wooden leg, and forty umbrellas. A ledger records each item "
           "in handwriting that grows more puzzled down the page.",
           {"west": "ci_pit", "north": "ci_cage"},
           ["circus_monkey"]),
        _r("ci_costume", "Costume Tent",
           "Racks of sequinned jackets, ruffled collars, and feathered "
           "hats crowd a tent lit by oil lamps. A dressing mirror stands "
           "in the corner, surrounded by pots of greasepaint.",
           {"west": "ci_backstage", "north": "ci_rope_store", "south": "ci_animal_tent"},
           ["greasepaint_ooze", "puppet_marionette"]),
        _r("ci_rope_store", "Rope and Rigging Store",
           "Coils of rope hang from pegs beside pulleys, stakes, and a "
           "spare trapeze bar. A rope ladder climbs through a slit in the "
           "canvas toward the high rigging.",
           {"south": "ci_costume", "west": "ci_tunnel", "up": "ci_highwire"},
           ["strongman_imp"]),
        _r("ci_animal_tent", "Animal Tent",
           "Straw covers the floor between empty cages and water troughs. "
           "A painted sign promises EXOTIC BEASTS, and a smaller sign "
           "underneath admits MOSTLY GOATS.",
           {"north": "ci_costume", "south": "ci_stables"},
           ["dancing_bear_cub"]),
        _r("ci_cage", "Hyena Cage",
           "A heavy iron cage stands with its door bent outward. Gnawed "
           "bones and clumps of spotted fur cover the straw inside, and "
           "the lock lies on the ground, chewed.",
           {"west": "ci_stables", "south": "ci_lost_found"},
           ["menagerie_hyena"]),
        _r("ci_stables", "Circus Stables",
           "Stalls of rough planks shelter tired ponies and one very "
           "large goat wearing a plume. Hay bales stack against the back "
           "wall, and harness bells hang from nails.",
           {"west": "ci_wagons", "north": "ci_animal_tent", "east": "ci_cage"},
           ["dancing_bear_cub", "sawdust_rat"]),
        _r("ci_cookfire", "Cookfire and Mess Tent",
           "A black iron pot bubbles over a cookfire beside long trestle "
           "tables. Tin plates stack in a crate, and the smell of stew "
           "competes bravely with the smell of animals.",
           {"north": "ci_wagons", "west": "ci_ticket"},
           ["popcorn_pigeon", "knife_thrower_imp"]),
        _r("ci_rigging", "Lower Rigging Platform",
           "A wooden platform lashed to the centre pole, 6 m above the "
           "ring. Ropes run in every direction, and the sawdust below "
           "looks much smaller and much harder than it did.",
           {"down": "ci_ring", "north": "ci_catwalk"},
           ["tent_pole_bat", "juggling_imp"]),
        _r("ci_catwalk", "Rigging Catwalk",
           "A narrow plank catwalk runs along the rigging beneath the "
           "canvas dome. Safety ropes hang at waist height, frayed but "
           "still tied, which is the circus way.",
           {"south": "ci_rigging", "east": "ci_trapeze", "west": "ci_highwire"},
           ["tent_pole_bat"]),
        _r("ci_trapeze", "Trapeze Platform",
           "A small platform at the east end of the catwalk holds two "
           "trapeze bars on long ropes. One swings gently, pushed by "
           "nothing you can see.",
           {"west": "ci_catwalk"},
           ["circus_monkey", "tent_pole_bat"]),
        _r("ci_highwire", "Highwire Anchor",
           "A taut wire stretches from this anchor across the dome to the "
           "far pole. A balance pole rests against the post, and chalk "
           "dust whitens the boards where performers waited their turn.",
           {"east": "ci_catwalk", "down": "ci_rope_store"},
           ["knife_thrower_imp"]),
    ],
}
