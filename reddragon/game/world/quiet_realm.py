"""Bonus kill XP when very few players are active."""

import time

MAX_ACTIVE = 3
ACTIVE_SECONDS = 600
BONUS = 1.10
ANNOUNCEMENT = 'Sovereign: "Quiet realm: +10% XP!"'

_state = {"active": 0, "boosted_kills": 0}


def active_players(now=None):
    from evennia.server.sessionhandler import SESSIONS
    now = time.time() if now is None else now
    found = {}
    for sess in SESSIONS.get_sessions():
        p = getattr(sess, "puppet", None)
        if p is None or getattr(p.db, "is_monster", False):
            continue
        last = max(
            float(getattr(sess, "cmd_last_visible", 0) or 0),
            float(getattr(sess, "conn_time", 0) or 0),
            float(getattr(p.ndb, "last_combat_time", 0) or 0),
        )
        if now - last <= ACTIVE_SECONDS:
            key = getattr(p, "pk", None) or id(p)
            found[key] = p
    return list(found.values())


def apply(killer, target, xp):
    if not xp or xp <= 0 or killer is None:
        return xp
    if target is not None and (
        target.db.fixed_xp_reward or target.db.fixed_cockroach or target.db.corpse_roach_expires_at
    ):
        return xp
    players = active_players()
    count = len(players)
    _state["active"] = count
    active = 0 < count <= MAX_ACTIVE
    party = [killer]
    try:
        from world import party_xp
        party += list(party_xp.party_for_kill(killer, target))
    except Exception:
        pass
    for p in party:
        if not active:
            p.ndb.holm_quiet_bonus = False
    if not active:
        return xp
    _state["boosted_kills"] += 1
    for p in party:
        if not p.ndb.holm_quiet_bonus:
            p.ndb.holm_quiet_bonus = True
            p.msg(ANNOUNCEMENT)
    return max(int(xp), int(round(float(xp) * BONUS)))


def register_adaptive():
    try:
        from world import adaptive_world as director
    except ImportError:
        return
    director.register_signal(
        "quiet_realm_xp",
        lambda: dict(_state),
        description="Active player count and kills receiving the low population XP bonus.",
    )
