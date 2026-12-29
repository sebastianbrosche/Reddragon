"""
Command for the Dungeon Crawler Carl inspired Blood Bar.

  bloodburn   drain your charged Blood Bar (only when full, 100%) in combat for a massive crit
"""

from evennia import Command

from world import blood_bar


class CmdBloodBurn(Command):
    """
    Drain your charged Blood Bar in combat to unleash a massive critical strike.

    Usage:
      boom  (or bloodburn)
      unleash
    """

    key = "bloodburn"
    aliases = ["boom", "bb", "unleash", "burnblood"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        ok, msg = blood_bar.execute_bloodburn(self.caller)
        if msg:
            self.caller.msg(msg)


def blood_bar_commands():
    return [CmdBloodBurn()]
