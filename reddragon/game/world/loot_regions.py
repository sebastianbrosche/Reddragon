"""
Region check for loot tiers (Sebastian, 29 Dec 2026).

Gnosis (the newbie region: Gnosis's Shrine, the Newbie Guild Entrance and the
24 Gnosis hunting grounds) gives easy XP, gold, quests and combat practice,
but no magical items ever drop from its monsters. Outside Gnosis, monsters
start dropping magical jewelry: rings, necklaces, amulets and charms from the
Valenholm Jeweler catalog.

Exceptions that stay as they are: the Lucky Lever slot machine in Gnosis and
the Gnosis quest rewards (Ahab's Ring of Underwater Action).

Region check, in order:
  1. A monster stamped with db.newbie_area_id is a Gnosis monster.
  2. A room with db.is_newbie_area, or a Gnosis tag (category gnosis_newbie),
     or db.area_id equal to a Gnosis area id or gnosis_shrine, is Gnosis.
  3. The hub rooms "Gnosis's Shrine" and "Newbie Guild Entrance" are Gnosis.
Everything else (Valenholm, the roads, the farm, the swamp, dungeons) is outside.
"""

import random

GNOSIS_TAG_CAT = "gnosis_newbie"
GNOSIS_HUB_KEYS = {"gnosis's shrine", "newbie guild entrance"}
GNOSIS_HUB_AREAS = {"gnosis_shrine", "newbie_guild_entrance"}

# Drop chance for one magic jewelry piece per corpse, outside Gnosis.
MAGIC_DROP_BASE = 0.06
MAGIC_DROP_PER_LEVEL = 0.004
MAGIC_DROP_MAX = 0.14


def _gnosis_area_ids():
    try:
        from world import gnosis

        return set(gnosis.AREAS_BY_ID.keys()) | GNOSIS_HUB_AREAS
    except Exception:
        return set(GNOSIS_HUB_AREAS)


def is_gnosis_room(room):
    """True if the room belongs to the Gnosis newbie region."""
    if room is None:
        return False
    db = getattr(room, "db", None)
    if db is None:
        return False
    if getattr(db, "is_newbie_area", False):
        return True
    area_id = getattr(db, "area_id", None)
    if area_id and str(area_id) in _gnosis_area_ids():
        return True
    try:
        if room.tags.get(category=GNOSIS_TAG_CAT, return_list=True):
            return True
    except Exception:
        pass
    key = str(getattr(room, "key", "") or "").strip().lower()
    return key in GNOSIS_HUB_KEYS


def is_gnosis_region(obj):
    """True if a room, monster or corpse is inside the Gnosis newbie region."""
    if obj is None:
        return False
    if getattr(getattr(obj, "db", None), "newbie_area_id", None):
        return True
    if is_gnosis_room(obj):
        return True
    loc = getattr(obj, "location", None)
    if loc is not None and loc is not obj:
        return is_gnosis_room(loc)
    return False


def magic_drops_allowed(monster_or_room):
    """Magic items may drop only outside Gnosis."""
    return not is_gnosis_region(monster_or_room)


def magic_drop_chance(level):
    lvl = max(1, int(level or 1))
    return min(MAGIC_DROP_MAX, MAGIC_DROP_BASE + MAGIC_DROP_PER_LEVEL * (lvl - 1))


def magic_drop_pool(level):
    """Jeweler catalog keys that can drop at this monster level."""
    from world import jeweler

    lvl = max(1, int(level or 1))
    pool = []
    for key, spec in jeweler.JEWELRY.items():
        tier = (spec.get("extra") or {}).get("charm_tier")
        if tier == "relic" and lvl < 15:
            continue
        if tier == "grand" and lvl < 8:
            continue
        pool.append(key)
    return pool


def make_magic_drop(name, location):
    """Spawn one Jeweler catalog piece as a dropped magic item."""
    from world import evennia_systems, jeweler

    jeweler.register_goods()
    obj = evennia_systems.spawn_good(name, location)
    obj.db.magic = True
    obj.db.from_corpse = True
    obj.db.magic_drop = True
    return obj


def drop_magic_in_corpse(monster, corpse, rng=None):
    """Roll one magic jewelry drop into the corpse, never inside Gnosis."""
    if corpse is None or monster is None:
        return None
    if corpse.attributes.get("magic_roll_done"):
        return None
    corpse.db.magic_roll_done = True
    room = corpse.location or monster.location
    if is_gnosis_region(monster) or is_gnosis_room(room):
        return None
    # The farmland and the Gossamer Fen swamp roll their own magic loot tables.
    if getattr(monster.db, "area_id", None) == "farmland" or getattr(monster.db, "swamp_mob_id", None):
        return None
    if getattr(getattr(room, "db", None), "area_id", None) == "farmland":
        return None
    rng = rng or random
    level = int(getattr(monster.db, "level", 1) or 1)
    if rng.random() >= magic_drop_chance(level):
        return None
    pool = magic_drop_pool(level)
    if not pool:
        return None
    return make_magic_drop(rng.choice(pool), corpse)
