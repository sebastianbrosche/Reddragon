"""
Short floor-item lines and the inline exits header for HOLM room views.

Sebastian wants floor-item lines short and crisp, so stacks of items stay
skimmable on a phone. Each line is only a few words around the item name.

The helpers here are ready for a one-line call from typeclasses/rooms.py.
"""

import re

# 24 tight, varied templates. {item} is the item name with its article.
FLOOR_ITEM_LINES = (
    "{item} lies here.",
    "{item} lies on the floor.",
    "{item} sits at your feet.",
    "{item} rests on the ground.",
    "{item} sits nearby.",
    "{item} lies abandoned here.",
    "{item} catches your eye on the floor.",
    "{item} rests in the dust.",
    "{item} lies on the ground.",
    "{item} sits on the floor.",
    "{item} rests nearby.",
    "{item} lies forgotten here.",
    "{item} waits on the ground.",
    "{item} sits in the dust.",
    "{item} lies close by.",
    "{item} rests at your feet.",
    "{item} sits abandoned here.",
    "{item} lies in plain sight.",
    "{item} rests on the floor.",
    "{item} sits here.",
    "{item} lies underfoot.",
    "{item} rests close by.",
    "{item} sits forgotten here.",
    "{item} lies nearby.",
)

_ARTICLE_RE = re.compile(r"^(a|an|the|some)\s+", re.IGNORECASE)
_ANSI_RE = re.compile(r"\|.", re.DOTALL)


def _strip_codes(text):
    return _ANSI_RE.sub("", text or "")


def with_article(name):
    """Return the item name with 'a' or 'an', keeping an article it already has."""
    name = (name or "").strip()
    if not name:
        return "something"
    plain = _strip_codes(name).strip()
    if _ARTICLE_RE.match(plain):
        return name
    first = plain[:1].lower()
    article = "an" if first in "aeiou" else "a"
    # Keep a leading color code in front of the article.
    m = re.match(r"^((?:\|.)+)", name)
    if m:
        return "%s%s %s" % (m.group(1), article, name[len(m.group(1)):])
    return "%s %s" % (article, name)


def _capitalize(text):
    plain = _strip_codes(text)
    if not plain:
        return text
    idx = text.find(plain[0])
    if idx < 0:
        return text
    return text[:idx] + text[idx].upper() + text[idx + 1:]


def item_name(item):
    if item is None:
        return "something"
    if isinstance(item, str):
        return item
    name = None
    try:
        name = item.get_display_name(None)
    except Exception:
        name = None
    return name or getattr(item, "key", None) or "something"


def floor_item_line(item, index=0):
    """One short floor line for an item.

    The template is picked from the item id plus its position among the
    room's floor items, so identical items lying together (like four
    lodestones) each get a different line, and the same item keeps the
    same line between looks.
    """
    ident = 0
    if not isinstance(item, str):
        try:
            ident = int(getattr(item, "id", 0) or 0)
        except Exception:
            ident = 0
    slot = (ident + int(index or 0)) % len(FLOOR_ITEM_LINES)
    template = FLOOR_ITEM_LINES[slot]
    return _capitalize(template.format(item=with_article(item_name(item))))


def floor_item_lines(items):
    """Short floor lines for a list of items, varied across the stack."""
    return [floor_item_line(item, i) for i, item in enumerate(items or [])]


def format_inline_exits(room_title, exit_names, colored=True):
    """Return 'Room Name [exits: |mwest, south and east|n]'.

    Joins with commas and ' and ' before the last exit. Empty lists give
    '[exits: none]'.
    """
    names = [str(n).strip() for n in (exit_names or []) if str(n).strip()]
    if not names:
        joined = "none"
    elif len(names) == 1:
        joined = names[0]
    elif len(names) == 2:
        joined = "%s and %s" % (names[0], names[1])
    else:
        joined = "%s and %s" % (", ".join(names[:-1]), names[-1])
    if colored:
        joined = "|m%s|n" % joined
    if colored:
        return "%s |w[exits: |m%s|w]|n" % (room_title, joined[2:-2])
    return "%s [exits: %s]" % (room_title, joined)
