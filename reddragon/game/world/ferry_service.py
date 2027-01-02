"""
HOLM island ferry service (Sebastian, 31 Dec 2026).

Scheduled ferries between the islands, built on Evennia's own pieces:
  - every ferry is a room (the deck) of type FerryDeck
  - one DefaultScript (FerryServiceScript) ticks the whole network
  - boarding gangways are exits of type FerryBoardExit

Timetable (wall clock, so it survives reloads):
  - a ferry leaves each end of its route every 60 seconds
  - a crossing takes 60 seconds
  - each ferry waits 30 seconds at a dock, so players can board
  - three ferries per route, 60 seconds apart, give that rhythm

The old instant "ferry <island>" exits stay in the world but now act as
gangways: walking them boards the ferry that is docked there, or tells
you when the next one leaves.

No fare. Gold is the only currency and no ferry fare existed in gold.

Zero em dashes or en dashes.
"""

from __future__ import annotations

import time

from evennia.objects.objects import DefaultExit, DefaultRoom
from evennia.scripts.scripts import DefaultScript

DOCK_WAIT = 30
CROSSING = 60
DEPART_EVERY = 60
CYCLE = 2 * (DOCK_WAIT + CROSSING)  # 180
VESSELS = CYCLE // DEPART_EVERY  # 3
TICK = 5

FERRY_TAG = "holm_ferry"
FERRY_CAT = "ferry_service"

# ----------------------------------------------------------------------
# Docks
# ----------------------------------------------------------------------
# Main island (Aethelgard, city of Valenholm) docks are named after the
# destination, like "Misty Docks" on the Islands of Myth Gossamer map.
# "anchor" is the existing room the new dock hangs off, "dir" the exit
# direction from that anchor, "back" the way back.

MAIN_DOCKS = {
    "misty": {
        "name": "Misty Docks",
        "anchor": ("room_id", "cl_quays"),
        "dir": "northwest", "back": "southeast",
        "bearing": "northwest",
        "placement": "sourced: Mists Ferry sits on the northwest coast of Gossamer on the IoM map",
        "desc": (
            "A grey timber pier runs northwest from the harbour quays, "
            "hung with lanterns that burn even at noon. The ferries to "
            "Misty Islands tie up here, and the pilots wear oilskins "
            "against a mist that seems to follow their boats home."
        ),
    },
    "ravenmoor": {
        "name": "Ravenmoor Docks",
        "anchor": ("room_id", "cl_quays"),
        "dir": "northeast", "back": "southwest",
        "bearing": "north",
        "placement": "sourced: Blackavar Ferry sits on the north coast of Gossamer",
        "desc": (
            "Black timber piles rise from the water northeast of the "
            "quays, each capped with an iron raven. The Ravenmoor "
            "ferries moor here, and the birds on the posts watch the "
            "passengers as if counting them."
        ),
    },
    "verdant": {
        "name": "Verdant Docks",
        "anchor": ("key", "Herring Landing"),
        "dir": "east", "back": "west",
        "bearing": "north",
        "placement": "sourced: Emerald Ferry sits on the north coast of Gossamer, east of Blackavar Ferry",
        "desc": (
            "East of the fish stalls, a pier of pale wood is overgrown "
            "with flowering creepers carried over on the Verdant Holm "
            "ferries. The air smells of sap and salt together."
        ),
    },
    "frostmere": {
        "name": "Frostmere Docks",
        "anchor": ("key", "Salt-Crusted Breakwater"),
        "dir": "west", "back": "east",
        "bearing": "northeast",
        "placement": "sourced: Everrest Ferry sits on the northeast coast of Gossamer",
        "desc": (
            "A stone jetty west of the breakwater, cold even in summer. "
            "Frostmere ferries tie up here with icicles still on their "
            "rigging, and the bollards are furred with rime."
        ),
    },
    "sunward": {
        "name": "Sunward Docks",
        "anchor": ("key", "Wolfpine Road"),
        "dir": "west", "back": "east",
        "bearing": "south",
        "placement": "sourced: Southcape Ferry sits on the south coast of Gossamer",
        "desc": (
            "South of the city gate the road meets a sunny cove, where "
            "a whitewashed pier serves the Sunward Cape ferries. Nets "
            "dry on the rail and the water is a clear, lazy blue."
        ),
    },
    "gnosis": {
        "name": "Gnosis Docks",
        "anchor": ("room_id", "cl_quays"),
        "dir": "southwest", "back": "northeast",
        "bearing": "west",
        "placement": "guess: Gnosis is not on the IoM map",
        "desc": (
            "A small, tidy pier southwest of the quays, built for the "
            "short hop to Gnosis. New adventurers arrive here blinking "
            "at the city, usually still holding a starter sword."
        ),
    },
    "ironcoast": {
        "name": "Ironcoast Docks",
        "anchor": ("room_id", "cl_quays"),
        "dir": "southeast", "back": "northwest",
        "bearing": "southeast",
        "placement": "guess: Ironcoast Isle is not on the IoM map",
        "desc": (
            "An iron plated pier southeast of the quays, stained orange "
            "with rust. Ironcoast ferries unload ore here, and the "
            "planks ring underfoot like a struck bell."
        ),
    },
    "ashenreach": {
        "name": "Ashenreach Docks",
        "anchor": ("key", "Wolfpine Road"),
        "dir": "east", "back": "west",
        "bearing": "south",
        "placement": "guess: Ashenreach is not on the IoM map",
        "desc": (
            "A basalt pier east of the south road, dusted with grey ash "
            "blown in from far out at sea. The Ashenreach ferries "
            "smell faintly of smoke long before they arrive."
        ),
    },
}

# Existing island landing rooms, found by room key.

# Short names used in gangway exits ("ferry to ...") and schedules.
SHORT_NAMES = {
    "main:gnosis": "Gnosis Docks",
    "main:misty": "Misty Docks",
    "main:ravenmoor": "Ravenmoor Docks",
    "main:verdant": "Verdant Docks",
    "main:frostmere": "Frostmere Docks",
    "main:sunward": "Sunward Docks",
    "main:ironcoast": "Ironcoast Docks",
    "main:ashenreach": "Ashenreach Docks",
    "gnosis_pier": "Gnosis",
    "misty_dock": "Misty Islands",
    "ravenmoor_wharf": "Ravenmoor",
    "verdant_landing": "Verdant Holm",
    "frostmere_anchorage": "Frostmere",
    "sunward_quay": "Sunward Cape",
    "north_twin_dock": "North Twin Holm",
    "south_twin_dock": "South Twin Holm",
    "ironcoast_pier": "Ironcoast",
    "ashenreach_quay": "Ashenreach",
    "stormveil_mooring": "Stormveil",
    "obsidian_wharf": "Obsidian",
    "wyrmspire_anchorage": "Wyrmspire",
}


def short_name(dock_id):
    return SHORT_NAMES.get(dock_id) or dock_name(dock_id)
ISLAND_DOCKS = {
    "gnosis_pier": "Gnosis Timber Pier",
    "misty_dock": "Misty Islands Dock and Trading Quay",
    "ravenmoor_wharf": "Ravenmoor Wharf",
    "verdant_landing": "Vine-Draped Landing",
    "frostmere_anchorage": "Ice-Locked Anchorage",
    "sunward_quay": "Sunward Quay",
    "north_twin_dock": "North Holm Dock",
    "south_twin_dock": "South Holm Dock",
    "ironcoast_pier": "Ironcoast Iron-Spiked Pier",
    "ashenreach_quay": "Ashenreach Basalt Quay",
    "stormveil_mooring": "Stormveil Reef Mooring",
    "obsidian_wharf": "Obsidian Glass Wharf",
    "wyrmspire_anchorage": "Wyrmspire Chain Anchorage",
}

# route id: (end A dock, end B dock, vessel name, difficulty note)
# End A is the main island side where there is one.
ROUTES = {
    # hub routes from the main island
    "gnosis": ("main:gnosis", "gnosis_pier", "the Gosling"),
    "misty": ("main:misty", "misty_dock", "the Mistwalker"),
    "ravenmoor": ("main:ravenmoor", "ravenmoor_wharf", "the Black Cormorant"),
    "verdant": ("main:verdant", "verdant_landing", "the Green Heron"),
    "frostmere": ("main:frostmere", "frostmere_anchorage", "the Icebreaker Tern"),
    "sunward": ("main:sunward", "sunward_quay", "the Sunward Lark"),
    "ironcoast": ("main:ironcoast", "ironcoast_pier", "the Rusty Nail"),
    "ashenreach": ("main:ashenreach", "ashenreach_quay", "the Cinder Ketch"),
    # chains between outer islands, further out means harder
    "ironcoast_ashenreach": ("ironcoast_pier", "ashenreach_quay", "the Chain Barge"),
    "ashenreach_stormveil": ("ashenreach_quay", "stormveil_mooring", "the Storm Lantern"),
    "stormveil_obsidian": ("stormveil_mooring", "obsidian_wharf", "the Glass Otter"),
    "obsidian_wyrmspire": ("obsidian_wharf", "wyrmspire_anchorage", "the Wyrm Tide"),
    "sunward_north_twin": ("sunward_quay", "north_twin_dock", "the Twin Lantern"),
    "north_south_twin": ("north_twin_dock", "south_twin_dock", "the Tide Bridge Barge"),
}

# Old instant ferry exits: (location room key, exit key) -> (dock the exit stands at, route)
LEGACY_EXITS = {
    ("Valenholm Harbor Quays", "ferry gnosis"): ("main:gnosis", "gnosis"),
    ("Valenholm Harbor Quays", "ferry misty"): ("main:misty", "misty"),
    ("Valenholm Harbor Quays", "ferry"): ("main:ravenmoor", "ravenmoor"),
    ("Valenholm Harbor Quays", "ferry ironcoast"): ("main:ironcoast", "ironcoast"),
    ("Valenholm Harbor Quays", "ferry ashenreach"): ("main:ashenreach", "ashenreach"),
    ("Gnosis Timber Pier", "ferry valenholm"): ("gnosis_pier", "gnosis"),
    ("Mists Waystone Clearing", "ferry valenholm"): ("misty_dock", "misty"),
    ("Misty Islands Dock and Trading Quay", "ferry valenholm"): ("misty_dock", "misty"),
    ("Ravenmoor Wharf", "ferry valenholm"): ("ravenmoor_wharf", "ravenmoor"),
    ("Ice-Locked Anchorage", "ferry valenholm"): ("frostmere_anchorage", "frostmere"),
    ("Ironcoast Iron-Spiked Pier", "ferry valenholm"): ("ironcoast_pier", "ironcoast"),
    ("Ironcoast Iron-Spiked Pier", "ferry ashenreach"): ("ironcoast_pier", "ironcoast_ashenreach"),
    ("Ashenreach Basalt Quay", "ferry valenholm"): ("ashenreach_quay", "ashenreach"),
    ("Ashenreach Basalt Quay", "ferry ironcoast"): ("ashenreach_quay", "ironcoast_ashenreach"),
    ("Ashenreach Basalt Quay", "ferry stormveil"): ("ashenreach_quay", "ashenreach_stormveil"),
    ("Stormveil Reef Mooring", "ferry ashenreach"): ("stormveil_mooring", "ashenreach_stormveil"),
    ("Stormveil Reef Mooring", "ferry obsidian"): ("stormveil_mooring", "stormveil_obsidian"),
    ("Obsidian Glass Wharf", "ferry stormveil"): ("obsidian_wharf", "stormveil_obsidian"),
    ("Obsidian Glass Wharf", "ferry wyrmspire"): ("obsidian_wharf", "obsidian_wyrmspire"),
    ("Wyrmspire Chain Anchorage", "ferry obsidian"): ("wyrmspire_anchorage", "obsidian_wyrmspire"),
}

CROSSING_LINES = [
    "The ferry ploughs on. Sea is calm.",
    "A gull lands, judges you, and leaves.",
    "The pilot hums and forgets the words.",
    "Spray flies over the bow. Nobody.",
    "Something large rolls under the hull.",
    "The far shore refuses to look closer.",
    "A rope creaks. The pilot shrugs.",
    "The wake unrolls like a grey carpet.",
    "Two gulls argue over a lost fish.",
    "The deck tilts, thinks better of it.",
    "The pilot checks the sky twice.",
    "Salt dries on the rail in small maps.",
    "A bell buoy clanks off to the side.",
    "The sail snaps once, sounding bored.",
    "You count waves. The waves ignore you.",
    "The pilot spits overboard, dead on.",
    "Clouds drift by, uninterested in you.",
    "The hull groans like an old sailor.",
    "Halfway now, or so the pilot claims.",
    "A fish jumps, sees you, dives back.",
    "The wind changes its mind. Still damp.",
    "Someone's hat tries to leave. No.",
]


def _now():
    return time.time()


# ----------------------------------------------------------------------
# Timetable maths (pure, easy to test)
# ----------------------------------------------------------------------

def vessel_phase(route_index, vessel, now, epoch):
    """Return (phase, seconds_left) for one ferry.

    phase is one of "dock_a", "cross_ab", "dock_b", "cross_ba".
    """
    offset = vessel * DEPART_EVERY + route_index * 7
    t = (now - epoch - offset) % CYCLE
    bounds = (
        ("dock_a", DOCK_WAIT),
        ("cross_ab", CROSSING),
        ("dock_b", DOCK_WAIT),
        ("cross_ba", CROSSING),
    )
    for phase, length in bounds:
        if t < length:
            return phase, length - t
        t -= length
    return "dock_a", DOCK_WAIT


def docked_end(phase):
    if isinstance(phase, tuple):
        phase = phase[0]
    if phase == "dock_a":
        return "a"
    if phase == "dock_b":
        return "b"
    return None


def seconds_to_next_departure(route_index, end, now, epoch):
    """Seconds until the next ferry leaves this end of the route."""
    best = None
    for v in range(VESSELS):
        phase, left = vessel_phase(route_index, v, now, epoch)
        if docked_end(phase) == end:
            wait = left
        else:
            # walk forward to the next dock_x phase at this end
            wait = left
            order = ["dock_a", "cross_ab", "dock_b", "cross_ba"]
            lengths = {"dock_a": DOCK_WAIT, "cross_ab": CROSSING, "dock_b": DOCK_WAIT, "cross_ba": CROSSING}
            i = order.index(phase)
            while True:
                i = (i + 1) % 4
                wait += lengths[order[i]]
                if docked_end(order[i]) == end:
                    break
        if best is None or wait < best:
            best = wait
    return int(best or 0)


def route_index(route_id):
    return list(ROUTES).index(route_id)


def route_ends(route_id):
    a, b, _vessel = ROUTES[route_id]
    return a, b


def other_end(route_id, dock_id):
    a, b = route_ends(route_id)
    return b if dock_id == a else a


def end_letter(route_id, dock_id):
    a, _b = route_ends(route_id)
    return "a" if dock_id == a else "b"


def routes_at(dock_id):
    out = []
    for rid, (a, b, _v) in ROUTES.items():
        if dock_id in (a, b):
            out.append(rid)
    return out


# ----------------------------------------------------------------------
# Lookup helpers
# ----------------------------------------------------------------------

def _rooms():
    from evennia.objects.models import ObjectDB

    return ObjectDB.objects.filter(db_typeclass_path__icontains="Room")


def find_room_by_key(key):
    return _rooms().filter(db_key__iexact=key).first()


def find_room_by_room_id(room_id):
    hits = _rooms().filter(
        db_attributes__db_key="room_id", db_attributes__db_value=room_id
    )
    if hits.exists():
        return hits.first()
    from evennia.objects.models import ObjectDB

    tagged = ObjectDB.objects.filter(db_tags__db_key__iexact=room_id)
    for obj in tagged:
        if "room" in (obj.db_typeclass_path or "").lower():
            return obj
    return None


def get_epoch():
    from evennia.scripts.models import ScriptDB

    script = ScriptDB.objects.filter(db_key="holm_ferry_service").first()
    if script is not None and script.db.epoch:
        return float(script.db.epoch)
    return 0.0


def dock_room(dock_id):
    """Return the live room for a dock id."""
    from evennia.objects.models import ObjectDB

    hits = ObjectDB.objects.filter(db_tags__db_key=dock_id, db_tags__db_category=FERRY_CAT)
    for obj in hits:
        if "room" in (obj.db_typeclass_path or "").lower() or obj.location is None:
            return obj
    return None


def dock_name(dock_id):
    room = dock_room(dock_id)
    if room is not None:
        return room.key
    if dock_id.startswith("main:"):
        return MAIN_DOCKS[dock_id.split(":", 1)[1]]["name"]
    return ISLAND_DOCKS.get(dock_id, dock_id)


def decks_for(route_id):
    from evennia.objects.models import ObjectDB

    hits = ObjectDB.objects.filter(
        db_tags__db_key="deck:" + route_id, db_tags__db_category=FERRY_CAT
    )
    return sorted(hits, key=lambda o: int(o.db.ferry_vessel or 0))


def dock_of_room(room):
    """Dock id if this room is a ferry dock, else None."""
    if room is None:
        return None
    try:
        for tag in room.tags.get(category=FERRY_CAT, return_list=True) or []:
            if not tag.startswith("deck:") and tag != FERRY_TAG:
                return tag
    except Exception:
        pass
    return None


def is_deck(room):
    if room is None:
        return False
    try:
        return bool(room.tags.has(FERRY_TAG, category=FERRY_CAT)) and bool(room.db.ferry_route)
    except Exception:
        return False


# ----------------------------------------------------------------------
# Typeclasses
# ----------------------------------------------------------------------

class FerryDeck(DefaultRoom):
    """The deck of a ferry. Passengers cannot leave while it is crossing."""

    def at_pre_object_leave(self, moved_obj, target_location, move_type="move", **kwargs):
        if self.db.ferry_crossing and not self.ndb.ferry_release:
            try:
                moved_obj.msg("The ferry is at sea. You wait for the dock.")
            except Exception:
                pass
            return False
        return True

    def return_appearance(self, looker, **kwargs):
        text = super().return_appearance(looker, **kwargs)
        route_id = self.db.ferry_route
        if not route_id:
            return text
        state = deck_state(self)
        if state["docked"]:
            line = "Docked at %s. Leaves in %d seconds." % (state["dock_name"], int(state["left"]))
        else:
            line = "At sea, bound for %s. Arrives in %d seconds." % (
                state["dest_name"], int(state["left"]))
        return text + "\n" + line


class FerryBoardExit(DefaultExit):
    """Gangway from a dock to a ferry deck, or from a deck to its dock."""

    def at_traverse(self, traversing_object, target_location, **kwargs):
        dock_id = self.db.ferry_from_dock
        route_id = self.db.ferry_route
        if self.db.ferry_deck_exit:
            deck = self.location
            state = deck_state(deck)
            if not state["docked"]:
                traversing_object.msg("The ferry is at sea. You wait for the dock.")
                return
            dest = dock_room(state["dock_id"])
            if dest is None:
                traversing_object.msg("The gangway is not secured. Wait a moment.")
                return
            move_with_followers(traversing_object, dest)
            return
        try:
            from world import ruler_ascendancy as ASC

            halted, reason = ASC.is_ferry_strike()
            if halted:
                traversing_object.msg(reason)
                return
        except Exception:
            pass
        board(traversing_object, dock_id, route_id)

    def at_failed_traverse(self, traversing_object, **kwargs):
        traversing_object.msg("The gangway is closed.")


class FerryServiceScript(DefaultScript):
    """Ticks every ferry in the network."""

    def at_script_creation(self):
        self.key = "holm_ferry_service"
        self.desc = "HOLM island ferry timetable"
        self.interval = TICK
        self.persistent = True
        self.start_delay = True
        if not self.db.epoch:
            self.db.epoch = _now()

    def at_repeat(self):
        try:
            tick()
        except Exception:
            from evennia.utils import logger

            logger.log_trace()

    def at_start(self, **kwargs):
        try:
            tick()
        except Exception:
            pass


# ----------------------------------------------------------------------
# State
# ----------------------------------------------------------------------

def deck_state(deck, now=None):
    now = _now() if now is None else now
    route_id = deck.db.ferry_route
    vessel = int(deck.db.ferry_vessel or 0)
    epoch = get_epoch()
    phase, left = vessel_phase(route_index(route_id), vessel, now, epoch)
    a, b = route_ends(route_id)
    end = docked_end(phase)
    if end == "a":
        dock_id, dest_id = a, b
    elif end == "b":
        dock_id, dest_id = b, a
    elif phase == "cross_ab":
        dock_id, dest_id = None, b
    else:
        dock_id, dest_id = None, a
    return {
        "phase": phase,
        "left": left,
        "docked": end is not None,
        "dock_id": dock_id,
        "dock_name": dock_name(dock_id) if dock_id else None,
        "dest_id": dest_id,
        "dest_name": dock_name(dest_id),
    }


def docked_deck(route_id, dock_id, now=None):
    for deck in decks_for(route_id):
        state = deck_state(deck, now)
        if state["docked"] and state["dock_id"] == dock_id:
            return deck
    return None


# ----------------------------------------------------------------------
# Movement, followers
# ----------------------------------------------------------------------

def followers_of(char, room):
    """Mobs and pets in room that belong to or follow char."""
    out = []
    if room is None or char is None:
        return out
    for obj in list(room.contents):
        if obj == char:
            continue
        db = getattr(obj, "db", None)
        if db is None:
            continue
        ids = (
            getattr(db, "following_char_id", None),
            getattr(db, "loyal_to", None),
            getattr(db, "owner_id", None),
            getattr(db, "pet_owner_id", None),
            getattr(db, "master_id", None),
        )
        if char.id in [i for i in ids if isinstance(i, int)]:
            out.append(obj)
    return out


def move_with_followers(char, dest, quiet=False):
    from world import travel_eligibility as _travel
    if not is_deck(char.location) and not _travel.travel_allowed(char, voluntary=True):
        return
    room = char.location
    followers = followers_of(char, room)
    deck = room if is_deck(room) else None
    if deck is not None:
        deck.ndb.ferry_release = True
    try:
        char.move_to(dest, quiet=quiet)
        for pet in followers:
            if deck is not None:
                deck.ndb.ferry_release = True
            if pet.location != char.location and char.location is not None:
                from world import delayed_followers
                kind = "ferry"
                if pet.db.following_char_id == char.id:
                    kind = "dog"
                delayed_followers.schedule(pet, char, kind=kind)
    finally:
        if deck is not None:
            deck.ndb.ferry_release = False


def board(char, dock_id, route_id):
    from world import travel_eligibility as _travel
    if not _travel.travel_allowed(char, voluntary=True, notify=True):
        return False
    if not route_id or route_id not in ROUTES:
        char.msg("No ferry sails from here.")
        return False
    if dock_id not in route_ends(route_id):
        char.msg("No ferry sails that route from this dock.")
        return False
    deck = docked_deck(route_id, dock_id)
    dest_name = short_name(other_end(route_id, dock_id))
    if deck is None:
        wait = seconds_to_next_departure(
            route_index(route_id), end_letter(route_id, dock_id), _now(), get_epoch())
        char.msg(
            "No ferry for %s is docked here. The next one leaves in %d seconds."
            % (dest_name, wait)
        )
        return False
    state = deck_state(deck)
    move_with_followers(char, deck)
    char.msg(
        "You board %s, bound for %s. It leaves in %d seconds."
        % (ROUTES[route_id][2], dest_name, int(state["left"]))
    )
    return True


# ----------------------------------------------------------------------
# Tick
# ----------------------------------------------------------------------

def _passengers(deck):
    return [o for o in deck.contents if not o.destination and o.location == deck]


def _announce_deck(deck, text):
    for obj in _passengers(deck):
        try:
            if obj.has_account or (getattr(obj, "sessions", None) and obj.sessions.count()):
                obj.msg(text)
        except Exception:
            pass


def _announce_dock(dock_id, text):
    room = dock_room(dock_id)
    if room is not None:
        room.msg_contents(text)


def tick(now=None):
    """Advance announcements for every deck. Safe to call often."""
    import random

    now = _now() if now is None else now
    for route_id, (_a, _b, vessel_name) in ROUTES.items():
        for deck in decks_for(route_id):
            state = deck_state(deck, now)
            phase = state["phase"]
            prev = deck.db.ferry_phase
            deck.db.ferry_crossing = not state["docked"]
            if prev == phase:
                # crossing flavour: at most two lines per crossing
                if not state["docked"]:
                    sent = int(deck.db.ferry_lines_sent or 0)
                    elapsed = CROSSING - state["left"]
                    if (sent == 0 and elapsed >= 20) or (sent == 1 and elapsed >= 42):
                        line = random.choice(CROSSING_LINES)
                        _announce_deck(deck, line)
                        deck.db.ferry_lines_sent = sent + 1
                _sync_gangway(deck, state)
                continue
            deck.db.ferry_phase = phase
            deck.db.ferry_lines_sent = 0
            if prev is None:
                _sync_gangway(deck, state)
                continue
            if state["docked"]:
                here = state["dock_name"]
                _announce_deck(deck, "%s bumps against the pilings at %s." % (
                    vessel_name[0].upper() + vessel_name[1:], here))
                _announce_dock(state["dock_id"], "%s glides in and ties up." % (
                    vessel_name[0].upper() + vessel_name[1:]))
                land_passengers(deck, state["dock_id"])
            else:
                dest = state["dest_name"]
                # the dock it just left
                left_from = route_ends(route_id)[0] if phase == "cross_ab" else route_ends(route_id)[1]
                _announce_deck(deck, "%s casts off, bound for %s." % (
                    vessel_name[0].upper() + vessel_name[1:], dest))
                _announce_dock(left_from, "%s casts off, bound for %s." % (
                    vessel_name[0].upper() + vessel_name[1:], dest))
            _sync_gangway(deck, state)


def land_passengers(deck, dock_id):
    """Put everyone on deck ashore at dock_id."""
    dest = dock_room(dock_id)
    if dest is None:
        return
    deck.ndb.ferry_release = True
    try:
        for obj in _passengers(deck):
            obj.move_to(dest, quiet=True)
            if obj.has_account:
                obj.msg("You step ashore at %s." % dest.key)
    finally:
        deck.ndb.ferry_release = False


def _sync_gangway(deck, state):
    """Keep the deck's gangway pointing at the dock it is tied to."""
    gangway = None
    for ex in deck.exits:
        if ex.db.ferry_deck_exit:
            gangway = ex
            break
    if not state["docked"]:
        if gangway is not None:
            gangway.delete()
        return
    dock = dock_room(state["dock_id"])
    if dock is None:
        return
    if gangway is None:
        from evennia.utils.create import create_object

        gangway = create_object(
            FerryBoardExit, key="out", aliases=["dock", "gangway", "ashore"],
            location=deck, destination=dock,
        )
        gangway.db.ferry_deck_exit = True
    elif gangway.destination != dock:
        gangway.destination = dock
    deck.db.ferry_docked_at = state["dock_id"]


# ----------------------------------------------------------------------
# Reload safety
# ----------------------------------------------------------------------

def land_everyone_safely():
    """After a reload, anyone on a deck is put ashore at a dock."""
    moved = 0
    for route_id in ROUTES:
        for deck in decks_for(route_id):
            state = deck_state(deck)
            target = state["dock_id"] if state["docked"] else state["dest_id"]
            people = [o for o in _passengers(deck) if o.has_account]
            if not people:
                deck.db.ferry_phase = state["phase"]
                deck.db.ferry_crossing = not state["docked"]
                _sync_gangway(deck, state)
                continue
            dest = dock_room(target)
            if dest is None:
                a, _b = route_ends(route_id)
                dest = dock_room(a)
            deck.ndb.ferry_release = True
            try:
                for obj in _passengers(deck):
                    if dest is not None:
                        obj.move_to(dest, quiet=True)
                        moved += 1
                        if obj.has_account:
                            obj.msg("The realm settles. You find yourself ashore at %s." % dest.key)
            finally:
                deck.ndb.ferry_release = False
            deck.db.ferry_phase = state["phase"]
            deck.db.ferry_crossing = not state["docked"]
            _sync_gangway(deck, state)
    return moved


# ----------------------------------------------------------------------
# Build
# ----------------------------------------------------------------------

def _ensure_exit(src, dst, key, aliases=None):
    from evennia.utils.create import create_object

    for ex in src.exits:
        if (ex.key or "").lower() == key.lower():
            if ex.destination != dst:
                ex.destination = dst
            return ex
    return create_object(
        "typeclasses.exits.Exit", key=key, aliases=aliases or [], location=src, destination=dst
    )


def _tag_dock(room, dock_id):
    room.tags.add(dock_id, category=FERRY_CAT)
    room.db.ferry_service_dock = dock_id


def ensure_ferries():
    """Create docks, decks, gangways and the ticker. Idempotent."""
    from evennia.utils.create import create_object, create_script
    from evennia.scripts.models import ScriptDB

    created = {"docks": 0, "decks": 0, "gangways": 0}

    # island docks: tag existing rooms
    for dock_id, key in ISLAND_DOCKS.items():
        room = find_room_by_key(key)
        if room is not None:
            _tag_dock(room, dock_id)

    # main island destination docks
    for slug, spec in MAIN_DOCKS.items():
        dock_id = "main:" + slug
        room = dock_room(dock_id)
        kind, value = spec["anchor"]
        anchor = find_room_by_room_id(value) if kind == "room_id" else find_room_by_key(value)
        if anchor is None and kind == "room_id":
            anchor = find_room_by_key("Valenholm Harbor Quays")
        if room is None:
            if anchor is None:
                continue
            room = create_object("typeclasses.rooms.Room", key=spec["name"])
            room.db.desc = spec["desc"]
            created["docks"] += 1
        _tag_dock(room, dock_id)
        room.db.ferry_bearing = spec["bearing"]
        if anchor is not None:
            _ensure_exit(anchor, room, spec["dir"], aliases=[spec["name"].lower(), slug + " docks"])
            _ensure_exit(room, anchor, spec["back"])

    # decks
    for route_id, (a, b, vessel) in ROUTES.items():
        existing = decks_for(route_id)
        have = {int(d.db.ferry_vessel or 0) for d in existing}
        for v in range(VESSELS):
            if v in have:
                continue
            deck = create_object(FerryDeck, key="Deck of %s" % vessel)
            deck.db.ferry_route = route_id
            deck.db.ferry_vessel = v
            deck.db.desc = (
                "A broad, flat ferry deck with benches along both rails "
                "and a coil of rope by the tiller. The pilot watches the "
                "water with the patience of someone paid by the hour."
            )
            deck.tags.add(FERRY_TAG, category=FERRY_CAT)
            deck.tags.add("deck:" + route_id, category=FERRY_CAT)
            created["decks"] += 1

    # gangways at docks, one per route leaving that dock
    for route_id, (a, b, vessel) in ROUTES.items():
        for dock_id in (a, b):
            dock = dock_room(dock_id)
            if dock is None:
                continue
            dest_name = short_name(other_end(route_id, dock_id))
            key = "ferry to " + dest_name.lower()
            found = None
            for ex in dock.exits:
                if ex.db.ferry_route == route_id and ex.db.ferry_from_dock == dock_id:
                    found = ex
                    break
            if found is None:
                deck = decks_for(route_id)[0]
                found = create_object(
                    FerryBoardExit, key=key,
                    aliases=["board " + dest_name.lower(), "gangway " + dest_name.lower()],
                    location=dock, destination=deck,
                )
                found.db.ferry_route = route_id
                found.db.ferry_from_dock = dock_id
                created["gangways"] += 1

    # old instant exits become gangways
    from evennia.objects.models import ObjectDB

    for (room_key, exit_key), (dock_id, route_id) in LEGACY_EXITS.items():
        room = find_room_by_key(room_key)
        if room is None:
            continue
        for ex in ObjectDB.objects.filter(db_location=room, db_key__iexact=exit_key):
            if ex.destination is None:
                continue
            if not ex.is_typeclass(FerryBoardExit, exact=False):
                ex.swap_typeclass(FerryBoardExit, clean_attributes=False, run_start_hooks=None)
            ex.db.ferry_route = route_id
            ex.db.ferry_from_dock = dock_id
            decks = decks_for(route_id)
            if decks:
                ex.destination = decks[0]

    script = ScriptDB.objects.filter(db_key="holm_ferry_service").first()
    if script is None:
        script = create_script(FerryServiceScript, key="holm_ferry_service", persistent=True)
    if not script.db.epoch:
        script.db.epoch = _now()
    land_everyone_safely()
    tick()
    return created


# ----------------------------------------------------------------------
# Schedule text
# ----------------------------------------------------------------------

def schedule_lines(room, now=None):
    now = _now() if now is None else now
    epoch = get_epoch()
    dock_id = dock_of_room(room)
    if dock_id is None and is_deck(room):
        state = deck_state(room, now)
        if state["docked"]:
            return ["Docked at %s. Leaves in %d seconds." % (state["dock_name"], int(state["left"]))]
        return ["At sea, bound for %s. Arrives in %d seconds." % (state["dest_name"], int(state["left"]))]
    if dock_id is None:
        return ["There is no ferry dock here."]
    lines = ["Ferries from %s:" % room.key]
    for route_id in routes_at(dock_id):
        dest = short_name(other_end(route_id, dock_id))
        end = end_letter(route_id, dock_id)
        wait = seconds_to_next_departure(route_index(route_id), end, now, epoch)
        docked = docked_deck(route_id, dock_id, now)
        status = "docked now" if docked is not None else "at sea"
        lines.append("  %s: %s, next departure in %d seconds" % (dest, status, wait))
    lines.append("Walk the gangway to board while a ferry is docked.")
    return lines


def startup():
    """Called from server start. Builds once, then lands deck passengers."""
    ensure_ferries()


def map_lines():
    """Ferry dock lines shown under the Valenholm map."""
    return [
        "",
        "Ferry docks, main island:",
        " North harbour:",
        "  Misty Docks (northwest)",
        "  Ravenmoor Docks (north)",
        "  Gnosis Docks, Ironcoast Docks",
        " East, by the fish stalls:",
        "  Verdant Docks (north)",
        " Breakwater:",
        "  Frostmere Docks (northeast)",
        " South road, outside the gate:",
        "  Sunward Docks (south)",
        "  Ashenreach Docks",
    ]
