"""Delayed monster replacements near the room where the previous monster died.

Deadlines are stored on the existing persistent monster slot script.
Evennia's persistent utils.delay starts the replacement, and the existing
monster maintenance script restores any timer that was lost.
"""

import random
import time
import uuid
from collections import deque

from evennia.objects.models import ObjectDB

MIN_RESPAWN_SECONDS = 60
MAX_RESPAWN_SECONDS = 300
MAX_RESPAWN_STEPS = 5
SAFE_FLAGS = ("safe", "is_safe", "is_peaceful", "peaceful", "no_combat")


def random_delay():
    from world import monsters

    if monsters._respawn_delay_override is not None:
        return min(MAX_RESPAWN_SECONDS, monsters._respawn_delay_override)
    return random.randint(MIN_RESPAWN_SECONDS, MAX_RESPAWN_SECONDS)


def temporary(mon):
    """Corpse creations belong to the corpse ecosystem and never get replacements."""
    if mon is None:
        return False
    db = mon.db
    return bool(db.corpse_roach_expires_at or db.is_reanimated or db.risen_undead or db.ruler_avenger)


def room_by_id(pk):
    if not pk:
        return None
    return ObjectDB.objects.filter(id=int(pk)).first()


def zone(room):
    if room is None:
        return None
    db = room.db
    if db.area_id:
        return ("area", str(db.area_id))
    if db.undercroft_room or db.map_zone == "undercroft":
        return ("zone", "undercroft")
    if db.illium_room:
        return ("zone", "illium")
    if db.map_zone:
        return ("zone", str(db.map_zone))
    return None


def restricted(room):
    from world import monsters

    if not room:
        return True
    return monsters.is_safe_room(room) or any(getattr(room.db, f, False) for f in SAFE_FLAGS)


def has_player(room):
    for obj in room.contents:
        if obj.db.is_monster:
            continue
        if obj.db_account_id or obj.has_account:
            return True
        try:
            if obj.sessions and len(obj.sessions.all()):
                return True
        except Exception:
            pass
    return False


def _band(room):
    b = room.db.level_band
    if not b:
        return None
    try:
        vals = [int(x) for x in b]
        if len(vals) >= 2:
            return vals[0], vals[1]
    except (TypeError, ValueError):
        try:
            parts = str(b).split("-")
            return int(parts[0]), int(parts[1])
        except (TypeError, ValueError, IndexError):
            return None
    return None


def candidates(kill_room, home_room=None, area_id=None, cockroach=False):
    """Return suitable rooms 1 to 5 exits from the kill room, excluding that room."""
    start = kill_room if kill_room is not None and kill_room.pk else None
    if start is None:
        start = home_room
    if start is None or not start.pk:
        return []

    wanted = ("area", str(area_id)) if area_id else None
    if wanted is None:
        kz = zone(start)
        hz = zone(home_room) if home_room is not None and home_room.pk else None
        wanted = kz or hz
        # If a monster was carried or fled into another area, keep it in its own area.
        if hz is not None and kz is not None and hz != kz:
            wanted = hz
    if wanted is None:
        return []

    reference = start
    if zone(start) != wanted and home_room is not None and home_room.pk:
        reference = home_room

    seen = {start.id: 0}
    queue = deque([start])
    found = []
    from typeclasses.exits import BoundaryExit

    while queue:
        cur = queue.popleft()
        dist = seen[cur.id]
        if dist >= MAX_RESPAWN_STEPS:
            continue
        for ex in cur.exits:
            dest = ex.destination
            if dest is None or dest.pk is None or dest.location is not None:
                continue
            if dest.id in seen:
                continue
            if isinstance(ex, BoundaryExit) or getattr(ex.db, "boundary_dest", None) is not None:
                continue
            if (ex.key or "").lower() in ("portal", "warp"):
                continue
            if ex.db.closed or ex.db.locked:
                continue
            dz = zone(dest)
            city_passage = (
                wanted == ("zone", "illium")
                and dz == ("zone", "illium")
            ) or (
                wanted == ("zone", "illium")
                and not dest.db.area_id
                and dest.db.map_zone == "illium"
            )
            if dz != wanted and not city_passage:
                continue
            # A monster killed in a safe connection needs to reach its home area.
            seen[dest.id] = dist + 1
            queue.append(dest)
            if dz != wanted or restricted(dest):
                continue
            if wanted == ("zone", "illium"):
                kind = dest.db.illium_kind or "street"
                if kind not in ("street", "square"):
                    continue
            if bool(dest.db.is_underwater) != bool(reference.db.is_underwater):
                continue
            found.append((dest, dist + 1))

    ref_band = _band(reference)
    if ref_band:
        exact, overlap = [], []
        for room, dist in found:
            b = _band(room)
            if b is None or b == ref_band:
                exact.append((room, dist))
            elif max(b[0], ref_band[0]) <= min(b[1], ref_band[1]):
                overlap.append((room, dist))
        found = exact or overlap
    return found


def choose_room(kill_room, home_room=None, area_id=None, cockroach=False):
    found = candidates(kill_room, home_room=home_room, area_id=area_id, cockroach=cockroach)
    if kill_room is not None:
        found = [(r, d) for r, d in found if r.id != kill_room.id]
    if not found:
        return None, None
    empty = [(r, d) for r, d in found if not has_player(r)]
    return random.choice(empty or found)


# --------------------------------------------------------- persistent timers
def _load():
    from world import monsters

    scr = monsters._state_script()
    data = scr.db.pending_respawns or {}
    return scr, {str(k): dict(v) for k, v in data.items()}


def _save(scr, data):
    scr.db.pending_respawns = data


def pending(key):
    _, data = _load()
    return data.get(str(key))


def all_pending():
    return _load()[1]


def schedule_callback(seconds, callback, *args):
    from evennia.utils.utils import delay

    def _add():
        from evennia.scripts.taskhandler import TASK_HANDLER

        # A persistent task restored by Evennia after reload is already enough.
        for task in list(TASK_HANDLER.tasks.values()):
            try:
                cb, existing = task[1], tuple(task[2])
                if cb == callback and existing == tuple(args):
                    return
            except Exception:
                continue
        delay(max(0.0, float(seconds)), callback, *args, persistent=True)

    from django.db import transaction
    transaction.on_commit(_add)


def add(key, kind, kill_room, home_room=None, **fields):
    scr, data = _load()
    key = str(key)
    if key in data:
        return data[key]["delay"]
    wait = random_delay()
    rec = {
        "kind": kind,
        "token": uuid.uuid4().hex,
        "delay": float(wait),
        "due": time.time() + float(wait),
        "kill_room": kill_room.id if kill_room is not None else None,
        "home_room": home_room.id if home_room is not None and getattr(home_room, "pk", None) else None,
    }
    rec.update(fields)
    data[key] = rec
    _save(scr, data)
    _slot_callbacks.setdefault(key, True)
    schedule_callback(wait, run_pending, key, rec["token"])
    return wait


_slot_callbacks = {}


def remove(key):
    scr, data = _load()
    if str(key) in data:
        data.pop(str(key), None)
        _save(scr, data)
    _slot_callbacks.pop(str(key), None)


def clear(prefix=None):
    scr, data = _load()
    if prefix is None:
        keep = {}
    else:
        keep = {k: v for k, v in data.items() if not k.startswith(prefix)}
    if keep != data:
        _save(scr, keep)
    for k in list(_slot_callbacks):
        if k not in keep:
            _slot_callbacks.pop(k, None)


def _home_respawn_slots():
    try:
        from world import gnosis

        return gnosis.HOME_RESPAWN_SLOTS
    except Exception:
        return frozenset()


def run_pending(key, token=None):
    scr, data = _load()
    rec = data.get(str(key))
    if rec is None:
        return None
    if token is not None and rec.get("token") != token:
        return None
    now = time.time()
    if now + 0.05 < float(rec["due"]):
        return None

    kill_room = room_by_id(rec.get("kill_room"))
    home_room = room_by_id(rec.get("home_room"))
    kind = rec.get("kind")
    area_id = rec.get("area_id") if kind in ("newbie", "area") else None
    if kind == "newbie" and rec.get("slot_id") in _home_respawn_slots():
        room, dist = (home_room or kill_room), 0
    else:
        room, dist = choose_room(kill_room, home_room=home_room, area_id=area_id,
                                 cockroach=bool(rec.get("cockroach")))
    if room is None:
        # An isolated room still needs its monster back within five minutes.
        fallback = home_room or kill_room
        if fallback is not None and fallback.pk and not restricted(fallback):
            room, dist = fallback, 0
    if room is None:
        # Never put the replacement back where the monster died.
        from evennia.utils import logger
        logger.log_warn("No different room available for monster respawn %s; retrying later." % key)
        wait = random_delay()
        rec["due"] = now + float(wait)
        rec["token"] = uuid.uuid4().hex
        data[str(key)] = rec
        _save(scr, data)
        schedule_callback(wait, run_pending, str(key), rec["token"])
        return None

    # Remove the reservation first so the individual spawners can create the mob.
    data.pop(str(key), None)
    _save(scr, data)
    _slot_callbacks.pop(str(key), None)
    try:
        mon = _create(rec, room)
    except Exception:
        scr, current = _load()
        current[str(key)] = rec
        wait = random_delay()
        rec["due"] = time.time() + float(wait)
        rec["token"] = uuid.uuid4().hex
        current[str(key)] = dict(rec)
        _save(scr, current)
        schedule_callback(wait, run_pending, str(key), rec["token"])
        raise
    if mon is not None and mon.location is not None:
        mon.db.last_respawn_distance = dist
        if kind != "fresh":
            from world import monsters
            mon.location.msg_contents(monsters.respawn_arrival_line(mon))
    return mon


def _create(rec, room):
    kind = rec["kind"]
    if kind == "newbie":
        from world import gnosis
        return gnosis._spawn_newbie_mob(rec["area_id"], rec["room_id"], rec["mob_id"],
                                        room, slot_id=rec["slot_id"])
    if kind == "fresh":
        from world import monsters
        spec = next((s for s in monsters.load_roster()["monsters"] if s["id"] == rec["mob_id"]), None)
        return monsters.spawn_fresh_cloud_road_starter(spec, location=room) if spec else None
    if kind == "undercroft":
        from world import undercroft
        spec = next((s for s in undercroft.load_data()["monsters"] if s["id"] == rec["mob_id"]), None)
        return undercroft.spawn_monster(spec, location=room) if spec else None
    if kind == "area":
        from world.areas import loader
        import importlib
        mod = importlib.import_module(rec["module"])
        loader.spawn_area_module(mod, only_monster=rec["mob_id"], location=room)
        return loader._find_by_tag(rec["mob_id"], rec["category"])
    if kind == "ecosystem":
        from world import ecosystem
        specs, species = ((ecosystem.STRAY_CAT_SPECS, "cat") if rec["species"] == "cat"
                          else (ecosystem.STREET_DOG_SPECS, "dog"))
        spec = next((s for s in specs if s["eco_id"] == rec["mob_id"]), None)
        return ecosystem._spawn_eco_mob(spec, species, location=room) if spec else None
    if kind == "farmland":
        from world import farmland
        return farmland.respawn_mob(rec["mob_id"], rec.get("slot_id"), location=room)
    return None


def schedule_unslotted(mon):
    """Schedule replacements for area and city ecosystem monsters."""
    if mon is None or temporary(mon):
        return None
    room = mon.location
    farm = mon.db.farm_spawn
    if farm:
        farm = dict(farm)
        key = "farmland:%s" % (farm.get("slot_id") or farm["mob_id"])
        return add(key, "farmland", room, home_room=room_by_id(farm.get("home_room")),
                   area_id=farm.get("area_id", "farmland"), mob_id=farm["mob_id"],
                   slot_id=farm.get("slot_id"))
    area = mon.db.area_spawn
    if area:
        area = dict(area)
        key = "area:%s:%s" % (area["category"], area["mob_id"])
        return add(key, "area", room, home_room=room_by_id(area.get("home_room")),
                   area_id=area["area_id"], module=area["module"],
                   mob_id=area["mob_id"], category=area["category"],
                   cockroach=bool(mon.db.fixed_cockroach))
    species = mon.db.eco_species
    eco_id = mon.db.monster_id
    if species in ("cat", "dog") and eco_id:
        from world import ecosystem
        specs = ecosystem.STRAY_CAT_SPECS if species == "cat" else ecosystem.STREET_DOG_SPECS
        spec = next((s for s in specs if s["eco_id"] == eco_id), None)
        if spec is not None:
            home = ecosystem._find_room(spec["room_id"])
            return add("ecosystem:" + str(eco_id), "ecosystem", room, home_room=home,
                       mob_id=str(eco_id), species=str(species))
    return None


def timed_town_respawn(slot_id, due):
    from world import monsters

    _, slots = monsters.get_slots()
    slot = slots.get(slot_id)
    if slot is None or not slot.get("respawn_at"):
        return None
    if abs(float(slot["respawn_at"]) - float(due)) > 0.01:
        return None
    if time.time() + 0.05 < float(due):
        return None
    monsters._pending_calls.pop(slot_id, None)
    return monsters.do_respawn(slot_id)


def tick(now=None):
    now = time.time() if now is None else now
    _, data = _load()
    for key, rec in data.items():
        try:
            original = float(rec.get("delay") or 0)
            if original > MAX_RESPAWN_SECONDS:
                scr, data2 = _load()
                current = data2.get(key)
                if current:
                    died = float(current["due"]) - original
                    current["due"] = min(float(current["due"]), max(now, died + MAX_RESPAWN_SECONDS))
                    current["delay"] = float(MAX_RESPAWN_SECONDS)
                    data2[key] = current
                    _save(scr, data2)
                    rec = current
            elif float(rec["due"]) > now + MAX_RESPAWN_SECONDS:
                scr, data2 = _load()
                current = data2.get(key)
                if current:
                    current["due"] = now + MAX_RESPAWN_SECONDS
                    data2[key] = current
                    _save(scr, data2)
                    rec = current
            if now >= float(rec["due"]):
                run_pending(key, rec["token"])
            elif key not in _slot_callbacks:
                _slot_callbacks[key] = True
                schedule_callback(float(rec["due"]) - now, run_pending, key, rec["token"])
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
