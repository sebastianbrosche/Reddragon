# Reddragon Race Roster and Stat Mapping

Adapted from public offline archives of Wildchild's Islands of Myth races page (`iommud.silvanthalas.com/races/races.html`, `racetable.html`, `poster.html`, `specials.txt`), the local offline Daran Madrox guide (`reference/daranmadrox/raw/guide/character/races.html` and `general/actions.html`), and the local offline Hall of Races capture (`reddragon-push/mud/iom_race_archive_complete.md`). No live connection to `islandsofmyth.org` was used.

## Design rules from Sebastian (27 Dec 2026)

- Every new character starts as a **Ghost**: neutral baseline **10** in every stat (STR, DEX, CON, INT, WIS, CHA). A Ghost can explore, kill monsters and earn experience before picking a name or a race.
- Picking a race starts a D&D style roll. Each stat rolls independently from **-45% to +45%** around that race's baseline. Example: Troll STR baseline 14 can roll from about 8 to about 20.
- Every roll shows each stat's rolled value, the race baseline, the roll percent versus the race baseline, and the exact **+X% / -X% versus normal (10)**, plus an overall average versus normal.
- The player types `roll` as many times as they like, then `accept` (or `yes`) to lock the roll in.
- Reincarnation resets the race to Ghost, so the player picks a new race and rolls again.
- Three races can only be acquired by completing quests.

## How Islands of Myth numbers become Reddragon baselines

The Islands of Myth race table gives each race a modifier from -4 to +4 for each stat, with Human at 0. Reddragon baseline = 10 + modifier. This matches Sebastian's example exactly: Troll STR +4 becomes 14, Troll INT -4 becomes 6. Islands of Myth also tracks Stamina, HP/SP/EP pools and regeneration; those are noted as traits rather than separate Reddragon stats.

Guild fits come from the Islands of Myth race poster (4 = good fit, 3 = decent). Poster columns map to Reddragon guilds: Warrior = Ironbound, Martial = Ashen Fist, Druid = Grovekeeper, Woodsman = Sylvan Warden, Shapeshifter = Skinchanger, Weaver = Dawnweaver, Inquisitor/Unraveller = Inquisitor of Dusk, Acrobat = Gilded Troupe, Elemental = Stormbinder, Evoker = Arcane Evoker, Abjurer = Aegisweaver, Psychics = Coven of Mind, Necromancer = Ossuary, Lurker = Nightblade.

## Starter races (27)

| Race | STR | DEX | CON | INT | WIS | CHA | Best guild fits | Racial special |
|---|---|---|---|---|---|---|---|---|
| Cromagnon | 11 | 10 | 11 | 7 | 7 | 9 | Ironbound | Beats a foe senseless, stunning it and dealing physical damage. |
| Drow | 11 | 12 | 10 | 11 | 12 | 13 | Grovekeeper, Dawnweaver, Inquisitor of Dusk, Gilded Troupe, Aegisweaver, Nightblade | Sometimes casts a spell instantly. |
| Dwarf | 12 | 11 | 12 | 8 | 11 | 10 | Sylvan Warden, Skinchanger | Sometimes finds gold or gems lying in a room. |
| Elf | 10 | 11 | 10 | 10 | 13 | 13 | Grovekeeper, Skinchanger, Dawnweaver, Inquisitor of Dusk, Gilded Troupe, Aegisweaver, Nightblade | Sometimes casts a spell instantly. |
| Ent | 11 | 6 | 12 | 10 | 14 | 12 | Grovekeeper, Dawnweaver, Inquisitor of Dusk, Aegisweaver | Draws nourishment from sunlight, like eating food. |
| Faerie | 7 | 13 | 8 | 11 | 13 | 12 | Grovekeeper, Dawnweaver, Inquisitor of Dusk, Aegisweaver | Sometimes gives a small heal to party companions in the room. |
| Gargoyle | 10 | 8 | 11 | 13 | 10 | 9 | Stormbinder, Arcane Evoker, Coven of Mind, Ossuary | Makes a hideous face at an evil foe and stuns it. |
| Giant | 14 | 10 | 14 | 7 | 6 | 9 | Ironbound | A shouted war cry breaks a stun. |
| Gnome | 8 | 10 | 9 | 10 | 14 | 10 | Grovekeeper, Dawnweaver, Inquisitor of Dusk, Aegisweaver | Sometimes casts a minor protection spell on itself. |
| Goblin | 10 | 12 | 10 | 9 | 9 | 9 | Ashen Fist | Sometimes deals extra physical damage. |
| Grorrark | 12 | 13 | 12 | 8 | 8 | 10 | Ashen Fist | A roar stuns a foe or sends it fleeing. |
| Halfelf | 12 | 12 | 11 | 10 | 11 | 12 | Sylvan Warden, Skinchanger | Sometimes casts a spell instantly or earns double experience. |
| Hobbit | 9 | 14 | 11 | 10 | 9 | 10 | Ashen Fist | Gains dexterity while well fed. |
| Human | 10 | 10 | 10 | 10 | 10 | 10 | Sylvan Warden, Skinchanger | Sometimes earns double experience for a kill. |
| Kobold | 9 | 11 | 9 | 8 | 8 | 8 | none strong | Can flee a room with no penalty. |
| Leprechaun | 7 | 11 | 9 | 11 | 11 | 12 | none strong | Sometimes teleports away from a blow. |
| Lizardman | 11 | 12 | 11 | 9 | 11 | 12 | Sylvan Warden, Skinchanger, Gilded Troupe, Nightblade | Regenerates faster after going near water. |
| Mindflayer | 8 | 9 | 8 | 14 | 14 | 7 | Grovekeeper, Dawnweaver, Inquisitor of Dusk, Stormbinder, Arcane Evoker, Aegisweaver, Coven of Mind, Ossuary | Sometimes tortures a foe's mind for psionic damage. |
| Minotaur | 13 | 12 | 13 | 7 | 7 | 9 | Ironbound | Sometimes charges and gores a foe. |
| Ogier | 12 | 14 | 13 | 7 | 8 | 10 | Ashen Fist | Repairs its own stone and metal equipment. |
| Phoenix | 9 | 10 | 9 | 12 | 10 | 12 | Stormbinder, Arcane Evoker, Coven of Mind, Ossuary | Sometimes bursts into flame and burns a foe. |
| Snakeman | 8 | 10 | 8 | 14 | 10 | 8 | Stormbinder, Arcane Evoker, Coven of Mind, Ossuary | Fully regenerates at sunrise in sunlight. |
| Thrikhren | 9 | 11 | 10 | 14 | 11 | 10 | Stormbinder, Arcane Evoker, Coven of Mind, Ossuary | Gains constitution for a while after eating a corpse. |
| Troll | 14 | 10 | 14 | 6 | 6 | 8 | Ironbound | Sometimes regenerates madly. |
| Vampire | 10 | 10 | 12 | 14 | 12 | 9 | Skinchanger, Stormbinder, Arcane Evoker, Coven of Mind, Ossuary | Sometimes bites a foe and leaves a bleeding wound. |
| Vinnipier | 12 | 13 | 10 | 9 | 9 | 13 | Ashen Fist, Gilded Troupe, Nightblade | Sometimes charms coins out of players in the room. |
| Xorn | 14 | 11 | 12 | 7 | 7 | 8 | Ironbound | Can dig through stone back to the Adventurers' Guild. |

### Starter race traits

- **Cromagnon**: Living relics from the dawn of humanity. Strong and tough, with almost no gift for magic, and extremely resistant to physical harm.
- **Drow**: Dark elves of the Underworld, feared for spellcraft and ruthless precision. Graceful, wise and fascinating, but they only heal in dark places. Also: sees in the dark.
- **Dwarf**: Small, heavy-set and bearded. Strong in battle and the finest weaponsmiths, hardy and very resistant to poison, but poor at magic. Also: sees in the dark.
- **Elf**: Slender, graceful and nearly ageless. Wise and fascinating, at home with nature and holy magic. Also: sees in the dark.
- **Ent**: Ancient tree shepherds of the forests. Deeply wise and sturdy, but very slow, and extremely vulnerable to fire. Also: sees in the dark.
- **Faerie**: Tiny mystical winged folk. Frail and weak, but nimble, wise and quick to learn spells. Can fly. Also: sees in the dark.
- **Gargoyle**: Living stone statues made to guard holy places. Clever and stony, resistant to physical harm, but clumsy. Also: sees in the dark.
- **Giant**: Huge humanoids of tremendous strength who soak up damage. Natural tanks, but not very bright and almost unable to use magic.
- **Gnome**: Small cousins of the dwarves, helpful tinkerers. Very wise and magically gifted, but weak of arm. Also: sees in the dark.
- **Goblin**: Mischievous little clan folk. Clever and quick, good at unarmed fighting, weak with magic. Also: sees in the dark, can eat corpses.
- **Grorrark**: Lion-blooded beast folk with human reason. Fierce, strong and agile, resistant to cold but extremely vulnerable to fire. Also: sees in the dark, can eat corpses.
- **Halfelf**: Children of humans and elves. Keep the human all-round ability with some elven wisdom and grace. Also: sees in the dark.
- **Hobbit**: Small, cheerful and polite folk whose courage is fierce. Extremely nimble, resistant to poison.
- **Human**: The most common and most adaptable race. Balanced in every stat, able to master skills and spells equally.
- **Kobold**: Small dog-like tribal humanoids. Weak alone, strong in numbers, and vulnerable to many kinds of harm. Also: sees in the dark, can eat corpses.
- **Leprechaun**: Tiny, playful and mischievous. Nimble with a quick mind for magic, but very weak.
- **Lizardman**: Savage, semi-aquatic reptilian humanoids. Strong, agile and sturdy, suited to the wild and to stealth. Also: can eat corpses.
- **Mindflayer**: Tentacled horrors of the Underworld with evil genius unmatched. Brilliant and wise, frail and repulsive. Also: sees in the dark, can eat corpses.
- **Minotaur**: Huge bull-headed humanoids with horns, hooves and thick skin. Strong and tough, but simple-minded.
- **Ogier**: Giant expert stonemasons. Strong, tough and surprisingly quick for their size, weak at magic. Also: sees in the dark.
- **Phoenix**: Legendary birds of fire that return from beyond the grave. Clever casters, extremely resistant to fire and vulnerable to cold. Can fly. Also: sees in the dark.
- **Snakeman**: Cold-blooded reptilian humanoids created by magic. Brilliant spellcasters, resistant to poison, frail in body. Also: sees in the dark.
- **Thrikhren**: Ancient mantis warriors, highly intelligent insectoids and some of the finest mages, with strong shells and sharp claws. Also: sees in the dark, can eat corpses.
- **Troll**: Tall, huge humanoids with rubbery green skin. Tremendous strength and constitution, and the best regeneration of any race, but very stupid with almost no gift for magic. Also: sees in the dark, can eat corpses.
- **Vampire**: Pale, mysterious night folk with pointed ears. Clever, wise and tough, but they only heal in dark places and are very vulnerable to holy power. Also: sees in the dark.
- **Vinnipier**: A warlike offshoot of the elves. Strong, agile and fascinating, and very resistant to magic.
- **Xorn**: Wide, hulking beasts with thick green scales. Incredibly strong and resistant to fire, cold and physical harm, but hardly thinking. Also: sees in the dark.

## The 3 quest-unlocked races (Islands of Myth 'Super' races)

Wildchild's races page lists three 'Super' races apart from the regular races: **Celestial Mage**, **Ghyrdon** and **Gnoll**. Daran Madrox's guide lists their racial specials and leadership items, and notes Celestial Mage has Archangel and Archdemon forms. Unlock clues in the archives:

- **Gnoll**: the quest 'Unlock the secrets of the Gnolls' (solo, level above 70). Hint: the magic that creates this race is held secret by the Gnolls of Dark Caverns Island, and can only be unlocked once every boot.
- **Ghyrdon**: an item, a 'Piece of bark', turns your race into Ghyrdon.
- **Celestial Mage**: an item, a 'Vial of demon essence' (also called a celestial mage vial), turns your race into Celestial Mage.

None of the offline archives publish a stat row for these three races. Their Reddragon baselines below are estimates chosen to fit their described nature, and are marked `estimated=True` in `game/world/races.py`.

| Race | STR | DEX | CON | INT | WIS | CHA | Best guild fits | Racial special |
|---|---|---|---|---|---|---|---|---|
| Celestial Mage | 9 | 11 | 9 | 14 | 13 | 13 | Dawnweaver, Stormbinder, Arcane Evoker, Aegisweaver, Coven of Mind | Stuns foes or drains their spell points. |
| Ghyrdon | 12 | 9 | 13 | 10 | 13 | 11 | Grovekeeper, Skinchanger | Calms animal foes so that combat with them stops. |
| Gnoll | 12 | 12 | 12 | 9 | 10 | 8 | Ashen Fist | Sometimes casts a minor protection spell or regenerates faster. |

- **Celestial Mage**: A rare ascended being of starlight, walking the line between Archangel and Archdemon. Brilliant at every kind of magic. Unlock: Earned by a rare quest that grants a vial of celestial essence.
- **Ghyrdon**: A rare living tree-kin of the deep groves. Hardy and wise, at peace with animals. Unlock: Earned by a rare quest that grants a piece of living bark.
- **Gnoll**: A rare hyena-like pack hunter of the Dark Caverns. Strong, quick and tough, with a scavenger's instincts. Unlock: Earned by the quest 'Unlock the Secrets of the Gnolls' (level 70 and above in the old tales).

In Reddragon these races are flagged `quest_only=True`. `race pick` refuses them until the race name is in `char.db.unlocked_races`. Quest code unlocks one with `world.races.unlock_race(char, name)`.

## Derived pools

- Max HP changes by 3 per point of CON away from 10.
- Max SP changes by 2 per point of average INT and WIS away from 10.
- The bonus is stored on the character (`race_hp_bonus`, `race_sp_bonus`) and swapped cleanly when the race changes or resets to Ghost.

## Commands

- `races`: list starter races and the 3 quest-locked races.
- `race` or `stats`: show your race and stats.
- `race <name>`: inspect a race.
- `race pick <name>` (also `pickrace <name>`, `choose race <name>`, `pick race <name>`): pick and roll.
- `roll`: roll again, as often as you like.
- `accept` (also `yes`, `confirmrace`, `keep race`): lock in the roll. Plain `keep` stays the equipment command.
- `reincarnate <guild> confirm`: also returns you to Ghost for a fresh race pick and roll.
