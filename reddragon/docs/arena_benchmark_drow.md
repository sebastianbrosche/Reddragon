# HOLM Arena Benchmark: Drow Pass 5 (and Human Pass 5 Refresh)

30 December 2026. Following the two Pass 5 rebalance updates uncovered by Dwarf Pass 4 (Ironbound L12+ passive physical mitigation plus Paladin armored vanguard mitigation, and L19/L20 single-target WIS finisher spells for Shapeshifter `wyvern rend` and Paladin `judgment of the sun`), all 16 main guilds were re-benchmarked at guild levels 5, 10, 15, and 20 (64 runs per race) across the L1 to L40 neutral corridor for **Human Pass 5** (fresh 1.00x baseline) and **Drow Pass 5**, and compared against **Troll Pass 3**, **Elf Pass 4**, and **Dwarf Pass 4**.

Reproduce:
- `cd /workspace/reddragon/game && ../venv/bin/python -m world.benchmark_arena --race Human --max-tier 40 --out /tmp/arena_human_pass5.json`
- `cd /workspace/reddragon/game && ../venv/bin/python -m world.benchmark_arena --race Drow --max-tier 40 --out /tmp/arena_drow_pass5.json`

## Pass 5 rebalance changes applied

1. **Ironbound and Paladin L12+ passive physical mitigation (`world/guild_spike.py`, `world/combat.py`)**:
   - L1 to L11 remain completely untouched (Gnosis and early combat preserved).
   - Added `ironbound_physical_mitigation(char)` applied to incoming physical monster hits in `combat._monster_attacks`: Ironbound scales at `2.8%` per level above L11 (up to `28%` cap; `25.2%` at L20), and Paladin gains half-strength armored vanguard mitigation at `1.5%` per level above L11 (up to `15%` cap; `13.5%` at L20).
   - On Dwarf L20 calibration (`--checkpoints 20`), Ironbound jumped from L30 (`3,537` raw XP/min) to **L35 (`4,201` raw XP/min, +19%)**, sitting cleanly between Nightblade (`4,937`, L35) and Ashen Fist (`3,942`, L35) without threatening pure casters (`5,390` to `8,879`).
2. **Paladin and Shapeshifter L18+ offensive finishers (`world/guild_kit_expansion.py`, `world/stat_engine.py`)**:
   - Upgraded Paladin's L20 `judgment of the sun` to a single-target holy attack spell (cost 15, base 23 to 32, already in `WIS_SPELLS`).
   - Upgraded Shapeshifter's L19 `wyvern rend` to a single-target primal acid attack spell (cost 14, base 23 to 32, added to `WIS_SPELLS`).
   - On Dwarf L20 calibration, Shapeshifter jumped from `2,506` (L33, 17.76 rounds/kill) to **`3,841` (L33, 11.21 rounds/kill, +53%)**, and Paladin jumped from `2,496` (L29, 12.96 rounds/kill) to **`3,256` (L34, +5 tiers, +30%)**, lifting both hybrids off the bottom of the table above base support Aegisweaver (`2,991`).

## Drow racial profile

- **Baseline stats**: STR 11 (+1), DEX 12 (+2), CON 10 (0), STA 10 (0), INT 11 (+1), WIS 12 (+2), CHA 13 (+3).
- **Racial XP multiplier**: `82%` (`0.82x`, vs Human `1.00x`, Elf `0.93x`, Troll `0.87x`, Dwarf `0.86x`).
- **Innate instant-cast verification**: Confirmed `world.spell_chant.instant_chance` returns `0.05` (5%) at 0% and 100% Quick Chant mastery and `0.10` (10%) at 105% Quick Chant mastery for Drow.
- **Racial traits**: Darkvision, +5% innate instant-cast chance, agile spellcraft and ruthless finesse, steeper 82% XP rate.

## Cross-race summary: Human P5 vs Troll P3 vs Elf P4 vs Dwarf P4 vs Drow P5

All fighter and caster percentages below are measured against the fresh **Human Pass 5 (1.00x)** baseline.

| Level | Race | Top Guild (Raw XP/min) | Median Raw XP/min | Median Eff. XP/min | Bottom Guild (Raw XP/min) | Fighters vs Human P5 (Raw / Eff) | Casters vs Human P5 (Raw / Eff) | Dawn / Aegis vs Evoker |
| ---: | --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| L5 | Human P5 (1.00x) | Sylvan Warden (405) | 338 | 338 | Ashen Fist (171) | 100% / 100% | 100% / 100% | 51% / 55% |
| L5 | Troll P3 (0.87x) | Sylvan Warden (415) | 329 | 286 | Dawnweaver (183) | 145% / 126% | 94% / 81% | 56% / 57% |
| L5 | Elf P4 (0.93x) | Sylvan Warden (589) | 380 | 353 | Ashen Fist (170) | 107% / 99% | 117% / 109% | 58% / 59% |
| L5 | Dwarf P4 (0.86x) | Sylvan Warden (613) | 344 | 296 | Ashen Fist (195) | 119% / 103% | 110% / 94% | 72% / 69% |
| L5 | Drow P5 (0.82x) | Sylvan Warden (672) | 374 | 307 | Ashen Fist (167) | 103% / 84% | 118% / 96% | 58% / 58% |
| L10 | Human P5 (1.00x) | Gilded Troupe (1804) | 866 | 866 | Dawnweaver (459) | 100% / 100% | 100% / 100% | 54% / 57% |
| L10 | Troll P3 (0.87x) | Gilded Troupe (1472) | 812 | 707 | Dawnweaver (395) | 132% / 115% | 92% / 80% | 47% / 51% |
| L10 | Elf P4 (0.93x) | Gilded Troupe (2681) | 1,007 | 937 | Ironbound (532) | 107% / 99% | 116% / 107% | 60% / 68% |
| L10 | Dwarf P4 (0.86x) | Gilded Troupe (2696) | 916 | 787 | Ironbound (579) | 117% / 101% | 103% / 89% | 64% / 62% |
| L10 | Drow P5 (0.82x) | Gilded Troupe (2545) | 1,036 | 850 | Dawnweaver (523) | 110% / 91% | 121% / 100% | 46% / 52% |
| L15 | Human P5 (1.00x) | Coven of Mind (5151) | 3,081 | 3,081 | Shapeshifter (1469) | 100% / 100% | 100% / 100% | 54% / 43% |
| L15 | Troll P3 (0.87x) | Coven of Mind (3462) | 2,089 | 1,817 | Ironbound (1147) | 70% / 61% | 76% / 66% | 47% / 44% |
| L15 | Elf P4 (0.93x) | Grovekeeper (5829) | 3,860 | 3,589 | Paladin (1703) | 99% / 92% | 104% / 97% | 68% / 52% |
| L15 | Dwarf P4 (0.86x) | Grovekeeper (4536) | 2,945 | 2,533 | Aegisweaver (1490) | 106% / 91% | 90% / 77% | 68% / 44% |
| L15 | Drow P5 (0.82x) | Grovekeeper (5903) | 3,836 | 3,146 | Ironbound (1694) | 103% / 84% | 110% / 90% | 70% / 42% |
| L20 | Human P5 (1.00x) | Ossuary (9103) | 4,308 | 4,308 | Aegisweaver (2556) | 100% / 100% | 100% / 100% | 60% / 45% |
| L20 | Troll P3 (0.87x) | Ossuary (6646) | 2,990 | 2,601 | Paladin (1526) | 54% / 47% | 74% / 64% | 50% / 47% |
| L20 | Elf P4 (0.93x) | Ossuary (10387) | 4,739 | 4,407 | Shapeshifter (2740) | 101% / 94% | 112% / 104% | 72% / 54% |
| L20 | Dwarf P4 (0.86x) | Ossuary (8879) | 4,995 | 4,296 | Paladin (2496) | 108% / 93% | 99% / 85% | 70% / 54% |
| L20 | Drow P5 (0.82x) | Ossuary (12316) | 5,273 | 4,324 | Aegisweaver (2959) | 104% / 85% | 120% / 99% | 60% / 46% |

## Human Pass 2 to Human Pass 5 L20 refresh highlights

| Guild | Role | P5 Kit | Highest Tier (P2 -> P5) | Human P2 Raw | Human P5 Raw | Delta | Rounds/kill (P2 -> P5) |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| Ironbound | fighter | deathblow | L28 -> L37 | 1,596 | 4,046 | +154% | 16.00 -> 12.15 |
| Nightblade | fighter | shadow execution | L28 -> L35 | 2,232 | 4,114 | +84% | 16.00 -> 11.45 |
| Ashen Fist | fighter | fists of legend | L28 -> L35 | 1,854 | 3,332 | +80% | 16.04 -> 11.35 |
| Shapeshifter | hybrid | wyvern rend | L31 -> L31 | 1,958 | 3,270 | +67% | 17.80 -> 11.13 |
| Paladin | hybrid | judgment of the sun | L30 -> L33 | 2,148 | 2,801 | +30% | 14.50 -> 13.53 |
| Sylvan Warden | hybrid | call bear | L39 -> L39 | 3,925 | 3,925 | +0% | 17.42 -> 17.42 |
| Gilded Troupe | hybrid | allegory of athol | L35 -> L35 | 4,503 | 4,503 | +0% | 18.21 -> 18.21 |
| Ossuary | caster | soul harvest | L36 -> L36 | 9,703 | 9,103 | -6% | 7.10 -> 7.10 |
| Grovekeeper | caster | gem blast | L40 -> L40 | 7,186 | 7,186 | +0% | 8.74 -> 8.74 |
| Arcane Evoker | caster | void disintegration | L36 -> L36 | 5,625 | 5,625 | +0% | 6.31 -> 6.31 |
| Dawnweaver | support | solar flare | L33 -> L33 | 3,347 | 3,347 | +0% | 13.91 -> 13.91 |
| Aegisweaver | support | nullify bolt | L34 -> L34 | 2,556 | 2,556 | +0% | 12.51 -> 12.51 |

## Dwarf Pass 4 to Pass 5 L20 calibration (Ironbound, Shapeshifter, Paladin)

| Guild | Role | P4 Kit -> P5 Kit | Tier (P4 -> P5) | Dwarf P4 Raw | Dwarf P5 Raw | Delta | Rounds/kill (P4 -> P5) |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| Ironbound | fighter | deathblow -> deathblow | L30 -> L35 | 3,537 | 4,201 | +19% | 9.21 -> 11.08 |
| Shapeshifter | hybrid | caustic cyclone -> wyvern rend | L33 -> L33 | 2,506 | 3,841 | +53% | 17.76 -> 11.21 |
| Paladin | hybrid | hand of balance -> judgment of the sun | L29 -> L34 | 2,496 | 3,256 | +30% | 12.96 -> 13.54 |

## Drow Pass 5 full benchmark results

### Guild level 5

| Rank | Guild | Role | Kit | Highest tier (Drow / Human P5 / Elf P4 / Dwarf P4 / Troll P3) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.82) | vs Human P5 Raw | vs Elf P4 Raw | SP downtime | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Sylvan Warden | hybrid | willow roots | L16 / L19 / L17 / L18 / L17 | 7.59 | 0.54 | 672 | 551 | 166% | 114% | 15.7% | 1 | death |
| 2 | Cosmologist | caster | crimson tide | L17 / L16 / L15 / L19 / L17 | 7.45 | 0.35 | 497 | 407 | 125% | 100% | 13.6% | 1 | death |
| 3 | Inquisitor of Dusk | caster | arrow of light | L17 / L17 / L16 / L18 / L17 | 7.29 | 0.32 | 464 | 380 | 132% | 92% | 14.8% | 1 | death |
| 4 | Paladin | hybrid | dawn judgment | L19 / L16 / L20 / L16 / L16 | 9.58 | 0.22 | 453 | 372 | 121% | 107% | 14.1% | 1 | death |
| 5 | Grovekeeper | caster | hurl boulder | L19 / L16 / L17 / L17 / L16 | 9.60 | 0.23 | 441 | 362 | 124% | 104% | 14.3% | 1 | death |
| 6 | Coven of Mind | caster | mind lance | L16 / L18 / L16 / L17 / L16 | 7.52 | 0.35 | 435 | 357 | 110% | 110% | 13.7% | 1 | death |
| 7 | Arcane Evoker | caster | prismatic bolt | L18 / L16 / L17 / L17 / L17 | 9.18 | 0.24 | 389 | 319 | 113% | 103% | 11.9% | 1 | death |
| 8 | Stormbinder | caster | magma boulder | L18 / L16 / L17 / L16 / L17 | 8.62 | 0.21 | 381 | 313 | 115% | 100% | 13.1% | 0 | bounce_cap |
| 9 | Ossuary | caster | harm body | L19 / L18 / L17 / L16 / L16 | 10.28 | 0.18 | 367 | 301 | 104% | 96% | 10.8% | 0 | bounce_cap |
| 10 | Gilded Troupe | hybrid | vaulting strike | L13 / L13 / L13 / L13 / L15 | 15.29 | 0.26 | 227 | 186 | 89% | 101% | 0.0% | 0 | round_cap |
| 11 | Aegisweaver | support | disrupt arcana | L16 / L14 / L15 / L16 / L13 | 13.00 | 0.18 | 227 | 186 | 121% | 102% | 12.7% | 0 | bounce_cap |
| 12 | Nightblade | fighter | backstab | L13 / L14 / L13 / L13 / L15 | 14.35 | 0.28 | 226 | 186 | 109% | 92% | 0.0% | 0 | round_cap |
| 13 | Dawnweaver | support | arrow of light | L15 / L14 / L16 / L15 / L11 | 13.11 | 0.21 | 225 | 184 | 129% | 103% | 16.0% | 0 | bounce_cap |
| 14 | Shapeshifter | hybrid | rending bite | L14 / L14 / L14 / L14 / L15 | 16.16 | 0.24 | 221 | 181 | 100% | 100% | 0.0% | 0 | round_cap |
| 15 | Ironbound | fighter | cleave | L12 / L12 / L12 / L13 / L14 | 12.43 | 0.25 | 172 | 141 | 100% | 100% | 0.0% | 0 | bounce_cap |
| 16 | Ashen Fist | fighter | tiger claw | L14 / L13 / L13 / L14 / L15 | 15.54 | 0.17 | 167 | 137 | 98% | 99% | 0.0% | 0 | bounce_cap |

### Guild level 10

| Rank | Guild | Role | Kit | Highest tier (Drow / Human P5 / Elf P4 / Dwarf P4 / Troll P3) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.82) | vs Human P5 Raw | vs Elf P4 Raw | SP downtime | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Gilded Troupe | hybrid | allegory of athol | L31 / L25 / L26 / L25 / L24 | 13.53 | 0.27 | 2,545 | 2,087 | 141% | 95% | 16.5% | 1 | death |
| 2 | Sylvan Warden | hybrid | storm infusion | L25 / L25 / L26 / L29 / L23 | 10.00 | 0.38 | 1,936 | 1,587 | 130% | 103% | 17.1% | 1 | death |
| 3 | Cosmologist | caster | zenith flare | L23 / L22 / L25 / L24 / L24 | 7.74 | 0.31 | 1,348 | 1,106 | 123% | 112% | 12.6% | 1 | death |
| 4 | Inquisitor of Dusk | caster | hand of balance | L25 / L23 / L22 / L23 / L24 | 8.19 | 0.26 | 1,323 | 1,085 | 131% | 103% | 13.1% | 1 | death |
| 5 | Arcane Evoker | caster | force lance | L23 / L24 / L22 / L22 / L22 | 8.62 | 0.26 | 1,126 | 923 | 133% | 123% | 12.4% | 1 | death |
| 6 | Ossuary | caster | mind rend | L21 / L23 / L21 / L23 / L23 | 7.38 | 0.34 | 1,083 | 888 | 118% | 118% | 13.1% | 1 | death |
| 7 | Shapeshifter | hybrid | caustic gale | L26 / L21 / L24 / L26 / L22 | 13.53 | 0.18 | 1,076 | 882 | 124% | 101% | 13.6% | 1 | death |
| 8 | Stormbinder | caster | magma boulder | L21 / L25 / L22 / L22 / L23 | 7.57 | 0.31 | 1,047 | 858 | 123% | 102% | 12.7% | 1 | death |
| 9 | Grovekeeper | caster | hurl boulder | L24 / L22 / L25 / L24 / L23 | 9.63 | 0.22 | 1,026 | 842 | 108% | 85% | 14.2% | 1 | death |
| 10 | Coven of Mind | caster | mind lance | L22 / L22 / L22 / L22 / L19 | 9.72 | 0.25 | 978 | 802 | 113% | 99% | 11.6% | 1 | death |
| 11 | Paladin | hybrid | arrow of light | L24 / L21 / L22 / L23 / L22 | 10.11 | 0.20 | 969 | 795 | 109% | 92% | 13.9% | 1 | death |
| 12 | Nightblade | fighter | throat strike | L22 / L23 / L23 / L23 / L23 | 15.29 | 0.21 | 772 | 633 | 120% | 115% | 0.0% | 1 | death |
| 13 | Aegisweaver | support | spellbreaker | L21 / L21 / L20 / L21 / L19 | 12.60 | 0.17 | 588 | 482 | 122% | 94% | 12.9% | 0 | bounce_cap |
| 14 | Ashen Fist | fighter | wyrm palm | L22 / L21 / L21 / L21 / L21 | 15.42 | 0.16 | 571 | 469 | 103% | 95% | 0.0% | 1 | death |
| 15 | Ironbound | fighter | blade dance | L20 / L20 / L20 / L20 / L21 | 13.52 | 0.19 | 525 | 430 | 107% | 99% | 0.0% | 1 | death |
| 16 | Dawnweaver | support | arrow of light | L20 / L19 / L21 / L20 / L17 | 15.11 | 0.17 | 523 | 429 | 114% | 94% | 14.4% | 0 | bounce_cap |

### Guild level 15

| Rank | Guild | Role | Kit | Highest tier (Drow / Human P5 / Elf P4 / Dwarf P4 / Troll P3) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.82) | vs Human P5 Raw | vs Elf P4 Raw | SP downtime | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Grovekeeper | caster | hurl boulder | L33 / L31 / L30 / L36 / L33 | 7.50 | 0.42 | 5,903 | 4,841 | 124% | 101% | 22.2% | 1 | death |
| 2 | Coven of Mind | caster | mind shatter | L33 / L29 / L36 / L34 / L32 | 6.52 | 0.36 | 5,058 | 4,147 | 98% | 112% | 16.3% | 1 | death |
| 3 | Cosmologist | caster | solar lance | L27 / L30 / L30 / L30 / L29 | 4.47 | 0.56 | 4,763 | 3,905 | 119% | 109% | 14.7% | 1 | death |
| 4 | Arcane Evoker | caster | concussive force | L28 / L30 / L31 / L30 / L32 | 4.82 | 0.49 | 4,579 | 3,755 | 111% | 113% | 14.6% | 1 | death |
| 5 | Ossuary | caster | mind blast | L31 / L31 / L26 / L29 / L33 | 5.58 | 0.36 | 4,268 | 3,500 | 118% | 108% | 13.4% | 1 | death |
| 6 | Sylvan Warden | hybrid | call wolf | L27 / L27 / L27 / L31 / L26 | 9.62 | 0.48 | 4,088 | 3,352 | 144% | 95% | 16.4% | 1 | death |
| 7 | Gilded Troupe | hybrid | allegory of athol | L31 / L31 / L33 / L31 / L29 | 13.03 | 0.34 | 3,923 | 3,217 | 118% | 99% | 16.8% | 1 | death |
| 8 | Inquisitor of Dusk | caster | censure | L28 / L28 / L28 / L27 / L29 | 5.06 | 0.42 | 3,898 | 3,196 | 101% | 98% | 17.5% | 1 | death |
| 9 | Stormbinder | caster | flame blade | L32 / L28 / L26 / L26 / L27 | 5.90 | 0.29 | 3,775 | 3,096 | 98% | 100% | 13.3% | 1 | death |
| 10 | Dawnweaver | support | hand of balance | L30 / L30 / L33 / L31 / L27 | 11.19 | 0.30 | 3,190 | 2,615 | 143% | 116% | 25.2% | 1 | death |
| 11 | Nightblade | fighter | artery slash | L31 / L28 / L32 / L28 / L27 | 13.03 | 0.20 | 2,414 | 1,980 | 104% | 118% | 0.0% | 1 | death |
| 12 | Paladin | hybrid | hand of balance | L27 / L29 / L28 / L24 / L26 | 10.74 | 0.29 | 2,313 | 1,897 | 130% | 136% | 15.0% | 1 | death |
| 13 | Aegisweaver | support | magic blast | L27 / L27 / L25 / L28 / L27 | 9.50 | 0.23 | 1,936 | 1,587 | 108% | 93% | 13.7% | 1 | death |
| 14 | Ashen Fist | fighter | wyrm palm | L30 / L30 / L27 / L27 / L27 | 12.46 | 0.18 | 1,894 | 1,553 | 108% | 100% | 0.0% | 1 | death |
| 15 | Shapeshifter | hybrid | caustic cyclone | L30 / L29 / L26 / L26 / L26 | 14.16 | 0.17 | 1,826 | 1,498 | 124% | 95% | 14.1% | 1 | death |
| 16 | Ironbound | fighter | bladed fury | L28 / L27 / L24 / L29 / L26 | 11.30 | 0.19 | 1,694 | 1,389 | 95% | 93% | 0.0% | 0 | bounce_cap |

### Guild level 20

| Rank | Guild | Role | Kit | Highest tier (Drow / Human P5 / Elf P4 / Dwarf P4 / Troll P3) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.82) | vs Human P5 Raw | vs Elf P4 Raw | SP downtime | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Ossuary | caster | soul harvest | L40 / L36 / L39 / L32 / L38 | 7.45 | 0.46 | 12,316 | 10,099 | 135% | 119% | 20.2% | 0 | cleared_cap |
| 2 | Coven of Mind | caster | mental collapse | L38 / L37 / L35 / L39 / L36 | 7.14 | 0.42 | 9,907 | 8,124 | 131% | 106% | 17.0% | 1 | death |
| 3 | Grovekeeper | caster | gem blast | L37 / L40 / L39 / L40 / L36 | 7.19 | 0.40 | 9,203 | 7,546 | 128% | 101% | 19.1% | 1 | death |
| 4 | Inquisitor of Dusk | caster | unravelling verdict | L36 / L36 / L36 / L36 / L38 | 7.18 | 0.42 | 8,707 | 7,139 | 120% | 106% | 21.1% | 1 | death |
| 5 | Arcane Evoker | caster | void disintegration | L31 / L36 / L30 / L32 / L33 | 4.79 | 0.45 | 6,454 | 5,292 | 115% | 110% | 13.4% | 1 | death |
| 6 | Gilded Troupe | hybrid | allegory of athol | L40 / L35 / L38 / L38 / L30 | 18.21 | 0.24 | 6,435 | 5,277 | 143% | 105% | 15.2% | 0 | cleared_cap |
| 7 | Cosmologist | caster | comet strike | L33 / L33 / L32 / L34 / L31 | 5.36 | 0.37 | 6,216 | 5,097 | 101% | 102% | 14.0% | 1 | death |
| 8 | Stormbinder | caster | flame blade | L36 / L33 / L39 / L28 / L33 | 7.03 | 0.26 | 5,486 | 4,498 | 100% | 110% | 12.8% | 1 | death |
| 9 | Sylvan Warden | hybrid | call bear | L31 / L39 / L39 / L36 / L33 | 11.10 | 0.35 | 5,060 | 4,150 | 129% | 113% | 14.0% | 1 | death |
| 10 | Shapeshifter | hybrid | wyvern rend | L34 / L31 / L34 / L33 / L28 | 10.63 | 0.26 | 4,736 | 3,883 | 145% | 173% | 12.8% | 1 | death |
| 11 | Nightblade | fighter | shadow execution | L38 / L35 / L35 / L35 / L31 | 12.41 | 0.19 | 4,594 | 3,767 | 112% | 102% | 0.0% | 1 | death |
| 12 | Dawnweaver | support | solar flare | L35 / L33 / L38 / L32 / L32 | 13.29 | 0.19 | 3,876 | 3,178 | 116% | 92% | 19.3% | 0 | bounce_cap |
| 13 | Ironbound | fighter | deathblow | L37 / L37 / L30 / L30 / L28 | 12.02 | 0.17 | 3,700 | 3,034 | 91% | 104% | 0.0% | 1 | death |
| 14 | Ashen Fist | fighter | fists of legend | L34 / L35 / L34 / L35 / L31 | 10.83 | 0.20 | 3,633 | 2,979 | 109% | 102% | 0.0% | 1 | death |
| 15 | Paladin | hybrid | judgment of the sun | L30 / L33 / L29 / L29 / L28 | 10.74 | 0.26 | 3,488 | 2,860 | 125% | 126% | 14.4% | 1 | death |
| 16 | Aegisweaver | support | nullify bolt | L30 / L34 / L33 / L30 / L29 | 9.41 | 0.22 | 2,959 | 2,426 | 116% | 93% | 13.3% | 1 | death |

## Key takeaways and rebalance recommendations before Race Pass 6

1. **Drow lands in the exact glass-cannon dark-elf spellcaster / ruthless assassin identity**:
   - **Casters**: Drow leads every tested race in raw caster XP/min at L5 (`118%` of Human P5), L10 (`121%`), L15 (`110%`), and L20 (`120%`, averaging `8,327` raw vs Human P5 `6,911` and Elf P4 `7,711`). Drow L20 Ossuary hits `12,316` raw (clearing L40), Coven of Mind `9,907` (L38), Grovekeeper `9,203` (L37), and Inquisitor of Dusk `8,707` (L36).
   - **Racial XP tax balances Drow cleanly**: Because Drow carries an `82%` XP multiplier, Drow's effective caster XP/min lands right at `99%` of Human P5 at L20 (`6,828` vs `6,911`) and `100%` at L10 (`929` vs `933`), letting Elf (`0.93x`, `104%` effective at L20) and Human (`1.00x`) stay competitive in total leveling speed while Drow owns raw spell burst.
   - **Fighters**: Drow Nightblade shines with DEX 12 (+2) and STR 11 (+1), clearing L38 at `4,594` raw XP/min (+12% raw vs Human P5 Nightblade `4,114`), while Drow pure fighters overall average `104%` raw / `85%` effective vs Human P5 at L20, keeping Dwarf (`108%` raw) and Human (`100%` eff) ahead for sustained fighter leveling.
2. **Pass 5 fixes hit all three targets**:
   - **Ironbound**: Climbed from L28 (`1,596`) to **L37 (`4,046`)** on Human P5, from L30 (`3,537`) to **L35 (`4,201`)** on Dwarf P5 calibration, and cleared **L37 (`3,700`)** on Drow P5, standing right beside Nightblade and Ashen Fist.
   - **Shapeshifter**: Climbed from `1,958` to **`3,270` (+67%)** on Human P5, `2,506` to **`3,841` (+53%)** on Dwarf P5, and hit **`4,736` (L34)** on Drow P5 (right behind Sylvan Warden `5,060`).
   - **Paladin**: Climbed from `2,148` (L30) to **`2,801` (L33, +30%)** on Human P5, `2,496` (L29) to **`3,256` (L34, +30%)** on Dwarf P5, and hit **`3,488` (L30)** on Drow P5, cleanly above Aegisweaver (`2,556` Human / `2,959` Drow).
3. **Support guild ratios remain healthy**: Dawnweaver solos at `51%` to `60%` of Arcane Evoker on Human P5 (`46%` to `70%` on Drow P5) and Aegisweaver solos at `43%` to `57%` on Human P5 (`42%` to `58%` on Drow P5).
4. **Recommendations before Race Pass 6 (e.g., Mindflayer or Minotaur)**:
   - **Ossuary top-end ceiling**: On high-INT/WIS races with +5% instant-cast (Drow L20 `12,316` raw, L40), Ossuary's `soul harvest` still leads second-place Coven of Mind (`9,907`) by 24%. Watch Mindflayer in Pass 6 (even higher INT); if Mindflayer Ossuary pushes past ~14,000 raw, trim `soul harvest` base damage by 1 to 2 points or raise its SP cost slightly.
   - **Paladin L20 vs Sylvan Warden / Gilded Troupe**: Paladin is no longer at the bottom (`3,488` Drow, `3,256` Dwarf, `2,801` Human), though it still sits slightly below Sylvan Warden (`3,925` Human / `5,060` Drow) because Paladin lacks `dodge`. Keep watching Paladin in Pass 6; if it lags on low-WIS fighter races (like Minotaur), a modest +2% parry scaling at L15+ will smooth it out cleanly.
   - **Troll Pass 3 comparison note**: Troll Pass 3 predates Pass 4/5 fighter and WIS scaling; if we want an updated Troll fighter benchmark after Mindflayer/Minotaur, a quick Troll Pass 5 refresh will reflect Troll's true L15/L20 pure-fighter dominance under the new strike caps.
