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


def _is_exit(obj):
    return obj.destination is not None


def _is_character(obj):
    return obj.has_account or obj.is_typeclass("typeclasses.characters.Character", exact=False)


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


def ground_lines(room, looker):
    """Islands of Myth style lines for things lying in the room."""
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
                plural = obj.plural_name() if hasattr(obj, "plural_name") else obj.key + "s"
                lines.append("%s %s lie here." % (word, plural))
            else:
                lines.append("%s%s lies here." % (obj.key, _glow(obj)))
        else:
            lines.append(obj.get_display_name(looker))
    return lines


class Room(ObjectParent, DefaultRoom):
    """
    Rooms are like any Object, except their location is None
    (which is default). They also use basetype_setup() to
    add locks so they cannot be puppeted or picked up.
    (to change that, use at_object_creation instead)

    See mygame/typeclasses/objects.py for a list of
    properties and methods available on all Objects.
    """

    def get_display_things(self, looker, **kwargs):
        # Things on the ground are listed by get_display_footer instead.
        return ""

    def get_display_characters(self, looker, **kwargs):
        chars = []
        for obj in self.contents:
            if _is_exit(obj) or not _is_character(obj) or obj == looker:
                continue
            if looker and not obj.access(looker, "view"):
                continue
            chars.append(obj.get_display_name(looker))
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
    header = "%s [exits: %s]" % (self.key, _join_exits(illium_exit_names(self)))
    parts = [header]
    brief = bool(looker and getattr(looker.ndb, "reddragon_brief", False))
    if not brief:
        desc = self.db.desc
        if desc:
            parts.append(" " + desc if not desc.startswith(" ") else desc)
    things = chr(10).join(ground_lines(self, looker))
    chars = self.get_display_characters(looker, **kwargs)
    if things:
        parts.append(things)
    if chars:
        parts.append(chars)
    glow = _light_line(looker)
    if glow:
        parts.append(glow)
    return chr(10).join(parts)


def _hell_appearance(self, looker, **kwargs):
    """Islands of Myth style room view for Hell: 'HELL [exits: east, west and south]'."""
    header = "%s [exits: %s]" % (self.key, _join_exits(illium_exit_names(self)))
    parts = [header]
    brief = bool(looker and getattr(looker.ndb, "reddragon_brief", False))
    desc = self.db.desc
    if desc and not brief:
        parts.append(desc)
    contents = [o for o in self.contents if not _is_exit(o) and o != looker]
    boat = next((o for o in contents if o.tags.has("hell_longboat", category="hell_prop")), None)
    chars = []
    for o in contents:
        if looker and not o.access(looker, "view"):
            continue
        if o is boat:
            parts.append("A longboat floating at the end of the dock.")
        elif _is_character(o) or o.attributes.get("hell_npc"):
            chars.append(o)
        else:
            parts.append(o.get_display_name(looker))
    on_boat = [c for c in chars if boat is not None and c.attributes.get("stands_on_longboat")]
    others = [c for c in chars if c not in on_boat]
    parts.extend(c.get_display_name(looker) for c in others)
    if on_boat:
        parts.append("Standing on the longboat:")
        parts.extend("  " + c.get_display_name(looker) for c in on_boat)
    return chr(10).join(parts)


_default_room_appearance = Room.return_appearance


def _return_appearance(self, looker, **kwargs):
    if (self.attributes.get("illium_room") or self.attributes.get("map_zone") == "illium"
            or self.attributes.get("undercroft_room")):
        return _illium_appearance(self, looker, **kwargs)
    if self.tags.has(category="hell_id"):
        return _hell_appearance(self, looker, **kwargs)
    text = _default_room_appearance(self, looker, **kwargs)
    glow = _light_line(looker)
    if glow:
        text = text.rstrip("\n") + "\n" + glow
    return text


Room.return_appearance = _return_appearance
