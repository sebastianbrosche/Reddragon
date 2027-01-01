"""
Race quirks, drawbacks, and subtle discoverable race + guild synergies for HOLM.

Design rules:
- Races carry real benefits and clear drawbacks (vampires burn in daylight outdoors
  without sun-shielding gear or enchantments, and are barred from holy guilds).
- Subtle, discoverable race + guild synergies exist without being on-the-nose.
- Found combos are NEVER removed; if one becomes wildly overpowered, the adaptive
  self-correction factor softly dials the bonus back toward baseline.
"""

import time

HOLY_GUILDS_BARRED_FOR_VAMPIRES = {
    "paladin", "dawnweaver", "templar", "lightbringer", "cleric", "sunblade",
}

SUN_SHIELD_KEYWORDS = (
    "cloak", "hood", "mantle", "shroud", "cowl", "wide-brimmed", "sunshade", "parasol", "sunward",
)

# Subtle discoverable synergies: (race_lower, guild_lower) -> spec
SUBTLE_SYNERGIES = {
    ("vampire", "ashen fist"): {
        "key": "vampire_ashen_fist",
        "stat": "dex",
        "base_bonus": 0.07,
        "flavor": "Your vampire reflexes snap cleanly into Ashen Fist footwork.",
    },
    ("gnome", "aegisweaver"): {
        "key": "gnome_aegisweaver",
        "stat": "int",
        "base_bonus": 0.06,
        "flavor": "Gnomish geometry tightens your Aegisweaver wards.",
    },
    ("drow", "nightblade"): {
        "key": "drow_nightblade",
        "stat": "dex",
        "base_bonus": 0.06,
        "flavor": "Underdark muscle memory sharpens your Nightblade strikes.",
    },
    ("ettin", "ironbound"): {
        "key": "ettin_ironbound",
        "stat": "con",
        "base_bonus": 0.06,
        "flavor": "Your heads guard each other's flank.",
    },
    ("troll", "bloodmancer"): {
        "key": "troll_bloodmancer",
        "stat": "con",
        "base_bonus": 0.06,
        "flavor": "Trollish regeneration cushions your Bloodmancer tithe.",
    },
}


def race_of(char):
    if char is None or not hasattr(char, "db"):
        return "human"
    return str(getattr(char.db, "race", "human") or "human").strip().lower()


def guild_refusal(char, guild_name):
    """Return refusal message if the character's race bars them from joining this guild, else None."""
    r = race_of(char)
    g = str(guild_name or "").strip().lower()
    if r == "ettin" and g in {
        "ashen fist", "nightblade", "order of the trap assassin", "mage",
        "arcane evoker", "stormbinder", "elemental", "mist_mage", "mist mage", "sorcerer",
    }:
        from world import guild_reveal
        if guild_name in guild_reveal.member_guilds(char):
            return None
        return "Ettins cannot join %s." % guild_name
    if r == "vampire" and any(h in g for h in HOLY_GUILDS_BARRED_FOR_VAMPIRES):
        return (
            "The guildmaster steps back as the light catches your fangs. "
            "Vampires cannot take vows in %s." % guild_name
        )
    return None


def is_daylight_outdoors(room):
    """True when the room is outdoors during daytime hours."""
    if room is None:
        return False
    if bool(getattr(room.db, "indoors", False)) or bool(getattr(room.db, "underground", False)):
        return False
    try:
        from world import weather
        if hasattr(weather, "is_daytime"):
            return bool(weather.is_daytime())
    except Exception:
        pass
    # Fallback: 06:00..19:59 UTC/Lisbon
    hour = time.gmtime().tm_hour
    return 6 <= hour < 20


def has_sun_protection(char):
    """True if the character wears sun-shielding gear or has a sun-ward enchantment."""
    if char is None or not hasattr(char, "db"):
        return False
    if bool(getattr(char.db, "sun_ward", False)) or float(getattr(char.db, "sun_ward_until", 0) or 0) > time.time():
        return True
    eq = getattr(char.db, "equipment", None) or {}
    if isinstance(eq, dict):
        for item in eq.values():
            if item is None:
                continue
            key = str(getattr(item, "key", "") or "").lower()
            if any(w in key for w in SUN_SHIELD_KEYWORDS) or bool(getattr(getattr(item, "db", None), "sun_shield", False)):
                return True
    return False


def check_vampire_daylight_burn(char):
    """Apply modest daylight burn to unprotected vampires outdoors; return damage dealt."""
    if race_of(char) != "vampire":
        return 0
    room = getattr(char, "location", None)
    if not is_daylight_outdoors(room) or has_sun_protection(char):
        return 0
    hp = int(getattr(char.db, "hp", 1) or 1)
    if hp <= 1:
        return 0
    burn = max(1, min(hp - 1, int(round(max(10, int(getattr(char.db, "max_hp", 20) or 20)) * 0.04))))
    char.db.hp = hp - burn
    char.msg("|rThe daylight sears your unprotected vampire skin (-%d HP). Find shade, a cloak, or a sun ward.|n" % burn)
    return burn


def synergy_bonus_for(char, guild_name=None):
    """Return subtle synergy bonus multiplier (e.g. 0.06) scaled by Adaptive Director outlier control."""
    r = race_of(char)
    g = str(guild_name or getattr(getattr(char, "db", None), "char_class", "") or "").strip().lower()
    spec = SUBTLE_SYNERGIES.get((r, g))
    if not spec:
        return 0.0
    base = float(spec["base_bonus"])
    # Never remove a discovered combo; soften if Adaptive Director marks it as an extreme outlier.
    try:
        from evennia.server.models import ServerConfig
        scales = ServerConfig.objects.conf("holm_synergy_adaptive_scales", default=None) or {}
        factor = float(scales.get(spec["key"], 1.0))
        factor = max(0.35, min(1.0, factor))
        return round(base * factor, 4)
    except Exception:
        return base


def fire_damage_multiplier(char):
    """Trolls take +25% fire damage; dwarves resist 10% magic/fire."""
    r = race_of(char)
    if r == "troll":
        return 1.25
    if r == "dwarf":
        return 0.90
    return 1.0
