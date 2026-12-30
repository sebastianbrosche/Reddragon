"""
Blackspire Abyss: a mid-to-upper-mid tier subterranean demon-forged citadel
(levels 36 to 44).

Iron chain-bridges over bottomless pits, elevated magma aqueducts, curved
torture galleries, tiered soul-furnaces, the Demon-Forged Arsenal, and the
Cinder-Throne Sanctum. Tuned for solo veterans and coordinated parties pushing
350,000 to 1,100,000 XP per kill.

Standalone, idempotent module: call ensure_blackspire_abyss_area() to build or
sync all 58 rooms, exits, monsters, quest NPCs, respawn script, and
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

AREA_ID = "blackspire_abyss"
AREA_NAME = "Blackspire Abyss"
TIER_LABEL = "Mid-to-Upper-Mid Subterranean Citadel"
LEVEL_RANGE = (36, 44)
XP_RANGE = (350000, 1100000)

ENTRY_ROOM_ID = "bsa_winch_gate"
EXTERNAL_ANCHOR_IDS = ("io_barrow_crypt", "io_crossroads", "io_bandit_camp")
EXTERNAL_ENTRY_DIR = "descent"
EXTERNAL_RETURN_DIR = "up_out"

ROOM_TAG_CAT = "bsa_room"
EXIT_TAG_CAT = "bsa_exit"
MOB_TAG_CAT = "bsa_mob"
NPC_TAG_CAT = "bsa_npc"
RESPAWN_SCRIPT_KEY = "bsa_respawner"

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
        "summary": "Chance each round to squeeze in a rapid bonus strike at 70% damage.",
        "proc_chance": 0.35,
    },
    "volatile_flameblood": {
        "source": "Path of Exile",
        "label": "Volatile Flameblood",
        "summary": "On death, spawns a chasing molten ember orb that bursts for heavy fire damage.",
        "orb_dmg": 210,
    },
    "bleeding_stacks": {
        "source": "Path of Exile",
        "label": "Bleeding Stacks",
        "summary": "Applies stacking laceration wounds (up to 5 stacks) that deal extra damage if the target moves.",
        "per_stack_dmg": 28,
        "max_stacks": 5,
    },
    "healer_priority": {
        "source": "World of Warcraft",
        "label": "Healer Priority Target",
        "summary": "Channels a dark pact heal onto the lowest-HP demon in the room unless interrupted.",
        "heal_pct": 0.15,
    },
    "grab_toss": {
        "source": "Dark Souls",
        "label": "Chain Grab-Toss",
        "summary": "Snags a target with a barbed iron hook and slams them down, staggering them for 1 round.",
        "proc_chance": 0.24,
    },
    "mana_burn": {
        "source": "Diablo 2",
        "label": "Mana Burn",
        "summary": "Drains spell points on hit to stoke furnace flames.",
        "sp_drain": 42,
    },
    "multishot": {
        "source": "Diablo 2",
        "label": "Hellfire Multishot",
        "summary": "Looses a volley of three barbed bolts striking multiple party members at once.",
        "targets": 3,
    },
    "fear": {
        "source": "World of Warcraft",
        "label": "Howl of Dread (Fear)",
        "summary": "Shatters active spell chants and forces a random party member to flinch in terror.",
        "proc_chance": 0.25,
    },
    "conviction_aura": {
        "source": "Diablo 2",
        "label": "Conviction Aura",
        "summary": "Lowers party fire and holy resistances by 30% while active.",
        "res_penalty": 0.30,
    },
    "delayed_overhead_slam": {
        "source": "Dark Souls",
        "label": "Delayed Overhead Slam",
        "summary": "Winds up an anvil-heavy overhead blow for one round, crashing down for 2.2x damage next round.",
        "slam_mult": 2.2,
    },
    "poise_break_stagger": {
        "source": "Dark Souls",
        "label": "Poise-Break Stagger",
        "summary": "Focused burst breaks the boss's iron poise, exposing a 1-round window taking +35% damage.",
        "stagger_bonus": 0.35,
    },
    "spell_reflect": {
        "source": "World of Warcraft",
        "label": "Mirror-Iron Spell Reflect",
        "summary": "Periodically raises a polished slag shield that bounces 60% of spell damage back at the caster.",
        "reflect_pct": 0.60,
    },
    "proximity_shield": {
        "source": "Path of Exile",
        "label": "Proximity Shield",
        "summary": "Heat-shimmer dome cuts distant ranged and spell damage by 45% until attackers close in.",
        "ranged_reduction": 0.45,
    },
    "meteor_telegraph": {
        "source": "World of Warcraft",
        "label": "Molten Meteor Telegraph",
        "summary": "Marks the floor with a glowing slag ring; stacking splits the massive fire impact across the party.",
        "total_dmg": 620,
    },
    "frost_nova_on_death": {
        "source": "Diablo 2",
        "label": "Cinder-Quench Nova on Death",
        "summary": "Explodes on death in a flash-quenched wave of freezing steam and shrapnel.",
        "aoe_dmg": 185,
    },
}


def trigger_combat_round(mob, target, party=None, rng=None) -> list[dict[str, Any]]:
    """Execute one combat round of stolen mechanics for a Blackspire Abyss monster."""
    rng = rng or random
    mechs = list(getattr(mob.db, "area_mechanics", None) or [])
    party_list = list(party) if party else ([target] if target else [])
    events: list[dict[str, Any]] = []
    base_dmg = int(getattr(mob.db, "dmg_max", 140) or 140)

    if "conviction_aura" in mechs:
        events.append({
            "mechanic": "conviction_aura",
            "res_penalty": MECHANIC_SPECS["conviction_aura"]["res_penalty"],
            "message": f"{mob.key} burns with a suffocating Conviction Aura, stripping elemental wards.",
        })

    if "delayed_overhead_slam" in mechs:
        if getattr(mob.db, "slam_primed", False):
            mob.db.slam_primed = False
            dmg = int(base_dmg * MECHANIC_SPECS["delayed_overhead_slam"]["slam_mult"])
            events.append({
                "mechanic": "delayed_overhead_slam",
                "phase": "impact",
                "damage": dmg,
                "message": f"{mob.key} drops its delayed overhead slam for {dmg} shattering damage!",
            })
        elif rng.random() < 0.35:
            mob.db.slam_primed = True
            events.append({
                "mechanic": "delayed_overhead_slam",
                "phase": "telegraph",
                "damage": 0,
                "message": f"{mob.key} lifts its forge-hammer high above its helm, telegraphing a crushing slam.",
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
                "message": f"A molten boulder slams into the citadel floor, dealing {per_target} fire damage to each of {split} fighters.",
            })
        elif rng.random() < 0.30:
            mob.db.meteor_primed = True
            events.append({
                "mechanic": "meteor_telegraph",
                "phase": "telegraph",
                "message": f"{mob.key} brands a molten target ring underfoot. Gather close to split the meteor!",
            })

    if "bleeding_stacks" in mechs and target is not None:
        cur = int(getattr(target.db, "abyss_bleed_stacks", 0) or 0)
        nxt = min(MECHANIC_SPECS["bleeding_stacks"]["max_stacks"], cur + 1)
        target.db.abyss_bleed_stacks = nxt
        dot = nxt * MECHANIC_SPECS["bleeding_stacks"]["per_stack_dmg"]
        events.append({
            "mechanic": "bleeding_stacks",
            "stacks": nxt,
            "damage": dot,
            "message": f"{mob.key} rakes {target.key}, pushing Bleeding to {nxt} stacks ({dot} bleed damage).",
        })

    if "spell_reflect" in mechs and rng.random() < 0.30:
        mob.db.spell_reflect_active = True
        events.append({
            "mechanic": "spell_reflect",
            "reflect_pct": MECHANIC_SPECS["spell_reflect"]["reflect_pct"],
            "message": f"{mob.key} locks its mirror-iron shield forward, ready to bounce incoming spells.",
        })

    if "extra_fast" in mechs and rng.random() < MECHANIC_SPECS["extra_fast"]["proc_chance"]:
        bonus = max(1, int(base_dmg * 0.70))
        events.append({
            "mechanic": "extra_fast",
            "damage": bonus,
            "message": f"{mob.key} lunges in an Extra Fast flurry for {bonus} bonus damage.",
        })

    if "mana_burn" in mechs and target is not None:
        drain = MECHANIC_SPECS["mana_burn"]["sp_drain"]
        events.append({
            "mechanic": "mana_burn",
            "sp_drain": drain,
            "message": f"{mob.key} torches {drain} spell points straight out of {target.key}.",
        })

    if "multishot" in mechs and party_list:
        hits = party_list[: MECHANIC_SPECS["multishot"]["targets"]]
        dmg = max(1, int(base_dmg * 0.65))
        events.append({
            "mechanic": "multishot",
            "targets": len(hits),
            "damage_each": dmg,
            "message": f"{mob.key} fires a Hellfire Multishot fan hitting {len(hits)} defenders for {dmg} each.",
        })

    if "fear" in mechs and rng.random() < MECHANIC_SPECS["fear"]["proc_chance"]:
        events.append({
            "mechanic": "fear",
            "interrupts_chant": True,
            "message": f"{mob.key} bellows a hollow abyssal dread-cry, breaking active chants.",
        })

    if "grab_toss" in mechs and target is not None and rng.random() < MECHANIC_SPECS["grab_toss"]["proc_chance"]:
        events.append({
            "mechanic": "grab_toss",
            "stagger_rounds": 1,
            "message": f"{mob.key} hooks {target.key} with an iron chain and hurls them across the flagstones.",
        })

    if "healer_priority" in mechs:
        heal = max(1, int((getattr(mob.db, "max_hp", 3500) or 3500) * MECHANIC_SPECS["healer_priority"]["heal_pct"]))
        events.append({
            "mechanic": "healer_priority",
            "heal_amount": heal,
            "message": f"{mob.key} seals a blood-pact, restoring {heal} HP to its most wounded ally.",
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
            threshold = max(400, int((getattr(mob.db, "max_hp", 4000) or 4000) * 0.18))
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
    """Run on-death mechanics such as Volatile Flameblood and Cinder-Quench Nova."""
    mechs = list(getattr(mob.db, "area_mechanics", None) or [])
    events: list[dict[str, Any]] = []
    if "volatile_flameblood" in mechs:
        events.append({
            "mechanic": "volatile_flameblood",
            "damage": MECHANIC_SPECS["volatile_flameblood"]["orb_dmg"],
            "dmg_type": "fire",
            "message": f"A Volatile Flameblood ember tears free from {mob.key} and detonates in a burst of slag!",
        })
    if "frost_nova_on_death" in mechs:
        events.append({
            "mechanic": "frost_nova_on_death",
            "damage": MECHANIC_SPECS["frost_nova_on_death"]["aoe_dmg"],
            "dmg_type": "cold",
            "message": f"{mob.key} flash-quenches on death, hurling a freezing wave across the chamber!",
        })
    return events


# ---------------------------------------------------------------------------
# 2. Monster Roster (13 species, L36 to L44, 350,000 to 1,100,000 XP)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    "cinder_imp_pack": {
        "key": "a cinder imp pack",
        "short_name": "cinder imp pack",
        "aliases": ["imps", "imp pack", "cinder imps", "cinder imp pack"],
        "level": 36,
        "max_hp": 3400,
        "dmg_min": 96,
        "dmg_max": 142,
        "xp_reward": 350000,
        "gold_min": 820,
        "gold_max": 1250,
        "aggro": True,
        "attack_verb": "swarms",
        "mechanics": ["extra_fast", "volatile_flameblood"],
        "vulnerabilities": {"cold": 1.45, "holy": 1.35},
        "resistances": {"fire": 0.65, "poison": 0.35},
        "loot_chance": 0.28,
        "loot_pool": ["abyss_common"],
        "desc": (
            "Four soot-black fiends scrambling across chain links with white-hot pokers "
            "and grinning mouths full of sparks. Killing them leaves a volatile ember behind."
        ),
    },
    "chain_flayer": {
        "key": "a chain flayer",
        "short_name": "chain flayer",
        "aliases": ["flayer", "chain flayer"],
        "level": 37,
        "max_hp": 3850,
        "dmg_min": 104,
        "dmg_max": 154,
        "xp_reward": 400000,
        "gold_min": 900,
        "gold_max": 1400,
        "aggro": True,
        "attack_verb": "whips",
        "mechanics": ["bleeding_stacks"],
        "vulnerabilities": {"holy": 1.40, "cold": 1.30},
        "resistances": {"fire": 0.50, "physical": 0.25},
        "loot_chance": 0.30,
        "loot_pool": ["abyss_common", "abyss_weapons"],
        "desc": (
            "A gaunt demon wrapped in rattling coils of razor-barbed anchor chain. "
            "Every lash opens deep bleeding cuts that punish anyone trying to bolt."
        ),
    },
    "magma_sluice_hound": {
        "key": "a magma sluice hound",
        "short_name": "magma hound",
        "aliases": ["hound", "magma hound", "sluice hound"],
        "level": 37,
        "max_hp": 4100,
        "dmg_min": 108,
        "dmg_max": 160,
        "xp_reward": 435000,
        "gold_min": 960,
        "gold_max": 1480,
        "aggro": True,
        "attack_verb": "sears",
        "mechanics": ["volatile_flameblood", "extra_fast"],
        "vulnerabilities": {"cold": 1.50, "acid": 1.25},
        "resistances": {"fire": 0.75, "poison": 0.40},
        "loot_chance": 0.30,
        "loot_pool": ["abyss_common"],
        "desc": (
            "A slab-sided hellhound whose basalt hide drips bright orange slag onto "
            "the aqueduct grates with every bounding stride."
        ),
    },
    "inquisitor_mender": {
        "key": "an inquisitor blood-mender",
        "short_name": "inquisitor mender",
        "aliases": ["mender", "inquisitor", "blood-mender"],
        "level": 38,
        "max_hp": 3950,
        "dmg_min": 112,
        "dmg_max": 166,
        "xp_reward": 490000,
        "gold_min": 1080,
        "gold_max": 1650,
        "aggro": True,
        "attack_verb": "brands",
        "mechanics": ["healer_priority", "mana_burn"],
        "vulnerabilities": {"holy": 1.45, "physical": 1.30},
        "resistances": {"fire": 0.50, "psionic": 0.45},
        "loot_chance": 0.34,
        "loot_pool": ["abyss_jewelry"],
        "desc": (
            "A hooded demon surgeon carrying a glowing brazier of cautery needles. "
            "Ignore it and every fiend in the gallery gets stitched right back together."
        ),
    },
    "ash_iron_jailer": {
        "key": "an ash-iron jailer",
        "short_name": "ash-iron jailer",
        "aliases": ["jailer", "ash-iron jailer"],
        "level": 39,
        "max_hp": 4650,
        "dmg_min": 118,
        "dmg_max": 176,
        "xp_reward": 540000,
        "gold_min": 1180,
        "gold_max": 1820,
        "aggro": True,
        "attack_verb": "hooks",
        "mechanics": ["grab_toss", "bleeding_stacks"],
        "vulnerabilities": {"lightning": 1.35, "holy": 1.35},
        "resistances": {"fire": 0.55, "physical": 0.30},
        "loot_chance": 0.36,
        "loot_pool": ["abyss_armor"],
        "desc": (
            "A hulking warden in riveted pig-iron plate dragging a meat-hook chain thick "
            "enough to moor a galleon."
        ),
    },
    "soul_stoker_fiend": {
        "key": "a soul-stoker fiend",
        "short_name": "soul-stoker fiend",
        "aliases": ["stoker", "fiend", "soul-stoker"],
        "level": 39,
        "max_hp": 4500,
        "dmg_min": 122,
        "dmg_max": 182,
        "xp_reward": 585000,
        "gold_min": 1260,
        "gold_max": 1950,
        "aggro": True,
        "attack_verb": "scorches",
        "mechanics": ["mana_burn", "volatile_flameblood"],
        "vulnerabilities": {"cold": 1.45, "holy": 1.35},
        "resistances": {"fire": 0.65, "psionic": 0.40},
        "loot_chance": 0.36,
        "loot_pool": ["abyss_weapons", "abyss_jewelry"],
        "quest_drop": ("quenched_soul_ingot", 0.55),
        "desc": (
            "A horned smelter shovelling pale blue spirit-coal into an open belly-grate. "
            "It drinks spell energy straight off the air to stoke its furnace."
        ),
    },
    "abyssal_crossbowman": {
        "key": "an abyssal crossbowman",
        "short_name": "abyssal crossbowman",
        "aliases": ["crossbowman", "abyssal crossbowman"],
        "level": 40,
        "max_hp": 4400,
        "dmg_min": 128,
        "dmg_max": 192,
        "xp_reward": 640000,
        "gold_min": 1350,
        "gold_max": 2100,
        "aggro": True,
        "attack_verb": "skewers",
        "mechanics": ["multishot", "bleeding_stacks"],
        "vulnerabilities": {"cold": 1.35, "lightning": 1.35},
        "resistances": {"fire": 0.50, "poison": 0.45},
        "loot_chance": 0.38,
        "loot_pool": ["abyss_weapons"],
        "desc": (
            "A scarred legionnaire crouching behind a triple-prodded iron arbalest that "
            "fans three glowing hellfire bolts across the whole front line."
        ),
    },
    "dread_herald": {
        "key": "a Blackspire dread herald",
        "short_name": "dread herald",
        "aliases": ["herald", "dread herald"],
        "level": 41,
        "max_hp": 5100,
        "dmg_min": 134,
        "dmg_max": 202,
        "xp_reward": 700000,
        "gold_min": 1500,
        "gold_max": 2300,
        "aggro": True,
        "attack_verb": "blights",
        "mechanics": ["fear", "conviction_aura"],
        "vulnerabilities": {"holy": 1.50, "cold": 1.30},
        "resistances": {"fire": 0.60, "psionic": 0.55},
        "loot_chance": 0.40,
        "loot_pool": ["abyss_jewelry", "abyss_armor"],
        "desc": (
            "A tall banner-bearer carrying a charred brass standard etched with "
            "curse-sigils that unravel courage and elemental wards alike."
        ),
    },
    "slag_behemoth": {
        "key": "a slag behemoth",
        "short_name": "slag behemoth",
        "aliases": ["behemoth", "slag behemoth"],
        "level": 41,
        "max_hp": 6100,
        "dmg_min": 142,
        "dmg_max": 214,
        "xp_reward": 760000,
        "gold_min": 1620,
        "gold_max": 2500,
        "aggro": True,
        "attack_verb": "hammers",
        "mechanics": ["delayed_overhead_slam", "poise_break_stagger"],
        "vulnerabilities": {"cold": 1.45, "acid": 1.35},
        "resistances": {"fire": 0.70, "physical": 0.35},
        "loot_chance": 0.42,
        "loot_pool": ["abyss_armor", "abyss_weapons"],
        "quest_drop": ("quenched_soul_ingot", 0.65),
        "desc": (
            "A four-metre colossus poured from cooling foundry slag and bound with iron "
            "hoops. Every slow overhead heave threatens to flatten a careless tank."
        ),
    },
    "furnace_mirror_knight": {
        "key": "a furnace mirror-knight",
        "short_name": "mirror-knight",
        "aliases": ["knight", "mirror-knight", "furnace knight"],
        "level": 42,
        "max_hp": 5800,
        "dmg_min": 148,
        "dmg_max": 222,
        "xp_reward": 825000,
        "gold_min": 1750,
        "gold_max": 2700,
        "aggro": True,
        "attack_verb": "cleaves",
        "mechanics": ["spell_reflect", "proximity_shield"],
        "vulnerabilities": {"acid": 1.40, "physical": 1.30},
        "resistances": {"fire": 0.60, "lightning": 0.45},
        "loot_chance": 0.44,
        "loot_pool": ["abyss_armor"],
        "desc": (
            "An elite citadel guard wearing mirror-burnished black steel inside a dome "
            "of shimmering furnace heat. Fighters must step close while casters time their bursts."
        ),
    },
    "brimstone_matron": {
        "key": "a brimstone matron",
        "short_name": "brimstone matron",
        "aliases": ["matron", "brimstone matron"],
        "level": 43,
        "max_hp": 6400,
        "dmg_min": 156,
        "dmg_max": 234,
        "xp_reward": 890000,
        "gold_min": 1950,
        "gold_max": 2950,
        "aggro": True,
        "attack_verb": "incinerates",
        "mechanics": ["meteor_telegraph", "bleeding_stacks", "healer_priority"],
        "vulnerabilities": {"cold": 1.45, "holy": 1.40},
        "resistances": {"fire": 0.70, "poison": 0.50},
        "loot_chance": 0.48,
        "loot_pool": ["abyss_jewelry", "abyss_weapons"],
        "desc": (
            "A six-armed abyssal priestess ringed in drifting sulphur embers, calling "
            "down molten meteors while mending her lesser kin."
        ),
    },
    "forgemaster_krazul": {
        "key": "Forgemaster Krazul",
        "short_name": "Forgemaster Krazul",
        "aliases": ["krazul", "forgemaster", "forgemaster krazul"],
        "proper_name": True,
        "is_miniboss": True,
        "level": 44,
        "max_hp": 10500,
        "dmg_min": 172,
        "dmg_max": 258,
        "xp_reward": 980000,
        "gold_min": 2800,
        "gold_max": 4200,
        "aggro": True,
        "attack_verb": "forges",
        "mechanics": ["delayed_overhead_slam", "meteor_telegraph", "frost_nova_on_death"],
        "vulnerabilities": {"cold": 1.40, "holy": 1.30},
        "resistances": {"fire": 0.75, "physical": 0.30},
        "loot_chance": 1.0,
        "loot_pool": ["abyss_boss"],
        "quest_drop": ("krazul_anvil_key", 1.0),
        "desc": (
            "The colossal demon-smith of the Blackspire Arsenal, aproned in chainmail "
            "and wielding a quenching hammer hot enough to split basalt."
        ),
    },
    "malgorath_cinder_warden": {
        "key": "Malgorath, the Cinder Warden",
        "short_name": "Malgorath",
        "aliases": ["malgorath", "warden", "cinder warden"],
        "proper_name": True,
        "is_boss": True,
        "level": 44,
        "max_hp": 13800,
        "dmg_min": 188,
        "dmg_max": 282,
        "xp_reward": 1100000,
        "gold_min": 4200,
        "gold_max": 6400,
        "aggro": True,
        "attack_verb": "annihilates",
        "mechanics": ["conviction_aura", "fear", "bleeding_stacks", "poise_break_stagger", "meteor_telegraph"],
        "vulnerabilities": {"cold": 1.35, "holy": 1.35},
        "resistances": {"fire": 0.80, "poison": 0.60, "psionic": 0.45},
        "loot_chance": 1.0,
        "loot_pool": ["abyss_boss"],
        "quest_drop": ("malgorath_cinder_crown", 1.0),
        "desc": (
            "Seated atop the Cinder-Throne over a churning magma caldera, Malgorath "
            "wears blackened obsidian armor braided with living chains and a furnace "
            "roaring behind his visor."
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
        "stats_text": "Bonuses: " + ", ".join(bonus_parts) + "." if bonus_parts else "Abyssal citadel relic.",
        "price": price,
        "value": price,
        "weight": 0.8 if category != "general" else 0.18,
        "desc": desc,
        "area_item_slug": slug,
        "area_id": AREA_ID,
    }
    if extra:
        attrs.update(extra)
    return {"slug": slug, "key": key, "aliases": aliases, "attrs": attrs}


ITEMS: dict[str, dict[str, Any]] = {
    "chain_flayer_whipblade": _make_item(
        "chain_flayer_whipblade", "a barbed chain-flayer blade", "weapon", "weapon",
        {"STR": 4, "DEX": 4}, 3200,
        "A serrated iron falchion linked to a weighted pommel chain that bites deep on the follow-through.",
        ["whipblade", "flayer blade", "chain blade"],
        {"weapon_type": "sword", "dmg_min": 24, "dmg_max": 38},
    ),
    "soul_stoker_halberd": _make_item(
        "soul_stoker_halberd", "a soul-stoker poleaxe", "weapon", "weapon",
        {"STR": 5, "CON": 3, "HP": 55}, 3600,
        "A blackened foundry halberd whose crescent edge still glows faint orange near its socket.",
        ["poleaxe", "halberd", "stoker poleaxe"],
        {"weapon_type": "polearm", "dmg_min": 28, "dmg_max": 44, "two_handed": True},
    ),
    "mirror_iron_cuirass": _make_item(
        "mirror_iron_cuirass", "a mirror-iron cuirass", "armor", "torso",
        {"CON": 5, "AC": 8, "HP": 75}, 4100,
        "Polished volcanic steel breastplate crafted to shrug off both hammer blows and stray fireballs.",
        ["cuirass", "mirror cuirass", "mirror-iron cuirass"],
    ),
    "ash_jailer_gauntlets": _make_item(
        "ash_jailer_gauntlets", "ash-iron jailer gauntlets", "armor", "hands",
        {"STR": 4, "CON": 3, "AC": 4}, 2700,
        "Riveted forge-gloves lined with cool lizard-leather that never slip on a wet hilt.",
        ["gauntlets", "jailer gauntlets"],
    ),
    "dread_herald_signet": _make_item(
        "dread_herald_signet", "a dread herald signet", "armor", "finger",
        {"INT": 4, "WIS": 4, "SP": 50}, 3100,
        "A heavy brass ring stamped with the Blackspire standard, warm to the touch.",
        ["signet", "herald signet", "ring"],
        {"jewelry": True, "jewelry_kind": "ring"},
    ),
    "brimstone_ember_amulet": _make_item(
        "brimstone_ember_amulet", "a brimstone ember amulet", "armor", "amulet",
        {"INT": 5, "CON": 3, "SP": 60}, 3500,
        "A caged sulphur crystal that hums steadily against the collarbone, feeding fiery incantations.",
        ["amulet", "ember amulet", "brimstone amulet"],
        {"jewelry": True, "jewelry_kind": "amulet"},
    ),
    "quenched_slag_charm": _make_item(
        "quenched_slag_charm", "a quenched slag charm", "general", None,
        {"CON": 4, "HP": 55, "AC": 2}, 2900,
        "A smooth droplet of flash-cooled furnace steel kept in the pack to dull heat and shock.",
        ["charm", "slag charm"],
        {"jewelry": True, "jewelry_kind": "charm"},
    ),
    "krazul_quench_hammer": _make_item(
        "krazul_quench_hammer", "Krazul's Quenching Maul", "weapon", "weapon",
        {"STR": 7, "CON": 5, "HP": 85}, 6400,
        "Forgemaster Krazul's prized war-maul, balanced so cleanly that a veteran can shatter stone poise in two swings.",
        ["maul", "krazul maul", "quenching maul"],
        {"weapon_type": "mace", "dmg_min": 34, "dmg_max": 52, "two_handed": True},
    ),
    "malgorath_cinder_mantle": _make_item(
        "malgorath_cinder_mantle", "Malgorath's Cinder-Woven Mantle", "armor", "cloak",
        {"STR": 4, "INT": 4, "CON": 5, "AC": 7, "HP": 90}, 7200,
        "Woven from fine black-iron wire and ash-silk, this heavy cloak turns embers aside like rain.",
        ["mantle", "cinder mantle", "malgorath cloak"],
    ),
    "cinder_warden_charm": _make_item(
        "cinder_warden_charm", "the Cinder Warden's Heart-Charm", "general", None,
        {"STR": 4, "CON": 4, "INT": 4, "HP": 75, "SP": 75}, 7600,
        "A thumb-sized crucible of sealed magma harvested from Malgorath's breastplate.",
        ["heart-charm", "warden charm", "charm"],
        {"jewelry": True, "jewelry_kind": "charm"},
    ),
    "quenched_soul_ingot": _make_item(
        "quenched_soul_ingot", "a quenched soul-ingot", "general", None,
        {}, 200,
        "A cool, blue-veined bar of furnace iron freed from the Blackspire smelters.",
        ["soul-ingot", "ingot"],
        {"quest_item": True},
    ),
    "krazul_anvil_key": _make_item(
        "krazul_anvil_key", "Krazul's Anvil Key", "general", None,
        {}, 350,
        "A heavy cast-iron key forged in the shape of a split anvil.",
        ["anvil key", "key"],
        {"quest_item": True},
    ),
    "malgorath_cinder_crown": _make_item(
        "malgorath_cinder_crown", "Malgorath's Cracked Cinder-Crown", "general", None,
        {}, 500,
        "A jagged iron circlet still smelling faintly of sulphur and caldera smoke.",
        ["cinder-crown", "crown"],
        {"quest_item": True},
    ),
}

LOOT_POOLS: dict[str, list[str]] = {
    "abyss_common": ["ash_jailer_gauntlets", "quenched_slag_charm", "dread_herald_signet"],
    "abyss_armor": ["mirror_iron_cuirass", "ash_jailer_gauntlets"],
    "abyss_jewelry": ["dread_herald_signet", "brimstone_ember_amulet", "quenched_slag_charm"],
    "abyss_weapons": ["chain_flayer_whipblade", "soul_stoker_halberd"],
    "abyss_boss": ["krazul_quench_hammer", "malgorath_cinder_mantle", "cinder_warden_charm"],
}


def roll_loot(mob_id: str, rng=None) -> list[str]:
    rng = rng or random
    spec = MONSTER_SPECS[mob_id]
    drops: list[str] = []
    qdrop = spec.get("quest_drop")
    if qdrop and rng.random() <= float(qdrop[1]):
        drops.append(qdrop[0])
    if rng.random() <= float(spec.get("loot_chance", 0.30)):
        pools = spec.get("loot_pool") or ["abyss_common"]
        pool_name = rng.choice(pools)
        choices = LOOT_POOLS.get(pool_name) or LOOT_POOLS["abyss_common"]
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
    "exiled_smith_darek": {
        "key": "Exiled Smith Darek",
        "aliases": ["darek", "smith", "exiled smith", "exiled smith darek"],
        "room_id": "bsa_winch_gate",
        "desc": (
            "A broad-chested dwarven-trained smith with burn scars across both forearms "
            "and a cooling bucket strapped to his pack. He escaped the Soul-Furnaces "
            "years ago and now pays handsomely to ruin their output."
        ),
    },
    "sister_vael": {
        "key": "Vigilant Sister Vael",
        "aliases": ["vael", "sister", "sister vael", "vigilant sister vael"],
        "room_id": "bsa_chain_guardhouse",
        "desc": (
            "An iron-jawed paladin scout checking the tension on a steel winch cable. "
            "She keeps a tidy ledger of every demon warden still breathing below."
        ),
    },
}

QUESTS: dict[str, dict[str, Any]] = {
    "quench_the_soul_furnaces": {
        "id": "quench_the_soul_furnaces",
        "name": "Quench the Soul-Furnaces",
        "giver": "exiled_smith_darek",
        "room_id": "bsa_winch_gate",
        "level_rec": 39,
        "summary": "Collect 4 quenched soul-ingots from Soul-Stoker Fiends and Slag Behemoths in the Soul-Furnaces.",
        "objectives": [{"item": "quenched_soul_ingot", "count": 4}],
        "reward_xp": 1200000,
        "reward_gold": 5500,
        "reward_item": "brimstone_ember_amulet",
    },
    "break_the_cinder_throne": {
        "id": "break_the_cinder_throne",
        "name": "Break the Cinder-Throne",
        "giver": "sister_vael",
        "room_id": "bsa_chain_guardhouse",
        "level_rec": 43,
        "summary": "Slay Forgemaster Krazul and Malgorath, the Cinder Warden, returning Krazul's Anvil Key and the Cinder-Crown.",
        "objectives": [
            {"item": "krazul_anvil_key", "count": 1},
            {"item": "malgorath_cinder_crown", "count": 1},
        ],
        "reward_xp": 2200000,
        "reward_gold": 11000,
        "reward_item": "cinder_warden_charm",
    },
}

ACHIEVEMENTS: dict[str, dict[str, Any]] = {
    "abyss_chain_crosser": {
        "name": "Chain-Crosser of Blackspire",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "Vigilant Sister Vael",
        "how": "Explore at least 25 rooms of the Blackspire Abyss.",
        "boon": "+3% experience from demonic monsters",
        "lines": [
            "{name} crossed the swaying chain-bridges and walked twenty-five chambers",
            "of the demon-forged citadel without falling into the caldera below.",
        ],
    },
    "furnace_breaker": {
        "name": "Soul-Furnace Breaker",
        "lifespan": "incarnation",
        "tier": "Incarnation",
        "issuer": "Exiled Smith Darek",
        "how": "Survive a Volatile Flameblood detonation and defeat a Soul-Furnace elite.",
        "boon": "+5% fire resistance in subterranean zones",
        "lines": [
            "When the smelter embers burst, {name} held ground and kept swinging",
            "until the Soul-Furnace fell silent.",
        ],
    },
    "cinder_warden_slayer": {
        "name": "Slayer of the Cinder Warden",
        "lifespan": "legendary",
        "tier": "Legendary",
        "issuer": "High Sovereign Valen",
        "how": "Defeat Malgorath, the Cinder Warden in the Cinder-Throne Sanctum.",
        "boon": "+3 CON, +3 STR, +35 HP",
        "lines": [
            "Above the churning magma caldera of Blackspire Abyss, {name} shattered",
            "the Cinder Warden's poise and claimed his iron crown.",
            "Even steeper realms await, yet this victory earns a permanent decree.",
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
    # --- Sub-zone 1: The Chain Descent (10 rooms) ---
    "bsa_winch_gate": _room(
        "The Iron Winch-Gate", "chain_descent",
        "A colossal timber-and-iron hoist crowns a vertical basalt shaft breathing warm sulphur air from the depths. Heavy chains rattle down into orange gloom while a narrow stone ledge winds east.",
        {"down": "bsa_first_landing", "east": "bsa_cable_locker"},
        mobs=[], landmark=True,
    ),
    "bsa_cable_locker": _room(
        "Oiled Cable Locker", "chain_descent",
        "Coils of greased anchor chain and spare iron shackles hang along damp granite walls. Lantern hooks stand ready for parties preparing to drop below.",
        {"west": "bsa_winch_gate"},
        mobs=["cinder_imp_pack"],
    ),
    "bsa_first_landing": _room(
        "First Chain Landing", "chain_descent",
        "The hoist cage rests on a bolted iron shelf jutting out over a sheer pit. Twin suspension bridges of welded chain links swing southwest and southeast into the dark.",
        {"up": "bsa_winch_gate", "southwest": "bsa_west_chain_bridge", "southeast": "bsa_east_chain_bridge"},
        mobs=["cinder_imp_pack"], landmark=True,
    ),
    "bsa_west_chain_bridge": _room(
        "West Suspension Chain-Bridge", "chain_descent",
        "Broad steel plates wired across taut chains creak underfoot as updrafts carry glowing soot past your face. Far below, molten rivers draw orange veins across the chasm floor.",
        {"northeast": "bsa_first_landing", "south": "bsa_chain_guardhouse"},
        mobs=["chain_flayer"],
    ),
    "bsa_east_chain_bridge": _room(
        "East Suspension Chain-Bridge", "chain_descent",
        "This narrower span sways sharply whenever a cinder imp sprints across its upper cables. Iron spikes line the railings to discourage resting.",
        {"northwest": "bsa_first_landing", "east": "bsa_aqueduct_intake"},
        mobs=["cinder_imp_pack", "magma_sluice_hound"],
    ),
    "bsa_chain_guardhouse": _room(
        "The Suspended Guardhouse", "chain_descent",
        "A fortified iron watch-box hangs from four thick rock-bolts, offering a brief breather before the citadel proper. Bridges lead southeast toward the Torture Galleries and down into the lower buttress.",
        {"north": "bsa_west_chain_bridge", "southeast": "bsa_gallery_entry", "down": "bsa_lower_buttress"},
        mobs=[], landmark=True,
    ),
    "bsa_lower_buttress": _room(
        "Lower Chain Buttress", "chain_descent",
        "Massive basalt arches brace the cliff wall against the weight of the citadel above. Dripping condensation hisses whenever it strikes hot iron struts.",
        {"up": "bsa_chain_guardhouse", "east": "bsa_pit_overhang"},
        mobs=["chain_flayer", "ash_iron_jailer"],
    ),
    "bsa_pit_overhang": _room(
        "Overhang Above the Bottomless Pit", "chain_descent",
        "A jagged spur of volcanic glass leans over a black drop whose bottom never catches the magma glow. A rusted ladder climbs northeast onto the lower aqueduct walkway.",
        {"west": "bsa_lower_buttress", "northeast": "bsa_aqueduct_arch_2"},
        mobs=["abyssal_crossbowman"],
    ),
    "bsa_winch_counterweight": _room(
        "Counterweight Shaft Ledge", "chain_descent",
        "Ten-tonne blocks of cast iron hang motionless on twin pulleys beside a forgotten stash of miner's wedges and oil flasks.",
        {"west": "bsa_east_chain_bridge"},
        mobs=["cinder_imp_pack"],
    ),
    "bsa_cinder_vent": _room(
        "Screaming Cinder Vent", "chain_descent",
        "A natural chimney blasts dry heat straight up from the foundry tier, rattling loose pebbles across the ledge.",
        {"south": "bsa_lower_buttress"},
        mobs=["magma_sluice_hound"],
    ),

    # --- Sub-zone 2: The Magma Aqueducts (10 rooms) ---
    "bsa_aqueduct_intake": _room(
        "Magma Aqueduct Intake", "magma_aqueducts",
        "A stone channel four metres wide pours bright molten ore out of the cliff face and sends it rushing along an elevated basalt trough. A narrow iron catwalk hugs the north rim.",
        {"west": "bsa_east_chain_bridge", "east": "bsa_aqueduct_arch_1", "south": "bsa_sluice_valve"},
        mobs=["magma_sluice_hound"], landmark=True,
    ),
    "bsa_sluice_valve": _room(
        "Bronze Sluice-Gate Platform", "magma_aqueducts",
        "Giant spoked wheels control heavy iron gates that divert molten slag down toward the Soul-Furnaces. The air tastes sharply of hot copper.",
        {"north": "bsa_aqueduct_intake", "southeast": "bsa_aqueduct_arch_2"},
        mobs=["soul_stoker_fiend"],
    ),
    "bsa_aqueduct_arch_1": _room(
        "First Aqueduct Span", "magma_aqueducts",
        "High basalt arches carry the glowing magma river across an open cavern. Heat shimmers off the iron walkway, making distant silhouettes wobble.",
        {"west": "bsa_aqueduct_intake", "southeast": "bsa_aqueduct_junction"},
        mobs=["magma_sluice_hound", "abyssal_crossbowman"],
    ),
    "bsa_aqueduct_arch_2": _room(
        "Lower Steam-Vent Catwalk", "magma_aqueducts",
        "Perforated iron grates run beneath the main magma trough, periodically venting scalding plumes of grey steam from the cooling pipes.",
        {"southwest": "bsa_pit_overhang", "northwest": "bsa_sluice_valve", "east": "bsa_aqueduct_junction"},
        mobs=["cinder_imp_pack", "soul_stoker_fiend"],
    ),
    "bsa_aqueduct_junction": _room(
        "Three-Channel Aqueduct Junction", "magma_aqueducts",
        "Here the molten stream splits into three roaring chutes: one pours east toward the Soul-Furnaces, another loops north to a cooling basin, and a stone stair drops south.",
        {"northwest": "bsa_aqueduct_arch_1", "west": "bsa_aqueduct_arch_2", "north": "bsa_quench_basin", "east": "bsa_furnace_entry", "south": "bsa_slag_spillway"},
        mobs=["slag_behemoth"], landmark=True,
    ),
    "bsa_quench_basin": _room(
        "The Boiling Quench Basin", "magma_aqueducts",
        "Underground spring water cascades into a terraced stone pool, exploding into rolling white mist wherever it kisses stray dribbles of magma.",
        {"south": "bsa_aqueduct_junction", "northeast": "bsa_steam_alcove"},
        mobs=["magma_sluice_hound", "inquisitor_mender"],
    ),
    "bsa_steam_alcove": _room(
        "Hidden Steam-Pipe Alcove", "magma_aqueducts",
        "Behind a curtain of warm mist sits a dry basalt pocket where escaped slaves once hid iron rations and a hammered silver ring.",
        {"southwest": "bsa_quench_basin"},
        mobs=["chain_flayer"],
    ),
    "bsa_slag_spillway": _room(
        "Crusting Slag Spillway", "magma_aqueducts",
        "Overflow magma cools here into twisted black ropes of glass that crunch beneath armored boots. A jagged arch opens southwest toward the Torture Galleries.",
        {"north": "bsa_aqueduct_junction", "southwest": "bsa_inquisitor_rotunda"},
        mobs=["slag_behemoth", "cinder_imp_pack"],
    ),
    "bsa_siphon_bridge": _room(
        "High Siphon Crossing", "magma_aqueducts",
        "A steep curved footbridge arches right over the glowing main trough, giving crossbowmen a commanding lane of fire.",
        {"down": "bsa_aqueduct_arch_1"},
        mobs=["abyssal_crossbowman"],
    ),
    "bsa_basalt_cistern": _room(
        "Deep Basalt Cistern", "magma_aqueducts",
        "Cool dark groundwater collects in a carved stone tank below the quench basin, offering rare silence amid the citadel's roar.",
        {"up": "bsa_quench_basin"},
        mobs=["ash_iron_jailer"],
    ),

    # --- Sub-zone 3: The Torture Galleries (10 rooms) ---
    "bsa_gallery_entry": _room(
        "Arch of the Iron Galleries", "torture_galleries",
        "Tall spiked portcullises stand cranked open into a curved cloister of blackened granite. Distant clanking chains echo along the ribbed ceiling.",
        {"northwest": "bsa_chain_guardhouse", "east": "bsa_flayer_hall", "south": "bsa_cell_ring_west"},
        mobs=["chain_flayer"], landmark=True,
    ),
    "bsa_flayer_hall": _room(
        "Hall of Hanging Chains", "torture_galleries",
        "Dozens of iron chains dangle from ceiling beams at shoulder height, chiming coldly whenever a combatant brushes through them.",
        {"west": "bsa_gallery_entry", "southeast": "bsa_inquisitor_rotunda"},
        mobs=["chain_flayer", "inquisitor_mender"],
    ),
    "bsa_cell_ring_west": _room(
        "West Inquisitor Cell-Row", "torture_galleries",
        "Barred iron cages line the outer curve of this gloomy corridor, their floors littered with rusted manacles and scratched tally marks.",
        {"north": "bsa_gallery_entry", "southeast": "bsa_cell_ring_south", "in": "bsa_forgotten_cell"},
        mobs=["ash_iron_jailer"],
    ),
    "bsa_forgotten_cell": _room(
        "Cell of the Broken Lock", "torture_galleries",
        "A loose flagstone in the back corner hides a shallow cache of smuggled whetstones and tarnished coins.",
        {"out": "bsa_cell_ring_west"},
        mobs=["cinder_imp_pack"],
    ),
    "bsa_cell_ring_south": _room(
        "South Inquisitor Cell-Row", "torture_galleries",
        "Brazier smoke curls sluggishly beneath low vaulted ribs. A narrow iron crawlway slips east behind the warden's rack-room.",
        {"northwest": "bsa_cell_ring_west", "northeast": "bsa_inquisitor_rotunda", "crawl": "bsa_wardens_shortcut"},
        mobs=["ash_iron_jailer", "inquisitor_mender"],
    ),
    "bsa_inquisitor_rotunda": _room(
        "The Inquisitor's Rotunda", "torture_galleries",
        "A circular amphitheatre of stepped black stone surrounds a sunken branding pit. Banners bearing the dread herald's sigil hang motionless in the dry heat.",
        {"northwest": "bsa_flayer_hall", "southwest": "bsa_cell_ring_south", "northeast": "bsa_slag_spillway", "east": "bsa_brazier_corridor"},
        mobs=["dread_herald", "inquisitor_mender"], landmark=True,
    ),
    "bsa_wardens_shortcut": _room(
        "Secret Warden's Passage", "torture_galleries",
        "An unlit service tunnel behind the iron cells bypasses the central rotunda and emerges beside the eastern brazier hall.",
        {"out": "bsa_cell_ring_south", "east": "bsa_brazier_corridor"},
        mobs=["chain_flayer"],
    ),
    "bsa_brazier_corridor": _room(
        "Corridor of Cold Braziers", "torture_galleries",
        "Tall iron tripods stand unlit along a sloping stone ramp that leads from the galleries straight into the lower Soul-Furnaces.",
        {"west": "bsa_inquisitor_rotunda", "northwest": "bsa_wardens_shortcut", "east": "bsa_furnace_pit_west"},
        mobs=["abyssal_crossbowman", "dread_herald"],
    ),
    "bsa_rack_chamber": _room(
        "The Iron-Gear Chamber", "torture_galleries",
        "Toothed brass winches and rusted stretching tables crowd a low side-room off the flayer hall.",
        {"north": "bsa_flayer_hall"},
        mobs=["ash_iron_jailer", "chain_flayer"],
    ),
    "bsa_confessor_alcove": _room(
        "Confessor's Ledger Alcove", "torture_galleries",
        "Shelves of charred vellum scrolls record centuries of Blackspire prisoners, guarded by a watchful demon surgeon.",
        {"south": "bsa_inquisitor_rotunda"},
        mobs=["inquisitor_mender", "dread_herald"],
    ),

    # --- Sub-zone 4: The Soul-Furnaces (10 rooms, multi-level gantry) ---
    "bsa_furnace_entry": _room(
        "Mouth of the Soul-Furnaces", "soul_furnaces",
        "Roaring drafts pull sparks through a twelve-metre iron arch into a cavern stacked with tiered smelting pits. Blue spirit-flames lick around the rim of every crucible.",
        {"west": "bsa_aqueduct_junction", "southeast": "bsa_furnace_gantry_north", "down": "bsa_furnace_pit_west"},
        mobs=["soul_stoker_fiend"], landmark=True,
    ),
    "bsa_furnace_pit_west": _room(
        "West Smelting Floor", "soul_furnaces",
        "Stacks of raw soul-ore wait beside glowing iron troughs on the lower foundry floor. Every hammer blow from the upper gantries rains fine soot down through the grates.",
        {"up": "bsa_furnace_entry", "west": "bsa_brazier_corridor", "east": "bsa_furnace_pit_center"},
        mobs=["soul_stoker_fiend", "slag_behemoth"],
    ),
    "bsa_furnace_pit_center": _room(
        "Crucible Heart", "soul_furnaces",
        "A massive octagonal smelter burns with blinding blue-white fire in the centre of the pit. Four iron chutes feed molten steel into waiting ingot moulds.",
        {"west": "bsa_furnace_pit_west", "northeast": "bsa_bellows_vault", "south": "bsa_slag_dump", "up": "bsa_furnace_gantry_south"},
        mobs=["slag_behemoth", "brimstone_matron"], landmark=True,
    ),
    "bsa_bellows_vault": _room(
        "The Great Bellows Chamber", "soul_furnaces",
        "Twin leather-and-iron bellows the size of cottages heave rhythmically, driving hurricane blasts of air into the Crucible Heart.",
        {"southwest": "bsa_furnace_pit_center", "east": "bsa_arsenal_gate"},
        mobs=["soul_stoker_fiend", "furnace_mirror_knight"],
    ),
    "bsa_slag_dump": _room(
        "Cooled Slag Heap", "soul_furnaces",
        "Jagged mounds of discarded foundry crust pile against the southern cavern wall, hiding half-melted weapons dropped by careless demons.",
        {"north": "bsa_furnace_pit_center"},
        mobs=["magma_sluice_hound", "slag_behemoth"],
    ),
    "bsa_furnace_gantry_north": _room(
        "North Gantry Catwalk", "soul_furnaces",
        "A high iron walkway rings the upper cavern fifteen metres above the crucibles, rattling with every pulse of the bellows below.",
        {"northwest": "bsa_furnace_entry", "southeast": "bsa_furnace_gantry_east"},
        mobs=["abyssal_crossbowman", "furnace_mirror_knight"],
    ),
    "bsa_furnace_gantry_east": _room(
        "East Gantry Overlook", "soul_furnaces",
        "Suspended ore-buckets glide along overhead cables here, swinging past an iron stair that descends toward the Demon-Forged Arsenal.",
        {"northwest": "bsa_furnace_gantry_north", "southwest": "bsa_furnace_gantry_south", "down": "bsa_arsenal_gate"},
        mobs=["furnace_mirror_knight", "dread_herald"],
    ),
    "bsa_furnace_gantry_south": _room(
        "South Gantry Catwalk", "soul_furnaces",
        "Hot blue updrafts billow straight through the grated decking from the Crucible Heart directly underfoot.",
        {"northeast": "bsa_furnace_gantry_east", "down": "bsa_furnace_pit_center", "west": "bsa_ash_balcony"},
        mobs=["brimstone_matron"],
    ),
    "bsa_ash_balcony": _room(
        "Soot-Caked Control Balcony", "soul_furnaces",
        "Iron levers and tally-boards sit abandoned on a small high perch overlooking the entire west smelting floor.",
        {"east": "bsa_furnace_gantry_south"},
        mobs=["soul_stoker_fiend", "inquisitor_mender"],
    ),
    "bsa_ingot_store": _room(
        "Cooled Ingot Strongroom", "soul_furnaces",
        "Rows of blue-veined soul-ingots cool in sand beds behind a half-melted iron grate.",
        {"north": "bsa_bellows_vault"},
        mobs=["furnace_mirror_knight"],
    ),

    # --- Sub-zone 5: The Demon-Forged Arsenal (10 rooms) ---
    "bsa_arsenal_gate": _room(
        "Gate of the Demon-Forged Arsenal", "demon_arsenal",
        "Two statues of armored fiends holding crossed war-mauls flank the tall obsidian archway leading into Forgemaster Krazul's workshops.",
        {"west": "bsa_bellows_vault", "up": "bsa_furnace_gantry_east", "northeast": "bsa_anvil_nave", "southeast": "bsa_kennel_run"},
        mobs=["furnace_mirror_knight"], landmark=True,
    ),
    "bsa_anvil_nave": _room(
        "The Great Anvil Nave", "demon_arsenal",
        "Sixteen massive basalt anvils line a vaulted smithy hall where sparks rain like red snow across the flagstones.",
        {"southwest": "bsa_arsenal_gate", "east": "bsa_quench_hall", "north": "bsa_weapon_racks"},
        mobs=["slag_behemoth", "soul_stoker_fiend"],
    ),
    "bsa_weapon_racks": _room(
        "Racks of Unfinished Blades", "demon_arsenal",
        "Hundreds of rough-forged halberds, barbed chains, and jagged greatswords wait in oiled oak frames along the northern wall.",
        {"south": "bsa_anvil_nave"},
        mobs=["abyssal_crossbowman", "furnace_mirror_knight"],
    ),
    "bsa_kennel_run": _room(
        "Hellhound Kennel Run", "demon_arsenal",
        "Scorched stone stalls smell of brimstone and wet iron. Heavy leash-rings bolted into the floor rattle with restless claws.",
        {"northwest": "bsa_arsenal_gate", "northeast": "bsa_quench_hall", "south": "bsa_hound_pit"},
        mobs=["magma_sluice_hound", "magma_sluice_hound"],
    ),
    "bsa_hound_pit": _room(
        "The Feeding Pit", "demon_arsenal",
        "A sunken ring of charred bones where Blackspire's magma hounds are trained to hunt in packs.",
        {"north": "bsa_kennel_run"},
        mobs=["magma_sluice_hound", "chain_flayer"],
    ),
    "bsa_quench_hall": _room(
        "Hall of Quenching Vats", "demon_arsenal",
        "Long troughs of hissing dark oil and cold brine flank a broad obsidian aisle leading straight toward the Forgemaster's Sanctum.",
        {"west": "bsa_anvil_nave", "southwest": "bsa_kennel_run", "east": "bsa_krazul_forge", "south": "bsa_caldera_approach"},
        mobs=["furnace_mirror_knight", "brimstone_matron"], landmark=True,
    ),
    "bsa_krazul_forge": _room(
        "Forgemaster Krazul's Hearth", "demon_arsenal",
        "A titanic anvil carved from a single fallen meteorite dominates this domed smithy. Forgemaster Krazul stands beside a roaring oil-vat, hammer raised.",
        {"west": "bsa_quench_hall", "north": "bsa_masterwork_vault"},
        mobs=["forgemaster_krazul"], landmark=True,
    ),
    "bsa_masterwork_vault": _room(
        "Krazul's Masterwork Vault", "demon_arsenal",
        "Behind the Forgemaster's hearth sit racks of mirror-iron plate and runed mauls reserved for the citadel's inner guard.",
        {"south": "bsa_krazul_forge"},
        mobs=["furnace_mirror_knight", "dread_herald"],
    ),
    "bsa_tempering_loft": _room(
        "Upper Tempering Loft", "demon_arsenal",
        "A narrow iron balcony overlooks the quenching vats, stacked with barrels of charcoal and powdered quartz.",
        {"down": "bsa_anvil_nave"},
        mobs=["abyssal_crossbowman"],
    ),
    "bsa_tongs_closet": _room(
        "Broken-Tool Recess", "demon_arsenal",
        "Snapped tongs, cracked crucibles, and a surprisingly intact iron coffer sit shoved into a cool basalt recess.",
        {"west": "bsa_krazul_forge"},
        mobs=["cinder_imp_pack"],
    ),

    # --- Sub-zone 6: The Cinder-Throne Sanctum (8 rooms) ---
    "bsa_caldera_approach": _room(
        "Causeway of the Caldera", "cinder_throne",
        "A massive obsidian bridge without railings marches south out over an open lake of slowly churning lava. Pillars of basalt frame the approach to the Cinder-Throne.",
        {"north": "bsa_quench_hall", "south": "bsa_obsidian_amphitheatre"},
        mobs=["dread_herald", "furnace_mirror_knight"], landmark=True,
    ),
    "bsa_obsidian_amphitheatre": _room(
        "Obsidian Amphitheatre", "cinder_throne",
        "Curved tiers of scorched stone encircle a wide duelling floor suspended over the caldera. Curved stairs sweep southwest and southeast around the central throne dais.",
        {"north": "bsa_caldera_approach", "southwest": "bsa_west_tribune", "southeast": "bsa_east_tribune"},
        mobs=["brimstone_matron", "slag_behemoth"], landmark=True,
    ),
    "bsa_west_tribune": _room(
        "West Tribune of Embers", "cinder_throne",
        "Tiered stone seats overlook the magma lake while iron braziers pour thick crimson smoke toward the cavern roof.",
        {"northeast": "bsa_obsidian_amphitheatre", "southeast": "bsa_throne_steps"},
        mobs=["dread_herald", "abyssal_crossbowman"],
    ),
    "bsa_east_tribune": _room(
        "East Tribune of Chains", "cinder_throne",
        "Great anchor chains pass right through the eastern gallery wall to keep the amphitheatre suspended above the lava.",
        {"northwest": "bsa_obsidian_amphitheatre", "southwest": "bsa_throne_steps"},
        mobs=["furnace_mirror_knight", "inquisitor_mender"],
    ),
    "bsa_throne_steps": _room(
        "Steps of the Cinder-Throne", "cinder_throne",
        "Nine broad steps of cracked obsidian climb toward a towering iron seat wreathed in living flame. Heat beats against your face like an open kiln.",
        {"northwest": "bsa_west_tribune", "northeast": "bsa_east_tribune", "up": "bsa_cinder_throne_dais", "south": "bsa_caldera_rim"},
        mobs=["brimstone_matron", "furnace_mirror_knight"],
    ),
    "bsa_caldera_rim": _room(
        "Southern Caldera Rim", "cinder_throne",
        "A narrow observation shelf behind the throne steps reveals deeper vertical shafts plunging toward far deadlier, higher-level realms below Blackspire.",
        {"north": "bsa_throne_steps"},
        mobs=["dread_herald"],
    ),
    "bsa_warden_reliquary": _room(
        "Warden's Ash Reliquary", "cinder_throne",
        "A small iron-doored alcove behind the throne dais holds battle-trophies claimed from fallen challengers.",
        {"west": "bsa_cinder_throne_dais"},
        mobs=["furnace_mirror_knight"],
    ),
    "bsa_cinder_throne_dais": _room(
        "The Cinder-Throne Sanctum", "cinder_throne",
        "Crowned by jagged obsidian spires above the glowing caldera, the Cinder-Throne radiates a crushing Conviction Aura. Malgorath, the Cinder Warden rises to meet all challengers.",
        {"down": "bsa_throne_steps", "east": "bsa_warden_reliquary"},
        mobs=["malgorath_cinder_warden"], landmark=True,
    ),
}

# Reciprocal links for side spurs
ROOMS["bsa_east_chain_bridge"]["exits"]["east_ledge"] = "bsa_winch_counterweight"
ROOMS["bsa_lower_buttress"]["exits"]["north"] = "bsa_cinder_vent"
ROOMS["bsa_aqueduct_arch_1"]["exits"]["up"] = "bsa_siphon_bridge"
ROOMS["bsa_quench_basin"]["exits"]["down"] = "bsa_basalt_cistern"
ROOMS["bsa_flayer_hall"]["exits"]["south"] = "bsa_rack_chamber"
ROOMS["bsa_inquisitor_rotunda"]["exits"]["north"] = "bsa_confessor_alcove"
ROOMS["bsa_bellows_vault"]["exits"]["south"] = "bsa_ingot_store"
ROOMS["bsa_anvil_nave"]["exits"]["up"] = "bsa_tempering_loft"
ROOMS["bsa_krazul_forge"]["exits"]["east"] = "bsa_tongs_closet"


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


class BlackspireAbyssRespawnScript(DefaultScript):
    """Native Evennia DefaultScript handling queued respawns for Blackspire Abyss."""

    def at_script_creation(self):
        self.key = RESPAWN_SCRIPT_KEY
        self.desc = "Respawns slain Blackspire Abyss monsters."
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
    return create_script(BlackspireAbyssRespawnScript, key=RESPAWN_SCRIPT_KEY)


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


def ensure_blackspire_abyss_area(
    anchor_room=None,
    batch_size: int = 30,
    spawn_mobs: bool = True,
    spawn_npcs: bool = True,
) -> dict[str, Any]:
    """Idempotently build or sync all 58 Blackspire Abyss rooms, exits, mobs, NPCs, and achievements."""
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
