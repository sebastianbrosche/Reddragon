"""
HOLM party system (Sebastian, 30 Dec 2026).

Real adventuring parties with a leader, invites, positions and a live
party score. Position 1 is the designated TANK: monsters fighting the
party turn on the living member in position 1, even when someone else
leads the party. Positions 1 and 2 are the front row, 3 to 6 the back row.

Storage uses Evennia's own pieces:
  - one persistent DefaultScript (typeclasses.scripts.Script) holds every
    party, so parties survive reloads,
  - each member carries db.holm_party_id for quick lookup.

Party score XP is tracked per member in world/party_xp.py.
"""

import time

MAX_MEMBERS = 6
FRONT_ROW = (1, 2)
REGISTRY_KEY = "holm_party_registry"


# ------------------------------------------------------------------ storage
def _registry():
    from evennia.utils.create import create_script
    from evennia.utils.search import search_script

    found = [s for s in search_script(REGISTRY_KEY) if s.key == REGISTRY_KEY]
    if found:
        script = found[0]
    else:
        script = create_script(
            "typeclasses.scripts.Script", key=REGISTRY_KEY, persistent=True, autostart=False
        )
    if not hasattr(script.db.parties, "items"):
        script.db.parties = {}
    if script.db.next_party_id is None:
        script.db.next_party_id = 1
    return script


def _plain(value):
    from collections.abc import Mapping

    if isinstance(value, Mapping):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)) or type(value).__name__ == "_SaverList":
        return [_plain(v) for v in value]
    return value


def _all_raw():
    """Plain copies of every party, keyed by id string."""
    return {str(pid): _plain(party) for pid, party in dict(_registry().db.parties or {}).items()}


def _save_all(parties):
    # Evennia wraps stored dicts in _SaverDict, and reassigning a nested
    # structure can be skipped, so write through the attribute handler.
    reg = _registry()
    reg.attributes.add("parties", _plain(parties))


def _obj(oid):
    from evennia.objects.models import ObjectDB

    try:
        return ObjectDB.objects.filter(id=int(oid)).first()
    except Exception:
        return None


def _alive(obj):
    return obj is not None and int(getattr(obj.db, "hp", 1) or 0) > 0


def is_player(obj):
    if obj is None or getattr(getattr(obj, "db", None), "is_monster", False):
        return False
    if getattr(obj, "has_account", False):
        return True
    path = str(getattr(obj, "db_typeclass_path", "") or "")
    return path.endswith("characters.Character") and getattr(obj, "destination", None) is None


DRAGON_PARTY_LINE = "Dragons do not do parties; you can fight the same monster, just not together."


def dragon_blocked(char):
    """Every Shapeshifting Dragon, guild or form, refuses party bonds."""
    if char is None:
        return False
    from world import extreme_classes

    return extreme_classes.is_shapeshifting_dragon(char)


# ------------------------------------------------------------------ lookup
def party_of(char):
    """The party dict char belongs to, or None. Cleans stale membership."""
    pid = getattr(char.db, "holm_party_id", None)
    if pid is None:
        return None
    party = _all_raw().get(str(pid))
    if not party or char.id not in [int(m) for m in party.get("members", [])]:
        char.db.holm_party_id = None
        return None
    return party


def members_of(party):
    out = []
    for oid in list((party or {}).get("members", [])):
        obj = _obj(oid)
        if obj is not None:
            out.append(obj)
    return out


def leader_of(party):
    return _obj(party.get("leader")) if party else None


def position_of(party, char):
    try:
        return int((party.get("positions") or {}).get(str(char.id), 0) or 0)
    except Exception:
        return 0


def row_of(position):
    return "front" if int(position or 0) in FRONT_ROW else "back"


def tank_of(party, room=None, alive_only=True):
    """The member in position 1 (the tank), optionally only if alive and in room."""
    if not party:
        return None
    for m in members_of(party):
        if position_of(party, m) == 1:
            if alive_only and not _alive(m):
                return None
            if room is not None and m.location != room:
                return None
            return m
    return None


def find_party(text):
    """Find a party by its name or by its leader's name (prefix ok)."""
    text = (text or "").strip().lower()
    if not text:
        return None
    parties = list(_all_raw().values())
    for p in parties:
        if str(p.get("name", "")).lower() == text:
            return p
    for p in parties:
        lead = leader_of(p)
        if lead is not None and lead.key.lower() == text:
            return p
    hits = []
    for p in parties:
        lead = leader_of(p)
        if str(p.get("name", "")).lower().startswith(text) or (
            lead is not None and lead.key.lower().startswith(text)
        ):
            hits.append(p)
    return hits[0] if len(hits) == 1 else None


def find_player(name):
    from evennia.objects.models import ObjectDB

    name = (name or "").strip().lower()
    if not name:
        return None
    chars = [o for o in ObjectDB.objects.all() if is_player(o)]
    exact = [o for o in chars if o.key.lower() == name]
    if exact:
        return exact[0]
    pre = [o for o in chars if o.key.lower().startswith(name)]
    return pre[0] if len(pre) == 1 else None


def average_level(party):
    ms = members_of(party)
    if not ms:
        return 0
    return sum(max(1, int(getattr(m.db, "level", 1) or 1)) for m in ms) / float(len(ms))


# ------------------------------------------------------------------ actions
def _free_position(party):
    used = set(int(v) for v in (party.get("positions") or {}).values())
    for slot in range(1, MAX_MEMBERS + 1):
        if slot not in used:
            return slot
    return None


def _store(party):
    parties = _all_raw()
    parties[str(party["id"])] = party
    _save_all(parties)


def create_party(leader, name=None, open_party=True):
    if dragon_blocked(leader):
        return None, DRAGON_PARTY_LINE
    if party_of(leader):
        return None, "You are already in a party. Leave it first."
    reg = _registry()
    pid = int(reg.db.next_party_id or 1)
    reg.db.next_party_id = pid + 1
    name = (name or "").strip() or ("%s's party" % leader.key)
    party = {
        "id": pid,
        "name": name[:30],
        "leader": leader.id,
        "members": [leader.id],
        "positions": {str(leader.id): 1},
        "open": bool(open_party),
        "invites": [],
        "created": time.time(),
    }
    _store(party)
    leader.db.holm_party_id = pid
    from world import party_xp

    party_xp.start_tracking(leader)
    from world import party_hints

    leader.db.party_hints_started = True
    party_hints.safe(party_hints.welcome, leader, "create")
    return party, "You form %s. You lead it and hold position 1, the tank slot." % party["name"]


def invite(leader, target):
    if dragon_blocked(leader):
        return False, DRAGON_PARTY_LINE
    party = party_of(leader)
    if not party:
        return False, "You are not in a party. Use: party create [name]"
    if int(party["leader"]) != leader.id:
        return False, "Only the party leader can invite."
    if target is None or not is_player(target):
        return False, "No such adventurer."
    if target is leader:
        return False, "You are already in your own party."
    if dragon_blocked(target):
        return False, "%s is a dragon, and dragons decline invitations to parties." % target.key
    if party_of(target):
        return False, "%s is already in a party." % target.key
    if len(party["members"]) >= MAX_MEMBERS:
        return False, "Your party is full (%d members)." % MAX_MEMBERS
    invites = [int(i) for i in party.get("invites", [])]
    if target.id not in invites:
        invites.append(target.id)
    party["invites"] = invites
    _store(party)
    target.msg("%s invites you to %s. Type: party join %s" % (leader.key, party["name"], leader.key))
    return True, "You invite %s to %s." % (target.key, party["name"])


def _add_member(party, char):
    if dragon_blocked(char):
        raise ValueError(DRAGON_PARTY_LINE)
    slot = _free_position(party)
    party["members"] = [int(m) for m in party["members"]] + [char.id]
    positions = dict(party.get("positions") or {})
    positions[str(char.id)] = slot
    party["positions"] = positions
    party["invites"] = [int(i) for i in party.get("invites", []) if int(i) != char.id]
    _store(party)
    char.db.holm_party_id = party["id"]
    from world import party_xp

    party_xp.start_tracking(char)
    return slot


def join_party(char, text):
    if dragon_blocked(char):
        return False, DRAGON_PARTY_LINE
    if party_of(char):
        return False, "You are already in a party. Leave it first."
    party = find_party(text)
    if not party:
        # Maybe an invite from that leader is pending under another spelling.
        return False, "No party or leader called '%s'. See: all parties" % (text or "")
    if len(party["members"]) >= MAX_MEMBERS:
        return False, "%s is full." % party["name"]
    invited = char.id in [int(i) for i in party.get("invites", [])]
    if not party.get("open", True) and not invited:
        return False, "%s is invite only. Ask the leader for an invite." % party["name"]
    slot = _add_member(party, char)
    from world import party_hints

    char.db.party_hints_started = True
    party_hints.safe(party_hints.welcome, char, "join")
    for m in members_of(party):
        if m is not char:
            m.msg("%s joins %s in position %d." % (char.key, party["name"], slot))
    return True, "You join %s in position %d (%s row)." % (party["name"], slot, row_of(slot))


def _remove_member(party, char):
    party["members"] = [int(m) for m in party["members"] if int(m) != char.id]
    positions = dict(party.get("positions") or {})
    positions.pop(str(char.id), None)
    party["positions"] = positions
    char.db.holm_party_id = None
    from world import party_xp

    party_xp.stop_tracking(char)
    char.db.party_follow = None
    from world import party_social

    if party.get("has_channel"):
        party_social.member_left(party["id"], char)


def _disband(party, reason="The party disbands."):
    for m in members_of(party):
        m.db.holm_party_id = None
        m.db.party_follow = None
        m.msg(reason)
    if party.get("has_channel"):
        from world import party_social

        party_social.member_left(party["id"], ended=True)
    parties = _all_raw()
    parties.pop(str(party["id"]), None)
    _save_all(parties)


def leave_party(char):
    party = party_of(char)
    if not party:
        return False, "You are not in a party."
    was_leader = int(party["leader"]) == char.id
    _remove_member(party, char)
    if not party["members"]:
        if party.get("has_channel"):
            from world import party_social

            party_social.member_left(party["id"], ended=True)
        parties = _all_raw()
        parties.pop(str(party["id"]), None)
        _save_all(parties)
        return True, "You leave %s. The party breaks up." % party["name"]
    if was_leader:
        party["leader"] = int(party["members"][0])
        new_leader = _obj(party["leader"])
        for m in members_of(party):
            m.msg("%s leaves. %s now leads %s." % (
                char.key, new_leader.key if new_leader else "Someone", party["name"]))
    else:
        for m in members_of(party):
            m.msg("%s leaves %s." % (char.key, party["name"]))
    _store(party)
    return True, "You leave %s." % party["name"]


def kick(leader, target):
    party = party_of(leader)
    if not party:
        return False, "You are not in a party."
    if int(party["leader"]) != leader.id:
        return False, "Only the party leader can kick."
    if target is None or target.id not in [int(m) for m in party["members"]]:
        return False, "That adventurer is not in your party."
    if target is leader:
        return False, "You cannot kick yourself. Use: party leave"
    _remove_member(party, target)
    _store(party)
    target.msg("You are removed from %s." % party["name"])
    for m in members_of(party):
        m.msg("%s is removed from %s." % (target.key, party["name"]))
    return True, None


def disband(leader):
    party = party_of(leader)
    if not party:
        return False, "You are not in a party."
    if int(party["leader"]) != leader.id:
        return False, "Only the party leader can disband the party."
    _disband(party, "%s disbands %s." % (leader.key, party["name"]))
    return True, None


def set_open(leader, is_open):
    party = party_of(leader)
    if not party:
        return False, "You are not in a party."
    if int(party["leader"]) != leader.id:
        return False, "Only the party leader can change this."
    party["open"] = bool(is_open)
    _store(party)
    return True, "%s is now %s." % (party["name"], "open to all" if is_open else "invite only")


def set_position(caller, target, slot):
    party = party_of(caller)
    if not party:
        return False, "You are not in a party."
    if int(party["leader"]) != caller.id:
        return False, "Only the party leader sets positions."
    try:
        slot = int(slot)
    except Exception:
        return False, "Position must be a number from 1 to %d." % MAX_MEMBERS
    if slot < 1 or slot > MAX_MEMBERS:
        return False, "Position must be a number from 1 to %d." % MAX_MEMBERS
    if target is None or target.id not in [int(m) for m in party["members"]]:
        return False, "That adventurer is not in your party."
    positions = dict(party.get("positions") or {})
    old = int(positions.get(str(target.id), 0) or 0)
    swap = None
    for oid, pos in positions.items():
        if int(pos) == slot and int(oid) != target.id:
            swap = oid
    if swap is not None:
        positions[swap] = old or _free_position(party) or old
    positions[str(target.id)] = slot
    party["positions"] = positions
    _store(party)
    role = " (tank)" if slot == 1 else ""
    for m in members_of(party):
        m.msg("%s takes position %d%s, %s row." % (target.key, slot, role, row_of(slot)))
    return True, None


def on_character_leave(char):
    """Optional cleanup hook: a deleted character drops out of its party."""
    try:
        if party_of(char):
            leave_party(char)
    except Exception:
        pass


def prune_stale_parties():
    """Remove orphaned parties left behind by deleted characters.

    A party is stale when none of its members exist any more (the raid
    sims deleted their temporary characters and left 'Leader: ?' rows).
    If the leader is gone but members remain, the first living member
    takes over as leader. Returns the list of removed party names.
    """
    parties = _all_raw()
    removed = []
    changed = False
    for pid, party in list(parties.items()):
        if not isinstance(party, dict):
            parties.pop(pid, None)
            removed.append(str(pid))
            changed = True
            continue
        member_ids = []
        for m in list(party.get("members", []) or []):
            try:
                member_ids.append(int(m))
            except Exception:
                pass
        live = [oid for oid in member_ids if _obj(oid) is not None]
        if not live:
            parties.pop(pid, None)
            removed.append(str(party.get("name", pid)))
            changed = True
            continue
        if live != member_ids:
            party["members"] = live
            positions = dict(party.get("positions") or {})
            party["positions"] = {k: v for k, v in positions.items() if str(k) in [str(i) for i in live]}
            changed = True
        try:
            leader_id = int(party.get("leader"))
        except Exception:
            leader_id = None
        if leader_id not in live:
            party["leader"] = live[0]
            changed = True
        for oid in live:
            obj = _obj(oid)
            if obj is not None and str(getattr(obj.db, "holm_party_id", None)) != str(pid):
                try:
                    obj.db.holm_party_id = party.get("id", pid)
                except Exception:
                    pass
    if changed:
        _save_all(parties)
    return removed


# ------------------------------------------------------------------ display
def _bar(cur, mx, width=8):
    mx = max(1, int(mx or 1))
    cur = max(0, min(mx, int(cur or 0)))
    fill = int(round(width * cur / float(mx)))
    return "[" + "#" * fill + "." * (width - fill) + "]"


def list_parties_text():
    try:
        prune_stale_parties()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    parties = sorted(_all_raw().values(), key=lambda p: int(p.get("id", 0)))
    if not parties:
        return "No parties are formed right now.\nStart one with: party create [name]"
    lines = ["Parties in HOLM:"]
    for p in parties:
        lead = leader_of(p)
        tank = tank_of(p, alive_only=False)
        lines.append("%s" % p.get("name", "party"))
        lines.append("  Leader: %s" % (lead.key if lead else "?"))
        lines.append("  Tank: %s" % (tank.key if tank else "none"))
        lines.append("  Members: %d/%d, avg level %.0f" % (
            len(p.get("members", [])), MAX_MEMBERS, average_level(p)))
        lines.append("  %s" % ("Open" if p.get("open", True) else "Invite only"))
    lines.append("Join with: party join <leader or party>")
    return "\n".join(lines)


def score_text(char):
    from world import party_xp

    party = party_of(char)
    if not party:
        return "You are not in a party. See: all parties"
    lead = leader_of(party)
    lines = ["%s (%s)" % (party["name"], "open" if party.get("open", True) else "invite only")]
    lines.append("Leader: %s" % (lead.key if lead else "?"))
    total = 0
    rows = sorted(members_of(party), key=lambda m: position_of(party, m) or 99)
    for m in rows:
        pos = position_of(party, m)
        guilds = list(getattr(m.db, "main_guilds", None) or [])
        guild = guilds[0] if guilds else (getattr(m.db, "char_class", None) or "Adventurer")
        earned = party_xp.earned(m)
        total += earned
        tag = " tank" if pos == 1 else ""
        lines.append("%d%s %s, %s" % (pos, tag, m.key, guild))
        from world import combat
        condition, color = combat._combat_condition(m)
        lines.append("[%s]: %s%s.|n" % (str(m.key).replace("|", ""), color, combat.CONDITION_REPORTS[condition]))
        lines.append("  HP %s %d/%d" % (
            _bar(m.db.hp, m.db.max_hp), max(0, int(m.db.hp or 0)), int(m.db.max_hp or 0)))
        lines.append("  SP %s %d/%d" % (
            _bar(getattr(m.db, "sp", 0), getattr(m.db, "max_sp", 0) or 1),
            max(0, int(getattr(m.db, "sp", 0) or 0)), int(getattr(m.db, "max_sp", 0) or 0)))
        lines.append("  Party XP: %d" % earned)
    lines.append("Party total XP: %d" % total)
    return "\n".join(lines)


# ------------------------------------------------------------------ tank aggro
def aggro_decision(char, mob, now=None):
    """Decide who a monster's swing lands on in party combat.

    Returns (victim, skip).
      victim: the character who takes the monster's attack.
      skip: True when this monster already swung at the party tank during
            this round, so this member is not hit again.

    A monster fighting a party swings once per round at the living tank in
    position 1 if the tank is in the room. Each party member runs their own
    3 second combat loop, so without this the tank would be hit once per
    member every round.
    """
    try:
        party = party_of(char)
        if not party or mob is None:
            return char, False
        room = char.location
        tank = tank_of(party, room=room, alive_only=True)
        if tank is None:
            return char, False
        now = time.time() if now is None else now
        from world import combat

        window = float(getattr(combat, "ROUND_SECONDS", 3.0)) * 0.8
        marks = getattr(mob.ndb, "party_aggro", None)
        if not isinstance(marks, dict):
            marks = {}
        last = marks.get(str(party["id"]))
        if last is not None and now - float(last) < window:
            # The tank already took this monster's swing this round.
            return tank, True
        marks[str(party["id"])] = now
        mob.ndb.party_aggro = marks
        return tank, False
    except Exception:
        return char, False
