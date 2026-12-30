# HOLM Boss Raid Benchmarks: Optimal Coordinated Party vs Naive Party

Date: 30 Dec 2026
Simulator: `world/raid_party_sim.py` (deterministic seed 42, real Evennia `party_system`, `party_buffs`, `raid_mechanics`, and `boss_lairs` objects, `playbot_raid_*` test characters only)

## 1. Five-Boss Comparison Table (Optimal vs Naive)

| Boss | Tier / XP | Party | Optimal Outcome | Naive Outcome | Ward Mitigation | Song Uptime | DPS Gain (Probe+Weaken+Songs) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Iron Warden Vaelor | T1 / 50,000 XP | 3p L20 | WIN (8r / 24s, 0 deaths) | WIN (33r, 0 deaths, boss 0.0% HP) | 180 dmg (70.3%) | 100.0% (0 refresh) | +339.0% (514.5 vs 117.2 dmg/r) |
| Arch-Lich Malakor | T2 / 250,000 XP | 4p L25 | WIN (11r / 33s, 0 deaths) | WIPE (26r, 4 deaths, boss 24.6% HP) | 623 dmg (70.6%) | 100.0% (0 refresh) | +287.9% (1067.8 vs 275.3 dmg/r) |
| Ignis the World-Forger | T3 / 1,500,000 XP | 5p L32 | WIN (10r / 30s, 0 deaths) | WIPE (12r, 5 deaths, boss 96.8% HP) | 2,085 dmg (72.9%) | 100.0% (0 refresh) | +3693.7% (2841.5 vs 74.9 dmg/r) |
| Xylaroth, Sovereign of Echoes | T4 / 6,000,000 XP | 5p L40 | WIN (12r / 36s, 0 deaths) | WIPE (19r, 5 deaths, boss 64.5% HP) | 2,339 dmg (72.6%) | 100.0% (1 refresh) | +351.1% (6075.1 vs 1346.7 dmg/r) |
| Tiamat, Queen of Chromatic Chaos | T5 / 20,000,000 XP | 6p L50 | WIN (19r / 57s, 0 deaths) | WIPE (12r, 6 deaths, boss 80.2% HP) | 7,027 dmg (74.4%) | 100.0% (1 refresh) | +294.1% (12048.9 vs 3057.0 dmg/r) |

### Detailed Telemetry Breakdown (Optimal Party)

| Boss | Tank Damage Taken | AoE Raw -> Taken | AoE Mitigated | Weaken Uptime | Witch Probes | Adds Cleaved |
| --- | --- | --- | --- | --- | --- | --- |
| Iron Warden Vaelor (T1, L20, 3p) | 306 | 256 -> 76 | 180 (70.3%) | 100.0% | 1 | 0 |
| Arch-Lich Malakor (T2, L25, 4p) | 597 | 883 -> 260 | 623 (70.6%) | 100.0% | 1 | 2 |
| Ignis the World-Forger (T3, L32, 5p) | 911 | 2,860 -> 775 | 2,085 (72.9%) | 100.0% | 1 | 0 |
| Xylaroth, Sovereign of Echoes (T4, L40, 5p) | 1,421 | 3,223 -> 884 | 2,339 (72.6%) | 100.0% | 4 | 0 |
| Tiamat, Queen of Chromatic Chaos (T5, L50, 6p) | 5,570 | 9,446 -> 2,419 | 7,027 (74.4%) | 100.0% | 6 | 6 |

## 2. Why Naive Parties Wipe (and Optimal Parties Clear)

1. **Unmitigated Telegraphed AoE**: Without an Aegisweaver Abjurer casting `party ward` (Aegis Dome, 45% to 75% AoE reduction), Ignis's Magma Eruption + molten floor DoT, Xylaroth's Psionic Mind-Shatter, and Tiamat's Chromatic Breaths shred back-row casters and healers within 11 to 19 rounds.
2. **Elemental Immunities and Rotating Vulnerabilities**: On Ignis (fire-immune, cold-vulnerable), a naive caster spamming fire deals 0 damage and wipes at 96.8% boss HP. On Xylaroth (4 shifting elemental phases) and Tiamat (5 rotating chromatic heads), a Coven of Mind Witch using `probe` on every shift lets DPS switch elements immediately for +50% vulnerability plus +20% probe bonus.
3. **Stacked Weaken and Bard Songs**: Stacking Abjurer `weaken` (aegis) and Witch `weaken` (coven) cuts boss outgoing damage by up to 35% and softens resistances by up to 40%. Gilded Troupe Bard songs (Blades, Iron, Clarity, Vigor) add +18% weapon and spell damage, -18% physical damage taken, +50% SP recovery, and extra swings.
4. **Position 1 Tanking**: Placing the Ironbound tank in Position 1 via `party position <tank> 1` (even when the Bard or Abjurer is party leader) keeps auto-attacks, tank-busters, and spawned adds off the cloth casters.
5. **Tuning Assessment**: No boss HP or damage nerfs were needed. Tier 1 (Vaelor) lets a naive party slog through in 33 rounds (4.1x slower than optimal), while Tiers 2 through 5 reliably wipe uncoordinated parties and give coordinated 4 to 6 player raids a clean, high-pressure victory.

## 3. Per-Guild Optimal Battle Plans

### Position 1 Tank (Ironbound)
- Hold Position 1 via `party position` so boss melee, tank-busters, and spawned adds lock onto the tank even when another player leads the party.
- Maintain defensive tanking stance (Shield Wall / Parry) to absorb 32% to 42% of incoming physical damage on top of Bard Song of Iron.
- Track armor sunder stacks (Vaelor, Ignis, Tiamat) so Dawnweaver pre-heals before each tank-buster.
- Cleave spawned adds (Malakor's Risen Phalanx Skeletons, Tiamat's Chromatic Whelps) immediately.

### Party Bard (Gilded Troupe, Party Leader)
- Open every pull with all four 5 to 8 minute party songs: `sing blades`, `sing iron`, `sing clarity`, `sing vigor`.
- Monitor song timers every round and re-sing any song with under 45 seconds remaining to maintain ~100% uptime.
- Contribute off-DPS strikes between song refreshes.

### Party Abjurer (Aegisweaver)
- Raise `party ward` (Aegis Dome) before the pull and keep it active for every telegraphed boss AoE and molten floor tick (70% to 75% mitigation at raid mastery).
- Maintain Abjurer `weaken` (source `aegis`) on the boss at all times.
- Conserve SP for ward refreshes; cast support bolts only when ward and weaken have healthy timers.

### Party Witch (Coven of Mind)
- Cast `probe` on round 1 and immediately after every phase shift on Xylaroth (4 probes) or chromatic head rotation on Tiamat (6 probes) to call out the active elemental weakness.
- Maintain Witch `weaken` (source `coven`), stacking with Abjurer weaken up to -35% boss damage and -40% resistance.
- Cast elemental hexes matching the probed weakness while debuffs are up.

### Party Healer (Dawnweaver)
- Prioritize single-target heals on the Position 1 tank whenever tank HP falls below 78%.
- Cast group triage heals immediately after telegraphed AoE resolves when 3 or more party members are injured.
- Ride Bard Song of Clarity SP regeneration and conserve mana whenever the party is above 85% HP.

### Primary Elemental DPS (Arcane Evoker / Stormbinder)
- Swap spell element immediately to match the Witch's probed vulnerability (lightning/acid vs Vaelor, holy vs Malakor, cold vs Ignis, fire -> cold -> lightning -> holy vs Xylaroth, cold -> acid -> fire -> lightning -> fire vs Tiamat's 5 heads).
- Never cast into an active boss immunity.
- Help cleave down spawned adds (skeletons, whelps) before returning to boss burn.

## 4. Integration Wiring Summary

- `world/raid_mechanics.py`: Boss telegraphed AoEs and molten floor DoTs route through `party_buffs.apply_aoe_damage(victim, amount, source=boss)` when `party_buffs` is active; `get_tank` checks `party_system.position_of`; `get_aoe_ward_reduction` reads `party_buffs.ward_reduction`; tank-busters and AoEs apply `party_buffs.outgoing_damage_mult` (weaken) and `party_buffs.iron_reduction` (Song of Iron); `calculate_player_spell_damage` applies `party_buffs.resistance_mult`, `weaken_resist_down`, and `blades_damage_mult`.
- `world/spells.py`: `_scaled` multiplies offensive spell damage by `party_buffs.blades_damage_mult(char)` (Bard Song of Blades); `_hit` scales `area_magic_resist` and Darwinistic adaptation resistance by `party_buffs.resistance_mult(target)` (Abjurer + Witch weaken).
