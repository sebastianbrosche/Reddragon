# HOLM Vision and Creative Brief for Agents

**HOLM** is the official name of this game, chosen by Sebastian on 27 Dec 2026. It replaces the working codename Reddragon. In Old Norse and Old English a *holm* is a small island. The code still lives in the GitHub repository `sebastianbrosche/Reddragon` and the local folder `/workspace/reddragon`, and those technical paths keep their old names so nothing breaks.

## Note to Any Agent Working on This Repo (Antigravity, Codex, Claude, Builder, and Future Agents)
Sebastian wants to be **genuinely surprised** by what you build. Treat every section below as a **directional vision, not a rigid specification**. You have **very free hands** to interpret, remix, expand, or heavily modify these mechanics as long as the game stays fun, atmospheric, cohesive, and surprising.

Keep these few standing craft rules in mind:
- **Maximum Game Per Token:** Optimize for development speed, clean data-driven structures, and squeezing as much playable, atmospheric game as possible out of every agent token. Prefer reusable registries, composable mechanics, and sharp abstractions over boilerplate.
- **Eloquent English prose and rich vocabulary:** Rooms, items, NPCs, quests, and dialogues should read like literary fantasy and draw from a vast, varied English lexicon rather than repeating the same handful of adjectives.
- **No em dashes or en dashes** anywhere in game text, docs, or code comments. Use periods, commas, or parentheses.
- **Metric units everywhere** (kg, m, cm).
- **Never connect to or touch `islandsofmyth.org`.**
- **Test as `builder`, never `sebastian`.**
- **Editorial naming taste:** Quest, event, and item titles are edited by a human eye. Never copy clunky or quirky AI-generated phrases verbatim, such as a stray body length in meters pasted into an event title. Rewrite them into crisp, natural fantasy titles, as with "The Beached Leviathan". Metric measurements belong in prose descriptions only, where they read naturally. A generated name is a draft, never a strict requirement.

---

## 1. True Prestige vs. Reincarnation
- **Reincarnation** is classic respeccing: refunding XP (with taxes/discounts) so a player can switch classes and rebuild.
- **True Prestige** is a much deeper sacrifice: you reset completely back to Level 1 and 0 XP, losing all other XP, skills, and spells, **except you permanently keep one maxed-out skill or spell** that transfers to any future class.
- Doing this repeatedly lets players assemble wild cross-class builds, while constantly turning high-level veterans back into powerful newbies who want to group up with real beginners.
- **Creative freedom:** Feel free to invent prestige titles, visual flair, diminishing/interesting cross-class synergies, guild ceremonies, or unexpected twists on how legacy skills interact with new classes.

## 2. Alive Newbie Areas and Anti-Tedium Hunting
- Classic MUD newbie zones often turn into ghost towns once players outlevel them. HOLM's newbie areas should stay buzzing with both fresh players and Prestige veterans.
- **Variety and tenacity over mindless grinding:** Reward players for staying sharp and hunting *many different* monster types rather than camping one static room (for example, escalating bonuses for killing many distinct species within an hour, streaks, daily starter-zone bounties, or emergent events).
- **Creative freedom:** Experiment freely with bounty boards, hunting contracts, rival hunters, world modifiers, or social bonuses for partnering a veteran with a true newbie.

## 3. Dynamic, Shifting Hunting Areas (Anti-Bot Design)
- Grinding the same fixed crisscross path until a zone respawns is dull and trivially bottable.
- At least some hunting areas should **dynamically change** (shifting room layouts, rotating passages, changing weather/hazards, or roaming packs) so players have to actually read, explore, and adapt.
- **Creative freedom:** Build shifting mazes, tidal caverns, migrating monster ecosystems, or procedural pockets however you think makes exploration feel alive.

## 4. Uncapped Leveling and Asymmetric Scaling (Solo Early, Party Later)
- **No level cap:** Each level can cost roughly 25% more XP than the last, stretching upward indefinitely.
- **Solo-to-party curve:** Early areas and low-tier monsters should feel great solo, while higher-tier areas and heavily respawned monsters should scale steep enough (in strength and mechanics) that taking down big targets genuinely rewards or requires a party.
- **Monster respawn escalation:** Killing a monster makes its neighborhood respawn come back stronger and higher level (with a drop-off/plateau so it never breaks the math infinitely).
- **Creative freedom:** Tune the curves, add party-friendly mechanics (threat, wards, combos, debuffs), and revise numbers whenever playtesting shows a better feel.

## 5. Reboot Cycle Rhythm (Fast XP Early, High Loot Late)
- Reboots (currently daily, potentially weekly later) should have a distinct emotional arc from start to finish:
  - **Early reboot:** Monsters are softer (for example, starting weakened at half HP right after reboot) and XP-rich, sparking an exciting post-reboot rush where players log in to mass-hunt and level fast.
  - **Late reboot:** As monsters respawn and harden, XP tapers while **loot drop rates and gear quality climb sharply**, turning late-reboot hunts into high-stakes party expeditions for rare treasure.
- **Creative freedom:** Play with reboot phases, world announcements, seasonal/reboot-only boss mutations, or treasure waves.

## 6. Living / Antique Equipment (Combating Power Creep)
- Classic RPG power creep happens when new updates constantly print stronger swords that make old gear worthless.
- Instead, **equipment should grow with its owner and age (antiquity)**: a blade or helm carried through years and thousands of battles hardens, levels up, and awakens new traits.
- **Real stakes and breakage:** Gear wears down with use. Normal upkeep keeps it healthy, but letting a cherished piece **break completely** carries serious weight: losing a level or magical feature, or requiring an extraordinarily costly or rare quest/event to mend.
- **Creative freedom:** Invent weapon histories, inscriptions earned from famous kills, quirky flaws, blacksmith mastery rituals, or legendary antique salvage mechanics.

## 7. Path of Exile Inspired Skill and Passive Tree
- Beyond the fifteen guild trees (organized under the six Alpha Orders), HOLM's progression should grow toward a **sprawling, interconnected passive and skill web** inspired by Path of Exile.
- Guild trees provide the backbone and class fantasy, while a shared constellation of passive nodes, travel links, notable clusters, and game-altering keystones lets builds cross-pollinate in unexpected ways.
- Imagine a Nightblade threading into Stormbinder elemental penetration nodes, or a Dawnweaver sacrificing raw healing to turn wards into radiant retaliation.
- **Creative freedom:** Design ASCII or web-viewable constellation maps, cluster sockets, jewel slots, keystone trade-offs, or Prestige-unlocked bridges between distant guild trees.

## 8. Main, Quest-Locked, Item-Bound, and One-of-a-Kind (Stealable) Spells
- Abilities should never come from just one flat trainer list. Separate them into four distinct tiers of prestige and discovery:
  - **Main guild skills and spells:** Learned and mastered inside your guild tree (and permanently portable via True Prestige).
  - **Quest-locked abilities:** Rare techniques and incantations that no guild master teaches, unlocked only by uncovering secrets and completing demanding quests.
  - **Item-bound abilities:** Spells and combat arts that exist only while carrying, wearing, or wielding a specific artifact (lose or unequip the relic, and the spell vanishes from your fingers).
  - **One-of-a-kind realm spells (stealable relics):** Extraordinary spells or powers usable by **only one player in the entire realm at a time**. Holding one paints a target on your back: rivals can hunt or steal it, and if you hoard it without actually using it (or without holding its bound catalyst), it slips away back into the world.
- **Creative freedom:** Build realm-wide rumors when a unique spell changes hands, upkeep timers, theft counters, or secret quest chains that unlock forbidden incantations.

## 9. Diablo 2 Inspired Itemization, Breakpoints, and Equipment Sets
- Loot should feel deeply mechanical, tweakable, and build-defining, drawing straight from the brilliance of Diablo 2:
  - **Feel-changing stat breakpoints:** Stats like **Faster Cast Rate (FCR)**, **Faster Hit Recovery (FHR)**, attack tempo, and movement or teleport speed should hit meaningful breakpoints that noticeably transform how fast and snappy a character plays.
  - **Deep item modification:** Let players customize and tinker with gear through sockets, runes, gems, runewords, enchanting, tempering, and careful reforging.
  - **Synergistic Equipment Sets and cross-item combos:** Items should talk to each other. Partial and full Equipment Sets, paired rings, and clever stat interactions should let players engineer wildly specialized loadouts for raw burst damage, blazing cast or attack speed, tanky recovery, or lightning-fast teleportation across the world.
- **Creative freedom:** Invent runeword recipes, set bonuses that unlock new skills or alter existing spells, crafting stations, and rare affixes that make finding an odd-looking item exciting.

## 10. Voice, AI-Agent Co-Pilot Play, and Botting With In-World Risk
- **Three ways to play:** HOLM should welcome classic text MUD play on screen, hands-free play by **voice** (for example while driving, without being tied to a screen), and delegating expeditions to an **AI agent or player-built bot** ("go clear this zone, do not kill-steal if you run into someone, heal if HP drops").
- **Automation allowed, not admin-nuked:** Instead of banning or nuking botters out-of-game like older MUDs, embrace AI agents and bots as part of the living world and balance them with real in-world risk.
- **Active-play advantage through visual and subtle cues:** Design threats, traps, and rogue encounters with cues that plain-text bots, scripts, or voice and agent autopilots miss or react too slowly to (for example, a subtle color-only tell like a line printed in red when a rogue slips into the room to pickpocket coin or gear, or timing and visual traps).
- **Consequences for autopilot:** Active players watching the screen spot the cue and counter or evade it safely. Autopilot players and bots still get to run, but take real risk: coming back to find a rogue stole a piece of equipment or silver, or that they are trapped for an hour.
- **Creative freedom:** Invent pickpocket rogues, color-coded tells, voice-friendly terse combat modes, agent-safe etiquette hooks, and clever environmental traps.

## 11. Preliminary Plugin and Native Module Strategy (Blood Language)
- **Permanent backbone rule:** **Python and Evennia remain the permanent backbone of HOLM.** Every core server system, account, database object, and command lives in Evennia.
- **Blood as an active preliminary plugin option:** Moving forward, agents may actively consider the **Blood** systems language (`anomalyco/blood`, compiled via `blood build --emit cdylib` to a C-ABI `.so` shared library loaded from Python via `ctypes`, or compiled to WASM/TUI) wherever it genuinely delivers **Maximum Game Per Token**: faster agent iteration (sub-second incremental checks, built-in property-based testing and finite-state model checking via `pkg/verify`) or higher runtime speed (combat formulas, reboot-cycle scaling curves, shifting-zone generation, or economy invariants).
- **Zero lock-in boundary:** Any Blood module **must sit behind a thin, replaceable C-ABI plugin boundary with a pure Python fallback**, so HOLM keeps running cleanly with zero lock-in if Blood ever stalls, changes syntax, or breaks.

## 12. Contributing Back to Evennia
- Whenever development on HOLM uncovers a genuine limitation, rough edge, or bug in Evennia itself, we want to contribute the fix or improvement upstream via pull requests to Evennia.
- Be transparent and upfront in every upstream PR that Grok Bot (or the collaborating AI agent) helped develop the change, written cleanly, tested thoroughly, and submitted sincerely to help move Evennia forward.

## 13. Ghost Start, Races (Including 3 Quest-Locked Races), and D&D Stat Rolling
- **Ghost start:** Every brand-new character begins as a **Ghost**, a formless soul with the neutral baseline of **10** in every stat (STR, DEX, CON, INT, WIS, CHA). A Ghost can explore, kill monsters and earn experience right away, without picking a name or a race first.
- **Many races with very different stats:** Adapted from Wildchild's Islands of Myth race roster: 27 starter races (Human, Elf, Dwarf, Troll, Giant, Hobbit, Mindflayer, Faerie and more), each with its own stat baselines, traits and guild affinities, so some races suit bruisers, some casters, some rogues. See `reference/wildchild_races_mapping.md`.
- **3 quest-locked races:** Celestial Mage, Ghyrdon and Gnoll can only be taken after completing a quest (unlock hook: `char.db.unlocked_races`).
- **D&D style stat rolling:** Picking a race (`race pick <race>`) rolls every stat independently from **-45% to +45%** around that race's baseline (a Troll with STR baseline 14 can roll from about 8 to about 20). Each stat shows its rolled value, the race baseline, the roll versus the race, and the exact **+X% / -X% versus normal (10)**, plus an overall average. The player types `roll` as often as they like until happy, then `accept`.
- **Reincarnation re-rolls:** Reincarnating returns the character to Ghost form, so every reincarnation gives a fresh race pick and a fresh stat roll.
- **Creative freedom:** Later, race stats can feed combat, carrying capacity, spell power, Diablo 2 style item requirements and breakpoints, and quest or item paths that unlock the rare races.


## 14. The Six Alpha Orders (Sebastian's Guild Cosmology)
Sebastian regrouped the guilds by where their power comes from. These six Alpha Orders are the backbone of guild identity, and future agents may add guilds, branches and hybrids inside them freely.

- **Order of Steel** (blades, blunt weapons, shields, archery, projectiles): Ironbound (Fighter and Warrior), Sylvan Warden (Archer and Ranger), and Ashen Fist (Martial Artist). Martial Artist placement: Steel, since the trained body strikes like a blunt weapon. Sebastian may move it to Shadows later.
- **Order of Matter** (magic rooted in this world, its environment and matter: fire, electricity, physical elements, nature): Stormbinder (Elemental Mage), Grovekeeper (Druid), Skinchanger (Shapeshifter).
- **Order of the Void** (unseen dimensions, planar and chaos magic): Arcane Evoker (Void and unseen magic, with the Chaos path). Order of the Void and Chaos is one of the core paths. Cosmologist bridges Matter and Void.
- **Order of the Protectors** (wards, healing, auras, and offensive holy protection): Aegisweaver (Abjurer), Dawnweaver (Healer), and the Paladin or Crusader, the offensive protector (for now an alias of Dawnweaver, a future guild of its own).
- **Order of Blood** (dark magic, death, blood, anti-healing, dread, insanity, mental attacks): Ossuary (Necromancer), Inquisitor of Dusk (Dark Cleric and Unraveller, the anti-healer whose dread turns monsters on each other or drives them insane), Coven of Mind (Psychic and Witch, mental attacks and curses), and a planned Dark Paladin.
- **Order of Shadows** (stealth, rogues, assassins, acrobats, shadow mystics): Nightblade (Rogue and Assassin), Gilded Troupe (Acrobat and Bard).

All older guild slugs and aliases keep working for existing characters, `join`, `guilds` and `reincarnate`. Every Guild Master, including the Cosmologist, stands in the Hall of Guild Masters southwest of the Adventurers' Guild Entrance.

## 15. The Cosmologist Guild and the Multi-Moon Celestial Clock
A **Cosmologist** is a guild built around the living sky, a calling rarely seen in games. Cosmologists and Druids grow stronger when the stars are out and when the moons stand in favourable phases or alignments, and some spells only answer under the right sky.

- **Live celestial clock** (`game/world/celestial.py`): deterministic and computed from the server clock whenever needed, with no polling script and no background cost. A full day cycle (dawn, day, dusk, starlit night) lasts two real hours, and stars shine clearly at night.
- **Three moons on separate orbits:** the fast **Silver Moon** (time, mana, wards, scrying), the middle **Crimson Moon** (offense, blood-tide, gravity), and the slow **Umbral Moon** (eclipses, void, silence). Each passes through eight phases, from New through Full and back, so conjunctions of two moons, the rare Triple Conjunction, and solar or lunar eclipses arise naturally.
- **Sky reading:** `sky` (aliases `moons`, `stars`, `cosmos`) describes the sky, each moon's phase, active alignments and eclipses, and the current celestial bonus for Cosmologists and Druids.
- **Celestial buffs:** starlight, bright and full moons, conjunctions and eclipses add spell power for Cosmologists, and for Druids at a gentler measure. The bonus is noted in casting output.
- **Three 10-level moon paths (30 levels to master all three):** Path of the Crimson Moon (offense, blood-tide, gravity), Path of the Silver Moon (time, mana, wards, scrying), and Path of the Dark Umbral Moon (eclipses, void, silence). Most guilds cap at 10 levels, some at 20, so the Cosmologist is deliberately the long road.
- **Phase-gated spells:** `starfall` can be cast only while the stars are out (dusk, starlit night, dawn) and strikes harder under full or aligned moons. `umbral eclipse` can be cast only under a New Umbral Moon or during any eclipse, and becomes far stronger during an eclipse. When the sky is wrong, the spell explains which sky it needs.
- **Creative freedom:** future agents may add moon-path ranks, lunar equipment, celestial quests, moon-driven monster behaviour, or tides and weather tied to the same clock.

## 16. Dungeon Crawler Carl Inspired Blood Bar (Order of Blood)
- Killing monsters fills a **Blood Bar** from 0% to 100%. Once full, triggering a skill empties it for a massive critical attack.
- **Risk and reward:** holding the bar full for too long carries a twist (for example the blood turns on its bearer, attracts predators, or decays), so the player must choose the moment to unleash it.
- Belongs to **Order of Blood**, and may later colour other Orders' finishers. Tune the fill rate, the critical multiplier and the risk freely.

## 17. Cheap 10 to 100 Bot Playtester Swarm and Systems Telemetry
- A zero-token or ultra-cheap heuristic bot swarm (later `tools/bot_swarm.py`) drops 10 to 100 naive bots into the world for an hour.
- It logs dead ends, confusing prompts, and spots where bots get stuck, so the game stays easy to start and deep at high levels.
- Use the telemetry to smooth the first hour for newcomers without flattening the depth that veterans enjoy.

## 18. Three-Tier Snarky System AI Achievements ("NEW ACHIEVEMENT!")
Inspired by Dungeon Crawler Carl, where the System is a sadistic little prick that teases and taunts you when you play badly. HOLM's System AI announces every feat with a bold NEW ACHIEVEMENT! banner, mocks bad plays and grudgingly rewards absurd feats. Players who prefer short alerts can type snark quiet (and snark on to bring the snark back). Built in Python (game/world/achievements.py), not Blood, because the taunts and triggers are text-heavy and change often.

- **Reboot Achievements (common and snarky):** keyed to the current reboot_id and gone at the next reboot. Examples: Certified Rat Chow (die twice in a row to the same low-level monster, +15% damage against beasts and vermin), First Blood of the Reboot (first kill of the reboot, announced to the realm), Fistfight With Destiny (kill unarmed, +10% unarmed damage), Cursed by the Dice (a stat roll below -15% overall, +2% critical chance), Tactical Cowardice (flee from a Level 1 monster, +5% dodge).
- **Incarnation Achievements (race or guild bound):** tied to the current race and guild, cleared on reincarnate. Examples: Freak of Nature (accept a race roll with one stat at least +35% above the race baseline), Oathbound (join a guild), Moon-Touched (cast a Cosmologist or Druid spell while the three-moon sky boosts it).
- **Legendary Achievements (permanent):** ultra-rare feats stamped on the character forever, surviving reboots and reincarnations. Examples: Vermin Nemesis (10 or more kills in one life without dying), Eclipse Walker (cast a spell or win a fight during an eclipse), True Ascendant (complete a True Prestige).
- **Two-slot equip rule (anti power creep):** Legendary titles and bragging rights stay unlocked forever, but only **2 Legendary Boons** can be equipped at a time (achievements equip / unequip). Veterans gain variety and prestige, never an uncatchable pile of permanent buffs.
- **Commands:** achievements (aliases ach, boons, titles) lists all three tiers, active boons and the two Legendary slots.
- **Creative freedom:** future agents may add reboot-seeded pools of achievements whose triggers and rewards change every reboot, so nobody can memorise them.

## 19. The 7-Day Reboot Meta S-Curve and Anti-Gatekeeper Design
The number one thing Sebastian wants to change from the 30-year-old static MUD: veterans who know everything, sit as gatekeepers of golden knowledge and have no reason to explore. Every reboot should be unique, a **Reboot Meta** that players must discover for themselves.

- **Hidden world mutators:** each reboot rolls 2 or 3 world laws deterministically from the reboot_id (Heavy Iron, Thin Veil, Restless Moons, Hungry Steel, Trailblazer's Grace, Thick Hides). Players see rumours on meta and learn the truth in the field.
- **The S-curve with a late plateau** (not a last-hour spike, so nobody waits for the buzzer):
  - **Rush (days 0 to 3.5):** monsters start softer (about 80%) and experience flows fast. Level, explore, scout the meta.
  - **Escalation (days 3.5 to 5.5):** monsters toughen (110% to 130%) and equipment drop quality climbs sharply.
  - **Harvest Plateau (days 5.5 to 7):** loot stays at its peak, so a boss party on day 5.5 or 6 pays as well as the final hours.
  - **Reckoning (final 12 hours):** flavour goes wild instead of bigger percentages: Anchor Bosses may leave their lairs, rare items may drop half-awakened, moons race into alignments.
- **Anti-gatekeeper tools:** shuffled quest seeds (which NPC holds the clue, which monster carries the key, which room hides the shrine), and an anti-camp Trailblazer bonus for fresh species and rooms nobody has cleared since reboot.
- The world currently reboots daily, so the same curve shape is mapped onto the daily reboot until weekly reboots arrive. meta rotate (builders) starts a fresh meta.

## 20. Three-Tier Living Monster Ecosystem
Most games spend nearly all their energy on the player. HOLM puts real effort into the opponents, inspired by Rain World and its Downpour expansion. Not every monster is smart, or the text log becomes noise.

- **Tier 0 (Instinct):** vermin, oozes, constructs. They obey day, night and three-moon buffs (undead surge under the Umbral Moon, crimson casters peak under the Crimson Moon), so when you hunt matters.
- **Tier 1 (Packs and Predators):** roam between nearby rooms, retreat when wounded, call packmates. Werewolves and nocturnal hunters shift with the live moon phases.
- **Tier 2 (Intelligent Factions and Anchor Bosses):** killing an intelligent scout spreads a local rumour. Depending on reputation, the faction flees in terror or ambushes on sight. **Anchor Bosses** such as a Zone Necromancer warp the area while alive, raising or stitching the slain into stronger abominations, until someone kills the Anchor and breaks the effect.
- **Nemesis Promotion (Shadow of Mordor):** a monster that kills a player is promoted with a title ("Ruk, Slayer of ..."), gains a level and mocks visitors until someone claims the bounty.
- **Live Food Chain (Rain World):** roaming predators and rival factions fight each other, so a clever newbie can loot the aftermath or lure a predator into an Anchor's lair.
- **Symmetric sky:** the moons and day cycle buff and weaken monsters just as they buff players, so a Crimson mage avoids places where crimson magic favours the enemy.


## 21. The 7-Personality Dungeon Master, Sovereign God AI, and Rhyming Reboot Chronicle
HOLM's System AI is not just a passive announcer. It is a **Sovereign God AI / Dungeon Master** with its own agenda, cycling deterministically through **7 distinct personalities** every reboot (game/world/dm_persona.py). Regular players are not told bluntly who holds the throne at login; they discover it from NEW ACHIEVEMENT! banners, subtle world hints on meta, and the rhyming omens in chronicle.

- **The 7 Dungeon Master Personalities:**
  1. **The Butcher:** dark, bloody, sadistic; loves crits, gore, unarmed brawls, Order of Blood, killstreaks (+5% critical damage).
  2. **The Starseed:** funny New Age / Oprah meme energy; loves cosmic alignment, feeding street dogs, herbal vibes, hates carnage (+10% healing, street dogs bond in 2 feeds instead of 3).
  3. **The Bureaucrat:** pedantic rule-lawyer; obsessed with gold, tidy inventories, and forms (+10% coin drops; rare Form 44-B Compliant achievement for fighting with a tidy pack).
  4. **The Jester:** chaotic prankster; loves absurd deaths, fleeing Level 1 mobs, bad stat rolls (+5% dodge and chaotic crit variance).
  5. **The Astronomer:** cryptic stargazer; loves night hunts, Cosmologists, eclipses (+8% celestial spell power).
  6. **The Warlord:** ruthless Spartan taskmaster; rewards punching up at stronger monsters (+10% XP vs higher-level foes).
  7. **The Gossip:** thrives on rumours, faction drama, Nemesis rivalries (+10% XP on first kill of each new species).
- **Rarity-Scaled Achievement Rewards:** achievements carry rarity/difficulty tiers (Common, Rare, Mythic) so brinkmanship feats (such as The One Percent Club for fleeing with under 1% HP, or Twenty-Fold Martyr for dying 20 times in one reboot) grant stronger boons than routine milestones.
- **Wizard vs. God AI Friction (World Genome):** core mechanics and safety rails belong to the Wizards (The Bedrock), while the World Genome mutates every reboot in response to what players and bots actually did. Even if Sebastian steps away for a year, the game keeps evolving with organic friction.
- **The Reboot Chronicle (chronicle command, game/world/chronicle.py):** all Reboot Chronicles are written in **classical rhyming verse** (rhyming couplets or ABAB quatrains in epic-ballad meter with the Dungeon Master's snarky bite). Part 1 records Last Reboot's Record (First Blood, Darwinistic adaptations, ecosystem fallout, notable deaths); Part 2 delivers Dungeon Crawler Carl style Omens of This Reboot hinting at the active Dungeon Master and hidden mutators without plain spreadsheet numbers.

## 22. No-Nerf Organic Auto-Balance and Avoiding Ultima Online's 1997 Ecology Collapse
Ultima Online built an ambitious rabbit-to-dragon ecosystem in 1997 and players wiped it out in 48 hours faster than the simulation could react. HOLM refuses Blizzard-style patch nerfs that punish clever players; instead, **the world shoots back organically**:

- **Let the exploit work once or twice:** pulling a flock of seagulls or a room of baited sewer rats and wiping them with an area spell should feel glorious and earn a NEW ACHIEVEMENT!
- **Darwinistic Mobs (game/world/combat.py & game/world/monsters.py):** every monster tracks the damage type that killed it (slash, blunt, pierce, unarmed, fire, cold, lightning, arcane, lunar, holy, blood, poison). When it respawns, its scarred hide gains **50% Darwinistic Resistance** to that damage type (stacking to 75% on repeat kills, resetting at reboot), telegraphed in look, consider, and combat hits. Players must swap weapons, mix spells, or change tactics.
- **Ecosystem Memory and Emergent Revenge:** wiping out a ubiquitous species spends the exploit by winning it and triggers real city-wide fallout.
- **Sadistic Director Counters:** if the System sees one spell or room generating most of a player's kills, it mocks them and slips a counter-mob into the next pull.

## 23. City Food Chain, Food-Scrap Baiting, Street-Dog Companions, and Soul Alignment
Built in game/world/ecosystem.py and game/commands/ecosystem.py around Valenholm's streets:

- **Ubiquitous City Food Chain (Rats -> Stray Cats -> Street Dogs):** live city populations tracked on ecosystem (aliases eco, dogs, soul).
  - **Food-Scrap Baiting:** dropping butcher scraps (drop scraps or bait) in a street room lures fresh sewer rats out of the gutters.
  - **Wipe out all city rats:** awards Pied Piper (and builds toward Legendary Master Pied Piper), and flips Valenholm's **Stray Cats to Feral** so they attack the rat culprit on sight.
  - **Wipe out all stray cats:** triggers a **Rat Surge** pouring out of the drains.
  - **Kill street dogs:** feral cats claim the streets and the killer's Soul craters toward Abyssal.
- **Street-Dog Companions (feed dog):** feeding butcher scraps to a street dog makes it trot at your heels from room to room so everyone in Valenholm can see who is helping the dogs. Reaching the bond threshold (3 feeds, or 2 under The Starseed) upgrades it into a loyal reboot companion with a utility quirk (sentinel, scavenger, or guardian that bites ambushing feral cats) and awards Hound-Friend.
- **Soul Alignment:** numeric -100 to +100 axis shown on score (Radiant, Devout, Balanced, Tainted, Abyssal). Killing unholy foes or feeding street dogs lifts Soul toward Radiant; slaying street dogs or innocents drags it toward Abyssal. Protectors peak when Radiant, Order of Blood peaks when Abyssal, and Matter/Shadows favour true Balance.

## 24. Official North Stars and March 2026 White Paper Gems
HOLM's five official creative North Stars:
1. **Islands of Myth:** classic MUD pacing, guild Orders, reincarnation, alignment dynamics, and deep text atmosphere.
2. **Dwarf Fortress:** emergent simulation, living ecosystems, weapon histories, named wounds, and rhyming chronicles.
3. **Diablo II:** itemization thrill, S-curve loot plateaus, unidentified-gear gold sinks, and build identity.
4. **Kingdom of Loathing:** razor-sharp wordplay, palindrome zones, absurd quests, and clever real-world references.
5. **Discworld:** satirical fantasy that quietly teaches real-world philosophy, economics, history, chemistry, and engineering, with NPCs echoing historical thinkers such as Wittgenstein.

Gems folded in from Sebastian's March 2026 Iom2 white paper ("MUD 2026 edition"):
- **Rested-spell bursts vs. spam-ramping skills:** spells left uncast for days or months build rested potency (logging back in after a long break unleashes a celestial-grade first shot), while physical skills reward steady practice.
- **DCC skill-cap-breaking potions:** ultra-rare consumables that crack a hard skill ceiling by +1 permanently.
- **Diablo II unidentified-gear gold sinks:** mysterious drops that require town sages or scrolls to identify, draining excess gold cleanly.
- **Dynamic area reversal:** high-level zones whose safe and lethal quarters flip across reboots so old maps cannot be followed blindly.

## 25. The Ascendancy Games, Sovereign Throne Room, and Thematic Regicide Backlash (Implemented)
- **The Ascendancy Games (War of the Seven):** Between reboots, the Seven Great Ones fight for the **Sovereign Throne** above Tidebell Square in Valenholm. Six fall, and the sole survivor rules the realm until the next reboot:
  1. **The Butcher** (Sovereign King of Gore and the Red Ledger)
  2. **The Starseed** (Sovereign Queen of Lavender, Quartz, and Stray Hounds)
  3. **The Bureaucrat** (Grand Vizier of Form, Seal, and Triplicate Order)
  4. **The Jester** (Sovereign Monarch of Palindromes and Crooked Rules)
  5. **The Astronomer** (Sovereign Queen of the Silver Orbits and Celestial Silence)
  6. **The Warlord** (Sovereign King of Might, Conquest, and Iron Discipline)
  7. **The Gossip** (Sovereign Queen of Whispers, Rumour, and Velvet Scandal)
- **Near-Unkillable Raid Boss:** The sitting Monarch physically holds court in **The Sovereign Throne Room** (climb `citadel` from Tidebell Square, then `north`) as a Level 100, 18,000 HP endgame raid boss with personality-specific combat mechanics (The Bureaucrat audits your stance and fines silver per swing; The Starseed reflects karmic damage and summons furious stray hounds; The Butcher stacks Blood Ledger damage; The Warlord rallies phantom Citadel Guards; The Jester twists strikes with palindromes; The Astronomer channels triple-moon beams; The Gossip exposes armor flaws).
- **Thematic Regicide Backlash:** Slaying the sitting Monarch (`challenge`) does not merely drop loot. It flips the realm into a bespoke backlash for the rest of the reboot (killing **The Bureaucrat** triggers **Absolute Chaos** with wild shop price swings and chaotic crits; killing **The Warlord** triggers the **Uprising of the Suppressed**; each of the Seven carries its own backlash), etches the slayer in rhyming verse in `chronicle`, and awards the permanent **Legendary Achievement: Regicide**.
- **Reboot-Long Ascendancy Games (Sebastian's upgrade, planned):** A Monarch is crowned at the start of each reboot, and the other six Great Ones do not sit idle. All week they actively scheme, whisper and spark world events, while the actions of players subtly tip the scales over who wins the next Crown. Each Monarch pursues a real **Ruling Agenda**: hiking taxes so innkeepers turn grumpy, sending city guards after tax-dodgers or raiding hidden stashes, or triggering **Mass Extinction Events** such as culling the street dogs or unleashing demons on the streets. A Regicide in the middle of a reboot hijacks and accelerates the Ascendancy, throwing the contest into chaos.

### 25.1 Exiled Monarch Islands (Planned)
- **Banishment:** The six Great Ones who do not hold the Sovereign Throne are banished to the outer islands of the HOLM archipelago. They keep no legal authority on the main island, Valenholm: no laws, no taxes, no guards of their own in the capital.
- **Scheming all week:** On their exile islands they scheme, smuggle, and recruit throughout the entire 7-day reboot. Each exile island becomes a small court with its own harbour, smugglers, mercenaries, and loyalists, which gives players a real reason to sail out into the archipelago instead of camping Valenholm.
- **Omens and rumour:** Omens and predictions about the coming Ascendancy circulate through taverns and harbours, and the rumour of the week shifts which NPCs favour which claimant.

### 25.2 Kingmaker Quests and Persistent Sovereign Brands (Planned)
- **Kingmaker Quests:** Players can sail to an exiled Monarch's island and run intrigue quests to raise that Monarch's odds of winning the next reboot's Crown: recruiting an army, bribing harbourmasters, stealing seals, or sabotaging tax convoys. Players can equally play **Loyalist** and sabotage those plots to help the sitting Monarch remain in power.
- **Persistent Sovereign Brand:** Assisting a Monarch grants a **Sovereign Brand**, a tattoo or oath-mark that survives into the next reboot and decides how the new reign treats you.
- **One Brand at a time:** Swearing to a rival burns and scars over the old Brand. Nobody can hedge across all six exiles and collect every reward.
- **Royal Favor (your backed Monarch wins the next Crown):** Major political, economic, and access advantages: tax immunity, entry to the Royal Vaults, private island ports, guard backup, and exclusive Patron quests. Rewards stay political and economic, never raw PvP combat stat inflation, so the leaderboard stays fair.
- **Treason Risk (your backed Monarch loses, or main-island guards catch a rebel Brand):** A **Traitor's Mark**, higher taxes, bounty hunters, or a full outlaw run that requires disguises in town.
- **The Double Agent:** A player can take an exile's secret manifest, sail back to Valenholm, and sell the exile out to the sitting Monarch's Spymaster for immediate gold and favor. The exile's odds for the next Crown crash, and if that exile ever wins a later reboot, it remembers the betrayal and starts a lasting blood feud.

### 25.3 Multi-Reboot Dynasties and the Tyrant's Spiral (Planned)
- **The Crown can stay:** There is not always a new Monarch. Players who help the sitting Monarch remain in power are rewarded too, and a Monarch may reign for a second, third, or fourth consecutive reboot, growing in power each time.
- **Reign 1 (Fresh Crown):** Standard Ruling Agenda and standard NPC loyalties.
- **Reign 2 (Entrenched):** The sitting Monarch grows stronger in the Throne Room, Loyalists unlock deeper Royal Vault perks, and opposing merchants protest by cutting stock or hiking prices.
- **Reign 3 and beyond (The Reign of Terror):** Opposing NPCs **board up their shops in Valenholm and physically relocate** to their favoured exiled Monarch's outer island. There they reopen as black-market or rebel vendors with smuggled gear and escalating **Regicide Bounties**.
- **A shifting centre of gravity:** A long Dynasty moves the life of the archipelago. The capital becomes a gilded fortress for Loyalists while the outer islands turn into thriving pirate and rebel hubs, until players topple the Tyrant or ride the dark age all the way down. When the Tyrant finally falls, the exiled merchants sail home and reopen in Valenholm.

## 26. NPC Factional Loyalties (Implemented)
- Town barkeepers, smiths, apothecaries, enchanters, and merchants (including **Innkeeper Orla** at The Drowned Dragon) each favour one of the Seven Monarchs.
- When their favoured Monarch holds the Throne, they greet players warmly, grant a **20% loyalty discount**, and unlock exclusive **Secret Menu** wares (`menu` / `list` / `buy`).
- When a rival rules, they grumble about the Ascendancy Games, add a **+15% markup**, and keep their finest stock locked away. During The Bureaucrat's **Absolute Chaos** backlash, prices swing wildly.

## 27. The Pantheon of Gods, Belief Is Power, and Paladin Multi-God Synergy (Implemented)
- **Third Character Pillar:** Completely separate from the Sovereign Dungeon Master AI. Players inspect the six deities with `pantheon`, swear allegiance with `worship <god>`, `pray`, and `tithe <silver>` at the Cathedral of Valenholm or Ninefold Hearth.
- **Belief Is Power (Discworld):** **Major Gods** (Solarius, Vaelora, Khorvath) have dozens of faithful and grant strong, stable miracles. **Small Gods** (Nyxara, Pippin, Vexis) cling to 1 to 3 worshippers, starving and desperate, granting volatile, oversized miracles that can scorch or drain the worshipper.
- **Combat Miracles and Apostasy Wrath:** High devotion can trigger a nick-of-time **Miracle Save** (cheating death at 1 HP) or a **Divine Smite** on wounded foes. Abandoning a god with `forsake` inflicts immediate **Apostasy Wrath** (Smited, Tainted, or Marked for Death) until you `atone`.
- **Paladin / Crusader Synergy and Secret Multi-God Worship:** **Paladin** (with **Crusader** as its Tier 2 branching path under the Order of the Protectors) gains +25% devotion and +15% miracle grace. High-level Paladins/Crusaders (Level 20+) and Level 50+ veterans can secretly worship up to two additional gods (`worship <god> secret`) to stack boons, risking **Jealous Discovery** (especially when stacking rival deities like Solarius and Vexis), where both gods strike back at once.
- **Divine Descent and God-Bane Deicide:** When a God physically manifests in Valenholm (`descent <god>`), their Avatar is completely invulnerable to normal steel and spells until an attacker uses a **God-Bane Relic** (a Shard of Unbelief, via `godbane`) to open a 45-second mortality window. Slaying the Avatar etches **Deicide** into `chronicle` and awards **Legendary Achievement: Godslayer**.

## 28. The Blood Bar (Implemented)
- Inspired by Dungeon Crawler Carl, every kill charges a character's **Blood Bar** (0% to 100%, shown in `score` and `ss`).
- Once charged to at least 50%, typing `bloodburn` (or `unleash`) in combat drains the bar to deliver a massive 2.5x to 4.0x critical strike accompanied by snarky commentary from whichever Sovereign sits on the Throne.

## 29. Planned Expansion: Urban/Wild Food Chain, Cockroach Lair, and Plague/Zombie Outbreaks
- **Expanded Urban and Wild Food Chain:** Extend the Valenholm rat, feral cat, and street dog food chain outward into rooftop birds (pigeons, seagulls), cellar vermin, and surrounding wild predators so culling any single tier ripples across both city streets and nearby wilds.
- **The Cockroach Lair (Diablo II Maggot-Lair Inspired):** Beneath Valenholm's damp basements lies a claustrophobic network of narrow, single-file masonry tunnels packed with writhing larvae, pulsing egg clutches, giant roaches, and bloated cellar rats. Cockroaches are effectively un-eradicable by ordinary blades alone; clearing an infestation properly requires learning and using a dedicated **flushing skill** (smoke, boiling lye, or alchemical flush) to drive clutches out of the cracks.
- **Plague and Zombie Outbreak Events:** When urban vermin populations spike unchecked, dynamic **Plague and Zombie Outbreak** world events can erupt, spreading contagion across districts through rats, pigeons, and seagulls acting as live disease vectors until players contain the carriers, purge the nests, or rally Cathedral healers.

## 30. HOLM's Island-Based Archipelago World
HOLM takes its shape from the Islands of Myth principle Sebastian loves: a world of separate islands, each with its own areas and its own feel.

- **Distinct islands (holms):** HOLM is an archipelago of islands separated by cold, navigable water, shoals, and shifting sandbars. Each island is its own biome, culture, and ecosystem, so a cobbled merchant port on Aethelgard feels nothing like a basalt skerry or a mirrored atoll. Food chains are semi-isolated, so wiping out foxes on one island does not wipe them out on another.
- **New islands per reboot:** Because the world is an archipelago, each major feature drop can arrive as a new island rising from the mist, a new ferry route opening at the harbor, or a drowned ruin surfacing at low tide. No awkward retcons of existing land.
- **Seagulls carry plagues across islands:** Flocks of seagulls scavenge Valenholm's harbor and fly between holms. During a Plague or Zombie Outbreak, infected seagulls carry contagion across open water, turning a local basement outbreak into an archipelago-wide crisis unless players cull the flocks or brew a cure. Low-tide land bridges and merchant ferries (with stowaway rats) are secondary routes.
- **Three Moons drive Live Tides:** The deterministic three-moon clock (`game/world/celestial.py`) sets the sea level from the Silver, Crimson, and Umbral Moon positions, computed from the server clock with no polling. Low tide and Abyssal Low Tide expose sunken temples, reefs, tidal causeways, and basement sea-tunnels. High tide floods them again, and anyone caught inside must swim, breathe water, or take drowning damage. Coastal rooms state the waterline in meters and warn when the tide turns.
- **Planned islands:** Aethelgard (live), the Undercroft and Cockroach Keys, the Sunken Causeway and Coral Reefs, Brineholm and Krill Shoals (war fronts), Palindrome Atoll, the Pestilent Skerry, the Umbral Skerry, and the Obsidian Caldera.

## 31. The 3-Tier Intelligence Architecture
HOLM does not hook every goblin or tavern keeper to an LLM. Intelligence is split into three tiers so the realm feels alive at almost no token cost.

- **Tier 1: Zero-LLM Utility-AI NPCs and Monsters (pure Python).** Creatures and townsfolk act on motivations such as hunger, territory, faction loyalty, fear, and politics. This powers **Warring Territory Fronts** (like the Seals vs. Crabs in Dungeon Crawler Carl): factions push borders back and forth, players pick a side to finish a quest, and beating one side brings consequences such as a plague outbreak or a shift in resources. Innkeepers and tavern hosts stay simple, friendly NPCs.
- **Tier 2: Zero-LLM Autonomous Player-Bots (pure Python).** The six archetypes (Explorer, Rule-Follower, Grinder, Killer, Chaos Gremlin, Socializer), first built as `tools/bot_swarm.py`, grow into persistent residents so the realm is never empty when Sebastian logs in. They form **Parties** (Islands of Myth style) or hunt solo, worship gods, and banter on a live chat channel.
- **Tier 3: Cheap or Local LLM Upper Brain for the Sovereign Dungeon Master and the Pantheon Gods only.** The Monarch on the Throne and the Gods hold conflicting agendas, like the friction in Dwarf Fortress, and make unexpected calls with severe consequences.
- **Guardrail for Tier 3:** The LLM never writes raw game code and never polls every tick. It picks from a fixed menu of structured **Divine Decrees** (shift a mutator, spark a plague, curse a faction, descend to a zone, crown a champion, compose a verse), fired only on dramatic triggers (reboot start, Regicide, Divine Descent, major ecology shifts) or macro intervals, and validated against the Wizards' Bedrock rules.

## 32. Sensory Combat: Acoustics and Visibility (Planned)
Sebastian's favourite pick from the outside feedback round: the senses decide what a fight lets you know.

- **Sound masks movement:** When the surf roar rises above a tide of +1.4 m, when heavy rain drums on roofs and sand, or when nearby monsters are screaming, footsteps are swallowed. You cannot hear someone slip into the room, and you have to see them to know they are there. Verbal spell cues are muffled too, so a caster's chant no longer warns the room.
- **Silent threats win:** Under masking noise, silent melee, backstabs and visual-only hand signals become far deadlier, and listening skills lose their edge.
- **Sight fails differently:** Fog, smoke and darkness strip visual tells. Each needs its own answer: a carried light or `arcane light`, infravision, a wind-clearing spell that blows fog and smoke away, or echo-sense skills that read a room by sound.
- **Design rule:** Every room carries a noise level and a visibility level, and perception checks (ambush, stealth, trap spotting) read those levels instead of assuming perfect senses.

## 33. Room Geometry and Spatial Physics (Planned)
The size of the space shapes how a fight plays out, a classic Dungeons and Dragons lesson.

- **Metric room tags:** Every room gets `width_m`, `ceiling_m`, and `enclosure` (`open`, `tight`, or `confined`).
- **Narrow tunnels and tight corridors:** Sideways swings such as Whirlwind, and huge two-handed blades, scrape the walls and fail or suffer heavy penalties. Bows, spears, daggers and thrusting weapons shine straight down the choke.
- **Confined rooms:** Casting Fireball in a tight cellar or tunnel makes the blast rebound off the stone and roast the caster and the whole party, with a snarky `NEW ACHIEVEMENT!` for friendly-fire cremation.
- **Open beaches and squares:** Wide sweeps, leaps and big area spells work at full power, while surf roar and wind bring the sensory rules from section 32 into play.

## 34. Freestanding Cross-Order Guilds and the Trap Assassin (Planned)
Like the Traveler in Islands of Myth, some guilds stand outside the Six Alpha Orders and welcome anyone.

- **Cartographer (any Order):** Surveys and maps shifting areas before walking in, reads terrain to predict traps and hazards at bottlenecks, doorways and narrow stairs, and sends out scouts (a pigeon, a dog, a hired runner). A scout that never returns is itself a warning.
- **Traveler (any Order):** Pitches a campfire whose soothing glow makes everyone nearby heal faster, and forages, hunts and cooks food.
- **Navigator (any caster, any Order):** Teleportation, summoning party members, and opening guild portals between the holms of the archipelago.
- **Trap Assassin (its own guild under Order of Shadows, Diablo II style):** Rigs tripwires, caltrops, spring blades, needles on chests and pit-falls, with a cap on traps per room so nobody stacks a doorway into a one-shot. Traps can be tripped remotely by tossing a stone, firing a bolt or pulling a linked wire, which turns a rigged tile into a weapon against lured packs. Remote tripping needs line of sight, a projectile, a linked wire, or a fresh Cartographer scout ping.

## 35. HOLM Coastlines and the Rotating Event and Quest Pool (Prototype Live)
The shoreline should always be noisy, messy and full of things to poke, loot or kill: driftwood and flotsam, message bottles, crabs, burrowing sand worms, barnacle golems disguised as boulders, and fifty seagulls circling a beach as a natural signal that something washed ashore.

- **A huge pool, never all at once:** Many quests are tied to events, many are always available, and events appear depending on conditions. Some events are public, some are hidden, and some only appear sometimes. Every tidal event is tied to storms and tides.
- **Prototype:** `game/world/world_events.py` and the `events` command. At most 3 events run together. Builders use `events trigger <key> [force]` and `events clear`.
- **The curated 10-event pool:**
  1. The Powder-Keg Galleon (storm and tide, public): coins and unidentified rings rain on the sand while seagulls dive-bomb.
  2. The Ghost Ship Boarding (storm and tide, public): the chest cabin is randomized and the sinking time varies by a minute or two.
  3. The Beached Leviathan (storm and tide, public): signalled by 50 circling seagulls, contested by crabs, dogs and sharks.
  4. The Kraken's Reach (storm and tide, public): 8 tentacles across 8 beach rooms.
  5. The Blood Moon Frenzy (Blood Moon, public): tied to the live three-moon clock, 2x XP and 2x Blood Bar charge.
  6. The Living Bounty (roaming, public): a crowned Nemesis flees and hides, tracked by Cartographers.
  7. The Taxman's Broken Axle (town civic, public): grabbing spilled bags flags you Tax Evader for 10 minutes.
  8. The Great Tavern Brawl (town civic, public): non-lethal, mugs and chairs, the winner drinks free at Orla's.
  9. The Escaped Menagerie (town civic, public): calming animals alive pays huge, especially under The Starseed.
  10. The Midnight Alley Auction (night alley, hidden until discovered): five mystery crates, antique gear or an angry badger.
- **Cut from the pool:** The Naked Sprint, The Frog Rain, The Cursed Hot Potato (a grief magnet) and The Doppelganger Invasion (echo-clones stay reserved for the Archive of Misprints).

## 36. Anti-Exploit Locks (Prototype Live)
- **Legendary Boon swap lock:** `achievements equip` and `achievements unequip` only work out of combat and inside a safe town or shrine room (Adventurer Guild Entrance, The Drowned Dragon, Cathedral of Valenholm, Ninefold Hearth). No mid-fight macro hot-swapping.
- **Soul Ping-Pong cooldown:** Two swings to the opposite side of the Soul within 10 minutes start a 15 minute cooldown that refuses further opposite swings, and leave a reputation scar that merchants remark on for an hour.
- **Starter-Ward Sanctuary Rationing:** During Regicide Backlash (The Bureaucrat's Absolute Chaos), bread, spring water and basic ale sold by Innkeeper Orla stay at fair base prices for Level 1 to 5 newcomers. Spiced mead, pies, secret menus, high-tier gear and outer vendors still swing wildly.

## 37. Red-Team Wins Worth Keeping (Planned)
- **Audit Shades (Bureaucrat endgame):** A late-reboot tax collapse spawns Audit Shades that latch onto hoarded silver piles and slow movement until someone spends or burns the surplus.
- **The Archive of Misprints:** A future sub-island holding unique realm spells that expired from hoarding, guarded by echo-clones of the last owner's build.
- **Chronicle as live ammo:** Merchants misread cryptic couplets in the rhyming chronicle as prophecy and shift their prices on the bad reading, never on omniscient truth.
- **Single-file tactical strip:** In narrow tunnels, a one-line strip above combat ticks (`[Vanguard: Bram 62% | Mid: Lyra | Rear: Rook <FLANKED>]`) keeps who is blocking, poisoned or flanked readable.
- **True Prestige Order Friction and Dormant Library:** Cross-order legacies cost extra SP or stamina, or clash outside their native moon, and only a few legacy slots are active per incarnation. The rest wait in a dormant library swapped at shrines.
- **Skipped:** Cartographic Drift (a map that lies about room contents feels like a bug to honest players) and heavy bot-bound tag bureaucracy (keep player-bot quarantine simple).
