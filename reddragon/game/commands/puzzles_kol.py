"""
Commands for the KoL-Inspired Puzzle Rooms (The Still Room & Shattered Mirror Chamber) (Wave F).
"""

from evennia.commands.command import Command
from world import puzzles_kol


class CmdStillWait(Command):
    """
    Stand completely still in The Still Room to open the alabaster cache.

    Usage:
      still
      wait
    """

    key = "still"
    aliases = ["wait", "stand still"]
    locks = "cmd:all()"
    help_category = "Puzzles"

    def func(self):
        _, msg = puzzles_kol.check_still_room(self.caller)
        self.caller.msg(msg)


class CmdTurnMirror(Command):
    """
    Turn the silvered mirror in The Shattered Mirror Chamber.

    Usage:
      turn mirror <north|south|east|west>
    """

    key = "turn mirror"
    aliases = ["turn"]
    locks = "cmd:all()"
    help_category = "Puzzles"

    def func(self):
        arg = (self.args or "").strip().lower()
        if arg.startswith("mirror "):
            arg = arg[7:].strip()
        _, msg = puzzles_kol.turn_mirror(self.caller, arg)
        self.caller.msg(msg)


class CmdSolveMirror(Command):
    """
    Speak the reversed password to solve The Shattered Mirror Chamber riddle.

    Usage:
      solve mirror <word>
    """

    key = "solve mirror"
    aliases = ["solve"]
    locks = "cmd:all()"
    help_category = "Puzzles"

    def func(self):
        arg = (self.args or "").strip()
        if arg.lower().startswith("mirror "):
            arg = arg[7:].strip()
        _, msg = puzzles_kol.solve_mirror(self.caller, arg)
        self.caller.msg(msg)


class CmdSmashMirror(Command):
    """
    Brute-force The Shattered Mirror Chamber by smashing the glass (at a curse cost).

    Usage:
      smash mirror
    """

    key = "smash mirror"
    aliases = ["smash"]
    locks = "cmd:all()"
    help_category = "Puzzles"

    def func(self):
        _, msg = puzzles_kol.smash_mirror(self.caller)
        self.caller.msg(msg)


def puzzle_commands():
    return [CmdStillWait(), CmdTurnMirror(), CmdSolveMirror(), CmdSmashMirror()]
