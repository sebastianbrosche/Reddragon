"""
Beginner hint toggle (31 Dec 2026).

  hints          show hint status and the next tip
  hints off      hide the beginner tips
  hints on       bring them back
"""

from evennia import Command


class CmdHints(Command):
    """
    Show or hide the beginner tips for first-time players.

    Usage:
      hints
      hints off
      hints on
    """

    key = "hints"
    aliases = ["hint", "tips"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import first_steps

        self.caller.msg(first_steps.toggle_text(self.caller, self.args))


def first_steps_commands():
    return [CmdHints()]
