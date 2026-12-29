"""
Bound guild items, use-count Guild Level, rare skill over-cap mastery, and
global exploration rewards with the Cartographer deep-mapping gate for HOLM.

This module is self contained. It works on plain dict player state, does not
import Evennia, and does not touch any existing shared file. A later
integration step wires it into commands and persistence.

Sections:
  1. Guild canon lookup (names, orders, and skill lists read from
     world.guilds and world.freestanding_guilds so they match HOLM canon).
  2. Global exploration rewards and the Cartographer deep-mapping gate.
  3. Standard XP training, rare skill deeds, and over-cap mastery (105%, 110%).
  4. Bound guild items and classic use-count Guild Level.
  5. The bound item look display (look dagger / look emblem), 78 columns wide.
"""

import math
import textwrap

try:
    from world import guilds as G
except Exception:  # pragma: no cover - standalone import fallback
    G = None

try:
    from world import freestanding_guilds as FG
except Exception:  # pragma: no cover - standalone import fallback
    FG = None


PAGE_WIDTH = 78


# ======================================================================
# 1. Guild canon lookup
# ======================================================================

# Fallback canon, used only if the roster modules cannot be imported.
_FALLBACK_GUILDS = {
    "Adventurer": ("Unaligned", ["attack", "spark", "fire wave", "minor heal", "arcane light"]),
    "Ironbound": ("Order of Steel", ["attack", "parry", "cleave", "iron stance", "sunder blow",
                                     "war cry", "shield wall", "blade dance"]),
    "Ashen Fist": ("Order of Steel", ["attack", "unarmed strike", "focus breath", "tiger claw",
                                      "iron palm", "inner calm", "wyrm palm"]),
    "Sylvan Warden": ("Order of Steel", ["attack", "dodge", "willow roots", "whirling boughs",
                                         "ember infusion", "storm infusion", "pathfinder"]),
    "Stormbinder": ("Order of Matter", ["spellcraft", "fire wave", "arcane light", "cinder armor",
                                        "frost lance", "magma boulder", "mist shroud", "chain tempest"]),
    "Grovekeeper": ("Order of Matter", ["mace mastery", "minor heal", "earthen touch", "hurl boulder",
                                        "call tempest", "stone skin", "wild harmony"]),
    "Shapeshifter": ("Order of Matter", ["attack", "dodge", "feral claw", "rending bite", "beast shift",
                                        "caustic gale", "predator instinct"]),
    "Arcane Evoker": ("Order of the Void", ["spellcraft", "spark", "fire wave", "arcane light",
                                            "prismatic bolt", "force lance", "aether surge"]),
    "Cosmologist": ("Order of the Void", ["spellcraft", "arcane light", "starlight bolt", "crimson tide",
                                          "silver ward", "moon scrying", "starfall", "umbral eclipse"]),
    "Aegisweaver": ("Order of the Protectors", ["spellcraft", "arcane light", "warding veil",
                                                "mirror barrier", "disrupt arcana", "earthbind",
                                                "runic shield"]),
    "Paladin": ("Order of the Protectors", ["attack", "mace mastery", "sanctify", "radiant ward",
                                            "dawn judgment", "parry"]),
    "Dawnweaver": ("Order of the Protectors", ["staff mastery", "minor heal", "sanctify", "arcane light",
                                               "sunlit mend", "radiant ward", "cleanse spirit",
                                               "dawn judgment"]),
    "Ossuary": ("Order of Blood", ["spellcraft", "spark", "siphon life", "corpse burst", "mind rend",
                                   "bone ward", "grave rites"]),
    "Inquisitor of Dusk": ("Order of Blood", ["mace mastery", "sanctify", "dusk brand", "soul flay",
                                              "blood tithe", "anathema", "iron penance"]),
    "Coven of Mind": ("Order of Blood", ["spellcraft", "arcane light", "clairvoyance", "aetheric shield",
                                         "mind lance", "dream of titans", "diffuse magic"]),
    "Gilded Troupe": ("Order of Shadows", ["attack", "dodge", "troupe stance", "warsong",
                                           "hymn of clarity", "glory ballad", "limber grace"]),
    "Nightblade": ("Order of Shadows", ["attack", "dodge", "backstab", "shadowstep", "venom coat",
                                        "honed eye", "throat strike"]),
    "Cartographers' Guild": ("Freestanding", ["survey", "sketch map", "detect secret doors",
                                              "read terrain", "sense shift", "counter navigate",
                                              "send scout", "chart island", "copy map", "sell map"]),
    "Travelers' Guild": ("Freestanding", ["light", "find firewood", "campfire", "forage", "herb gathering",
                                          "cook", "trail rations", "track", "camp lore", "forced march",
                                          "weather endurance", "haggle"]),
    "Navigators' Guild": ("Freestanding", ["call beacon", "navigation stone", "shimmering portal",
                                           "guild portal", "summon", "party summon", "teleport",
                                           "word of recall", "read tidal rift"]),
    "Order of the Trap Assassin": ("Freestanding", ["attack", "dodge", "caltrops", "tripwire",
                                                     "blade sentinel", "wake of fire",
                                                     "lightning sentry", "death sentry",
                                                     "cloak of shadows", "burst of speed",
                                                     "remote trigger", "disarm trap"]),
}

_FALLBACK_ALIASES = {
    "warrior": "Ironbound", "fighter": "Ironbound",
    "mage": "Arcane Evoker",
    "rogue": "Nightblade",
    "cleric": "Dawnweaver",
    "monk": "Ashen Fist", "martial artist": "Ashen Fist",
    "cartographer": "Cartographers' Guild", "cartographers": "Cartographers' Guild",
    "traveler": "Travelers' Guild", "traveller": "Travelers' Guild",
    "navigator": "Navigators' Guild",
    "trap assassin": "Order of the Trap Assassin",
}


def _norm(text):
    return " ".join(str(text or "").strip().lower().replace("_", " ").split())


def guild_order_of(guild_key):
    """Return the Alpha Order (or Freestanding / Unaligned) for a guild."""
    key = resolve_guild_key(guild_key)
    if key is None:
        return None
    if G is not None and key in G.GUILDS:
        return G.GUILDS[key].get("order")
    return _FALLBACK_GUILDS[key][0]


def guild_skills(guild_key):
    """Return the canon skill list for a guild."""
    key = resolve_guild_key(guild_key)
    if key is None:
        return []
    if G is not None and key in G.GUILDS and G.GUILDS[key].get("skills"):
        return list(G.GUILDS[key]["skills"])
    return list(_FALLBACK_GUILDS[key][1])


def all_guild_keys():
    """Every guild that carries a bound guild item."""
    return list(BOUND_GUILD_ITEMS.keys())


def resolve_guild_key(name):
    """Resolve a guild name or alias (rogue, cartographer, trap assassin) to canon."""
    if name is None:
        return None
    text = _norm(name)
    if not text:
        return None
    for key in BOUND_GUILD_ITEMS:
        if key.lower() == text:
            return key
    if G is not None:
        try:
            hit = G.resolve_guild(text)
            if hit in BOUND_GUILD_ITEMS:
                return hit
        except Exception:
            pass
    if FG is not None:
        try:
            hit = FG.resolve_freestanding_guild(text)
            if hit in BOUND_GUILD_ITEMS:
                return hit
        except Exception:
            pass
    if text in _FALLBACK_ALIASES:
        return _FALLBACK_ALIASES[text]
    for key in BOUND_GUILD_ITEMS:
        if text in [a.lower() for a in BOUND_GUILD_ITEMS[key].get("aliases", [])]:
            return key
    return None


def _guild_of_skill(skill_key, preferred=None):
    """Find which guild a skill belongs to, preferring the player's guilds."""
    skill = _norm(skill_key)
    if preferred:
        for g in preferred:
            if g and skill in guild_skills(g):
                return g
    for g in BOUND_GUILD_ITEMS:
        if skill in guild_skills(g):
            return g
    return None


# ======================================================================
# Player state
# ======================================================================

def new_player_state(name="Adventurer", guild="Adventurer", freestanding=None):
    """Create a fresh guild mastery state for one player."""
    state = {
        "name": name,
        "guild": resolve_guild_key(guild) or "Adventurer",
        "freestanding": resolve_guild_key(freestanding) if freestanding else None,
        "skills": {},
        "skill_deeds": {},
        "rare_skills": [],
        "exploration": {
            "rooms": {},
            "areas": {},
            "area_totals": {},
            "milestones": {},
            "xp": 0,
            "task_points": 0,
            "titles": [],
            "first_discoveries": [],
        },
        "guild_uses": {},
        "skill_uses": {},
        "combat_uses": {},
        "last_use_tick": {},
        "bound_items": {},
    }
    bind_guild_items(state)
    return state


def set_guild(player_state, guild=None, freestanding=None):
    """Join or change guilds and bind the matching guild items."""
    if guild is not None:
        key = resolve_guild_key(guild)
        if key is None:
            raise KeyError("Unknown guild: %s" % guild)
        player_state["guild"] = key
    if freestanding is not None:
        key = resolve_guild_key(freestanding)
        if key is None:
            raise KeyError("Unknown freestanding guild: %s" % freestanding)
        player_state["freestanding"] = key
    bind_guild_items(player_state)
    return player_state


def player_guilds(player_state):
    """The player's alpha guild plus freestanding guild, if any."""
    out = [player_state.get("guild") or "Adventurer"]
    if player_state.get("freestanding"):
        out.append(player_state["freestanding"])
    return out


# ======================================================================
# 2. Global exploration rewards and Cartographer deep-mapping gate
# ======================================================================

XP_PER_NEW_ROOM = 10
XP_PER_NEW_DUNGEON_ROOM = 15

# Area completion thresholds: percent -> (title suffix, Task Points, bonus XP)
AREA_MILESTONES = [
    (25, "Wanderer", 1, 25),
    (50, "Pathfinder", 2, 50),
    (75, "Trailwise", 3, 100),
    (100, "Cartographer of", 5, 200),
]

DUNGEON_COMPLETE_PCT = 100


def register_area(player_state, area_key, total_rooms, is_dungeon=False):
    """Tell the tracker how many rooms an area (or dungeon) holds."""
    exp = player_state["exploration"]
    exp["area_totals"][area_key] = {"total": int(total_rooms), "is_dungeon": bool(is_dungeon)}
    area = exp["areas"].setdefault(area_key, {"rooms": [], "is_dungeon": bool(is_dungeon)})
    if is_dungeon:
        area["is_dungeon"] = True
    return exp["area_totals"][area_key]


def area_completion_pct(player_state, area_key):
    """Percent of an area's rooms discovered (0 if the total is unknown)."""
    exp = player_state["exploration"]
    total = exp["area_totals"].get(area_key, {}).get("total", 0)
    if total <= 0:
        return 0
    found = len(exp["areas"].get(area_key, {}).get("rooms", []))
    return min(100, int(found * 100 // total))


def record_room_discovery(player_state, room_key, area_key, is_dungeon=False,
                          area_total_rooms=None, first_discoverer=False):
    """Record that a player entered a room. New rooms grant exploration XP.

    Returns a dict describing what was earned. Revisiting a known room earns
    nothing, so pacing back and forth cannot farm exploration XP.
    """
    exp = player_state["exploration"]
    if area_total_rooms is not None:
        register_area(player_state, area_key, area_total_rooms, is_dungeon)
    result = {
        "room": room_key,
        "area": area_key,
        "new": False,
        "xp": 0,
        "task_points": 0,
        "titles": [],
        "milestones": [],
        "area_pct": 0,
    }
    if room_key in exp["rooms"]:
        result["area_pct"] = area_completion_pct(player_state, area_key)
        return result

    exp["rooms"][room_key] = {"area": area_key, "is_dungeon": bool(is_dungeon)}
    area = exp["areas"].setdefault(area_key, {"rooms": [], "is_dungeon": bool(is_dungeon)})
    if is_dungeon:
        area["is_dungeon"] = True
    area["rooms"].append(room_key)
    result["new"] = True
    gained = XP_PER_NEW_DUNGEON_ROOM if is_dungeon else XP_PER_NEW_ROOM
    result["xp"] += gained

    if first_discoverer and room_key not in exp["first_discoveries"]:
        exp["first_discoveries"].append(room_key)
        result["xp"] += gained  # a first discovery doubles the room reward

    pct = area_completion_pct(player_state, area_key)
    result["area_pct"] = pct
    reached = exp["milestones"].setdefault(area_key, [])
    for threshold, label, tp, bonus in AREA_MILESTONES:
        if pct >= threshold and threshold not in reached:
            reached.append(threshold)
            if label == "Cartographer of":
                title = "Cartographer of %s" % area_key
            else:
                title = "%s of %s" % (label, area_key)
            if title not in exp["titles"]:
                exp["titles"].append(title)
            exp["task_points"] += tp
            result["task_points"] += tp
            result["xp"] += bonus
            result["titles"].append(title)
            result["milestones"].append(threshold)
    exp["xp"] += result["xp"]
    return result


def exploration_summary(player_state):
    """Short overview of rooms found, XP, Task Points, and titles."""
    exp = player_state["exploration"]
    return {
        "rooms_discovered": len(exp["rooms"]),
        "areas_visited": len(exp["areas"]),
        "xp": exp["xp"],
        "task_points": exp["task_points"],
        "titles": list(exp["titles"]),
        "dungeon_rooms_mapped": dungeon_rooms_mapped(player_state),
        "dungeon_depth_pct": dungeon_depth_pct(player_state),
        "dungeons_fully_charted": dungeons_fully_charted(player_state),
    }


def dungeon_rooms_mapped(player_state):
    exp = player_state["exploration"]
    return sum(1 for r in exp["rooms"].values() if r.get("is_dungeon"))


def dungeon_depth_pct(player_state):
    """Percent of all known dungeon rooms the player has mapped."""
    exp = player_state["exploration"]
    total = sum(v["total"] for v in exp["area_totals"].values() if v.get("is_dungeon"))
    if total <= 0:
        return 0
    return min(100, int(dungeon_rooms_mapped(player_state) * 100 // total))


def dungeons_fully_charted(player_state):
    """How many distinct dungeons the player has mapped to 100%."""
    exp = player_state["exploration"]
    count = 0
    for area_key, info in exp["area_totals"].items():
        if info.get("is_dungeon") and info.get("total", 0) > 0:
            if area_completion_pct(player_state, area_key) >= DUNGEON_COMPLETE_PCT:
                count += 1
    return count


# Cartographer skill tiers follow the Cartographers' Guild tree in
# world.freestanding_guilds (Apprentice Surveyor, Doorfinder / Fog Pilot /
# Drift Reader, Scoutmaster / Chart Merchant, Master Cartographer).
CARTOGRAPHER_GUILD = "Cartographers' Guild"

CARTOGRAPHER_SKILL_TIERS = {
    "survey": 1,
    "sketch map": 1,
    "detect secret doors": 1,
    "read terrain": 2,
    "sense shift": 2,
    "counter navigate": 2,
    "send scout": 3,
    "chart island": 3,
    "copy map": 3,
    "sell map": 3,
}

# Tier 4 is the Master Cartographer rank: it lets chart island and sell map
# train past 90% toward full mastery.
CARTOGRAPHER_MASTER_SKILLS = ("chart island", "sell map")
CARTOGRAPHER_MASTER_PCT = 90

# Depth gates. Tier 1 is open. Higher tiers need real dungeon mapping.
CARTOGRAPHER_TIER_GATES = {
    1: {"dungeon_rooms": 0, "dungeon_depth_pct": 0, "dungeons_fully_charted": 0},
    2: {"dungeon_rooms": 10, "dungeon_depth_pct": 25, "dungeons_fully_charted": 0},
    3: {"dungeon_rooms": 0, "dungeon_depth_pct": 50, "dungeons_fully_charted": 1},
    4: {"dungeon_rooms": 0, "dungeon_depth_pct": 75, "dungeons_fully_charted": 3},
}


def cartographer_tier_unlocked(player_state, tier):
    """True if the player's dungeon mapping meets the gate for a tier."""
    gate = CARTOGRAPHER_TIER_GATES[int(tier)]
    if dungeon_rooms_mapped(player_state) < gate["dungeon_rooms"]:
        return False
    if dungeon_depth_pct(player_state) < gate["dungeon_depth_pct"]:
        return False
    if dungeons_fully_charted(player_state) < gate["dungeons_fully_charted"]:
        return False
    return True


def cartographer_gate_text(tier):
    gate = CARTOGRAPHER_TIER_GATES[int(tier)]
    parts = []
    if gate["dungeon_rooms"]:
        parts.append("map at least %d dungeon rooms" % gate["dungeon_rooms"])
    if gate["dungeon_depth_pct"]:
        parts.append("map %d%% of all dungeon rooms" % gate["dungeon_depth_pct"])
    if gate["dungeons_fully_charted"]:
        n = gate["dungeons_fully_charted"]
        parts.append("fully chart %d distinct dungeon%s" % (n, "" if n == 1 else "s"))
    return " and ".join(parts) if parts else "no mapping required"


def cartographer_skill_tier(skill_key, current_pct=0):
    """Tier a Cartographer skill needs at its current mastery, or None."""
    skill = _norm(skill_key)
    tier = CARTOGRAPHER_SKILL_TIERS.get(skill)
    if tier is None:
        return None
    if skill in CARTOGRAPHER_MASTER_SKILLS and current_pct >= CARTOGRAPHER_MASTER_PCT:
        return 4
    return tier


def can_train_cartographer_skill(player_state, skill_key):
    """Return (allowed, reason) for training a Cartographer skill."""
    skill = _norm(skill_key)
    cur = skill_mastery(player_state, skill)
    tier = cartographer_skill_tier(skill, cur)
    if tier is None or tier <= 1:
        return True, "Tier 1 Cartographer skills train with experience."
    if cartographer_tier_unlocked(player_state, tier):
        return True, "Dungeon mapping gate for tier %d met." % tier
    return False, ("Cartographers learn tier %d by exploring dungeons, not by experience alone. "
                   "To unlock it, %s." % (tier, cartographer_gate_text(tier)))


def cartographer_progress(player_state):
    """Which Cartographer tiers are open, with the depth numbers behind them."""
    return {
        "dungeon_rooms_mapped": dungeon_rooms_mapped(player_state),
        "dungeon_depth_pct": dungeon_depth_pct(player_state),
        "dungeons_fully_charted": dungeons_fully_charted(player_state),
        "tiers_unlocked": [t for t in (1, 2, 3, 4) if cartographer_tier_unlocked(player_state, t)],
    }


# ======================================================================
# 3. Standard XP training, rare skill deeds, and over-cap mastery
# ======================================================================

STANDARD_CAP = 100
RARE_XP_CAP = 95
OVERCAP_MAX = 110

# Rare and mastery skills. Quest, item, and unique origin abilities from
# world.guilds, plus the tier 4 capstones of the guild trees.
RARE_SKILLS = {
    "sunfire lance", "oathbreaker ward", "whisper of the old city", "wyrmscale fortitude",
    "blink step", "ashen siphon", "crown of the red dragon", "eye of the eclipsed sun",
    "wyrm palm", "starfall", "umbral eclipse", "blade dance", "throat strike",
    "death sentry", "chart island", "dream of titans", "anathema",
}

# Deeds that lift a rare skill from 95% to 100%.
DEEDS_TO_100 = {
    "mastery_trial", "notable_kill", "guild_trial", "chart_dungeon",
    "anchor_boss", "live_combat_uses", "deep_dungeon_charted",
}
# Harder deeds that lift a rare skill from 100% to 105%.
DEEDS_TO_105 = {"anchor_boss", "live_combat_uses", "deep_dungeon_charted"}
# The hardest deed for 110%: an Anchor Boss slain with this skill, backed by
# heavy live use or a fully charted deep dungeon.
DEEDS_TO_110 = {"anchor_boss"}

LIVE_COMBAT_USES_REQUIRED = 500


def is_rare_skill(player_state, skill_key):
    skill = _norm(skill_key)
    if skill in RARE_SKILLS:
        return True
    return skill in player_state.get("rare_skills", [])


def mark_rare_skill(player_state, skill_key):
    """Flag a skill as rare for this player (for content added later)."""
    skill = _norm(skill_key)
    if skill not in player_state["rare_skills"]:
        player_state["rare_skills"].append(skill)
    return skill


def skill_mastery(player_state, skill_key):
    return int(player_state["skills"].get(_norm(skill_key), 0))


def xp_step_cost(pct):
    """Experience cost to raise mastery from pct to pct + 1 (matches HOLM training)."""
    return 1 + int(pct) // 10


def skill_xp_cap(player_state, skill_key):
    return RARE_XP_CAP if is_rare_skill(player_state, skill_key) else STANDARD_CAP


def train_skill_with_xp(player_state, skill_key, xp_spent):
    """Spend experience to train a skill.

    Standard skills train smoothly from 0% to 100%. Rare skills stop at 95%
    and need deeds beyond that. Higher-tier Cartographer skills also need the
    dungeon mapping gate for their tier.
    """
    skill = _norm(skill_key)
    xp_spent = max(0, int(xp_spent))
    start = skill_mastery(player_state, skill)
    rare = is_rare_skill(player_state, skill)
    cap = skill_xp_cap(player_state, skill)
    result = {
        "skill": skill,
        "start_pct": start,
        "pct": start,
        "xp_used": 0,
        "xp_left": xp_spent,
        "rare": rare,
        "cap": cap,
        "blocked": False,
        "reason": "",
    }

    if skill in CARTOGRAPHER_SKILL_TIERS:
        allowed, why = can_train_cartographer_skill(player_state, skill)
        if not allowed:
            result["blocked"] = True
            result["reason"] = why
            return result

    if start >= cap:
        if rare and start < OVERCAP_MAX:
            result["reason"] = ("%s is a rare skill. Experience carries it to %d%%. "
                                "Beyond that, only real deeds raise it." % (skill, RARE_XP_CAP))
        elif rare:
            result["reason"] = "%s is already at over-cap mastery of %d%%." % (skill, OVERCAP_MAX)
        else:
            result["reason"] = "%s is already fully trained at %d%%." % (skill, STANDARD_CAP)
        return result

    cur = start
    left = xp_spent
    while cur < cap:
        # Master Cartographer rank gate inside the tier 3 skills.
        if skill in CARTOGRAPHER_MASTER_SKILLS and cur >= CARTOGRAPHER_MASTER_PCT:
            if not cartographer_tier_unlocked(player_state, 4):
                result["blocked"] = True
                result["reason"] = ("The Master Cartographer rank needs deeper dungeon mapping. "
                                    "To reach it, %s." % cartographer_gate_text(4))
                break
        cost = xp_step_cost(cur)
        if left < cost:
            break
        left -= cost
        cur += 1

    player_state["skills"][skill] = cur
    result["pct"] = cur
    result["xp_used"] = xp_spent - left
    result["xp_left"] = left
    if not result["reason"]:
        if cur >= cap and rare:
            result["reason"] = ("%s reached %d%%. A real deed is needed to master it to 100%%."
                                % (skill, RARE_XP_CAP))
        elif cur >= cap:
            result["reason"] = "%s is fully trained at %d%%." % (skill, STANDARD_CAP)
        else:
            result["reason"] = "%s trained to %d%%." % (skill, cur)
    return result


def _deed_qualifies(player_state, skill, target, deed_kind, count):
    deed = _norm(deed_kind).replace(" ", "_")
    if target == 100:
        return deed in DEEDS_TO_100, "any real deed, such as a guild trial or a notable kill"
    if target == 105:
        if deed == "live_combat_uses":
            uses = max(int(count or 0), player_state["combat_uses"].get(skill, 0))
            if uses >= LIVE_COMBAT_USES_REQUIRED:
                return True, ""
            return False, "%d live combat uses of %s (you have %d)" % (
                LIVE_COMBAT_USES_REQUIRED, skill, uses)
        return deed in DEEDS_TO_105, ("an Anchor Boss slain with it, %d live combat uses, "
                                      "or a fully charted deep dungeon" % LIVE_COMBAT_USES_REQUIRED)
    if target == 110:
        if deed not in DEEDS_TO_110:
            return False, "an Anchor Boss slain with this skill"
        uses = player_state["combat_uses"].get(skill, 0)
        charted = dungeons_fully_charted(player_state)
        deeds = player_state["skill_deeds"].get(skill, [])
        had_chart = any(d.get("deed") == "deep_dungeon_charted" for d in deeds)
        if uses >= LIVE_COMBAT_USES_REQUIRED or charted >= 1 or had_chart:
            return True, ""
        return False, ("an Anchor Boss slain with this skill, plus %d live combat uses or a "
                       "fully charted deep dungeon" % LIVE_COMBAT_USES_REQUIRED)
    return False, ""


def record_skill_deed(player_state, skill_key, deed_kind, count=None, note=None):
    """Record a real in-world deed that can raise a rare skill past its XP cap.

    95% to 100% needs a real deed. 100% to 105% needs a harder deed. 105% to
    110% needs an Anchor Boss slain with the skill plus heavy live use or a
    fully charted deep dungeon.
    """
    skill = _norm(skill_key)
    deed = _norm(deed_kind).replace(" ", "_")
    cur = skill_mastery(player_state, skill)
    result = {"skill": skill, "deed": deed, "start_pct": cur, "pct": cur,
              "advanced": False, "reason": ""}
    deeds = player_state["skill_deeds"].setdefault(skill, [])

    if not is_rare_skill(player_state, skill):
        deeds.append({"deed": deed, "note": note, "advanced": False})
        result["reason"] = "%s is a standard skill and trains to 100%% with experience." % skill
        return result

    if cur >= OVERCAP_MAX:
        result["reason"] = "%s is already at over-cap mastery of %d%%." % (skill, OVERCAP_MAX)
        return result

    if cur < RARE_XP_CAP:
        deeds.append({"deed": deed, "note": note, "advanced": False})
        result["reason"] = ("Train %s to %d%% with experience before a deed can carry it further."
                            % (skill, RARE_XP_CAP))
        return result

    target = {95: 100, 100: 105, 105: 110}.get(cur)
    if target is None:
        result["reason"] = "%s is at %d%%, which is not a deed threshold." % (skill, cur)
        return result

    ok, need = _deed_qualifies(player_state, skill, target, deed, count)
    deeds.append({"deed": deed, "note": note, "advanced": ok, "target": target})
    if not ok:
        result["reason"] = "To raise %s from %d%% to %d%%, you need %s." % (skill, cur, target, need)
        return result

    player_state["skills"][skill] = target
    result["pct"] = target
    result["advanced"] = True
    result["reason"] = "%s rises from %d%% to %d%%." % (skill, cur, target)
    return result


# ======================================================================
# 4. Bound guild items and classic use-count Guild Level
# ======================================================================

EMBLEM_SLOT = "guild_emblem"
DAGGER_SLOT = "off_hand"

BOUND_GUILD_ITEMS = {
    "Adventurer": {
        "name": "Adventurers' Guild Token", "noun": "token", "slot": EMBLEM_SLOT,
        "aliases": ["adventurer"],
        "desc": "A plain brass token stamped with an open gate, given to every newcomer who signs the guild book.",
        "perk": "A small boost to experience earned while exploring.",
    },
    "Ironbound": {
        "name": "Ironbound Sigil", "noun": "sigil", "slot": EMBLEM_SLOT,
        "aliases": ["warrior", "fighter"],
        "desc": "A heavy iron sigil on a chain, dented by sparring blows and stamped with a shield and crossed blades.",
        "perk": "Steadier footing behind a shield.",
    },
    "Ashen Fist": {
        "name": "Ashen Fist Prayer Beads", "noun": "beads", "slot": EMBLEM_SLOT,
        "aliases": ["monk", "martial artist"],
        "desc": "A loop of smoke-dark wooden beads worn at the wrist, warm from long hours of breath practice.",
        "perk": "Quicker recovery of breath between forms.",
    },
    "Sylvan Warden": {
        "name": "Sylvan Warden Leaf Clasp", "noun": "clasp", "slot": EMBLEM_SLOT,
        "aliases": [],
        "desc": "A clasp of living green wood shaped like an oak leaf, which never quite dries out.",
        "perk": "Sharper senses on forest trails.",
    },
    "Stormbinder": {
        "name": "Stormbinder Focus Bead", "noun": "bead", "slot": EMBLEM_SLOT,
        "aliases": [],
        "desc": "A bead of clouded glass that crackles faintly when a storm gathers on the horizon.",
        "perk": "Elemental spells bite a little harder.",
    },
    "Grovekeeper": {
        "name": "Grovekeeper Seed Charm", "noun": "charm", "slot": EMBLEM_SLOT,
        "aliases": [],
        "desc": "A polished seed hung in a net of woven roots, said to sprout if its keeper ever breaks the grove's trust.",
        "perk": "Healing draws a little more from the earth.",
    },
    "Shapeshifter": {
        "name": "Shapeshifter Tooth", "noun": "tooth", "slot": EMBLEM_SLOT,
        "aliases": [],
        "desc": "A wolf's tooth on a leather thong, scratched with the marks of every beast form its owner has worn.",
        "perk": "Beast forms hold a little longer.",
    },
    "Arcane Evoker": {
        "name": "Evoker's Sigil", "noun": "sigil", "slot": EMBLEM_SLOT,
        "aliases": ["mage"],
        "desc": "A silver sigil etched with interlocking circles that glow softly when a spell is cast nearby.",
        "perk": "Spellcraft costs a touch less effort.",
    },
    "Cosmologist": {
        "name": "Cosmologist Orrery Charm", "noun": "orrery", "slot": EMBLEM_SLOT,
        "aliases": [],
        "desc": "A tiny brass orrery with three moon beads that turn on their own, keeping pace with the real sky.",
        "perk": "Moon rites answer a little more readily.",
    },
    "Aegisweaver": {
        "name": "Aegisweaver Ward Pin", "noun": "pin", "slot": EMBLEM_SLOT,
        "aliases": ["abjurer"],
        "desc": "A pin of pale crystal wrapped in fine wire runes, cool to the touch even beside a fire.",
        "perk": "Wards hold a heartbeat longer.",
    },
    "Paladin": {
        "name": "Paladin's Oath Seal", "noun": "seal", "slot": EMBLEM_SLOT,
        "aliases": [],
        "desc": "A wax and gold seal pressed with the oath of the Order of the Protectors, worn over the heart.",
        "perk": "Allies nearby take heart from your resolve.",
    },
    "Dawnweaver": {
        "name": "Dawnweaver Sun Brooch", "noun": "brooch", "slot": EMBLEM_SLOT,
        "aliases": ["cleric"],
        "desc": "A brooch of hammered gold shaped like a rising sun, warm at dawn even in winter.",
        "perk": "Healing prayers mend a little more.",
    },
    "Ossuary": {
        "name": "Ossuary Bone Token", "noun": "token", "slot": EMBLEM_SLOT,
        "aliases": [],
        "desc": "A finger bone carved with tally marks, one for each rite its keeper has performed.",
        "perk": "Drained life restores a little more.",
    },
    "Inquisitor of Dusk": {
        "name": "Inquisitor's Brand Seal", "noun": "seal", "slot": EMBLEM_SLOT,
        "aliases": [],
        "desc": "A black iron seal bearing the brand of dusk, heavy and cold against the skin.",
        "perk": "Brands and judgments strike with more weight.",
    },
    "Coven of Mind": {
        "name": "Coven Mindstone", "noun": "mindstone", "slot": EMBLEM_SLOT,
        "aliases": [],
        "desc": "A smooth violet stone that hums faintly when someone nearby is thinking hard.",
        "perk": "Mental spells land a little more cleanly.",
    },
    "Gilded Troupe": {
        "name": "Gilded Troupe Mask Pin", "noun": "pin", "slot": EMBLEM_SLOT,
        "aliases": ["bard"],
        "desc": "A small golden mask pin, half smiling and half weeping, worn by performers of the troupe.",
        "perk": "Songs and ballads carry a little farther.",
    },
    "Nightblade": {
        "name": "Nightblade Guild Dagger", "noun": "dagger", "slot": DAGGER_SLOT,
        "aliases": ["rogue"],
        "desc": "A slim blackened dagger with a wrapped grip, balanced for the off hand and etched with the guild's mark.",
        "perk": "Backstabs from the shadows find the mark more often.",
    },
    "Cartographers' Guild": {
        "name": "Cartographers' Brass Compass", "noun": "compass", "slot": EMBLEM_SLOT,
        "aliases": ["cartographer"],
        "desc": "A brass compass with a lid engraved by the guild's surveyors, its needle steady even underground.",
        "perk": "Charts drawn by hand sell for a little more.",
    },
    "Travelers' Guild": {
        "name": "Travelers' Waystone", "noun": "waystone", "slot": EMBLEM_SLOT,
        "aliases": ["traveler", "traveller"],
        "desc": "A smooth river stone painted with a trail marker, carried by those who live on the road.",
        "perk": "Campfires restore a little more.",
    },
    "Navigators' Guild": {
        "name": "Navigators' Tide Compass", "noun": "compass", "slot": EMBLEM_SLOT,
        "aliases": ["navigator"],
        "desc": "A compass whose face shows the pull of the three moons, used to read the tides between holms.",
        "perk": "Portals and recalls hold a little steadier.",
    },
    "Order of the Trap Assassin": {
        "name": "Trap Assassin Guild Dagger", "noun": "dagger", "slot": DAGGER_SLOT,
        "aliases": ["trap assassin"],
        "desc": "A narrow dagger with a hollow grip that holds a coil of fine wire, worn in the off hand by every trapwright.",
        "perk": "Traps are set a little faster and bite a little harder.",
    },
}

MAX_GUILD_LEVEL = 30
GL2_USES = 25
GL_MAX_USES = 12000


def uses_required_for_guild_level(level):
    """Total meaningful guild skill and spell uses needed to reach a Guild Level.

    Guild Level 1 needs none, Guild Level 2 needs 25, and the curve rises
    smoothly to 12,000 uses for Guild Level 30.
    """
    level = int(level)
    if level <= 1:
        return 0
    if level == 2:
        return GL2_USES
    level = min(level, MAX_GUILD_LEVEL)
    t = (level - 2) / float(MAX_GUILD_LEVEL - 2)
    return int(round(GL2_USES + (GL_MAX_USES - GL2_USES) * (t ** 2.2)))


def trained_pct_required_for_guild_level(level):
    """Percent of guild skills trained needed to reach a Guild Level."""
    level = int(level)
    if level <= 1:
        return 0
    level = min(level, MAX_GUILD_LEVEL)
    return int(round(100.0 * (level - 1) / (MAX_GUILD_LEVEL - 1)))


def bind_guild_items(player_state):
    """Bind the guild item for each of the player's guilds. Items never leave."""
    bound = player_state.setdefault("bound_items", {})
    for g in player_guilds(player_state):
        if g in BOUND_GUILD_ITEMS and g not in bound:
            spec = BOUND_GUILD_ITEMS[g]
            bound[g] = {"name": spec["name"], "slot": spec["slot"], "bound": True}
    return bound


def bound_item_for(guild_key):
    key = resolve_guild_key(guild_key)
    if key is None:
        return None
    spec = dict(BOUND_GUILD_ITEMS[key])
    spec["guild"] = key
    spec["can_drop"] = False
    spec["can_unequip"] = False
    spec["uses_regular_slot"] = spec["slot"] != EMBLEM_SLOT
    return spec


def unequip_bound_item(player_state, guild_key=None):
    """Bound guild items cannot be unequipped."""
    key = resolve_guild_key(guild_key) if guild_key else (player_state.get("guild") or "Adventurer")
    spec = BOUND_GUILD_ITEMS.get(key)
    if spec is None:
        return False, "You have no bound guild item like that."
    where = "your off hand" if spec["slot"] == DAGGER_SLOT else "your guild emblem slot"
    return False, "The %s is bound to you and cannot be removed from %s." % (spec["name"], where)


def drop_bound_item(player_state, guild_key=None):
    """Bound guild items cannot be dropped, sold, or given away."""
    key = resolve_guild_key(guild_key) if guild_key else (player_state.get("guild") or "Adventurer")
    spec = BOUND_GUILD_ITEMS.get(key)
    if spec is None:
        return False, "You have no bound guild item like that."
    return False, "The %s is bound to you. It stays with you wherever you go." % spec["name"]


def equipment_slots(player_state):
    """Show which slots the bound items occupy and whether the main hand is free."""
    slots = {EMBLEM_SLOT: [], DAGGER_SLOT: None, "main_hand": None}
    for g, item in player_state.get("bound_items", {}).items():
        if item["slot"] == EMBLEM_SLOT:
            slots[EMBLEM_SLOT].append(item["name"])
        elif item["slot"] == DAGGER_SLOT:
            slots[DAGGER_SLOT] = item["name"]
    return slots


# Anti-spam: a use counts only if it is meaningful (combat, or a real use
# flagged by the caller). The same skill cannot count twice inside this many
# ticks unless the use happened in combat.
MIN_USE_INTERVAL_TICKS = 2


def record_skill_use(player_state, skill_key, meaningful=True, in_combat=False,
                     tick=None, guild_key=None):
    """Count one use of a guild skill or spell toward Guild Level.

    Returns a dict with counted True or False and the reason.
    """
    skill = _norm(skill_key)
    result = {"skill": skill, "counted": False, "guild": None, "uses": 0, "reason": ""}

    if guild_key:
        guild = resolve_guild_key(guild_key)
    else:
        guild = _guild_of_skill(skill, player_guilds(player_state))
    if guild is None:
        result["reason"] = "%s is not a guild skill." % skill
        return result
    result["guild"] = guild

    if guild not in player_guilds(player_state):
        result["reason"] = "%s belongs to %s, which you have not joined." % (skill, guild)
        return result

    if not meaningful and not in_combat:
        result["reason"] = "Idle practice does not count toward Guild Level."
        return result

    if tick is not None and not in_combat:
        last = player_state["last_use_tick"].get(skill)
        if last is not None and int(tick) - int(last) < MIN_USE_INTERVAL_TICKS:
            result["reason"] = "That use came too quickly after the last one to count."
            return result
    if tick is not None:
        player_state["last_use_tick"][skill] = int(tick)

    player_state["guild_uses"][guild] = player_state["guild_uses"].get(guild, 0) + 1
    player_state["skill_uses"][skill] = player_state["skill_uses"].get(skill, 0) + 1
    if in_combat:
        player_state["combat_uses"][skill] = player_state["combat_uses"].get(skill, 0) + 1
    result["counted"] = True
    result["uses"] = player_state["guild_uses"][guild]
    result["reason"] = "Counted."
    return result


def guild_trained_pct(player_state, guild_key):
    """Average mastery of the guild's skills, counted up to 100% each."""
    skills = guild_skills(guild_key)
    if not skills:
        return 0
    total = sum(min(100, skill_mastery(player_state, s)) for s in skills)
    return int(total // len(skills))


def guild_uses(player_state, guild_key):
    key = resolve_guild_key(guild_key)
    return int(player_state["guild_uses"].get(key, 0))


def calculate_guild_level(player_state, guild_key=None):
    """Guild Level from 1 to 30, limited by both uses and guild training."""
    key = resolve_guild_key(guild_key) if guild_key else (player_state.get("guild") or "Adventurer")
    uses = guild_uses(player_state, key)
    trained = guild_trained_pct(player_state, key)
    level = 1
    for lvl in range(2, MAX_GUILD_LEVEL + 1):
        if uses >= uses_required_for_guild_level(lvl) and trained >= trained_pct_required_for_guild_level(lvl):
            level = lvl
        else:
            break
    return level


# Primary stats per guild for Guild Level bonuses.
GUILD_PRIMARY_STATS = {
    "Adventurer": ["strength", "dexterity"],
    "Ironbound": ["strength", "constitution"],
    "Ashen Fist": ["dexterity", "constitution"],
    "Sylvan Warden": ["dexterity", "wisdom"],
    "Stormbinder": ["intelligence", "wisdom"],
    "Grovekeeper": ["wisdom", "constitution"],
    "Shapeshifter": ["strength", "dexterity"],
    "Arcane Evoker": ["intelligence"],
    "Cosmologist": ["intelligence", "wisdom"],
    "Aegisweaver": ["intelligence", "constitution"],
    "Paladin": ["strength", "wisdom"],
    "Dawnweaver": ["wisdom", "constitution"],
    "Ossuary": ["intelligence", "constitution"],
    "Inquisitor of Dusk": ["wisdom", "strength"],
    "Coven of Mind": ["intelligence", "wisdom"],
    "Gilded Troupe": ["charisma", "dexterity"],
    "Nightblade": ["dexterity", "intelligence"],
    "Cartographers' Guild": ["intelligence", "wisdom"],
    "Travelers' Guild": ["constitution", "wisdom"],
    "Navigators' Guild": ["intelligence", "charisma"],
    "Order of the Trap Assassin": ["dexterity", "intelligence"],
}

CASTER_GUILDS = {
    "Stormbinder", "Grovekeeper", "Arcane Evoker", "Cosmologist", "Aegisweaver",
    "Dawnweaver", "Ossuary", "Coven of Mind", "Navigators' Guild", "Paladin",
    "Inquisitor of Dusk",
}

# Flavor perks unlocked at Guild Level milestones.
GUILD_LEVEL_PERKS = [
    (5, "Your guild item hums faintly when a guild skill is ready."),
    (10, "Guild trainers greet you by name and share local rumours."),
    (15, "Your guild skills recover a little faster after use."),
    (20, "Fellow guild members rally to you in a fight."),
    (25, "Your guild item marks you as a veteran of the order."),
    (30, "Guild Master: your name is carved in the guild hall."),
]


def get_guild_level_bonuses(player_state, guild_key=None):
    """Stat bonuses and perks granted by the current Guild Level."""
    key = resolve_guild_key(guild_key) if guild_key else (player_state.get("guild") or "Adventurer")
    level = calculate_guild_level(player_state, key)
    steps = level - 1
    stats = {}
    for stat in GUILD_PRIMARY_STATS.get(key, ["strength"]):
        stats[stat] = int(math.floor(steps / 3.0)) + (1 if level >= MAX_GUILD_LEVEL else 0)
    bonuses = {
        "guild": key,
        "guild_level": level,
        "stats": stats,
        "crit_pct": steps // 3,
        "perks": [text for lvl, text in GUILD_LEVEL_PERKS if level >= lvl],
    }
    if key in CASTER_GUILDS:
        bonuses["spellpower_pct"] = steps // 2
        bonuses["mana_regen_pct"] = steps // 3
        bonuses["stamina_regen_pct"] = steps // 6
    else:
        bonuses["spellpower_pct"] = steps // 6
        bonuses["stamina_regen_pct"] = steps // 3
        bonuses["mana_regen_pct"] = steps // 6
    return bonuses


def next_guild_level_milestone(player_state, guild_key=None):
    """What the next Guild Level needs, or None at Guild Level 30."""
    key = resolve_guild_key(guild_key) if guild_key else (player_state.get("guild") or "Adventurer")
    level = calculate_guild_level(player_state, key)
    if level >= MAX_GUILD_LEVEL:
        return None
    nxt = level + 1
    uses = guild_uses(player_state, key)
    trained = guild_trained_pct(player_state, key)
    need_uses = uses_required_for_guild_level(nxt)
    need_pct = trained_pct_required_for_guild_level(nxt)
    return {
        "next_level": nxt,
        "uses_required": need_uses,
        "uses_remaining": max(0, need_uses - uses),
        "trained_pct_required": need_pct,
        "trained_pct_remaining": max(0, need_pct - trained),
    }


# ======================================================================
# 5. Bound item look display
# ======================================================================

def _wrap(text, indent=""):
    return textwrap.wrap(text, width=PAGE_WIDTH, initial_indent=indent,
                         subsequent_indent=indent) or [indent.rstrip()]


def _bar(pct, width=20):
    pct = max(0, min(100, int(pct)))
    filled = int(round(width * pct / 100.0))
    return "[" + "#" * filled + "." * (width - filled) + "]"


def format_guild_item_look(player_state, guild_key=None):
    """Render the bound guild item as a 78 column telnet display."""
    key = resolve_guild_key(guild_key) if guild_key else (player_state.get("guild") or "Adventurer")
    if key is None or key not in BOUND_GUILD_ITEMS:
        return "You have no bound guild item like that."
    spec = BOUND_GUILD_ITEMS[key]
    level = calculate_guild_level(player_state, key)
    trained = guild_trained_pct(player_state, key)
    uses = guild_uses(player_state, key)
    bonuses = get_guild_level_bonuses(player_state, key)
    order = guild_order_of(key) or ""

    rule = "=" * PAGE_WIDTH
    thin = "-" * PAGE_WIDTH
    lines = [rule]
    title = spec["name"]
    right = key
    pad = max(1, PAGE_WIDTH - len(title) - len(right))
    lines.append(title + " " * pad + right)
    lines.append(rule)
    lines.extend(_wrap(spec["desc"]))
    lines.append(thin)

    if spec["slot"] == DAGGER_SLOT:
        slot_text = "Slot: off hand (a bound weapon slot). Your main hand stays free for another weapon."
    else:
        slot_text = "Slot: guild emblem (a dedicated slot that takes no armor or weapon slot)."
    lines.extend(_wrap(slot_text))
    lines.append("Bound: yes. It cannot be dropped, sold, or unequipped.")
    if order:
        lines.append("Order: %s" % order)
    lines.append(thin)

    lines.append("Guild Level:        %d of %d" % (level, MAX_GUILD_LEVEL))
    lines.append("Guild Trained:      %s %d%%" % (_bar(trained), trained))
    lines.append("Skill/Spell Uses:   %s" % format(uses, ","))
    lines.append(thin)

    lines.append("Active Bonuses:")
    stat_bits = ["%s +%d" % (s.capitalize(), v) for s, v in sorted(bonuses["stats"].items())]
    stat_bits.append("Crit +%d%%" % bonuses["crit_pct"])
    stat_bits.append("Spellpower +%d%%" % bonuses["spellpower_pct"])
    stat_bits.append("Stamina regen +%d%%" % bonuses["stamina_regen_pct"])
    stat_bits.append("Mana regen +%d%%" % bonuses["mana_regen_pct"])
    lines.extend(_wrap(", ".join(stat_bits), indent="  "))
    if bonuses["perks"]:
        for perk in bonuses["perks"]:
            lines.extend(_wrap(perk, indent="  * "))
    else:
        lines.append("  No guild perks yet. Reach Guild Level 5 for the first.")
    lines.extend(_wrap("Guild perk: " + spec["perk"], indent="  "))
    lines.append(thin)

    nxt = next_guild_level_milestone(player_state, key)
    if nxt is None:
        lines.append("Next: You have reached the highest Guild Level.")
    else:
        lines.extend(_wrap("Next: Guild Level %d needs %s total uses (%s to go) and %d%% of the guild trained."
                           % (nxt["next_level"], format(nxt["uses_required"], ","),
                              format(nxt["uses_remaining"], ","), nxt["trained_pct_required"])))
    lines.append(rule)

    # Safety: never exceed the telnet width.
    out = []
    for line in lines:
        if len(line) <= PAGE_WIDTH:
            out.append(line)
        else:
            out.extend(_wrap(line))
    return "\n".join(out)
