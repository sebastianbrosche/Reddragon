"""
Combat control and endgame Blood Burn tuning for HOLM.

Implements three interconnected combat systems (Sebastian, 30 Dec 2026):
1. Stun system:
   - Critical hits ALWAYS trigger stun (with diminishing returns and a brief
     post-stun immunity window on huge raid bosses >= 500k XP so big bosses
     cannot be perma-locked solo).
   - Every attacker has a low innate stun chance (~4%) even without the stun
     skill.
   - Heavy guild stun scaling: Ironbound (+8% to +16%), Berserker (+10% to
     +18%), and Ashen Fist / Martial Artist (+16% to +30%, scaling further
     with DEX and stun skill mastery) so DEX-heavy Martial Artists can finish
     big monsters through stun uptime despite lower CON.
   - Syncs mob.ndb.stunned_rounds, mob.ndb.stunned, and mob.ndb.stunned_until
     so world/room_lock.py automatically opens escape windows during stuns.
2. Paralyze system (1 to 4 rounds):
   - Distinct multi-round action lock (mob.ndb.paralyzed_rounds) applied by
     dedicated skills and spells.
   - Skips the paralyzed target's combat turns cleanly.
3. Tunable Blood Burn (L80+ endgame progression):
   - Characters at level 80+ can tune which high-impact Blood Burn skill fires
     when their Blood Bar reaches 100% (automatically in combat or on demand
     via 'bloodburn').
"""

from collections.abc import Mapping
import random
import time

# ---------------------------------------------------------------------------
# Stun configuration
# ---------------------------------------------------------------------------

INNATE_STUN_CHANCE = 0.04
EQ_BOSS_XP_THRESHOLD = 50_000
RAID_BOSS_XP_THRESHOLD = 500_000
MAX_STUN_ROUNDS = 2
CRIT_STUN_BONUS = 0.25
CRIT_STUN_BONUS_ASHEN = 0.12
CRIT_STUN_CAP = 0.80

# (min_bonus_at_L1, max_bonus_at_L50+)
GUILD_STUN_BONUS = {
    "ironbound": (0.06, 0.12),
    "berserker": (0.08, 0.15),
    "ashen_fist": (0.14, 0.24),
}

# Sensible percentage caps (Ashen Fist leads fighters without nonstop perma-stun).
GUILD_STUN_CAP = {
    "ashen_fist": 0.45,
    "berserker": 0.32,
    "ironbound": 0.28,
    "default": 0.18,
}

# ---------------------------------------------------------------------------
# Paralyze configuration (1 to 4 rounds)
# ---------------------------------------------------------------------------

PARALYZE_MIN_ROUNDS = 1
PARALYZE_MAX_ROUNDS = 4

PARALYZE_ABILITIES = {
    "paralyze": {
        "name": "Paralyze",
        "min_rounds": 2,
        "max_rounds": 4,
        "base_chance": 0.78,
        "apply_line": "Rigid arcane bands lock {target} completely in place ({rounds} rounds)!",
        "room_line": "{attacker} locks {target} in rigid paralysis!",
    },
    "hold person": {
        "name": "Hold Person",
        "min_rounds": 2,
        "max_rounds": 4,
        "base_chance": 0.75,
        "apply_line": "Your command freezes {target} where it stands ({rounds} rounds)!",
        "room_line": "{attacker} freezes {target} in place!",
    },
    "nerve strike": {
        "name": "Nerve Strike",
        "min_rounds": 1,
        "max_rounds": 3,
        "base_chance": 0.72,
        "apply_line": "Your strike deadens the nerves along {target}'s limbs ({rounds} rounds)!",
        "room_line": "{attacker} strikes a nerve cluster on {target}, locking its limbs!",
    },
    "mind shatter": {
        "name": "Mind Shatter",
        "min_rounds": 1,
        "max_rounds": 3,
        "base_chance": 0.70,
        "apply_line": "Psychic static fractures {target}'s focus, paralyzing it ({rounds} rounds)!",
        "room_line": "{target} goes rigid under {attacker}'s psychic assault!",
    },
    "static bind": {
        "name": "Static Bind",
        "min_rounds": 1,
        "max_rounds": 3,
        "base_chance": 0.70,
        "apply_line": "Crackling static locks {target}'s muscles solid ({rounds} rounds)!",
        "room_line": "Arcs of static bind {target} in place!",
    },
    "frost prison": {
        "name": "Frost Prison",
        "min_rounds": 2,
        "max_rounds": 4,
        "base_chance": 0.74,
        "apply_line": "Thick rime encases {target} in a prison of ice ({rounds} rounds)!",
        "room_line": "Rime encases {target} in a prison of ice!",
    },
    "staggering chi": {
        "name": "Staggering Chi",
        "min_rounds": 1,
        "max_rounds": 3,
        "base_chance": 0.75,
        "apply_line": "A surge of chi seals {target}'s stance completely ({rounds} rounds)!",
        "room_line": "{attacker}'s chi pulse locks {target} rigid!",
    },
    "binding hex": {
        "name": "Binding Hex",
        "min_rounds": 2,
        "max_rounds": 4,
        "base_chance": 0.72,
        "apply_line": "Dark sigils cinch tight around {target}, paralyzing it ({rounds} rounds)!",
        "room_line": "Binding sigils cinch tight around {target}!",
    },
    "petrifying gaze": {
        "name": "Petrifying Gaze",
        "min_rounds": 2,
        "max_rounds": 4,
        "base_chance": 0.76,
        "apply_line": "Stone creeps over {target}'s joints, locking it still ({rounds} rounds)!",
        "room_line": "Stone creeps over {target}'s joints, locking it still!",
    },
}

# ---------------------------------------------------------------------------
# Tunable Blood Burn (L80+)
# ---------------------------------------------------------------------------

BLOOD_BURN_TUNABLE_LEVEL = 80

BLOOD_BURN_SKILLS = {
    "blood_cleave": {
        "key": "blood_cleave",
        "name": "Blood Cleave",
        "mult": 3.6,
        "summary": "Sweeping crimson arc that hits your target hard and cleaves engaged foes for 65% splash.",
        "role": "AoE / multi-mob grind",
    },
    "stunning_palm": {
        "key": "stunning_palm",
        "name": "Stunning Palm",
        "mult": 3.2,
        "summary": "Focused crimson palm strike that delivers heavy burst and guarantees a stun.",
        "role": "Solo boss control / Martial Artist",
    },
    "crimson_siphon": {
        "key": "crimson_siphon",
        "name": "Crimson Siphon",
        "mult": 3.3,
        "summary": "Draining burst that restores 35% of damage dealt as HP and 15% as SP.",
        "role": "Sustain / attrition fights",
    },
    "titan_rend": {
        "key": "titan_rend",
        "name": "Titan Rend",
        "mult": 4.2,
        "summary": "Armor-shredding crimson strike that leaves the target sundered for 3 rounds.",
        "role": "Heavy single-target boss burn",
    },
    "arcane_overdrive": {
        "key": "arcane_overdrive",
        "name": "Arcane Overdrive",
        "mult": 3.8,
        "summary": "Channel your full Blood Bar into spell-scaled devastation and recover 25% max SP.",
        "role": "Endgame casters",
    },
    "iron_bulwark": {
        "key": "iron_bulwark",
        "name": "Iron Bulwark",
        "mult": 3.0,
        "summary": "Crushing counterblow that raises a 3-round crimson ward reducing incoming hits by 30%.",
        "role": "Party tanks / high-risk pulls",
    },
    "execution_flurry": {
        "key": "execution_flurry",
        "name": "Execution Flurry",
        "mult": 4.0,
        "summary": "Rapid DEX-driven crimson finisher that surges to 4.8x against foes under 35% HP.",
        "role": "DEX assassins and finishers",
    },
}

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _level(obj):
    try:
        return max(1, int(getattr(obj.db, "level", 1) or 1))
    except Exception:
        return 1


def _target_name(target):
    if target is None:
        return "your foe"
    try:
        if hasattr(target, "tier_name"):
            return target.tier_name()
    except Exception:
        pass
    try:
        return getattr(target.db, "short_name", None) or getattr(target, "key", "your foe")
    except Exception:
        return "your foe"


def _effective_stat(char, stat_key, default=10):
    if char is None:
        return default
    direct = None
    try:
        v = getattr(char.db, stat_key, None)
        if v is not None:
            direct = int(v)
    except Exception:
        direct = None
    try:
        from world import stat_engine

        val = stat_engine.stat(char, stat_key)
        if val is not None:
            val = int(val)
            # If char.db.<stat> was set directly outside char.db.stats, honor it.
            stats_dict = getattr(char.db, "stats", None)
            if direct is not None and not (isinstance(stats_dict, Mapping) and stat_key in stats_dict):
                return direct
            return val
    except Exception:
        pass
    if direct is not None:
        return direct
    return default


def _skill_pct(char, skill_name):
    """Read skill percentage (0 to 100+, supporting post-100% mastery)."""
    if char is None:
        return 0.0
    key_norm = str(skill_name).strip().lower()
    key_under = key_norm.replace(" ", "_")
    key_space = key_norm.replace("_", " ")
    try:
        skills = getattr(char.db, "skills", None) or {}
        if isinstance(skills, Mapping):
            for k in (key_norm, key_space, key_under):
                if k in skills:
                    val = skills[k]
                    if isinstance(val, dict):
                        raw = float(val.get("pct", val.get("level", 0)) or 0)
                    else:
                        raw = float(val or 0)
                    try:
                        from world import global_events

                        return float(global_events.effective_skill_mastery(char, skill_name, raw))
                    except Exception:
                        return raw
    except Exception:
        pass
    try:
        from world import global_events

        return float(global_events.effective_skill_mastery(char, skill_name, 0.0))
    except Exception:
        return 0.0


def classify_stun_guild(char):
    """Return 'ashen_fist', 'berserker', 'ironbound', or None for char."""
    if char is None:
        return None
    tokens = []
    for attr in ("guild", "subguild", "char_class", "second_guild"):
        try:
            v = getattr(char.db, attr, None)
            if v:
                tokens.append(str(v).lower())
        except Exception:
            pass
    try:
        gmap = getattr(char.db, "guilds", None)
        if isinstance(gmap, Mapping):
            tokens.extend(str(k).lower() for k in gmap.keys())
        elif isinstance(gmap, (list, tuple, set)):
            tokens.extend(str(k).lower() for k in gmap)
    except Exception:
        pass

    def _match(tok_list):
        joined = " | ".join(tok_list)
        if any(k in joined for k in ("ashen fist", "ashen_fist", "ashenfist", "martial artist", "martial_artist", "wyrmfist", "stillwater")):
            return "ashen_fist"
        if any(k in joined for k in ("berserker", "bloodreaver", "blood_reaver")):
            return "berserker"
        if any(k in joined for k in ("ironbound", "warrior", "bulwark of the crown", "oathknight")):
            return "ironbound"
        return None

    hit = _match(tokens)
    if hit:
        return hit

    try:
        from world import guild_spike

        mg = guild_spike.main_guild_of(char)
        if mg:
            return _match([str(mg).lower()])
    except Exception:
        pass
    return None


def is_raid_boss(target):
    """Return True for huge raid bosses (>= 500k XP or sovereign/divine boss)."""
    if target is None:
        return False
    try:
        xp = int(
            getattr(target.db, "xp_value", 0)
            or getattr(target.db, "xp_reward", 0)
            or getattr(target.db, "xp", 0)
            or 0
        )
        if xp >= RAID_BOSS_XP_THRESHOLD:
            return True
    except Exception:
        pass
    for flag in ("is_raid_boss", "is_sovereign_boss", "is_divine_avatar"):
        try:
            if bool(getattr(target.db, flag, False)):
                return True
        except Exception:
            pass
    return False


def is_equipment_boss(target):
    """Return True for equipment bosses under 500k XP (50k to 499k XP or boss-flagged)."""
    if target is None or is_raid_boss(target):
        return False
    try:
        xp = int(
            getattr(target.db, "xp_value", 0)
            or getattr(target.db, "xp_reward", 0)
            or getattr(target.db, "xp", 0)
            or 0
        )
        if xp >= EQ_BOSS_XP_THRESHOLD:
            return True
    except Exception:
        pass
    for flag in ("is_boss", "is_equipment_mob"):
        try:
            if bool(getattr(target.db, flag, False)):
                return True
        except Exception:
            pass
    try:
        rl = str(getattr(target.db, "room_lock", "") or "").strip().lower()
        if rl in ("engaged", "sealed"):
            return True
    except Exception:
        pass
    return False


def control_tier(target):
    """Classify target into 'raid_boss', 'eq_boss', or 'normal' for CC DR scaling."""
    if is_raid_boss(target):
        return "raid_boss"
    if is_equipment_boss(target):
        return "eq_boss"
    return "normal"


def _sync_stun_ndb(target, rounds):
    """Keep stun round counter and world/room_lock.py stun flags in sync."""
    rounds = max(0, int(rounds or 0))
    target.ndb.stunned_rounds = rounds
    target.ndb.stunned = rounds > 0
    target.ndb.stunned_until = (time.time() + rounds * 4.0) if rounds > 0 else 0.0


# ---------------------------------------------------------------------------
# 1. Stun System
# ---------------------------------------------------------------------------


def compute_stun_chance(attacker, target=None, is_crit=False):
    """Compute stun probability (0.0 to 1.0) for a melee hit.

    Critical hits add a bonus but stay a percentage below 100%. Hits combine the 4% innate chance, guild stun
    scaling (Ironbound, Berserker, Ashen Fist), DEX scaling, and stun skill
    mastery.
    """
    lvl = _level(attacker)
    frac = min(1.0, max(0.0, (lvl - 1) / 49.0))
    gkey = classify_stun_guild(attacker)

    guild_bonus = 0.0
    if gkey in GUILD_STUN_BONUS:
        lo, hi = GUILD_STUN_BONUS[gkey]
        guild_bonus = lo + (hi - lo) * frac

    dex = _effective_stat(attacker, "dex", default=10)
    if gkey == "ashen_fist":
        dex_bonus = min(0.16, max(0.0, (dex - 10) * 0.008))
    else:
        dex_bonus = min(0.04, max(0.0, (dex - 10) * 0.002))

    stun_pct = _skill_pct(attacker, "stun")
    if gkey == "ashen_fist":
        skill_bonus = min(0.20, (stun_pct / 100.0) * 0.14)
    else:
        skill_bonus = min(0.12, (stun_pct / 100.0) * 0.08)

    total = INNATE_STUN_CHANCE + guild_bonus + dex_bonus + skill_bonus
    cap = GUILD_STUN_CAP.get(gkey or "default", GUILD_STUN_CAP["default"])
    if is_crit:
        # Critical hits raise the stun chance but never guarantee a stun
        # (Sebastian: stun is a percentage chance, never perma-stun).
        total += CRIT_STUN_BONUS + (CRIT_STUN_BONUS_ASHEN if gkey == "ashen_fist" else 0.0)
        cap = min(CRIT_STUN_CAP, cap + 0.30)
    return max(0.0, min(cap, total))


def apply_stun(target, rounds=1, is_crit=False, attacker=None):
    """Apply stun rounds to target with anti-perma-stun DR across all monsters.

    Every monster gains post-stun immunity after a stun expires, scaling stricter
    from normal mobs (1 round) to equipment bosses (2 to 3 rounds) and raid bosses
    (2 to 5 rounds + shared hard-CC immunity so Paralyze + Stun cannot chain 3+
    uninterrupted locked rounds).

    Returns dict: {applied, rounds, resisted_dr, line, room_line}.
    """
    if target is None:
        return {"applied": False, "rounds": 0, "resisted_dr": False, "line": "", "room_line": ""}

    rounds = max(1, min(MAX_STUN_ROUNDS, int(rounds or 1)))
    tname = _target_name(target)
    aname = getattr(attacker, "key", "Someone") if attacker is not None else "Someone"
    tier = control_tier(target)

    # Reject stun if target is already stunned (cannot refresh/stack infinitely).
    current = int(getattr(target.ndb, "stunned_rounds", 0) or 0)
    if current > 0:
        return {
            "applied": False,
            "rounds": 0,
            "resisted_dr": True,
            "line": "%s is already reeling and cannot be stunned again yet." % tname,
            "room_line": "",
        }

    # Anti-perma-stun immunity applies to ALL monsters (stricter on bigger bosses).
    stun_immune = int(getattr(target.ndb, "stun_immune_rounds", 0) or 0)
    hard_cc_immune = int(getattr(target.ndb, "hard_cc_immune_rounds", 0) or 0)
    paralyzed_now = int(getattr(target.ndb, "paralyzed_rounds", 0) or 0)

    if stun_immune > 0:
        return {
            "applied": False,
            "rounds": 0,
            "resisted_dr": True,
            "line": "%s shakes off the stun, braced against another lock." % tname,
            "room_line": "",
        }

    if tier in ("eq_boss", "raid_boss") and (paralyzed_now > 0 or hard_cc_immune > 0):
        return {
            "applied": False,
            "rounds": 0,
            "resisted_dr": True,
            "line": "%s resists the stun, already braced against crowd control." % tname,
            "room_line": "",
        }

    if target.db.stun_resistance is not None:
        from world import gear_blessings
        resistance = gear_blessings.stun_resistance(target)
        if attacker is not None and attacker.ndb.ashen_bell_palm:
            resistance = 0.0
        if resistance >= 1.0 or (resistance > 0 and random.random() < resistance):
            return {
                "applied": False,
                "rounds": 0,
                "resisted_dr": False,
                "line": "Your foe resists the stun.",
                "room_line": "",
            }

    dr_count = int(getattr(target.ndb, "stun_dr_count", 0) or 0) + 1
    target.ndb.stun_dr_count = dr_count

    if tier == "raid_boss":
        rounds = 1
        target.ndb.pending_stun_immune = min(5, 1 + dr_count)
        target.ndb.pending_hard_cc_immune = max(
            int(getattr(target.ndb, "pending_hard_cc_immune", 0) or 0), 2
        )
    elif tier == "eq_boss":
        rounds = 1
        target.ndb.pending_stun_immune = min(3, 1 + dr_count)
        target.ndb.pending_hard_cc_immune = max(
            int(getattr(target.ndb, "pending_hard_cc_immune", 0) or 0), 1
        )
    else:
        # Normal mobs still receive a brief post-stun immunity window so no mob
        # can ever be perma-stunned nonstop.
        rounds = min(MAX_STUN_ROUNDS, rounds)
        target.ndb.pending_stun_immune = min(2, 1 if dr_count <= 2 else 2)

    new_rounds = min(MAX_STUN_ROUNDS, rounds)
    _sync_stun_ndb(target, new_rounds)
    try:
        from world import ashen_martial
        ashen_martial.on_stunned(target, attacker)
    except Exception:
        pass

    if is_crit:
        line = "Your critical blow stuns %s!" % tname
        room_line = "%s's critical blow stuns %s!" % (aname, tname)
    else:
        line = "Your strike stuns %s, leaving it reeling!" % tname
        room_line = "%s stuns %s!" % (aname, tname)

    return {
        "applied": True,
        "rounds": new_rounds,
        "resisted_dr": False,
        "line": line,
        "room_line": room_line,
    }


def check_stun_on_hit(attacker, target, is_crit=False, rng=None):
    """Evaluate and apply stun on a landed melee hit.

    Critical hits ALWAYS trigger stun (unless a >= 500k XP raid boss is in its
    brief post-stun diminishing-returns immunity window).
    """
    if attacker is None or target is None:
        return {"applied": False, "rounds": 0, "chance": 0.0, "resisted_dr": False, "line": "", "room_line": ""}

    chance = compute_stun_chance(attacker, target, is_crit=is_crit)
    roller = rng if rng is not None else random
    if roller.random() >= chance:
        return {
            "applied": False,
            "rounds": 0,
            "chance": chance,
            "resisted_dr": False,
            "line": "",
            "room_line": "",
        }

    gkey = classify_stun_guild(attacker)
    dex = _effective_stat(attacker, "dex", default=10)
    stun_pct = _skill_pct(attacker, "stun")
    rounds = 1
    if is_crit and gkey == "ashen_fist" and dex >= 18 and stun_pct >= 50:
        rounds = 2

    res = apply_stun(target, rounds=rounds, is_crit=is_crit, attacker=attacker)
    res["chance"] = chance
    return res


# ---------------------------------------------------------------------------
# 2. Paralyze System (1 to 4 rounds)
# ---------------------------------------------------------------------------


def normalize_ability_key(ability_key):
    if not ability_key:
        return ""
    return " ".join(str(ability_key).strip().lower().replace("_", " ").split())


def is_paralyze_ability(ability_key):
    return normalize_ability_key(ability_key) in PARALYZE_ABILITIES


def try_apply_paralyze(attacker, target, ability_key, rng=None, force=False):
    """Attempt to paralyze target for 1 to 4 rounds from a skill or spell.

    Returns dict: {applied, rounds, resisted_dr, line, room_line}.
    """
    key = normalize_ability_key(ability_key)
    spec = PARALYZE_ABILITIES.get(key)
    if spec is None or target is None:
        return {"applied": False, "rounds": 0, "resisted_dr": False, "line": "", "room_line": ""}

    tname = _target_name(target)
    aname = getattr(attacker, "key", "Someone") if attacker is not None else "Someone"
    roller = rng if rng is not None else random

    tier = control_tier(target)
    p_immune = int(getattr(target.ndb, "paralyze_immune_rounds", 0) or 0)
    hard_cc_immune = int(getattr(target.ndb, "hard_cc_immune_rounds", 0) or 0)
    stunned_now = int(getattr(target.ndb, "stunned_rounds", 0) or 0)

    if p_immune > 0:
        return {
            "applied": False,
            "rounds": 0,
            "resisted_dr": True,
            "line": "%s resists the paralysis, shrugging off the bind." % tname,
            "room_line": "",
        }
    if tier in ("eq_boss", "raid_boss") and (stunned_now > 0 or hard_cc_immune > 0):
        return {
            "applied": False,
            "rounds": 0,
            "resisted_dr": True,
            "line": "%s resists the paralysis, braced against chained control." % tname,
            "room_line": "",
        }

    if not force:
        skill_pct = _skill_pct(attacker, key)
        chance = float(spec["base_chance"]) + min(0.15, (skill_pct / 100.0) * 0.12)
        if tier == "raid_boss":
            chance = min(0.55, chance * 0.65)
        elif tier == "eq_boss":
            chance = min(0.70, chance * 0.80)
        else:
            chance = min(0.95, chance)
        if roller.random() >= chance:
            return {
                "applied": False,
                "rounds": 0,
                "resisted_dr": False,
                "line": "%s fights free of %s." % (tname, spec["name"]),
                "room_line": "",
            }

    lo = max(PARALYZE_MIN_ROUNDS, int(spec["min_rounds"]))
    hi = min(PARALYZE_MAX_ROUNDS, int(spec["max_rounds"]))
    rounds = roller.randint(lo, hi)
    if tier == "raid_boss":
        rounds = min(2, rounds)
        target.ndb.pending_paralyze_immune = 3
        target.ndb.pending_hard_cc_immune = max(
            int(getattr(target.ndb, "pending_hard_cc_immune", 0) or 0), 2
        )
    elif tier == "eq_boss":
        rounds = min(2, rounds)
        target.ndb.pending_paralyze_immune = 2
        target.ndb.pending_hard_cc_immune = max(
            int(getattr(target.ndb, "pending_hard_cc_immune", 0) or 0), 1
        )
    else:
        target.ndb.pending_paralyze_immune = 1

    existing = int(getattr(target.ndb, "paralyzed_rounds", 0) or 0)
    final_rounds = max(PARALYZE_MIN_ROUNDS, min(PARALYZE_MAX_ROUNDS, max(existing, rounds)))
    target.ndb.paralyzed_rounds = final_rounds
    target.ndb.paralyzed = True

    line = spec["apply_line"].format(target=tname, rounds=final_rounds)
    room_line = spec["room_line"].format(attacker=aname, target=tname, rounds=final_rounds)
    return {
        "applied": True,
        "rounds": final_rounds,
        "resisted_dr": False,
        "line": line,
        "room_line": room_line,
    }


def consume_control_turn(mob, attacker=None):
    """Consume one combat round of paralyze or stun on mob.

    Returns dict: {blocked, kind, remaining, lines, room_lines}.
    When blocked is True, the caller skips the mob's attack for this round.
    """
    if mob is None:
        return {"blocked": False, "kind": None, "remaining": 0, "lines": [], "room_lines": []}

    tname = _target_name(mob)

    # Tick down immunity windows when not currently locked.
    p_rounds = int(getattr(mob.ndb, "paralyzed_rounds", 0) or 0)
    s_rounds = int(getattr(mob.ndb, "stunned_rounds", 0) or 0)

    if p_rounds > 0:
        new_p = p_rounds - 1
        mob.ndb.paralyzed_rounds = new_p
        mob.ndb.paralyzed = new_p > 0
        if new_p == 0:
            pend = int(getattr(mob.ndb, "pending_paralyze_immune", 0) or 0)
            if pend > 0:
                mob.ndb.paralyze_immune_rounds = max(
                    int(getattr(mob.ndb, "paralyze_immune_rounds", 0) or 0), pend
                )
                mob.ndb.pending_paralyze_immune = 0
            h_pend = int(getattr(mob.ndb, "pending_hard_cc_immune", 0) or 0)
            if h_pend > 0:
                mob.ndb.hard_cc_immune_rounds = max(
                    int(getattr(mob.ndb, "hard_cc_immune_rounds", 0) or 0), h_pend
                )
                mob.ndb.pending_hard_cc_immune = 0
            line = "%s is paralyzed and cannot act, though the bind is fading." % tname
        else:
            line = "%s is paralyzed and cannot act (%d rounds left)." % (tname, new_p)
        return {
            "blocked": True,
            "kind": "paralyze",
            "remaining": new_p,
            "lines": [line],
            "room_lines": ["%s stands frozen in paralysis." % tname],
        }

    if s_rounds > 0:
        new_s = s_rounds - 1
        _sync_stun_ndb(mob, new_s)
        if new_s == 0:
            pend = int(getattr(mob.ndb, "pending_stun_immune", 0) or 0)
            if pend > 0:
                mob.ndb.stun_immune_rounds = max(
                    int(getattr(mob.ndb, "stun_immune_rounds", 0) or 0), pend
                )
                mob.ndb.pending_stun_immune = 0
            h_pend = int(getattr(mob.ndb, "pending_hard_cc_immune", 0) or 0)
            if h_pend > 0:
                mob.ndb.hard_cc_immune_rounds = max(
                    int(getattr(mob.ndb, "hard_cc_immune_rounds", 0) or 0), h_pend
                )
                mob.ndb.pending_hard_cc_immune = 0
        line = "%s reels from the stun and loses its attack!" % tname
        return {
            "blocked": True,
            "kind": "stun",
            "remaining": new_s,
            "lines": [line],
            "room_lines": ["%s staggers, stunned and unable to strike." % tname],
        }

    # Not locked: tick down post-control immunity counters on all monsters.
    s_imm = int(getattr(mob.ndb, "stun_immune_rounds", 0) or 0)
    if s_imm > 0:
        mob.ndb.stun_immune_rounds = s_imm - 1
    p_imm = int(getattr(mob.ndb, "paralyze_immune_rounds", 0) or 0)
    if p_imm > 0:
        mob.ndb.paralyze_immune_rounds = p_imm - 1
    h_imm = int(getattr(mob.ndb, "hard_cc_immune_rounds", 0) or 0)
    if h_imm > 0:
        mob.ndb.hard_cc_immune_rounds = h_imm - 1

    return {"blocked": False, "kind": None, "remaining": 0, "lines": [], "room_lines": []}


# ---------------------------------------------------------------------------
# 3. Tunable Blood Burn (L80+ Endgame Progression)
# ---------------------------------------------------------------------------


def can_tune_blood_burn(char):
    return _level(char) >= BLOOD_BURN_TUNABLE_LEVEL


def normalize_blood_burn_skill(name):
    if not name:
        return ""
    raw = "_".join(str(name).strip().lower().replace("-", " ").split())
    if raw in BLOOD_BURN_SKILLS:
        return raw
    for key, spec in BLOOD_BURN_SKILLS.items():
        if raw == spec["name"].lower().replace(" ", "_"):
            return key
    return ""


def get_tuned_blood_burn(char):
    if char is None or not can_tune_blood_burn(char):
        return None
    raw = getattr(char.db, "blood_burn_skill", None)
    key = normalize_blood_burn_skill(raw)
    return key or None


def set_tuned_blood_burn(char, skill_name):
    if not can_tune_blood_burn(char):
        return (
            False,
            "Blood Burn tuning unlocks at level %d (you are level %d)."
            % (BLOOD_BURN_TUNABLE_LEVEL, _level(char)),
        )
    key = normalize_blood_burn_skill(skill_name)
    if not key:
        valid = ", ".join(sorted(BLOOD_BURN_SKILLS.keys()))
        return False, "Unknown Blood Burn skill '%s'. Valid choices: %s." % (skill_name, valid)
    char.db.blood_burn_skill = key
    spec = BLOOD_BURN_SKILLS[key]
    return (
        True,
        "Blood Burn tuned to %s (%s). When your Blood Bar hits 100%% in combat, %s will unleash automatically."
        % (spec["name"], key, spec["name"]),
    )


def clear_tuned_blood_burn(char):
    char.db.blood_burn_skill = None
    return True, "Blood Burn tuning cleared. Your full Blood Bar will wait for manual activation."


def blood_burn_list_text(char=None):
    lines = ["Tunable Blood Burn skills (unlocks at level %d):" % BLOOD_BURN_TUNABLE_LEVEL]
    for key in sorted(BLOOD_BURN_SKILLS.keys()):
        spec = BLOOD_BURN_SKILLS[key]
        lines.append("  %-18s %-18s %s [%s]" % (key, spec["name"], spec["summary"], spec["role"]))
    if char is not None:
        cur = get_tuned_blood_burn(char)
        if cur:
            lines.append("Current tuning: %s (%s)" % (BLOOD_BURN_SKILLS[cur]["name"], cur))
        elif can_tune_blood_burn(char):
            lines.append("Current tuning: none (use 'bloodburn set <skill>' to tune).")
        else:
            lines.append("Your level: %d (tuning unlocks at level %d)." % (_level(char), BLOOD_BURN_TUNABLE_LEVEL))
    return "\n".join(lines)


def blood_burn_status_text(char):
    from world import blood_bar

    pct = blood_bar.blood_pct(char)
    lvl = _level(char)
    tuned = get_tuned_blood_burn(char)
    if tuned:
        spec = BLOOD_BURN_SKILLS[tuned]
        return (
            "Blood Bar: %d%% | Level: %d | Tuned skill: %s (%s)\n"
            "Effect: %s\n"
            "Use 'bloodburn list' to see all skills or 'bloodburn clear' to return to manual burn."
            % (pct, lvl, spec["name"], tuned, spec["summary"])
        )
    if lvl >= BLOOD_BURN_TUNABLE_LEVEL:
        return (
            "Blood Bar: %d%% | Level: %d | Tuned skill: none (manual default Blood Burn)\n"
            "Use 'bloodburn list' and 'bloodburn set <skill>' to tune your full Blood Bar."
            % (pct, lvl)
        )
    return (
        "Blood Bar: %d%% | Level: %d | Tuned skill: locked (unlocks at level %d)\n"
        "Reach 100%% Blood Bar and type 'bloodburn' or 'boom' in combat."
        % (pct, lvl, BLOOD_BURN_TUNABLE_LEVEL)
    )


def trigger_tuned_blood_burn(char, target, auto=False, rng=None):
    """Fire an L80+ player's tuned Blood Burn skill when Blood Bar is at 100%.

    Returns dict: {fired, skill, dmg, lines, room_lines}.
    """
    from world import blood_bar, combat

    empty = {"fired": False, "skill": None, "dmg": 0, "lines": [], "room_lines": []}
    if char is None or target is None:
        return empty
    if not can_tune_blood_burn(char):
        return empty
    skill_key = get_tuned_blood_burn(char)
    if not skill_key:
        return empty
    pct = blood_bar.blood_pct(char)
    if pct < blood_bar.MIN_BURN_PCT:
        return empty
    if not combat.is_monster(target) or target.location != char.location:
        return empty
    if int(getattr(target.db, "hp", 0) or 0) <= 0:
        return empty

    # Check divine avatar invulnerability before draining/damaging.
    try:
        from world import pantheon

        if pantheon.is_invulnerable_avatar(target):
            char.db.blood_bar = 0
            msg = (
                "You unleash %s from your full Blood Bar, yet %s is an IMMORTAL GOD! "
                "You need a God-Bane Relic (godbane) to strip its immortality first."
                % (BLOOD_BURN_SKILLS[skill_key]["name"], _target_name(target))
            )
            return {"fired": True, "skill": skill_key, "dmg": 0, "lines": [msg], "room_lines": []}
    except Exception:
        pass

    spec = BLOOD_BURN_SKILLS[skill_key]
    roller = rng if rng is not None else random
    low, high = combat.player_damage_range(char)
    base = roller.randint(max(low, 4), max(high, 6))
    mult = float(spec["mult"])

    if skill_key == "arcane_overdrive":
        int_stat = _effective_stat(char, "int", default=10)
        wis_stat = _effective_stat(char, "wis", default=10)
        caster_bonus = 1.0 + max(0.0, (max(int_stat, wis_stat) - 10) * 0.015)
        mult *= caster_bonus
    elif skill_key == "execution_flurry":
        cur_hp = int(getattr(target.db, "hp", 1) or 1)
        max_hp = max(1, int(getattr(target.db, "max_hp", cur_hp) or cur_hp))
        if (float(cur_hp) / max_hp) <= 0.35:
            mult = 4.8

    lvl = _level(char)
    dmg = max(10, int(round(base * mult)))
    # Endgame L80+ tuned Blood Burn cap: up to 4x level (above standard 3x cap).
    dmg = min(dmg, max(12, 4 * lvl))

    char.db.blood_bar = 0
    target.db.hp = int(target.db.hp) - dmg

    best = int(getattr(char.db, "best_hit", 0) or 0)
    if dmg > best:
        char.db.best_hit = dmg
    try:
        from world import player_stats

        player_stats.record_crit(char, target)
    except Exception:
        pass

    tname = _target_name(target)
    lines = [
        "|R[BLOOD BURN: %s]|n You channel your full Blood Bar into %s against %s for %d damage!"
        % (spec["name"].upper(), spec["name"], tname, dmg)
    ]
    room_lines = [
        "%s unleashes a tuned Blood Burn (%s) into %s for %d damage!"
        % (char.key, spec["name"], tname, dmg)
    ]

    # Skill-specific secondary effects
    if skill_key == "stunning_palm" and int(target.db.hp) > 0:
        st = apply_stun(target, rounds=2, is_crit=True, attacker=char)
        if st["line"]:
            lines.append(st["line"])
        if st["room_line"]:
            room_lines.append(st["room_line"])
    elif skill_key == "crimson_siphon":
        hp_gain = max(5, int(round(dmg * 0.35)))
        sp_gain = max(3, int(round(dmg * 0.15)))
        mx_hp = int(getattr(char.db, "max_hp", 100) or 100)
        char.db.hp = min(mx_hp, int(getattr(char.db, "hp", 0) or 0) + hp_gain)
        mx_sp = int(getattr(char.db, "max_sp", 0) or 0)
        if mx_sp > 0:
            char.db.sp = min(mx_sp, int(getattr(char.db, "sp", 0) or 0) + sp_gain)
        lines.append("Crimson Siphon restores %d HP and %d SP." % (hp_gain, sp_gain))
    elif skill_key == "titan_rend":
        target.ndb.titan_rend_rounds = 3
        lines.append("Titan Rend tears open %s's defenses for 3 rounds!" % tname)
    elif skill_key == "arcane_overdrive":
        mx_sp = int(getattr(char.db, "max_sp", 0) or 0)
        if mx_sp > 0:
            sp_gain = max(10, int(round(mx_sp * 0.25)))
            char.db.sp = min(mx_sp, int(getattr(char.db, "sp", 0) or 0) + sp_gain)
            lines.append("Arcane Overdrive surges %d SP back into your pool." % sp_gain)
    elif skill_key == "iron_bulwark":
        char.ndb.blood_bulwark_rounds = 3
        lines.append("A crimson bulwark hardens around you for 3 rounds (-30% incoming damage).")
    elif skill_key == "blood_cleave":
        engaged = list(getattr(char.ndb, "engaged_mobs", None) or [])
        splash = max(5, int(round(dmg * 0.65)))
        hit_others = 0
        for mob in engaged:
            if mob is target or mob is None or mob.location != char.location:
                continue
            if int(getattr(mob.db, "hp", 0) or 0) <= 0:
                continue
            mob.db.hp = int(mob.db.hp) - splash
            hit_others += 1
            lines.append("Blood Cleave tears through %s for %d splash damage!" % (_target_name(mob), splash))
            if int(mob.db.hp) <= 0:
                combat.monster_died(char, mob, keep_engaged=True)
        if hit_others:
            room_lines.append("%s's Blood Cleave slashes across %d other foes!" % (char.key, hit_others))

    if not auto and int(target.db.hp) <= 0:
        combat.monster_died(char, target)

    return {"fired": True, "skill": skill_key, "dmg": dmg, "lines": lines, "room_lines": room_lines}
