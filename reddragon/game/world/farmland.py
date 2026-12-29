"""
Builder, live-DB syncer, and respawn module for The Long Fields Farmland.

Uses short Django transactions (committing every 50 rooms) so building or
syncing all ~1,879 rooms never locks the live SQLite database.
"""

from __future__ import annotations

import time
from django.db import OperationalError, connection, transaction

def _set_busy_timeout():
    try:
        with connection.cursor() as cur:
            cur.execute("PRAGMA busy_timeout = 30000;")
    except Exception:
        pass

def _run_tx(fn, retries: int = 8):
    _set_busy_timeout()
    for attempt in range(retries):
        try:
            with transaction.atomic():
                return fn()
        except OperationalError as err:
            if "locked" not in str(err).lower() or attempt == retries - 1:
                raise
            time.sleep(0.4 * (attempt + 1))

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

from world.farmland_data import (
    AREA_ID,
    CONNECT_BANDIT_CAMP_ID,
    MOBS,
    SE_SWAMP_EDGE_KEY,
    build_farmland_graph,
)

ROOM_TAG_CAT = "farmland_room"
EXIT_TAG_CAT = "farmland_exit"
MOB_SLOT_CAT = "farmland_mob_slot"
AREA_TAG = "farmland_area"

DIR_ALIASES = {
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
    "out": ["leave"],
    "house": ["enter house"],
    "backdoor": ["door"],
    "stall": ["enter stall"],
}


def find_farm_room(room_key: str):
    hits = search_object_by_tag(room_key, category=ROOM_TAG_CAT)
    return hits[0] if hits else None


def spawn_farmland_mob(mob_id: str, location, slot_id: str | None = None):
    """Spawn one Long Fields Farmland monster with fixed XP/HP/DMG."""
    spec = MOBS.get(mob_id)
    if spec is None or location is None:
        return None
    mon = create_object("typeclasses.monsters.Monster", key=spec["key"], location=location)
    for alias in spec.get("aliases") or []:
        mon.aliases.add(alias)
    mon.db.is_monster = True
    mon.db.area_id = AREA_ID
    mon.db.farm_mob_id = mob_id
    mon.db.farm_slot_id = slot_id
    mon.db.farm_home_room_id = location.id
    mon.db.farm_family = spec["family"]
    mon.db.species = spec["species"]
    mon.db.short_name = spec["key"]
    mon.db.level = int(spec["level"])
    mon.db.hp = int(spec["hp"])
    mon.db.max_hp = int(spec["hp"])
    lo, hi = spec["dmg"]
    mon.db.dmg_min = int(lo)
    mon.db.dmg_max = int(hi)
    mon.db.damage_min = int(lo)
    mon.db.damage_max = int(hi)
    mon.db.xp_reward = int(spec["xp"])
    mon.db.fixed_xp_reward = True
    mon.db.fixed_custom_stats = True
    mon.db.farm_loot_tier = int(spec.get("loot_tier", 1))
    mon.db.farm_guaranteed_loot = bool(spec.get("guaranteed_loot", False))
    mon.db.desc = spec["desc"]
    mon.db.taunts = list(spec.get("taunts") or [])
    mon.db.farm_spawn = {
        "area_id": AREA_ID,
        "mob_id": mob_id,
        "slot_id": slot_id,
        "home_room": location.id,
    }
    if slot_id:
        mon.tags.add(slot_id, category=MOB_SLOT_CAT)
    return mon


def respawn_mob(mob_id: str, slot_id: str, location):
    """Called by world.monster_respawn when a farmland mob timer expires."""
    if slot_id:
        existing = search_object_by_tag(slot_id, category=MOB_SLOT_CAT)
        if existing:
            return existing[0]
    return spawn_farmland_mob(mob_id, location=location, slot_id=slot_id)


def _upsert_exit(tag_key: str, direction: str, src, dst):
    existing = search_object_by_tag(tag_key, category=EXIT_TAG_CAT)
    ex = existing[0] if existing else None
    if ex is None:
        # Also check if src already has an exit with the same direction to dst
        for cand in src.exits:
            if (cand.key or "").lower() == direction.lower() and cand.destination == dst:
                ex = cand
                ex.tags.add(tag_key, category=EXIT_TAG_CAT)
                break
    if ex is None:
        ex = create_object(
            "typeclasses.exits.Exit",
            key=direction,
            location=src,
            destination=dst,
        )
        ex.tags.add(tag_key, category=EXIT_TAG_CAT)
        for al in DIR_ALIASES.get(direction, []):
            ex.aliases.add(al)
        return ex, True
    if ex.key != direction:
        ex.key = direction
    if ex.location != src:
        ex.location = src
    if ex.destination != dst:
        ex.destination = dst
    return ex, False


def connect_to_bandit_camp(gate_room=None) -> bool:
    """Wire Bandit Camp (#2543) east <-> farm_gate west (leaving southeast free for Gossamer Swamp)."""
    gate = gate_room or find_farm_room("farm_gate")
    if gate is None:
        return False
    camp = ObjectDB.objects.filter(id=CONNECT_BANDIT_CAMP_ID).first()
    if camp is None:
        camp = ObjectDB.objects.filter(db_key__iexact="Bandit Camp").first()
    if camp is None:
        return False
    _upsert_exit("farmland_camp_se_gate", "east", camp, gate)
    _upsert_exit("farmland_gate_nw_camp", "west", gate, camp)
    return True


def build_farmland(batch_size: int = 50, sleep_s: float = 0.02, spawn_mobs: bool = True) -> dict:
    """Idempotently build all farmland rooms, exits, mobs, and quest NPCs in short transactions."""
    graph = build_farmland_graph()
    room_keys = list(graph.keys())
    stats = {
        "rooms_created": 0,
        "rooms_existing": 0,
        "exits_created": 0,
        "mobs_created": 0,
        "npcs_created": 0,
        "connected_to_camp": False,
        "se_edge_room_id": None,
    }

    # Pre-index existing farmland rooms
    existing_rooms = {}
    for obj in ObjectDB.objects.filter(db_tags__db_category=ROOM_TAG_CAT).distinct():
        rk = obj.db.farm_room_key
        if rk:
            existing_rooms[rk] = obj

    # Phase 1: Create/update rooms in short transactions (batch_size per commit)
    room_map = {}
    for i in range(0, len(room_keys), batch_size):
        chunk = room_keys[i : i + batch_size]
        def _do_rooms():
            for rk in chunk:
                spec = graph[rk]
                room = existing_rooms.get(rk)
                if room is None:
                    room = create_object("typeclasses.rooms.Room", key=spec["title"])
                    room.tags.add(rk, category=ROOM_TAG_CAT)
                    room.tags.add(AREA_TAG, category="area")
                    existing_rooms[rk] = room
                    stats["rooms_created"] += 1
                else:
                    if room.key != spec["title"]:
                        room.key = spec["title"]
                    stats["rooms_existing"] += 1
                room.db.desc = spec["desc"]
                room.db.area_id = AREA_ID
                room.db.map_zone = "farmland_" + spec["zone"]
                room.db.farm_room_key = rk
                room.db.farm_zone = spec["zone"]
                room.db.level_band = [10, 20]
                room.db.safe = bool(spec.get("safe", False))
                room.db.enclosure = spec.get("enclosure", "open")
                room_map[rk] = room
        _run_tx(_do_rooms)
        if sleep_s:
            time.sleep(sleep_s)

    # Pre-index existing exits by tag
    existing_exits = set()
    for ex_tag in ObjectDB.objects.filter(db_tags__db_category=EXIT_TAG_CAT).values_list("db_tags__db_key", flat=True):
        existing_exits.add(ex_tag)

    # Phase 2: Wire all exits in short transactions
    for i in range(0, len(room_keys), batch_size):
        chunk = room_keys[i : i + batch_size]
        def _do_exits():
            for rk in chunk:
                src = room_map[rk]
                for direction, dst_key in graph[rk]["exits"].items():
                    tag_key = "fx_%s_%s" % (rk, direction)
                    if tag_key in existing_exits:
                        continue
                    dst = room_map[dst_key]
                    ex = create_object(
                        "typeclasses.exits.Exit",
                        key=direction,
                        location=src,
                        destination=dst,
                    )
                    ex.tags.add(tag_key, category=EXIT_TAG_CAT)
                    for al in DIR_ALIASES.get(direction, []):
                        ex.aliases.add(al)
                    existing_exits.add(tag_key)
                    stats["exits_created"] += 1
        _run_tx(_do_exits)
        if sleep_s:
            time.sleep(sleep_s)

    # Phase 3: Spawn mobs in short transactions
    if spawn_mobs:
        existing_slots = set(
            ObjectDB.objects.filter(db_tags__db_category=MOB_SLOT_CAT)
            .values_list("db_tags__db_key", flat=True)
        )
        for i in range(0, len(room_keys), batch_size):
            chunk = room_keys[i : i + batch_size]
            def _do_mobs():
                for rk in chunk:
                    room = room_map[rk]
                    for idx, mob_id in enumerate(graph[rk]["mobs"]):
                        slot_id = "fm_%s_%d" % (rk, idx)
                        if slot_id in existing_slots:
                            continue
                        mon = spawn_farmland_mob(mob_id, location=room, slot_id=slot_id)
                        if mon is not None:
                            existing_slots.add(slot_id)
                            stats["mobs_created"] += 1
            _run_tx(_do_mobs)
            if sleep_s:
                time.sleep(sleep_s)

    # Phase 4: Quest NPCs + connection to Bandit Camp
    def _do_npcs():
        from world.farmland_quests import ensure_quest_npcs
        stats["npcs_created"] = ensure_quest_npcs(room_map)
        stats["connected_to_camp"] = connect_to_bandit_camp(room_map.get("farm_gate"))
    _run_tx(_do_npcs)

    se_room = room_map.get(SE_SWAMP_EDGE_KEY)
    stats["se_edge_room_id"] = se_room.id if se_room is not None else None
    return stats


def ensure_farmland() -> dict:
    """Fast startup hook: build if missing, otherwise verify entrance and NPCs only."""
    graph = build_farmland_graph()
    count = ObjectDB.objects.filter(db_tags__db_category=ROOM_TAG_CAT).distinct().count()
    if count < len(graph):
        return build_farmland(batch_size=50, sleep_s=0.01)
    # Already built: verify entrance & NPCs quickly
    connected = connect_to_bandit_camp()
    from world.farmland_quests import QUEST_NPCS, ensure_quest_npcs
    npc_rooms = {}
    for spec in QUEST_NPCS.values():
        rk = spec["room_key"]
        r = find_farm_room(rk)
        if r is not None:
            npc_rooms[rk] = r
    npcs = ensure_quest_npcs(npc_rooms)
    se = find_farm_room(SE_SWAMP_EDGE_KEY)
    return {
        "rooms_existing": count,
        "connected_to_camp": connected,
        "npcs_created": npcs,
        "se_edge_room_id": se.id if se else None,
    }
