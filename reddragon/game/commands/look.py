"""
Look command for HOLM, with Islands of Myth style shortcuts.

look, l, look at <target>, examine room, look closely, l detail, and look <race>
all work cleanly on mobile portrait screens.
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
    """Return (object, error_message). error_message is set when not found or ambiguous."""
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
    # Several matches: look at the first one. Use 'dog 2' or '2.dog' for another.
    return matches[0], None


class CmdReddragonLook(CmdLook):
    """
    Look at the room or at something in it.

    Usage:
      look
      look <target>
      look <race>        (in Hall of Races, or inspect any race statue)
      examine room       (full room lore and skill reveals)
      look closely       (same as examine room)
      l detail           (same as examine room)
    """

    key = "look"
    aliases = ["l", "ls", "examine", "ex"]
    locks = "cmd:all()"

    def func(self):
        caller = self.caller
        cmd_low = (self.cmdstring or "look").lower()
        args, used_at = _strip_at(self.args)
        if cmd_low == "la" and not self.args.strip():
            used_at = False
        arg_low = args.lower()

        # Full room inspection: examine room, ex room, look closely, l detail, examine (with no args)
        wants_detail = (
            (cmd_low in ("examine", "ex") and arg_low in ("", "room", "here", "around", "closely", "detail", "details"))
            or arg_low in ("room", "around", "closely", "detail", "details")
        )
        if wants_detail:
            room = caller.location
            if not room:
                caller.msg("You have no location to examine!")
                return
            from typeclasses.rooms import full_room_desc
            desc = full_room_desc(room, caller)
            try:
                from world import sensory_geometry
                hints = sensory_geometry.room_geometry_hint(room)
                if hints:
                    desc = "%s\n%s" % (desc, "\n".join(hints))
            except Exception:
                pass
            # One short lore hook on a few key rooms, only when examining.
            try:
                from world import lore
                lore_line = lore.look_suffix(caller, room)
                if lore_line:
                    desc = "%s\n%s" % (desc, lore_line)
            except Exception:
                pass
            try:
                from world import island_shops, secret_entrances
                extra_hidden = []
                h_lines = island_shops.search_hidden(caller)
                if h_lines:
                    extra_hidden.extend(h_lines)
                skills = getattr(caller.db, "skills", None) or {}
                perc = max(int(skills.get("perception", 0) or 0), int(skills.get("spot", 0) or 0), int(skills.get("track", 0) or 0))
                if perc > 0 or secret_entrances.has_shadow_eye(caller):
                    se_line = secret_entrances.shadow_eye_room_line(room, caller)
                    if se_line and se_line not in desc:
                        extra_hidden.append(se_line)
                if extra_hidden:
                    desc = "%s\n%s" % (desc, "\n".join(extra_hidden))
            except Exception:
                pass
            caller.msg(text=(desc, {"type": "look"}))
            return

        if args:
            try:
                from commands.systems import try_shop_number_inspect
                if try_shop_number_inspect(caller, args):
                    return
            except Exception:
                pass
            try:
                from world import gnosis
                if args.strip().lower() in ("gnosis", "guide", "newbie guide") and gnosis.gnosis_in_room(caller.location) is not None:
                    npc = gnosis.gnosis_in_room(caller.location)
                    caller.msg(str(npc.db.desc or "") + "\n\n" + gnosis.gnosis_menu_text())
                    return
            except Exception:
                pass

        if not args:
            target = caller.location
            if not target:
                caller.msg("You have no location to look at!")
                return
        else:
            # In Hall of Races, 'look <race>' inspects the race statue qualitatively.
            in_hall = bool(caller.location and caller.location.tags.has("hall_of_races", category="holm_id"))
            if in_hall:
                try:
                    from world import races as R
                    race = R.find_race(args)
                    if race:
                        caller.msg(R.format_qualitative_race_sheet(caller, race))
                        return
                except Exception:
                    pass

            target, error = find_target(caller, args)
            if error:
                caller.msg(error)
                return
            if not target:
                # Fallback: allow 'look <race>' anywhere if no object in room matches.
                try:
                    from world import races as R
                    race = R.find_race(args)
                    if race:
                        caller.msg(R.format_qualitative_race_sheet(caller, race))
                        return
                except Exception:
                    pass
                if used_at or cmd_low == "la":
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
        if args and target is not None and target != caller.location:
            try:
                from world import town_reputation

                extra = town_reputation.look_suffix(caller, target)
                if extra:
                    desc = "%s\n%s" % (desc, extra)
            except Exception:
                pass
        # Short opt-in lore lines: gear origins, lore plaques, key room and NPC hooks.
        if target is not None:
            try:
                from world import lore
                lore_line = lore.look_suffix(caller, target)
                if lore_line:
                    desc = "%s\n%s" % (desc, lore_line)
            except Exception:
                pass
        caller.msg(text=(desc, {"type": "look"}))
