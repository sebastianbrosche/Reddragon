"""
Shared underwater magic rule for HOLM (Sebastian, 31 Dec 2026 13:23 to 13:24).

Elemental spells fizzle in underwater rooms: fire, earth, air, lightning,
water and cold, and the elemental combos lava, mist and nether. This covers
every guild (Mage, Druid, Witch and the rest), through this one helper.

Non-elemental magic works normally underwater: arcane spells such as magic
dart or magic missile, psionic magic (mind control, psionic damage, the
Unraveller and Witch mind powers), and holy, shadow, necrotic and song magic.

Underwater rooms are flagged with db.is_underwater (set by the Gnosis and
ocean builders). db.underwater is also honoured for older rooms and tests.

A blocked spell is cancelled before any spell points are spent.
Fizzle lines are plain, uncoloured text.

No em dashes or en dashes.
"""

import random

ELEMENTAL_ELEMENTS = frozenset({
    "fire", "earth", "air", "lightning", "electric", "water", "cold", "ice",
    "lava", "magma", "mist", "nether", "storm", "stone",
})

# Schools that always work underwater, whatever the spell name suggests.
ALLOWED_ELEMENTS = frozenset({
    "arcane", "magical", "magic", "psychic", "psionic", "holy", "shadow",
    "necrotic", "lunar", "blood", "void", "sound", "sonic",
})

# Elemental spells whose element field is missing or misleading.
ELEMENTAL_SPELLS = frozenset({
    # fire and lava
    "fire wave", "spark", "cinder armor", "ember infusion", "flame blade",
    "armor of flame", "body of fire", "body of lava", "create raw lava",
    "wall of lava", "magma boulder", "eruption", "immolate", "incinerate",
    # earth and stone
    "earthbind", "earthen touch", "earthshaker", "earthstaff", "hurl boulder",
    "stone skin", "stoneskin", "stone fist", "stone rain", "sand storm",
    "earth quake", "body of stone", "body of earth", "petrify", "rock rain",
    "worldroot quake", "willow roots", "inner walls", "gem blast",
    "drain soil energy", "hail of stones", "briar storm",
    # air and lightning
    "aura of air", "air shield", "body of air", "tornado", "spirit wind",
    "call tempest", "call lightning", "chain tempest", "maelstrom",
    "storm infusion", "chain elemental bolts", "shocking grasp",
    # water, cold and ice
    "body of water", "wall of water", "wild flood", "freeze", "ice pick",
    "frost lance", "cold flesh", "tidal pull", "call for storm",
    # mist and nether
    "mist form", "mist shroud", "wall of mist", "yellow mist", "blue mist",
    "black mist", "green mist", "solidify", "body of nether",
    "summon elemental matter", "control elemental energy",
    "project energy blast", "elemental wave blast", "elemental attunement",
    "absorb elemental energy", "wall of elemental energy",
    "dispel nether energy", "nether body harmony",
    # druid clouds
    "thunderhead", "squall", "acid mist", "thunderhead cloud", "squall cloud",
    "acid mist cloud",
})

# Explicitly allowed: arcane and psionic spells whose names could mislead.
ALLOWED_SPELLS = frozenset({
    "magic dart", "magic missile", "magic blast", "magic wind", "spark dart",
    "prismatic bolt", "prismatic spray", "aether surge", "force lance",
    "arcane nova", "arcane light", "light", "darkness", "mind sponge",
    "spectral push", "floating disc", "channel energy", "store spell",
    "mind lance", "mind rend", "mind blast", "mind shatter", "psychic wave",
    "psionic storm", "synaptic jolt", "mental collapse", "clairvoyance",
    "dream of titans", "dream of anticipation", "aetheric shield",
    "meteor shower", "starfall", "comet strike", "gravity well",
})

FIZZLE_LINES = (
    "Your spell fizzles. The water takes it personally and wins.",
    "The spell forms, meets the sea, and quietly gives up.",
    "Bubbles rise where your spell should have been. They look unimpressed.",
    "Your elemental magic dissolves into a small, embarrassed swirl.",
    "The water swallows your spell without so much as a thank you.",
    "Your chant ends in a gurgle. The elements decline to attend.",
    "Nothing happens, except a few bubbles with excellent timing.",
    "The sea dampens your spell the way it dampens everything else.",
    "Your magic sputters out, soaked through and out of ideas.",
    "The elements refuse to work underwater. They have standards.",
    "A puff of spell escapes you and becomes part of the current.",
    "Your spell fizzles like a dropped torch in a pond.",
    "The water accepts your offering of magic and keeps it.",
    "Your spell tries to form and is politely drowned.",
    "Elemental power slips away between the bubbles.",
    "The spell fizzles. Down here, the sea is the only element that counts.",
    "Your magic fizzles out, leaving the fish entirely unbothered.",
    "The spell gutters and dies, as flames do when surrounded by ocean.",
    "You finish the words, and the water finishes the spell.",
    "Your elemental spell fizzles. The ocean does not applaud.",
    "A thin stream of bubbles is all the spell manages down here.",
    "The spell fizzles wetly. Perhaps try something less elemental.",
)


def room_is_underwater(room):
    if room is None:
        return False
    db = getattr(room, "db", None)
    if db is None:
        return False
    return bool(getattr(db, "is_underwater", False)) or bool(getattr(db, "underwater", False))


def spell_school(key, spec=None):
    key = str(key or "").strip().lower().replace("_", " ")
    element = ""
    if isinstance(spec, dict):
        element = str(spec.get("element") or "").strip().lower()
    if not element:
        try:
            from world import guilds as G
            element = str((G.ALL_ABILITIES.get(key) or {}).get("element") or "").strip().lower()
        except Exception:
            element = ""
    return key, element


def is_elemental_spell(key, spec=None):
    """True if the spell belongs to an elemental school."""
    key, element = spell_school(key, spec)
    if key in ALLOWED_SPELLS:
        return False
    if element in ("psychic", "psionic"):
        return False
    if key in ELEMENTAL_SPELLS:
        return True
    if element in ELEMENTAL_ELEMENTS:
        return True
    if element in ALLOWED_ELEMENTS:
        return False
    try:
        from world import mage_guild
        school = mage_guild.SCHOOL_OF.get(key)
        if school in ("fire", "cold", "lightning", "physical"):
            # Mage physical school is force and stone: stone is elemental, force is arcane.
            return school != "physical" or key in ELEMENTAL_SPELLS
    except Exception:
        pass
    return False


def underwater_block(char, key, spec=None):
    """Return a fizzle line if this spell cannot work where char stands, else None."""
    try:
        if not room_is_underwater(getattr(char, "location", None)):
            return None
        if not is_elemental_spell(key, spec):
            return None
    except Exception:
        return None
    return random.choice(FIZZLE_LINES)
