"""
Dawnweaver path commands for HOLM.

  dawnpath                       show your Dawnweaver paths
  dawnpath join <path>           join a path (Sun Mender, Vow Martyr, ...)
  dawnpath advance <path>        spend experience on the next path level
  dawnpath order [path]          show the unlock order of a path
  tip <player> <gold>            voluntary gold tip, often for a healer
  accept resurrection            accept a healer's offer to return from Hell
  decline resurrection           decline that offer

No em dashes or en dashes.
"""

from evennia import Command


class CmdDawnpath(Command):
    key = "dawnpath"
    aliases = ["dawnpaths", "paths of dawn"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        from world import dawnweaver as D

        D.install()
        char = self.caller
        args = (self.args or "").strip()
        if not args:
            char.msg(D.dawnpath_text(char))
            return
        parts = args.split(None, 1)
        verb = parts[0].lower()
        rest = parts[1] if len(parts) > 1 else ""
        if verb in ("join", "advance", "order"):
            if verb == "order" and not rest:
                guild = "Aegisweaver" if D.is_aegisweaver(char) and not D.is_dawnweaver(char) else "Dawnweaver"
                rows = D.base_unlocks(guild)
                char.msg("\n".join(["%s unlock order" % guild] + ["GL %d: %s" % (lvl, ab) for ab, lvl in rows]))
                return
            key = D.resolve_branch(rest)
            if key is None:
                char.msg("Which path? Type dawnpath to see them.")
                return
            if verb == "join":
                char.msg(D.join_branch(char, key))
            elif verb == "advance":
                char.msg(D.advance_branch(char, key))
            else:
                rows = D.BRANCH_ORDERS[key]
                char.msg("\n".join(["%s unlock order" % D.BRANCHES[key][0]] + ["Level %d: %s" % (lvl, ab) for ab, lvl in rows]))
            return
        char.msg("Usage: dawnpath, dawnpath join <path>, dawnpath advance <path>, dawnpath order [path]")


class CmdTip(Command):
    key = "tip"
    aliases = ["tip gold"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import dawnweaver as D

        self.caller.msg(D.tip(self.caller, self.args))


class CmdAcceptResurrection(Command):
    key = "accept resurrection"
    aliases = ["accept resurrect"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import dawnweaver as D

        msg = D.accept_resurrection(self.caller)
        if msg:
            self.caller.msg(msg)


class CmdDeclineResurrection(Command):
    key = "decline resurrection"
    aliases = ["decline resurrect"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        self.caller.db.dawn_res_offer = None
        self.caller.msg("You decline the offer of resurrection.")


def dawnweaver_commands():
    return [CmdDawnpath(), CmdTip(), CmdAcceptResurrection(), CmdDeclineResurrection()]
