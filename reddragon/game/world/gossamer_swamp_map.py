"""
The Gossamer Fen (far southeast party swamp, outside Gnosis).

Inspired by the Islands of Myth Gossamer Swamp (Old Druid of the Nature,
Mistweaver, Huge Spidranox, south entry, western mire cave) and expanded
far beyond it into 8 organic, non-grid sub-zones totalling 212 rooms:

  1. Sunken Causeway & Reed Verge (24 rooms)   - entry from Bandit Camp, quest hub
  2. Blackwater Channels (30 rooms)            - braided waterways, leeches, mire lurkers
  3. Peat Hummocks & Cypress Spines (28 rooms) - raised islands, poison bogs, fen trolls
  4. Classic Gossamer Core (30 rooms)          - Druid's Reach, Mistweaver's Veil, Spidranox Hollow & Cave
  5. Sunken Village of Reedwatch (32 rooms)    - drowned hamlet, safe dry-loft camp, wights
  6. The Lantern Fen (26 rooms)                - Will-o'-Wisp labyrinth, misleading lights
  7. Drowned Shrine of the Mire-Saint (24 rooms) - tilted sunken temple, silt golems, zealots
  8. The Maw of the Fen (18 rooms)             - root catacombs and Vaelgrath's Silt Throne

Zero em dashes or en dashes. Metric units. Short 1 to 2 sentence default room
descriptions with richer examine lore. Every exit is paired and every room is
reachable from gs_causeway_head.
"""

from __future__ import annotations

AREA_ID = "gossamer_swamp"
AREA_NAME = "The Gossamer Fen"
ENTRY_ROOM_ID = "gs_causeway_head"
EXTERNAL_ENTRY_ROOM_ID = "io_bandit_camp"
EXTERNAL_ENTRY_DIR = "southeast"
EXTERNAL_RETURN_DIR = "northwest"

REGIONS = {
    "causeway": "The Sunken Causeway",
    "channels": "The Blackwater Channels",
    "hummocks": "The Peat Hummocks",
    "gossamer_core": "The Gossamer Core",
    "reedwatch": "Sunken Village of Reedwatch",
    "lantern_fen": "The Lantern Fen",
    "drowned_shrine": "The Drowned Shrine",
    "maw": "The Maw of the Fen",
}

OPPOSITE_DIR = {
    "north": "south",
    "south": "north",
    "east": "west",
    "west": "east",
    "northeast": "southwest",
    "southwest": "northeast",
    "northwest": "southeast",
    "southeast": "northwest",
    "up": "down",
    "down": "up",
    "in": "out",
    "out": "in",
    "cave": "out",
    "enter": "out",
}


def _r(
    rid: str,
    title: str,
    region: str,
    desc: str,
    examine: str = "",
    mobs: list[str] | None = None,
    poison_bog: bool = False,
    wisp_zone: bool = False,
    safe_camp: bool = False,
    landmark: str = "",
    searchable: str = "",
) -> dict:
    return {
        "id": rid,
        "title": title,
        "region": region,
        "desc": desc,
        "examine": examine or desc,
        "mobs": list(mobs or []),
        "exits": {},
        "poison_bog": poison_bog,
        "wisp_zone": wisp_zone,
        "safe_camp": safe_camp,
        "landmark": landmark,
        "searchable": searchable,
    }


def _build_rooms() -> dict[str, dict]:
    rooms: dict[str, dict] = {}

    def add(room: dict) -> None:
        rid = room["id"]
        if rid in rooms:
            raise ValueError(f"Duplicate room id: {rid}")
        rooms[rid] = room

    def link(a: str, d: str, b: str, rev: str | None = None) -> None:
        if a not in rooms or b not in rooms:
            raise ValueError(f"Missing room in link {a} -({d})-> {b}")
        rdir = rev or OPPOSITE_DIR[d]
        if d in rooms[a]["exits"] and rooms[a]["exits"][d] != b:
            raise ValueError(f"Exit conflict on {a}.{d}: {rooms[a]['exits'][d]} vs {b}")
        if rdir in rooms[b]["exits"] and rooms[b]["exits"][rdir] != a:
            raise ValueError(f"Reverse exit conflict on {b}.{rdir}: {rooms[b]['exits'][rdir]} vs {a}")
        rooms[a]["exits"][d] = b
        rooms[b]["exits"][rdir] = a

    # =========================================================================
    # REGION 1: THE SUNKEN CAUSEWAY & REED VERGE (24 rooms)
    # Entry from Bandit Camp (southeast) -> gs_causeway_head
    # =========================================================================
    r1 = [
        _r("gs_causeway_head", "Head of the Sunken Causeway", "causeway",
           "Rotted oak pilings carry a narrow timber road southeast into black standing water. A weathered signpost advises solo travellers to turn around while they still own both boots.",
           "The pilings are bolted with iron pins thick as wrists, all furred in orange rust. Far to the northwest, dry ridges rise toward the island's old farmland.",
           safe_camp=True, landmark="causeway_head"),
        _r("gs_causeway_cairn", "The Warning Cairn", "causeway",
           "A heap of pale river stones marks where solid soil surrenders to peat. Someone has wedged a snapped halberd into the stones as a polite suggestion to bring two friends.",
           "Carved into the broadest stone is a tally of travellers who entered alone and a much shorter tally of those who came back.",
           safe_camp=True),
        _r("gs_toll_hut_verge", "Verge of the Old Toll Hut", "causeway",
           "Weeping cypresses lean over a sagging timber landing beside a lantern-lit toll hut. Dry planks groan under your weight above water the colour of stewed tea.",
           "Bunches of dried bog-myrtle hang under the eaves to keep the midges down. It does not work, though the midges smell pleasantly herbaceous.",
           safe_camp=True, landmark="toll_hub"),
        _r("gs_toll_hut_inside", "Warden's Toll Hut", "causeway",
           "A cramped, dry timber cabin smells of tar, peat smoke and stubbornness. Charts of the southeast fen are pinned to the walls with rusted fishhooks.",
           "A brass bell-pull hangs idle beside the shuttered window, its cord ending in frayed hemp. A stout iron stove keeps the damp at bay.",
           safe_camp=True, landmark="warden_hut"),
        _r("gs_causeway_overlook", "Surveyor's Overlook", "causeway",
           "A raised timber platform juts east over a sea of reeds and drowned cypress knees. From here the fen stretches all the way to the salt haze of the southeast coast.",
           "Chalk marks on the railing measure how many centimetres the platform sank since last winter. The number is not encouraging.",
           safe_camp=True, landmark="surveyor_overlook"),
        _r("gs_reed_gate", "The Reed Gate", "causeway",
           "Two moss-hooded stone gateposts tilt inward where the causeway leaves dry pilings behind. Beyond them, the water deepens and the reeds grow taller than a tall troll.",
           "Chiselled letters on the left post read REEDWATCH TOLL, though the village they taxed has been under water for thirty years.",
           mobs=["bog_hound"]),
        _r("gs_cypress_bend", "Cypress Knee Bend", "causeway",
           "Knobby wooden knees poke up through duckweed like knuckles waiting to trip the unwary. The path curves sharply east around a flooded sinkhole.",
           "Old boot-prints end abruptly at the lip of the sinkhole, which is either a warning or a very brief biography.",
           mobs=["bog_hound", "fen_leech_swarm"]),
        _r("gs_drowned_cart", "The Drowned Cart", "causeway",
           "A high-wheeled timber wagon rests up to its axles in black mire beside the trail. Wild marsh marigolds bloom out of the driver's seat.",
           "The iron wheel-rims are still sound, though the crates in the bed have softened into damp pulp.",
           mobs=["fen_leech_swarm"], searchable="bog_cache"),
        _r("gs_sluice_spillway", "Broken Sluice Spillway", "causeway",
           "A collapsed stone sluice spills dark water across the sunken cobbles with a lazy hiss. Slick green algae coats every stone that looks safe to step on.",
           "The bronze crank that once raised the gate has been snapped clean off by something with more strength than patience.",
           mobs=["silt_creeper"]),
        _r("gs_heron_spit", "Heron's Spit", "causeway",
           "A thin tongue of gravel and crushed snail shells curves south into the reeds. Grey herons watch from dead branches with the cold patience of tax collectors.",
           "Small fish bones litter the gravel, picked clean and bleached white.",
           mobs=["bog_hound", "bog_hound"]),
        _r("gs_old_ferry_post", "Old Ferry Post", "causeway",
           "A single tarred post stands in waist-deep water, trailing three metres of rotted mooring rope. Whatever ferry once tied up here has long since joined the mud.",
           "An iron ring near the top of the post is worn bright by decades of chain.",
           mobs=["fen_leech_swarm", "silt_creeper"]),
        _r("gs_reed_tunnel_west", "West Reed Tunnel", "causeway",
           "Plumed reeds arch overhead to form a dim green corridor where the wind dies completely. Every step pulls a wet sigh from the peat underfoot.",
           "Narrow game tracks thread between the stems, too wide for frogs and too low for deer.",
           mobs=["bog_hound", "silt_creeper"]),
        _r("gs_reed_tunnel_east", "East Reed Tunnel", "causeway",
           "Tall saw-grass crowds a muddy deer track that winds between shallow pools. The blades slice quietly at sleeves and cloak hems.",
           "Tiny beads of amber sap cling to the stems where something heavy pushed through minutes ago.",
           mobs=["silt_creeper", "fen_leech_swarm"]),
        _r("gs_mire_fork", "The Mire Fork", "causeway",
           "Three drowned trails meet at a lightning-split willow whose roots form a dry ring. Ahead, the fen opens into channels to the south and peat hummocks to the east.",
           "Someone has tied strips of faded red cloth to the eastern branch and black cloth to the southern one.",
           mobs=["bog_hound", "bog_hound"]),
        _r("gs_smuggler_blind", "Smuggler's Duck Blind", "causeway",
           "A woven wicker blind hides in a dead-end pocket of reeds beside a deep eddy. Empty oilskin satchels rot in the mud behind it.",
           "A loose plank under the wicker hides a dry tin box wedged between willow roots.",
           mobs=["silt_creeper", "drowned_watchman"], searchable="smuggler_stash"),
        _r("gs_midge_hollow", "Midge Hollow", "causeway",
           "Warm, motionless air hangs over a dish-shaped pool dusted with yellow pollen. Clouds of midges drift in slow columns that follow anything with a pulse.",
           "Beneath the pollen film, dark shapes curl and uncurl near the bottom.",
           mobs=["fen_leech_swarm", "fen_leech_swarm"]),
        _r("gs_planking_gap", "The Planking Gap", "causeway",
           "Half the causeway timbers have floated away, leaving a two-metre gap bridged by a single mossy log. The water beneath is opaque and smells of old pennies.",
           "Deep claw gouges score the bark on the far end of the log.",
           mobs=["bog_hound", "silt_creeper"]),
        _r("gs_tannery_ruin", "Sunken Tannery Pit", "causeway",
           "Four brick-lined pits brim with black water that still carries the sour tang of oak bark. Whoever tried to run a tannery on the fen's edge lost the argument with the water table.",
           "Rotted leather scrapings lie piled like dark leaves along the southern rim.",
           mobs=["drowned_watchman"], poison_bog=True),
        _r("gs_willow_arch", "The Willow Arch", "causeway",
           "Two ancient willows have grown together across the trail, draping pale green curtains into the mud. The air beneath is cool and faintly metallic.",
           "Old iron charms dangle from the higher boughs, green with verdigris.",
           mobs=["fen_leech_swarm", "bog_hound"]),
        _r("gs_peat_jetty", "Peat Cutter's Jetty", "causeway",
           "Stacked bricks of cut peat have slumped back into the mire beside a crooked timber jetty. A rusted peat-spade stands upright like a grave marker.",
           "The jetty planks are slippery with frogspawn and wet lichen.",
           mobs=["silt_creeper", "drowned_watchman"]),
        _r("gs_mud_dyke", "The Old Mud Dyke", "causeway",
           "A grass-topped levee runs east along the lip of the deeper swamp, built by hands long gone. On the north side lies damp pasture-edge; on the south, black water.",
           "Burrows honeycomb the bank, some wide enough to swallow a hound whole.",
           mobs=["bog_hound", "bog_hound"]),
        _r("gs_dyke_breach", "Breach in the Dyke", "causeway",
           "Floodwater has chewed a clean notch through the old levee, turning the path into a shin-deep ford. Eddies tug stubbornly at your ankles.",
           "Chunks of mortared stone lie tumbled downstream where the bank gave way.",
           mobs=["fen_leech_swarm", "mire_lurker"]),
        _r("gs_cairn_spur", "Farmland Ridge Spur", "causeway",
           "A dry stony spur climbs slightly northwest before ending at a thorn hedge overlooking distant fields. It is the last dry ground before the fen claims the map.",
           "Wheel tracks on the far side of the hedge suggest farmers once hauled hay near here, then wisely stopped.",
           mobs=["bog_hound"]),
        _r("gs_causeway_end", "End of the Causeway", "causeway",
           "The last oak piling vanishes under black water, leaving only mud-banks and root-bridges ahead. From here the Gossamer Fen does not pretend to welcome visitors.",
           "Three routes branch into the deep mire: channels south, hummocks east, and the old Gossamer trail southeast.",
           mobs=["drowned_watchman", "silt_creeper"]),
    ]
    for rm in r1:
        add(rm)

    link("gs_causeway_head", "southeast", "gs_causeway_cairn")
    link("gs_causeway_head", "north", "gs_cairn_spur")
    link("gs_causeway_cairn", "southeast", "gs_toll_hut_verge")
    link("gs_toll_hut_verge", "in", "gs_toll_hut_inside")
    link("gs_toll_hut_verge", "east", "gs_causeway_overlook")
    link("gs_toll_hut_verge", "south", "gs_reed_gate")
    link("gs_reed_gate", "south", "gs_cypress_bend")
    link("gs_reed_gate", "west", "gs_reed_tunnel_west")
    link("gs_reed_tunnel_west", "south", "gs_drowned_cart")
    link("gs_reed_tunnel_west", "southwest", "gs_smuggler_blind")
    link("gs_drowned_cart", "east", "gs_cypress_bend")
    link("gs_cypress_bend", "east", "gs_sluice_spillway")
    link("gs_cypress_bend", "south", "gs_mire_fork")
    link("gs_sluice_spillway", "east", "gs_reed_tunnel_east")
    link("gs_sluice_spillway", "north", "gs_tannery_ruin")
    link("gs_reed_tunnel_east", "south", "gs_planking_gap")
    link("gs_reed_tunnel_east", "east", "gs_mud_dyke")
    link("gs_mud_dyke", "southeast", "gs_dyke_breach")
    link("gs_mire_fork", "west", "gs_heron_spit")
    link("gs_heron_spit", "south", "gs_old_ferry_post")
    link("gs_old_ferry_post", "east", "gs_midge_hollow")
    link("gs_midge_hollow", "north", "gs_mire_fork")
    link("gs_mire_fork", "east", "gs_willow_arch")
    link("gs_willow_arch", "north", "gs_planking_gap")
    link("gs_willow_arch", "southeast", "gs_causeway_end")
    link("gs_midge_hollow", "southeast", "gs_peat_jetty")
    link("gs_peat_jetty", "east", "gs_causeway_end")

    # =========================================================================
    # REGION 2: THE BLACKWATER CHANNELS (30 rooms)
    # Braided waterways, sunken punts, leech swarms, Mire Lurkers (drag-under)
    # =========================================================================
    r2 = [
        _r("gs_ch_mouth", "Mouth of the Blackwater", "channels",
           "Slow, oil-dark water divides around a clump of drowned alders. The current is barely visible until a twig slides past faster than expected.",
           "Long ribbons of pondweed trail downstream like wet hair.",
           mobs=["fen_leech_swarm", "mire_lurker"]),
        _r("gs_ch_west_bend", "Western Channel Bend", "channels",
           "A narrow towpath clings to the outer bend while black water laps at your knees. Pale bubbles rise in deliberate lines from the silt.",
           "When the bubbles pop, they leave a sharp scent of swamp gas and rot.",
           mobs=["fen_leech_swarm", "silt_creeper"]),
        _r("gs_ch_punt_grave", "Sunken Punt Graveyard", "channels",
           "Four flat-bottomed marsh punts lie half-submerged like cracked ribs in the shallows. Something heavy shifts inside the nearest hull.",
           "One punt still bears faded blue paint and the name GOOD LUCK, which proved optimistic.",
           mobs=["mire_lurker", "drowned_watchman"]),
        _r("gs_ch_eel_weir", "Collapsed Eel Weir", "channels",
           "Woven hazel stakes zigzag across the channel to funnel eels that nobody comes to collect anymore. The trapped flotsam forms a precarious bridge.",
           "A wicker eel-basket wedged against the stakes holds rusted silver buttons and a brass buckle.",
           mobs=["fen_leech_swarm", "mire_lurker"], searchable="weir_basket"),
        _r("gs_ch_alder_isle", "Drowned Alder Islet", "channels",
           "A hump of black turf barely four metres wide rises above the channels, crowned with twisted alders. It offers a dry ledge to catch your breath between pulls.",
           "Charred sticks from an old camp sit under the roots, washed smooth by high water.",
           mobs=["bog_hound", "silt_creeper"]),
        _r("gs_ch_leech_basin", "The Leech Basin", "channels",
           "Warm, stagnant water pools in a wide clay bowl fringed with yellow flags. Dark rings ripple outward wherever your shadow falls.",
           "The mud at the rim is stippled with hundreds of tiny crescent-shaped tracks.",
           mobs=["fen_leech_swarm", "fen_leech_swarm"]),
        _r("gs_ch_root_footbridge", "Tangled Root Footbridge", "channels",
           "Thick cypress roots braid across a deep cut in the peat, forming a natural span slick with spray. Below, the water is too dark to judge its depth.",
           "Strands of torn wool cling to a splintered knot midway across.",
           mobs=["mire_lurker"]),
        _r("gs_ch_oxbow_north", "Northern Oxbow", "channels",
           "An abandoned loop of the channel curves north into stillness, carpeted from bank to bank with bright green duckweed. It looks solid enough to walk on, which is how people drown.",
           "A half-sunk oak barrel bobs gently near the reeds.",
           mobs=["silt_creeper", "fen_leech_swarm"]),
        _r("gs_ch_oxbow_south", "Southern Oxbow", "channels",
           "The far curve of the oxbow narrows into a muddy trough shadowed by dead birches. Something large drags its belly across the far bank and slips under.",
           "Long claw-ruts furrow the clay down to the waterline.",
           mobs=["mire_lurker", "silt_creeper"]),
        _r("gs_ch_stepping_stones", "Sunken Stepping Stones", "channels",
           "Flat slabs of grey slate peek out of the current at awkward strides. Two of them wobble under boot-weight like loose teeth.",
           "Iron dowels once pinned these stones together; only their rust stains remain.",
           mobs=["drowned_watchman", "fen_leech_swarm"]),
        _r("gs_ch_cormorant_snag", "Cormorant Snag", "channels",
           "A bleached tree trunk rises crookedly from mid-channel, hung with drying wings and wet moss. The bank here is firm enough for a party to form a line.",
           "Bird droppings coat the bark in pale streaks, marking it as a landmark visible across the reeds.",
           mobs=["bog_hound", "mire_lurker"]),
        _r("gs_ch_silt_bar", "The Shifting Silt Bar", "channels",
           "Fine black sand has piled into a curved shoal that sucks at every bootstep. Stand still for five seconds and the fen begins filing paperwork to keep you.",
           "A tarnished spearhead juts upright from the shoal at an angle.",
           mobs=["mire_lurker", "mire_lurker"]),
        _r("gs_ch_backwater_nook", "Smuggler's Backwater", "channels",
           "A hidden cove tucks behind a wall of bullrushes where the current stops dead. Rotted mooring posts mark where flatboats once unloaded untaxed cargo.",
           "Half-buried under silt sits a waxed-canvas roll wrapped in twine.",
           mobs=["drowned_watchman", "peat_wight"], searchable="channel_cache"),
        _r("gs_ch_reed_maze_a", "Braided Reeds West", "channels",
           "Shallow channels split and rejoin around narrow tussocks of sedge. Every turn looks identical except for the angle of the dead pines.",
           "Small notches cut into a willow trunk point southeast.",
           mobs=["fen_leech_swarm", "silt_creeper"]),
        _r("gs_ch_reed_maze_b", "Braided Reeds East", "channels",
           "Water trickles over submerged peat shelves while tall reeds hiss overhead. The air tastes faintly of iron and wet moss.",
           "A drowned lantern lies on the silt bed, its glass intact.",
           mobs=["mire_lurker", "fen_leech_swarm"]),
        _r("gs_ch_log_jam", "The Great Log Jam", "channels",
           "Decades of fallen timber have wedged into a tangled dam spanning the channel. You can scramble across the damp trunks while water mutters underneath.",
           "Something has nested in the hollow under the largest oak trunk, lining it with bones and bright brass.",
           mobs=["fen_troll"]),
        _r("gs_ch_deep_eddy", "The Black Eddy", "channels",
           "Two channels collide and spin in a slow, oily whirlpool five metres wide. Foam collects in yellow crescents along the muddy bank.",
           "The water drops off straight down past the bank with no shelf at all.",
           mobs=["mire_lurker", "fen_leech_swarm"]),
        _r("gs_ch_culvert_mouth", "Sunken Stone Culvert", "channels",
           "A low stone arch swallows half the channel, its keystone cracked and bearded with ferns. Cold air breathes out from the dark under the bank.",
           "Mason's marks from the old Reedwatch guild are still legible above the waterline.",
           mobs=["drowned_watchman", "silt_creeper"]),
        _r("gs_ch_lily_flats", "The Black Lily Flats", "channels",
           "Broad, leathery lily pads with bruised purple undersides cover a wide shallow bay. Frogs go abruptly silent the moment you step onto the bank.",
           "Thick stalks wind down into the mud like green rope.",
           mobs=["fen_leech_swarm", "bog_hag"]),
        _r("gs_ch_drowned_ford", "The Drowned Ford", "channels",
           "An old cobbled road dips straight under waist-deep water and resurfaces ten metres away. Iron guide-chains still sag between leaning bollards.",
           "The cobbles are surprisingly level underfoot once you get past the cold.",
           mobs=["drowned_watchman", "drowned_watchman"]),
        _r("gs_ch_troll_arch", "Mossy Culvert Bridge", "channels",
           "A humped stone footbridge spans the deepest channel, its parapet long since tumbled into the weeds. Heavy footprints dent the mud at both approaches.",
           "Scraps of gnawed leather and cracked bone lie under the eastern arch.",
           mobs=["fen_troll", "bog_hound"]),
        _r("gs_ch_poison_backflow", "Sour Backflow", "channels",
           "Yellowish froth gathers where a stagnant tributary bleeds into the main channel. The stench of rotten eggs catches in the back of your throat.",
           "Nothing grows along the waterline here except pale, rubbery shelf-fungi.",
           mobs=["silt_creeper", "bog_hag"], poison_bog=True),
        _r("gs_ch_barge_hulk", "Hulk of the Salt Barge", "channels",
           "The broken spine of a flat-bottomed barge juts out of the peat, its ribs draped in wet weeds. The tilted deck makes an uneven fighting ground.",
           "A rusted strongbox bolted to the stern bench has been pried open from the inside.",
           mobs=["peat_wight", "drowned_watchman"]),
        _r("gs_ch_willow_curtain", "Curtain of Weeping Willows", "channels",
           "Trailing willow whips brush the water surface, hiding the bank until you are practically on top of it. Shadows move softly between the pale trunks.",
           "The soil beneath the willows is surprisingly firm and carpeted in fallen catkins.",
           mobs=["mire_lurker", "bog_hag"]),
        _r("gs_ch_mud_flats", "Tidal Mud Flats", "channels",
           "Brackish water from the far southeast coast creeps in here, leaving glistening black flats scored with crab-holes. The air carries a sharp salt edge.",
           "Bits of sea-glass and driftwood mingle with freshwater reeds.",
           mobs=["silt_creeper", "mire_lurker"]),
        _r("gs_ch_driftwood_pile", "Driftwood Promontory", "channels",
           "Bleached logs and tangled roots have banked up into a dry headland overlooking the lower channels. It is a rare spot where your boots do not squelch.",
           "Tucked between two silvered logs is a faded surveyor's stake.",
           mobs=["bog_hound", "fen_troll"]),
        _r("gs_ch_siphon_pool", "The Siphon Pool", "channels",
           "Water vanishes with a hollow glug into a submerged fissure on the east side of the pool. The sound carries an uncomfortable distance through the reeds.",
           "Floating leaves circle twice before being pulled cleanly out of sight.",
           mobs=["mire_lurker", "peat_wight"]),
        _r("gs_ch_reed_landing", "Reedwatch Boat Landing", "channels",
           "Rotted planks and iron bollards mark where the old village's fishing boats once tied up. Beyond the reeds to the east, tilted gables poke out of the mire.",
           "A cracked wooden sign still swings on one hinge, its lettering washed away.",
           mobs=["drowned_watchman", "peat_wight"]),
        _r("gs_ch_southern_cut", "The Southern Cut", "channels",
           "A straight, man-made ditch cuts south toward the lantern-haunted flats. Its banks are lined with sunken fascines of bound willow.",
           "Pale lights flicker far down the ditch when the mist shifts.",
           mobs=["fen_will_o_wisp", "mire_lurker"]),
        _r("gs_ch_confluence", "The Black Confluence", "channels",
           "Three dark waterways merge in a wide, murmuring basin ringed by drowned cypresses. Paths branch north toward the causeway, east to Reedwatch, and south to the Lantern Fen.",
           "A stone marker post stands at mid-water, its carved arrows pointing in four directions, three of them wet.",
           mobs=["mire_lurker", "fen_leech_swarm"], landmark="black_confluence"),
    ]
    for rm in r2:
        add(rm)

    # Connect Region 1 -> Region 2
    link("gs_peat_jetty", "south", "gs_ch_mouth")
    link("gs_causeway_end", "south", "gs_ch_root_footbridge")
    # Internal Blackwater Channels (organic loops, oxbows, dead-end caches)
    link("gs_ch_mouth", "west", "gs_ch_west_bend")
    link("gs_ch_mouth", "southeast", "gs_ch_alder_isle")
    link("gs_ch_west_bend", "south", "gs_ch_punt_grave")
    link("gs_ch_punt_grave", "east", "gs_ch_eel_weir")
    link("gs_ch_punt_grave", "southwest", "gs_ch_backwater_nook")
    link("gs_ch_eel_weir", "north", "gs_ch_alder_isle")
    link("gs_ch_alder_isle", "east", "gs_ch_root_footbridge")
    link("gs_ch_alder_isle", "southeast", "gs_ch_leech_basin")
    link("gs_ch_root_footbridge", "east", "gs_ch_oxbow_north")
    link("gs_ch_oxbow_north", "south", "gs_ch_oxbow_south")
    link("gs_ch_oxbow_south", "west", "gs_ch_stepping_stones")
    link("gs_ch_stepping_stones", "north", "gs_ch_root_footbridge")
    link("gs_ch_leech_basin", "east", "gs_ch_stepping_stones")
    link("gs_ch_leech_basin", "south", "gs_ch_cormorant_snag")
    link("gs_ch_cormorant_snag", "west", "gs_ch_reed_maze_a")
    link("gs_ch_reed_maze_a", "south", "gs_ch_silt_bar")
    link("gs_ch_silt_bar", "east", "gs_ch_reed_maze_b")
    link("gs_ch_reed_maze_b", "north", "gs_ch_cormorant_snag")
    link("gs_ch_stepping_stones", "southeast", "gs_ch_log_jam")
    link("gs_ch_log_jam", "south", "gs_ch_deep_eddy")
    link("gs_ch_log_jam", "east", "gs_ch_culvert_mouth")
    link("gs_ch_culvert_mouth", "south", "gs_ch_lily_flats")
    link("gs_ch_deep_eddy", "west", "gs_ch_reed_maze_b")
    link("gs_ch_deep_eddy", "east", "gs_ch_lily_flats")
    link("gs_ch_deep_eddy", "south", "gs_ch_drowned_ford")
    link("gs_ch_drowned_ford", "east", "gs_ch_troll_arch")
    link("gs_ch_drowned_ford", "west", "gs_ch_poison_backflow")
    link("gs_ch_poison_backflow", "south", "gs_ch_mud_flats")
    link("gs_ch_mud_flats", "southeast", "gs_ch_driftwood_pile")
    link("gs_ch_driftwood_pile", "east", "gs_ch_confluence")
    link("gs_ch_drowned_ford", "south", "gs_ch_barge_hulk")
    link("gs_ch_barge_hulk", "south", "gs_ch_confluence")
    link("gs_ch_troll_arch", "south", "gs_ch_willow_curtain")
    link("gs_ch_willow_curtain", "west", "gs_ch_barge_hulk")
    link("gs_ch_willow_curtain", "east", "gs_ch_reed_landing")
    link("gs_ch_lily_flats", "southeast", "gs_ch_siphon_pool")
    link("gs_ch_siphon_pool", "south", "gs_ch_reed_landing")
    link("gs_ch_confluence", "south", "gs_ch_southern_cut")

    # =========================================================================
    # REGION 3: THE PEAT HUMMOCKS & CYPRESS SPINES (28 rooms)
    # Raised dry islands, poison bog pockets, Fen Trolls (tank check), pack hounds
    # =========================================================================
    r3 = [
        _r("gs_hm_entry", "First Peat Hummock", "hummocks",
           "Spongy mounds of heather and peat rise above dark, bubbling hollows. Fallen cypress trunks serve as narrow bridges between the dry patches.",
           "A faint yellow vapour drifts from the lower hollows to the east.",
           mobs=["bog_hound", "bog_hound"]),
        _r("gs_hm_spine_west", "West Cypress Spine", "hummocks",
           "A ridge of gnarled cypress roots snakes east above the bog like the backbone of a buried beast. The footing is narrow but firm.",
           "Shelf-fungi big as dinner plates step up the trunks in neat tiers.",
           mobs=["silt_creeper", "bog_hound"]),
        _r("gs_hm_poison_bowl", "The Fuming Peat Bowl", "hummocks",
           "Acids and rotting moss have turned this sunken pocket into a simmering yellow-green mire. The air stings your eyes and tastes of bitter copper.",
           "Bleached animal ribs protrude from the crusted rim.",
           mobs=["silt_creeper", "bog_hag"], poison_bog=True),
        _r("gs_hm_troll_knoll", "Troll's Knoll", "hummocks",
           "A broad hillock of dry turf is trampled flat and littered with cracked marrow-bones. Heavy club-marks dent the nearest cypress trunk.",
           "This is clearly a place where one adventurer gets flattened and three adventurers get rich.",
           mobs=["fen_troll"]),
        _r("gs_hm_birch_crown", "Birch Crown Hummock", "hummocks",
           "White-barked bog birches crowd a high peat mound, their leaves rattling dryly in the damp breeze. Below, the swamp spreads like spilled ink.",
           "A hawk's abandoned nest sits in the highest fork.",
           mobs=["bog_hound", "bog_hound", "silt_creeper"]),
        _r("gs_hm_root_bridge_a", "Slick Trunk Crossing", "hummocks",
           "A single lightning-felled pine bridges two hummocks over a bubbling vent of bog gas. Bark peels away under your soles.",
           "Looking down reveals nothing but black soup and slow grey bubbles.",
           mobs=["silt_creeper"], poison_bog=True),
        _r("gs_hm_moss_shelf", "Velvet Moss Shelf", "hummocks",
           "Thick cushions of emerald sphagnum coat a wide shelf of peat, soaking up every footstep in silence. It feels like walking on a wet mattress.",
           "Pale bog-orchids occasionally push up through the thickest cushions.",
           mobs=["bog_hag", "fen_leech_swarm"], searchable="bog_orchid"),
        _r("gs_hm_hound_den", "Bog Hound Warren", "hummocks",
           "Tunnels dug into the dry underside of a peat bank smell strongly of wet fur and old carrion. Low growls echo from the shadows.",
           "Chewed leather boots and a dented bronze helm sit outside the largest burrow.",
           mobs=["bog_hound", "bog_hound", "bog_hound"]),
        _r("gs_hm_sulphur_vent", "The Sulphur Vent", "hummocks",
           "A ragged crack in the peat hisses out warm, sour mist that turns silver coins black in minutes. The ground around the vent is crusted in pale yellow grit.",
           "Breathing deeply here is an experiment nobody recommends twice.",
           mobs=["silt_creeper", "silt_creeper"], poison_bog=True),
        _r("gs_hm_fallen_watchtower", "Fallen Timber Watchpost", "hummocks",
           "The rotted beams of an old border watchpost lie collapsed across a high hummock. Its iron brazier bowl still holds rainwater and dead leaves.",
           "A brass spyglass tube, its lenses long cracked, lies half-buried in the heather.",
           mobs=["drowned_watchman", "peat_wight"], searchable="watchpost_box"),
        _r("gs_hm_cranberry_rise", "Sourberry Rise", "hummocks",
           "Tangled runners of wild marsh cranberries crimson the top of a sunlit hummock. The berries are sharp enough to make a troll squint.",
           "Tracks of both hounds and heavy two-legged brutes cross the crest.",
           mobs=["bog_hound", "fen_troll"]),
        _r("gs_hm_mire_pit", "The Boiling Mire Pit", "hummocks",
           "Thick greenish mud heaves with slow gas bubbles the size of soup bowls. A thin crust of dried peat skirts the northern rim.",
           "Any stray step off the rim sinks past the knee instantly.",
           mobs=["mire_lurker", "silt_creeper"], poison_bog=True),
        _r("gs_hm_hag_tree", "The Knotted Hag-Tree", "hummocks",
           "A dead oak stands twisted like a clenched fist, hung with bundles of marsh grass, crow feathers and dried frog skins. The air feels pricklish.",
           "Fresh charcoal marks circle the base of the trunk.",
           mobs=["bog_hag", "bog_hag"]),
        _r("gs_hm_peat_cliff", "The Cut Peat Bank", "hummocks",
           "Old peat-cutting left a sheer two-metre wall of dark brown turf curving along the hummock's flank. Narrow steps hacked into the wall lead up to the ridge.",
           "Layers of preserved pine needles and ancient twigs show like pages in a damp book.",
           mobs=["drowned_watchman", "silt_creeper"]),
        _r("gs_hm_cedar_hollow", "Drowned Cedar Hollow", "hummocks",
           "Reddish cedar trunks lie preserved in the acidic bog, harder than fresh timber and slick as soap. The sweet cedar scent fights a losing battle with swamp gas.",
           "Carved initials on one fallen trunk date back forty years.",
           mobs=["fen_troll", "silt_creeper"]),
        _r("gs_hm_cairn_knoll", "Three-Stone Knoll", "hummocks",
           "Three upright slabs of grey granite lean together on a bare peat hump, marking an old boundary nobody remembers. Lichen covers them in orange maps.",
           "Offerings of tarnished copper and bog-amber sit in the hollow between the stones.",
           mobs=["peat_wight", "bog_hag"], searchable="boundary_stones"),
        _r("gs_hm_venom_sink", "Venom-Reed Sink", "hummocks",
           "Purple-stemmed reeds crowd a foul hollow where green vapour clings knee-high. The stems weep a sticky sap that raises blisters on bare skin.",
           "Silt creepers favour this hollow for shedding their skins.",
           mobs=["silt_creeper", "silt_creeper", "fen_leech_swarm"], poison_bog=True),
        _r("gs_hm_troll_ford", "Troll's Root-Ford", "hummocks",
           "Two massive cypress trunks have been dragged into place to bridge a wide ditch. The engineering is crude, effective, and clearly meant for something heavy.",
           "Fresh mud smears the bark in handprints wider than a shield.",
           mobs=["fen_troll", "fen_troll"]),
        _r("gs_hm_amber_bar", "Bog-Amber Ridge", "hummocks",
           "A dry spine of gravel and dark peat gleams here and there with tiny nodules of cloudy yellow resin. The view east looks straight into the Gossamer Core.",
           "Most nodules are no bigger than peas, though old roots sometimes trap larger lumps.",
           mobs=["bog_hound", "peat_wight"]),
        _r("gs_hm_wight_barrow", "Sunken Peat Barrow", "hummocks",
           "A low turf mound with a collapsed stone doorway hunkers between two hummocks. Cold air trickles out of the gap, smelling of wet wool and old iron.",
           "The lintel stone is carved with a faded wave-and-reed crest.",
           mobs=["peat_wight", "peat_wight"]),
        _r("gs_hm_mist_verge", "Verge of the Mist", "hummocks",
           "Pale grey fog rolls out from the eastern canopy and pools in the troughs between hummocks. Sound dulls to a polite hush.",
           "Through the mist, towering silk-draped willows loom over the classic Gossamer trails.",
           mobs=["bog_hag", "fen_will_o_wisp"]),
        _r("gs_hm_fern_island", "Bracken Island", "hummocks",
           "Waist-high marsh ferns blanket a generous oval hummock surrounded by dark pools. It is dry enough to camp, provided the hounds agree.",
           "Crushed fern fronds mark where a pack slept an hour ago.",
           mobs=["bog_hound", "bog_hound"]),
        _r("gs_hm_gas_flat", "The Dead-Air Flat", "hummocks",
           "Not a single blade of grass grows on this saucer of grey-green peat. Warm miasma rises in shimmering threads that make your eyes water.",
           "A rusted kettle and a pair of leather boots sit ten paces in, owner absent.",
           mobs=["silt_creeper", "bog_hag"], poison_bog=True),
        _r("gs_hm_cypress_cathedral", "Cypress Spine Crossing", "hummocks",
           "Fluted grey trunks soar twenty metres overhead, their branches knitting a dim vault above the peat. Trails split toward the Gossamer Core and Sunken Reedwatch.",
           "Hanging moss sways softly even when no wind reaches the ground.",
           mobs=["fen_troll", "bog_hag"], landmark="cypress_crossing"),
        _r("gs_hm_orchid_nook", "Hidden Orchid Hummock", "hummocks",
           "A secluded mound tucked behind two poison hollows blooms with ghostly white marsh orchids. Their sweet scent cuts cleanly through the bog rot.",
           "Herbalists pay well for intact blooms harvested before the frost.",
           mobs=["spidranox_broodmother"], searchable="bog_orchid"),
        _r("gs_hm_sunken_stump", "Hollow Giant Stump", "hummocks",
           "The rotted stump of an ancient cypress stands wide as a cottage, its hollow centre floored with dry wood-dust. Something has scratched tally marks inside.",
           "The wood-dust hides a discarded leather pouch.",
           mobs=["peat_wight", "silt_creeper"], searchable="stump_pouch"),
        _r("gs_hm_north_rim", "Northern Fen Rim", "hummocks",
           "High peat banks border the edge of the eastern mire where dry scrub tries and fails to take root. Far off to the northwest, the island hills show grey through mist.",
           "An old surveyor's cairn marks the rim of the deep fen.",
           mobs=["bog_hound", "drowned_watchman"]),
        _r("gs_hm_south_step", "Southern Hummock Step", "hummocks",
           "Stepped root-ledges drop south from the hummocks down toward the flooded roofs of Reedwatch. Black water mirrors the grey sky below.",
           "A weathered timber ladder lies half-buried in the mud.",
           mobs=["drowned_watchman", "fen_troll"]),
    ]
    for rm in r3:
        add(rm)

    # Connect Region 1 -> Region 3
    link("gs_dyke_breach", "east", "gs_hm_entry")
    link("gs_causeway_end", "east", "gs_hm_spine_west")
    # Internal Peat Hummocks (loops, spurs, poison-bog pockets)
    link("gs_hm_entry", "south", "gs_hm_spine_west")
    link("gs_hm_entry", "northeast", "gs_hm_north_rim")
    link("gs_hm_north_rim", "east", "gs_hm_birch_crown")
    link("gs_hm_entry", "east", "gs_hm_poison_bowl")
    link("gs_hm_poison_bowl", "east", "gs_hm_troll_knoll")
    link("gs_hm_birch_crown", "south", "gs_hm_troll_knoll")
    link("gs_hm_birch_crown", "east", "gs_hm_fallen_watchtower")
    link("gs_hm_spine_west", "east", "gs_hm_root_bridge_a")
    link("gs_hm_root_bridge_a", "north", "gs_hm_poison_bowl")
    link("gs_hm_root_bridge_a", "east", "gs_hm_moss_shelf")
    link("gs_hm_root_bridge_a", "south", "gs_hm_hound_den")
    link("gs_hm_hound_den", "east", "gs_hm_sulphur_vent")
    link("gs_hm_sulphur_vent", "north", "gs_hm_moss_shelf")
    link("gs_hm_moss_shelf", "north", "gs_hm_troll_knoll")
    link("gs_hm_troll_knoll", "east", "gs_hm_cranberry_rise")
    link("gs_hm_fallen_watchtower", "south", "gs_hm_cranberry_rise")
    link("gs_hm_cranberry_rise", "east", "gs_hm_mire_pit")
    link("gs_hm_mire_pit", "south", "gs_hm_hag_tree")
    link("gs_hm_moss_shelf", "southeast", "gs_hm_peat_cliff")
    link("gs_hm_peat_cliff", "east", "gs_hm_hag_tree")
    link("gs_hm_peat_cliff", "south", "gs_hm_cedar_hollow")
    link("gs_hm_sulphur_vent", "southeast", "gs_hm_cedar_hollow")
    link("gs_hm_cedar_hollow", "east", "gs_hm_cairn_knoll")
    link("gs_hm_cairn_knoll", "north", "gs_hm_hag_tree")
    link("gs_hm_hag_tree", "east", "gs_hm_venom_sink")
    link("gs_hm_venom_sink", "northeast", "gs_hm_orchid_nook")
    link("gs_hm_venom_sink", "south", "gs_hm_troll_ford")
    link("gs_hm_cairn_knoll", "east", "gs_hm_troll_ford")
    link("gs_hm_troll_ford", "east", "gs_hm_amber_bar")
    link("gs_hm_amber_bar", "north", "gs_hm_mist_verge")
    link("gs_hm_mire_pit", "east", "gs_hm_mist_verge")
    link("gs_hm_cedar_hollow", "south", "gs_hm_fern_island")
    link("gs_hm_fern_island", "east", "gs_hm_wight_barrow")
    link("gs_hm_wight_barrow", "north", "gs_hm_cairn_knoll")
    link("gs_hm_wight_barrow", "east", "gs_hm_cypress_cathedral")
    link("gs_hm_troll_ford", "south", "gs_hm_cypress_cathedral")
    link("gs_hm_amber_bar", "south", "gs_hm_gas_flat")
    link("gs_hm_gas_flat", "west", "gs_hm_cypress_cathedral")
    link("gs_hm_fern_island", "southwest", "gs_hm_sunken_stump")
    link("gs_hm_cypress_cathedral", "south", "gs_hm_south_step")

    # =========================================================================
    # REGION 4: THE CLASSIC GOSSAMER CORE (30 rooms)
    # Direct homage to IoM Gossamer Swamp (south entry, western cave/out,
    # A: Old Druid of the Nature, B: Mistweaver, C: Huge Spidranox) + expanded!
    # =========================================================================
    r4 = [
        _r("gs_core_south_gate", "Southern Trail of Gossamer Swamp", "gossamer_core",
           "Ancient twisted willows arch over a sunken peat path heading north into the heart of the old swamp. Silvery mist coils around your shins like inquisitive cats.",
           "This is the classic southern approach marked on Cartographer Brann's oldest parchment.",
           mobs=["bog_hag", "silt_creeper"]),
        _r("gs_core_neck", "Narrow Mire Neck", "gossamer_core",
           "Black pools press in from both sides, pinching the trail to a single root-bound strip. Something ripples under the reeds without showing its back.",
           "Old iron lantern-hooks remain hammered into the willow trunks, long empty.",
           mobs=["mire_lurker", "fen_leech_swarm"]),
        _r("gs_core_three_bar", "Three-Fork Mire", "gossamer_core",
           "The narrow trail opens onto a three-way bar of firm peat ringed by dead pines. Short spurs jut west and east into drowned thickets.",
           "A cracked milestone reads only GOSSAMER in mossy letters.",
           mobs=["bog_hound", "bog_hag"]),
        _r("gs_core_west_pocket", "West Thicket Pocket", "gossamer_core",
           "Tangled alder roots close off a mossy pocket where the mist settles thick as wool. Pale spider-thread glints between the twigs.",
           "Small bundles of cocooned insects dangle from the lower branches.",
           mobs=["spidranox_broodmother"]),
        _r("gs_core_east_pocket", "East Thicket Pocket", "gossamer_core",
           "A muddy cul-de-sac ends in a wall of briars and black water. Fallen willow boughs hide a dry hollow behind the roots.",
           "Among the dry roots lies a tarnished silver ring-box, half-rotted.",
           mobs=["peat_wight", "silt_creeper"], searchable="core_briar_box"),
        _r("gs_core_spine_n1", "Gossamer Spine", "gossamer_core",
           "The main peat trail pushes north between twin drowned sinkholes. Above, webs heavy with dew sag like silver hammocks between the boughs.",
           "Every breeze sets the webs shivering with cold droplets.",
           mobs=["spidranox_broodmother", "mire_lurker"]),
        _r("gs_core_cross_belt", "The Five-Hummock Belt", "gossamer_core",
           "Five linked hummocks stretch east to west across the belly of the classic swamp. Trails branch west toward a dark cave mouth and east toward silk-choked hollows.",
           "Footprints of boots, paws, and far too many chitinous legs cross the mud here.",
           mobs=["fen_troll", "bog_hag"]),
        _r("gs_core_belt_w1", "West Belt Mire", "gossamer_core",
           "The peat softens into ankle-deep slurry as the western belt curves toward rising limestone. Pale ferns sprout from every mossy ledge.",
           "A faint cool draught drifts from the northwest.",
           mobs=["mire_lurker", "silt_creeper"]),
        _r("gs_core_belt_w2", "Limestone Lip of the Mire", "gossamer_core",
           "Wet grey rock shoulders up through the swamp floor, creating a low overhang choked with hanging moss. The trail turns north toward a shadowed cave mouth.",
           "Chiselled warning runes on the rock have worn down to unreadable scratches.",
           mobs=["fen_troll", "bog_hound"]),
        _r("gs_core_cave_mouth", "Mouth of the Mire Cave", "gossamer_core",
           "A low, dripping cavern mouth yawns in the mossy limestone bank, half-veiled by weeping roots. You can enter the cave or follow the northern ridge toward the Mistweaver's mist.",
           "Cold air smelling of wet chalk and old silk rolls steadily out of the dark.",
           mobs=["spidranox_broodmother", "mire_lurker"], landmark="mire_cave_mouth"),
        _r("gs_core_cave_entry", "Damp Limestone Crawl", "gossamer_core",
           "Slick pale stone closes overhead as the mire cave slopes gently downward. Black seepage pools between calcite ribs on the floor.",
           "The exit back out to the swamp shows as a green-lit arch behind you.",
           mobs=["silt_creeper", "fen_leech_swarm"]),
        _r("gs_core_cave_grotto", "Silt-Drowned Grotto", "gossamer_core",
           "The cave widens into a vaulted grotto where subterranean water laps against pale stalagmites. Silk curtains drape the upper alcoves.",
           "Bones of unfortunate adventurers sit neatly stacked beside a dry ledge.",
           mobs=["spidranox_broodmother", "peat_wight"]),
        _r("gs_core_cave_vault", "Hidden Sump Vault", "gossamer_core",
           "A dead-end chamber behind a calcite curtain holds a dry stone dais above the black water. Ancient explorers left supplies here and never returned for them.",
           "A rusted iron coffer sits wedged behind the dais.",
           mobs=["silt_golem"], searchable="cave_coffer"),
        _r("gs_core_west_north_ledge", "Northern Limestone Ledge", "gossamer_core",
           "A mossy stone shelf climbs north above the cave mouth into swirling silver mist. Every sound echoes strangely off the wet rock.",
           "To the east, the mist thickens into an unnatural wall of pale luminescence.",
           mobs=["fen_will_o_wisp", "bog_hag"]),
        _r("gs_core_belt_e1", "East Belt Causeway", "gossamer_core",
           "Fallen willow trunks form a crooked path east across steaming bog pools. Strands of thick white silk cling to the bark.",
           "The silk is strong enough to twang like bowstring when plucked.",
           mobs=["spidranox_broodmother", "silt_creeper"]),
        _r("gs_core_belt_e2", "Silk-Draped Crossing", "gossamer_core",
           "The eastern belt splits north toward the druid's ancient grove and east into a canopy completely smothered in grey spider-silk. Even the midges avoid the eastern trail.",
           "Old bones hang wrapped in dusty cocoons ten metres overhead.",
           mobs=["spidranox_broodmother", "bog_hag"]),
        _r("gs_core_druid_approach", "Briar Approach to the Grove", "gossamer_core",
           "Living thorny vines weave a natural archway across the hummock, blooming with pale green flowers. The swamp rot gives way to the sharp scent of crushed sage and wet bark.",
           "The thorns seem to lean slightly inward whenever someone carrying steel walks past.",
           mobs=["bog_hag", "fen_troll"]),
        _r("gs_core_druid_fork", "The Root-Ring Fork", "gossamer_core",
           "A ring of moss-bearded oaks frames a clear pool where rain-rings spread without rain. Northeast leads into the Mistweaver's Veil; east lies the Old Druid's hollow.",
           "Carved wooden totems face inward around the pool.",
           mobs=["bog_hag", "fen_will_o_wisp"]),
        _r("gs_core_druid_hollow", "The Old Druid's Willow Hollow", "gossamer_core",
           "An enormous weeping willow forms a domed sanctuary of living green wood above a dry mossy mound. The Old Druid of the Nature keeps his bitter vigil here.",
           "Bundles of dried herbs, gnarled staves and pale bog-orchids hang from the inner branches.",
           mobs=["old_druid_of_nature"], landmark="druid_hollow", searchable="bog_orchid"),
        _r("gs_core_mist_step", "Threshold of the Veil", "gossamer_core",
           "Silver-white fog hangs so thick you can barely see your own sword-point. Shapes drift in the corner of your eye and vanish when you turn.",
           "The ground underfoot is strangely dry and silent, muffled in pale moss.",
           mobs=["fen_will_o_wisp", "bog_hag"]),
        _r("gs_core_mist_mirror", "Pool of Borrowed Reflections", "gossamer_core",
           "A perfectly still black pool reflects a clear starry sky even under heavy grey clouds. Stepping too close makes your reflection lag half a beat behind.",
           "Tiny silver runes are inlaid around the submerged rim.",
           mobs=["fen_will_o_wisp", "peat_wight"]),
        _r("gs_core_mistweaver_veil", "The Mistweaver's Veil", "gossamer_core",
           "Ribbons of solid-looking fog spin slowly around a sunken ring of standing stones. At the centre hovers the Mistweaver, bending light and shadow into sharp-edged lies.",
           "Shards of enchanted glass lie scattered in the moss around the stones.",
           mobs=["mistweaver"], landmark="mistweaver_veil"),
        _r("gs_core_silk_lane_1", "The Webbed Lane", "gossamer_core",
           "Thick ropes of grey silk lace the cypress trunks together into a dim tunnel heading east. The air smells of dry dust and acrid venom.",
           "Touching the wall-webs sends a faint tremor racing deeper into the gloom.",
           mobs=["spidranox_broodmother", "spidranox_broodmother"]),
        _r("gs_core_silk_lane_2", "Cocoon Gallery", "gossamer_core",
           "Dozens of silk-wrapped bundles hang from the canopy at eye height, swaying gently in the draft. Some are boars; a few are wearing boots.",
           "Fresh venom drips slowly from the highest rafters, hissing where it hits the peat.",
           mobs=["spidranox_broodmother", "silt_creeper"], poison_bog=True),
        _r("gs_core_spidranox_nest", "Hollow of the Huge Spidranox", "gossamer_core",
           "A sunken amphitheatre of cypress roots is spun over with a dome of pale, steel-tough silk. At the heart of the web waits the Huge Spidranox, eight eyes gleaming like wet obsidian.",
           "Between the buttress roots lie the tarnished trinkets of travellers who underestimated a spider.",
           mobs=["huge_spidranox"], landmark="spidranox_hollow"),
        _r("gs_core_silk_side_pit", "Broodling Pit", "gossamer_core",
           "A shallow bowl of dry peat beside the silk lane is crowded with split egg-sacs the size of melons. Chitin crunches underfoot.",
           "A few intact egg-sacs pulse sluggishly in the darker crevices.",
           mobs=["spidranox_broodmother", "silt_creeper"]),
        _r("gs_core_poison_skirt", "Southern Venom Skirt", "gossamer_core",
           "Toxic runoff from the spider hollow pools in a bright green ditch bordering the southern trail. Dead reeds float like pale straw.",
           "The stench is sharp enough to peel varnish.",
           mobs=["silt_creeper", "fen_leech_swarm"], poison_bog=True),
        _r("gs_core_root_arch", "The Gossamer Root-Arch", "gossamer_core",
           "A high arch of interwoven cypress roots marks the eastern border of the classic swamp. Beyond it, stone pillars tilt out of the mire toward the Drowned Shrine.",
           "Faded prayer-ribbons are knotted to the underside of the arch.",
           mobs=["mire_zealot", "bog_hag"]),
        _r("gs_core_north_bar", "Northern Mist Bar", "gossamer_core",
           "A ridge of firm peat links the Mistweaver's approaches back toward the Peat Hummocks. Cold fog rolls down the slope like slow water.",
           "Old boot-tracks show parties often retreat this way when the Mistweaver gets rude.",
           mobs=["fen_will_o_wisp", "fen_troll"]),
        _r("gs_core_east_overlook", "Webbed Overlook", "gossamer_core",
           "A high root-shelf behind the spider hollow looks down over the flooded bell-towers of the Drowned Shrine to the south.",
           "A narrow downward scramble connects cleanly to the shrine causeway.",
           mobs=["spidranox_broodmother", "mire_zealot"]),
    ]
    for rm in r4:
        add(rm)

    # Connect Region 3 -> Region 4
    link("gs_hm_mist_verge", "east", "gs_core_north_bar")
    link("gs_hm_amber_bar", "east", "gs_core_belt_w2")
    link("gs_hm_gas_flat", "east", "gs_core_south_gate")
    # Internal Classic Gossamer Core (faithful to IoM Swamp layout + expanded!)
    link("gs_core_south_gate", "north", "gs_core_neck")
    link("gs_core_neck", "north", "gs_core_three_bar")
    link("gs_core_three_bar", "west", "gs_core_west_pocket")
    link("gs_core_three_bar", "east", "gs_core_east_pocket")
    link("gs_core_three_bar", "north", "gs_core_spine_n1")
    link("gs_core_spine_n1", "north", "gs_core_cross_belt")
    link("gs_core_cross_belt", "west", "gs_core_belt_w1")
    link("gs_core_belt_w1", "west", "gs_core_belt_w2")
    link("gs_core_belt_w2", "north", "gs_core_cave_mouth")
    link("gs_core_cave_mouth", "cave", "gs_core_cave_entry", rev="out")
    link("gs_core_cave_entry", "west", "gs_core_cave_grotto")
    link("gs_core_cave_grotto", "north", "gs_core_cave_vault")
    link("gs_core_cave_mouth", "north", "gs_core_west_north_ledge")
    link("gs_core_west_north_ledge", "east", "gs_core_mist_step")
    link("gs_core_west_north_ledge", "west", "gs_core_north_bar")
    link("gs_core_cross_belt", "east", "gs_core_belt_e1")
    link("gs_core_belt_e1", "east", "gs_core_belt_e2")
    link("gs_core_belt_e2", "north", "gs_core_druid_approach")
    link("gs_core_druid_approach", "north", "gs_core_druid_fork")
    link("gs_core_druid_fork", "east", "gs_core_druid_hollow")
    link("gs_core_druid_fork", "west", "gs_core_mist_step")
    link("gs_core_mist_step", "northeast", "gs_core_mistweaver_veil")
    link("gs_core_druid_fork", "north", "gs_core_mist_mirror")
    link("gs_core_mist_mirror", "west", "gs_core_mistweaver_veil")
    link("gs_core_belt_e2", "east", "gs_core_silk_lane_1")
    link("gs_core_silk_lane_1", "east", "gs_core_silk_lane_2")
    link("gs_core_silk_lane_2", "east", "gs_core_spidranox_nest")
    link("gs_core_silk_lane_1", "south", "gs_core_silk_side_pit")
    link("gs_core_silk_side_pit", "west", "gs_core_poison_skirt")
    link("gs_core_poison_skirt", "north", "gs_core_belt_e1")
    link("gs_core_silk_side_pit", "south", "gs_core_root_arch")
    link("gs_core_spidranox_nest", "south", "gs_core_east_overlook")
    link("gs_core_east_overlook", "west", "gs_core_root_arch")

    # =========================================================================
    # REGION 5: SUNKEN VILLAGE OF REEDWATCH (32 rooms)
    # Drowned hamlet, tilted roofs, flooded smithy, bell-gable, safe dry-loft camp
    # =========================================================================
    r5 = [
        _r("gs_rv_gate", "Drowned Gate of Reedwatch", "reedwatch",
           "Two timber gate-posts lean drunkenly out of shin-deep black water, still holding half a rusted portcullis. Ahead, the sunken rooftops of Reedwatch poke through the mist.",
           "A drowned notice-board lists ferry tolls that nobody has paid in three decades.",
           mobs=["drowned_watchman", "drowned_watchman"]),
        _r("gs_rv_west_lane", "Flooded West Lane", "reedwatch",
           "Cottages with caved-in thatch flank a cobbled street submerged under half a metre of dark water. Shutters bang softly when the breeze turns.",
           "Doorways gape like dark mouths just above the waterline.",
           mobs=["drowned_watchman", "peat_wight"]),
        _r("gs_rv_baker_ruin", "The Sunken Bakery", "reedwatch",
           "A domed brick oven still stands dry above the flooded floor, though the only thing rising here now is bog vapour. Broken stoneware litters the shelves.",
           "A rusted iron peel leans against the chimney breast.",
           mobs=["peat_wight", "silt_creeper"]),
        _r("gs_rv_smithy", "Flooded Village Smithy", "reedwatch",
           "The blacksmith's stone hearth juts out of black water like a small island, an anvil still chained to its oak block. Green mould furrs the leather bellows.",
           "Half-finished iron spearheads sit in a quenched trough that never drained.",
           mobs=["drowned_watchman", "silt_golem"]),
        _r("gs_rv_smithy_yard", "Cinder Yard", "reedwatch",
           "Soggy slag and charcoal make a crunching black beach behind the smithy. Rusted horseshoes hang in neat rows on a leaning fence.",
           "Something heavy has rooted through the scrap pile recently.",
           mobs=["fen_troll", "drowned_watchman"]),
        _r("gs_rv_market_square", "Reedwatch Market Pool", "reedwatch",
           "What was once the village square is now a wide black pond ringed by tilted timber stalls. At its centre stands a mossy stone well-head.",
           "The well-head is still dry on top, giving a clear view down four flooded lanes.",
           mobs=["drowned_watchman", "peat_wight", "bog_hag"], landmark="reedwatch_square"),
        _r("gs_rv_tavern_porch", "Porch of the Wet Heron", "reedwatch",
           "A faded sign showing a heron with a tankard creaks above a sunken tavern porch. The front door floats half off its hinges.",
           "Stairs inside the doorway still climb toward an intact upper loft.",
           mobs=["drowned_watchman", "peat_wight"]),
        _r("gs_rv_tavern_taproom", "Flooded Taproom", "reedwatch",
           "Upside-down stools bob gently beside a warped oak bar counter. Sealed clay jugs sit untouched on the highest shelf.",
           "A sturdy timber stair on the north wall climbs up into the dry loft.",
           mobs=["peat_wight", "bog_hag"]),
        _r("gs_rv_dry_loft", "The Dry Loft of the Wet Heron", "reedwatch",
           "Surprisingly dry oak floorboards and a patched slate roof make this upper tavern room a sanctuary above the mire. Someone left a banked brazier and dry blankets here.",
           "Parties use this loft to catch their breath, mend gear and plan the next pull into the shrine or the maw.",
           safe_camp=True, landmark="reedwatch_safe_loft"),
        _r("gs_rv_bell_gable", "The Sunken Bell-Gable", "reedwatch",
           "Only the steep stone gable and bronze bell of the old watch-house rise above the peat. A crooked ladder leads up to the bell-sill.",
           "Tucked inside the dry bell-housing hangs an intact brass Marsh Lantern, still smelling faintly of whale oil.",
           mobs=["peat_wight", "fen_will_o_wisp"], landmark="bell_gable", searchable="marsh_lantern"),
        _r("gs_rv_east_lane", "Flooded East Lane", "reedwatch",
           "Tall rushes grow straight through the floorboards of collapsed boathouses lining the lane. Ripples spread ahead of you in slow V-shapes.",
           "A drowned milestone points east toward the old Shrine Road.",
           mobs=["drowned_watchman", "mire_lurker"]),
        _r("gs_rv_cooper_shop", "The Cooper's Shed", "reedwatch",
           "Iron barrel-hoops lie stacked like rusted bracelets in waist-deep water. Oak staves float in neat, soggy rafts against the back wall.",
           "A brass-bound keg wedged in the rafters remains miraculously dry.",
           mobs=["silt_creeper", "drowned_watchman"], searchable="cooper_keg"),
        _r("gs_rv_mill_wheel", "The Drowned Waterwheel", "reedwatch",
           "A massive moss-furred wooden wheel stands frozen in black silt, its paddles tangled in reeds. The mill-house beside it leans at an alarming angle.",
           "Water still trickles lazily through the broken sluice trough.",
           mobs=["fen_troll", "mire_lurker"]),
        _r("gs_rv_mill_cellar", "Sunken Mill Cellar", "reedwatch",
           "Stone steps descend into a dark, echoing cellar half-filled with cold seepage. Rotted grain sacks slump like drowned sheep along the ledges.",
           "The air is icy and smells of wet flour and old graves.",
           mobs=["peat_wight", "peat_wight"]),
        _r("gs_rv_orchard_north", "Drowned Apple Orchard", "reedwatch",
           "Gnarled apple trees stand ankle-deep in black water, still stubbornly putting out sour green fruit. Fallen branches form a tangle of wet traps.",
           "Long claw-marks score the lowest boughs.",
           mobs=["bog_hound", "bog_hag"]),
        _r("gs_rv_orchard_south", "Orchard Drainage Ditch", "reedwatch",
           "A deep ditch choked with watercress and nettles borders the sunken orchard. Frogs chorus loudly until anything armed approaches.",
           "A small wooden footbridge crosses toward the old churchyard.",
           mobs=["fen_leech_swarm", "silt_creeper"]),
        _r("gs_rv_churchyard", "Reedwatch Churchyard", "reedwatch",
           "Tilted headstones poke through the peat like grey teeth in a bad smile. Several graves have slumped open into pools of dark water.",
           "The carved names are mostly gone, though the dates all stop around thirty years ago.",
           mobs=["peat_wight", "peat_wight", "drowned_watchman"]),
        _r("gs_rv_chapel_nave", "Sunken Village Chapel", "reedwatch",
           "Pews float askew inside a roofless stone chapel where ivy drapes the altar. A cracked bronze censer swings gently on its chain.",
           "Beneath the altar cloth lies a flat stone engraved with the Shrine's old emblem.",
           mobs=["mire_zealot", "peat_wight"]),
        _r("gs_rv_warden_house", "Old Reeve's House", "reedwatch",
           "The largest timber house in Reedwatch has settled crookedly into the mud, its porch half submerged. Iron shutters still bolt the ground windows.",
           "A dry shelf inside the hallway holds sodden tax ledgers and rusted keys.",
           mobs=["drowned_watchman", "drowned_watchman"]),
        _r("gs_rv_warden_study", "Reeve's Tilted Study", "reedwatch",
           "A slanted desk slides books and ink-bottles into the flooded corner of the room. A map of the fen's old drainage sluices hangs askew on the wall.",
           "Red ink circles the Drowned Shrine to the east with the single word: DO NOT OPEN.",
           mobs=["peat_wight", "bog_hag"], searchable="reeve_desk"),
        _r("gs_rv_boathouse_row", "Boathouse Row", "reedwatch",
           "Collapsed timber sheds line the southern edge of the village where the street surrenders completely to the channels. Rotted nets hang from the rafters.",
           "Something large splashes softly beneath the furthest pier.",
           mobs=["mire_lurker", "drowned_watchman"]),
        _r("gs_rv_fish_pier", "Sunken Fishmonger's Pier", "reedwatch",
           "Slanted planks extend south into open black water, crusted with dried scales and green slime. The view south opens onto the flickering Lantern Fen.",
           "A rusted iron scales-arm still hangs from the end post.",
           mobs=["fen_leech_swarm", "mire_lurker"]),
        _r("gs_rv_tannery_lane", "Sour Lane", "reedwatch",
           "Runoff from an old village dye-works pools in a stagnant alley between collapsing walls. Pale yellow film drifts across the water.",
           "The smell makes even the leeches look elsewhere.",
           mobs=["silt_creeper", "bog_hag"], poison_bog=True),
        _r("gs_rv_well_alley", "Alley of the Iron Pump", "reedwatch",
           "A tall iron hand-pump stands in a cobbled alley now submerged to the shins. Pushing the handle produces a hollow cough and black peat.",
           "Chalk marks on the brickwork count days until the water reached the lintels.",
           mobs=["drowned_watchman", "silt_creeper"]),
        _r("gs_rv_weavers_cottage", "The Weaver's Cottage", "reedwatch",
           "A wooden loom sits half-submerged in the front room, its warp threads replaced by thick pale spider-silk. The thatch roof sags dangerously low.",
           "Spidranox scouts occasionally wander down from the Gossamer Core to nest here.",
           mobs=["spidranox_broodmother", "peat_wight"]),
        _r("gs_rv_north_causeway", "Reedwatch North Causeway", "reedwatch",
           "Broken flagstones climb north out of the flooded village toward the Peat Hummocks. Reeds crowd both sides of the narrow verge.",
           "Dry moss along the upper stones shows where the floodwaters stopped.",
           mobs=["drowned_watchman", "bog_hound"]),
        _r("gs_rv_east_bridge", "East Sluice Bridge", "reedwatch",
           "A sturdy stone arch bridges the village's eastern drainage canal, still mostly dry on its crown. Beyond it, ancient shrine pillars rise from the mist.",
           "Carved stone frogs perch on the four corner posts, eroded to smooth lumps.",
           mobs=["mire_zealot", "drowned_watchman"]),
        _r("gs_rv_canal_walk", "Sunken Canal Walk", "reedwatch",
           "A narrow stone towpath runs along the village's eastern canal, slick with wet moss. Dark water slides silently southward.",
           "Iron mooring rings sit just under the surface.",
           mobs=["mire_lurker", "mire_zealot"]),
        _r("gs_rv_guard_barracks", "Flooded Watch Barracks", "reedwatch",
           "Rusted spear-racks and overturned bunks crowd a long timber hall knee-deep in water. The dead watchmen of Reedwatch still muster here out of habit.",
           "A heavy iron key-ring hangs on a peg behind the captain's table.",
           mobs=["drowned_watchman", "drowned_watchman", "peat_wight"]),
        _r("gs_rv_apothecary", "Sunken Apothecary", "reedwatch",
           "Shelves of stoppered green bottles tilt above black water, half of them still sealed with wax. The air smells strongly of camphor and damp thyme.",
           "A few intact antidote phials sit dry on the top shelf.",
           mobs=["bog_hag", "silt_creeper"], searchable="apothecary_shelf"),
        _r("gs_rv_south_sluice", "Reedwatch South Sluice", "reedwatch",
           "Twin iron gates rusted half-open choke the southern exit of the village canal. Beyond them, eerie lights bob over the Lantern Fen.",
           "Scraps of driftwood pile against the bars like a beaver's dam.",
           mobs=["fen_will_o_wisp", "drowned_watchman"]),
        _r("gs_rv_cemetery_crypt", "Sunken Family Crypt", "reedwatch",
           "A small stone mausoleum tilts into the mire at the edge of the churchyard, its bronze door pried half open. Cold mist spills across the threshold.",
           "Inside, a dry stone shelf holds an untouched velvet pouch.",
           mobs=["peat_wight", "silt_golem"], searchable="crypt_shelf"),
    ]
    for rm in r5:
        add(rm)

    # Connect Regions 2 & 3 -> Region 5 (Reedwatch)
    link("gs_ch_reed_landing", "east", "gs_rv_gate")
    link("gs_hm_south_step", "south", "gs_rv_north_causeway")
    # Internal Reedwatch (village streets, alleys, buildings, loft, churchyard)
    link("gs_rv_gate", "east", "gs_rv_west_lane")
    link("gs_rv_gate", "south", "gs_rv_boathouse_row")
    link("gs_rv_west_lane", "north", "gs_rv_baker_ruin")
    link("gs_rv_west_lane", "south", "gs_rv_smithy")
    link("gs_rv_smithy", "west", "gs_rv_smithy_yard")
    link("gs_rv_west_lane", "east", "gs_rv_market_square")
    link("gs_rv_baker_ruin", "east", "gs_rv_north_causeway")
    link("gs_rv_north_causeway", "south", "gs_rv_market_square")
    link("gs_rv_north_causeway", "east", "gs_rv_orchard_north")
    link("gs_rv_market_square", "northeast", "gs_rv_tavern_porch")
    link("gs_rv_tavern_porch", "in", "gs_rv_tavern_taproom")
    link("gs_rv_tavern_taproom", "up", "gs_rv_dry_loft")
    link("gs_rv_market_square", "south", "gs_rv_well_alley")
    link("gs_rv_well_alley", "west", "gs_rv_smithy")
    link("gs_rv_well_alley", "southwest", "gs_rv_boathouse_row")
    link("gs_rv_boathouse_row", "south", "gs_rv_fish_pier")
    link("gs_rv_boathouse_row", "east", "gs_rv_tannery_lane")
    link("gs_rv_tannery_lane", "north", "gs_rv_well_alley")
    link("gs_rv_tannery_lane", "southeast", "gs_rv_south_sluice")
    link("gs_rv_market_square", "east", "gs_rv_east_lane")
    link("gs_rv_east_lane", "north", "gs_rv_bell_gable")
    link("gs_rv_bell_gable", "north", "gs_rv_orchard_north")
    link("gs_rv_orchard_north", "east", "gs_rv_orchard_south")
    link("gs_rv_orchard_south", "east", "gs_rv_churchyard")
    link("gs_rv_churchyard", "east", "gs_rv_chapel_nave")
    link("gs_rv_churchyard", "north", "gs_rv_cemetery_crypt")
    link("gs_rv_east_lane", "south", "gs_rv_warden_house")
    link("gs_rv_warden_house", "in", "gs_rv_warden_study")
    link("gs_rv_warden_house", "south", "gs_rv_south_sluice")
    link("gs_rv_east_lane", "east", "gs_rv_cooper_shop")
    link("gs_rv_cooper_shop", "north", "gs_rv_churchyard")
    link("gs_rv_cooper_shop", "south", "gs_rv_apothecary")
    link("gs_rv_apothecary", "west", "gs_rv_warden_house")
    link("gs_rv_cooper_shop", "east", "gs_rv_east_bridge")
    link("gs_rv_east_bridge", "north", "gs_rv_weavers_cottage")
    link("gs_rv_weavers_cottage", "west", "gs_rv_chapel_nave")
    link("gs_rv_east_bridge", "south", "gs_rv_canal_walk")
    link("gs_rv_canal_walk", "west", "gs_rv_guard_barracks")
    link("gs_rv_guard_barracks", "north", "gs_rv_apothecary")
    link("gs_rv_canal_walk", "south", "gs_rv_mill_wheel")
    link("gs_rv_mill_wheel", "down", "gs_rv_mill_cellar")
    link("gs_rv_mill_wheel", "west", "gs_rv_south_sluice")

    # =========================================================================
    # REGION 6: THE LANTERN FEN (WILL-O'-WISP LABYRINTH) (26 rooms)
    # Eerie peat flats where Will-o'-Wisps mislead exits unless Marsh Lantern held
    # =========================================================================
    r6 = [
        _r("gs_lf_entry_west", "West Verge of the Lantern Fen", "lantern_fen",
           "Low peat flats stretch southward under a ceiling of pale fog, dotted with drifting pinpricks of cold blue light. Every light looks like a friendly campfire until you walk toward it.",
           "Seasoned guides never enter these flats without a real Marsh Lantern to anchor their bearings.",
           mobs=["fen_will_o_wisp", "mire_lurker"], wisp_zone=True),
        _r("gs_lf_entry_north", "Sluice Approach to the Lights", "lantern_fen",
           "Water from Reedwatch's southern sluice fans out across gleaming black peat dotted with bobbing marsh-lights. Your shadow stretches in two directions at once.",
           "The lights hover a metre above the mud and dart away if shouted at.",
           mobs=["fen_will_o_wisp", "peat_wight"], wisp_zone=True),
        _r("gs_lf_false_path_a", "The False Causeway", "lantern_fen",
           "A line of pale stones leads invitingly southeast before vanishing abruptly into bottomless silt. Cold blue sparks dance over the water just beyond reach.",
           "Boot-prints end at the last stone and do not turn back.",
           mobs=["fen_will_o_wisp", "fen_will_o_wisp"], wisp_zone=True),
        _r("gs_lf_false_path_b", "Mirror-Silt Flat", "lantern_fen",
           "An inch of still rainwater over black clay turns the ground into a dark mirror of the sky. It is alarmingly easy to lose track of which way you came.",
           "When a wisp drifts overhead, two lights appear to circle your boots.",
           mobs=["fen_will_o_wisp", "mire_lurker"], wisp_zone=True),
        _r("gs_lf_wisp_ring", "Ring of Pale Lanterns", "lantern_fen",
           "Seven rotted fence posts form a tilted circle in the peat, each crowned with a faint bluish glow. The air hums like a plucked wire.",
           "In the centre of the ring lies a bleached compass whose needle spins lazily without stopping.",
           mobs=["fen_will_o_wisp", "fen_will_o_wisp", "bog_hag"], wisp_zone=True, landmark="wisp_ring"),
        _r("gs_lf_dead_pine", "The Silvered Pine", "lantern_fen",
           "A single lightning-blasted pine stands white as bone in the middle of the dark flats. It is the only honest landmark for half a kilometre.",
           "Carved arrows on the bark point north to Reedwatch and east toward the Shrine.",
           mobs=["peat_wight", "fen_will_o_wisp"]),
        _r("gs_lf_amber_pool", "Luminous Amber Pool", "lantern_fen",
           "Peat water glows faintly green where decaying bog-wood releases cold phosphorescence. Lumps of cloudy bog-amber glint along the western lip.",
           "Scooping near the roots sometimes turns up an intact charm-stone.",
           mobs=["fen_will_o_wisp", "silt_creeper"], wisp_zone=True, searchable="amber_pool"),
        _r("gs_lf_sunken_wagon", "The Lost Coach", "lantern_fen",
           "A lacquered travelling coach sits tilted to its window-frames in black mire, miles from any sensible road. Its brass lamps still hold cold blue marsh-fire.",
           "Someone followed the lights all the way out here with four horses and poor judgment.",
           mobs=["peat_wight", "fen_will_o_wisp"], wisp_zone=True, searchable="lost_coach"),
        _r("gs_lf_gas_vent_a", "Blue-Flame Vent", "lantern_fen",
           "Puffs of swamp gas ignite spontaneously in brief blue flickers over a cracked peat hummock. The air smells sour and metallic.",
           "The flames are cool enough to pass a hand through, though the poison fumes are not.",
           mobs=["fen_will_o_wisp", "silt_creeper"], poison_bog=True, wisp_zone=True),
        _r("gs_lf_reed_island", "Whispering Tussock", "lantern_fen",
           "A wide mound of dry rushes rises like an island in the glowing flats. The wind through the dry stalks sounds uncomfortably like people giving bad directions.",
           "A torn cloak hangs from a snag on the southern edge.",
           mobs=["bog_hag", "fen_will_o_wisp"], wisp_zone=True),
        _r("gs_lf_drowned_cairn", "Sinking Guide-Cairn", "lantern_fen",
           "A tall stack of whitewashed stones leans sideways into the bog, only its top metre still showing. Someone painted a lantern emblem on the capstone.",
           "From here you can spot the Silvered Pine to the northwest.",
           mobs=["drowned_watchman", "fen_will_o_wisp"], wisp_zone=True),
        _r("gs_lf_leech_ditch", "Glowing Leech Trench", "lantern_fen",
           "A narrow water-filled trench cuts diagonally across the flats, lit from below by pale swamp-moss. Dark shapes uncoil whenever water splashes.",
           "Crossing requires a long stride or a willingness to donate blood.",
           mobs=["fen_leech_swarm", "fen_will_o_wisp"], wisp_zone=True),
        _r("gs_lf_ghost_bridge", "The Half-Bridge", "lantern_fen",
           "Three spans of a timber footbridge stand firmly in the mire, leading from nowhere to a sudden drop-off. Wisps bob playfully off the broken end.",
           "The planks are dry enough to fight on without losing your footing.",
           mobs=["peat_wight", "mire_lurker"], wisp_zone=True),
        _r("gs_lf_salt_marsh_w", "Salt-Haze Flats West", "lantern_fen",
           "The far southern edge of the fen meets brackish sea-fog rolling off the southeast coast. Glasswort and stunted reeds crunch under your boots.",
           "Distant surf mutters beyond impenetrable mud-bars to the south.",
           mobs=["mire_lurker", "silt_creeper"]),
        _r("gs_lf_salt_marsh_e", "Salt-Haze Flats East", "lantern_fen",
           "Bleached whale-ribs and driftwood logs protrude from the brackish peat, hung with dripping sea-lettuce. Cold blue lights drift lazily between the ribs.",
           "A rusted ship's lantern lies wedged beneath the largest rib.",
           mobs=["fen_will_o_wisp", "fen_troll"], wisp_zone=True),
        _r("gs_lf_sunken_coffer_nook", "Drowned Smuggler's Vault", "lantern_fen",
           "A hidden dry hummock ringed by deceptive pools holds a stone-lined pit half-covered in turf. Only those who resist the wisps' pull ever find this dead end.",
           "Inside the pit rests a salt-crusted iron chest wrapped in tarred canvas.",
           mobs=["silt_golem", "fen_will_o_wisp"], searchable="lantern_vault"),
        _r("gs_lf_fog_curtain", "Curtain of Cold Fog", "lantern_fen",
           "A bank of waist-high fog rolls endlessly across the peat without ever clearing. Pale lights blink on and off like eyes.",
           "Your own footsteps sound muffled as if wrapped in wet felt.",
           mobs=["fen_will_o_wisp", "bog_hag"], wisp_zone=True),
        _r("gs_lf_shrine_causeway_w", "Sunken Pilgrim's Verge", "lantern_fen",
           "Broken stone paving slabs appear beneath the mud, pointing northeast toward the tilted dome of the Drowned Shrine. Mossy stone lanterns line the verge.",
           "Unlike the wisps, the carved stone lanterns are cold and dark.",
           mobs=["mire_zealot", "fen_will_o_wisp"], wisp_zone=True),
        _r("gs_lf_bog_mirror", "The Black Looking-Glass", "lantern_fen",
           "A wide, dead-calm pool mirrors the drifting wisps so brightly that it looks like a hole punched into a starry void. The mud bank is narrow and treacherous.",
           "Something with pale hands rests just under the surface near the reeds.",
           mobs=["peat_wight", "mire_lurker"], wisp_zone=True),
        _r("gs_lf_willow_lanterns", "Lantern-Hung Willow", "lantern_fen",
           "A solitary willow bristles with dozens of rusted iron cages where travellers once hung real oil lamps. Now only cold wisps nest inside the bars.",
           "A brass plaque nailed to the trunk reads: TRUST IRON, NOT AIR.",
           mobs=["fen_will_o_wisp", "fen_will_o_wisp"], wisp_zone=True),
        _r("gs_lf_poison_sump", "The Green Sump", "lantern_fen",
           "Stagnant brine and rotting peat ferment into a choking green sump along the eastern edge of the flats. Even the wisps keep ten paces back.",
           "Thick bubbles rise and pop with an oily sheen.",
           mobs=["silt_creeper", "bog_hag"], poison_bog=True),
        _r("gs_lf_stone_ring", "Drowned Standing Stones", "lantern_fen",
           "Five mossy monoliths tilt inward around a flat altar-slab awash in black water. Old carvings depict travellers offering coins to a crowned shadow.",
           "The water around the slab is noticeably colder than the rest of the fen.",
           mobs=["mire_zealot", "peat_wight"], wisp_zone=True),
        _r("gs_lf_troll_hummock", "Lantern-Eater's Mound", "lantern_fen",
           "A high clump of dry bracken rises above the mist, strewn with crushed iron lanterns and gnawed shields. A massive fen troll claims this mound as its perch.",
           "Clearly the troll dislikes bright lights as much as visitors.",
           mobs=["fen_troll", "fen_will_o_wisp"]),
        _r("gs_lf_mist_channel", "Channel of Pale Sparks", "lantern_fen",
           "A sluggish waterway threads east through the flats, its surface dusted with drifting sparks of marsh-gas. Stepping stones mark a crooked ford.",
           "The water flows steadily toward the sunken foundations of the Drowned Shrine.",
           mobs=["mire_lurker", "fen_will_o_wisp"], wisp_zone=True),
        _r("gs_lf_south_point", "Southeast Fen Point", "lantern_fen",
           "You stand at the farthest southeastern rim of Gossamer Island where black peat finally surrenders to grey coastal mudflats and salt fog. Nothing lies beyond but tide and reeds.",
           "A weathered bronze benchmark bolt is driven into the last solid boulder on the island.",
           mobs=["fen_troll", "mire_lurker"], landmark="se_point"),
        _r("gs_lf_pilgrim_steps", "Mossy Pilgrim Steps", "lantern_fen",
           "Half-sunk granite steps rise out of the Lantern Fen toward the flooded forecourt of the Drowned Shrine. Incense-burners choked with peat flank the ascent.",
           "Dark robes and bronze bells lie discarded among the weeds.",
           mobs=["mire_zealot", "mire_zealot"]),
    ]
    for rm in r6:
        add(rm)

    # Connect Regions 2 & 5 -> Region 6 (Lantern Fen)
    link("gs_ch_southern_cut", "south", "gs_lf_entry_west")
    link("gs_rv_south_sluice", "south", "gs_lf_entry_north")
    # Internal Lantern Fen (winding wisp loops, landmarks, rewarding dead ends)
    link("gs_lf_entry_west", "east", "gs_lf_false_path_a")
    link("gs_lf_entry_west", "south", "gs_lf_false_path_b")
    link("gs_lf_entry_north", "southwest", "gs_lf_false_path_a")
    link("gs_lf_entry_north", "east", "gs_lf_willow_lanterns")
    link("gs_lf_false_path_a", "south", "gs_lf_wisp_ring")
    link("gs_lf_false_path_b", "east", "gs_lf_wisp_ring")
    link("gs_lf_false_path_b", "south", "gs_lf_salt_marsh_w")
    link("gs_lf_wisp_ring", "northeast", "gs_lf_dead_pine")
    link("gs_lf_dead_pine", "southeast", "gs_lf_willow_lanterns")
    link("gs_lf_wisp_ring", "east", "gs_lf_amber_pool")
    link("gs_lf_wisp_ring", "south", "gs_lf_sunken_wagon")
    link("gs_lf_sunken_wagon", "west", "gs_lf_salt_marsh_w")
    link("gs_lf_sunken_wagon", "east", "gs_lf_gas_vent_a")
    link("gs_lf_amber_pool", "south", "gs_lf_gas_vent_a")
    link("gs_lf_amber_pool", "east", "gs_lf_reed_island")
    link("gs_lf_willow_lanterns", "southwest", "gs_lf_reed_island")
    link("gs_lf_reed_island", "east", "gs_lf_drowned_cairn")
    link("gs_lf_gas_vent_a", "south", "gs_lf_salt_marsh_e")
    link("gs_lf_salt_marsh_e", "northwest", "gs_lf_salt_marsh_w")
    link("gs_lf_salt_marsh_e", "southeast", "gs_lf_south_point")
    link("gs_lf_salt_marsh_e", "east", "gs_lf_leech_ditch")
    link("gs_lf_leech_ditch", "north", "gs_lf_drowned_cairn")
    link("gs_lf_leech_ditch", "east", "gs_lf_ghost_bridge")
    link("gs_lf_ghost_bridge", "south", "gs_lf_sunken_coffer_nook")
    link("gs_lf_drowned_cairn", "east", "gs_lf_fog_curtain")
    link("gs_lf_fog_curtain", "south", "gs_lf_ghost_bridge")
    link("gs_lf_fog_curtain", "northeast", "gs_lf_shrine_causeway_w")
    link("gs_lf_ghost_bridge", "east", "gs_lf_bog_mirror")
    link("gs_lf_bog_mirror", "north", "gs_lf_stone_ring")
    link("gs_lf_bog_mirror", "east", "gs_lf_poison_sump")
    link("gs_lf_poison_sump", "north", "gs_lf_troll_hummock")
    link("gs_lf_stone_ring", "east", "gs_lf_troll_hummock")
    link("gs_lf_stone_ring", "northwest", "gs_lf_fog_curtain")
    link("gs_lf_shrine_causeway_w", "east", "gs_lf_mist_channel")
    link("gs_lf_troll_hummock", "north", "gs_lf_mist_channel")
    link("gs_lf_mist_channel", "northeast", "gs_lf_pilgrim_steps")

    # =========================================================================
    # REGION 7: THE DROWNED SHRINE OF THE MIRE-SAINT (24 rooms)
    # Tilted sunken stone temple, flooded nave, mosaic floor, reliquary, silt golems
    # =========================================================================
    r7 = [
        _r("gs_ds_forecourt", "Flooded Shrine Forecourt", "drowned_shrine",
           "A grand stone plaza tilts twenty degrees into black water, its broken colonnade jutting skyward like snapped teeth. Ahead yawns the dark portico of the Drowned Shrine.",
           "Carved reliefs on the pillars show robed figures bowing to a rising tide.",
           mobs=["mire_zealot", "mire_zealot"], landmark="drowned_shrine_gate"),
        _r("gs_ds_portico", "The Tilted Portico", "drowned_shrine",
           "Massive bronze doors stand wedged permanently open by a century of silt. Every step inside slants sharply downward toward the flooded nave.",
           "The air inside is cool, echoing, and smells of wet limestone and stale incense.",
           mobs=["mire_zealot", "silt_golem"]),
        _r("gs_ds_west_cloister", "West Sunken Cloister", "drowned_shrine",
           "An arched stone walk skirts the western flank of the temple, half-submerged under dark, clear water. Moss drapes the capitals in thick green beards.",
           "Small stone niches once held votive lamps; now they hold pale cave-crickets.",
           mobs=["mire_zealot", "peat_wight"]),
        _r("gs_ds_east_cloister", "East Sunken Cloister", "drowned_shrine",
           "Cracked flagstones slope eastward into a flooded courtyard choked with black lilies. Footsteps echo back from the vaulted ceiling half a second late.",
           "Faded frescoes on the dry upper wall depict a crowned king walking into the fen.",
           mobs=["mire_zealot", "bog_hag"]),
        _r("gs_ds_nave_north", "Upper Flooded Nave", "drowned_shrine",
           "The grand hall of the shrine leans steeply into the peat, its green-and-gold mosaic floor shimmering beneath ankle-deep water. Tall piers divide the gloom.",
           "The mosaic shows the southeast coast before the waters rose.",
           mobs=["mire_zealot", "silt_golem"]),
        _r("gs_ds_nave_south", "Lower Flooded Nave", "drowned_shrine",
           "Here the tilted nave drops to waist-deep black water, lapping against overturned marble benches. Shadows glide silently between the drowned pillars.",
           "A bronze chandelier hangs so low you could strike your helmet on it.",
           mobs=["silt_golem", "mire_lurker"]),
        _r("gs_ds_bell_pit", "The Sunken Bell-Pit", "drowned_shrine",
           "The shrine's collapsed belfry crashed straight through the floor, leaving a vast bronze bell half-buried in mud. Its cracked lip hums faintly when you step near.",
           "Striking the bell is a magnificent way to inform the entire temple where you are.",
           mobs=["silt_golem", "mire_zealot"]),
        _r("gs_ds_vestry", "Flooded Vestry", "drowned_shrine",
           "Soggy vestments of faded crimson hang from iron pegs along the dry upper wall. Overturned cedar chests float in the corners.",
           "One iron-bound reliquary box remains dry on a high stone corbel.",
           mobs=["mire_zealot", "bog_hag"], searchable="vestry_reliquary"),
        _r("gs_ds_scriptorium", "Drowned Scriptorium", "drowned_shrine",
           "Stone reading desks stand slanted in dark water, their chained vellum books swollen into unreadable grey bricks. A dry alcove still holds carved clay tablets.",
           "The tablets name Vaelgrath, the Drowned Sovereign, sealed beneath the baptismal vault.",
           mobs=["peat_wight", "mire_zealot"]),
        _r("gs_ds_reliquary_west", "West Reliquary Alcove", "drowned_shrine",
           "Iron grilles corroded to lace guard small marble ossuaries set into the damp wall. Cold blue marsh-light leaks through a crack in the ceiling.",
           "Silver filigree still clings to the highest reliquary.",
           mobs=["peat_wight", "fen_will_o_wisp"]),
        _r("gs_ds_reliquary_east", "East Reliquary Alcove", "drowned_shrine",
           "A vaulted side-chamber smells strongly of myrrh and wet silt. Stone saints stare mildly down from their pedestals, missing most of their noses.",
           "A loose flagstone near the eastern saint hides a dry offering niche.",
           mobs=["silt_golem", "peat_wight"], searchable="saint_niche"),
        _r("gs_ds_chancel", "The Tilted Chancel", "drowned_shrine",
           "Three broad marble steps climb out of the flooded nave onto a slanted chancel floor. A huge black-stone altar dominates the chamber, streaked with dried silt.",
           "Chiselled across the altar's edge: THE FEN TAKES WHAT THE CROWN FORGOT.",
           mobs=["mire_zealot", "mire_zealot", "silt_golem"], landmark="shrine_altar"),
        _r("gs_ds_choir_loft", "Sinking Choir Gallery", "drowned_shrine",
           "A narrow stone balcony overlooks the flooded nave from five metres up. Half the balustrade has tumbled into the water below.",
           "From here a party can scout the nave before committing to a pull.",
           mobs=["bog_hag", "fen_will_o_wisp"]),
        _r("gs_ds_baptistery", "The Drowned Baptistery", "drowned_shrine",
           "An octagonal chamber centres on a deep circular font brimming with black water that rises and falls with a slow, breathing pulse. Stone steps descend inside the rim.",
           "Cold air rises from the flooded steps, carrying the smell of deep peat and old iron.",
           mobs=["silt_golem", "mire_lurker"], landmark="baptistery"),
        _r("gs_ds_crypt_landing", "Upper Crypt Landing", "drowned_shrine",
           "Wet spiral steps drop below the shrine floor into a vaulted stone vestibule. Water drips in a steady rhythm from the mortar.",
           "Iron torch-brackets line the walls, crusted in black soot.",
           mobs=["peat_wight", "mire_zealot"]),
        _r("gs_ds_ossuary_hall", "Hall of Silt-Bones", "drowned_shrine",
           "Ribs and femurs packed into wall niches stare out through thin curtains of grey roots. The floor is ankle-deep in cold seepage.",
           "The roots belong to cypresses growing twenty metres overhead.",
           mobs=["peat_wight", "peat_wight"]),
        _r("gs_ds_siphon_chapel", "Chapel of the Siphon", "drowned_shrine",
           "A stone sluice built right into the chapel wall drains black water downward with a deep, steady roar. Spray coats the floor in a treacherous sheen.",
           "Grates over the sluice have been bent outward from below.",
           mobs=["mire_lurker", "silt_golem"]),
        _r("gs_ds_poison_cistern", "The Soured Cistern", "drowned_shrine",
           "Stagnant temple runoff collects in a sunken stone basin clouded with yellow-green miasma. The air here burns your lungs.",
           "Rotted ceremonial chalices glint along the submerged steps.",
           mobs=["silt_creeper", "bog_hag"], poison_bog=True),
        _r("gs_ds_north_terrace", "North Shrine Terrace", "drowned_shrine",
           "A mossy stone terrace links the northern flank of the temple back toward the Gossamer Root-Arch. Broken statues lie half-swallowed by fern.",
           "The terrace stays dry enough for a quick regroup.",
           mobs=["mire_zealot", "bog_hag"]),
        _r("gs_ds_south_apse", "The Sunken Apse", "drowned_shrine",
           "A curved stone wall behind the altar frames a shattered rose-window through which reeds grow straight into the temple. Mist pours lazily through the stonework.",
           "Beneath the window sits a cracked bronze offering bowl.",
           mobs=["mire_zealot", "silt_golem"]),
        _r("gs_ds_abbots_cell", "Drowned Abbot's Cell", "drowned_shrine",
           "A small, dry stone cell tucked behind the east cloister still holds a narrow cot and an iron-bound ledger. The door hangs open on one pin.",
           "The ledger's last entry notes that the bell-silt began rising at midnight and never stopped.",
           mobs=["peat_wight", "bog_hag"], searchable="abbot_ledger"),
        _r("gs_ds_root_breach", "The Root-Breached Wall", "drowned_shrine",
           "A massive cypress root has pried apart the shrine's lower masonry, opening a wet passage downward toward the Maw of the Fen. The stone trembles faintly underfoot.",
           "Something old and heavy breathes slowly in the tunnels below.",
           mobs=["silt_golem", "mire_zealot"]),
        _r("gs_ds_bell_tower_base", "Base of the Leaning Belfry", "drowned_shrine",
           "Inside the tilted tower stump, rotted bell-ropes hang like drowned snakes. Looking up reveals a square of grey sky framed in broken slate.",
           "A narrow stone stair spirals up to the choir gallery.",
           mobs=["fen_will_o_wisp", "mire_zealot"]),
        _r("gs_ds_shrine_causeway", "The Shrine Approach", "drowned_shrine",
           "Sunken granite causeway stones bridge the dark canal between Reedwatch and the Drowned Shrine. Mossy stone braziers flank the way.",
           "Heavy footprints in the silt show zealots patrol this span regularly.",
           mobs=["mire_zealot", "drowned_watchman"]),
    ]
    for rm in r7:
        add(rm)

    # Connect Regions 4, 5, 6 -> Region 7 (Drowned Shrine)
    link("gs_core_root_arch", "south", "gs_ds_north_terrace")
    link("gs_rv_east_bridge", "east", "gs_ds_shrine_causeway")
    link("gs_lf_pilgrim_steps", "northeast", "gs_ds_forecourt")
    # Internal Drowned Shrine (monumental set-piece temple with loops & levels)
    link("gs_ds_shrine_causeway", "east", "gs_ds_forecourt")
    link("gs_ds_north_terrace", "south", "gs_ds_forecourt")
    link("gs_ds_forecourt", "east", "gs_ds_portico")
    link("gs_ds_forecourt", "northeast", "gs_ds_west_cloister")
    link("gs_ds_portico", "east", "gs_ds_nave_north")
    link("gs_ds_portico", "south", "gs_ds_bell_tower_base")
    link("gs_ds_bell_tower_base", "up", "gs_ds_choir_loft")
    link("gs_ds_bell_tower_base", "east", "gs_ds_bell_pit")
    link("gs_ds_west_cloister", "east", "gs_ds_vestry")
    link("gs_ds_vestry", "south", "gs_ds_nave_north")
    link("gs_ds_vestry", "east", "gs_ds_scriptorium")
    link("gs_ds_nave_north", "south", "gs_ds_nave_south")
    link("gs_ds_nave_north", "east", "gs_ds_chancel")
    link("gs_ds_nave_south", "west", "gs_ds_bell_pit")
    link("gs_ds_nave_south", "east", "gs_ds_reliquary_west")
    link("gs_ds_nave_south", "south", "gs_ds_baptistery")
    link("gs_ds_reliquary_west", "north", "gs_ds_chancel")
    link("gs_ds_chancel", "northwest", "gs_ds_scriptorium")
    link("gs_ds_chancel", "east", "gs_ds_south_apse")
    link("gs_ds_scriptorium", "east", "gs_ds_east_cloister")
    link("gs_ds_east_cloister", "south", "gs_ds_south_apse")
    link("gs_ds_east_cloister", "east", "gs_ds_abbots_cell")
    link("gs_ds_south_apse", "southwest", "gs_ds_reliquary_east")
    link("gs_ds_reliquary_east", "west", "gs_ds_reliquary_west")
    link("gs_ds_baptistery", "down", "gs_ds_crypt_landing")
    link("gs_ds_crypt_landing", "east", "gs_ds_ossuary_hall")
    link("gs_ds_crypt_landing", "south", "gs_ds_poison_cistern")
    link("gs_ds_ossuary_hall", "east", "gs_ds_siphon_chapel")
    link("gs_ds_siphon_chapel", "south", "gs_ds_root_breach")
    link("gs_ds_poison_cistern", "east", "gs_ds_root_breach")

    # =========================================================================
    # REGION 8: THE MAW OF THE FEN (BOSS LAIR: VAELGRATH) (18 rooms)
    # Root catacombs, tidal siphons, sacrificial causeway, The Silt Throne
    # =========================================================================
    r8 = [
        _r("gs_maw_descent", "Descent into the Root-Maw", "maw",
           "A steep tunnel of tangled cypress roots and slick black clay drops beneath the shrine foundations. Cold mire drips steadily from the braided ceiling.",
           "Every sound down here feels dampened by ten metres of peat overhead.",
           mobs=["silt_golem", "mire_lurker"]),
        _r("gs_maw_vestibule", "The Sunken Vestibule", "maw",
           "Ancient masonry and living roots wrestle for control of a low, echoing chamber. Black water pools shin-deep across carved floor tiles.",
           "Two tunnels branch around a central drainage pit before rejoining deeper in.",
           mobs=["mire_zealot", "peat_wight"]),
        _r("gs_maw_west_root", "West Root-Catacomb", "maw",
           "Thick roots arch like ribs along a curved subterranean passage. Tarnished bronze sconces still hold lumps of grey tallow.",
           "The clay walls are packed with ancient freshwater shells.",
           mobs=["silt_golem", "bog_hag"]),
        _r("gs_maw_east_root", "East Root-Catacomb", "maw",
           "Water seeps continuously down the eastern root-wall, feeding a narrow black gutter. Pale blind crayfish scuttle out of your boot-path.",
           "Scraped grooves on the stone show something heavy was dragged deeper inside.",
           mobs=["mire_lurker", "fen_troll"]),
        _r("gs_maw_leech_vault", "The Blood-Silt Vault", "maw",
           "A warm, low-ceilinged chamber reeks of copper and wet peat. Giant leeches cling to the root-rafters like dark fruit.",
           "Stepping lightly does nothing; they already heard your pulse.",
           mobs=["fen_leech_swarm", "fen_leech_swarm", "mire_lurker"]),
        _r("gs_maw_miasma_gallery", "Gallery of Choking Miasma", "maw",
           "Greenish bog-gas collects in a sunken stone gallery between two root-arches. Holding your breath gets you halfway across.",
           "Cracked alchemy jars lie shattered in the mud.",
           mobs=["bog_hag", "silt_creeper"], poison_bog=True),
        _r("gs_maw_siphon_hall", "Tidal Siphon Hall", "maw",
           "A wide underground canal surges rhythmically as distant coastal tides push brackish water beneath the island. A narrow stone catwalk hugs the north wall.",
           "When the tide pulls back, ancient bronze coins glint briefly in the silt.",
           mobs=["silt_golem", "mire_lurker"]),
        _r("gs_maw_wight_watch", "Watch of the Drowned Guard", "maw",
           "Six rusted suits of mail stand upright in shallow niches, though only half of them stay still when you pass. The chamber guards the bridge to the inner sanctum.",
           "Their shields all bear the same half-submerged crown.",
           mobs=["peat_wight", "drowned_watchman", "silt_golem"]),
        _r("gs_maw_dry_alcove", "Root-Bound Staging Alcove", "maw",
           "A high, dry pocket formed by a knot of ancient heartwood sits just off the siphon hall. It is the last quiet ledge before the Sovereign's causeway.",
           "Scratched into the wood by a past party: BRING A TANK. BRING HEALS. DO NOT SOLO.",
           safe_camp=True, landmark="maw_staging"),
        _r("gs_maw_offering_pit", "The Drowned Offering Pit", "maw",
           "A circular well-chamber is piled around the rim with rusted weapons, rotted banners and tarnished silver. Whatever tribute people threw down here did not appease the king.",
           "A dry stone ledge on the far side holds an intact iron-bound casket.",
           mobs=["silt_golem", "peat_wight"], searchable="maw_casket"),
        _r("gs_maw_bridge_west", "West Span of the Bone Causeway", "maw",
           "A narrow ridge of mortared stone and ancient bog-oak crosses a deep underground lake. Black water laps silently ten centimetres below your soles.",
           "Pale lanterns burn under the water itself, never quite going out.",
           mobs=["mire_zealot", "fen_will_o_wisp"]),
        _r("gs_maw_bridge_east", "East Span of the Bone Causeway", "maw",
           "The causeway widens slightly around two drowned obelisks carved with warnings in an older tongue. Ahead looms the vaulted gate of the Silt Throne.",
           "The water grows noticeably colder with every step.",
           mobs=["silt_golem", "mire_zealot"]),
        _r("gs_maw_echo_chamber", "Chamber of Drowned Echoes", "maw",
           "A side cavern off the underground lake repeats every clink of armour in a slow, watery chorus. Mist hangs in curtains from the stalactites.",
           "Wisps gather here like moths around a cold lamp.",
           mobs=["fen_will_o_wisp", "bog_hag"]),
        _r("gs_maw_troll_pit", "The Sovereign's Kennel", "maw",
           "Heavy iron chains bolted to the rock have long since been snapped clean. Massive bog-trolls lurk here, fed on whatever wanders down from the shrine.",
           "Cracked shields and split helmets line the muddy floor.",
           mobs=["fen_troll", "fen_troll"]),
        _r("gs_maw_throne_gate", "Gate of the Silt Throne", "maw",
           "Twin pillars of black basalt frame a ten-metre arch veiled in dripping roots and cold mist. Beyond lies the court of Vaelgrath, the Drowned Sovereign.",
           "A faint, heavy heartbeat seems to throb through the wet flagstones.",
           mobs=["silt_golem", "mire_zealot"]),
        _r("gs_maw_silt_throne", "The Silt Throne", "maw",
           "A vast flooded cavern rises to a central dais of black stone and petrified cypress roots. Upon the throne sits Vaelgrath, the Drowned Sovereign, crowned in tarnished bronze and dripping mire.",
           "Water swirls slowly around the dais, carrying flecks of gold and bone. This is a fight built for a party, not a hero with a death wish.",
           mobs=["vaelgrath_drowned_sovereign"], landmark="silt_throne"),
        _r("gs_maw_treasury", "The Drowned Treasury", "maw",
           "Behind the Silt Throne, a vaulted recess holds the accumulated hoard of three sunken decades: waterlogged chests, tarnished chalices, and dry stone niches gleaming with charms.",
           "A carved stone coffer sits untouched above the high-water line.",
           mobs=[], searchable="sovereign_hoard", landmark="sovereign_treasury"),
        _r("gs_maw_escape_shaft", "The Sluice-Well Escape", "maw",
           "A narrow spiral of iron rungs climbs a flooded drainage shaft all the way back up toward the Shrine's flooded forecourt. Cool surface air greets your face.",
           "A one-way convenience for victorious parties who would rather not wade back through the root-catacombs.",
           mobs=[]),
    ]
    for rm in r8:
        add(rm)

    # Connect Region 7 -> Region 8 (Maw of the Fen)
    link("gs_ds_root_breach", "down", "gs_maw_descent")
    # Internal Maw of the Fen (loops, staging camp, boss lair, treasury, escape loop)
    link("gs_maw_descent", "south", "gs_maw_vestibule")
    link("gs_maw_vestibule", "west", "gs_maw_west_root")
    link("gs_maw_vestibule", "east", "gs_maw_east_root")
    link("gs_maw_west_root", "south", "gs_maw_leech_vault")
    link("gs_maw_east_root", "south", "gs_maw_miasma_gallery")
    link("gs_maw_leech_vault", "east", "gs_maw_siphon_hall")
    link("gs_maw_miasma_gallery", "west", "gs_maw_siphon_hall")
    link("gs_maw_siphon_hall", "northeast", "gs_maw_dry_alcove")
    link("gs_maw_siphon_hall", "south", "gs_maw_wight_watch")
    link("gs_maw_wight_watch", "west", "gs_maw_offering_pit")
    link("gs_maw_wight_watch", "east", "gs_maw_troll_pit")
    link("gs_maw_wight_watch", "south", "gs_maw_bridge_west")
    link("gs_maw_bridge_west", "east", "gs_maw_bridge_east")
    link("gs_maw_bridge_west", "west", "gs_maw_echo_chamber")
    link("gs_maw_troll_pit", "southwest", "gs_maw_bridge_east")
    link("gs_maw_bridge_east", "south", "gs_maw_throne_gate")
    link("gs_maw_throne_gate", "south", "gs_maw_silt_throne")
    link("gs_maw_silt_throne", "south", "gs_maw_treasury")
    link("gs_maw_treasury", "up", "gs_maw_escape_shaft")
    link("gs_maw_escape_shaft", "up", "gs_ds_forecourt", rev="down")

    return rooms


ROOMS = _build_rooms()


def verify_graph() -> dict:
    """Verify 100% reachability, paired exits, no orphans, and no em/en dashes."""
    from collections import deque

    problems = []
    # 1. Reachability from ENTRY_ROOM_ID
    seen = set()
    q = deque([ENTRY_ROOM_ID])
    while q:
        cur = q.popleft()
        if cur in seen:
            continue
        seen.add(cur)
        for nxt in ROOMS[cur]["exits"].values():
            if nxt not in ROOMS:
                problems.append(f"Broken exit target: {cur} -> {nxt}")
            elif nxt not in seen:
                q.append(nxt)
    orphans = sorted(set(ROOMS.keys()) - seen)
    if orphans:
        problems.append(f"Orphan rooms ({len(orphans)}): {orphans[:10]}")

    # 2. Paired exits
    for rid, rm in ROOMS.items():
        for d, dst in rm["exits"].items():
            back_found = any(t == rid for t in ROOMS[dst]["exits"].values())
            if not back_found:
                problems.append(f"Unpaired exit: {rid} -({d})-> {dst}")

    # 3. Dash check
    for rid, rm in ROOMS.items():
        for field in ("title", "desc", "examine"):
            txt = rm.get(field, "")
            if "\u2014" in txt or "\u2013" in txt:
                problems.append(f"Forbidden dash in {rid}.{field}")

    by_region = {}
    for rm in ROOMS.values():
        by_region[rm["region"]] = by_region.get(rm["region"], 0) + 1

    return {
        "total_rooms": len(ROOMS),
        "reachable": len(seen),
        "by_region": by_region,
        "problems": problems,
    }
