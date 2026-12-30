"""
Crown of the Storm Titans: an upper-mid tier sky-peak zone (levels 42 to 50).

Windswept switchback ridges, copper-plated lightning-rod spires, cloud-shelf
terraces, the elliptical Thunder-Forged Colosseum, sealed Ancient Titan Vaults,
and the Tempest Apex. Tuned for veteran soloists and coordinated parties
pushing 800,000 to 3,000,000 XP per kill on the road toward higher realms.

Standalone, idempotent module: call ensure_storm_titan_crown_area() to build
or sync all 58 rooms, exits, monsters, quest NPCs, respawn script, and
achievements.

Zero em dashes or en dashes. Metric units. No hard wraps in prose.
"""

from __future__ import annotations

import random
import time
from typing import Any

from django.db import OperationalError, connection, transaction
from evennia.objects.models import ObjectDB
from evennia.prototypes import spawner
from evennia.scripts.models import ScriptDB
from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_object, create_script
from evennia.utils.search import search_object_by_tag

AREA_ID = "storm_titan_crown"
AREA_NAME = "Crown of the Storm Titans"
TIER_LABEL = "Upper-Mid Tier Sky-Peaks"
LEVEL_RANGE = (42, 50)
XP_RANGE = (800000, 3000000)

ENTRY_ROOM_ID = "stc_base_camp_cairn"
EXTERNAL_ANCHOR_IDS = ("io_pinewood_edge", "io_crossroads", "io_bandit_camp")
EXTERNAL_ENTRY_DIR = "ascent"
EXTERNAL_RETURN_DIR = "descend"

ROOM_TAG_CAT = "stc_room"
EXIT_TAG_CAT = "stc_exit"
MOB_TAG_CAT = "stc_mob"
NPC_TAG_CAT = "stc_npc"
RESPAWN_SCRIPT_KEY = "stc_respawner"

DEFAULT_RESPAWN_SECONDS = 240
MINIBOSS_RESPAWN_SECONDS = 480
BOSS_RESPAWN_SECONDS = 720


# ---------------------------------------------------------------------------
# 1. Stolen Classic Mechanics Registry & Runtime Hooks
# ---------------------------------------------------------------------------

MECHANIC_SPECS: dict[str, dict[str, Any]] = {
    "extra_fast": {
        "source": "Diablo 2",
        "label": "Extra Fast",
        "summary": "Gale-assisted strike speed grants a chance for an immediate bonus hit at 70% damage.",
        "proc_chance": 0.35,
    },
    "chain_lightning": {
        "source": "World of Warcraft",
        "label": "Chain Lightning",
        "summary": "Arcs lightning across up to four party members, amplifying voltage with each jump.",
        "jumps": 4,
    },
    "grab_toss": {
        "source": "Dark Souls",
        "label": "Sky-Talon Grab-Toss",
        "summary": "Lifts a defender off the granite and slams them back down, staggering them for 1 round.",
        "proc_chance": 0.24,
    },
    "bleeding_stacks": {
        "source": "Path of Exile",
        "label": "Bleeding Stacks",
        "summary": "Stacks jagged wind-rend wounds (up to 5) that punish movement with extra bleed damage.",
        "per_stack_dmg": 40,
        "max_stacks": 5,
    },
    "proximity_shield": {
        "source": "Path of Exile",
        "label": "Storm-Cage Proximity Shield",
        "summary": "Ionized wind-wall cuts ranged and distant spell hits by 45% until attackers close in.",
        "ranged_reduction": 0.45,
    },
    "spell_reflect": {
        "source": "World of Warcraft",
        "label": "Copper-Grounding Spell Reflect",
        "summary": "Periodically activates a grounding coil that bounces 60% of incoming spell damage back.",
        "reflect_pct": 0.60,
    },
    "healer_priority": {
        "source": "World of Warcraft",
        "label": "Healer Priority Target",
        "summary": "Channels storm-mending onto the most injured titan or ally in the room unless interrupted.",
        "heal_pct": 0.15,
    },
    "multishot": {
        "source": "Diablo 2",
        "label": "Thunder-Javelin Multishot",
        "summary": "Hurls a spread of three crackling javelins that pierce multiple party members simultaneously.",
        "targets": 3,
    },
    "frost_nova_on_death": {
        "source": "Diablo 2",
        "label": "Squall-Frost Nova on Death",
        "summary": "Explodes on death in a high-altitude hailburst dealing heavy cold damage to the room.",
        "aoe_dmg": 260,
    },
    "mana_burn": {
        "source": "Diablo 2",
        "label": "Static Mana Burn",
        "summary": "Shorts out a target's spell points on hit with crackling discharge.",
        "sp_drain": 58,
    },
    "delayed_overhead_slam": {
        "source": "Dark Souls",
        "label": "Titan Delayed Overhead Slam",
        "summary": "Telegraphs a massive wind-up for one round before bringing down a 2.25x thunderous crush.",
        "slam_mult": 2.25,
    },
    "poise_break_stagger": {
        "source": "Dark Souls",
        "label": "Poise-Break Stagger",
        "summary": "Heavy focused damage breaks the titan's stance, exposing a 1-round stagger taking +35% damage.",
        "stagger_bonus": 0.35,
    },
    "conviction_aura": {
        "source": "Diablo 2",
        "label": "Tempest Conviction Aura",
        "summary": "Strips 30% elemental resistance from everyone on the peak while active.",
        "res_penalty": 0.30,
    },
    "fear": {
        "source": "World of Warcraft",
        "label": "Thunderclap Dread (Fear)",
        "summary": "Deafening thunder-roar breaks active chants and rattles a party member's nerve.",
        "proc_chance": 0.25,
    },
    "volatile_flameblood": {
        "source": "Path of Exile",
        "label": "Voltaic Flameblood Surge",
        "summary": "Releases a tracking ball-lightning orb on death that bursts for heavy shock damage.",
        "orb_dmg": 310,
    },
    "meteor_telegraph": {
        "source": "World of Warcraft",
        "label": "Skyfall Meteor Telegraph",
        "summary": "Marks the summit with a blazing sky-pillar; party members must stack to split the impact.",
        "total_dmg": 900,
    },
}


def trigger_combat_round(mob, target, party=None, rng=None) -> list[dict[str, Any]]:
    """Execute one combat round of stolen mechanics for a Crown of the Storm Titans monster."""
    rng = rng or random
    mechs = list(getattr(mob.db, "area_mechanics", None) or [])
    party_list = list(party) if party else ([target] if target else [])
    events: list[dict[str, Any]] = []
    base_dmg = int(getattr(mob.db, "dmg_max", 240) or 240)

    if "conviction_aura" in mechs:
        events.append({
            "mechanic": "conviction_aura",
            "res_penalty": MECHANIC_SPECS["conviction_aura"]["res_penalty"],
            "message": f"{mob.key} crackles with a Tempest Conviction Aura, stripping elemental resistance.",
        })

    if "delayed_overhead_slam" in mechs:
        if getattr(mob.db, "slam_primed", False):
            mob.db.slam_primed = False
            dmg = int(base_dmg * MECHANIC_SPECS["delayed_overhead_slam"]["slam_mult"])
            events.append({
                "mechanic": "delayed_overhead_slam",
                "phase": "impact",
                "damage": dmg,
                "message": f"{mob.key} crashes its delayed overhead slam into the granite for {dmg} damage!",
            })
        elif rng.random() < 0.35:
            mob.db.slam_primed = True
            events.append({
                "mechanic": "delayed_overhead_slam",
                "phase": "telegraph",
                "damage": 0,
                "message": f"{mob.key} heaves its thunder-weapon skyward, telegraphing an earth-splitting slam.",
            })

    if "meteor_telegraph" in mechs:
        if getattr(mob.db, "meteor_primed", False):
            mob.db.meteor_primed = False
            split = max(1, len(party_list))
            per_target = int(MECHANIC_SPECS["meteor_telegraph"]["total_dmg"] / split)
            events.append({
                "mechanic": "meteor_telegraph",
                "phase": "impact",
                "damage_each": per_target,
                "targets": split,
                "message": f"A Skyfall pillar slams the summit, dealing {per_target} lightning-fire damage to each of {split} defenders.",
            })
        elif rng.random() < 0.30:
            mob.db.meteor_primed = True
            events.append({
                "mechanic": "meteor_telegraph",
                "phase": "telegraph",
                "message": f"{mob.key} calls down a glowing Skyfall beacon. Stack together to split the blast!",
            })

    if "chain_lightning" in mechs and party_list:
        jumps = min(len(party_list), MECHANIC_SPECS["chain_lightning"]["jumps"])
        dmg = max(1, int(base_dmg * 0.90))
        events.append({
            "mechanic": "chain_lightning",
            "jumps": jumps,
            "damage_each": dmg,
            "message": f"{mob.key} casts Chain Lightning, leaping across {jumps} defenders for {dmg} lightning damage.",
        })

    if "bleeding_stacks" in mechs and target is not None:
        cur = int(getattr(target.db, "crown_bleed_stacks", 0) or 0)
        nxt = min(MECHANIC_SPECS["bleeding_stacks"]["max_stacks"], cur + 1)
        target.db.crown_bleed_stacks = nxt
        dot = nxt * MECHANIC_SPECS["bleeding_stacks"]["per_stack_dmg"]
        events.append({
            "mechanic": "bleeding_stacks",
            "stacks": nxt,
            "damage": dot,
            "message": f"{mob.key} tears into {target.key}, raising Bleeding to {nxt} stacks ({dot} bleed damage).",
        })

    if "spell_reflect" in mechs and rng.random() < 0.30:
        mob.db.spell_reflect_active = True
        events.append({
            "mechanic": "spell_reflect",
            "reflect_pct": MECHANIC_SPECS["spell_reflect"]["reflect_pct"],
            "message": f"{mob.key} energizes a copper grounding arc that reflects incoming spells.",
        })

    if "extra_fast" in mechs and rng.random() < MECHANIC_SPECS["extra_fast"]["proc_chance"]:
        bonus = max(1, int(base_dmg * 0.70))
        events.append({
            "mechanic": "extra_fast",
            "damage": bonus,
            "message": f"{mob.key} rides a tailwind in an Extra Fast rush for {bonus} bonus damage.",
        })

    if "mana_burn" in mechs and target is not None:
        drain = MECHANIC_SPECS["mana_burn"]["sp_drain"]
        events.append({
            "mechanic": "mana_burn",
            "sp_drain": drain,
            "message": f"{mob.key} shorts out {drain} spell points from {target.key} in a shower of blue sparks.",
        })

    if "multishot" in mechs and party_list:
        hits = party_list[: MECHANIC_SPECS["multishot"]["targets"]]
        dmg = max(1, int(base_dmg * 0.68))
        events.append({
            "mechanic": "multishot",
            "targets": len(hits),
            "damage_each": dmg,
            "message": f"{mob.key} hurls a Multishot fan of thunder javelins across {len(hits)} targets for {dmg} each.",
        })

    if "fear" in mechs and rng.random() < MECHANIC_SPECS["fear"]["proc_chance"]:
        events.append({
            "mechanic": "fear",
            "interrupts_chant": True,
            "message": f"{mob.key} unleashes a deafening thunderclap, snapping active chants.",
        })

    if "grab_toss" in mechs and target is not None and rng.random() < MECHANIC_SPECS["grab_toss"]["proc_chance"]:
        events.append({
            "mechanic": "grab_toss",
            "stagger_rounds": 1,
            "message": f"{mob.key} snatches {target.key} skyward and slams them back onto the ridge.",
        })

    if "healer_priority" in mechs:
        heal = max(1, int((getattr(mob.db, "max_hp", 6000) or 6000) * MECHANIC_SPECS["healer_priority"]["heal_pct"]))
        events.append({
            "mechanic": "healer_priority",
            "heal_amount": heal,
            "message": f"{mob.key} calls a revitalizing gust, restoring {heal} HP to the most injured ally.",
        })

    return events


def trigger_on_damaged(mob, attacker, dmg: int, dmg_type: str = "physical", is_ranged: bool = False) -> dict[str, Any]:
    """Apply elemental vulnerabilities, resistances, proximity shield, spell reflect, and poise break."""
    mechs = list(getattr(mob.db, "area_mechanics", None) or [])
    vulns = dict(getattr(mob.db, "vulnerabilities", None) or {})
    resists = dict(getattr(mob.db, "resistances", None) or {})
    out = float(dmg)
    reflected = 0
    staggered = False

    if dmg_type in vulns:
        out *= float(vulns[dmg_type])
    elif dmg_type in resists:
        out *= max(0.1, 1.0 - float(resists[dmg_type]))

    if "proximity_shield" in mechs and is_ranged:
        out *= 1.0 - MECHANIC_SPECS["proximity_shield"]["ranged_reduction"]

    if "spell_reflect" in mechs and getattr(mob.db, "spell_reflect_active", False) and dmg_type != "physical":
        reflected = max(1, int(out * MECHANIC_SPECS["spell_reflect"]["reflect_pct"]))
        mob.db.spell_reflect_active = False

    if "poise_break_stagger" in mechs:
        if getattr(mob.db, "poise_staggered", False):
            out *= 1.0 + MECHANIC_SPECS["poise_break_stagger"]["stagger_bonus"]
            mob.db.poise_staggered = False
        else:
            poise_pool = int(getattr(mob.db, "poise_damage", 0) or 0) + int(out)
            threshold = max(650, int((getattr(mob.db, "max_hp", 8000) or 8000) * 0.18))
            if poise_pool >= threshold:
                mob.db.poise_damage = 0
                mob.db.poise_staggered = True
                staggered = True
            else:
                mob.db.poise_damage = poise_pool

    return {
        "final_damage": max(1, int(round(out))),
        "reflected_damage": reflected,
        "poise_broken": staggered,
    }


def trigger_on_death(mob, killer=None, party=None) -> list[dict[str, Any]]:
    """Run on-death mechanics such as Squall-Frost Nova and Voltaic Flameblood Surge."""
    mechs = list(getattr(mob.db, "area_mechanics", None) or [])
    events: list[dict[str, Any]] = []
    if "frost_nova_on_death" in mechs:
        events.append({
            "mechanic": "frost_nova_on_death",
            "damage": MECHANIC_SPECS["frost_nova_on_death"]["aoe_dmg"],
            "dmg_type": "cold",
            "message": f"{mob.key} collapses in a Squall-Frost Nova, blasting the ridge with razor hail!",
        })
    if "volatile_flameblood" in mechs:
        events.append({
            "mechanic": "volatile_flameblood",
            "damage": MECHANIC_SPECS["volatile_flameblood"]["orb_dmg"],
            "dmg_type": "lightning",
            "message": f"A Voltaic Flameblood sphere breaks free from {mob.key} and detonates in blinding plasma!",
        })
    return events


# ---------------------------------------------------------------------------
# 2. Monster Roster (13 species, L42 to L50, 800,000 to 3,000,000 XP)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    "gale_harpy_skirmisher": {
        "key": "a gale harpy skirmisher",
        "short_name": "gale harpy",
        "aliases": ["harpy", "gale harpy", "skirmisher"],
        "level": 42,
        "max_hp": 5800,
        "dmg_min": 146,
        "dmg_max": 218,
        "xp_reward": 800000,
        "gold_min": 1750,
        "gold_max": 2650,
        "aggro": True,
        "attack_verb": "slashes",
        "mechanics": ["extra_fast"],
        "vulnerabilities": {"fire": 1.40, "poison": 1.35},
        "resistances": {"lightning": 0.50, "cold": 0.35},
        "loot_chance": 0.30,
        "loot_pool": ["crown_common"],
        "desc": (
            "A razor-feathered sky-raider riding the ridge thermals with bronze talon-guards "
            "and a shrieking dive that lands twice before most shields come up."
        ),
    },
    "tempest_spark_weaver": {
        "key": "a tempest spark-weaver",
        "short_name": "spark-weaver",
        "aliases": ["weaver", "spark-weaver", "tempest weaver"],
        "level": 43,
        "max_hp": 6200,
        "dmg_min": 154,
        "dmg_max": 230,
        "xp_reward": 920000,
        "gold_min": 1950,
        "gold_max": 2950,
        "aggro": True,
        "attack_verb": "arcs",
        "mechanics": ["chain_lightning"],
        "vulnerabilities": {"acid": 1.40, "physical": 1.30},
        "resistances": {"lightning": 0.75, "cold": 0.40},
        "loot_chance": 0.32,
        "loot_pool": ["crown_jewelry"],
        "desc": (
            "A slender storm-mage draped in braided copper wire that forks blue lightning "
            "from one crowded defender straight into the next."
        ),
    },
    "storm_eagle_matriarch": {
        "key": "a storm-eagle matriarch",
        "short_name": "storm-eagle",
        "aliases": ["eagle", "storm-eagle", "matriarch"],
        "level": 43,
        "max_hp": 6700,
        "dmg_min": 162,
        "dmg_max": 244,
        "xp_reward": 1020000,
        "gold_min": 2150,
        "gold_max": 3250,
        "aggro": True,
        "attack_verb": "rends",
        "mechanics": ["grab_toss", "bleeding_stacks"],
        "vulnerabilities": {"fire": 1.35, "poison": 1.35},
        "resistances": {"lightning": 0.55, "cold": 0.45},
        "loot_chance": 0.34,
        "loot_pool": ["crown_common", "crown_weapons"],
        "desc": (
            "A six-metre raptor nesting on the cloud-shelf terraces. Its steel-grey "
            "talons can lift a plated fighter off the cliff and drop them hard."
        ),
    },
    "copper_spire_warden": {
        "key": "a copper-spire warden",
        "short_name": "spire warden",
        "aliases": ["warden", "spire warden", "copper warden"],
        "level": 44,
        "max_hp": 7400,
        "dmg_min": 170,
        "dmg_max": 256,
        "xp_reward": 1150000,
        "gold_min": 2400,
        "gold_max": 3600,
        "aggro": True,
        "attack_verb": "impales",
        "mechanics": ["proximity_shield", "spell_reflect"],
        "vulnerabilities": {"acid": 1.45, "fire": 1.25},
        "resistances": {"lightning": 0.75, "physical": 0.30},
        "loot_chance": 0.36,
        "loot_pool": ["crown_armor"],
        "quest_drop": ("copper_grounding_coil", 0.55),
        "desc": (
            "A bronze-armored sentinel welded to a humming lightning-rod halberd. "
            "Static domes deflect distant blasts while its grounding ring mirrors reckless spells."
        ),
    },
    "cloud_mender_oracle": {
        "key": "a cloud-mender oracle",
        "short_name": "cloud-mender",
        "aliases": ["oracle", "mender", "cloud-mender"],
        "level": 45,
        "max_hp": 6900,
        "dmg_min": 176,
        "dmg_max": 264,
        "xp_reward": 1280000,
        "gold_min": 2650,
        "gold_max": 4000,
        "aggro": True,
        "attack_verb": "chastises",
        "mechanics": ["healer_priority", "chain_lightning"],
        "vulnerabilities": {"poison": 1.45, "physical": 1.30},
        "resistances": {"holy": 0.50, "lightning": 0.60},
        "loot_chance": 0.38,
        "loot_pool": ["crown_jewelry"],
        "desc": (
            "A silver-masked titan priestess weaving warm updrafts to knit shattered "
            "stone and torn flesh across the whole ridge."
        ),
    },
    "thunder_javelin_titan": {
        "key": "a thunder-javelin titan",
        "short_name": "javelin titan",
        "aliases": ["titan", "javelin titan", "thunder titan"],
        "level": 46,
        "max_hp": 8100,
        "dmg_min": 186,
        "dmg_max": 278,
        "xp_reward": 1450000,
        "gold_min": 3000,
        "gold_max": 4500,
        "aggro": True,
        "attack_verb": "skewers",
        "mechanics": ["multishot", "extra_fast"],
        "vulnerabilities": {"cold": 1.35, "acid": 1.35},
        "resistances": {"lightning": 0.70, "fire": 0.35},
        "loot_chance": 0.40,
        "loot_pool": ["crown_weapons"],
        "desc": (
            "A three-metre sky-warrior carrying a quiver of solid copper javelins "
            "that fork into three whistling bolts the instant they leave his fist."
        ),
    },
    "frost_squall_elemental": {
        "key": "a frost-squall elemental",
        "short_name": "frost-squall",
        "aliases": ["squall", "elemental", "frost-squall"],
        "level": 46,
        "max_hp": 7800,
        "dmg_min": 192,
        "dmg_max": 286,
        "xp_reward": 1600000,
        "gold_min": 3250,
        "gold_max": 4900,
        "aggro": True,
        "attack_verb": "freezes",
        "mechanics": ["frost_nova_on_death", "mana_burn"],
        "vulnerabilities": {"fire": 1.50, "acid": 1.25},
        "resistances": {"cold": 0.80, "lightning": 0.50},
        "loot_chance": 0.42,
        "loot_pool": ["crown_jewelry", "crown_armor"],
        "desc": (
            "A swirling column of high-altitude sleet and blue static that drinks "
            "spell energy and bursts into razor hail when felled."
        ),
    },
    "colosseum_gladiator_titan": {
        "key": "a colosseum gladiator titan",
        "short_name": "gladiator titan",
        "aliases": ["gladiator", "gladiator titan", "colosseum titan"],
        "level": 47,
        "max_hp": 9600,
        "dmg_min": 204,
        "dmg_max": 306,
        "xp_reward": 1780000,
        "gold_min": 3600,
        "gold_max": 5400,
        "aggro": True,
        "attack_verb": "crushes",
        "mechanics": ["delayed_overhead_slam", "poise_break_stagger", "bleeding_stacks"],
        "vulnerabilities": {"psionic": 1.40, "poison": 1.35},
        "resistances": {"physical": 0.35, "lightning": 0.55},
        "loot_chance": 0.44,
        "loot_pool": ["crown_armor", "crown_weapons"],
        "desc": (
            "A scarred arena veteran clad in thunder-scored bronze greaves and hoisting "
            "a notched greatsword tall enough to bridge a gatehouse."
        ),
    },
    "vault_runekeeper": {
        "key": "an ancient vault runekeeper",
        "short_name": "vault runekeeper",
        "aliases": ["runekeeper", "vault runekeeper"],
        "level": 48,
        "max_hp": 9200,
        "dmg_min": 212,
        "dmg_max": 318,
        "xp_reward": 1980000,
        "gold_min": 4000,
        "gold_max": 6000,
        "aggro": True,
        "attack_verb": "smites",
        "mechanics": ["conviction_aura", "fear", "mana_burn"],
        "vulnerabilities": {"physical": 1.35, "poison": 1.35},
        "resistances": {"holy": 0.55, "psionic": 0.55, "lightning": 0.60},
        "loot_chance": 0.46,
        "loot_pool": ["crown_jewelry"],
        "desc": (
            "A towering bronze-robed custodian guarding the Titan Vaults with booming "
            "thunder-chants that strip wards and scatter concentration."
        ),
    },
    "voltaic_colossus": {
        "key": "a voltaic colossus",
        "short_name": "voltaic colossus",
        "aliases": ["colossus", "voltaic colossus"],
        "level": 48,
        "max_hp": 11200,
        "dmg_min": 222,
        "dmg_max": 334,
        "xp_reward": 2180000,
        "gold_min": 4400,
        "gold_max": 6600,
        "aggro": True,
        "attack_verb": "obliterates",
        "mechanics": ["volatile_flameblood", "chain_lightning", "proximity_shield"],
        "vulnerabilities": {"acid": 1.45, "cold": 1.30},
        "resistances": {"lightning": 0.85, "physical": 0.30},
        "loot_chance": 0.50,
        "loot_pool": ["crown_armor", "crown_weapons"],
        "quest_drop": ("copper_grounding_coil", 0.70),
        "desc": (
            "A five-metre titan golem built from stacked copper coils and living storm-quartz. "
            "When its core ruptures, a chasing sphere of ball-lightning breaks loose."
        ),
    },
    "aethel_storm_valkyrie": {
        "key": "Aethel, the Storm Valkyrie",
        "short_name": "Aethel",
        "aliases": ["aethel", "valkyrie", "storm valkyrie"],
        "proper_name": True,
        "is_miniboss": True,
        "level": 49,
        "max_hp": 16500,
        "dmg_min": 240,
        "dmg_max": 360,
        "xp_reward": 2500000,
        "gold_min": 6200,
        "gold_max": 9200,
        "aggro": True,
        "attack_verb": "lances",
        "mechanics": ["chain_lightning", "healer_priority", "extra_fast", "multishot"],
        "vulnerabilities": {"poison": 1.35, "fire": 1.30},
        "resistances": {"lightning": 0.75, "holy": 0.50},
        "loot_chance": 1.0,
        "loot_pool": ["crown_boss"],
        "quest_drop": ("aethel_wing_crest", 1.0),
        "desc": (
            "Winged in hammered silver-bronze and haloed by crackling cloud-wisps, "
            "Aethel patrols the high spires at blinding speed, mending allies mid-flight."
        ),
    },
    "vornak_colosseum_champion": {
        "key": "Vornak, the Colosseum Champion",
        "short_name": "Vornak",
        "aliases": ["vornak", "champion", "colosseum champion"],
        "proper_name": True,
        "is_miniboss": True,
        "level": 50,
        "max_hp": 19500,
        "dmg_min": 256,
        "dmg_max": 384,
        "xp_reward": 2750000,
        "gold_min": 7400,
        "gold_max": 11000,
        "aggro": True,
        "attack_verb": "cleaves",
        "mechanics": ["delayed_overhead_slam", "grab_toss", "poise_break_stagger", "bleeding_stacks"],
        "vulnerabilities": {"psionic": 1.35, "cold": 1.30},
        "resistances": {"physical": 0.40, "lightning": 0.60},
        "loot_chance": 1.0,
        "loot_pool": ["crown_boss"],
        "quest_drop": ("vornak_arena_laurel", 1.0),
        "desc": (
            "Undefeated over three centuries of titan trials, Vornak stands four metres "
            "tall in the Thunder-Forged Colosseum with a twin-headed war-axe resting on one shoulder."
        ),
    },
    "thuron_crown_sovereign": {
        "key": "Thuron, Sovereign of the Crown",
        "short_name": "Thuron",
        "aliases": ["thuron", "sovereign", "storm sovereign", "crown sovereign"],
        "proper_name": True,
        "is_boss": True,
        "level": 50,
        "max_hp": 25000,
        "dmg_min": 274,
        "dmg_max": 412,
        "xp_reward": 3000000,
        "gold_min": 9500,
        "gold_max": 14500,
        "aggro": True,
        "attack_verb": "thunders",
        "mechanics": ["chain_lightning", "meteor_telegraph", "conviction_aura", "spell_reflect", "poise_break_stagger"],
        "vulnerabilities": {"acid": 1.35, "poison": 1.30},
        "resistances": {"lightning": 0.85, "cold": 0.50, "holy": 0.45},
        "loot_chance": 1.0,
        "loot_pool": ["crown_boss"],
        "quest_drop": ("thuron_storm_diadem", 1.0),
        "desc": (
            "The ancient Storm Titan king waits atop the Tempest Apex between four "
            "blazing copper pylons. Every breath draws cloud-banks into a roaring vortex."
        ),
    },
}


# ---------------------------------------------------------------------------
# 3. Magic Loot Catalog & Drop Tables
# ---------------------------------------------------------------------------

def _make_item(slug: str, key: str, category: str, slot: str | None, bonuses: dict[str, int], price: int, desc: str, aliases: list[str], extra: dict[str, Any] | None = None) -> dict[str, Any]:
    bonus_parts = [f"+{v} {k}" for k, v in bonuses.items()]
    attrs: dict[str, Any] = {
        "category": category,
        "slot": slot,
        "magic": True,
        "jewel_bonuses": dict(bonuses),
        "stats_text": "Bonuses: " + ", ".join(bonus_parts) + "." if bonus_parts else "Storm Titan relic.",
        "price": price,
        "value": price,
        "weight": 0.9 if category != "general" else 0.2,
        "desc": desc,
        "area_item_slug": slug,
        "area_id": AREA_ID,
    }
    if extra:
        attrs.update(extra)
    return {"slug": slug, "key": key, "aliases": aliases, "attrs": attrs}


ITEMS: dict[str, dict[str, Any]] = {
    "thunder_javelin_spear": _make_item(
        "thunder_javelin_spear", "a thunder-forged copper spear", "weapon", "weapon",
        {"STR": 5, "DEX": 5}, 5200,
        "A balanced throwing-and-thrusting spear whose copper head crackles whenever rain touches it.",
        ["copper spear", "thunder spear", "spear"],
        {"weapon_type": "spear", "dmg_min": 32, "dmg_max": 48},
    ),
    "gladiator_titan_cleaver": _make_item(
        "gladiator_titan_cleaver", "a colosseum titan greatsword", "weapon", "weapon",
        {"STR": 7, "CON": 4, "HP": 80}, 6200,
        "An arena-tested bronze-steel blade heavy enough to test any shield wall.",
        ["titan greatsword", "cleaver", "greatsword"],
        {"weapon_type": "sword", "dmg_min": 38, "dmg_max": 58, "two_handed": True},
    ),
    "copper_spire_plate": _make_item(
        "copper_spire_plate", "copper-grounded spire armor", "armor", "torso",
        {"CON": 6, "AC": 10, "HP": 110}, 6800,
        "Layered storm-bronze breastplate braided with grounding wire that channels lightning harmlessly into stone.",
        ["spire armor", "copper armor", "plate"],
    ),
    "gale_harpy_boots": _make_item(
        "gale_harpy_boots", "gale-stride ridge boots", "armor", "feet",
        {"DEX": 5, "CON": 3, "AC": 5}, 4600,
        "Soft mountain-leather boots shod with bronze crampons that grip wet granite in a hurricane.",
        ["ridge boots", "gale boots", "boots"],
    ),
    "spark_weaver_ring": _make_item(
        "spark_weaver_ring", "a tempest spark-weaver ring", "armor", "finger",
        {"INT": 6, "WIS": 4, "SP": 75}, 5400,
        "Twisted storm-copper band inlaid with a chip of blue quartz that sharpens lightning chants.",
        ["spark ring", "weaver ring", "ring"],
        {"jewelry": True, "jewelry_kind": "ring"},
    ),
    "vault_runekeeper_amulet": _make_item(
        "vault_runekeeper_amulet", "an ancient vault runekeeper amulet", "armor", "amulet",
        {"INT": 6, "WIS": 6, "SP": 90}, 6400,
        "A heavy bronze disc carved with sealing runes from the Titan Vaults.",
        ["runekeeper amulet", "vault amulet", "amulet"],
        {"jewelry": True, "jewelry_kind": "amulet"},
    ),
    "squall_hail_charm": _make_item(
        "squall_hail_charm", "a frozen squall-core charm", "general", None,
        {"CON": 5, "WIS": 4, "HP": 70, "SP": 50}, 5100,
        "An unmelting icicle wrapped in copper filament that keeps its bearer calm in high-altitude gales.",
        ["squall charm", "hail charm", "charm"],
        {"jewelry": True, "jewelry_kind": "charm"},
    ),
    "aethel_storm_lance": _make_item(
        "aethel_storm_lance", "Aethel's Silver-Bronze Lance", "weapon", "weapon",
        {"DEX": 7, "STR": 6, "INT": 4, "SP": 65}, 9800,
        "The Valkyrie's slender storm-lance, humming with high-altitude charge on every thrust.",
        ["storm lance", "aethel lance", "lance"],
        {"weapon_type": "spear", "dmg_min": 42, "dmg_max": 64},
    ),
    "vornak_champion_waraxe": _make_item(
        "vornak_champion_waraxe", "Vornak's Thunder-Colosseum Waraxe", "weapon", "weapon",
        {"STR": 9, "CON": 6, "HP": 120}, 11200,
        "A twin-headed titan war-axe notched by three centuries of arena duels.",
        ["champion waraxe", "vornak axe", "waraxe"],
        {"weapon_type": "axe", "dmg_min": 48, "dmg_max": 74, "two_handed": True},
    ),
    "thuron_tempest_charm": _make_item(
        "thuron_tempest_charm", "Thuron's Crown-Pylon Charm", "general", None,
        {"STR": 5, "DEX": 5, "INT": 5, "WIS": 5, "HP": 100, "SP": 100}, 13500,
        "A miniature copper storm-pylon broken from Thuron's summit altar, pulsing with upper-mid titan might.",
        ["pylon charm", "tempest charm", "thuron charm"],
        {"jewelry": True, "jewelry_kind": "charm"},
    ),
    "copper_grounding_coil": _make_item(
        "copper_grounding_coil", "a copper grounding coil", "general", None,
        {}, 320,
        "A tightly wound spool of storm-bronze wire used to tame rogue lightning spires.",
        ["grounding coil", "coil"],
        {"quest_item": True},
    ),
    "aethel_wing_crest": _make_item(
        "aethel_wing_crest", "Aethel's Silver Wing-Crest", "general", None,
        {}, 600,
        "A feathered bronze crest worn by the Storm Valkyrie.",
        ["wing-crest", "crest"],
        {"quest_item": True},
    ),
    "vornak_arena_laurel": _make_item(
        "vornak_arena_laurel", "Vornak's Bronze Arena Laurel", "general", None,
        {}, 700,
        "A battered laurel wreath cast in solid titan bronze.",
        ["arena laurel", "laurel"],
        {"quest_item": True},
    ),
    "thuron_storm_diadem": _make_item(
        "thuron_storm_diadem", "Thuron's Cracked Storm-Diadem", "general", None,
        {}, 950,
        "A heavy copper-and-quartz diadem taken from the Sovereign of the Crown.",
        ["storm-diadem", "diadem"],
        {"quest_item": True},
    ),
}

LOOT_POOLS: dict[str, list[str]] = {
    "crown_common": ["gale_harpy_boots", "squall_hail_charm", "spark_weaver_ring"],
    "crown_armor": ["copper_spire_plate", "gale_harpy_boots"],
    "crown_jewelry": ["spark_weaver_ring", "vault_runekeeper_amulet", "squall_hail_charm"],
    "crown_weapons": ["thunder_javelin_spear", "gladiator_titan_cleaver"],
    "crown_boss": ["aethel_storm_lance", "vornak_champion_waraxe", "thuron_tempest_charm"],
}


def roll_loot(mob_id: str, rng=None) -> list[str]:
    rng = rng or random
    spec = MONSTER_SPECS[mob_id]
    drops: list[str] = []
    qdrop = spec.get("quest_drop")
    if qdrop and rng.random() <= float(qdrop[1]):
        drops.append(qdrop[0])
    if rng.random() <= float(spec.get("loot_chance", 0.32)):
        pools = spec.get("loot_pool") or ["crown_common"]
        pool_name = rng.choice(pools)
        choices = LOOT_POOLS.get(pool_name) or LOOT_POOLS["crown_common"]
        drops.append(rng.choice(choices))
    return drops


def spawn_item(slug: str, location) -> Any:
    spec = ITEMS[slug]
    obj = create_object("typeclasses.items.GameItem", key=spec["key"], location=location)
    for alias in spec.get("aliases") or []:
        obj.aliases.add(alias)
    for k, v in spec["attrs"].items():
        setattr(obj.db, k, v)
    return obj


# ---------------------------------------------------------------------------
# 4. Quests (2) & Achievements (3)
# ---------------------------------------------------------------------------

NPC_SPECS: dict[str, dict[str, Any]] = {
    "storm_watcher_halrik": {
        "key": "Storm-Watcher Halrik",
        "aliases": ["halrik", "watcher", "storm-watcher", "storm-watcher halrik"],
        "room_id": "stc_base_camp_cairn",
        "desc": (
            "A wind-burned mountaineer bundled in oiled wool and copper-grounded boots. "
            "He tracks lightning strikes along the ridge with a brass anemometer."
        ),
    },
    "herald_brisa": {
        "key": "Herald Brisa",
        "aliases": ["brisa", "herald", "herald brisa"],
        "room_id": "stc_colosseum_arch",
        "desc": (
            "A tall arena chronicler wrapped in a storm-blue cloak pinned with bronze "
            "medals. She records every challenger who survives the Thunder-Forged Colosseum."
        ),
    },
}

QUESTS: dict[str, dict[str, Any]] = {
    "ground_the_spires": {
        "id": "ground_the_spires",
        "name": "Ground the Spires",
        "giver": "storm_watcher_halrik",
        "room_id": "stc_base_camp_cairn",
        "level_rec": 45,
        "summary": "Collect 4 copper grounding coils from Copper-Spire Wardens and Voltaic Colossi along the Lightning-Rod Spires.",
        "objectives": [{"item": "copper_grounding_coil", "count": 4}],
        "reward_xp": 2800000,
        "reward_gold": 12000,
        "reward_item": "vault_runekeeper_amulet",
    },
    "trial_of_the_thunder_colosseum": {
        "id": "trial_of_the_thunder_colosseum",
        "name": "Trial of the Thunder Colosseum",
        "giver": "herald_brisa",
        "room_id": "stc_colosseum_arch",
        "level_rec": 49,
        "summary": "Defeat Aethel the Storm Valkyrie, Vornak the Colosseum Champion, and Thuron, Sovereign of the Crown.",
        "objectives": [
            {"item": "aethel_wing_crest", "count": 1},
            {"item": "vornak_arena_laurel", "count": 1},
            {"item": "thuron_storm_diadem", "count": 1},
        ],
        "reward_xp": 5500000,
        "reward_gold": 25000,
        "reward_item": "thuron_tempest_charm",
    },
}

ACHIEVEMENTS: dict[str, dict[str, Any]] = {
    "sky_peak_climber": {
        "name": "Climber of the Storm Crown",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "Storm-Watcher Halrik",
        "how": "Explore at least 25 rooms across the Crown of the Storm Titans.",
        "boon": "+3% experience from giant and elemental monsters",
        "lines": [
            "{name} scaled the gale-scoured switchbacks and walked twenty-five sky-peaks",
            "where even mountain eagles fold their wings.",
        ],
    },
    "lightning_rod_veteran": {
        "name": "Lightning-Rod Veteran",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "Herald Brisa of the Colosseum",
        "how": "Survive Chain Lightning and defeat a Tempest Apex guardian.",
        "boon": "+5% lightning resistance in high-altitude zones",
        "lines": [
            "Blue arcs leapt from copper spire to steel helm, yet {name} held the line",
            "and felled the guardians of the Tempest Apex.",
        ],
    },
    "storm_sovereign_victor": {
        "name": "Victor of the Storm Crown",
        "lifespan": "legendary",
        "tier": "Legendary",
        "issuer": "High Sovereign Valen",
        "how": "Defeat Thuron, Sovereign of the Crown atop the Tempest Apex.",
        "boon": "+4 STR, +4 INT, +45 HP, +45 SP",
        "lines": [
            "Between the four blazing pylons of the Tempest Apex, {name} broke the poise",
            "of Thuron, Sovereign of the Crown, claiming the storm-diadem.",
            "Far higher peaks still wait beyond level fifty, and your legend has begun.",
        ],
    },
}


def register_achievements() -> int:
    from world import achievements as main_ach

    added = 0
    for slug, spec in ACHIEVEMENTS.items():
        if slug not in main_ach.ACHIEVEMENTS:
            main_ach.ACHIEVEMENTS[slug] = dict(spec)
            added += 1
    return added


# ---------------------------------------------------------------------------
# 5. Organic 58-Room Non-Grid Map (Strict Zero 2x2 Cardinal Blocks)
# ---------------------------------------------------------------------------

def _room(title: str, region: str, desc: str, exits: dict[str, str], mobs: list[str] | None = None, landmark: bool = False) -> dict[str, Any]:
    return {
        "title": title,
        "region": region,
        "desc": desc,
        "exits": dict(exits),
        "mobs": list(mobs or []),
        "landmark": landmark,
    }


ROOMS: dict[str, dict[str, Any]] = {
    # --- Sub-zone 1: The Gale-Scoured Ascent (10 rooms) ---
    "stc_base_camp_cairn": _room(
        "Storm-Watcher Base Cairn", "gale_ascent",
        "A wind-sheltered granite hollow marks the treeline's final outpost beneath towering storm clouds. Stacked cairn stones point northeast up a steep switchback trail.",
        {"northeast": "stc_switchback_1", "west": "stc_supply_shelter"},
        mobs=[], landmark=True,
    ),
    "stc_supply_shelter": _room(
        "Copper-Pegged Supply Shelter", "gale_ascent",
        "Heavy waxed canvas lashed to bronze rock-pegs shields spare climbing rope, dry kindling, and grounding boots from the biting sleet.",
        {"east": "stc_base_camp_cairn"},
        mobs=["gale_harpy_skirmisher"],
    ),
    "stc_switchback_1": _room(
        "First Gale Switchback", "gale_ascent",
        "Loose scree rattles down the mountainside as sharp gusts tug at your cloak. Above, copper-plated spires stab straight into the bruised cloud-deck.",
        {"southwest": "stc_base_camp_cairn", "northwest": "stc_switchback_2"},
        mobs=["gale_harpy_skirmisher"],
    ),
    "stc_switchback_2": _room(
        "Second Gale Switchback", "gale_ascent",
        "The path hairpins sharply east around a jutting granite fang. Feathers and bronze talon-scraps litter the snow-dusted rock.",
        {"southeast": "stc_switchback_1", "northeast": "stc_cloud_rope_bridge", "west": "stc_wind_hollow"},
        mobs=["gale_harpy_skirmisher", "tempest_spark_weaver"],
    ),
    "stc_wind_hollow": _room(
        "Whistling Wind-Hollow", "gale_ascent",
        "A smooth bowl scooped from living granite howls like a blown bottle whenever the gale shifts west. Old climbing pitons glint in the back wall.",
        {"east": "stc_switchback_2"},
        mobs=["storm_eagle_matriarch"],
    ),
    "stc_cloud_rope_bridge": _room(
        "Rope-Bridge Over the Cloud-Sea", "gale_ascent",
        "Braided hemp reinforced with copper wire spans a thirty-metre gorge filled with churning white clouds. Every plank hums with static.",
        {"southwest": "stc_switchback_2", "east": "stc_wind_carved_arch"},
        mobs=["gale_harpy_skirmisher"], landmark=True,
    ),
    "stc_wind_carved_arch": _room(
        "The Wind-Carved Arch", "gale_ascent",
        "A monumental natural bridge of pale granite frames the high peaks ahead. From here, copper steps climb north to the Lightning-Rod Spires, a ledge angles east to the Cloud-Shelf Terraces, and a broad road heads southeast.",
        {"west": "stc_cloud_rope_bridge", "north": "stc_spire_causeway", "east": "stc_terrace_step_1", "southeast": "stc_colosseum_road"},
        mobs=["tempest_spark_weaver"], landmark=True,
    ),
    "stc_colosseum_road": _room(
        "Road of Bronze Standards", "gale_ascent",
        "Weathered titan banners flap violently from tall bronze poles lining a sloped stone highway toward the Thunder-Forged Colosseum.",
        {"northwest": "stc_wind_carved_arch", "southeast": "stc_colosseum_arch"},
        mobs=["thunder_javelin_titan"],
    ),
    "stc_ice_ledge_spur": _room(
        "Rime-Crusted Observation Spur", "gale_ascent",
        "A slick finger of blue ice extends out over the cloud-sea, giving a clear sightline across all four lightning spires.",
        {"south": "stc_cloud_rope_bridge"},
        mobs=["frost_squall_elemental"],
    ),
    "stc_harpy_roost_nook": _room(
        "High Harpy Nest-Ledge", "gale_ascent",
        "Tangled mountain-pine branches and stolen bronze buckles fill a wind-scoured ledge just above the first switchback.",
        {"down": "stc_switchback_1"},
        mobs=["gale_harpy_skirmisher", "storm_eagle_matriarch"],
    ),

    # --- Sub-zone 2: The Lightning-Rod Spires (10 rooms, vertical needle towers) ---
    "stc_spire_causeway": _room(
        "Copper-Plated Spire Causeway", "lightning_spires",
        "Broad sheets of riveted green-patina copper pave this ridge, conducting stray arcs cleanly into grounding trenches along both sides.",
        {"south": "stc_wind_carved_arch", "north": "stc_west_spire_base", "northeast": "stc_east_spire_base"},
        mobs=["copper_spire_warden"], landmark=True,
    ),
    "stc_west_spire_base": _room(
        "Base of the West Needle Spire", "lightning_spires",
        "A hollow tower of banded stone and copper ribs rises twenty metres straight into the storm-front. An iron ladder climbs inside the humming shaft.",
        {"south": "stc_spire_causeway", "up": "stc_west_spire_mid", "west": "stc_grounding_trench"},
        mobs=["copper_spire_warden", "tempest_spark_weaver"],
    ),
    "stc_grounding_trench": _room(
        "The Deep Grounding Trench", "lightning_spires",
        "Thick copper cables as wide as a wrist plunge into fused glass trenches where ten thousand lightning bolts have melted the granite.",
        {"east": "stc_west_spire_base"},
        mobs=["voltaic_colossus"],
    ),
    "stc_west_spire_mid": _room(
        "West Spire Coil-Deck", "lightning_spires",
        "Hair stands on end beside three spinning bronze capacitor rings. A narrow sky-walk bridges east straight across the gale to the East Spire.",
        {"down": "stc_west_spire_base", "east": "stc_east_spire_mid", "up": "stc_valkyrie_aerie"},
        mobs=["tempest_spark_weaver", "cloud_mender_oracle"],
    ),
    "stc_valkyrie_aerie": _room(
        "Crown of the West Spire", "lightning_spires",
        "At the exposed tip of the western needle, blue lightning dances harmlessly off silver-bronze wing-rails. Aethel, the Storm Valkyrie circles above the clouds.",
        {"down": "stc_west_spire_mid"},
        mobs=["aethel_storm_valkyrie"], landmark=True,
    ),
    "stc_east_spire_base": _room(
        "Base of the East Needle Spire", "lightning_spires",
        "Sparks hiss along copper conduits bolted across the stone threshold. A narrow scree trail drops southeast toward the Cloud-Shelf Terraces.",
        {"southwest": "stc_spire_causeway", "up": "stc_east_spire_mid", "southeast": "stc_terrace_step_2"},
        mobs=["copper_spire_warden", "thunder_javelin_titan"],
    ),
    "stc_east_spire_mid": _room(
        "East Spire Sky-Walk", "lightning_spires",
        "Open iron grating lets the howling wind whip straight up through your boots while copper rods hum three paces overhead.",
        {"west": "stc_west_spire_mid", "down": "stc_east_spire_base", "up": "stc_east_spire_crown"},
        mobs=["thunder_javelin_titan", "frost_squall_elemental"],
    ),
    "stc_east_spire_crown": _room(
        "East Spire Lightning Crown", "lightning_spires",
        "A circular brass platform ringed with jagged attractor rods crackles continuously, lighting the underside of the storm clouds in stark white flashes.",
        {"down": "stc_east_spire_mid", "northeast": "stc_apex_skybridge_1"},
        mobs=["voltaic_colossus", "cloud_mender_oracle"], landmark=True,
    ),
    "stc_capacitor_vault": _room(
        "Sub-Spire Capacitor Room", "lightning_spires",
        "Beneath the East Spire sits a dry stone bunker packed with spare copper coils and amber glass insulators.",
        {"up": "stc_east_spire_base"},
        mobs=["copper_spire_warden"],
    ),
    "stc_sky_chain_perch": _room(
        "Swaying Sky-Chain Perch", "lightning_spires",
        "A maintenance cradle hangs from a thick copper guy-wire off the northern flank of the West Spire, swaying over a drop of half a kilometre.",
        {"south": "stc_west_spire_mid"},
        mobs=["gale_harpy_skirmisher", "tempest_spark_weaver"],
    ),

    # --- Sub-zone 3: The Cloud-Shelf Terraces (9 rooms) ---
    "stc_terrace_step_1": _room(
        "First Cloud-Shelf Terrace", "cloud_terraces",
        "Broad natural steps of pale granite descend gently into a bank of drifting fog. Mountain juniper clings sideways to the cliff seams.",
        {"west": "stc_wind_carved_arch", "northeast": "stc_terrace_step_2", "southeast": "stc_eagle_eyrie_1"},
        mobs=["storm_eagle_matriarch"], landmark=True,
    ),
    "stc_terrace_step_2": _room(
        "Second Cloud-Shelf Terrace", "cloud_terraces",
        "Cold mist rolls ankle-deep across polished stone shelves, muffling the crunch of boots and hiding patrolling frost-squalls.",
        {"southwest": "stc_terrace_step_1", "northwest": "stc_east_spire_base", "east": "stc_hail_basin"},
        mobs=["frost_squall_elemental", "cloud_mender_oracle"],
    ),
    "stc_hail_basin": _room(
        "The Hail-Scoured Basin", "cloud_terraces",
        "A wide stone amphitheatre pitted by decades of marble-sized hailstones collects meltwater in shallow, freezing pools.",
        {"west": "stc_terrace_step_2", "south": "stc_thunder_cave_mouth", "northeast": "stc_vault_approach"},
        mobs=["frost_squall_elemental", "thunder_javelin_titan"],
    ),
    "stc_eagle_eyrie_1": _room(
        "Lower Storm-Eagle Eyrie", "cloud_terraces",
        "Enormous nests woven from bleached alpine timber and copper wire sit wedged between two granite pinnacles.",
        {"northwest": "stc_terrace_step_1", "east": "stc_thunder_cave_mouth"},
        mobs=["storm_eagle_matriarch", "gale_harpy_skirmisher"],
    ),
    "stc_thunder_cave_mouth": _room(
        "Mouth of the Thunder-Shard Cave", "cloud_terraces",
        "A jagged arch splits the granite cliff, breathing out cold ozone and a steady low hum like distant drums.",
        {"north": "stc_hail_basin", "west": "stc_eagle_eyrie_1", "in": "stc_thunder_shard_grotto"},
        mobs=["voltaic_colossus"],
    ),
    "stc_thunder_shard_grotto": _room(
        "The Thunder-Shard Grotto", "cloud_terraces",
        "Clusters of glowing blue storm-quartz jut from the damp cave walls, illuminating a forgotten chest left behind by ancient titan miners.",
        {"out": "stc_thunder_cave_mouth"},
        mobs=["frost_squall_elemental", "vault_runekeeper"],
    ),
    "stc_mist_balcony": _room(
        "Cloud-Break Balcony", "cloud_terraces",
        "For brief seconds the fog parts here to reveal the distant green lowlands far below the peaks.",
        {"north": "stc_eagle_eyrie_1"},
        mobs=["storm_eagle_matriarch"],
    ),
    "stc_oracle_shrine": _room(
        "Shrine of the First Gust", "cloud_terraces",
        "Four slender bronze wind-chimes hang from a granite lintel, ringing pure fifths whenever the gale surges across the terrace.",
        {"down": "stc_terrace_step_2"},
        mobs=["cloud_mender_oracle"],
    ),
    "stc_rime_arch": _room(
        "The Rime-Covered Arch", "cloud_terraces",
        "Icicles thick as spears fringe a natural stone tunnel connecting the eastern terraces straight toward the outer Colosseum wall.",
        {"northwest": "stc_thunder_cave_mouth", "south": "stc_colosseum_east_gate"},
        mobs=["frost_squall_elemental", "thunder_javelin_titan"],
    ),

    # --- Sub-zone 4: The Thunder-Forged Colosseum (11 rooms, elliptical arena + upper/lower tiers) ---
    "stc_colosseum_arch": _room(
        "Triumphal Arch of the Colosseum", "thunder_colosseum",
        "Colossal bronze doors etched with duelling titans frame the entrance to an elliptical sky-arena carved straight out of the mountain crown.",
        {"northwest": "stc_colosseum_road", "southwest": "stc_arena_west_curve", "southeast": "stc_arena_east_curve", "up": "stc_spectator_north"},
        mobs=[], landmark=True,
    ),
    "stc_arena_west_curve": _room(
        "West Arc of the Arena Floor", "thunder_colosseum",
        "Scorched granite sand crunches underfoot along the western curve of the fighting pit. Tall bronze braziers spit blue lightning sparks.",
        {"northeast": "stc_colosseum_arch", "southeast": "stc_arena_center", "south": "stc_gladiator_prep_west"},
        mobs=["colosseum_gladiator_titan"],
    ),
    "stc_arena_east_curve": _room(
        "East Arc of the Arena Floor", "thunder_colosseum",
        "Deep axe-gouges scar the stone barriers along the eastern curve. A heavy portcullis opens northeast toward the Rime-Covered Arch.",
        {"northwest": "stc_colosseum_arch", "southwest": "stc_arena_center", "northeast": "stc_colosseum_east_gate"},
        mobs=["colosseum_gladiator_titan", "thunder_javelin_titan"],
    ),
    "stc_colosseum_east_gate": _room(
        "East Gladiator Gate", "thunder_colosseum",
        "Iron-bound gatehouse stalls smell of ozone and whetstone oil, linking the eastern terraces directly to the arena floor.",
        {"north": "stc_rime_arch", "southwest": "stc_arena_east_curve"},
        mobs=["copper_spire_warden"],
    ),
    "stc_arena_center": _room(
        "Centre of the Thunder-Forged Colosseum", "thunder_colosseum",
        "Open to the roaring storm overhead, a twenty-metre bronze mosaic of crossed axes marks the heart of the arena. Vornak, the Colosseum Champion waits in dead calm.",
        {"northwest": "stc_arena_west_curve", "northeast": "stc_arena_east_curve", "down": "stc_beast_pit_hall"},
        mobs=["vornak_colosseum_champion"], landmark=True,
    ),
    "stc_gladiator_prep_west": _room(
        "West Challenger's Arming Room", "thunder_colosseum",
        "Stone benches, oil-rags, and weapon racks line a low vaulted chamber where titan duelists once sharpened their blades before stepping onto the sand.",
        {"north": "stc_arena_west_curve", "east": "stc_beast_pit_hall"},
        mobs=["colosseum_gladiator_titan", "cloud_mender_oracle"],
    ),
    "stc_beast_pit_hall": _room(
        "Sub-Arena Beast Pits", "thunder_colosseum",
        "Beneath the bronze mosaic runs a damp circular cellar of barred holding pens and winch-lifts that hoist challengers and storm-beasts up into the pit.",
        {"up": "stc_arena_center", "west": "stc_gladiator_prep_west", "east": "stc_trophy_cellar"},
        mobs=["storm_eagle_matriarch", "voltaic_colossus"],
    ),
    "stc_trophy_cellar": _room(
        "Cellar of Broken Laurels", "thunder_colosseum",
        "Shattered shields, cracked titan helms, and tarnished bronze wreaths fill stone alcoves beneath the eastern bleachers.",
        {"west": "stc_beast_pit_hall"},
        mobs=["vault_runekeeper"],
    ),
    "stc_spectator_north": _room(
        "North Spectator Tier", "thunder_colosseum",
        "Stepped granite benches sized for four-metre titans look straight down onto the arena floor. Rain sweeps sideways across the open seats.",
        {"down": "stc_colosseum_arch", "east": "stc_spectator_east"},
        mobs=["thunder_javelin_titan"],
    ),
    "stc_spectator_east": _room(
        "East Spectator Tier", "thunder_colosseum",
        "A high curved colonnade shelters weathered bronze statues of past arena champions, with a stone stair leading northeast toward the Titan Vaults.",
        {"west": "stc_spectator_north", "northeast": "stc_vault_approach"},
        mobs=["cloud_mender_oracle", "colosseum_gladiator_titan"],
    ),
    "stc_herald_box": _room(
        "The High Herald's Box", "thunder_colosseum",
        "A cantilevered granite balcony juts over the centre of the arena, equipped with a massive bronze horn for sounding match starts.",
        {"south": "stc_spectator_north"},
        mobs=["tempest_spark_weaver"],
    ),

    # --- Sub-zone 5: The Ancient Titan Vaults (10 rooms) ---
    "stc_vault_approach": _room(
        "Causeway of the Sealed Vaults", "titan_vaults",
        "Massive lintels of grey granite carved with thunder-runes flank the approach to the Ancient Titan Vaults, where both the terraces and the Colosseum tiers converge.",
        {"southwest": "stc_hail_basin", "south": "stc_spectator_east", "east": "stc_bronze_seal_hall"},
        mobs=["vault_runekeeper"], landmark=True,
    ),
    "stc_bronze_seal_hall": _room(
        "Hall of the Bronze Seals", "titan_vaults",
        "Three-metre circular doors of cast bronze stand half-rolled in stone grooves, revealing dry, echo-heavy chambers smelling of old cedar and copper dust.",
        {"west": "stc_vault_approach", "northeast": "stc_reliquary_north", "southeast": "stc_reliquary_south"},
        mobs=["vault_runekeeper", "copper_spire_warden"], landmark=True,
    ),
    "stc_reliquary_north": _room(
        "North Titan Reliquary", "titan_vaults",
        "Glass-topped stone plinths display ancient storm-maps, unbroken copper coils, and ceremonial javelins guarded by humming constructs.",
        {"southwest": "stc_bronze_seal_hall", "east": "stc_vault_rotunda", "north": "stc_archive_alcove"},
        mobs=["voltaic_colossus"],
    ),
    "stc_archive_alcove": _room(
        "Bronze-Tablet Archive", "titan_vaults",
        "Hundreds of stamped bronze plates record lineages of storm kings and hint at mythic citadels floating far above level fifty.",
        {"south": "stc_reliquary_north"},
        mobs=["vault_runekeeper", "cloud_mender_oracle"],
    ),
    "stc_reliquary_south": _room(
        "South Titan Reliquary", "titan_vaults",
        "Tall racks of ceremonial storm-plate line a quiet gallery lit by pale blue quartz lanterns set directly into the floor.",
        {"northwest": "stc_bronze_seal_hall", "northeast": "stc_vault_rotunda"},
        mobs=["colosseum_gladiator_titan", "vault_runekeeper"],
    ),
    "stc_vault_rotunda": _room(
        "The Runekeeper's Rotunda", "titan_vaults",
        "A vast octagonal dome of interlocking basalt blocks amplifies every footstep. A grand spiral stair climbs up toward the Tempest Apex skybridge, while a hairline seam hides a secret treasury.",
        {"west": "stc_reliquary_north", "southwest": "stc_reliquary_south", "up": "stc_apex_skybridge_2", "seam": "stc_secret_treasury"},
        mobs=["voltaic_colossus", "vault_runekeeper"], landmark=True,
    ),
    "stc_secret_treasury": _room(
        "Hidden Titan Treasury", "titan_vaults",
        "Behind a counterweighted bronze panel waits a dry chamber stacked with untouched storm-quartz ingots and masterwork bronze armor.",
        {"out": "stc_vault_rotunda"},
        mobs=["voltaic_colossus"],
    ),
    "stc_golem_bay": _room(
        "Inactive Construct Bay", "titan_vaults",
        "Half-assembled copper colossi stand motionless in stone cradles along a vaulted side-chamber, though one still hums with live current.",
        {"south": "stc_reliquary_south"},
        mobs=["voltaic_colossus", "copper_spire_warden"],
    ),
    "stc_insulator_gallery": _room(
        "Amber Insulator Gallery", "titan_vaults",
        "Rows of golden amber cylinders insulate the vault's foundation from the endless lightning strikes hammering the mountain above.",
        {"down": "stc_bronze_seal_hall"},
        mobs=["tempest_spark_weaver", "frost_squall_elemental"],
    ),
    "stc_warden_antechamber": _room(
        "Vault Warden's Antechamber", "titan_vaults",
        "A spare stone watch-room holding iron key-rings, wax seals, and a brazier that burns without smoke.",
        {"east": "stc_vault_rotunda"},
        mobs=["vault_runekeeper"],
    ),

    # --- Sub-zone 6: The Tempest Apex (8 rooms, summit altar & four storm pylons) ---
    "stc_apex_skybridge_1": _room(
        "West Skybridge to the Apex", "tempest_apex",
        "A narrow arch of storm-forged granite leaps from the East Spire Crown toward the highest summit ridge, buffeted by roaring crosswinds.",
        {"southwest": "stc_east_spire_crown", "east": "stc_apex_skybridge_2"},
        mobs=["thunder_javelin_titan", "frost_squall_elemental"],
    ),
    "stc_apex_skybridge_2": _room(
        "Threshold of the Tempest Apex", "tempest_apex",
        "Here both the Spire Skybridge and the Titan Vault stair meet beneath a towering bronze gateway humming with raw storm power.",
        {"west": "stc_apex_skybridge_1", "down": "stc_vault_rotunda", "north": "stc_pylon_ring_south"},
        mobs=["voltaic_colossus", "cloud_mender_oracle"], landmark=True,
    ),
    "stc_pylon_ring_south": _room(
        "South Storm Pylon", "tempest_apex",
        "A twelve-metre copper obelisk blazes with white arcs, anchoring the southern quarter of the summit ring.",
        {"south": "stc_apex_skybridge_2", "northwest": "stc_pylon_ring_west", "northeast": "stc_pylon_ring_east"},
        mobs=["copper_spire_warden", "vault_runekeeper"],
    ),
    "stc_pylon_ring_west": _room(
        "West Storm Pylon", "tempest_apex",
        "Gale-force sleet slices sideways past this humming western pylon. Through the driving mist you glimpse the central summit altar.",
        {"southeast": "stc_pylon_ring_south", "northeast": "stc_pylon_ring_north"},
        mobs=["voltaic_colossus", "thunder_javelin_titan"],
    ),
    "stc_pylon_ring_east": _room(
        "East Storm Pylon", "tempest_apex",
        "Forked lightning strikes the eastern pylon every few seconds, flooding the wet granite with blinding blue glare.",
        {"southwest": "stc_pylon_ring_south", "northwest": "stc_pylon_ring_north"},
        mobs=["colosseum_gladiator_titan", "cloud_mender_oracle"],
    ),
    "stc_pylon_ring_north": _room(
        "North Storm Pylon", "tempest_apex",
        "The northernmost obelisk overlooks an endless ocean of rolling thunderheads. Broad steps lead up onto the central altar of the Storm Sovereign.",
        {"southwest": "stc_pylon_ring_west", "southeast": "stc_pylon_ring_east", "up": "stc_summit_altar", "north": "stc_sky_horizon_spur"},
        mobs=["voltaic_colossus", "vault_runekeeper"],
    ),
    "stc_sky_horizon_spur": _room(
        "Spur of the Endless Horizon", "tempest_apex",
        "A wind-scoured granite prow juts north into clear air above the cloud-deck, revealing distant floating citadels waiting for far higher levels.",
        {"south": "stc_pylon_ring_north"},
        mobs=["storm_eagle_matriarch"],
    ),
    "stc_summit_altar": _room(
        "Altar of the Storm Sovereign", "tempest_apex",
        "At the absolute peak of the Crown of the Storm Titans, four blazing copper pylons funnel the entire tempest into a ring of cracked basalt. Thuron, Sovereign of the Crown stands waiting.",
        {"down": "stc_pylon_ring_north"},
        mobs=["thuron_crown_sovereign"], landmark=True,
    ),
}

# Reciprocal links for side spurs
ROOMS["stc_cloud_rope_bridge"]["exits"]["north"] = "stc_ice_ledge_spur"
ROOMS["stc_switchback_1"]["exits"]["up"] = "stc_harpy_roost_nook"
ROOMS["stc_east_spire_base"]["exits"]["down"] = "stc_capacitor_vault"
ROOMS["stc_west_spire_mid"]["exits"]["north"] = "stc_sky_chain_perch"
ROOMS["stc_eagle_eyrie_1"]["exits"]["south"] = "stc_mist_balcony"
ROOMS["stc_terrace_step_2"]["exits"]["up"] = "stc_oracle_shrine"
ROOMS["stc_spectator_north"]["exits"]["north"] = "stc_herald_box"
ROOMS["stc_reliquary_south"]["exits"]["north_bay"] = "stc_golem_bay"
ROOMS["stc_bronze_seal_hall"]["exits"]["up"] = "stc_insulator_gallery"
ROOMS["stc_vault_rotunda"]["exits"]["west_ante"] = "stc_warden_antechamber"


def verify_graph() -> dict[str, Any]:
    """Verify reachability, valid exits, zero 2x2 cardinal grid blocks, and zero dashes."""
    problems: list[str] = []
    visited: set[str] = set()
    queue = [ENTRY_ROOM_ID]
    while queue:
        cur = queue.pop(0)
        if cur in visited:
            continue
        visited.add(cur)
        spec = ROOMS.get(cur)
        if not spec:
            problems.append(f"missing room: {cur}")
            continue
        for direction, dest in spec["exits"].items():
            if dest not in ROOMS:
                problems.append(f"broken exit {cur}.{direction} -> {dest}")
            elif dest not in visited:
                queue.append(dest)

    unreachable = sorted(set(ROOMS.keys()) - visited)
    if unreachable:
        problems.append(f"unreachable rooms: {unreachable}")

    grid_blocks: list[tuple[str, str, str, str]] = []
    for a, spec_a in ROOMS.items():
        ex_a = spec_a["exits"]
        b = ex_a.get("north")
        c = ex_a.get("east")
        if b and c and b in ROOMS and c in ROOMS:
            d1 = ROOMS[b]["exits"].get("east")
            d2 = ROOMS[c]["exits"].get("north")
            if d1 and d1 == d2:
                grid_blocks.append((a, b, c, d1))
    if grid_blocks:
        problems.append(f"2x2 grid blocks found: {grid_blocks}")

    for rid, spec in ROOMS.items():
        for fld in ("title", "desc"):
            txt = spec[fld]
            if "\u2014" in txt or "\u2013" in txt:
                problems.append(f"dash in {rid}.{fld}")
            if "\n" in txt:
                problems.append(f"hard wrap in {rid}.{fld}")
            if "0.9 m" in txt.lower():
                problems.append(f"banned measurement in {rid}.{fld}")

    by_region: dict[str, int] = {}
    for spec in ROOMS.values():
        by_region[spec["region"]] = by_region.get(spec["region"], 0) + 1

    return {
        "area_id": AREA_ID,
        "total_rooms": len(ROOMS),
        "reachable": len(visited),
        "grid_blocks": grid_blocks,
        "by_region": by_region,
        "problems": problems,
    }


# ---------------------------------------------------------------------------
# 6. Spawning, Respawn DefaultScript & Idempotent World Builder
# ---------------------------------------------------------------------------

def _set_busy_timeout():
    try:
        with connection.cursor() as cur:
            cur.execute("PRAGMA busy_timeout = 30000;")
    except Exception:
        pass


def _run_tx(fn, retries: int = 6):
    _set_busy_timeout()
    for attempt in range(retries):
        try:
            with transaction.atomic():
                return fn()
        except OperationalError as err:
            if "locked" not in str(err).lower() or attempt == retries - 1:
                raise
            time.sleep(0.3 * (attempt + 1))


def spawn_monster(mob_id: str, room) -> Any:
    spec = MONSTER_SPECS[mob_id]
    proto = {
        "prototype_key": f"{AREA_ID}_mob_{mob_id}",
        "typeclass": "typeclasses.monsters.Monster",
        "key": spec["key"],
        "aliases": list(spec.get("aliases") or []),
        "location": room,
        "tags": [(mob_id, MOB_TAG_CAT), (AREA_ID, "area_mob")],
        "attrs": [
            ("desc", spec["desc"]),
            ("short_name", spec["short_name"]),
            ("proper_name", bool(spec.get("proper_name", False))),
            ("level", int(spec["level"])),
            ("max_hp", int(spec["max_hp"])),
            ("hp", int(spec["max_hp"])),
            ("dmg_min", int(spec["dmg_min"])),
            ("dmg_max", int(spec["dmg_max"])),
            ("damage_min", int(spec["dmg_min"])),
            ("damage_max", int(spec["dmg_max"])),
            ("xp_reward", int(spec["xp_reward"])),
            ("gold_min", int(spec["gold_min"])),
            ("gold_max", int(spec["gold_max"])),
            ("aggro", bool(spec.get("aggro", True))),
            ("attack_verb", spec.get("attack_verb", "strikes")),
            ("area", AREA_ID),
            ("area_id", AREA_ID),
            ("area_mob_id", mob_id),
            ("area_mechanics", list(spec.get("mechanics") or [])),
            ("vulnerabilities", dict(spec.get("vulnerabilities") or {})),
            ("resistances", dict(spec.get("resistances") or {})),
            ("is_boss", bool(spec.get("is_boss", False))),
            ("is_miniboss", bool(spec.get("is_miniboss", False))),
            ("fixed_custom_stats", True),
        ],
    }
    objs = spawner.spawn(proto)
    return objs[0] if objs else None


class StormTitanCrownRespawnScript(DefaultScript):
    """Native Evennia DefaultScript handling queued respawns for Crown of the Storm Titans."""

    def at_script_creation(self):
        self.key = RESPAWN_SCRIPT_KEY
        self.desc = "Respawns slain Crown of the Storm Titans monsters."
        self.interval = 30
        self.persistent = True
        self.db.queue = []

    def at_repeat(self):
        now = time.time()
        remaining = []
        for entry in list(self.db.queue or []):
            if float(entry.get("at", 0)) > now:
                remaining.append(entry)
                continue
            rid = entry.get("room_id")
            mob_id = entry.get("mob_id")
            matches = search_object_by_tag(rid, category=ROOM_TAG_CAT)
            room = matches[0] if matches else None
            if room and mob_id in MONSTER_SPECS:
                spawn_monster(mob_id, room)
        self.db.queue = remaining


def ensure_respawn_script():
    existing = ScriptDB.objects.filter(db_key=RESPAWN_SCRIPT_KEY).first()
    if existing:
        return existing
    return create_script(StormTitanCrownRespawnScript, key=RESPAWN_SCRIPT_KEY)


def _find_external_anchor(anchor_room=None):
    if anchor_room is not None:
        return anchor_room
    for target_id in EXTERNAL_ANCHOR_IDS:
        for r in ObjectDB.objects.filter(db_typeclass_path__contains="Room"):
            if getattr(r.db, "room_id", None) == target_id:
                return r
    return None


def _upsert_exit(direction: str, source, dest, tag_key: str):
    for ex in source.exits:
        if ex.key.lower() == direction.lower():
            if ex.destination != dest:
                ex.destination = dest
            return ex
    ex = create_object("typeclasses.exits.Exit", key=direction, location=source, destination=dest)
    ex.tags.add(tag_key, category=EXIT_TAG_CAT)
    return ex


def ensure_storm_titan_crown_area(
    anchor_room=None,
    batch_size: int = 30,
    spawn_mobs: bool = True,
    spawn_npcs: bool = True,
) -> dict[str, Any]:
    """Idempotently build or sync all 58 Crown of the Storm Titans rooms, exits, mobs, NPCs, and achievements."""
    register_achievements()
    room_ids = list(ROOMS.keys())
    room_objs: dict[str, Any] = {}
    created_rooms = 0
    updated_rooms = 0

    for i in range(0, len(room_ids), batch_size):
        chunk = room_ids[i : i + batch_size]

        def _upsert_rooms():
            nonlocal created_rooms, updated_rooms
            for rid in chunk:
                spec = ROOMS[rid]
                matches = search_object_by_tag(rid, category=ROOM_TAG_CAT)
                if matches:
                    rm = matches[0]
                    rm.key = spec["title"]
                    updated_rooms += 1
                else:
                    rm = create_object("typeclasses.rooms.Room", key=spec["title"])
                    rm.tags.add(rid, category=ROOM_TAG_CAT)
                    rm.tags.add(AREA_ID, category="area_room")
                    created_rooms += 1
                rm.db.desc = spec["desc"]
                rm.db.room_id = rid
                rm.db.area_id = AREA_ID
                rm.db.area = AREA_ID
                rm.db.region = spec["region"]
                rm.db.level_range = LEVEL_RANGE
                rm.db.tier_label = TIER_LABEL
                rm.db.landmark = bool(spec.get("landmark", False))
                room_objs[rid] = rm

        _run_tx(_upsert_rooms)

    for i in range(0, len(room_ids), batch_size):
        chunk = room_ids[i : i + batch_size]

        def _upsert_exits():
            for rid in chunk:
                src = room_objs[rid]
                for direction, dest_id in ROOMS[rid]["exits"].items():
                    dst = room_objs.get(dest_id)
                    if dst is not None:
                        _upsert_exit(direction, src, dst, f"{rid}__{direction}__{dest_id}")

        _run_tx(_upsert_exits)

    ext = _find_external_anchor(anchor_room)
    entry_linked = False
    if ext is not None:
        def _link_ext():
            head = room_objs[ENTRY_ROOM_ID]
            _upsert_exit(EXTERNAL_ENTRY_DIR, ext, head, f"ext_to_{AREA_ID}")
            _upsert_exit(EXTERNAL_RETURN_DIR, head, ext, f"ext_from_{AREA_ID}")

        _run_tx(_link_ext)
        entry_linked = True

    spawned_mobs = 0
    if spawn_mobs:
        for i in range(0, len(room_ids), batch_size):
            chunk = room_ids[i : i + batch_size]

            def _spawn_chunk():
                nonlocal spawned_mobs
                for rid in chunk:
                    rm = room_objs[rid]
                    want_counts: dict[str, int] = {}
                    for mid in ROOMS[rid]["mobs"]:
                        want_counts[mid] = want_counts.get(mid, 0) + 1
                    for mid, want in want_counts.items():
                        have = sum(
                            1 for obj in rm.contents
                            if getattr(obj.db, "area_mob_id", None) == mid
                        )
                        for _ in range(max(0, want - have)):
                            if spawn_monster(mid, rm):
                                spawned_mobs += 1

            _run_tx(_spawn_chunk)

    npcs_spawned = 0
    if spawn_npcs:
        def _spawn_npcs():
            nonlocal npcs_spawned
            for npc_id, spec in NPC_SPECS.items():
                rm = room_objs.get(spec["room_id"])
                if not rm:
                    continue
                existing = search_object_by_tag(npc_id, category=NPC_TAG_CAT)
                if existing:
                    npc = existing[0]
                    npc.location = rm
                    npc.db.desc = spec["desc"]
                else:
                    npc = create_object("typeclasses.cityfolk.CityNPC", key=spec["key"], location=rm)
                    for alias in spec.get("aliases") or []:
                        npc.aliases.add(alias)
                    npc.tags.add(npc_id, category=NPC_TAG_CAT)
                    npc.db.desc = spec["desc"]
                    npc.db.area_id = AREA_ID
                    npc.db.quest_giver_id = npc_id
                    npcs_spawned += 1

        _run_tx(_spawn_npcs)

    ensure_respawn_script()

    return {
        "area_id": AREA_ID,
        "total_rooms": len(room_objs),
        "created_rooms": created_rooms,
        "updated_rooms": updated_rooms,
        "entry_linked": entry_linked,
        "spawned_mobs": spawned_mobs,
        "npcs_spawned": npcs_spawned,
    }
