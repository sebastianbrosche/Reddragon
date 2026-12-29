"""
Monster Anatomy Engine for HOLM.

Data-driven anatomy profiles by archetype, plus per-monster overrides via
`target.db.anatomy_profile` or `target.db.anatomy_parts`.

Drives:
  - Hit-location body part selection in combat (never "slime in the neck" as a
    normal limb; slimes get dedicated deadpan confused phrasings).
  - Archetype-appropriate monster dodge lines (all <= 36 columns).
  - Corpse eating organ/substance selection (slimes have no liver or heart).
  - Weak-spot anatomy validation.
"""

import random

# ------------------------------------------------------------ Archetype Profiles
ANATOMY_PROFILES = {
    "humanoid": {
        "has_limbs": True,
        "parts": (
            "head", "neck", "chest", "ribs", "shoulder",
            "arm", "hand", "thigh", "shin",
        ),
        "dodges": (
            ("{D} spins and dodges {A}.", "{D} spin and dodge {A}."),
            ("{D} ducks low and dodges {A}.", "{D} duck low and dodge {A}."),
            ("{D} sidesteps {A} cleanly.", "{D} sidestep {A} cleanly."),
            ("{D} leaps aside and dodges {A}.", "{D} leap aside and dodge {A}."),
        ),
        "organs": (
            "liver", "spleen", "kidney", "ear", "heart", "tongue",
            "eyeball", "marrow", "sweetbread", "lung", "brain",
        ),
    },
    "quadruped": {
        "has_limbs": True,
        "parts": (
            "snout", "ear", "scruff", "flank", "ribs",
            "hind leg", "paw", "tail",
        ),
        "dodges": (
            ("{D} darts aside.", "{D} dart aside."),
            ("{D} skitters past {A}.", "{D} skitter past {A}."),
            ("{D} leaps back.", "{D} leap back."),
            ("{D} does a split and dodges it.", "{D} do a split and dodge it."),
        ),
        "organs": (
            "liver", "spleen", "kidney", "ear", "heart", "tongue",
            "eyeball", "marrow", "gizzard", "sweetbread", "lung", "brain",
        ),
    },
    "amorphous": {
        "has_limbs": False,
        "parts": (),
        "dodges": (
            ("{D} squelches flat under it.", "{D} squelch flat under it."),
            ("{D} wobbles aside.", "{D} wobble aside."),
            ("{D} oozes past your swing.", "{D} ooze past the swing."),
            ("{D} jiggles out of reach.", "{D} jiggle out of reach."),
        ),
        "organs": (),
        "eat_substances": (
            "gelatinous lump", "wobbly core", "suspicious jelly",
            "sour glob", "trembling mass",
        ),
        "eat_comments": (
            "You scoop a {o} from the {c}. No liver, no heart, just cold resentment.",
            "You slurp the {o} of the {c}. It tastes like wet copper and bad luck.",
            "The {c} has no organs, so you eat its {o}. It wobbles all the way down.",
            "You spoon up a {o} from the {c}. Somewhere a chef loses the will to live.",
            "One {o}, zero bones, zero dignity. Your stomach files a complaint.",
            "You chew the {o} of the {c}. It chews back, briefly, then surrenders.",
        ),
    },
    "arachnid": {
        "has_limbs": True,
        "parts": (
            "mandible", "carapace", "thorax", "abdomen",
            "leg", "eye cluster",
        ),
        "dodges": (
            ("{D} skitters aside.", "{D} skitter aside."),
            ("{D} scrambles past {A}.", "{D} scramble past {A}."),
            ("{D} scuttles out of reach.", "{D} scuttle out of reach."),
            ("{D} darts sideways cleanly.", "{D} dart sideways cleanly."),
        ),
        "organs": (
            "ichor sac", "thorax meat", "mandible gland",
            "carapace jelly", "chitin core",
        ),
    },
    "serpent": {
        "has_limbs": False,
        "parts": ("coils", "hood", "fangs", "scales", "tail"),
        "dodges": (
            ("{D} slithers past {A}.", "{D} slither past {A}."),
            ("{D} coils back from {A}.", "{D} coil back from {A}."),
            ("{D} weaves under your blow.", "{D} weave under the blow."),
            ("{D} glides out of reach.", "{D} glide out of reach."),
        ),
        "organs": (
            "venom sac", "heart", "liver", "coil meat", "tongue", "gall",
        ),
    },
    "aquatic": {
        "has_limbs": False,
        "parts": (
            "fin", "gill", "flank", "tail", "belly", "scale", "shell", "tentacle",
        ),
        "dodges": (
            ("{D} glides past {A}.", "{D} glide past {A}."),
            ("{D} darts clear of {A}.", "{D} dart clear of {A}."),
            ("{D} twists aside in the current.", "{D} twist aside in the current."),
            ("{D} drifts away from {A}.", "{D} drift away from {A}."),
        ),
        "organs": (
            "liver", "roe", "gill", "heart", "air bladder", "fillet", "mantle",
        ),
    },
    "avian": {
        "has_limbs": True,
        "parts": ("wing", "talon", "beak", "crest", "breast"),
        "dodges": (
            ("{D} banks away from {A}.", "{D} bank away from {A}."),
            ("{D} flutters out of reach.", "{D} flutter out of reach."),
            ("{D} swoops past your swing.", "{D} swoop past the swing."),
            ("{D} flutters aloft, dodging {A}.", "{D} flutter aloft, dodging {A}."),
        ),
        "organs": (
            "gizzard", "heart", "liver", "breast", "crop", "tongue",
        ),
    },
    "skeletal": {
        "has_limbs": True,
        "parts": ("skull", "ribcage", "pelvis", "collarbone", "femur", "spine"),
        "dodges": (
            ("{D} rattles aside.", "{D} rattle aside."),
            ("{D} clatters past {A}.", "{D} clatter past {A}."),
            ("{D} sidesteps with a clack.", "{D} sidestep with a clack."),
            ("{D} ducks under your swing.", "{D} duck under the swing."),
        ),
        "organs": (),
        "eat_substances": ("dry marrow", "chalky rib", "dusty knuckle"),
        "eat_comments": (
            "You crack a bone from the {c} for {o}. Crunchy, bleak, effective.",
            "No organs left in the {c}, just {o}. You chew it anyway.",
            "You gnaw the {o} of the {c}. Your dentist weeps in another realm.",
        ),
    },
    "spectral": {
        "has_limbs": False,
        "parts": ("ectoplasm", "misty core", "shroud", "wisp"),
        "dodges": (
            ("{D} phases past your swing.", "{D} phase past the swing."),
            ("{D} drifts out of reach.", "{D} drift out of reach."),
            ("{D} flickers aside cleanly.", "{D} flicker aside cleanly."),
            ("{D} blurs through the blow.", "{D} blur through the blow."),
        ),
        "organs": (),
        "eat_substances": ("cold ectoplasm", "spectral mist", "chill wisp"),
        "eat_comments": (
            "You inhale the {o} of the {c}. Zero calories, maximum regret.",
            "You swallow a gulp of {o} from the {c}. It tastes like winter static.",
            "There is nothing solid in the {c}, so you eat its {o}. Bold choice.",
        ),
    },
    "construct": {
        "has_limbs": True,
        "parts": ("stone plate", "iron seam", "joint", "core", "chassis"),
        "dodges": (
            ("{D} pivots past your blow.", "{D} pivot past the blow."),
            ("{D} shifts aside heavily.", "{D} shift aside heavily."),
            ("{D} steps clear of {A}.", "{D} step clear of {A}."),
            ("{D} turns the swing aside.", "{D} turn the swing aside."),
        ),
        "organs": (),
        "eat_substances": ("warm core shard", "greased gear", "stone chip"),
        "eat_comments": (
            "You pry a {o} from the {c} and chew it. Your jaw lodges a protest.",
            "No meat on the {c}, just a {o}. You swallow it on principle.",
            "You crunch the {o} of the {c}. Terrible texture, oddly energizing.",
        ),
    },
}

# Dedicated deadpan confused hit phrasings for amorphous creatures (slimes/oozes).
# Each tuple is (2nd_person_player_line, 3rd_person_room_line).
AMORPHOUS_HIT_TEMPLATES = (
    ("You {verb} {t} in the... neck? Whatever.", "{A} {verb3} {t} in the... neck? Whatever."),
    ("You {verb} {t} in whatever that is.", "{A} {verb3} {t} in whatever that is."),
    ("You {verb} {t}'s jiggly bit.", "{A} {verb3} {t}'s jiggly bit."),
    ("You {verb} {t} right in the... gelatin?", "{A} {verb3} {t} right in the... gelatin?"),
    ("You {verb} {t} in a part that immediately leaves.", "{A} {verb3} {t} in a part that leaves."),
)

# Short amorphous hit phrasings that fit on a single 36-col row when damage is modest.
AMORPHOUS_SHORT_TEMPLATES = (
    ("You {verb} {t}'s jiggly bit.", "{A} {verb3} {t}'s jiggly bit."),
    ("You {verb} {t} in whatever that is.", "{A} {verb3} {t} in whatever that is."),
)

# Keyword matching order matters: more specific archetypes before humanoid fallback.
_ARCHETYPE_KEYWORDS = (
    ("amorphous", (
        "slime", "ooze", "jelly", "blob", "pudding", "gelatin", "muck", "amoeba", "cube",
    )),
    ("skeletal", (
        "skeleton", "skeletal", "lich", "bone", "wight", "draugr", "skull",
    )),
    ("spectral", (
        "ghost", "wraith", "phantom", "shade", "specter", "spectre",
        "spirit", "banshee", "poltergeist", "apparition", "haunt",
    )),
    ("construct", (
        "golem", "automaton", "statue", "gargoyle", "sentinel",
        "construct", "clockwork", "puppet", "effigy", "ironclad",
    )),
    ("arachnid", (
        "spider", "beetle", "wasp", "ant", "centipede", "scorpion",
        "cockroach", "roach", "crab", "mantis", "locust", "insect",
        "hornet", "tarantula", "maggot", "tick", "flea", "mite",
    )),
    ("serpent", (
        "snake", "viper", "worm", "wyrm", "cobra", "python",
        "adder", "basilisk", "eel", "leech", "serpent", "asp",
    )),
    ("aquatic", (
        "fish", "guppy", "minnow", "perch", "trout", "salmon", "sardine",
        "shark", "octopus", "squid", "jellyfish", "shrimp", "prawn",
        "cucumber", "urchin", "seahorse", "stingray", "ray", "clam",
        "cuttlefish", "pufferfish", "anglerfish", "lobster", "starfish",
        "whale", "dolphin", "turtle", "newt", "tadpole", "carp", "cod",
    )),
    ("avian", (
        "moth", "butterfly", "firefly", "dragonfly", "mosquito", "gnat",
        "wasp", "bee", "hornet", "crow", "bat", "hawk", "harpy", "drake",
        "eagle", "owl", "raven", "falcon", "vulture", "roc", "wyvern",
        "dragon", "bird", "gull", "seagull", "pigeon", "sparrow",
        "swallow", "phoenix", "griffin", "gryphon",
    )),
    ("quadruped", (
        "mouse", "mice", "vole", "shrew", "squirrel", "rabbit", "hare",
        "bunny", "frog", "toad", "hedgehog", "hamster", "gerbil", "otter",
        "beaver", "raccoon", "skunk", "mole", "chipmunk", "piglet", "lamb",
        "calf", "kitten", "puppy", "rat", "dog", "mongrel", "hound", "cat",
        "wolf", "boar", "deer", "bear", "fox", "badger", "pig", "horse",
        "lion", "tiger", "panther", "hyena", "goat", "sheep", "cow", "bull",
        "stag", "ferret", "weasel", "jackal", "coyote", "mule",
    )),
    ("humanoid", (
        "goblin", "bandit", "guard", "cultist", "orc", "brigand",
        "cutpurse", "urchin", "brawler", "mage", "wizard", "warlock",
        "acolyte", "witch", "thug", "thief", "knight", "soldier",
        "assassin", "merchant", "beggar", "troll", "ogre", "giant",
        "kobold", "gnome", "dwarf", "elf", "human", "drow", "vampire",
        "zombie", "ghoul", "imp", "demon", "devil", "pirate", "raider",
        "pickpocket", "ruffian", "mercenary", "monk", "priest", "cleric",
    )),
)


def _target_blob(target):
    if target is None:
        return ""
    if isinstance(target, str):
        return target.strip().lower()
    db = getattr(target, "db", None)
    fields = [getattr(target, "key", "")]
    if db is not None:
        for attr in ("species", "monster_id", "mob_key", "short_name", "combat_name", "mob_name"):
            val = getattr(db, attr, None)
            if val:
                fields.append(str(val))
    return " ".join(str(f or "") for f in fields).lower()


def archetype_for(target):
    """Return the anatomy archetype key for a monster, corpse, or species string."""
    if target is not None and not isinstance(target, str):
        db = getattr(target, "db", None)
        if db is not None:
            override = getattr(db, "anatomy_profile", None) or getattr(db, "anatomy", None)
            if override:
                key = str(override).strip().lower()
                if key in ANATOMY_PROFILES:
                    return key
    blob = _target_blob(target)
    if not blob:
        return "humanoid"
    import re as _re
    tokens = set(_re.findall(r"[a-z]+", blob))
    # Whole-word match only (with simple plurals). Substring matching let
    # "stray cat" hit "ray" and gave cats fins and tentacles.
    for arch, keywords in _ARCHETYPE_KEYWORDS:
        for kw in keywords:
            if kw in tokens or (kw + "s") in tokens or (kw + "es") in tokens:
                return arch
    return "humanoid"


def profile_for(target):
    """Return the anatomy profile dict for target."""
    return ANATOMY_PROFILES[archetype_for(target)]


def is_amorphous(target):
    return archetype_for(target) == "amorphous"


def body_parts_for(target):
    """Return tuple of valid body parts for target (empty tuple for amorphous)."""
    if target is not None and not isinstance(target, str):
        db = getattr(target, "db", None)
        if db is not None:
            custom = getattr(db, "anatomy_parts", None)
            if custom:
                return tuple(str(p).strip().lower() for p in custom if str(p).strip())
    return tuple(profile_for(target).get("parts") or ())


def pick_body_part(target, rng=None):
    """Pick a random anatomy-appropriate body part, or '' for amorphous targets."""
    rng = rng or random
    # Sebastian 29 Dec 20:21: up to level 5 only humanoids (goblins, kobolds)
    # get body parts. Rats, hornets and moths just get hit.
    if target is not None and not isinstance(target, str):
        try:
            lvl = int(getattr(target.db, "level", 1) or 1)
        except Exception:
            lvl = 1
        if lvl <= 5 and archetype_for(target) != "humanoid":
            return ""
    parts = body_parts_for(target)
    if not parts:
        return ""
    return rng.choice(parts)


def format_amorphous_hit(attacker_name, verb, defender_name, rng=None, short=False):
    """Return a deadpan confused hit phrase for an amorphous target (slime/ooze)."""
    from world import combat_prose

    rng = rng or random
    pool = AMORPHOUS_SHORT_TEMPLATES if short else AMORPHOUS_HIT_TEMPLATES
    p_tmpl, r_tmpl = rng.choice(pool)
    verb_clean = str(verb or "hit").strip()
    if attacker_name == "You":
        return p_tmpl.format(verb=verb_clean, t=defender_name)
    verb3 = combat_prose.third_person_verb(verb_clean)
    return r_tmpl.format(A=attacker_name, verb3=verb3, t=defender_name)


def dodge_lines_for(target):
    """Return tuple of (mob_dodges_tmpl, player_dodges_tmpl) for target's archetype."""
    return tuple(profile_for(target).get("dodges") or ANATOMY_PROFILES["humanoid"]["dodges"])


def format_monster_dodge(target, attacker_name="you", rng=None):
    """Return (player_line, room_line) when a monster dodges the player's attack.

    Guaranteed <= 36 columns for normal combat nouns.
    """
    from world import combat_prose

    rng = rng or random
    short = combat_prose.short_combat_name(target).capitalize()
    dodges = dodge_lines_for(target)
    mob_tmpl, _ = rng.choice(dodges)
    p_line = mob_tmpl.format(A="you", D=short)
    r_line = mob_tmpl.format(A=attacker_name, D=short)
    if len(p_line) > 36:
        p_line = "%s dodges your blow." % short
    if len(r_line) > 36:
        r_line = "%s dodges %s." % (short, attacker_name)
    return p_line, r_line


def eat_organ_and_comment(corpse, corpse_name, default_organs, default_comments, rng=None):
    """Pick an anatomy-appropriate organ/substance and remark for 'eat corpse'.

    Slimes, skeletons, ghosts, and constructs never yield a liver or heart.
    """
    rng = rng or random
    prof = profile_for(corpse)
    organs = prof.get("organs")
    if organs:
        organ = rng.choice(organs)
        comment = rng.choice(default_comments).format(o=organ, c=corpse_name)
        return organ, comment
    substances = prof.get("eat_substances") or ("unidentifiable lump",)
    comments = prof.get("eat_comments") or (
        "You eat the {o} of the {c}. It defies both biology and good taste.",
    )
    sub = rng.choice(substances)
    comment = rng.choice(comments).format(o=sub, c=corpse_name)
    return sub, comment


_HOPPER_WORDS = (
    "frog", "toad", "rabbit", "hare", "bunny", "sparrow",
    "cricket", "grasshopper", "flea", "locust", "kangaroo",
)


def locomotion_style(target):
    """Return accurate locomotion style: 'winged', 'aquatic', 'scuttle', 'ooze', 'hop', or 'walk'."""
    blob = _target_blob(target)
    tokens = set(blob.replace("-", " ").replace("_", " ").split())
    arch = archetype_for(target)
    if arch == "amorphous":
        return "ooze"
    if arch == "aquatic":
        return "aquatic"
    if arch == "avian":
        if any(w in tokens or w in blob for w in ("sparrow",)):
            return "hop"
        return "winged"
    if arch == "arachnid":
        if any(w in tokens or w in blob for w in ("wasp", "hornet", "bee", "moth", "locust")):
            return "winged"
        return "scuttle"
    if any(w in tokens or w in blob for w in _HOPPER_WORDS):
        return "hop"
    return "walk"
