"""
Wizard command that re-imports the Adventurer Guild in place.
"""

from evennia import Command


class CmdSyncWorld(Command):
    """
    Reload Adventurer Guild data without disconnecting players.

    Usage:
      @syncworld

    Updates rooms, descriptions, exits, items and NPCs in place.
    """

    key = "@syncworld"
    aliases = ["syncworld"]
    locks = "cmd:perm(Builder)"
    help_category = "Building"

    def func(self):
        from world.import_world import import_world

        stats = import_world()
        from world.equipment import sync_equipment

        eq = sync_equipment()
        self.caller.msg(
            "World synced in place. "
            f"Rooms updated {stats['rooms_updated']}, created {stats['rooms_created']}. "
            f"Objects updated {stats['objects_updated']}, created {stats['objects_created']}. "
            f"Starter items created {eq['created']}, on the guild floor {eq['on_floor']}."
        )
