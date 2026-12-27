"""
Illium City town monsters: spawning, neighborhood respawns, scaling and reset.

Each entry in data/illium_monsters.json is one spawn slot. A slot remembers
its kill_count (0 means the first, Level 1 incarnation). When a monster dies
its kill_count grows by one and it comes back RESPAWN_DELAY seconds later in
a random walkable street room 5 to 10 steps (graph distance) from its home.

Scaling uses a smooth diminishing returns curve, so monsters get harder with
every death but never grow without bound:

    curve(k)  = 1 - exp(-k / DECAY_K)
    level(k)  = 1 + round(MAX_EXTRA_LEVELS * curve(k))
    power(k)  = 1 + MAX_EXTRA_POWER * curve(k)      (HP, damage and XP)

Slot state lives on one persistent script (illium_monster_slots), so it
survives reloads. A small maintenance script also respawns anything whose
timer was lost in a reload and removes corpses that are past their decay.
"""

import json
import math
import os
import random
import time
from collections import deque

from evennia.objects.models import ObjectDB
from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_object, create_script
from evennia.utils.search import search_object_by_tag, search_script

DATA_PATH = os.environ.get("REDDRAGON_MONSTERS_JSON", "/workspace/reddragon/data/illium_monsters.json")

RESPAWN_DELAY = 0.5         # instant escalating respawn, seconds
MIN_STEPS = 5
MAX_STEPS = 10
CORPSE_DECAY_SECONDS = 240

ESCALATION_STEP = 1.25      # +25% compounded HP, damage, and XP per kill
MAX_EXTRA_LEVELS = 15       # retained for compatibility
MAX_EXTRA_POWER = 3.0       # retained for compatibility
DECAY_K = 13.0

STATE_SCRIPT_KEY = "illium_monster_slots"
MAINT_SCRIPT_KEY = "illium_monster_maintenance"
MONSTER_TAG = "illium_monster"
SAFE_ROOM_NAMES = ("adventurer guild entrance", "level room", "hall of guild masters", "portal room")

# In memory only. Tests may shorten the delay; a reload restores the live default.
_respawn_delay_override = None
_pending_calls = {}


# ------------------------------------------------------------------ scaling
def curve(kill_count):
    kill_count = max(0, int(kill_count or 0))
    return 1.0 - math.exp(-kill_count / DECAY_K)


def level_for_kills(kill_count):
    """Each kill raises the monster by 1 full level (Lv 1 -> Lv 2 -> Lv 3...)."""
    return 1 + max(0, int(kill_count or 0))


def power_for_kills(kill_count):
    """Compounded +25% more HP, damage, and XP per kill (1.25 ** kills)."""
    return ESCALATION_STEP ** max(0, int(kill_count or 0))


def scaled_stats(spec, kill_count):
    power = power_for_kills(kill_count)
    hp = max(1, int(round(spec["hp"] * power)))
    dmin = max(1, int(round(spec["dmg"][0] * power)))
    dmax = max(dmin, int(round(spec["dmg"][1] * power)))
    xp = max(1, int(round(spec["xp"] * power)))
    return {"level": level_for_kills(kill_count), "max_hp": hp, "dmg_min": dmin,
            "dmg_max": dmax, "xp": xp, "power": round(power, 4)}


def scaling_table(monster_id=None, kills=(0, 1, 2, 3, 5, 10, 50, 100)):
    specs = load_roster()["monsters"]
    spec = specs[0]
    if monster_id:
        for s in specs:
            if s["id"] == monster_id:
                spec = s
    rows = []
    prev = None
    for k in kills:
        st = scaled_stats(spec, k)
        st["kill_count"] = k
        st["hp_gain_vs_previous_pct"] = None if prev is None else round((st["max_hp"] / prev - 1) * 100, 1)
        prev = st["max_hp"]
        rows.append(st)
    return spec["id"], rows


def respawn_delay():
    if _respawn_delay_override is not None:
        return _respawn_delay_override
    return RESPAWN_DELAY


def set_respawn_delay(seconds=None):
    """Test helper. Pass None to restore the live 60 second default."""
    global _respawn_delay_override
    _respawn_delay_override = None if seconds is None else max(0, float(seconds))
    return respawn_delay()


# ------------------------------------------------------------------ data
def load_roster(path=DATA_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _state_script():
    found = search_script(STATE_SCRIPT_KEY)
    if found:
        return found[0]
    scr = create_script("typeclasses.scripts.Script", key=STATE_SCRIPT_KEY, persistent=True, interval=0)
    scr.db.slots = {}
    return scr


def get_slots():
    scr = _state_script()
    slots = scr.db.slots
    if slots is None:
        slots = {}
        scr.db.slots = slots
    return scr, slots


def _save_slots(scr, slots):
    scr.db.slots = dict(slots)


# ------------------------------------------------------------------ rooms
def _illium_rooms():
    rooms = {}
    for obj in ObjectDB.objects.filter(db_tags__db_category="illium_id", db_location__isnull=True):
        iid = obj.db.illium_id
        if iid:
            rooms[iid] = obj
    return rooms


def guild_entrance():
    found = search_object_by_tag(key="adv_guild_entrance", category="iom_id")
    if found:
        return found[0]
    return ObjectDB.objects.filter(db_key__iexact="Adventurer Guild Entrance").first()


def is_safe_room(room):
    if not room:
        return True
    return (room.key or "").strip().lower() in SAFE_ROOM_NAMES


def is_street_room(room):
    if not room or is_safe_room(room):
        return False
    if not room.db.illium_room:
        return False
    if (room.db.illium_kind or "street") not in ("street", "square"):
        return False
    return len(room.exits) >= 2


def _neighbors(room):
    out = []
    for ex in room.exits:
        dest = ex.destination
        if dest is not None and dest.location is None:
            out.append(dest)
    return out


def graph_distances(start):
    dist = {start.id: 0}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        for nxt in _neighbors(cur):
            if nxt.id not in dist:
                dist[nxt.id] = dist[cur.id] + 1
                queue.append(nxt)
    return dist


def respawn_candidates(home_room):
    dist = graph_distances(home_room)
    out = []
    for room in _illium_rooms().values():
        d = dist.get(room.id)
        if d is None or d < MIN_STEPS or d > MAX_STEPS:
            continue
        if is_street_room(room):
            out.append((room, d))
    return out


def choose_respawn_room(home_room):
    candidates = respawn_candidates(home_room)
    if not candidates:
        return home_room, 0
    return random.choice(candidates)


# ------------------------------------------------------------------ monsters
def living_monsters():
    return [o for o in ObjectDB.objects.filter(db_tags__db_key=MONSTER_TAG, db_tags__db_category=MONSTER_TAG)
            if o.location is not None]


def corpses():
    return [o for o in ObjectDB.objects.filter(db_typeclass_path="typeclasses.monsters.Corpse")]


def _monster_for_slot(slot_id):
    for m in living_monsters():
        if m.db.spawn_slot_id == slot_id:
            return m
    return None


def spawn_slot(slot_id, room=None):
    """Spawn (or refresh) the monster for a slot at its current kill_count."""
    roster = {s["id"]: s for s in load_roster()["monsters"]}
    scr, slots = get_slots()
    slot = slots.get(slot_id)
    if slot is None or slot["monster_id"] not in roster:
        return None
    spec = roster[slot["monster_id"]]
    existing = _monster_for_slot(slot_id)
    if existing is not None:
        return existing
    rooms = _illium_rooms()
    if room is None:
        room = rooms.get(slot.get("current_room_key") or slot["home_room_key"]) or rooms.get(slot["home_room_key"])
    if room is None or is_safe_room(room):
        room = rooms.get(slot["home_room_key"])
    if room is None:
        return None
    stats = scaled_stats(spec, slot["kill_count"])
    mon = create_object("typeclasses.monsters.Monster", key=spec["key"], location=room)
    mon.tags.add(MONSTER_TAG, category=MONSTER_TAG)
    mon.tags.add(slot_id, category="spawn_slot")
    mon.aliases.clear()
    for alias in spec.get("aliases") or []:
        mon.aliases.add(alias)
    mon.db.desc = spec["desc"]
    mon.db.short_name = spec.get("short") or spec["key"]
    mon.db.monster_id = spec["id"]
    mon.db.spawn_slot_id = slot_id
    mon.db.home_room_key = slot["home_room_key"]
    mon.db.kill_count = int(slot["kill_count"])
    mon.db.level = stats["level"]
    mon.db.max_hp = stats["max_hp"]
    mon.db.hp = stats["max_hp"]
    mon.db.dmg_min = stats["dmg_min"]
    mon.db.dmg_max = stats["dmg_max"]
    mon.db.xp_reward = stats["xp"]
    mon.db.attack_verb = spec.get("attack") or "hits"
    mon.db.weight_kg = spec.get("weight_kg")
    mon.db.is_monster = True
    from world import darwinism
    darwinism.fade_slot(slot, time.time())
    if darwinism.is_starter_ward(mon.db.level if hasattr(mon.db, "level") else None,
                                 slot.get("zone_max_level"), bool(slot.get("starter_ward"))):
        mon.db.darwin_resist = {}
    else:
        mon.db.darwin_resist = dict(slot.get("darwin_resist") or {})
    mon.db.darwin_last_combat_at = slot.get("darwin_last_combat_at")
    mon.db.starter_ward = bool(slot.get("starter_ward"))
    if slot.get("zone_max_level") is not None:
        mon.db.zone_max_level = slot.get("zone_max_level")
    mon.locks.add("puppet:false()")
    slot["monster_id_dbref"] = mon.id
    slot["current_room_key"] = room.db.illium_id or slot["home_room_key"]
    slot["respawn_at"] = None
    slot["pending_delay"] = None
    slots[slot_id] = slot
    _save_slots(scr, slots)
    return mon


def ensure_slots():
    """Create slot records for every roster entry and spawn missing monsters."""
    roster = load_roster()["monsters"]
    scr, slots = get_slots()
    created = 0
    for spec in roster:
        slot_id = "slot_" + spec["id"]
        if slot_id not in slots:
            slots[slot_id] = {"slot_id": slot_id, "monster_id": spec["id"],
                              "home_room_key": spec["home"], "kill_count": 0,
                              "current_room_key": spec["home"], "respawn_at": None,
                              "pending_delay": None, "monster_id_dbref": None, "darwin_resist": {}}
            created += 1
        else:
            slots[slot_id]["home_room_key"] = spec["home"]
            slots[slot_id]["monster_id"] = spec["id"]
    _save_slots(scr, slots)
    spawned = 0
    now = time.time()
    for slot_id, slot in list(slots.items()):
        if _monster_for_slot(slot_id) is not None:
            continue
        if slot.get("respawn_at") and slot["respawn_at"] > now:
            _schedule(slot_id, slot["respawn_at"] - now)
            continue
        if slot.get("respawn_at"):
            do_respawn(slot_id)
            spawned += 1
            continue
        if spawn_slot(slot_id) is not None:
            spawned += 1
    ensure_maintenance_script()
    return {"slots": len(slots), "slots_created": created, "spawned": spawned,
            "living": len(living_monsters())}


def _schedule(slot_id, delay):
    from twisted.internet import reactor

    old = _pending_calls.pop(slot_id, None)
    if old is not None:
        try:
            if old.active():
                old.cancel()
        except Exception:
            pass
    _pending_calls[slot_id] = reactor.callLater(max(0.0, delay), do_respawn, slot_id)


def on_monster_death(monster, killing_damage_type=None):
    """Record the kill, retire the monster and schedule its neighborhood respawn."""
    slot_id = monster.db.spawn_slot_id
    scr, slots = get_slots()
    slot = slots.get(slot_id)
    delay = respawn_delay()
    if slot is not None:
        slot["kill_count"] = int(slot.get("kill_count") or 0) + 1
        slot["respawn_at"] = time.time() + delay
        slot["pending_delay"] = delay
        slot["monster_id_dbref"] = None
        slot["deaths_total"] = int(slot.get("deaths_total") or 0) + 1
        dmg_type = killing_damage_type or getattr(monster.db, "last_damage_type", None)
        from world import darwinism
        now_combat = time.time()
        darwinism.fade_slot(slot, now_combat)
        starter = darwinism.is_starter_ward(
            getattr(monster.db, "level", None),
            slot.get("zone_max_level"),
            bool(slot.get("starter_ward") or getattr(monster.db, "starter_ward", False)),
        )
        if starter:
            slot["darwin_resist"] = {}
            slot["darwin_last_combat_at"] = now_combat
        elif dmg_type:
            dres, last_at, adapted = darwinism.record_adaptation(
                slot.get("darwin_resist") or {}, dmg_type, now_combat)
            nxt = float(dres.get(dmg_type, 0.0))
            slot["darwin_resist"] = dres
            slot["darwin_last_combat_at"] = last_at
            try:
                from world import chronicle
                chronicle.record_adaptation(
                    monster.db.short_name or monster.key,
                    dmg_type,
                    int(round(nxt * 100)),
                    int(slot["kill_count"]),
                )
            except Exception:
                pass
        slots[slot_id] = slot
        _save_slots(scr, slots)
    monster.delete()
    if slot is not None:
        _schedule(slot_id, delay)
    return delay


def do_respawn(slot_id):
    _pending_calls.pop(slot_id, None)
    scr, slots = get_slots()
    slot = slots.get(slot_id)
    if slot is None:
        return None
    if _monster_for_slot(slot_id) is not None:
        return _monster_for_slot(slot_id)
    roster = {s["id"]: s for s in load_roster()["monsters"]}
    spec = roster.get(slot["monster_id"], {})
    rooms = _illium_rooms()
    home = rooms.get(slot["home_room_key"])
    room, dist = (None, None)
    if home is not None:
        if spec.get("playground"):
            room, dist = home, 0
        else:
            room, dist = choose_respawn_room(home)
    slot["respawn_at"] = None
    slot["last_respawn_distance"] = dist
    slot["last_respawn_room"] = room.db.illium_id if room is not None else None
    if room is not None:
        slot["current_room_key"] = room.db.illium_id
    slots[slot_id] = slot
    _save_slots(scr, slots)
    mon = spawn_slot(slot_id, room=room)
    if mon is not None and mon.location:
        lvl = int(mon.db.level or 1)
        mhp = int(mon.db.max_hp or 1)
        if lvl > 1:
            dres = getattr(mon.db, "darwin_resist", None) or {}
            adapt_note = ""
            if hasattr(dres, "items") and dres:
                desc_parts = ["%s (%d%%)" % (k, int(round(float(v) * 100))) for k, v in sorted(dres.items()) if float(v) > 0]
                if desc_parts:
                    adapt_note = " Its scarred hide has adapted against %s!" % ", ".join(desc_parts)
            mon.location.msg_contents(
                "|rA tougher %s (Level %d, %d HP) surges back into the street, ready for blood!%s|n"
                % (mon.tier_name(), lvl, mhp, adapt_note)
            )
        else:
            mon.location.msg_contents("%s prowls in, looking for trouble." % mon.tier_name().capitalize())
    return mon


def drop_corpse(monster):
    room = monster.location
    if room is None:
        return None
    short = monster.db.short_name or monster.key
    corpse = create_object("typeclasses.monsters.Corpse", key="corpse of %s" % short, location=room)
    corpse.aliases.add("corpse")
    corpse.aliases.add("body")
    corpse.aliases.add("corpse of %s" % short)
    corpse.db.short_name = short
    corpse.db.source_desc = monster.db.desc
    corpse.db.is_corpse = True
    level = int(monster.db.level or 1)
    coin_m = 1.0
    try:
        from world import dm_persona
        coin_m = dm_persona.coin_mult()
    except Exception:
        pass
    corpse.db.bronze = max(1, int(round((random.randint(2, 6) + level) * coin_m)))
    corpse.db.silver = 1 if random.random() < 0.15 + 0.02 * level else 0
    corpse.db.looted = False
    corpse.db.decay_at = time.time() + CORPSE_DECAY_SECONDS
    corpse.locks.add("get:false()")
    return corpse


def reset_all_monsters():
    """Daily reboot hook: every slot back to kill_count 0 (Level 1), corpses
    cleared, and every town monster freshly spawned at its home room."""
    for slot_id, call in list(_pending_calls.items()):
        try:
            if call.active():
                call.cancel()
        except Exception:
            pass
        _pending_calls.pop(slot_id, None)
    removed_corpses = 0
    for c in corpses():
        c.delete()
        removed_corpses += 1
    for m in living_monsters():
        m.delete()
    roster = load_roster()["monsters"]
    scr, slots = get_slots()
    rooms = _illium_rooms()
    for spec in roster:
        slot_id = "slot_" + spec["id"]
        slots[slot_id] = {"slot_id": slot_id, "monster_id": spec["id"],
                          "home_room_key": spec["home"], "kill_count": 0,
                          "current_room_key": spec["home"], "respawn_at": None,
                          "pending_delay": None, "monster_id_dbref": None}
    _save_slots(scr, slots)
    spawned = 0
    for spec in roster:
        if spawn_slot("slot_" + spec["id"], room=rooms.get(spec["home"])) is not None:
            spawned += 1
    ensure_maintenance_script()
    return {"slots": len(roster), "spawned": spawned, "corpses_removed": removed_corpses,
            "living": len(living_monsters())}


def reset_escalation():
    """Name looked up by world.reboot.reset_monster_escalation on the daily reboot."""
    return reset_all_monsters()


def slot_report():
    scr, slots = get_slots()
    rows = []
    now = time.time()
    for slot_id, slot in sorted(slots.items()):
        mon = _monster_for_slot(slot_id)
        rows.append({
            "slot": slot_id,
            "kill_count": slot.get("kill_count"),
            "next_level": level_for_kills(slot.get("kill_count")),
            "alive": mon is not None,
            "level": int(mon.db.level or 1) if mon else None,
            "room": (mon.location.key if mon and mon.location else None),
            "room_id": (mon.location.db.illium_id if mon and mon.location else None),
            "home": slot.get("home_room_key"),
            "respawn_in": (round(slot["respawn_at"] - now, 1) if slot.get("respawn_at") else None),
            "scheduled_delay": slot.get("pending_delay"),
            "last_respawn_distance": slot.get("last_respawn_distance"),
            "timer_active": slot_id in _pending_calls,
        })
    return rows


def maintenance_tick():
    now = time.time()
    for c in corpses():
        decay_at = c.db.decay_at
        if decay_at and now >= decay_at:
            if c.location:
                c.location.msg_contents("The %s crumbles away into dust." % c.key)
            c.delete()
    scr, slots = get_slots()
    for slot_id, slot in list(slots.items()):
        if _monster_for_slot(slot_id) is not None:
            continue
        due = slot.get("respawn_at")
        if due is None:
            spawn_slot(slot_id)
        elif now >= due:
            do_respawn(slot_id)
        elif slot_id not in _pending_calls:
            _schedule(slot_id, due - now)
    try:
        from world.combat import regen_tick
        regen_tick()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world.undercroft import maintenance
        maintenance()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world.playground import replenish_floor_weapons
        replenish_floor_weapons()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world.ecosystem import ensure_ecosystem
        ensure_ecosystem()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()


class MonsterMaintenance(DefaultScript):
    def at_script_creation(self):
        self.key = MAINT_SCRIPT_KEY
        self.desc = "Illium monster respawns, corpse decay and player regeneration"
        self.interval = 5
        self.persistent = True


def ensure_maintenance_script():
    found = search_script(MAINT_SCRIPT_KEY)
    if found:
        scr = found[0]
        if scr.typeclass_path != "world.monsters.MonsterMaintenance":
            scr.swap_typeclass("world.monsters.MonsterMaintenance", clean_attributes=False)
        if not scr.is_active:
            scr.start()
        return scr
    return create_script("world.monsters.MonsterMaintenance", key=MAINT_SCRIPT_KEY,
                         persistent=True, interval=5)


def _maintenance_repeat(self):
    try:
        maintenance_tick()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()


MonsterMaintenance.at_repeat = _maintenance_repeat
