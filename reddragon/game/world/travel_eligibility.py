"""Shared eligibility for moving, summoning or pulling HOLM players.

Normal walking and the movement that completes character creation are separate.
This check only reads state.
"""

import re

_blocked = 0

MESSAGES = {
    "creation": "Finish choosing your race first.",
    "tutorial": "Finish your first steps here first.",
    "ooc": "You can't travel from here.",
}
DEFAULT_MESSAGE = "You can't travel from here."


def _get(obj, name):
    db = getattr(obj, "db", None)
    return getattr(db, name, None) if db is not None else None


def _room_kind(room):
    if room is None:
        return None
    from world.character_creation import in_hall

    try:
        if in_hall(room):
            return "creation"
    except AttributeError:
        pass
    name = str(getattr(room, "key", "") or "").lower()
    if room.key == "Limbo" or re.search(r"\booc\b|out[ -]of[ -]character", name):
        return "ooc"
    if any(_get(room, k) for k in ("is_ooc", "is_ooc_room", "ooc_room")):
        return "ooc"
    tags = []
    try:
        tags = [str(t).lower() for t in room.tags.all(return_key_and_category=False)]
    except Exception:
        pass
    area = " ".join(str(_get(room, k) or "").lower() for k in ("area_id", "area", "area_name"))
    if any(t in ("ooc", "ooc_room") or t.startswith("ooc_") for t in tags) or re.search(r"\booc\b", area):
        return "ooc"
    if ("tutorial" in name or "tutorial" in area
            or any("tutorial" in t for t in tags)
            or any(_get(room, k) for k in ("is_tutorial", "is_tutorial_room", "tutorial_room"))):
        return "tutorial"
    return None


def _is_npc(char):
    path = str(getattr(char, "db_typeclass_path", "") or "")
    if path.endswith((".Monster", ".CityNPC")):
        return True
    return any(_get(char, k) for k in ("is_monster", "is_npc", "is_pet", "lava_golem"))


def _player_character(char):
    path = str(getattr(char, "db_typeclass_path", "") or "")
    return path == "typeclasses.characters.Character"


def _account_ooc(char):
    try:
        account = getattr(char, "account", None)
        if account is None:
            return False
        sessions = list(account.sessions.all())
        if not sessions:
            return False
        return all(getattr(s, "puppet", None) is None for s in sessions)
    except Exception:
        return False


def _first_session_tutorial(char):
    if any(_get(char, k) for k in ("tutorial_active", "in_tutorial", "first_session_tutorial")):
        return True
    if not _get(char, "first_steps_active") or _get(char, "first_steps_off"):
        return False
    session = _get(char, "benefit_asides")
    if not session or not session.get("active"):
        return False
    try:
        if int(_get(char, "level") or 1) > 1:
            return False
    except (TypeError, ValueError):
        pass
    done = set(_get(char, "first_steps_done") or [])
    return not {"look", "move", "kill"}.issubset(done)


def blocked_reason(char, voluntary=False):
    """Return why a player should stay put, or None if travel is allowed.

    voluntary=True is for a player using their own teleport. The beginner
    tutorial itself uses warp, so that open-world tutorial allows it.
    """
    if char is None or not hasattr(char, "db"):
        return "ooc"
    if _is_npc(char):
        return None
    path = str(getattr(char, "db_typeclass_path", "") or "")
    if path and not _player_character(char) and not getattr(char, "account", None):
        return None

    room = getattr(char, "location", None)
    kind = _room_kind(room)
    if kind:
        return kind
    if _get(char, "character_creation_pending"):
        return "creation"

    race = _get(char, "race")
    if _player_character(char) or getattr(char, "account", None):
        # Older characters can be Unchosen while already playing in the world.
        # Only an unfinished first session blocks them outside the Hall.
        first = _get(char, "benefit_asides")
        if (str(race or "").strip().lower() == "unchosen"
                and not _get(char, "character_creation_finished")
                and first and first.get("active")):
            return "creation"
        if room is None or _get(char, "is_ooc") or _get(char, "ooc") or _account_ooc(char):
            return "ooc"
    if not voluntary and _first_session_tutorial(char):
        return "tutorial"
    return None


def can_move_player(char, voluntary=False):
    global _blocked
    reason = blocked_reason(char, voluntary=voluntary)
    if reason:
        _blocked += 1
        return False
    return True


def deny(char, voluntary=True):
    return MESSAGES.get(blocked_reason(char, voluntary=voluntary), DEFAULT_MESSAGE)


def travel_allowed(char, voluntary=True, notify=True):
    reason = blocked_reason(char, voluntary=voluntary)
    if not reason:
        return True
    global _blocked
    _blocked += 1
    if notify and char is not None and hasattr(char, "msg"):
        char.msg(MESSAGES.get(reason, DEFAULT_MESSAGE))
    return False


def register_adaptive():
    try:
        from world import adaptive_world

        adaptive_world.register_signal(
            "protected_travel_skips",
            lambda: _blocked,
            description="Moves and summons skipped for characters in creation, first-session tutorials or OOC.",
        )
    except Exception:
        pass
