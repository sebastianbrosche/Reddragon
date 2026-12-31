"""Offline English dictionary and personal vocabulary for HOLM.

Dictionary data: Simple English Wiktionary (CC BY-SA 4.0) and Princeton
WordNet 3.0. See world/glossary_data/LICENSE.txt. No network access.
"""
import base64
import functools
import lzma
import gzip
import importlib
import json
import re
import sqlite3
import threading
from pathlib import Path

DATA = Path(__file__).resolve().parent / "glossary_data"
ATTR = "holm_saved_words"
MAX_SAVED = 200
PAGE_SIZE = 5

_lock = threading.RLock()
_conn = None
_lexicon = None
_custom_aliases = {}


def normalize(text):
    s = str(text or "").strip().lower().replace("’", "'").replace("‘", "'")
    s = s.strip(" \t\r\n\"“”.,!?;:()[]<>")
    s = s.replace("_", " ")
    return " ".join(s.split())


def clean(text):
    s = re.sub(r"\s*[\u2013\u2014]\s*", ", ", str(text))
    # Prevent dictionary text or player input from becoming Evennia color markup.
    return " ".join(s.replace("|", "/").split())


def _db():
    global _conn
    with _lock:
        if _conn is None:
            packed = DATA / "english.sqlite.gz"
            parts = sorted((DATA / "english_parts").glob("part*.txt"))
            if parts:
                encoded = "".join("".join(p.read_text(encoding="ascii").split()) for p in parts)
                raw = lzma.decompress(base64.b64decode(encoded))
            else:
                raw = gzip.decompress(packed.read_bytes())
            conn = sqlite3.connect(":memory:", check_same_thread=False)
            conn.deserialize(raw)
            _conn = conn
        return _conn


def lexicon():
    global _lexicon, _custom_aliases
    with _lock:
        if _lexicon is None:
            _lexicon = json.loads((DATA / "holm_lexicon.json").read_text(encoding="utf8"))
            for key, entry in _lexicon.items():
                for alias in entry.get("aliases", []):
                    _custom_aliases.setdefault(normalize(alias), key)
        return _lexicon


def _custom(key):
    lx = lexicon()
    k = key if key in lx else _custom_aliases.get(key)
    if k is None:
        return None
    e = lx[k]
    return dict(key=k, word=e["word"], pos=e["pos"], meaning=e["meaning"],
                example=e["example"], source="holm")


def _english(key):
    row = _db().execute(
        "select key, word, pos, meaning, example, source from entries where key=?", (key,)
    ).fetchone()
    if row:
        return dict(zip(("key", "word", "pos", "meaning", "example", "source"), row))
    return None


def candidates(word):
    """Possible base forms of a regular English inflection."""
    out = []

    def put(x):
        if len(x) >= 2 and x not in out and x != word:
            out.append(x)

    if word.endswith("'s"):
        put(word[:-2])
    if word.endswith("ies") and len(word) > 4:
        put(word[:-3] + "y")
    if word.endswith("es") and len(word) > 3:
        put(word[:-2])
    if word.endswith("s") and not word.endswith("ss"):
        put(word[:-1])
    for suffix in ("ied", "ing", "ed", "er", "est", "ly"):
        if word.endswith(suffix) and len(word) > len(suffix) + 1:
            base = word[:-len(suffix)]
            if suffix == "ied":
                put(base + "y")
            put(base)
            put(base + "e")
            if len(base) > 2 and base[-1] == base[-2]:
                put(base[:-1])
            if suffix in ("er", "est", "ly") and base.endswith("i"):
                put(base[:-1] + "y")
    return out


@functools.lru_cache(maxsize=1024)
def _lookup(key, english_only=False):
    with _lock:
        if not english_only:
            e = _custom(key)
            if e:
                return e
        e = _english(key)
        if e:
            return e
        if not english_only and "-" in key:
            e = _custom(key.replace("-", " "))
            if e:
                return e
        spaced = key.replace("-", " ")
        if spaced != key:
            e = _english(spaced)
            if e:
                return e
        rows = _db().execute(
            "select base from aliases where form=? order by rank", (key,)
        ).fetchall()
        bases = [r[0] for r in rows]
        # Prefer the shortest plausible base when maps point through other inflections.
        if bases:
            first = bases[0]
            e = _english(first)
            if e:
                return e
        for c in candidates(key):
            if not english_only:
                e = _custom(c)
                if e:
                    return e
            e = _english(c)
            if e:
                return e
        if key.startswith("the "):
            return _lookup(key[4:], english_only)
        return None


def lookup(text, english_only=False):
    key = normalize(text)
    if not key or len(key) > 60:
        return None
    if not re.fullmatch(r"[a-z][a-z' -]*", key):
        return None
    with _lock:
        e = _lookup(key, bool(english_only))
    return dict(e) if e else None


def render(entry, asked=None):
    lines = [f"{entry['word']} ({entry['pos']})"]
    if entry.get("source") == "holm":
        lines.append("HOLM word")
    lines.append(entry["meaning"])
    lines.append("Example: " + entry["example"])
    return "\n".join(clean(x) for x in lines)


def saved(char):
    raw = char.attributes.get(ATTR, default=None) or []
    return [str(w) for w in raw]


def save(char, key):
    words = saved(char)
    if key in words:
        return "exists"
    if len(words) >= MAX_SAVED:
        return "full"
    words.insert(0, key)
    char.attributes.add(ATTR, words)
    return "saved"


def remove(char, text):
    key = normalize(text)
    words = saved(char)
    targets = {key}
    for english in (False, True):
        e = lookup(key, english_only=english)
        if e:
            targets.add(e["key"])
    if key in words:
        targets = {key}
    remaining = [w for w in words if w not in targets]
    if len(remaining) == len(words):
        return None
    char.attributes.add(ATTR, remaining)
    removed = next(w for w in words if w in targets)
    return removed


def recent_words(char, limit=3):
    """Return recently met words from the optional typing and reading statistics."""
    try:
        mod = importlib.import_module("world.literacy_stats")
    except ModuleNotFoundError as exc:
        if exc.name in ("world.literacy_stats", "world"):
            return []
        raise
    fn = getattr(mod, "recent_uncommon_words", None)
    if not callable(fn):
        return []
    try:
        result = []
        for item in fn(char, limit=max(limit * 3, 10)) or []:
            w = clean(item if isinstance(item, str) else "")
            if w and w.lower() not in [x.lower() for x in result]:
                result.append(w)
            if len(result) == limit:
                break
        return result
    except Exception:
        try:
            from evennia.utils import logger
            logger.log_trace("Glossary could not read recent words.")
        except Exception:
            pass
        return []


def render_saved(char, page=1):
    words = saved(char)
    lines = []
    if not words:
        lines.append("You have no saved words yet.")
        lines.append("Type define lantern save to keep a word here.")
    else:
        pages = (len(words) + PAGE_SIZE - 1) // PAGE_SIZE
        if page < 1 or page > pages:
            return f"Choose a page from 1 to {pages}."
        lines.append(f"Your saved words ({len(words)})")
        start = (page - 1) * PAGE_SIZE
        for i, key in enumerate(words[start:start + PAGE_SIZE]):
            e = lookup(key)
            if e:
                lines.append("")
                lines.append(clean(f"{e['word']} ({e['pos']})"))
                lines.append(clean(e["meaning"]))
            else:
                lines.append(clean(key))
        lines.append("")
        if pages > 1:
            if page < pages:
                lines.append(f"Page {page} of {pages}. Type mywords {page + 1} for more.")
            else:
                lines.append(f"Page {page} of {pages}.")
        lines.append("Type mywords remove <word> to forget a word.")
    recent = recent_words(char, 3)
    if recent:
        lines.append("")
        lines.append("Words you met recently:")
        for w in recent:
            lines.append(w)
        lines.append("Type define <word> to see what one means.")
    return "\n".join(lines)
