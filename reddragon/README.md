# Reddragon

Reddragon is Sebastian's Evennia MUD, started as a recreation of the Islands of Myth Adventurer Guild.

## What is here

- `crawler/iom_crawler.py` logs into islandsofmyth.org port 3000, walks only the Adventurer Guild, and writes `data/adventurer_guild.json`.
- `scripts/import_world.py` builds or updates that guild inside Evennia. It matches every room, exit, item and NPC by the tag `iom_id`, and updates them in place. It never deletes rooms, so a player stays in the same room.
- `game/` is the Evennia 6.1 game. Telnet is port 4000. The web client is port 4001.
- `scripts/start_reddragon.sh` installs Evennia if needed, starts the server, syncs the world, and opens the tunnels.

## Login

- Guest: `connect guest`. You spawn in Adventurer Guild Entrance.
- Wizard: `connect sebastian <password>`. The password is stored only on the machine, in `.wizard_pw`, and is not in git.

## Live edits

While Sebastian is connected, change `data/adventurer_guild.json` and run `@syncworld` in the game, or run:

```
cd game && ../venv/bin/evennia shell < ../scripts/import_world.py
```

Python code changes are picked up with `evennia reload`, which keeps the Portal and the client connection alive.

## Crawl note

Islands of Myth currently refuses guest logins. The crawler uses a newly created character, `rdscout`. Its password is kept outside git.
