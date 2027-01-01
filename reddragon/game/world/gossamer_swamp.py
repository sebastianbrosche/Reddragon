"""
The Gossamer Fen runtime: monsters (10,000 to 20,000 XP, levels 15 to 20),
party-of-3 special combat and room mechanics, native magic loot (charms,
rings, amulets, weapons), Evennia DefaultScript respawner, and short-batch
live DB builder.

Zero em dashes or en dashes. Metric units.
"""

from __future__ import annotations

import random
import time
from typing import Any

from django.db import transaction
from evennia.objects.models import ObjectDB
from evennia.prototypes import spawner
from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_object, create_script
from evennia.utils.search import search_object_by_tag

from world import gossamer_swamp_map as SM

ROOM_TAG_CAT = "gossamer_swamp_room"
EXIT_TAG_CAT = "gossamer_swamp_exit"
MOB_TAG_CAT = "gossamer_swamp_mob"
RESPAWN_SCRIPT_KEY = "gossamer_swamp_respawner"

# Respawn delays in seconds (longer for mini-bosses and Vaelgrath).
DEFAULT_RESPAWN_SECONDS = 240
MINIBOSS_RESPAWN_SECONDS = 300
BOSS_RESPAWN_SECONDS = 720


# ---------------------------------------------------------------------------
# 1. Monster Roster (16 species, 10,000 to 20,000 XP, party-of-3 tuned)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    "fen_leech_swarm": {
        "key": "a fen leech swarm",
        "short_name": "fen leech swarm",
        "aliases": ["leech", "leeches", "swarm", "fen leech"],
        "level": 15,
        "max_hp": 440,
        "dmg_min": 20,
        "dmg_max": 32,
        "xp_reward": 10000,
        "gold_min": 45,
        "gold_max": 80,
        "aggro": True,
        "attack_verb": "latches onto",
        "mechanics": ["blood_drain"],
        "loot_chance": 0.24,
        "loot_pool": ["small_charms", "utility"],
        "desc": (
            "A writhing mat of thumb-thick black marsh leeches slithering together "
            "through the reeds. They are deeply enthusiastic about your blood volume."
        ),
    },
    "bog_hound": {
        "key": "a bog hound",
        "short_name": "bog hound",
        "aliases": ["hound", "dog", "bog hound"],
        "level": 15,
        "max_hp": 420,
        "dmg_min": 22,
        "dmg_max": 34,
        "xp_reward": 10500,
        "gold_min": 45,
        "gold_max": 85,
        "aggro": True,
        "attack_verb": "mauls",
        "mechanics": ["pack_assist"],
        "loot_chance": 0.22,
        "loot_pool": ["small_charms", "rings"],
        "desc": (
            "A lean, mud-matted swamp hound with pale yellow eyes and webbed paws. "
            "It rarely hunts alone and never barks until its packmates are behind you."
        ),
    },
    "silt_creeper": {
        "key": "a silt creeper",
        "short_name": "silt creeper",
        "aliases": ["creeper", "silt creeper", "serpent"],
        "level": 16,
        "max_hp": 480,
        "dmg_min": 24,
        "dmg_max": 36,
        "xp_reward": 11000,
        "gold_min": 55,
        "gold_max": 95,
        "aggro": True,
        "attack_verb": "strikes",
        "mechanics": ["mire_venom"],
        "loot_chance": 0.26,
        "loot_pool": ["small_charms", "utility", "weapons_mid"],
        "quest_drop": ("mire_venom_gland", 0.55),
        "desc": (
            "A flat-headed amphibious viper the colour of wet peat, three metres long "
            "and dripping bitter green venom from its lower jaw."
        ),
    },
    "drowned_watchman": {
        "key": "a drowned watchman",
        "short_name": "drowned watchman",
        "aliases": ["watchman", "guard", "drowned"],
        "level": 16,
        "max_hp": 540,
        "dmg_min": 26,
        "dmg_max": 38,
        "xp_reward": 11500,
        "gold_min": 65,
        "gold_max": 110,
        "aggro": True,
        "attack_verb": "hacks",
        "mechanics": ["tank_check"],
        "loot_chance": 0.28,
        "loot_pool": ["rings", "weapons_mid"],
        "quest_drop": ("rusted_toll_key", 0.45),
        "desc": (
            "A waterlogged corpse in rusted Reedwatch chainmail, still gripping a "
            "notched halberd. Thirty years under peat have not improved its manners."
        ),
    },
    "fen_will_o_wisp": {
        "key": "a fen will-o'-wisp",
        "short_name": "will-o'-wisp",
        "aliases": ["wisp", "will-o-wisp", "lantern", "light"],
        "level": 16,
        "max_hp": 460,
        "dmg_min": 24,
        "dmg_max": 40,
        "xp_reward": 12000,
        "gold_min": 60,
        "gold_max": 115,
        "aggro": True,
        "attack_verb": "sears",
        "mechanics": ["wisp_dazzle"],
        "loot_chance": 0.30,
        "loot_pool": ["small_charms", "amulets"],
        "desc": (
            "A hovering sphere of cold blue marsh-fire that bobs politely just off the "
            "safe path, hoping you will step into a sinkhole out of curiosity."
        ),
    },
    "mire_lurker": {
        "key": "a mire lurker",
        "short_name": "mire lurker",
        "aliases": ["lurker", "mire lurker", "horror"],
        "level": 17,
        "max_hp": 620,
        "dmg_min": 28,
        "dmg_max": 44,
        "xp_reward": 13000,
        "gold_min": 75,
        "gold_max": 130,
        "aggro": True,
        "attack_verb": "drags at",
        "mechanics": ["drag_under"],
        "loot_chance": 0.30,
        "loot_pool": ["grand_charms", "rings"],
        "desc": (
            "A broad-shouldered ambush predator camouflaged in black mud and pondweed, "
            "with long hooked forelimbs built for pulling travellers under."
        ),
    },
    "peat_wight": {
        "key": "a peat wight",
        "short_name": "peat wight",
        "aliases": ["wight", "peat wight", "undead"],
        "level": 17,
        "max_hp": 580,
        "dmg_min": 28,
        "dmg_max": 42,
        "xp_reward": 13500,
        "gold_min": 80,
        "gold_max": 135,
        "aggro": True,
        "attack_verb": "chills",
        "mechanics": ["grave_chill"],
        "loot_chance": 0.30,
        "loot_pool": ["rings", "amulets"],
        "quest_drop": ("rusted_toll_key", 0.40),
        "desc": (
            "A leather-skinned bog corpse preserved by acidic peat, wrapped in sodden "
            "wool and radiating the dry cold of a winter cellar."
        ),
    },
    "bog_hag": {
        "key": "a bog hag",
        "short_name": "bog hag",
        "aliases": ["hag", "bog hag", "witch"],
        "level": 17,
        "max_hp": 560,
        "dmg_min": 30,
        "dmg_max": 46,
        "xp_reward": 14000,
        "gold_min": 85,
        "gold_max": 145,
        "aggro": True,
        "attack_verb": "hexes",
        "mechanics": ["poison_cloud"],
        "loot_chance": 0.32,
        "loot_pool": ["grand_charms", "amulets", "weapons_mid"],
        "desc": (
            "A stooped, sharp-toothed fen witch draped in crow feathers and sour moss, "
            "muttering curses that make iron tarnish on the spot."
        ),
    },
    "fen_troll": {
        "key": "a fen troll",
        "short_name": "fen troll",
        "aliases": ["troll", "fen troll", "brute"],
        "level": 18,
        "max_hp": 860,
        "dmg_min": 34,
        "dmg_max": 52,
        "xp_reward": 15000,
        "gold_min": 100,
        "gold_max": 170,
        "aggro": True,
        "attack_verb": "crushes",
        "mechanics": ["troll_regen", "tank_check"],
        "loot_chance": 0.34,
        "loot_pool": ["grand_charms", "weapons_mid", "rings"],
        "desc": (
            "Three metres of warty green muscle and bad intentions, wielding a root-knot "
            "club heavy enough to fold a solo adventurer like a camp stool."
        ),
    },
    "mire_zealot": {
        "key": "a mire zealot",
        "short_name": "mire zealot",
        "aliases": ["zealot", "cultist", "mire zealot"],
        "level": 18,
        "max_hp": 720,
        "dmg_min": 32,
        "dmg_max": 48,
        "xp_reward": 15500,
        "gold_min": 105,
        "gold_max": 175,
        "aggro": True,
        "attack_verb": "smites",
        "mechanics": ["pack_assist", "mire_venom"],
        "loot_chance": 0.34,
        "loot_pool": ["amulets", "rings", "grand_charms"],
        "desc": (
            "A silt-caked devotee of the Drowned Shrine wearing rotted crimson vestments "
            "over bronze scale, swinging a hooked censer-flail."
        ),
    },
    "spidranox_broodmother": {
        "key": "a spidranox broodmother",
        "short_name": "spidranox broodmother",
        "aliases": ["spidranox", "broodmother", "spider"],
        "level": 18,
        "max_hp": 780,
        "dmg_min": 34,
        "dmg_max": 50,
        "xp_reward": 16000,
        "gold_min": 110,
        "gold_max": 180,
        "aggro": True,
        "attack_verb": "fangs",
        "mechanics": ["mire_venom", "web_snare"],
        "loot_chance": 0.36,
        "loot_pool": ["grand_charms", "weapons_mid"],
        "quest_drop": ("mire_venom_gland", 0.70),
        "desc": (
            "A glossy black swamp spider the size of a pony, its abdomen banded in "
            "sickly ochre and trailing strands of steel-tough silk."
        ),
    },
    "silt_golem": {
        "key": "a silt golem",
        "short_name": "silt golem",
        "aliases": ["golem", "silt golem", "construct"],
        "level": 19,
        "max_hp": 1050,
        "dmg_min": 38,
        "dmg_max": 56,
        "xp_reward": 16500,
        "gold_min": 120,
        "gold_max": 200,
        "aggro": True,
        "attack_verb": "slams",
        "mechanics": ["tank_check"],
        "loot_chance": 0.38,
        "loot_pool": ["grand_charms", "rings", "amulets"],
        "desc": (
            "A hulking colossus of compacted black clay, river-stone and bronze temple "
            "bands. It hits like a falling lintel and requires a sturdy frontline."
        ),
    },
    "old_druid_of_nature": {
        "key": "Old Druid of the Nature",
        "short_name": "Old Druid of the Nature",
        "aliases": ["druid", "old druid", "old druid of the nature"],
        "proper_name": True,
        "is_miniboss": True,
        "level": 19,
        "max_hp": 980,
        "dmg_min": 36,
        "dmg_max": 54,
        "xp_reward": 17500,
        "gold_min": 180,
        "gold_max": 280,
        "aggro": True,
        "attack_verb": "lashes",
        "mechanics": ["druid_thorns", "poison_cloud", "troll_regen"],
        "loot_chance": 1.0,
        "loot_pool": ["druid_drops"],
        "quest_drop": ("pale_bog_orchid", 1.0),
        "desc": (
            "An ancient, moss-bearded hermit whose gnarled skin has half-fused with "
            "willow bark. He remembers when Gossamer was dry and holds every visitor "
            "personally responsible."
        ),
    },
    "mistweaver": {
        "key": "Mistweaver",
        "short_name": "Mistweaver",
        "aliases": ["mistweaver", "weaver", "mist"],
        "proper_name": True,
        "is_miniboss": True,
        "level": 19,
        "max_hp": 920,
        "dmg_min": 38,
        "dmg_max": 58,
        "xp_reward": 18000,
        "gold_min": 190,
        "gold_max": 300,
        "aggro": True,
        "attack_verb": "slices through",
        "mechanics": ["mist_mirrors", "grave_chill", "wisp_dazzle"],
        "loot_chance": 1.0,
        "loot_pool": ["mistweaver_drops"],
        "quest_drop": ("pale_bog_orchid", 1.0),
        "desc": (
            "A tall, shifting figure spun from silver fog and shards of cold glass. "
            "Three reflections move beside it, and none of them are polite."
        ),
    },
    "huge_spidranox": {
        "key": "Huge Spidranox",
        "short_name": "Huge Spidranox",
        "aliases": ["huge spidranox", "spidranox", "matriarch", "spider"],
        "proper_name": True,
        "is_miniboss": True,
        "level": 20,
        "max_hp": 1280,
        "dmg_min": 40,
        "dmg_max": 60,
        "xp_reward": 19000,
        "gold_min": 220,
        "gold_max": 350,
        "aggro": True,
        "attack_verb": "impales",
        "mechanics": ["mire_venom", "web_snare", "tank_check"],
        "loot_chance": 1.0,
        "loot_pool": ["spidranox_drops"],
        "quest_drop": ("mire_venom_gland", 1.0),
        "desc": (
            "The colossal matriarch of the Gossamer Core, spanning four metres across "
            "her barbed legs. Eight obsidian eyes measure which party member looks "
            "softest."
        ),
    },
    "vaelgrath_drowned_sovereign": {
        "key": "Vaelgrath, the Drowned Sovereign",
        "short_name": "Vaelgrath",
        "aliases": ["vaelgrath", "sovereign", "drowned sovereign", "boss", "king"],
        "proper_name": True,
        "is_boss": True,
        "level": 20,
        "max_hp": 2200,
        "dmg_min": 44,
        "dmg_max": 66,
        "xp_reward": 20000,
        "gold_min": 450,
        "gold_max": 700,
        "aggro": True,
        "attack_verb": "cleaves",
        "mechanics": ["boss_suite", "tank_check", "drag_under", "blood_drain", "poison_cloud"],
        "loot_chance": 1.0,
        "loot_pool": ["boss_drops"],
        "quest_drop": ("silt_stained_signet", 1.0),
        "desc": (
            "A towering monarch of petrified cypress, bronze plate and black water, "
            "crowned with a rusted circlet that weeps cold silt. He expects tribute "
            "and settles for corpses."
        ),
    },
}


# ---------------------------------------------------------------------------
# 2. Magic Loot Catalog (Charms, Rings, Amulets, Weapons, Quest/Utility Items)
# Compatible with world/jeweler.py and typeclasses/items.py!
# ---------------------------------------------------------------------------

def _jewel_item(
    slug: str,
    key: str,
    kind: str,
    bonuses: dict[str, int],
    price: int,
    desc: str,
    tier: str = "small",
    weight: float = 0.08,
    aliases: list[str] | None = None,
    extra_attrs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    from world.jeweler import bonus_text

    slot_map = {"ring": "finger", "necklace": "neck", "amulet": "amulet", "charm": None}
    slot = slot_map[kind]
    attrs: dict[str, Any] = {
        "category": "general" if kind == "charm" else "armor",
        "magic": True,
        "jewelry": True,
        "jewelry_kind": kind,
        "jewel_bonuses": dict(bonuses),
        "stats_text": "Bonuses: %s." % bonus_text(bonuses),
        "price": int(price),
        "value": int(price),
        "weight": weight,
        "material": "bog-gold, silver and fen-stone",
        "swamp_loot_slug": slug,
        "desc": desc,
    }
    if slot:
        attrs["slot"] = slot
        attrs["valid_verbs"] = ["wear"]
    if kind == "charm":
        attrs["is_charm"] = True
        attrs["charm_tier"] = tier
    if extra_attrs:
        attrs.update(extra_attrs)
    return {
        "slug": slug,
        "key": key,
        "aliases": list(aliases or []),
        "attrs": attrs,
    }


def _weapon_item(
    slug: str,
    key: str,
    weapon_type: str,
    damage_bonus: int,
    price: int,
    desc: str,
    stats: dict[str, int] | None = None,
    two_handed: bool = False,
    weight: float = 1.6,
    aliases: list[str] | None = None,
    extra_attrs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    attrs: dict[str, Any] = {
        "category": "weapon",
        "slot": "weapon",
        "valid_verbs": ["wield"],
        "magic": True,
        "weapon_type": weapon_type,
        "damage_bonus": int(damage_bonus),
        "two_handed": bool(two_handed),
        "stats": dict(stats or {}),
        "price": int(price),
        "value": int(price),
        "weight": weight,
        "material": "bog-iron and enchanted timber",
        "swamp_loot_slug": slug,
        "desc": desc,
    }
    if extra_attrs:
        attrs.update(extra_attrs)
    return {
        "slug": slug,
        "key": key,
        "aliases": list(aliases or []),
        "attrs": attrs,
    }


def _misc_item(
    slug: str,
    key: str,
    price: int,
    desc: str,
    weight: float = 0.2,
    aliases: list[str] | None = None,
    extra_attrs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    attrs: dict[str, Any] = {
        "category": "general",
        "magic": False,
        "price": int(price),
        "value": int(price),
        "weight": weight,
        "swamp_loot_slug": slug,
        "desc": desc,
    }
    if extra_attrs:
        attrs.update(extra_attrs)
    return {
        "slug": slug,
        "key": key,
        "aliases": list(aliases or []),
        "attrs": attrs,
    }


SWAMP_ITEMS: dict[str, dict[str, Any]] = {
    # Small Passive Inventory Charms
    "bog_amber_charm": _jewel_item(
        "bog_amber_charm", "Bog-Amber Small Charm", "charm",
        {"CON": 1, "HP": 6}, 220,
        "A thumb-sized lump of cloudy yellow bog-amber warm to the touch. Works passively from your inventory.",
        tier="small", aliases=["bog amber charm", "amber charm", "charm"],
    ),
    "wisp_glass_charm": _jewel_item(
        "wisp_glass_charm", "Wisp-Glass Small Charm", "charm",
        {"INT": 1, "SP": 6}, 220,
        "A teardrop of cool blue marsh-glass that hums quietly in your pocket. Works passively from your inventory.",
        tier="small", aliases=["wisp glass charm", "glass charm", "charm"],
    ),
    "leech_tooth_charm": _jewel_item(
        "leech_tooth_charm", "Leech-Tooth Small Charm", "charm",
        {"STR": 1, "EP": 6}, 220,
        "A tiny silver-capped fang carved from fen-bone. Works passively from your inventory.",
        tier="small", aliases=["leech tooth charm", "tooth charm", "charm"],
    ),
    # Grand & Relic Passive Inventory Charms
    "cypress_heart_charm": _jewel_item(
        "cypress_heart_charm", "Cypress-Heart Grand Charm", "charm",
        {"CON": 2, "AC": 1, "HP": 12}, 520,
        "Petrified cypress heartwood bound in bog-silver, lending stubborn resilience while carried.",
        tier="grand", aliases=["cypress heart charm", "cypress charm", "grand charm", "charm"],
    ),
    "mist_thread_charm": _jewel_item(
        "mist_thread_charm", "Mist-Thread Grand Charm", "charm",
        {"WIS": 2, "INT": 2, "SP": 12}, 540,
        "A tiny glass phial of captive Gossamer fog that sharpens spellcraft from your pack.",
        tier="grand", aliases=["mist thread charm", "mist charm", "grand charm", "charm"],
    ),
    "spidranox_fang_charm": _jewel_item(
        "spidranox_fang_charm", "Spidranox Fang Grand Charm", "charm",
        {"DEX": 2, "STR": 2, "EP": 10}, 540,
        "A polished obsidian spider fang wrapped in silk cord, quickening your strikes from your pack.",
        tier="grand", aliases=["spidranox fang charm", "fang charm", "grand charm", "charm"],
    ),
    "heart_of_the_drowned_fen": _jewel_item(
        "heart_of_the_drowned_fen", "Heart of the Drowned Fen", "charm",
        {"CON": 3, "STR": 2, "INT": 2, "HP": 20}, 1400,
        "A dark emerald stone pulled from Vaelgrath's Silt Throne, pulsing slowly like a deep tide.",
        tier="relic", aliases=["heart of the drowned fen", "drowned fen heart", "relic charm", "charm"],
    ),
    # Quest reward charms & jewelry
    "tamsin_antivenom_charm": _jewel_item(
        "tamsin_antivenom_charm", "Tamsin's Antivenom Charm", "charm",
        {"CON": 2, "HP": 10}, 450,
        "A sealed silver locket stuffed with bog-orchid petals and willow ash. Halves poison bog damage while carried.",
        tier="grand", aliases=["antivenom charm", "tamsin charm", "charm"],
        extra_attrs={"swamp_antivenom": True},
    ),
    "sovereign_fenglass_charm": _jewel_item(
        "sovereign_fenglass_charm", "Sovereign's Fen-Glass Charm", "charm",
        {"STR": 2, "INT": 2, "HP": 15, "SP": 15}, 1200,
        "A faceted prism of dark fen-glass set in Reedwatch bronze. Works passively from your inventory.",
        tier="relic", aliases=["fenglass charm", "sovereign charm", "charm"],
    ),
    "corvus_fenward_ring": _jewel_item(
        "corvus_fenward_ring", "Corvus's Fen-Ward Ring", "ring",
        {"CON": 2, "AC": 2}, 480,
        "A heavy bronze watchman's signet stamped with the Reedwatch bell.",
        aliases=["fen-ward ring", "corvus ring", "ring"],
    ),
    "brann_wayfinder_amulet": _jewel_item(
        "brann_wayfinder_amulet", "Brann's Wayfinder Amulet", "amulet",
        {"WIS": 2, "DEX": 2, "SP": 10, "waterwalking": 1}, 680,
        "A brass compass-amulet whose needle ignores marsh-fire and always finds dry ground.",
        aliases=["wayfinder amulet", "brann amulet", "amulet"],
        extra_attrs={"marsh_lantern_ward": True},
    ),
    # Dropped Rings, Amulets & Necklaces
    "mire_silver_ring": _jewel_item(
        "mire_silver_ring", "Mire-Silver Ring", "ring",
        {"DEX": 2, "AC": 1}, 360,
        "A slim ring of tarnished silver engraved with winding river-channels.",
        aliases=["mire silver ring", "silver ring", "ring"],
    ),
    "druids_briar_ring": _jewel_item(
        "druids_briar_ring", "Druid's Briar Ring", "ring",
        {"WIS": 2, "SP": 10, "regen": 1}, 620,
        "Living willow-briar twisted into a tight green band that never quite dries out.",
        aliases=["briar ring", "druid ring", "ring"],
    ),
    "sunken_bell_ring": _jewel_item(
        "sunken_bell_ring", "Ring of the Sunken Bell", "ring",
        {"STR": 2, "HP": 10}, 420,
        "Cast from bronze salvaged off Reedwatch's drowned belfry.",
        aliases=["sunken bell ring", "bell ring", "ring"],
    ),
    "amulet_of_still_water": _jewel_item(
        "amulet_of_still_water", "Amulet of Still Water", "amulet",
        {"CON": 2, "WIS": 2, "waterwalking": 1}, 580,
        "A smooth black river-stone caged in silver wire that steadies your footing over deep silt.",
        aliases=["still water amulet", "water amulet", "amulet"],
    ),
    "mistweaver_veil_amulet": _jewel_item(
        "mistweaver_veil_amulet", "Mistweaver's Veil Amulet", "amulet",
        {"INT": 3, "SP": 15}, 740,
        "A cold silver pendant framing a swirl of captive Gossamer mist.",
        aliases=["veil amulet", "mistweaver amulet", "amulet"],
    ),
    "silt_gold_torque": _jewel_item(
        "silt_gold_torque", "Silt-Gold Torque", "necklace",
        {"STR": 2, "CON": 2, "HP": 12}, 560,
        "A heavy twisted collar of dull river-gold dredged from the Drowned Shrine.",
        weight=0.35, aliases=["silt gold torque", "torque", "necklace"],
    ),
    # Magic Weapons
    "bog_iron_cleaver": _weapon_item(
        "bog_iron_cleaver", "Bog-Iron Cleaver", "slashing", 6, 480,
        "A broad dark-iron axe forged from bog ore, balanced to split shield-boards and troll bone alike.",
        stats={"STR": 2}, weight=2.1, aliases=["cleaver", "bog iron cleaver", "axe"],
    ),
    "spidranox_fang_dagger": _weapon_item(
        "spidranox_fang_dagger", "Spidranox Fang Dagger", "piercing", 5, 520,
        "A curved blade ground from a giant spider fang, faintly slick with green venom along the fuller.",
        stats={"DEX": 3}, weight=0.7, aliases=["fang dagger", "spidranox dagger", "dagger"],
    ),
    "old_druids_thornstaff": _weapon_item(
        "old_druids_thornstaff", "Old Druid's Thornstaff", "bludgeoning", 6, 720,
        "A two-metre staff of living willow-heart studded with iron-hard thorns.",
        stats={"WIS": 3, "SP": 12}, two_handed=True, weight=1.8,
        aliases=["thornstaff", "druid staff", "staff"],
    ),
    "mistweavers_glass_wand": _weapon_item(
        "mistweavers_glass_wand", "Mistweaver's Glass Wand", "piercing", 5, 720,
        "A slender rod of spun marsh-glass that leaves faint silver trails whenever you gesture.",
        stats={"INT": 3, "SP": 15}, weight=0.4,
        aliases=["glass wand", "mistweaver wand", "wand"],
        extra_attrs={"is_wand": True},
    ),
    "sovereigns_drowned_greatsword": _weapon_item(
        "sovereigns_drowned_greatsword", "Sovereign's Drowned Greatsword", "slashing", 9, 1500,
        "A monumental two-handed blade of blackened bronze and bog-steel, cold as the Silt Throne itself.",
        stats={"STR": 3, "CON": 2}, two_handed=True, weight=3.4,
        aliases=["drowned greatsword", "sovereign greatsword", "greatsword", "sword"],
    ),
    # Utility & Quest Items
    "marsh_lantern": _misc_item(
        "marsh_lantern", "a brass Marsh Lantern", 150,
        "A stout oil lantern with green-tinted storm glass. Carrying it anchors your bearings against Will-o'-Wisps in the Lantern Fen.",
        weight=0.6, aliases=["marsh lantern", "lantern", "brass lantern"],
        extra_attrs={"marsh_lantern_ward": True, "quest_item": True},
    ),
    "bog_moss_antidote": _misc_item(
        "bog_moss_antidote", "a phial of Bog-Moss Antidote", 45,
        "A bitter green draught brewed from marsh herbs. Drink it to steady your stomach against bog miasma.",
        weight=0.15, aliases=["antidote", "bog-moss antidote", "phial"],
        extra_attrs={"consumable_type": "potion", "effect": {"hp": 45}},
    ),
    "rusted_toll_key": _misc_item(
        "rusted_toll_key", "a rusted Reedwatch toll-key", 10,
        "A heavy iron key crusted with orange rust and stamped with the old Reedwatch bell-mark.",
        weight=0.15, aliases=["toll-key", "toll key", "rusted key", "key"],
        extra_attrs={"quest_item": True},
    ),
    "mire_venom_gland": _misc_item(
        "mire_venom_gland", "a mire-venom gland", 15,
        "A rubbery green venom sac carefully cut from a swamp predator. Herbalist Tamsin pays handsomely for these.",
        weight=0.2, aliases=["venom gland", "gland", "mire-venom gland"],
        extra_attrs={"quest_item": True},
    ),
    "pale_bog_orchid": _misc_item(
        "pale_bog_orchid", "a pale bog-orchid", 20,
        "A ghostly white marsh orchid with a clean, sharp fragrance that cuts right through peat rot.",
        weight=0.05, aliases=["bog-orchid", "bog orchid", "orchid", "flower"],
        extra_attrs={"quest_item": True},
    ),
    "silt_stained_signet": _misc_item(
        "silt_stained_signet", "Vaelgrath's silt-stained signet", 100,
        "A heavy bronze royal signet pulled from the Drowned Sovereign's hand. Warden Corvus will want to see this.",
        weight=0.1, aliases=["signet", "silt-stained signet", "vaelgrath signet"],
        extra_attrs={"quest_item": True},
    ),
}

LOOT_POOLS: dict[str, list[str]] = {
    "small_charms": ["bog_amber_charm", "wisp_glass_charm", "leech_tooth_charm"],
    "grand_charms": ["cypress_heart_charm", "mist_thread_charm", "spidranox_fang_charm"],
    "rings": ["mire_silver_ring", "sunken_bell_ring"],
    "amulets": ["amulet_of_still_water", "silt_gold_torque"],
    "weapons_mid": ["bog_iron_cleaver", "spidranox_fang_dagger"],
    "utility": ["bog_moss_antidote", "marsh_lantern"],
    "druid_drops": ["old_druids_thornstaff", "druids_briar_ring", "cypress_heart_charm"],
    "mistweaver_drops": ["mistweavers_glass_wand", "mistweaver_veil_amulet", "mist_thread_charm"],
    "spidranox_drops": ["spidranox_fang_dagger", "spidranox_fang_charm", "amulet_of_still_water"],
    "boss_drops": ["sovereigns_drowned_greatsword", "heart_of_the_drowned_fen", "mistweaver_veil_amulet", "druids_briar_ring"],
}


def spawn_swamp_item(slug: str, location) -> Any:
    """Spawn a Gossamer Fen item natively via evennia.prototypes.spawner."""
    spec = SWAMP_ITEMS.get(slug)
    if not spec:
        raise KeyError(f"Unknown swamp item slug: {slug}")
    proto = {
        "prototype_key": f"gossamer_swamp_item_{slug}",
        "typeclass": "typeclasses.items.GameItem",
        "key": spec["key"],
        "aliases": list(spec.get("aliases") or []),
        "location": location,
        "attrs": [(k, v) for k, v in spec["attrs"].items()],
        "tags": [(slug, "swamp_item")],
    }
    objs = spawner.spawn(proto)
    return objs[0] if objs else None


def has_marsh_lantern(char) -> bool:
    """Return True if char carries a Marsh Lantern or Brann's Wayfinder Amulet."""
    if char is None:
        return False
    for obj in getattr(char, "contents", []) or []:
        if getattr(obj.db, "marsh_lantern_ward", False):
            return True
        if getattr(obj.db, "swamp_loot_slug", None) in ("marsh_lantern", "brann_wayfinder_amulet"):
            return True
    return False


def has_antivenom_charm(char) -> bool:
    if char is None:
        return False
    for obj in getattr(char, "contents", []) or []:
        if getattr(obj.db, "swamp_antivenom", False):
            return True
        if getattr(obj.db, "swamp_loot_slug", None) == "tamsin_antivenom_charm":
            return True
    return False


# ---------------------------------------------------------------------------
# 3. Monster Spawning & Native Evennia DefaultScript Respawner
# ---------------------------------------------------------------------------

def spawn_swamp_monster(mob_id: str, room) -> Any:
    """Spawn one Gossamer Fen monster with fixed custom XP/HP/damage."""
    spec = MONSTER_SPECS[mob_id]
    proto = {
        "prototype_key": f"gossamer_swamp_mob_{mob_id}",
        "typeclass": "typeclasses.monsters.Monster",
        "key": spec["key"],
        "aliases": list(spec.get("aliases") or []),
        "location": room,
        "tags": [(mob_id, MOB_TAG_CAT), (SM.AREA_ID, "area_mob")],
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
            ("area", SM.AREA_ID),
            ("area_id", SM.AREA_ID),
            ("swamp_mob_id", mob_id),
            ("swamp_home_room_id", room.db.room_id if room else None),
            ("swamp_mechanics", list(spec.get("mechanics") or [])),
            ("is_boss", bool(spec.get("is_boss", False))),
            ("is_miniboss", bool(spec.get("is_miniboss", False))),
            ("fixed_custom_stats", True),
        ],
    }
    objs = spawner.spawn(proto)
    return objs[0] if objs else None


def is_swamp_monster(obj) -> bool:
    return bool(obj and getattr(obj.db, "swamp_mob_id", None))


def is_swamp_room(room) -> bool:
    return bool(room and getattr(room.db, "area_id", None) == SM.AREA_ID)


class GossamerSwampRespawnScript(DefaultScript):
    """Native Evennia DefaultScript that processes queued Gossamer Fen respawns."""

    def at_script_creation(self):
        self.key = RESPAWN_SCRIPT_KEY
        self.desc = "Respawns slain Gossamer Fen monsters with their exact custom stats."
        self.interval = 30
        self.persistent = True
        self.db.queue = []

    def at_repeat(self):
        now = time.time()
        queue = list(self.db.queue or [])
        if not queue:
            return
        remaining = []
        for entry in queue:
            if float(entry.get("at", 0)) > now:
                remaining.append(entry)
                continue
            mob_id = entry.get("mob_id")
            rid = entry.get("room_id")
            if mob_id not in MONSTER_SPECS or not rid:
                continue
            matches = search_object_by_tag(rid, category=ROOM_TAG_CAT)
            room = matches[0] if matches else None
            if room is None:
                continue
            # Avoid over-spawning beyond room spec count
            want = SM.ROOMS.get(rid, {}).get("mobs", []).count(mob_id)
            have = sum(1 for o in room.contents if getattr(o.db, "swamp_mob_id", None) == mob_id)
            if have < max(1, want):
                spawn_swamp_monster(mob_id, room)
        self.db.queue = remaining


def ensure_respawn_script():
    """Return the active GossamerSwampRespawnScript, creating it if missing."""
    from evennia.scripts.models import ScriptDB

    existing = ScriptDB.objects.filter(db_key=RESPAWN_SCRIPT_KEY).first()
    if existing:
        if not existing.is_active:
            existing.start()
        return existing
    return create_script(GossamerSwampRespawnScript, key=RESPAWN_SCRIPT_KEY)


def queue_respawn(mob_id: str, room_id: str, delay_seconds: int | None = None) -> int:
    spec = MONSTER_SPECS.get(mob_id, {})
    if delay_seconds is None:
        if spec.get("is_boss"):
            delay_seconds = BOSS_RESPAWN_SECONDS
        elif spec.get("is_miniboss"):
            delay_seconds = MINIBOSS_RESPAWN_SECONDS
        else:
            delay_seconds = DEFAULT_RESPAWN_SECONDS
    if not spec.get("is_boss"):
        delay_seconds = min(300, delay_seconds)
    script = ensure_respawn_script()
    q = list(script.db.queue or [])
    q.append({"mob_id": mob_id, "room_id": room_id, "at": time.time() + float(delay_seconds)})
    script.db.queue = q
    return int(delay_seconds)


# ---------------------------------------------------------------------------
# 4. Special Swamp Mechanics (Room Entry, Wisp Mislead, Combat Rounds, Death)
# ---------------------------------------------------------------------------

def _is_player_char(obj) -> bool:
    if obj is None:
        return False
    if getattr(obj.db, "is_monster", False):
        return False
    return bool(getattr(obj, "has_account", False) or obj.is_typeclass("typeclasses.characters.Character", exact=False))


def _party_allies_in_room(char, room) -> list[Any]:
    if not room:
        return []
    return [
        o for o in room.contents
        if o is not char and _is_player_char(o) and int(getattr(o.db, "hp", 0) or 0) > 0
    ]


def on_room_enter(moved_obj, room) -> None:
    """Called when a character enters a Gossamer Fen room."""
    if not is_swamp_room(room) or not _is_player_char(moved_obj):
        return
    # 1. Track region discovery for Fen Wayfarer achievement
    region = getattr(room.db, "swamp_region", None)
    if region:
        try:
            from world import gossamer_swamp_quests
            gossamer_swamp_quests.on_region_visited(moved_obj, region)
        except Exception:
            pass
    # 2. Poison Bog hazard check
    if getattr(room.db, "poison_bog", False):
        hp = int(getattr(moved_obj.db, "hp", 0) or 0)
        if hp > 5:
            con = int(getattr(moved_obj.db, "con", 10) or 10)
            raw = random.randint(9, 16) - max(0, (con - 12) // 3)
            dmg = max(4, raw)
            if has_antivenom_charm(moved_obj):
                dmg = max(2, dmg // 2)
            moved_obj.db.hp = max(1, hp - dmg)
            moved_obj.msg(
                "|g[Poison Bog]|n Sour yellow miasma curls around your boots, "
                "scouring your lungs for %d poison damage." % dmg
            )


def maybe_wisp_mislead(char, exit_obj, destination, rng=None):
    """In Lantern Fen wisp rooms, Will-o'-Wisps can deflect an exit move."""
    if not _is_player_char(char):
        return destination
    source = getattr(exit_obj, "location", None)
    if not is_swamp_room(source) or not getattr(source.db, "wisp_zone", False):
        return destination
    if has_marsh_lantern(char):
        return destination
    wis = int(getattr(char.db, "wis", 10) or 10)
    if wis >= 24:
        return destination
    # Check if there is a live wisp or haunted flat
    has_wisp = any(getattr(o.db, "swamp_mob_id", None) == "fen_will_o_wisp" for o in source.contents)
    chance = 0.40 if has_wisp else 0.25
    r = rng or random
    if r.random() >= chance:
        return destination
    alt_exits = [
        e for e in source.exits
        if e.destination and e.destination != destination and is_swamp_room(e.destination)
    ]
    if not alt_exits:
        return destination
    chosen = r.choice(alt_exits)
    char.msg(
        "|Y[Will-o'-Wisp]|n A pale blue marsh-light drifts just ahead of your boots. "
        "You follow it onto the wrong hummock (%s instead of %s)."
        % (chosen.key, exit_obj.key)
    )
    return chosen.destination


def is_dragged_under(char) -> bool:
    until = float(getattr(char.ndb, "swamp_dragged_until", 0) or 0)
    return time.time() < until


def on_swamp_monster_round(char, target, room_out=None, all_engaged=None, rng=None) -> list[str]:
    """Run special Gossamer Fen monster mechanics during _monster_attacks."""
    if not is_swamp_monster(target) or int(getattr(char.db, "hp", 0) or 0) <= 0:
        return []
    r = rng or random
    lines: list[str] = []
    mechs = list(getattr(target.db, "swamp_mechanics", None) or [])
    room = getattr(char, "location", None)
    allies = _party_allies_in_room(char, room)
    name = target.db.short_name or target.key
    cap_name = name[0].upper() + name[1:] if name else "The monster"

    # 1. Blood Drain (Fen Leech Swarm / Vaelgrath)
    if "blood_drain" in mechs and r.random() < 0.35:
        drain = r.randint(10, 18)
        char.db.hp = max(0, int(char.db.hp or 0) - drain)
        ep = int(getattr(char.db, "ep", 0) or 0)
        ep_loss = min(ep, r.randint(6, 12))
        if ep_loss > 0:
            char.db.ep = ep - ep_loss
        heal = max(5, drain)
        target.db.hp = min(int(target.db.max_hp or heal), int(target.db.hp or 0) + heal)
        lines.append(
            "|r[Blood Drain]|n %s drinks deeply, draining %d HP and %d EP to mend itself!"
            % (cap_name, drain, ep_loss)
        )

    # 2. Drag Under (Mire Lurker / Vaelgrath)
    if "drag_under" in mechs and r.random() < 0.28 and int(char.db.hp or 0) > 0:
        drown = r.randint(14, 24)
        if allies:
            # Party allies yank you back up faster and halve drowning damage!
            drown = max(6, drown // 2)
            char.db.hp = max(0, int(char.db.hp or 0) - drown)
            char.ndb.swamp_was_dragged_by = target.id
            lines.append(
                "|Y[Drag Under]|n %s tries to haul you beneath the black silt (%d damage), "
                "but your party hauls you back to air!" % (cap_name, drown)
            )
        else:
            char.db.hp = max(0, int(char.db.hp or 0) - drown)
            char.ndb.swamp_dragged_until = time.time() + 5.0
            char.ndb.swamp_was_dragged_by = target.id
            lines.append(
                "|r[Drag Under]|n %s drags you under the black silt for %d damage! "
                "You thrash for air, pinned for a moment." % (cap_name, drown)
            )

    # 3. Mire Venom / Poison Cloud
    if ("mire_venom" in mechs or "poison_cloud" in mechs) and r.random() < 0.30 and int(char.db.hp or 0) > 0:
        pdmg = r.randint(8, 16)
        if has_antivenom_charm(char):
            pdmg = max(3, pdmg // 2)
        char.db.hp = max(0, int(char.db.hp or 0) - pdmg)
        lines.append(
            "|g[Mire Venom]|n Toxic swamp venom burns through your veins for %d damage." % pdmg
        )

    # 4. Troll Regen / Druid Barkskin
    if "troll_regen" in mechs and int(target.db.hp or 0) > 0:
        cur_hp = int(target.db.hp or 0)
        max_hp = int(target.db.max_hp or cur_hp)
        if cur_hp < max_hp:
            regen = 25
            target.db.hp = min(max_hp, cur_hp + regen)
            lines.append("%s's wet flesh knits back together (+%d HP)." % (cap_name, regen))

    # 5. Tank-check Crushing Blow (brutal solo without high AC; mitigated with a party!)
    if "tank_check" in mechs and r.random() < 0.30 and int(char.db.hp or 0) > 0:
        from world import combat as _combat
        ac = int(_combat.armor_reduction(char) or 0)
        if allies:
            # Party splits pressure; sturdy tank absorbs the brunt
            best_ac = max([ac] + [int(_combat.armor_reduction(a) or 0) for a in allies])
            cleave = max(8, r.randint(14, 24) - best_ac)
            char.db.hp = max(0, int(char.db.hp or 0) - cleave)
            lines.append(
                "%s delivers a heavy cleave, blunted by your party's frontline (%d damage)."
                % (cap_name, cleave)
            )
        else:
            cleave = max(14, r.randint(24, 38) - ac)
            char.db.hp = max(0, int(char.db.hp or 0) - cleave)
            lines.append(
                "|r[Crushing Blow]|n %s slams you with full weight for %d damage! "
                "A tank and a party would have blunted that." % (cap_name, cleave)
            )

    # 6. Pack Assist (Bog Hounds / Mire Zealots)
    if "pack_assist" in mechs and room and r.random() < 0.30 and int(char.db.hp or 0) > 0:
        pack_mates = [
            o for o in room.contents
            if o is not target and getattr(o.db, "swamp_mob_id", None) == target.db.swamp_mob_id
            and int(getattr(o.db, "hp", 0) or 0) > 0
        ]
        if pack_mates:
            extra = r.randint(8, 14) * min(2, len(pack_mates))
            char.db.hp = max(0, int(char.db.hp or 0) - extra)
            lines.append(
                "|Y[Pack Flank]|n Another %s lunges from the reeds while you are busy (%d damage)!"
                % (name, extra)
            )

    # 7. Grave Chill / Wisp Dazzle / Mist Mirrors / Druid Thorns / Web Snare
    if "grave_chill" in mechs and r.random() < 0.25 and int(char.db.hp or 0) > 0:
        sp = int(getattr(char.db, "sp", 0) or 0)
        sp_loss = min(sp, r.randint(8, 16))
        if sp_loss > 0:
            char.db.sp = sp - sp_loss
            lines.append("%s's peat-cold touch drains %d SP from your focus." % (cap_name, sp_loss))

    if "web_snare" in mechs and r.random() < 0.22 and int(char.db.hp or 0) > 0:
        char.ndb.swamp_dragged_until = time.time() + 4.0
        lines.append("|Y[Web Snare]|n %s whips steel-tough silk across your boots!" % cap_name)

    if "druid_thorns" in mechs and r.random() < 0.28 and int(char.db.hp or 0) > 0:
        tdmg = r.randint(10, 16)
        char.db.hp = max(0, int(char.db.hp or 0) - tdmg)
        lines.append("%s's living briars lash back for %d damage." % (cap_name, tdmg))

    if "mist_mirrors" in mechs and r.random() < 0.28 and int(char.db.hp or 0) > 0:
        mdmg = r.randint(12, 20)
        char.db.hp = max(0, int(char.db.hp or 0) - mdmg)
        lines.append("%s splits into silver reflections and slashes from two angles (%d damage)." % (cap_name, mdmg))

    if "wisp_dazzle" in mechs and r.random() < 0.22 and int(char.db.hp or 0) > 0:
        lines.append("%s flares with cold blue fire, throwing off your depth perception." % cap_name)

    return lines


def on_swamp_monster_death(char, target, room, corpse=None, rng=None) -> list[Any]:
    """Handle Gossamer Fen loot drops, quest credit, achievements, and respawn."""
    if not is_swamp_monster(target):
        return []
    r = rng or random
    mob_id = target.db.swamp_mob_id
    spec = MONSTER_SPECS.get(mob_id, {})
    drop_loc = corpse if corpse is not None else room
    dropped: list[Any] = []

    # 1. Gold drop
    g_lo = int(spec.get("gold_min", 40))
    g_hi = int(spec.get("gold_max", 80))
    gold = r.randint(g_lo, max(g_lo, g_hi))
    if gold > 0 and char is not None:
        char.db.gold = int(getattr(char.db, "gold", 0) or 0) + gold
        char.msg("|yYou claim %d gold from %s.|n" % (gold, spec.get("short_name", target.key)))

    # 2. Magic loot drop (charms, rings, amulets, weapons - outside Gnosis!)
    chance = float(spec.get("loot_chance", 0.25))
    pools = list(spec.get("loot_pool") or [])
    if pools and drop_loc is not None and r.random() < chance:
        pool_key = r.choice(pools)
        candidates = LOOT_POOLS.get(pool_key, [])
        if candidates:
            slug = r.choice(candidates)
            item = spawn_swamp_item(slug, drop_loc)
            if item:
                dropped.append(item)
                if char is not None:
                    char.msg("|c[Magic Loot]|n %s drops %s." % (target.key, item.key))

    # Boss drops a guaranteed second magic treasure (charm + weapon/jewelry)
    if spec.get("is_boss") and drop_loc is not None:
        bonus_slug = "heart_of_the_drowned_fen" if not any(
            getattr(d.db, "swamp_loot_slug", None) == "heart_of_the_drowned_fen" for d in dropped
        ) else "sovereigns_drowned_greatsword"
        bonus_item = spawn_swamp_item(bonus_slug, drop_loc)
        if bonus_item:
            dropped.append(bonus_item)
            if char is not None:
                char.msg("|c[Boss Treasure]|n %s drops %s." % (target.key, bonus_item.key))

    # 3. Quest item drop
    qdrop = spec.get("quest_drop")
    if qdrop and drop_loc is not None:
        qslug, qchance = qdrop
        if r.random() < float(qchance):
            qitem = spawn_swamp_item(qslug, drop_loc)
            if qitem:
                dropped.append(qitem)
                if char is not None:
                    char.msg("%s leaves behind %s." % (target.key, qitem.key))

    # 4. Quests & achievements
    try:
        from world import gossamer_swamp_quests
        gossamer_swamp_quests.on_swamp_mob_killed(char, target)
    except Exception:
        pass

    # 5. Queue native DefaultScript respawn
    home_rid = getattr(target.db, "swamp_home_room_id", None) or (room.db.room_id if room else None)
    if home_rid:
        queue_respawn(mob_id, home_rid)

    return dropped


# ---------------------------------------------------------------------------
# 5. Live DB Sync (Short Transactions, Commit Every ~40 Rooms!)
# ---------------------------------------------------------------------------

def _find_room(rid: str):
    matches = search_object_by_tag(rid, category=ROOM_TAG_CAT)
    return matches[0] if matches else None


def _find_external_entry():
    for r in ObjectDB.objects.filter(db_typeclass_path__contains="Room"):
        if getattr(r.db, "room_id", None) == SM.EXTERNAL_ENTRY_ROOM_ID:
            return r
    return ObjectDB.objects.filter(db_key__iexact="Bandit Camp").first()


def _upsert_exit(direction: str, source, dest, tag_key: str):
    for ex in source.exits:
        if ex.key.lower() == direction.lower():
            if ex.destination != dest:
                ex.destination = dest
            return ex
    ex = create_object(
        "typeclasses.exits.Exit",
        key=direction,
        location=source,
        destination=dest,
    )
    ex.tags.add(tag_key, category=EXIT_TAG_CAT)
    return ex


def sync_swamp_world(batch_size: int = 40, spawn_mobs: bool = True, spawn_npcs: bool = True) -> dict:
    """Build or update all 212 Gossamer Fen rooms in short transactions."""
    room_ids = list(SM.ROOMS.keys())
    room_objs: dict[str, Any] = {}
    created_rooms = 0
    updated_rooms = 0

    # Pass 1: Upsert rooms in short transactions (<= batch_size per commit)
    for i in range(0, len(room_ids), batch_size):
        chunk = room_ids[i : i + batch_size]
        with transaction.atomic():
            for rid in chunk:
                spec = SM.ROOMS[rid]
                rm = _find_room(rid)
                if rm is None:
                    rm = create_object("typeclasses.rooms.Room", key=spec["title"])
                    rm.tags.add(rid, category=ROOM_TAG_CAT)
                    rm.tags.add(SM.AREA_ID, category="area")
                    created_rooms += 1
                else:
                    if rm.key != spec["title"]:
                        rm.key = spec["title"]
                    updated_rooms += 1
                rm.db.desc = spec["desc"]
                rm.db.short_desc = spec["desc"]
                rm.db.examine_desc = spec["examine"]
                rm.db.room_id = rid
                rm.db.area = SM.AREA_ID
                rm.db.area_id = SM.AREA_ID
                rm.db.is_gnosis = False
                rm.db.swamp_region = spec["region"]
                rm.db.poison_bog = bool(spec.get("poison_bog", False))
                rm.db.wisp_zone = bool(spec.get("wisp_zone", False))
                rm.db.safe_camp = bool(spec.get("safe_camp", False))
                rm.db.swamp_landmark = spec.get("landmark") or ""
                rm.db.swamp_searchable = spec.get("searchable") or ""
                room_objs[rid] = rm

    # Pass 2: Upsert exits in short transactions
    created_exits = 0
    for i in range(0, len(room_ids), batch_size):
        chunk = room_ids[i : i + batch_size]
        with transaction.atomic():
            for rid in chunk:
                src = room_objs[rid]
                for direction, dst_rid in SM.ROOMS[rid]["exits"].items():
                    dst = room_objs[dst_rid]
                    _upsert_exit(direction, src, dst, f"{rid}__{direction}")
                    created_exits += 1

    # Pass 3: Connect external entry (Bandit Camp southeast <-> gs_causeway_head northwest)
    ext = _find_external_entry()
    entry_linked = False
    if ext is not None:
        with transaction.atomic():
            head = room_objs[SM.ENTRY_ROOM_ID]
            _upsert_exit(SM.EXTERNAL_ENTRY_DIR, ext, head, "ext_bandit_to_swamp")
            _upsert_exit(SM.EXTERNAL_RETURN_DIR, head, ext, "ext_swamp_to_bandit")
            entry_linked = True

    # Pass 4: Spawn monsters in short transactions
    spawned_mobs = 0
    if spawn_mobs:
        for i in range(0, len(room_ids), batch_size):
            chunk = room_ids[i : i + batch_size]
            with transaction.atomic():
                for rid in chunk:
                    rm = room_objs[rid]
                    want_list = SM.ROOMS[rid].get("mobs", [])
                    if not want_list:
                        continue
                    existing_counts: dict[str, int] = {}
                    for o in rm.contents:
                        mid = getattr(o.db, "swamp_mob_id", None)
                        if mid:
                            existing_counts[mid] = existing_counts.get(mid, 0) + 1
                    needed: dict[str, int] = {}
                    for mid in want_list:
                        needed[mid] = needed.get(mid, 0) + 1
                    for mid, cnt in needed.items():
                        have = existing_counts.get(mid, 0)
                        for _ in range(max(0, cnt - have)):
                            spawn_swamp_monster(mid, rm)
                            spawned_mobs += 1

    # Pass 5: Spawn quest NPCs and ensure respawn script
    npcs_spawned = 0
    if spawn_npcs:
        from world import gossamer_swamp_quests
        npcs_spawned = gossamer_swamp_quests.ensure_swamp_npcs(room_objs)

    ensure_respawn_script()

    return {
        "total_rooms": len(room_objs),
        "created_rooms": created_rooms,
        "updated_rooms": updated_rooms,
        "exits_checked": created_exits,
        "entry_linked": entry_linked,
        "entry_from": ext.key if ext else None,
        "entry_from_id": ext.id if ext else None,
        "spawned_mobs": spawned_mobs,
        "npcs_spawned": npcs_spawned,
    }
