# Dharan (DaranMadrox) Islands of Myth Equipment Audit

Date: 30 December 2026
Module: `world/dharan_equipment.py`
Tests: `world/test_dharan_equipment.py`

## 1. Executive Summary

All **2,152** equipment pieces from the DaranMadrox Islands of Myth mirror are verified and integrated into HOLM with full normalized wear slots and structured stat dictionaries.

- **DaranMadrox eqstats mirror** (`reference/daranmadrox/raw/eqstats/index.html`, 34 sections): 2,136 raw rows folded to **2,128** distinct equipment entries (8 wrapped continuation rows merged).
- **DaranMadrox personal gear sets** (`reference/daranmadrox/raw/dm/eqs_daran.txt`, 88 unique items across Healer, Abjurer, Witch, Druid, and Harmer sets): **24** additional named pieces not in eqstats, bringing the Daran catalog to **2,152** items (100% coverage of both sources; the only 6 non-exact string diffs against `eqstats_items.json` are 1 Valenholm rename of Star of Valenholm, 1 merged continuation line, and 4 renamed potions).
- **Total audited HOLM equipment pool** (`world/equipment_mobs.py`): **2,538** items across `daran_equipment` (2,152), `loot_economy` (296), `live_db_gameitem` (31), `jeweler` (27), `farmland_loot` (22), and `rings_of_knowledge` (10).

## 2. What Changed in This Integration

Previously, `world/content/daran_equipment.py` collapsed all 34 DaranMadrox sections down into 14 flat slots, merging paired left/right pieces (such as `lfoot`/`rfoot` into `boots` and `lleg`/`rleg` into `legs`), merging `eyes` into `helm` and `neck` into `amulet`, stripping slot coverage from 81 of 100 `multislot` items, and storing raw IoM stat names (`spr`, `hpr`, `epr`, `armor`).

`world/dharan_equipment.py` preserves 100% backward compatibility with `world/content/daran_equipment.py` while providing:
- **27 normalized slots** preserving every paired left/right slot, distinct `eyes` and `neck` slots, weapons, shields, and `multislot` items with explicit `covers_slots` tuples for all 100 multislot pieces.
- **Guaranteed normalized stat dicts** on every item: `sp_regen`, `hp_regen`, `ep_regen`, `int`, `wis`, `str`, `dex`, `con`, `cha`, `ac`, `spellpower`, `tier` (1 to 6), plus preserved `resistances`, `min_dmg`/`max_dmg`, and `special_effects`.
- **Clean lookup API**: `get_all_dharan_items()`, `get_dharan_item(key)`, `get_items_by_slot(slot, include_compatible=False)`, `get_top_slot_items(stat_focus="int"|"wis"|"sp_regen")`, `get_paired_slot_coverage()`, and `get_dharan_catalog_summary()`.
- **Registry wiring**: `typeclasses/items.py` now includes `left foot` and `right foot` in `SLOT_ORDER` and `SLOT_CHOICES["foot"]`, and `world/equipment_mobs.py` enriches all 2,152 Daran entries with `normalized_slot`, `covers_slots`, and `normalized_stats`.

## 3. Paired and Split Slot Coverage

| Slot Group | Left Slot | Right Slot | Combined / Either Slot | Total Items |
| --- | ---: | ---: | ---: | ---: |
| Arms (`left_arm` / `right_arm` / `arms`) | 24 | 23 | 51 | 98 |
| Hands (`left_hand` / `right_hand` / `hands`) | 34 | 30 | 77 | 141 |
| Fingers (`left_finger` / `right_finger` / `finger`) | 18 | 13 | 143 | 174 |
| Legs (`left_leg` / `right_leg` / `legs`) | 19 | 17 | 88 | 124 |
| Feet (`left_foot` / `right_foot` / `feet`) | 15 | 17 | 107 | 139 |

Distinct single slots restored from flat collapse:
- `head`: 125 items, `eyes`: 77 items
- `neck`: 89 items, `amulet`: 89 items
- `cloak`: 118 items, `torso`: 137 items, `belt`: 78 items
- `weapon`: 490 items (`slashing` 166, `blunt` 143, `piercing` 139, `whipping` 42), `shield`: 45 items
- `multislot`: 100 items (all 100 mapped with explicit `covers_slots`), `trinket`: 84 items, `potion`: 44 items

Stat distribution across the 2,152 Dharan items:
- Items with `sp_regen > 0`: **574**
- Items with `int > 0`: **380**
- Items with `wis > 0`: **447**
- Tier breakdown: T1: 897, T2: 456, T3: 325, T4: 236, T5: 136, T6: 102

## 4. Top-Slot BiS Loadout Benchmarks (Reverse-Engineered IoM Caster Ceiling)

All loadouts below are legal, non-overlapping 19-slot configurations computed directly by `get_top_slot_items()`, comparing split left+right pieces against combined pairs.

### 4.1 Top INT Caster BiS Set
**Totals: +433 INT, +437 SP Regen, +40 WIS, +440 Spellpower, +521 AC**
Paired decisions: split `arms`, split `hands`, combined `legs`, combined `feet`, dual `fingers`.

| Slot | Item | INT | WIS | SP Regen | Spellpower | AC | Source Mob / Origin |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| head | Red satin headband | 25 | 0 | 35 | 32 | 52 | Lost Relics of Valenholm |
| eyes | Legendary focus crystal | 35 | 0 | 35 | 49 | 67 | Schizomycetes |
| neck | Silver gorget | 24 | 9 | 24 | 18 | 0 | Faraday |
| cloak | Pair of white wings | 40 | 0 | 30 | 28 | 48 | quest reward (chilp) |
| amulet | Golden idol | 30 | 0 | 30 | 22 | 0 | Immalinga |
| torso | Red strappy dress | 30 | 15 | 30 | 22 | 92 | Lost Relics of Valenholm |
| belt | Belt of the wind | 28 | 0 | 20 | 26 | 26 | Zapakelethe |
| left_arm | Black mithril vambrace | 22 | 0 | 12 | 21 | 25 | Zapakelethe |
| right_arm | Silken sleeve | 22 | 0 | 12 | 21 | 25 | Kimbriki |
| left_hand | Glove of energy | 20 | 0 | 12 | 22 | 8 | Lost Relics of Valenholm |
| right_hand | Quickener | 12 | 3 | 15 | 19 | 16 | Zapakelethe |
| left_finger | Ring of celerity | 15 | 0 | 35 | 16 | 0 | random unique |
| right_finger | Freyers ring | 15 | 0 | 35 | 16 | 0 | Schizomycetes |
| legs | Magical leggings of tiamat | 20 | 10 | 32 | 30 | 78 | Tiamat |
| feet | Energy boots | 45 | 0 | 45 | 46 | 44 | Asmodeus |
| weapon | Black dragon bone staff | 35 | 0 | 25 | 30 | 0 | Jesrael |
| shield | Serpent shield | 15 | 3 | 10 | 22 | 40 | Zatea |

### 4.2 Top WIS Caster BiS Set
**Totals: +427 WIS, +368 SP Regen, +52 INT, +384 Spellpower, +368 AC**
Paired decisions: split `arms`, split `hands`, combined `legs`, split `feet`, dual `fingers`.

| Slot | Item | WIS | INT | SP Regen | Spellpower | AC | Source Mob / Origin |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| head | Misletoe crown | 35 | 0 | 35 | 26 | 13 | event reward (statue) |
| eyes | Laurel wreath | 30 | 12 | 20 | 20 | 38 | King Daedalus |
| neck | Abjurean necklace | 30 | 0 | 20 | 32 | 0 | Imallinga |
| cloak | Cloak of reflections | 30 | 0 | 20 | 35 | 8 | Verdant Wilds |
| amulet | Amulet of fear | 30 | 0 | 22 | 20 | 0 | Smoke Demon |
| torso | Black scalemail | 20 | 20 | 35 | 19 | 86 | Schizomycetes |
| belt | Frayed belt w/ a huge buckle | 30 | 0 | 30 | 22 | 10 | Golem |
| left_arm | Chromatic chameleon chlamys | 15 | 0 | 15 | 16 | 18 | random pool |
| right_arm | Glowing bracer of lai'itani | 21 | 0 | 12 | 14 | 39 | Mindflayer God |
| left_hand | Xandar's blessed glove | 22 | 0 | 15 | 15 | 7 | Evolver |
| right_hand | Glove of scales | 22 | 0 | 9 | 27 | 24 | Lacerti |
| left_finger | White cloth ring | 20 | 0 | 20 | 17 | 0 | Xillion |
| right_finger | Ring of white onyx | 20 | 0 | 20 | 15 | 0 | random pool |
| legs | Simple wool skirt | 28 | 0 | 18 | 24 | 44 | Quin-ja |
| left_foot | Witch's stocking | 18 | 0 | 14 | 12 | 25 | Quin-ja |
| right_foot | Pink ballet slipper | 20 | 0 | 12 | 13 | 25 | Lost Relics of Valenholm |
| weapon | Stone staff | 20 | 20 | 35 | 36 | 0 | event reward (statue) |
| shield | Holy shield | 16 | 0 | 16 | 21 | 31 | Xillion |

### 4.3 Top Pure SP-Regen BiS Set
**Totals: +497 SP Regen, +249 INT, +192 WIS, +416 Spellpower, +474 AC**
Key upgrades over INT BiS for maximum sustain:
- `head`: Red gold crown (+40 SP Regen, +20 WIS, Lord Sear)
- `neck`: Metal stethoscope (+30 SP Regen, +16 INT, +16 WIS, Doctor Kadavre)
- `cloak`: Pearly wings (+35 SP Regen, +25 INT, quest reward)
- `torso`: Black scalemail (+35 SP Regen, +20 INT, +20 WIS, Schizomycetes)
- `belt`: Frayed belt w/ a huge buckle (+30 SP Regen, +30 WIS, Golem)
- `right_arm`: Bleached out bracelet (+19 SP Regen, +8 INT, +8 WIS, Hag)
- `weapon`: Stone staff (+35 SP Regen, +20 INT, +20 WIS)
- `shield`: Holy shield (+16 SP Regen, +16 WIS, Xillion)

### 4.4 Multislot Suit Benchmarks (For Comparison)
Multislot suits trade multiple slots for convenience and stay below full 19-slot BiS totals:
- **Dark plate suit** (Asmodeus): +100 INT, +125 SP Regen, +35 CON across 8 slots (`head, neck, cloak, torso, arms, belt, legs, feet`).
- **Demon skin suit** (Azrael): +32 INT, +12 WIS, +64 SP Regen across 5 slots (`cloak, torso, arms, hands, legs`).
- **Red armani suit** (Satan CEO): +24 INT, +24 WIS, +35 SP Regen across 3 slots (`torso, arms, legs`).
- **Emperor shihuang royal robe** (Emperor Shihuang): +40 INT, +15 WIS, +30 SP Regen across 3 slots (`torso, arms, legs`).

## 5. Verification

Run:
```bash
cd /workspace/reddragon/game && timeout 180 ../venv/bin/evennia test --settings settings.py world.test_dharan_equipment
```
