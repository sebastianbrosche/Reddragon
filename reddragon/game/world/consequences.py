"""
Tiered NPC Consequences, Witness/Protector Aggro, and 24-Hour Premises Bans for HOLM.

Tiers for hostile emotes (kick, slap, spit):
  1. Creatures/monsters (e.g. kick dog): instant aggro and fight back.
  2. Witness/protector aggro: a guard or protector watching you assault a pet
     or citizen shouts a callout and attacks you immediately.
  3. Big/disciplined NPCs (e.g. slap guard): 1-warning tolerance ("Do that
     again and it will be the last thing you ever do."), then instant aggro.
  4. Service NPCs (barmen, shopkeepers, innkeepers): configurable 0-warning
     or 1-warning tolerance; crossing the line throws the player out of the
     premises and sets a persistent 24-hour premises ban blocking re-entry
     and service until expiry.
"""

import time

HOSTILE_EMOTES = frozenset({"kick", "slap", "spit"})
BAN_DURATION_SECONDS = 24 * 3600

_ZERO_TOLERANCE_SERVICE_WORDS = (
    "barman", "bartender", "barkeep", "innkeeper", "tavernkeeper", "bouncer",
)
_SERVICE_NPC_WORDS = _ZERO_TOLERANCE_SERVICE_WORDS + (
    "shopkeeper", "storekeeper", "keeper", "merchant", "blacksmith",
    "weaponsmith", "apothecary", "pawnbroker", "proprietor", "herbalist",
    "vendor", "trader", "armorer",
)
_GUARD_WORDS = (
    "guard", "watchman", "captain", "warden", "sentinel", "enforcer",
    "constable", "paladin", "protector",
)
_PROTECTED_WORDS = (
    "dog", "hound", "puppy", "cat", "kitten", "citizen", "villager",
    "child", "beggar", "townsfolk", "baker", "priest", "healer", "gnosis",
)


def _blob(obj):
    if obj is None:
        return ""
    parts = [str(getattr(obj, "key", "") or "")]
    try:
        parts.extend(str(a) for a in obj.aliases.all())
    except Exception:
        pass
    db = getattr(obj, "db", None)
    if db is not None:
        for attr in ("role", "short_name", "mob_key", "species"):
            val = getattr(db, attr, None)
            if val:
                parts.append(str(val))
    return " ".join(parts).lower()


def is_service_npc(npc):
    if npc is None:
        return False
    db = getattr(npc, "db", None)
    if db is not None:
        if getattr(db, "is_service_npc", False):
            return True
        role = str(getattr(db, "role", "") or "").lower()
        if role in ("merchant", "crafter", "barman", "bartender", "innkeeper", "shopkeeper"):
            return True
    blob = _blob(npc)
    return any(w in blob for w in _SERVICE_NPC_WORDS)


def is_guard_or_big_npc(npc):
    if npc is None:
        return False
    db = getattr(npc, "db", None)
    if db is not None:
        if (
            getattr(db, "city_guard", False)
            or getattr(db, "is_guard", False)
            or getattr(db, "is_protector", False)
            or getattr(db, "big_npc", False)
        ):
            return True
    blob = _blob(npc)
    return any(w in blob for w in _GUARD_WORDS)


def is_protected_target(target):
    if target is None:
        return False
    db = getattr(target, "db", None)
    if db is not None and getattr(db, "protected", False):
        return True
    if is_service_npc(target):
        return True
    blob = _blob(target)
    return any(w in blob for w in _PROTECTED_WORDS)


def _npc_tolerance(npc, default_val):
    db = getattr(npc, "db", None)
    if db is not None:
        explicit = getattr(db, "offense_tolerance", None)
        if explicit is not None:
            return max(0, int(explicit))
    return default_val


def _record_offense(caller, npc):
    offenses = dict(getattr(caller.db, "npc_offenses", None) or {})
    key = str(getattr(npc, "id", None) or npc.key)
    count = int(offenses.get(key, 0) or 0) + 1
    offenses[key] = count
    caller.db.npc_offenses = offenses
    return count


def _make_npc_fightable(npc):
    """Ensure a guard/protector NPC has combat attributes so combat can start cleanly."""
    try:
        from world import hell_overhaul
        if hell_overhaul.is_city_guard(npc):
            return hell_overhaul.make_guard_fightable(npc)
    except Exception:
        pass
    npc.db.is_monster = True
    if not getattr(npc.db, "max_hp", None):
        npc.db.max_hp = 250
    if not getattr(npc.db, "hp", None) or int(npc.db.hp or 0) <= 0:
        npc.db.hp = int(npc.db.max_hp)
    if not getattr(npc.db, "level", None):
        npc.db.level = 20
    if not getattr(npc.db, "dmg_min", None):
        npc.db.dmg_min = 6
    if not getattr(npc.db, "dmg_max", None):
        npc.db.dmg_max = 12
    return npc


def _engage_attacker(caller, attacker):
    from world import combat

    attacker = _make_npc_fightable(attacker)
    if getattr(caller.ndb, "combat_target", None) is not None:
        combat.engage_additional_mob(caller, attacker)
    else:
        combat.start_combat(caller, attacker, announce=False)


def _format_remaining(seconds):
    secs = max(1, int(seconds))
    hours = secs // 3600
    mins = (secs % 3600) // 60
    if hours >= 1:
        return "%dh %dm" % (hours, mins)
    return "%dm" % max(1, mins)


def ban_from_premises(caller, room, npc=None, duration=BAN_DURATION_SECONDS, now=None):
    """Persist a 24-hour premises ban (and NPC service ban) on caller."""
    now = time.time() if now is None else float(now)
    until = now + float(duration)
    if room is not None:
        bans = dict(getattr(caller.db, "premises_bans", None) or {})
        bans[str(room.id)] = until
        caller.db.premises_bans = bans
    if npc is not None:
        nbans = dict(getattr(caller.db, "npc_bans", None) or {})
        nbans[str(npc.id)] = until
        caller.db.npc_bans = nbans
    return until


def check_premises_ban(caller, room, now=None):
    """Return (is_banned, message) for entering room."""
    if caller is None or room is None:
        return False, ""
    now = time.time() if now is None else float(now)
    bans = dict(getattr(caller.db, "premises_bans", None) or {})
    key = str(room.id)
    until = bans.get(key)
    if not until:
        return False, ""
    if now >= float(until):
        bans.pop(key, None)
        caller.db.premises_bans = bans
        return False, ""
    rem = _format_remaining(float(until) - now)
    return True, "|rYou are barred from entering %s for another %s.|n" % (room.key, rem)


def check_npc_service_ban(caller, npc, now=None):
    """Return (is_banned, message) for using a service NPC."""
    if caller is None or npc is None:
        return False, ""
    now = time.time() if now is None else float(now)
    nbans = dict(getattr(caller.db, "npc_bans", None) or {})
    key = str(npc.id)
    until = nbans.get(key)
    if not until:
        return False, ""
    if now >= float(until):
        nbans.pop(key, None)
        caller.db.npc_bans = nbans
        return False, ""
    rem = _format_remaining(float(until) - now)
    return True, "|r%s refuses to serve you. You are banned for another %s.|n" % (npc.key, rem)


def _eject_from_room(caller, room):
    """Throw caller out through the first available exit (or Adventurer Guild Entrance)."""
    from world import travel_eligibility as _travel
    if not _travel.travel_allowed(caller, voluntary=False, notify=False):
        return None
    if room is None:
        return None
    dest = None
    for ex in getattr(room, "exits", []) or []:
        if ex.destination and ex.destination != room:
            dest = ex.destination
            break
    if dest is None:
        try:
            from typeclasses.characters import adventurer_guild_start
            dest = adventurer_guild_start()
        except Exception:
            dest = None
    if dest is not None and dest != room:
        caller.move_to(dest, quiet=False, move_type="eject")
    return dest


def handle_hostile_emote(caller, verb, target):
    """Apply tiered consequences when caller performs a hostile emote on target.

    Returns a short status string: 'none', 'warned', 'banned', or 'aggro'.
    """
    vlow = str(verb or "").strip().lower()
    if vlow not in HOSTILE_EMOTES or target is None or target == caller:
        return "none"
    room = getattr(caller, "location", None)
    if room is None or getattr(target, "location", None) != room:
        return "none"

    tname = target.tier_name() if hasattr(target, "tier_name") else target.key

    # Tier 4: Service NPCs (barman, shopkeeper, innkeeper, merchant)
    if is_service_npc(target):
        blob = _blob(target)
        default_tol = 0 if any(w in blob for w in _ZERO_TOLERANCE_SERVICE_WORDS) else 1
        tol = _npc_tolerance(target, default_tol)
        count = _record_offense(caller, target)
        if count <= tol:
            caller.msg(
                '|y%s glares at you: "Try that one more time and you are banned from here for 24 hours."|n'
                % tname
            )
            return "warned"
        ban_from_premises(caller, room, npc=target, duration=BAN_DURATION_SECONDS)
        caller.msg(
            "|r%s has had enough! You are thrown out and banned from %s for 24 hours.|n"
            % (tname, room.key)
        )
        room.msg_contents(
            "%s throws %s out onto the street!" % (tname, caller.key),
            exclude=[caller],
        )
        _eject_from_room(caller, room)
        return "banned"

    # Tier 3: Big/disciplined NPCs (guard, watchman, etc.)
    if is_guard_or_big_npc(target):
        tol = _npc_tolerance(target, 1)
        count = _record_offense(caller, target)
        if count <= tol:
            caller.msg(
                '|y%s steps right into your face: "Do that again and it will be the last thing you ever do."|n'
                % tname
            )
            return "warned"
        caller.msg('|r%s snaps: "You were warned!" and attacks you!|n' % tname)
        _engage_attacker(caller, target)
        return "aggro"

    result = "none"

    # Tier 1: Creatures / monsters fight back immediately
    from world import combat
    if combat.is_monster(target) and int(getattr(target.db, "hp", 1) or 0) > 0:
        caller.msg("|r%s snarls and attacks you!|n" % tname.capitalize())
        _engage_attacker(caller, target)
        result = "aggro"

    # Tier 2: Witness / protector aggro (guard watching you assault a dog/pet/citizen)
    if is_protected_target(target) or result == "aggro":
        for obj in list(room.contents):
            if obj in (caller, target):
                continue
            if is_guard_or_big_npc(obj) and is_protected_target(target):
                wname = obj.tier_name() if hasattr(obj, "tier_name") else obj.key
                caller.msg(
                    '|r%s shouts: "Hands off %s!" and charges at you!|n' % (wname, tname)
                )
                _engage_attacker(caller, obj)
                result = "aggro"

    return result
