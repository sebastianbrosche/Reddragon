# HOLM (Reddragon MUD): Master Design & Architecture Bible (V2)

**Edition:** PhD-Thesis Defense & Bar-Exam Technical Specification (Waves 1 through 6)  
**Generated:** 2026-12-27 18:10 UTC directly from live Python domain modules under `/workspace/reddragon/game/world/`  
**Engine:** Evennia 6.1.0 (Python 3.13, Django ORM, Twisted Telnet/SSH/Webclient)  
**Capital City:** Valenholm (Metric-Only Specification: m, cm, kg)  
**Purpose:** Exhaustive, zero-fluff mechanical reference built for adversarial interrogation by external review agents. Every formula, table, constant, edge case, and known cross-module discrepancy is laid bare directly from live code.

---


# Chapter 1: Executive Architecture & Design Pillars

## 1.1 Runtime Stack & Core Philosophy
HOLM (Reddragon MUD) runs on **Evennia 6.1.0** (Python 3.13, Django ORM, Twisted telnet/SSH/webclient portal) with a strict **Core-First Wildchild Parity** architecture. Rather than layering Path of Exile style meta-systems onto an empty shell, every foundational MUD primitive (27 starter races with metric physiology and Charisma, 145 guilds across 15 Alpha trees + 10 freestanding guilds, 271 skills and spells, 49 working mastery links, 8 canonical display scales, lodestones, spellbooks, and dynamic consumable cooldowns) is implemented as deterministic, pure-Python domain modules under `game/world/` with automated unit test suites (`game/world/tests/`) before being wired into Evennia Typeclasses and CmdSets.

### The Five Standing Engineering Pillars
1. **Wildchild & DaranMadrox Structural Parity First:** Classic Islands of Myth design grammar (learned from offline Wildchild and DaranMadrox reference archives) defines the baseline: races carry real XP rate multipliers, distinct skill vs. spell maximums (e.g., Mind Flayer 110% spell cap), elemental resistances/vulnerabilities, and Charisma tiers.
2. **Authentic MUD Verb Grammar (`cast` / `use`):** Players must never type bespoke one-off commands for guild abilities (such as `dragonlord` or `channel_void`). All 141 guild skills execute through `use <skill> [args]` and all 130 guild spells execute through `cast <spell> [args]`, with exact syntax documented inside each ability's `help` entry. Universal world verbs stay minimal: movement, `look`, `examine`, `kill`, `consider`, `score`, `skills`, `spells`, `get`/`drop`, `wear`/`wield`, `quaff`, `read`, `party`, `ferry`, `train`, `help`.
3. **Global vs. Niche Mechanic Rule:** Harsh, punitive mechanics (such as elemental immunity shifting or strict anti-solo gates) are strictly localized to specific endgame dungeons (e.g., *The Crucible of the First Tide*) so mono-element builds and solo explorers remain viable across 95% of the archipelago.
4. **Emergent Active-Play Gap (Zero Artificial Global XP Buffs):** Active players outperform idle/scripted players by roughly 2:1 purely through combat mechanics (range bands, volatile windows, telegraph interrupts, resource upkeep, and `cs` aborts), never via an arbitrary "+50% active XP" switch.
5. **Metric-Only World Specification:** Every distance, elevation, height, and mass in code and prose uses metric units (`m`, `cm`, `kg`). Imperial reference figures from historical guides are converted at ingestion (`1 inch = 2.54 cm`, `1 lb = 0.45359237 kg`).

## 1.2 Self-Critical Zoom-Out Audit: Command Grammar & Architectural Debt
Rapid iteration across Waves 1 to 6 introduced **dev-shortcut commands** and **dual-registry overlap** that must be exposed and audited honestly for external reviewers.

### Live Command Module Inventory (`game/commands/`)
| Command File | Count | Registered Command Keys | Audit Classification |
| --- | --- | --- | --- |
| achievements.py | 3 | `achievements`, `snark`, `meta` | Standard MUD / World Command Module |
| aliases.py | 2 | `command`, `uncommand` | Standard MUD / World Command Module |
| ascendancy.py | 3 | `exiles`, `brand`, `dynasty` | Standard MUD / World Command Module |
| autowalk.py | 2 | `autopilot`, `pp` | Standard MUD / World Command Module |
| blood_bar.py | 1 | `bloodburn` | Standard MUD / World Command Module |
| celestial.py | 1 | `sky` | Standard MUD / World Command Module |
| combat.py | 8 | `kill`, `consider`, `score`, `ss`, `flee`, `combat`, `loot`, `monsterdebug` | Standard MUD / World Command Module |
| ecosystem.py | 4 | `feed`, `bait`, `ecosystem`, `chronicle` | Standard MUD / World Command Module |
| emotes.py | 2 | `emoteapropos`, `showemote` | Standard MUD / World Command Module |
| equipment.py | 12 | `get`, `drop`, `keep`, `unkeep`, `wear`, `wield`, `remove`, `unwield`, `equipment`, `inventory`, `drink`, `@synceq` | Standard MUD / World Command Module |
| events.py | 1 | `events` | Standard MUD / World Command Module |
| look.py | 1 | `look` | Standard MUD / World Command Module |
| mapcmd.py | 1 | `map` | Standard MUD / World Command Module |
| movement.py | 1 | `warp` | Standard MUD / World Command Module |
| pantheon.py | 8 | `pantheon`, `worship`, `pray`, `tithe`, `forsake`, `atone`, `godbane`, `descent` | Standard MUD / World Command Module |
| playground.py | 3 | `save`, `advance`, `class` | Standard MUD / World Command Module |
| prestige.py | 10 | `guilds`, `guild`, `class`, `train`, `reincarnate`, `prestige`, `use`, `cleave`, `backstab`, `skills` | Standard MUD / World Command Module |
| quests.py | 5 | `talk`, `quests`, `full`, `reboot`, `@reboot` | Standard MUD / World Command Module |
| races.py | 6 | `races`, `race`, `pick race`, `roll`, `accept`, `stats` | Standard MUD / World Command Module |
| spells.py | 5 | `spells`, `cast`, `finger`, `xpwho`, `ap` | Standard MUD / World Command Module |
| syncvalenholm.py | 1 | `@syncvalenholm` | Wizard / Admin Maintenance Only |
| syncworld.py | 1 | `@syncworld` | Wizard / Admin Maintenance Only |
| systems.py | 10 | `recipes`, `craft`, `list`, `buy`, `sell`, `purse`, `traits`, `bless`, `blessings`, `inquire` | Standard MUD / World Command Module |
| throne.py | 2 | `throne`, `challenge` | Standard MUD / World Command Module |
| v4_commands.py | 16 | `assess`, `range`, `advance`, `stepback`, `hold`, `cs`, `volatile`, `channel_void`, `stabilize_crystal`, `rollitem`, `appraise`, `bosses`, `champions`, `dungeons`, `lastnight`, `guildkit` | Audit Target (Mixed Dev-Shortcut & Mechanic) |
| v5_commands.py | 19 | `cast`, `use`, `party`, `achman`, `help`, `pickrace`, `raceinfo`, `quaff`, `read`, `throw`, `craft`, `graft`, `ferry`, `plaza`, `train`, `service`, `guildtree`, `audio`, `scales` | Unified Core Grammar (cast / use / party / help) |
| wave3_commands.py | 19 | `paper`, `tide`, `hell`, `resurrect`, `ferry`, `reborn`, `brace`, `duck`, `shove`, `cover`, `formation`, `swap`, `passtorch`, `lighttorch`, `guilditem`, `explore`, `siltmarket`, `partybalance`, `prestige_sacrifice` | Audit Target (Mixed Dev-Shortcut & Mechanic) |
| wishes.py | 4 | `tp`, `wishes`, `wish`, `sacrifice` | Standard MUD / World Command Module |

### Flagged Architectural Debt & Remediation Plan
- **Dev-Shortcut Commands in `v4_commands.py` (8 flagged):** `channel_void`, `stabilize_crystal`, `rollitem`, `bosses`, `champions`, `dungeons`, `lastnight`, `guildkit` were built as developer inspection/testing verbs during Wave 4. In production player gameplay:
  - `channel_void` and `stabilize_crystal` must route exclusively through `cast` / `use` against the unified ability registry in `v5_commands.py`.
  - `bosses`, `champions`, `dungeons`, `lastnight`, `rollitem`, and `guildkit` must be restricted to Builder/Wizard CmdSets (`perm(Builder)`) and replaced for players by diegetic world surfaces (Valenholm Chronicle, town criers, Guild Masters, shop appraisers, and monster `consider`/`assess`).
- **Dual Skill/Guild Registry Overlap:** `world/prestige.py` holds an earlier 21-class / 130-skill prototype (`CLASSES`, `SKILLS`), while `world/wildchild_guild_tree.py` holds the canonical 145-guild / 271-ability tree (`WILDCHILD_GUILDS`, `WILDCHILD_SKILLS`, `WILDCHILD_SPELLS`). Consolidation into `wildchild_guild_tree.py` as the single source of truth is required so `train`, `skills`, `spells`, and `prestige` never disagree on mastery caps or costs.
- **Cross-Module Constant Drift (Exposed in Chapters 15 & 16):** `world/areas/hell.py` defines `FERRY_PENALTY_PCT = 25` (with `3%` discount per Moon-Silt down to `10%`), whereas `world/v4_core.py` defines `FERRY_BASE_XP_LOSS = 0.15` (with `5` Moon-Silt reducing to `0.10`). External reviewers should press on which constant is canonical when a player dies and takes the Cinder Ferry.

> **Adversarial Defense Questions (Chapter 1):**
> 1. If `v5_commands.py` registers `cast` and `use` while `commands/spells.py` and `commands/prestige.py` also define `cast` and `use`, how does Evennia CmdSet priority resolve collisions without silently shadowing legacy spells?
> 2. When a player types `use shape shift dragon` vs `cast dragon form`, how does the parser disambiguate multi-word skill names from multi-word targets?
> 3. What happens if a Wizard removes `v4_commands.py` from `DefaultCharacter` while automated test bots or player aliases still call `guildkit` or `assess`?


# Chapter 2: World Cycle, Three-Moon Submersion, Last Night Flood & World Memory

**Primary Modules:** `world/submersion_tide.py`, `world/last_night.py`, `world/world_memory.py`, `world/chronicle.py`, `world/newspaper.py`, `world/living_roads.py`

## 2.1 The 7-Day Three-Moon Cycle & +8-Hour Global Rotation
HOLM operates on a strict **168.0-hour (7-day) reboot cycle** governed by three orbital moons: **Silver Moon, Crimson Moon, Umbral Moon**. To ensure no single real-world timezone monopolizes reboot first-kills or Last Night summit bosses, every consecutive reboot shifts the reset timestamp forward by **+8 hours UTC** from the base `18:00 UTC` anchor:

```text
reset_hour_utc(cycle_n) = (18 + 8 * (cycle_n - 1)) mod 24
```

| Cycle # | Submersion Hour (UTC) | Phase Rotation | Weekly Narrative Chapter |
| --- | --- | --- | --- |
| Cycle 1 | 02:00 UTC | +0h shift | The Awakening |
| Cycle 2 | 10:00 UTC | +8h shift | The Awakening |
| Cycle 3 | 18:00 UTC | +16h shift | The Awakening |
| Cycle 4 | 02:00 UTC | +0h shift | The Awakening |
| Cycle 5 | 10:00 UTC | +8h shift | The Awakening |
| Cycle 6 | 18:00 UTC | +16h shift | The Awakening |

### Tidal Phases & Sea Level Elevation (`world/submersion_tide.py`)
- **Abyssal Low Tide Windows:** `7` windows per 168-hour cycle, spaced every `22.5` hours (each lasting `1.5` to `2.0` hours; note the `0.5h` discrepancy between `v4_core.LOW_TIDE_DURATION_HOURS = 1.5` and `submersion_tide.LOW_TIDE_WINDOW_HOURS = 2.0`). During Abyssal Low Tide, the sea floor exposes sunken ruins, seabed monsters, and Moon-Silt veins.
- **Convergence Warning:** Begins `12.0` hours before Submersion. Warnings broadcast at `(30, 10, 2)` minutes remaining.
- **Sweep & Drowning Damage:** Players caught below sea level take `10%` max HP sweep damage per wave and `20%` max HP drowning ticks before emergency evacuation to `valenholm_square`.

| Tidal Phase | Sea Level | World State Summary |
| --- | --- | --- |
| POST_FLOOD_DRAIN | 0.6 m | The Great Submersion has passed and the sea is draining off the land. Beaches and lowlands lie strew |
| NORMAL_TIDE | 0.0 m | The tide sits at its usual line. The islands keep their caverns, swamps, moors and peaks, and the ch |
| ABYSSAL_LOW_TIDE | -2.4 m | The Silver Moon and the Crimson Moon stand opposite each other and pull the sea apart. The ocean flo |
| CONVERGENCE_WARNING | 1.8 m | The Silver, Crimson and Umbral Moons climb toward alignment. Surf runs higher on every shore, harbou |
| GREAT_SUBMERSION | 9.0 m | The three moons stand aligned. The ocean rises and claims the islands, and when it drains away the w |

## 2.2 The Last Night Climbing Flood (Final 15 Minutes)
At cycle hour **167.75** (15.0 minutes before reboot), the **Last Night** climax begins. Rather than an instant server kick, the ocean climbs in **5 discrete waves** spaced **3.0 minutes** apart, raising the waterline by **+9.0 m per wave** up to the summit threshold (**>= 36.0 m**).

### Elevation Survival Tiers (`world/last_night.py`)
| Elevation Tier | Altitude Band | Flood Wave | Gameplay Effect |
| --- | --- | --- | --- |
|  | -10.0 to 0.0 m | 0 |  |
|  | 0.0 to 9.0 m | 1 |  |
|  | 9.0 to 18.0 m | 2 |  |
|  | 18.0 to 27.0 m | 3 |  |
|  | 27.0 to 36.0 m | 4 |  |
|  | 36.0 to 120.0 m | 5 |  |

### Tide-Risen Summit Bosses (Dynamic Party Scaling: 1 to 15 Players)
| Key | Boss Name | Base Lv | Summit Zone | Signature Mechanic |
| --- | --- | --- | --- | --- |
| silt_crowned_leviathan | The Silt-Crowned Leviathan |  |  |  |
| maelstrom_herald | Vaelor, the Maelstrom Herald |  |  |  |
| abyssal_tide_warden | The Abyssal Tide-Warden |  |  |  |
| brine_forged_colossus | The Brine-Forged Colossus |  |  |  |

## 2.3 Selective World Memory & The Valenholm Chronicle
Not everything resets at Submersion. `world/world_memory.py` enforces **3 Persistence Layers** so reboot-bound gear turns to ash while political dynasties, weapon pedigrees, and first-discovery honors survive across cycles:

| Persistence Layer | Rules & Carried State |
| --- | --- |
| weekly_ephemeral | {'survives_submersion': False, 'description': 'Wiped when the Three Moons align and the Great Submersion ends the reboot.', 'contents': ['leader kills of the current reboot', 'quest progress of the current reboot', 'loose ground loot', 'temporary character flags']} |
| carried_consequences | {'survives_submersion': True, 'description': 'Carried across reboots with controlled, bounded evolution.', 'contents': ['pack and boss leader succession', 'politics and Monarch loyalties', 'rare and Living weapon history']} |
| permanent_legacy | {'survives_submersion': True, 'description': 'Never wiped.', 'contents': ['True Prestige', 'Task Points and Wishes', 'Antique gear', 'First-Discoverer Chronicle']} |

- **Dynasty Escalation:** Surviving political leaders earn a `+3%` historical trait bonus and advance Dynasty steps every `25` deeds across `5` generational epithets.
- **Valenholm Chronicle & Broadsheet (`world/newspaper.py`):** Issues publish across a `7`-day cadence (Lowest Tide on Day `4`). Entries are strictly tagged as **`FACT`** (engine-verified kills, deicides, regicides), **`RUMOUR`** (player-submitted, `12` to `220` chars, rewarded `5` copper on verification), or **`PREDICTION`** (omen couplets drawn from `chronicle.py`). Both `newspaper.py` and `living_roads.py` filter submissions against `8` AI-slop markers to keep prose grounded.
- **Living Roads (`world/living_roads.py`):** Tracks road traffic (`quiet`, `moderate`, `busy`). Quiet roads spawn `5` named stalking beasts; players can leave road cairns (`5` to `120` chars) that persist until washed away by Submersion.

> **Adversarial Defense Questions (Chapter 2):**
> 1. Resolve the `LOW_TIDE_DURATION_HOURS = 1.5` (`v4_core.py`) vs `LOW_TIDE_WINDOW_HOURS = 2.0` (`submersion_tide.py`) mismatch: if a player enters the Exposed Seabed at minute 95, does the engine drown them or leave the seabed open?
> 2. Can a player exploit the Last Night summit boss scaling (`1` to `15` players) by solo-spawning the boss at party size 1 and then having 14 unpartied Dragon Lords walk into the room?
> 3. What prevents a player from spamming `submit_rumour` with alt accounts to farm the 5-copper verification reward?


# Chapter 3: Archipelago Topology, Island Ferries & Flagship Mega-Dungeons

**Primary Modules:** `world/island_ferries.py`, `world/content/dungeons_flagship.py`, `world/areas/manifest.json`

## 3.1 Archipelago Docks & 22 Bidirectional Ferry Routes
To eliminate dead-end island stranding and enable full archipelago exploration by both players and automated map-walker bots, `world/island_ferries.py` connects **9 verified docks** across **22 two-way ferry routes**. Players of **Level 1 to 5** ride every ferry **free of charge** (`fare_for_level(lvl) == 0`).

### Verified Ferry Docks (9 Docks)
| Dock Key | Dock Name | Island | Verified Room Key | Notes |
| --- | --- | --- | --- | --- |
| valenholm_docks | Valenholm Docks | valenholm |  | Long granite quays run along the north shore of Valenholm, crowded wit |
| verdant_holm_dock | Verdant Holm Ferry Dock | verdant_holm |  | A mossy pier juts from the jungle shore, with a curtain of flowering v |
| ravenmoor_dock | Ravenmoor Wharf | ravenmoor |  | A wharf of black timber, slick with weed, where iron bollards shaped l |
| sunward_cape_dock | Sunward Quay | sunward_cape |  | A sun bleached quay below the pale cliffs of Sunward Cape, busy with t |
| north_twin_holm_dock | North Holm Dock | north_twin_holm |  | A sturdy timber dock under the North Twin Holm lighthouse, where the t |
| south_twin_holm_dock | South Holm Dock | south_twin_holm |  | A low stone dock on South Twin Holm, with a corsair wreck rotting on t |
| frostmere_dock | Frostmere Anchorage | frostmere |  | An anchorage cut into the shore ice of Frostmere, where northern trade |
| gloomhollow_isle_dock | Gloomhollow Ferry Landing | gloomhollow_isle |  | A shaded landing on the Gloomhollow Isle shore, where a worn path lead |
| highmarch_dock | Highmarch Small Harbor | highmarch |  | A small harbor tucked into the wooded coast of Highmarch, quiet except |

### Complete Ferry Route Matrix (22 Routes)
| Origin Dock | Destination Dock | Target Island | Standard Fare | Crossing Time |
| --- | --- | --- | --- | --- |
| valenholm_docks | verdant_holm_dock | verdant_holm | 40 cp | 180 s |
| verdant_holm_dock | valenholm_docks | valenholm | 40 cp | 180 s |
| valenholm_docks | ravenmoor_dock | ravenmoor | 60 cp | 240 s |
| ravenmoor_dock | valenholm_docks | valenholm | 60 cp | 240 s |
| valenholm_docks | sunward_cape_dock | sunward_cape | 50 cp | 300 s |
| sunward_cape_dock | valenholm_docks | valenholm | 50 cp | 300 s |
| valenholm_docks | north_twin_holm_dock | north_twin_holm | 55 cp | 330 s |
| north_twin_holm_dock | valenholm_docks | valenholm | 55 cp | 330 s |
| valenholm_docks | south_twin_holm_dock | south_twin_holm | 55 cp | 345 s |
| south_twin_holm_dock | valenholm_docks | valenholm | 55 cp | 345 s |
| valenholm_docks | frostmere_dock | frostmere | 80 cp | 420 s |
| frostmere_dock | valenholm_docks | valenholm | 80 cp | 420 s |
| valenholm_docks | gloomhollow_isle_dock | gloomhollow_isle | 70 cp | 390 s |
| gloomhollow_isle_dock | valenholm_docks | valenholm | 70 cp | 390 s |
| valenholm_docks | highmarch_dock | highmarch | 75 cp | 400 s |
| highmarch_dock | valenholm_docks | valenholm | 75 cp | 400 s |
| sunward_cape_dock | north_twin_holm_dock | north_twin_holm | 15 cp | 60 s |
| north_twin_holm_dock | sunward_cape_dock | sunward_cape | 15 cp | 60 s |
| north_twin_holm_dock | south_twin_holm_dock | south_twin_holm | 15 cp | 75 s |
| south_twin_holm_dock | north_twin_holm_dock | north_twin_holm | 15 cp | 75 s |
| verdant_holm_dock | gloomhollow_isle_dock | gloomhollow_isle | 30 cp | 150 s |
| gloomhollow_isle_dock | verdant_holm_dock | verdant_holm | 30 cp | 150 s |

## 3.2 Four Flagship Mega-Dungeons (416 Total Rooms Across 16 Floors)
Each flagship dungeon spans **4 interconnected floors** with validated bidirectional exit graphs (`validate_dungeon_connectivity()`), a **Localized Gimmick** (strictly confined to that dungeon per the Global vs. Niche Mechanic Rule), an **Anchor Boss** with 6-second telegraphs, and a **Legendary Antique Vault**.

| Dungeon | Domain | Level Band | Floors / Rooms | Anchor Boss | Localized Gimmick | Vault Signature Relic |
| --- | --- | --- | --- | --- | --- | --- |
| The Sunken Ossuary of Valenholm | Valenholm | 1 to 15 | 4F / 104R | The Marrow-Cantor of Valenholm (Lv 15) | Candlelight Wards |  |
| The Weeping Spider-Halls of Korvath | Pinewood | 15 to 35 | 4F / 104R | Korvath, the Weeping Broodmother (Lv 35) | Silk Vibration Network |  |
| The Cloud-Spire of Aethelgard | Northern Mountain Peaks | 35 to 65 | 4F / 104R | Valerius, the Sky-Archon of Aethelgard (Lv 65) | Gale-Bridges and High-Ground Spire |  |
| The Crucible of the First Tide | Storm Crags | 65 to 100 | 4F / 104R | Ignis-Vael, the Crucible Warden (Lv 100) | Elemental Shift Chambers | Tide-Breaker Greatsword |

### Newbie Crystal Protection & Mentor Rules
- **Sunken Ossuary of Valenholm (Lv 1 to 15)** is flagged `newbie_crystal_zone = True`: veteran mentors may enter to guide newcomers, but `mentor_crystal_drop_rate` is suppressed to prevent high-level characters from strip-mining newbie crystal farms.
- **Crucible of the First Tide (Lv 65 to 100)** is the **only** zone in HOLM where harsh elemental-shift immunity applies (constructs and *Ignis-Vael* rotate Fire, Frost, Storm, and Tide wards clockwise). Every other zone in the world keeps single-element builds fully functional.

> **Adversarial Defense Questions (Chapter 3):**
> 1. What happens if a player boards a ferry during the final 30 seconds before Submersion when the crossing time exceeds the remaining cycle clock?
> 2. In `validate_dungeon_connectivity()`, are hidden/secret doors verified to be discoverable via `search` or `look`, or can a room pass graph connectivity while being practically invisible to players?
> 3. Can a Level 5 mule account act as a zero-cost cargo smuggler across all 22 ferry routes because `NEWBIE_FREE_FARE_MAX_LEVEL = 5` waives fares regardless of inventory weight?


# Chapter 4: Level 0 to 10 Newbie Experience, Achman the Judge & Universal Help

**Primary Modules:** `world/newbie_onboarding.py`, `world/achman_judge.py`, `world/help_entries.py`

## 4.1 The Under-2-Minute Path to First Kills
Classic MUDs lose most new players in the first 120 seconds due to blank prompts, opaque character creation, and zero directional signposting. HOLM's onboarding enforces a **78-column classic MUD frame** (`MUD_WIDTH = 78`) with:
1. **Curated 12-Race Arrival Menu + Full 27-Race Access:** Newcomers see `12` recommended starter races with plain-language trade-offs while retaining immediate access to all `27` starter races via `pickrace <race>` and `raceinfo <race>`.
2. **Immediate Starter Kit & Lodestone:** Every newcomer starts with race-appropriate gear plus an **Adventurers' Guild Lodestone** (bound permanently to Valenholm Adventurers' Guild Entrance) so getting lost never means restarting.
3. **5 Structured Level 0 to 10 Hunting Bands:**

| Level Band | Hunting Zone | Directions from Central Square | Target Monsters | Progression Goal |
| --- | --- | --- | --- | --- |
| Lv 0 to 2 |  |  | [{'key': 'gutter_vole', 'name': 'Gutter Vole', 'level': 1}, {'key': 'mossback_hare', 'name': 'Mossback Hare', 'level': 1}, {'key': 'dockyard_wharf_rat', 'name': 'Dockyard Wharf Rat', 'level': 2}] |  |
| Lv 3 to 4 |  |  | [{'key': 'drain_slimelet', 'name': 'Drain Slimelet', 'level': 3}, {'key': 'alley_mongrel', 'name': 'Alley Mongrel', 'level': 4}, {'key': 'barrow_bone_rat', 'name': 'Barrow Bone Rat', 'level': 4}] |  |
| Lv 5 to 6 |  |  | [{'key': 'cistern_centipede', 'name': 'Cistern Centipede', 'level': 5}, {'key': 'crypt_marrow_skeleton', 'name': 'Crypt Marrow Skeleton', 'level': 6}, {'key': 'hedgerow_poacher', 'name': 'Hedgerow Poacher', 'level': 6}] |  |
| Lv 7 to 8 |  |  | [{'key': 'tannery_skulk', 'name': 'Tannery Skulk', 'level': 7}, {'key': 'sewer_sump_toad', 'name': 'Sewer Sump Toad', 'level': 8}, {'key': 'pine_wolf_scout', 'name': 'Pine Wolf Scout', 'level': 8}] |  |
| Lv 9 to 10 |  |  | [{'key': 'grave_robber_cutpurse', 'name': 'Grave-Robber Cutpurse', 'level': 9}, {'key': 'nightsoil_goblin', 'name': 'Nightsoil Goblin', 'level': 10}, {'key': 'hobgoblin_pit_driver', 'name': 'Hobgoblin Pit-Driver', 'level': 10}] |  |

## 4.2 Non-Repeating Contextual Post-Kill Hints (9 Triggers)
Rather than dumping a 40-line tutorial wall at login, `world/newbie_onboarding.py` fires one concise, non-repeating hint after specific player milestones (tracked in a per-character `seen_hints` set):

| Trigger ID | Kind | Exact In-Game Hint Text |
| --- | --- | --- |
| first_kill | hint | [Hint] Type 'loot corpse' to claim coins and gear before the body cools. |
| low_hp_after_kill | hint | [Hint] Wounds run deep. Type 'rest' in a quiet room to recover, or 'warp' to return to Valenholm. |
| reached_level_2 | milestone | [Milestone] First Blood Earned (Level 2). Visit Achman east of the Entrance to 'advance', or 'ask achman where to hunt'. |
| reached_level_5 | milestone | [Milestone] Seasoned Novice (Level 5). Join a Guild southwest of the Entrance, then test The Sunken Ossuary Floor 1. |
| first_gear_drop | hint | [Hint] Dropped gear rolls variable stats. Inspect with 'look <item>', and take unidentified finds to a Sage ('appraise'). |
| first_moon_crystal | milestone | [Milestone] Moon-Crystal Claimed. Rare to Level 1 to 15 hunters; trade with veterans or crafters instead of selling cheap. |
| first_volatile_skill | hint | [Hint] Volatile skills hit harder but can misfire or splash. Watch the warning and type 'cs' ('cast stop') to abort. |
| first_champion_or_boss | milestone | [Milestone] Named Foe Felled. Answer 6-second boss telegraphs with 'dodge' or 'block', and ask a Psychic to 'assess' tough targets. |
| reached_level_10 | milestone | [Milestone] Outskirts Graduate (Level 10). Deeper Ossuary vaults and Level 10 Champion Packs await; 'ask achman where to hunt'. |

## 4.3 Achman the Judge & Universal `help` System
**Achman the Judge** (*Magistrate of Levels and Lorekeeper of Valenholm*) stands at **Level Room, east of Valenholm's Adventurers' Guild Entrance** and answers natural-language player questions via `achman <topic>` or `ask achman <topic>`.
- **Achman Knowledge Base:** Covers **6 indexed topics** (`aliases`, `voice`, `description`, `name`, `race`, `guild`).
- **Universal `help` Topics (10 core topics):**

| Help Topic Key | Summary Preview |
| --- | --- |
| newbie | {'summary': 'First 10 minutes: race, gear, first kills, Lv 0 to 10 path', 'body': ['HELP: NEWBIE (Levels 0 to |
| achman | {'summary': 'Consult Achman the Judge for routes, priorities, and lore', 'body': ['HELP: ACHMAN THE JUDGE', '- |
| commands | {'summary': 'Everyday movement, combat, and survival commands', 'body': ['HELP: COMMANDS', '------------------ |
| combat | {'summary': 'Core fighting, telegraphs, footwork, and Psychic assessment', 'body': ['HELP: COMBAT', '--------- |
| range | {'summary': 'Combat distance bands (close, mid, far) and footwork', 'body': ['HELP: RANGE BANDS', '----------- |
| volatile | {'summary': 'Volatile skills, upkeep, room splash, and cs (cast stop)', 'body': ['HELP: VOLATILE COMBAT & CAST |
| guilds | {'summary': 'The eight guilds and Stable vs. Volatile playstyles', 'body': ['HELP: GUILDS', '----------------- |
| loot | {'summary': 'Item stat rolls, Sage appraisal, and Moon-Crystals', 'body': ['HELP: LOOT & ECONOMY', '---------- |
| death | {'summary': 'What happens when you die in Hell and how to return', 'body': ['HELP: DEATH & HELL', '----------- |
| moons | {'summary': 'Three Moons, 7-day Great Submersion, and Exposed Seabed', 'body': ['HELP: THE THREE MOONS & SUBME |

> **Adversarial Defense Questions (Chapter 4):**
> 1. If a brand-new player ignores the `pickrace` prompt and immediately walks north into the city, what race stats and starter kit do they default to?
> 2. Once a player triggers all 9 post-kill hints, does `post_kill_feedback()` go completely silent, or can a player re-enable hints after reincarnating into a completely unfamiliar guild archetype (e.g., Fighter to Mind Flayer)?


# Chapter 5: Complete 30-Race Matrix (27 Starter + 3 Quest-Only Races)

**Primary Modules:** `world/race_traits_full.py`, `world/potions_and_scrolls.py`

Every race in HOLM is parsed directly from canonical Wildchild physiology and capability tables, converted strictly to **metric units** (`cm` and `kg`), and wired into combat damage resolution, XP gain, training caps, regeneration, Bard performances, and merchant pricing.

### Damage Modifier Constants (`world/race_traits_full.py`)
- `IMMUNE = 1.0` (100% reduction, floor `MIN_DAMAGE_AFTER_RESIST = 1`)
- `EXTREMELY_RESISTANT = 0.4` (-40% incoming damage)
- `RESISTANT = 0.2` (-20% incoming damage)
- `VULNERABLE = 0.2` (+20% incoming damage)
- `EXTREMELY_VULNERABLE = 0.35` (+35% incoming damage)
- **Mind Flayer Exception:** `MINDFLAYER_SPELL_MAX_PCT = 110%` (the sole race whose natural spell training ceiling exceeds 100% without a legendary elixir).

## 5.1 Complete 30-Race Specification Table
| Race | XP % | Skill / Spell Max | HP / SP Regen | Height / Mass | Charisma | Special Traits | Resistances (R) & Vulnerabilities (V) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Cromagnon | 106% | 90% / 70% | 1.00x / 0.55x | 165 cm / 83.5 kg | rather unattractive (-10) | stun_senseless | R: physical:40% ; V: magical:20% |
| Drow | 84% | 95% / 100% | 0.85x / 1.60x | 163 cm / 60.3 kg | fascinating (+20) | darkvision, heal_only_in_dark, instant_cast | R: unholy:20%, magical:20% ; V: holy:35% |
| Dwarf | 88% | 100% / 85% | 1.00x / 0.85x | 122 cm / 79.8 kg | average (+0) | darkvision, find_gold_or_gems, master_smith | R: poison:40%, physical:20% ; V: None |
| Elf | 95% | 95% / 95% | 1.00x / 1.60x | 157 cm / 51.3 kg | fascinating (+20) | darkvision, instant_cast, long_lived | R: None ; V: None |
| Ent | 90% | 90% / 95% | 1.00x / 1.60x | 234 cm / 171.0 kg | quite attractive (+10) | darkvision, photosynthesis, tree_kin | R: physical:40% ; V: fire:35% |
| Faerie | 97% | 95% / 100% | 0.85x / 1.60x | 71 cm / 7.3 kg | quite attractive (+10) | darkvision, wings_cannot_fly, party_heal | R: psionic:20%, magical:20% ; V: physical:20% |
| Gargoyle | 90% | 90% / 95% | 0.70x / 2.00x | 203 cm / 139.7 kg | rather unattractive (-10) | darkvision, stone_skin, hideous_stun | R: physical:20% ; V: None |
| Giant | 85% | 95% / 20% | 1.35x / 0.40x | 305 cm / 235.4 kg | rather unattractive (-10) | break_stun | R: physical:40% ; V: None |
| Gnome | 106% | 85% / 95% | 1.00x / 1.60x | 107 cm / 55.3 kg | average (+0) | darkvision, minor_protection, tinkerer | R: magical:20% ; V: None |
| Goblin | 104% | 95% / 60% | 1.00x / 0.70x | 142 cm / 72.6 kg | rather unattractive (-10) | darkvision, eat_corpses, swarm_strip | R: None ; V: magical:20% |
| Grorrark | 88% | 100% / 80% | 1.00x / 0.55x | 203 cm / 121.1 kg | average (+0) | darkvision, eat_corpses, roar | R: cold:20% ; V: fire:35% |
| Halfelf | 90% | 95% / 95% | 1.00x / 1.00x | 173 cm / 64.0 kg | quite attractive (+10) | darkvision, instant_cast, double_xp | R: None ; V: None |
| Hobbit | 99% | 100% / 75% | 1.00x / 0.55x | 97 cm / 36.7 kg | average (+0) | well_fed_dex | R: poison:20%, magical:20% ; V: None |
| Human | 100% | 95% / 95% | 1.00x / 1.00x | 173 cm / 79.8 kg | average (+0) | double_xp | R: None ; V: None |
| Kobold | 119% | 90% / 75% | 1.00x / 0.55x | 117 cm / 38.6 kg | quite repulsive (-15) | darkvision, eat_corpses, cowardly_flee | R: None ; V: asphyxiation:20%, fire:20%, cold:20%, psionic:20%, magical:20%, physical:20% |
| Leprechaun | 118% | 80% / 90% | 0.70x / 1.35x | 86 cm / 33.1 kg | quite attractive (+10) | dodge_teleport | R: magical:40% ; V: None |
| Lizardman | 87% | 95% / 90% | 1.00x / 1.00x | 193 cm / 115.2 kg | quite attractive (+10) | eat_corpses, aquatic, water_regen | R: None ; V: None |
| Mindflayer | 89% | 90% / 110% | 0.70x / 2.00x | 163 cm / 45.4 kg | totally repulsive (-20) | darkvision, eat_corpses, mind_torture, brain_eater | R: psionic:40% ; V: fire:20%, physical:20% |
| Minotaur | 92% | 100% / 50% | 1.15x / 0.40x | 211 cm / 125.2 kg | rather unattractive (-10) | thick_skin, gore_charge | R: physical:20% ; V: psionic:35% |
| Ogier | 87% | 95% / 60% | 1.00x / 0.55x | 305 cm / 221.8 kg | average (+0) | darkvision, repair_gear, stonemason | R: None ; V: None |
| Phoenix | 102% | 90% / 95% | 0.85x / 1.60x | 152 cm / 49.4 kg | quite attractive (+10) | darkvision, flight, fire_rebirth, flame_burst | R: fire:40% ; V: cold:35% |
| Snakeman | 98% | 95% / 100% | 0.85x / 2.00x | 132 cm / 49.4 kg | quite repulsive (-15) | darkvision, cold_blooded, sunrise_regen | R: poison:20% ; V: physical:20% |
| Thrikhren | 87% | 95% / 95% | 0.70x / 1.60x | 140 cm / 51.7 kg | average (+0) | darkvision, eat_corpses, natural_shell, corpse_brain_con | R: poison:20%, acid:20%, physical:20% ; V: None |
| Troll | 89% | 90% / 10% | 2.00x / 0.40x | 259 cm / 200.9 kg | quite repulsive (-15) | darkvision, eat_corpses, thick_skin, extra_regen | R: physical:20% ; V: None |
| Vampire | 82% | 95% / 100% | 0.85x / 1.60x | 191 cm / 78.5 kg | rather unattractive (-10) | darkvision, heal_only_in_dark, sunlight_vulnerability, blood_drinker | R: unholy:20%, magical:20% ; V: holy:35% |
| Vinnipier | 94% | 100% / 80% | 1.15x / 0.85x | 157 cm / 58.5 kg | fascinating (+20) | charm_coins | R: magical:40% ; V: None |
| Xorn | 94% | 90% / 25% | 1.15x / 0.55x | 254 cm / 196.9 kg | quite repulsive (-15) | darkvision, stone_affinity, dig_through_stone | R: cold:20%, physical:20%, fire:20% ; V: None |
| Celestial Mage [Quest] | 100% | 90% / 105% | 0.85x / 2.00x | 190 cm / 68.0 kg | fascinating (+20) | stun_or_spell_drain, starlight | R: None ; V: None |
| Ghyrdon [Quest] | 88% | 95% / 90% | 1.15x / 1.15x | 300 cm / 480.0 kg | rather attractive (+5) | darkvision, tree_kin, calm_animals | R: None ; V: fire:20% |
| Gnoll [Quest] | 92% | 100% / 75% | 1.15x / 0.85x | 200 cm / 115.0 kg | quite repulsive (-15) | darkvision, eat_corpses, pack_hunter, scent_tracking | R: None ; V: None |

### Charisma Scale & Economic / Social Hook (`CHARISMA_SCALE`)
| Charisma Label | Step & Modifier |
| --- | --- |
| totally repulsive | (-3, -20) |
| quite repulsive | (-2, -15) |
| rather unattractive | (-1, -10) |
| average | (0, 0) |
| rather attractive | (1, 5) |
| quite attractive | (2, 10) |
| fascinating | (3, 20) |

- **Faithful Lore Examples:** Kobold is `quite repulsive (-15)`, `119%` XP rate, `117 cm / 38.6 kg`, carrying 6 elemental vulnerabilities; Vampire is `rather unattractive (-10)`, not artificially glamorized.

> **Adversarial Defense Questions (Chapter 5):**
> 1. Does `apply_racial_damage_modifiers()` stack multiplicatively or additively with armor resistance, Abjurer wards, and `MAX_GLOBAL_SITUATIONAL_RESIST = 0.10`? Can a race with `EXTREMELY_RESISTANT (0.40)` reach 100% immunity via gear?
> 2. Since Kobold earns `119%` XP rate while Mind Flayer caps spells at `110%`, what stops every min-maxer from leveling to 100 as a Kobold and then paying a Healer to `reborn` into a Mind Flayer? (Answer audited in Chapter 15: `REBORN_XP_LOSS_RATE = 25%` + live-Healer-only gate.)
> 3. How does `MIN_DAMAGE_AFTER_RESIST = 1` interact with `IMMUNE = 1.0` against multi-hit DoT ticks? Does an "immune" creature still take 1 damage per tick and break stealth/sleep?


# Chapter 6: Wildchild 145-Guild Tree, 271 Abilities, 49 Working Masteries & 12 Synergies

**Primary Module:** `world/wildchild_guild_tree.py`

## 6.1 Tree Scale & Tier Breakdown
HOLM implements **145 guilds and sub-guilds** spanning **15 Alpha Trees** (the 14 classic Alpha guilds plus the *Order of the Trap Assassin*) and **10 freestanding guilds**, exposing **141 skills** and **130 spells** (**271 total abilities**).

| Guild Tier | Guild Count |
| --- | --- |
| Tier 1 | 24 |
| Tier 2 | 48 |
| Tier 3 | 52 |
| Tier 4 | 21 |

| Alpha Root / Category | Total Sub-Guilds in Tree |
| --- | --- |
| evoker | 12 |
| unraveller | 12 |
| necromancer | 11 |
| freestanding | 10 |
| warrior | 10 |
| weaver | 10 |
| abjurer | 9 |
| martial_artist | 9 |
| psychics | 9 |
| woodsman | 9 |
| acrobat | 8 |
| elemental | 8 |
| lurker | 8 |
| shapeshifter | 8 |
| druid | 7 |
| cosmologist | 5 |

## 6.2 Exact Mastery Scaling Formula (`compute_mastery_modifiers()`)
Unlike dummy mastery stats that do nothing, every one of the **49 masteries** in `MASTERY_LINKS` scales continuously from `0%` to `120%` (supporting over-cap mastery via Guild Trials, Anchor Bosses, Bard songs, Martial Artist *Inner Peace*, and Hell-Kissed Potions):

```text
ratio = clamp(skill_pct, 0.0, 120.0) / 100.0
power_mult         = 1.0 + sum(eff.power_mult * ratio)
mana_cost_mult     = max(0.35, 1.0 + sum(eff.mana_cost_mult * ratio))
cast_rounds_delta  = round(sum(eff.cast_rounds_delta * ratio)) if |raw| >= 0.5 else 0
duration_mult      = 1.0 + sum(eff.duration_mult * ratio)
resist_penetration = min(0.75, sum(eff.resist_penetration * ratio))
crit_chance_bonus  = min(0.50, sum(eff.crit_chance_bonus * ratio))
misfire_reduction  = min(0.50, sum(eff.misfire_reduction * ratio))
```

**Hard Safety Clamps:** Mana cost can never drop below **35% of base** (`0.35x`), resist penetration caps at **75%**, bonus crit chance caps at **+50%**, and misfire reduction caps at **-50%**.

## 6.3 Complete 49-Mastery Matrix (At 100% Skill)
| Mastery Slug | Power | Mana | Cast Spd | Duration | Res Pen | Crit | Misfire | Governed Abilities |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| avian_lore | +30% | +0% | +0.0r | +40% | +0% | +10% | -0% | shape_shift, call_for_eagle, call_for_falcon |
| brewing_lore | +38% | +0% | +0.0r | +40% | +0% | +0% | -0% | augment, brew_festival_mead, mix_firebreath_flask, pour_stout_round |
| canine_lore | +34% | +0% | +0.0r | +0% | +0% | +12% | -0% | shape_shift, bite_attack, call_for_wolf |
| crystal_efficiency | +40% | -28% | +0.0r | +0% | +18% | +0% | -0% | gem_blast, gem_flash, merge_power_crystals, drain_power_crystal |
| draconian_lore | +46% | -18% | +0.0r | +0% | +24% | +0% | -0% | shape_shift, caustic_cyclone |
| dragonfist | +42% | +0% | +0.0r | +30% | +20% | +0% | -0% | iron_palm, fists_of_elements, tiger_claw, dragon_possession (+1) |
| dreamweaving_lore | +40% | -18% | +0.0r | +50% | +0% | +0% | -0% | dream_of_delaeus, clairvoyance |
| enhance_abjuration | +38% | +0% | +0.0r | +0% | +0% | +0% | -8% | warding_veil, mirror_barrier, disrupt_arcana, runic_shield |
| enhance_healing | +36% | +0% | +0.0r | +40% | +0% | +0% | -0% | cure_light_wounds, cleanse_soul, consecrate_ground, consecrate_shield (+3) |
| feline_lore | +34% | +0% | +0.0r | +0% | +0% | +15% | -0% | shape_shift, claw_attack |
| fists_of_fury | +38% | +0% | +0.0r | +0% | +0% | +16% | -0% | unarmed_strike, punch, kick, nature_of_the_beast (+2) |
| lengthen_abjuration | +0% | -15% | +0.0r | +60% | +0% | +0% | -0% | warding_veil, mirror_barrier, disrupt_arcana, earthbind (+1) |
| lore_of_herbs | +35% | -15% | +0.0r | +30% | +0% | +0% | -0% | herb_gathering, find_herbs, willow_roots, regrowth (+1) |
| lore_of_the_elders | +34% | +0% | +0.0r | +35% | +0% | +0% | -8% | mind_lance, diffuse_magic, augment, clairvoyance |
| lore_of_the_soil_shaman | +36% | -22% | +0.0r | +35% | +0% | +0% | -0% | gaian_touch, regrowth, drain_soil_energy, call_for_dryad (+2) |
| lore_of_the_watchers | +34% | +0% | +0.0r | +45% | +0% | +0% | -0% | ethereal_shield, clairvoyance |
| mastery_of_air | +36% | -20% | +0.0r | +35% | +0% | +0% | -8% | air_shield, body_of_air, call_for_storm |
| mastery_of_alchemy | +42% | +0% | +0.0r | +35% | +0% | +12% | -0% | distill_healing_potion, alchemical_identify, graft_undead_bomb, brew_elixir |
| mastery_of_arms | +36% | +0% | +0.0r | +0% | +18% | +15% | -0% | charge, impale, singing_blade, blade_dance (+1) |
| mastery_of_beasts | +35% | -20% | +0.0r | +50% | +0% | +0% | -0% | call_for_wolf, call_for_falcon, call_for_bear, call_for_eagle (+1) |
| mastery_of_chi | +32% | +0% | +0.0r | +45% | +0% | +0% | -5% | focus_chi, chi_of_yin, inner_calm, split_essence (+1) |
| mastery_of_cosmology | +42% | -20% | +0.0r | +35% | +20% | +0% | -0% | starlight_bolt, moon_scrying, crimson_tide, silver_ward (+2) |
| mastery_of_defense | +30% | +0% | +0.0r | +50% | +0% | +0% | -0% | parry, shield_wall, iron_stance, biofeedback |
| mastery_of_earth | +38% | -18% | +0.0r | +0% | +16% | +0% | -0% | earthstaff, earth_quake |
| mastery_of_elements | +38% | -22% | +0.0r | +0% | +18% | +0% | -8% | fireball, chain_elemental_bolts, control_elemental_energy, black_mist (+3) |
| mastery_of_enchantment | +42% | -22% | +0.0r | +0% | +0% | +0% | -10% | enchant_armor, empower_weapon, enlarge_weapon, shrink_weapon (+4) |
| mastery_of_evocation | +44% | -20% | +0.0r | +0% | +22% | +12% | -8% | breath_of_magic, condition_orbit, acidic_spray, corrosive_cloud (+6) |
| mastery_of_fire | +40% | -18% | +0.0r | +0% | +20% | +0% | -0% | flame_blade, armor_of_flame, fireball |
| mastery_of_forging | +40% | +0% | +0.0r | +35% | +0% | +12% | -0% | repair_equipment, forge_weapon, temper_steel, armorsmithing |
| mastery_of_healing | +42% | -24% | -1.0r | +0% | +0% | +0% | -10% | cure_light_wounds, encourage_regeneration, avatar_regeneration, chant_of_the_high_priest (+2) |
| mastery_of_inquisition | +40% | -18% | +0.0r | +35% | +22% | +0% | -0% | dusk_brand, soul_flay, iron_penance, torment_seal (+3) |
| mastery_of_lava | +45% | -20% | +0.0r | +0% | +25% | +10% | -0% | mold_lava, eruption, magma_boulder, body_of_nether |
| mastery_of_mummification | +44% | -20% | +0.0r | +45% | +0% | +0% | -0% | preserve_corpse, combine_corpses, raise_mummy, parenga (+6) |
| mastery_of_navigation | +38% | -25% | +0.0r | +40% | +0% | +0% | -10% | create_navigation_stone, word_of_recall, guild_portal, create_shimmering_portal (+6) |
| mastery_of_poisons | +40% | +0% | +0.0r | +40% | +20% | +0% | -0% | distill_venom, coat_blade_poison, craft_gas_vial, venom_coat (+1) |
| mastery_of_rage | +40% | +0% | +0.0r | +35% | +0% | +12% | -0% | cry_of_the_berserker, resist_pain, bladed_fury, cleave (+2) |
| mastery_of_shadows | +42% | +0% | +0.0r | +0% | +18% | +18% | -0% | backstab, throat_strike, shadowstep, awaken_shadow (+3) |
| mastery_of_song | +38% | +0% | +0.0r | +45% | +0% | +0% | -0% | warsong, hymn_of_enlightenment, glory_of_kreativ, please_audience (+1) |
| mastery_of_traps | +42% | +0% | +0.0r | +35% | +0% | +14% | -0% | set_snare_trap, corrupt_lodestone, disarm_mechanism, tripwire_ambush |
| mastery_of_undeath | +42% | -22% | +0.0r | +35% | +22% | +0% | -8% | death_rites, repair_undead, raise_zombie, bone_ward (+11) |
| mastery_of_water | +36% | -20% | +0.0r | +40% | +0% | +0% | -0% | ice_pick, body_of_water |
| mental_tide | +38% | -22% | +0.0r | +0% | +20% | +0% | -0% | mind_lance, cytokinesis, diffuse_magic, clairvoyance (+1) |
| natural_weapon_lore | +34% | -18% | +0.0r | +35% | +0% | +0% | -0% | drumming_limbs, inner_walls, infuse_fire_power, infuse_lightning_power (+1) |
| quick_chant | +0% | -10% | -1.0r | +0% | +0% | +0% | -5% | ALL SPELLS |
| storytelling | +36% | +0% | +0.0r | +50% | +0% | +0% | -0% | allegory_of_athol, epic_of_endowment, please_audience |
| strengthen_abjuration | +34% | +0% | +0.0r | +0% | +16% | +0% | -0% | warding_veil, earthbind, runic_shield |
| talisman_ceremonies | +42% | -22% | +0.0r | +45% | +0% | +0% | -0% | create_ethereal_talisman, charge_talisman, charge_broom |
| ursine_lore | +38% | +0% | +0.0r | +35% | +0% | +0% | -0% | shape_shift, bite_attack, claw_attack, call_for_bear |
| weaponmaster | +35% | +0% | +0.0r | +0% | +0% | +14% | -2% | attack, strike, cleave, sunder_blow (+4) |

## 6.4 Twelve Emergent Cross-Skill Synergies
| Synergy | Participating Guilds / Skills | Emergent Interaction |
| --- | --- | --- |
| Vapor Body Resonance |  |  |
| Cloudburst Purge |  |  |
| Shining Purple Focus |  |  |
| Rotting Detonation |  |  |
| Embalmer's Graft |  |  |
| Steaming Magma Harness |  |  |
| Chalk Sigil Anchor |  |  |
| Banishment Snare |  |  |
| Sanctified Volatile Flask |  |  |
| Tavern Encore |  |  |
| Runed Temper |  |  |
| Silent Opening |  |  |

> **Adversarial Defense Questions (Chapter 6):**
> 1. Because `compute_mastery_modifiers()` sums `eff * ratio` linearly across ALL applicable masteries (including `applies_to_all_spells = True` masteries), what is the maximum achievable `power_mult` if a multiclassed caster stacks 4 overlapping spell masteries at 120%?
> 2. `cast_rounds_delta` rounds to an integer when `|raw| >= 0.5`. If a 1-round spell receives `cast_rounds_delta = -1`, does the combat loop clamp minimum cast time to 1 round, or does it allow infinite 0-round instant-cast loops?
> 3. Notice `compute_mastery_modifiers()` clamps `skill_pct` at `120.0`, whereas `potions_and_scrolls.py` sets `LEGENDARY_HARD_CAP_PCT = 125`. Does that extra 5% from a Hell-Kissed Potion get silently clipped by `_clamp_pct()` in `wildchild_guild_tree.py`?


# Chapter 7: Deep Dive, Snoop's 11-Branch Necromancer Tree

**Primary Module:** `world/wildchild_guild_tree.py` (`SNOOP_NECROMANCER_SPEC`)

Built directly from Snoop's canonical Necromancer guide (captured verbatim in our local DaranMadrox archive), HOLM's Necromancer is not a generic "summon skeleton" class. It is a **4-resource, corpse-economy, 11-subguild dark specialization tree** (**Resources:** preserved_corpses, bone_shards, soul_essence, familiar_xp).

- **Familiar Training Rule:** Undead familiars require only XP to train skills and study spells, never gold.
- **Reincarnation Warning:** Undead familiars perish if the Necromancer reincarnates without saving them first.

## 7.1 All 11 Necromancer Branches
| Classic Name | Tier | HOLM Order Name | Max Lv | Prerequisite |
| --- | --- | --- | --- | --- |
| Necromancer | T1 | Ossuary | 20 | None |
| Bone Mage | T2 | Marrow Weaver | 15 | 20 levels in Necromancer |
| Necroscope | T2 | Grave Speaker | 15 | 20 levels in Necromancer |
| Voodooist | T2 | Hex Binder | 15 | 20 levels in Necromancer |
| Dreadlord | T3 | Dread Sovereign | 15 | 10 levels in Bone Mage and 10 levels in Voodooist |
| Embalmer | T3 | Ash Embalmer | 15 | 10 levels in Necroscope and 10 levels in Voodooist |
| Scourge | T3 | Plague Scourge | 15 | 10 levels in Bone Mage, Necroscope, and Voodooist |
| Stygian Sorcerer | T3 | Stygian Adept | 15 | 10 levels in Bone Mage and 10 levels in Necroscope |
| Blood Brother | T4 | Crimson Kin | 15 | Senior Necromancer dark pact |
| Lords of Undeath | T4 | Monarch of Ash | 15 | 7 Dreadlord, 7 Embalmer, 9 Scourge, and 7 Stygian Sorcerer |
| High Lich | T4 | High Lich | 15 | Max Necromancer guild rank plus Lich Transformation ritual |

## 7.2 Undead Familiar Hierarchy (8 Familiars, Level Caps 35 to 75)
| Familiar | Level Cap | Combat Role | Signature Traits & Mechanics |
| --- | --- | --- | --- |
| walking_dead | 35 | starter fodder |  |
| skeletal_warrior | 40 | melee skirmisher |  |
| skeletal_mage | 40 | minor caster |  |
| zombie | 60 | disease infector |  |
| abomination | 75 | heavy tank (requires Combine Corpses) |  |
| mummy | 75 | damage martial artist |  |
| wraith | 75 | damage blaster |  |
| vampire | 75 | damage warrior |  |

## 7.3 Preserved-Corpse Flesh-Molding Rituals (7 Rituals)
Necromancers preserve slain monster corpses and mold them into enchanted flesh lumps that permanently augment their bound familiar for the current reboot cycle:

| Ritual | Corpse / Cost | Familiar Augmentation Effect |
| --- | --- | --- |
| parenga |  | strength |
| roro |  | constitution |
| torkaha |  | melee_fire_damage |
| kaha_o_tunana |  | elemental_resistances |
| pupuhi |  | eat_corpses |
| tauoranga |  | passive_healing |
| tumatarau |  | combat_healing_and_reflexes |

## 7.4 High Lich Capstone
- **Staff Polarity & Mechanics:** {'unlock_condition': 'Max Necromancer guild rank plus Lich Transformation ritual.', 'staff_polarity_flip': 'Guild staff flips from negative stat penalties to strong positive bonuses upon completion.', 'secret_spells': ['lich_reincarnate_thrall', 'lich_blood_mend']}
- **Two Secret High Lich Spells:** lich_reincarnate_thrall, lich_blood_mend (pet-reincarnation recovery and XP-to-familiar healing).

> **Adversarial Defense Questions (Chapter 7):**
> 1. Can a Necromancer harvest preserved corpses from a low-level newbie dungeon (e.g., 50 Salt-Rat corpses) to cheaply cap out Flesh-Molding bonuses on a Level 75 Abomination, or do rituals require minimum corpse level?
> 2. If a Zombie familiar spreads plague in a crowded room during a non-PK raid, does the secondary disease tick hit non-PK players and flag the Necromancer as an Outlaw?
> 3. When a High Lich casts the secret XP-heal spell on their familiar, can they drain themselves below their current level threshold?


# Chapter 8: Deep Dive, Shapeshifter Dragon Lord Meta

**Primary Modules:** `world/wildchild_guild_tree.py`, `world/v5_commands.py`

## 8.1 Core Identity: Super-Tank + Massive DPS (NOT a Glass Cannon)
A critical correction locked directly from Sebastian's Islands of Myth veteran knowledge: **Dragon Lord (Tier 4 Shapeshifter)** is **NOT** a glass cannon. In dragon form (invoked strictly via the unified skill/spell grammar `use shape shift dragon` / `use reverse transformation`, never a bespoke `dragonlord` command), a Dragon Lord is both a **brutal super-tank** and an **overwhelming melee/breath DPS engine**.

### The Three Hard Balancing Trade-Offs
1. **Brutal XP Penalty:** Dragon form slashes earned XP to a tiny fraction. Nobody levels in Dragon Lord; players level in other forms or guilds and shift into Dragon exclusively for high-tier **equipment boss hunting**.
2. **Hard Party Refusal (`can_join_party = False`):** Dragons **cannot join or lead a party**. Attempting `party join` or `party invite` while shifted into dragon form is hard-rejected by the engine. Because they cannot enter a party, they cannot act as a traditional Healer + Abjurer party tank (party-targeted heals and party-only shields do not land on unpartied Dragons).
3. **The Unpartied Multi-Dragon + Bard Equipment Raid Meta:** Because Dragons sustain themselves through sheer super-tank durability, endgame equipment runs consist of **multiple unpartied Dragon Lords packing the same boss room**, tearing the boss down through raw stacked DPS, and splitting the dropped equipment afterward by player agreement. **Only a Bard** can meaningfully buff an entire unpartied Dragon pack, because Bard songs operate as **room-wide auras** rather than party-restricted buffs.

## 8.2 Complete Shapeshifter Guild Tree (8 Guilds)
| Classic Name | Tier | HOLM Name | Max Lv | Prerequisite |
| --- | --- | --- | --- | --- |
| Shapeshifter | T1 | Skinchanger | 20 | None |
| Animal Tamer (Shapeshifter) | T2 | Pack Binder | 15 | 20 levels in Shapeshifter |
| Bestial Seccedaneum | T2 | Feral Aspect | 15 | 20 levels in Shapeshifter |
| Savager | T2 | Fang Reaver | 15 | 20 levels in Shapeshifter |
| Animal Healer | T3 | Kin Mender | 15 | 10 levels in Animal Tamer and Bestial Seccedaneum |
| Animal Trainer (Shapeshifter) | T3 | Alpha Trainer | 15 | 10 levels in Animal Tamer and 10 in Bestial Seccedaneum or Savager |
| Beast Lord | T3 | Prime Beast | 15 | 10 levels in Bestial Seccedaneum and 10 levels in Savager |
| Dragon Lord | T4 | Wyrmshifter | 15 | 10 levels in Animal Healer, Animal Trainer, and Beast Lord |

- **Dragon Lord Abilities:** `draconian_lore`, `shape_shift` / `caustic_cyclone`

> **Adversarial Defense Questions (Chapter 8):**
> 1. If 6 unpartied Dragon Lords attack the same equipment boss, who gets loot-claim rights on the corpse when it dies? Highest cumulative damage, last hit, or free-for-all floor drop?
> 2. If a player joins a party in human form and *then* shifts into Dragon form inside the boss room, does `use shape shift dragon` automatically eject them from the party or block the transformation?
> 3. Since Bard songs buff the entire room, does a Bard standing in a room with 8 unpartied Dragons receive boss aggro from song threat, and how do they survive without a party tank guarding them?


# Chapter 9: Emergent Combat Loop, Range Bands, Volatile Upkeep & `cs` Abort

**Primary Modules:** `world/v4_core.py`, `world/combat_depth.py`, `world/tactical_combat.py`

## 9.1 The Emergent Active-vs-Idle Throughput Gap (500-Round Monte Carlo Proof)
HOLM forbids artificial global XP bonuses for "active play." Instead, every guild pairs a **Predictable** baseline ability (`50.0` base damage, `8.0` resource cost, zero misfire) with a **Volatile** reactive ability that spikes damage when the player reads telegraphs, manages range bands, and maintains upkeep, but fizzles or backfires if spammed blindly.

Running `v4_core.compare_guild_playstyles(guild, rounds=500, seed=42)` live against the codebase yields:

| Core Guild | Idle / Round | Blind Spam / Round | Active Reactive / Round | Idle / Active Ratio | Blind / Active Ratio |
| --- | --- | --- | --- | --- | --- |
| evoker | 50.00 | 20.10 | 102.54 | 48.8% | 19.6% |
| fighter | 50.00 | 8.68 | 93.99 | 53.2% | 9.2% |
| knight | 50.00 | 8.68 | 93.16 | 53.7% | 9.3% |
| rogue | 50.00 | 20.00 | 96.90 | 51.6% | 20.6% |
| martial_artist | 50.00 | 22.50 | 109.30 | 45.8% | 20.6% |
| psychic | 50.00 | 59.93 | 96.00 | 52.1% | 62.4% |
| healer | 50.00 | 49.20 | 102.04 | 49.0% | 48.2% |
| ranger | 50.00 | 71.28 | 105.00 | 47.6% | 67.9% |

**Result:** Idle scripting achieves **45.8% to 53.7%** of active throughput across all 8 core archetypes, and blind volatile spamming collapses to **9.2% to 67.9%** due to backfires and resource starvation.

## 9.2 Three-Band Metric Range System (`world/combat_depth.py`)
Combat tracks relative distance across **3 discrete metric bands** (`advance`, `stepback`, `hold`):

| Range Band | Distance (m) | Tactical Description |
| --- | --- | --- |
| CLOSE | (1, 2) m | {'min_m': 1, 'max_m': 2, 'prose': "within arm's reach, 1 to 2 m"} |
| MID | (3, 7) m | {'min_m': 3, 'max_m': 7, 'prose': 'a few strides apart, 3 to 7 m'} |
| FAR | (8, 20) m | {'min_m': 8, 'max_m': 20, 'prose': 'across the chamber, 8 to 20 m'} |

### Range Fit Multipliers & Whiff Risk
- **Stable Abilities:** Exact band = `1.00x`; 1 band off = `0.95x`; 2 bands off = `0.90x` (0% whiff).
- **Volatile Abilities:** Sweet spot = `1.35x` to `1.60x`; 1 band off = `0.55x` with `25%` whiff chance; 2 bands off = `0.35x` with `50%` whiff chance.
- **Backfire & Room Splash:** Unchecked volatile backfire deals `50%` self-damage and splashes **`40%`** damage onto valid room bystanders (`room_splash_candidates()`).
- **Berserker Target-Slip Hazard:** If a Berserker's target dies mid-swing during an unchecked rage swing, the swing can slip onto an ally at `85%` damage unless aborted.
- **`cs` (`cast stop`) Emergency Abort:** Players have a **`3.0 s`** reaction window to type `cs` (paying `8.0` recovery resource) to cancel a volatile spell or slipping rage swing before it splashes allies or neutral townsfolk.

## 9.3 Volatile Resource Upkeep Specs (9 Archetypes)
| Archetype | Volatile Resource | Drain / Round | Upkeep Action | Neglect Consequence |
| --- | --- | --- | --- | --- |
| void_evoker | Void Charge | 6.0/rnd | channel_void, stabilize_crystal (+45.0, 12.0 SP) | Flicker 22% / Dropout 10% |
| knight | Battle Momentum | 10.0/rnd | brace (+35.0, 0.0 SP) | Flicker 12% / Dropout 5% |
| fighter | Battle Momentum | 10.0/rnd | brace (+35.0, 0.0 SP) | Flicker 12% / Dropout 5% |
| rogue | Shadow Rhythm | 8.0/rnd | shift_guard (+40.0, 0.0 SP) | Flicker 15% / Dropout 6% |
| martial_artist | Shadow Rhythm | 8.0/rnd | shift_guard (+40.0, 0.0 SP) | Flicker 15% / Dropout 6% |
| psychic | Mental Polarity | 5.0/rnd | attune (+40.0, 0.0 SP) | Flicker 18% / Dropout 8% |
| evoker | Elemental Surge | 6.0/rnd | attune (+40.0, 8.0 SP) | Flicker 16% / Dropout 7% |
| healer | Grace Focus | 6.0/rnd | attune (+40.0, 8.0 SP) | Flicker 12% / Dropout 5% |
| ranger | Hunter Focus | 6.0/rnd | attune (+40.0, 0.0 SP) | Flicker 12% / Dropout 5% |

## 9.4 Defensive Stances, Boss Telegraphs & CC Immunity
- **Combat Round Cadence:** `ROUND_SECONDS = 3.0 s`; Boss telegraphs warn for `2` rounds (`6.0 s`).
- **Defensive Stances (`VALID_STANCES`):** `block`, `dodge`, `balanced`; active defense skills: `dodge`, `block`, `parry`; parry slider `0%` to `80%`.
- **CC Immunity & Monster Regen:** Crowd-control grants `3` rounds of post-CC immunity; monsters wait `60.0 s` after taking damage before regenerating (`can_monster_regenerate()`).

> **Adversarial Defense Questions (Chapter 9):**
> 1. In a multi-monster room, is a player's range band (`CLOSE`/`MID`/`FAR`) tracked globally per room or individually per monster? If per room, can a tank hold a boss at `FAR` while an archer shoots it?
> 2. If a player scripts a client trigger to fire `cs` automatically whenever the engine prints a volatile instability warning, does `DEFAULT_ABORT_WINDOW_SECONDS = 3.0` trivialize volatile risk for trigger-bot users?
> 3. What happens when a player runs out of resource to pay `CAST_STOP_RECOVERY_COST = 8.0`? Are they forced to eat the backfire and splash the room?


# Chapter 10: Opt-In PK, Volatile Manslaughter, Outlaw Flag, City Reputation & Charisma

**Primary Modules:** `world/combat_depth.py`, `world/core_scales_and_artifacts.py`, `world/race_traits_full.py`, `world/city_quests.py`

## 10.1 Opt-In PK vs. The Volatile Manslaughter Loophole
HOLM is **opt-in PK by default**: peaceful players cannot be directly targeted by `kill <player>` or single-target hostile spells from other players unless both parties carry an active PK Hunter flag. However, **unchecked volatile magic and corrupted traps obey physical world law**:
- **Room-Wide Volatile Splash:** If a caster fails to `cs` (`cast stop`) an unstable volatile spell within the 3.0-second warning window, the backfire splashes `40%` damage across `room_splash_candidates()`.
- **Corrupted Trap Lodestone Manslaughter:** Hurling a Corrupted Trap Lodestone at a non-PK player and banishing them into a lethal boss lair where they die triggers the same **Manslaughter Outlaw** rule.
- **Consequence (Outlaw Flag):** Causing the death of a non-PK player via volatile splash, Berserker target-slip, or trap-lodestone banishment immediately flags the perpetrator as **OUTLAW**. Valenholm City Guards turn permanently hostile on sight until the Outlaw clears their bounty through penance, exile survival, or Submersion reset.

## 10.2 Alignment vs. City Reputation vs. Charisma (Three Distinct Axes)
External reviewers often conflate these three variables; in HOLM they are orthogonal:
1. **Alignment (`-1000` to `+1000`, 11 Tiers):** Moral/cosmic polarity (from *Demonic* to *God Like*). Governs holy/unholy spell scaling, Necromancer/Paladin restrictions, and Pantheon favor.
2. **City Reputation (Dual-Extreme Quest Axis):** Measures standing with Valenholm civic factions. Crucially, **BOTH extremes carry distinct gameplay value**:
   - *High Reputation* unlocks civic charters, reduced shop spreads, and **Bard pub gigs** (where high Charisma + high City Reputation multiplies tavern tips and buffs).
   - *Low / Outlaw Reputation* triggers aggravated City Guards, turning Valenholm itself into a high-stakes stealth/survival arena with dedicated **Outlaw survival quests** and black-market fences.
3. **Charisma (`-15` to `+15`, 7 Racial Tiers):** Driven by racial physiology (e.g., Kobold `quite repulsive -15`, Elf `rather attractive +10`, Vampire `rather unattractive -10`) plus gear/buffs. Scales merchant buy/sell spreads, Bard song tips, and NPC persuasion checks.

> **Adversarial Defense Questions (Chapter 10):**
> 1. Can a griefer intentionally stand at 1 HP in a dungeon next to an Evoker casting a volatile spell, die to the 40% splash, and force the Evoker into an unwanted Outlaw flag ("splash-baiting")?
> 2. If a Trap Assassin banishes a non-PK player into a boss room and the victim survives for 45 seconds before dying to a *different* monster two rooms away, how long does the manslaughter attribution window persist?
> 3. What stops an Outlaw from dying intentionally to a friend or alt to clear their bounty immediately?


# Chapter 11: Potions, Scrolls, Dynamic Cooldowns & Legendary Over-Cap Elixirs

**Primary Module:** `world/potions_and_scrolls.py`

## 11.1 Three Independent Cooldown Lanes & Dynamic Formula
Consumables never share one global lockout. Instead, HOLM separates them into **3 independent lanes**: potion, scroll, legendary_elixir.

```text
effective_cooldown_s = clamp(
    base_cooldown_s * (1.0 + sum(active_modifier.pct / 100.0)),
    COOLDOWN_FLOOR_S (3.0 s),
    COOLDOWN_CEILING_S (300.0 s)
)
```

### Complete Consumable Catalog (18 Items: 9 Potions, 6 Scrolls, 3 Legendary Elixirs)
| Item Name | Category | Lane | Base CD | Mass | Value | Effects |
| --- | --- | --- | --- | --- | --- | --- |
| Minor Healing Potion | potion | potion | 12.0 s | 0.15 kg | 8 cp | heal_hp=25 |
| Lesser Healing Potion | potion | potion | 15.0 s | 0.2 kg | 20 cp | heal_hp=60 |
| Healing Potion | potion | potion | 18.0 s | 0.3 kg | 45 cp | heal_hp=120 |
| Greater Healing Potion | potion | potion | 22.0 s | 0.4 kg | 110 cp | heal_hp=260 |
| Superior Healing Potion | potion | potion | 28.0 s | 0.45 kg | 280 cp | heal_hp=520 |
| Mana Draft | potion | potion | 15.0 s | 0.2 kg | 22 cp | restore_mana=50 |
| Greater Mana Elixir | potion | potion | 24.0 s | 0.35 kg | 120 cp | restore_mana=160 |
| Stamina Tonic | potion | potion | 15.0 s | 0.25 kg | 18 cp | restore_stamina=80 |
| Venombane Antidote | potion | potion | 20.0 s | 0.2 kg | 30 cp | cure=['poison', 'venom'], heal_hp=10 |
| Scroll of Mending | scroll | scroll | 20.0 s | 0.05 kg | 25 cp | heal_hp=70 |
| Scroll of Greater Healing | scroll | scroll | 30.0 s | 0.08 kg | 130 cp | heal_hp=280 |
| Scroll of Cleansing | scroll | scroll | 25.0 s | 0.05 kg | 60 cp | cure=['poison', 'venom', 'curse', 'disease'] |
| Scroll of Restoration | scroll | scroll | 35.0 s | 0.08 kg | 160 cp | heal_hp=150, restore_mana=80, restore_stamina=60 |
| Scroll of Valenholm Recall | scroll | scroll | 60.0 s | 0.05 kg | 90 cp | recall=Valenholm |
| Scroll of Stone Ward | scroll | scroll | 45.0 s | 0.06 kg | 75 cp | buff=stone_ward, damage_reduction_pct=20, duration_s=60.0 |
| Hell-Kissed Potion | legendary_elixir | legendary_elixir | 240.0 s | 0.5 kg | 5000 cp | overcap_pct=10, overcap_kind=chosen, duration=permanent |
| Moon-Forged Draught | legendary_elixir | legendary_elixir | 240.0 s | 0.4 kg | 3000 cp | overcap_pct=5, overcap_kind=skill, duration=until_reboot |
| Archon Ichor | legendary_elixir | legendary_elixir | 240.0 s | 0.4 kg | 3200 cp | overcap_pct=5, overcap_kind=spell, duration=until_reboot, mana_surge_mult=2.0, mana_surge_s=120.0 |

### All 7 Cooldown Buffs & Debuffs (`KNOWN_MODIFIERS`)
| Modifier Key | Display Label | CD Delta | Affected Lanes |
| --- | --- | --- | --- |
| alchemist_satchel | Alchemist satchel | -20% | potion, legendary_elixir |
| quick_hands_buff | Quick hands | -15% | ALL LANES |
| scribe_focus_buff | Scribe focus | -20% | scroll |
| frost_chill_debuff | Frost chill | +30% | ALL LANES |
| potion_sickness | Potion sickness | +40% | potion, legendary_elixir |
| boss_ward_suppression | Boss ward suppression | +50% | ALL LANES |
| curse_of_slow_blood | Curse of slow blood | +25% | ALL LANES |

## 11.2 Hell-Kissed Potion & Permanent Over-Cap Rules
- **Base Racial Cap:** Every race caps skills and spells per `RACIAL_TRAINING_CAPS` (e.g., Human 100/100, Mind Flayer 90/**110**).
- **Legendary Over-Cap Elixirs:** Drinking a **Hell-Kissed Potion** grants a permanent **+10% over-cap ceiling** on a chosen skill or spell (maximum total over-cap bonus `MAX_OVERCAP_BONUS_PCT = 15%`, hard absolute cap **`LEGENDARY_HARD_CAP_PCT = 125%`**).
- **Reboot-Scoped vs. Permanent Elixirs:** Temporary reboot over-caps are cleared cleanly at Submersion via `expire_reboot_overcaps()`, whereas permanent Hell-Kissed slots survive Submersion.

> **Adversarial Defense Questions (Chapter 11):**
> 1. If a player stacks `alchemist_satchel (-20%)` and `quick_hands_buff (-15%)` on a `12.0 s` Minor Healing Potion, the cooldown drops to `7.8 s`. Can an Alchemist chug healing potions faster than a low-tier boss DPS?
> 2. `compute_effective_cap()` allows up to `125%`, while `wildchild_guild_tree.py` clamps mastery evaluation at `120%`. Which module is authoritative for the 121% to 125% band?
> 3. Do buffs and debuffs combine additively (`-20% + 50% = +30%`) or multiplicatively (`0.8 * 1.5 = 1.20`)? (Code confirms **additive** sum before floor/ceiling clamp.)


# Chapter 12: Alchemy, Poisoncraft, Bartender Crafting, Grafting & Undead Bombs

**Primary Module:** `world/alchemy_crafting.py`

## 12.1 Three Crafting Guilds, 22 Recipes, 25 Reagents & 4 Quality Tiers
Crafting combines **primary guild skill + mastery skill** to roll output quality across **4 tiers** (flawed, standard, potent, masterwork), scaling potency and duration. Failed high-difficulty brews trigger guild-specific `BACKFIRE_PROFILES`.

| Recipe Name | Guild | Tier / Diff | Reagents | Delivery | Effect Summary |
| --- | --- | --- | --- | --- | --- |
| Spiced Valenholm Ale | bartender | T1 (Diff 18) | valenholm_malt x1, golden_hops x1, crystal_water x1 | Drink / Apply | Warm amber ale spiced with clove and hops; steadies tired legs between runs. |
| Ironbelly Courage Stout | bartender | T2 (Diff 32) | valenholm_malt x2, oak_aged_rum x1, golden_hops x1 | Drink / Apply | Thick black stout laced with dark rum that steels fighters against terror. |
| Morning Clear Hangover Cure | bartender | T1 (Diff 24) | ginger_root x1, mint_sprig x1, crystal_water x1, charcoal_dust x1 | Drink / Apply | Biting ginger-and-mint draft that wipes away liquor fog and potion nausea. |
| Valenholm Festival Honey Mead | bartender | T2 (Diff 36) | honeycomb x2, golden_hops x1, crystal_water x1 | Drink / Apply | Sweet golden mead poured during Valenholm street gigs to loosen coin purses. |
| Hearthfire Reserve Brandy | bartender | T2 (Diff 45) | oak_aged_rum x2, ember_pepper x1, honeycomb x1 | Drink / Apply | Burnished cellar spirit that keeps frostbite out of bones on mountain roads. |
| Bartender's Firebreath Flask | bartender | T2 (Diff 48) | oak_aged_rum x1, ember_pepper x2, reinforced_flask x1 | Throwable, AoE 3.0 m, Dmg:fire | High-proof spiced liquor sealed in a throwing flask that erupts in a 3 m fireball. |
| Minor Healing Potion | alchemy | T1 (Diff 15) | silverleaf_herb x1, crystal_water x1, glass_vial x1 | Throwable, Dmg:holy | Clear crimson vial that mends living flesh and sears undead on contact. |
| Healing Potion | alchemy | T2 (Diff 35) | silverleaf_herb x2, crystal_water x1, glass_vial x1 | Throwable, Dmg:holy | Bright ruby restorative draft; shatters in white positive energy against the dead. |
| Greater Healing Potion | alchemy | T3 (Diff 60) | silverleaf_herb x3, moon_dew x1, crystal_water x1, glass_vial x1 | Throwable, Dmg:holy | Luminous crimson elixir brewed with Three-Moons Dew for severe wounds or undead foes. |
| Clear Mana Draft | alchemy | T2 (Diff 32) | moon_dew x1, crystal_water x1, glass_vial x1 | Drink / Apply | Cool sapphire draft that refills spent spell reserves. |
| Frostward Resistance Elixir | alchemy | T2 (Diff 44) | frost_moss x2, crystal_water x1, glass_vial x1 | Drink / Apply | Chilled silvery draft that shields skin against both flame and bitter cold. |
| Silveredge Transmutation Oil | alchemy | T2 (Diff 52) | silver_filings x2, moon_dew x1, glass_vial x1 | Drink / Apply | Quicksilver oil brushed onto steel to bite ghosts, lycanthropes, and stone hide. |
| Holy Splash Undead Bomb | alchemy | T3 (Diff 55) | sanctified_salt x2, silver_filings x1, silverleaf_herb x2, reinforced_flask x1 | Throwable, AoE 5.0 m, Dmg:holy | Pressurized holy restorative bomb that blasts every undead within 5 m and mists livin |
| Volatile Acid Flask | alchemy | T2 (Diff 46) | corrosive_bile x2, sulfur_powder x1, reinforced_flask x1 | Throwable, Dmg:acid | Fuming green flask that eats straight through plate seams and shield straps. |
| Hell-Kissed Over-Cap Catalyst | alchemy | T4 (Diff 82) | hellfire_cinder x1, moon_dew x2, void_shard x1, reinforced_flask x1 | Drink / Apply | Seething mythic catalyst capable of pushing a trained skill or spell past racial limi |
| Viper Blade Venom | poisoncraft | T1 (Diff 25) | viper_gland x1, glass_vial x1 | Throwable, Dmg:poison | Thin emerald oil that keeps blade wounds bleeding and burning. |
| Hobble Cripple Paste | poisoncraft | T2 (Diff 38) | widow_silk_sac x1, viper_gland x1, glass_vial x1 | Throwable, Dmg:poison | Thick spider-gland paste that locks tendons and slows counterattacks. |
| Mindleech Mana-Burn Venom | poisoncraft | T2 (Diff 48) | nightshade_extract x2, viper_gland x1, glass_vial x1 | Throwable, Dmg:poison | Violet caster-bane coating that scrambles focus and drains mana every round. |
| Gravechill Anti-Heal Oil | poisoncraft | T3 (Diff 54) | shadow_ash x1, nightshade_extract x1, viper_gland x1, glass_vial x1 | Throwable, Dmg:poison | Cold dark blade oil that spoils healing spells and regenerative hides. |
| Choking Miasma Gas Vial | poisoncraft | T2 (Diff 44) | sulfur_powder x2, charcoal_dust x1, nightshade_extract x1, reinforced_flask x1 | Throwable, AoE 4.0 m, Dmg:poison | Shatters into a 4 m yellow-black cloud that blinds eyes and seizes lungs. |
| Widow Antidote Neutralizer | poisoncraft | T2 (Diff 30) | widow_silk_sac x1, charcoal_dust x1, mint_sprig x1, crystal_water x1 | Drink / Apply | Chalky pale serum that neutralizes spider, snake, and wyvern toxins fast. |
| Refined Wyvern Toxin | poisoncraft | T4 (Diff 72) | wyvern_stinger x1, widow_silk_sac x1, corrosive_bile x1, glass_vial x1 | Throwable, Dmg:poison | Distilled amber wyvern venom that boils blood and eats through tough scales. |

## 12.2 Ten Graft Modifiers & Weaponized Consumables
Any compatible concoction can be augmented via `graft_concoction()` using **10 graft catalysts**:

| Graft Name | Catalyst Reagent | Compatible Targets | Grafted Behavior |
| --- | --- | --- | --- |
| Lesser Undead Bomb |  |  | A hasty holy splash bomb grafted from a minor healing vial and blessed salt. |
| Holy Splash Undead Bomb |  |  | Sanctified salt pressurizes a healing potion into a radiant AoE bomb that ruins undead. |
| Holy Splash Undead Bomb |  |  | Silver filings suspended in healing draft burst into razor-bright positive energy. |
| Greater Holy Undead Bomb |  |  | Heavy radiant glass charge that clears crypt packs and bathes living allies in restorative mist. |
| Chilled Restorative Tonic |  |  | Cool blue-red draft that mends wounds and wraps the drinker in brief fire resistance. |
| Volatile Void Draught |  |  | Crackling violet mana draught that charges Void Focus at the risk of arcane feedback. |
| Soul-Rot Blade Oil |  |  | Ash-darkened venom that eats flesh and blocks enemy healing. |
| Dragonbreath Shot |  |  | Fiery Valenholm bar shot granting raw strength or erupting as a thrown flame cone. |
| Blistering Wyvern Bomb |  |  | Pressurized wyvern-and-sulfur bomb that coats a 4.5 m zone in armor-eating venom. |
| Hell-Tempered Ward Elixir |  |  | Steaming obsidian draft balancing extreme frost and infernal heat. |

### Signature Emergent Interactions
1. **Weaponized Healing Potions:** Throwing a standard Healing Potion (`throw_consumable()`) at a living ally heals them at range; throwing the exact same vial at an **Undead** deals tier-scaled **holy damage**.
2. **Undead Bombs:** Grafting a Healing Potion with **Sanctified Salt** or **Silver Filings** creates an **Undead Bomb** that detonates across the room, blasting every Undead with AoE holy damage while misting living allies with a light restorative heal.
3. **Spiked Tavern Rounds (Bartender + Poisoncraft):** A Bartender festival mead amplifies a Bard tavern gig and City Reputation, while a Poisoncrafter can slip *Loose-Tongue Tincture* into an unattended mug to inflict +25% volatile spell misfire risk or leak the drinker last chalk sigil room.
4. **Lantern Oil + Firebreath Slick:** Dropping a lit oil lantern and smashing a Bartender Firebreath Flask ignites the floor for 3 rounds, scorching beasts/trolls and forcing `CLOSE` combatants to step back or burn.

> **Adversarial Defense Questions (Chapter 12):**
> 1. Does an Undead Bomb thrown in a room containing a friendly Necromancer Undead Familiar damage the friendly familiar? If yes, does it trigger PvP aggro or Outlaw status?
> 2. Can a low-level character with 0 Alchemy skill throw a masterwork Undead Bomb crafted by a Level 90 Alchemist for full Level-90 AoE damage?
> 3. What is the maximum number of reagents a player can stack in inventory before metric weight limits (`weight_kg`) encumber them?


# Chapter 13: Lodestones, Chalk Sigils & Corrupted Trap Lodestones

**Primary Modules:** `world/core_scales_and_artifacts.py`, `world/wildchild_guild_tree.py`

## 13.1 Six Canonical Lodestone Types & Seven Charge Tiers
Lodestones are consumable teleportation anchors crafted from appraised gemstones by **Navigators** (evaluated via `evaluate_gemstone_value()` across `14` gem types, `5` sizes, `6` conditions, and `8` colors). Start stones (*Adventurers Guild*) and *Unknown* exploration stones cannot be player-crafted.

| Lodestone Type | Craftable? | Destination Rule | Acquisition Source |
| --- | --- | --- | --- |
| Adventurers' Guild lodestone | No | Always takes you to the Adventurers' Guild Entrance in Valenholm. | start stone given to new adventurers, or a found drop |
| Specific location lodestone | Yes | Bound to one random room, which stays the same for the life of the stone. | Navigator crafting or drops |
| Choice lodestone | Yes | A specific location lodestone, but you choose the room to bind it to, once. | Navigator crafting or drops |
| Island lodestone | Yes | Takes you to just outside the docks of its named island. | Navigator crafting or drops |
| Random lodestone | Yes | Takes you to a random room in the world on every use. | Navigator crafting or drops |
| Unknown lodestone | No | Takes you to a random room you have not explored yet, on every use. | boss and world drops only |

| Rank | Stone Color | Max Charges | Quality Label |
| --- | --- | --- | --- |
| 1 | Red | 2 | worst |
| 2 | Orange | 4 | standard |
| 3 | Yellow | 7 | standard |
| 4 | Green | 10 | standard |
| 5 | Blue | 13 | standard |
| 6 | Indigo | 15 | standard |
| 7 | Violet | 18 | best |

## 13.2 Chalk Sigil Floor Anchoring (Navigation 60% Unlock)
When a Navigator `navigation` skill reaches **60%**, their Guild Master congratulates them directly at level-up and unlocks **Chalk Sigil Anchoring**:
- **Drawing a Sigil:** Using chalk in any room writes a persistent floor glyph (e.g., circle, X, rune) stored as real room state for the remainder of the current 7-day reboot cycle.
- **Binding:** The Navigator binds a Choice Lodestone to that specific chalk glyph. Snapping the stone teleports directly to the room containing the glyph.
- **Counterplay & Redrawn Chalk Traps:** Chalk marks are visible in the room. A rival player who spots an exposed chalk circle can **scuff it out** (breaking the link) or **redraw the identical glyph inside a monster-packed ambush room**. Unless the returning Navigator mastery is high enough to detect a "freshly tampered glyph" immediately before jumping, their stone snaps them straight into the trap. All chalk glyphs wash away cleanly at Submersion.

## 13.3 Corrupted Trap Lodestones (Order of the Trap Assassin)
Trap Assassins can **corrupt** any bound lodestone into an offensive weapon and plant or hurl it at a target:
1. **3-Second Rising Hum:** On impact or trigger, the corrupted stone emits a distinct audible warning ping and a **3.0-second reaction window**.
2. **Counterplay (`kick stone`):** Any alert target (or ally) can type `kick stone` within 3 seconds to deflect it harmlessly before detonation.
3. **Forced Banishment:** If un-kicked, the stone violently yanks the target to its bound destination room (e.g., banishing a boss healer out of a raid, or hurling an opted-in PK rival into a Dragon lair).
4. **Outlaw Manslaughter Gate:** Banishing a non-PK player into a lethal boss room where they die immediately flags the Trap Assassin **OUTLAW**.

> **Adversarial Defense Questions (Chapter 13):**
> 1. Can a Trap Assassin bind a Corrupted Trap Lodestone to the Exposed Seabed *during* Abyssal Low Tide and then hurl it at a target *after* the tide returns to instantly drown them?
> 2. Can a player kick a Corrupted Trap Lodestone back onto the Trap Assassin, or does `kick stone` only disarm it?
> 3. If two Navigators independently draw an "X" glyph in two different rooms, are chalk sigils namespaced per-creator or globally collided?


# Chapter 14: Boss Roster (255 Bosses), Champion Packs, 2,152 Items & Diablo II Stat Rolls

**Primary Modules:** `world/content/boss_roster_and_drops.py`, `world/content/daran_equipment.py`, `world/content/loot_economy.py`, `world/item_rolls.py`, `world/v4_core.py`

## 14.1 The 255-Boss Roster (Level 10 to 1,000) & Champion Packs
HOLM ships with **255 named bosses** mapped to a **255-entry drop matrix** across **7 tiers**, plus a Diablo II-inspired procedural name generator (**60 prefixes x 58 suffixes x 40 epithets**) and **6 Champion Pack archetypes**.

| Boss Tier | Boss Count | Level Range |
| --- | --- | --- |
| champion_pack | 35 | Lv 10 to 40 |
| lesser | 45 | Lv 10 to 50 |
| lair | 45 | Lv 51 to 120 |
| warlord | 40 | Lv 121 to 250 |
| anchor | 35 | Lv 251 to 450 |
| mythic | 30 | Lv 451 to 750 |
| apex | 25 | Lv 751 to 1000 |

### Champion Pack Archetypes (6 Archetypes)
| Key | Archetype | Pack Size | Signature Behavior |
| --- | --- | --- | --- |
| Berserker | Berserker |  |  |
| Ghostly | Ghostly |  |  |
| Fanatic | Fanatic |  |  |
| Possessed | Possessed |  |  |
| Ironhide | Ironhide |  |  |
| Hasted | Hasted |  |  |

## 14.2 Item Catalog & Diablo II Stat Variance (`world/item_rolls.py`)
The unified item pool combines **2152 classic DaranMadrox items** across **14 equipment slots** plus **374 original HOLM catalog items** (120 newbie, 190 mid/high, 30 legendary, 34 unidentified, and 5 item sets).

Every dropped item rolls live stat variance across **3 variance bands**:

| Variance Band | Stat Spread | Item Count | Design Purpose |
| --- | --- | --- | --- |
| Tight | +/- 5% to 10% | 1057 | Diablo II-style stat roll range |
| Medium | +/- 15% to 25% | 927 | Diablo II-style stat roll range |
| Wide | +/- 30% to 45% | 542 | Diablo II-style stat roll range |

### Quality Percentile Thresholds & Trophy Gating
- **Worn:** `< 15.0%` percentile
- **Fine:** `>= 85.0%` percentile
- **Masterwork:** `>= 95.0%` percentile
- **Perfect Trophy:** `>= 99.5%` percentile (gated via `can_roll_perfect()` so true Perfect rolls remain rare trophy chase items across reboots).

## 14.3 Layered Monster Assessment (`v4_core.assess_monster()`)
Monster inspection is intentionally asymmetric by guild:
- **Standard / Martial Viewers:** See only `coarse_health_band()` and level threat.
- **Scout Guilds (rogue, nightblade, ranger, cartographer):** Reveal armor gaps, movement/range preference, and telegraph tells.
- **Arcane Guilds (mage, arcane_evoker, cosmologist, cleric, healer, dawnweaver):** Reveal elemental affinities and active magical wards.
- **Psychics Only (psychic):** Exclusive access to **full-spectrum assessment** (exact resistance tables, local pressure index, and hidden phase triggers).

> **Adversarial Defense Questions (Chapter 14):**
> 1. Level 1,000 bosses exist in `BOSS_ROSTER` while player progression curves are benchmarked to Level 100. How does a Level 100 party mathematically hit or survive a Level 1,000 boss without level-delta hit-chance collapse?
> 2. If a `wide` variance item (`+/- 45%`) rolls at the 99.6th percentile (`Perfect`), does it completely obsolete the next tier baseline boss drop?
> 3. Because Psychics hold exclusive full-spectrum assessment, can one Level 10 Psychic alt sit in a raid room, run `assess`, and paste the output in party chat to bypass the intended guild specialization?


# Chapter 15: Progression Curve, True Prestige, Live-Healer Reincarnation & Hell Exits

**Primary Modules:** `world/v4_core.py`, `world/areas/hell.py`, `world/prestige.py`

## 15.1 Calibrated Leveling Curve (Level 1 to 100)
Using `BASE_LEVEL_2_XP = 1000`, `EARLY_XP_GROWTH_RATE = 0.25` (knee at Level `30`), `LATE_XP_GROWTH_RATE = 0.08`, and step-time growth (`1.095` early, `1.005` after knee Level `45`):

| Target Level | Cumulative Hours | Cumulative Minutes | Benchmark XP / Hour |
| --- | --- | --- | --- |
| Level 2 | 0.08 h | 5.0 min | 3,000 XP/h |
| Level 5 | 0.38 h | 23.0 min | 5,184 XP/h |
| Level 10 | 1.11 h | 66.5 min | 12,899 XP/h |
| Level 15 | 2.25 h | 134.9 min | 32,098 XP/h |
| Level 20 | 4.04 h | 242.6 min | 79,870 XP/h |
| Level 30 | 11.32 h | 678.9 min | 494,534 XP/h |
| Level 40 | 29.34 h | 1760.4 min | 885,635 XP/h |
| Level 50 | 67.64 h | 4058.2 min | 1,586,037 XP/h |
| Level 60 | 111.13 h | 6667.8 min | 2,840,352 XP/h |
| Level 75 | 180.57 h | 10834.4 min | 6,807,068 XP/h |
| Level 100 | 308.51 h | 18510.5 min | 29,215,055 XP/h |

## 15.2 True Prestige (Zero Caps, Zero Ranks, Escalating Level Floor)
HOLM rejects bounded "Prestige Rank 10" treadmills. **True Prestige (`can_god_sacrifice()`)** has **NO maximum prestige cap and NO cosmetic rank ladder**:
- **Requirement:** Player must hold `PRESTIGE_REQUIRED_MASTERY = 100%` in a skill to sacrifice it to the Pantheon, AND meet an **escalating level floor**:
```text
min_prestige_level(sacrifices_completed) = 50 + 5 * sacrifices_completed
```
  (First sacrifice requires **Level 50**, second **Level 55**, third **Level 60**, scaling without ceiling.)

## 15.3 Live-Healer-Only Reincarnate & Reborn (Zero NPC Fallback)
Unlike Blacksmith repairs or Alchemist appraisals (which offer expensive NPC Guild Master fallbacks), **`reincarnate` and `reborn` are strictly LIVE-HEALER-ONLY** (`HEALER_GUILDS = ('dawnweaver', 'cleric', 'healer')`):
- **Reincarnate (`cast_reincarnate()`):** Requires live Healer `>= Level 20` with `>= 50%` spell mastery. Target pays `10%` XP tax; live Healer earns **`50%`** of that tax as XP reward.
- **Reborn (`cast_reborn()`, full race change):** Requires live Healer `>= Level 30` with `>= 50%` spell mastery. Target pays `25%` XP tax; live Healer earns **`65%`** share.
- **NPC Refusal:** `wildchild_guild_tree.GUILD_SERVICES` explicitly sets `npc_fallback = False` on both `reincarnate` and `reborn`.

## 15.4 Death, Hell (14 Rooms) & Moon-Silt Discounts
Upon death, souls arrive in **Hell** (`world/areas/hell.py`, 14 rooms, 8 monsters, 3 guardians) and exit via **Resurrection** or the **Cinder Ferry**:
- **Resurrection (`v4_core.py`):** Base XP loss `5%`, reduced to **`2%`** by spending `3` Moon-Silt.
- **Cinder Ferry (CODEBASE DISCREPANCY FLAGGED FOR DEFENSE):**
  - `world/v4_core.py` specifies: `FERRY_BASE_XP_LOSS = 15%`, `FERRY_SILT_COST = 5`, `FERRY_SILT_XP_LOSS = 10%`, `FERRY_SAFETY_SECONDS = 60.0 s`.
  - `world/areas/hell.py` specifies: `FERRY_PENALTY_PCT = 25%`, `FERRY_SILT_DISCOUNT_PCT = 3%` per silt (up to `5` silt -> floor `10%`).

> **Adversarial Defense Questions (Chapter 15):**
> 1. Which Cinder Ferry base penalty is canonical: `15%` (`v4_core.py`) or `25%` (`areas/hell.py`)? Both drop to `10%` with 5 Moon-Silt, but un-silted deaths diverge by 10 full percentage points!
> 2. If only 3 players are online at 04:00 UTC and none of them is a Level 30+ Healer, is a player who wants to `reborn` completely blocked until a live Healer logs in?
> 3. Can a Level 90 player abuse `REINCARNATE_HEALER_XP_SHARE = 50%` by repeatedly reincarnating to power-level a Level 20 Healer alt to Level 80 in minutes?


# Chapter 16: Player Economy, Reboot-Bound Gear, Guild Services & Spellbooks

**Primary Modules:** `world/wildchild_guild_tree.py`, `world/core_scales_and_artifacts.py`, `world/content/loot_economy.py`, `world/island_ferries.py`

## 16.1 Reboot-Bound Specialist Gear (Lava Mage & Conjurers)
To keep specialist crafters in permanent weekly demand, high-stat conjured/forged items (notably **Lava Mage** volcanic equipment) dominate the current 7-day cycle and **crumble to ash at Submersion** (`expire_reboot_gear()`).

| Item Name | Crafting Guild | Slot | Stat Profile | Expiry Rule |
| --- | --- | --- | --- | --- |
| Volcanic Obsidian Greatsword | lava_mage | weapon | Dmg +42, AC +0, STR+6, CON+4 (4.2 kg) | Turns to dust at Submersion reboot |
| Cinder-Forged Lava Breastplate | lava_mage | torso | Dmg +0, AC +34, CON+8, HPR+10 (9.5 kg) | Turns to dust at Submersion reboot |
| Magma-Crowned Helm | lava_mage | head | Dmg +0, AC +18, INT+5, WIS+4 (2.4 kg) | Turns to dust at Submersion reboot |
| Basalt Bulwark Shield | lava_mage | shield | Dmg +0, AC +26, CON+5, STA+5 (5.0 kg) | Turns to dust at Submersion reboot |
| Conjured Earthstaff | earth_mage | weapon | Dmg +30, AC +6, CON+4, INT+4 (3.1 kg) | Turns to dust at Submersion reboot |
| Conjured Glacier Pick | water_mage | weapon | Dmg +28, AC +0, DEX+4, INT+4 (2.0 kg) | Turns to dust at Submersion reboot |
| Conjured Gale Shield | air_mage | shield | Dmg +0, AC +20, DEX+5, SPR+6 (0.5 kg) | Turns to dust at Submersion reboot |
| Conjured Flame Blade | fire_mage | weapon | Dmg +34, AC +0, INT+5, STR+3 (1.8 kg) | Turns to dust at Submersion reboot |

## 16.2 NPC Guild Master Fallback vs. Cheaper/Free Player Services
All **25 Guild Masters** stand at Valenholm Central Square for streamlined training (`TRAIN_COST_COPPER_PER_POINT = 2 cp`). For utility services, solo players can pay steep NPC fallback rates, while live players undercut the NPC or help friends for free:

| Service | Guild | NPC Fallback? | NPC Price | Typical Player Price | Free for Friends? |
| --- | --- | --- | --- | --- | --- |
| Equipment Repair | blacksmith | Yes | 120 gp | 45 gp | Yes |
| Weapon Steel Tempering | blacksmith | Yes | 250 gp | 90 gp | Yes |
| Armor Enchantment (Power / Speed / Wit) | enchanter | Yes | 380 gp | 140 gp | Yes |
| Weapon Empowerment | enchanter | Yes | 420 gp | 160 gp | Yes |
| Arcane Item Identification | enchanter | Yes | 80 gp | 25 gp | Yes |
| Alchemical Potion & Reagent Identify | alchemist | Yes | 75 gp | 20 gp | Yes |
| Custom Potion Distillation | alchemist | Yes | 150 gp | 55 gp | Yes |
| Lodestone Creation | navigator | Yes | 300 gp | 110 gp | Yes |
| Festival Mead Round | bartender | Yes | 90 gp | 30 gp | Yes |
| Reincarnate | healer | NO (Live Player Only) | N/A | 200 gp | Yes |
| Reborn | healer | NO (Live Player Only) | N/A | 250 gp | Yes |

## 16.3 Moon-Silt Economy & Currency Ratios (`world/content/loot_economy.py`)
- **Currency Ratios:** `1 silver = 100 copper`; `1 gold = 100 silver = 10,000 copper`.
- **Moon-Silt Anti-Hoarding:** Drops at `25%` for the first `20` daily drops, then `5%`. NPC buy floor is `15 sp`; emergency market cap is `5/week` at `45 sp`. **`MOON_SILT_WASHES_AT_SUBMERSION = True`** (unused silt dissolves every 7 days so veterans cannot hoard infinite death immunity).
- **Party Balance Bonus (`v4_core.py`):** Mentoring a newbie (`<= Lv 15`) for at least `5` active rounds grants the newbie `+15%` XP and `+15%` damage ward, and the veteran `+10%` XP.

## 16.4 Boss-Dropped Spellbooks (23) & Rings of Knowledge (10)
Both artifacts weigh **`0.45 kg`** and allow **any player of any guild** to cast the inscribed spell at **`75%` proficiency** while equipped (Spellbooks in `right_hand`, leather; Rings on `finger`, silver):
- **All 23 Spellbooks:** barkskin, carrier pigeon, clairvoyance, condition orbit, continual darkness, continual light, create food, create nav stone, cure light wounds, diagnose, distant sell, enlarge weapon, estimate worth, heal all in mud, heavy weight, identify, know alignment, magical void, mana drain, prayer for mankind, remove poison, remove scar, shrink weapon
- **All 10 Rings of Knowledge:** Air Shield, Barkskin, Create Food, Darkness, Distant Sell, Flame Blade, Guild Portal, Identify, Light, Mist Form

> **Adversarial Defense Questions (Chapter 16):**
> 1. If a Warrior equips a *Ring of Knowledge (Air Shield)* or *Spellbook of Heal* granting 75% cast proficiency, does the cast use the Warrior racial spell cap or bypass it at a flat 75%?
> 2. Can a player bypass `MOON_SILT_DAILY_HIGH_RATE_CAP = 20` by funneling silt from 5 alt characters to one main before a raid night?
> 3. If a Lava Mage sells reboot-bound volcanic armor 2 hours before Submersion to an unsuspecting newcomer, does `examine` clearly show remaining cycle lifetime?


# Chapter 17: All 8 Canonical MUD Scales & 28 Exact Effect Messages

**Primary Module:** `world/core_scales_and_artifacts.py`

Classic MUD immersion relies on **prose-first diagnostic scales** rather than raw floating-point spreadsheet bars. Every scale below is verified byte-for-byte against our local DaranMadrox character guide mirror.

## 17.1 Equipment Condition & Repair Ceiling (12 Tiers)
Each repair permanently lowers an item **Max Condition** ceiling; past threshold index `6`, ordinary smithing can no longer restore peak integrity.
| Index | Current Condition | Max Condition Ceiling | Repair Threshold |
| --- | --- | --- | --- |
| 0 | Mint | Brand new | Standard |
| 1 | Near-mint | Good as new | Standard |
| 2 | Excellent | Seen some use | Standard |
| 3 | Great | Well repaired | Standard |
| 4 | Good | Patched a few times | Standard |
| 5 | Scratched | Heavily used | Standard |
| 6 | Heavily scratched | Hastily repaired | YES (Pyro/Major Repair Threshold) |
| 7 | Battered | Heavily decayed | Standard |
| 8 | Damaged | Nearly worn out | Standard |
| 9 | Heavily damaged | Almost ruined | Standard |
| 10 | About to break | Defective | Standard |
| 11 | Broken | Broken | Standard |

## 17.2 Hunger Regeneration Scale (7 Tiers)
| Hunger Tier | Satiety Floor | Regen Multiplier |
| --- | --- | --- |
| Stuffed | >= 90% | 1.15x |
| Full | >= 75% | 1.05x |
| Content | >= 55% | 1.00x |
| Peckish | >= 40% | 0.85x |
| Hungry | >= 25% | 0.65x |
| Craving | >= 10% | 0.45x |
| Starved | >= 0% | 0.25x |

## 17.3 Alignment (11 Tiers, -1000 to +1000) & Armor Class (8 Tiers)
| Tier # | Alignment Label |
| --- | --- |
| 1 | God Like |
| 2 | Saint |
| 3 | Holy man |
| 4 | Good |
| 5 | Slightly Good |
| 6 | Neutral |
| 7 | Slightly Evil |
| 8 | Evil |
| 9 | Very Evil |
| 10 | Demonic |
| 11 | Satanic |

| Tier # | Armor Class Label | AC Threshold |
| --- | --- | --- |
| 1 | None | 0 |
| 2 | Low | 1 |
| 3 | Average | 10 |
| 4 | High | 25 |
| 5 | Vhigh | 45 |
| 6 | Great | 70 |
| 7 | Super | 100 |
| 8 | BEST | 140 |

## 17.4 Damage Readout Scale (19 Tiers) & 11 Canonical Damage Types
**11 Damage Types:** acid, asph, cold, elec, fire, holy, mag, phys, pois, psi, unho

| Tier # | Damage Verb / Readout | Damage Threshold |
| --- | --- | --- |
| 1 | None | 0 |
| 2 | Almost nothing | 1 |
| 3 | Negligible | 2 |
| 4 | Noticeable | 4 |
| 5 | Extremely low | 6 |
| 6 | Very low | 9 |
| 7 | Low | 12 |
| 8 | Small | 16 |
| 9 | Under average | 20 |
| 10 | Average | 25 |
| 11 | Above average | 31 |
| 12 | Important | 38 |
| 13 | Impressive | 46 |
| 14 | High | 55 |
| 15 | Very high | 66 |
| 16 | Extremely high | 80 |
| 17 | Enormous | 100 |
| 18 | HUGE | 130 |
| 19 | Incredible | 170 |

## 17.5 All 28 Canonical Stat, Resistance & Pool Messages
| Category / Key | Increase / Active Message | Decrease / Secondary Message |
| --- | --- | --- |
| Stat: str | You feel stronger. | You feel weaker. |
| Stat: dex | You feel agile. | You feel slower. |
| Stat: con | Your muscles swell. | Your muscles shrink. |
| Stat: sta | You feel more endurant. | You feel a bit drained. |
| Stat: int | Your brain feels like a sponge. | You are a little confused. |
| Stat: wis | You feel witty. | You feel less witty. |
| Stat: cha | You feel more charismatic. | You seem less of a leader. |
| Stat: hpr | Your heart beats an extra beat. | Your heart skips a beat. |
| Stat: spr | Your brain pulses. | Your brain slows down. |
| Stat: epr | You feel refreshed. | You feel tired. |
| Stat: height | Your body grows. | Your body shrinks. |
| Stat: weight | You feel heavier than air. | You feel lighter than air. |
| Stat: infravision | You no longer require light to see. | You require light to see. |
| Resist: acid | Your skin becomes resistant. | Your skin becomes less resistant. |
| Resist: asphyxiation | Your throat clears. | Your throat clogs back up. |
| Resist: cold | You feel warm. | You feel less resist to cold. |
| Resist: electric | You feel less conductive. | You feel more conductive. |
| Resist: fire | You feel cool. | You feel less resistant to fire. |
| Resist: holy | You feel closer to the good gods. | You feel further from the good gods. |
| Resist: magic | You feel arcane power. | You feel a loss of arcane power. |
| Resist: physical | You feel resistant. | You feel less resistant. |
| Resist: poison | You feel your internals strengthen. | You feel your internals weaken. |
| Resist: psionic | You feel your brain structure align. | You feel your brain lose focus. |
| Resist: shadow | You feel less afraid of the dark. | You feel more afraid of the dark. |
| Resist: unholy | You feel closer to the evil gods. | You feel further from the evil gods. |
| Pool: full_hps | You feel fully healed. | Pool full notification |
| Pool: full_sps | Your body glows with magical energy. | Pool full notification |
| Pool: full_eps | You feel refreshed. | Pool full notification |

> **Adversarial Defense Questions (Chapter 17):**
> 1. Does the 19-tier damage scale evaluate *raw pre-mitigation damage* or *post-resistance net damage*? If a monster has 99% resistance and takes 1 HP, should the player see "tickle" or "obliterate"?
> 2. When `decay_equipment()` drops an item max condition below index 6, can a High-Mastery Blacksmith override the repair ceiling or is permanent gear attrition intentional to drive the economy?


# Chapter 18: Webclient Audio Engine & Adversarial PhD Defense Checklist

**Primary Module:** `world/audio_cues.py`

## 18.1 Webclient Audio Architecture (16 Soundtracks, 18 SFX, 77 Zone Aliases)
HOLM webclient ships an optional, zero-spam audio engine built around **Spouse-Safe Throttling**:
- **Global SFX Cooldown Floor:** `SPOUSE_SAFE_MIN_COOLDOWN_S = 0.35 s` (prevents rapid-fire ear fatigue during 20-mob room AoE combat).
- **Monster Grunt Throttle:** `MONSTER_GRUNT_MIN_COOLDOWN_S = 6.0 s` (boss/monster vocal cues fire at most once every 6 seconds).
- **Suno Production Manifest:** `export_suno_manifest()` exports all **34 production prompts** (16 looping ambient soundtracks + 18 discrete SFX) ready for batch generation.

### All 16 Zone Soundtracks
| Zone Key | Track Title | Mood / Style | Suno Prompt Preview |
| --- | --- | --- | --- |
| valenholm_hub |  | safe, weary hope | Dark fantasy town theme, instrumental, slow hurdy-gurdy and lute over warm low strings, di |
| valenholm_pub_bardcore |  | rowdy, festive | Bardcore medieval rock, live tavern gig, driving frame drums, fiddle, lute and bagpipes wi |
| old_sewers |  | damp, uneasy | Dark ambient dungeon, instrumental, dripping water echoes, low bowed contrabass, sparse da |
| sunken_ossuary |  | mournful, sacred | Gothic dark fantasy, instrumental, distant boys choir pad, bone chimes, slow pipe organ pe |
| emerald_forests |  | ancient, watchful | Dark fantasy forest, instrumental, wooden flute and harp over soft strings, light hand dru |
| misty_marshes |  | murky, mysterious | Swamp ambient, instrumental, slow duduk melody, croaking frogs low in the mix, bowed saw, |
| highland_hills |  | windswept, proud | Celtic dark folk, instrumental, uilleann pipes and bodhran, open wind, wide strings, lonel |
| sky_castles |  | awe, high altitude | Ethereal high fantasy, instrumental, soaring choir pad, glass harmonica, harp arpeggios, h |
| volcanic_rifts |  | oppressive, driving | Heavy dark fantasy, instrumental, deep taiko drums, grinding low brass, crackling embers, |
| hell_underworld |  | dread, ritual | Infernal dark ambient, instrumental, detuned choir, chains and iron groans, sub bass drone |
| last_night_flood |  | solemn, vast | Cataclysm ambient, instrumental, rising dark water, deep swelling strings, tolling bell, d |
| boss_arena |  | tense, relentless | Epic boss battle, instrumental, pounding war drums, staccato strings, brass stabs, dark ch |
| coastal_coves |  | calm, salt wind | Coastal dark folk, instrumental, slow surf, nylon guitar and tin whistle, soft strings, sa |
| deep_caverns |  | hushed, tense | Cavern ambient, instrumental, echoing water drops, low crystal tones, bowed bass, distant |
| spider_hollows |  | nervous, creeping | Creeping dark fantasy, instrumental, plucked pizzicato strings like silk threads, high tre |
| shadow_keeps |  | stern, menacing | Brooding gothic, instrumental, cold pipe organ, slow military snare, low male choir hum, b |

### All 18 Combat & World SFX Cues
| SFX Key | Trigger Event | Min Cooldown | Prompt / Description |
| --- | --- | --- | --- |
| sword_hit |  | 0.6 s | Single realistic sword strike on leather and mail, short crisp steel contact, dry, no |
| heavy_crit |  | 1.2 s | Heavy critical weapon blow, deep thud with a sharp steel crack, weighty and grounded, |
| shield_block |  | 0.6 s | Sword striking a wooden shield with iron rim, solid dull knock with short metallic ri |
| dodge_whoosh |  | 0.6 s | Quick cloth and air whoosh of a fighter sidestepping, soft and short, no voice |
| parry_ring |  | 0.6 s | Two steel blades sliding and ringing off each other in a clean parry, bright short ri |
| monster_grunt |  | 6.0 s | Low realistic creature grunt of effort, short and guttural, natural animal sound, not |
| monster_death |  | 1.0 s | Body collapsing onto stone floor, heavy muffled thud with light armour rattle, no scr |
| ogre_clobber_tinnitus |  | 4.0 s | Heavy blunt club impact followed by a brief high ringing in the ears that fades out, |
| boss_telegraph_ping |  | 1.0 s | Clear distinct warning ping, two rising bell tones, alerts the player that a boss is |
| volatile_crystal_crackle |  | 2.0 s | Unstable magic crystal crackling with energy, small sharp electrical ticks, tense but |
| volatile_misfire_warning |  | 0.25 s | Urgent short alarm ping, three fast pulsing tones, warns a spell is about to misfire |
| volatile_backfire_boom |  | 1.5 s | Magic crystal backfire, deep concussive boom with crackling shards, powerful but not |
| cast_stop_snap |  | 0.3 s | Crisp snap of a spell being cut off, like a taut string released, short relief feelin |
| coin_clink |  | 0.5 s | A few silver coins clinking into a leather purse, light and pleasant, no voice |
| moon_crystal_ping |  | 1.0 s | Delicate glassy crystal chime, soft shimmering ping with long gentle tail, magical an |
| level_up_chime |  | 3.0 s | Rewarding level up chime, warm rising harp and bell arpeggio, triumphant but tasteful |
| bardcore_chord |  | 2.0 s | Single strummed medieval rock power chord on lute with frame drum hit, bardcore flour |
| room_footstep |  | 1.5 s | Two quiet leather boot footsteps on stone, subtle, no voice |

---

## 18.2 The 25-Question Adversarial PhD Defense & Bar-Exam Checklist
External review agents should use the 25 hard questions below to interrogate HOLM math, state machines, security boundaries, and emergent exploit surfaces:

1. **Dual Skill Registry Reconciliation:** `world/prestige.py` (21 classes, 130 skills) and `world/wildchild_guild_tree.py` (145 guilds, 271 abilities) coexist in the repo. What is the exact migration cutover plan so `train` and `prestige` never drift?
2. **Cinder Ferry Constant Drift:** `v4_core.py` sets `FERRY_BASE_XP_LOSS = 0.15` while `areas/hell.py` sets `FERRY_PENALTY_PCT = 25`. Which value executes at runtime when a dead player boards the Cinder Ferry?
3. **Low Tide Duration Drift:** `v4_core.py` declares `LOW_TIDE_DURATION_HOURS = 1.5` while `submersion_tide.py` declares `LOW_TIDE_WINDOW_HOURS = 2.0`. Which clock triggers seabed drowning?
4. **Over-Cap Clipping (120% vs 125%):** `potions_and_scrolls.py` allows `LEGENDARY_HARD_CAP_PCT = 125%`, while `wildchild_guild_tree.py` clamps `_clamp_pct()` at `120.0%`. Is the top 5% of a Hell-Kissed Potion currently dead math?
5. **Linear Mastery Stacking Ceiling:** Can a multiclassed caster stack 4+ overlapping `MASTERY_LINKS` at 120% to reach runaway `power_mult > 3.0x` or `cast_rounds_delta <= -2` instant-cast loops?
6. **Dragon Lord Party Ejection Edge Case:** If a Shapeshifter joins a party in human form and then runs `use shape shift dragon` inside a boss room, does the engine eject them from the party or block the shift?
7. **Unpartied Multi-Dragon Loot Rights:** When 6 unpartied Dragon Lords kill an equipment boss together, how does the engine assign corpse loot rights without enabling a single stealthed Rogue to ninja-loot the drop on the final tick?
8. **Last Night Boss Scaling Exploit:** Can 1 player spawn a Tide-Risen Summit Boss at `party_size = 1` HP scaling and then let 14 unpartied Dragon Lords walk in and obliterate it?
9. **Volatile Splash-Baiting Griefing:** Can a naked Level 1 alt deliberately stand next to a high-level Evoker to die from 40% volatile splash and force an Outlaw flag?
10. **Trigger-Bot `cs` Automation:** Does the fixed 3.0-second `cs` abort window reward client-side regex triggers over human reflexes, and should abort windows use randomized prose cues or partial cost penalties?
11. **Corrupted Trap Lodestone Drowning Exploit:** Can a Trap Assassin bind a lodestone to an Exposed Seabed room during Low Tide and hurl it at a victim 2 hours later to teleport them underwater?
12. **Chalk Sigil Namespace Collisions:** If two Navigators both draw a chalk "circle" in different dungeons, how does `bind_choice_lodestone()` distinguish whose circle is whose without breaking Redrawn Chalk Trap counterplay?
13. **Necromancer Low-Level Corpse Farming:** Do Flesh-Molding rituals require corpse level proportional to the familiar level, or can a Level 75 Abomination be maxed on Level 2 Salt-Rat corpses?
14. **Undead Bomb Friendly-Fire on Familiars:** Does an ally Undead Bomb kill a friendly Necromancer high-investment Abomination familiar in the same room?
15. **Healer Reincarnation XP-Share Powerleveling:** Can a Level 90 character repeatedly reincarnate to funnel 50% XP tax into a Level 20 Healer alt?
16. **Low-Pop Live-Healer Deadlock:** If zero Level 30+ Healers are online during off-peak hours, how does a player who wants to `reborn` avoid an indefinite hard-block?
17. **Level 1,000 Boss vs Level 100 Player Math:** What combat hit-chance and armor-penetration formula prevents Level 1,000 roster bosses from being mathematically untouchable by Level 100 players?
18. **Additive Cooldown Modifier Floor:** With additive cooldown reduction in `potions_and_scrolls.py`, what stops future haste/satchel gear from pinning healing potions permanently to the `3.0 s` floor?
19. **Mind Flayer Reborn Arbitrage:** Since Kobold earns 119% XP and Mind Flayer caps spells at 110%, does the 25% `reborn` XP tax actually make Kobold-then-Reborn slower than leveling straight as Mind Flayer? Prove it across 0 to Level 100.
20. **Minimum Damage = 1 vs Immunity:** Does `MIN_DAMAGE_AFTER_RESIST = 1` allow 1-damage ticks to pierce `IMMUNE (1.0)` and break sleep, stealth, or spell concentration?
21. **Dev-Shortcut Command Isolation:** Which exact CmdSet locks prevent regular players from invoking `v4_commands.py` dev commands (`rollitem`, `bosses`, `guildkit`, `channel_void`)?
22. **Ferry Mid-Crossing Submersion:** What happens to characters currently aboard a 30-second ferry crossing when the 168-hour Submersion reboot fires?
23. **Newbie Free-Ferry Mule Abuse:** Can a Level 5 alt haul unlimited high-tier trade goods across all 22 ferry routes at 0 copper cost?
24. **Psychic Assessment Alt-Sharing:** Can a single low-level Psychic mule parked outside a boss room bypass the intended Psychic-only full-spectrum assessment gate for an entire raid?
25. **Multi-Monster Room Range State:** Is `CLOSE`/`MID`/`FAR` tracked per-room or per-target pair? If per-room, how do ranged kiting and melee tanking coexist in the same room?


# Appendix A: Complete 145-Guild Directory (Code-Verified)

Every guild and sub-guild registered in `world/wildchild_guild_tree.py`, sorted by Alpha Tree and Tier:

| Guild Name | Alpha Root | Tier | Max Lv | Prerequisite | Skills (Sample) | Spells (Sample) |
| --- | --- | --- | --- | --- | --- | --- |
| Abjurer | abjurer | T1 | 20 | None | enhance_abjuration, lengthen_abjuration, strengthen_abjuration | warding_veil, runic_shield |
| Conduit Master | abjurer | T2 | 15 | 20 levels in Abjurer | lengthen_abjuration | disrupt_arcana |
| Dread Herald | abjurer | T2 | 15 | 20 levels in Abjurer | enhance_abjuration | disrupt_arcana, warding_veil |
| Earthguard | abjurer | T2 | 15 | 20 levels in Abjurer | strengthen_abjuration | earthbind |
| Prism Warden | abjurer | T2 | 15 | 20 levels in Abjurer | enhance_abjuration | mirror_barrier |
| High Sentinel | abjurer | T3 | 15 | 10 levels in two Abjurer Tier 2 branches | strengthen_abjuration | runic_shield, earthbind |
| Mirror Magus | abjurer | T3 | 15 | 10 levels in two Abjurer Tier 2 branches | enhance_abjuration | mirror_barrier |
| Unbinder | abjurer | T3 | 15 | 10 levels in two Abjurer Tier 2 branches | lengthen_abjuration | disrupt_arcana |
| Arch-Aegis | abjurer | T4 | 15 | 10 levels in two Abjurer Tier 3 branches | enhance_abjuration, lengthen_abjuration, strengthen_abjuration | runic_shield, mirror_barrier, warding_veil |
| Acrobat | acrobat | T1 | 20 | None | limber_up, storytelling, please_audience, mastery_of_song | None |
| Bard | acrobat | T2 | 15 | 20 levels in Acrobat | warsong, hymn_of_enlightenment, please_audience | None |
| Juggler | acrobat | T2 | 15 | 20 levels in Acrobat | limber_up, blade_juggle | None |
| Street Brawler | acrobat | T2 | 15 | 20 levels in Acrobat | punch, kick, unbalancing_blow | None |
| Bannerman | acrobat | T3 | 15 | 10 in Bard and 10 in Street Brawler or Juggler | glory_of_kreativ, warsong | None |
| Minstrel | acrobat | T3 | 15 | 10 in Street Brawler and 10 in Bard | allegory_of_athol, epic_of_endowment | None |
| Gleeman | acrobat | T4 | 15 | 10 in Bannerman, Bartender, and Minstrel | epic_of_endowment, glory_of_kreativ, storytelling | None |
| Troubadour | acrobat | T4 | 15 | 10 in Bannerman, Bartender, and Minstrel | hymn_of_enlightenment, glory_of_kreativ, mastery_of_song | None |
| Cosmologist | cosmologist | T1 | 20 | None | mastery_of_cosmology, quick_chant | starlight_bolt, moon_scrying |
| Path of the Crimson Moon | cosmologist | T2 | 10 | 10 levels in Cosmologist | mastery_of_cosmology | crimson_tide |
| Path of the Silver Moon | cosmologist | T2 | 10 | 10 levels in Cosmologist | mastery_of_cosmology | silver_ward, moon_scrying |
| Path of the Umbral Moon | cosmologist | T2 | 10 | 10 levels in Cosmologist | mastery_of_cosmology | umbral_eclipse |
| Triple Conjunction Master | cosmologist | T4 | 15 | 10 levels in all three Moon Paths | mastery_of_cosmology | starfall, umbral_eclipse, crimson_tide |
| Druid | druid | T1 | 20 | None | quick_chant, herb_gathering, find_herbs, lore_of_the_soil_shaman, crystal_efficiency | gaian_touch, regrowth |
| Animal Tamer (Druid) | druid | T2 | 15 | 20 levels in Druid | mastery_of_beasts | call_for_wolf, call_for_falcon, call_for_bear, call_for_eagle |
| Herbalist (Druid) | druid | T2 | 15 | 20 levels in Druid | herb_gathering, find_herbs, lore_of_herbs | regrowth |
| Weather Watcher | druid | T2 | 15 | 20 levels in Druid | quick_chant | call_clouds, purifying_drizzle, call_for_storm |
| Adept of the Stones | druid | T3 | 15 | 10 levels in Animal Tamer and 10 levels in Weather Watc | crystal_efficiency | gem_blast, gem_flash, merge_power_crystals, drain_power_crystal |
| Shaman of Soil | druid | T3 | 15 | 10 levels in Animal Tamer and 10 levels in Herbalist | lore_of_the_soil_shaman | drain_soil_energy, call_for_dryad |
| Chanter of Deep Earth | druid | T4 | 15 | 10 levels in Adept of the Stones and 10 levels in Shama | crystal_efficiency, lore_of_the_soil_shaman | gem_blast, call_for_dryad, purifying_drizzle |
| Elemental | elemental | T1 | 20 | None | quick_chant, mastery_of_elements, control_elemental_energy | fireball, chain_elemental_bolts, mind_sponge |
| Air Mage | elemental | T2 | 15 | 20 levels in Elemental | mastery_of_air | air_shield, body_of_air, call_for_storm |
| Earth Mage | elemental | T2 | 15 | 20 levels in Elemental | mastery_of_earth | earthstaff, earth_quake |
| Fire Mage | elemental | T2 | 15 | 20 levels in Elemental | mastery_of_fire | flame_blade, armor_of_flame, fireball |
| Water Mage | elemental | T2 | 15 | 20 levels in Elemental | mastery_of_water | ice_pick, body_of_water |
| Lava Mage | elemental | T3 | 15 | 10 levels in Earth Mage and 10 levels in Fire Mage | mold_lava, mastery_of_lava | eruption, magma_boulder |
| Mist Mage | elemental | T3 | 15 | 10 levels in Air Mage and 10 levels in Water Mage | mastery_of_elements | mist_form, black_mist, blue_mist, green_mist |
| Nether Mage | elemental | T4 | 15 | 10 levels in Lava Mage and 10 levels in Mist Mage | mastery_of_elements, mastery_of_lava | body_of_nether, chain_elemental_bolts, eruption |
| Evoker | evoker | T1 | 20 | None | mastery_of_evocation, quick_chant, channel_energy | breath_of_magic, condition_orbit |
| Evoker of Elements | evoker | T2 | 15 | 20 levels in Evoker | mastery_of_evocation | cone_of_cold, electrocution |
| Evoker of Ether | evoker | T2 | 15 | 20 levels in Evoker | channel_energy | breath_of_magic, force_lance |
| Evoker of Acid | evoker | T3 | 10 | 10 in Evoker of Elements and 10 in Evoker of Ether | acid_focus | acidic_spray, corrosive_cloud |
| Evoker of Flames | evoker | T3 | 10 | 10 in Evoker of Elements and 10 in Evoker of Ether | mastery_of_fire | fireball, prismatic_bolt |
| Evoker of Force | evoker | T3 | 10 | 10 in Evoker of Elements and 10 in Evoker of Ether | mastery_of_evocation | force_lance |
| Evoker of Ice | evoker | T3 | 10 | 10 in Evoker of Elements and 10 in Evoker of Ether | cold_focus | cone_of_cold |
| Evoker of Lightning | evoker | T3 | 10 | 10 in Evoker of Elements and 10 in Evoker of Ether | electric_focus | electrocution |
| Evoker of Magic | evoker | T3 | 10 | 10 in Evoker of Elements and 10 in Evoker of Ether | mastery_of_evocation | breath_of_magic, prismatic_bolt |
| Evoker of Poison | evoker | T3 | 10 | 10 in Evoker of Elements and 10 in Evoker of Ether | mastery_of_poisons | corrosive_cloud |
| Evoker of Vacuum | evoker | T3 | 10 | 10 in Evoker of Elements and 10 in Evoker of Ether | asphyxiation_focus | vacuum_implosion |
| Sorcerer | evoker | T4 | 15 | 5 levels in 3 to all 8 Evoker bravo guilds | mastery_of_evocation, channel_energy | prismatic_bolt, aether_surge, vacuum_implosion |
| Alchemist | freestanding | T1 | 10 | Any Alpha Order guild | distill_healing_potion, alchemical_identify, graft_undead_bomb, brew_elixir, mastery_of_alchemy | None |
| Bartender | freestanding | T1 | 10 | 10 Street Brawler and 10 Juggler/Trickster, or freestan | brew_festival_mead, mix_firebreath_flask, pour_stout_round, brewing_lore | None |
| Blacksmith | freestanding | T1 | 10 | 20 levels in any 1 of the Alpha guilds | repair_equipment, forge_weapon, temper_steel, armorsmithing, mastery_of_forging | None |
| Cartographers' Guild | freestanding | T1 | 10 | Any Alpha Order guild | survey_room, chart_region, deep_mapping | None |
| Enchanter | freestanding | T1 | 10 | 10 levels in any 2 caster gamma guilds | mastery_of_enchantment | enchant_armor, empower_weapon, enlarge_weapon, shrink_weapon, identify_item |
| Navigator | freestanding | T1 | 10 | 10 levels in any spellcasting Alpha guild | mastery_of_navigation | create_navigation_stone, word_of_recall, guild_portal, heavy_weight |
| Poisoncraft | freestanding | T1 | 10 | Any Alpha Order guild | distill_venom, coat_blade_poison, craft_gas_vial, mastery_of_poisons | None |
| Traveler | freestanding | T1 | 10 | 20 levels in any 1 of the Alpha guilds | scavenge_wood, herb_gathering, camp_lore, forced_march | None |
| Master Enchanter | freestanding | T2 | 5 | 10 levels in Enchanter | mastery_of_enchantment | protect_armor, strengthen_armor, remove_enchantment, empower_weapon |
| Master Navigator | freestanding | T2 | 10 | 10 levels in Navigator | mastery_of_navigation | create_shimmering_portal, party_summon, call_beacon |
| Lurker | lurker | T1 | 20 | None | backstab, honed_perception, sharpen_weapon, mastery_of_shadows | None |
| Order of the Trap Assassin | lurker | T1 | 20 | None (full guild under Order of Shadows) | set_snare_trap, corrupt_lodestone, disarm_mechanism, tripwire_ambush, mastery_of_traps | None |
| Assassin | lurker | T2 | 15 | 20 levels in Lurker | backstab, throat_strike, shadowstep | None |
| Poison Brewer | lurker | T2 | 15 | 20 levels in Lurker | venom_coat, distill_venom, mastery_of_poisons | None |
| Trickster | lurker | T2 | 15 | 20 levels in Lurker | awaken_shadow, split_shadow, limber_up | None |
| Disciple of Shadow | lurker | T3 | 15 | 10 in Assassin and 10 in Trickster | shadowstep, awaken_shadow, split_shadow | None |
| Silent Hand | lurker | T3 | 15 | 10 in Assassin and 10 in Poison Brewer | throat_strike, venom_coat | None |
| Master Assassin | lurker | T4 | 15 | 10 in Disciple of Shadow and 10 in Silent Hand | backstab, throat_strike, shadowstep, mastery_of_shadows | None |
| Martial Artist | martial_artist | T1 | 20 | None | unarmed_strike, focus_chi, resist_pain, style_preference, fists_of_fury | None |
| Dragonfist Fighter | martial_artist | T2 | 15 | 20 levels in Martial Artist | dragonfist, iron_palm, fists_of_elements | None |
| Mystic Warriors | martial_artist | T2 | 15 | 20 levels in Martial Artist | chi_of_yin, inner_calm, split_essence, mastery_of_chi | None |
| Crane Master | martial_artist | T3 | 10 | 10 levels in Dragonfist Fighter | nature_of_the_beast, fists_of_fury | None |
| Order of the Crescent Moon | martial_artist | T3 | 10 | 10 levels in Mystic Warriors | chi_of_yin, fists_of_legend | None |
| Snake Master | martial_artist | T3 | 10 | 10 levels in Dragonfist Fighter | iron_palm, split_essence | None |
| Tiger Master | martial_artist | T3 | 10 | 10 levels in Dragonfist Fighter | tiger_claw, fists_of_elements | None |
| Toad Master | martial_artist | T3 | 10 | 10 levels in Dragonfist Fighter | toad_leg_power, resist_pain | None |
| Dragon Master | martial_artist | T4 | 15 | 10 levels in Crane, Snake, Tiger, and Toad Masters plus | dragon_possession, fists_of_legend, dragonfist | None |
| Necromancer | necromancer | T1 | 20 | None | mastery_of_undeath, mastery_of_mummification, preserve_corpse, combine_corpses | death_rites, mind_blast, mind_sponge, repair_undead, raise_zombie |
| Bone Mage | necromancer | T2 | 15 | 20 levels in Necromancer | mastery_of_undeath, combine_corpses | bone_ward, raise_abomination, corpse_explosion |
| Necroscope | necromancer | T2 | 15 | 20 levels in Necromancer | mastery_of_undeath | mind_surge, speak_with_magi, raise_wraith |
| Voodooist | necromancer | T2 | 15 | 20 levels in Necromancer | preserve_corpse, mastery_of_mummification | touch_of_decay, parenga, roro, torkaha |
| Dreadlord | necromancer | T3 | 15 | 10 levels in Bone Mage and 10 levels in Voodooist | mastery_of_undeath | raise_abomination, touch_of_decay, energy_field |
| Embalmer | necromancer | T3 | 15 | 10 levels in Necroscope and 10 levels in Voodooist | mastery_of_mummification, preserve_corpse | raise_mummy, kaha_o_tunana, pupuhi, tauoranga, tumatarau |
| Scourge | necromancer | T3 | 15 | 10 levels in Bone Mage, Necroscope, and Voodooist | mastery_of_undeath | corpse_explosion, touch_of_decay, regeneration_pile |
| Stygian Sorcerer | necromancer | T3 | 15 | 10 levels in Bone Mage and 10 levels in Necroscope | mastery_of_undeath | raise_wraith, mind_surge, energy_field |
| Blood Brother | necromancer | T4 | 15 | Senior Necromancer dark pact | mastery_of_undeath | raise_vampire, siphon_life |
| High Lich | necromancer | T4 | 15 | Max Necromancer guild rank plus Lich Transformation rit | mastery_of_undeath, mastery_of_mummification | lich_transformation, lich_reincarnate_thrall, lich_blood_mend |
| Lords of Undeath | necromancer | T4 | 15 | 7 Dreadlord, 7 Embalmer, 9 Scourge, and 7 Stygian Sorce | mastery_of_undeath, mastery_of_mummification | raise_abomination, raise_mummy, raise_wraith, raise_vampire |
| Psychics | psychics | T1 | 20 | None | mental_tide, lore_of_the_elders | clairvoyance, mind_lance, ethereal_shield |
| Mystics | psychics | T2 | 15 | 20 levels in Psychics | dreamweaving_lore | dream_of_delaeus, clairvoyance |
| Telekinetics | psychics | T2 | 15 | 20 levels in Psychics | mental_tide | cytokinesis, diffuse_magic |
| Witch | psychics | T2 | 15 | 20 levels in Psychics | brewing_lore, talisman_ceremonies | charge_broom, create_ethereal_talisman |
| Cauldron Magic | psychics | T3 | 15 | 10 in Witch and 10 in Mystics or Telekinetics | brewing_lore | augment, create_ethereal_talisman |
| Oneiromancers | psychics | T3 | 15 | 10 in Mystics and 10 in Telekinetics or Witch | dreamweaving_lore | dream_of_delaeus |
| Psionists | psychics | T3 | 15 | 10 in any 2 of 3 Psychics gamma guilds | mental_tide, lore_of_the_elders | mind_lance, diffuse_magic |
| Watchers of the Night | psychics | T3 | 15 | 10 in Telekinetics and 10 in Mystics or Witch | lore_of_the_watchers | ethereal_shield, clairvoyance |
| Talisman Magic | psychics | T4 | 15 | 10 in any 3 of 4 Psychics bravo guilds | talisman_ceremonies | create_ethereal_talisman, charge_talisman |
| Shapeshifter | shapeshifter | T1 | 20 | None | shape_shift, bite_attack, claw_attack, reverse_transformation, avian_lore, canine_lore... | None |
| Bestial Seccedaneum | shapeshifter | T2 | 15 | 20 levels in Shapeshifter | shape_shift, canine_lore, feline_lore | None |
| Savager | shapeshifter | T2 | 15 | 20 levels in Shapeshifter | bite_attack, claw_attack, ursine_lore | None |
| Animal Tamer (Shapeshifter) | shapeshifter | T2 | 15 | 20 levels in Shapeshifter | mastery_of_beasts | call_for_wolf, call_for_falcon, call_for_bear |
| Animal Healer | shapeshifter | T3 | 15 | 10 levels in Animal Tamer and Bestial Seccedaneum | herb_gathering | regrowth |
| Beast Lord | shapeshifter | T3 | 15 | 10 levels in Bestial Seccedaneum and 10 levels in Savag | shape_shift, bite_attack, claw_attack, ursine_lore, avian_lore | None |
| Animal Trainer (Shapeshifter) | shapeshifter | T3 | 15 | 10 levels in Animal Tamer and 10 in Bestial Seccedaneum | mastery_of_beasts | call_for_eagle, call_for_bear |
| Dragon Lord | shapeshifter | T4 | 15 | 10 levels in Animal Healer, Animal Trainer, and Beast L | draconian_lore, shape_shift | caustic_cyclone |
| Unraveller | unraveller | T1 | 20 | None | mastery_of_inquisition | dusk_brand, soul_flay |
| Harmer | unraveller | T2 | 15 | 20 levels in Unraveller | mastery_of_inquisition | dusk_brand, iron_penance |
| Magical Torturer | unraveller | T2 | 15 | 20 levels in Unraveller | mastery_of_inquisition | soul_flay, torment_seal |
| Sacrificer | unraveller | T2 | 15 | 20 levels in Unraveller | mastery_of_inquisition | blood_tithe, sacrificial_rite |
| Servant of Lloth | unraveller | T3 | 15 | 10 levels in Harmer and 10 levels in Magical Torturer | None | anathema, torment_seal |
| Servant of Mordulak | unraveller | T3 | 15 | 10 levels in Harmer and 10 levels in Sacrificer | None | iron_penance, blood_tithe |
| Servant of Shirija | unraveller | T3 | 15 | 10 levels in Magical Torturer and 10 levels in Sacrific | None | sacrificial_rite, soul_flay |
| Servant of Talakh | unraveller | T3 | 15 | 10 levels in Harmer and 10 levels in Magical Torturer | None | anathema, dusk_brand |
| Elder of Mordulak | unraveller | T4 | 15 | 10 in all 4 Servant guilds (exclusive) | None | iron_penance, anathema |
| Patriarch of Shirija | unraveller | T4 | 15 | 10 in all 4 Servant guilds (exclusive) | None | sacrificial_rite, anathema |
| Primate of Lloth | unraveller | T4 | 15 | 10 in all 4 Servant guilds (exclusive) | None | torment_seal, anathema |
| Sword of Talakh | unraveller | T4 | 15 | 10 in all 4 Servant guilds (exclusive) | None | dusk_brand, anathema |
| Warrior | warrior | T1 | 20 | None | attack, parry, dodge, kick, punch, strike... | None |
| Berserker | warrior | T2 | 15 | 20 levels in Warrior | cry_of_the_berserker, resist_pain, bladed_fury, mastery_of_rage | None |
| Defender of the Crown | warrior | T2 | 15 | 20 levels in Warrior | shield_wall, iron_stance, biofeedback, mastery_of_defense | None |
| Knight | warrior | T2 | 15 | 20 levels in Warrior | charge, impale, singing_blade, mastery_of_arms | None |
| Barbarian | warrior | T3 | 15 | 10 levels in Berserker and 10 in Defender of the Crown | cleave, sunder_blow, cry_of_the_berserker | None |
| Blade Dancer | warrior | T3 | 15 | 10 levels in Knight and 10 in Berserker or Defender of | blade_dance, singing_blade, unbalancing_blow | None |
| Flogger | warrior | T3 | 15 | 10 levels in Berserker and 10 in Defender of the Crown | unbalancing_blow, bladed_fury | None |
| Shield Master | warrior | T3 | 15 | 10 levels in Defender of the Crown and 10 in Berserker | shield_wall, biofeedback, iron_stance | None |
| Thruster | warrior | T3 | 15 | 10 levels in Knight and 10 in Berserker or Defender of | impale, deathblow | None |
| Champion of the Crown | warrior | T4 | 15 | 10 levels in any 3 of 5 Warrior bravo guilds | deathblow, blade_dance, shield_wall, weaponmaster | None |
| Weaver | weaver | T1 | 20 | None | mastery_of_healing, enhance_healing, quick_chant | cure_light_wounds, create_holy_water, armor_of_faith |
| Confessor | weaver | T2 | 15 | 20 levels in Weaver | enhance_healing | cleanse_soul, consecrate_ground |
| Healer | weaver | T2 | 15 | 20 levels in Weaver | mastery_of_healing, enhance_healing | cure_light_wounds, encourage_regeneration, reincarnate, reborn |
| Martyr | weaver | T2 | 15 | 20 levels in Weaver | mastery_of_healing | armor_of_faith, consecrate_shield |
| Avatar | weaver | T3 | 15 | 10 levels in Healer and 10 in Confessor or Martyr | mastery_of_healing | avatar_regeneration, reincarnate |
| Exorcist | weaver | T3 | 15 | 10 levels in Martyr and 10 in Confessor or Healer | enhance_healing | cleanse_soul, consecrate_ground |
| Paladin | weaver | T3 | 15 | 10 levels in Confessor and 10 in Martyr or Healer | shield_wall, weaponmaster | consecrate_weapon, dawn_judgment, armor_of_faith |
| Shields of Faith | weaver | T3 | 15 | 10 levels in Martyr and 10 in Confessor or Healer | mastery_of_healing | consecrate_shield, armor_of_faith |
| Templar | weaver | T3 | 15 | 10 levels in Confessor and 10 levels in Healer | weaponmaster | consecrate_weapon, dawn_judgment |
| High Priest | weaver | T4 | 15 | 10 levels in any 3 of 4 Weaver bravo guilds | mastery_of_healing, enhance_healing | chant_of_the_high_priest, reborn, avatar_regeneration |
| Woodsman | woodsman | T1 | 20 | None | pathfinding, build_campfire, find_herbs, natural_weapon_lore | magical_growth |
| Sylvan Guard | woodsman | T2 | 15 | 20 levels in Woodsman | drumming_limbs, natural_weapon_lore | infuse_fire_power, infuse_lightning_power |
| Sylvan Ward | woodsman | T2 | 15 | 20 levels in Woodsman | inner_walls | magical_growth, willow_roots |
| Animal Tamer (Woodsman) | woodsman | T2 | 15 | 20 levels in Woodsman | mastery_of_beasts | call_for_wolf, call_for_falcon, call_for_bear |
| Herbalist (Woodsman) | woodsman | T2 | 15 | 20 levels in Woodsman | herb_gathering, find_herbs | willow_roots |
| Sylvan Protector | woodsman | T3 | 15 | 10 levels in Herbalist and 10 levels in Sylvan Ward | inner_walls | willow_roots, magical_growth |
| Sylvan Scout | woodsman | T3 | 15 | 10 levels in Animal Tamer and 10 levels in Sylvan Guard | pathfinding, drumming_limbs | call_for_eagle |
| Animal Trainer (Woodsman) | woodsman | T3 | 15 | 10 levels in Animal Tamer and 10 levels in Herbalist | mastery_of_beasts | call_for_bear, call_for_eagle |
| Sylvan Woodlord | woodsman | T4 | 15 | 10 levels in Sylvan Protector and 10 levels in Sylvan S | drumming_limbs, natural_weapon_lore | infuse_fire_power, infuse_lightning_power, call_for_dryad |


# Appendix B: Complete 25-Reagent Catalog & Boss Tier Ladder

## B.1 All 25 Crafting Reagents (`world/alchemy_crafting.py`)
| Reagent | Category | Rarity | Mass | Value | Harvest Sources |
| --- | --- | --- | --- | --- | --- |
| Activated Charcoal Dust | mineral | common | 0.1 kg | 8 cp | Valenholm Smiths, Trading Post |
| Corrosive Slime Bile | toxin | uncommon | 0.2 kg | 25 cp | Old Sewers, Mountain Dungeon |
| Crystal Spring Water | liquid | common | 0.25 kg | 4 cp | Valenholm Wells, Mountain Path |
| Ember Pepper | catalyst | common | 0.04 kg | 14 cp | Desert Oasis, Valenholm Spice Stalls |
| Frost Moss | catalyst | uncommon | 0.06 kg | 18 cp | Jagged Peaks, Highland Keep |
| Sharp Ginger Root | herb | common | 0.08 kg | 9 cp | Trading Post, Cat Jungle |
| Thin Glass Vial | container | common | 0.05 kg | 3 cp | Valenholm Market, Glassblowers |
| Golden Hops | herb | common | 0.05 kg | 7 cp | Newbie Valley, Valenholm Outskirts |
| Hellfire Cinder | catalyst | legendary | 0.2 kg | 240 cp | Hell, Underworld |
| Wildflower Honeycomb | sweetener | common | 0.15 kg | 12 cp | Dryad Forest, Newbie Valley |
| River Mint Sprig | herb | common | 0.03 kg | 5 cp | Stony Brook Forest, Valenholm Outskirts |
| Three-Moons Dew | catalyst | rare | 0.08 kg | 60 cp | Spirit Temple, Enchanted Forest |
| Nightshade Extract | toxin | uncommon | 0.1 kg | 24 cp | Forlorn Forest, Old Sewers |
| Oak-Aged Rum | spirit | common | 0.4 kg | 18 cp | Valenholm Docks, Curly Grubb Inn |
| Reinforced Throwing Flask | container | common | 0.15 kg | 10 cp | Valenholm Market, Alchemy Guild |
| Sanctified Salt | catalyst | uncommon | 0.1 kg | 22 cp | Old Church, Valenholm Temple Quarter |
| Shadow Ash | catalyst | uncommon | 0.08 kg | 28 cp | Sunken Ossuary, Necropolis |
| Pure Silver Filings | catalyst | uncommon | 0.12 kg | 30 cp | Valenholm Smiths, Lynne Mine |
| Silverleaf Herb | herb | common | 0.05 kg | 8 cp | Valenholm Outskirts, Stony Brook Forest |
| Yellow Sulfur Powder | mineral | common | 0.12 kg | 11 cp | Orc Mine, Mountain Dungeon |
| Valenholm Roasted Malt | grain | common | 0.3 kg | 6 cp | Valenholm Market, Trading Post |
| Viper Venom Gland | toxin | common | 0.07 kg | 16 cp | Old Sewers, Southern Wastes |
| Void Shard | catalyst | rare | 0.15 kg | 75 cp | Mindflayer City, Abandoned Tower |
| Widow Spider Sac | toxin | uncommon | 0.09 kg | 26 cp | Insect Mound, Forlorn Forest |
| Wyvern Tail Stinger | toxin | rare | 0.35 kg | 95 cp | Wyvern Cave, Jagged Peaks |

## B.2 Representative Boss Roster Ladder Across All 7 Tiers (`world/content/boss_roster_and_drops.py`)
| Boss Name | Tier | Level | Domain | Lair |
| --- | --- | --- | --- | --- |
| Gnawspine Pack the Flayer | champion_pack | Lv 10 | The Salt-Rat Warrens | Drainage Sluice |
| Cragsting Pack the Cinderlord | champion_pack | Lv 16 | Sunward Cape | Sun-Baked Bastion |
| Stormborn Pack the Skinless | champion_pack | Lv 25 | Verdant Holm | Briarheart Thicket |
| Voidcrag Pack the Hollow | champion_pack | Lv 32 | Gloomhollow Isle | Obsidian Rift |
| Baneripper Pack the Frostbound | champion_pack | Lv 40 | Highmarch | Barbarian Bone-Ring |
| Grimtooth the Flayer | lesser | Lv 10 | The Salt-Rat Warrens | Rat-King Den |
| Ironpelt the Butcher | lesser | Lv 20 | Greymoor Isles | Termite Spire |
| Ironsnarl the Ripper | lesser | Lv 29 | Sunward Cape | Drowned Harbor Vault |
| Crownscourge the Voidtouched | lesser | Lv 40 | Highmarch | Lizardman Ziggurat |
| Ironrot the Ripper | lesser | Lv 50 | Valenholm Holm | Northwatch Cliff Ruins |
| Spinnerbrand the Pale | lair | Lv 51 | The Loom of Silk and Bone | Web-Strung Chasm |
| Sir Malakor the Oathbreaker | lair | Lv 68 | Mistveil Isle | Sunken Paladin Chapel |
| Stingtalon the Unclean | lair | Lv 86 | Greymoor Isles | Dwarven Forge-Tomb |
| Irondrinker the Ripper | lair | Lv 104 | Mistveil Isle | Mire of Carnivores |
| Slageye the Harrower | lair | Lv 120 | Verdant Holm | Elder Oak Hollow |
| Bilerib the Cinderlord | warlord | Lv 121 | The Obsidian Citadel | Iron-Gate Courtyard |
| Mindflayer Overseer Ulth the Hollow | warlord | Lv 155 | Ravenmoor | Mindflayer Cistern |
| Bannerripper the Ashbringer | warlord | Lv 187 | Highmarch | Sun-Bleached Steppe |
| Slagmaw the Impaler | warlord | Lv 223 | The Obsidian Citadel | Black-Glass Nave |
| Basaltbark the Oathbreaker | warlord | Lv 250 | Greymoor Isles | Dream-Valley Rift |
| Saltborn the Dredge | anchor | Lv 251 | The Obsidian Citadel | Chain-Hung Battlements |
| Venomcleaver the Pale | anchor | Lv 299 | Ravenmoor | Gallows Ridge |
| Dread Lich Malvorn the Soulrender | anchor | Lv 350 | The Obsidian Citadel | Black-Glass Nave |
| Spinetalon the Soulrender | anchor | Lv 402 | Volcanic Rifts | Cinder-Vein Bridge |
| Bilescourge the Cinderlord | anchor | Lv 450 | Twinned Holms | Shattered Lighthouse |
| Dreadcrest the Wretched | mythic | Lv 451 | The Ashen Crucible | Submersion Abyss |
| Voidjaw the Maw | mythic | Lv 526 | Gloomhollow Isle | Void-Scar Hollow |
| Drowned Demigod Pelagos the Dredge | mythic | Lv 610 | The Sunken Causeway | Exposed Seabed Shelf |
| Blood-Moon Avatar Sanguis the Ravager | mythic | Lv 680 | The Ashen Crucible | Three-Moon Altar |
| Colddrinker the Ripper | mythic | Lv 750 | The Ashen Crucible | Submersion Abyss |
| Dreadcrest the Starved | apex | Lv 751 | The Ashen Crucible | Molten Throne |
| Mirescale the Bloodletter | apex | Lv 820 | Valenholm Holm | Old Mill Cellars |
| Crypthide the Butcher | apex | Lv 889 | Deep Caverns | Fungal Cathedral |
| Aetherion the Sky Shatterer | apex | Lv 950 | Sky Castles | Summit Crown Keep |
| Moldblade the Butcher | apex | Lv 1000 | The Sunken Causeway | Abyssal Kelp Forest |
