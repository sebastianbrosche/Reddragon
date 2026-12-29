"""
Second guild power spike (Sebastian, 29 Dec 2026).

When a player joins their first main guild (the guild after the Adventurer
start), the skills and spells they train up to Guild Level 10 (character
levels about 10 to 15) should feel like a big upgrade, strong enough to solo
a 100 to 200 HP monster outside Gnosis in about 8 to 15 rounds.

The spike is "guild training": from character Level 10 a member of a main
guild adds bonus damage that grows with the Guild Level they have trained.
Guild Level 1 to 4 gives nothing, Guild Level 5 starts the climb, and Guild
Level 10 and up gives the full bonus. Adventurers never get it.

  martial guilds: up to +120% melee damage (normal swings, strike skills, AoE skills)
  caster guilds:  up to +25% spell damage (their spells already scale with level)

Normal swings stay clamped to the player swing cap for the level, and every
critical hit stays at or below double the character level (Level 1 max 5,
Level 2 max 6).
"""

SPIKE_START_LEVEL = 10
SPIKE_GL_ZERO = 4     # guild levels up to this give no spike
SPIKE_GL_FULL = 10    # guild level where the spike is complete
MARTIAL_BONUS = 1.20
CASTER_BONUS = 0.25

MARTIAL_GUILDS = {
    "Ironbound", "Ashen Fist", "Sylvan Warden", "Shapeshifter", "Paladin",
    "Gilded Troupe", "Nightblade",
}


def _level(char):
    try:
        return max(1, int(getattr(char.db, "level", 1) or 1))
    except Exception:
        return 1


def main_guild_of(char):
    """The main guild whose training counts, or None for Adventurers."""
    if char is None or not hasattr(char, "db"):
        return None
    try:
        from world import prestige, guilds

        guild = prestige.alpha_guild(char)
        guild = guilds.guild_display_name(guild)
        if not guild or guild == "Adventurer" or guild not in guilds.PLAYABLE_GUILDS:
            return None
        return guild
    except Exception:
        guild = getattr(char.db, "char_class", None)
        if guild and guild != "Adventurer":
            return guild
        return None


def guild_level_for(char, guild):
    try:
        from world import guild_menu

        return max(1, int(guild_menu.guild_level_of(char, guild) or 1))
    except Exception:
        try:
            return max(1, int(getattr(char.db, "guild_level", 1) or 1))
        except Exception:
            return 1


def spike_fraction(char):
    """0.0 before the spike, up to 1.0 at Guild Level 10 from character Level 10."""
    if char is None or not hasattr(char, "db"):
        return 0.0
    if _level(char) < SPIKE_START_LEVEL:
        return 0.0
    guild = main_guild_of(char)
    if not guild:
        return 0.0
    gl = guild_level_for(char, guild)
    if gl <= SPIKE_GL_ZERO:
        return 0.0
    return min(1.0, (gl - SPIKE_GL_ZERO) / float(SPIKE_GL_FULL - SPIKE_GL_ZERO))


def martial_mult(char):
    guild = main_guild_of(char)
    if guild not in MARTIAL_GUILDS:
        return 1.0
    return 1.0 + MARTIAL_BONUS * spike_fraction(char)


def caster_mult(char):
    # Every main guild spell gets the caster spike, so guild spell damage
    # stays within the old 20% spread between guilds.
    if not main_guild_of(char):
        return 1.0
    return 1.0 + CASTER_BONUS * spike_fraction(char)


def crit_cap(level):
    """Sebastian 29 Dec: crits max at double the level; Level 1 max 5, Level 2 max 6."""
    lvl = max(1, int(level or 1))
    return (4 + lvl) if lvl <= 2 else 2 * lvl


def swing_cap(level):
    """Most damage one normal player swing can do at this character level."""
    from world import monster_grading

    return monster_grading.player_swing_cap(level)


def lift_martial_range(char, low, high):
    """Guild training tightens the swing range toward the level swing cap.

    At full spike the range becomes (cap - 2) to the cap, so a trained
    martial guild member lands near the cap on most swings.
    """
    frac = spike_fraction(char) if main_guild_of(char) in MARTIAL_GUILDS else 0.0
    if frac <= 0.0:
        return low, high
    cap = swing_cap(_level(char))
    if cap is None:
        return low, high
    low = max(low, int(round(low + frac * ((cap - 2) - low))))
    high = max(high, int(round(high + frac * (cap - high))))
    high = min(high, cap)
    return min(low, high), high
