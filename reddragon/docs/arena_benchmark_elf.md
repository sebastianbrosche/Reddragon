# HOLM Arena Benchmark: Elf Pass 3 (vs Human Pass 2 and Troll Pass 3)

30 December 2026. Following the widened INT/WIS caster scaling pass in `world/stat_engine.py` and the Elf innate instant-cast fix in `world/spell_chant.py`, all 16 main guilds were benchmarked at guild levels 5, 10, 15, and 20 (64 runs per race) across the L1 to L40 neutral corridor for both **Troll Pass 3** and **Elf Pass 3**, and compared against the unchanged **Human Pass 2** 1.00x baseline.

Reproduce:
- `cd /workspace/reddragon/game && ../venv/bin/python -m world.benchmark_arena --race Troll --max-tier 40 --out /tmp/arena_troll_pass3.json`
- `cd /workspace/reddragon/game && ../venv/bin/python -m world.benchmark_arena --race Elf --max-tier 40 --out /tmp/arena_elf_pass3.json`

## INT/WIS stat_engine.py tuning applied before Pass 3

Human (INT 10, WIS 10) stays at exact `1.00x` on all three curves:

| Metric | Old formula | New formula (relative to baseline 10) | Human (10/10) | Troll (6/6) | Elf (INT 10 / WIS 13) |
| --- | --- | --- | ---: | ---: | ---: |
| `spell_multiplier` | `1.0 + 0.04 * mod` (`0.75..1.50`) | `1.0 + 0.07 * (stat - 10)` (`0.55..1.80`) | `1.00x` | `0.72x` (-28%) | `1.21x` WIS / `1.00x` INT |
| `sp_pool_multiplier` / `max_sp` | flat `(WIS - 10) * 2` SP | `1.0 + 0.05*(WIS-10) + 0.03*(INT-10)` (`0.55..1.75`) | `1.00x` (218 SP @ L20) | `0.68x` (148 SP @ L20) | `1.15x` (251 SP @ L20) |
| `sp_regen_multiplier` / `sp_regen_amount` | `base + mod(WIS)` | `base * (1.0 + 0.06*(WIS-10) + 0.025*(INT-10))` (`0.45..1.80`) | `1.00x` (26 SP/tick @ L20) | `0.66x` (12 SP/tick @ L20) | `1.18x` (35 SP/tick @ L20) |

Additional fixes shipped with Pass 3:
- **`world/spell_chant.py`**: `start()` now calls `instant_chance(char)` instead of recomputing mastery-only instant chance, so Elf's innate `+5%` instant-cast bonus fires cleanly in both live combat and the arena.
- **`world/benchmark_arena.py`**: Added `race_exp_multiplier`, `effective_xp_per_minute`, and `overall_effective_xp_per_minute` (applying `races.exp_multiplier`: Human `1.00x`, Elf `0.93x`, Troll `0.87x`) alongside raw standardized `xp_per_minute`.

## Elf racial profile

- **Baseline stats**: STR 10 (0), DEX 11 (+1), CON 10 (0), INT 10 (0), WIS 13 (+3), CHA 13 (+3).
- **Racial XP multiplier**: `93%` (`0.93x`, vs Human `1.00x` and Troll `0.87x`).
- **Racial perk**: `+5%` innate instant-cast chance on chanted spells (skips chant delay completely when triggered).

## Cross-race summary: Human Pass 2 vs Troll Pass 3 vs Elf Pass 3

| Level | Race | Top Guild (Raw XP/min) | Median Raw XP/min | Median Eff. XP/min | Bottom Guild (Raw XP/min) | Fighters vs Human (Raw / Eff) | Casters vs Human (Raw / Eff) | Dawn / Aegis vs Evoker |
| ---: | --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| L5 | Human P2 (1.00x) | Sylvan Warden (405) | 338 | 338 | Ashen Fist (171) | 100% / 100% | 100% / 100% | 51% / 55% |
| L5 | Troll P3 (0.87x) | Sylvan Warden (415) | 329 | 286 | Dawnweaver (183) | 138% / 120% | 93% / 81% | 56% / 57% |
| L5 | Elf P3 (0.93x) | Sylvan Warden (570) | 362 | 337 | Ashen Fist (171) | 100% / 93% | 108% / 100% | 50% / 49% |
| L10 | Human P2 (1.00x) | Gilded Troupe (1,804) | 866 | 866 | Dawnweaver (459) | 100% / 100% | 100% / 100% | 54% / 57% |
| L10 | Troll P3 (0.87x) | Gilded Troupe (1,472) | 812 | 707 | Dawnweaver (395) | 137% / 119% | 94% / 81% | 47% / 51% |
| L10 | Elf P3 (0.93x) | Gilded Troupe (1,920) | 925 | 861 | Dawnweaver (432) | 100% / 93% | 103% / 96% | 47% / 54% |
| L15 | Human P2 (1.00x) | Coven of Mind (5,151) | 3,081 | 3,081 | Ironbound (1,014) | 100% / 100% | 100% / 100% | 54% / 43% |
| L15 | Troll P3 (0.87x) | Coven of Mind (3,462) | 2,089 | 1,817 | Ironbound (1,147) | 126% / 110% | 78% / 68% | 47% / 44% |
| L15 | Elf P3 (0.93x) | Grovekeeper (5,829) | 2,986 | 2,777 | Ironbound (1,014) | 100% / 93% | 99% / 92% | 70% / 48% |
| L20 | Human P2 (1.00x) | Ossuary (9,703) | 4,214 | 4,214 | Ironbound (1,596) | 100% / 100% | 100% / 100% | 60% / 45% |
| L20 | Troll P3 (0.87x) | Ossuary (6,646) | 2,990 | 2,601 | Paladin (1,526) | 107% / 93% | 68% / 59% | 50% / 47% |
| L20 | Elf P3 (0.93x) | Ossuary (10,387) | 4,918 | 4,574 | Ironbound (1,596) | 100% / 93% | 99% / 92% | 63% / 41% |

## Troll Pass 2 vs Troll Pass 3 verification

Confirming the INT/WIS rebalance fixed Troll casters without hurting Troll fighters:

| Level | Troll Fighters vs Human (P2 -> P3 Raw) | Troll Casters vs Human (P2 -> P3 Raw) | Troll Casters Eff. (x0.87) vs Human |
| ---: | ---: | ---: | ---: |
| L5 | 138% -> 138% | 126% -> 93% | 81% |
| L10 | 137% -> 137% | 124% -> 94% | 81% |
| L15 | 126% -> 126% | 113% -> 78% | 68% |
| L20 | 107% -> 107% | 104% -> 68% | 59% |

## Full Elf Pass 3 results

### Guild level 5

| Rank | Guild | Role | Kit | Highest tier (Elf / Human / Troll) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.93) | vs Human Raw | vs Troll P3 Raw | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Sylvan Warden | hybrid | willow roots | L18 / L19 / L17 | 8.12 | 0.35 | 570 | 530 | 141% | 137% | 13.5% | 85.8% | 1 | death |
| 2 | Cosmologist | caster | crimson tide | L17 / L16 / L17 | 8.41 | 0.28 | 430 | 400 | 108% | 117% | 13.8% | 88.0% | 1 | death |
| 3 | Grovekeeper | caster | hurl boulder | L16 / L16 / L16 | 6.93 | 0.34 | 424 | 394 | 119% | 129% | 14.3% | 87.9% | 1 | death |
| 4 | Paladin | hybrid | dawn judgment | L18 / L16 / L16 | 8.50 | 0.23 | 417 | 387 | 111% | 123% | 13.5% | 89.4% | 0 | bounce_cap |
| 5 | Ossuary | caster | harm body | L18 / L18 / L16 | 9.36 | 0.23 | 383 | 357 | 108% | 118% | 11.1% | 89.1% | 1 | death |
| 6 | Arcane Evoker | caster | prismatic bolt | L17 / L16 / L17 | 9.53 | 0.25 | 381 | 354 | 111% | 117% | 11.9% | 88.0% | 1 | death |
| 7 | Inquisitor of Dusk | caster | arrow of light | L18 / L17 / L17 | 9.71 | 0.21 | 380 | 353 | 108% | 116% | 13.8% | 89.3% | 1 | death |
| 8 | Coven of Mind | caster | mind lance | L17 / L18 / L16 | 9.06 | 0.24 | 369 | 343 | 94% | 106% | 10.9% | 89.0% | 1 | death |
| 9 | Stormbinder | caster | magma boulder | L18 / L16 / L17 | 8.82 | 0.22 | 356 | 331 | 107% | 104% | 13.3% | 90.0% | 0 | bounce_cap |
| 10 | Gilded Troupe | hybrid | vaulting strike | L13 / L13 / L15 | 14.92 | 0.30 | 254 | 237 | 100% | 70% | 0.0% | 75.8% | 0 | round_cap |
| 11 | Shapeshifter | hybrid | rending bite | L14 / L14 / L15 | 16.00 | 0.25 | 227 | 211 | 103% | 76% | 0.0% | 78.5% | 0 | round_cap |
| 12 | Nightblade | fighter | backstab | L14 / L14 / L15 | 15.84 | 0.22 | 202 | 188 | 97% | 61% | 0.0% | 81.0% | 0 | round_cap |
| 13 | Dawnweaver | support | arrow of light | L14 / L14 / L11 | 15.04 | 0.19 | 192 | 178 | 110% | 105% | 15.4% | 84.6% | 0 | bounce_cap |
| 14 | Aegisweaver | support | disrupt arcana | L15 / L14 / L13 | 13.48 | 0.18 | 188 | 175 | 100% | 102% | 12.8% | 87.3% | 0 | bounce_cap |
| 15 | Ironbound | fighter | cleave | L12 / L12 / L14 | 12.43 | 0.25 | 172 | 160 | 100% | 74% | 0.0% | 83.2% | 0 | bounce_cap |
| 16 | Ashen Fist | fighter | tiger claw | L13 / L13 / L15 | 13.26 | 0.21 | 171 | 159 | 100% | 72% | 0.0% | 84.4% | 0 | bounce_cap |

### Guild level 10

| Rank | Guild | Role | Kit | Highest tier (Elf / Human / Troll) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.93) | vs Human Raw | vs Troll P3 Raw | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Gilded Troupe | hybrid | allegory of athol | L25 / L25 / L24 | 11.05 | 0.38 | 1,920 | 1,786 | 106% | 131% | 16.9% | 78.8% | 1 | death |
| 2 | Sylvan Warden | hybrid | storm infusion | L26 / L25 / L23 | 11.07 | 0.31 | 1,848 | 1,719 | 124% | 173% | 15.1% | 82.7% | 1 | death |
| 3 | Cosmologist | caster | zenith flare | L25 / L22 / L24 | 9.13 | 0.22 | 1,174 | 1,092 | 108% | 120% | 11.2% | 89.8% | 1 | death |
| 4 | Grovekeeper | caster | hurl boulder | L21 / L22 / L23 | 7.57 | 0.33 | 1,122 | 1,044 | 119% | 151% | 14.1% | 87.5% | 1 | death |
| 5 | Inquisitor of Dusk | caster | hand of balance | L21 / L23 / L24 | 7.70 | 0.31 | 1,077 | 1,002 | 107% | 108% | 14.0% | 87.5% | 1 | death |
| 6 | Shapeshifter | hybrid | caustic gale | L24 / L21 / L22 | 11.03 | 0.23 | 1,066 | 992 | 123% | 138% | 14.2% | 87.0% | 1 | death |
| 7 | Stormbinder | caster | magma boulder | L22 / L25 / L23 | 8.71 | 0.26 | 947 | 880 | 111% | 106% | 12.6% | 88.5% | 1 | death |
| 8 | Ossuary | caster | mind rend | L23 / L23 / L23 | 9.21 | 0.21 | 931 | 865 | 102% | 109% | 10.5% | 90.1% | 1 | death |
| 9 | Arcane Evoker | caster | force lance | L24 / L24 / L22 | 9.43 | 0.20 | 920 | 856 | 109% | 109% | 11.0% | 90.2% | 1 | death |
| 10 | Coven of Mind | caster | mind lance | L23 / L22 / L19 | 10.64 | 0.22 | 901 | 838 | 104% | 124% | 10.3% | 87.6% | 0 | bounce_cap |
| 11 | Paladin | hybrid | arrow of light | L21 / L21 / L22 | 8.90 | 0.26 | 879 | 817 | 99% | 111% | 14.3% | 88.5% | 1 | death |
| 12 | Nightblade | fighter | throat strike | L23 / L23 / L23 | 16.42 | 0.16 | 659 | 613 | 103% | 79% | 0.0% | 86.2% | 1 | death |
| 13 | Ashen Fist | fighter | wyrm palm | L21 / L21 / L21 | 14.48 | 0.17 | 557 | 518 | 100% | 73% | 0.0% | 86.9% | 0 | bounce_cap |
| 14 | Aegisweaver | support | spellbreaker | L21 / L21 / L19 | 14.21 | 0.15 | 495 | 460 | 102% | 114% | 12.0% | 88.4% | 0 | bounce_cap |
| 15 | Ironbound | fighter | blade dance | L20 / L20 / L21 | 13.52 | 0.17 | 492 | 458 | 100% | 78% | 0.0% | 87.6% | 0 | bounce_cap |
| 16 | Dawnweaver | support | arrow of light | L18 / L19 / L17 | 15.08 | 0.18 | 432 | 402 | 94% | 109% | 14.4% | 85.1% | 0 | bounce_cap |

### Guild level 15

| Rank | Guild | Role | Kit | Highest tier (Elf / Human / Troll) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.93) | vs Human Raw | vs Troll P3 Raw | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Grovekeeper | caster | hurl boulder | L30 / L31 / L33 | 5.92 | 0.53 | 5,829 | 5,421 | 122% | 204% | 21.5% | 84.2% | 1 | death |
| 2 | Coven of Mind | caster | mind shatter | L34 / L29 / L32 | 7.40 | 0.33 | 4,843 | 4,504 | 94% | 140% | 15.6% | 87.4% | 1 | death |
| 3 | Cosmologist | caster | solar lance | L28 / L30 / L29 | 4.94 | 0.46 | 4,212 | 3,917 | 106% | 122% | 15.1% | 88.7% | 1 | death |
| 4 | Inquisitor of Dusk | caster | censure | L27 / L28 / L29 | 5.09 | 0.47 | 3,966 | 3,688 | 103% | 129% | 18.9% | 87.9% | 1 | death |
| 5 | Stormbinder | caster | flame blade | L26 / L28 / L27 | 4.79 | 0.51 | 3,760 | 3,497 | 98% | 120% | 14.0% | 87.6% | 1 | death |
| 6 | Ossuary | caster | mind blast | L30 / L31 / L33 | 5.68 | 0.34 | 3,627 | 3,373 | 101% | 116% | 14.0% | 90.0% | 1 | death |
| 7 | Arcane Evoker | caster | concussive force | L29 / L30 / L32 | 5.43 | 0.37 | 3,614 | 3,361 | 88% | 112% | 14.3% | 89.6% | 1 | death |
| 8 | Gilded Troupe | hybrid | allegory of athol | L32 / L31 / L29 | 15.39 | 0.26 | 3,183 | 2,961 | 96% | 135% | 15.1% | 79.2% | 0 | round_cap |
| 9 | Sylvan Warden | hybrid | call wolf | L29 / L27 / L26 | 12.92 | 0.28 | 2,789 | 2,594 | 98% | 154% | 14.7% | 81.8% | 1 | death |
| 10 | Dawnweaver | support | hand of balance | L31 / L30 / L27 | 13.95 | 0.21 | 2,516 | 2,339 | 113% | 165% | 22.1% | 85.2% | 1 | death |
| 11 | Paladin | hybrid | hand of balance | L24 / L26 / L26 | 10.36 | 0.35 | 2,104 | 1,957 | 153% | 162% | 15.1% | 81.8% | 1 | death |
| 12 | Aegisweaver | support | magic blast | L28 / L27 / L27 | 10.44 | 0.19 | 1,749 | 1,626 | 98% | 123% | 13.4% | 89.6% | 0 | bounce_cap |
| 13 | Shapeshifter | hybrid | caustic cyclone | L26 / L29 / L26 | 14.07 | 0.21 | 1,585 | 1,474 | 108% | 129% | 14.3% | 85.3% | 1 | death |
| 14 | Nightblade | fighter | artery slash | L27 / L27 / L27 | 17.38 | 0.16 | 1,344 | 1,250 | 100% | 84% | 0.0% | 85.7% | 0 | bounce_cap |
| 15 | Ashen Fist | fighter | wyrm palm | L25 / L25 / L27 | 15.61 | 0.15 | 1,074 | 999 | 100% | 79% | 0.0% | 87.5% | 0 | bounce_cap |
| 16 | Ironbound | fighter | bladed fury | L25 / L25 / L26 | 15.30 | 0.15 | 1,014 | 943 | 100% | 88% | 0.0% | 88.0% | 1 | death |

### Guild level 20

| Rank | Guild | Role | Kit | Highest tier (Elf / Human / Troll) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.93) | vs Human Raw | vs Troll P3 Raw | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Ossuary | caster | soul harvest | L39 / L36 / L38 | 7.87 | 0.40 | 10,387 | 9,660 | 107% | 156% | 17.6% | 84.2% | 1 | death |
| 2 | Coven of Mind | caster | mental collapse | L35 / L37 / L36 | 6.63 | 0.42 | 8,456 | 7,864 | 112% | 160% | 17.6% | 85.6% | 1 | death |
| 3 | Grovekeeper | caster | gem blast | L39 / L40 / L36 | 9.07 | 0.27 | 7,124 | 6,625 | 99% | 135% | 18.5% | 87.4% | 1 | death |
| 4 | Inquisitor of Dusk | caster | unravelling verdict | L40 / L36 / L38 | 8.91 | 0.26 | 7,120 | 6,621 | 98% | 147% | 17.6% | 88.2% | 0 | cleared_cap |
| 5 | Arcane Evoker | caster | void disintegration | L30 / L36 / L33 | 4.93 | 0.50 | 6,670 | 6,203 | 119% | 137% | 13.8% | 87.3% | 1 | death |
| 6 | Cosmologist | caster | comet strike | L32 / L33 / L31 | 5.56 | 0.36 | 5,847 | 5,438 | 95% | 132% | 14.1% | 89.7% | 1 | death |
| 7 | Stormbinder | caster | flame blade | L31 / L33 / L33 | 6.21 | 0.40 | 5,732 | 5,331 | 104% | 131% | 13.6% | 87.5% | 1 | death |
| 8 | Gilded Troupe | hybrid | allegory of athol | L40 / L35 / L30 | 20.85 | 0.21 | 5,607 | 5,214 | 125% | 176% | 14.2% | 78.3% | 0 | cleared_cap |
| 9 | Dawnweaver | support | solar flare | L35 / L33 / L32 | 15.03 | 0.22 | 4,230 | 3,934 | 126% | 173% | 21.9% | 83.5% | 1 | death |
| 10 | Sylvan Warden | hybrid | call bear | L36 / L39 / L33 | 15.95 | 0.18 | 3,950 | 3,673 | 101% | 142% | 13.6% | 85.1% | 1 | death |
| 11 | Aegisweaver | support | nullify bolt | L32 / L34 / L29 | 11.72 | 0.17 | 2,712 | 2,522 | 106% | 118% | 13.1% | 90.2% | 1 | death |
| 12 | Nightblade | fighter | shadow execution | L28 / L28 / L31 | 16.00 | 0.19 | 2,232 | 2,076 | 100% | 90% | 0.0% | 84.3% | 1 | death |
| 13 | Paladin | hybrid | hand of balance | L30 / L30 / L28 | 13.89 | 0.15 | 2,082 | 1,936 | 97% | 136% | 12.9% | 88.7% | 0 | bounce_cap |
| 14 | Shapeshifter | hybrid | caustic cyclone | L30 / L31 / L28 | 16.59 | 0.15 | 2,062 | 1,918 | 105% | 130% | 12.8% | 86.7% | 0 | bounce_cap |
| 15 | Ashen Fist | fighter | fists of legend | L28 / L28 / L31 | 16.04 | 0.16 | 1,854 | 1,724 | 100% | 93% | 0.0% | 86.7% | 1 | death |
| 16 | Ironbound | fighter | deathblow | L28 / L28 / L28 | 16.00 | 0.14 | 1,596 | 1,484 | 100% | 91% | 0.0% | 88.4% | 1 | death |

## Key takeaways and rebalance recommendations before Race Pass 4

1. **The Fighter vs Caster racial triangle is now real**: Troll pure fighters stay kings of melee sustain (138% of Human at L5, 137% at L10, 126% at L15, 107% raw at L20, clearing L31 vs L28), while Troll casters dropped from 104% to 126% of Human down to **93% at L5/L10, 78% at L15, and 68% raw (59% effective) at L20**. Meanwhile, Elf casters beat Troll casters by **+31% to +76% raw** at L20 and lead Human on WIS-school and sustain-heavy casters (L5 Sylvan Warden +41%, L10 Sylvan Warden +24%, L10 Shapeshifter +23%, L10 Grovekeeper +19%, L15 Grovekeeper #1 overall at 5,829 XP/min, L20 Gilded Troupe +25%, L20 Arcane Evoker +19%).
2. **Recommendation 1 (high priority): Expand `WIS_SPELLS` in `world/stat_engine.py`**: Several signature nature, holy, bardic, and abjuration spells (`arrow of light`, `solar flare`, `gem blast`, `call bear`, `caustic cyclone`, `hand of balance`, `allegory of athol`, `spellbreaker`, `nullify bolt`) are not listed in `WIS_SPELLS`, so `spell_school_stat()` falls back to `INT`. Adding them to `WIS_SPELLS` will give WIS races (Elf, Ent) their intended +21% damage/healing edge on high-level holy, druid, and bardic kits while keeping INT races (Thrikhren, Mindflayer, Gnome) supreme on arcane, psionic, and necromancy kits.
3. **Recommendation 2 (high priority): Close the L15/L20 pure-fighter vs caster gap**: At L20, pure fighters (Ironbound 1,596, Ashen Fist 1,854, Nightblade 2,232 on Human/Elf) still trail casters (median 4,918 to 10,387 XP/min) by ~2.5x to 3.5x and stall at L28 vs casters reaching L35 to L40. Scaling mid-to-high-level weapon damage bonuses and fighter strike multipliers from L12 upward will narrow that gap without nerfing caster burst.
4. **Recommendation 3 (medium priority): Tune Ossuary `soul harvest` and smooth DEX scaling**: Ossuary (`soul harvest`) still leads L20 at 10,387 XP/min on Elf (9,703 on Human) because HP drain bypasses HP rest ticks; a modest drain cap or higher SP cost will align it with Coven of Mind and Grovekeeper. Separately, Elf's DEX 11 currently floors to `mod = (11 - 10) // 2 = 0`, giving Elf Nightblade zero dodge/finesse edge over Human DEX 10; switching finesse accuracy/dodge to smooth per-point DEX scaling will make DEX 11+ races feel agile immediately.
5. **Support guilds remain in a healthy band**: Elf Dawnweaver solos at 50% (L5), 47% (L10), 70% (L15), and 63% (L20) of Elf Arcane Evoker, and Elf Aegisweaver solos at 41% to 54% across all four checkpoints.
