"""
Wave 4 live commands for HOLM (Evennia 6.1.0).

  assess [target]            Layered Monster Assessment (full stats for Psychics only)
  range                      Inspect 3-band combat distance (CLOSE / MID / FAR)
  advance                    Step one combat band closer (or advance level at Achman)
  stepback                   Step one combat band farther from your foe
  hold                       Plant your feet and steady your combat stance
  cs / caststop / cast stop  Snap out of an imminent volatile misfire or berserker slip
  volatile [on|off|status]   Toggle Stable vs. Volatile loadout and inspect room danger
  channel_void               Channel mana into your unstable Void Charge
  stabilize_crystal          Stabilize your Focus Crystal before it drops out
  rollitem [item_key]        Roll a live Diablo II stat instance from 2,526 items
  appraise [item_key]        Sage-appraise an item with variance band and stat ranges
  bosses [tier|level]        Browse the 255 bosses (Levels 10 to 1,000, 7 tiers)
  champions [level]          Preview a Diablo II Champion Pack (2 to 5 Champions)
  dungeons [id]              Browse the 4 flagship multi-floor mega-dungeons (416 rooms)
  lastnight                  Inspect Last Night flood phase, elevation, and Summit Bonfire
  guildkit [guild]           Inspect a guild's Stable vs. Volatile ability kit
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from evennia.commands.command import Command

from world import combat_depth as CD
from world import item_rolls as IR
from world import last_night as LN
from world import v4_core as V4
from world.content import boss_roster_and_drops as BR
from world.content import dungeons_flagship as DF

LINE = "-" * 76
RULE = "=" * 76


def _caller_guild(caller) -> str:
    for attr in ("guild", "char_class", "player_class"):
        val = getattr(caller.db, attr, None)
        if val:
            return str(val).strip().lower()
    return "fighter"


def _caller_level(caller) -> int:
    try:
        return max(1, int(caller.db.level or 1))
    except Exception:
        return 1


def _get_distance(caller) -> CD.CombatDistance:
    band = getattr(caller.db, "v4_combat_band", None) or CD.RangeBand.MID.value
    steady = bool(getattr(caller.db, "v4_combat_steady", False))
    foe = str(getattr(caller.db, "v4_combat_foe", None) or "the beast")
    return CD.CombatDistance(band=CD.normalize_band(band), steady=steady, foe_name=foe)


def _save_distance(caller, dist: CD.CombatDistance) -> None:
    caller.db.v4_combat_band = dist.band.value
    caller.db.v4_combat_steady = bool(dist.steady)
    caller.db.v4_combat_foe = dist.foe_name


def _get_volatile_state(caller) -> CD.VolatileResourceState:
    guild = _caller_guild(caller)
    raw = getattr(caller.db, "v4_volatile_state", None)
    if isinstance(raw, dict):
        state = CD.new_volatile_state(raw.get("guild") or guild, charge=float(raw.get("charge", 100.0)))
        state.dropped_out = bool(raw.get("dropped_out", False))
        state.flickering = bool(raw.get("flickering", False))
        return state
    return CD.new_volatile_state(guild, charge=100.0)


def _save_volatile_state(caller, state: CD.VolatileResourceState) -> None:
    caller.db.v4_volatile_state = {
        "guild": state.guild,
        "charge": float(state.charge),
        "dropped_out": bool(state.dropped_out),
        "flickering": bool(state.flickering),
    }


def _room_is_sanctuary(location) -> bool:
    if location is None:
        return True
    if getattr(location.db, "is_sanctuary", False):
        return True
    key = str(getattr(location, "key", "") or "").lower()
    return any(word in key for word in ("valenholm", "square", "plaza", "tavern", "guildhall", "sanctuary", "limbo"))


def _resolve_item_key(query: str) -> Optional[str]:
    keys = IR.all_item_keys()
    if not query:
        for preferred in ("antique_tidebreaker_blade", "valenholm_iron_sword", "rusty_shortsword"):
            if preferred in keys:
                return preferred
        return keys[0] if keys else None
    q = query.strip().lower().replace(" ", "_")
    if q in keys:
        return q
    for k in keys:
        if q in k.lower():
            return k
    q_plain = query.strip().lower()
    for k in keys:
        item = IR.get_item(k)
        if q_plain in str(item.get("name", "")).lower():
            return k
    return None


def _build_monster_state_for_target(caller, query: str) -> V4.MonsterAssessmentState:
    q = (query or "").strip().lower()
    # 1. Check live room objects first.
    if caller.location is not None and q:
        for obj in caller.location.contents:
            if obj == caller:
                continue
            if q in str(obj.key).lower():
                lvl = int(getattr(obj.db, "level", 5) or 5)
                max_hp = int(getattr(obj.db, "max_hp", 120 + lvl * 20) or 120)
                hp = int(getattr(obj.db, "hp", max_hp) or max_hp)
                return V4.MonsterAssessmentState(
                    name=str(obj.key),
                    level=lvl,
                    hp=hp,
                    max_hp=max_hp,
                    aggression=str(getattr(obj.db, "aggression", "territorial") or "territorial"),
                    weakness_clue="Watch its stance when it shifts weight.",
                    armor_gap="exposed ribs between plates",
                    physical_weak_spot="left flank",
                    dominant_element=str(getattr(obj.db, "element", "physical") or "physical"),
                    active_wards=list(getattr(obj.db, "wards", []) or []),
                    live_resistances={"fire": 0.15, "frost": 0.05, "physical": 0.10},
                    live_weaknesses={"storm": 0.25},
                    next_telegraphed_intent="heavy_cleave",
                )

    # 2. Check Boss Roster by key or name.
    if q:
        for bkey, boss in BR.BOSS_ROSTER.items():
            if q in bkey.lower() or q in str(boss.get("name", "")).lower():
                lvl = int(boss.get("level", 25))
                hp = int(boss.get("hp", 1000))
                return V4.MonsterAssessmentState(
                    name=str(boss.get("name", bkey)),
                    level=lvl,
                    hp=hp,
                    max_hp=hp,
                    aggression="hostile",
                    weakness_clue="Telegraphs its heavy strike 6 seconds before impact.",
                    armor_gap="under the shoulder guard",
                    physical_weak_spot="back knee joint",
                    dominant_element=str(boss.get("family", "shadow")),
                    active_wards=[str(boss.get("tier", "boss")) + " ward"],
                    live_resistances={"fire": 0.20, "shadow": 0.30},
                    live_weaknesses={"radiant": 0.25, "storm": 0.15},
                    next_telegraphed_intent=str((boss.get("telegraphs") or ["sweeping_slam"])[0]),
                )

    # 3. Default training beast so assess always gives clean playable feedback.
    return V4.MonsterAssessmentState(
        name=query.strip().title() if q else "Tide-Stalker Crab",
        level=max(1, _caller_level(caller) + 1),
        hp=185,
        max_hp=240,
        aggression="territorial",
        weakness_clue="Its shell parts along the belly when it raises its pincers.",
        armor_gap="soft seam under the carapace",
        physical_weak_spot="hinge of the right claw",
        dominant_element="water",
        active_wards=["brine shell"],
        live_resistances={"frost": 0.20, "water": 0.35},
        live_weaknesses={"storm": 0.30, "fire": 0.10},
        next_telegraphed_intent="pincer_crush",
    )


class CmdAssess(Command):
    """Layered Monster Assessment.

    Usage:
      assess [target]

    Tanks and fighters read threat and coarse health. Scouts and arcane guilds
    see armor gaps or wards. Only Psychics read exact HP and live fluid
    resistances.
    """

    key = "assess"
    aliases = ["scan", "eval"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        guild = _caller_guild(caller)
        level = _caller_level(caller)
        mstate = _build_monster_state_for_target(caller, self.args.strip())
        res = V4.assess_monster(guild, mstate, viewer_level=level)

        lines = [
            RULE,
            f"Monster Assessment: {res['monster_name']}  (Tier: {res['tier'].upper()}, Guild: {guild})",
            LINE,
            f"  Threat:      {res['threat']}",
            f"  Aggression:  {res['aggression']}",
            f"  Condition:   {res['health_band']}",
            f"  Clue:        {res['weakness_clue']}",
        ]
        if "armor_gap" in res:
            lines.append(f"  Armor gap:   {res['armor_gap']} (weak spot: {res['physical_weak_spot']})")
            lines.append(f"  Adaptation:  {res['behavioural_adaptation']}")
        if "dominant_element" in res:
            wards = ", ".join(res.get("active_wards") or ["none"])
            lines.append(f"  Element:     {res['dominant_element']}  |  Wards: {wards}")
        if res["tier"] == "psychic":
            resists = ", ".join(f"{k} {int(v * 100)}%" for k, v in res["live_resistances"].items()) or "none"
            weaks = ", ".join(f"{k} +{int(v * 100)}%" for k, v in res["live_weaknesses"].items()) or "none"
            lines.append(LINE)
            lines.append(f"  Exact HP:    {res['exact_hp']} / {res['exact_max_hp']}")
            lines.append(f"  Resists:     {resists}")
            lines.append(f"  Weaknesses:  {weaks}")
            lines.append(f"  Next intent: {res['next_telegraphed_intent'] or 'steady attack'}")
        else:
            lines.append("  (Exact HP and live fluid resistances require Psychic mastery.)")
        lines.append(RULE)
        caller.msg("\n".join(lines))


class CmdRange(Command):
    """Show your current 3-band combat distance (CLOSE, MID, FAR).

    Usage:
      range [foe_name]
    """

    key = "range"
    aliases = ["distance"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        dist = _get_distance(caller)
        if self.args.strip():
            dist.foe_name = self.args.strip()
            _save_distance(caller, dist)
        steady_note = "Your footing is steady." if dist.steady else "Your footing is mobile."
        caller.msg(
            f"{CD.describe_band(dist.band)} Foe: {dist.foe_name}. {steady_note} "
            "Use 'advance', 'stepback', or 'hold' to control distance."
        )


class CmdAdvance(Command):
    """Step one combat range band closer to your foe (or advance level at Achman).

    Usage:
      advance
      advance guild
    """

    key = "advance"
    aliases = ["levelup", "level up"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        arg = self.args.strip().lower()
        # Preserve Playground Achman / Guild Masters Hall level advancement.
        try:
            from world import playground as PG
            from commands.playground import CmdAdvance as PlaygroundAdvance

            if arg in ("guild", "order", "rank", "class", "level") or (
                arg == "" and (PG.is_in_achman_room(caller) or PG.is_in_guild_masters_hall(caller))
            ):
                pg_cmd = PlaygroundAdvance()
                pg_cmd.caller = caller
                pg_cmd.args = self.args
                pg_cmd.func()
                return
        except Exception:
            pass

        dist = _get_distance(caller)
        msg = CD.advance(dist)
        _save_distance(caller, dist)
        caller.msg(f"{msg} [{dist.band.value.upper()}]")


class CmdStepback(Command):
    """Step one combat range band farther from your foe.

    Usage:
      stepback
    """

    key = "stepback"
    aliases = ["retreat_band", "backstep"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        dist = _get_distance(caller)
        msg = CD.stepback(dist)
        _save_distance(caller, dist)
        caller.msg(f"{msg} [{dist.band.value.upper()}]")


class CmdHold(Command):
    """Plant your feet in your current combat range band.

    Usage:
      hold
    """

    key = "hold"
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        dist = _get_distance(caller)
        msg = CD.hold(dist)
        _save_distance(caller, dist)
        caller.msg(f"{msg} [{dist.band.value.upper()}]")


class CmdCastStop(Command):
    """Snap out of an imminent volatile misfire or Berserker target-slip.

    Usage:
      cs
      cast stop
      cs drill [misfire|berserker]
    """

    key = "cs"
    aliases = ["caststop", "cast stop"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        arg = self.args.strip().lower()
        if arg.startswith("drill"):
            parts = arg.split()
            kind = "berserker_slip" if len(parts) > 1 and "berserk" in parts[1] else "misfire"
            target = "Healer Mira" if kind == "berserker_slip" else None
            hazard = CD.trigger_imminent_hazard(
                caller,
                kind=kind,
                unintended_target=target,
                now=time.time(),
                window_seconds=10.0,
            )
            caller.msg(hazard.warning)
            return

        state = _get_volatile_state(caller)
        res = CD.cast_stop(caller, now=time.time(), resource_state=state)
        if res.get("aborted"):
            _save_volatile_state(caller, state)
        caller.msg(f"[{res['outcome']}] {res['message']}")


class CmdVolatile(Command):
    """Toggle Stable vs. Volatile loadout and inspect room danger.

    Usage:
      volatile [on|off|status]
    """

    key = "volatile"
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        arg = self.args.strip().lower()
        if arg in ("on", "volatile", "enable"):
            caller.db.v4_combat_style = CD.CombatStyle.VOLATILE.value
        elif arg in ("off", "stable", "disable"):
            caller.db.v4_combat_style = CD.CombatStyle.STABLE.value

        style = CD.normalize_style(getattr(caller.db, "v4_combat_style", CD.CombatStyle.STABLE.value))
        state = _get_volatile_state(caller)
        is_sanc = _room_is_sanctuary(caller.location)
        warn = (
            CD.format_volatile_room_warning(caller.key, state.spec.label, is_sanctuary=is_sanc)
            if style == CD.CombatStyle.VOLATILE
            else ""
        )
        status_note = "DROPPED" if state.dropped_out else ("FLICKERING" if state.flickering else "CHARGED")
        room_note = "Safe town sanctuary (volatile casts blocked)." if is_sanc else "Combat room (misfires can splash anyone in the room)."

        lines = [
            RULE,
            f"Combat Loadout: {style.value}  |  Resource: {state.spec.label} ({state.charge:.0f}% {status_note})",
            f"Room Safety:    {room_note}",
        ]
        if warn:
            lines.append(LINE)
            lines.append(warn)
        lines.append("Commands: volatile on|off, channel_void, stabilize_crystal, cs")
        lines.append(RULE)
        caller.msg("\n".join(lines))


class CmdChannelVoid(Command):
    """Channel mana into your unstable Void Charge.

    Usage:
      channel_void
    """

    key = "channel_void"
    aliases = ["channelvoid"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        state = _get_volatile_state(caller)
        res = CD.channel_void(state)
        _save_volatile_state(caller, state)
        caller.msg(f"{res['message']} (Charge: {state.charge:.0f}%)")


class CmdStabilizeCrystal(Command):
    """Stabilize your Focus Crystal before it drops out.

    Usage:
      stabilize_crystal
    """

    key = "stabilize_crystal"
    aliases = ["stabilize"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        state = _get_volatile_state(caller)
        res = CD.stabilize_crystal(state)
        _save_volatile_state(caller, state)
        caller.msg(f"{res['message']} (Charge: {state.charge:.0f}%)")


class CmdRollItem(Command):
    """Roll a live Diablo II stat instance from HOLM's 2,526-item catalog.

    Usage:
      rollitem [item_key or name]
    """

    key = "rollitem"
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        caller = self.caller
        key = _resolve_item_key(self.args.strip())
        if not key:
            caller.msg(f"No item matching '{self.args.strip()}' found in the 2,526-item catalog.")
            return
        inst = IR.roll_item_instance(key)
        caller.db.v4_last_rolled_item = inst
        caller.msg(IR.format_rolled_item_look(inst, show_ranges=False))


class CmdAppraise(Command):
    """Sage-appraise an item showing variance band and min/default/max stat ranges.

    Usage:
      appraise [item_key or name]
    """

    key = "appraise"
    aliases = ["sage"]
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        caller = self.caller
        query = self.args.strip()
        if not query and isinstance(getattr(caller.db, "v4_last_rolled_item", None), dict):
            inst = caller.db.v4_last_rolled_item
        else:
            key = _resolve_item_key(query)
            if not key:
                caller.msg(f"No item matching '{query}' found in the 2,526-item catalog.")
                return
            inst = IR.roll_item_instance(key)
            caller.db.v4_last_rolled_item = inst
        caller.msg(IR.format_rolled_item_look(inst, show_ranges=True))


class CmdBosses(Command):
    """Browse HOLM's 255 bosses (Levels 10 to 1,000 across 7 tiers).

    Usage:
      bosses
      bosses <tier>
      bosses <level>
    """

    key = "bosses"
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        caller = self.caller
        arg = self.args.strip().lower()
        lines = [RULE]

        if not arg:
            lines.append(f"HOLM Boss Roster: {len(BR.BOSS_ROSTER)} Unique Bosses (Levels 10 to 1,000)")
            lines.append(LINE)
            for tier in BR.BOSS_TIERS:
                tb = BR.bosses_by_tier(tier)
                if tb:
                    lo = min(b["level"] for b in tb)
                    hi = max(b["level"] for b in tb)
                    sample = tb[0]["name"]
                    lines.append(f"  {tier:<15} {len(tb):>3} bosses  (Lv {lo:>3} to {hi:<4})  e.g. {sample}")
            lines.append(LINE)
            lines.append("Try: bosses apex | bosses champion_pack | bosses 50 | champions 25")
            lines.append(RULE)
            caller.msg("\n".join(lines))
            return

        if arg.isdigit():
            lvl = int(arg)
            matches = BR.bosses_by_level_range(max(1, lvl - 15), min(1000, lvl + 15))
            lines.append(f"Bosses near Level {lvl} ({len(matches)} matches, showing up to 10)")
        else:
            matches = [b for b in BR.BOSS_ROSTER.values() if arg in str(b.get("tier", "")).lower() or arg in str(b.get("name", "")).lower()]
            lines.append(f"Bosses matching '{arg}' ({len(matches)} matches, showing up to 10)")

        lines.append(LINE)
        if not matches:
            lines.append("  No bosses matched. Tiers: " + ", ".join(BR.BOSS_TIERS))
        else:
            for b in matches[:10]:
                drops = len(BR.drops_for_boss(b["key"]))
                lines.append(f"  Lv {b['level']:>4} | {b['name']} [{b['tier']}] ({drops} mapped drops)")
        lines.append(RULE)
        caller.msg("\n".join(lines))


class CmdChampions(Command):
    """Preview a Diablo II-style Champion Pack (2 to 5 Champions, 3x to 4x XP).

    Usage:
      champions [level]
    """

    key = "champions"
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        caller = self.caller
        arg = self.args.strip()
        lvl = int(arg) if arg.isdigit() else max(10, _caller_level(caller))
        pack = BR.spawn_champion_pack("crypt_stalker", lvl)
        lines = [
            RULE,
            f"Diablo II Champion Pack: {pack['archetype']} ({pack['pack_size']} Champions, Lv {pack['level']})",
            f"Rewards: {pack['xp_multiplier']}x XP  |  {pack['coin_multiplier']}x Coin  |  {pack['drop_rate_multiplier']}x Drops",
            LINE,
        ]
        for m in pack["members"]:
            lines.append(f"  * {m['name']}  (HP {m['hp']}, Dmg {m['min_dmg']} to {m['max_dmg']}, Trait: {m['trait']})")
        lines.append(RULE)
        caller.msg("\n".join(lines))


class CmdDungeons(Command):
    """Browse HOLM's 4 flagship multi-floor mega-dungeons (416 rooms).

    Usage:
      dungeons
      dungeons <id>
    """

    key = "dungeons"
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        caller = self.caller
        arg = self.args.strip().lower()
        lines = [RULE]

        if arg:
            match = None
            for did, d in DF.FLAGSHIP_DUNGEONS.items():
                if arg in did.lower() or arg in d["name"].lower():
                    match = d
                    break
            if not match:
                caller.msg("Unknown dungeon. IDs: " + ", ".join(DF.FLAGSHIP_DUNGEONS.keys()))
                return
            elevs = [r.get("elevation_m", 0) for r in match["rooms"].values()]
            gimmick = match["localized_gimmick"]
            boss = match["anchor_boss"]
            lines.append(f"{match['name']}  (Levels {match['level_band']}, {match['floors']} floors)")
            lines.append(LINE)
            lines.append(f"  ID:          {match['id']}")
            lines.append(f"  Rooms:       {len(match['rooms'])}  |  Elevation: {min(elevs)} m to {max(elevs)} m")
            lines.append(f"  Gimmick:     {gimmick['name']} ({gimmick['scope']})")
            lines.append(f"  Summary:     {gimmick['summary']}")
            lines.append(f"  Counterplay: {gimmick['counterplay']}")
            lines.append(f"  Anchor Boss: {boss['name']} (Lv {boss['level']}, {boss['telegraph_seconds']}s telegraph)")
            lines.append(f"  Hidden TPs:  {len(match['hidden_tp_rooms'])} chambers  |  Puzzles: {len(match['puzzles'])}")
            lines.append(RULE)
            caller.msg("\n".join(lines))
            return

        total_rooms = sum(len(d["rooms"]) for d in DF.FLAGSHIP_DUNGEONS.values())
        lines.append(f"Flagship Mega-Dungeons ({len(DF.FLAGSHIP_DUNGEONS)} dungeons, {total_rooms} handcrafted rooms)")
        lines.append(LINE)
        for did, d in DF.FLAGSHIP_DUNGEONS.items():
            lines.append(
                f"  {did:<22} Lv {d['level_band']:<9} {d['floors']}F / {len(d['rooms'])} rooms  "
                f"Gimmick: {d['localized_gimmick']['name']}"
            )
        lines.append(LINE)
        lines.append("Inspect one with: dungeons <id>  (e.g. dungeons cloud_spire)")
        lines.append(RULE)
        caller.msg("\n".join(lines))


class CmdLastNight(Command):
    """Inspect The Last Night climbing flood, elevation survival, and Summit Bonfire.

    Usage:
      lastnight [elevation_m]
    """

    key = "lastnight"
    aliases = ["flood", "bonfire"]
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        caller = self.caller
        arg = self.args.strip()
        reboot_num = int(getattr(caller.db, "v4_reboot_number", 1) or 1)
        sched = LN.get_submersion_schedule(reboot_num)
        chapter = LN.get_weekly_chapter(48.0)

        if arg:
            try:
                elev = float(arg)
            except ValueError:
                elev = 12.0
        else:
            elev = float(getattr(caller.location.db, "elevation_m", 12.0) or 12.0) if caller.location else 12.0

        tier = LN.classify_elevation_tier(elev)
        bonfire_status = (
            "DRY SUMMIT: Above the 36 m crest! Summit Bonfire deeds stay dry."
            if elev >= LN.SUMMIT_MIN_ELEVATION_M
            else f"FLOOD RISK: Climb to at least {LN.SUMMIT_MIN_ELEVATION_M:.0f} m before wave 5 (45 m)."
        )
        lines = [
            RULE,
            f"The Last Night  |  Reboot #{sched['reboot_number']}  |  Chapter: {chapter['name']}",
            LINE,
            f"  Last Night Start: {sched['last_night_start_utc']}  ->  Submersion: {sched['submersion_utc']}",
            f"  Flood Climb:      {LN.MAX_WAVES} waves, +{LN.WAVE_RISE_M:.0f} m every {LN.WAVE_INTERVAL_MINUTES:.0f} min (15 min total)",
            f"  Your Elevation:   {elev:.1f} m  ({tier['label']})",
            f"  Summit Bonfire:   {bonfire_status}",
            RULE,
        ]
        caller.msg("\n".join(lines))


class CmdGuildKit(Command):
    """Inspect a guild's Stable (predictable) vs. Volatile (upkeep) ability kit.

    Usage:
      guildkit [guild]
    """

    key = "guildkit"
    aliases = ["kit"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        arg = self.args.strip().lower()
        if not arg:
            lines = [
                RULE,
                "HOLM Guild Ability Kits (Stable ~50% idle vs. Volatile 100% active peak)",
                LINE,
            ]
            for g in V4.CORE_KIT_GUILDS:
                kit = V4.guild_ability_kit(g)
                stable = [a.key for a in kit if a.archetype == V4.AbilityArchetype.PREDICTABLE]
                vol = [a.key for a in kit if a.archetype == V4.AbilityArchetype.VOLATILE_UPKEEP]
                lines.append(f"  {g:<16} Stable: {', '.join(stable):<24} Volatile: {', '.join(vol)}")
            lines.append(LINE)
            lines.append("Inspect one guild with: guildkit <guild>  (e.g. guildkit evoker)")
            lines.append(RULE)
            caller.msg("\n".join(lines))
            return

        if arg not in V4.GUILD_ABILITY_KITS:
            caller.msg("Unknown guild. Available: " + ", ".join(V4.CORE_KIT_GUILDS))
            return

        kit = V4.guild_ability_kit(arg)
        lines = [
            RULE,
            f"Guild Ability Kit: {arg.replace('_', ' ').title()}",
            LINE,
        ]
        for ab in kit:
            tag = "STABLE" if ab.archetype == V4.AbilityArchetype.PREDICTABLE else "VOLATILE"
            lines.append(f"  [{tag:<8}] {ab.key:<22} ({ab.cost:.0f} {ab.resource})  {ab.summary}")
        lines.append(RULE)
        caller.msg("\n".join(lines))


def v4_commands() -> List[Command]:
    """Return all Wave 4 command instances for CharacterCmdSet."""
    return [
        CmdAssess(),
        CmdRange(),
        CmdAdvance(),
        CmdStepback(),
        CmdHold(),
        CmdCastStop(),
        CmdVolatile(),
        CmdChannelVoid(),
        CmdStabilizeCrystal(),
        CmdRollItem(),
        CmdAppraise(),
        CmdBosses(),
        CmdChampions(),
        CmdDungeons(),
        CmdLastNight(),
        CmdGuildKit(),
    ]
