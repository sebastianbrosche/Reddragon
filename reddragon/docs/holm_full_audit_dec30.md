# HOLM Full-Codebase Balance, Wiring, and Health Audit (30 Dec 2026)

Generated: 30 Dec 2026 (Europe/Lisbon, WET)
Scope: Full audit of all 18 modules shipped on 30 Dec 2026, live Evennia DB state (3,865 rooms, 2,450 monsters), live playbot daemon (7 bots), combat/control/economy/equipment balance, and a 14-suite isolated test health sweep.

## Executive Summary

All 14 isolated test suites pass (95/95 tests), which confirms that individual modules work cleanly in unit-test isolation. However, live wiring and live DB inspection exposed **3 Critical**, **6 High**, **5 Medium**, and **3 Polish** findings caused by parallel build waves:

- **The biggest systemic gap**: None of today's new areas, equipment bosses, or raid lairs (Elf Forest, outer islands, L500+ zones, 224 expansion mobs, 64 noob eq mobs, or Tiamat) have been synced into the live Evennia DB yet. Live DB currently has **0** `room_lock` mobs and **0** Tiamat spawns.
- **Confirmed exploits & crashes**: `commands/equipment.py` allows triple-slot stacking on paired limbs (e.g. wearing `feet` + `left foot` + `right foot` at once), mismatches `dharan_equipment.py` underscore slot names, and crashes with `AttributeError` on empty `db.slot`. `world/party_xp.py` completely bypasses the Shapeshifting Dragon `0.28x` XP penalty. All 7 live `playbot_*` players are stuck in a permanent `in_combat = True` loop with **0 kills** after 70+ minutes.
- **Verified clean**: Zero Gnosis equipment bosses in live DB (confirmed `0`); `boss_lairs.py` Tiamat stats match `raid_scale.py` (`1,450,000` HP, `540-780` dmg, `20M` XP, `sealed`); `10x stat_surge` causes zero crashes, zero negative values, and no shop buy/sell arbitrage; `Death` channel (27 subscribers) and `holm_global_events` are active.

---

## Live Wiring & DB Sync Matrix (18 Modules Built 30 Dec 2026)

| Module | Live Code Callers (non-test) | Live DB Synced? | Status |
| :--- | :--- | :--- | :--- |
| `world/gear_sets_bis.py` | `combat.py`, `spells.py`, `stat_engine.py`, `build_curve_simulator.py` | N/A (runtime) | Wired |
| `world/caster_niches.py` | `prestige.py`, `spells.py`, `build_curve_simulator.py` | N/A (runtime) | Wired |
| `world/room_lock.py` | `characters.py`, `exits.py`, `combat.py`, `combat_control.py`, `hell_overhaul.py`, `spells.py` | **0 mobs in DB** | Wired in code, 0 live mobs tagged |
| `world/mob_reboot_kits.py` | `at_server_startstop.py`, `combat.py` | Runtime roll | Wired |
| `world/party.py` | `combat.py`, `spells.py`, `party_system.py`, `prestige.py`, `at_server_startstop.py` | Runtime | Wired |
| `world/extreme_classes.py` | `combat.py`, `spells.py`, `gear_sets_bis.py`, `commands/equipment.py` | N/A (runtime) | **Missing in `party_xp.py`** |
| `world/shop_economy.py` | `commands/systems.py`, `area_elf_forest.py`, `global_events.py` | Live merchants | Wired |
| `world/combat_control.py` | `combat.py`, `spells.py`, `blood_bar.py`, `commands/blood_bar.py` | N/A (runtime) | Wired (balance gaps below) |
| `world/global_events.py` | `events_cmd.py`, `at_server_startstop.py`, `combat.py`, `combat_control.py`, `prestige.py`, `stat_engine.py` | Active script | Wired |
| `world/death_channel.py` | `at_server_startstop.py`, `accounts.py`, `channels.py`, `combat.py`, `hell_overhaul.py` | Active (27 subs) | Wired |
| `world/reboot_meta.py` | `combat.py`, `dm_persona.py`, `prestige.py`, `spells.py` | Persistent DB | Wired |
| `world/dharan_equipment.py` | `build_curve_simulator.py` only | **Not used live** | Unwired (live uses `content/daran_equipment.py`) |
| `world/monster_expansion.py` | **None (0 callers)** | **0 mobs in DB** | Unwired & unsynced |
| `world/noob_eq_mobs_and_islands.py` | **None (0 callers)** | **0 mobs / 0 islands** | Unwired & unsynced |
| `world/area_elf_forest.py` | **None (0 callers)** | **0 rooms in DB** | Unwired & unsynced |
| `world/weapon_procs.py` | **None (0 callers)** | **0 procs live** | Unwired (combat uses `weapon_proc.py`) |
| `world/raid_scale.py` | **None (0 callers)** | N/A (sim only) | Standalone simulator |
| `world/build_curve_simulator.py` | **None (0 callers)** | N/A (sim only) | Standalone simulator |

---

## Critical Findings

### C1. Triple-Slot Equipment Stacking, Slot-Naming Mismatch, and Empty-Slot Crash
- **Files & Symbols**: `commands/equipment.py` (`WEAR_SLOTS_MULTI`, `free_slot_for`, `do_wear`), `typeclasses/items.py` (`SLOT_ORDER`, `SLOT_CHOICES`), `world/dharan_equipment.py` (`CANONICAL_LOADOUT_SLOTS`, `PAIRED_BODY_SLOTS`).
- **Symptom**:
  1. `commands/equipment.py` only defines `WEAR_SLOTS_MULTI = {"finger": ["left finger", "right finger"]}` and has **zero mutual-exclusion checks** between paired slots (`feet`, `legs`, `arms`, `hands`) and split slots (`left foot`/`right foot`, `left leg`/`right leg`, `left arm`/`right arm`, `left hand`/`right hand`). A player can simultaneously wear 3 boots (`feet` + `left foot` + `right foot`), 3 leggings, 3 gloves, and 3 bracers, stacking BiS SP regen and stats well past the intended 19-slot ceiling.
  2. `world/dharan_equipment.py` uses underscore slot keys (`left_foot`, `right_leg`, `left_finger`), while `typeclasses/items.py` `SLOT_ORDER` uses spaces (`left foot`, `right leg`, `left finger`). Items spawned with underscore slots will not collide with space-named slots and will fail to order cleanly in `eq`.
  3. In `commands/equipment.py:433-458`, if an item has `db.slot` set to `""` or `None`, `free_slot_for` returns `(None, None)` and `do_wear` immediately crashes with `AttributeError: 'NoneType' object has no attribute 'key'`.
- **Concrete Fix**: Normalize all slot names through one shared helper (e.g. `gear_sets_bis.normalize_slot` mapped to `SLOT_ORDER`), add paired/split conflict rules in `free_slot_for` (wearing `feet` blocks `left foot`/`right foot` and vice versa, plus multi-slot coverage tuples), and guard `if not occupant:` in `do_wear`.

### C2. Shapeshifting Dragon 0.28x XP Rate Completely Bypassed in Parties
- **Files & Symbols**: `world/party_xp.py` (`apply_party_xp`, lines 81 to 89) vs `world/combat.py` (line 2356) and `world/extreme_classes.py` (`dragon_xp_multiplier`).
- **Symptom**: Solo kills in `world/combat.py` apply `extreme_classes.dragon_xp_multiplier(char)` (`0.28x`), but `world/party_xp.py` awards party members `gain = max(1, int(round(xp * PARTY_SHARE * mult)))` directly to `mate.db.xp` without calling `extreme_classes.dragon_xp_multiplier(mate)` or `races.exp_multiplier(mate)`. A Shapeshifting Dragon who parties with a non-Dragon killer receives `0.50x` to `0.65x` XP per kill (more than 2x their intended solo XP rate), breaking the Dragon's core trade-off.
- **Concrete Fix**: Multiply `gain` in `world/party_xp.py:apply_party_xp` by `races.exp_multiplier(mate)` and `extreme_classes.dragon_xp_multiplier(mate)` before adding to `mate.db.xp`.

### C3. All 7 Live Playbots Stuck in Permanent `in_combat = True` Loop (0 Kills in 70+ Minutes)
- **Files & Symbols**: `tools/live_bots.py` (`LiveBot._behavior_loop`, lines 740 to 805).
- **Symptom**: Live DB and session log inspection (`playbot_kora` through `playbot_sable`) shows all 7 bots connected and running, but every single bot has **0 kills** after 70+ minutes and is spamming `score` every ~15 seconds. Once a bot sends `kill <target>` and sets `self.in_combat = True`, if the target is missing, dies without matching the exact regex, or combat never starts, `self.in_combat` never resets, trapping the bot inside the `if self.in_combat:` branch forever (which also prevents them from roaming, chatting, or buying lottery tickets).
- **Concrete Fix**: Add a combat watchdog timeout in `LiveBot._behavior_loop` (clear `self.in_combat = False` if no combat round output is received for 15 seconds, or when the server replies that no target was found or the target is dead), and reset `in_combat` on reconnect/room change.

---

## High Findings

### H1. Zero New Areas, Equipment Bosses, or Tiamat Synced Into Live Evennia DB
- **Files & Symbols**: `world/area_elf_forest.py` (`sync_world`), `world/boss_lairs.py`, `world/monster_expansion.py`, `world/noob_eq_mobs_and_islands.py`, `world/area_blackspire_abyss.py`, `world/area_void_citadel.py`, `world/area_primordial_maw.py`, `world/area_fallen_stars.py`, `world/area_shattered_astral_wastes.py`, `world/area_storm_titan_crown.py`.
- **Symptom**: Live DB audit shows 3,865 rooms and 2,450 monsters, with only 3 mid-high zones synced (`ashfall_citadel` 56 rooms, `drowned_reliquary` 62, `frostspire_crags` 60) and 4 bosses (`Vaelgrath`, `Malakor`, `Thalassor`, `Hrimthur`). Live DB currently has:
  - **0** Elf Forest rooms and **0** Misty Islands rooms
  - **0** outer-island rooms (`Ironcoast`, `Ashenreach`, `Stormveil`, `Wyrmspire`)
  - **0** L500+ endgame rooms
  - **0** `monster_expansion` mobs and **0** `noob_eq_mobs_and_islands` mobs
  - **0** `room_lock` mobs (even the 4 existing live bosses have `room_lock = None`)
  - **0** Tiamat spawns
- **Concrete Fix**: Run the idempotent sync functions (`area_elf_forest.sync_world`, `boss_lairs` builder, island ferry + outer-island sync, `monster_expansion` and `noob_eq_mobs_and_islands` spawners, and backfill `room_lock` on existing live bosses) via a single master `syncworld` pass, then verify in ORM before the next scheduled reload.

### H2. 20 New Starter/Mid Weapon Proc Effects Completely Unwired From Combat
- **Files & Symbols**: `world/weapon_procs.py` (0 non-test callers) vs `world/weapon_proc.py` (called by `world/combat.py`).
- **Symptom**: The 7 typed proc effects (`spark_arc`, `frostbite_lash`, `ember_flare`, `vampiric_sip`, `sunder_crack`, `thunder_thump`, `venom_drip`) built for the 10k to 100k XP starter eq weapons are never invoked during live combat rounds because `world/combat.py` only imports `world.weapon_proc`.
- **Concrete Fix**: Wire `weapon_procs.roll_weapon_proc` into `world/combat.py` melee resolution when a wielded weapon has a `proc_type` attribute, falling back to generic `weapon_proc` for standard magic weapons.

### H3. Ashen Fist Can Perma-Stun Non-Raid Equipment Bosses Up to 499,999 XP
- **Files & Symbols**: `world/combat_control.py` (`RAID_BOSS_XP_THRESHOLD = 500_000`, `is_raid_boss`, `apply_stun`, `try_apply_paralyze`, `GUILD_STUN_CAP["ashen_fist"] = 0.65`).
- **Symptom**: Diminishing returns and post-stun/post-paralyze immunity only activate at `>= 500,000 XP`. Any equipment boss below 500k XP (including 93+ `engaged`-tier eq bosses in `monster_expansion.py` and `Iron Warden Vaelor` / `Arch-Lich Malakor`) has **zero** stun or paralyze DR. With `65%` non-crit stun, `100%` 2-round crit stun, and `Nerve Strike` (1 to 3 round paralyze), an Ashen Fist can lock a 499k XP boss permanently without taking a single hit.
- **Concrete Fix**: Add lighter diminishing returns (e.g. max 1 round per stun and 1 to 2 round post-stun immunity) for `engaged`-tier eq bosses (`50,000 <= xp < 500,000` or `room_lock == "engaged"`), keeping full lockdown only on trash/grind mobs while preserving Martial Artist's strong stun identity.

### H4. Room-Lock Does Not Exempt Dead/Ghost Players (Corpse-Run Soft-Lock Risk)
- **Files & Symbols**: `world/room_lock.py` (`_bypasses_room_lock`, lines 176 to 199) and `typeclasses/characters.py` (`move_to`, lines 272 to 281).
- **Symptom**: `_bypasses_room_lock` only exempts monsters, superusers, and builders. It does not check `mover.db.is_dead`, `mover.db.in_hell`, or `mover.db.hp <= 0`. While death teleports to Hell via non-traverse `move_to`, any dead/ghost character traversing an exit is blocked by `room_lock`. Additionally, a naked player doing a corpse run into a `sealed` boss room immediately gets trapped by the `22%` breakout lock if the boss is alive.
- **Concrete Fix**: Return `True` in `_bypasses_room_lock` when `getattr(mover.db, "is_dead", False)` or `int(getattr(mover.db, "hp", 1) or 0) <= 0`. Consider adding a short (10s) corpse-retrieval grace window or allowing `flee` with a higher escape chance if the mover has not dealt damage to the boss.

### H5. Standalone Data/Sim Modules Disconnected From Live Runtime
- **Files & Symbols**: `world/dharan_equipment.py` (only imported by `world/build_curve_simulator.py`) and `world/raid_scale.py` (0 live callers).
- **Symptom**: Live BiS gear (`world/gear_sets_bis.py`) still reads from `world/content/daran_equipment.py` rather than the newly audited 2,152-item `world/dharan_equipment.py`. Meanwhile `world/raid_scale.py` defines Tiamat's 2-swings/round + P2 cleave + chromatic breath spec, which is not yet invoked by `world/raid_mechanics.py` or `world/combat.py` during live Tiamat fights.
- **Concrete Fix**: Point `world/gear_sets_bis.py` and item spawners at `world/dharan_equipment.py` as the single source of truth, and wire `TIAMAT_RAID_SPEC` from `world/raid_scale.py` into `world/raid_mechanics.py`.

### H6. Cross-Curve Balance Outlier: Ent BiS Grovekeeper
- **Files & Symbols**: `world/build_curve_simulator.py` and `world/caster_niches.py` (`grovekeeper`).
- **Symptom**: Across the 304-build curve simulation, `Ent BiS Grovekeeper` is the sole build finishing in the top 10% across **all three** curves simultaneously (Solo XP/min, Party DPS, and Raid Boss-Killer), because Ent's high WIS + Grovekeeper's `0.88x` spell cost + BiS WIS infinite SP regen (`0 net SP/rd`) leaves no meaningful trade-off.
- **Concrete Fix**: Nudge Grovekeeper's `spell_cost_mult` from `0.88` to `0.94` (or trim single-target boss damage by ~6% while keeping solo/AoE sustain strong) so pure glass-cannon Evoker/Cosmologist and Shapeshifting Dragon stay clearly ahead on Party DPS and Raid Boss-Killer curves.

---

## Medium Findings

### M1. Stun + Paralyze Consecutive Chaining on Raid Bosses
- **Files & Symbols**: `world/combat_control.py` (`apply_stun`, `try_apply_paralyze`, `consume_control_turn`, lines 555 to 615).
- **Symptom**: Stun and Paralyze track separate immunity timers (`stun_immune_rounds` vs `paralyze_immune_rounds`) and neither checks whether the other lock is active. A party can land a 2-round Paralyze on Tiamat and stack a 1-round Stun on top for 3 uninterrupted locked rounds.
- **Concrete Fix**: Reject new Stun applications while `paralyzed_rounds > 0` (and vice versa) on raid bosses, or share a brief 2-round global hard-CC immunity after any hard lock expires.

### M2. Sustained 44% to 49% Server CPU Load
- **Files & Symbols**: `world/monsters.py` (`MonsterMaintenance`, interval 5s across 2,450 monsters), `world/wizard_channel.py` (`WizardOutboxScript`, interval 2s), `tools/live_bots.py`.
- **Symptom**: `ps aux` shows the Evennia server process (`server.py`) holding `44.1% to 49.3% CPU` continuously with only 7 playbots connected, and `server.log` logged two `Idmapper flush called more than once in 5.0 min interval` warnings.
- **Concrete Fix**: Raise `MonsterMaintenance` interval from 5s to 15s (or only iterate rooms with active players / damaged mobs), and fix C3 so the 7 playbots stop hammering `score` continuously.

### M3. Elf Forest Multi-Merchant Rotation Softens Saturation
- **Files & Symbols**: `world/shop_economy.py` (`SATURATION_ITEM_CURVE`, lines 273 to 278) and `world/area_elf_forest.py`.
- **Symptom**: Selling 10 identical 1,500g elven drops to 1 merchant yields `2,892g` (48.2% of raw 6,000g buyback). Splitting those 10 items across 2 merchants yields `4,224g` (70.4%), and across 4 merchants yields `5,280g` (88.0%). Rotating 2 to 4 merchants is intentional anti-dumping gameplay (encouraging travel), so the curve is healthy as long as Elf Forest drop rates stay calibrated to ~1 drop per 2 to 3 kills rather than 100% drop rate on every mob.
- **Concrete Fix**: Once Elf Forest is synced live (H1), verify actual gold/hour with a 30-minute bot farm run; if 2-merchant rotation exceeds target gold/hr, add a mild player-side or island-wide category saturation factor.

### M4. Global Events `10x stat_surge` Edge Cases & Empty Lottery Pot
- **Files & Symbols**: `world/global_events.py` (`GlobalEventScript`, `_run_ticket_lottery`) and `world/stat_engine.py` (`melee_damage_bonus`, `persuasion_bonus`).
- **Symptom**:
  - `10x stat_surge` is **safe** (no crashes, no negative numbers, `dodge_chance` capped at `0.45`, `spell_multiplier` capped at `1.8`, `cha_price_shift` capped at `0.15`, so `buy_price` stays above `shop_economy.sell_price`). However, `melee_damage_bonus` (+105 flat damage at STR 220) and `persuasion_bonus` (+325 at CHA 140) scale linearly without a cap.
  - `holm_global_events` `event_history` recorded `skills_maxed` and `skills_reversed` 108 seconds apart (likely from a manual/test trigger or reload overlap), and `lottery_tickets` is currently `[]` because bots ran `lottery buy 1` at 13:21 (before the 13:46 reload) and then got stuck in C3.
- **Concrete Fix**: Add a sanity cap on `persuasion_bonus` (e.g. `<= 100`), keep `melee_damage_bonus` intentionally huge during Stat Surge (or cap at `+120`), and re-verify bot ticket purchases after fixing C3.

### M5. XP Lottery Ignores Shapeshifting Dragon XP Multiplier
- **Files & Symbols**: `world/global_events.py` (`_run_xp_lottery`, line 523).
- **Symptom**: `winner.db.xp += bonus` awards full flat XP (15,000 XP) without applying `dragon_xp_multiplier`. Minor impact given random draw frequency, but worth aligning if strict Dragon XP pacing is desired.
- **Concrete Fix**: Optionally scale `bonus` by `extreme_classes.dragon_xp_multiplier(winner)` in `_run_xp_lottery`.

---

## Polish Findings

### P1. Parallel-Wave Duplicate Module Names
- `world/weapon_proc.py` vs `world/weapon_procs.py` (merge or wire both cleanly).
- `commands/events.py` vs `commands/events_cmd.py` (consolidate event commands into one module).
- `world/dharan_equipment.py` vs `world/content/daran_equipment.py` (consolidate onto `dharan_equipment.py`).
- `world/party.py` vs `world/party_system.py` (document clear boundary or merge).

### P2. No Local `.git` Repo Under `/workspace/reddragon`
- `/workspace/reddragon` is not a local git repository; commits are pushed via GitHub API (`pushFiles`). This makes automated local-vs-remote drift checks harder. Consider keeping a clean bare/mirror git state or a manifest checksum script.

### P3. Verified Clean Checks (No Action Needed)
- **Zero Gnosis eq bosses** in live DB (`0` confirmed).
- **Tiamat spec parity**: `world/boss_lairs.py` matches `world/raid_scale.py` (`max_hp: 1,450,000`, `dmg_min: 540`, `dmg_max: 780`, `xp_reward: 20,000,000`, `room_lock: "sealed"`).
- **BiS SP regen + meditate**: No infinite-burst exploit found; naked casters still get `0` in-combat SP regen and go OOM, while BiS Stormbinder/Grovekeeper sustain cleanly and Arcane Evoker pays `1.45x` SP cost for `1.20x` damage.
- **`Death` channel & `holm_global_events`**: Both live and active in Evennia DB.

---

## Test Health Sweep (14 Suites, One Module Per Command)

Every suite was run individually via `/workspace/reddragon/venv/bin/evennia test <module>`:

| Suite | Tests | Result |
| :--- | :---: | :---: |
| `world.test_global_events` | 8 | PASS |
| `world.test_death_channel` | 9 | PASS |
| `world.test_combat_control` | 7 | PASS |
| `world.test_room_lock` | 6 | PASS |
| `world.test_mob_reboot_kits` | 7 | PASS |
| `world.test_party_targeting` | 7 | PASS |
| `world.test_bis_sp_regen_niches` | 6 | PASS |
| `world.test_extreme_classes_and_raids` | 4 | PASS |
| `world.test_area_elf_forest` | 5 | PASS |
| `world.test_first_kill_persistence` | 5 | PASS |
| `world.test_noob_eq_and_islands` | 9 | PASS |
| `world.test_monster_expansion` | 7 | PASS |
| `world.test_dharan_equipment` | 8 | PASS |
| `world.test_build_curve_simulator` | 7 | PASS |
| **Total** | **95** | **14/14 PASS (95/95)** |
