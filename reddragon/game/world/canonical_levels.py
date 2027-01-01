"""
Canonical HOLM Level Table (Levels 1 to 147 from DaranMadrox + Tapered Post-148 Curve).

Authoritative rules:
  - Levels 1 to 147 use the exact Adventurer & Guild XP costs from the
    DaranMadrox Islands of Myth table (with the 4 minor arithmetic typos in the
    source page's Sub Total / Grand Total columns corrected by exact sums).
  - Level 1 costs 0 Adv XP + 9 Guild XP (Sub Total = 9).
  - From Level 2 onward, Guild level XP equals Adv level XP (Sub Total = 2 * Adv).
  - For Level 148+, instead of a flat 100,000,000 cap, HOLM applies a smooth
    tapered upward curve that grows gradually from Level 147 (99,632,480) and
    caps cleanly at 1,000,000,000 (1 billion) XP per level.
"""

import math

LEVEL_CAP_XP = 1_000_000_000
POST_147_BASE_XP = 99_632_480
POST_147_TAPER_SCALE = 42.0
POST_147_TAPER_POWER = 1.15

# Exact Adventurer level XP payments for Levels 1 to 147 (DaranMadrox table).
ADV_LEVEL_TABLE = {
    1: 0, 2: 450, 3: 650, 4: 850, 5: 1050,
    6: 1232, 7: 2118, 8: 3373, 9: 5071, 10: 7285,
    11: 10094, 12: 13578, 13: 17816, 14: 22892, 15: 28890,
    16: 35896, 17: 43995, 18: 53276, 19: 63828, 20: 75741,
    21: 89106, 22: 104015, 23: 120562, 24: 138839, 25: 158941,
    26: 180964, 27: 205004, 28: 231158, 29: 259524, 30: 290199,
    31: 323283, 32: 358875, 33: 397076, 34: 437985, 35: 481705,
    36: 528338, 37: 577985, 38: 630750, 39: 686736, 40: 746048,
    41: 808789, 42: 875065, 43: 944981, 44: 1018643, 45: 1096156,
    46: 1177629, 47: 1263168, 48: 1352880, 49: 1466874, 50: 1545258,
    51: 1648140, 52: 1755631, 53: 1867838, 54: 1984873, 55: 2106844,
    56: 2248384, 57: 2396901, 58: 2552627, 59: 2715799, 60: 2886659,
    61: 3065454, 62: 3252434, 63: 3447857, 64: 3651984, 65: 3865082,
    66: 4087425, 67: 4319288, 68: 4560954, 69: 4812713, 70: 5074858,
    71: 5347690, 72: 5631512, 73: 5926637, 74: 6233381, 75: 6552067,
    76: 6883026, 77: 7226590, 78: 7583105, 79: 7952913, 80: 8336373,
    81: 8733845, 82: 9145693, 83: 9572295, 84: 10014030, 85: 10471286,
    86: 10944454, 87: 11433943, 88: 11940158, 89: 12463513, 90: 13004434,
    91: 13563353, 92: 14140705, 93: 14736939, 94: 15352509, 95: 15987877,
    96: 16643509, 97: 17319886, 98: 18017498, 99: 18736832, 100: 19478396,
    101: 20514218, 102: 21598204, 103: 22732340, 104: 23918672, 105: 25159326,
    106: 26456512, 107: 27812496, 108: 29229662, 109: 30710452, 110: 32257414,
    111: 33873180, 112: 35560468, 113: 37322116, 114: 39161048, 115: 41080296,
    116: 43082996, 117: 45172404, 118: 47351880, 119: 49624916, 120: 51995124,
    121: 53397272, 122: 54827092, 123: 56281860, 124: 57762808, 125: 59270196,
    126: 60804268, 127: 62365284, 128: 63953492, 129: 65569136, 130: 67212480,
    131: 68883768, 132: 70583264, 133: 72311200, 134: 74067864, 135: 75853472,
    136: 77668288, 137: 79512592, 138: 81386616, 139: 83290608, 140: 85224840,
    141: 87189568, 142: 89185032, 143: 91211496, 144: 93269224, 145: 95358448,
    146: 97479464, 147: 99632480,
}


def adv_xp_for_level(level):
    """Return the Adventurer level XP payment required to reach `level`.

    Level 1 costs 0 Adv XP.
    Levels 2 to 147 return the exact DaranMadrox table value.
    Levels 148+ follow a smooth tapered curve approaching and capped at 1,000,000,000 XP.
    """
    lvl = int(level)
    if lvl <= 1:
        return 0
    if lvl <= 147:
        return int(ADV_LEVEL_TABLE[lvl])
    k = lvl - 147
    # Smooth asymptotic taper from 99,632,480 toward 1,000,000,000.
    # Reaches ~111.8M at L148, ~756M at L200, ~946M at L250, and caps at 1B.
    frac = 1.0 - math.exp(-((k / POST_147_TAPER_SCALE) ** POST_147_TAPER_POWER))
    val = int(round(POST_147_BASE_XP + (LEVEL_CAP_XP - POST_147_BASE_XP) * frac))
    if lvl >= 350 or val >= LEVEL_CAP_XP - 500_000:
        return LEVEL_CAP_XP
    # Guarantee strict monotonic growth above L147 until cap is reached.
    return max(POST_147_BASE_XP + k, min(LEVEL_CAP_XP, val))


def guild_xp_for_level(level):
    """Return the Guild level XP payment required to reach `level`.

    Level 1 costs 9 Guild XP. From Level 2 onward, Guild XP equals Adv XP.
    """
    lvl = int(level)
    if lvl <= 0:
        return 0
    if lvl == 1:
        return 9
    return adv_xp_for_level(lvl)


def sub_total_xp_for_level(level):
    """Return combined Adv + Guild XP for `level`."""
    lvl = int(level)
    if lvl <= 0:
        return 0
    return adv_xp_for_level(lvl) + guild_xp_for_level(lvl)


def grand_total_xp_to_level(level):
    """Return exact cumulative Adv + Guild XP from Level 1 through `level`."""
    lvl = int(level)
    if lvl <= 0:
        return 0
    return sum(sub_total_xp_for_level(n) for n in range(1, lvl + 1))


def total_adv_xp_to_level(level):
    """Return cumulative Adventurer XP required to reach `level`."""
    lvl = int(level)
    if lvl <= 1:
        return 0
    return sum(adv_xp_for_level(n) for n in range(2, lvl + 1))


def level_for_total_adv_xp(total_xp, max_level=350):
    """Return the Adventurer level achieved for a given cumulative Adv XP total."""
    total_xp = max(0, int(total_xp))
    acc = 0
    current = 1
    for lvl in range(2, max_level + 1):
        step = adv_xp_for_level(lvl)
        if acc + step > total_xp:
            break
        acc += step
        current = lvl
    return current


def xp_to_next_adv(current_level):
    """Return Adv XP required to advance from `current_level` to `current_level + 1`."""
    return adv_xp_for_level(max(1, int(current_level)) + 1)


def xp_to_next_guild(current_guild_level):
    """Return Guild XP required to advance from `current_guild_level` to `current_guild_level + 1`."""
    return guild_xp_for_level(max(0, int(current_guild_level)) + 1)


def level_row(level):
    """Return a dict matching the DaranMadrox level table columns for `level`."""
    lvl = max(1, int(level))
    adv = adv_xp_for_level(lvl)
    guild = guild_xp_for_level(lvl)
    return {
        "level": lvl,
        "adv_level": adv,
        "guild_level": guild,
        "sub_total": adv + guild,
        "grand_total": grand_total_xp_to_level(lvl),
    }
