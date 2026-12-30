# HOLM Monster Expansion Catalog (224 Equipment Mobs, L10 to L520)

Complete reference for the 224 thematic monsters and equipment carriers added in `world/monster_expansion.py`. These mobs complement HOLM's 48 named raid bosses (`world/equipment_mobs.py`) so players can target-farm specific slots, paired caster INT/WIS/SP-regen gear, and martial weapons/armor across every level band from L10 to L520.

## Summary

- **Total new monsters:** 224
- **Level span:** L10 to L520 (never flat-capped at L50)
- **XP span:** 20,500 XP to 31,703,000 XP
- **Audited IoM/Dharan equipment coverage:** 2,538 / 2,538 unique items mapped (0 broken drops, 0 unmapped Daran items)

### Breakdown by Level Band

| Band | Mobs | Zones |
| --- | ---: | --- |
| `overland` | 24 | Valenholm Borderlands (L10 to L15), Gossamer Swamp (L12 to L18) |
| `midgame` | 96 | Ashfall Citadel (L15 to L23), The Drowned Reliquary (L18 to L26), Frostspire Crags (L22 to L30), Shattered Astral Wastes (L30 to L38), Blackspire Abyss (L36 to L44), Crown of the Storm Titans (L42 to L50) |
| `upper_mid` | 24 | Infernal Depths of Hell (L52 to L66), Sunken Sanctum (L64 to L79) |
| `endgame` | 80 | The Obsidian Rift (L80 to L150), The Void-Torn Citadel (L150 to L260), Throne of Fallen Stars (L260 to L380), The Primordial Maw (L380 to L520) |

### Breakdown by `mob_type`

| `mob_type` | Count | <=L50 | L51 to L79 | >=L80 |
| --- | ---: | ---: | ---: | ---: |
| `undead` | 34 | 18 | 4 | 12 |
| `elemental` | 26 | 14 | 2 | 10 |
| `construct` | 32 | 16 | 4 | 12 |
| `demon` | 27 | 15 | 3 | 9 |
| `dragon` | 26 | 15 | 3 | 8 |
| `beast` | 18 | 8 | 2 | 8 |
| `humanoid` | 37 | 21 | 4 | 12 |
| `aberration` | 24 | 13 | 2 | 9 |

### Breakdown by `room_lock` Policy

| `room_lock` | Count | Behavior |
| --- | ---: | --- |
| `none` | 14 | Normal early overland skirmishers (L10 to L14), free movement |
| `engaged` | 93 | Mid-tier equipment mobs (L15 to L49), locks engaged players to prevent walk-out cheesing |
| `sealed` | 117 | Tough guardians and all L50+ / L80 to L520 endgame eq monsters, escape only possible sometimes |

### Breakdown by `encounter_role`

| Role | Count |
| --- | ---: |
| `solo` | 71 |
| `duo` | 78 |
| `party` | 58 |
| `raid_guardian` | 17 |

## Zone-by-Zone Roster

### Valenholm Borderlands (`valenholm_wilds`, L10 to L15, 12 mobs, 20,500 to 70,500 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 10 | **Briar-Hide Stalker** (`vb_briar_stalker`) | `beast` | `solo` | `none` | 20,500 | 1,150 | V: fire, acid; R: poison | Baggy pants, Brown leather breeches, Chain-Linked Chausses (23 total) |
| 10 | **Hedge-Road Hexer** (`vb_hedge_hexer`) | `humanoid` | `solo` | `none` | 20,500 | 1,150 | V: physical, poison; R: psionic | Brown cape of intelligence, Embossed wool scarf, Faded Harbor Cloak (15 total) |
| 11 | **Hearth-Ash Imp** (`vb_cinder_imp`) | `demon` | `solo` | `none` | 25,500 | 1,400 | V: cold, holy; R: fire | Crimson Glass Signet, Gloves of shadow, Gold ring inset w/ a diamond (14 total) |
| 11 | **Roadside Marrow-Walker** (`vb_grave_marrow`) | `undead` | `solo` | `none` | 25,500 | 1,400 | V: holy, fire; R: cold, poison | Ashwood Cudgel, Bent Copper Shortsword, Bronze long mace (26 total) |
| 12 | **Milestone Clay-Golem** (`vb_clay_sentinel`) | `construct` | `solo` | `none` | 31,500 | 1,650 | V: lightning, acid; R: physical, poison | Black squid tentacle, Boiled Hide Jerkin, Carved Driftwood Wand (22 total) |
| 12 | **Lantern-Bog Wisp** (`vb_marsh_wisp`) | `elemental` | `solo` | `none` | 31,500 | 1,650 | V: physical, cold; R: lightning, fire | Bandit Bounty Brass Tag, Carved Goblin Knuckle Dice, Cracked Crypt Censer Lid (16 total) |
| 13 | **Foothill Cinder-Whelp** (`vb_drake_whelp`) | `dragon` | `duo` | `none` | 44,000 | 2,250 | V: cold, lightning; R: fire | Black rhino warhide, Brigandine Scout Vest, Chainmail (22 total) |
| 13 | **Ditch-Eye Aberrant** (`vb_eyed_leech`) | `aberration` | `solo` | `none` | 38,000 | 1,950 | V: fire, holy; R: psionic, acid | Barnacle-Crusted Brooch, Chipped Jade Chess Pawn, Cracked Rat-King Fang (16 total) |
| 14 | **Thorn-Chant Shaman** (`vb_boggart_shaman`) | `humanoid` | `duo` | `none` | 52,000 | 2,600 | V: fire, physical; R: poison, cold | Amulet of wisdom, Black leggings of wisdom, Diamond pendant on a chain (17 total) |
| 14 | **Red-Snare Poacher Captain** (`vb_poacher_captain`) | `humanoid` | `duo` | `none` | 52,000 | 2,600 | V: psionic, fire; R: physical | Apprentice Ash Battleaxe, Bloody knife, Bo stick (26 total) |
| 15 | **Crossroads Barrow-Knight** (`vb_barrow_knight`) | `undead` | `duo` | `engaged` | 61,500 | 3,000 | V: holy, fire; R: physical, cold | Apprentice Tri-Moon Astrolabe, Black leather gloves, Black vest of strength (24 total) |
| 15 | **Ironwood Boundary Warden** (`vb_ironwood_warden`) | `construct` | `party` | `engaged` | 70,500 | 3,600 | V: fire, acid; R: physical, lightning | Advisor's ring, Black dagger, Black obsidian ring (26 total) |

### Gossamer Swamp (`gossamer_swamp`, L12 to L18, 12 mobs, 31,500 to 109,000 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 12 | **Gossamer Bog-Weaver** (`gs_silk_weaver`) | `beast` | `solo` | `none` | 31,500 | 1,650 | V: fire; R: poison | Beholder eyestalk, Boots of the cheetah lord, Brown boots (23 total) |
| 13 | **Vitriol Mire-Slime** (`gs_mire_ooze`) | `aberration` | `solo` | `none` | 38,000 | 1,950 | V: cold, lightning; R: acid, poison | Carebear smiley pendant, Cloudy grey healing potion, Crystal triangle (15 total) |
| 13 | **Peat-Preserved Husk** (`gs_peat_husk`) | `undead` | `solo` | `none` | 38,000 | 1,950 | V: fire, holy; R: poison, cold | Black scalemail tunic, Blue monk's belt, Chainmail of the dryads (21 total) |
| 14 | **Silt-Mist Elemental** (`gs_reed_elemental`) | `elemental` | `solo` | `none` | 45,500 | 2,200 | V: fire, lightning; R: cold, poison | Armshields of wisdom, Black armband of kinjo, Ceremonial armbands of mitra (18 total) |
| 15 | **Mire-Choir Acolyte** (`gs_fen_cultist`) | `humanoid` | `solo` | `engaged` | 53,500 | 2,550 | V: physical, holy; R: poison, psionic | Amber Honey Amulet, Amulet of intelligence, Cow hide leggings (18 total) |
| 15 | **Bile-Tongue Quasit** (`gs_swamp_imp`) | `demon` | `solo` | `engaged` | 53,500 | 2,550 | V: holy, cold; R: poison, fire | Bannerman horn, Clear dark red potion, Cloudy brown potion of int (16 total) |
| 16 | **Mire-Scale Wyvern** (`gs_bog_drake`) | `dragon` | `duo` | `engaged` | 72,000 | 3,400 | V: lightning, cold; R: acid, poison | Acrobat's throwing knife, Black bastard sword, Bloody iron sword (25 total) |
| 16 | **Wicker-Bone Effigy** (`gs_wicker_colossus`) | `construct` | `duo` | `engaged` | 72,000 | 3,400 | V: fire, acid; R: physical, psionic | Amulet of wisdom, Anubian deathmask, Azarian battle shield (19 total) |
| 17 | **Drowned Toll-Reaver** (`gs_drowned_reaver`) | `undead` | `duo` | `engaged` | 83,000 | 3,800 | V: holy, fire; R: cold, physical | Banner of the red branch, Black belt of kraag, Black codpiece (25 total) |
| 17 | **Gossamer Lantern-Hag** (`gs_lantern_hag`) | `humanoid` | `duo` | `engaged` | 83,000 | 3,800 | V: physical, fire; R: psionic, poison | Black captain's cape, Black stole of a mitra priest, Brown cloak of the owl (19 total) |
| 18 | **Silt-Crown Hydra** (`gs_fen_sovereign`) | `dragon` | `party` | `sealed` | 109,000 | 5,100 | V: fire, lightning; R: acid, poison, cold | Adept's shirt of the gorilla, Amber Moth Pendant, Amulet of dexterity (25 total) |
| 18 | **Abyssal Leech-Matriarch** (`gs_leech_matriarch`) | `aberration` | `party` | `engaged` | 109,000 | 5,100 | V: fire, lightning; R: acid, poison | Armband of the outcast, Armshield of the pech, Black cloth leggings (25 total) |

### Ashfall Citadel (`ashfall_citadel`, L15 to L23, 16 mobs, 53,500 to 229,500 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 15 | **Cinder-Cloister Acolyte** (`ac_cinder_acolyte`) | `humanoid` | `solo` | `engaged` | 53,500 | 2,550 | V: cold, physical; R: fire, holy | Acolytes gloves of the monkey, Brown stole of a mitra priest, Cloak made of spiders hide (18 total) |
| 15 | **Slag-Jawed Mastiff** (`ac_slag_hound`) | `beast` | `solo` | `engaged` | 53,500 | 2,550 | V: cold, acid; R: fire | Big green shoes, Black boots of dexterity, Blood red sandals (25 total) |
| 16 | **Charred Basalt Legionary** (`ac_charred_legionary`) | `undead` | `solo` | `engaged` | 62,500 | 2,850 | V: holy, cold; R: fire, poison | Battered helm, Black gloves of sight, Black monk's shield (25 total) |
| 16 | **Crucible Spark-Wraith** (`ac_ember_sprite`) | `elemental` | `solo` | `engaged` | 62,500 | 2,850 | V: cold; R: fire, physical | Bomb, Bramwell's Fleece-Lined Charm, Clear purple healing potion (17 total) |
| 17 | **Bellows-Lung Automaton** (`ac_bellows_golem`) | `construct` | `solo` | `engaged` | 72,000 | 3,200 | V: lightning, acid; R: fire, physical | Beaver fur, Belt of shielding, Black leather belt (24 total) |
| 17 | **Brimstone Chain-Imp** (`ac_brimstone_fiend`) | `demon` | `solo` | `engaged` | 72,000 | 3,200 | V: cold, holy; R: fire, poison | Bronze Bell Amulet, Claddah mind ring, Cool blue ring of wisdom (17 total) |
| 18 | **Crucible Pyromancer** (`ac_ash_warlock`) | `humanoid` | `duo` | `engaged` | 95,000 | 4,250 | V: cold, psionic; R: fire | Black sock, Blue silk leggings, Cloak of hearts (19 total) |
| 18 | **Basalt Crag-Drake** (`ac_magma_drake`) | `dragon` | `duo` | `engaged` | 95,000 | 4,250 | V: cold, lightning; R: fire | Ancient typewriter, Black handled dagger, Blazing red razor-edged sword (24 total) |
| 19 | **Vitreous Slag-Horror** (`ac_cinder_horror`) | `aberration` | `duo` | `engaged` | 108,000 | 4,700 | V: cold, holy; R: fire, psionic | Ahlfors elixir of the demon, Bottle of sparkling blue potion, Cloudy dark green potion of spr (18 total) |
| 19 | **Slag-Hammer Reaver** (`ac_forge_reaver`) | `humanoid` | `duo` | `engaged` | 108,000 | 4,700 | V: cold, psionic; R: fire, physical | (acrobat), Axe of king ahmose, Black sword (25 total) |
| 20 | **Crucible Flame-Myrmidon** (`ac_inferno_myrmidon`) | `elemental` | `duo` | `engaged` | 122,000 | 5,200 | V: cold; R: fire, lightning | Ancient stone armband, Blight-Ward Ring, Clean glowing glove (17 total) |
| 20 | **Pyre-Crowned Revenant** (`ac_pyre_revenant`) | `undead` | `duo` | `engaged` | 122,000 | 5,200 | V: holy, cold; R: fire, physical | 3-headed snake whip, Ash-Shaft Partisan, Bastard sword (24 total) |
| 21 | **High Cinder-Confessor** (`ac_ash_archpriest`) | `humanoid` | `party` | `engaged` | 157,500 | 6,850 | V: cold, physical; R: fire, holy | Azarian combat boots, Black hide boots, Bloodied boot (16 total) |
| 21 | **Obsidian Bell-Warden** (`ac_obsidian_warden`) | `construct` | `party` | `engaged` | 157,500 | 6,850 | V: acid, lightning; R: fire, physical | Bronzed shield, Chainmail, Clean white apron (21 total) |
| 22 | **Brimstone Pit-Overseer** (`ac_brimstone_baron`) | `demon` | `party` | `sealed` | 176,000 | 7,500 | V: cold, holy; R: fire, physical | Blue wooden staff, Clover syckle, Crimson oak staff (18 total) |
| 23 | **Ashfall Crucible Wyrm** (`ac_crucible_wyrm`) | `dragon` | `raid_guardian` | `sealed` | 229,500 | 10,100 | V: cold, lightning; R: fire, physical | 4-headed snake whip, Amber Seal of the Marsh, Ancient cloth ring (22 total) |

### The Drowned Reliquary (`drowned_reliquary`, L18 to L26, 16 mobs, 82,500 to 307,000 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 18 | **Reliquary Shell-Crusher** (`dr_barnacle_crab`) | `beast` | `solo` | `engaged` | 82,500 | 3,600 | V: lightning, acid; R: cold, physical | Banded Oak Heater, Black shirt of strength, Brown breastplate of epr (23 total) |
| 18 | **Brine-Bloated Cantor** (`dr_brine_corpse`) | `undead` | `solo` | `engaged` | 82,500 | 3,600 | V: fire, holy; R: cold, poison | Acolyte's boots of the owl, African swallow cloak, Brown leather sandals (18 total) |
| 19 | **Reef-Stone Reliquary Guard** (`dr_coral_golem`) | `construct` | `solo` | `engaged` | 94,000 | 4,000 | V: acid, lightning; R: cold, physical | Bantricks headband, Black leather mask, Black steel helm (23 total) |
| 19 | **Undertow Brine-Elemental** (`dr_tide_wraith`) | `elemental` | `solo` | `engaged` | 94,000 | 4,000 | V: lightning, fire; R: cold, physical | Claddah heart ring, Ring of Underwater Action, Firey red ring of dexterity (16 total) |
| 20 | **Psionic Deep-Nautilus** (`dr_abyssal_nautilus`) | `aberration` | `solo` | `engaged` | 106,000 | 4,400 | V: lightning, fire; R: psionic, cold | Ancient book, Berserker guild relocator, Black dragon scale (17 total) |
| 20 | **Sunken-Nave Buccaneer** (`dr_sunken_corsair`) | `humanoid` | `solo` | `engaged` | 106,000 | 4,400 | V: lightning, psionic; R: cold, poison | Adamantium long sword, Bardsword, Black dagger of the demon (24 total) |
| 21 | **Drowned-Oath Imp** (`dr_kelp_fiend`) | `demon` | `duo` | `engaged` | 137,000 | 5,700 | V: holy, lightning; R: cold, fire | Awesome bracer of stralic, Cracked leather bracer, Fabulous vambrace of stralic (15 total) |
| 21 | **Trench-Scale Sea Drake** (`dr_sea_drake`) | `dragon` | `duo` | `engaged` | 137,000 | 5,700 | V: lightning, fire; R: cold, acid | Ash's gauntlet, Black gloves of the bear, Black leggings of the bear (24 total) |
| 22 | **Brine-Silk Tidecaller** (`dr_deep_chanter`) | `humanoid` | `duo` | `engaged` | 153,000 | 6,250 | V: lightning, physical; R: cold, psionic | Black boots, Cape of darkness, Cloak of the forest (16 total) |
| 22 | **Tide-Blessed Ossuary Priest** (`dr_ossuary_priest`) | `undead` | `duo` | `engaged` | 153,000 | 6,250 | V: holy, fire; R: cold, psionic | Amulet of subservience, Broken finger of the zombie, Cloak of reflections (15 total) |
| 23 | **Oath-Drowned Templar** (`dr_drowned_paladin`) | `undead` | `duo` | `engaged` | 170,000 | 6,800 | V: holy, lightning; R: cold, physical | Acid demons spiked club, Big club, Bloodletter (22 total) |
| 23 | **Reliquary Tentacle-Spawn** (`dr_kraken_spawn`) | `aberration` | `duo` | `engaged` | 170,000 | 6,800 | V: lightning, fire; R: cold, acid | Blue potion, Clear red potion of str, Dragon blood mana potion (16 total) |
| 24 | **Reliquary Bell-Automaton** (`dr_bronze_diver`) | `construct` | `party` | `engaged` | 216,000 | 8,900 | V: lightning, acid; R: cold, physical | Amon's helmet, Blackened leather mask, Blood soaked mask (20 total) |
| 24 | **Abyssal Vortex Spirit** (`dr_maelstrom_spirit`) | `elemental` | `party` | `engaged` | 216,000 | 8,900 | V: lightning; R: cold, physical | Cloak of the crusader, a watchman's woven grey cloak, Demented amulet (14 total) |
| 25 | **Drowned-Crown Demoness** (`dr_abyssal_siren`) | `demon` | `party` | `sealed` | 238,500 | 9,600 | V: holy, lightning; R: cold, psionic | Amethyst encrusted ring, Azarian officer's insignia, Blue velvet boot (15 total) |
| 26 | **Reliquary Leviathan-Wyrm** (`dr_leviathan_brood`) | `dragon` | `raid_guardian` | `sealed` | 307,000 | 12,750 | V: lightning, fire; R: cold, acid, physical | (abjurer), Amon's demon sword, Amulet of typhoon (24 total) |

### Frostspire Crags (`frostspire_crags`, L22 to L30, 16 mobs, 133,000 to 432,000 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 22 | **Rime-Bound Draugr** (`fc_frost_draugr`) | `undead` | `solo` | `engaged` | 133,000 | 5,300 | V: fire, holy; R: cold, poison | Ash's sword, Ash's sword, Belt of flesh (23 total) |
| 22 | **Rime-Fang Snow Stalker** (`fc_glacier_stalker`) | `beast` | `solo` | `engaged` | 133,000 | 5,300 | V: fire; R: cold | Archer Horn Bracers, Black iron gauntlet, Blackened leather glove (23 total) |
| 23 | **Sleet-Shard Elemental** (`fc_hail_elemental`) | `elemental` | `solo` | `engaged` | 148,000 | 5,750 | V: fire; R: cold, lightning | Ancient bracelets of power, Black sleeve of pearls, Bracers of mental power (15 total) |
| 23 | **Glacier-Block Sentinel** (`fc_ice_golem`) | `construct` | `solo` | `engaged` | 148,000 | 5,750 | V: fire, acid; R: cold, physical | Bronze battle harness, Dai-shield, Demon skin chest plate (21 total) |
| 24 | **Frostspire Clan Reaver** (`fc_crag_reaver`) | `humanoid` | `solo` | `engaged` | 164,000 | 6,250 | V: fire, psionic; R: cold, physical | Avenger axe, Barbed chain whip, Coastal Yew Longbow (22 total) |
| 24 | **Hoarfrost Chill-Fiend** (`fc_rime_imp`) | `demon` | `solo` | `engaged` | 164,000 | 6,250 | V: fire, holy; R: cold, poison | Clear orange endurance potion, Dragon blood healing potion, Endurance potion (15 total) |
| 25 | **Spire-Crest Ice Wyvern** (`fc_white_wyvern`) | `dragon` | `duo` | `engaged` | 207,500 | 8,000 | V: fire, lightning; R: cold | Blackened leather boots, Blob boots, Bloody old boots (21 total) |
| 25 | **Frost-Silk Rune-Seer** (`fc_winter_seer`) | `humanoid` | `duo` | `engaged` | 207,500 | 8,000 | V: fire, physical; R: cold, psionic | Amulet of selinea, Bloody severed foot, Boots of dula-sha (15 total) |
| 26 | **Rime-Throne Huskarl** (`fc_frozen_jarl`) | `undead` | `duo` | `engaged` | 228,000 | 8,600 | V: fire, holy; R: cold, physical | Beak of a roc, Black mask, Cured Wyvern Hood (19 total) |
| 26 | **Permafrost Mind-Spore** (`fc_glacier_eye`) | `aberration` | `duo` | `engaged` | 228,000 | 8,600 | V: fire, holy; R: cold, psionic | Azarian insect helmet, Bloody skullcap, Dragon hide headband (13 total) |
| 27 | **Spire-Gale Archon** (`fc_blizzard_archon`) | `elemental` | `duo` | `engaged` | 249,500 | 9,250 | V: fire; R: cold, lightning, physical | Crimson gloves, Death talisman, Golden amulet (13 total) |
| 27 | **Glacier-Heart Cryomancer** (`fc_cryo_warlock`) | `humanoid` | `duo` | `engaged` | 249,500 | 9,250 | V: fire, physical; R: cold, psionic | Black leather glove, Blob gloves, Energy ball (13 total) |
| 28 | **Rime-Chain Hell-Stalker** (`fc_frost_fiend_lord`) | `demon` | `party` | `engaged` | 312,000 | 11,950 | V: fire, holy; R: cold, physical | Belt of bones, Blackavar Saber, Club of the undead (20 total) |
| 28 | **Frostspire Rune-Colossus** (`fc_runic_colossus`) | `construct` | `party` | `engaged` | 312,000 | 11,950 | V: fire, acid; R: cold, lightning, physical | Breastplate of blending, Damien the protector, Dragon scale shield (19 total) |
| 29 | **Frostspire Bone-Cantor** (`fc_permafrost_lich`) | `undead` | `party` | `sealed` | 339,000 | 12,750 | V: fire, holy; R: cold, psionic | Athol's green robe, Blob cloak, Bronze leg plate (12 total) |
| 30 | **Vaelkryx of the Frostspire** (`fc_rime_dragon`) | `dragon` | `raid_guardian` | `sealed` | 432,000 | 16,800 | V: fire; R: cold, physical, lightning | Adamantium long sword, Amulet of the eye, Azarian plate armor (23 total) |

### Shattered Astral Wastes (`shattered_astral_wastes`, L30 to L38, 16 mobs, 278,500 to 758,000 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 30 | **Unmoored Astral Shade** (`aw_astral_shade`) | `undead` | `solo` | `engaged` | 278,500 | 9,600 | V: holy, fire; R: psionic, cold | Ancient fang necklace, Bat winged cape, Cloak of fortitude (11 total) |
| 30 | **Aether-Phase Hound** (`aw_star_hound`) | `beast` | `solo` | `engaged` | 278,500 | 9,600 | V: physical, acid; R: psionic, lightning | Armbands of mist, Armguards of wood, Boots of lightning (19 total) |
| 31 | **Astrolabe Brass-Warden** (`aw_clockwork_warden`) | `construct` | `solo` | `engaged` | 301,000 | 10,200 | V: acid, lightning; R: psionic, physical | Amon's magic goggles, Ancient robes of the vampire, Bronze griffen hide headband (17 total) |
| 31 | **Prism-Shard Elemental** (`aw_prism_elemental`) | `elemental` | `solo` | `engaged` | 301,000 | 10,200 | V: physical, acid; R: lightning, psionic | Chrome mayan ring, Dark amulet of the conjurer, Dragon scale ring (10 total) |
| 32 | **Gaze-Spinner Aberrant** (`aw_rift_stalker`) | `aberration` | `solo` | `engaged` | 325,000 | 10,850 | V: physical, fire; R: psionic, lightning | Athol's emerald star, Bent glasses, Gold and turq ibis bird mask (12 total) |
| 32 | **Astral-Silk Wayfarer** (`aw_star_nomad`) | `humanoid` | `solo` | `engaged` | 325,000 | 10,850 | V: physical, poison; R: psionic, cold | Banded leather leggings, Blessed greaves of the dragon, Boots of lavos (17 total) |
| 33 | **Comet-Tail Astral Drake** (`aw_comet_drake`) | `dragon` | `duo` | `engaged` | 402,000 | 13,600 | V: cold, acid; R: lightning, fire | Adamantite scimitar, Bog-Oak Conduit, Dagger of mangore (17 total) |
| 33 | **Quicksilver Rift-Fiend** (`aw_void_imp`) | `demon` | `duo` | `engaged` | 402,000 | 13,600 | V: holy, cold; R: lightning, psionic | Dark ring of Nosferatu, Golden ring of ce'noba, Grey cloth sleeves (10 total) |
| 34 | **Astral Thought-Siphon** (`aw_mind_flayer`) | `aberration` | `duo` | `engaged` | 431,500 | 14,400 | V: physical, fire; R: psionic | Blue scaled cape, Cloak of solan, Dragon tooth pendant (11 total) |
| 34 | **Star-Choir Hierophant** (`aw_star_cantor`) | `humanoid` | `duo` | `engaged` | 431,500 | 14,400 | V: physical, poison; R: holy, psionic | Amulet of bones, Azarian winged cloak, Clown's flower (12 total) |
| 35 | **Aether-Lattice Archon** (`aw_aether_archon`) | `elemental` | `duo` | `engaged` | 462,500 | 15,250 | V: physical; R: lightning, psionic, fire | Emerald Fern Brooch, Gangreal's black locket, Necklace of the resistance (8 total) |
| 35 | **Fractured Chrono-Knight** (`aw_chrono_knight`) | `undead` | `duo` | `engaged` | 462,500 | 15,250 | V: holy, fire; R: physical, psionic | Backbiter, Bloody hammer of astoroth, Demon slicer (16 total) |
| 36 | **Shattered Orrery Golem** (`aw_orrery_titan`) | `construct` | `party` | `engaged` | 567,500 | 19,350 | V: acid, lightning; R: physical, psionic | Amon's demon armor, Black scarf of blindness, Bulzarath (14 total) |
| 36 | **Astral Mirror-Demon** (`aw_rift_temptress`) | `demon` | `party` | `engaged` | 567,500 | 19,350 | V: holy, physical; R: psionic, fire | Cloak of substance, Geoffrey's black cloak, Long red robes (9 total) |
| 37 | **Shattered-Eye Tyrant** (`aw_void_beholder`) | `aberration` | `party` | `sealed` | 606,000 | 20,400 | V: physical, holy; R: psionic, lightning | Garnet Spark Ring, Grey turban, Grand Renewal Charm (7 total) |
| 38 | **Solyndris the Star-Shattered** (`aw_astral_dragon`) | `dragon` | `raid_guardian` | `sealed` | 758,000 | 26,450 | V: cold, acid; R: lightning, psionic, fire | Amulet of magnification, Blood red widowmaker, Blue handled dagger (20 total) |

### Blackspire Abyss (`blackspire_abyss`, L36 to L44, 16 mobs, 430,000 to 1,074,500 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 36 | **Blackspire Grave-Guard** (`ba_crypt_sentinel`) | `undead` | `solo` | `engaged` | 430,000 | 13,600 | V: holy, fire; R: cold, physical | Baron's battlesuit, Bronze chain mail, Diadem of sat-hathor-yunet (14 total) |
| 36 | **Umbral Spire-Stalker** (`ba_shadow_panther`) | `beast` | `solo` | `engaged` | 430,000 | 13,600 | V: holy, fire; R: cold, poison | Black iron gauntlet, Boots of the night, Velvet glove (14 total) |
| 37 | **Blackspire Iron-Jack** (`ba_basalt_automaton`) | `construct` | `solo` | `engaged` | 459,000 | 14,350 | V: lightning, acid; R: physical, fire | Azarian command belt, Crystal belt, Cutlass of the ne'tal (15 total) |
| 37 | **Cinder-Winged Malice** (`ba_dread_imp`) | `demon` | `solo` | `engaged` | 459,000 | 14,350 | V: holy, cold; R: fire, poison | Cloth sleeve, Ghazi's armguard, Ghazi's vambrace (8 total) |
| 38 | **Abyssal Soot-Elemental** (`ba_ash_wraith`) | `elemental` | `solo` | `engaged` | 489,000 | 15,100 | V: holy, cold; R: fire, poison | Bandolier of strandard-bearer, Cracked leather cloak, Green necklace of gaia (8 total) |
| 38 | **Blackspire Sanguine Adept** (`ba_blood_cultist`) | `humanoid` | `solo` | `engaged` | 489,000 | 15,100 | V: holy, physical; R: psionic, poison | Boots of the demon, Elemental band, Golden leg plate (8 total) |
| 39 | **Spire-Well Mind-Worm** (`ba_abyssal_leech`) | `aberration` | `duo` | `engaged` | 598,000 | 18,750 | V: fire, holy; R: psionic, acid | Amulet of seduction, Crown of white onyx, Demonic headband (10 total) |
| 39 | **Blackspire Dusk-Drake** (`ba_shadow_drake`) | `dragon` | `duo` | `engaged` | 598,000 | 18,750 | V: holy, lightning; R: fire, cold | Blue velvet glove w/ sequins, Boots of whispering, Darkgreen paw (13 total) |
| 40 | **Barbed Chain-Kyton** (`ba_chain_devil`) | `demon` | `duo` | `engaged` | 635,500 | 19,700 | V: holy, cold; R: fire, physical | Ancient buckle, Belt of the trainer, Cobalt girdle (13 total) |
| 40 | **Blackspire Dread-Knight** (`ba_death_knight`) | `undead` | `duo` | `engaged` | 635,500 | 19,700 | V: holy, fire; R: cold, physical | Barons sword, Black throwing dagger, Black throwing dagger (13 total) |
| 41 | **Abyssal Vespers-Priest** (`ba_dark_cantor`) | `humanoid` | `duo` | `engaged` | 674,000 | 20,650 | V: holy, physical; R: psionic, cold | Boot of prayers, Boot of the cleric, Golden locket (8 total) |
| 41 | **Spire-Core Obsidian Golem** (`ba_obsidian_golem`) | `construct` | `duo` | `engaged` | 674,000 | 20,650 | V: acid, lightning; R: fire, physical, psionic | Black leather shirt, Breastplate of wailing souls, Eye of the beholder (11 total) |
| 42 | **Blackspire Cinder-Archon** (`ba_hellfire_archon`) | `elemental` | `party` | `engaged` | 819,000 | 26,000 | V: cold, holy; R: fire, lightning | Emerald ring of shielding, Glove of life, Glove of the holy (8 total) |
| 42 | **Chasm Soul-Harvester** (`ba_void_harvester`) | `aberration` | `party` | `engaged` | 819,000 | 26,000 | V: holy, fire; R: psionic, cold | Black leather coat, Black tophat, Claddah ring (7 total) |
| 43 | **Malgrath the Spire-Warden** (`ba_pit_commander`) | `demon` | `party` | `sealed` | 866,500 | 27,200 | V: holy, cold; R: fire, physical | Ancient cave wyvern's horn, Aquilonian throwing knife, Bone handled longsword (11 total) |
| 44 | **Nyxaroth of the Blackspire** (`ba_abyssal_wyrm`) | `dragon` | `raid_guardian` | `sealed` | 1,074,500 | 35,050 | V: holy, lightning; R: fire, cold, physical | Ancient cave wyvern's tooth, Axe of execution, Bone dagger (16 total) |

### Crown of the Storm Titans (`storm_titan_crown`, L42 to L50, 16 mobs, 620,500 to 1,456,500 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 42 | **Tempest-Struck Revenant** (`st_gale_revenant`) | `undead` | `solo` | `engaged` | 620,500 | 18,300 | V: holy, fire; R: lightning, cold | Ancient axe of the vikings, Black dagger stained w/ blood, Blade of burning (11 total) |
| 42 | **Storm-Crest Thunder Roc** (`st_thunder_roc`) | `beast` | `solo` | `engaged` | 620,500 | 18,300 | V: cold, poison; R: lightning, physical | Black combat boots, Black leather boots, Boots of the beast (11 total) |
| 43 | **Titan-Forge Bronze Guard** (`st_bronze_titan_guard`) | `construct` | `solo` | `engaged` | 656,500 | 19,150 | V: acid, fire; R: lightning, physical | Bone and scale mail armor, Cobalt breastplate, Dark green scale (9 total) |
| 43 | **Fulmination Arc-Spirit** (`st_spark_elemental`) | `elemental` | `solo` | `engaged` | 656,500 | 19,150 | V: acid, physical; R: lightning | Armguards of the copycat, Bleached out bracelet, Chromatic chameleon chlamys (7 total) |
| 44 | **Crown-Peak Stormcaller** (`st_storm_caller`) | `humanoid` | `solo` | `engaged` | 693,000 | 20,000 | V: acid, physical; R: lightning, cold | Boots of flight, Emerald shin guard, Golden ring of the warden (6 total) |
| 44 | **Squall-Born Storm Fiend** (`st_tempest_fiend`) | `demon` | `solo` | `engaged` | 693,000 | 20,000 | V: holy, cold; R: lightning, fire | Glove of death, Gloves of the blackguard, Green glove (7 total) |
| 45 | **Cyclone Mind-Vortex** (`st_aether_eye`) | `aberration` | `duo` | `engaged` | 841,000 | 24,650 | V: fire, physical; R: lightning, psionic | Cursed diadem of curses, Headband of dion warwick, The Salt-Wife's Storm Lantern (6 total) |
| 45 | **Tempest-Scale Sky Drake** (`st_cloud_drake`) | `dragon` | `duo` | `engaged` | 841,000 | 24,650 | V: cold, acid; R: lightning | Alchemist Asbestos Gloves, Blackened leather pants, Glowing goat-skin chap (10 total) |
| 46 | **Tempest-Choir Oracle** (`st_thunder_oracle`) | `humanoid` | `duo` | `engaged` | 886,000 | 25,750 | V: poison, physical; R: lightning, holy | Amulet of shihuang, Necklace of the gods, Small onyx cross (5 total) |
| 46 | **Storm-Oath Giantkin** (`st_titan_berserker`) | `humanoid` | `duo` | `engaged` | 886,000 | 25,750 | V: psionic, poison; R: lightning, physical | 5-headed snake whip, Burning sword of white flames, Crag-Splitter Greataxe (12 total) |
| 47 | **Fulgurite Glass-Colossus** (`st_fulgurite_colossus`) | `construct` | `duo` | `engaged` | 932,500 | 26,800 | V: acid, physical; R: lightning, fire | Ancient wrappings, Byzantine mask, Horns of ykhel (7 total) |
| 47 | **Crown-Spire Fulminant Lich** (`st_storm_lich`) | `undead` | `duo` | `engaged` | 932,500 | 26,800 | V: holy, fire; R: lightning, cold | Bone rod, Green gloves of the forest, Leg bone (5 total) |
| 48 | **Eye-of-the-Gale Sovereign** (`st_maelstrom_lord`) | `elemental` | `party` | `engaged` | 1,125,500 | 33,600 | V: acid, cold; R: lightning, physical | Obsidian Ward Locket, Ruby ring of weakening, Silver Moon Shawl (4 total) |
| 48 | **Vorthak the Thunder-Reaver** (`st_sky_demon_baron`) | `demon` | `party` | `engaged` | 1,125,500 | 33,600 | V: holy, cold; R: lightning, fire | 5-headed snake whip, Crag-Hawk Composite, Frost pike (10 total) |
| 49 | **Aurelion the Crown-Warden** (`st_titan_warden`) | `construct` | `party` | `sealed` | 1,182,000 | 34,950 | V: acid, fire; R: lightning, physical, psionic | Cosmologist Star Robe, Iron-Bound Ledger of the Harbor Mint, Mithril suit of dragon slayer (6 total) |
| 50 | **Kaelthoryx the Sky-Breaker** (`st_storm_dragon`) | `dragon` | `raid_guardian` | `sealed` | 1,456,500 | 44,800 | V: cold, acid; R: lightning, physical | Arenjun throwing knife, Barbed bastard sword, Druid's staff (12 total) |

### Infernal Depths of Hell (`hell_depths`, L52 to L66, 12 mobs, 977,500 to 1,920,000 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 52 | **Brimstone Pack-Alpha** (`hd_hellhound_alpha`) | `beast` | `solo` | `sealed` | 977,500 | 28,250 | V: cold, holy; R: fire | Cobalt armbands, Runed mithril armbands, Scaled armguards (10 total) |
| 53 | **Cinder-Oath Centurion** (`hd_damned_centurion`) | `undead` | `solo` | `sealed` | 996,000 | 29,550 | V: holy, cold; R: fire, physical | Mask of the warlock, Prismatic shield, Spiked dragon tooth mask (4 total) |
| 55 | **Sulfur-Vent Elemental** (`hd_sulfur_archon`) | `elemental` | `solo` | `sealed` | 1,033,500 | 32,150 | V: cold; R: fire, poison | Grey fingerless glove, Silver Compass Charm, Quartz Tide Loop (4 total) |
| 56 | **Torment-Cage Construct** (`hd_iron_maiden_golem`) | `construct` | `duo` | `sealed` | 1,210,000 | 39,500 | V: acid, lightning; R: fire, physical | Gannondorf's leather belt, Hagnals belt of fighting, Runed mithril buckle (7 total) |
| 58 | **Cinder-Silk Diabolist** (`hd_diabolist`) | `humanoid` | `duo` | `sealed` | 1,252,500 | 42,600 | V: holy, cold; R: fire, psionic | Quartz Tide Loop, Blackened Plate Shins, Silver Moon Shawl (4 total) |
| 59 | **Flesh-Loom Aberration** (`hd_pain_weaver`) | `aberration` | `duo` | `sealed` | 1,274,000 | 44,150 | V: holy, cold; R: fire, psionic | Mask of the warlock, Silver Compass Charm, Circlet of brutality (4 total) |
| 60 | **Ash-Whip Pit Lieutenant** (`hd_balor_lieutenant`) | `demon` | `duo` | `sealed` | 1,295,500 | 45,700 | V: holy, cold; R: fire, lightning | Lucifer's blade, Tarantian diplomatic dagger, Tar-Wrapped Bowstave (4 total) |
| 61 | **Brimstone Litany-Priest** (`hd_hell_cantor`) | `humanoid` | `duo` | `sealed` | 1,317,000 | 47,250 | V: holy, cold; R: fire, psionic | Whalus cloak, Witch's stocking, Silver Compass Charm (4 total) |
| 62 | **Caldera Hell-Drake** (`hd_magma_wyrm`) | `dragon` | `party` | `sealed` | 1,536,500 | 58,750 | V: cold, holy; R: fire, physical | Titanium axe, White sword, Tar-Wrapped Bowstave (4 total) |
| 63 | **Ashen-Crown Archlich** (`hd_dread_archlich`) | `undead` | `party` | `sealed` | 1,561,000 | 60,600 | V: holy, cold; R: fire, psionic | Ring of the sea-witch, White gold ring of shen seng, Necklace of evil (4 total) |
| 65 | **Hell-Forge Juggernaut** (`hd_infernal_juggernaut`) | `construct` | `party` | `sealed` | 1,610,500 | 64,350 | V: acid, cold; R: fire, physical, lightning | Circlet of brutality, Gold & amber shenseng glasses, Golden helmet (5 total) |
| 66 | **Azramor of the Sulfur Gate** (`hd_archfiend_warden`) | `demon` | `raid_guardian` | `sealed` | 1,920,000 | 81,550 | V: holy, cold; R: fire, physical, lightning | Dragon ring, Lethe's bramble, Necklace of evil (8 total) |

### Sunken Sanctum (`sunken_sanctum`, L64 to L79, 12 mobs, 1,201,500 to 2,296,000 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 64 | **Catacomb Pale-Stalker** (`ss_crypt_stalker`) | `beast` | `solo` | `sealed` | 1,201,500 | 44,000 | V: fire, holy; R: cold, poison | Chainlink leggings, Ezmerelda's glove, Han denih andsken (6 total) |
| 66 | **Gilded Sanctum-Wight** (`ss_sanctum_wight`) | `undead` | `solo` | `sealed` | 1,238,500 | 46,600 | V: holy, fire; R: cold, physical | Oakheart's Living Longbow, Spiked mace, Pitted Iron Scepter (4 total) |
| 67 | **Sanctum Grave-Mist** (`ss_ectoplasm_tide`) | `elemental` | `solo` | `sealed` | 1,257,500 | 47,950 | V: holy, fire; R: cold, poison | Necklace of evil, Ring of agility, Flawless amulet of stralic (4 total) |
| 69 | **Weeping Marble Automaton** (`ss_marble_seraph`) | `construct` | `duo` | `sealed` | 1,489,000 | 59,650 | V: acid, lightning; R: holy, physical | Flawless amulet of stralic, Robe of the shen seng, Scarab of life (4 total) |
| 70 | **Sanctum Silk-Cantor** (`ss_ossuary_mystic`) | `humanoid` | `duo` | `sealed` | 1,510,500 | 61,200 | V: fire, physical; R: holy, psionic | Blackmon's midnight boots, Bone leg plate, Golden lace boots (9 total) |
| 72 | **Catacomb Mind-Leech** (`ss_deep_gazer`) | `aberration` | `duo` | `sealed` | 1,553,500 | 64,300 | V: fire, holy; R: psionic, acid | Carved bone ring, Cursed visor of seeing, Legendary Focus Crystal (7 total) |
| 73 | **Sunken Ossuary Dracolich** (`ss_bone_dragon`) | `dragon` | `duo` | `sealed` | 1,574,500 | 65,850 | V: holy, fire; R: cold, physical | Black bplate of morpheus, Blackavar Greathelm, Colosa mask (10 total) |
| 74 | **Crypt-Gate Shadow Demon** (`ss_shadow_fiend`) | `demon` | `duo` | `sealed` | 1,596,000 | 67,400 | V: holy, lightning; R: cold, psionic | Arctic sleeve, Blackmon's armguard, Blue satin sleeve (13 total) |
| 76 | **Vespera the Vault-Weaver** (`ss_arch_necromancer`) | `humanoid` | `party` | `sealed` | 1,881,500 | 84,850 | V: holy, physical; R: cold, psionic | Amulet of ultravision, Blue dragon skin boot, Chrysoberyl encrusted boot (11 total) |
| 77 | **Sanctum Bronze-Colossus** (`ss_reliquary_titan`) | `construct` | `party` | `sealed` | 1,906,000 | 86,700 | V: acid, lightning; R: physical, holy | Belt of mourning, Black girdle of zapakelethe, Dark red dragon hide bplate (11 total) |
| 78 | **Sovereign of the Sunken Choir** (`ss_wraith_king`) | `undead` | `party` | `sealed` | 1,930,500 | 88,550 | V: holy, fire; R: cold, psionic, physical | Blackmon's black staff, Cape of sand, Cross of darkness (11 total) |
| 79 | **Morgulath the Vault-Breaker** (`ss_catacomb_wyrm`) | `dragon` | `raid_guardian` | `sealed` | 2,296,000 | 111,450 | V: holy, lightning; R: cold, acid, physical | Amulet of dessication, Amulet of energy, Blackavar Full Breastplate (15 total) |

### The Obsidian Rift (`obsidian_rift`, L80 to L150, 20 mobs, 1,500,000 to 5,223,000 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 80 | **Rift-Glass Fang-Hound** (`or_glass_stalker`) | `beast` | `solo` | `sealed` | 1,500,000 | 65,000 | V: cold, acid; R: fire, physical | Armband of the shen seng, Asoloc's boots, Black leather gloves (16 total) |
| 84 | **Rift-Burnt Oathbreaker** (`or_cinder_revenant`) | `undead` | `solo` | `sealed` | 1,551,000 | 66,300 | V: holy, cold; R: fire, poison | Blood covered tunic, Crimson Moon Spire Staff, Crimson-Steel Francisca (13 total) |
| 88 | **Glass-Vein Magma Spirit** (`or_magma_weaver`) | `elemental` | `solo` | `sealed` | 1,621,500 | 68,650 | V: cold; R: fire, lightning | Black leather bracer, Black mithril vambrace, Blackmon's red gold ring (11 total) |
| 92 | **Rift-Gate Basalt Titan** (`or_basalt_sentinel`) | `construct` | `solo` | `sealed` | 1,702,500 | 71,650 | V: acid, lightning; R: fire, physical | Barbed shield, Blackavar Bulwark, Chromatic breastplate (9 total) |
| 96 | **Obsidian-Silk Arch-Pyromancer** (`or_rift_pyromancer`) | `humanoid` | `duo` | `sealed` | 2,060,000 | 88,700 | V: cold, psionic; R: fire | Belt of the wind, Blackmon's cloak, Cloak of the magi (12 total) |
| 100 | **Rift-Chasm Brimstone Fiend** (`or_slag_fiend`) | `demon` | `duo` | `sealed` | 2,168,500 | 93,400 | V: holy, cold; R: fire, physical | Amulet of destruction, Blue fuzzy mitten, Crimson Ember Talisman (14 total) |
| 104 | **Obsidian Prism-Gazer** (`or_vitreous_eye`) | `aberration` | `duo` | `sealed` | 2,283,000 | 98,550 | V: cold, holy; R: fire, psionic | Akubra of the ranger, Amulet of shadows, Cursed mask of the linguist (12 total) |
| 108 | **Cinder-Winged Rift Drake** (`or_rift_wyvern`) | `dragon` | `duo` | `sealed` | 2,402,500 | 104,200 | V: cold, lightning; R: fire, physical | Boots of nature, Dragonscale boots, Shen seng's snake slippers (4 total) |
| 112 | **Rift-Flame Hierophant** (`or_ember_hierophant`) | `humanoid` | `duo` | `sealed` | 2,527,000 | 110,200 | V: cold, physical; R: fire, holy | Amulet of skjarl, Dark red choker, Holy staff (8 total) |
| 116 | **Obsidian-Crown Dreadlord** (`or_ash_dreadlord`) | `undead` | `duo` | `sealed` | 2,655,000 | 116,550 | V: holy, cold; R: fire, physical | Axe of denial, Bone shank, Decapitator (15 total) |
| 120 | **Caldera Heart-Archon** (`or_caldera_archon`) | `elemental` | `party` | `sealed` | 3,199,500 | 148,350 | V: cold; R: fire, physical, lightning | Velvet collar, Whalus' staff, Amulet of skjarl (4 total) |
| 124 | **Rift-Engine Forge Colossus** (`or_furnace_colossus`) | `construct` | `party` | `sealed` | 3,355,000 | 156,850 | V: acid, lightning; R: fire, physical | Fey-Woven Hood, Breakwater Helm of the Dike Watch, Night-Stride Chausses (7 total) |
| 128 | **Rift-Depth Thought-Melter** (`or_mind_slag`) | `aberration` | `party` | `sealed` | 3,514,000 | 165,700 | V: cold, holy; R: fire, psionic | Moonstone Crescent Band, Fey-Woven Hood, Sunken-Gold Gorget (4 total) |
| 132 | **Glass-Edge Rift Champion** (`or_obsidian_reaver`) | `humanoid` | `party` | `sealed` | 3,677,000 | 174,950 | V: cold, psionic; R: fire, physical | Blood stained axe, Kadavre scalpel, Clapper of the Sunken Bell (6 total) |
| 136 | **Kragzor the Rift-Jailer** (`or_pit_overseer`) | `demon` | `party` | `sealed` | 3,843,000 | 184,550 | V: holy, cold; R: fire, physical | Schizo tooth, Sunken-Gold Gorget, Thunder axe (5 total) |
| 140 | **Shatter-Scale Rift Behemoth** (`or_glass_behemoth`) | `beast` | `party` | `sealed` | 4,012,500 | 194,450 | V: cold, acid; R: fire, physical | Harbor-Oath Cuirass, Seawall Aegis of Captain Halvorsen, Mithril-Rimmed Roundshield (4 total) |
| 143 | **Malcorin the Cinder-Lich** (`or_ash_archlich`) | `undead` | `party` | `sealed` | 4,141,000 | 202,100 | V: holy, cold; R: fire, psionic | Mist-Woven Drape, Dull Black Glass Locket, Blackavar Mist-Tread Boots (4 total) |
| 146 | **Crucible Flame-Sovereign** (`or_magma_seraph`) | `elemental` | `party` | `sealed` | 4,271,500 | 209,950 | V: cold; R: fire, holy, lightning | Mist-Woven Drape, Xnioln's fabled black cloak, Dull Black Glass Locket (4 total) |
| 148 | **Ignis-Vael the Glass-Tyrant** (`or_rift_sovereign`) | `dragon` | `raid_guardian` | `sealed` | 5,119,000 | 265,250 | V: cold, lightning; R: fire, physical | Coral-Tipped Harpoonspear, Deep-Trench Boarding Axe, Whisper-Fang of the Blackavar Guild (6 total) |
| 150 | **The Rift-Heart Monolith** (`or_heart_warden`) | `construct` | `raid_guardian` | `sealed` | 5,223,000 | 271,900 | V: acid, cold; R: fire, physical, psionic | Abyssal Bronze Gladius, Apocalypse staff, Dawnbreaker Shortblade (8 total) |

### The Void-Torn Citadel (`void_citadel`, L150 to L260, 20 mobs, 3,437,000 to 11,851,000 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 152 | **Void-Rift Phase Panther** (`vc_phase_stalker`) | `beast` | `solo` | `sealed` | 3,437,000 | 159,200 | V: holy, fire; R: psionic, cold | Fey-Step Slippers, Blackavar Mist-Tread Boots, Duelist's Silk-Steel Gloves (7 total) |
| 158 | **Void-Hollowed Sentinel** (`vc_hollow_warden`) | `undead` | `solo` | `sealed` | 3,643,000 | 171,050 | V: holy, fire; R: cold, psionic | Cloak of the ages, Deathen shield, Golden tipped wings (8 total) |
| 164 | **Null-Aether Elemental** (`vc_rift_spark`) | `elemental` | `solo` | `sealed` | 3,852,500 | 183,350 | V: physical, holy; R: psionic, lightning | Abraxas's earring, Crimson Ruby Knuckle Ring, Ear stud (6 total) |
| 170 | **Void-Bound Brass Sentinel** (`vc_obsidian_automaton`) | `construct` | `solo` | `sealed` | 4,066,000 | 196,100 | V: acid, lightning; R: psionic, physical | Adamantium tailspike of lizard king, Armor of despair, Dark glowing vest (13 total) |
| 176 | **Citadel Void-Silk Savant** (`vc_void_savant`) | `humanoid` | `duo` | `sealed` | 4,926,000 | 246,900 | V: physical, holy; R: psionic, cold | Cloak of ashes, Coral-Plated Greaves, Dark cloak of nosferatu (15 total) |
| 182 | **Null-Tongue Rift Demon** (`vc_whisper_fiend`) | `demon` | `duo` | `sealed` | 5,180,000 | 262,850 | V: holy, fire; R: psionic, cold | Amulet of fear, Bloody ring of nosferatu, Coral-Ribbed Vambraces (15 total) |
| 188 | **Citadel Mind-Devourer** (`vc_star_eater`) | `aberration` | `duo` | `sealed` | 5,438,500 | 279,300 | V: physical, fire; R: psionic | Abyssal Shell Casque, Amulet of bravery, Blackened leather hood (22 total) |
| 194 | **Null-Scale Void Drake** (`vc_void_wyvern`) | `dragon` | `duo` | `sealed` | 5,700,000 | 296,200 | V: holy, fire; R: psionic, cold | Abyssal Kelp Mantle, Black winged boot, Black winged boot (17 total) |
| 200 | **Eclipse-Choir Prelate** (`vc_eclipse_priest`) | `humanoid` | `duo` | `sealed` | 5,965,500 | 313,500 | V: physical, fire; R: holy, psionic | Abyssal Nautilus Pendant, Amulet of aknetali, Angel's tear (20 total) |
| 206 | **Void-Sworn Dread Templar** (`vc_dread_templar`) | `undead` | `duo` | `sealed` | 6,234,500 | 331,250 | V: holy, fire; R: cold, physical | Abyssal Anchor Hammer, Abyssal Carapace Aegis, Axe of darkness (15 total) |
| 212 | **Entropy-Core Archon** (`vc_entropy_archon`) | `elemental` | `party` | `sealed` | 7,468,500 | 420,450 | V: holy, physical; R: psionic, lightning, cold | Abyssal Pearl Ring, Amethyst glove, Artem's silvery bracer (17 total) |
| 218 | **Citadel Null-Engine** (`vc_null_colossus`) | `construct` | `party` | `sealed` | 7,784,500 | 442,750 | V: acid, lightning; R: psionic, physical | Armored helm of corruption, Astral-Threaded Leggings, Black dragon-bone breastplate (18 total) |
| 224 | **The Many-Eyed Arch-Aberrant** (`vc_gaze_sovereign`) | `aberration` | `party` | `sealed` | 8,104,500 | 465,550 | V: physical, holy; R: psionic, lightning | Abjurean necklace, Black dragon-bone arms, Black snake belt (13 total) |
| 230 | **Saelen the Rift-Cleaver** (`vc_void_blademaster`) | `humanoid` | `party` | `sealed` | 8,427,500 | 488,750 | V: holy, acid; R: psionic, physical | Aether-Spire Pike, Astral Channeler Wraps, Astral-Glass Grandstaff (15 total) |
| 236 | **Xalvor the Void-Marquis** (`vc_abyss_marquis`) | `demon` | `party` | `sealed` | 8,754,000 | 512,450 | V: holy, fire; R: psionic, cold, physical | Bright green dragon spine, Flail of torment, Glistening rod of peia (9 total) |
| 242 | **Citadel Chasm-Hound** (`vc_rift_leviathan`) | `beast` | `party` | `sealed` | 9,084,000 | 536,600 | V: holy, fire; R: psionic, cold | Cargo pants, Dark red shield, Royal Blaze Breastplate (7 total) |
| 248 | **Orvath the Hollow Archlich** (`vc_void_archlich`) | `undead` | `party` | `sealed` | 9,417,000 | 561,150 | V: holy, fire; R: cold, psionic | Green cloak, Prismatic amulet, Frayed Silver Shroud (4 total) |
| 252 | **Null-Light Seraph** (`vc_eclipse_seraph`) | `construct` | `party` | `sealed` | 9,641,000 | 577,800 | V: acid, fire; R: holy, psionic, physical | Gleaming white dragon scale, Holy ankh, Mystical shield (4 total) |
| 256 | **Umbralyx the Rift-Devourer** (`vc_void_dragon`) | `dragon` | `raid_guardian` | `sealed` | 11,585,000 | 732,750 | V: holy, fire; R: psionic, cold, physical | Apocalypse staff, Dimensional bender, Green blade (14 total) |
| 260 | **The Void-Torn Sovereign** (`vc_citadel_monarch`) | `demon` | `raid_guardian` | `sealed` | 11,851,000 | 753,700 | V: holy, lightning; R: psionic, cold, fire | Blue war hammer, Changeable Instrument, Cold black ring (15 total) |

### Throne of Fallen Stars (`fallen_stars`, L260 to L380, 20 mobs, 7,818,500 to 20,457,000 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 264 | **Star-Iron Crag Hound** (`fs_meteor_hound`) | `beast` | `solo` | `sealed` | 7,818,500 | 442,800 | V: cold, acid; R: fire, lightning | Black leather gloves, Brilliant goat-skin chap, Brilliant goat-skin chap (8 total) |
| 270 | **Star-Sworn Revenant** (`fs_fallen_knight`) | `undead` | `solo` | `sealed` | 8,079,000 | 461,150 | V: holy, fire; R: cold, lightning | Crimson Drake Pelisse, Demon skin helm of naraku, Dragon-Scale Tower Shield (9 total) |
| 276 | **Corona Flare-Elemental** (`fs_solar_flare`) | `elemental` | `solo` | `sealed` | 8,342,000 | 479,800 | V: cold; R: fire, holy, lightning | Drake-Tooth Gold Band, Leather armshields of tiamat, Ring of meditation (7 total) |
| 282 | **Astrolabe Star-Golem** (`fs_celestial_warden`) | `construct` | `solo` | `sealed` | 8,607,000 | 498,750 | V: acid, cold; R: lightning, holy, physical | Dragonscale Leg Guards, Enchanted mithril breastplate, Floodcrest War-Plate (6 total) |
| 288 | **Celestial-Silk Starweaver** (`fs_star_weaver`) | `humanoid` | `duo` | `sealed` | 10,205,000 | 611,150 | V: physical, acid; R: lightning, psionic | Baboonskin cloak, Magical leggings of tiamat, Magical woodsman cloak (6 total) |
| 294 | **Corona-Burnt Demon** (`fs_eclipse_fiend`) | `demon` | `duo` | `sealed` | 10,514,500 | 634,150 | V: holy, cold; R: fire, lightning | Dark ring of nosferatu, Shapeshifter's collar, Sovereign Three-Moon Ring (4 total) |
| 300 | **Nebula-Veil Aberration** (`fs_nebula_horror`) | `aberration` | `duo` | `sealed` | 10,826,000 | 657,450 | V: physical, fire; R: psionic, lightning | Black dragon bone staff, Dark plate suit, Ember-Crown of the Last Watch (7 total) |
| 306 | **Comet-Crest Sky Wyrm** (`fs_comet_dragon`) | `dragon` | `duo` | `sealed` | 11,140,000 | 681,050 | V: cold, acid; R: fire, lightning | Wax-Sealed Iron Reliquary, Pair of white wings, Baboonskin cloak (4 total) |
| 312 | **Throne-Choir Arch-Cantor** (`fs_astral_cantor`) | `humanoid` | `duo` | `sealed` | 11,456,000 | 704,900 | V: physical, poison; R: holy, lightning | Tri-Moon Sovereign Medallion, Pair of white wings, Baboonskin cloak (4 total) |
| 318 | **Meteor-Blade Deathlord** (`fs_star_reaver`) | `undead` | `duo` | `sealed` | 11,774,000 | 729,100 | V: holy, fire; R: cold, physical | Kindler of the Summit Bonfire, Lurker's kukri, Star-Iron Citadel Shield (7 total) |
| 324 | **Pulsar-Core Archon** (`fs_pulsar_archon`) | `elemental` | `party` | `sealed` | 13,882,000 | 906,900 | V: cold, acid; R: lightning, fire, holy | Dark ring of nosferatu, Tri-Moon Sovereign Medallion, Wax-Sealed Iron Reliquary (4 total) |
| 330 | **Grand Celestial Colossus** (`fs_orrery_colossus`) | `construct` | `party` | `sealed` | 14,252,000 | 936,700 | V: acid, cold; R: physical, lightning, holy | Legendary focus crystal, Dark plate suit, Valenholm Bastion Plate (4 total) |
| 336 | **Star-Void Leviathan Eye** (`fs_cosmic_gazer`) | `aberration` | `party` | `sealed` | 14,624,500 | 966,850 | V: physical, holy; R: psionic, lightning | Legendary focus crystal, Dark ring of nosferatu, Tri-Moon Sovereign Medallion (4 total) |
| 342 | **Vaelor the Star-Breaker** (`fs_star_general`) | `humanoid` | `party` | `sealed` | 14,999,000 | 997,350 | V: poison, psionic; R: lightning, holy, physical | Dark plate suit, Black dragon bone staff, Wooden broom (4 total) |
| 348 | **Solarius the Scorched Fiend** (`fs_supernova_fiend`) | `demon` | `party` | `sealed` | 15,375,500 | 1,028,200 | V: holy, cold; R: fire, lightning, physical | Dark ring of nosferatu, Black dragon bone staff, Wooden broom (4 total) |
| 354 | **Crater-King Star Behemoth** (`fs_celestial_behemoth`) | `beast` | `party` | `sealed` | 15,754,500 | 1,059,400 | V: cold, acid; R: fire, lightning, physical | Dark plate suit, Valenholm Bastion Plate, Star-Iron Lock Gauntlets (4 total) |
| 360 | **Astromancer-Lich Voryn** (`fs_star_archlich`) | `undead` | `party` | `sealed` | 16,136,000 | 1,090,900 | V: holy, fire; R: cold, psionic, lightning | Dark ring of nosferatu, Tri-Moon Sovereign Medallion, Wax-Sealed Iron Reliquary (4 total) |
| 366 | **The Seventh Star-Warden** (`fs_radiant_warden`) | `construct` | `party` | `sealed` | 16,519,000 | 1,122,750 | V: acid, cold; R: holy, lightning, physical | Dark ring of nosferatu, Dark plate suit, Valenholm Bastion Plate (4 total) |
| 374 | **Aurelyx the Fallen-Star Wyrm** (`fs_celestial_dragon`) | `dragon` | `raid_guardian` | `sealed` | 20,001,500 | 1,436,550 | V: cold, acid; R: fire, lightning, holy | Legendary focus crystal, Dark ring of nosferatu, Dark plate suit (4 total) |
| 380 | **The Sovereign of Fallen Stars** (`fs_star_monarch`) | `elemental` | `raid_guardian` | `sealed` | 20,457,000 | 1,476,700 | V: cold, acid; R: fire, lightning, holy, psionic | Dark ring of nosferatu, Dark plate suit, Black dragon bone staff (4 total) |

### The Primordial Maw (`primordial_maw`, L380 to L520, 20 mobs, 13,395,000 to 31,703,000 XP)

| Lvl | Name | Type | Role | Room Lock | XP | HP | Vulns / Res | Signature Drops (Count) |
| ---: | --- | --- | --- | --- | ---: | ---: | --- | --- |
| 384 | **Abyssal Maw-Stalker** (`pm_trench_stalker`) | `beast` | `solo` | `sealed` | 13,395,000 | 859,250 | V: fire, holy; R: cold, acid, physical | Star-Iron Lock Gauntlets, Dragonscale Leg Guards, Magical leggings of tiamat (4 total) |
| 392 | **First-Age Oath-Revenant** (`pm_elder_revenant`) | `undead` | `solo` | `sealed` | 13,790,500 | 890,400 | V: holy, fire; R: cold, physical | Legendary focus crystal, Dark plate suit, Valenholm Bastion Plate (4 total) |
| 400 | **Trench-Core Primordial Flame** (`pm_world_flame`) | `elemental` | `solo` | `sealed` | 14,189,000 | 921,900 | V: cold; R: fire, lightning, physical | Dark ring of nosferatu, Tri-Moon Sovereign Medallion, Wax-Sealed Iron Reliquary (4 total) |
| 408 | **World-Engine Iron Warden** (`pm_engine_warden`) | `construct` | `solo` | `sealed` | 14,590,000 | 953,800 | V: acid, lightning; R: fire, physical, cold | Dark plate suit, Valenholm Bastion Plate, Floodcrest War-Plate (4 total) |
| 416 | **Primordial-Silk Arch-Weaver** (`pm_maw_archmage`) | `humanoid` | `duo` | `sealed` | 17,242,500 | 1,163,550 | V: physical, holy; R: fire, psionic, lightning | Dark ring of nosferatu, Wax-Sealed Iron Reliquary, Pair of white wings (4 total) |
| 424 | **Maw-Born Primordial Demon** (`pm_trench_fiend`) | `demon` | `duo` | `sealed` | 17,709,500 | 1,202,100 | V: holy, cold; R: fire, acid, physical | Dark ring of nosferatu, Tri-Moon Sovereign Medallion, Wax-Sealed Iron Reliquary (4 total) |
| 432 | **Primordial Mind-Kraken** (`pm_deep_horror`) | `aberration` | `duo` | `sealed` | 18,179,500 | 1,241,000 | V: fire, holy; R: psionic, acid, cold | Legendary focus crystal, Tri-Moon Sovereign Medallion, Ember-Crown of the Last Watch (4 total) |
| 440 | **Mantle-Scale Elder Drake** (`pm_trench_dragon`) | `dragon` | `duo` | `sealed` | 18,652,000 | 1,280,400 | V: cold, lightning; R: fire, acid, physical | Pair of white wings, Baboonskin cloak, Sovereign Hearth Mantle (4 total) |
| 448 | **First-Age High Hierophant** (`pm_first_hierophant`) | `humanoid` | `duo` | `sealed` | 19,127,500 | 1,320,200 | V: physical, poison; R: holy, psionic, fire | Tri-Moon Sovereign Medallion, Pair of white wings, Baboonskin cloak (4 total) |
| 456 | **Maw-Crowned Deathlord** (`pm_trench_deathlord`) | `undead` | `duo` | `sealed` | 19,605,500 | 1,360,400 | V: holy, fire; R: cold, physical, psionic | Dark plate suit, Black dragon bone staff, Wooden broom (4 total) |
| 464 | **Primordial Storm-Core** (`pm_creation_archon`) | `elemental` | `party` | `sealed` | 23,055,500 | 1,686,000 | V: acid, cold; R: lightning, fire, physical | Dark ring of nosferatu, Tri-Moon Sovereign Medallion, Wax-Sealed Iron Reliquary (4 total) |
| 472 | **The World-Engine Colossus** (`pm_world_colossus`) | `construct` | `party` | `sealed` | 23,610,000 | 1,735,400 | V: acid, lightning; R: physical, fire, cold | Legendary focus crystal, Dark plate suit, Valenholm Bastion Plate (4 total) |
| 480 | **The First-Dreaming Eye** (`pm_elder_gazer`) | `aberration` | `party` | `sealed` | 24,167,500 | 1,785,250 | V: physical, holy; R: psionic, acid, cold | Legendary focus crystal, Dark ring of nosferatu, Tri-Moon Sovereign Medallion (4 total) |
| 488 | **Khorvath the World-Forger** (`pm_titan_warlord`) | `humanoid` | `party` | `sealed` | 24,728,500 | 1,835,600 | V: cold, psionic; R: fire, physical, lightning | Dark plate suit, Black dragon bone staff, Wooden broom (4 total) |
| 496 | **Malgorath the Mantle-Fiend** (`pm_abyssal_emperor`) | `demon` | `party` | `sealed` | 25,291,500 | 1,886,450 | V: holy, cold; R: fire, physical, lightning | Dark ring of nosferatu, Black dragon bone staff, Wooden broom (4 total) |
| 502 | **Trench-Spine Leviathan** (`pm_world_behemoth`) | `beast` | `party` | `sealed` | 25,716,000 | 1,924,850 | V: lightning, holy; R: fire, acid, cold, physical | Dark plate suit, Valenholm Bastion Plate, Star-Iron Lock Gauntlets (4 total) |
| 508 | **Xeltharion the Undying** (`pm_first_archlich`) | `undead` | `party` | `sealed` | 26,142,000 | 1,963,550 | V: holy, fire; R: cold, psionic, lightning | Dark ring of nosferatu, Tri-Moon Sovereign Medallion, Wax-Sealed Iron Reliquary (4 total) |
| 512 | **The World-Root Sentinel** (`pm_primordial_seraph`) | `construct` | `raid_guardian` | `sealed` | 31,032,000 | 2,451,850 | V: acid, cold; R: holy, fire, lightning, physical | Dark ring of nosferatu, Dark plate suit, Valenholm Bastion Plate (4 total) |
| 516 | **Vorygax the World-Root Dragon** (`pm_elder_wyrm`) | `dragon` | `raid_guardian` | `sealed` | 31,367,000 | 2,483,950 | V: cold, holy; R: fire, lightning, physical | Legendary focus crystal, Dark ring of nosferatu, Dark plate suit (4 total) |
| 520 | **The Heart of the Primordial Maw** (`pm_maw_sovereign`) | `aberration` | `raid_guardian` | `sealed` | 31,703,000 | 2,516,200 | V: holy, cold; R: fire, lightning, psionic, physical | Dark ring of nosferatu, Dark plate suit, Black dragon bone staff (4 total) |

