"""Overcap mastery command: ceilings above 100% at your own Guild Master."""

from evennia.commands.default.muxcommand import MuxCommand


class CmdOvercap(MuxCommand):
    """
    Show or raise skill ceilings above 100% at your Guild Master.

    Usage:
      overcap
      overcap <skill or spell>
      overcap train <skill or spell> [amount|max]
      overcap buy <skill or spell>
      overcap deed <skill or spell>
      overcap finish <skill or spell>
      overcap progress <skill or spell>

    Visit the Guild Master in the hall of the guild that teaches your
    skill or spell. You can train past 100% there.
    """

    key = "overcap"
    aliases = ["overcaps"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import overcap_play as OC
        from world import prestige as P
        from world import guild_master_training as MT

        caller = self.caller
        P.ensure(caller)
        args = (self.args or "").strip()
        if not args:
            caller.msg(chr(10).join(OC.status_lines(caller)))
            return
        words = args.split()
        verb = words[0].lower()
        actions = ("buy", "deed", "trial", "finish", "claim", "progress", "status", "train", "study")
        name = " ".join(words[1:]) if verb in actions else args
        if not name:
            caller.msg("Usage: overcap %s <skill or spell>" % verb)
            return
        if verb in ("train", "study"):
            from commands.prestige import CmdTrain, _parse_train
            skill, _amount = _parse_train(name)
            key = P.normalize(skill)
            if key is None or not P.knows(caller, key):
                caller.msg("You do not know '%s'." % str(skill or "")[:24])
                return
            ok, why = MT.location_check(caller, key)
            if not ok:
                caller.msg(why)
                return
            cmd = CmdTrain()
            cmd.caller = caller
            cmd.args = name
            cmd.cmdstring = "train"
            cmd.func()
            return
        key = P.normalize(name)
        if key is None or not P.knows(caller, key):
            caller.msg("You do not know '%s'." % name[:24])
            return
        if verb in actions:
            caller.msg(OC.do_action(caller, verb, key))
            return
        caller.msg(chr(10).join(OC.status_lines(caller, key)))


def overcap_commands():
    return [CmdOvercap()]
