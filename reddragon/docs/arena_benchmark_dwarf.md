# HOLM Arena Benchmark: Dwarf Pass 4 (and Elf Pass 4 Re-Verification)

30 December 2026. Following the three Pass 4 rebalance updates uncovered by Elf Pass 3 (expanded `WIS_SPELLS`, L12+ pure-fighter strike and weapon scaling, smooth per-point DEX scaling, and Ossuary `soul harvest` SP cost tuning), all 16 main guilds were re-benchmarked at guild levels 5, 10, 15, and 20 (64 runs per race) across the L1 to L40 neutral corridor for **Elf Pass 4** and **Dwarf Pass 4**, and compared against **Human Pass 2** and **Troll Pass 3**.

Reproduce:
- `cd /workspace/reddragon/game && ../venv/bin/python -m world.benchmark_arena --race Elf --max-tier 40 --out /tmp/arena_elf_pass4.json`
- `cd /workspace/reddragon/game && ../venv/bin/python -m world.benchmark_arena --race Dwarf --max-tier 40 --out /tmp/arena_dwarf_pass4.json`

## Pass 4 rebalance changes applied

1. **Expanded `WIS_SPELLS` (`world/stat_engine.py`)**: Added 22 high-level holy, nature, bardic, and abjuration spells (`arrow of light`, `solar flare`, `gem blast`, `call bear`, `call wolf`, `caustic cyclone`, `hand of balance`, `allegory of athol`, `epic of aurvex`, `glory of kreativ`, `grand finale`, `spellbreaker`, `nullify bolt`, `disrupt arcana`, `dawn reckoning`, `judgment of the sun`, `worldroot quake`, `spirit wind`, `rock rain`, `gaian touch`, `cure light wounds`, `prayer for mankind`) and removed `disrupt arcana` from `INT_SPELLS`.
2. **L12+ pure-fighter scaling (`world/guild_spike.py`, `commands/prestige.py`, `world/benchmark_arena.py`)**:
   - L1 to L11 remain completely untouched (Gnosis and early hit caps preserved).
   - Added `pure_fighter_strike_mult(char)` and `strike_cap(char, crit)` for pure fighters (`Ironbound`, `Ashen Fist`, `Nightblade`) from Level 12 upward, scaling with level, wielded weapon bonus, and STR/DEX `melee_damage_bonus` instead of hard-clipping L20 strikes at 38 normal / 40 crit.
   - Scaled `average_weapon_bonus_for_level(level)` from L12 upward (`+ (lvl - 11) // 2`, raising L15 from 4 to 6 and L20 from 6 to 10).
3. **Smooth per-point DEX scaling and Ossuary `soul harvest` tuning (`world/stat_engine.py`, `world/guild_kit_expansion.py`)**:
   - Switched `dodge_chance` to smooth `0.01 * (DEX - 10)` (DEX 11 gives 29% vs Human DEX 10 28%), `accuracy_bonus` to smooth `0.0075 * (DEX - 10)` on finesse/ranged, and finesse/ranged `melee_damage_bonus` to give DEX 11+ an immediate +1 edge.
   - Raised Ossuary's `soul harvest` base SP cost from 15 to 21 (~18% higher cast cost, increasing SP downtime from 17.6% to 19.4% on Elf and 30.7% on Dwarf).

## Dwarf racial profile

- **Baseline stats**: STR 12 (+2), DEX 11 (+1), CON 12 (+2), INT 8 (-2), WIS 11 (+1), CHA 10 (0).
- **Racial XP multiplier**: `86%` (`0.86x`, vs Human `1.00x`, Elf `0.93x`, Troll `0.87x`).
- **Derived caster multipliers**: `1.07x` WIS spell potency, `0.86x` INT spell potency, `0.99x` max SP pool, `1.01x` SP regen.
- **Racial traits**: Small size, darkvision, poison resilience, occasionally finds gold or gems.

## Cross-race summary: Human P2 vs Troll P3 vs Elf P3/P4 vs Dwarf P4

| Level | Race | Top Guild (Raw XP/min) | Median Raw XP/min | Median Eff. XP/min | Bottom Guild (Raw XP/min) | Fighters vs Human P2 (Raw / Eff) | Casters vs Human P2 (Raw / Eff) | Dawn / Aegis vs Evoker |
| ---: | --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| L5 | Human P2 (1.00x) | Sylvan Warden (405) | 338 | 339 | Ashen Fist (171) | 100% / 100% | 100% / 100% | 51% / 55% |
| L5 | Troll P3 (0.87x) | Sylvan Warden (415) | 329 | 286 | Dawnweaver (183) | 145% / 126% | 94% / 81% | 56% / 57% |
| L5 | Elf P3 (0.93x) | Sylvan Warden (570) | 362 | 337 | Ashen Fist (171) | 99% / 92% | 108% / 100% | 50% / 49% |
| L5 | Elf P4 (0.93x) | Sylvan Warden (589) | 380 | 353 | Ashen Fist (170) | 107% / 99% | 117% / 109% | 58% / 59% |
| L5 | Dwarf P4 (0.86x) | Sylvan Warden (613) | 344 | 296 | Ashen Fist (195) | 119% / 103% | 110% / 94% | 72% / 69% |
| L10 | Human P2 (1.00x) | Gilded Troupe (1,804) | 866 | 867 | Dawnweaver (459) | 100% / 100% | 100% / 100% | 54% / 57% |
| L10 | Troll P3 (0.87x) | Gilded Troupe (1,472) | 812 | 707 | Dawnweaver (395) | 132% / 115% | 92% / 80% | 47% / 51% |
| L10 | Elf P3 (0.93x) | Gilded Troupe (1,920) | 925 | 861 | Dawnweaver (432) | 101% / 94% | 108% / 101% | 47% / 54% |
| L10 | Elf P4 (0.93x) | Gilded Troupe (2,681) | 1,007 | 937 | Ironbound (532) | 107% / 99% | 116% / 107% | 60% / 68% |
| L10 | Dwarf P4 (0.86x) | Gilded Troupe (2,696) | 916 | 787 | Ironbound (579) | 117% / 101% | 103% / 89% | 64% / 62% |
| L15 | Human P2 (1.00x) | Coven of Mind (5,151) | 3,081 | 3,081 | Ironbound (1,014) | 100% / 100% | 100% / 100% | 54% / 43% |
| L15 | Troll P3 (0.87x) | Coven of Mind (3,462) | 2,089 | 1,817 | Ironbound (1,147) | 120% / 104% | 76% / 66% | 47% / 44% |
| L15 | Elf P3 (0.93x) | Grovekeeper (5,829) | 2,986 | 2,777 | Ironbound (1,014) | 100% / 93% | 102% / 95% | 70% / 48% |
| L15 | Elf P4 (0.93x) | Grovekeeper (5,829) | 3,860 | 3,589 | Paladin (1,703) | 168% / 156% | 104% / 97% | 68% / 52% |
| L15 | Dwarf P4 (0.86x) | Grovekeeper (4,536) | 2,945 | 2,533 | Aegisweaver (1,490) | 181% / 156% | 90% / 77% | 68% / 44% |
| L20 | Human P2 (1.00x) | Ossuary (9,703) | 4,214 | 4,214 | Ironbound (1,596) | 100% / 100% | 100% / 100% | 60% / 45% |
| L20 | Troll P3 (0.87x) | Ossuary (6,646) | 2,990 | 2,601 | Paladin (1,526) | 110% / 96% | 73% / 63% | 50% / 47% |
| L20 | Elf P3 (0.93x) | Ossuary (10,387) | 4,918 | 4,574 | Ironbound (1,596) | 100% / 93% | 105% / 97% | 63% / 41% |
| L20 | Elf P4 (0.93x) | Ossuary (10,387) | 4,739 | 4,407 | Shapeshifter (2,740) | 204% / 190% | 110% / 102% | 72% / 54% |
| L20 | Dwarf P4 (0.86x) | Ossuary (8,879) | 4,995 | 4,296 | Paladin (2,496) | 219% / 188% | 98% / 84% | 70% / 54% |

## Elf Pass 3 -> Pass 4 before/after highlights

| Level | Guild | Role | Kit | Highest Tier | Elf P3 Raw | Elf P4 Raw | Delta | Rounds/kill |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | --- |
| L10 | Gilded Troupe | hybrid | allegory of athol | L25 -> L26 | 1,920 | 2,681 | +40% | 11.05 -> 10.47 |
| L10 | Inquisitor of Dusk | caster | hand of balance | L21 -> L22 | 1,077 | 1,290 | +20% | 7.70 -> 6.35 |
| L10 | Paladin | hybrid | arrow of light | L21 -> L22 | 879 | 1,056 | +20% | 8.90 -> 7.90 |
| L10 | Dawnweaver | support | arrow of light | L18 -> L21 | 432 | 554 | +28% | 15.08 -> 13.97 |
| L10 | Aegisweaver | support | spellbreaker | L21 -> L20 | 495 | 625 | +26% | 14.21 -> 10.93 |
| L15 | Sylvan Warden | hybrid | call wolf | L29 -> L27 | 2,789 | 4,311 | +55% | 12.92 -> 9.61 |
| L15 | Gilded Troupe | hybrid | allegory of athol | L32 -> L33 | 3,183 | 3,967 | +25% | 15.39 -> 13.60 |
| L15 | Nightblade | fighter | artery slash | L27 -> L32 | 1,344 | 2,054 | +53% | 17.38 -> 13.32 |
| L15 | Ashen Fist | fighter | wyrm palm | L25 -> L27 | 1,074 | 1,891 | +76% | 15.61 -> 10.68 |
| L15 | Ironbound | fighter | bladed fury | L25 -> L24 | 1,014 | 1,824 | +80% | 15.30 -> 9.42 |
| L20 | Grovekeeper | caster | gem blast | L39 -> L39 | 7,124 | 9,155 | +29% | 9.07 -> 7.11 |
| L20 | Nightblade | fighter | shadow execution | L28 -> L35 | 2,232 | 4,488 | +101% | 16.00 -> 11.16 |
| L20 | Ironbound | fighter | deathblow | L28 -> L30 | 1,596 | 3,549 | +122% | 16.00 -> 9.26 |
| L20 | Ashen Fist | fighter | fists of legend | L28 -> L34 | 1,854 | 3,547 | +91% | 16.04 -> 11.14 |
| L20 | Paladin | hybrid | hand of balance | L30 -> L29 | 2,082 | 2,762 | +33% | 13.89 -> 11.85 |
| L20 | Shapeshifter | hybrid | caustic cyclone | L30 -> L34 | 2,062 | 2,740 | +33% | 16.59 -> 16.43 |
| L20 | Aegisweaver | support | nullify bolt | L32 -> L33 | 2,712 | 3,178 | +17% | 11.72 -> 9.97 |
| L20 | Ossuary | caster | soul harvest | L39 -> L39 | 10,387 | 10,387 | +0% | 7.87 -> 7.87 |

## Dwarf Pass 4 full benchmark results

### Guild level 5

| Rank | Guild | Role | Kit | Highest tier (Dwarf / Elf P4 / Human P2 / Troll P3) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.86) | vs Elf P4 Raw | vs Human P2 Raw | SP downtime | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Sylvan Warden | hybrid | willow roots | L18 / L17 / L19 / L17 | 9.29 | 0.34 | 613 | 527 | 104% | 151% | 17.3% | 1 | undefined |
| 2 | Paladin | hybrid | dawn judgment | L16 / L20 / L16 / L16 | 8.14 | 0.40 | 489 | 421 | 115% | 130% | 18.2% | 1 | undefined |
| 3 | Inquisitor of Dusk | caster | arrow of light | L18 / L16 / L17 / L17 | 8.85 | 0.29 | 486 | 418 | 96% | 139% | 17.8% | 1 | undefined |
| 4 | Grovekeeper | caster | hurl boulder | L17 / L17 / L16 / L16 | 9.29 | 0.30 | 431 | 371 | 102% | 121% | 18.3% | 1 | undefined |
| 5 | Cosmologist | caster | crimson tide | L19 / L15 / L16 / L17 | 11.11 | 0.21 | 398 | 343 | 80% | 100% | 16.2% | 0 | undefined |
| 6 | Coven of Mind | caster | mind lance | L17 / L16 / L18 / L16 | 10.12 | 0.25 | 389 | 334 | 98% | 99% | 16.1% | 1 | undefined |
| 7 | Stormbinder | caster | magma boulder | L16 / L17 / L16 / L17 | 8.97 | 0.31 | 379 | 326 | 99% | 114% | 16.8% | 1 | undefined |
| 8 | Arcane Evoker | caster | prismatic bolt | L17 / L17 / L16 / L17 | 10.55 | 0.25 | 351 | 302 | 93% | 102% | 15.2% | 0 | undefined |
| 9 | Ossuary | caster | harm body | L16 / L17 / L18 / L16 | 9.48 | 0.27 | 337 | 290 | 88% | 95% | 13.7% | 0 | undefined |
| 10 | Gilded Troupe | hybrid | vaulting strike | L13 / L13 / L13 / L15 | 15.29 | 0.31 | 266 | 229 | 118% | 105% | 0.0% | 0 | undefined |
| 11 | Nightblade | fighter | backstab | L13 / L13 / L14 / L15 | 14.26 | 0.33 | 265 | 228 | 107% | 127% | 0.0% | 0 | undefined |
| 12 | Shapeshifter | hybrid | rending bite | L14 / L14 / L14 / L15 | 16.20 | 0.29 | 264 | 227 | 120% | 120% | 0.0% | 0 | undefined |
| 13 | Dawnweaver | support | arrow of light | L15 / L16 / L14 / L11 | 13.89 | 0.24 | 252 | 217 | 115% | 145% | 22.7% | 0 | undefined |
| 14 | Aegisweaver | support | disrupt arcana | L16 / L15 / L14 / L13 | 14.07 | 0.20 | 243 | 209 | 109% | 130% | 15.8% | 0 | undefined |
| 15 | Ironbound | fighter | cleave | L13 / L12 / L12 / L14 | 14.75 | 0.23 | 198 | 170 | 115% | 115% | 0.0% | 0 | undefined |
| 16 | Ashen Fist | fighter | tiger claw | L14 / L13 / L13 / L15 | 14.68 | 0.21 | 195 | 167 | 115% | 114% | 0.0% | 0 | undefined |

### Guild level 10

| Rank | Guild | Role | Kit | Highest tier (Dwarf / Elf P4 / Human P2 / Troll P3) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.86) | vs Elf P4 Raw | vs Human P2 Raw | SP downtime | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Gilded Troupe | hybrid | allegory of athol | L25 / L26 / L25 / L24 | 10.54 | 0.53 | 2,696 | 2,318 | 101% | 149% | 26.8% | 1 | undefined |
| 2 | Sylvan Warden | hybrid | storm infusion | L29 / L26 / L25 / L23 | 13.78 | 0.23 | 1,792 | 1,541 | 95% | 120% | 18.7% | 1 | undefined |
| 3 | Inquisitor of Dusk | caster | hand of balance | L23 / L22 / L23 / L24 | 8.03 | 0.31 | 1,260 | 1,083 | 98% | 125% | 17.9% | 1 | undefined |
| 4 | Paladin | hybrid | arrow of light | L23 / L22 / L21 / L22 | 10.06 | 0.28 | 1,132 | 973 | 107% | 127% | 18.6% | 1 | undefined |
| 5 | Shapeshifter | hybrid | caustic gale | L26 / L24 / L21 / L22 | 14.36 | 0.20 | 1,124 | 966 | 105% | 130% | 20.1% | 1 | undefined |
| 6 | Grovekeeper | caster | hurl boulder | L24 / L25 / L22 / L23 | 10.09 | 0.24 | 1,074 | 924 | 89% | 113% | 16.5% | 1 | undefined |
| 7 | Cosmologist | caster | zenith flare | L24 / L25 / L22 / L24 | 10.42 | 0.20 | 969 | 833 | 80% | 89% | 14.8% | 0 | undefined |
| 8 | Arcane Evoker | caster | force lance | L22 / L22 / L24 / L22 | 9.74 | 0.26 | 957 | 823 | 104% | 113% | 14.9% | 1 | undefined |
| 9 | Ossuary | caster | mind rend | L23 / L21 / L23 / L23 | 10.24 | 0.21 | 874 | 752 | 95% | 95% | 14.9% | 0 | undefined |
| 10 | Stormbinder | caster | magma boulder | L22 / L22 / L25 / L23 | 9.94 | 0.23 | 817 | 703 | 80% | 96% | 15.2% | 0 | undefined |
| 11 | Coven of Mind | caster | mind lance | L22 / L22 / L22 / L19 | 12.12 | 0.21 | 798 | 686 | 81% | 92% | 15.1% | 0 | undefined |
| 12 | Nightblade | fighter | throat strike | L23 / L23 / L23 / L23 | 16.39 | 0.19 | 763 | 656 | 113% | 119% | 0.0% | 0 | undefined |
| 13 | Ashen Fist | fighter | wyrm palm | L21 / L21 / L21 / L21 | 14.45 | 0.20 | 638 | 549 | 107% | 115% | 0.0% | 0 | undefined |
| 14 | Dawnweaver | support | arrow of light | L20 / L21 / L19 / L17 | 15.59 | 0.22 | 615 | 529 | 111% | 134% | 20.1% | 0 | undefined |
| 15 | Aegisweaver | support | spellbreaker | L21 / L20 / L21 / L19 | 13.62 | 0.18 | 593 | 510 | 95% | 123% | 14.1% | 0 | undefined |
| 16 | Ironbound | fighter | blade dance | L20 / L20 / L20 / L21 | 13.56 | 0.20 | 579 | 498 | 109% | 118% | 0.0% | 0 | undefined |

### Guild level 15

| Rank | Guild | Role | Kit | Highest tier (Dwarf / Elf P4 / Human P2 / Troll P3) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.86) | vs Elf P4 Raw | vs Human P2 Raw | SP downtime | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Grovekeeper | caster | hurl boulder | L36 / L30 / L31 / L33 | 8.49 | 0.27 | 4,536 | 3,901 | 78% | 95% | 22.2% | 1 | undefined |
| 2 | Coven of Mind | caster | mind shatter | L34 / L36 / L29 / L32 | 8.64 | 0.29 | 4,194 | 3,607 | 93% | 81% | 19.9% | 1 | undefined |
| 3 | Cosmologist | caster | solar lance | L30 / L30 / L30 / L29 | 6.08 | 0.37 | 4,063 | 3,494 | 93% | 102% | 17.8% | 1 | undefined |
| 4 | Ossuary | caster | mind blast | L29 / L26 / L31 / L33 | 6.19 | 0.37 | 3,697 | 3,180 | 93% | 103% | 16.9% | 1 | undefined |
| 5 | Gilded Troupe | hybrid | allegory of athol | L31 / L33 / L31 / L29 | 14.10 | 0.30 | 3,434 | 2,953 | 87% | 103% | 20.2% | 1 | undefined |
| 6 | Arcane Evoker | caster | concussive force | L30 / L31 / L30 / L32 | 6.53 | 0.31 | 3,369 | 2,897 | 83% | 82% | 15.8% | 1 | undefined |
| 7 | Stormbinder | caster | flame blade | L26 / L26 / L28 / L27 | 5.41 | 0.46 | 3,352 | 2,883 | 89% | 87% | 17.1% | 1 | undefined |
| 8 | Inquisitor of Dusk | caster | censure | L27 / L28 / L28 / L29 | 5.68 | 0.39 | 3,168 | 2,724 | 80% | 82% | 24.8% | 1 | undefined |
| 9 | Sylvan Warden | hybrid | call wolf | L31 / L27 / L27 / L26 | 12.80 | 0.23 | 2,723 | 2,342 | 63% | 96% | 17.3% | 0 | undefined |
| 10 | Nightblade | fighter | artery slash | L28 / L32 / L27 / L27 | 10.94 | 0.30 | 2,633 | 2,264 | 128% | 196% | 0.0% | 1 | undefined |
| 11 | Dawnweaver | support | hand of balance | L31 / L33 / L30 / L27 | 12.57 | 0.19 | 2,299 | 1,977 | 84% | 103% | 23.8% | 0 | undefined |
| 12 | Ashen Fist | fighter | wyrm palm | L27 / L27 / L25 / L27 | 10.48 | 0.24 | 1,907 | 1,640 | 101% | 178% | 0.0% | 1 | undefined |
| 13 | Shapeshifter | hybrid | caustic cyclone | L26 / L26 / L29 / L26 | 12.97 | 0.24 | 1,728 | 1,486 | 90% | 118% | 18.3% | 0 | undefined |
| 14 | Ironbound | fighter | bladed fury | L29 / L24 / L25 / L26 | 11.86 | 0.17 | 1,668 | 1,434 | 91% | 164% | 0.0% | 0 | undefined |
| 15 | Paladin | hybrid | hand of balance | L24 / L28 / L26 / L26 | 10.16 | 0.26 | 1,584 | 1,363 | 93% | 115% | 15.3% | 0 | undefined |
| 16 | Aegisweaver | support | magic blast | L28 / L25 / L27 / L27 | 12.00 | 0.17 | 1,490 | 1,281 | 71% | 83% | 16.8% | 0 | undefined |

### Guild level 20

| Rank | Guild | Role | Kit | Highest tier (Dwarf / Elf P4 / Human P2 / Troll P3) | Rounds/kill | Kills/min | Raw XP/min | Eff. XP/min (x0.86) | vs Elf P4 Raw | vs Human P2 Raw | SP downtime | Deaths | Stop |
| ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Ossuary | caster | soul harvest | L32 / L39 / L36 / L38 | 6.97 | 0.55 | 8,879 | 7,636 | 85% | 92% | 30.7% | 1 | undefined |
| 2 | Grovekeeper | caster | gem blast | L40 / L39 / L40 / L36 | 8.28 | 0.32 | 8,577 | 7,376 | 94% | 119% | 24.0% | 0 | undefined |
| 3 | Coven of Mind | caster | mental collapse | L39 / L35 / L37 / L36 | 9.43 | 0.27 | 7,029 | 6,045 | 75% | 93% | 19.2% | 1 | undefined |
| 4 | Inquisitor of Dusk | caster | unravelling verdict | L36 / L36 / L36 / L38 | 8.90 | 0.32 | 6,941 | 5,970 | 85% | 96% | 27.3% | 1 | undefined |
| 5 | Arcane Evoker | caster | void disintegration | L32 / L30 / L36 / L33 | 6.23 | 0.36 | 5,586 | 4,804 | 95% | 99% | 16.4% | 1 | undefined |
| 6 | Cosmologist | caster | comet strike | L34 / L32 / L33 / L31 | 6.92 | 0.30 | 5,577 | 4,796 | 92% | 91% | 15.5% | 1 | undefined |
| 7 | Stormbinder | caster | flame blade | L28 / L39 / L33 / L33 | 6.50 | 0.45 | 5,390 | 4,635 | 108% | 98% | 15.6% | 1 | undefined |
| 8 | Gilded Troupe | hybrid | allegory of athol | L38 / L38 / L35 / L30 | 18.74 | 0.21 | 5,053 | 4,345 | 82% | 112% | 16.5% | 0 | undefined |
| 9 | Nightblade | fighter | shadow execution | L35 / L35 / L28 / L31 | 10.95 | 0.26 | 4,937 | 4,246 | 110% | 221% | 0.0% | 1 | undefined |
| 10 | Sylvan Warden | hybrid | call bear | L36 / L39 / L39 / L33 | 14.87 | 0.23 | 4,862 | 4,181 | 109% | 124% | 17.0% | 1 | undefined |
| 11 | Ashen Fist | fighter | fists of legend | L35 / L34 / L28 / L31 | 11.08 | 0.20 | 3,942 | 3,390 | 111% | 213% | 0.0% | 1 | undefined |
| 12 | Dawnweaver | support | solar flare | L32 / L38 / L33 / L32 | 12.06 | 0.24 | 3,901 | 3,355 | 93% | 117% | 27.6% | 0 | undefined |
| 13 | Ironbound | fighter | deathblow | L30 / L30 / L28 / L28 | 9.21 | 0.25 | 3,537 | 3,042 | 100% | 222% | 0.0% | 1 | undefined |
| 14 | Aegisweaver | support | nullify bolt | L30 / L33 / L34 / L29 | 10.14 | 0.21 | 2,991 | 2,572 | 94% | 117% | 15.0% | 1 | undefined |
| 15 | Shapeshifter | hybrid | caustic cyclone | L33 / L34 / L31 / L28 | 17.76 | 0.15 | 2,506 | 2,155 | 91% | 128% | 14.9% | 1 | undefined |
| 16 | Paladin | hybrid | hand of balance | L29 / L29 / L30 / L28 | 12.96 | 0.20 | 2,496 | 2,146 | 90% | 116% | 14.4% | 1 | undefined |

## Key takeaways and rebalance recommendations before Race Pass 5

1. **Pure fighters closed the L15/L20 canyon without stealing caster burst**: On Elf, L20 pure fighters jumped from `1,596..2,232` XP/min (stalling at L28, 16 rounds/kill) to `3,547..4,488` XP/min (clearing L30 to L35 in 9.3 to 11.2 rounds/kill). On Dwarf, L20 pure fighters average `4,139` XP/min raw (`3,560` effective), beating Elf pure fighters (`3,862` raw) by +7.2% thanks to STR 12 and CON 12 while staying cleanly below top casters (`5,586..8,879` raw) so casters keep the burst crown.
2. **Dwarf lands in the exact "sturdy fighter / divine-nature bruiser, weak arcane caster" identity**:
   - **Fighters**: Dwarf beats Elf pure fighters at every checkpoint (L5 `219` vs `196`, L10 `660` vs `601`, L15 `2,069` vs `1,923`, L20 `4,139` vs `3,862` raw), with L20 Dwarf Nightblade (`4,937`) and Ashen Fist (`3,942`) both clearing L35.
   - **WIS vs INT casters**: Dwarf WIS casters (WIS 11, `1.07x`) hold up strongly (L20 Grovekeeper `8,577` raw clearing L40, L20 Sylvan Warden `4,862` raw), while Dwarf INT casters (INT 8, `0.86x`) clearly lag Elf (L20 Coven of Mind `7,029` vs `9,326`, L20 Inquisitor `6,941` vs `8,176`, L20 Ossuary `8,879` vs `10,387` with `30.7%` SP downtime).
   - **Racial XP tax**: Dwarf's `0.86x` XP rate keeps Dwarf's effective median (`4,296` at L20) slightly below Elf's (`4,407` at L20), giving Human (`1.00x`) and Elf (`0.93x`) a clean leveling-speed advantage despite Dwarf's survivability.
3. **WIS_SPELLS expansion paid off immediately**: Elf L10 Gilded Troupe jumped +40% (`1,920 -> 2,681`), L15 Sylvan Warden jumped +55% (`2,789 -> 4,311`), L20 Grovekeeper jumped +29% (`7,124 -> 9,155`), and L20 Paladin/Shapeshifter jumped +33% each.
4. **Support guild ratios remain healthy**: Dwarf Dawnweaver solos at 64% to 72% of Dwarf Arcane Evoker and Aegisweaver solos at 44% to 69% across all four checkpoints (Elf P4: 58% to 72% Dawnweaver, 52% to 68% Aegisweaver).
5. **Recommendations before Race Pass 5 (e.g., Mindflayer or Minotaur)**:
   - **Ironbound vs Nightblade/Ashen Fist at L20**: Nightblade (`4,937` Dwarf / `4,488` Elf, L35) and Ashen Fist (`3,942` Dwarf / `3,547` Elf, L34 to L35) both outpace Ironbound (`3,537` Dwarf / `3,549` Elf, L30) because Ironbound's L20 `deathblow` takes more incoming hits without Nightblade's higher evasion/finesse or Ashen Fist's survivability. Giving Ironbound a modest passive armor/parry mitigation bump in combat will let the heavy tank push L33 to L34 alongside Nightblade and Ashen Fist.
   - **Hybrid L20 ceiling (Paladin and Shapeshifter)**: At L20, Paladin (`2,496` Dwarf / `2,762` Elf) and Shapeshifter (`2,506` Dwarf / `2,740` Elf) now sit at the bottom of the 16-guild table behind pure fighters and base supports. Both rely on mid-tier L9/L14 spells (`hand of balance` and `caustic cyclone`) without a strong L18 to L20 finisher; adding or tuning an L18+ offensive finisher for Paladin and Shapeshifter will lift them into the 4,000 to 5,000 XP/min hybrid band.
   - **Refresh Human baseline (Pass 4)**: Because Human Pass 2 was run before Pass 4's L12+ pure-fighter scaling and WIS_SPELLS expansion, re-running Human once alongside Pass 5 will give an apples-to-apples 1.00x baseline for pure fighters going forward.
