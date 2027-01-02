"""Rotating Gnosis newbie areas, persisted in Evennia ServerConfig."""

import random
import re

from django.conf import settings

DEFAULT_CAP = 8
STATE_KEY = "holm_newbie_area_rotation"
CAP_KEY = "holm_newbie_area_cap"
LOCK = "newbie_area_open()"
EXIT_TAG = "newbie_rotation_exit"
EXIT_TAG_CAT = "newbie_rotation"

CLOSED_MESSAGE = 'Gnosis says: "That portal is closed until another reboot. Type list areas."'
MOVED_MESSAGE = "Gnosis closed your hunting ground and brought you back to his shrine. Even he has to tidy up sometimes."

startup_in_progress = False
_cache = None
_cache_loaded = False


def band(area):
    nums = [int(n) for n in re.findall(r"\d+", str(area.get("level_band", "1")))]
    if not nums:
        return 1, 1
    return nums[0], nums[-1]


def select_areas(areas, previous=(), last_opened=None, cap=DEFAULT_CAP, rng=None):
    """Prefer long-closed areas and keep a useful spread of levels."""
    rng = rng or random
    cap = max(1, int(cap))
    previous = set(previous or ())
    last_opened = last_opened or {}
    ordered = list(areas)
    rng.shuffle(ordered)
    ordered.sort(key=lambda a: (a["id"] in previous, int(last_opened.get(a["id"], 0))))
    size = min(cap, len(ordered))
    chosen = ordered[:size]

    def gentle(a):
        lo, hi = band(a)
        return lo <= 1 and hi <= 2

    def starter(a):
        return band(a)[0] <= 1

    def intermediate(a):
        return band(a)[0] >= 2 and band(a)[0] <= 3

    requirements = [(gentle, 1)]
    requirements.append((starter, min(2, size)))
    if size >= 3:
        requirements.append((intermediate, min(2 if size >= 6 else 1, size - 2)))

    # Repair missing level bands without replacing an area that is needed
    # by another requirement. Prefer replacements that do not repeat.
    for pred, count in requirements:
        target = min(count, sum(1 for a in areas if pred(a)))
        while sum(1 for a in chosen if pred(a)) < target:
            candidates = [a for a in ordered if pred(a) and a not in chosen]
            if not candidates:
                break
            best = None
            for ci, candidate in enumerate(candidates):
                for old_index in range(len(chosen) - 1, -1, -1):
                    old = chosen[old_index]
                    if pred(old):
                        continue
                    trial = list(chosen)
                    trial[old_index] = candidate
                    # Do not break requirements already fulfilled.
                    broken = 0
                    for p, n in requirements:
                        needed = min(n, sum(1 for a in areas if p(a)))
                        before = sum(1 for a in chosen if p(a))
                        after = sum(1 for a in trial if p(a))
                        if after < min(before, needed):
                            broken += 1
                    if broken:
                        continue
                    repeat = int(candidate["id"] in previous)
                    score = (repeat, ci, int(old["id"] not in previous))
                    if best is None or score < best[0]:
                        best = (score, trial)
            if best is None:
                break
            chosen = best[1]

    chosen_ids = {a["id"] for a in chosen}
    return [a["id"] for a in areas if a["id"] in chosen_ids]


def clear_cache():
    global _cache, _cache_loaded
    _cache = None
    _cache_loaded = False


def _conf():
    from evennia.server.models import ServerConfig
    return ServerConfig.objects


def _is_testing():
    import sys
    from django.conf import settings as djsettings
    return bool(getattr(djsettings, "IN_GAME_TESTS", False)) or "test" in sys.argv[1:3]


def state():
    global _cache, _cache_loaded
    if _cache_loaded and not _is_testing():
        return dict(_cache)
    value = _conf().conf(STATE_KEY, default=None)
    result = dict(value) if value else {}
    _cache = result
    _cache_loaded = True
    return dict(result)


def _save(value):
    global _cache, _cache_loaded
    _conf().conf(STATE_KEY, value=value)
    _cache = dict(value)
    _cache_loaded = True


def get_cap():
    default = getattr(settings, "HOLM_NEWBIE_AREA_CAP", DEFAULT_CAP)
    value = _conf().conf(CAP_KEY, default=default)
    try:
        value = int(value)
    except (TypeError, ValueError):
        value = DEFAULT_CAP
    return max(1, min(DEFAULT_CAP, value))


def _areas():
    from world.gnosis import NEWBIE_AREAS
    return NEWBIE_AREAS


def active():
    return bool(state())


def open_areas():
    areas = _areas()
    st = state()
    if not st:
        # Before the first startup with this feature, legacy worlds remain usable.
        return list(areas)
    ids = set(st.get("open", []))
    return [a for a in areas if a["id"] in ids]


def is_open(aid):
    from world.gnosis import AREAS_BY_ID
    if aid not in AREAS_BY_ID:
        return True
    st = state()
    return not st or aid in st.get("open", [])


def room_area(room):
    if room is None:
        return None
    from world.gnosis import AREAS_BY_ID
    try:
        aid = room.attributes.get("area_id")
    except Exception:
        return None
    return aid if aid in AREAS_BY_ID else None


def is_player(obj):
    if obj is None:
        return False
    path = getattr(obj, "db_typeclass_path", None) or ""
    if path == "typeclasses.characters.Character":
        return not bool(getattr(obj.db, "is_monster", False))
    return False


def blocked_entry(source, destination):
    target = room_area(destination)
    if target is None:
        return False
    if room_area(source) == target:
        return False
    return not is_open(target)


def closed_exit(ex):
    if ex is None:
        return False
    try:
        return blocked_entry(ex.location, ex.destination)
    except Exception:
        return False


def _boundary_exits():
    """All physical exits entering a Gnosis area from outside that area."""
    from evennia.objects.models import ObjectDB
    from evennia.utils import dbserialize
    from world.gnosis import AREAS_BY_ID

    # Read area membership in bulk so startup does not load every internal exit.
    rows = ObjectDB.objects.filter(
        db_typeclass_path="typeclasses.rooms.Room",
        db_attributes__db_key="area_id",
    ).values_list("id", "db_attributes__db_value", "db_attributes__db_strvalue")
    membership = {}
    for rid, value, string_value in rows:
        aid = string_value
        if not aid and value is not None:
            aid = dbserialize.from_pickle(value)
        if isinstance(aid, str) and aid in AREAS_BY_ID:
            membership[rid] = aid

    boundary = set()
    exits = ObjectDB.objects.filter(db_destination__isnull=False).values_list(
        "id", "db_location_id", "db_destination_id"
    )
    for eid, src, dst in exits:
        target = membership.get(dst)
        if target and membership.get(src) != target:
            boundary.add(eid)

    previous = ObjectDB.objects.filter(
        db_tags__db_category=EXIT_TAG_CAT, db_tags__db_key=EXIT_TAG
    ).values_list("id", flat=True)
    boundary.update(previous)
    return list(ObjectDB.objects.filter(id__in=boundary)) if boundary else []


def apply_exit_locks():
    for ex in _boundary_exits():
        src = room_area(ex.location)
        dst = room_area(ex.destination)
        entering = dst is not None and src != dst
        saved = ex.db.newbie_rotation_locks
        if entering and saved is None:
            locks = {}
            for part in str(ex.locks.get()).split(";"):
                if ":" in part:
                    key, value = part.strip().split(":", 1)
                    locks[key.strip()] = value.strip()
            data = {}
            for access in ("view", "traverse"):
                data[access] = locks.get(access, "")
            data["err_traverse"] = ex.db.err_traverse or ""
            ex.db.newbie_rotation_locks = data
            for access in ("view", "traverse"):
                old = data[access]
                combined = "(%s) AND %s" % (old, LOCK) if old else LOCK
                ex.locks.add("%s:%s" % (access, combined))
            ex.tags.add(EXIT_TAG, category=EXIT_TAG_CAT)
            saved = data
        elif not entering and saved is not None:
            for access in ("view", "traverse"):
                old = saved.get(access) or ""
                if old:
                    ex.locks.add("%s:%s" % (access, old))
                else:
                    ex.locks.remove(access)
            ex.db.err_traverse = saved.get("err_traverse") or None
            ex.attributes.remove("newbie_rotation_locks")
            ex.tags.remove(EXIT_TAG, category=EXIT_TAG_CAT)
            continue
        if entering and saved is not None:
            wanted = CLOSED_MESSAGE if closed_exit(ex) else (saved.get("err_traverse") or None)
            if (ex.db.err_traverse or None) != wanted:
                ex.db.err_traverse = wanted


def _stop_auto(char, reason="closed"):
    try:
        from world import traveler_autowalk
        if traveler_autowalk.is_active(char):
            traveler_autowalk.stop(char, reason, tell=False)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()


def evacuate(char):
    """Move one player out of a closed area into the safe Gnosis Shrine."""
    from world import travel_eligibility as _travel
    if not _travel.can_move_player(char, voluntary=True):
        return False
    from world import gnosis

    if not is_player(char):
        return False
    source = char.location
    aid = room_area(source)
    if aid is None or is_open(aid):
        return False
    shrine = gnosis.get_shrine()
    if shrine is None:
        return False

    followers = []
    for obj in list(source.contents):
        if obj == char or obj.destination is not None or is_player(obj):
            continue
        following = getattr(obj.db, "following_char_id", None)
        if following is not None and str(following) == str(char.id):
            followers.append(obj)

    _stop_auto(char)
    try:
        from world import combat
        combat.stop_combat(char)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()

    try:
        online = bool(char.sessions.count())
    except Exception:
        online = False

    # Move directly through native Evennia without letting combat room locks
    # prevent a safety evacuation. Inventory stays with the player.
    from evennia.objects.objects import DefaultCharacter
    DefaultCharacter.move_to(char, shrine, quiet=True, move_hooks=online)
    if char.location != shrine:
        char.location = shrine
    for pet in followers:
        from world import delayed_followers
        kind = "ferry"
        delayed_followers.schedule(pet, char, kind=kind)

    if online:
        char.msg(MOVED_MESSAGE)
    else:
        char.db.newbie_rotation_notice = MOVED_MESSAGE
    return True


def apply():
    from django.db.models import Q
    from evennia.objects.models import ObjectDB

    apply_exit_locks()
    moved = 0
    players = ObjectDB.objects.filter(
        Q(db_typeclass_path="typeclasses.characters.Character")
    )
    for char in list(players):
        if not is_player(char):
            continue
        try:
            if evacuate(char):
                moved += 1
            else:
                from world import traveler_autowalk
                if traveler_autowalk.is_active(char):
                    st = traveler_autowalk._state(char)
                    if not is_open(st.get("area")):
                        traveler_autowalk.stop(char, "closed", tell=False)
                        char.msg("Autowalk stopped because that hunting ground is now closed.")
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    return moved


def rotate(reason="server start", rng=None, apply_changes=True):
    areas = _areas()
    previous_state = state()
    previous = list(previous_state.get("open", []))
    last = dict(previous_state.get("last_opened", {}))
    generation = int(previous_state.get("generation", 0)) + 1
    chosen = select_areas(areas, previous=previous, last_opened=last, cap=get_cap(), rng=rng)
    for aid in chosen:
        last[aid] = generation
    new = {
        "open": chosen,
        "previous": previous,
        "last_opened": last,
        "generation": generation,
        "reason": reason,
    }
    _save(new)
    if apply_changes:
        apply()
    return new


def set_cap(value):
    value = int(value)
    if value < 1 or value > DEFAULT_CAP:
        raise ValueError("Choose a cap from 1 to %d." % DEFAULT_CAP)
    _conf().conf(CAP_KEY, value=value)
    # Apply the new limit immediately with a fresh selection.
    return rotate(reason="cap changed")


def reset_cap():
    _conf().conf(CAP_KEY, delete=True)
    return rotate(reason="cap reset")


def on_login(char):
    if not is_player(char):
        return
    evacuated = evacuate(char)
    notice = char.db.newbie_rotation_notice
    if notice:
        char.attributes.remove("newbie_rotation_notice")
        char.msg(str(notice))
    return evacuated


def short_area_list():
    lines = []
    for idx, area in enumerate(open_areas(), 1):
        lo, hi = band(area)
        alias = next((a for a in area.get("aliases", []) if not str(a).isdigit()), area["id"])
        lines.append("%d. %s (levels %d to %d), go %s" % (idx, area["name"], lo, hi, alias))
    return lines


def starter_suggestion():
    areas = open_areas()
    for pred in (
        lambda a: band(a)[0] <= 1 and band(a)[1] <= 2,
        lambda a: band(a)[0] <= 1,
        lambda a: True,
    ):
        for idx, area in enumerate(areas, 1):
            if pred(area):
                return idx, area
    return None, None
