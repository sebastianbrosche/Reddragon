"""
Machine-readable XP pacing report and verdict for HOLM.

Run directly:
    python3 world/xp_report.py
"""

import json
import sys
from pathlib import Path

_GAME_ROOT = str(Path(__file__).resolve().parent.parent)
if _GAME_ROOT not in sys.path:
    sys.path.insert(0, _GAME_ROOT)

from world import canonical_levels as CL


def kills_for_step(required_xp, mob_xp, first_kill_bonus=False):
    xp = 0
    kills = 0
    while xp < required_xp:
        kills += 1
        xp += (mob_xp * 2) if (kills == 1 and first_kill_bonus) else mob_xp
    return kills


def generate_xp_report():
    l2 = CL.adv_xp_for_level(2)
    l3 = CL.adv_xp_for_level(3)
    l4 = CL.adv_xp_for_level(4)
    l5 = CL.adv_xp_for_level(5)
    l6 = CL.adv_xp_for_level(6)
    l7 = CL.adv_xp_for_level(7)

    kills_l2_bonus = kills_for_step(l2, 60, first_kill_bonus=True)
    kills_l2_plain = kills_for_step(l2, 60, first_kill_bonus=False)
    kills_l3 = kills_for_step(l3, 100, first_kill_bonus=False)
    kills_l4 = kills_for_step(l4, 110, first_kill_bonus=False)
    kills_l5 = kills_for_step(l5, 120, first_kill_bonus=False)

    checks = {
        "l1_to_l2_at_least_6_kills": kills_l2_bonus >= 6,
        "early_levels_strictly_increasing": (l2 < l3 < l4 < l5 < l6),
        "iom_curve_intact_l6_plus": (l6 == 1232 and l7 == 2118 and CL.adv_xp_for_level(10) == 7285),
        "guild_l2_matches_adv_l2": (CL.guild_xp_for_level(2) == l2),
    }
    verdict = "PASS" if all(checks.values()) else "FAIL"
    return {
        "verdict": verdict,
        "checks": checks,
        "early_levels_xp": {
            "2": l2,
            "3": l3,
            "4": l4,
            "5": l5,
            "6": l6,
        },
        "kills_needed": {
            "1_to_2_with_first_kill_bonus": kills_l2_bonus,
            "1_to_2_plain": kills_l2_plain,
            "2_to_3": kills_l3,
            "3_to_4": kills_l4,
            "4_to_5": kills_l5,
        },
    }


if __name__ == "__main__":
    rep = generate_xp_report()
    print(json.dumps(rep, indent=2, sort_keys=True))
    sys.exit(0 if rep["verdict"] == "PASS" else 1)
