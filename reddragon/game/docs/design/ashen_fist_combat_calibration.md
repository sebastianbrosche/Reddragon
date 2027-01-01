# Ashen Fist combat and high level calibration

BBSB-360. Islands of Myth logs from Zlame and Sebbe are a reference for pacing and mechanics. HOLM uses its own skill names and lines. A HOLM combat round is 3 seconds. Damage tier display and Openings keep their existing rules.

## Ashen Fist

Chi starts at 2 and is capped at 5. Combat rounds and critical hits restore chi. The chi command shows chi, stance and buffs.

| Reference | HOLM | Unlock and effect |
| --- | --- | --- |
| General martial arts and stance | Existing stances, regain stance | Stance loss is temporary; recover it or regain it with EP |
| Wind up skills | ember pounce, furnace roar | ember pounce waits 1 round; furnace roar and last embers wait 2 rounds |
| Stun | bell palm | 7: two round stun, with stun resistance and existing anti chain immunity |
| Dragonfist kneecap | joint crack, dragonfist | joint crack at 8 breaks a knee or arm for 5 rounds |
| Leg sweep, flying kick | cinder sweep, flying kick, furnace roar | Knockdown or knockback; targets can resist |
| Bleed | cinder rake | 6: red bleed for 3 rounds, 25% of the hit per stack, up to 4 stacks |
| Tiger buff | tiger spirit, hungry tiger | 10 and 13: +12% or +18% damage, extra critical chance and extra hits |
| Enhanced tiger shred | tiger shred | 10: strongest sustained Ashen Fist attack, see below |
| Dragon strength and reflexes | soot dragon, furnace dragon, wyrm surge | 15, 17 and 19: dragon damage, double strikes, Strength and Dexterity |
| Scaled hide, resist pain | ashen hide, still heart, dragon scales | 8, 9 and 17: hides reduce damage by 10% or 20%; still heart adds 8%, or 15% below half health |
| Counter dodge, soul of the crane | crane return | 11: counterattack after a dodge |
| Poison claw | spitting viper | 16: poison for 3 rounds |
| Nerve strike | existing nerve strike | Disrupts the target's chi |
| Deliver and enhance criticals | critical chain | Every third critical hit releases a dragon finisher; last embers is the prepared finisher at 20 |
| Elemental fists | kiln fists, existing Crescent Moon branch | 18: kiln, frost, storm or neutral fists |
| Tale of Achman | chorus scholar | Self song giving +3 Intelligence and Wisdom |

The existing Ashen Fist tree already progresses from general martial arts through Wyrmfist Disciple and Stillwater Mystic to the Crane, Viper, Tiger and Toad Sages, then Crescent Moon Initiate elemental fists and Wyrm Sovereign. The new shared Ashen Fist skills fill the gaps without removing existing branch skills. Existing branch tiger claw and dragonfist moves also gain bleeding and limb effects.

### Tiger shred

Tiger shred costs 2 EP and no chi and has no wind up. Its power is 1.35 + 0.40 * min(skill, 150) / 100, so 1.75 at 100%. That is the highest sustained direct damage. Last embers can hit harder once, but needs a two round wind up, 3 chi and a helpless or wounded target.

At most once per combat round, normal melee can also trigger tiger shred: 10% + 50% * skill / 100, capped at 75%. Both use a short HOLM line. No damage was cut to discourage repetition. Instead, a monster remembers repeated shreds. After more than two, it may sidestep a further shred, rising to 35%. Other martial skills reduce that memory, and the adaptive levers can adjust it.

### Stun and helplessness

A successful stun discards any loaded skill wind up, spell chant or monster channel, for both players and monsters. The game shows one short line. A resisted stun leaves the loaded action alone.

Stunned, fallen or paralysed targets take 1.25 times damage. Melee critical chance against them increases by 40 percentage points, and such critical hits gain another 1.5 times damage.

## Support, gear and monsters

- chorus is available to Wayfarers and the Gilded Troupe and reaches party members up to 3 rooms away. Ox gives Strength and Constitution, mountain doubles maximum HP, bellows adds 45% maximum EP, lantern improves focus, and hearth and scholar are self songs. Ashen Fist can also sing scholar. Buffs show a fade line for each stat. Mountain also shows that the character returns to normal size.
- Dawnweaver, Wayfarer, Aegisweaver and Grovekeeper get mending warmth and kindle vigor. Ashen Fist and several support guilds get stillwater trance.
- drink potion lists several matching potions. drink a potion chooses the first, and drink 2.potion chooses a listed potion.
- Caster gear has coloured procs, and wielded staves use their own melee verbs. Cloaks alternate between draining life and releasing a spider swarm.
- kindled focus unlocks at guild level 5 for caster guilds. Each offensive cast rolls once. Chance is 50% * skill / 100, capped at 75%. A trigger multiplies that spell's damage by 1.25 + 0.15 * min(skill, 150) / 100. It uses the normal trainer and practice system.
- A focus trigger charges an equipped charging ring. At 2 charges, the next spell releases the charge and gains 25% damage.
- God procs can grant healing, an instant next cast, or a damaging strike at a cost. Some gear procs have drawbacks. Leg gear can make a monster take 15% more physical damage.
- Warlocks evade 20% of attacks on a broom unless helpless, and their freezing shriek can be resisted with stun resistance. Martial guilds block with fingers or deflect with a forearm.
- Apprentices and acolytes from level 6 ignore some pain once per life when a hit leaves them at or below 60% HP. For 9 seconds they take 25% less direct damage.
- Offensive spells report spell effectiveness. The display excludes the uniform high level calibration factor.

## Reference fights

### Apprentices

Zlame (level 685) and Sebbe (level 198) killed apprentices in 3 to 4 rounds for 142,000 to 176,000 XP; a soldier gave about 103,000.

Earlier estimates treated the bracket numbers as damage, giving roughly 479 HP for an apprentice and 120 to 160 combined damage per round. Later data shows that the brackets are tiers mapped to a percentage of the target's maximum HP. Tier 18 to 19 is about 1% against an apprentice, normal criticals about 4 to 6%, and criticals on stunned targets 20 to 48%. The same displayed tiers therefore mean different damage on different monsters. HOLM keeps level 50 standard HP at 480 as the apprentice anchor.

At HOLM's 3 second rounds, 3 to 4 rounds is 9 to 12 seconds. Dividing 150,000 XP gives about 37,500 to 50,000 XP per round, or 12,500 to 16,667 XP per second.

### Warlock log

The raw warlock log has 8 new round markers, giving 9 sections. The warlock is still alive in very bad shape at the end. The later fight also reports the warlock alive after more than 5 rounds despite repeated stuns and bleeding, while apprentices die in 3 to 4 rounds.

The warlock gives 652,892 XP at best, or 4.35 times a nominal 150,000 XP apprentice. Spread over more than 9 rounds, that is less than about 72,500 XP per round.

Most ordinary Zlame hits on the warlock are tier 18 to 19 and show 0%, sometimes 1%. Against an apprentice the same tier is about 1%. Warlock criticals at tier 38 to 43 show 4%. Rounded whole percentages cannot give an exact HP ratio, but they are consistent with a much larger health pool. The warlock also hit back hard: most attacks on Zlame dealt 2%, with criticals of 19% and 22%. It evaded with a broom and resisted some stuns.

## HOLM level and monster tables

Levels 1 to 40 keep their previous HP. From 41 to 50 the calibration blends in. At level 50, standard HP is 480, then increases by 12 per level. Existing graded monsters migrate while preserving their health percentage. Player damage scales with the same HP ratio.

| Level | Previous standard HP | New standard HP | Standard damage | Standard XP | Warlock HP | Warlock XP |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | 49 | 49 | 3 to 7 | 540 | unchanged | unchanged |
| 10 | 81 | 81 | 6 to 12 | 808 | unchanged | unchanged |
| 20 | 123 | 123 | 20 to 34 | 7,128 | unchanged | unchanged |
| 30 | 164 | 164 | 38 to 64 | 25,863 | unchanged | unchanged |
| 40 | 206 | 206 | 61 to 102 | 64,703 | unchanged | unchanged |
| 45 | 227 | 354 | 74 to 124 | 94,210 | 1,069 | 252,135 |
| 50 | 248 | 480 | 89 to 148 | 131,851 | 2,420 | 573,896 |
| 60 | 290 | 600 | 121 to 202 | 245,236 | 3,025 | 1,067,417 |
| 75 | 352 | 780 | 217 to 294 | 550,642 | 3,933 | 2,396,732 |
| 100 | 457 | 1,080 | 278 to 376 | 1,641,137 | 5,446 | 7,143,235 |
| 150 | 665 | 1,680 | 399 to 540 | 12,633,853 | 8,471 | 54,990,277 |
| 200 | 874 | 2,280 | 521 to 704 | 61,046,906 | 11,496 | 265,713,577 |

## XP and difficulty

Use the standard monster in the same level band as 1. With x as relative XP worth:

    HP ratio = x ** 1.10
    relative XP = toughness ** (1 / 1.10)

The two fitted anchors are:

| Reference monster | Reference XP | XP ratio | HP ratio | HOLM level 50 HP | HOLM level 50 XP |
| --- | --- | --- | --- | --- | --- |
| Apprentice | 150,000 (range 142,000 to 176,000) | 1.00 | 1.00 | 480 | 131,851 |
| Warlock | 652,892 | 4.35 | 5.04 | 2,420 | 573,896 |

High level warlocks named warlock, or monsters with the warlock kit, receive these values, blending in from level 41 to 50. Their broom evasion and extra attacks are included in the calibrated reward. Elite and dragon tiers above level 40 also gain HP according to their XP multiplier, while retaining at least their previous HP.

| Level 50 tier | HP | XP ratio | XP |
| --- | --- | --- | --- |
| pack | 312 | 0.60 | 79,111 |
| standard | 480 | 1.00 | 131,851 |
| elite | 1,315 | 2.50 | 329,628 |
| dragon | 2,206 | 4.00 | 527,404 |
| warlock | 2,420 | 4.35 | 573,896 |

For other monsters, compare HP H, average damage D and evasion e with the standard monster of that level:

    h = H / standard HP
    t = h / (1 - e)
    threat = sqrt((D / standard D) * t)
    difficulty = 0.70 * t + 0.30 * threat
    reward = difficulty ** (1 / 1.10)

The final reward is at least the monster's existing reward, so no existing reward falls. Levels 1 to 5 are excluded and retain the early XP rules. The canonical level based XP curve stays unchanged because HOLM level 50 XP is already close to the reference apprentice reward. Guild tree costs remain about 1 billion XP for the first tree and 10 billion for the second; this change does not alter those costs.

## Avoidance

### Counting Zlame's attacks

The raw log is the only file with a complete sequence of incoming attacks and defences. The notes and the later short note describe dodge, finger block and forearm deflect behaviour but do not give additional countable events. The cow log is Sebbe fighting a cow, so it is excluded.

Counters include damage lines from the warlock against Zlame, one additional tear line without a damage prefix, and three magic attacks sent at Zlame. Repeated flavour lines such as excellent display of weapon skill are not counted as separate attacks. Crane counter lines follow an already counted dodge and are not counted again. Dodges and blocks by the warlock against Zlame or Sebbe are excluded.

| Round | Landed | Zlame dodged | Monster misses | Total |
| --- | --- | --- | --- | --- |
| 1 (partial) | 0 | 0 | 0 | 0 |
| 2 | 1 | 5 | 0 | 6 |
| 3 | 9 | 0 | 0 | 9 |
| 4 | 6 | 0 | 2 | 8 |
| 5 | 8 | 0 | 0 | 8 |
| 6 | 6 | 0 | 1 | 7 |
| 7 | 1 | 6 | 2 | 9 |
| 8 (stunned) | 0 | 0 | 0 | 0 |
| 9 (stunned) | 0 | 0 | 0 | 0 |
| Total | 31 | 11 | 5 | 47 |

There are 31 landed attacks (28 physical and 3 magic), 11 dodges and 5 misses, 47 in total. No explicit finger block or forearm deflect by Zlame appears in this raw sequence.

- Active dodging: 11 / 47 = 23.4%.
- All unsuccessful attacks: 16 / 47 = 34.0%.

In rounds 3, 4 and 6 the warlock took advantage of Zlame's helplessness. Zlame dodged none of those 24 attacks; 3 were misses. In the other active rounds, 2, 5 and 7, he dodged 11 of 23 attacks (47.8%), and 2 more missed. The 47.8% figure is the central estimate for his active avoidance when able to defend. The sample is small.

### Stun uptime and skills

The first section is partial. Of the remaining rounds 2 to 9, the warlock spent rounds 8 and 9 stunned and unable to move, 2 / 8 = 25%. The later note describes near permanent stun, but does not provide a countable sequence.

Counting each active round equally, estimated effective avoidance is:

    0.25 + 0.75 * 0.478 = 0.609, or 60.9%

Including ordinary misses in those defensive rounds gives 13 / 23 = 56.5%, and 67.4% after adding stun. Using all observed attacks gives a lower bound: 0.25 + 0.75 * 0.340 = 50.5%.

Zlame's defensive skills at level 685 include dodge 125%, counter dodge 138%, defensive prowess 133%, martial parry 125%, tumbling 125%, acrobat stance 125%, defensive maneuvers 125%, cranes gait 125% and dragon reflexes 125%. Resist pain, scaled hide and toad armor reduce damage rather than removing an attack, so they are not counted as avoidance. HOLM maps dodge onto dodge or crane return, and parry onto parry, martial parry or inner calm. Martial arts, unarmed strike and hide training can add up to 3 percentage points.

### HOLM curve

    d = 0.36 * dodge / (100 + 0.35 * dodge)
    p = 0.24 * parry / (100 + 0.35 * parry)
    combined = 1 - (1 - d) * (1 - p)

Skills above 200% use 200%. A trained martial skill adds up to 3 percentage points to dodge. The new curve applies to martial guilds, blending in from level 41 to 50. It never lowers an existing chance. The chance added by this curve is designed around a 65% cap; pre existing higher avoidance remains. Ordinary monster misses and stun are separate.

| Dodge skill | Parry skill | Dodge chance | Combined with parry | With full martial bonus |
| --- | --- | --- | --- | --- |
| 0% | 0% | 0.0% | 0.0% | 0.0% |
| 25% | 25% | 8.3% | 13.3% | 16.6% |
| 50% | 50% | 15.3% | 24.0% | 28.2% |
| 75% | 75% | 21.4% | 32.6% | 38.1% |
| 100% | 100% | 26.7% | 39.7% | 46.7% |
| 125% | 125% | 31.3% | 45.6% | 54.3% |
| 150% | 150% | 35.4% | 50.7% | 60.9% |
| 200% | 200% | 42.4% | 58.6% | 65.0% |
| 125% | 0% | 31.3% | 31.3% | 34.3% |
| 0% | 125% | 0.0% | 20.9% | 23.2% |

## Party XP

The killer keeps the kill XP, and each other eligible member gets 50% of the shared base XP. The existing party bonus adds 10% per extra member, up to 30%.

For a member of level L and the highest party level T:

    gap = 1 - L / T
    weight = 1 + 2 * gap * (1 - gap)

| Member level with a level 50 leader | Catch up weight |
| --- | --- |
| 50 | 1.00 |
| 45 | 1.18 |
| 40 | 1.32 |
| 25 | 1.50 |
| 10 | 1.32 |

The bonus peaks at a moderate gap. Because monsters at higher levels give more XP, the level gap still matters, while lower level members catch up faster than before. Weaker kill multipliers apply to the recipient and, for a carried lower level member, partly reflect the strongest member's level.

Repeated carried kills of the same kind of monster build an adaptive memory that halves every 30 minutes. Changing monsters fades other memories sooner. After some repeated carrying, the pressure reduces the catch up bonus and then the carried share smoothly. There is no hard cap on the number of kills. Recipients at levels 1 to 5 keep their existing weighting.

## Adaptation

The new combat, support, gear, focus and party systems expose signals and levers for the Adaptive Director when world.adaptive_world is installed.
