# HOLM world and areas audit (31 Dec 2026)

Scope: every room in the live database (4,389 rooms, 12,594 exits), crawled with a read-only database script, plus a builder login walk of the Gnosis portals and Newbie Ocean. All fixes went through the Evennia ORM. No reload was forced by this audit.

## Fixed directly

| Type | Count | What was wrong | Fix |
| --- | --- | --- | --- |
| Gnosis portal code truncated | 1 file | Live world/gnosis.py had lost its last 350 lines (teleport_to_area, return_to_gnosis, try_gnosis_talk, ensure_gnosis_and_newbie_areas). The server log showed ImportError on login, so new players could not use the Gnosis portals. | Restored the missing tail from the repo copy and kept the live-only idle-emote optimisation. Verified: builder ran "go ocean" at the shrine and arrived in Newbie Ocean. |
| Unreachable rooms | 5 | Tidal Rock Pools and Sandy Shallows (Newbie Ocean) had no entrance. Valenholm Merchant Road, Ravenmoor Crossroads and Gossamer Swamp Causeway (Aethelgard dock stubs, with 10k to 100k XP equipment mobs) had no entrance. | Added north and east from Weathered Timber Pier to the pools and shallows. Added "merchant road" and "causeway" exits from Valenholm Harbor Quays. |
| One-way exits | 6 | Pools and shallows exits above, Merchant Road and Causeway above, plus Ravenmoor Wharf and Ice-Locked Anchorage had no way back to Valenholm. | Added "ferry valenholm" returns at Ravenmoor Wharf and Ice-Locked Anchorage. |
| Duplicate exit key | 1 | Valenholm Harbor Quays had two "north" exits (Salt-Crusted Breakwater, and the Frostmere link). Only the first could ever be taken. | Renamed the Frostmere exit to "frostmere". |
| Broken exits | 4 | Exits 685, 686, 687 and 7621 had no location (orphaned). | Deleted. |
| Placeholder descriptions | 37 | The island dock rooms (Gnosis pier, Aethelgard stubs, Ironcoast, Ashenreach, Stormveil, Obsidian, Wyrmspire) showed design notes such as "Holds the majority of HOLM's equipment bosses (26 of 48...)". | Rewrote each in the deadpan voice, describing the place and its exits. |
| Duplicate descriptions | 1,789 rooms | Long Fields Farmland drew repeated rooms from pools of 4 to 8 texts. | farmland_data.py now adds a deterministic room-specific sentence (exits, a zone detail, nearest landmark). Database updated to match. Duplicate description groups in the world: 0. |
| Empty descriptions | 5 | Debug Room and four Open Field Arena test rooms had no description. | Gave each a short plain description. |
| Repeated trope | 13 | "The tunnel is barely 0.9 m wide..." repeated across the cockroach lair and Ravenmoor, plus tight-space and squeeze lines in the outskirts, Verdant Holm and the undercroft. | Replaced each with a varied line. Source packs updated so a rebuild does not bring the trope back. |

Checks after the fix: 0 duplicate description groups, 0 empty descriptions, 0 em or en dashes, 0 uses of "0.9 m", 0 imperial units. Rooms unreachable from the Adventurer Guild Entrance, counting Gnosis portals and ferries: only Hell (reached by dying, left through the Tunnel of Flame), three secret rooms entered by discovery, Limbo, unused guild halls and test rooms.

## Difficulty and equipment geography

- No equipment mobs or equipment bosses stand in any Gnosis newbie area. Pass.
- 64 noob equipment mobs (10k to 100k XP) exist: 27 in Illium outskirts, 23 in Ravenmoor, 4 on the Aethelgard stubs, 10 on Ironcoast. Pass, but the Aethelgard stubs were unreachable until this fix.
- Equipment mobs by area, median XP: gossamer swamp 19k, ashfall citadel 62k, frostspire crags 148k, drowned reliquary 153k, shattered astral wastes 325k, blackspire abyss 635k, storm titan crown 1.0M, obsidian rift 2.8M, void citadel 6.2M, fallen stars 11.8M, primordial maw 19.1M. The further islands are harder. Pass.
- Hell holds 12 equipment mobs around 1.0M to 1.9M XP. Hell is not an island, so this is noted only.

## Worst areas and proposals (not built)

1. Long Fields Farmland pastures (about 1,570 rooms). 64 percent of rooms have all four cardinal exits and 91 percent use only cardinal exits, so it plays as a square grid. Proposal: carve hedgerow walls and ditches to break the grid into paddocks of irregular shape, add loops around Millstone Creek, put a landmark every 6 to 8 rooms (lone oak, ruined byre, horse grave, shepherd hut), and make dead ends hold a reward (chest, herb patch, hidden foal). Keep the room count but drop connectivity so routes matter.
2. Farmland room titles repeat heavily (South Dike Paddock 463 times, Oat-Trough Bottoms 365). Descriptions are now unique, but titles still blur together on the map. Proposal: generate titles from nearby landmarks ("Paddock below the Windmill", "Creek Bend by the Ford").
3. Island dock stubs (37 rooms) are linear spokes of 5 to 8 rooms with placeholder layout. Proposal: extend each outer island into a real area with loops and a set piece, keeping bosses 1 to 2 steps from the dock.
4. Long Fields Trailhead (Aethelgard stub) ends in a dead end and does not reach the Long Fields farmland, which is entered from Bandit Camp. Proposal: link the trailhead west into the farmland gate so the name matches the route.
5. Storm Titan Crown (The Rime-Covered Arch to Mouth of the Thunder-Shard Cave) and Astral Spire lair (Archive of Stolen Voices up to First Prism Landing) have one-way exits. They look like deliberate drops or slides. Proposal: confirm intent, otherwise add the return.
6. Cloud Road and Illium Weaponsmith briefly showed duplicate north and south exits during the audit. They were gone on the next check, likely another agent's edit. Worth a recheck.
7. Ambient: Illium ambient messages are already filtered to meaningful cues (mob warnings, ley pulse, moon phase, city life). Gnosis idle emotes fire once per room arrival. No meaningless ambient spam found.
