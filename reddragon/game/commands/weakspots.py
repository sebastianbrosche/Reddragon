"""
Commands for Infrared Weak-Spot Scanning and Aimed Strikes (Wave F).
"""

from evennia.commands.command import Command
from world import weakspots


class CmdAimWeakspot(Command):
    """
    Aim your combat strikes at a specific vulnerable body part.

    Usage:
      aim <body part>
      aim clear
      target <body part>
    """

    key = "aim"
    aliases = ["target"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        arg = (self.args or "").strip()
        if not arg:
            cur = weakspots.get_aim(self.caller)
            if cur:
                self.caller.msg("Currently aiming at: |w%s|n (use 'aim clear' to stop)." % cur)
            else:
                self.caller.msg("Usage: aim <body part>  (e.g. aim belly, aim throat, aim clear)")
            return
        ok, msg = weakspots.set_aim(self.caller, arg)
        self.caller.msg(msg)


class CmdScanWeakspot(Command):
    """
    Scan a monster with Infrared + Witch/Psychic sight to reveal overheated weak spots.

    Usage:
      scan <monster>
      weakspot <monster>
    """

    key = "scan"
    aliases = ["weakspot"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        arg = (self.args or "").strip()
        if not arg:
            self.caller.msg("Scan whom? Usage: scan <monster>")
            return
        target = self.caller.search(arg, location=self.caller.location)
        if not target:
            return
        if not weakspots.can_sense_weakspot(self.caller):
            self.caller.msg(
                "You need active Infrared Sight ('ir on') and Witch/Psychic weak-spot attunement "
                "(Coven of Mind, Bloodmancer, or trained weakspot_sense) to read overheated seams."
            )
            return
        line = weakspots.inspect_weakspot_line(target, self.caller)
        if not line:
            self.caller.msg("%s shows no readable living heat signature." % target.key)
            return
        self.caller.msg(line)


def weakspot_commands():
    return [CmdAimWeakspot(), CmdScanWeakspot()]
