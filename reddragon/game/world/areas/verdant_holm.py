"""
HOLM Verdant Holm: the Emerald jungle, druid and ancient wood domain.

Twenty four interconnected rooms on the green island of Verdant Holm (the
classic Emerald island in the offline Islands of Myth archives). The route
runs from the Vine-Draped Landing up through the Forager's Glade and the
Traveler's Campfire Hollow, climbs the Emerald Canopy Bridges, circles the
Druid Stone Ring, squeezes through the Root-Choked Hollows, descends into
the Sunken Moss Temple and ends in the Venomous Fen and the Grove of the
Elder Dryad.

Four rooms are hidden or secret (the Hidden Orchid Grotto, the Secret Root
Shrine, the Buried Druid Cache and the Dryad's Heart Hollow). Each one pays
Task Points the first time a character finds it, through the hidden_room
source in world/content_packs/task_points_wishes.py.

Every room carries Room Geometry tags (width_m, ceiling_m, enclosure) and
Sensory Combat tags (sound_mask, sight_mask). The Root-Choked Hollows are
tight at 1.2 m wide, so wide sweeping attacks are blocked there and piercing
weapons gain their narrow bonus.

This module is pure content. Importing it does not touch the database and it
is not wired into the live world yet. ENTRANCES lists the proposed ferry link
from the Emerald Ferry Dock so the integrator can add it deliberately.

Classic zone references (manifest.json, island verdant_holm): Sproutwood,
Mossflower Forest, the Forest of a Thousand Dreams, the Mountain of Flowers
and Fruits, Swamp Castle and the Emerald Ferry Dock.
"""

import os

AREA_ID = "verdant_holm"
AREA_NAME = "Verdant Holm: The Emerald Jungle"
ISLAND = "verdant_holm"
ZONE = "verdant_holm_emerald_jungle"
LEVEL_BAND = [5, 30]
TAG = "verdant_id"
MONSTER_TAG = "verdant_monster"
LOOT_TAG = "verdant_loot"

SOURCE = {
    "manifest": "game/world/areas/manifest.json",
    "classic_island": "Emerald",
    "classic_zones": [
        "Newbie Forest (Sproutwood)", "Mossflower Forest",
        "Forest of a Thousand Dreams", "Mountain of Flowers and Fruits",
        "Swamp Castle", "Gossamer Docks (Emerald Ferry Dock)",
    ],
    "note": "Layouts and names are HOLM originals inspired by the offline archive themes. No live site was contacted.",
}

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

# Proposed links into the existing world. Nothing here is created until an
# integrator wires the area in.
ENTRANCES = [
    {
        "from_pack": "verdant_holm_emerald_ferry_dock",
        "from_room": "verdant_holm_emerald_ferry_dock:ferry_landing",
        "direction": "north",
        "area_room": "vh_landing",
        "return_direction": "south",
        "sentence": "The ferry from Illium Holm bumps against a mossy pier, and north of it a curtain of flowering vines hangs over the Vine-Draped Landing.",
    },
]

# Task Points paid once, the first time a character enters a hidden room.
HIDDEN_ROOM_TASK_POINTS = 5


def _room(rid, title, desc, exits, width_m, ceiling_m, enclosure,
          sound_mask="quiet", sight_mask="clear", terrain="jungle",
          ambient=None, details=None, hooks=None, safe=False,
          hidden=False, hidden_hint=None, traveler=None, level_band=None):
    room = {
        "id": rid,
        "title": title,
        "desc": desc,
        "exits": exits,
        "width_m": float(width_m),
        "ceiling_m": None if ceiling_m is None else float(ceiling_m),
        "enclosure": enclosure,
        "sound_mask": sound_mask,
        "sight_mask": sight_mask,
        "monsters": [],
        "zone": ZONE,
        "island": ISLAND,
        "terrain": terrain,
        "ambient": ambient or [],
        "details": details or {},
        "hooks": hooks or [],
        "safe": safe,
        "hidden": hidden,
        "level_band": level_band or LEVEL_BAND,
    }
    if hidden:
        room["task_points_on_discovery"] = HIDDEN_ROOM_TASK_POINTS
        room["discovery_source"] = "hidden_room"
        room["hidden_hint"] = hidden_hint or ""
    if traveler:
        room["traveler"] = traveler
    return room


_ROOT_WARN = "The roots press in on both sides, barely 1.2 m apart, and no blade can swing wide in here."

ROOMS = [
    _room(
        "vh_landing", "Vine-Draped Landing",
        "A mossy stone pier juts from the green shore of Verdant Holm, its posts wrapped in flowering vines that hang in long curtains to the water. The air is warm and wet and smells of crushed leaves, river mud and sweet blossom. Ferns crowd the bank, and a worn path climbs north between two buttress roots as wide as doors. The landing is about 12 m across, open to the sky. East, a gap in the ferns leads toward a sunny glade.",
        {"north": "vh_fern_path", "east": "vh_forager_glade"},
        12.0, None, "open", sound_mask="quiet", terrain="shore", safe=True,
        ambient=["Water laps softly against the mossy pier.", "A bright bird calls twice from the canopy and falls silent."],
        details={"vines": "The vines are thick with trumpet flowers, and small lizards bask on the warm stone beneath them."},
        hooks=["ferry_arrival", "safe_hub"],
    ),
    _room(
        "vh_fern_path", "Fern-Shadow Path",
        "Tall ferns arch over a narrow path of packed red earth, throwing green shade across it even at noon. Drops of water fall from the fronds and patter on broad leaves below. The path is about 4 m wide, and the canopy closes overhead some 20 m up. South the path returns to the landing, north it climbs toward a rope stair into the trees, east a thread of woodsmoke drifts from a sheltered hollow, and west the sound of falling water grows louder.",
        {"south": "vh_landing", "north": "vh_canopy_foot", "east": "vh_campfire", "west": "vh_waterfall"},
        4.0, 20.0, "open", terrain="jungle path",
        ambient=["Water drips steadily from the ferns.", "Something small rustles away through the undergrowth."],
        hooks=["jungle_entry"],
    ),
    _room(
        "vh_forager_glade", "Forager's Glade",
        "Sunlight spills into a round glade where the canopy has thinned, and the grass is thick with wild herbs, berry canes and fat brown mushrooms. Wicker baskets left by passing Travelers hang from a low branch, and a flat stone in the middle is stained purple with berry juice. The glade is about 15 m wide. West lies the landing, and north a path leads to a sheltered hollow.",
        {"west": "vh_landing", "north": "vh_campfire"},
        15.0, None, "open", terrain="glade", safe=True,
        ambient=["Bees drone lazily over the blossoms.", "A basket creaks on its branch in the breeze."],
        details={"stone": "The flat stone is scored with knife marks and stained with old berry juice, a favorite chopping board for Travelers."},
        hooks=["traveler_forage", "safe_hub"],
        traveler={"forage": ["sunberries", "mooncap mushrooms", "wild ginger root", "sweet fern shoots"],
                  "scavenge_wood": True, "campfire": False,
                  "note": "Rich foraging. Berries and mushrooms respawn each reboot day."},
    ),
    _room(
        "vh_campfire", "Traveler's Campfire Hollow",
        "A shallow hollow sheltered by leaning trunks holds a ring of blackened stones and a neat stack of dry wood under a bark lean-to. Travelers have carved their guild marks into the surrounding trees, and a log bench circles the ashes. The hollow is about 8 m wide, roofed by leaves 12 m above. West the path returns to the ferns, south lies the glade, and northeast a line of standing stones rises through the trees.",
        {"west": "vh_fern_path", "south": "vh_forager_glade", "northeast": "vh_druid_ring"},
        8.0, 12.0, "open", terrain="camp", safe=True,
        ambient=["The ashes in the fire ring still hold a little warmth.", "Leaves whisper overhead."],
        details={"marks": "Dozens of small Traveler marks are cut into the bark: boots, kettles and little flames."},
        hooks=["traveler_campfire", "safe_hub", "party_rest"],
        traveler={"forage": ["mooncap mushrooms", "sweet fern shoots"], "scavenge_wood": True, "campfire": True,
                  "fire_ring": True, "rest_bonus": "Traveler campfire recovery applies here."},
    ),
    _room(
        "vh_waterfall", "Veiled Waterfall Pool",
        "A clear stream drops about 9 m down a mossy cliff into a round pool, and the spray hangs in the air like a pale veil. Smooth stones ring the water, and orchids grow in the cracks of the cliff. Behind the falling water the cliff face looks darker than it should. The pool clearing is about 10 m wide. East leads back to the fern path.",
        {"east": "vh_fern_path", "in": "vh_secret_orchid"},
        10.0, None, "open", sound_mask="surf_roar", sight_mask="blinding_spray", terrain="pool",
        ambient=["The waterfall roars and drowns out every other sound.", "Spray beads on your skin."],
        details={"cliff": "Behind the curtain of falling water, a narrow cleft splits the cliff. It is easy to miss through the spray."},
        hooks=["hidden_exit_behind_waterfall", "traveler_water_source"],
        traveler={"forage": ["watercress", "cliff orchids"], "scavenge_wood": False, "campfire": False,
                  "note": "Fresh water for cooking. The roar masks sound, so ambushes here go unheard."},
    ),
    _room(
        "vh_secret_orchid", "Hidden Orchid Grotto",
        "Behind the waterfall a cleft opens into a cool grotto lit by pale blue orchids that glow softly on the wet walls. The floor is sand, smooth and dry, and someone long ago scratched a spiral into the rock above a small stone bowl of offerings. The grotto is about 5 m wide and 3 m high. The only way out is back through the falling water.",
        {"out": "vh_waterfall"},
        5.0, 3.0, "confined", sight_mask="darkness", terrain="grotto",
        ambient=["The roar of the waterfall is muffled to a low hum.", "The orchids pulse faintly with blue light."],
        details={"spiral": "The spiral is a druid sign for hidden water, and the bowl beneath it holds a few old copper coins and a dried flower."},
        hooks=["hidden_room", "task_point_discovery"],
        hidden=True, hidden_hint="Look behind the waterfall at the Veiled Waterfall Pool and go in.",
    ),
    _room(
        "vh_canopy_foot", "Foot of the Canopy Stair",
        "A stair of knotted rope and lashed planks winds up the trunk of a giant tree, climbing into the green gloom of the canopy. Shed bark lies in curls around the roots, and claw marks score the trunk higher up. The clearing at the foot is about 7 m wide. South returns to the fern path, and up the stair leads to the canopy bridges.",
        {"south": "vh_fern_path", "up": "vh_bridge_west"},
        7.0, 25.0, "open", terrain="jungle",
        ambient=["The rope stair creaks as the great tree sways.", "Claws scrape somewhere high above."],
        details={"claw marks": "The claw marks are long and deep, spaced like the paws of a very large cat."},
        hooks=["canopy_climb"],
    ),
    _room(
        "vh_bridge_west", "Emerald Canopy Bridge, West Span",
        "A swaying bridge of woven vines and planks runs between two giant trees, some 30 m above the forest floor. Leaves press close on every side, green and gold in the filtered light, and the bridge is only about 2.5 m wide. The west span ends at the rope stair, which descends below. East the bridge continues to the far span, and north a branch path climbs to a shadowed roost.",
        {"down": "vh_canopy_foot", "east": "vh_bridge_east", "north": "vh_panther_roost"},
        2.5, None, "tight", terrain="canopy bridge",
        ambient=["The bridge sways underfoot.", "Leaves rustle close on either side."],
        details={"planks": "The planks are old but sound, bound with living vine that still grows."},
        hooks=["narrow_bridge", "fall_risk"],
    ),
    _room(
        "vh_bridge_east", "Emerald Canopy Bridge, East Span",
        "The east span of the canopy bridge sags gently between two trunks, its vine rails hung with moss. Through gaps in the leaves below, a ring of grey standing stones can be seen in a clearing. The span is about 2.5 m wide. West returns along the bridge, and a ladder of branches descends to the clearing below.",
        {"west": "vh_bridge_west", "down": "vh_druid_ring"},
        2.5, None, "tight", terrain="canopy bridge",
        ambient=["Moss drips from the vine rails.", "Far below, stone chimes ring softly in the clearing."],
        hooks=["narrow_bridge", "fall_risk"],
    ),
    _room(
        "vh_panther_roost", "Panther Roost",
        "A broad fork in the branches of a giant tree has been worn smooth by generations of great cats. Bones of birds and small deer lie scattered among the leaves, and tufts of black fur cling to the bark. The fork is about 6 m across, open to patches of sky. South the branch path returns to the west span of the canopy bridge.",
        {"south": "vh_bridge_west"},
        6.0, None, "open", terrain="canopy",
        ambient=["A low growl rolls from the shadows of the branches.", "Bones click together in the wind."],
        hooks=["canopy_panther_den"], level_band=[10, 25],
    ),
    _room(
        "vh_druid_ring", "Druid Stone Ring",
        "Nine standing stones of grey granite form a ring in a round clearing, each carved with spirals and leaf shapes worn soft by rain. The grass inside the ring is short and starred with white flowers, and small stone chimes hang from a wooden frame. The ring is about 18 m across. Southwest a path leads to the campfire hollow, north mossy steps descend toward a sunken ruin, east roots tangle into a dark hollow, and a branch ladder climbs up to the canopy bridge.",
        {"southwest": "vh_campfire", "north": "vh_moss_steps", "east": "vh_root_mouth", "up": "vh_bridge_east"},
        18.0, None, "open", terrain="stone ring",
        ambient=["Stone chimes ring softly in the breeze.", "The air inside the ring feels calm and old."],
        details={"stones": "Each stone bears a spiral, and one stone shows a carved moon with a single eye."},
        hooks=["druid_quest_giver", "safe_hub"], safe=True,
    ),
    _room(
        "vh_root_mouth", "Mouth of the Root-Choked Hollows",
        "A huge fallen tree lies on its side, and its torn roots rise like a wall of twisted wood. Between the roots a dark gap opens, and anyone entering turns a shoulder to pass the thickest roots. The ground outside is about 5 m wide and littered with shed bark. West returns to the stone ring, and east the gap leads into the hollows.",
        {"west": "vh_druid_ring", "east": "vh_root_a"},
        5.0, 10.0, "open", sight_mask="clear", terrain="roots",
        ambient=["Cold air breathes out of the gap between the roots."],
        hooks=["hollow_entrance"],
    ),
    _room(
        "vh_root_a", "Root-Choked Hollow",
        "Inside the fallen tree the hollow runs between walls of knotted roots and packed earth. " + _ROOT_WARN + " Pale root hairs hang from the ceiling and brush your face, and the smell of damp soil is heavy. The hollow is about 1.8 m high. West leads back to the mouth, and east the passage narrows further. A gap beneath the roots drops into darkness below.",
        {"west": "vh_root_mouth", "east": "vh_root_b", "down": "vh_secret_shrine"},
        1.2, 1.8, "tight", sight_mask="darkness", terrain="root hollow",
        ambient=["Root hairs brush your shoulders.", "Soil trickles from the ceiling."],
        hooks=["tight_geometry", "sweeping_attacks_blocked", "hidden_exit_under_roots"],
    ),
    _room(
        "vh_secret_shrine", "Secret Root Shrine",
        "Beneath the roots a small round chamber has been hollowed from the earth and lined with smooth river stones. A wooden idol of a horned forest spirit stands in a niche, its face polished by many hands, and dried herbs hang in bundles from the roots overhead. The chamber is about 4 m across and 2 m high. The only way out is up through the gap in the roots.",
        {"up": "vh_root_a"},
        4.0, 2.0, "confined", sight_mask="darkness", terrain="shrine",
        ambient=["The bundles of herbs give off a dry, sweet scent."],
        details={"idol": "The horned idol is old druid work, and offerings of seeds and feathers lie at its feet."},
        hooks=["hidden_room", "task_point_discovery", "druid_offering"],
        hidden=True, hidden_hint="In the Root-Choked Hollow, look under the roots and go down.",
    ),
    _room(
        "vh_root_b", "Twisted Root Crawl",
        "The hollow bends sharply here, and thick roots twist across the floor so that you must step high and duck low. " + _ROOT_WARN + " Beetles as big as coins scuttle away from your light. West returns to the first hollow, and north the crawl opens toward a deeper passage.",
        {"west": "vh_root_a", "north": "vh_root_c"},
        1.2, 1.6, "tight", sight_mask="darkness", terrain="root hollow",
        ambient=["Beetles scatter over the roots.", "Wood creaks around you."],
        hooks=["tight_geometry", "sweeping_attacks_blocked"],
    ),
    _room(
        "vh_root_c", "Heartroot Passage",
        "The roots here are pale and smooth, like bone, and they pulse faintly with sap. " + _ROOT_WARN + " The passage smells of green wood and old rain. South returns to the crawl, and east a curtain of hanging roots opens onto daylight and a quiet grove.",
        {"south": "vh_root_b", "east": "vh_dryad"},
        1.2, 1.7, "tight", sight_mask="darkness", terrain="root hollow",
        ambient=["The pale roots seem to hum, too low to hear clearly."],
        hooks=["tight_geometry", "sweeping_attacks_blocked", "dryad_approach"],
    ),
    _room(
        "vh_moss_steps", "Moss-Slick Temple Steps",
        "Broad stone steps descend into the earth, every one furred with thick green moss and slick with seeping water. Carved serpents coil along the walls on either side, their eyes worn away. The stair is about 3 m wide, and the trees meet overhead. South the steps climb back to the stone ring, and down they lead into the sunken temple.",
        {"south": "vh_druid_ring", "down": "vh_temple"},
        3.0, 8.0, "open", terrain="steps",
        ambient=["Water seeps down the steps in thin streams.", "Frogs croak from the moss."],
        hooks=["slippery_steps"],
    ),
    _room(
        "vh_temple", "Sunken Moss Temple",
        "The temple has sunk into the jungle floor until only its pillared hall remains above the mud. Moss carpets the flagstones, roots have split the walls, and a stone altar carved with leaves stands at the far end beneath a cracked dome. The hall is about 14 m wide and the dome rises 7 m. The steps climb up behind you, and east a flooded doorway leads deeper.",
        {"up": "vh_moss_steps", "east": "vh_nave"},
        14.0, 7.0, "confined", sight_mask="darkness", terrain="temple",
        ambient=["Water drips from the cracked dome.", "Your footsteps are swallowed by the moss."],
        details={"altar": "The altar is carved with leaves and a coiled serpent, and a shallow bowl in its top holds rainwater and old offerings."},
        hooks=["temple_fireball_backblast", "temple_quest"], level_band=[12, 28],
    ),
    _room(
        "vh_nave", "Flooded Temple Nave",
        "Ankle-deep water covers the floor of this long nave, black and still, reflecting the roots that hang through the broken ceiling. Stone benches line the walls, half drowned, and pale fish dart between them. The nave is about 6 m wide and 5 m high. West returns to the temple hall, and east the water deepens toward the fen. One floor slab near the altar rail sits lower than the rest.",
        {"west": "vh_temple", "east": "vh_fen_edge", "down": "vh_secret_cache"},
        6.0, 5.0, "confined", sight_mask="darkness", terrain="flooded temple",
        ambient=["Water ripples around your ankles.", "Pale fish flicker away from your light."],
        details={"slab": "The low slab has finger grooves worn into one edge, as if it has been lifted many times."},
        hooks=["hidden_exit_under_slab"], level_band=[12, 28],
    ),
    _room(
        "vh_secret_cache", "Buried Druid Cache",
        "Under the floor slab lies a dry stone vault, sealed against the flood by old druid craft. Clay jars stand in rows along the walls, some cracked and spilling seeds, and a bronze chest sits on a low plinth wrapped in oilcloth. The vault is about 4 m wide and 2.5 m high. The only way out is up through the slab.",
        {"up": "vh_nave"},
        4.0, 2.5, "confined", sight_mask="darkness", terrain="vault",
        ambient=["The air is dry and smells of cedar and old clay."],
        details={"chest": "The bronze chest is bound with green copper straps and sealed with a wax leaf."},
        hooks=["hidden_room", "task_point_discovery", "treasure_cache"],
        hidden=True, hidden_hint="In the Flooded Temple Nave, lift the low floor slab and go down.",
        level_band=[12, 28],
    ),
    _room(
        "vh_fen_edge", "Edge of the Venomous Fen",
        "The ground turns soft and black here, and pools of stagnant water gleam between tussocks of coarse grass. A sour, bitter smell rises from the mud, and dead reeds rattle in the breeze. Mist hangs low over the water ahead. The bank is about 6 m wide. West the flooded nave lies behind, east the fen opens out, and north a path of firmer ground runs into the reeds.",
        {"west": "vh_nave", "east": "vh_fen", "north": "vh_reeds"},
        6.0, None, "open", sight_mask="fog", terrain="fen",
        ambient=["Bubbles rise and burst in the black pools.", "Dead reeds rattle."],
        hooks=["poison_warning"], level_band=[15, 30],
    ),
    _room(
        "vh_fen", "Venomous Fen",
        "Black water stretches in every direction, broken by hummocks of moss and the skeletons of drowned trees. A yellow green mist lies on the surface, and the air stings the throat. Bones of animals that drank here lie half sunk in the mud. The fen is wide and open, with firm ground only about 5 m across on any hummock. West returns to the edge, and north the mist thins toward a grove.",
        {"west": "vh_fen_edge", "north": "vh_dryad"},
        5.0, None, "open", sight_mask="fog", terrain="fen",
        ambient=["Something heavy slides into the water nearby.", "The mist stings your eyes."],
        hooks=["poison_mist", "bog_basilisk_lair"], level_band=[18, 30],
    ),
    _room(
        "vh_reeds", "Whispering Reed Beds",
        "Tall reeds rise above your head on either side of a firm path, whispering and clicking as they brush together. Dragonflies with wings like stained glass hover over the pools, and the mist is thinner here. The path is about 3 m wide. South returns to the edge of the fen, and northeast the reeds give way to old trees.",
        {"south": "vh_fen_edge", "northeast": "vh_dryad"},
        3.0, None, "open", sight_mask="fog", terrain="reeds",
        ambient=["The reeds whisper and click.", "Dragonflies hum over the pools."],
        hooks=["traveler_forage", "reed_ambush"],
        traveler={"forage": ["reed hearts", "fen cranberries", "dragonfly husks"], "scavenge_wood": False, "campfire": False,
                  "note": "Reeds hide ambushers. Foraging here is richer but riskier."},
        level_band=[15, 30],
    ),
    _room(
        "vh_dryad", "Grove of the Elder Dryad",
        "Ancient trees stand in a wide circle around a single enormous oak whose bark is silver grey and whose leaves never fall. The ground is soft with moss and white petals, and the air is cool and sweet. The grove is about 20 m across. West a curtain of roots leads back to the hollows, south the fen mist drifts in, and southwest the reed beds whisper. High in the oak, a hollow in the trunk is dark against the silver bark.",
        {"west": "vh_root_c", "south": "vh_fen", "southwest": "vh_reeds", "up": "vh_secret_heart"},
        20.0, None, "open", terrain="grove",
        ambient=["White petals drift down from the great oak.", "The leaves murmur as if speaking."],
        details={"hollow": "The hollow high in the trunk is ringed with carved leaves, and a ladder of burls climbs toward it."},
        hooks=["elder_dryad_guardian", "hidden_exit_in_oak"], level_band=[20, 30],
    ),
    _room(
        "vh_secret_heart", "Dryad's Heart Hollow",
        "Inside the great oak a hollow chamber glows with soft green light from veins of living sap in the wood. A cradle of woven roots holds a single acorn the size of a fist, warm to look at, and the walls are carved with the names of druids in a flowing old script. The hollow is about 3 m across and 4 m high. The only way out is down the burls to the grove.",
        {"down": "vh_dryad"},
        3.0, 4.0, "confined", terrain="tree hollow",
        ambient=["The sap veins pulse slowly, like a heartbeat."],
        details={"acorn": "The great acorn is the heart seed of the oak, and the dryad will not let it be taken."},
        hooks=["hidden_room", "task_point_discovery"],
        hidden=True, hidden_hint="In the Grove of the Elder Dryad, climb the burls to the hollow in the oak and go up.",
        level_band=[20, 30],
    ),
]


def _monster(mid, key, short, aliases, room, level, hp, dmg, xp, attack, desc,
             loot=None, behavior=None, count=1, flags=None, species=None):
    return {
        "id": mid, "key": key, "short": short, "aliases": aliases,
        "species": species or short.lower().split()[-1], "room": room,
        "level": level, "hp": hp, "dmg": list(dmg), "xp": xp, "attack": attack,
        "desc": desc, "loot": loot or [], "behavior": behavior or {},
        "count": count, "flags": flags or [],
    }


MONSTERS = [
    _monster("vine_stalker", "a vine stalker", "vine stalker", ["stalker", "vine", "vine stalker"],
             "vh_fern_path", 6, 60, (4, 9), 70, "lashes",
             "A vine stalker is a tangle of living creepers that walks on root legs, its tendrils ending in hooked thorns. It hangs motionless among the ferns until prey passes beneath.",
             loot=["thorn_vine"], behavior={"ambush": True, "camouflage": "ferns"}, count=2, species="plant"),
    _monster("jungle_sprite", "a giggling jungle sprite", "jungle sprite", ["sprite", "jungle sprite", "fey"],
             "vh_fern_path", 5, 40, (2, 6), 50, "pinches",
             "A jungle sprite is no taller than a hand, with dragonfly wings and hair like moss. It giggles as it steals berries from baskets and leads travelers off the path.",
             loot=["sprite_dust"], behavior={"steals_food": True, "flees_when_hurt": True}, count=3, flags=["fey"], species="sprite"),
    _monster("fern_wolf", "a lean fern wolf", "fern wolf", ["wolf", "fern wolf"],
             "vh_fern_path", 7, 75, (5, 10), 85, "bites",
             "A lean fern wolf has a coat mottled green and brown like the undergrowth. It hunts in pairs along the shaded paths.",
             loot=["wolf_pelt"], behavior={"pack_hunter": True}, count=2, species="wolf"),
    _monster("thorn_boar", "a thorn boar", "thorn boar", ["boar", "thorn boar"],
             "vh_canopy_foot", 9, 110, (7, 13), 120, "gores",
             "A thorn boar is a heavy beast whose hide bristles with hard woody spines instead of hair. It charges through brush without slowing and gores with yellow tusks.",
             loot=["boar_tusk", "thorn_hide"], behavior={"charge": True, "thorn_reflect": 2}, count=2, species="boar"),
    _monster("orchid_mantis", "an orchid mantis", "orchid mantis", ["mantis", "orchid mantis"],
             "vh_waterfall", 8, 80, (6, 11), 100, "snaps",
             "An orchid mantis is pink and white like the cliff orchids it hides among. Its forelegs fold like petals until they snap shut on prey.",
             loot=["mantis_claw"], behavior={"ambush": True, "camouflage": "orchids"}, count=2, species="mantis"),
    _monster("canopy_panther", "a canopy panther", "canopy panther", ["panther", "canopy panther", "cat"],
             "vh_bridge_west", 12, 150, (9, 16), 180, "mauls",
             "A canopy panther is a long, black cat that moves along the bridges and branches without a sound. Its eyes shine green in the leaf shade, and it drops on prey from above.",
             loot=["panther_pelt", "panther_claw"], behavior={"pounce_from_above": True, "silent": True}, count=2, species="panther"),
    _monster("panther_matriarch", "the panther matriarch", "panther matriarch", ["matriarch", "panther", "panther matriarch"],
             "vh_panther_roost", 16, 260, (12, 20), 340, "mauls",
             "The panther matriarch is twice the size of her kin, scarred across the muzzle, with a mane of darker fur along her shoulders. She guards the roost and its bones fiercely.",
             loot=["panther_pelt", "matriarch_fang"], behavior={"calls_kin": True}, flags=["elite"], species="panther"),
    _monster("bark_ape", "a shaggy bark ape", "bark ape", ["ape", "bark ape"],
             "vh_bridge_east", 11, 160, (8, 15), 170, "pounds",
             "A shaggy bark ape has fur the color and texture of tree bark, and arms long enough to swing from the vine rails. It hurls hard fruit and rotten branches at climbers.",
             loot=["bark_fur"], behavior={"throws_objects": True}, count=2, species="ape"),
    _monster("root_lurker", "a root lurker", "root lurker", ["lurker", "root lurker"],
             "vh_root_a", 13, 170, (9, 15), 200, "grasps",
             "A root lurker is a pale, many limbed creature that lives among the roots and is hard to tell from them. In the narrow hollows it grabs from the walls where no wide swing can reach it.",
             loot=["lurker_sinew"], behavior={"grapple": True, "narrow_bonus": True}, count=2, species="plant"),
    _monster("hollow_root_horror", "the hollow root horror", "hollow root horror", ["horror", "root horror", "hollow root horror"],
             "vh_root_b", 17, 300, (12, 21), 380, "crushes",
             "The hollow root horror is a mass of roots, mud and old bones that fills the crawl from wall to wall. Its wooden limbs end in splintered points, and it drags prey into the earth.",
             loot=["heartroot_shard", "lurker_sinew"], behavior={"blocks_passage": True, "narrow_bonus": True}, flags=["elite"], species="plant"),
    _monster("druid_wisp", "a drifting druid wisp", "druid wisp", ["wisp", "druid wisp"],
             "vh_moss_steps", 10, 70, (5, 10), 110, "burns",
             "A druid wisp is a pale green light that drifts between the standing stones. Once a guardian spirit of the circle, some have grown wild and sting intruders with cold fire.",
             loot=["wisp_ember"], behavior={"incorporeal": True}, count=2, flags=["fey"], species="wisp"),
    _monster("moss_shambler", "a moss shambler", "moss shambler", ["shambler", "moss shambler"],
             "vh_moss_steps", 12, 190, (8, 14), 190, "slams",
             "A moss shambler is a heap of wet moss and mud shaped roughly like a person. It rises from the steps without warning and slams down with heavy, dripping arms.",
             loot=["living_moss"], behavior={"regenerates_in_water": True}, count=2, species="plant"),
    _monster("temple_serpent", "a temple serpent", "temple serpent", ["serpent", "temple serpent", "snake"],
             "vh_temple", 14, 180, (9, 16), 230, "bites",
             "A temple serpent is banded green and gold like the carved serpents on the walls. Its bite carries a slow venom that numbs the limbs.",
             loot=["serpent_fang", "venom_sac"], behavior={"poison": "numbing venom"}, count=2, species="snake"),
    _monster("drowned_acolyte", "a drowned acolyte", "drowned acolyte", ["acolyte", "drowned acolyte", "undead"],
             "vh_nave", 15, 210, (10, 17), 260, "grasps",
             "A drowned acolyte is the remains of a temple servant, still wrapped in mossy robes, its skin pale and swollen from the flood. It rises from the black water to drag the living down.",
             loot=["acolyte_beads"], behavior={"undead": True, "drag_under": True}, count=2, species="undead"),
    _monster("fen_adder", "a fen adder", "fen adder", ["adder", "fen adder", "snake"],
             "vh_fen_edge", 15, 150, (8, 14), 220, "bites",
             "A fen adder is a thick, dark snake that swims through the black pools with only its eyes above the surface. Its venom burns like fire.",
             loot=["venom_sac"], behavior={"poison": "burning venom", "hidden_in_water": True}, count=3, species="snake"),
    _monster("bog_basilisk", "a bog basilisk", "bog basilisk", ["basilisk", "bog basilisk"],
             "vh_fen", 20, 340, (13, 22), 460, "bites",
             "A bog basilisk is a squat, heavy lizard with a crown of bony ridges and eyes like dull gold coins. Its stare stiffens the limbs, and its breath carries the venom of the fen.",
             loot=["basilisk_scale", "basilisk_eye"], behavior={"gaze_slow": True, "poison": "fen venom"}, count=2, species="basilisk"),
    _monster("basilisk_hatchling", "a bog basilisk hatchling", "basilisk hatchling", ["hatchling", "basilisk hatchling"],
             "vh_reeds", 12, 120, (6, 11), 150, "bites",
             "A bog basilisk hatchling is the length of a forearm, quick and nervous, with a gaze too weak to petrify but strong enough to blur the sight.",
             loot=["basilisk_scale"], behavior={"gaze_blur": True}, count=3, species="basilisk"),
    _monster("reed_stalker", "a reed stalker", "reed stalker", ["stalker", "reed stalker"],
             "vh_reeds", 16, 200, (10, 17), 250, "stabs",
             "A reed stalker is a thin, long limbed fey with skin like dry reed and fingers like spear points. It stands among the reeds unseen and strikes from the side.",
             loot=["reed_fiber"], behavior={"ambush": True, "hidden_in_fog": True}, count=2, flags=["fey"], species="lizard"),
    _monster("thorn_dryad", "a thorn dryad", "thorn dryad", ["dryad", "thorn dryad", "fey"],
             "vh_dryad", 19, 280, (11, 19), 400, "lashes",
             "A thorn dryad is a slender tree spirit whose hair is a tangle of briars and whose fingers end in thorns. She guards the grove and turns the brambles against intruders.",
             loot=["dryad_briar"], behavior={"entangle": True}, count=2, flags=["fey"], species="dryad"),
    _monster("elder_dryad_guardian", "the Elder Dryad Guardian", "Elder Dryad Guardian", ["dryad", "guardian", "elder dryad", "elder dryad guardian"],
             "vh_dryad", 28, 900, (18, 30), 1500, "commands the grove",
             "The Elder Dryad Guardian rises from the silver bark of the great oak, tall as two men, crowned with living leaves and blossom. Her voice is the creak of old wood, and the roots of the grove move at her word.",
             loot=["elder_heartwood", "dryad_briar"], behavior={"boss": True, "root_snare": True, "summons": "thorn_dryad", "phases": 2}, flags=["boss", "fey"], species="dryad"),
    _monster("glade_wasp", "a giant emerald wasp", "emerald wasp", ["wasp", "emerald wasp"],
             "vh_forager_glade", 7, 68, (4, 10), 78, "stings",
             "A thumb-thick green wasp hovers over the sunberry thickets, its translucent wings thrumming low.",
             loot=["thorn_vine"], behavior={"territorial": True}, count=2, species="wasp"),
    _monster("ring_stag", "a moss-antlered stag", "moss stag", ["stag", "moss stag"],
             "vh_druid_ring", 14, 165, (8, 15), 160, "gores",
             "A heavy-shouldered stag with moss draped across its branching antlers paces the outer stones of the druid ring.",
             loot=["elder_heartwood"], behavior={"territorial": True}, count=1, species="stag"),
    _monster("root_viper", "a root-burrowing viper", "root viper", ["viper", "root viper"],
             "vh_root_mouth", 15, 175, (9, 16), 175, "bites",
             "Banded in dark bark-brown and moss green, a thick viper coils around the entrance roots waiting for footsteps.",
             loot=["fen_antidote"], behavior={"ambush": True}, count=2, species="snake"),
    _monster("hollow_centipede", "a giant root centipede", "root centipede", ["centipede", "root centipede"],
             "vh_root_c", 18, 215, (11, 20), 220, "rends",
             "A segmented chitinous centipede nearly 2 m long skitters along the damp earthen walls of the root hollow.",
             loot=["thorn_vine"], behavior={"ambush": True}, count=1, species="centipede"),
]

LOOT = {
    "thorn_vine": {"key": "a coil of thorn vine", "aliases": ["vine", "thorn vine"], "weight": 0.4,
                   "desc": "A coil of tough vine studded with hooked thorns. Useful for snares and rope."},
    "sprite_dust": {"key": "a pinch of sprite dust", "aliases": ["dust", "sprite dust"], "weight": 0.01,
                    "desc": "Glittering dust shed by a jungle sprite. Alchemists use it in charms of luck."},
    "wolf_pelt": {"key": "a mottled fern wolf pelt", "aliases": ["pelt", "wolf pelt"], "weight": 1.5,
                  "desc": "A soft pelt mottled green and brown, prized by leatherworkers."},
    "boar_tusk": {"key": "a yellow boar tusk", "aliases": ["tusk", "boar tusk"], "weight": 0.6,
                  "desc": "A curved yellow tusk from a thorn boar, hard enough to carve into a blade."},
    "thorn_hide": {"key": "a sheet of thorn hide", "aliases": ["hide", "thorn hide"], "weight": 2.0,
                   "desc": "Thick hide bristling with woody spines. Armor made from it bites back."},
    "mantis_claw": {"key": "a serrated mantis claw", "aliases": ["claw", "mantis claw"], "weight": 0.3,
                    "desc": "A serrated foreleg from an orchid mantis, light and sharp."},
    "panther_pelt": {"key": "a black panther pelt", "aliases": ["pelt", "panther pelt"], "weight": 1.8,
                     "desc": "A sleek black pelt that seems to drink the light."},
    "panther_claw": {"key": "a curved panther claw", "aliases": ["claw", "panther claw"], "weight": 0.1,
                     "desc": "A curved claw from a canopy panther."},
    "matriarch_fang": {"key": "the matriarch's fang", "aliases": ["fang", "matriarch fang"], "weight": 0.2,
                       "desc": "A long fang from the panther matriarch, worn as a trophy by canopy hunters."},
    "bark_fur": {"key": "a scrap of bark fur", "aliases": ["fur", "bark fur"], "weight": 0.8,
                 "desc": "Coarse fur that looks and feels like tree bark."},
    "lurker_sinew": {"key": "a strand of lurker sinew", "aliases": ["sinew", "lurker sinew"], "weight": 0.2,
                     "desc": "Tough sinew from a root lurker, good for bowstrings."},
    "heartroot_shard": {"key": "a shard of heartroot", "aliases": ["shard", "heartroot"], "weight": 0.5,
                        "desc": "A pale shard of living root that still pulses faintly with sap."},
    "wisp_ember": {"key": "a cold wisp ember", "aliases": ["ember", "wisp ember"], "weight": 0.05,
                   "desc": "A cold green ember left when a druid wisp fades."},
    "living_moss": {"key": "a clump of living moss", "aliases": ["moss", "living moss"], "weight": 0.3,
                    "desc": "Moss that keeps growing after it is picked. Healers pack wounds with it."},
    "serpent_fang": {"key": "a temple serpent fang", "aliases": ["fang", "serpent fang"], "weight": 0.05,
                     "desc": "A hollow fang from a temple serpent."},
    "venom_sac": {"key": "a swollen venom sac", "aliases": ["sac", "venom sac"], "weight": 0.1,
                  "desc": "A venom sac used to brew antidotes and poisons."},
    "acolyte_beads": {"key": "a string of mossy prayer beads", "aliases": ["beads", "prayer beads"], "weight": 0.2,
                      "desc": "Wooden prayer beads furred with moss, once carried by a temple acolyte."},
    "basilisk_scale": {"key": "a bog basilisk scale", "aliases": ["scale", "basilisk scale"], "weight": 0.3,
                       "desc": "A hard, dull green scale from a bog basilisk."},
    "basilisk_eye": {"key": "a dull gold basilisk eye", "aliases": ["eye", "basilisk eye"], "weight": 0.2,
                     "desc": "A dull gold eye that still holds a faint stiffening power."},
    "reed_fiber": {"key": "a bundle of reed fiber", "aliases": ["fiber", "reed fiber"], "weight": 0.2,
                   "desc": "Strong fiber stripped from a reed stalker."},
    "dryad_briar": {"key": "a length of dryad briar", "aliases": ["briar", "dryad briar"], "weight": 0.3,
                    "desc": "A living briar from a thorn dryad, still curling slowly."},
    "elder_heartwood": {"key": "a piece of elder heartwood", "aliases": ["heartwood", "elder heartwood"], "weight": 1.0,
                        "desc": "Silver grey heartwood from the great oak, warm and faintly glowing."},
    "druid_sickle": {"key": "a bronze druid sickle", "aliases": ["sickle", "druid sickle"], "weight": 1.2,
                     "desc": "A curved bronze sickle engraved with leaves, a gift of the druid circle."},
    "traveler_kettle": {"key": "a battered traveler's kettle", "aliases": ["kettle", "traveler kettle"], "weight": 0.9,
                        "desc": "A battered kettle that cooks foraged meals a little faster over a campfire."},
    "fen_antidote": {"key": "a vial of fen antidote", "aliases": ["antidote", "fen antidote"], "weight": 0.1,
                     "desc": "A bitter green antidote that clears fen venom."},
}

QUESTS = [
    {
        "id": "q_foragers_supper",
        "title": "The Forager's Supper",
        "giver": "Brenna, a Traveler camped in the Traveler's Campfire Hollow",
        "start_room": "vh_campfire",
        "summary": "Brenna wants to teach new Travelers the old way of the jungle. Gather food in the Forager's Glade, scavenge dry wood, and cook a hot supper over the campfire for the party.",
        "objectives": ["Forage 3 sunberries and 2 mooncap mushrooms in the Forager's Glade", "Scavenge wood at the Traveler's Campfire Hollow", "Light a campfire and cook the supper", "Share the meal with Brenna"],
        "rewards": {"xp": 250, "gold": 15, "items": ["traveler_kettle"], "task_points": 2},
        "guild_hint": "Travelers",
    },
    {
        "id": "q_thorns_in_the_glade",
        "title": "Thorns in the Glade",
        "giver": "Brenna, a Traveler camped in the Traveler's Campfire Hollow",
        "start_room": "vh_campfire",
        "summary": "Thorn boars have been rooting up the foraging beds and vine stalkers are creeping closer to the landing. Thin both, and bring back proof.",
        "objectives": ["Kill 4 thorn boars", "Kill 4 vine stalkers", "Bring 3 boar tusks to Brenna"],
        "rewards": {"xp": 420, "gold": 40, "items": ["thorn_hide"], "task_points": 2},
    },
    {
        "id": "q_the_silent_stones",
        "title": "The Silent Stones",
        "giver": "Old Rowan, keeper of the Druid Stone Ring",
        "start_room": "vh_druid_ring",
        "summary": "The stone chimes of the druid ring have fallen silent since wild wisps began to drift among them. Calm the wisps, then find the Secret Root Shrine and leave an offering at the horned idol.",
        "objectives": ["Defeat 3 druid wisps on the Moss-Slick Temple Steps", "Find the Secret Root Shrine beneath the Root-Choked Hollow", "Leave an offering at the horned idol", "Return to Old Rowan"],
        "rewards": {"xp": 700, "gold": 60, "items": ["druid_sickle"], "task_points": 4},
    },
    {
        "id": "q_the_sunken_temple_beads",
        "title": "Beads of the Drowned",
        "giver": "Old Rowan, keeper of the Druid Stone Ring",
        "start_room": "vh_druid_ring",
        "summary": "The drowned acolytes of the Sunken Moss Temple still clutch their prayer beads. Recover the beads so the acolytes can rest, and learn what the Buried Druid Cache holds.",
        "objectives": ["Enter the Sunken Moss Temple", "Recover 4 strings of prayer beads from drowned acolytes", "Find the Buried Druid Cache under the Flooded Temple Nave", "Return the beads to Old Rowan"],
        "rewards": {"xp": 900, "gold": 90, "items": ["living_moss"], "task_points": 4},
    },
    {
        "id": "q_venom_of_the_fen",
        "title": "Venom of the Fen",
        "giver": "Sella, a fen herbalist at the Edge of the Venomous Fen",
        "start_room": "vh_fen_edge",
        "summary": "Sella brews the only antidote to fen venom, but her stores are empty. Gather venom sacs and basilisk scales from the fen, and beware the mist.",
        "objectives": ["Gather 3 venom sacs from fen adders or temple serpents", "Gather 3 bog basilisk scales", "Bring them to Sella"],
        "rewards": {"xp": 1100, "gold": 120, "items": ["fen_antidote"], "task_points": 5},
    },
    {
        "id": "q_the_elder_dryads_trial",
        "title": "The Elder Dryad's Trial",
        "giver": "The Elder Dryad Guardian in the Grove of the Elder Dryad",
        "start_room": "vh_dryad",
        "summary": "The Elder Dryad Guardian tests those who reach her grove. Prove you came in peace by bringing a heartroot shard from the hollows, then face her trial among the moving roots.",
        "objectives": ["Bring a heartroot shard to the Elder Dryad Guardian", "Survive the Elder Dryad Guardian's trial", "Receive the grove's blessing"],
        "rewards": {"xp": 2200, "gold": 200, "items": ["elder_heartwood"], "task_points": 8},
    },
]

# Attach monsters to rooms.
_by_room = {}
for _m in MONSTERS:
    _by_room.setdefault(_m["room"], []).append(_m["id"])
for _r in ROOMS:
    _r["monsters"] = list(_by_room.get(_r["id"], []))

AREA = {
    "pack_id": AREA_ID,
    "name": AREA_NAME,
    "island": ISLAND,
    "zone": ZONE,
    "level_band": LEVEL_BAND,
    "rooms": ROOMS,
    "monsters": MONSTERS,
    "loot": LOOT,
    "quests": QUESTS,
    "entrances": ENTRANCES,
    "source": SOURCE,
}


def validate():
    problems = []
    rooms = {r["id"]: r for r in ROOMS}
    for r in ROOMS:
        for d, dest in r["exits"].items():
            if d not in OPPOSITE:
                problems.append("%s bad direction %s" % (r["id"], d))
                continue
            if dest not in rooms:
                problems.append("%s %s -> unknown %s" % (r["id"], d, dest))
                continue
            if rooms[dest]["exits"].get(OPPOSITE[d]) != r["id"]:
                problems.append("%s %s -> %s not bidirectional" % (r["id"], d, dest))
    seen, stack = set(), ["vh_landing"]
    while stack:
        cur = stack.pop()
        if cur in seen or cur not in rooms:
            continue
        seen.add(cur)
        stack.extend(x for x in rooms[cur]["exits"].values() if x in rooms)
    for rid in rooms:
        if rid not in seen:
            problems.append("%s unreachable from vh_landing" % rid)
    if not 20 <= len(ROOMS) <= 28:
        problems.append("room count %d outside 20 to 28" % len(ROOMS))
    hidden = [r for r in ROOMS if r["hidden"]]
    if len(hidden) < 3:
        problems.append("fewer than 3 hidden rooms")
    roots = [r for r in ROOMS if r["id"] in ("vh_root_a", "vh_root_b", "vh_root_c")]
    for r in roots:
        if r["width_m"] != 1.2 or r["enclosure"] != "tight":
            problems.append("%s is not a 1.2 m tight hollow" % r["id"])
    if len(MONSTERS) < 15:
        problems.append("fewer than 15 monsters")
    if len(QUESTS) < 4:
        problems.append("fewer than 4 quests")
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
    for q in QUESTS:
        if q["start_room"] not in rooms:
            problems.append("quest %s starts in unknown room" % q["id"])
        for item in q["rewards"]["items"]:
            if item not in LOOT:
                problems.append("quest %s rewards unknown loot %s" % (q["id"], item))
    with open(os.path.abspath(__file__), encoding="utf-8") as f:
        text = f.read()
    for ch, name in ((chr(0x2014), "em dash"), (chr(0x2013), "en dash")):
        if ch in text:
            problems.append("file contains %s" % name)
    import re
    if re.search(r"\b\d+(\.\d+)?\s*(feet|foot|ft|inch|inches|yards?|miles?)\b", text, re.I):
        problems.append("imperial units in prose")
    return problems


if __name__ == "__main__":
    issues = validate()
    hidden = sum(1 for r in ROOMS if r["hidden"])
    print("verdant_holm: %d rooms (%d hidden), %d monsters, %d quests" % (len(ROOMS), hidden, len(MONSTERS), len(QUESTS)))
    print("OK" if not issues else "\n".join(issues))
