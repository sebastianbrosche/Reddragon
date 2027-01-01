"""Cockroach cleanup crew. Monster corpses are eaten, never removed by decay."""

import importlib
import random
import time

from evennia.objects.models import ObjectDB

ARRIVAL_MIN = 30.0
ARRIVAL_MAX = 90.0
EAT_MIN = 120.0
EAT_MAX = 180.0
ROOM_CAP = 7
LEAVE_SECONDS = 20.0
FADE_SECONDS = 60 * 60.0

ARRIVAL_LINES = (
    "Cockroaches arrive to assess the estate.",
    "The cleanup crew emerges from the wall.",
    "Cockroaches gather. Lunch is served.",
    "Several cockroaches arrive without hats.",
    "Cockroaches totter in. No one invited them.",
    "The sexton is late. Cockroaches are not.",
    "Cockroaches emerge, antennae in mourning.",
    "A delegation of cockroaches inspects dinner.",
)
EATING_LINES = (
    "The cockroaches eat with grim efficiency.",
    "One cockroach criticises the seasoning.",
    "The corpse is becoming rather less of one.",
    "Cockroaches dine. Table manners are absent.",
    "A cockroach clears its tiny throat and eats.",
    "The feast continues in respectful silence.",
    "Two cockroaches dispute an inheritance.",
    "The corpse shrinks under their attention.",
)
FINISHED_LINES = (
    "The corpse is gone. Not even a receipt.",
    "Dinner is over. The floor looks innocent.",
    "The cockroaches leave a spotless floor.",
    "Nothing remains of the corpse. Or the soup.",
    "The corpse departs by way of cockroaches.",
    "Cleanup complete. No tip is requested.",
    "The last crumb vanishes. So does the case.",
    "The corpse is finished. Flies mourn briefly.",
)

_scheduled = set()
_memory = None
_dirty = False


def is_player_corpse(corpse):
    db = corpse.db
    return bool(db.is_player_corpse or db.player_corpse or db.dead_player_id)


def is_corpse_roach(obj):
    return bool(obj is not None and getattr(obj, "pk", None) and obj.db.corpse_roach_expires_at)


def active_roaches(room):
    return [
        o for o in room.contents
        if o.db.is_monster and o.db.corpse_roach_expires_at
        and not o.db.corpse_roach_leaving and int(o.db.hp or 0) > 0
    ]


def _say(room, lines, rng=None):
    import textwrap
    rng = rng or random
    if room is not None:
        room.msg_contents("\n".join(textwrap.wrap(rng.choice(lines), width=38)))


# --------------------------------------------------------------- adaptation
def _load_memory():
    global _memory
    if _memory is None:
        from world import monsters
        raw = monsters._state_script().db.corpse_roach_pressure or {}
        _memory = {str(k): dict(v) for k, v in raw.items()}
    return _memory


def flush():
    global _dirty
    if _dirty and _memory is not None:
        from world import monsters
        now = time.time()
        for key in list(_memory):
            if now - float(_memory[key].get("at", 0)) > 4 * FADE_SECONDS:
                del _memory[key]
        monsters._state_script().db.corpse_roach_pressure = _memory
        _dirty = False


def reset_memory():
    global _memory, _dirty
    _memory = None
    _dirty = False


def pressure(key, now=None):
    now = time.time() if now is None else now
    rec = _load_memory().get(key)
    if not rec:
        return 0.0
    elapsed = max(0.0, now - float(rec.get("at", now)))
    return float(rec.get("value", 0)) * (0.5 ** (elapsed / FADE_SECONDS))


def _set_pressure(key, value, now):
    global _dirty
    _load_memory()[key] = {"value": max(0.0, min(60.0, float(value))), "at": now}
    _dirty = True


def record_kill(char, target, now=None):
    now = time.time() if now is None else now
    room = target.location
    keys = []
    if char is not None and getattr(char, "pk", None):
        keys.append("player:%d" % char.pk)
    if room is not None and getattr(room, "pk", None):
        keys.append("room:%d" % room.pk)
    if is_corpse_roach(target):
        for key in keys:
            amount = 1.0 if key.startswith("player:") else 0.5
            _set_pressure(key, pressure(key, now) + amount, now)
        flush()
    else:
        for key in keys:
            value = pressure(key, now)
            if value > 0:
                _set_pressure(key, value - 2.0, now)


def wariness(corpse, room, now=None):
    value = pressure("room:%d" % room.pk, now)
    killer = corpse.db.corpse_killer_id
    if killer:
        value = max(value, pressure("player:%d" % int(killer), now))
    return value


def _director_lever(ctx=None, now=None):
    """Registered lever: make cockroaches wary without changing any reward."""
    ctx = ctx if isinstance(ctx, dict) else {}
    area = ctx.get("area") or ctx.get("key")
    if area is not None:
        try:
            key = "room:%d" % int(area)
            now = time.time() if now is None else now
            _set_pressure(key, pressure(key, now) + 1.0, now)
        except (TypeError, ValueError):
            pass
    return dict(_load_memory())


_registered = False


def register_adaptive():
    global _registered
    if _registered:
        return
    _registered = True
    try:
        director = importlib.import_module("world.adaptive_world")
    except ModuleNotFoundError as exc:
        if exc.name != "world.adaptive_world":
            raise
        return
    director.register_signal(
        "corpse_cockroach_farming",
        lambda: {"rooms_and_players": len(_load_memory()),
                 "pressure": sum(pressure(k) for k in list(_load_memory()))},
        description="Repeated killing of cockroaches that clean up corpses.",
    )
    director.register_lever(
        "corpse_cockroach_wariness",
        _director_lever,
        reset_handler=reset_adaptation,
        description="Wary cockroaches hide while the remaining crew cleans the corpse.",
    )


def reset_adaptation(*args, **kwargs):
    global _memory, _dirty
    _memory = {}
    _dirty = True
    flush()


# A small registry keeps the feature available here; the Adaptive Director
# receives the same signal and lever whenever that module is installed.
ADAPTIVE_FEATURES = {
    "corpse_cockroaches": {
        "signal": wariness,
        "lever": _director_lever,
        "description": "Cockroach cleanup crews adapt to repeated corpse farming.",
    }
}


# --------------------------------------------------------------- lifecycle
def start(corpse, monster=None, now=None):
    now = time.time() if now is None else now
    delay_for = random.uniform(ARRIVAL_MIN, ARRIVAL_MAX)
    corpse.db.roach_arrive_at = now + delay_for
    return delay_for


def _schedule(corpse, seconds):
    from django.db import transaction
    from evennia.utils.utils import delay

    pk = corpse.pk
    token = (pk, int(time.time() + max(0.0, seconds)))

    def fire():
        _scheduled.discard(pk)
        from evennia.objects.models import ObjectDB as ODB
        obj = ODB.objects.filter(id=pk).first()
        if obj is not None:
            try:
                process(obj, time.time())
            except Exception:
                from evennia.utils import logger
                logger.log_trace()

    def add():
        if pk in _scheduled:
            return
        _scheduled.add(pk)
        delay(max(0.1, float(seconds)), fire)

    transaction.on_commit(add)


def leave(roach, now=None):
    """Send a finished cockroach into a neighbouring room, then remove it."""
    now = time.time() if now is None else now
    if not roach.pk or roach.db.corpse_roach_leaving:
        return
    roach.db.corpse_roach_leaving = True
    roach.db.corpse_roach_expires_at = now + LEAVE_SECONDS
    roach.db.corpse_roach_id = None


def _release(room, corpse_id, now):
    if room is None:
        return
    others = [
        c for c in room.contents
        if c.db.is_corpse and c.pk and not is_player_corpse(c)
        and c.db.roach_eating_since and c.pk != corpse_id
    ]
    for roach in active_roaches(room):
        owner = roach.db.corpse_roach_id
        if owner and int(owner) != int(corpse_id):
            existing = ObjectDB.objects.filter(id=int(owner)).first()
            if existing is not None and existing.location == room:
                continue
        if others:
            roach.db.corpse_roach_id = others[0].pk
        else:
            leave(roach, now)


def arrive(corpse, now=None, rng=None):
    from world import monsters
    rng = rng or random
    now = time.time() if now is None else now
    room = corpse.location
    register_adaptive()
    existing = [
        o for o in room.contents
        if o.db.is_monster and o.db.corpse_roach_expires_at
    ]
    wanted = rng.randint(3, 7)
    wary = wariness(corpse, room, now)
    hidden = False
    if wary >= 40:
        visible = 1
        hidden = True
    elif wary >= 25:
        visible = min(wanted, 2)
        hidden = True
    elif wary >= 12:
        visible = min(wanted, 3)
        hidden = wanted > 3
    else:
        visible = wanted
    count = max(0, min(visible, ROOM_CAP - len(existing)))
    duration = rng.uniform(EAT_MIN, EAT_MAX)
    spawned = []
    for _ in range(count):
        roach = monsters.create_corpse_cockroach(room, now + duration + 120)
        roach.db.corpse_roach_id = corpse.pk
        roach.db.corpse_cleanup = True
        spawned.append(roach)
    # Existing crew members share the work when the room is full.
    crew = active_roaches(room)
    for roach in crew:
        if not roach.db.corpse_roach_id:
            roach.db.corpse_roach_id = corpse.pk
        roach.db.corpse_cleanup = True
        roach.db.corpse_roach_expires_at = max(
            float(roach.db.corpse_roach_expires_at or 0), now + duration + 120)
    corpse.db.roach_started = True
    corpse.db.roach_eating_since = now
    corpse.db.roach_finish_at = now + float(corpse.db.roach_remaining or duration)
    corpse.db.roach_remaining = None
    corpse.db.roach_mid_at = now + duration / 2.0
    corpse.db.roach_mid_said = False
    # Hidden cockroaches work from inside the walls. They still finish the job.
    corpse.db.roach_hidden_crew = bool(hidden or (not crew))
    if wary >= 12:
        room.msg_contents("A few wary cockroaches peer out.\nThe rest work behind the walls.")
    elif spawned:
        _say(room, ARRIVAL_LINES, rng)
    else:
        room.msg_contents("The cockroaches here take on\nanother corpse without comment.")
    return spawned


def finish(corpse, now=None, rng=None):
    from world import corpse_ecosystem
    now = time.time() if now is None else now
    room = corpse.location
    if room is None or room.location is not None:
        return False
    corpse_ecosystem.spill_corpse_loot(corpse, room)
    if list(corpse.contents):
        # Never destroy loot if an item could not be moved to the floor.
        return False
    pk = corpse.pk
    corpse.db.eaten = True
    corpse.delete()
    _say(room, FINISHED_LINES, rng)
    _release(room, pk, now)
    return True


def process(corpse, now=None, rng=None):
    if corpse is None or corpse.pk is None:
        return
    if is_player_corpse(corpse):
        return
    if corpse.db.decay_at is not None:
        corpse.db.decay_at = None
    room = corpse.location
    if room is None or room.location is not None:
        return
    if not corpse.db.is_corpse or corpse.db.eaten or corpse.db.buried or corpse.db.is_buried:
        return
    from world import necromancer
    until = corpse.db.necro_preserved_until
    if until:
        if float(until) > now:
            # Pause eating while a necromancer preserves the corpse.
            if corpse.db.roach_eating_since:
                corpse.db.roach_remaining = max(30.0, float(corpse.db.roach_finish_at or now) - now)
                old_id = corpse.pk
                corpse.db.roach_eating_since = None
                corpse.db.roach_started = False
                _release(room, old_id, now)
            return
        necromancer.is_preserved(corpse, now)
        corpse.db.roach_arrive_at = now + (rng or random).uniform(ARRIVAL_MIN, ARRIVAL_MAX)
    if not corpse.db.roach_started:
        due = corpse.db.roach_arrive_at
        if not due:
            wait = start(corpse, now=now)
            _schedule(corpse, wait)
            return
        if now + 0.05 < float(due):
            _schedule(corpse, float(due) - now)
            return
        arrive(corpse, now=now, rng=rng)
        _schedule(corpse, EAT_MIN / 3.0)
        return

    crew = active_roaches(room)
    if not crew and not corpse.db.roach_hidden_crew:
        # The whole visible crew was killed. Another group must arrive.
        corpse.db.roach_remaining = max(30.0, float(corpse.db.roach_finish_at or now) - now)
        corpse.db.roach_started = False
        corpse.db.roach_eating_since = None
        wait = start(corpse, now=now)
        _schedule(corpse, wait)
        return

    if now >= float(corpse.db.roach_finish_at or now):
        finish(corpse, now=now, rng=rng)
        return
    if not corpse.db.roach_mid_said and now >= float(corpse.db.roach_mid_at or now):
        corpse.db.roach_mid_said = True
        _say(room, EATING_LINES, rng)
    for roach in crew:
        if float(roach.db.corpse_roach_expires_at or 0) < now + 30:
            roach.db.corpse_roach_expires_at = now + 300
    if now < float(corpse.db.roach_mid_at or now):
        next_at = float(corpse.db.roach_mid_at)
    else:
        next_at = float(corpse.db.roach_finish_at)
    _schedule(corpse, next_at - now)


def scatter_expired(roach):
    """Move a finished cockroach away and end any fight with it."""
    from world import combat
    room = roach.location
    if room is not None:
        for obj in list(room.contents):
            if getattr(obj.ndb, "combat_target", None) == roach:
                rest = [m for m in list(getattr(obj.ndb, "engaged_mobs", None) or [])
                        if m != roach and combat._alive_foe(obj, m)]
                if rest:
                    obj.ndb.combat_target = rest[0]
                    obj.ndb.engaged_mobs = rest
                else:
                    combat.stop_combat(obj, "The cockroach scuttles away.")
            else:
                engaged = list(getattr(obj.ndb, "engaged_mobs", None) or [])
                if roach in engaged:
                    obj.ndb.engaged_mobs = [m for m in engaged if m != roach]
    if room is not None and roach.db.corpse_roach_leaving and not roach.db.corpse_roach_wandered:
        from typeclasses.exits import BoundaryExit
        choices = []
        for ex in room.exits:
            dest = ex.destination
            if dest is not None and dest.location is None and not isinstance(ex, BoundaryExit):
                if getattr(ex.db, "boundary_dest", None) is None:
                    choices.append(dest)
        if choices and random.random() < 0.5:
            roach.db.corpse_roach_wandered = True
            roach.db.corpse_roach_expires_at = time.time() + LEAVE_SECONDS
            dest = random.choice(choices)
            roach.move_to(dest, quiet=True)
            return False
    roach.delete()
    return True


def tick(now=None):
    from world import corpse_ecosystem
    now = time.time() if now is None else now
    register_adaptive()
    for corpse in ObjectDB.objects.filter(db_typeclass_path="typeclasses.monsters.Corpse"):
        try:
            process(corpse, now)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    for roach in ObjectDB.objects.filter(db_tags__db_category="corpse_roach",
                                         db_tags__db_key="corpse_roach"):
        try:
            if roach.db.corpse_roach_leaving:
                continue
            owner = roach.db.corpse_roach_id
            if owner:
                corpse = ObjectDB.objects.filter(id=int(owner)).first()
                if corpse is None or corpse.location != roach.location or not corpse.db.roach_started:
                    if roach.location is not None:
                        room = roach.location
                        roach.db.corpse_roach_id = corpse.pk if corpse is not None else int(owner)
                        _reassign_one(roach, room, now)
                    else:
                        leave(roach, now)
            elif not roach.db.corpse_cleanup:
                # Legacy corpse cockroaches: attach to a nearby corpse or retire.
                room = roach.location
                feeding = [c for c in room.contents if c.db.is_corpse and c.db.roach_started] if room else []
                if feeding:
                    roach.db.corpse_roach_id = feeding[0].pk
                    roach.db.corpse_cleanup = True
                else:
                    leave(roach, now)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    corpse_ecosystem.expire_corpse_roaches(now)
    # Persist varied-play recovery occasionally, without writing every tick.
    if _dirty:
        _maybe_flush(now)


def _reassign_one(roach, room, now):
    feeding = [
        c for c in room.contents
        if c.db.is_corpse and not is_player_corpse(c) and c.db.roach_started
    ]
    if feeding:
        roach.db.corpse_roach_id = feeding[0].pk
    else:
        leave(roach, now)


_last_flush = 0.0


def _maybe_flush(now):
    global _last_flush
    if now - _last_flush >= 60:
        _last_flush = now
        flush()
