"""
Wanted / Bounties board command for Marked for Death pet killers in HOLM.

  bounties, wanted      list everyone currently Marked for Death and their gold bounty
"""

from evennia.commands.command import Command

from world import pet_bounty


class CmdBounties(Command):
    """
    Show everyone currently Marked for Death and the gold bounty on their head.

    Usage:
      bounties
      wanted
    """

    key = "bounties"
    aliases = ["wanted"]
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        self.caller.msg(pet_bounty.format_bounties_board())


def pet_bounty_commands():
    return [CmdBounties()]
