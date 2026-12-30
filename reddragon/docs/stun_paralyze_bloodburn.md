# HOLM Stun, Paralyze, and Tunable Blood Burn

Implemented in `world/combat_control.py` and wired into `world/combat.py`, `world/blood_bar.py`, `world/spells.py`, and `commands/blood_bar.py`.

## 1. Stun System

- **Critical hits always stun**: Any landed critical hit (`is_crit=True`) applies stun (`chance = 1.0`). On huge raid bosses (`xp_value >= 500,000` or sovereign/divine boss flags), stun applies cleanly for 1 round and then grants a short escalating post-stun immunity window (2, 3, 4, capped at 5 rounds) so Martial Artists can interrupt big bosses without perma-locking Tiamat solo.
- **Innate stun chance**: Even without the `stun` skill or a martial guild, every non-crit melee hit has a `4%` (`0.04`) innate stun chance.
- **Guild stun scaling** (interpolated from level 1 to level 50+):
  - **Ironbound (Warrior)**: `+8%` to `+16%`
  - **Berserker / Bloodreaver**: `+10%` to `+18%`
  - **Ashen Fist (Martial Artist)**: `+16%` to `+30%`
- **DEX and skill mastery scaling**:
  - **Ashen Fist**: `+0.8%` per point of DEX above 10 (cap `+16%`) plus up to `+14%` at 100% `stun` skill (cap `+20%` with post-100% mastery). Total non-crit stun chance cap: `65%`. On crits with `DEX >= 18` and `stun >= 50%`, Ashen Fist applies 2 rounds of stun on non-raid mobs.
  - **Other guilds**: `+0.2%` per point of DEX above 10 (cap `+4%`) plus up to `+8%` at 100% `stun` skill (cap `+12%` with post-100% mastery). Non-crit cap: `45%` for Ironbound/Berserker, `30%` for standard guilds.
- **Room-lock integration**: Applying stun sets `mob.ndb.stunned_rounds`, `mob.ndb.stunned = True`, and `mob.ndb.stunned_until`, which automatically opens escape windows in `world/room_lock.py` (`_mob_in_escape_window`). Clearing stun resets all three flags.

## 2. Paralyze System (1 to 4 Rounds)

Paralyze is a distinct multi-round action lock (`mob.ndb.paralyzed_rounds`, 1 to 4 rounds) inflicted by dedicated skills and spells:

| Ability | Rounds | Base Chance |
| --- | --- | --- |
| `paralyze` | 2 to 4 | 78% |
| `hold person` | 2 to 4 | 75% |
| `nerve strike` | 1 to 3 | 72% |
| `mind shatter` | 1 to 3 | 70% |
| `static bind` | 1 to 3 | 70% |
| `frost prison` | 2 to 4 | 74% |
| `staggering chi` | 1 to 3 | 75% |
| `binding hex` | 2 to 4 | 72% |
| `petrifying gaze` | 2 to 4 | 76% |

- Paralyzed targets skip their combat turn in `world/combat.py` (`consume_control_turn`) until `paralyzed_rounds` reaches 0.
- Raid bosses (`>= 500k XP`) cap paralyze duration at 1 to 2 rounds and gain a 3-round post-paralyze immunity window after the bind fades.
- Casting any listed paralyze spell via `world/spells.py` (`_cast_single_target`) automatically rolls `combat_control.try_apply_paralyze`.

## 3. Tunable Blood Burn (Level 80+)

- Unlocks at `BLOOD_BURN_TUNABLE_LEVEL = 80`. Below level 80, `bloodburn set` refuses cleanly and standard manual Blood Burn applies.
- Commands (aliases `bloodburn`, `bburn`, `boom`, `bb`, `unleash`, `burnblood`):
  - `bloodburn list`: view all 7 tunable Blood Burn skills
  - `bloodburn set <skill>`: bind a skill to fire automatically when your Blood Bar hits 100% in combat (and when triggered manually)
  - `bloodburn status`: view current charge and tuned skill
  - `bloodburn clear`: return to manual default Blood Burn
- Available Blood Burn skills (capped at `4x level` damage for L80+ endgame spenders):
  - `blood_cleave` (3.6x + 65% splash to engaged foes)
  - `stunning_palm` (3.2x + guaranteed stun)
  - `crimson_siphon` (3.3x + restores 35% of damage as HP and 15% as SP)
  - `titan_rend` (4.2x + sunders target defenses for 3 rounds)
  - `arcane_overdrive` (3.8x scaled by INT/WIS + restores 25% max SP)
  - `iron_bulwark` (3.0x + 3-round crimson ward reducing incoming hits by 30%)
  - `execution_flurry` (4.0x, surging to 4.8x when target is below 35% HP)
