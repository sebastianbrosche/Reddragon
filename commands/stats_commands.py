"""
Classic Islands of Myth statistics commands for HOLM: la, xpwho, summary.
"""

from evennia.commands.command import Command


def _online_players():
    from evennia.objects.models import ObjectDB

    found = []
    for obj in ObjectDB.objects.filter(db_account__isnull=False):
        try:
            if obj.sessions.count():
                found.append(obj)
        except Exception:
            pass
    return found


def _is_character(obj):
    try:
        if getattr(obj, "has_account", False):
            return True
        return obj.is_typeclass("typeclasses.characters.Character", exact=False)
    except Exception:
        return False


class CmdLookAt(Command):
    """
    Look closely at yourself or another adventurer.

    Usage:
      la
      la me
      la <adventurer>
      lookat <target>

    Shows the classic character sheet: race, bio, worn and wielded gear,
    scars, clan tattoo and health. For anything that is not a character,
    la works like look.
    """

    key = "la"
    aliases = ["lookat"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import player_stats

        caller = self.caller
        args = (self.args or "").strip()
        if args.lower().startswith("at "):
            args = args[3:].strip()
        if not args or args.lower() in ("me", "self"):
            caller.msg(player_stats.format_la(caller))
            return
        from commands.look import find_target

        target, error = find_target(caller, args)
        if error:
            caller.msg(error)
            return
        if not target:
            caller.msg("There is no %s here." % args)
            return
        is_npc = (
            target.is_typeclass("typeclasses.cityfolk.CityNPC", exact=False)
            or bool(getattr(target.db, "guild_master_for", None))
            or bool(getattr(target.db, "sub_guild_master", None))
            or bool(getattr(target.db, "hell_npc", None))
        )
        if _is_character(target) and not getattr(target.db, "is_monster", False) and not is_npc:
            caller.msg(player_stats.format_la(target))
            return
        try:
            desc = caller.at_look(target)
        except Exception:
            desc = target.return_appearance(caller)
        caller.msg(text=(desc, {"type": "look"}))


class CmdXpWhoStats(Command):
    """
    Show experience earned by online adventurers over the last 2 hours.

    Usage:
      xpwho
    """

    key = "xpwho"
    aliases = ["xp who"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import player_stats

        self.caller.msg(player_stats.format_xpwho(_online_players()))


class CmdSummary(Command):
    """
    Show your combat statistics for this session and for your whole life.

    Usage:
      summary
    """

    key = "summary"
    aliases = ["combatstats"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import player_stats

        self.caller.msg(player_stats.format_summary(self.caller))


def stats_commands():
    return [CmdLookAt(), CmdXpWhoStats(), CmdSummary()]
