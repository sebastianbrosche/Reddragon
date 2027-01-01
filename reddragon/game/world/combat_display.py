
"""Islands of Myth combat display. These values never change actual damage."""

import math
import random
import re

ROUND_SEPARATOR = "--------|| New Round ||--------"

DEATH_VARIANTS = (
    "%s falls down DEAD!",
    "%s drops DEAD!",
    "%s collapses DEAD!",
    "%s goes down DEAD!",
)


def _hermite(t, x0, y0, m0, x1, y1, m1):
    h = float(x1 - x0)
    u = (t - x0) / h
    return ((2 * u**3 - 3 * u**2 + 1) * y0
            + (u**3 - 2 * u**2 + u) * h * m0
            + (-2 * u**3 + 3 * u**2) * y1
            + (u**3 - u**2) * h * m1)


def hp_for_tier(tier):
    """Smooth curve through (1,1), (2,2), (3,3), (7,26) and (11,53)."""
    t = max(0.0, float(tier))
    if t <= 3:
        return t
    if t <= 7:
        return _hermite(t, 3, 3, 1.0, 7, 26, 6.25)
    if t <= 11:
        return _hermite(t, 7, 26, 6.25, 11, 53, 7.25)
    x = t - 11
    return 53.0 + 7.25 * x + 0.25 * x * x


def damage_tier(damage):
    d = max(0.0, float(damage or 0))
    if d <= 3:
        return int(d)
    x = d - 53.0
    if x > 0:
        # Inverse of the quadratic continuation, for a close starting bound.
        estimate = 11.0 + (-7.25 + math.sqrt(7.25**2 + x)) / 0.5
        lo = max(11, int(estimate) - 1)
    else:
        lo = 3
    while hp_for_tier(lo + 1) <= d:
        lo += 1
    upper = lo + 1
    return max(4, upper if hp_for_tier(upper) - d < d - hp_for_tier(lo) else lo)


def damage_percent(damage, maximum):
    return int(round(100.0 * max(0.0, float(damage or 0)) / max(1.0, float(maximum or 1))))


def death_noun(target):
    from world import combat_prose
    if target is None:
        return "Foe"
    raw = str(combat_prose.short_combat_name(target) or "foe")
    raw = re.sub(r"\|(?:\[[^\]]*\]|.)", "", raw)
    words = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ]+(?:'[A-Za-z]+)?", raw)
    if not words:
        return "Foe"
    word = words[-1]
    word = word[:1].upper() + word[1:].lower()
    if len(word) + len(" drops DEAD!") > 36:
        candidates = []
        try:
            candidates = [
                getattr(target.db, "eco_species", None),
                getattr(target.db, "species", None),
            ]
        except Exception:
            pass
        for candidate in candidates:
            if isinstance(candidate, str) and candidate.isalpha() and len(candidate) + 12 <= 36:
                return candidate[:1].upper() + candidate[1:].lower()
        return "Foe"
    return word


def death_line(target, rng=None):
    noun = death_noun(target)
    choices = [v % noun for v in DEATH_VARIANTS if len(v % noun) <= 36]
    return (rng or random).choice(choices)


def colored_death_line(target, rng=None):
    return "|r%s|n" % death_line(target, rng)


def parse_death_line(text):
    for variant in DEATH_VARIANTS + ("%s falls to the ground DEAD!",):
        suffix = variant[2:]
        if text.endswith(suffix) and len(text) > len(suffix):
            return text[:-len(suffix)]
    return None


def record_solo_kill(char, xp):
    """Save a better solo kill and tell the player."""
    xp = int(xp or 0)
    if char is None or xp <= 0:
        return False
    previous = int(char.db.best_solo_kill_xp or 0)
    if xp <= previous:
        return False
    char.db.best_solo_kill_xp = xp
    char.msg("|530New solo kill XP record!|n")
    return True
