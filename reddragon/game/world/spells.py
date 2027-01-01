"""
Spellcasting for HOLM across all fifteen guilds and special spell origins.

Every spell is registered from world.guilds.ABILITIES (kind == "spell"),
supporting single-target attacks, room-wide AoE blasts, life-draining spells,
healing, protective wards, light, and restorative buffs.

Spell points (SP) scale gently with level, return slowly while out of combat,
and are fully restored when a fallen adventurer wakes in the guild.
"""

import random
import time

from world import guilds as G
from world import chant_data

BASE_MAX_SP = 40
SP_PER_LEVEL = 6
SP_REGEN_FRACTION = 0.10
SP_REGEN_MIN = 2
# Standing out of combat: about 12% of the SP pool per 25 s tick, so a full
# bar takes roughly 3 to 4 minutes. Resting or meditating is 4x this (about 75 s).
SP_STAND_REGEN_FRACTION = 0.12
ARCANE_LIGHT_SECONDS = 10 * 60
ARCANE_LIGHT_BONUS = 1
SANCTIFY_SECONDS = 5 * 60


def _build_spells():
    out = {}
    order = []
    for key in G.ALL_ABILITY_ORDER:
        ab = G.ALL_ABILITIES[key]
        if ab["kind"] != "spell":
            continue
        out[key] = {
            "name": key,
            "aliases": list(ab.get("aliases", [])),
            "cost": int(ab.get("cost", 6)),
            "kind": ab.get("style", "attack"),
            "low": int(ab.get("low", 8)),
            "high": int(ab.get("high", 14)),
            "chant": chant_data.words(key),
            "flourish": ab.get("flourish", "Arcane power gathers around your hands!"),
            "origin": ab.get("origin", "main"),
            "element": ab.get("element", ""),
            "desc": ab["desc"],
            "instant": bool(ab.get("instant", False)),
            "outdoors_only": bool(ab.get("outdoors_only", False)),
        }
        order.append(key)
    return out, order


SPELLS, SPELL_ORDER = _build_spells()


# ------------------------------------------------------------ spell points
SP_DEEP_POOL_FROM = 12   # party zones (Gossamer Swamp) start around level 15 to 18
SP_DEEP_POOL_PER_LEVEL = 8


def max_sp_for_level(level):
    lvl = int(level)
    pool = BASE_MAX_SP + SP_PER_LEVEL * (lvl - 1)
    # Sebastian 30 Dec: party-zone mobs take 4 to 5 nukes, so casters get a
    # deeper pool from level 13 on and can still burst about 2 of them.
    if lvl > SP_DEEP_POOL_FROM:
        pool += SP_DEEP_POOL_PER_LEVEL * (lvl - SP_DEEP_POOL_FROM)
    return pool


def ensure_sp(char):
    from world.combat import ensure_player_stats

    ensure_player_stats(char)
    level = int(char.db.level or 1)
    base_sp = max_sp_for_level(level)
    try:
        from world import stat_engine

        expected = stat_engine.max_sp(char, base_sp)
    except Exception:
        expected = base_sp
    if char.db.max_sp is None or int(char.db.max_sp) < expected:
        char.db.max_sp = expected
    _sync_wis_sp(char)
    if char.db.sp is None:
        char.db.sp = int(char.db.max_sp)
    if int(char.db.sp) > int(char.db.max_sp):
        char.db.sp = int(char.db.max_sp)


def _sync_wis_sp(char):
    """Move an existing race SP bonus onto the WIS/INT stat_engine formula, once per change."""
    try:
        from world import races, stat_engine

        stored = char.attributes.get("race_sp_bonus")
        if stored is None or races.is_unchosen(char):
            return
        base_sp = max_sp_for_level(int(char.db.level or 1))
        want = stat_engine.max_sp(char, base_sp) - base_sp
        stored = int(stored)
        if want == stored:
            return
        char.db.max_sp = max(5, int(char.db.max_sp) - stored + want)
        char.db.race_sp_bonus = want
    except Exception:
        pass


def restore_sp(char):
    ensure_sp(char)
    char.db.sp = int(char.db.max_sp)


def regen_sp_tick():
    """Passive SP regeneration for every player out of combat (one tick)."""
    from world import combat

    now = time.time()
    for obj in combat.ObjectDB_players():
        try:
            regen_sp_one(obj, now)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()


def regen_sp_one(obj, now=None):
    """Apply one SP regen tick to one player. Returns the SP actually regained."""
    from world import combat

    now = time.time() if now is None else now
    if obj.db.max_hp is None:
        return 0
    if combat.in_combat(obj):
        return 0
    last = obj.ndb.last_combat_time
    if last and now - last < combat.ROUND_SECONDS:
        return 0
    ensure_sp(obj)
    sp, mx = int(obj.db.sp), int(obj.db.max_sp)
    if sp >= mx:
        return 0
    try:
        from world import stat_engine

        amount = stat_engine.sp_regen_amount(obj)
    except Exception:
        amount = max(SP_REGEN_MIN, int(round(mx * SP_REGEN_FRACTION)))
    try:
        from world import campfire
        mult = campfire.regen_multiplier(obj)
        if mult > 1.0:
            amount = max(1, int(round(amount * mult)))
    except Exception:
        pass
    try:
        from world import extreme_classes

        amount += int(extreme_classes.mist_innate_sp_regen_tick(obj) or 0)
    except Exception:
        pass
    amount = max(1, int(round(amount * sp_posture_mult(obj))))
    obj.db.sp = min(mx, sp + amount)
    return int(obj.db.sp) - sp


# Sebastian 30 Dec: resting or meditating refills a caster's spell points in
# roughly a minute. Standing still is slower, and combat gives no SP back.
SP_REST_REGEN_MULT = 4.0
SP_REST_POSTURES = ("sitting", "resting", "meditating")


def is_sp_resting(obj):
    posture = str(getattr(getattr(obj, "db", None), "posture", "") or "").strip().lower()
    return posture in SP_REST_POSTURES


def sp_posture_mult(obj):
    """SP regen multiplier from posture: resting, sitting or meditating."""
    return SP_REST_REGEN_MULT if is_sp_resting(obj) else 1.0


def regen_combat_gear_sp(obj):
    """Channel active in-combat SP regeneration from worn SP-regen gear (1 combat round).

    Naked or non-SPR-geared characters receive 0 SP in combat, preserving the
    leveling SP bottleneck. Top-slot BiS SP-regen gear channels SP each round
    so maxed sustained casters can chain spells without tapping out.
    """
    if obj is None or not hasattr(obj, "db") or obj.db.max_hp is None:
        return 0
    try:
        from world import extreme_classes

        if extreme_classes.gear_bonuses_blocked(obj):
            gain = int(extreme_classes.mist_innate_sp_regen_per_round(obj) or 0)
        else:
            from world import gear_sets_bis

            gain = int(gear_sets_bis.equipped_combat_sp_regen_per_round(obj) or 0)
    except Exception:
        gain = 0
    if gain <= 0:
        return 0
    ensure_sp(obj)
    sp, mx = int(obj.db.sp or 0), int(obj.db.max_sp or 0)
    if sp >= mx:
        return 0
    obj.db.sp = min(mx, sp + gain)
    return int(obj.db.sp) - sp


# ------------------------------------------------------------ arcane light
def light_active(char):
    until = char.attributes.get("arcane_light_until")
    if not until:
        return False
    if time.time() >= float(until):
        char.attributes.remove("arcane_light_until")
        return False
    return True


def light_minutes_left(char):
    if not light_active(char):
        return 0
    return max(1, int(round((float(char.attributes.get("arcane_light_until")) - time.time()) / 60.0)))


def light_bonus(char):
    return ARCANE_LIGHT_BONUS if light_active(char) else 0


# ------------------------------------------------------------ listing & lookup
def known_spells(char):
    from world import prestige

    avail = prestige.available(char)
    return [k for k in SPELL_ORDER if k in avail]


def spell_list_text(char):
    """Mobile-first <= 36-col list of SPELLS ONLY (no skills)."""
    from world import prestige

    ensure_sp(char)
    prestige.ensure(char)
    cls = prestige.char_class(char)
    gl = max(1, int(getattr(char.db, "guild_level", 1) or 1)) if cls != "Adventurer" else 0
    rule = "-" * 36
    if gl:
        hdr = "|wSpells|n (%s GL %d)" % (cls, gl)
    else:
        hdr = "|wSpells|n (%s)" % cls
    lines = [hdr[:44], rule, "%-22s %4s %8s" % ("Spell", "SP", "Mastery"), rule]
    known = known_spells(char)
    legs = set(prestige.legacies(char))
    if known:
        for key in known:
            spec = SPELLS[key]
            sp_cost = prestige.spell_cost(char, key, spec["cost"])
            pct = prestige.mastery(char, key)
            tag = "%d%%*" % pct if key in legs else "%d%%" % pct
            lines.append("%-22s %4d %8s" % (spec["name"][:22], sp_cost, tag))
    else:
        lines.append("No spells unlocked yet.")
    lines.append(rule)
    lines.append("SP: %d/%d  Cast: cast <spell>" % (int(char.db.sp), int(char.db.max_sp)))
    if light_active(char):
        lines.append("Active: arcane light (%dm)" % light_minutes_left(char))
    if prestige.sanctify_active(char):
        lines.append("Active: ward (-%d%% dmg)" % int(round(prestige.sanctify_reduction(char) * 100)))
    return "\n".join(lines)


spells_text = spell_list_text


def _strip_target_prep(text):
    t = (text or "").strip()
    low = t.lower()
    for prep in ("at ", "on ", "with "):
        if low.startswith(prep):
            return t[len(prep):].strip()
    return t


def _split_quoted_cast(raw):
    """If raw starts with a quoted spell name, return (quoted_name, rest_text)."""
    s = (raw or "").strip()
    if s.lower().startswith("spell "):
        s = s[6:].strip()
    if len(s) >= 2 and s[0] in ("'", '"'):
        q = s[0]
        end = s.find(q, 1)
        if end > 1:
            return s[1:end].strip(), s[end + 1:].strip()
    return None, s


def _match_spell_candidate(cand):
    """Resolve a lowercase candidate string against SPELLS (key, display name, aliases)."""
    c = (cand or "").strip().lower().replace("_", " ")
    if not c:
        return None
    if c in SPELLS:
        return c
    if c in G.ABILITY_ALIASES and G.ABILITY_ALIASES[c] in SPELLS:
        return G.ABILITY_ALIASES[c]
    for key, spec in SPELLS.items():
        if str(spec.get("name", "")).strip().lower() == c:
            return key
        if c in (spec.get("aliases") or ()):
            return key
    return None


def find_spell(words):
    """Match the longest spell name, display name, or alias at the front of words."""
    if not words:
        return None, words
    best = None
    max_n = min(6, len(words))
    for n in range(max_n, 0, -1):
        cand = " ".join(words[:n]).lower()
        hit = _match_spell_candidate(cand)
        if hit is not None:
            best = (hit, n)
            break
    if best is None:
        first = words[0].lower().replace("_", " ")
        hits = [k for k in SPELL_ORDER if k.startswith(first)]
        if len(hits) == 1:
            return hits[0], words[1:]
        return None, words
    return best[0], words[best[1]:]


def parse_cast_invocation(raw):
    """Shared cast parser for 'cast X', 'cast X Y', 'cast X at Y', 'cast X on Y', and quoted names.

    Returns (source, key, target_text) where source is 'dawnweaver', 'spells', or None.
    """
    raw = (raw or "").strip()
    if not raw:
        return None, None, ""
    quoted, rest_after_q = _split_quoted_cast(raw)

    dw_defs = {}
    dw_groups = {}
    try:
        from world import dawnweaver as _dw
        _dw.register()
        dw_defs = _dw.SPELL_DEFS
        dw_groups = _dw.GROUP_ALIASES
    except Exception:
        pass

    def _match_dw(cand):
        c = (cand or "").strip().lower().replace("_", " ")
        if not c:
            return None
        if c in dw_defs or c in dw_groups or c in ("tune shield", "guild shield"):
            return c
        if c in G.ABILITY_ALIASES:
            mapped = G.ABILITY_ALIASES[c]
            if mapped in dw_defs or mapped in dw_groups:
                return mapped
        return None

    if quoted is not None:
        target = _strip_target_prep(rest_after_q)
        dk = _match_dw(quoted)
        if dk is not None:
            return "dawnweaver", dk, target
        sk = _match_spell_candidate(quoted)
        if sk is not None:
            return "spells", sk, target
        return None, None, target

    s = rest_after_q
    words = s.split()
    if not words:
        return None, None, ""

    # Try longest match across both Dawnweaver and world.spells so multi-word
    # spells always beat shorter prefixes regardless of 'at'/'on'.
    best_dw = None
    best_sp = None
    max_n = min(6, len(words))
    for n in range(max_n, 0, -1):
        cand = " ".join(words[:n])
        if best_dw is None:
            dk = _match_dw(cand)
            if dk is not None:
                best_dw = (dk, n)
        if best_sp is None:
            sk = _match_spell_candidate(cand)
            if sk is not None:
                best_sp = (sk, n)
        if best_dw and best_sp:
            break

    if best_dw and (best_sp is None or best_dw[1] >= best_sp[1]):
        return "dawnweaver", best_dw[0], _strip_target_prep(" ".join(words[best_dw[1]:]))
    if best_sp:
        return "spells", best_sp[0], _strip_target_prep(" ".join(words[best_sp[1]:]))

    # Unique prefix fallback for single-word abbreviations
    first = words[0].lower().replace("_", " ")
    hits = [k for k in SPELL_ORDER if k.startswith(first)]
    if len(hits) == 1:
        return "spells", hits[0], _strip_target_prep(" ".join(words[1:]))
    return None, None, _strip_target_prep(" ".join(words[1:]))


# ------------------------------------------------------------ casting
def _room_monsters(char):
    from world import combat

    if not char.location:
        return []
    return [o for o in char.location.contents if combat.is_monster(o)]


FOCUSED_MIND_LINE = "You feel the true power of a focused mind!"

# Vivid release lines in the Islands of Myth spirit. Fire wave uses the
# canonical line from Sebastian's screenshot.
RELEASE_LINES = {
    "fire wave": "You unleash a terrible wave of fire energy!",
}

# Deadpan lines for an area spell cast with no hostile targets in the room.
EMPTY_AOE_LINES = (
    "You look a bit like a fool as you unleash your area spell against no one in particular.",
    "Your spell roars across the empty room and impresses nobody.",
    "The blast scorches the floor. The floor does not seem to mind.",
    "You devastate the air in front of you. The air recovers quickly.",
    "Nothing here was hostile, so nothing here is hurt. Well cast, in a way.",
    "Your magic sweeps the room and finds only dust to punish.",
    "A fine display of power, witnessed by no one worth mentioning.",
    "You blast the empty room with great conviction and no results.",
    "The spell hits nothing, which is exactly what was standing there.",
    "Somewhere, a very small beetle is glad it stayed home.",
    "You finish your casting and wait for applause. None comes.",
    "The room is now slightly warmer and completely unimpressed.",
    "Your area spell claims a decisive victory over an empty patch of ground.",
    "No enemies fall, mostly because no enemies were here.",
    "You look around for casualties. There are none, and no witnesses either.",
    "The walls take the full force of your spell without complaint.",
    "A bold attack on an empty room. The room survives.",
    "Your spell echoes off the walls and fades, having harmed nothing.",
    "You have shown this room who is in charge. It remains unmoved.",
    "All that chanting, and the only thing defeated is the silence.",
    "The dust settles. It was the only thing that moved.",
    "You unleash your fury on the empty air and the empty air lets you.",
)


def focused_mind_chance(char, key):
    """Chance of the focused mind proc, rising with spell mastery and intelligence."""
    mastery = 0
    try:
        from world import prestige

        mastery = int(prestige.mastery(char, key) or 0)
    except Exception:
        mastery = 0
    intel = 10
    try:
        from world import races

        intel = int(races.current_stats(char).get("intelligence", 10) or 10)
    except Exception:
        try:
            intel = int((char.db.stats or {}).get("intelligence", 10) or 10)
        except Exception:
            intel = 10
    chance = 0.05 + 0.25 * (mastery / 100.0) + max(0, intel - 10) * 0.002
    return max(0.0, min(0.60, chance))


def release_line(key, spec):
    if key in RELEASE_LINES:
        return RELEASE_LINES[key]
    return spec.get("flourish") or "Arcane power bursts from your hands!"


def empty_aoe_line(rng=None):
    rng = rng or random
    return rng.choice(EMPTY_AOE_LINES)


def _chant(char, words, flourish, key=None, stomp=False, phase=None):
    from world import spell_chant, chant_data

    resolving = spell_chant.resolving(char)
    if stomp:
        pass
    elif resolving is None:
        line = chant_data.line(key)
        if line:
            char.msg(line)
    elif not resolving.get("announced"):
        resolving["announced"] = True
        line = chant_data.line(key)
        if line:
            char.msg(line)
    if phase == "start":
        return
    if key is not None and random.random() < focused_mind_chance(char, key):
        char.msg(FOCUSED_MIND_LINE)
    if stomp:
        char.msg("You lift your boot over the cockroach.")
    else:
        char.msg(flourish)


def _room_tell(char, text):
    if char.location:
        char.location.msg_contents(text, exclude=[char])


def _engage(char, target):
    from world import combat

    if combat.is_monster(target) and not (char.ndb.combat_target is target and combat.in_combat(char)):
        combat.start_combat(char, target, announce=False)
        char.msg("You are now fighting %s." % target.tier_name())


def _damage_line(char, target, amount, spell):
    from world import combat, combat_prose

    s = combat.settings(char)
    if combat_prose.is_stompable_roach(target):
        return combat_prose.format_roach_stomp_hit(target, amount, s)
    from world.combat_display import damage_tier, damage_percent
    pct = ""
    if s.get("percent", True):
        p = damage_percent(amount, target.db.max_hp or 1)
        pct = " (%s%d%%)" % (" " * max(0, 3 - len(str(p))), p)
    tier = damage_tier(amount)
    num = (("[%s%d] " % (" " if tier < 10 else "", tier)) if s.get("number", True) else "")
    if s.get("blocks", True):
        prefix = combat._prefix(amount, int(target.db.max_hp or 1), s, attacker=char, defender=target)
        return "%sYou hit %s with your %s." % (prefix, target.tier_name(), spell)
    return "%sYou hit %s with your %s.%s" % (num, target.tier_name(), spell, pct)


def _spell_damage(char, low, high):
    level = int(char.db.level or 1)
    return random.randint(low + level, high + 2 * level) + light_bonus(char)


# Sebastian 30 Dec caster balance.
AOE_DAMAGE_FRACTION = 0.70      # AoE hits each foe for 70% of a single-target nuke
SINGLE_SAFETY_CAP_MULT = 6.0    # loose ceiling, times the fighter crit cap
AOE_SAFETY_CAP_MULT = 4.0
SAFETY_CAP_FLOOR = 250          # low levels never hit the ceiling on normal casts
BURST_FULL_LEVEL = 10           # burst bonus grows in from level 6 to level 10
BURST_START_LEVEL = 5
BURST_BONUS = 0.15              # +15% offensive spell damage from level 10 on
SUPPORT_OFFENSE_GUILDS = frozenset(("Dawnweaver", "Aegisweaver"))
SUPPORT_OFFENSE_MULT = 0.50     # base support offense vs neutral targets (40 to 55% of Evoker solo)


def is_base_support_guild(char):
    """True when char is in base Dawnweaver or Aegisweaver (support offense scaling)."""
    try:
        from world import guild_spike

        guild = guild_spike.main_guild_of(char)
    except Exception:
        guild = getattr(getattr(char, "db", None), "char_class", None)
    return guild in SUPPORT_OFFENSE_GUILDS


def hybrid_midgame_mult(char):
    """Lift mid-game hybrid offensive spells toward fighter time-to-kill."""
    from world import guild_spike

    guild = guild_spike.main_guild_of(char)
    level = max(1, int(getattr(char.db, "level", 1) or 1))
    if guild == "Shapeshifter":
        # Ramp from level 11 to level 15, where caustic cyclone carries the fight.
        # After wyvern rend unlocks the guild needs less help, so taper by level 20.
        if level <= 10:
            return 1.0
        if level <= 15:
            return 1.0 + 0.42 * (level - 10) / 5.0
        if level < 20:
            return 1.42 - 0.17 * (level - 15) / 5.0
        return 1.25
    if guild in ("Paladin", "Gilded Troupe"):
        full = 1.45 if guild == "Paladin" else 1.80
        frac = max(0.0, min(1.0, (level - 15) / 5.0))
        return 1.0 + (full - 1.0) * frac
    return 1.0


def caster_burst_mult(level):
    """Offensive spell burst bonus. 1.0 up to level 5, full +15% from level 10."""
    lvl = max(1, int(level or 1))
    if lvl <= BURST_START_LEVEL:
        return 1.0
    frac = min(1.0, (lvl - BURST_START_LEVEL) / float(BURST_FULL_LEVEL - BURST_START_LEVEL))
    return 1.0 + BURST_BONUS * frac


def _scaled(char, amount, key):
    from world import prestige
    _effectiveness_base = amount
    _calibration = 1.0

    amount = amount * prestige.spell_power_mult(char, key)
    amount = amount * _celestial_mult(char, key)
    try:
        from world import achievements

        amount = amount * achievements.spell_mult(char)
    except Exception:
        pass
    try:
        from world import stat_engine

        spec = SPELLS.get(key) or {}
        amount = amount * stat_engine.spell_multiplier(char, key, spec.get("kind"))
    except Exception:
        pass
    try:
        from world import monster_grading

        amount = amount * monster_grading.power_spike_mult(char)
    except Exception:
        pass
    try:
        from world import guild_spike

        amount = amount * guild_spike.caster_mult(char)
        try:
            from world import overcap_play

            amount = amount * overcap_play.damage_mult(char, (key,))
        except Exception:
            pass
        spec = SPELLS.get(key) or {}
        skind = spec.get("kind")
        if skind in ("attack", "drain", "aoe"):
            # Sebastian 30 Dec: casters hit much, much harder and kill much
            # faster than fighters. The tight 1.65x / 1.25x crit cap is gone.
            # Spell points are the limiter instead (see SP regen below).
            if skind == "aoe":
                amount = amount * AOE_DAMAGE_FRACTION
            amount = amount * caster_burst_mult(getattr(char.db, "level", 1))
            try:
                from world import caster_niches

                amount = amount * caster_niches.base_damage_mult(char, key)
            except Exception:
                pass
            if is_base_support_guild(char):
                amount = amount * SUPPORT_OFFENSE_MULT
            amount = amount * hybrid_midgame_mult(char)
            try:
                from world import party_buffs as _pb
                amount = amount * _pb.blades_damage_mult(char)
            except Exception:
                pass
            # Necromancer concentration: active minions lower personal spell power.
            try:
                from world import necromancer

                amount = amount * necromancer.spell_power_mult(char)
                if getattr(char.db, "necro_minions", None):
                    from world import heathen_witch_unraveler as _hw, necro_upkeep as _nu

                    if _hw.is_witch_offense(key):
                        amount = amount * (1.0 + _nu.witch_bonus(char))
            except Exception:
                pass
            # Loose safety ceiling only, so a fully buffed top spell cannot
            # one-shot a boss. Normal casts stay well under it.
            mult = AOE_SAFETY_CAP_MULT if skind == "aoe" else SINGLE_SAFETY_CAP_MULT
            cap = max(SAFETY_CAP_FLOOR, int(round(guild_spike.crit_cap(getattr(char.db, "level", 1)) * mult)))
            amount = min(amount, cap)
    except Exception:
        pass
    try:
        _spec = SPELLS.get(key) or {}
        if _spec.get("kind") in ("attack", "drain", "aoe"):
            from world import high_combat
            _calibration = high_combat.ratio(getattr(char.db, "level", 1))
            if _calibration > 1.0:
                amount = amount * _calibration
    except Exception:
        pass
    if (SPELLS.get(key) or {}).get("kind") in ("attack", "drain", "aoe"):
        from world import caster_focus
        _state = char.ndb.holm_focus_cast
        if _state and _state.get("key") == key:
            amount = amount * caster_focus.discharge(char)
        amount = amount * caster_focus.multiplier(char, key)
    _result = max(1, int(round(amount)))
    try:
        import time as _time
        char.ndb.holm_spell_effectiveness = {
            "base": float(_effectiveness_base or 0),
            "calibration": float(_calibration),
            "at": _time.time(),
        }
    except Exception:
        pass
    return _result


# ------------------------------------------------------------ celestial sky (Cosmologist and Druid)
def _celestial_mult(char, key):
    """Sky multiplier for sky-attuned guilds, plus empowerment of phase-gated spells."""
    try:
        from world import celestial

        state = celestial.sky_state()
        bonus, _ = celestial.spell_bonus_for(char, state)
        from world import reboot_meta

        if bonus > 0:
            bonus += reboot_meta.celestial_extra()
        mult = 1.0 + bonus
        if key in celestial.PHASE_GATES:
            extra, _ = celestial.sky_empowers(key, state)
            mult *= extra
        return min(1.08, mult)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return 1.0


def _celestial_note(char, key):
    """Tell a sky-attuned caster how the heavens shaped this spell."""
    try:
        from world import celestial

        state = celestial.sky_state()
        bonus, reasons = celestial.spell_bonus_for(char, state)
        if celestial.char_guild(char) not in celestial.SKY_ATTUNED:
            return
        if bonus > 0:
            who = "Druid" if celestial.char_guild(char) == "Grovekeeper" else "Cosmologist"
            char.msg("|cThe heavens favour you as a %s: +%d%% spell power (%s).|n" % (
                who, int(round(bonus * 100)), ", ".join(r for r in reasons if not r.startswith("Druid attunement"))))
        else:
            char.msg("The sky is quiet, and lends your spell no extra power.")
        if key in celestial.PHASE_GATES:
            extra, text = celestial.sky_empowers(key, state)
            if extra > 1.0:
                char.msg("|Y%s|n" % text)
        from world import achievements

        achievements.on_cast(char, key, bonus if celestial.char_guild(char) in celestial.SKY_ATTUNED else 0)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()


def _celestial_gate(char, key):
    """Return True if a phase-gated spell may be cast under the current sky."""
    try:
        from world import celestial

        if key not in celestial.PHASE_GATES:
            return True
        ok, message = celestial.gate_check(key)
        if not ok:
            char.msg(message)
        return ok
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return True


def spell_damage_type(spell):
    name = (spell or "").lower()
    try:
        from world import mage_guild

        school = mage_guild.SCHOOL_OF.get(name)
        if school and school != "prismatic":
            return {"magical": "arcane", "vacuum": "vacuum"}.get(school, school)
    except Exception:
        pass
    if any(w in name for w in ("fire", "flame", "ember", "scorch", "burn", "inferno")):
        return "fire"
    if any(w in name for w in ("ice", "frost", "cold", "chill", "blizzard")):
        return "cold"
    if any(w in name for w in ("lightning", "spark", "thunder", "storm", "shock")):
        return "lightning"
    if any(w in name for w in ("star", "moon", "lunar", "eclipse", "crimson", "silver")):
        return "lunar"
    if any(w in name for w in ("holy", "smite", "radiant", "dawn", "light", "sanct")):
        return "holy"
    if any(w in name for w in ("blood", "drain", "siphon", "ossuary", "bone", "dusk")):
        return "blood"
    if any(w in name for w in ("poison", "venom", "rot", "plague", "thorn")):
        return "poison"
    return "arcane"


HOLY_UNDEAD_BONUS_SPELLS = (
    "dawn judgment",
    "radiant burst",
    "consecrated wave",
    "arrow of light",
    "hand of balance",
    "solar flare",
)
HOLY_UNDEAD_BONUS_MULT = 1.50


def _flush_effectiveness(char):
    ctx = char.ndb.holm_spell_proc_context if char is not None and hasattr(char, "ndb") else None
    if not ctx or not ctx.get("pending"):
        return
    pending = ctx["pending"]
    ctx["pending"] = None
    from world import caster_focus
    try:
        if caster_focus.show_effectiveness(char):
            total = float(pending["shown"]) + float(ctx["bonus"]) * float(pending["calibration"])
            char.msg("Spell effectiveness: %.2f%%." % (100.0 * total / float(pending["base"])))
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    if not char.ndb.holm_focus_cast:
        caster_focus.practice_insight(char)


def _report_spell_hit(fn):
    import functools

    @functools.wraps(fn)
    def wrapped(char, target, amount, spell):
        previous = char.ndb.holm_spell_proc_context
        ctx = {"target": getattr(target, "pk", None), "pending": None, "bonus": 0}
        char.ndb.holm_spell_proc_context = ctx
        try:
            return fn(char, target, amount, spell)
        finally:
            try:
                _flush_effectiveness(char)
            finally:
                char.ndb.holm_spell_proc_context = previous
    return wrapped


@_report_spell_hit
def _hit(char, target, amount, spell):
    """Apply spell damage. Returns True if the monster died."""
    from world import combat
    from world import monster_grading

    _initial_spell_amount = amount

    if combat.is_monster(target):
        monster_grading.ensure_transition_grade(target)

    try:
        from world import pantheon

        if pantheon.is_invulnerable_avatar(target):
            char.msg(
                "|YYour %s parts harmlessly around %s's immortal radiance! "
                "Use a God-Bane Relic (|wgodbane|Y) to strip its immortality first!|n"
                % (spell, target.tier_name())
            )
            return False
    except Exception:
        pass

    dmg_type = spell_damage_type(spell)
    undead_bonus = False
    if (spell or "").lower() in HOLY_UNDEAD_BONUS_SPELLS:
        try:
            from world import corpse_ecosystem

            if corpse_ecosystem.is_undead_monster(target):
                # Preserve full Dawnweaver anti-undead smiting power despite neutral support scaling.
                mult = HOLY_UNDEAD_BONUS_MULT / SUPPORT_OFFENSE_MULT if is_base_support_guild(char) else HOLY_UNDEAD_BONUS_MULT
                amount = max(1, int(round(amount * mult)))
                undead_bonus = True
        except Exception:
            pass
    try:
        from world import caster_niches

        niche_mult, _matched_tags = caster_niches.target_damage_mult(char, target, spell)
        if niche_mult != 1.0:
            amount = max(1, int(round(amount * niche_mult)))
    except Exception:
        pass
    pb_res_mult = 1.0
    try:
        from world import party_buffs as _pb
        pb_res_mult = float(_pb.resistance_mult(target))
    except Exception:
        pb_res_mult = 1.0
    area_res_pct = 0
    try:
        from world import monster_grading

        mres = monster_grading.area_magic_resist(target) * pb_res_mult
        if mres > 0:
            amount = max(1, int(round(amount * (1.0 - mres))))
            area_res_pct = int(round(mres * 100))
    except Exception:
        pass
    pre_darwin = amount
    amount, res_pct = combat.apply_darwin_resistance(target, amount, dmg_type)
    if res_pct > 0 and pb_res_mult < 1.0:
        eff_res = (res_pct / 100.0) * pb_res_mult
        amount = max(1, int(round(pre_darwin * (1.0 - eff_res))))
        res_pct = int(round(eff_res * 100))
    try:
        from world import heathen_witch_unraveler as _hwu

        _nm = _hwu.incoming_damage_mult(target)
        if _nm > 1.0:
            amount = max(1, int(round(amount * _nm)))
    except Exception:
        pass
    try:
        from world import mage_guild

        mmult = mage_guild.damage_mult(char, target, spell, spell)
        if mmult != 1.0:
            amount = max(1, int(round(amount * mmult)))
    except Exception:
        pass
    from world import openings as _openings
    amount = _openings.apply_spell(char, target, amount)
    if combat.is_monster(target) and amount > 0:
        from world import ashen_martial as _hm
        if _hm.helpless(target):
            amount = max(1, int(round(amount * _hm.HELPLESS_MULT)))
            char.msg("You exploit your helpless foe.")
    if combat.is_monster(target) and amount > 0:
        from world import ashen_martial as _pain
        amount, _pain_line = _pain.numb_damage(char, target, amount)
        if _pain_line:
            char.msg(_pain_line)
    target.db.hp = int(target.db.hp or 0) - amount
    from world import scuffles
    scuffles.record_player_wound(char, target, dmg_type)
    msg = _damage_line(char, target, amount, spell)
    if undead_bonus:
        msg += " Holy light sears the undead!"
    if area_res_pct > 0:
        msg += " (magic resist -%d%%)" % area_res_pct
    if res_pct > 0:
        note = combat.adaptation_notice(
            char, target, dmg_type,
            " |yIts scarred hide has adapted against %s magic! (%d%% resisted)|n" % (dmg_type, res_pct))
        if note:
            msg += note
    char.msg(msg)
    if combat.is_monster(target):
        from world import combat_prose as _cp
        if not _cp.is_stompable_roach(target):
            import time as _time
            _rec = char.ndb.holm_spell_effectiveness
            _base = float(_initial_spell_amount or 0)
            _shown = float(amount)
            if _rec and _time.time() - float(_rec.get("at", 0)) <= 5 and float(_rec.get("base", 0)) > 0:
                _base = float(_rec["base"])
                # High level calibration scales both spells and monsters; leave it out.
                _shown = _shown / max(1.0, float(_rec.get("calibration", 1.0)))
            ctx = char.ndb.holm_spell_proc_context
            if _base > 0 and ctx is not None:
                ctx["pending"] = {
                    "base": _base,
                    "shown": _shown,
                    "calibration": (_shown / float(amount)) if amount else 1.0,
                }
                state = char.ndb.holm_focus_cast
                if state:
                    state = dict(state)
                    state["insight_pending"] = True
                    char.ndb.holm_focus_cast = state
    _opening_note = getattr(char.ndb, "openings_spell_note", None)
    if _opening_note:
        if int(target.db.hp) <= 0:
            char.ndb.openings_spell_note = None
            char.msg(_opening_note[1])
        else:
            _openings.after_spell(char, target)
    if int(target.db.hp) <= 0:
        _flush_effectiveness(char)
        combat.monster_died(char, target, via_spell=True)
        return True
    try:
        from world import caster_procs
        if caster_procs.on_spell(char, target, amount, spell):
            return True
        from world import gear_blessings
        if gear_blessings.trigger(char, target, amount, spell=True):
            return True
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world import mage_guild

        for line in mage_guild.after_hit(char, target, spell):
            char.msg(line)
        if int(target.db.hp) <= 0:
            return True
    except Exception:
        pass
    return False


def _resolve_monster(char, text):
    from commands.targeting import resolve
    from world import spell_chant

    pool = _room_monsters(char)
    resolving = spell_chant.resolving(char)
    if resolving is not None and resolving.get("pinned") is not None:
        return resolving["pinned"], None, pool
    if not text:
        return None, None, pool
    obj, err, q = resolve(char, text, pool)
    return obj, err, pool


def cloud_cast(char, cloud_arg):
    """Summon a Druid cloud through the same chanting rules as other spells."""
    from world import druid_clouds, prestige, spell_chant

    if spell_chant.blocked(char):
        return
    cloud_key = druid_clouds.normalize_cloud_type(cloud_arg)
    if cloud_key is None or not druid_clouds.can_cast_cloud(char) or getattr(char, "location", None) is None:
        _, cloud_msg = druid_clouds.summon_cloud(char, cloud_arg)
        char.msg(cloud_msg)
        return
    cloud = druid_clouds.CLOUD_SPECS[cloud_key]
    key = cloud_key.replace("_", " ")
    try:
        from world import underwater_magic

        fizzle = underwater_magic.underwater_block(char, key, cloud)
    except Exception:
        fizzle = None
    if fizzle:
        char.msg(fizzle)
        return
    spec = SPELLS.get(key) or {
        "name": key, "kind": "cloud", "cost": cloud["cost"],
        "chant": chant_data.words(key),
        "instant": bool(G.ALL_ABILITIES.get(key, {}).get("instant", cloud.get("instant", False))),
    }
    ensure_sp(char)
    cost = prestige.spell_cost(char, key, cloud["cost"])
    if int(char.db.sp) < cost:
        _, cloud_msg = druid_clouds.summon_cloud(char, cloud_arg)
        char.msg(cloud_msg)
        return

    def finish():
        ok, cloud_msg = druid_clouds.summon_cloud(char, cloud_arg)
        char.msg(cloud_msg)
        return bool(ok)

    if spell_chant.is_instant(spec):
        return finish()
    return spell_chant.start(char, key, spec, finish)


def cast(char, args):
    from world import prestige, spell_chant

    args = (args or "").strip()
    if args and spell_chant.blocked(char):
        return
    ensure_sp(char)
    if not args:
        char.msg("Cast which spell? Usage: cast <spell> [target]. Type spells to see the spells you know.")
        return
    cloud_key = None
    try:
        from world import druid_clouds
        cloud_key = druid_clouds.normalize_cloud_type(args)
    except Exception:
        pass
    if cloud_key is not None:
        return cloud_cast(char, args)
    _src, key, parsed_target = parse_cast_invocation(args)
    if key is None or key not in SPELLS:
        words = args.split()
        if words and words[0].lower() == "spell" and len(words) > 1:
            words = words[1:]
        key, rest = find_spell(words)
        parsed_target = _strip_target_prep(" ".join(rest)) if key is not None else ""
    if key is None:
        char.msg("The spell '%s' does not exist." % args)
        return
    spec = SPELLS[key]
    if key == "arcane light" and not prestige.knows(char, key):
        try:
            from world import traveler_guild

            if traveler_guild.knows_skill(char, "light"):
                char.msg(traveler_guild.wrap(traveler_guild.do_light(char)))
                return
        except Exception:
            pass
    if not prestige.knows(char, key):
        cls = prestige.char_class(char)
        char.msg("As %s %s you do not know %s. Type spells to see the spells you know." % (
            "an" if cls[0] in "AEIOU" else "a", cls, spec["name"]))
        return
    if not _celestial_gate(char, key):
        return
    try:
        from world import underwater_magic

        fizzle = underwater_magic.underwater_block(char, key, spec)
    except Exception:
        fizzle = None
    if fizzle:
        char.msg(fizzle)
        return

    target_text = parsed_target

    if key == "lava golem":
        from world import lava_golem
        err = lava_golem.problem(char)
        if err:
            char.msg(err)
            return

    if spec.get("outdoors_only") and not _is_outdoors(char.location):
        char.msg("You need open sky overhead to cast %s. There is a roof in the way." % spec["name"])
        return

    cost = prestige.spell_cost(char, key, spec["cost"])
    if int(char.db.sp) < cost:
        char.msg("You do not have enough spell points to cast %s. It needs %d SP and you have %d. Rest a while out of combat." % (
            spec["name"], cost, int(char.db.sp)))
        return

    if spell_chant.is_instant(spec):
        return _dispatch(char, key, spec, target_text)

    from world import combat

    kind = spec["kind"]
    target = None
    group = []
    if kind in ("attack", "drain", "aoe"):
        target, err, pool = _resolve_monster(char, target_text)
        if err:
            char.msg(err)
            return
        if target_text and target is None:
            char.msg("You see no %s here to cast %s at." % (target_text, spec["name"]))
            return
        if kind in ("attack", "drain") and target is None:
            current = char.ndb.combat_target
            if current is not None and combat.is_monster(current) and current.location == char.location:
                target = current
            elif len(pool) == 1:
                target = pool[0]
            elif len(pool) > 1:
                char.msg("Cast %s at which monster? Try: cast %s %s" % (spec["name"], spec["name"], pool[0].db.short_name or pool[0].key))
                return
            else:
                char.msg("There is no monster here to cast %s at. Usage: cast %s <monster>" % (spec["name"], spec["name"]))
                return
        if kind == "aoe" and not target_text:
            target = None
            group = [m for m in pool if int(m.db.hp or 0) > 0]
        if target is not None and int(target.db.hp or 0) <= 0:
            char.msg(random.choice(spell_chant.CANCEL_LINES["dead"]))
            return
    elif kind == "heal":
        heal_target = _resolve_ally(char, target_text)
        if heal_target is None:
            char.msg("You see no %s here to heal." % target_text)
            return
        combat.ensure_player_stats(heal_target)
        hp, mx = int(heal_target.db.hp), int(heal_target.db.max_hp)
        if hp >= mx:
            who = "You are" if heal_target is char else "%s is" % heal_target.key
            char.msg("%s already at full health (%d/%d HP)." % (who, hp, mx))
            return
    elif kind == "cloud":
        return cloud_cast(char, key)

    def finish():
        from world import prestige

        if not prestige.knows(char, key):
            char.msg("You no longer know %s, so your chant ends." % spec["name"])
            return False
        if not _celestial_gate(char, key):
            return False
        ensure_sp(char)
        cost = prestige.spell_cost(char, key, spec["cost"])
        if int(char.db.sp) < cost:
            char.msg("You do not have enough spell points to cast %s. It needs %d SP and you have %d. Rest a while out of combat." % (
                spec["name"], cost, int(char.db.sp)))
            return False
        _dispatch(char, key, spec, target_text)
        st = spell_chant.resolving(char)
        return bool(st and st.get("completed"))

    return spell_chant.start(char, key, spec, finish, target=target, group=group, pinned=target is not None)


def _dispatch(char, key, spec, target_text):
    if key == "lava golem":
        from world import lava_golem
        if lava_golem.summon(char) is not None:
            _practise(char, key)
        return
    try:
        from world import underwater_magic

        fizzle = underwater_magic.underwater_block(char, key, spec)
    except Exception:
        fizzle = None
    if fizzle:
        char.msg(fizzle)
        return
    try:
        from world import mage_guild

        if mage_guild.handles(key):
            mage_guild.cast_special(char, key, spec, target_text)
            st = None
            try:
                from world import spell_chant

                st = spell_chant.resolving(char)
            except Exception:
                st = None
            if st is not None:
                st["completed"] = True
            return
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    kind = spec["kind"]
    try:
        from world import heathen_witch_unraveler as _hwu

        if _hwu.handle_spell(char, key, spec, target_text):
            return
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world import druid_sweep as _ds

        if _ds.handle_spell(char, key, spec, target_text):
            return
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    if kind in ("attack", "drain"):
        _cast_single_target(char, key, spec, target_text, drain=(kind == "drain"))
    elif kind == "aoe":
        _cast_aoe(char, key, spec, target_text)
    elif kind == "heal":
        _cast_heal(char, key, spec, target_text)
    elif kind == "ward":
        _cast_ward(char, key, spec, target_text)
    elif kind == "buff":
        _cast_buff(char, key, spec)
    elif kind == "cloud":
        from world import druid_clouds
        _, cloud_msg = druid_clouds.summon_cloud(char, key)
        char.msg(cloud_msg)
    elif kind == "utility":
        _cast_utility(char, key, spec, target_text)
    else:
        _cast_light(char, key, spec)


def _spend(char, spec, key=None):
    from world import prestige

    spell_key = key or str(spec.get("name", "")).lower()
    cost = prestige.spell_cost(char, spell_key, spec["cost"])
    char.db.sp = max(0, int(char.db.sp or 0) - int(cost))


def _practise(char, key):
    from world import prestige, spell_chant

    st = spell_chant.resolving(char)
    if st is not None:
        st["completed"] = True
    prestige.practice(char, key)
    prestige.practice_passives(char, ("spellcraft", "wild harmony"))


def _sp_note(char):
    return "Spell Points: %d (%d)" % (int(char.db.sp), int(char.db.max_sp))


import world.caster_focus as _caster_focus_module

@_caster_focus_module.per_cast
def _cast_single_target(char, key, spec, target_text, drain=False):
    from world import combat

    target, err, pool = _resolve_monster(char, target_text)
    if err:
        char.msg(err)
        return
    if target_text and target is None:
        char.msg("You see no %s here to cast %s at." % (target_text, spec["name"]))
        return
    if target is None:
        current = char.ndb.combat_target
        if current is not None and combat.is_monster(current) and current.location == char.location:
            target = current
        elif len(pool) == 1:
            target = pool[0]
        elif len(pool) > 1:
            char.msg("Cast %s at which monster? Try: cast %s %s" % (spec["name"], spec["name"], pool[0].db.short_name or pool[0].key))
            return
        else:
            char.msg("There is no monster here to cast %s at. Usage: cast %s <monster>" % (spec["name"], spec["name"]))
            return
    geo = None
    try:
        from world import sensory_geometry
        geom = sensory_geometry.geometry_from_room(char.location)
        if geom is not None:
            warded = float(char.attributes.get("sanctify_until") or 0) > time.time()
            geo = sensory_geometry.resolve_geometry(
                geom, skill=key, caster_name=char.key, caster_warded=warded
            )
            if geo.blocked:
                char.msg("|y%s|n" % geo.message)
                return
    except Exception:
        geo = None
    _spend(char, spec)
    from world import combat_prose
    if combat_prose.is_stompable_roach(target):
        _chant(char, spec["chant"], release_line(key, spec), key, stomp=True)
        _room_tell(char, "%s lifts a boot over the cockroach." % char.key)
    else:
        _chant(char, spec["chant"], release_line(key, spec), key)
        _room_tell(char, "%s casts %s at %s." % (char.key, spec["name"], target.tier_name()))
    dmg = _scaled(char, _spell_damage(char, spec["low"], spec["high"]), key)
    if geo is not None:
        if geo.damage_multiplier != 1.0:
            dmg = max(1, int(round(dmg * geo.damage_multiplier)))
            if geo.message:
                char.msg("|y%s|n" % geo.message)
        if geo.backblast:
            from world import sensory_geometry
            bb = max(1, int(round(sensory_geometry.backblast_damage(dmg, geo))))
            char.db.hp = max(1, int(char.db.hp or 1) - bb)
            char.msg("|r%s (-%d HP)|n" % (geo.message, bb))
    extra_arc = False
    fire_detonation = 0
    try:
        from world import environment, druid_clouds
        if environment.is_lightning_spell(key, spec):
            env_res = environment.resolve_lightning_environment(char, char.location, dmg, spell_key=key)
            dmg = env_res["damage"]
            extra_arc = env_res["extra_arc_target"]
            for m in env_res["messages"]:
                char.msg(m)
            if env_res["backfired"]:
                environment.apply_wet_backfire(char, char.location, env_res["backfire_damage"])
        elif spell_damage_type(key) == "fire":
            fres = druid_clouds.handle_fire_in_cloud(char, char.location, dmg)
            if fres["mult"] != 1.0:
                dmg = max(1, int(round(dmg * fres["mult"])))
            if fres["message"]:
                char.msg(fres["message"])
            if fres["detonated"]:
                fire_detonation = fres["bonus_aoe"]
    except Exception:
        pass
    _practise(char, key)
    _celestial_note(char, key)
    died = _hit(char, target, dmg, spec["name"])
    if not died:
        try:
            from world import combat_control

            if combat_control.is_paralyze_ability(key):
                pres = combat_control.try_apply_paralyze(char, target, key)
                if pres.get("line"):
                    char.msg(pres["line"])
                if pres.get("room_line"):
                    _room_tell(char, pres["room_line"])
        except Exception:
            pass
    if extra_arc:
        other_targets = [m for m in _room_monsters(char) if m is not target and int(m.db.hp or 0) > 0]
        if other_targets:
            arc_dmg = max(2, int(round(dmg * 0.65)))
            if not combat_prose.is_stompable_roach(other_targets[0]):
                char.msg("|CAn extra thunderhead arc forks into %s!|n" % other_targets[0].tier_name())
            _hit(char, other_targets[0], arc_dmg, spec["name"] + " (thunderhead arc)")
    if fire_detonation > 0:
        for mon in list(_room_monsters(char)):
            if int(mon.db.hp or 0) > 0:
                _hit(char, mon, fire_detonation, "acid mist detonation")
    if drain:
        healed = max(2, int(round(dmg * 0.20)))
        before = int(char.db.hp or 0)
        mx = int(char.db.max_hp or 1)
        char.db.hp = min(mx, before + healed)
        char.msg("Siphoned vitality restores %d HP (%d/%d)." % (int(char.db.hp) - before, int(char.db.hp), mx))
    char.msg(_sp_note(char))
    if not died:
        _engage(char, target)


@_caster_focus_module.per_cast
def _cast_aoe(char, key, spec, target_text):
    from world import combat

    target, err, pool = _resolve_monster(char, target_text)
    if err:
        char.msg(err)
        return
    if target_text and target is None:
        char.msg("You see no %s here to cast %s at." % (target_text, spec["name"]))
        return
    if target_text:
        targets = [target]
    elif pool:
        current = char.ndb.combat_target
        targets = list(pool)
        if current in targets:
            targets.remove(current)
            targets.insert(0, current)
    else:
        # Empty room: the area spell still goes off, followed by a deadpan line.
        _spend(char, spec)
        _chant(char, spec["chant"], release_line(key, spec), key)
        _room_tell(char, "%s unleashes %s across the chamber!" % (char.key, spec["name"]))
        _practise(char, key)
        char.msg(empty_aoe_line())
        char.msg(_sp_note(char))
        return
    geo = None
    try:
        from world import sensory_geometry
        geom = sensory_geometry.geometry_from_room(char.location)
        if geom is not None:
            warded = float(char.attributes.get("sanctify_until") or 0) > time.time()
            geo = sensory_geometry.resolve_geometry(
                geom, skill=key, caster_name=char.key, caster_warded=warded
            )
            if geo.blocked:
                char.msg("|y%s|n" % geo.message)
                return
    except Exception:
        geo = None
    _spend(char, spec)
    from world import combat_prose
    active_targets = [t for t in targets if combat.is_monster(t)]
    if active_targets and all(combat_prose.is_stompable_roach(t) for t in active_targets):
        _chant(char, spec["chant"], release_line(key, spec), key, stomp=True)
        _room_tell(char, "%s lifts a boot over the cockroaches." % char.key)
    else:
        _chant(char, spec["chant"], release_line(key, spec), key)
        _room_tell(char, "%s unleashes %s across the chamber!" % (char.key, spec["name"]))
    if geo is not None and geo.backblast:
        from world import sensory_geometry
        base_aoe = _scaled(char, _spell_damage(char, spec["low"], spec["high"]), key)
        bb = max(1, int(round(sensory_geometry.backblast_damage(base_aoe, geo))))
        char.db.hp = max(1, int(char.db.hp or 1) - bb)
        char.msg("|r%s (-%d HP)|n" % (geo.message, bb))
    elif geo is not None and geo.penalized and geo.message:
        char.msg("|y%s|n" % geo.message)
    survivors = []
    _practise(char, key)
    _celestial_note(char, key)
    is_lit = False
    is_fire = spell_damage_type(key) == "fire"
    fire_mult = 1.0
    fire_detonation = 0
    lit_announced = False
    lit_backfired = False
    try:
        from world import environment, druid_clouds
        is_lit = environment.is_lightning_spell(key, spec)
        if is_fire:
            base_probe = _scaled(char, _spell_damage(char, spec["low"], spec["high"]), key)
            fres = druid_clouds.handle_fire_in_cloud(char, char.location, base_probe)
            fire_mult = fres["mult"]
            if fres["message"]:
                char.msg(fres["message"])
            if fres["detonated"]:
                fire_detonation = fres["bonus_aoe"]
    except Exception:
        pass
    for mon in targets:
        if not combat.is_monster(mon) or mon.location != char.location:
            continue
        dmg = _scaled(char, _spell_damage(char, spec["low"], spec["high"]), key)
        if is_lit:
            try:
                from world import environment
                env_res = environment.resolve_lightning_environment(char, char.location, dmg, spell_key=key)
                dmg = env_res["damage"]
                if not lit_announced:
                    for m in env_res["messages"]:
                        char.msg(m)
                    lit_announced = True
                if env_res["backfired"] and not lit_backfired:
                    lit_backfired = True
                    environment.apply_wet_backfire(char, char.location, env_res["backfire_damage"])
            except Exception:
                pass
        elif is_fire and fire_mult != 1.0:
            dmg = max(1, int(round(dmg * fire_mult)))
        if not _hit(char, mon, dmg, spec["name"]):
            survivors.append(mon)
    if fire_detonation > 0:
        for mon in list(_room_monsters(char)):
            if int(mon.db.hp or 0) > 0:
                _hit(char, mon, fire_detonation, "acid mist detonation")
    char.msg(_sp_note(char))
    if len(survivors) > 1:
        combat.start_multi_combat(char, survivors, announce=False)
    elif survivors:
        _engage(char, survivors[0])


def _resolve_ally(char, target_text=""):
    """Find a living player ally in the same room, or self if target_text is empty."""
    text = (target_text or "").strip().lower()
    if not text or text in ("me", "self"):
        return char
    try:
        from world import dawnweaver as _dw
        return _dw._find_player_here(char, text)
    except Exception:
        pass
    for obj in list(getattr(getattr(char, "location", None), "contents", []) or []):
        if getattr(getattr(obj, "db", None), "is_monster", False):
            continue
        if str(getattr(obj, "key", "")).lower().startswith(text):
            return obj
    return None


def _cast_heal(char, key, spec, target_text=""):
    from world import combat

    target = _resolve_ally(char, target_text)
    if target is None:
        char.msg("You see no %s here to heal." % target_text)
        return
    combat.ensure_player_stats(target)
    hp, mx = int(target.db.hp), int(target.db.max_hp)
    if hp >= mx:
        who = "You are" if target is char else "%s is" % target.key
        char.msg("%s already at full health (%d/%d HP)." % (who, hp, mx))
        return
    _spend(char, spec, key=key)
    _chant(char, spec["chant"], release_line(key, spec), key)
    amount = _scaled(char, _spell_damage(char, spec["low"], spec["high"]), key)
    try:
        from world import dm_persona
        amount = max(1, int(round(amount * dm_persona.heal_mult())))
    except Exception:
        pass
    target.db.hp = min(mx, hp + amount)
    gained = int(target.db.hp) - hp
    _practise(char, key)
    _celestial_note(char, key)
    if target is char:
        _room_tell(char, "%s casts %s and looks steadier." % (char.key, spec["name"]))
        char.msg("You restore %d hit points. Hit Points: %d (%d). %s" % (
            gained, int(char.db.hp), mx, _sp_note(char)))
    else:
        _room_tell(char, "%s weaves %s over %s." % (char.key, spec["name"], target.key))
        char.msg("You heal %s for %d hit points (%d/%d HP). %s" % (
            target.key, gained, int(target.db.hp), mx, _sp_note(char)))
        target.msg("%s heals you with %s for %d hit points (%d/%d HP)." % (
            char.key, spec["name"], gained, int(target.db.hp), mx))
        try:
            from world import dawnweaver as _dw
            _dw.record_recent_healer(target, char)
        except Exception:
            pass


def _cast_ward(char, key, spec, target_text=""):
    from world import prestige

    target = _resolve_ally(char, target_text)
    if target is None:
        char.msg("You see no %s here to ward." % target_text)
        return
    _spend(char, spec, key=key)
    _chant(char, spec["chant"], release_line(key, spec), key)
    _room_tell(char, "A shimmering %s settles around %s." % (spec["name"], target.key))
    secs = int(SANCTIFY_SECONDS * (1.0 + 0.5 * prestige.mastery(char, key) / 100.0))
    target.attributes.add("sanctify_until", time.time() + secs)
    target.attributes.add("ward_skill", key)
    target.attributes.add("ward_mastery", prestige.mastery(char, key))
    _practise(char, key)
    _celestial_note(char, key)
    pct = int(round(prestige.sanctify_reduction(target) * 100))
    mins = max(1, int(round(secs / 60.0)))
    if target is char:
        char.msg("Your %s softens incoming blows by %d%% for about %d minutes. %s" % (
            spec["name"], pct, mins, _sp_note(char)))
    else:
        char.msg("Your %s settles around %s, softening incoming blows by %d%% for about %d minutes. %s" % (
            spec["name"], target.key, pct, mins, _sp_note(char)))
        target.msg("%s wraps you in %s, softening incoming blows by %d%% for about %d minutes." % (
            char.key, spec["name"], pct, mins))


def _cast_buff(char, key, spec):
    from world import combat

    combat.ensure_player_stats(char)
    _spend(char, spec)
    _chant(char, spec["chant"], release_line(key, spec), key)
    _room_tell(char, "%s weaves %s." % (char.key, spec["name"]))
    hp, mx = int(char.db.hp), int(char.db.max_hp)
    heal = min(mx - hp, _scaled(char, 6 + int(char.db.level or 1), key))
    if heal > 0:
        char.db.hp = hp + heal
    _practise(char, key)
    _celestial_note(char, key)
    if key == "moon scrying":
        from world import celestial

        char.msg(celestial.sky_text(char))
    char.msg("Your %s steadies your breath and vigor (%d/%d HP). %s" % (
        spec["name"], int(char.db.hp), mx, _sp_note(char)))


_INDOOR_WORDS = (
    "hall", "cave", "cavern", "cellar", "crypt", "dungeon", "inn", "tavern",
    "shop", "room", "vault", "temple", "chamber", "barn", "house", "hut",
    "tower", "tunnel", "sewer", "crypt", "barrow", "attic", "office",
)


def _is_outdoors(room):
    if room is None:
        return True
    ind = getattr(room.db, "indoors", None)
    if ind is not None:
        return not bool(ind)
    out = getattr(room.db, "outdoors", None)
    if out is not None:
        return bool(out)
    name = (getattr(room, "key", "") or "").lower()
    return not any(w in name for w in _INDOOR_WORDS)


def _cast_utility(char, key, spec, target_text):
    from world import combat, guild_kit_expansion as GKE

    _spend(char, spec)
    _chant(char, spec["chant"], release_line(key, spec), key)
    _room_tell(char, "%s weaves %s." % (char.key, spec["name"]))
    _practise(char, key)
    loc = char.location
    if key == "call beacon":
        if loc is not None:
            char.db.nav_beacon_room = loc.id
            char.db.nav_beacon_name = loc.key
        char.msg("A pale compass-mote anchors itself to %s. %s" % (
            loc.key if loc else "this spot", _sp_note(char)))
        return
    if key == "navigation stone":
        if loc is not None:
            char.db.nav_stone_room = loc.id
            char.db.nav_stone_name = loc.key
        char.msg("You bind a navigation stone to %s. %s" % (
            loc.key if loc else "this spot", _sp_note(char)))
        return
    if key in ("guild portal", "word of recall", "teleport", "shimmering portal"):
        from world import room_lock

        recall_ok, recall_msg = room_lock.can_recall_out(char, loc)
        if not recall_ok:
            char.msg("%s %s" % (recall_msg, _sp_note(char)))
            return
        if combat.in_combat(char):
            char.msg("The spatial weave snaps back; you cannot step through %s while locked in combat. %s" % (
                spec["name"], _sp_note(char)))
            return
        dest_name = char.db.nav_beacon_name or char.db.nav_stone_name or "your guild hall"
        char.msg("A shimmering compass-arch steadies toward %s. %s %s" % (
            dest_name, GKE.pick_flavor(GKE.UTILITY_FLAVOR_LINES), _sp_note(char)))
        return
    if key in ("summon", "party summon"):
        who = target_text or "your party"
        char.msg("You send a summoning pulse toward %s. %s %s" % (
            who, GKE.pick_flavor(GKE.UTILITY_FLAVOR_LINES), _sp_note(char)))
        return
    if key == "read tidal rift":
        zone = loc.key if loc else "unknown ground"
        char.msg("The planar currents around %s read steady and passable. %s" % (
            zone, _sp_note(char)))
        return
    char.msg("%s %s" % (GKE.pick_flavor(GKE.UTILITY_FLAVOR_LINES), _sp_note(char)))


def _cast_light(char, key, spec):
    from world import prestige

    _spend(char, spec)
    _chant(char, spec["chant"], release_line(key, spec), key)
    _room_tell(char, "A pale mote of lantern-light gathers above %s." % char.key)
    secs = prestige.light_seconds(char, ARCANE_LIGHT_SECONDS)
    char.attributes.add("arcane_light_until", time.time() + secs)
    _practise(char, key)
    char.msg("Your %s will burn for about %d minutes. %s" % (
        spec["name"], max(1, int(round(secs / 60.0))), _sp_note(char)))
