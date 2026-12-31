"""
Tracking counterplay commands for HOLM.

  cover tracks        weaken your scent trail (alias: hide tracks)
  false trail         lay prints that lead hunters the wrong way
  pass without trace  leave no scent for a while

No em dashes or en dashes.
"""

from evennia import Command


class _TrackCmd(Command):
    locks = "cmd:all()"
    help_category = "Guilds"
    skill = ""

    def func(self):
        from world import tracking

        self.caller.msg(tracking.use_skill(self.caller, self.skill))


class CmdCoverTracks(_TrackCmd):
    """Weaken your scent trail. Usage: cover tracks"""

    key = "cover tracks"
    aliases = ["hide tracks", "covertracks"]
    skill = "cover tracks"


class CmdFalseTrail(_TrackCmd):
    """Lay a false trail for hunters. Usage: false trail"""

    key = "false trail"
    aliases = ["falsetrail"]
    skill = "false trail"


class CmdPassWithoutTrace(_TrackCmd):
    """Leave no scent for a while. Usage: pass without trace"""

    key = "pass without trace"
    aliases = ["passwithouttrace"]
    skill = "pass without trace"


def tracking_commands():
    return [CmdCoverTracks(), CmdFalseTrail(), CmdPassWithoutTrace()]
