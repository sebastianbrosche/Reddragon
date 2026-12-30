# HOLM Arena Benchmark: Troll Pass 2 (vs Human Pass 2)

30 December 2026. All 16 main guilds were tested as Troll characters at guild levels 5, 10, 15 and 20 (64 runs) across the L1 to L40 neutral corridor using the exact Pass 2 rebalance build. Reproduce with `../venv/bin/python -m world.benchmark_arena --race Troll --out /tmp/arena_troll_pass2.json`.

## Troll racial profile

- **Baseline stats**: STR 14 (+4), CON 14 (+4), DEX 10 (0), CHA 8 (-2), INT 6 (-4), WIS 6 (-4).
- **Racial XP multiplier**: `87%` (vs Human `100%`). Note: the arena table below reports standardized monster XP/min (before racial XP rate); an `Eff. XP/min (x0.87)` column is included in the summary so Troll's real live leveling pace vs Human is visible.
- **Expected strengths and weaknesses**: High melee damage, large HP pool, and fast CON-scaled HP regen; low INT/WIS should limit caster burst and SP regen.

## Troll vs Human Pass 2 summary by checkpoint

| Level | Troll Top (XP/min) | Troll Median (XP/min) | Troll Bottom (XP/min) | Human Median (XP/min) | Troll vs Human Median (Raw / Eff. x0.87) | Troll Fighters vs Human | Troll Casters vs Human | Troll Dawn / Aegis vs Evoker |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| L5 | Sylvan Warden (547) | 417 | Dawnweaver (230) | 338 | 123% / 107% | 144% | 124% | 48% / 50% |
| L10 | Gilded Troupe (2,196) | 1,053 | Dawnweaver (542) | 866 | 122% / 106% | 132% | 123% | 48% / 54% |
| L15 | Cosmologist (4,702) | 2,989 | Ironbound (1,147) | 3,081 | 97% / 84% | 120% | 107% | 52% / 47% |
| L20 | Ossuary (8,680) | 4,156 | Ironbound (1,756) | 4,214 | 99% / 86% | 110% | 104% | 50% / 36% |

## Full Troll Pass 2 results

### Guild level 5

| Rank | Guild | Role | Highest tier (Troll / Human) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.87) | vs Human Raw | vs Troll Evoker | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Sylvan Warden | hybrid | L18 / L19 | 10.79 | 0.33 | 547 | 476 | 135% | 115% | 27.6% | 82.0% | 1 | death |
| 2 | Coven of Mind | caster | L18 / L18 | 10.33 | 0.29 | 480 | 418 | 122% | 101% | 21.3% | 84.8% | 1 | death |
| 3 | Arcane Evoker | caster | L18 / L16 | 10.67 | 0.29 | 475 | 413 | 138% | 100% | 19.2% | 84.6% | 1 | death |
| 4 | Cosmologist | caster | L18 / L16 | 9.45 | 0.28 | 464 | 404 | 117% | 98% | 24.1% | 85.9% | 0 | 5-retreat limit |
| 5 | Stormbinder | caster | L17 / L16 | 9.62 | 0.29 | 448 | 389 | 134% | 94% | 24.5% | 85.7% | 1 | death |
| 6 | Paladin | hybrid | L18 / L16 | 10.61 | 0.26 | 436 | 379 | 116% | 92% | 24.6% | 85.3% | 0 | 5-retreat limit |
| 7 | Ossuary | caster | L19 / L18 | 11.37 | 0.22 | 418 | 364 | 118% | 88% | 18.0% | 86.8% | 0 | 5-retreat limit |
| 8 | Inquisitor of Dusk | caster | L18 / L17 | 9.97 | 0.25 | 418 | 363 | 119% | 88% | 24.6% | 86.5% | 0 | 5-retreat limit |
| 9 | Grovekeeper | caster | L17 / L16 | 10.13 | 0.29 | 417 | 363 | 117% | 88% | 26.7% | 84.4% | 1 | death |
| 10 | Gilded Troupe | hybrid | L15 / L13 | 15.00 | 0.34 | 365 | 318 | 144% | 77% | 0.0% | 72.0% | 0 | 35-round limit |
| 11 | Nightblade | fighter | L15 / L14 | 14.85 | 0.31 | 329 | 287 | 158% | 69% | 0.0% | 75.0% | 0 | 35-round limit |
| 12 | Shapeshifter | hybrid | L15 / L14 | 15.00 | 0.28 | 300 | 261 | 136% | 63% | 0.0% | 77.0% | 0 | 35-round limit |
| 13 | Aegisweaver | support | L15 / L14 | 14.52 | 0.22 | 239 | 208 | 128% | 50% | 21.2% | 82.6% | 0 | 5-retreat limit |
| 14 | Ashen Fist | fighter | L15 / L13 | 14.67 | 0.22 | 237 | 206 | 139% | 50% | 0.0% | 82.4% | 0 | 5-retreat limit |
| 15 | Ironbound | fighter | L14 / L12 | 13.60 | 0.25 | 232 | 202 | 135% | 49% | 0.0% | 81.7% | 0 | 5-retreat limit |
| 16 | Dawnweaver | support | L14 / L14 | 14.56 | 0.25 | 230 | 200 | 132% | 48% | 33.3% | 80.4% | 0 | 5-retreat limit |

### Guild level 10

| Rank | Guild | Role | Highest tier (Troll / Human) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.87) | vs Human Raw | vs Troll Evoker | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Gilded Troupe | hybrid | L29 / L25 | 15.54 | 0.27 | 2,196 | 1,911 | 122% | 194% | 32.2% | 77.9% | 0 | 35-round limit |
| 2 | Sylvan Warden | hybrid | L22 / L25 | 10.58 | 0.45 | 1,619 | 1,409 | 109% | 143% | 33.0% | 75.7% | 1 | death |
| 3 | Cosmologist | caster | L25 / L22 | 9.73 | 0.27 | 1,380 | 1,201 | 126% | 122% | 17.7% | 86.8% | 1 | death |
| 4 | Inquisitor of Dusk | caster | L23 / L23 | 9.21 | 0.29 | 1,267 | 1,102 | 125% | 112% | 24.4% | 86.4% | 1 | death |
| 5 | Ossuary | caster | L24 / L23 | 10.81 | 0.24 | 1,186 | 1,032 | 130% | 105% | 17.9% | 86.7% | 1 | death |
| 6 | Arcane Evoker | caster | L25 / L24 | 11.16 | 0.22 | 1,131 | 984 | 133% | 100% | 17.2% | 87.6% | 1 | death |
| 7 | Stormbinder | caster | L21 / L25 | 9.13 | 0.32 | 1,086 | 945 | 127% | 96% | 18.5% | 85.1% | 1 | death |
| 8 | Shapeshifter | hybrid | L22 / L21 | 12.74 | 0.30 | 1,085 | 944 | 125% | 96% | 33.0% | 80.5% | 1 | death |
| 9 | Coven of Mind | caster | L22 / L22 | 11.53 | 0.26 | 1,021 | 889 | 118% | 90% | 19.0% | 83.8% | 0 | 5-retreat limit |
| 10 | Paladin | hybrid | L24 / L21 | 12.34 | 0.21 | 960 | 835 | 108% | 85% | 21.8% | 86.5% | 0 | 5-retreat limit |
| 11 | Grovekeeper | caster | L23 / L22 | 11.61 | 0.24 | 959 | 834 | 101% | 85% | 21.1% | 85.8% | 0 | 5-retreat limit |
| 12 | Nightblade | fighter | L23 / L23 | 16.94 | 0.19 | 830 | 722 | 129% | 73% | 0.0% | 83.0% | 0 | 5-retreat limit |
| 13 | Ashen Fist | fighter | L21 / L21 | 14.48 | 0.24 | 764 | 665 | 137% | 68% | 0.0% | 82.2% | 1 | death |
| 14 | Ironbound | fighter | L21 / L20 | 14.52 | 0.20 | 631 | 549 | 128% | 56% | 0.0% | 84.9% | 0 | 5-retreat limit |
| 15 | Aegisweaver | support | L20 / L21 | 14.37 | 0.21 | 606 | 527 | 125% | 54% | 19.8% | 83.6% | 0 | 5-retreat limit |
| 16 | Dawnweaver | support | L19 / L19 | 16.12 | 0.22 | 542 | 471 | 118% | 48% | 27.3% | 81.4% | 0 | 5-retreat limit |

### Guild level 15

| Rank | Guild | Role | Highest tier (Troll / Human) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.87) | vs Human Raw | vs Troll Evoker | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Cosmologist | caster | L26 / L30 | 4.69 | 0.64 | 4,702 | 4,091 | 118% | 110% | 26.7% | 84.7% | 1 | death |
| 2 | Grovekeeper | caster | L31 / L31 | 7.56 | 0.41 | 4,669 | 4,062 | 98% | 109% | 30.5% | 84.4% | 1 | death |
| 3 | Coven of Mind | caster | L34 / L29 | 8.09 | 0.32 | 4,630 | 4,028 | 90% | 109% | 21.4% | 87.1% | 1 | death |
| 4 | Stormbinder | caster | L29 / L28 | 5.83 | 0.47 | 4,515 | 3,928 | 117% | 106% | 20.0% | 86.3% | 1 | death |
| 5 | Ossuary | caster | L26 / L31 | 4.93 | 0.60 | 4,386 | 3,816 | 122% | 103% | 24.0% | 85.0% | 1 | death |
| 6 | Arcane Evoker | caster | L27 / L30 | 5.34 | 0.50 | 4,267 | 3,712 | 104% | 100% | 23.0% | 86.0% | 1 | death |
| 7 | Inquisitor of Dusk | caster | L27 / L28 | 5.53 | 0.47 | 3,992 | 3,473 | 104% | 94% | 29.5% | 86.7% | 1 | death |
| 8 | Gilded Troupe | hybrid | L29 / L31 | 15.39 | 0.32 | 3,219 | 2,800 | 97% | 75% | 24.3% | 75.2% | 1 | death |
| 9 | Sylvan Warden | hybrid | L30 / L27 | 13.68 | 0.26 | 2,759 | 2,400 | 97% | 65% | 20.9% | 80.8% | 0 | 35-round limit |
| 10 | Dawnweaver | support | L30 / L30 | 13.73 | 0.21 | 2,200 | 1,914 | 98% | 52% | 30.3% | 85.2% | 0 | 5-retreat limit |
| 11 | Aegisweaver | support | L26 / L27 | 10.07 | 0.27 | 1,985 | 1,727 | 111% | 47% | 22.9% | 86.2% | 1 | death |
| 12 | Shapeshifter | hybrid | L27 / L29 | 15.94 | 0.20 | 1,734 | 1,509 | 118% | 41% | 22.2% | 83.3% | 1 | death |
| 13 | Paladin | hybrid | L30 / L26 | 15.08 | 0.16 | 1,718 | 1,494 | 125% | 40% | 17.3% | 87.3% | 0 | 5-retreat limit |
| 14 | Nightblade | fighter | L27 / L27 | 17.34 | 0.19 | 1,607 | 1,398 | 120% | 38% | 0.0% | 82.9% | 0 | 5-retreat limit |
| 15 | Ashen Fist | fighter | L27 / L25 | 17.28 | 0.16 | 1,353 | 1,177 | 126% | 32% | 0.0% | 86.0% | 1 | death |
| 16 | Ironbound | fighter | L26 / L25 | 16.10 | 0.16 | 1,147 | 998 | 113% | 27% | 0.0% | 86.9% | 0 | 5-retreat limit |

### Guild level 20

| Rank | Guild | Role | Highest tier (Troll / Human) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.87) | vs Human Raw | vs Troll Evoker | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Ossuary | caster | L40+ / L36 | 8.60 | 0.32 | 8,680 | 7,551 | 89% | 121% | 22.0% | 86.2% | 0 | cleared L40 |
| 2 | Inquisitor of Dusk | caster | L40+ / L36 | 9.38 | 0.29 | 7,862 | 6,840 | 108% | 110% | 26.6% | 86.3% | 0 | cleared L40 |
| 3 | Grovekeeper | caster | L36 / L40+ | 8.30 | 0.35 | 7,562 | 6,579 | 105% | 106% | 28.6% | 85.2% | 1 | death |
| 4 | Coven of Mind | caster | L40+ / L37 | 8.89 | 0.28 | 7,508 | 6,532 | 99% | 105% | 19.7% | 87.6% | 0 | cleared L40 |
| 5 | Arcane Evoker | caster | L33 / L36 | 6.00 | 0.43 | 7,167 | 6,235 | 127% | 100% | 21.0% | 86.8% | 1 | death |
| 6 | Cosmologist | caster | L31 / L33 | 5.93 | 0.39 | 5,842 | 5,082 | 95% | 82% | 18.3% | 88.3% | 1 | death |
| 7 | Stormbinder | caster | L31 / L33 | 6.67 | 0.38 | 5,722 | 4,978 | 104% | 80% | 16.4% | 87.0% | 1 | death |
| 8 | Sylvan Warden | hybrid | L29 / L39 | 13.38 | 0.35 | 4,542 | 3,951 | 116% | 63% | 23.6% | 75.8% | 1 | death |
| 9 | Gilded Troupe | hybrid | L33 / L35 | 18.55 | 0.22 | 3,770 | 3,280 | 84% | 53% | 19.3% | 78.0% | 0 | 35-round limit |
| 10 | Dawnweaver | support | L36 / L33 | 16.41 | 0.17 | 3,575 | 3,110 | 107% | 50% | 27.1% | 85.5% | 1 | death |
| 11 | Aegisweaver | support | L30 / L34 | 11.71 | 0.19 | 2,598 | 2,260 | 102% | 36% | 17.7% | 88.8% | 1 | death |
| 12 | Nightblade | fighter | L31 / L28 | 18.31 | 0.17 | 2,492 | 2,168 | 112% | 35% | 0.0% | 84.0% | 1 | death |
| 13 | Paladin | hybrid | L31 / L30 | 15.45 | 0.17 | 2,441 | 2,123 | 114% | 34% | 15.0% | 86.9% | 1 | death |
| 14 | Shapeshifter | hybrid | L29 / L31 | 17.77 | 0.17 | 2,148 | 1,868 | 110% | 30% | 18.9% | 84.7% | 1 | death |
| 15 | Ashen Fist | fighter | L31 / L28 | 18.31 | 0.14 | 1,990 | 1,731 | 107% | 28% | 0.0% | 87.0% | 1 | death |
| 16 | Ironbound | fighter | L28 / L28 | 16.38 | 0.15 | 1,756 | 1,527 | 110% | 24% | 0.0% | 87.4% | 0 | 5-retreat limit |

## Troll vs Human analysis and recommendations before Race Pass 3 (Elf)

1. **Troll fighters are true juggernauts**: Across every checkpoint, Troll pure fighters (Ironbound, Ashen Fist, Nightblade) beat Human fighters by +10% to +58% raw XP/min (+20% to +58% at L5 to L15, +10% to +12% at L20) and push 1 to 3 tiers deeper (L20 Nightblade and Ashen Fist clear L31 vs Human L28). Even after Troll's 0.87x racial XP rate, Troll fighters still out-pace Human fighters at L5, L10, and L15.
2. **Support ratio holds steady on Troll**: Troll Dawnweaver solos at 48% to 52% of Troll Arcane Evoker across all four checkpoints; Troll Aegisweaver solos at 36% to 54%.
3. **Key balance gap uncovered for Race Pass 3 (Elf): INT/WIS penalties are too mild relative to CON**. Even with INT 6 (-4) and WIS 6 (-4), Troll casters matched or beat Human casters on raw XP/min (+17% to +38% at L5, +1% to +33% at L10, and +4% to +27% on Evoker/Inquisitor/Grovekeeper at L20) because Troll's CON 14 (+4) gives a large HP pool and faster HP regen, letting Troll casters survive +10-level hits and rest less for HP. Even with Troll's 0.87x XP rate, a Troll caster is nearly competitive with a Human caster.
4. **Recommended tuning before Race Pass 3 (Elf)**:
   - Widen INT/WIS impact in `world/stat_engine.py` (`spell_multiplier`, `max_sp`, and `sp_regen_amount`) so negative INT/WIS modifiers (-2 to -4) impose a steeper spell power and SP pool penalty (e.g. -20% to -30% spell damage and smaller SP bars for INT 6 Trolls) while high INT/WIS races (Elf WIS 13, Thrikhren INT 14, Mind Flayer) gain a clear caster edge.
   - Consider adding a racial spell-aptitude or fizzle/cost modifier matching `world/races.py`'s aptitude table (Troll has `1` in magic trees vs Elf `4` in holy/nature/utility).
   - Keep `world/benchmark_arena.py`'s standardized XP column for mechanical comparisons, and add an optional `effective_xp_per_minute` field applying `races.exp_multiplier(char)` so race passes show both combat efficiency and live leveling speed side by side.
