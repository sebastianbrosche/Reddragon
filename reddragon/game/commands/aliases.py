"""
Classic LPMud custom command aliases for Reddragon.

  command                      list your aliases
  command <alias> <expansion>  create or change an alias
  command <alias>              remove an alias
  uncommand <alias>            remove an alias

Aliases are stored on the character in db.custom_commands. The command
parser expands them before matching, so 'command zz look at' makes
'zz exp plaque' run 'look at exp plaque'. Use $* in the expansion to place
the extra words, otherwise they are added at the end.
"""

from evennia import Command

PROTECTED = {"command", "uncommand"}


def get_aliases(character):
    data = character.db.custom_commands if character else None
    return dict(data) if data else {}


def set_aliases(character, data):
    character.db.custom_commands = dict(data)


def owner_character(caller):
    """Aliases live on the character. Accept an account caller too."""
    if hasattr(caller, "db") and caller.__class__.__name__ != "AccountDB" and hasattr(caller, "location"):
        return caller
    char = getattr(caller, "character", None)
    return char or caller


class CmdCommandAlias(Command):
    """
    Define your own command aliases.

    Usage:
      command
      command <alias> <expansion>
      command <alias>

    Examples:
      command zz look at      then 'zz exp plaque' runs 'look at exp plaque'
      command k kill
      command zz              removes the alias zz
    """

    key = "command"
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = owner_character(self.caller)
        args = self.args.strip()
        aliases = get_aliases(caller)
        if not args:
            if not aliases:
                caller.msg("You have no custom commands defined.")
                return
            lines = ["Your custom commands:"]
            for name in sorted(aliases):
                lines.append("  %-12s %s" % (name, aliases[name]))
            caller.msg("\n".join(lines))
            return
        parts = args.split(None, 1)
        alias = parts[0].lower()
        if len(parts) == 1:
            if alias in aliases:
                del aliases[alias]
                set_aliases(caller, aliases)
                caller.msg("Removed custom command '%s'." % alias)
            else:
                caller.msg("You have no custom command '%s'." % alias)
            return
        expansion = parts[1].strip()
        if alias in PROTECTED:
            caller.msg("You cannot redefine '%s'." % alias)
            return
        if not expansion:
            caller.msg("Usage: command <alias> <expansion>")
            return
        existed = alias in aliases
        aliases[alias] = expansion
        set_aliases(caller, aliases)
        caller.msg("%s custom command '%s' as '%s'." % ("Changed" if existed else "Added", alias, expansion))


class CmdUncommand(Command):
    """
    Remove a custom command alias.

    Usage:
      uncommand <alias>
    """

    key = "uncommand"
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = owner_character(self.caller)
        alias = self.args.strip().lower()
        if not alias:
            caller.msg("Usage: uncommand <alias>")
            return
        aliases = get_aliases(caller)
        if alias not in aliases:
            caller.msg("You have no custom command '%s'." % alias)
            return
        del aliases[alias]
        set_aliases(caller, aliases)
        caller.msg("Removed custom command '%s'." % alias)


def expand_alias(character, raw_string, depth=0):
    """Expand a leading custom alias. Returns the expanded string."""
    if depth > 10 or not raw_string or character is None:
        return raw_string
    stripped = raw_string.strip()
    if not stripped:
        return raw_string
    parts = stripped.split(None, 1)
    word = parts[0].lower()
    if word in PROTECTED:
        return raw_string
    try:
        aliases = get_aliases(character)
    except Exception:
        return raw_string
    if word not in aliases:
        return raw_string
    expansion = aliases[word]
    rest = parts[1].strip() if len(parts) > 1 else ""
    if "$*" in expansion:
        result = expansion.replace("$*", rest)
    elif rest:
        result = expansion + " " + rest
    else:
        result = expansion
    result = " ".join(result.split())
    return expand_alias(character, result, depth + 1)
