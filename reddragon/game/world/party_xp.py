"""
Party experience (Sebastian, 29 Dec 2026).

Level 10 to 20 is when partying becomes natural: a solo player can kill a
farm animal, but goblins (about 12k XP) and the southeast swamp (10k to 20k XP
monsters) are party targets.

Before this module there was no shared party XP: only the killer got the
experience, and Party Balance (newbie_economy) only helps mixed newbie and
veteran groups.

Now, when a monster dies, every other player in the same room who is fighting
that same monster counts as a party member for the kill:
  - each of them gets a share of the kill XP (PARTY_SHARE of the killer's XP),
  - everyone in the party, the killer included, gets a modest bonus of
    PARTY_BONUS_PER_EXTRA per extra member, up to PARTY_BONUS_MAX.
A solo kill is unchanged.
"""

PARTY_SHARE = 0.50
PARTY_BONUS_PER_EXTRA = 0.10
PARTY_BONUS_MAX = 0.30


def _is_player(obj):
    """A player character: puppeted by an account, or a character typeclass."""
    if obj is None or getattr(getattr(obj, "db", None), "is_monster", False):
        return False
    if getattr(obj, "has_account", False):
        return True
    path = str(getattr(obj, "db_typeclass_path", "") or "")
    return path.endswith("characters.Character") and getattr(obj, "destination", None) is None


def weaker_kill_mult(player_level, mob_level):
    """Attenuate XP when a much stronger player kills a trivial monster."""
    pl = max(1, int(player_level or 1))
    ml = max(1, int(mob_level or 1))
    gap = pl - ml
    if gap <= 4:
        return 1.0
    if gap <= 8:
        return round(max(0.45, 1.0 - (gap - 4) * 0.12), 3)
    if gap <= 15:
        return round(max(0.15, 0.45 - (gap - 8) * 0.04), 3)
    return 0.10


def party_for_kill(killer, target):
    """Other alive players in the room in the killer's formed party OR fighting the same monster."""
    room = getattr(target, "location", None) or getattr(killer, "location", None)
    if room is None:
        return []
    killer_pid = getattr(getattr(killer, "db", None), "holm_party_id", None)
    members = []
    for obj in list(room.contents):
        if obj is killer or not _is_player(obj):
            continue
        if int(getattr(obj.db, "hp", 1) or 0) <= 0:
            continue
        same_party = bool(killer_pid is not None and getattr(getattr(obj, "db", None), "holm_party_id", None) == killer_pid)
        fighting = same_party or (getattr(obj.ndb, "combat_target", None) is target)
        if not fighting:
            fighting = target in list(getattr(obj.ndb, "engaged_mobs", None) or [])
        if not fighting:
            try:
                fighting = obj in list(getattr(target.ndb, "attackers", None) or [])
            except Exception:
                fighting = False
        if fighting:
            members.append(obj)
    return members


def party_bonus_mult(size):
    extra = max(0, int(size) - 1)
    return 1.0 + min(PARTY_BONUS_MAX, PARTY_BONUS_PER_EXTRA * extra)


def catchup_weight(player_level, top_level):
    """Bonus for a lower level party member.

    A moderate gap gives a growing bonus. A very large gap still helps, but
    the bonus shrinks, so carrying a complete beginner is less efficient.
    """
    import math
    pl = max(1, int(player_level or 1))
    top = max(pl, int(top_level or 1))
    gap = 1.0 - pl / float(top)
    # ratio based peak: gap 0.5 gives +50%; gap 0.9 gives +18%.
    return 1.0 + 2.0 * gap * (1.0 - gap)


_lever_state = {"value": 1.0}
_carried_stats = {"carried": 0, "party": 0}


def _memory_key(target):
    return str(getattr(target.db, "short_name", None) or getattr(target, "key", "") or "foe").lower()


def carried_adaptation(member, target, top_level):
    """Gradually reduce extra rewards from repeatedly being carried by the same kind of fight.

    This only trims the new catch up bonus first; repeated identical carried
    kills then reduce the carried share smoothly. Varied monsters and time
    restore it. No fixed number of kills is imposed.
    """
    import time
    lvl = max(1, int(getattr(member.db, "level", 1) or 1))
    if lvl <= 5 or top_level <= lvl:
        return 0.0
    gap = 1.0 - lvl / float(max(1, top_level))
    ml = max(1, int(getattr(target.db, "level", 1) or 1))
    # Carried when the monster is far above the recipient or trivial for the carrier.
    if gap < 0.35 or not (ml >= lvl + 5 or top_level - ml > 8):
        return 0.0
    now = time.time()
    mem = dict(getattr(member.db, "party_carry_memory", None) or {})
    elapsed = max(0.0, now - float(mem.get("at", now) or now))
    decay = 0.5 ** (elapsed / 1800.0)
    counts = {str(k): float(v) * decay for k, v in dict(mem.get("counts", {}) or {}).items()}
    key = _memory_key(target)
    # Changing targets lets the other memories fade.
    for k in list(counts):
        if k != key:
            counts[k] *= 0.85
    counts[key] = counts.get(key, 0.0) + 1.0
    counts = {k: round(v, 3) for k, v in sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:8] if v >= 0.25}
    member.db.party_carry_memory = {"at": now, "counts": counts}
    _carried_stats["carried"] += 1
    repeated = counts.get(key, 0.0)
    total = sum(counts.values())
    pressure = (repeated + 0.25 * (total - repeated)) * gap * float(_lever_state["value"])
    excess = max(0.0, pressure - 4.0)
    return excess / (excess + 16.0)


def party_weight(member, target, top_level):
    lvl = max(1, int(getattr(member.db, "level", 1) or 1))
    if lvl <= 5:
        return 1.0
    bonus = catchup_weight(lvl, top_level)
    adaptation = carried_adaptation(member, target, top_level)
    # Remove the catch up bonus first, then smoothly reduce the remaining share.
    return max(0.0, bonus * (1.0 - adaptation)) if adaptation else bonus


def _party_lever(value=None):
    if value is not None:
        _lever_state["value"] = max(0.0, min(2.0, float(value)))
    return _lever_state["value"]


def register_adaptive():
    import importlib
    try:
        director = importlib.import_module("world.adaptive_world")
    except ModuleNotFoundError as exc:
        if exc.name != "world.adaptive_world":
            raise
        return
    director.register_signal("party_carried_kills", lambda: dict(_carried_stats),
                             description="Party kills where a much stronger member carries another.")
    director.register_lever("party_carry_adaptation", _party_lever,
                            reset_handler=lambda: _lever_state.update(value=1.0),
                            description="How quickly repeated carried party kills lose value.")


ADAPTIVE_FEATURES = {
    "party_xp": {
        "signal": lambda: dict(_carried_stats),
        "lever": _party_lever,
        "description": "Adaptive response to repeated carried party kills.",
    }
}


def share_kill_xp(killer, target, xp, base_xp=None):
    """Apply the party bonus and share XP with party members.

    Returns the killer's XP after the party bonus.
    When base_xp is supplied (pre-killer-personal-multiplier XP), each mate's
    share is computed from base_xp before applying that mate's own multipliers.
    """
    from world.character_creation import rewards_allowed
    from world import extreme_classes as _dragons

    # Dragons fight as free agents: they neither give nor receive shared kill XP.
    if _dragons.is_shapeshifting_dragon(killer):
        return xp
    members = [m for m in party_for_kill(killer, target) if not _dragons.is_shapeshifting_dragon(m)]
    mob_lvl = int(getattr(getattr(target, "db", None), "level", 1) or 1)
    killer_lvl = int(getattr(getattr(killer, "db", None), "level", 1) or 1)
    k_weak = weaker_kill_mult(killer_lvl, mob_lvl)
    if k_weak < 1.0:
        xp = max(1, int(round(xp * k_weak)))
    if not members:
        return xp
    size = 1 + len(members)
    mult = party_bonus_mult(size)
    top_level = max([killer_lvl] + [int(getattr(m.db, "level", 1) or 1) for m in members])
    _carried_stats["party"] += 1
    killer_weight = party_weight(killer, target, top_level)
    killer_xp = max(1, int(round(xp * mult * killer_weight)))
    share_pool = xp if base_xp is None else base_xp
    if size > 1:
        killer.msg("Party bonus: +%d%% XP for fighting together (%d adventurers)." % (
            int(round((mult - 1.0) * 100)), size))
    for mate in members:
        try:
            if not rewards_allowed(mate):
                continue
            mate_lvl = int(getattr(getattr(mate, "db", None), "level", 1) or 1)
            m_weak = weaker_kill_mult(mate_lvl, mob_lvl)
            m_weight = party_weight(mate, target, top_level)
            # When the whole party fights a trivial monster, the strongest member
            # informs a gentle additional reduction for carried members above level 5.
            if mate_lvl > 5 and top_level > mate_lvl and top_level - mob_lvl > 4:
                carrier_weak = weaker_kill_mult(top_level, mob_lvl)
                gap = 1.0 - mate_lvl / float(max(1, top_level))
                blended = 1.0 - gap * (1.0 - carrier_weak)
                m_weak = min(m_weak, blended) if m_weak < 1.0 else min(1.0, 0.5 + 0.5 * blended)
            gain = max(1, int(round(share_pool * PARTY_SHARE * mult * m_weak * m_weight)))
            try:
                from world import races as _races

                r_mult = _races.exp_multiplier(mate)
                if r_mult != 1.0:
                    gain = max(1, int(round(gain * r_mult)))
            except Exception:
                pass
            try:
                from world import extreme_classes as _extreme

                d_mult = _extreme.dragon_xp_multiplier(mate)
                if d_mult != 1.0:
                    gain = max(1, int(round(gain * d_mult)))
            except Exception:
                pass
            if target is not None and getattr(target, "pk", None) and target.db.corpse_roach_expires_at:
                gain = max(10, min(30, gain))
            mate.db.xp = int(mate.db.xp or 0) + gain
            record_party_xp(mate, gain)
            mate.msg("Your party brings down %s. You receive %d exp." % (
                target.db.short_name or target.key, gain))
            # Informational hint is learned once the player has shared XP.
            from world import first_steps
            if "party_xp" in dict(getattr(mate.db, "first_steps_shown", None) or {}):
                from world import party_hints
                party_hints.safe(party_hints.learn, mate, ["party_xp"])
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
    return killer_xp


# ----------------------------------------------------------------------
# Party score tracking (Sebastian, 30 Dec 2026).
# Each member's XP earned while in a formed party (world/party_system.py)
# is counted from the moment they join, for the party score display.

def start_tracking(char):
    char.db.party_score_xp = 0
    char.db.party_score_active = True


def stop_tracking(char):
    char.db.party_score_active = False


def record_party_xp(char, amount):
    """Add XP to char's party score if char is in a formed party."""
    try:
        if not getattr(char.db, "party_score_active", False):
            return
        amount = int(amount or 0)
        if amount <= 0:
            return
        char.db.party_score_xp = int(char.db.party_score_xp or 0) + amount
    except Exception:
        pass


def earned(char):
    try:
        return int(char.db.party_score_xp or 0)
    except Exception:
        return 0
