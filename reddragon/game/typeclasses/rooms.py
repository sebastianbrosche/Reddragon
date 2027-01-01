"""
Room

Rooms are simple containers that have no location of their own.
Wave G:
- Classic MUD green (|g) default room prose.
- Bright yellow (|Y) reserved EXCLUSIVELY for aggro monster names in 'look'.
- Ground items rendered in soft white (|w), never yellow.
- Short 1 to 2 sentence room descriptions by default (~160 chars max);
  full lore and skill reveals available via 'examine room', 'search', or 'scan'.
- Grouped enemy display ('Two sewer rats', 'Ten sewer rats', 'Twenty cockroaches').
"""

import re

from evennia.objects.objects import DefaultRoom

from .objects import ObjectParent
from world.floor_item_prose import FLOOR_ITEM_LINES, floor_item_line, format_inline_exits

NUMBER_WORDS = {
    2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven",
    8: "Eight", 9: "Nine", 10: "Ten", 11: "Eleven", 12: "Twelve",
    13: "Thirteen", 14: "Fourteen", 15: "Fifteen", 16: "Sixteen",
    17: "Seventeen", 18: "Eighteen", 19: "Nineteen", 20: "Twenty",
}

SHORT_DESC_MAX_CHARS = 160


def _use_color(looker):
    try:
        from commands.preferences import color_enabled

        return color_enabled(looker)
    except Exception:
        return True


def _is_brief(looker):
    if looker is None:
        return False
    if getattr(looker.ndb, "reddragon_brief", False):
        return True
    try:
        from commands.preferences import brief_enabled

        return brief_enabled(looker)
    except Exception:
        return False


def _homage_name(room):
    from world.player_homage import name
    return name(room)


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
    if low.startswith("the "):
        return text[4:].strip()
    return text


def _pluralize_noun(name):
    base = _strip_leading_article(name)
    if not base:
        return "creatures"
    low = base.lower()
    if low.endswith("wolf"):
        return base[:-4] + "wolves"
    if low.endswith("elf"):
        return base[:-3] + "elves"
    if low.endswith("knife"):
        return base[:-5] + "knives"
    if low.endswith(("s", "x", "z", "ch", "sh")):
        return base + "es"
    if low.endswith("y") and len(base) > 1 and low[-2] not in "aeiou":
        return base[:-1] + "ies"
    return base + "s"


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


def _is_aggro_monster(obj):
    """Return True if a monster is aggressive (aggro) and should have its name highlighted in |Y."""
    if not _is_monster(obj):
        return False
    try:
        if getattr(obj.db, "aggro", False) or getattr(obj.db, "aggressive", False):
            return True
        beh = getattr(obj.db, "behavior", None)
        if isinstance(beh, dict) and (beh.get("aggressive") or beh.get("aggro")):
            return True
        if hasattr(obj, "tags") and obj.tags.has("aggro"):
            return True
    except Exception:
        pass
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


def short_room_desc(room, max_chars=SHORT_DESC_MAX_CHARS):
    """
    Return a crisp 1 to 2 sentence short description capped around max_chars.

    Uses room.db.short_desc when explicitly set, else derives cleanly from room.db.desc.
    """
    try:
        explicit = getattr(room.db, "short_desc", None)
        if explicit and str(explicit).strip():
            return str(explicit).strip()
    except Exception:
        pass
    raw = str(getattr(room.db, "desc", "") or "").strip()
    if not raw:
        return ""
    flat = re.sub(r"\s+", " ", raw).strip()
    if len(flat) <= max_chars:
        return flat
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", flat) if s.strip()]
    if not sentences:
        sentences = [flat]
    out = sentences[0]
    if len(sentences) > 1 and len(out) + 1 + len(sentences[1]) <= max_chars:
        out = out + " " + sentences[1]
    if len(out) > max_chars:
        cut = out[: max_chars - 3].rsplit(" ", 1)[0].rstrip(",;:")
        out = (cut if cut else out[: max_chars - 3]) + "..."
    return out


def _wave_e_room_lines(room, looker, colored):
    """Collect Wave E/F terrain, active Druid cloud, UV clue, IR heat, and Bloodmancer lines."""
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
    try:
        from world import barbarian_raids

        raid_line = barbarian_raids.occupation_line(room)
        if raid_line:
            out.append(raid_line)
    except Exception:
        pass
    return out


def full_room_desc(room, looker, colored=None):
    """
    Return the full atmospheric room description plus skill-based reveals
    for 'examine room', 'search', and 'scan'.
    """
    if colored is None:
        colored = _use_color(looker)
    parts = [_c("|w", _homage_name(room), colored)]
    raw = str(getattr(room.db, "desc", "") or "").strip()
    if raw:
        parts.append(_c("|w", raw, colored))
    else:
        parts.append(_c("|w", "You study the surroundings closely, but see nothing beyond the obvious.", colored))
    from world.player_homage import lore as _homage_lore
    homage = _homage_lore(room)
    if homage:
        parts.append(_c("|w", homage, colored))
    clue = getattr(room.db, "hidden_shop_clue", None)
    if clue:
        parts.append(clue)
    extras = _wave_e_room_lines(room, looker, colored)
    if extras:
        parts.extend(extras)
    # Perception / spot skill bonus note when trained.
    try:
        skills = getattr(looker.db, "skills", None) or {}
        if isinstance(skills, dict):
            perc = max(int(skills.get("perception", 0) or 0), int(skills.get("spot", 0) or 0))
            if perc > 0:
                exits = _join_exits(illium_exit_names(room))
                parts.append(_c("|c", "Perception (%d%%): exits lead %s." % (perc, exits), colored))
    except Exception:
        pass
    return "\n".join(parts)


def _color_character_line(obj, looker, colored):
    name = obj.get_display_name(looker)
    if not colored:
        return name
    if _is_monster(obj):
        if _is_aggro_monster(obj):
            return _c("|Y", name, True)
        return _c("|w", name, True)
    return _c("|m", name, True)


def format_grouped_characters(objs, looker, colored):
    """
    Group identical monsters into one clean line ('Two sewer rats', 'Twenty cockroaches'),
    highlighting ONLY the monster name in bright yellow (|Y) when aggro.
    Non-monster characters (players and NPCs) render individually in |m.
    """
    lines = []
    monster_groups = []
    m_index = {}
    for obj in objs:
        # Corpse cockroaches are listed beside the corpses on the ground.
        if obj.db.corpse_roach_expires_at:
            continue
        # Hide playbots idling in the Adventurers' Guild Entrance or unpuppeted test bots.
        _okey = str(getattr(obj, "key", "") or "").lower()
        if _okey.startswith("playbot_") or _okey.startswith("mapbot_"):
            _loc_key = str(getattr(getattr(obj, "location", None), "key", "") or "").lower()
            if "adventurers' guild" in _loc_key or not getattr(obj, "has_account", False):
                continue
        if _is_monster(obj):
            disp = obj.get_display_name(looker)
            aggro = _is_aggro_monster(obj)
            from world.scuffles import condition_word
            wound = condition_word(obj)
            gkey = (disp.lower(), aggro, wound)
            if gkey in m_index:
                monster_groups[m_index[gkey]]["count"] += 1
            else:
                m_index[gkey] = len(monster_groups)
                monster_groups.append({"obj": obj, "name": disp, "aggro": aggro, "count": 1, "wound": wound})
        else:
            lines.append(_color_character_line(obj, looker, colored))
    for grp in monster_groups:
        count = grp["count"]
        name = grp["name"]
        aggro = grp["aggro"]
        if count == 1:
            if not colored:
                lines.append(name)
            elif aggro:
                lines.append(_c("|Y", name, True))
            else:
                lines.append(_c("|w", name, True))
        else:
            word = NUMBER_WORDS.get(count, str(count))
            plural = _pluralize_noun(name)
            if not colored:
                lines.append("%s %s" % (word, plural))
            elif aggro:
                # Bright yellow strictly on the monster name ONLY.
                lines.append("%s %s" % (_c("|w", word, True), _c("|Y", plural, True)))
            else:
                lines.append("%s %s" % (_c("|w", word, True), _c("|w", plural, True)))
        if grp.get("wound"):
            lines[-1] += " (%s)" % grp["wound"]
    return lines


class _FloorItemName:
    # Keep the existing item key and glow while using the shared floor-item prose.

    def __init__(self, obj):
        self.id = obj.id
        self.key = "%s%s" % (obj.key, _glow(obj))


def _is_monster_corpse(obj):
    if not obj.db.is_corpse:
        return False
    from world.corpse_cockroaches import is_player_corpse
    return not is_player_corpse(obj)


def _group_corpse_lines(room, looker, lines, corpse_at):
    """Show monster corpses and their cockroaches as adjacent plain lines."""
    roaches = [
        o for o in room.contents
        if o.db.is_monster and o.db.corpse_roach_expires_at and int(o.db.hp or 0) > 0
        and (not looker or o.access(looker, "view"))
    ]
    grouped = []
    if corpse_at:
        n = len(corpse_at)
        grouped.append("A corpse lies on the ground." if n == 1 else "%d corpses lie on the ground." % n)
    feasting = sum(1 for o in roaches if not o.db.corpse_roach_leaving)
    leaving = len(roaches) - feasting
    if feasting:
        grouped.append("1 feasting cockroach." if feasting == 1 else "%d feasting cockroaches." % feasting)
    if leaving:
        grouped.append("1 cockroach." if leaving == 1 else "%d cockroaches." % leaving)
    if not corpse_at:
        return lines + grouped
    first = corpse_at[0]
    marked = set(corpse_at)
    out = []
    for i, line in enumerate(lines):
        if i == first:
            out.extend(grouped)
        if i not in marked:
            out.append(line)
    return out


def ground_lines(room, looker):
    """Islands of Myth style lines for things lying in the room (soft white |w, never yellow)."""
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
    floor_index = 0
    corpse_at = []
    for group in stacks:
        obj = group[0]
        count = len(group)
        if _is_game_item(obj):
            item_index = floor_index
            floor_index += 1
            if count > 1:
                word = NUMBER_WORDS.get(count, str(count))
                if hasattr(obj, "plural_name"):
                    plural = _strip_leading_article(obj.plural_name())
                else:
                    plural = _pluralize_noun(obj.key)
                template = FLOOR_ITEM_LINES[(int(obj.id or 0) + item_index) % len(FLOOR_ITEM_LINES)]
                suffix = template[len("{item} "):]
                verb, rest = suffix.split(" ", 1)
                verb = {"lies": "lie", "sits": "sit", "rests": "rest",
                        "catches": "catch", "waits": "wait"}.get(verb, verb)
                raw = "%s %s %s %s" % (word, plural, verb, rest)
            else:
                raw = floor_item_line(_FloorItemName(obj), item_index)
            lines.append(_c("|w", raw, colored))
        else:
            if _is_monster_corpse(obj):
                corpse_at.append(len(lines))
                lines.append("A corpse lies on the ground.")
                continue
            raw = obj.get_display_name(looker)
            if obj.tags.has("reincarnation_portal_sign", category="onboarding"):
                import textwrap
                for part in textwrap.wrap(str(raw), width=38):
                    lines.append(_c("|w", part, colored))
            else:
                lines.append(_c("|w", raw, colored))
    return _group_corpse_lines(room, looker, lines, corpse_at)


class Room(ObjectParent, DefaultRoom):
    """
    Rooms are like any Object, except their location is None
    (which is default). They also use basetype_setup() to
    add locks so they cannot be puppeted or picked up.
    """

    def get_display_name(self, looker=None, **kwargs):
        from world.player_homage import entry_for
        entry = entry_for(self)
        name = entry[3] if entry else super().get_display_name(looker, **kwargs)
        if self.key == "Travelers' Guild":
            name = "Traveler Guild"
        return _c("|w", name, _use_color(looker))

    def get_display_exits(self, looker, **kwargs):
        return format_exits_line(_visible_exit_names(self, looker), _use_color(looker))

    def get_display_things(self, looker, **kwargs):
        # Things on the ground are listed by get_display_footer instead.
        return ""

    def get_display_characters(self, looker, **kwargs):
        colored = _use_color(looker)
        objs = []
        for obj in self.contents:
            if _is_exit(obj) or not _is_character(obj) or obj == looker:
                continue
            if looker and not obj.access(looker, "view"):
                continue
            objs.append(obj)
        return "\n".join(format_grouped_characters(objs, looker, colored))

    def get_display_footer(self, looker, **kwargs):
        return "\n".join(ground_lines(self, looker))

    def at_pre_object_receive(self, arriving_object, source_location, **kwargs):
        if self.attributes.get("shop_island") and getattr(arriving_object.db, "is_monster", False) \
                and not getattr(arriving_object.db, "raid_id", None):
            return False
        return super().at_pre_object_receive(arriving_object, source_location, **kwargs)

    def at_object_receive(self, moved_obj, source_location, move_type="move", **kwargs):
        super().at_object_receive(moved_obj, source_location, move_type=move_type, **kwargs)
        try:
            if getattr(moved_obj, "has_account", False):
                from world import lore_quest_engine

                lore_quest_engine.safe(lore_quest_engine.on_enter, moved_obj, self)
        except Exception:
            pass
        try:
            from world import gossamer_swamp
            if gossamer_swamp.is_swamp_room(self):
                gossamer_swamp.on_room_enter(moved_obj, self)
        except Exception:
            pass
        try:
            if self.tags.has(category="guild_hall") and getattr(moved_obj, "has_account", False):
                from world import guild_reveal
                for line in guild_reveal.announce_unlocks(moved_obj):
                    moved_obj.msg(line)
        except Exception:
            pass
        try:
            if getattr(moved_obj, "has_account", False):
                from world import guild_reveal
                for line in guild_reveal.check_discovery(moved_obj, self):
                    moved_obj.msg(line)
        except Exception:
            pass


EXIT_DISPLAY_ORDER = [
    "north", "east", "south", "west", "northeast", "southeast", "southwest", "northwest",
    "up", "down", "in", "out", "fountain",
]


def format_exits_line(names, colored=True):
    """Green 'Exits:' label followed by the exits in purple brackets."""
    inside = ", ".join(names) if names else "none"
    if not colored:
        return "Exits: [%s]" % inside
    return "|w[exits:|n |m%s]|n" % inside


def _join_exits(names):
    if not names:
        return "none"
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " and " + names[-1]


def _guild_door_visible(ex, looker):
    """Six base guilds reveal: hide Portal Room doorways to guilds not yet open."""
    if not looker or not getattr(ex.db, "guild_reveal_for", None):
        return True
    try:
        from world import guild_reveal
        return guild_reveal.portal_visible_exit(looker, ex)
    except Exception:
        return True


def _rotation_closed(ex):
    dest = getattr(ex, "destination", None)
    if dest is None or not getattr(dest.db, "area_id", None):
        return False
    from world import newbie_rotation as nr
    return nr.blocked_entry(ex.location, dest)


def _visible_exit_names(room, looker):
    names = [
        ex.key for ex in room.exits
        if (not looker or ex.access(looker, "view")) and _guild_door_visible(ex, looker) and not _rotation_closed(ex)
    ]
    return [n for n in illium_exit_names(room) if n in names]


def illium_exit_names(room):
    names = [ex.key for ex in room.exits if not getattr(ex.db, "hidden_shop", None)]

    def order(n):
        low = n.lower()
        return EXIT_DISPLAY_ORDER.index(low) if low in EXIT_DISPLAY_ORDER else len(EXIT_DISPLAY_ORDER)

    return sorted(names, key=order)


def _illium_appearance(self, looker, **kwargs):
    colored = _use_color(looker)
    title = _c("|w", _homage_name(self), colored)
    parts = [format_inline_exits(title, illium_exit_names(self), colored)]
    brief = _is_brief(looker)
    has_desc = False
    if not brief:
        desc = short_room_desc(self)
        if desc:
            parts.append(_c("|w", " " + desc if not desc.startswith(" ") else desc, colored))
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
    title = _c("|w", _homage_name(self), colored)
    parts = [format_inline_exits(title, illium_exit_names(self), colored)]
    brief = _is_brief(looker)
    desc = short_room_desc(self)
    has_desc = False
    if desc and not brief:
        parts.append(_c("|w", desc, colored))
        has_desc = True
    contents = [o for o in self.contents if not _is_exit(o) and o != looker]
    boat = next((o for o in contents if o.tags.has("hell_longboat", category="hell_prop")), None)
    item_lines = []
    corpse_at = []
    chars = []
    for o in contents:
        if looker and not o.access(looker, "view"):
            continue
        if o is boat:
            item_lines.append(_c("|w", "A longboat floating at the end of the dock.", colored))
        elif _is_character(o) or o.attributes.get("hell_npc"):
            chars.append(o)
        elif _is_game_item(o):
            item_lines.append(_c("|w", floor_item_line(_FloorItemName(o), len(item_lines)), colored))
        elif _is_monster_corpse(o):
            corpse_at.append(len(item_lines))
            item_lines.append("A corpse lies on the ground.")
        else:
            item_lines.append(_c("|w", o.get_display_name(looker), colored))
    on_boat = [c for c in chars if boat is not None and c.attributes.get("stands_on_longboat")]
    others = [c for c in chars if c not in on_boat]
    chars = [c for c in chars if not c.db.corpse_roach_expires_at]
    on_boat = [c for c in on_boat if not c.db.corpse_roach_expires_at]
    others = [c for c in others if not c.db.corpse_roach_expires_at]
    item_lines = _group_corpse_lines(self, looker, item_lines, corpse_at)
    if has_desc and (item_lines or others or on_boat):
        parts.append("")
    parts.extend(item_lines)
    parts.extend(format_grouped_characters(others, looker, colored))
    if on_boat:
        parts.append(_c("|c", "Standing on the longboat:", colored))
        parts.extend("  " + line for line in format_grouped_characters(on_boat, looker, colored))
    for extra in _wave_e_room_lines(self, looker, colored):
        parts.append(extra)
    return "\n".join(parts)


def _standard_appearance(self, looker, **kwargs):
    """Clean, phone-friendly ANSI room view for standard rooms (halls, portals, interiors)."""
    colored = _use_color(looker)
    title = _c("|w", "Traveler Guild" if self.key == "Travelers' Guild" else _homage_name(self), colored)
    parts = [format_inline_exits(title, _visible_exit_names(self, looker), colored)]
    brief = _is_brief(looker)
    has_desc = False
    if not brief:
        desc = short_room_desc(self)
        if desc:
            parts.append(_c("|w", desc, colored))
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


def _base_return_appearance(self, looker, **kwargs):
    if (self.attributes.get("illium_room") or self.attributes.get("map_zone") == "illium"
            or self.attributes.get("undercroft_room")):
        return _illium_appearance(self, looker, **kwargs)
    if self.tags.has(category="hell_id"):
        return _hell_appearance(self, looker, **kwargs)
    return _standard_appearance(self, looker, **kwargs)


def _return_appearance(self, looker, **kwargs):
    text = _base_return_appearance(self, looker, **kwargs)
    if not _is_brief(looker):
        from world.player_homage import lore as _homage_lore
        homage = _homage_lore(self)
        if homage:
            lines = text.split("\n")
            lines.insert(1, _c("|w", homage, _use_color(looker)))
            text = "\n".join(lines)
    clue = self.attributes.get("hidden_shop_clue")
    if clue:
        lines = text.split("\n")
        at = 1
        if not _is_brief(looker) and len(lines) > 1:
            desc = short_room_desc(self)
            if desc and desc in lines[1]:
                at = 2
        lines.insert(at, clue)
        text = "\n".join(lines)
    return text


Room.return_appearance = _return_appearance
