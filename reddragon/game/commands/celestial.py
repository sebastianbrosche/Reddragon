"""
Sky reading command for Reddragon.

  sky        read the live sky: time of day, stars, the three moons and their phases
  moons      alias of sky
  stars      alias of sky
  cosmos     alias of sky
"""

from evennia.commands.command import Command

from world import celestial


class CmdSky(Command):
    """
    Read the heavens over Reddragon.

    Usage:
      sky
      moons
      stars
      cosmos

    Shows the time of day, whether the stars are visible, the phases of the
    Silver, Crimson and Umbral Moons, any conjunction or eclipse, and the
    celestial spell power currently granted to Cosmologists and Druids.
    """

    key = "sky"
    aliases = ["moons", "stars", "cosmos", "moon", "heavens"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        self.caller.msg(celestial.sky_text(self.caller))


def celestial_commands():
    return [CmdSky()]
