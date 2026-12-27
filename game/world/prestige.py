"""
Guild classes, skill and spell mastery, Reincarnation, and True Prestige for HOLM.

Every adventurer begins as an Adventurer and may join any of the fifteen
HOLM guilds (organized under six Alpha Orders) at the Adventurers' Guild
Entrance. Legacy starter names (warrior, mage, rogue, cleric) remain supported
as aliases for Ironbound, Arcane Evoker, Nightblade, and Dawnweaver.

Every skill and spell carries a mastery from 0% to 100% and an origin tag:
  main    guild tree ability (trainable and eligible for True Prestige)
  quest   special ability unlocked by completing a quest
  item    special ability granted only while wearing or wielding a bound item
  unique  one-of-a-kind realm relic usable by only one adventurer at a time
"""

import random
from collections.abc import MutableMapping, MutableSequence

from world import guilds as G

REINCARNATION_TAX = 0.10
PRACTICE_CHANCE = 0.08
TRAIN_STEP = 10
GUILD_NAMES = ("adventurer guild entrance", "adventurers' guild entrance")

ROMAN = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
         (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]

# ------------------------------------------------------------ catalogue (backed by world.guilds)
SKILLS = G.ALL_ABILITIES
SKILL_ORDER = G.ALL_ABILITY_ORDER
ALIASES = G.ABILITY_ALIASES

CLASSES = G.GUILDS
CLASS_ORDER = G.GUILD_ORDER
STARTER_CLASSES = G.PLAYABLE_GUILDS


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
    return G.resolve_guild(name)


# ------------------------------------------------------------ state
def ensure(char):
    cur = char.db.char_class
    if cur and cur not in CLASSES:
        mapped = G.resolve_guild(cur)
        char.db.char_class = mapped if mapped else "Adventurer"
    elif not cur:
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


# Origins that may become a Prestige Legacy. Only guild tree abilities
# (main) and freestanding guild tree abilities qualify. Quest rewards, bound
# item powers and one-of-a-kind unique realm relics never carry over.
LEGACY_ALLOWED_ORIGINS = ("main", "freestanding")


def ability_origin(key):
    """Origin tag of a skill or spell: main, quest, item, unique or freestanding."""
    spec = SKILLS.get(key)
    if not spec:
        return None
    return spec.get("origin", "main")


def legacy_allowed(key):
    """True when this ability may be carried over through True Prestige."""
    return ability_origin(key) in LEGACY_ALLOWED_ORIGINS


def legacy_block_reason(key):
    """Plain reason why an ability cannot become a Prestige Legacy, or None."""
    origin = ability_origin(key)
    if origin in LEGACY_ALLOWED_ORIGINS:
        return None
    if origin == "unique":
        return ("%s is a one-of-a-kind unique relic spell. Unique spells belong to the realm, "
                "not to one soul, and can never be carried over through True Prestige." % key)
    if origin == "quest":
        return ("%s is a quest reward, not a guild tree ability. Only main guild abilities "
                "mastered to 100%% can become a Prestige Legacy." % key)
    if origin == "item":
        return ("%s is granted by a bound item, not a guild tree ability. Only main guild abilities "
                "mastered to 100%% can become a Prestige Legacy." % key)
    return "%s cannot become a Prestige Legacy. Only main guild abilities qualify." % key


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


def freestanding_guild(char):
    fg = getattr(char.db, "freestanding_guild", None)
    if fg and fg in G.FREESTANDING_GUILD_ORDER:
        return fg
    return None


def class_skills(char):
    return list(CLASSES[char_class(char)]["skills"])


def freestanding_skills(char):
    fg = freestanding_guild(char)
    if not fg:
        return []
    return list(CLASSES[fg]["skills"])


def available(char):
    """Skills and spells the character may use: guild skills, freestanding skills, Prestige Legacies, quest, item, and unique relics."""
    out = class_skills(char)
    for extra in (freestanding_skills(char), legacies(char), G.quest_abilities(char), G.item_abilities(char), G.unique_abilities(char)):
        for k in extra:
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
    """Added hit chance from attack, honed eye, and pathfinder."""
    return (
        0.10 * _m(char, "attack") / 100.0
        + 0.06 * _m(char, "honed eye") / 100.0
        + 0.05 * _m(char, "pathfinder") / 100.0
    )


def wields_blunt(char):
    for obj in char.contents:
        if getattr(obj.db, "wielded", False):
            name = (obj.key or "").lower()
            if any(w in name for w in ("mace", "hammer", "staff", "club", "flail", "morningstar", "maul")):
                return True
    return False


def melee_damage_mult(char):
    """Damage multiplier from attack, mace mastery, unarmed strike, and predator instinct."""
    mult = 1.0 + 0.40 * _m(char, "attack") / 100.0
    mm = _m(char, "mace mastery")
    if mm:
        mult += (0.30 if wields_blunt(char) else 0.20) * mm / 100.0
    mult += 0.28 * _m(char, "unarmed strike") / 100.0
    mult += 0.18 * _m(char, "predator instinct") / 100.0
    return mult


def cleave_chance(char):
    return 0.25 * _m(char, "cleave") / 100.0


def dodge_bonus(char):
    """Extra evasion from dodge, limber grace, troupe stance, inner calm, and pathfinder."""
    return min(
        0.40,
        0.20 * _m(char, "dodge") / 100.0
        + 0.10 * _m(char, "limber grace") / 100.0
        + 0.08 * _m(char, "troupe stance") / 100.0
        + 0.08 * _m(char, "inner calm") / 100.0
        + 0.06 * _m(char, "pathfinder") / 100.0,
    )


def parry_chance(char):
    return min(0.38, 0.25 * _m(char, "parry") / 100.0 + 0.12 * _m(char, "iron stance") / 100.0)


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
    """Fraction of incoming damage absorbed by an active ward, 15% to 40%."""
    if not sanctify_active(char):
        return 0.0
    ward_key = char.attributes.get("ward_skill") or "sanctify"
    return 0.15 + 0.25 * mastery(char, ward_key) / 100.0


def spellcraft_damage_mult(char):
    return 1.0 + 0.30 * _m(char, "spellcraft") / 100.0 + 0.18 * _m(char, "wild harmony") / 100.0


def spell_power_mult(char, key):
    """Spell power from the spell's own mastery (up to +50%) and spellcraft (up to +30%)."""
    return (1.0 + 0.50 * _m(char, key) / 100.0) * spellcraft_damage_mult(char)


def spell_cost(char, key, base):
    """Spell point cost after spellcraft efficiency (up to 30% cheaper), minimum 1."""
    discount = 0.30 * _m(char, "spellcraft") / 100.0
    cost = max(1, int(round(int(base) * (1.0 - discount))))
    try:
        from world import reboot_meta

        cost = max(1, int(round(cost * reboot_meta.spell_cost_mult())))
    except Exception:
        pass
    return cost


def light_seconds(char, base):
    return int(base * (1.0 + 1.0 * _m(char, "arcane light") / 100.0))


def backstab_crit_chance(char):
    return 0.35 + 0.45 * _m(char, "backstab") / 100.0 + 0.10 * _m(char, "honed eye") / 100.0


# ------------------------------------------------------------ views
def racial_mastery_cap(char, key):
    """Return the character's racial mastery ceiling for a skill or spell (no elixir)."""
    race = None
    if isinstance(char, str):
        race = char
    else:
        db = getattr(char, "db", None)
        race = getattr(db, "race", None) if db is not None else None
    race = (race or "human").strip().lower()
    norm_key = normalize(key) if key else None
    spec = SKILLS.get(norm_key or key) if key else None
    kind = (spec.get("kind", "skill") if isinstance(spec, dict) else "skill").lower()
    if kind not in ("skill", "spell"):
        kind = "skill"
    try:
        from world import potions_and_scrolls as PS
        caps = PS.get_racial_caps(race)
        return int(caps.get(kind + "_max_pct", 95))
    except Exception:
        return 95


def mastery_tag(char, key):
    if key in legacies(char):
        return "Legacy"
    return "%d%%" % mastery(char, key)


def _source_label(char, key, legs, q_ab, i_ab, u_ab):
    in_guild = key in class_skills(char)
    if key in legs and in_guild:
        return "guild, Legacy"
    if key in legs:
        return "Prestige Legacy"
    if key in u_ab:
        return "unique relic"
    if key in i_ab:
        return "item-bound"
    if key in q_ab:
        return "quest"
    return "guild"


def skills_text(char):
    ensure(char)
    cls = char_class(char)
    spec = CLASSES[cls]
    legs = legacies(char)
    q_ab = set(G.quest_abilities(char))
    i_ab = set(G.item_abilities(char))
    u_ab = set(G.unique_abilities(char))
    lines = ["Guild: %s (%s). %s" % (cls, spec["order"], spec["desc"])]
    rank = prestige_rank(char)
    if rank:
        lines.append("Prestige rank: %s (%d)." % (prestige_label(char), rank))
    lines.append("")
    lines.append("%-20s %-7s %-12s %s" % ("Skill or spell", "Type", "Mastery", "Source"))
    lines.append("-" * 72)
    shown = available(char)
    for key in SKILL_ORDER:
        if key not in shown:
            continue
        source = _source_label(char, key, legs, q_ab, i_ab, u_ab)
        lines.append("%-20s %-7s %-12s %s" % (key, SKILLS[key]["kind"], mastery_tag(char, key), source))
    lines.append("-" * 72)
    if legs:
        lines.append("Prestige Legacies: %s" % legacy_summary(char))
    else:
        lines.append("Prestige Legacies: none yet.")
    pool = total_xp(char)
    lines.append("Experience available for training: %d (lifetime total, levels included)." % pool)
    trainable = [k for k in shown if mastery(char, k) < 100]
    if trainable:
        k = trainable[0]
        cur = mastery(char, k)
        lines.append("Train with: train <skill or spell> [amount]. Next 10%% of %s costs %d experience." % (
            k, cost_between(cur, min(100, cur + TRAIN_STEP))))
    else:
        lines.append("Every skill and spell you know is mastered to 100%.")
    if cls == "Adventurer":
        lines.append("Browse all 14 guilds with: guilds. Inspect a tree with: guild <name>. Join at the Guild Entrance with: join <name>.")
    else:
        lines.append("Inspect your guild tree with: guild %s. Browse all guilds with: guilds." % cls.lower())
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
