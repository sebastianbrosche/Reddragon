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

PURE_FIGHTER_GUILDS = frozenset(("Ironbound", "Ashen Fist", "Nightblade"))
AGILE_FIGHTER_GUILDS = frozenset(("Ashen Fist", "Nightblade"))
PURE_FIGHTER_STRIKE_START_LEVEL = 12
IRONBOUND_MITIGATION_START_LEVEL = 12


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


def is_pure_fighter(char):
    """True when the character's main guild is a zero-SP pure fighter."""
    return main_guild_of(char) in PURE_FIGHTER_GUILDS


def pure_fighter_strike_mult(char):
    """L12+ strike scaling for pure fighters based on level and wielded weapon bonus.

    Levels 1 to 11 stay at exact 1.00x so Gnosis and early combat are untouched.
    From Level 12 upward, pure fighters scale with level and weapon quality so
    their zero-SP strikes push past L28 into L30+ while casters keep burst speed.
    """
    if not is_pure_fighter(char):
        return 1.0
    lvl = _level(char)
    if lvl < PURE_FIGHTER_STRIKE_START_LEVEL:
        return 1.0
    lvl_bonus = min(1.20, 0.04 * (lvl - 11))
    w_bonus = 0
    try:
        from world import combat as _combat

        w_bonus = int(_combat.weapon_bonus(char) or 0)
    except Exception:
        w_bonus = 0
    weapon_scale = min(0.35, max(0, w_bonus - 4) * 0.03)
    dex_scale = 0.0
    if main_guild_of(char) in AGILE_FIGHTER_GUILDS:
        try:
            from world import stat_engine as _se

            dex_delta = int(_se.stat(char, "DEX")) - 10
            dex_scale = max(-0.20, min(0.16, 0.04 * dex_delta))
        except Exception:
            dex_scale = 0.0
    return max(0.75, 1.0 + lvl_bonus + weapon_scale + dex_scale)


def strike_cap(char, crit=False):
    """Damage ceiling for an active strike skill.

    Below Level 12 (or for non-pure-fighters), preserves the classic 2x level
    crit cap (normal strikes cap at crit_cap - 2). From Level 12 upward, pure
    fighters gain a smooth level and stat-scaled strike ceiling so L15 to L20+
    weapons and racial STR/DEX actually shine instead of clipping at 38 to 40.
    """
    lvl = _level(char)
    base_cap = crit_cap(lvl)
    if not is_pure_fighter(char) or lvl < PURE_FIGHTER_STRIKE_START_LEVEL:
        return base_cap if crit else max(1, base_cap - 2)
    extra_lvl = lvl - 11
    stat_bonus = 0
    try:
        from world import stat_engine as _se

        dmg_mod = _se.melee_damage_bonus(char)
        if main_guild_of(char) in AGILE_FIGHTER_GUILDS:
            dex_val = int(_se.stat(char, "DEX"))
            if dex_val < 10:
                dmg_mod = min(dmg_mod, (dex_val - 10) // 2)
        stat_bonus = int(round(dmg_mod * (0.25 * extra_lvl)))
    except Exception:
        stat_bonus = 0
    normal_cap = max(base_cap - 2, (base_cap - 2) + int(round(3.6 * extra_lvl)) + stat_bonus)
    if crit:
        return max(base_cap, int(round(normal_cap * 1.32)))
    return normal_cap


def ironbound_physical_mitigation(char):
    """Modest passive physical damage mitigation for Ironbound from Level 12 upward.

    Levels 1 to 11 stay at 0.0 so Gnosis and early combat are untouched.
    From Level 12 upward, Ironbound's heavy armor and shield discipline shave
    incoming physical monster damage smoothly (up to 28% at high levels), letting
    the pure tank push L33 to L34 alongside Nightblade and Ashen Fist without
    turning it into a caster-tier nuker.
    """
    guild = main_guild_of(char)
    lvl = _level(char)
    if lvl < IRONBOUND_MITIGATION_START_LEVEL:
        return 0.0
    if guild == "Ironbound":
        return min(0.28, 0.028 * (lvl - 11))
    if guild == "Paladin":
        return min(0.15, 0.015 * (lvl - 11))
    return 0.0
