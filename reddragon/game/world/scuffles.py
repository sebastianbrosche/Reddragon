"""Occasional nonlethal animal scuffles, hosted by the existing monster maintenance tick."""

import math
import random
import re
import time

from evennia.contrib.game_systems.cooldowns import CooldownHandler
from evennia.objects.models import ObjectDB

TRACK_TAG = "holm_scuffle"
CHANCE = 0.03
ROOM_COOLDOWN = 240
RETURN_SECONDS = 300
REGEN_SECONDS = 60
STEP_SECONDS = 5

_active = {}

WORDS = {
    "cat": ("cat", "kitten"),
    "dog": ("dog", "mongrel", "hound", "cur", "puppy"),
    "rat": ("rat",),
    "mouse": ("mouse", "mice"),
    "gull": ("gull", "seagull"),
    "slime": ("slime", "ooze"),
    "crab": ("crab",),
    "pigeon": ("pigeon",),
    "fox": ("fox",),
    "wolf": ("wolf", "jackal"),
    "ferret": ("ferret", "weasel", "mink"),
    "spider": ("spider",),
}
WORD_TO_KIND = {w: k for k, words in WORDS.items() for w in words}

# Extends the city food chain in world/ecosystem.py: rats, cats, then dogs.
# The first animal is usually the stronger one.
RIVALS = (
    ("cat", "rat"), ("cat", "mouse"), ("cat", "pigeon"),
    ("dog", "cat"), ("dog", "rat"),
    ("gull", "rat"), ("gull", "mouse"), ("gull", "crab"), ("gull", "pigeon"),
    ("slime", "rat"), ("slime", "mouse"), ("slime", "crab"),
    ("fox", "rat"), ("fox", "mouse"), ("fox", "pigeon"),
    ("ferret", "rat"), ("ferret", "mouse"),
    ("spider", "rat"), ("wolf", "dog"),
)
_RIVAL_LOOKUP = {frozenset(p): p for p in RIVALS}

# Short room labels for the same bands used by combat._combat_condition.
CONDITION_WORDS = {
    "in excellent shape": "",
    "in good shape": "scratched",
    "suffering from minor cuts": "cut",
    "suffering from minor cuts and bruises": "cut",
    "somewhat hurt": "wounded",
    "not in good shape": "hurt",
    "in bad shape": "badly hurt",
    "in very bad shape": "gravely hurt",
    "in awful shape": "near death",
}

ATTACKS = {
    "cat": ("swipes at", "lunges at"),
    "dog": ("snaps at", "lunges at"),
    "rat": ("nips", "snaps at"),
    "mouse": ("nips", "charges"),
    "gull": ("pecks at", "swoops at"),
    "slime": ("slaps at", "splashes"),
    "crab": ("pinches", "snaps at"),
    "pigeon": ("pecks at", "flaps at"),
    "fox": ("snaps at", "lunges at"),
    "wolf": ("snaps at", "lunges at"),
    "ferret": ("nips", "lunges at"),
    "spider": ("snaps at", "lunges at"),
}
OPENERS = {
    "cat": "hisses at", "dog": "barks at", "rat": "bares its teeth at",
    "mouse": "squeaks at", "gull": "squawks at", "slime": "oozes toward",
    "crab": "clacks at", "pigeon": "flaps at", "fox": "growls at",
    "wolf": "growls at", "ferret": "hisses at", "spider": "rears up at",
}
FLEES = {
    "cat": ("hisses", "bolts"), "dog": ("yelps", "bolts"),
    "rat": ("squeals", "bolts"), "mouse": ("squeaks", "scurries"),
    "gull": ("squawks", "flaps away"), "slime": ("wobbles", "oozes away"),
    "crab": ("clacks", "scuttles"), "pigeon": ("coos", "flutters away"),
    "fox": ("yips", "bolts"), "wolf": ("whines", "bolts"),
    "ferret": ("squeaks", "darts"), "spider": ("recoils", "scuttles"),
}
MARKS = {
    "cat": "claw marks", "dog": "bite marks", "rat": "bite marks",
    "mouse": "tiny bite marks", "gull": "peck marks", "slime": "acid burns",
    "crab": "pinch marks", "pigeon": "peck marks", "fox": "bite marks",
    "wolf": "bite marks", "ferret": "bite marks", "spider": "fang marks",
}


def _alive(mon):
    return bool(mon is not None and mon.pk and mon.location is not None
                and getattr(mon.db, "is_monster", False) and int(mon.db.hp or 0) > 0)


def kind(mon):
    if mon is None or not getattr(mon.db, "is_monster", False):
        return None
    eco = getattr(mon.db, "eco_species", None)
    if eco in WORDS:
        return eco
    for raw in (getattr(mon.db, "short_name", None), mon.key):
        words = re.findall(r"[a-z]+", str(raw or "").lower())
        if words and words[-1] in WORD_TO_KIND:
            return WORD_TO_KIND[words[-1]]
    return None


def _name(mon):
    k = kind(mon)
    if k:
        return "the " + k
    from world import combat_prose
    return "the " + combat_prose.short_combat_name(mon)


def _cap(text):
    return text[:1].upper() + text[1:]


def _say(room, text):
    if room is None:
        return
    from world.formatting import wrap_plain
    clean = str(text).replace("|", "")
    room.msg_contents("\n".join(wrap_plain(clean, width=38)))


def _pronoun(mon):
    try:
        p = mon.pronoun()
    except Exception:
        p = "It"
    pos = {"He": "his", "She": "her"}.get(p, "its")
    return p, pos


def _wounded(mon):
    try:
        hp = int(mon.db.hp or 0)
        mx = int(mon.db.max_hp or 0)
        return 0 < hp < mx
    except Exception:
        return False


def condition_word(mon):
    if not _wounded(mon):
        return ""
    from world import combat
    condition, _ = combat._combat_condition(mon)
    return CONDITION_WORDS.get(condition, "wounded")


def injury_line(mon):
    if not _wounded(mon):
        return ""
    p, _ = _pronoun(mon)
    wound = getattr(mon.db, "wound", None)
    if hasattr(wound, "get"):
        source = str(wound.get("source") or "").replace("|", "")
        origin = wound.get("kind")
        if origin == "scuffle" and source:
            mark = MARKS.get(wound.get("species"), "bruises")
            result = "lost scuffle with" if wound.get("lost") else "recent scuffle with"
            return "%s has %s from a %s %s." % (p, mark, result, source)
        if origin == "player" and source:
            mark = {
                "slash": "a fresh cut", "pierce": "a fresh puncture",
                "blunt": "fresh bruises", "unarmed": "fresh bruises",
                "fire": "a fresh burn",
            }.get(wound.get("damage_type"), "a fresh wound")
            return "%s has %s from a fight with %s." % (p, mark, source)
        if origin == "swarm" and source:
            return "%s has a fresh wound from a stray blow by %s." % (p, source)
    last = getattr(mon.db, "last_damage_type", None)
    marks = {
        "slash": "a fresh cut", "pierce": "a fresh puncture",
        "blunt": "fresh bruises", "unarmed": "fresh bruises", "fire": "a fresh burn",
    }
    if last in marks:
        return "%s is carrying %s and looking rather put out about it." % (p, marks[last])
    return "%s is recovering from a recent injury and pretending otherwise." % p


def _track(mon):
    if not mon.tags.has(TRACK_TAG, category=TRACK_TAG):
        mon.tags.add(TRACK_TAG, category=TRACK_TAG)


def record_player_wound(char, mon, damage_type=None):
    if not _alive(mon):
        return
    data = {"kind": "player", "source": str(char.key), "damage_type": damage_type}
    old = mon.db.wound
    if not hasattr(old, "items") or dict(old) != data:
        mon.db.wound = data
    if mon.tags.has(TRACK_TAG, category=TRACK_TAG):
        mon.db.scuffle_regen_at = time.time()


def remember(a, b):
    for x, y in ((a, b), (b, a)):
        rivals = list(x.db.scuffle_rivals or [])
        if y.id not in rivals:
            rivals.append(y.id)
            x.db.scuffle_rivals = rivals


def fought(a, b):
    return (b.id in list(a.db.scuffle_rivals or [])) or (a.id in list(b.db.scuffle_rivals or []))


def _busy(mon):
    from world import monsters
    if monsters.is_in_combat_with_anyone(mon):
        return True
    for obj in mon.location.contents:
        if mon in list(getattr(obj.ndb, "engaged_mobs", None) or []):
            return True
    return False


def _pet(mon):
    return bool(mon.db.following_char_id or mon.db.loyal_to or mon.db.is_pet
                or mon.db.owner_id or mon.db.summoned)


def _final_hp(mon, threshold):
    mx = int(mon.db.max_hp or 0)
    lo = max(1, int(math.ceil(mx * 0.40 - 1e-9)))
    hi = int(math.floor(mx * 0.80 + 1e-9))
    if lo > hi:
        return None
    return max(lo, min(hi, int(round(mx * threshold))))


def _eligible(mon):
    if not _alive(mon):
        return False
    db = mon.db
    if (db.city_guard or db.is_boss or db.is_sovereign_boss or db.undercroft_boss
            or db.stomp_only or db.is_peaceful or _pet(mon) or db.scuffle_return
            or db.scuffle_pending):
        return False
    mx = int(db.max_hp or 0)
    hp = int(db.hp or 0)
    if mx < 5 or hp < mx * 0.85:
        return False
    return kind(mon) is not None and not _busy(mon)


def _travel_ok(p):
    from world import travel_eligibility

    return travel_eligibility.can_move_player(p)


def _players():
    from evennia.server.sessionhandler import SESSION_HANDLER
    rooms = {}
    for session in SESSION_HANDLER.get_sessions():
        p = session.get_puppet()
        if p is not None and p.location is not None and not p.db.is_monster and _travel_ok(p):
            rooms.setdefault(p.location.id, (p.location, []))[1].append(p)
    return rooms


def _safe(room):
    from world import monsters
    if monsters.is_safe_room(room):
        return True
    return any(getattr(room.db, f, False) for f in
               ("safe", "is_safe", "is_peaceful", "peaceful", "no_combat"))


def escape_exits(mon):
    from world import monsters
    from typeclasses.exits import BoundaryExit

    room = mon.location
    if room is None:
        return []
    out = []
    for ex in room.exits:
        dest = ex.destination
        if dest is None or dest == room or dest.location is not None:
            continue
        if isinstance(ex, BoundaryExit):
            continue
        if any(getattr(ex.db, f, False) for f in ("closed", "locked", "hidden")):
            continue
        if _safe(dest):
            continue
        if bool(dest.db.is_underwater) != bool(room.db.is_underwater):
            continue
        if not any(back.destination == room for back in dest.exits):
            continue
        if monsters.is_street_room(room) and not monsters.is_street_room(dest):
            continue
        if mon.db.cloud_road_fresh and "longship row" not in (dest.key or "").lower():
            continue
        area = mon.db.newbie_area_id
        if area and dest.db.newbie_area_id and dest.db.newbie_area_id != area:
            continue
        try:
            if not ex.access(mon, "traverse"):
                continue
        except Exception:
            continue
        out.append(ex)
    return out


def _cooldown(room, create=False):
    if not create and not room.attributes.has("scuffle_cooldowns"):
        return None
    return CooldownHandler(room, db_attribute="scuffle_cooldowns")


def _door(ex):
    k = str(ex.key or "").lower().strip()
    if k in ("north", "south", "east", "west", "northeast", "northwest",
             "southeast", "southwest", "up", "down", "in", "out"):
        return k
    return "away"


def _home(mon, origin):
    for attr in ("home_room", "undercroft_home"):
        h = getattr(mon.db, attr, None)
        if isinstance(h, ObjectDB) or (h is not None and hasattr(h, "pk")):
            if h.pk:
                return h
    eco_id = mon.db.monster_id
    if mon.db.eco_species in ("cat", "dog"):
        from world import ecosystem
        for spec in ecosystem.STRAY_CAT_SPECS + ecosystem.STREET_DOG_SPECS:
            if spec["eco_id"] == eco_id:
                for r in ObjectDB.objects.filter(db_tags__db_category="illium_id",
                                                 db_tags__db_key=spec["room_id"]):
                    return r
    key = mon.db.home_room_key
    if key:
        from world import monsters
        r = monsters._illium_rooms().get(key)
        if r is not None:
            return r
    return origin


def start(room, now=None, rng=None, force=False):
    """Try to start one scuffle in a room that a connected player is watching."""
    from world import combat

    rng = rng or random
    now = time.time() if now is None else float(now)
    if room is None or room.id in _active or _safe(room):
        return False
    watched = _players().get(room.id)
    if not watched:
        return False
    cd = _cooldown(room)
    if cd is not None and not cd.ready("scuffle"):
        return False
    if any(combat.in_combat(p) for p in watched[1]):
        return False
    mobs = [o for o in room.contents if o.db.is_monster and _eligible(o)]
    if len(mobs) < 2:
        return False
    pairs = []
    for i, a in enumerate(mobs):
        for b in mobs[i + 1:]:
            pair = _RIVAL_LOOKUP.get(frozenset((kind(a), kind(b))))
            if pair and not fought(a, b):
                first, second = (a, b) if kind(a) == pair[0] else (b, a)
                pairs.append((first, second))
    if not pairs:
        return False
    if not force and rng.random() >= CHANCE:
        return False
    rng.shuffle(pairs)
    for strong, weak in pairs:
        if rng.random() < 0.2:
            winner, loser = weak, strong
        else:
            winner, loser = strong, weak
        if not escape_exits(loser):
            winner, loser = loser, winner
        if not escape_exits(loser):
            continue
        threshold = rng.uniform(0.40, 0.80)
        final = _final_hp(loser, threshold)
        if final is None:
            continue
        hp = int(loser.db.hp)
        if final >= hp:
            continue
        first = hp - max(1, (hp - final) // 2)
        if first <= final:
            first = hp
        wmx = int(winner.db.max_hp)
        winner_final = min(int(winner.db.hp), max(1, int(math.ceil(wmx * 0.85))))
        remember(winner, loser)
        _cooldown(room, create=True).add("scuffle", ROOM_COOLDOWN)
        state = {
            "room": room, "winner": winner, "loser": loser,
            "first": first, "final": final, "winner_final": winner_final,
            "stage": 1, "next": now + STEP_SECONDS,
        }
        _active[room.id] = state
        for a, b in ((winner, loser), (loser, winner)):
            _track(a)
            a.db.scuffle_pending = True
            a.db.scuffle_regen_at = now
        sk = kind(strong)
        _say(room, "%s %s %s." % (_cap(_name(strong)), OPENERS[sk], _name(weak)))
        return True
    return False


def _release(state):
    room = state["room"]
    if _active.get(room.id) is state:
        _active.pop(room.id, None)
    for mon in (state["winner"], state["loser"]):
        if mon is not None and mon.pk:
            mon.db.scuffle_pending = False


def _flee(loser, origin, now, rng=None):
    rng = rng or random
    exits = escape_exits(loser)
    if not exits:
        _say(origin, "%s backs off, and the scuffle ends." % _cap(_name(loser)))
        return False
    ex = rng.choice(exits)
    dest = ex.destination
    home = _home(loser, origin)
    loser.db.scuffle_return = {"home": home.id, "due": now + RETURN_SECONDS}
    _track(loser)
    ratio = float(loser.db.hp) / float(loser.db.max_hp)
    before_max = int(loser.db.max_hp)
    loser.move_to(dest, quiet=True)
    if loser.location != dest:
        loser.db.scuffle_return = None
        _say(origin, "%s backs off, and the scuffle ends." % _cap(_name(loser)))
        return False
    if int(loser.db.max_hp) != before_max:
        loser.db.hp = _final_hp(loser, ratio) or max(1, int(loser.db.hp))
    cry, move = FLEES.get(kind(loser), ("cries out", "bolts"))
    _say(origin, "%s %s and %s %s." % (_cap(_name(loser)), cry, move, _door(ex)))
    _say(dest, "%s arrives, looking worse for wear." % _cap(_name(loser)))
    loser.ndb.entered_room_at = now
    return True


def advance(state, now=None, rng=None):
    rng = rng or random
    now = time.time() if now is None else float(now)
    room, winner, loser = state["room"], state["winner"], state["loser"]
    if (not _alive(winner) or not _alive(loser) or winner.location != room
            or loser.location != room or _busy(winner) or _busy(loser)):
        if room is not None and room.pk:
            _say(room, "The animals break off their scuffle.")
        _release(state)
        return
    stage = state["stage"]
    state["next"] = now + STEP_SECONDS
    if stage == 1:
        loser.db.hp = min(int(loser.db.hp), int(state["first"]))
        winner.db.hp = min(int(winner.db.hp), int(state["winner_final"]))
        _record_scuffle(loser, winner, True)
        _record_scuffle(winner, loser, False)
        verb = ATTACKS[kind(winner)][0]
        _say(room, "%s %s %s." % (_cap(_name(winner)), verb, _name(loser)))
        state["stage"] = 2
        return
    if stage == 2:
        _say(room, "%s fights back against %s." % (_cap(_name(loser)), _name(winner)))
        loser.db.hp = min(int(loser.db.hp), int(state["final"]))
        state["stage"] = 3
        return
    try:
        _flee(loser, room, now, rng=rng)
    finally:
        _release(state)


def _record_scuffle(target, attacker, lost):
    target.db.wound = {
        "kind": "scuffle", "source": _name(attacker),
        "species": kind(attacker), "lost": bool(lost),
    }


def swarm_friendly_fire(attacker, victim, dmg):
    """Accidental swarm damage stops before killing the other monster."""
    hp = int(victim.db.hp or 0)
    if hp <= 0:
        return 0
    mx = int(victim.db.max_hp or hp)
    new = hp - max(1, int(dmg))
    threshold = _final_hp(victim, random.uniform(0.40, 0.80))
    floor = threshold if threshold is not None else 1
    # If already below the escape threshold, do not reduce it further.
    new = max(new, min(hp, floor))
    new = max(1, new)
    victim.db.hp = new
    if new < hp:
        victim.db.wound = {"kind": "swarm", "source": _name(attacker)}
        _track(victim)
        victim.db.scuffle_regen_at = time.time()
    return hp - new


def _recover_after_reload(mon, now):
    """Finish nothing violent after a reload; drop only the interrupted scuffle."""
    if not mon.db.scuffle_pending:
        return False
    for state in _active.values():
        if mon == state["winner"] or mon == state["loser"]:
            return True
    mon.db.scuffle_pending = False
    return False


def _maintenance(mon, now):
    if _recover_after_reload(mon, now):
        return
    if not _alive(mon):
        return
    busy = _busy(mon)
    ret = mon.db.scuffle_return
    if ret and _pet(mon):
        mon.db.scuffle_return = None
        ret = None
    if ret and now >= float(ret.get("due", 0)) and not busy:
        home = ObjectDB.objects.filter(id=ret.get("home")).first()
        if home is None:
            mon.db.scuffle_return = None
        elif mon.location == home:
            mon.db.scuffle_return = None
        else:
            old = mon.location
            mon.move_to(home, quiet=True)
            if mon.location == home:
                mon.db.scuffle_return = None
                mon.ndb.entered_room_at = now
                from world import monsters
                mon.ndb.next_wander_at = now + random.uniform(
                    monsters.WANDER_MIN_SECONDS, monsters.WANDER_MAX_SECONDS)
                _say(old, "%s slips away." % _cap(_name(mon)))
                if old != home:
                    _say(home, "%s drifts back." % _cap(_name(mon)))
        ret = mon.db.scuffle_return

    hp = int(mon.db.hp or 0)
    mx = int(mon.db.max_hp or 0)
    if not busy and 0 < hp < mx:
        last = float(mon.db.scuffle_regen_at or 0)
        if not last:
            mon.db.scuffle_regen_at = now
        elif now - last >= REGEN_SECONDS:
            mon.db.hp = min(mx, hp + max(1, int(math.ceil(mx * 0.05))))
            mon.db.scuffle_regen_at = now
            hp = int(mon.db.hp)
    if hp >= mx:
        if mon.db.wound:
            mon.db.wound = None
        if not ret:
            mon.tags.remove(TRACK_TAG, category=TRACK_TAG)
            mon.attributes.remove("scuffle_regen_at")
            mon.attributes.remove("scuffle_pending")


def tick(now=None, rng=None):
    """Advance active scuffles, returns and healing, then maybe start new ones."""
    from evennia.utils import logger

    now = time.time() if now is None else float(now)
    for state in list(_active.values()):
        try:
            if now >= state["next"]:
                advance(state, now=now, rng=rng)
        except Exception:
            logger.log_trace()
            _release(state)

    for mon in list(ObjectDB.objects.filter(db_tags__db_key=TRACK_TAG,
                                            db_tags__db_category=TRACK_TAG)):
        try:
            _maintenance(mon, now)
        except Exception:
            logger.log_trace()

    started = 0
    for room, _ in list(_players().values()):
        try:
            if start(room, now=now, rng=rng):
                started += 1
        except Exception:
            logger.log_trace()
    return started
