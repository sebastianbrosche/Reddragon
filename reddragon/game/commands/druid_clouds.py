"""
Druid 3-Cloud commands: cloud / summon <thunderhead | squall | acid mist>.
"""

from evennia.commands.command import Command

from world import druid_clouds


class CmdCloud(Command):
    """
    Summon a Druid weather cloud over the current room.

    Usage:
      cloud thunderhead      (+40% lightning damage, +1 arc target, 90s)
      cloud squall           (soaks ground for 90s, -25% fire, douses burning)
      cloud acid mist        (+20% physical damage taken by foes, explodes on fire, 60s)
      summon <cloud>         (alias)
    """

    key = "cloud"
    aliases = ["summon"]
    locks = "cmd:all()"
    help_category = "Magic"

    def func(self):
        arg = (self.args or "").strip()
        if not arg:
            active = druid_clouds.get_active_cloud(self.caller.location)
            status = (
                "Active cloud here: |w%s|n." % active["name"]
                if active
                else "No weather cloud is active here."
            )
            self.caller.msg(
                status + "\nUsage: |wcloud thunderhead|n | |wcloud squall|n | |wcloud acid mist|n"
            )
            return
        ok, msg = druid_clouds.summon_cloud(self.caller, arg)
        self.caller.msg(msg)


def druid_cloud_commands():
    return [CmdCloud()]
