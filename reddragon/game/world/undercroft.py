"""
The Sunken Cisterns of Valenholm: a starter mini dungeon beneath Tidebell Square.

Eight underground rooms are reached by going down through the iron grate in
Tidebell Square (I_15_26). The stair room offers up, back or out to return.

Rooms and exits are matched by the tag category "undercroft_id", so syncing
repeatedly updates in place and never duplicates anything. Dungeon monsters
carry the tag category "undercroft_monster" (never "illium_monster"), so the
town monster manager never touches them. A slain dungeon monster respawns in
its home room after RESPAWN_DELAY seconds. The daily reboot calls
reset_undercroft(), which clears dungeon corpses and dropped clutter and
respawns every dungeon monster and the boss Vaelgor fresh at home.
"""

import json
import os
import time

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

DATA_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "undercroft.json"))
if not os.path.exists(DATA_PATH):
    DATA_PATH = "/workspace/reddragon/data/undercroft.json"
TAG = "undercroft_id"
MONSTER_TAG = "undercroft_monster"
LOOT_TAG = "undercroft_loot"
RESPAWN_DELAY = 60

EXIT_ALIASES = {
    "north": ["n"], "south": ["s"], "east": ["e"], "west": ["w"],
    "up": ["u"], "down": ["d"],
}

_pending = {}


def load_data(path=DATA_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _find(iid, category=TAG):
    found = search_object_by_tag(key=iid, category=category)
    return found[0] if found else None


def _illium_room(rid):
    return _find(rid, category="illium_id")


def rooms():
    out = {}
    for obj in ObjectDB.objects.filter(db_tags__db_category=TAG, db_location__isnull=True):
        rid = obj.attributes.get("undercroft_id")
        if rid and obj.destination is None:
            out[rid] = obj
    return out


def _upsert_room(spec):
    obj = _find(spec["id"])
    created = False
    if obj is None:
        obj = create_object("typeclasses.rooms.Room", key=spec["title"])
        obj.tags.add(spec["id"], category=TAG)
        created = True
    obj.key = spec["title"]
    obj.db.desc = spec["desc"]
    obj.db.undercroft_id = spec["id"]
    obj.db.undercroft_room = True
    obj.db.map_zone = "undercroft"
    return obj, created


def _upsert_exit(eid, key, location, destination, aliases):
    obj = _find(eid)
    created = False
    if obj is None:
        obj = create_object("typeclasses.exits.Exit", key=key, location=location, destination=destination)
        obj.tags.add(eid, category=TAG)
        created = True
    obj.key = key
    if obj.location != location:
        obj.location = location
    if obj.destination != destination:
        obj.destination = destination
    obj.aliases.clear()
    for a in aliases:
        obj.aliases.add(a)
    obj.locks.add("get:false()")
    return obj, created


def _apply_entrance_text(data):
    ent = data["entrance"]
    square = _illium_room(ent["room"])
    if square is None:
        return False
    base = square.db.desc or ""
    sentence = ent["sentence"]
    if sentence not in base:
        square.db.desc = (base.rstrip() + " " + sentence).strip()
    return True


# ------------------------------------------------------------------ monsters
def living_dungeon_monsters():
    return [o for o in ObjectDB.objects.filter(db_tags__db_key=MONSTER_TAG, db_tags__db_category=MONSTER_TAG)
            if o.location is not None]


def all_dungeon_monsters():
    return list(ObjectDB.objects.filter(db_tags__db_key=MONSTER_TAG, db_tags__db_category=MONSTER_TAG))


def _monster_for(mid):
    for m in living_dungeon_monsters():
        if m.db.undercroft_monster_id == mid:
            return m
    return None


def spawn_monster(spec, room_map=None, location=None):
    existing = _monster_for(spec["id"])
    if existing is not None:
        return existing
    from world import monster_respawn
    if location is None and monster_respawn.pending("undercroft:" + str(spec["id"])):
        return None
    room_map = room_map or rooms()
    room = location if location is not None else room_map.get(spec["room"])
    if room is None:
        return None
    mon = create_object("typeclasses.monsters.Monster", key=spec["key"], location=room)
    mon.tags.add(MONSTER_TAG, category=MONSTER_TAG)
    mon.tags.add(spec["id"], category="undercroft_monster_id")
    mon.aliases.clear()
    for a in spec.get("aliases") or []:
        mon.aliases.add(a)
    mon.db.desc = spec["desc"]
    mon.db.short_name = spec.get("short") or spec["key"]
    mon.db.monster_id = spec["id"]
    mon.db.undercroft_monster_id = spec["id"]
    mon.db.undercroft_home = spec["room"]
    mon.db.undercroft_boss = bool(spec.get("boss"))
    mon.db.proper_name = bool(spec.get("proper_name"))
    mon.db.level = int(spec["level"])
    mon.db.max_hp = int(spec["hp"])
    mon.db.hp = int(spec["hp"])
    mon.db.dmg_min = int(spec["dmg"][0])
    mon.db.dmg_max = int(spec["dmg"][1])
    mon.db.xp_reward = int(spec["xp"])
    mon.db.attack_verb = spec.get("attack") or "hits"
    mon.db.is_monster = True
    mon.locks.add("puppet:false()")
    return mon


def is_dungeon_monster(obj):
    try:
        return bool(obj) and obj.tags.has(MONSTER_TAG, category=MONSTER_TAG)
    except Exception:
        return False


def _make_loot(kind, location):
    spec = load_data()["loot"][kind]
    obj = create_object("typeclasses.items.GameItem", key=spec["key"], location=location)
    for a in spec["aliases"]:
        obj.aliases.add(a)
    obj.db.desc = spec["desc"]
    obj.db.weight = spec["weight"]
    obj.tags.add(kind, category=LOOT_TAG)
    obj.locks.add("get:true()")
    if kind == "signet":
        obj.db.category = "general"
        obj.db.material = "tarnished bronze"
        obj.db.quest_trophy = "cisterns"
        obj.db.condition = "It is tarnished but whole, its seal still crisp."
    elif kind == "glaive":
        obj.db.category = "weapon"
        obj.db.slot = "weapon"
        obj.db.weapon_type = "slash"
        obj.db.length = "210 cm"
        obj.db.two_handed = True
        obj.db.material = "bronze"
        obj.db.damage_bonus = 4
        obj.db.valid_verbs = ["wield"]
        obj.db.preferred_verb = "wield"
        obj.db.stats_text = "Stats: weapon damage bonus +4 when wielded."
        obj.db.condition = "It is tarnished green but keenly edged."
    return obj


def on_dungeon_death(monster, killer=None, swallowed=False):
    """Drop boss loot, retire the monster and schedule its respawn in a nearby room."""
    from world import monsters as town

    room = monster.location
    mid = monster.db.undercroft_monster_id
    drops = []
    corpse = None if swallowed else town.drop_corpse(monster)
    if corpse is not None and monster.db.undercroft_boss:
        corpse.db.silver = 12
        corpse.db.bronze = 30
    if monster.db.undercroft_boss and room is not None and not swallowed:
        drops.append(_make_loot("signet", room))
        drops.append(_make_loot("glaive", room))
    from world import monster_respawn
    spec = next((s for s in load_data()["monsters"] if s["id"] == mid), None)
    home = rooms().get(spec["room"]) if spec else None
    monster.delete()
    monster_respawn.add("undercroft:" + str(mid), "undercroft", room,
                        home_room=home, mob_id=str(mid))
    return drops


def _schedule(mid, delay):
    from twisted.internet import reactor

    old = _pending.pop(mid, None)
    if old is not None:
        try:
            if old.active():
                old.cancel()
        except Exception:
            pass
    _pending[mid] = reactor.callLater(max(0.0, delay), respawn_monster, mid)


def respawn_monster(mid):
    _pending.pop(mid, None)
    for spec in load_data()["monsters"]:
        if spec["id"] == mid:
            mon = spawn_monster(spec)
            if mon is not None and mon.location:
                mon.location.msg_contents("%s%s emerges from the darkness." % (mon.key[0].upper(), mon.key[1:]))
            return mon
    return None


def maintenance():
    """Respawn any dungeon monster that is missing and has no pending timer."""
    spawned = 0
    room_map = rooms()
    for spec in load_data()["monsters"]:
        if _monster_for(spec["id"]) is None and spec["id"] not in _pending:
            if spawn_monster(spec, room_map) is not None:
                spawned += 1
    return spawned


def sync_undercroft(spawn=True):
    data = load_data()
    stats = {"rooms_created": 0, "exits_created": 0, "monsters_spawned": 0}
    room_map = {}
    for spec in data["rooms"]:
        obj, created = _upsert_room(spec)
        room_map[spec["id"]] = obj
        stats["rooms_created"] += int(created)

    def dest(rid):
        if rid in room_map:
            return room_map[rid]
        return _illium_room(rid)

    for spec in data["rooms"]:
        here = room_map[spec["id"]]
        extra = spec.get("aliases") or {}
        for direction, rid in spec["exits"].items():
            d = dest(rid)
            if d is None:
                continue
            aliases = list(EXIT_ALIASES.get(direction, [])) + list(extra.get(direction, []))
            _, created = _upsert_exit("ucexit:%s:%s" % (spec["id"], direction), direction, here, d, aliases)
            stats["exits_created"] += int(created)

    square = _illium_room(data["entrance"]["room"])
    stairs = room_map.get("uc_stairs")
    if square is not None and stairs is not None:
        _, created = _upsert_exit("ucexit:entrance:down", "down", square, stairs, ["d", "grate", "stairs", "stair"])
        stats["exits_created"] += int(created)
    stats["entrance_text"] = _apply_entrance_text(data)

    if spawn:
        for spec in data["monsters"]:
            if _monster_for(spec["id"]) is None and spec["id"] not in _pending:
                if spawn_monster(spec, room_map) is not None:
                    stats["monsters_spawned"] += 1
    stats["rooms_total"] = len(room_map)
    stats["monsters_living"] = len(living_dungeon_monsters())
    return stats


def reset_undercroft():
    """Daily reboot hook: clear dungeon corpses, dropped loot and clutter in the
    dungeon rooms, remove every dungeon monster and respawn them all at home."""
    for mid, call in list(_pending.items()):
        try:
            if call.active():
                call.cancel()
        except Exception:
            pass
        _pending.pop(mid, None)
    from world import monster_respawn
    monster_respawn.clear("undercroft:")
    room_map = rooms()
    room_ids = {r.id for r in room_map.values()}
    clutter = 0
    for room in room_map.values():
        for obj in list(room.contents):
            try:
                if obj.destination is not None or obj.has_account:
                    continue
                if obj.tags.has(MONSTER_TAG, category=MONSTER_TAG):
                    continue
                if obj.contents and any(c.has_account for c in obj.contents):
                    continue
                obj.delete()
                clutter += 1
            except Exception:
                pass
    removed = 0
    for m in all_dungeon_monsters():
        try:
            m.delete()
            removed += 1
        except Exception:
            pass
    sync_undercroft(spawn=True)
    return {"dungeon_clutter_removed": clutter, "dungeon_monsters_removed": removed,
            "dungeon_monsters_living": len(living_dungeon_monsters()), "dungeon_rooms": len(room_ids)}
