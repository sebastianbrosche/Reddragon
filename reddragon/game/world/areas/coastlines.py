"""
HOLM Coastlines: the northern shore of Illium Holm.

Sixteen interconnected rooms running from the Illium Harbor Quays out along
the Salt-Crusted Breakwater, down the Smugglers' Steps, across the Whispering
Tidal Causeway and the Sea-Spray Flats, into the Barnacle Grottos, over the
Sunken Reef Shallows and up to the Lighthouse Promontory.

Every room carries Room Geometry tags (width_m, ceiling_m, enclosure) and
Sensory Combat tags (sound_mask, sight_mask), plus tidal access notes that a
future tide gate can read against world.world_events.tide_height_m().

This module is pure content. Importing it does not touch the database and it
is not wired into the live world yet. ENTRANCES lists the proposed links back
into Illium City so the integrator can add them deliberately.
"""

AREA_ID = "coastlines"
AREA_NAME = "The Coastlines of Valenholm"
TAG = "coast_id"
MONSTER_TAG = "coast_monster"
LOOT_TAG = "coast_loot"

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
        "illium_room": "I_2_26",
        "illium_title": "Intersection of Azure and Illium",
        "direction": "north",
        "area_room": "cl_quays",
        "return_direction": "south",
        "sentence": "North of the intersection the cobbles give way to salt-bleached planks, and the smell of tar, fish and cold brine rolls up from the Valenholm Harbor Quays.",
    },
    {
        "illium_room": "S_2_37",
        "illium_title": "On Azure Street between Enchant and Titan",
        "direction": "north",
        "area_room": "cl_fishmarket",
        "return_direction": "south",
        "sentence": "A lane of crushed oyster shell runs north from Azure Street toward the Fishmongers' Landing, loud with gulls and the slap of wet fish on marble slabs.",
    },
]

# Tide bands used by tidal_access notes (meters, matching tide_height_m()).
TIDE_BANDS = {
    "low": "tide at or below -0.6 m",
    "mid": "tide between -0.6 m and +1.4 m",
    "high": "tide at or above +1.4 m (surf roar masks sound)",
    "surge": "tide at or above +2.2 m (storm surge)",
}


def _room(rid, title, desc, exits, width_m, ceiling_m, enclosure,
          sound_mask=None, sight_mask=None, noise="moderate", visibility="clear",
          tidal=None, terrain="shore", ambient=None, details=None, hooks=None,
          safe=False):
    return {
        "id": rid,
        "title": title,
        "desc": desc,
        "exits": exits,
        "width_m": width_m,
        "ceiling_m": ceiling_m,
        "enclosure": enclosure,
        "sound_mask": sound_mask,
        "sight_mask": sight_mask,
        "noise": noise,
        "visibility": visibility,
        "tidal_access": tidal or {"always_open": True, "note": "Dry at every tide."},
        "terrain": terrain,
        "ambient": ambient or [],
        "details": details or {},
        "hooks": hooks or [],
        "safe": safe,
    }


ROOMS = [
    _room(
        "cl_quays", "Valenholm Harbor Quays",
        "The great stone quays of Valenholm stretch along the northern shore, their granite blocks worn smooth by generations of boots, barrels and mooring ropes. Merchant cogs and squat fishing smacks rock at their berths, and the air is thick with tar, brine and the sharp tang of gutted fish. Porters shout over the creak of cargo cranes while seagulls wheel and squabble above the bollards, and somewhere a ship's bell tolls the turn of the tide. The quay is broad, nearly 18 m from the warehouse fronts to the water's edge, with open sky overhead. Azure Street lies south through the harbor gate, the Fishmongers' Landing spreads east, and the Salt-Crusted Breakwater runs north out into the bay.",
        {"south": "I_2_26", "east": "cl_fishmarket", "north": "cl_breakwater"},
        18.0, None, "open", sound_mask=None, sight_mask=None, noise="loud", visibility="clear",
        tidal={"always_open": True, "note": "The quay stands well above the highest surge, though spray wets the outer edge at high tide."},
        terrain="quay", safe=True,
        ambient=[
            "A porter drops a crate of salted cod and curses the gulls that descend on it at once.",
            "Mooring ropes groan as a cog shifts against the quay.",
            "A seagull lands on a bollard, eyes a coil of rope, and decides against it.",
        ],
        details={
            "bollards": "Iron bollards shaped like crouching lions hold the mooring lines. Several are scratched with sailors' luck marks.",
            "notice board": "A weathered board by the harbor gate carries tide tables, berth fees and a few rain-blurred bounties.",
        },
        hooks=["harbor_notice_board", "message_bottle_spawn", "ferry_to_outer_holms_future"],
    ),
    _room(
        "cl_fishmarket", "Fishmongers' Landing",
        "Long marble slabs run the length of this landing, heaped with the morning catch: silver mackerel, red gurnard, and crabs with their claws bound in twine. Fishwives in oilskin aprons call prices and slap away the boldest gulls with wet cloths. Scales glitter in the gutters like scattered coins, and the smell is honest, briny and overwhelming. The landing is about 12 m wide and open to the sky. The Harbor Quays lie west, Azure Street climbs south into the city, and a slick stair of green stone descends north to the Smugglers' Steps.",
        {"west": "cl_quays", "south": "S_2_37", "north": "cl_smugglers_steps"},
        12.0, None, "open", noise="loud", visibility="clear",
        tidal={"always_open": True, "note": "Open at every tide. At low tide the fishwives complain the catch smells of mud."},
        terrain="quay", safe=True,
        ambient=[
            "A fishwife guts a mackerel with three quick strokes and flicks the entrails to the gulls.",
            "Crabs rattle inside a wicker creel, claws clicking against the weave.",
        ],
        details={"slabs": "The marble slabs are grooved to drain blood and seawater into the gutter."},
        hooks=["quest_givers_fishwives", "crab_cull_board"],
    ),
    _room(
        "cl_breakwater", "Salt-Crusted Breakwater",
        "A long arm of piled boulders reaches out from the harbor into the bay, built to break the winter swells before they reach the quays. Every stone wears a crust of white salt, and the gaps between them are stuffed with weed, rope ends and the shells of crabs that did not move fast enough. Waves strike the seaward face with a deep, rolling boom that swallows voices and footsteps alike. The walkway along the top is about 4 m wide, with the open sea on one side and the sheltered harbor on the other. The quays lie south, the harbor light stands at the breakwater's end to the north, and a narrow gap between boulders opens east into the Brine Cistern.",
        {"south": "cl_quays", "north": "cl_harbor_light", "east": "cl_brine_cistern"},
        4.0, None, "open", sound_mask="surf_roar", noise="deafening", visibility="clear",
        tidal={"always_open": True, "surf_roar_above_m": 1.4,
               "note": "Walkable at every tide, but above +1.4 m the surf roar masks footsteps and verbal cast cues. At surge tides waves wash over the walkway."},
        terrain="breakwater",
        ambient=[
            "A wave bursts against the outer stones and throws a sheet of spray across the walkway.",
            "Salt crunches underfoot.",
            "The boom of the surf rolls along the boulders like distant thunder.",
        ],
        details={"boulders": "The boulders are each the size of a cart, fitted without mortar and bound by their own weight."},
        hooks=["silent_approach_under_surf", "crab_nest_between_stones"],
    ),
    _room(
        "cl_harbor_light", "Harbor Light Beacon",
        "At the seaward end of the breakwater stands the old harbor light, a squat round tower of whitewashed stone banded with faded red. Its iron door hangs open, and a spiral stair climbs inside toward the lamp room. Gulls crowd the gallery rail and the roof, and their droppings streak the walls like pale wax. From here the whole bay opens out: the causeway to the east, the lighthouse on its headland to the northeast, and grey water beyond. The platform around the tower is roughly 9 m across. The breakwater runs south, the Whispering Tidal Causeway begins to the east, and the stair inside the tower leads up to the lamp room.",
        {"south": "cl_breakwater", "east": "cl_causeway", "up": "cl_lamp_room"},
        9.0, None, "open", sound_mask="surf_roar", noise="loud", visibility="clear",
        tidal={"always_open": True, "surf_roar_above_m": 1.4,
               "note": "Reachable at every tide. Surf roar masks sound above +1.4 m."},
        terrain="breakwater",
        ambient=[
            "Gulls on the gallery rail scream at one another over a scrap of fish.",
            "The tower door bangs once in the wind and swings open again.",
        ],
        hooks=["gull_signal_vantage", "lamp_room_keeper_log"],
    ),
    _room(
        "cl_lamp_room", "Lamp Room of the Harbor Light",
        "The lamp room crowns the harbor light beneath a dome of copper gone green with age. A great lens of concentric glass rings sits on a brass turntable, and beside it stands a keeper's desk strewn with charts, a cold pipe and a logbook swollen with damp. Windows all around look out over the bay, and on clear days the outer holms show as smudges on the horizon. The room is round, about 5 m across, with a low domed ceiling. The spiral stair leads back down to the beacon platform.",
        {"down": "cl_harbor_light"},
        5.0, 3.2, "enclosed", noise="quiet", visibility="clear",
        tidal={"always_open": True, "note": "Sheltered from the tide. In storms the windows rattle and leak."},
        terrain="tower",
        ambient=["The brass turntable ticks faintly as the wind leans on the dome."],
        details={
            "logbook": "The keeper's logbook lists ships, weather and tides in a cramped hand. The last entries mention lights moving on the causeway at night.",
            "lens": "The great lens is cracked along one ring, but it still gathers the light of a lamp into a bright blade.",
        },
        hooks=["keeper_logbook_lore", "signal_lamp_puzzle"],
    ),
    _room(
        "cl_brine_cistern", "Brine Cistern beneath the Breakwater",
        "A gap between the breakwater boulders opens into a hollow chamber where the sea has hollowed out the heart of the wall. Brine collects in a stone basin, and the ceiling drips steadily into it with small, ringing sounds. Old smugglers once used this cistern to hide kegs below the waterline, and iron rings still stud the walls where ropes were tied. The chamber is about 5 m wide, its ceiling of fitted boulders a little over 2 m high. The only way out is west, back onto the Salt-Crusted Breakwater.",
        {"west": "cl_breakwater"},
        5.0, 2.3, "enclosed", sound_mask="surf_roar", sight_mask="darkness", noise="loud", visibility="dim",
        tidal={"always_open": False, "floods_above_m": 1.8,
               "note": "Dry enough to enter below +1.8 m. Above that the basin overflows and the chamber floods to the chest, and at surge tides it fills completely."},
        terrain="sea_cave",
        ambient=[
            "Drips fall into the brine basin, each one ringing like a small bell.",
            "The surf booms through the boulders overhead.",
        ],
        details={"rings": "Iron mooring rings, orange with rust, are set into the walls at knee height."},
        hooks=["smuggler_cache_underwater", "flush_hiding_spot"],
    ),
    _room(
        "cl_smugglers_steps", "Smugglers' Steps",
        "A steep stair of green, weed-slick stone descends from the Fishmongers' Landing to a narrow ledge at the waterline. Generations of smugglers carried kegs and oilcloth bundles up these steps on moonless nights, and the treads are worn into shallow bowls by their boots. Iron rings for tying off rowboats are set into the wall, and a faded chalk mark, a gull with a broken wing, still shows beneath the slime. The stair is barely 2 m wide, hemmed in by the harbor wall on one side and open water on the other. The landing lies south and up, the Smugglers' Landing waits below to the north, and a low archway to the east leads into the Drowned Customs Vault.",
        {"south": "cl_fishmarket", "north": "cl_smugglers_landing", "east": "cl_customs_vault"},
        2.0, None, "tight", sound_mask="surf_roar", noise="loud", visibility="clear",
        tidal={"always_open": False, "floods_above_m": 1.6,
               "note": "The lower steps vanish under water above +1.6 m. Surf roar masks sound above +1.4 m."},
        terrain="steps",
        ambient=[
            "Water slaps against the lowest steps and drains away through the weed.",
            "A loose stone shifts underfoot and clatters down the stair.",
        ],
        details={"chalk mark": "A chalk gull with a broken wing, the old sign of the harbor smugglers."},
        hooks=["smuggler_sign_lore", "slippery_steps_hazard"],
    ),
    _room(
        "cl_smugglers_landing", "Smugglers' Landing",
        "At the foot of the steps a stone ledge juts into a sheltered pocket of water, hidden from the quays by the curve of the harbor wall. Rotting mooring posts lean at odd angles, and a half-sunken rowboat lies on its side in the shallows, its ribs furred with weed. Barrels with their lids stove in bob gently against the ledge. The ledge is about 6 m wide. The Smugglers' Steps climb south, and at low tide a strip of wet sand leads northeast toward the Whispering Tidal Causeway.",
        {"south": "cl_smugglers_steps", "northeast": "cl_causeway"},
        6.0, None, "open", sound_mask="surf_roar", noise="loud", visibility="clear",
        tidal={"always_open": False, "northeast_exit_open_below_m": 0.4,
               "note": "The ledge itself is reachable at every tide below +1.6 m. The sand strip northeast to the causeway is only walkable below +0.4 m."},
        terrain="shore",
        ambient=[
            "The half-sunken rowboat knocks softly against the ledge.",
            "Something pale drifts past beneath the water and is gone.",
        ],
        details={"rowboat": "The rowboat's name is still painted on the stern: Merry Widow. Its hull is split."},
        hooks=["drowned_smuggler_spawn", "contraband_barrels"],
    ),
    _room(
        "cl_customs_vault", "Drowned Customs Vault",
        "Behind the low archway lies an old customs vault, built to hold seized goods before the harbor masters gave it up to the sea. Water stands ankle deep across the flagstones, and the vaulted ceiling hangs low, furred with salt crystals that glitter faintly. Iron-bound chests line the walls, most of them burst open and empty, and a ledger desk has collapsed into pulp in one corner. The vault is about 7 m wide and its ceiling barely 2.4 m high. The only exit is west, back to the Smugglers' Steps.",
        {"west": "cl_smugglers_steps"},
        7.0, 2.4, "enclosed", sight_mask="darkness", noise="quiet", visibility="dark",
        tidal={"always_open": False, "floods_above_m": 1.2,
               "note": "Ankle deep below +1.2 m. Above that the vault floods waist deep, and drowned things rise with the water."},
        terrain="vault",
        ambient=[
            "Water drips from the salt-furred ceiling into the dark pool below.",
            "A chest lid shifts with a wet creak, though nothing touches it.",
        ],
        details={"chests": "The chests bear the burned brand of the old Valenholm customs house, a crown over a key."},
        hooks=["customs_ledger_quest", "drowned_smuggler_ambush"],
    ),
    _room(
        "cl_causeway", "Whispering Tidal Causeway",
        "A raised road of ancient stone runs out across the bay toward the outer reefs, built by hands older than Valenholm itself. At low tide the causeway stands clear, its paving carved with worn spirals and fish, but the sea creeps back over it twice a day and hides it completely. Sea mist hangs over the stones in pale curtains, and the wind moving through gaps in the parapet makes a low, whispering sound that sailors swear is voices. The causeway is about 3 m wide. The harbor light stands west, the Smugglers' Landing lies southwest across a sand strip, the Sea-Spray Flats spread north, and the Sunken Reef Shallows begin to the east.",
        {"west": "cl_harbor_light", "southwest": "cl_smugglers_landing", "north": "cl_spray_flats", "east": "cl_reef_shallows"},
        3.0, None, "open", sight_mask="fog", noise="moderate", visibility="fog",
        tidal={"always_open": False, "passable_below_m": 0.8, "drowns_above_m": 1.4,
               "note": "Walkable below +0.8 m. Between +0.8 m and +1.4 m waves wash over the stones and crossing is dangerous. Above +1.4 m the causeway is drowned and impassable."},
        terrain="causeway",
        ambient=[
            "The wind whispers through the parapet, rising and falling like distant speech.",
            "Mist drifts across the stones and thins, then closes again.",
            "Water gurgles in the carved spirals underfoot.",
        ],
        details={"spirals": "The carved spirals are worn almost flat, but they seem to lead the eye along the causeway toward the reefs."},
        hooks=["fog_ambush", "tide_wraith_spawn", "ancient_builders_lore"],
    ),
    _room(
        "cl_spray_flats", "Sea-Spray Flats",
        "North of the causeway the bay floor rises into a broad flat of packed sand and broken shell, strewn with tide pools that mirror the sky. Driftwood lies scattered in pale tangles, and here and there a glass bottle glints, stoppered and crusted with salt. Small holes in the sand betray burrowing sand worms, and crabs pick their way between the pools with delicate sideways steps. The flats stretch wide, more than 40 m across, open to wind and sky. The causeway lies south, the Barnacle Grottos open in the cliff to the northeast, and the Wreck of the Salt Bride lies east.",
        {"south": "cl_causeway", "northeast": "cl_barnacle_grottos", "east": "cl_wreck"},
        40.0, None, "open", noise="moderate", visibility="clear",
        tidal={"always_open": False, "exposed_below_m": 0.6,
               "note": "Fully exposed below +0.6 m. Covered by shallow water above that, and drowned above +1.8 m. Best hunting for driftwood, bottles and sand worms at low tide."},
        terrain="sand_flat",
        ambient=[
            "A sand worm's burrow puckers and closes as your shadow passes over it.",
            "Wind hisses across the flats and lifts a spray of dry sand.",
            "A crab vanishes into a tide pool with a tiny splash.",
        ],
        details={
            "driftwood": "Bleached driftwood, some pieces carved with names or crude ships.",
            "pools": "The tide pools hold anemones, tiny fish and the occasional lost coin.",
        },
        hooks=["driftwood_forage", "message_bottle_spawn", "sand_worm_burrows", "seagull_signal_event"],
    ),
    _room(
        "cl_barnacle_grottos", "Barnacle Grottos",
        "The cliff at the edge of the flats is riddled with low sea caves, their mouths crusted with barnacles so thick they look like pale scales. Inside, the grottos join into a winding hollow where the sea breathes in and out with the tide, and every surface rasps against cloth and skin. Water drips from the roof, and the boom of surf outside echoes through the caves until it is hard to tell where any sound comes from. The main grotto is about 6 m wide with a ceiling near 2.5 m. The Sea-Spray Flats lie southwest, and a barnacled passage southeast leads to the Sunken Reef Shallows.",
        {"southwest": "cl_spray_flats", "southeast": "cl_reef_shallows"},
        6.0, 2.5, "enclosed", sound_mask="surf_roar", sight_mask="darkness", noise="loud", visibility="dark",
        tidal={"always_open": False, "floods_above_m": 1.0,
               "note": "Enterable below +1.0 m. Above that the grottos flood and the barnacle lurkers wake. At surge tides the caves fill to the roof."},
        terrain="sea_cave",
        ambient=[
            "The sea breathes in through the cave mouths and sighs out again.",
            "Barnacles crackle faintly as they open to feed.",
            "Something scrapes slowly across stone in the dark.",
        ],
        details={"barnacles": "The barnacles are sharp as broken crockery. Some are as large as a fist."},
        hooks=["barnacle_lurker_ambush", "barnacle_golem_boulder", "pearl_clusters"],
    ),
    _room(
        "cl_reef_shallows", "Sunken Reef Shallows",
        "East of the causeway a reef of dark coral and jagged rock lies just beneath the surface, breaking into the air only when the tide falls. Clear water slides over gardens of weed and anemone, and bright fish dart between the stones. The ribs of old wrecks jut from the reef like the bones of drowned beasts, and the current tugs steadily at anything standing in it. At low tide the exposed reef is a maze of channels about 20 m wide. The causeway lies west, the Barnacle Grottos lie west through a passage, the wreck lies north, and a rocky path climbs east to the Lighthouse Promontory.",
        {"west": "cl_causeway", "northwest": "cl_barnacle_grottos", "north": "cl_wreck", "east": "cl_promontory"},
        20.0, None, "open", noise="moderate", visibility="clear",
        tidal={"always_open": False, "exposed_below_m": 0.2,
               "note": "Walkable only below +0.2 m. Above that the reef is under water and crossing requires swimming. Reef prowlers hunt the channels at low tide."},
        terrain="reef",
        ambient=[
            "The current tugs at your legs and swirls weed around the coral.",
            "A bright fish flashes between the rocks and vanishes.",
        ],
        details={"wreck ribs": "The ribs of old ships, black with weed, rise from the reef at odd angles."},
        hooks=["reef_prowler_hunt", "coral_forage", "sunken_chest"],
    ),
    _room(
        "cl_wreck", "Wreck of the Salt Bride",
        "The hull of a merchant brig lies canted on the reef, her timbers grey and split and her name still carved across the stern: Salt Bride. The sea has torn away her deck, leaving a hollow belly of ribs and sand where cargo once lay. Crabs nest in the hold, and gulls perch along the broken rail, watching the shore with cold yellow eyes. The wreck is about 8 m wide and open to the sky where the deck used to be. The Sea-Spray Flats lie west and the Sunken Reef Shallows lie south.",
        {"west": "cl_spray_flats", "south": "cl_reef_shallows"},
        8.0, None, "open", noise="moderate", visibility="clear",
        tidal={"always_open": False, "exposed_below_m": 0.9,
               "note": "The hold is dry below +0.9 m. Above that the sea fills it, and drowned smugglers sometimes shelter inside."},
        terrain="wreck",
        ambient=[
            "Timbers creak as the swell shifts the wreck a finger's width.",
            "Gulls on the broken rail watch you without blinking.",
        ],
        details={"stern": "The carved name Salt Bride is still legible beneath the weed."},
        hooks=["cargo_salvage", "ghost_ship_event_link", "message_bottle_spawn"],
    ),
    _room(
        "cl_promontory", "Lighthouse Promontory",
        "A headland of dark rock thrusts out into the sea at the eastern end of the reef, crowned by the tall lighthouse of Valenholm. The tower rises in bands of white and grey stone, and its lamp still burns on storm nights, tended by a keeper who is rarely seen. Wind scours the promontory bare, and the grass grows in low, tough tufts between the rocks. The headland is about 25 m across, with cliffs falling to the sea on three sides. A rocky path leads west down to the Sunken Reef Shallows, and inside the lighthouse a spiral stair climbs up to the Lantern Gallery.",
        {"west": "cl_reef_shallows", "up": "cl_lantern_gallery"},
        25.0, None, "open", noise="loud", visibility="clear",
        tidal={"always_open": False, "path_open_below_m": 0.6,
               "note": "The promontory itself is always dry. The rocky path west to the reef is only walkable below +0.6 m."},
        terrain="headland",
        ambient=[
            "Wind moans around the lighthouse tower.",
            "A gull rides the updraft off the cliff without moving its wings.",
        ],
        details={"tower": "The lighthouse tower is banded white and grey, with a narrow door of iron-studded oak."},
        hooks=["lighthouse_keeper_quest", "kraken_reach_vantage"],
    ),
    _room(
        "cl_lantern_gallery", "Lantern Gallery",
        "At the top of the lighthouse the lantern gallery circles a great oil lamp set within a cage of glass and brass. The lamp's flame burns steady and gold, and its light sweeps the bay through the night. A narrow balcony runs around the outside, and from it the whole coast of Valenholm spreads below: the quays, the breakwater, the causeway and the reefs. The gallery is round, about 6 m across. The stair leads back down to the promontory.",
        {"down": "cl_promontory"},
        6.0, 4.0, "enclosed", noise="quiet", visibility="clear",
        tidal={"always_open": True, "note": "Sheltered from the tide. The best place to read the tide and spot circling gulls over the flats."},
        terrain="tower",
        ambient=["The lamp flame hisses softly inside its glass cage."],
        details={"lamp": "The great lamp burns with a steady gold flame, its wick trimmed with care."},
        hooks=["gull_signal_vantage", "tide_reading"],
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
        "harbor_seagull", "a squabbling harbor seagull", "squabbling harbor seagull",
        ["seagull", "gull", "harbor seagull", "squabbling seagull"],
        "cl_quays", 1, 14, (1, 3), 12, "pecks",
        "A squabbling harbor seagull struts along the quay with the swagger of a creature that owns every crumb on it. Its feathers are white and slate grey, its beak hooked and yellow, and its eyes follow every hand that might hold food. It stands about 40 cm tall and will dive at anyone carrying fish.",
        loot=["gull_feather"], behavior={"flees_at_hp_pct": 30, "flies": True, "food_chain": "scavenger"},
        count=3, flags=["plague_vector"],
    ),
    _monster(
        "fishmarket_seagull", "a bold fishmarket gull", "bold fishmarket gull",
        ["gull", "seagull", "fishmarket gull", "bold gull"],
        "cl_fishmarket", 1, 16, (1, 3), 14, "dives at",
        "A bold fishmarket gull perches on the edge of a marble slab, head cocked, waiting for a fishwife to turn her back. Scars on its beak suggest it has won more of these contests than it has lost. It shrieks loudly whenever anyone comes near the catch.",
        loot=["gull_feather"], behavior={"flees_at_hp_pct": 30, "flies": True, "food_chain": "scavenger"},
        count=2, flags=["plague_vector"],
    ),
    _monster(
        "wreck_seagull", "a cold-eyed wreck gull", "cold-eyed wreck gull",
        ["gull", "seagull", "wreck gull"],
        "cl_wreck", 2, 20, (2, 4), 20, "dives at",
        "A cold-eyed wreck gull sits on the broken rail of the Salt Bride like a lookout. Larger than the harbor birds, it has a heavy hooked beak and a habit of diving at the eyes of anyone climbing into the hold.",
        loot=["gull_feather"], behavior={"flees_at_hp_pct": 25, "flies": True},
        count=2, flags=["plague_vector"],
    ),
    _monster(
        "salt_crab", "a salt crab", "salt crab",
        ["crab", "salt crab"],
        "cl_breakwater", 2, 26, (2, 5), 26, "snaps at",
        "A salt crab the size of a dinner plate wedges itself between the breakwater boulders, its shell crusted white with dried brine. Its claws are thick and blunt, made for cracking mussels and unwary toes alike. It moves sideways with surprising speed when threatened.",
        loot=["crab_meat", "crab_shell"], behavior={"hides_in_cracks": True, "food_chain": "scavenger"},
        count=2,
    ),
    _monster(
        "flats_salt_crab", "a speckled salt crab", "speckled salt crab",
        ["crab", "salt crab", "speckled crab"],
        "cl_spray_flats", 2, 24, (2, 4), 24, "pinches",
        "A speckled salt crab picks its way between the tide pools, its sandy shell mottled with grey and brown so that it almost vanishes against the flats. Only the glint of its stalked eyes gives it away.",
        loot=["crab_meat"], behavior={"camouflaged": True, "food_chain": "scavenger"},
        count=3,
    ),
    _monster(
        "sand_worm", "a burrowing sand worm", "burrowing sand worm",
        ["worm", "sand worm", "burrowing worm"],
        "cl_spray_flats", 3, 38, (3, 6), 42, "lunges at",
        "A burrowing sand worm erupts from a puckered hole in the flats, a pale, segmented body glistening with slime and ringed with tiny hooked bristles. Its mouth is a round rasp of small teeth. It is drawn to footsteps and to the smell of blood.",
        loot=["worm_gland"], behavior={"ambush": True, "burrows": True, "trigger": "footsteps"},
    ),
    _monster(
        "reef_prowler", "a sleek reef prowler", "sleek reef prowler",
        ["prowler", "reef prowler", "sleek prowler"],
        "cl_reef_shallows", 5, 72, (5, 9), 95, "rakes",
        "A sleek reef prowler slides through the channels of the reef, a long-bodied hunter with mottled green and brown skin and a ridge of spines along its back. Its forelimbs end in hooked claws, and its wide mouth is crowded with needle teeth. It hunts low tide shallows and drags prey into the deeper channels.",
        loot=["prowler_hide", "prowler_claw"], behavior={"ambush": True, "prefers_tide_below_m": 0.2},
        count=2,
    ),
    _monster(
        "reef_prowler_alpha", "a scarred reef prowler", "scarred reef prowler",
        ["prowler", "reef prowler", "scarred prowler"],
        "cl_wreck", 6, 90, (6, 11), 125, "rakes",
        "A scarred reef prowler crouches in the flooded shadow of the Salt Bride's hull, larger than its kin and marked by old harpoon wounds. Barnacles cling to its spines, and its eyes are pale and unblinking.",
        loot=["prowler_hide", "prowler_claw"], behavior={"ambush": True},
    ),
    _monster(
        "barnacle_lurker", "a barnacle lurker", "barnacle lurker",
        ["lurker", "barnacle lurker", "barnacle"],
        "cl_barnacle_grottos", 4, 64, (4, 8), 80, "clamps onto",
        "A barnacle lurker clings to the grotto wall, so crusted with shells that it looks like part of the rock until it moves. Beneath the crust is a soft, muscular body with too many gripping limbs and a beak hidden in the centre. It waits motionless for the tide to bring prey close.",
        loot=["barnacle_plate", "pearl_cluster"], behavior={"ambush": True, "disguised_as": "barnacled rock", "wakes_above_tide_m": 1.0},
        count=2,
    ),
    _monster(
        "barnacle_golem", "a barnacle-crusted boulder", "barnacle-crusted boulder",
        ["boulder", "golem", "barnacle golem", "barnacle-crusted boulder"],
        "cl_barnacle_grottos", 6, 110, (6, 10), 140, "crushes",
        "What looks like a rounded boulder resting in the grotto is in fact a barnacle golem, a slow and heavy creature armoured in layers of shell. When it rises, water pours from its seams and two blunt arms unfold from beneath its crust.",
        loot=["barnacle_plate", "pearl_cluster"], behavior={"ambush": True, "disguised_as": "boulder", "slow": True},
    ),
    _monster(
        "drowned_smuggler", "a drowned smuggler", "drowned smuggler",
        ["smuggler", "drowned smuggler", "drowned man"],
        "cl_customs_vault", 5, 78, (5, 9), 100, "clutches at",
        "A drowned smuggler stands ankle deep in the customs vault, water streaming from a coat that was once fine wool. Its skin is grey and swollen, and strands of weed hang from its hair. A rusted cutlass hangs from its belt, and its pale eyes fix on the living with a hungry patience.",
        loot=["smuggler_cutlass", "contraband_pouch"], behavior={"rises_above_tide_m": 1.2, "undead": True},
        count=2,
    ),
    _monster(
        "drowned_smuggler_landing", "a bloated drowned smuggler", "bloated drowned smuggler",
        ["smuggler", "drowned smuggler", "bloated smuggler"],
        "cl_smugglers_landing", 4, 70, (4, 8), 88, "clutches at",
        "A bloated drowned smuggler hauls itself out of the half-sunken rowboat, seawater pouring from its sleeves. A coil of rope is still looped around its waist, and it drags the rope behind it like a leash.",
        loot=["contraband_pouch"], behavior={"undead": True},
    ),
    _monster(
        "tide_wraith", "a whispering tide wraith", "whispering tide wraith",
        ["wraith", "tide wraith", "whispering wraith"],
        "cl_causeway", 7, 96, (6, 12), 160, "chills",
        "A whispering tide wraith drifts above the stones of the causeway, a shape of mist and seawater that only takes form when the fog thickens. Faces seem to form and dissolve within it, and the whispering of the parapet grows louder wherever it passes. Its touch is cold as the deep sea.",
        loot=["wraith_mist_vial"], behavior={"incorporeal": True, "hidden_in_fog": True, "appears_at": "fog or night"},
    ),
    _monster(
        "tide_wraith_reef", "a moaning tide wraith", "moaning tide wraith",
        ["wraith", "tide wraith", "moaning wraith"],
        "cl_reef_shallows", 7, 92, (6, 11), 155, "chills",
        "A moaning tide wraith rises from the channels of the reef, trailing weed and foam. Its voice is the long, low moan of wind through a wreck's rigging, and sailors who hear it at night rarely linger.",
        loot=["wraith_mist_vial"], behavior={"incorporeal": True, "appears_at": "night"},
    ),
]

LOOT = {
    "gull_feather": {"key": "a grey gull feather", "aliases": ["feather", "gull feather"], "weight": 0.01,
                     "desc": "A gull feather, white fading to slate grey at the tip. Fletchers buy them for cheap arrows."},
    "crab_meat": {"key": "a lump of salt crab meat", "aliases": ["meat", "crab meat"], "weight": 0.2,
                  "desc": "Sweet white crab meat, still smelling of brine. Cooked over a Traveler's campfire it makes a fine meal."},
    "crab_shell": {"key": "a salt-crusted crab shell", "aliases": ["shell", "crab shell"], "weight": 0.3,
                   "desc": "A hard crab shell crusted with dried salt. Crafters grind it for lime or shape it into small bucklers."},
    "worm_gland": {"key": "a glistening sand worm gland", "aliases": ["gland", "worm gland"], "weight": 0.1,
                   "desc": "A pale gland from a sand worm, slick and faintly warm. Alchemists use it in salves against barnacle cuts."},
    "prowler_hide": {"key": "a mottled prowler hide", "aliases": ["hide", "prowler hide"], "weight": 1.4,
                     "desc": "A mottled green and brown hide, tough and water resistant. Leatherworkers prize it for sea boots."},
    "prowler_claw": {"key": "a hooked prowler claw", "aliases": ["claw", "prowler claw"], "weight": 0.2,
                     "desc": "A hooked claw from a reef prowler, sharp enough to serve as a knife in a pinch."},
    "barnacle_plate": {"key": "a barnacle armour plate", "aliases": ["plate", "barnacle plate"], "weight": 0.8,
                       "desc": "A plate of fused barnacle shells, rough but remarkably hard."},
    "pearl_cluster": {"key": "a cluster of small pearls", "aliases": ["pearls", "pearl", "pearl cluster"], "weight": 0.05,
                      "desc": "A cluster of small pearls, pale pink and faintly luminous."},
    "smuggler_cutlass": {"key": "a rusted smuggler's cutlass", "aliases": ["cutlass", "smuggler cutlass", "rusted cutlass"], "weight": 1.6,
                         "desc": "A short curved cutlass, pitted with rust but still serviceable. The guard is stamped with a gull with a broken wing."},
    "contraband_pouch": {"key": "a waxed contraband pouch", "aliases": ["pouch", "contraband pouch", "contraband"], "weight": 0.4,
                         "desc": "A waxed pouch that has kept its contents dry through years in the sea. It holds foreign coins and a twist of rare spice."},
    "wraith_mist_vial": {"key": "a vial of condensed sea mist", "aliases": ["vial", "mist", "sea mist", "mist vial"], "weight": 0.1,
                         "desc": "A vial of cold mist that swirls on its own. Navigators and alchemists both pay well for it."},
    "message_bottle": {"key": "a salt-crusted message bottle", "aliases": ["bottle", "message bottle", "message"], "weight": 0.3,
                       "desc": "A glass bottle stoppered with wax and crusted with salt. A rolled scrap of paper is visible inside."},
    "driftwood_piece": {"key": "a piece of carved driftwood", "aliases": ["driftwood", "carved driftwood"], "weight": 0.6,
                        "desc": "A piece of bleached driftwood carved with a crude ship and a name worn beyond reading."},
    "customs_ledger": {"key": "a waterlogged customs ledger", "aliases": ["ledger", "customs ledger"], "weight": 0.9,
                       "desc": "A customs ledger swollen with seawater. Some pages can still be read, listing seized cargo and the names of smugglers who paid no fines."},
    "keeper_logbook": {"key": "the harbor light keeper's logbook", "aliases": ["logbook", "keeper's logbook", "log"], "weight": 0.7,
                       "desc": "The keeper's logbook, swollen with damp, listing ships, weather and tides. The last entries mention lights moving on the causeway at night."},
}

QUESTS = [
    {
        "id": "q_bottles_for_the_fishwives",
        "title": "Bottles for the Fishwives",
        "giver": "Old Maren, a fishwife at the Fishmongers' Landing",
        "start_room": "cl_fishmarket",
        "summary": "Message bottles wash up on the Sea-Spray Flats at low tide. Maren wants three of them, unopened, because one may hold word from her son lost at sea.",
        "objectives": ["Find 3 message bottles on the Sea-Spray Flats or in the Wreck of the Salt Bride", "Return them unopened to Old Maren"],
        "tide_requirement": "Flats exposed, tide below +0.6 m",
        "rewards": {"xp": 120, "gold": 15, "items": ["crab_shell"]},
        "hooks": ["message_bottle_spawn"],
    },
    {
        "id": "q_the_broken_wing_ledger",
        "title": "The Broken Wing Ledger",
        "giver": "A nervous customs clerk on the Valenholm Harbor Quays",
        "start_room": "cl_quays",
        "summary": "The clerk believes the old customs ledger, lost in the Drowned Customs Vault, names smugglers still working the harbor. Recover it before the drowned smugglers rise with the tide.",
        "objectives": ["Reach the Drowned Customs Vault", "Recover the waterlogged customs ledger", "Bring it to the customs clerk"],
        "tide_requirement": "Best below +1.2 m, before the vault floods",
        "rewards": {"xp": 220, "gold": 40, "items": ["smuggler_cutlass"]},
        "hooks": ["customs_ledger_quest", "smuggler_sign_lore"],
    },
    {
        "id": "q_lights_on_the_causeway",
        "title": "Lights on the Causeway",
        "giver": "The harbor light keeper's logbook",
        "start_room": "cl_lamp_room",
        "summary": "The keeper's last entries speak of lights moving on the causeway at night. Investigate the Whispering Tidal Causeway in fog and learn what the tide wraiths are whispering.",
        "objectives": ["Read the keeper's logbook", "Cross the causeway in fog or at night", "Survive or lay to rest a tide wraith", "Report back at the Lamp Room"],
        "tide_requirement": "Causeway passable, tide below +0.8 m",
        "rewards": {"xp": 320, "gold": 55, "items": ["wraith_mist_vial"]},
        "hooks": ["keeper_logbook_lore", "fog_ambush"],
    },
    {
        "id": "q_gulls_over_the_flats",
        "title": "Gulls over the Flats",
        "giver": "Any sailor on the quays",
        "start_room": "cl_quays",
        "summary": "When fifty seagulls circle above the Sea-Spray Flats, something large has washed ashore. Reach the flats before the crabs, dogs and sharks strip it.",
        "objectives": ["Spot the circling gulls from a vantage point", "Reach the Sea-Spray Flats", "Take part in The Beached Leviathan event"],
        "tide_requirement": "Storm and tide event",
        "rewards": {"xp": 400, "gold": 60, "items": []},
        "hooks": ["seagull_signal_event", "gull_signal_vantage"],
        "event_link": "beached_leviathan",
    },
    {
        "id": "q_pearls_in_the_grottos",
        "title": "Pearls in the Grottos",
        "giver": "A jeweller's runner at the Fishmongers' Landing",
        "start_room": "cl_fishmarket",
        "summary": "The jeweller pays for pearl clusters from the Barnacle Grottos, but the barnacle lurkers and the boulder that is not a boulder make the gathering dangerous.",
        "objectives": ["Enter the Barnacle Grottos at low tide", "Gather 2 pearl clusters", "Return to the runner"],
        "tide_requirement": "Grottos enterable, tide below +1.0 m",
        "rewards": {"xp": 260, "gold": 70, "items": []},
        "hooks": ["pearl_clusters", "barnacle_lurker_ambush"],
    },
]

EVENT_HOOKS = {
    "message_bottle_spawn": {"rooms": ["cl_spray_flats", "cl_wreck", "cl_quays"], "note": "Bottles wash up at low tide and after storms."},
    "seagull_signal_event": {"rooms": ["cl_spray_flats"], "note": "Fifty circling seagulls signal The Beached Leviathan."},
    "ghost_ship_event_link": {"rooms": ["cl_wreck", "cl_reef_shallows"], "note": "Ghost Ship Boarding can anchor near the wreck during storm tides."},
    "kraken_reach_vantage": {"rooms": ["cl_promontory"], "note": "Kraken's Reach tentacles can be spotted from the promontory."},
    "powder_keg_galleon_link": {"rooms": ["cl_spray_flats", "cl_quays"], "note": "Coins and rings from the Powder-Keg Galleon rain onto the shore."},
}

GEOMETRY_CLASSES = {
    "open": "open", "tight": "tight", "enclosed": "confined", "confined": "confined", "tunnel": "tight",
}


def rooms_by_id():
    return {r["id"]: r for r in ROOMS}


def geometry_class(room):
    """Map this area's enclosure label onto the design doc classes (open, tight, confined)."""
    return GEOMETRY_CLASSES.get(room["enclosure"], room["enclosure"])


def tide_allows(room_id, tide_m, direction=None):
    """Return True if a room (or one exit of it) is passable at the given tide height."""
    room = rooms_by_id()[room_id]
    t = room["tidal_access"]
    if direction and (direction + "_exit_open_below_m") in t:
        return tide_m < t[direction + "_exit_open_below_m"]
    for key in ("passable_below_m", "exposed_below_m", "floods_above_m", "path_open_below_m"):
        if key in t:
            return tide_m < t[key]
    return True


def validate():
    """Offline validation. Returns a list of problems (empty means clean)."""
    import os
    problems = []
    rooms = rooms_by_id()
    if len(rooms) != len(ROOMS):
        problems.append("duplicate room ids")
    if not 12 <= len(ROOMS) <= 16:
        problems.append("room count %d outside 12 to 16" % len(ROOMS))
    external = {e["illium_room"] for e in ENTRANCES}
    for r in ROOMS:
        for field in ("width_m", "ceiling_m", "enclosure", "sound_mask", "sight_mask", "tidal_access"):
            if field not in r:
                problems.append("%s missing %s" % (r["id"], field))
        if not isinstance(r["width_m"], (int, float)) or r["width_m"] <= 0:
            problems.append("%s bad width_m" % r["id"])
        if r["ceiling_m"] is not None and r["ceiling_m"] <= 0:
            problems.append("%s bad ceiling_m" % r["id"])
        if r["enclosure"] not in GEOMETRY_CLASSES:
            problems.append("%s unknown enclosure %s" % (r["id"], r["enclosure"]))
        for d, dest in r["exits"].items():
            if d not in OPPOSITE:
                problems.append("%s unknown direction %s" % (r["id"], d))
                continue
            if dest in external:
                back = [e for e in ENTRANCES if e["illium_room"] == dest and e["area_room"] == r["id"]]
                if not back or back[0]["return_direction"] != d or OPPOSITE[d] != back[0]["direction"]:
                    problems.append("%s %s -> %s external link not mirrored" % (r["id"], d, dest))
                continue
            if dest not in rooms:
                problems.append("%s %s -> unknown %s" % (r["id"], d, dest))
                continue
            if rooms[dest]["exits"].get(OPPOSITE[d]) != r["id"]:
                problems.append("%s %s -> %s not bidirectional" % (r["id"], d, dest))
    # connectivity from the quay
    seen, stack = set(), ["cl_quays"]
    while stack:
        cur = stack.pop()
        if cur in seen or cur not in rooms:
            continue
        seen.add(cur)
        stack.extend(x for x in rooms[cur]["exits"].values() if x in rooms)
    for rid in rooms:
        if rid not in seen:
            problems.append("%s unreachable from cl_quays" % rid)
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
    return problems


if __name__ == "__main__":
    issues = validate()
    print("coastlines: %d rooms, %d monsters, %d quests" % (len(ROOMS), len(MONSTERS), len(QUESTS)))
    print("OK" if not issues else "\n".join(issues))
