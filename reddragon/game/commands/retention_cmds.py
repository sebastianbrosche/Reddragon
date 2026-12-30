"""
HOLM retention commands: explore, explorers, lfg, helper, who filters,
doublexp, session, prompt and screenreader.
"""

from evennia.commands.default.account import CmdWho as _BaseWho
from evennia.commands.default.account import CmdQuit as _BaseQuit

from commands.command import Command


def _char(cmd):
    caller = cmd.caller
    if getattr(caller, "account", None) is not None and hasattr(caller, "db") and hasattr(caller, "location"):
        if caller.__class__.__name__ != "Account":
            return caller
    puppet = getattr(cmd, "puppet", None)
    if puppet is not None:
        return puppet
    try:
        return cmd.session.get_puppet() if cmd.session else None
    except Exception:
        return None


class CmdExplore(Command):
    """
    Your Explorer Rank: unique rooms visited across Holm.

    Usage:
      explore

    Shows unique rooms visited, the share of the world explored,
    your explorer rank and the next milestone reward.
    """

    key = "explore"
    aliases = ["exploration", "explored", "explorerrank"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import explorer_rank

        caller = self.caller
        caller.msg(explorer_rank.explore_text(caller))
        # Keep the older per-area exploration report available underneath.
        try:
            from commands import wave3_commands as W
            from world import guild_mastery as GM

            W.record_visit(caller)
            s = GM.exploration_summary(W.mastery_state(caller))
            caller.msg("Areas: %d rooms discovered in %d area%s." % (
                s["rooms_discovered"], s["areas_visited"], "" if s["areas_visited"] == 1 else "s"))
        except Exception:
            pass


class CmdExplorers(Command):
    """
    Server-wide Explorer Rank leaderboard.

    Usage:
      explorers
    """

    key = "explorers"
    aliases = ["exploretop", "explorer rank"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import explorer_rank

        self.caller.msg(explorer_rank.leaderboard_text(self.caller))


class CmdLfg(Command):
    """
    Mark yourself as looking for a group.

    Usage:
      lfg [note]
      lfg off

    Example: lfg Gossamer Swamp L18
    Others find you with: who lfg
    """

    key = "lfg"
    aliases = ["lookingforgroup"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import session_summary as S

        self.caller.msg(S.set_lfg(self.caller, self.args))


class CmdHelper(Command):
    """
    Mark yourself as willing to help new players or parties.

    Usage:
      helper
      helper on | off

    Others find you with: who helper
    """

    key = "helper"
    aliases = ["helpers"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import session_summary as S

        self.caller.msg(S.set_helper(self.caller, self.args))


class CmdWho(_BaseWho):
    """
    list who is currently online

    Usage:
      who
      who lfg
      who helper
    """

    key = "who"
    aliases = ["doing"]

    def func(self):
        from world import session_summary as S

        arg = (self.args or "").strip().lower()
        if arg in ("lfg", "group", "looking"):
            self.msg(S.who_filtered("lfg"))
            return
        if arg in ("helper", "helpers", "help"):
            self.msg(S.who_filtered("helper"))
            return
        return super().func()


class CmdQuit(_BaseQuit):
    """
    quit the game

    Usage:
      quit

    Shows your session summary and a parting fortune.
    """

    key = "quit"

    def func(self):
        # The summary is shown by the unpuppet hook, so it also appears on logout.
        return super().func()


class CmdDoubleXp(Command):
    """
    Check the server-wide Double XP celebration.

    Usage:
      doublexp
    """

    key = "doublexp"
    aliases = ["double xp", "dxp"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import session_summary as S

        char = _char(self) or self.caller
        try:
            S.check_level_milestones(char)
        except Exception:
            pass
        self.caller.msg(S.double_xp_status())


class CmdSession(Command):
    """
    Your session summary so far.

    Usage:
      session
    """

    key = "session"
    aliases = ["sessionstatus", "session summary"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import session_summary as S

        char = _char(self) or self.caller
        self.caller.msg(S.session_summary(char))


class CmdPrompt(Command):
    """
    Show or toggle the status prompt with TNL% and zone safety.

    Usage:
      prompt
      prompt on | off

    Zone tags: [SAFE], [WILD], [PARTY], [LAIR].
    """

    key = "prompt"
    aliases = ["tnl"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import session_summary as S

        char = _char(self) or self.caller
        arg = (self.args or "").strip().lower()
        if arg == "on":
            char.db.retention_prompt = True
            char.msg("Status prompt on.")
        elif arg == "off":
            char.db.retention_prompt = False
            char.msg("Status prompt off.")
        char.msg(S.prompt_text(char), options={"send_prompt": False} if hasattr(char, "msg") else None)


class CmdScreenreader(Command):
    """
    Turn screen-reader mode on or off.

    Usage:
      screenreader on
      screenreader off
      screenreader

    Uses Evennia's native SCREENREADER session flag.
    """

    key = "screenreader"
    aliases = ["screen reader", "accessibility"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import session_summary as S

        session = self.session
        if session is None:
            self.caller.msg("Screen-reader mode needs an active connection.")
            return
        arg = (self.args or "").strip().lower()
        if arg in ("on", "yes", "1"):
            S.set_screenreader(session, True)
        elif arg in ("off", "no", "0"):
            S.set_screenreader(session, False)
        elif arg:
            self.caller.msg("Usage: screenreader on | off")
            return
        state = "on" if S.screenreader_state(session) else "off"
        self.caller.msg("Screen-reader mode is %s." % state)


def retention_commands():
    from world import session_summary as S

    S.install_hooks()
    return [CmdExplore(), CmdExplorers(), CmdLfg(), CmdHelper(), CmdWho(), CmdQuit(),
            CmdDoubleXp(), CmdSession(), CmdPrompt(), CmdScreenreader()]
