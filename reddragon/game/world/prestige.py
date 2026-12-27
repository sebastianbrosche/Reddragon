"""
Starter classes, skill and spell mastery, Reincarnation and True Prestige for Reddragon.

Every adventurer begins as an Adventurer and may choose one of four starter
classes at the Adventurers' Guild Entrance: Warrior, Mage, Rogue or Cleric.

Every skill and spell carries a mastery from 0% to 100%. Mastery is raised by
spending experience with the train command, and practice in battle or casting
has a small chance to raise it by 1% for free.

Reincarnation is the classic respec: it refunds the experience spent on
training (minus a modest 10% reincarnation tax), resets non legacy mastery,
and lets the adventurer choose a new class.

True Prestige is the costly, permanent path: an adventurer who has mastered a
skill or spell to 100% may start over at level 1 with 0 experience and keep
that one skill or spell at 100% forever, as a Prestige Legacy that works in
any future class. Repeating this lets one adventurer gather skills and spells
from many classes.
"""

import random
from collections.abc import MutableMapping, MutableSequence

REINCARNATION_TAX = 0.10
PRACTICE_CHANCE = 0.08
TRAIN_STEP = 10
GUILD_NAMES = ("adventurer guild entrance", "adventurers' guild entrance")

ROMAN = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
         (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]

# ------------------------------------------------------------ catalogue
SKILLS = {
    "attack": {"kind": "skill", "desc": "Melee weapon mastery. Raises your chance to hit and the damage of every blow."},
    "parry": {"kind": "skill", "desc": "Defensive deflection. Sometimes turns an incoming blow aside with your weapon."},
    "cleave": {"kind": "skill", "desc": "A heavy two handed style strike that bites deep. Use: cleave <monster>."},
    "dodge": {"kind": "skill", "desc": "Footwork and instinct. Gives you extra evasion against monster attacks."},
    "backstab": {"kind": "skill", "desc": "A vicious opening strike from surprise, often a critical hit. Use: backstab <monster>."},
    "mace mastery": {"kind": "skill", "desc": "Blunt weapon mastery. Adds damage to every melee blow, more with a mace, hammer or staff."},
    "spellcraft": {"kind": "skill", "desc": "Arcane discipline. Boosts spell damage and lowers the spell point cost of your spells."},
    "spark": {"kind": "spell", "desc": "A bright bead of arcane force that bursts against one foe. Mastery raises its damage."},
    "fire wave": {"kind": "spell", "desc": "A rolling sheet of flame. Mastery raises the damage it deals."},
    "minor heal": {"kind": "spell", "desc": "A gentle warmth that knits wounds. Mastery restores more hit points."},
    "arcane light": {"kind": "spell", "desc": "A floating mote of pale lantern light. Mastery makes it last longer and glow brighter."},
    "sanctify": {"kind": "spell", "desc": "A holy ward that shields you from harm for a time. Use: cast sanctify."},
}
SKILL_ORDER = ["attack", "parry", "cleave", "dodge", "backstab", "mace mastery", "spellcraft",
               "spark", "fire wave", "minor heal", "arcane light", "sanctify"]

ALIASES = {
    "mace": "mace mastery", "maces": "mace mastery", "mace mastery": "mace mastery", "macemastery": "mace mastery",
    "firewave": "fire wave", "fire": "fire wave", "fw": "fire wave",
    "heal": "minor heal", "minorheal": "minor heal",
    "light": "arcane light", "arcanelight": "arcane light",
    "spell craft": "spellcraft", "back stab": "backstab",
}

CLASSES = {
    "Adventurer": {
        "skills": ["attack", "spark", "fire wave", "minor heal", "arcane light"],
        "desc": "A newcomer of the guild who has not yet chosen a calling. Knows the basic attack and the four starter spells.",
    },
    "Warrior": {
        "skills": ["attack", "parry", "cleave"],
        "desc": "Masters of steel and shield. Skills: attack, parry, cleave.",
    },
    "Mage": {
        "skills": ["spark", "fire wave", "arcane light", "spellcraft"],
        "desc": "Scholars of the arcane flame. Spells and skills: spark, fire wave, arcane light, spellcraft.",
    },
    "Rogue": {
        "skills": ["attack", "dodge", "backstab"],
        "desc": "Swift shadows who strike from surprise. Skills: attack, dodge, backstab.",
    },
    "Cleric": {
        "skills": ["minor heal", "sanctify", "mace mastery", "arcane light"],
        "desc": "Servants of the dawn who heal and ward. Spells and skills: minor heal, sanctify, mace mastery, arcane light.",
    },
}
CLASS_ORDER = ["Adventurer", "Warrior", "Mage", "Rogue", "Cleric"]
STARTER_CLASSES = ["Warrior", "Mage", "Rogue", "Cleric"]


def roman(n):
    n = int(n)
    if n <= 0:
        return ""
    out = ""
    for value, sym in ROMAN:
        while n >= value:
            out += sym
            n -= value
    return out


def normalize(name):
    """Return the canonical skill or spell key for a typed name, or None."""
    text = " ".join((name or "").lower().replace("_", " ").split())
    if not text:
        return None
    if text in SKILLS:
        return text
    if text in ALIASES:
        return ALIASES[text]
    hits = [k for k in SKILLS if k.startswith(text)]
    if len(hits) == 1:
        return hits[0]
    return None


def find_class(name):
    text = (name or "").strip().lower()
    if not text:
        return None
    for c in CLASS_ORDER:
        if c.lower() == text:
            return c
    hits = [c for c in CLASS_ORDER if c.lower().startswith(text)]
    return hits[0] if len(hits) == 1 else None


# ------------------------------------------------------------ state
def ensure(char):
    if not char.db.char_class or char.db.char_class not in CLASSES:
        char.db.char_class = "Adventurer"
    # Evennia wraps stored dicts and lists in SaverDict and SaverList, which are
    # MutableMapping and MutableSequence, not dict and list subclasses.
    if not isinstance(char.db.mastery, MutableMapping):
        char.db.mastery = {}
    if not isinstance(char.db.mastery_spent, MutableMapping):
        char.db.mastery_spent = {}
    if not isinstance(char.db.prestige_legacies, MutableSequence):
        char.db.prestige_legacies = []
    if char.db.prestige_rank is None:
        char.db.prestige_rank = 0


def char_class(char):
    ensure(char)
    return char.db.char_class


def legacies(char):
    ensure(char)
    return [k for k in char.db.prestige_legacies if k in SKILLS]


def prestige_rank(char):
    ensure(char)
    return int(char.db.prestige_rank or 0)


def prestige_label(char):
    rank = prestige_rank(char)
    return "Prestige %s" % roman(rank) if rank > 0 else ""


def mastery(char, key):
    ensure(char)
    if key in legacies(char):
        return 100
    try:
        return max(0, min(100, int(char.db.mastery.get(key, 0))))
    except Exception:
        return 0


def class_skills(char):
    return list(CLASSES[char_class(char)]["skills"])


def available(char):
    """Skills and spells the character may use and train: class skills plus legacies."""
    out = class_skills(char)
    for k in legacies(char):
        if k not in out:
            out.append(k)
    return out


def knows(char, key):
    return key in available(char)


def at_guild(char):
    loc = char.location
    return bool(loc) and (loc.key or "").strip().lower() in GUILD_NAMES


def guild_required(char, what):
    if at_guild(char):
        return False
    char.msg("The guild masters keep the records of %s at the Adventurers' Guild Entrance. Return there first (type warp)." % what)
    return True


# ------------------------------------------------------------ experience pool
def total_xp(char):
    from world.combat import xp_to_next, ensure_player_stats

    ensure_player_stats(char)
    level = int(char.db.level)
    total = int(char.db.xp)
    for lv in range(1, level):
        total += xp_to_next(lv)
    return total


def set_total_xp(char, total):
    """Set lifetime experience, recomputing level, max HP and max SP."""
    from world import combat, spells

    total = max(0, int(total))
    level = 1
    while total >= combat.xp_to_next(level):
        total -= combat.xp_to_next(level)
        level += 1
    char.db.level = level
    char.db.xp = total
    char.db.max_hp = combat.BASE_MAX_HP + combat.HP_PER_LEVEL * (level - 1)
    if char.db.hp is None or int(char.db.hp) > int(char.db.max_hp):
        char.db.hp = int(char.db.max_hp)
    char.db.max_sp = spells.max_sp_for_level(level)
    if char.db.sp is None or int(char.db.sp) > int(char.db.max_sp):
        char.db.sp = int(char.db.max_sp)


def step_cost(pct):
    """Experience cost to raise mastery from pct to pct + 1."""
    return 1 + int(pct) // 10


def cost_between(a, b):
    return sum(step_cost(p) for p in range(int(a), int(b)))


def full_cost():
    return cost_between(0, 100)


# ------------------------------------------------------------ practice
def practice(char, key, chance=PRACTICE_CHANCE):
    """Small chance to raise a used skill or spell by 1% for free."""
    try:
        if key not in SKILLS or not knows(char, key):
            return False
        cur = mastery(char, key)
        if cur >= 100 or key in legacies(char):
            return False
        if random.random() >= chance:
            return False
        m = dict(char.db.mastery)
        m[key] = cur + 1
        char.db.mastery = m
        char.msg("|gThrough practice, your %s mastery rises to %d%%.|n" % (key, cur + 1))
        return True
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return False


# ------------------------------------------------------------ gameplay bonuses
def _m(char, key):
    try:
        if not knows(char, key):
            return 0
        return mastery(char, key)
    except Exception:
        return 0


def attack_hit_bonus(char):
    """Added hit chance from attack mastery, up to 10% at 100%."""
    return 0.10 * _m(char, "attack") / 100.0


def wields_blunt(char):
    for obj in char.contents:
        if getattr(obj.db, "wielded", False):
            name = (obj.key or "").lower()
            if any(w in name for w in ("mace", "hammer", "staff", "club", "flail", "morningstar", "maul")):
                return True
    return False


def melee_damage_mult(char):
    """Damage multiplier from attack mastery (up to +40%) and mace mastery (up to +20%, +30% with a blunt weapon)."""
    mult = 1.0 + 0.40 * _m(char, "attack") / 100.0
    mm = _m(char, "mace mastery")
    if mm:
        mult += (0.30 if wields_blunt(char) else 0.20) * mm / 100.0
    return mult


def cleave_chance(char):
    return 0.25 * _m(char, "cleave") / 100.0


def dodge_bonus(char):
    """Extra evasion from dodge mastery, up to 20% at 100%."""
    return 0.20 * _m(char, "dodge") / 100.0


def parry_chance(char):
    return 0.25 * _m(char, "parry") / 100.0


def sanctify_active(char):
    import time

    until = char.attributes.get("sanctify_until")
    if not until:
        return False
    if time.time() >= float(until):
        char.attributes.remove("sanctify_until")
        return False
    return True


def sanctify_reduction(char):
    """Fraction of incoming damage absorbed by an active sanctify ward, 15% to 40%."""
    if not sanctify_active(char):
        return 0.0
    return 0.15 + 0.25 * mastery(char, "sanctify") / 100.0


def spellcraft_damage_mult(char):
    return 1.0 + 0.30 * _m(char, "spellcraft") / 100.0


def spell_power_mult(char, key):
    """Spell power from the spell's own mastery (up to +50%) and spellcraft (up to +30%)."""
    return (1.0 + 0.50 * _m(char, key) / 100.0) * spellcraft_damage_mult(char)


def spell_cost(char, key, base):
    """Spell point cost after spellcraft efficiency (up to 30% cheaper), minimum 1."""
    discount = 0.30 * _m(char, "spellcraft") / 100.0
    return max(1, int(round(int(base) * (1.0 - discount))))


def light_seconds(char, base):
    return int(base * (1.0 + 1.0 * _m(char, "arcane light") / 100.0))


def backstab_crit_chance(char):
    return 0.35 + 0.45 * _m(char, "backstab") / 100.0


# ------------------------------------------------------------ views
def mastery_tag(char, key):
    if key in legacies(char):
        return "100% Legacy"
    return "%d%%" % mastery(char, key)


def skills_text(char):
    ensure(char)
    cls = char_class(char)
    legs = legacies(char)
    lines = ["Class: %s. %s" % (cls, CLASSES[cls]["desc"])]
    rank = prestige_rank(char)
    if rank:
        lines.append("Prestige rank: %s (%d)." % (prestige_label(char), rank))
    lines.append("")
    lines.append("%-14s %-7s %-12s %s" % ("Skill or spell", "Type", "Mastery", "Source"))
    lines.append("-" * 70)
    shown = available(char)
    for key in SKILL_ORDER:
        if key not in shown:
            continue
        if key in legs and key in class_skills(char):
            source = "class, Legacy"
        elif key in legs:
            source = "Prestige Legacy"
        else:
            source = "class"
        lines.append("%-14s %-7s %-12s %s" % (key, SKILLS[key]["kind"], mastery_tag(char, key), source))
    lines.append("-" * 70)
    if legs:
        lines.append("Prestige Legacies (kept forever, usable in any class): %s" % ", ".join("%s (100%% Legacy)" % k for k in legs))
    else:
        lines.append("Prestige Legacies: none yet.")
    pool = total_xp(char)
    lines.append("Experience available for training: %d (lifetime total, levels included)." % pool)
    trainable = [k for k in shown if mastery(char, k) < 100]
    if trainable:
        k = trainable[0]
        cur = mastery(char, k)
        lines.append("Train with: train <%s> [amount]. Next 10%% of %s costs %d experience." % (
            "skill or spell", k, cost_between(cur, min(100, cur + TRAIN_STEP))))
    else:
        lines.append("Every skill and spell you know is mastered to 100%.")
    if cls == "Adventurer":
        lines.append("Choose a calling at the Adventurers' Guild Entrance: class warrior, class mage, class rogue or class cleric.")
    lines.append("Respec with reincarnate. Keep one 100% skill or spell forever with prestige.")
    return "\n".join(lines)


def legacy_summary(char):
    legs = legacies(char)
    return ", ".join("%s (100%% Legacy)" % k for k in legs) if legs else "none"


def profile_lines(char):
    """Short lines for score, finger and ap."""
    ensure(char)
    out = [("Class", char_class(char))]
    if prestige_rank(char):
        out.append(("Prestige", "%s (%d)" % (prestige_label(char), prestige_rank(char))))
    if legacies(char):
        out.append(("Legacies", legacy_summary(char)))
    return out
