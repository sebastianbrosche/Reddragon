"""
Tiered room-lock and escape system for HOLM equipment monsters and bosses.

Prevents dip-in-and-kite cheese against equipment mobs and raid guardians:
  - "none": normal mobs, free directional movement and recall.
  - "engaged": mid-tier equipment mobs (50k to 499k XP). Blocks casual
    directional walkout while the mob is alive in the room and engaged (or
    aggroed on the room). Using 'flee' rolls a moderated breakout check
    (~55% to 70% scaled by DEX and escape/evasion mastery); failing leaves
    the mover in the room and gives the mob a free punish strike.
  - "sealed": tough equipment bosses, hidden lair guardians, and L50+ /
    500k+ XP eq monsters. Blocks directional walkout AND casual recall or
    teleport while the boss is alive. Escaping via 'flee' is only possible
    sometimes (~20% to 35% base breakout chance, rising slightly during
    stun/channeling windows or with high DEX/escape mastery); failing
    triggers a punishing cleave or snare. Killing the locking mob(s)
    immediately releases the room lock.

Color rule: flavor lines stay plain uncolored text; warning color is reserved
for actual lock and block alerts. Zero em dashes or en dashes.
"""

from __future__ import annotations

import random
import time
from typing import Any, Dict, List, Optional, Tuple

LOCK_NONE = "none"
LOCK_ENGAGED = "engaged"
LOCK_SEALED = "sealed"
VALID_TIERS = (LOCK_NONE, LOCK_ENGAGED, LOCK_SEALED)

_TIER_RANK = {
    LOCK_NONE: 0,
    LOCK_ENGAGED: 1,
    LOCK_SEALED: 2,
}

# Breakout probability tuning constants
ENGAGED_BASE_CHANCE = 0.55
ENGAGED_MIN_CHANCE = 0.45
ENGAGED_MAX_CHANCE = 0.80

SEALED_BASE_CHANCE = 0.22
SEALED_MIN_CHANCE = 0.15
SEALED_MAX_CHANCE = 0.45

STUN_WINDOW_BONUS_ENGAGED = 0.10
STUN_WINDOW_BONUS_SEALED = 0.12

# ---------------------------------------------------------------------------
# Prose pools (40 lines total; plain uncolored flavor, warning color only on
# actual lock/block alerts; zero em or en dashes).
# ---------------------------------------------------------------------------

LOCK_ACTIVATION_LINES: Tuple[str, ...] = (
    "{mob} shifts across the threshold, cutting off the easy line back to the door.",
    "The stonework groans as {mob} claims the room; nobody leaves on a casual stroll.",
    "{mob} settles its weight between you and the exit, eyes fixed on your ankles.",
    "Air thickens around the doorway as {mob} locks the room down.",
    "{mob} plants itself in the choke point. Walking out is off the table.",
    "A heavy pressure seals the exits behind you while {mob} still breathes.",
)

BLOCKED_WALKOUT_ENGAGED_LINES: Tuple[str, ...] = (
    "{mob} steps into your path and forces you back into the room. Use 'flee' to break out.",
    "You try to sidestep past {mob}, but it crowds the exit and keeps you pinned. Try 'flee'.",
    "{mob} cuts off your angle to the doorway; you will have to 'flee' to force a gap.",
    "No easy walkout here: {mob} stays glued to your shoulder and herds you back inside. Use 'flee'.",
    "{mob} snaps at your heels the moment you turn toward the exit. Break off with 'flee'.",
    "You edge toward the threshold, and {mob} slams the lane shut. Only 'flee' will get you past.",
)

BLOCKED_WALKOUT_SEALED_LINES: Tuple[str, ...] = (
    "{mob} seals the chamber; the exits refuse to yield while it stands. Only a lucky 'flee' might slip through.",
    "You throw your shoulder toward the doorway, but {mob}'s presence holds the room shut. Try 'flee' if you dare.",
    "The threshold feels like wet iron under {mob}'s glare. Casual exit is impossible; 'flee' is your only slim shot.",
    "{mob} dominates every line out of the room. You cannot walk out; only 'flee' offers a narrow chance.",
    "Every step toward the exit bends back toward {mob}. You are locked in unless 'flee' breaks the hold.",
    "The exits stand choked behind {mob}'s killing ground. Walking away will not work; try 'flee' at your own risk.",
)

BLOCKED_RECALL_LINES: Tuple[str, ...] = (
    "{mob}'s ward crushes the spatial weave before it can form. Recall is sealed while it lives.",
    "Your teleport tether snaps taut and breaks against {mob}'s dominion over this chamber.",
    "The room refuses to let you fold space out of {mob}'s reach. Kill it or risk 'flee'.",
    "Arcane light sputters and dies on your fingertips; {mob} has anchored this room shut.",
    "No portal opens here while {mob} breathes. The chamber holds you fast.",
    "A cold undertow swallows your recall attempt. {mob} does not allow clean exits.",
)

FAILED_ESCAPE_LINES: Tuple[str, ...] = (
    "You lunge for the gap, but {mob} reads the feint and hooks you back into the room!",
    "Your boot slips on the stone as {mob} slams the exit shut and punishes the opening!",
    "{mob} catches you mid-stride, whips you off balance, and drives a punishing blow home!",
    "You almost clear the threshold before {mob} yanks you back with a brutal cleave!",
    "The lane collapses a heartbeat too soon; {mob} clips your flank and keeps you trapped!",
    "{mob} anticipates the bolt, cuts your angle dead, and answers with a heavy strike!",
    "You scramble toward the doorway, only for {mob} to snare your retreat and smash you back!",
    "No gap opens. {mob} steps through your guard and makes you pay for turning your back!",
)

NARROW_BREAKOUT_LINES: Tuple[str, ...] = (
    "You duck under {mob}'s reach, scrape past the jamb, and tear free of the room!",
    "A half-second opening appears in {mob}'s guard; you throw yourself through it and break loose!",
    "You roll low past {mob}'s swing, catch the doorway by the knuckles, and scramble clear!",
    "Smoke, dust, and sheer nerve carry you past {mob} before the exit slams shut again!",
    "You bait {mob} half a step left, cut hard right, and slip out of the chamber!",
    "Your heel catches the threshold just ahead of {mob}'s lunge; you barely make it out!",
    "You feint inward, pivot off the wall, and squeeze past {mob} into the open!",
    "Against the odds, you wrench free of {mob}'s hold and bolt out of the room!",
)

LOCK_RELEASE_LINES: Tuple[str, ...] = (
    "The weight lifts from the exits; the way out is open again.",
    "With the guardian down, the pressure sealing the chamber breaks.",
    "The doorways stand clear once more.",
)


def _mob_name(mob: Any) -> str:
    if mob is None:
        return "the guardian"
    if hasattr(mob, "tier_name"):
        try:
            name = mob.tier_name()
            if name:
                return str(name)
        except Exception:
            pass
    return str(getattr(mob, "key", None) or "the guardian")


def _pick(pool: Tuple[str, ...], rng: Optional[random.Random] = None) -> str:
    r = rng or random
    return r.choice(pool)


def tier_for_boss(
    xp: int,
    level: int = 1,
    is_equipment_mob: bool = False,
    is_boss: bool = False,
) -> str:
    """Derive the canonical room_lock tier from boss XP and level metadata."""
    xp_val = int(xp or 0)
    lv_val = int(level or 1)
    if xp_val >= 500_000:
        return LOCK_SEALED
    if (is_equipment_mob or is_boss) and lv_val >= 50:
        return LOCK_SEALED
    if (is_equipment_mob or is_boss) and xp_val >= 50_000:
        return LOCK_ENGAGED
    return LOCK_NONE


def apply_boss_room_lock(mob: Any, tier: Optional[str] = None) -> str:
    """Tag a monster with its room_lock tier (explicit or derived from metadata)."""
    if mob is None:
        return LOCK_NONE
    if tier is None:
        resolved = tier_for_boss(
            xp=int(getattr(mob.db, "xp_reward", 0) or 0),
            level=int(getattr(mob.db, "level", 1) or 1),
            is_equipment_mob=bool(getattr(mob.db, "is_equipment_mob", False)),
            is_boss=bool(getattr(mob.db, "is_boss", False)),
        )
    else:
        norm = str(tier).strip().lower()
        resolved = norm if norm in VALID_TIERS else LOCK_NONE
    mob.db.room_lock = resolved
    return resolved


CORPSE_RECOVERY_GRACE_SECONDS = 10.0


def _is_dead_or_ghost(mover: Any) -> bool:
    """Return True if mover is dead, in Hell, or in ghost state."""
    if mover is None:
        return False
    for flag in ("is_dead", "is_ghost", "ghost", "in_hell"):
        if bool(getattr(mover.db, flag, False)) or bool(getattr(mover.ndb, flag, False)):
            return True
    try:
        hp = getattr(mover.db, "hp", None)
        if hp is not None and int(hp) <= 0:
            return True
    except Exception:
        pass
    return False


def _has_own_corpse_in_room(mover: Any, room: Any) -> bool:
    """Return True if mover's own corpse is lying in room."""
    if mover is None or room is None:
        return False
    m_key = str(getattr(mover, "key", "") or "").strip().lower()
    m_id = getattr(mover, "id", None)
    for obj in getattr(room, "contents", None) or []:
        if obj is mover:
            continue
        owner_id = getattr(getattr(obj, "db", None), "corpse_owner_id", None)
        if m_id is not None and owner_id is not None and owner_id == m_id:
            return True
        owner = str(getattr(getattr(obj, "db", None), "corpse_owner", "") or "").strip().lower()
        if m_key and owner and owner == m_key:
            return True
        okey = str(getattr(obj, "key", "") or "").strip().lower()
        if m_key and (okey == f"corpse of {m_key}" or okey == f"the corpse of {m_key}"):
            return True
    return False


def grant_unengaged_grace(mover: Any, room: Any, seconds: float = CORPSE_RECOVERY_GRACE_SECONDS) -> None:
    """Grant a brief unengaged entry / corpse-recovery grace window in room."""
    if mover is None or room is None:
        return
    try:
        mover.ndb.room_lock_grace_room = room
        mover.ndb.room_lock_grace_until = time.time() + max(0.0, float(seconds))
    except Exception:
        pass


def _is_mover_engaged_with_lockers(mover: Any, lockers: List[Any]) -> bool:
    if mover is None or not lockers:
        return False
    ct = getattr(mover.ndb, "combat_target", None)
    if ct in lockers:
        return True
    engaged = getattr(mover.ndb, "engaged_mobs", None) or []
    for mob in lockers:
        if mob in engaged:
            return True
        if getattr(mob.ndb, "combat_target", None) is mover:
            return True
    return False


def _has_corpse_or_entry_grace(mover: Any, room: Any, lockers: List[Any]) -> bool:
    """Allow brief corpse recovery or unengaged entry before pulling a boss."""
    if mover is None or room is None or _is_mover_engaged_with_lockers(mover, lockers):
        return False
    if _has_own_corpse_in_room(mover, room):
        return True
    try:
        grace_room = getattr(mover.ndb, "room_lock_grace_room", None)
        grace_until = float(getattr(mover.ndb, "room_lock_grace_until", 0.0) or 0.0)
        if grace_room is room and time.time() < grace_until:
            return True
    except Exception:
        pass
    return False


def _bypasses_room_lock(mover: Any) -> bool:
    """Return True if mover should bypass room locks (monsters, dead/ghosts, staff)."""
    if mover is None:
        return True
    if bool(getattr(mover.db, "is_monster", False)):
        return True
    if _is_dead_or_ghost(mover):
        return True
    if bool(getattr(mover.ndb, "force_room_lock_test", False)):
        return False
    if bool(getattr(mover, "is_superuser", False)):
        return True
    acct = getattr(mover, "account", None)
    if acct is not None and bool(getattr(acct, "is_superuser", False)):
        return True
    if hasattr(mover, "check_permstring"):
        try:
            if (
                mover.check_permstring("Developer")
                or mover.check_permstring("Admin")
                or mover.check_permstring("Builder")
            ):
                return True
        except Exception:
            pass
    return False


def _is_living_mob(obj: Any) -> bool:
    if obj is None:
        return False
    if not bool(getattr(obj.db, "is_monster", False)):
        return False
    if getattr(obj, "location", None) is None:
        return False
    try:
        return int(obj.db.hp or 0) > 0
    except Exception:
        return False


def _mob_lock_tier(mob: Any) -> str:
    raw = getattr(mob.db, "room_lock", None)
    if raw is not None:
        norm = str(raw).strip().lower()
        if norm in VALID_TIERS:
            return norm
    if bool(getattr(mob.db, "is_equipment_mob", False)) or bool(getattr(mob.db, "is_boss", False)):
        return tier_for_boss(
            xp=int(getattr(mob.db, "xp_reward", 0) or 0),
            level=int(getattr(mob.db, "level", 1) or 1),
            is_equipment_mob=bool(getattr(mob.db, "is_equipment_mob", False)),
            is_boss=bool(getattr(mob.db, "is_boss", False)),
        )
    return LOCK_NONE


def _is_mob_engaged_or_aggro(mob: Any, mover: Any, room: Any) -> bool:
    """Return True if an 'engaged'-tier mob is actively engaged or aggroed on the room."""
    if mover is not None:
        if getattr(mover.ndb, "combat_target", None) is mob:
            return True
        engaged = getattr(mover.ndb, "engaged_mobs", None) or []
        if mob in engaged:
            return True
        if getattr(mob.ndb, "combat_target", None) is mover:
            return True
    if bool(getattr(mob.ndb, "aggroed_room", False)):
        return True
    if bool(getattr(mob.db, "aggressive", False)) or bool(getattr(mob.db, "aggro_on_enter", False)):
        return True
    # Also treat a wounded boss/eq-mob in the room as actively engaged in combat.
    try:
        hp = int(mob.db.hp or 0)
        max_hp = int(mob.db.max_hp or 0)
        if max_hp > 0 and hp < max_hp:
            return True
    except Exception:
        pass
    # Check if any player in the room is fighting this mob.
    if room is not None:
        for occupant in getattr(room, "contents", None) or []:
            if occupant is mob or bool(getattr(occupant.db, "is_monster", False)):
                continue
            if getattr(occupant.ndb, "combat_target", None) is mob:
                return True
            if mob in (getattr(occupant.ndb, "engaged_mobs", None) or []):
                return True
    return False


def get_room_lock_state(room: Any, mover: Any = None) -> Dict[str, Any]:
    """Inspect room for living equipment mobs / bosses enforcing a room lock."""
    bypassed = _bypasses_room_lock(mover) if mover is not None else False
    if room is None:
        return {
            "locked": False,
            "tier": LOCK_NONE,
            "lockers": [],
            "primary_locker": None,
            "blocks_walk": False,
            "blocks_recall": False,
            "bypassed": bypassed,
        }

    lockers: List[Tuple[int, int, int, Any]] = []
    for obj in getattr(room, "contents", None) or []:
        if not _is_living_mob(obj):
            continue
        tier = _mob_lock_tier(obj)
        if tier == LOCK_NONE:
            continue
        if tier == LOCK_ENGAGED and not _is_mob_engaged_or_aggro(obj, mover, room):
            continue
        rank = _TIER_RANK[tier]
        xp = int(getattr(obj.db, "xp_reward", 0) or 0)
        lv = int(getattr(obj.db, "level", 1) or 1)
        lockers.append((rank, xp, lv, obj))

    if not lockers:
        return {
            "locked": False,
            "tier": LOCK_NONE,
            "lockers": [],
            "primary_locker": None,
            "blocks_walk": False,
            "blocks_recall": False,
            "bypassed": bypassed,
        }

    lockers.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    top_rank = lockers[0][0]
    top_tier = LOCK_SEALED if top_rank >= _TIER_RANK[LOCK_SEALED] else LOCK_ENGAGED
    mob_list = [item[3] for item in lockers]
    primary = mob_list[0]

    effective_bypass = bypassed or _has_corpse_or_entry_grace(mover, room, mob_list)

    return {
        "locked": not effective_bypass,
        "tier": top_tier,
        "lockers": mob_list,
        "primary_locker": primary,
        "blocks_walk": (not effective_bypass) and top_tier in (LOCK_ENGAGED, LOCK_SEALED),
        "blocks_recall": (not effective_bypass) and top_tier == LOCK_SEALED,
        "bypassed": effective_bypass,
    }


def can_walk_out(mover: Any, room: Any = None, rng: Optional[random.Random] = None) -> Tuple[bool, str]:
    """Return (allowed, message) for casual directional walkout."""
    loc = room if room is not None else getattr(mover, "location", None)
    state = get_room_lock_state(loc, mover)
    if state["bypassed"] or not state["blocks_walk"]:
        return True, ""
    mob_name = _mob_name(state["primary_locker"])
    if state["tier"] == LOCK_SEALED:
        alert = "|r[ROOM SEALED]|n"
        flavor = _pick(BLOCKED_WALKOUT_SEALED_LINES, rng).format(mob=mob_name)
    else:
        alert = "|y[ROOM LOCKED]|n"
        flavor = _pick(BLOCKED_WALKOUT_ENGAGED_LINES, rng).format(mob=mob_name)
    return False, f"{alert} {flavor}"


def can_recall_out(mover: Any, room: Any = None, rng: Optional[random.Random] = None) -> Tuple[bool, str]:
    """Return (allowed, message) for warp, lodestone, guild portal, or recall spells."""
    from world import travel_eligibility

    reason = travel_eligibility.blocked_reason(mover, voluntary=True)
    if reason:
        return False, travel_eligibility.MESSAGES.get(reason, travel_eligibility.DEFAULT_MESSAGE)
    loc = room if room is not None else getattr(mover, "location", None)
    state = get_room_lock_state(loc, mover)
    if state["bypassed"] or not state["blocks_recall"]:
        return True, ""
    mob_name = _mob_name(state["primary_locker"])
    alert = "|r[RECALL SEALED]|n"
    flavor = _pick(BLOCKED_RECALL_LINES, rng).format(mob=mob_name)
    return False, f"{alert} {flavor}"


def _mover_dex(mover: Any) -> int:
    try:
        from world import stat_engine

        val = stat_engine.effective_stat(mover, "dex")
        if val is not None:
            return int(val)
    except Exception:
        pass
    try:
        return int(getattr(mover.db, "dex", 10) or 10)
    except Exception:
        return 10


def _mover_escape_skill(mover: Any) -> float:
    skills = getattr(mover.db, "skills", None) or {}
    if not isinstance(skills, dict):
        return 0.0
    best = 0.0
    for key in ("escape", "evasion", "dodge", "tumble", "shadowstep"):
        val = skills.get(key)
        if val is not None:
            try:
                best = max(best, float(val))
            except Exception:
                pass
    return max(0.0, min(100.0, best))


def _mob_in_escape_window(mob: Any) -> bool:
    """Return True if mob is briefly stunned, channeling, telegraphing, or off-balance."""
    if mob is None:
        return False
    now = time.time()
    for attr in ("stunned_until", "channel_until", "off_balance_until"):
        ts = getattr(mob.ndb, attr, None)
        if ts is not None:
            try:
                if float(ts) > now:
                    return True
            except Exception:
                pass
    for flag in ("stunned", "channeling", "telegraphing", "off_balance"):
        if bool(getattr(mob.ndb, flag, False)):
            return True
    return False


def compute_breakout_chance(mover: Any, state: Dict[str, Any]) -> float:
    """Compute probability (0..1) of breaking out of a locked room via 'flee'."""
    tier = state.get("tier", LOCK_NONE)
    if tier == LOCK_NONE or state.get("bypassed"):
        return 1.0

    dex = _mover_dex(mover)
    skill_pct = _mover_escape_skill(mover)
    locker = state.get("primary_locker")
    window = _mob_in_escape_window(locker)

    if tier == LOCK_ENGAGED:
        dex_bonus = max(-0.05, min(0.10, (dex - 10) * 0.004))
        skill_bonus = (skill_pct / 100.0) * 0.08
        win_bonus = STUN_WINDOW_BONUS_ENGAGED if window else 0.0
        chance = ENGAGED_BASE_CHANCE + dex_bonus + skill_bonus + win_bonus
        return max(ENGAGED_MIN_CHANCE, min(ENGAGED_MAX_CHANCE, chance))

    # LOCK_SEALED
    dex_bonus = max(-0.04, min(0.08, (dex - 10) * 0.003))
    skill_bonus = (skill_pct / 100.0) * 0.07
    win_bonus = STUN_WINDOW_BONUS_SEALED if window else 0.0
    chance = SEALED_BASE_CHANCE + dex_bonus + skill_bonus + win_bonus
    return max(SEALED_MIN_CHANCE, min(SEALED_MAX_CHANCE, chance))


def _apply_punish_strike(mover: Any, locker: Any, tier: str, rng: random.Random) -> int:
    """Apply a free punish hit from the locking mob when a flee breakout fails."""
    if mover is None or locker is None:
        return 0
    level = int(getattr(locker.db, "level", 10) or 10)
    dmin = getattr(locker.db, "damage_min", None)
    if dmin is None:
        dmin = getattr(locker.db, "dmg_min", None)
    dmax = getattr(locker.db, "damage_max", None)
    if dmax is None:
        dmax = getattr(locker.db, "dmg_max", None)

    lo = int(dmin) if dmin is not None else max(6, level * 2)
    hi = int(dmax) if dmax is not None else max(lo + 4, level * 3)
    if hi < lo:
        hi = lo

    raw = rng.randint(lo, hi)
    mult = 0.75 if tier == LOCK_ENGAGED else 1.0
    dmg = max(1, int(round(raw * mult)))

    hp_raw = getattr(mover.db, "hp", None)
    if hp_raw is not None:
        cur_hp = int(hp_raw)
        new_hp = max(0, cur_hp - dmg)
        mover.db.hp = new_hp
        if new_hp <= 0:
            try:
                from world import combat

                combat.player_died(mover, locker)
            except Exception:
                pass
    return dmg


def attempt_locked_flee(
    mover: Any,
    room: Any = None,
    rng: Optional[random.Random] = None,
) -> Dict[str, Any]:
    """Attempt to break out of a locked room via 'flee'."""
    r = rng or random
    loc = room if room is not None else getattr(mover, "location", None)
    state = get_room_lock_state(loc, mover)

    if state["bypassed"] or not state["locked"]:
        return {
            "locked": False,
            "escaped": True,
            "chance": 1.0,
            "roll": 0.0,
            "tier": LOCK_NONE,
            "punish_damage": 0,
            "locker": None,
            "message": "",
        }

    locker = state["primary_locker"]
    tier = state["tier"]
    chance = compute_breakout_chance(mover, state)
    roll = r.random()
    mob_name = _mob_name(locker)

    if roll < chance:
        flavor = _pick(NARROW_BREAKOUT_LINES, r).format(mob=mob_name)
        return {
            "locked": True,
            "escaped": True,
            "chance": chance,
            "roll": roll,
            "tier": tier,
            "punish_damage": 0,
            "locker": locker,
            "message": flavor,
        }

    dmg = _apply_punish_strike(mover, locker, tier, r)
    alert = "|r[ESCAPE FAILED]|n" if tier == LOCK_SEALED else "|y[ESCAPE FAILED]|n"
    flavor = _pick(FAILED_ESCAPE_LINES, r).format(mob=mob_name)
    dmg_note = f" ({mob_name} punishes you for {dmg} damage.)" if dmg > 0 else ""
    return {
        "locked": True,
        "escaped": False,
        "chance": chance,
        "roll": roll,
        "tier": tier,
        "punish_damage": dmg,
        "locker": locker,
        "message": f"{alert} {flavor}{dmg_note}",
    }


def announce_lock_activation(room: Any, mob: Any, rng: Optional[random.Random] = None) -> str:
    """Format (and optionally broadcast) a lock-activation message when a boss locks a room."""
    mob_name = _mob_name(mob)
    tier = _mob_lock_tier(mob)
    prefix = "|r[ROOM SEALED]|n" if tier == LOCK_SEALED else "|y[ROOM LOCKED]|n"
    line = f"{prefix} {_pick(LOCK_ACTIVATION_LINES, rng).format(mob=mob_name)}"
    if room is not None and hasattr(room, "msg_contents"):
        room.msg_contents(line)
    return line


def announce_lock_release(room: Any, rng: Optional[random.Random] = None) -> str:
    """Broadcast a plain release message when the last locking mob in a room dies."""
    line = _pick(LOCK_RELEASE_LINES, rng)
    if room is not None and hasattr(room, "msg_contents"):
        room.msg_contents(line)
    return line
