"""Expanded Kobold Village map (HOLM newbie area 7).

Isolated data module. Exports AREA and MOBS in the same schema as
world.gnosis.NEWBIE_AREAS / NEWBIE_MOBS. Not wired in yet.
"""

MOBS = {
    # Original species
    "kobold_runt": {
        "key": "kobold runt",
        "short": "kobold runt",
        "aliases": ["kobold", "runt"],
        "level": 2, "hp": 38, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "jabs", "weight_kg": 24.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A yapping 1.0 m kobold waving a sharpened roasting skewer with nervous bravado.",
    },
    "goblin_scavenger": {
        "key": "goblin scavenger",
        "short": "goblin scavenger",
        "aliases": ["goblin", "scavenger"],
        "level": 2, "hp": 42, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "slashes", "weight_kg": 32.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A hunched goblin wearing a dented saucepan as a helmet and looting kobold scraps.",
    },
    "stray_pup": {
        "key": "village cur",
        "short": "village cur",
        "aliases": ["cur", "pup", "dog"],
        "level": 2, "hp": 34, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "bites", "weight_kg": 9.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A scruffy village mutt guarding a pile of gnawed bones outside the mud huts.",
    },
    # New species
    "kobold_slinger": {
        "key": "kobold slinger",
        "short": "kobold slinger",
        "aliases": ["kobold", "slinger"],
        "level": 2, "hp": 36, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "pelts", "weight_kg": 22.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A wiry 1.0 m kobold spinning a leather sling loaded with river pebbles it calls ammunition.",
    },
    "kobold_trapmaker": {
        "key": "kobold trapmaker",
        "short": "kobold trapmaker",
        "aliases": ["kobold", "trapmaker", "trapper"],
        "level": 3, "hp": 46, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "snaps a trap at", "weight_kg": 27.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A squinting kobold hung with snares, bent nails, and one trap that has clearly caught its own tail.",
    },
    "kobold_hex_drummer": {
        "key": "kobold hex drummer",
        "short": "hex drummer",
        "aliases": ["kobold", "drummer", "hexer"],
        "level": 3, "hp": 44, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "drums a curse at", "weight_kg": 25.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A kobold in a feathered gourd mask beating a hollow log drum and muttering small, spiteful hexes.",
    },
    "kobold_pit_champion": {
        "key": "kobold pit champion",
        "short": "pit champion",
        "aliases": ["kobold", "champion", "pit champion"],
        "level": 3, "hp": 56, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "clubs", "weight_kg": 34.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A broad 1.2 m kobold with a club of knotted root and a belt of trophies, mostly spoons.",
    },
    "kobold_bone_picker": {
        "key": "kobold bone picker",
        "short": "bone picker",
        "aliases": ["kobold", "picker", "bone picker"],
        "level": 2, "hp": 35, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "whacks", "weight_kg": 21.0,
        "sentient": True, "anatomy": "humanoid",
        "desc": "A muddy kobold sorting bones by size and hissing at anyone who touches the good ones.",
    },
    "mangy_kennel_hound": {
        "key": "mangy kennel hound",
        "short": "kennel hound",
        "aliases": ["hound", "dog", "kennel hound"],
        "level": 3, "hp": 48, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "savages", "weight_kg": 28.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A lean 70 cm hound with patchy fur and a rope collar, loyal to whoever last fed it.",
    },
    "thatch_bat": {
        "key": "thatch bat",
        "short": "thatch bat",
        "aliases": ["bat"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "swoops at", "weight_kg": 0.9,
        "sentient": False, "anatomy": "avian",
        "desc": "A dusty 35 cm bat that roosts upside down in the hut thatch and resents being looked at.",
    },
    "midden_boar": {
        "key": "midden boar",
        "short": "midden boar",
        "aliases": ["boar", "pig"],
        "level": 3, "hp": 54, "dmg_min": 3, "dmg_max": 6, "xp": 303,
        "attack": "gores", "weight_kg": 95.0,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A bristled 1.4 m boar rooting through kitchen scraps with the confidence of a village elder.",
    },
    "scrap_heap_crow": {
        "key": "scrap heap crow",
        "short": "scrap crow",
        "aliases": ["crow", "scrap crow"],
        "level": 2, "hp": 28, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "pecks", "weight_kg": 1.1,
        "sentient": False, "anatomy": "avian",
        "desc": "A glossy crow with a bent nail in its beak, convinced the nail is treasure.",
    },
    "ditch_adder": {
        "key": "ditch adder",
        "short": "ditch adder",
        "aliases": ["adder", "snake"],
        "level": 2, "hp": 32, "dmg_min": 2, "dmg_max": 5, "xp": 185,
        "attack": "strikes", "weight_kg": 1.8,
        "sentient": False, "anatomy": "serpent",
        "desc": "A 1.1 m brown adder coiled in the drainage ditch, zigzag stripe dark with mud.",
    },
    "burrow_grub": {
        "key": "giant burrow grub",
        "short": "burrow grub",
        "aliases": ["grub"],
        "level": 2, "hp": 40, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "gnaws", "weight_kg": 12.0,
        "sentient": False, "anatomy": "serpent",
        "desc": "A pale 80 cm grub as thick as a forearm, chewing roots and drooling with enthusiasm.",
    },
    "root_cellar_spider": {
        "key": "root cellar spider",
        "short": "cellar spider",
        "aliases": ["spider", "cellar spider"],
        "level": 3, "hp": 46, "dmg_min": 3, "dmg_max": 5, "xp": 303,
        "attack": "bites", "weight_kg": 3.6,
        "sentient": False, "anatomy": "arachnid",
        "desc": "A 50 cm brown spider that has strung silk between hanging turnips like a shopkeeper's awning.",
    },
    "briar_weasel": {
        "key": "briar weasel",
        "short": "briar weasel",
        "aliases": ["weasel"],
        "level": 2, "hp": 30, "dmg_min": 2, "dmg_max": 4, "xp": 185,
        "attack": "nips", "weight_kg": 1.4,
        "sentient": False, "anatomy": "quadruped",
        "desc": "A russet 40 cm weasel slipping between thorn stems, quick and entirely unrepentant.",
    },
}


def _r(rid, title, desc, exits, mobs):
    return {"id": rid, "title": title, "desc": desc, "exits": exits, "mobs": mobs}


AREA = {
    "id": "kobold_village",
    "name": "Kobold Village",
    "short": "Kobold Village",
    "aliases": ["kobold", "kobolds", "kobold village", "village", "7"],
    "level_band": "2-3",
    "blurb": "Mud huts, yapping kobolds, stray curs.",
    "entry": "kv_hedge",
    "rooms": [
        _r("kv_hedge", "Kobold Village Hedge",
           "A gap in a 2 m thorn hedge opens onto a crooked cluster of "
           "daub-and-wattle huts. A return portal glows beside the gap "
           "(type |wportal|n to return to Gnosis).",
           {"north": "kv_lane", "east": "kv_scrap", "south": "kv_briar",
            "west": "kv_ditch", "up": "kv_lookout"},
           ["stray_pup"]),
        _r("kv_lane", "Mud-Hut Lane",
           "Low thatched doors barely 1.2 m high line a trampled dirt "
           "lane echoing with indignant yapping.",
           {"south": "kv_hedge", "east": "kv_fire", "north": "kv_well", "west": "kv_hutrow"},
           ["kobold_runt"]),
        _r("kv_scrap", "Tin-Scrap Heap",
           "Bent ladles, cracked pots, and scavenged nails sit sorted into "
           "proud little piles.",
           {"west": "kv_hedge", "north": "kv_fire", "east": "kv_midden", "south": "kv_tannery"},
           ["goblin_scavenger"]),
        _r("kv_fire", "Village Fire Ring",
           "A smoky central hearth crackles beneath a crooked iron spit "
           "where kobold runts argue over who is chief.",
           {"west": "kv_lane", "south": "kv_scrap", "north": "kv_chief", "east": "kv_smoke"},
           ["kobold_runt", "goblin_scavenger"]),
        _r("kv_lookout", "Thorn Hedge Lookout",
           "A rickety platform of lashed branches rises above the hedge. "
           "A kobold-sized stool faces outward, and a tally of passing "
           "adventurers is scratched into the rail. Most marks are crossed out.",
           {"down": "kv_hedge"},
           ["kobold_slinger"]),
        _r("kv_briar", "Briar Patch Path",
           "The path south of the hedge threads between waist-high briars "
           "heavy with sour black berries. Something small rustles ahead "
           "and stops whenever you stop.",
           {"north": "kv_hedge", "east": "kv_tannery"},
           ["briar_weasel"]),
        _r("kv_ditch", "Drainage Ditch",
           "A shallow ditch carries grey runoff around the west side of "
           "the village. Flat stones serve as stepping places, and each "
           "one wobbles in a slightly different way.",
           {"east": "kv_hedge", "north": "kv_kennel"},
           ["ditch_adder"]),
        _r("kv_kennel", "Cur Kennel",
           "Wicker cages and gnawed posts crowd a yard that smells of wet "
           "dog and old stew. A sign scratched on bark reads: DO NOT FEED "
           "THE HOUNDS, THEY ARE ALREADY FED, THEY ARE LYING.",
           {"south": "kv_ditch", "north": "kv_hutrow"},
           ["mangy_kennel_hound", "stray_pup"]),
        _r("kv_hutrow", "West Hut Row",
           "A row of squat mud huts leans together for support. Strings of "
           "dried mushrooms hang under the eaves, and small clawed footprints "
           "circle every doorway twice.",
           {"east": "kv_lane", "south": "kv_kennel", "west": "kv_runt_hut", "north": "kv_chicken"},
           ["kobold_runt", "stray_pup"]),
        _r("kv_runt_hut", "Runt Sleeping Hut",
           "Inside, reed mats lie in a heap around a cold clay stove. "
           "Someone has hidden a shiny button under the largest mat and "
           "then hidden the mat under two smaller mats.",
           {"east": "kv_hutrow"},
           ["kobold_runt", "thatch_bat"]),
        _r("kv_chicken", "Chicken Yard",
           "A fence of woven sticks surrounds bare earth and a scatter of "
           "feathers. The chickens are gone. The feathers suggest they left "
           "in a hurry and not by choice.",
           {"south": "kv_hutrow", "east": "kv_well"},
           ["briar_weasel", "kobold_trapmaker"]),
        _r("kv_well", "Village Well",
           "A stone well with a frayed rope stands where the lanes meet. "
           "The bucket is missing. A note tied to the rope says the bucket "
           "is on loan to the chief, indefinitely.",
           {"south": "kv_lane", "west": "kv_chicken", "north": "kv_banner", "east": "kv_chief"},
           ["kobold_runt"]),
        _r("kv_banner", "Banner Pole Clearing",
           "A tall pole flies a patched banner showing a kobold standing "
           "on a much larger kobold. Wind snaps the cloth, and the painted "
           "kobold looks smug about it.",
           {"south": "kv_well", "east": "kv_palisade"},
           ["kobold_slinger"]),
        _r("kv_palisade", "North Palisade Walk",
           "Sharpened stakes form the north wall, with a narrow walkway of "
           "planks behind them. Gaps between the stakes look out over "
           "bramble fields and a very distant, very unimpressed cow.",
           {"south": "kv_chief", "west": "kv_banner"},
           ["kobold_slinger", "kobold_trapmaker"]),
        _r("kv_chief", "Chief's Long Hut",
           "The largest hut in the village holds a throne built from a "
           "broken cart seat. Three kobolds have carved their names into "
           "the armrest, and a fourth has crossed them all out.",
           {"south": "kv_fire", "west": "kv_well", "east": "kv_trophy", "north": "kv_palisade"},
           ["kobold_pit_champion", "kobold_runt"]),
        _r("kv_trophy", "Trophy Alcove",
           "Shelves of bark display the village treasures: a bent horseshoe, "
           "a soldier's boot with no pair, and a dented tin crown on a "
           "cushion of moss. Guards are posted. The guards are asleep.",
           {"west": "kv_chief", "south": "kv_smoke", "east": "kv_rope"},
           ["kobold_pit_champion"]),
        _r("kv_smoke", "Smokehouse",
           "A low hut breathes grey smoke through its thatch. Strips of "
           "something unidentifiable hang from the rafters, curing slowly "
           "and smelling strongly of having opinions.",
           {"west": "kv_fire", "south": "kv_midden", "north": "kv_trophy", "east": "kv_mudpit"},
           ["kobold_bone_picker"]),
        _r("kv_mudpit", "Wrestling Mud Pit",
           "A ring of logs surrounds a churned pit of brown mud. Cheering "
           "sticks and a broken drum lie around the edge, left over from "
           "the last championship, which nobody admits losing.",
           {"west": "kv_smoke", "north": "kv_rope"},
           ["kobold_pit_champion", "kobold_runt"]),
        _r("kv_rope", "Rope Bridge Over the Pit",
           "A sagging rope bridge crosses above the mud pit, 3 m up. Every "
           "plank is a different length, and the ropes creak in a tone "
           "that suggests complaint rather than danger.",
           {"south": "kv_mudpit", "west": "kv_trophy"},
           ["kobold_slinger", "thatch_bat"]),
        _r("kv_midden", "Village Midden",
           "Kitchen waste, broken crockery, and fish heads pile into a "
           "steaming mound. Flies circle in a slow, contented cloud. A "
           "burrow mouth gapes at the base of the heap.",
           {"west": "kv_scrap", "north": "kv_smoke", "south": "kv_bonepit", "down": "kv_burrow1"},
           ["midden_boar", "scrap_heap_crow"]),
        _r("kv_bonepit", "Bone Pit",
           "A round pit holds generations of picked bones, sorted into "
           "skulls, ribs, and everything else. A kobold tally board beside "
           "it claims the village has eaten 4,000 rabbits. The rabbits disagree.",
           {"north": "kv_midden", "west": "kv_tannery"},
           ["kobold_bone_picker", "scrap_heap_crow"]),
        _r("kv_tannery", "Hide Tanning Frames",
           "Wooden frames stretch small hides in the sun, scraped thin and "
           "pegged tight. The smell is memorable. A trapdoor of planks sits "
           "half covered by a pile of bark.",
           {"north": "kv_scrap", "west": "kv_briar", "east": "kv_bonepit", "down": "kv_rootcellar"},
           ["goblin_scavenger"]),
        _r("kv_burrow1", "Burrow Mouth Tunnel",
           "The tunnel slopes down beneath the midden, its walls packed "
           "earth braced with crooked sticks. Roots dangle from the ceiling "
           "and brush your hair like curious fingers.",
           {"up": "kv_midden", "north": "kv_burrow2"},
           ["burrow_grub"]),
        _r("kv_burrow2", "Burrow Junction",
           "The tunnel widens where three passages meet. Claw marks score "
           "the walls at kobold height, and a painted arrow points in every "
           "direction at once.",
           {"south": "kv_burrow1", "east": "kv_larder", "down": "kv_den"},
           ["kobold_trapmaker", "burrow_grub"]),
        _r("kv_larder", "Underground Larder",
           "Shelves dug into the earth hold clay jars of pickled roots, "
           "dried fish, and one jar labelled DO NOT OPEN in three languages. "
           "The lid is slightly ajar.",
           {"west": "kv_burrow2", "south": "kv_rootcellar"},
           ["kobold_bone_picker", "root_cellar_spider"]),
        _r("kv_rootcellar", "Root Cellar",
           "Sacks of turnips and knotted roots fill a cool, earthy chamber "
           "under the tannery. A ladder of pegs climbs to a trapdoor above, "
           "and cobwebs hang between the sacks like old curtains.",
           {"north": "kv_larder", "up": "kv_tannery"},
           ["root_cellar_spider"]),
        _r("kv_den", "Hex Drummer's Den",
           "A round chamber lit by a single tallow candle. Painted skulls "
           "ring the walls, and a drum of stretched hide sits in the middle "
           "beside a bowl of ash and a very small throne.",
           {"up": "kv_burrow2", "east": "kv_collapsed"},
           ["kobold_hex_drummer"]),
        _r("kv_collapsed", "Collapsed Burrow End",
           "The passage ends in a fall of earth and snapped roots. Someone "
           "has dug a small alcove into the collapse and filled it with "
           "stolen spoons, arranged by shininess.",
           {"west": "kv_den"},
           ["burrow_grub"]),
    ],
}
