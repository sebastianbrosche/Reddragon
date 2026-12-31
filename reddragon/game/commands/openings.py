"""Commands for the shared Openings skill."""

from evennia import Command
from evennia.commands.cmdset import CmdSet


class CmdOpeningLetter(Command):
    """Take a brief opening shown in combat."""

    key = "p"
    locks = "cmd:all()"
    priority = 100
    auto_help = False
    help_category = "Combat"
    arg_regex = r"\s*$"

    def func(self):
        from world import openings

        openings.respond(self.caller, self.key)


class OpeningCmdSet(CmdSet):
    key = "HolmOpeningsWindow"
    priority = 100
    mergetype = "Union"

    def __init__(self, cmdsetobj=None, key=None, letter=None, **kwargs):
        self.letter = letter
        super().__init__(cmdsetobj=cmdsetobj, key=key, **kwargs)

    def at_cmdset_creation(self):
        letter = getattr(self, "letter", None)
        if letter:
            cmd = CmdOpeningLetter(key=letter.lower())
            cmd.key = letter.lower()
            self.add(cmd)


class CmdOpenings(Command):
    """
    Turn attentive-play opening prompts on or off.

    Usage:
      openings
      openings on
      openings off
    """

    key = "openings"
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        from world import openings

        self.caller.msg(openings.toggle(self.caller, self.args))


def openings_commands():
    return [CmdOpenings()]
