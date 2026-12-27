"""
Exact directional movement for Reddragon.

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
            caller.msg(NO_EXIT_MSG)
            return
        if not exit_obj.access(caller, "traverse"):
            caller.msg(NO_EXIT_MSG)
            return
        caller.ndb.reddragon_brief = True
        try:
            exit_obj.at_traverse(caller, exit_obj.destination)
        finally:
            caller.ndb.reddragon_brief = False


def movement_commands():
    commands = []
    for direction, shorts in DIRECTIONS.items():
        cmd = CmdMove(key=direction, aliases=list(shorts))
        cmd.direction = direction
        commands.append(cmd)
    return commands
