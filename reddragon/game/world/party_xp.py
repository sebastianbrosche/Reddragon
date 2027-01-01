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
    killer_xp = max(1, int(round(xp * mult)))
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
            gain = max(1, int(round(share_pool * PARTY_SHARE * mult * m_weak)))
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
