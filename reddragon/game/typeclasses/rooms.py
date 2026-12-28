"""
Room

Rooms are simple containers that has no location of their own.
"""

from evennia.objects.objects import DefaultRoom

from .objects import ObjectParent

NUMBER_WORDS = {
    2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven",
    8: "Eight", 9: "Nine", 10: "Ten", 11: "Eleven", 12: "Twelve",
}


def _use_color(looker):
    try:
        from commands.preferences import color_enabled

        return color_enabled(looker)
    except Exception:
        return True


def _c(code, text, colored):
    if not text:
        return ""
    return "%s%s|n" % (code, text) if colored else text


def _strip_leading_article(text):
    text = str(text or "").strip()
    low = text.lower()
    if low.startswith("an "):
        return text[3:].strip()
    if low.startswith("a "):
        return text[2:].strip()
    return text


def _is_exit(obj):
    return obj.destination is not None


def _is_character(obj):
    return obj.has_account or obj.is_typeclass("typeclasses.characters.Character", exact=False)


def _is_monster(obj):
    try:
        if getattr(obj.db, "is_monster", False):
            return True
        return obj.is_typeclass("typeclasses.monsters.Monster", exact=False)
    except Exception:
        return False


def _is_game_item(obj):
    return obj.is_typeclass("typeclasses.items.GameItem", exact=False)


def _glow(obj):
    try:
        return " (glowing)" if obj.db.glow else ""
    except Exception:
        return ""


def _light_line(looker):
    try:
        from world.spells import light_line

        return light_line(looker)
    except Exception:
        return ""


def _wave_e_room_lines(room, looker, colored):
    """Collect Wave E terrain, active Druid cloud, UV clue, and IR heat lines."""
    out = []
    try:
        from world import environment, druid_clouds, vision

        out.extend(environment.environment_look_lines(room, looker, colored=colored))
        cloud_line = druid_clouds.cloud_look_line(room, colored=colored)
        if cloud_line:
            out.append(cloud_line)
        out.extend(vision.uv_room_lines(room, looker, colored=colored))
        out.extend(vision.ir_room_lines(room, looker, colored=colored))
    except Exception:
        pass
    try:
        from world import bloodmancer, secret_entrances
        out.extend(bloodmancer.room_bloodmancer_lines(room, colored=colored))
        se_line = secret_entrances.shadow_eye_room_line(room, looker, colored=colored)
        if se_line:
            out.append(se_line)
    except Exception:
        pass
    return out


def _color_character_line(obj, looker, colored):
    name = obj.get_display_name(looker)
    if not colored:
        return name
    if _is_monster(obj):
        return _c("|r", name, True)
    return _c("|m", name, True)


def ground_lines(room, looker):
    """Islands of Myth style lines for things lying in the room."""
    colored = _use_color(looker)
    lines = []
    stacks = []
    index = {}
    for obj in room.contents:
        if _is_exit(obj) or _is_character(obj):
            continue
        if looker and not obj.access(looker, "view"):
            continue
        if _is_game_item(obj):
            key = obj.key
            if key in index:
                stacks[index[key]].append(obj)
            else:
                index[key] = len(stacks)
                stacks.append([obj])
        else:
            stacks.append([obj])
    for group in stacks:
        obj = group[0]
        count = len(group)
        if _is_game_item(obj):
            if count > 1:
                word = NUMBER_WORDS.get(count, str(count))
                if hasattr(obj, "plural_name"):
                    plural = _strip_leading_article(obj.plural_name())
                else:
                    base = _strip_leading_article(obj.key)
                    plural = base + ("es" if base.endswith(("s", "x", "ch", "sh")) else "s")
                raw = "%s %s lie here." % (word, plural)
            else:
                raw = "%s%s lies here." % (obj.key, _glow(obj))
            lines.append(_c("|y", raw, colored))
        else:
            raw = obj.get_display_name(looker)
            lines.append(_c("|y", raw, colored))
    return lines


class Room(ObjectParent, DefaultRoom):
    """
    Rooms are like any Object, except their location is None
    (which is default). They also use basetype_setup() to
    add locks so they cannot be puppeted or picked up.
    """

    def get_display_name(self, looker=None, **kwargs):
        name = super().get_display_name(looker, **kwargs)
        return _c("|C", name, _use_color(looker))

    def get_display_exits(self, looker, **kwargs):
        exits = [ex.key for ex in self.exits if not looker or ex.access(looker, "view")]
        if not exits:
            return ""
        text = "Exits: %s" % _join_exits(illium_exit_names(self))
        return _c("|g", text, _use_color(looker))

    def get_display_things(self, looker, **kwargs):
        # Things on the ground are listed by get_display_footer instead.
        return ""

    def get_display_characters(self, looker, **kwargs):
        colored = _use_color(looker)
        chars = []
        for obj in self.contents:
            if _is_exit(obj) or not _is_character(obj) or obj == looker:
                continue
            if looker and not obj.access(looker, "view"):
                continue
            chars.append(_color_character_line(obj, looker, colored))
        return "\n".join(chars)

    def get_display_footer(self, looker, **kwargs):
        return "\n".join(ground_lines(self, looker))


EXIT_DISPLAY_ORDER = [
    "north", "east", "south", "west", "northeast", "southeast", "southwest", "northwest",
    "up", "down", "in", "out", "fountain",
]


def _join_exits(names):
    if not names:
        return "none"
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " and " + names[-1]


def illium_exit_names(room):
    names = [ex.key for ex in room.exits]

    def order(n):
        low = n.lower()
        return EXIT_DISPLAY_ORDER.index(low) if low in EXIT_DISPLAY_ORDER else len(EXIT_DISPLAY_ORDER)

    return sorted(names, key=order)


def _illium_appearance(self, looker, **kwargs):
    colored = _use_color(looker)
    title = _c("|C", self.key, colored)
    exits = _c("|g", "[exits: %s]" % _join_exits(illium_exit_names(self)), colored)
    header = "%s %s" % (title, exits)
    parts = [header]
    brief = bool(looker and getattr(looker.ndb, "reddragon_brief", False))
    has_desc = False
    if not brief:
        desc = self.db.desc
        if desc:
            parts.append(" " + desc if not desc.startswith(" ") else desc)
            has_desc = True
    things = "\n".join(ground_lines(self, looker))
    chars = self.get_display_characters(looker, **kwargs)
    if has_desc and (things or chars):
        parts.append("")
    if things:
        parts.append(things)
    if chars:
        parts.append(chars)
    for extra in _wave_e_room_lines(self, looker, colored):
        parts.append(extra)
    glow = _light_line(looker)
    if glow:
        parts.append(_c("|c", glow, colored))
    return "\n".join(parts)


def _hell_appearance(self, looker, **kwargs):
    """Islands of Myth style room view for Hell: 'HELL [exits: east, west and south]'."""
    colored = _use_color(looker)
    title = _c("|C", self.key, colored)
    exits = _c("|g", "[exits: %s]" % _join_exits(illium_exit_names(self)), colored)
    header = "%s %s" % (title, exits)
    parts = [header]
    brief = bool(looker and getattr(looker.ndb, "reddragon_brief", False))
    desc = self.db.desc
    has_desc = False
    if desc and not brief:
        parts.append(desc)
        has_desc = True
    contents = [o for o in self.contents if not _is_exit(o) and o != looker]
    boat = next((o for o in contents if o.tags.has("hell_longboat", category="hell_prop")), None)
    item_lines = []
    chars = []
    for o in contents:
        if looker and not o.access(looker, "view"):
            continue
        if o is boat:
            item_lines.append(_c("|y", "A longboat floating at the end of the dock.", colored))
        elif _is_character(o) or o.attributes.get("hell_npc"):
            chars.append(o)
        else:
            item_lines.append(_c("|y", o.get_display_name(looker), colored))
    on_boat = [c for c in chars if boat is not None and c.attributes.get("stands_on_longboat")]
    others = [c for c in chars if c not in on_boat]
    if has_desc and (item_lines or others or on_boat):
        parts.append("")
    parts.extend(item_lines)
    parts.extend(_color_character_line(c, looker, colored) for c in others)
    if on_boat:
        parts.append(_c("|c", "Standing on the longboat:", colored))
        parts.extend("  " + _color_character_line(c, looker, colored) for c in on_boat)
    for extra in _wave_e_room_lines(self, looker, colored):
        parts.append(extra)
    return "\n".join(parts)


def _standard_appearance(self, looker, **kwargs):
    """Clean, phone-friendly ANSI room view for standard rooms (halls, portals, interiors)."""
    colored = _use_color(looker)
    title = _c("|C", self.key, colored)
    parts = [title]
    brief = bool(looker and getattr(looker.ndb, "reddragon_brief", False))
    has_desc = False
    if not brief:
        desc = self.db.desc
        if desc:
            parts.append(desc)
            has_desc = True
    exits = self.get_display_exits(looker, **kwargs)
    if exits:
        parts.append(exits)
    things = "\n".join(ground_lines(self, looker))
    chars = self.get_display_characters(looker, **kwargs)
    if has_desc and (things or chars):
        parts.append("")
    if things:
        parts.append(things)
    if chars:
        parts.append(chars)
    for extra in _wave_e_room_lines(self, looker, colored):
        parts.append(extra)
    glow = _light_line(looker)
    if glow:
        parts.append(_c("|c", glow, colored))
    return "\n".join(parts)


def _return_appearance(self, looker, **kwargs):
    if (self.attributes.get("illium_room") or self.attributes.get("map_zone") == "illium"
            or self.attributes.get("undercroft_room")):
        return _illium_appearance(self, looker, **kwargs)
    if self.tags.has(category="hell_id"):
        return _hell_appearance(self, looker, **kwargs)
    return _standard_appearance(self, looker, **kwargs)


Room.return_appearance = _return_appearance
