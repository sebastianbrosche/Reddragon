"""
Equipment Kill-History and Provenance for HOLM.

Rare, boss, named, magic, and legendary gear tracks real gameplay provenance on
db.item_history:
  - first_owner: first player character to carry the item
  - owners: ordered list of unique bearers
  - owner_count: number of unique bearers
  - notable_kills: bosses (>= 50k XP) or Nemesis monsters slain while wielded/worn,
    stamped with date and live celestial moon phase
  - origin_note: optional factual note about where the piece was claimed

Provenance renders as a compact 1-to-2 line summary on look/examine, and ONLY
when real gameplay history exists (never invented filler).
"""

from collections.abc import Mapping
import time
from datetime import datetime, timezone

NOTABLE_BOSS_XP = 50_000
MAX_NOTABLE_KILLS = 25

TRACKED_RARITIES = frozenset({
    "rare", "epic", "legendary", "boss", "artifact", "mythic", "unique", "relic",
})


def _blank_history():
    return {
        "first_owner": None,
        "owners": [],
        "owner_count": 0,
        "notable_kills": [],
        "origin_note": None,
    }


def _name_of(obj):
    if obj is None:
        return ""
    if isinstance(obj, str):
        return obj.strip()
    db = getattr(obj, "db", None)
    if db is not None:
        n = getattr(db, "nemesis_name", None) or getattr(db, "short_name", None)
        if n:
            return str(n).strip()
    return str(getattr(obj, "key", "") or "").strip()


def _moon_stamp(when=None):
    """Return a concise moon phrase from world.celestial, e.g. 'Full Silver Moon'."""
    try:
        from world import celestial
        st = celestial.sky_state(when)
        moons = st.get("moons") or []
        if not moons:
            return "clear sky"
        # Pick the brightest moon at this moment so the stamp feels evocative.
        brightest = max(moons, key=lambda m: float(m.get("illumination", 0.0)))
        phase = brightest.get("phase") or "Waxing"
        name = brightest.get("name") or "Silver Moon"
        return "%s %s" % (phase, name)
    except Exception:
        return "quiet sky"


def _date_stamp(when=None):
    ts = time.time() if when is None else float(when)
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")


def tracks_history(item):
    """True if this item should automatically record gameplay provenance."""
    if item is None:
        return False
    db = getattr(item, "db", None)
    if db is None:
        return False
    if getattr(db, "item_history", None):
        return True
    if getattr(db, "track_history", False):
        return True
    if getattr(db, "boss_drop", False) or getattr(db, "is_legendary", False):
        return True
    if getattr(db, "nemesis_trophy", False) or getattr(db, "artifact", False):
        return True
    if getattr(db, "magic", False) or getattr(db, "weapon_proc", None):
        return True
    rarity = str(getattr(db, "rarity", "") or "").strip().lower()
    if rarity in TRACKED_RARITIES:
        return True
    tier = str(getattr(db, "tier", "") or "").strip().lower()
    if tier in TRACKED_RARITIES:
        return True
    return False


def get_history(item, create=False):
    """Return the normalized item_history dict (or None if absent and not create)."""
    if item is None:
        return None
    db = getattr(item, "db", None)
    if db is None:
        return None
    raw = getattr(db, "item_history", None)
    if not isinstance(raw, Mapping):
        if not create:
            return None
        raw = _blank_history()
        db.item_history = raw
        return raw
    # Normalize keys safely without mutating if not needed.
    hist = {
        "first_owner": raw.get("first_owner"),
        "owners": list(raw.get("owners") or []),
        "owner_count": int(raw.get("owner_count") or len(raw.get("owners") or [])),
        "notable_kills": list(raw.get("notable_kills") or []),
        "origin_note": raw.get("origin_note"),
    }
    return hist


def _save_history(item, hist):
    hist["owner_count"] = len(hist["owners"])
    item.db.item_history = hist
    return hist


def set_origin_note(item, note):
    """Attach a factual origin note to an item's provenance."""
    if item is None or not note:
        return None
    hist = get_history(item, create=True)
    hist["origin_note"] = str(note).strip()
    return _save_history(item, hist)


def record_owner(item, owner, force=False):
    """Record a player bearer on a qualifying item."""
    if item is None or owner is None:
        return None
    if not force and not tracks_history(item):
        return None
    owner_name = _name_of(owner)
    if not owner_name:
        return None
    hist = get_history(item, create=True)
    if not hist["first_owner"]:
        hist["first_owner"] = owner_name
    if owner_name not in hist["owners"]:
        hist["owners"].append(owner_name)
    return _save_history(item, hist)


def is_notable_foe(foe):
    """True for bosses (>= 50k XP), flagged bosses, or Nemesis monsters."""
    if foe is None:
        return False
    db = getattr(foe, "db", None)
    if db is None:
        return False
    if getattr(db, "is_nemesis", False):
        return True
    if getattr(db, "is_boss", False) or getattr(db, "raid_boss", False):
        return True
    xp = int(getattr(db, "xp_value", 0) or getattr(db, "xp", 0) or 0)
    return xp >= NOTABLE_BOSS_XP


def record_notable_kill(item, foe, bearer=None, when=None, force=False):
    """Log a notable boss or Nemesis kill onto a single item."""
    if item is None or foe is None:
        return None
    if not force and not tracks_history(item):
        return None
    if not force and not is_notable_foe(foe):
        return None
    hist = get_history(item, create=True)
    if bearer is not None:
        bname = _name_of(bearer)
        if bname:
            if not hist["first_owner"]:
                hist["first_owner"] = bname
            if bname not in hist["owners"]:
                hist["owners"].append(bname)
    else:
        bname = ""
    db = getattr(foe, "db", None)
    xp = int(getattr(db, "xp_value", 0) or getattr(db, "xp", 0) or 0) if db else 0
    entry = {
        "foe": _name_of(foe) or "a nameless horror",
        "xp": xp,
        "nemesis": bool(getattr(db, "is_nemesis", False)) if db else False,
        "bearer": bname,
        "date": _date_stamp(when),
        "moon": _moon_stamp(when),
    }
    kills = list(hist["notable_kills"])
    kills.append(entry)
    if len(kills) > MAX_NOTABLE_KILLS:
        kills = kills[-MAX_NOTABLE_KILLS:]
    hist["notable_kills"] = kills
    return _save_history(item, hist)


def _is_equipped(item):
    if getattr(item, "is_equipped", False):
        return True
    db = getattr(item, "db", None)
    if db is None:
        return False
    return bool(getattr(db, "wielded", False) or getattr(db, "worn_slot", None))


def record_notable_kill_for_character(character, foe, when=None):
    """Record a notable kill on all qualifying equipped gear of character."""
    if character is None or foe is None:
        return []
    if not is_notable_foe(foe):
        return []
    updated = []
    contents = getattr(character, "contents", None) or []
    for obj in contents:
        if _is_equipped(obj) and tracks_history(obj):
            if record_notable_kill(obj, foe, bearer=character, when=when) is not None:
                updated.append(obj)
    return updated


def format_provenance(item):
    """Render a compact 1-to-2 line provenance summary, or '' if no real history exists."""
    hist = get_history(item, create=False)
    if not hist:
        return ""
    first_owner = hist.get("first_owner")
    owner_count = int(hist.get("owner_count") or len(hist.get("owners") or []))
    kills = hist.get("notable_kills") or []
    origin = hist.get("origin_note")
    if not first_owner and not kills and not origin:
        return ""

    lines = []
    parts = []
    if origin:
        parts.append(origin.rstrip(".") + ".")
    if first_owner:
        if owner_count <= 1:
            parts.append("First carried by %s." % first_owner)
        else:
            parts.append("First carried by %s (%d bearers)." % (first_owner, owner_count))
    if parts:
        lines.append("Provenance: " + " ".join(parts))

    if kills:
        last = kills[-1]
        foe = last.get("foe") or "a notable foe"
        date = last.get("date") or ""
        moon = last.get("moon") or ""
        stamp = ", ".join(p for p in (date, ("under " + moon) if moon else "") if p)
        if len(kills) == 1:
            lines.append("Notable kill: %s (%s)." % (foe, stamp) if stamp else "Notable kill: %s." % foe)
        else:
            lines.append(
                "Notable kills: %d (latest: %s, %s)." % (len(kills), foe, stamp)
                if stamp else "Notable kills: %d (latest: %s)." % (len(kills), foe)
            )
    return "\n".join(lines)
