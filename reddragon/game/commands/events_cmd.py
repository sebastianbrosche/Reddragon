"""
Player and admin commands for HOLM Global Events and the Grand Ticket Lottery.

Commands:
  events                   - Show active global event, timer, and lottery jackpot
  events trigger [name]    - (Admin/Builder) Trigger a global event immediately
  events interval <sec>    - (Admin/Builder) Set seconds between global events
  events clear             - (Admin/Builder) End the active timed global event
  lottery                  - Show Grand Ticket Lottery jackpot and your tickets
  lottery status           - Same as lottery
  lottery buy [count]      - Buy lottery tickets with gold
"""

from commands.command import Command
from world import global_events as GE


def _is_staff(caller):
    if getattr(caller, "is_superuser", False):
        return True
    try:
        if caller.check_permstring("Builder") or caller.check_permstring("Admin"):
            return True
    except Exception:
        pass
    acc = getattr(caller, "account", None)
    if acc is not None:
        if getattr(acc, "is_superuser", False):
            return True
        try:
            if acc.check_permstring("Builder") or acc.check_permstring("Admin"):
                return True
        except Exception:
            pass
    return False


def _fmt_secs(secs):
    if secs is None:
        return "soon"
    secs = max(0, int(secs))
    m, s = divmod(secs, 60)
    if m:
        return "%dm %02ds" % (m, s)
    return "%ds" % s


class CmdEvents(Command):
    """
    View active global realm events and schedule.

    Usage:
      events
      events trigger [event_name]   (staff)
      events interval <seconds>     (staff)
      events clear                  (staff)
    """

    key = "events"
    aliases = ["event", "gevent"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        args = (self.args or "").strip()
        if args:
            parts = args.split()
            sub = parts[0].lower()
            if sub in ("trigger", "run", "start"):
                if not _is_staff(caller):
                    caller.msg("Only staff can trigger global events.")
                    return
                ev_key = parts[1].lower() if len(parts) > 1 else None
                try:
                    res = GE.trigger_event(ev_key)
                except ValueError as err:
                    caller.msg(str(err))
                    return
                caller.msg("Triggered global event: %s." % res.get("name", res.get("key")))
                return
            if sub == "interval":
                if not _is_staff(caller):
                    caller.msg("Only staff can change the global event interval.")
                    return
                if len(parts) < 2:
                    caller.msg("Usage: events interval <seconds>")
                    return
                try:
                    secs = GE.set_event_interval(int(parts[1]))
                except (TypeError, ValueError):
                    caller.msg("Interval must be a whole number of seconds.")
                    return
                caller.msg("Global event interval set to %d seconds (%s)." % (secs, _fmt_secs(secs)))
                return
            if sub in ("clear", "stop", "end"):
                if not _is_staff(caller):
                    caller.msg("Only staff can end an active global event.")
                    return
                prev = GE.expire_active_event(announce=True)
                if prev:
                    caller.msg("Ended active global event: %s." % prev.get("name", prev.get("key")))
                else:
                    caller.msg("No timed global event is currently active.")
                return

        st = GE.get_event_status()
        lines = ["=== Global Events ==="]
        active = st["active"]
        if active:
            lines.append("Active: |Y%s|n (%s left)" % (active["name"], _fmt_secs(active.get("remaining", 0))))
            if active.get("summary"):
                lines.append("Effect: %s" % active["summary"])
        else:
            lines.append("Active: None right now.")
        lines.append("Schedule: Every %s (next event in %s)" % (_fmt_secs(st["interval"]), _fmt_secs(st["next_in"])))
        lotto = st["lottery"]
        lines.append(
            "Grand Lottery Pot: |Y%s gold|n (%d tickets sold, %d gold each)"
            % (format(lotto["pot"], ","), lotto["total_tickets"], lotto["ticket_price"])
        )
        if st["history"]:
            recent = ", ".join(h["name"] for h in st["history"][:4])
            lines.append("Recent: %s" % recent)
        lines.append("Events pool: %s" % ", ".join(GE.EVENT_KEYS))
        caller.msg("\n".join(lines))


class CmdLottery(Command):
    """
    Check or enter the Grand Ticket Lottery.

    Usage:
      lottery
      lottery status
      lottery buy [count]
    """

    key = "lottery"
    aliases = ["lotto"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        args = (self.args or "").strip()
        parts = args.split() if args else []
        if parts and parts[0].lower() == "buy":
            qty = 1
            if len(parts) > 1:
                try:
                    qty = int(parts[1])
                except ValueError:
                    caller.msg("Usage: lottery buy [count]")
                    return
            res = GE.buy_lottery_tickets(caller, count=qty)
            if not res.get("ok"):
                caller.msg(res.get("error", "Could not buy lottery tickets."))
                return
            caller.msg(
                "You buy %d lottery ticket%s for %s gold. "
                "You now hold %d of %d tickets in a |Y%s gold|n jackpot."
                % (
                    res["count"],
                    "" if res["count"] == 1 else "s",
                    format(res["cost"], ","),
                    res["player_tickets"],
                    res["total_tickets"],
                    format(res["pot"], ","),
                )
            )
            return

        st = GE.get_lottery_status(caller)
        lines = [
            "=== Grand Ticket Lottery ===",
            "Current Jackpot: |Y%s gold|n" % format(st["pot"], ","),
            "Ticket Price: %s gold (buy with 'lottery buy [count]')" % format(st["ticket_price"], ","),
            "Tickets Sold: %d (yours: %d)" % (st["total_tickets"], st["player_tickets"]),
        ]
        lw = st.get("last_winner")
        if lw:
            lines.append(
                "Last Winner: %s won |Y%s gold|n (%d tickets sold)"
                % (lw.get("char_key", "Unknown"), format(int(lw.get("pot", 0)), ","), int(lw.get("tickets_sold", 0)))
            )
        caller.msg("\n".join(lines))


def events_commands():
    return [CmdEvents(), CmdLottery()]
