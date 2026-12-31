"""
Town reputation commands.

  reputation            your standing in each town, and its ruler
  donate <gold>         give gold to the town treasury to improve standing
  pardon [fine|quest]   clear outlaw status in this town
"""

from evennia import Command


class CmdReputation(Command):
    """
    Show your standing in each town.

    Usage:
      reputation
      standing
      rep

    Tiers: honoured, liked, neutral, disliked, despised, and Outlaw.
    """

    key = "reputation"
    aliases = ["standing", "rep"]
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        from world import town_reputation
        self.caller.msg(town_reputation.reputation_text(self.caller))


class CmdDonate(Command):
    """
    Donate gold to the town treasury to improve your standing.

    Usage:
      donate <gold>
    """

    key = "donate"
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        from world import town_reputation
        self.caller.msg(town_reputation.donate(self.caller, (self.args or "").strip()))


class CmdPardon(Command):
    """
    Clear outlaw status in this town.

    Usage:
      pardon
      pardon fine
      pardon quest
    """

    key = "pardon"
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        from world import town_reputation
        text = town_reputation.pardon(self.caller, self.args)
        if text:
            self.caller.msg(text)


def town_reputation_commands():
    return [CmdReputation(), CmdDonate(), CmdPardon()]
