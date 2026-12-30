# HOLM Arena Benchmark: Ent Pass 6

30 December 2026. Following Drow Pass 5 (`43e2872`), **Ent** (88% XP rate, WIS +4, CON +2, STA +2, CHA +2, STR +1, INT 0, DEX -4) was selected for **Race Pass 6** as the sharpest stat-archetype stress test among unbenchmarked starter races (extreme negative DEX paired with max WIS and tanky HP/EP pools). An initial Ent sweep exposed that L12+ agile fighter scaling did not penalize negative DEX on Nightblade and Ashen Fist; two targeted Pass 6 balance fixes were applied and verified on Ent, Human L20, and Drow L20 before finalizing the 64-run Ent Pass 6 sweep across all 16 main guilds at levels 5, 10, 15, and 20 (tiers L1 to L40).

Reproduce:
- `cd /workspace/reddragon/game && ../venv/bin/python -m world.benchmark_arena --race Ent --max-tier 40 --out /tmp/arena_ent_pass6.json`
- `cd /workspace/reddragon/game && ../venv/bin/python -m world.benchmark_arena --race Human --checkpoints 20 --max-tier 40 --out /tmp/arena_human_p6cal.json`
- `cd /workspace/reddragon/game && ../venv/bin/python -m world.benchmark_arena --race Drow --checkpoints 20 --max-tier 40 --out /tmp/arena_drow_p6cal.json`

## Pass 6 rebalance changes applied

1. **L12+ agile fighter DEX scaling (`world/guild_spike.py`)**:
   - L1 to L11 remain completely untouched (Gnosis and early combat preserved).
   - Added `AGILE_FIGHTER_GUILDS = frozenset(("Ashen Fist", "Nightblade"))`. In `pure_fighter_strike_mult(char)`, agile pure fighters now scale by `0.04 * (DEX - 10)` clamped to `[-0.20, +0.16]` (total multiplier floored at `0.75`). In `strike_cap(char)`, agile fighters with `DEX < 10` use their negative DEX modifier instead of falling back to STR via `melee_damage_bonus`.
   - **Impact**: On Ent L20 (DEX 6, -4), Nightblade dropped from `4,605` (112% of Human) to **`3,912` (95% of Human P5, L34)** and Ashen Fist dropped from `3,794` (L35) to **`3,555` (L30)**, while Ent Ironbound stayed untouched at **`4,085` (L36)** as Ent's strongest pure fighter. Human P5 (`4,114` Nightblade, `3,332` Ashen Fist) and Drow P5 (`4,594` Nightblade, `3,633` Ashen Fist) stayed exact.
2. **Ossuary `soul harvest` top-end ceiling trim (`world/guild_kit_expansion.py`)**:
   - Trimmed `soul harvest` (L18 drain spell, 21 SP) base damage by 1 point from `(19, 27)` to `(18, 26)` ahead of high-INT Mindflayer in Pass 7.
   - **Impact**: On Drow L20 calibration, Ossuary trimmed from `12,316` (L40, +24% over Coven of Mind) to **`11,376` (L38, +15% over Coven of Mind `9,907`)**, staying #1 on Drow. On Human L20 calibration, Ossuary moved from `9,103` (L36) to **`8,797` (L40)**, still #1 on Human. On Ent L20, Ossuary moved from `9,440` to **`9,088` (L39)**, leaving Ent Grovekeeper (`10,158`, L38) cleanly #1.

## Ent racial profile

- **Baseline stats**: STR 11 (+1), DEX 6 (-4), CON 12 (+2), STA 12 (+2), INT 10 (0), WIS 14 (+4), CHA 12 (+2).
- **Body size**: Large (290 cm, 320 kg).
- **Racial XP multiplier**: `88%` (`0.88x`, vs Human `1.00x`, Elf `0.93x`, Troll `0.87x`, Dwarf `0.86x`, Drow `0.82x`).
- **Racial traits**: Darkvision, draws nourishment from sunlight, deeply wise and sturdy, very slow (lowest DEX in HOLM), vulnerable to fire.

## Cross-race summary: all 6 benchmarked races (L5, L10, L15, L20)

All fighter and caster percentages are measured against the **Human Pass 5 (1.00x)** baseline.

| Level | Race | Top Guild (Raw XP/min) | Median Raw XP/min | Median Eff. XP/min | Bottom Guild (Raw XP/min) | Fighters vs Human P5 (Raw / Eff) | Casters vs Human P5 (Raw / Eff) | Dawn / Aegis vs Evoker |
| ---: | --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| L5 | Human P5 (1.00x) | Sylvan Warden (405) | 338 | 338 | Ashen Fist (171) | 100% / 100% | 100% / 100% | 51% / 55% |
| L5 | Troll P3 (0.87x) | Sylvan Warden (415) | 329 | 286 | Dawnweaver (183) | 145% / 126% | 94% / 81% | 56% / 57% |
| L5 | Elf P4 (0.93x) | Sylvan Warden (589) | 380 | 353 | Ashen Fist (170) | 107% / 99% | 117% / 109% | 58% / 59% |
| L5 | Dwarf P4 (0.86x) | Sylvan Warden (613) | 344 | 296 | Ashen Fist (195) | 119% / 103% | 110% / 94% | 72% / 69% |
| L5 | Drow P5 (0.82x) | Sylvan Warden (672) | 374 | 307 | Ashen Fist (167) | 103% / 84% | 118% / 96% | 58% / 58% |
| L5 | Ent P6 (0.88x) | Sylvan Warden (654) | 392 | 345 | Ironbound (187) | 115% / 101% | 127% / 111% | 75% / 74% |
| L10 | Human P5 (1.00x) | Gilded Troupe (1,804) | 866 | 866 | Dawnweaver (459) | 100% / 100% | 100% / 100% | 54% / 57% |
| L10 | Troll P3 (0.87x) | Gilded Troupe (1,472) | 812 | 707 | Dawnweaver (395) | 132% / 115% | 92% / 80% | 47% / 51% |
| L10 | Elf P4 (0.93x) | Gilded Troupe (2,681) | 1,007 | 937 | Ironbound (532) | 107% / 99% | 116% / 107% | 60% / 68% |
| L10 | Dwarf P4 (0.86x) | Gilded Troupe (2,696) | 916 | 787 | Ironbound (579) | 117% / 101% | 103% / 89% | 64% / 62% |
| L10 | Drow P5 (0.82x) | Gilded Troupe (2,545) | 1,036 | 850 | Dawnweaver (523) | 110% / 91% | 121% / 100% | 46% / 52% |
| L10 | Ent P6 (0.88x) | Gilded Troupe (2,869) | 1,015 | 893 | Ironbound (539) | 109% / 96% | 119% / 105% | 65% / 77% |
| L15 | Human P5 (1.00x) | Coven of Mind (5,151) | 3,081 | 3,081 | Shapeshifter (1,469) | 100% / 100% | 100% / 100% | 54% / 43% |
| L15 | Troll P3 (0.87x) | Coven of Mind (3,462) | 2,089 | 1,817 | Ironbound (1,147) | 70% / 61% | 76% / 66% | 47% / 44% |
| L15 | Elf P4 (0.93x) | Grovekeeper (5,829) | 3,860 | 3,589 | Paladin (1,703) | 99% / 92% | 104% / 97% | 68% / 52% |
| L15 | Dwarf P4 (0.86x) | Grovekeeper (4,536) | 2,945 | 2,533 | Aegisweaver (1,490) | 106% / 91% | 90% / 77% | 68% / 44% |
| L15 | Drow P5 (0.82x) | Grovekeeper (5,903) | 3,836 | 3,146 | Ironbound (1,694) | 103% / 84% | 110% / 90% | 70% / 42% |
| L15 | Ent P6 (0.88x) | Grovekeeper (6,292) | 3,423 | 3,012 | Ashen Fist (1,715) | 99% / 87% | 108% / 95% | 62% / 46% |
| L20 | Human P5 (1.00x) | Ossuary (9,103) | 4,308 | 4,308 | Aegisweaver (2,556) | 100% / 100% | 100% / 100% | 60% / 45% |
| L20 | Troll P3 (0.87x) | Ossuary (6,646) | 2,990 | 2,601 | Paladin (1,526) | 54% / 47% | 74% / 64% | 50% / 47% |
| L20 | Elf P4 (0.93x) | Ossuary (10,387) | 4,739 | 4,407 | Shapeshifter (2,740) | 101% / 94% | 112% / 104% | 72% / 54% |
| L20 | Dwarf P4 (0.86x) | Ossuary (8,879) | 4,995 | 4,296 | Paladin (2,496) | 108% / 93% | 99% / 85% | 70% / 54% |
| L20 | Drow P5 (0.82x) | Ossuary (12,316) | 5,273 | 4,324 | Aegisweaver (2,959) | 104% / 85% | 120% / 99% | 60% / 46% |
| L20 | Ent P6 (0.88x) | Grovekeeper (10,158) | 5,190 | 4,567 | Aegisweaver (3,350) | 101% / 88% | 109% / 96% | 71% / 56% |

## Ent Pass 6 detailed tables (all 16 guilds)

### Guild level 5

| Rank | Guild | Role | Kit | Highest tier (Ent / Human P5 / Drow P5 / Dwarf P4 / Elf P4 / Troll P3) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.88) | vs Human P5 Raw | vs Drow P5 Raw | SP downtime | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Sylvan Warden | hybrid | willow roots | L19 / L19 / L16 / L18 / L17 / L17 | 9.11 | 0.32 | 654 | 575 | 161% | 97% | 15.5% | 1 | death |
| 2 | Paladin | hybrid | dawn judgment | L17 / L16 / L19 / L16 / L20 / L16 | 7.13 | 0.39 | 562 | 495 | 150% | 124% | 15.9% | 1 | death |
| 3 | Inquisitor of Dusk | caster | arrow of light | L19 / L17 / L17 / L18 / L16 / L17 | 8.36 | 0.27 | 556 | 490 | 159% | 120% | 16.3% | 1 | death |
| 4 | Grovekeeper | caster | hurl boulder | L18 / L16 / L19 / L17 / L17 / L16 | 8.30 | 0.31 | 510 | 449 | 144% | 116% | 17.2% | 0 | bounce_cap |
| 5 | Cosmologist | caster | crimson tide | L17 / L16 / L17 / L19 / L15 / L17 | 8.31 | 0.33 | 508 | 447 | 127% | 102% | 15.8% | 1 | death |
| 6 | Coven of Mind | caster | mind lance | L18 / L18 / L16 / L17 / L16 / L16 | 9.45 | 0.26 | 423 | 372 | 107% | 97% | 12.9% | 0 | bounce_cap |
| 7 | Ossuary | caster | harm body | L17 / L18 / L19 / L16 / L17 / L16 | 8.87 | 0.29 | 420 | 370 | 119% | 115% | 14.2% | 1 | death |
| 8 | Stormbinder | caster | magma boulder | L18 / L16 / L18 / L16 / L17 / L17 | 9.33 | 0.24 | 404 | 355 | 121% | 106% | 15.1% | 0 | bounce_cap |
| 9 | Arcane Evoker | caster | prismatic bolt | L16 / L16 / L18 / L17 / L17 / L17 | 8.55 | 0.31 | 380 | 334 | 111% | 98% | 14.2% | 0 | bounce_cap |
| 10 | Dawnweaver | support | arrow of light | L14 / L14 / L15 / L15 / L16 / L11 | 12.19 | 0.29 | 286 | 251 | 164% | 127% | 17.9% | 0 | bounce_cap |
| 11 | Aegisweaver | support | disrupt arcana | L15 / L14 / L16 / L16 / L15 / L13 | 11.79 | 0.24 | 280 | 247 | 150% | 123% | 14.5% | 0 | bounce_cap |
| 12 | Gilded Troupe | hybrid | vaulting strike | L14 / L13 / L13 / L13 / L13 / L15 | 15.80 | 0.27 | 252 | 222 | 99% | 111% | 0.0% | 0 | round_cap |
| 13 | Nightblade | fighter | backstab | L14 / L14 / L13 / L13 / L13 / L15 | 16.04 | 0.27 | 247 | 217 | 118% | 109% | 0.0% | 0 | bounce_cap |
| 14 | Shapeshifter | hybrid | rending bite | L14 / L14 / L14 / L14 / L14 / L15 | 16.20 | 0.26 | 235 | 207 | 106% | 106% | 0.0% | 0 | round_cap |
| 15 | Ashen Fist | fighter | tiger claw | L13 / L13 / L14 / L14 / L13 / L15 | 13.26 | 0.25 | 199 | 175 | 117% | 119% | 0.0% | 0 | bounce_cap |
| 16 | Ironbound | fighter | cleave | L13 / L12 / L12 / L13 / L12 / L14 | 14.09 | 0.23 | 187 | 165 | 109% | 109% | 0.0% | 0 | bounce_cap |

### Guild level 10

| Rank | Guild | Role | Kit | Highest tier (Ent / Human P5 / Drow P5 / Dwarf P4 / Elf P4 / Troll P3) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.88) | vs Human P5 Raw | vs Drow P5 Raw | SP downtime | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Gilded Troupe | hybrid | allegory of athol | L30 / L25 / L31 / L25 / L26 / L24 | 12.17 | 0.34 | 2,869 | 2,525 | 159% | 113% | 16.5% | 1 | death |
| 2 | Sylvan Warden | hybrid | storm infusion | L25 / L25 / L25 / L29 / L26 / L23 | 9.42 | 0.36 | 1,947 | 1,713 | 131% | 101% | 15.0% | 1 | death |
| 3 | Inquisitor of Dusk | caster | hand of balance | L22 / L23 / L25 / L23 / L22 / L24 | 6.26 | 0.41 | 1,474 | 1,298 | 146% | 111% | 15.3% | 1 | death |
| 4 | Cosmologist | caster | zenith flare | L21 / L22 / L23 / L24 / L25 / L24 | 7.24 | 0.39 | 1,243 | 1,094 | 114% | 92% | 12.3% | 1 | death |
| 5 | Grovekeeper | caster | hurl boulder | L24 / L22 / L24 / L24 / L25 / L23 | 9.25 | 0.25 | 1,191 | 1,048 | 126% | 116% | 14.8% | 1 | death |
| 6 | Paladin | hybrid | arrow of light | L26 / L21 / L24 / L23 / L22 / L22 | 10.68 | 0.20 | 1,172 | 1,032 | 132% | 121% | 14.0% | 0 | bounce_cap |
| 7 | Shapeshifter | hybrid | caustic gale | L25 / L21 / L26 / L26 / L24 / L22 | 11.30 | 0.23 | 1,160 | 1,021 | 134% | 108% | 14.6% | 1 | death |
| 8 | Ossuary | caster | mind rend | L22 / L23 / L21 / L23 / L21 / L23 | 8.56 | 0.28 | 1,071 | 943 | 117% | 99% | 12.7% | 1 | death |
| 9 | Arcane Evoker | caster | force lance | L24 / L24 / L23 / L22 / L22 / L22 | 9.77 | 0.21 | 959 | 844 | 113% | 85% | 12.2% | 0 | bounce_cap |
| 10 | Stormbinder | caster | magma boulder | L23 / L25 / L21 / L22 / L22 / L23 | 9.27 | 0.23 | 950 | 836 | 112% | 91% | 12.7% | 0 | bounce_cap |
| 11 | Coven of Mind | caster | mind lance | L22 / L22 / L22 / L22 / L22 / L19 | 10.28 | 0.24 | 914 | 804 | 105% | 93% | 11.1% | 0 | bounce_cap |
| 12 | Aegisweaver | support | spellbreaker | L23 / L21 / L21 / L21 / L20 / L19 | 12.88 | 0.18 | 737 | 648 | 152% | 125% | 13.5% | 1 | death |
| 13 | Nightblade | fighter | throat strike | L23 / L23 / L22 / L23 / L23 / L23 | 16.42 | 0.17 | 712 | 626 | 111% | 92% | 0.0% | 0 | bounce_cap |
| 14 | Dawnweaver | support | arrow of light | L20 / L19 / L20 / L20 / L21 / L17 | 12.93 | 0.22 | 621 | 546 | 135% | 119% | 14.9% | 0 | bounce_cap |
| 15 | Ashen Fist | fighter | wyrm palm | L21 / L21 / L22 / L21 / L21 / L21 | 14.38 | 0.19 | 598 | 526 | 107% | 105% | 0.0% | 0 | bounce_cap |
| 16 | Ironbound | fighter | blade dance | L19 / L20 / L20 / L20 / L20 / L21 | 12.96 | 0.20 | 539 | 474 | 109% | 103% | 0.0% | 0 | bounce_cap |

### Guild level 15

| Rank | Guild | Role | Kit | Highest tier (Ent / Human P5 / Drow P5 / Dwarf P4 / Elf P4 / Troll P3) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.88) | vs Human P5 Raw | vs Drow P5 Raw | SP downtime | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Grovekeeper | caster | hurl boulder | L32 / L31 / L33 / L36 / L30 / L33 | 6.36 | 0.48 | 6,292 | 5,537 | 132% | 107% | 18.7% | 1 | death |
| 2 | Coven of Mind | caster | mind shatter | L35 / L29 / L33 / L34 / L36 / L32 | 7.96 | 0.30 | 4,799 | 4,223 | 93% | 95% | 16.2% | 1 | death |
| 3 | Cosmologist | caster | solar lance | L28 / L30 / L27 / L30 / L30 / L29 | 4.97 | 0.47 | 4,318 | 3,800 | 108% | 91% | 14.9% | 1 | death |
| 4 | Arcane Evoker | caster | concussive force | L31 / L30 / L28 / L30 / L31 / L32 | 5.79 | 0.38 | 4,318 | 3,800 | 105% | 94% | 14.5% | 1 | death |
| 5 | Inquisitor of Dusk | caster | censure | L27 / L28 / L28 / L27 / L28 / L29 | 5.12 | 0.49 | 4,163 | 3,664 | 108% | 107% | 18.6% | 1 | death |
| 6 | Stormbinder | caster | flame blade | L28 / L28 / L32 / L26 / L26 / L27 | 5.18 | 0.47 | 4,142 | 3,645 | 108% | 110% | 14.2% | 1 | death |
| 7 | Gilded Troupe | hybrid | allegory of athol | L27 / L31 / L31 / L31 / L33 / L29 | 10.12 | 0.45 | 3,820 | 3,361 | 115% | 97% | 16.5% | 1 | death |
| 8 | Ossuary | caster | mind blast | L34 / L31 / L31 / L29 / L26 / L33 | 6.78 | 0.24 | 3,722 | 3,275 | 103% | 87% | 14.4% | 1 | death |
| 9 | Sylvan Warden | hybrid | call wolf | L31 / L27 / L27 / L31 / L27 / L26 | 10.87 | 0.27 | 3,124 | 2,749 | 110% | 76% | 14.0% | 1 | death |
| 10 | Dawnweaver | support | hand of balance | L33 / L30 / L30 / L31 / L33 / L27 | 11.81 | 0.20 | 2,672 | 2,351 | 120% | 84% | 18.4% | 1 | death |
| 11 | Nightblade | fighter | artery slash | L27 / L28 / L31 / L28 / L32 / L27 | 11.16 | 0.28 | 2,230 | 1,963 | 96% | 92% | 0.0% | 1 | death |
| 12 | Shapeshifter | hybrid | caustic cyclone | L31 / L29 / L30 / L26 / L26 / L26 | 13.69 | 0.18 | 2,019 | 1,777 | 137% | 111% | 13.6% | 1 | death |
| 13 | Aegisweaver | support | magic blast | L25 / L27 / L27 / L28 / L25 / L27 | 8.81 | 0.30 | 1,982 | 1,744 | 111% | 102% | 13.8% | 1 | death |
| 14 | Paladin | hybrid | hand of balance | L31 / L29 / L27 / L24 / L28 / L26 | 11.28 | 0.17 | 1,951 | 1,717 | 110% | 84% | 13.5% | 0 | bounce_cap |
| 15 | Ironbound | fighter | bladed fury | L27 / L27 / L28 / L29 / L24 / L26 | 11.09 | 0.22 | 1,841 | 1,620 | 104% | 109% | 0.0% | 1 | death |
| 16 | Ashen Fist | fighter | wyrm palm | L26 / L30 / L30 / L27 / L27 / L27 | 10.66 | 0.23 | 1,715 | 1,510 | 98% | 91% | 0.0% | 1 | death |

### Guild level 20

| Rank | Guild | Role | Kit | Highest tier (Ent / Human P5 / Drow P5 / Dwarf P4 / Elf P4 / Troll P3) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.88) | vs Human P5 Raw | vs Drow P5 Raw | SP downtime | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Grovekeeper | caster | gem blast | L38 / L40 / L37 / L40 / L39 / L36 | 6.55 | 0.41 | 10,158 | 8,939 | 141% | 110% | 18.4% | 1 | death |
| 2 | Ossuary | caster | soul harvest | L39 / L36 / L40 / L32 / L39 / L38 | 7.93 | 0.36 | 9,088 | 7,998 | 100% | 74% | 18.0% | 1 | death |
| 3 | Coven of Mind | caster | mental collapse | L36 / L37 / L38 / L39 / L35 / L36 | 7.03 | 0.41 | 8,580 | 7,551 | 113% | 87% | 16.4% | 1 | death |
| 4 | Inquisitor of Dusk | caster | unravelling verdict | L40 / L36 / L36 / L36 / L36 / L38 | 8.83 | 0.29 | 7,865 | 6,921 | 109% | 90% | 17.8% | 0 | cleared_cap |
| 5 | Arcane Evoker | caster | void disintegration | L35 / L36 / L31 / L32 / L30 / L33 | 6.14 | 0.31 | 6,029 | 5,305 | 107% | 93% | 13.7% | 1 | death |
| 6 | Cosmologist | caster | comet strike | L35 / L33 / L33 / L34 / L32 / L31 | 6.39 | 0.28 | 5,601 | 4,929 | 91% | 90% | 13.5% | 1 | death |
| 7 | Gilded Troupe | hybrid | allegory of athol | L40 / L35 / L40 / L38 / L38 / L30 | 16.72 | 0.20 | 5,449 | 4,795 | 121% | 85% | 12.4% | 0 | cleared_cap |
| 8 | Stormbinder | caster | flame blade | L33 / L33 / L36 / L28 / L39 / L33 | 6.52 | 0.31 | 5,198 | 4,574 | 94% | 95% | 13.7% | 1 | death |
| 9 | Sylvan Warden | hybrid | call bear | L35 / L39 / L31 / L36 / L39 / L33 | 12.43 | 0.27 | 5,182 | 4,560 | 132% | 102% | 13.6% | 1 | death |
| 10 | Shapeshifter | hybrid | wyvern rend | L35 / L31 / L34 / L33 / L34 / L28 | 10.42 | 0.22 | 4,427 | 3,896 | 135% | 93% | 13.6% | 1 | death |
| 11 | Dawnweaver | support | solar flare | L34 / L33 / L35 / L32 / L38 / L32 | 11.00 | 0.23 | 4,285 | 3,771 | 128% | 111% | 18.6% | 0 | bounce_cap |
| 12 | Ironbound | fighter | deathblow | L36 / L37 / L37 / L30 / L30 / L28 | 11.46 | 0.20 | 4,085 | 3,595 | 101% | 110% | 0.0% | 1 | death |
| 13 | Nightblade | fighter | shadow execution | L34 / L35 / L38 / L35 / L35 / L31 | 11.47 | 0.21 | 3,912 | 3,443 | 95% | 85% | 0.0% | 1 | death |
| 14 | Paladin | hybrid | judgment of the sun | L32 / L33 / L30 / L29 / L29 / L28 | 10.90 | 0.25 | 3,885 | 3,419 | 139% | 111% | 13.4% | 1 | death |
| 15 | Ashen Fist | fighter | fists of legend | L30 / L35 / L34 / L35 / L34 / L31 | 9.79 | 0.25 | 3,555 | 3,128 | 107% | 98% | 0.0% | 1 | death |
| 16 | Aegisweaver | support | nullify bolt | L33 / L34 / L30 / L30 / L33 / L29 | 9.55 | 0.20 | 3,350 | 2,948 | 131% | 113% | 13.9% | 1 | death |

## Key takeaways and rebalance recommendations before Race Pass 7

1. **Ent lands in the exact ancient forest shepherd identity**:
   - **WIS caster and nature-hybrid powerhouse**: With WIS 14 (+4) and CON/STA +2, **Grovekeeper** claims #1 on Ent at L15 (`6,292` raw, 132% of Human P5) and L20 (`10,158` raw / `8,939` eff, 141% of Human P5, beating Ossuary `9,088`). Inquisitor of Dusk (`7,865`, cleared L40), Gilded Troupe (`5,449`, cleared L40), Sylvan Warden (`5,182`, 132% of Human P5), Shapeshifter (`4,427`, 135% of Human P5), and Paladin (`3,885`, 139% of Human P5) all thrive on Ent's WIS +4 and sturdy HP/EP pools.
   - **INT casters stay grounded**: Because Ent has INT 0, pure INT casters trail Drow and Elf and sit near or slightly below Human P5 (Cosmologist `5,601`, 91% of Human P5; Stormbinder `5,198`, 94%; Arcane Evoker `6,029`, 107%). Overall Ent L20 casters average `7,503` raw (`109%` of Human P5) and `6,603` effective (`96%` of Human P5 at `0.88x`), cleanly behind Drow (`8,327` raw) and Elf (`7,711` raw / `104%` eff).
   - **DEX -4 separates heavy tanks from agile fighters**: After the Pass 6 agile fighter DEX fix, Ent **Ironbound** leads Ent's pure fighters at L20 (`4,085` raw, L36, 101% of Human P5), while clumsy DEX 6 holds Ent **Nightblade** (`3,912`, L34, 95% of Human P5 and 85% of Drow) and **Ashen Fist** (`3,555`, L30) cleanly below agile races. Overall Ent L20 pure fighters average `3,851` raw (`101%` of Human P5) and `3,389` effective (`88%` of Human P5).
2. **Support guilds remain non-dominant soloers**:
   - On Ent (WIS +4, INT 0), Dawnweaver naturally scales well with WIS while Arcane Evoker scales with INT, putting Dawnweaver at `62%` to `75%` of Evoker (`4,285` vs `6,029` at L20) and Aegisweaver at `46%` to `77%` of Evoker (last place at L20 with `3,350`). Neither threatens pure DPS casters.
3. **Recommendations before Race Pass 7 (prefer Mindflayer or Minotaur or Gnome)**:
   - **Mindflayer (INT +4, WIS +4, STR -2, CON -2, 87% XP)** is the next sharpest stress test: it will test the absolute caster ceiling on Ossuary (`soul harvest` now trimmed to 18 to 26), Coven of Mind, and Grovekeeper, and verify that CON -2 glass-cannon survivability holds casters in check on L35+ tiers.
   - **Minotaur (STR +3, CON +3, STA +3, DEX +2, INT -3, WIS -3, 92% XP)** or a **Troll Pass 6 refresh** will stress-test high-STR/CON pure fighters under Pass 4/5/6 scaling (Troll P3 still reflects pre-Pass-4 fighter numbers) and check whether Paladin needs a modest L15+ parry boost on low-WIS fighter races.
   - **Watch Ent/WIS-race L5/L10 Aegisweaver and Dawnweaver**: On WIS +4 / INT 0 races, Aegisweaver hits `77%` of Evoker at L10 (`737` vs `959`) because `magic blast` and `nullify bolt` scale with WIS while Evoker uses INT 0. That is healthy and thematic, but keep monitoring on Gnome (WIS +4, INT 0, 104% XP) so support stays below ~80% of Evoker.
