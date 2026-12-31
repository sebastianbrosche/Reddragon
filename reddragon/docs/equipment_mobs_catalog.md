# HOLM Equipment Mobs Catalog (50,000 XP to 20,000,000 XP)

Complete reference for HOLM's 48 named equipment bosses and 100% database equipment mapping.

## Audit Summary

- **Total equipment items audited and mapped:** 2,538
- **Unmapped items:** 0
- **Named equipment bosses:** 48 across 6 XP tiers
- **XP span:** 50,000 XP to 20,000,000 XP

### Audited Sources

| Source | Items Mapped |
| --- | ---: |
| `daran_equipment` | 2,152 |
| `loot_economy` | 296 |
| `rings_of_knowledge` | 10 |
| `farmland_loot` | 22 |
| `jeweler` | 27 |
| `live_db_gameitem` | 31 |

### 6-Tier XP Progression Ladder

| Tier | Label | XP Range | Bosses | Mapped Drops |
| --- | --- | --- | ---: | ---: |
| Tier 1 | Tier 1 (Entry Elite) | 50,000 to 150,000 XP | 8 | 1,088 |
| Tier 2 | Tier 2 (Dungeon Champion) | 200,000 to 600,000 XP | 8 | 557 |
| Tier 3 | Tier 3 (Sanctum Warlord) | 750,000 to 2,000,000 XP | 8 | 291 |
| Tier 4 | Tier 4 (Citadel Overlord) | 2,500,000 to 6,000,000 XP | 8 | 270 |
| Tier 5 | Tier 5 (Mythic Sovereign) | 7,000,000 to 12,000,000 XP | 8 | 220 |
| Tier 6 | Tier 6 (Apex Raid Boss) | 15,000,000 to 20,000,000 XP | 8 | 112 |

## Tier 1 (Entry Elite) (50,000 to 150,000 XP)

### Grimjaw the Gnoll Warlord (50,000 XP)
*Scourge of the Long Fields* | Level 15 | Party: 2 | HP: 1,850 | Damage: 22 to 36 | Armor: 12

A scarred two-meter gnoll draped in stolen farm iron and braided hides. He hoards every trinket and blade pried from travelers along the Valenholm road.

- **Vulnerabilities:** fire, holy
- **Resistances:** blunt, poison
- **Immunities:** fear
- **Lair access:** Hidden behind a false hayloft wall in the northern Long Fields barn, guarded by four gnoll sentries.
- **Boss mechanics:**
  - **Pack Howl** (WoW (Hogger / Deadmines), trigger: `phase_70`): Grimjaw throws his head back and howls into the rafters. Counterplay: Burn down the two gnoll bruiser adds before they stack bleed.
  - **Ragged Cleave** (WoW (Warrior Bosses), trigger: `every_3_rounds`): Grimjaw drags his notched cleaver low in a wide arc. Counterplay: Tank in position 1 keeps Grimjaw turned away from casters.
  - **Desperate Frenzy** (Diablo 2 (Extra Fast), trigger: `phase_35`): Froth flecks Grimjaw's muzzle as his swings double in speed. Counterplay: Abjurer casts weaken and tank uses defensive stance.
- **Mapped drops (95 total):**
  - Iconic pinned drops: a rusty shortsword, a notched handaxe, a studded cudgel
  - Sample thematic drops: Black belt of kraag, Black codpiece, Carebear hugbelt, Dark blue sash, Dark red belt, Feather of kaiir

### Brother Cinder (65,000 XP)
*Abbot of the Ash Chapel* | Level 16 | Party: 2 | HP: 2,100 | Damage: 24 to 38 | Armor: 14

A gaunt apostate wrapped in scorched vestments and rattling prayer beads. His chapel vault holds relics stripped from three abandoned monasteries.

- **Vulnerabilities:** frost, pierce
- **Resistances:** fire, holy
- **Immunities:** charm
- **Lair access:** Reached through a sliding reliquary behind the ruined altar south of Valenholm, past two zealot wardens.
- **Boss mechanics:**
  - **Censer Nova** (WoW (Scarlet Monastery), trigger: `every_4_rounds`): Brother Cinder swings his brass censer in a blinding circle of sparks. Counterplay: Abjurer maintains party AoE ward before the fourth round.
  - **Penance Seal** (Dark Souls (Deacons of the Deep), trigger: `phase_70`): A ring of soot-stained acolytes chants to mend the abbot's wounds. Counterplay: Interrupt or slay the chanting acolyte carrying the red lantern.
  - **Smoldering Litany** (EverQuest (Mistmoore), trigger: `phase_35`): Ash fills the chapel air, draining spell points each round. Counterplay: Bard keeps mana regeneration song active through the finish.
- **Mapped drops (98 total):**
  - Sample thematic drops: Blue crown of constitution, Emerald crown, Emerald helm of vorysis, Feathered hair piece, Red priest's helm, Tall black tophat

### Blackfang Broodmother (80,000 XP)
*Weaver of the Gossamer Pit* | Level 17 | Party: 3 | HP: 2,450 | Damage: 26 to 42 | Armor: 15

A bloated three-meter arachnid whose carapace gleams with trapped jewels and bone amulets. Adventurers who wander too deep into the swamp become her trophy rack.

- **Vulnerabilities:** fire, slash
- **Resistances:** poison, acid
- **Immunities:** web, poison
- **Lair access:** Down a silk-choked sinkhole east of the Gossamer Swamp bog, behind a wall of venomous stalkers.
- **Boss mechanics:**
  - **Cocoon Snare** (WoW (Maexxna), trigger: `every_4_rounds`): Blackfang rears back and sprays thick white silk across the room. Counterplay: Melee DPS frees the webbed ally within two rounds.
  - **Brood Burst** (Diablo 2 (Arachnid Lair), trigger: `phase_70`): Three swollen egg sacs split open along the cavern wall. Counterplay: Casters AoE the hatchlings before venom stacks overwhelm the tank.
  - **Corrosive Spit** (Path of Exile (Weaver), trigger: `phase_35`): Green venom pools hiss beneath the broodmother's mandibles. Counterplay: Witch probes fire vulnerability and bursts during phase 35.
- **Mapped drops (44 total):**
  - Iconic pinned drops: Spider necklace, Silken sleeve
  - Sample thematic drops: Golden silken hat, Blue silken scarf, Green silken bag, Halloween spider amulet, Purple silk shirt, White silk gown

### Ironhide the Bog Troll (95,000 XP)
*Breaker of Causeways* | Level 18 | Party: 3 | HP: 2,900 | Damage: 30 to 48 | Armor: 18

A hunched four-meter marsh troll whose skin has calcified into grey iron plates. He collects sturdy hides, heavy boots, and battered belts from every caravan he smashes.

- **Vulnerabilities:** fire, acid
- **Resistances:** blunt, cold
- **Immunities:** bleed
- **Lair access:** Behind a waterfall curtain at the southern bend of Mill Creek, guarded by two stone-club trolls.
- **Boss mechanics:**
  - **Trollish Regeneration** (EverQuest / Classic MUDs, trigger: `aura`): Ironhide's torn hide knits together whenever fire is not burning him. Counterplay: Keep a fire spell or flaming weapon active every two rounds.
  - **Boulder Toss** (WoW (Zul'Aman), trigger: `every_3_rounds`): Ironhide wrenches a mossy boulder from the mud and aims at the backline. Counterplay: Casters use ward or step behind the tank's shield wall.
  - **Ground Slam** (Dark Souls (Asylum Demon), trigger: `phase_35`): Ironhide leaps upward with both fists locked overhead. Counterplay: Dodge or block during the 2-round telegraph to avoid stun.
- **Mapped drops (135 total):**
  - Iconic pinned drops: Leather gloves, Leather boots, Leather vest
  - Sample thematic drops: Headband of the beast, Leather helm, Cow hide mask, Spiked leather dog collar, Beaver fur, Deer skin clothing

### Captain Saltvein (110,000 XP)
*Drowned Corsair of the Reef* | Level 19 | Party: 3 | HP: 3,200 | Damage: 32 to 50 | Armor: 16

A waterlogged buccaneer captain whose lungs still rattle with cold surf. His barnacle-crusted sea chest holds rings of underwater action and stolen merchant steel.

- **Vulnerabilities:** lightning, holy
- **Resistances:** cold, water
- **Immunities:** drown, fear
- **Lair access:** Inside a flooded sea cave reachable only at low tide beyond the Valenholm docks, past skeletal deckhands.
- **Boss mechanics:**
  - **Broadside Volley** (WoW (Deadmines / Freehold), trigger: `every_4_rounds`): Saltvein whistles and phantom cannon muzzles flare along the hull. Counterplay: Abjurer raises party AoE ward before the cannonade lands.
  - **Riptide Pull** (Path of Exile (Brine King), trigger: `phase_70`): Dark seawater surges around everyone's ankles, dragging them inward. Counterplay: Tank holds position 1 and interrupts Saltvein's cutlass flurry.
  - **Barnacle Aegis** (Diablo 2 (Stone Skin), trigger: `phase_35`): Living coral plates seal over Saltvein's chest, cutting physical damage. Counterplay: Switch to lightning and arcane spells until the shell cracks.
- **Mapped drops (59 total):**
  - Iconic pinned drops: Ring of Underwater Action
  - Sample thematic drops: Black hat of the sea-witch, Mayor's shoes, Bastard sword, Blue bastard sword, Coral blade, Darkblade

### Shade Warden Kestrel (125,000 XP)
*Exiled Ranger of the Deepwood* | Level 20 | Party: 3 | HP: 3,450 | Damage: 34 to 54 | Armor: 17

A silent sharpshooter wrapped in mottled moss-grey wool. He hunts poachers and knights alike, stripping fine cloaks and swift boots from their packs.

- **Vulnerabilities:** fire, blunt
- **Resistances:** pierce, nature
- **Immunities:** root
- **Lair access:** At the top of a hollowed watch-oak beyond the hidden bramble arch in the Old Orchard, past elven scouts.
- **Boss mechanics:**
  - **Pinning Volley** (WoW (Hunter Bosses), trigger: `every_3_rounds`): Kestrel nocks three silver-fletched arrows and draws to his ear. Counterplay: Tank taunts to absorb the volley while casters stay warded.
  - **Briar Snare** (EverQuest (Plane of Growth), trigger: `phase_70`): Thorny roots erupt from the forest floor, rooting careless movers. Counterplay: Cleanse or burn the snare before the follow-up aimed shot.
  - **Mist Vanish** (Dark Souls (Priscilla), trigger: `phase_35`): Kestrel melts into grey woodland mist and stalks the weakest caster. Counterplay: Reveal him with light or AoE before his backstab lands.
- **Mapped drops (185 total):**
  - Iconic pinned drops: Lesser Dexterity Anklet, a watchman's woven grey cloak
  - Sample thematic drops: Bantricks headband, Featureless mask, Flowery wreath, Grey headband, Grey turban, Headband of the cheetah

### Forge Overseer Brik (140,000 XP)
*Taskmaster of the Slag Pits* | Level 21 | Party: 3 | HP: 3,800 | Damage: 36 to 58 | Armor: 22

A broad-shouldered ironwright whose apron is riveted from melted shields. Every blade and buckler forged in the lower kiln passes through his soot-black hands.

- **Vulnerabilities:** cold, lightning
- **Resistances:** fire, slash
- **Immunities:** knockback
- **Lair access:** Behind a locked blast door beneath the Ember Kiln foundry, unlocked by slaying the two slag-golem guards.
- **Boss mechanics:**
  - **Molten Anvil Strike** (WoW (Blackrock Depths), trigger: `every_3_rounds`): Brik heats his forge hammer red-hot and swings for the tank's helm. Counterplay: Tank pops mitigation; Abjurer weakens Brik's attack power.
  - **Slag Quench** (Path of Exile (Izaro), trigger: `phase_70`): Brik kicks over a trough of boiling slag, flooding half the forge. Counterplay: Abjurer shields the party against fire splash for two rounds.
  - **Tempered Plate** (Diablo 2 (Iron Skin), trigger: `phase_35`): Brik hammers dents out of his own cuirass, hardening his armor. Counterplay: Witch exposes cold vulnerability so casters shatter his guard.
- **Mapped drops (201 total):**
  - Iconic pinned drops: Simple iron blade, Small wooden shield
  - Sample thematic drops: Black steel helm, Horned steel helm, Shining steel helmet, Spiked steel helmet, Steel helm, Iron mask

### Master Tinker Voss (150,000 XP)
*Clockwork Collector of the Attic* | Level 22 | Party: 3 | HP: 3,950 | Damage: 35 to 56 | Armor: 18

An eccentric inventor encased in a humming brass harness lined with jeweler's loupes. His workshop cabinets overflow with rings, spectacles, and enchanted charms.

- **Vulnerabilities:** lightning, blunt
- **Resistances:** pierce, arcane
- **Immunities:** bleed, poison
- **Lair access:** Up a concealed dumbwaiter shaft in the Clockwork Attic, guarded by brass sentinel automatons.
- **Boss mechanics:**
  - **Prism Beam** (WoW (Mimiron), trigger: `every_4_rounds`): Voss aligns three brass lenses and focuses a searing beam of light. Counterplay: Party spreads and Abjurer casts AoE ward before beam fires.
  - **Clockwork Turrets** (Path of Exile (Vaal Construct), trigger: `phase_70`): Two spinning brass wind-up turrets drop from the rafters. Counterplay: Focus down the turrets immediately so they do not chip the healer.
  - **Overclocked Springs** (Diablo 2 (Mana Burn), trigger: `phase_35`): Voss cranks his backpack key, draining mana on every shock hit. Counterplay: Bard maintains mana song and tank interrupts his wrench combo.
- **Mapped drops (271 total):**
  - Iconic pinned drops: an artisan's brass compass
  - Sample thematic drops: Crocs hat, Crown of the goodwin king, Dark skullcap, Guerilla headband, Jeweled crown, Jeweled golden crown

## Tier 2 (Dungeon Champion) (200,000 to 600,000 XP)

### Viper Matriarch Slythra (200,000 XP)
*Empress of the Coiled Shrine* | Level 23 | Party: 3 | HP: 5,400 | Damage: 44 to 68 | Armor: 22

A six-meter crowned serpent whose emerald scales chime like thin bronze. She coils atop a hoard of whips, scale armor, and venom-etched jewelry.

- **Vulnerabilities:** cold, slash
- **Resistances:** poison, acid
- **Immunities:** poison
- **Lair access:** Behind a serpent-carved mural in the sunken temple south of the Peat Bog, past four scale-guard nagas.
- **Boss mechanics:**
  - **Serpent Lash** (WoW (Lady Vashj), trigger: `every_3_rounds`): Slythra cracks a barbed scale-whip that strips armor from the tank. Counterplay: Tank rotates defensive stance; healer cleanses venom stacks.
  - **Shed Skin** (Classic MUDs (Serpent Queens), trigger: `phase_70`): Slythra sloughs her scarred scales, clearing debuffs and gaining speed. Counterplay: Witch immediately reapplies weaken and cold vulnerability.
  - **Venomous Miasma** (Diablo 2 (Andariel), trigger: `phase_35`): Emerald gas billows from the shrine braziers, choking the room. Counterplay: Abjurer keeps party AoE ward up; casters burst with frost.
- **Mapped drops (67 total):**
  - Sample thematic drops: Green hydra hide headband, Eye of the serpent, Snake skin mask, Ancient fang necklace, Black griffen tooth pendant, Dragon tooth pendant

### Bloodthorn Dryad Queen (250,000 XP)
*Warden of the Blighted Grove* | Level 24 | Party: 3 | HP: 6,100 | Damage: 46 to 72 | Armor: 24

An ancient forest spirit whose pale limbs are laced with red-sap thorns. Her roots clutch centuries of druid talismans and emerald-inlaid staves.

- **Vulnerabilities:** fire, slash
- **Resistances:** nature, poison, cold
- **Immunities:** root, charm
- **Lair access:** Past a living wall of thorns in the Termite Forest that parts only after burning the three sap-totems.
- **Boss mechanics:**
  - **Thorns Aura** (Diablo 2 (Iron Maiden / Thorns), trigger: `aura`): Jagged crimson brambles bristle around the queen, punishing fast melee. Counterplay: Melee pauses during spike-bloom windows while casters burn with fire.
  - **Spore Cloud** (WoW (Loatheb), trigger: `every_4_rounds`): A cloud of golden pollen drifts over the party, halving healing. Counterplay: Time big heals right before the spore cloud lands.
  - **Awaken Treants** (EverQuest (Plane of Growth), trigger: `phase_70`): Two gnarled root-wardens wrench free from the grove floor. Counterplay: Off-tank or crowd-control the treants while fire melts the queen.
- **Mapped drops (18 total):**
  - Sample thematic drops: Athol's emerald star, Thorny headband, Torc of kings, Wooden necklace, Clown's flower, Emerald pendant on a chain

### Dread Knight Valerius (300,000 XP)
*Fallen Champion of the Bastion* | Level 26 | Party: 4 | HP: 7,200 | Damage: 52 to 82 | Armor: 30

A two-meter revenant clad in gilded plate stained dark with old war. His armory holds the finest breastplates, greaves, and knightly blades of a fallen order.

- **Vulnerabilities:** holy, lightning
- **Resistances:** slash, pierce, cold
- **Immunities:** fear
- **Lair access:** Inside the sealed armory beneath the Dusty Belfry, past a phalanx of six spectral halberdiers.
- **Boss mechanics:**
  - **Shield Bash** (WoW (Four Horsemen), trigger: `every_3_rounds`): Valerius slams his tower shield forward to stagger the tank. Counterplay: Tank keeps block up; healer pre-casts on position 1.
  - **Executioner's Cleave** (Dark Souls (Pursuer), trigger: `phase_70`): Valerius drags his greatsword across the stone in a sparks-lit charge. Counterplay: Sidestep the telegraphed charge or brace with shield wall.
  - **Oathbreaker Aura** (Diablo 2 (Conviction), trigger: `phase_35`): A dark banner unfurls behind Valerius, lowering party armor. Counterplay: Abjurer counters with weaken and Bard sings armor ballad.
- **Mapped drops (108 total):**
  - Iconic pinned drops: Infused Golden Greaves
  - Sample thematic drops: Amon's helmet, Azarian insect helmet, Battered helm, Crown of royalty, Crystal helm, Dark helmet of adudaba

### High Inquisitor Morrigan (360,000 XP)
*Hammer of the Sun-Choir* | Level 27 | Party: 4 | HP: 7,800 | Damage: 54 to 86 | Armor: 28

A stern prelate in mirror-bright mail whose mace rings like a cathedral bell. She hoards consecrated maces, sunburst amulets, and blessed circlets.

- **Vulnerabilities:** shadow, poison
- **Resistances:** holy, fire
- **Immunities:** charm, blind
- **Lair access:** Behind a stained-glass choir screen in the Sun-Choir Cloister, guarded by templar inquisitors.
- **Boss mechanics:**
  - **Blinding Judgment** (WoW (Whitemane), trigger: `every_4_rounds`): Morrigan raises her sunburst mace, flooding the nave with white glare. Counterplay: Abjurer casts party AoE ward; casters keep chanting through glare.
  - **Sanctuary Barrier** (Path of Exile (Innocence), trigger: `phase_70`): A golden dome absorbs damage while Morrigan chants a wrath hymn. Counterplay: Focus shadow and arcane spells to crack the barrier fast.
  - **Inquisition Sentence** (EverQuest (Temple of Veeshan), trigger: `phase_35`): Morrigan marks one party member for triple holy smite. Counterplay: Tank taunts immediately and healer focuses the marked target.
- **Mapped drops (58 total):**
  - Sample thematic drops: Golden dragon hide headband, Tainted halo, Gold-rimmed glasses, Pearl rimmed glasses, Golden amulet of adudaba, Golden collar

### Whispering Assassin Nyx (420,000 XP)
*Mistress of the Velvet Guild* | Level 28 | Party: 4 | HP: 8,200 | Damage: 60 to 94 | Armor: 24

A lithe killer draped in soundless black silk whose twin stilettos never glint twice. Her vault contains throwing knives, shadow cloaks, and supple assassin gloves.

- **Vulnerabilities:** holy, arcane
- **Resistances:** shadow, poison, pierce
- **Immunities:** blind, snare
- **Lair access:** Through a hidden trapdoor under the Valenholm wine cellar, behind three trapped corridors and silent blade-dancers.
- **Boss mechanics:**
  - **Shadowstep Ambush** (WoW (Shade of Aran / VanCleef), trigger: `every_3_rounds`): Nyx flickers out of sight and materializes behind a caster. Counterplay: Tank immediately snaps aggro back; Abjurer wards the backline.
  - **Smoke Bomb** (Dark Souls (Abyss Watchers), trigger: `phase_70`): Black alchemical smoke blinds melee swings for two rounds. Counterplay: Casters use AoE spells until the smoke clears.
  - **Crimson Garrote** (Diablo 2 (Open Wounds), trigger: `phase_35`): Nyx inflicts a rapid-bleed garrote on the highest-threat target. Counterplay: Healer keeps regen ticks rolling while DPS burns her down.
- **Mapped drops (168 total):**
  - Iconic pinned drops: Blue satin sleeve, Velvet glove, an iron dagger
  - Sample thematic drops: Black leather mask, Black mask, Blackened leather mask, Blood soaked mask, Eel skin mask, Grey cloth mask

### Archmage Solaris (480,000 XP)
*The Fractured Savant* | Level 29 | Party: 4 | HP: 8,900 | Damage: 58 to 98 | Armor: 22

A levitating scholar whose robes crackle with half-bound formulas. Shelves of wands, Rings of Knowledge, and ancient staves float in slow orbit around his study.

- **Vulnerabilities:** slash, pierce
- **Resistances:** arcane, fire, cold
- **Immunities:** silence
- **Lair access:** At the summit of the Glass Greenhouse observatory, beyond a rotating rune-lock guarded by arcane elementals.
- **Boss mechanics:**
  - **Arcane Missiles Barrage** (WoW (Karazhan), trigger: `every_3_rounds`): Five violet orbs orbit Solaris before streaking toward the party. Counterplay: Abjurer party AoE ward cuts the barrage by half.
  - **Mirror Images** (Diablo 2 / WoW (Mages), trigger: `phase_70`): Solaris splits into three shimmering copies that cast frost lances. Counterplay: One AoE wave shatters the illusions immediately.
  - **Spell Reflection** (EverQuest (Plane of Sky), trigger: `phase_35`): A crystalline octagon spins around Solaris, reflecting one spell. Counterplay: Melee continues swinging while casters wait two rounds for reflection to drop.
- **Mapped drops (73 total):**
  - Iconic pinned drops: Ring of Knowledge (Air Shield), Ring of Knowledge (Barkskin), Ring of Knowledge (Create Food), Ring of Knowledge (Darkness), Ring of Knowledge (Distant Sell), Ring of Knowledge (Flame Blade), Ring of Knowledge (Guild Portal), Ring of Knowledge (Identify), Ring of Knowledge (Light), Ring of Knowledge (Mist Form), Energy ball
  - Sample thematic drops: Beak of a roc, Diadem of sat-hathor-yunet, Furry cat hat, Large hooktipped hat, Rotten monkey hat, Silver circlet

### Frostmaw the Yeti Patriarch (540,000 XP)
*Terror of the Frost Hollow* | Level 31 | Party: 4 | HP: 10,400 | Damage: 62 to 98 | Armor: 28

A four-meter white-furred titan whose beard hangs with frozen sapphire shards. His ice den is littered with frost-forged boots, winter cloaks, and cold-warded rings.

- **Vulnerabilities:** fire, blunt
- **Resistances:** cold, frost
- **Immunities:** freeze, cold
- **Lair access:** Deep inside the Frost Hollow ice fissure, past a howling wind bridge guarded by winter wolves.
- **Boss mechanics:**
  - **Glacial Roar** (WoW (Hodir / Icecrown), trigger: `every_4_rounds`): Frostmaw inhales deeply and blasts freezing sleet across the cavern. Counterplay: Abjurer casts AoE ward; fire casters melt his frost crust.
  - **Avalanche Stomp** (Dark Souls (Vordt), trigger: `phase_70`): Icicles shear loose from the ceiling and plummet onto the party. Counterplay: Dodge on the 2-round telegraph to avoid heavy cold stun.
  - **Rime Carapace** (Path of Exile (Cold Rare), trigger: `phase_35`): Thick blue ice encases Frostmaw's shoulders, chilling melee attackers. Counterplay: Witch applies fire vulnerability and evokers unload fire waves.
- **Mapped drops (20 total):**
  - Iconic pinned drops: Sapphire Boots of Swiftness
  - Sample thematic drops: Blue scaled cape, Crystal wings, Dragon claws, Blue crystal ring, Blue steel ring, Green crystal ring

### Stormcaller Zephyra (600,000 XP)
*Voice of the Salt Flats Tempest* | Level 32 | Party: 4 | HP: 11,200 | Damage: 66 to 104 | Armor: 26

A wind-borne tempest spirit trailing ribbons of crackling static. She gathers storm sashes, wind-woven cloaks, and lightning-etched bracers atop her spire.

- **Vulnerabilities:** earth, poison
- **Resistances:** lightning, air
- **Immunities:** stun, lightning
- **Lair access:** Atop a shattered lightning-rod spire in the Salt Flats, reached by crossing the charged copper bridge.
- **Boss mechanics:**
  - **Chain Lightning** (WoW (Al'Akir / Shamans), trigger: `every_3_rounds`): Blue arcs leap between Zephyra's fingertips, hunting clustered allies. Counterplay: Abjurer maintains party ward; Bard keeps resistance song rolling.
  - **Cyclone Lift** (Path of Exile (Storm Herald), trigger: `phase_70`): A whistling funnel whips around the arena, disrupting spell chants. Counterplay: Use quick chant or instant skills until the cyclone passes.
  - **Static Overload** (Diablo 2 (Lightning Enchanted), trigger: `phase_35`): Every melee hit discharges sparks across the room. Counterplay: Healer tops off melee while casters finish her from range.
- **Mapped drops (45 total):**
  - Sample thematic drops: Pair of mottled wings, Pair of muddy wings, Pair of speckled wings, Dragon wings, Grey cloth sleeves, Wings of daedalus

## Tier 3 (Sanctum Warlord) (750,000 to 2,000,000 XP)

### Crimson Duke Nosferatu (750,000 XP)
*Lord of the Sanguine Crypt* | Level 34 | Party: 4 | HP: 15,500 | Damage: 78 to 122 | Armor: 32

An aristocratic predator whose velvet coat never stains despite centuries of slaughter. His crypt vault holds the Dark ring of Nosferatu and dozens of blood-forged relics.

- **Vulnerabilities:** holy, fire
- **Resistances:** shadow, cold, poison
- **Immunities:** bleed, charm
- **Lair access:** Behind a blood-sealed sarcophagus in the Bone Quarry catacombs, guarded by thrall knights.
- **Boss mechanics:**
  - **Sanguine Drain** (WoW (Blood-Queen Lana'thel), trigger: `every_3_rounds`): Nosferatu bares his fangs and siphons red mist from the tank. Counterplay: Interrupt the drain or burst him with holy damage to break the tether.
  - **Swarm of Bats** (Diablo 2 (Countess / Vampires), trigger: `phase_70`): The duke dissolves into a shrieking cloud of crimson bats. Counterplay: AoE the bat swarm quickly before he reforms at higher HP.
  - **Blood Pact** (Dark Souls (Lady Maria), trigger: `phase_35`): Nosferatu slashes his own palm, igniting his blades in bloodfire. Counterplay: Tank uses full mitigation; Abjurer weakens his melee power.
- **Mapped drops (43 total):**
  - Iconic pinned drops: Dark ring of Nosferatu
  - Sample thematic drops: Bloody skullcap, Dark red choker, Bat winged cape, Red battered cloak, White robes of the wizard, Amulet of bones

### Magma Colossus Ignar (920,000 XP)
*Living Crucible of the Kiln* | Level 36 | Party: 4 | HP: 18,200 | Damage: 86 to 134 | Armor: 38

A five-meter giant of cracked basalt held together by rivers of orange magma. Lava-forged armor and flaming weapons cool into solid steel upon his shoulders.

- **Vulnerabilities:** cold, water
- **Resistances:** fire, slash, pierce
- **Immunities:** fire, burn
- **Lair access:** At the bottom of a collapsed magma tube beneath the Ember Kiln, past four flame-forged sentinels.
- **Boss mechanics:**
  - **Lava Wave** (WoW (Magmadar / Firelands), trigger: `every_4_rounds`): Ignar slams both molten fists down, sending a crest of lava across the floor. Counterplay: Abjurer party AoE ward is mandatory before the wave hits.
  - **Sulfurous Eruption** (Diablo 2 (Diablo Firestorm), trigger: `phase_70`): Cracks in the stone belch choking sulfur fumes that corrode armor. Counterplay: Witch exposes cold vulnerability so frost casters shatter Ignar's shell.
  - **Core Meltdown** (Path of Exile (Volatile Flameblood), trigger: `phase_35`): Ignar glows blinding white and pulses heavy fire aura every round. Counterplay: Burn phase: Bard sings haste and casters unload maximum frost burst.
- **Mapped drops (35 total):**
  - Sample thematic drops: Bright tunique, Bone rod, Leg bone, Flaming jack-o-lantern, Quickener, Spellbook covered with runes

### Obsidian Sphinx Khepri (1,100,000 XP)
*Keeper of the Ibis Vault* | Level 38 | Party: 4 | HP: 20,500 | Damage: 90 to 142 | Armor: 36

A winged lion of carved black glass crowned with a solar disk of hammered gold. Her tomb preserves antique regalia, ibis relics, and forgotten desert crowns.

- **Vulnerabilities:** blunt, cold
- **Resistances:** fire, arcane, poison
- **Immunities:** charm, fear
- **Lair access:** Beneath a buried sandstone archway in the southern Salt Flats, behind two animated jackal statues.
- **Boss mechanics:**
  - **Riddle of Silence** (EverQuest (Ssraeshza Temple), trigger: `every_4_rounds`): Khepri speaks a resonant syllable that threatens to mute casters. Counterplay: Abjurer wards the party; Bard counter-sings to break the hush.
  - **Sandstorm Veil** (WoW (Ahn'Qiraj), trigger: `phase_70`): Whirling desert grit slashes the party and obscures Khepri's form. Counterplay: Maintain AoE wards and focus blunt melee attacks through the storm.
  - **Solar Obelisk** (Path of Exile (Solaris), trigger: `phase_35`): A golden obelisk rises in the chamber, empowering Khepri's strikes. Counterplay: Destroy the obelisk within two rounds before it triggers a wipe beam.
- **Mapped drops (37 total):**
  - Sample thematic drops: Crown of white onyx, Cursed diadem of curses, Gold and turq ibis headdress, Golden helmet, Satan's pentagram, Black scarf of blindness

### Warlord Kargath Skullsplitter (1,300,000 XP)
*Butcher of the Iron Horde* | Level 40 | Party: 5 | HP: 23,800 | Damage: 98 to 154 | Armor: 40

A towering war-chief whose pauldrons are bolted from shattered enemy helms. Every heavy axe, girdle of strength, and spiked cuirass in the frontier ends up in his war chest.

- **Vulnerabilities:** arcane, psychic
- **Resistances:** slash, blunt, fire
- **Immunities:** fear, stun
- **Lair access:** Inside the spiked bone-palisade stronghold beyond the Troll Cave, past three berserker bodyguards.
- **Boss mechanics:**
  - **Whirlwind Rampage** (WoW (Herod / Garrosh), trigger: `every_4_rounds`): Kargath grips his twin greataxes and spins into a steel tornado. Counterplay: Tank holds position 1 with shield wall while melee steps back one beat.
  - **Warbanner of Fury** (Diablo 2 (Fanaticism Aura), trigger: `phase_70`): Kargath plants a skull-topped banner that boosts his attack speed. Counterplay: Smash the warbanner immediately to strip his fanaticism aura.
  - **Execute Tank-Buster** (WoW (Raid Tank-Buster), trigger: `phase_35`): Kargath raises both axes high for a skull-splitting overhead chop. Counterplay: Abjurer weakens Kargath and tank pops full defensive cooldown.
- **Mapped drops (35 total):**
  - Sample thematic drops: Black tophat, Horned skull, Horns of ykhel, Pearl of power, Bulzarath, Byzantine mask

### Grandmaster Shen Ironpalm (1,500,000 XP)
*Hermit of the Silent Dojo* | Level 41 | Party: 5 | HP: 25,000 | Damage: 102 to 158 | Armor: 36

A serene bare-handed master whose linen wraps hit harder than warhammers. Challengers who fall at his courtyard leave behind headbands, bracers, and martial sashes.

- **Vulnerabilities:** psychic, cold
- **Resistances:** blunt, pierce, poison
- **Immunities:** stun, knockback
- **Lair access:** Up a misty cliffside staircase hidden behind the Old Orchard waterfall, past four silent disciples.
- **Boss mechanics:**
  - **Hundred-Palm Flurry** (Dark Souls (Sekiro / Martial Boss), trigger: `every_3_rounds`): Shen drops into a low crane stance, palms blurring with golden ki. Counterplay: Tank blocks through the flurry; healer keeps steady HoTs up.
  - **Ki Counter-Stance** (Path of Exile (Hall of Grandmasters), trigger: `phase_70`): Shen exhales calmly and mirrors the next heavy physical strike. Counterplay: Pause physical bursts for one round and let casters press the attack.
  - **Dragon Tail Sweep** (Classic MUDs (Monk Masters), trigger: `phase_35`): Shen spins low to sweep the entire frontline off their feet. Counterplay: Bard plays stability anthem and tank anchors position 1.
- **Mapped drops (49 total):**
  - Sample thematic drops: Bronze griffen hide headband, Demonic headband, Dragon hide headband, Faraday's silk hat, Headband of belafor, Headband of dion warwick

### Abyssal Kraken Thalassa (1,700,000 XP)
*Terror of the Sunken Trench* | Level 43 | Party: 5 | HP: 28,500 | Damage: 106 to 166 | Armor: 38

A house-sized cephalopod whose pale eyes glow beneath a crown of shipwrecks. Sunken warships have lined her trench with tridents, pearls, and sea-forged armor.

- **Vulnerabilities:** lightning, fire
- **Resistances:** cold, water, blunt
- **Immunities:** drown, root
- **Lair access:** Through a submerged whirlpool gate beneath Captain Saltvein's reef cave, guarded by abyssal eels.
- **Boss mechanics:**
  - **Crushing Tentacles** (WoW (Ozumat / N'Zoth), trigger: `every_4_rounds`): Three massive tentacles slam down from the black water around the ledge. Counterplay: Focus down any tentacle grabbing the healer before it squeezes.
  - **Ink Cloud** (EverQuest (Kedge Keep), trigger: `phase_70`): Thalassa blasts pitch-black ink across the cavern, dropping accuracy. Counterplay: Casters switch to AoE lightning while melee recovers sight.
  - **Tidal Undertow** (Path of Exile (Tsoagoth), trigger: `phase_35`): A freezing wall of seawater crashes over the stone ring. Counterplay: Abjurer casts party AoE ward right on the 2-round warning.
- **Mapped drops (25 total):**
  - Sample thematic drops: Opal tikka of spyefel, Necklace of the gods, Snake pendant, Studded training collar, Amulet of magnification, Amulet of seduction

### Plague Alchemist Putricus (1,850,000 XP)
*Brewer of the Green Cauldron* | Level 44 | Party: 5 | HP: 29,500 | Damage: 104 to 168 | Armor: 34

A hunched apothecary wearing a stained glass mask and a bandolier of smoking phials. His laboratory shelves hold every regeneration charm, belt pouch, and alchemical relic in the realm.

- **Vulnerabilities:** fire, holy
- **Resistances:** poison, acid, nature
- **Immunities:** poison, disease
- **Lair access:** Behind a rusted drainage grate in the Fungal Cellar, past three oozing plague-bearers.
- **Boss mechanics:**
  - **Unstable Concoction** (WoW (Professor Putricide), trigger: `every_3_rounds`): Putricus hurls a bubbling green flask that splashes corrosive mist. Counterplay: Abjurer wards the group; healer cleanses acid burns.
  - **Mutagenic Elixir** (Diablo 2 (Regenerating Unique), trigger: `phase_70`): Putricus gulps a glowing violet vial, surging in size and regeneration. Counterplay: Witch applies weaken and casters burst with fire to outpace regen.
  - **Plague Nova** (EverQuest (Plane of Disease), trigger: `phase_35`): The central cauldron boils over in a room-wide wave of blight. Counterplay: Time party AoE ward and Bard regen song for the final burn.
- **Mapped drops (26 total):**
  - Sample thematic drops: Ulmean poisonous helmet, Green hydra tooth pendant, Green necklace of gaia, Hide of ykhel, Bronze griffen scale, Green brocade sleeve

### Drow Matron Viconia (2,000,000 XP)
*High Priestess of the Deep Web* | Level 45 | Party: 5 | HP: 32,000 | Damage: 112 to 176 | Armor: 40

A cold-eyed Underdark noblewoman draped in shimmering mithril mesh and shadow-woven silk. Her house treasury holds adamantite blades, drow cloaks, and spider-etched jewelry.

- **Vulnerabilities:** holy, fire
- **Resistances:** shadow, arcane, poison
- **Immunities:** sleep, charm
- **Lair access:** Down a secret basalt stair beneath the Spider Cave, past an ambush of drow blade-wardens.
- **Boss mechanics:**
  - **Faerie Fire Mark** (Classic MUDs / D&D (Drow), trigger: `every_4_rounds`): Violet flames outline the tank, exposing every gap in their armor. Counterplay: Healer pre-heals position 1; Abjurer weakens Viconia's follow-up.
  - **Scourge of Fangs** (WoW (Illidari Council), trigger: `phase_70`): Viconia cracks a five-headed adamantine whip that hits the whole frontline. Counterplay: Keep melee staggered behind the tank and ward AoE hits.
  - **Darkness Globe** (EverQuest (Neriak), trigger: `phase_35`): Pitch-black Underdark magic swallows every torch in the hall. Counterplay: Use magical light or AoE spells while pressing holy damage.
- **Mapped drops (41 total):**
  - Sample thematic drops: Bandolier of strandard-bearer, Cracked leather cloak, Dark cloak, Dark cloak of nosferatu, Dark cloak of the drow, Dark green cloak

## Tier 4 (Citadel Overlord) (2,500,000 to 6,000,000 XP)

### Pit Lord Azgalor (2,500,000 XP)
*General of the Brimstone Rift* | Level 48 | Party: 5 | HP: 42,000 | Damage: 128 to 198 | Armor: 46

A four-legged horned colossus wreathed in green brimstone and blackened chains. His rift hoard overflows with cursed armor, demonic blades, and hell-forged rings.

- **Vulnerabilities:** holy, cold
- **Resistances:** fire, shadow
- **Immunities:** fire, fear
- **Lair access:** Through a summoning circle hidden behind a collapsed brick wall in the Hell Overhaul depths, past dreadguards.
- **Boss mechanics:**
  - **Rain of Fire** (WoW (Magtheridon / Azgalor), trigger: `every_4_rounds`): Azgalor raises his glaive and green meteors tear through the ceiling. Counterplay: Abjurer must hold party AoE ward for every fourth round.
  - **Howl of Terror** (Diablo 2 (Diablo / Pit Lords), trigger: `phase_70`): A deafening demonic roar rattles weapons and shakes caster focus. Counterplay: Bard's courage song prevents fear interruptions.
  - **Doom Mark** (WoW (Kazzak / Archimonde), trigger: `phase_35`): Azgalor brands a party member with ticking hellfire that explodes in 3 rounds. Counterplay: Healer shields the branded ally and DPS finishes Azgalor before enrage.
- **Mapped drops (38 total):**
  - Sample thematic drops: Incredible helm of stralic, Wig, Cursed mask of the linguist, Cursed visor of seeing, Laurel wreath, Necklace of evil

### Bone Dragon Sindragor (3,000,000 XP)
*Dracolich of the Frozen Ossuary* | Level 50 | Party: 5 | HP: 48,000 | Damage: 136 to 212 | Armor: 48

A twelve-meter skeleton of an ancient frost wyrm animated by pale blue soulfire. Between its ribs hang ivory talismans, bone-plated armor, and dragon-tooth blades.

- **Vulnerabilities:** holy, fire, blunt
- **Resistances:** cold, shadow, poison
- **Immunities:** cold, bleed, fear
- **Lair access:** Inside a subterranean ribcage cavern beneath the Bone Quarry, behind a sealed necromantic gate.
- **Boss mechanics:**
  - **Frost Breath** (WoW (Sindragosa), trigger: `every_4_rounds`): Blue soulfire gathers inside Sindragor's ribcage before blasting forward. Counterplay: Tank faces the dragon away from the party; Abjurer wards AoE.
  - **Unchained Magic** (WoW (Sindragosa), trigger: `phase_70`): A chill curse makes repeated spellcasts build unstable frost backlash. Counterplay: Casters pace casts or rely on Abjurer wards during phase 70.
  - **Tail Sweep** (EverQuest (Lady Vox), trigger: `phase_35`): Sindragor whips his skeletal tail in a massive rear arc. Counterplay: Keep the whole party positioned at the dragon's flank.
- **Mapped drops (52 total):**
  - Sample thematic drops: Akubra of the ranger, Dragon skull, Dragonskull helmet, Ogre helmet, Skull of the evolver, Undead dragon skull

### Stone Titan Hyperion (3,500,000 XP)
*Colossus of the Quarry Core* | Level 52 | Party: 6 | HP: 56,000 | Damage: 144 to 224 | Armor: 58

A seven-meter sentinel carved from living mountain granite and banded in runed bronze. His vault houses the heaviest tower shields, granite rings, and colossal plate in Valenholm.

- **Vulnerabilities:** lightning, acid, blunt
- **Resistances:** slash, pierce, fire, poison
- **Immunities:** bleed, stun
- **Lair access:** At the heart of the deep granite vault beneath the Bone Quarry, past four animated basalt colossi.
- **Boss mechanics:**
  - **Seismic Tremor** (WoW (Kologarn / Gruul), trigger: `every_4_rounds`): Hyperion drives both granite fists into the floor, shaking the whole hall. Counterplay: Abjurer wards AoE; Bard keeps stamina and armor songs running.
  - **Shatter Armor** (Dark Souls (Iron Golem), trigger: `phase_70`): A crushing overhead slam cracks the tank's armor for 4 rounds. Counterplay: Abjurer casts weaken immediately and healer focuses position 1.
  - **Petrifying Gaze** (Path of Exile (Shaper / Guardians), trigger: `phase_35`): Hyperion's amber eyes flare, threatening to turn slow fighters to stone. Counterplay: Use quick actions and burn him down with lightning spells.
- **Mapped drops (26 total):**
  - Sample thematic drops: Blackmon's platemail, Chromatic breastplate, Kimbriki's silver breastplate, Scaled armshield, Studded armshield, Glove of stone

### Elder Mind Flayer Xyth (4,000,000 XP)
*Sovereign of the Psychic Spire* | Level 54 | Party: 6 | HP: 58,000 | Damage: 148 to 232 | Armor: 42

A floating pale aberration whose robes are sewn with pulsing focus crystals. He collects Legendary Focus Crystals, mind-warded circlets, and psychic amulets.

- **Vulnerabilities:** slash, fire
- **Resistances:** psychic, arcane, shadow
- **Immunities:** charm, fear, silence
- **Lair access:** Behind an illusory mirror wall at the top of the Coven of Mind sanctum, guarded by enthralled knights.
- **Boss mechanics:**
  - **Mind Blast** (EverQuest / Classic MUDs (Illithids), trigger: `every_3_rounds`): Xyth's facial tentacles flare violet as a psychic spike targets a caster. Counterplay: Abjurer party ward reduces psychic spike; healer keeps everyone above 60% HP.
  - **Dominate Thrall** (WoW (Yogg-Saron), trigger: `phase_70`): Xyth attempts to turn a party member's mind against their allies. Counterplay: Bard's clarity song or holy cleanse breaks the domination.
  - **Psionic Storm** (Path of Exile (Elder), trigger: `phase_35`): Floating crystal lenses spin rapidly, pulsing psychic damage each round. Counterplay: Focus down Xyth with physical slashers and fire evocations.
- **Mapped drops (33 total):**
  - Iconic pinned drops: Legendary Focus Crystal
  - Sample thematic drops: Golem brain, Mask of visions, Diamond eye, Extraordinary stralic goggles, Glass eye of hag, Glowing eyes of the wolf

### Phoenix Sovereign Alar (4,500,000 XP)
*Undying Flame of the Sun-Peak* | Level 56 | Party: 6 | HP: 64,000 | Damage: 156 to 244 | Armor: 46

A radiant firebird whose plumage sheds sparks like falling stars. Adventurers brave her caldera for winged cloaks, radiant circlets, and solar amulets.

- **Vulnerabilities:** cold, water
- **Resistances:** fire, holy
- **Immunities:** fire, burn
- **Lair access:** Atop the sun-scorched caldera reached by climbing the secret chimney above the Ember Kiln.
- **Boss mechanics:**
  - **Flame Quills** (WoW (Al'ar in Tempest Keep), trigger: `every_4_rounds`): Alar spreads blazing ten-meter wings and rains white-hot feathers. Counterplay: Abjurer wards the party; frost casters exploit cold vulnerability.
  - **Rebirth from Ash** (WoW (Al'ar) / Dark Souls (Friede), trigger: `phase_35`): Alar collapses into a blinding ember egg and rises renewed in golden fire. Counterplay: Save big cooldowns for the rebirth phase; burst before the second dive.
  - **Meteor Dive** (Path of Exile (Searing Exarch), trigger: `phase_70`): Alar climbs to the dome and plummets straight onto the tank. Counterplay: Tank braces with full mitigation while casters stay clear of center.
- **Mapped drops (24 total):**
  - Sample thematic drops: Feathered mask, Red glowing eyepiece, Cross of darkness, Glowing necklace of spirits, Necklace of curses, Necklace of fangs

### Iron Emperor Vaelgor (5,000,000 XP)
*Conqueror of the Sunken Throne* | Level 58 | Party: 6 | HP: 72,000 | Damage: 166 to 258 | Armor: 56

An undying conqueror seated upon a throne of fused bronze shields, his famous glaive across his knees. His treasury holds imperial weapons, royal armor, and sovereign regalia.

- **Vulnerabilities:** lightning, arcane
- **Resistances:** slash, pierce, blunt
- **Immunities:** fear, knockback
- **Lair access:** Inside the sealed bronze throne room beneath the Dusty Belfry crypts, past twelve imperial sentinels.
- **Boss mechanics:**
  - **Imperial Glaive Sweep** (Dark Souls (Nameless King), trigger: `every_3_rounds`): Vaelgor spins his three-meter bronze glaive in a wide horizontal arc. Counterplay: Tank holds position 1; melee watches the 2-round windup.
  - **Royal Guard Summon** (WoW (Emperor Dagran / Twin Emperors), trigger: `phase_70`): Vaelgor slams his glaive butt down, calling two bronze-armored honor guards. Counterplay: Cleave down the honor guards before they shield the emperor.
  - **Sovereign's Decree** (Path of Exile (Sirus), trigger: `phase_35`): Vaelgor's crown flares, doubling his cleave speed until death. Counterplay: Abjurer weakens Vaelgor; Witch probes lightning vulnerability for the finish.
- **Mapped drops (5 total):**
  - Iconic pinned drops: Vaelgor's bronze glaive
  - Sample thematic drops: Emperor shihuang royal robe, Sceptre of the dead king, Valenholm Lancer Glaive, Pitted Iron Scepter

### Lady Ashvane the Chronomancer (5,500,000 XP)
*Mistress of the Fractured Hourglass* | Level 59 | Party: 6 | HP: 74,000 | Damage: 164 to 262 | Armor: 44

A silver-haired arcanist whose cloak ripples with snapshots of past centuries. Her vault guards the Cloak of the Ages, astral rings, and timeless relics.

- **Vulnerabilities:** shadow, blunt
- **Resistances:** arcane, cold, lightning
- **Immunities:** slow, stun
- **Lair access:** Through a grandfather clock portal hidden inside the Clockwork Attic library, past temporal wardens.
- **Boss mechanics:**
  - **Time Dilation** (WoW (Elisande / Murozond), trigger: `every_4_rounds`): Sand freezes mid-air as Ashvane slows every spell chant in the room. Counterplay: Quick chant and Bard haste song counter the dilation field.
  - **Temporal Rewind** (Path of Exile (Chronomancer), trigger: `phase_70`): Ashvane turns her hourglass, undoing 10% of recent damage unless interrupted. Counterplay: Interrupt or heavy-stun her during the 2-round hourglass telegraph.
  - **Echo of Ages** (EverQuest (Plane of Time), trigger: `phase_35`): Two past echoes of Ashvane cast simultaneous arcane bolts. Counterplay: Abjurer keeps party AoE ward active through the final burn.
- **Mapped drops (34 total):**
  - Iconic pinned drops: Cloak of the Ages
  - Sample thematic drops: Silver dragon tooth pendant, Silver gorget, Velvet collar, Blackmon's cloak, Cloak of ashes, Cloak of dragon scales

### Dread Behemoth Gorgoroth (6,000,000 XP)
*Horned Devourer of the Wastes* | Level 60 | Party: 6 | HP: 84,000 | Damage: 178 to 278 | Armor: 54

A six-meter horned monstrosity whose hide turns aside ordinary steel. Hunters who fell it claim primal hides, horned helms, and monstrous trophies.

- **Vulnerabilities:** pierce, holy
- **Resistances:** blunt, fire, poison
- **Immunities:** knockback, fear
- **Lair access:** In a sunken canyon behind the Troll Cave landslide, guarded by herds of dire horned beasts.
- **Boss mechanics:**
  - **Horned Stampede** (Dark Souls (Capra / Taurus Demon), trigger: `every_4_rounds`): Gorgoroth paws the basalt floor and lowers his massive curved horns. Counterplay: Tank anchors position 1 with shield wall; casters dodge sideways.
  - **Devour Flesh** (Diablo 2 (Baal / Minions), trigger: `phase_70`): Gorgoroth chomps down with iron jaws, healing himself on unmitigated hits. Counterplay: Abjurer weaken cuts his bite damage and healing dramatically.
  - **Primal Enrage** (WoW (Patchwerk Enrage), trigger: `enrage_90s`): Gorgoroth's eyes turn crimson and every swing threatens to shatter bone. Counterplay: Bring high burst DPS and Bard haste song to beat the 90-second timer.
- **Mapped drops (58 total):**
  - Sample thematic drops: Black leather shirt, Fire rat fur coat, Golden hide breastplate, Skin-tight leather corset, Studded leather armor, Grey leather bracer

## Tier 5 (Mythic Sovereign) (7,000,000 to 12,000,000 XP)

### Cinder Wyrm Ignis Rex (7,000,000 XP)
*Scorched Tyrant of the Peak* | Level 64 | Party: 6 | HP: 105,000 | Damage: 198 to 310 | Armor: 60

An eighteen-meter crimson wyrm whose belly scales glow like banked coals. His mountain hoard is stacked high with dragonscale mail, wyrm-tooth blades, and fire-forged shields.

- **Vulnerabilities:** cold, water
- **Resistances:** fire, slash
- **Immunities:** fire, fear
- **Lair access:** High in the volcanic caldera beyond Alar's roost, behind a wall of obsidian drakes.
- **Boss mechanics:**
  - **Deep Breath** (WoW (Onyxia), trigger: `every_4_rounds`): Ignis Rex takes a deep breath, illuminating the entire cavern in orange glare. Counterplay: Abjurer party AoE ward + frost resistance song before the sweep.
  - **Whelp Hatchery** (WoW (Onyxia Whelps), trigger: `phase_70`): Heat cracks the caldera nests, unleashing six snapping fire whelps. Counterplay: Casters AoE the whelps cleanly before returning to the wyrm.
  - **Wing Buffet** (EverQuest (Lord Nagafen), trigger: `phase_35`): Ignis Rex beats his massive leathery wings, knocking the frontline back. Counterplay: Tank immediately re-engages position 1 so casters are not roasted.
- **Mapped drops (34 total):**
  - Sample thematic drops: Phoenix helm of fire, Red frilly helm, Red satin headband, Mask of the tyrant, Orbdrin, Red dragon scale

### Abyssal Prince Malgath (7,800,000 XP)
*Herald of the Black Gate* | Level 67 | Party: 7 | HP: 118,000 | Damage: 212 to 330 | Armor: 58

A crowned archdemon whose wings blot out torchlight across the entire hall. His black reliquary guards cursed blades, rings of darkness, and abyssal cloaks.

- **Vulnerabilities:** holy, arcane
- **Resistances:** shadow, fire, poison
- **Immunities:** fear, charm, fire
- **Lair access:** Beyond the shattered basalt gate at the bottom of the Hell Overhaul abyss, past six pit fiends.
- **Boss mechanics:**
  - **Shadowflame Cleave** (WoW (Nefarian / Kil'jaeden), trigger: `every_3_rounds`): Malgath sweeps a greatsword trailing purple-black fire across the front. Counterplay: Tank keeps Malgath facing north; healer pre-casts on position 1.
  - **Infernal Meteors** (WoW (Archimonde), trigger: `phase_70`): Two blazing infernals crash down from the ceiling to hammer casters. Counterplay: Off-tank or stun the infernals while DPS pushes Malgath.
  - **Curse of Weakness Aura** (Diablo 2 (Oblivion Knights), trigger: `phase_35`): A black hex drains party physical power unless cleansed or countered. Counterplay: Bard counter-sings strength ballad; casters carry phase 35 with holy bursts.
- **Mapped drops (39 total):**
  - Sample thematic drops: Blackened leather hood, Shadow helm, Mask of feasting, Cloak of swirling darkness, Long black cloak of arantek, Xnioln's fabled black cloak

### Archlich Kel-Morath (8,500,000 XP)
*Master of the Phylactery Vault* | Level 70 | Party: 7 | HP: 125,000 | Damage: 218 to 344 | Armor: 52

A robed skeleton hovering two meters off the floor, encircled by orbiting soul-lanterns. His phylactery chamber holds necromantic staves, soul amulets, and grave shrouds.

- **Vulnerabilities:** holy, fire
- **Resistances:** cold, shadow, poison
- **Immunities:** cold, fear, bleed
- **Lair access:** Inside the floating crypt spire above the Bone Quarry, unlocked by carrying three grave-sigils past death knights.
- **Boss mechanics:**
  - **Frostbolt Volley** (WoW (Kel'Thuzad), trigger: `every_4_rounds`): Kel-Morath raises both skeletal hands and unleashes a room-wide frost volley. Counterplay: Abjurer party AoE ward + Bard frost resistance song.
  - **Phylactery Tether** (EverQuest (Plane of Hate), trigger: `phase_70`): A glowing soul-jar absorbs 50% of damage until shattered. Counterplay: All DPS pivots to destroy the phylactery within three rounds.
  - **Corpse Explosion** (Diablo 2 (Nihlathak), trigger: `phase_35`): Fallen skeletal adds detonate in a violent blast of bone shards. Counterplay: Kill adds away from casters and keep Abjurer ward active.
- **Mapped drops (12 total):**
  - Sample thematic drops: Abjurean necklace, Electric training collar, Helvona's locket, Necklace of ears, Spider necklace, Yodala's minstrel collar

### Storm Sovereign Raiden (9,200,000 XP)
*Thunder King of the High Spire* | Level 73 | Party: 7 | HP: 138,000 | Damage: 228 to 358 | Armor: 60

A four-meter storm titan crowned in forked blue lightning. His sky-throne holds the Sash of the Storm and thunder-forged weapons.

- **Vulnerabilities:** earth, poison
- **Resistances:** lightning, air, cold
- **Immunities:** lightning, stun
- **Lair access:** At the cloud-wreathed pinnacle above Zephyra's spire, reachable via the wind-gate after defeating four storm giants.
- **Boss mechanics:**
  - **Thunderstruck** (WoW (Lei Shen), trigger: `every_4_rounds`): Raiden hurls a crackling lightning spear that explodes across the platform. Counterplay: Abjurer party AoE ward reduces the shockwave; spread out.
  - **Overcharged Conduit** (WoW (Lei Shen Conduits), trigger: `phase_70`): One of four corner pillars lights up, empowering Raiden's chain lightning. Counterplay: Tank drags Raiden away from the active pillar immediately.
  - **Tempest Judgment** (Dark Souls (Nameless King Phase 2), trigger: `phase_35`): Raiden calls a vertical bolt straight down onto the highest-aggro player. Counterplay: Tank pops full defensive CD on the 2-round sky-flash telegraph.
- **Mapped drops (18 total):**
  - Iconic pinned drops: Sash of the Storm
  - Sample thematic drops: Gold and sapphire necklace, Wondrous bracer of gronfildor, Fleshy armshield of naraku, Glowing bracer of lai'itani, Glove of flesh, Glove of the thief

### Valkyrie Matriarch Freya (10,000,000 XP)
*Shieldmaiden of the Dawn Spire* | Level 75 | Party: 7 | HP: 148,000 | Damage: 236 to 370 | Armor: 64

A towering winged warrior in silver-white plate whose spear leaves trails of dawnlight. She guards the Dawnbreaker Shortblade and celestial war-gear.

- **Vulnerabilities:** shadow, poison
- **Resistances:** holy, lightning, slash
- **Immunities:** charm, fear
- **Lair access:** Inside the marble sky-hall beyond the Sun-Choir Cloister, guarded by winged solar knights.
- **Boss mechanics:**
  - **Light and Dark Vortices** (WoW (Twin Val'kyr), trigger: `every_4_rounds`): Freya's wings flare blinding gold, pulsing radiant shockwaves across the hall. Counterplay: Abjurer casts party AoE ward; Witch strips her holy armor.
  - **Valkyrie Descent** (Dark Souls (Malenia / Valkyries), trigger: `phase_70`): Freya rockets skyward and dives in a three-strike spear combo. Counterplay: Tank blocks all three hits while healer keeps continuous heals flowing.
  - **Dawnbreaker Wrath** (EverQuest (Plane of Valor), trigger: `phase_35`): Freya's blade ignites with pure dawnfire, cleaving frontline armor. Counterplay: Abjurer weakens Freya and melee burns hard to close the fight.
- **Mapped drops (18 total):**
  - Iconic pinned drops: Dawnbreaker Shortblade
  - Sample thematic drops: Pair of pearly wings, Pair of white wings, Pearly wings, Angel's tear, Shiny silver amulet, Artem's silvery bracer

### World Serpent Jormungar (10,800,000 XP)
*Coil of the Deep Cavern* | Level 77 | Party: 8 | HP: 162,000 | Damage: 248 to 388 | Armor: 62

A primordial serpent so vast its coils ring an entire subterranean lake. Its shed scales have been forged into legendary belts, greaves, and venom-proof rings.

- **Vulnerabilities:** fire, cold
- **Resistances:** poison, acid, blunt
- **Immunities:** poison, root
- **Lair access:** In the bottomless fissure beneath Slythra's shrine, behind a sealed serpent-key door.
- **Boss mechanics:**
  - **Acidic Bile Spray** (WoW (Jormungar Twins), trigger: `every_4_rounds`): Jormungar rears ten meters high and showers the hall in sizzling green bile. Counterplay: Abjurer party AoE ward + healer poison cleanse.
  - **Subterranean Burrow** (Diablo 2 / WoW (Anub'arak), trigger: `phase_70`): The serpent dives beneath the stone and erupts under a random caster. Counterplay: Keep moving during the tremor telegraph; tank re-taunts on emergence.
  - **Ouroboros Coil** (Path of Exile (Aul / Abyss), trigger: `phase_35`): Jormungar tightens around the chamber rim, shrinking safe footing. Counterplay: All DPS burns with fire and frost before venom stacks cap out.
- **Mapped drops (29 total):**
  - Sample thematic drops: Pink fuzzy sweater, Green leather gloves, Sticky green glove, Strange glove of eleria, Emerald ring of power, Green glowing ring

### Astral Archon Velenis (11,400,000 XP)
*Keeper of the Prismatic Orrery* | Level 79 | Party: 8 | HP: 168,000 | Damage: 254 to 398 | Armor: 56

A being of pure starlight bound inside silver astrolabe rings. Its orrery guards the Staff of the ancients, the Prismatic amulet, and supreme caster relics.

- **Vulnerabilities:** slash, pierce
- **Resistances:** arcane, fire, cold, lightning
- **Immunities:** silence, charm
- **Lair access:** Beyond the astral telescope portal in Solaris's observatory, guarded by four starlight constructs.
- **Boss mechanics:**
  - **Prismatic Beam** (WoW (Algalon / Star Augur), trigger: `every_4_rounds`): The spinning brass orrery fires rotating beams of rainbow starlight. Counterplay: Abjurer party AoE ward; melee exploits Velenis's physical vulnerability.
  - **Collapsing Stars** (WoW (Algalon the Observer), trigger: `phase_70`): Three bright star-orbs drift inward, exploding if they all die at once. Counterplay: Stagger star-orb kills so the healer can top the party between blasts.
  - **Big Bang Telegraph** (WoW (Algalon Big Bang), trigger: `phase_35`): Velenis begins a 2-round cosmic chant that shakes the glass floor. Counterplay: Everyone stacks inside Abjurer's maximum ward or interrupts the chant.
- **Mapped drops (30 total):**
  - Iconic pinned drops: Staff of the ancients, Prismatic amulet
  - Sample thematic drops: Mask of veins, Malahk's visor, Hyborean-style gorget, Amulet of aknetali, Amulet of fear, Star of Valenholm

### Obsidian Monarch Kaldor (12,000,000 XP)
*Usurper of the Ashen Crown* | Level 80 | Party: 8 | HP: 182,000 | Damage: 266 to 416 | Armor: 68

A silent king in mirror-black obsidian armor inlaid with gold filigree. His treasury holds the Golden Circle and the finest sovereign battle-suits ever forged.

- **Vulnerabilities:** holy, blunt
- **Resistances:** slash, shadow, fire
- **Immunities:** fear, stun
- **Lair access:** Inside the black-marble keep beyond Vaelgor's sunken throne, past a gauntlet of obsidian royal guards.
- **Boss mechanics:**
  - **Ashen Execution** (Dark Souls (Soul of Cinder), trigger: `every_3_rounds`): Kaldor shifts weapon stances mid-combo from greatsword to flaming lance. Counterplay: Tank reads the 2-round stance shift and blocks the heavy finisher.
  - **Shattered Crown Aura** (Path of Exile (Shaper / Conqueror), trigger: `phase_70`): Dark shards orbit Kaldor, reflecting 15% of melee hits for 3 rounds. Counterplay: Melee throttles during shard-flare while casters press holy spells.
  - **Throne Enrage** (WoW (Raid Enrage), trigger: `enrage_120s`): Kaldor's obsidian crown blazes white-hot, boosting all damage by 50%. Counterplay: Full party burn with Bard war-song and Witch weaken active.
- **Mapped drops (40 total):**
  - Iconic pinned drops: Golden Circle
  - Sample thematic drops: Armored helm of corruption, Circlet of brutality, Red gold crown, Ssrantha's crown of undead, Armor of despair, Black dragon-bone breastplate

## Tier 6 (Apex Raid Boss) (15,000,000 to 20,000,000 XP)

### Void Leviathan Nyarlath (15,000,000 XP)
*Devourer Between Stars* | Level 85 | Party: 8 | HP: 240,000 | Damage: 310 to 480 | Armor: 68

A drifting whale of dark matter wrapped in constellations that should not exist. Its stomach holds void-forged rings, nightmare cloaks, and eldritch curios.

- **Vulnerabilities:** holy, fire
- **Resistances:** shadow, arcane, psychic
- **Immunities:** fear, charm, silence
- **Lair access:** Through a starless rift hidden behind the Prismatic Orrery, guarded by three void-touched heralds.
- **Boss mechanics:**
  - **Reality Tear** (Path of Exile (Maven / Elder), trigger: `every_4_rounds`): A jagged purple rift opens across the arena, pulling casters off balance. Counterplay: Abjurer party AoE ward + Bard stability anthem.
  - **Void Gaze** (WoW (C'Thun Eye Beam), trigger: `phase_70`): Nyarlath's central eye locks onto a player with chaining void lightning. Counterplay: Spread positions so the eye beam cannot bounce across the raid.
  - **Entropy Pulse** (EverQuest (Plane of Nightmare), trigger: `phase_35`): Every third round drains both HP and SP across the entire raid. Counterplay: Bard prioritizes mana song; casters unleash maximum holy and fire burst.
- **Mapped drops (22 total):**
  - Sample thematic drops: Ghostly training collar, Baboonskin cloak, Blue gilt cloak, Eye of the dragon, Stone charm, Dark ring of nosferatu

### Molten God Ragnaros Prime (16,000,000 XP)
*Sovereign of the Eternal Core* | Level 88 | Party: 9 | HP: 265,000 | Damage: 330 to 510 | Armor: 74

A ten-meter lord of living fire rising waist-deep from a lake of white-hot magma. He guards the Royal Blaze Breastplate and the supreme fire-forged arms of the world.

- **Vulnerabilities:** cold, water
- **Resistances:** fire, slash, blunt
- **Immunities:** fire, burn, knockback
- **Lair access:** At the magma heart below Ignis Rex's caldera, unlocked by quenching the three rune-braziers.
- **Boss mechanics:**
  - **Wrath of the Core** (WoW (Ragnaros Molten Core), trigger: `every_4_rounds`): Ragnaros bellows 'By fire be purged!' and blasts melee backward in flame. Counterplay: Tank immediately charges back to position 1; Abjurer wards the fire burst.
  - **Submerge & Sons of Flame** (WoW (Ragnaros Phase Transition), trigger: `phase_70`): Ragnaros sinks into the lava pool while eight Sons of Flame surge outward. Counterplay: Raid splits to kill every Son of Flame before they reach the hammer.
  - **Sulfuras Smash** (WoW (Firelands Ragnaros), trigger: `phase_35`): His colossal magma hammer crashes down, sending three lava waves outward. Counterplay: Dodge the 2-round smash telegraph and unload frost spells during recovery.
- **Mapped drops (10 total):**
  - Iconic pinned drops: Royal Blaze Breastplate
  - Sample thematic drops: Energy boots, Blue war hammer, Hammer of crushing, Storm-Forged Daneaxe, Aether-Spire Pike, Sky-Iron Greave Boots

### Lich King Arthos the Undying (17,000,000 XP)
*Sovereign of the Frozen Spire* | Level 91 | Party: 9 | HP: 290,000 | Damage: 348 to 536 | Armor: 76

An armored sovereign seated on a glacier throne, his pale runeblade humming with trapped souls. Every frost-forged crown and soul-reaver blade belongs to his legion.

- **Vulnerabilities:** holy, fire
- **Resistances:** cold, shadow, poison
- **Immunities:** cold, fear, bleed
- **Lair access:** At the frozen summit above Kel-Morath's spire, beyond a bridge of ice guarded by fallen paladins.
- **Boss mechanics:**
  - **Soul Reaper** (WoW (The Lich King), trigger: `every_3_rounds`): Arthos slices the tank with his runeblade, detonating shadow damage 2 rounds later. Counterplay: Healer times a major heal for the detonation; Abjurer weakens Arthos.
  - **Defile** (WoW (The Lich King), trigger: `phase_70`): Black frost spreads beneath a targeted player, growing if anyone stands in it. Counterplay: Move cleanly out of the defile zone on the 2-round telegraph.
  - **Remorseless Winter** (WoW (The Lich King Transition), trigger: `phase_35`): A howling blizzard tears across the frozen throne while spirit adds spawn. Counterplay: Abjurer maintains maximum party AoE ward while DPS cleaves spirits.
- **Mapped drops (12 total):**
  - Sample thematic drops: Mask of master jai di lo, Dark glowing vest, Olathurl phlith, Cargo pants, Dark plate suit, Green blade

### Elder Titan Kronos (18,000,000 XP)
*World-Forger of the Deep* | Level 94 | Party: 10 | HP: 320,000 | Damage: 366 to 564 | Armor: 82

A twelve-meter forge-god hammered from living adamantite and veined with golden lightning. His anvil holds the mightiest shields, plate suits, and titan-forged arms.

- **Vulnerabilities:** lightning, arcane
- **Resistances:** slash, pierce, blunt, fire
- **Immunities:** stun, bleed, knockback
- **Lair access:** Inside the sealed world-forge beneath Hyperion's quarry, opened only with three titan keystones.
- **Boss mechanics:**
  - **World-Breaker Slam** (Dark Souls / Path of Exile (Shaper), trigger: `every_4_rounds`): Kronos lifts a pillar of adamantite and brings it down with earth-shattering force. Counterplay: Tank pops full defensive cooldown; Abjurer wards raid shockwave.
  - **Adamantite Bulwark** (Diablo 2 (Uber Mephisto / Baal), trigger: `phase_70`): Living adamantite plates lock across Kronos's chest, cutting physical damage by half. Counterplay: Witch exposes lightning and arcane vulnerabilities for caster burst.
  - **Primordial Reckoning** (EverQuest (Sleeper's Tomb), trigger: `phase_35`): Kronos's forge-heart pulses faster each round until he falls. Counterplay: All cooldowns, Bard haste ballad, and non-stop caster burst to finish.
- **Mapped drops (12 total):**
  - Sample thematic drops: Left mithril greave, Mithril leg protectors, Dark red shield, Mystical shield, Titan-Spine Halberd, World-Pillar Greatmaul

### Scarlet Empress Lilith (18,500,000 XP)
*Queen of the Sanguine Sanctuary* | Level 96 | Party: 10 | HP: 330,000 | Damage: 376 to 578 | Armor: 72

A horned empress draped in liquid crimson silk whose laugh cracks stained glass. Her sanctuary treasury holds peerless blood-ruby jewelry and demonic silk regalia.

- **Vulnerabilities:** holy, cold
- **Resistances:** fire, shadow, poison
- **Immunities:** charm, bleed, fear
- **Lair access:** Behind a blood-stained altar in the deepest sanctuary of Nosferatu's crypt, past scarlet seraphim.
- **Boss mechanics:**
  - **Blood Wave** (Diablo 4 (Echo of Lilith), trigger: `every_4_rounds`): Three parallel waves of boiling blood race across the sanctuary floor. Counterplay: Dodge through the gap on the 2-round telegraph; Abjurer wards splash.
  - **Sanguine Blisters** (Diablo 2 / 4 (Lilith), trigger: `phase_70`): Glowing blood blisters swell around the chamber, exploding if ignored. Counterplay: Ranged DPS pops the blisters before they detonate on the raid.
  - **Crimson Temptation** (WoW (Lady Sacrolash / Blood Queen), trigger: `phase_35`): Lilith links two allies in a blood bond that doubles damage until cleansed. Counterplay: Healer cleanses immediately; Bard keeps resistance song active.
- **Mapped drops (24 total):**
  - Sample thematic drops: Demon skin helm of naraku, Demon bone collar, Green cloak, Amulet of bravery, Charm amulet, Spider amulet

### Bahamut the Platinum Warden (19,000,000 XP)
*Radiant King of Good Dragons* | Level 97 | Party: 10 | HP: 355,000 | Damage: 388 to 596 | Armor: 84

A twenty-five-meter dragon whose scales shine like mirror-polished platinum. He tests only the mightiest parties, rewarding victors with celestial dragon-forged gear.

- **Vulnerabilities:** shadow, poison
- **Resistances:** holy, cold, lightning, fire
- **Immunities:** fear, charm, blind
- **Lair access:** Atop the cloud-bridge sanctuary above Freya's dawn spire, accessible only to parties bearing a dragon-oath seal.
- **Boss mechanics:**
  - **Platinum Breath** (Classic MUDs / D&D (Bahamut), trigger: `every_4_rounds`): Blinding silver-white breath sweeps the cavern in a cone of disintegrating light. Counterplay: Tank angles Bahamut away from the party; Abjurer shields AoE.
  - **Seven Golden Canaries** (D&D Lore (Bahamut's Guard), trigger: `phase_70`): Radiant golden drakes descend to shield their sovereign. Counterplay: Off-tank intercepts the drakes while casters focus shadow damage on Bahamut.
  - **Celestial Scales** (Dark Souls (Darkeater Midir), trigger: `phase_35`): Bahamut's platinum scales flare, turning aside weak blows and daring a true test. Counterplay: Witch casts weaken to pierce his scales; full raid burst.
- **Mapped drops (7 total):**
  - Sample thematic drops: Helm of versatility, Gleaming white dragon scale, Holy ankh, Wyrm-Heart Pendant, Tri-Moon Sovereign Medallion, Frayed Silver Shroud

### Apocalypse Herald Azathor (19,500,000 XP)
*Breaker of the Seventh Seal* | Level 98 | Party: 11 | HP: 375,000 | Damage: 402 to 616 | Armor: 80

A towering four-armed harbinger clad in fractured star-metal, gripping the Apocalypse staff. Every world-ending artifact in the deepest vaults answers his call.

- **Vulnerabilities:** holy, arcane
- **Resistances:** fire, shadow, lightning, cold
- **Immunities:** fear, stun, silence
- **Lair access:** Inside the collapsed planar vault at the end of the Hell Overhaul rift, past four apocalyptic horsemen.
- **Boss mechanics:**
  - **Cataclysmic Nova** (WoW (Deathwing / Kil'jaeden), trigger: `every_4_rounds`): Azathor lifts the Apocalypse Staff and cracks the sky above the arena. Counterplay: Abjurer must layer maximum party AoE ward on every fourth round.
  - **Seven Seals** (Path of Exile (Uber Elder), trigger: `phase_70`): Glowing sigils ignite on the floor, buffing Azathor if left unbroken. Counterplay: Assign two agile players to step on and break the seals cleanly.
  - **End of Days Enrage** (WoW (Mythic Enrage), trigger: `enrage_150s`): The seventh seal shatters and Azathor begins casting unstoppable doom. Counterplay: Hard DPS check: Bard haste, Witch weaken, and full caster burn.
- **Mapped drops (11 total):**
  - Iconic pinned drops: Apocalypse staff
  - Sample thematic drops: Legendary focus crystal, Dimensional bender, Snaga, the sender, Apocalypse staff, Black dragon bone staff, Hard oak staff

### Tiamat, Queen of Chromatic Dragons (20,000,000 XP)
*Five-Headed Sovereign of the Hoard* | Level 100 | Party: 12 | HP: 420,000 | Damage: 425 to 650 | Armor: 90

A thirty-meter five-headed dragon queen whose scales shift across crimson, sapphire, emerald, obsidian, and frost white. Her mountain hoard holds the legendary Leggings of Tiamat, Mithril Breastplate of Tiamat, and Leather Armshields of Tiamat.

- **Vulnerabilities:** holy, arcane
- **Resistances:** fire, cold, lightning, acid, poison
- **Immunities:** fear, charm, stun, bleed
- **Lair access:** Sealed behind the five-lock Chromatic Gate at the deepest root of the volcanic caldera, guarded by five elder chromatic wyrms.
- **Boss mechanics:**
  - **Five-Headed Chromatic Breath** (WoW (Onyxia / Chromaggus) + D&D, trigger: `every_4_rounds`): All five dragon heads (red, blue, green, black, white) rear back in unison. Counterplay: Abjurer keeps maximum party AoE ward active; Bard cycles elemental resistance songs.
  - **Elemental Shift** (WoW (Chromaggus / Nefarian), trigger: `phase_70`): Tiamat's scales shimmer, cycling which chromatic head leads the assault. Counterplay: Witch probes her live vulnerability each shift and calls out the target element.
  - **Draconic Consorts** (EverQuest (Temple of Veeshan), trigger: `phase_35`): Two chromatic wyrmling champions swoop down to flank the raid. Counterplay: Off-tank picks up consorts while main tank anchors Tiamat in position 1.
  - **Hoard-Queen's Enrage** (Dark Souls (Midir) / WoW Raid Enrage, trigger: `enrage_180s`): Tiamat roars with all five throats, shattering the cavern pillars in fury. Counterplay: Coordinate Bard haste, Abjurer weaken, and Witch vulnerability for the final burn.
- **Mapped drops (14 total):**
  - Iconic pinned drops: Mithril breastplate of tiamat, Mithril bplate of tiamat (sd), Leather armshields of tiamat, Leather tiamat armshields D&C, Magical leggings of tiamat, Magic legs of tiamat (frayed), Tiamat leggings
  - Sample thematic drops: Enchanted mithril breastplate, Brn'kala's steel leggings, Dragonslayer, Flail of torment, Wyrm-Bone Executioner, Astral-Threaded Leggings

