"""
HOLM Cockroach Lair: the subterranean tunnels beneath Valenholm's cellars.

Twelve interconnected rooms inspired by the Maggot Lair of Diablo II. Most
tunnels are single file (width_m 0.9, ceiling_m 1.6, enclosure "tunnel"),
where a party marches in single-file order, Whirlwind and huge blades scrape
the walls, and a Fireball rebounds off the masonry onto the caster and the
whole party. The tunnels open into the Brood Queen's Chamber (width_m 6.0,
ceiling_m 4.5, enclosure "enclosed").

Cockroaches here can never be fully wiped out by blades alone. Cracks in the
masonry hide clutches that repopulate the lair unless a flushing skill
(smoke, boiling lye or alchemical flush) drives them out.

Every room carries Room Geometry tags and Sensory Combat tags. This module is
pure content: importing it does not touch the database and it is not wired
into the live world yet. ENTRANCES lists the proposed links.
"""

AREA_ID = "cockroach_lair"
AREA_NAME = "The Cockroach Lair beneath Valenholm"
TAG = "roach_id"
MONSTER_TAG = "roach_monster"
LOOT_TAG = "roach_loot"

OPPOSITE = {
    "north": "south", "south": "north", "east": "west", "west": "east",
    "northeast": "southwest", "southwest": "northeast",
    "northwest": "southeast", "southeast": "northwest",
    "up": "down", "down": "up", "in": "out", "out": "in",
}

EXIT_ALIASES = {
    "north": ["n"], "south": ["s"], "east": ["e"], "west": ["w"],
    "northeast": ["ne"], "northwest": ["nw"], "southeast": ["se"], "southwest": ["sw"],
    "up": ["u"], "down": ["d"], "in": ["enter"], "out": ["o", "leave"],
}

ENTRANCES = [
    {
        "illium_room": "landmark_gsp",
        "illium_title": "The Tarred Kettle",
        "direction": "down",
        "area_room": "ck_spoon_cellar",
        "return_direction": "up",
        "sentence": "Behind the kitchen of the Tarred Kettle, a warped trapdoor opens onto a ladder down into the inn's cellar, and a sour, oily smell rises from below.",
    },
    {
        "undercroft_room": "uc_sump",
        "undercroft_title": "Alchemist's Forgotten Sump",
        "direction": "east",
        "area_room": "ck_sump_crack",
        "return_direction": "west",
        "optional": True,
        "sentence": "A jagged crack splits the sump wall at floor level, just wide enough to squeeze through, and something skitters away on the far side.",
    },
]

# Combat rules implied by the geometry tags, for the future geometry engine.
GEOMETRY_RULES = {
    "tunnel": {
        "single_file": True,
        "whirlwind": "fails",
        "huge_blades": "heavy penalty",
        "thrusts_and_bows": "favoured",
        "fireball": "backblast: rebounds onto caster and party",
        "tactical_strip": True,
    },
    "enclosed": {
        "single_file": False,
        "fireball": "backblast in small enclosed rooms; the Brood Queen's Chamber is large enough to be safe",
    },
    "tight": {"single_file": False, "whirlwind": "penalised"},
    "open": {},
}

FLUSHING = {
    "methods": ["smoke", "boiling lye", "alchemical flush"],
    "skill_status": "planned for Reboot 3 (Beneath the Cobbles)",
    "rule": "Blades kill roaches but never the cracks. A flushed crack stays quiet until the next reboot or a set respawn window.",
}


def _room(rid, title, desc, exits, width_m, ceiling_m, enclosure,
          sound_mask=None, sight_mask=None, noise="quiet", visibility="dark",
          terrain="tunnel", ambient=None, details=None, hooks=None, cracks=0):
    single_file = enclosure == "tunnel" and width_m <= 1.0
    return {
        "id": rid,
        "title": title,
        "desc": desc,
        "exits": exits,
        "width_m": width_m,
        "ceiling_m": ceiling_m,
        "enclosure": enclosure,
        "single_file": single_file,
        "sound_mask": sound_mask,
        "sight_mask": sight_mask,
        "noise": noise,
        "visibility": visibility,
        "terrain": terrain,
        "ambient": ambient or [],
        "details": details or {},
        "hooks": hooks or [],
        "cracks": cracks,
    }


_TUNNEL_WARN = "The tunnel is barely 0.9 m wide and the ceiling hangs at 1.6 m, so anyone taller must stoop, and a party can only move through single file."

ROOMS = [
    _room(
        "ck_spoon_cellar", "Cellar of the Tarred Kettle",
        "The cellar beneath the Tarred Kettle is a low vault of damp brick, stacked with ale kegs, sacks of onions and wheels of hard cheese wrapped in cloth. The innkeeper has chalked angry tallies on one wall, counting sacks lost to vermin. Droppings litter the floor like black seeds, and a gnawed hole gapes at the base of the north wall, ringed with greasy smears. The cellar is about 5 m wide with a ceiling just over 2 m high. A ladder climbs up to the kitchen, and the gnawed hole leads north into the Gnawed Cellar Drain.",
        {"up": "landmark_gsp", "north": "ck_drain"},
        5.0, 2.2, "enclosed", noise="quiet", visibility="dim", terrain="cellar",
        ambient=[
            "Something scratches behind the ale kegs and falls silent.",
            "A sack of onions shifts slightly, though no one touched it.",
        ],
        details={"tallies": "Chalk tallies on the wall, each bundle of five marking another sack lost."},
        hooks=["quest_giver_greasy_spoon", "flush_tutorial"],
        cracks=1,
    ),
    _room(
        "ck_drain", "Gnawed Cellar Drain",
        "Beyond the gnawed hole the brickwork gives way to an old drainage tunnel that once carried kitchen waste down toward the cisterns. The drain closes in around the shoulders, and the roof dips low enough that taller folk walk bent, one behind the other. The floor is slick with grease and stagnant water, and the walls are polished dark by countless armoured bodies squeezing past. A dry, rustling whisper of legs on stone follows you from behind. The cellar lies south, and the drain continues north into darkness.",
        {"south": "ck_spoon_cellar", "north": "ck_crawl"},
        0.9, 1.6, "tunnel", sight_mask="darkness", noise="quiet", visibility="dark",
        ambient=[
            "A dry rustle of legs whispers along the walls.",
            "Greasy water soaks through your boots.",
        ],
        hooks=["single_file_intro"],
        cracks=2,
    ),
    _room(
        "ck_crawl", "Crooked Masonry Crawl",
        "The drain bends sharply here, and the old masons' work has cracked and settled so that the tunnel leans to one side. The leaning walls press close on either side, and the cracked roof forces anyone tall to duck beneath the hanging roots. Roots from the streets above have pushed through the mortar and hang like pale threads, and egg cases the size of beans cling to them in neat rows. The air is warm and stale, thick with a sweet, oily stink. The drain lies south, and the crawl continues north.",
        {"south": "ck_drain", "north": "ck_junction"},
        0.9, 1.6, "tunnel", sight_mask="darkness",
        ambient=[
            "Pale roots brush your face in the dark.",
            "An egg case splits with a tiny wet click.",
        ],
        details={"egg cases": "Small brown egg cases, each holding a clutch of pale young."},
        hooks=["flushable_egg_cases"],
        cracks=3,
    ),
    _room(
        "ck_sump_crack", "Crack behind the Alchemist's Sump",
        "This cramped pocket behind the cracked wall of the alchemist's sump is littered with broken glass and crusted residue from old experiments. Broken glass crunches underfoot in a pocket too narrow for two to stand abreast, and the ceiling sags over the rubble. Strange stains glow faintly green on the stones, and the roaches here are larger and glossier than those near the inn, as if the old alchemy fed them. The crack west leads back out to the sump, and a low passage runs east into the Skittering Junction.",
        {"west": "uc_sump", "east": "ck_junction"},
        0.9, 1.6, "tunnel", sight_mask="darkness",
        ambient=["Glass crunches underfoot.", "A faint green glow pulses on the stained stones."],
        details={"stains": "Alchemical residue, glowing faintly green. It smells sharp and bitter."},
        hooks=["optional_undercroft_link", "alchemical_flush_recipe_hint"],
        cracks=2,
    ),
    _room(
        "ck_junction", "Skittering Junction",
        "Three drainage tunnels meet in a slightly wider knot of brickwork where the ceiling rises just enough to stand almost straight. " + "The junction is about 1.8 m across and 1.9 m high, a brief relief after the crawl, though still too cramped for a sweeping blow." + " The floor is alive with movement: roaches pour from one tunnel and vanish into another, brushing past boots without fear. The crawl lies south, a passage runs west toward the sump, the Larva Gallery opens east, and the tunnel north leads deeper toward the egg chambers.",
        {"south": "ck_crawl", "west": "ck_sump_crack", "east": "ck_larva_gallery", "north": "ck_egg_warren"},
        1.8, 1.9, "tight", sight_mask="darkness", noise="moderate",
        ambient=[
            "Roaches stream across the floor in a living carpet and vanish into the tunnels.",
            "The skittering swells and fades like surf.",
        ],
        hooks=["tunnel_skitterer_patrol"],
        cracks=2,
    ),
    _room(
        "ck_larva_gallery", "Larva Gallery",
        "The eastern tunnel widens into a gallery whose walls are lined with soft, pulsing sacs of pale larvae. Even here the gallery keeps its low roof, and the larva sacs hang down far enough to brush against a bowed head. The larvae writhe against their translucent skins, and a faint clicking comes from all around as they feed on the mould. The floor is carpeted with shed husks that crunch underfoot. The junction lies west, and a passage north leads to the Midden of Shed Husks.",
        {"west": "ck_junction", "north": "ck_midden"},
        0.9, 1.6, "tunnel", sight_mask="darkness",
        ambient=[
            "Larvae writhe inside their pale sacs.",
            "Shed husks crunch underfoot.",
        ],
        details={"sacs": "Translucent sacs of larvae, warm to the touch."},
        hooks=["larva_cull", "flushable_larvae"],
        cracks=3,
    ),
    _room(
        "ck_midden", "Midden of Shed Husks",
        "The roaches have piled their shed skins and the bones of their meals into a midden at the end of this passage. The passage ends in a heap that leaves little room to turn around, and the roof stays low over the midden. Among the husks glitter small things the vermin dragged down from the cellars: coins, buttons, a silver spoon, a brass key. The stink is overpowering. The only way out is south, back to the Larva Gallery.",
        {"south": "ck_larva_gallery"},
        0.9, 1.6, "tunnel", sight_mask="darkness",
        ambient=["The midden shifts as something burrows beneath the husks."],
        details={"midden": "A heap of husks, bones and stolen trinkets."},
        hooks=["midden_treasure", "stolen_silver_spoon"],
        cracks=2,
    ),
    _room(
        "ck_egg_warren", "Egg Clutch Warren",
        "The northern tunnel is choked with egg clutches, great leathery cases stacked along the walls and glued to the ceiling with hardened foam. Egg cases crowd the walls until the way through is a winding gap, and the roof hangs low with glued foam. Some cases have split open, and pale young spill out and scatter into the cracks. The warmth here is noticeable, and the sweet, oily stink is strong enough to taste. The junction lies south, a side passage runs east to the Spitter's Crevice, and the warren continues north.",
        {"south": "ck_junction", "east": "ck_spitter_crevice", "north": "ck_chitin_hall"},
        0.9, 1.6, "tunnel", sight_mask="darkness",
        ambient=[
            "Pale young spill from a split egg case and scatter into the cracks.",
            "The egg cases tick softly as the young inside shift.",
        ],
        details={"clutches": "Leathery egg clutches, each as long as a forearm."},
        hooks=["egg_sac_guardian_spawn", "flush_the_clutches_quest"],
        cracks=4,
    ),
    _room(
        "ck_spitter_crevice", "Spitter's Crevice",
        "A narrow side passage ends in a crevice where the brick has split and sagged, forming a cramped den. The den narrows toward the split brick at its end, and the sagging roof scrapes at helmets. The walls are streaked with dark, caustic stains that smoke faintly, and the stones are pitted where something has spat acid again and again. The only way out is west, back to the Egg Clutch Warren.",
        {"west": "ck_egg_warren"},
        0.9, 1.6, "tunnel", sight_mask="darkness",
        ambient=["A drop of acid hisses on the stone.", "Something clicks its jaws in the crevice."],
        details={"stains": "Caustic streaks that smoke faintly and sting the eyes."},
        hooks=["chitin_spitter_den", "acid_gland_loot"],
        cracks=2,
    ),
    _room(
        "ck_chitin_hall", "Hall of Hardened Chitin",
        "The walls of this stretch of tunnel are plated with layers of hardened chitin, shed and glued in place until the brick beneath is hidden completely. The chitin plates jut from the walls and catch on sleeves, and the roof stays low enough to make tall visitors stoop. The plating gleams dully like old tortoiseshell, and the passage rings with a hollow sound when struck. Guards of the brood patrol here, and their scraping footsteps carry far down the tunnel. The warren lies south, and the tunnel continues north toward a wider darkness.",
        {"south": "ck_egg_warren", "north": "ck_antechamber"},
        0.9, 1.6, "tunnel", sight_mask="darkness", noise="moderate",
        ambient=["Scraping footsteps echo down the plated tunnel.", "The chitin plating ticks as it cools."],
        details={"plating": "Layers of hardened chitin, strong enough to turn a blade."},
        hooks=["chitin_plate_harvest"],
        cracks=2,
    ),
    _room(
        "ck_antechamber", "Antechamber of the Brood Guard",
        "The tunnel opens into an antechamber where the brood's largest guardians keep watch before their queen. The ceiling lifts to about 2.6 m and the chamber is roughly 3 m wide, still close and oppressive but no longer single file. Broken weapons and gnawed shields lie scattered among the husks, trophies of earlier delvers. A great arch of chitin-plated stone opens north into the Brood Queen's Chamber, and the Hall of Hardened Chitin leads south.",
        {"south": "ck_chitin_hall", "north": "ck_queen"},
        3.0, 2.6, "enclosed", sight_mask="darkness", visibility="dim", terrain="chamber",
        ambient=[
            "A heavy scraping comes from beyond the northern arch.",
            "Gnawed shields rattle as something brushes past them.",
        ],
        details={"shields": "Gnawed shields bearing the marks of the city watch and several adventuring companies."},
        hooks=["egg_sac_guardian_spawn", "fallen_delvers_loot"],
        cracks=1,
    ),
    _room(
        "ck_queen", "Brood Queen's Chamber",
        "The tunnels end in a vast vaulted chamber deep beneath Valenholm, its ceiling lost in darkness high above. The floor is a heaving carpet of roaches, and at the centre reclines the Brood Queen, a bloated horror of glistening chitin and pulsing egg sacs, attended by her guardians. Pillars of old masonry rise around her, crusted with clutches, and the air throbs with a deep, rhythmic clicking. The chamber is about 6 m wide and 4.5 m high, wide enough at last to swing a great blade or stand shoulder to shoulder. The Antechamber of the Brood Guard lies south.",
        {"south": "ck_antechamber"},
        6.0, 4.5, "enclosed", noise="loud", visibility="dim", terrain="chamber",
        ambient=[
            "The deep, rhythmic clicking of the brood throbs through the chamber.",
            "The carpet of roaches ripples as the Queen shifts her weight.",
            "An egg sac pulses and splits, spilling pale young onto the floor.",
        ],
        details={"pillars": "Old masonry pillars crusted with egg clutches."},
        hooks=["brood_queen_boss", "queen_egg_sac_trophy"],
        cracks=3,
    ),
]


def _monster(mid, key, short, aliases, room, level, hp, dmg, xp, attack, desc,
             loot=None, behavior=None, count=1, flags=None):
    return {
        "id": mid, "key": key, "short": short, "aliases": aliases, "room": room,
        "level": level, "hp": hp, "dmg": list(dmg), "xp": xp, "attack": attack,
        "desc": desc, "loot": loot or [], "behavior": behavior or {},
        "count": count, "flags": flags or [],
    }


MONSTERS = [
    _monster(
        "cellar_roach", "a skittering cellar roach", "skittering cellar roach",
        ["roach", "cockroach", "cellar roach", "skittering roach"],
        "ck_spoon_cellar", 2, 18, (1, 4), 18, "bites",
        "A skittering cellar roach, grown fat in the dark beneath the inn, is as long as a man's hand. Its shell is a glossy chestnut brown, and its long antennae taste the air constantly. It weighs little, but its legs are quick and its bite is sharp.",
        loot=["roach_shell"], behavior={"flees_into_cracks": True, "uneradicable": True},
        count=3, flags=["uneradicable"],
    ),
    _monster(
        "drain_roach", "a greasy drain roach", "greasy drain roach",
        ["roach", "cockroach", "drain roach", "greasy roach"],
        "ck_drain", 2, 20, (2, 4), 20, "bites",
        "A greasy drain roach squeezes along the slick wall of the drain, its shell shining with kitchen fat. It is bold in the dark and will climb a boot without hesitation.",
        loot=["roach_shell"], behavior={"flees_into_cracks": True, "uneradicable": True},
        count=3, flags=["uneradicable"],
    ),
    _monster(
        "alchemy_roach", "a green-stained roach", "green-stained roach",
        ["roach", "cockroach", "green roach", "green-stained roach"],
        "ck_sump_crack", 3, 30, (2, 5), 32, "bites",
        "A green-stained roach crawls over the broken glass behind the sump, its shell mottled with glowing alchemical residue. It is larger than its kin, and its bite leaves a bitter, burning numbness.",
        loot=["roach_shell", "glowing_residue"], behavior={"uneradicable": True, "poison": "numbness"},
        count=2, flags=["uneradicable"],
    ),
    _monster(
        "tunnel_skitterer", "a lean tunnel skitterer", "lean tunnel skitterer",
        ["skitterer", "tunnel skitterer", "lean skitterer", "roach"],
        "ck_junction", 3, 34, (3, 6), 40, "slashes",
        "A lean tunnel skitterer darts along the junction walls on long, spined legs, faster than any cellar roach. Its forelegs are edged like serrated knives, and it strikes from the dark and retreats before a blow can land.",
        loot=["skitterer_leg"], behavior={"hit_and_run": True, "fast": True},
        count=2,
    ),
    _monster(
        "crawl_skitterer", "a pale tunnel skitterer", "pale tunnel skitterer",
        ["skitterer", "tunnel skitterer", "pale skitterer"],
        "ck_crawl", 3, 32, (3, 5), 38, "slashes",
        "A pale tunnel skitterer clings to the ceiling of the crawl among the hanging roots, its colourless shell blending with the mortar. It drops onto the shoulders of anyone passing beneath.",
        loot=["skitterer_leg"], behavior={"ambush": True, "drops_from_ceiling": True},
    ),
    _monster(
        "chitin_spitter", "a bloated chitin spitter", "bloated chitin spitter",
        ["spitter", "chitin spitter", "bloated spitter"],
        "ck_spitter_crevice", 4, 48, (3, 7), 60, "spits acid at",
        "A bloated chitin spitter crouches in its crevice, its swollen abdomen pulsing with caustic fluid. Its head is armoured in thick plates, and its mouthparts drip acid that smokes where it falls.",
        loot=["acid_gland", "chitin_plate"], behavior={"ranged": True, "acid": True},
    ),
    _monster(
        "hall_spitter", "a chitin spitter", "chitin spitter",
        ["spitter", "chitin spitter"],
        "ck_chitin_hall", 4, 46, (3, 7), 58, "spits acid at",
        "A chitin spitter patrols the plated hall, its armoured head swinging from side to side. Acid glistens at its jaws, ready to spray down the narrow tunnel.",
        loot=["acid_gland"], behavior={"ranged": True, "acid": True},
    ),
    _monster(
        "larva_cluster", "a writhing larva cluster", "writhing larva cluster",
        ["larva", "larvae", "larva cluster", "cluster"],
        "ck_larva_gallery", 2, 22, (1, 3), 22, "gnaws at",
        "A writhing larva cluster spills from a split sac, dozens of pale, soft bodies twisting together. Alone each is harmless, but together they gnaw through leather and skin.",
        loot=[], behavior={"swarm": True, "uneradicable": True},
        count=2, flags=["uneradicable"],
    ),
    _monster(
        "egg_sac_guardian", "an egg-sac guardian", "egg-sac guardian",
        ["guardian", "egg-sac guardian", "egg sac guardian"],
        "ck_egg_warren", 5, 80, (5, 9), 110, "crushes",
        "An egg-sac guardian hulks in the warren, a heavy roach armoured in thick, ridged chitin. Egg cases cling to its back, and it shields the clutches with its own body, striking with crushing forelegs.",
        loot=["chitin_plate", "guardian_egg_case"], behavior={"guards": "egg clutches", "armoured": True},
        count=2,
    ),
    _monster(
        "antechamber_guardian", "a hulking egg-sac guardian", "hulking egg-sac guardian",
        ["guardian", "egg-sac guardian", "hulking guardian"],
        "ck_antechamber", 6, 96, (6, 10), 135, "crushes",
        "A hulking egg-sac guardian stands before the arch to the Queen's chamber, its ridged armour scarred by old blades. It does not retreat, and it does not tire.",
        loot=["chitin_plate", "guardian_egg_case"], behavior={"guards": "Brood Queen", "armoured": True},
        count=2,
    ),
    _monster(
        "brood_queen", "the Brood Queen", "Brood Queen",
        ["queen", "brood queen", "brood"],
        "ck_queen", 8, 260, (8, 14), 450, "crushes",
        "The Brood Queen reclines at the heart of her chamber, a bloated horror of glistening dark chitin longer than a cart. Her swollen abdomen pulses with egg sacs, and her crown of spines scrapes the pillars as she turns. Countless roaches swarm around her like a living robe, and her mandibles are large enough to shear a shield in two.",
        loot=["queen_carapace", "royal_egg_sac", "stolen_silver_spoon"],
        behavior={"boss": True, "summons": "cellar_roach", "summon_every_rounds": 3, "respawn": "next reboot"},
        flags=["boss"],
    ),
]

LOOT = {
    "roach_shell": {"key": "a glossy roach shell", "aliases": ["shell", "roach shell"], "weight": 0.05,
                    "desc": "A glossy chestnut shell, light but tough. Alchemists grind them into binding powder."},
    "glowing_residue": {"key": "a smear of glowing residue", "aliases": ["residue", "glowing residue"], "weight": 0.05,
                        "desc": "Alchemical residue that glows faintly green. A hint toward brewing an alchemical flush."},
    "skitterer_leg": {"key": "a serrated skitterer leg", "aliases": ["leg", "skitterer leg"], "weight": 0.1,
                      "desc": "A long, serrated leg from a tunnel skitterer, sharp enough to use as a crude blade."},
    "acid_gland": {"key": "a dripping acid gland", "aliases": ["gland", "acid gland"], "weight": 0.2,
                   "desc": "An acid gland from a chitin spitter, still dripping caustic fluid. Useful in alchemical recipes."},
    "chitin_plate": {"key": "a hardened chitin plate", "aliases": ["plate", "chitin plate", "chitin"], "weight": 0.9,
                     "desc": "A plate of hardened chitin, gleaming like old tortoiseshell. Armourers can shape it into light, tough plating."},
    "guardian_egg_case": {"key": "a guardian's egg case", "aliases": ["egg case", "egg", "guardian egg case"], "weight": 0.3,
                          "desc": "A leathery egg case carried on a guardian's back. Warm, and faintly pulsing."},
    "queen_carapace": {"key": "the Brood Queen's carapace", "aliases": ["carapace", "queen carapace", "queen shell"], "weight": 4.5,
                       "desc": "A great slab of the Brood Queen's carapace, dark and iridescent. A trophy worthy of a shield or breastplate."},
    "royal_egg_sac": {"key": "a royal egg sac", "aliases": ["egg sac", "royal sac", "sac"], "weight": 1.2,
                      "desc": "A royal egg sac from the Brood Queen, pulsing slowly. Quest givers pay well for proof that the Queen has fallen."},
    "stolen_silver_spoon": {"key": "a stolen silver spoon", "aliases": ["spoon", "silver spoon"], "weight": 0.1,
                            "desc": "A silver spoon engraved with the mark of the Tarred Kettle, gnawed at the handle."},
    "midden_coins": {"key": "a handful of gnawed coins", "aliases": ["coins", "gnawed coins"], "weight": 0.2,
                     "desc": "Coins dragged down from the cellars, scratched and gnawed but still spendable."},
    "brass_cellar_key": {"key": "a brass cellar key", "aliases": ["key", "brass key", "cellar key"], "weight": 0.1,
                         "desc": "A brass key from the midden, its teeth clogged with grime. It may open a locked cellar chest."},
}

QUESTS = [
    {
        "id": "q_the_greasy_spoon_infestation",
        "title": "The Tarred Kettle Infestation",
        "giver": "The cook of the Tarred Kettle",
        "start_room": "ck_spoon_cellar",
        "summary": "The cook has lost sack after sack of stores to the vermin below the cellar. Thin the roaches in the drain and crawl, and learn that blades alone will never end it.",
        "objectives": ["Kill 8 cellar roaches in the Gnawed Cellar Drain or Crooked Masonry Crawl", "Notice the cracks repopulating", "Report to the cook"],
        "rewards": {"xp": 150, "gold": 12, "items": []},
        "unlocks": "q_smoke_out_the_clutches",
    },
    {
        "id": "q_smoke_out_the_clutches",
        "title": "Smoke Out the Clutches",
        "giver": "The cook of the Tarred Kettle",
        "start_room": "ck_spoon_cellar",
        "summary": "The cracks keep spilling new roaches. Learn a flushing method, smoke, boiling lye or an alchemical flush, and drive the clutches out of the Crooked Masonry Crawl and the Egg Clutch Warren.",
        "objectives": ["Learn a flushing method", "Flush the cracks in the Crooked Masonry Crawl", "Flush the clutches in the Egg Clutch Warren", "Return to the cook"],
        "rewards": {"xp": 320, "gold": 35, "items": ["chitin_plate"]},
        "requires_flushing_skill": True,
    },
    {
        "id": "q_the_stolen_silver",
        "title": "The Stolen Silver",
        "giver": "The cook of the Tarred Kettle",
        "start_room": "ck_spoon_cellar",
        "summary": "The inn's silver spoons have vanished one by one. Search the Midden of Shed Husks, or take one from the Brood Queen herself.",
        "objectives": ["Find a stolen silver spoon", "Return it to the cook"],
        "rewards": {"xp": 180, "gold": 25, "items": ["brass_cellar_key"]},
    },
    {
        "id": "q_the_brood_queen",
        "title": "The Brood Queen",
        "giver": "The Valenholm city watch",
        "start_room": "ck_spoon_cellar",
        "summary": "The watch wants proof that the mother of the infestation is dead. Reach the Brood Queen's Chamber, slay her, and bring back a royal egg sac.",
        "objectives": ["Pass the Antechamber of the Brood Guard", "Slay the Brood Queen", "Bring a royal egg sac to the watch"],
        "rewards": {"xp": 700, "gold": 120, "items": ["queen_carapace"]},
        "note": "Killing the Queen thins the brood for a time, but the cracks still repopulate unless flushed.",
    },
]

GEOMETRY_CLASSES = {
    "open": "open", "tight": "tight", "enclosed": "confined", "confined": "confined", "tunnel": "tight",
}


def rooms_by_id():
    return {r["id"]: r for r in ROOMS}


def geometry_class(room):
    """Map this area's enclosure label onto the design doc classes (open, tight, confined)."""
    return GEOMETRY_CLASSES.get(room["enclosure"], room["enclosure"])


def combat_rules(room_id):
    """Geometry rules that apply in a room."""
    room = rooms_by_id()[room_id]
    rules = dict(GEOMETRY_RULES.get(room["enclosure"], {}))
    rules["single_file"] = room["single_file"]
    if room["id"] == "ck_queen":
        rules["fireball"] = "safe: the chamber is large enough"
    return rules


def validate():
    """Offline validation. Returns a list of problems (empty means clean)."""
    import os
    problems = []
    rooms = rooms_by_id()
    if len(rooms) != len(ROOMS):
        problems.append("duplicate room ids")
    if not 10 <= len(ROOMS) <= 14:
        problems.append("room count %d outside 10 to 14" % len(ROOMS))
    external = {e.get("illium_room") or e.get("undercroft_room") for e in ENTRANCES}
    for r in ROOMS:
        for field in ("width_m", "ceiling_m", "enclosure", "sound_mask", "sight_mask"):
            if field not in r:
                problems.append("%s missing %s" % (r["id"], field))
        if not isinstance(r["width_m"], (int, float)) or r["width_m"] <= 0:
            problems.append("%s bad width_m" % r["id"])
        if not isinstance(r["ceiling_m"], (int, float)) or r["ceiling_m"] <= 0:
            problems.append("%s bad ceiling_m" % r["id"])
        if r["enclosure"] not in GEOMETRY_CLASSES:
            problems.append("%s unknown enclosure %s" % (r["id"], r["enclosure"]))
        for d, dest in r["exits"].items():
            if dest in external:
                back = [e for e in ENTRANCES if (e.get("illium_room") or e.get("undercroft_room")) == dest and e["area_room"] == r["id"]]
                if d not in OPPOSITE:
                    if not back or back[0]["direction"] != d:
                        problems.append("%s special exit %s not declared" % (r["id"], d))
                    continue
                if not back or back[0]["return_direction"] != d or OPPOSITE[d] != back[0]["direction"]:
                    problems.append("%s %s -> %s external link not mirrored" % (r["id"], d, dest))
                continue
            if d not in OPPOSITE:
                problems.append("%s unknown direction %s" % (r["id"], d))
                continue
            if dest not in rooms:
                problems.append("%s %s -> unknown %s" % (r["id"], d, dest))
                continue
            if rooms[dest]["exits"].get(OPPOSITE[d]) != r["id"]:
                problems.append("%s %s -> %s not bidirectional" % (r["id"], d, dest))
    seen, stack = set(), ["ck_spoon_cellar"]
    while stack:
        cur = stack.pop()
        if cur in seen or cur not in rooms:
            continue
        seen.add(cur)
        stack.extend(x for x in rooms[cur]["exits"].values() if x in rooms)
    for rid in rooms:
        if rid not in seen:
            problems.append("%s unreachable from ck_spoon_cellar" % rid)
    q = rooms.get("ck_queen")
    if not q or (q["width_m"], q["ceiling_m"], q["enclosure"]) != (6.0, 4.5, "enclosed"):
        problems.append("Brood Queen's Chamber geometry mismatch")
    tunnels = [r for r in ROOMS if r["enclosure"] == "tunnel"]
    if len(tunnels) < 6:
        problems.append("too few tunnels")
    for r in tunnels:
        if (r["width_m"], r["ceiling_m"]) != (0.9, 1.6) or not r["single_file"]:
            problems.append("%s tunnel geometry mismatch" % r["id"])
    mids = set()
    for m in MONSTERS:
        if m["id"] in mids:
            problems.append("duplicate monster %s" % m["id"])
        mids.add(m["id"])
        if m["room"] not in rooms:
            problems.append("monster %s in unknown room %s" % (m["id"], m["room"]))
        for item in m["loot"]:
            if item not in LOOT:
                problems.append("monster %s drops unknown loot %s" % (m["id"], item))
    for need in ("cellar_roach", "chitin_spitter", "tunnel_skitterer", "egg_sac_guardian", "brood_queen"):
        if need not in mids:
            problems.append("missing required monster %s" % need)
    for quest in QUESTS:
        if quest["start_room"] not in rooms:
            problems.append("quest %s starts in unknown room" % quest["id"])
        for item in quest["rewards"]["items"]:
            if item not in LOOT:
                problems.append("quest %s rewards unknown loot %s" % (quest["id"], item))
    with open(os.path.abspath(__file__), encoding="utf-8") as f:
        text = f.read()
    for ch, name in ((chr(0x2014), "em dash"), (chr(0x2013), "en dash")):
        if ch in text:
            problems.append("file contains %s" % name)
    return problems


if __name__ == "__main__":
    issues = validate()
    print("cockroach_lair: %d rooms, %d monsters, %d quests" % (len(ROOMS), len(MONSTERS), len(QUESTS)))
    print("OK" if not issues else "\n".join(issues))
