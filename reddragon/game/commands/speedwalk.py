"""
Classic MUD speedwalking for HOLM.

Capital direction run (case-sensitive on the raw input):
  N, S, E, W, NE, NW, SE, SW, U, D, NORTH, SOUTH, ...
  walks on in that direction as far as possible (max 50 steps).
  Lowercase 'n', 's', 'e' still walk one room, handled by CmdMove.

Counted walk:
  10 west, 10 w, 5 n, 3 se, 4 up
  walks up to N rooms in that direction (max 50).

A run stops when there is no exit that way, the exit blocks travel, the
character is in combat or gets attacked, or a room would be revisited.
"""

import re

from evennia import Command

MAX_STEPS = 50
SPEEDWALK_EP_PER_STEP = 1  # endurance cost of each speedwalk step

RUN_DIRECTIONS = {
    "N": "north", "S": "south", "E": "east", "W": "west",
    "NE": "northeast", "NW": "northwest", "SE": "southeast", "SW": "southwest",
    "U": "up", "D": "down",
    "NORTH": "north", "SOUTH": "south", "EAST": "east", "WEST": "west",
    "NORTHEAST": "northeast", "NORTHWEST": "northwest",
    "SOUTHEAST": "southeast", "SOUTHWEST": "southwest",
    "UP": "up", "DOWN": "down",
}

_COUNT_RE = re.compile(r"^(\d+)\s+([A-Za-z]+)$")


def parse_speedwalk(raw_string):
    """Return (direction, count, counted) for speedwalk input, else None.

    Capital runs only match when the typed token is all capitals.
    """
    text = (raw_string or "").strip()
    if not text:
        return None
    if text in RUN_DIRECTIONS:
        return RUN_DIRECTIONS[text], MAX_STEPS, False
    m = _COUNT_RE.match(text)
    if not m:
        return None
    from commands.movement import SHORT_TO_DIRECTION

    direction = SHORT_TO_DIRECTION.get(m.group(2).lower())
    if direction is None or direction in ("in", "out"):
        return None
    count = int(m.group(1))
    if count <= 0:
        return None
    return direction, min(count, MAX_STEPS), True


_CHAIN_STEP_RE = re.compile(r"^(?:(\d+)\s*)?([A-Za-z]+)$")


def parse_speedwalk_chain(raw_string):
    """Parse a comma-separated walk such as 'north, south, 3 west' or 'n,s,3w'.

    Returns a list of (direction, count) or None if the line is not a chain of
    directions. Every comma-separated piece must be a direction with an
    optional count (3 west, 3w, 3 w). Spaces around commas are optional.
    The whole chain is capped at MAX_STEPS steps.
    """
    text = (raw_string or "").strip()
    if "," not in text:
        return None
    from commands.movement import SHORT_TO_DIRECTION

    pieces = [p.strip() for p in text.split(",")]
    if pieces and pieces[-1] == "":
        pieces = pieces[:-1]
    if len(pieces) < 2 or any(not p for p in pieces):
        return None
    steps = []
    total = 0
    for piece in pieces:
        m = _CHAIN_STEP_RE.match(piece)
        if not m:
            return None
        direction = SHORT_TO_DIRECTION.get(m.group(2).lower())
        if direction is None or direction in ("in", "out"):
            return None
        count = int(m.group(1)) if m.group(1) else 1
        if count <= 0:
            return None
        steps.append((direction, count))
        total += count
    return steps


def run_speedwalk_chain(char, steps):
    """Walk a comma chain in order, stopping at the first blocked exit or fight.

    The whole chain is capped at MAX_STEPS steps.
    """
    budget = MAX_STEPS
    for direction, count in steps:
        if budget <= 0:
            char.msg("You stop after %d steps." % MAX_STEPS)
            return
        want = min(count, budget)
        before = char.location
        # Chains may legitimately walk back through a room (north, south).
        taken = run_speedwalk(char, direction, want, counted=(count > 1), allow_revisit=True)
        budget -= taken
        if taken < want or char.location == before and taken == 0:
            return
        if _in_combat(char) or _hostile_here(char):
            return
    if sum(c for _d, c in steps) > MAX_STEPS:
        char.msg("You stop after %d steps." % MAX_STEPS)


def _in_combat(char):
    try:
        from world import combat

        return bool(combat.in_combat(char))
    except Exception:
        return getattr(getattr(char, "ndb", None), "combat_target", None) is not None


def _hostile_here(char):
    """True if a living aggressive monster in the room is fighting or hunting."""
    loc = char.location
    if not loc:
        return False
    for obj in loc.contents:
        if obj == char:
            continue
        if not getattr(obj.db, "is_monster", False):
            continue
        try:
            if int(obj.db.hp or 0) <= 0:
                continue
        except Exception:
            pass
        if getattr(obj.ndb, "combat_target", None) == char:
            return True
    return False


def run_speedwalk(char, direction, count, counted, allow_revisit=False):
    """Walk up to count rooms in direction. Return steps taken."""
    from commands.movement import NO_EXIT_MSG, find_exact_exit

    steps = 0
    visited = {char.location}
    stop_reason = None
    if _in_combat(char):
        char.msg("You cannot run while fighting.")
        return 0
    try:
        from world import combat as _combat

        if _combat.is_exhausted(char):
            char.msg("You are too exhausted to run. " + _combat.exhausted_hint(char))
            return 0
    except Exception:
        pass
    while steps < count:
        location = char.location
        exit_obj = find_exact_exit(location, direction)
        if exit_obj is None:
            stop_reason = "noexit"
            break
        if not exit_obj.access(char, "traverse") or exit_obj.destination is None:
            stop_reason = "blocked"
            break
        if not allow_revisit and exit_obj.destination in visited:
            stop_reason = "loop"
            break
        from world import travel_eligibility

        if not travel_eligibility.can_move_player(char, voluntary=True):
            char.msg(travel_eligibility.deny(char))
            break
        char.ndb.reddragon_brief = True
        try:
            exit_obj.at_traverse(char, exit_obj.destination)
        finally:
            char.ndb.reddragon_brief = False
        if char.location == location:
            stop_reason = "blocked"
            break
        steps += 1
        visited.add(char.location)
        try:
            from world import combat as _combat

            _combat.spend_ep(char, SPEEDWALK_EP_PER_STEP)
            if _combat.is_exhausted(char):
                char.msg("You run out of breath and stop.")
                return steps
        except Exception:
            pass
        if _in_combat(char) or _hostile_here(char):
            stop_reason = "combat"
            break
    if stop_reason == "noexit" and steps == 0:
        char.msg(NO_EXIT_MSG)
    elif stop_reason == "blocked":
        char.msg("Something blocks the way %s." % direction)
    elif stop_reason == "loop":
        char.msg("The path %s loops back on itself, so you stop." % direction)
    elif stop_reason == "combat":
        char.msg("You stop running as a fight breaks out.")
    if counted and steps < count and not (stop_reason == "noexit" and steps == 0):
        char.msg("You walked %d of %d steps %s." % (steps, count, direction))
    return steps


class CmdSpeedwalk(Command):
    """
    Run several rooms in one direction.

    Usage:
      N, S, E, W, NE, NW, SE, SW, U, D (capitals run on)
      10 west, 5 n, 3 se, 4 up
      north, south, 3 west | n,s,3w | north,2 east, ne
      (comma chains are split by the game, max 50 steps in all)

    Lowercase n, s, e, w walk one room as usual.
    """

    key = "speedwalk"
    aliases = ["spw"]
    locks = "cmd:all()"
    help_category = "Movement"

    def func(self):
        chain = parse_speedwalk_chain(self.raw_string)
        if chain is not None:
            run_speedwalk_chain(self.caller, chain)
            return
        parsed = parse_speedwalk(self.raw_string)
        if parsed is None:
            self.caller.msg("Usage: type a capital direction like S, or a count like 10 west, or a chain like north, south, 3 west.")
            return
        direction, count, counted = parsed
        run_speedwalk(self.caller, direction, count, counted)
