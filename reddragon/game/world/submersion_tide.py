"""
Three-Moon Great Submersion and the Lowest-Tide Exposed Seabed for HOLM.

HOLM is a small world with three great moons, the same moons tracked by the
live celestial clock in world/celestial.py:
  Silver Moon  (fast inner moon, 9 hour orbit)
  Crimson Moon (middle moon, 15 hour orbit, blood-tide and gravity)
  Umbral Moon  (slow outer moon, 26 hour orbit)

Every 7 days all three moons climb toward alignment and the ocean rises over
the islands like Atlantis. This module models that 7-day cycle as a pure
function of cycle_elapsed_hours (hours since the last Great Submersion, 0 to
168). Nothing here touches the database, so the integrator can call it from
commands, the newspaper forecast, or a script.

Phases of the 7-day cycle:
  POST_FLOOD_DRAIN     hours 0 to 6      water recedes, cleanup hunts and salvage
  NORMAL_TIDE          most of the week  classic high-fantasy world
  ABYSSAL_LOW_TIDE     about 2 hour windows when the Silver and Crimson Moons
                       stand opposite each other; the seabed between islands
                       dries out and the Exposed Seabed Crossing opens
  CONVERGENCE_WARNING  hours 156 to 167.75 (final 12 hours, minus the flood)
  GREAT_SUBMERSION     hours 167.75 to 168 (final 15 minutes), the reboot

Low-tide windows are computed from the Silver and Crimson Moon positions using
the periods and offsets in world/celestial.py, with the cycle start taken as
the celestial epoch. Seven windows fall in each cycle, roughly one per day,
all between the post-flood drain and the convergence warning.

All heights are in meters (m).
"""

import copy
import math

try:
    from world import celestial as _celestial
except Exception:  # pragma: no cover
    try:
        from . import celestial as _celestial
    except Exception:
        _celestial = None

HOUR = 1.0
CYCLE_HOURS = 176.0
POST_FLOOD_HOURS = 6.0
CONVERGENCE_WARNING_HOURS = 12.0
GREAT_SUBMERSION_HOURS = 0.25
LOW_TIDE_WINDOW_HOURS = 2.0

POST_FLOOD_DRAIN = "POST_FLOOD_DRAIN"
NORMAL_TIDE = "NORMAL_TIDE"
ABYSSAL_LOW_TIDE = "ABYSSAL_LOW_TIDE"
CONVERGENCE_WARNING = "CONVERGENCE_WARNING"
GREAT_SUBMERSION = "GREAT_SUBMERSION"

PHASES = (
    POST_FLOOD_DRAIN,
    NORMAL_TIDE,
    ABYSSAL_LOW_TIDE,
    CONVERGENCE_WARNING,
    GREAT_SUBMERSION,
)

# Moon names and orbits, read from the celestial clock when available.
if _celestial is not None:
    MOONS = tuple(
        {
            "key": m["key"],
            "name": m["name"],
            "period_hours": m["period"] / 3600.0,
            "offset_hours": m["offset"] / 3600.0,
        }
        for m in _celestial.MOONS
    )
else:  # pragma: no cover
    MOONS = (
        {"key": "silver", "name": "Silver Moon", "period_hours": 9.0, "offset_hours": 1.3},
        {"key": "crimson", "name": "Crimson Moon", "period_hours": 15.0, "offset_hours": 6.1},
        {"key": "umbral", "name": "Umbral Moon", "period_hours": 26.0, "offset_hours": 11.7},
    )

MOON_NAMES = tuple(m["name"] for m in MOONS)

# The low-tide pair: the Silver Moon and the Crimson Moon (blood-tide and gravity).
LOW_TIDE_PAIR = ("silver", "crimson")

# Opposition tolerance as a fraction of a full orbit. Tuned so each Silver and
# Crimson opposition lasts about 2 hours.
OPPOSITION_TOLERANCE = 0.045

# Sea level relative to the normal waterline, in meters.
SEA_LEVEL_M = {
    ABYSSAL_LOW_TIDE: -2.4,
    NORMAL_TIDE: 0.0,
    POST_FLOOD_DRAIN: 0.6,
    CONVERGENCE_WARNING: 1.8,
    GREAT_SUBMERSION: 9.0,
}

# Tide return warnings, in minutes before the seabed floods again.
WARNING_MINUTES = (30, 10, 2)

# Anyone swept off the seabed at or below this share of max HP drowns to Hell.
DROWNING_HP_FRACTION = 0.20
SWEEP_DAMAGE_FRACTION = 0.10


def _moon(key):
    for m in MOONS:
        if m["key"] == key:
            return m
    raise KeyError(key)


def _wrap_hours(cycle_elapsed_hours):
    h = float(cycle_elapsed_hours)
    if math.isnan(h) or math.isinf(h):
        raise ValueError("cycle_elapsed_hours must be a finite number")
    return h % CYCLE_HOURS


def moon_orbit_fraction(moon_key, cycle_elapsed_hours):
    """Where a moon is in its orbit, 0.0 to 1.0, at a point in the cycle."""
    m = _moon(moon_key)
    h = float(cycle_elapsed_hours)
    return ((h + m["offset_hours"]) % m["period_hours"]) / m["period_hours"]


def moon_separation(key_a, key_b, cycle_elapsed_hours):
    """Orbital separation of two moons as a fraction of an orbit, 0.0 to 0.5."""
    d = abs(moon_orbit_fraction(key_a, cycle_elapsed_hours)
            - moon_orbit_fraction(key_b, cycle_elapsed_hours)) % 1.0
    return min(d, 1.0 - d)


def moons_opposed(cycle_elapsed_hours, pair=LOW_TIDE_PAIR):
    """True when the two moons of the pair stand opposite each other."""
    sep = moon_separation(pair[0], pair[1], cycle_elapsed_hours)
    return abs(sep - 0.5) <= OPPOSITION_TOLERANCE


def _opposition_period_hours(pair=LOW_TIDE_PAIR):
    a = _moon(pair[0])["period_hours"]
    b = _moon(pair[1])["period_hours"]
    return 1.0 / abs(1.0 / a - 1.0 / b)


def low_tide_windows():
    """
    All Abyssal Low Tide windows in one cycle, as a tuple of (start, end) hours.
    Windows are clipped to the cycle and never overlap the post-flood drain,
    the convergence warning or the Great Submersion.
    """
    windows = []
    step = 1.0 / 60.0
    inside = False
    start = 0.0
    n = int(round(CYCLE_HOURS / step))
    for i in range(n + 1):
        h = i * step
        op = h < CYCLE_HOURS and moons_opposed(h)
        if op and not inside:
            start = h
            inside = True
        elif inside and not op:
            windows.append((start, h))
            inside = False
    cleaned = []
    quiet_start = POST_FLOOD_HOURS
    quiet_end = CYCLE_HOURS - CONVERGENCE_WARNING_HOURS
    for s, e in windows:
        s2 = max(s, quiet_start)
        e2 = min(e, quiet_end)
        if e2 - s2 >= 0.5:
            cleaned.append((round(s2, 4), round(e2, 4)))
    return tuple(cleaned)


_WINDOWS_CACHE = None


def _windows():
    global _WINDOWS_CACHE
    if _WINDOWS_CACHE is None:
        _WINDOWS_CACHE = low_tide_windows()
    return _WINDOWS_CACHE


def current_low_tide_window(cycle_elapsed_hours):
    """The (start, end) window containing this moment, or None."""
    h = _wrap_hours(cycle_elapsed_hours)
    for s, e in _windows():
        if s <= h < e:
            return (s, e)
    return None


def next_low_tide_window(cycle_elapsed_hours):
    """The next (start, end) window at or after this moment, wrapping to the next cycle."""
    h = _wrap_hours(cycle_elapsed_hours)
    for s, e in _windows():
        if e > h:
            return (s, e)
    s, e = _windows()[0]
    return (s + CYCLE_HOURS, e + CYCLE_HOURS)


def base_phase(cycle_elapsed_hours):
    """The cycle phase ignoring low-tide windows."""
    h = _wrap_hours(cycle_elapsed_hours)
    if h < POST_FLOOD_HOURS:
        return POST_FLOOD_DRAIN
    if h >= CYCLE_HOURS - GREAT_SUBMERSION_HOURS:
        return GREAT_SUBMERSION
    if h >= CYCLE_HOURS - CONVERGENCE_WARNING_HOURS:
        return CONVERGENCE_WARNING
    return NORMAL_TIDE


def get_phase(cycle_elapsed_hours):
    base = base_phase(cycle_elapsed_hours)
    if base == NORMAL_TIDE and current_low_tide_window(cycle_elapsed_hours):
        return ABYSSAL_LOW_TIDE
    return base


def _phase_bounds(cycle_elapsed_hours):
    h = _wrap_hours(cycle_elapsed_hours)
    phase = get_phase(h)
    if phase == POST_FLOOD_DRAIN:
        return 0.0, POST_FLOOD_HOURS
    if phase == GREAT_SUBMERSION:
        return CYCLE_HOURS - GREAT_SUBMERSION_HOURS, CYCLE_HOURS
    if phase == CONVERGENCE_WARNING:
        return CYCLE_HOURS - CONVERGENCE_WARNING_HOURS, CYCLE_HOURS - GREAT_SUBMERSION_HOURS
    if phase == ABYSSAL_LOW_TIDE:
        return current_low_tide_window(h)
    return POST_FLOOD_HOURS, CYCLE_HOURS - CONVERGENCE_WARNING_HOURS


PHASE_TEXT = {
    POST_FLOOD_DRAIN: (
        "The Great Submersion has passed and the sea is draining off the land. "
        "Beaches and lowlands lie strewn with stranded sea creatures, dead crabs, "
        "torn kelp and cargo washed up from wrecks."
    ),
    NORMAL_TIDE: (
        "The tide sits at its usual line. The islands keep their caverns, swamps, "
        "moors and peaks, and the channels between them belong to the sea."
    ),
    ABYSSAL_LOW_TIDE: (
        "The Silver Moon and the Crimson Moon stand opposite each other and pull "
        "the sea apart. The ocean floor between the islands lies bare, about 2.4 m "
        "below the normal waterline, open to anyone willing to walk it."
    ),
    CONVERGENCE_WARNING: (
        "The Silver, Crimson and Umbral Moons climb toward alignment. Surf runs "
        "higher on every shore, harbour bells ring without a hand on the rope, "
        "and old sailors tie down their boats."
    ),
    GREAT_SUBMERSION: (
        "The three moons stand aligned. The ocean rises and claims the islands, "
        "and when it drains away the world begins a new cycle."
    ),
}


def get_tide_state(cycle_elapsed_hours):
    """Full tide snapshot for a moment in the 7-day cycle."""
    h = _wrap_hours(cycle_elapsed_hours)
    phase = get_phase(h)
    start, end = _phase_bounds(h)
    window = current_low_tide_window(h) if phase == ABYSSAL_LOW_TIDE else None
    nxt = next_low_tide_window(h)
    sea = SEA_LEVEL_M[phase]
    if phase == POST_FLOOD_DRAIN:
        # Falls from the flood crest toward the normal line over 6 hours.
        sea = round(3.1 - (3.1 - 0.0) * (h / POST_FLOOD_HOURS), 2)
    elif phase == CONVERGENCE_WARNING:
        span = CONVERGENCE_WARNING_HOURS - GREAT_SUBMERSION_HOURS
        frac = (h - (CYCLE_HOURS - CONVERGENCE_WARNING_HOURS)) / span
        sea = round(0.4 + (3.1 - 0.4) * frac, 2)
    return {
        "cycle_elapsed_hours": round(h, 4),
        "cycle_hours": CYCLE_HOURS,
        "phase": phase,
        "phase_start_hour": round(start, 4),
        "phase_end_hour": round(end, 4),
        "hours_left_in_phase": round(end - h, 4),
        "hours_until_submersion": round(CYCLE_HOURS - h, 4),
        "sea_level_m": sea,
        "seabed_open": phase == ABYSSAL_LOW_TIDE,
        "low_tide_window": window,
        "next_low_tide_window": nxt,
        "moons": MOON_NAMES,
        "low_tide_pair": tuple(_moon(k)["name"] for k in LOW_TIDE_PAIR),
        "moons_opposed": moons_opposed(h),
        "description": PHASE_TEXT[phase],
    }


def is_seabed_open(cycle_elapsed_hours):
    """True only while an Abyssal Low Tide window is open."""
    return get_phase(cycle_elapsed_hours) == ABYSSAL_LOW_TIDE


# ---------------------------------------------------------------- islands
# HOLM island names with the classic names players may still use.
ISLANDS = {
    "ravenmoor": {"name": "Ravenmoor", "classic": "Blackavar", "shore": "Ravenmoor harbour steps"},
    "verdant_holm": {"name": "Verdant Holm", "classic": "Emerald", "shore": "Emerald Ferry Dock"},
    "frostmere": {"name": "Frostmere", "classic": "Everrest", "shore": "Frostmere stone quay"},
    "sunward_cape": {"name": "Sunward Cape", "classic": "Southcape", "shore": "Sunward Quay"},
    "valenholm": {"name": "Valenholm", "classic": "Gossamer", "shore": "Valenholm Harbor Quays"},
}

ISLAND_ALIASES = {
    "blackavar": "ravenmoor",
    "emerald": "verdant_holm",
    "verdant": "verdant_holm",
    "everrest": "frostmere",
    "southcape": "sunward_cape",
    "sunward": "sunward_cape",
    "valenholm_holm": "valenholm",
    "capital": "valenholm",
    "illium": "valenholm",
    "illium_holm": "valenholm",
}


def resolve_island(island_key):
    k = str(island_key or "").strip().lower().replace("-", "_").replace(" ", "_")
    if k in ISLANDS:
        return k
    if k in ISLAND_ALIASES:
        return ISLAND_ALIASES[k]
    return None


POST_FLOOD_SPAWNS = {
    "ravenmoor": [
        {"key": "stranded_reef_shark", "name": "a stranded reef shark", "kind": "creature", "level": 6,
         "note": "Thrashing in a shrinking pool below the harbour steps, still dangerous."},
        {"key": "dead_crabs", "name": "dead crabs", "kind": "salvage", "yields": ["crab shell", "crab meat"],
         "note": "Hundreds of crabs lie belly up along the black shingle."},
        {"key": "washed_lockbox", "name": "a barnacled lockbox", "kind": "loot", "yields": ["lockbox"],
         "note": "Wedged between two gravestones where the flood carried it from a wreck."},
        {"key": "salt_cult_salvage", "name": "a salt cult salvage hunt", "kind": "hunt",
         "note": "Hooded scavengers race players to the wreckage on the gothic shore."},
    ],
    "verdant_holm": [
        {"key": "stranded_sea_turtle", "name": "a stranded sea turtle", "kind": "creature", "level": 3,
         "note": "Turned on its back in the mud below the Emerald Ferry Dock. Righting it earns druid favour."},
        {"key": "driftwood_relic", "name": "a carved driftwood relic", "kind": "loot", "yields": ["driftwood relic"],
         "note": "An old jungle idol, polished by the sea, caught in mangrove roots."},
        {"key": "dead_crabs", "name": "dead crabs", "kind": "salvage", "yields": ["crab shell"],
         "note": "Blue shelled crabs scattered across the landing sands."},
        {"key": "kobold_salvage", "name": "kobold beach scavengers", "kind": "hunt", "level": 4,
         "note": "Emerald kobolds drag nets of salvage toward the jungle."},
    ],
    "frostmere": [
        {"key": "stranded_narwhal", "name": "a stranded narwhal", "kind": "creature", "level": 8,
         "note": "Beached on the frozen shingle, its horn worth a fine price to carvers."},
        {"key": "washed_lockbox", "name": "an ice crusted lockbox", "kind": "loot", "yields": ["lockbox"],
         "note": "Frozen into the ice beside the quay, left by the retreating flood."},
        {"key": "driftwood_relic", "name": "a frost rimed driftwood relic", "kind": "loot",
         "yields": ["driftwood relic"], "note": "A ship's figurehead of a crowned giant, half buried in snow."},
        {"key": "seal_rookery_cleanup", "name": "seal rookery cleanup", "kind": "hunt",
         "note": "Wolves come down to the rookery to feed on the stranded catch."},
    ],
    "sunward_cape": [
        {"key": "stranded_octopus", "name": "a stranded octopus", "kind": "creature", "level": 5,
         "note": "Sprawled across the Sunward Quay, grabbing at anyone who steps close."},
        {"key": "dead_crabs", "name": "dead crabs", "kind": "salvage", "yields": ["crab shell", "crab meat"],
         "note": "Red crabs piled against the hotel seawall."},
        {"key": "washed_lockbox", "name": "a brass bound lockbox", "kind": "loot", "yields": ["lockbox"],
         "note": "Washed up beside the Smiles Hotel steps, stamped with a merchant seal."},
        {"key": "smuggler_salvage", "name": "smuggler salvage race", "kind": "hunt", "level": 7,
         "note": "Twin island smugglers comb the cape for cargo lost to the flood."},
    ],
    "valenholm": [
        {"key": "stranded_dolphin", "name": "a stranded dolphin", "kind": "creature", "level": 2,
         "note": "Caught in a harbour pool by the quays. Harbour folk ask for help returning it to the sea."},
        {"key": "dead_crabs", "name": "dead crabs", "kind": "salvage", "yields": ["crab shell"],
         "note": "Crabs and starfish litter the harbour stairs."},
        {"key": "washed_lockbox", "name": "a harbour lockbox", "kind": "loot", "yields": ["lockbox"],
         "note": "A merchant strongbox from a sunken cog, resting against the harbour wall."},
        {"key": "driftwood_relic", "name": "a driftwood relic", "kind": "loot", "yields": ["driftwood relic"],
         "note": "A carved saint from a drowned chapel, washed onto the quay."},
        {"key": "harbour_cleanup", "name": "harbour cleanup hunt", "kind": "hunt", "level": 3,
         "note": "The Watch pays coin for every cart of flood debris cleared from the streets."},
    ],
}


def get_post_flood_spawns(island_key):
    """Post-flood cleanup encounters and loot for an island (fresh copies)."""
    key = resolve_island(island_key)
    if key is None:
        return []
    island = ISLANDS[key]
    out = []
    for spawn in POST_FLOOD_SPAWNS.get(key, []):
        rec = copy.deepcopy(spawn)
        rec["island"] = key
        rec["island_name"] = island["name"]
        rec["phase"] = POST_FLOOD_DRAIN
        out.append(rec)
    return out


# ---------------------------------------------------------------- seabed
def _room(key, name, desc, exits, features, shore=None, moon_crystal_zone=False, depth_m=-2.4):
    return {
        "key": key,
        "name": name,
        "desc": desc,
        "exits": exits,
        "features": features,
        "shore_link": shore,
        "moon_crystal_zone": moon_crystal_zone,
        "seabed_depth_m": depth_m,
    }


_SEABED = [
    _room(
        "sb_ravenmoor_steps", "Below the Ravenmoor Harbour Steps",
        "The harbour steps of Ravenmoor end on wet black rock. Beyond them the drained seabed "
        "stretches south and west, ridged with sand and scattered with shells.",
        {"up": "shore:ravenmoor", "south": "sb_black_sand_flats", "west": "sb_drowned_bell_tower"},
        ["tide pools", "shells"], shore="ravenmoor", moon_crystal_zone=True, depth_m=-1.6,
    ),
    _room(
        "sb_black_sand_flats", "Black Sand Flats",
        "Broad flats of dark sand run between Ravenmoor and the open seabed. Shallow tide pools "
        "glint here, and pale Moon Crystals crust their rims.",
        {"north": "sb_ravenmoor_steps", "south": "sb_kelp_forest", "east": "sb_sunken_cog"},
        ["tide pools", "moon crystals", "shallow flats"], moon_crystal_zone=True, depth_m=-2.0,
    ),
    _room(
        "sb_drowned_bell_tower", "The Drowned Bell Tower",
        "A chapel bell tower leans out of the mud, its bronze bell green with age. When the tide "
        "turns, the bell is said to toll on its own.",
        {"east": "sb_ravenmoor_steps", "south": "sb_kelp_forest"},
        ["low tide event", "bell"], depth_m=-2.2,
    ),
    _room(
        "sb_sunken_cog", "The Sunken Cog",
        "A merchant cog lies on its side, ribs open to the sky. Crabs pick through the hold, and "
        "a locked sea chest sits wedged under a fallen mast.",
        {"west": "sb_black_sand_flats", "south": "sb_eel_garden"},
        ["sunken loot cache", "sea chest"], depth_m=-2.4,
    ),
    _room(
        "sb_kelp_forest", "Kelp Forest Floor",
        "Tall kelp lies flattened across the seabed in long wet ribbons. Something large moves "
        "under the weed, and the smell of salt and rot hangs heavy.",
        {"north": "sb_black_sand_flats", "northup": "sb_drowned_bell_tower",
         "east": "sb_eel_garden", "south": "sb_central_trench"},
        ["kelp beds", "seafloor monster"], depth_m=-2.4,
    ),
    _room(
        "sb_eel_garden", "Eel Garden",
        "Garden eels sway from holes in the sand, and moray eels watch from broken amphorae. "
        "Pearl oysters cluster on a low reef to the east.",
        {"north": "sb_sunken_cog", "west": "sb_kelp_forest", "east": "sb_pearl_reef",
         "south": "sb_central_trench"},
        ["seafloor monster", "pearl oysters"], depth_m=-2.3,
    ),
    _room(
        "sb_pearl_reef", "Pearl Reef",
        "A reef of pale coral rises from the flats. Oyster shells lie open where gulls have "
        "dropped them, and a few still hold brine pearls.",
        {"west": "sb_eel_garden", "south": "sb_verdant_landing"},
        ["brine pearls", "shells"], depth_m=-2.1,
    ),
    _room(
        "sb_central_trench", "The Central Trench",
        "A shallow trench crosses the middle of the drained sea, the meeting point of the old "
        "channels. Four ways lead off toward the islands, and the mud keeps the prints of "
        "whatever walked here before.",
        {"north": "sb_kelp_forest", "northeast": "sb_eel_garden", "west": "sb_frostmere_shelf",
         "east": "sb_verdant_landing", "south": "sb_anchor_graveyard"},
        ["low tide event", "crossroads"], depth_m=-2.4,
    ),
    _room(
        "sb_frostmere_shelf", "Frostmere Ice Shelf Foot",
        "Cold meltwater trickles from the ice shelf below Frostmere. Frozen fish lie in the mud, "
        "and the stone quay of the northern harbour stands above.",
        {"east": "sb_central_trench", "up": "shore:frostmere", "south": "sb_giant_clam_beds"},
        ["tide pools", "frozen fish"], shore="frostmere", depth_m=-1.8,
    ),
    _room(
        "sb_giant_clam_beds", "Giant Clam Beds",
        "Giant clams sit half buried in the sand, some wider than a cart wheel. Their shells "
        "snap shut on anything careless, and a few guard old treasure.",
        {"north": "sb_frostmere_shelf", "east": "sb_anchor_graveyard"},
        ["seafloor monster", "sunken loot cache"], depth_m=-2.4,
    ),
    _room(
        "sb_verdant_landing", "Below the Emerald Ferry Dock",
        "The pilings of the Emerald Ferry Dock rise from green mud. Warm tide pools gather "
        "between the posts, bright with Moon Crystals.",
        {"north": "sb_pearl_reef", "west": "sb_central_trench", "up": "shore:verdant_holm",
         "south": "sb_coral_maze"},
        ["tide pools", "moon crystals", "shallow flats"], shore="verdant_holm",
        moon_crystal_zone=True, depth_m=-1.7,
    ),
    _room(
        "sb_coral_maze", "Coral Maze",
        "Walls of coral twist into a maze. Parrotfish flop in trapped pools, and a drowned "
        "statue points south toward Sunward Cape.",
        {"north": "sb_verdant_landing", "west": "sb_anchor_graveyard", "south": "sb_sunward_sandbar"},
        ["kelp beds", "shells"], depth_m=-2.2,
    ),
    _room(
        "sb_anchor_graveyard", "Anchor Graveyard",
        "Rusted anchors of every size lie half sunk in the mud, lost by ships over centuries. "
        "Chains run between them, and a barnacled strongbox hangs from one.",
        {"north": "sb_central_trench", "west": "sb_giant_clam_beds", "east": "sb_coral_maze",
         "south": "sb_sunward_sandbar"},
        ["sunken loot cache", "anchors"], depth_m=-2.4,
    ),
    _room(
        "sb_sunward_sandbar", "Sunward Sandbar",
        "A long sandbar climbs toward the Sunward Quay. Shallow flats spread on either side, "
        "warm and bright, with tide pools along the upper edge.",
        {"north": "sb_coral_maze", "northwest": "sb_anchor_graveyard", "up": "shore:sunward_cape"},
        ["shallow flats", "tide pools", "moon crystals"], shore="sunward_cape",
        moon_crystal_zone=True, depth_m=-1.5,
    ),
]

SEABED_MONSTERS = {
    "sb_kelp_forest": [{"name": "kelp lurker", "level": 12}],
    "sb_eel_garden": [{"name": "giant moray eel", "level": 10}],
    "sb_giant_clam_beds": [{"name": "giant clam", "level": 9}],
    "sb_anchor_graveyard": [{"name": "drowned deckhand", "level": 14}],
    "sb_drowned_bell_tower": [{"name": "bell wight", "level": 16}],
}

LOW_TIDE_EVENTS = (
    {"key": "bell_toll", "room": "sb_drowned_bell_tower",
     "text": "The drowned bell tolls once, and a hidden door in the tower grinds open."},
    {"key": "clam_pearl", "room": "sb_giant_clam_beds",
     "text": "A giant clam yawns wide, showing a brine pearl the size of a plum."},
    {"key": "trench_procession", "room": "sb_central_trench",
     "text": "A line of crabs marches across the trench, carrying scraps of gold toward the reef."},
)


def get_seabed_rooms():
    """The Exposed Seabed Crossing graph as {room_key: room_dict} (fresh copies)."""
    rooms = {}
    for r in _SEABED:
        rec = copy.deepcopy(r)
        rec["monsters"] = copy.deepcopy(SEABED_MONSTERS.get(r["key"], []))
        rooms[r["key"]] = rec
    return rooms


def seabed_shore_rooms():
    """{island_key: seabed room key} for each shore that leads onto the seabed."""
    return {r["shore_link"]: r["key"] for r in _SEABED if r["shore_link"]}


def moon_crystal_zone_rooms():
    """Seabed rooms that are level-capped Moon Crystal newbie zones."""
    return tuple(r["key"] for r in _SEABED if r["moon_crystal_zone"])


# ---------------------------------------------------------------- warnings
def _fmt_duration(hours):
    minutes = int(round(hours * 60))
    if minutes < 60:
        return "%d min" % minutes
    h, m = divmod(minutes, 60)
    if h >= 24:
        d, h = divmod(h, 24)
        return "%d d %d h %d min" % (d, h, m)
    return "%d h %d min" % (h, m)


def check_tide_warning(cycle_elapsed_hours):
    """
    Tide Return Warning System. While the seabed is open, returns the active
    warning level (30, 10 or 2 minutes) once the window is that close to ending.
    """
    h = _wrap_hours(cycle_elapsed_hours)
    window = current_low_tide_window(h) if is_seabed_open(h) else None
    result = {
        "seabed_open": window is not None,
        "warning_level": None,
        "minutes_until_return": None,
        "message": "",
    }
    if window is None:
        if get_phase(h) == POST_FLOOD_DRAIN:
            result["message"] = "The flood is draining. The seabed stays closed until the next Abyssal Low Tide."
        elif get_phase(h) in (CONVERGENCE_WARNING, GREAT_SUBMERSION):
            result["message"] = "The sea is rising toward the Great Submersion. No low tide will open the seabed now."
        else:
            nxt = next_low_tide_window(h)
            result["message"] = "The seabed is under water. Next Abyssal Low Tide in %s." % _fmt_duration(nxt[0] - h)
        return result
    minutes = (window[1] - h) * 60.0
    result["minutes_until_return"] = round(minutes, 2)
    level = None
    for w in WARNING_MINUTES:
        if minutes <= w:
            level = w
    result["warning_level"] = level
    if level == 2:
        result["message"] = ("The tide is coming back! The sea will flood the seabed in about 2 minutes. "
                             "Run for the nearest shore now!")
    elif level == 10:
        result["message"] = ("Water is creeping into the channels. The tide returns in about %d minutes. "
                             "Head for shore." % int(math.ceil(minutes)))
    elif level == 30:
        result["message"] = ("The drowned bell tower tolls. The tide returns in about %d minutes."
                             % int(math.ceil(minutes)))
    else:
        result["message"] = "The seabed lies open. The tide returns in %s." % _fmt_duration(minutes / 60.0)
    return result


def resolve_tide_return(current_hp, max_hp, shore_key=None):
    """
    Outcome for someone still on the seabed when the tide rushes back.
    Healthy characters are swept ashore with minor damage. Characters at or
    below 20% of max HP drown and wake in Hell.
    """
    max_hp = max(1, int(max_hp))
    current_hp = int(current_hp)
    shore = resolve_island(shore_key) if shore_key else None
    if current_hp <= max_hp * DROWNING_HP_FRACTION:
        return {
            "outcome": "drowned",
            "destination": "hell",
            "damage": current_hp,
            "hp_after": 0,
            "message": "The tide crashes over the seabed and drags you under. Darkness takes you, and you wake in Hell.",
        }
    damage = max(1, int(round(max_hp * SWEEP_DAMAGE_FRACTION)))
    damage = min(damage, current_hp - 1)
    shore_name = ISLANDS[shore]["shore"] if shore else "the nearest shore"
    return {
        "outcome": "swept_ashore",
        "destination": shore or "nearest_shore",
        "damage": damage,
        "hp_after": current_hp - damage,
        "message": "The returning tide lifts you off your feet and throws you onto %s, battered but alive." % shore_name,
    }


# ---------------------------------------------------------------- forecast
def format_tide_forecast(cycle_elapsed_hours):
    """Newspaper tide forecast (plain text lines)."""
    st = get_tide_state(cycle_elapsed_hours)
    h = st["cycle_elapsed_hours"]
    lines = ["LUNAR TIDE FORECAST"]
    label = st["phase"].replace("_", " ").title()
    lines.append("Now: %s, sea level %+.1f m." % (label, st["sea_level_m"]))
    lines.append(st["description"])
    if st["seabed_open"]:
        w = check_tide_warning(h)
        lines.append("The Exposed Seabed Crossing is open. Tide returns in %s."
                     % _fmt_duration(w["minutes_until_return"] / 60.0))
    elif st["phase"] in (NORMAL_TIDE, POST_FLOOD_DRAIN):
        s, e = st["next_low_tide_window"]
        if s < CYCLE_HOURS - CONVERGENCE_WARNING_HOURS:
            lines.append("Next Abyssal Low Tide in %s, lasting %s. The Silver Moon and the Crimson Moon will stand opposed."
                         % (_fmt_duration(s - h), _fmt_duration(e - s)))
    if st["phase"] not in (GREAT_SUBMERSION,):
        lines.append("Great Submersion in %s, when the Silver, Crimson and Umbral Moons align."
                     % _fmt_duration(st["hours_until_submersion"]))
    if st["phase"] == NORMAL_TIDE and st["hours_until_submersion"] <= 36:
        lines.append("Convergence warning begins in %s."
                     % _fmt_duration(st["hours_until_submersion"] - CONVERGENCE_WARNING_HOURS))
    return "\n".join(lines)
