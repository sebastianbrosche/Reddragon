"""
Exact directional movement for HOLM.

Every direction command is registered on the character cmdset at a priority
above the exit objects (ExitCmdSet uses priority 101). The command then looks
for an exit whose key or alias is EXACTLY the direction or its short form.
Evennia's prefix matching never gets a chance, so 'n' only ever means north
and 's' only ever means south.
"""

from evennia import Command

# direction -> accepted short forms (the direction itself is always accepted)
DIRECTIONS = {
    "north": ["n"],
    "south": ["s"],
    "east": ["e"],
    "west": ["w"],
    "northeast": ["ne"],
    "northwest": ["nw"],
    "southeast": ["se"],
    "southwest": ["sw"],
    "up": ["u"],
    "down": ["d"],
    "in": ["enter"],
    "out": ["o", "leave"],
}

SHORT_TO_DIRECTION = {}
for _direction, _shorts in DIRECTIONS.items():
    SHORT_TO_DIRECTION[_direction] = _direction
    for _short in _shorts:
        SHORT_TO_DIRECTION[_short] = _direction

NO_EXIT_MSG = "It doesn't seem possible to go that direction."

_CAVE_WORDS = ("cave", "cavern", "tunnel", "mine", "quarry", "underground", "crypt", "dungeon", "rock")
_FOREST_WORDS = ("forest", "woods", "woodland", "jungle", "grove", "thicket")
_WATER_WORDS = ("underwater", "ocean", "sea", "river", "lake", "reef", "depths")


def blocked_exit_message(location):
    """Return terrain-specific blocked-exit line matching classic IOM feel."""
    if location is None:
        return NO_EXIT_MSG
    terrain = str(getattr(getattr(location, "db", None), "terrain", "") or "").strip().lower()
    blob = " ".join([
        terrain,
        str(getattr(location, "key", "") or "").lower(),
        str(getattr(getattr(location, "db", None), "area", "") or "").lower(),
    ])
    if any(w in blob for w in _CAVE_WORDS):
        return "The rock is too hard to let you through."
    if any(w in blob for w in _FOREST_WORDS):
        return "The dense trees block your way."
    if any(w in blob for w in _WATER_WORDS):
        return "The water blocks your way in that direction."
    return NO_EXIT_MSG


def find_exact_exit(location, direction):
    """Return the exit in location whose key or alias exactly names direction."""
    if not location:
        return None
    names = {direction}
    names.update(DIRECTIONS.get(direction, []))
    for ex in location.exits:
        keys = {ex.key.lower()}
        keys.update(a.lower() for a in ex.aliases.all())
        if keys & names:
            return ex
    return None


class CmdMove(Command):
    """
    Move in one exact direction.

    Usage:
      north, n, south, s, east, e, west, w, northeast, ne,
      northwest, nw, southeast, se, southwest, sw, up, u,
      down, d, in, enter, out
    """

    arg_regex = r"^$"
    locks = "cmd:all()"
    priority = 120
    help_category = "Movement"
    direction = "north"

    def func(self):
        caller = self.caller
        location = caller.location
        if not location:
            caller.msg(NO_EXIT_MSG)
            return
        exit_obj = find_exact_exit(location, self.direction)
        if exit_obj is None:
            caller.msg(blocked_exit_message(location))
            return
        if not exit_obj.access(caller, "traverse"):
            caller.msg(blocked_exit_message(location))
            return
        caller.ndb.reddragon_brief = True
        try:
            exit_obj.at_traverse(caller, exit_obj.destination)
        finally:
            caller.ndb.reddragon_brief = False
        try:
            from world import saved_paths

            if caller.location != location:
                saved_paths.record_step(caller, self.direction)
        except Exception:
            pass


def movement_commands():
    commands = []
    for direction, shorts in DIRECTIONS.items():
        cmd = CmdMove(key=direction, aliases=list(shorts))
        cmd.direction = direction
        commands.append(cmd)
    return commands


class CmdWarp(Command):
    """
    Teleport back to the Adventurers' Guild Entrance.

    Usage:
      warp
    """

    key = "warp"
    locks = "cmd:all()"
    help_category = "Travel"

    def func(self):
        from evennia.objects.models import ObjectDB

        caller = self.caller
        dest = ObjectDB.objects.filter(db_key__iexact="Adventurer Guild Entrance").first()
        if not dest:
            dest = ObjectDB.objects.filter(db_key__icontains="Adventurer Guild Entrance").first()
        if not dest:
            caller.msg("The Adventurers' Guild Entrance could not be found.")
            return
        from world import onboarding, room_lock

        recall_ok, recall_msg = room_lock.can_recall_out(caller, caller.location)
        if not recall_ok:
            caller.msg(recall_msg)
            return
        allowed, gate_msg = onboarding.warp_gate(caller)
        if not allowed:
            caller.msg(gate_msg)
            return
        if gate_msg:
            caller.msg(gate_msg)
        if caller.location == dest:
            caller.msg("You are already in the Adventurers' Guild Entrance.")
            return
        old_loc = caller.location
        if old_loc:
            old_loc.msg_contents(
                f"{caller.key} vanishes in a bright swirl of arcane light.",
                exclude=[caller],
            )
        caller.msg("A bright swirl of arcane light folds around you and carries you back to the Adventurers' Guild.")
        caller.move_to(dest, quiet=True)
        dest.msg_contents(
            f"{caller.key} arrives in a shimmer of arcane light.",
            exclude=[caller],
        )
        # move_to already shows the room through at_post_move. Printing it
        # here as well showed the room twice.
