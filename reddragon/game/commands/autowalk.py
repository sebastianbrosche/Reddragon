"""
Autopilot auto-walk for HOLM.

  autopilot            start walking to rooms you have not visited yet
  autopilot <seconds>  set the pause in each room (default 5) and start
  autopilot reset      forget visited rooms
  pp                   pause if walking, resume or start if paused or stopped

Visited rooms are stored on the character in db.visited_rooms. The walker
uses breadth-first search over real exits (boundary exits to unbuilt areas
are skipped) and moves one room at a time with evennia.utils.delay.
"""

from collections import deque

from evennia import Command
from evennia.utils import delay

DEFAULT_DELAY = 5


def _is_boundary(exit_obj):
    return exit_obj.is_typeclass("typeclasses.exits.BoundaryExit", exact=False)


def real_exits(room):
    """Exits that actually lead to another room."""
    result = []
    if not room:
        return result
    for ex in room.exits:
        dest = ex.destination
        if dest is None or dest == room or _is_boundary(ex):
            continue
        if getattr(ex.db, "hidden_shop", None) or getattr(dest.db, "hidden_shop", None):
            continue
        result.append(ex)
    return result


def visited_set(char):
    data = char.db.visited_rooms
    return set(data) if data else set()


def mark_visited(char, room=None):
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        return None
    room = room or char.location
    if not room:
        return
    seen = visited_set(char)
    if room.id not in seen:
        seen.add(room.id)
        char.db.visited_rooms = sorted(seen)


def next_step_toward_unvisited(char):
    """BFS from the current room. Return (first_exit, target_room) or (None, None)."""
    start = char.location
    if not start:
        return None, None
    seen_ids = visited_set(char)
    queue = deque([(start, None)])
    visited_search = {start.id}
    while queue:
        room, first_exit = queue.popleft()
        if room.id not in seen_ids and room != start:
            return first_exit, room
        for ex in real_exits(room):
            dest = ex.destination
            if dest.id in visited_search:
                continue
            visited_search.add(dest.id)
            queue.append((dest, first_exit or ex))
    return None, None


def _cancel(char):
    task = char.ndb.autopilot_task
    if task and task.active():
        task.cancel()
    char.ndb.autopilot_task = None


def stop_autopilot(char, message=None):
    _cancel(char)
    char.ndb.autopilot_running = False
    if message:
        char.msg(message)


def _step(char):
    char.ndb.autopilot_task = None
    if not char.ndb.autopilot_running:
        return
    if not char.sessions.count():
        char.ndb.autopilot_running = False
        return
    mark_visited(char)
    exit_obj, target = next_step_toward_unvisited(char)
    if exit_obj is None:
        stop_autopilot(char, "Autopilot finished. Every reachable room has been visited.")
        return
    from world import travel_eligibility

    if not travel_eligibility.can_move_player(char, voluntary=True):
        stop_autopilot(char, travel_eligibility.deny(char))
        return
    before = char.location
    exit_obj.at_traverse(char, exit_obj.destination)
    if char.location == before:
        # could not move; mark target so we do not loop forever
        seen = visited_set(char)
        seen.add(target.id)
        char.db.visited_rooms = sorted(seen)
    schedule_next(char)


def schedule_next(char):
    _cancel(char)
    seconds = char.db.autopilot_delay or DEFAULT_DELAY
    char.ndb.autopilot_task = delay(seconds, _step, char)


def start_autopilot(char):
    mark_visited(char)
    exit_obj, target = next_step_toward_unvisited(char)
    if exit_obj is None:
        char.ndb.autopilot_running = False
        char.msg("Autopilot: every reachable room has been visited. Use 'autopilot reset' to start over.")
        return
    char.ndb.autopilot_running = True
    seconds = char.db.autopilot_delay or DEFAULT_DELAY
    char.msg("Autopilot started. Moving to unvisited rooms, %s seconds in each room. Type pp to pause." % seconds)
    schedule_next(char)


class CmdAutopilot(Command):
    """
    Auto-walk through rooms you have not visited.

    Usage:
      autopilot
      autopilot <seconds>
      autopilot reset
      pp
    """

    key = "autopilot"
    aliases = []
    locks = "cmd:all()"
    help_category = "Movement"

    def func(self):
        char = self.caller
        args = self.args.strip().lower()
        if args == "reset":
            stop_autopilot(char)
            char.db.visited_rooms = []
            mark_visited(char)
            char.msg("Autopilot: visited rooms cleared.")
            return
        if args == "stop" or args == "off":
            stop_autopilot(char, "Autopilot stopped.")
            return
        if args:
            try:
                seconds = float(args)
            except ValueError:
                char.msg("Usage: autopilot, autopilot <seconds>, autopilot reset")
                return
            if seconds < 1 or seconds > 600:
                char.msg("Choose a delay between 1 and 600 seconds.")
                return
            char.db.autopilot_delay = seconds
        if char.ndb.autopilot_running:
            char.msg("Autopilot is already running. Type pp to pause.")
            return
        start_autopilot(char)


class CmdPausePilot(Command):
    """
    Pause or resume the autopilot.

    Usage:
      pp
    """

    key = "pp"
    locks = "cmd:all()"
    help_category = "Movement"

    def func(self):
        char = self.caller
        if char.ndb.autopilot_running:
            stop_autopilot(char, "Autopilot paused. Type pp to resume.")
            char.ndb.autopilot_paused = True
            return
        start_autopilot(char)
