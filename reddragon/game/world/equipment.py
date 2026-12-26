"""
Idempotent spawner for the Reddragon starter equipment and consumables.

Reads data/starter_equipment.json and makes sure the expected number of each
item exists in the world (on the ground, in any room, or carried by anyone).
Missing copies are created on the ground in the Adventurers' Guild entrance.
Existing copies are never duplicated.

reset=True also moves every starter item back to the guild entrance floor,
clears kept, worn and wielded state, and refills consumables, so the full set
lies ready on the ground again.
"""

import json
import os

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

DATA_PATH = os.environ.get(
    "REDDRAGON_EQ_JSON",
    "/workspace/reddragon/data/starter_equipment.json",
)
TAG_CATEGORY = "starter_eq"

FIELDS = [
    "category", "slot", "material", "weight", "condition", "weapon_type", "length",
    "two_handed", "stats", "stats_text", "glow", "craft", "consumable_type",
    "valid_verbs", "preferred_verb", "uses_left", "empty", "plural", "effect",
]


def load_catalog(path=DATA_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def guild_entrance(catalog=None):
    rid = (catalog or {}).get("spawn_room", "adv_guild_entrance")
    found = search_object_by_tag(key=rid, category="iom_id")
    return found[0] if found else None


def existing_items(item_id):
    found = list(search_object_by_tag(key=item_id, category=TAG_CATEGORY))
    return sorted(found, key=lambda o: o.id)


def _apply_spec(obj, spec):
    obj.key = spec["key"]
    obj.db.desc = spec.get("desc") or ""
    obj.aliases.clear()
    for alias in spec.get("aliases") or []:
        obj.aliases.add(alias)
    for field in FIELDS:
        if field in spec:
            setattr(obj.db, field, spec[field])
        elif field in ("two_handed", "empty"):
            setattr(obj.db, field, False)
    obj.db.starter_id = spec["id"]
    obj.locks.add("get:true()")


def _reset_state(obj, spec):
    obj.db.kept = False
    obj.db.worn_slot = None
    obj.db.wielded = False
    if "uses_left" in spec:
        obj.db.uses_left = spec["uses_left"]
    if "empty" in spec:
        obj.db.empty = spec["empty"]


def sync_equipment(reset=False, path=DATA_PATH):
    catalog = load_catalog(path)
    room = guild_entrance(catalog)
    stats = {"created": 0, "updated": 0, "moved": 0, "removed_extra": 0, "total": 0,
             "room": room.key if room else None, "on_floor": 0}
    if room is None:
        stats["error"] = "Adventurer Guild Entrance not found."
        return stats

    for spec in catalog["items"]:
        want = int(spec.get("count", 1))
        have = existing_items(spec["id"])
        for obj in have:
            _apply_spec(obj, spec)
            stats["updated"] += 1
        while len(have) < want:
            obj = create_object("typeclasses.items.GameItem", key=spec["key"], location=room)
            obj.tags.add(spec["id"], category=TAG_CATEGORY)
            _apply_spec(obj, spec)
            _reset_state(obj, spec)
            have.append(obj)
            stats["created"] += 1
        if len(have) > want:
            # keep the oldest copies, remove extras that are not carried by anyone
            extras = have[want:]
            for obj in extras:
                if obj.location is None or not obj.location.has_account:
                    obj.delete()
                    stats["removed_extra"] += 1
            have = existing_items(spec["id"])
        if reset:
            for obj in have:
                _reset_state(obj, spec)
                if obj.location != room:
                    obj.location = room
                    stats["moved"] += 1
        stats["total"] += len(have)

    stats["on_floor"] = sum(
        1 for o in room.contents if o.tags.get(category=TAG_CATEGORY)
    )
    return stats


def starter_items_everywhere():
    result = []
    for obj in ObjectDB.objects.all():
        try:
            if obj.tags.get(category=TAG_CATEGORY):
                result.append(obj)
        except Exception:
            pass
    return result
