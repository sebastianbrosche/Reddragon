> STATUS (Sebastian, 1 Jan 2027): this guide is inspiration and background, NOT a rulebook. He does not agree with everything in it. Never hard-code or enforce it as rules. His direct instructions in chat and in the wizard channel always win.

# HOLM Design Principles

Distilled from Sebastian's game design guide (Discworld x Dungeon Crawler Carl MUD) and core text-RPG rules.

## 1. Core Foundations
- Pizza Box Design Doc: keep blueprints concise and playable, treat docs as a foundation rather than a prison.
- Embrace the Ugly Prototype: validate parser, combat loop, and narrator voice directly in the terminal before expanding content.
- Playtest Early and Cut Mercilessly: fix confusion and friction immediately; never keep clunky mechanics out of stubbornness.
- Unique Inside a Familiar Form: keep classic MUD navigation, inventory, and combat syntax intuitive; put HOLM's twist in voice, systemic interactions, and reactive consequences.
- Magic Sauce: Pratchett's dry bureaucratic satire paired with Dungeon Crawler Carl's sarcastic System AI sitting on top of rock-solid deterministic rules.

## 2. Predictable Yet Surprising Mechanics
- Strict Verb Parsing: consistent Command -> Parse -> World State Update -> Output loop so the interface disappears into conversation.
- Strategic Pacing Over Typing Speed: balance/equilibrium gates, ticks, and timed Openings reward attentive sequencing rather than keyboard mashing.
- Predictable Physics, Absurd Edge Cases: broad consistent skills apply in unexpected places; when players find clever rule-abiding cheese, let the math work, let the adaptive system self-correct outliers, and let the ruler roast them for it.

## 3. Voice, Lore, and Narrator as Character
- Layer 1 (The World): grounded in mundane bureaucracy, guilds, and dry human absurdity.
- Layer 2 (The System / Ruler): opinionated comedic foil delivered through achievements, notifications, descriptions, and snarky ruler reactions.
- Kill Walls of Text: never dump exposition blocks; pack wit into short examine tags, error messages, menus, and combat logs (phone width 36 to 38 chars).
- Comedic Foil Trap: if a warning dares the player not to do something stupid (like eating slime jelly), let them do it and give them a survivable, funny consequence.

## 4. Quests, Pathways, and Choice Architecture
- Quality-Based Narrative and Storylets: unlock quests and encounters from player qualities rather than brittle branching trees.
- No Needle-in-a-Haystack Puzzles: reward combining known rules, not guessing hidden verbs.
- Soft Failure Loops: failures create stories (scars, recovery, snarky ruler notices) instead of dead ends.

## 5. Multiplayer Balance and World Longevity
- Multiple Ladders, Easy Switching: combat, guilds, crafts, exploration, lore quests, and Task Points all matter.
- Mandatory Downtime and Socializing: safe hubs, fountains, campfires, and planned no-kill interlude events pull players together.
- Ownership and Lasting Impact: named street dogs, plaques, titles, and guild seats leave a mark without letting clutter pile up.
- Expressive Fertility Over Sterile Balance: never nerf fun discoveries; let the Adaptive Director self-balance dominant exploits.

## 6. Wave 1 and Wave 2 Audit Against These Principles
- Wave 1 aligned: early XP curve (6 to 7 kills for L1->L2, IoM curve intact at L6+), stat-derived max HP, faster N character start, killed walls of text and room-entry dumps, calm neutral NPC/system colors, clean one-step quest talk flow, edible slime jelly with snarky debuff, family target aliases (kill frog / kill bug), sapience-aware animal emotes, race-specific Blood Bar finishers, Bloodmancer own-blood risk-reward mastery, rotating newbie quests, and playbot immersion (*Name, hidden from Adventurers' Guild).
- Wave 2 aligned: equipment boss drops + respawn safety + recall room-lock enforcement, full formed-party XP sharing with weaker-kill attenuation + machine-readable xp_report, smooth overcap pricing (6.5% to 14% ramp) + skill/spell wishes (+15% each) + spell scaling past 100%, 7-day IP auto-login after first level-up, capped/aged lasting named street dogs, planned no-kill social interludes, race drawbacks and subtle discoverable synergies registered with the Adaptive Director, and rate-limited LLM ruler behind a flag with deterministic stub fallback.
