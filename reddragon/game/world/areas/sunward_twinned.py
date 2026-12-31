"""
HOLM Sunward Cape and the Twinned Holms: the southern sea lanes.

Twenty-six interconnected rooms. From the Sunward Quay (classic Southcape
docks) the path runs down into the sun-baked Smugglers' Coves, through the
Limestone Sea-Arches where the surf roars, and up the cliff stair to the
Cliffside Market. From the cape's ferry steps a ferryman rows across the
strait to the North Twin Holm (classic Twin Islands north dock). The two
Twinned Holms are joined by a narrow tidal stone bridge, 1.4 m wide, that
floods at high tide, and a second ferry links their docks.

Three hidden rooms reward Task Point discovery: the Buried Cache under the
cove, the Grotto Behind the Sea-Arch, and the Drowned Chapel below the
lighthouse rocks.

Every room carries Room Geometry tags (width_m, ceiling_m, enclosure) and
Sensory Combat tags (sound_mask, sight_mask), plus tidal access notes.

Pure content. Importing this module does not touch the database and the pack
is not wired into the live world yet. Classic layout references come from the
local offline mirrors only.
"""

AREA_ID = "sunward_twinned"
AREA_NAME = "Sunward Cape and the Twinned Holms"
ISLAND = "sunward_cape"
ZONE = "sunward_twinned"
LEVEL_BAND = [8, 30]
TAG = "sunward_id"
MONSTER_TAG = "sunward_monster"
LOOT_TAG = "sunward_loot"

OPPOSITE = {
    "north": "south", "south": "north", "east": "west", "west": "east",
    "northeast": "southwest", "southwest": "northeast",
    "northwest": "southeast", "southeast": "northwest",
    "up": "down", "down": "up", "in": "out", "out": "in",
}

ENTRANCES = [
    {
        "from_pack": "coastlines",
        "from_room": "coastlines:cl_quays",
        "direction": "south",
        "area_room": "st_quay",
        "return_direction": "north",
        "sentence": "A tour ferry leaves the Valenholm Harbor Quays for the south, and after a day of blue water the pale cliffs of Sunward Cape rise ahead.",
    },
]

SOURCE = {
    "classic_islands": ["Southcape", "Twin Islands"],
    "classic_zones": ["Docks and Heavenly Smiles Hotel", "North Island Dock", "Lighthouse", "Beach Hut"],
    "mirrors": [
        "reference/silvanthalas/maps/southcape/docks_heavenly_smiles_hotel.html",
        "reference/silvanthalas/maps/twin_islands/north_dock.html",
        "reference/silvanthalas/maps/twin_islands/lighthouse.html",
    ],
    "note": "Offline mirrors only. Layout is an original HOLM route inspired by the classic docks, ferry links, lighthouse and beach hut.",
}


def _room(rid, title, desc, exits, width_m, ceiling_m, enclosure,
          sound_mask="quiet", sight_mask="clear", monsters=None,
          island="sunward_cape", zone=None, tidal=None, terrain="shore",
          ambient=None, details=None, hooks=None, safe=False,
          hidden=False, task_points=0):
    return {
        "key": rid,
        "name": title,
        "desc": desc,
        "exits": exits,
        "width_m": width_m,
        "ceiling_m": ceiling_m,
        "enclosure": enclosure,
        "sound_mask": sound_mask,
        "sight_mask": sight_mask,
        "monsters": monsters or [],
        "zone": zone or ("sunward_cape_coast" if island == "sunward_cape" else "twinned_holms_shore"),
        "island": island,
        "tidal_access": tidal or {"always_open": True, "note": "Dry at every tide."},
        "terrain": terrain,
        "ambient": ambient or [],
        "details": details or {},
        "hooks": hooks or [],
        "safe": safe,
        "hidden": hidden,
        "task_points": task_points,
    }


TW = "twinned_holms"

ROOMS = [
    # ---------------- Sunward Cape ----------------
    _room(
        "st_quay", "Sunward Quay",
        "The quay of Sunward Cape is built of pale limestone blocks, bleached almost white by a sun that never seems to set. Coasters and fishing boats lie along it in a lazy row, their sails furled and their decks stacked with crates of citrus, salt and clay jars sealed with red wax. Porters in straw hats doze in the shade of a customs shed whose door is chained but whose side window is always open. The quay is about 14 m wide and open to the sky. A lane climbs east toward the cliff stair, and a worn track of crushed shell runs west down to the Smugglers' Coves.",
        {"east": "st_cliff_stair", "west": "st_cove_track"},
        14.0, None, "open", sound_mask="market_din", safe=True, terrain="quay",
        ambient=["A porter wakes, drinks from a clay jar, and goes back to sleep.",
                 "Gulls wheel over a fishing boat as its crew unloads a basket of red snapper."],
        details={"customs shed": "The shed is chained shut, but the side window has fresh scratches on the sill, as if crates pass through it at night."},
        hooks=["ferry_from_illium", "tour_ferry_classic"],
    ),
    _room(
        "st_cove_track", "Shell Track to the Coves",
        "A track of crushed white shell winds west from the quay between banks of dry sea grass and low, thorny scrub. The sun beats down on the pale ground until the air above it shimmers, and lizards no longer than a finger dart from stone to stone. Far below, the sea flashes blue between the rocks, and the smell of hot salt and tar drifts up from the coves. The track is about 4 m wide and open to the sky. The Sunward Quay lies east, and the track drops west to the Mouth of the Smugglers' Cove.",
        {"east": "st_quay", "west": "st_cove_mouth"},
        4.0, None, "open", terrain="scrub", monsters=["st_sun_lizard"],
        ambient=["A lizard basks on a flat stone, throat pulsing, and vanishes as your shadow falls on it."],
    ),
    _room(
        "st_cove_mouth", "Mouth of the Smugglers' Cove",
        "The track ends at a crescent of golden sand cupped between two arms of limestone. Small boats are pulled high above the tide line and covered with old sails, and barrels stand in neat rows under a canvas awning, marked with chalk signs that mean nothing to honest traders. Men and women in faded sashes watch newcomers with lazy, measuring eyes. The beach is about 20 m wide and open to the sky. The shell track climbs east, the cove deepens south, and a gap in the western rocks leads to the Limestone Sea-Arches.",
        {"east": "st_cove_track", "south": "st_smugglers_cove", "west": "st_sea_arch"},
        20.0, None, "open", monsters=["st_smuggler_lookout", "st_corsair_cutthroat"], terrain="beach",
        ambient=["A smuggler chalks a fresh mark on a barrel and rubs it out again with his sleeve.",
                 "A small boat scrapes up the sand as two sailors haul on its bow rope."],
        details={"barrels": "The barrels smell of brandy, lamp oil and, from one of them, something sharper, like black powder."},
    ),
    _room(
        "st_smugglers_cove", "Sun-Baked Smugglers' Cove",
        "The inner cove is a furnace of white sand and hot rock. Driftwood shelters lean against the cliff, hung with drying nets and strips of salted fish, and a cook fire smolders under a blackened pot. Corsairs lounge in the shade with cutlasses across their knees, passing a jug and arguing over shares. The sand burns through thin soles, and the cliff face is warm to the touch even in the shade. The cove is about 16 m wide and open to the sky. The cove mouth lies north, and a narrow cleft in the southern cliff leads to the Corsair Den.",
        {"north": "st_cove_mouth", "south": "st_corsair_den", "down": "st_buried_cache"},
        16.0, None, "open", monsters=["st_corsair_cutthroat", "st_corsair_bosun"], terrain="beach",
        ambient=["A corsair sharpens a cutlass on a whetstone, slow and deliberate.",
                 "The cook fire pops, and the smell of fish stew drifts across the sand."],
        details={"shelters": "The driftwood shelters are roofed with old sailcloth. Under one of them a trapdoor of planks is half buried in sand."},
        hooks=["buried_cache_clue"],
    ),
    _room(
        "st_corsair_den", "Corsair Den",
        "The cleft in the cliff opens into a low cave that the corsairs have made their own. Hammocks hang between iron spikes driven into the rock, sea chests are stacked three high along the walls, and a table made from a ship's hatch is covered in charts, dice and empty cups. Lanterns burn with a smoky yellow light, and the air is thick with sweat, rum and lamp oil. The cave is about 6 m wide with a ceiling about 3 m high. The Smugglers' Cove lies north through the cleft.",
        {"north": "st_smugglers_cove"},
        6.0, 3.0, "confined", sight_mask="smoke",
        monsters=["st_corsair_cutthroat", "st_corsair_first_mate"], terrain="cave",
        ambient=["Dice rattle across the hatch table and someone swears.",
                 "A hammock creaks as a sleeping corsair turns over."],
        details={"charts": "The charts show the strait between Sunward Cape and the Twinned Holms, with reefs, ferry routes and a few crosses inked in red."},
    ),
    _room(
        "st_buried_cache", "The Buried Cache",
        "Under the planks of the trapdoor, a cramped hollow has been scooped out of the sand and shored with driftwood. Oilskin bundles are stacked against the back wall, and a small iron chest sits on a flat stone, its lock green with salt. The air is cool and smells of damp sand and old canvas. The hollow is about 2 m wide with a roof of planks barely 1.4 m above the floor. The way up leads back to the Smugglers' Cove.",
        {"up": "st_smugglers_cove"},
        2.0, 1.4, "tight", sight_mask="darkness", terrain="hollow",
        hidden=True, task_points=3,
        details={"chest": "The iron chest is locked, but the lock is old and crusted. A strong hand or a clever pick might open it."},
        hooks=["task_point_discovery", "hidden_room"],
    ),
    _room(
        "st_sea_arch", "The Limestone Sea-Arch",
        "A great arch of limestone strides out from the cliff into the sea, its underside hung with stone teeth and its base buried in foam. Waves drive through the opening and burst against the inner wall with a roar that swallows every other sound. The rock shelf beneath the arch is slick with weed and spray, and the light comes through the opening in bright, broken sheets. The shelf is about 5 m wide, and the arch rises about 12 m overhead. The cove mouth lies east, the arches continue west, and a steep path climbs north to the cliff top.",
        {"east": "st_cove_mouth", "west": "st_sea_arch_west", "north": "st_cliff_path"},
        5.0, 12.0, "open", sound_mask="surf_roar", sight_mask="blinding_spray",
        monsters=["st_rock_crab"], terrain="rock shelf",
        tidal={"always_open": False, "note": "The shelf floods above a tide of +1.0 m. Best crossed at low or mid tide."},
        ambient=["A wave booms through the arch and spray rattles down from the stone teeth.",
                 "The roar of the surf makes it impossible to hear anyone speak."],
        hooks=["sensory_mask_surf_roar"],
    ),
    _room(
        "st_sea_arch_west", "Western Sea-Arch",
        "A second, smaller arch stands west of the first, its crown thinner and pierced with holes where the sea has worn it through. Pools of clear water lie in the hollows of the rock, full of anemones and tiny silver fish. Above, seabirds nest on the ledges and cry into the wind, though their cries are lost in the thunder of the waves. The shelf is about 4 m wide. The first arch lies east, and the shelf ends west at a tumble of fallen stone.",
        {"east": "st_sea_arch", "west": "st_fallen_stones"},
        4.0, 9.0, "open", sound_mask="surf_roar",
        monsters=["st_rock_crab", "st_reef_eel"], terrain="rock shelf",
        tidal={"always_open": False, "note": "Floods above a tide of +0.8 m."},
        ambient=["Spray bursts through the holes in the arch crown like fountains."],
    ),
    _room(
        "st_fallen_stones", "Fallen Stones of the Arch",
        "The western end of the shelf is choked with blocks of limestone that fell from an arch long ago. The stones are huge, some taller than a man, and wedged together so that gaps and hollows run between them like a maze. The sea surges into the gaps and drains away with a long hiss. The space among the stones is about 3 m wide. The western arch lies east.",
        {"east": "st_sea_arch_west", "in": "st_arch_grotto"},
        3.0, None, "open", sound_mask="surf_roar",
        monsters=["st_salt_viper"], terrain="rocks",
        details={"gaps": "One gap between two leaning blocks is darker than the rest, and cool air breathes out of it."},
        hooks=["arch_grotto_clue"],
    ),
    _room(
        "st_arch_grotto", "Grotto Behind the Sea-Arch",
        "Behind the fallen stones, a low grotto opens in the cliff, hidden from the sea and from the shore. The walls glitter with salt crystals, and the floor is dry sand marked with old footprints that the tide never reaches. Someone has scratched a tally of ships into the wall, and beneath it a bundle of oilcloth holds a brass spyglass and a folded chart. The grotto is about 3 m wide with a ceiling about 2.2 m high. The way out leads back to the fallen stones.",
        {"out": "st_fallen_stones"},
        3.0, 2.2, "confined", sight_mask="darkness", terrain="grotto",
        hidden=True, task_points=4,
        details={"tally": "The tally counts forty-one ships. The last marks are fresh.",
                 "chart": "The chart shows a channel through the reefs to the south Twin Holm, marked with a small anchor."},
        hooks=["task_point_discovery", "hidden_room"],
    ),
    _room(
        "st_cliff_path", "Cliff Path Above the Arches",
        "A steep path cut into the limestone climbs north from the sea-arch to the top of the cliff. The steps are uneven and worn into shallow bowls by generations of climbers, and a rope rail runs along the seaward side, frayed and grey. From here the arches look like the bones of some vast beast lying in the surf. The path is about 2.5 m wide and open to the sky. The sea-arch lies south and below, and the path reaches the cliff top to the north.",
        {"south": "st_sea_arch", "north": "st_cliff_market"},
        2.5, None, "open", monsters=["st_cliff_harpy"], terrain="cliff path",
        ambient=["A harpy screams somewhere above, and a loose stone rattles down the path."],
    ),
    _room(
        "st_cliff_market", "Cliffside Market",
        "The top of the cliff is crowded with a market of striped awnings and trestle tables, loud with bargaining. Traders sell citrus, saffron, dyed cloth, rope and knives, and a few sell things they keep under the table and show only to buyers they know. The wind snaps the awnings and carries the smell of grilled fish and oranges. Beyond the stalls the cliff drops sheer to the sea-arches. The market square is about 18 m wide and open to the sky. The cliff path descends south, the cliff stair leads down to the quay, and the headland stretches west to the Cape Point.",
        {"south": "st_cliff_path", "down": "st_cliff_stair", "west": "st_cape_point"},
        18.0, None, "open", sound_mask="market_din", safe=True, terrain="market",
        monsters=["st_market_cutpurse"],
        ambient=["A trader holds up a bolt of saffron cloth and shouts a price into the wind.",
                 "An awning snaps loose and two boys scramble to tie it down."],
        details={"stalls": "One stall sells charms against harpies: small clay wings on leather cords."},
        hooks=["quest_giver_market"],
    ),
    _room(
        "st_cliff_stair", "Cliff Stair",
        "A broad stair of limestone steps zigzags down the cliff face from the market to the quay. Landings halfway down hold benches where old sailors sit and watch the ships, and pots of red geraniums stand in the corners. The stair is about 3.5 m wide and open to the sky. The Sunward Quay lies west at the bottom, and the stair climbs up to the Cliffside Market.",
        {"west": "st_quay", "up": "st_cliff_market"},
        3.5, None, "open", safe=True, terrain="stair",
        ambient=["An old sailor on a bench points out a sail on the horizon and argues about its rig."],
    ),
    _room(
        "st_cape_point", "Sunward Cape Point",
        "The western tip of the cape is a bare headland of white rock where the wind never stops. A stone cairn stands at the edge, hung with ribbons and small bells left by sailors, and beyond it the sea stretches west and south toward two low islands lying side by side on the horizon: the Twinned Holms. The headland is about 10 m wide and open to the sky. The Cliffside Market lies east, and a path descends south to the ferry steps.",
        {"east": "st_cliff_market", "south": "st_ferry_steps"},
        10.0, None, "open", monsters=["st_cliff_harpy", "st_harpy_matriarch"], terrain="headland",
        ambient=["The bells on the cairn ring softly in the wind.",
                 "A harpy circles high over the headland, watching."],
        details={"cairn": "The ribbons are faded, but the bells are polished bright by the hands of sailors who touch them for luck."},
    ),
    _room(
        "st_ferry_steps", "Sunward Ferry Steps",
        "Stone steps descend from the headland to a small landing cut into the rock, where a flat-bottomed ferry boat is tied to an iron ring. The ferryman, a broad old woman with arms like oars, sits on the steps mending a net and names her price without looking up. Across the strait, the north Twin Holm shows a pale beach and a squat lighthouse. The landing is about 6 m wide. The Cape Point lies north and above, and the ferry can be boarded to the west.",
        {"north": "st_cape_point", "west": "st_ferry_boat"},
        6.0, None, "open", safe=True, terrain="landing",
        ambient=["The ferryman spits into the sea and pulls a knot tight.",
                 "The ferry boat bumps against the landing with each swell."],
        hooks=["ferryman_crossing"],
    ),
    # ---------------- Crossings ----------------
    _room(
        "st_ferry_boat", "The Ferryman's Crossing",
        "The ferry is a wide, flat boat with room for a dozen passengers and their goods. The ferryman rows with long, steady strokes, and the strait slides past in swells of deep blue, broken here and there by the dark backs of reef-sharks. Spray comes over the bow, and the two shores seem to trade places slowly. The boat is about 3 m wide and open to the sky. The Sunward ferry steps lie east, and the north Twin Holm landing lies west.",
        {"east": "st_ferry_steps", "west": "st_north_landing"},
        3.0, None, "open", monsters=["st_reef_shark"], terrain="boat", island=TW,
        ambient=["The oars creak in their locks.", "A dark fin cuts the water beside the boat and sinks again."],
        hooks=["ferryman_crossing"],
    ),
    # ---------------- Twinned Holms ----------------
    _room(
        "st_north_landing", "North Twin Holm Landing",
        "The ferry landing on the north Twin Holm is a short pier of grey timber on a beach of pale sand. Fishing nets hang to dry on poles, and a painted sign points north to the dock and the lighthouse, and south along the shore to the tidal bridge. The island smells of salt, pine resin and warm sand. The beach is about 15 m wide and open to the sky. The ferry lies east, the North Holm Dock lies north, and the shore path runs south.",
        {"east": "st_ferry_boat", "north": "st_north_dock", "south": "st_shore_path_north"},
        15.0, None, "open", island=TW, terrain="beach",
        ambient=["A fisherman mends a net on the pier and nods at the ferry."],
    ),
    _room(
        "st_north_dock", "North Holm Dock",
        "The north dock is a long stone quay with gem and food shops built into the slope behind it, their shutters open to the sea breeze. A second, smaller ferry is tied at the end of the quay, its boatman calling for passengers to the south island dock. Gulls fight over fish scraps on the stones. The dock is about 10 m wide and open to the sky. The landing lies south, and the path to the lighthouse climbs west.",
        {"south": "st_north_landing", "west": "st_lighthouse_foot"},
        10.0, None, "open", sound_mask="market_din", safe=True, island=TW, terrain="dock",
        ambient=["The boatman of the south ferry rings a small brass bell.",
                 "A shopkeeper stacks melons in a pyramid outside her door."],
        hooks=["ferry_to_south_dock_classic"],
    ),
    _room(
        "st_lighthouse_foot", "Base of the Run-Down Lighthouse",
        "The lighthouse of the north Twin Holm stands on a shelf of black rock above the sea, and it has seen better years. Plaster has fallen from its walls in great patches, the door hangs crooked on one hinge, and weeds grow from cracks in the steps. No light has burned in its lamp for a long time, and the rocks below are scarred where ships have struck them. The shelf is about 8 m wide. The dock lies east, the lamp room is up inside the tower, and a crack in the rocks leads down.",
        {"east": "st_north_dock", "up": "st_lamp_room", "down": "st_drowned_chapel"},
        8.0, None, "open", island=TW, terrain="rocks",
        monsters=["st_lighthouse_wrecker"],
        details={"crack": "The crack in the rocks is narrow and dark, and at low tide the sound of dripping water rises from it."},
        hooks=["quest_light_the_lamp", "drowned_chapel_clue"],
    ),
    _room(
        "st_lamp_room", "Lamp Room of the Lighthouse",
        "The lamp room sits at the top of a spiral stair, ringed with cracked glass panes crusted in salt. The great lamp stands in the center on an iron pedestal, its wick dry and its oil reservoir empty, and a brass reflector behind it is green with corrosion. Through the broken panes the reefs spread out below like dark veins under the water. The room is about 5 m wide with a domed ceiling about 4 m high. The stair leads down to the base of the lighthouse.",
        {"down": "st_lighthouse_foot"},
        5.0, 4.0, "confined", island=TW, terrain="tower",
        details={"lamp": "The lamp needs fresh oil and a new wick before it will burn again."},
        hooks=["quest_light_the_lamp"],
    ),
    _room(
        "st_drowned_chapel", "The Drowned Chapel",
        "Below the lighthouse rocks, a crack opens into a sea cave that was once a chapel. Stone pews stand in rows under a vaulted roof, half covered by a shallow pool, and a carved altar at the far end shows two waves meeting under a single moon. Candles melted long ago into pale lumps on the ledges, and the water glows faintly blue where it touches the altar steps. The chapel is about 7 m wide with a ceiling about 5 m high. The crack leads up to the base of the lighthouse.",
        {"up": "st_lighthouse_foot"},
        7.0, 5.0, "confined", sight_mask="darkness", island=TW, terrain="sea cave",
        monsters=["st_drowned_acolyte"],
        tidal={"always_open": False, "note": "The crack is passable only below a tide of +0.4 m."},
        hidden=True, task_points=5,
        details={"altar": "The altar carving shows the two Twinned Holms as waves, joined by a thin line of stone."},
        hooks=["task_point_discovery", "hidden_room"],
    ),
    _room(
        "st_shore_path_north", "North Shore Path",
        "A path of packed sand and flat stones follows the southern shore of the north Twin Holm, between dunes of sea grass and low pines bent by the wind. The channel between the two islands opens to the east, and across it the south Twin Holm rises in low green hills. The path is about 3 m wide and open to the sky. The landing lies north, and the path ends south at the tidal bridge.",
        {"north": "st_north_landing", "south": "st_tidal_bridge"},
        3.0, None, "open", island=TW, terrain="dunes",
        monsters=["st_salt_viper", "st_dune_jackal"],
        ambient=["The pines hiss in the wind.", "A jackal trots along the dune ridge and stops to watch you."],
    ),
    _room(
        "st_tidal_bridge", "The Tidal Stone Bridge",
        "A narrow bridge of old stone blocks crosses the channel between the Twinned Holms, barely wide enough for two people to pass with care. There is no rail. The sea runs fast beneath it, and at high tide the waves wash over the stones and leave them slick with weed. Barnacles crust the sides, and crabs cling in the cracks. The bridge is only 1.4 m wide, so sweeping blows and wide spells have little room here. The north shore path lies north, and the south shore path begins south.",
        {"north": "st_shore_path_north", "south": "st_shore_path_south"},
        1.4, None, "tight", sound_mask="surf_roar", island=TW, terrain="bridge",
        monsters=["st_bridge_crab"],
        tidal={"always_open": False, "note": "Washed over above a tide of +1.1 m. Crossing then risks being swept into the channel. The south ferry from the North Holm Dock is the safe route at high tide."},
        ambient=["A wave slaps the side of the bridge and spray sweeps across the stones.",
                 "The current boils through the channel below."],
        hooks=["geometry_narrow_bridge", "tidal_gate"],
    ),
    _room(
        "st_shore_path_south", "South Shore Path",
        "On the south Twin Holm the path climbs from the bridge through dunes and into a stand of wind-bent pines. A small hut of driftwood and palm thatch stands back from the shore, its door open and a hammock swinging inside. Smoke rises from a cooking fire beside it. The path is about 3 m wide and open to the sky. The tidal bridge lies north, the beach hut is east, and the path continues south to the South Holm Dock.",
        {"north": "st_tidal_bridge", "east": "st_beach_hut", "south": "st_south_dock"},
        3.0, None, "open", island=TW, terrain="dunes",
        monsters=["st_dune_jackal"],
    ),
    _room(
        "st_beach_hut", "The Beach Hut",
        "The beach hut is small and tidy, with a sand floor swept clean, a hammock, a shelf of clay cups and a fishing rod propped in the corner. Shells are arranged on the windowsill in a careful line, and a chart of the reefs is pinned to the wall with fish bones. Whoever lives here knows these waters well. The hut is about 4 m wide with a thatched roof about 2.5 m high. The door leads west to the south shore path.",
        {"west": "st_shore_path_south"},
        4.0, 2.5, "confined", safe=True, island=TW, terrain="hut",
        details={"chart": "The reef chart marks safe channels and one spot circled in red, labeled only with a skull."},
        hooks=["quest_giver_hut"],
    ),
    _room(
        "st_south_dock", "South Holm Dock",
        "The south dock is quieter than its northern twin, a stone quay where fishing boats and the island ferry tie up. Corsair longboats lie at the far end, their crews lounging on the stones, and nobody from the village seems willing to look at them. To the west, dark reefs break the surface of the sea. The dock is about 9 m wide and open to the sky. The shore path leads north, and a reef path runs west at low tide.",
        {"north": "st_shore_path_south", "west": "st_reef_shallows"},
        9.0, None, "open", island=TW, terrain="dock",
        monsters=["st_corsair_cutthroat"],
        ambient=["A corsair tosses a knife into a post and pulls it out again, over and over."],
    ),
    _room(
        "st_reef_shallows", "Reef Shallows",
        "At low tide the reef west of the south dock rises from the sea as a maze of coral ridges and warm pools. The water is clear enough to see the bottom, where starfish and urchins cling to the coral, and dark shapes glide in the deeper channels. The wreck of a corsair ship lies broken on the outer reef. The reef is about 6 m wide and open to the sky. The south dock lies east, and the wreck lies west.",
        {"east": "st_south_dock", "west": "st_corsair_wreck"},
        6.0, None, "open", island=TW, terrain="reef",
        monsters=["st_reef_shark", "st_reef_eel"],
        tidal={"always_open": False, "note": "Only walkable below a tide of +0.2 m."},
        ambient=["A dark shape glides through a channel and turns toward the shallows."],
    ),
    _room(
        "st_corsair_wreck", "Wreck of the Twin-Tide",
        "The corsair ship lies on its side across the outer reef, its hull split open and its ribs showing like the bones of a whale. Corsairs have made a camp in the shelter of the wreck, with canvas awnings, cook fires and crates of plunder stacked on the tilted deck. At the stern, beneath a tattered flag showing two waves, the Twin-Tide Captain holds court. The wreck is about 8 m wide and open to the sky. The reef shallows lie east.",
        {"east": "st_reef_shallows"},
        8.0, None, "open", island=TW, terrain="wreck",
        monsters=["st_corsair_cutthroat", "st_twin_tide_captain"],
        tidal={"always_open": False, "note": "Reached across the reef, only below a tide of +0.2 m."},
        ambient=["The captain laughs, loud and harsh, and the corsairs laugh with her.",
                 "The wreck groans as the swell lifts and drops it on the coral."],
        hooks=["boss_twin_tide_captain"],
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
    _monster("st_sun_lizard", "a sun lizard", "sun lizard", ["lizard", "sun lizard"],
             "st_cove_track", 8, 40, (3, 6), 30, "bites",
             "A sun lizard about 50 cm long, banded in sand and rust, basks on the hot stones. It is quick and shy, but bites hard when cornered.",
             loot=["lizard_skin"], behavior={"flees_at_hp_pct": 25}, count=3),
    _monster("st_smuggler_lookout", "a smuggler lookout", "smuggler lookout", ["lookout", "smuggler"],
             "st_cove_mouth", 11, 70, (4, 8), 60, "slashes",
             "A lean smuggler in a faded sash leans on a barrel, a short blade at his belt and a whistle on a cord around his neck.",
             loot=["smuggler_sash", "chalk_marks"], behavior={"calls_help": "st_corsair_cutthroat"}, count=2),
    _monster("st_corsair_cutthroat", "a corsair cutthroat", "corsair cutthroat", ["corsair", "cutthroat", "pirate"],
             "st_smugglers_cove", 13, 95, (5, 10), 85, "slashes",
             "A corsair cutthroat with sun-dark skin, tarred braids and a curved cutlass. Scars cross both forearms, and a gold ring glints in one ear.",
             loot=["corsair_cutlass", "gold_earring"], behavior={"aggressive": True}, count=3, flags=["corsair"]),
    _monster("st_corsair_bosun", "the corsair bosun", "corsair bosun", ["bosun", "corsair bosun"],
             "st_smugglers_cove", 16, 140, (7, 13), 140, "lashes",
             "The corsair bosun is a heavy man with a rope whip coiled at his hip and a voice that carries over the surf. He keeps the cove crews in line.",
             loot=["bosun_whip", "corsair_cutlass"], flags=["corsair"]),
    _monster("st_corsair_first_mate", "the corsair first mate", "corsair first mate", ["first mate", "mate"],
             "st_corsair_den", 18, 170, (8, 15), 180, "thrusts",
             "The first mate of the Twin-Tide sits at the hatch table with a rapier across her knees and the cove accounts in front of her. She misses nothing.",
             loot=["mate_rapier", "cove_accounts"], flags=["corsair"]),
    _monster("st_rock_crab", "a giant rock crab", "giant rock crab", ["crab", "rock crab"],
             "st_sea_arch", 10, 80, (4, 9), 55, "pinches",
             "A giant rock crab, its shell nearly 1 m across and crusted with barnacles, clings to the wet shelf beneath the arch.",
             loot=["crab_shell", "crab_meat"], count=2),
    _monster("st_reef_eel", "a reef eel", "reef eel", ["eel", "reef eel"],
             "st_sea_arch_west", 12, 75, (6, 11), 70, "bites",
             "A reef eel more than 2 m long lurks in a rock pool, its jaws opening and closing as it tastes the water.",
             loot=["eel_skin"], behavior={"ambush": True}),
    _monster("st_salt_viper", "a salt-viper", "salt-viper", ["viper", "salt-viper", "snake"],
             "st_fallen_stones", 12, 60, (4, 8), 75, "strikes",
             "A salt-viper, pale as dried salt and about 1.2 m long, lies coiled in the shade between the fallen stones. Its bite burns like brine in a wound.",
             loot=["viper_fang", "viper_venom"], behavior={"poison": "brine_burn"}, count=2),
    _monster("st_cliff_harpy", "a cliff harpy", "cliff harpy", ["harpy", "cliff harpy"],
             "st_cliff_path", 14, 90, (5, 11), 90, "claws",
             "A cliff harpy with the wings and talons of a great seabird and a cruel, sharp face. It nests on the ledges above the arches and dives at climbers.",
             loot=["harpy_feather", "harpy_talon"], behavior={"flies": True, "knocks_down": True}, count=2),
    _monster("st_harpy_matriarch", "the harpy matriarch", "harpy matriarch", ["matriarch", "harpy matriarch"],
             "st_cape_point", 19, 190, (8, 16), 210, "shrieks and claws",
             "The harpy matriarch is larger than her kin, with a crest of grey feathers and talons stained dark. Her shriek can freeze a climber on the cliff path.",
             loot=["matriarch_crest", "harpy_talon"], behavior={"flies": True, "fear_shriek": True}),
    _monster("st_market_cutpurse", "a market cutpurse", "market cutpurse", ["cutpurse", "thief"],
             "st_cliff_market", 10, 55, (3, 7), 50, "stabs",
             "A market cutpurse in a loose linen shirt slips between the stalls, fingers light and eyes always moving.",
             loot=["stolen_purse"], behavior={"steals_gold": True}),
    _monster("st_reef_shark", "a reef-shark", "reef-shark", ["shark", "reef-shark"],
             "st_reef_shallows", 15, 130, (7, 14), 120, "bites",
             "A reef-shark about 3 m long, grey above and white below, patrols the channels between the coral ridges.",
             loot=["shark_tooth", "shark_skin"], count=2),
    _monster("st_lighthouse_wrecker", "a lighthouse wrecker", "lighthouse wrecker", ["wrecker", "lighthouse wrecker"],
             "st_lighthouse_foot", 14, 100, (5, 10), 95, "clubs",
             "A wrecker with a hooded lantern and a heavy club waits by the dark lighthouse. Wreckers put out lights so that ships strike the rocks and spill their cargo.",
             loot=["hooded_lantern", "wrecker_club"], flags=["corsair"]),
    _monster("st_drowned_acolyte", "a drowned acolyte", "drowned acolyte", ["acolyte", "drowned acolyte"],
             "st_drowned_chapel", 17, 120, (6, 12), 150, "grasps",
             "A drowned acolyte in rotting chapel robes rises from the pool between the pews, water streaming from its sleeves and pale light in its eyes.",
             loot=["chapel_candle", "acolyte_pendant"], behavior={"undead": True}),
    _monster("st_dune_jackal", "a dune jackal", "dune jackal", ["jackal", "dune jackal"],
             "st_shore_path_north", 9, 50, (3, 7), 40, "bites",
             "A dune jackal with sandy fur and tall ears hunts along the shore paths of the Twinned Holms, usually in pairs.",
             loot=["jackal_pelt"], count=2),
    _monster("st_bridge_crab", "a barnacled bridge crab", "barnacled bridge crab", ["crab", "bridge crab"],
             "st_tidal_bridge", 11, 85, (4, 9), 60, "pinches",
             "A barnacled bridge crab clings to the side of the tidal bridge and climbs onto the stones to snap at anyone crossing.",
             loot=["crab_shell"], count=2),
    _monster("st_twin_tide_captain", "the Twin-Tide Captain", "Twin-Tide Captain", ["captain", "twin-tide captain", "twin tide captain"],
             "st_corsair_wreck", 24, 420, (12, 22), 600, "cuts with twin sabers",
             "The Twin-Tide Captain rules the corsairs of both holms. She is tall and broad, in a salt-stained coat, and fights with two sabers, one in each hand, striking in rhythm like the ebb and flow of the tide. A necklace of shark teeth hangs at her throat.",
             loot=["twin_saber", "shark_tooth_necklace", "captain_chart"],
             behavior={"boss": True, "dual_wield": True, "phase_at_hp_pct": 50, "phase_note": "At half health she calls the tide: the reef begins to flood and reef-sharks circle the wreck."},
             flags=["boss", "corsair"]),
]

LOOT = {
    "lizard_skin": {"key": "a sun lizard skin", "aliases": ["skin", "lizard skin"], "weight": 0.2, "desc": "A banded lizard skin, good for light gloves."},
    "smuggler_sash": {"key": "a faded smuggler sash", "aliases": ["sash"], "weight": 0.2, "desc": "A faded sash in the cove colors. Wearing it may open doors among smugglers."},
    "chalk_marks": {"key": "a stick of smuggler chalk", "aliases": ["chalk"], "weight": 0.1, "desc": "Chalk used to mark smuggled barrels."},
    "corsair_cutlass": {"key": "a corsair cutlass", "aliases": ["cutlass"], "weight": 1.6, "desc": "A curved cutlass with a salt-pitted blade and a brass guard."},
    "gold_earring": {"key": "a gold earring", "aliases": ["earring"], "weight": 0.05, "desc": "A small gold hoop, a corsair's pride."},
    "bosun_whip": {"key": "a bosun's rope whip", "aliases": ["whip", "rope whip"], "weight": 0.8, "desc": "A heavy rope whip with a knotted end."},
    "mate_rapier": {"key": "the first mate's rapier", "aliases": ["rapier"], "weight": 1.1, "desc": "A slim rapier with a swept guard."},
    "cove_accounts": {"key": "the cove accounts", "aliases": ["accounts", "ledger"], "weight": 0.7, "desc": "A book of smuggling accounts listing buyers in the Cliffside Market."},
    "crab_shell": {"key": "a piece of crab shell", "aliases": ["shell", "crab shell"], "weight": 0.5, "desc": "A hard plate of crab shell."},
    "crab_meat": {"key": "a lump of crab meat", "aliases": ["meat", "crab meat"], "weight": 0.3, "desc": "Sweet crab meat, good cooked at a campfire."},
    "eel_skin": {"key": "a reef eel skin", "aliases": ["eel skin"], "weight": 0.4, "desc": "A tough, slick eel skin."},
    "viper_fang": {"key": "a salt-viper fang", "aliases": ["fang"], "weight": 0.05, "desc": "A hollow fang still wet with venom."},
    "viper_venom": {"key": "a vial of salt-viper venom", "aliases": ["venom", "vial"], "weight": 0.1, "desc": "Venom that burns like brine. Useful to assassins."},
    "harpy_feather": {"key": "a cliff harpy feather", "aliases": ["feather", "harpy feather"], "weight": 0.05, "desc": "A long grey feather from a cliff harpy."},
    "harpy_talon": {"key": "a harpy talon", "aliases": ["talon"], "weight": 0.1, "desc": "A curved talon, sharp as a fish hook."},
    "matriarch_crest": {"key": "the matriarch's crest", "aliases": ["crest"], "weight": 0.1, "desc": "The grey crest feathers of the harpy matriarch."},
    "stolen_purse": {"key": "a stolen purse", "aliases": ["purse"], "weight": 0.2, "desc": "A purse lifted from a market trader."},
    "shark_tooth": {"key": "a reef-shark tooth", "aliases": ["tooth", "shark tooth"], "weight": 0.05, "desc": "A serrated shark tooth."},
    "shark_skin": {"key": "a piece of shark skin", "aliases": ["shark skin"], "weight": 0.6, "desc": "Rough shark skin, used to grip sword hilts."},
    "hooded_lantern": {"key": "a hooded lantern", "aliases": ["lantern"], "weight": 0.9, "desc": "A lantern with a sliding hood, used by wreckers to signal false lights."},
    "wrecker_club": {"key": "a wrecker's club", "aliases": ["club"], "weight": 2.0, "desc": "A heavy club of dense driftwood."},
    "chapel_candle": {"key": "a pale chapel candle", "aliases": ["candle"], "weight": 0.2, "desc": "A candle from the Drowned Chapel that burns with a faint blue flame."},
    "acolyte_pendant": {"key": "an acolyte's wave pendant", "aliases": ["pendant"], "weight": 0.1, "desc": "A pendant showing two waves under one moon."},
    "jackal_pelt": {"key": "a dune jackal pelt", "aliases": ["pelt"], "weight": 0.8, "desc": "A sandy jackal pelt."},
    "twin_saber": {"key": "a Twin-Tide saber", "aliases": ["saber", "twin saber"], "weight": 1.3, "desc": "One of the captain's paired sabers, balanced for fighting with two blades."},
    "shark_tooth_necklace": {"key": "a shark tooth necklace", "aliases": ["necklace"], "weight": 0.2, "desc": "The captain's necklace of shark teeth."},
    "captain_chart": {"key": "the captain's tide chart", "aliases": ["chart", "tide chart"], "weight": 0.3, "desc": "A chart of the reefs with tide times written in the margins."},
    "lamp_oil": {"key": "a flask of lamp oil", "aliases": ["oil", "flask"], "weight": 1.0, "desc": "Clear lamp oil for the lighthouse lamp."},
    "cache_strongbox": {"key": "a smuggler strongbox", "aliases": ["strongbox", "chest"], "weight": 6.0, "desc": "The iron chest from the Buried Cache."},
}

QUESTS = [
    {
        "id": "q_light_the_twin_holm_lamp",
        "title": "Light the Twin Holm Lamp",
        "giver": "The North Holm dockmaster",
        "start_room": "st_north_dock",
        "summary": "The lighthouse on the north Twin Holm has stood dark for months, and wreckers wait by it to lure ships onto the rocks. Bring lamp oil, drive off the wrecker and light the lamp.",
        "objectives": ["Find a flask of lamp oil", "Defeat the lighthouse wrecker", "Light the lamp in the Lamp Room"],
        "rewards": {"xp": 320, "gold": 60, "items": ["hooded_lantern"]},
        "classic_source": "Light The Lighthouse Lamp (newbie), Twin Islands",
    },
    {
        "id": "q_harpies_over_the_market",
        "title": "Harpies Over the Market",
        "giver": "Saffron trader at the Cliffside Market",
        "start_room": "st_cliff_market",
        "summary": "Cliff harpies dive on the market awnings and carry off goods and children. Bring five harpy feathers and the crest of the harpy matriarch as proof the cliffs are safe.",
        "objectives": ["Collect 5 harpy feathers", "Defeat the harpy matriarch at Sunward Cape Point", "Return to the saffron trader"],
        "rewards": {"xp": 380, "gold": 75, "items": ["harpy_talon"]},
    },
    {
        "id": "q_the_buried_cache",
        "title": "The Buried Cache",
        "giver": "A nervous customs clerk on the Sunward Quay",
        "start_room": "st_quay",
        "summary": "Smugglers hide their best goods under the sand of the inner cove. Find the trapdoor under the driftwood shelters, open the Buried Cache and bring back the strongbox and the cove accounts.",
        "objectives": ["Discover the Buried Cache (hidden room, Task Points)", "Recover the smuggler strongbox", "Take the cove accounts from the first mate", "Return to the customs clerk"],
        "rewards": {"xp": 420, "gold": 90, "items": ["cache_strongbox"], "task_points": 3},
    },
    {
        "id": "q_the_twin_tide_captain",
        "title": "The Twin-Tide Captain",
        "giver": "The fisher in the Beach Hut",
        "start_room": "st_beach_hut",
        "summary": "The Twin-Tide Captain and her corsairs raid the fishing boats of both holms from their camp in the wreck on the outer reef. Cross the reef at low tide and end her reign.",
        "objectives": ["Cross the Reef Shallows at low tide", "Defeat the Twin-Tide Captain", "Bring her tide chart to the fisher"],
        "tide_requirement": "Reef walkable below +0.2 m",
        "rewards": {"xp": 900, "gold": 200, "items": ["twin_saber", "captain_chart"]},
    },
    {
        "id": "q_secrets_of_the_two_waves",
        "title": "Secrets of the Two Waves",
        "giver": "Cartographer guild notice at the Cliffside Market",
        "start_room": "st_cliff_market",
        "summary": "Old tales speak of hidden places along these shores. Find the Grotto Behind the Sea-Arch and the Drowned Chapel below the lighthouse, and record both for the Cartographers.",
        "objectives": ["Discover the Grotto Behind the Sea-Arch", "Discover the Drowned Chapel at low tide", "Report to the Cartographer guild"],
        "rewards": {"xp": 300, "gold": 40, "items": ["acolyte_pendant"], "task_points": 9},
    },
]

# Canonical species IDs for reboot first-kill and achievement tracking.
_SUNWARD_SPECIES = {'st_bridge_crab': 'crab',
 'st_cliff_harpy': 'harpy',
 'st_corsair_bosun': 'human',
 'st_corsair_cutthroat': 'human',
 'st_corsair_first_mate': 'human',
 'st_drowned_acolyte': 'undead',
 'st_dune_jackal': 'jackal',
 'st_harpy_matriarch': 'harpy',
 'st_lighthouse_wrecker': 'human',
 'st_market_cutpurse': 'human',
 'st_reef_eel': 'eel',
 'st_reef_shark': 'shark',
 'st_rock_crab': 'crab',
 'st_salt_viper': 'snake',
 'st_smuggler_lookout': 'human',
 'st_sun_lizard': 'lizard',
 'st_twin_tide_captain': 'human'}
for _m in MONSTERS:
    _m['species'] = _SUNWARD_SPECIES.get(_m['id'], 'creature')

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


def rooms_by_id():
    return {r["key"]: r for r in ROOMS}


def validate():
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import loader
    problems = []
    pack = loader.load_pack("sunward_twinned", strict=False)
    problems.extend(pack["_validation"]["errors"])
    problems.extend("warning: " + w for w in pack["_validation"]["warnings"])
    rooms = rooms_by_id()
    if not 20 <= len(ROOMS) <= 28:
        problems.append("room count %d outside 20 to 28" % len(ROOMS))
    if len(MONSTERS) < 15:
        problems.append("fewer than 15 monsters")
    if len(QUESTS) < 4:
        problems.append("fewer than 4 quests")
    hidden = [r for r in ROOMS if r["hidden"]]
    if len(hidden) < 3:
        problems.append("fewer than 3 hidden rooms")
    bridge = rooms.get("st_tidal_bridge")
    if not bridge or bridge["width_m"] != 1.4:
        problems.append("tidal bridge width_m is not 1.4")
    if not any(r["sound_mask"] == "surf_roar" and "Arch" in r["name"] for r in ROOMS):
        problems.append("no surf_roar sea-arch")
    for r in ROOMS:
        for d, dest in r["exits"].items():
            if dest in rooms and rooms[dest]["exits"].get(OPPOSITE[d]) != r["key"]:
                problems.append("%s %s -> %s not bidirectional" % (r["key"], d, dest))
    ids = {m["id"] for m in MONSTERS}
    for r in ROOMS:
        for mid in r["monsters"]:
            if mid not in ids:
                problems.append("%s lists unknown monster %s" % (r["key"], mid))
    for m in MONSTERS:
        if m["room"] not in rooms:
            problems.append("monster %s in unknown room" % m["id"])
        elif m["id"] not in rooms[m["room"]]["monsters"]:
            problems.append("monster %s not listed in its room %s" % (m["id"], m["room"]))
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
    if re.search(r"\b\d+\s*(feet|foot|ft|yards?|miles?|inch|inches)\b", text):
        problems.append("imperial measurement in prose")
    return problems


if __name__ == "__main__":
    issues = validate()
    hidden = sum(1 for r in ROOMS if r["hidden"])
    print("sunward_twinned: %d rooms, %d monsters, %d quests, %d hidden rooms" % (len(ROOMS), len(MONSTERS), len(QUESTS), hidden))
    print("OK" if not issues else "\n".join(issues))
