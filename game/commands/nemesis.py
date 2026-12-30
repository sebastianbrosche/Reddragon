"""
Nemesis bounty board command for HOLM.
"""

from evennia.commands.default.muxcommand import MuxCommand


class CmdNemesis(MuxCommand):
    """
    View active Nemesis monsters and their gold bounties.

    Usage:
      nemesis
      bounties
    """

    key = "nemesis"
    aliases = ["nemeses", "bounties"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        from world import nemesis
        self.caller.msg(nemesis.render_nemesis_board())


def nemesis_commands():
    return [CmdNemesis()]
