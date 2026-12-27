"""
Death and Hell overhaul commands: wimpy, and Charon's boarding verbs.

  wimpy [percent]     set the HP share at which you flee automatically
  enter boat, board, board boat, embark, step aboard
"""

from evennia import Command


class CmdWimpy(Command):
    """
    Flee automatically when your health drops low.

    Usage:
      wimpy
      wimpy <percent>

    wimpy 50 flees when you are at or below 50% health. wimpy 0 means you
    never flee.
    """

    key = "wimpy"
    aliases = ["wimp"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        from world import hell_overhaul

        caller = self.caller
        arg = (self.args or "").strip().rstrip("%").strip()
        if arg:
            if not arg.isdigit() or not 0 <= int(arg) <= 100:
                caller.msg("Set wimpy to a percentage from 0 to 100, for example: wimpy 50.")
                return
            caller.db.wimpy = int(arg)
        pct = hell_overhaul.get_wimpy(caller)
        caller.msg("Wimpy now set to: %d%%" % pct)
        if pct == 0:
            caller.msg("You never flee.")
        else:
            caller.msg("You will try to flee when your health drops to %d%% or lower." % pct)


BOARD_WORDS = ("", "boat", "longboat", "the boat", "the longboat", "ferry", "charon", "aboard", "on boat", "onto boat", "into boat")


class CmdBoardBoat(Command):
    """
    Board Charon's longboat at the Docks of the River Acheron.

    Usage:
      enter boat
      board
      board boat
      embark
    """

    key = "board"
    aliases = ["enter boat", "board boat", "enter longboat", "board longboat", "step aboard", "aboard",
               "enter the boat", "board the boat", "get in boat", "climb aboard"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import hell_overhaul

        caller = self.caller
        arg = (self.args or "").strip().lower()
        if self.cmdstring.lower() == "board" and arg not in BOARD_WORDS and hell_overhaul.is_dead_soul(caller):
            caller.msg("Board what? Charon's longboat is boarded with: board, enter boat or embark.")
            return
        if not hell_overhaul.is_dead_soul(caller):
            if self.cmdstring.lower().startswith("enter"):
                caller.msg("Enter what?")
                return
            # Alive: board means the island ferry at a dock.
            from commands.v5_commands import CmdFerry

            cmd = CmdFerry()
            cmd.caller = caller
            cmd.args = self.args
            cmd.cmdstring = "ferry"
            cmd.func()
            return
        hell_overhaul.start_crossing(caller, 0)


def hell_overhaul_commands():
    return [CmdWimpy(), CmdBoardBoat()]
