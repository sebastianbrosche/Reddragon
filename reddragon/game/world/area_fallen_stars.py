"""
Throne of Fallen Stars (True Endgame Zone 3, Levels 260 to 380).

An astral graveyard of dead constellations, suspended meteor bridges,
crystalline sanctums, and the shattered dais of a fallen star. 45 organic,
non-grid rooms across 6 sub-regions, 11 monster species (7.0M to 14.0M XP),
2 Task-Point overcap quests, and 3 achievements.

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

AREA_ID = "fallen_stars"
AREA_NAME = "Throne of Fallen Stars"
LEVEL_MIN = 260
LEVEL_MAX = 380
ENTRY_ROOM_ID = "fs_comet_quay"

ROOM_TAG_CAT = "fallen_stars_room"
EXIT_TAG_CAT = "fallen_stars_exit"
MOB_TAG_CAT = "fallen_stars_mob"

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
    "comet_quay": "Astral Landing and Comet Quay",
    "meteorite_span": "Meteorite Span",
    "constellation_graveyard": "Graveyard of Constellations",
    "crystalline_sanctums": "Crystalline Sanctums",
    "eclipse_observatory": "Eclipse Observatory",
    "fallen_throne": "The Fallen Throne",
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
# 1. Monster Roster (11 Species, Levels 260 to 380, 7.0M to 14.0M XP)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    "meteor_hound": {
        "key": "a meteor hound",
        "short_name": "meteor hound",
        "aliases": ["hound", "meteor hound", "beast"],
        "level": 264,
        "max_hp": 220000,
        "dmg_min": 1350,
        "dmg_max": 1960,
        "xp": 7000000,
        "xp_reward": 7000000,
        "gold_min": 28000,
        "gold_max": 42000,
        "aggro": True,
        "attack_verb": "mauls",
        "vulnerabilities": ["cold", "acid"],
        "resistances": ["fire", "physical"],
        "mechanics": ["corpse_detonation", "tank_buster_cleave"],
        "desc": (
            "A wolf-shaped mass of pitted meteoric iron trailed by sparks of "
            "white-hot dust. Its core goes critical the instant it drops."
        ),
    },
    "prism_warden": {
        "key": "a prism warden",
        "short_name": "prism warden",
        "aliases": ["warden", "prism warden", "construct"],
        "level": 276,
        "max_hp": 245000,
        "dmg_min": 1460,
        "dmg_max": 2120,
        "xp": 7650000,
        "xp_reward": 7650000,
        "gold_min": 31000,
        "gold_max": 46000,
        "aggro": True,
        "attack_verb": "refracts across",
        "vulnerabilities": ["physical", "psionic"],
        "resistances": ["holy", "lightning", "fire"],
        "mechanics": ["reflect_aura", "elemental_vuln_rotation"],
        "desc": (
            "A towering sentinel cut from flawless star-quartz. Beams of light "
            "spin inside its chest, shifting its elemental ward every few rounds."
        ),
    },
    "nebula_chanter": {
        "key": "a nebula chanter",
        "short_name": "nebula chanter",
        "aliases": ["chanter", "nebula chanter", "mystic"],
        "level": 288,
        "max_hp": 265000,
        "dmg_min": 1580,
        "dmg_max": 2290,
        "xp": 8300000,
        "xp_reward": 8300000,
        "gold_min": 34000,
        "gold_max": 50000,
        "aggro": True,
        "attack_verb": "blasts",
        "vulnerabilities": ["physical", "poison"],
        "resistances": ["psionic", "cold", "holy"],
        "mechanics": ["healer_summoner_pack", "telegraphed_aoe"],
        "desc": (
            "A robed astral cantor whose sleeves spill iridescent stardust. "
            "It knits shattered star-constructs back together while calling down meteor rain."
        ),
    },
    "constellation_husk": {
        "key": "a constellation husk",
        "short_name": "constellation husk",
        "aliases": ["husk", "constellation husk", "skeleton"],
        "level": 300,
        "max_hp": 295000,
        "dmg_min": 1700,
        "dmg_max": 2480,
        "xp": 9000000,
        "xp_reward": 9000000,
        "gold_min": 38000,
        "gold_max": 55000,
        "aggro": True,
        "attack_verb": "impales",
        "vulnerabilities": ["holy", "fire"],
        "resistances": ["cold", "poison", "psionic"],
        "mechanics": ["phase_shift", "corpse_detonation"],
        "desc": (
            "The calcified frame of a dead celestial hunter pinned together by "
            "pale silver star-lines. At half health its joints ignite into a nova."
        ),
    },
    "eclipse_templar": {
        "key": "an eclipse templar",
        "short_name": "eclipse templar",
        "aliases": ["templar", "eclipse templar", "knight"],
        "level": 312,
        "max_hp": 330000,
        "dmg_min": 1840,
        "dmg_max": 2680,
        "xp": 9700000,
        "xp_reward": 9700000,
        "gold_min": 42000,
        "gold_max": 61000,
        "aggro": True,
        "attack_verb": "cleaves",
        "vulnerabilities": ["lightning", "acid"],
        "resistances": ["holy", "physical", "fire"],
        "mechanics": ["tank_buster_cleave", "reflect_aura", "enrage_timer"],
        "desc": (
            "A broad-shouldered knight in black-gold corona armour carrying a "
            "crescent greatsword. Its blows bite deeper every round the duel lasts."
        ),
    },
    "pulsar_harbinger": {
        "key": "a pulsar harbinger",
        "short_name": "pulsar harbinger",
        "aliases": ["harbinger", "pulsar", "pulsar harbinger"],
        "level": 324,
        "max_hp": 360000,
        "dmg_min": 1980,
        "dmg_max": 2890,
        "xp": 10400000,
        "xp_reward": 10400000,
        "gold_min": 46000,
        "gold_max": 67000,
        "aggro": True,
        "attack_verb": "pulses through",
        "vulnerabilities": ["cold", "physical"],
        "resistances": ["lightning", "holy", "psionic"],
        "mechanics": ["telegraphed_aoe", "elemental_vuln_rotation"],
        "desc": (
            "A spinning geometric sphere of white fire ringed by ticking brass "
            "astrolabe arcs. Every fourth chime unleashes a room-wide radiation wave."
        ),
    },
    "starforged_seraph": {
        "key": "a starforged seraph",
        "short_name": "starforged seraph",
        "aliases": ["seraph", "starforged seraph", "angel"],
        "level": 336,
        "max_hp": 395000,
        "dmg_min": 2120,
        "dmg_max": 3100,
        "xp": 11100000,
        "xp_reward": 11100000,
        "gold_min": 50000,
        "gold_max": 73000,
        "aggro": True,
        "attack_verb": "lances",
        "vulnerabilities": ["poison", "acid"],
        "resistances": ["holy", "fire", "lightning"],
        "mechanics": ["healer_summoner_pack", "phase_shift", "telegraphed_aoe"],
        "desc": (
            "A radiant automaton with hammered gold wings and a prism halo. "
            "It calls shimmering mote-choirs to mend its allies mid-skirmish."
        ),
    },
    "comet_leviathan": {
        "key": "a comet leviathan",
        "short_name": "comet leviathan",
        "aliases": ["leviathan", "comet leviathan", "wyrm"],
        "level": 348,
        "max_hp": 445000,
        "dmg_min": 2280,
        "dmg_max": 3340,
        "xp": 11850000,
        "xp_reward": 11850000,
        "gold_min": 55000,
        "gold_max": 80000,
        "aggro": True,
        "attack_verb": "crushes",
        "vulnerabilities": ["fire", "lightning"],
        "resistances": ["cold", "physical", "poison"],
        "mechanics": ["tank_buster_cleave", "corpse_detonation", "enrage_timer"],
        "desc": (
            "An ice-armoured astral serpent gliding between meteor spans with a "
            "tail of freezing blue dust. Shattered scales explode into razor frost."
        ),
    },
    "zenith_arbiter": {
        "key": "a zenith arbiter",
        "short_name": "zenith arbiter",
        "aliases": ["arbiter", "zenith arbiter", "judge"],
        "level": 360,
        "max_hp": 490000,
        "dmg_min": 2440,
        "dmg_max": 3580,
        "xp": 12600000,
        "xp_reward": 12600000,
        "gold_min": 60000,
        "gold_max": 88000,
        "aggro": True,
        "attack_verb": "judges",
        "vulnerabilities": ["psionic", "acid"],
        "resistances": ["holy", "fire", "cold"],
        "mechanics": ["elemental_vuln_rotation", "reflect_aura", "telegraphed_aoe"],
        "desc": (
            "A blindfolded celestial jurist wielding twin scales of solid starlight. "
            "Spells aimed poorly rebound off its prism cloak."
        ),
    },
    "solaris_the_eclipsed": {
        "key": "Solaris the Eclipsed",
        "short_name": "Solaris",
        "aliases": ["solaris", "eclipsed", "solaris the eclipsed"],
        "level": 370,
        "max_hp": 610000,
        "dmg_min": 2650,
        "dmg_max": 3880,
        "xp": 13300000,
        "xp_reward": 13300000,
        "gold_min": 76000,
        "gold_max": 112000,
        "aggro": True,
        "is_miniboss": True,
        "attack_verb": "eclipses",
        "vulnerabilities": ["cold", "psionic"],
        "resistances": ["fire", "holy", "lightning"],
        "mechanics": ["phase_shift", "telegraphed_aoe", "healer_summoner_pack", "enrage_timer"],
        "desc": (
            "The blackened sun-warden of the Eclipse Observatory, ringed by a "
            "blazing corona of stolen starlight. Her choir chants through every phase."
        ),
    },
    "aurelion_fallen_star": {
        "key": "Aurelion, the Fallen Star",
        "short_name": "Aurelion",
        "aliases": ["aurelion", "fallen star", "star king"],
        "level": 380,
        "max_hp": 820000,
        "dmg_min": 2900,
        "dmg_max": 4250,
        "xp": 14000000,
        "xp_reward": 14000000,
        "gold_min": 110000,
        "gold_max": 165000,
        "aggro": True,
        "is_boss": True,
        "attack_verb": "supernovas",
        "vulnerabilities": ["cold", "acid"],
        "resistances": ["fire", "holy", "lightning", "psionic"],
        "mechanics": [
            "phase_shift",
            "telegraphed_aoe",
            "elemental_vuln_rotation",
            "tank_buster_cleave",
            "reflect_aura",
            "corpse_detonation",
            "enrage_timer",
        ],
        "desc": (
            "A dying star folded into the shape of a towering armoured monarch "
            "upon a cracked crystal throne. Every shift of his crown forces the "
            "party to swap elements, refresh wards, and clear exploding star-shards."
        ),
    },
}


# ---------------------------------------------------------------------------
# 2. Task-Point Overcap Quests (2) and Achievements (3)
# ---------------------------------------------------------------------------

QUESTS: dict[str, dict[str, Any]] = {
    "fs_q_relight_the_astrolabe": {
        "id": "fs_q_relight_the_astrolabe",
        "name": "Relight the Dead Astrolabe",
        "area_id": AREA_ID,
        "giver_room": "fs_starlight_bivouac",
        "giver_name": "Astrolabe-Keeper Orin",
        "min_level": 260,
        "summary": (
            "Defeat 5 Constellation Husks and 4 Pulsar Harbingers to recover "
            "starlight lenses for the Comet Quay beacon."
        ),
        "objectives": [
            {"mob": "constellation_husk", "count": 5},
            {"mob": "pulsar_harbinger", "count": 4},
        ],
        "rewards": {
            "xp": 28000000,
            "gold": 190000,
            "task_points": 36,
            "overcap_note": "Task Points unlock skill mastery caps past 100%.",
        },
    },
    "fs_q_dethrone_the_fallen_star": {
        "id": "fs_q_dethrone_the_fallen_star",
        "name": "Dethrone the Fallen Star",
        "area_id": AREA_ID,
        "giver_room": "fs_prism_cloister",
        "giver_name": "Seeress Cassia",
        "min_level": 330,
        "summary": (
            "Extinguish Solaris the Eclipsed in the Eclipse Observatory and "
            "shatter Aurelion upon the Fallen Throne."
        ),
        "objectives": [
            {"mob": "solaris_the_eclipsed", "count": 1},
            {"mob": "aurelion_fallen_star", "count": 1},
        ],
        "rewards": {
            "xp": 45000000,
            "gold": 380000,
            "task_points": 50,
            "overcap_note": "Task Points unlock skill mastery caps past 100%.",
        },
    },
}

ACHIEVEMENTS: dict[str, dict[str, Any]] = {
    "constellation_cartographer": {
        "name": "Constellation Cartographer",
        "lifespan": "legendary",
        "area_id": AREA_ID,
        "task_points": 10,
        "lines": [
            "You walked every meteor bridge and crystal vault in the Throne of Fallen Stars.",
            "The dead constellations now remember your footsteps.",
        ],
    },
    "eclipse_survivor": {
        "name": "Eclipse Survivor",
        "lifespan": "incarnation",
        "area_id": AREA_ID,
        "task_points": 12,
        "lines": [
            "You stood unburned through Solaris the Eclipsed's corona and broke her choir.",
            "The Observatory's brass rings turn clean once more.",
        ],
    },
    "star_slayer": {
        "name": "Star Slayer",
        "lifespan": "legendary",
        "area_id": AREA_ID,
        "task_points": 20,
        "lines": [
            "You toppled Aurelion, the Fallen Star, upon his shattered crystal dais.",
            "Even the heavens now give your party room to pass.",
        ],
    },
}


# ---------------------------------------------------------------------------
# 3. Non-Grid Room Graph (45 Rooms, 6 Sub-Regions, Zero 2x2 Cardinal Squares)
# ---------------------------------------------------------------------------

def _build_rooms() -> dict[str, dict[str, Any]]:
    rooms: dict[str, dict[str, Any]] = {}

    def add(*args, **kwargs):
        rm = _r(*args, **kwargs)
        rooms[rm["id"]] = rm

    # Region 1: Astral Landing and Comet Quay (7 rooms, elevation 0 to +1)
    add(
        "fs_comet_quay", "The Comet Quay", "comet_quay",
        "A curved pier of silver-veined meteorite juts into a breathless ocean of midnight mist. Pale constellations drift below the stone rim like sunken lanterns.",
        landmark="Comet Quay", elevation=0,
    )
    add(
        "fs_starlight_bivouac", "Starlight Bivouac", "comet_quay",
        "A ring of brass wind-screens shields a calm camp warmed by bottled star-embers. Astrolabe-Keeper Orin polishes cracked quartz lenses beside his map table.",
        safe_camp=True, landmark="Starlight Bivouac", elevation=0,
    )
    add(
        "fs_astrolabe_pier", "Shattered Astrolabe Pier", "comet_quay",
        "Broken brass rings twice as tall as a knight arch over this narrow jetty. Star-iron dust crunches like frost under your boots.",
        mobs=["meteor_hound"], elevation=0,
    )
    add(
        "fs_dust_causeway", "Comet-Dust Causeway", "comet_quay",
        "A shimmering trail of packed ice and nickel-iron links the landing quay to the first suspended meteor arch.",
        mobs=["meteor_hound", "prism_warden"], elevation=1,
    )
    add(
        "fs_wayfarer_cairn", "The Astral Cairn", "comet_quay",
        "Stacked shards of glowing quartz form a beacon beside a sheer drop into starless fog. Names of earlier expeditions are etched into the base.",
        mobs=["prism_warden"], landmark="Astral Cairn", elevation=1,
    )
    add(
        "fs_frost_mooring", "Frozen Comet Mooring", "comet_quay",
        "Heavy platinum chains anchor a drifting chunk of blue comet-ice to the pier. Cold vapour rolls steadily across the flagstones.",
        mobs=["meteor_hound"], elevation=1,
    )
    add(
        "fs_navigator_crypt", "Crypt of the First Navigator", "comet_quay",
        "A dead-end marble niche holds a glass-lidded bier filled with drifting stardust. A tarnished sextant rests atop the stone pillow.",
        mobs=["nebula_chanter"], landmark="Navigator's Crypt", elevation=1,
    )

    # Region 2: Meteorite Span (9 rooms, elevation +1 to +2)
    add(
        "fs_meteor_arch_west", "Western Meteorite Span", "meteorite_span",
        "A natural bridge of fused iron-nickel meteorites arches cleanly over a river of drifting indigo nebula. Sparks leap whenever iron meets stone.",
        mobs=["meteor_hound", "prism_warden"], landmark="Meteorite Span", elevation=1,
    )
    add(
        "fs_impact_ledge", "The Impact Ledge", "meteorite_span",
        "A saucer-shaped crater shelf holds pools of melted glass frozen into concentric ripples. Star-hounds prowl the raised rim.",
        mobs=["meteor_hound"], elevation=2,
    )
    add(
        "fs_nova_crater", "Nova Shard Crater", "meteorite_span",
        "A dead-end basin radiates steady amber warmth from a buried star-fragment half the size of a cart. Crystalline veins branch outward through the rock.",
        mobs=["pulsar_harbinger"], landmark="Nova Shard Crater", elevation=2,
    )
    add(
        "fs_orbital_walk_north", "Northern Orbital Walk", "meteorite_span",
        "Linked asteroid slabs curve smoothly around a swirling eye of pale starlight. Gravity tugs gently inward toward the bright core.",
        mobs=["nebula_chanter", "prism_warden"], elevation=2,
    )
    add(
        "fs_iron_rib_bridge", "Bridge of Iron Ribs", "meteorite_span",
        "Curved meteoric ribs bolted with gold clasps span a deep rift. Blue comet-sparks drift upward from below.",
        mobs=["constellation_husk"], elevation=2,
    )
    add(
        "fs_orbital_walk_south", "Southern Orbital Walk", "meteorite_span",
        "The southern arc of the meteor ring is crusted with pale star-salt that crunches loud enough to wake sleeping sentinels.",
        mobs=["prism_warden", "eclipse_templar"], elevation=2,
    )
    add(
        "fs_drift_junction", "Stardrift Junction", "meteorite_span",
        "Three suspended stone spans meet at a circular compass inlaid with silver wire. Broken spears mark an old stand here.",
        mobs=["constellation_husk", "nebula_chanter"], elevation=2,
    )
    add(
        "fs_crater_overlook", "Rim of the Dead Sky", "meteorite_span",
        "From this jagged shelf, the vast calcified bones of the Constellation Graveyard stretch out across the mist in silver silhouette.",
        mobs=["eclipse_templar"], elevation=2,
    )
    add(
        "fs_tether_spire", "The Platinum Tether", "meteorite_span",
        "A leaning obelisk of pale metal anchors a bundle of glowing guide-cables running toward the graveyard ridges.",
        mobs=["pulsar_harbinger"], elevation=2,
    )

    # Region 3: Graveyard of Constellations (9 rooms, elevation +2 to +3)
    add(
        "fs_ossuary_gate", "Gate of Dead Stars", "constellation_graveyard",
        "Two colossal curved ribs of pale star-bone form a pointed arch over the road. Thin silver threads still connect the tips like dim constellation lines.",
        mobs=["constellation_husk"], landmark="Gate of Dead Stars", elevation=2,
    )
    add(
        "fs_hunter_spine", "Spine of the Fallen Hunter", "constellation_graveyard",
        "You walk along the broad calcified vertebrae of an ancient celestial giant. Dim star-motes pulse inside the hollow marrow.",
        mobs=["constellation_husk", "eclipse_templar"], elevation=3,
    )
    add(
        "fs_nebula_ridge_west", "Western Nebula Ridge", "constellation_graveyard",
        "Rose-tinted cosmic dust curls around jagged quartz boulders along this winding ridge. Chanting echoes from the crystal vaults beyond.",
        mobs=["nebula_chanter", "pulsar_harbinger"], hazard="astral_radiation", elevation=3,
    )
    add(
        "fs_orion_ossuary", "The Hunter's Ossuary", "constellation_graveyard",
        "A dead-end hollow beneath a colossal star-skull holds three ancient belt-stones humming with dormant fire.",
        mobs=["eclipse_templar", "constellation_husk"], landmark="Hunter's Ossuary", elevation=3,
    )
    add(
        "fs_serpent_coils", "Coils of the Astral Serpent", "constellation_graveyard",
        "A winding canyon formed by the fossilized coils of a star-wyrm loops around a quiet pool of liquid light.",
        mobs=["comet_leviathan"], elevation=3,
    )
    add(
        "fs_dim_lantern_field", "Field of Dim Lanterns", "constellation_graveyard",
        "Hundreds of cooling dwarf-star spheres rest half-buried in grey dust, casting long pale shadows across the path.",
        mobs=["pulsar_harbinger", "starforged_seraph"], elevation=3,
    )
    add(
        "fs_crown_shard_hollow", "Crown-Shard Hollow", "constellation_graveyard",
        "A crescent amphitheatre of shattered silver monoliths surrounds a cracked star-chart inlaid into the floor.",
        mobs=["eclipse_templar", "starforged_seraph"], elevation=3,
    )
    add(
        "fs_nebula_ridge_east", "Eastern Nebula Ridge", "constellation_graveyard",
        "Blue-white mist drifts between tall crystal spires marking the approach to the Crystalline Sanctums.",
        mobs=["comet_leviathan"], hazard="astral_radiation", elevation=3,
    )
    add(
        "fs_sanctum_steps", "The Quartz Steps", "constellation_graveyard",
        "Wide translucent steps climb from the star-bone ridges toward a gleaming wall of faceted crystal.",
        mobs=["prism_warden", "zenith_arbiter"], elevation=3,
    )

    # Region 4: Crystalline Sanctums (8 rooms, elevation +3 to +4)
    add(
        "fs_prism_vestibule", "Vestibule of Seven Prisms", "crystalline_sanctums",
        "Seven towering quartz pillars split a single shaft of white starlight into shimmering bands of colour across the marble floor.",
        mobs=["zenith_arbiter"], landmark="Seven Prisms", elevation=3,
    )
    add(
        "fs_prism_cloister", "The Prism Cloister", "crystalline_sanctums",
        "A serene, warded garden of crystal chimes shields travellers from astral radiation. Seeress Cassia studies floating star-charts beside a silver font.",
        safe_camp=True, landmark="Prism Cloister", elevation=3,
    )
    add(
        "fs_refracting_hall", "The Refracting Gallery", "crystalline_sanctums",
        "Every wall is cut into angled facets that multiply candlelight into a dazzling lattice. Footsteps echo from impossible directions.",
        mobs=["starforged_seraph", "prism_warden"], elevation=4,
    )
    add(
        "fs_choir_of_glass", "Choir of Resonant Glass", "crystalline_sanctums",
        "Hollow crystal pipes rise from the floor to the ceiling, humming a clear chord whenever wind passes through the sanctum.",
        mobs=["nebula_chanter", "starforged_seraph"], elevation=4,
    )
    add(
        "fs_crystal_archive", "The Faceted Archive", "crystalline_sanctums",
        "A dead-end treasury filled with engraved quartz tablets recording the births and deaths of a thousand stars.",
        mobs=["zenith_arbiter"], landmark="Faceted Archive", elevation=4,
    )
    add(
        "fs_mirror_bridge", "Bridge of Cold Light", "crystalline_sanctums",
        "A solid ribbon of frozen starlight spans a chasm of swirling golden dust between the sanctum wings.",
        mobs=["comet_leviathan", "zenith_arbiter"], elevation=4,
    )
    add(
        "fs_arbiter_court", "Court of the Zenith Arbiters", "crystalline_sanctums",
        "Tall alabaster benches encircle a raised balance-scale carved from a single block of diamond-hard quartz.",
        mobs=["zenith_arbiter", "eclipse_templar"], elevation=4,
    )
    add(
        "fs_starlight_lift", "The Starlight Shaft", "crystalline_sanctums",
        "A vertical cylinder of buoyant golden light lifts climbers effortlessly toward the brass domes of the Eclipse Observatory.",
        mobs=["starforged_seraph"], elevation=4,
    )

    # Region 5: Eclipse Observatory (7 rooms, elevation +5 to +6)
    add(
        "fs_observatory_ring", "Lower Observatory Ring", "eclipse_observatory",
        "Giant brass gears turn slowly beneath a gridded bronze walkway, aligning massive mirrors toward a blackened sun overhead.",
        mobs=["pulsar_harbinger", "zenith_arbiter"], landmark="Eclipse Observatory", elevation=5,
    )
    add(
        "fs_corona_walk_west", "Western Corona Gallery", "eclipse_observatory",
        "Curved slits in the bronze dome admit blades of fierce white light. Heat shimmers off the polished brass rails.",
        mobs=["starforged_seraph", "eclipse_templar"], hazard="corona_flare", elevation=5,
    )
    add(
        "fs_zenith_lens", "Chamber of the Zenith Lens", "eclipse_observatory",
        "A hidden dead-end cupola houses a ten-metre crystal lens focused on the far reaches of the cosmos. Star-motes swirl like snow inside the beam.",
        mobs=["zenith_arbiter", "pulsar_harbinger"], landmark="Zenith Lens", elevation=6,
    )
    add(
        "fs_corona_walk_east", "Eastern Corona Gallery", "eclipse_observatory",
        "Tall bronze sextants and counterweights line the eastern arc, clicking softly in time with the rotating dome.",
        mobs=["comet_leviathan", "starforged_seraph"], hazard="corona_flare", elevation=5,
    )
    add(
        "fs_solaris_dome", "Dome of the Blackened Sun", "eclipse_observatory",
        "Beneath an open oculus framing a ring of white fire, Solaris the Eclipsed stands ringed by floating brass sigils and chanting seraphim.",
        mobs=["solaris_the_eclipsed"], landmark="Solaris's Dome", elevation=6,
    )
    add(
        "fs_eclipse_bridge", "The Umbra Span", "eclipse_observatory",
        "A dark obsidian walkway lies in permanent shadow between the observatory ring and the lip of the Starfall Well.",
        mobs=["zenith_arbiter"], elevation=6,
    )
    add(
        "fs_starfall_well", "Rim of the Starfall Well", "eclipse_observatory",
        "A circular shaft of pure crystalline light plunges straight down through the astral bedrock toward the Fallen Throne.",
        mobs=["starforged_seraph", "comet_leviathan"], elevation=6,
    )

    # Region 6: The Fallen Throne (5 rooms, elevation -2)
    add(
        "fs_well_landing", "Base of the Starfall Well", "fallen_throne",
        "Columns of falling starlight splash silently against a floor of cracked white marble. Ahead rises a shattered avenue of fallen crowns.",
        mobs=["zenith_arbiter"], elevation=-2,
    )
    add(
        "fs_crown_avenue_west", "Western Avenue of Crowns", "fallen_throne",
        "Toppled statues of ancient star-lords flank the curved western approach, their broken haloes still humming with heat.",
        mobs=["eclipse_templar", "comet_leviathan"], elevation=-2,
    )
    add(
        "fs_crown_avenue_east", "Eastern Avenue of Crowns", "fallen_throne",
        "Cracks in the eastern colonnade glow molten gold as the fallen star's heartbeat pulses through the stone.",
        mobs=["starforged_seraph", "pulsar_harbinger"], elevation=-2,
    )
    add(
        "fs_throne_threshold", "Steps of the Shattered Dais", "fallen_throne",
        "Seven broad steps of fused diamond lead up to a circular arena open to the swirling void. Heat and cold alternate in sharp waves.",
        mobs=["zenith_arbiter", "starforged_seraph"], landmark="Throne Steps", elevation=-2,
    )
    add(
        "fs_shattered_dais", "Aurelion's Shattered Dais", "fallen_throne",
        "An immense circular platform of cracked white crystal floats amidst orbiting meteor rings. Aurelion rises from his fallen throne, his armour blazing like a collapsing star.",
        mobs=["aurelion_fallen_star"], landmark="Aurelion's Dais", hazard="supernova_heat", elevation=-2,
    )

    # Connect all 45 rooms organically (strictly zero 2x2 cardinal squares)
    # Region 1: Comet Quay
    _link(rooms, "fs_comet_quay", "south", "fs_starlight_bivouac")  # safe camp
    _link(rooms, "fs_comet_quay", "northeast", "fs_astrolabe_pier")
    _link(rooms, "fs_astrolabe_pier", "east", "fs_dust_causeway")
    _link(rooms, "fs_dust_causeway", "northeast", "fs_wayfarer_cairn")
    _link(rooms, "fs_dust_causeway", "southeast", "fs_frost_mooring")
    _link(rooms, "fs_frost_mooring", "south", "fs_navigator_crypt")  # dead end
    _link(rooms, "fs_wayfarer_cairn", "east", "fs_meteor_arch_west")

    # Region 2: Meteorite Span
    _link(rooms, "fs_meteor_arch_west", "northeast", "fs_impact_ledge")
    _link(rooms, "fs_impact_ledge", "north", "fs_nova_crater")  # dead end
    _link(rooms, "fs_impact_ledge", "southeast", "fs_orbital_walk_north")
    _link(rooms, "fs_orbital_walk_north", "east", "fs_iron_rib_bridge")
    _link(rooms, "fs_iron_rib_bridge", "southeast", "fs_drift_junction")
    _link(rooms, "fs_meteor_arch_west", "southeast", "fs_orbital_walk_south")
    _link(rooms, "fs_orbital_walk_south", "east", "fs_drift_junction")  # organic loop
    _link(rooms, "fs_drift_junction", "northeast", "fs_crater_overlook")
    _link(rooms, "fs_crater_overlook", "southeast", "fs_tether_spire")
    _link(rooms, "fs_tether_spire", "east", "fs_ossuary_gate")

    # Region 3: Graveyard of Constellations
    _link(rooms, "fs_ossuary_gate", "northeast", "fs_hunter_spine")
    _link(rooms, "fs_hunter_spine", "north", "fs_orion_ossuary")  # dead end
    _link(rooms, "fs_hunter_spine", "southeast", "fs_nebula_ridge_west")
    _link(rooms, "fs_nebula_ridge_west", "east", "fs_dim_lantern_field")
    _link(rooms, "fs_ossuary_gate", "southeast", "fs_serpent_coils")
    _link(rooms, "fs_serpent_coils", "east", "fs_crown_shard_hollow")
    _link(rooms, "fs_crown_shard_hollow", "northeast", "fs_dim_lantern_field")  # organic loop
    _link(rooms, "fs_dim_lantern_field", "southeast", "fs_nebula_ridge_east")
    _link(rooms, "fs_nebula_ridge_east", "east", "fs_sanctum_steps")
    _link(rooms, "fs_sanctum_steps", "up", "fs_prism_vestibule")

    # Region 4: Crystalline Sanctums
    _link(rooms, "fs_prism_vestibule", "south", "fs_prism_cloister")  # safe camp
    _link(rooms, "fs_prism_vestibule", "northeast", "fs_refracting_hall")
    _link(rooms, "fs_refracting_hall", "north", "fs_crystal_archive")  # dead end
    _link(rooms, "fs_refracting_hall", "southeast", "fs_mirror_bridge")
    _link(rooms, "fs_prism_vestibule", "east", "fs_choir_of_glass")
    _link(rooms, "fs_choir_of_glass", "southeast", "fs_arbiter_court")
    _link(rooms, "fs_mirror_bridge", "south", "fs_arbiter_court")  # loop (non-2x2: ne->se->s vs e->se)
    _link(rooms, "fs_arbiter_court", "east", "fs_starlight_lift")
    _link(rooms, "fs_starlight_lift", "up", "fs_observatory_ring")

    # Region 5: Eclipse Observatory
    _link(rooms, "fs_observatory_ring", "northwest", "fs_corona_walk_west")
    _link(rooms, "fs_corona_walk_west", "up", "fs_zenith_lens")  # dead end cupola
    _link(rooms, "fs_corona_walk_west", "northeast", "fs_solaris_dome")
    _link(rooms, "fs_observatory_ring", "northeast", "fs_corona_walk_east")
    _link(rooms, "fs_corona_walk_east", "northwest", "fs_solaris_dome")  # diamond loop
    _link(rooms, "fs_corona_walk_east", "east", "fs_eclipse_bridge")
    _link(rooms, "fs_eclipse_bridge", "southeast", "fs_starfall_well")
    _link(rooms, "fs_solaris_dome", "east", "fs_starfall_well")
    _link(rooms, "fs_starfall_well", "down", "fs_well_landing")

    # Region 6: The Fallen Throne
    _link(rooms, "fs_well_landing", "southwest", "fs_crown_avenue_west")
    _link(rooms, "fs_well_landing", "southeast", "fs_crown_avenue_east")
    _link(rooms, "fs_crown_avenue_west", "southeast", "fs_throne_threshold")
    _link(rooms, "fs_crown_avenue_east", "southwest", "fs_throne_threshold")
    _link(rooms, "fs_throne_threshold", "south", "fs_shattered_dais")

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


def on_stars_monster_round(char, target, rng=None) -> list[str]:
    """Run Throne of Fallen Stars stolen endgame mechanics for one combat round."""
    r = rng or random
    mechs = list(getattr(target.db, "mechanics", None) or [])
    if not mechs or int(getattr(char.db, "hp", 0) or 0) <= 0:
        return []
    lines: list[str] = []
    name = getattr(target.db, "short_name", None) or target.key
    rounds = int(getattr(target.ndb, "stars_rounds", 0) or 0) + 1
    target.ndb.stars_rounds = rounds
    hp = int(getattr(target.db, "hp", 1) or 1)
    max_hp = max(1, int(getattr(target.db, "max_hp", hp) or hp))

    if "phase_shift" in mechs and hp * 2 <= max_hp and not getattr(target.ndb, "stars_phase2", False):
        target.ndb.stars_phase2 = True
        lines.append(f"|Y[Corona Ignition]|n {name} sheds its outer shell in blinding starlight, entering Phase 2!")

    if "elemental_vuln_rotation" in mechs and rounds % 3 == 0:
        cycle = ["cold", "acid", "psionic", "physical"]
        new_vuln = cycle[(rounds // 3) % len(cycle)]
        target.db.vulnerabilities = [new_vuln]
        lines.append(f"|Y[Spectral Shift]|n {name}'s crystal lattice rotates. Witch probe reveals weakness to {new_vuln}!")

    if "telegraphed_aoe" in mechs and rounds % 4 == 0:
        warded = bool(getattr(char.ndb, "abjurer_ward_active", False))
        dmg = r.randint(720, 1040) if warded else r.randint(2200, 3100)
        char.db.hp = max(0, int(char.db.hp or 0) - dmg)
        note = "Abjurer ward shields the party from the flare" if warded else "Supernova flare scorches the unwarded chamber"
        lines.append(f"|Y[Starfall Nova]|n {note} for {dmg} holy damage!")

    if "tank_buster_cleave" in mechs and r.random() < 0.25:
        dmg = r.randint(1500, 2200)
        char.db.hp = max(0, int(char.db.hp or 0) - dmg)
        lines.append(f"|r[Eclipse Cleave]|n {name} crashes down with a tank-buster arc for {dmg} damage!")

    if "enrage_timer" in mechs and rounds >= 15:
        lines.append(f"|R[Stellar Collapse]|n {name} reaches critical supernova enrage, doubling all damage!")

    return lines


def grant_quest_completion(char, quest_id: str) -> dict[str, Any]:
    """Award XP, gold, and Task Points for completing a Throne of Fallen Stars quest."""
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


def ensure_fallen_stars_area(spawn_mobs: bool = True) -> dict[str, Any]:
    """Idempotently build or update all 45 rooms, exits, and monsters for Throne of Fallen Stars."""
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
