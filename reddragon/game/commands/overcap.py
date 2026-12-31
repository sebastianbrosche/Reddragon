"""Overcap mastery command: ceilings above 100% via deeds or Task Points."""

from evennia.commands.default.muxcommand import MuxCommand


class CmdOvercap(MuxCommand):
    """
    Show or raise skill ceilings above 100%.

    Usage:
      overcap
      overcap <skill>
      overcap buy <skill>

    After a complete guild tree is maxed, a skill trained to its ceiling
    can have that ceiling raised in +5% steps. Pay Task Points here, or
    take a deed trial from Mastery Trainer Vael in the Adventurer Guild
    Entrance (talk trainer deed <skill>). Then train the skill with XP.
    """

    key = "overcap"
    aliases = ["overcaps"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import overcap_play as OC
        from world import prestige as P

        caller = self.caller
        P.ensure(caller)
        args = (self.args or "").strip()
        if not args:
            caller.msg("\n".join(OC.status_lines(caller)))
            return
        words = args.split()
        if words[0].lower() == "buy":
            name = " ".join(words[1:])
            if not name:
                caller.msg("Usage: overcap buy <skill>")
                return
            key = P.normalize(name)
            if key is None or not P.knows(caller, key):
                caller.msg("You do not know '%s'." % name[:24])
                return
            caller.msg(OC.buy_step(caller, key)[1])
            return
        key = P.normalize(args)
        if key is None or not P.knows(caller, key):
            caller.msg("You do not know '%s'." % args[:24])
            return
        caller.msg("\n".join(OC.status_lines(caller, key)))


def overcap_commands():
    return [CmdOvercap()]
