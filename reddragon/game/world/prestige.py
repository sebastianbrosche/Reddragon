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
REINC_TAX_DAILY_GOLD_EQUIV = 50_000
EJE_TP_GOLD_EQUIV = {
    0: 100_000,
    1: 250_000,
    2: 500_000,
    3: 800_000,
    5: 1_600_000,
    7: 3_000_000,
    10: 4_000_000,
}


def reinc_tax_rate(char):
    """Return character's current reincarnation tax fraction (default 0.10)."""
    if char is None or not hasattr(char, "db"):
        return REINCARNATION_TAX
    raw = getattr(char.db, "reinc_tax", None)
    if raw is None:
        return REINCARNATION_TAX
    return max(0.0, min(1.0, float(raw)))


def eje_tax_after_gold(tax_before, gold):
    """Canonical DaranMadrox Eje formula: A = B * 2^(-G / 1,000,000).

    When tax_before < 0.005 (0.5%), each 1,000,000 gold reduces tax by ~0.1%.
    """
    b = max(0.0, float(tax_before))
    g = max(0.0, float(gold))
    if b <= 0.0 or g <= 0.0:
        return b
    if b < 0.005:
        reduction = 0.001 * (g / 1_000_000.0)
        return max(0.0, b - reduction)
    return max(0.0, b * (2.0 ** (-g / 1_000_000.0)))


def apply_reinc_tax_daily_decay(char, days=1):
    """Apply natural in-game daily reincarnation tax decay (50,000 gold equiv/day)."""
    d = max(0, int(days or 0))
    before = reinc_tax_rate(char)
    after = eje_tax_after_gold(before, REINC_TAX_DAILY_GOLD_EQUIV * d)
    if char is not None and hasattr(char, "db"):
        char.db.reinc_tax = after
    return {"before": before, "after": after, "days": d}


def sacrifice_to_eje(char, gold=0, item_tp=None):
    """Sacrifice gold or qualifying EQ (by TP worth) to Eje in Valenholm's Church."""
    before = reinc_tax_rate(char)
    gold_equiv = max(0, int(gold or 0))
    if item_tp is not None:
        tp = int(item_tp)
        matched = 100_000
        for k in sorted(EJE_TP_GOLD_EQUIV.keys()):
            if tp >= k:
                matched = EJE_TP_GOLD_EQUIV[k]
        gold_equiv += matched
    if gold and char is not None and hasattr(char, "db"):
        cur_gold = int(getattr(char.db, "gold", 0) or 0)
        if cur_gold < int(gold):
            return {"ok": False, "before": before, "after": before, "message": "You do not have that much gold."}
        char.db.gold = cur_gold - int(gold)
    after = eje_tax_after_gold(before, gold_equiv)
    if char is not None and hasattr(char, "db"):
        char.db.reinc_tax = after
    return {
        "ok": True,
        "before": before,
        "after": after,
        "gold_equiv": gold_equiv,
        "message": "Eje accepts your offering. Your reincarnation tax drops from %.2f%% to %.2f%%." % (before * 100.0, after * 100.0),
    }
PRACTICE_CHANCE = 0.08
TRAIN_STEP = 5
TRAIN_GROWTH = 1.48  # legacy, kept for reference; the curve is STEP_COST_CURVE below.

# Sebastian 29 Dec 12:47 to 12:51: train attack starts at 500 XP, +37% per 5%
# step to 50% (~30k total), then +32% per step: maxing a first (alpha) guild
# skill costs ~558k XP. Abilities from later (highbie) guilds cost
# HIGHBIE_TRAIN_MULT times more, so they take millions to max. Costs are for a
# base-28 ability (attack); others scale by sqrt(base / 28).
HIGHBIE_TRAIN_MULT = 5.0
_CURVE_REF_BASE = 28.0
_STEP_COSTS_AT_28 = (
    500, 685, 940, 1285, 1760, 2415, 3305, 4530, 6205, 8500,
    11220, 14810, 19550, 25810, 34065, 44965, 59355, 78350, 103425, 136520,
)
STEP_COST_CURVE = tuple(float(c) for c in _STEP_COSTS_AT_28)

# Canonical Wildchild guild base XP costs derived from the offline archives in
# /workspace/reddragon/reference/_deep/text/gen_actions.html.txt (Training Cost
# Multiplier chart) and /workspace/reddragon/reference/iom_log_20261227_guild_menu.txt
# (Abjurer Hall live step costs: light=199, darkness=187, magic dart=221,
# ceremony=314, magic blast=332, mind sponge=442, essence eye/magical economy/
# honor of the gods=534 at the 10%->15% step).
#
# Each entry below is the exact step-0 base XP cost (0% -> 5%) on HOLM's 5%
# steep curve (TRAIN_GROWTH = 1.48 across 20 steps to 100%).
WILDCHILD_TRAINING_MULTIPLIERS = (
    0, 1, 2, 4, 7, 13, 24, 42, 70, 114, 180,
    277, 416, 610, 877, 1237, 1716, 2344, 3157, 4198,
)

# Direct Wildchild canonical ability base XP costs (mapped from IoM equivalents).
WILDCHILD_BASE_XP = {
    # Core combat & survival fundamentals (IoM Warrior / Alpha fundamentals)
    "attack": 28,
    "dodge": 30,
    "parry": 32,
    "unarmed strike": 46,
    "mace mastery": 48,
    "staff mastery": 48,
    "cleave": 52,
    "backstab": 54,
    "focus breath": 44,
    "troupe stance": 44,
    "feral claw": 46,
    "willow roots": 44,
    # Core Abjurer / Evoker / Cleric spells (anchored to iom_log_20261227_guild_menu.txt)
    "arcane light": 24,      # IoM 'light' (199 at 10->15%)
    "spark": 27,             # IoM 'magic dart' (221 at 10->15%)
    "minor heal": 28,        # IoM 'cure light wounds'
    "sanctify": 38,          # IoM 'ceremony' (314 at 10->15%)
    "warding veil": 42,      # IoM 'lesser magical shield'
    "siphon life": 46,       # IoM 'drain life'
    "earthen touch": 42,     # IoM 'earth touch'
    "clairvoyance": 48,      # IoM 'essence eye' minor
    "dusk brand": 48,        # IoM 'darkness' / inquisitor brand
    "cinder armor": 46,      # IoM 'lesser fire shield'
    "mind rend": 54,         # IoM 'mind sponge' (442 at 10->15%)
    "spellcraft": 65,        # IoM 'casting' / 'magical economy' (534 at 10->15%)
    # Mid-tier guild arts (IoM Alpha mid-high unlocks, guild lvl 10-19)
    "fire wave": 72,         # IoM 'magic blast' / 'fireball'
    # Level 15 guild area attacks
    "steel tempest": 85,
    "shockwave palm": 85,
    "briar storm": 85,
    "maelstrom": 85,
    "earthshaker": 85,
    "primal roar": 85,
    "arcane nova": 85,
    "meteor shower": 85,
    "runic nova": 85,
    "consecrated wave": 85,
    "radiant burst": 85,
    "bone storm": 85,
    "dusk tempest": 85,
    "psychic wave": 85,
    "dazzling crescendo": 85,
    "fan of knives": 85,
    "lightning bolt": 76,
    "frost lance": 74,
    "radiant ward": 78,
    "iron stance": 76,
    "shadowstep": 78,
    "mirror barrier": 82,
    "stone skin": 76,
    "starlight bolt": 74,
    "sunder blow": 80,
    "war cry": 74,
    "tiger claw": 78,
    "flurry": 78,
    "whirlwind": 78,
    "iron palm": 80,
    "disrupt arcana": 84,
    "earthbind": 74,
    "magma boulder": 84,
    "mist shroud": 72,
    "prismatic bolt": 86,
    "force lance": 78,
    "corpse burst": 82,
    "bone ward": 76,
    "aetheric shield": 84,
    "mind lance": 82,
    "sunlit mend": 76,
    "cleanse spirit": 74,
    "soul flay": 84,
    "blood tithe": 80,
    "warsong": 74,
    "hymn of clarity": 76,
    "venom coat": 78,
    "honed eye": 82,
    "hurl boulder": 82,
    "call lightning": 86,
    "rending bite": 78,
    "beast shift": 86,
    "whirling boughs": 78,
    "ember infusion": 80,
    "storm infusion": 82,
    "crimson tide": 84,
    "silver ward": 80,
    "moon scrying": 76,
    "shocking grasp": 74,
    "squall": 76,
    "acid mist": 84,
    "thunderhead": 88,
    "find weakness": 95,     # High-level precision skill (unlocked above Level 1)
    "weakspot_sense": 95,
    # Capstone / Bravo guild arts (IoM Tier 2-3 capstones)
    "dawn judgment": 135,
    "chain tempest": 138,
    "chain lightning": 134,
    "blade dance": 132,
    "shield wall": 128,
    "wyrm palm": 136,
    "inner calm": 126,
    "runic shield": 130,
    "aether surge": 134,
    "grave rites": 132,
    "dream of titans": 140,
    "diffuse magic": 130,
    "anathema": 138,
    "iron penance": 132,
    "glory ballad": 128,
    "limber grace": 126,
    "throat strike": 134,
    "call tempest": 138,
    "wild harmony": 130,
    "caustic gale": 134,
    "predator instinct": 132,
    "pathfinder": 126,
    "starfall": 142,
    "umbral eclipse": 140,
    # HOLM-original freestanding guild skills (mapped to closest Wildchild tier):
    #   Traveler / Cartographer / Explorer basic utility -> Wildchild basic tier (24-30)
    "campfire": 24, "survey": 24, "forage": 24, "scavenge wood": 24,
    "sketch map": 26, "trail rations": 26, "cook": 26, "call beacon": 28,
    #   Trapper / Navigator mid utility -> Wildchild utility tier (42-50)
    "caltrops": 44, "tripwire": 44, "detect secret doors": 48,
    "herb gathering": 42, "navigation stone": 46, "disarm trap": 48,
    "read terrain": 44, "track": 46, "copy map": 42, "sell map": 42,
    #   Portal / Sentry / Advanced freestanding -> Wildchild mid-high tier (76-88)
    "blade sentinel": 82, "wake of fire": 84, "cloak of shadows": 82,
    "burst of speed": 80, "shimmering portal": 86, "guild portal": 86,
    "teleport": 88, "word of recall": 78, "sense shift": 76,
    "counter navigate": 80, "send scout": 76, "chart island": 78,
    "weather endurance": 76,
    #   Capstone freestanding -> Wildchild capstone tier (128-136)
    "lightning sentry": 130, "death sentry": 134, "remote trigger": 128,
    "summon": 136, "party summon": 138, "read tidal rift": 132,
}

# Kept as compatibility sets for any callers inspecting tier buckets.
TIER1_ABILITIES = {k for k, v in WILDCHILD_BASE_XP.items() if v <= 34}
TIER2_ABILITIES = {k for k, v in WILDCHILD_BASE_XP.items() if 35 <= v <= 68}
TIER3_ABILITIES = {k for k, v in WILDCHILD_BASE_XP.items() if 69 <= v <= 105}
TIER4_ABILITIES = {k for k, v in WILDCHILD_BASE_XP.items() if v > 105}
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
    hits = [k for k in SKILLS if isinstance(k, str) and k.startswith(text)]
    if len(hits) == 1:
        return hits[0]
    return None


def find_class(name):
    return G.resolve_guild(name)


# ------------------------------------------------------------ state
def ensure(char):
    cur = char.db.char_class
    if G.guild_display_name(cur) != cur or (
        cur in ("Dawnweaver", "cleric") and not char.db.dawnweaver_staff_migrated
    ):
        from world.guild_rename import migrate_character

        migrate_character(char)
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
        if key == "quick chant":
            try:
                raw = max(100, min(G.QUICK_CHANT_MAX, int(char.db.mastery.get(key, 100) or 100)))
            except Exception:
                raw = 100
        else:
            raw = 100
    else:
        try:
            limit = G.QUICK_CHANT_MAX if key == "quick chant" else 100
            stored = int(char.db.mastery.get(key, 0) or 0)
            if key != "quick chant" and stored > limit:
                # Overcap mastery trained past 100% (world.overcap_play).
                limit = stored
            raw = max(0, min(limit, stored))
        except Exception:
            raw = 0
    try:
        from world import global_events

        return int(global_events.effective_skill_mastery(char, key, raw))
    except Exception:
        return raw


def freestanding_guild(char):
    fg = getattr(char.db, "freestanding_guild", None)
    if fg and fg in G.FREESTANDING_GUILD_ORDER:
        return fg
    return None


def class_skills(char):
    cls = char_class(char)
    if cls == "Adventurer":
        return list(CLASSES["Adventurer"]["skills"])
    try:
        from world import guild_menu as GM

        gl = max(1, int(getattr(char.db, "guild_level", 1) or 1))
        adv_l = max(1, int(getattr(char.db, "level", 1) or 1))
        eff = max(gl, adv_l)
        return [ab for ab, lvl in GM.guild_abilities(cls) if lvl <= gl or (lvl >= 15 and eff >= lvl)]
    except Exception:
        return list(CLASSES[cls]["skills"])


def freestanding_skills(char):
    fg = freestanding_guild(char)
    if not fg:
        return []
    try:
        from world import guild_menu as GM

        gl = GM.guild_level_of(char, fg)
        if gl <= 0:
            return []
        return [ab for ab, lvl in GM.guild_abilities(fg) if lvl <= gl]
    except Exception:
        return list(CLASSES[fg]["skills"])


def available(char):
    """Skills and spells the character may use: guild skills, freestanding skills, Prestige Legacies, quest, item, and unique relics."""
    out = class_skills(char)
    # Everyone knows the basic attack skill, guild or not.
    if "attack" not in out:
        out.insert(0, "attack")
    mage_branch = ()
    try:
        from world import mage_guild

        mage_branch = mage_guild.known_branch_abilities(char)
    except Exception:
        mage_branch = ()
    for extra in (freestanding_skills(char), legacies(char), G.quest_abilities(char), G.item_abilities(char), G.unique_abilities(char), mage_branch):
        for k in extra:
            if k not in out:
                out.append(k)
    if "quick chant" in out and "quick chant" not in legacies(char):
        if int(getattr(char.db, "level", 1) or 1) < G.QUICK_CHANT_LEVEL:
            out.remove("quick chant")
    from world import lava_golem
    if lava_golem.SPELL in out or char.db.char_class in ("Stormbinder", "Elemental") or \
            (char.db.sub_guild_levels and "lava_mage" in char.db.sub_guild_levels):
        if lava_golem.eligible(char):
            if lava_golem.SPELL not in out:
                out = list(out) + [lava_golem.SPELL]
        elif lava_golem.SPELL in out:
            out = [k for k in out if k != lava_golem.SPELL]
    elif char.db.main_guilds and ("Stormbinder" in char.db.main_guilds or "Elemental" in char.db.main_guilds):
        if lava_golem.eligible(char) and lava_golem.SPELL not in out:
            out = list(out) + [lava_golem.SPELL]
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


def ability_base_xp(ability=None):
    """Return the canonical Wildchild base XP cost for the first 5% step (0% -> 5%)."""
    k = str(ability or "").strip().lower()
    if k in WILDCHILD_BASE_XP:
        return WILDCHILD_BASE_XP[k]
    k_sp = k.replace("_", " ")
    if k_sp in WILDCHILD_BASE_XP:
        return WILDCHILD_BASE_XP[k_sp]
    spec = SKILLS.get(k) or SKILLS.get(k_sp) or {}
    if spec.get("kind") == "spell":
        return 65
    return 44


def step_cost_5pct(pct, ability=None, char=None):
    """XP cost for one 5% mastery step starting at pct (0, 5, 10, ..., 95).

    Applies both INT training modifier and canonical DaranMadrox racial skill
    or spell learning cost percentages (e.g. Human 80%/80%, Giant 100%/160%).
    """
    k = max(0, min(19, int(pct) // 5))
    base = int(round(STEP_COST_CURVE[k] * (max(1.0, float(ability_base_xp(ability))) / _CURVE_REF_BASE) ** 0.5))
    if char is not None and ability:
        try:
            if not is_use_trained(char, normalize(ability)):
                base = int(round(base * HIGHBIE_TRAIN_MULT))
        except Exception:
            pass
    if char is not None:
        try:
            from world import stat_engine

            base = stat_engine.training_cost(char, base)
        except Exception:
            pass
        try:
            from world import races

            spec = SKILLS.get(normalize(ability), {}) if ability else {}
            kind = spec.get("kind", "skill")
            mult = races.racial_learning_multiplier(char, kind=kind)
            base = int(round(base * mult))
        except Exception:
            pass
        if ability:
            from world.guild_lineup import skill_cost_mult

            base = int(round(base * skill_cost_mult(char, ability)))
    return max(1, base)


def step_cost(pct, ability=None, char=None):
    """Approximate XP cost for 1% mastery inside the 5% bracket containing pct."""
    return max(1, int(round(step_cost_5pct(pct, ability=ability, char=char) / 5.0)))


def cost_between(a, b, ability=None, char=None):
    """Total XP cost to train from mastery a% to b% on the 5% steep curve."""
    limit = G.QUICK_CHANT_MAX if ability == "quick chant" else 100
    a = max(0, min(limit, int(a)))
    b = max(a, min(limit, int(b)))
    if a >= b:
        return 0
    total = 0
    cur = a
    while cur < b:
        bracket_end = min(b, ((cur // 5) + 1) * 5)
        span = bracket_end - cur
        block = step_cost_5pct(cur, ability=ability, char=char)
        if span == 5:
            total += block
        else:
            total += max(1, int(round(block * (span / 5.0))))
        cur = bracket_end
    if char is not None and total > 0:
        try:
            from world.guild_lineup import xp_mult
            m = xp_mult(char)
            if m != 1.0:
                total = max(1, int(round(total * m)))
        except Exception:
            pass
    return total


def full_cost(ability=None, char=None):
    return cost_between(0, 100, ability=ability, char=char)


# ------------------------------------------------------------ practice
COMBAT_PASSIVE_CAP = 50
GOLD_TRAINING_THRESHOLD = 75

_COMBAT_SKILL_KEYWORDS = (
    "attack", "dodge", "parry", "cleave", "riposte", "double hit", "multi hit",
    "dual wield", "unarmed", "martial", "sword", "axe", "mace", "dagger",
    "spear", "bow", "staff", "wand", "shield", "bash", "kick", "backstab", "brawl",
    "melee", "stance", "weapon", "limber grace", "troupe stance", "inner calm",
    "pathfinder", "strike", "blade", "bludgeon", "polearm",
    "flurry", "whirlwind",
)


def is_combat_skill(key):
    """Return True if key is a fighting/combat skill capped at 50% passive gain."""
    low = str(key or "").strip().lower().replace("_", " ")
    if not low:
        return False
    return any(kw in low for kw in _COMBAT_SKILL_KEYWORDS)


def training_gold_cost(a, b, ability=None, char=None):
    """Gold required to train from a% to b%. With a character, tuition scales with level.

    Levels 1 to 4 pay nothing up to 75%. Advanced training above 75% costs more.
    """
    a = max(0, min(G.QUICK_CHANT_MAX, int(a)))
    b = max(a, min(G.QUICK_CHANT_MAX, int(b)))
    tuition = 0
    if char is not None:
        from world.economy_balance import curve
        tuition = int(round(curve("tuition", char.db.level or 1)))
    total = 0
    for pct in range(a + 1, b + 1):
        if pct <= GOLD_TRAINING_THRESHOLD:
            total += tuition
        else:
            # Base: 76% -> 10 gold, 80% -> 26 gold, 90% -> 66 gold, 100% -> 106 gold per 1%
            total += 10 + (pct - (GOLD_TRAINING_THRESHOLD + 1)) * 4 + tuition
    return total


def practice_uses_needed(pct):
    """Uses (or kills) needed for the next +1%: 10, 20, 30, 40 and so on."""
    return 10 * (max(0, int(pct)) + 1)


def practice_kill(char, key="attack"):
    """Count one kill toward the use-based gain of a combat skill."""
    return practice(char, key, counted=True)


def alpha_guild(char):
    """The character's first main guild, even after joining a second one."""
    cls = char_class(char)
    if cls == "Adventurer":
        return cls
    stored = list(getattr(char.db, "main_guilds", None) or [])
    if (
        len(stored) >= 2 and cls in stored and stored[0] in CLASSES
        and stored[0] != "Adventurer" and not G.is_freestanding(stored[0])
    ):
        return stored[0]
    return cls


def is_use_trained(char, key):
    """True for abilities usable before taking a secondary guild.

    Secondary guild abilities (freestanding guilds, subguilds and later main
    trees) only rise through trainer training, unless the first guild also
    teaches the same ability.
    """
    if key == "attack":
        return True
    alpha = alpha_guild(char)
    if key in list((CLASSES.get(alpha) or {}).get("skills") or []):
        return True
    spec = SKILLS.get(key) or {}
    if spec.get("origin") in ("quest", "item", "unique"):
        return True
    # Travelers' Guild skills gain from use like alpha guild skills.
    try:
        from world import traveler_guild as TG

        if key in TG.SKILL_LEVELS and TG.is_member(char):
            return True
    except Exception:
        pass
    return False


def alpha_knows(char, key):
    """Is the ability unlocked and use-trained for this character?"""
    if key not in SKILLS:
        return False
    cls = char_class(char)
    alpha = alpha_guild(char)
    if alpha != cls and key in list((CLASSES.get(alpha) or {}).get("skills") or []):
        try:
            from world import guild_menu as GM

            if dict(GM.guild_abilities(alpha)).get(key, 99) <= GM.guild_level_of(char, alpha):
                return True
        except Exception:
            pass
    return knows(char, key) and is_use_trained(char, key)


def practice(char, key, chance=PRACTICE_CHANCE, counted=False):
    """Raise a used ability by +1% on counted use.

    The first +1% needs 10 uses, the next +1% 20 uses, then 30, 40 and so on,
    capped at COMBAT_PASSIVE_CAP (50%). Above that only trainer training
    raises it. Secondary guild abilities do not gain from use.
    """
    try:
        if not alpha_knows(char, key):
            return False
        cur = mastery(char, key)
        if key in legacies(char):
            return False
        if cur >= COMBAT_PASSIVE_CAP:
            return False
        uses = dict(char.db.practice_uses or {})
        n = int(uses.get(key, 0) or 0) + 1
        if n < practice_uses_needed(cur):
            uses[key] = n
            char.db.practice_uses = uses
            return False
        uses[key] = 0
        char.db.practice_uses = uses
        m = dict(char.db.mastery)
        m[key] = cur + 1
        char.db.mastery = m
        char.msg("Through practice, your %s mastery rises to %d%%." % (key, cur + 1))
        return True
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return False


MELEE_PASSIVES = ("honed eye", "predator instinct", "pathfinder")
DEFENSE_PASSIVES = ("parry", "iron stance", "troupe stance", "limber grace", "inner calm")


def practice_passives(char, candidates):
    """Count one use for each unlocked first-guild passive among candidates."""
    try:
        alpha = alpha_guild(char)
        owned = set((CLASSES.get(alpha) or {}).get("skills") or [])
    except Exception:
        return
    for key in candidates:
        if key in owned:
            practice(char, key)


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


def wields_staff(char):
    from world.guild_weapons import is_family

    return any(o.db.wielded and is_family(o, "staff") for o in char.contents)


def melee_damage_mult(char):
    """Damage multiplier from attack, mace mastery, unarmed strike, and predator instinct.

    Scales gently at low character levels so a Level 1 adventurer with maxed
    'attack' does not burst absurd crits; reaches full strength by Level 6.
    """
    level = max(1, int(getattr(getattr(char, "db", None), "level", 1) or 1))
    lvl_scale = min(1.0, 0.35 + 0.13 * (level - 1))
    mult = 1.0 + (0.18 * lvl_scale) * _m(char, "attack") / 100.0
    mm = _m(char, "mace mastery")
    if mm:
        mult += ((0.30 if wields_blunt(char) else 0.20) * lvl_scale) * mm / 100.0
    sm = _m(char, "staff mastery")
    if sm:
        mult += ((0.30 if wields_staff(char) else 0.20) * lvl_scale) * sm / 100.0
    mult += (0.28 * lvl_scale) * _m(char, "unarmed strike") / 100.0
    mult += (0.18 * lvl_scale) * _m(char, "predator instinct") / 100.0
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
        + 0.18 * _m(char, "inner calm") / 100.0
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


def spellcraft_damage_mult(char, ability=None):
    bonus = max(
        0.15 * _m(char, "spellcraft") / 100.0,
        0.12 * _m(char, "wild harmony") / 100.0,
        0.12 * _m(char, "sanctify") / 100.0,
        0.12 * _m(char, "willow roots") / 100.0,
        0.12 * _m(char, "earthen touch") / 100.0,
        0.12 * _m(char, "feral claw") / 100.0,
        0.12 * _m(char, "troupe stance") / 100.0,
    )
    # Do not cap spell scaling at 100%: mastery above 100% continues to scale spell power.
    overcap_bonus = 0.0
    if ability:
        m_ab = _m(char, ability)
        if m_ab > 100:
            overcap_bonus = ((m_ab - 100) / 100.0) * 0.45
    return 1.0 + bonus + overcap_bonus


def spell_power_mult(char, key):
    """Spell power from the spell's own mastery (up to +50%) and spellcraft (up to +30%)."""
    return (1.0 + 0.50 * _m(char, key) / 100.0) * spellcraft_damage_mult(char, key)


# Sebastian 30 Dec: offensive spells hit much harder, so they cost more SP.
# SP management becomes the caster limiter: a few fast kills, then a rest.
OFFENSIVE_SPELL_STYLES = ("attack", "drain", "aoe")
# Offensive spells cost about this share of the caster's SP pool per cast,
# so a full bar is worth about 8 nukes at every level: 3 to 5 farm kills
# (2 casts each) or about 2 swamp kills (4 to 5 casts each).
OFFENSIVE_COST_POOL_SHARE = 0.10
OFFENSIVE_COST_MIN_MULT = 0.8
OFFENSIVE_COST_MAX_MULT = 1.8


def offensive_cost_mult(key, char=None):
    try:
        from world import spells

        spec = spells.SPELLS.get(key) or {}
        if spec.get("kind") not in OFFENSIVE_SPELL_STYLES:
            return 1.0
        if char is None:
            return 1.0
        base = max(1, int(spec.get("cost", 6) or 6))
        level = int(getattr(char.db, "level", 1) or 1)
        # Cost follows the base pool curve, not the deeper party-zone pool,
        # so the extra SP from level 13 on buys more casts.
        pool = spells.BASE_MAX_SP + spells.SP_PER_LEVEL * (level - 1)
        want = pool * OFFENSIVE_COST_POOL_SHARE * (base / 10.0) ** 0.5
        mult = want / base
        return max(OFFENSIVE_COST_MIN_MULT, min(OFFENSIVE_COST_MAX_MULT, mult))
    except Exception:
        return 1.0


def spell_cost(char, key, base):
    """Spell point cost after spellcraft efficiency (up to 30% cheaper), minimum 1."""
    if key == "lava golem":
        from world import lava_golem
        return lava_golem.cost(char)
    discount = 0.30 * _m(char, "spellcraft") / 100.0
    cost = max(1, int(round(int(base) * offensive_cost_mult(key, char) * (1.0 - discount))))
    try:
        from world import caster_niches

        cost = max(1, int(round(cost * caster_niches.spell_cost_mult(char, key))))
    except Exception:
        pass
    try:
        from world import caster_niches

        if caster_niches._is_offensive_spell(key):
            cost = max(1, int(round(cost * caster_niches.midgame_caster_sp(char)[0])))
    except Exception:
        pass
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
    if key == "quick chant":
        return G.QUICK_CHANT_MAX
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
    """Mobile-first <= 36-col list of SKILLS ONLY (no spells)."""
    ensure(char)
    cls = char_class(char)
    gl = max(1, int(getattr(char.db, "guild_level", 1) or 1)) if cls != "Adventurer" else 0
    rule = "-" * 36
    if gl:
        hdr = "|wSkills|n (%s GL %d)" % (cls, gl)
    else:
        hdr = "|wSkills|n (%s)" % cls
    lines = [hdr[:44], rule, "%-28s %7s" % ("Skill", "Mastery"), rule]
    shown = available(char)
    legs = set(legacies(char))
    skill_keys = [k for k in SKILL_ORDER if k in shown and SKILLS[k]["kind"] == "skill"]
    if skill_keys:
        for key in skill_keys:
            pct = mastery(char, key)
            tag = "%d%%*" % pct if key in legs else "%d%%" % pct
            lines.append("%-28s %7s" % (key[:28], tag))
    else:
        lines.append("No skills unlocked yet.")
    lines.append(rule)
    xp = int(getattr(char.db, "xp", 0) or 0)
    lines.append("Unspent XP: %d" % xp)
    if legs:
        lines.append("(* = Prestige Legacy)")
    lines.append("Use: spells | list skills")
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
