# Reddragon Guild Roster and Skill/Spell Tree Mapping

Adapted from public offline archives of Wildchild's Islands of Myth guild hierarchy (`iommud.silvanthalas.com/misc/guildeq.txt`) and the local offline Daranmadrox guild archive (`reference/daranmadrox/parsed/guilds.json`). No live connection to `islandsofmyth.org` was used.

Every guild, branch, skill, and spell has been renamed into original Reddragon fantasy prose while preserving the guild trees and their multi-tier branch prerequisites.

## Backward-Compatible Starter Aliases

- `warrior` -> **Ironbound** (Order of Steel)
- `mage` -> **Arcane Evoker** (Order of the Void)
- `rogue` -> **Nightblade** (Order of Shadows)
- `cleric` -> **Dawnweaver** (Order of the Protectors)

## Sebastian's Six Alpha Orders and Fifteen Playable Guilds (27 Dec 2026)

Sebastian regrouped the guilds by what their power comes from. The older Order names (Veil, Dawn and Dusk, Wild) are retired, and every guild slug and alias still resolves as before.

### 1. Order of Steel (blades, blunt weapons, shields, archery, projectiles)

#### Ironbound (adapted from Warrior)
- **Role:** Heavily armored frontline fighters who master blades, shields, and battlefield stances.
- **Tree:**
  - Tier 1 (Base): Ironbound (no prerequisite)
  - Tier 2 (Rank 2 / 20 levels in Ironbound): Bloodreaver, Bulwark of the Crown, Oathknight
  - Tier 3 (10 levels in two Tier 2 branches): Wildlander (Bloodreaver + Bulwark or Oathknight), Steel Dancer (Oathknight + Bloodreaver or Bulwark), Lashwarden (Bloodreaver + Bulwark or Oathknight), Aegis Master (Bulwark + Oathknight)
- **Main Skills (8):** `attack`, `parry`, `cleave`, `iron stance`, `sunder blow`, `war cry`, `shield wall`, `blade dance`

#### Ashen Fist (adapted from Martial Artist)
- **Role:** Unarmed disciplinarians who channel breath, stance forms, and blistering hand strikes.
- **Tree:**
  - Tier 1 (Base): Ashen Fist
  - Tier 2 (20 levels in Ashen Fist): Wyrmfist Disciple, Stillwater Mystic
  - Tier 3 (10 levels in Wyrmfist Disciple): Crane Sage, Viper Sage, Tiger Sage, Toad Sage; (10 levels in Stillwater Mystic): Crescent Moon Initiate
  - Tier 4 (Capstone): Wyrm Sovereign (mastery across the four animal forms)
- **Main Skills (7):** `attack`, `unarmed strike`, `focus breath`, `tiger claw`, `iron palm`, `inner calm`, `wyrm palm`

#### Sylvan Warden (adapted from Woodsman)
- **Role:** Woodland rangers who infuse weapons with ember and lightning, bind roots, and command the forest.
- **Tree:**
  - Tier 1 (Base): Sylvan Warden
  - Tier 2 (20 levels in Sylvan Warden): Beast Speaker, Root Herbalist, Bough Guard, Glade Ward
  - Tier 3: Grove Protector (Root + Glade), Canopy Scout (Beast + Bough), Pack Trainer (Beast + Root)
  - Tier 4 (Capstone): Timber Sovereign (Protector + Scout)
- **Main Skills/Spells (7):** `attack`, `dodge`, `willow roots`, `whirling boughs`, `ember infusion`, `storm infusion`, `pathfinder`

Placement note: **Ashen Fist** (Martial Artist) stays in Order of Steel, because the trained body strikes like a blunt weapon. Sebastian was unsure where martial artists belong, so this is an executive placement to revisit. Order of Shadows is the alternative.

### 2. Order of Matter (magic rooted in this world, its environment, and matter)

#### Stormbinder (adapted from Elemental)
- **Role:** Elementalists who fuse air, earth, fire, and water into magma, mist, and void.
- **Tree:**
  - Tier 1 (Base): Stormbinder
  - Tier 2 (20 levels in Stormbinder): Gale Shaper, Stone Shaper, Cinder Shaper, Tide Shaper
  - Tier 3: Magma Shaper (10 Stone + 10 Cinder), Vapor Shaper (10 Gale + 10 Tide)
  - Tier 4 (Capstone): Void Shaper (10 Magma + 10 Vapor)
- **Main Skills/Spells (8):** `spellcraft`, `fire wave`, `arcane light`, `cinder armor`, `frost lance`, `magma boulder`, `mist shroud`, `chain tempest`

#### Grovekeeper (adapted from Druid)
- **Role:** Custodians of stone, soil, herbs, and storm who channel the pulse of the living earth.
- **Tree:**
  - Tier 1 (Base): Grovekeeper
  - Tier 2 (20 levels in Grovekeeper): Beast Speaker, Root Herbalist, Sky Watcher
  - Tier 3: Stone Adept (Beast + Sky), Soil Shaman (Beast + Root)
  - Tier 4 (Capstone): Deep Earth Chanter (Stone + Soil)
- **Main Skills/Spells (7):** `mace mastery`, `minor heal`, `earthen touch`, `hurl boulder`, `call tempest`, `stone skin`, `wild harmony`

#### Skinchanger (adapted from Shapeshifter)
- **Role:** Primal shapeshifters who call upon lupine, ursine, feline, avian, and draconic forms.
- **Tree:**
  - Tier 1 (Base): Skinchanger
  - Tier 2 (20 levels in Skinchanger): Beast Speaker, Feral Aspect, Savage Fang
  - Tier 3: Pack Mender (Beast + Feral), Pack Trainer (Beast + Feral or Savage), Alpha Beast (Feral + Savage)
  - Tier 4 (Capstone): Wyrm Aspect
- **Main Skills/Spells (7):** `attack`, `dodge`, `feral claw`, `rending bite`, `beast shift`, `caustic gale`, `predator instinct`

### 3. Order of the Void (unseen dimensions, planar and chaos magic)

Order of the Void and Chaos is one of the core paths. The chaos path sits with Arcane Evoker (alias `chaos`).

#### Arcane Evoker (adapted from Evoker)
- **Role:** High-output arcane artillery specialists who weave elemental and aetheric blasts into pure sorcery.
- **Tree:**
  - Tier 1 (Base): Arcane Evoker
  - Tier 2 (20 levels in Arcane Evoker): Conduit of Elements, Conduit of Aether
  - Tier 3 (10 Elements + 10 Aether): Aspect of Acid, Aspect of Flame, Aspect of Force, Aspect of Frost, Aspect of Storm, Aspect of Pure Arcana, Aspect of Venom, Aspect of Vacuum
  - Tier 4 (Capstone): Arch-Sorcerer (progressive mastery across 3 to all 8 Aspects)
- **Main Skills/Spells (7):** `spellcraft`, `spark`, `fire wave`, `arcane light`, `prismatic bolt`, `force lance`, `aether surge`

#### Cosmologist (new guild, bridges Order of Matter and Order of the Void)
- **Role:** Readers of the three moons and the stars, whose spells rise and fall with the living sky.
- **Guild Master:** Master Asterion, in the Hall of Guild Masters.
- **Three moon paths, 10 levels each (30 levels to master all three):**
  - Path of the Crimson Moon: offense, blood-tide and gravity (`crimson tide`)
  - Path of the Silver Moon: time, mana, wards and scrying (`silver ward`, `moon scrying`)
  - Path of the Dark Umbral Moon: eclipses, void and silence (`umbral eclipse`)
  - Capstone: Triple Conjunction Master, 10 levels in each moon path
- **Main Skills/Spells (8):** `spellcraft`, `arcane light`, `starlight bolt`, `crimson tide`, `silver ward`, `moon scrying`, `starfall` (phase-gated: stars must be out), `umbral eclipse` (phase-gated: New Umbral Moon or any eclipse)
- **Sky synergy:** Cosmologist spells (and Druid spells, at 60% of the measure) gain power from starlight, bright and full moons, conjunctions and eclipses. See `game/world/celestial.py` and the `sky` command.

### 4. Order of the Protectors (wards, healing, auras, offensive holy protection)

#### Aegisweaver (adapted from Abjurer)
- **Role:** Masters of protective wards, reflective barriers, and arcane disruption.
- **Tree:**
  - Tier 1 (Base): Aegisweaver
  - Tier 2 (20 levels in Aegisweaver): Prism Warden, Conduit Master, Earthguard, Dread Herald
  - Tier 3 (10 levels in two Tier 2 branches): High Sentinel, Mirror Magus, Unbinder, Arch-Aegis
- **Main Skills/Spells (7):** `spellcraft`, `arcane light`, `warding veil`, `mirror barrier`, `disrupt arcana`, `earthbind`, `runic shield`

#### Dawnweaver (adapted from Weaver)
- **Role:** Radiance-sworn healers, confessors, and armored templars who mend allies and smite darkness.
- **Tree:**
  - Tier 1 (Base): Dawnweaver
  - Tier 2 (20 levels in Dawnweaver): Oath Confessor, Sun Mender, Vow Martyr
  - Tier 3: Living Avatar (Mender + Confessor or Martyr), Banisher (Martyr + Confessor or Mender), Shield of Dawn (Martyr + Confessor or Mender), Sun Templar (Confessor + Mender)
  - Tier 4 (Capstone): High Prelate
- **Main Skills/Spells (8):** `mace mastery`, `minor heal`, `sanctify`, `arcane light`, `sunlit mend`, `radiant ward`, `cleanse spirit`, `dawn judgment`

Paladin and Crusader (the offensive protector) belong here. Until a dedicated guild exists, `paladin` and `crusader` are aliases of Dawnweaver.

### 5. Order of Blood (dark magic, death, blood, anti-healing, dread, insanity, mental attacks)

#### Ossuary (adapted from Necromancer)
- **Role:** Scholars of bone, grave rites, life-siphoning, and grim soul craft.
- **Tree:**
  - Tier 1 (Base): Ossuary
  - Tier 2 (20 levels in Ossuary): Marrow Weaver, Grave Speaker, Hex Binder
  - Tier 3: Dread Sovereign (Marrow + Hex), Ash Embalmer (Grave + Hex), Plague Scourge (Marrow + Grave + Hex), Stygian Adept (Marrow + Grave)
  - Tier 4 (Capstone): Crimson Kin, Monarch of Ash
- **Main Skills/Spells (7):** `spellcraft`, `spark`, `siphon life`, `corpse burst`, `mind rend`, `bone ward`, `grave rites`

#### Inquisitor of Dusk (adapted from Unraveller and Inquisitor)
- **Role:** Stern zealots who brand foes with penance, flay spirits, and trade blood for ruinous power.
- **Tree:**
  - Tier 1 (Base): Inquisitor of Dusk
  - Tier 2 (20 levels in Inquisitor of Dusk): Pain Binder, Hex Tormentor, Blood Offerer
  - Tier 3: Votary of Shadows (Pain + Tormentor), Votary of Iron (Pain + Offerer), Votary of Ash (Tormentor + Offerer), Votary of Ruin (all three Tier 2)
- **Main Skills/Spells (7):** `mace mastery`, `sanctify`, `dusk brand`, `soul flay`, `blood tithe`, `anathema`, `iron penance`

#### Coven of Mind (adapted from Psychics and Witch)
- **Role:** Dreamweavers, telekinetics, and coven warlocks who bend thought, talismans, and nocturnal visions.
- **Tree:**
  - Tier 1 (Base): Coven of Mind
  - Tier 2 (20 levels in Coven of Mind): Dream Mystic, Force Bender, Hearth Witch
  - Tier 3: Cauldron Sage (Hearth Witch + Dream or Force), Dreamweaver (Dream + Force or Hearth), Mind Sovereign (any 2 Tier 2), Night Watcher (Force + Dream or Hearth)
- **Main Skills/Spells (7):** `spellcraft`, `arcane light`, `clairvoyance`, `aetheric shield`, `mind lance`, `dream of titans`, `diffuse magic`

Inquisitor of Dusk is the Dark Cleric and Unraveller (anti-healer, dread and insanity). The Dark Paladin is a planned future guild of this Order.

### 6. Order of Shadows (stealth, rogues, assassins, acrobats, shadow mystics)

#### Gilded Troupe (adapted from Acrobat)
- **Role:** Nimble performers, brawlers, and balladeers whose songs rally companions and unsettle foes.
- **Tree:**
  - Tier 1 (Base): Gilded Troupe
  - Tier 2 (20 levels in Gilded Troupe): Balladeer, Blade Juggler, Alley Brawler
  - Tier 3: Standard Bearer (Balladeer + Brawler or Juggler), Tavern Keeper (Brawler + Juggler), Court Minstrel (Brawler + Balladeer)
  - Tier 4 (Capstone): Master Gleeman, Grand Troubadour (all three Tier 3)
- **Main Skills/Spells (7):** `attack`, `dodge`, `troupe stance`, `warsong`, `hymn of clarity`, `glory ballad`, `limber grace`

#### Nightblade (adapted from Lurker and Thief)
- **Role:** Shadow-walkers, poison brewers, and sudden assassins who end fights in the opening breath.
- **Tree:**
  - Tier 1 (Base): Nightblade
  - Tier 2 (20 levels in Nightblade): Whisper Assassin, Venom Brewer, Alley Brawler, Veil Trickster
  - Tier 3: Shadow Disciple, Silent Hand, Tavern Keeper (Brawler + Trickster), Master Assassin
- **Main Skills/Spells (7):** `attack`, `dodge`, `backstab`, `shadowstep`, `venom coat`, `honed eye`, `throat strike`

## Special Ability Origins (Scaffolding Wired in `game/world/guilds.py`)

- **Main (`main`):** Trained inside a guild tree or carried across classes as a True Prestige Legacy.
- **Quest-Locked (`quest`):** Earned only by completing rare quests (`sunfire lance`, `oathbreaker ward`, `whisper of the old city`, `wyrmscale fortitude`).
- **Item-Bound (`item`):** Available only while wielding or wearing the bound artifact (`blink step`, `ashen siphon`).
- **One-of-a-Kind Relic (`unique`):** Usable by only one player in the entire realm at a time, claimable, stealable, and requiring active upkeep (`crown of the red dragon`, `eye of the eclipsed sun`).
