"""
Spectrum Vision commands: Ultraviolet Sight (uv) and Infrared Sight (ir).
"""

from evennia.commands.command import Command

from world import vision


class CmdUltraviolet(Command):
    """
    Toggle or train Ultraviolet Sight.

    Usage:
      uv [on | off | train]
      ultraviolet [on | off | train]
    """

    key = "uv"
    aliases = ["ultraviolet", "uvsight"]
    locks = "cmd:all()"
    help_category = "Perception"

    def func(self):
        arg = (self.args or "").strip().lower()
        if arg == "train":
            _, msg = vision.train_uv(self.caller)
            self.caller.msg(msg)
            return
        _, msg = vision.toggle_uv(self.caller, mode=arg or None)
        self.caller.msg(msg)


class CmdInfrared(Command):
    """
    Toggle or train Infrared Sight.

    Usage:
      ir [on | off | train]
      infrared [on | off | train]
    """

    key = "ir"
    aliases = ["infrared", "irsight"]
    locks = "cmd:all()"
    help_category = "Perception"

    def func(self):
        arg = (self.args or "").strip().lower()
        if arg == "train":
            _, msg = vision.train_ir(self.caller)
            self.caller.msg(msg)
            return
        _, msg = vision.toggle_ir(self.caller, mode=arg or None)
        self.caller.msg(msg)


def vision_commands():
    return [CmdUltraviolet(), CmdInfrared()]
