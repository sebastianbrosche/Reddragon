# Reddragon roadmap and reference index

Reddragon is Sebastian's Evennia MUD. It started as a recreation of the Islands of Myth (IoM) Adventurer Guild and is growing into his own game. This file indexes every local reference archive and lays out the build pipeline, so future work can find the source material without going back online.

Last updated: 27 Dec 2026, 09:00 Lisbon time.

## Progression and world pillars (Sebastian, 27 Dec 2026)

Sebastian's design from the morning of 27 Dec 2026 gives Reddragon a long term progression loop built around Prestige, and a plan to make newbie areas lively and experience grinding interesting. The work is ordered in two milestones.

### Milestone 1: Starter classes, mastery, Reincarnation and True Prestige (built 27 Dec 2026)

1. Starter classes. Every adventurer begins as an Adventurer and chooses a calling at the Adventurers' Guild Entrance with `class <name>`: Warrior (attack, parry, cleave), Mage (spark, fire wave, arcane light, spellcraft), Rogue (attack, dodge, backstab) or Cleric (minor heal, sanctify, mace mastery, arcane light). An Adventurer who has not chosen yet keeps the basic attack and the four starter spells.
2. Skill and spell mastery from 0% to 100%. `skills` (and `spells`) show the class, every skill and spell, its mastery, the Prestige rank and the Prestige Legacies. `train <skill or spell> [amount]` spends lifetime experience to raise mastery (10% at a time by default), and using a skill or spell in battle or casting has a small chance to raise it by 1% for free. Mastery matters: attack raises melee hit chance and damage, parry and dodge turn blows aside, cleave and backstab strike harder, mace mastery adds blunt damage, spellcraft boosts spell damage and lowers spell point costs, and spark, fire wave, minor heal, arcane light and sanctify grow stronger with mastery.
3. Reincarnation (respec). `reincarnate` shows a preview with the experience spent on training, the classic 10% reincarnation tax and the refund. `reincarnate <class> confirm` refunds that experience, resets non legacy mastery and switches class. Prestige Legacies always stay at 100%.
4. True Prestige. Once at least one skill or spell reaches 100%, `prestige` explains the mechanic and lists eligible masteries, `prestige <skill or spell>` previews the sacrifice, and `prestige <skill or spell> confirm` keeps that mastery at 100% forever as a Prestige Legacy that works in any future class, raises the Prestige rank (Prestige I, Prestige II and so on), and returns the adventurer to level 1 with 0 experience as an Adventurer. Equipment, coins and completed quests stay. Because each Prestige starts over, a veteran becomes a powerful newbie again and has reason to adventure alongside new players. `score`, `ss`, `finger`, `xpwho`, `ap` and `skills` show the Prestige rank and Legacies.

Code: `game/world/prestige.py` (classes, mastery, bonuses, experience pool) and `game/commands/prestige.py` (class, skills, train, reincarnate, prestige, cleave, backstab), with mastery effects wired into `game/world/combat.py` and `game/world/spells.py`.

### Milestone 2: Lively newbie areas and interesting grinding (next up)

1. Hourly monster variety XP bonus. Killing many distinct monster species within a rolling 1 hour window earns bonus experience, rewarding tenacious hunters who roam and vary their prey instead of repeating one target.
2. Daily newbie zone bounties. Daily quests in the newbie areas, resetting with the 04:00 Lisbon daily reboot, that make staying and grinding in those areas worthwhile.
3. Dynamic shifting hunting areas. At least some hunting areas change their layout over time, so no fixed crisscross bot path can clear, wait for respawns and repeat forever.

## Hard rules for reference work

1. Never log in to, connect to, or touch islandsofmyth.org with any bot, script, or browser. Sebastian said "don't login again" and "don't touch iom" on 26 Dec 2026 after bots logged in and out many times. Links to islandsofmyth.org inside the archives are recorded but never followed.
2. ZombieMUD is the new live reference MUD (Sebastian, 26 Dec 2026: "use zombie mud instead and don't log in 100 times there"). Strict single-session rule: open one persistent session (guest if available), keep it open, pace commands politely, and never log in and out repeatedly. If the session drops, reconnect at most once and report it.
3. Reference sites are read only for offline copies. Nothing from a reference site is posted or changed.
4. No em dashes or en dashes in any Reddragon text.

## Prose Style Guide

Standing rule from Sebastian (26 Dec 2026): "always rewrite everything like room descriptions into this style, no emdashes." Every room, NPC, item, statue, plaque and quest description in Reddragon is rewritten in this rich literary fantasy prose, never copied in the plain reference wording. Reference text is source material only.

Gold standard, Sebastian's own rewrite of the Adventurer Guild Entrance (use it verbatim for that room and as the model for every other description):

> This cavernous hall is the heart of the Adventurers' Guild, a breathtaking feat of architecture that serves as both a sanctuary for battle-worn veterans and a launching pad for eager novices. High above, a soaring dome swirls in vibrant blues and alabaster whites, mirroring the restless beauty of a windswept sky. Framed by a ring of tall, arched windows, the chamber is bathed in natural light, lending the grand space an expansive, welcoming warmth.

Rules for every builder and importer:

1. Rooms get 3 to 4 tight, vivid sentences: what the place is, its light, scale and atmosphere, and where it leads when that matters.
2. NPCs and objects get 1 to 3 evocative sentences. Keep functional lines (for example "Type 'projects ant' to see what this wizard is working on.") and keep tabular data (plaque rankings) intact below a short prose introduction.
3. ASCII art descriptions (such as the statues of Drabit and Vor) keep the art exactly, with a short prose line above it.
4. Replace reference lore names such as "Islands of Myth" with "Reddragon" or "the realm" so the game reads as Sebastian's own.
5. Never use em dashes or en dashes. Use periods, commas, or parentheses.
6. Keep ids, exits, aliases and structure unchanged when rewriting.

Applied so far: all 7 Adventurer Guild rooms and every NPC, item, plaque and statue in `data/adventurer_guild.json` (26 Dec 2026).

## Local reference archives

All archives live under `/workspace/reddragon/reference/`.

### 1. Daran Madrox's Islands of Myth guide (daranmadrox)

- Source: http://daranmadrox.batcave.net/games/iom/
- Local: `reference/daranmadrox/`
- Mirror script: `crawler/scrape_daranmadrox.py` (crawl and parse), or `--parse` to rebuild the JSON from the local raw files without any network.
- Raw files: `reference/daranmadrox/raw/` (792 files, about 18 MB)
- Download log: `reference/daranmadrox/manifest.json` (URL, local path, size, checksum, failures, external links not followed)
- Parsed data: `reference/daranmadrox/parsed/`

| Section on the site | Local path | What is parsed |
| --- | --- | --- |
| Guide home and menus | `raw/guide/index.html` | index |
| Levels and reincarnation tax | `raw/guide/character/levels.html`, `reinctax.html` | `parsed/levels.json`: 200 level rows (adv level, guild level, sub total, grand total), formula 51500*1.122^(level/2) |
| Character info (races, stats, armor class, hunger, wishes, equipment) | `raw/guide/character/` (9 pages) | `parsed/character.json` (6 pages) |
| Equipment stats | `raw/eqstats/index.html`, `raw/dm/eqs_daran.txt` | `parsed/equipment.json`: 34 slot and type sections, 2136 item rows plus 54 guild variant rows, change history; Daran's 4 equipment sets (130 pieces) |
| Guilds | `raw/guide/guilds/` (88 pages) | `parsed/guilds.json`: 14 guilds (abjurer, acrobat, druid, elemental, evoker, lurker, martial artist, necromancer, psychics, shapeshifter, unraveller, warrior, weaver, woodsman) plus 4 other guilds (blacksmith, enchanter, navigator, traveler), each with info, locations, messages, notes, prereqs |
| Maps | `raw/guide/maps/` (115 pages) | `parsed/maps.json`: 12 domains, 90 pages with ASCII maps and legends |
| Quests | `raw/guide/general/quests.html` | `parsed/quests.json`: 36 quests with status, type, recommended worth, reward, starting location, description, notes |
| Quirks | none | `parsed/quirks.json`: the site has no quirks page. "Quirk" appears only as an equipment source for 4 amulets, which are listed there |
| Monster info | `raw/monsters/index.html` | `parsed/monsters.json`: 13 domains, 273 monster rows |
| General info (actions, channels, events, health, mobs, notes, weather) | `raw/guide/general/` (9 pages) | index |
| Text files (equipment, TP lists, logs, guild paths, bard songs, zMUD scripts) | `raw/dm/` (10 files), `raw/guide/links/other/` (2 files) | `parsed/text_files.json` |
| Faces of Myth (player, character, wizard pictures) | `raw/faces/` (208 player pages, 308 images) | index |
| Master index | | `parsed/index.json`: every file with title, category, summary, counts, failures |

Mirror notes:
- The site root `/games/iom/` answers 403 (no index page) and `index.html` is 404. The guide starts at `guide/`.
- Two pages still carry a `<base href>` to old homes of the same guide (daranmadrox.zxq.net and daranmadrox.elementfx.com). The mirror rewrites those to batcave, which is how the 208 Faces of Myth player pages were found.
- Images answer 403 without a Referer header, so the mirror sends one.
- 21 URLs failed: the root and index above, plus 19 dead links on the site itself (misspelled map names such as `yensidlan.html`, removed wizard pages, 3 missing pictures). None of them is content that exists on the live site.

### 2. Wildchild's Islands of Myth site (silvanthalas)

- Source: http://iommud.silvanthalas.com/iommud.html
- Local: `reference/silvanthalas/` (341 files: 232 HTML pages, 102 images)
- Index: `reference/silvanthalas/index.json`
- Content: 212 map pages across 12 domains (Gossamer 33, Blackavar 40, Emerald 22, Hyboria 18, Mists 18, Twin Islands 16, Sombre 15, Everrest 14, Oddworld 12, Southcape 12, Dark Caverns 11), guilds, races, newbie FAQ, quests, mudcon pictures.
- Parsed map graph: `data/gossamer_map_graph.json` (31 area maps, 978 area nodes, 473 area edges, Illium City street graph). The graphs are schematic. Exact room titles, descriptions and exits must be checked against room data.
- The Daran Madrox v-map pages point to this site for the colour domain maps, so the two archives complement each other.

### 3. Official Islands of Myth guild pages (islandsofmyth_org), offline copy only

- Local: `reference/islandsofmyth_org/` (19 files: guild overview plus 14 guild pages, images, stylesheet)
- This is an old saved copy. Do not refresh it from islandsofmyth.org.

### 4. Captured IoM command and emote data (local only)

- `data/iom_emoteapropos_all.txt` and the letter files: the emote list (421 lines).
- `data/emotes.json`: 3810 emote entries.
- `data/iom_command_probe.json`, `data/iom_command_raw.json`: `command` alias behaviour.
- `data/iom_error_probe_raw.json` and `data/iom_probe*.log`: error messages for missing exits, unknown commands and bad targets.
- `data/adventurer_guild.json`: the Adventurer Guild rooms used by the world import.
- These files were captured before the lock. Do not reconnect to IoM to extend them.

### 5. ZombieMUD, the live reference MUD

- Status: no local archive yet.
- Rule: one persistent session only (see hard rules above). Any capture is saved under `reference/zombiemud/` and indexed here.

## Reddragon build pipeline

1. Collect references offline. Mirror public guide sites into `reference/` and index them here. Done for silvanthalas and daranmadrox.
2. Build structured data. Parse maps, rooms, guilds, equipment, levels and quests into JSON under `reference/*/parsed/` and `data/`. Done for daranmadrox. The Gossamer map graph is built from silvanthalas.
3. Import the world. `scripts/import_world.py` (or `@syncworld` in game) creates and updates rooms, exits, items and NPCs by the tag `iom_id`, never deleting rooms, so connected players stay where they are.
4. Match command behaviour. Direction shorthands must be exact (`n` only means north, `ne` only northeast, never prefix matching another exit), `la` and `look at` must work, and error messages must match the reference MUD instead of Evennia defaults. Code lives in `game/commands/` (movement, look, nomatch).
5. Emotes and aliases. `emoteapropos` and the emote set, plus the `command` alias system for custom commands (`game/commands/emotes.py`, `aliases.py`).
6. Player helpers. `autopilot` walks unvisited reachable rooms and waits 5 seconds in each room, `pp` pauses and resumes, `autopilot reset` clears visited rooms (`game/commands/autowalk.py`). `map` should draw the ASCII map of the current area from the map archives.
7. Compare with the live reference. Only on ZombieMUD, only with one session, and only when Sebastian asks.
8. Test. Tester walks the game from the phone client and reports mismatches. Builder fixes them, then the cycle repeats.
9. Ship. Code changes are reloaded with `evennia reload` so players stay connected. Git and deploy follow the repo owner.

Steps 4 to 6 are handled in `game/` by a separate worker. This roadmap only indexes them.

### 27 Dec 2026: Wildchild 14-Guild Roster and PoE/D2/Voice/Blood Vision
- Adapted all 5 Alpha Orders and 14 playable guilds from Wildchild's offline guild hierarchy (`reference/wildchild_guilds_mapping.md`) into `game/world/guilds.py`, wired into `game/world/prestige.py`, `game/world/spells.py`, and `game/commands/prestige.py`.
- Preserved backward compatibility for starter aliases (`warrior`, `mage`, `rogue`, `cleric`) while adding `guilds`, `guild <name>`, `join <guild>`, `use <skill> [target]`, and 4 ability origin categories (`main`, `quest`, `item`, `unique`).
- Expanded `DESIGN_VISION.md` with Maximum Game Per Token, Path of Exile skill web, Quest/Item/One-of-a-Kind stealable spells, Diablo 2 itemization and breakpoints, Voice/AI-agent play with in-world risk, Blood C-ABI plugin strategy with pure Python fallback, and upstream Evennia contributions.

### 27 Dec 2026: Six Alpha Orders, Cosmologist Guild, and Multi-Moon Celestial Clock
- Regrouped the guilds under Sebastian's six Alpha Orders (Steel, Matter, Void and Chaos, Protectors, Blood, Shadows) in `game/world/guilds.py`, `reference/wildchild_guilds_mapping.md`, and the Hall of Guild Masters. All old slugs and aliases still resolve.
- Added the Cosmologist guild (Order of the Void, bridging Matter) with three 10-level moon paths (Crimson, Silver, Dark Umbral) and Guild Master Asterion.
- Added the live multi-moon celestial clock `game/world/celestial.py` and the `sky` command (`moons`, `stars`, `cosmos`), with celestial spell bonuses for Cosmologists and Druids and the phase-gated spells `starfall` and `umbral eclipse`.
