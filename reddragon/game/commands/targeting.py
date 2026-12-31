"""
Shared target resolution for HOLM item commands.

Understands:
  articles        la a staff, la an amulet, get the circlet
  ordinals        2nd staff, second staff, 2. staff, staff 2, staff-2
  all             all, all balm
  names/aliases   exact match first, then word prefix / substring match
  categories      food, weapon, sword, axe, armor ... match any item of that kind

Plain queries with several matches pick the FIRST match. Only an explicit
selector (dog 2, 2.dog, dog-2, second dog, stray mongrel) picks another one.

Search order: the caller's inventory first, then the room (so carried gear is
preferred when the same name lies on the ground), then the caller.
"""

import re

ARTICLES = ("a", "an", "the")

ORDINALS = {
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
    "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10,
}

_ORD_SUFFIX = re.compile(r"^(\d+)(st|nd|rd|th)$")
_DOT_NUMBER = re.compile(r"^(\d+)\.$")
_DOT_PREFIX = re.compile(r"^(\d+)\.(\S.*)$")


def _db(obj, attr, default=None):
    try:
        value = getattr(obj.db, attr, default)
    except Exception:
        return default
    return default if value is None else value


def _blob(obj):
    parts = _names(obj)
    for attr in ("weapon_type", "category", "consumable_type", "slot"):
        parts.append(str(_db(obj, attr, "") or "").lower())
    return " ".join(parts)


def _is_food(obj):
    if _db(obj, "is_food_scrap", False) or _db(obj, "is_food", False):
        return True
    if str(_db(obj, "consumable_type", "") or "").lower() in ("food", "scrap", "meat", "bread"):
        return True
    blob = _blob(obj)
    return any(w in blob for w in ("food", "scrap", "bread", "meat", "cheese", "apple", "ration",
                                   "jerky", "fish", "sausage", "stew", "berry", "berries", "fruit"))


def _is_weapon(obj):
    return str(_db(obj, "category", "") or "").lower() == "weapon"


def _name_has(obj, words):
    blob = _blob(obj)
    return any(w in blob for w in words)


def _is_armor(obj):
    return str(_db(obj, "category", "") or "").lower() == "armor"


# Generic category words. Used only when no object name matches the query.
CATEGORIES = {
    "food": _is_food,
    "foods": _is_food,
    "scrap": lambda o: bool(_db(o, "is_food_scrap", False)) or "scrap" in _blob(o),
    "scraps": lambda o: bool(_db(o, "is_food_scrap", False)) or "scrap" in _blob(o),
    "weapon": _is_weapon,
    "weapons": _is_weapon,
    "sword": lambda o: _name_has(o, ("sword", "blade", "sabre", "saber", "scimitar", "cutlass", "falchion")),
    "axe": lambda o: _name_has(o, ("axe", "hatchet")),
    "dagger": lambda o: _name_has(o, ("dagger", "knife", "dirk", "stiletto")),
    "mace": lambda o: _name_has(o, ("mace",)),
    "club": lambda o: _name_has(o, ("club", "cudgel")),
    "staff": lambda o: _name_has(o, ("staff",)),
    "wand": lambda o: _name_has(o, ("wand",)),
    "knuckles": lambda o: _name_has(o, ("knuckle",)),
    "spear": lambda o: _name_has(o, ("spear", "lance", "pike")),
    "armor": _is_armor,
    "armour": _is_armor,
    "potion": lambda o: _name_has(o, ("potion",)),
    "coin": lambda o: bool(_db(o, "is_coin_pile", False)),
    "coins": lambda o: bool(_db(o, "is_coin_pile", False)),
    "corpse": lambda o: bool(_db(o, "is_corpse", False)),
}


def is_food(obj):
    return _is_food(obj)


class Query:
    def __init__(self, raw):
        self.raw = raw
        self.text = ""
        self.ordinal = None
        self.all = False
        self.all_noun = ""


def _ordinal_value(word):
    word = word.lower()
    if word in ORDINALS:
        return ORDINALS[word]
    m = _ORD_SUFFIX.match(word) or _DOT_NUMBER.match(word)
    if m:
        return int(m.group(1))
    return None


def parse_query(text):
    q = Query(text or "")
    words = (text or "").strip().lower().split()
    # leading articles
    while words and words[0] in ARTICLES:
        words.pop(0)
    if words and words[0] == "all":
        q.all = True
        rest = words[1:]
        while rest and rest[0] in ARTICLES:
            rest.pop(0)
        q.all_noun = " ".join(rest)
        q.text = q.all_noun
        return q
    if words:
        m = _DOT_PREFIX.match(words[0])
        if m:
            q.ordinal = int(m.group(1))
            words[0] = m.group(2)
    if words and q.ordinal is None:
        value = _ordinal_value(words[0])
        if value is not None and len(words) > 1:
            q.ordinal = value
            words = words[1:]
            while words and words[0] in ARTICLES:
                words.pop(0)
    if len(words) > 1:
        value = _ordinal_value(words[-1])
        if value is None and words[-1].isdigit():
            value = int(words[-1])
        if value is not None:
            q.ordinal = value
            words = words[:-1]
    text2 = " ".join(words)
    # hyphen form "staff-2"
    m = re.match(r"^(.*\S)-(\d+)$", text2)
    if m and q.ordinal is None:
        text2, q.ordinal = m.group(1), int(m.group(2))
    q.text = text2.strip()
    return q


def _names(obj):
    names = [obj.key]
    try:
        names.extend(obj.aliases.all())
    except Exception:
        pass
    names = [n.lower() for n in names if n]
    if names and ("steel dancer" in names[0] or "blade dancer" in names[0]):
        from world.guild_display import rename_dancers
        shown = rename_dancers(names[0])
        if shown not in names:
            names.append(shown)
    return names


def _words(text):
    return [w for w in re.split(r"[\s:]+", text.lower()) if w]


def _word_prefix_match(query_words, name):
    words = _words(name)
    pos = 0
    for qw in query_words:
        while pos < len(words) and not words[pos].startswith(qw):
            pos += 1
        if pos >= len(words):
            return False
        pos += 1
    return True


def _is_exit(obj):
    return obj.destination is not None


def visible_candidates(caller, include_inventory=True, include_room=True, include_self=True):
    found = []
    if include_inventory:
        found.extend(o for o in caller.contents if not _is_exit(o))
    location = caller.location
    if include_room and location:
        found.extend(o for o in location.contents if not _is_exit(o))
    if include_self:
        found.append(caller)
    unique = []
    for obj in found:
        if obj not in unique and obj.access(caller, "view"):
            unique.append(obj)
    return unique


def match_candidates(candidates, text):
    """Return matching objects for a plain (article free) query."""
    query = (text or "").lower().strip()
    if not query:
        return []
    exact = [o for o in candidates if query in _names(o)]
    if exact:
        return exact
    qwords = _words(query)
    matches = []
    for obj in candidates:
        names = _names(obj)
        if any(_word_prefix_match(qwords, n) or n.startswith(query) or query in n for n in names):
            matches.append(obj)
    if matches:
        return matches
    # Nothing matched by name: try a generic category word (food, weapon, sword...).
    pred = CATEGORIES.get(query)
    if pred is not None:
        for obj in candidates:
            try:
                if pred(obj):
                    matches.append(obj)
            except Exception:
                pass
    return matches


def resolve(caller, text, candidates=None):
    """Resolve one target.

    Returns (obj, error, query). obj is None when nothing matched or when the
    query is "all" (use resolve_many for all). error is a message or None.
    """
    if candidates is None:
        candidates = visible_candidates(caller)
    q = parse_query(text)
    if q.all:
        return None, None, q
    matches = match_candidates(candidates, q.text)
    if not matches:
        return None, None, q
    if q.ordinal is not None:
        if 1 <= q.ordinal <= len(matches):
            return matches[q.ordinal - 1], None, q
        return None, None, q
    return matches[0], None, q


def resolve_many(caller, text, candidates=None):
    """Resolve a target that may be "all" or "all <noun>".

    Returns (objects, query). For a single target the list has at most one item.
    """
    if candidates is None:
        candidates = visible_candidates(caller)
    q = parse_query(text)
    if q.all:
        if not q.all_noun:
            return list(candidates), q
        return match_candidates(candidates, q.all_noun), q
    obj, _, q = resolve(caller, text, candidates)
    return ([obj] if obj else []), q
