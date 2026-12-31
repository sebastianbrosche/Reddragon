# HOLM roadmap: one major feature drop per 7-day reboot

**HOLM** is Sebastian's Evennia MUD, named on 27 Dec 2026 (Old Norse and Old English for a small island). It replaces the working codename Reddragon. The code stays in the GitHub repository `sebastianbrosche/Reddragon` and the local folder `/workspace/reddragon`.

Last updated: 27 Dec 2026, Lisbon time.

## Release principle

Sebastian's core rule: **one major feature drop per 7-day reboot.** New systems are never dumped on players all at once. Each reboot ships one headline feature (often a new island rising from the mist), and the rhyming Reboot Chronicle (`chronicle`) teases the next drop in verse before it arrives.

Many systems below already exist as working prototypes in the repository. "Live" in the baseline means built and passing the bot swarm. The reboot plan decides the order in which those prototypes are polished and released to players, one drop at a time.

## Already Live and Verified (Current Prototype Baseline)

Verified on 27 Dec 2026 with `tools/bot_swarm.py`: six archetype bots, all checks passing, zero tracebacks after `evennia reload`. The swarm now also covers the `events` pool, the Legendary Boon swap lock and Starter-Ward Sanctuary Rationing.

| System | Modules | Main commands | Swarm coverage |
| --- | --- | --- | --- |
| Ghost start, races, stat rolling | `game/world/races.py`, `game/commands/races.py` | `races`, `race`, `roll`, `accept`, `stats` | Rule-Follower |
| Six Alpha Orders, fifteen guilds, mastery, Reincarnation, True Prestige | `game/world/guilds.py`, `game/world/prestige.py`, `game/commands/prestige.py`, `game/commands/playground.py` | `guilds`, `guild`, `class`, `skills`, `train`, `use`, `reincarnate`, `prestige` | Rule-Follower |
| Three-moon celestial clock | `game/world/celestial.py`, `game/commands/celestial.py` | `sky` (`moons`, `stars`, `cosmos`) | Explorer |
| Combat, monsters, Darwinistic resistance | `game/world/combat.py`, `game/world/monsters.py`, `game/commands/combat.py` | `kill`, `consider`, `flee`, `loot`, `score`, `ss` | Raider |
| Spells and profiles | `game/world/spells.py`, `game/commands/spells.py` | `cast`, `spells`, `finger`, `xpwho`, `ap` | Indirect |
| Equipment, shops, crafting | `game/world/equipment.py`, `game/world/evennia_systems.py`, `game/commands/equipment.py`, `game/commands/systems.py` | `get`, `wear`, `wield`, `equipment`, `inventory`, `list`, `buy`, `sell`, `menu`, `craft` | Grinder, Socializer |
| Reboot and 7-Day Reboot Meta | `game/world/reboot.py`, `game/world/reboot_meta.py` | `reboot`, `meta` | Indirect |
| Snarky achievements | `game/world/achievements.py`, `game/commands/achievements.py` | `achievements`, `snark` | Rule-Follower |
| 7-Personality Sovereign Dungeon Master | `game/world/dm_persona.py` | shown through `meta`, `throne`, achievements | Explorer |
| Rhyming Reboot Chronicle | `game/world/chronicle.py`, `game/commands/ecosystem.py` | `chronicle` | Explorer, Raider |
| Sovereign Throne Room, Regicide, thematic backlash | `game/world/throne.py`, `game/commands/throne.py` | `throne`, `challenge`, `citadel` | Raider |
| NPC factional loyalties | `game/world/npc_loyalty.py` | `menu`, `buy` | Grinder |
| Pantheon and deity worship | `game/world/pantheon.py`, `game/commands/pantheon.py` | `pantheon`, `worship`, `pray`, `tithe`, `forsake`, `atone`, `descent`, `godbane` | Explorer, Grinder, Gremlin, Raider |
| Paladin secret multi-god worship | `game/world/pantheon.py` | `worship <god> secret` | Raider |
| DCC Blood Bar | `game/world/blood_bar.py`, `game/commands/blood_bar.py` | `bloodburn` (`unleash`) | Raider, Gremlin |
| City food chain, street dogs, Soul Alignment | `game/world/ecosystem.py`, `game/commands/ecosystem.py` | `ecosystem`, `bait`, `feed` | Gremlin |
| Classic MUD behaviour, map, autopilot, emotes, quests | `game/commands/movement.py`, `look.py`, `mapcmd.py`, `autowalk.py`, `emotes.py`, `aliases.py`, `quests.py` | `look`, `map`, `autopilot`, `emoteapropos`, `command`, `talk`, `quests`, `who` | Explorer, Socializer |
| Rotating world event and quest pool (10 curated events) | `game/world/world_events.py`, `game/commands/events.py` | `events`, `events trigger`, `events clear` | Explorer, Raider |
| Anti-exploit locks: Boon swap lock, Soul Ping-Pong cooldown, Sanctuary Rationing | `game/world/achievements.py`, `game/world/ecosystem.py`, `game/world/npc_loyalty.py` | `achievements equip`, `ecosystem`, `menu` | Gremlin, Newbie |
| 6-archetype bot swarm | `tools/bot_swarm.py` | run from the shell | All checks |

## Reboot-by-Reboot Release Plan (Reboot 1 through Reboot 12)

| Reboot | Drop theme | Headline feature | Island |
| --- | --- | --- | --- |
| 1 | The First Holm | Core foundation | Aethelgard |
| 2 | The Ascendancy Dawns | Sovereign DM, Chronicle, Throne raid | Sovereign Citadel |
| 3 | Beneath the Cobbles | Food chain polish and Cockroach Lair | Undercroft and Cockroach Keys |
| 4 | The Turning Tides | Archipelago expansion and Live Lunar Tides | Sunken Causeway and Coral Reefs |
| 5 | Steel, Blood and Antiquity | Diablo II itemization, living gear, Blood Bar polish | Forge and Sage Hall |
| 6 | The Living Swarm | Persistent autonomous party player-bots and chat channel | Shifting Woods of Valenholm |
| 7 | Claws on the Shore | Warring Territory Fronts (Seals vs. Crabs) | Brineholm and Krill Shoals |
| 8 | Mirrors and Philosophers | Palindrome Vault and real-world learning | Palindrome Atoll |
| 9 | Wings of Contagion | Plague and Zombie Outbreak vectors | Pestilent Skerry |
| 10 | The Constellation Web | Path of Exile passive web, rare races, unique spells | Umbral Skerry |
| 11 | Gods of Flesh and Rust | Full Pantheon world events | Obsidian Caldera |
| 12 | The Sovereign Speaks | Tier 3 LLM Divine Decrees and permanent hosting | Full archipelago |

### Reboot 1: The First Holm (Core Foundation)
- **Ship:** Ghost start, races and stat rolling, Six Alpha Orders and guilds, mastery, Reincarnation, True Prestige, three-moon `sky`, combat, spells, equipment, shops, Valenholm town.
- **Target files:** `game/world/races.py`, `guilds.py`, `prestige.py`, `celestial.py`, `combat.py`, `spells.py`, `equipment.py`, `illium.py`, `playground.py`.
- **Exit gate:** `builder` goes from Ghost to race roll to guild join to True Prestige I with zero tracebacks.

### Reboot 2: The Ascendancy Dawns (Sovereign DM, Chronicle and Throne)
- **Ship:** 7 Sovereign personalities with full literary descriptions, 7-Day Reboot Meta and S-curve, snarky achievements, rhyming `chronicle`, Sovereign Throne Room raid boss, Regicide and thematic backlash, NPC loyalties with discounts and secret menus.
- **Target files:** `game/world/dm_persona.py`, `reboot_meta.py`, `achievements.py`, `chronicle.py`, `throne.py`, `npc_loyalty.py`.
- **Chronicle tease:** the verse hints at scratching under the cobbles.
- **Exit gate:** `meta` rotation swaps Monarchs and shop moods, the chronicle rhymes with zero em or en dashes, and the Raider bot earns Regicide.
- **Also in this drop (prototype live):** Town civic events (Taxman's Broken Axle, Great Tavern Brawl, Escaped Menagerie), Blood Moon Frenzy, merchants misreading chronicle couplets, Audit Shades during a tax collapse, and the three anti-exploit locks.

### Reboot 3: Beneath the Cobbles (Food Chain and Cockroach Lair)
- **Ship:** Polish the city food chain, baiting, street-dog companions and Soul Alignment. Add mice, ferrets, pigeons and seagulls. Build the Diablo II Maggot Lair style **Cockroach Lair** under Valenholm's basements: 0.9 m single-file tunnels, larvae, egg clutches, giant roaches, Brood Queen. Cockroaches can never be fully wiped out; a **flushing skill or spell** (smoke, boiling lye, alchemical flush) drives them out of the cracks.
- **Target files:** `game/world/ecosystem.py`, `game/commands/ecosystem.py`, `game/world/undercroft.py`, new `game/world/cockroach_lair.py`, new flushing skill in `game/world/guilds.py`.
- **Exit gate:** Wiping the rats flips cats feral and awards Pied Piper; a two-character party clears the lair in single file using the flushing skill.
- **Also in this drop:** Room Geometry tags (`width_m`, `ceiling_m`, `enclosure`) so the 0.9 m Cockroach Lair tunnels block Whirlwind and huge blades, favour thrusts and bows, and rebound Fireball onto the caster and party. Single-file tactical strip for readable tunnel combat. Trap Assassin guild under Order of Shadows.

### Reboot 4: The Turning Tides (Island Archipelago and Live Lunar Tides)
- **Ship:** First archipelago expansion beyond Aethelgard. A deterministic tide height from the three-moon clock (about -2.4 m at Abyssal Low Tide to about +3.1 m at Crimson Spring Surge). Coastal rooms show the waterline in meters. Low tide opens the Sunken Causeway, reefs, sunken temples and basement sea-tunnels; high tide floods them with drowning risk and clear warnings.
- **Target files:** `game/world/celestial.py` (tide calculator), new `game/world/tides.py`, new `game/world/archipelago.py`, `game/commands/celestial.py` (`sky` shows tide and next turn), `game/typeclasses/rooms.py`.
- **Exit gate:** Tide rooms open and flood only from the celestial clock; `sky` reports tide height in meters.
- **Also in this drop:** HOLM coastlines come alive (driftwood, message bottles, crabs, sand worms, seagull signals) and the storm and tide events ship: Powder-Keg Galleon, Ghost Ship Boarding, The Beached Leviathan, Kraken's Reach. Sensory Combat: surf roar above +1.4 m and heavy rain mask footsteps and verbal cast cues. Freestanding Cartographer and Traveler guilds, Navigator for casters.
- **Exiled Monarch Islands (sailing and intrigue groundwork):** The six non-ruling Great Ones are banished to outer islands with no legal authority on Valenholm. This drop opens the first ferry and sailing routes to those exile islands, their harbours, smugglers, and courts, so players have a reason to leave the main island. Full Kingmaker Quests and Sovereign Brands follow in Reboot 6.

### Reboot 5: Steel, Blood and Antiquity (Diablo II Itemization and Living Gear)
- **Ship:** Faster Cast Rate and Faster Hit Recovery breakpoints, sockets, runes, runewords, Equipment Sets, unidentified drops with a town sage gold sink, living and antique equipment that levels with its owner and can break, Blood Bar risk while held full.
- **Target files:** `game/world/equipment.py`, `game/commands/equipment.py`, `game/world/blood_bar.py`, new `game/world/itemization.py`.
- **Exit gate:** Breakpoint gear visibly speeds combat; a broken antique loses a rank until a rare repair.
- **Also in this drop:** True Prestige Order Friction and the Dormant Library of legacy slots, swapped only at shrines (the Legendary Boon swap lock is already live).

### Reboot 6: The Living Swarm (Persistent Autonomous Party Player-Bots and Chat Channel)
- **Ship:** Turn the six `tools/bot_swarm.py` archetypes into persistent zero-LLM residents so the realm is never empty. Bots form Islands of Myth style Parties or hunt solo and banter on a live chat channel. Add the hourly species-variety XP bonus, daily newbie bounties, and the first shifting hunting area. Bot economy quarantine so bots never inflate silver.
- **Target files:** `tools/bot_swarm.py`, new `game/world/playerbots.py`, new `game/world/parties.py`, Evennia channels in `game/typeclasses/channels.py`, `game/world/combat.py` (variety bonus), `game/world/quests.py` (bounties).
- **Exit gate:** A one-hour run leaves bots online, in parties, and chatting, with a telemetry report of dead ends and confusing prompts.
- **Also in this drop:** Hidden and night events such as the Midnight Alley Auction, plus the roaming Living Bounty for Cartographers to track.
- **Political War and Ascendancy, first playable slice:** Reboot-Long Ascendancy Games with Ruling Agendas and Mass Extinction Events. Kingmaker Quests on the Exiled Monarch Islands (recruiting an army, bribing harbourmasters, stealing seals, sabotaging tax convoys) shift each claimant's odds for the next Crown.
- **Persistent Sovereign Brands:** One Brand at a time (swearing to a rival scars over the old one). Royal Favor if your Monarch wins (tax immunity, Royal Vaults, private ports, guard backup, Patron quests, political and economic only). Treason Risk if they lose or guards catch a rebel Brand (Traitor's Mark, higher taxes, bounty hunters, disguised outlaw runs). The Double Agent can sell an exile's manifest to the sitting Monarch's Spymaster and earn a lasting blood feud.
- **Multi-Reboot Dynasties and the Tyrant's Spiral:** Loyalists can keep a Monarch on the Throne across consecutive reboots. Reign 2 entrenches the Monarch and starts merchant protests; Reign 3 and beyond boards up opposing shops in Valenholm and relocates those NPCs to their favoured exile island as black-market vendors with Regicide Bounties.
- **Target files for the politics slice:** new `game/world/ascendancy.py`, new `game/world/sovereign_brands.py`, `game/world/throne.py`, `game/world/npc_loyalty.py`, `game/world/archipelago.py`.
- **Exit gate for the politics slice:** A Kingmaker Quest measurably changes the next reboot's Crown odds, a Brand survives the reboot and pays out Royal Favor or Treason Risk correctly, and a third consecutive reign moves at least one opposing merchant to an exile island.

### Reboot 7: Claws on the Shore (Warring Territory Fronts)
- **Ship:** Brineholm and Krill Shoals with Seals vs. Crabs style contested fronts that push back and forth. Players pick a side to finish quests, and beating one side causes consequences (plague, resource shift). Tier 1 roaming packs, Tier 2 rumor networks, Nemesis Promotion, first Anchor Boss. Tier 1 Utility-AI motivations (hunger, territory, loyalty, fear).
- **Target files:** new `game/world/warfronts.py`, new `game/world/utility_ai.py`, `game/world/monsters.py`, `game/typeclasses/monsters.py`.
- **Exit gate:** Helping either side measurably shifts island control and unlocks side-specific rewards.

### Reboot 8: Mirrors and Philosophers (Palindrome Vault and Real-World Learning)
- **Ship:** Palindrome Atoll and the Palindrome Vault (Kingdom of Loathing wordplay), Discworld style NPCs that teach real philosophy, economics, history and engineering, and in-world anti-bot pickpocket rogues with color-only tells.
- **Target files:** new `game/world/palindrome_vault.py`, new `game/world/learning_npcs.py`, `game/typeclasses/monsters.py`.
- **Exit gate:** Vault puzzles reward real wordplay; active players dodge pickpockets while plain-text bots lose coin.

### Reboot 9: Wings of Contagion (Plague and Zombie Outbreak Vectors)
- **Ship:** The Pestilent Skerry. Plague, pest and Zombie Outbreak events spreading through rats, mice, pigeons and seagulls, with seagulls carrying contagion across islands. Species-specific mutations in predators. A metric real-chemistry Alchemy Bench for cures. Rested-spell bursts and rare skill-cap potions.
- **Target files:** new `game/world/contagion.py`, `game/world/ecosystem.py`, new `game/world/alchemy.py`, `game/world/spells.py`.
- **Exit gate:** An unchecked Valenholm outbreak reaches an outer holm through seagulls unless players cull flocks or brew the antidote.

### Reboot 10: The Constellation Web (PoE Passives, Rare Races and Unique Spells)
- **Ship:** Path of Exile style passive and skill web bridging the Six Alpha Orders, unlock quests for Celestial Mage, Ghyrdon and Gnoll, one-of-a-kind stealable realm spells, dynamic area reversal on the Umbral Skerry.
- **Target files:** new `game/world/constellation.py`, `game/world/guilds.py`, `game/world/races.py`, `game/world/spells.py`.
- **Exit gate:** Only one player holds a unique spell at a time, and hoarding it unused returns it to the world.
- **Also in this drop:** The Archive of Misprints, holding expired hoarded realm spells guarded by echo-clones of the last owner's build. Fog, smoke and darkness counters (light, infravision, wind-clearing, echo-sense).

### Reboot 11: Gods of Flesh and Rust (Full Pantheon World Events)
- **Ship:** Tune Belief Is Power, Paladin and Crusader paths with secret multi-god worship and Jealous Discovery, Apostasy atonement quests, God-Bane relic hunts, scheduled Divine Descent world events on the Obsidian Caldera.
- **Target files:** `game/world/pantheon.py`, `game/commands/pantheon.py`, `game/world/throne.py`.
- **Exit gate:** A descended god stays invulnerable until a raid uses its God-Bane relic, and the chronicle records the Deicide.

### Reboot 12: The Sovereign Speaks (Tier 3 LLM Divine Decrees and Permanent Hosting)
- **Ship:** Cheap or local LLM upper brain for the Sovereign DM and Pantheon Gods, choosing only from structured, schema-validated **Divine Decrees** on dramatic triggers, never writing code or polling. Permanent hosting: a small Hetzner server for static telnet plus web client, or a Cloudflare Tunnel for the web client first. Optional Blood engine plugin behind a C-ABI boundary with pure Python fallback (`blood_core/`, local only).
- **Target files:** new `game/world/divine_decrees.py`, `game/world/dm_persona.py`, `game/world/pantheon.py`, deploy notes in `README.md`.
- **Exit gate:** Two conflicting decrees fire in one 7-day reboot, stay inside Bedrock rules, and appear in the next chronicle.

## Open Decisions Queue

Only genuine choices left for Sebastian:

1. **Regicide outcome:** If players kill the sitting Monarch mid-reboot, does another of the Seven seize the throne at once (world flips live), or does a lawless Interregnum run until the reboot ends? The prototype currently applies the thematic backlash.
2. **Permanent hosting:** A small Hetzner server (about EUR 4 to 5 per month, static telnet and web) or a free Cloudflare Tunnel for the web client only.
3. **Reboot length for release drops:** The world currently reboots daily, while the release cadence is written for 7-day reboots. When do weekly reboots start?
4. **GitHub repository name:** Keep `sebastianbrosche/Reddragon` or rename the repository to HOLM later.

## Reference and style appendix

## Hard rules for reference work

1. Never log in to, connect to, or touch islandsofmyth.org with any bot, script, or browser. Sebastian said "don't login again" and "don't touch iom" on 26 Dec 2026 after bots logged in and out many times. Links to islandsofmyth.org inside the archives are recorded but never followed.
2. ZombieMUD is the new live reference MUD (Sebastian, 26 Dec 2026: "use zombie mud instead and don't log in 100 times there"). Strict single-session rule: open one persistent session (guest if available), keep it open, pace commands politely, and never log in and out repeatedly. If the session drops, reconnect at most once and report it.
3. Reference sites are read only for offline copies. Nothing from a reference site is posted or changed.
4. No em dashes or en dashes in any HOLM text.

## Prose Style Guide

Standing rule from Sebastian (26 Dec 2026): "always rewrite everything like room descriptions into this style, no emdashes." Every room, NPC, item, statue, plaque and quest description in HOLM is rewritten in this rich literary fantasy prose, never copied in the plain reference wording. Reference text is source material only.

Gold standard, Sebastian's own rewrite of the Adventurer Guild Entrance (use it verbatim for that room and as the model for every other description):

> This cavernous hall is the heart of the Adventurers' Guild, a breathtaking feat of architecture that serves as both a sanctuary for battle-worn veterans and a launching pad for eager novices. High above, a soaring dome swirls in vibrant blues and alabaster whites, mirroring the restless beauty of a windswept sky. Framed by a ring of tall, arched windows, the chamber is bathed in natural light, lending the grand space an expansive, welcoming warmth.

Rules for every builder and importer:

1. Rooms get 3 to 4 tight, vivid sentences: what the place is, its light, scale and atmosphere, and where it leads when that matters.
2. NPCs and objects get 1 to 3 evocative sentences. Keep functional lines (for example "Type 'projects ant' to see what this wizard is working on.") and keep tabular data (plaque rankings) intact below a short prose introduction.
3. ASCII art descriptions (such as the statues of Drabit and Vor) keep the art exactly, with a short prose line above it.
4. Replace reference lore names such as "Islands of Myth" with "HOLM" or "the realm" so the game reads as Sebastian's own.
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
- Parsed map graph: `data/gossamer_map_graph.json` (31 area maps, 978 area nodes, 473 area edges, Valenholm street graph). The graphs are schematic. Exact room titles, descriptions and exits must be checked against room data.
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

## HOLM build pipeline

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
