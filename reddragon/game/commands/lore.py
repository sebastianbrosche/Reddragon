"""Lore command for HOLM.

  lore            list lore topics
  lore <topic>    read a short entry about a race, island, guild, the Flood...
"""

from evennia import Command


class CmdLore(Command):
    """
    Read the lore of HOLM.

    Usage:
      lore
      lore <race | island | guild | flood | topic>

    Examples:
      lore flood
      lore elves
      lore necromancer
    """

    key = "lore"
    aliases = ["lorebook"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import lore

        caller = self.caller
        arg = (self.args or "").strip()
        if not arg or arg.lower() in ("list", "topics", "all"):
            caller.msg(lore.render_index())
            return
        key = lore.find_topic(arg)
        if key is None:
            caller.msg("No lore topic matches '%s'. Type lore to see the topics." % arg)
            return
        caller.msg(lore.render_entry(key))


def lore_commands():
    return [CmdLore()]
