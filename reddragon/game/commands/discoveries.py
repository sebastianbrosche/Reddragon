"""
Investigate command for hidden world discoveries in HOLM.
"""

from evennia.commands.default.muxcommand import MuxCommand


class CmdInvestigate(MuxCommand):
    """
    Search your current room for hidden shrines, caches, or world secrets.

    Usage:
      investigate
      investigate log
    """

    key = "investigate"
    aliases = ["discoveries"]
    locks = "cmd:all()"
    help_category = "Exploration"

    def func(self):
        from world import discoveries
        arg = (self.args or "").strip().lower()
        if arg in ("log", "list", "board") or self.cmdstring.lower() == "discoveries":
            self.caller.msg(discoveries.render_discovery_log())
            return
        res = discoveries.investigate_room(self.caller)
        self.caller.msg(res["message"])
        try:
            from world import guild_reveal
            for line in guild_reveal.check_discovery(self.caller):
                self.caller.msg(line)
        except Exception:
            pass


def discovery_commands():
    return [CmdInvestigate()]
