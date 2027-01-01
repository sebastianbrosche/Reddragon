"""High level combat calibration from the Islands of Myth apprentice fights.

Levels 1 to 40 are unchanged. Calibration ramps in from 41 to 50. XP and the
damage tier display keep their existing rules.
"""

START = 40
FULL = 50

# Reference anchors. Apprentice range is 142,000 to 176,000 XP.
APPRENTICE_XP = 150000
WARLOCK_XP = 652892
TOUGHNESS_EXPONENT = 1.10


def toughness_for_xp(xp_ratio):
    return max(0.0, float(xp_ratio)) ** TOUGHNESS_EXPONENT


def xp_for_toughness(toughness):
    return max(0.0, float(toughness)) ** (1.0 / TOUGHNESS_EXPONENT)


def calibrated_warlock(mob):
    import re
    db = mob.db
    kit = str(db.mob_kit or "").lower()
    if kit:
        return kit == "warlock"
    words = set(re.findall(r"[a-z]+", (str(mob.key or "") + " " + str(db.short_name or "")).lower()))
    return bool(words & {"warlock", "warlocks"})


def warlock_values(lvl, surge="standard"):
    from world import monster_grading as mg
    t = blend(lvl)
    x = WARLOCK_XP / float(APPRENTICE_XP)
    xm = 1.0 + (x - 1.0) * t
    hm = 1.0 + (toughness_for_xp(x) - 1.0) * t
    hp = max(mg.monster_hp_for_level(lvl, surge), int(round(mg.monster_hp_for_level(lvl) * hm)))
    xp = max(mg.monster_xp_for_level(lvl, surge), int(round(mg.monster_xp_for_level(lvl) * xm)))
    return hp, xp


def blend(level):
    try:
        lvl = int(level or 1)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(1.0, (lvl - START) / float(FULL - START)))


def standard_hp(level, old):
    t = blend(level)
    if t <= 0:
        return old
    lvl = int(level)
    # Level 50 matches the reference apprentice (about 479 HP).
    target = 480 + (lvl - 50) * 12
    if lvl < 50:
        target = max(int(old), int(round(old + (480 - old) * t)))
    return max(int(old), int(round(target)))


def ratio(level):
    if blend(level) <= 0:
        return 1.0
    from world import monster_grading
    old = monster_grading.legacy_monster_hp(level)
    return monster_grading.monster_hp_for_level(level) / float(max(1, old))


def migrate(mob):
    """Update existing graded monsters in place, preserving their health."""
    db = mob.db
    try:
        lvl = int(db.level or 1)
    except (TypeError, ValueError):
        return False
    if lvl <= START or db.fixed_custom_stats or db.companion_growth or db.city_guard or db.fixed_cockroach:
        return False
    from world import monster_grading as mg
    surge = db.surge_tier
    if surge not in mg.SURGE_TIERS:
        return False
    current = int(db.max_hp or 0)
    old = mg.legacy_monster_hp(lvl, surge)
    if current != old:
        return False
    hp = int(db.hp or 0)
    if hp <= 0:
        return False
    new = mg.monster_hp_for_level(lvl, surge)
    if calibrated_warlock(mob) and not db.holm_warlock_calibrated:
        new, xp = warlock_values(lvl, surge)
        db.xp_reward = max(int(db.xp_reward or 0), xp)
        db.holm_warlock_calibrated = True
    if new <= current:
        return False
    db.max_hp = new
    db.hp = new if hp >= current else max(1, int(round(new * hp / float(current))))
    return True


def player_range(char, low, high):
    try:
        lvl = int(char.db.level or 1)
    except (TypeError, ValueError):
        return low, high
    if lvl < 75:
        return low, high
    from world import combat, monster_grading as mg
    cls = str(char.db.char_class or "")
    mains = list(char.db.main_guilds or [])
    if cls not in mg.MARTIAL_GUILDS and not any(g in mg.MARTIAL_GUILDS for g in mains):
        return low, high
    armed = any(getattr(o.db, "wielded", False) for o in char.contents)
    trained = combat._trained_skill_pct(char, "unarmed strike", "unarmed_strike", "martial arts")
    if not armed and not trained:
        return low, high
    # The old swing ceiling ends at level 75, where damage used to drop sharply.
    hp = mg.monster_hp_for_level(lvl)
    floor_low = int(round(hp * 0.26))
    floor_high = int(round(hp * 0.28))
    return max(int(low), floor_low), max(int(high), floor_high)


def avoidance_curve(dodge=0, parry=0):
    # Combined active avoidance from dodge and parry, excluding ordinary misses.
    def part(skill, scale):
        skill = max(0.0, min(float(skill or 0), 200.0))
        return scale * (skill / 100.0) / (1.0 + 0.35 * skill / 100.0)

    d = part(dodge, 0.36)
    p = part(parry, 0.24)
    return d, p, min(0.60, 1.0 - (1.0 - d) * (1.0 - p))


AVOID_CAP = 0.65


def monk_avoidance(char, current_dodge, current_parry):
    # Raise trained high level martial defenders to the calibrated curve.
    # Existing chances are preserved, including higher ones.
    t = blend(getattr(char.db, "level", 1))
    if t <= 0:
        return current_dodge, current_parry
    from world import gear_blessings, combat
    if not gear_blessings.martial_defender(char):
        return current_dodge, current_parry
    from world import prestige

    def trained(*names):
        best = combat._trained_skill_pct(char, *names)
        legacy = set()
        try:
            legacy = set(prestige.legacies(char))
        except Exception:
            pass
        mastery = char.db.mastery or {}
        for n in names:
            if n in legacy or (n in mastery and prestige.knows(char, n)):
                best = max(best, int(prestige.mastery(char, n) or 0))
        return best

    # Ashen Fist trains crane return and inner calm rather than the basic
    # dodge and parry skills of other guilds.
    dodge = trained("dodge", "crane return")
    parry = trained("parry", "martial parry", "inner calm")
    if dodge <= 0 and parry <= 0:
        return current_dodge, current_parry
    d, p, _ = avoidance_curve(dodge, parry)
    # Mastery of martial arts adds a little control, as with the reference monk.
    martial = trained("martial arts", "ashen hide", "dragon scales", "unarmed strike")
    if martial > 0:
        d += min(0.03, 0.03 * martial / 100.0)
    new_d = max(current_dodge, d * t)
    remaining = max(0.0, 1.0 - new_d)
    new_p = current_parry
    if remaining > 0:
        p_target = min(1.0, p * t / max(0.01, 1.0 - d))
        combined_target = min(AVOID_CAP, 1.0 - (1.0 - min(new_d, AVOID_CAP)) * (1.0 - p_target))
        if combined_target > new_d:
            new_p = max(current_parry, (combined_target - new_d) / remaining)
    return new_d, new_p


def incoming(char, dmg):
    t = blend(getattr(char.db, "level", 1))
    if t <= 0 or dmg <= 0:
        return dmg
    return max(1, int(round(dmg * (1.0 - 0.35 * t))))


def expected_rounds(level, max_hp, evade=0.0):
    """Rounds a standard solo martial player needs against this monster."""
    from world import monster_grading as mg
    lvl = max(1, int(level or 1))
    hp = mg.monster_hp_for_level(lvl)
    return max(0.1, float(max_hp) / (hp / 3.5) / max(0.1, 1.0 - float(evade)))


def difficulty(level, max_hp, damage, evade=0.0):
    """Difficulty relative to a standard monster of the same level.

    70 percent is time to kill (HP and evasion), 30 percent is the total
    threat: damage per round multiplied by how many rounds the monster lives.
    """
    from world import monster_grading as mg
    import math
    lvl = max(1, int(level or 1))
    h = max(0.0, float(max_hp or 0)) / float(max(1, mg.monster_hp_for_level(lvl)))
    lo, hi = mg.monster_damage_for_level(lvl)
    d = max(0.0, float(damage or 0)) / float(max(1.0, (lo + hi) / 2.0))
    t = h / max(0.1, 1.0 - max(0.0, min(0.9, float(evade))))
    threat = math.sqrt(max(0.0, d * t))
    return 0.70 * t + 0.30 * threat


def xp_multiplier(level, max_hp, damage, evade=0.0, existing=1.0):
    """Reward factor relative to the standard XP of this level.

    Existing rewards are never reduced. The difficulty value compresses very
    large custom monsters so a few huge kills cannot skip the long XP curve.
    """
    import math
    d = difficulty(level, max_hp, damage, evade)
    # Inverse of toughness = XP ratio ** 1.10.
    reward = xp_for_toughness(d)
    return max(float(existing), reward) if d > 1.0 else float(existing)


def difficulty_xp(char, target, xp):
    if char is None or target is None or xp <= 0:
        return xp
    try:
        lvl = int(target.db.level or 1)
        pl = int(char.db.level or 1)
    except (TypeError, ValueError):
        return xp
    if lvl <= 5 or pl <= 5:
        return xp
    if target.db.companion_growth or target.db.city_guard or target.db.fixed_cockroach:
        return xp
    from world import monster_grading as mg
    if target.db.dmg_min is None and target.db.dmg_max is None:
        return xp
    lo = int(target.db.dmg_min or 1)
    hi = int(target.db.dmg_max or lo)
    from world import gear_blessings
    evade = 0.20 if gear_blessings.is_warlock(target) else 0.0
    base = mg.monster_xp_for_level(lvl, "standard")
    stored = max(1, int(target.db.xp_reward or 0))
    current_factor = stored / float(max(1, base))
    if target.db.holm_warlock_calibrated:
        # The calibrated warlock already stores the reference reward ratio.
        # Its broom evasion and extra attacks are included in that calibration.
        expected_hp, expected_xp = warlock_values(lvl, target.db.surge_tier or "standard")
        if int(target.db.max_hp or 0) <= expected_hp:
            return max(int(xp), int(round(xp * (expected_xp / float(stored))))) if expected_xp > stored else xp
    factor = xp_multiplier(lvl, int(target.db.max_hp or 1), (lo + hi) / 2.0, evade, current_factor)
    if factor <= current_factor:
        return xp
    return max(int(xp), int(round(xp * factor / current_factor)))
