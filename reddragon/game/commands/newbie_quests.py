"""
Interactive action commands for the 24 Gnosis newbie-area quests.

Supports natural verbs:
  plug, trade, shoo, swap, ring, cut, free, smoke, taste,
  repair, wind, place, pull, scrub, clean, light
"""

from evennia import Command


class CmdNewbieQuestAction(Command):
    """
    Perform a newbie-area quest action (plug, trade, shoo, swap, ring,
    cut, free, smoke, taste, repair, wind, place, pull, scrub, clean, light).
    """

    key = "plug"
    aliases = [
        "trade", "shoo", "swap", "ring", "cut", "free", "smoke",
        "taste", "repair", "wind", "place", "pull", "scrub", "clean", "light",
    ]
    locks = "cmd:all()"
    help_category = "Quests"

    def func(self):
        from world import newbie_quests

        verb = (self.cmdstring or self.key or "").strip().lower()
        arg = (self.args or "").strip()
        if newbie_quests.try_newbie_quest_action(self.caller, verb, arg):
            return
        self.caller.msg("Nothing here responds to '%s'." % verb)


def newbie_quest_commands():
    return [CmdNewbieQuestAction()]
