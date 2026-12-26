"""
Shared target resolution for Reddragon item commands.

Understands:
  articles        la a staff, la an amulet, get the circlet
  ordinals        2nd staff, second staff, 2. staff, staff 2, staff-2
  all             all, all balm
  names/aliases   exact match first, then word prefix / substring match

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
        value = _ordinal_value(words[0])
        if value is not None and len(words) > 1:
            q.ordinal = value
            words = words[1:]
            while words and words[0] in ARTICLES:
                words.pop(0)
    if len(words) > 1:
        value = _ordinal_value(words[-1])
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
    return [n.lower() for n in names if n]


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
