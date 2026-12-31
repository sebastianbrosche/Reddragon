"""
Portrait town for Valenholm (29 Dec 2026). Idempotent.

The old Valenholm street grid (about 300 street rooms, wider than a phone screen)
is replaced by a small portrait town described in data/illium_city.json.
This module removes the street rooms that the JSON no longer lists, after
moving everyone and everything standing in them to the nearest kept room.

Runs from build_onboarding(), which runs at server start and on the daily
reboot, after sync_illium(). Safe to run repeatedly.
"""

from collections import deque

from evennia.objects.models import ObjectDB
from evennia.utils.search import search_object_by_tag

TAG = "illium_id"

# Old street rooms that monsters, ecosystem or gates still name, mapped to the
# kept room that replaces them. Anything else falls back to graph distance.
REPLACEMENTS = {
    "I_12_30": "I_12_30",
}

FALLBACK_ROOM = "S_12_31"


def _illium_rooms():
    rooms = {}
    for obj in ObjectDB.objects.filter(db_tags__db_category=TAG, db_location__isnull=True):
        if obj.destination is not None:
            continue
        iid = obj.attributes.get("illium_id") or (obj.tags.get(category=TAG) or "")
        if iid:
            rooms[str(iid).upper()] = obj
    return rooms


def _is_exit(obj):
    return obj.destination is not None


def _nearest_kept(room, removed_ids, kept_ids):
    """Breadth first search over exits (both directions) to the nearest kept room."""
    seen = {room.id}
    queue = deque([room])
    while queue:
        cur = queue.popleft()
        neighbours = []
        for ex in cur.exits:
            if ex.destination is not None:
                neighbours.append(ex.destination)
        for ex in ObjectDB.objects.filter(db_destination=cur):
            if ex.location is not None:
                neighbours.append(ex.location)
        for nxt in neighbours:
            if nxt.id in seen:
                continue
            seen.add(nxt.id)
            if nxt.id in kept_ids:
                return nxt
            if nxt.id in removed_ids or nxt.location is None:
                queue.append(nxt)
    return None


def _move_contents(room, target):
    moved = 0
    for obj in list(room.contents):
        if _is_exit(obj):
            continue
        obj.move_to(target, quiet=True, move_type="teleport")
        moved += 1
    return moved


def _fix_prelogout(removed_to_target):
    fixed = 0
    for char in ObjectDB.objects.filter(db_typeclass_path__endswith="characters.Character"):
        loc = char.attributes.get("prelogout_location")
        if loc is not None and getattr(loc, "id", None) in removed_to_target:
            char.attributes.add("prelogout_location", removed_to_target[loc.id])
            fixed += 1
        if char.location is not None and char.location.id in removed_to_target:
            char.move_to(removed_to_target[char.location.id], quiet=True, move_type="teleport")
            fixed += 1
        home = char.home
        if home is not None and home.id in removed_to_target:
            char.home = removed_to_target[home.id]
            fixed += 1
    return fixed


def _fix_monster_homes(kept_keys, removed_to_key):
    """Point monster home_room_key and slot records at kept rooms."""
    fixed = 0
    for mon in ObjectDB.objects.filter(db_attributes__db_key="home_room_key").distinct():
        key = mon.attributes.get("home_room_key")
        if isinstance(key, str) and key.upper() not in kept_keys and key.upper() in removed_to_key:
            mon.db.home_room_key = removed_to_key[key.upper()]
            fixed += 1
    try:
        from evennia.scripts.models import ScriptDB

        for scr in ScriptDB.objects.filter(db_key="illium_monster_slots"):
            slots = scr.attributes.get("slots") or {}
            changed = False
            for slot in slots.values():
                if not isinstance(slot, dict):
                    continue
                for field in ("home_room_key", "current_room_key"):
                    key = slot.get(field)
                    if isinstance(key, str) and key.upper() not in kept_keys:
                        slot[field] = removed_to_key.get(key.upper(), FALLBACK_ROOM)
                        changed = True
                        fixed += 1
            if changed:
                scr.attributes.add("slots", slots)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    return fixed


def _allowed_links(data):
    allowed = set()
    rooms = data["rooms"]
    for rid, spec in rooms.items():
        for direction, dest in spec["exits"].items():
            allowed.add((rid.upper(), dest.upper()))
    link = data.get("guild_link") or {}
    if link.get("street"):
        allowed.add((link["street"].upper(), "ADV_GUILD_ENTRANCE"))
    # Shops placed by build_onboarding.move_shops.
    allowed.add(("S_12_31", "LANDMARK_WEA"))
    allowed.add(("S_12_31", "LANDMARK_AR"))
    allowed.add(("LANDMARK_WEA", "S_12_31"))
    allowed.add(("LANDMARK_AR", "S_12_31"))
    return allowed


def _iid(obj):
    if obj is None:
        return None
    if obj.tags.has("adv_guild_entrance", category="iom_id"):
        return "ADV_GUILD_ENTRANCE"
    val = obj.attributes.get("illium_id")
    return str(val).upper() if val else None


def apply_portrait_town():
    """Remove Valenholm rooms that the portrait JSON no longer lists."""
    from world.illium import load_data

    data = load_data()
    if not data.get("portrait"):
        return {"skipped": "json is not the portrait layout"}
    kept_keys = {k.upper() for k in data["rooms"]}
    rooms = _illium_rooms()
    kept = {k: r for k, r in rooms.items() if k in kept_keys}
    removed = {k: r for k, r in rooms.items() if k not in kept_keys}
    stats = {"kept": len(kept), "removed": len(removed), "moved": 0,
             "retargeted_exits": 0, "removed_links": 0}
    if not removed:
        stats.update(_tidy_links(kept, data))
        _fix_secret_anchors(kept)
        _map_newbie_cluster()
        return stats

    kept_ids = {r.id for r in kept.values()}
    removed_ids = {r.id for r in removed.values()}
    fallback = kept.get(FALLBACK_ROOM) or next(iter(kept.values()))
    removed_to_target = {}
    removed_to_key = {}
    id_to_key = {r.id: k for k, r in kept.items()}
    for key, room in removed.items():
        target = _nearest_kept(room, removed_ids, kept_ids) or fallback
        removed_to_target[room.id] = target
        removed_to_key[key] = id_to_key.get(target.id, FALLBACK_ROOM)

    for room_id, target in removed_to_target.items():
        room = ObjectDB.objects.filter(id=room_id).first()
        if room is None:
            continue
        stats["moved"] += _move_contents(room, target)
        # Exits elsewhere that lead into this room now lead to the replacement.
        for ex in ObjectDB.objects.filter(db_destination=room):
            if ex.location is not None and ex.location.id in removed_ids:
                continue
            ex.destination = target
            stats["retargeted_exits"] += 1

    stats["prelogout_fixed"] = _fix_prelogout(removed_to_target)
    stats["monster_homes_fixed"] = _fix_monster_homes(kept_keys, removed_to_key)

    for room_id in list(removed_to_target):
        room = ObjectDB.objects.filter(id=room_id).first()
        if room is not None:
            room.delete()

    stats.update(_tidy_links(kept, data))
    _fix_secret_anchors(kept)
    _map_newbie_cluster()
    return stats


def _allowed_directed(data):
    """(room, exit key, destination) triples the portrait layout wants."""
    allowed = set()
    for rid, spec in data["rooms"].items():
        for direction, dest in spec["exits"].items():
            allowed.add((rid.upper(), direction.lower(), dest.upper()))
    link = data.get("guild_link") or {}
    if link.get("street"):
        allowed.add((link["street"].upper(), "south", "ADV_GUILD_ENTRANCE"))
    allowed.add(("S_12_31", "north", "LANDMARK_WEA"))
    allowed.add(("S_12_31", "northwest", "LANDMARK_AR"))
    allowed.add(("LANDMARK_WEA", "south", "S_12_31"))
    allowed.add(("LANDMARK_AR", "southeast", "S_12_31"))
    return allowed


def _tidy_links(kept, data):
    """Drop exits between kept town rooms that the portrait layout does not have,
    and drop duplicate exits in the same direction to the same room."""
    allowed = _allowed_directed(data)
    dropped = 0
    seen = set()
    for key, room in kept.items():
        for ex in sorted(room.exits, key=lambda e: e.id):
            dest_key = _iid(ex.destination)
            if dest_key is None:
                continue  # exit to another area, keep it
            triple = (key, (ex.key or "").lower(), dest_key)
            if triple not in allowed or triple in seen:
                ex.delete()
                dropped += 1
                continue
            seen.add(triple)
    # Stale "shop has moved" signs left from earlier shop moves.
    for tag in ("sign_weaponsmith_moved", "sign_armorer_moved"):
        for obj in search_object_by_tag(key=tag, category="onboarding"):
            obj.delete()
            dropped += 1
    return {"removed_links": dropped}


def _fix_secret_anchors(kept):
    try:
        from world import secret_entrances

        secret_entrances.ensure_secret_entrances()
    except Exception:
        pass


# Rooms outside the Valenholm tags that still belong on the town map.
NEWBIE_CLUSTER_POS = {
    "Newbie Guild Entrance": [24, 10],
    "Gnosis's Shrine": [26, 11],
    "Fountain of Healing": [28, 11],
    "Lucky Lever Room": [28, 15],
    "Small Room Bathed in a Soft Glow": [30, 15],
}


def _map_newbie_cluster():
    for key, pos in NEWBIE_CLUSTER_POS.items():
        for room in ObjectDB.objects.filter(db_key__iexact=key, db_location__isnull=True):
            if room.destination is not None:
                continue
            room.db.map_zone = "illium"
            room.db.map_pos = list(pos)
