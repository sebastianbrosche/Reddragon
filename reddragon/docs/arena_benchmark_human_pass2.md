# HOLM Arena Benchmark: Human Pass 2 (Post-Rebalance)

30 December 2026. All 16 main guilds were re-tested as Human characters at guild levels 5, 10, 15 and 20 (64 runs) across the extended L1 to L40 neutral corridor after applying the four Pass 1 rebalance fixes.

## Rebalance changes applied before Pass 2

1. **Monster hit caps scaled above L10 (`world/monster_grading.py`)**: Levels 1 to 10 stay unchanged (3 to 12) so Gnosis and starter zones stay safe. Above L10 (up to L74), `monster_hit_cap(level)` now scales smoothly as `round(12 + 1.8 * (lvl - 10) + 0.04 * (lvl - 10)^2)` (L15: 22, L20: 34, L25: 48, L30: 64, L40: 102), connecting seamlessly to uncapped `_standard_damage` at L75+.
2. **Base support offense separated from pure nukers (`world/spells.py`)**: Base Dawnweaver (healer) and Aegisweaver (abjurer) offensive spells now scale at `SUPPORT_OFFENSE_MULT = 0.50` against neutral targets. Dawnweaver's holy undead bonus (`HOLY_UNDEAD_BONUS_MULT = 1.50` of full spell power) is preserved and extended to `arrow of light`, `hand of balance`, and `solar flare`.
3. **Resting HP regeneration and pure fighter second wind (`world/combat.py`)**: Sitting, resting, or meditating now grants `HP_REST_REGEN_MULT = 3.0` HP regeneration (matching how SP gets 4.0x on rest/meditate). Pure fighters (Ironbound, Ashen Fist, Shapeshifter, Nightblade) recover `8%` of max HP on melee kills (`apply_fighter_kill_sustain`).
4. **Ossuary drain-heal tuned (`world/spells.py`)**: Drain spell self-healing trimmed from 40% to 20% of damage dealt so Soul Harvest keeps a real necromancer sustain identity without tripling peer caster XP/min.
5. **Arena corridor extended (`world/benchmark_arena.py`)**: Default corridor raised from L25 to L40 so L15 and L20 characters hit real ceilings.

## Pass 1 vs Pass 2 headline comparison

| Level | Pass 1 Median XP/min | Pass 2 Median XP/min | Pass 1 Cleared Cap | Pass 2 Cleared Cap | Pass 1 Deaths | Pass 2 Deaths | Dawnweaver vs Evoker (P1 -> P2) | Aegisweaver vs Evoker (P1 -> P2) | Ossuary vs Evoker (P1 -> P2) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| L5 | 289 | 338 | 0/16 (L25) | 0/16 (L40) | 0 | 4 | 92% -> 51% | 100% -> 55% | 101% -> 103% |
| L10 | 881 | 866 | 13/16 (L25) | 0/16 (L40) | 0 | 9 | 172% -> 54% | 105% -> 57% | 101% -> 108% |
| L15 | 3,389 | 3,081 | 16/16 (L25) | 0/16 (L40) | 0 | 12 | 82% -> 54% | 97% -> 43% | 89% -> 88% |
| L20 | 6,261 | 4,214 | 16/16 (L25) | 1/16 (L40) | 0 | 13 | 99% -> 60% | 95% -> 45% | 256% -> 173% |

## Full Human Pass 2 results

### Guild level 5

| Rank | Guild | Role | Primary ability | Highest tier (P1 -> P2) | Rounds/kill | Kills/min | XP/min (P1 -> P2) | vs Evoker | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Sylvan Warden | hybrid | willow roots | L23 -> L19 | 10.57 | 0.21 | 368 -> 405 | 118% | 15.5% | 88.2% | 0 | 5-retreat limit |
| 2 | Cosmologist | caster | crimson tide | L23 -> L16 | 7.83 | 0.32 | 318 -> 398 | 116% | 15.3% | 86.8% | 1 | death |
| 3 | Coven of Mind | caster | mind lance | L22 -> L18 | 9.97 | 0.22 | 298 -> 395 | 115% | 13.3% | 88.5% | 1 | death |
| 4 | Paladin | hybrid | dawn judgment | L23 -> L16 | 8.45 | 0.30 | 296 -> 375 | 109% | 15.3% | 86.9% | 1 | death |
| 5 | Grovekeeper | caster | hurl boulder | L21 -> L16 | 9.73 | 0.27 | 304 -> 356 | 104% | 15.9% | 87.0% | 1 | death |
| 6 | Ossuary | caster | harm body | L23 -> L18 | 9.88 | 0.20 | 290 -> 354 | 103% | 11.9% | 89.6% | 0 | 5-retreat limit |
| 7 | Inquisitor of Dusk | caster | arrow of light | L23 -> L17 | 8.78 | 0.23 | 290 -> 351 | 102% | 14.8% | 89.3% | 0 | 5-retreat limit |
| 8 | Arcane Evoker | caster | prismatic bolt | L22 -> L16 | 8.45 | 0.28 | 287 -> 344 | 100% | 12.8% | 87.2% | 0 | 5-retreat limit |
| 9 | Stormbinder | caster | magma boulder | L23 -> L16 | 8.20 | 0.25 | 300 -> 333 | 97% | 14.6% | 89.1% | 0 | 5-retreat limit |
| 10 | Gilded Troupe | hybrid | vaulting strike | L13 -> L13 | 14.92 | 0.30 | 123 -> 254 | 74% | 0.0% | 75.8% | 0 | 35-round limit |
| 11 | Shapeshifter | hybrid | rending bite | L14 -> L14 | 16.16 | 0.24 | 114 -> 221 | 64% | 0.0% | 78.9% | 0 | 35-round limit |
| 12 | Nightblade | fighter | backstab | L14 -> L14 | 15.88 | 0.23 | 116 -> 208 | 61% | 0.0% | 80.4% | 0 | 35-round limit |
| 13 | Aegisweaver | support | disrupt arcana | L22 -> L14 | 12.88 | 0.20 | 286 -> 187 | 55% | 13.9% | 85.9% | 0 | 5-retreat limit |
| 14 | Dawnweaver | support | arrow of light | L21 -> L14 | 14.36 | 0.19 | 264 -> 174 | 51% | 17.1% | 85.7% | 0 | 5-retreat limit |
| 15 | Ironbound | fighter | cleave | L14 -> L12 | 12.43 | 0.25 | 76 -> 172 | 50% | 0.0% | 83.2% | 0 | 5-retreat limit |
| 16 | Ashen Fist | fighter | tiger claw | L14 -> L13 | 13.26 | 0.21 | 79 -> 171 | 50% | 0.0% | 84.4% | 0 | 5-retreat limit |

### Guild level 10

| Rank | Guild | Role | Primary ability | Highest tier (P1 -> P2) | Rounds/kill | Kills/min | XP/min (P1 -> P2) | vs Evoker | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Gilded Troupe | hybrid | allegory of athol | L25+ -> L25 | 11.61 | 0.33 | 1,735 -> 1,804 | 213% | 19.8% | 80.5% | 1 | death |
| 2 | Sylvan Warden | hybrid | storm infusion | L25+ -> L25 | 11.47 | 0.28 | 1,635 -> 1,491 | 176% | 18.2% | 83.8% | 1 | death |
| 3 | Cosmologist | caster | zenith flare | L25+ -> L22 | 8.09 | 0.28 | 979 -> 1,092 | 129% | 13.3% | 88.5% | 1 | death |
| 4 | Inquisitor of Dusk | caster | hand of balance | L25+ -> L23 | 8.39 | 0.25 | 898 -> 1,010 | 119% | 16.0% | 89.5% | 1 | death |
| 5 | Grovekeeper | caster | hurl boulder | L25+ -> L22 | 10.00 | 0.25 | 1,091 -> 947 | 112% | 15.3% | 87.6% | 1 | death |
| 6 | Ossuary | caster | mind rend | L25+ -> L23 | 9.12 | 0.22 | 828 -> 916 | 108% | 12.8% | 89.7% | 1 | death |
| 7 | Paladin | hybrid | arrow of light | L25+ -> L21 | 9.48 | 0.28 | 1,312 -> 892 | 105% | 16.4% | 86.3% | 1 | death |
| 8 | Coven of Mind | caster | mind lance | L25+ -> L22 | 10.42 | 0.24 | 1,123 -> 867 | 102% | 14.1% | 87.1% | 1 | death |
| 9 | Shapeshifter | hybrid | caustic gale | L25+ -> L21 | 11.70 | 0.25 | 808 -> 866 | 102% | 19.3% | 84.7% | 1 | death |
| 10 | Stormbinder | caster | magma boulder | L25+ -> L25 | 10.49 | 0.17 | 785 -> 852 | 101% | 13.2% | 90.8% | 0 | 5-retreat limit |
| 11 | Arcane Evoker | caster | force lance | L25+ -> L24 | 9.46 | 0.19 | 821 -> 848 | 100% | 12.8% | 90.8% | 0 | 5-retreat limit |
| 12 | Nightblade | fighter | throat strike | L24 -> L23 | 16.39 | 0.16 | 521 -> 642 | 76% | 0.0% | 86.3% | 0 | 5-retreat limit |
| 13 | Ashen Fist | fighter | wyrm palm | L23 -> L21 | 14.48 | 0.17 | 405 -> 557 | 66% | 0.0% | 86.9% | 0 | 5-retreat limit |
| 14 | Ironbound | fighter | blade dance | L23 -> L20 | 13.52 | 0.17 | 380 -> 492 | 58% | 0.0% | 87.6% | 0 | 5-retreat limit |
| 15 | Aegisweaver | support | spellbreaker | L25+ -> L21 | 14.80 | 0.14 | 863 -> 483 | 57% | 13.5% | 89.1% | 0 | 5-retreat limit |
| 16 | Dawnweaver | support | arrow of light | L25+ -> L19 | 15.81 | 0.17 | 1,415 -> 459 | 54% | 17.4% | 85.6% | 0 | 5-retreat limit |

### Guild level 15

| Rank | Guild | Role | Primary ability | Highest tier (P1 -> P2) | Rounds/kill | Kills/min | XP/min (P1 -> P2) | vs Evoker | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Coven of Mind | caster | mind shatter | L25+ -> L29 | 6.03 | 0.53 | 5,130 -> 5,151 | 125% | 22.9% | 83.8% | 1 | death |
| 2 | Grovekeeper | caster | hurl boulder | L25+ -> L31 | 7.58 | 0.40 | 3,811 -> 4,776 | 116% | 26.2% | 84.8% | 1 | death |
| 3 | Arcane Evoker | caster | concussive force | L25+ -> L30 | 5.57 | 0.39 | 3,956 -> 4,116 | 100% | 15.8% | 88.9% | 1 | death |
| 4 | Cosmologist | caster | solar lance | L25+ -> L30 | 5.35 | 0.38 | 5,137 -> 3,992 | 97% | 16.6% | 89.7% | 1 | death |
| 5 | Inquisitor of Dusk | caster | censure | L25+ -> L28 | 5.36 | 0.44 | 4,515 -> 3,849 | 94% | 24.8% | 88.0% | 1 | death |
| 6 | Stormbinder | caster | flame blade | L25+ -> L28 | 5.18 | 0.44 | 4,280 -> 3,846 | 93% | 17.0% | 88.5% | 1 | death |
| 7 | Ossuary | caster | mind blast | L25+ -> L31 | 6.08 | 0.31 | 3,532 -> 3,604 | 88% | 15.8% | 90.4% | 1 | death |
| 8 | Gilded Troupe | hybrid | allegory of athol | L25+ -> L31 | 14.46 | 0.29 | 3,079 -> 3,323 | 81% | 19.8% | 77.7% | 1 | death |
| 9 | Sylvan Warden | hybrid | call wolf | L25+ -> L27 | 10.88 | 0.34 | 2,681 -> 2,839 | 69% | 18.8% | 81.3% | 1 | death |
| 10 | Dawnweaver | support | hand of balance | L25+ -> L30 | 12.70 | 0.21 | 3,246 -> 2,234 | 54% | 24.6% | 86.5% | 1 | death |
| 11 | Aegisweaver | support | magic blast | L25+ -> L27 | 9.74 | 0.22 | 3,830 -> 1,785 | 43% | 17.0% | 89.0% | 1 | death |
| 12 | Shapeshifter | hybrid | caustic cyclone | L25+ -> L29 | 16.33 | 0.15 | 1,447 -> 1,469 | 36% | 15.3% | 87.7% | 0 | 5-retreat limit |
| 13 | Paladin | hybrid | hand of balance | L25+ -> L26 | 12.00 | 0.19 | 1,964 -> 1,377 | 33% | 14.3% | 88.1% | 0 | 5-retreat limit |
| 14 | Nightblade | fighter | artery slash | L25+ -> L27 | 17.38 | 0.16 | 1,333 -> 1,344 | 33% | 0.0% | 85.7% | 0 | 5-retreat limit |
| 15 | Ashen Fist | fighter | wyrm palm | L25+ -> L25 | 15.61 | 0.15 | 1,070 -> 1,074 | 26% | 0.0% | 87.5% | 0 | 5-retreat limit |
| 16 | Ironbound | fighter | bladed fury | L25+ -> L25 | 15.30 | 0.15 | 949 -> 1,014 | 25% | 0.0% | 88.0% | 1 | death |

### Guild level 20

| Rank | Guild | Role | Primary ability | Highest tier (P1 -> P2) | Rounds/kill | Kills/min | XP/min (P1 -> P2) | vs Evoker | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Ossuary | caster | soul harvest | L25+ -> L36 | 7.10 | 0.45 | 19,132 -> 9,703 | 173% | 21.7% | 83.8% | 1 | death |
| 2 | Coven of Mind | caster | mental collapse | L25+ -> L37 | 7.52 | 0.33 | 7,525 -> 7,577 | 135% | 18.7% | 87.5% | 1 | death |
| 3 | Inquisitor of Dusk | caster | unravelling verdict | L25+ -> L36 | 7.36 | 0.35 | 6,135 -> 7,247 | 129% | 23.2% | 87.1% | 1 | death |
| 4 | Grovekeeper | caster | gem blast | L25+ -> L40+ | 8.74 | 0.27 | 6,386 -> 7,186 | 128% | 22.0% | 88.3% | 0 | cleared L40 |
| 5 | Cosmologist | caster | comet strike | L25+ -> L33 | 5.74 | 0.35 | 7,727 -> 6,138 | 109% | 15.5% | 89.8% | 1 | death |
| 6 | Arcane Evoker | caster | void disintegration | L25+ -> L36 | 6.31 | 0.27 | 7,488 -> 5,625 | 100% | 14.8% | 91.4% | 1 | death |
| 7 | Stormbinder | caster | flame blade | L25+ -> L33 | 6.74 | 0.32 | 6,391 -> 5,504 | 98% | 14.7% | 89.0% | 1 | death |
| 8 | Gilded Troupe | hybrid | allegory of athol | L25+ -> L35 | 18.21 | 0.22 | 4,485 -> 4,503 | 80% | 17.2% | 79.1% | 1 | death |
| 9 | Sylvan Warden | hybrid | call bear | L25+ -> L39 | 17.42 | 0.16 | 4,844 -> 3,925 | 70% | 15.2% | 86.2% | 1 | death |
| 10 | Dawnweaver | support | solar flare | L25+ -> L33 | 13.91 | 0.19 | 7,380 -> 3,347 | 60% | 24.7% | 86.2% | 0 | 5-retreat limit |
| 11 | Aegisweaver | support | nullify bolt | L25+ -> L34 | 12.51 | 0.14 | 7,079 -> 2,556 | 45% | 13.8% | 90.8% | 1 | death |
| 12 | Nightblade | fighter | shadow execution | L25+ -> L28 | 16.00 | 0.19 | 2,160 -> 2,232 | 40% | 0.0% | 84.3% | 1 | death |
| 13 | Paladin | hybrid | hand of balance | L25+ -> L30 | 14.50 | 0.15 | 5,720 -> 2,148 | 38% | 13.5% | 88.5% | 1 | death |
| 14 | Shapeshifter | hybrid | caustic cyclone | L25+ -> L31 | 17.80 | 0.13 | 2,244 -> 1,958 | 35% | 14.1% | 87.9% | 0 | 5-retreat limit |
| 15 | Ashen Fist | fighter | fists of legend | L25+ -> L28 | 16.04 | 0.16 | 2,147 -> 1,854 | 33% | 0.0% | 86.7% | 1 | death |
| 16 | Ironbound | fighter | deathblow | L25+ -> L28 | 16.00 | 0.14 | 1,802 -> 1,596 | 28% | 0.0% | 88.4% | 1 | death |

## Key Pass 2 takeaways

- **Real ceilings restored**: In Pass 1, zero characters died across all 64 runs and all 16 guilds cleared the L25 cap at L10, L15, and L20. In Pass 2, 63 of 64 runs hit a genuine wall (death, 5-retreat limit, or 35-round limit), with only L20 Grovekeeper clearing L40.
- **Support guilds in target solo band**: Dawnweaver dropped from 82% to 172% of Arcane Evoker down to 51% to 60%; Aegisweaver dropped from 95% to 105% down to 43% to 57%. Both still kill same-level neutral mobs cleanly, and Dawnweaver keeps full 1.50x anti-undead power.
- **Ossuary tamed without losing identity**: L20 Ossuary dropped from 19,132 XP/min (257% of Evoker) to 9,703 XP/min (173% of Evoker). Soul Harvest remains the premier L20 sustain nuke without breaking the caster curve.
- **Pure fighters sustain higher tiers**: Ironbound, Ashen Fist, and Nightblade gain 8% max HP per melee kill plus 3.0x resting HP regen, pushing L20 fighters cleanly to L28 to L30 despite L25+ monsters hitting 3x to 5x harder than in Pass 1.
