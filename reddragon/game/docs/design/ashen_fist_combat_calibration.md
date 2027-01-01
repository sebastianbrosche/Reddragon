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
- Each caster guild learns **rune sight** from guild level 2. Each cast rolls to reveal spell effectiveness to two decimals. The chance is 2% at 0% training, about 11% at 15%, about 42% at 50% and 95% at 100%. Training the existing **determine effectiveness** skill also helps; the higher skill counts. The value includes gear procs and excludes the uniform high level calibration factor. It changes no damage.
- Each equipped gear item rolls separately during the proc window, so several procs can fire on one cast. Focus crystals and staffs add magic boosts. Magical cloaks can drain life when their wearer is hit, and magical masks, cloaks and armour rarely grant immunity to one hit.

## Reference fights

The later records give the full XP of each kill. Earlier apprentice figures of 142,000 to 176,000 XP were Sebbe's share of the split. The warlock figure of 652,892 was Zlame's best party kill in the finger output. The tables below use only the full kill records.

## HOLM level and monster tables

Levels 1 to 40 keep their previous HP. From 41 to 50 the calibration blends in. At level 50, nominal standard HP is 480, then increases by 12 per level. Existing graded monsters migrate while preserving their health percentage. Player damage scales with the same HP ratio. Values below are nominal, before each spawn's variation.

| Level | Original standard HP | Standard HP | Standard damage | Standard XP | Warlock HP | Warlock XP |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | 49 | 49 | 3 to 7 | 540 | unchanged | unchanged |
| 10 | 81 | 81 | 6 to 12 | 808 | unchanged | unchanged |
| 20 | 123 | 123 | 20 to 34 | 7,128 | unchanged | unchanged |
| 30 | 164 | 164 | 38 to 64 | 25,863 | unchanged | unchanged |
| 40 | 206 | 206 | 61 to 102 | 64,703 | unchanged | unchanged |
| 45 | 227 | 354 | 74 to 124 | 94,210 | 490 | 123,489 |
| 50 | 248 | 480 | 89 to 148 | 131,851 | 756 | 213,805 |
| 60 | 290 | 600 | 121 to 202 | 245,236 | 944 | 397,666 |
| 75 | 352 | 780 | 217 to 294 | 550,642 | 1,228 | 892,902 |
| 100 | 457 | 1,080 | 278 to 376 | 1,641,137 | 1,700 | 2,661,211 |
| 150 | 665 | 1,680 | 399 to 540 | 12,633,853 | 2,644 | 20,486,616 |
| 200 | 874 | 2,280 | 521 to 704 | 61,046,906 | 3,589 | 98,991,538 |

## XP and difficulty

Use the standard monster in the same level band as 1. With x as relative XP worth:

    effective toughness = HP ratio / (1 - combined avoidance)
    effective toughness = x ** 1.40
    relative XP = effective toughness ** (1 / 1.40)

A least squares fit in log space across all five reference monsters gives 1.395, rounded to 1.40. HP estimates come from comparable critical hits: a tier 100 critical was 20% on an apprentice and 13% on the warlock; a tier 190 critical was 16% on the Zombie Worker, compared with about 40% interpolated on an apprentice. Witch and Skeleton Overseer HP were not recorded, so those two reference values are estimates. The dodge and block columns are the HOLM values chosen to reflect how often each reference monster avoided attacks.

| Reference monster | Recorded kills | Mean full kill XP | XP ratio | Reference HP estimate | Dodge | Block | Level 50 HP | Level 50 XP |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Apprentice | 8 | 383,210 | 1.00 | 1.00 | 0.0% | 0.0% | 480 | 131,851 |
| Witch | 2 | 553,812 | 1.45 | 1.40 (estimated) | 8.0% | 6.0% | 695 | 190,550 |
| Warlock | 3 | 621,400 | 1.62 | 1.54 | 20.0% | 0.0% | 756 | 213,805 |
| Zombie Worker | 9 | 911,154 | 2.38 | 2.50 | 20.0% | 12.5% | 1,130 | 313,500 |
| Skeleton Overseer | 1 | 1,100,662 | 2.87 | 2.95 (estimated) | 10.0% | 22.2% | 1,472 | 378,704 |

Monsters are recognised by name or by their mob kit. Dodge and block roll separately. A helpless monster cannot use these extra defences. Warlocks at levels 6 to 40 keep their earlier 20% broom evasion. Elite monsters and Skeleton Overseers above level 40 occasionally punch through a high level player's dodge and parry and stun them. The piercing hit and follow up hits while that player is helpless deal at least 4 to 5% of maximum HP, subject to damage caps. This piercing attack has a 9 second cooldown.

### Spawn variation

Nine Zombie Worker kills ranged from about 6% below to 11% above their mean. Each monster spawn above level 40 rolls a mean centred triangular variation. The Zombie Worker uses that range. Weaker monsters vary more and tougher monsters vary less. One roll sets both values:

    spawn XP = nominal XP * (1 + variation)
    spawn HP = nominal HP * (1 + variation) ** 1.40

The roll is stored on the monster and reused if it is regraded. Custom monsters, companions, city guards and fixed cockroaches are excluded.

| Monster | Lowest XP variation | Highest XP variation |
| --- | --- | --- |
| Apprentice | -10.0% | +12.0% |
| Witch | -8.3% | +11.6% |
| Warlock | -7.8% | +11.4% |
| Zombie Worker | -6.0% | +11.0% |
| Skeleton Overseer | -4.8% | +8.8% |
| Dragon | -3.2% | +5.9% |

| Level 50 tier | HP | XP ratio | XP |
| --- | --- | --- | --- |
| standard | 480 | 1.00 | 131,851 |
| pack | 312 | 0.60 | 79,111 |
| elite | 1,402 | 2.50 | 329,628 |
| dragon | 2,541 | 4.00 | 527,404 |

For other monsters, compare HP H, average damage D and evasion e with the standard monster of that level:

    h = H / standard HP
    t = h / (1 - e)
    threat = sqrt((D / standard D) * t)
    difficulty = 0.70 * t + 0.30 * threat
    reward = difficulty ** (1 / 1.40)

For other monsters, the final reward is at least the monster's stored reward. The warlock reward changes because its earlier calibration used mismatched XP figures. Levels 1 to 5 are excluded and retain the early XP rules. The canonical level based XP curve stays unchanged because HOLM level 50 XP is already close to the reference apprentice reward. Guild tree costs remain about 1 billion XP for the first tree and 10 billion for the second; this change does not alter those costs.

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

### Comparison with the Skeleton Overseer

Zlame was level 685 and Sebbe level 198, a level ratio of about 3.46. Sebbe received about 440,682 XP before his 10% boost, or about 40% of the full 1,100,662 kill XP. In HOLM, against a monster of a comparable level, if the level 685 player gets the killing blow, that player receives 110% of base XP and the level 198 player receives about 77.6%. The lower level player's share of their combined XP is about 41.4%. If the lower level player lands the killing blow, HOLM gives that player the killer's reward, so the ratio differs. This calibration leaves the existing party rules unchanged.

### Low population bonus

When 1 to 3 players are active, kill XP increases by 10%, including for party members. A player counts as active if connected and they have connected, entered a command or fought within the last 10 minutes. The count is read from live sessions at each kill. The Sovereign of Valenholm announces it once to each player when that player starts receiving the bonus during a quiet period. Fixed cockroach and fixed XP rewards are excluded.

## Combat output

A combat round collects output and sends one compressed report to each recipient. Offensive spells use the same collector. Several misses, dodges and parries between the same attacker and defender become one line; a single one keeps its flavour line. Identical repeated lines get a count. Gear procs show their longer text the first time that player sees them in a session, then share a compact Gear line. Critical hits, stuns, death lines and kill rewards remain separate.

## Adaptation

The new combat, support, gear, focus and party systems expose signals and levers for the Adaptive Director when world.adaptive_world is installed.

## Reference effect mapping

Zlame belongs to many Islands of Myth guilds, so most attributions are guesses and are marked as such. The source table is world/iom_effect_map.py. Song names in the HOLM column are subcommands of chorus.

| IoM line | Likely IoM skill or spell | IoM guild | HOLM equivalent name | HOLM guild |
| --- | --- | --- | --- | --- |
| Cow hits and cow critical hits; player claw hit | monster attack; natural claw (guess) | Shapeshifter (guess) | attack | Adventurer |
| Fire wave killed a cow | fire wave | Evoker or Elemental (guess) | fire wave | Stormbinder |
| Begins to chant; mutters the words; finishes the chant | casting (guess) | Weaver (guess) | casting | Arcane Evoker |
| You hammer Warlock with your Apocalypse staff; you slam | weapon skill blunt (guess) | Woodsman (guess) | attack | Adventurer |
| You hit with a hammering blow of pure physical energy; Hammering blow countdown | hammering blow | Evoker (guess) | concussive force | Arcane Evoker |
| You feel the true power of a focused mind | high energy focus (guess) | Evoker (guess) | kindled focus | Arcane Evoker |
| You make the air SNAP, CLAP, THUNDER, CRACKLE, SHAKE or SLAM | high energy focus (guess) | Evoker (guess) | kindled focus | Stormbinder |
| Spell effectiveness percentage | determine effectiveness | Weaver | rune sight | Aegisweaver |
| Your trance allows you to absorb ambient magical energy; getting into a trance | meditation (guess) | Martial artist (guess) | stillwater trance | Dawnweaver |
| You properly focus your spell through your Legendary Focus Crystal | focus crystal (gear) | Any (gear) | focus crystal | Any (gear) |
| Apocalypse Staff flashes and boosts magic | staff boost (gear) | Any (gear) | staff boost | Any (gear) |
| Greaves ignite and release golden flames | golden flames (gear) | Any (gear) | golden flames | Any (gear) |
| Breastplate flashes and sends an extra bolt | breastplate bolt (gear) | Any (gear) | breastplate bolt | Any (gear) |
| Dark Ring draws on focused mind to charge itself; ring expels stored energy | charging ring (gear) | Any (gear) | ring charge; ring release | Any (gear) |
| Focus energy through spider necklace and release a burst | necklace burst (gear) | Any (gear) | necklace whisper | Any (gear) |
| Item whispers lore | whispering item (gear) | Any (gear) | necklace whisper | Any (gear) |
| Cloak pulls a stream of dark purple light | cloak life drain (gear) | Any (gear) | cloak drain | Any (gear) |
| Cloak disintegrates into biting spiders | cloak spiders (gear) | Any (gear) | cloak spiders | Any (gear) |
| Leg of Precision or Right Leg of Power leaves target vulnerable | leg gear vulnerability | Any (gear) | physical mark | Any (gear) |
| Talisman grants renewed vitality or plunges wearer into darkness | talisman (gear) | Any (gear) | talisman life; talisman darkness | Any (gear) |
| A dragon darts from the mask to absorb some of the hit | mask absorption (gear) | Any (gear) | mask wyrm | Any (gear) |
| Dragon mask breathes fire | mask fire (gear) | Any (gear) | mask fire | Any (gear) |
| HELL fists | burning fists (gear) (guess) | Any (gear) | knuckles blaze | Any (gear) |
| Ring of meditation drains an ally's endurance | meditation ring (gear) | Any (gear) | greedy ring | Any (gear) |
| God Lloth grants an instant cast | honor of the gods or god favour (guess) | Woodsman (guess) | divine | Gods |
| Zlame does not even feel Male's attack | resist pain or defensive gear (guess) | Dragonfist fighter (guess) | immunity ward | Any (gear) |
| Dragons-punch, breaking his kneecap | dragonfist | Dragonfist fighter | joint crack | Ashen Fist |
| Show bones breaking after a particularly brutal punch | martial arts (guess) | Martial artist (guess) | martial arts | Ashen Fist |
| Draws on enhanced tiger ability to shred flesh and muscle | tiger claw or soul of the tiger (guess) | Tiger master | tiger shred | Ashen Fist |
| Draws on his inner tiger and strikes out again | double claw attack (guess) | Tiger master | tiger spirit | Ashen Fist |
| Killer cat instinct rips into the stomach | focus tiger claw (guess) | Tiger master | last embers | Ashen Fist |
| Feels the power of the tiger; loses the power of the tiger | soul of the tiger or tiger aggression (guess) | Tiger master | tiger spirit | Ashen Fist |
| Gains understanding of his true inner chi; inner turmoil returns | mastery of chi (guess) | Mystic warriors | focus chi | Ashen Fist |
| Leg sweep tries to knock down; target retains balance or falls disoriented | trip (guess) | Minstrel (guess) | cinder sweep | Ashen Fist |
| Crouches low and springs, causing new wounds to bleed | pounce attack | Tiger master | ember pounce | Ashen Fist |
| Fist stab opens a bleed; wounds bleed | tiger claw (guess) | Tiger master (guess) | cinder rake | Ashen Fist |
| Forces a strong blow into the midsection | mighty blow (guess) | Street brawler (guess) | power kick | Ashen Fist |
| Leaping flying kick knocks back | flying kick | Toad master | flying kick | Ashen Fist |
| Prepares himself to use a skill; ready to perform his skill | mighty blow or pounce attack (guess) | Street brawler or Tiger master (guess) | furnace roar | Ashen Fist |
| Attack spreads a violent poison; poison spreads on tiger finisher | poison claw (guess) | Dragon master (guess) | spitting viper | Ashen Fist |
| Stuns with the force of his attack; stunned and unable to move | stun | Martial artist | bell palm | Ashen Fist |
| Takes advantage of helplessness to inflict greater damage | deliver criticals (guess) | Dragonfist fighter (guess) | furnace dragon | Ashen Fist |
| Gets a lucky hit; scores a CRITICAL hit | enhance criticals (guess) | Snake master (guess) | hungry tiger | Ashen Fist |
| Prepares to critically strike, draws on advanced dragon style | dragon possession (guess) | Dragon master (guess) | furnace dragon | Ashen Fist |
| True Power of the Dragon Fist, punches through | dragonfist | Dragonfist fighter | dragonfist | Ashen Fist (Wyrmfist branch) |
| Muscles surge with the strength of a dragon | dragon strength | Dragon master | wyrm surge | Ashen Fist |
| Body responds with the reflexes of a dragon | dragon reflexes | Dragon master | soot dragon | Ashen Fist |
| Shows the prowess of a dragon | soul of the dragon (guess) | Dragon master (guess) | dragon possession | Ashen Fist |
| Skin feels as tough as dragon hide; tough as a dragon's scaled hide | scaled hide | Dragon master | dragon scales | Ashen Fist |
| Splits his legs, tumbles, spins, bends or shifts right to avoid attacks | tumbling (guess) | Lurker (guess) | tumbling | Wayfarer |
| Dodges the attack | dodge | Woodsman | dodge | Ashen Fist |
| Blocks an attack with two or four fingers; forearm swipe | defensive maneuvers (guess) | Martial artist (guess) | defensive maneuvers | Ashen Fist |
| Uses a breach in defence and strikes; crane counter | counter dodge (guess) | Dragonfist fighter (guess) | crane return | Ashen Fist |
| Moves with inescapable speed in response to a dodge; attacker reaims | dragon reflexes (guess) | Dragon master (guess) | soot dragon | Ashen Fist |
| Acrobatic leap counter | acrobat stance (guess) | Lurker (guess) | acrobat stance | Wayfarer |
| Pierces chest cavity with a masterful crane attack; crane hits sensitive area | soul of the crane | Crane master | crane strike | Ashen Fist |
| Punches with both fists | fists of fury (guess) | Martial artist (guess) | fists of fury | Ashen Fist |
| Vulnerable-spot strike; chi is disrupted | nerve strike (guess) | Crane master (guess) | nerve strike | Ashen Fist (Crane branch) |
| Internalizes his chi to heal himself | restore self (guess) | Mystic warriors (guess) | stillwater trance | Ashen Fist |
| Inner chi gain after a kill | focus chi (guess) | Dragonfist fighter (guess) | focus chi | Ashen Fist |
| Enemy chi blocked, causing less damage | nerve strike | Crane master | nerve strike | Ashen Fist (Crane branch) |
| You look like a newbie as you miss completely; almost fumble | attack or martial arts (guess) | Woodsman or Martial artist (guess) | attack | Adventurer |
| Sings the tale of Achman | tale of achman | Minstrel | chorus scholar | Ashen Fist |
| Snaps his fingers and energy rushes through you | holy essence (guess) | Weaver (guess) | kindle vigor | Dawnweaver |
| Pulsating aura of restoration | mastery of healing (guess) | Healer (guess) | mending warmth | Dawnweaver |
| Warsong of Mithren gives strength | mithrens warsong | Bard | chorus ox | Wayfarer |
| You swell in size; shrinks to normal size | epic of endowment (guess) | Bard (guess) | chorus mountain | Wayfarer |
| Glory of Kreativ gives greater health | glory of kreativ | Bannerman | chorus mountain | Gilded Troupe |
| Legend of Sear puts you in a trance for better control | legend of sear | Bannerman | chorus lantern | Wayfarer |
| Legend of Secs gives endurance | legend of secs | Bannerman | chorus bellows | Wayfarer |
| You feel fully refreshed | hymn of honor or song of spirit (guess) | Bard (guess) | chorus hearth | Wayfarer |
| Feels the endowment of the gods | endowment of the gods | Bannerman | honor of the gods | Ashen Fist |
| Looks more attractive | please audience (guess) | Minstrel (guess) | please audience | Wayfarer |
| Song fails to reach you because you are too far away | battle singing (guess) | Bannerman (guess) | chorus | Gilded Troupe |
| Buff fade, one line per stat | ending song or god buff (guess) | Bard (guess) | chorus | Gilded Troupe |
| Warlock flies up on his broom; dodges; blocks; parries | monster evasion | Monster | warlock broom; monster dodge and block | Monster |
| Warlock wand sends a blast; broom sends a wave | monster wand or broom attack | Monster | warlock wand blast | Monster |
| Medusa scream freezes; stun resistance | monster freeze | Monster | warlock freezing shriek | Monster |
| Warlock weaves a nightmare and sends Lucifer | nightmare of lucifer (guess) | Monster | nightmare of lucifer | Inquisitor of Dusk |
| Monster trips, slips, fumbles, becomes confused or fails to make contact | monster miss | Monster | monster miss lines | Monster |
| Skeleton Overseer stuns through dodge and hits a helpless target | monster elite attack | Monster | elite piercing stun | Monster |
| Apprentice feels no pain | monster pain resistance | Monster | apprentice pain resistance | Monster |
| Drinks a potion; brain pulses after mana potion | potion use | General | drink potion | General |
| Gnoll eats a corpse after a kill | gnoll racial trait | Race | race traits | Race |
| Low population experience bonus | server bonus | System | quiet realm bonus | System |
| Breaks his skill use or concentration | stun interruption | Monster and general | bell palm | Ashen Fist |
