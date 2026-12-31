"""
Wizard command that builds or updates Valenholm in place.
"""

from evennia import Command


class CmdSyncIllium(Command):
    """
    Build or update Valenholm without disconnecting players.

    Usage:
      @syncvalenholm

    Creates or updates the city streets, landmarks, link to the
    Adventurers' Guild, decorations and guards. Safe to run repeatedly.
    """

    key = "@syncvalenholm"
    aliases = ["syncvalenholm", "@syncillium", "syncillium"]
    locks = "cmd:perm(Builder)"
    help_category = "Building"

    def func(self):
        from world.illium import sync_illium

        stats = sync_illium()
        # The city sync rewrites room descriptions, so restore the cistern
        # entrance text and the named venue folk afterwards.
        try:
            from world.evennia_systems import setup_systems

            setup_systems()
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        try:
            from world.areas.loader import spawn_wave1_areas

            spawn_wave1_areas()
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        self.caller.msg(
            "Valenholm synced. Rooms created %d, updated %d. Exits created %d, updated %d. "
            "NPCs created %d, updated %d. Decor created %d, updated %d. Guild linked: %s."
            % (
                stats["rooms_created"], stats["rooms_updated"],
                stats["exits_created"], stats["exits_updated"],
                stats["npcs_created"], stats["npcs_updated"],
                stats["decor_created"], stats["decor_updated"],
                stats.get("guild_linked"),
            )
        )
