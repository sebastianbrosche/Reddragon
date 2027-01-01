"""
Shattered Astral Wastes: a mid-tier planar frontier (levels 30 to 38).

Floating obsidian shards, star-glass bridges, fractured gravity rifts, arcane
obelisks, prism vaults, and the Unmoored Observatory. Built for solo veterans
and full parties pushing through the mid-to-upper-mid XP rushes (100,000 to
450,000 XP per kill).

Standalone, idempotent module: call ensure_shattered_astral_wastes_area() to
build or sync all 58 rooms, exits, monsters, quest NPCs, respawn script, and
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

AREA_ID = "shattered_astral_wastes"
AREA_NAME = "Shattered Astral Wastes"
TIER_LABEL = "Mid-Tier Planar Frontier"
LEVEL_RANGE = (30, 38)
XP_RANGE = (100000, 450000)

ENTRY_ROOM_ID = "saw_driftgate_anchor"
EXTERNAL_ANCHOR_IDS = ("io_crossroads", "io_barrow_crypt", "io_bandit_camp")
EXTERNAL_ENTRY_DIR = "rift"
EXTERNAL_RETURN_DIR = "out"

ROOM_TAG_CAT = "saw_room"
EXIT_TAG_CAT = "saw_exit"
MOB_TAG_CAT = "saw_mob"
NPC_TAG_CAT = "saw_npc"
RESPAWN_SCRIPT_KEY = "saw_respawner"

DEFAULT_RESPAWN_SECONDS = 240
MINIBOSS_RESPAWN_SECONDS = 300
BOSS_RESPAWN_SECONDS = 720

DAMAGE_TYPES = (
    "fire",
    "cold",
    "lightning",
    "acid",
    "poison",
    "holy",
    "psionic",
    "physical",
)

OPPOSITE_DIR = {
    "north": "south",
    "south": "north",
    "east": "west",
    "west": "east",
    "northeast": "southwest",
    "southwest": "northeast",
    "northwest": "southeast",
    "southeast": "northwest",
    "up": "down",
    "down": "up",
    "in": "out",
    "out": "in",
    "arch": "out",
    "crack": "out",
    "ledge": "down",
    "rift": "out",
    "portal": "out",
}


# ---------------------------------------------------------------------------
# 1. Stolen Classic Mechanics Registry & Runtime Hooks
# ---------------------------------------------------------------------------

MECHANIC_SPECS: dict[str, dict[str, Any]] = {
    "extra_fast": {
        "source": "Diablo 2",
        "label": "Extra Fast",
        "summary": "Chance each round to land an immediate bonus strike at 70% damage.",
        "proc_chance": 0.35,
    },
    "mana_burn": {
        "source": "Diablo 2",
        "label": "Mana Burn",
        "summary": "Each hit siphons spell points from the target and adds bonus arcane shock.",
        "sp_drain": 28,
    },
    "proximity_shield": {
        "source": "Path of Exile",
        "label": "Proximity Shield",
        "summary": "Distant or ranged spell hits take 45% reduced damage until attackers step inside the barrier.",
        "ranged_reduction": 0.45,
    },
    "healer_priority": {
        "source": "World of Warcraft",
        "label": "Healer Priority Target",
        "summary": "Channels a void-mend onto the most wounded ally in the room unless focused or interrupted.",
        "heal_pct": 0.14,
    },
    "frost_nova_on_death": {
        "source": "Diablo 2",
        "label": "Frost Nova on Death",
        "summary": "Shatters on death in a cold shockwave that chills and damages every foe in the room.",
        "aoe_dmg": 95,
    },
    "grab_toss": {
        "source": "Dark Souls",
        "label": "Grab-Toss",
        "summary": "Hoists the tank into a gravity pocket and hurls them across the shard, staggering them for 1 round.",
        "proc_chance": 0.22,
    },
    "spell_reflect": {
        "source": "World of Warcraft",
        "label": "Spell-Reflect Shield",
        "summary": "Periodically raises a prism mirror that bounces 60% of incoming spell damage back at the caster.",
        "reflect_pct": 0.60,
    },
    "multishot": {
        "source": "Diablo 2",
        "label": "Multishot",
        "summary": "Fires a fan of three starlight bolts that strike up to three party members at once.",
        "targets": 3,
    },
    "fear": {
        "source": "World of Warcraft",
        "label": "Terrifying Howl (Fear)",
        "summary": "Breaks active spell chants and forces a random party member to recoil in dread.",
        "proc_chance": 0.25,
    },
    "delayed_overhead_slam": {
        "source": "Dark Souls",
        "label": "Delayed Overhead Slam",
        "summary": "Telegraphs a slow wind-up for one round, then brings down a crushing blow on the next round.",
        "slam_mult": 2.1,
    },
    "chain_lightning": {
        "source": "World of Warcraft",
        "label": "Chain Lightning",
        "summary": "Arcs lightning across up to three party members, dealing high shock damage on each jump.",
        "jumps": 3,
    },
    "volatile_flameblood": {
        "source": "Path of Exile",
        "label": "Volatile Flameblood",
        "summary": "Releases a tracking arcane ember orb on death that detonates after a short beat.",
        "orb_dmg": 140,
    },
    "meteor_telegraph": {
        "source": "World of Warcraft",
        "label": "Meteor Telegraph",
        "summary": "Marks the shard with a starfall reticle; damage splits evenly across party members who stack together.",
        "total_dmg": 420,
    },
    "conviction_aura": {
        "source": "Diablo 2",
        "label": "Conviction Aura",
        "summary": "Saps elemental resistances of everyone in the room by 25% while the boss lives.",
        "res_penalty": 0.25,
    },
    "poise_break_stagger": {
        "source": "Dark Souls",
        "label": "Poise-Break Stagger",
        "summary": "Sustained heavy bursts shatter the boss's poise, opening a 1-round stagger window taking +35% damage.",
        "stagger_bonus": 0.35,
    },
}


def trigger_combat_round(mob, target, party=None, rng=None) -> list[dict[str, Any]]:
    """Execute one combat round of stolen mechanics for a Shattered Astral Wastes monster."""
    rng = rng or random
    mechs = list(getattr(mob.db, "area_mechanics", None) or [])
    party_list = list(party) if party else ([target] if target else [])
    events: list[dict[str, Any]] = []
    base_dmg = int(getattr(mob.db, "dmg_max", 80) or 80)

    if "conviction_aura" in mechs:
        events.append({
            "mechanic": "conviction_aura",
            "message": f"{mob.key} radiates a pale Conviction Aura, stripping elemental wards.",
            "res_penalty": MECHANIC_SPECS["conviction_aura"]["res_penalty"],
        })

    if "delayed_overhead_slam" in mechs:
        if getattr(mob.db, "slam_primed", False):
            mob.db.slam_primed = False
            dmg = int(base_dmg * MECHANIC_SPECS["delayed_overhead_slam"]["slam_mult"])
            events.append({
                "mechanic": "delayed_overhead_slam",
                "phase": "impact",
                "damage": dmg,
                "message": f"{mob.key} brings down its delayed overhead slam for {dmg} crushing damage!",
            })
        elif rng.random() < 0.35:
            mob.db.slam_primed = True
            events.append({
                "mechanic": "delayed_overhead_slam",
                "phase": "telegraph",
                "damage": 0,
                "message": f"{mob.key} heaves both arms high, telegraphing a massive overhead slam.",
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
                "message": f"A screaming starfall meteor crashes down, dealing {per_target} fire damage to each of {split} defenders.",
            })
        elif rng.random() < 0.30:
            mob.db.meteor_primed = True
            events.append({
                "mechanic": "meteor_telegraph",
                "phase": "telegraph",
                "message": f"{mob.key} etches a burning starfall ring beneath your boots. Stack to split the meteor!",
            })

    if "spell_reflect" in mechs and rng.random() < 0.30:
        mob.db.spell_reflect_active = True
        events.append({
            "mechanic": "spell_reflect",
            "reflect_pct": MECHANIC_SPECS["spell_reflect"]["reflect_pct"],
            "message": f"{mob.key} raises a shimmering prism barrier that reflects incoming spells.",
        })

    if "extra_fast" in mechs and rng.random() < MECHANIC_SPECS["extra_fast"]["proc_chance"]:
        bonus = max(1, int(base_dmg * 0.70))
        events.append({
            "mechanic": "extra_fast",
            "damage": bonus,
            "message": f"{mob.key} blurs in an Extra Fast flurry, landing a bonus strike for {bonus} damage.",
        })

    if "mana_burn" in mechs and target is not None:
        drain = MECHANIC_SPECS["mana_burn"]["sp_drain"]
        events.append({
            "mechanic": "mana_burn",
            "sp_drain": drain,
            "message": f"{mob.key} burns {drain} spell points out of {target.key} in a violet crackle.",
        })

    if "multishot" in mechs and party_list:
        hits = party_list[: MECHANIC_SPECS["multishot"]["targets"]]
        dmg = max(1, int(base_dmg * 0.65))
        events.append({
            "mechanic": "multishot",
            "targets": len(hits),
            "damage_each": dmg,
            "message": f"{mob.key} looses a Multishot fan of starlight bolts across {len(hits)} targets for {dmg} each.",
        })

    if "chain_lightning" in mechs and party_list:
        jumps = min(len(party_list), MECHANIC_SPECS["chain_lightning"]["jumps"])
        dmg = max(1, int(base_dmg * 0.85))
        events.append({
            "mechanic": "chain_lightning",
            "jumps": jumps,
            "damage_each": dmg,
            "message": f"{mob.key} unleashes Chain Lightning arcing across {jumps} foes for {dmg} lightning damage.",
        })

    if "fear" in mechs and rng.random() < MECHANIC_SPECS["fear"]["proc_chance"]:
        events.append({
            "mechanic": "fear",
            "interrupts_chant": True,
            "message": f"{mob.key} lets out a hollow rift-howl, rattling nerves and snapping active chants.",
        })

    if "grab_toss" in mechs and target is not None and rng.random() < MECHANIC_SPECS["grab_toss"]["proc_chance"]:
        events.append({
            "mechanic": "grab_toss",
            "stagger_rounds": 1,
            "message": f"{mob.key} snatches {target.key} in a gravity eddy and flings them across the obsidian floor.",
        })

    if "healer_priority" in mechs:
        heal = max(1, int((getattr(mob.db, "max_hp", 1000) or 1000) * MECHANIC_SPECS["healer_priority"]["heal_pct"]))
        events.append({
            "mechanic": "healer_priority",
            "heal_amount": heal,
            "message": f"{mob.key} weaves a mending thread, restoring {heal} HP to the nearest wounded ally.",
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
            threshold = max(250, int((getattr(mob.db, "max_hp", 2000) or 2000) * 0.18))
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
    """Run on-death mechanics such as Frost Nova on Death and Volatile Flameblood."""
    mechs = list(getattr(mob.db, "area_mechanics", None) or [])
    events: list[dict[str, Any]] = []
    if "frost_nova_on_death" in mechs:
        events.append({
            "mechanic": "frost_nova_on_death",
            "damage": MECHANIC_SPECS["frost_nova_on_death"]["aoe_dmg"],
            "dmg_type": "cold",
            "message": f"{mob.key} shatters in a lethal Frost Nova, blasting the shard with cold!",
        })
    if "volatile_flameblood" in mechs:
        events.append({
            "mechanic": "volatile_flameblood",
            "damage": MECHANIC_SPECS["volatile_flameblood"]["orb_dmg"],
            "dmg_type": "fire",
            "message": f"A Volatile Flameblood orb detaches from {mob.key}'s remains and surges toward the party!",
        })
    return events


# ---------------------------------------------------------------------------
# 2. Monster Roster (13 species, L30 to L38, 100,000 to 450,000 XP)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    "star_glass_stalker": {
        "key": "a star-glass stalker",
        "short_name": "star-glass stalker",
        "aliases": ["stalker", "glass stalker", "star-glass stalker"],
        "level": 30,
        "max_hp": 1950,
        "dmg_min": 58,
        "dmg_max": 86,
        "xp_reward": 100000,
        "gold_min": 320,
        "gold_max": 540,
        "aggro": True,
        "attack_verb": "rakes",
        "mechanics": ["extra_fast"],
        "vulnerabilities": {"physical": 1.35, "lightning": 1.25},
        "resistances": {"psionic": 0.45, "cold": 0.30},
        "loot_chance": 0.25,
        "loot_pool": ["astral_common"],
        "desc": (
            "A lean, six-limbed predator plated in translucent obsidian ribs that "
            "refract starlight into jagged decoys. It sprints across glass edges with "
            "unsettling speed."
        ),
    },
    "rift_leech": {
        "key": "a rift leech",
        "short_name": "rift leech",
        "aliases": ["leech", "rift leech"],
        "level": 31,
        "max_hp": 2100,
        "dmg_min": 60,
        "dmg_max": 90,
        "xp_reward": 120000,
        "gold_min": 350,
        "gold_max": 580,
        "aggro": True,
        "attack_verb": "siphons",
        "mechanics": ["mana_burn"],
        "vulnerabilities": {"fire": 1.40, "holy": 1.30},
        "resistances": {"psionic": 0.55, "poison": 0.40},
        "loot_chance": 0.25,
        "loot_pool": ["astral_common"],
        "desc": (
            "A floating violet lamprey two metres long, trailing ribbons of hungry "
            "static. Casters feel their spell reserves ache the moment it drifts near."
        ),
    },
    "obsidian_sentinel": {
        "key": "an obsidian sentinel",
        "short_name": "obsidian sentinel",
        "aliases": ["sentinel", "obsidian sentinel"],
        "level": 31,
        "max_hp": 2450,
        "dmg_min": 64,
        "dmg_max": 94,
        "xp_reward": 135000,
        "gold_min": 390,
        "gold_max": 640,
        "aggro": True,
        "attack_verb": "cleaves",
        "mechanics": ["proximity_shield"],
        "vulnerabilities": {"acid": 1.40, "lightning": 1.30},
        "resistances": {"fire": 0.45, "physical": 0.25},
        "loot_chance": 0.28,
        "loot_pool": ["astral_common", "astral_armor"],
        "desc": (
            "A faceless black-glass guardian hovering inside a humming translucent dome. "
            "Distant spells glance off the shell until fighters press inside its reach."
        ),
    },
    "void_weaver_acolyte": {
        "key": "a void-weaver acolyte",
        "short_name": "void-weaver acolyte",
        "aliases": ["acolyte", "weaver", "void-weaver"],
        "level": 32,
        "max_hp": 2250,
        "dmg_min": 66,
        "dmg_max": 98,
        "xp_reward": 155000,
        "gold_min": 420,
        "gold_max": 700,
        "aggro": True,
        "attack_verb": "lashes",
        "mechanics": ["healer_priority", "mana_burn"],
        "vulnerabilities": {"holy": 1.45, "physical": 1.25},
        "resistances": {"psionic": 0.50, "cold": 0.35},
        "loot_chance": 0.30,
        "loot_pool": ["astral_common", "astral_jewelry"],
        "desc": (
            "A robed planar cultist stitching torn star-silk between wounded allies. "
            "Leaving an acolyte alive in a skirmish turns a brisk fight into a slog."
        ),
    },
    "astral_shard_elemental": {
        "key": "an astral shard elemental",
        "short_name": "astral shard elemental",
        "aliases": ["elemental", "shard elemental", "astral elemental"],
        "level": 33,
        "max_hp": 2650,
        "dmg_min": 70,
        "dmg_max": 106,
        "xp_reward": 180000,
        "gold_min": 480,
        "gold_max": 780,
        "aggro": True,
        "attack_verb": "impales",
        "mechanics": ["frost_nova_on_death"],
        "vulnerabilities": {"fire": 1.45, "acid": 1.25},
        "resistances": {"cold": 0.70, "poison": 0.50},
        "loot_chance": 0.32,
        "loot_pool": ["astral_jewelry", "astral_weapons"],
        "desc": (
            "A rotating cluster of frost-rimmed quartz spears bound around a cold blue "
            "core. Hairline fractures spiderweb its surface, promising a violent end."
        ),
    },
    "gravity_drifter": {
        "key": "a gravity drifter",
        "short_name": "gravity drifter",
        "aliases": ["drifter", "gravity drifter"],
        "level": 33,
        "max_hp": 2800,
        "dmg_min": 74,
        "dmg_max": 110,
        "xp_reward": 195000,
        "gold_min": 510,
        "gold_max": 820,
        "aggro": True,
        "attack_verb": "slams",
        "mechanics": ["grab_toss"],
        "vulnerabilities": {"lightning": 1.35, "psionic": 1.30},
        "resistances": {"physical": 0.30, "cold": 0.35},
        "loot_chance": 0.32,
        "loot_pool": ["astral_armor"],
        "desc": (
            "A broad-shouldered astral construct orbiting three spinning basalt rings. "
            "It treats the local downward vector as a polite suggestion."
        ),
    },
    "prism_warden": {
        "key": "a prism warden",
        "short_name": "prism warden",
        "aliases": ["warden", "prism warden"],
        "level": 34,
        "max_hp": 3100,
        "dmg_min": 78,
        "dmg_max": 118,
        "xp_reward": 225000,
        "gold_min": 580,
        "gold_max": 920,
        "aggro": True,
        "attack_verb": "slices",
        "mechanics": ["spell_reflect"],
        "vulnerabilities": {"acid": 1.35, "physical": 1.30},
        "resistances": {"holy": 0.45, "fire": 0.40},
        "loot_chance": 0.36,
        "loot_pool": ["astral_armor", "astral_jewelry"],
        "quest_drop": ("star_glass_tuning_fork", 0.55),
        "desc": (
            "A tall knight forged from bevelled diamond plates that catch and bounce "
            "every errant spark. Casters who throw spells blindly tend to singe themselves."
        ),
    },
    "starlight_archer": {
        "key": "a starlight archer",
        "short_name": "starlight archer",
        "aliases": ["archer", "starlight archer"],
        "level": 35,
        "max_hp": 2950,
        "dmg_min": 82,
        "dmg_max": 124,
        "xp_reward": 255000,
        "gold_min": 620,
        "gold_max": 980,
        "aggro": True,
        "attack_verb": "pierces",
        "mechanics": ["multishot", "extra_fast"],
        "vulnerabilities": {"poison": 1.35, "fire": 1.30},
        "resistances": {"lightning": 0.45, "cold": 0.35},
        "loot_chance": 0.36,
        "loot_pool": ["astral_weapons"],
        "desc": (
            "A spectral marksman perched on tilted glass ledges, drawing a bow strung "
            "with white plasma that splits into three whistling shafts on release."
        ),
    },
    "null_hound": {
        "key": "a null hound",
        "short_name": "null hound",
        "aliases": ["hound", "null hound"],
        "level": 35,
        "max_hp": 3250,
        "dmg_min": 86,
        "dmg_max": 128,
        "xp_reward": 270000,
        "gold_min": 660,
        "gold_max": 1020,
        "aggro": True,
        "attack_verb": "mauls",
        "mechanics": ["fear", "mana_burn"],
        "vulnerabilities": {"holy": 1.45, "fire": 1.30},
        "resistances": {"psionic": 0.65, "cold": 0.40},
        "loot_chance": 0.38,
        "loot_pool": ["astral_jewelry"],
        "desc": (
            "A hairless void-mastiff whose ribcage holds a silent pocket of empty space. "
            "Its baying echoes inside the skull and unravels half-spoken incantations."
        ),
    },
    "obelisk_channeled_golem": {
        "key": "an obelisk-channeled golem",
        "short_name": "obelisk golem",
        "aliases": ["golem", "obelisk golem", "obelisk-channeled golem"],
        "level": 36,
        "max_hp": 3950,
        "dmg_min": 92,
        "dmg_max": 138,
        "xp_reward": 310000,
        "gold_min": 760,
        "gold_max": 1180,
        "aggro": True,
        "attack_verb": "crushes",
        "mechanics": ["delayed_overhead_slam", "proximity_shield"],
        "vulnerabilities": {"acid": 1.40, "lightning": 1.35},
        "resistances": {"physical": 0.35, "poison": 0.60},
        "loot_chance": 0.42,
        "loot_pool": ["astral_armor", "astral_weapons"],
        "quest_drop": ("star_glass_tuning_fork", 0.65),
        "desc": (
            "A four-metre monolith of rune-scored slate walking on crackling legs. "
            "When it hoists both stone fists above its head, smart veterans brace."
        ),
    },
    "chronomancer_remnant": {
        "key": "a chronomancer remnant",
        "short_name": "chronomancer remnant",
        "aliases": ["chronomancer", "remnant", "chronomancer remnant"],
        "level": 37,
        "max_hp": 3800,
        "dmg_min": 98,
        "dmg_max": 148,
        "xp_reward": 355000,
        "gold_min": 860,
        "gold_max": 1340,
        "aggro": True,
        "attack_verb": "jolts",
        "mechanics": ["chain_lightning", "healer_priority"],
        "vulnerabilities": {"poison": 1.40, "physical": 1.30},
        "resistances": {"lightning": 0.55, "psionic": 0.50},
        "loot_chance": 0.46,
        "loot_pool": ["astral_jewelry", "astral_weapons"],
        "desc": (
            "A fractured mage caught mid-step between two seconds, surrounded by "
            "ticking brass rings that arc blue lightning across whole parties."
        ),
    },
    "vespera_prism_matriarch": {
        "key": "Vespera, the Prism Matriarch",
        "short_name": "Vespera",
        "aliases": ["vespera", "matriarch", "prism matriarch"],
        "proper_name": True,
        "is_miniboss": True,
        "level": 38,
        "max_hp": 6200,
        "dmg_min": 112,
        "dmg_max": 168,
        "xp_reward": 410000,
        "gold_min": 1400,
        "gold_max": 2200,
        "aggro": True,
        "attack_verb": "sears",
        "mechanics": ["spell_reflect", "volatile_flameblood", "multishot"],
        "vulnerabilities": {"acid": 1.35, "holy": 1.30},
        "resistances": {"fire": 0.50, "psionic": 0.50},
        "loot_chance": 1.0,
        "loot_pool": ["astral_boss"],
        "quest_drop": ("vespera_prism_core", 1.0),
        "desc": (
            "A towering crystalline sovereign suspended in a halo of rotating mirrors. "
            "Every spell she deflects feeds the volatile fire pulsing inside her chest."
        ),
    },
    "archon_kalyx_unmoored": {
        "key": "Archon Kalyx the Unmoored",
        "short_name": "Archon Kalyx",
        "aliases": ["kalyx", "archon", "archon kalyx", "unmoored"],
        "proper_name": True,
        "is_boss": True,
        "level": 38,
        "max_hp": 8400,
        "dmg_min": 124,
        "dmg_max": 186,
        "xp_reward": 450000,
        "gold_min": 2200,
        "gold_max": 3400,
        "aggro": True,
        "attack_verb": "sunders",
        "mechanics": ["meteor_telegraph", "conviction_aura", "poise_break_stagger", "chain_lightning"],
        "vulnerabilities": {"holy": 1.35, "physical": 1.25},
        "resistances": {"psionic": 0.55, "lightning": 0.45, "cold": 0.40},
        "loot_chance": 1.0,
        "loot_pool": ["astral_boss"],
        "quest_drop": ("kalyx_astrolabe_seal", 1.0),
        "desc": (
            "The ancient warden of the Unmoored Observatory, clad in floating plates of "
            "star-iron with a miniature eclipse burning where his heart used to beat."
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
        "stats_text": "Bonuses: " + ", ".join(bonus_parts) + "." if bonus_parts else "Mid-tier planar relic.",
        "price": price,
        "value": price,
        "weight": 0.6 if category != "general" else 0.15,
        "desc": desc,
        "area_item_slug": slug,
        "area_id": AREA_ID,
    }
    if extra:
        attrs.update(extra)
    return {"slug": slug, "key": key, "aliases": aliases, "attrs": attrs}


ITEMS: dict[str, dict[str, Any]] = {
    "star_glass_shardblade": _make_item(
        "star_glass_shardblade", "a star-glass shardblade", "weapon", "weapon",
        {"STR": 3, "DEX": 3}, 1800,
        "A curved blade knapped from translucent astral obsidian that hums with a clean edge.",
        ["shardblade", "star-glass blade", "blade"],
        {"weapon_type": "sword", "dmg_min": 18, "dmg_max": 30},
    ),
    "rift_siphon_staff": _make_item(
        "rift_siphon_staff", "a rift-siphon staff", "weapon", "weapon",
        {"INT": 4, "WIS": 3, "SP": 40}, 2100,
        "A slender rod of star-iron crowned with a violet tuning fork that drinks ambient mana.",
        ["staff", "rift staff", "rift-siphon staff"],
        {"weapon_type": "staff", "dmg_min": 14, "dmg_max": 24, "two_handed": True},
    ),
    "obsidian_bulwark_plate": _make_item(
        "obsidian_bulwark_plate", "an obsidian bulwark breastplate", "armor", "torso",
        {"CON": 4, "AC": 6, "HP": 45}, 2400,
        "Interlocking plates of void-tempered glass light enough for long marches yet stubborn against blades.",
        ["breastplate", "bulwark plate", "obsidian plate"],
    ),
    "gravity_tether_cloak": _make_item(
        "gravity_tether_cloak", "a gravity-tether cloak", "armor", "cloak",
        {"DEX": 3, "CON": 2, "AC": 4}, 1650,
        "A charcoal mantle weighted at the hem with tiny basalt beads that steady your footing on tilted stone.",
        ["cloak", "tether cloak", "gravity cloak"],
    ),
    "prism_refraction_ring": _make_item(
        "prism_refraction_ring", "a prism refraction ring", "armor", "finger",
        {"INT": 3, "WIS": 2, "SP": 25}, 1500,
        "A faceted quartz band that splits stray spells into harmless rainbows.",
        ["ring", "prism ring", "refraction ring"],
        {"jewelry": True, "jewelry_kind": "ring"},
    ),
    "chrono_pendulum_amulet": _make_item(
        "chrono_pendulum_amulet", "a chrono-pendulum amulet", "armor", "amulet",
        {"DEX": 3, "INT": 3, "SP": 30}, 1950,
        "A tiny brass pendulum frozen halfway through its swing, lending crisp timing to every cast.",
        ["amulet", "pendulum", "chrono amulet"],
        {"jewelry": True, "jewelry_kind": "amulet"},
    ),
    "null_fang_charm": _make_item(
        "null_fang_charm", "a null-fang charm", "general", None,
        {"CON": 3, "WIS": 2, "HP": 30}, 1700,
        "A polished void-hound tooth worn in the pack; it dulls mental static and fear.",
        ["charm", "null fang", "null-fang charm"],
        {"jewelry": True, "jewelry_kind": "charm"},
    ),
    "vespera_mirror_band": _make_item(
        "vespera_mirror_band", "Vespera's Mirror-Glass Band", "armor", "finger",
        {"INT": 5, "WIS": 4, "SP": 55, "AC": 3}, 3600,
        "Cut from Vespera's own halo, this bright silver-glass ring pulses with stored starlight.",
        ["mirror band", "vespera ring", "band"],
        {"jewelry": True, "jewelry_kind": "ring"},
    ),
    "kalyx_unmoored_greatsword": _make_item(
        "kalyx_unmoored_greatsword", "Kalyx's Unmoored Greatsword", "weapon", "weapon",
        {"STR": 5, "CON": 4, "HP": 60}, 4400,
        "A massive star-iron blade that weighs almost nothing on the backswing and hits like a falling obelisk.",
        ["greatsword", "unmoored greatsword", "kalyx sword"],
        {"weapon_type": "sword", "dmg_min": 26, "dmg_max": 42, "two_handed": True},
    ),
    "kalyx_eclipse_charm": _make_item(
        "kalyx_eclipse_charm", "the Eclipse Astrolabe Charm", "general", None,
        {"STR": 3, "INT": 3, "WIS": 3, "HP": 45, "SP": 45}, 4800,
        "A pocket-sized brass eclipse ring harvested from Archon Kalyx. It hums softly whenever a rift opens nearby.",
        ["eclipse charm", "astrolabe charm", "charm"],
        {"jewelry": True, "jewelry_kind": "charm"},
    ),
    "star_glass_tuning_fork": _make_item(
        "star_glass_tuning_fork", "a star-glass tuning fork", "general", None,
        {}, 120,
        "A resonant two-pronged sliver of clear astral glass used to anchor drifting shards.",
        ["tuning fork", "fork", "star-glass fork"],
        {"quest_item": True},
    ),
    "vespera_prism_core": _make_item(
        "vespera_prism_core", "Vespera's Prism Core", "general", None,
        {}, 250,
        "A warm, many-faceted jewel taken from the Prism Matriarch.",
        ["prism core", "core"],
        {"quest_item": True},
    ),
    "kalyx_astrolabe_seal": _make_item(
        "kalyx_astrolabe_seal", "Archon Kalyx's Astrolabe Seal", "general", None,
        {}, 400,
        "The stamped star-iron signet of the Unmoored Observatory.",
        ["astrolabe seal", "seal"],
        {"quest_item": True},
    ),
}

LOOT_POOLS: dict[str, list[str]] = {
    "astral_common": ["prism_refraction_ring", "null_fang_charm", "gravity_tether_cloak"],
    "astral_armor": ["obsidian_bulwark_plate", "gravity_tether_cloak"],
    "astral_jewelry": ["prism_refraction_ring", "chrono_pendulum_amulet", "null_fang_charm"],
    "astral_weapons": ["star_glass_shardblade", "rift_siphon_staff"],
    "astral_boss": ["vespera_mirror_band", "kalyx_unmoored_greatsword", "kalyx_eclipse_charm"],
}


def roll_loot(mob_id: str, rng=None) -> list[str]:
    """Return item slugs dropped by a slain Shattered Astral Wastes monster."""
    rng = rng or random
    spec = MONSTER_SPECS[mob_id]
    drops: list[str] = []
    qdrop = spec.get("quest_drop")
    if qdrop and rng.random() <= float(qdrop[1]):
        drops.append(qdrop[0])
    if rng.random() <= float(spec.get("loot_chance", 0.25)):
        pools = spec.get("loot_pool") or ["astral_common"]
        pool_name = rng.choice(pools)
        choices = LOOT_POOLS.get(pool_name) or LOOT_POOLS["astral_common"]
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
    "wayfinder_lyra": {
        "key": "Wayfinder Lyra",
        "aliases": ["lyra", "wayfinder", "wayfinder lyra"],
        "room_id": "saw_wayfinder_camp",
        "desc": (
            "A keen-eyed planar surveyor wearing a harness clipped to two iron pitons "
            "and a satchel of chiming tuning forks. She maps the drifting shards before "
            "they wander out of reach."
        ),
    },
    "scholar_orin": {
        "key": "Scholar Orin",
        "aliases": ["orin", "scholar", "scholar orin"],
        "room_id": "saw_astrolabe_plaza",
        "desc": (
            "A silver-haired astronomer hunched beside a shattered brass astrolabe, "
            "sketching orbital trajectories in chalk across the obsidian flagstones."
        ),
    },
}

QUESTS: dict[str, dict[str, Any]] = {
    "anchors_of_the_drift": {
        "id": "anchors_of_the_drift",
        "name": "Anchors of the Drift",
        "giver": "wayfinder_lyra",
        "room_id": "saw_wayfinder_camp",
        "level_rec": 32,
        "summary": "Recover 4 star-glass tuning forks from Prism Wardens and Obelisk Golems to stabilize the Driftgate.",
        "objectives": [{"item": "star_glass_tuning_fork", "count": 4}],
        "reward_xp": 450000,
        "reward_gold": 2500,
        "reward_item": "chrono_pendulum_amulet",
    },
    "shatter_the_unmoored": {
        "id": "shatter_the_unmoored",
        "name": "Shatter the Unmoored",
        "giver": "scholar_orin",
        "room_id": "saw_astrolabe_plaza",
        "level_rec": 37,
        "summary": "Slay Vespera, the Prism Matriarch and Archon Kalyx the Unmoored, and bring back their cores and seal.",
        "objectives": [
            {"item": "vespera_prism_core", "count": 1},
            {"item": "kalyx_astrolabe_seal", "count": 1},
        ],
        "reward_xp": 900000,
        "reward_gold": 5000,
        "reward_item": "kalyx_eclipse_charm",
    },
}

ACHIEVEMENTS: dict[str, dict[str, Any]] = {
    "astral_shard_walker": {
        "name": "Astral Shard Walker",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "The Wayfinders of the Driftgate",
        "how": "Explore at least 25 rooms in the Shattered Astral Wastes.",
        "boon": "+3% experience from planar monsters",
        "lines": [
            "{name} crossed the star-glass bridges and walked twenty-five drifting shards",
            "without losing footing to the open sky beneath.",
            "The Wayfinders record your name on the Driftgate brass.",
        ],
    },
    "gravity_defier": {
        "name": "Gravity Defier",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "Scholar Orin of the Astrolabe",
        "how": "Defeat an Astral Shard Elemental and survive its Frost Nova on death.",
        "boon": "+5% cold resistance in planar zones",
        "lines": [
            "When the quartz spears burst into lethal frost, {name} stood firm",
            "and walked away through the glittering dust.",
        ],
    },
    "unmoored_archon_bane": {
        "name": "Bane of the Unmoored Archon",
        "lifespan": "legendary",
        "tier": "Legendary",
        "issuer": "High Sovereign Valen",
        "how": "Defeat Archon Kalyx the Unmoored in the Unmoored Observatory.",
        "boon": "+2 INT, +2 WIS, +20 SP",
        "lines": [
            "High above the fractured obelisks, {name} broke the poise of Archon Kalyx",
            "and silenced the eclipse burning inside the Unmoored Observatory.",
            "Valenholm salutes a veteran ready for deeper realms.",
        ],
    },
}


def register_achievements() -> int:
    """Register Shattered Astral Wastes achievements into world.achievements.ACHIEVEMENTS."""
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
    # --- Sub-zone 1: The Driftgate Causeway (10 rooms) ---
    "saw_driftgate_anchor": _room(
        "The Driftgate Anchor Shard", "driftgate_causeway",
        "A wide shelf of hammered basalt hangs suspended in a purple star-field, anchored by four humming iron pylons. A shimmering rift hums behind you, while a narrow bridge of clear star-glass stretches northeast into the floating wastes.",
        {"northeast": "saw_starglass_span_1", "west": "saw_wayfinder_camp"},
        mobs=[], landmark=True,
    ),
    "saw_wayfinder_camp": _room(
        "Wayfinder Tether-Camp", "driftgate_causeway",
        "Canvas windbreaks and rope-tied supply crates huddle beside a glowing brazier bolted straight into the obsidian floor. Steel cables snake off the south rim into the mist, keeping this camp from drifting away.",
        {"east": "saw_driftgate_anchor", "northwest": "saw_lookout_spur"},
        mobs=[], landmark=True,
    ),
    "saw_lookout_spur": _room(
        "The Brass Telescope Spur", "driftgate_causeway",
        "A slender finger of black glass juts out over an abyss of drifting constellations. A mounted brass telescope points toward a distant floating spire crowned with lightning-bright obelisks.",
        {"southeast": "saw_wayfinder_camp"},
        mobs=["star_glass_stalker"],
    ),
    "saw_starglass_span_1": _room(
        "First Span of the Star-Glass Bridge", "driftgate_causeway",
        "Translucent violet glass three metres wide arches over bottomless starlight. Every footstep rings like a struck goblet, and hairline cracks glow faintly beneath your boots.",
        {"southwest": "saw_driftgate_anchor", "northeast": "saw_starglass_span_2"},
        mobs=["star_glass_stalker"],
    ),
    "saw_starglass_span_2": _room(
        "Crest of the Star-Glass Bridge", "driftgate_causeway",
        "The bridge peaks high above a swirling ribbon of cosmic dust. Windless silence presses against your ears while pale leeches drift lazily beneath the railings.",
        {"southwest": "saw_starglass_span_1", "east": "saw_astrolabe_plaza", "down": "saw_underbridge_ledge"},
        mobs=["rift_leech"],
    ),
    "saw_underbridge_ledge": _room(
        "Underbridge Maintenance Ledge", "driftgate_causeway",
        "A cramped iron catwalk clings to the underside of the star-glass span, smelling of ozone and melted solder. Discarded glass-knapping tools sit beside a tucked-away cache box.",
        {"up": "saw_starglass_span_2"},
        mobs=["rift_leech", "star_glass_stalker"],
    ),
    "saw_astrolabe_plaza": _room(
        "Broken Astrolabe Plaza", "driftgate_causeway",
        "Three concentric rings of tarnished bronze lie cracked across a circular obsidian terrace. Paths split here: a chain-bridge swings north toward the Obsidian Archipelago, a tilted stairwell drops southeast into the Gravity Fracture, and a rune-lined avenue heads east.",
        {"west": "saw_starglass_span_2", "north": "saw_chain_step_1", "southeast": "saw_fracture_lip", "east": "saw_avenue_gate"},
        mobs=[], landmark=True,
    ),
    "saw_avenue_gate": _room(
        "Gate of the Seven Obelisks", "driftgate_causeway",
        "Two leaning pillars of etched slate frame the approach to the Obelisk Promenade. Violet sparks leap between the carved glyphs whenever someone carrying magic steel walks past.",
        {"west": "saw_astrolabe_plaza", "northeast": "saw_obelisk_first", "southeast": "saw_obelisk_seventh"},
        mobs=["obsidian_sentinel"],
    ),
    "saw_smuggler_drop": _room(
        "Smuggler's Tethered Skiff", "driftgate_causeway",
        "A battered cedar skiff hangs from a rusty grapple hook just off the edge of the eastern shards, its hold stuffed with uncut quartz and faded planar charts.",
        {"up": "saw_archipelago_spire"},
        mobs=["star_glass_stalker", "void_weaver_acolyte"],
    ),
    "saw_echo_alcove": _room(
        "Resonant Glass Alcove", "driftgate_causeway",
        "Curved walls of mirror-smooth obsidian amplify every whisper into a layered chorus. Half-melted candles sit in neat rows before an empty plinth.",
        {"west": "saw_obelisk_first"},
        mobs=["void_weaver_acolyte"],
    ),

    # --- Sub-zone 2: The Obsidian Archipelago (11 rooms) ---
    "saw_chain_step_1": _room(
        "Swaying Chain-Walk", "obsidian_archipelago",
        "Thick iron links strung with flat obsidian slabs sway gently over the void. Cold drafts rise from below, carrying the dry scent of scorched quartz.",
        {"south": "saw_astrolabe_plaza", "north": "saw_shard_hub"},
        mobs=["star_glass_stalker"],
    ),
    "saw_shard_hub": _room(
        "Shard of the Split Compass", "obsidian_archipelago",
        "A jagged pentagon of volcanic glass serves as the junction for the northern archipelago. Three different tether-lines radiate outward to neighboring floating rocks.",
        {"south": "saw_chain_step_1", "northwest": "saw_leech_roost", "northeast": "saw_glass_orchard", "up": "saw_archipelago_spire"},
        mobs=["obsidian_sentinel"], landmark=True,
    ),
    "saw_leech_roost": _room(
        "Static-Rimed Leech Roost", "obsidian_archipelago",
        "Coils of crackling violet mist cling to pitted basalt spires here, drawing hungry rift leeches like moths to a lantern.",
        {"southeast": "saw_shard_hub", "north": "saw_cracked_cairn"},
        mobs=["rift_leech", "rift_leech"],
    ),
    "saw_cracked_cairn": _room(
        "Cairn of Fallen Wayfinders", "obsidian_archipelago",
        "Stacked obsidian stones mark a quiet memorial to surveyors who misjudged a leap. A narrow arch of fused glass bridges east toward the shimmering orchard.",
        {"south": "saw_leech_roost", "east": "saw_glass_orchard", "west": "saw_silent_knoll"},
        mobs=["void_weaver_acolyte"],
    ),
    "saw_silent_knoll": _room(
        "The Silent Knoll", "obsidian_archipelago",
        "Sound dies three paces past the rim of this smooth black dome. Even heavy boots land in eerie hush, making it an ideal ambush perch for void-bred predators.",
        {"east": "saw_cracked_cairn"},
        mobs=["null_hound"],
    ),
    "saw_glass_orchard": _room(
        "The Crystalline Orchard", "obsidian_archipelago",
        "Twisted trees of clear quartz grow straight from the obsidian crust, their brittle leaves chiming in unseen stellar currents.",
        {"southwest": "saw_shard_hub", "west": "saw_cracked_cairn", "east": "saw_shattered_terrace"},
        mobs=["astral_shard_elemental"],
    ),
    "saw_shattered_terrace": _room(
        "Shattered Mirror Terrace", "obsidian_archipelago",
        "Broken reflective tiles cover a broad crescent shard, doubling the stars overhead and underfoot until horizon and sky blur together.",
        {"west": "saw_glass_orchard", "southeast": "saw_prism_threshold"},
        mobs=["prism_warden", "star_glass_stalker"],
    ),
    "saw_archipelago_spire": _room(
        "High Tether Spire", "obsidian_archipelago",
        "A steep tooth of black stone rises fifteen metres above the split compass shard. A frayed rope ladder hangs over the eastern drop toward a swaying skiff.",
        {"down": "saw_shard_hub", "northeast": "saw_sniper_perch"},
        mobs=["starlight_archer"],
    ),
    "saw_sniper_perch": _room(
        "Starlight Overlook Perch", "obsidian_archipelago",
        "Notched battlements carved straight from living obsidian give an unobstructed view of the entire archipelago. Spent plasma shafts still glow faintly in the cracks.",
        {"southwest": "saw_archipelago_spire", "east": "saw_shattered_terrace"},
        mobs=["starlight_archer", "obsidian_sentinel"],
    ),
    "saw_drift_hollow": _room(
        "Hollow Beneath the Orchard", "obsidian_archipelago",
        "A natural pocket inside the underside of the crystalline orchard, lit by pale roots of glowing quartz pushing through the ceiling.",
        {"up": "saw_glass_orchard"},
        mobs=["astral_shard_elemental", "rift_leech"],
    ),
    "saw_tether_vault": _room(
        "Abandoned Tether-Winch", "obsidian_archipelago",
        "A rusted bronze capstan sits jammed with snapped chain links, guarding an old iron strongbox bolted behind the gear-wheel.",
        {"south": "saw_sniper_perch"},
        mobs=["gravity_drifter"],
    ),

    # --- Sub-zone 3: The Gravity Fracture (10 rooms) ---
    "saw_fracture_lip": _room(
        "Lip of the Gravity Fracture", "gravity_fracture",
        "Here the obsidian road shears clean away and resumes four metres lower at a dizzying tilt. Loose pebbles hover at waist height, bobbing gently in the stalled air.",
        {"northwest": "saw_astrolabe_plaza", "down": "saw_tilted_stair"},
        mobs=["gravity_drifter"], landmark=True,
    ),
    "saw_tilted_stair": _room(
        "The Inverted Stairwell", "gravity_fracture",
        "Carved steps spiral down the flank of a floating monolith while a second, upside-down staircase mirrors them overhead. Walking here demands steady knees.",
        {"up": "saw_fracture_lip", "south": "saw_ringwalk_west", "east": "saw_ringwalk_north"},
        mobs=["gravity_drifter", "rift_leech"],
    ),
    "saw_ringwalk_north": _room(
        "North Arc of the Monolith Ring", "gravity_fracture",
        "A curved gallery orbits a massive suspended slab of star-iron. Sparks drift sideways like snow, pulled toward the monolith's pulsing seams.",
        {"west": "saw_tilted_stair", "southeast": "saw_ringwalk_east"},
        mobs=["obsidian_sentinel", "void_weaver_acolyte"],
    ),
    "saw_ringwalk_west": _room(
        "West Arc of the Monolith Ring", "gravity_fracture",
        "Gravity pulls gently toward the inner wall, letting you stride along what should be a sheer cliff face. Scratched claw marks score the stone.",
        {"north": "saw_tilted_stair", "southeast": "saw_ringwalk_south"},
        mobs=["null_hound"],
    ),
    "saw_ringwalk_south": _room(
        "South Arc of the Monolith Ring", "gravity_fracture",
        "Chunks of broken masonry orbit slowly around an iron pillar, orbiting in lazy circles that threaten anyone who lingers carelessly.",
        {"northwest": "saw_ringwalk_west", "northeast": "saw_ringwalk_east", "down": "saw_weightless_well"},
        mobs=["astral_shard_elemental"],
    ),
    "saw_ringwalk_east": _room(
        "East Arc of the Monolith Ring", "gravity_fracture",
        "A slender stone gangway bridges the monolith ring back toward the lower Obelisk Promenade. Blue static curls along the iron handrails.",
        {"northwest": "saw_ringwalk_north", "southwest": "saw_ringwalk_south", "east": "saw_obelisk_sixth"},
        mobs=["gravity_drifter", "prism_warden"],
    ),
    "saw_weightless_well": _room(
        "The Weightless Well", "gravity_fracture",
        "A cylindrical shaft hangs open to the stars at both ends. Stepping inside lifts your boots a handspan off the stone as cool astral wind spins around you.",
        {"up": "saw_ringwalk_south", "down": "saw_core_sanctum"},
        mobs=["rift_leech", "astral_shard_elemental"],
    ),
    "saw_core_sanctum": _room(
        "Suspended Core Chamber", "gravity_fracture",
        "At the bottom of the well floats a cracked black lodestone the size of a carriage. Ancient surveyor runes ring its equator, still humming with warped mass.",
        {"up": "saw_weightless_well", "east": "saw_pendulum_gallery"},
        mobs=["obelisk_channeled_golem"], landmark=True,
    ),
    "saw_pendulum_gallery": _room(
        "Gallery of Stalled Pendulums", "gravity_fracture",
        "Twelve brass pendulums hang motionless at absurd angles, frozen mid-swing when the Wastes first broke apart. Dust motes hang like pinned stars.",
        {"west": "saw_core_sanctum", "northeast": "saw_chronomancer_study"},
        mobs=["chronomancer_remnant"],
    ),
    "saw_chronomancer_study": _room(
        "Shattered Chronomancer's Study", "gravity_fracture",
        "Half a library floats intact here, its shelves still holding leather-bound star tables and hourglasses whose sand trickles upward.",
        {"southwest": "saw_pendulum_gallery"},
        mobs=["chronomancer_remnant", "void_weaver_acolyte"],
    ),

    # --- Sub-zone 4: The Obelisk Promenade (10 rooms, heptagonal star-loop) ---
    "saw_obelisk_first": _room(
        "First Obelisk: Dawn-Glass", "obelisk_promenade",
        "A nine-metre needle of pale slate glows with amber runes along its northern face. The heptagonal promenade curves sharply east from its base.",
        {"southwest": "saw_avenue_gate", "east": "saw_echo_alcove", "southeast": "saw_obelisk_second"},
        mobs=["obsidian_sentinel", "starlight_archer"], landmark=True,
    ),
    "saw_obelisk_second": _room(
        "Second Obelisk: Silver-Tide", "obelisk_promenade",
        "Frost feathers across the base of this tall monolith, chilling the air for ten paces around. A narrow crystal causeway branches north toward the Prism Vaults.",
        {"northwest": "saw_obelisk_first", "north": "saw_prism_threshold", "east": "saw_obelisk_third"},
        mobs=["astral_shard_elemental"],
    ),
    "saw_obelisk_third": _room(
        "Third Obelisk: Iron-Chime", "obelisk_promenade",
        "Deep resonant tones vibrate through the soles of your boots every few heartbeats, synced to the rotating rings of a distant spire.",
        {"west": "saw_obelisk_second", "southeast": "saw_obelisk_fourth", "in": "saw_obelisk_hearth"},
        mobs=["obelisk_channeled_golem"],
    ),
    "saw_obelisk_hearth": _room(
        "Hollow Inside the Third Obelisk", "obelisk_promenade",
        "A doorway of parted slate opens into a cool, hexagonal chamber lined with humming copper coils. Old offerings of star-glass rest on a central pedestal.",
        {"out": "saw_obelisk_third"},
        mobs=["prism_warden"],
    ),
    "saw_obelisk_fourth": _room(
        "Fourth Obelisk: Apex Gate", "obelisk_promenade",
        "Twin obelisks lean together here like crossed spears, framing the ascending star-bridge that climbs toward the Unmoored Observatory.",
        {"northwest": "saw_obelisk_third", "southwest": "saw_obelisk_fifth", "up": "saw_observatory_bridge_1"},
        mobs=["obelisk_channeled_golem", "chronomancer_remnant"], landmark=True,
    ),
    "saw_obelisk_fifth": _room(
        "Fifth Obelisk: Null-Choir", "obelisk_promenade",
        "Scorched runes mark this blackened pillar where an old ritual misfired. Void-hounds prowl its shadow, snapping at stray motes of light.",
        {"northeast": "saw_obelisk_fourth", "west": "saw_obelisk_sixth"},
        mobs=["null_hound", "void_weaver_acolyte"],
    ),
    "saw_obelisk_sixth": _room(
        "Sixth Obelisk: Tether-Cross", "obelisk_promenade",
        "Heavy anchor bolts hold the southern curve of the promenade steady against the pull of the Gravity Fracture just west of here.",
        {"east": "saw_obelisk_fifth", "west": "saw_ringwalk_east", "northwest": "saw_obelisk_seventh"},
        mobs=["gravity_drifter", "starlight_archer"],
    ),
    "saw_obelisk_seventh": _room(
        "Seventh Obelisk: Wayfarer's Mark", "obelisk_promenade",
        "Chalk tally marks left by passing veterans cover the lower plinth, warning of prism mirrors ahead and pointing back toward the Avenue Gate.",
        {"southeast": "saw_obelisk_sixth", "northwest": "saw_avenue_gate"},
        mobs=["prism_warden"],
    ),
    "saw_obelisk_plinth_spur": _room(
        "Collapsed Plinth Spur", "obelisk_promenade",
        "Half of an eighth obelisk lies toppled across an outer ledge, its broken tip still leaking faint blue sparks into the dark.",
        {"north": "saw_obelisk_fifth"},
        mobs=["chronomancer_remnant"],
    ),
    "saw_ley_confluence": _room(
        "Confluence of the Seven Lines", "obelisk_promenade",
        "A sunken circular mosaic sits dead centre of the heptagon, reached by a slender bridge from the Seventh Obelisk. Seven pale ley-threads meet in a blinding knot.",
        {"south": "saw_obelisk_seventh"},
        mobs=["obelisk_channeled_golem", "void_weaver_acolyte"], landmark=True,
    ),

    # --- Sub-zone 5: The Prism Vaults (9 rooms) ---
    "saw_prism_threshold": _room(
        "Threshold of the Prism Vaults", "prism_vaults",
        "Facets of rose and violet crystal rise into a vaulted arcade that hums like a choir of glass harps. Both the Archipelago and the Obelisk Promenade feed into this bright hall.",
        {"northwest": "saw_shattered_terrace", "south": "saw_obelisk_second", "northeast": "saw_hall_of_facets"},
        mobs=["prism_warden"], landmark=True,
    ),
    "saw_hall_of_facets": _room(
        "Hall of Shifting Facets", "prism_vaults",
        "Tall crystal columns split torchlight into ribbons of scarlet and gold. Shadows move half a beat behind the creatures casting them.",
        {"southwest": "saw_prism_threshold", "north": "saw_refraction_rotunda", "east": "saw_quartz_cloister"},
        mobs=["prism_warden", "starlight_archer"],
    ),
    "saw_quartz_cloister": _room(
        "The Quartz Cloister", "prism_vaults",
        "Arched bays of frosted crystal shelter carved alcoves where planar enchanters once stored lens-grinding rigs.",
        {"west": "saw_hall_of_facets", "northeast": "saw_lens_workshop"},
        mobs=["astral_shard_elemental", "void_weaver_acolyte"],
    ),
    "saw_lens_workshop": _room(
        "Shattered Lens Workshop", "prism_vaults",
        "Workbenches strewn with diamond dust and cracked telescope mirrors line this bright room. A hidden fissure in the crystal wall leads into a quiet stash.",
        {"southwest": "saw_quartz_cloister", "crack": "saw_prism_cache", "northwest": "saw_refraction_rotunda"},
        mobs=["chronomancer_remnant"],
    ),
    "saw_prism_cache": _room(
        "Hidden Prism Reliquary", "prism_vaults",
        "Behind a hairline seam in the quartz wall waits a dusty reliquary shelf holding untouched star-glass vials and an etched silver chest.",
        {"out": "saw_lens_workshop"},
        mobs=["prism_warden"],
    ),
    "saw_refraction_rotunda": _room(
        "The Refraction Rotunda", "prism_vaults",
        "A domed chamber of pure mirror-glass concentrates starlight onto a raised dais. Beams of focused radiance cross the floor in slow, burning sweeps.",
        {"south": "saw_hall_of_facets", "southeast": "saw_lens_workshop", "up": "saw_matriarch_dais"},
        mobs=["prism_warden", "obelisk_channeled_golem"], landmark=True,
    ),
    "saw_matriarch_dais": _room(
        "Dais of the Prism Matriarch", "prism_vaults",
        "High beneath the crystal crown of the vaults, floating mirror shards orbit a central spire of white fire. This is Vespera's throne.",
        {"down": "saw_refraction_rotunda", "east": "saw_mirror_balcony"},
        mobs=["vespera_prism_matriarch"], landmark=True,
    ),
    "saw_mirror_balcony": _room(
        "High Mirror Balcony", "prism_vaults",
        "A dizzying walkway of clear crystal wraps the outside of the vault dome, offering a shortcut view toward the Observatory bridge.",
        {"west": "saw_matriarch_dais"},
        mobs=["starlight_archer", "null_hound"],
    ),
    "saw_crystal_cistern": _room(
        "The Starlight Cistern", "prism_vaults",
        "Liquid light pools knee-deep in a carved obsidian basin beneath the rotunda, smelling sharply of rain and ozone.",
        {"up": "saw_prism_threshold"},
        mobs=["astral_shard_elemental", "rift_leech"],
    ),

    # --- Sub-zone 6: The Unmoored Observatory (8 rooms) ---
    "saw_observatory_bridge_1": _room(
        "Ascending Star-Bridge", "unmoored_observatory",
        "Wide steps of luminous glass climb steeply from the Fourth Obelisk into the thin, electric air surrounding the Unmoored Observatory.",
        {"down": "saw_obelisk_fourth", "northeast": "saw_observatory_bridge_2"},
        mobs=["obelisk_channeled_golem"],
    ),
    "saw_observatory_bridge_2": _room(
        "Windless Crown Span", "unmoored_observatory",
        "Halfway up the ascent, the bridge narrows between two floating braziers of cold violet fire. Every shard below looks like a dropped coal.",
        {"southwest": "saw_observatory_bridge_1", "north": "saw_observatory_vestibule"},
        mobs=["chronomancer_remnant", "starlight_archer"],
    ),
    "saw_observatory_vestibule": _room(
        "Observatory Vestibule", "unmoored_observatory",
        "Massive bronze doors stand ajar on silent hinges, revealing a circular foyer paved with inlaid constellations. Corridors curve left and right around the inner dome.",
        {"south": "saw_observatory_bridge_2", "northwest": "saw_west_orrery", "northeast": "saw_east_orrery"},
        mobs=["prism_warden", "null_hound"], landmark=True,
    ),
    "saw_west_orrery": _room(
        "West Orrery Gallery", "unmoored_observatory",
        "Clockwork planets of brass and jade revolve slowly overhead, casting sweeping shadows across marble benches and star-charts.",
        {"southeast": "saw_observatory_vestibule", "northeast": "saw_eclipse_antechamber"},
        mobs=["chronomancer_remnant", "void_weaver_acolyte"],
    ),
    "saw_east_orrery": _room(
        "East Orrery Gallery", "unmoored_observatory",
        "Shattered glass lenses crunch underfoot beside a great bronze armillary sphere still ticking in stubborn defiance of the broken sky.",
        {"southwest": "saw_observatory_vestibule", "northwest": "saw_eclipse_antechamber"},
        mobs=["obelisk_channeled_golem", "gravity_drifter"],
    ),
    "saw_eclipse_antechamber": _room(
        "Antechamber of the Eclipse", "unmoored_observatory",
        "A hushed crescent hall where the starlight dims to a silver corona. A broad spiral ramp leads up into the open dome of the Unmoored Archon.",
        {"southwest": "saw_west_orrery", "southeast": "saw_east_orrery", "up": "saw_unmoored_dome", "north": "saw_archon_archive"},
        mobs=["chronomancer_remnant", "prism_warden"],
    ),
    "saw_archon_archive": _room(
        "Sealed Star-Chart Archive", "unmoored_observatory",
        "Tall cedar cases sealed in wax hold scrolls charting realms far deeper and far deadlier than these mid-tier wastes.",
        {"south": "saw_eclipse_antechamber"},
        mobs=["null_hound", "void_weaver_acolyte"],
    ),
    "saw_unmoored_dome": _room(
        "The Unmoored Observatory Dome", "unmoored_observatory",
        "The dome roof has peeled away into open star-space. Seven broken brass arcs frame a floating obsidian altar where Archon Kalyx holds silent vigil beneath a burning miniature eclipse.",
        {"down": "saw_eclipse_antechamber"},
        mobs=["archon_kalyx_unmoored"], landmark=True,
    ),
}

# Add reciprocal links that connect dead-end spurs cleanly
ROOMS["saw_archipelago_spire"]["exits"]["down_skiff"] = "saw_smuggler_drop"
ROOMS["saw_smuggler_drop"]["exits"]["up"] = "saw_archipelago_spire"
ROOMS["saw_glass_orchard"]["exits"]["down"] = "saw_drift_hollow"
ROOMS["saw_sniper_perch"]["exits"]["north"] = "saw_tether_vault"
ROOMS["saw_obelisk_fifth"]["exits"]["south"] = "saw_obelisk_plinth_spur"
ROOMS["saw_obelisk_seventh"]["exits"]["north"] = "saw_ley_confluence"
ROOMS["saw_prism_threshold"]["exits"]["down"] = "saw_crystal_cistern"
ROOMS["saw_shattered_terrace"]["exits"]["west_perch"] = "saw_sniper_perch"


def verify_graph() -> dict[str, Any]:
    """Verify reachability, valid exits, zero 2x2 cardinal grid blocks, and zero dashes."""
    problems: list[str] = []

    # 1. Reachability BFS from ENTRY_ROOM_ID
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

    # 2. Strict zero 2x2 cardinal grid block check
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

    # 3. Prose & dash check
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
    """Spawn one Shattered Astral Wastes monster with fixed custom stats."""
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


class ShatteredAstralRespawnScript(DefaultScript):
    """Native Evennia DefaultScript handling queued respawns for Shattered Astral Wastes."""

    def at_script_creation(self):
        self.key = RESPAWN_SCRIPT_KEY
        self.desc = "Respawns slain Shattered Astral Wastes monsters."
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
    return create_script(ShatteredAstralRespawnScript, key=RESPAWN_SCRIPT_KEY)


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


def ensure_shattered_astral_wastes_area(
    anchor_room=None,
    batch_size: int = 30,
    spawn_mobs: bool = True,
    spawn_npcs: bool = True,
) -> dict[str, Any]:
    """Idempotently build or sync all 58 Shattered Astral Wastes rooms, exits, mobs, NPCs, and achievements."""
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
