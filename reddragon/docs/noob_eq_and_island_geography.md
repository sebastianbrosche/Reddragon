# HOLM 10k to 100k Equipment Mobs, Weapon Procs & Multi-Island Distance Geography

This document covers the starter/early-mid equipment mob wave (10,000 XP to 100,000 XP), typed weapon proc effects, Dharan Islands of Myth drop integration, Gnosis equipment-boss exclusion, and the 7-island archipelago distance map.

## 1. Weapon Proc / Spam Effects (`world/weapon_procs.py`)

Starter and early-mid weapons roll fun, readable combat spam effects via `roll_weapon_proc(attacker, target, weapon)`:

| Proc Type | Damage Type | Base Chance | Damage Range | Secondary Effect |
| --- | --- | --- | --- | --- |
| `spark_arc` | electric | 22% | 6 to 15 | Extra lightning zap |
| `frostbite_lash` | frost | 20% | 5 to 14 | 2 rounds chill slow |
| `ember_flare` | fire | 22% | 7 to 17 | Forge-spark fire burst |
| `vampiric_sip` | dark | 18% | 5 to 13 | Heals wielder for 50% of proc damage |
| `sunder_crack` | physical | 19% | 5 to 12 | Shreds target AC by 4 for 3 rounds |
| `thunder_thump` | blunt | 20% | 8 to 18 | Heavy kinetic follow-up hit |
| `venom_drip` | poison | 21% | 4 to 10 | 4 poison DoT for 3 rounds |

All 28 flavor lines (4 per proc type) use plain uncolored text per Sebastian's color rule and contain zero em dashes or en dashes.

## 2. 64 New Noob & Early-Mid Equipment Mobs (10,000 XP to 100,000 XP)

Defined in `world/noob_eq_mobs_and_islands.py` across 4 progression bands (Levels 8 to 22):

- **Band A (10,000 to 20,000 XP, L8 to L11, 16 mobs)**: Main Island (Aethelgard). Drops Tier 1 Dharan IoM gear, entry +2 STR and stat rings, and starter proc weapons.
- **Band B (22,000 to 40,000 XP, L12 to L15, 16 mobs)**: Main Island (Aethelgard). Drops Tier 1 Dharan IoM gear, +3 STR rings, and early-mid proc swords, axes, daggers, and spears.
- **Band C (45,000 to 70,000 XP, L15 to L18, 16 mobs)**: Main Island (Aethelgard). Drops Tier 1 and Tier 2 Dharan IoM gear, +4 STR rings, SP-regen cuffs/cloaks/rings, and stronger proc weapons.
- **Band D (75,000 to 100,000 XP, L19 to L22, 16 mobs)**: 6 on Aethelgard plus 10 dockside stepping-stone mobs on Ironcoast Isle (1 to 2 steps from the ferry pier). Drops Tier 2 Dharan IoM gear, +5 STR rings, and top starter proc blades.

### Signature Drops Alongside Dharan IoM Gear

- **Primary Drops**: Every single 10k to 100k mob drops 4 verified classic items from `world/dharan_equipment.py` (Tier 1 and Tier 2 normalized IoM catalog).
- **8 STR Rings**: Ironband of Might (+2 STR), Brawler's Signet (+2 STR), Quarryman's Brass Band (+2 STR), Ogre-Knuckle Ring (+3 STR), Boarhide War Ring (+3 STR), Anvil-Stamped Loop (+4 STR), Bull-Horn Signet (+4 STR), Dockhand's Iron Band (+5 STR).
- **8 Stat / SP-Regen Starter Rings**: Quickstep Silver Band, Cutpurse Wire Ring, Candlewick Ring, Inkstained Scholar's Band, Moss-Agate Ring, Pilgrim's Prayer Loop, Hearthstone Band, Tidepool Mana Ring.
- **20 Proc / Spam Weapons**: 8 swords, 5 axes/maces/hammers, 3 daggers, and 4 staves/spears covering all 7 proc types.
- **10 Early SP-Regen & Armor Pieces**: Novice Silk Cuffs, Salt-Washed Mana Cloak, Tanned Harbor Jerkin, Iron-Riveted Buckler, Pilgrim's Wool Hood, Lantern-Bearer's Amulet, Copper-Thread Gloves, Roadwarden's Boots, Ash-Woven Sash, Dockyard Chain Coif.

## 3. Gnosis Exclusion & Multi-Island Distance Geography

### Zero Equipment Bosses in Gnosis

`audit_zero_eq_bosses_in_gnosis()` verifies that **0** of the 64 new 10k to 100k eq mobs, **0** of the 48 classic equipment bosses, and **0** of the 5 hidden boss lairs are placed on Gnosis (distance 0). Legacy `lair_hint` strings in `world/equipment_mobs.py` that still mention Gnosis sub-zone names (such as Mill Creek, Ember Kiln, or Bone Quarry) are explicitly overridden by `BOSS_ISLAND_PLACEMENT` onto Aethelgard or outer islands and surfaced as advisory warnings for future prose cleanup.

### Archipelago Distance Table (Further Away = Harder Bosses)

| Distance | Island | Role | Island Level Band | Classic Eq Bosses (48) | 10k-100k Eq Mobs (64) | Boss Lairs (5) | Avg Classic Boss Level | Avg Classic Boss XP |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Gnosis | Starter Island | L1 to L10 | 0 | 0 | 0 | none | 0 |
| 1 | Aethelgard | Main Island | L8 to L50 | 26 (54.2%) | 54 (84.4%) | 2 | L29.7 | 750,000 |
| 2 | Ironcoast Isle | Outer Island | L20 to L60 | 6 | 10 (dockside) | 0 | L56.5 | 4,750,000 |
| 3 | Ashenreach Archipelago | Outer Island | L60 to L80 | 6 | 0 | 1 | L71.0 | 8,883,333 |
| 4 | Stormveil Atoll | Outer Island | L75 to L150 | 4 | 0 | 1 | L83.0 | 13,600,000 |
| 5 | Obsidian Expanse | Outer Island | L150 to L350 | 4 | 0 | 0 | L94.5 | 18,125,000 |
| 6 | Shattered Wyrmspire | Outer Island | L350 to L520 | 2 | 0 | 1 | L99.0 | 19,750,000 |

### Outer Island Dock Proximity Rule

On every outer island (distances 2 through 6), all standard equipment bosses and stepping-stone eq mobs are placed **1 to 2 steps from the ferry dock** so sailing crews can hit real gear fights quickly off the pier, while apex raid lairs (such as the Molten Forge, Astral Spire, and Tiamat's Five-Fold Sanctum) sit deeper inland at 3+ steps.
