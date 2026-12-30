"""
HOLM canonical party targeting (Sebastian, 30 Dec 2026).

Monster and boss attacks against a party follow the party positions:
  - Physical hits: Position 1 (the tank) takes ALL of them while alive in
    the room. If Position 1 is dead or absent, the lowest alive position
    in the room takes them.
  - Single-target spells: hit Position 1 most of the time (about 75%) and
    Position 2 sometimes (about 25%). Never Position 3 or deeper while
    Position 1 or Position 2 is alive in the room. If only one of the two
    is alive in the room, that one takes every single-target spell. If
    both are down, the lowest alive position in the room takes them.
  - Area / AoE spells: always hit every alive party member in the room.

A solo player (not in a party) is always their own target.

Accepts a character (the intended victim, whose party is looked up in
world/party_system.py), a party_system party dict, a list of members, or
an object with a .members attribute. Positions come from the party_system
record first, then db.party_position, then list order.
"""

import random

SPELL_P2_CHANCE = 0.25


# ------------------------------------------------------------------ helpers
def _alive(obj):
    if obj is None:
        return False
    db = getattr(obj, "db", None)
    hp = getattr(db, "hp", None) if db is not None else None
    if hp is None:
        hp = getattr(obj, "hp", None)
    if hp is None:
        return True
    try:
        return int(hp) > 0
    except Exception:
        return True


def _in_room(obj, room):
    if room is None:
        return True
    loc = getattr(obj, "location", None)
    if loc is None:
        # Lightweight simulation members carry no location; count them in.
        return True
    return loc == room


def _ps():
    try:
        from world import party_system
        return party_system
    except Exception:
        return None


def _is_party_dict(obj):
    return isinstance(obj, dict) and "members" in obj


def _resolve(target_or_party):
    """Return (members, positions, anchor, in_party).

    members: list of member objects (alive or not).
    positions: dict id(member) -> position int.
    anchor: the character passed in, or None.
    """
    ps = _ps()
    anchor = None
    party = None
    raw = target_or_party

    if _is_party_dict(raw):
        party = raw
    elif isinstance(raw, (list, tuple)):
        members = [m for m in raw if m is not None]
        return members, _positions_for(members, None), None, len(members) > 0
    elif hasattr(raw, "members") and not hasattr(raw, "db"):
        members = [m for m in list(raw.members) if m is not None]
        return members, _positions_for(members, None), None, len(members) > 0
    else:
        anchor = raw
        if ps is not None and raw is not None:
            try:
                party = ps.party_of(raw)
            except Exception:
                party = None
        if party is None:
            return ([raw] if raw is not None else []), {}, anchor, False

    members = []
    if ps is not None:
        try:
            members = list(ps.members_of(party))
        except Exception:
            members = []
    if not members:
        for m in list(party.get("members") or []):
            if not isinstance(m, (int, str)):
                members.append(m)
    return members, _positions_for(members, party), anchor, True


def _explicit_position(member):
    db = getattr(member, "db", None)
    pos = getattr(db, "party_position", None) if db is not None else None
    if pos is None:
        pos = getattr(member, "party_position", None)
    try:
        pos = int(pos) if pos is not None else 0
    except Exception:
        pos = 0
    return pos


def _positions_for(members, party):
    ps = _ps()
    out = {}
    for idx, m in enumerate(members):
        pos = 0
        if party is not None and ps is not None:
            try:
                pos = int(ps.position_of(party, m) or 0)
            except Exception:
                pos = 0
        if not pos:
            pos = _explicit_position(m)
        out[id(m)] = pos
    # Members with no known position fall back to list order, after known slots.
    if members and not any(out.values()):
        for idx, m in enumerate(members):
            out[id(m)] = idx + 1
    return out


def _pool(target_or_party, room):
    members, positions, anchor, in_party = _resolve(target_or_party)
    if room is None and anchor is not None:
        room = getattr(anchor, "location", None)
    alive = [m for m in members if _alive(m) and _in_room(m, room)]
    alive.sort(key=lambda m: positions.get(id(m)) or 99)
    return alive, positions, anchor, in_party


def _at(alive, positions, slot):
    for m in alive:
        if positions.get(id(m)) == slot:
            return m
    return None


# ------------------------------------------------------------------ canonical targeting
def get_physical_target(target_or_party, room=None):
    """Who takes a physical hit: the alive Position 1 member in room.

    Falls back to the lowest alive position in room when Position 1 is
    dead or absent. Solo characters are their own target.
    """
    alive, positions, anchor, in_party = _pool(target_or_party, room)
    if not in_party:
        return anchor
    if not alive:
        return None
    p1 = _at(alive, positions, 1)
    return p1 if p1 is not None else alive[0]


def get_spell_target(target_or_party, room=None, p2_chance=SPELL_P2_CHANCE, rng=None):
    """Who takes a single-target spell: Position 1 about 75%, Position 2 about 25%.

    Never Position 3+ while Position 1 or 2 is alive in room. If only one
    of them is alive in room, that one takes it. If both are down, the
    lowest alive position in room takes it. Solo characters are their own
    target.
    """
    alive, positions, anchor, in_party = _pool(target_or_party, room)
    if not in_party:
        return anchor
    if not alive:
        return None
    p1 = _at(alive, positions, 1)
    p2 = _at(alive, positions, 2)
    if p1 is not None and p2 is not None:
        r = rng if rng is not None else random
        return p2 if r.random() < float(p2_chance) else p1
    if p1 is not None:
        return p1
    if p2 is not None:
        return p2
    return alive[0]


def get_aoe_targets(target_or_party, room=None):
    """Everyone an area spell hits: all alive party members in room (solo: [target])."""
    alive, positions, anchor, in_party = _pool(target_or_party, room)
    if not in_party:
        return [anchor] if anchor is not None else []
    return list(alive)


def in_party(char):
    """True when char belongs to a HOLM party."""
    ps = _ps()
    if ps is None or char is None:
        return False
    try:
        return ps.party_of(char) is not None
    except Exception:
        return False


def physical_aggro_decision(char, mob, now=None):
    """Party-aware physical swing routing for the live combat loop.

    Returns (victim, skip), like party_system.aggro_decision, but the
    victim is get_physical_target (Position 1, or the lowest alive
    position in the room when Position 1 is dead or absent). Each monster
    lands its party swing once per round, so the victim is not hit once
    per party member.
    """
    import time

    try:
        if char is None or mob is None or not in_party(char):
            return char, False
        room = getattr(char, "location", None)
        victim = get_physical_target(char, room=room)
        if victim is None:
            return char, False
        ps = _ps()
        party = ps.party_of(char)
        now = time.time() if now is None else now
        try:
            from world import combat
            window = float(getattr(combat, "ROUND_SECONDS", 3.0)) * 0.8
        except Exception:
            window = 2.4
        marks = getattr(mob.ndb, "party_aggro", None)
        if not isinstance(marks, dict):
            marks = {}
        key = str(party.get("id"))
        last = marks.get(key)
        if last is not None and now - float(last) < window:
            return victim, True
        marks[key] = now
        mob.ndb.party_aggro = marks
        return victim, False
    except Exception:
        return char, False
