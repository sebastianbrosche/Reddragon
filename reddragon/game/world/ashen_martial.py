"""Ashen Fist wind ups, animal spirits, limb breaks, bleeding and knockdowns.

All of these are additions. Existing Ashen Fist skills, stances and unlock
levels keep their previous effects. Strikes use ashen_fist._hit, which keeps
the normal Openings rules.
"""

import importlib
import random
import time

from world import ashen_fist as AF

MAX_CHI = 5
START_CHI = 2
LIMB_SECONDS = 15
BLEED_ROUNDS = 3
MAX_BLEED = 4

# name: (description, power, ep, chi, wind up rounds, guild level)
SKILLS = {
    "cinder sweep": ("Sweep a foe down without a clinch and break its prepared blow.", 1.0, 5, 0, 0, 6),
    "cinder rake": ("Rake a foe open. Its wounds bleed for 3 rounds.", 1.1, 3, 0, 0, 6),
    "bell palm": ("Ring a foe's head to stun it and break its prepared blow.", 1.05, 5, 1, 0, 7),
    "ashen hide": ("Passive: take 10% less damage from monster blows.", 0, 0, 0, 0, 8),
    "still heart": ("Passive: ignore more pain, especially below half health.", 0, 0, 0, 0, 9),
    "crane return": ("Passive: sometimes strike back after dodging.", 0, 0, 0, 0, 11),
    "furnace roar": ("Gather for 2 rounds, then kick a foe back and break its attack.", 1.65, 8, 2, 2, 14),
    "spitting viper": ("Scratch a foe with a slow poison for 3 rounds.", 1.05, 5, 1, 0, 16),
    "dragon scales": ("Passive: take 20% less damage from monster blows.", 0, 0, 0, 0, 17),
    "kiln fists": ("Choose kiln, frost, storm or neutral fists.", 0, 0, 0, 0, 18),
    "wyrm surge": ("Call on a wyrm for 6 rounds of strength and agility.", 0, 5, 1, 0, 19),
    "joint crack": ("Break a foe's knee or arm for 5 rounds.", 1.15, 6, 1, 0, 8),
    "ember pounce": ("Crouch for 1 round, then spring on a foe and open bleeding wounds.", 1.35, 6, 1, 1, 11),
    "tiger shred": ("Shred a foe with both sets of tiger claws. The Ashen Fist's strongest sustained attack; often fires by itself at high skill.", 1.75, 2, 0, 0, 10),
    "tiger spirit": ("Call a tiger spirit for a short burst of strength and extra hits.", 0, 5, 1, 0, 10),
    "hungry tiger": ("Your tiger spirit grows stronger and leaves bleeding wounds.", 0, 0, 0, 0, 13),
    "soot dragon": ("Dragon style: occasional double strikes and extra chi from criticals.", 0, 0, 0, 0, 15),
    "furnace dragon": ("Advanced dragon style: more double strikes and chi from criticals.", 0, 0, 0, 0, 17),
    "last embers": ("Gather for 2 rounds, then unleash a finisher on a helpless or wounded foe.", 2.1, 10, 3, 2, 20),
}
PASSIVES = {"hungry tiger", "soot dragon", "furnace dragon", "ashen hide", "still heart", "crane return", "dragon scales"}
NO_BLOOD = {"skeletal", "spectral", "construct"}

TIGER = {
    1: {"damage": 1.12, "crit": 0.05, "extra": 0.25, "rounds": 6},
    2: {"damage": 1.18, "crit": 0.10, "extra": 0.40, "rounds": 8},
}
DRAGON = {
    1: {"damage": 1.05, "crit": 0.03, "double": 0.20},
    2: {"damage": 1.10, "crit": 0.06, "double": 0.35},
}

_usage = {}
_adaptive = {"value": 1.0}


def name(obj):
    from world import combat_prose
    try:
        n = str(combat_prose.short_combat_name(obj) or "foe")
    except Exception:
        n = "foe"
    n = n.replace("-", " ").replace("|", "").strip()
    return (n[:1].upper() + n[1:])[:12] if n else "Foe"


def _int(v):
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def _alive(obj):
    return obj is not None and getattr(obj, "pk", None) is not None and _int(obj.db.hp) > 0


def chi(char):
    v = char.ndb.ashen_chi
    if v is None:
        v = START_CHI
        char.ndb.ashen_chi = v
    return int(v)


def gain_chi(char, n):
    before = chi(char)
    after = min(MAX_CHI, before + n)
    char.ndb.ashen_chi = after
    return after - before


def _ashen(char):
    return getattr(getattr(char, "db", None), "char_class", None) == AF.ASHEN


def tiger_tier(char):
    if not AF.knows(char, "tiger spirit"):
        return 0
    return 2 if AF.knows(char, "hungry tiger") else 1


def dragon_tier(char):
    if not _ashen(char):
        return 0
    # High character levels expose later guild skills, as prestige.class_skills does.
    from world import prestige
    gl = max(1, _int(char.db.guild_level) or 1)
    adv = max(1, _int(char.db.level) or 1)
    eff = max(gl, adv)
    if eff >= 17 and prestige.knows(char, "furnace dragon"):
        return 2
    if eff >= 15 and prestige.knows(char, "soot dragon"):
        return 1
    return 0


def helpless(target):
    nd = target.ndb
    return bool(
        AF.is_down(target) or AF.is_unconscious(target)
        or _int(nd.stunned_rounds) > 0 or _int(nd.paralyzed_rounds) > 0
    )


def expire_buff(char, force=False):
    b = char.ndb.ashen_tiger
    if not b:
        return []
    if force or int(b.get("rounds", 0)) <= 0 or time.time() >= float(b.get("until", 0)):
        char.ndb.ashen_tiger = None
        from world import combat_support
        out = ["The tiger spirit wanders off."]
        remaining = set()
        for v in combat_support.active(char).values():
            remaining.update(v.get("stats") or [])
        out.extend(combat_support.stat_lines([s for s in ("str", "dex", "crit") if s not in remaining], False))
        return out
    return []


def buff(char):
    b = getattr(char.ndb, "ashen_tiger", None)
    if not b:
        return None
    if time.time() >= float(b.get("until", 0)):
        # The delayed callback or the next round prints the fade line.
        return None
    return b


def _schedule_expiry(char, token):
    try:
        from evennia.utils import delay

        def check():
            if getattr(char, "pk", None) is None:
                return
            b = char.ndb.ashen_tiger
            if b and b.get("token") == token:
                for line in expire_buff(char, force=True):
                    char.msg(line)

        b = char.ndb.ashen_tiger
        delay(max(1, float(b["until"]) - time.time()) + 0.2, check)
    except Exception:
        pass


def standing(char):
    return AF.current_stance(char) if not _int(char.ndb.ashen_unstable) else None


def modifiers(char, target):
    """Additional multipliers and critical chance for an Ashen Fist strike."""
    mult, crit = 1.0, 0.0
    b = buff(char)
    if b:
        t = TIGER[b["tier"]]
        mult *= t["damage"]
        crit += t["crit"]
    dt = dragon_tier(char)
    if dt and AF._unarmed(char):
        mult *= DRAGON[dt]["damage"]
        crit += DRAGON[dt]["crit"]
    if AF.current_stance(char) and standing(char) and char.ndb.ashen_martial_strike:
        mult *= 1.10
        crit += 0.05
    if helpless(target):
        mult *= HELPLESS_MULT
        crit += HELPLESS_CRIT
    if _ashen(char):
        from world import combat_support
        if char.db.holm_support and combat_support.active(char, "wyrm"):
            mult *= 1.12
            crit += 0.08
        if char.db.holm_support and combat_support.active(char, "song_lantern"):
            crit += 0.10
    return mult, crit


def _anatomy(target):
    try:
        from world import anatomy
        return anatomy.archetype_for(target)
    except Exception:
        return "humanoid"


def has_limbs(target):
    try:
        from world import anatomy
        return bool(anatomy.ANATOMY_PROFILES.get(_anatomy(target), {}).get("has_limbs", True))
    except Exception:
        return True


def limb(target, which):
    return time.time() < float(getattr(target.ndb, "ashen_limb_" + which, 0) or 0)


def limb_mult(mob):
    m = 1.0
    if limb(mob, "knee"):
        m *= 0.85
    if limb(mob, "arm"):
        m *= 0.70
    if time.time() < float(getattr(mob.ndb, "ashen_frost_until", 0) or 0):
        m *= 0.85
    return m


def add_bleed(char, target, base, stacks=1):
    from world import combat_prose
    if _anatomy(target) in NO_BLOOD or combat_prose.is_stompable_roach(target):
        return "%s has nothing to bleed." % name(target)
    b = dict(target.ndb.ashen_rake_bleed or {})
    b["stacks"] = min(MAX_BLEED, int(b.get("stacks", 0)) + stacks)
    b["rounds"] = BLEED_ROUNDS
    b["tick"] = max(int(b.get("tick", 0)), max(1, int(round(base * 0.25))))
    b["by"] = char.id
    target.ndb.ashen_rake_bleed = b
    target.ndb.ashen_martial_by = char.id
    return None


def bleeding(target):
    b = target.ndb.ashen_rake_bleed
    return bool(b and int(b.get("rounds", 0)) > 0)


def _interrupt(target):
    if target.ndb.ashen_mob_windup:
        target.ndb.ashen_mob_windup = None
        return "You interrupt its heavy blow."
    return None


def _adaptation(target, skill):
    rec = dict(target.ndb.ashen_martial_repeat or {})
    count = int(rec.get("count", 0)) + 1 if rec.get("skill") == skill else 1
    target.ndb.ashen_martial_repeat = {"skill": skill, "count": count}
    _usage[skill] = _usage.get(skill, 0) + 1
    return min(0.30, max(0, count - 2) * 0.10) * float(_adaptive["value"])


def shred_chance(char):
    if not _ashen(char) or not AF.knows(char, "tiger shred"):
        return 0.0
    pct = max(0.0, float(AF.mastery(char, "tiger shred")))
    return min(0.75, 0.10 + 0.50 * pct / 100.0)


def learned_shred(target, is_shred):
    # Monsters learn repeated rotations; varied attacks make them forget.
    learned = max(0.0, float(target.ndb.ashen_shred_learned or 0.0))
    if not is_shred:
        target.ndb.ashen_shred_learned = max(0.0, learned - 1.0)
        return False
    target.ndb.ashen_shred_learned = min(8.0, learned + 1.0)
    chance = min(0.35, max(0.0, learned - 2.0) * 0.07) * float(_adaptive["value"])
    return chance > 0 and random.random() < chance


def tiger_shred_proc(char, target, dmg):
    if dmg <= 0 or char.ndb.ashen_shred_round or not _alive(target):
        return []
    chance = shred_chance(char)
    if chance <= 0 or random.random() >= chance:
        return []
    from world import combat
    if not combat.is_monster(target) or _protected(char, target):
        return []
    char.ndb.ashen_shred_round = True
    _usage["tiger shred proc"] = _usage.get("tiger shred proc", 0) + 1
    _practice(char, "tiger shred")
    if learned_shred(target, True):
        return ["Foe sidesteps your tiger claws."]
    pct = max(0.0, float(AF.mastery(char, "tiger shred")))
    low, high = combat.player_damage_range(char)
    power = 1.35 + 0.40 * min(pct, 150.0) / 100.0
    raw = random.randint(int(low), int(high)) * power
    if helpless(target):
        raw *= HELPLESS_MULT
    b = buff(char)
    if b:
        raw *= TIGER[b["tier"]]["damage"]
    hit = _extra_damage(char, target, raw, finisher=True)
    return ["|YYour tiger claws tear in a flurry.|n", "Tiger shred: %d." % hit]


def _protected(char, target):
    try:
        from world import interlude_events
        if interlude_events.is_no_kill_active():
            return "No fighting during the interlude."
    except Exception:
        pass
    try:
        from world import pet_bounty
        if pet_bounty.is_collared_pet(target):
            return "You leave the collared animal alone."
    except Exception:
        pass
    if getattr(target, "db", None) is not None and target.db.peaceful:
        return "You cannot attack that."
    return None


def status(char):
    lines = ["Chi: %d of %d." % (chi(char), MAX_CHI)]
    st = AF.current_stance(char)
    if _int(char.ndb.ashen_unstable):
        lines.append("Stance: lost for now.")
    else:
        lines.append("Stance: %s." % (st or "none"))
    b = buff(char)
    if b:
        lines.append("Tiger spirit: tier %d, %d rounds." % (b["tier"], b["rounds"]))
    d = dragon_tier(char)
    lines.append("Dragon style: %s." % (("tier %d" % d) if d else "not learned"))
    w = char.ndb.ashen_windup
    if w:
        lines.append("Preparing %s: %d rounds." % (w["skill"], w["rounds"]))
    return lines


def regain(char):
    from world import combat
    if not _int(char.ndb.ashen_unstable):
        return ["You already have your footing."]
    if not combat.spend_ep(char, 3):
        return []
    char.ndb.ashen_unstable = 0
    return ["You plant your feet. Better now."]


def _skill(skill):
    if skill == "flying kick":
        return ("Leap and kick a foe backwards.", 1.40, 4, 0, 0, 3)
    return SKILLS[skill]


def use(char, skill, target=None, part=None):
    from world import combat
    if skill == "flying kick":
        pass
    elif skill not in SKILLS or skill in PASSIVES:
        return ["That is not an active move."]
    if not AF.knows(char, skill):
        return ["You have not learned %s." % skill]
    if not AF._unarmed(char):
        return ["You need empty hands for that."]
    if _int(char.db.hp) <= 0:
        return ["You are in no shape to fight."]
    desc, power, ep, cost, windup, level = _skill(skill)
    if chi(char) < cost:
        return ["You need %d chi for that." % cost]
    if skill in ("kiln fists", "wyrm surge"):
        return self_move(char, skill, part)

    if skill == "tiger spirit":
        if buff(char):
            return ["Your tiger spirit is still here."]
        if not AF._pay(char, skill):
            return []
        char.ndb.ashen_chi = chi(char) - cost
        char.ndb.ashen_martial_active = True
        tier = tiger_tier(char) or 1
        rounds = TIGER[tier]["rounds"]
        token = time.time()
        char.ndb.ashen_tiger = {
            "tier": tier, "rounds": rounds,
            "until": time.time() + rounds * float(combat.ROUND_SECONDS),
            "token": token,
        }
        _schedule_expiry(char, token)
        _practice(char, skill)
        from world import combat_support
        gains = combat_support.stat_lines(("str", "dex", "crit"), True)
        if tier == 2:
            return ["A very large tiger spirit arrives.", "It has skipped breakfast."] + gains
        return ["A smoky tiger spirit joins you."] + gains

    if target is None:
        return ["No target for that move."]
    if target.location != char.location or not _alive(target):
        return ["That foe is not here."]
    blocked = _protected(char, target)
    if blocked:
        return [blocked]
    if skill == "joint crack":
        if not has_limbs(target):
            return ["%s has no joints to break." % name(target)]
    if skill == "last embers":
        low = _int(target.db.hp) <= max(1, int(_int(target.db.max_hp) * 0.35))
        chain = dict(char.ndb.ashen_crit_chain or {})
        chained = chain.get("target") == target.id and int(chain.get("count", 0)) >= 2 and time.time() - float(chain.get("at", 0)) <= 18
        if not (helpless(target) or low or chained):
            return ["Foe must be helpless or wounded."]
    if _int(char.db.ep) < ep:
        return ["You are too tired for that."]
    if windup and char.ndb.ashen_windup:
        return ["You are already preparing a move."]
    if not combat.in_combat(char):
        combat.start_combat(char, target, announce=False)
        if not combat.in_combat(char):
            return ["You cannot start that fight now."]
    if not AF._pay(char, skill):
        return []
    char.ndb.ashen_chi = chi(char) - cost
    char.ndb.ashen_martial_active = True
    target.ndb.ashen_martial_by = char.id
    if windup:
        char.ndb.ashen_windup = {
            "skill": skill, "target": target, "rounds": windup,
            "chi": cost, "ep": ep, "room": char.location,
        }
        if skill == "ember pounce":
            return ["You crouch. Your knees complain."]
        if skill == "furnace roar":
            return ["You draw a deep breath. Very deep."]
        return ["You gather the last of the heat.", "Your fists smell like a kiln."]
    return _resolve(char, skill, target, part)


def _practice(char, skill):
    try:
        from world import prestige
        prestige.practice(char, skill)
    except Exception:
        pass


def _cancel(char, refund=True):
    w = char.ndb.ashen_windup
    char.ndb.ashen_windup = None
    if w and refund:
        gain_chi(char, int(w.get("chi", 0)))
        mx = _int(char.db.max_ep)
        char.db.ep = min(mx, _int(char.db.ep) + int(w.get("ep", 0))) if mx else _int(char.db.ep)
    return w


def _resolve(char, skill, target, part=None):
    from world import combat, combat_control
    desc, power, ep, cost, windup, level = _skill(skill)
    was_helpless = helpless(target)
    adapted = _adaptation(target, skill)
    if skill == "tiger shred":
        pct = max(0.0, float(AF.mastery(char, skill)))
        power = 1.35 + 0.40 * min(pct, 150.0) / 100.0
        if learned_shred(target, True):
            AF._finish(char, target, ["Foe sidesteps your tiger claws."], start=True)
            return []
    else:
        learned_shred(target, False)
    if skill == "last embers" and _int(target.db.hp) <= max(1, int(_int(target.db.max_hp) * 0.35)):
        power *= 1.2
    chain = dict(char.ndb.ashen_crit_chain or {})
    if skill == "last embers" and chain.get("target") == target.id and int(chain.get("count", 0)) > 0:
        power *= 1.0 + 0.15 * int(chain.get("count", 0))
        char.ndb.ashen_crit_chain = None
    from world import gear_blessings
    if gear_blessings.broom(target):
        from world import high_combat
        avoided = (str(target.ndb.holm_last_avoid) if high_combat.uses_defence(target)
                   else "%s rises on a broom. You miss." % name(target))
        from world import combat_output
        avoided = combat_output.Line(
            avoided, kind="avoid", pair=(combat_output._id(char), combat_output._id(target)),
            attacker="You", defender=name(target), own_defender=name(target))
        AF._finish(char, target, [avoided], start=True)
        return []
    char.ndb.ashen_martial_strike = True
    char.ndb.ashen_martial_lines = []
    try:
        dmg, line, crit = AF._hit(char, target, power, verb="strike", skill=skill)
        before = list(char.ndb.ashen_martial_lines or [])
    finally:
        char.ndb.ashen_martial_strike = False
        char.ndb.ashen_martial_lines = None
    flavour = {
        "cinder sweep": "You sweep low across the floor.",
        "bell palm": "You slap a palm like a temple bell.",
        "furnace roar": "You launch a roaring furnace kick.",
        "spitting viper": "You flick venom from your nails.",
        "flying kick": "You leap into a flying kick.",
        "cinder rake": "You rake with smoking fingers.",
        "tiger shred": "Your tiger claws tear in a flurry.",
        "joint crack": "You aim for an awkward joint.",
        "ember pounce": "You spring. The landing is ours.",
        "last embers": "You throw a punch through the ash.",
    }[skill]
    lines = [flavour] + before
    if was_helpless:
        lines.append("You exploit your helpless foe.")
    lines.append(line)
    t = name(target)
    if _alive(target):
        resistance = AF.boss_resist(target)
        if skill == "cinder sweep":
            chance = 0.65 + 0.15 * AF.mastery(char, skill) / 100.0
            if limb(target, "knee"):
                chance += 0.20
            if crit:
                chance += 0.15
            if standing(char):
                chance += 0.05
            if not has_limbs(target):
                chance -= 0.35
            chance = max(0.05, min(0.95, chance - adapted)) * (1.0 - resistance)
            controlled = helpless(target) or AF._control_blocked(target)
            if not controlled and random.random() < chance:
                target.ndb.ashen_down_rounds = AF.DOWN_ROUNDS
                AF._mark_control(target)
                lines.append("%s meets the floor." % t)
                stop = _interrupt(target)
                if stop:
                    lines.append(stop)
            else:
                lines.append("%s keeps its balance." % t)
        elif skill == "bell palm":
            from world import gear_blessings
            if _control_immunity(target):
                lines.append("%s shrugs off the stun." % t)
            else:
                chance = max(0.05, (0.65 + (0.15 if crit else 0.0)) * (1.0 - resistance) - adapted)
                if target.db.stun_resistance is None:
                    chance *= 1.0 - gear_blessings.stun_resistance(target)
                res = {"applied": False}
                if not was_helpless and random.random() < chance:
                    res = combat_control.apply_stun(target, rounds=2, is_crit=crit, attacker=char)
                if res.get("applied"):
                    lines.append("%s is stunned and stands still." % t)
                    stop = _interrupt(target)
                    if stop:
                        lines.append(stop)
                else:
                    lines.append("%s shrugs off the stun." % t)
        elif skill in ("furnace roar", "flying kick"):
            if random.random() >= resistance:
                target.ndb.ashen_knockback = True
                lines.append("You kick %s backwards." % t.lower())
                stop = _interrupt(target)
                if stop:
                    lines.append(stop)
            else:
                lines.append("%s holds its ground." % t)
        elif skill == "spitting viper":
            if _anatomy(target) in NO_BLOOD:
                lines.append("%s has nothing to poison." % t)
            else:
                target.ndb.an_poison_dot_rounds = 3
                target.ndb.an_poison_dot_dmg = max(2, int(round(dmg * (0.15 if crit else 0.30))))
                target.ndb.ashen_martial_by = char.id
                lines.append("|g%s is poisoned by your claws.|n" % t)
        elif skill == "tiger shred":
            if (crit or buff(char)) and _anatomy(target) not in NO_BLOOD:
                note = add_bleed(char, target, dmg // (2 if crit else 1), 1)
                lines.append(note or ("|r%s starts bleeding.|n" % t))
        elif skill in ("cinder rake", "ember pounce"):
            stacks = 2 if skill == "ember pounce" else (2 if crit else 1)
            note = add_bleed(char, target, dmg // (2 if crit else 1), stacks)
            lines.append(note or ("|r%s starts bleeding.|n" % t))
        elif skill == "joint crack":
            which = part if part in ("knee", "arm") else ("arm" if limb(target, "knee") else "knee")
            chance = min(0.95, 0.75 + (0.25 if crit else 0.0)) * (1.0 - resistance)
            chance = max(0.05, chance - adapted)
            if random.random() < chance:
                setattr(target.ndb, "ashen_limb_" + which, time.time() + LIMB_SECONDS)
                lines.append("%s has a broken %s." % (t, which))
            else:
                lines.append("%s pulls its joint away." % t)
        elif skill == "last embers":
            which = "knee"
            if has_limbs(target) and random.random() >= resistance:
                if limb(target, "knee"):
                    which = "arm"
                setattr(target.ndb, "ashen_limb_" + which, time.time() + LIMB_SECONDS)
                lines.append("%s has a broken %s." % (t, which))
            if not helpless(target):
                if random.random() >= resistance:
                    res = combat_control.apply_stun(target, rounds=1, is_crit=crit, attacker=char)
                else:
                    res = {"applied": False}
                if res.get("applied"):
                    lines.append("%s is stunned and stands still." % t)
                    stop = _interrupt(target)
                    if stop:
                        lines.append(stop)
                else:
                    lines.append("%s shrugs off the stun." % t)
    elif not _alive(target):
        # Later critical handling is skipped once the foe dies.
        pass
    AF._room(char, "%s uses %s." % (char.key, skill))
    if not _alive(target):
        was = combat.in_combat(char)
        AF._finish(char, target, lines, start=False)
        return []
    AF._finish(char, target, lines, start=True)
    return []


def after_skill_hit(char, target, crit):
    """Called by every Ashen Fist skill hit before its damage line is returned."""
    notes = []
    dt = dragon_tier(char)
    if crit:
        char.ndb.ashen_martial_active = True
        got = gain_chi(char, 2 if dt >= 2 else 1)
        if dt:
            notes.append("Your dragon style draws in chi.")
            gained_ep = 2 * dt
            if _int(char.db.max_ep):
                char.db.ep = min(_int(char.db.max_ep), _int(char.db.ep) + gained_ep)
        elif got:
            notes.append("Your hit gives you chi.")
    notes.extend(crit_chain(char, target, crit))
    return notes


def lose_stance(char, mob):
    if _int(char.ndb.ashen_unstable) or not AF.current_stance(char):
        if not _int(char.ndb.ashen_unstable) and char.ndb.ashen_windup and not AF.current_stance(char):
            pass
        else:
            return []
    st = AF.current_stance(char)
    chance = 0.15
    if st == "toad":
        chance = 0.05
    elif st == "crane":
        chance = 0.10
    if limb(mob, "knee"):
        chance *= 0.5
    if random.random() >= chance:
        return []
    lines = ["You slip and lose your stance."] if st else []
    if st:
        char.ndb.ashen_unstable = 2
    if char.ndb.ashen_windup:
        # Losing stance interrupts the wind up; return the spent resources.
        _cancel(char, refund=True)
        lines.append("Your prepared move falls apart.")
    return lines


def after_monster_attacks(char, mob, hits, lines):
    if getattr(char, "ndb", None) is None or getattr(mob, "ndb", None) is None:
        return
    if mob.ndb.ashen_heavy_now:
        mob.ndb.ashen_heavy_now = None
    if hits > 0 and _alive(char) and _int(char.db.hp) > 0:
        if _ashen(char) and (AF.current_stance(char) or char.ndb.ashen_windup):
            lines.extend(lose_stance(char, mob))


def apprentice_pain(target):
    until = float(getattr(target.ndb, "holm_pain_until", 0) or 0)
    return until > time.time()


def numb_damage(char, target, dmg):
    if target is None or dmg <= 0 or not hasattr(target, "db"):
        return dmg, None
    if not target.db.is_monster:
        return dmg, None
    if apprentice_pain(target):
        return max(1, int(round(dmg * 0.75))), None
    if target.ndb.holm_pain_used:
        return dmg, None
    lvl = _int(target.db.level)
    if lvl < 6:
        return dmg, None
    import re
    words = set(re.findall(r"[a-z]+", (str(target.key or "") + " " + str(target.db.short_name or "")).lower()))
    if not (words & {"apprentice", "apprentices", "acolyte", "acolytes"}):
        return dmg, None
    mx = max(1, _int(target.db.max_hp))
    remaining = _int(target.db.hp) - int(dmg)
    if remaining <= 0 or remaining > mx * 0.60:
        return dmg, None
    target.ndb.holm_pain_used = True
    target.ndb.holm_pain_until = time.time() + 9
    return dmg, "|Y%s grits its teeth. No pain here.|n" % (name(target) if len(name(target)) <= 5 else "Foe")


def heavy_start(mob):
    before = []
    if mob.ndb.holm_pain_used and not mob.ndb.holm_pain_faded and not apprentice_pain(mob):
        mob.ndb.holm_pain_faded = True
        before.append("%s starts feeling pain again." % (name(mob) if len(name(mob)) <= 8 else "Foe"))
    return before + _heavy_start(mob)


def _heavy_start(mob):
    if mob.ndb.ashen_mob_windup:
        mob.ndb.ashen_mob_windup = None
        mob.ndb.ashen_heavy_now = True
        return ["%s swings with all its weight." % name(mob)]
    return []


def mob_turn(mob, blocked=False):
    lines = []
    b = mob.ndb.ashen_rake_bleed
    if b and _alive(mob):
        b = dict(b)
        stacks = int(b.get("stacks", 0))
        tick = max(1, int(b.get("tick", 1)) * stacks)
        mob.db.hp = max(0, _int(mob.db.hp) - tick)
        b["rounds"] = int(b.get("rounds", 0)) - 1
        mob.ndb.ashen_rake_bleed = b if b["rounds"] > 0 else None
        t = name(mob)
        tier = max(1, min(MAX_BLEED, stacks))
        bleed_line = BLEED_LINES[tier] % t
        if len(bleed_line) > 36:
            bleed_line = BLEED_LINES[tier].replace("%s's", "Its", 1)
        lines.append("|r%s|n" % bleed_line)
        if int(mob.db.hp) <= 0:
            mob.ndb.ashen_bleed_killer = int(b.get("by", 0))
            return lines
    if mob.ndb.ashen_knockback and _alive(mob):
        mob.ndb.ashen_knockback = None
        if not blocked:
            lines.append("%s staggers back and recovers." % name(mob))
        blocked = True
    blocked = blocked or AF.is_down(mob) or AF.is_unconscious(mob)
    if blocked:
        if mob.ndb.ashen_mob_windup:
            mob.ndb.ashen_mob_windup = None
            lines.append("%s forgets its heavy blow." % name(mob))
        return lines
    if mob.ndb.ashen_martial_by and _alive(mob):
        if mob.ndb.ashen_mob_windup:
            # The following _monster_attacks call consumes this wind up.
            return lines
        from world import combat_prose
        if combat_prose.is_stompable_roach(mob):
            return lines
        cd = _int(mob.ndb.ashen_mob_windup_cd)
        if cd > 0:
            mob.ndb.ashen_mob_windup_cd = cd - 1
        elif random.random() < 0.18:
            mob.ndb.ashen_mob_windup = True
            mob.ndb.ashen_mob_windup_cd = 3
            lines.append("%s winds up a heavy blow." % name(mob))
    return lines


def _control_immunity(target):
    return AF._control_blocked(target)


def _extra_damage(char, target, base, finisher=False):
    from world import guild_spike
    dmg = max(1, int(round(base)))
    try:
        cap = guild_spike.strike_cap(char, crit=finisher)
        lvl = int(char.db.level or 1)
        if lvl > 40:
            from world import monster_grading
            cap = max(cap, int(round(monster_grading.monster_hp_for_level(lvl) * (0.60 if finisher else 0.30))))
        dmg = min(dmg, cap)
    except Exception:
        pass
    target.db.hp = max(0, _int(target.db.hp) - dmg)
    return dmg


def melee_damage(char, target, dmg, crit=False, base=None):
    """Apply helplessness, support and additional style bonuses to melee hits."""
    if dmg <= 0:
        return dmg, []
    from world import combat, combat_support
    notes = []
    if combat.is_monster(target) and helpless(target):
        original = dmg
        dmg = max(dmg, int(round(dmg * HELPLESS_MULT)))
        if crit:
            dmg = crit_bonus(target, dmg, True, base=int(round(base * HELPLESS_MULT)) if base else None)
        if dmg > original and not char.ndb.ashen_helpless_noted:
            char.ndb.ashen_helpless_noted = True
            notes.append("You exploit your helpless foe.")
    dmg, more = combat_support.physical_bonus(char, target, dmg, crit)
    notes.extend(more)
    if not _ashen(char) or not AF._unarmed(char):
        return dmg, notes
    mult = 1.0
    b = buff(char)
    if b:
        mult *= TIGER[b["tier"]]["damage"]
    dt = dragon_tier(char)
    if dt:
        mult *= DRAGON[dt]["damage"]
    if char.db.holm_support and combat_support.active(char, "wyrm"):
        mult *= 1.12
    if mult == 1.0:
        return dmg, notes
    return max(dmg, int(round(dmg * mult))), notes


def after_melee(char, target, dmg, crit):
    if not _ashen(char) or not _alive(target) or not AF._unarmed(char):
        return []
    from world import combat_prose
    if combat_prose.is_stompable_roach(target):
        return []
    lines = []
    dt = dragon_tier(char)
    b = buff(char)
    lines.extend(crit_chain(char, target, crit))
    if not _alive(target):
        return lines
    lines.extend(tiger_shred_proc(char, target, dmg))
    if not _alive(target):
        return lines
    lines.extend(elemental(char, target))
    if not _alive(target):
        return lines
    if crit and dt:
        char.ndb.ashen_martial_active = True
        gain_chi(char, dt)
        lines.append("Your dragon style draws in chi.")
    if char.ndb.ashen_extra_done:
        return lines
    if dt and random.random() < DRAGON[dt]["double"]:
        char.ndb.ashen_extra_done = True
        hit = _extra_damage(char, target, dmg * 0.5)
        lines.append("You double tap %s's chin." % name(target).lower())
        lines.append("Dragon strike: %d." % hit)
    if b and _alive(target) and random.random() < TIGER[b["tier"]]["extra"]:
        char.ndb.ashen_extra_done = True
        hit = _extra_damage(char, target, dmg * (0.4 if b["tier"] == 1 else 0.6))
        if b["tier"] == 2:
            lines.append("Your hungry tiger bites again.")
            note = add_bleed(char, target, dmg, 1)
            if note is None:
                lines.append("|r%s starts bleeding.|n" % name(target))
        else:
            lines.append("Your tiger spirit swats again.")
        lines.append("Tiger strike: %d." % hit)
    return lines


def before_round(char):
    from world import combat
    if char.ndb.ashen_martial_active or char.ndb.ashen_windup:
        char.ndb.ashen_extra_done = False
        char.ndb.ashen_helpless_noted = False
    else:
        char.ndb.ashen_extra_done = False
        char.ndb.ashen_helpless_noted = False
    char.ndb.ashen_shred_round = False
    char.ndb.ashen_counter_done = False
    char.ndb.ashen_hide_noted = False
    char.ndb.holm_melee_proc_round = None
    w = char.ndb.ashen_windup
    if not w:
        return
    target = w["target"]
    if not _alive(target) or target.location != char.location or char.location != w["room"] or not _alive(char):
        _cancel(char, refund=True)
        char.msg("Your prepared move is cancelled.")
        return
    if _int(char.ndb.holm_frozen) or _int(char.ndb.stunned_rounds):
        _cancel(char, refund=True)
        char.msg("Your prepared move is interrupted.")
        return
    w = dict(w)
    w["rounds"] = int(w["rounds"]) - 1
    if w["rounds"] > 0:
        char.ndb.ashen_windup = w
        char.msg("The heat builds in your fists.")
        return
    char.ndb.ashen_windup = None
    if not AF._unarmed(char) or _protected(char, target):
        char.ndb.ashen_windup = w
        _cancel(char, refund=True)
        char.msg("Your prepared move is cancelled.")
        return
    char.msg("You are ready to strike.")
    if w["skill"] == "last embers":
        low = _int(target.db.hp) <= max(1, int(_int(target.db.max_hp) * 0.35))
        # A foe that stood up still takes the finisher, without the helplessness bonus.
        _ = low
    for line in _resolve(char, w["skill"], target):
        char.msg(line)


def after_round(char, foes=()):
    from world import combat
    for mob in foes:
        if mob is None or getattr(mob, "pk", None) is None:
            continue
        killer = mob.ndb.ashen_bleed_killer
        if killer:
            mob.ndb.ashen_bleed_killer = None
            if _int(mob.db.hp) <= 0:
                combat.monster_died(char, mob, keep_engaged=(mob != char.ndb.combat_target))
    lines = []
    b = char.ndb.ashen_tiger
    if b:
        b = dict(b)
        b["rounds"] = int(b["rounds"]) - 1
        char.ndb.ashen_tiger = b
        lines.extend(expire_buff(char))
    unstable = _int(char.ndb.ashen_unstable)
    if unstable:
        char.ndb.ashen_unstable = unstable - 1
        if unstable == 1:
            st = AF.current_stance(char)
            if st:
                lines.append("You recover your %s stance." % st)
            else:
                lines.append("You recover your footing.")
    if char.ndb.ashen_martial_active:
        if not combat.in_combat(char) or not _alive(char):
            char.ndb.ashen_chi = START_CHI
            char.ndb.ashen_martial_active = False
            char.ndb.ashen_unstable = 0
            _cancel(char, refund=True)
        else:
            got = gain_chi(char, 1)
            if got and chi(char) == MAX_CHI:
                lines.append("Your chi is full. How tidy.")
    for line in lines:
        char.msg(line)


def on_stop(char):
    try:
        if char.ndb.ashen_windup:
            _cancel(char, refund=True)
            char.msg("Your prepared move is cancelled.")
        char.ndb.ashen_unstable = 0
        char.ndb.ashen_crit_chain = None
        if char.ndb.ashen_martial_active:
            char.ndb.ashen_chi = START_CHI
            char.ndb.ashen_martial_active = False
    except Exception:
        pass


def _lever(value=None):
    if value is not None:
        _adaptive["value"] = max(0.0, min(2.0, float(value)))
    return _adaptive["value"]


def _reset_adaptive():
    _adaptive["value"] = 1.0
    _usage.clear()


ADAPTIVE_FEATURES = {
    "ashen_martial": {
        "signal": lambda: dict(_usage),
        "lever": _lever,
        "description": "Foes learn repeated Ashen Fist moves; varied moves keep full effect.",
    }
}


def register_adaptive():
    try:
        director = importlib.import_module("world.adaptive_world")
    except ModuleNotFoundError as exc:
        if exc.name != "world.adaptive_world":
            raise
        return
    director.register_signal(
        "ashen_martial_usage", lambda: dict(_usage),
        description="Use of Ashen Fist martial moves.",
    )
    director.register_lever(
        "ashen_martial_adaptation", _lever, reset_handler=_reset_adaptive,
        description="How quickly foes learn repeated Ashen Fist moves.",
    )



# ------------------------------------------------------------------ extended martial schools
BLEED_LINES = {
    1: "%s's wounds bleed a little.",
    2: "%s's wounds bleed.",
    3: "%s's wounds bleed!",
    4: "%s's wounds bleed profusely!",
}
HELPLESS_MULT = 1.25
HELPLESS_CRIT = 0.40
HELPLESS_CRIT_DAMAGE = 1.50

ELEMENTS = {
    "kiln": ("|R", "Your fists trail kiln fire."),
    "frost": ("|C", "Your fists leave a frosty sting."),
    "storm": ("|Y", "Your fists snap with storm sparks."),
}


def _branch_knows(char, *keys):
    try:
        from world import ashen_nightblade_skills as AN
        known = set(AN.known_branch_abilities(char))
        return any(k in known for k in keys)
    except Exception:
        return False


def crit_bonus(target, dmg, crit, base=None):
    """Extra critical damage against stunned, fallen or paralysed foes."""
    if crit and helpless(target):
        out = int(round(dmg * HELPLESS_CRIT_DAMAGE))
        if base:
            out = max(out, int(round(base * 2.0)))
        return max(int(dmg), out)
    return dmg


def _break_loaded(target):
    """Lose every loaded skill or spell. Returns the kind that was interrupted."""
    kinds = []
    from world import spell_chant
    chant = spell_chant.pending(target)
    if chant is not None:
        # The released spell is already cleared before its callback runs.
        spell_chant._clear(chant)
        kinds.append("chant")
    if target.ndb.ashen_windup:
        _cancel(target, refund=False)
        kinds.append("skill")
    if target.ndb.ashen_mob_windup or target.ndb.ashen_heavy_now:
        target.ndb.ashen_mob_windup = None
        target.ndb.ashen_heavy_now = None
        kinds.append("heavy")
    if target.ndb.channeling_aoe:
        target.ndb.channeling_aoe = False
        kinds.append("chant")
    if target.ndb.holm_trance_prep:
        target.ndb.holm_trance_prep = None
        kinds.append("skill")
    return kinds


def interrupt_player(char):
    kinds = _break_loaded(char)
    if kinds:
        if "chant" in kinds:
            char.msg("The stun breaks your chant.")
        else:
            char.msg("The stun breaks your skill.")


def on_stunned(target, attacker=None):
    if not target.db.is_monster:
        interrupt_player(target)
        return
    kinds = _break_loaded(target)
    if kinds and attacker is not None:
        if "heavy" in kinds:
            attacker.msg("You interrupt its heavy blow.")
        elif "chant" in kinds:
            attacker.msg("You interrupt its chant.")
        else:
            attacker.msg("You interrupt its skill.")


def reduce_incoming(char, dmg, lines=None):
    if dmg <= 0 or not _ashen(char):
        return dmg
    reduction = 0.0
    note = None
    if AF.knows(char, "dragon scales") or _branch_knows(char, "scaled hide"):
        reduction = 0.20
        note = "Your dragon scales catch the blow."
    elif AF.knows(char, "ashen hide"):
        reduction = 0.10
        note = "Your ashen hide dulls the blow."
    if AF.knows(char, "still heart") or _branch_knows(char, "resist pain"):
        extra = 0.08
        if _int(char.db.hp) * 2 < max(1, _int(char.db.max_hp)):
            extra = 0.15
        reduction = 1.0 - (1.0 - reduction) * (1.0 - extra)
    if reduction <= 0:
        return dmg
    if lines is not None and note and not char.ndb.ashen_hide_noted:
        char.ndb.ashen_hide_noted = True
        lines.append(note)
    return max(1, int(round(dmg * (1.0 - reduction))))


def dodge_counter(char, mob, lines):
    if not _alive(char) or not _alive(mob) or char.ndb.ashen_counter_done:
        return
    learned = (_ashen(char) and AF.knows(char, "crane return")) or _branch_knows(
        char, "counter dodge", "soul of the crane")
    if not learned or not AF._unarmed(char) or _protected(char, mob):
        return
    st = standing(char)
    chance = 0.65 if st == "crane" else 0.40
    if random.random() >= chance:
        return
    from world import combat
    low, high = combat.player_damage_range(char)
    base = random.randint(low, high) * (1.0 if st == "crane" else 0.75)
    char.ndb.ashen_counter_done = True
    hit = _extra_damage(char, mob, base)
    if random.random() < 0.5:
        lines.append("You strike through a breach: %d." % hit)
    elif st == "crane":
        lines.append("The crane answers your dodge: %d." % hit)
    else:
        lines.append("You strike back: %d." % hit)
    if len(lines[-1]) > 36:
        lines[-1] = "Counter strike: %d." % hit
    if _int(mob.db.hp) <= 0:
        mob.ndb.ashen_bleed_killer = char.id


def crit_chain(char, target, crit):
    """The third critical hit on the same foe unleashes an automatic finisher."""
    if not crit or not _ashen(char):
        return []
    if not (AF.knows(char, "soot dragon") or _branch_knows(char, "deliver criticals", "enhance criticals")):
        return []
    now = time.time()
    rec = dict(char.ndb.ashen_crit_chain or {})
    if rec.get("target") != target.id or now - float(rec.get("at", 0)) > 18:
        rec = {"target": target.id, "count": 0}
    rec["count"] = int(rec.get("count", 0)) + 1
    rec["at"] = now
    if rec["count"] < 3:
        char.ndb.ashen_crit_chain = rec
        return ["Crit chain: %d of 3." % rec["count"]]
    char.ndb.ashen_crit_chain = None
    if not _alive(target):
        return []
    from world import combat
    low, high = combat.player_damage_range(char)
    power = 1.5 if dragon_tier(char) >= 2 else 1.2
    base = random.randint(low, high) * power
    if helpless(target):
        base *= HELPLESS_MULT
    hit = _extra_damage(char, target, base, finisher=True)
    return ["|YYour dragon fist ends the chain!|n", "Dragon finisher: %d." % hit]


def self_move(char, skill, part=None):
    from world import combat_support as S
    if skill == "kiln fists":
        choice = (part or "").strip().lower()
        if choice in ("neutral", "off", "none"):
            char.db.ashen_element = None
            return ["Your fists return to plain knuckles."]
        if choice not in ELEMENTS:
            return ["Choose kiln, frost, storm or neutral."]
        char.db.ashen_element = choice
        colour, text = ELEMENTS[choice]
        return [colour + text + "|n"]
    if S.active(char, "wyrm"):
        return ["Your wyrm surge is still running."]
    if not AF._pay(char, skill):
        return []
    char.ndb.ashen_chi = chi(char) - SKILLS[skill][3]
    S.apply(char, "wyrm", ("str", "dex"), 18)
    return ["A wyrm surges through your arms.", "Your reflexes twitch like a wyrm."]


def elemental(char, target):
    if not _alive(target) or not _ashen(char):
        return []
    element = char.db.ashen_element
    if element not in ELEMENTS or not AF.knows(char, "kiln fists"):
        return []
    if random.random() >= 0.25:
        return []
    from world import combat
    low, high = combat.player_damage_range(char)
    hit = _extra_damage(char, target, random.randint(low, high) * 0.30, finisher=True)
    colour, text = ELEMENTS[element]
    out = [colour + text + "|n", "Elemental strike: %d." % hit]
    if element == "frost" and _alive(target):
        target.ndb.ashen_frost_until = time.time() + 9
    return out


def existing_skill_effect(char, target, skill, dmg, crit):
    """Additional effects for existing Ashen Fist moves, mapped from the reference."""
    if not _alive(target):
        return []
    out = []
    t = name(target)
    resistance = AF.boss_resist(target)
    if skill == "dragonfist":
        if has_limbs(target) and random.random() >= resistance:
            target.ndb.ashen_limb_knee = time.time() + LIMB_SECONDS
            out.append("%s has a broken knee." % t)
        else:
            out.append("%s keeps its footing." % t)
    elif skill in ("tiger claw", "double claw attack"):
        # Add to the tiered bleed without duplicating every existing scratch.
        if _anatomy(target) not in NO_BLOOD and (crit or buff(char) or _branch_knows(char, "soul of the tiger")):
            note = add_bleed(char, target, dmg // (2 if crit else 1), 1)
            if note is None:
                out.append("|r%s starts bleeding.|n" % t)
    elif skill == "nerve strike":
        target.ndb.ashen_frost_until = time.time() + 12
        out.append("%s loses its grip on its chi." % t)
        if len(out[-1]) > 36:
            out[-1] = "You choke off its chi."
    elif skill == "flying kick":
        if random.random() >= resistance:
            target.ndb.ashen_knockback = True
            out.append("You kick %s backwards." % t.lower())
            stop = _interrupt(target)
            if stop:
                out.append(stop)
    if skill in ("poison claw",) or (
        skill in ("tiger claw", "double claw attack", "viper strike") and _branch_knows(char, "poison claw")
        and not int(target.ndb.an_poison_dot_rounds or 0)
    ):
        target.ndb.an_poison_dot_rounds = 3
        target.ndb.an_poison_dot_dmg = max(2, int(round(dmg * 0.15)))
        out.append("|g%s is poisoned by your claws.|n" % t)
    return out


def poison_death(mob):
    # Existing poison ticks run in ashen_nightblade_skills before this hook only
    # for some turns. Credit a lethal tick already applied to the new poison.
    if _int(mob.db.hp) <= 0 and mob.ndb.ashen_martial_by and not mob.ndb.ashen_bleed_killer:
        mob.ndb.ashen_bleed_killer = int(mob.ndb.ashen_martial_by)
    return []
