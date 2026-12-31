"""
Barbarian raid commands.

  raid                      status of any raid or occupation
  raid join town            fight for the town
  raid join raiders         fight for the raiders
  raid start <town>         (Builder) sound the horn for a raid now
  raid stop <town>          (Builder) end a raid or occupation
  raid tick                 (Builder) run one raid tick now
"""

from evennia import Command


def _is_builder(caller):
    if getattr(caller, "is_superuser", False):
        return True
    try:
        return bool(caller.check_permstring("Builder"))
    except Exception:
        return False


class CmdRaid(Command):
    """
    Barbarian longship raids on coastal towns.

    Usage:
      raid
      raid join town
      raid join raiders

    See also: help raid
    """

    key = "raid"
    aliases = ["raids"]
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        from world import barbarian_raids as BR

        caller = self.caller
        args = (self.args or "").strip().lower()
        if not args:
            caller.msg("\n".join(BR.status_lines(caller)))
            return
        parts = args.split()
        if parts[0] == "join":
            side = " ".join(parts[1:])
            if side in ("town", "towns", "defenders", "defend", "the town"):
                caller.msg(BR.join_side(caller, BR.SIDE_TOWN))
            elif side in ("raiders", "raider", "barbarians", "vikings", "the raiders"):
                caller.msg(BR.join_side(caller, BR.SIDE_RAIDERS))
            else:
                caller.msg("Join which side? Type raid join town, or raid join raiders.")
            return
        if parts[0] in ("start", "stop", "tick", "flood"):
            if not _is_builder(caller):
                caller.msg("Only builders can do that.")
                return
            scr = BR.ensure_raid_script()
            if parts[0] == "start":
                town = " ".join(parts[1:])
                if town and BR.resolve_town(town) is None:
                    caller.msg("No coastal town called '%s'. Towns: %s." % (
                        town, ", ".join(sorted(set(BR.DOCK_TOWNS.values())))))
                    return
                raid = BR.start_raid(BR.resolve_town(town) if town else None, script=scr)
                if raid is None:
                    caller.msg("No raid started. The town may be missing its dock, or a raid is already under way there.")
                    return
                caller.msg("Raid %s on %s: horn sounded, landing in %d seconds." % (
                    raid["id"], BR.town_name(raid["town"]), int(raid["land_at"] - raid["horn_at"])))
                return
            if parts[0] == "stop":
                town = BR.resolve_town(" ".join(parts[1:])) if len(parts) > 1 else None
                raids = BR._raids(scr)
                stopped = 0
                for raid in raids.values():
                    if raid.get("phase") in ("horn", "march") and (town is None or raid.get("town") == town):
                        for mob in BR._living(BR._warband_ids(raid)) + BR._living(raid.get("levy")):
                            mob.delete()
                        raid["phase"] = "done"
                        stopped += 1
                BR._save_raids(scr, raids)
                if town:
                    stopped += int(BR._clear_occupation(scr, town))
                caller.msg("Stopped %d raid or occupation." % stopped)
                return
            if parts[0] == "tick":
                BR.tick(script=scr)
                caller.msg("\n".join(BR.status_lines(caller)))
                return
            if parts[0] == "flood":
                caller.msg("The flood cleared %d occupations." % BR.on_great_flood())
                return
        caller.msg("Usage: raid, raid join town, raid join raiders.")


def raid_commands():
    return [CmdRaid()]
