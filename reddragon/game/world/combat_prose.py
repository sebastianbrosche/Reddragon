"""
Short combat names and weapon-aware tiered combat prose for HOLM (Wave G).

Keeps combat rounds ultra-short and scannable on a 38-column phone screen:
- Short combat nouns ('rat', 'goblin', 'spider', 'mage') instead of full reborn titles.
- Distinct 8 to 10 verb tables per damage tier for Unarmed, Bladed, Blunt, and Piercing.
- Quirky, snarky misses (damage 0) so every round is fun to read.
- Subtle diegetic vulnerability hints on strong hits (damage >= 10 or weakness match).
"""

import random
import re

_ARTICLES = ("a ", "an ", "the ")

_STRIP_ADJECTIVES = {
    "reborn", "undead", "seasoned", "hardened", "experienced", "veteran",
    "battle-scarred", "grizzled", "relentless", "dreaded", "brown", "gray",
    "grey", "black", "white", "red", "green", "pale", "dark", "giant",
    "small", "large", "huge", "tiny", "feral", "wild", "sewer", "alley",
    "street", "dock", "cave", "forest", "rabid", "mangy", "plague", "blood",
    "young", "old", "elder", "rotting", "skeletal", "shadow", "mire", "swamp",
    "city", "town", "stray", "hungry", "vicious", "angry", "crazed",
}

# 8 to 10 distinct verbs per (weapon_category, damage_tier).
# Tier 1: dmg == 1
# Tier 2: dmg == 2
# Tier 3: dmg 3..5
# Tier 4: dmg 6..10
# Tier 5: dmg 11..19
# Tier 6: dmg 20..34
# Tier 7: dmg >= 35
PLAYER_VERBS = {
    "unarmed": {
        1: ["poke", "slap", "pinch", "nudge", "tap", "flick", "prod", "smack", "pat"],
        2: ["elbow", "tackle", "grab", "squeeze", "sucker punch", "headbutt", "low-kick", "trip", "clip"],
        3: ["punch", "kick", "jab", "sock", "thump", "claw", "stomp", "backhand", "chop"],
        4: ["wallop", "pummel", "uppercut", "roundhouse", "slam", "crunch", "batter", "maul", "hammer"],
        5: ["karate-punch", "shatter", "crushing-kick", "suplex", "pulverize", "wreck", "pile-drive", "thunder-clap"],
        6: ["obliterate", "devastate", "bone-break", "catapult", "ruin", "demolish", "mangle", "ravage"],
        7: ["annihilate", "atomize", "vaporize", "unmake", "flatten", "launch skyward", "erase", "splatter"],
    },
    "bladed": {
        1: ["nick", "graze", "scratch", "prick", "score", "clip", "tickle with steel", "feather-cut", "skim"],
        2: ["slice", "cut", "slash", "jab", "carve", "rake", "gash", "open", "pare"],
        3: ["hack", "hew", "cleave", "lacerate", "rend", "whittle", "shear", "fillet", "rip"],
        4: ["carve a deep cut into", "maim", "hack apart", "deep-slice", "sunder", "butcher", "slash open", "split"],
        5: ["savage", "bisect", "dissect", "flay", "crimson-cleave", "savagely rend", "reap", "slaughter"],
        6: ["decimate", "sever", "dismember", "ruinously cleave", "unseam", "shred", "hew through", "ravage"],
        7: ["annihilate", "mince", "turn to ribbons", "unmake with steel", "obliterate", "erase", "sunder apart", "reap clean"],
    },
    "blunt": {
        1: ["bump", "tap", "bonk", "bruise", "thump", "rap", "knock", "jar", "boop"],
        2: ["whack", "clout", "thwack", "club", "bash", "wallop", "crack", "smack", "cudgel"],
        3: ["bludgeon", "hammer", "pummel", "pound", "batter", "clobber", "slam", "dent", "bop"],
        4: ["crush", "crunch", "pulverize", "flatten", "batter down", "mangle", "splinter", "wreck"],
        5: ["shatter", "demolish", "pancake", "bone-crush", "ruin", "thunder-slam", "squash", "break"],
        6: ["obliterate", "devastate", "cataclysmically bash", "powderize", "annihilate", "maul flat", "splatter", "crater"],
        7: ["vaporize", "unmake", "reduce to dust", "flatten into paste", "erase", "atomize", "turn to pulp", "smash to atoms"],
    },
    "piercing": {
        1: ["poke", "prick", "graze", "prod", "nick", "jab", "sting", "scratch", "needle"],
        2: ["skewer", "thrust into", "lunge at", "pierce", "impale", "stab", "drive into", "lance", "spike"],
        3: ["perforate", "bore into", "run through", "harpoon", "goad", "puncture", "drill", "pin"],
        4: ["transfix", "gore", "spit", "ram through", "deep-stab", "pierce deep into", "lance deep into", "rive"],
        5: ["impale deeply", "shish-kebab", "skewer clean", "impale cleanly", "punch clean through", "ruin", "devastate", "core"],
        6: ["obliterate", "shred through", "annihilate", "lance apart", "catapult on steel", "unseam", "mangle", "slaughter"],
        7: ["unmake", "atomize", "vaporize", "erase", "turn to swiss cheese", "obliterate clean", "decimate", "end"],
    },
}

# Quirky, snarky misses: (second_person_template, third_person_template)
# Templates use {A} for attacker and {D} for short defender name.
QUIRKY_MISSES = [
    ("You stumble past {D}.", "{A} stumbles past {D}."),
    ("You fumble your swing at {D}.", "{A} fumbles a swing at {D}."),
    ("You caress {D} by mistake.", "{A} caresses {D} by mistake."),
    ("You stroke {D}, confusing it.", "{A} strokes {D}, confusing it."),
    ("You swing and hit empty air.", "{A} swings and hits empty air."),
    ("You whiff. {D} looks unimpressed.", "{A} whiffs at {D}."),
    ("You trip and miss {D}.", "{A} trips and misses {D}."),
    ("You poke the air beside {D}.", "{A} pokes the air beside {D}."),
    ("You pat {D} by mistake.", "{A} pats {D} by mistake."),
    ("You lunge at {D}'s shadow.", "{A} lunges at {D}'s shadow."),
    ("You blink and lose track of {D}.", "{A} blinks and misses {D}."),
    ("You high-five {D} by mistake.", "{A} high-fives {D} by mistake."),
]

MONSTER_MISSES = [
    ("{A} stumbles and misses you.", "{A} stumbles and misses {D}."),
    ("{A} lunges past you.", "{A} lunges past {D}."),
    ("{A} slips and whiffs.", "{A} slips and whiffs at {D}."),
    ("{A} snaps at empty air.", "{A} snaps at empty air."),
]

_BLUNT_WORDS = ("club", "mace", "hammer", "cudgel", "flail", "maul", "morningstar", "baton", "blackjack", "bat", "fist")
_PIERCING_WORDS = ("spear", "staff", "lance", "pike", "halberd", "rapier", "estoc", "trident", "javelin", "needle", "stiletto", "bow", "crossbow", "wand")
_BLADED_WORDS = ("sword", "dagger", "axe", "blade", "knife", "scimitar", "katana", "cleaver", "cutlass", "sabre", "saber", "dirk", "falchion", "claymore", "longsword", "shortsword")


def short_combat_name(target):
    """
    Return an ultra-short combat noun for a monster (e.g. 'rat', 'goblin', 'spider', 'mage').

    Full reborn/tier titles stay in 'look' and 'consider', never in combat rounds.
    """
    if target is None:
        return "foe"
    try:
        explicit = getattr(target.db, "combat_name", None)
        if explicit:
            return str(explicit).strip()
    except Exception:
        pass
    try:
        if target.attributes.get("proper_name"):
            raw = str(getattr(target.db, "short_name", None) or target.key or "foe").strip()
            return raw.split()[0] if raw else "foe"
    except Exception:
        pass
    raw = ""
    try:
        raw = str(getattr(target.db, "short_name", None) or target.key or "foe").strip()
    except Exception:
        raw = str(getattr(target, "key", "foe") or "foe").strip()
    low = raw.lower()
    for art in _ARTICLES:
        if low.startswith(art):
            raw = raw[len(art):].strip()
            low = raw.lower()
            break
    tokens = [t for t in re.split(r"\s+", raw) if t]
    if not tokens:
        return "foe"
    # Keep the last non-adjective core noun; fallback to final word.
    core = [t for t in tokens if t.lower().strip(",.") not in _STRIP_ADJECTIVES]
    if core:
        return core[-1].lower()
    return tokens[-1].lower()




def short_attack_name(target):
    """Return crisp attack-opener name: rank + base species (e.g. 'seasoned slime', 'rat').

    Full descriptive names stay on 'look' and 'consider'.
    """
    if target is None:
        return "foe"
    try:
        if target.attributes.get("proper_name"):
            return str(getattr(target.db, "short_name", None) or target.key or "foe").strip()
    except Exception:
        pass
    species = short_combat_name(target)
    try:
        from typeclasses.monsters import tier_word
        lvl = int(getattr(getattr(target, "db", None), "level", 1) or 1)
        rank = tier_word(lvl)
        if rank:
            return "%s %s" % (rank, species)
    except Exception:
        pass
    return species


def weapon_category(char):
    """Return 'unarmed', 'bladed', 'blunt', or 'piercing' based on wielded weapon."""
    if char is None:
        return "unarmed"
    wielded = None
    try:
        for obj in char.contents:
            if getattr(obj.db, "wielded", False):
                wielded = obj
                break
    except Exception:
        wielded = None
    if wielded is None:
        return "unarmed"
    wtype = ""
    dtype = ""
    key = ""
    try:
        wtype = str(getattr(wielded.db, "weapon_type", "") or "").lower()
        dtype = str(getattr(wielded.db, "damage_type", "") or "").lower()
        key = str(getattr(wielded, "key", "") or "").lower()
    except Exception:
        pass
    blob = " ".join((wtype, dtype, key))
    if any(w in blob for w in ("pierce", "piercing", "thrust", "staff")) or any(w in blob for w in _PIERCING_WORDS):
        return "piercing"
    if any(w in blob for w in ("blunt", "crush", "bash", "smash")) or any(w in blob for w in _BLUNT_WORDS):
        return "blunt"
    if any(w in blob for w in ("slash", "blade", "cut", "edge")) or any(w in blob for w in _BLADED_WORDS):
        return "bladed"
    return "bladed"


def damage_tier(amount):
    """Map integer damage to prose tier 1..7."""
    dmg = int(amount or 0)
    if dmg <= 1:
        return 1
    if dmg == 2:
        return 2
    if dmg <= 5:
        return 3
    if dmg <= 10:
        return 4
    if dmg <= 19:
        return 5
    if dmg <= 34:
        return 6
    return 7


def pick_player_verb(char, amount, rng=None, category=None):
    """Pick a weapon-aware verb for the player's damage tier."""
    rng = rng or random
    cat = category or weapon_category(char)
    tier = damage_tier(amount)
    pool = PLAYER_VERBS.get(cat, PLAYER_VERBS["unarmed"]).get(tier, PLAYER_VERBS["unarmed"][1])
    return rng.choice(pool)



# Verbs that name one specific body part. They must never be paired with a
# random body part ("You hamstring rat in the neck.").
BODY_PART_LOCKED_VERBS = (
    "hamstring", "gut", "decapitate", "behead", "kneecap", "eviscerate",
    "throat-slit", "slit throat", "disembowel", "scalp", "brain", "gut-slash",
    "gut-pierce", "heart-pierce", "viscera-slice", "shin-kick", "knee",
)

_PREPOSITIONS = ("into", "through", "at", "onto", "in", "to", "on")


def verb_has_preposition(verb):
    words = str(verb or "").lower().split()
    return any(w in _PREPOSITIONS for w in words)


def possessive(name):
    name = str(name or "foe")
    return name + ("'" if name.endswith("s") else "'s")


def format_hit_phrase(attacker_name, verb, defender_name, part):
    """
    Build '<attacker> <verb> <defender> in the <part>.' without double prepositions.

    Verbs that already carry a preposition ('carve a deep cut into', 'thrust into',
    'lunge at') use the possessive form instead: 'You carve a deep cut into goblin's head.'
    """
    verb = str(verb or "hit").strip()
    part = str(part or "body").strip()
    if verb_has_preposition(verb):
        return "%s %s %s %s." % (attacker_name, verb, possessive(defender_name), part)
    return "%s %s %s in the %s." % (attacker_name, verb, defender_name, part)

def third_person_verb(verb):
    """Convert a 2nd-person verb phrase into 3rd-person singular for room observers."""
    v = str(verb or "hit").strip()
    if not v:
        return "hits"
    parts = v.split(" ", 1)
    head = parts[0]
    tail = (" " + parts[1]) if len(parts) > 1 else ""
    if head.endswith(("sh", "ch", "x", "z", "s", "o")):
        head3 = head + "es"
    elif head.endswith("y") and len(head) > 1 and head[-2] not in "aeiou":
        head3 = head[:-1] + "ies"
    else:
        head3 = head + "s"
    return head3 + tail


def vulnerability_hint(target, amount, category="unarmed", part="ribs", rng=None, force=False):
    """
    Return a subtle diegetic vulnerability hint on strong hits (dmg >= 10 or weakness match).
    """
    rng = rng or random
    dmg = int(amount or 0)
    if not force and dmg < 10:
        return ""
    if not force and rng.random() > 0.55:
        return ""
    blob = ""
    try:
        blob = " ".join([
            str(getattr(target, "key", "") or ""),
            str(getattr(target.db, "short_name", "") or ""),
            str(getattr(target.db, "species", "") or ""),
        ]).lower()
    except Exception:
        pass
    if any(k in blob for k in ("skeleton", "skeletal", "bone", "lich", "undead", "wight")):
        if category == "blunt":
            return "Blunt force rattles its brittle bones twice as hard."
        return "Its dry bones shudder; heavy blunt force would shatter it."
    if any(k in blob for k in ("spider", "cockroach", "beetle", "crab", "scorpion", "carapace")):
        if category in ("bladed", "piercing"):
            return "Steel bites deep into the soft carapace seam, drawing a sharp hiss."
        return "You hear its carapace buckle along a thin joint."
    if any(k in blob for k in ("mage", "wizard", "warlock", "sorcerer", "acolyte", "cultist", "witch")):
        return "You hear a deep crack in its %s." % (part or "ribs")
    if any(k in blob for k in ("slime", "ooze", "jelly")):
        return "Its gelatinous core ripples; fire or lightning would boil it fast."
    return "You hear a deep crack in its %s, hinting at a weak spot." % (part or "ribs")


def format_player_miss(target, attacker_name="You", rng=None):
    """Return (player_line, room_line) for a quirky player miss."""
    rng = rng or random
    short = short_combat_name(target)
    p_tmpl, r_tmpl = rng.choice(QUIRKY_MISSES)
    return p_tmpl.format(A="You", D=short), r_tmpl.format(A=attacker_name, D=short)


def format_monster_miss(target, defender_name="you", rng=None):
    """Return (player_line, room_line) for a monster miss."""
    rng = rng or random
    short_cap = short_combat_name(target).capitalize()
    p_tmpl, r_tmpl = rng.choice(MONSTER_MISSES)
    return p_tmpl.format(A=short_cap, D="you"), r_tmpl.format(A=short_cap, D=defender_name)
