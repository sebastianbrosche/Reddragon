"""
Druid 3-Cloud Toolkit for HOLM.

Active room cloud effects stored on room.db.active_cloud:
  {"type": "thunderhead"|"squall"|"acid_mist", "caster": str, "expires": float}

Clouds:
  1. Thunderhead (90s): +40% Lightning spell damage for everyone in the room
     (Druid and any Lightning Mage) plus an extra arc splash onto a second hostile target.
  2. Drenching Squall (90s): Soaks a dry room (room.db.wet_until), enabling wet-ground
     Lightning synergy anywhere, dampening Fire spells (-25%), and dousing active
     burning/bloodburn.
  3. Acid Mist (60s): Corrodes enemy armor (+20% physical damage taken by hostiles)
     and detonates explosively if anyone casts a Fire spell inside the mist,
     consuming the cloud for bonus AoE fire damage.
"""

import time

CLOUD_SPECS = {
    "thunderhead": {
        "key": "thunderhead",
        "name": "Thunderhead",
        "duration": 90,
        "cost": 10,
        "aliases": ("thunderhead", "storm cloud", "lightning cloud", "thunder"),
        "cast_line": "|CA towering thunderhead rolls in overhead, crackling with violent blue-white static!|n",
        "room_line": (
            "[Thunderhead] A crackling storm cloud churns overhead, "
            "supercharging lightning magic (+40% damage, +1 arc target)."
        ),
        "color": "|C",
    },
    "squall": {
        "key": "squall",
        "name": "Drenching Squall",
        "duration": 90,
        "cost": 8,
        "aliases": ("squall", "drenching squall", "rain", "rain cloud", "drench"),
        "cast_line": "|cA low squall cloud bursts overhead, drenching the ground in cold sheets of rain!|n",
        "room_line": (
            "[Drenching Squall] Cold rain sheets down from a low squall cloud, "
            "soaking the ground (-25% fire, wet-ground lightning active)."
        ),
        "color": "|c",
    },
    "acid_mist": {
        "key": "acid_mist",
        "name": "Acid Mist",
        "duration": 60,
        "cost": 10,
        "aliases": ("acid mist", "acid_mist", "acid", "acid cloud", "mist"),
        "cast_line": "|gBiting green acid mist billows across the floor, hissing against enemy armor!|n",
        "room_line": (
            "[Acid Mist] Biting green vapor hugs the ground, corroding enemy armor "
            "(+20% physical taken; volatile to fire!)."
        ),
        "color": "|g",
    },
}

DRUID_GUILDS = frozenset({"grovekeeper", "druid", "sylvan warden", "weather_watcher"})
SQUALL_FIRE_MULT = 0.75
ACID_MIST_PHYSICAL_MULT = 1.20
ACID_MIST_DETONATION_RATIO = 0.50


def normalize_cloud_type(text):
    raw = " ".join(str(text or "").strip().lower().replace("_", " ").split())
    if not raw:
        return None
    for key, spec in CLOUD_SPECS.items():
        if raw == key or raw == spec["name"].lower():
            return key
        for alias in spec["aliases"]:
            if raw == alias:
                return key
    for key, spec in CLOUD_SPECS.items():
        if key.startswith(raw) or spec["name"].lower().startswith(raw):
            return key
    return None


def get_active_cloud(room, now=None):
    """Return active cloud dict on room if unexpired, else clear and return None."""
    if room is None:
        return None
    ts = time.time() if now is None else float(now)
    cloud = getattr(room.db, "active_cloud", None)
    if not cloud:
        return None
    try:
        expires = float(cloud.get("expires", 0))
    except Exception:
        expires = 0.0
    if expires <= ts:
        room.db.active_cloud = None
        return None
    return dict(cloud)


def clear_active_cloud(room):
    if room is not None:
        room.db.active_cloud = None


def can_cast_cloud(char):
    """Return True if char is a Druid/Grovekeeper, has druid_clouds skill, or is staff."""
    if char is None:
        return False
    try:
        from world import prestige

        cls = (prestige.char_class(char) or "").strip().lower()
        fg = (prestige.freestanding_guild(char) or "").strip().lower()
        if cls in DRUID_GUILDS or fg in DRUID_GUILDS:
            return True
        for k in ("druid_clouds", "druid clouds", "thunderhead", "squall", "acid mist"):
            if prestige.mastery(char, k) > 0 or prestige.knows(char, k):
                return True
    except Exception:
        pass
    try:
        if bool(getattr(char.db, "druid_clouds_unlocked", False)):
            return True
        v5 = getattr(char.db, "v5_skills", None)
        if isinstance(v5, dict) and (v5.get("druid_clouds", 0) > 0 or v5.get("call_clouds", 0) > 0):
            return True
    except Exception:
        pass
    try:
        if char.locks.check_lockstring(char, "perm(Builder)"):
            return True
    except Exception:
        pass
    return False


def _douse_burning_in_room(room):
    """Douse active bloodburn or burning effects on creatures in the room."""
    doused = []
    if room is None:
        return doused
    for obj in getattr(room, "contents", []) or []:
        had_burn = False
        try:
            if getattr(obj.db, "bloodburn_active", False):
                obj.db.bloodburn_active = False
                had_burn = True
            if getattr(obj.ndb, "bloodburn_until", None):
                obj.ndb.bloodburn_until = 0
                had_burn = True
            if getattr(obj.db, "burning_until", None):
                obj.db.burning_until = 0
                had_burn = True
            if getattr(obj.ndb, "burning_until", None):
                obj.ndb.burning_until = 0
                had_burn = True
        except Exception:
            pass
        if had_burn:
            doused.append(obj)
            if hasattr(obj, "msg"):
                obj.msg("|cThe drenching squall hisses into steam and extinguishes your flames!|n")
    return doused


def summon_cloud(char, cloud_arg, now=None):
    """
    Summon one of the three Druid clouds in char.location.
    Returns (ok: bool, message: str).
    """
    from world import spells as spell_mod
    from world import prestige

    key = normalize_cloud_type(cloud_arg)
    if not key:
        return False, (
            "Summon which cloud? Options: |wthunderhead|n (boosts lightning), "
            "|wsquall|n (soaks ground, dampens fire), or |wacid mist|n (strips armor, detonates on fire)."
        )

    if not can_cast_cloud(char):
        return False, (
            "Only Druids (Grovekeepers) or casters trained in Druid Clouds can shape weather clouds."
        )

    room = getattr(char, "location", None)
    if room is None:
        return False, "You have nowhere to summon a cloud."
    try:
        from world import underwater_magic

        fizzle = underwater_magic.underwater_block(char, key)
    except Exception:
        fizzle = None
    if fizzle:
        return False, fizzle

    spec = CLOUD_SPECS[key]
    spell_mod.ensure_sp(char)
    cost = prestige.spell_cost(char, spec["key"].replace("_", " "), spec["cost"])
    cur_sp = int(getattr(char.db, "sp", 0) or 0)
    if cur_sp < cost:
        return False, (
            "You do not have enough spell points to summon %s (%d SP needed, %d SP available)."
            % (spec["name"], cost, cur_sp)
        )

    ts = time.time() if now is None else float(now)
    char.db.sp = cur_sp - cost
    expires = ts + spec["duration"]
    room.db.active_cloud = {
        "type": key,
        "name": spec["name"],
        "caster": char.key,
        "expires": expires,
    }

    extra_lines = []
    if key == "squall":
        room.db.wet_until = max(float(getattr(room.db, "wet_until", 0) or 0), expires)
        doused = _douse_burning_in_room(room)
        if doused:
            extra_lines.append(
                "|cSteam rises as the squall douses flames on %s.|n"
                % ", ".join(o.key for o in doused)
            )

    try:
        prestige.practice(char, key.replace("_", " "))
    except Exception:
        pass

    msg = "%s\n(%s lasts %ds. Spell Points: %d/%d)" % (
        spec["cast_line"],
        spec["name"],
        spec["duration"],
        int(char.db.sp),
        int(getattr(char.db, "max_sp", cur_sp) or cur_sp),
    )
    if extra_lines:
        msg += "\n" + "\n".join(extra_lines)

    if hasattr(room, "msg_contents"):
        room.msg_contents(
            "%s weaves a %s overhead!" % (char.key, spec["name"]),
            exclude=[char],
        )
    return True, msg


def cloud_look_line(room, colored=True, now=None):
    """Return the room look line for an active Druid cloud, or empty string."""
    cloud = get_active_cloud(room, now=now)
    if not cloud:
        return ""
    spec = CLOUD_SPECS.get(cloud.get("type"))
    if not spec:
        return ""
    text = spec["room_line"]
    return "%s%s|n" % (spec["color"], text) if colored else text


def acid_mist_physical_mult(room, now=None):
    """Return 1.20 if Acid Mist is active in the room, else 1.0."""
    cloud = get_active_cloud(room, now=now)
    if cloud and cloud.get("type") == "acid_mist":
        return ACID_MIST_PHYSICAL_MULT
    return 1.0


def handle_fire_in_cloud(char, room, base_dmg, now=None):
    """
    Resolve Fire spell interaction with active Druid clouds in room.

    - Drenching Squall: -25% fire damage.
    - Acid Mist: detonates explosively, consuming the mist and dealing bonus AoE fire damage.
    """
    cloud = get_active_cloud(room, now=now)
    if not cloud:
        return {"mult": 1.0, "detonated": False, "bonus_aoe": 0, "message": ""}

    ctype = cloud.get("type")
    if ctype == "squall":
        return {
            "mult": SQUALL_FIRE_MULT,
            "detonated": False,
            "bonus_aoe": 0,
            "message": "|cThe drenching squall dampens your flames (-25% fire damage).|n",
        }
    if ctype == "acid_mist":
        clear_active_cloud(room)
        bonus = max(4, int(round(max(1, int(base_dmg)) * ACID_MIST_DETONATION_RATIO)))
        return {
            "mult": 1.0,
            "detonated": True,
            "bonus_aoe": bonus,
            "message": (
                "|R[Acid Mist Detonation!]|n Your flames ignite the corrosive vapor in a blinding "
                "shockwave (+%d AoE fire damage to all hostiles; the mist is consumed)!" % bonus
            ),
        }
    return {"mult": 1.0, "detonated": False, "bonus_aoe": 0, "message": ""}
