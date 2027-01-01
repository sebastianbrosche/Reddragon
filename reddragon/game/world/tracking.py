"""
Scent trails and tracking hunter monsters for HOLM (Sebastian, 31 Dec 2026 13:26).

Players leave a scent trail in every room they walk through. The trail holds
the direction they left by and a timestamp, and fades over a few minutes.
Rain, wet ground and water wash it away faster. Swimming and ferries break it.

Hunter monsters (wolf packs first, plus hounds, bloodbats and a ranger type
poacher) pick up a fresh trail, follow it room by room and attack when they
catch up. They respect safe rooms, towns and guild halls, give up after a
time or distance limit, and never hunt players under level 5.

Counterplay: rogue type guilds (Nightblade line, Wayfarer and Gilded Troupe)
and woodsman type guilds (Druid base, Thornblade woodsman line, Sylvan Warden)
can cover tracks, lay a false trail or pass without trace. The Mist Mage
leaves no trail at all. Flying, levitating, and invisible plus silent states
weaken the scent.

Storage is light: trails live on room.ndb (in memory, never written to the
database), capped per room. Pack state lives on the ticker script's ndb.
The ticker is an Evennia DefaultScript. Cover, false trail and pass without
trace are timed effects on Evennia's buffs contrib, with cooldowns from the
cooldowns contrib.

No em dashes or en dashes.
"""

import random
import time

from evennia.contrib.rpg.buffs import BaseBuff
from evennia.scripts.scripts import DefaultScript

# ------------------------------------------------------------------ tuning
TRAIL_SECONDS = 240.0          # a trail fades away after about 4 minutes
WET_FADE_MULT = 2.5            # rain and wet ground age a trail this much faster
ROOM_CAP = 24                  # trail entries kept per room
MIN_STRENGTH = 0.15            # below this a hunter cannot follow the scent
NEWBIE_LEVEL = 5               # players under this level are never hunted
PICKUP_RANGE = 1               # packs notice trails in their room or next door
HUNT_SECONDS = 240.0           # a hunt gives up after this long
HUNT_STEPS = 14                # or after this many rooms
STEP_SECONDS = 8.0             # pace: one room every 8 seconds
IDLE_GIVEUP = 300.0            # quarry idle this long: the pack loses interest
PACK_RESPAWN_SECONDS = 240.0
TICK_SECONDS = 5

BUFF_COVER = "tracking_cover"
BUFF_FALSE = "tracking_false"
BUFF_TRACE = "tracking_trace"

SCRIPT_KEY = "holm_tracking_hunters"
PACK_TAG = "tracking_pack"

OPPOSITE = {
    "north": "south", "south": "north", "east": "west", "west": "east",
    "northeast": "southwest", "southwest": "northeast",
    "northwest": "southeast", "southeast": "northwest",
    "up": "down", "down": "up", "in": "out", "out": "in",
}

# ------------------------------------------------------------------ packs
# Each pack lives in one area and is scaled to that area's tier.
PACK_SPECS = (
    {"id": "verdant_wolves", "kind": "wolf", "area": "verdant_holm", "count": 4, "level": 9},
    {"id": "frostmere_wolves", "kind": "wolf", "area": "frostmere", "count": 5, "level": 15},
    {"id": "crags_wolves", "kind": "wolf", "area": "frostspire_crags", "count": 6, "level": 26},
    {"id": "swamp_hounds", "kind": "hound", "area": "gossamer_swamp", "count": 3, "level": 15},
    {"id": "raven_bloodbats", "kind": "bloodbat", "area": "ravenmoor", "count": 4, "level": 18},
    {"id": "sunward_poacher", "kind": "ranger", "area": "sunward_twinned", "count": 1, "level": 14},
    {"id": "rift_hounds", "kind": "hound", "area": "obsidian_rift", "count": 4, "level": 90},
)

KINDS = {
    "wolf": {
        "noun": "wolf pack", "member": "a grey hunting wolf", "short": "hunting wolf",
        "plural": "wolves",
        "desc": "A lean grey wolf with mud on its paws and patience in its eyes. It hunts by scent, and it is rarely alone.",
        "warn": (
            "A wolf howls nearby. Something has caught your scent.",
            "A long howl rises close by. The wolves have your scent.",
            "Somewhere near, a wolf howls once and stops. That is not a greeting.",
            "A howl rolls in from the next rise. Noses are down, and they point your way.",
        ),
        "arrive": (
            "The wolf pack pours in, noses low, and finds you.",
            "Grey shapes spill into the room and stop pretending to be lost.",
            "The wolves arrive in a hurry, and the hurry is about you.",
        ),
        "giveup": (
            "The howling fades. The pack has lost the scent.",
            "The wolves lose the trail and drift back to their own business.",
        ),
        "move": "The wolf pack pads %s, noses to the ground.",
    },
    "hound": {
        "noun": "hound pack", "member": "a scarred tracking hound", "short": "tracking hound",
        "plural": "hounds",
        "desc": "A heavy hound with a torn ear and a nose that has never once apologised.",
        "warn": (
            "Hounds bay nearby. They have your scent.",
            "A deep baying starts close by. The hounds are working your trail.",
            "Somewhere near, hounds bay and then fall quiet. They are coming.",
        ),
        "arrive": (
            "The hounds burst in, baying, and close on you.",
            "The hounds arrive with their noses down and their teeth ready.",
        ),
        "giveup": (
            "The baying fades. The hounds have lost the scent.",
            "The hounds give up the trail and trot off.",
        ),
        "move": "The hounds lope %s, noses down.",
    },
    "bloodbat": {
        "noun": "bloodbat flock", "member": "a gaunt bloodbat", "short": "bloodbat",
        "plural": "bloodbats",
        "desc": "A gaunt bat with a red muzzle and a taste for warm things that walk.",
        "warn": (
            "Wings rustle nearby. The bloodbats have your scent.",
            "A thin shriek comes from close by. Something winged is tracking you.",
            "Leathery wings beat somewhere near. They have found your trail.",
        ),
        "arrive": (
            "The bloodbats sweep in and circle down onto you.",
            "Bloodbats pour in from the dark and settle on your scent.",
        ),
        "giveup": (
            "The wings fade. The bloodbats have lost the scent.",
            "The bloodbats lose the trail and flap away.",
        ),
        "move": "The bloodbats flutter %s, following a scent.",
    },
    "ranger": {
        "noun": "poacher", "member": "a weathered poacher", "short": "poacher",
        "plural": "poacher",
        "desc": "A weathered poacher in a patched cloak, bow across his back. He reads the ground the way others read signs.",
        "warn": (
            "A low whistle sounds nearby. Someone is tracking you.",
            "Close by, a twig snaps and is not repeated. Someone is on your trail.",
            "Somewhere near, a hunter whistles to himself. He has your scent.",
        ),
        "arrive": (
            "The poacher steps in, reads the ground once, and draws on you.",
            "The poacher arrives quietly and stops being quiet.",
        ),
        "giveup": (
            "The woods go quiet. The poacher has lost your trail.",
            "The poacher loses the scent and turns back.",
        ),
        "move": "The poacher slips %s, reading the ground.",
    },
}

# ------------------------------------------------------------------ skills
# (guild stored name or branch key, guild level needed, skill)
# Rogue types: Nightblade (IoM Lurker, Stealth at guild level 9), Wayfarer and
# Gilded Troupe (IoM Acrobat, Stealth at guild level 15).
# Woodsman types: Thornblade (IoM Woodsman line; Sylvan Protector Hide tracks
# at level 4), Druid base, and Sylvan Warden (closed ranger guild).
SKILL_GATES = {
    "cover tracks": (
        ("Nightblade", 9), ("Wayfarer", 15), ("Gilded Troupe", 15),
        ("Grovekeeper", 12), ("Shapeshifter", 10), ("Sylvan Warden", 4),
        ("trickster", 7), ("veil trickster", 7), ("silent hand", 5),
    ),
    "false trail": (
        ("Nightblade", 14), ("Wayfarer", 25), ("Gilded Troupe", 18),
        ("Grovekeeper", 15), ("Shapeshifter", 14), ("Sylvan Warden", 8),
        ("trickster", 8), ("veil trickster", 8),
    ),
    "pass without trace": (
        ("Nightblade", 18), ("Wayfarer", 40), ("Gilded Troupe", 20),
        ("Grovekeeper", 18), ("Shapeshifter", 17), ("Sylvan Warden", 12),
        ("silent hand", 5),
    ),
}

SKILL_ALIASES = {"hide tracks": "cover tracks", "covertracks": "cover tracks"}


# ------------------------------------------------------------------ helpers
def _now(now=None):
    return time.time() if now is None else float(now)


def is_player(obj):
    if obj is None or not hasattr(obj, "db"):
        return False
    if getattr(obj.db, "is_monster", False):
        return False
    return getattr(obj, "db_typeclass_path", "") == "typeclasses.characters.Character"


def player_level(char):
    try:
        return max(1, int(getattr(char.db, "level", 1) or 1))
    except (TypeError, ValueError):
        return 1


def _flag(obj, *names):
    for n in names:
        try:
            if getattr(obj.db, n, False):
                return True
        except Exception:
            pass
    return False


def is_underwater(room):
    try:
        from world.underwater_magic import room_is_underwater

        return room_is_underwater(room)
    except Exception:
        return _flag(room, "is_underwater", "underwater")


def is_ferry(room):
    if room is None:
        return False
    try:
        from world import ferry_service

        if ferry_service.is_deck(room):
            return True
    except Exception:
        pass
    return _flag(room, "ferry_route", "is_ferry", "ferry_deck")


def is_wet(room, now=None):
    if room is None:
        return False
    if _flag(room, "raining", "rain", "storm"):
        return True
    try:
        if str(getattr(room.db, "sound_mask", "") or "").lower() == "thunderstorm":
            return True
    except Exception:
        pass
    try:
        from world import environment

        return bool(environment.is_wet_room(room, now=now))
    except Exception:
        return False


SAFE_FLAGS = ("safe", "is_safe", "safe_room", "is_safe_room", "is_peaceful", "peaceful",
              "no_combat", "safe_camp", "shop_island")


def is_refuge(room):
    """Safe rooms, towns, shops and guild halls that hunters never enter."""
    if room is None:
        return True
    try:
        from world import monsters

        if monsters.is_safe_room(room):
            return True
    except Exception:
        pass
    if _flag(room, *SAFE_FLAGS):
        return True
    if _flag(room, "illium_room"):
        return True
    try:
        if room.tags.get(category="guild_hall"):
            return True
    except Exception:
        pass
    key = (room.key or "").lower()
    if "guild hall" in key or key in ("portal room", "limbo"):
        return True
    if is_ferry(room):
        return True
    return False


def is_newbie_room(room):
    if room is None:
        return False
    if _flag(room, "is_newbie_area", "newbie_area"):
        return True
    area = str(getattr(room.db, "area_id", "") or "")
    return area.startswith("newbie") or area == "gnosis"


def _exits(room):
    out = []
    for ex in (getattr(room, "exits", None) or []):
        dest = ex.destination
        if dest is not None and dest.location is None:
            out.append(ex)
    return out


def _exit_dir(source, dest, exit_obj=None):
    if exit_obj is not None and getattr(exit_obj, "key", None):
        return str(exit_obj.key).lower()
    if source is None or dest is None:
        return None
    for ex in _exits(source):
        if ex.destination == dest:
            return str(ex.key).lower()
    return None


def _adjacent(a, b):
    if a is None or b is None:
        return False
    if a == b:
        return True
    for ex in _exits(a):
        if ex.destination == b:
            return True
    for ex in _exits(b):
        if ex.destination == a:
            return True
    return False


# ------------------------------------------------------------------ buffs
class TrackingBuff(BaseBuff):
    duration = 120
    refresh = True
    unique = False
    cache = {}


def _handler(obj):
    try:
        from evennia.contrib.rpg.buffs import BuffHandler

        h = getattr(obj, "buffs", None)
        if isinstance(h, BuffHandler):
            return h
        return BuffHandler(obj)
    except Exception:
        return None


def _buff(char, key):
    h = _handler(char)
    if h is None:
        return None
    try:
        b = h.get(key)
    except Exception:
        return None
    if b is None:
        return None
    try:
        if b.timeleft is not None and b.timeleft <= 0:
            return None
    except Exception:
        pass
    return b


def _add_buff(char, key, data, seconds):
    h = _handler(char)
    if h is None:
        return False
    try:
        try:
            h.remove(key, loud=False)
        except Exception:
            pass
        h.add(TrackingBuff, key=key, duration=seconds, to_cache=dict(data))
        return True
    except Exception:
        return False


def _buff_value(char, key, field, default=0.0):
    b = _buff(char, key)
    if b is None:
        return None
    try:
        return b.cache.get(field, default)
    except Exception:
        return default


# ------------------------------------------------------------------ guilds and skills
def _guild_names(char):
    names = set()
    if char is None or not hasattr(char, "db"):
        return names
    db = char.db
    if db.char_class:
        names.add(str(db.char_class))
    for attr in ("main_guilds", "sub_guilds"):
        try:
            names.update(str(g) for g in (getattr(db, attr, None) or []) if g)
        except Exception:
            pass
    try:
        names.update(str(g) for g in dict(db.sub_guild_levels or {}))
    except Exception:
        pass
    return names


def _guild_level(char, guild):
    try:
        from world import guild_menu as GM

        lvl = int(GM.guild_level_of(char, guild) or 0)
        if lvl:
            return lvl
    except Exception:
        pass
    try:
        levels = dict(getattr(char.db, "sub_guild_levels", None) or {})
    except Exception:
        levels = {}
    for k, v in levels.items():
        if str(k).lower().replace("_", " ") == guild.lower().replace("_", " "):
            try:
                return int(v or 0)
            except (TypeError, ValueError):
                return 0
    if str(getattr(char.db, "char_class", "") or "") == guild:
        return max(1, int(getattr(char.db, "guild_level", 1) or 1))
    return 0


def _branch_level(char, key):
    try:
        levels = dict(getattr(char.db, "sub_guild_levels", None) or {})
    except Exception:
        levels = {}
    want = key.lower().replace("_", " ")
    best = 0
    for k, v in levels.items():
        if str(k).lower().replace("_", " ") == want:
            try:
                best = max(best, int(v or 0))
            except (TypeError, ValueError):
                pass
    names = {n.lower().replace("_", " ") for n in _guild_names(char)}
    if want in names:
        best = max(best, 1)
    return best


def skill_level(char, skill):
    """Best guild level this character has in a guild that teaches the skill, and the gate."""
    skill = SKILL_ALIASES.get(skill, skill)
    best = None
    for guild, need in SKILL_GATES.get(skill, ()):
        if guild[0].islower():
            lvl = _branch_level(char, guild)
        else:
            lvl = _guild_level(char, guild)
        if lvl >= need:
            if best is None or lvl > best[0]:
                best = (lvl, guild)
    return best


def knows_skill(char, skill):
    return skill_level(char, skill) is not None


def mastery(char, skill):
    """Mastery percent: trained value if any, else grows with guild level."""
    skill = SKILL_ALIASES.get(skill, skill)
    best = 0
    try:
        skills = getattr(char.db, "skills", None)
        if hasattr(skills, "get"):
            best = int(skills.get(skill, 0) or 0)
    except Exception:
        best = 0
    got = skill_level(char, skill)
    if got:
        lvl, guild = got
        need = min(n for g, n in SKILL_GATES[skill] if g == guild)
        span = 80.0 if guild != "Wayfarer" else 60.0
        est = 20 + int((lvl - need) * span / 10.0)
        best = max(best, min(100, est))
    return max(0, best)


def _practice(char, skill):
    try:
        skills = dict(getattr(char.db, "skills", None) or {})
        cur = int(skills.get(skill, 0) or 0)
        if cur < 100:
            skills[skill] = cur + 1
            char.db.skills = skills
    except Exception:
        pass


def effect_seconds(char, skill):
    return int(60 + mastery(char, skill) * 1.8)


def _cooldown_left(char, key):
    try:
        cd = getattr(char, "cooldowns", None)
        if cd is None:
            return 0
        return int(cd.time_left(key) or 0)
    except Exception:
        return 0


def _cooldown_add(char, key, seconds):
    try:
        char.cooldowns.add(key, seconds)
    except Exception:
        pass


def _refusal(char, skill):
    gates = SKILL_GATES[skill]
    parts = []
    for guild, need in gates:
        if guild[0].islower():
            continue
        shown = {"Shapeshifter": "Druid", "Grovekeeper": "Thornblade"}.get(guild, guild)
        parts.append("%s guild level %d" % (shown, need))
    return "You have not learned %s. It comes with %s." % (skill, ", ".join(parts))


def _weaken_existing(char, factor, radius=1):
    """Weaken this character's trail in the current room and nearby rooms."""
    room = char.location
    if room is None:
        return
    rooms = [room]
    if radius:
        rooms += [ex.destination for ex in _exits(room)]
        for r in list(rooms[1:]):
            rooms += [ex.destination for ex in _exits(r) if ex.destination not in rooms]
    for r in rooms:
        trails = getattr(r.ndb, "scent_trails", None)
        if not trails:
            continue
        for e in trails:
            if e.get("pid") == char.id:
                e["strength"] = float(e.get("strength", 1.0)) * factor


COVER_LINES = (
    "You brush leaves and dust back over your prints. The ground looks bored again.",
    "You scuff out your tracks with the side of your boot. Neat, and a little smug.",
    "You lay a branch across your trail and step away as if you were never here.",
    "Your prints fade under your hands. The mud keeps your secret, for now.",
)
FALSE_LINES = (
    "You press a clear trail off to one side. It leads nowhere useful, which is the point.",
    "You walk a few steps the wrong way and come back on your toes.",
    "You leave a confident set of prints heading somewhere you are not going.",
)
TRACE_LINES = (
    "You move as if the ground were a rumour. Nothing of you stays behind.",
    "You pass without trace. Even the grass seems unsure you were here.",
    "Your steps leave nothing. The earth declines to comment.",
)


def use_skill(char, skill):
    skill = SKILL_ALIASES.get((skill or "").strip().lower(), skill)
    if skill not in SKILL_GATES:
        return "Unknown tracking skill."
    if not knows_skill(char, skill):
        return _refusal(char, skill)
    left = _cooldown_left(char, "tracking_" + skill)
    if left > 0:
        return "You need %d more seconds before you can %s again." % (left, skill)
    secs = effect_seconds(char, skill)
    m = mastery(char, skill)
    if skill == "cover tracks":
        factor = max(0.05, 0.5 - m / 250.0)
        _add_buff(char, BUFF_COVER, {"factor": factor}, secs)
        _weaken_existing(char, factor)
        line = random.choice(COVER_LINES)
    elif skill == "false trail":
        chance = min(0.9, 0.35 + m / 200.0)
        _add_buff(char, BUFF_FALSE, {"chance": chance}, secs)
        line = random.choice(FALSE_LINES)
    else:
        _add_buff(char, BUFF_TRACE, {"on": 1}, secs)
        _weaken_existing(char, 0.0, radius=2)
        line = random.choice(TRACE_LINES)
    _cooldown_add(char, "tracking_" + skill, secs)
    _practice(char, skill)
    return "%s (%d seconds)" % (line, secs)


# ------------------------------------------------------------------ scent strength
def is_mist(char):
    try:
        from world import extreme_classes

        if extreme_classes.is_mist_mage(char):
            return True
    except Exception:
        pass
    try:
        levels = dict(getattr(char.db, "sub_guild_levels", None) or {})
        if int(levels.get("mist_mage", 0) or 0) > 0:
            return True
    except Exception:
        pass
    names = {n.lower().replace("_", " ") for n in _guild_names(char)}
    return "mist mage" in names or "mist_mage" in names


def _flying(char):
    if _flag(char, "flying", "is_flying", "levitating", "levitate"):
        return True
    form = str(getattr(char.db, "druid_form", "") or "").lower()
    if form in ("falcon", "eagle", "dragon"):
        return True
    try:
        from world import mage_guild

        if mage_guild.current_form(char) == "air":
            return True
    except Exception:
        pass
    race = str(getattr(char.db, "race", "") or "").lower()
    return race in ("phoenix", "faerie", "fairy")


def _invisible(char):
    return _flag(char, "invisible", "is_invisible", "hidden", "hiding")


def _silent(char):
    if _flag(char, "silent", "sneaking", "move_silent", "silent_move"):
        return True
    try:
        return int(getattr(char.db, "stealth", 0) or 0) >= 75
    except (TypeError, ValueError):
        return False


def scent_factor(char):
    """How strongly this character's steps mark the ground, 0 to 1."""
    if is_mist(char):
        return 0.0
    if _buff(char, BUFF_TRACE) is not None:
        return 0.0
    factor = 1.0
    cover = _buff_value(char, BUFF_COVER, "factor", 0.4)
    if cover is not None:
        factor *= float(cover)
    if _flying(char):
        factor *= 0.3
    stealthed = False
    try:
        from world import ashen_fist

        stealthed = bool(ashen_fist.is_hidden(char))
    except Exception:
        stealthed = False
    if stealthed or (_invisible(char) and _silent(char)):
        factor *= 0.2
    elif _invisible(char) or _silent(char):
        factor *= 0.6
    form = str(getattr(char.db, "druid_form", "") or "").lower()
    if form == "cat":
        factor *= 0.6
    return max(0.0, min(1.0, factor))


# ------------------------------------------------------------------ trails
def _room_trails(room):
    trails = getattr(room.ndb, "scent_trails", None)
    if trails is None:
        trails = []
        room.ndb.scent_trails = trails
    return trails


def _prune(room, now):
    trails = _room_trails(room)
    wet = is_wet(room, now) or is_underwater(room)
    life = TRAIL_SECONDS / (WET_FADE_MULT if wet else 1.0)
    keep = [e for e in trails if now - e["t"] < life and e.get("strength", 0) > 0.01]
    if len(keep) > ROOM_CAP:
        keep = keep[-ROOM_CAP:]
    room.ndb.scent_trails = keep
    return keep


def freshness(room, entry, now=None):
    now = _now(now)
    wet = is_wet(room, now) or is_underwater(room)
    life = TRAIL_SECONDS / (WET_FADE_MULT if wet else 1.0)
    age = max(0.0, now - entry["t"])
    return max(0.0, 1.0 - age / life) * float(entry.get("strength", 1.0))


def _entry_for(room, pid, now):
    for e in reversed(_prune(room, now)):
        if e.get("pid") == pid:
            return e
    return None


def record_move(char, source, move_type="move", exit_obj=None, now=None):
    """Called after a player moves. Leaves scent in the room left and the room entered."""
    if not is_player(char):
        return False
    dest = char.location
    if dest is None or source is None or dest == source:
        return False
    now = _now(now)
    direction = _exit_dir(source, dest, exit_obj) if move_type == "traverse" or exit_obj else None
    broken = (
        direction is None
        or is_ferry(source) or is_ferry(dest)
        or is_underwater(source) or is_underwater(dest)
    )
    if broken:
        # Teleports, ferries and swimming break the trail: mark the end.
        e = _entry_for(source, char.id, now)
        if e is not None:
            e["left"] = None
            e["broken"] = True
        char.ndb.scent_last_room = None
        return False
    strength = scent_factor(char)
    # Room left: record the way out.
    trails = _prune(source, now)
    prev = None
    for e in reversed(trails):
        if e.get("pid") == char.id:
            prev = e
            break
    if prev is None:
        prev = {"pid": char.id, "name": char.key, "t": now, "strength": strength,
                "left": None, "arrived": None}
        trails.append(prev)
    prev["left"] = direction
    prev["t_left"] = now
    prev["strength"] = min(float(prev.get("strength", strength)), strength) if prev.get("strength") else strength
    if strength <= 0:
        prev["strength"] = 0.0
    decoy = None
    fb = _buff(char, BUFF_FALSE)
    if fb is not None and strength > 0:
        options = [str(ex.key).lower() for ex in _exits(source) if str(ex.key).lower() != direction]
        if options:
            decoy = random.choice(options)
            try:
                prev["decoy"] = decoy
                prev["decoy_chance"] = float(fb.cache.get("chance", 0.4))
            except Exception:
                prev["decoy"] = decoy
    # Room entered: a fresh mark.
    dtrails = _prune(dest, now)
    dtrails[:] = [e for e in dtrails if e.get("pid") != char.id]
    dtrails.append({
        "pid": char.id, "name": char.key, "t": now, "strength": strength,
        "left": None, "arrived": OPPOSITE.get(direction, direction),
    })
    if len(dtrails) > ROOM_CAP:
        del dtrails[:-ROOM_CAP]
    char.ndb.scent_last_room = dest
    return strength > 0


def trails_in(room, now=None):
    if room is None:
        return []
    now = _now(now)
    return [(e, freshness(room, e, now)) for e in _prune(room, now)]


def scent_lines(char, now=None):
    """Lines describing player trails here, for the Druid scent command."""
    room = char.location
    if room is None:
        return []
    now = _now(now)
    rows = []
    for e, fresh in trails_in(room, now):
        if e.get("pid") == char.id or fresh < 0.05:
            continue
        rows.append((fresh, e))
    rows.sort(key=lambda r: -r[0])
    lines = []
    for fresh, e in rows[:5]:
        age = "fresh" if fresh > 0.6 else ("recent" if fresh > 0.3 else "faint")
        who = e.get("name") or "someone"
        if fresh < 0.3:
            who = "someone"
        if e.get("broken"):
            lines.append("%s scent of %s ends here." % (age.capitalize(), who))
        elif e.get("left"):
            extra = ""
            if e.get("decoy"):
                extra = " Other prints wander %s." % e["decoy"]
            lines.append("%s scent of %s leads %s.%s" % (age.capitalize(), who, e["left"], extra))
        else:
            lines.append("%s scent of %s lingers here." % (age.capitalize(), who))
    return lines


# ------------------------------------------------------------------ hunter packs
class TrackingScript(DefaultScript):
    def at_script_creation(self):
        self.key = SCRIPT_KEY
        self.desc = "Scent tracking hunter packs"
        self.interval = TICK_SECONDS
        self.persistent = True

    def at_repeat(self):
        try:
            ensure_packs()
            tick()
        except Exception:
            from evennia.utils import logger

            logger.log_trace()


def ensure_script():
    from evennia.utils.search import search_script
    from evennia.utils.create import create_script

    found = search_script(SCRIPT_KEY)
    if found:
        scr = found[0]
        if not scr.is_active:
            scr.start()
        return scr
    return create_script("world.tracking.TrackingScript", key=SCRIPT_KEY,
                         persistent=True, interval=TICK_SECONDS)


def _packs(scr):
    packs = getattr(scr.ndb, "packs", None)
    if packs is None:
        packs = {}
        scr.ndb.packs = packs
    return packs


def _alive(mon):
    try:
        if mon is None or mon.pk is None or mon.location is None:
            return False
        return int(getattr(mon.db, "hp", 0) or 0) > 0
    except Exception:
        return False


def _area_rooms(area):
    from evennia.objects.models import ObjectDB

    out = []
    for room in ObjectDB.objects.filter(db_typeclass_path="typeclasses.rooms.Room"):
        try:
            if str(getattr(room.db, "area_id", "") or "") == area and not is_refuge(room) \
                    and not is_underwater(room) and len(_exits(room)) >= 1:
                out.append(room)
        except Exception:
            pass
    return out


def _existing_members(pack_id):
    from evennia.objects.models import ObjectDB

    out = []
    for mon in ObjectDB.objects.filter(db_tags__db_key=pack_id, db_tags__db_category=PACK_TAG):
        if _alive(mon):
            out.append(mon)
    return out


def _spawn_member(spec, room):
    from evennia.utils.create import create_object
    from world import monsters

    kind = KINDS[spec["kind"]]
    level = int(spec["level"])
    mon = create_object("typeclasses.monsters.Monster", key=kind["member"], location=room)
    mon.tags.add(spec["id"], category=PACK_TAG)
    mon.db.short_name = kind["short"]
    mon.db.desc = kind["desc"]
    mon.db.is_monster = True
    mon.db.tracking_hunter = spec["kind"]
    mon.db.tracking_pack = spec["id"]
    mon.db.level = level
    mon.db.max_hp = 20 + level * 9
    mon.db.hp = mon.db.max_hp
    mon.db.dmg_min = max(1, level // 2)
    mon.db.dmg_max = max(2, level)
    mon.db.xp_reward = monsters.canonical_monster_xp(level)
    mon.db.attack_verb = "bites" if spec["kind"] != "ranger" else "shoots"
    mon.db.can_wander = False
    mon.db.stationary = True
    mon.locks.add("puppet:false()")
    mon.home = room
    return mon


def ensure_packs(now=None, force=False):
    now = _now(now)
    scr = ensure_script()
    if scr is None:
        return {}
    packs = _packs(scr)
    for spec in PACK_SPECS:
        st = packs.get(spec["id"])
        members = _existing_members(spec["id"])
        if st is None:
            home = None
            if members:
                home_id = getattr(members[0].db, "tracking_home", None)
                if home_id:
                    from evennia.objects.models import ObjectDB

                    found = ObjectDB.objects.filter(id=home_id).first()
                    home = found
            if home is None:
                rooms = _area_rooms(spec["area"])
                if not rooms:
                    continue
                home = random.choice(rooms)
            st = {"members": members, "home": home, "state": "idle", "quarry": None,
                  "started": 0.0, "steps": 0, "last_step": 0.0, "warned": False,
                  "respawn_at": 0.0}
            packs[spec["id"]] = st
        st["members"] = [m for m in members]
        if not members:
            pending_members = list(st.get("member_respawns") or [])
            if not st.get("respawn_at"):
                st["respawn_at"] = now + PACK_RESPAWN_SECONDS
                st["state"] = "idle"
                st["quarry"] = None
            if pending_members:
                st["respawn_at"] = min(float(st["respawn_at"]), min(pending_members))
            if float(st["respawn_at"]) > now + 300:
                st["respawn_at"] = now + PACK_RESPAWN_SECONDS
            if now >= st["respawn_at"] or force:
                home = st.get("home")
                if home is None or home.pk is None:
                    continue
                for _ in range(int(spec["count"])):
                    mon = _spawn_member(spec, home)
                    mon.db.tracking_home = home.id
                    st["members"].append(mon)
                st["respawn_at"] = 0.0
                st["member_respawns"] = []
            continue
        missing = int(spec["count"]) - len(members)
        pending_members = sorted(float(t) for t in (st.get("member_respawns") or []))
        pending_members = pending_members[:max(0, missing)]
        while len(pending_members) < missing:
            pending_members.append(now + PACK_RESPAWN_SECONDS)
        remaining_members = []
        for due in pending_members:
            home = st.get("home")
            if (now >= due or force) and home is not None and home.pk is not None:
                mon = _spawn_member(spec, home)
                mon.db.tracking_home = home.id
                st["members"].append(mon)
            else:
                remaining_members.append(due)
        st["member_respawns"] = remaining_members
        members = st["members"]
        for m in members:
            if not getattr(m.db, "tracking_home", None) and st.get("home") is not None:
                m.db.tracking_home = st["home"].id
    scr.ndb.packs = packs
    return packs


def _spec(pack_id):
    for s in PACK_SPECS:
        if s["id"] == pack_id:
            return s
    return None


def _pack_room(st):
    for m in st.get("members") or []:
        if _alive(m):
            return m.location
    return None


def _players_in(room):
    return [o for o in (room.contents if room else []) if is_player(o)]


def _online(char):
    try:
        return bool(char.sessions.count())
    except Exception:
        return True


def _idle(char):
    try:
        idle = char.idle_time()
        return float(idle) if idle is not None else 0.0
    except Exception:
        return 0.0


def huntable(char):
    if not is_player(char) or player_level(char) < NEWBIE_LEVEL:
        return False
    if not _online(char):
        return False
    if _idle(char) > IDLE_GIVEUP:
        return False
    if int(getattr(char.db, "hp", 1) or 0) <= 0:
        return False
    loc = char.location
    if loc is None or is_refuge(loc) or is_newbie_room(loc):
        return False
    return True


def _find_quarry(st, now):
    room = _pack_room(st)
    if room is None:
        return None
    rooms = [room] + [ex.destination for ex in _exits(room)]
    best = None
    for r in rooms:
        if is_refuge(r):
            continue
        for e, fresh in trails_in(r, now):
            if fresh < MIN_STRENGTH:
                continue
            from evennia.objects.models import ObjectDB

            q = ObjectDB.objects.filter(id=e["pid"]).first()
            if q is None or not huntable(q):
                continue
            if best is None or fresh > best[0]:
                best = (fresh, q)
    return best[1] if best else None


def _warn(st, kind, quarry):
    if st.get("warned") or quarry is None:
        return
    room = _pack_room(st)
    if room is None or quarry.location is None:
        return
    if _adjacent(room, quarry.location) and not is_refuge(quarry.location):
        quarry.msg(random.choice(KINDS[kind]["warn"]))
        st["warned"] = True


def _move_pack(st, dest, kind):
    room = _pack_room(st)
    if room is None or dest is None or dest == room:
        return False
    direction = _exit_dir(room, dest) or "on"
    if _players_in(room):
        room.msg_contents(KINDS[kind]["move"] % direction)
    for m in st["members"]:
        if _alive(m):
            m.move_to(dest, quiet=True)
    if _players_in(dest):
        dest.msg_contents("%s arrives, noses to the ground." % KINDS[kind]["noun"].capitalize()
                          if kind != "ranger" else "A weathered poacher arrives, reading the ground.")
    return True


def _attack(st, kind, quarry):
    from world import corpse_ecosystem

    room = _pack_room(st)
    quarry.msg(random.choice(KINDS[kind]["arrive"]))
    for m in list(st["members"]):
        if _alive(m) and m.location == quarry.location:
            corpse_ecosystem.aggro_attack(m, quarry)
    st["state"] = "fighting"
    st["fought_at"] = time.time()


def _give_up(st, kind, tell=True):
    q = st.get("quarry")
    if tell and q is not None and st.get("warned"):
        try:
            if q.location is not None and _adjacent(_pack_room(st), q.location):
                q.msg(random.choice(KINDS[kind]["giveup"]))
        except Exception:
            pass
    st["state"] = "returning"
    st["quarry"] = None
    st["warned"] = False


def _step_toward_home(st, kind):
    home = st.get("home")
    room = _pack_room(st)
    if home is None or room is None or room == home:
        st["state"] = "idle"
        return
    try:
        from world import monsters

        dist = monsters.graph_distances(home)
    except Exception:
        dist = {}
    best = None
    for ex in _exits(room):
        d = dist.get(ex.destination.id) if hasattr(ex.destination, "id") else None
        if d is None:
            continue
        if best is None or d < best[0]:
            best = (d, ex.destination)
    if best is None:
        for m in st["members"]:
            if _alive(m):
                m.move_to(home, quiet=True)
        st["state"] = "idle"
        return
    _move_pack(st, best[1], kind)
    if best[1] == home:
        st["state"] = "idle"


def _next_room(st, quarry, now):
    room = _pack_room(st)
    e = _entry_for(room, quarry.id, now)
    if e is None:
        return None
    if freshness(room, e, now) < MIN_STRENGTH:
        return None
    direction = e.get("left")
    if e.get("decoy") and random.random() < float(e.get("decoy_chance", 0.0) or 0.0):
        direction = e["decoy"]
        e["decoy_chance"] = 0.0
    if not direction:
        return None
    for ex in _exits(room):
        if str(ex.key).lower() == direction:
            return ex.destination
    return None


def _fighting(st):
    for m in st.get("members") or []:
        if not _alive(m):
            continue
        try:
            from world import monsters

            if monsters.is_in_combat_with_anyone(m):
                return True
        except Exception:
            pass
    return False


def tick(now=None):
    now = _now(now)
    scr = ensure_script()
    packs = _packs(scr)
    for pack_id, st in list(packs.items()):
        spec = _spec(pack_id)
        if spec is None:
            continue
        kind = spec["kind"]
        st["members"] = [m for m in st.get("members") or [] if _alive(m)]
        if not st["members"]:
            continue
        if _fighting(st):
            continue
        state = st.get("state", "idle")
        if state == "fighting":
            state = st["state"] = "tracking" if st.get("quarry") is not None else "returning"
        if state == "returning":
            if now - st.get("last_step", 0) >= STEP_SECONDS * 2:
                st["last_step"] = now
                _step_toward_home(st, kind)
            continue
        if state == "idle":
            q = _find_quarry(st, now)
            if q is None:
                continue
            st.update({"state": "tracking", "quarry": q, "started": now, "steps": 0,
                       "last_step": now, "warned": False})
            _warn(st, kind, q)
            state = "tracking"
        if state == "tracking":
            q = st.get("quarry")
            if q is None or not huntable(q):
                _give_up(st, kind)
                continue
            if now - st.get("started", now) > HUNT_SECONDS or st.get("steps", 0) >= HUNT_STEPS:
                _give_up(st, kind)
                continue
            room = _pack_room(st)
            if q.location == room:
                _attack(st, kind, q)
                continue
            _warn(st, kind, q)
            if now - st.get("last_step", 0) < STEP_SECONDS:
                continue
            st["last_step"] = now
            # If the quarry is next door and left no exit, close in directly.
            nxt = _next_room(st, q, now)
            if nxt is None and _adjacent(room, q.location):
                nxt = q.location
            if nxt is None:
                # Try to pick the trail up again next door.
                for ex in _exits(room):
                    e = _entry_for(ex.destination, q.id, now)
                    if e is not None and freshness(ex.destination, e, now) >= MIN_STRENGTH:
                        nxt = ex.destination
                        break
            if nxt is None or is_refuge(nxt) or is_underwater(nxt):
                _give_up(st, kind)
                continue
            _move_pack(st, nxt, kind)
            st["steps"] = st.get("steps", 0) + 1
            if q.location == nxt:
                _attack(st, kind, q)


def install():
    """Server start hook: register skills and start the hunter ticker."""
    register_skills()
    ensure_script()
    ensure_packs(force=False)


TRACK_ABILITIES = {
    "cover tracks": "Brush out your trail so hunters lose the scent. Use: cover tracks",
    "false trail": "Lay prints that lead hunters the wrong way. Use: false trail",
    "pass without trace": "Leave no scent at all for a while. Use: pass without trace",
}


def register_skills():
    try:
        from world import guilds as G

        for key, desc in TRACK_ABILITIES.items():
            if key not in G.ALL_ABILITIES:
                G.ALL_ABILITIES[key] = {"kind": "skill", "origin": "main", "style": "utility",
                                        "cost": 0, "desc": desc, "aliases": []}
            order = getattr(G, "ALL_ABILITY_ORDER", None)
            if isinstance(order, list) and key not in order:
                order.append(key)
    except Exception:
        pass
    try:
        from world import prestige

        if not getattr(prestige, "_tracking_hooked", False):
            orig = prestige.available

            def available(char):
                out = list(orig(char))
                for key in TRACK_ABILITIES:
                    if key not in out and knows_skill(char, key):
                        out.append(key)
                return out

            prestige.available = available
            prestige._tracking_hooked = True
    except Exception:
        pass


def help_dict():
    return {
        "key": "tracking",
        "aliases": ["scent trails", "hunters", "cover tracks", "false trail", "pass without trace"],
        "category": "World",
        "text": (
            "Every step you take leaves a scent in the room. Wolf packs, hounds, bloodbats and poachers can pick up a fresh trail and follow it room by room. A howl, baying or whistle from a nearby room means a hunter has your scent. You have a moment to run, hide or fight. "
            "A trail fades in about four minutes. Rain, wet ground and water wash it away faster. Swimming and ferries break it. Hunters never enter safe rooms, towns, shops or guild halls, and they give up after a while or a long chase. They never hunt players under level 5. "
            "Rogues and woodsmen can fight back against the nose. Cover tracks (hide tracks) weakens your trail. False trail lays prints that lead hunters the wrong way. Pass without trace leaves no scent for a while. These come to Nightblade at guild level 9, 14 and 18, to Wayfarer and Gilded Troupe from guild level 15, and to the Thornblade woodsman line at guild level 12, 15 and 18. Druids learn cover tracks at guild level 10. "
            "The Mist Mage leaves no trail at all. Flying, levitating, or being both invisible and silent weakens your scent. "
            "Druids can read player trails with scent. See also: help scent."
        ),
    }
