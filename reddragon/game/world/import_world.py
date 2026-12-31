"""
Idempotent Adventurer Guild importer.

Matches rooms, exits, items and NPCs by the tag category iom_id.
Updates existing objects in place. Never deletes rooms, so players stay
where they are standing.
"""

import json
import os

from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

DATA_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "adventurer_guild.json"))
if not os.path.exists(DATA_PATH):
    DATA_PATH = "/workspace/reddragon/data/adventurer_guild.json"
DATA_PATH = os.environ.get("REDDRAGON_WORLD_JSON", DATA_PATH)

# Canonical short forms for directional exits.
EXIT_ALIASES = {
    "north": ["n"],
    "south": ["s"],
    "east": ["e"],
    "west": ["w"],
    "northeast": ["ne"],
    "northwest": ["nw"],
    "southeast": ["se"],
    "southwest": ["sw"],
    "up": ["u"],
    "down": ["d"],
    "in": ["enter"],
    "out": ["o", "leave", "exit"],
}


def exit_aliases(direction):
    return list(EXIT_ALIASES.get(direction.lower(), []))


REVERSE = {
    "north": "south", "south": "north", "east": "west", "west": "east",
    "northeast": "southwest", "southwest": "northeast",
    "northwest": "southeast", "southeast": "northwest",
    "up": "down", "down": "up",
}


def _find(iom_id):
    found = search_object_by_tag(key=iom_id, category="iom_id")
    return found[0] if found else None


def _tag(obj, iom_id):
    if not obj.tags.has(iom_id, category="iom_id"):
        obj.tags.add(iom_id, category="iom_id")


def _upsert_room(rid, room):
    obj = _find(rid)
    created = False
    if obj is None:
        obj = create_object("typeclasses.rooms.Room", key=room["title"])
        _tag(obj, rid)
        created = True
    obj.key = room["title"]
    obj.db.desc = room["description"]
    obj.db.iom_id = rid
    return obj, created


def _upsert_exit(iom_id, key, location, destination, aliases=None, typeclass="typeclasses.exits.Exit", boundary_dest=None):
    obj = _find(iom_id)
    created = False
    if obj is None:
        obj = create_object(
            typeclass,
            key=key,
            location=location,
            destination=destination,
            aliases=aliases or [],
        )
        _tag(obj, iom_id)
        created = True
    else:
        obj.key = key
        if obj.location != location:
            obj.location = location
        if obj.destination != destination:
            obj.destination = destination
        obj.aliases.clear()
        for alias in aliases or []:
            obj.aliases.add(alias)
    obj.db.iom_id = iom_id
    if boundary_dest:
        obj.db.boundary_dest = boundary_dest
    obj.locks.add("get:false()")
    return obj, created


def _upsert_thing(iom_id, spec, location):
    obj = _find(iom_id)
    created = False
    typeclass = "typeclasses.characters.Character" if spec.get("kind") == "npc" else "typeclasses.objects.Object"
    if obj is None:
        obj = create_object(typeclass, key=spec["key"], location=location)
        _tag(obj, iom_id)
        created = True
    obj.key = spec["key"]
    if obj.location != location:
        obj.location = location
    obj.db.desc = spec.get("desc") or ""
    obj.db.iom_id = iom_id
    obj.aliases.clear()
    for alias in spec.get("aliases") or []:
        obj.aliases.add(alias)
    obj.locks.add("get:false()")
    if spec.get("kind") == "npc":
        obj.locks.add("puppet:false()")
    return obj, created


def import_world(path=DATA_PATH):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    rooms = {}
    stats = {"rooms_created": 0, "rooms_updated": 0, "exits_created": 0, "exits_updated": 0, "objects_created": 0, "objects_updated": 0}

    for rid, room in data["rooms"].items():
        obj, created = _upsert_room(rid, room)
        rooms[rid] = obj
        stats["rooms_created" if created else "rooms_updated"] += 1

    for rid, room in data["rooms"].items():
        here = rooms[rid]
        for direction, dest_id in room.get("exits", {}).items():
            dest = rooms.get(dest_id)
            if dest is None:
                continue
            _, created = _upsert_exit(
                f"exit:{rid}:{direction}",
                direction,
                here,
                dest,
                aliases=exit_aliases(direction),
            )
            stats["exits_created" if created else "exits_updated"] += 1

        for direction, info in (room.get("boundary_exits") or {}).items():
            dest_name = info.get("to_title") or info.get("to") or direction
            _, created = _upsert_exit(
                f"boundary:{rid}:{direction}",
                direction,
                here,
                here,
                aliases=exit_aliases(direction),
                typeclass="typeclasses.exits.BoundaryExit",
                boundary_dest=dest_name,
            )
            stats["exits_created" if created else "exits_updated"] += 1

        for spec in room.get("objects") or []:
            _, created = _upsert_thing(spec["id"], spec, here)
            stats["objects_created" if created else "objects_updated"] += 1

    bogus = _find("plaques")
    if bogus is not None:
        bogus.delete()
        stats["removed_plaques_object"] = True

    start = rooms.get(data.get("start_room", "adv_guild_entrance"))
    stats["start_room"] = f"{start.key} (#{start.id})" if start else None
    return stats
