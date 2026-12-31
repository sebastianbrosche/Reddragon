"""
unlearn command for the XP refund perk (world/xp_refund.py).

No em dashes or en dashes.
"""

from evennia import Command


class CmdUnlearn(Command):
    """
    Take back most of the XP you spent on a skill or spell you no longer use.

    Wayfarers learn this at Guild Level 10. Mages and Heathens learn it at
    Guild Level 12. You get 75 percent of the XP back, gold tuition stays
    spent, and you can do it once every 7 days.

    Usage:
      unlearn
      unlearn <skill or spell>
      unlearn <skill or spell> confirm
    """

    key = "unlearn"
    aliases = ["refund xp", "untrain"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        from world import xp_refund as XR

        caller = self.caller
        args = " ".join((self.args or "").split())
        if not args:
            caller.msg(XR.status_text(caller))
            return
        confirm = False
        low = args.lower()
        if low.endswith(" confirm") or low.endswith(" yes"):
            confirm = True
            args = args.rsplit(" ", 1)[0]
        key = XR.resolve(caller, args)
        q = XR.quote(caller, key)
        if not q["ok"]:
            caller.msg(q["message"])
            return
        if not confirm:
            caller.msg(
                "Unlearn %s: %d%% -> %d%%\n"
                "You spent %d XP on it. You get %d XP back (75%%).\n"
                "Gold tuition is not refunded. Next unlearn in 7 days.\n"
                "Type: unlearn %s confirm"
                % (key, q["before"], q["after"], q["spent"], q["refund"], key)
            )
            return
        res = XR.apply(caller, key)
        if not res["ok"]:
            caller.msg(res["message"])
            return
        caller.msg(
            "%s\n%s: %d%% -> %d%%. %d XP returned.\nYou now have %d XP."
            % (res["line"], key, res["before"], res["after"], res["refund"], int(caller.db.xp or 0))
        )


def unlearn_commands():
    return [CmdUnlearn()]
