"""
Necromancer solo kit: Long Leash, per-minion upkeep, golems and Witch synergy.

Derived from the archived Islands of Myth Necromancer pages:
  - Scourge: Repair undead uses corpses; Mould body applies prepared flesh;
    Tauoranga, Kaha o tinana and Tumatarau give undead a hunger for flesh so
    they eat corpses; Ethereal bonding transfers the caster's energy.
  - Stygian Sorcerer and Voodooist: the caster transfers his own energy to
    undead (Mind surge).
  - Necroscope: Lethargy of shirija suspends undead in another realm; Recall
    minion brings them back.
  - Embalmer: mummification.
  - Lords of Undeath: lichdom strengthens necromantic abilities.
Timers, quantities and scaling are HOLM settings, because the pages give none.

No em dashes or en dashes.
"""

import random
import time
from collections import deque

from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_script

from world import necromancer as N

SCRIPT_KEY = "necro_minion_ticker"
LEASH_EARLY = 15
LEASH_MASTERY = 90
LEASH_LICH_BONUS = 15
MAX_RETURN_ROOMS = 5
IDLE_SECONDS = 5 * 60

# id of active minion count (golems excluded) -> decay rate multiplier
HORDE_DECAY = {0: 1.0, 1: 1.0, 2: 1.3, 3: 1.7, 4: 2.2, 5: 3.0}
HORDE_COST = {0: 1, 1: 1, 2: 1, 3: 2, 4: 3, 5: 4}
WEAK_BELOW = 30.0
SUPPLY_CAP = 20

# kind -> (minutes from full to falling apart alone, care type, need, spell allowed)
# Weakening starts at 30 percent, so the player should tend a main minion
# after about 10 to 12 minutes.
CARE = {
    "skeleton": (16.0, "bone", "bone repairs", True),
    "skeleton warrior": (16.0, "bone", "bone repairs", True),
    "bone archer": (16.0, "bone", "bone repairs", True),
    "zombie": (16.0, "flesh", "corpse patches", True),
    "ghoul": (15.0, "food", "corpses or blood", True),
    "vampire": (16.0, "blood", "blood or corpses", False),
    "abomination": (16.0, "flesh", "corpse patches", True),
    "mummy": (17.0, "flesh", "corpse patches", True),
    "wraith": (17.0, "essence", "spell energy or a corpse", True),
    "bone golem": (24.0, "bone", "bone repairs", True),
    "flesh golem": (20.0, "flesh", "corpse patches", True),
    "blood golem": (20.0, "blood", "blood or corpses", True),
    "iron golem": (24.0, "iron", "iron patching gold or spell", True),
}

GOLEMS = ("bone golem", "flesh golem", "blood golem", "iron golem")
def is_golem(kind):
    return kind in GOLEMS


def _log():
    from evennia.utils import logger
    logger.log_trace()


def one_line(text):
    return " ".join(str(text).split())


def tell(char, text):
    if char is not None:
        char.msg(one_line(text))


def online(char):
    try:
        return bool(char.sessions.count())
    except Exception:
        return False


# ------------------------------------------------------------------ leash length
def mastery(char):
    """Long Leash mastery, 0 to 100: half from branch levels, half from character levels."""
    if not N.unlocked(char, "long leash"):
        return 0
    bl = N.branch_level(char)
    cl = N.char_level(char)
    first = max(0.0, min(1.0, (bl - 7) / 13.0))
    second = max(0.0, min(1.0, (cl - 20) / 80.0)) if bl >= 20 else 0.0
    auto = int(round(50 * first + 50 * second))
    try:
        trained = int((char.db.mastery or {}).get("long leash", 0) or 0)
    except Exception:
        trained = 0
    # Training alone cannot exceed what the next stage allows by much; take the best.
    return max(0, min(100, max(auto, trained)))


def leash_seconds(char):
    if not N.unlocked(char, "long leash"):
        return 0
    secs = LEASH_EARLY + (LEASH_MASTERY - LEASH_EARLY) * mastery(char) / 100.0
    if N.is_lich(char):
        secs += LEASH_LICH_BONUS
    return int(round(secs))


# ------------------------------------------------------------------ ticker
class NecroTicker(DefaultScript):
    def at_script_creation(self):
        self.key = SCRIPT_KEY
        self.desc = "Necromancer leashed combat and minion upkeep."
        self.interval = 3
        self.persistent = True
        self.start_delay = True

    def at_repeat(self, **kwargs):
        char = self.obj
        if char is None or not N.records(char):
            if char is not None:
                char.ndb.necro_ticker_ok = False
            self.stop()
            return
        try:
            tick(char)
        except Exception:
            _log()


def ensure_ticker(char):
    try:
        cached = getattr(char.ndb, "necro_ticker_ok", False)
        if cached:
            return None
        for s in char.scripts.all():
            if s.key == SCRIPT_KEY:
                if not s.is_active:
                    s.start()
                char.ndb.necro_ticker_ok = True
                return s
        char.ndb.necro_ticker_ok = True
        return create_script(NecroTicker, obj=char, key=SCRIPT_KEY, persistent=True,
                             interval=3, start_delay=True, autostart=True)
    except Exception:
        _log()
        return None


# ------------------------------------------------------------------ helpers
def leashes(char):
    out = []
    for item in list(getattr(char.db, "necro_leashes", None) or []):
        d = dict(item)
        for k in ("minions", "targets"):
            d[k] = list(d.get(k) or [])
        out.append(d)
    return out


def save_leashes(char, items):
    char.db.necro_leashes = [dict(i) for i in items]


def leashed_ids(char):
    ids = set()
    for l in leashes(char):
        ids.update(int(x) for x in l["minions"])
    return ids


def find_leash(char, minion_id):
    for l in leashes(char):
        if int(minion_id) in [int(x) for x in l["minions"]]:
            return l
    return None


def locked(room):
    """True if equipment monsters or bosses lock this room. Minions are never exempt."""
    if room is None:
        return False
    from world import room_lock
    state = room_lock.get_room_lock_state(room, mover=None)
    return bool(state.get("locked") and state.get("blocks_walk"))


def path_between(start, end, limit=MAX_RETURN_ROOMS):
    """Shortest path as a list of rooms after start, or None if further than limit."""
    if start is None or end is None:
        return None
    if start == end:
        return []
    seen = {start.id}
    q = deque([(start, [])])
    while q:
        room, path = q.popleft()
        if len(path) >= limit:
            continue
        for ex in room.exits:
            dest = getattr(ex, "destination", None)
            if dest is None or dest.id in seen:
                continue
            nxt = path + [dest]
            if dest == end:
                return nxt
            seen.add(dest.id)
            q.append((dest, nxt))
    return None


def _foe_alive(foe, room):
    try:
        return bool(foe is not None and foe.pk and foe.location == room
                    and N._int(foe.db.hp) > 0 and not N.is_minion(foe))
    except Exception:
        return False


def _name(obj):
    try:
        return str(obj.tier_name())
    except Exception:
        return str(getattr(obj, "key", "something"))


def minion_objects(char, leash):
    out = []
    by_id = {int(r["id"]): r for r in N.records(char)}
    for rid in leash["minions"]:
        r = by_id.get(int(rid))
        if not r or r.get("state") != "active":
            continue
        obj = N._find_obj(r.get("obj_id"))
        if obj is not None and N._int(obj.db.hp) > 0:
            out.append(obj)
    return out


def drop_leash(char, room_id):
    save_leashes(char, [l for l in leashes(char) if l.get("room") != room_id])


def put_leash(char, leash):
    items = [l for l in leashes(char) if l.get("room") != leash.get("room")]
    items.append(leash)
    save_leashes(char, items)


# ------------------------------------------------------------------ movement
def capture_fight(char, source):
    """Remember the fight before disengage_if_left clears it."""
    try:
        if not getattr(char.db, "necro_minions", None):
            return
        char.ndb.necro_left_fight = None
        char.ndb.necro_left_lock = None
        if source is None or char.location == source:
            return
        lock_state = None
        from world import room_lock
        st = room_lock.get_room_lock_state(source, mover=char)
        if st.get("locked") and st.get("blocks_walk"):
            lock_state = [o.id for o in st.get("lockers", [])]
        char.ndb.necro_left_lock = {"room": source.id, "lockers": lock_state or []}
        foes = []
        t = getattr(char.ndb, "combat_target", None)
        if t is not None:
            foes.append(t)
        for m in list(getattr(char.ndb, "engaged_mobs", None) or []):
            if m not in foes:
                foes.append(m)
        foes = [f.id for f in foes if _foe_alive(f, source)]
        if foes and N._int(char.db.hp) > 0:
            char.ndb.necro_left_fight = {"room": source.id, "targets": foes}
    except Exception:
        _log()


def before_follow(char, source):
    """Start a leash if the owner walked out of a fight. Handle rejoining."""
    if not getattr(char.db, "necro_minions", None):
        return set()
    now = time.time()
    # Owner walked back in: minions in that room rejoin him.
    for l in leashes(char):
        if char.location is not None and l.get("room") == char.location.id:
            drop_leash(char, l["room"])
    snap = getattr(char.ndb, "necro_left_fight", None)
    char.ndb.necro_left_fight = None
    lock_snap = getattr(char.ndb, "necro_left_lock", None)
    char.ndb.necro_left_lock = None
    was_locked = bool(source is not None and (
        locked(source) or (lock_snap and lock_snap.get("room") == source.id and lock_snap.get("lockers"))))

    # Minions already in a locked room that the owner escaped stay locked there.
    locked_here = []
    if was_locked:
        for r in N.records(char):
            if r.get("state") == "active":
                o = N._find_obj(r.get("obj_id"))
                if o is not None and o.location == source and not find_leash(char, r["id"]):
                    locked_here.append(int(r["id"]))

    start = None
    mins = []
    if snap and source is not None and snap.get("room") == source.id:
        if N.unlocked(char, "long leash") and not absence(char, now, check_online=False):
            mins = []
            for r in N.records(char):
                if r.get("state") == "active":
                    o = N._find_obj(r.get("obj_id"))
                    if o is not None and o.location == source and N._int(o.db.hp) > 0:
                        mins.append(int(r["id"]))
            start = list(snap["targets"])
    if locked_here:
        mins = sorted(set(mins) | set(locked_here))
        if not start:
            from world import room_lock
            start = [o.id for o in room_lock.get_room_lock_state(source, mover=None).get("lockers", [])]

    if mins:
        duration = leash_seconds(char)
        leash = {
            "room": source.id, "minions": mins, "targets": start or [],
            "remaining": float(duration), "last": now, "kills": 0, "xp": 0,
            "waiting": not bool(duration),
        }
        put_leash(char, leash)
        if was_locked:
            ids = list((lock_snap or {}).get("lockers") or [])
            from world import room_lock
            for o in room_lock.get_room_lock_state(source, mover=None).get("lockers", []):
                if o.id not in ids:
                    ids.append(o.id)
            leash["lockers"] = ids
            put_leash(char, leash)
        ensure_ticker(char)
        return leashed_ids(char)
    return leashed_ids(char)


def leash_locked(leash, room):
    if room is None:
        return False
    for oid in leash.get("lockers") or []:
        if _foe_alive(N._find_obj(oid), room):
            return True
    return locked(room)


def absence(char, now=None, check_online=True):
    now = time.time() if now is None else now
    if N._int(char.db.hp) <= 0:
        return "dead"
    if check_online and not online(char):
        return "offline"
    last = getattr(char.ndb, "necro_last_input", None)
    if last is None:
        last = getattr(char.db, "necro_last_input", None)
    if last is not None and now - float(last) > IDLE_SECONDS:
        return "idle"
    return None


# ------------------------------------------------------------------ activity
def note_input(char, raw):
    try:
        if not raw or not isinstance(raw, str) or not getattr(char.db, "necro_minions", None):
            return
        now = time.time()
        char.ndb.necro_last_input = now
        ensure_ticker(char)
    except Exception:
        pass


def on_login(char):
    if getattr(char.db, "necro_minions", None):
        now = time.time()
        char.ndb.necro_last_input = now
        for l in leashes(char):
            l["last"] = now
            put_leash(char, l)
        char.ndb.necro_upkeep_at = now
        char.db.necro_upkeep_at = now
        ensure_ticker(char)


def on_logout(char):
    if getattr(char.db, "necro_minions", None):
        try:
            advance_upkeep(char, force=True)
            for l in leashes(char):
                end_leash(char, l, "offline")
        except Exception:
            _log()


# ------------------------------------------------------------------ ending a leash
def end_leash(char, leash, reason):
    """Disengage minions and send them home. Returns the outcome."""
    room = N._find_obj(leash.get("room"))
    mins = minion_objects(char, leash)
    place = room.key if room is not None else "somewhere"
    kills = int(leash.get("kills", 0))
    xp = int(leash.get("xp", 0))
    score = " %d kill%s, %d XP." % (kills, "" if kills == 1 else "s", xp)

    if not mins:
        drop_leash(char, leash["room"])
        text = "Your minions lost the fight in %s." % place + score
        tell(char, text)
        return "lost"

    if room is not None and leash_locked(leash, room):
        leash["waiting"] = True
        leash["end_reason"] = reason
        first = not leash.get("lock_told")
        leash["lock_told"] = True
        put_leash(char, leash)
        if first:
            tell(char, "Your minions are locked in %s until the fight there ends." % place)
        return "locked"

    path = path_between(room, char.location)
    # Call them home by force only when the owner recalled them or stopped playing.
    forced = reason in ("recall", "offline", "idle", "dead")
    drop_leash(char, leash["room"])

    if path is None and not forced:
        for m in mins:
            crumble(char, m)
        text = "The bond snaps: your minions in %s are too far away and crumble." % place + score
        tell(char, text)
        return "crumbled"

    for m in mins:
        if path:
            # Walk the route back, silently, to avoid a trail of room messages.
            for step in path:
                m.move_to(step, quiet=True, move_type="move")
        elif char.location is not None:
            m.move_to(char.location, quiet=True)

    if reason == "won":
        text = "Your minions finished the fight in %s and come back." % place + score
    elif reason == "time":
        text = "Your hold fades: your minions leave the fight in %s and come back." % place + score
    elif reason == "offline":
        text = "Your minions left the fight in %s while you were away." % place + score
    elif reason == "idle":
        text = "You stood idle too long, so your minions left %s and came back." % place + score
    elif reason == "dead":
        text = "With you dead, your minions abandon the fight in %s." % place + score
    else:
        text = "Your minions disengage in %s and return to you." % place
    if reason == "recall":
        return text
    tell(char, text)
    return reason


def crumble(char, obj):
    """Minion falls apart but keeps its record and gear for recovery."""
    room = obj.location
    name = N.minion_name(obj)
    if room is not None:
        room.msg_contents("%s crumbles into a heap." % N._cap(name), exclude=[char])
    obj.db.hp = 0
    obj.move_to(None, quiet=True)
    N._update_record(char, N._int(obj.db.necro_minion_id), state="fallen", hp=0,
                     fallen_at=time.time(), obj_id=obj.id)


def recall_leashed(char, text=""):
    refusal = N.access_refusal(char)
    if refusal:
        return refusal
    raw = (text or "").strip().lower()
    items = leashes(char)
    wanted = None
    if raw and raw not in ("all", "minion", "minions"):
        rec = N.find_record(char, raw, states=("active",))
        if rec is not None:
            wanted = find_leash(char, rec["id"])
        if wanted is None:
            return None
    else:
        wanted = None
    if not items:
        return None
    out = []
    for l in ([wanted] if wanted else items):
        res = end_leash(char, l, "recall")
        if res == "locked":
            room = N._find_obj(l["room"])
            out.append("Your minions cannot leave %s while the room is locked." % (room.key if room else "that room"))
        else:
            out.append(str(res))
    return " ".join(out)


# ------------------------------------------------------------------ remote combat
def remote_kill(char, target):
    """Award a remote minion kill to the owner without disturbing his current fight."""
    from world import combat

    saved = {
        "target": char.ndb.combat_target,
        "engaged": list(char.ndb.engaged_mobs or []),
        "queue": list(char.ndb.combat_queue or []),
        "round": char.ndb.combat_round,
    }
    loop = combat._loops.get(char.id)
    before = N._int(char.db.xp)
    char.ndb.necro_remote_kill = True
    try:
        combat.monster_died(char, target, keep_engaged=True)
    finally:
        char.ndb.necro_remote_kill = False
        # Keep a fight the owner started elsewhere exactly as it was.
        if saved["target"] is not None and saved["target"] is not target:
            char.ndb.combat_target = saved["target"]
            char.ndb.engaged_mobs = saved["engaged"]
            char.ndb.combat_queue = saved["queue"]
            char.ndb.combat_round = saved["round"]
            if loop is not None:
                combat._loops[char.id] = loop
                try:
                    if not loop.running:
                        combat._ensure_loop(char)
                except Exception:
                    _log()
    return max(0, N._int(char.db.xp) - before)


def tick_leash(char, leash, now):
    room = N._find_obj(leash.get("room"))
    if room is None:
        end_leash(char, leash, "time")
        return
    if char.location == room:
        drop_leash(char, leash["room"])
        return

    elapsed = max(0.0, now - float(leash.get("last", now)))
    leash["last"] = now
    gone = absence(char, now)

    if leash.get("waiting"):
        reason = leash.get("end_reason") or "time"
        if not minion_objects(char, leash):
            end_leash(char, leash, "lost")
            return
        if not leash_locked(leash, room):
            end_leash(char, leash, gone or reason)
            return
        # Locked: pause the leash if the owner is gone; otherwise keep fighting
        # until the locking monsters die.
        if gone:
            put_leash(char, leash)
            return
    elif gone:
        end_leash(char, leash, gone)
        return
    else:
        leash["remaining"] = float(leash.get("remaining", 0)) - elapsed
        if leash["remaining"] <= 0:
            end_leash(char, leash, "time")
            return

    mins = minion_objects(char, leash)
    if not mins:
        end_leash(char, leash, "lost")
        return

    foes = [N._find_obj(i) for i in leash["targets"]]
    foes = [f for f in foes if _foe_alive(f, room)]
    for oid in leash.get("lockers") or []:
        o = N._find_obj(oid)
        if _foe_alive(o, room) and o not in foes:
            foes.append(o)
    if locked(room):
        from world import room_lock
        for locker in room_lock.get_room_lock_state(room, mover=None).get("lockers", []):
            if locker not in foes:
                foes.append(locker)
    if not foes:
        end_leash(char, leash, "won")
        return

    target = foes[0]
    for m in mins:
        if not _foe_alive(target, room):
            foes = [f for f in foes if _foe_alive(f, room)]
            if not foes:
                break
            target = foes[0]
        if N._int(m.db.hp) <= 0:
            continue
        N.strike(char, m, target, silent=True)
        if not _foe_alive(target, room) and N._int(target.db.hp) <= 0:
            xp = remote_kill(char, target)
            leash["kills"] = int(leash.get("kills", 0)) + 1
            leash["xp"] = int(leash.get("xp", 0)) + xp

    foes = [f for f in foes if _foe_alive(f, room)]
    from world import combat_control, party
    in_party = party.in_party(char)
    allies = [char2 for char2 in room.contents
              if char2.db.is_monster is not True and not N.is_minion(char2)
              and getattr(char2, "has_account", False)]

    for foe in foes:
        mins = minion_objects(char, leash)
        if not mins:
            break
        try:
            ctrl = combat_control.consume_control_turn(foe, attacker=char)
            if ctrl.get("blocked"):
                continue
        except Exception:
            pass
        front = front_of(mins)
        # In a party the golem never takes the tank role.
        if in_party and is_golem(str(front.db.necro_kind or "")):
            others = [m for m in mins if not is_golem(str(m.db.necro_kind or ""))]
            if not others or allies:
                continue
            front = front_of(others)
        hit_minion(foe, front)

    foes = [f for f in foes if _foe_alive(f, room)]
    leash["targets"] = [f.id for f in foes]
    put_leash(char, leash)
    if not minion_objects(char, leash):
        end_leash(char, leash, "lost")
    elif not foes:
        end_leash(char, leash, "won")


def front_of(mins):
    def rank(o):
        kind = str(getattr(o.db, "necro_kind", "") or "")
        return N.FRONT_PRIORITY.index(kind) if kind in N.FRONT_PRIORITY else 99
    return sorted(mins, key=rank)[0]


def hit_minion(mob, front):
    low, high = N._int(mob.db.dmg_min, 1), N._int(mob.db.dmg_max, 2)
    dmg = random.randint(min(low, high), max(low, high))
    _weapons, armor = N.gear_bonus(front)
    dmg = max(1, dmg - 2 * armor)
    kind = str(front.db.necro_kind or "")
    if is_golem(kind):
        dmg = max(1, int(round(dmg * (0.4 if kind == "iron golem" else 0.5))))
    if kind == "blood golem":
        heal = max(0, dmg // 2)
        front.db.hp = min(N._int(front.db.max_hp), N._int(front.db.hp) + heal)
    front.db.hp = N._int(front.db.hp) - dmg
    return dmg


# ------------------------------------------------------------------ upkeep
def _rate_count(recs):
    return sum(1 for r in recs if r.get("state") == "active" and not is_golem(r.get("kind")))


def _table(table, n):
    return table[max(0, min(max(table), int(n)))]


def decay_per_second(char, rec, count):
    care = CARE.get(rec.get("kind"), CARE["skeleton"])
    minutes = care[0]
    rate = 100.0 / (minutes * 60.0)
    if not is_golem(rec.get("kind")):
        rate *= _table(HORDE_DECAY, count)
    if N.is_lich(char):
        rate *= 0.8
    return rate


def care_cost(char, rec, count=None):
    if is_golem(rec.get("kind")):
        return 1
    if count is None:
        count = _rate_count(N.records(char))
    return _table(HORDE_COST, count)


def supplies(char):
    return N._int(getattr(char.db, "necro_supplies", 0))


def condition(rec):
    v = rec.get("condition")
    return 100.0 if v is None else float(v)


def damage_factor(rec):
    c = condition(rec) if rec else 100.0
    if c >= WEAK_BELOW:
        return 1.0
    return 0.4 + 0.3 * max(0.0, c) / WEAK_BELOW


def advance_upkeep(char, now=None, force=False):
    """Apply upkeep decay for active play time. Existing minions start at full condition."""
    now = time.time() if now is None else now
    last = getattr(char.ndb, "necro_upkeep_at", None)
    if last is None:
        last = getattr(char.db, "necro_upkeep_at", None)
    if last is None:
        char.ndb.necro_upkeep_at = now
        char.db.necro_upkeep_at = now
        return
    elapsed = max(0.0, now - float(last))
    if elapsed <= 0:
        return
    if not force and elapsed < 30:
        return
    char.ndb.necro_upkeep_at = now
    if not online(char):
        # No decay while logged out. Existing tests and offline commands start clean.
        char.db.necro_upkeep_at = now
        return
    last_input = getattr(char.ndb, "necro_last_input", None)
    if last_input is not None and float(last) > float(last_input) + IDLE_SECONDS:
        char.db.necro_upkeep_at = now
        return
    # A long gap (server reload) must not destroy minions all at once.
    elapsed = min(elapsed, 120.0)

    recs = N.records(char)
    count = _rate_count(recs)
    weakened = []
    fallen = []
    for r in recs:
        if r.get("state") != "active":
            continue
        before = condition(r)
        after = before - decay_per_second(char, r, count) * elapsed
        r["condition"] = round(max(0.0, after), 3)
        if after <= 0:
            fallen.append(r)
        elif before >= WEAK_BELOW > after and not r.get("upkeep_warned"):
            r["upkeep_warned"] = True
            weakened.append(r)
    N.save_records(char, recs)
    char.db.necro_upkeep_at = now
    away = leashed_ids(char)
    for r in fallen:
        obj = N._find_obj(r.get("obj_id"))
        if obj is not None:
            crumble(char, obj)
        else:
            N._update_record(char, r["id"], state="fallen", hp=0, fallen_at=now)
    # One combined message per change, never one per tick.
    parts = []
    if weakened:
        near = [r for r in weakened if int(r["id"]) not in away]
        far = [r for r in weakened if int(r["id"]) in away]
        if near:
            parts.append("%s %s weakening from neglect" % (
                ", ".join(r["name"] for r in near), "is" if len(near) == 1 else "are"))
        if far:
            parts.append("%s %s wearing out out of reach" % (
                ", ".join(r["name"] for r in far), "is" if len(far) == 1 else "are"))
    if fallen:
        parts.append("%s fell apart from neglect" % ", ".join(r["name"] for r in fallen))
    if parts:
        text = "; ".join(parts)
        suffix = ". Tend them with: tend" if weakened else ""
        tell(char, N._cap(text) + suffix)
    if fallen:
        for l in leashes(char):
            if not minion_objects(char, l):
                end_leash(char, l, "lost")


def tick(char, now=None):
    now = time.time() if now is None else now
    if getattr(char.ndb, "necro_ticking", False):
        return
    char.ndb.necro_ticking = True
    try:
        advance_upkeep(char, now)
        for l in leashes(char):
            tick_leash(char, l, now)
    finally:
        char.ndb.necro_ticking = False


# ------------------------------------------------------------------ caring
def _corpse_yield(corpse):
    return max(1, int(round(3 * N.corpse_freshness(corpse))))


def salvage(char, text=""):
    refusal = N.access_refusal(char)
    if refusal:
        return refusal
    corpse = N.find_corpse(char, text)
    if corpse is None:
        return "There is no corpse here to strip for parts."
    have = supplies(char)
    if have >= SUPPLY_CAP:
        return "You already carry %d undead supplies. That is plenty." % have
    gain = _corpse_yield(corpse)
    name = N.corpse_short(corpse)
    N.consume_corpse(corpse)
    char.db.necro_supplies = min(SUPPLY_CAP, have + gain)
    return "You strip %s for bones, flesh and blood. Supplies: %d/%d." % (name, supplies(char), SUPPLY_CAP)


def _find_selector(char, text):
    raw = (text or "").strip()
    recs = [r for r in N.records(char) if r.get("state") == "active"]
    if raw:
        return N.find_record(char, raw, states=("active",))
    near = []
    for r in recs:
        o = N._find_obj(r.get("obj_id"))
        if o is not None and o.location == char.location:
            near.append(r)
    if not near:
        return None
    return sorted(near, key=condition)[0]


def spell_cost(char, cost_units):
    mx = max(40, N._int(getattr(char.db, "max_sp", 40), 40))
    return max(6, int(round(mx * 0.12))) * cost_units


def tend(char, text=""):
    refusal = N.access_refusal(char)
    if refusal:
        return refusal
    advance_upkeep(char, force=True) if getattr(char.ndb, "necro_upkeep_at", None) or getattr(char.db, "necro_upkeep_at", None) else None
    raw = (text or "").strip()
    who, method = raw, ""
    low = raw.lower()
    for sep in (" with ", " using ", "="):
        if sep in low:
            i = low.index(sep)
            who, method = raw[:i].strip(), raw[i + len(sep):].strip()
            break
    if who.lower() == "all":
        return "Tend your minions one at a time: tend <minion>. The dead do not appreciate group care."
    rec = _find_selector(char, who)
    if rec is None:
        return "Tend which minion? Try: tend <minion> [with corpse|spell|blood|part]."
    obj = N._find_obj(rec.get("obj_id"))
    if obj is None or obj.location != char.location or find_leash(char, rec["id"]):
        return "%s is out of reach. You cannot tend it while it fights away from you." % N._cap(rec["name"])
    if condition(rec) >= 99.5:
        return "%s needs nothing yet. It seems almost disappointed." % N._cap(rec["name"])

    minutes, kind, need, spell_ok = CARE.get(rec["kind"], CARE["skeleton"])
    cost = care_cost(char, rec)
    m = method.lower()
    if not m:
        if rec["kind"] == "iron golem":
            m = "gold" if _gold(char) >= iron_gold(char) else "spell"
        elif kind == "essence":
            m = "spell"
        elif supplies(char) >= cost:
            m = "supplies"
        elif N.room_corpses(char):
            m = "corpse"
        elif _carried_parts(char):
            m = "part"
        elif kind in ("blood", "food"):
            m = "blood"
        else:
            m = "spell"

    used = ""
    if m in ("spell", "patch", "magic", "energy"):
        if not spell_ok:
            return "%s wants blood or a corpse, not a lecture in magic." % N._cap(rec["name"])
        sp = spell_cost(char, cost)
        if N._int(char.db.sp) < sp:
            return "That patch spell needs %d spell points." % sp
        char.db.sp = N._int(char.db.sp) - sp
        used = "a patch spell for %d SP" % sp
    elif m == "blood":
        if kind not in ("blood", "food"):
            return "%s needs %s, not blood." % (N._cap(rec["name"]), need)
        mx = max(1, N._int(char.db.max_hp, 1))
        hp_cost = max(2, int(round(mx * 0.15))) * cost
        vessel = N._int(getattr(char.db, "unraveler_blood", 0))
        if vessel >= cost:
            char.db.unraveler_blood = vessel - cost
            used = "blood from your vessel"
        elif N._int(char.db.hp) - hp_cost >= max(1, int(mx * 0.2)):
            char.db.hp = N._int(char.db.hp) - hp_cost
            used = "%d HP of your own blood" % hp_cost
        else:
            return "You have no blood to spare. Find it a corpse."
    elif m in ("gold", "iron") and rec["kind"] == "iron golem":
        from world import shop_economy
        g = iron_gold(char)
        if shop_economy.purse(char) < g:
            return "Patching the iron golem needs %d gold, or: tend %s with spell." % (g, rec["kind"])
        shop_economy.add_purse(char, -g)
        used = "%d gold of scrap iron" % g
    elif m in ("supplies", "supply", "parts"):
        if supplies(char) < cost:
            return "You need %d undead supplies, and have %d." % (cost, supplies(char))
        char.db.necro_supplies = supplies(char) - cost
        used = "%d corpse supplies" % cost
    elif m == "part":
        parts = _carried_parts(char)
        if len(parts) < cost:
            return "You need %d carried corpse part%s." % (cost, "" if cost == 1 else "s")
        names = []
        for p in parts[:cost]:
            names.append(p.key)
            p.delete()
        used = ", ".join(names)
    else:
        corpse = N.find_corpse(char, "" if m in ("corpse", "body") else method)
        pool = N.room_corpses(char)
        # Gather enough corpses if the first is stale or the horde is hungry.
        chosen = []
        if corpse is not None:
            chosen.append(corpse)
        have = supplies(char)
        total = sum(_corpse_yield(c) for c in chosen)
        for c in pool:
            if total + have >= cost:
                break
            if c not in chosen:
                chosen.append(c)
                total += _corpse_yield(c)
        if not chosen:
            return "There is no corpse here. Try: tend %s with %s." % (
                rec["kind"], "blood" if kind in ("blood", "food") else "spell")
        if total + have < cost:
            return "%s needs %d supplies while you run this horde. There is not enough here." % (
                N._cap(rec["name"]), cost)
        if total >= cost:
            left = have + (total - cost)
        else:
            left = have + total - cost
        names = [N.corpse_short(c) for c in chosen]
        for c in chosen:
            N.consume_corpse(c)
        char.db.necro_supplies = min(SUPPLY_CAP, left)
        used = "parts of " + ", ".join(names)

    recs = N.records(char)
    for r in recs:
        if r["id"] == rec["id"]:
            r["condition"] = 100.0
            r["upkeep_warned"] = False
    N.save_records(char, recs)
    verbs = {
        "bone": "You wire new bone into %s",
        "food": "%s feeds",
        "blood": "%s feeds",
        "flesh": "You patch %s",
        "essence": "You steady %s",
        "iron": "You hammer %s back into shape",
    }
    verb = verbs.get(kind, "You tend %s") % N._cap(rec["name"]) if kind in ("food", "blood") else verbs.get(kind, "You tend %s") % rec["name"]
    return one_line("%s with %s. It will need you again later, of course." % (verb, used))


def _carried_parts(char):
    return [o for o in char.contents if getattr(o.db, "beast_part", False)]


def _gold(char):
    from world import shop_economy
    return shop_economy.purse(char)


def iron_gold(char):
    return max(5, N.char_level(char) // 5)


def status_line(char, rec, count=None):
    care = CARE.get(rec.get("kind"), CARE["skeleton"])
    c = condition(rec)
    state = rec.get("state")
    if state != "active":
        return "upkeep %d%%, paused (%s)" % (int(round(c)), state)
    if count is None:
        count = _rate_count(N.records(char))
    rate = decay_per_second(char, rec, count)
    left = int(c / rate / 60.0) if rate > 0 else 0
    word = "weakened" if c < WEAK_BELOW else "stable"
    return "upkeep %d%% %s, falls apart in %d min, needs %s (cost %d)" % (
        int(round(c)), word, left, care[2], care_cost(char, rec, count))


# ------------------------------------------------------------------ golems
def golem_records(char):
    return [r for r in N.records(char) if is_golem(r.get("kind"))]


def summon_golem(char, text=""):
    refusal = N.access_refusal(char)
    if refusal:
        return refusal
    raw = (text or "").strip().lower()
    raw = raw.replace(" golem", "").strip()
    if raw in ("", "golem"):
        raw = "bone"
    material, _, corpse_text = raw.partition(" ")
    kind = "%s golem" % material
    if kind not in GOLEMS:
        return "Golems: bone, flesh, blood, iron. Try: golem bone."
    ability = "summon %s" % kind
    if not N.unlocked(char, ability):
        row = [r for r in N.UNLOCK_ORDER if r[0] == ability][0]
        if row[3] == "gl":
            return "You learn %s at Necromancer branch guild level %d." % (ability, row[4])
        return "You learn %s at branch guild level 20 and character level %d." % (ability, row[4])
    if golem_records(char):
        g = golem_records(char)[0]
        return "You already have %s (%s). One golem at a time." % (g["name"], g["state"])
    mx = max(40, N._int(char.db.max_sp, 40))
    sp = max(8, int(round(mx * 0.20)))
    if N._int(char.db.sp) < sp:
        return "Summoning a golem needs %d spell points." % sp

    from world import shop_economy
    corpse = None
    gold = 0
    blood = 0
    if material in ("bone", "flesh"):
        corpse = N.find_corpse(char, corpse_text)
        if corpse is None:
            return "A %s needs a corpse here." % kind
    elif material == "blood":
        hpmax = max(1, N._int(char.db.max_hp, 1))
        blood = max(2, int(round(hpmax * 0.25)))
        if N._int(char.db.hp) - blood < 1:
            return "You do not have enough blood for a blood golem."
    elif material == "iron":
        gold = max(20, N.char_level(char) * 2)
        if shop_economy.purse(char) < gold:
            return "An iron golem needs %d gold for scrap." % gold

    if corpse is not None:
        rec = N._new_record(char, kind, corpse)
    else:
        rec = _fresh_record(char, kind)
    level = N.char_level(char)
    spec = N.MINION_TYPES[kind]
    owner_hp = max(20, N._int(char.db.max_hp, 20))
    hp = int(round(max(spec["hp"] + 6 * level, owner_hp * (5.0 if material == "iron" else 4.0))))
    rec["level"] = level
    rec["max_hp"] = hp
    rec["hp"] = hp
    rec["condition"] = 100.0
    if corpse is not None:
        N.consume_corpse(corpse)
    if gold:
        shop_economy.add_purse(char, -gold)
    if blood:
        char.db.hp = N._int(char.db.hp) - blood
    char.db.sp = N._int(char.db.sp) - sp
    N.spawn_body(char, rec)
    recs = N.records(char)
    recs.append(rec)
    N.save_records(char, recs)
    ensure_ticker(char)
    return one_line("You assemble %s. It steps in front of you and waits for something to regret this." % rec["name"])


def _fresh_record(char, kind):
    recs = N.records(char)
    return {
        "id": 1 + max([N._int(r.get("id")) for r in recs] or [0]),
        "kind": kind, "name": "an %s" % kind if kind.startswith("iron") else "a %s" % kind,
        "level": N.char_level(char), "max_hp": 1, "hp": 1, "upgrades": 0,
        "recoveries": 0, "reboot": N._reboot_id(), "state": "active", "obj_id": None,
    }


# ------------------------------------------------------------------ damage and synergy
def engaged_minions(char):
    """Active minions (golems included) currently fighting for char."""
    from world import combat
    out = []
    try:
        own_fight = combat.in_combat(char)
    except Exception:
        own_fight = False
    away = leashed_ids(char)
    paused = set()
    for l in leashes(char):
        if l.get("waiting") and absence(char):
            paused.update(int(x) for x in l["minions"])
    for r in N.records(char):
        if r.get("state") != "active":
            continue
        o = N._find_obj(r.get("obj_id"))
        if o is None or N._int(o.db.hp) <= 0:
            continue
        rid = int(r["id"])
        if rid in away:
            if rid not in paused:
                out.append(o)
        elif own_fight and o.location == char.location:
            out.append(o)
    return out


def witch_bonus(char, count=None):
    try:
        if char is None or not getattr(char.db, "necro_minions", None):
            return 0.0
        if not N.is_necromancer(char):
            return 0.0
        from world import heathen_witch_unraveler as W
        if not W.is_witch(char):
            return 0.0
        n = len(engaged_minions(char)) if count is None else int(count)
        if n <= 0:
            return 0.0
        return min(0.40, 0.15 + 0.0625 * (n - 1))
    except Exception:
        return 0.0


def witch_status(char):
    try:
        from world import heathen_witch_unraveler as W
        if N.is_necromancer(char) and W.is_witch(char):
            n = len(engaged_minions(char))
            return "Witch synergy: +%d%% Witch damage now (%d minions engaged; +15%% for 1, up to +40%%)." % (
                int(round(100 * witch_bonus(char))), n)
    except Exception:
        pass
    return ""


def horde_mult(n):
    """Every extra active minion makes the horde hit harder together."""
    return 1.0 + 0.25 * max(0, int(n) - 1)


KIND_POWER = {
    "skeleton": 0.55, "skeleton warrior": 0.85, "bone archer": 0.90, "ghoul": 0.85,
    "abomination": 0.90, "mummy": 1.00, "wraith": 1.10, "vampire": 1.20,
    "zombie": 0.80,
    "bone golem": 0.50, "flesh golem": 0.55, "blood golem": 0.55, "iron golem": 0.65,
}


def reference_spell(char):
    """Average reference caster spell at the owner's level, before concentration."""
    from world import spells
    level = N.char_level(char)
    amount = 18.5 + 1.5 * level
    try:
        from world import stat_engine
        amount *= stat_engine.spell_multiplier(char, "magic blast", "attack")
    except Exception:
        pass
    try:
        from world import monster_grading
        amount *= monster_grading.power_spike_mult(char)
    except Exception:
        pass
    try:
        from world import guild_spike
        amount *= guild_spike.caster_mult(char)
    except Exception:
        pass
    try:
        from world import overcap_play
        amount *= overcap_play.damage_mult(char, ("magic blast",))
    except Exception:
        pass
    return float(amount)


def minion_damage(char, m, rec=None, count=None, target=None):
    kind = str(m.db.necro_kind or "skeleton")
    spec = N.MINION_TYPES.get(kind, N.MINION_TYPES["skeleton"])
    low, high = spec["dmg"]
    lvl = N._int(m.db.level, 1)
    base = random.randint(low, high) + lvl // 3
    weapons, _armor = N.gear_bonus(m)
    base += 3 * weapons
    base += 2 * (N._int(rec.get("upgrades")) if rec else 0)

    # Scale with the owner, but a weaker corpse still gives a weaker servant.
    owner = N.char_level(char)
    corpse_ratio = max(0.5, min(1.0, (lvl + 5) / float(owner + 5)))
    scaled = reference_spell(char) * 0.30 * KIND_POWER.get(kind, 0.6) * corpse_ratio
    scaled *= random.uniform(0.9, 1.1)
    scaled *= 1.0 + 0.10 * N._int(rec.get("upgrades") if rec else 0) + 0.15 * weapons
    dmg = max(float(base), scaled)

    if count is None:
        count = max(1, _rate_count(N.records(char)))
    dmg *= horde_mult(count)
    if N.is_lich(char):
        dmg *= 1.25
    if N.ritual_active(char):
        dmg *= 0.5
    dmg *= damage_factor(rec)
    if target is not None:
        from world import extreme_classes, heathen_witch_unraveler

        # Huge raid bosses resist lesser undead; Dragons remain the specialists there.
        if extreme_classes.is_huge_boss(target):
            xp = max(extreme_classes.HUGE_BOSS_XP_THRESHOLD, extreme_classes.target_xp_value(target))
            import math
            lo = extreme_classes.HUGE_BOSS_XP_THRESHOLD
            hi = extreme_classes.TIAMAT_XP_CEILING
            frac = max(0.0, min(1.0, math.log(float(xp) / lo) / math.log(float(hi) / lo)))
            dmg *= 0.60 - 0.10 * frac
        witch = heathen_witch_unraveler.incoming_damage_mult(target)
        if witch > 1.0:
            dmg *= witch
    return max(1, int(round(dmg)))


def storage_block(char, rec):
    leash = find_leash(char, rec["id"])
    if leash:
        room = N._find_obj(leash.get("room"))
        if leash_locked(leash, room):
            return "%s is locked in %s until the fight there ends." % (
                N._cap(rec["name"]), room.key if room else "another room")
        remaining = [x for x in leash["minions"] if int(x) != int(rec["id"])]
        if remaining:
            leash["minions"] = remaining
            put_leash(char, leash)
        else:
            drop_leash(char, leash["room"])
    return None


def after_repair(char, rec, fresh):
    """A corpse used for Repair undead also restores upkeep when it covers the cost."""
    cost = care_cost(char, rec)
    have = supplies(char)
    gain = max(1, int(round(3 * fresh)))
    if gain + have < cost:
        return
    N._update_record(char, rec["id"], condition=100.0, upkeep_warned=False)
    char.db.necro_supplies = min(SUPPLY_CAP, have + gain - cost)


def leash_text(char):
    refusal = N.access_refusal(char)
    if refusal:
        return refusal
    if not N.unlocked(char, "long leash"):
        return "You learn Long leash at Necromancer branch guild level 7. Until then your minions always follow you."
    line = "Long leash %d%%: your minions keep fighting %d seconds after you leave." % (
        mastery(char), leash_seconds(char))
    items = leashes(char)
    if items:
        names = []
        for l in items:
            room = N._find_obj(l.get("room"))
            names.append("%s (%d s)" % (room.key if room else "somewhere", max(0, int(l.get("remaining", 0)))))
        line += " Away: " + ", ".join(names) + "."
    return one_line(line)


def recall_command(char, text=""):
    refusal = N.access_refusal(char)
    if refusal:
        return refusal
    res = recall_leashed(char, text)
    if res:
        return res
    return "None of your minions are fighting away from you."
