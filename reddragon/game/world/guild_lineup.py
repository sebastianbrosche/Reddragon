"""
HOLM base guild lineup (Sebastian, 31 Dec 2026, 11:40 to 11:49).

Seven base guilds are visible at the start:
  Way of Steel (stored as Ironbound), Mage (stored as Arcane Evoker),
  Ashen Fist, Heathen, Dawnweaver, Shapeshifter (the nature base), Wayfarer.

Stored guild keys are never renamed, so every existing character keeps the
guild name saved on it. Only the names players read change, through
DISPLAY_NAMES. Old names stay valid as aliases.

SUPPORT_BASE_NAME is the single constant for the support base display name.

No em dashes or en dashes.
"""

import random

SUPPORT_BASE_NAME = "Wayfarer"

# Stored key -> name players read.
DISPLAY_NAMES = {
    "Ironbound": "Way of Steel",
    "Arcane Evoker": "Mage",
}

BASE_GUILDS = [
    "Ironbound",
    "Arcane Evoker",
    "Ashen Fist",
    "Heathen",
    "Dawnweaver",
    "Shapeshifter",
    SUPPORT_BASE_NAME,
]

BASE_STYLE = {
    "Ironbound": "fighter, steel and shield",
    "Arcane Evoker": "arcane caster",
    "Ashen Fist": "dexterity, fists and daggers",
    "Heathen": "the non-godly path",
    "Dawnweaver": "healer and holy light",
    "Shapeshifter": "nature, druids and beasts",
    SUPPORT_BASE_NAME: "songs, drinks and enchanting",
}

# Branch roots: (parent stored name, parent guild level, character level).
BRANCH_ROOTS = {
    "Paladin": ("Ironbound", 10, 1),
    "Stormbinder": ("Arcane Evoker", 5, 1),
    "Nightblade": ("Ashen Fist", 5, 1),
    "Ossuary": ("Heathen", 5, 1),
    "Coven of Mind": ("Heathen", 10, 1),
    "Inquisitor of Dusk": ("Heathen", 15, 1),
    "Aegisweaver": ("Dawnweaver", 10, 1),
    "Grovekeeper": ("Shapeshifter", 5, 1),
    "Gilded Troupe": (SUPPORT_BASE_NAME, 5, 1),
    "Cosmologist": (SUPPORT_BASE_NAME, 10, 1),
}

# Ranger content stays in the game but is closed for now.
LOCKED_GUILDS = {"Sylvan Warden"}
LOCKED_TREE_KEYS = {"woodsman"}

RANGER_CLOSED = "The rangers are not taking anyone yet. Their lodge stays shuttered for now."

SECRET_BASE = {
    "mist_mage": "Arcane Evoker",
    "sorcerer": "Arcane Evoker",
    "dragon_lord": "Shapeshifter",
    "Order of the Trap Assassin": "Ashen Fist",
    "secret_polytheist": "Ironbound",
    "bloodmancer": "Heathen",
}

POSTER_TO_BASE = {
    "Ironbound": "Ironbound",
    "Way of Steel": "Ironbound",
    "Ashen Fist": "Ashen Fist",
    "Grovekeeper": "Shapeshifter",
    "Sylvan Warden": "Ironbound",
    "Shapeshifter": "Shapeshifter",
    "Dawnweaver": "Dawnweaver",
    "Inquisitor of Dusk": "Heathen",
    "Gilded Troupe": SUPPORT_BASE_NAME,
    "Stormbinder": "Arcane Evoker",
    "Arcane Evoker": "Arcane Evoker",
    "Mage": "Arcane Evoker",
    "Aegisweaver": "Dawnweaver",
    "Coven of Mind": "Heathen",
    "Ossuary": "Heathen",
    "Nightblade": "Ashen Fist",
    "Paladin": "Ironbound",
    "Cosmologist": SUPPORT_BASE_NAME,
    "Heathen": "Heathen",
    SUPPORT_BASE_NAME: SUPPORT_BASE_NAME,
}

WAYFARER_MAX_GUILD_LEVEL = 100
WAYFARER_XP_MULT = 0.02


def display(name):
    return DISPLAY_NAMES.get(name, name)


def max_guild_level(guild):
    if guild == SUPPORT_BASE_NAME:
        return WAYFARER_MAX_GUILD_LEVEL
    return 20


def is_wayfarer(char):
    try:
        if getattr(char.db, "char_class", None) == SUPPORT_BASE_NAME:
            return True
        return SUPPORT_BASE_NAME in list(getattr(char.db, "main_guilds", None) or [])
    except Exception:
        return False


def xp_mult(char):
    return WAYFARER_XP_MULT if is_wayfarer(char) else 1.0


def is_locked(name):
    low = str(name or "").strip().lower().replace("_", " ")
    return low in ("sylvan warden", "woodsman", "ranger", "sylvan", "warden", "archer")


# ------------------------------------------------------------------ races
# Base guilds a race may not join, and branches a race may not join.
RACE_BASE_BARS = {
    "Elf": {"Heathen"},
    "Ent": {"Heathen"},
    "Phoenix": {"Heathen"},
    "Celestial Mage": {"Heathen"},
    "Faerie": {"Heathen"},
    "Vampire": {"Dawnweaver"},
    "Drow": {"Dawnweaver"},
    "Mindflayer": {"Dawnweaver"},
    "Troll": {"Mage"},
    "Cromagnon": {"Mage"},
    "Giant": {"Ashen Fist"},
}

RACE_BRANCH_BARS = {
    "Halfelf": {"Ossuary"},
    "Ogier": {"Ossuary"},
    "Hobbit": {"Paladin"},
    "Leprechaun": {"Paladin"},
    "Dwarf": {"Coven of Mind"},
    "Gargoyle": {"Gilded Troupe"},
    "Xorn": {"Gilded Troupe"},
}

BRANCH_LABEL = {
    "Ossuary": "Necromancer",
    "Coven of Mind": "Witch",
    "Inquisitor of Dusk": "Unraveler",
    "Aegisweaver": "Abjurer",
    "Gilded Troupe": "Bard",
    "Nightblade": "Nightblade",
    "Stormbinder": "Elemental",
    "Grovekeeper": "Grovekeeper",
    "Paladin": "Paladin",
    "Cosmologist": "Cosmologist",
}

RACE_REFUSALS = [
    "The Guild Master looks you over and shakes their head. Your kind is not welcome on this path.",
    "The door stays shut. Whatever your people did, this guild remembers it.",
    "The Guild Master says, 'No. Not your kind. Try a door that opens for you.'",
    "You put a hand on the door. It does not care for your ancestry.",
    "The Guild Master studies your ears, your bark, or your lack of pulse, and declines.",
    "This guild has standards. Today, those standards exclude you.",
    "The oath is read aloud, then folded away. It was not written for your kind.",
    "The Guild Master smiles politely, which is worse. 'Perhaps another guild.'",
    "Your ancestors and this guild had a disagreement. It is still going.",
    "The hall goes quiet. Someone coughs. You are shown the door.",
    "The Guild Master checks a list, finds your race on it, and sighs.",
    "You are told, kindly and firmly, that this path is closed to your people.",
    "The candles flicker. The Guild Master takes that as a sign, and says no.",
    "This guild would rather stay as it is. You would rather be elsewhere. Both get their wish.",
    "The Guild Master says your kind brings the wrong sort of story to this hall.",
    "A junior apprentice blocks the way, looking apologetic and immovable.",
    "The Guild Master says, 'We have tried your kind before. We keep records.'",
    "The door opens a finger's width, sees who you are, and closes again.",
    "You are refused with great ceremony and no explanation worth repeating.",
    "The Guild Master points at the exit. The exit is behind you. You get the idea.",
    "Some doors are for some people. This one has made up its mind about you.",
    "The Guild Master says the guild's founders would turn in their graves. Several already have.",
]


def race_name(char):
    try:
        from world import races
        r = races.current_race(char)
        spec = races.find_race(r) if r else None
        if spec:
            return spec["name"]
        return str(r or "")
    except Exception:
        return str(getattr(getattr(char, "db", None), "race", "") or "")


def _base_of(guild):
    if guild in BASE_GUILDS:
        return guild
    root = BRANCH_ROOTS.get(guild)
    return root[0] if root else POSTER_TO_BASE.get(guild)


def race_bar(char, guild):
    """Return a refusal if this character's race may not join guild, else None."""
    if char is None or not guild:
        return None
    race = race_name(char)
    if not race:
        return None
    base = _base_of(guild)
    base_label = "Mage" if base == "Arcane Evoker" else base
    barred = False
    if base_label in RACE_BASE_BARS.get(race, set()):
        barred = True
    if guild in RACE_BRANCH_BARS.get(race, set()):
        barred = True
    if not barred:
        return None
    # Grandfather: never refuse a guild the character already belongs to.
    try:
        from world import guild_reveal
        if guild in guild_reveal.member_guilds(char):
            return None
    except Exception:
        pass
    line = random.choice(RACE_REFUSALS)
    label = BRANCH_LABEL.get(guild, display(guild))
    return "%s (%ss may not join %s.)" % (line, race, label)


def allowed_bases(race):
    spec_name = race
    try:
        from world import races
        spec = races.find_race(race)
        if spec:
            spec_name = spec["name"]
    except Exception:
        pass
    bars = RACE_BASE_BARS.get(spec_name, set())
    out = []
    for g in BASE_GUILDS:
        label = display(g)
        if label in bars or g in bars:
            continue
        out.append(label)
    return out


def allowed_line(race):
    return "Guilds open to %s: %s" % (race, ", ".join(allowed_bases(race)))


# ------------------------------------------------------------------ weapons
MARTIAL_SKILLS = {
    "tiger claw", "iron palm", "wyrm palm", "flying kick", "shockwave palm",
    "crane strike", "hundred palms", "fists of elements", "fists of legend",
    "bouncing toad", "dragon tail sweep", "snake strike",
}
DAGGER_SKILLS = {
    "backstab", "quick slash", "throat strike", "fan of knives", "eviscerate",
    "hamstring cut", "artery slash", "shadow execution", "blade vortex",
}
NATURE_FIGHTER_GUILDS = {"Grovekeeper"}


def _wielded(char):
    try:
        return [o for o in char.contents if getattr(o.db, "wielded", False)]
    except Exception:
        return []


def _is_leaf_or_wood_staff(item):
    from world.guild_weapons import is_family
    name = (str(item.key or "") + " " + str(getattr(item.db, "weapon_type", "") or "")).lower()
    if "leaf" in name and ("blade" in name or "sword" in name):
        return True
    if getattr(item.db, "weapon_family", None) == "leaf":
        return True
    if is_family(item, "staff"):
        material = str(getattr(item.db, "material", "") or "").lower()
        return "wood" in material or "ash" in material or "oak" in material or "wooden" in name or "ashwood" in name or "staff" in name
    return False


def weapon_refusal(char, skill):
    """Short refusal when a skill is used with the wrong weapon, else None."""
    skill = str(skill or "").lower()
    held = _wielded(char)
    if skill in MARTIAL_SKILLS:
        from world.guild_weapons import counts_as_unarmed
        if not counts_as_unarmed(char):
            return "Your %s needs empty hands or brass knuckles." % skill
    if skill in DAGGER_SKILLS:
        from world.guild_weapons import is_family
        if not any(is_family(o, "dagger") for o in held):
            return "Your %s needs a dagger in hand." % skill
    guild = getattr(getattr(char, "db", None), "char_class", None)
    if guild in NATURE_FIGHTER_GUILDS and skill not in ("attack",):
        if not held or not all(_is_leaf_or_wood_staff(o) for o in held):
            return "A Grovekeeper fights with a leaf blade or a wooden staff."
    return None


def nature_attack_refusal(char):
    guild = getattr(getattr(char, "db", None), "char_class", None)
    if guild not in NATURE_FIGHTER_GUILDS:
        return None
    held = _wielded(char)
    if held and all(_is_leaf_or_wood_staff(o) for o in held):
        return None
    if not held:
        return None
    return "A Grovekeeper fights with a leaf blade or a wooden staff."
