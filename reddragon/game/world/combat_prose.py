"""
Short combat names and weapon-aware tiered combat prose for HOLM (Wave G+).

Keeps combat rounds ultra-short and scannable on a 36-column phone screen:
- Short combat nouns ('rat', 'goblin', 'spider', 'mage') instead of full reborn titles.
- Distinct 8 to 10 verb tables per damage tier for Unarmed, Bladed, Blunt, and Piercing.
- Deadpan, snarky misses (damage 0) with context-aware jabs for untrained / guildless players.
- Possessive vs 'in the' verb grammar ('You dissect rat\'s shoulder.' vs 'You stab rat in the flank.').
- Damage-scaled hit length (1-3 dmg <= 36 cols plain, 4-6 dmg <= 36 cols mix, 7+ dmg <= 72 cols max 2 rows).
- Weak-spot hints gated behind trained 'find weakness' (or 'weakspot_sense').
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
        1: ["nick", "graze", "scratch", "prick", "score", "clip", "feather-cut", "skim", "tag"],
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
        4: ["deep-stab", "skewering-thrust", "rivet", "impale clean", "lance through", "spike deep", "bore through", "punch through"],
        5: ["transfix", "shish-kebab", "core through", "deep-impale", "vital-pierce", "ruinously impale", "puncture deep", "skewer clean"],
        6: ["annihilate", "dissect", "unmake", "obliterate", "shred through", "pin to the earth", "savage", "rupture clean"],
        7: ["atomize", "vaporize", "erase from the map", "unmake completely", "turn to Swiss cheese", "obliterate clean", "unmake utterly", "skewer to dust"],
    },
}

# Deadpan snarky player misses (28+ lines). Every single tuple fits <= 36 columns
# when formatted with 'You'/'Kaelen' and 'goblin'. Zero em/en dashes.
QUIRKY_MISSES = [
    ("You caress {D}. ...Why?", "{A} caresses {D}. Awkward."),
    ("You pat {D}. Explain yourself.", "{A} gently pats {D}."),
    ("You fumble your attack. Pathetic.", "{A} fumbles at {D}. Pathetic."),
    ("You stumble past {D}. Go train.", "{A} stumbles past {D}."),
    ("Empty air. Join a guild, FFS.", "{A} swings at empty air."),
    ("Your blade hits air. Air wins.", "{A} hits air. Air wins."),
    ("Even {D} looks disappointed.", "Even {D} pities {A}."),
    ("You miss {D} by a wide margin.", "{A} misses {D} by a mile."),
    ("Not an attack. Just a greeting.", "{A} greets {D} instead."),
    ("You swing and hit empty air.", "{A} swings at empty air."),
    ("You whiff. {D} looks bored.", "{A} whiffs at {D}."),
    ("You trip and miss {D}.", "{A} trips and misses {D}."),
    ("You poke the air beside {D}.", "{A} pokes air beside {D}."),
    ("You pat {D} by mistake.", "{A} pats {D} by mistake."),
    ("You lunge at {D}'s shadow.", "{A} lunges at {D}'s shadow."),
    ("You blink and lose track of {D}.", "{A} blinks and misses {D}."),
    ("You high-five {D} by mistake.", "{A} high-fives {D}."),
    ("Bold strategy. Zero damage.", "{A} tries zero damage."),
    ("You threaten {D}'s general area.", "{A} threatens the air."),
    ("You miss {D}. Gravity sighs.", "{A} misses {D}. Sad."),
    ("That swing owed {D} an apology.", "{A}'s swing misses badly."),
    ("You strike where {D} was.", "{A} strikes where {D} was."),
    ("You wave at {D}. Menacingly.", "{A} waves at {D}."),
    ("A brave attempt at nothing.", "{A} attempts nothing."),
    ("You miss {D}. Do not tell mom.", "{A} misses {D} completely."),
    ("Your aim took the day off.", "{A}'s aim took the day off."),
    ("You swipe at {D} and fail.", "{A} swipes at {D} and fails."),
    ("You bruise the air near {D}.", "{A} bruises empty air."),
    ("Close, if close meant wrong.", "{A} misses {D} cleanly."),
]

# Crisp 2-line deadpan misses (every individual line <= 36 cols) rotated in by
# format_player_miss() alongside QUIRKY_MISSES.
EXTENDED_MISSES = [
    ("You gently pat {D}.\nPlease explain yourself.", "{A} gently pats {D}."),
    ("You miss {D}\nby a generous margin.", "{A} misses {D} by a mile."),
    ("That was not an attack.\nThat was a greeting.", "{A} greets {D} instead."),
]

LOW_ATTACK_MISSES = [
    ("You stumble past {D}.\nPlease go train.", "{A} stumbles past {D}."),
    ("You whiff at {D}.\nPlease go train.", "{A} whiffs at {D}."),
    ("You fumble your attack. Pathetic.", "{A} fumbles at {D}. Pathetic."),
]

NO_GUILD_MISSES = [
    ("You swing at empty air.\nJoin a guild, FFS.", "{A} swings at empty air."),
    ("Empty air. Join a guild, FFS.", "{A} swings at empty air."),
]

MONSTER_MISSES = [
    ("{A} stumbles and misses you.", "{A} stumbles and misses {D}."),
    ("{A} lunges past you.", "{A} lunges past {D}."),
    ("{A} slips and whiffs.", "{A} slips and whiffs at {D}."),
    ("{A} snaps at empty air.", "{A} snaps at empty air."),
    ("{A} swings wide and misses.", "{A} swings wide at {D}."),
]

_BLUNT_WORDS = ("club", "mace", "hammer", "cudgel", "flail", "maul", "morningstar", "baton", "blackjack", "bat", "fist")
_PIERCING_WORDS = ("spear", "staff", "lance", "pike", "halberd", "rapier", "estoc", "trident", "javelin", "needle", "stiletto", "bow", "crossbow", "wand")
_BLADED_WORDS = ("sword", "dagger", "axe", "blade", "knife", "scimitar", "katana", "cleaver", "cutlass", "sabre", "saber", "dirk", "falchion", "claymore", "longsword", "shortsword")

# Verbs where natural English requires '<verb> <target> in the <part>'.
# All other verbs (dissect, cleave, shred, mangle, maul, crush, rend, sunder,
# flay, slice, fillet, hew, shear, hack, carve, nick, gash, rake, rip, split,
# bruise, batter, etc.) MUST use possessive form: '<verb> <target>'s <part>'.
IN_THE_VERBS = frozenset({
    "stab", "stabs", "strike", "strikes", "jab", "jabs",
    "punch", "punches", "kick", "kicks", "hit", "hits",
    "lightly hit", "lightly hits", "poke", "pokes",
    "whack", "whacks", "smack", "smacks", "wallop", "wallops",
    "sock", "socks", "thump", "thumps", "slap", "slaps",
    "bonk", "bonks", "bop", "bops", "boop", "boops",
    "club", "clubs", "bash", "bashes", "clout", "clouts",
    "thwack", "thwacks", "tap", "taps", "rap", "raps",
    "knock", "knocks", "nudge", "nudges", "prod", "prods",
    "flick", "flicks", "elbow", "elbows", "headbutt", "headbutts",
    "sucker punch", "sucker punches", "low-kick", "low-kicks",
    "uppercut", "uppercuts", "roundhouse", "roundhouses",
    "karate-punch", "karate-punches", "crushing-kick", "crushing-kicks",
    "backhand", "backhands", "chop", "chops", "hammer", "hammers",
    "pummel", "pummels", "pound", "pounds", "clobber", "clobbers",
    "bludgeon", "bludgeons", "cudgel", "cudgels", "spike", "spikes",
    "lance", "lances", "goad", "goads", "needle", "needles",
    "sting", "stings", "pin", "pins", "bite", "bites",
    "slam", "slams", "jar", "jars", "bump", "bumps",
    "pat", "pats", "pinch", "pinches", "prick", "pricks",
    "tag", "tags", "deep-stab", "deep-stabs",
})

# Explicit reference set of possessive-form verbs for tests and audits.
POSSESSIVE_VERBS = frozenset({
    "dissect", "cleave", "shred", "mangle", "maul", "crush", "rend",
    "sunder", "flay", "slice", "fillet", "hew", "shear", "hack",
    "carve", "nick", "gash", "rake", "rip", "split", "bruise", "batter",
    "graze", "cut", "slash", "score", "clip", "skim", "lacerate",
    "whittle", "maim", "butcher", "savage", "bisect", "reap", "slaughter",
    "decimate", "sever", "dismember", "unseam", "mince", "crunch",
    "pulverize", "flatten", "splinter", "wreck", "shatter", "demolish",
    "pancake", "bone-crush", "ruin", "squash", "break", "dent",
    "skewer", "pierce", "impale", "perforate", "harpoon", "puncture",
    "drill", "claw", "scratch", "ravage",
})


def use_in_the_grammar(verb):
    """Return True only for verbs that take '<verb> <target> in the <part>'."""
    v = str(verb or "").strip().lower()
    if verb_has_preposition(v):
        return False
    return v in IN_THE_VERBS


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
    if name.lower() == "you":
        return "your"
    return name + ("'" if name.endswith("s") else "'s")


def format_hit_phrase(attacker_name, verb, defender_name, part=None, target=None, rng=None, short=False):
    """
    Build a grammatically sound combat hit phrase.

    - If part is empty/None: plain '<attacker> <verb> <defender>.'
    - If target is amorphous (slime/ooze) and part is requested (or part == '__amorphous__'):
      use dedicated deadpan confused hit phrasing from world.anatomy.
    - Verbs in IN_THE_VERBS ('stab', 'strike', 'jab', 'punch', 'kick', 'hit',
      'poke', 'whack', 'smack', 'wallop', ...) use '<attacker> <verb> <defender> in the <part>.'
    - All other verbs ('dissect', 'cleave', 'shred', 'mangle', 'maul', 'crush',
      'rend', 'sunder', 'flay', 'slice', 'fillet', 'hew', 'shear', 'hack',
      'carve', 'nick', 'gash', 'rake', 'rip', 'split', 'bruise', 'batter', ...)
      and prepositional verbs use possessive form: '<attacker> <verb> <defender>'s <part>.'
    """
    verb = str(verb or "hit").strip()
    part_str = str(part or "").strip()

    if target is not None:
        try:
            from world import anatomy
            if anatomy.is_amorphous(target):
                if part_str:
                    return anatomy.format_amorphous_hit(
                        attacker_name, verb, defender_name, rng=rng, short=short
                    )
                return "%s %s %s." % (attacker_name, verb, defender_name)
        except Exception:
            pass

    if not part_str or verb.lower() in BODY_PART_LOCKED_VERBS:
        return "%s %s %s." % (attacker_name, verb, defender_name)

    if use_in_the_grammar(verb):
        return "%s %s %s in the %s." % (attacker_name, verb, defender_name, part_str)
    return "%s %s %s %s." % (attacker_name, verb, possessive(defender_name), part_str)


def should_include_part(amount, crit=False, called_shot=False, rng=None):
    """Decide whether to mention a body part based on damage tier.

    - 1 to 3 damage: ~20% include part (~80% plain ultra-short single row).
    - 4 to 6 damage: ~50% mix of plain and anatomy hits.
    - 7+ damage, crits, or called shots: ~85% (100% on crits / called shots).
    """
    if crit or called_shot:
        return True
    rng = rng or random
    dmg = int(amount or 0)
    if dmg <= 3:
        return rng.random() < 0.20
    if dmg <= 6:
        return rng.random() < 0.50
    return rng.random() < 0.85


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


def has_find_weakness(char):
    """Return True if char has trained 'find weakness' (or 'weakspot_sense')."""
    if char is None:
        return False
    try:
        from world import prestige
        for key in ("find weakness", "find_weakness", "weakspot_sense", "weakspot sense"):
            if prestige.mastery(char, key) > 0:
                return True
    except Exception:
        pass
    skills = getattr(getattr(char, "db", None), "skills", None)
    if hasattr(skills, "items"):
        for k, v in skills.items():
            kl = str(k).strip().lower().replace("_", " ")
            if kl in ("find weakness", "weakspot sense"):
                try:
                    if int(v or 0) > 0:
                        return True
                except (TypeError, ValueError):
                    pass
    if bool(getattr(getattr(char, "db", None), "weakspot_sense", False)):
        return True
    return False


def vulnerability_hint(target, amount, category="unarmed", part="ribs", rng=None, force=False, char=None):
    """
    Return a subtle diegetic vulnerability hint on strong hits (dmg >= 10).

    Suppressed when char is provided and has not trained 'find weakness'
    (or 'weakspot_sense'), unless force=True.
    """
    rng = rng or random
    if char is not None and not force and not has_find_weakness(char):
        return ""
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


def format_player_miss(target, attacker_name="You", rng=None, char=None):
    """Return (player_line, room_line) for a deadpan snarky player miss.

    Adds context-aware jabs when char has low 'attack' mastery (< 25) or no
    guild yet ('Adventurer'), and avoids those jabs for trained guild veterans.
    """
    rng = rng or random
    short = short_combat_name(target)
    pool = list(QUIRKY_MISSES) + list(EXTENDED_MISSES)

    if char is not None:
        no_guild = False
        low_attack = False
        try:
            from world import prestige
            cls = (prestige.char_class(char) or "Adventurer").strip().lower()
            no_guild = cls in ("", "adventurer", "none")
            atk = int(prestige.mastery(char, "attack") or 0)
            low_attack = atk < 25
        except Exception:
            pass
        if not no_guild:
            pool = [pair for pair in pool if "guild" not in pair[0].lower()]
        else:
            pool.extend(NO_GUILD_MISSES * 3)
        if not low_attack:
            pool = [pair for pair in pool if "train" not in pair[0].lower()]
        else:
            pool.extend(LOW_ATTACK_MISSES * 2)

    p_tmpl, r_tmpl = rng.choice(pool)
    return p_tmpl.format(A="You", D=short), r_tmpl.format(A=attacker_name, D=short)


def format_monster_miss(target, defender_name="you", rng=None):
    """Return (player_line, room_line) for a monster miss."""
    rng = rng or random
    short_cap = short_combat_name(target).capitalize()
    p_tmpl, r_tmpl = rng.choice(MONSTER_MISSES)
    return p_tmpl.format(A=short_cap, D="you"), r_tmpl.format(A=short_cap, D=defender_name)
