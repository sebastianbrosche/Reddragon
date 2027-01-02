"""
Travelers' Guild AFK autowalk (BBSB-179, 29 Dec 2026).

Maxing the Travelers' Guild (guild level 10) unlocks a simple idle walker.

  autowalk <area>          walk to an area you cleared by hand and farm it
  autowalk <area> <secs>   same, and set the pause between rooms
  autowalk wait <secs>     set the pause between rooms (default 20)
  autowalk stop            stop the autowalk
  autowalk status          show what the autowalk is doing
  autowalk areas           list areas you have cleared by hand

Behaviour:
  * Only areas the player has cleared by hand once (every room of the
    area visited while not autowalking).
  * Walks to Gnosis's Shrine on foot, steps through the portal, then
    tours the area room by room. In each room it fights for about a
    minute, pauses, then moves on. Loops until the session ends.
  * Kills made while autowalking give half XP, and the pace is slower
    than playing by hand, so it suits casual idle play.
  * Stops when HP drops under a third, when a boss or a monster 3 or
    more levels above the player is in the room, when another player
    attacks, when the player types a move or fight command, after about
    2 hours (then a 30 minute forced rest), or on logout.
  * Master Corin Vale (Travelers' Guild) or Gnosis tells the player why.
  * State lives on the character (db) and a persistent DefaultScript on
    the character ticks it, so a running autowalk survives a reload.
"""

import random
import time
from collections import deque
from collections.abc import Mapping

from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_script

TRAVELER_GUILD = "Travelers' Guild"
REQUIRED_GUILD_LEVEL = 10
TICK_SECONDS = 5
FIGHT_SECONDS = 60
DEFAULT_WAIT = 20
MIN_WAIT = 5
MAX_WAIT = 300
SESSION_SECONDS = 2 * 60 * 60
REST_SECONDS = 30 * 60
HP_STOP_FRACTION = 1.0 / 3.0
STRONGER_BY = 3
XP_MULT = 0.5
SCRIPT_KEY = "traveler_autowalk"
CLEARED_SHARE = 1.0

STOP_LINES = {
    "hp": (
        'Master Corin Vale tells you: "Your autowalk stopped. Your health dropped under a third. Sit down before you fall down."',
        'Master Corin Vale tells you: "Autowalk off. You are under a third health. Brave is good. Dead is paperwork."',
        'Gnosis tells you: "Autowalk stopped. Under a third health. Even idle heroes should stay alive."',
    ),
    "boss": (
        'Master Corin Vale tells you: "Your autowalk stopped. A boss is here, and bosses are not idle work."',
        'Gnosis tells you: "Autowalk stopped. That is a boss. Fight it yourself, or do not. Your funeral."',
    ),
    "strong": (
        'Master Corin Vale tells you: "Your autowalk stopped. Something here is far stronger than you."',
        'Gnosis tells you: "Autowalk stopped. That monster is much stronger than you. I would hate to lose a customer."',
    ),
    "player": (
        'Master Corin Vale tells you: "Your autowalk stopped. Another player attacked you. Deal with them yourself."',
        'Gnosis tells you: "Autowalk stopped. Another player hit you. I do not fight your grudges."',
    ),
    "time": (
        'Master Corin Vale tells you: "Two hours on the road. Your autowalk is done. Rest for 30 minutes."',
        'Gnosis tells you: "Autowalk ended after two hours. Forced rest, 30 minutes. Go drink some water."',
    ),
    "manual": (
        "You take the reins yourself. Autowalk stopped.",
    ),
    "logout": (
        "Autowalk stopped when you left.",
    ),
    "wimpy": (
        'Master Corin Vale tells you: "Your autowalk stopped. You fled the fight. Wise, probably."',
    ),
    "died": (
        'Gnosis tells you: "Your autowalk stopped. You died. It happens to the idle too."',
    ),
    "nopath": (
        'Master Corin Vale tells you: "Your autowalk stopped. I cannot find a road from here to there."',
    ),
    "stop": (
        "Autowalk stopped.",
    ),
}


def _wrap(text, width=38):
    import textwrap

    out = []
    for para in str(text).split("\n"):
        out.extend(textwrap.wrap(para, width=width) or [""])
    return "\n".join(out)


def _state(char):
    st = char.db.traveler_autowalk
    if not isinstance(st, Mapping):
        st = {}
    return dict(st)


def _save(char, st):
    char.db.traveler_autowalk = dict(st)


def is_active(char):
    try:
        return bool(_state(char).get("active"))
    except Exception:
        return False


def xp_multiplier(char):
    return XP_MULT if is_active(char) else 1.0


# ------------------------------------------------------------ cleared areas


def _rooms():
    from evennia.objects.models import ObjectDB

    return ObjectDB.objects.filter(db_typeclass_path__icontains="room")


_AREA_CACHE = {"t": 0, "areas": {}}


def area_rooms():
    now = time.time()
    if now - _AREA_CACHE["t"] > 300 or not _AREA_CACHE["areas"]:
        areas = {}
        for r in _rooms():
            aid = r.db.area_id
            if aid and aid != "gnosis_shrine":
                areas.setdefault(str(aid), []).append(r)
        _AREA_CACHE["areas"] = areas
        _AREA_CACHE["t"] = now
    return _AREA_CACHE["areas"]


def area_name(aid):
    try:
        from world import gnosis

        for a in gnosis.NEWBIE_AREAS:
            if a["id"] == aid:
                return a["name"]
    except Exception:
        pass
    return str(aid).replace("_", " ").title()


def resolve_area(query):
    q = (query or "").strip().lower().replace("'", "")
    if not q:
        return None
    areas = area_rooms()
    try:
        from world import gnosis

        hit = gnosis.resolve_area(q)
        if hit and hit["id"] in areas:
            return hit["id"]
    except Exception:
        pass
    norm = q.replace(" ", "_")
    if norm in areas:
        return norm
    for aid in areas:
        if aid.replace("_", " ") == q or area_name(aid).lower() == q:
            return aid
    for aid in sorted(areas):
        if aid.startswith(norm) or area_name(aid).lower().startswith(q):
            return aid
    for aid in sorted(areas):
        if norm in aid or q in area_name(aid).lower():
            return aid
    return None


def _hand(char):
    h = char.db.autowalk_hand_rooms
    if h is None:
        # Seed once from rooms visited before autowalk existed.
        h = list(char.db.visited_rooms or [])
        char.db.autowalk_hand_rooms = h
    return set(h or [])


def note_hand_visit(char, room=None):
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        return None
    room = room or char.location
    if room is None or is_active(char):
        return
    if getattr(char.db, "is_monster", False):
        return
    h = _hand(char)
    if room.id not in h:
        h.add(room.id)
        char.db.autowalk_hand_rooms = sorted(h)


def cleared_share(char, aid):
    rooms = area_rooms().get(aid) or []
    if not rooms:
        return 0.0
    hand = _hand(char)
    return sum(1 for r in rooms if r.id in hand) / float(len(rooms))


def is_cleared(char, aid):
    return cleared_share(char, aid) >= CLEARED_SHARE


def cleared_areas(char):
    return [aid for aid in sorted(area_rooms()) if is_cleared(char, aid)]


def traveler_level(char):
    try:
        from world import guild_menu as GM

        return int(GM.guild_level_of(char, TRAVELER_GUILD) or 0)
    except Exception:
        return 0


# ------------------------------------------------------------ pathfinding


def _passable(ex):
    d = ex.destination
    if d is None or d == ex.location:
        return False
    if "boundary" in str(ex.typeclass_path or "").lower():
        return False
    if getattr(d.db, "area_id", None):
        from world import newbie_rotation as nr
        if nr.blocked_entry(ex.location, d):
            return False
    return True


def find_path(start, goal_ids, limit=4000):
    """BFS. Returns list of exits from start to a room in goal_ids, [] if start is there, None if unreachable."""
    if start is None:
        return None
    if start.id in goal_ids:
        return []
    seen = {start.id}
    q = deque([(start, [])])
    n = 0
    while q and n < limit:
        room, path = q.popleft()
        n += 1
        for ex in room.exits:
            if getattr(ex.db, "hidden_shop", None):
                continue
            if not _passable(ex):
                continue
            d = ex.destination
            if d.id in seen:
                continue
            seen.add(d.id)
            np = path + [ex]
            if d.id in goal_ids:
                return np
            q.append((d, np))
    return None


def character_path(char, start, goal_ids):
    """Path search, reaching 10 percent more rooms while wielding a traveler's staff."""
    from world.guild_weapons import has_traveler_staff

    limit = 4400 if has_traveler_staff(char) else 4000
    return find_path(start, goal_ids, limit=limit)


def saved_route(char, goals, label=""):
    """Return exits of a matching saved dir route, else any saved route ending at a goal."""
    try:
        from commands.movement import find_exact_exit
        from world import saved_paths
    except Exception:
        return None
    best = None
    for name, text in sorted(saved_paths.paths_of(char).items()):
        steps = saved_paths.parse_path(text)
        if not steps:
            continue
        room = char.location
        path = []
        ok = True
        for direction, count in steps:
            for _ in range(count):
                ex = find_exact_exit(room, direction)
                if ex is None or not _passable(ex):
                    ok = False
                    break
                path.append(ex)
                room = ex.destination
            if not ok:
                break
        if ok and path and room.id in goals:
            if name == label:
                return path
            if best is None or len(path) < len(best):
                best = path
    return best


def _shrine():
    try:
        from world import gnosis

        return gnosis.get_shrine()
    except Exception:
        from evennia.objects.models import ObjectDB

        return ObjectDB.objects.filter(db_key="Gnosis's Shrine").first()


def _is_gnosis_area(aid):
    try:
        from world import gnosis

        return any(a["id"] == aid for a in gnosis.NEWBIE_AREAS)
    except Exception:
        return False


def _entry_room(aid):
    rooms = area_rooms().get(aid) or []
    for r in rooms:
        if getattr(r.db, "has_gnosis_return_portal", False):
            return r
    return rooms[0] if rooms else None


# ------------------------------------------------------------ scripts


class TravelerAutowalkScript(DefaultScript):
    def at_script_creation(self):
        self.key = SCRIPT_KEY
        self.desc = "Travelers' Guild AFK autowalk ticker."
        self.interval = TICK_SECONDS
        self.persistent = True
        self.start_delay = True

    def at_repeat(self, **kwargs):
        char = self.obj
        if char is None or not is_active(char):
            self.stop()
            return
        try:
            tick(char)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()


def _ensure_script(char):
    for s in char.scripts.all():
        if s.key == SCRIPT_KEY:
            if not s.is_active:
                s.start()
            return s
    return create_script(TravelerAutowalkScript, obj=char, key=SCRIPT_KEY, persistent=True,
                         interval=TICK_SECONDS, start_delay=True, autostart=True)


def _drop_script(char):
    for s in list(char.scripts.all()):
        if s.key == SCRIPT_KEY:
            s.delete()


# ------------------------------------------------------------ messages


def _say(char, reason):
    from world import gnosis_voice

    options = tuple(STOP_LINES.get(reason, STOP_LINES["stop"]))
    if not gnosis_voice.in_realm(char):
        filtered = tuple(x for x in options if not x.startswith("Gnosis"))
        options = filtered or ("Your autowalk stopped.",)
    line = random.choice(options)
    if line.startswith("Gnosis"):
        gnosis_voice.deliver(char, line, important=True, kind="autowalk")
        return
    char.msg(_wrap(line))


def _fmt_time(seconds):
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m = rem // 60
    if h:
        return "%dh %02dm" % (h, m)
    return "%dm %02ds" % (m, seconds % 60)


# ------------------------------------------------------------ control


def stop(char, reason="stop", tell=True):
    st = _state(char)
    was = st.get("active")
    st["active"] = False
    st["phase"] = None
    if reason == "time":
        st["rest_until"] = time.time() + REST_SECONDS
    _save(char, st)
    try:
        from world import combat

        if was and combat._fighting(char):
            combat.stop_combat(char)
    except Exception:
        pass
    _drop_script(char)
    if tell and was:
        _say(char, reason)


def start(char, query, wait=None):
    now = time.time()
    st = _state(char)
    if st.get("active"):
        char.msg(_wrap("Autowalk is already running. Type autowalk status or autowalk stop."))
        return False
    lvl = traveler_level(char)
    if lvl < REQUIRED_GUILD_LEVEL:
        if lvl <= 0:
            char.msg(_wrap("Autowalk is a Travelers' Guild trick. Master Corin Vale teaches it to Travelers of guild level 10."))
        else:
            char.msg(_wrap("Master Corin Vale says: \"Autowalk comes at Travelers' guild level 10. You are level %d. Keep walking.\"" % lvl))
        return False
    rest_until = float(st.get("rest_until") or 0)
    if rest_until > now:
        char.msg(_wrap("Master Corin Vale says: \"You are resting. Autowalk opens again in %s.\"" % _fmt_time(rest_until - now)))
        return False
    from world import gnosis, newbie_rotation as nr
    aid = resolve_area(query)
    if nr.active():
        raw = gnosis._clean_area_query(query)
        if raw.isdigit():
            hit = gnosis.resolve_player_area(query)
            aid = hit["id"] if hit else None
    if aid is None:
        char.msg(_wrap("No area called '%s'. Type autowalk areas to see where you may idle." % query))
        return False
    if not nr.is_open(aid):
        char.msg(nr.CLOSED_MESSAGE)
        return False
    if not is_cleared(char, aid):
        pct = int(cleared_share(char, aid) * 100)
        char.msg(_wrap("You have not cleared %s by hand yet (%d%% of its rooms walked). Walk it yourself once first." % (area_name(aid), pct)))
        return False
    if wait is not None:
        st["wait"] = wait
    st.update({
        "active": True,
        "area": aid,
        "started": now,
        "phase": "travel",
        "visited": [],
        "room_since": None,
        "wait_until": None,
        "kills": 0,
        "saved_route": [],
        "xp": 0,
        "wait": int(st.get("wait") or DEFAULT_WAIT),
    })
    _save(char, st)
    _ensure_script(char)
    char.msg(_wrap("Autowalk to %s begins. About a minute of fighting per room, then a %d second pause. Half XP. Type autowalk stop to take over." % (area_name(aid), st["wait"])))
    return True


def set_wait(char, seconds):
    st = _state(char)
    st["wait"] = int(seconds)
    _save(char, st)


def get_wait(char):
    return int(_state(char).get("wait") or DEFAULT_WAIT)


def status(char):
    st = _state(char)
    now = time.time()
    lines = []
    lvl = traveler_level(char)
    if not st.get("active"):
        lines.append("Autowalk: not running.")
        if lvl < REQUIRED_GUILD_LEVEL:
            lines.append("Needs Travelers' guild level 10 (you: %d)." % lvl)
        rest_until = float(st.get("rest_until") or 0)
        if rest_until > now:
            lines.append("Resting: %s left." % _fmt_time(rest_until - now))
        if st.get("last_reason"):
            lines.append("Last stop: %s." % st.get("last_reason"))
        lines.append("Pause between rooms: %d s." % get_wait(char))
        lines.append("Start: autowalk <area>")
        return "\n".join(lines)
    left = SESSION_SECONDS - (now - float(st.get("started") or now))
    lines.append("Autowalk: %s" % area_name(st.get("area")))
    lines.append("Phase: %s" % (st.get("phase") or "?"))
    lines.append("Time left: %s" % _fmt_time(left))
    lines.append("Kills: %d, XP: %d (half rate)" % (int(st.get("kills") or 0), int(st.get("xp") or 0)))
    lines.append("Pause between rooms: %d s" % int(st.get("wait") or DEFAULT_WAIT))
    lines.append("Stop: autowalk stop")
    return "\n".join(lines)


def note_kill(char, xp):
    st = _state(char)
    if not st.get("active"):
        return
    st["kills"] = int(st.get("kills") or 0) + 1
    st["xp"] = int(st.get("xp") or 0) + int(xp)
    _save(char, st)


def note_player_attack(victim, attacker):
    """Call when a player attacks another player."""
    if victim is None or attacker is None or victim == attacker:
        return
    if is_active(victim):
        stop(victim, "player")


# ------------------------------------------------------------ danger checks


def _hp_fraction(char):
    try:
        hp = int(char.db.hp or 0)
        mx = int(char.db.max_hp or 0)
    except Exception:
        return 1.0
    if mx <= 0:
        return 1.0
    return hp / float(mx)


def _is_boss(mob):
    db = mob.db
    if getattr(db, "is_boss", False) or getattr(db, "boss", False) or getattr(db, "is_world_boss", False) \
            or getattr(db, "sovereign_boss", False):
        return True
    name = ("%s %s" % (mob.key or "", getattr(db, "short_name", "") or "")).lower()
    return "boss" in name.split() or name.startswith("boss")


def danger_in_room(char):
    from world import combat

    room = char.location
    if room is None:
        return None
    plvl = int(char.db.level or 1)
    for o in room.contents:
        if o is char or not combat.is_attackable_mob(o):
            continue
        if int(o.db.hp or 0) <= 0:
            continue
        if _is_boss(o):
            return "boss"
        if int(o.db.level or 1) >= plvl + STRONGER_BY:
            return "strong"
    return None


def player_attacker(char):
    room = char.location
    if room is None:
        return None
    for o in room.contents:
        if o is char or not getattr(o, "has_account", False):
            continue
        if getattr(o.ndb, "combat_target", None) == char:
            return o
        if char in (getattr(o.ndb, "engaged_mobs", None) or []):
            return o
    return None


def _room_monsters(char):
    from world import combat

    room = char.location
    if room is None:
        return []
    mobs = [o for o in room.contents if o is not char and combat.is_attackable_mob(o) and int(o.db.hp or 0) > 0]
    mobs.sort(key=combat.monster_rank_order)
    return mobs


# ------------------------------------------------------------ movement


def _step(char, ex):
    from world import travel_eligibility as _travel
    if not _travel.travel_allowed(char, voluntary=True, notify=True):
        return False
    before = char.location
    char.ndb.autowalk_moving = True
    try:
        ex.at_traverse(char, ex.destination)
    finally:
        char.ndb.autowalk_moving = False
    return char.location != before


def _travel_tick(char, st):
    aid = st["area"]
    loc = char.location
    if loc is not None and str(loc.db.area_id or "") == aid:
        st["phase"] = "fight"
        st["room_since"] = time.time()
        st["visited"] = [loc.id]
        st["room_id"] = loc.id
        _save(char, st)
        char.msg(_wrap("Autowalk: you arrive in %s." % area_name(aid)))
        _fight_tick(char, st)
        return
    shrine = _shrine()
    if shrine is not None and loc == shrine and _is_gnosis_area(aid):
        from world import gnosis

        entry = _entry_room(aid)
        char.ndb.autowalk_moving = True
        try:
            gnosis.teleport_to_area(char, aid)
        finally:
            char.ndb.autowalk_moving = False
        if entry is not None and char.location == entry or str(getattr(char.location.db, "area_id", "")) == aid:
            st["phase"] = "fight"
            st["room_since"] = time.time()
            st["visited"] = [char.location.id]
            st["room_id"] = char.location.id
            _save(char, st)
        return
    from evennia.objects.models import ObjectDB

    targets = {r.id for r in area_rooms().get(aid) or []}
    saved = [ObjectDB.objects.filter(id=i).first() for i in (st.get("saved_route") or [])]
    path = saved if saved and all(saved) and saved[0].location == loc else None
    if path is None:
        path = saved_route(char, targets, label=aid.replace("_", "")[:16])
    if path is None and shrine is not None and _is_gnosis_area(aid):
        if character_path(char, loc, targets) is None:
            path = saved_route(char, {shrine.id}, label="gnosis")
    is_saved = bool(path)
    if path is None:
        path = character_path(char, loc, targets)
    if path is None and shrine is not None and _is_gnosis_area(aid):
        path = character_path(char, loc, {shrine.id})
    if path is None:
        stop(char, "nopath")
        return
    if not path:
        return
    taken = 0
    # walk up to 3 steps per tick on the way there
    for ex in path[:3]:
        if ex.location != char.location:
            break
        if not _step(char, ex):
            break
        taken += 1
        if str(getattr(char.location.db, "area_id", "")) == aid:
            break
    st = _state(char)
    if st.get("active"):
        rest = [e.id for e in path[taken:]] if is_saved else []
        if rest or st.get("saved_route"):
            st["saved_route"] = rest
            _save(char, st)


def _next_room_path(char, st):
    aid = st["area"]
    ids = {r.id for r in area_rooms().get(aid) or []}
    visited = set(st.get("visited") or [])
    todo = ids - visited
    if not todo:
        st["visited"] = [char.location.id]
        todo = ids - {char.location.id}
        if not todo:
            return None
    # BFS restricted to the area
    start = char.location
    seen = {start.id}
    q = deque([(start, [])])
    while q:
        room, path = q.popleft()
        for ex in room.exits:
            if not _passable(ex):
                continue
            d = ex.destination
            if d.id in seen or d.id not in ids:
                continue
            seen.add(d.id)
            np = path + [ex]
            if d.id in todo:
                return np
            q.append((d, np))
    return None


def _fight_tick(char, st):
    from world import combat

    now = time.time()
    danger = danger_in_room(char)
    if danger:
        stop(char, danger)
        return
    since = float(st.get("room_since") or now)
    fighting = combat._fighting(char)
    if now - since < FIGHT_SECONDS or fighting:
        if not fighting:
            mobs = _room_monsters(char)
            if mobs:
                combat.start_combat(char, mobs[0])
        _save(char, st)
        return
    st["phase"] = "wait"
    st["wait_until"] = now + int(st.get("wait") or DEFAULT_WAIT)
    _save(char, st)
    if int(st.get("wait") or DEFAULT_WAIT) > 0:
        char.msg(_wrap("Autowalk: resting %d seconds before moving on." % int(st.get("wait") or DEFAULT_WAIT)))


def _wait_tick(char, st):
    now = time.time()
    if now < float(st.get("wait_until") or 0):
        if not _room_monsters(char):
            return
        # something respawned or wandered in: check danger, otherwise fight it
        danger = danger_in_room(char)
        if danger:
            stop(char, danger)
        return
    path = _next_room_path(char, st)
    if not path:
        st["phase"] = "fight"
        st["room_since"] = now
        _save(char, st)
        return
    ex = path[0]
    if _step(char, ex):
        visited = list(st.get("visited") or [])
        if char.location.id not in visited:
            visited.append(char.location.id)
        st["visited"] = visited
        char.msg(_wrap("Autowalk: on to %s." % char.location.key))
    st["phase"] = "fight"
    st["room_since"] = time.time()
    st["room_id"] = char.location.id if char.location else None
    _save(char, st)
    danger = danger_in_room(char)
    if danger:
        stop(char, danger)
        return
    _fight_tick(char, _state(char))


def tick(char):
    st = _state(char)
    if not st.get("active"):
        return
    from world import newbie_rotation as nr
    if not nr.is_open(st.get("area")):
        stop(char, "closed", tell=False)
        char.msg("Autowalk stopped because that hunting ground is now closed.")
        return
    now = time.time()
    if not char.sessions.count():
        st["last_reason"] = "logout"
        _save(char, st)
        stop(char, "logout", tell=False)
        return
    if int(char.db.hp or 0) <= 0:
        stop(char, "died")
        return
    if now - float(st.get("started") or now) >= SESSION_SECONDS:
        stop(char, "time")
        return
    if player_attacker(char):
        stop(char, "player")
        return
    if _hp_fraction(char) < HP_STOP_FRACTION:
        stop(char, "hp")
        return
    phase = st.get("phase") or "travel"
    here = char.location.id if char.location else None
    if phase in ("fight", "wait") and st.get("room_id") and here != st.get("room_id"):
        # moved without the autowalk (wimpy flee, a shove, a portal)
        stop(char, "wimpy")
        return
    if phase == "travel":
        _travel_tick(char, st)
    elif phase == "fight":
        danger = danger_in_room(char)
        if danger:
            stop(char, danger)
            return
        _fight_tick(char, st)
    elif phase == "wait":
        _wait_tick(char, st)


MANUAL_STOP_COMMANDS = None


def note_manual_command(char, raw):
    """Stop the autowalk when the player moves, fights or travels by hand."""
    if not is_active(char) or getattr(char.ndb, "autowalk_moving", False):
        return
    text = (raw or "").strip()
    if not text:
        return
    low = text.lower()
    first = low.split()[0]
    if first in ("autowalk", "aw"):
        return
    from commands.movement import SHORT_TO_DIRECTION

    move = first in SHORT_TO_DIRECTION or low in SHORT_TO_DIRECTION
    fight = first in ("kill", "k", "ka", "attack", "flee", "cast", "backstab", "bash")
    travel = first in ("warp", "portal", "teleport", "return", "recall", "spw", "speedwalk", "autopilot", "pp") \
        or (first == "go" and not low.startswith("go with"))
    saved = False
    try:
        from world.saved_paths import paths_of

        saved = low in paths_of(char)
    except Exception:
        pass
    if move or fight or travel or saved:
        st = _state(char)
        st["last_reason"] = "manual"
        _save(char, st)
        stop(char, "manual")


def note_player_input(char, raw):
    """Handle commands a player types: manual control, or an attack on an idle player."""
    note_manual_command(char, raw)
    parts = (raw or "").strip().lower().split(None, 1)
    if len(parts) < 2 or parts[0] not in ("kill", "k", "attack", "murder", "pk", "hit", "backstab", "cast", "bash"):
        return
    room = char.location
    if room is None:
        return
    target = parts[1].strip()
    for other in room.contents:
        if other is char or not getattr(other, "has_account", False) or not is_active(other):
            continue
        name = (other.key or "").lower()
        if not name:
            continue
        if target == name or (parts[0] == "cast" and (target.endswith(" " + name))):
            note_player_attack(other, char)
