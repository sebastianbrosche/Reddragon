# HOLM Arena Benchmark: Human Pass 1

30 December 2026. All 16 main guilds were tested as Human characters at guild levels 5, 10, 15 and 20, for 64 runs. This is the baseline before rebalancing and before Race Pass 2.

## Setup

- Each character had 100% mastery in every base-guild ability unlocked at that guild level, baseline Human stats (10 in every stat), one average weapon for its level, and no armor.
- Monsters were identical neutral constructs. Each run began three tiers below the character's level: L2, L7, L12 and L17 respectively. The corridor ended at L25.
- Characters fought two monsters per tier, except for one monster per tier more than two levels below the character. Each round lasted 3 seconds.
- Characters retreated to the adjacent safe room below 35% HP or, if they used spells, below 20% SP. They returned after recovering to at least 95% HP and SP. A run ended on death, after 35 rounds against one monster, or after too many retreats.
- The fast runner uses HOLM's actual attack, spell, chanting and regeneration functions in the arena rooms. It reuses disposable characters and monsters and skips quest, corpse and achievement side effects on kills.
- XP is the standardized monster XP, without party, event or first-kill bonuses.
- The full pass took **72.1 seconds** with four parallel processes. Reproduce from the game directory with `../venv/bin/python -m world.benchmark_arena --race Human --out /tmp/arena_human.json`. Change the race argument for the next race.

Kills/min and XP/min cover the entire run, including failed encounters and all rest time. Rounds/kill averages successful kills. **SP downtime** is the share of total time spent resting while SP was still below 95%; HP and SP recover at the same time, so this overlaps with HP recovery. **All rest** includes every resting second. Tables are sorted by XP/min.

L25+ means the character cleared the last available tier. That is a lower bound, not a measured ceiling.

## Full Human results

### Guild level 5

| Rank | Guild | Role | Primary ability | Highest tier | Rounds/kill | Kills/min | XP/min | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Sylvan Warden | hybrid | willow roots | L23 | 14.42 | 0.11 | 368 | 8.2% | 91.3% | 0 | 35-round limit |
| 2 | Cosmologist | caster | crimson tide | L23 | 13.23 | 0.10 | 318 | 6.5% | 93.1% | 0 | 35-round limit |
| 3 | Grovekeeper | caster | hurl boulder | L21 | 12.82 | 0.12 | 304 | 9.0% | 91.7% | 0 | 35-round limit |
| 4 | Stormbinder | caster | magma boulder | L23 | 14.05 | 0.09 | 300 | 6.3% | 93.5% | 0 | 35-round limit |
| 5 | Coven of Mind | caster | mind lance | L22 | 13.55 | 0.10 | 298 | 6.0% | 93.0% | 0 | 35-round limit |
| 6 | Paladin | hybrid | dawn judgment | L23 | 14.30 | 0.09 | 296 | 6.7% | 93.1% | 0 | 35-round limit |
| 7 | Ossuary | caster | harm body | L23 | 14.57 | 0.08 | 290 | 5.7% | 93.5% | 0 | 35-round limit |
| 8 | Inquisitor of Dusk | caster | arrow of light | L23 | 13.60 | 0.09 | 290 | 7.2% | 93.5% | 0 | 35-round limit |
| 9 | Arcane Evoker | caster | prismatic bolt | L22 | 13.44 | 0.10 | 287 | 5.5% | 92.8% | 0 | 35-round limit |
| 10 | Aegisweaver | support | disrupt arcana | L22 | 12.59 | 0.10 | 286 | 5.5% | 93.2% | 0 | 35-round limit |
| 11 | Dawnweaver | support | arrow of light | L21 | 14.03 | 0.11 | 264 | 8.4% | 92.1% | 0 | 35-round limit |
| 12 | Gilded Troupe | hybrid | vaulting strike | L13 | 15.33 | 0.14 | 123 | 0.0% | 88.0% | 0 | 35-round limit |
| 13 | Nightblade | fighter | backstab | L14 | 15.68 | 0.13 | 116 | 0.0% | 89.2% | 0 | 35-round limit |
| 14 | Shapeshifter | hybrid | rending bite | L14 | 17.19 | 0.12 | 114 | 0.0% | 89.3% | 0 | 35-round limit |
| 15 | Ashen Fist | fighter | tiger claw | L14 | 14.68 | 0.09 | 79 | 0.0% | 93.1% | 0 | 35-round limit |
| 16 | Ironbound | fighter | cleave | L14 | 15.20 | 0.08 | 76 | 0.0% | 93.2% | 0 | 35-round limit |

### Guild level 10

| Rank | Guild | Role | Primary ability | Highest tier | Rounds/kill | Kills/min | XP/min | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Gilded Troupe | hybrid | allegory of athol | L25+ | 10.65 | 0.34 | 1,735 | 16.8% | 81.9% | 0 | arena cap |
| 2 | Sylvan Warden | hybrid | storm infusion | L25+ | 11.08 | 0.32 | 1,635 | 16.2% | 82.3% | 0 | arena cap |
| 3 | Dawnweaver | support | arrow of light | L25+ | 11.57 | 0.28 | 1,415 | 15.3% | 84.0% | 0 | arena cap |
| 4 | Paladin | hybrid | arrow of light | L25+ | 11.62 | 0.26 | 1,312 | 14.5% | 85.1% | 0 | arena cap |
| 5 | Coven of Mind | caster | mind lance | L25+ | 12.11 | 0.22 | 1,123 | 8.4% | 86.7% | 0 | arena cap |
| 6 | Grovekeeper | caster | hurl boulder | L25+ | 11.14 | 0.21 | 1,091 | 12.0% | 88.1% | 0 | arena cap |
| 7 | Cosmologist | caster | zenith flare | L25+ | 9.24 | 0.19 | 979 | 7.6% | 91.1% | 0 | arena cap |
| 8 | Inquisitor of Dusk | caster | hand of balance | L25+ | 9.35 | 0.18 | 898 | 9.7% | 91.8% | 0 | arena cap |
| 9 | Aegisweaver | support | spellbreaker | L25+ | 9.73 | 0.17 | 863 | 6.1% | 91.8% | 0 | arena cap |
| 10 | Ossuary | caster | mind rend | L25+ | 10.00 | 0.16 | 828 | 6.2% | 91.9% | 0 | arena cap |
| 11 | Arcane Evoker | caster | force lance | L25+ | 10.11 | 0.16 | 821 | 6.5% | 91.9% | 0 | arena cap |
| 12 | Shapeshifter | hybrid | caustic gale | L25+ | 14.38 | 0.16 | 808 | 11.9% | 88.6% | 0 | arena cap |
| 13 | Stormbinder | caster | magma boulder | L25+ | 10.49 | 0.15 | 785 | 6.2% | 91.9% | 0 | arena cap |
| 14 | Nightblade | fighter | throat strike | L24 | 17.51 | 0.11 | 521 | 0.0% | 89.4% | 0 | 35-round limit |
| 15 | Ashen Fist | fighter | wyrm palm | L23 | 16.42 | 0.10 | 405 | 0.0% | 91.3% | 0 | 35-round limit |
| 16 | Ironbound | fighter | blade dance | L23 | 16.48 | 0.09 | 380 | 0.0% | 91.8% | 0 | 35-round limit |

### Guild level 15

| Rank | Guild | Role | Primary ability | Highest tier | Rounds/kill | Kills/min | XP/min | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Cosmologist | caster | solar lance | L25+ | 4.37 | 0.77 | 5,137 | 21.4% | 83.2% | 0 | arena cap |
| 2 | Coven of Mind | caster | mind shatter | L25+ | 4.41 | 0.77 | 5,130 | 21.4% | 83.1% | 0 | arena cap |
| 3 | Inquisitor of Dusk | caster | censure | L25+ | 4.56 | 0.68 | 4,515 | 27.2% | 84.6% | 0 | arena cap |
| 4 | Stormbinder | caster | flame blade | L25+ | 4.63 | 0.64 | 4,280 | 15.8% | 85.1% | 0 | arena cap |
| 5 | Arcane Evoker | caster | concussive force | L25+ | 4.41 | 0.59 | 3,956 | 16.5% | 86.9% | 0 | arena cap |
| 6 | Aegisweaver | support | magic blast | L25+ | 4.59 | 0.57 | 3,830 | 14.2% | 86.8% | 0 | arena cap |
| 7 | Grovekeeper | caster | hurl boulder | L25+ | 5.07 | 0.57 | 3,811 | 22.9% | 85.5% | 0 | arena cap |
| 8 | Ossuary | caster | mind blast | L25+ | 4.44 | 0.53 | 3,532 | 16.3% | 88.2% | 0 | arena cap |
| 9 | Dawnweaver | support | hand of balance | L25+ | 5.00 | 0.49 | 3,246 | 19.5% | 87.8% | 0 | arena cap |
| 10 | Gilded Troupe | hybrid | allegory of athol | L25+ | 10.00 | 0.46 | 3,079 | 18.5% | 76.9% | 0 | arena cap |
| 11 | Sylvan Warden | hybrid | call wolf | L25+ | 9.04 | 0.40 | 2,681 | 14.9% | 81.8% | 0 | arena cap |
| 12 | Paladin | hybrid | hand of balance | L25+ | 10.22 | 0.29 | 1,964 | 13.2% | 85.0% | 0 | arena cap |
| 13 | Shapeshifter | hybrid | caustic cyclone | L25+ | 13.19 | 0.22 | 1,447 | 12.7% | 85.7% | 0 | arena cap |
| 14 | Nightblade | fighter | artery slash | L25+ | 15.22 | 0.20 | 1,333 | 0.0% | 84.8% | 0 | arena cap |
| 15 | Ashen Fist | fighter | wyrm palm | L25+ | 15.15 | 0.16 | 1,070 | 0.0% | 87.9% | 0 | arena cap |
| 16 | Ironbound | fighter | bladed fury | L25+ | 15.30 | 0.14 | 949 | 0.0% | 89.1% | 0 | arena cap |

### Guild level 20

| Rank | Guild | Role | Primary ability | Highest tier | Rounds/kill | Kills/min | XP/min | SP downtime | All rest | Deaths | Stop |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Ossuary | caster | soul harvest | L25+ | 4.53 | 2.12 | 19,132 | 52.0% | 52.0% | 0 | arena cap |
| 2 | Cosmologist | caster | comet strike | L25+ | 4.24 | 0.86 | 7,727 | 21.0% | 81.9% | 0 | arena cap |
| 3 | Coven of Mind | caster | mental collapse | L25+ | 3.88 | 0.83 | 7,525 | 20.4% | 83.8% | 0 | arena cap |
| 4 | Arcane Evoker | caster | void disintegration | L25+ | 4.00 | 0.83 | 7,488 | 20.3% | 83.4% | 0 | arena cap |
| 5 | Dawnweaver | support | solar flare | L25+ | 4.35 | 0.82 | 7,380 | 28.1% | 82.2% | 0 | arena cap |
| 6 | Aegisweaver | support | nullify bolt | L25+ | 4.41 | 0.78 | 7,079 | 19.2% | 82.7% | 0 | arena cap |
| 7 | Stormbinder | caster | flame blade | L25+ | 4.71 | 0.71 | 6,391 | 17.4% | 83.3% | 0 | arena cap |
| 8 | Grovekeeper | caster | gem blast | L25+ | 4.24 | 0.71 | 6,386 | 24.3% | 85.0% | 0 | arena cap |
| 9 | Inquisitor of Dusk | caster | unravelling verdict | L25+ | 4.41 | 0.68 | 6,135 | 23.3% | 85.0% | 0 | arena cap |
| 10 | Paladin | hybrid | hand of balance | L25+ | 10.47 | 0.63 | 5,720 | 21.8% | 66.8% | 0 | arena cap |
| 11 | Sylvan Warden | hybrid | call bear | L25+ | 8.82 | 0.54 | 4,844 | 18.4% | 76.3% | 0 | arena cap |
| 12 | Gilded Troupe | hybrid | allegory of athol | L25+ | 10.82 | 0.50 | 4,485 | 17.1% | 73.1% | 0 | arena cap |
| 13 | Shapeshifter | hybrid | caustic cyclone | L25+ | 13.76 | 0.25 | 2,244 | 13.4% | 82.9% | 0 | arena cap |
| 14 | Nightblade | fighter | shadow execution | L25+ | 13.94 | 0.24 | 2,160 | 0.0% | 83.3% | 0 | arena cap |
| 15 | Ashen Fist | fighter | fists of legend | L25+ | 13.94 | 0.24 | 2,147 | 0.0% | 83.4% | 0 | arena cap |
| 16 | Ironbound | fighter | deathblow | L25+ | 13.88 | 0.20 | 1,802 | 0.0% | 86.1% | 0 | arena cap |

## Summary by checkpoint

| Guild level | Fighter rounds/kill | Caster rounds/kill | Fighter XP/min | Caster XP/min | Hybrid XP/min | Support XP/min | Deaths | Cleared L25 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 15.19 | 13.61 | 90 | 298 | 225 | 275 | 0 | 0 of 16 |
| 10 | 16.80 | 10.35 | 435 | 932 | 1,373 | 1,139 | 0 | 13 of 16 |
| 15 | 15.22 | 4.56 | 1,117 | 4,337 | 2,293 | 3,538 | 0 | 16 of 16 |
| 20 | 13.92 | 4.29 | 2,036 | 8,683 | 4,323 | 7,229 | 0 | 16 of 16 |

Casters kill faster in combat, and the gap widens by level 20. The L20 caster average XP/min is pulled upward by Ossuary. Most of each run is spent recovering. No character died in any of the 64 runs.

## Same-level fights

Each cell gives rounds per kill and XP/min for the two monsters fought at the character's own level. With only two kills, a single rest can change this number sharply, so the rankings above use the whole run.

| Guild | L5 | L10 | L15 | L20 |
| --- | ---: | ---: | ---: | ---: |
| Ironbound | 7.0 rounds, 1,543 XP/min | 7.0 rounds, 197 XP/min | 10.0 rounds, 676 XP/min | 12.0 rounds, 1,721 XP/min |
| Ashen Fist | 6.5 rounds, 148 XP/min | 7.0 rounds, 188 XP/min | 9.5 rounds, 619 XP/min | 12.0 rounds, 1,639 XP/min |
| Nightblade | 7.5 rounds, 146 XP/min | 7.0 rounds, 188 XP/min | 10.0 rounds, 676 XP/min | 12.0 rounds, 1,639 XP/min |
| Shapeshifter | 7.0 rounds, 147 XP/min | 6.0 rounds, 236 XP/min | 9.0 rounds, 1,357 XP/min | 13.0 rounds, 1,888 XP/min |
| Sylvan Warden | 4.0 rounds, 289 XP/min | 5.0 rounds, 3,232 XP/min | 6.0 rounds, 9,573 XP/min | 9.0 rounds, 3,735 XP/min |
| Paladin | 4.0 rounds, 162 XP/min | 4.0 rounds, 4,040 XP/min | 7.0 rounds, 700 XP/min | 9.0 rounds, 3,735 XP/min |
| Gilded Troupe | 6.5 rounds, 1,662 XP/min | 5.0 rounds, 3,232 XP/min | 7.0 rounds, 1,180 XP/min | 9.0 rounds, 2,814 XP/min |
| Stormbinder | 4.0 rounds, 236 XP/min | 5.0 rounds, 192 XP/min | 3.0 rounds, 2,051 XP/min | 4.0 rounds, 35,640 XP/min |
| Grovekeeper | 4.0 rounds, 372 XP/min | 4.0 rounds, 4,040 XP/min | 3.0 rounds, 2,410 XP/min | 4.0 rounds, 4,916 XP/min |
| Arcane Evoker | 4.0 rounds, 153 XP/min | 4.0 rounds, 185 XP/min | 3.0 rounds, 2,051 XP/min | 3.5 rounds, 40,731 XP/min |
| Cosmologist | 4.0 rounds, 655 XP/min | 4.0 rounds, 205 XP/min | 3.0 rounds, 19,147 XP/min | 4.0 rounds, 35,640 XP/min |
| Ossuary | 4.0 rounds, 2,700 XP/min | 4.0 rounds, 194 XP/min | 3.0 rounds, 19,147 XP/min | 4.0 rounds, 35,640 XP/min |
| Inquisitor of Dusk | 4.0 rounds, 372 XP/min | 4.0 rounds, 4,040 XP/min | 3.0 rounds, 3,706 XP/min | 4.0 rounds, 3,819 XP/min |
| Coven of Mind | 4.0 rounds, 2,700 XP/min | 5.0 rounds, 473 XP/min | 3.0 rounds, 19,147 XP/min | 3.5 rounds, 40,731 XP/min |
| Dawnweaver | 4.0 rounds, 435 XP/min | 4.0 rounds, 4,040 XP/min | 3.0 rounds, 2,410 XP/min | 3.5 rounds, 5,002 XP/min |
| Aegisweaver | 4.0 rounds, 2,700 XP/min | 6.0 rounds, 210 XP/min | 3.0 rounds, 1,286 XP/min | 4.0 rounds, 35,640 XP/min |

## Dawnweaver and Aegisweaver solo ceiling

| Level | Guild | Highest tier | Rounds/kill | Kills/min | XP/min | Rank by XP/min | XP/min vs Arcane Evoker |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | Dawnweaver | L21 | 14.03 | 0.11 | 264 | 11 | 92% |
| 5 | Aegisweaver | L22 | 12.59 | 0.10 | 286 | 10 | 100% |
| 10 | Dawnweaver | L25+ | 11.57 | 0.28 | 1,415 | 3 | 172% |
| 10 | Aegisweaver | L25+ | 9.73 | 0.17 | 863 | 9 | 105% |
| 15 | Dawnweaver | L25+ | 5.00 | 0.49 | 3,246 | 9 | 82% |
| 15 | Aegisweaver | L25+ | 4.59 | 0.57 | 3,830 | 6 | 97% |
| 20 | Dawnweaver | L25+ | 4.35 | 0.82 | 7,380 | 5 | 99% |
| 20 | Aegisweaver | L25+ | 4.41 | 0.78 | 7,079 | 6 | 95% |

**Dawnweaver (healer).** At L5 it stopped after L21 because the next construct survived 35 rounds. From L10 onward it cleared every available tier through L25, so its true ceiling at L10, L15 and L20 is unknown. Its best attacks were Arrow of Light at L5 and L10, Hand of Balance at L15 and Solar Flare at L20. At L20 it killed in 4.35 rounds on average and earned 7,380 XP/min.

**Aegisweaver (abjurer).** At L5 it stopped after L22 for the same 35-round limit. At L10, L15 and L20 it also cleared L25. Its attacks were Disrupt Arcana, Spellbreaker, Magic Blast and Nullify Bolt. At L20 Nullify Bolt killed in 4.41 rounds on average, for 7,079 XP/min.

Both base support guilds currently solo about as well as dedicated damage casters. That contradicts the intended design, in which healers and abjurers struggle alone until they choose an offensive branch. All offensive guild spells receive the same caster burst bonus, and these support spells have base damage close to the Arcane Evoker's spells.

### Offensive branches to unlock

Keep base Dawnweaver and Aegisweaver useful enough to escape or finish weak monsters, but reduce their general damage. Give each tree one early offensive choice, then a stronger specialization. The branch names below come from world/guild_trees_200.py; these branches were not separately simulated.

- **Dawnweaver, Martyr then Exorcist.** Martyr is one of the first branches after the base guild and already has Share Suffering. Add a modest reflected holy strike there. Exorcist should be the main offensive caster branch: White Flame, Wrath of the Righteous, Turn Undead, Banish Demon and Hand of God. Make it available earlier, or add White Flame to base Dawnweaver at guild level 15 as a weaker preview, because Exorcist currently requires maxing Martyr plus either Confessor or Healer.
- **Dawnweaver, Confessor and Healer then Templar.** Use Templar as the melee solo route, with Consecrate Weapon and Doublehit between Lay Hands heals. Templar currently requires both Confessor and Healer, so a single-prerequisite entry would make it a more practical second option. Keep Healer and Avatar primarily focused on party healing.
- **Aegisweaver, Protector of the Earth.** This branch offers Acid Spray at branch level 5. Add reflected damage when its shields absorb a hit, so surviving attacks contributes to a kill.
- **Aegisweaver, Masters of Energy then Master Abjurer.** Masters of Energy has Magical Drain. Master Abjurer has Chameleon Energy Blast. Use this branch for ranged solo damage and SP recovery.
- **Aegisweaver, Harbinger of Anguish then Master of Disruption.** Turn Poisoned Heart, Boiling Blood, Veins of Ice and the disruption spells into damage over time that also weakens the target. These are later branches and currently require several earlier guilds.
- Several of those sub-guild spells, including White Flame, Wrath of the Righteous, Acid Spray and Chameleon Energy Blast, are recorded in the 200-level tree but were not found under the same names in the current castable spell list. Verify and implement those casts before relying on the branches.

Suggested targets: base support guilds earn about 40% to 50% of a dedicated caster's XP/min solo, while remaining able to kill same-level monsters slowly. Offensive sub-guilds should recover to about 70% to 80% of a dedicated caster's solo XP/min, without losing the party role that defines them.

## Rebalance and recalculate before Race Pass 2

No live gameplay balance values were changed in this pass. Apply and retest the following on Human before running Troll or Elf.

1. **Separate base support offense from dedicated caster offense.** Reduce base Dawnweaver and Aegisweaver damage against neutral monsters to roughly 50% to 60% of current damage, while preserving Dawnweaver's bonus against undead. Then add the offensive sub-guild routes above. Keep dedicated caster burst damage high.
2. **Make monster damage scale above level 10.** HOLM caps a monster hit at 12 from L10 through L39, 13 below L45 and 14 below L60. As a result, level 5 casters reached roughly L21 to L23, and every L15 and L20 character cleared L25 without a death. Let higher-level monsters deal increasing damage. A test target is for a same-level neutral monster to remain manageable, monsters 5 levels higher to be dangerous, and monsters 10 or more levels higher to require a party.
3. **Reduce passive HP recovery time.** Resting accounted for roughly 80% to 94% of most runs. HP recovers about 4% of maximum per 25-second tick, reduced to 90% by the test characters' Peckish hunger state. Resting and meditating multiply SP recovery, but HP recovery has no equivalent rest bonus. Give resting characters about 2.5 to 3 times faster HP recovery. Keep SP as the main limiter for dedicated casters.
4. **Preserve the caster advantage while giving fighters endurance.** Against same-level monsters at L20, dedicated casters and supports generally killed in 3 to 5 rounds, while Ironbound, Ashen Fist and Nightblade took about 12. Fighters should remain slower at killing, but they need a reason to keep fighting without stopping. Add fighter endurance such as small HP recovery after melee kills or usable defensive strikes. Do not reduce dedicated caster damage to close this gap.
5. **Check hybrid and drain outliers.** Ossuary at L20 used the draining spell Soul Harvest and earned 19,132 XP/min, far ahead of every other guild, with much less resting than other guilds. Keep life drain as Ossuary's identity, but compare it after the HP recovery change and reduce excessive healing only if it still dominates. Check Sylvan Warden's Call Wolf and Call Bear, and improve Shapeshifter, which at L20 was close to the slowest fighters.
6. **Extend the benchmark before comparing races.** Raise the corridor from L25 to at least L40 so L15 and L20 characters reach a real ceiling. Run a second bot policy that returns to combat at about 70% to 80% HP and SP, because waiting for 95% increases downtime. Add packs of monsters to measure area spells, and test support characters both with and without their active wards. The current bots do not cast self-wards, sing Bard songs or use party buffs.

The benchmark previously tried to call a nonexistent race initialization function and silently ignored the error. It now applies the actual baseline stats and HP and SP bonuses for the selected race. Rerun the same Human seed after rebalancing, save the new results, and only then run the next race.
