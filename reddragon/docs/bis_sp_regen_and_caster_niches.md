# HOLM Top-Slot (BiS) Gear SP Regen, Chain-Casting Calibration, and Caster Niches

**Date:** 30 Dec 2026  
**Modules:** `world/gear_sets_bis.py`, `world/caster_niches.py`, `world/stat_engine.py`, `world/spells.py`, `world/prestige.py`, `world/combat.py`  
**Tests:** `world/test_bis_sp_regen_niches.py`, `world/test_spell_chant.py`, `world/test_caster_balance_bench.py`, `world/test_stat_engine_wave.py`

---

## 1. Design Philosophy

Naked and leveling casters keep a real spell-point bottleneck: zero in-combat SP regeneration and a slow 25-second passive tick out of combat, forcing rest or meditation between fights.

Endgame mana sustain is calibrated against assembling a **full top-slot (BiS) Islands of Myth INT or WIS gear set** across all 19 canonical wear slots (including split left/right arms, hands, fingers, legs, and feet). Every BiS item below is pulled directly from our 2,152-item Dharan catalog (`world/content/daran_equipment.py`).

### Live Conversion Formulas (`world/gear_sets_bis.py`)

| Metric | Formula from Raw IoM Gear Stats | BiS INT (19 Split Slots) | BiS WIS (19 Split Slots) |
| :--- | :--- | :---: | :---: |
| Raw IoM SP Regen (`spr`) | Sum of `spr` / `sp_regen` across occupied slots | **433** | **392** |
| Passive SP Regen Bonus (25s tick) | `round(raw_spr * 0.60)` (+0.024 SP/sec per raw `spr`) | **+260 SP / 25s** | **+235 SP / 25s** |
| Active Combat SP Regen (3s round) | `round(raw_spr * 0.072)` (+0.024 SP/sec per raw `spr`) | **+31 SP / round** | **+28 SP / round** |
| Passive HP / EP Regen Bonus (25s tick) | `round(raw_hpr * 0.40)` / `round(raw_epr * 0.40)` | +0 HP / +0 EP | +0 HP / +0 EP |
| Live INT / WIS Stat Bonus | `min(12, floor(raw_stat / 40))` | **+10 INT** | **+9 WIS, +1 INT** |
| Live Max SP Pool Bonus | `round(raw_spmax + (raw_int + raw_wis) * 0.50)` | **+220 SP** | **+224 SP** |

Paired-limb alternatives (`bis_int_paired`: 15 slots using `bracers_of_mental_power`, `white_lace_gloves`, `magical_leggings_of_tiamat`, `energy_boots`) reach **462 raw SPR** (+277 SP/25s tick, +33 SP/3s round, +9 INT, +1 WIS, +215 SP pool). The WIS paired alternative (`bis_wis_paired`) reaches **374 raw SPR** (+224 SP/25s tick, +27 SP/3s round, +9 WIS, +1 INT, +216 SP pool).

Slot deduplication in `sum_equipped_regen(char)` enforces that paired slots (`arms`, `hands`, `legs`, `feet`) expand to both left and right limbs and cannot stack on top of individual left/right pieces.

---

## 2. Reverse-Engineered Top-Slot (BiS) INT Set (19 Split Slots)

| Slot | Item Name | Catalog Key | Raw SPR | Raw INT | Raw WIS | Tier |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| head | Red satin headband | `red_satin_headband` | 35 | 25 | 0 | 772 |
| eyes | Legendary focus crystal | `legendary_focus_crystal` | 35 | 35 | 0 | 1000 |
| neck | Metal stethoscope | `metal_stethoscope` | 30 | 16 | 16 | 547 |
| amulet | Golden idol | `golden_idol` | 30 | 30 | 0 | 130 |
| cloak | Pair of white wings | `pair_of_white_wings` | 30 | 40 | 0 | 990 |
| torso | Red strappy dress | `red_strappy_dress` | 30 | 30 | 15 | 815 |
| left arm | Black mithril vambrace | `black_mithril_vambrace` | 12 | 22 | 0 | 498 |
| right arm | Silken sleeve | `silken_sleeve` | 12 | 22 | 0 | 501 |
| left hand | Glove of energy | `glove_of_energy` | 12 | 20 | 0 | 113 |
| right hand | Quickener | `quickener` | 15 | 12 | 3 | 305 |
| left finger | Freyers ring | `freyers_ring` | 35 | 15 | 0 | 745 |
| right finger | Ring of celerity | `ring_of_celerity` | 35 | 15 | 0 | 825 |
| belt | Belt of flesh | `belt_of_flesh` | 30 | 20 | 0 | 115 |
| left leg | Left mithril greave | `left_mithril_greave` | 14 | 10 | 0 | 773 |
| right leg | Right mithril greave | `right_mithril_greave` | 10 | 14 | 0 | 774 |
| left foot | Chrysoberyl encrusted boot | `chrysoberyl_encrusted_boot` | 12 | 20 | 0 | 496 |
| right foot | Hematite encrusted boot | `hematite_encrusted_boot` | 11 | 18 | 0 | 480 |
| weapon | Black dragon bone staff | `black_dragon_bone_staff` | 25 | 35 | 0 | 1000 |
| offhand | Phoenix egg | `phoenix_egg` | 20 | 6 | 0 | 208 |
| **TOTAL** | **19 Slots** | | **433** | **405** | **34** | |

- **Live passive SP regen bonus:** +260 SP per 25s tick (+10.40 SP/sec)
- **Live combat SP regen:** +31 SP per 3s combat round (+10.33 SP/sec)
- **Live stat & pool bonuses:** +10 INT, +220 Max SP (plus WIS/INT pool scaling)

---

## 3. Reverse-Engineered Top-Slot (BiS) WIS Set (19 Split Slots)

| Slot | Item Name | Catalog Key | Raw SPR | Raw WIS | Raw INT | Tier |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| head | Misletoe crown | `misletoe_crown` | 35 | 35 | 0 | 151 |
| eyes | Laurel wreath | `laurel_wreath` | 20 | 30 | 12 | 545 |
| neck | Magnificent stralic pendant | `magnificent_stralic_pendant` | 25 | 25 | 0 | 113 |
| amulet | Amulet of fear | `amulet_of_fear` | 22 | 30 | 0 | 737 |
| cloak | Cloak of reflections | `cloak_of_reflections` | 20 | 30 | 0 | 121 |
| torso | Black scalemail | `black_scalemail` | 35 | 20 | 20 | 763 |
| left arm | Chromatic chameleon chlamys | `chromatic_chameleon_chlamys` | 15 | 15 | 0 | 331 |
| right arm | Glowing bracer of lai'itani | `glowing_bracer_of_laiitani` | 12 | 21 | 0 | 798 |
| left hand | Xandar's blessed glove | `xandars_blessed_glove` | 15 | 22 | 0 | 103 |
| right hand | Glove of life | `glove_of_life` | 15 | 15 | 0 | 342 |
| left finger | Ring of disruption | `ring_of_disruption` | 25 | 15 | 0 | 708 |
| right finger | Ring of white gold | `ring_of_white_gold` | 25 | 15 | 0 | 527 |
| belt | Frayed belt w/ a huge buckle | `frayed_belt_w_a_huge_buckle` | 30 | 30 | 0 | 157 |
| left leg | Left mithril greave | `left_mithril_greave` | 14 | 0 | 10 | 773 |
| right leg | Steel leg plate | `steel_leg_plate` | 7 | 10 | 0 | 184 |
| left foot | Witch's stocking | `witchs_stocking` | 14 | 18 | 0 | 482 |
| right foot | Pink ballet slipper | `pink_ballet_slipper` | 12 | 20 | 0 | 500 |
| weapon | Stone staff | `stone_staff` | 35 | 20 | 20 | 170 |
| offhand | Holy shield | `holy_shield` | 16 | 16 | 0 | 195 |
| **TOTAL** | **19 Slots** | | **392** | **387** | **62** | |

- **Live passive SP regen bonus:** +235 SP per 25s tick (+9.40 SP/sec)
- **Live combat SP regen:** +28 SP per 3s combat round (+9.33 SP/sec)
- **Live stat & pool bonuses:** +9 WIS, +1 INT, +224 Max SP (plus WIS/INT pool scaling)

---

## 4. Max-Level Spell Chain-Casting Math (Naked vs BiS)

Measured at Level 50 (Human baseline stats, chaining top-tier L20 spells at 1 cast per 3s combat round):

| Guild | Gear | Top Spell | Max SP | SP/Cast | Combat Regen/Rd | Passive Regen/25s | Net SP/Rd | Continuous Chain |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Arcane Evoker | Naked | `void disintegration` | 638 | 46 | 0 | 77 | -46 | **13 casts (OOM in 39s)** |
| Arcane Evoker | BiS INT | `void disintegration` | 1049 | 46 | 31 | 418 | -15 | **67 casts (3.4 min nonstop)** |
| Stormbinder | Naked | `cataclysm` | 638 | 27 | 0 | 77 | -27 | **23 casts (OOM in 69s)** |
| Stormbinder | BiS INT | `cataclysm` | 1049 | 27 | 31 | 418 | **+4** | **Infinite (never taps out)** |
| Grovekeeper | Naked | `worldroot quake` | 638 | 28 | 0 | 77 | -28 | **22 casts (OOM in 66s)** |
| Grovekeeper | BiS WIS | `worldroot quake` | 1168 | 28 | 28 | 454 | **0** | **Infinite (never taps out)** |
| Ossuary | BiS INT | `plague of the crypt` | 1049 | 30 | 31 | 418 | **+1** | **Infinite** |
| Coven of Mind | BiS INT | `mental collapse` | 1049 | 29 | 31 | 418 | **+2** | **Infinite** |
| Cosmologist | BiS INT | `supernova` | 1049 | 34 | 31 | 418 | -3 | **339 casts (17 min nonstop)** |
| Dawnweaver | BiS WIS | `dawn reckoning` | 1168 | 27 | 28 | 454 | **+1** | **Infinite** |
| Aegisweaver | BiS WIS | `absolute aegis` | 1168 | 28 | 28 | 454 | **0** | **Infinite** |
| Inquisitor of Dusk | BiS INT | `eclipse of judgment` | 1049 | 36 | 31 | 418 | -5 | **203 casts (10 min nonstop)** |

With 100% `spellcraft` mastery (30% SP discount), BiS Arcane Evoker drops to ~33 SP/cast (net -2 SP/round, 500+ consecutive casts) while still draining noticeably faster than BiS Elemental (19 SP/cast, net +12 SP/round) and delivering **+20% higher peak burst damage**.

---

## 5. Caster Guild and Sub-Guild Niche Matrix (`world/caster_niches.py`)

### Main Caster Guilds

| Guild | Stat | SP Cost Mult | Base Dmg Mult | Primary Mode | Favored Mob Types | Niche Bonus | Identity |
| :--- | :---: | :---: | :---: | :--- | :--- | :---: | :--- |
| Arcane Evoker | INT | 1.45x | 1.20x | Party boss burn | boss, armored | +12% | Highest peak burst, most SP-drainy |
| Stormbinder (Elemental) | INT | 0.85x | 1.00x | Solo grind | elemental, beast | +14% | Low-drain infinite BiS chainer |
| Grovekeeper (Druid) | WIS | 0.88x | 1.00x | Solo sustain | beast, construct | +14% | Smooth WIS sustain, outdoor swarms |
| Ossuary (Necromancer) | INT | 0.95x | 1.04x | Solo attrition | humanoid, beast | +12% | Life-siphon and corpse economy |
| Coven of Mind | INT | 0.92x | 1.02x | Party control | armored, humanoid | +15% | Armor-bypassing psionics and hexes |
| Cosmologist | INT | 1.05x | 1.08x | Party burst | demon, boss | +14% | Sky-phased celestial boss windows |
| Dawnweaver | WIS | 0.85x | 1.00x | Party healer | undead, demon | +20% | Raid healing, warding, holy smite |
| Aegisweaver | WIS | 0.88x | 1.00x | Party warding | construct, elemental | +16% | Reflective barriers and disruption |
| Inquisitor of Dusk | INT | 1.12x | 1.10x | Boss executioner | demon, boss | +15% | High-drain blood and penance burn |
| Sorcerer (Omega Apex) | INT | 1.15x | 1.24x | Apex all-rounder | boss, demon, elemental | +16% | Capstone fusion of Evoker + Elemental |

### Key Sub-Guild Specializations (30+ Wired Sub-Guilds)

| Sub-Guild | Parent Guild | SP Mult | Dmg Mult | Favored Mob Types | Niche Bonus | Mode |
| :--- | :--- | :---: | :---: | :--- | :---: | :--- |
| `evoker_of_flames` | Arcane Evoker | 1.28x | 1.20x | undead, beast | +18% | Solo burst |
| `evoker_of_lightning` | Arcane Evoker | 1.26x | 1.19x | armored, construct | +18% | Party AoE |
| `evoker_of_vacuum` | Arcane Evoker | 1.30x | 1.22x | boss, humanoid | +18% | Party boss burn |
| `arch_evoker` | Arcane Evoker | 1.25x | 1.22x | boss, armored, demon | +18% | Party boss burn |
| `water_mage` | Stormbinder | 0.82x | 0.99x | demon, elemental | +18% | Lowest-drain solo |
| `fire_mage` | Stormbinder | 0.86x | 1.03x | undead, beast | +18% | Solo grind |
| `air_mage` | Stormbinder | 0.84x | 1.00x | armored, humanoid | +16% | Party AoE |
| `earth_mage` | Stormbinder | 0.85x | 1.01x | construct, armored | +18% | Solo grind |
| `nether_mage` | Stormbinder | 0.86x | 1.07x | demon, undead, boss | +18% | Capstone hybrid |
| `weather_watcher` | Grovekeeper | 0.88x | 1.03x | elemental, armored | +18% | Party outdoor AoE |
| `shaman_of_soil` | Grovekeeper | 0.85x | 1.02x | construct, undead | +18% | Solo WIS sustain |
| `necroscope` | Ossuary | 0.93x | 1.04x | undead, demon | +18% | Solo anti-undead |
| `voodooist` | Ossuary | 0.92x | 1.03x | boss, humanoid | +18% | Party debuff |
| `telekinetics` | Coven of Mind | 0.92x | 1.04x | armored, construct | +18% | Solo armor bypass |
| `psionists` | Coven of Mind | 0.90x | 1.03x | humanoid, armored | +18% | Party control |
| `exorcist` | Dawnweaver | 0.85x | 1.04x | undead, demon | +25% | Premier anti-undead |
| `healer` | Dawnweaver | 0.82x | 1.00x | undead, demon | +15% | Core raid healer |
| `masters_of_energy` | Aegisweaver | 0.86x | 1.03x | elemental, construct | +20% | Party warding |
| `master_of_disruption` | Aegisweaver | 0.88x | 1.05x | elemental, demon, construct | +20% | Party anti-caster |
| `sacrificer` | Inquisitor of Dusk | 1.15x | 1.14x | boss, demon | +18% | Boss executioner |
| `triple_conjunction_master` | Cosmologist | 1.04x | 1.12x | demon, boss, elemental | +18% | Party astral burst |
