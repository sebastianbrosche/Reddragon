"""Elemental lava golem: a short-lived, very durable summoned tank."""

import importlib
import math
import random
import time

SPELL = "lava golem"
LEVEL = 10
DURATION = 45
COOLDOWN = 120
DAMAGE_REDUCTION = 0.75
FARM_WINDOW = 900
FARM_AFTER = 3
TAG = "holm_lava_golem"
SUMMON_LINE = "A lava golem rises beside you."
CRUMBLE_LINE = "Your lava golem crumbles to ash."

_usage = {"summons": 0, "absorbed": 0, "destroyed": 0, "expired": 0, "flanked": 0}
_adaptive = {"value": 1.0}


def eligible(char):
    if char is None or not hasattr(char, "db"):
        return False
    from world import guild_menu as GM, mage_guild

    branches = mage_guild.branch_levels(char)
    if branches.get("lava_mage", 0) >= 1:
        return True
    cls = str(char.db.char_class or "")
    names = [cls] + [str(g) for g in list(char.db.main_guilds or [])]
    if char.db.freestanding_guild:
        names.append(str(char.db.freestanding_guild))
    if not any(n in ("Stormbinder", "Elemental") for n in names):
        return False
    level = 0
    for g in ("Stormbinder", "Elemental"):
        if g not in names:
            continue
        stored = dict(char.db.main_guild_levels or {}).get(g)
        if stored:
            level = max(level, int(stored))
        if cls == g:
            level = max(level, int(char.db.guild_level or 1))
        if str(char.db.freestanding_guild or "") == g:
            try:
                level = max(level, int(GM.guild_level_of(char, g) or 0))
            except Exception:
                pass
    return level >= LEVEL


def cost(char):
    """Half of the caster's current maximum spell points, at least 60."""
    return max(60, int(math.ceil(int(char.db.max_sp or 0) * 0.50)))


def cooldown_left(char, now=None):
    now = time.time() if now is None else now
    return max(0, int(math.ceil(float(char.db.lava_golem_ready_at or 0) - now)))


def current(char):
    if char is None or not hasattr(char, "db"):
        return None
    gid = char.db.lava_golem_id
    if not gid:
        return None
    from evennia.objects.models import ObjectDB
    return ObjectDB.objects.filter(id=int(gid)).first()


def _object(pk):
    from evennia.objects.models import ObjectDB
    return ObjectDB.objects.filter(id=int(pk)).first()


def crumble(golem, notify=True):
    if golem is None or not golem.pk:
        return
    owner_id = golem.db.following_char_id
    owner = _object(owner_id) if owner_id else None
    from world import delayed_followers
    delayed_followers._pending.pop(golem.pk, None)
    if owner is not None and str(owner.db.lava_golem_id or "") == str(golem.pk):
        owner.db.lava_golem_id = None
        if notify:
            owner.msg(CRUMBLE_LINE)
    loc = golem.location
    if loc is not None and notify:
        loc.msg_contents("The lava golem crumbles to ash.", exclude=[owner] if owner is not None else [])
    golem.delete()


def active(char, now=None):
    golem = current(char)
    if golem is None or not golem.db.lava_golem:
        return None
    now = time.time() if now is None else now
    if now >= float(golem.db.lava_golem_expires or 0) or int(golem.db.hp or 0) <= 0:
        crumble(golem)
        return None
    return golem


def expire(pk):
    golem = _object(pk)
    if golem is None or not golem.db.lava_golem:
        return
    remaining = float(golem.db.lava_golem_expires or 0) - time.time()
    if remaining > 0.05:
        _schedule(golem, remaining)
        return
    _usage["expired"] += 1
    crumble(golem)


def _schedule(golem, seconds):
    from django.db import transaction
    from evennia.utils import utils
    pk = golem.pk
    transaction.on_commit(lambda: utils.delay(max(0.1, seconds), expire, pk))


def problem(char, now=None):
    if not eligible(char):
        return "Only Elementals summon lava golems."
    if char.location is None:
        return "You can't summon a golem here."
    if int(char.db.hp or 0) <= 0:
        return "You can't cast now."
    if active(char, now=now):
        return "Your lava golem is still here."
    left = cooldown_left(char, now=now)
    if left:
        return "Lava golem ready in %ds." % left
    if int(char.db.sp or 0) < cost(char):
        return "Lava golem needs %d SP." % cost(char)
    return None


def record_farm(char, now=None):
    now = time.time() if now is None else now
    room = str(char.location.pk)
    stored = char.db.lava_golem_farms or {}
    farms = {}
    for k, values in dict(stored).items():
        recent = [float(v) for v in values if now - float(v) < FARM_WINDOW]
        if recent:
            farms[str(k)] = recent
    recent = farms.get(room, [])
    recent.append(now)
    farms[room] = recent[-20:]
    if len(farms) > 20:
        farms = dict(sorted(farms.items(), key=lambda kv: kv[1][-1])[-20:])
    char.db.lava_golem_farms = farms
    threshold = max(2, int(round(FARM_AFTER / max(0.5, _adaptive["value"]))))
    return len(recent) >= threshold


def summon(char):
    from evennia.utils.create import create_object
    from world import combat

    err = problem(char)
    if err:
        char.msg(err)
        return None
    now = time.time()
    foes = list(combat.engaged_foes(char))
    hp = max(1000, int(char.db.max_hp or 60) * 8)
    for mob in foes:
        hp = max(hp, int(mob.db.max_hp or 0) * 2, int(mob.db.dmg_max or 0) * 30)
    char.db.sp = int(char.db.sp or 0) - cost(char)
    char.db.lava_golem_ready_at = now + COOLDOWN
    adapted = record_farm(char, now)
    golem = create_object("typeclasses.objects.Object", key="a lava golem", location=char.location)
    golem.aliases.add(["golem", "lava golem"])
    golem.tags.add("golem", category=TAG)
    golem.locks.add("get:false();puppet:false()")
    golem.db.desc = "A towering figure of cracked black stone, with molten rock glowing in its seams."
    golem.db.lava_golem = True
    golem.db.is_pet = True
    golem.db.is_summoned = True
    golem.db.summoned = True
    golem.db.short_name = "lava golem"
    golem.db.following_char_id = char.id
    golem.db.owner_key = char.key
    golem.db.hp = hp
    golem.db.max_hp = hp
    golem.db.lava_golem_expires = now + DURATION
    golem.db.lava_golem_adapted = adapted
    golem.db.lava_golem_farm_room = char.location.pk
    char.db.lava_golem_id = golem.pk
    for mob in foes:
        if not (adapted and mob.ndb.lava_flanker):
            mob.ndb.lava_golem_target = golem.pk
    _usage["summons"] += 1
    char.msg(SUMMON_LINE)
    char.location.msg_contents("%s summons a lava golem." % char.key, exclude=[char])
    if adapted:
        char.msg("Foes here expect your lava golem.")
        reinforcement = _call_reinforcement(char, foes)
        if reinforcement is not None:
            char.msg("Another foe joins the fight.")
    _schedule(golem, DURATION)
    return golem


def _call_reinforcement(char, foes):
    """World counter: farmed monsters call one idle neighbour into the fight."""
    from world import combat
    if not foes:
        return None
    for obj in list(char.location.contents):
        if obj in foes or not combat.is_attackable_mob(obj):
            continue
        if int(obj.db.hp or 0) <= 0 or obj.db.is_pet or obj.db.is_summoned:
            continue
        if obj.db.is_boss or obj.db.sovereign_boss:
            continue
        combat.engage_foes(char, [obj], announce=False)
        return obj
    return None


def on_move(char):
    golem = active(char)
    if golem is not None and golem.location != char.location:
        from world import delayed_followers
        delayed_followers.schedule(golem, char, kind="lava")


def protector(char, mob, other=None):
    """Find a present golem belonging to the fighter, the victim or their party."""
    candidates = [c for c in (char, other) if c is not None]
    for c in list(candidates):
        if c.db.holm_party_id is not None:
            try:
                from world import party_system
                p = party_system.party_of(c)
                if p:
                    candidates.extend(m for m in party_system.members_of(p) if m not in candidates)
            except Exception:
                pass
            break
    for c in candidates:
        if not c.db.lava_golem_id:
            continue
        golem = active(c)
        if golem is not None and golem.location == mob.location and golem.location == c.location:
            return c, golem
    return None, None


def intercept(char, mob, lines=None, room_out=None, other=None):
    """Redirect a monster's turn to the golem. Returns True if the golem took it."""
    owner, golem = protector(char, mob, other=other)
    if golem is None:
        return False
    from world import combat, monster_grading, combat_prose

    adapted = bool(golem.db.lava_golem_adapted) and mob.location is not None and         mob.location.pk == golem.db.lava_golem_farm_room
    if adapted:
        turns = int(mob.ndb.lava_flank_turns or 0) + 1
        mob.ndb.lava_flank_turns = turns
        if turns % 2 == 0:
            _usage["flanked"] += 1
            mob.ndb.lava_golem_target = None
            return False

    low = int(mob.db.dmg_min or 1)
    high = max(low, int(mob.db.dmg_max or 2))
    cap = monster_grading.monster_hit_cap(mob.db.level)
    profile = combat.endgame_multi_attack_profile(mob)
    if cap is not None and not mob.db.city_guard:
        low, high = monster_grading.clamp_damage_range(mob.db.level, low, high)
        profile = None
    swings = 2
    if profile is not None:
        swings = random.randint(profile["min_swings"], profile["max_swings"])
        low, high = profile["dmg_min"], profile["dmg_max"]
    raw = sum(random.randint(max(1, low), max(1, low, high)) for _ in range(max(1, swings)))
    taken = max(1, int(math.ceil(raw * (1.0 - DAMAGE_REDUCTION))))
    # A golem summoned before combat still scales to the first stronger foe it meets.
    if not golem.db.lava_golem_met_foe:
        golem.db.lava_golem_met_foe = True
        bigger = max(int(golem.db.max_hp or 1), int(mob.db.max_hp or 0) * 2, high * 30)
        extra = bigger - int(golem.db.max_hp or 1)
        golem.db.max_hp = bigger
        golem.db.hp = int(golem.db.hp or 0) + extra
    hp = int(golem.db.hp or 0) - taken
    golem.db.hp = hp
    _usage["absorbed"] += taken
    mob.ndb.lava_golem_target = golem.pk
    name = combat_prose.short_combat_name(mob).capitalize()
    line = "%s hits lava golem: %d" % (name, taken)
    if len(line) > 36:
        line = "Foe hits lava golem: %d" % taken
    if lines is None:
        owner.msg(line)
    else:
        lines.append(line)
        if char is not owner:
            owner.msg(line)
    if room_out is not None:
        room_out.append("The lava golem takes a blow.")
    if hp <= 0:
        _usage["destroyed"] += 1
        crumble(golem)
    return True


def register_into(guilds_mod):
    spec = {
        "kind": "spell", "origin": "main", "style": "lava_golem",
        "desc": "Summon a lava golem for 45 seconds. It draws monster attacks and has very high health and heavy damage reduction. Costs half your maximum SP. Cooldown 120 seconds.",
        "aliases": ["summon lava golem"], "max_pct": 100, "cost": 60,
        "low": 0, "high": 0, "element": "fire", "cast_rounds": 1,
        "flourish": SUMMON_LINE,
    }
    guilds_mod.ABILITIES.setdefault(SPELL, spec)
    guilds_mod.ALL_ABILITIES.setdefault(SPELL, spec)
    for order in (guilds_mod.ABILITY_ORDER, guilds_mod.ALL_ABILITY_ORDER):
        if SPELL not in order:
            order.append(SPELL)
    # Shown through pinned guild entries so existing unlock levels do not move.
    register_adaptive()


def restore():
    from evennia.objects.models import ObjectDB
    now = time.time()
    for golem in ObjectDB.objects.filter(db_tags__db_category=TAG).distinct():
        if golem.location is None or now >= float(golem.db.lava_golem_expires or 0):
            crumble(golem, notify=False)
        else:
            _schedule(golem, float(golem.db.lava_golem_expires) - now)


def _lever(value=None):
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
    director.register_signal("lava_golem_usage", lambda: dict(_usage), description="Lava golem summons, absorbed damage and monster counters.")
    director.register_lever("lava_golem_monster_adaptation", _lever,
                            reset_handler=lambda: _adaptive.update(value=1.0),
                            description="How quickly monsters adapt to repeated lava golem summons in one place.")


ADAPTIVE_FEATURES = {
    "lava_golem": {
        "signal": lambda: dict(_usage),
        "lever": _lever,
        "description": "Lava golem summons and monster counters.",
    }
}
