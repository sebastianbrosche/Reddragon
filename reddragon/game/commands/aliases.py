"""
Personal player command shortcuts (command / alias / unalias) for HOLM.

  command                      list saved shortcuts (<= 36 cols)
  command <name> <expansion>   create or update a shortcut
  alias <name> = <expansion>   create or update a shortcut
  alias <name> <expansion>     create or update a shortcut
  command delete <name>        remove a shortcut (also remove / -d)
  command <name>               remove a shortcut
  unalias <name>               remove a shortcut (also uncommand)
  command clear                wipe all saved shortcuts

Shortcuts persist on char.db.player_aliases (kept in sync with legacy
db.custom_commands). Supports $* and $1/$2 placeholders, automatic trailing
argument forwarding, optional ';' chaining, and depth-1 recursion safety.
"""

import re
from evennia import Command

PROTECTED = {"command", "alias", "unalias", "uncommand"}
_PLACEHOLDER_RE = re.compile(r"\$([1-9])")


def get_aliases(character):
    if character is None:
        return {}
    merged = {}
    legacy = getattr(character.db, "custom_commands", None)
    if legacy:
        merged.update(dict(legacy))
    primary = getattr(character.db, "player_aliases", None)
    if primary:
        merged.update(dict(primary))
    return merged


def set_aliases(character, data):
    clean = dict(data)
    character.db.player_aliases = clean
    character.db.custom_commands = dict(clean)


def owner_character(caller):
    """Shortcuts live on the character. Accept an account caller too."""
    if hasattr(caller, "db") and caller.__class__.__name__ != "AccountDB" and hasattr(caller, "location"):
        return caller
    char = getattr(caller, "character", None)
    return char or caller


def _format_alias_list(aliases):
    if not aliases:
        return "You have no shortcuts defined."
    lines = ["|cYour command shortcuts:|n"]
    for name in sorted(aliases):
        exp = aliases[name]
        row = "  %-8s -> %s" % (name, exp)
        if len(row) > 36:
            row = "  %s -> %s" % (name, exp)
        if len(row) > 36:
            row = row[:33] + "..."
        lines.append(row)
    return "\n".join(lines)


class CmdCommandAlias(Command):
    """
    Define personal command shortcuts.

    Usage:
      command
      command <shortcut> <expansion>
      alias <shortcut> = <expansion>
      command delete <shortcut>
      command clear

    Examples:
      command ka kill all
      command k kill
      command heal sit;rest
    """

    key = "command"
    aliases = ["alias"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = owner_character(self.caller)
        args = (self.args or "").strip()
        aliases = get_aliases(caller)
        if not args:
            caller.msg(_format_alias_list(aliases))
            return

        low_args = args.lower()
        if low_args == "clear":
            set_aliases(caller, {})
            caller.msg("Cleared all command shortcuts.")
            return

        parts = args.split(None, 1)
        head = parts[0].lower()

        if head in ("delete", "remove", "-d"):
            if len(parts) < 2 or not parts[1].strip():
                caller.msg("Usage: command delete <shortcut>")
                return
            target = parts[1].strip().split()[0].lower()
            if target in aliases:
                del aliases[target]
                set_aliases(caller, aliases)
                caller.msg("Removed shortcut '%s'." % target)
            else:
                caller.msg("You have no shortcut '%s'." % target)
            return

        # Support 'alias name = expansion' syntax cleanly.
        if "=" in args and (len(parts) == 1 or parts[1].lstrip().startswith("=") or "=" in parts[0]):
            left, right = args.split("=", 1)
            alias = left.strip().lower()
            expansion = right.strip()
        elif len(parts) == 1:
            alias = head
            if alias in aliases:
                del aliases[alias]
                set_aliases(caller, aliases)
                caller.msg("Removed shortcut '%s'." % alias)
            else:
                caller.msg("You have no shortcut '%s'." % alias)
            return
        else:
            alias = head
            expansion = parts[1].strip()
            if expansion.startswith("="):
                expansion = expansion[1:].strip()

        if not alias or " " in alias:
            caller.msg("Shortcut names must be a single word.")
            return
        if alias in PROTECTED:
            caller.msg("You cannot redefine '%s'." % alias)
            return
        if not expansion:
            caller.msg("Usage: command <shortcut> <expansion>")
            return

        existed = alias in aliases
        aliases[alias] = expansion
        set_aliases(caller, aliases)
        verb = "Updated" if existed else "Saved"
        caller.msg("%s shortcut '%s' -> '%s'." % (verb, alias, expansion))


class CmdUncommand(Command):
    """
    Remove a personal command shortcut.

    Usage:
      unalias <shortcut>
      uncommand <shortcut>
    """

    key = "uncommand"
    aliases = ["unalias"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = owner_character(self.caller)
        alias = (self.args or "").strip().lower()
        if not alias:
            caller.msg("Usage: unalias <shortcut>")
            return
        aliases = get_aliases(caller)
        if alias not in aliases:
            caller.msg("You have no shortcut '%s'." % alias)
            return
        del aliases[alias]
        set_aliases(caller, aliases)
        caller.msg("Removed shortcut '%s'." % alias)


def _apply_args(expansion, rest):
    """Substitute $* and $1..$9 placeholders, or append trailing args."""
    words = rest.split() if rest else []
    used_placeholder = False
    result = expansion
    if "$*" in result:
        result = result.replace("$*", rest)
        used_placeholder = True
    if _PLACEHOLDER_RE.search(result):
        def _repl(match):
            idx = int(match.group(1)) - 1
            return words[idx] if 0 <= idx < len(words) else ""
        result = _PLACEHOLDER_RE.sub(_repl, result)
        used_placeholder = True
    if not used_placeholder and rest:
        result = result + " " + rest
    return " ".join(result.split())


def expand_alias(character, raw_string, depth=0):
    """Expand a leading player shortcut (depth-1 guard against recursion)."""
    if depth >= 1 or not raw_string or character is None:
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
    return _apply_args(expansion, rest)


def expand_alias_chain(character, raw_string):
    """Expand a player shortcut into one or more commands (supports ';' chaining).

    Returns None when raw_string does not match any saved shortcut.
    """
    if not raw_string or character is None:
        return None
    stripped = raw_string.strip()
    if not stripped:
        return None
    parts = stripped.split(None, 1)
    word = parts[0].lower()
    if word in PROTECTED:
        return None
    try:
        aliases = get_aliases(character)
    except Exception:
        return None
    if word not in aliases:
        return None
    expansion = aliases[word]
    rest = parts[1].strip() if len(parts) > 1 else ""
    if ";" in expansion:
        segments = [seg.strip() for seg in expansion.split(";") if seg.strip()]
        if not segments:
            return None
        out = []
        for idx, seg in enumerate(segments):
            if "$*" in seg or _PLACEHOLDER_RE.search(seg):
                out.append(_apply_args(seg, rest))
            elif idx == 0 and rest:
                out.append(_apply_args(seg, rest))
            else:
                out.append(seg)
        return [cmd for cmd in out if cmd]
    expanded = _apply_args(expansion, rest)
    return [expanded] if expanded else None
