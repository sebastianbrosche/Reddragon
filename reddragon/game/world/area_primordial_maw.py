"""
The Primordial Maw (True Endgame Zone 4, Levels 380 to 520).

The world-engine trench beneath Valenholm where ancient leviathans and
primordial Level 500+ raid titans dwell. Designed for post-10B XP parties
with over-100% skill mastery. 46 organic, non-grid rooms across 6
sub-regions, 12 monster species (12.0M to 25.0M XP, including three L500+
apex raid titans), 2 Task-Point overcap quests, and 3 achievements.

Zero em dashes or en dashes. Metric units. Phone-friendly single-paragraph
room descriptions with no hard line wraps.
"""

from __future__ import annotations

import random
from typing import Any

from django.db import transaction
from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

AREA_ID = "primordial_maw"
AREA_NAME = "The Primordial Maw"
LEVEL_MIN = 380
LEVEL_MAX = 520
ENTRY_ROOM_ID = "pm_trench_lip"

ROOM_TAG_CAT = "primordial_maw_room"
EXIT_TAG_CAT = "primordial_maw_exit"
MOB_TAG_CAT = "primordial_maw_mob"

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
    "enter": "out",
}

ORTHOGONAL_PAIRS = (
    ("north", "east"),
    ("north", "west"),
    ("south", "east"),
    ("south", "west"),
)

REGIONS = {
    "trench_lip": "Abyssal Trench Lip",
    "leviathan_bonefields": "Leviathan Bonefields",
    "world_engine_pistons": "The World-Engine Pistons",
    "brine_abyss": "Primordial Brine Abyss",
    "titan_crucible": "Titan Crucible Galleries",
    "core_of_creation": "The Core of Creation",
}


def _r(
    rid: str,
    title: str,
    region: str,
    desc: str,
    examine: str = "",
    mobs: list[str] | None = None,
    safe_camp: bool = False,
    landmark: str = "",
    hazard: str = "",
    elevation: int = 0,
) -> dict[str, Any]:
    return {
        "id": rid,
        "title": title,
        "region": region,
        "desc": desc,
        "examine": examine or desc,
        "mobs": list(mobs or []),
        "exits": {},
        "safe_camp": safe_camp,
        "landmark": landmark,
        "hazard": hazard,
        "elevation": elevation,
    }


def _link(rooms: dict[str, dict[str, Any]], src: str, direction: str, dst: str) -> None:
    opp = OPPOSITE_DIR[direction]
    if direction in rooms[src]["exits"] and rooms[src]["exits"][direction] != dst:
        raise ValueError(f"Duplicate exit {direction} on {src}")
    if opp in rooms[dst]["exits"] and rooms[dst]["exits"][opp] != src:
        raise ValueError(f"Duplicate return exit {opp} on {dst}")
    rooms[src]["exits"][direction] = dst
    rooms[dst]["exits"][opp] = src


# ---------------------------------------------------------------------------
# 1. Monster Roster (12 Species, Levels 385 to 520, 12.0M to 25.0M XP)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    "trench_devourer": {
        "key": "a trench devourer",
        "short_name": "trench devourer",
        "aliases": ["devourer", "trench devourer", "maw"],
        "level": 385,
        "max_hp": 620000,
        "dmg_min": 3100,
        "dmg_max": 4500,
        "xp": 12000000,
        "xp_reward": 12000000,
        "gold_min": 68000,
        "gold_max": 98000,
        "aggro": True,
        "attack_verb": "crushes",
        "vulnerabilities": ["lightning", "fire"],
        "resistances": ["cold", "acid", "physical"],
        "mechanics": ["tank_buster_cleave", "corpse_detonation"],
        "desc": (
            "An armoured abyssal gulper with three rows of translucent ivory "
            "fangs. Its pressurized belly ruptures violently when slain."
        ),
    },
    "brine_oracle": {
        "key": "a brine oracle",
        "short_name": "brine oracle",
        "aliases": ["oracle", "brine oracle", "seer"],
        "level": 398,
        "max_hp": 680000,
        "dmg_min": 3320,
        "dmg_max": 4820,
        "xp": 12900000,
        "xp_reward": 12900000,
        "gold_min": 74000,
        "gold_max": 106000,
        "aggro": True,
        "attack_verb": "drowns",
        "vulnerabilities": ["fire", "holy"],
        "resistances": ["cold", "poison", "psionic"],
        "mechanics": ["healer_summoner_pack", "telegraphed_aoe"],
        "desc": (
            "A tall bioluminescent mystic swathed in deep-sea coral mail. "
            "It sings pressure-hymns that mend trench beasts and crush unwarded lungs."
        ),
    },
    "engine_automaton": {
        "key": "a world-engine automaton",
        "short_name": "world-engine automaton",
        "aliases": ["automaton", "engine automaton", "golem"],
        "level": 412,
        "max_hp": 760000,
        "dmg_min": 3560,
        "dmg_max": 5180,
        "xp": 13800000,
        "xp_reward": 13800000,
        "gold_min": 80000,
        "gold_max": 115000,
        "aggro": True,
        "attack_verb": "pistons",
        "vulnerabilities": ["acid", "lightning"],
        "resistances": ["physical", "poison", "fire"],
        "mechanics": ["reflect_aura", "elemental_vuln_rotation"],
        "desc": (
            "A six-metre maintenance titan built from riveted primordial bronze "
            "and steam vents. Its spinning flywheel reflects careless spells."
        ),
    },
    "abyssal_kraken_spawn": {
        "key": "an abyssal kraken",
        "short_name": "abyssal kraken",
        "aliases": ["kraken", "abyssal kraken", "horror"],
        "level": 426,
        "max_hp": 840000,
        "dmg_min": 3800,
        "dmg_max": 5540,
        "xp": 14700000,
        "xp_reward": 14700000,
        "gold_min": 88000,
        "gold_max": 126000,
        "aggro": True,
        "attack_verb": "lashes",
        "vulnerabilities": ["lightning", "holy"],
        "resistances": ["cold", "acid", "poison"],
        "mechanics": ["phase_shift", "tank_buster_cleave"],
        "desc": (
            "A pale, blind tentacled leviathan hauling itself along the trench "
            "wall. At half health it sheds ink-black mist and doubles its sweep speed."
        ),
    },
    "primordial_hydra": {
        "key": "a primordial hydra",
        "short_name": "primordial hydra",
        "aliases": ["hydra", "primordial hydra", "serpent"],
        "level": 440,
        "max_hp": 940000,
        "dmg_min": 4080,
        "dmg_max": 5920,
        "xp": 15600000,
        "xp_reward": 15600000,
        "gold_min": 96000,
        "gold_max": 138000,
        "aggro": True,
        "attack_verb": "savages",
        "vulnerabilities": ["fire", "holy"],
        "resistances": ["poison", "acid", "cold"],
        "mechanics": ["healer_summoner_pack", "corpse_detonation", "enrage_timer"],
        "desc": (
            "A five-headed reef terror whose severed necks sprout steaming brine "
            "spores. Delaying the kill lets its heads synchronize into a frenzy."
        ),
    },
    "tectonic_juggernaut": {
        "key": "a tectonic juggernaut",
        "short_name": "tectonic juggernaut",
        "aliases": ["juggernaut", "tectonic juggernaut", "colossus"],
        "level": 454,
        "max_hp": 1060000,
        "dmg_min": 4380,
        "dmg_max": 6380,
        "xp": 16600000,
        "xp_reward": 16600000,
        "gold_min": 104000,
        "gold_max": 150000,
        "aggro": True,
        "attack_verb": "quakes",
        "vulnerabilities": ["cold", "psionic"],
        "resistances": ["physical", "fire", "lightning"],
        "mechanics": ["tank_buster_cleave", "reflect_aura", "telegraphed_aoe"],
        "desc": (
            "A living slab of mantle bedrock bound in bronze pistons. Its stomp "
            "sends a visible shockwave across the trench floor."
        ),
    },
    "core_seraph_remnant": {
        "key": "a core seraph remnant",
        "short_name": "core seraph remnant",
        "aliases": ["remnant", "core seraph", "seraph"],
        "level": 468,
        "max_hp": 1180000,
        "dmg_min": 4680,
        "dmg_max": 6820,
        "xp": 17600000,
        "xp_reward": 17600000,
        "gold_min": 114000,
        "gold_max": 164000,
        "aggro": True,
        "attack_verb": "purges",
        "vulnerabilities": ["poison", "cold"],
        "resistances": ["holy", "fire", "psionic"],
        "mechanics": ["elemental_vuln_rotation", "phase_shift", "healer_summoner_pack"],
        "desc": (
            "A fractured guardian left behind when the world-engine was first "
            "ignited. Its wings hum with white-hot creation runes."
        ),
    },
    "elder_leviathan": {
        "key": "an elder abyssal leviathan",
        "short_name": "elder leviathan",
        "aliases": ["leviathan", "elder leviathan", "titan"],
        "level": 482,
        "max_hp": 1340000,
        "dmg_min": 5020,
        "dmg_max": 7320,
        "xp": 18600000,
        "xp_reward": 18600000,
        "gold_min": 126000,
        "gold_max": 182000,
        "aggro": True,
        "attack_verb": "swallows",
        "vulnerabilities": ["lightning", "holy"],
        "resistances": ["cold", "physical", "acid"],
        "mechanics": ["telegraphed_aoe", "tank_buster_cleave", "corpse_detonation", "enrage_timer"],
        "desc": (
            "An ancient sea-dragon whose spine forms half the trench wall. "
            "Its pressure-roar collapses wards unless braced by a veteran Abjurer."
        ),
    },
    "chronicle_warden": {
        "key": "a genesis chronicle warden",
        "short_name": "chronicle warden",
        "aliases": ["warden", "chronicle warden", "keeper"],
        "level": 492,
        "max_hp": 1480000,
        "dmg_min": 5300,
        "dmg_max": 7740,
        "xp": 19300000,
        "xp_reward": 19300000,
        "gold_min": 136000,
        "gold_max": 196000,
        "aggro": True,
        "attack_verb": "unwrites",
        "vulnerabilities": ["physical", "acid"],
        "resistances": ["psionic", "holy", "lightning"],
        "mechanics": ["reflect_aura", "elemental_vuln_rotation", "phase_shift"],
        "desc": (
            "A tall bronze-and-ivory archivist etching the world's weight onto "
            "revolving stone cylinders. It shifts its ward polarity every third round."
        ),
    },
    "vorthak_trench_titan": {
        "key": "Vorthak, Titan of the Pistons",
        "short_name": "Vorthak",
        "aliases": ["vorthak", "trench titan", "piston titan"],
        "level": 500,
        "max_hp": 1850000,
        "dmg_min": 5700,
        "dmg_max": 8300,
        "xp": 20000000,
        "xp_reward": 20000000,
        "gold_min": 175000,
        "gold_max": 250000,
        "aggro": True,
        "is_miniboss": True,
        "is_raid_titan": True,
        "attack_verb": "pulverizes",
        "vulnerabilities": ["cold", "acid"],
        "resistances": ["fire", "physical", "lightning"],
        "mechanics": [
            "phase_shift",
            "telegraphed_aoe",
            "tank_buster_cleave",
            "enrage_timer",
            "elemental_vuln_rotation",
        ],
        "desc": (
            "A Level 500 primordial forge-titan forged directly into the main "
            "piston shaft of the world-engine. Every blow shakes loose boulders "
            "from the trench ceiling."
        ),
    },
    "thalassa_abyssal_mother": {
        "key": "Thalassa, Mother of the Trench",
        "short_name": "Thalassa",
        "aliases": ["thalassa", "abyssal mother", "mother"],
        "level": 510,
        "max_hp": 2250000,
        "dmg_min": 6150,
        "dmg_max": 8950,
        "xp": 22500000,
        "xp_reward": 22500000,
        "gold_min": 210000,
        "gold_max": 300000,
        "aggro": True,
        "is_miniboss": True,
        "is_raid_titan": True,
        "attack_verb": "crushes",
        "vulnerabilities": ["lightning", "fire"],
        "resistances": ["cold", "poison", "acid", "psionic"],
        "mechanics": [
            "healer_summoner_pack",
            "corpse_detonation",
            "telegraphed_aoe",
            "reflect_aura",
            "phase_shift",
            "enrage_timer",
        ],
        "desc": (
            "A Level 510 brood-sovereign coiled around the bioluminescent brine "
            "pillars. She spawns exploding leviathan-spawn while shielding herself "
            "behind mirrored water-pressure curtains."
        ),
    },
    "khor_vash_world_eater": {
        "key": "Khor-Vash, Heart of the World-Engine",
        "short_name": "Khor-Vash",
        "aliases": ["khor-vash", "khor", "world eater", "world-engine heart"],
        "level": 520,
        "max_hp": 2950000,
        "dmg_min": 6800,
        "dmg_max": 9900,
        "xp": 25000000,
        "xp_reward": 25000000,
        "gold_min": 300000,
        "gold_max": 450000,
        "aggro": True,
        "is_boss": True,
        "is_raid_titan": True,
        "attack_verb": "unmakes",
        "vulnerabilities": ["holy", "cold"],
        "resistances": ["fire", "physical", "poison", "psionic"],
        "mechanics": [
            "phase_shift",
            "telegraphed_aoe",
            "elemental_vuln_rotation",
            "tank_buster_cleave",
            "reflect_aura",
            "corpse_detonation",
            "healer_summoner_pack",
            "enrage_timer",
        ],
        "desc": (
            "The supreme Level 520 primordial titan coiled around Valenholm's "
            "beating world-engine core. Built for full post-10B XP raid parties "
            "wielding over-100% mastery, rotating Abjurer wards, Bard hymns, and "
            "Witch vulnerability probes."
        ),
    },
}


# ---------------------------------------------------------------------------
# 2. Task-Point Overcap Quests (2) and Achievements (3)
# ---------------------------------------------------------------------------

QUESTS: dict[str, dict[str, Any]] = {
    "pm_q_stabilize_the_pistons": {
        "id": "pm_q_stabilize_the_pistons",
        "name": "Stabilize the World-Engine Pistons",
        "area_id": AREA_ID,
        "giver_room": "pm_pressure_lock",
        "giver_name": "Chief Engineer Brannoc",
        "min_level": 380,
        "summary": (
            "Clear 5 World-Engine Automatons, 4 Tectonic Juggernauts, and bring "
            "down Vorthak (Level 500) to relieve pressure on the main shaft."
        ),
        "objectives": [
            {"mob": "engine_automaton", "count": 5},
            {"mob": "tectonic_juggernaut", "count": 4},
            {"mob": "vorthak_trench_titan", "count": 1},
        ],
        "rewards": {
            "xp": 60000000,
            "gold": 450000,
            "task_points": 60,
            "overcap_note": "Task Points unlock skill mastery caps past 100%.",
        },
    },
    "pm_q_silence_the_world_eater": {
        "id": "pm_q_silence_the_world_eater",
        "name": "Silence the World-Eater",
        "area_id": AREA_ID,
        "giver_room": "pm_bathysphere_hold",
        "giver_name": "Deep-Warden Nera",
        "min_level": 460,
        "summary": (
            "Vanquish Thalassa (Level 510) in the Brine Abyss and defeat "
            "Khor-Vash (Level 520) at the Core of Creation."
        ),
        "objectives": [
            {"mob": "thalassa_abyssal_mother", "count": 1},
            {"mob": "khor_vash_world_eater", "count": 1},
        ],
        "rewards": {
            "xp": 100000000,
            "gold": 900000,
            "task_points": 100,
            "overcap_note": "Task Points unlock skill mastery caps past 100%.",
        },
    },
}

ACHIEVEMENTS: dict[str, dict[str, Any]] = {
    "maw_delver": {
        "name": "Maw Delver",
        "lifespan": "legendary",
        "area_id": AREA_ID,
        "task_points": 15,
        "lines": [
            "You descended through every bonefield and piston gallery of the Primordial Maw.",
            "The weight of the world rests lighter on your shoulders.",
        ],
    },
    "titan_breaker": {
        "name": "Titan Breaker",
        "lifespan": "legendary",
        "area_id": AREA_ID,
        "task_points": 25,
        "lines": [
            "You felled both Vorthak and Thalassa in the deepest trench of Valenholm.",
            "Level 500 titans now speak your party's name in a whisper.",
        ],
    },
    "world_engine_sovereign": {
        "name": "World-Engine Sovereign",
        "lifespan": "legendary",
        "area_id": AREA_ID,
        "task_points": 40,
        "lines": [
            "You conquered Khor-Vash, Heart of the World-Engine, at Level 520.",
            "There is no ceiling left in the mortal world, only deeper mastery.",
        ],
    },
}


# ---------------------------------------------------------------------------
# 3. Non-Grid Room Graph (46 Rooms, 6 Sub-Regions, Zero 2x2 Cardinal Squares)
# ---------------------------------------------------------------------------

def _build_rooms() -> dict[str, dict[str, Any]]:
    rooms: dict[str, dict[str, Any]] = {}

    def add(*args, **kwargs):
        rm = _r(*args, **kwargs)
        rooms[rm["id"]] = rm

    # Region 1: Abyssal Trench Lip (7 rooms, elevation 0 to -2)
    add(
        "pm_trench_lip", "Lip of the Primordial Maw", "trench_lip",
        "A colossal rift splits the deep bedrock, descending into a churning haze of blue bioluminescence and steam. Heavy bronze chains vanish straight down into the abyss.",
        landmark="Trench Lip", elevation=0,
    )
    add(
        "pm_pressure_lock", "Pressure-Lock Outpost", "trench_lip",
        "Riveted bronze bulkheads and humming pressure-wards shelter a dry staging dock. Chief Engineer Brannoc taps vibrating gauges along the main manifold.",
        safe_camp=True, landmark="Pressure-Lock Outpost", elevation=0,
    )
    add(
        "pm_chainway_upper", "Upper Bronze Chainway", "trench_lip",
        "Iron-grate stairs bolted to massive anchor-links wind down the cliff face. Salt mist slicks every handrail.",
        mobs=["trench_devourer"], elevation=-1,
    )
    add(
        "pm_sunken_winch", "The Sunken Winch House", "trench_lip",
        "A stone crane-tower clings to the trench wall, its gear-drum seized by calcified barnacles the size of shields.",
        mobs=["trench_devourer", "brine_oracle"], elevation=-1,
    )
    add(
        "pm_barnacle_spur", "The Coral-Encrusted Spur", "trench_lip",
        "A dead-end ledge bristling with pale razor-coral overlooks the entire bonefield far below. Shattered diving bells lie half-buried in silt.",
        mobs=["brine_oracle"], landmark="Coral Spur", elevation=-1,
    )
    add(
        "pm_chainway_lower", "Lower Bronze Chainway", "trench_lip",
        "The stairs level onto a broad basalt shelf where cold brine drips steadily from overhead arches.",
        mobs=["trench_devourer"], elevation=-2,
    )
    add(
        "pm_maw_gatehouse", "The Trench Gatehouse", "trench_lip",
        "Twin bronze sluice-gates stand wedged open by a fallen leviathan jawbone, framing the entrance to the bonefields.",
        mobs=["engine_automaton"], elevation=-2,
    )

    # Region 2: Leviathan Bonefields (9 rooms, elevation -3 to -4)
    add(
        "pm_rib_canyon_entry", "Mouth of the Rib Canyon", "leviathan_bonefields",
        "Curved ribs thirty metres tall arch over a valley floor of grey silt like the hull of a sunken cathedral.",
        mobs=["trench_devourer", "brine_oracle"], landmark="Rib Canyon", elevation=-3,
    )
    add(
        "pm_marrow_pools", "The Glowing Marrow Pools", "leviathan_bonefields",
        "Shallow basins of pale turquoise brine bubble softly around cracked femur-bones. Predators wade silently through the luminous fog.",
        mobs=["brine_oracle", "abyssal_kraken_spawn"], hazard="abyssal_pressure", elevation=-3,
    )
    add(
        "pm_fossil_crown", "The Fossil Crown", "leviathan_bonefields",
        "A dead-end amphitheatre formed by a colossal horned skull houses glowing pearls of compressed primordial salt.",
        mobs=["primordial_hydra"], landmark="Fossil Crown", elevation=-3,
    )
    add(
        "pm_vertebra_causeway", "Vertebra Causeway", "leviathan_bonefields",
        "Broad fossilized spine-discs form stepping stones across a deep trench of swirling ink-dark water.",
        mobs=["abyssal_kraken_spawn"], elevation=-3,
    )
    add(
        "pm_silt_barrens", "The Pale Silt Barrens", "leviathan_bonefields",
        "Wide flats of bleached bone-dust stretch between jagged reefs of black basalt. Heavy drag-marks wind toward the eastern shafts.",
        mobs=["trench_devourer", "primordial_hydra"], elevation=-4,
    )
    add(
        "pm_ivory_arch", "The Great Ivory Arch", "leviathan_bonefields",
        "Two crossed tusks bridge a steaming hydrothermal fissure. Bronze warning bells dangle from the apex.",
        mobs=["engine_automaton", "abyssal_kraken_spawn"], elevation=-4,
    )
    add(
        "pm_hydra_nesting_bowl", "Hydra Nesting Bowl", "leviathan_bonefields",
        "Warm brine vents turn this sunken hollow into a lush thicket of glowing kelp and shed scales.",
        mobs=["primordial_hydra", "brine_oracle"], hazard="toxic_brine", elevation=-4,
    )
    add(
        "pm_bone_weir", "The Bone Weir", "leviathan_bonefields",
        "A dam of interlocked skulls channels rushing trench-water into the massive intake pipes of the World-Engine.",
        mobs=["engine_automaton"], elevation=-4,
    )
    add(
        "pm_intake_sluice", "World-Engine Intake Sluice", "leviathan_bonefields",
        "Roaring waterfalls of luminous brine pour through bronze grates into a humming subterranean machinery hall.",
        mobs=["engine_automaton", "tectonic_juggernaut"], elevation=-4,
    )

    # Region 3: The World-Engine Pistons (9 rooms, elevation -5 to -6)
    add(
        "pm_piston_gallery_west", "Western Piston Gallery", "world_engine_pistons",
        "Cyclopean bronze cylinders rise and fall with thunderous precision, pumping steam and molten light into the bedrock.",
        mobs=["engine_automaton", "tectonic_juggernaut"], landmark="Piston Gallery", elevation=-5,
    )
    add(
        "pm_steam_catwalk_north", "Northern Steam Catwalk", "world_engine_pistons",
        "Perforated iron walkways thread between rhythmic jets of scalding vapour. Gears the size of fortress walls grind slowly below.",
        mobs=["tectonic_juggernaut"], hazard="steam_burst", elevation=-5,
    )
    add(
        "pm_gear_vault", "The Gear-Vault Alcove", "world_engine_pistons",
        "A dead-end maintenance bay holds spare titanium teeth and engraved schematics of Valenholm's planetary crust.",
        mobs=["chronicle_warden"], landmark="Gear-Vault", elevation=-5,
    )
    add(
        "pm_flywheel_span", "The Great Flywheel Span", "world_engine_pistons",
        "A narrow stone bridge passes inches beside a spinning brass flywheel whose rim hums with static blue fire.",
        mobs=["engine_automaton", "core_seraph_remnant"], elevation=-6,
    )
    add(
        "pm_steam_catwalk_south", "Southern Steam Catwalk", "world_engine_pistons",
        "Condensation rains steadily from copper pipes overhead onto grooved steel plates.",
        mobs=["tectonic_juggernaut", "abyssal_kraken_spawn"], hazard="steam_burst", elevation=-5,
    )
    add(
        "pm_pressure_manifold", "Central Pressure Manifold", "world_engine_pistons",
        "Twelve bronze conduits converge at a glowing sapphire dial needle that trembles permanently in the red zone.",
        mobs=["core_seraph_remnant", "tectonic_juggernaut"], elevation=-6,
    )
    add(
        "pm_vorthak_shaft", "Vorthak's Piston Shaft", "world_engine_pistons",
        "The central drive-chamber towers fifty metres high around a glowing bronze piston. Vorthak, Titan of the Pistons, steps forward in a cloud of white steam.",
        mobs=["vorthak_trench_titan"], landmark="Vorthak's Shaft", elevation=-6,
    )
    add(
        "pm_condenser_hall", "The Brine Condenser Hall", "world_engine_pistons",
        "Vast cooling coils hiss as superheated water drops down into the dark bioluminescent abyss below.",
        mobs=["core_seraph_remnant"], elevation=-6,
    )
    add(
        "pm_abyss_drop_chute", "The Abyssal Drop Chute", "world_engine_pistons",
        "A spiral bronze stair descends along the outside of a cooling pipe into the Primordial Brine Abyss.",
        mobs=["elder_leviathan"], elevation=-6,
    )

    # Region 4: Primordial Brine Abyss (8 rooms, elevation -7 to -8)
    add(
        "pm_brine_floor", "Floor of the Brine Abyss", "brine_abyss",
        "Dense, glowing indigo brine pools ankle-deep across black volcanic sand. Pillars of living coral pulse like slow heartbeats.",
        mobs=["elder_leviathan", "brine_oracle"], hazard="abyssal_pressure", elevation=-7,
    )
    add(
        "pm_bathysphere_hold", "Bathysphere Refuge", "brine_abyss",
        "An ancient spherical diving dome wedged into a basalt arch radiates dry warmth and clean air. Deep-Warden Nera tends a glowing salt-lantern inside.",
        safe_camp=True, landmark="Bathysphere Refuge", elevation=-7,
    )
    add(
        "pm_luminous_trench_west", "Western Luminous Trench", "brine_abyss",
        "Curtains of glowing blue kelp drift across a winding gorge between sunken basalt monoliths.",
        mobs=["abyssal_kraken_spawn", "elder_leviathan"], elevation=-7,
    )
    add(
        "pm_monolith_ring", "Ring of Sunken Monoliths", "brine_abyss",
        "Seven obelisks predating mortal history encircle a calm eddy of glowing water. Runes along their flanks shift when viewed sideways.",
        mobs=["chronicle_warden", "core_seraph_remnant"], landmark="Sunken Monoliths", elevation=-8,
    )
    add(
        "pm_thalassa_grotto", "Thalassa's Brood Grotto", "brine_abyss",
        "A vaulted cavern lit by thousands of pulsing turquoise eggs opens above a deep brine cauldron. Thalassa, Mother of the Trench, uncoils in blinding bioluminescence.",
        mobs=["thalassa_abyssal_mother"], landmark="Thalassa's Grotto", elevation=-8,
    )
    add(
        "pm_luminous_trench_east", "Eastern Luminous Trench", "brine_abyss",
        "Hydrothermal chimneys belch black mineral smoke beside glowing cyan reefs.",
        mobs=["primordial_hydra", "elder_leviathan"], elevation=-8,
    )
    add(
        "pm_abyssal_shrine", "Shrine of the First Tide", "brine_abyss",
        "A dead-end grotto holds a perfectly smooth sphere of dry stone that repels all brine in a three-metre bubble.",
        mobs=["chronicle_warden"], landmark="First Tide Shrine", elevation=-8,
    )
    add(
        "pm_crucible_airlock", "Titan Crucible Airlock", "brine_abyss",
        "Massive bronze pressure-doors inscribed with creation glyphs seal the passage from the cold abyss to the molten core galleries.",
        mobs=["tectonic_juggernaut", "chronicle_warden"], elevation=-8,
    )

    # Region 5: Titan Crucible Galleries (8 rooms, elevation -8 to -9)
    add(
        "pm_conduit_vestibule", "Core Conduit Vestibule", "titan_crucible",
        "Rivers of liquid gold-white magma race inside transparent quartz pipes overhead, bathing the basalt hall in fierce brilliance.",
        mobs=["core_seraph_remnant", "chronicle_warden"], elevation=-8,
    )
    add(
        "pm_mantle_walk_north", "Northern Mantle Gallery", "titan_crucible",
        "The curved gallery hugs the outer shell of the planetary core. Heat-wards shimmer like soap bubbles along the floor.",
        mobs=["tectonic_juggernaut", "elder_leviathan"], hazard="core_heat", elevation=-9,
    )
    add(
        "pm_genesis_reliquary", "The Genesis Reliquary", "titan_crucible",
        "A hidden dead-end vault displays primordial blueprints etched onto sheets of solid platinum. A lone warden watches in silence.",
        mobs=["chronicle_warden", "core_seraph_remnant"], landmark="Genesis Reliquary", elevation=-9,
    )
    add(
        "pm_mantle_walk_south", "Southern Mantle Gallery", "titan_crucible",
        "Colossal anchor-bolts taller than trees pin the outer crust to the spinning world-engine frame.",
        mobs=["elder_leviathan", "core_seraph_remnant"], hazard="core_heat", elevation=-9,
    )
    add(
        "pm_resonance_hall", "Hall of Harmonic Anchors", "titan_crucible",
        "Tuning-forks of hammered bronze twenty metres high vibrate softly, keeping the tectonic plates in balance.",
        mobs=["chronicle_warden", "tectonic_juggernaut"], elevation=-9,
    )
    add(
        "pm_slag_bridge", "Bridge of First Fire", "titan_crucible",
        "An arch of fused diamond-stone crosses a roaring moat of primordial plasma.",
        mobs=["core_seraph_remnant", "elder_leviathan"], elevation=-9,
    )
    add(
        "pm_core_drop_well", "The Creation Drop-Well", "titan_crucible",
        "A circular shaft lined with glowing runes descends into the blazing chamber at the very centre of Valenholm.",
        mobs=["chronicle_warden"], elevation=-9,
    )
    add(
        "pm_warden_barrack", "Gallery of Silent Wardens", "titan_crucible",
        "Rows of dormant bronze guardians stand recessed into the cliff wall, their eyes flickering dimly as you pass.",
        mobs=["engine_automaton", "chronicle_warden"], elevation=-9,
    )

    # Region 6: The Core of Creation (5 rooms, elevation -10)
    add(
        "pm_core_landing", "Threshold of the World-Engine", "core_of_creation",
        "You step onto a floating ring of rune-locked obsidian orbiting a miniature sun of white-gold creation fire.",
        mobs=["chronicle_warden", "core_seraph_remnant"], landmark="World-Engine Threshold", elevation=-10,
    )
    add(
        "pm_core_arc_west", "Western Creation Arc", "core_of_creation",
        "Streams of liquid starlight flow along carved channels toward the central heart. Gravity hums in your bones.",
        mobs=["elder_leviathan", "tectonic_juggernaut"], hazard="core_heat", elevation=-10,
    )
    add(
        "pm_core_arc_east", "Eastern Creation Arc", "core_of_creation",
        "Bronze rings spin lazily around the eastern causeway, casting sharp geometric shadows across the glowing stone.",
        mobs=["core_seraph_remnant", "chronicle_warden"], hazard="core_heat", elevation=-10,
    )
    add(
        "pm_heart_bridge", "Causeway of the Primordial Heart", "core_of_creation",
        "A straight span of mirror-smooth adamant leads directly onto the central engine platform. The air thrums like a colossal drum.",
        mobs=["chronicle_warden", "elder_leviathan"], landmark="Heart Causeway", elevation=-10,
    )
    add(
        "pm_world_engine_heart", "Khor-Vash's World-Engine Heart", "core_of_creation",
        "At the absolute bottom of Valenholm, colossal brass rings orbit a blazing sphere of genesis fire. Khor-Vash, Heart of the World-Engine, unfurls in towering splendour to test the strongest parties alive.",
        mobs=["khor_vash_world_eater"], landmark="World-Engine Heart", hazard="genesis_pulse", elevation=-10,
    )

    # Connect all 46 rooms organically (strictly zero 2x2 cardinal squares)
    # Region 1: Abyssal Trench Lip
    _link(rooms, "pm_trench_lip", "west", "pm_pressure_lock")  # safe camp
    _link(rooms, "pm_trench_lip", "down", "pm_chainway_upper")
    _link(rooms, "pm_chainway_upper", "southeast", "pm_sunken_winch")
    _link(rooms, "pm_sunken_winch", "northeast", "pm_barnacle_spur")  # dead end
    _link(rooms, "pm_sunken_winch", "down", "pm_chainway_lower")
    _link(rooms, "pm_chainway_lower", "east", "pm_maw_gatehouse")
    _link(rooms, "pm_maw_gatehouse", "down", "pm_rib_canyon_entry")

    # Region 2: Leviathan Bonefields
    _link(rooms, "pm_rib_canyon_entry", "northeast", "pm_marrow_pools")
    _link(rooms, "pm_marrow_pools", "north", "pm_fossil_crown")  # dead end
    _link(rooms, "pm_marrow_pools", "southeast", "pm_vertebra_causeway")
    _link(rooms, "pm_vertebra_causeway", "east", "pm_ivory_arch")
    _link(rooms, "pm_rib_canyon_entry", "southeast", "pm_silt_barrens")
    _link(rooms, "pm_silt_barrens", "east", "pm_hydra_nesting_bowl")
    _link(rooms, "pm_hydra_nesting_bowl", "northeast", "pm_ivory_arch")  # organic loop
    _link(rooms, "pm_ivory_arch", "southeast", "pm_bone_weir")
    _link(rooms, "pm_bone_weir", "east", "pm_intake_sluice")
    _link(rooms, "pm_intake_sluice", "down", "pm_piston_gallery_west")

    # Region 3: World-Engine Pistons
    _link(rooms, "pm_piston_gallery_west", "northeast", "pm_steam_catwalk_north")
    _link(rooms, "pm_steam_catwalk_north", "north", "pm_gear_vault")  # dead end
    _link(rooms, "pm_steam_catwalk_north", "southeast", "pm_flywheel_span")
    _link(rooms, "pm_piston_gallery_west", "southeast", "pm_steam_catwalk_south")
    _link(rooms, "pm_steam_catwalk_south", "east", "pm_pressure_manifold")
    _link(rooms, "pm_flywheel_span", "south", "pm_pressure_manifold")  # organic loop
    _link(rooms, "pm_pressure_manifold", "east", "pm_vorthak_shaft")  # L500 Titan!
    _link(rooms, "pm_vorthak_shaft", "southeast", "pm_condenser_hall")
    _link(rooms, "pm_condenser_hall", "south", "pm_abyss_drop_chute")
    _link(rooms, "pm_abyss_drop_chute", "down", "pm_brine_floor")

    # Region 4: Primordial Brine Abyss
    _link(rooms, "pm_brine_floor", "west", "pm_bathysphere_hold")  # safe camp
    _link(rooms, "pm_brine_floor", "northeast", "pm_luminous_trench_west")
    _link(rooms, "pm_luminous_trench_west", "east", "pm_monolith_ring")
    _link(rooms, "pm_monolith_ring", "north", "pm_thalassa_grotto")  # L510 Titan!
    _link(rooms, "pm_brine_floor", "southeast", "pm_luminous_trench_east")
    _link(rooms, "pm_luminous_trench_east", "northeast", "pm_monolith_ring")  # loop
    _link(rooms, "pm_luminous_trench_east", "south", "pm_abyssal_shrine")  # dead end
    _link(rooms, "pm_monolith_ring", "east", "pm_crucible_airlock")
    _link(rooms, "pm_crucible_airlock", "in", "pm_conduit_vestibule")

    # Region 5: Titan Crucible Galleries
    _link(rooms, "pm_conduit_vestibule", "northeast", "pm_mantle_walk_north")
    _link(rooms, "pm_mantle_walk_north", "north", "pm_genesis_reliquary")  # dead end
    _link(rooms, "pm_mantle_walk_north", "southeast", "pm_resonance_hall")
    _link(rooms, "pm_conduit_vestibule", "southeast", "pm_mantle_walk_south")
    _link(rooms, "pm_mantle_walk_south", "east", "pm_warden_barrack")
    _link(rooms, "pm_warden_barrack", "northeast", "pm_resonance_hall")  # loop
    _link(rooms, "pm_resonance_hall", "east", "pm_slag_bridge")
    _link(rooms, "pm_slag_bridge", "southeast", "pm_core_drop_well")
    _link(rooms, "pm_core_drop_well", "down", "pm_core_landing")

    # Region 6: The Core of Creation
    _link(rooms, "pm_core_landing", "southwest", "pm_core_arc_west")
    _link(rooms, "pm_core_landing", "southeast", "pm_core_arc_east")
    _link(rooms, "pm_core_arc_west", "southeast", "pm_heart_bridge")
    _link(rooms, "pm_core_arc_east", "southwest", "pm_heart_bridge")
    _link(rooms, "pm_heart_bridge", "south", "pm_world_engine_heart")  # L520 Supreme Titan!

    return rooms


ROOMS = _build_rooms()


# ---------------------------------------------------------------------------
# 4. Graph Verifier, Combat Mechanics Hook, Quest Helper, and Idempotent Builder
# ---------------------------------------------------------------------------

def find_2x2_grid_blocks(rooms: dict[str, dict[str, Any]] | None = None) -> list[tuple[str, str, str, str]]:
    rooms = rooms or ROOMS
    squares: list[tuple[str, str, str, str]] = []
    seen: set[frozenset[str]] = set()
    for rid, spec in rooms.items():
        ex = spec["exits"]
        for d1, d2 in ORTHOGONAL_PAIRS:
            a = ex.get(d1)
            b = ex.get(d2)
            if not a or not b or a == b:
                continue
            da = rooms[a]["exits"].get(d2)
            db = rooms[b]["exits"].get(d1)
            if da and da == db and da not in (rid, a, b):
                key = frozenset((rid, a, b, da))
                if key not in seen:
                    seen.add(key)
                    squares.append((rid, a, b, da))
    return squares


def verify_graph() -> dict[str, Any]:
    problems: list[str] = []
    if ENTRY_ROOM_ID not in ROOMS:
        problems.append(f"Missing entry room {ENTRY_ROOM_ID}")

    visited: set[str] = set()
    queue = [ENTRY_ROOM_ID] if ENTRY_ROOM_ID in ROOMS else []
    while queue:
        cur = queue.pop(0)
        if cur in visited:
            continue
        visited.add(cur)
        for d, dst in ROOMS[cur]["exits"].items():
            if dst not in ROOMS:
                problems.append(f"Broken exit {cur} --{d}--> {dst}")
                continue
            opp = OPPOSITE_DIR.get(d)
            if not opp or ROOMS[dst]["exits"].get(opp) != cur:
                problems.append(f"Unpaired exit {cur} --{d}--> {dst}")
            if dst not in visited:
                queue.append(dst)

    unreachable = set(ROOMS.keys()) - visited
    if unreachable:
        problems.append(f"Unreachable rooms: {sorted(unreachable)}")

    grids = find_2x2_grid_blocks(ROOMS)
    if grids:
        problems.append(f"2x2 grid blocks found: {grids}")

    by_region: dict[str, int] = {}
    for rid, spec in ROOMS.items():
        by_region[spec["region"]] = by_region.get(spec["region"], 0) + 1
        for fld in ("title", "desc", "examine"):
            txt = str(spec.get(fld, ""))
            if "\u2014" in txt or "\u2013" in txt:
                problems.append(f"Em/en dash in {rid}.{fld}")
            if "\n" in txt:
                problems.append(f"Hard wrap in {rid}.{fld}")
            low = txt.lower()
            if "0.9 m" in low or "tight crevice" in low:
                problems.append(f"Banned cliche in {rid}.{fld}")
        for mid in spec.get("mobs", []):
            if mid not in MONSTER_SPECS:
                problems.append(f"Unknown mob {mid} in {rid}")

    return {
        "area_id": AREA_ID,
        "total_rooms": len(ROOMS),
        "reachable": len(visited),
        "grid_blocks": len(grids),
        "by_region": by_region,
        "problems": problems,
    }


def on_maw_monster_round(char, target, rng=None) -> list[str]:
    """Run Primordial Maw stolen L500+ raid mechanics for one combat round."""
    r = rng or random
    mechs = list(getattr(target.db, "mechanics", None) or [])
    if not mechs or int(getattr(char.db, "hp", 0) or 0) <= 0:
        return []
    lines: list[str] = []
    name = getattr(target.db, "short_name", None) or target.key
    rounds = int(getattr(target.ndb, "maw_rounds", 0) or 0) + 1
    target.ndb.maw_rounds = rounds
    hp = int(getattr(target.db, "hp", 1) or 1)
    max_hp = max(1, int(getattr(target.db, "max_hp", hp) or hp))

    if "phase_shift" in mechs and hp * 2 <= max_hp and not getattr(target.ndb, "maw_phase2", False):
        target.ndb.maw_phase2 = True
        lines.append(f"|R[World-Engine Overdrive]|n {name} draws raw genesis fire from the core, entering Phase 2!")

    if "elemental_vuln_rotation" in mechs and rounds % 3 == 0:
        cycle = ["holy", "cold", "lightning", "acid"]
        new_vuln = cycle[(rounds // 3) % len(cycle)]
        target.db.vulnerabilities = [new_vuln]
        lines.append(f"|Y[Tectonic Polarity]|n {name}'s mantle plates shift. Witch probe reveals weakness to {new_vuln}!")

    if "telegraphed_aoe" in mechs and rounds % 4 == 0:
        warded = bool(getattr(char.ndb, "abjurer_ward_active", False))
        dmg = r.randint(1500, 2200) if warded else r.randint(4800, 6800)
        char.db.hp = max(0, int(char.db.hp or 0) - dmg)
        note = "Abjurer ward holds against the pressure wave" if warded else "Genesis shockwave flattens the unwarded trench"
        lines.append(f"|R[Genesis Shockwave]|n {note} for {dmg} damage!")

    if "tank_buster_cleave" in mechs and r.random() < 0.25:
        dmg = r.randint(3400, 4900)
        char.db.hp = max(0, int(char.db.hp or 0) - dmg)
        lines.append(f"|r[Titan Crush]|n {name} delivers a devastating tank-buster slam for {dmg} damage!")

    if "healer_summoner_pack" in mechs and rounds % 5 == 0:
        heal = min(max_hp - hp, int(max_hp * 0.04))
        if heal > 0:
            target.db.hp = hp + heal
            lines.append(f"|c[Brood Mending]|n Trench acolytes channel primordial brine, restoring {heal} HP to {name}!")

    if "enrage_timer" in mechs and rounds >= 15:
        lines.append(f"|R[Core Meltdown]|n {name} hits full primordial enrage, doubling all damage!")

    return lines


def grant_quest_completion(char, quest_id: str) -> dict[str, Any]:
    """Award XP, gold, and Task Points for completing a Primordial Maw quest."""
    spec = QUESTS[quest_id]
    done = set(getattr(char.db, "completed_endgame_quests", None) or [])
    if quest_id in done:
        return {"awarded": False, "reason": "already_completed"}
    done.add(quest_id)
    char.db.completed_endgame_quests = sorted(done)
    rewards = spec["rewards"]
    char.db.xp = int(getattr(char.db, "xp", 0) or 0) + int(rewards["xp"])
    char.db.gold = int(getattr(char.db, "gold", 0) or 0) + int(rewards["gold"])
    char.db.task_points = int(getattr(char.db, "task_points", 0) or 0) + int(rewards["task_points"])
    return {
        "awarded": True,
        "quest_id": quest_id,
        "task_points_gained": rewards["task_points"],
        "total_task_points": char.db.task_points,
    }


def _spawn_mob(mob_id: str, room) -> Any:
    spec = MONSTER_SPECS[mob_id]
    mob = create_object(
        "typeclasses.monsters.Monster",
        key=spec["key"],
        location=room,
        aliases=spec.get("aliases", []),
    )
    mob.tags.add(mob_id, category=MOB_TAG_CAT)
    mob.tags.add(AREA_ID, category="area_mob")
    mob.db.desc = spec["desc"]
    mob.db.short_name = spec["short_name"]
    mob.db.level = spec["level"]
    mob.db.max_hp = spec["max_hp"]
    mob.db.hp = spec["max_hp"]
    mob.db.dmg_min = spec["dmg_min"]
    mob.db.dmg_max = spec["dmg_max"]
    mob.db.xp = spec["xp"]
    mob.db.xp_reward = spec["xp_reward"]
    mob.db.gold_min = spec["gold_min"]
    mob.db.gold_max = spec["gold_max"]
    mob.db.aggro = spec.get("aggro", True)
    mob.db.attack_verb = spec.get("attack_verb", "strikes")
    mob.db.vulnerabilities = list(spec.get("vulnerabilities", []))
    mob.db.resistances = list(spec.get("resistances", []))
    mob.db.mechanics = list(spec.get("mechanics", []))
    mob.db.area_id = AREA_ID
    mob.db.species_id = mob_id
    mob.db.fixed_custom_stats = True
    return mob


def ensure_primordial_maw_area(spawn_mobs: bool = True) -> dict[str, Any]:
    """Idempotently build or update all 46 rooms, exits, and monsters for The Primordial Maw."""
    created_rooms = 0
    created_exits = 0
    created_mobs = 0
    room_objs: dict[str, Any] = {}

    with transaction.atomic():
        for rid, spec in ROOMS.items():
            existing = search_object_by_tag(rid, category=ROOM_TAG_CAT)
            if existing:
                room = existing[0]
            else:
                room = create_object("typeclasses.rooms.Room", key=spec["title"])
                room.tags.add(rid, category=ROOM_TAG_CAT)
                room.tags.add(AREA_ID, category="area_room")
                created_rooms += 1
            room.key = spec["title"]
            room.db.desc = spec["desc"]
            room.db.examine = spec["examine"]
            room.db.area_id = AREA_ID
            room.db.area_name = AREA_NAME
            room.db.region = spec["region"]
            room.db.region_name = REGIONS[spec["region"]]
            room.db.room_id = rid
            room.db.safe_camp = spec["safe_camp"]
            room.db.landmark = spec["landmark"]
            room.db.hazard = spec["hazard"]
            room.db.elevation = spec["elevation"]
            room.db.level_range = (LEVEL_MIN, LEVEL_MAX)
            room_objs[rid] = room

        for rid, spec in ROOMS.items():
            src_room = room_objs[rid]
            existing_exits = {
                ex.key.lower(): ex
                for ex in ObjectDB.objects.filter(db_location=src_room, db_destination__isnull=False)
            }
            for direction, dst_id in spec["exits"].items():
                dst_room = room_objs[dst_id]
                ex = existing_exits.get(direction.lower())
                if ex is None:
                    ex = create_object(
                        "typeclasses.exits.Exit",
                        key=direction,
                        location=src_room,
                        destination=dst_room,
                    )
                    ex.tags.add(f"{rid}_{direction}", category=EXIT_TAG_CAT)
                    created_exits += 1
                elif ex.destination != dst_room:
                    ex.destination = dst_room

        if spawn_mobs:
            for rid, spec in ROOMS.items():
                room = room_objs[rid]
                present = [
                    obj.db.species_id
                    for obj in ObjectDB.objects.filter(db_location=room)
                    if getattr(obj.db, "species_id", None)
                ]
                for mob_id in spec.get("mobs", []):
                    if present.count(mob_id) < spec["mobs"].count(mob_id):
                        _spawn_mob(mob_id, room)
                        present.append(mob_id)
                        created_mobs += 1

    return {
        "area_id": AREA_ID,
        "rooms_total": len(room_objs),
        "created_rooms": created_rooms,
        "created_exits": created_exits,
        "created_mobs": created_mobs,
        "entry_room": room_objs[ENTRY_ROOM_ID],
    }
