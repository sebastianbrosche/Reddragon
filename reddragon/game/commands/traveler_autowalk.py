"""
Travelers' Guild AFK autowalk command (guild level 10).

  autowalk <area>          start
  autowalk <area> <secs>   start with a pause between rooms
  autowalk wait <secs>     set the pause between rooms
  autowalk stop            stop
  autowalk status          status
  autowalk areas           areas cleared by hand
"""

from evennia import Command


class CmdTravelerAutowalk(Command):
    """
    Travelers' Guild idle autowalk (guild level 10).

    Usage:
      autowalk <area>
      autowalk <area> <seconds>
      autowalk wait <seconds>
      autowalk stop
      autowalk status
      autowalk areas
    """

    key = "autowalk"
    aliases = ["aw"]
    locks = "cmd:all()"
    help_category = "Travel"

    def func(self):
        from world import traveler_autowalk as TA

        char = self.caller
        args = (self.args or "").strip()
        low = args.lower()
        if not args or low == "status":
            char.msg(TA.status(char))
            return
        if low in ("stop", "off", "end"):
            if TA.is_active(char):
                TA.stop(char, "stop")
            else:
                char.msg("Autowalk is not running.")
            return
        if low in ("areas", "list"):
            from world import newbie_rotation as nr
            cleared = TA.cleared_areas(char)
            if not cleared:
                char.msg("You have not cleared any area by hand yet.")
                return
            cleared = [aid for aid in cleared if nr.is_open(aid)]
            if not cleared:
                char.msg("None of your cleared areas is open now.")
                return
            lines = ["Cleared by hand:"]
            for aid in cleared:
                lines.append("  " + TA.area_name(aid))
            lines.append("Start: autowalk <area>")
            char.msg("\n".join(lines))
            return
        parts = args.split()
        if parts[0].lower() == "wait":
            if len(parts) < 2 or not parts[1].isdigit():
                char.msg("Usage: autowalk wait <seconds> (%d to %d)." % (TA.MIN_WAIT, TA.MAX_WAIT))
                return
            secs = int(parts[1])
            if secs < TA.MIN_WAIT or secs > TA.MAX_WAIT:
                char.msg("Pick a pause from %d to %d seconds." % (TA.MIN_WAIT, TA.MAX_WAIT))
                return
            TA.set_wait(char, secs)
            char.msg("Autowalk pause between rooms: %d seconds." % secs)
            return
        wait = None
        if len(parts) > 1 and parts[-1].isdigit():
            wait = int(parts[-1])
            parts = parts[:-1]
            if wait < TA.MIN_WAIT or wait > TA.MAX_WAIT:
                char.msg("Pick a pause from %d to %d seconds." % (TA.MIN_WAIT, TA.MAX_WAIT))
                return
        TA.start(char, " ".join(parts), wait=wait)
