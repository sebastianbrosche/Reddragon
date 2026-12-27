"""
World event commands for HOLM.

  events                       live public events, sky and tide eligibility, quest hooks
  events trigger <key> [force] builders: start an event from the pool
  events clear                 builders: end every live event
"""

from evennia.commands.command import Command

from world import world_events as WE


def _is_builder(caller):
    if (caller.key or "").lower() == "builder":
        return True
    try:
        return caller.locks.check_lockstring(caller, "perm(Builder)")
    except Exception:
        return False


class CmdEvents(Command):
    """
    See which world events are live on the holm.

    Usage:
      events
      events trigger <event> [force]   (builders only)
      events clear                     (builders only)

    Shows live public events, whether storms, tides, the Blood Moon or night
    make each kind of event eligible, the event-bound quests on offer, and the
    standing quests that are always available. Hidden events stay hidden until
    you discover them.
    """

    key = "events"
    aliases = ["worldevents", "event"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        builder = _is_builder(caller)
        args = self.args.strip()
        if not args:
            caller.msg(WE.events_text(caller, builder=builder))
            return
        parts = args.split(None, 1)
        verb = parts[0].lower()
        rest = parts[1].strip() if len(parts) > 1 else ""
        if verb in ("trigger", "start", "clear", "stop"):
            if not builder:
                caller.msg("Only builders may start or clear world events.")
                return
        if verb == "clear" or verb == "stop":
            n = WE.clear_events()
            caller.msg("Cleared %d live world event%s. The holm settles." % (n, "" if n == 1 else "s"))
            return
        if verb in ("trigger", "start"):
            force = False
            if rest.lower().endswith(" force"):
                force = True
                rest = rest[:-6].strip()
            key = WE.find_event(rest)
            if not key:
                caller.msg("Which event? Pool: %s" % ", ".join(WE.EVENT_ORDER))
                return
            ok, msg = WE.start_event(key, force=force)
            caller.msg(msg)
            caller.msg(WE.events_text(caller, builder=builder))
            return
        caller.msg("Usage: events" + (", events trigger <event> [force], events clear" if builder else ""))


def event_commands():
    return [CmdEvents()]
