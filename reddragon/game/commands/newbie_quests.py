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
        if verb == "pull" and arg.lower() in ("", "lever", "button", "slot", "machine", "slot machine", "the lever"):
            from world import slot_machine
            if slot_machine.machine_here(self.caller) is not None:
                slot_machine.pull(self.caller)
                return
        if newbie_quests.try_newbie_quest_action(self.caller, verb, arg):
            return
        self.caller.msg("Nothing here responds to '%s'." % verb)


def newbie_quest_commands():
    return [CmdNewbieQuestAction()]


class CmdPull(CmdNewbieQuestAction):
    """
    Pull the lever. In the Lucky Lever Room, pull plays the slot machine.

    Usage:
      pull [object]
    """

    key = "pull"
    aliases = []
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        self.cmdstring = "pull"
        return super().func()
