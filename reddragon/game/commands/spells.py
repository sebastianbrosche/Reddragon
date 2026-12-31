"""
Spellcasting and classic profile commands for HOLM.

  spells                 list the spells you know, their SP cost and what they do
  cast <spell> [target]  cast a spell (spark, fire wave, minor heal, arcane light)
  finger [player]        a player's title, level, quests, kills and last seen
  xpwho                  online players ranked by level and experience
  ap                     adventure profile: level, HP, SP, gear, blessings, weight, quests, coins
"""

from evennia import Command

from world import spells


class CmdSpells(Command):
    """
    List the spells you know.

    Usage:
      spells
      spellbook
    """

    key = "spells"
    aliases = ["spellbook", "spell"]
    locks = "cmd:all()"
    help_category = "Magic"

    def func(self):
        self.caller.msg(spells.spells_text(self.caller))


class CmdCast(Command):
    """
    Cast a spell.

    Usage:
      cast <spell> [target]

    Examples:
      cast spark rat
      cast fire wave
      cast fire wave rat
      cast minor heal
      cast arcane light

    Spells, including healing spells, take two combat rounds to cast unless the spell is marked instant. Each round lasts three seconds, in or out of combat. You can chant only one spell at a time. Spell points are spent when the spell resolves. Being knocked out, fleeing, moving, or losing your target cancels the chant at no cost.
    Type spells to see every spell you know and its spell point cost. See also: help casting time, help quick chant.
    """

    key = "cast"
    aliases = []
    locks = "cmd:all()"
    help_category = "Magic"

    def func(self):
        try:
            from world import dawnweaver

            dawnweaver.install()
            if dawnweaver.handle_cast(self.caller, self.args):
                return
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        spells.cast(self.caller, self.args)


# ------------------------------------------------------------ profile views
QUESTS = [
    ("The Guild Hearth Errand", "quest_illium_status"),
    ("Watchman Bram's Street Bounty", "quest_bounty_status"),
    ("The Artisan's Trial", "quest_artisan_status"),
    ("The Sunken Cisterns", "quest_cisterns_status"),
]


def quests_completed(char):
    done = []
    for name, attr in QUESTS:
        if char.attributes.get(attr) == "complete":
            done.append(name)
    return done


def coins_text(char):
    try:
        from world.evennia_systems import silver

        s = silver(char)
    except Exception:
        s = int(char.db.silver or 0)
    return "%d silver, %d bronze" % (s, int(char.db.bronze or 0))


def carried_kg(char):
    from commands.equipment import item_weight
    from typeclasses.items import is_game_item

    return sum(item_weight(o) for o in char.contents if is_game_item(o))


def blessings_list(char):
    names = []
    try:
        from world import evennia_systems as sysmod

        handler = sysmod.buffs_of(char)
        view = handler.view(handler.visible)
        for key, (name, flavor) in view.items():
            buff = handler.get(key)
            left = buff.timeleft if buff else 0
            names.append("%s (%s left)" % (name, sysmod.minutes_text(left)))
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    if spells.light_active(char):
        mins = spells.light_minutes_left(char)
        names.append("Arcane Light (%d minute%s left)" % (mins, "" if mins == 1 else "s"))
    return names


def _fmt_time(dt):
    if dt is None:
        return "unknown"
    try:
        from zoneinfo import ZoneInfo

        dt = dt.astimezone(ZoneInfo("Europe/Lisbon"))
    except Exception:
        pass
    return dt.strftime("%a %d %b %Y %H:%M") + " Lisbon time"


def _ago(dt):
    from django.utils import timezone

    if dt is None:
        return ""
    secs = int((timezone.now() - dt).total_seconds())
    if secs < 60:
        return "just now"
    mins = secs // 60
    if mins < 60:
        return "%dm ago" % mins
    hours = mins // 60
    if hours < 48:
        return "%dh%dm ago" % (hours, mins % 60)
    return "%dd ago" % (hours // 24)


def online_players():
    from evennia.objects.models import ObjectDB

    found = []
    for obj in ObjectDB.objects.filter(db_account__isnull=False):
        try:
            if obj.sessions.count():
                found.append(obj)
        except Exception:
            pass
    return found


def find_player(name):
    from evennia.objects.models import ObjectDB

    name = (name or "").strip()
    chars = [o for o in ObjectDB.objects.filter(db_account__isnull=False)]
    exact = [o for o in chars if o.key.lower() == name.lower()]
    if exact:
        return exact[0]
    pre = [o for o in chars if o.key.lower().startswith(name.lower())]
    return pre[0] if len(pre) == 1 else None


class CmdFinger(Command):
    """
    Show a player's profile.

    Usage:
      finger
      finger <player>
    """

    key = "finger"
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import combat

        caller = self.caller
        name = self.args.strip()
        target = caller if not name or name.lower() in ("me", "self") else find_player(name)
        if target is None:
            caller.msg("No adventurer named %s is known in HOLM." % name)
            return
        combat.ensure_player_stats(target)
        spells.ensure_sp(target)
        online = bool(target.sessions.count())
        account = target.account
        last = getattr(account, "last_login", None) if account else None
        created = getattr(account, "date_created", None) if account else getattr(target, "db_date_created", None)
        if online:
            status = "Online now"
            if last:
                status += " (on since %s)" % _fmt_time(last)
        elif last:
            status = "Offline, last seen %s (%s)" % (_fmt_time(last), _ago(last))
        else:
            status = "Offline"
        done = quests_completed(target)
        bar = "#________________________________________________________________________#"
        rows = [
            ("Level", str(int(target.db.level))),
            ("Title", "%s the Adventurer" % target.key),
            ("Quests completed", "%d%s" % (len(done), (" (" + ", ".join(done) + ")") if done else "")),
            ("Kills", str(int(target.db.kills))),
            ("Experience", str(int(target.db.xp))),
            ("Hit Points", "%d (%d)" % (int(target.db.hp), int(target.db.max_hp))),
            ("Spell Points", "%d (%d)" % (int(target.db.sp), int(target.db.max_sp))),
            ("Coins", coins_text(target)),
            ("Carried weight", "%s kg" % _kg(carried_kg(target))),
            ("Status", status),
            ("Born on", _fmt_time(created)),
        ]
        from world import prestige

        extra = prestige.profile_lines(target)
        rows[1:1] = extra
        lines = ["%s the Adventurer" % target.key, bar]
        for label, value in rows:
            lines.append("%20s : %s" % (label, value))
        lines.append(bar)
        caller.msg("\n".join(lines))


def _kg(value):
    from commands.equipment import fmt_kg

    return fmt_kg(value)


class CmdXpWho(Command):
    """
    Show online players ranked by level and experience.

    Usage:
      xpwho
    """

    key = "xpwho"
    aliases = ["xp who"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import combat

        players = online_players()
        rows = []
        for p in players:
            combat.ensure_player_stats(p)
            from world import prestige

            prestige.ensure(p)
            tag = prestige.char_class(p)
            if prestige.prestige_rank(p):
                tag += ", " + prestige.prestige_label(p)
            rows.append((int(p.db.level), int(p.db.xp), p.key, int(p.db.kills), len(quests_completed(p)), tag))
        rows.sort(key=lambda r: (-r[0], -r[1], r[2].lower()))
        sep = "+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+=+="
        lines = ["         Adventurers online in HOLM, ranked by level and experience",
                 "%-18s %6s %12s %8s %8s  %s" % ("Name", "Level", "Experience", "Kills", "Quests", "Class"),
                 sep]
        for level, xp, name, kills, quests, tag in rows:
            lines.append("%-18s %6d %12s %8d %8d  %s" % (name[:18], level, "{:,}".format(xp), kills, quests, tag))
        if not rows:
            lines.append("No adventurers are online right now.")
        lines.append(sep)
        lines.append("%d adventurer%s online." % (len(rows), "" if len(rows) == 1 else "s"))
        self.caller.msg("\n".join(lines))


class CmdAdventureProfile(Command):
    """
    Show your adventure profile.

    Usage:
      ap
    """

    key = "ap"
    aliases = ["profile", "adventure"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import combat

        char = self.caller
        combat.ensure_player_stats(char)
        spells.ensure_sp(char)
        bar = "-" * 75
        done = quests_completed(char)
        bless = blessings_list(char)
        full = combat.fullness_text(char) or "Hungry"
        from world import prestige

        prestige.ensure(char)
        lines = [bar,
                 "ADVENTURE PROFILE OF %s THE ADVENTURER" % char.key.upper(),
                 bar,
                 "Class          : %-12s Prestige       : %s" % (
                     prestige.char_class(char), prestige.prestige_label(char) or "none"),
                 "Level          : %-12d Experience     : %d" % (int(char.db.level), int(char.db.xp)),
                 "Hit Points     : %-12s Spell Points   : %d (%d)" % (
                     "%d (%d)" % (int(char.db.hp), int(char.db.max_hp)), int(char.db.sp), int(char.db.max_sp)),
                 "Weapon bonus   : %-12d Armor absorb   : %d" % (combat.weapon_bonus(char), combat.armor_reduction(char)),
                 "Carried weight : %-12s Fullness       : %s" % ("%s kg" % _kg(carried_kg(char)), full),
                 "Quests done    : %-12d Kills          : %d" % (len(done), int(char.db.kills)),
                 "Coins          : %s" % coins_text(char),
                 "Blessings      : %s" % (", ".join(bless) if bless else "none"),
                 "Legacies       : %s" % prestige.legacy_summary(char),
                 bar]
        char.msg("\n".join(lines))


def spell_commands():
    return [CmdSpells(), CmdCast(), CmdFinger(), CmdAdventureProfile()]
