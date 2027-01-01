"""
Ashen Fist: the DEX guild, unarmed or dagger (BBSB-182, 31 Dec 2026).

Layout (Sebastian, 29 Dec 2026): one shared unarmed root, trained first,
then the fist branch and the dagger branch (Nightblade, absorbed).

  Shared unarmed root (Ashen Fist guild levels 1 to 5, before Nightblade
  opens at Ashen Fist 5): attack, tanking, dodge, unarmed strike,
  martial arts, punch, flying kick.

  Fist branch: animal stances (Tiger, Toad, Crane, Snake, Dragon), fast
  hits, counters, interrupts, and a grappling chain: clinch, takedowns
  (hip toss, body slam), submissions (armbar, choke).

  Dagger branch (Nightblade): stealth, poison (venom coat), backstab,
  stab, bleed on repeated stabs.

Unlock order follows the Islands of Myth listed order in
/workspace/holm_research/iom_guilds/skill_order.md. Existing unlock levels
are never raised, so no existing character loses a skill it could use.

Evennia first: stances are BaseBuffs on the buffs contrib, stealth uses the
cooldowns contrib. Combat hooks wrap existing functions at import time so
the shared combat files stay untouched for other workers.

No em dashes or en dashes.
"""

import random
import time

from evennia.contrib.rpg.buffs import BaseBuff

from world import ashen_fist_prose as PROSE

ASHEN = "Ashen Fist"
NIGHTBLADE = "Nightblade"

# ------------------------------------------------------------------ skills
# key: (description, style, power, ep cost, branch)
NEW_SKILLS = {
    "tanking": ("Guard the allies behind you and hold the front line.", "passive", 0, 0, "root"),
    "martial arts": ("Trained hands and feet. Your unarmed blows land surer.", "passive", 0, 0, "root"),
    "punch": ("A straight punch from a settled stance.", "strike", 1.25, 2, "root"),
    "clinch": ("Close in and grip a humanoid foe to set up grappling.", "special", 0, 5, "fist"),
    "hip toss": ("Throw a clinched foe over your hip. It falls for 1 round.", "special", 1.3, 8, "fist"),
    "body slam": ("Lift a clinched foe and slam it down. It falls for 1 round.", "special", 1.6, 10, "fist"),
    "armbar": ("Break the arm of a clinched or downed foe.", "special", 0.8, 9, "fist"),
    "choke": ("Choke a clinched or downed foe unconscious for 2 to 3 rounds.", "special", 0.4, 10, "fist"),
    "counter": ("Slip a blow and strike back at once.", "special", 1.5, 6, "fist"),
    "interrupt": ("A sharp strike that breaks a foe's action for 1 round.", "special", 1.1, 6, "fist"),
    "tiger stance": ("Tiger stance: more and faster hits, weaker guard.", "stance", 0, 3, "fist"),
    "toad stance": ("Toad stance: tough and hard to move, slower hits.", "stance", 0, 3, "fist"),
    "crane stance": ("Crane stance: dodge and counter, lighter blows.", "stance", 0, 3, "fist"),
    "snake stance": ("Snake stance: critical hits and stuns, thin guard.", "stance", 0, 3, "fist"),
    "dragon stance": ("Dragon stance: balanced power, counters and interrupts.", "stance", 0, 3, "fist"),
    "stealth": ("Slip out of sight before a fight, for a clean opening.", "special", 0, 4, "dagger"),
    "stab": ("A quick dagger stab. Repeated stabs open a bleed.", "special", 1.2, 3, "dagger"),
    "bleed": ("Your repeated stabs leave wounds that keep bleeding.", "passive", 0, 0, "dagger"),
}

ALIASES = {
    "hiptoss": "hip toss", "toss": "hip toss", "bodyslam": "body slam", "slam": "body slam",
    "hide": "stealth", "sneak": "stealth",
}

# Stance tradeoffs. Multipliers and flat bonuses.
STANCES = {
    "tiger": {"damage": 1.15, "dodge": -0.04, "taken": 1.05, "extra_hit": 0.25, "crit": 0.0, "counter": 0.0, "interrupt": 0.0},
    "toad": {"damage": 0.90, "dodge": 0.06, "taken": 0.85, "extra_hit": 0.0, "crit": 0.0, "counter": 0.0, "interrupt": 0.0},
    "crane": {"damage": 0.92, "dodge": 0.12, "taken": 1.0, "extra_hit": 0.0, "crit": 0.0, "counter": 0.25, "interrupt": 0.0},
    "snake": {"damage": 1.0, "dodge": -0.02, "taken": 1.10, "extra_hit": 0.0, "crit": 0.15, "counter": 0.0, "interrupt": 0.05},
    "dragon": {"damage": 1.08, "dodge": 0.04, "taken": 0.95, "extra_hit": 0.08, "crit": 0.04, "counter": 0.10, "interrupt": 0.20},
}
STANCE_SKILL = {s: "%s stance" % s for s in STANCES}

# Unlock levels. Existing levels are kept as they are.
ROOT_PLAN = {
    "attack": 1, "tanking": 1, "dodge": 2, "unarmed strike": 3, "martial arts": 3,
    "punch": 4, "flying kick": 5,
}
FIST_PLAN = {
    "clinch": 6, "counter": 7, "hip toss": 8, "tiger stance": 9, "toad stance": 9,
    "body slam": 10, "crane stance": 11, "snake stance": 11, "interrupt": 12,
    "armbar": 13, "choke": 14, "dragon stance": 19,
}
DAGGER_PLAN = {"stab": 3, "stealth": 9, "bleed": 14}

ROOT_SKILLS = ("attack", "tanking", "dodge", "unarmed strike", "martial arts", "punch", "flying kick")

EP_COSTS = {k: v[3] for k, v in NEW_SKILLS.items()}

STANCE_SECONDS = 1800
CLINCH_SECONDS = 24
DOWN_ROUNDS = 1
BROKEN_ARM_SECONDS = 60
STEALTH_SECONDS = 120
BLEED_ROUNDS = 3


# ------------------------------------------------------------------ buffs
class StanceBuff(BaseBuff):
    key = "ashen_stance"
    name = "Stance"
    duration = STANCE_SECONDS
    refresh = True
    unique = True
    cache = {"stance": ""}


class StealthBuff(BaseBuff):
    key = "ashen_stealth"
    name = "Hidden"
    duration = STEALTH_SECONDS
    refresh = True
    unique = True


def _handler(obj):
    try:
        from evennia.contrib.rpg.buffs import BuffHandler
        h = getattr(obj, "buffs", None)
        if isinstance(h, BuffHandler):
            return h
        return BuffHandler(obj)
    except Exception:
        return None


def _buff(obj, key):
    h = _handler(obj)
    if h is None:
        return None
    try:
        b = h.get(key)
    except Exception:
        return None
    if b is None:
        return None
    try:
        if b.timeleft is not None and b.timeleft <= 0:
            return None
    except Exception:
        pass
    return b


def current_stance(char):
    if _buff(char, "ashen_stance") is None:
        return None
    # The buff cache is a copy, so the chosen stance lives on the character.
    s = getattr(char.db, "ashen_stance", None)
    return s if s in STANCES else None


def is_hidden(char):
    return _buff(char, "ashen_stealth") is not None


def clear_hidden(char):
    h = _handler(char)
    if h is not None:
        try:
            h.remove("ashen_stealth")
        except Exception:
            pass


# ------------------------------------------------------------------ guild helpers
def _guilds_of(char):
    out = set()
    try:
        c = getattr(char.db, "char_class", None)
        if c:
            out.add(str(c))
    except Exception:
        pass
    try:
        for g in list(getattr(char.db, "main_guilds", None) or []):
            out.add(str(g))
    except Exception:
        pass
    return out


def in_ashen_tree(char):
    g = _guilds_of(char)
    return ASHEN in g or NIGHTBLADE in g


def knows(char, skill):
    try:
        from world import prestige
        if prestige.knows(char, skill):
            return True
    except Exception:
        pass
    # Shared root carries over to the dagger branch.
    if skill in ROOT_SKILLS and NIGHTBLADE in _guilds_of(char):
        try:
            from world import guild_menu
            gl = guild_menu.guild_level_of(char, NIGHTBLADE)
            parent = guild_menu.guild_level_of(char, ASHEN) if ASHEN in _guilds_of(char) else 0
            return max(gl, parent) >= ROOT_PLAN.get(skill, 1)
        except Exception:
            return False
    return False


def mastery(char, skill):
    try:
        from world import prestige
        return float(prestige.mastery(char, skill) or 0)
    except Exception:
        return 0.0


def _name(obj):
    try:
        return obj.tier_name()
    except Exception:
        return getattr(obj, "key", "it")


def _wields_dagger(char):
    try:
        from world.guild_weapons import is_family
        return any(is_family(o, "dagger") for o in char.contents if getattr(o.db, "wielded", False))
    except Exception:
        return False


def _unarmed(char):
    try:
        from world.guild_weapons import counts_as_unarmed
        return counts_as_unarmed(char)
    except Exception:
        return True


# ------------------------------------------------------------------ anatomy and bosses
def grapple_ok(target):
    """Grappling works only on humanoids with two arms and two legs."""
    if target is None:
        return False, "There is nothing here to grapple."
    db = getattr(target, "db", None)
    arms = getattr(db, "arms", None) if db is not None else None
    legs = getattr(db, "legs", None) if db is not None else None
    if arms is not None or legs is not None:
        try:
            if int(arms if arms is not None else 2) == 2 and int(legs if legs is not None else 2) == 2:
                return True, ""
        except Exception:
            pass
        return False, "%s has no proper arms and legs to grip." % _name(target).capitalize()
    try:
        from world import anatomy
        arch = anatomy.archetype_for(target)
    except Exception:
        arch = "humanoid"
    if arch != "humanoid":
        return False, "%s is not a humanoid with two arms and two legs. You cannot grapple it." % _name(target).capitalize()
    return True, ""


def boss_resist(target):
    """Chance a boss shrugs off a grapple or control move."""
    try:
        from world import combat_control
        tier = combat_control.control_tier(target)
    except Exception:
        tier = "normal"
    return {"raid_boss": 0.75, "eq_boss": 0.45}.get(tier, 0.0)


def _control_blocked(target):
    """Shared diminishing returns: respect the stun and hard control immunity windows."""
    for attr in ("stun_immune_rounds", "hard_cc_immune_rounds"):
        if int(getattr(target.ndb, attr, 0) or 0) > 0:
            return True
    return False


def _mark_control(target):
    try:
        from world import combat_control
        tier = combat_control.control_tier(target)
    except Exception:
        tier = "normal"
    window = {"raid_boss": 3, "eq_boss": 2}.get(tier, 1)
    target.ndb.hard_cc_immune_rounds = max(int(getattr(target.ndb, "hard_cc_immune_rounds", 0) or 0), window)


# ------------------------------------------------------------------ clinch state
def clinched_by(target, char):
    rec = getattr(target.ndb, "ashen_clinch", None)
    if not rec:
        return False
    if rec.get("by") != getattr(char, "id", None):
        return False
    return time.time() < float(rec.get("until", 0))


def is_down(target):
    return int(getattr(target.ndb, "ashen_down_rounds", 0) or 0) > 0


def is_unconscious(target):
    return int(getattr(target.ndb, "ashen_unconscious_rounds", 0) or 0) > 0


def _release_clinch(target):
    try:
        target.ndb.ashen_clinch = None
    except Exception:
        pass


# ------------------------------------------------------------------ damage helpers
def _hit(char, target, mult, verb="strike", skill=None):
    from world import combat
    combat.ensure_player_stats(char)
    low, high = combat.player_damage_range(char)
    dmg = random.randint(low, high) * mult
    stance = current_stance(char)
    if stance:
        dmg *= STANCES[stance]["damage"]
    crit_chance = 0.08 + (STANCES[stance]["crit"] if stance else 0.0)
    from world import ashen_martial
    _martial_mult, _martial_crit = ashen_martial.modifiers(char, target)
    dmg *= _martial_mult
    crit_chance += _martial_crit
    crit = random.random() < crit_chance
    from world import openings
    _opening = openings.take(char, target)
    _natural = crit
    _base = max(1, int(round(dmg)))
    if _opening:
        crit = True
    if crit:
        dmg *= 2
    dmg = max(1, int(round(dmg)))
    try:
        from world import guild_spike
        _cap = guild_spike.strike_cap(char, crit=crit or skill == "tiger shred")
        _normal_cap = guild_spike.strike_cap(char, crit=False)
        from world import high_combat
        _ratio = high_combat.ratio(char.db.level)
        if _ratio > 1.0:
            _cap = max(_cap, int(round(_cap * _ratio)), low if not crit else high * 2)
            _normal_cap = max(_normal_cap, int(round(_normal_cap * _ratio)), low)
        dmg = min(dmg, _cap)
        _base = min(_base, _normal_cap)
    except Exception:
        pass
    if _opening:
        dmg = openings.skill_damage(char, target, _base, dmg, _opening, natural=_natural)
    dmg = ashen_martial.crit_bonus(target, dmg, crit)
    if AF_is_monster(target):
        from world import combat_support
        dmg, _support_notes = combat_support.physical_bonus(char, target, dmg, crit)
    if is_unconscious(target):
        wake(target, "%s is struck and jolts awake!" % _name(target).capitalize())
    target.db.hp = int(target.db.hp or 0) - dmg
    s = combat.settings(char)
    line = combat._hit_line("You", _name(target), verb, random.choice(combat.BODY_PARTS), dmg,
                            int(target.db.max_hp or 1), s, crit, target=target, attacker=char, defender=target)
    if skill:
        try:
            from world import prestige
            prestige.practice(char, skill)
        except Exception:
            pass
    if _opening:
        line += "\nYou strike through the opening."
        _stun = openings.stun(char, target, _opening)
        if _stun:
            line += "\n" + _stun
    _notes = ashen_martial.after_skill_hit(char, target, crit)
    if _notes:
        if char.ndb.ashen_martial_strike:
            char.ndb.ashen_martial_lines = _notes
        else:
            line = "\n".join(_notes) + "\n" + line
    elif not char.ndb.ashen_martial_strike:
        pass
    if not char.ndb.ashen_martial_strike and _martial_mult > 1 and ashen_martial.helpless(target):
        line = "You exploit your helpless foe.\n" + line
    return dmg, line, crit


def _finish(char, target, lines, start=True):
    from world import combat
    for ln in lines:
        if ln:
            char.msg(ln)
    if int(target.db.hp or 0) <= 0:
        combat.monster_died(char, target)
        return
    if start and not combat.in_combat(char):
        combat.start_combat(char, target, announce=False)
        char.msg("You are now fighting %s." % _name(target))


def _pay(char, skill):
    from world import combat
    cost = int(EP_COSTS.get(skill, 4) or 0)
    if cost and not combat.spend_ep(char, cost):
        char.msg("You are too tired for %s." % skill)
        return False
    return True


def _room(char, text):
    if char.location:
        char.location.msg_contents(text, exclude=[char])


# ------------------------------------------------------------------ moves
def do_stance(char, which):
    which = (which or "").strip().lower().replace(" stance", "")
    if not which:
        cur = current_stance(char)
        lines = ["Stance: %s." % (cur or "none")]
        for s in ("tiger", "toad", "crane", "snake", "dragon"):
            mark = "known" if knows(char, STANCE_SKILL[s]) else "not learned"
            lines.append("  %s stance (%s)" % (s, mark))
        lines.append("Use: stance <animal>")
        return "\n".join(lines)
    if which in ("none", "drop", "clear"):
        h = _handler(char)
        if h is not None:
            try:
                h.remove("ashen_stance")
            except Exception:
                pass
        return "You leave your stance and stand plainly."
    if which not in STANCES:
        return "Stances: tiger, toad, crane, snake, dragon."
    if not knows(char, STANCE_SKILL[which]):
        return "You have not learned %s stance." % which
    if which != "dragon" and not _unarmed(char):
        return "Stances need empty hands."
    if not _pay(char, STANCE_SKILL[which]):
        return None
    h = _handler(char)
    if h is not None:
        try:
            h.remove("ashen_stance")
        except Exception:
            pass
        b = h.add(StanceBuff, duration=STANCE_SECONDS)
        try:
            b.cache["stance"] = which
        except Exception:
            pass
    char.db.ashen_stance = which
    char.ndb.ashen_unstable = 0
    return PROSE.pick("stance", t=which)


def do_clinch(char, target):
    if not knows(char, "clinch"):
        return ["You have not learned to clinch."]
    if not _unarmed(char):
        return ["A clinch needs empty hands."]
    ok, why = grapple_ok(target)
    if not ok:
        return [why]
    if not _pay(char, "clinch"):
        return []
    lines = [PROSE.pick("clinch", t=_name(target))]
    if random.random() < boss_resist(target):
        lines.append("%s tears free of your grip." % _name(target).capitalize())
        _finish(char, target, [])
        return lines
    target.ndb.ashen_clinch = {"by": char.id, "until": time.time() + CLINCH_SECONDS}
    lines.append("You have %s clinched. Try hip toss, body slam, armbar or choke." % _name(target))
    _room(char, "%s clinches %s." % (char.key, _name(target)))
    _finish(char, target, [])
    return lines


def _takedown(char, target, move, mult):
    if not knows(char, move):
        return ["You have not learned %s." % move]
    if not _unarmed(char):
        return ["A %s needs empty hands." % move]
    ok, why = grapple_ok(target)
    if not ok:
        return [why]
    if not clinched_by(target, char):
        return ["You must clinch %s first." % _name(target)]
    if not _pay(char, move):
        return []
    lines = [PROSE.pick(move, t=_name(target))]
    dmg, line, _ = _hit(char, target, mult, verb="slam", skill=move)
    lines.append(line)
    _release_clinch(target)
    if int(target.db.hp or 0) > 0:
        if random.random() < boss_resist(target) or _control_blocked(target):
            lines.append("%s keeps its feet." % _name(target).capitalize())
        else:
            target.ndb.ashen_down_rounds = DOWN_ROUNDS
            lines.append("%s is knocked down." % _name(target).capitalize())
    _room(char, "%s throws %s to the ground." % (char.key, _name(target)))
    _finish(char, target, [])
    return lines


def do_hip_toss(char, target):
    return _takedown(char, target, "hip toss", 1.3)


def do_body_slam(char, target):
    return _takedown(char, target, "body slam", 1.6)


def _submission_ready(char, target, move):
    if not knows(char, move):
        return "You have not learned %s." % move
    if not _unarmed(char):
        return "An %s needs empty hands." % move
    ok, why = grapple_ok(target)
    if not ok:
        return why
    if not (clinched_by(target, char) or is_down(target)):
        return "%s needs a clinch or knockdown." % move.capitalize()
    return None


def do_armbar(char, target):
    why = _submission_ready(char, target, "armbar")
    if why:
        return [why]
    if not _pay(char, "armbar"):
        return []
    lines = [PROSE.pick("armbar", t=_name(target))]
    dmg, line, _ = _hit(char, target, 0.8, verb="wrench", skill="armbar")
    lines.append(line)
    if int(target.db.hp or 0) > 0:
        if random.random() < boss_resist(target):
            lines.append("%s wrenches its arm free." % _name(target).capitalize())
        else:
            target.ndb.ashen_broken_arm_until = time.time() + BROKEN_ARM_SECONDS
            dropped = _drop_weapon(target)
            if dropped:
                lines.append("%s drops %s." % (_name(target).capitalize(), dropped))
            else:
                lines.append("%s's arm breaks. Its blows are halved." % _name(target).capitalize())
    _finish(char, target, [])
    return lines


def _drop_weapon(target):
    try:
        held = [o for o in target.contents if getattr(o.db, "wielded", False)]
        if held and random.random() < 0.5:
            w = held[0]
            w.db.wielded = False
            w.location = target.location
            return w.key
    except Exception:
        pass
    return None


def do_choke(char, target):
    why = _submission_ready(char, target, "choke")
    if why:
        return [why]
    if not _pay(char, "choke"):
        return []
    lines = [PROSE.pick("choke", t=_name(target))]
    dmg, line, _ = _hit(char, target, 0.4, verb="choke", skill="choke")
    lines.append(line)
    _release_clinch(target)
    if int(target.db.hp or 0) > 0:
        if random.random() < boss_resist(target) or _control_blocked(target):
            lines.append("%s tears free, gasping but awake." % _name(target).capitalize())
        else:
            rounds = random.randint(2, 3)
            target.ndb.ashen_unconscious_rounds = rounds
            target.ndb.ashen_down_rounds = 0
            _mark_control(target)
            lines.append("%s falls unconscious." % _name(target).capitalize())
    _room(char, "%s chokes %s unconscious." % (char.key, _name(target)))
    _finish(char, target, [])
    return lines


def wake(target, line=None):
    target.ndb.ashen_unconscious_rounds = 0
    if line and target.location:
        target.location.msg_contents(line)


def do_counter(char, target):
    if not knows(char, "counter"):
        return ["You have not learned to counter."]
    if not _pay(char, "counter"):
        return []
    stance = current_stance(char)
    mult = 1.5 + (0.4 if stance in ("crane", "dragon") else 0.0)
    lines = [PROSE.pick("counter", t=_name(target))]
    _, line, _ = _hit(char, target, mult, verb="counter", skill="counter")
    lines.append(line)
    _finish(char, target, [])
    return lines


def do_interrupt(char, target):
    if not knows(char, "interrupt"):
        return ["You have not learned to interrupt."]
    if not _pay(char, "interrupt"):
        return []
    stance = current_stance(char)
    lines = [PROSE.pick("interrupt", t=_name(target))]
    _, line, _ = _hit(char, target, 1.1 + (0.3 if stance == "dragon" else 0.0), verb="strike", skill="interrupt")
    lines.append(line)
    if int(target.db.hp or 0) > 0:
        chance = 0.55 + (STANCES[stance]["interrupt"] if stance else 0.0) + 0.2 * mastery(char, "interrupt") / 100.0
        chance *= 1.0 - boss_resist(target)
        if random.random() < chance and not _control_blocked(target):
            try:
                from world import combat_control
                res = combat_control.apply_stun(target, rounds=1, attacker=char)
                if res.get("applied"):
                    lines.append("%s loses its next action." % _name(target).capitalize())
            except Exception:
                pass
    _finish(char, target, [])
    return lines


def do_stealth(char):
    if not knows(char, "stealth"):
        return "You have not learned stealth."
    from world import combat
    if combat.in_combat(char):
        return "You cannot hide in the middle of a fight."
    try:
        from world.evennia_systems import cooldowns_of
        cd = cooldowns_of(char)
        left = cd.time_left("ashen_stealth")
        if left and left > 0:
            return "You must wait %d s before hiding again." % int(left)
    except Exception:
        cd = None
    if not _pay(char, "stealth"):
        return None
    h = _handler(char)
    if h is not None:
        h.add(StealthBuff, duration=STEALTH_SECONDS)
    if cd is not None:
        try:
            cd.add("ashen_stealth", 30)
        except Exception:
            pass
    return PROSE.pick("stealth")


def _bleed_tick_apply(char, target):
    stacks = int(getattr(target.ndb, "ashen_stab_count", 0) or 0) + 1
    target.ndb.ashen_stab_count = stacks
    if stacks >= 2 and knows(char, "bleed"):
        target.ndb.ashen_bleed_rounds = BLEED_ROUNDS
        target.ndb.ashen_bleed_by = char.id
        return "%s bleeds from the repeated stabs." % _name(target).capitalize()
    return None


def do_stab(char, target):
    if not knows(char, "stab"):
        return ["You have not learned to stab."]
    if not _wields_dagger(char):
        return ["A stab needs a dagger in hand."]
    if not _pay(char, "stab"):
        return []
    hidden = is_hidden(char)
    mult = 1.2 * (1.8 if hidden else 1.0)
    lines = []
    if hidden:
        clear_hidden(char)
        lines.append("You strike from hiding.")
    lines.append(PROSE.pick("stab", t=_name(target)))
    _, line, _ = _hit(char, target, mult, verb="stab", skill="stab")
    lines.append(line)
    if int(target.db.hp or 0) > 0:
        b = _bleed_tick_apply(char, target)
        if b:
            lines.append(b)
        try:
            from world import ashen_nightblade_skills as AN
            lines.extend(AN._maybe_proc_poison(char, target))
            extra_stabs = 0
            if AN._knows(char, "double stab") and random.random() < 0.40 + 0.30 * AN._m(char, "double stab") / 100.0:
                extra_stabs += 1
            if AN._knows(char, "triple stab") and random.random() < 0.30 + 0.25 * AN._m(char, "triple stab") / 100.0:
                extra_stabs += 1
            if AN._knows(char, "psychotic stabbing") and random.random() < 0.25 + 0.25 * AN._m(char, "psychotic stabbing") / 100.0:
                extra_stabs += 2
            for _ in range(extra_stabs):
                if int(target.db.hp or 0) <= 0:
                    break
                _, eline, _ = _hit(char, target, 0.75, verb="extra stab", skill="stab")
                lines.append(eline)
        except Exception:
            pass
    _finish(char, target, [])
    return lines


def do_punch(char, target):
    if not knows(char, "punch"):
        return ["You have not learned to punch."]
    if not _unarmed(char):
        return ["A punch needs empty hands."]
    if not _pay(char, "punch"):
        return []
    _, line, _ = _hit(char, target, 1.25, verb="punch", skill="punch")
    _finish(char, target, [line])
    return []


# ------------------------------------------------------------------ round hooks
def on_mob_turn(mob):
    """Called before a monster acts. Returns lines if the monster loses its turn."""
    lines = []
    # bleed
    br = int(getattr(mob.ndb, "ashen_bleed_rounds", 0) or 0)
    if br > 0 and int(getattr(mob.db, "hp", 0) or 0) > 0:
        tick = max(1, int(round(int(mob.db.max_hp or 10) * 0.03)))
        mob.db.hp = int(mob.db.hp or 0) - tick
        mob.ndb.ashen_bleed_rounds = br - 1
        lines.append("%s bleeds (%d)." % (_name(mob).capitalize(), tick))
    ur = int(getattr(mob.ndb, "ashen_unconscious_rounds", 0) or 0)
    if ur > 0:
        mob.ndb.ashen_unconscious_rounds = ur - 1
        if ur - 1 == 0:
            lines.append("%s wakes up, groggy." % _name(mob).capitalize())
        else:
            lines.append("%s lies unconscious." % _name(mob).capitalize())
        return {"blocked": True, "lines": lines}
    dr = int(getattr(mob.ndb, "ashen_down_rounds", 0) or 0)
    if dr > 0:
        mob.ndb.ashen_down_rounds = dr - 1
        if dr - 1 == 0:
            lines.append("%s climbs back to its feet." % _name(mob).capitalize())
        else:
            lines.append("%s is down and cannot strike." % _name(mob).capitalize())
        return {"blocked": True, "lines": lines}
    return {"blocked": False, "lines": lines}


def broken_arm_mult(mob):
    try:
        until = float(getattr(mob.ndb, "ashen_broken_arm_until", 0) or 0)
    except Exception:
        return 1.0
    return 0.5 if time.time() < until else 1.0


def _register_martial():
    from world import ashen_martial
    for key, (desc, power, ep, chi, windup, level) in ashen_martial.SKILLS.items():
        passive = key in ashen_martial.PASSIVES
        NEW_SKILLS.setdefault(key, (desc, "passive" if passive else "special", power, ep, "fist"))
        FIST_PLAN.setdefault(key, level)
        EP_COSTS.setdefault(key, ep)


# ------------------------------------------------------------------ combat hooks
_INSTALLED = False


def install_hooks():
    global _INSTALLED
    if _INSTALLED:
        return
    from world import combat, combat_control, prestige

    orig_consume = combat_control.consume_control_turn

    def consume_control_turn(mob, attacker=None):
        res = orig_consume(mob, attacker=attacker)
        try:
            from world import ashen_martial
            extra = on_mob_turn(mob)
            _knocked = bool(mob.ndb.ashen_knockback)
            martial_lines = ashen_martial.mob_turn(mob, blocked=bool(res.get("blocked") or extra["blocked"]))
            if _knocked and int(mob.db.hp or 0) > 0:
                extra["blocked"] = True
            martial_lines.extend(ashen_martial.poison_death(mob))
            extra["lines"] = list(extra["lines"]) + martial_lines
            if martial_lines and int(mob.db.hp or 0) <= 0:
                extra["blocked"] = True
            if extra["lines"]:
                res = dict(res)
                res["lines"] = list(res.get("lines") or []) + extra["lines"]
            if extra["blocked"] and not res.get("blocked"):
                res = dict(res)
                res["blocked"] = True
                res["kind"] = res.get("kind") or "grapple"
        except Exception:
            pass
        return res

    combat_control.consume_control_turn = consume_control_turn

    orig_wound = combat.wound_damage

    def wound_damage(attacker, dmg):
        dmg = orig_wound(attacker, dmg)
        try:
            m = broken_arm_mult(attacker)
            from world import ashen_martial
            m *= ashen_martial.limb_mult(attacker)
            if m < 1.0 and dmg > 0:
                dmg = max(1, int(round(dmg * m)))
        except Exception:
            pass
        return dmg

    combat.wound_damage = wound_damage

    orig_dodge = prestige.dodge_bonus

    def dodge_bonus(char):
        val = orig_dodge(char)
        try:
            st = current_stance(char)
            if st:
                val = max(0.0, val + STANCES[st]["dodge"])
            val += 0.04 * mastery(char, "martial arts") / 100.0 if knows(char, "martial arts") else 0.0
        except Exception:
            pass
        return val

    prestige.dodge_bonus = dodge_bonus

    orig_melee = prestige.melee_damage_mult

    def melee_damage_mult(char):
        val = orig_melee(char)
        try:
            st = current_stance(char)
            if st:
                val *= STANCES[st]["damage"]
        except Exception:
            pass
        return val

    prestige.melee_damage_mult = melee_damage_mult

    orig_armor = combat.armor_reduction

    def armor_reduction(char):
        val = orig_armor(char)
        try:
            st = current_stance(char)
            if st:
                taken = STANCES[st]["taken"]
                val = 1.0 - (1.0 - val) * taken
                val = max(0.0, min(0.85, val))
        except Exception:
            pass
        return val

    combat.armor_reduction = armor_reduction

    try:
        from world import ashen_nightblade_skills as _AN
        _AN.install_hooks()
    except Exception:
        pass
    _INSTALLED = True


# ------------------------------------------------------------------ registration
def _spec(key):
    desc, style, power, cost, branch = NEW_SKILLS[key]
    d = {"kind": "skill", "origin": "main", "style": "passive" if style in ("special", "stance") else style,
         "desc": desc, "aliases": [], "max_pct": 100, "cost": cost}
    return d


def register_into(guilds_mod):
    _register_martial()
    from world import ashen_martial, caster_procs, combat_support, gear_blessings, party_xp
    for _mod in (ashen_martial, caster_procs, gear_blessings, party_xp):
        _mod.register_adaptive()
    from world import ettin
    ettin.register_adaptive()
    from world import high_combat, quiet_realm
    high_combat.register_adaptive()
    quiet_realm.register_adaptive()
    from world import lava_golem
    lava_golem.register_into(guilds_mod)
    combat_support.register_into(guilds_mod)
    combat_support.install_buff_hooks()
    for key in NEW_SKILLS:
        spec = _spec(key)
        guilds_mod.ABILITIES.setdefault(key, spec)
        guilds_mod.ALL_ABILITIES.setdefault(key, spec)
        if key not in guilds_mod.ABILITY_ORDER:
            guilds_mod.ABILITY_ORDER.append(key)
        if key not in guilds_mod.ALL_ABILITY_ORDER:
            guilds_mod.ALL_ABILITY_ORDER.append(key)
    for al, key in ALIASES.items():
        guilds_mod.ABILITY_ALIASES.setdefault(al, key)
    ashen = guilds_mod.GUILDS.get(ASHEN)
    if ashen is not None:
        skills = ashen.setdefault("skills", [])
        for key in list(ROOT_PLAN) + list(FIST_PLAN):
            if key not in skills:
                skills.append(key)
    nb = guilds_mod.GUILDS.get(NIGHTBLADE)
    if nb is not None:
        skills = nb.setdefault("skills", [])
        for key in DAGGER_PLAN:
            if key not in skills:
                skills.append(key)
    try:
        from world import guild_kit_expansion as gke
        plan = gke.GUILD_LEVEL_PLANS.get(ASHEN)
        if plan is not None:
            for k, v in list(ROOT_PLAN.items()) + list(FIST_PLAN.items()):
                plan[k] = min(int(plan.get(k, v)), v)
        plan = gke.GUILD_LEVEL_PLANS.get(NIGHTBLADE)
        if plan is not None:
            for k, v in DAGGER_PLAN.items():
                plan[k] = min(int(plan.get(k, v)), v)
    except Exception:
        pass
    try:
        from world import ashen_nightblade_skills as _AN
        _AN.register_into(guilds_mod)
    except Exception:
        pass
    try:
        install_hooks()
    except Exception:
        pass


def unlock_table(guild):
    """Ordered [(skill, level)] for display and tests."""
    from world import guild_menu
    return guild_menu.guild_abilities(guild)


def AF_is_monster(obj):
    return bool(obj is not None and getattr(obj.db, "is_monster", False))
