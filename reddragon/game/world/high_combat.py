"""High level combat calibration from the Islands of Myth apprentice fights.

Levels 1 to 40 are unchanged. Calibration ramps in from 41 to 50. XP and the
damage tier display keep their existing rules.
"""

START = 40
FULL = 50

# Reference anchors: mean full kill XP, not a party member's share.
# Effective toughness counts HP and the attacks a monster avoids.
APPRENTICE_XP = 383210
WARLOCK_XP = 621400
TOUGHNESS_EXPONENT = 1.40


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
    a = combined_avoidance(MONSTER_DEFENCE["warlock"][0] * t, MONSTER_DEFENCE["warlock"][1] * t)
    hm = 1.0 + (toughness_for_xp(x) * (1.0 - a) - 1.0) * t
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
    return bool(migrate_refit(mob))


def _migrate_first_calibration(mob):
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
    # Inverse of toughness = XP ratio ** TOUGHNESS_EXPONENT.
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
    if uses_defence(target):
        evade = monster_avoidance(target)
    base = mg.monster_xp_for_level(lvl, "standard")
    stored = max(1, int(target.db.xp_reward or 0))
    hp = int(target.db.max_hp or 1)
    spawn = target.db.holm_spawn_roll
    if spawn and int(spawn.get("version", 0)) == 2 and int(spawn.get("level", 0)) == lvl:
        if hp <= int(spawn.get("max_hp", 0)):
            if archetype(target):
                # Archetype rewards already include HP, avoidance and the spawn roll.
                return xp
            # Calculate any extra difficulty reward from the nominal monster,
            # then carry the same spawn variation into that reward.
            nominal_hp = int(spawn.get("base_hp", hp))
            nominal_xp = max(1, int(spawn.get("base_xp", stored)))
            factor0 = nominal_xp / float(max(1, base))
            factor = xp_multiplier(lvl, nominal_hp, (lo + hi) / 2.0, evade, factor0)
            if factor <= factor0:
                return xp
            current_factor = stored / float(max(1, base))
            varied = factor * (1.0 + float(spawn.get("delta", 0)))
            if varied <= current_factor:
                return xp
            return max(int(xp), int(round(xp * varied / current_factor)))
    current_factor = stored / float(max(1, base))
    factor = xp_multiplier(lvl, hp, (lo + hi) / 2.0, evade, current_factor)
    if factor <= current_factor:
        return xp
    return max(int(xp), int(round(xp * factor / current_factor)))


# ---------------------------------------------------------------- full kill data
REFERENCE_KILLS = {
    "apprentice": [418762, 345910, 389810, 364589, 401418, 401418, 401418, 342357],
    "witch": [596329, 511296],
    "warlock": [663524, 613766, 586909],
    "zombie worker": [877667, 937184, 857119, 899151, 1013234, 929347, 877673, 945142, 863868],
    "skeleton overseer": [1100662],
}

# dodge and block are independent chances. Comparable percentage hits give
# the warlock and zombie HP estimates. Witch and overseer HP are estimates.
MONSTER_DEFENCE = {
    "apprentice": (0.00, 0.00),
    "witch": (0.08, 0.06),
    "warlock": (0.20, 0.00),
    "zombie worker": (0.20, 0.125),
    "skeleton overseer": (0.10, 0.222),
    "elite": (0.08, 0.12),
    "dragon": (0.05, 0.20),
}

ESTIMATED_HP = {
    "apprentice": 1.00,
    "witch": 1.40,
    "warlock": 20.0 / 13.0,
    "zombie worker": (37.0 + 11.0 * (190 - 177) / (224 - 177)) / 16.0,
    "skeleton overseer": 2.95,
}


def combined_avoidance(dodge, block):
    return 1.0 - (1.0 - float(dodge)) * (1.0 - float(block))


def reference_xp(kind):
    values = REFERENCE_KILLS[kind]
    return sum(values) / float(len(values))


def reference_ratio(kind):
    return reference_xp(kind) / reference_xp("apprentice")


def fit_exponent(kinds=None):
    import math
    kinds = kinds or list(REFERENCE_KILLS)
    num = den = 0.0
    for k in kinds:
        x = reference_ratio(k)
        y = ESTIMATED_HP[k] / (1.0 - combined_avoidance(*MONSTER_DEFENCE[k]))
        num += math.log(x) * math.log(y)
        den += math.log(x) ** 2
    return num / den if den else 1.0


def archetype(mob):
    import re
    if mob is None or not hasattr(mob, "db"):
        return None
    db = mob.db
    kit = str(db.mob_kit or "").lower().replace("_", " ")
    if kit:
        return kit if kit in ("witch", "warlock", "zombie worker", "skeleton overseer") else None
    text = " ".join(str(v or "") for v in (mob.key, db.short_name, db.species_original_name)).lower()
    words = set(re.findall(r"[a-z]+", text))
    if words & {"warlock", "warlocks"}:
        return "warlock"
    if words & {"witch", "witches"}:
        return "witch"
    if words & {"zombie", "zombies", "undead"} and words & {"worker", "workers", "labourer", "laborer"}:
        return "zombie worker"
    if words & {"overseer", "overseers"} and words & {"skeleton", "skeletal", "bone", "undead"}:
        return "skeleton overseer"
    return None


def defence(mob):
    """Extra dodge and block chances for a valuable high level monster."""
    if mob is None or not hasattr(mob, "db"):
        return 0.0, 0.0
    db = mob.db
    try:
        lvl = int(db.level or 1)
    except (TypeError, ValueError):
        return 0.0, 0.0
    t = blend(lvl)
    if t <= 0 or db.companion_growth or db.city_guard or db.fixed_cockroach:
        return 0.0, 0.0
    kind = defence_kind(mob)
    if kind is None:
        return 0.0, 0.0
    d, b = MONSTER_DEFENCE[kind]
    return d * t, b * t


def monster_avoidance(mob):
    return combined_avoidance(*defence(mob))


def avoid_attack(mob, rng=None):
    """Return a short line if the monster dodges or blocks this attack."""
    import random
    d, b = defence(mob)
    if d <= 0 and b <= 0:
        return None
    from world import ashen_martial as AM
    if AM.helpless(mob):
        return None
    rng = rng or random
    name = AM.name(mob)
    kind = archetype(mob)
    if rng.random() < d:
        if kind == "warlock":
            line = "%s rises on a broom. You miss." % name
        else:
            line = rng.choice(("%s sidesteps your blow.", "%s spins away.", "%s ducks under your blow.")) % name
        return line if len(line) <= 36 else "Your foe dodges your blow."
    if rng.random() < b:
        line = rng.choice(("%s blocks your blow.", "%s parries your blow.")) % name
        return line if len(line) <= 36 else "Your foe blocks your blow."
    return None


def tier_hp_ratio(level, surge, xp_ratio):
    """HP ratio left after the defensive value of an elite or dragon tier."""
    from world import monster_grading as mg
    t = blend(level)
    d, b = MONSTER_DEFENCE.get(surge, (0.0, 0.0))
    a = combined_avoidance(d * t, b * t)
    return toughness_for_xp(xp_ratio) * (1.0 - a)


def calibrated_values(mob, lvl, surge="standard"):
    kind = archetype(mob)
    if not kind:
        return None
    from world import monster_grading as mg
    t = blend(lvl)
    x = reference_ratio(kind)
    a = monster_avoidance(mob)
    xm = 1.0 + (x - 1.0) * t
    full = toughness_for_xp(xm) * (1.0 - a)
    hp = max(mg.monster_hp_for_level(lvl, surge), int(round(mg.monster_hp_for_level(lvl) * full)))
    xp = max(mg.monster_xp_for_level(lvl, surge), int(round(mg.monster_xp_for_level(lvl) * xm)))
    return hp, xp


def variance_bounds(xp_ratio):
    """Asymmetric spawn spread, anchored on nine Zombie Worker kills.

    Zombie Workers ranged from 6% below to 11% above their mean. Weaker
    monsters spread wider, as the observed apprentices did. Tougher ones
    spread less.
    """
    import math
    x = max(1.0, float(xp_ratio or 1.0))
    z = reference_ratio("zombie worker")
    if x <= z:
        t = math.log(x) / math.log(z)
        return (-0.10 + 0.04 * t, 0.12 - 0.01 * t)
    scale = max(0.45, (z / x) ** 1.2)
    return (-0.06 * scale, 0.11 * scale)


def roll_variance(xp_ratio, rng=None):
    import random
    rng = rng or random
    lo, hi = variance_bounds(xp_ratio)
    if hasattr(rng, "triangular"):
        return float(rng.triangular(lo, hi, -(lo + hi)))
    return lo + (hi - lo) * rng.random()


def spawn_values(mob, lvl, hp, xp, rng=None):
    """Roll one spawn variation and apply it to both HP and XP.

    Regrading the same living spawn reuses its roll.
    """
    from world import monster_grading as mg
    db = mob.db
    if lvl <= START or db.city_guard or db.companion_growth or db.fixed_cockroach or db.fixed_custom_stats:
        db.holm_spawn_roll = None
        return hp, xp
    base_xp = max(1, mg.monster_xp_for_level(lvl, "standard"))
    ratio_x = float(xp) / float(base_xp)
    bounds = variance_bounds(ratio_x)
    saved = db.holm_spawn_roll
    if saved and int(saved.get("level", 0)) == int(lvl) and saved.get("u") is not None:
        u = float(saved.get("u"))
    else:
        delta = roll_variance(ratio_x, rng)
        lo, hi = bounds
        u = delta / lo * -1.0 if delta < 0 else delta / hi
    lo, hi = bounds
    delta = -u * lo if u < 0 else u * hi
    new_xp = int(xp) if db.fixed_xp_reward else max(1, int(round(float(xp) * (1.0 + delta))))
    new_hp = max(1, int(round(float(hp) * toughness_for_xp(1.0 + delta))))
    db.holm_spawn_roll = {
        "version": 2, "level": int(lvl), "u": float(u), "delta": float(delta),
        "base_hp": int(hp), "base_xp": int(xp), "max_hp": int(new_hp), "xp": int(new_xp),
    }
    return new_hp, new_xp


def _previous_hp(mob, lvl, surge):
    """HP values this monster could have had under the first calibration."""
    from world import monster_grading as mg
    values = set()
    standard = standard_hp(lvl, mg.legacy_monster_hp(lvl, "standard"))

    def tier(s):
        data = mg.SURGE_TIERS.get(s, mg.SURGE_TIERS["standard"])
        mult = float(data["hp_mult"])
        if s in ("elite", "dragon"):
            fitted = float(data["xp_mult"]) ** 1.10
            mult = max(mult, mult + (fitted - mult) * blend(lvl))
        return max(mg.legacy_monster_hp(lvl, s), int(round(standard * mult)))

    values.add(tier(surge))
    if calibrated_warlock(mob):
        x = 652892 / 150000.0
        hm = 1.0 + (x ** 1.10 - 1.0) * blend(lvl)
        values.add(max(tier(surge), int(round(tier("standard") * hm))))
    return values


def migrate_refit(mob):
    """Bring an existing high level monster to the corrected calibration once."""
    from world import monster_grading as mg
    db = mob.db
    try:
        lvl = int(db.level or 1)
    except (TypeError, ValueError):
        return None
    if lvl <= START or db.fixed_custom_stats or db.companion_growth or db.city_guard or db.fixed_cockroach:
        return None
    surge = db.surge_tier
    if surge not in mg.SURGE_TIERS:
        return None
    current, hp = int(db.max_hp or 0), int(db.hp or 0)
    if current <= 0 or hp <= 0:
        return None
    saved = db.holm_spawn_roll
    if saved and int(saved.get("version", 0)) == 2 and int(saved.get("level", 0)) == lvl:
        return False
    known = _previous_hp(mob, lvl, surge)
    special = calibrated_values(mob, lvl, surge)
    nominal_hp = mg.monster_hp_for_level(lvl, surge)
    nominal_xp = mg.monster_xp_for_level(lvl, surge)
    if special:
        nominal_hp, nominal_xp = special
    known.add(nominal_hp)
    known.add(mg.legacy_monster_hp(lvl, surge))
    if current not in known:
        return None
    db.holm_warlock_calibrated = bool(special and archetype(mob) == "warlock")
    new_hp, new_xp = spawn_values(mob, lvl, nominal_hp, nominal_xp)
    db.max_hp = new_hp
    db.hp = new_hp if hp >= current else max(1, int(round(new_hp * hp / float(current))))
    if not db.fixed_xp_reward:
        stored = int(db.xp_reward or 0)
        canonical = {mg.monster_xp_for_level(lvl, surge), nominal_xp, 0}
        if calibrated_warlock(mob):
            old_x = 1.0 + (652892 / 150000.0 - 1.0) * blend(lvl)
            canonical.add(max(mg.monster_xp_for_level(lvl, surge), int(round(mg.monster_xp_for_level(lvl) * old_x))))
            canonical.add(int(round(mg.monster_xp_for_level(lvl, surge) * old_x)))
        if stored in canonical:
            db.xp_reward = new_xp
        else:
            # Preserve a custom reward, applying only this spawn's variation.
            db.xp_reward = max(1, int(round(stored * (1.0 + float(db.holm_spawn_roll["delta"])))))
            rec = dict(db.holm_spawn_roll)
            rec["xp"] = int(db.xp_reward)
            db.holm_spawn_roll = rec
    return True


def elite_pierces(char, mob, rng=None):
    """Elite high level monsters occasionally reaim and strike through avoidance."""
    import time
    import random
    try:
        lvl = int(mob.db.level or 1)
    except (TypeError, ValueError):
        return False
    if lvl <= START or mob.db.city_guard:
        return False
    kind = archetype(mob)
    elite = kind == "skeleton overseer" or mob.db.surge_tier in ("elite", "dragon") or bool(
        mob.db.is_boss or mob.db.sovereign_boss)
    if not elite:
        return False
    now = time.time()
    if float(mob.ndb.holm_pierce_ready or 0) > now:
        return False
    rng = rng or random
    chance = (0.25 if kind == "skeleton overseer" else 0.18) * blend(lvl)
    if rng.random() >= chance:
        return False
    mob.ndb.holm_pierce_ready = now + 9.0
    return True



def defence_kind(mob):
    kind = archetype(mob)
    if kind:
        return kind
    surge = mob.db.surge_tier
    return surge if surge in ("elite", "dragon") else None


def uses_defence(mob):
    if mob is None or not hasattr(mob, "db"):
        return False
    db = mob.db
    try:
        lvl = int(db.level or 1)
    except (TypeError, ValueError):
        return False
    return (lvl > START and not db.companion_growth and not db.city_guard
            and not db.fixed_cockroach and defence_kind(mob) is not None)


def register_adaptive():
    try:
        from world import adaptive_world as director
    except ImportError:
        return
    director.register_signal(
        "high_level_monster_calibration",
        lambda: {"exponent": TOUGHNESS_EXPONENT, "archetypes": list(REFERENCE_KILLS)},
        description="High level monster toughness, avoidance and spawn variation.",
    )


def elite_stun(char, mob):
    import time
    from world import combat_control, ashen_martial as AM
    res = combat_control.apply_stun(char, rounds=1, attacker=mob)
    name_ = AM.name(mob)
    if res and res.get("applied"):
        char.ndb.holm_elite_exposed = (mob.pk, time.time() + 7.0)
        try:
            AM.interrupt_player(char)
        except Exception:
            pass
        line = "%s breaks through and stuns you!" % name_
        return line if len(line) <= 36 else "Foe breaks through and stuns you!"
    line = "%s breaks through your guard!" % name_
    return line if len(line) <= 36 else "Foe breaks through your guard!"
