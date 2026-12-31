"""
Standard schema and loader for modular HOLM area packs.

An area pack is one playable zone (a stretch of coast, a dungeon, a city
quarter) written as plain data. Packs live in this package as Python modules
(for example coastlines.py) or as JSON files (for example
packs/verdant_holm_newbie_forest.json). Importing a pack never touches the
Evennia database, so every pack can be validated offline. Wiring packs into
the live world is a separate, deliberate integration step.

Canonical room schema (one dict per room):

    key         unique room id inside the pack, e.g. "cl_quays"
    name        room title shown to players
    desc        room description (literary prose, metric units)
    exits       {direction: destination}. Destination is a room key in the
                same pack, or an external id such as a Valenholm room "I_2_26",
                or "pack_id:room_key" for a room in another pack.
    width_m     fighting width in meters (float, above 0)
    ceiling_m   ceiling height in meters, or None for open sky
    enclosure   one of open, tight, confined (aliases accepted:
                tunnel -> tight, enclosed -> confined,
                semi_enclosed -> open). enclosure_engine holds the
                matching world.sensory_geometry label.
    sound_mask  one of quiet, surf_roar, thunderstorm, screams, market_din
    sight_mask  one of clear, fog, smoke, darkness, blinding_spray
    monsters    list of monster ids that spawn in this room
    zone        zone id (defaults to the pack id)
    island      HOLM island id, e.g. "illium_holm"

Existing packs that use "id"/"title" for rooms are accepted and normalized.
None for a mask means "no mask" and is normalized to quiet / clear.

Canonical pack schema:

    pack_id, name, island, zone, level_band [min, max] (optional),
    rooms [room...], monsters [monster...], loot, quests, entrances,
    source (optional reference note)

Command line:
    python3 loader.py                 validate every pack in this folder
    python3 loader.py coastlines      validate one pack
    python3 loader.py --json out.json dump all normalized packs
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import os
import sys
from typing import Any, Dict, Iterable, List, Optional, Tuple

AREAS_DIR = os.path.dirname(os.path.abspath(__file__))

# Canonical enclosure labels are the ones in DESIGN_VISION section 33:
# open, tight, confined. The sensory_geometry engine uses its own names
# (semi_enclosed, enclosed, tunnel), which are accepted as aliases.
ENCLOSURES: Tuple[str, ...] = ("open", "tight", "confined")
ENCLOSURE_ALIASES: Dict[str, str] = {
    "open": "open",
    "tight": "tight",
    "tunnel": "tight",
    "confined": "confined",
    "enclosed": "confined",
    "semi_enclosed": "open",
    "semi-enclosed": "open",
}
# How each canonical label maps onto world.sensory_geometry.ENCLOSURES.
ENGINE_ENCLOSURE: Dict[str, str] = {
    "open": "open",
    "tight": "tunnel",
    "confined": "enclosed",
}

SOUND_MASKS: Tuple[str, ...] = ("quiet", "surf_roar", "thunderstorm", "screams", "market_din")
SIGHT_MASKS: Tuple[str, ...] = ("clear", "fog", "smoke", "darkness", "blinding_spray")

DIRECTIONS: Tuple[str, ...] = (
    "north", "south", "east", "west", "northeast", "northwest",
    "southeast", "southwest", "up", "down", "in", "out",
)
OPPOSITE: Dict[str, str] = {
    "north": "south", "south": "north", "east": "west", "west": "east",
    "northeast": "southwest", "southwest": "northeast",
    "northwest": "southeast", "southeast": "northwest",
    "up": "down", "down": "up", "in": "out", "out": "in",
}

ROOM_REQUIRED: Tuple[str, ...] = (
    "key", "name", "desc", "exits", "width_m", "ceiling_m", "enclosure",
    "sound_mask", "sight_mask", "monsters", "zone", "island",
)

DASHES = (("\u2014", "em dash"), ("\u2013", "en dash"))

# Module file names that are never area packs.
NON_PACK_MODULES = {"__init__", "loader"}


class AreaPackError(ValueError):
    """Raised when a pack cannot be read or fails validation in strict mode."""


# ---------------------------------------------------------------------------
# Discovery and reading
# ---------------------------------------------------------------------------

def discover_packs(directory: str = AREAS_DIR) -> List[str]:
    """Return pack references (module names or JSON paths) found in directory.

    Python modules whose name starts with "_" are treated as drafts and
    skipped. JSON packs are read from directory and from directory/packs.
    """
    found: List[str] = []
    if not os.path.isdir(directory):
        return found
    for fn in sorted(os.listdir(directory)):
        path = os.path.join(directory, fn)
        if fn.endswith(".py") and not fn.startswith("_"):
            if fn[:-3] not in NON_PACK_MODULES:
                found.append(fn[:-3])
        elif fn.endswith(".json") and fn != "manifest.json":
            found.append(path)
    packs_dir = os.path.join(directory, "packs")
    if os.path.isdir(packs_dir):
        for fn in sorted(os.listdir(packs_dir)):
            if fn.endswith(".json"):
                found.append(os.path.join(packs_dir, fn))
    return found


def _load_module(ref: str):
    if ref.endswith(".py") or os.path.sep in ref:
        path = ref if os.path.isabs(ref) else os.path.join(AREAS_DIR, ref)
        name = "holm_area_" + os.path.splitext(os.path.basename(path))[0]
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise AreaPackError("cannot load module from %s" % ref)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    # Plain module name inside this package. Make sure the package dir is importable.
    if AREAS_DIR not in sys.path:
        sys.path.insert(0, AREAS_DIR)
    parent = os.path.dirname(AREAS_DIR)
    if parent not in sys.path:
        sys.path.insert(0, parent)
    try:
        return importlib.import_module("world.areas." + ref)
    except ImportError:
        return importlib.import_module(ref)


def read_pack(ref: Any) -> Dict[str, Any]:
    """Read a pack from a dict, a JSON path, a module name or a module object.

    Returns the raw pack dict (not yet normalized).
    """
    if isinstance(ref, dict):
        return dict(ref)
    if not isinstance(ref, str):
        mod = ref
        ref = getattr(mod, "__name__", "module")
    elif ref.endswith(".json"):
        path = ref if os.path.isabs(ref) else os.path.join(AREAS_DIR, ref)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise AreaPackError("%s: JSON pack must be an object" % ref)
        data.setdefault("pack_id", os.path.splitext(os.path.basename(path))[0])
        data["_source_file"] = path
        return data
    else:
        mod = _load_module(ref)

    if hasattr(mod, "AREA") and isinstance(mod.AREA, dict):
        data = dict(mod.AREA)
    elif hasattr(mod, "AREA_PACK") and isinstance(mod.AREA_PACK, dict):
        data = dict(mod.AREA_PACK)
    else:
        data = {}
        for attr, target in (
            ("ROOMS", "rooms"), ("MONSTERS", "monsters"), ("LOOT", "loot"),
            ("QUESTS", "quests"), ("ENTRANCES", "entrances"),
            ("AREA_ID", "pack_id"), ("AREA_NAME", "name"),
            ("ISLAND", "island"), ("ZONE", "zone"), ("LEVEL_BAND", "level_band"),
        ):
            if hasattr(mod, attr):
                data[target] = getattr(mod, attr)
    data.setdefault("pack_id", os.path.basename(str(ref)).replace(".py", ""))
    data["_source_file"] = getattr(mod, "__file__", str(ref))
    return data


# ---------------------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------------------

def _first(d: Dict[str, Any], *keys: str, default: Any = None) -> Any:
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return default


def _num(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return float(value)
    return value


def normalize_room(raw: Dict[str, Any], pack_id: str, island: Optional[str],
                   zone: Optional[str]) -> Dict[str, Any]:
    room = dict(raw)
    room["key"] = _first(raw, "key", "id")
    room["name"] = _first(raw, "name", "title")
    room["desc"] = _first(raw, "desc", "description", default="")
    exits = raw.get("exits") or {}
    room["exits"] = dict(exits) if isinstance(exits, dict) else exits
    room["width_m"] = _num(raw.get("width_m"))
    room["ceiling_m"] = _num(raw.get("ceiling_m"))
    enc = raw.get("enclosure")
    room["enclosure"] = ENCLOSURE_ALIASES.get(enc, enc) if isinstance(enc, str) else enc
    if isinstance(enc, str) and enc != room["enclosure"]:
        room["enclosure_source"] = enc
    room["enclosure_engine"] = ENGINE_ENCLOSURE.get(room["enclosure"], room["enclosure"])
    sm = raw.get("sound_mask")
    room["sound_mask"] = "quiet" if sm in (None, "") else sm
    vm = raw.get("sight_mask")
    room["sight_mask"] = "clear" if vm in (None, "") else vm
    mons = raw.get("monsters") or []
    room["monsters"] = list(mons) if isinstance(mons, (list, tuple)) else mons
    room["zone"] = _first(raw, "zone", default=zone or pack_id)
    room["island"] = _first(raw, "island", default=island)
    return room


def normalize_pack(data: Dict[str, Any]) -> Dict[str, Any]:
    pack = dict(data)
    pack_id = _first(data, "pack_id", "area_id", "id", "key", default="unnamed_pack")
    pack["pack_id"] = pack_id
    pack["name"] = _first(data, "name", "area_name", "title", default=pack_id)
    pack["island"] = _first(data, "island", default="illium_holm")
    pack["zone"] = _first(data, "zone", default=pack_id)
    rooms_raw = data.get("rooms") or []
    if isinstance(rooms_raw, dict):
        rooms_raw = [dict(v, **({"key": k} if "key" not in v and "id" not in v else {}))
                     for k, v in rooms_raw.items()]
    rooms = [normalize_room(r, pack_id, pack["island"], pack["zone"])
             if isinstance(r, dict) else r for r in rooms_raw]
    monsters = list(data.get("monsters") or [])
    # Attach pack-level monsters to their rooms when rooms do not list them.
    by_room: Dict[str, List[str]] = {}
    for m in monsters:
        if isinstance(m, dict) and m.get("room"):
            mid = _first(m, "id", "key")
            if mid:
                by_room.setdefault(m["room"], []).append(mid)
    for r in rooms:
        if isinstance(r, dict) and not r.get("monsters") and r.get("key") in by_room:
            r["monsters"] = list(by_room[r["key"]])
    pack["rooms"] = rooms
    pack["monsters"] = monsters
    pack.setdefault("loot", {})
    pack.setdefault("quests", [])
    pack.setdefault("entrances", [])
    return pack


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def _dash_problems(obj: Any, where: str, out: List[str]) -> None:
    if isinstance(obj, str):
        for ch, label in DASHES:
            if ch in obj:
                out.append("%s contains %s" % (where, label))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _dash_problems(v, "%s.%s" % (where, k), out)
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            _dash_problems(v, "%s[%d]" % (where, i), out)


def validate_pack(pack: Dict[str, Any], known_external: Optional[Iterable[str]] = None,
                  check_dashes: bool = True) -> Dict[str, List[str]]:
    """Validate a normalized pack. Returns {"errors": [...], "warnings": [...]}.

    Errors break the pack (missing fields, duplicate keys, bad vocabulary,
    exits to unknown rooms inside the pack). Warnings flag things to review
    (one-way exits, exits that leave the pack, rooms nobody can reach).
    """
    errors: List[str] = []
    warnings: List[str] = []
    pid = pack.get("pack_id", "?")
    rooms = pack.get("rooms")
    if not isinstance(rooms, list) or not rooms:
        errors.append("%s: pack has no rooms" % pid)
        return {"errors": errors, "warnings": warnings}

    keys: Dict[str, Dict[str, Any]] = {}
    for i, r in enumerate(rooms):
        if not isinstance(r, dict):
            errors.append("%s: room #%d is not a dict" % (pid, i))
            continue
        rk = r.get("key")
        where = "%s/%s" % (pid, rk or "#%d" % i)
        for field in ROOM_REQUIRED:
            if field not in r:
                errors.append("%s: missing field %s" % (where, field))
        if not rk or not isinstance(rk, str):
            errors.append("%s: room key must be a non-empty string" % where)
        elif rk in keys:
            errors.append("%s: duplicate room key" % where)
        else:
            keys[rk] = r
        for field in ("name", "desc"):
            if not isinstance(r.get(field), str) or not r.get(field, "").strip():
                errors.append("%s: %s must be non-empty text" % (where, field))
        if not isinstance(r.get("exits"), dict):
            errors.append("%s: exits must be a dict of direction to destination" % where)
        w = r.get("width_m")
        if not isinstance(w, float) or isinstance(w, bool) or w <= 0:
            errors.append("%s: width_m must be a number above 0 (meters)" % where)
        c = r.get("ceiling_m")
        if c is not None and (not isinstance(c, float) or c <= 0):
            errors.append("%s: ceiling_m must be a number above 0 (meters) or None for open sky" % where)
        if r.get("enclosure") not in ENCLOSURES:
            errors.append("%s: enclosure %r not in %s" % (where, r.get("enclosure"), ", ".join(ENCLOSURES)))
        if r.get("sound_mask") not in SOUND_MASKS:
            errors.append("%s: sound_mask %r not in %s" % (where, r.get("sound_mask"), ", ".join(SOUND_MASKS)))
        if r.get("sight_mask") not in SIGHT_MASKS:
            errors.append("%s: sight_mask %r not in %s" % (where, r.get("sight_mask"), ", ".join(SIGHT_MASKS)))
        if not isinstance(r.get("monsters"), list):
            errors.append("%s: monsters must be a list" % where)
        if r.get("enclosure") == "open" and isinstance(w, float) and w < 2.0:
            warnings.append("%s: open room narrower than 2 m" % where)
        if r.get("enclosure") == "tight" and isinstance(w, float) and w > 3.0:
            warnings.append("%s: tight room wider than 3 m" % where)

    external = set(known_external or ())
    for ent in pack.get("entrances") or []:
        if isinstance(ent, dict):
            for k in ("illium_room", "from_room", "external_room"):
                if ent.get(k):
                    external.add(ent[k])

    links: Dict[str, set] = {k: set() for k in keys}
    for rk, r in keys.items():
        exits = r.get("exits")
        if not isinstance(exits, dict):
            continue
        for direction, dest in exits.items():
            if not isinstance(dest, str) or not dest:
                errors.append("%s/%s: exit %r has no destination" % (pid, rk, direction))
                continue
            if direction not in DIRECTIONS and not direction.islower():
                warnings.append("%s/%s: unusual exit direction %r" % (pid, rk, direction))
            if dest in keys:
                links[rk].add(dest)
                back = keys[dest].get("exits")
                if isinstance(back, dict) and rk not in back.values():
                    warnings.append("%s/%s: exit %s to %s has no way back" % (pid, rk, direction, dest))
            elif ":" in dest or dest in external or dest[:2] in ("I_", "S_", "A_") or dest.startswith(("uc_", "ag_")):
                pass  # link out of this pack, checked by the integrator
            else:
                errors.append("%s/%s: exit %s leads to unknown room %r" % (pid, rk, direction, dest))

    # Reachability from the first room, following links in both directions.
    undirected: Dict[str, set] = {k: set(v) for k, v in links.items()}
    for a, dests in links.items():
        for b in dests:
            undirected[b].add(a)
    start = rooms[0].get("key") if isinstance(rooms[0], dict) else None
    if start in undirected:
        seen, stack = set(), [start]
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(undirected[cur] - seen)
        for k in keys:
            if k not in seen:
                warnings.append("%s/%s: not connected to %s" % (pid, k, start))

    monster_ids = set()
    for m in pack.get("monsters") or []:
        if isinstance(m, dict):
            mid = _first(m, "id", "key")
            if mid in monster_ids:
                errors.append("%s: duplicate monster %s" % (pid, mid))
            monster_ids.add(mid)
            if m.get("room") and m["room"] not in keys:
                errors.append("%s: monster %s placed in unknown room %s" % (pid, mid, m["room"]))
    for rk, r in keys.items():
        for mid in r.get("monsters") or []:
            if monster_ids and mid not in monster_ids:
                warnings.append("%s/%s: lists monster %s not defined in pack" % (pid, rk, mid))

    lb = pack.get("level_band")
    if lb is not None and (not isinstance(lb, (list, tuple)) or len(lb) != 2):
        errors.append("%s: level_band must be [min, max]" % pid)

    if check_dashes:
        _dash_problems({k: v for k, v in pack.items() if not k.startswith("_")}, str(pid), errors)

    return {"errors": errors, "warnings": warnings}


# ---------------------------------------------------------------------------
# Public loading API
# ---------------------------------------------------------------------------

def load_pack(ref: Any, strict: bool = True,
              known_external: Optional[Iterable[str]] = None) -> Dict[str, Any]:
    """Read, normalize and validate one pack. Raises AreaPackError on errors when strict."""
    from world.island_species import normalize_area_pack
    pack = normalize_area_pack(normalize_pack(read_pack(ref)))
    result = validate_pack(pack, known_external=known_external)
    pack["_validation"] = result
    if strict and result["errors"]:
        raise AreaPackError("; ".join(result["errors"]))
    return pack


def load_all(directory: str = AREAS_DIR, strict: bool = False) -> Dict[str, Dict[str, Any]]:
    """Load every discovered pack. Returns {pack_id: pack}."""
    out: Dict[str, Dict[str, Any]] = {}
    for ref in discover_packs(directory):
        try:
            pack = load_pack(ref, strict=strict)
        except Exception as exc:  # keep going so one bad pack does not hide the rest
            out[str(ref)] = {"pack_id": str(ref), "rooms": [],
                             "_validation": {"errors": ["load failed: %s" % exc], "warnings": []}}
            continue
        out[pack["pack_id"]] = pack
    return out


def cross_pack_problems(packs: Dict[str, Dict[str, Any]]) -> List[str]:
    """Check exits written as "pack_id:room_key" and duplicate room keys across packs."""
    problems: List[str] = []
    owner: Dict[str, str] = {}
    for pid, pack in packs.items():
        for r in pack.get("rooms") or []:
            if isinstance(r, dict) and r.get("key"):
                if r["key"] in owner and owner[r["key"]] != pid:
                    problems.append("room key %s used in both %s and %s" % (r["key"], owner[r["key"]], pid))
                owner.setdefault(r["key"], pid)
    for pid, pack in packs.items():
        for r in pack.get("rooms") or []:
            if not isinstance(r, dict) or not isinstance(r.get("exits"), dict):
                continue
            for d, dest in r["exits"].items():
                if isinstance(dest, str) and ":" in dest:
                    tp, _, tr = dest.partition(":")
                    if tp not in packs:
                        problems.append("%s/%s: exit %s targets unknown pack %s" % (pid, r.get("key"), d, tp))
                    elif tr not in {x.get("key") for x in packs[tp].get("rooms") or [] if isinstance(x, dict)}:
                        problems.append("%s/%s: exit %s targets unknown room %s" % (pid, r.get("key"), d, dest))
    return problems


def summary(packs: Dict[str, Dict[str, Any]]) -> str:
    lines = []
    for pid, pack in packs.items():
        v = pack.get("_validation", {"errors": [], "warnings": []})
        lines.append("%s: %d rooms, %d monsters, %d errors, %d warnings" % (
            pid, len(pack.get("rooms") or []), len(pack.get("monsters") or []),
            len(v["errors"]), len(v["warnings"])))
        for e in v["errors"]:
            lines.append("  ERROR " + e)
        for w in v["warnings"]:
            lines.append("  warn  " + w)
    for p in cross_pack_problems(packs):
        lines.append("  CROSS " + p)
    return "\n".join(lines) if lines else "no packs found"


def main(argv: List[str]) -> int:
    if "--json" in argv:
        i = argv.index("--json")
        out_path = argv[i + 1]
        packs = load_all()
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(packs, f, indent=1, ensure_ascii=False)
        print(summary(packs))
        return 0
    refs = [a for a in argv if not a.startswith("--")]
    if refs:
        packs = {}
        for ref in refs:
            p = load_pack(ref, strict=False)
            packs[p["pack_id"]] = p
    else:
        packs = load_all()
    print(summary(packs))
    bad = any(p.get("_validation", {}).get("errors") for p in packs.values())
    return 1 if bad else 0




# ---------------------------------------------------------------------------
# Live Evennia spawner for Wave 1 areas (Coastlines & Cockroach Lair)
# ---------------------------------------------------------------------------

def _find_by_tag(key, category):
    from evennia.utils.search import search_object_by_tag
    found = search_object_by_tag(key=key, category=category)
    return found[0] if found else None


PACK_TAG_CATEGORIES = {
    "coastlines": "coast_id",
    "cockroach_lair": "roach_id",
    "illium_outskirts": "outskirts_id",
    "ravenmoor": "ravenmoor_id",
    "verdant_holm": "verdant_id",
    "frostmere": "frostmere_id",
    "sunward_twinned": "sunward_id",
    "hell": "hell_id",
}


def _resolve_external_room(rid):
    rid = str(rid)
    if ":" in rid:
        pack, _, room = rid.partition(":")
        cat = PACK_TAG_CATEGORIES.get(pack)
        if cat:
            return _find_by_tag(room, cat)
    for cat in ("illium_id", "undercroft_id", "coast_id", "roach_id"):
        obj = _find_by_tag(rid, cat)
        if obj is not None:
            return obj
    return None


def _upsert_area_exit(eid, tag_cat, direction, aliases, source, dest):
    from evennia.utils.create import create_object
    ex = _find_by_tag(eid, tag_cat)
    created = False
    if ex is None:
        ex = create_object("typeclasses.exits.Exit", key=direction, location=source, destination=dest)
        ex.tags.add(eid, category=tag_cat)
        created = True
    else:
        ex.key = direction
        ex.location = source
        ex.destination = dest
    ex.aliases.clear()
    for al in (aliases or []):
        ex.aliases.add(al)
    return ex, created


def _kits_db(spec):
    from types import SimpleNamespace
    keys = ("desc", "mob_class", "role", "archetype", "reboot_archetype",
            "combat_archetype", "wielded", "equipment", "weapon_type",
            "int", "wis", "str", "sp", "max_sp", "intelligence", "wisdom", "strength")
    values = {k: spec.get(k) for k in keys}
    values["short_name"] = spec.get("short") or spec.get("key")
    return SimpleNamespace(**values)


def spawn_area_module(mod, only_monster=None, location=None):
    """Idempotently spawn or update all rooms, exits, entrances, and monsters from a Wave 1 area module."""
    from evennia.utils.create import create_object

    tag_cat = getattr(mod, "TAG", None) or PACK_TAG_CATEGORIES.get(mod.AREA_ID) or (mod.AREA_ID + "_id")
    mon_cat = getattr(mod, "MONSTER_TAG", None) or (mod.AREA_ID + "_monster")
    exit_aliases = getattr(mod, "EXIT_ALIASES", {})
    stats = {"rooms_created": 0, "rooms_updated": 0, "exits_created": 0, "monsters_created": 0}
    room_map = {}

    from world import monster_respawn

    rooms = []
    for raw in mod.ROOMS:
        spec = dict(raw)
        spec["id"] = spec.get("id") or spec.get("key")
        spec["title"] = spec.get("title") or spec.get("name")
        from world import island_species as _sp
        _i = (_sp.area_island(None, spec["id"], spec.get("zone"))
              or _sp.canonical(spec.get("island"))
              or _sp.area_island(mod.AREA_ID))
        if _i and _i != "aethelgard" and not spec.get("safe"):
            _title = str(spec["title"] or "")
            _new = _sp.reskin_name(_title, _i)
            if _new != _title:
                spec["title"] = _new
                spec["desc"] = _sp.reskin_text(spec.get("desc") or "", _i)
        rooms.append(spec)

    for spec in rooms:
        rid = spec["id"]
        obj = _find_by_tag(rid, tag_cat)
        if obj is None:
            obj = create_object("typeclasses.rooms.Room", key=spec["title"])
            obj.tags.add(rid, category=tag_cat)
            stats["rooms_created"] += 1
        else:
            obj.key = spec["title"]
            stats["rooms_updated"] += 1
        obj.db.desc = spec["desc"]
        obj.db.area_id = mod.AREA_ID
        try:
            from world import monster_grading as MG
            obj.db.area_favor = MG.area_favor_tag(mod.AREA_ID)
        except Exception:
            pass
        obj.db.room_id = rid
        obj.db.width_m = float(spec.get("width_m") or 10.0)
        obj.db.ceiling_m = float(spec["ceiling_m"]) if spec.get("ceiling_m") is not None else 20.0
        obj.db.enclosure = spec.get("enclosure") or "open"
        obj.db.sound_mask = spec.get("sound_mask") or "quiet"
        obj.db.sight_mask = spec.get("sight_mask") or "clear"
        obj.db.noise = spec.get("noise") or "quiet"
        obj.db.visibility = spec.get("visibility") or "clear"
        obj.db.terrain = spec.get("terrain") or "land"
        obj.db.safe = bool(spec.get("safe", False))
        band = spec.get("level_band") or getattr(mod, "LEVEL_BAND", None)
        if band:
            obj.db.level_band = list(band)
        room_map[rid] = obj

    for spec in rooms:
        src = room_map[spec["id"]]
        for direction, dest_id in (spec.get("exits") or {}).items():
            dest = room_map.get(dest_id) or _resolve_external_room(dest_id)
            if dest is None:
                continue
            eid = "ex_%s_%s" % (spec["id"], direction)
            _, created = _upsert_area_exit(
                eid, tag_cat, direction, exit_aliases.get(direction, []), src, dest
            )
            if created:
                stats["exits_created"] += 1

    for ent in getattr(mod, "ENTRANCES", []):
        ext_id = ent.get("illium_room") or ent.get("undercroft_room") or ent.get("external_room")
        if not ext_id:
            continue
        ext_room = _resolve_external_room(ext_id)
        area_room = room_map.get(ent.get("area_room"))
        if ext_room is None or area_room is None:
            continue
        direction = ent["direction"]
        eid = "ent_%s_%s_%s" % (mod.AREA_ID, ext_id, direction)
        _, created = _upsert_area_exit(
            eid, tag_cat, direction, exit_aliases.get(direction, []), ext_room, area_room
        )
        if created:
            stats["exits_created"] += 1

    pending = monster_respawn.all_pending()
    for mspec in getattr(mod, "MONSTERS", []):
        mid = mspec["id"]
        if only_monster is not None and str(mid) != str(only_monster):
            continue
        room = room_map.get(mspec["room"])
        if room is None:
            continue
        home_room = room
        spawn_info = {
            "area_id": str(mod.AREA_ID),
            "module": mod.__name__,
            "mob_id": str(mid),
            "category": str(mon_cat),
            "home_room": home_room.id,
        }
        existing = _find_by_tag(mid, mon_cat)
        if existing is not None:
            if "npc" not in (mspec.get("flags") or []) and not existing.db.area_spawn:
                existing.db.area_spawn = spawn_info
            continue
        if "area:%s:%s" % (mon_cat, mid) in pending:
            continue
        if location is not None:
            room = location
        mspec = dict(mspec)
        if "npc" not in (mspec.get("flags") or []):
            from world import island_species as _sp
            from world.island_species_runtime import island_of as _island_of
            _i = _island_of(room)
            if _i:
                _old = mspec["key"]
                _new = _sp.reskin_name(_old, _i)
                if _new != _old:
                    from world import monsters as _monsters
                    mspec.setdefault("sentient", _monsters.is_sentient_monster(mspec))
                    mspec["original_species_name"] = _old
                    mspec["original_short_name"] = mspec.get("short") or _old
                    mspec["key"] = _new
                    mspec["short"] = _sp.reskin_text(mspec.get("short") or _old, _i)
                    from world import anatomy as _anatomy, mob_reboot_kits as _kits
                    mspec["original_anatomy"] = _anatomy.archetype_for(str(_old))
                    from types import SimpleNamespace as _NS
                    _orig = _NS(key=_old, db=_kits_db(mspec), tags=None)
                    mspec["original_archetype"] = _kits.infer_mob_archetype(_orig)
                    mspec["desc"] = _sp.native_description(_new, _i)
                    mspec["aliases"] = [_sp.reskin_text(a, _i) for a in mspec.get("aliases", [])]
                else:
                    _reason = _sp.outlier_reason(_old, _i)
                    if _reason:
                        mspec["desc"] = (str(mspec.get("desc") or "").rstrip() + " " + _reason).strip()
                        mspec["species_story"] = _reason
        if "npc" in (mspec.get("flags") or []):
            mon = create_object("typeclasses.objects.Object", key=mspec["key"], location=room)
            mon.locks.add("get:false()")
        else:
            mon = create_object("typeclasses.monsters.Monster", key=mspec["key"], location=room)
        mon.tags.add(mid, category=mon_cat)
        mon.aliases.clear()
        for al in mspec.get("aliases", []):
            mon.aliases.add(al)
        mon.db.short_name = mspec.get("short") or mspec["key"]
        mon.db.desc = mspec.get("desc", "")
        mon.db.level = int(mspec.get("level", 1))
        mon.db.max_hp = int(mspec.get("hp", 20))
        mon.db.hp = int(mspec.get("hp", 20))
        dmg = mspec.get("dmg") or [1, 3]
        mon.db.dmg_min = int(dmg[0])
        mon.db.dmg_max = int(dmg[1])
        mon.db.xp_reward = int(mspec.get("xp", 15))
        mon.db.attack_verb = mspec.get("attack", "hits")
        if mspec.get("original_species_name"):
            mon.db.species_original_name = mspec["original_species_name"]
            mon.db.species_original_short_name = mspec["original_short_name"]
            mon.db.sentient = mspec["sentient"]
            mon.db.anatomy_profile = mspec["original_anatomy"]
            mon.db.reboot_archetype = mspec["original_archetype"]
        if mspec.get("species_story"):
            mon.db.species_story = mspec["species_story"]
        if "npc" not in (mspec.get("flags") or []):
            mon.db.area_spawn = spawn_info
            try:
                from world import monster_grading as MG
                MG.grade_monster(mon, area_id=mod.AREA_ID, preserve_newbie_l1_5=True)
            except Exception:
                pass
        stats["monsters_created"] += 1

    return stats


def spawn_wave1_areas():
    """Spawn or sync ONLY the completed Wave 1 areas: Coastlines and Cockroach Lair."""
    from world.areas import coastlines, cockroach_lair
    return {
        "coastlines": spawn_area_module(coastlines),
        "cockroach_lair": spawn_area_module(cockroach_lair),
    }


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))


def spawn_wave3_areas():
    """Spawn or sync the Wave 2 island packs and Hell (idempotent)."""
    from world.areas import frostmere, hell, illium_outskirts, ravenmoor, sunward_twinned, verdant_holm

    out = {}
    for mod in (illium_outskirts, ravenmoor, verdant_holm, frostmere, sunward_twinned, hell):
        out[mod.AREA_ID] = spawn_area_module(mod)
    return out
