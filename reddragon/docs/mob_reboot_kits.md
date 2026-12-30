# Per-Reboot Monster Guild Kits and Special Effects

## Overview

Every server reboot rotates a reboot seed in `world/mob_reboot_kits.py` (called from `server/conf/at_server_startstop.py` on `at_server_start`). Each monster stays locked to its base archetype (`fighter`, `caster`, `hybrid`, or `primal`), while rolling a fresh guild kit, 3 to 4 guild attacks or spells, and 1 to 2 reboot-unique special effects for that reboot.

This creates predictable loot farming with unpredictable fights:
- A sword-wielding fighter boss always stays a `fighter` and keeps its exact equipment drop table (`mob.db.loot`, `mob.db.equipment`, `mob.db.worn`, `mob.db.wielded` are never modified).
- Players must scout bosses and tough monsters after every reboot using `look`, `consider`, or Witch `probe` before pulling.

## Archetype-Locked Guild Pools

| Archetype | Rolled Guild Pool |
| --- | --- |
| `fighter` | Ironbound, Nightblade, Ashen Fist, Paladin, Berserker |
| `caster` | Arcane Evoker, Stormbinder, Ossuary, Coven of Mind, Grovekeeper, Witch |
| `hybrid` | Paladin, Sylvan Warden, Inquisitor, Shapeshifter, Gilded Troupe |
| `primal` | Shapeshifter, Grovekeeper, Stormbinder, Ashen Fist |

Archetype inference checks explicit `mob.db.archetype` (or `reboot_archetype` / `combat_archetype`) first, then monster names, descriptions, tags, wielded weapons/equipment, and stats.

## Guild Abilities

Each guild has 4 signature abilities (3 rolled on standard monsters, 4 on tough or boss monsters):
- **Ironbound**: Heavy Cleave, Shield Bash, Iron Wall, Bastion Slam
- **Nightblade**: Hamstring Cut, Eviscerate, Shadowstep Bleed, Arterial Thrust
- **Ashen Fist**: Wyrm Palm, Crane Strike, Staggering Chi, Ash Sweep
- **Paladin**: Holy Smite, Judgment of the Sun, Consecrate, Zealot Strike
- **Berserker**: Reckless Sweep, Blood Frenzy, Armor Sunder, Skull Breaker
- **Arcane Evoker**: Fireball, Arcane Lance, Meteor Burst, Prismatic Bolt
- **Stormbinder**: Chain Lightning, Thunderclap, Static Field, Storm Spear
- **Ossuary**: Soul Harvest, Life Drain, Bone Spear, Grave Miasma
- **Coven of Mind**: Psychic Lance, Mind Shatter, Mana Burn, Neural Spike
- **Grovekeeper**: Caustic Cyclone, Thorn Volley, Rock Rain, Briar Crush
- **Witch**: Hex of Frailty, Blight Bolt, Curse of Vulnerability, Coven Wither
- **Sylvan Warden**: Briar Lash, Sunfire Arrow, Canopy Gale, Wildwood Pierce
- **Inquisitor**: Brand of Guilt, Purging Flail, Radiant Verdict, Silence Seal
- **Shapeshifter**: Rending Maul, Primal Howl, Feral Pounce, Ironhide Gore
- **Gilded Troupe**: Discordant Chord, Rapier Flourish, Dirge of Exhaustion, Finale Crescendo

## Reboot-Unique Special Effects (16)

Standard mobs roll 1 special effect; tough and boss mobs (level 15+ or flagged boss/equipment mob) roll 2:

1. `molten_thorns`: reflects 15% fire damage when hit in melee.
2. `mana_leech_aura`: drains SP from engaged players each round.
3. `frost_nova_threshold`: unleashes an AoE frost burst hitting the whole party once at 50% HP.
4. `blood_enrage`: deals +25% outgoing special damage below 30% HP.
5. `spell_ward_pulse`: flares a periodic magic resist shield every 3rd round (dampens spell damage by 30%).
6. `armor_sunder`: applies stacking defense shred on special hits.
7. `vampiric_strikes`: heals the monster for 15% of special ability damage dealt.
8. `static_discharge`: shocks casters with 18% lightning retaliation on spell hits.
9. `venomous_blade`: inflicts bonus poison DoT damage on hits.
10. `guardian_aegis`: absorbs half of the first big hit each 4-round cycle.
11. `shadow_veil`: flares a periodic dodge spike every 4th round.
12. `arcane_feedback`: punishes rapid consecutive spell chaining with arcane backlash.
13. `earthshaker_stomp`: staggers targets on heavy special hits.
14. `soul_tether`: splashes dark curse damage across the party in the room.
15. `cinder_trail`: sears the room floor for minor fire damage each round.
16. `iron_resolve`: shaves 15% of incoming damage while below 50% HP.

## Party Targeting Rules

`execute_mob_reboot_turn` enforces Sebastian's party targeting rules (calling shared helpers on `world.party` / `world.party_system` when present, or falling back to `world.party_system` positions directly):
- **Physical attacks** (`physical`): always target Position 1 (tank) while alive in the room.
- **Single-target spells** (`single_spell`): target Position 1 ~75% of the time and Position 2 ~25% of the time, never Position 3+ while Position 1 or Position 2 is alive.
- **Area/AoE spells** (`aoe_spell`): always hit every alive party member in the room.
- **Solo play**: falls back cleanly to the solo target.

## Scouting Cues

- **`look <mob>`** (`Monster.return_appearance`): shows one subtle, plain-text stance and aura clue via `format_mob_scout_lines(mob, detailed=False)`.
- **`consider <mob>`** (`world/combat.py:consider_text`) and **Witch `probe <mob>`** (`world/party_buffs.py:probe`): show the rolled archetype, guild, known arts, and exact special effect tells via `format_mob_scout_lines(mob, detailed=True)`.

## Loot Predictability Guarantee

`get_mob_reboot_profile(mob)` caches its rolled profile on `mob.ndb._reboot_profile` (non-persistent runtime cache) keyed by the active reboot seed. It never mutates `mob.db.loot`, `mob.db.equipment`, `mob.db.drops`, `mob.db.worn`, or `mob.db.wielded`.
