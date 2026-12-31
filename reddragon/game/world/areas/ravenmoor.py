import os

"""
HOLM Ravenmoor: the gothic undead coast of the old Blackavar domain.

Twenty-eight interconnected rooms running from the Ravenmoor Wharf up the
Ash-Lantern Causeway, across the fog bound Mourning Moor, down into the
flooded Sunken Abbey, through the Narrow Ossuary Crypts and up the
Belltower Keep. Three hidden rooms reward Task Point discovery: the
Ferryman's Cache beneath the wharf, the Weeping Nun's Cell behind the
cloister wall, and the sealed Reliquary of Saint Orvaine in the belltower.

Every room carries Room Geometry tags (width_m, ceiling_m, enclosure) and
Sensory Combat tags (sound_mask, sight_mask). Fog and darkness mask sight,
and screams and thunderstorms mask sound, so stealth, ambush and counter
skills matter here.

Classic sources (offline mirrors only): The Necropolis (golem guarded gates,
a key won by killing the golem), The Old Church (a large church with a
graveyard outside and a chanting witch), and Castle of the Night Count.
This module is pure content. Importing it does not touch the database and it
is not wired into the live world yet.
"""

AREA_ID = "ravenmoor"
AREA_NAME = "Ravenmoor: The Mourning Coast"
ISLAND = "ravenmoor"
ZONE = "ravenmoor_mourning_coast"
LEVEL_BAND = [12, 35]
TAG = "ravenmoor_id"
MONSTER_TAG = "ravenmoor_monster"
LOOT_TAG = "ravenmoor_loot"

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

SOURCE = {
    "classic_island": "Blackavar",
    "classic_zones": ["The Necropolis", "The Old Church", "Castle of the Night Count"],
    "archives": ["reference/silvanthalas/maps/blackavar/necropolis.html",
                 "reference/silvanthalas/maps/blackavar/old_church.html",
                 "reference/silvanthalas/maps/blackavar/draculas_castle.html"],
    "note": "Layouts are original HOLM work inspired by the classic zones. No live site was contacted.",
}

# Proposed links. Nothing here is created until an integrator wires the area in.
ENTRANCES = [
    {
        "external_room": "coastlines:cl_quays",
        "external_title": "Valenholm Harbor Quays",
        "direction": "ferry",
        "area_room": "rm_wharf",
        "return_direction": "ferry",
        "sentence": "A black sailed ferry leaves the Valenholm Harbor Quays for Ravenmoor when the fog lifts, and lands at the Ravenmoor Wharf.",
    },
]

# Hidden and secret rooms for Task Point discovery. Values follow
# game/world/content_packs/task_points_wishes.py (hidden 3, secret 5).
HIDDEN_ROOMS = {
    "rm_ferrymans_cache": {"kind": "hidden", "task_points": 3,
                           "found_by": "search the loose plank on the Ravenmoor Wharf"},
    "rm_weeping_cell": {"kind": "hidden", "task_points": 3,
                        "found_by": "push the cracked saint on the west wall of the Drowned Cloister"},
    "rm_reliquary": {"kind": "secret", "task_points": 5,
                     "found_by": "ring the three cracked hand bells in the Belltower Keep in the order carved on the Abbot's lectern"},
}


def _room(rid, title, desc, exits, width_m, ceiling_m, enclosure,
          sound_mask="quiet", sight_mask="clear", monsters=None, terrain="moor",
          ambient=None, details=None, hooks=None, safe=False, hidden=None):
    room = {
        "id": rid,
        "title": title,
        "desc": desc,
        "exits": exits,
        "width_m": width_m,
        "ceiling_m": ceiling_m,
        "enclosure": enclosure,
        "sound_mask": sound_mask,
        "sight_mask": sight_mask,
        "monsters": monsters or [],
        "zone": ZONE,
        "island": ISLAND,
        "terrain": terrain,
        "ambient": ambient or [],
        "details": details or {},
        "hooks": hooks or [],
        "safe": safe,
    }
    if hidden:
        room["hidden"] = True
        room["discovery"] = hidden
    return room


_T11 = "The passage is only 1.1 m wide, so two fighters cannot stand abreast and sweeping blows scrape the bone lined walls."
_T09 = "The tunnel narrows to 0.9 m and the ceiling drops to 1.7 m, so tall folk must stoop and a party can only pass single file."

ROOMS = [
    _room(
        "rm_wharf", "Ravenmoor Wharf",
        "The ferry bumps against a wharf of black timber, slick with weed and old rain. Iron bollards shaped like hunched ravens hold the mooring ropes, and a single hooded lantern burns green above the ticket hut, where no clerk has sat for years. Beyond the planks the land rises into grey fog, and somewhere inland a bell tolls once and falls silent. The wharf is about 9 m wide and open to the sky. A road of ash packed gravel leads north toward the causeway.",
        {"north": "rm_causeway_south", "down": "rm_ferrymans_cache"},
        9.0, None, "open", sound_mask="surf_roar", sight_mask="fog",
        monsters=["rm_wharf_ghoul"], terrain="wharf", safe=True,
        ambient=["A rope creaks against a raven bollard.", "The foghorn of the departing ferry moans out on the water."],
        details={"plank": "One plank near the ticket hut sits slightly proud of the others. It looks loose.",
                 "lantern": "The hooded lantern burns with a cold green flame that gives off no heat."},
        hooks=["ferry_arrival", "hidden_room_entrance", "quest_giver_mourning_widow"],
    ),
    _room(
        "rm_ferrymans_cache", "The Ferryman's Cache",
        "Beneath the loose plank a cramped crawlspace opens between the wharf pilings, smelling of tar, brine and old candle wax. A tin box sits on a ledge above the tide line, wrapped in oilcloth, beside a coil of rope and a ferryman's tally stick notched with hundreds of crossings. The last notches are cut deep and frantic. The space is about 2 m wide and barely 1.2 m high. The only way out is up, back onto the wharf.",
        {"up": "rm_wharf"},
        2.0, 1.2, "confined", sight_mask="darkness", terrain="crawlspace",
        ambient=["Water slaps softly against the pilings below."],
        details={"tally": "The tally stick ends with a row of notches and a scratched word: THEY COME BACK."},
        hooks=["hidden_room", "ferrymans_tally_lore"], hidden="hidden",
    ),
    _room(
        "rm_causeway_south", "Ash-Lantern Causeway",
        "A raised causeway of packed ash and fitted stone runs north across a tidal marsh, its edges dropping away into black reeds. Iron posts line both sides, each holding a lantern filled with pale ash instead of oil, and yet each one glows with a dim orange light. The fog lies low over the marsh, swallowing the reeds and muffling the cries of unseen birds. The causeway is about 4 m wide. The wharf lies south, and the lanterns continue north.",
        {"south": "rm_wharf", "north": "rm_causeway_middle"},
        4.0, None, "open", sight_mask="fog",
        monsters=["rm_marsh_drowned"], terrain="causeway",
        ambient=["Reeds rustle though there is no wind.", "Something wades slowly through the marsh below the stones."],
        details={"lanterns": "Each lantern holds grey ash that glows from within. The ash is warm, like the embers of a funeral pyre."},
    ),
    _room(
        "rm_causeway_middle", "Lantern Row",
        "Halfway along the causeway the lantern posts crowd closer together, and the fog thickens until the lights ahead are only soft halos. Offerings hang from the posts: wilted flowers, locks of hair tied with black ribbon, and small clay bells that never ring. The stones underfoot are worn into a shallow groove by generations of funeral processions. The causeway is about 4 m wide here. It runs south back toward the wharf and north toward the moor.",
        {"south": "rm_causeway_south", "north": "rm_causeway_north"},
        4.0, None, "open", sight_mask="fog",
        monsters=["rm_lantern_wraith"], terrain="causeway",
        ambient=["A clay bell swings on its ribbon without a sound.", "Footsteps seem to follow a pace behind, then stop when you turn."],
        details={"offerings": "The offerings are for the dead who never reached the abbey. Some ribbons carry names."},
        hooks=["lantern_wraith_ambush"],
    ),
    _room(
        "rm_causeway_north", "The Last Ash Lantern",
        "The causeway ends at a tall lantern post crowned with a raven carved from bog oak. Its ash lantern burns brighter than the others, throwing a circle of orange light onto the stones. Beyond it the ground climbs into open moorland, where leaning grave markers poke out of the fog like broken teeth. Thunder mutters somewhere over the hills. The causeway is about 5 m wide at its end. South leads back along the lanterns, and north climbs onto the Mourning Moor.",
        {"south": "rm_causeway_middle", "north": "rm_moor_gate"},
        5.0, None, "open", sound_mask="thunderstorm", sight_mask="fog",
        monsters=["rm_bone_hound"], terrain="causeway",
        ambient=["Thunder rolls across the moor.", "A hound howls far off, and another answers."],
        details={"raven": "The bog oak raven has no eyes. Someone has scratched tally marks into its breast."},
    ),
    _room(
        "rm_moor_gate", "Mourning Gate",
        "Two pillars of grey granite flank the road onto the moor, joined by a rusted arch hung with iron ravens. A gate of black bars stands open, one half sagging off its hinge, and a weathered sign warns mourners to keep to the path and never answer a voice calling their name. Fog drifts through the bars in slow ribbons. The gateway is about 6 m wide. The causeway lies south, and the Mourning Moor opens to the north.",
        {"south": "rm_causeway_north", "north": "rm_mourning_moor"},
        6.0, None, "open", sight_mask="fog", terrain="gate",
        ambient=["The sagging gate groans on its hinge.", "A voice far out on the moor seems to call a name."],
        details={"sign": "The sign reads: KEEP TO THE PATH. DO NOT ANSWER YOUR NAME."},
        hooks=["quest_giver_grave_keeper"],
    ),
    _room(
        "rm_mourning_moor", "The Mourning Moor",
        "The moor stretches away on every side, a rolling waste of heather, peat and standing water under a ceiling of fog. Grave markers lean at every angle, some carved with names, others worn smooth, and here and there a stone angel has lost its face to the weather. The path is a line of flat stones sunk into the peat. The moor is open and wide, dozens of meters across. The gate lies south, a sunken hollow lies east, a gallows hill rises west, and the path continues north.",
        {"south": "rm_moor_gate", "east": "rm_sunken_hollow", "west": "rm_gallows_hill", "north": "rm_widow_road"},
        30.0, None, "open", sight_mask="fog",
        monsters=["rm_moor_ghoul", "rm_grave_crow"], terrain="moor",
        ambient=["Heather whispers in a cold breeze.", "A crow croaks from a leaning stone."],
        details={"markers": "Most markers name people who died in the same winter, long ago."},
    ),
    _room(
        "rm_sunken_hollow", "The Sunken Hollow",
        "The ground dips into a hollow where rainwater gathers in a black pool ringed by reeds and drowned grave markers. Coffin planks float at the edges, and the fog sits so thick on the water that the far bank is invisible. The air smells of rot and wet earth. The hollow is about 14 m across. The only way out is west, back to the Mourning Moor.",
        {"west": "rm_mourning_moor"},
        14.0, None, "open", sight_mask="fog",
        monsters=["rm_drowned_mourner", "rm_moor_ghoul"], terrain="bog",
        ambient=["Bubbles rise in the black pool and burst.", "A coffin plank bumps against a drowned stone."],
        details={"pool": "Shapes lie beneath the water, pale and still, wrapped in funeral cloth."},
    ),
    _room(
        "rm_gallows_hill", "Gallows Hill",
        "A low hill rises above the fog of the moor, crowned by a gallows of weathered timber. Three nooses hang from the crossbeam, swaying gently, and the ground beneath is bare and packed hard. Storm clouds boil overhead, and thunder cracks so close that the hill seems to shake. From here the broken roof of an abbey can be glimpsed to the north when lightning flashes. The hilltop is about 12 m across. The Mourning Moor lies east.",
        {"east": "rm_mourning_moor"},
        12.0, None, "open", sound_mask="thunderstorm",
        monsters=["rm_hanged_revenant"], terrain="hill",
        ambient=["Thunder cracks overhead.", "The nooses creak as they sway."],
        details={"gallows": "Names are carved into the crossbeam, each crossed out with a single stroke."},
        hooks=["storm_lightning_reveal"],
    ),
    _room(
        "rm_widow_road", "Widow's Road",
        "The path becomes a road of cracked flagstones, lined with statues of veiled women holding stone candles. Many of the statues have been beheaded, and their heads lie in the grass with their carved veils still intact. Fog pools between them, and the road runs straight toward a distant wall. The road is about 5 m wide. The Mourning Moor lies south, and the road ends north at a pair of tall gates.",
        {"south": "rm_mourning_moor", "north": "rm_necropolis_gates"},
        5.0, None, "open", sight_mask="fog",
        monsters=["rm_veiled_wraith"], terrain="road",
        ambient=["Stone candle flames are carved mid flicker.", "A veil of mist slides between the statues."],
        details={"statues": "Each statue is carved with a different widow's face beneath the veil. One face looks freshly cut."},
    ),
    _room(
        "rm_necropolis_gates", "Gates of the Necropolis",
        "A wall of black stone runs east and west into the fog, pierced by gates of wrought iron worked into a tangle of thorns and ravens. The gates stand shut but unlocked, and beside them a stone golem sits slumped on a plinth, its chest cracked open and empty where a key once rested. Beyond the bars lies a city of graves, row upon row of tombs and mausoleums. The gateway is about 7 m wide. Widow's Road runs south, and the grave city lies north.",
        {"south": "rm_widow_road", "north": "rm_grave_rows"},
        7.0, None, "open", sight_mask="fog",
        monsters=["rm_gate_golem"], terrain="gate",
        ambient=["The iron gates tick as they cool in the damp.", "Stone grinds softly somewhere nearby."],
        details={"golem": "The golem's chest is hollow. Old scratches around the opening suggest the key was torn free."},
        hooks=["classic_necropolis_golem_key"],
    ),
    _room(
        "rm_grave_rows", "Rows of the Necropolis",
        "Tombs crowd both sides of a narrow avenue, stone houses for the dead with iron doors and carved family crests. Some doors hang open, and the darkness inside smells of dust and old flowers. The fog is thinner here, held back by the walls, but the light is grey and flat. The avenue is about 4 m wide. The gates lie south, a mausoleum stands east, and the avenue climbs north toward the sunken abbey.",
        {"south": "rm_necropolis_gates", "east": "rm_black_mausoleum", "north": "rm_abbey_steps"},
        4.0, None, "open",
        monsters=["rm_tomb_skeleton", "rm_crypt_stalker"], terrain="graveyard",
        ambient=["An iron door creaks open somewhere down the row.", "Gravel crunches under slow footsteps."],
        details={"crests": "The crests show ravens, bells and a key. The bell crest belongs to the abbey."},
    ),
    _room(
        "rm_black_mausoleum", "The Black Mausoleum",
        "Inside the mausoleum the air is cold and perfectly still. Stone shelves hold coffins of dark wood, most of them shut with iron bands, and a carved angel kneels at the far end with its hands over its eyes. No light enters from outside, and the darkness is thick enough to swallow a torch flame to a dull glow. The chamber is about 6 m wide with a vaulted ceiling 4 m high. The only exit is west, back to the grave rows.",
        {"west": "rm_grave_rows"},
        6.0, 4.0, "confined", sight_mask="darkness",
        monsters=["rm_mausoleum_vampire"], terrain="mausoleum",
        ambient=["A coffin lid shifts a finger's width and settles.", "Something breathes slowly in the dark."],
        details={"angel": "The kneeling angel covers its eyes. Beneath its hands, someone has carved: DO NOT WAKE HER."},
        hooks=["vampire_ambush_in_darkness"],
    ),
    _room(
        "rm_abbey_steps", "Steps of the Sunken Abbey",
        "Broad steps climb toward the Sunken Abbey, though the building has sunk rather than the steps risen, so that its great doors stand half buried in mud and floodwater. Broken saints line the stair, and rainwater pours from their empty hands. Above, the belltower leans against the storm sky. The steps are about 8 m wide. The grave rows lie south, and the abbey doors open north.",
        {"south": "rm_grave_rows", "north": "rm_abbey_nave"},
        8.0, None, "open", sound_mask="thunderstorm",
        monsters=["rm_bone_hound"], terrain="steps",
        ambient=["Rain drums on the broken saints.", "Thunder shakes the leaning belltower."],
        details={"doors": "The abbey doors are carved with a choir of nuns, their mouths open in song."},
    ),
    _room(
        "rm_abbey_nave", "Flooded Nave of the Sunken Abbey",
        "The nave of the abbey lies under ankle deep black water that reflects the broken vault above. Pews float or lean in rows, and the altar at the far end is split down the middle, its cloth long rotted away. Stained glass windows hang in shards, and through them the storm flickers. The nave is about 16 m wide and the vault rises 12 m overhead. The steps lie south, the cloister lies east, a stair descends west, and a door north leads to the belltower.",
        {"south": "rm_abbey_steps", "east": "rm_cloister", "west": "rm_ossuary_stair", "north": "rm_belltower_door"},
        16.0, 12.0, "confined", sound_mask="thunderstorm",
        monsters=["rm_wailing_nun"], terrain="abbey",
        ambient=["Water drips from the broken vault into the flood.", "A woman's voice rises in a long, broken wail."],
        details={"altar": "The split altar holds a rusted bell clapper, too heavy for one person to lift easily."},
        hooks=["wailing_nun_scream_mask"],
    ),
    _room(
        "rm_cloister", "The Drowned Cloister",
        "A square cloister surrounds a garden that has become a pond, its covered walk lined with slender columns and faded frescoes of saints. Rain falls straight into the pond, and the frescoes weep streaks of pigment down the walls. On the west wall a painted saint is cracked from crown to foot. The walk is about 3 m wide and the vaulted roof is 3.5 m high. The nave lies west, and the old scriptorium lies east.",
        {"west": "rm_abbey_nave", "east": "rm_scriptorium", "in": "rm_weeping_cell"},
        3.0, 3.5, "confined",
        monsters=["rm_cloister_nun"], terrain="cloister",
        ambient=["Rain patters into the flooded garden.", "Pigment drips from a saint's painted eyes."],
        details={"saint": "The cracked saint on the west wall can be pushed. The crack runs along a hidden seam."},
        hooks=["hidden_room_entrance"],
    ),
    _room(
        "rm_weeping_cell", "The Weeping Nun's Cell",
        "Behind the cracked saint a narrow cell holds a stone bed, a prayer stool and a wall covered from floor to ceiling in scratched prayers. The scratches are desperate and overlapping, hundreds of them, all begging for the bell to stop ringing. A skeleton in a nun's habit sits on the stool, facing the wall, a quill of bone still in its fingers. The cell is about 2.5 m wide and 2.2 m high. The only way out leads back to the cloister.",
        {"out": "rm_cloister"},
        2.5, 2.2, "confined", sight_mask="darkness",
        terrain="cell",
        ambient=["The scratched prayers seem to shift when the light moves."],
        details={"prayers": "One prayer is written larger than the rest: THE ABBOT RANG IT ONCE FOR EACH OF US."},
        hooks=["hidden_room", "weeping_nun_journal_lore"], hidden="hidden",
    ),
    _room(
        "rm_scriptorium", "The Ruined Scriptorium",
        "Desks stand in rows beneath tall windows, their surfaces buried under swollen books and scattered quills. Ink has run across the floor in black rivers, dried now into cracked maps of nowhere. A lectern near the hearth holds a single open volume, its pages strangely dry. The room is about 9 m wide and 5 m high. The cloister lies west.",
        {"west": "rm_cloister"},
        9.0, 5.0, "confined",
        monsters=["rm_ink_wraith"], terrain="scriptorium",
        ambient=["Pages flutter though the windows are shut.", "A quill rolls off a desk and clicks on the floor."],
        details={"lectern": "The open volume lists the abbey's bells and the order in which they were rung for the dead."},
        hooks=["quest_abbey_bell_ledger"],
    ),
    _room(
        "rm_ossuary_stair", "Ossuary Stair",
        "A spiral stair of worn stone winds down from the nave into the earth, its walls set with skulls arranged in neat rows. The air grows colder with every step, and the smell of old bone rises from below. Water trickles down the wall in a thin black line. The stairwell is about 2 m wide. The nave lies east at the top, and the stair continues down into the ossuary.",
        {"east": "rm_abbey_nave", "down": "rm_ossuary_gate"},
        2.0, 2.4, "tight", sight_mask="darkness",
        monsters=["rm_stair_skeleton"], terrain="stair",
        ambient=["Water trickles down the skull lined wall.", "Bones click faintly somewhere below."],
    ),
    _room(
        "rm_ossuary_gate", "Gate of Bones",
        "At the foot of the stair an archway built entirely of stacked femurs opens into the ossuary. Skulls grin from the keystone, and a rusted iron gate hangs open, its lock broken from the inside. The darkness beyond is complete. " + _T11 + " The stair climbs up, and the passage continues north.",
        {"up": "rm_ossuary_stair", "north": "rm_femur_passage"},
        1.1, 2.0, "tight", sight_mask="darkness",
        monsters=["rm_crypt_stalker"], terrain="ossuary",
        ambient=["The broken lock rattles softly.", "A dry scraping sound comes from the passage ahead."],
    ),
    _room(
        "rm_femur_passage", "Femur Passage",
        "The walls here are built of thigh bones laid end to end, thousands of them, their pale lengths catching any light like rows of dull candles. The floor is packed bone dust that muffles every step. " + _T11 + " The passage runs south to the Gate of Bones and north deeper into the ossuary.",
        {"south": "rm_ossuary_gate", "north": "rm_skull_gallery"},
        1.1, 1.9, "tight", sight_mask="darkness",
        monsters=["rm_bone_hound"], terrain="ossuary",
        ambient=["Bone dust stirs around your feet.", "Claws click somewhere ahead."],
    ),
    _room(
        "rm_skull_gallery", "Skull Gallery",
        "Skulls fill every surface of this gallery, stacked in patterns that form spirals, crosses and staring faces. Some still hold teeth, and a few wear scraps of funeral ribbon. The air is dry and cold, and the silence feels watchful. " + _T11 + " The passage runs south, a crawl leads west, and a low arch opens east.",
        {"south": "rm_femur_passage", "west": "rm_bone_crawl", "east": "rm_choir_crypt"},
        1.1, 1.9, "tight", sight_mask="darkness",
        monsters=["rm_ossuary_skeleton", "rm_crypt_stalker"], terrain="ossuary",
        ambient=["A skull tumbles from its stack and rolls to a stop.", "Ribbon flutters on a skull."],
    ),
    _room(
        "rm_bone_crawl", "The Bone Crawl",
        "A cramped crawl leads west between walls of packed bones, the ceiling so low that the skulls above brush against hair and helmets. Scratch marks score the floor, long and deep, as if something was dragged through against its will. The crawl closes in between the bone walls until shoulders brush skulls on both sides, and the roof stays low the whole way. The gallery lies east, and the crawl ends west in a small chamber.",
        {"east": "rm_skull_gallery", "west": "rm_abbot_reliquary_antechamber"},
        0.9, 1.7, "tight", sight_mask="darkness",
        monsters=["rm_crawl_stalker"], terrain="ossuary",
        ambient=["Something scrapes along the bones ahead.", "Dust sifts down from the ceiling."],
        hooks=["single_file_tunnel", "trap_assassin_bonus"],
    ),
    _room(
        "rm_abbot_reliquary_antechamber", "Chamber of the Silent Abbot",
        "The crawl opens into a small round chamber where a stone coffin stands upright against the far wall, its lid carved with the figure of an abbot holding a bell. The lid has been pushed aside. Bones litter the floor in a ring around the coffin, as if arranged for a ritual. The chamber is small enough that the upright coffin seems to crowd it, and the roof curves low overhead. The only exit is east, back through the crawl.",
        {"east": "rm_bone_crawl"},
        0.9, 1.8, "tight", sound_mask="screams", sight_mask="darkness",
        monsters=["rm_silent_abbot_shade"], terrain="ossuary",
        ambient=["A thin scream echoes from nowhere and fades.", "The coffin lid grinds against stone."],
        details={"coffin": "The upright coffin is empty, but the inside of the lid is scratched with bell tally marks."},
    ),
    _room(
        "rm_choir_crypt", "Crypt of the Wailing Choir",
        "A vaulted crypt holds the stone seats of the abbey choir, arranged in a half circle facing a broken lectern. The skeletons of nuns still sit in their places, habits rotted to grey rags, jaws hanging open. Their voices never stopped, and the crypt rings with overlapping screams that drown out every other sound. The crypt is about 5 m wide and 3 m high. The gallery lies west, and a narrow stair climbs up.",
        {"west": "rm_skull_gallery", "up": "rm_belltower_door"},
        5.0, 3.0, "confined", sound_mask="screams", sight_mask="darkness",
        monsters=["rm_wailing_choir_nun", "rm_wailing_nun"], terrain="crypt",
        ambient=["The choir screams in ragged harmony.", "A jawbone clacks in time with the wailing."],
        hooks=["scream_mask_hearing_counter"],
    ),
    _room(
        "rm_belltower_door", "Foot of the Belltower",
        "A square chamber at the foot of the belltower holds coiled bell ropes, thick as a wrist and furred with mould. The ropes rise through a hole in the ceiling into darkness. Rain leaks through the stone and pools on the floor, and the walls shake faintly when thunder rolls. The chamber is about 5 m wide. The nave lies south, a stair descends to the crypt, and the tower stair climbs up to the keep.",
        {"south": "rm_abbey_nave", "down": "rm_choir_crypt", "up": "rm_belltower_keep"},
        5.0, 6.0, "confined", sound_mask="thunderstorm",
        monsters=["rm_rope_hanged"], terrain="tower",
        ambient=["The bell ropes sway slightly.", "Thunder booms and the tower shudders."],
    ),
    _room(
        "rm_belltower_keep", "Belltower Keep",
        "The top of the tower opens into a stone chamber beneath the belfry, where the Abbot of the Sunken Abbey kept his vigil. A lectern stands beside a rack of three cracked hand bells, and tall arched openings look out over the moor and the storm lashed sea. Above, the great bell hangs cracked and silent. The chamber is about 8 m wide and 7 m high. The stair leads down.",
        {"down": "rm_belltower_door", "in": "rm_reliquary"},
        8.0, 7.0, "confined", sound_mask="thunderstorm",
        monsters=["rm_abbot_revenant"], terrain="tower",
        ambient=["The cracked bell hums faintly in the wind.", "Rain lashes through the arched openings."],
        details={"hand bells": "Three cracked hand bells hang in a rack. The lectern is carved with a sequence of three notes.",
                 "lectern": "The carving shows a low note, a high note, then a low note."},
        hooks=["boss_abbot_revenant", "secret_room_puzzle"],
    ),
    _room(
        "rm_reliquary", "Reliquary of Saint Orvaine",
        "A hidden door behind the lectern opens into a small reliquary lined with gold leaf, dulled by centuries of damp. A glass casket holds the bones of a saint wrapped in faded silk, and around it lie offerings of silver bells, rings and a sealed scroll. The air smells of myrrh and old incense. The chamber is about 3 m wide and 2.5 m high. The only way out leads back to the Belltower Keep.",
        {"out": "rm_belltower_keep"},
        3.0, 2.5, "confined", sight_mask="darkness",
        monsters=["rm_reliquary_guardian"], terrain="reliquary",
        ambient=["Silver bells chime softly though nothing touches them."],
        details={"scroll": "The sealed scroll bears the abbey's bell crest and the words: FOR THE ONE WHO SILENCES HIM."},
        hooks=["secret_room", "saint_orvaine_relic"], hidden="secret",
    ),
]


_RAVENMOOR_SPECIES = {
    "rm_wharf_ghoul": "wharf_ghoul",
    "rm_marsh_drowned": "drowned_walker",
    "rm_lantern_wraith": "ash_wraith",
    "rm_bone_hound": "bone_hound",
    "rm_moor_ghoul": "moor_ghoul",
    "rm_grave_crow": "grave_crow",
    "rm_drowned_mourner": "drowned_mourner",
    "rm_hanged_revenant": "hanged_revenant",
    "rm_veiled_wraith": "veiled_wraith",
    "rm_gate_golem": "stone_golem",
    "rm_tomb_skeleton": "tomb_skeleton",
    "rm_crypt_stalker": "crypt_stalker",
    "rm_mausoleum_vampire": "vampire",
    "rm_wailing_nun": "wailing_wraith",
    "rm_cloister_nun": "cloister_wraith",
    "rm_ink_wraith": "ink_wraith",
    "rm_stair_skeleton": "skeletal_guard",
    "rm_ossuary_skeleton": "ossuary_skeleton",
    "rm_crawl_stalker": "crypt_stalker",
    "rm_silent_abbot_shade": "abbot_shade",
    "rm_wailing_choir_nun": "choir_wraith",
    "rm_rope_hanged": "hanged_revenant",
    "rm_abbot_revenant": "abbot_revenant",
    "rm_reliquary_guardian": "reliquary_golem",
}


def _monster(mid, key, short, aliases, room, level, hp, dmg, xp, attack, desc,
             loot=None, behavior=None, count=1, flags=None, species=None):
    return {
        "id": mid, "species": species or _RAVENMOOR_SPECIES.get(mid, mid.replace("rm_", "")),
        "key": key, "short": short, "aliases": aliases, "room": room,
        "level": level, "hp": hp, "dmg": list(dmg), "xp": xp, "attack": attack,
        "desc": desc, "loot": loot or [], "behavior": behavior or {},
        "count": count, "flags": flags or [],
    }


_UNDEAD = {"undead": True}

MONSTERS = [
    _monster("rm_wharf_ghoul", "a dripping wharf ghoul", "dripping wharf ghoul",
             ["ghoul", "wharf ghoul", "dripping ghoul"], "rm_wharf", 12, 150, (8, 16), 180, "claws",
             "A dripping wharf ghoul crouches behind the ticket hut, its grey skin slick with harbor water and its fingers ending in cracked yellow nails. It watches the ferry with the patience of something that has learned when the living arrive.",
             loot=["ghoul_claw", "grave_coin"], behavior=dict(_UNDEAD, ambush_in_fog=True)),
    _monster("rm_marsh_drowned", "a drowned marsh walker", "drowned marsh walker",
             ["drowned", "marsh walker", "walker"], "rm_causeway_south", 13, 170, (9, 17), 200, "grasps",
             "A drowned marsh walker hauls itself up from the reeds beside the causeway, water streaming from a funeral shroud tangled with weed. Its swollen hands reach for the ankles of anyone passing above.",
             loot=["shroud_cloth"], behavior=dict(_UNDEAD, pulls_toward_marsh=True)),
    _monster("rm_lantern_wraith", "an ash lantern wraith", "ash lantern wraith",
             ["wraith", "lantern wraith", "ash wraith"], "rm_causeway_middle", 15, 160, (10, 20), 260, "chills",
             "An ash lantern wraith drifts between the glowing posts, a thin figure of smoke and grey ash wearing the outline of a mourner's cloak. Where it passes, the lanterns dim and the cold deepens.",
             loot=["ash_lantern_ember"], behavior=dict(_UNDEAD, incorporeal=True, hidden_in_fog=True),
             flags=["incorporeal"]),
    _monster("rm_bone_hound", "a lean bone-hound", "lean bone-hound",
             ["hound", "bone hound", "bone-hound"], "rm_causeway_north", 14, 140, (10, 18), 230, "bites",
             "A lean bone-hound pads along the stones, its hide long gone so that pale ribs and knotted sinew show through. Its eyes are two cold blue sparks, and it hunts in silence until it is close enough to leap.",
             loot=["hound_fang"], behavior=dict(_UNDEAD, pack_hunter=True, silent_until_leap=True), count=2),
    _monster("rm_moor_ghoul", "a peat-stained moor ghoul", "peat-stained moor ghoul",
             ["ghoul", "moor ghoul", "peat ghoul"], "rm_mourning_moor", 15, 190, (10, 19), 250, "rends",
             "A peat-stained moor ghoul rises from behind a leaning grave marker, caked in black earth from the graves it has dug open. Bits of rotted cloth cling to its shoulders, and its jaw works constantly.",
             loot=["ghoul_claw", "grave_coin"], behavior=dict(_UNDEAD, burrows_in_peat=True), count=2),
    _monster("rm_grave_crow", "a carrion grave crow", "carrion grave crow",
             ["crow", "grave crow", "carrion crow"], "rm_mourning_moor", 12, 90, (6, 12), 140, "pecks",
             "A carrion grave crow perches on a faceless stone angel, larger than any living crow and ragged with missing feathers. It watches with pale eyes and screams to call others when prey appears.",
             loot=["black_feather"], behavior={"flies": True, "calls_allies": "rm_moor_ghoul"}, count=3),
    _monster("rm_drowned_mourner", "a drowned mourner", "drowned mourner",
             ["mourner", "drowned mourner"], "rm_sunken_hollow", 16, 210, (11, 20), 290, "embraces",
             "A drowned mourner stands waist deep in the black pool, dressed in the black veil and gown of a funeral guest. It holds out its arms as if to comfort, and its grip is cold and crushing.",
             loot=["mourning_veil", "grave_coin"], behavior=dict(_UNDEAD, grapple=True)),
    _monster("rm_hanged_revenant", "the hanged revenant", "hanged revenant",
             ["revenant", "hanged man", "hanged revenant"], "rm_gallows_hill", 19, 300, (14, 26), 420, "throttles",
             "The hanged revenant swings beneath the gallows with a frayed noose still knotted at its throat. When lightning flashes it drops to the ground, head lolling, and walks toward the living with outstretched hands.",
             loot=["frayed_noose", "grave_coin"], behavior=dict(_UNDEAD, empowered_by_storm=True)),
    _monster("rm_veiled_wraith", "a veiled widow wraith", "veiled widow wraith",
             ["wraith", "widow", "widow wraith", "veiled wraith"], "rm_widow_road", 17, 200, (12, 22), 330, "wails at",
             "A veiled widow wraith glides between the beheaded statues, her black veil stirring though the air is still. Her face is never seen, but her grief pours out in a cold that numbs the hands.",
             loot=["mourning_veil"], behavior=dict(_UNDEAD, incorporeal=True, hidden_in_fog=True),
             flags=["incorporeal"]),
    _monster("rm_gate_golem", "the necropolis gate golem", "necropolis gate golem",
             ["golem", "gate golem", "stone golem"], "rm_necropolis_gates", 22, 480, (16, 30), 600, "slams",
             "The necropolis gate golem rises from its plinth with a grinding of stone, twice the height of a man and carved with thorns and ravens. Its cracked chest gapes open, and it guards the gates as it has for centuries.",
             loot=["golem_gate_key", "golem_stone_heart"], behavior={"construct": True, "guards_exit": "north", "drops_key": True}),
    _monster("rm_tomb_skeleton", "a rust-armoured tomb skeleton", "rust-armoured tomb skeleton",
             ["skeleton", "tomb skeleton"], "rm_grave_rows", 16, 180, (11, 19), 270, "slashes",
             "A rust-armoured tomb skeleton steps from an open tomb door, still wearing the corroded mail of a household guard. It raises a notched sword and takes its old post across the avenue.",
             loot=["rusted_grave_sword", "grave_coin"], behavior=dict(_UNDEAD, resistant_to_piercing=True), count=2),
    _monster("rm_crypt_stalker", "a crypt stalker", "crypt stalker",
             ["stalker", "crypt stalker"], "rm_grave_rows", 18, 220, (13, 23), 360, "rakes",
             "A crypt stalker clings to the shadowed side of a tomb, long limbed and hairless, with fingers like hooked bone needles. It moves without a sound and strikes from darkness at the back of the neck.",
             loot=["stalker_needle"], behavior=dict(_UNDEAD, stealthy=True, backstab_in_darkness=True)),
    _monster("rm_mausoleum_vampire", "Lady Mourne, the sleeping vampire", "Lady Mourne",
             ["vampire", "lady", "mourne", "lady mourne"], "rm_black_mausoleum", 26, 520, (18, 32), 820, "bites",
             "Lady Mourne rises from an iron banded coffin, pale as candle wax, in a gown of black velvet that has outlasted every mourner who laid her there. Her eyes are dark red, and she smiles as if greeting a guest she expected.",
             loot=["mourne_signet", "vampire_fang"], behavior=dict(_UNDEAD, drains_life=True, fears_sunlight=True, hidden_in_darkness=True)),
    _monster("rm_wailing_nun", "a wailing nun", "wailing nun",
             ["nun", "wailing nun"], "rm_abbey_nave", 19, 240, (12, 24), 400, "wails at",
             "A wailing nun stands in the flooded nave, her habit heavy with black water and her face hidden by a rotted veil. Her endless cry fills the air and leaves listeners dizzy and deaf to anything else.",
             loot=["nun_rosary"], behavior=dict(_UNDEAD, scream_masks_sound=True, fear_aura=True)),
    _monster("rm_cloister_nun", "a silent cloister nun", "silent cloister nun",
             ["nun", "cloister nun", "silent nun"], "rm_cloister", 18, 230, (12, 21), 370, "strikes",
             "A silent cloister nun walks the flooded cloister with her hands folded, her habit faded to the colour of old bone. She makes no sound at all, which is somehow worse than the wailing.",
             loot=["nun_rosary", "grave_coin"], behavior=dict(_UNDEAD, silent=True)),
    _monster("rm_ink_wraith", "an ink-stained scribe wraith", "ink-stained scribe wraith",
             ["wraith", "scribe", "scribe wraith", "ink wraith"], "rm_scriptorium", 18, 210, (12, 22), 380, "blinds with ink",
             "An ink-stained scribe wraith rises from the ruined desks, its robes blotted black and its fingers dripping ink that never dries. It flings ink at the eyes of intruders and writes their names in the air.",
             loot=["abbey_bell_ledger"], behavior=dict(_UNDEAD, incorporeal=True, blinds=True),
             flags=["incorporeal"]),
    _monster("rm_stair_skeleton", "a skull-stair skeleton", "skull-stair skeleton",
             ["skeleton", "stair skeleton"], "rm_ossuary_stair", 17, 190, (11, 20), 300, "claws",
             "A skull-stair skeleton crouches on the spiral steps, bones yellowed and polished by centuries of damp. It waits in the dark for the sound of footsteps and then throws itself downward.",
             loot=["grave_coin"], behavior=dict(_UNDEAD, knockdown_attack=True)),
    _monster("rm_ossuary_skeleton", "an ossuary bone guard", "ossuary bone guard",
             ["skeleton", "bone guard", "ossuary guard"], "rm_skull_gallery", 20, 260, (14, 24), 450, "hacks",
             "An ossuary bone guard stands among the stacked skulls, pieced together from the bones of many different dead. Its mismatched limbs move with jerky strength, and it carries a heavy bone cleaver.",
             loot=["bone_cleaver", "grave_coin"], behavior=dict(_UNDEAD, narrow_space_bonus=True)),
    _monster("rm_crawl_stalker", "a crawling crypt stalker", "crawling crypt stalker",
             ["stalker", "crypt stalker", "crawling stalker"], "rm_bone_crawl", 21, 250, (15, 26), 500, "rakes",
             "A crawling crypt stalker folds its long limbs to fit the cramped tunnel, moving on all fours with horrible speed. In the narrow crawl it cannot be flanked, and its needle fingers find every gap in armour.",
             loot=["stalker_needle"], behavior=dict(_UNDEAD, stealthy=True, narrow_space_bonus=True)),
    _monster("rm_silent_abbot_shade", "the shade of the Silent Abbot", "shade of the Silent Abbot",
             ["shade", "abbot", "silent abbot"], "rm_abbot_reliquary_antechamber", 24, 380, (16, 28), 700, "curses",
             "The shade of the Silent Abbot seeps from the upright coffin, a tall robed figure whose mouth is sewn shut with silver thread. Though silent itself, its presence fills the chamber with the screams of others.",
             loot=["silver_mouth_thread", "abbot_seal_ring"], behavior=dict(_UNDEAD, incorporeal=True, curse_on_hit=True),
             flags=["incorporeal", "miniboss"]),
    _monster("rm_wailing_choir_nun", "the choirmistress of the wailing choir", "choirmistress of the wailing choir",
             ["nun", "choirmistress", "choir nun"], "rm_choir_crypt", 23, 360, (15, 27), 650, "conducts a scream at",
             "The choirmistress of the wailing choir stands at the broken lectern, taller than the seated nuns, a baton of bone raised in one hand. When she lowers it, every skeleton in the crypt screams at once.",
             loot=["bone_baton", "nun_rosary"], behavior=dict(_UNDEAD, scream_masks_sound=True, summons="rm_wailing_nun"),
             flags=["miniboss"]),
    _monster("rm_rope_hanged", "a bell-rope hanged man", "bell-rope hanged man",
             ["hanged", "hanged man", "rope hanged"], "rm_belltower_door", 20, 270, (13, 24), 460, "lashes",
             "A bell-rope hanged man dangles from one of the mould furred ropes, swaying gently above the flooded floor. His hands are bound, yet the rope moves at his will and lashes out like a whip.",
             loot=["bell_rope_coil"], behavior=dict(_UNDEAD, reach_attack=True)),
    _monster("rm_tower_gargoyle", "a storm-worn gargoyle", "storm-worn gargoyle",
             ["gargoyle", "storm gargoyle"], "rm_belltower_door", 22, 400, (15, 28), 560, "dives at",
             "A storm-worn gargoyle clings to the tower wall beside an arrow slit, its stone wings chipped by centuries of rain and lightning. It looks like a carving until it spreads its wings and dives.",
             loot=["gargoyle_wing_shard"], behavior={"construct": True, "flies": True, "feigns_statue": True}),
    _monster("rm_abbot_revenant", "Abbot Morvane, the Bell Revenant", "Abbot Morvane",
             ["abbot", "revenant", "morvane", "abbot morvane", "bell revenant"], "rm_belltower_keep", 32, 1400, (24, 42), 2400, "tolls doom upon",
             "Abbot Morvane, the Bell Revenant, stands beneath the cracked great bell in vestments stiff with age, a bronze crozier in his hand. His face is a mask of calm devotion, and with every toll of the bell the dead of Ravenmoor stir in their graves.",
             loot=["morvane_crozier", "cracked_bell_shard", "abbot_seal_ring"],
             behavior=dict(_UNDEAD, boss=True, phases=3, bell_toll_summons=["rm_bone_hound", "rm_tomb_skeleton"],
                           storm_empowers=True),
             flags=["boss"]),
    _monster("rm_reliquary_guardian", "the gilded reliquary guardian", "gilded reliquary guardian",
             ["guardian", "reliquary guardian", "gilded guardian"], "rm_reliquary", 28, 700, (20, 34), 1200, "smites",
             "The gilded reliquary guardian kneels beside the glass casket, a suit of ceremonial armour plated in dull gold and filled with cold blue light. It rises to defend the bones of Saint Orvaine from any hand it judges unworthy.",
             loot=["saint_orvaine_relic", "gilded_gauntlet"], behavior={"construct": True, "holy": True, "tests_alignment": True},
             flags=["guardian"]),
]

LOOT = {
    "ghoul_claw": {"key": "a cracked ghoul claw", "aliases": ["claw", "ghoul claw"], "weight": 0.1,
                   "desc": "A cracked yellow claw from a ghoul. Alchemists steep it in grave dirt for numbing draughts."},
    "grave_coin": {"key": "a tarnished grave coin", "aliases": ["coin", "grave coin"], "weight": 0.02,
                   "desc": "A tarnished coin once laid on the eyes of the dead to pay the ferryman."},
    "shroud_cloth": {"key": "a strip of funeral shroud", "aliases": ["shroud", "shroud cloth"], "weight": 0.2,
                     "desc": "A strip of grey funeral shroud, still damp and smelling of marsh water."},
    "ash_lantern_ember": {"key": "a glowing ash ember", "aliases": ["ember", "ash ember"], "weight": 0.05,
                          "desc": "A warm ember of funeral ash that glows without flame. It sheds light even in fog."},
    "hound_fang": {"key": "a bone-hound fang", "aliases": ["fang", "hound fang"], "weight": 0.1,
                   "desc": "A long pale fang from a bone-hound, sharp as a needle."},
    "black_feather": {"key": "a ragged black feather", "aliases": ["feather", "black feather"], "weight": 0.01,
                      "desc": "A ragged black feather from a grave crow. Cartographers use them as quills for night maps."},
    "mourning_veil": {"key": "a black mourning veil", "aliases": ["veil", "mourning veil"], "weight": 0.1,
                      "desc": "A black mourning veil, cold to the touch. Worn over the face, it hides the wearer in fog."},
    "frayed_noose": {"key": "a frayed hangman's noose", "aliases": ["noose", "frayed noose"], "weight": 0.4,
                     "desc": "A frayed noose cut from the gallows on Gallows Hill."},
    "golem_gate_key": {"key": "the iron key of the necropolis gates", "aliases": ["key", "gate key", "iron key"], "weight": 0.5,
                       "desc": "A heavy iron key shaped like a raven, taken from the chest of the gate golem."},
    "golem_stone_heart": {"key": "a stone golem heart", "aliases": ["heart", "stone heart"], "weight": 2.0,
                          "desc": "A heart of carved stone that still hums faintly with the magic that moved the golem."},
    "rusted_grave_sword": {"key": "a rusted grave sword", "aliases": ["sword", "grave sword"], "weight": 2.2,
                           "desc": "A notched sword from a tomb guard, pitted with rust but heavy and balanced."},
    "stalker_needle": {"key": "a crypt stalker finger needle", "aliases": ["needle", "finger needle"], "weight": 0.05,
                       "desc": "A finger bone sharpened to a needle by a crypt stalker."},
    "mourne_signet": {"key": "Lady Mourne's signet ring", "aliases": ["ring", "signet", "mourne signet"], "weight": 0.05,
                      "desc": "A silver signet ring engraved with a raven perched on a coffin."},
    "vampire_fang": {"key": "a slender vampire fang", "aliases": ["fang", "vampire fang"], "weight": 0.02,
                     "desc": "A slender fang, white and slightly curved."},
    "nun_rosary": {"key": "a nun's black rosary", "aliases": ["rosary", "black rosary"], "weight": 0.1,
                   "desc": "A rosary of black beads worn smooth by prayer."},
    "abbey_bell_ledger": {"key": "the abbey bell ledger", "aliases": ["ledger", "bell ledger"], "weight": 0.8,
                          "desc": "A dry ledger listing every bell of the abbey and the order in which they rang for the dead."},
    "bone_cleaver": {"key": "a heavy bone cleaver", "aliases": ["cleaver", "bone cleaver"], "weight": 2.5,
                     "desc": "A heavy cleaver with a blade carved from a single slab of bone."},
    "silver_mouth_thread": {"key": "a length of silver mouth thread", "aliases": ["thread", "silver thread"], "weight": 0.01,
                            "desc": "Silver thread that once sewed shut the mouth of the Silent Abbot."},
    "abbot_seal_ring": {"key": "an abbot's seal ring", "aliases": ["ring", "seal ring", "abbot ring"], "weight": 0.05,
                        "desc": "A bronze seal ring stamped with the abbey's bell crest."},
    "bone_baton": {"key": "a choirmistress's bone baton", "aliases": ["baton", "bone baton"], "weight": 0.2,
                   "desc": "A slender baton of polished bone used to conduct the wailing choir."},
    "bell_rope_coil": {"key": "a coil of mould furred bell rope", "aliases": ["rope", "bell rope"], "weight": 1.5,
                       "desc": "A coil of thick bell rope, furred with mould but still strong."},
    "gargoyle_wing_shard": {"key": "a gargoyle wing shard", "aliases": ["shard", "wing shard"], "weight": 0.9,
                            "desc": "A shard of carved stone from a gargoyle's wing."},
    "morvane_crozier": {"key": "Morvane's bronze crozier", "aliases": ["crozier", "bronze crozier"], "weight": 3.0,
                        "desc": "A bronze crozier topped with a small bell. It hums when undead are near."},
    "cracked_bell_shard": {"key": "a shard of the cracked great bell", "aliases": ["shard", "bell shard"], "weight": 1.2,
                           "desc": "A shard of bronze from the cracked great bell of the Sunken Abbey."},
    "saint_orvaine_relic": {"key": "the relic of Saint Orvaine", "aliases": ["relic", "saint relic", "orvaine relic"], "weight": 0.6,
                            "desc": "A finger bone of Saint Orvaine wrapped in faded silk and set in silver."},
    "gilded_gauntlet": {"key": "a gilded ceremonial gauntlet", "aliases": ["gauntlet", "gilded gauntlet"], "weight": 1.1,
                        "desc": "A ceremonial gauntlet plated in dull gold, cold with the light that once filled it."},
    "ferrymans_tally": {"key": "the ferryman's tally stick", "aliases": ["tally", "tally stick"], "weight": 0.3,
                        "desc": "A ferryman's tally stick notched with hundreds of crossings, the last cut deep and frantic."},
    "weeping_nun_journal": {"key": "the weeping nun's prayer scrap", "aliases": ["scrap", "prayer scrap", "journal"], "weight": 0.05,
                            "desc": "A scrap of cloth torn from a habit, covered in scratched prayers begging for the bell to stop."},
}

QUESTS = [
    {
        "id": "q_lanterns_for_the_widow",
        "title": "Lanterns for the Widow",
        "giver": "Widow Hesper, a mourner waiting at the Ravenmoor Wharf",
        "start_room": "rm_wharf",
        "summary": "Widow Hesper's husband was buried without a lantern on the Ash-Lantern Causeway, and his spirit now wanders the fog as a wraith. She asks for three glowing ash embers to light a lantern for him.",
        "objectives": ["Defeat ash lantern wraiths on Lantern Row", "Collect 3 glowing ash embers", "Return them to Widow Hesper"],
        "rewards": {"xp": 600, "gold": 60, "items": ["mourning_veil"], "task_points": 2},
        "hooks": ["lantern_wraith_ambush"],
    },
    {
        "id": "q_the_golem_gate_key",
        "title": "The Key in the Stone Chest",
        "giver": "Old Tamsin, the grave keeper at the Mourning Gate",
        "start_room": "rm_moor_gate",
        "summary": "Old Tamsin says the necropolis gates were once locked with a raven shaped key kept inside the gate golem. Break the golem and bring back the key so the grave keeper can seal the tombs again.",
        "objectives": ["Defeat the necropolis gate golem", "Take the iron key of the necropolis gates", "Bring it to Old Tamsin"],
        "rewards": {"xp": 1100, "gold": 120, "items": ["rusted_grave_sword"], "task_points": 3},
        "hooks": ["classic_necropolis_golem_key"],
    },
    {
        "id": "q_silence_the_wailing_choir",
        "title": "Silence the Wailing Choir",
        "giver": "Old Tamsin, the grave keeper at the Mourning Gate",
        "start_room": "rm_moor_gate",
        "summary": "The screams of the wailing choir rise from beneath the abbey every night and keep the moor restless. Find the abbey bell ledger in the scriptorium, then defeat the choirmistress in the Crypt of the Wailing Choir.",
        "objectives": ["Recover the abbey bell ledger from the ruined scriptorium", "Reach the Crypt of the Wailing Choir", "Defeat the choirmistress of the wailing choir"],
        "rewards": {"xp": 1500, "gold": 160, "items": ["bone_baton"], "task_points": 4},
        "hooks": ["scream_mask_hearing_counter"],
    },
    {
        "id": "q_the_last_toll",
        "title": "The Last Toll",
        "giver": "Widow Hesper, a mourner waiting at the Ravenmoor Wharf",
        "start_room": "rm_wharf",
        "summary": "Abbot Morvane rang the great bell for every soul he buried, and now he rings it to call them back. Climb the Belltower Keep, defeat the Bell Revenant, and bring back a shard of the cracked bell as proof.",
        "objectives": ["Climb to the Belltower Keep", "Defeat Abbot Morvane, the Bell Revenant", "Bring a shard of the cracked great bell to Widow Hesper"],
        "rewards": {"xp": 3200, "gold": 400, "items": ["morvane_crozier"], "task_points": 6},
        "hooks": ["boss_abbot_revenant"],
    },
    {
        "id": "q_secrets_of_ravenmoor",
        "title": "Secrets of Ravenmoor",
        "giver": "A Cartographers' Guild surveyor at the Ravenmoor Wharf",
        "start_room": "rm_wharf",
        "summary": "The surveyor wants the hidden places of Ravenmoor mapped. Find the Ferryman's Cache, the Weeping Nun's Cell and the Reliquary of Saint Orvaine, and bring back proof from each.",
        "objectives": ["Find the Ferryman's Cache and take the ferryman's tally stick", "Find the Weeping Nun's Cell and take the weeping nun's prayer scrap", "Open the Reliquary of Saint Orvaine"],
        "rewards": {"xp": 1800, "gold": 200, "items": ["black_feather"], "task_points": 5},
        "hooks": ["hidden_room", "secret_room"],
    },
]

GEOMETRY_CLASSES = {
    "open_moor": "width 4 m or more, open sky, sweeping skills allowed",
    "narrow_ossuary": "width 1.1 m, tight, sweeping skills penalized, thrusts gain accuracy",
    "single_file_crawl": "width 0.9 m, ceiling 1.7 m, sweeping skills blocked, single file movement",
    "enclosed_crypt": "confined stone rooms, explosive spells risk backblast",
}


def rooms_by_id():
    return {r["id"]: r for r in ROOMS}


def geometry_class(room):
    if room["width_m"] <= 0.9:
        return "single_file_crawl"
    if room["enclosure"] == "tight":
        return "narrow_ossuary"
    if room["enclosure"] == "confined":
        return "enclosed_crypt"
    return "open_moor"


def validate():
    problems = []
    rooms = rooms_by_id()
    if len(rooms) != len(ROOMS):
        problems.append("duplicate room id")
    if not 20 <= len(ROOMS) <= 28:
        problems.append("room count %d outside 20 to 28" % len(ROOMS))
    for r in ROOMS:
        for d, dest in r["exits"].items():
            if dest not in rooms:
                problems.append("%s exit %s to unknown %s" % (r["id"], d, dest))
            elif r["id"] not in rooms[dest]["exits"].values():
                problems.append("%s exit %s to %s has no way back" % (r["id"], d, dest))
    seen, stack = set(), [ROOMS[0]["id"]]
    while stack:
        cur = stack.pop()
        if cur in seen or cur not in rooms:
            continue
        seen.add(cur)
        stack.extend(rooms[cur]["exits"].values())
    for rid in rooms:
        if rid not in seen:
            problems.append("%s unreachable" % rid)
    hidden = [r["id"] for r in ROOMS if r.get("hidden")]
    if len(hidden) < 3:
        problems.append("fewer than 3 hidden rooms")
    for h in hidden:
        if h not in HIDDEN_ROOMS:
            problems.append("hidden room %s missing from HIDDEN_ROOMS" % h)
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
    if len(MONSTERS) < 15:
        problems.append("fewer than 15 monsters")
    for r in ROOMS:
        for mid in r["monsters"]:
            if mid not in mids:
                problems.append("%s lists unknown monster %s" % (r["id"], mid))
    if len(QUESTS) < 4:
        problems.append("fewer than 4 quests")
    for q in QUESTS:
        if q["start_room"] not in rooms:
            problems.append("quest %s starts in unknown room" % q["id"])
        for item in q["rewards"]["items"]:
            if item not in LOOT:
                problems.append("quest %s rewards unknown loot %s" % (q["id"], item))
    sights = {r["sight_mask"] for r in ROOMS}
    sounds = {r["sound_mask"] for r in ROOMS}
    for need in ("fog", "darkness"):
        if need not in sights:
            problems.append("no room uses sight mask %s" % need)
    for need in ("screams", "thunderstorm"):
        if need not in sounds:
            problems.append("no room uses sound mask %s" % need)
    widths = {r["width_m"] for r in ROOMS if r["enclosure"] == "tight"}
    if not ({0.9, 1.1} <= widths):
        problems.append("ossuary tunnels missing 0.9 m or 1.1 m widths")
    with open(os.path.abspath(__file__), encoding="utf-8") as f:
        text = f.read()
    for ch, name in ((chr(0x2014), "em dash"), (chr(0x2013), "en dash")):
        if ch in text:
            problems.append("file contains %s" % name)
    return problems


if __name__ == "__main__":
    issues = validate()
    print("ravenmoor: %d rooms, %d monsters, %d quests, %d hidden" % (
        len(ROOMS), len(MONSTERS), len(QUESTS), len([r for r in ROOMS if r.get("hidden")])))
    print("OK" if not issues else "\n".join(issues))
