"""
Commands for inspecting King's Grace and the Sovereign's Whim (Wave F).
"""

from evennia.commands.command import Command
from world import kings_grace


class CmdKingsGrace(Command):
    """
    Inspect your King's Grace favor and the Sovereign's current Whim.

    Usage:
      grace
      whim
    """

    key = "grace"
    aliases = ["whim", "kingsgrace", "sovereign whim"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        self.caller.msg(kings_grace.render_grace_status(self.caller))


def kings_grace_commands():
    return [CmdKingsGrace()]
