# HOLM

**HOLM** is Sebastian's Evennia MUD. Sebastian chose the name HOLM on 27 Dec 2026 to replace the working codename Reddragon. In Old Norse and Old English a *holm* is a small island, which fits the island-based archipelago world.

HOLM is hosted in the GitHub repository `sebastianbrosche/Reddragon`, in the `reddragon/` folder, and locally in `/workspace/reddragon`. Those technical paths keep the old codename so Evennia, scripts, and git keep working.

The game started as a recreation of the Islands of Myth Adventurer Guild and is growing into Sebastian's own game: Ghost start and races, six Alpha Orders, the three-moon sky, the 7-Day Reboot Meta, the Sovereign Throne, the Pantheon of Gods, and a living city ecosystem.

## Codebase map

| Path | What it holds |
| --- | --- |
| `DESIGN_VISION.md` | Creative brief and design vision, sections 1 to 31 (archipelago world and 3-Tier Intelligence Architecture at the end). |
| `ROADMAP.md` | One major feature drop per 7-day reboot: live baseline, Reboot 1 to 12 plan, open decisions, and the offline reference index. |
| `game/` | The Evennia 6.1 game. Telnet is port 4000, the web client is port 4001. |
| `game/server/conf/settings.py` | Server settings. `SERVERNAME = "HOLM"`. |
| `game/server/conf/connection_screens.py` | Login banner ("Welcome to HOLM!"). |
| `game/world/` | Game systems (logic and data). |
| `game/commands/` | Player and builder commands. `default_cmdsets.py` registers them. |
| `game/typeclasses/` | Rooms, exits, characters, items, monsters, city folk. |
| `tools/bot_swarm.py` | Zero-LLM 6-archetype playtester bot swarm (smoke test). |
| `scripts/start_reddragon.sh` | Installs Evennia if needed, starts the server, syncs the world, opens tunnels. The file name keeps the old codename. |
| `scripts/import_world.py` | Thin wrapper that runs `game/world/import_world.py` inside Evennia. |
| `scripts/test_client.py`, `scripts/autowalk_test.py`, `scripts/eq_test.py` | Small local telnet test helpers. |
| `scripts/build_emotes.py` | Builds `data/emotes.json` from captured emote lists. |
| `data/` | World JSON: Adventurer Guild rooms, Illium city, Undercroft, monsters, starter equipment, emotes. |
| `crawler/` | Old reference crawlers and the Daran Madrox mirror script. Do not run anything that connects to islandsofmyth.org. |
| `reference/` | Offline reference archives (see the index at the end of `ROADMAP.md`). |

### `game/world/` modules

| Module | System |
| --- | --- |
| `races.py` | Ghost start, 27 starter races, 3 quest-locked races, D&D style stat rolling. |
| `guilds.py`, `prestige.py` | Six Alpha Orders, fifteen guilds, mastery, Reincarnation, True Prestige, ability origins. |
| `celestial.py` | Live three-moon celestial clock and day cycle. |
| `combat.py`, `monsters.py`, `spells.py` | Combat, experience, town monsters, Darwinistic resistance, spellcasting. |
| `equipment.py`, `crafting_recipes.py`, `evennia_systems.py` | Starter equipment, crafting, shops, blessings, mail. |
| `reboot.py`, `reboot_meta.py` | Daily world reboot, 7-Day Reboot Meta, hidden mutators, S-curve. |
| `achievements.py` | Snarky "NEW ACHIEVEMENT!" system in three tiers. |
| `dm_persona.py` | The 7 Sovereign Dungeon Master personalities. |
| `chronicle.py` | Rhyming Reboot Chronicle. |
| `throne.py` | Sovereign Throne Room raid boss, Regicide, thematic backlash. |
| `npc_loyalty.py` | NPC loyalty to the Seven, discounts, markups, secret menus. |
| `pantheon.py` | Pantheon, worship, tithing, Belief Is Power, Apostasy, Divine Descent, God-Bane. |
| `blood_bar.py` | DCC Blood Bar. |
| `ecosystem.py` | City food chain, baiting, street-dog companions, Soul Alignment. |
| `illium.py`, `undercroft.py`, `playground.py`, `import_world.py` | Town, Undercroft, newbie playground and Guild Masters, Adventurer Guild import. |
| `quests.py`, `city_quests.py`, `help_entries.py` | Quests and help entries. |

### `game/commands/` modules

`races.py`, `prestige.py`, `playground.py`, `celestial.py`, `combat.py`, `spells.py`, `equipment.py`, `systems.py`, `quests.py`, `achievements.py`, `ecosystem.py` (also `chronicle`), `throne.py`, `pantheon.py`, `blood_bar.py`, plus classic MUD behaviour in `movement.py`, `look.py`, `nomatch.py`, `mapcmd.py`, `autowalk.py`, `emotes.py`, `aliases.py`, and builder sync commands in `syncworld.py` and `syncillium.py`.

## Run locally

```
cd /workspace/reddragon
scripts/start_reddragon.sh
```

Or, if the server is already set up:

```
cd /workspace/reddragon/game
../venv/bin/evennia start
```

Python code changes go live with `evennia reload` in `game/`, which keeps players connected. Check `game/server/logs/server.log` for tracebacks afterwards.

To rebuild or update the Adventurer Guild from `data/adventurer_guild.json`, run `@syncworld` in game, or:

```
cd /workspace/reddragon/game && ../venv/bin/evennia shell < ../scripts/import_world.py
```

The importer matches every room, exit, item and NPC by the tag `iom_id` and updates them in place. It never deletes rooms, so a player stays in the same room.

## Run the bot swarm

```
cd /workspace/reddragon
venv/bin/python tools/bot_swarm.py
```

The swarm creates or resets six ephemeral `playbot_*` accounts (Explorer, Rule-Follower, Grinder, Killer / Level 1,000 Raider, Chaos Gremlin, Socializer), seats The Bureaucrat on the Sovereign Throne, and runs real telnet sessions against localhost:4000. It prints a report per archetype and exits with code 0 only when every check passes (53 of 53 at the current baseline).

Note: the swarm changes world state on purpose. It forces the Bureaucrat as Monarch, kills the Monarch (Regicide, Absolute Chaos backlash), and triggers a Divine Descent. It never logs in as `sebastian`.

## Login

- Guest: `connect guest`. You spawn in Adventurer Guild Entrance.
- New temporary character: type `N` at the login screen, then `save <name>` later to keep it.
- Testing uses the `builder` account, never `sebastian`. Passwords are stored only on the machine and are not in git.

## Reference lock

Never log in to or touch islandsofmyth.org. Reference material is read from offline copies only.
