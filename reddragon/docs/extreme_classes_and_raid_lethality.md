# HOLM Extreme Classes & Brutal 20M Raid Boss Lethality

Date: 30 Dec 2026
Scope: `world/extreme_classes.py`, `world/raid_scale.py`, `world/boss_lairs.py`, `commands/equipment.py`, `world/combat.py`, `world/spells.py`, `world/gear_sets_bis.py`, `world/test_extreme_classes_and_raids.py`.

## 1. Extreme Class Rules (`world/extreme_classes.py`)

### Mist Mage (Zero Equipment While in Mist Form)
- **Zero worn or wielded slots**: While a character belongs to Mist Mage (or activates mist form via `enter_mist_form`), `can_equip_item(char, item)` refuses every `wear` and `wield` attempt in `commands/equipment.py` with:
  `Your body is drifting mist; physical gear falls straight through you.`
- **Auto-strip on shift**: Entering mist form calls `strip_mist_mage_equipment(char)`, clearing `worn_slot` and `wielded` on all carried items while keeping them safely in inventory.
- **Gear bonus suppression**: `gear_bonuses_blocked(char)` zeroes out `combat.weapon_bonus`, `combat.armor_reduction`, and `gear_sets_bis.sum_equipped_regen` so Mist Mages never inherit stat or SP-regen gear bonuses.
- **Innate mist-form compensation**:
  - **Phase Dodge**: `+28%` physical evasion (`mist_evasion_bonus`, wired into `combat.py`).
  - **Physical Phase-Through**: `30%` innate physical mitigation (`mist_physical_mitigation`).
  - **Innate Mist SP Flow**: `round(10 + level * 0.85)` SP per 3s combat round (52 SP/round at L50) via `spells.regen_combat_gear_sp`, plus `round(16 + level * 1.4)` passive SP per tick via `spells.regen_sp_one`.
  - **Innate Spell Focus**: `1.22x` spell power multiplier (`mist_spell_focus_mult`).

### Shapeshifting Dragon (Horrible XP Rate, Premier Raid Boss Slayer)
- **Horrible XP rate**: `dragon_xp_multiplier(char)` returns `0.28x` (wired into `world/combat.py` XP awards), making solo XP grinding and normal mob farming deliberately painful.
- **No bonus on normal mobs**: Against monsters worth under `500,000 XP`, `dragon_boss_damage_mult(char, target)` returns `1.0x`.
- **Massive huge-boss multiplier**: Against huge/raid bosses worth `>= 500,000 XP`, `dragon_boss_damage_mult(char, target)` scales on a log curve from `2.40x` at 500,000 XP up to `3.00x` at 20,000,000+ XP (Tiamat), wired into `world/combat.py`.
- **Draconic survivability**: `2.35x` innate HP pool (`dragon_hp_multiplier`) and `38%` innate dragonscale mitigation (`dragon_scale_armor_reduction`).

## 2. Brutal 20M XP Raid Scaling (`world/raid_scale.py` + `world/boss_lairs.py`)

Tiamat, Queen of Chromatic Chaos (`tiamat_wyrm_queen`, 20,000,000 XP) is recalibrated from the old 6-player 185k HP baseline to a true 15+ player (or 10 Shapeshifting Dragon) endgame encounter:
- **Max HP**: `1,450,000` (up from 185,000)
- **Base Physical Damage**: `540 to 780` per swing (2 swings/round on Position 1 with 42% Tail Cleave splash onto Position 2)
- **Party Targeting Lock**: 100% of physical blows hit Position 1; single-target chromatic spells hit Position 1 (75%) and Position 2 (25%); Five-Headed Cataclysmic Breath hits every living raider in the room.
- **Lethality Mechanics**:
  - **Chromatic Head Rotation**: Red (Molten Burn), Blue (Chain Arc), Green (Heal Decay), Black (Armor Sunder), White (Frost Slow).
  - **Five-Headed Execution Bite**: Every 5 rounds, massive tank-buster (`3,850 to 4,850` raw) that forces tank rotation from Position 1 to Position 2 and Position 3.
  - **Cataclysmic Breath + Chromatic Snipe**: Raid-wide AoE every 3 rounds (every 2 rounds in Five-Fold Fury below 35% HP, +32% damage), paired with backline head snipes that inflict real casualties even under double Abjurer wards.
  - **Chromatic Whelps**: 3 whelps (22,000 HP each) spawn at 75%, 50%, and 25% HP.

## 3. Tiamat Benchmark Results (Seed 42)

| Scenario | Roster | Outcome | Rounds | Deaths | Survivors | Tiamat HP Left |
| --- | --- | --- | --- | --- | --- | --- |
| 6 Maxed Players | 6 | WIPE | 15 | 6 | 0 | 1,282,640 (88.5%) |
| 15 Maxed Players | 15 | WIN | 51 | 5 | 10 | 0 (0.0%) |
| 10 Shapeshifting Dragons | 10 | WIN | 23 | 5 | 5 | 0 (0.0%) |

### Casualty Breakdown (Seed 42)
- **6 Maxed Players (WIPE, 88.5% HP left)**: Tank Vaelor falls on Round 10 to Five-Headed Execution Bite; Bard Lyra and Healer Seraphina die on Round 12; remaining 3 fall on Round 15 before reaching the first whelp wave.
- **15 Maxed Players (WIN, 5 deaths)**: Orin (Stormbinder, Rd 34), Vaelor (Ironbound Tank 1, Rd 35), Malrik (Ossuary, Rd 36), Kaelen (Arcane Evoker, Rd 42), and Bram (Ironbound Tank 2, Rd 45) fall during Five-Fold Fury while Paladin Aldric rotates into Position 1 and the remaining 10 raiders finish Tiamat on Round 51 (all 9 whelps cleared).
- **10 Shapeshifting Dragons (WIN, 5 deaths)**: Ignisyr (Rd 6), Cindermaw (Rd 10), Aurelion (Rd 15), Veyrath (Rd 20), and Obsidrax (Rd 22) fall to Execution Bites and Cataclysmic Fire Breath while the surviving 5 Dragons tear Tiamat down on Round 23 using their 3.00x huge-boss multiplier.
