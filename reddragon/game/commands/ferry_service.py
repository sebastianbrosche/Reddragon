"""
Schedule command for the HOLM island ferries.

  schedule      at a ferry dock or on a ferry deck
  timetable     alias

The existing ferry and sail commands show the same timetable when
typed without a destination at a dock.

Zero em dashes or en dashes.
"""

from evennia import Command


class CmdFerrySchedule(Command):
    """
    Show when the next ferry leaves.

    Usage:
      schedule
      timetable

    Stand at a ferry dock or on a ferry deck.
    """

    key = "schedule"
    aliases = ["timetable", "ferries"]
    locks = "cmd:all()"
    help_category = "Travel"

    def func(self):
        from world import ferry_service

        room = self.caller.location
        lines = ferry_service.schedule_lines(room)
        if lines == ["There is no ferry dock here."]:
            lines = [
                "There is no ferry dock here.",
                "Ferry docks line the Valenholm harbour and the south road.",
            ]
        self.caller.msg("\n".join(lines))
