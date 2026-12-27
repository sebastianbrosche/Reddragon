"""
HOLM v4.0 Core Mechanics and Round-2 Bug Fixes.

Pure Python (standard library only). No Evennia imports, so this module can be
unit tested cleanly on its own and wired into live commands and scripts next.

Implements:
1. Long Leveling Curve: about 5 minutes from Level 1 to 2, about 60 to 80
   hours to Level 50, and about 260 to 350 hours to Level 100, smooth and
   strictly monotonic through Level 1000.
2. True Prestige v4 (Bug #6): no Prestige levels or ranks, no cap on kept
   skills, escalating level floor (50 + 5 * kept_count), XP refill from 0% in
   each new incarnation, and universal non-stacking EffectResolver categories.
3. Defensive Stances, IoM Parry, and One-Round Override: trainable dodge, block,
   and parry skills, standing stance, parry_percent (0 to 80), one-round manual
   override with aliases, 2-round (6 s) boss telegraphs, 60 s Winded timer and
   monster regen delay, plus idle vs active 2-bot simulation.
4. Adaptive Behaviour and Single Local Pressure Value: replaces global 50% to
   75% immunity with a single 0 to 100 territory pressure tracker driving patrol
   frequency, aggression, successor chance, and behavioural adaptation with at
   most 10% situational resistance globally.
5. Healer-Only Reincarnate/Reborn and Hell Moon-Silt Discounts (Bug #3): live
   experienced Healer players only (no NPC fallback) earning 50% (reincarnate)
   or 65% (reborn) of lost XP; solo Hell exits with Moon-Silt discounts and
   nearest-dry-room Ferry landing with 60 s combat safety.
6. Player Usurpation and Empty Chair Regicide (Bug #6): deed threshold plus
   Throne Room Monarch slay to claim the Throne of Valenholm, Bound Crown,
   weekly Realm Edict, and 24 h Empty Chair Regicide strictly for player rulers.
7. Remaining Round-2 Bug Fixes: +8 h per-reboot low-tide phase shift (Bug #1),
   unified Lv 1 to 15 Prestige-0 newbie cap and Mentor entry (Bugs #2 and #8),
   Submersion-only Sovereign Brand expiry (Bug #5), 3-step Over-Cap Mastery
   ladder (Bug #7), and Living Gear 0-durability protection.

Metric units only (kg, m, cm). No em dashes or en dashes appear in this file.
"""

from collections import deque
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple


# ===========================================================================
# 1. Long Leveling Curve (Sebastian 27 Dec 2026 pacing)
# ===========================================================================
#
# Targets at the default active grind rate:
#   Level 1 to 2:    about 5 minutes (about 0.083 h)
#   Level 1 to 50:   about 60 to 80 hours (first God-Sacrifice floor)
#   Level 1 to 100:  about 260 to 350 hours (a week or more of heavy play)
#
# The curve is defined by how long each level step takes, then converted to XP
# with the default XP/hr at the level being left. Step time grows by +9.5% per
# level through the step into Level 45, then by +0.5% per level after that, so
# every level takes strictly longer than the one before with no cliff at the
# knee. Levels up to 1000 and beyond stay finite and strictly monotonic.

FIRST_STEP_HOURS: float = 5.0 / 60.0   # Level 1 to 2 takes about 5 minutes
EARLY_STEP_TIME_GROWTH: float = 1.095  # +9.5% step time per level, early game
LATE_STEP_TIME_GROWTH: float = 1.005   # +0.5% step time per level, later game
STEP_TIME_KNEE_LEVEL: int = 45        # last step that grows at the early rate

# Canonical curve knees (two intentional, independent axes):
#   XP_CURVE_KNEE_LEVEL = 30: kill XP/hr growth slows from 1.20x/lv to 1.06x/lv.
#   STEP_TIME_KNEE_LEVEL = 45: target solo step-time growth slows from +9.5%/lv to +0.5%/lv.
# All leveling times are empirical solo baselines for the living autobalancer, not hard limits.
BASE_LEVEL_2_XP: int = int(round(FIRST_STEP_HOURS * 2500.0))  # 208 XP (5 min at 2,500 XP/hr)
EARLY_XP_GROWTH_RATE: float = 0.25
LATE_XP_GROWTH_RATE: float = 0.08
XP_CURVE_KNEE_LEVEL: int = 30


def default_xp_per_hour_for_level(level: int) -> float:
    """Baseline active grind XP/hr model used by progression simulations."""
    if level <= 1:
        return 2500.0
    if level <= XP_CURVE_KNEE_LEVEL:
        return 2500.0 * (1.20 ** (level - 1))
    knee_rate = 2500.0 * (1.20 ** (XP_CURVE_KNEE_LEVEL - 1))
    return knee_rate * (1.06 ** (level - XP_CURVE_KNEE_LEVEL))


def hours_for_level_step(level: int) -> float:
    """Hours of active grinding needed for the single step into level."""
    level = int(level)
    if level <= 1:
        return 0.0
    hours = FIRST_STEP_HOURS
    for n in range(2, level):
        hours *= EARLY_STEP_TIME_GROWTH if n < STEP_TIME_KNEE_LEVEL else LATE_STEP_TIME_GROWTH
    return hours


def xp_for_level(level: int) -> int:
    """Return the XP required for the single step into level (from level - 1).

    Level 1 requires 0 XP. Every later step costs the step time multiplied by
    the default active XP/hr earned while at the previous level.
    """
    level = int(level)
    if level <= 1:
        return 0
    hours = hours_for_level_step(level)
    return int(round(hours * default_xp_per_hour_for_level(level - 1)))


def total_xp_to_level(level: int) -> int:
    """Return cumulative XP required to reach level starting from Level 1."""
    level = int(level)
    if level <= 1:
        return 0
    return sum(xp_for_level(lv) for lv in range(2, level + 1))


def level_for_total_xp(total_xp: int, max_level: int = 1000) -> int:
    """Return the character level achieved for a given cumulative XP total."""
    total_xp = max(0, int(total_xp))
    acc = 0
    current = 1
    for lv in range(2, max_level + 1):
        step = xp_for_level(lv)
        if acc + step > total_xp:
            break
        acc += step
        current = lv
    return current


def estimate_hours_to_level(
    target_level: int,
    xp_per_hour_fn: Optional[Callable[[int], float]] = None,
) -> float:
    """Estimate cumulative grind hours from Level 1 to target_level.

    Each step costs xp_for_level(n) divided by the XP/hr earned at level n - 1.
    With the default rate this returns the design pacing (about 5 minutes to
    Level 2, about 68 hours to Level 50, about 309 hours to Level 100).
    """
    rate_fn = xp_per_hour_fn or default_xp_per_hour_for_level
    hours = 0.0
    for lv in range(2, int(target_level) + 1):
        rate = max(1e-9, float(rate_fn(lv - 1)))
        hours += xp_for_level(lv) / rate
    return hours


def simulate_progression(
    max_level: int = 100,
    xp_per_hour_fn: Optional[Callable[[int], float]] = None,
) -> List[Dict[str, Any]]:
    """Simulate level-by-level XP requirements and estimated grind hours."""
    rate_fn = xp_per_hour_fn or default_xp_per_hour_for_level
    rows: List[Dict[str, Any]] = []
    cumulative_xp = 0
    cumulative_hours = 0.0
    prev_step = 0
    for lv in range(1, int(max_level) + 1):
        step_xp = xp_for_level(lv)
        cumulative_xp += step_xp
        rate = max(1e-9, float(rate_fn(max(1, lv - 1))))
        step_hours = (step_xp / rate) if lv > 1 else 0.0
        cumulative_hours += step_hours
        growth = (step_xp / prev_step - 1.0) if prev_step > 0 and lv > 2 else 0.0
        rows.append({
            "level": lv,
            "step_xp": step_xp,
            "total_xp": cumulative_xp,
            "growth_rate": round(growth, 4),
            "ratio_to_lv2": round(step_xp / max(1, xp_for_level(2)), 2) if lv > 1 else 0.0,
            "estimated_hours_for_level": round(step_hours, 4),
            "cumulative_hours": round(cumulative_hours, 2),
        })
        if lv >= 2:
            prev_step = step_xp
    return rows


# ===========================================================================
# 2. True Prestige v4 (Sebastian Canon + Bug #6) & EffectResolver
# ===========================================================================

PRESTIGE_BASE_LEVEL: int = 50
PRESTIGE_LEVEL_STEP: int = 5
PRESTIGE_REQUIRED_MASTERY: int = 100

EFFECT_CATEGORIES: Tuple[str, ...] = (
    "ward",
    "movement",
    "damage_shield",
    "crowd_control",
    "regen",
)
CC_IMMUNITY_ROUNDS: int = 3


@dataclass
class SoulPrestigeState:
    """Permanent soul-level Prestige record.

    No Prestige levels or ranks exist, and there is no cap on how many skills
    or spells a player may unlock across incarnations.
    """

    kept_skills: List[str] = field(default_factory=list)
    sacrifice_history: List[Dict[str, Any]] = field(default_factory=list)

    def required_level_for_next_sacrifice(self) -> int:
        return PRESTIGE_BASE_LEVEL + PRESTIGE_LEVEL_STEP * len(self.kept_skills)


@dataclass
class IncarnationState:
    """Current mortal incarnation state for Prestige and skill training."""

    name: str
    guild: str = "adventurer"
    level: int = 1
    xp: int = 0
    skills: Dict[str, int] = field(default_factory=dict)


def required_mastery_for_prestige(
    race: Optional[str] = None,
    skill_kind: str = "skill",
) -> int:
    """Return the required mastery ceiling for True Prestige.

    Sebastian canon (27 Dec 2026): True Prestige requires maxing the skill or
    spell to the character's racial cap (for example, 95% for Human) without
    requiring an over-cap elixir. When race is omitted, falls back to
    PRESTIGE_REQUIRED_MASTERY (100%).
    """
    if not race:
        return PRESTIGE_REQUIRED_MASTERY
    kind = "spell" if str(skill_kind or "").strip().lower() == "spell" else "skill"
    try:
        from world import potions_and_scrolls as PS
        caps = PS.get_racial_caps(race)
        return int(caps.get(kind + "_max_pct", PRESTIGE_REQUIRED_MASTERY))
    except Exception:
        return PRESTIGE_REQUIRED_MASTERY


def can_god_sacrifice(
    level: int,
    skills: Dict[str, int],
    soul: SoulPrestigeState,
    skill_key: str,
    race: Optional[str] = None,
    skill_kind: str = "skill",
) -> Tuple[bool, str]:
    """Validate whether a character may perform a God-Sacrifice for skill_key."""
    req_level = soul.required_level_for_next_sacrifice()
    if level < req_level:
        return False, f"Requires Level {req_level} for your next God-Sacrifice (currently Level {level})."
    if skill_key in soul.kept_skills:
        return False, f"Skill {skill_key!r} is already permanently unlocked on your soul."
    req_mastery = required_mastery_for_prestige(race=race, skill_kind=skill_kind)
    mastery = int(skills.get(skill_key, 0))
    if mastery < req_mastery:
        return (
            False,
            f"Skill {skill_key!r} must reach your racial mastery cap ({req_mastery}%) before sacrifice (currently {mastery}%).",
        )
    return True, "Eligible for God-Sacrifice."


def perform_god_sacrifice(
    char_state: IncarnationState,
    soul: SoulPrestigeState,
    skill_key: str,
    god_name: str,
    new_guild: Optional[str] = None,
    reboot_number: int = 0,
    race: Optional[str] = None,
    skill_kind: str = "skill",
) -> Dict[str, Any]:
    """Sacrifice a character to a God to permanently unlock one maxed skill.

    In the new life, every kept skill starts at 0% (untrained) so the player
    must spend XP to refill it.
    """
    eff_race = race if race is not None else getattr(char_state, "race", None)
    req_mastery = required_mastery_for_prestige(race=eff_race, skill_kind=skill_kind)
    ok, reason = can_god_sacrifice(
        char_state.level,
        char_state.skills,
        soul,
        skill_key,
        race=eff_race,
        skill_kind=skill_kind,
    )
    if not ok:
        return {"ok": False, "reason": reason}

    prior_level = char_state.level
    soul.kept_skills.append(skill_key)
    soul.sacrifice_history.append({
        "god": god_name,
        "skill": skill_key,
        "level_at_sacrifice": prior_level,
        "reboot": reboot_number,
        "required_mastery": req_mastery,
    })

    # Reset mortal incarnation to Level 1 and start all kept skills at 0%
    char_state.level = 1
    char_state.xp = 0
    if new_guild is not None:
        char_state.guild = new_guild
    char_state.skills = {k: 0 for k in soul.kept_skills}

    return {
        "ok": True,
        "god": god_name,
        "unlocked_skill": skill_key,
        "required_mastery": req_mastery,
        "kept_skills": list(soul.kept_skills),
        "new_level": char_state.level,
        "next_required_level": soul.required_level_for_next_sacrifice(),
    }


def xp_cost_to_train_kept_skill(current_mastery: int, target_mastery: int) -> int:
    """XP cost to refill a soul-unlocked skill from current_mastery to target_mastery."""
    current_mastery = max(0, min(100, int(current_mastery)))
    target_mastery = max(current_mastery, min(100, int(target_mastery)))
    cost = 0
    for pct in range(current_mastery, target_mastery):
        # Escalating XP sink per mastery point (25 XP at 0%, up to 520 XP at 99%)
        cost += 25 + pct * 5
    return cost


def train_kept_skill(
    char_state: IncarnationState,
    soul: SoulPrestigeState,
    skill_key: str,
    step: int = 10,
) -> Dict[str, Any]:
    """Spend XP to refill a permanently unlocked kept skill in a new life."""
    if skill_key not in soul.kept_skills:
        return {"ok": False, "reason": f"Skill {skill_key!r} is not unlocked on your soul."}
    current = int(char_state.skills.get(skill_key, 0))
    if current >= 100:
        return {"ok": False, "reason": f"Skill {skill_key!r} is already refilled to 100%."}
    target = min(100, current + max(1, int(step)))
    cost = xp_cost_to_train_kept_skill(current, target)
    if char_state.xp < cost:
        return {
            "ok": False,
            "reason": f"Need {cost} XP to train {skill_key!r} from {current}% to {target}% (have {char_state.xp} XP).",
            "cost": cost,
        }
    char_state.xp -= cost
    char_state.skills[skill_key] = target
    return {
        "ok": True,
        "skill": skill_key,
        "old_mastery": current,
        "new_mastery": target,
        "xp_spent": cost,
        "remaining_xp": char_state.xp,
    }


@dataclass
class ActiveEffect:
    """Single active buff, ward, or crowd-control effect."""

    name: str
    category: str
    magnitude: float
    remaining_rounds: int
    source: str = ""
    scale_stat: Optional[str] = None
    scale_factor: float = 0.0


class EffectResolver:
    """Universal non-stacking effect resolver across all guilds and Prestige skills.

    Effects in the same category never stack additively: the strongest effect
    wins. Crowd control grants a 3-round immunity window after breaking free.
    Stat-scaled effects always evaluate against current character stats.
    """

    def __init__(self) -> None:
        self.active: Dict[str, ActiveEffect] = {}
        self.cc_immunity_rounds: int = 0

    def compute_magnitude(
        self,
        effect: ActiveEffect,
        current_stats: Optional[Dict[str, float]] = None,
    ) -> float:
        mag = float(effect.magnitude)
        if effect.scale_stat and effect.scale_factor and current_stats:
            mag += float(current_stats.get(effect.scale_stat, 0.0)) * float(effect.scale_factor)
        return round(max(0.0, mag), 4)

    def apply_effect(
        self,
        effect: ActiveEffect,
        current_stats: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Any]:
        if effect.category not in EFFECT_CATEGORIES:
            raise ValueError(f"Unknown effect category: {effect.category}")

        if effect.category == "crowd_control" and self.cc_immunity_rounds > 0:
            return {
                "applied": False,
                "reason": "cc_immune",
                "immunity_rounds": self.cc_immunity_rounds,
            }

        eff_mag = self.compute_magnitude(effect, current_stats)
        candidate = ActiveEffect(
            name=effect.name,
            category=effect.category,
            magnitude=eff_mag,
            remaining_rounds=max(1, int(effect.remaining_rounds)),
            source=effect.source,
            scale_stat=effect.scale_stat,
            scale_factor=effect.scale_factor,
        )

        existing = self.active.get(effect.category)
        if existing is not None:
            if eff_mag < existing.magnitude:
                return {
                    "applied": False,
                    "reason": "superseded_by_stronger",
                    "active_name": existing.name,
                    "active_magnitude": existing.magnitude,
                }
            if eff_mag == existing.magnitude and candidate.name != existing.name:
                return {
                    "applied": False,
                    "reason": "equal_effect_already_active",
                    "active_name": existing.name,
                    "active_magnitude": existing.magnitude,
                }

        self.active[effect.category] = candidate
        return {
            "applied": True,
            "category": candidate.category,
            "name": candidate.name,
            "magnitude": candidate.magnitude,
            "remaining_rounds": candidate.remaining_rounds,
        }

    def effective_bonus(self, category: str) -> float:
        eff = self.active.get(category)
        return eff.magnitude if eff is not None else 0.0

    def break_crowd_control(self) -> bool:
        """Manually break active crowd control and trigger 3-round CC immunity."""
        if "crowd_control" not in self.active:
            return False
        del self.active["crowd_control"]
        self.cc_immunity_rounds = CC_IMMUNITY_ROUNDS
        return True

    def tick_round(self) -> List[str]:
        """Advance all effects and CC immunity by 1 combat round."""
        expired: List[str] = []
        if self.cc_immunity_rounds > 0:
            self.cc_immunity_rounds -= 1

        cc_expired = False
        for cat in list(self.active.keys()):
            eff = self.active[cat]
            eff.remaining_rounds -= 1
            if eff.remaining_rounds <= 0:
                expired.append(eff.name)
                del self.active[cat]
                if cat == "crowd_control":
                    cc_expired = True

        if cc_expired:
            self.cc_immunity_rounds = CC_IMMUNITY_ROUNDS

        return expired


# ===========================================================================
# 3. Defensive Stances, IoM Parry, and One-Round Override
# ===========================================================================

ROUND_SECONDS: float = 3.0
BOSS_TELEGRAPH_ROUNDS: int = 2
BOSS_TELEGRAPH_SECONDS: float = ROUND_SECONDS * BOSS_TELEGRAPH_ROUNDS  # 6.0 s

WINDED_DURATION_SECONDS: float = 60.0
MONSTER_REGEN_DELAY_SECONDS: float = 60.0

DEFENSE_SKILLS: Tuple[str, ...] = ("dodge", "block", "parry")
VALID_STANCES: Tuple[str, ...] = ("block", "dodge", "balanced")
MIN_PARRY_PERCENT: int = 0
MAX_PARRY_PERCENT: int = 80

OVERRIDE_ALIASES: Dict[str, str] = {
    "block": "block",
    "brace": "block",
    "shove": "block",
    "dodge": "dodge",
    "duck": "dodge",
    "cover": "dodge",
    "take_cover": "dodge",
}

BOSS_TELEGRAPH_ALIASES: Dict[str, str] = {
    "SWEEP": "SWEEP",
    "CHARGE": "CHARGE",
    "CRUSH": "CRUSH",
    "OVERHEAD_CRUSH": "CRUSH",
    "ACID_SPIT": "ACID_SPIT",
    "SHOCKWAVE": "SHOCKWAVE",
}


@dataclass
class CombatDefenseState:
    """Per-character defensive skill levels, standing stance, and round state."""

    stance: str = "balanced"
    parry_percent: int = 0
    skills: Dict[str, int] = field(
        default_factory=lambda: {"dodge": 30, "block": 30, "parry": 30}
    )
    queued_override: Optional[str] = None
    spell_windup_rounds: int = 0
    winded_until: float = 0.0


def set_standing_stance(state: CombatDefenseState, stance: str) -> str:
    """Set standing combat defense preference (block, dodge, or balanced)."""
    key = stance.strip().lower()
    if key not in VALID_STANCES:
        raise ValueError(f"Invalid stance {stance!r}. Choose from {VALID_STANCES}.")
    state.stance = key
    return state.stance


def set_parry_percent(state: CombatDefenseState, percent: int) -> int:
    """Set Islands-of-Myth style parry percentage (0 to 80)."""
    val = int(percent)
    if val < MIN_PARRY_PERCENT or val > MAX_PARRY_PERCENT:
        raise ValueError(
            f"parry_percent must be between {MIN_PARRY_PERCENT} and {MAX_PARRY_PERCENT} (got {val})."
        )
    state.parry_percent = val
    return state.parry_percent


def queue_override(state: CombatDefenseState, verb: str) -> str:
    """Queue a one-round manual override (block or dodge; aliases supported).

    Applies to the next combat round only, then reverts to standing stance.
    """
    key = verb.strip().lower().replace(" ", "_")
    canonical = OVERRIDE_ALIASES.get(key)
    if canonical is None:
        raise ValueError(f"Unknown defense override {verb!r}.")
    state.queued_override = canonical
    return canonical


def consume_round_action(state: CombatDefenseState) -> Tuple[str, bool]:
    """Return (effective_action, was_manual_override) and clear any override."""
    if state.queued_override is not None:
        action = state.queued_override
        state.queued_override = None
        return action, True
    return state.stance, False


def parry_offense_multiplier(parry_percent: int) -> float:
    """Return outgoing offense multiplier after IoM parry_percent trade-off."""
    pct = max(MIN_PARRY_PERCENT, min(MAX_PARRY_PERCENT, int(parry_percent)))
    return round(1.0 - 0.005 * pct, 4)


def parry_damage_reduction(state: CombatDefenseState) -> float:
    """Return normal-round incoming damage reduction from parry skill and stance."""
    pct = max(MIN_PARRY_PERCENT, min(MAX_PARRY_PERCENT, int(state.parry_percent)))
    skill = max(0, min(110, int(state.skills.get("parry", 0))))
    return round((pct / 100.0) * (0.20 + 0.20 * (skill / 100.0)), 4)


def resolve_boss_telegraph(
    state: CombatDefenseState,
    intent: str,
    base_damage: float,
) -> Dict[str, Any]:
    """Resolve a 2-round (6-second) boss telegraph against the player defense.

    - SWEEP / CHARGE: block counters (0.20x + counter), dodge halves (0.50x).
    - CRUSH / ACID_SPIT: dodge avoids (0.15x), block halves (0.50x).
    - SHOCKWAVE: block interrupts (0.25x + interrupt), dodge takes full (1.00x).
    - block preserves spell wind-up; dodge delays active spell wind-up by 1 round.
    """
    norm_intent = BOSS_TELEGRAPH_ALIASES.get(intent.strip().upper())
    if norm_intent is None:
        raise ValueError(f"Unknown boss telegraph intent: {intent}")

    action, was_override = consume_round_action(state)
    skill_val = int(state.skills.get(action, 0)) if action in ("block", "dodge") else 0
    skill_bonus = min(0.10, max(0.0, skill_val / 1000.0))

    counter_window = False
    interrupted_boss = False
    windup_delayed = False

    if norm_intent in ("SWEEP", "CHARGE"):
        if action == "block":
            mult = max(0.10, 0.20 - skill_bonus)
            counter_window = True
            outcome = "countered"
        elif action == "dodge":
            mult = max(0.40, 0.50 - skill_bonus)
            outcome = "halved"
        else:
            mult = 1.0
            outcome = "full_hit"
    elif norm_intent in ("CRUSH", "ACID_SPIT"):
        if action == "dodge":
            mult = max(0.05, 0.15 - skill_bonus)
            outcome = "avoided"
        elif action == "block":
            mult = max(0.40, 0.50 - skill_bonus)
            outcome = "halved"
        else:
            mult = 1.0
            outcome = "full_hit"
    else:  # SHOCKWAVE
        if action == "block":
            mult = max(0.15, 0.25 - skill_bonus)
            interrupted_boss = True
            outcome = "interrupted"
        elif action == "dodge":
            mult = 1.0
            outcome = "full_hit"
        else:
            mult = 1.0
            outcome = "full_hit"

    if action == "dodge" and state.spell_windup_rounds > 0:
        state.spell_windup_rounds += 1
        windup_delayed = True

    damage_taken = round(float(base_damage) * mult, 2)
    return {
        "intent": norm_intent,
        "action": action,
        "was_override": was_override,
        "outcome": outcome,
        "damage_multiplier": round(mult, 4),
        "damage_taken": damage_taken,
        "counter_window": counter_window,
        "interrupted_boss": interrupted_boss,
        "windup_delayed": windup_delayed,
        "telegraph_rounds": BOSS_TELEGRAPH_ROUNDS,
        "telegraph_seconds": BOSS_TELEGRAPH_SECONDS,
    }


def trigger_burst_ability(state: CombatDefenseState, now: float) -> Tuple[bool, float]:
    """Activate a burst ability if not Winded; applies 60 s Winded timer.

    Because winded_until is a timestamp, it continues ticking outside combat
    so hit-and-run room hopping cannot reset the cooldown.
    """
    now = float(now)
    if now < state.winded_until:
        return False, round(state.winded_until - now, 2)
    state.winded_until = now + WINDED_DURATION_SECONDS
    return True, 0.0


def can_monster_regenerate(last_damaged_at: float, now: float) -> bool:
    """Wounded monsters wait 60 seconds after taking damage before regenerating."""
    return (float(now) - float(last_damaged_at)) >= MONSTER_REGEN_DELAY_SECONDS


def simulate_idle_vs_active(rounds: int = 1200) -> Dict[str, Any]:
    """Deterministic 2-bot (+ perfect script) simulation over 1 hour (1200 rounds).

    Verifies that competent active play lands in the +10% to +20% XP/hr band
    over idle play, and that even a frame-perfect script stays capped at <=25%.
    """
    intents = ("SWEEP", "CRUSH", "CHARGE", "ACID_SPIT", "SHOCKWAVE")
    optimal_for = {
        "SWEEP": "block",
        "CHARGE": "block",
        "CRUSH": "dodge",
        "ACID_SPIT": "dodge",
        "SHOCKWAVE": "block",
    }

    def run_profile(mode: str) -> Dict[str, float]:
        state = CombatDefenseState(
            stance="block",
            parry_percent=20,
            skills={"dodge": 60, "block": 60, "parry": 60},
        )
        mob_hp_max = 1000.0
        mob_hp = mob_hp_max
        player_hp_max = 1000.0
        player_hp = player_hp_max
        kills = 0
        rest_rounds = 0
        xp_per_kill = 1000.0
        telegraph_counter = 0

        for r in range(1, rounds + 1):
            now = r * ROUND_SECONDS

            if rest_rounds > 0:
                rest_rounds -= 1
                player_hp = min(player_hp_max, player_hp + 160.0)
                continue

            is_telegraph = (r % 8 == 0)
            counter_bonus = 1.0

            if is_telegraph:
                intent = intents[telegraph_counter % len(intents)]
                telegraph_counter += 1
                if mode == "perfect":
                    queue_override(state, optimal_for[intent])
                elif mode == "active":
                    if telegraph_counter % 4 != 0:
                        queue_override(state, optimal_for[intent])
                res = resolve_boss_telegraph(state, intent, base_damage=240.0)
                dmg_in = res["damage_taken"]
                if res["counter_window"]:
                    counter_bonus = 1.35
                elif res["outcome"] == "avoided":
                    counter_bonus = 1.15
            else:
                dmg_in = 42.0 * (1.0 - parry_damage_reduction(state))

            base_out = 100.0 * parry_offense_multiplier(state.parry_percent)
            burst_bonus = 0.0
            if mode == "perfect":
                ok, _ = trigger_burst_ability(state, now)
                if ok:
                    burst_bonus = 240.0
            elif mode == "active":
                if r % 23 == 0:
                    ok, _ = trigger_burst_ability(state, now)
                    if ok:
                        burst_bonus = 240.0

            mob_hp -= (base_out * counter_bonus + burst_bonus)
            player_hp -= dmg_in

            if mob_hp <= 0:
                kills += 1
                mob_hp = mob_hp_max
                player_hp = min(player_hp_max, player_hp + 55.0)

            if player_hp < 220.0:
                rest_rounds = 4

        hours = (rounds * ROUND_SECONDS) / 3600.0
        xp_hr = (kills * xp_per_kill) / max(0.001, hours)
        return {"kills": float(kills), "xp_hr": round(xp_hr, 2)}

    idle = run_profile("idle")
    active = run_profile("active")
    perfect = run_profile("perfect")

    active_gain_pct = round(((active["xp_hr"] - idle["xp_hr"]) / idle["xp_hr"]) * 100.0, 2)
    perfect_gain_pct = round(((perfect["xp_hr"] - idle["xp_hr"]) / idle["xp_hr"]) * 100.0, 2)

    return {
        "rounds_simulated": rounds,
        "idle_xp_hr": idle["xp_hr"],
        "active_xp_hr": active["xp_hr"],
        "perfect_xp_hr": perfect["xp_hr"],
        "active_gain_pct": active_gain_pct,
        "perfect_gain_pct": perfect_gain_pct,
    }


# ===========================================================================
# 4. Adaptive Behaviour + Single Local Pressure Value
# ===========================================================================

MAX_LOCAL_PRESSURE: float = 100.0
MAX_GLOBAL_SITUATIONAL_RESIST: float = 0.10

ADAPTATION_PLAYSTYLES: Dict[str, Tuple[str, str]] = {
    "fire": (
        "seek_water_and_flank",
        "Creatures seek shallow water and flank around flame casters.",
    ),
    "ranged": (
        "use_cover_and_close_gap",
        "Creatures use terrain cover and rush ranged attackers.",
    ),
    "heavy_melee": (
        "flank_and_harass",
        "Pack circles wide to flank heavy melee fighters.",
    ),
    "healing_party": (
        "target_healer",
        "Hunters break line to pressure the party healer.",
    ),
    "ambush": (
        "heightened_alert",
        "Sentries sweep the perimeter and stay on heightened alert.",
    ),
}


@dataclass
class LocalPressure:
    """Single bounded territory pressure value (0.0 to 100.0).

    Replaces harsh 50% to 75% Darwinistic damage immunities with behavioural
    adaptation, patrol escalation, pack aggression, and successor chance.
    Situational resistance is capped strictly at 10% globally.
    """

    territory_id: str
    pressure: float = 0.0
    tactic_counts: Dict[str, int] = field(default_factory=dict)

    def record_hunt(self, tactic: str, amount: float = 8.0) -> float:
        self.pressure = round(min(MAX_LOCAL_PRESSURE, max(0.0, self.pressure + float(amount))), 2)
        key = tactic.strip().lower()
        if key in ADAPTATION_PLAYSTYLES:
            self.tactic_counts[key] = self.tactic_counts.get(key, 0) + 1
        return self.pressure

    def decay(self, hours_idle: float, rate_per_hour: float = 5.0) -> float:
        loss = max(0.0, float(hours_idle) * float(rate_per_hour))
        self.pressure = round(max(0.0, self.pressure - loss), 2)
        if self.pressure <= 10.0:
            self.tactic_counts.clear()
        return self.pressure

    def patrol_multiplier(self) -> float:
        return round(1.0 + (self.pressure / MAX_LOCAL_PRESSURE), 3)

    def aggression_tier(self) -> str:
        if self.pressure < 25.0:
            return "calm"
        if self.pressure < 55.0:
            return "alert"
        if self.pressure < 85.0:
            return "hostile"
        return "warpath"

    def successor_chance(self) -> float:
        return round(0.05 + 0.40 * (self.pressure / MAX_LOCAL_PRESSURE), 4)

    def dominant_tactic(self) -> Optional[str]:
        if not self.tactic_counts:
            return None
        return max(self.tactic_counts.items(), key=lambda kv: (kv[1], kv[0]))[0]

    def behavioural_adaptation(self) -> Dict[str, Any]:
        dom = self.dominant_tactic()
        if self.pressure < 25.0 or dom is None:
            return {
                "territory_id": self.territory_id,
                "pressure": self.pressure,
                "aggression_tier": self.aggression_tier(),
                "patrol_multiplier": self.patrol_multiplier(),
                "successor_chance": self.successor_chance(),
                "dominant_tactic": None,
                "behavior": "standard",
                "description": "Creatures follow their normal territorial routine.",
                "situational_resist": 0.0,
            }

        behavior, desc = ADAPTATION_PLAYSTYLES[dom]
        resist = round(
            min(MAX_GLOBAL_SITUATIONAL_RESIST, (self.pressure / MAX_LOCAL_PRESSURE) * MAX_GLOBAL_SITUATIONAL_RESIST),
            4,
        )
        return {
            "territory_id": self.territory_id,
            "pressure": self.pressure,
            "aggression_tier": self.aggression_tier(),
            "patrol_multiplier": self.patrol_multiplier(),
            "successor_chance": self.successor_chance(),
            "dominant_tactic": dom,
            "behavior": behavior,
            "description": desc,
            "situational_resist": resist,
        }


# ===========================================================================
# 5. Healer-Only Reincarnate/Reborn & Hell Moon-Silt Discounts (Bug #3)
# ===========================================================================

HEALER_GUILDS: Tuple[str, ...] = ("dawnweaver", "cleric", "healer")
HEALER_MIN_LEVEL_REINCARNATE: int = 20
HEALER_MIN_LEVEL_REBORN: int = 30
HEALER_MIN_SPELL_MASTERY: int = 50

REINCARNATE_XP_LOSS_RATE: float = 0.10
REBORN_XP_LOSS_RATE: float = 0.25
REINCARNATE_HEALER_XP_SHARE: float = 0.50
REBORN_HEALER_XP_SHARE: float = 0.65

RESURRECT_BASE_XP_LOSS: float = 0.05
RESURRECT_SILT_XP_LOSS: float = 0.02
RESURRECT_SILT_COST: int = 3

FERRY_BASE_XP_LOSS: float = 0.15
FERRY_SILT_XP_LOSS: float = 0.10
FERRY_SILT_COST: int = 5
FERRY_SAFETY_SECONDS: float = 60.0
DEFAULT_DRY_FALLBACK_ROOM: str = "valenholm_square"


@dataclass
class PlayerRecord:
    """Lightweight player or character record for Hell, Healer, and Throne flows."""

    name: str
    is_player: bool = True
    guild: str = "adventurer"
    level: int = 1
    xp: int = 0
    race: str = "human"
    is_dead: bool = False
    moon_silt: int = 0
    skills: Dict[str, int] = field(default_factory=dict)
    location: str = DEFAULT_DRY_FALLBACK_ROOM
    safe_until: float = 0.0


def _validate_live_healer(
    healer: PlayerRecord,
    target: PlayerRecord,
    spell_name: str,
    min_level: int,
) -> Tuple[bool, str]:
    if not healer.is_player:
        return False, f"{spell_name.title()} requires a live Healer player. No NPC fallback exists."
    if healer.name == target.name:
        return False, "You cannot cast this spell on yourself."
    if healer.is_dead:
        return False, "A fallen Healer cannot cast revival spells."
    if healer.guild.strip().lower() not in HEALER_GUILDS:
        return False, f"Only an experienced Healer may cast {spell_name}."
    if healer.level < min_level:
        return False, f"Healer must be at least Level {min_level} to cast {spell_name}."
    if int(healer.skills.get(spell_name, 0)) < HEALER_MIN_SPELL_MASTERY:
        return False, f"Healer needs at least {HEALER_MIN_SPELL_MASTERY}% mastery in {spell_name!r}."
    if not target.is_dead:
        return False, f"{target.name} is not dead."
    return True, "ok"


def cast_reincarnate(
    healer: PlayerRecord,
    target: PlayerRecord,
    new_race: Optional[str] = None,
) -> Dict[str, Any]:
    """Player-Healer-only Reincarnate spell. Awards 50% of lost XP to Healer."""
    ok, reason = _validate_live_healer(healer, target, "reincarnate", HEALER_MIN_LEVEL_REINCARNATE)
    if not ok:
        return {"ok": False, "reason": reason}

    lost_xp = int(target.xp * REINCARNATE_XP_LOSS_RATE)
    healer_bounty = int(lost_xp * REINCARNATE_HEALER_XP_SHARE)
    target.xp = max(0, target.xp - lost_xp)
    healer.xp += healer_bounty
    target.is_dead = False
    if new_race:
        target.race = new_race.strip().lower()

    return {
        "ok": True,
        "spell": "reincarnate",
        "healer": healer.name,
        "target": target.name,
        "target_xp_lost": lost_xp,
        "healer_xp_gained": healer_bounty,
        "new_race": target.race,
    }


def cast_reborn(
    healer: PlayerRecord,
    target: PlayerRecord,
    new_race: str,
) -> Dict[str, Any]:
    """Player-Healer-only Reborn spell. Awards 65% of lost XP to Healer."""
    if not new_race or not new_race.strip():
        return {"ok": False, "reason": "Reborn requires choosing a valid new race."}
    ok, reason = _validate_live_healer(healer, target, "reborn", HEALER_MIN_LEVEL_REBORN)
    if not ok:
        return {"ok": False, "reason": reason}

    lost_xp = int(target.xp * REBORN_XP_LOSS_RATE)
    healer_bounty = int(lost_xp * REBORN_HEALER_XP_SHARE)
    target.xp = max(0, target.xp - lost_xp)
    healer.xp += healer_bounty
    target.is_dead = False
    target.race = new_race.strip().lower()

    return {
        "ok": True,
        "spell": "reborn",
        "healer": healer.name,
        "target": target.name,
        "target_xp_lost": lost_xp,
        "healer_xp_gained": healer_bounty,
        "new_race": target.race,
    }


def hell_resurrect(target: PlayerRecord, use_moon_silt: bool = True) -> Dict[str, Any]:
    """Solo Hell Resurrection (East): 5% XP normally, or 2% XP with 3 Moon-Silt."""
    if not target.is_dead:
        return {"ok": False, "reason": f"{target.name} is not dead."}

    spent_silt = 0
    if use_moon_silt and target.moon_silt >= RESURRECT_SILT_COST:
        target.moon_silt -= RESURRECT_SILT_COST
        spent_silt = RESURRECT_SILT_COST
        loss_rate = RESURRECT_SILT_XP_LOSS
    else:
        loss_rate = RESURRECT_BASE_XP_LOSS

    lost_xp = int(target.xp * loss_rate)
    target.xp = max(0, target.xp - lost_xp)
    target.is_dead = False

    return {
        "ok": True,
        "method": "resurrect",
        "loss_rate": loss_rate,
        "xp_lost": lost_xp,
        "moon_silt_spent": spent_silt,
        "remaining_moon_silt": target.moon_silt,
    }


def find_nearest_dry_room(
    room_graph: Dict[str, Dict[str, Any]],
    start_room: str,
    fallback_room: str = DEFAULT_DRY_FALLBACK_ROOM,
) -> str:
    """BFS from start_room to find the nearest non-underwater dry room."""
    if start_room not in room_graph:
        return fallback_room

    visited = {start_room}
    queue = deque([start_room])

    while queue:
        room_id = queue.popleft()
        meta = room_graph.get(room_id, {})
        is_wet = bool(meta.get("is_underwater") or meta.get("submerged"))
        if not is_wet:
            return room_id
        for neighbor in meta.get("exits", ()):
            if neighbor not in visited and neighbor in room_graph:
                visited.add(neighbor)
                queue.append(neighbor)

    return fallback_room


def hell_ferry(
    target: PlayerRecord,
    room_graph: Dict[str, Dict[str, Any]],
    death_room: str,
    now: float = 0.0,
    use_moon_silt: bool = True,
) -> Dict[str, Any]:
    """Solo Cinder Ferry (South): 15% XP normally, or 10% XP with 5 Moon-Silt.

    Always lands at the nearest dry room (never an underwater seabed room) and
    grants 60 seconds of combat safety.
    """
    if not target.is_dead:
        return {"ok": False, "reason": f"{target.name} is not dead."}

    spent_silt = 0
    if use_moon_silt and target.moon_silt >= FERRY_SILT_COST:
        target.moon_silt -= FERRY_SILT_COST
        spent_silt = FERRY_SILT_COST
        loss_rate = FERRY_SILT_XP_LOSS
    else:
        loss_rate = FERRY_BASE_XP_LOSS

    lost_xp = int(target.xp * loss_rate)
    target.xp = max(0, target.xp - lost_xp)
    landing_room = find_nearest_dry_room(room_graph, death_room)
    target.location = landing_room
    target.is_dead = False
    target.safe_until = float(now) + FERRY_SAFETY_SECONDS

    return {
        "ok": True,
        "method": "ferry",
        "loss_rate": loss_rate,
        "xp_lost": lost_xp,
        "moon_silt_spent": spent_silt,
        "remaining_moon_silt": target.moon_silt,
        "landing_room": landing_room,
        "safe_until": target.safe_until,
        "safety_seconds": FERRY_SAFETY_SECONDS,
    }


# ===========================================================================
# 6. Player Usurpation (Claiming the Throne + Empty Chair Regicide)
# ===========================================================================

USURPATION_DEED_THRESHOLD: int = 1000
EMPTY_CHAIR_TIMEOUT_SECONDS: float = 24.0 * 3600.0

REALM_EDICTS: Dict[str, Dict[str, Any]] = {
    "TAX_HOLIDAY": {
        "label": "Tax Holiday",
        "description": "Shop taxes in Valenholm drop to zero for the rest of the reboot.",
        "shop_tax_multiplier": 0.0,
    },
    "MONSTER_BOUNTY": {
        "label": "Monster Family Bounty",
        "description": "Bounty payouts on realm beasts increase by 20% for the reboot.",
        "bounty_multiplier": 1.20,
    },
    "CARTOGRAPHER_SILVER": {
        "label": "Double Cartographer Silver",
        "description": "Cartographers pay double silver for fresh maps and waystone cairns.",
        "cartographer_multiplier": 2.0,
    },
    "ROYAL_ARMORY": {
        "label": "Royal Armory Open",
        "description": "Valenholm smiths repair Living and Antique gear at half cost.",
        "repair_cost_multiplier": 0.50,
    },
}


@dataclass
class ThroneState:
    """Tracks the reigning Monarch of Valenholm (NPC Sovereign or Player-Monarch)."""

    monarch_name: str = "Sovereign Aldric"
    monarch_is_player: bool = False
    npc_personality: str = "stern"
    crowned_at: float = 0.0
    last_seen_at: float = 0.0
    bound_crown_holder: Optional[str] = None
    active_edict: Optional[str] = None
    edict_issued_reboot: Optional[int] = None
    hall_of_legends: List[Dict[str, Any]] = field(default_factory=list)
    chronicle_entries: List[str] = field(default_factory=list)

    def claim_throne(
        self,
        player_name: str,
        deed_score: int,
        slew_monarch_in_throne_room: bool,
        now: float,
    ) -> Dict[str, Any]:
        if deed_score < USURPATION_DEED_THRESHOLD:
            return {
                "ok": False,
                "reason": (
                    f"Claiming the Throne of Valenholm requires deed score >= "
                    f"{USURPATION_DEED_THRESHOLD} (got {deed_score})."
                ),
            }
        if not slew_monarch_in_throne_room:
            return {
                "ok": False,
                "reason": "You must slay the reigning Monarch inside the Throne Room first.",
            }

        previous_monarch = self.monarch_name
        self.monarch_name = player_name
        self.monarch_is_player = True
        self.crowned_at = float(now)
        self.last_seen_at = float(now)
        self.bound_crown_holder = player_name
        self.active_edict = None
        self.edict_issued_reboot = None

        legend_entry = {
            "monarch": player_name,
            "deposed": previous_monarch,
            "deed_score": deed_score,
            "crowned_at": float(now),
        }
        proclamation = (
            f"PROCLAMATION: {player_name} slew {previous_monarch} in the Throne Room "
            f"and claimed the Bound Crown of Valenholm."
        )
        self.hall_of_legends.append(legend_entry)
        self.chronicle_entries.append(proclamation)

        return {
            "ok": True,
            "monarch": player_name,
            "deposed": previous_monarch,
            "bound_crown_holder": self.bound_crown_holder,
            "proclamation": proclamation,
        }

    def record_monarch_activity(self, player_name: str, now: float) -> bool:
        if self.monarch_is_player and self.monarch_name == player_name:
            self.last_seen_at = float(now)
            return True
        return False

    def issue_realm_edict(
        self,
        player_name: str,
        edict_key: str,
        current_reboot: int,
    ) -> Dict[str, Any]:
        if not self.monarch_is_player or self.monarch_name != player_name:
            return {"ok": False, "reason": "Only the reigning Player-Monarch may issue a Realm Edict."}
        key = edict_key.strip().upper()
        if key not in REALM_EDICTS:
            return {"ok": False, "reason": f"Unknown Realm Edict {edict_key!r}."}
        if self.edict_issued_reboot == current_reboot:
            return {"ok": False, "reason": "Only one Realm Edict may be issued per weekly reboot."}

        self.active_edict = key
        self.edict_issued_reboot = int(current_reboot)
        edict = REALM_EDICTS[key]
        notice = f"ROYAL EDICT: Monarch {player_name} decreed {edict['label']} for Valenholm."
        self.chronicle_entries.append(notice)
        return {"ok": True, "edict": key, "details": edict, "notice": notice}

    def check_empty_chair_regicide(
        self,
        now: float,
        fallback_npc: str = "Sovereign Aldric",
    ) -> Dict[str, Any]:
        """24-hour inactivity regicide applies ONLY to player-held thrones."""
        if not self.monarch_is_player:
            return {"triggered": False, "reason": "npc_monarch_exempt"}

        elapsed = float(now) - self.last_seen_at
        if elapsed < EMPTY_CHAIR_TIMEOUT_SECONDS:
            return {
                "triggered": False,
                "reason": "monarch_active",
                "seconds_remaining": round(EMPTY_CHAIR_TIMEOUT_SECONDS - elapsed, 2),
            }

        absent_monarch = self.monarch_name
        self.monarch_name = fallback_npc
        self.monarch_is_player = False
        self.bound_crown_holder = None
        self.active_edict = None
        notice = (
            f"EMPTY CHAIR REGICIDE: {absent_monarch} left the Throne of Valenholm "
            f"unattended for 24 hours. {fallback_npc} reclaimed the seat."
        )
        self.chronicle_entries.append(notice)
        return {
            "triggered": True,
            "removed_monarch": absent_monarch,
            "new_monarch": fallback_npc,
            "notice": notice,
        }


# ===========================================================================
# 7. Remaining Round-2 Bug Fixes (Bugs #1, #2, #5, #7, #8 + Living Gear)
# ===========================================================================

# Bug #1: Low-tide phase shift (+8 hours every reboot)
LOW_TIDE_WINDOW_COUNT: int = 7
LOW_TIDE_SPACING_HOURS: float = 22.5
LOW_TIDE_DURATION_HOURS: float = 2.0
LOW_TIDE_PHASE_SHIFT_HOURS: float = 8.0


def low_tide_windows_for_reboot(
    reboot_number: int,
    cycle_hours: float = 176.0,
) -> List[Dict[str, float]]:
    """Return the 7 low-tide windows for reboot_number, shifted +8 h per reboot.

    Shifting the phase by +8 hours each weekly reboot ensures every time zone
    receives seabed access across a 3-week rotation.
    """
    reboot_number = int(reboot_number)
    phase_offset = (reboot_number * LOW_TIDE_PHASE_SHIFT_HOURS) % 24.0
    windows: List[Dict[str, float]] = []
    for idx in range(LOW_TIDE_WINDOW_COUNT):
        start_hour = round((phase_offset + idx * LOW_TIDE_SPACING_HOURS) % cycle_hours, 2)
        end_hour = round((start_hour + LOW_TIDE_DURATION_HOURS) % cycle_hours, 2)
        windows.append({
            "index": idx,
            "reboot": reboot_number,
            "start_hour": start_hour,
            "end_hour": end_hour,
            "clock_hour": round(start_hour % 24.0, 2),
            "duration_hours": LOW_TIDE_DURATION_HOURS,
        })
    return windows


# Bugs #2 & #8: Unified Newbie Cap (Lv 1 to 15, Prestige 0) + Mentor Entry + Party Balance
NEWBIE_MAX_LEVEL: int = 15
PARTY_BALANCE_VETERAN_XP_BONUS: float = 0.10
PARTY_BALANCE_NEWBIE_XP_BONUS: float = 0.15
PARTY_BALANCE_NEWBIE_WARD: float = 0.15
PARTY_BALANCE_MIN_ACTIVE_ROUNDS: int = 5
PARTY_BALANCE_WINDOW_ROUNDS: int = 10


def is_newbie(level: int, kept_skills: Sequence[str]) -> bool:
    """Unified newbie definition for both Moon Crystals and Party Balance."""
    return 1 <= int(level) <= NEWBIE_MAX_LEVEL and len(kept_skills) == 0


def newbie_zone_entry(level: int, kept_skills: Sequence[str]) -> Dict[str, Any]:
    """Allow Prestige or high-level veterans into newbie zones as Mentors (0 Moon Crystals)."""
    if is_newbie(level, kept_skills):
        return {
            "allowed": True,
            "role": "newbie",
            "moon_crystal_drops_enabled": True,
        }
    return {
        "allowed": True,
        "role": "mentor",
        "moon_crystal_drops_enabled": False,
    }


def evaluate_party_balance(
    veteran_level: int,
    veteran_kept_skills: Sequence[str],
    veteran_account: str,
    newbie_level: int,
    newbie_kept_skills: Sequence[str],
    newbie_account: str,
    newbie_active_rounds: int,
    total_rounds: int = PARTY_BALANCE_WINDOW_ROUNDS,
) -> Dict[str, Any]:
    """Clean Party Balance: +10% veteran XP, +15% newbie XP, and survival ward.

    Requires a genuine veteran and a unified-cap newbie on different accounts,
    with the newbie acting in at least 5 of the last 10 combat rounds.
    """
    no_bonus = {
        "active": False,
        "veteran_xp_bonus": 0.0,
        "newbie_xp_bonus": 0.0,
        "newbie_survival_ward": 0.0,
    }
    if is_newbie(veteran_level, veteran_kept_skills):
        return {**no_bonus, "reason": "veteran_is_still_newbie"}
    if not is_newbie(newbie_level, newbie_kept_skills):
        return {**no_bonus, "reason": "partner_exceeds_newbie_cap"}
    if veteran_account.strip().lower() == newbie_account.strip().lower():
        return {**no_bonus, "reason": "same_account_disallowed"}
    if total_rounds < PARTY_BALANCE_WINDOW_ROUNDS or newbie_active_rounds < PARTY_BALANCE_MIN_ACTIVE_ROUNDS:
        return {**no_bonus, "reason": "insufficient_newbie_participation"}

    return {
        "active": True,
        "veteran_xp_bonus": PARTY_BALANCE_VETERAN_XP_BONUS,
        "newbie_xp_bonus": PARTY_BALANCE_NEWBIE_XP_BONUS,
        "newbie_survival_ward": PARTY_BALANCE_NEWBIE_WARD,
        "reason": "ok",
    }


# Bug #5: Sovereign Brand expiry (expires cleanly at the next Great Submersion)
@dataclass
class SovereignBrand:
    """Sovereign Brand record. Expires cleanly at the next Great Submersion."""

    target_name: str
    brand_type: str
    issued_reboot: int
    reason: str = ""

    def is_active(self, current_reboot: int) -> bool:
        return int(current_reboot) == int(self.issued_reboot)


# Bug #7: 3-Step Over-Cap Mastery Ladder (95->100, 100->105, 105->110)
def check_overcap_advancement(
    current_mastery: int,
    skill_key: str,
    completed_guild_trial: bool = False,
    slain_anchor_boss: bool = False,
    slain_anchor_boss_with_skill: Optional[str] = None,
) -> Dict[str, Any]:
    """Evaluate the clean 3-step Over-Cap Mastery ladder with zero overlap.

    - 95 to 100%: guild trial deed.
    - 100 to 105%: Anchor Boss kill.
    - 105 to 110%: Anchor Boss slain using skill_key.
    """
    m = int(current_mastery)
    if m < 95:
        return {"can_advance": True, "step": "normal_training", "cap": 95}
    if m < 100:
        if completed_guild_trial:
            return {"can_advance": True, "step": "guild_trial", "cap": 100}
        return {
            "can_advance": False,
            "step": "guild_trial",
            "cap": 95,
            "requirement": "Complete your guild trial deed to advance from 95% to 100%.",
        }
    if m < 105:
        if slain_anchor_boss:
            return {"can_advance": True, "step": "anchor_boss", "cap": 105}
        return {
            "can_advance": False,
            "step": "anchor_boss",
            "cap": 100,
            "requirement": "Slay an Anchor Boss to advance from 100% to 105%.",
        }
    if m < 110:
        if slain_anchor_boss_with_skill == skill_key:
            return {"can_advance": True, "step": "anchor_boss_with_skill", "cap": 110}
        return {
            "can_advance": False,
            "step": "anchor_boss_with_skill",
            "cap": 105,
            "requirement": f"Slay an Anchor Boss using {skill_key!r} to advance from 105% to 110%.",
        }
    return {"can_advance": False, "step": "mastered", "cap": 110, "requirement": "Already at 110% cap."}


# Living Gear 0-Durability Protection
@dataclass
class LivingGearItem:
    """Living or Antique gear item that never loses traits at 0 durability."""

    name: str
    durability: int
    max_durability: int
    weight_kg: float = 2.0
    level: int = 1
    traits: List[str] = field(default_factory=list)
    pedigree: List[str] = field(default_factory=list)

    @property
    def is_active(self) -> bool:
        return self.durability > 0

    def damage_durability(self, amount: int) -> Dict[str, Any]:
        self.durability = max(0, self.durability - max(0, int(amount)))
        return {
            "name": self.name,
            "durability": self.durability,
            "is_active": self.is_active,
            "traits_preserved": list(self.traits),
            "pedigree_preserved": list(self.pedigree),
            "level_preserved": self.level,
        }

    def repair(self, amount: Optional[int] = None) -> Dict[str, Any]:
        if amount is None:
            self.durability = self.max_durability
        else:
            self.durability = min(self.max_durability, self.durability + max(0, int(amount)))
        return {
            "name": self.name,
            "durability": self.durability,
            "is_active": self.is_active,
            "traits": list(self.traits),
            "pedigree": list(self.pedigree),
            "level": self.level,
        }

# ===========================================================================
# 8. Layered Monster Assessment (Guild-Specific Depth)
# ===========================================================================

PSYCHIC_ASSESSMENT_GUILDS: Tuple[str, ...] = ("psychic",)
SCOUT_ASSESSMENT_GUILDS: Tuple[str, ...] = (
    "rogue",
    "nightblade",
    "ranger",
    "cartographer",
)
ARCANE_ASSESSMENT_GUILDS: Tuple[str, ...] = (
    "mage",
    "arcane_evoker",
    "cosmologist",
    "cleric",
    "healer",
    "dawnweaver",
)


@dataclass
class MonsterAssessmentState:
    """Live monster state consumed by LayeredMonsterAssessment."""

    name: str
    level: int
    hp: int
    max_hp: int
    aggression: str = "territorial"
    weakness_clue: str = ""
    armor_gap: str = ""
    physical_weak_spot: str = ""
    behavioural_adaptation: str = "standard"
    dominant_element: str = "none"
    active_wards: List[str] = field(default_factory=list)
    live_resistances: Dict[str, float] = field(default_factory=dict)
    live_weaknesses: Dict[str, float] = field(default_factory=dict)
    next_telegraphed_intent: Optional[str] = None


def coarse_health_band(hp: int, max_hp: int) -> str:
    """Return a coarse prose health band (never exact numbers)."""
    if max_hp <= 0:
        return "near death"
    ratio = max(0.0, float(hp) / float(max_hp))
    if ratio >= 0.90:
        return "unscratched"
    if ratio >= 0.65:
        return "bruised"
    if ratio >= 0.35:
        return "bloodied"
    if ratio >= 0.15:
        return "staggering"
    return "near death"


def rough_threat_band(viewer_level: int, monster_level: int) -> str:
    """Return a qualitative threat comparison between viewer and monster."""
    diff = int(monster_level) - int(viewer_level)
    if diff <= -6:
        return "trivial"
    if diff <= -2:
        return "manageable"
    if diff <= 2:
        return "even match"
    if diff <= 6:
        return "dangerous"
    return "deadly"


class LayeredMonsterAssessment:
    """Guild-layered monster inspection.

    Every monster carries subtle prose clues (weakness_clue) with no raw numbers.
    Guild depth scales from baseline coarse reads up to Psychic full-spectrum.
    """

    @staticmethod
    def tier_for_guild(viewer_guild: str) -> str:
        key = viewer_guild.strip().lower().replace(" ", "_")
        if key in PSYCHIC_ASSESSMENT_GUILDS:
            return "psychic"
        if key in SCOUT_ASSESSMENT_GUILDS:
            return "scout"
        if key in ARCANE_ASSESSMENT_GUILDS:
            return "arcane"
        return "baseline"

    @classmethod
    def assess(
        cls,
        viewer_guild: str,
        monster_state: MonsterAssessmentState,
        viewer_level: Optional[int] = None,
        local_pressure: Optional[LocalPressure] = None,
    ) -> Dict[str, Any]:
        tier = cls.tier_for_guild(viewer_guild)
        aggression = monster_state.aggression
        live_behavior = monster_state.behavioural_adaptation
        dynamic_resists = dict(monster_state.live_resistances)

        if local_pressure is not None:
            adapt = local_pressure.behavioural_adaptation()
            aggression = adapt["aggression_tier"]
            live_behavior = adapt["behavior"]
            dom = adapt["dominant_tactic"]
            if dom and adapt["situational_resist"] > 0.0:
                prev = float(dynamic_resists.get(dom, 0.0))
                dynamic_resists[dom] = round(max(prev, float(adapt["situational_resist"])), 4)

        result: Dict[str, Any] = {
            "tier": tier,
            "monster_name": monster_state.name,
            "threat": rough_threat_band(viewer_level, monster_state.level) if viewer_level is not None else "unknown",
            "aggression": aggression,
            "health_band": coarse_health_band(monster_state.hp, monster_state.max_hp),
            "weakness_clue": monster_state.weakness_clue,
        }

        if tier in ("scout", "psychic"):
            result["armor_gap"] = monster_state.armor_gap
            result["physical_weak_spot"] = monster_state.physical_weak_spot
            result["behavioural_adaptation"] = live_behavior

        if tier in ("arcane", "psychic"):
            result["dominant_element"] = monster_state.dominant_element
            result["active_wards"] = list(monster_state.active_wards)

        if tier == "psychic":
            result["exact_hp"] = int(monster_state.hp)
            result["exact_max_hp"] = int(monster_state.max_hp)
            result["live_resistances"] = dynamic_resists
            result["live_weaknesses"] = dict(monster_state.live_weaknesses)
            result["next_telegraphed_intent"] = monster_state.next_telegraphed_intent

        return result


def assess_monster(
    viewer_guild: str,
    monster_state: MonsterAssessmentState,
    viewer_level: Optional[int] = None,
    local_pressure: Optional[LocalPressure] = None,
) -> Dict[str, Any]:
    """Convenience entry point for LayeredMonsterAssessment.assess."""
    return LayeredMonsterAssessment.assess(
        viewer_guild=viewer_guild,
        monster_state=monster_state,
        viewer_level=viewer_level,
        local_pressure=local_pressure,
    )


# ===========================================================================
# 8. Emergent Idle vs Active Guild Ability Kits
# ===========================================================================
#
# Sebastian (27 Dec 2026): the gap between idle play and attentive play must
# come out of guild design, not a flat XP or combat multiplier. Every guild has
# predictable core abilities that a bot can loop safely for steady baseline
# damage, and volatile upkeep abilities whose windows pay out about twice the
# throughput when the player reacts in time, but fizzle, backfire, or burn
# resources when blindly spammed. Nothing in this section multiplies XP.


class AbilityArchetype(str, Enum):
    """How much attention an ability demands."""

    PREDICTABLE = "predictable"
    VOLATILE_UPKEEP = "volatile_upkeep"


@dataclass(frozen=True)
class GuildAbility:
    """One guild ability in a kit."""

    key: str
    guild: str
    archetype: AbilityArchetype
    resource: str
    cost: float
    summary: str


KIT_RESOURCE_MAX: float = 100.0
KIT_RESOURCE_REGEN: float = 12.0
PREDICTABLE_COST: float = 8.0
PREDICTABLE_DAMAGE: float = 50.0

KIT_PLAYSTYLES: Tuple[str, ...] = (
    "idle_predictable",
    "blind_spam_volatile",
    "active_reactive",
)

KIT_ELEMENTS: Tuple[str, ...] = ("fire", "frost", "storm")
KIT_POLARITIES: Tuple[str, ...] = ("push", "pull")
KIT_ANGLES: Tuple[str, ...] = ("high", "low", "flank")

# Per-guild volatile tuning. These are ability damage and penalty values, not
# XP multipliers: the idle to active ratio emerges from windows and upkeep.
VOLATILE_TUNING: Dict[str, Dict[str, float]] = {
    "evoker": {"burst": 150.0, "setup": 45.0, "burn": 8.0},
    "healer": {"burst": 200.0, "setup": 45.0, "burn": 8.0},
    "ranger": {"burst": 165.0, "setup": 45.0},
    "psychic": {"match": 96.0, "wrong": 25.0},
    "knight": {"burst": 340.0, "setup": 20.0, "fizzle": 10.0},
    "fighter": {"burst": 340.0, "setup": 25.0, "fizzle": 10.0},
    "rogue": {"expose": 30.0, "strike": 40.0, "bleed": 12.0, "max_stacks": 5.0},
    "martial_artist": {"setup": 25.0, "strike": 45.0, "flow": 14.0, "max_flow": 5.0},
}

GUILD_ABILITY_KITS: Dict[str, Tuple[GuildAbility, ...]] = {
    "evoker": (
        GuildAbility("firebolt", "evoker", AbilityArchetype.PREDICTABLE, "mana", 8.0,
                     "Fixed cost, fixed damage, safe to loop on a bot."),
        GuildAbility("volatile_weave", "evoker", AbilityArchetype.VOLATILE_UPKEEP, "mana", 14.0,
                     "Random elemental surges; the matching follow-up within two rounds bursts, a blind cast backfires and burns mana."),
    ),
    "fighter": (
        GuildAbility("measured_strike", "fighter", AbilityArchetype.PREDICTABLE, "stamina", 8.0,
                     "Steady weapon rhythm with no timing dependency."),
        GuildAbility("stagger_punish", "fighter", AbilityArchetype.VOLATILE_UPKEEP, "stamina", 14.0,
                     "A one-round parry override on a boss telegraph staggers the foe; punishing without that opening fizzles."),
    ),
    "knight": (
        GuildAbility("steady_slash", "knight", AbilityArchetype.PREDICTABLE, "stamina", 8.0,
                     "Steady slash behind a standing block, safe to loop."),
        GuildAbility("telegraph_riposte", "knight", AbilityArchetype.VOLATILE_UPKEEP, "stamina", 14.0,
                     "A one-round block override on a boss telegraph opens a riposte; riposting without it fizzles."),
    ),
    "rogue": (
        GuildAbility("quick_stab", "rogue", AbilityArchetype.PREDICTABLE, "stamina", 8.0,
                     "Fast, reliable stab with no setup."),
        GuildAbility("shifting_expose", "rogue", AbilityArchetype.VOLATILE_UPKEEP, "stamina", 10.0,
                     "Expose the guard angle the foe just shifted to, then stack bleeding strikes before the guard shifts again."),
    ),
    "martial_artist": (
        GuildAbility("palm_strike", "martial_artist", AbilityArchetype.PREDICTABLE, "stamina", 8.0,
                     "Balanced palm strike, steady and predictable."),
        GuildAbility("flowing_combo", "martial_artist", AbilityArchetype.VOLATILE_UPKEEP, "stamina", 10.0,
                     "Shift stance to the opening, then chain alternating forms; repeating one form drops the flow."),
    ),
    "psychic": (
        GuildAbility("mind_lance", "psychic", AbilityArchetype.PREDICTABLE, "mana", 8.0,
                     "Steady lance that ignores timing."),
        GuildAbility("polarity_shatter", "psychic", AbilityArchetype.VOLATILE_UPKEEP, "mana", 12.0,
                     "Match the foe's live polarity; the wrong polarity glances off."),
    ),
    "healer": (
        GuildAbility("calm_smite", "healer", AbilityArchetype.PREDICTABLE, "mana", 8.0,
                     "Steady smite with fixed cost."),
        GuildAbility("triage_surge", "healer", AbilityArchetype.VOLATILE_UPKEEP, "mana", 14.0,
                     "Answer a raid damage spike as it lands; surging with no spike wastes mana."),
    ),
    "ranger": (
        GuildAbility("steady_shot", "ranger", AbilityArchetype.PREDICTABLE, "stamina", 8.0,
                     "Steady shot with fixed rhythm."),
        GuildAbility("opening_volley", "ranger", AbilityArchetype.VOLATILE_UPKEEP, "stamina", 14.0,
                     "Loose the volley while the prey's guard is open; a volley into a closed guard is wasted."),
    ),
}

CORE_KIT_GUILDS: Tuple[str, ...] = tuple(GUILD_ABILITY_KITS.keys())


def guild_ability_kit(guild: str) -> Tuple[GuildAbility, ...]:
    """Return the predictable and volatile abilities for a core guild."""
    key = str(guild).strip().lower().replace(" ", "_")
    if key not in GUILD_ABILITY_KITS:
        raise ValueError(f"Unknown guild kit: {guild}")
    return GUILD_ABILITY_KITS[key]


def _kit_env_step(guild: str, env: Dict[str, Any], rng: random.Random, rnd: int) -> None:
    """Advance the unpredictable combat situation by one round."""
    if guild == "evoker":
        if env["surge"]:
            env["surge_left"] -= 1
            if env["surge_left"] <= 0:
                env["surge"] = None
        if not env["surge"] and rng.random() < 0.40:
            env["surge"] = rng.choice(KIT_ELEMENTS)
            env["surge_left"] = 2
    elif guild == "psychic":
        if rng.random() < 0.30:
            env["polarity"] = "pull" if env["polarity"] == "push" else "push"
    elif guild == "healer":
        env["spike"] = rng.random() < 0.35
    elif guild == "ranger":
        if env["opening"] > 0:
            env["opening"] -= 1
        if env["opening"] == 0 and rng.random() < 0.30:
            env["opening"] = 2
    elif guild in ("knight", "fighter"):
        env["telegraph"] = (rnd % 6 == 0)
    elif guild in ("rogue", "martial_artist"):
        env["since_shift"] += 1
        if env["since_shift"] >= 3 and rng.random() < 0.5:
            env["angle"] = rng.choice([a for a in KIT_ANGLES if a != env["angle"]])
            env["since_shift"] = 0


def simulate_combat_throughput(
    guild: str,
    playstyle: str = "idle_predictable",
    rounds: int = 500,
    seed: int = 42,
) -> Dict[str, Any]:
    """Simulate one guild kit under one playstyle and report throughput.

    playstyle:
      idle_predictable: loops the predictable core ability (bot-safe).
      blind_spam_volatile: spams the volatile ability without reading windows.
      active_reactive: reads each window and spends upkeep attentively.

    Throughput is total effective damage divided by rounds. XP earned follows
    damage dealt directly; no playstyle XP multiplier is applied anywhere.
    """
    key = str(guild).strip().lower().replace(" ", "_")
    guild_ability_kit(key)
    if playstyle not in KIT_PLAYSTYLES:
        raise ValueError(f"Unknown playstyle: {playstyle}")
    rounds = max(1, int(rounds))
    rng = random.Random(seed)
    tune = VOLATILE_TUNING[key]
    env: Dict[str, Any] = {
        "surge": None, "surge_left": 0, "polarity": "push", "spike": False,
        "opening": 0, "telegraph": False, "angle": "high", "since_shift": 0,
    }
    resource = KIT_RESOURCE_MAX
    total = 0.0
    fizzles = 0
    backfires = 0
    starved = 0
    window_ready = False
    stacks = 0
    exposed = False
    my_angle = "high"

    def pay(cost: float) -> bool:
        nonlocal resource, starved
        if resource >= cost:
            resource -= cost
            return True
        starved += 1
        return False

    for rnd in range(1, rounds + 1):
        _kit_env_step(key, env, rng, rnd)
        resource = min(KIT_RESOURCE_MAX, resource + KIT_RESOURCE_REGEN)
        out = 0.0
        active = playstyle == "active_reactive"

        if playstyle == "idle_predictable":
            if pay(PREDICTABLE_COST):
                out = PREDICTABLE_DAMAGE

        elif key == "evoker":
            if active:
                if env["surge"]:
                    if pay(14.0):
                        out = tune["burst"]
                elif pay(8.0):
                    out = tune["setup"]
            elif pay(14.0):
                pick = rng.choice(KIT_ELEMENTS)
                if env["surge"] == pick:
                    out = tune["burst"]
                else:
                    backfires += 1
                    resource = max(0.0, resource - tune["burn"])

        elif key == "healer":
            if active:
                if env["spike"]:
                    if pay(14.0):
                        out = tune["burst"]
                elif pay(8.0):
                    out = tune["setup"]
            elif pay(14.0):
                if env["spike"]:
                    out = tune["burst"]
                else:
                    fizzles += 1
                    resource = max(0.0, resource - tune["burn"])

        elif key == "ranger":
            if active:
                if env["opening"] > 0:
                    if pay(14.0):
                        out = tune["burst"]
                elif pay(8.0):
                    out = tune["setup"]
            elif pay(14.0):
                if env["opening"] > 0:
                    out = tune["burst"]
                else:
                    fizzles += 1

        elif key == "psychic":
            if active:
                if pay(12.0):
                    out = tune["match"]
            elif pay(12.0):
                if rng.choice(KIT_POLARITIES) == env["polarity"]:
                    out = tune["match"]
                else:
                    fizzles += 1
                    out = tune["wrong"]

        elif key in ("knight", "fighter"):
            if active:
                if env["telegraph"]:
                    # One-round block (knight) or parry (fighter) override.
                    if pay(6.0):
                        out = tune["setup"]
                    window_ready = True
                elif window_ready:
                    window_ready = False
                    if pay(14.0):
                        out = tune["burst"]
                elif pay(PREDICTABLE_COST):
                    out = PREDICTABLE_DAMAGE
            else:
                # Blind spam never meets the telegraph, so no opening exists.
                if pay(14.0):
                    fizzles += 1
                    out = tune["fizzle"]

        elif key in ("rogue", "martial_artist"):
            refreshed = False
            stack_gain = tune.get("bleed", tune.get("flow", 0.0))
            stack_cap = tune.get("max_stacks", tune.get("max_flow", 5.0))
            if active:
                if not exposed or env["angle"] != my_angle:
                    my_angle = env["angle"]
                    exposed = True
                    if pay(8.0):
                        out = tune.get("expose", tune.get("setup", 0.0))
                elif pay(10.0):
                    out = tune["strike"]
                    stacks = min(stack_cap, stacks + 1)
                    refreshed = True
            elif pay(10.0):
                if exposed and env["angle"] == my_angle:
                    out = tune["strike"]
                    stacks = min(stack_cap, stacks + 1)
                    refreshed = True
                else:
                    out = tune["strike"] * 0.5
                    fizzles += 1
            out += stacks * stack_gain
            if not refreshed:
                stacks = max(0, stacks - 1)

        total += out

    kit = GUILD_ABILITY_KITS[key]
    predictable = next(a.key for a in kit if a.archetype == AbilityArchetype.PREDICTABLE)
    volatile = next(a.key for a in kit if a.archetype == AbilityArchetype.VOLATILE_UPKEEP)
    return {
        "guild": key,
        "playstyle": playstyle,
        "rounds": rounds,
        "seed": seed,
        "predictable_ability": predictable,
        "volatile_ability": volatile,
        "total_damage": round(total, 2),
        "throughput_per_round": round(total / rounds, 4),
        "fizzles": fizzles,
        "backfires": backfires,
        "resource_starved_rounds": starved,
    }


def compare_guild_playstyles(guild: str, rounds: int = 500, seed: int = 42) -> Dict[str, Any]:
    """Run all three playstyles for one guild and report emergent ratios."""
    runs = {s: simulate_combat_throughput(guild, s, rounds, seed) for s in KIT_PLAYSTYLES}
    active = runs["active_reactive"]["throughput_per_round"]
    return {
        "guild": runs["idle_predictable"]["guild"],
        "idle_throughput": runs["idle_predictable"]["throughput_per_round"],
        "blind_throughput": runs["blind_spam_volatile"]["throughput_per_round"],
        "active_throughput": active,
        "idle_to_active_ratio": round(runs["idle_predictable"]["throughput_per_round"] / active, 4),
        "blind_to_active_ratio": round(runs["blind_spam_volatile"]["throughput_per_round"] / active, 4),
        "runs": runs,
    }
