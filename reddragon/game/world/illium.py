"""
Idempotent Valenholm builder and ambient city life.

Rooms, exits, landmarks, decorations and NPCs are matched by the tag
category "illium_id", so running the sync repeatedly updates in place and
never duplicates anything. Nothing is deleted.
"""

import json
import os
import random

from evennia.utils.create import create_object, create_script
from evennia.utils.search import search_object_by_tag, search_script

DATA_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "illium_city.json"))
if not os.path.exists(DATA_PATH):
    DATA_PATH = "/workspace/reddragon/data/illium_city.json"
TAG = "illium_id"

EXIT_ALIASES = {
    "north": ["n"], "south": ["s"], "east": ["e"], "west": ["w"],
    "northeast": ["ne"], "northwest": ["nw"], "southeast": ["se"], "southwest": ["sw"],
    "up": ["u"], "down": ["d"], "in": ["enter"], "out": ["o", "leave"],
}


def load_data(path=DATA_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _find(iid, category=TAG):
    found = search_object_by_tag(key=iid, category=category)
    return found[0] if found else None


def _tag(obj, iid):
    if not obj.tags.has(iid, category=TAG):
        obj.tags.add(iid, category=TAG)


def _upsert_room(rid, spec):
    obj = _find(rid)
    created = False
    if obj is None:
        obj = create_object("typeclasses.rooms.Room", key=spec["title"])
        _tag(obj, rid)
        created = True
    obj.key = spec["title"]
    obj.db.desc = spec["description"]
    obj.db.illium_id = rid
    obj.db.map_zone = "illium"
    obj.db.map_pos = list(spec["map_pos"])
    obj.db.illium_kind = spec.get("kind", "street")
    obj.db.ambient = list(spec.get("ambient") or [])
    obj.db.illium_room = True
    return obj, created


def _upsert_exit(eid, key, location, destination):
    obj = _find(eid)
    created = False
    aliases = EXIT_ALIASES.get(key, [])
    if obj is None:
        obj = create_object("typeclasses.exits.Exit", key=key, location=location, destination=destination, aliases=aliases)
        _tag(obj, eid)
        created = True
    else:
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


def _upsert_thing(iid, key, location, desc, aliases, typeclass="typeclasses.objects.Object", extra=None):
    obj = _find(iid)
    created = False
    if obj is None:
        obj = create_object(typeclass, key=key, location=location)
        _tag(obj, iid)
        created = True
    obj.key = key
    if obj.location != location:
        obj.location = location
    obj.db.desc = desc
    obj.aliases.clear()
    for a in aliases or []:
        obj.aliases.add(a)
    obj.locks.add("get:false()")
    if extra:
        for k, v in extra.items():
            obj.attributes.add(k, v)
    return obj, created


def sync_illium():
    data = load_data()
    stats = {"rooms_created": 0, "rooms_updated": 0, "exits_created": 0, "exits_updated": 0,
             "npcs_created": 0, "npcs_updated": 0, "decor_created": 0, "decor_updated": 0}
    rooms = {}
    for rid, spec in data["rooms"].items():
        obj, created = _upsert_room(rid, spec)
        rooms[rid] = obj
        stats["rooms_created" if created else "rooms_updated"] += 1

    guild = search_object_by_tag(key="adv_guild_entrance", category="iom_id")
    guild = guild[0] if guild else None

    for rid, spec in data["rooms"].items():
        here = rooms[rid]
        for direction, dest_id in spec["exits"].items():
            dest = rooms.get(dest_id)
            if dest is None:
                continue
            _, created = _upsert_exit("exit:%s:%s" % (rid, direction), direction, here, dest)
            stats["exits_created" if created else "exits_updated"] += 1

    # Link Longship Row between Gossamer and Titan with the Adventurers' Guild.
    link = data["guild_link"]
    street = rooms[link["street"]]
    if guild:
        _, created = _upsert_exit("exit:%s:south" % link["street"], "south", street, guild)
        stats["exits_created" if created else "exits_updated"] += 1
        # Replace the old boundary exit north from the guild, if present.
        north = None
        for ex in guild.exits:
            names = {ex.key.lower()} | {a.lower() for a in ex.aliases.all()}
            if "north" in names or "n" in names:
                north = ex
                break
        if north is None:
            _, created = _upsert_exit("exit:adv_guild_entrance:north", "north", guild, street)
            stats["exits_created" if created else "exits_updated"] += 1
        else:
            if not north.is_typeclass("typeclasses.exits.Exit", exact=True):
                north.swap_typeclass("typeclasses.exits.Exit", clean_attributes=False)
            north.destination = street
            north.attributes.remove("boundary_dest")
            north.aliases.clear()
            north.aliases.add("n")
            _tag(north, "exit:adv_guild_entrance:north")
        guild.db.map_zone = "illium"
        guild.db.map_pos = list(data["landmarks"]["adv_guild_entrance"]["map_pos"])
        stats["guild_linked"] = True
    else:
        stats["guild_linked"] = False

    for spec in data["npcs"]:
        room = rooms.get(spec["room"])
        if room is None and spec["room"] == "adv_guild_entrance":
            # Quest givers and other folk who live inside the Adventurers' Guild.
            room = guild
        if room is None:
            continue
        obj, created = _upsert_thing(
            spec["id"], spec["key"], room, spec["desc"], spec["aliases"],
            typeclass="typeclasses.cityfolk.CityNPC",
            extra={"gear": list(spec["gear"]),
                   "condition": spec.get("condition") or "He is in excellent shape.",
                   "illium_npc": True,
                   "illium_kind": spec.get("kind", "watchman")},
        )
        obj.locks.add("puppet:false()")
        stats["npcs_created" if created else "npcs_updated"] += 1

    for spec in data["decor"]:
        room = rooms.get(spec["room"])
        if room is None:
            continue
        _, created = _upsert_thing(spec["id"], spec["key"], room, spec["desc"], spec["aliases"])
        stats["decor_created" if created else "decor_updated"] += 1

    ensure_ambient_script()
    stats["street_rooms"] = sum(1 for r in data["rooms"].values() if r["kind"] == "street")
    stats["landmarks"] = sum(1 for r in data["rooms"].values() if r["kind"] == "landmark") + 1
    return stats


AMBIENT_INTERVAL = 90

SILLY_AMBIENT_FRAGMENTS = (
    "periwinkle",
    "wisp",
    "saltpine",
    "shift its position",
)

CITY_LIFE_CUES = [
    "|cThe distant harbor bells toll the turn of the watch across Valenholm.|n",
    "|cA brisk sea breeze carries salt air and the clink of anvil steel down the street.|n",
    "|cCart wheels rumble toward Tidebell Square as merchants haul fresh crates to market.|n",
    "|cLantern-lighters pass in the next avenue, trimming wicks before the dusk watch.|n",
]


def _roaming_mob_cue(room):
    """If a roaming monster lurks in an adjacent street, telegraph its direction."""
    if not room:
        return None
    for ex in getattr(room, "exits", []):
        dest = getattr(ex, "destination", None)
        if not dest:
            continue
        for obj in dest.contents:
            if not getattr(obj.db, "is_monster", False):
                continue
            low = (obj.key or "").lower()
            if "goblin" in low:
                return "|yFrom the %s, you hear the dry cackle of a cobble goblin prowling the gutter.|n" % ex.key
            if "dog" in low or "mongrel" in low:
                return "|yA stray dog barks somewhere down the street to the %s.|n" % ex.key
            if "cat" in low:
                return "|yQuick paws skitter across the rooftops to the %s.|n" % ex.key
    return None


def _celestial_cue():
    """Return a real Three-Moon celestial phase cue when available."""
    try:
        from world import celestial

        if hasattr(celestial, "brief_sky_cue"):
            return "|c%s|n" % celestial.brief_sky_cue()
    except Exception:
        pass
    return "|cThe pale light of the Three Moons shifts across Valenholm's rooftops as the tide turns.|n"


def _is_silly_filler(line):
    low = str(line or "").lower()
    return any(frag in low for frag in SILLY_AMBIENT_FRAGMENTS)


def meaningful_ambient_for_room(room, listeners=None):
    """Build one meaningful environmental cue tied to real game state.

    Returns (message, ley_surge_bool).
    """
    roll = random.random()
    # 1. Nearby roaming mob telegraph (highest practical value).
    if roll < 0.35:
        mob_cue = _roaming_mob_cue(room)
        if mob_cue:
            return mob_cue, False
    # 2. Arcane ley surge granting a small SP restore.
    if roll < 0.55:
        return "|cA quiet ley-line pulse washes down the cobbles, restoring a sliver of your focus (+2 SP).|n", True
    # 3. Three-Moon / tide shift cue.
    if roll < 0.78:
        return _celestial_cue(), False
    # 4. Grounded Valenholm city-life cue (never periwinkles or wisps).
    custom = [m for m in (room.db.ambient or []) if not _is_silly_filler(m)]
    pool = CITY_LIFE_CUES + (custom[:3] if custom else [])
    return random.choice(pool), False


def ensure_ambient_script():
    existing = search_script("illium_ambient")
    if existing:
        scr = existing[0]
        if scr.interval != AMBIENT_INTERVAL:
            scr.interval = AMBIENT_INTERVAL
        if not scr.is_active:
            scr.start()
        return scr
    return create_script("world.illium.IlliumAmbient", key="illium_ambient", persistent=True, interval=AMBIENT_INTERVAL)


from evennia.scripts.scripts import DefaultScript


class IlliumAmbient(DefaultScript):
    """Send occasional, meaningful environmental cues to players who have ambient ON."""

    def at_script_creation(self):
        self.key = "illium_ambient"
        self.desc = "Valenholm meaningful ambient messages"
        self.interval = AMBIENT_INTERVAL
        self.persistent = True

    def at_repeat(self):
        from evennia.objects.models import ObjectDB
        from commands.preferences import ambient_enabled

        rooms_by_id = {}
        for obj in ObjectDB.objects.filter(db_location__isnull=False).exclude(db_account__isnull=True):
            room = obj.location
            if not room or not room.attributes.get("illium_room"):
                continue
            if not ambient_enabled(obj):
                continue
            rooms_by_id.setdefault(room.id, (room, []))[1].append(obj)

        for room, listeners in rooms_by_id.values():
            if not listeners:
                continue
            # Calm pacing: roughly one meaningful cue every ~4 minutes per room.
            if random.random() > 0.35:
                continue
            msg, ley_surge = meaningful_ambient_for_room(room, listeners)
            for char in listeners:
                if ley_surge:
                    try:
                        sp = int(char.db.sp or 0)
                        max_sp = int(char.db.max_sp or 40)
                        if sp < max_sp:
                            char.db.sp = min(max_sp, sp + 2)
                    except Exception:
                        pass
                char.msg(msg)
