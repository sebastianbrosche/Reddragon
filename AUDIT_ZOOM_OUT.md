# HOLM Zoomed-Out Architecture and Command Audit

Snapshot: Sunday 27 Dec 2026, 18:05 Lisbon time. Read-only audit of `/workspace/reddragon/game/`. No game file was edited, and no reload or git action was run.

Scope note: the live integration pass was still writing `commands/v5_commands.py` while this audit started. At 18:00:34 the server log shows `CharacterCmdSet` failed to import (`cannot import name 'v5_commands'`) and Evennia fell back to the plain default cmdset, so for about a minute no HOLM command existed in game. The file was completed at 18:01:31 and the server reloaded cleanly at 18:01:37 and 18:05:18. Everything below describes the tree as of 18:05.

## Executive summary

| Bucket | Custom HOLM command keys |
|---|---|
| KEEP (authentic MUD player verb) | 87 |
| FOLD INTO `cast` / `use` | 10 |
| FOLD INTO world verbs / NPCs / `score` / `help` | 39 |
| MOVE TO BUILDER-ONLY cmdset | 7 |
| **Total custom keys registered** | **143** |

Plus 12 direction keys (north ... out), all KEEP. Plus Evennia defaults that players can reach (say, whisper, give, who, page, and so on), all KEEP.

Headline findings:

1. **The new `cast` / `use` layer is a print-out, not gameplay.** `cast` and `use` in `v5_commands.py` override the older working `cast` (60 live spells with targets and damage) and `use` (live combat skills). The new versions mostly print a stat line such as `[CAST X] guild=... power=...`. They also hand out `skills.setdefault(slug, 80.0)`, so any character casts or uses any guild ability at 80% without learning it.
2. **Later registration silently replaced real verbs.** `train` (old: `train <skill>`) is now `train <guild> <skill>`. `ferry` (Hell's Cinder Ferry death exit) is now the island ferry. `use` no longer uses inventory items. `drink`/`quaff` no longer touch real item objects.
3. **Two parallel guild universes.** The live guilds are 21 renamed HOLM orders (`guilds.py`, `prestige.py`, `freestanding_guilds.py`, 130 abilities). The Wildchild tree has 145 guilds and 271 abilities under the original Islands of Myth names. They share 0 guild keys and only 11 ability keys.
4. **Lots of content is data only.** The 4 flagship dungeons (416 rooms), the 211 Wildchild sub-area packs, both bestiaries (472 monsters), and the Living Roads module are not spawned into the live world. The live database holds 522 rooms.
5. **Guild Masters were not moved.** The live database still has all 20 Guild Masters in the Hall of Guild Masters, not Central Square. `plaza` prints a list from a Python dict instead.

Top 5 fixes are in section 4.

## 1. Command inventory and classification

Registered from `commands/default_cmdsets.py` (CharacterCmdSet) plus the persistent `ReddragonSystems` cmdset that `world/evennia_systems.py` attaches to every character at server start. AccountCmdSet only adds `@syncworld` and the nomatch handler.

Where two commands share a key, the one added last wins (same priority). Order of addition: Evennia defaults, base HOLM modules, systems cmdset, wave3, v4, v5.

### 1a. KEEP: authentic MUD player verbs (87)

| Command (aliases) | Source | Note |
|---|---|---|
| north, south, east, west, ne, nw, se, sw, up, down, in, out (12 keys) | movement.py | Exact-match directions. Counted separately from the 87. |
| look (l, ls, la, examine, ex) | look.py | |
| warp | movement.py | Return to the Adventurers' Guild Entrance. |
| get, drop, keep, unkeep, wear (hold), wield, remove, unwield, equipment, inventory | equipment.py | Real Evennia objects. |
| drink, quaff, sip, apply, rub, eat | equipment.py | Real item objects. `quaff` and `drink` are currently shadowed by v5 (see collisions). |
| use | prestige.py / equipment.py | KEEP as the single skill verb, but it must also fall through to `use <item>` for inventory items. |
| cast | spells.py / v5 | KEEP as the single spell verb. The v5 version must call the real spell engine (see fix 1). |
| kill, consider, score, ss, flee, combat, loot | combat.py | |
| assess, range, advance, stepback, hold, cs | v4_commands.py | Range-band combat verbs. `advance` also routes to level-up at Achman. |
| brace, duck, shove, cover | wave3_commands.py | Telegraphed boss counters. |
| formation, swap, passtorch, lighttorch | wave3_commands.py | Marching order. |
| talk (greet, hail, ask) | quests.py | `ask` should become the front door for NPC services. |
| quests, full (hunger) | quests.py | |
| skills, spells, train | prestige.py | `train` is shadowed by v5. |
| class (join, joinguild) | prestige.py / playground.py | Registered twice, same behaviour family. |
| save | playground.py | Claims a permanent name for ephemeral newbies. |
| race, roll, accept, stats | races.py | Race and stat creation flow. |
| finger, xpwho | spells.py | |
| challenge | throne.py | Throne room duel. |
| worship, pray, tithe | pantheon.py | Shrine verbs. |
| bless | systems.py | Asks a guard or priest. Could later be `ask <npc> bless`. |
| feed, bait | ecosystem.py | Real world interactions with dogs and rats. |
| list, buy, sell, purse, trade | systems.py | Shop and barter. |
| recipes, craft | systems.py | Evennia crafting contrib. `craft` is shadowed by v5. |
| mail | systems.py | |
| ferry (sail) | v5 / wave3 | KEEP as travel, but split the two meanings (see collisions). |
| read, throw, graft | v5_commands.py | Authentic item verbs, but they act on catalog keys, not inventory objects. |
| party | v5_commands.py | KEEP, but today it is a stub that only reports Dragon form status. |
| hell, resurrect, reborn | wave3_commands.py | Death realm exits. `reborn` here is the Hell choice, not the Healer spell. |
| wish, wishes, sacrifice | wishes.py | Wishing Pool and Collector's Altar. |
| audio | v5_commands.py | Client setting, like `combat` display settings. |
| autopilot, pp, command, uncommand, emoteapropos, showemote | autowalk, aliases, emotes | Quality-of-life verbs. Fine to keep. |

Evennia defaults players can use, all KEEP: say, pose (emote), whisper, give, home, nick, setdesc, access, page (tell), @channel, @about, @time, who, quit, ooc, ic, option, password, charcreate, chardelete, color, quell, style.

### 1b. FOLD INTO `cast` / `use` (10)

| Command | What it is | Replacement |
|---|---|---|
| cleave | Ironbound strike | `use cleave [target]` (already works through the old `use`) |
| backstab (bs) | Nightblade opener | `use backstab [target]` |
| bloodburn (unleash) | Blood Bar release | `use 'blood burn'` |
| volatile | Stable vs Volatile loadout toggle | `use 'volatile stance' on/off` (or `use volatile`) |
| channel_void | Void Charge upkeep | `cast 'channel void'` |
| stabilize_crystal (stabilize) | Druid Focus Crystal upkeep | `use 'stabilize crystal'` |
| appraise (sage) | Sage appraisal | `use appraise <item>`, or `ask <sage> appraise <item>` at the Sage NPC |
| godbane (unbelief) | Shard of Unbelief relic | `use 'shard of unbelief' [god]` on the carried relic |
| reincarnate (reinc, respec) | Prestige respec with 10% tax | `cast 'reincarnate' at <player>` by a living Healer, keeping the guild choice and `confirm` step as arguments. Note the meaning clash: prestige uses "reincarnate" for respec, v5 uses it for the Healer spell. Pick one meaning and name the other clearly in `help`. |
| prestige_sacrifice | God-Sacrifice True Prestige | `sacrifice <god> <maxed skill> confirm` at the god's altar, merged with the existing `sacrifice` verb |

Already handled correctly: there is no `dragonlord`, `shift`, `chalk` or `lodestone` command. Dragon form is `use 'shapeshift' dragon` or `cast 'dragon form'`, chalk is `use 'chalk mark' <glyph>`, lodestones are `cast 'create navigation stone'` and `use lodestone`. Keep it that way. One gap: the trap lodestone text promises a `kick stone` reaction, but `kick` is only an emote, so the escape does nothing.

### 1c. FOLD INTO world verbs / NPCs / `score` / `help` (39)

| Command | Fold into |
|---|---|
| plaza (guildmasters) | `look` in Central Square, once the Guild Masters are real NPCs there. `look <guildmaster>` shows skills and services. |
| guildtree (gtree) | `help guilds <guild>` and `ask <guildmaster> tree` |
| guild (tree, guildtree alias) | same as above. `guild <name>` join moves to `join <guild>` at the Guild Master. |
| guilds (guildlist, orders) | `help guilds` |
| service (guildservice) | `ask <guildmaster> repair`, `ask <player crafter> repair` |
| achman (ask achman) | `ask achman <topic>` through `talk`/`ask`, only when Achman is in the room |
| scales (artifacts) | `score` for hunger and alignment, `examine <item>` for condition, `help scales` for the tables. Today it prints tier counts and runs a fake repair on a hardcoded sword. |
| lastnight | `sky`/`tide` readout and the Valenholm Chronicle |
| tide, sky | Merge into one `sky` (or `time`) readout. Two commands show the same moons. |
| reboot (uptime), meta | Merge into the same time readout |
| chronicle, paper (news) | One newspaper verb: `read chronicle` / `paper`. Today there are two chronicles. |
| events, ecosystem | `paper` rumours, or `look` at the street |
| pantheon (gods) | `look` at the temple altar, `help pantheon` |
| forsake, atone | `pray forsake` / `pray atone` at a shrine, or `ask <priest>` |
| throne, exiles, brand, dynasty | `look` at the throne, the notice board, or `help ascendancy` |
| map | `look` (room already shows exits), or keep only if Sebastian wants a map |
| races (racelist) | `help races` and the race picker at creation |
| raceinfo (racetraits) | `race <name>` and `score` |
| pickrace | `race <name>` (races.py already does this) |
| traits, blessings | `score` |
| stats | `score` (keep only if creation needs it) |
| ap (profile) | `score` or `finger` |
| guilditem (emblem) | `equipment` |
| explore | `score` |
| inquire | `ask` / `talk` |
| siltmarket | `list` / `buy` / `sell` at the market board object |
| partybalance | `party` |
| tp (task points) | `score` or `wishes` |
| achievements, snark | `score` for achievements, `combat`/`option` for the snark toggle |

### 1d. MOVE TO BUILDER-ONLY cmdset (7)

| Command | Why |
|---|---|
| rollitem | Spawns a rolled catalog instance for inspection. Test harness. |
| bosses | Browses 255 bosses from data. Wiki, not play. |
| champions | Previews a generated champion pack. |
| dungeons | Browses flagship dungeon data that is not spawned in the world. |
| guildkit (kit) | Design table of Stable vs Volatile kits. |
| lastnight | Elevation flood inspector with an `elevation_m` argument. Move to builder, and let players read the flood from `sky` and the room. |
| monsterdebug | Says "Builder tools" but its lock is `cmd:all()`. It checks builder inside, but players still see it in help. Lock it `cmd:perm(Builder)`. |

Already builder-locked: `@syncworld`, the city area sync builder command, `@synceq`, `@reboot`, `descent`.

### 1e. Key collisions (later registration wins)

| Key | Competing commands | Winner now | Problem |
|---|---|---|---|
| cast | spells.py, v5 | v5 | Real spellcasting replaced by library print-out. |
| use | equipment item verb, prestige skill verb, v5 | v5 | `use <item>` on inventory items no longer works. Real combat skills replaced. |
| train | prestige, v5 | v5 | `train <skill>` syntax broken. v5 trains into `v5_skills`, separate from real mastery. |
| quaff, drink | equipment item verb, v5 | v5 | Drinks a catalog name, not a carried potion. |
| craft | systems (contrib), v5 | v5 | Old recipes unreachable through `craft`. |
| ferry | wave3 Hell Cinder Ferry, v5 island ferry | v5 | Dead players in Hell lose the Cinder Ferry exit. Hell ferry alias `cinderferry` still works. |
| advance | playground level-up, v4 range step | v4 | v4 delegates to level-up inside Achman rooms, so OK for now. |
| class, join | playground, prestige | prestige | Duplicate registration. |
| guildtree | prestige `guild` alias, v5 | v5 | Two guild trees with different guild names. |
| pickrace | races `race` alias, v5 | v5 | Two race pickers writing `db.race`. |
| hold | wear alias, v4 hold | wear (added earlier?) | `hold` is an alias of `wear`, which clashes with the combat `hold` verb. Check which one answers. |

## 2. Duplicated and fragmented world modules

| Cluster | Files | Live today | Single source of truth and order |
|---|---|---|---|
| Races | `races.py` (30 races, stats, Ghost start), `race_traits_full.py` (30 full Wildchild profiles), `potions_and_scrolls.py` (`RACIAL_TRAINING_CAPS`), `content_packs/races_enriched.py` (lore) | races.py | Make `races.py` the one race record. Merge traits, caps and lore into it keyed by the same race key. Then retire `race_traits_full.py` and the caps table as separate stores. |
| Guilds | `guilds.py` (21 renamed orders), `freestanding_guilds.py` (4), `prestige.py` (`CLASSES`, `SKILLS`), `wildchild_guild_tree.py` (145 guilds, 271 abilities), `guild_mastery.py` (bound items, over-cap), `v4_core.py` (`GUILD_ABILITY_KITS`) | guilds.py, prestige.py | Decide the guild naming once (renamed HOLM orders vs original names). Build one guild registry with parent tree, abilities, mastery links, services and reboot gear. Map old keys to new keys in one alias table so existing characters keep their guild. Order: guild registry, then abilities, then mastery math, then services. |
| Spells and skills | `spells.py` (60 live spells), `prestige.py` skills, `combat_depth.py` (`DEPTH_ABILITIES`), Wildchild skills and spells | spells.py, prestige.py | One ability table with `kind = spell or skill`, syntax string, cost, and effect hook. `cast` and `use` read only this table. |
| Bestiary and bosses | `monsters.py` (live town spawns), `content/bestiary_low_mid.py` (264), `content/bestiary_high_bosses.py` (208 + 25 elites + 12 anchors), `content/boss_roster_and_drops.py` (255 bosses) | monsters.py | Bestiaries and boss roster share no names, so they are parallel rosters. Make one bestiary keyed by monster id, with a `boss` flag and drop table. Then spawn from it. |
| Items and loot | `equipment.py` (starter spawn), `content/daran_equipment.py` (2,152), `content/loot_economy.py` (374 catalog, sets, legendaries), `item_rolls.py` (roller over both), `potions_and_scrolls.py` (consumables), `alchemy_crafting.py` (reagents, recipes), `crafting_recipes.py` (contrib recipes), `core_scales_and_artifacts.py` (lodestones, spellbooks, rings) | equipment.py | One item catalog with source tags, one consumable table, one recipe table. `item_rolls.py` already reads both equipment catalogs, so start there. |
| Combat | `combat.py` (live 3 second rounds), `combat_depth.py` (range bands, volatile), `tactical_combat.py` (telegraphs, formation), `v4_core.py` (XP curve, kits, Hell costs, party balance, low tide), `blood_bar.py` | combat.py | `combat.py` is the engine. Move range, telegraph and formation rules into it as helpers. Split `v4_core.py` by topic: XP curve to progression, Hell costs to Hell, tide to tide. |
| Time, reboot, tide | `reboot.py` (daily 04:00), `reboot_meta.py`, `last_night.py` (weekly 7-day submersion), `submersion_tide.py`, `celestial.py`, `chronicle.py`, `newspaper.py`, `world_memory.py` | reboot, celestial, chronicle, newspaper | Two reboot clocks (daily and weekly) with separate chronicles. Write down which clock is canon, then one world clock module and one Chronicle. |
| Travel | `island_ferries.py`, `areas/hell.py` Cinder Ferry, `warp` | warp, Hell | One ferry table. Island ferry and Hell ferry are different services that share a verb. |
| Money | silver and bronze (`db.silver`, `db.bronze`), copper (`db.v5_copper`, v5 gives at least 5,000 free copper) | silver/bronze | One purse. Convert copper into the existing silver and bronze. |
| Character state | `db.mastery`, `db.char_class`, `db.guild_mastery_state` vs `db.v5_skills`, `db.v5_overcaps`, `db.v5_form` | old attrs | One skill and mastery store. v5 must read and write the real one. |
| Not wired live | `living_roads.py`, `content/dungeons_flagship.py`, `areas/subareas/` (211 packs), both bestiaries | none | Either spawn them through the area loader or mark them as future content. Do not expose them through player commands. |

Consolidation order: (1) character state and purse, (2) ability table for `cast`/`use`, (3) guild registry, (4) races, (5) items and consumables, (6) bestiary, (7) world clock and Chronicle, (8) spawn missing areas.

## 3. Collisions with Sebastian's design locks

- Dragon Lord is correctly a Shapeshifter form behind `use`/`cast`, with party refusal. But `party` itself is a stub, so the refusal is not tied to a real party system.
- Guild Master plaza: requested for Central Square, but the 20 real Guild Master NPCs are still in the Hall of Guild Masters, and `plaza` lists 25 masters from a dict.
- Reincarnate and reborn must stay live-Healer only. v5 refuses NPC reincarnate, which is good, but the older `reincarnate` respec command still exists with a different meaning.

## 4. Top 5 un-MUD-like design shortcuts and cleanup plan

1. **`cast` and `use` became report printers and bypass learning.** Fix first. Make v5 `cast`/`use` a dispatcher: if the ability is a known live spell or skill, call the existing engine. Otherwise call the Wildchild ability only if the character has learned it in the real mastery store. Remove `setdefault(slug, 80.0)`. Restore `use <item>` fallthrough to inventory items. Restore `train <skill>` and keep Guild Master training as `train <skill>` while standing at the master.
2. **Systems live in commands and dicts, not in rooms, NPCs and objects.** `plaza`, `guildtree`, `service`, `scales`, `bosses`, `dungeons` and `achman` answer from Python tables anywhere in the world. Plan: spawn the Guild Masters as NPCs in Central Square, make `ask <npc>` and `look <npc>` the way to see trees and services, and delete the menu commands.
3. **Consumables, crafting and lodestones ignore real objects.** v5 `quaff`, `read`, `throw`, `craft` and `graft` take catalog names and never check inventory, and crafted results are not created as items. Chalk sigils are a room attribute (`v5_chalk_sigils`) that `look` never shows, and lodestones are a dict on the character. Plan: make potions, scrolls, chalk, lodestones, spellbooks and lava gear real `GameItem` objects. Chalk becomes a visible room object that others can `look` at and scuff, and that the reboot clears.
4. **Debug-style output.** v5 prints tags like `[QUAFF OK]`, `[TRAIN FAILED]` and fields like `reason=`, `provider=`, `can_join_party=False`, `reboot_bound=`. Plan: rewrite every v5 message as in-world prose in the style of the older commands, and keep machine fields for tests only.
5. **World content that exists only as data, and travel that cheats.** The 416 flagship dungeon rooms, 211 sub-area packs and 472 bestiary monsters are not spawned (live DB: 522 rooms). The island `ferry` works from anywhere (it retries from the Valenholm docks), and it creates a fresh unlinked dock room when a dock tag is missing (2 of 9 dock keys, `main_path_r25_032` and `lorien_forest_r44_036`, match no room). Plan: spawn the missing areas through the area loader, require the player to stand at a real dock, fix the two dock keys, and never auto-create rooms. Restore the Hell Cinder Ferry under its own verb or under `ferry` only inside Hell.

Also worth fixing soon: the free 5,000 `v5_copper` starter purse, the `party` stub, and `kick stone` being only an emote.

## Next step

The live integration pass owns the code right now. After it finishes and the 20-bot test reports, apply fixes 1 and 5 first (they break real play), then 2 to 4, then run the bots again.
