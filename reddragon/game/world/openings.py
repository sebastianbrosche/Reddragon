"""
Shared Openings skill (Sebastian, 31 Dec 2026).

A learnable attentive-play skill. About every other fight a prompt shows a
brief opening and a letter, followed by a three round countdown. Typing the
letter in time turns the next strike, skill or offensive spell into a bonus
critical hit. Missing the window costs nothing.

Guild levels cannot pass character levels (world/guild_menu.py advance), so
guild level 7 lines up with character level 7, where the early grind slows.
Every eligible guild and branch teaches it at its own guild level 7. Openings
never unlocks at guild level 3.

No em dashes or en dashes.
"""

import random
import re

from world import openings_prose

SKILL = "openings"

# Stored guild or branch key -> strength.
GUILD_STRENGTH = {
    "Ashen Fist": "full",
    "Arcane Evoker": "full",
    "Stormbinder": "medium",
    "Coven of Mind": "small",
    "Inquisitor of Dusk": "small",
    "Nightblade": "small",
    "Cosmologist": "small",
    "Aegisweaver": "small",
}

# Every eligible guild and branch teaches Openings at its own guild level 7.
UNLOCK = {
    "Ashen Fist": 7,
    "Arcane Evoker": 7,
    "Stormbinder": 7,
    "Nightblade": 7,
    "Cosmologist": 7,
    "Coven of Mind": 7,
    "Inquisitor of Dusk": 7,
    "Aegisweaver": 7,
}

# share: portion of a melee crit above a normal hit; spell: spell multiplier;
# scale: portion of the extra bonus against large monsters.
STRENGTH = {
    "full": {"rank": 3, "share": 1.0, "spell": 2.0, "scale": 1.0},
    "medium": {"rank": 2, "share": 0.65, "spell": 1.5, "scale": 0.65},
    "small": {"rank": 1, "share": 0.35, "spell": 1.25, "scale": 0.35},
}

FIGHT_CHANCE = 0.50
COUNTDOWN = ("###", "##", "#")
CMDSET_KEY = "HolmOpeningsWindow"
FORBIDDEN_LETTERS = frozenset("nsewudli")

PHYSICAL_LETTERS = {"P": "punch", "C": "crit", "K": "kick", "T": "target", "H": "heavy", "J": "jab"}
DAGGER_LETTERS = {"C": "crit", "T": "target", "B": "backstab", "H": "heavy", "P": "pierce"}
MAGIC_LETTERS = {
    "Z": "zap", "C": "crit", "A": "arcane", "B": "blast", "F": "fire",
    "M": "magic", "H": "holy",
}
SCHOOL_LETTER = {"fire": "F", "cold": "C", "lightning": "Z", "acid": "A", "holy": "H"}

SPEC = {
    "kind": "skill",
    "origin": "main",
    "style": "passive",
    "desc": "When a foe leaves an opening, type the letter shown before the count runs out. Your next strike or spell is a critical hit. Ignore it and nothing happens, like most advice.",
    "pitch": "Pay attention for once and hit harder.",
    "aliases": ["opening"],
    "max_pct": 100,
    "cost": 0,
}

RNG = random.Random()

_BODY = {
    "humanoid": "humanoid",
    "quadruped": "beast",
    "avian": "winged",
    "amorphous": "generic",
    "spectral": "generic",
    "arachnid": "spider",
    "serpent": "serpent",
    "aquatic": "aquatic",
    "skeletal": "skeletal",
    "construct": "construct",
}


def enabled(char):
    try:
        return char.db.openings_off is not True
    except Exception:
        return True


def _int(v, default=0):
    try:
        return int(v or 0)
    except Exception:
        return default


def _guilds(char):
    out = []
    try:
        cur = getattr(char.db, "char_class", None)
        if cur:
            out.append(str(cur))
        for attr in ("main_guilds", "sub_guilds"):
            for g in list(getattr(char.db, attr, None) or []):
                if g and str(g) not in out:
                    out.append(str(g))
        sub = getattr(char.db, "subguild", None)
        if sub and str(sub) not in out:
            out.append(str(sub))
    except Exception:
        pass
    # Elemental branch out of the Evoker base: the active branch decides.
    return out


def candidates(char):
    """[(guild, level)] eligible guilds, active guild first."""
    from world import guild_menu as GM

    out = []
    names = _guilds(char)
    for g in names:
        key = "Arcane Evoker" if g == "Mage" else g
        if key in GUILD_STRENGTH and key not in [x[0] for x in out]:
            try:
                lvl = GM.guild_level_of(char, key)
            except Exception:
                lvl = 0
            if lvl <= 0:
                subs = dict(getattr(char.db, "sub_guild_levels", None) or {})
                lvl = _int(subs.get(key), 0)
            if lvl <= 0 and g in list(getattr(char.db, "sub_guilds", None) or []):
                lvl = 1
            if lvl > 0:
                out.append((key, int(lvl)))
    # Abjurer paths stored as Dawnweaver subguilds.
    try:
        subs = dict(getattr(char.db, "sub_guild_levels", None) or {})
        from world import dawnweaver
        abj = [k for k, v in dawnweaver.BRANCHES.items() if v[1] == "abjurer" and _int(subs.get(k)) > 0]
        if abj and "Aegisweaver" not in [x[0] for x in out]:
            out.append(("Aegisweaver", max(_int(subs.get(k)) for k in abj)))
    except Exception:
        pass
    return out


def learned(char):
    """True only after the character has learned the skill at a guild master."""
    try:
        mastery = getattr(char.db, "mastery", None) or {}
        if _int(mastery.get(SKILL, 0)) > 0:
            return True
    except Exception:
        pass
    try:
        data = getattr(char.db, "guild_menu_learned", None) or {}
        for guild, abs_ in dict(data).items():
            if SKILL in list(abs_ or []):
                return True
    except Exception:
        pass
    return False


def available(char):
    """Eligible guild and level where the skill can be learned, or (None, 0)."""
    cands = candidates(char)
    for g, lvl in cands:
        if lvl >= UNLOCK[g]:
            return g, lvl
    return (cands[0] if cands else (None, 0))


def profile(char):
    """Active tuning for a character that has learned Openings, else None."""
    if char is None or not learned(char):
        return None
    try:
        if getattr(char.db, "is_monster", False):
            return None
    except Exception:
        return None
    cands = candidates(char)
    if not cands:
        return None
    ready = [(g, l) for g, l in cands if l >= UNLOCK[g]]
    if not ready:
        return None
    current = str(getattr(char.db, "char_class", "") or "")
    if current == "Mage":
        current = "Arcane Evoker"
    table = dict(cands)
    if current in table:
        g, lvl = current, table[current]
        if lvl < UNLOCK[g]:
            # Use a skill already learned in another eligible guild.
            lvl = max(l for _, l in ready)
    elif current == "Dawnweaver":
        if "Aegisweaver" not in dict(ready):
            return None
        g, lvl = "Aegisweaver", table["Aegisweaver"]
    elif current in ("Ironbound", "Shapeshifter", "Heathen", "Wayfarer"):
        # The active guild may be a non eligible base while another guild
        # taught the skill. Keep that learned guild available.
        g, lvl = ready[0]
    else:
        g, lvl = ready[0]
    strength = GUILD_STRENGTH[g]
    if g == "Arcane Evoker":
        try:
            from world import mage_guild
            subs = mage_guild.branch_levels(char)
            trees = {mage_guild.BRANCHES[k][1] for k, v in subs.items() if v > 0 and k in mage_guild.BRANCHES}
            if trees == {"elemental"}:
                strength = "medium"
        except Exception:
            pass
    return {"guild": g, "level": lvl, "strength": strength}


def second_chance(level):
    if level >= 20:
        return 0.20
    if level >= 15:
        return 0.15
    if level >= 10:
        return 0.10
    return 0.0


def body_type(target):
    from world import anatomy

    try:
        blob = anatomy._target_blob(target)
        if re.search(r"\belementals?\b|\bsprite of (fire|water|air|earth)\b", blob):
            return "generic"
        override = getattr(target.db, "anatomy_profile", None) or getattr(target.db, "anatomy", None)
        race = str(getattr(target.db, "race", None) or "").lower()
        if not override and "elemental" in race:
            return "generic"
        arch = anatomy.archetype_for(target)
    except Exception:
        return "generic"
    if arch not in _BODY:
        return "generic"
    body = _BODY[arch]
    if body != "generic":
        try:
            if not anatomy.body_parts_for(target):
                return "generic"
        except Exception:
            return "generic"
    return body


def weak_school(target):
    """Weakest magic school from the same data the Evoker study command reads."""
    try:
        from world import mage_guild
        res = mage_guild._res_map(target)
        schools = [t for t in mage_guild.DAMAGE_TYPES if t != "physical"]
        best = max(schools, key=lambda t: res[t])
        worst = min(schools, key=lambda t: res[t])
        if res[best] > res[worst] and res[best] > 1.0:
            return best
    except Exception:
        pass
    return None


ELEMENT_TEMPLATES = [
    "It is weak to {e}.",
    "Its guard hates {e}.",
    "Its ward leaks against {e}.",
    "Its aura gives way to {e}.",
    "A gap here welcomes {e}.",
    "Its defence dislikes {e}.",
]


def _subject(target, template, letter):
    names = []
    try:
        from world import combat_prose
        short = str(combat_prose.short_combat_name(target) or "").strip()
    except Exception:
        short = str(getattr(target, "key", "") or "").strip()
    short = re.sub(r"^(a|an|the) ", "", short, flags=re.I)
    proper = False
    try:
        proper = bool(target.attributes.get("proper_name"))
    except Exception:
        pass
    if short:
        if not proper:
            names.append("The " + short)
            names.append("The " + short.split()[-1])
        else:
            names.append(short)
    for n in names:
        if len((template.format(T=n) + " %s!" % letter)) <= 38:
            return n
    return None


def make_prompt(char, target, prof, rng=None):
    rng = rng or RNG
    guild = prof["guild"]
    body = body_type(target)
    school = None
    pool_key = body
    magical = guild in ("Arcane Evoker", "Stormbinder", "Coven of Mind", "Inquisitor of Dusk", "Cosmologist")
    if guild == "Aegisweaver":
        pool_key = "abjurer"
    elif magical:
        # Casters see magical openings; slimes and similar stay generic.
        pool_key = "generic" if body == "generic" else "magic"
        school = weak_school(target)

    last_text = getattr(char.ndb, "openings_last_text", None)
    last_letter = getattr(char.ndb, "openings_last_letter", None)
    if guild == "Aegisweaver":
        letters = ["H", "C", "T", "B"]
    elif magical:
        letters = ["Z", "C", "A", "B", "F", "M"]
    elif guild == "Nightblade":
        letters = list(DAGGER_LETTERS)
    else:
        letters = list(PHYSICAL_LETTERS)
    letters = [x for x in letters if x.lower() not in FORBIDDEN_LETTERS and x != last_letter]

    letter = None
    template = None
    if school and rng.random() < 0.5:
        options = [t.format(e=school) for t in ELEMENT_TEMPLATES if t.format(e=school) != last_text]
        options = [t for t in options if len(t) + 3 <= 38]
        if options:
            template = rng.choice(options)
            preferred = SCHOOL_LETTER.get(school)
            if preferred and preferred in letters:
                letter = preferred
    if template is None:
        options = [t for t in openings_prose.PROMPTS[pool_key] if t != last_text]
        template = rng.choice(options)
    if letter is None:
        letter = rng.choice(letters)

    if "{T}" in template:
        subject = _subject(target, template, letter)
        if subject is None:
            text = re.sub(r"^\{T\}'s ", "Its ", template)
            text = re.sub(r"^\{T\} ", "It ", text)
        else:
            text = template.format(T=subject)
    else:
        text = template
    line = "%s %s!" % (text, letter)
    char.ndb.openings_last_text = template
    char.ndb.openings_last_letter = letter
    return line, letter


# ------------------------------------------------------------------ window
def _fight(char):
    try:
        return getattr(char.ndb, "openings_fight", None)
    except Exception:
        return None


def remove_cmdset(char):
    try:
        stack = list(char.cmdset.cmdset_stack)
        if any(getattr(c, "key", None) == CMDSET_KEY for c in stack):
            char.cmdset.remove(CMDSET_KEY)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()


def close_window(char):
    fight = _fight(char)
    if fight:
        fight["window"] = None
    remove_cmdset(char)


def clear(char):
    if char is None:
        return
    had = _fight(char)
    try:
        char.ndb.openings_fight = None
        char.ndb.openings_rolled = False
    except Exception:
        pass
    if had:
        remove_cmdset(char)


def begin(char, rng=None):
    clear(char)
    char.ndb.openings_rolled = True
    if not enabled(char):
        return None
    prof = profile(char)
    if not prof:
        return None
    rng = rng or RNG
    planned = 0
    if rng.random() < FIGHT_CHANCE:
        planned = 1
        if rng.random() < second_chance(prof["level"]):
            planned = 2
    fight = {"planned": planned, "shown": 0, "window": None, "ready": None, "pause": 0}
    char.ndb.openings_fight = fight
    char.ndb.openings_rolled = True
    return fight


def show(char, target, rng=None):
    from commands.openings import OpeningCmdSet

    prof = profile(char)
    if not prof or not enabled(char):
        return None
    fight = _fight(char)
    if fight is None:
        fight = {"planned": 1, "shown": 0, "window": None, "ready": None, "pause": 0}
        char.ndb.openings_fight = fight
    close_window(char)
    line, letter = make_prompt(char, target, prof, rng=rng)
    fight["window"] = {"target": target, "letter": letter, "tick": 0}
    fight["shown"] += 1
    cs = OpeningCmdSet(cmdsetobj=char, letter=letter)
    char.cmdset.add(cs, persistent=False)
    char.msg("|y%s|n\n%s" % (line, COUNTDOWN[0]))
    return line


def after_round(char, rng=None):
    from world import combat

    rng = rng or RNG
    fight = _fight(char)
    target = getattr(char.ndb, "combat_target", None)
    if target is None or not combat.is_monster(target) or target.location != char.location or _int(target.db.hp) <= 0:
        if fight and not combat.in_combat(char):
            clear(char)
        return
    if _int(char.db.hp) <= 0:
        clear(char)
        return
    if fight is None:
        # Combat may have been started directly by a skill.
        if getattr(char.ndb, "openings_rolled", False):
            return
        char.ndb.openings_rolled = True
        fight = begin(char, rng=rng)
        if fight is None:
            return
    if not enabled(char):
        clear(char)
        return
    win = fight.get("window")
    if win:
        t = win["target"]
        if t is None or getattr(t, "pk", None) is None or t.location != char.location or _int(t.db.hp) <= 0:
            close_window(char)
            return
        win["tick"] += 1
        if win["tick"] < len(COUNTDOWN):
            char.msg(COUNTDOWN[win["tick"]])
        else:
            # Missed window: no penalty and no complaint.
            close_window(char)
            fight["pause"] = 1
        return
    if fight.get("pause"):
        fight["pause"] -= 1
        return
    if fight.get("ready"):
        return
    if fight["shown"] < fight["planned"]:
        try:
            from world import combat_prose
            if combat_prose.is_stompable_roach(target):
                return
        except Exception:
            pass
        show(char, target, rng=rng)


def respond(char, letter):
    fight = _fight(char)
    win = fight.get("window") if fight else None
    if not win or str(letter or "").strip().upper() != win["letter"]:
        return False
    from world import combat
    target = win["target"]
    if not combat.in_combat(char) or getattr(target, "pk", None) is None or target.location != char.location or _int(target.db.hp) <= 0:
        close_window(char)
        return False
    prof = profile(char)
    close_window(char)
    fight["pause"] = 1
    if not prof:
        return False
    fight["ready"] = {"target": target, "strength": prof["strength"], "guild": prof["guild"]}
    char.msg("You take the opening.")
    return True


def pending(char, target):
    fight = _fight(char)
    if not fight:
        return None
    ready = fight.get("ready")
    if not ready:
        return None
    t = ready.get("target")
    if t is None or getattr(t, "pk", None) is None:
        fight["ready"] = None
        return None
    if t == target:
        return ready
    return None


def quick(char, target):
    """Cheap check used inside combat loops."""
    try:
        fight = char.ndb.openings_fight
    except Exception:
        return None
    if not fight or not fight.get("ready"):
        return None
    return pending(char, target)


def consume(char):
    fight = _fight(char)
    if fight:
        fight["ready"] = None


def size_scale(char, target):
    """Extra payoff against big or tough monsters: 0.0 for small ones, up to 0.6."""
    from world import combat_control

    bonus = 0.0
    try:
        tier = combat_control.control_tier(target)
    except Exception:
        tier = "normal"
    if tier == "raid_boss":
        bonus = 0.45
    elif tier == "eq_boss":
        bonus = 0.30
    elif _int(getattr(target.db, "xp_value", 0) or getattr(target.db, "xp_reward", 0)) >= 10000:
        bonus = 0.15
    my_level = max(1, _int(getattr(char.db, "level", 1), 1))
    mob_level = _int(getattr(target.db, "level", 1), 1)
    if mob_level >= my_level + 5:
        bonus += 0.10
    my_hp = max(1, _int(getattr(char.db, "max_hp", 1), 1))
    mob_hp = _int(getattr(target.db, "max_hp", 1), 1)
    if mob_hp >= my_hp * 5:
        bonus += 0.05
    try:
        size = str(getattr(target.db, "size", "") or "").lower()
        if size in ("large", "huge", "gigantic", "giant", "colossal"):
            bonus += 0.05
    except Exception:
        pass
    return min(0.60, bonus)


def melee_damage(char, target, base, crit_dmg, ready, natural=False):
    """Damage of an opening strike. base is the normal hit, crit_dmg a full crit."""
    tier = STRENGTH[ready["strength"]]
    base = max(1, int(base))
    crit_dmg = max(1, int(crit_dmg))
    if natural:
        dmg = crit_dmg
    else:
        dmg = int(round(base + max(0, crit_dmg - base) * tier["share"]))
    extra = size_scale(char, target) * tier["scale"]
    if not natural and crit_dmg > base:
        dmg = max(dmg, base + 1)
    dmg += int(round(max(base, dmg) * extra))
    return max(1, dmg)


def take(char, target):
    ready = quick(char, target)
    if ready:
        consume(char)
    return ready


def skill_damage(char, target, base, crit_dmg, ready, natural=False):
    return melee_damage(char, target, base, crit_dmg, ready, natural=natural)


def spell_multiplier(char, target, ready):
    tier = STRENGTH[ready["strength"]]
    return tier["spell"] + size_scale(char, target) * tier["scale"]


def stun(char, target, ready, rng=None):
    """Opening hits use the normal percentage stun roll and its shared limits."""
    if target is None or getattr(target, "pk", None) is None or _int(target.db.hp) <= 0:
        return ""
    try:
        from world import combat_control
        res = combat_control.check_stun_on_hit(char, target, is_crit=True, rng=rng)
        if res.get("line") and res.get("applied"):
            return res["line"]
    except Exception:
        pass
    return ""


def apply_spell(char, target, amount):
    ready = quick(char, target)
    if not ready or amount is None:
        return amount
    try:
        if float(amount) <= 0:
            return amount
    except Exception:
        return amount
    consume(char)
    mult = spell_multiplier(char, target, ready)
    new = max(1, int(round(float(amount) * mult)))
    if ready.get("guild") == "Aegisweaver":
        char.ndb.openings_spell_note = (target, "A holy smite breaks through.", ready)
    elif ready["strength"] == "full":
        char.ndb.openings_spell_note = (target, "Your spell lands a critical hit!", ready)
    else:
        char.ndb.openings_spell_note = (target, "Your spell finds the opening.", ready)
    return new


def after_spell(char, target):
    note = getattr(char.ndb, "openings_spell_note", None)
    if not note or note[0] != target:
        return
    char.ndb.openings_spell_note = None
    char.msg(note[1])
    line = stun(char, target, note[2])
    if line:
        char.msg(line)


def on_monster_death(char, target):
    fight = _fight(char)
    if not fight:
        return
    win = fight.get("window")
    if win and win.get("target") == target:
        close_window(char)
        fight["pause"] = 1
    ready = fight.get("ready")
    if ready and ready.get("target") == target:
        fight["ready"] = None


def toggle(char, arg):
    arg = (arg or "").strip().lower()
    if arg == "on":
        char.db.openings_off = False
        return "Openings are on."
    if arg == "off":
        char.db.openings_off = True
        clear(char)
        return "Openings are off."
    state = "on" if enabled(char) else "off"
    prof = profile(char)
    lines = ["Openings: %s." % state]
    if prof:
        lines.append("Strength: %s." % prof["strength"])
    else:
        g, lvl = available(char)
        if g:
            if lvl >= UNLOCK[g]:
                lines.append("Learn Openings from your")
                lines.append("Guild Master.")
            else:
                lines.append("Openings: Guild Level %d." % UNLOCK[g])
    lines.append("Use: openings on|off")
    return "\n".join(lines)


# ------------------------------------------------------------------ registration
def register_into(guilds_mod):
    guilds_mod.ABILITIES.setdefault(SKILL, dict(SPEC))
    guilds_mod.ALL_ABILITIES.setdefault(SKILL, dict(SPEC))
    for order in (guilds_mod.ABILITY_ORDER, guilds_mod.ALL_ABILITY_ORDER):
        if SKILL not in order:
            order.append(SKILL)
    guilds_mod.ABILITY_ALIASES.setdefault("opening", SKILL)
    from world import guild_kit_expansion as gke

    for guild, level in UNLOCK.items():
        data = guilds_mod.GUILDS.get(guild)
        if not data:
            continue
        skills = data.setdefault("skills", [])
        if SKILL not in skills:
            skills.append(SKILL)
        plan = gke.GUILD_LEVEL_PLANS.get(guild)
        if plan is not None:
            plan.setdefault(SKILL, level)


def with_openings(guild, out, kind=None):
    key = "Arcane Evoker" if guild == "Mage" else guild
    result = list(out)
    if kind not in (None, "skill"):
        return out
    names = {ab for ab, _ in result}
    if key in UNLOCK and SKILL not in names:
        result.append((SKILL, UNLOCK[key]))
    from world.combat_support import ABILITIES as added
    from world import guilds as G
    for ab, (guilds, level, _desc) in added.items():
        if key in guilds and ab not in names and ab in ((G.GUILDS.get(key) or {}).get("skills") or []):
            if key == "Gilded Troupe":
                level = max(1, (level + 4) // 5)
            result.append((ab, level))
    if len(result) == len(out):
        return out
    result.sort(key=lambda item: item[1])
    return result


def master_teaser(char, guild):
    """Guild Master's advance notice of Openings, from the shared unlock table."""
    key = "Arcane Evoker" if guild == "Mage" else guild
    if key not in UNLOCK or char is None or learned(char):
        return ""
    from world import guild_menu as GM
    if not GM.member_of(char, key):
        return ""
    current = GM.guild_level_of(char, key)
    level = UNLOCK[key]
    if current <= 0:
        return ""
    if current >= level:
        return "You can learn Openings now. %s" % SPEC["pitch"]
    remaining = level - current
    unit = "guild level" if remaining == 1 else "guild levels"
    return "%d more %s and you get Openings (Guild Level %d). %s" % (
        remaining, unit, level, SPEC["pitch"])
