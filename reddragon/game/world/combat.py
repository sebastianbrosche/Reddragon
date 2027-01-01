"""
Playable combat and experience for HOLM.

Combat runs in 3 second rounds driven by a Twisted LoopingCall. Each round
both sides trade one to three blows, with hits, misses, dodges, body
locations and occasional critical hits, in the style of Sebastian's classic
MUD combat log. Walking out of the room (or fleeing) ends the fight.

Players heal slowly while out of combat. A player who falls to 0 HP wakes
safely in the Adventurer Guild Entrance with full HP.
"""

import random
import time

ROUND_SECONDS = 3.0
BASE_MAX_HP = 60
HP_PER_LEVEL = 10
REGEN_FRACTION = 0.08      # of max HP every maintenance tick (5 s) out of combat
REGEN_MIN = 3

BODY_PARTS = ["ribcage", "shoulder", "leg", "head", "forearm", "torso", "chest",
              "thigh", "knee", "neck", "hand", "side", "hip", "jaw"]

PLAYER_HIT_VERBS = ["lightly hits", "hits", "smacks", "strikes", "slashes", "bashes", "slams"]
MONSTER_HIT_VERBS = ["lightly hits", "hits", "scratches", "claws", "mauls", "slams"]
MISS_LINES = [
    ("{A} mismanages the attack on {D}.", "{A} mismanage the attack on {D}."),
    ("{A} swings wildly at {D} and hits nothing but air.", "{A} swing wildly at {D} and hit nothing but air."),
    ("{A} slips and misses {D}.", "{A} slip and miss {D}."),
    ("{A} trips and misses {D}.", "{A} trip and miss {D}."),
    ("{A} fumbles the attack on {D}.", "{A} fumble the attack on {D}."),
]

SECOND_PERSON_VERBS = {
    "lightly hits": "lightly hit", "hits": "hit", "smacks": "smack", "strikes": "strike",
    "slashes": "slash", "bashes": "bash", "slams": "slam", "scores": "score",
}
# (mob dodges the player, player dodges the mob). Kept under 36 columns.
DODGE_LINES = [
    ("{D} spins and dodges {A}.", "{D} spin and dodge {A}."),
    ("{D} does a split and dodges it.", "{D} do a split and dodge it."),
    ("{D} ducks low and dodges {A}.", "{D} duck low and dodge {A}."),
    ("{D} leaps aside and dodges {A}.", "{D} leap aside and dodge {A}."),
]

_loops = {}   # player id -> LoopingCall


# ------------------------------------------------------------ player stats
def xp_to_next(level):
    """Experience needed to finish the given level, from the canonical curve.

    The step from `level` to `level + 1` costs xp_for_level(level + 1), so the
    kill prompt, score and Achman's advance all agree (Level 2 costs 208).
    """
    from world.v4_core import xp_for_level

    return int(xp_for_level(int(level) + 1))


def ensure_player_stats(char):
    if char.db.level is None:
        char.db.level = 1
    if char.db.xp is None:
        char.db.xp = 0
    if char.db.kills is None:
        char.db.kills = 0
    if char.db.max_hp is None:
        char.db.max_hp = BASE_MAX_HP + HP_PER_LEVEL * (int(char.db.level) - 1)
    if char.db.hp is None:
        char.db.hp = int(char.db.max_hp)
    if char.db.bronze is None:
        char.db.bronze = 0
    if char.db.combat_settings is None:
        char.db.combat_settings = dict(DEFAULT_COMBAT_SETTINGS)
    if char.db.report_crit is None:
        char.db.report_crit = True


DEFAULT_COMBAT_SETTINGS = {
    "report": True,
    "attack": True,
    "defend": True,
    "tank": True,
    "percent": True,
    "blocks": True,
    "reporter": True,
    "iom_display_version": 1,
    "number": True,
    "silent": False,
    "silent_generic": False,
    "silent_start_use": False,
    "silent_finish_use": False,
    "silent_words": False,
    "silent_skill_action": False,
    "silent_round": False,
    "silent_generic_other": False,
    "silent_start_use_other": False,
    "silent_finish_use_other": False,
    "silent_words_other": False,
    "silent_skill_action_other": False,
}

COMBAT_STATUS_ROWS = (
    ("Attacking", "attack"),
    ("Defending", "defend"),
    ("Tanking", "tank"),
    ("Percent", "percent"),
    ("Blocks", "blocks"),
    ("Reporter", "reporter"),
    ("Number", "number"),
    ("Silent (generic)", "silent_generic"),
    ("Silent (start use)", "silent_start_use"),
    ("Silent (finish use)", "silent_finish_use"),
    ("Silent (words)", "silent_words"),
    ("Silent (skill action)", "silent_skill_action"),
    ("Silent (round)", "silent_round"),
    ("Silent (generic other)", "silent_generic_other"),
    ("Silent (start use other)", "silent_start_use_other"),
    ("Silent (finish use other)", "silent_finish_use_other"),
    ("Silent (words other)", "silent_words_other"),
    ("Silent (skill action other)", "silent_skill_action_other"),
)

SILENT_SETTING_KEYS = tuple(key for _, key in COMBAT_STATUS_ROWS if key.startswith("silent_"))


def settings(char):
    ensure_player_stats(char)
    s = dict(DEFAULT_COMBAT_SETTINGS)
    raw = dict(char.db.combat_settings or {})
    s.update(raw)
    if raw.get("iom_display_version") != 1:
        # Enable the new displays once for everyone, preserving later choices.
        s["blocks"] = True
        s["report"] = True
        s["reporter"] = True
        s["iom_display_version"] = 1
        char.db.combat_settings = dict(s)
    else:
        s["reporter"] = bool(s.get("report", True))
    rc = getattr(char.db, "report_crit", None)
    s["crit_report"] = True if rc is None else bool(rc)
    return s


def format_combat_status(char):
    """Render the canonical IOM 'combat status' table with 28-char padded labels."""
    s = settings(char)
    lines = ["Combat settings:"]
    lines.append("%-28s : %s" % ("Combat status", "On" if s.get("report", True) else "Off"))
    for label, key in COMBAT_STATUS_ROWS:
        state = "On" if s.get(key, False) else "Off"
        lines.append("%-28s : %s" % (label, state))
    return "\n".join(lines)


CONDITION_COLORS = {
    "in excellent shape": "|g",
    "in good shape": "|g",
    "suffering from minor cuts": "|b",
    "suffering from minor cuts and bruises": "|b",
    "somewhat hurt": "|b",
    "not in good shape": "|y",
    "in bad shape": "|m",
    "in very bad shape": "|r",
    "in awful shape": "|r",
}

CONDITION_REPORTS = {
    "in excellent shape": "is in excellent condition",
    "in good shape": "is in good condition",
    "suffering from minor cuts": "has some minor cuts",
    "suffering from minor cuts and bruises": "has some minor cuts",
    "somewhat hurt": "is somewhat hurt",
    "not in good shape": "is not in good shape",
    "in bad shape": "is in bad shape",
    "in very bad shape": "is in very bad shape",
    "in awful shape": "is in awful condition",
}


def _combat_condition(obj):
    from world import player_stats

    hp = max(0, int(getattr(obj.db, "hp", 0) or 0))
    mx = int(getattr(obj.db, "max_hp", 0) or 0)
    pct = (100.0 * hp / mx) if mx > 0 else 100.0
    condition = player_stats.health_condition_for_pct(pct)
    return condition, CONDITION_COLORS[condition]


def _condition_block(obj, letter="A", restore=""):
    color = "|r" if letter == "A" else "|b"
    return "%s%s|n%s" % (color, letter, restore)


def endgame_multi_attack_profile(target):
    """Return multi-attack calibration profile for ~200k+ XP endgame monsters, else None.

    An endgame monster (e.g. Undead Blue Dragon at 200,000+ XP or level 75+)
    swings 6 to 9 times per round landing ~14 to 15 damage per hit (~4-5% of a
    high-level player's HP) with realistic misses, dodges, and fumbles.
    """
    if target is None or not hasattr(target, "db"):
        return None
    xp = int(getattr(target.db, "xp_reward", 0) or 0)
    lvl = int(getattr(target.db, "level", 1) or 1)
    if xp >= 150_000 or lvl >= 75:
        return {
            "min_swings": 6,
            "max_swings": 9,
            "dmg_min": 14,
            "dmg_max": 16,
        }
    return None


def is_monster(obj):
    return bool(obj) and bool(getattr(obj.db, "is_monster", False)) and obj.location is not None


_RANK_PREFIX_TIERS = (
    ("boss", 6),
    ("sovereign", 6),
    ("champion", 6),
    ("elite", 5),
    ("relentless", 4),
    ("dreaded", 4),
    ("veteran", 3),
    ("battle-scarred", 3),
    ("grizzled", 3),
    ("hardened", 2),
    ("experienced", 2),
    ("seasoned", 1),
)


def monster_rank_order(mob):
    """Sort key (rank_tier, level, hp) so weakest/normal mobs always come first."""
    if mob is None:
        return (99, 999, 999999)
    db = getattr(mob, "db", None)
    lvl = int(getattr(db, "level", 1) or 1) if db is not None else 1
    hp = int(getattr(db, "hp", 0) or 0) if db is not None else 0
    if db is not None and (getattr(db, "is_boss", False) or getattr(db, "sovereign_boss", False)):
        return (6, lvl, hp)
    parts = [str(getattr(mob, "key", "") or "")]
    if db is not None:
        parts.append(str(getattr(db, "short_name", "") or ""))
    try:
        if hasattr(mob, "tier_name"):
            parts.append(str(mob.tier_name() or ""))
    except Exception:
        pass
    blob = " ".join(parts).lower()
    rank_tier = 0
    for word, tier_val in _RANK_PREFIX_TIERS:
        if word in blob:
            rank_tier = max(rank_tier, tier_val)
    return (rank_tier, lvl, hp)


def is_attackable_mob(obj):
    """True for room monsters safe for 'kill all' (skips peaceful town NPCs, guards, players)."""
    if not is_monster(obj):
        return False
    db = getattr(obj, "db", None)
    if db is None:
        return False
    for flag in ("is_shopkeeper", "is_guildmaster", "is_peaceful", "no_attack", "peaceful", "city_guard", "is_guard"):
        if getattr(db, flag, False):
            return False
    try:
        from world.dog_companion import is_companion
        if is_companion(obj):
            return False
    except Exception:
        pass
    if getattr(db, "necro_minion", False):
        return False
    try:
        from world import hell_overhaul
        if hell_overhaul.is_city_guard(obj):
            return False
    except Exception:
        pass
    key_low = str(getattr(obj, "key", "") or "").strip().lower()
    if any(n in key_low for n in ("gnosis", "achman", "guildmaster", "shopkeeper", "keeper")):
        return False
    return True


def weapon_bonus(char):
    """Damage bonus from the wielded weapon(s), scaled gently for Level 1 starters."""
    try:
        from world import extreme_classes

        if extreme_classes.gear_bonuses_blocked(char):
            return 0
    except Exception:
        pass
    bonus = 0
    for obj in char.contents:
        if not getattr(obj.db, "wielded", False):
            continue
        stats = obj.db.stats if isinstance(obj.db.stats, dict) else {}
        dmg_b = 0
        try:
            dmg_b = int(obj.db.damage_bonus or 0)
        except Exception:
            pass
        tp_b = 0
        try:
            tp_b = int(float(stats.get("tp", 0))) // 8
        except Exception:
            pass
        bonus += max(1, dmg_b + tp_b)
    return bonus


def armor_reduction(char):
    """Mitigation from worn armor: 1 per piece, plus 1 for physical resistance."""
    try:
        from world import extreme_classes

        if extreme_classes.gear_bonuses_blocked(char):
            return 0
    except Exception:
        pass
    reduction = 0
    for obj in char.contents:
        if not getattr(obj.db, "worn_slot", None):
            continue
        reduction += 1
        stats = obj.db.stats if isinstance(obj.db.stats, dict) else {}
        if "phys" in str(stats.get("resists", "")):
            reduction += 1
        try:
            reduction += int(obj.db.armor_bonus or 0)
        except Exception:
            pass
    try:
        from world.jeweler import charm_ac_bonus
        reduction += int(charm_ac_bonus(char) or 0)
    except Exception:
        pass
    return min(reduction, 14)


def player_damage_range(char):
    """Return (low, high) melee damage per swing, including graded martial scaling."""
    low, high = _base_player_damage_range(char)
    try:
        from world import overcap_play

        _oc = overcap_play.damage_mult(char, ("attack", "unarmed strike", "unarmed_strike"))
        if _oc > 1.0:
            low = max(1, int(round(low * _oc)))
            high = max(low, int(round(high * _oc)))
    except Exception:
        pass
    from world import monster_grading

    try:
        from world import guild_spike

        spike = guild_spike.martial_mult(char)
        if spike > 1.0:
            low = max(1, int(round(low * spike)))
            high = max(low, int(round(high * spike)))
            low, high = guild_spike.lift_martial_range(char, low, high)
    except Exception:
        pass
    low, high = monster_grading.graded_martial_range(char, low, high)
    from world import high_combat
    low, high = high_combat.player_range(char, low, high)
    wielded = [o for o in char.contents if getattr(o.db, "wielded", False)]
    if wielded:
        from world.guild_weapons import is_family

        if is_family(wielded[0], "wand"):
            # Wands channel spells; their melee blows are light.
            low = max(1, int(round(low * 0.7)))
            high = max(low, int(round(high * 0.7)))
    return low, high


def _base_player_damage_range(char):
    """Return (low, high) melee damage per swing.

    Bare-handed untrained fighters scale modestly by level, racial STR, and
    racial size so a Level 6 bare-handed Kobold hits for roughly 2 to 5 rather
    than 10s. Wielding a weapon or training Martial Artist unarmed strike
    unlocks full scaling.
    """
    ensure_player_stats(char)
    level = max(1, int(char.db.level or 1))
    bonus = weapon_bonus(char)
    unarmed_skill = _trained_skill_pct(char, "unarmed strike", "unarmed_strike", "martial arts")
    try:
        from world import stat_engine

        stat_bonus = stat_engine.melee_damage_bonus(char)
    except Exception:
        stat_bonus = 0

    # Calibrated so a 20-damage critical hit is a Level 40 to 50 milestone.
    # Early-game Level 1-10 normal hits sit around 1 to 4 (1 to 3 for bare-handed Kobolds).
    soft_stat = max(-1, min(3, stat_bonus // 2))
    if bonus == 0 and unarmed_skill <= 0:
        low = 1 + (level - 1) // 14
        high = 3 + (level - 1) // 8
        size_pen = 0
        try:
            from world import races as _races

            if _races.is_small_race(char):
                size_pen = -1
        except Exception:
            pass
        low = max(1, low + soft_stat + (size_pen if low > 1 else 0))
        high = max(low + (1 if level >= 4 else 0), high + soft_stat + size_pen)
        return low, max(low, high)

    low = 1 + (level - 1) // 7 + (bonus // 4)
    high = 3 + (level - 1) // 5 + (bonus // 2)
    low = max(1, low + soft_stat)
    high = max(low, high + soft_stat)
    return low, high


def _trained_skill_pct(char, *names):
    """Return highest trained percentage (>0) among candidate skill names, or 0."""
    best = 0
    skills = getattr(char.db, "skills", None)
    if hasattr(skills, "items"):
        norm_targets = set()
        for n in names:
            low = str(n).strip().lower()
            norm_targets.add(low)
            norm_targets.add(low.replace("_", " "))
            norm_targets.add(low.replace(" ", "_"))
        for k, v in skills.items():
            kl = str(k).strip().lower()
            if kl in norm_targets:
                try:
                    best = max(best, int(v or 0))
                except (TypeError, ValueError):
                    pass
    try:
        from world import prestige
        if hasattr(prestige, "skill_level"):
            for n in names:
                for variant in (n, n.replace("_", " "), n.replace(" ", "_")):
                    val = int(prestige.skill_level(char, variant) or 0)
                    if val > best:
                        best = val
    except Exception:
        pass
    try:
        from world import global_events

        skill_key = names[0] if names else ""
        return int(global_events.effective_skill_mastery(char, skill_key, best))
    except Exception:
        return best


def player_swing_count(char, rng=None):
    """Number of melee swings this round.

    Untrained players ALWAYS swing strictly once per round. Extra swings are
    gated behind trained double_hit, multi_hit, or dual_wield skills.
    """
    rng = rng or random
    swings = 1
    dh = _trained_skill_pct(char, "double_hit", "double hit")
    if dh > 0 and rng.random() < min(0.85, 0.25 + dh / 140.0):
        swings += 1
    mh = _trained_skill_pct(char, "multi_hit", "multi hit")
    if mh > 0 and rng.random() < min(0.75, 0.15 + mh / 150.0):
        swings += 1
    dw = _trained_skill_pct(char, "dual_wield", "dual wield")
    if dw > 0:
        wielded_count = sum(1 for obj in getattr(char, "contents", []) if getattr(obj.db, "wielded", False))
        if wielded_count >= 2 and rng.random() < min(0.85, 0.30 + dw / 140.0):
            swings += 1
    return swings


def player_crit_mult(char):
    """Critical strike multiplier, scaled so 20-damage crits are a Level 40-50 milestone."""
    level = max(1, int(getattr(char.db, "level", 1) or 1))
    if level <= 10:
        return 1.5
    if level <= 25:
        return 1.65
    if level <= 39:
        return 1.8
    return 2.0


# ------------------------------------------------------------ formatting
def crit_report_enabled(s):
    """Player preference for the 'You score a CRITICAL hit!' suffix (default on)."""
    if isinstance(s, dict) and "crit_report" in s:
        return bool(s.get("crit_report"))
    return True


def _pct_max(target, dmg):
    """Percentage displayed for a hit is its share of the victim's maximum HP."""
    return float(max(1, int(target.db.max_hp or 1)))


def _prefix(amount, target_max, s, crit=False, base_color="", attacker=None, defender=None, own_hit=True):
    from world.combat_display import damage_tier, damage_percent
    parts = []
    if s.get("number", True):
        tier = damage_tier(amount)
        number = "%2d" % tier if tier >= 10 else " %d" % tier
        if crit:
            parts.append("[|c%s|n%s]" % (number, base_color))
        else:
            parts.append("[%s]" % number)
    if s.get("blocks", True) and (own_hit or (attacker is not None and defender is not None)):
        parts.append("%s/%s" % (
            _condition_block(attacker, "A", base_color),
            _condition_block(defender, "D", base_color),
        ))
    if s.get("percent", True):
        maximum = target_max
        if defender is not None and getattr(defender, "db", None) is not None and defender.db.max_hp:
            maximum = int(defender.db.max_hp)
        pct = damage_percent(amount, maximum)
        number = "%d" % pct
        parts.append("(%s%s%%)" % (" " * max(0, 3 - len(number)), number))
    return (" ".join(parts) + " ") if parts else ""


import re as _re
_ANSI_TAG_RE = _re.compile(r"\|[a-zA-Z0-9!\*\-\_=\[\]]")


def _visible_len(text):
    return len(_ANSI_TAG_RE.sub("", str(text or "")))


# Sebastian 29 Dec 20:17: kick hits for 10 to 12 become Chuck Norris kicks.
CHUCK_NORRIS_KICKS = (
    'You Chuck Norris kick %(t)s in the face.',
    'You kick %(t)s in the face. Chuck Norris nods.',
    'You kick %(t)s in the face. Chuck Norris approved.',
    'You roundhouse %(t)s in the face. Somewhere, Chuck Norris smiles.',
    'You kick %(t)s in the face. Chuck Norris sheds a single tear.',
    'You Chuck Norris kick %(t)s. Its face files a complaint.',
    'You kick %(t)s in the face. Chuck Norris writes your name down.',
    'You kick %(t)s in the face so hard Chuck Norris feels it.',
    'You Chuck Norris kick %(t)s in the face. Texas Ranger certified.',
    'You kick %(t)s in the face. Chuck Norris slow claps.',
    'You kick %(t)s in the face. Chuck Norris calls it a decent start.',
    'You Chuck Norris kick %(t)s. Its ancestors felt that.',
    'You kick %(t)s in the face. Chuck Norris gives a thumbs up.',
    'You kick %(t)s in the face. Chuck Norris has seen worse. Barely.',
    'You Chuck Norris kick %(t)s in the face. The beard of approval.',
    'You kick %(t)s in the face. Chuck Norris adds it to the reel.',
    'You kick %(t)s in the face. Chuck Norris did not even have to help.',
    'You Chuck Norris kick %(t)s in the face. Gravity takes notes.',
    'You kick %(t)s in the face. Chuck Norris approves. Reluctantly.',
    'You kick %(t)s in the face. Chuck Norris says nothing. That is praise.',
    'You Chuck Norris kick %(t)s. Its face moves to a new address.',
)


def _hit_line(attacker_name, defender_name, verb, part, amount, target_max, s, crit, target=None, called_shot=False, attacker=None, defender=None):
    if attacker_name == "You":
        verb = SECOND_PERSON_VERBS.get(verb, verb)
    # Combat text is plain grey; the A/D marker carries the attack colours.
    if attacker_name == "You" or defender_name == "you":
        base = "|w"
    else:
        base = ""
    from world import combat_prose

    if defender is None:
        defender = target
    if attacker_name == "You" and combat_prose.is_stompable_roach(defender):
        return combat_prose.format_roach_stomp_hit(defender, amount, s)
    pref = _prefix(amount, target_max, s, crit=crit, base_color=base, attacker=attacker, defender=defender,
                   own_hit=(attacker_name == "You"))
    dmg = int(amount or 0)
    max_cols = 72 if (dmg >= 7 or crit or called_shot) else 36
    short_amorph = dmg < 7 and not crit and not called_shot
    phrase = combat_prose.format_hit_phrase(
        attacker_name, verb, defender_name, part, target=target, short=short_amorph
    )
    line = pref + phrase
    # Sebastian 29 Dec 20:17: a kick that lands for 10 to 12 is a Chuck Norris kick.
    if attacker_name == "You" and 10 <= dmg <= 12 and "kick" in str(verb or "").lower():
        faceless = False
        try:
            from world import anatomy
            faceless = bool(target is not None and anatomy.is_amorphous(target))
        except Exception:
            pass
        if not faceless:
            import random as _r
            phrase = _r.choice(CHUCK_NORRIS_KICKS) % {"t": defender_name}
            line = pref + phrase
    # Enforce mobile portrait column budgets: 1-6 dmg <= 36 cols, 7+ dmg <= 72 cols (max 2 rows).
    if _visible_len(line) > max_cols and part:
        plain_phrase = combat_prose.format_hit_phrase(
            attacker_name, verb, defender_name, "", target=target
        )
        if _visible_len(pref + plain_phrase) <= max_cols:
            line = pref + plain_phrase
    if _visible_len(line) > 72:
        plain_phrase = combat_prose.format_hit_phrase(
            attacker_name, verb, defender_name, "", target=target
        )
        line = pref + plain_phrase

    hit_out = ("%s%s|n" % (base, line)) if base else line
    if crit and crit_report_enabled(s):
        crit_banner = "%s %s a CRITICAL hit!" % (
            attacker_name, "score" if attacker_name == "You" else "scores"
        )
        if base:
            crit_banner = "%s%s|n" % (base, crit_banner)
        return "%s\n%s" % (crit_banner, hit_out)
    return hit_out


def _verb_for(verbs, amount, low, high):
    if high <= low:
        idx = len(verbs) // 2
    else:
        idx = int((amount - low) / float(high - low) * (len(verbs) - 1) + 0.5)
    return verbs[max(0, min(len(verbs) - 1, idx))]


# ------------------------------------------------------------ stamina (EP)
CROWD_EP_PER_FOE = 1     # EP per round for each engaged foe beyond the first
EXTRA_STRIKE_EP = 2     # EP per flurry or whirlwind extra strike
EXHAUSTED_DAMAGE_MULT = 0.5

EXHAUSTED_HINTS = (
    "You are out of endurance. Rest, or drink an endurance potion.",
    "Your arms feel like wet rope. Rest or drink an endurance potion.",
    "No endurance left. Sit down before the floor does it for you.",
    "You are spent. Rest a while, or drink an endurance potion.",
    "Your lungs file a formal complaint. Rest or drink an endurance potion.",
    "Nothing left in the tank. Rest, or find an endurance potion.",
    "You swing like a tired clerk. Rest or drink an endurance potion.",
    "Endurance gone. Rest, or drink an endurance potion.",
    "Your legs vote for a nap. Rest or drink an endurance potion.",
    "Out of breath and out of steam. Rest, or drink an endurance potion.",
    "You are running on spite alone. Rest or drink an endurance potion.",
    "Too tired to run. Rest, or drink an endurance potion.",
    "Your body asks for a chair. Rest or drink an endurance potion.",
    "Spent. Rest a moment, or drink an endurance potion.",
    "The well is dry. Rest, or drink an endurance potion.",
    "You wheeze like an old bellows. Rest or drink an endurance potion.",
    "No endurance left for heroics. Rest or drink an endurance potion.",
    "Even your shadow looks tired. Rest, or drink an endurance potion.",
    "Empty. Rest, or drink an endurance potion.",
    "You need a breather. Rest, or drink an endurance potion.",
    "Endurance: none. Rest, or drink an endurance potion.",
    "Your knees suggest surrender. Rest or drink an endurance potion.",
)


def ensure_ep(char):
    """Make sure EP and max EP exist, using the canonical stat pools."""
    if char.db.max_ep is None or char.db.ep is None:
        try:
            from world import stat_engine

            stat_engine.apply_canonical_pools(char)
        except Exception:
            pass
    if char.db.max_ep is None:
        char.db.max_ep = 60
    if char.db.ep is None:
        char.db.ep = int(char.db.max_ep)
    return int(char.db.ep or 0)


def is_exhausted(char):
    """True when the character tracks EP and has none left."""
    try:
        if getattr(char.db, "ep", None) is None:
            return False
        return int(char.db.ep or 0) <= 0
    except Exception:
        return False


def exhausted_hint(char):
    idx = int(getattr(char.ndb, "exhausted_hint_idx", 0) or 0)
    char.ndb.exhausted_hint_idx = idx + 1
    return EXHAUSTED_HINTS[idx % len(EXHAUSTED_HINTS)]


def spend_ep(char, amount):
    """Spend EP. Returns True if it was paid. At 0 EP shows one short hint."""
    amount = max(0, int(amount or 0))
    if amount == 0:
        return True
    ep = ensure_ep(char)
    if ep < amount:
        char.db.ep = 0
        if not getattr(char.ndb, "exhausted_hint_shown", False):
            char.ndb.exhausted_hint_shown = True
            char.msg(exhausted_hint(char))
        return False
    char.db.ep = ep - amount
    if char.db.ep <= 0:
        if not getattr(char.ndb, "exhausted_hint_shown", False):
            char.ndb.exhausted_hint_shown = True
            char.msg(exhausted_hint(char))
    else:
        char.ndb.exhausted_hint_shown = False
    return True


def apply_exhaustion(char, dmg):
    """Halve damage while out of endurance."""
    if is_exhausted(char):
        return max(1, int(round(dmg * EXHAUSTED_DAMAGE_MULT)))
    return dmg


MULTI_STRIKE_GUILDS = {"Nightblade": "flurry", "Ashen Fist": "whirlwind"}


def dex_extra_cap(char):
    """DEX tier cap on extra strikes: under 8 none, 8 to 11 one, then +1 per 2 DEX, 18+ five."""
    try:
        from world import stat_engine

        dex = int(stat_engine.stat(char, "DEX"))
    except Exception:
        dex = 10
    if dex < 8:
        return 0
    return max(1, min(5, (dex - 6) // 2))


def multi_strike_skill(char):
    """(skill name, pct) of flurry or whirlwind if the guild allows it, else (None, 0)."""
    try:
        from world import prestige

        guilds = set()
        cls = prestige.char_class(char)
        guilds.add(cls)
        for g in list(getattr(char.db, "main_guilds", None) or []):
            guilds.add(g)
        fg = prestige.freestanding_guild(char)
        if fg:
            guilds.add(fg)
        best = (None, 0)
        for g, skill in MULTI_STRIKE_GUILDS.items():
            if g in guilds and prestige.knows(char, skill):
                pct = prestige.mastery(char, skill)
                if pct > best[1]:
                    best = (skill, pct)
        return best
    except Exception:
        return (None, 0)


def multi_strike_count(char):
    """Extra foes struck per round: floor(skill% / 20), capped by DEX tier."""
    skill, pct = multi_strike_skill(char)
    if not skill:
        return 0
    return max(0, min(int(pct) // 20, dex_extra_cap(char)))


# ------------------------------------------------------------ combat state
def in_combat(char):
    target = char.ndb.combat_target
    return target is not None and is_monster(target) and target.location == char.location


def stop_combat(char, message=None, keep_queue=False):
    if char.db.race and str(char.db.race).lower() == "ettin":
        for _m in ([char.ndb.combat_target] + list(char.ndb.engaged_mobs or [])):
            if _m is not None and getattr(_m, "pk", None):
                _m.ndb.ettin_seen_target = None
    if getattr(char.ndb, "ashen_martial_active", False) or getattr(char.ndb, "ashen_windup", None):
        from world import ashen_martial
        ashen_martial.on_stop(char)
    loop = _loops.pop(char.id, None)
    if loop is not None and loop.running:
        loop.stop()
    char.ndb.combat_target = None
    char.ndb.combat_round = 0
    char.ndb.darwin_notice_seen = set()
    if getattr(char.ndb, "openings_fight", None) or getattr(char.ndb, "openings_rolled", False):
        from world import openings
        openings.clear(char)
    if not keep_queue:
        char.ndb.combat_queue = []
        char.ndb.engaged_mobs = []
    if message:
        char.msg(message)
    if _chanting(char):
        from world import spell_chant

        spell_chant.sync_clock(char)


def _chanting(char):
    from world import spell_chant

    return bool(spell_chant.ACTIVE) and spell_chant.pending(char) is not None


def disengage_if_left(char, source_location):
    if char.ndb.combat_target is not None and char.location != source_location:
        stop_combat(char, "You leave the fight behind.")


def _alive_foe(char, mob):
    return (
        mob is not None and is_monster(mob) and mob.location == char.location
        and int(mob.db.hp or 0) > 0
    )


def engaged_foes(char):
    """All living foes engaged with char in this room, primary first."""
    primary = getattr(char.ndb, "combat_target", None)
    raw = list(getattr(char.ndb, "engaged_mobs", None) or [])
    out = []
    if _alive_foe(char, primary):
        out.append(primary)
    for m in raw:
        if m not in out and _alive_foe(char, m):
            out.append(m)
    return out


def foe_phrase(mob):
    """'the frog' style name for attack announcements."""
    from world import combat_prose

    name = combat_prose.short_attack_name(mob)
    try:
        if mob.attributes.get("proper_name"):
            return name
    except Exception:
        pass
    low = name.lower()
    if low.startswith(("a ", "an ", "the ")):
        return name
    return "the " + name


def english_list(items):
    """'a', 'a and b', 'a, b and c'."""
    items = [str(i) for i in items if i]
    if len(items) <= 1:
        return "".join(items)
    if len(items) == 2:
        return "%s and %s" % (items[0], items[1])
    return "%s and %s" % (", ".join(items[:-1]), items[-1])


def _fighting(char):
    cur = getattr(char.ndb, "combat_target", None)
    return cur is not None and char.id in _loops and _alive_foe(char, cur)


def _ensure_loop(char):
    from twisted.internet.task import LoopingCall

    loop = _loops.get(char.id)
    if loop is None or not loop.running:
        loop = LoopingCall(combat_round, char)
        _loops[char.id] = loop
        loop.start(ROUND_SECONDS, now=False)


def engage_foes(char, targets, announce=True):
    """Engage one or more foes without dropping foes already in the fight.

    All engaged foes stay in combat and all of them attack each round.
    The primary target (the one you strike) stays the same unless it is gone.
    """
    from world import combat_prose as _cp

    valid = []
    for t in targets or []:
        if t is not None and t not in valid and is_monster(t):
            valid.append(t)
    if not valid:
        return
    ensure_player_stats(char)
    if not _fighting(char):
        start_combat(char, valid[0], announce=announce and len(valid) == 1)
        engaged = list(valid)
        fresh = list(valid[1:]) if announce else []
        if announce and len(valid) > 1:
            fresh = list(valid)
    else:
        engaged = engaged_foes(char)
        fresh = []
        for t in valid:
            if t in engaged:
                if len(valid) == 1 and announce:
                    if t == char.ndb.combat_target:
                        char.msg("You are already fighting %s." % _cp.short_attack_name(t))
                    else:
                        char.ndb.combat_target = t
                        char.msg("You turn on %s." % foe_phrase(t))
                continue
            engaged.append(t)
            fresh.append(t)
            try:
                from world import hell_overhaul

                hell_overhaul.remember_guard_attack(char, t)
            except Exception:
                pass
    char.ndb.engaged_mobs = engaged
    char.ndb.combat_queue = [m for m in engaged if m != char.ndb.combat_target]
    if fresh:
        if all(_cp.is_stompable_roach(m) for m in fresh):
            char.msg("You try to stomp on %s." % english_list([foe_phrase(m) for m in fresh]))
            if char.location:
                char.location.msg_contents(
                    "%s tries to stomp on %s!" % (char.key, english_list([foe_phrase(m) for m in fresh])),
                    exclude=[char],
                )
        else:
            char.msg("You attack %s." % english_list([foe_phrase(m) for m in fresh]))
            if char.location:
                char.location.msg_contents(
                    "%s attacks %s!" % (char.key, english_list([foe_phrase(m) for m in fresh])),
                    exclude=[char],
                )


def start_multi_combat(char, targets, announce=True, engage_all=False):
    """Engage several targets at once. Every listed foe joins the fight."""
    engage_foes(char, targets, announce=announce)


def engage_additional_mob(char, mob):
    """Add an aggressive mob into a player's active multi-enemy fight."""
    if char is None or mob is None:
        return False
    if not _fighting(char):
        start_combat(char, mob, announce=False)
        char.ndb.engaged_mobs = [mob]
        return True
    engaged = engaged_foes(char)
    if mob not in engaged:
        engaged.append(mob)
    char.ndb.engaged_mobs = engaged
    return True


def is_clumsy_swarm_mob(mob):
    """Return True if mob is low-level (L1-5) or clumsy and can friendly-fire in a swarm."""
    if mob is None:
        return False
    db = getattr(mob, "db", None)
    if db is not None and bool(getattr(db, "disciplined", False)):
        return False
    if db is not None and bool(getattr(db, "clumsy", False)):
        return True
    lvl = int(getattr(db, "level", 1) or 1) if db is not None else 1
    return lvl <= 5


def start_combat(char, target, announce=True, confirm_pet=False):
    from world import combat_support
    combat_support.wake(char)
    try:
        from world import interlude_events as _ie
        if _ie.is_no_kill_active():
            char.msg(_ie.no_kill_message())
            return
    except Exception:
        pass
    try:
        from world import pet_bounty
        if pet_bounty.is_collared_pet(target):
            allowed, warn_msg = pet_bounty.check_kill_warning(char, target, confirmed=confirm_pet)
            if not allowed:
                char.msg(warn_msg)
                return
    except Exception:
        pass
    if is_monster(target):
        from world import monster_grading

        monster_grading.ensure_transition_grade(target)
    try:
        from world import hell_overhaul

        hell_overhaul.remember_guard_attack(char, target)
    except Exception:
        pass
    from twisted.internet.task import LoopingCall

    ensure_player_stats(char)
    from world import combat_prose as _cp
    opener_name = _cp.short_attack_name(target)
    if char.ndb.combat_target == target and char.id in _loops:
        char.msg("You are already fighting %s." % opener_name)
        return
    if target is not None and _fighting(char):
        # Already fighting: add the new foe, keep the ones already engaged.
        engage_foes(char, [target], announce=announce)
        return
    stop_combat(char)
    if getattr(char.db, "posture", None) in ("sitting", "resting", "meditating"):
        char.db.posture = "standing"
    char.ndb.combat_target = target
    char.ndb.engaged_mobs = [target]
    char.ndb.combat_round = 0
    try:
        from world import openings
        _carried = getattr(char.ndb, "openings_carried", None)
        if _carried:
            char.ndb.openings_fight = _carried
            char.ndb.openings_rolled = True
        else:
            openings.begin(char)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    if announce:
        opener_line = _cp.format_attack_opener(target, player=char)
        char.msg(opener_line)
        if char.location:
            char.location.msg_contents(("%s tries to stomp on %s!" if _cp.is_stompable_roach(target) else "%s attacks %s!") % (char.key, opener_name), exclude=[char])
    loop = LoopingCall(combat_round, char)
    _loops[char.id] = loop
    loop.start(ROUND_SECONDS, now=False)
    if getattr(char.db, "holm_party_id", None) is not None:
        from world import party_hints

        party_hints.safe(party_hints.on_fight, char, target)
    if _chanting(char):
        from world import spell_chant

        spell_chant.sync_clock(char)


def weapon_damage_type(char):
    """Determine the active melee damage type from the character's wielded weapon."""
    for obj in char.contents:
        if getattr(obj.db, "wielded", False):
            explicit = getattr(obj.db, "damage_type", None)
            if explicit:
                return str(explicit).lower()
            from world.guild_weapons import is_family

            if is_family(obj, "knuckles"):
                return "blunt"
            if is_family(obj, "wand"):
                return "pierce"
            wtype = str(getattr(obj.db, "weapon_type", "") or "").lower()
            name = (obj.key or "").lower()
            combined = wtype + " " + name
            if any(w in combined for w in ("dagger", "knife", "spear", "rapier", "pierce", "stiletto", "lance", "arrow")):
                return "pierce"
            if any(w in combined for w in ("blunt", "cudgel", "club", "mace", "staff", "hammer", "flail", "maul")):
                return "blunt"
            return "slash"
    return "unarmed"


def is_gentle_starter(monster):
    """Starter street monsters (base level 2 or lower) never crit and never burst a newbie."""
    if monster is None:
        return False
    db = getattr(monster, "db", None)
    if db is None:
        return False
    if getattr(db, "starter_ward", False):
        return True
    base = getattr(db, "base_level", None)
    try:
        if base is not None and int(base) <= 2:
            return True
    except (TypeError, ValueError):
        pass
    try:
        return int(getattr(db, "level", 99) or 99) <= 2 and bool(getattr(db, "is_monster", False))
    except (TypeError, ValueError):
        return False


def adaptation_notice(attacker, defender, dmg_type, text):
    """Return the adaptation text once per fight for each (attacker, defender, damage type)."""
    ndb = getattr(attacker, "ndb", None)
    if ndb is None:
        return text
    seen = getattr(ndb, "darwin_notice_seen", None)
    if not isinstance(seen, set):
        seen = set()
        ndb.darwin_notice_seen = seen
    key = (getattr(defender, "id", None) or id(defender), str(dmg_type))
    if key in seen:
        return ""
    seen.add(key)
    return text


def apply_darwin_resistance(target, dmg, dmg_type):
    """Apply Darwinistic resistance if the monster adapted to dmg_type. Returns (dmg, pct)."""
    if not dmg_type or target is None:
        return dmg, 0
    target.db.last_damage_type = dmg_type
    res_map = getattr(target.db, "darwin_resist", None)
    if not hasattr(res_map, "get"):
        return dmg, 0
    from world import darwinism
    now = time.time()
    last = getattr(target.db, "darwin_last_combat_at", None)
    try:
        target.db.darwin_last_combat_at = now
    except Exception:
        pass
    res = darwinism.effective_resistance(
        res_map,
        dmg_type,
        last,
        now,
        getattr(target.db, "level", None),
        getattr(target.db, "zone_max_level", None),
        bool(getattr(target.db, "starter_ward", False)),
    )
    if res <= 0.0:
        return dmg, 0
    reduced = max(1, int(round(dmg * (1.0 - res))))
    return reduced, int(round(res * 100))


def _ach_damage(char, target):
    try:
        from world import achievements, reboot_meta
        return achievements.damage_mult(char, target) * reboot_meta.beast_taken_mult(target)
    except Exception:
        return 1.0


def _ach_crit(char):
    try:
        from world import achievements
        return achievements.crit_bonus(char)
    except Exception:
        return 0.0


def _ach_dodge(char):
    try:
        from world import achievements
        return achievements.dodge_bonus(char)
    except Exception:
        return 0.0


WOUND_MISS_LINES = (
    "You miss. You're bleeding too much to aim.",
    'You fumble your attack. The pain gets in the way.',
    'Your swing goes wide. Blood in your eyes.',
    'You flinch mid-swing. That wound is talking.',
    'You miss. Your arm files a complaint.',
    'Your strike falls short. It hurts to move.',
    'You swing late. The pain slowed you down.',
    'You miss. Hard to aim while leaking.',
    'You stumble into the swing and miss.',
    'You wince and miss. Courage has limits.',
    'The pain spikes and your attack misses.',
    'You miss. Your wounds want a meeting.',
    'Your grip slips on your own blood.',
    'You miss. The bruises are in charge now.',
    'A sneeze of an attack. Your side throbs.',
    'You miss by a hand. The hurt one, sadly.',
    'You pull the attack. Your wound objects.',
    'You miss. Pain is a terrible tutor.',
    'Your aim wobbles. So does everything else.',
    'You miss. Bleeding is quite distracting.',
    'You flinch and hit the scenery instead.',
    'Your attack goes astray. Ouch, apparently.',
)

WOUND_MISS_HARSH_LINES = (
    'You barely lift your weapon. You miss badly.',
    'You collapse into a swing and hit nothing.',
    'Your vision swims. You miss completely.',
    'You can hardly stand, let alone strike.',
    'Blood everywhere. Your attack goes nowhere.',
    'You gasp and miss. You are nearly done.',
    'Your arms fail you. A pitiful miss.',
    'You swing at a blur and miss it.',
    'The pain is blinding. You miss.',
    'You lurch forward and miss by a mile.',
    'Your knees buckle. So does your attack.',
    'You miss. Your body has stopped listening.',
    'You swing weakly. Gravity wins again.',
    'You miss. You can see your life flashing by.',
    'A hopeless swipe. You are running on fumes.',
    'You miss. Even the air feels sorry for you.',
    'You stagger and drop the attack midway.',
    'You miss. Holding yourself upright is plenty.',
    'Your attack fizzles. Blood loss, mostly.',
    'You miss. Someone should call a priest.',
    'You flail and miss. This is getting grim.',
    'You miss. Your pulse suggests a nap.',
)

WOUND_WEAK_LINES = (
    'You land a weak hit. Your wounds sap the force.',
    'You connect, feebly. The pain holds you back.',
    'A feeble blow. You are bleeding too much.',
    'You hit, but there is nothing behind it.',
    'Your strike lands soft. That wound hurts.',
    'A weak hit. Your arm is not cooperating.',
    'You graze it. The pain took your momentum.',
    'A limp hit. Your wound collected its share.',
    'You connect weakly. Bruises send regards.',
    'Your hit is weak. Blood loss does that.',
    'You tap it. Your aching side says enough.',
    'A soft hit. You flinched on the way in.',
    'You land a feeble blow through the pain.',
    'A weak strike. Your wound is pulling rank.',
    'You hit lightly. Half your strength leaks out.',
    'A sad little hit. That injury hurts.',
    'You connect, barely. Your grip is slick.',
    'Your blow loses steam. The wound protests.',
    'A feeble hit. Wounds make poor teammates.',
    'You hit weakly. Your body wants a break.',
    'A muted blow. The pain muffled it.',
    'You tap away. Your wounds demand attention.',
)

WOUND_WEAK_HARSH_LINES = (
    'A pathetic tap. You are bleeding out.',
    'You barely scratch it. You can hardly move.',
    'Your blow is a whisper. You are failing.',
    'A feeble hit. You are close to collapse.',
    'You brush it. Your strength is nearly gone.',
    'A dying nudge. Not your finest hour.',
    'You touch it weakly. The blood took the rest.',
    'Your hit barely lands. You are fading fast.',
    'A feeble poke. Your arms have resigned.',
    'You barely connect. Everything hurts.',
    'A weak hit. Your life is leaking out.',
    'You flop against it. Call that a hit.',
    'A tiny hit. You have almost nothing left.',
    'You graze it while swaying on your feet.',
    'Your blow lands. A breeze hits harder.',
    'You hit faintly. The wound laughs last.',
    'A miserable hit. You need a miracle soon.',
    'You nudge it. Your strength has left town.',
    'A feeble strike. Your body is shutting down.',
    'You barely land a hit before sagging again.',
)

MONSTER_WOUND_MISS_LINES = (
    '{A} stumbles, bleeding badly.',
    '{A} sways and misses, badly hurt.',
    '{A} lunges weakly and misses.',
    '{A} falters from its wounds.',
    '{A} slips in its own blood.',
    '{A} wobbles and swings wide.',
    '{A} misses. The wounds are winning.',
    '{A} winces and loses its aim.',
    '{A} misses, reconsidering this career.',
    '{A} lurches and strikes nothing.',
    '{A} bleeds and misses you entirely.',
    '{A} flinches. A useless attack follows.',
    '{A} misses. It looks worse for wear.',
    '{A} staggers through a sloppy miss.',
    '{A} attacks feebly and misses.',
    '{A} grimaces and misses badly.',
    '{A} misses. Pain ruins its timing.',
    '{A} reels from its injuries and misses.',
    '{A} swipes wide, trailing blood.',
    '{A} misses. Its wounds demand a break.',
    '{A} totters and misses you.',
    '{A} misses, leaking confidence and blood.',
)

HEAL_NUDGES = (
    'You need healing.',
    'Find a healer.',
    'Drink something.',
    'Heal soon.',
    'Find the fountain.',
    'Drink a potion.',
    'You are badly hurt.',
    'Get healed, fast.',
    'Patch yourself up.',
    'Time for a bandage.',
    'Seek healing now.',
    'You could use a healer.',
    'Stop that bleeding.',
    'Rest and recover.',
    'Your wounds need tending.',
    'Heal before you regret it.',
    'A potion would help.',
    'Get to safety and heal.',
    'You are in poor shape. Heal.',
    'Consider healing. Now.',
)

def _hp_pct(obj):
    try:
        mx = int(getattr(obj.db, "max_hp", 0) or 0)
        return int(getattr(obj.db, "hp", 0) or 0) * 100.0 / mx if mx > 0 else 100.0
    except Exception:
        return 100.0


def wound_miss_line(char):
    pool = WOUND_MISS_HARSH_LINES if _hp_pct(char) < 10 else WOUND_MISS_LINES
    return random.choice(pool)


def wound_weak_line(char):
    pool = WOUND_WEAK_HARSH_LINES if _hp_pct(char) < 10 else WOUND_WEAK_LINES
    return random.choice(pool)

def wound_penalty(obj):
    """Fraction lost from hit chance and damage because of wounds.

    No penalty above 40% HP. From 40% down to 10% HP it scales linearly
    to 30%. Below 10% it worsens to 60% at 0 HP. Players and monsters.
    """
    try:
        hp = int(getattr(obj.db, "hp", 0) or 0)
        mx = int(getattr(obj.db, "max_hp", 0) or 0)
    except Exception:
        return 0.0
    if mx <= 0:
        return 0.0
    pct = max(0.0, min(1.0, hp / float(mx)))
    if pct >= 0.40:
        return 0.0
    if pct >= 0.10:
        return (0.40 - pct) / 0.30 * 0.30
    return 0.30 + (0.10 - pct) / 0.10 * 0.30


def wound_miss(attacker):
    pen = wound_penalty(attacker)
    return pen > 0 and random.random() < pen


def wound_damage(attacker, dmg):
    pen = wound_penalty(attacker)
    if pen <= 0 or dmg <= 0:
        return dmg
    return max(1, int(round(dmg * (1.0 - pen))))


def wound_monster_line(target):
    from world import combat_prose

    name = str(combat_prose.short_combat_name(target) or "foe").strip()
    proper = False
    try:
        proper = bool(target.attributes.get("proper_name"))
    except Exception:
        pass
    if not proper:
        for art in ("a ", "an ", "the "):
            if name.lower().startswith(art):
                name = name[len(art):].strip()
                break
        name = "the " + name
    name = name[:1].upper() + name[1:]
    return random.choice(MONSTER_WOUND_MISS_LINES).format(A=name)


def _player_attacks(char, target, s, room_out=None):
    lines = []
    hits = 0
    if char.ndb.holm_frozen:
        return lines, 0
    if not s.get("attack", True):
        return lines, 0
    try:
        from world import pantheon
        if pantheon.is_invulnerable_avatar(target):
            lines.append(
                "|YYour blows pass harmlessly through %s's immortal radiance! "
                "Use a God-Bane Relic (|wgodbane|Y) to strip its immortality first!|n"
                % target.tier_name()
            )
            return lines, 0
    except Exception:
        pass
    from world import prestige

    low, high = player_damage_range(char)
    dmg_type = weapon_damage_type(char)
    swings = player_swing_count(char)
    hit_bonus = prestige.attack_hit_bonus(char)
    dmg_mult = prestige.melee_damage_mult(char)
    try:
        from world import party_buffs as _pb
        dmg_mult *= _pb.blades_damage_mult(char)
        hit_bonus += _pb.blades_hit_bonus(char)
        if random.random() < _pb.vigor_extra_swing_chance(char):
            swings += 1
    except Exception:
        pass
    try:
        from world import corpse_ecosystem
        fervor = corpse_ecosystem.righteous_fervor_bonuses(char)
        if fervor["active"]:
            dmg_mult *= fervor["damage_mult"]
            hit_bonus += fervor["hit_bonus"]
    except Exception:
        pass
    try:
        from world import druid_clouds
        acid_mult = druid_clouds.acid_mist_physical_mult(char.location)
        if acid_mult > 1.0:
            dmg_mult *= acid_mult
    except Exception:
        pass
    try:
        from world import druid_arts
        dmg_mult *= druid_arts.outgoing_mult(char, target)
    except Exception:
        pass
    cleave = prestige.cleave_chance(char)
    geo_crit_bonus = 0.0
    try:
        from world import sensory_geometry
        geom = sensory_geometry.geometry_from_room(char.location)
        if geom is not None:
            wielded_name = None
            for _obj in char.contents:
                if getattr(_obj.db, "wielded", False):
                    wielded_name = str(getattr(_obj.db, "weapon_type", None) or _obj.key or "")
                    break
            geo = sensory_geometry.resolve_geometry(geom, weapon=wielded_name)
            if geo.blocked:
                if geo.message:
                    lines.append("|y%s|n" % geo.message)
                return lines, 0
            if geo.penalized and geo.message:
                lines.append("|y%s|n" % geo.message)
            dmg_mult *= geo.damage_multiplier
            hit_bonus += geo.accuracy_bonus
            geo_crit_bonus = geo.crit_bonus
    except Exception:
        pass
    try:
        from world import way_of_steel as _ws
        _extra = _ws.extra_swing_chance(char)
        if _extra > 0 and random.random() < _extra:
            swings += 1
    except Exception:
        pass
    from world import combat_prose
    short_name = combat_prose.short_combat_name(target)
    w_cat = combat_prose.weapon_category(char)
    from world import openings as _openings
    for _ in range(swings):
        if not is_monster(target) or int(target.db.hp or 0) <= 0:
            break
        roll = random.random()
        _opening_hit = bool(_openings.quick(char, target))
        if _opening_hit:
            roll = 1.0
        else:
            from world import gear_blessings
            if gear_blessings.broom(target):
                from world import ashen_martial, high_combat
                from world import combat_output
                if high_combat.uses_defence(target):
                    _avoid_text = str(target.ndb.holm_last_avoid)
                    combat_output.note("avoid", _avoid_text)
                    lines.append(_avoid_text)
                    continue
                _bl = "%s rises on a broom. You miss." % ashen_martial.name(target)
                _bl = _bl if len(_bl) <= 36 else "Your foe rises out of reach."
                combat_output.note("avoid", _bl)
                lines.append(_bl)
                break
        try:
            from world import stat_engine

            stat_acc = stat_engine.accuracy_bonus(char)
        except Exception:
            stat_acc = 0.0
        if roll < max(0.03, 0.08 - hit_bonus * 0.5 - stat_acc):
            p_miss, r_miss = combat_prose.format_player_miss(target, attacker_name=char.key, char=char)
            pen = wound_penalty(char)
            if pen > 0 and random.random() < pen:
                if not combat_prose.is_stompable_roach(target):
                    p_miss = wound_miss_line(char)
                    from world import combat_output
                    combat_output.note("avoid", p_miss)
            lines.append(p_miss)
            if room_out is not None:
                room_out.append(r_miss)
            continue
        if roll < max(0.06, 0.18 - hit_bonus - stat_acc):
            p_dodge, r_dodge = combat_prose.format_mob_dodge(target, attacker=char, attacker_name=char.key)
            lines.append(p_dodge)
            if room_out is not None:
                room_out.append(r_dodge)
            continue
        if not _opening_hit and wound_miss(char):
            p_miss, r_miss = combat_prose.format_player_miss(target, attacker_name=char.key, char=char)
            if not combat_prose.is_stompable_roach(target):
                p_miss = wound_miss_line(char)
                from world import combat_output
                combat_output.note("avoid", p_miss)
            lines.append(p_miss)
            if room_out is not None:
                room_out.append(r_miss)
            continue
        apostasy_mult = 1.0
        extra_crit_chance = 0.0
        try:
            from world import pantheon, dm_persona
            apostasy_mult = pantheon.apostasy_damage_dealt_mult(char)
            extra_crit_chance = dm_persona.crit_chance_bonus()
        except Exception:
            pass
        spike_mult = 1.0
        phys_res = 0.0
        try:
            from world import monster_grading

            spike_mult = monster_grading.power_spike_mult(char)
            phys_res = monster_grading.area_physical_resist(target)
        except Exception:
            pass
        dragon_boss_mult = 1.0
        try:
            from world import extreme_classes

            dragon_boss_mult = (extreme_classes.dragon_boss_damage_mult(char, target)
                                * extreme_classes.dragon_live_boss_rend(char, target))
        except Exception:
            pass
        rend_mult = 1.25 if int(getattr(target.ndb, "titan_rend_rounds", 0) or 0) > 0 else 1.0
        dmg = max(1, int(round(random.randint(low, high) * dmg_mult * _ach_damage(char, target) * apostasy_mult * spike_mult * dragon_boss_mult * rend_mult * (1.0 - phys_res))))
        ws_crit_bonus = 0.0
        ws_notice = ""
        try:
            from world import weakspots, bloodmancer
            if bloodmancer.holy_dread_penalty(char):
                dmg = max(1, int(round(dmg * 0.85)))
            ws = weakspots.resolve_aimed_attack(char, target, dmg)
            dmg = ws["dmg"]
            ws_crit_bonus = ws["crit_bonus"]
            ws_notice = ws["notice"]
            if float(getattr(char.db, "weapon_hex_until", 0) or 0) > time.time():
                dmg += 3
        except Exception:
            pass
        try:
            from world import way_of_steel as _ws
            dmg = max(1, int(round(dmg * _ws.outgoing_mult(char, target))))
            ws_crit_bonus += _ws.crit_bonus(char)
        except Exception:
            pass
        from world import ashen_martial as _hm
        if is_monster(target) and _hm.helpless(target):
            extra_crit_chance += _hm.HELPLESS_CRIT
        if char.db.holm_support:
            from world import combat_support as _cs
            _buffs = _cs.active(char)
            if "song_lantern" in _buffs:
                extra_crit_chance += 0.10
            if "wyrm" in _buffs:
                extra_crit_chance += 0.08
            if "divine" in _buffs and "crit" in _buffs["divine"].get("stats", []):
                extra_crit_chance += 0.10
        crit = random.random() < 0.08 + _ach_crit(char) + extra_crit_chance + geo_crit_bonus + ws_crit_bonus
        cleaved = cleave > 0 and random.random() < cleave
        if cleaved:
            dmg = int(round(dmg * 1.5))
        _opening = _openings.take(char, target) if _opening_hit else None
        _natural_crit = crit
        _opening_base = dmg
        if _opening:
            crit = True
        if crit:
            try:
                from world import player_stats
                player_stats.record_crit(char, target)
            except Exception:
                pass
            crit_m = player_crit_mult(char)
            try:
                from world import dm_persona
                crit_m *= dm_persona.crit_damage_mult()
            except Exception:
                pass
            char_lvl = max(1, int(getattr(char.db, "level", 1) or 1))
            if char_lvl <= 2:
                crit_m = min(crit_m, 1.85)
            dmg = max(1, int(round(dmg * crit_m)))
            try:
                from world import way_of_steel as _ws
                dmg = max(1, int(round(dmg * _ws.crit_damage_mult(char))))
            except Exception:
                pass
            # Keep Level 1-2 crits punchy (~10-16 with starter gear), never 40+.
            if char_lvl <= 2:
                wb = weapon_bonus(char)
                crit_cap = 10 + char_lvl * 2 + min(wb, 6) + max(0, (high - low) // 2)
                dmg = min(dmg, max(12, crit_cap))
            # Sebastian 29 Dec: a critical hit never does more than double your level
            # (Level 10 crits max 20); Level 1 crits max 5 and Level 2 crits max 6.
            dmg = min(dmg, (4 + char_lvl) if char_lvl <= 2 else 2 * char_lvl)
        if _opening:
            dmg = _openings.melee_damage(char, target, _opening_base, dmg, _opening, natural=_natural_crit)
        dmg = apply_exhaustion(char, dmg)
        try:
            from world import heathen_witch_unraveler as _hwu

            _witch_mark = _hwu.incoming_damage_mult(target)
            if _witch_mark > 1.0:
                dmg = max(1, int(round(dmg * _witch_mark)))
        except Exception:
            pass
        _pre_wound = dmg
        dmg = wound_damage(char, dmg)
        wound_weakened = dmg < _pre_wound
        dmg, res_pct = apply_darwin_resistance(target, dmg, dmg_type)
        from world import ashen_martial as _martial
        dmg, _martial_notes = _martial.melee_damage(
            char, target, dmg, crit=crit, base=_opening_base if crit else None)
        verb = combat_prose.pick_player_verb(char, dmg, category=w_cat, target=target)
        from world import anatomy
        called_shot = bool(ws_notice)
        if combat_prose.should_include_part(dmg, crit=crit, called_shot=called_shot):
            if anatomy.is_amorphous(target):
                part = "__amorphous__"
            else:
                part = anatomy.pick_body_part(target)
        else:
            part = ""
        target.db.hp = int(target.db.hp) - dmg
        from world import scuffles
        scuffles.record_player_wound(char, target, dmg_type)
        hits += 1
        line = _hit_line(
            "You", short_name, verb, part, dmg, _pct_max(target, dmg), s, crit,
            target=target, called_shot=called_shot, attacker=char, defender=target,
        )
        from world import caster_procs as _caster
        _staff = _caster.staff_line(char, target, None)
        if _staff:
            _staff_phrase, verb = _staff
            _staff_full = _prefix(dmg, _pct_max(target, dmg), s, crit=crit, base_color="|w",
                                  attacker=char, defender=target, own_hit=True) + _staff_phrase + "|n"
            if crit and crit_report_enabled(s):
                _staff_full = "|wYou score a CRITICAL hit!|n\n" + _staff_full
            line = "|w" + _staff_full
        if _martial_notes:
            line = "\n".join(_martial_notes) + "\n" + line
        _martial_after = _martial.after_melee(char, target, dmg, crit)
        if int(target.db.hp or 0) > 0:
            try:
                _caster_gear = __import__("world.gear_blessings", fromlist=["melee"])
                _caster_gear.melee(char, target, dmg)
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
        if _martial_after:
            line += "\n" + "\n".join(_martial_after)
        if _opening:
            line += "\nA holy smite breaks through." if _opening.get("guild") == "Aegisweaver" else "\nYou strike through the opening."
        roach_stomp = combat_prose.is_stompable_roach(target)
        if roach_stomp:
            verb = "stomp on"
            part = ""
        if not roach_stomp and not crit and dmg in (1, 2):
            roll = random.random()
            if roll < 0.3:
                line = _prefix(dmg, _pct_max(target, dmg), s, attacker=char, defender=target) + combat_prose.format_affectionate_graze(target)
            elif roll < 0.7:
                line = "%s\n%s" % (line, combat_prose.low_damage_reaction(short_name))
            else:
                taunt = combat_prose.maybe_low_damage_taunt(dmg)
                if taunt:
                    line = "%s %s" % (line, taunt)
        hint = "" if roach_stomp else combat_prose.vulnerability_hint(
            target, dmg, category=w_cat, part=(part if part and part != "__amorphous__" else "ribs"), char=char
        )
        if hint:
            line += "\n" + hint
        if not roach_stomp and wound_weakened and not crit and (dmg <= 2 or dmg <= max(3, low)):
            if dmg not in (1, 2) or random.random() < 0.5:
                wound_text = _prefix(dmg, _pct_max(target, dmg), s, attacker=char, defender=target) + wound_weak_line(char)
                # Keep any vulnerability hint, replacing only the weak-hit prose.
                if hint:
                    wound_text += "\n" + hint
                line = wound_text
        if res_pct > 0:
            note = adaptation_notice(
                char, target, dmg_type,
                "\n|cIts scarred hide resists %s (%d%%).|n" % (dmg_type, res_pct))
            if note:
                line += note
        best = int(char.db.best_hit or 0)
        if dmg > best and best > 0:
            line += "\n|YNew best hit!|n"
        if dmg > best:
            char.db.best_hit = dmg
        if cleaved:
            if not roach_stomp:
                line += "\nYou cleave deep!"
            prestige.practice(char, "cleave")
        if ws_notice and not roach_stomp:
            lines.append(ws_notice)
        if int(target.db.hp) > 0:
            try:
                from world import combat_control

                _st = combat_control.check_stun_on_hit(char, target, is_crit=crit)
                if _st.get("line"):
                    line += "\n" + _st["line"]
                if room_out is not None and _st.get("room_line"):
                    room_out.append(_st["room_line"])
            except Exception:
                pass
        try:
            from world import way_of_steel as _ws
            _first = int(getattr(char.ndb, "combat_round", 0) or 0) <= 1
            _fx = _ws.after_hit(char, target, dmg, crit=crit, first_round=_first)
            if _fx:
                lines.extend(_fx)
        except Exception:
            pass
        lines.append(line)
        if room_out is not None and roach_stomp:
            room_out.append("%s stomps on the cockroach." % char.key)
        elif room_out is not None:
            rverb = combat_prose.third_person_verb(verb)
            rline = combat_prose.format_hit_phrase(char.key, rverb, short_name, part, target=target)
            if crit:
                rline = "%s scores a CRITICAL hit!\n%s" % (char.key, rline)
            if cleaved:
                rline += " %s cleaves deep!" % char.key
            room_out.append(rline)
    if hits and int(target.db.hp) > 0:
        try:
            from world import mob_reboot_kits
            _hit_fx = mob_reboot_kits.on_mob_hit_effects(
                target, char, dmg=max(1, int(low or 1)), is_spell=False, room=char.location
            )
            if _hit_fx.get("lines"):
                lines.extend(_hit_fx["lines"])
            if room_out is not None and _hit_fx.get("room_lines"):
                room_out.extend(_hit_fx["room_lines"])
        except Exception:
            pass
        try:
            from world import pantheon
            smite_dmg, smite_lines = pantheon.try_divine_smite(char, target)
            if smite_dmg > 0:
                target.db.hp = int(target.db.hp) - smite_dmg
                from world import scuffles
                scuffles.record_player_wound(char, target, "holy")
                if combat_prose.is_stompable_roach(target) and smite_lines:
                    lines.extend([combat_prose.format_roach_stomp_hit(target, smite_dmg, s)])
                else:
                    lines.extend(smite_lines)
        except Exception:
            pass
    if hits:
        if prestige.alpha_knows(char, "mace mastery"):
            prestige.practice(char, "mace mastery")
        if prestige.alpha_knows(char, "staff mastery"):
            prestige.practice(char, "staff mastery")
        passive = list(prestige.MELEE_PASSIVES)
        from world.guild_weapons import counts_as_unarmed

        if counts_as_unarmed(char):
            passive.append("unarmed strike")
        prestige.practice_passives(char, passive)
        try:
            from world import way_of_steel as _ws
            _ws.restore_endurance(char, hits)
        except Exception:
            pass
    return lines, hits


def _monster_attacks(char, target, s, room_out=None, all_engaged=None, ff_killed=None):
    from world import monster_grading
    _lava_bypass = bool(target.ndb.lava_bypass_once)
    if _lava_bypass:
        target.ndb.lava_bypass_once = None
    elif char.db.lava_golem_id or char.db.holm_party_id is not None:
        from world import lava_golem
        _golem_lines = []
        if lava_golem.intercept(char, target, lines=_golem_lines, room_out=room_out):
            return _golem_lines, 0

    monster_grading.ensure_transition_grade(target)
    lines = []
    hits = 0
    low, high = int(target.db.dmg_min or 1), int(target.db.dmg_max or 2)
    from world import prestige

    reduction = armor_reduction(char)
    extra_dodge = prestige.dodge_bonus(char)
    try:
        from world import extreme_classes

        extra_dodge += extreme_classes.mist_evasion_bonus(char)
    except Exception:
        pass
    try:
        from world import wayfarer as _wf

        extra_dodge += _wf.acrobat_dodge_bonus(char)
    except Exception:
        pass
    parry = prestige.parry_chance(char)
    try:
        from world import way_of_steel as _ws
        parry = min(0.6, parry * _ws.parry_mult(char))
    except Exception:
        pass
    ward = prestige.sanctify_reduction(char)
    endgame_profile = endgame_multi_attack_profile(target)
    hit_cap = monster_grading.monster_hit_cap(target.db.level)
    if target.db.city_guard:
        hit_cap = None
    round_cap = int(hit_cap * 3 // 2) if hit_cap is not None else None
    round_damage = 0
    if hit_cap is not None:
        endgame_profile = None
        low, high = monster_grading.clamp_damage_range(target.db.level, low, high)
    if endgame_profile is not None:
        swings = random.randint(endgame_profile["min_swings"], endgame_profile["max_swings"])
        low, high = endgame_profile["dmg_min"], endgame_profile["dmg_max"]
    elif is_gentle_starter(target) and int(target.db.level or 1) <= 1:
        swings = 1
    else:
        swings = random.choice([1, 1, 2])
    from world import combat_prose
    short_name = combat_prose.short_combat_name(target)
    name = short_name.capitalize()
    from world import ashen_martial as _martial
    lines.extend(_martial.heavy_start(target))
    verb_pref = target.db.attack_verb
    if endgame_profile is not None and not s.get("silent_start_use", False) and random.random() < 0.25:
        lines.append("%s prepares himself to use a skill." % name)
    try:
        from world import bloodmancer
        bleed_dmg, bleed_msg = bloodmancer.tick_hemorrhage(target)
        if bleed_dmg > 0 and bleed_msg:
            lines.append(bleed_msg)
    except Exception:
        pass
    if int(getattr(target.db, "hp", 0) or 0) <= 0:
        return lines, hits
    from world import gear_blessings as _gear
    if _gear.warlock_turn(char, target, lines):
        return lines, hits
    for _ in range(swings):
        if int(char.db.hp) <= 0 or int(getattr(target.db, "hp", 0) or 0) <= 0:
            break
        if round_cap is not None and round_damage >= round_cap:
            break
        roll = random.random()
        _pierce = False
        if int(getattr(target.db, "level", 1) or 1) > 40 and int(getattr(char.db, "level", 1) or 1) > 40:
            from world import high_combat as _elite
            _pierce = _elite.elite_pierces(char, target)
            if _pierce:
                roll = 1.0
        try:
            from world import stat_engine

            dodge_top = stat_engine.dodge_chance(char)
        except Exception:
            dodge_top = 0.28
        peers = [
            m for m in (all_engaged or ())
            if m is not target and is_monster(m) and m.location == char.location and int(m.db.hp or 0) > 0
        ]
        clumsy_swarm = bool(peers) and is_clumsy_swarm_mob(target)
        crowding_pen = min(0.25, 0.10 + 0.05 * max(0, len(peers) - 1)) if clumsy_swarm else 0.0
        if roll < 0.15 + crowding_pen:
            if clumsy_swarm and random.random() < 0.22:
                from world import scuffles
                peaceful_peers = [m for m in peers if not scuffles.fought(target, m)]
                if peaceful_peers:
                    victim = random.choice(peaceful_peers)
                    ff_dmg = max(1, random.randint(max(1, low), max(1, high)))
                    ff_dmg = wound_damage(target, ff_dmg)
                    dealt = scuffles.swarm_friendly_fire(target, victim, ff_dmg)
                    if dealt:
                        ff_line = combat_prose.format_swarm_friendly_fire(target, victim, dmg=dealt)
                        lines.append("|y%s|n" % ff_line)
                        if room_out is not None:
                            room_out.append(ff_line)
                        continue
                p_miss, r_miss = combat_prose.format_monster_miss(target, defender_name=char.key)
                lines.append(p_miss)
                if room_out is not None:
                    room_out.append(r_miss)
                continue
            p_miss, r_miss = combat_prose.format_monster_miss(target, defender_name=char.key)
            if wound_penalty(target) > 0 and random.random() < 0.35:
                p_miss = wound_monster_line(target)
                from world import combat_output
                combat_output.note("avoid", p_miss)
            lines.append(p_miss)
            if room_out is not None:
                room_out.append(r_miss)
            continue
        _dodge_line = dodge_top + extra_dodge + _ach_dodge(char) + crowding_pen
        _swing_parry = parry
        if int(getattr(char.db, "level", 1) or 1) > 40 and s.get("defend", True):
            from world import high_combat as _avoid
            _natural = min(1.0, 0.15 + crowding_pen)
            _active = max(0.0, min(1.0, _dodge_line) - _natural)
            _new_active, _new_parry = _avoid.monk_avoidance(char, _active, parry)
            if _new_active > _active:
                _dodge_line = _natural + _new_active
            _swing_parry = _new_parry
        if s.get("defend", True) and roll < _dodge_line:
            p_dodge, r_dodge = combat_prose.format_player_dodge(target, defender_name=char.key, defender=char)
            if _gear.martial_defender(char) and random.random() < 0.5:
                p_dodge = _gear.defence_line(char, target)
                from world import combat_output
                combat_output.note("avoid", p_dodge)
            lines.append(p_dodge)
            if room_out is not None:
                room_out.append(r_dodge)
            try:
                from world import player_stats
                player_stats.record_dodge(char)
            except Exception:
                pass
            prestige.practice(char, "dodge")
            _martial.dodge_counter(char, target, lines)
            continue
        has_trained_parry = _trained_skill_pct(char, "parry") > 0
        if not has_trained_parry and int(getattr(char.db, "level", 1) or 1) > 40:
            from world import gear_blessings as _parry_gear
            has_trained_parry = _parry_gear.martial_defender(char) and _swing_parry > 0
        if not _pierce and has_trained_parry and _swing_parry and random.random() < _swing_parry:
            p_parry, r_parry = combat_prose.format_player_parry(target, defender_name=char.key)
            lines.append(p_parry)
            if room_out is not None:
                room_out.append(r_parry)
            # Parry is counted once per defended round with the other defensive passives.
            try:
                from world import way_of_steel as _ws
                _rip = _ws.on_parry(char, target)
                if _rip:
                    lines.extend(_rip)
                if int(target.db.hp or 0) <= 0:
                    monster_died(char, target, keep_engaged=True)
            except Exception:
                pass
            continue
        if not _pierce and wound_miss(target):
            m_miss, r_miss = combat_prose.format_monster_miss(target, defender_name=char.key)
            if random.random() < 0.5:
                m_miss = wound_monster_line(target)
                from world import combat_output
                combat_output.note("avoid", m_miss)
            lines.append(m_miss)
            if room_out is not None and r_miss:
                room_out.append(r_miss)
            continue
        coag_bonus = 0
        try:
            from world import bloodmancer
            coag_bonus = bloodmancer.coagulate_armor_bonus(char)
        except Exception:
            pass
        if endgame_profile is not None:
            # Endgame 200k+ XP multi-attack calibration: ~14 to 15 dmg per hit (~4-5% of high-level HP)
            dmg = max(10, min(18, random.randint(low, high) - min(2, reduction // 4)))
        else:
            dmg = max(1, random.randint(low, high) - (reduction + coag_bonus))
        if ward:
            dmg = max(1, int(round(dmg * (1.0 - ward))))
        if int(getattr(char.ndb, "blood_bulwark_rounds", 0) or 0) > 0:
            dmg = max(1, int(round(dmg * 0.70)))
        try:
            from world import guild_spike as _gs

            ib_mit = _gs.ironbound_physical_mitigation(char)
            if ib_mit > 0.0:
                dmg = max(1, int(round(dmg * (1.0 - ib_mit))))
        except Exception:
            pass
        try:
            from world import bloodmancer
            dmg, tether_msg = bloodmancer.apply_tether_redirect(char, dmg)
            if tether_msg:
                lines.append(tether_msg)
        except Exception:
            pass
        try:
            from world import pantheon
            dmg = max(1, int(round(dmg * pantheon.apostasy_damage_taken_mult(char))))
        except Exception:
            pass
        try:
            from world import wayfarer as _wf

            dmg = max(1, int(round(dmg * _wf.acrobat_taken_mult(char))))
        except Exception:
            pass
        try:
            from world import heathen_witch_unraveler as _hwu
            _hm = _hwu.outgoing_damage_mult(target)
            if _hm < 1.0:
                dmg = max(1, int(round(dmg * _hm)))
        except Exception:
            pass
        crit = random.random() < 0.06
        _ettin_head = False
        if char.db.race and str(char.db.race).lower() == "ettin" and not is_gentle_starter(target):
            from world import ettin
            crit, _ettin_head = ettin.monster_crit(char, target, crit)
        if crit and is_gentle_starter(target):
            crit = False
        if crit:
            try:
                from world import player_stats
                player_stats.record_crit(target, char)
            except Exception:
                pass
            dmg *= 2
        if is_gentle_starter(target) and int(char.db.level or 1) <= 1:
            # A starter foe never bursts a Level 1 player down: one blow takes at most a fifth of full health.
            dmg = min(dmg, max(1, int(char.db.max_hp or 60) // 5))
        if hit_cap is not None:
            dmg = min(dmg, hit_cap, round_cap - round_damage)
        verbs = list(MONSTER_HIT_VERBS)
        if verb_pref:
            verbs[1] = verb_pref
        verb = _verb_for(verbs, dmg, low, high * 2)
        part = random.choice(BODY_PARTS) if combat_prose.should_include_part(dmg, crit=crit) else ""
        if _ettin_head:
            part = "head"
        dmg = wound_damage(target, dmg)
        if target.ndb.ashen_heavy_now:
            target.ndb.ashen_heavy_now = None
            dmg = max(1, int(round(dmg * 1.25)))
        if hit_cap is not None:
            dmg = min(dmg, hit_cap, round_cap - round_damage)
            round_damage += max(0, int(dmg))
        try:
            from world import party_buffs as _pb
            _iron = _pb.iron_reduction(char)
            if _iron > 0:
                dmg = max(1, int(round(dmg * (1.0 - _iron))))
            _wk = _pb.outgoing_damage_mult(target)
            if _wk < 1.0:
                dmg = max(1, int(round(dmg * _wk)))
        except Exception:
            pass
        try:
            from world import way_of_steel as _ws
            dmg = max(1, int(round(dmg * _ws.incoming_mult(char))))
            dmg = max(1, int(round(dmg * _ws.weakened_mult(target))))
        except Exception:
            pass
        try:
            from world import druid_arts
            _druid_taken = druid_arts.incoming_mult(char)
            if _druid_taken != 1.0:
                dmg = max(1, int(round(dmg * _druid_taken)))
        except Exception:
            pass
        from world import high_combat as _high
        dmg = _high.incoming(char, dmg)
        dmg = _martial.reduce_incoming(char, dmg, lines)
        _exposed = char.ndb.holm_elite_exposed
        _punish = bool(_exposed and _exposed[0] == target.pk and float(_exposed[1]) > time.time()
                       and _martial.helpless(char))
        if _pierce or _punish:
            dmg = max(int(dmg), max(1, int(round(int(char.db.max_hp or 1) * random.uniform(0.04, 0.05)))))
            if hit_cap is not None:
                dmg = min(dmg, max(0, hit_cap))
        char.ndb.holm_last_immune = False
        dmg = _gear.guarded(char, dmg, attacker=target)
        if char.db.race and str(char.db.race).lower() == "ettin":
            from world import ettin
            dmg = ettin.synergy(char, dmg)
        if char.ndb.holm_last_immune:
            char.ndb.holm_last_immune = False
            lines.append("You do not even feel the attack.")
            continue
        char.db.hp = int(char.db.hp) - dmg
        if _pierce and int(char.db.hp) > 0:
            lines.append(_high.elite_stun(char, target))
        try:
            from world import druid_arts
            druid_arts.after_player_hurt(char)
        except Exception:
            pass
        hits += 1
        lines.append(_hit_line(name, "you", verb, part, dmg, int(char.db.max_hp), s, crit, attacker=target, defender=char))
        if hits == 1:
            _martial.after_monster_attacks(char, target, hits, lines)
        if room_out is not None:
            rline = combat_prose.format_hit_phrase(name, verb, char.key, part)
            if crit:
                rline += " %s scores a CRITICAL hit!" % name
            room_out.append(rline)
    try:
        from world import throne
        if throne.is_sovereign_boss(target) and int(char.db.hp) > 0:
            lines.extend(throne.on_sovereign_round(char, target))
    except Exception:
        pass
    try:
        from world import gossamer_swamp
        if gossamer_swamp.is_swamp_monster(target) and int(char.db.hp) > 0:
            lines.extend(gossamer_swamp.on_swamp_monster_round(char, target, room_out=room_out, all_engaged=all_engaged))
    except Exception:
        pass
    try:
        from world import mob_reboot_kits
        if int(target.db.hp or 0) > 0 and int(char.db.hp or 0) > 0:
            _rk = mob_reboot_kits.execute_mob_reboot_turn(target, char, room=char.location)
            if _rk.get("lines"):
                lines.extend(_rk["lines"])
            if room_out is not None and _rk.get("room_lines"):
                room_out.extend(_rk["room_lines"])
            try:
                from world import necromancer
                necromancer.after_mob_turn(char, target, _rk)
            except Exception:
                pass
            for _victim, _vlines in (_rk.get("per_target_lines") or {}).items():
                if _victim is not char and _vlines and hasattr(_victim, "msg"):
                    _victim.msg("\n".join(_vlines))
                if _victim is not char and int(getattr(getattr(_victim, "db", None), "hp", 1) or 0) <= 0:
                    _saved = False
                    try:
                        from world import pantheon
                        _saved, _save_msg = pantheon.try_miracle_save(_victim)
                        if _saved:
                            from world import spell_chant
                            spell_chant.cancel(_victim, "down")
                            _victim.msg(_save_msg)
                    except Exception:
                        pass
                    if not _saved:
                        try:
                            player_died(_victim, target)
                        except Exception:
                            from evennia.utils import logger
                            logger.log_trace()
            if _rk.get("total_damage", 0) > 0:
                hits += 1
    except Exception:
        pass
    return lines, hits


def combat_round(char):
    chanting = _chanting(char)
    pending_chant = None
    if chanting:
        from world import spell_chant

        pending_chant = spell_chant.before_combat_round(char)
    try:
        char.ndb.dog_round_completed = False
        room = char.location
        char.ndb.ashen_martial_foes = list(engaged_foes(char))
        from world import ashen_martial
        _before_target = char.ndb.combat_target
        ashen_martial.before_round(char)
        if char.ndb.combat_target is not None or _before_target is None:
            _combat_round(char)
        ashen_martial.after_round(char, list(char.ndb.ashen_martial_foes or []))
        char.ndb.ashen_martial_foes = None
        if char.ndb.dog_round_completed and char.location == room:
            try:
                from world import druid_arts
                _foe = getattr(char.ndb, "combat_target", None)
                for _line in druid_arts.after_player_hit(char, _foe):
                    char.msg(_line)
            except Exception:
                pass
        if char.ndb.dog_round_completed and char.location == room:
            try:
                from world import dog_companion
                dog_companion.combat_assist(char)
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
            try:
                from world import necromancer
                necromancer.combat_assist(char)
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
            try:
                from world import weapon_procs
                typed_res = weapon_procs.proc_combat_hit(char)
            except Exception:
                typed_res = None
                from evennia.utils import logger
                logger.log_trace()
            if typed_res is None:
                try:
                    from world import weapon_proc
                    weapon_proc.proc_tick(char)
                except Exception:
                    from evennia.utils import logger
                    logger.log_trace()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
        stop_combat(char)
    else:
        try:
            from world import openings
            openings.after_round(char)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    finally:
        char.ndb.dog_round_completed = False
        if chanting:
            spell_chant.after_combat_round(char, pending_chant)


DYING_WARNINGS = (
    'You are about to |WDIE|n.',
    'Heal now! You are about to |WDIE|n.',
    'Flee or heal, or you |WDIE|n.',
    'You are bleeding out. You will |WDIE|n.',
)


def combat_report_line(char, foes):
    """Resources and one condition line per combatant after each round."""
    from world import spells, combat_prose

    # Display current values; only initialize resources that are missing.
    for key in ("sp", "ep"):
        if getattr(char.db, "max_" + key) is None or getattr(char.db, key) is None:
            maximum = getattr(char.db, "max_" + key)
            if maximum is None:
                maximum = (spells.max_sp_for_level(int(char.db.level or 1)) if key == "sp" else 60)
                setattr(char.db, "max_" + key, int(maximum))
            if getattr(char.db, key) is None:
                setattr(char.db, key, int(maximum))
    hp = max(0, int(char.db.hp or 0))
    resources = []
    for label, key in (("HP", "hp"), ("SP", "sp"), ("EP", "ep")):
        current = max(0, int(getattr(char.db, key) or 0))
        maximum = max(0, int(getattr(char.db, "max_" + key) or 0))
        # Evennia uses doubled pipes for a literal pipe.
        resources.append("%s: %d||%d" % (label, current, maximum))
    lines = [" ".join(resources)]

    def add(obj, name):
        condition, color = _combat_condition(obj)
        name = str(name).replace("|", "")
        name = name[:1].upper() + name[1:]
        phrase = CONDITION_REPORTS[condition]
        if condition in ("in excellent shape", "somewhat hurt"):
            lines.append("[%s]: is %s%s.|n" % (name, color, phrase[3:]))
        else:
            lines.append("[%s]: %s%s.|n" % (name, color, phrase))

    add(char, char.key)
    seen = {getattr(char, "pk", None)}
    if getattr(char.db, "holm_party_id", None) is not None and getattr(char, "location", None) is not None:
        from world import party_system
        party = party_system.party_of(char)
        for mate in party_system.members_of(party) if party else []:
            if mate.pk not in seen and mate.location == char.location and int(mate.db.hp or 0) > 0:
                seen.add(mate.pk)
                add(mate, mate.key)
    for m in foes or []:
        if m is None or getattr(m, "pk", None) is None or int(getattr(m.db, "hp", 0) or 0) <= 0:
            continue
        if m.pk in seen:
            continue
        seen.add(m.pk)
        add(m, combat_prose.short_combat_name(m))
    if hp > 0 and _hp_pct(char) < 40:
        lines.append(random.choice(HEAL_NUDGES))
    return "\n".join(lines)


def _combat_round(char):
    target = char.ndb.combat_target
    if target is None:
        stop_combat(char)
        return
    if not is_monster(target) or target.location != char.location:
        stop_combat(char, "Your opponent is gone.")
        return
    ensure_player_stats(char)
    s = settings(char)
    char.ndb.combat_round = int(char.ndb.combat_round or 0) + 1
    char.ndb.last_combat_time = time.time()
    try:
        from world import spells as _spells

        _spells.regen_combat_gear_sp(char)
    except Exception:
        pass

    room_lines = []
    from world import gear_blessings as _freeze_gear
    _frozen_lines = _freeze_gear.absorb_player_freeze(char)
    if _frozen_lines is not None:
        p_lines, p_hits = _frozen_lines, 0
    else:
        p_lines, p_hits = _player_attacks(char, target, s, room_out=room_lines)
    if int(target.db.hp or 0) > 0:
        try:
            from world import combat_control

            _bb = combat_control.trigger_tuned_blood_burn(char, target, auto=True)
            if _bb.get("fired"):
                p_lines.extend(_bb.get("lines") or [])
                room_lines.extend(_bb.get("room_lines") or [])
        except Exception:
            pass
    dead = int(target.db.hp) <= 0

    alive_engaged = engaged_foes(char)
    if not dead and target not in alive_engaged and _alive_foe(char, target):
        alive_engaged.insert(0, target)
    char.ndb.engaged_mobs = alive_engaged

    extra_used = 0
    extra_killed = []
    others = [m for m in alive_engaged if m is not target]
    want = multi_strike_count(char)
    for mob in others[:want]:
        if int(char.db.hp or 0) <= 0 or _frozen_lines is not None:
            break
        if not spend_ep(char, EXTRA_STRIKE_EP):
            break
        extra_used += 1
        xl, xh = _player_attacks(char, mob, s, room_out=room_lines)
        if xh:
            from world import prestige

            multi_skill, _multi_pct = multi_strike_skill(char)
            if multi_skill:
                prestige.practice(char, multi_skill)
        p_lines.extend(xl)
        p_hits += xh
        if int(mob.db.hp or 0) <= 0:
            extra_killed.append(mob)

    # Stamina: every engaged foe beyond the first costs EP each round.
    crowd = max(0, len(alive_engaged) - 1)
    if crowd:
        spend_ep(char, crowd * CROWD_EP_PER_FOE)

    m_lines = []
    m_hits = 0
    ff_killed = []
    for mob in list(alive_engaged):
        if int(char.db.hp) <= 0:
            break
        if int(mob.db.hp or 0) <= 0:
            continue
        try:
            from world import combat_control

            _ctrl = combat_control.consume_control_turn(mob, attacker=char)
            if _ctrl.get("blocked"):
                m_lines.extend(_ctrl.get("lines") or [])
                room_lines.extend(_ctrl.get("room_lines") or [])
                continue
        except Exception:
            pass
        victim, skip_swing = char, False
        try:
            from world import party as _party
            victim, skip_swing = _party.physical_aggro_decision(char, mob)
        except Exception:
            victim, skip_swing = char, False
        if not skip_swing and (char.db.lava_golem_id or char.db.holm_party_id is not None
                               or getattr(getattr(victim, "db", None), "lava_golem_id", None)):
            from world import lava_golem
            _golem_lines = []
            if lava_golem.intercept(char, mob, lines=_golem_lines, room_out=room_lines, other=victim):
                m_lines.extend(_golem_lines)
                continue
            if char.db.lava_golem_id or (victim is not None and victim.db.lava_golem_id):
                mob.ndb.lava_bypass_once = True
        necro_absorbed = False
        if not skip_swing and victim is char:
            try:
                from world import necromancer
                necro_absorbed = necromancer.absorb_physical(char, mob)
            except Exception:
                necro_absorbed = False
        if necro_absorbed:
            ml, mh = [], 0
        elif skip_swing:
            ml, mh = [], 0
        elif victim is not char:
            ml, mh = _monster_attacks(
                victim, mob, settings(victim), room_out=room_lines, all_engaged=alive_engaged, ff_killed=ff_killed
            )
            if ml:
                from world import combat_output
                victim.msg(combat_output.join(ml))
            if mh:
                m_lines.append("%s turns on %s, the party tank." % (
                    foe_phrase(mob).capitalize(), victim.key))
            ml = []
            if int(victim.db.hp or 0) <= 0:
                try:
                    player_died(victim, mob)
                except Exception:
                    from evennia.utils import logger
                    logger.log_trace()
        else:
            ml, mh = _monster_attacks(
                char, mob, s, room_out=room_lines, all_engaged=alive_engaged, ff_killed=ff_killed
            )
        m_lines.extend(ml)
        m_hits += mh

    try:
        from world import way_of_steel as _ws
        m_lines.extend(_ws.round_tick(char))
    except Exception:
        pass
    for _rmob in alive_engaged:
        _tr = int(getattr(_rmob.ndb, "titan_rend_rounds", 0) or 0)
        if _tr > 0:
            _rmob.ndb.titan_rend_rounds = _tr - 1
    _bbw = int(getattr(char.ndb, "blood_bulwark_rounds", 0) or 0)
    if _bbw > 0:
        char.ndb.blood_bulwark_rounds = _bbw - 1

    if alive_engaged and int(char.db.hp or 0) > 0 and s.get("defend", True):
        from world import prestige

        prestige.practice_passives(char, prestige.DEFENSE_PASSIVES)

    from world import combat_prose
    short_name = combat_prose.short_combat_name(target)
    out = []
    if not s.get("silent_round", False):
        out.append("\n|w--------|| New Round ||--------|n")
    if s.get("silent") or s.get("silent_generic"):
        if combat_prose.is_stompable_roach(target):
            if p_hits:
                out.append(combat_prose.format_roach_stomp(target, int(target.db.max_hp or 1) if int(target.db.hp or 0) <= 0 else 1))
            else:
                out.append(combat_prose.format_roach_stomp(target, miss=True))
        elif p_hits:
            out.append("You hit %s %d time%s." % (short_name, p_hits, "" if p_hits == 1 else "s"))
        else:
            out.append("You miss %s." % short_name)
        if not dead:
            if m_hits:
                out.append("%s hits you %d time%s." % (short_name.capitalize(), m_hits, "" if m_hits == 1 else "s"))
            else:
                out.append("%s misses you." % short_name.capitalize())
    else:
        out.extend(p_lines)
        out.extend(m_lines)
    if s.get("report", True):
        try:
            line = combat_report_line(char, alive_engaged)
            if line:
                out.append(line)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    if 0 < _hp_pct(char) < 10 and int(char.db.hp or 0) > 0:
        out.append(random.choice(DYING_WARNINGS))
    if out:
        from world import combat_output
        char.msg(combat_output.join(out))
    if room_lines and char.location:
        from world import combat_output
        char.location.msg_contents(combat_output.join(room_lines), exclude=[char])

    char.ndb.dog_round_completed = True
    for victim in ff_killed + extra_killed:
        if victim is not target and getattr(victim, "pk", None) is not None:
            monster_died(char, victim, keep_engaged=True)
    if dead:
        monster_died(char, target)
        return
    try:
        from world import hell_overhaul

        if int(char.db.hp) > 0 and hell_overhaul.check_wimpy(char):
            return
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    if int(char.db.hp) <= 0:
        try:
            from world import pantheon
            saved, save_msg = pantheon.try_miracle_save(char)
            if saved:
                from world import spell_chant

                spell_chant.cancel(char, "down")
                char.msg(save_msg)
                return
        except Exception:
            pass
        player_died(char, target)


FIGHTER_SUSTAIN_GUILDS = frozenset(("Ironbound", "Ashen Fist", "Shapeshifter", "Nightblade"))
FIGHTER_KILL_HEAL_FRACTION = 0.08


def monster_physical_target(char, room=None):
    """Monster physical attacks: the alive party Position 1 in the room (Sebastian, 30 Dec 2026)."""
    from world import party

    return party.get_physical_target(char, room=room if room is not None else getattr(char, "location", None))


def monster_spell_target(char, room=None, rng=None):
    """Monster single-target spells: Position 1 about 75%, Position 2 about 25%."""
    from world import party

    return party.get_spell_target(
        char, room=room if room is not None else getattr(char, "location", None), rng=rng
    )


def monster_aoe_targets(char, room=None):
    """Monster area spells: every alive party member in the room."""
    from world import party

    return party.get_aoe_targets(char, room=room if room is not None else getattr(char, "location", None))


def apply_fighter_kill_sustain(char, target=None, via_spell=False):
    """Pure fighters catch a brief second wind (8% max HP) on a melee kill."""
    if via_spell or char is None or not hasattr(char, "db"):
        return 0
    try:
        from world import guild_spike

        guild = guild_spike.main_guild_of(char)
    except Exception:
        guild = getattr(char.db, "char_class", None)
    if guild not in FIGHTER_SUSTAIN_GUILDS:
        return 0
    hp = int(char.db.hp or 0)
    mx = int(char.db.max_hp or 0)
    if hp <= 0 or mx <= 0 or hp >= mx:
        return 0
    heal = max(2, int(round(mx * FIGHTER_KILL_HEAL_FRACTION)))
    char.db.hp = min(mx, hp + heal)
    gained = int(char.db.hp) - hp
    if gained > 0:
        char.msg("Second wind steadies your breathing (+%d HP, %d/%d)." % (gained, int(char.db.hp), mx))
    return gained


def _clear_carried_openings(fn):
    import functools

    @functools.wraps(fn)
    def wrapped(char, target, *args, **kwargs):
        try:
            return fn(char, target, *args, **kwargs)
        finally:
            if char is not None and getattr(char.ndb, "openings_carried", None):
                char.ndb.openings_carried = None
    return wrapped


@_clear_carried_openings
def monster_died(char, target, keep_engaged=False, swallowed=False, via_spell=False):
    from world import monsters, spell_chant

    if target is None or getattr(target, "pk", None) is None:
        return
    if getattr(target.ndb, "_death_handled", False):
        return
    if char is not None and hasattr(char, "ndb") and char.ndb.holm_spell_proc_context:
        ctx = char.ndb.holm_spell_proc_context
        if ctx.get("target") == target.pk:
            from world import spells as _spells
            _spells._flush_effectiveness(char)
    if spell_chant.ACTIVE and not getattr(target.db, "city_guard", False):
        spell_chant.on_monster_death(target)
    if getattr(target.db, "city_guard", False):
        # City guards are never slain: they beat the attacker back and stand their post.
        stop_combat(char)
        target.db.hp = int(target.db.max_hp or 900)
        char.msg("%s beats you back and returns to watch, shield raised." % target.key)
        return
    target.ndb._death_handled = True
    if char is not None and getattr(char.ndb, "openings_fight", None):
        from world import openings
        openings.on_monster_death(char, target)
    from world import party_hints as _party_hints

    _party_loot_ctx = _party_hints.safe(_party_hints.before_kill, char, target)

    if not keep_engaged:
        # A fight with several foes continues; keep its openings roll.
        _remaining_foes = [
            m for m in (list(getattr(char.ndb, "engaged_mobs", None) or [])
                        + list(getattr(char.ndb, "combat_queue", None) or []))
            if m is not target and _alive_foe(char, m)
        ] if char is not None else []
        _carried_openings = getattr(char.ndb, "openings_fight", None) if char is not None else None
        stop_combat(char, keep_queue=True)
        if _remaining_foes and _carried_openings:
            char.ndb.openings_carried = _carried_openings
    apply_fighter_kill_sustain(char, target, via_spell=via_spell)
    try:
        from world import lore_quest_engine

        lore_quest_engine.safe(lore_quest_engine.on_kill, char, target)
    except Exception:
        pass
    room = target.location
    name = target.tier_name()
    from world import combat_prose as _death_prose
    if swallowed:
        pass
    elif _death_prose.is_stompable_roach(target):
        from world.combat_display import colored_death_line
        death = colored_death_line(target)
        char.msg(death)
        if room:
            room.msg_contents(death, exclude=[char])
    else:
        from world.combat_display import colored_death_line
        death = colored_death_line(target)
        char.msg(death)
        if room:
            room.msg_contents(death, exclude=[char])
    if room is not None and getattr(target.db, "room_lock", "none") in ("engaged", "sealed"):
        try:
            from world import room_lock

            target.db.hp = 0
            if not room_lock.get_room_lock_state(room)["lockers"]:
                room_lock.announce_lock_release(room)
        except Exception:
            pass
    from world.undercroft import is_dungeon_monster

    from world import throne, pantheon

    is_sov = throne.is_sovereign_boss(target)
    is_god = pantheon.is_divine_avatar(target)
    dungeon = is_dungeon_monster(target)
    xp = int(target.db.xp_reward or 0)
    corpse_roach_xp = max(10, min(30, xp or 20)) if target.db.corpse_roach_expires_at else None
    level = int(target.db.level or 1)
    # Sebastian 29 Dec: levelled-up monsters (seasoned, experienced, veteran and up) pay clearly more.
    if not getattr(target.db, "fixed_xp_reward", False):
        _rank_mult = {2: 1.5, 3: 1.75, 4: 2.0, 5: 2.25, 6: 2.25, 7: 2.5}.get(level, 2.75 if 8 <= level <= 11 else 1.0)
        xp = int(round(xp * _rank_mult))
    try:
        from world import dog_companion
        dog_snapshot = dog_companion.fight_snapshot(char, target, room)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
        dog_snapshot = None
    if target.attributes.get("undercroft_boss") and char.attributes.get("quest_cisterns_status") == "active":
        char.db.quest_cisterns_boss = True
    no_corpse = bool(getattr(target.db, "no_corpse", False) or getattr(target.db, "is_reanimated", False))
    corpse = None if (dungeon or is_sov or is_god or no_corpse or swallowed) else monsters.drop_corpse(target)
    if corpse is not None and char is not None and getattr(char, "pk", None):
        corpse.db.corpse_killer_id = char.pk
    try:
        from world import corpse_cockroaches
        corpse_cockroaches.record_kill(char, target)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    if no_corpse and not swallowed and room is not None:
        room.msg_contents("The %s crumbles to dust." % (target.db.short_name or target.key))
    if is_sov:
        throne.on_sovereign_slain(char, target)
        delay = 0
    elif is_god:
        pantheon.on_divine_avatar_slain(char, target)
        delay = 0
    elif dungeon:
        from world import undercroft

        drops = undercroft.on_dungeon_death(target, killer=char, swallowed=True) if swallowed else undercroft.on_dungeon_death(target, killer=char)
        delay = undercroft.RESPAWN_DELAY
        for drop in drops:
            char.msg("%s%s clatters onto the floor." % (drop.key[0].upper(), drop.key[1:]))
    else:
        killing_dmg_type = getattr(target.db, "last_damage_type", None) or weapon_damage_type(char)
        try:
            from world import overcap_play
            overcap_play.note_kill(char, target)
        except Exception:
            pass
        try:
            from world import newbie_quests
            newbie_quests.on_mob_killed(char, target)
        except Exception:
            pass
        try:
            from world import farmland_quests
            farmland_quests.on_mob_killed(char, target)
        except Exception:
            pass
        try:
            from world import pet_bounty
            if pet_bounty.is_collared_pet(target):
                pet_bounty.on_collared_pet_killed(char, target)
        except Exception:
            pass
        try:
            from world import gossamer_swamp
            if gossamer_swamp.is_swamp_monster(target):
                gossamer_swamp.on_swamp_monster_death(char, target, room, corpse=corpse)
        except Exception:
            pass
        try:
            # Mid-to-high areas built on world.midhigh_engine (Elf Forest, Ashfall
            # Citadel, Frostspire Crags, Drowned Reliquary): drop their loot, credit
            # quests and queue the area respawn. This hook was never called in play.
            _mh_area = getattr(target.db, "midhigh_area_id", None)
            if _mh_area:
                import importlib
                from world import midhigh_engine
                _mh_mod = importlib.import_module("world.area_%s" % _mh_area)
                if getattr(_mh_mod, "AREA_ID", None) == _mh_area and hasattr(_mh_mod, "MONSTER_SPECS"):
                    midhigh_engine.on_midhigh_monster_death(_mh_mod, char, target, room, corpse=corpse)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        delay = monsters.on_monster_death(target, killing_damage_type=killing_dmg_type)
    try:
        from commands.wave3_commands import maybe_moon_crystal_drop

        if not swallowed:
            maybe_moon_crystal_drop(char, target, room, corpse=corpse)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Guarantee named equipment drops on equipment monsters and schedule respawn if tracked.
    try:
        eq_drops = getattr(target.db, "equipment_drops", None)
        if eq_drops and room is not None and not getattr(target.ndb, "_eq_dropped", False):
            target.ndb._eq_dropped = True
            from evennia.utils.create import create_object
            dest = corpse if corpse is not None else room
            for spec in list(eq_drops):
                if isinstance(spec, dict):
                    iname = spec.get("name") or spec.get("key")
                    if not iname:
                        continue
                    it = create_object("typeclasses.items.GameItem", key=str(iname), location=dest)
                    for k, v in spec.items():
                        if k not in ("name", "key"):
                            setattr(it.db, k, v)
                    char.msg("|c%s drops %s!|n" % (target.key, iname))
                elif isinstance(spec, str) and spec.strip():
                    it = create_object("typeclasses.items.GameItem", key=spec.strip(), location=dest)
                    it.db.category = "armor"
                    it.db.magic = True
                    char.msg("|c%s drops %s!|n" % (target.key, spec.strip()))
    except Exception:
        pass
    ensure_player_stats(char)
    from world.character_creation import rewards_allowed
    creation_rewards = rewards_allowed(char)
    if creation_rewards:
        char.db.kills = int(char.db.kills) + 1
    try:
        from world import prestige

        prestige.practice_kill(char, "attack")
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    unarmed = not any(getattr(o.db, "wielded", False) for o in char.contents)
    if creation_rewards:
        species_extra = 0
        species_total = 0
        species_pct = 0
        try:
            from world import achievements, reboot_meta

            bonus = reboot_meta.species_first_kill_bonus(char, target)
            if bonus:
                extra = int(round(xp * bonus))
                xp += extra
                species_extra = extra
                species_total = xp
                species_pct = int(round(bonus * 100))
            xm = achievements.xp_mult(char)
            try:
                from world import dm_persona
                xm *= dm_persona.higher_level_xp_mult(char, target)
                xm *= dm_persona.new_species_xp_mult(char, target)
            except Exception:
                pass
            if xm > 1.0:
                xp = int(round(xp * xm))
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        try:
            from world import world_events
            if world_events.blood_moon_active():
                xp = int(round(xp * world_events.xp_mult()))
                char.msg("|r[BLOOD MOON FRENZY]|n Double experience under the Crimson Moon!")
        except Exception:
            pass
        try:
            from world import weakspots, kings_grace, bloodmancer
            ws_xp_mult, _, _ = weakspots.record_weakspot_kill(char, target)
            if ws_xp_mult > 1.0:
                xp = int(round(xp * ws_xp_mult))
            kings_grace.check_combat_kill_whims(char, target, unarmed=unarmed)
            if room:
                bloodmancer.accelerate_corpse_rite(room, seconds=60.0)
        except Exception:
            pass
        if corpse_roach_xp is None and not getattr(target.db, "fixed_xp_reward", False):
            try:
                from world import high_combat
                xp = high_combat.difficulty_xp(char, target, xp)
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
        if corpse_roach_xp is not None:
            xp = corpse_roach_xp
            species_extra = 0
        else:
            try:
                from world import quiet_realm
                xp = quiet_realm.apply(char, target, xp)
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
        shared_xp_base = xp
        solo_kill = False
        try:
            from world import party_xp as _solo_party
            solo_kill = not _solo_party.party_for_kill(char, target)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        try:
            from world import races as _races

            r_mult = _races.exp_multiplier(char)
            if r_mult != 1.0:
                xp = max(1, int(round(xp * r_mult)))
        except Exception:
            pass
        try:
            from world import extreme_classes as _extreme

            d_mult = _extreme.dragon_xp_multiplier(char)
            if d_mult != 1.0:
                xp = max(1, int(round(xp * d_mult)))
        except Exception:
            pass
        try:
            from world import traveler_autowalk

            if traveler_autowalk.is_active(char):
                xp = max(1, int(round(xp * traveler_autowalk.XP_MULT)))
                traveler_autowalk.note_kill(char, xp)
        except Exception:
            pass
        try:
            from world import party_xp

            xp = party_xp.share_kill_xp(char, target, xp, base_xp=shared_xp_base)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        if corpse_roach_xp is not None:
            xp = corpse_roach_xp
        char.db.xp = int(char.db.xp) + xp
        try:
            from world import party_xp as _party_xp
            _party_xp.record_party_xp(char, xp)
        except Exception:
            pass
        try:
            from world import dog_companion
            dog_companion.award_fight_xp(char, dog_snapshot)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        try:
            from world import player_stats
            player_stats.record_xp(char, xp)
        except Exception:
            pass
        if species_extra:
            from world import combat_prose
            from world.formatting import wrap_plain

            undead_kind = achievements.undead_species(target)
            species_name = undead_kind or achievements.species_head_noun(achievements.species_of(target))
            if not undead_kind and target.attributes.get("proper_name"):
                species_name = combat_prose.short_combat_name(target)
            # Include the later kill multipliers in the reported bonus.
            actual_bonus = int(round(xp * species_extra / float(species_total))) if species_total else species_extra
            char.msg("\n".join(wrap_plain(
                "First %s kill! (+%d%% XP)" % (species_name, species_pct), 38)))
        char.msg("You receive %d exp." % xp)
        if solo_kill:
            from world.combat_display import record_solo_kill
            record_solo_kill(char, xp)
    try:
        from world import blood_bar
        blood_bar.add_blood_on_kill(char, target)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world import achievements

        achievements.on_kill(char, target, unarmed=unarmed)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world import ecosystem

        ecosystem.on_kill(char, target)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world import town_reputation

        town_reputation.on_kill(char, target)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    if corpse is not None:
        try:
            from world import corpse_ecosystem
            corpse_ecosystem.after_kill(char, corpse)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    try:
        from world.city_quests import on_monster_kill

        on_monster_kill(char, target)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    # Notify when ready to advance with Achman (east of the Adventurers' Guild Entrance).
    cur_level = int(char.db.level)
    need = xp_to_next(cur_level)
    import time as _t
    # Sebastian 29 Dec: once when ready (Levels 1 to 5 only), then every 20 kills.
    _ready = int(char.db.xp) >= need
    if _ready:
        if char.db.lvl_nag_level != cur_level:
            char.db.lvl_nag_level = cur_level
            char.db.lvl_nag_kills = 0
            _show = cur_level <= 5
        else:
            char.db.lvl_nag_kills = int(char.db.lvl_nag_kills or 0) + 1
            _show = char.db.lvl_nag_kills % 20 == 0
    else:
        _show = False
    if _show:
        char.msg(
            "|gYou have enough experience (%d / %d) to reach Level %d! "
            "Visit Achman east of the Adventurers' Guild Entrance and type: |wadvance|n"
            % (int(char.db.xp), need, cur_level + 1)
        )
    if _party_loot_ctx:
        _party_hints.safe(_party_hints.after_kill, _party_loot_ctx)

    # Multi-target kill: keep remaining engaged mobs fighting and switch focus cleanly.
    engaged = [
        m for m in (getattr(char.ndb, "engaged_mobs", None) or [])
        if m is not target and is_monster(m) and m.location == char.location and int(m.db.hp or 0) > 0
    ]
    char.ndb.engaged_mobs = engaged
    if keep_engaged:
        cur = getattr(char.ndb, "combat_target", None)
        if cur is target or not _alive_foe(char, cur):
            if engaged and int(char.db.hp or 0) > 0:
                char.ndb.combat_target = engaged[0]
                _ensure_loop(char)
                char.msg("You turn on %s." % foe_phrase(engaged[0]))
            elif not engaged:
                stop_combat(char)
        return delay, level
    if not keep_engaged:
        if engaged:
            nxt = engaged[0]
            start_combat(char, nxt, announce=False)
            char.ndb.engaged_mobs = engaged
            char.ndb.combat_queue = list(engaged[1:])
            char.msg("You turn on %s." % foe_phrase(nxt))
        else:
            queue = list(getattr(char.ndb, "combat_queue", None) or [])
            if queue and char.location:
                alive_queue = [
                    m for m in queue
                    if m is not target and is_monster(m) and m.location == char.location and int(m.db.hp or 0) > 0
                ]
                if alive_queue:
                    nxt = alive_queue[0]
                    rest = alive_queue[1:]
                    start_combat(char, nxt, announce=True)
                    char.ndb.combat_queue = rest
                else:
                    char.ndb.combat_queue = []
    return delay, level


def player_died(char, target, cause=None):
    from world.monsters import guild_entrance
    from world import spell_chant

    if char is None or getattr(char.ndb, "_player_death_in_progress", False):
        return
    from world.gifts import save_from_death
    if save_from_death(char):
        return
    char.ndb._player_death_in_progress = True
    if char.db.lava_golem_id:
        from world import lava_golem
        lava_golem.crumble(lava_golem.current(char))
    death_completed = False
    try:
        result = _player_died_impl(char, target, cause=cause)
        death_completed = True
        return result
    finally:
        char.ndb._player_death_in_progress = False
        if death_completed and getattr(char.db, "holm_party_id", None) is not None:
            from world import party_hints

            party_hints.safe(party_hints.on_death, char)


def _player_died_impl(char, target, cause=None):
    from world.monsters import guild_entrance
    from world import spell_chant

    spell_chant.cancel(char, "down")

    try:
        from world import player_stats
        player_stats.record_death(char)
    except Exception:
        pass

    stop_combat(char)
    from world import hell_overhaul

    try:
        from world import onboarding

        onboarding.add_scar(char, target, getattr(char.location, "key", None))
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    char.msg("|rYou fall to the ground DEAD!|n")
    try:
        from world import pet_bounty
        if pet_bounty.is_marked_for_death(char):
            pet_bounty.on_marked_player_slain(char, slayer=target)
    except Exception:
        pass
    try:
        from world import death_channel

        death_channel.announce_player_death(char, killer=target, cause=cause)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        hell_overhaul.broadcast_death(char, target)
    if char.location:
        char.location.msg_contents("%s collapses to the ground." % char.key, exclude=[char])
    ensure_player_stats(char)
    char.db.hp = int(char.db.max_hp)
    try:
        from world import spells

        spells.restore_sp(char)
    except Exception:
        pass
    try:
        from world import achievements

        achievements.on_player_death(char, target)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    # Wave 3: the soul wakes in Hell and chooses a road back (resurrect, reborn, ferry).
    try:
        from world.areas import hell
        from evennia.utils.search import search_object_by_tag

        hub = search_object_by_tag(key="hell_hub", category="hell_id")
        if hub:
            site = char.location
            res = hell.enter_hell(char, death_site=site, killer=getattr(target, "key", None))
            char.db.death_site = site
            char.move_to(hub[0], quiet=True)
            char.db.hell_returning = False
            for line in hell_overhaul.after_death_lines():
                char.msg(line)
            char.msg(hell_overhaul.hell_banner())
            char.msg("Type hell to see your roads back: resurrect, ferry, or wait for a live Healer to cast reborn.")
            return
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    guild = guild_entrance()
    if guild is not None:
        char.move_to(guild, quiet=True)
    char.msg("You wake up safely in the Adventurer Guild Entrance, your wounds healed and your spell points restored.")
    if guild is not None:
        guild.msg_contents("%s wakes up on the guild floor, looking shaken." % char.key, exclude=[char])


REGEN_TICK_SECONDS = 25   # passive HP/SP regen cadence, 20 to 30 seconds
_LAST_REGEN = {"at": None}


def regen_due(now=None, force=False):
    """True when at least REGEN_TICK_SECONDS passed since the last passive regen tick."""
    now = time.time() if now is None else now
    last = _LAST_REGEN["at"]
    if force or last is None or now - last >= REGEN_TICK_SECONDS or now < last:
        _LAST_REGEN["at"] = now
        return True
    return False


def regen_tick(now=None, force=False):
    """Passive HP and SP regeneration, once every REGEN_TICK_SECONDS, out of combat.

    The maintenance script calls this every 5 seconds. The cadence gate keeps
    passive regen to one tick per 25 seconds. Players who regain HP or SP see
    one short tick-up line. Players already full see nothing.
    """
    now = time.time() if now is None else now
    if not regen_due(now, force=force):
        return 0
    from world import spells

    ticked = 0
    for obj in ObjectDB_players():
        if obj.db.max_hp is None:
            continue
        try:
            prev_hp = int(obj.db.hp or 0)
            max_hp = int(obj.db.max_hp or 0)
            prev_sp = int(obj.db.sp or 0)
            max_sp = int(obj.db.max_sp or 0)
            prev_ep = obj.db.ep
            max_ep = obj.db.max_ep
            hp_gain = _regen_one(obj, now)
            sp_gain = spells.regen_sp_one(obj, now)
            try:
                from world import party_buffs as _pb
                _cm = _pb.clarity_sp_regen_mult(obj)
                if _cm > 1.0 and sp_gain > 0:
                    _before = int(obj.db.sp or 0)
                    obj.db.sp = min(int(obj.db.max_sp or _before), _before + int(round(sp_gain * (_cm - 1.0))))
                    sp_gain += int(obj.db.sp or 0) - _before
            except Exception:
                pass
            ep_gain = _regen_ep_one(obj, now)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
            continue
        if hp_gain or sp_gain or ep_gain:
            ticked += 1
            hp_full = hp_gain > 0 and prev_hp < max_hp and int(obj.db.hp or 0) >= max_hp
            ep_full = (
                ep_gain > 0
                and prev_ep is not None
                and max_ep is not None
                and int(prev_ep) < int(max_ep)
                and int(obj.db.ep or 0) >= int(max_ep)
            )
            sp_full = sp_gain > 0 and max_sp > 0 and prev_sp < max_sp and int(obj.db.sp or 0) >= max_sp
            _report_regen(obj, hp_gain, sp_gain, ep_gain=ep_gain, hp_full=hp_full, ep_full=ep_full, sp_full=sp_full)
    return ticked


def _report_regen(obj, hp_gain, sp_gain, ep_gain=0, hp_full=False, ep_full=False, sp_full=False):
    try:
        from world import stat_engine, campfire

        warm = campfire.has_campfire(getattr(obj, "location", None))
        msgs = []
        if warm and (hp_gain or sp_gain or ep_gain):
            msgs.append(campfire.pick_campfire_tick_line(obj))
        line = stat_engine.regen_line(
            hp_gain, sp_gain,
            int(obj.db.hp or 0), int(obj.db.max_hp or 0),
            int(obj.db.sp or 0), int(obj.db.max_sp or 0),
            campfire_warmth=warm)
        if line:
            msgs.append(line)
        if hp_full:
            msgs.append("|gYou feel fully healed.|n")
        if ep_full:
            msgs.append("|gYou feel refreshed.|n")
        if sp_full:
            msgs.append("|cYour body glows with magical energy.|n")
        if msgs:
            obj.msg("\n".join(msgs))
    except Exception:
        from evennia.utils import logger
        logger.log_trace()


def _regen_blocked(obj, now):
    if in_combat(obj):
        return True
    last = obj.ndb.last_combat_time
    if last and now - last < ROUND_SECONDS:
        return True
    return False


def _hunger_regen_mult(obj):
    """Return canonical DaranMadrox hunger regen multiplier (0.0 at Starved, 0.85 at Full)."""
    pct = getattr(getattr(obj, "db", None), "hunger_pct", None)
    if pct is None:
        return 1.0
    try:
        from world.core_scales_and_artifacts import get_hunger_tier

        return float(get_hunger_tier(float(pct))["regen_multiplier"])
    except Exception:
        return 1.0


HP_REST_REGEN_MULT = 3.0
HP_REST_POSTURES = ("sitting", "resting", "meditating")


def is_hp_resting(obj):
    posture = str(getattr(getattr(obj, "db", None), "posture", "") or "").strip().lower()
    return posture in HP_REST_POSTURES


def hp_posture_mult(obj):
    """HP regen multiplier from posture: sitting, resting, or meditating."""
    return HP_REST_REGEN_MULT if is_hp_resting(obj) else 1.0


def _regen_one(obj, now):
    """Apply one HP regen tick. Campfire ticks heal random varied 5 to 15 HP."""
    if _regen_blocked(obj, now):
        return 0
    hp, mx = int(obj.db.hp or 0), int(obj.db.max_hp)
    if hp <= 0 or hp >= mx:
        return 0
    h_mult = _hunger_regen_mult(obj)
    if h_mult <= 0.0:
        return 0
    try:
        from world import stat_engine

        amount = stat_engine.hp_regen_amount(obj)
    except Exception:
        amount = max(REGEN_MIN, int(round(mx * REGEN_FRACTION)))
    amount = max(1, int(round(amount * h_mult * hp_posture_mult(obj))))
    # Sebastian 29 Dec: the campfire adds to normal regen, never replaces it.
    try:
        from world import campfire

        if campfire.has_campfire(getattr(obj, "location", None)):
            amount += int(campfire.campfire_heal_amount())
            try:
                from world import traveler_guild

                amount += int(traveler_guild.camp_lore_bonus(obj.location))
            except Exception:
                pass
    except Exception:
        pass
    try:
        from world import party_buffs as _pb
        amount = max(1, int(round(amount * _pb.vigor_hp_regen_mult(obj))))
    except Exception:
        pass
    obj.db.hp = min(mx, hp + amount)
    return int(obj.db.hp) - hp


def _regen_ep_one(obj, now):
    """Apply one passive EP regen tick when EP is tracked and below max."""
    if _regen_blocked(obj, now):
        return 0
    if obj.db.max_ep is None or obj.db.ep is None:
        return 0
    ep, mx = int(obj.db.ep or 0), int(obj.db.max_ep or 0)
    if mx <= 0 or ep >= mx:
        return 0
    amount = max(3, int(round(mx * 0.08)))
    try:
        from world import gear_sets_bis

        amount += int(gear_sets_bis.equipped_ep_regen_bonus(obj) or 0)
    except Exception:
        pass
    try:
        from world import campfire

        if campfire.has_campfire(getattr(obj, "location", None)):
            amount = max(amount, 8)
    except Exception:
        pass
    obj.db.ep = min(mx, ep + amount)
    return int(obj.db.ep) - ep


def ObjectDB_players():
    from evennia.objects.models import ObjectDB
    return list(ObjectDB.objects.filter(db_account__isnull=False))


# ------------------------------------------------------------ info views
def fight_estimate(char, target):
    """Estimate rounds needed by each side, using current HP and existing combat rules."""
    from world import prestige, monster_grading, darwinism

    def safe(fn, default):
        try:
            return fn()
        except Exception:
            return default

    low, high = player_damage_range(char)
    avg = (float(low) + float(high)) / 2.0
    from world import stat_engine

    hit_bonus = float(safe(lambda: prestige.attack_hit_bonus(char), 0.0))
    stat_acc = float(safe(lambda: stat_engine.accuracy_bonus(char), 0.0))
    try:
        from world import corpse_ecosystem
        fervor = corpse_ecosystem.righteous_fervor_bonuses(char)
    except Exception:
        fervor = {"active": False}
    mult = float(safe(lambda: prestige.melee_damage_mult(char), 1.0))
    if fervor.get("active"):
        hit_bonus += float(fervor.get("hit_bonus", 0.0))
        mult *= float(fervor.get("damage_mult", 1.0))
    mult *= float(safe(lambda: _ach_damage(char, target), 1.0))
    mult *= float(safe(lambda: monster_grading.power_spike_mult(char), 1.0))
    mult *= 1.0 - float(safe(lambda: monster_grading.area_physical_resist(target), 0.0))
    res_map = getattr(target.db, "darwin_resist", None)
    dtype = safe(lambda: weapon_damage_type(char), "unarmed")
    resistance = float(safe(lambda: darwinism.effective_resistance(
        res_map, dtype, target.db.darwin_last_combat_at, time.time(),
        target.db.level, target.db.zone_max_level, bool(target.db.starter_ward)), 0.0))
    mult *= max(0.0, 1.0 - resistance)
    if safe(lambda: is_exhausted(char), False):
        mult *= EXHAUSTED_DAMAGE_MULT
    p_wound = float(safe(lambda: wound_penalty(char), 0.0))
    m_wound = float(safe(lambda: wound_penalty(target), 0.0))

    avoided = max(
        max(0.03, 0.08 - hit_bonus * 0.5 - stat_acc),
        max(0.06, 0.18 - hit_bonus - stat_acc),
    )
    p_hit = max(0.0, min(1.0, 1.0 - avoided)) * (1.0 - p_wound)

    swings = 1.0
    dh = _trained_skill_pct(char, "double_hit", "double hit")
    mh = _trained_skill_pct(char, "multi_hit", "multi hit")
    dw = _trained_skill_pct(char, "dual_wield", "dual wield")
    if dh > 0:
        swings += min(0.85, 0.25 + dh / 140.0)
    if mh > 0:
        swings += min(0.75, 0.15 + mh / 150.0)
    if dw > 0 and sum(1 for o in char.contents if getattr(o.db, "wielded", False)) >= 2:
        swings += 1.0

    s = settings(char)
    if not s.get("attack", True):
        p_hit = 0.0
    p_damage = max(1.0, avg * mult * (1.0 - p_wound)) * p_hit * swings
    target_hp = max(0, int(target.db.hp or 0))
    try:
        from world import pantheon
        if pantheon.is_invulnerable_avatar(target):
            p_damage = 0.0
    except Exception:
        pass

    mlow = int(target.db.dmg_min or 1)
    mhigh = int(target.db.dmg_max or 2)
    profile = endgame_multi_attack_profile(target)
    hit_cap = monster_grading.monster_hit_cap(target.db.level)
    if target.db.city_guard:
        hit_cap = None
    if hit_cap is not None:
        profile = None
        mlow, mhigh = monster_grading.clamp_damage_range(target.db.level, mlow, mhigh)
    gentle = is_gentle_starter(target)
    if profile is not None:
        mswings = (profile["min_swings"] + profile["max_swings"]) / 2.0
        mlow, mhigh = profile["dmg_min"], profile["dmg_max"]
    elif gentle and int(target.db.level or 1) <= 1:
        mswings = 1.0
    else:
        mswings = 4.0 / 3.0
    extra = getattr(target.db, "attacks", None)
    if extra and isinstance(extra, (int, float)) and extra > mswings:
        mswings = float(extra)

    reduction = armor_reduction(char)
    from world import bloodmancer
    coag = int(safe(lambda: bloodmancer.coagulate_armor_bonus(char), 0))
    ward = float(safe(lambda: prestige.sanctify_reduction(char), 0.0))
    mhigh = max(mlow, mhigh)
    if mhigh - mlow > 200:
        samples = [mlow + (mhigh - mlow) * i / 200.0 for i in range(201)]
    else:
        samples = list(range(mlow, mhigh + 1))
    values = []
    from world import pantheon
    taken = float(safe(lambda: pantheon.apostasy_damage_taken_mult(char), 1.0))
    for d in samples:
        if profile is not None:
            v = max(10, min(18, d - min(2, reduction // 4)))
        else:
            v = max(1, d - (reduction + coag))
        if ward:
            v = max(1, int(round(v * (1.0 - ward))))
        v = max(1, int(round(v * taken)))
        crit = v if gentle else v * 2
        if gentle and int(char.db.level or 1) <= 1:
            cap = max(1, int(char.db.max_hp or 60) // 5)
            v, crit = min(v, cap), min(crit, cap)
        v_final = max(1, round(v * (1.0 - m_wound)))
        c_final = max(1, round(crit * (1.0 - m_wound)))
        if hit_cap is not None:
            v_final, c_final = min(v_final, hit_cap), min(c_final, hit_cap)
        values.append(0.94 * v_final + 0.06 * c_final)
    mavg = sum(values) / float(len(values))
    mavoid = 0.15
    if s.get("defend", True):
        dodge = float(safe(lambda: stat_engine.dodge_chance(char), 0.28))
        dodge += float(safe(lambda: prestige.dodge_bonus(char), 0.0)) + float(safe(lambda: _ach_dodge(char), 0.0))
        mavoid = max(mavoid, dodge)
    mhit = max(0.0, min(1.0, 1.0 - mavoid)) * (1.0 - m_wound)
    if _trained_skill_pct(char, "parry") > 0:
        mhit *= 1.0 - float(safe(lambda: prestige.parry_chance(char), 0.0))
    m_damage = mavg * mhit * mswings
    if hit_cap is not None:
        m_damage = min(m_damage, float(monster_grading.monster_round_cap(target.db.level)))

    player_hp = max(0, int(char.db.hp or 0))
    to_kill = target_hp / p_damage if p_damage > 0 else float("inf")
    to_die = player_hp / m_damage if m_damage > 0 else float("inf")
    if to_kill == 0:
        ratio = float("inf")
    elif to_kill == float("inf"):
        ratio = 0.0
    else:
        ratio = to_die / to_kill
    return {"player_rounds": to_kill, "monster_rounds": to_die, "ratio": ratio}


def consider_verdict(estimate):
    import math

    ratio = estimate["ratio"]
    # The player strikes first in every combat round.
    if math.ceil(estimate["player_rounds"]) <= math.ceil(estimate["monster_rounds"]):
        first = True
    else:
        first = False
    if estimate["monster_rounds"] <= 1 and estimate["player_rounds"] > 1:
        return "Run."
    if ratio >= 4.0:
        return "It seems much weaker than you.\nEasy win."
    if ratio >= 1.6:
        return "It seems weaker than you."
    if ratio >= 0.8:
        return "An even fight. Could go either way."
    if ratio >= 0.55:
        return "It seems stronger than you.\nBe careful."
    if ratio >= 0.3 or first:
        return "It seems much stronger than you.\nYou would likely die."
    return "Run."


def consider_text(char, target):
    ensure_player_stats(char)
    mlvl = int(target.db.level or 1)
    plvl = int(char.db.level)
    verdict = consider_verdict(fight_estimate(char, target))
    from world.formatting import wrap_plain

    lines = wrap_plain("You consider %s." % target.tier_name(), 38)
    lines += wrap_plain("It is level %d. You are level %d." % (mlvl, plvl), 38)
    lines += wrap_plain(verdict, 38)
    try:
        from world import mob_reboot_kits
        for _sline in mob_reboot_kits.format_mob_scout_lines(target, detailed=True):
            lines += wrap_plain(_sline, 38)
    except Exception:
        pass
    res = getattr(target.db, "darwin_resist", None)
    if hasattr(res, "items") and res:
        parts = ["%s (%d%%)" % (k, int(round(float(v) * 100))) for k, v in sorted(res.items()) if float(v) > 0]
        if parts:
            lines.append("|yDarwinistic adaptation: resistant to %s. Switch weapons or spells.|n" % ", ".join(parts))
    return "\n".join(lines)


def fullness_text(char):
    for attr in ("fullness", "full_until_reboot", "full"):
        val = char.attributes.get(attr)
        if val is None:
            continue
        if isinstance(val, bool):
            return "Full (until the daily reboot)" if val else "Hungry"
        return str(val)
    return None


def short_status(char):
    ensure_player_stats(char)
    from world import spells

    spells.ensure_sp(char)
    parts = ["HP:%d (%d)" % (int(char.db.hp), int(char.db.max_hp)),
             "SP:%d (%d)" % (int(char.db.sp), int(char.db.max_sp)),
             "Level:%d" % int(char.db.level),
             "XP:%d" % int(char.db.xp),
             "Kills:%d" % int(char.db.kills),
             "Coins:%s" % coins_short(char)]
    try:
        from world import blood_bar
        parts.append("Blood:%s" % blood_bar.blood_label(char))
    except Exception:
        pass
    full = fullness_text(char)
    parts.append("Fullness:%s" % ("Full" if full and full.startswith("Full") else (full or "Hungry")))
    try:
        from world import prestige

        if prestige.prestige_rank(char):
            parts.append(prestige.prestige_label(char))
    except Exception:
        pass
    return "  ".join(parts)


def coins_short(char):
    try:
        from world.evennia_systems import silver

        s = silver(char)
    except Exception:
        s = int(char.db.silver or 0)
    return "%ds %db" % (s, int(char.db.bronze or 0))


def _load_row(char):
    try:
        from world import stat_engine

        return stat_engine.load_line(char)
    except Exception:
        return "Load: unknown"


def _growth_row(char):
    try:
        from world import stat_engine

        return stat_engine.growth_line(char)
    except Exception:
        return "Age: 0d"


def score_text(char):
    """Canonical Islands of Myth boxed score sheet (world.score_sheet)."""
    from world.score_sheet import render_score

    return render_score(char)


def legacy_score_text(char):
    ensure_player_stats(char)
    from world import spells, prestige, races as _races
    from world.formatting import screen_width

    spells.ensure_sp(char)
    prestige.ensure(char)
    level = int(char.db.level)
    need = xp_to_next(level)
    low, high = player_damage_range(char)
    _race_label = _races.current_race(char)
    full = fullness_text(char) or "Hungry"
    soul_str = "Balanced"
    try:
        from world import ecosystem
        soul_str = ecosystem.soul_text(char)
    except Exception:
        pass
    blood_str = "0%"
    patron_str = "None"
    try:
        from world import blood_bar, pantheon
        blood_str = blood_bar.blood_label(char)
        pg = pantheon.primary_god(char)
        if pg:
            patron_str = "%s (%d)" % (pantheon.DEITIES[pg]["short"], pantheon.devotion(char, pg))
            if pantheon.secret_gods(char):
                patron_str += " +%d" % len(pantheon.secret_gods(char))
    except Exception:
        pass

    sw = screen_width(char)
    if sw < 64:
        inner = max(30, sw - 2)
        bar = "+" + "-" * inner + "+"

        def mrow(text):
            t = (" " + str(text))[:inner]
            return "|" + t + " " * max(0, inner - len(t)) + "|"

        lines = [
            bar,
            mrow("%s" % char.key),
            mrow("Race: %s (XP %d%%)" % (_race_label, _races.exp_rate(char))),
            mrow("Class: %s  Lvl %d" % (prestige.char_class(char), level)),
        ]
        if prestige.prestige_rank(char):
            lines.append(mrow("Prestige: %s" % prestige.prestige_label(char)))
        lines.extend([
            mrow("XP: %d / %d (need %d)" % (int(char.db.xp), need, max(0, need - int(char.db.xp)))),
            mrow("Kills: %d  Coins: %s" % (int(char.db.kills), coins_short(char))),
            bar,
            mrow("HP: %d/%d  SP: %d/%d" % (int(char.db.hp), int(char.db.max_hp), int(char.db.sp), int(char.db.max_sp))),
            mrow("Dmg: %d-%d  Wpn:%d  Arm:%d" % (low, high, weapon_bonus(char), armor_reduction(char))),
            mrow(_load_row(char)),
            mrow(_growth_row(char)),
            mrow("Light: %s" % ("glowing" if spells.light_active(char) else "none")),
            mrow("Food: %s" % ("Full" if full.startswith("Full") else full)),
            mrow("Soul: %s" % soul_str),
            mrow("Blood: %s  God: %s" % (blood_str, patron_str)),
        ])
        try:
            from world import corpse_buffs

            cbuffs = corpse_buffs.active_corpse_buff_labels(char)
            if cbuffs:
                lines.append(mrow("Status: %s" % ", ".join(cbuffs)))
        except Exception:
            pass
        if prestige.legacies(char):
            lines.append(mrow("Legacy: %s" % prestige.legacy_summary(char)))
        lines.append(bar)
        return "\n".join(lines)

    width = min(76, sw - 4)
    bar = "," + "-" * width + "."
    mid = "||" + "-" * width + "||"

    def row(left, right=""):
        text = " " + left
        if right:
            gap = width - len(text) - len(right) - 1
            text = text + " " * max(1, gap) + right + " "
        else:
            text = text + " " * max(0, width - len(text))
        return "||" + text[:width] + "||"

    lines = [bar,
             row("%s the Adventurer" % char.key, "Race           :  %s" % _race_label),
             row("Class          :  %s" % prestige.char_class(char),
                 ("Prestige       :  %s" % prestige.prestige_label(char)) if prestige.prestige_rank(char) else ""),
             row("Level          :  %d" % level, "Kills          :  %d" % int(char.db.kills)),
             row("Experience     :  %d" % int(char.db.xp), "Next level     :  %d" % need),
             row("To Next Level  :  %d" % max(0, need - int(char.db.xp)),
                 "Coins          :  %s" % coins_short(char).replace("s ", " silver, ").replace("b", " bronze")),
             mid,
             row("Hit Points     :  %d (%d)" % (int(char.db.hp), int(char.db.max_hp)),
                 "Damage         :  %d to %d" % (low, high)),
             row("Spell Points   :  %d (%d)" % (int(char.db.sp), int(char.db.max_sp)),
                 "Arcane light   :  %s" % ("glowing" if spells.light_active(char) else "none")),
             row("Weapon bonus   :  %d" % weapon_bonus(char), "Armor absorb   :  %d" % armor_reduction(char)),
             row("Fullness       :  %s" % full, "Soul           :  %s" % soul_str),
             row("Blood Bar      :  %s" % blood_str, "Patron Deity   :  %s" % patron_str),
             row("Carried        :  %s" % _load_row(char).replace("Load: ", ""))]
    lines.append(row("Racial XP Rate :  %d%%" % _races.exp_rate(char)))
    try:
        from world import corpse_buffs

        cbuffs = corpse_buffs.active_corpse_buff_labels(char)
        if cbuffs:
            lines.append(row("Status         :  %s" % ", ".join(cbuffs)))
    except Exception:
        pass
    if prestige.legacies(char):
        lines.append(row("Legacies       :  %s" % prestige.legacy_summary(char)))
    lines.append("'" + "-" * width + "'")
    return "\n".join(lines)


from world import combat_output as _combat_output

_untracked_hit_line = _hit_line


def _hit_line(*args, **kwargs):
    result = _untracked_hit_line(*args, **kwargs)
    if _combat_output._capture is not None:
        _combat_output.note("hit", result)
    return result


_player_attacks = _combat_output.attacks(True)(_player_attacks)
_monster_attacks = _combat_output.attacks(False)(_monster_attacks)
combat_round = _combat_output.round_output(combat_round)
_combat_output.install()
