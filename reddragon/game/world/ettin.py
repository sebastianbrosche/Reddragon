"""Ettin, the two-headed giant of Frostmere (Sebastian, 1 Jan 2027)."""

import importlib
import random
import time

SECOND_HEAD = "second head"
HOME_ISLAND = "frostmere"
FLAVOUR_CHANCE = 0.04
FLAVOUR_COOLDOWN = 300
ADAPT_AFTER = 8
ADAPT_WINDOW = 1800

DISAGREEMENTS = (
    "One head nods. The other frowns.",
    '"Left," says one head. "Right."',
    "Your heads argue over the path.",
    "One head yawns. The other sighs.",
    '"Was it here?" "No. Maybe."',
)

_usage = {"fights": 0, "helmets": 0, "head_crits": 0, "synergy": 0, "counters": 0}
_adaptive = {"value": 1.0}
_farms = {}


def is_ettin(char):
    try:
        return str(char.db.race or "").strip().lower() == "ettin"
    except Exception:
        return False


def head_count(char, worn=None):
    return [o for o in char.contents if o.db.worn_slot in ("head", SECOND_HEAD)]


def maybe_disagree(char, rng=None, now=None, force=False):
    if not is_ettin(char):
        return None
    rng = rng or random
    now = time.time() if now is None else now
    last = char.ndb.ettin_last_flavour
    if not force:
        if last is not None and now - float(last) < FLAVOUR_COOLDOWN:
            return None
        if rng.random() >= FLAVOUR_CHANCE:
            return None
    char.ndb.ettin_last_flavour = now
    line = rng.choice(DISAGREEMENTS)
    char.msg(line)
    return line


def on_wear(char):
    _usage["helmets"] += 1
    maybe_disagree(char)


def release_second_head(char):
    """Take off the extra helmet when the character loses its second head."""
    for obj in list(getattr(char, "contents", []) or []):
        if getattr(obj.db, "worn_slot", None) == SECOND_HEAD:
            obj.db.worn_slot = None


def remember(char, mob):
    """Track repeated Ettin fights in one place and let that place's monsters adapt."""
    if mob.ndb.ettin_seen_fight == char.id and mob.ndb.ettin_seen_target:
        return
    mob.ndb.ettin_seen_fight = char.id
    mob.ndb.ettin_seen_target = True
    room = char.location
    if room is None:
        return
    now = time.time()
    key = (char.id, room.id)
    for k in list(_farms):
        if not _farms[k] or now - _farms[k][-1] > ADAPT_WINDOW:
            del _farms[k]
    stamps = [t for t in _farms.get(key, []) if now - t <= ADAPT_WINDOW]
    stamps.append(now)
    _farms[key] = stamps[-30:]
    _usage["fights"] += 1
    threshold = max(3, int(round(ADAPT_AFTER / max(0.5, _adaptive["value"]))))
    if len(stamps) >= threshold:
        mob.ndb.ettin_ambush = True
        _usage["counters"] += 1
        if char.ndb.ettin_ambush_notice is None or now - float(char.ndb.ettin_ambush_notice) > 120:
            char.ndb.ettin_ambush_notice = now
            char.msg("Foes here watch both your heads.")


def monster_crit(char, mob, crit, rng=None):
    """Two heads give monsters slightly more chances at a head critical."""
    rng = rng or random
    remember(char, mob)
    if crit:
        return True, rng.random() < 0.5
    extra = 0.05 if mob.ndb.ettin_ambush else 0.03
    if rng.random() < extra:
        _usage["head_crits"] += 1
        return True, True
    return False, False


def synergy(char, dmg):
    """Undiscovered pairing: Way of Steel Ettins with two helmets cover each other's flank."""
    from world import guild_reveal, race_quirks
    guilds = {str(g).lower() for g in guild_reveal.member_guilds(char)}
    if not guilds.intersection({"ironbound", "way of steel"}):
        return dmg
    slots = {o.db.worn_slot for o in char.contents}
    if not {"head", SECOND_HEAD}.issubset(slots):
        return dmg
    bonus = race_quirks.synergy_bonus_for(char, "ironbound")
    if bonus <= 0:
        return dmg
    _usage["synergy"] += 1
    if not char.db.ettin_steel_found:
        char.db.ettin_steel_found = True
        char.msg(race_quirks.SUBTLE_SYNERGIES[("ettin", "ironbound")]["flavor"])
    acc = float(char.ndb.ettin_synergy_acc or 0.0) + max(0, int(dmg)) * bonus
    whole = int(acc)
    char.ndb.ettin_synergy_acc = acc - whole
    return max(1, int(dmg) - whole) if dmg > 0 else dmg


def _lever(value=None):
    """Controls how quickly monsters adapt to repeated Ettin farming."""
    if value is not None:
        _adaptive["value"] = max(0.5, min(1.5, float(value)))
    return _adaptive["value"]


def register_adaptive():
    try:
        director = importlib.import_module("world.adaptive_world")
    except ModuleNotFoundError as exc:
        if exc.name != "world.adaptive_world":
            raise
        return
    director.register_signal("ettin_usage", lambda: dict(_usage), description="Ettin fights, helmets and head criticals.")
    director.register_lever("ettin_monster_adaptation", _lever,
                            reset_handler=lambda: _adaptive.update(value=1.0),
                            description="How quickly monsters adapt to Ettins farming one place.")


ADAPTIVE_FEATURES = {
    "ettin": {
        "signal": lambda: dict(_usage),
        "lever": _lever,
        "description": "Ettin fights and monster adaptation.",
    }
}
