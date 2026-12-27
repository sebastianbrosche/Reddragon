"""
Look command for HOLM, with Islands of Myth style shortcuts.

look, l, la, look at <target> and la <target> all work. A leading "at" is
stripped. Targets match by exact name, alias, or word prefixes, so
"exp plaque" finds "experience plaque" and "achman" finds "Achman the Judge".
"""

import re

from evennia.commands.default.general import CmdLook


def _strip_at(args):
    args = args.strip()
    low = args.lower()
    if low == "at":
        return "", True
    if low.startswith("at "):
        return args[3:].strip(), True
    return args, False


def _candidates(caller):
    found = []
    location = caller.location
    if location:
        found.extend(location.contents)
    found.append(caller)
    unique = []
    for obj in found:
        if obj not in unique and obj.access(caller, "view"):
            unique.append(obj)
    return unique


def _names(obj):
    names = [obj.key]
    names.extend(obj.aliases.all())
    return [n.lower() for n in names if n]


def _words(text):
    return [w for w in re.split(r"[\s:]+", text.lower()) if w]


def _word_prefix_match(query_words, name):
    """Each query word prefixes a name word, in order (gaps allowed)."""
    words = _words(name)
    pos = 0
    for qw in query_words:
        while pos < len(words) and not words[pos].startswith(qw):
            pos += 1
        if pos >= len(words):
            return False
        pos += 1
    return True


def find_target(caller, args):
    """Return (object, error_message). error_message is set when not found or ambiguous.

    Uses the shared resolver (commands/targeting.py): articles, ordinals such as
    '2nd staff', inventory plus room. Several matching game items resolve to the
    first one, like Islands of Myth; other ambiguous targets still list matches.
    """
    from commands.targeting import match_candidates, parse_query, visible_candidates
    from typeclasses.items import is_game_item

    candidates = visible_candidates(caller)
    q = parse_query(args)
    if q.all:
        return None, None
    matches = match_candidates(candidates, q.text)
    if not matches:
        return None, None
    if q.ordinal is not None:
        if 1 <= q.ordinal <= len(matches):
            return matches[q.ordinal - 1], None
        return None, None
    if len(matches) == 1:
        return matches[0], None
    if all(is_game_item(o) for o in matches):
        return matches[0], None
    from typeclasses.cityfolk import CityNPC
    if all(isinstance(o, CityNPC) for o in matches):
        return matches[0], None
    lines = ["More than one match for '%s' (please narrow target):" % args]
    for i, obj in enumerate(matches, 1):
        lines.append(" %s-%d" % (obj.key, i))
    return None, "\n".join(lines)


class CmdReddragonLook(CmdLook):
    """
    Look at the room or at something in it.

    Usage:
      look
      look <target>
      look at <target>
      la <target>
      l
    """

    key = "look"
    aliases = ["l", "ls", "la", "examine", "ex"]
    locks = "cmd:all()"

    def func(self):
        caller = self.caller
        args, used_at = _strip_at(self.args)
        if self.cmdstring.lower() == "la" and not self.args.strip():
            used_at = False
        if not args:
            target = caller.location
            if not target:
                caller.msg("You have no location to look at!")
                return
        else:
            target, error = find_target(caller, args)
            if error:
                caller.msg(error)
                return
            if not target:
                if used_at or self.cmdstring.lower() == "la":
                    caller.msg("There is no at %s here." % args)
                else:
                    caller.msg("There is no %s here." % args)
                return
        try:
            desc = caller.at_look(target)
        except Exception:
            desc = target.return_appearance(caller)
        if target == caller.location:
            try:
                from world import sensory_geometry
                hints = sensory_geometry.room_geometry_hint(target)
                if hints:
                    desc = "%s\n%s" % (desc, "\n".join(hints))
            except Exception:
                pass
        self.msg(text=(desc, {"type": "look"}))
