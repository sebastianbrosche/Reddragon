"""
The Void-Torn Citadel (True Endgame Zone 2, Levels 150 to 260).

A warped fortress suspended in planar static, featuring inverted towers,
gravity-flipped halls, and a singularity keep. 45 organic, non-grid rooms
across 6 sub-regions, 11 monster species (3.5M to 8.0M XP), 2 Task-Point
overcap quests, and 3 achievements.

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

AREA_ID = "void_citadel"
AREA_NAME = "The Void-Torn Citadel"
LEVEL_MIN = 150
LEVEL_MAX = 260
ENTRY_ROOM_ID = "vc_planar_threshold"

ROOM_TAG_CAT = "void_citadel_room"
EXIT_TAG_CAT = "void_citadel_exit"
MOB_TAG_CAT = "void_citadel_mob"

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
    "fractured_causeway": "Fractured Causeway",
    "inverted_galleries": "The Inverted Galleries",
    "static_cloisters": "Static Cloisters",
    "gravity_nave": "Gravity-Flipped Nave",
    "spire_of_oaths": "Spire of Torn Oaths",
    "singularity_keep": "The Singularity Keep",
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
# 1. Monster Roster (11 Species, Levels 150 to 260, 3.5M to 8.0M XP)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    "static_reaver": {
        "key": "a static reaver",
        "short_name": "static reaver",
        "aliases": ["reaver", "static reaver", "raider"],
        "level": 152,
        "max_hp": 68000,
        "dmg_min": 580,
        "dmg_max": 840,
        "xp": 3500000,
        "xp_reward": 3500000,
        "gold_min": 11000,
        "gold_max": 16500,
        "aggro": True,
        "attack_verb": "tears",
        "vulnerabilities": ["holy", "fire"],
        "resistances": ["psionic", "lightning"],
        "mechanics": ["phase_shift", "tank_buster_cleave"],
        "desc": (
            "A gaunt swordsman flickering like broken glass in a storm of violet "
            "static. Its twin blades blink out of existence and reappear inside your guard."
        ),
    },
    "null_acolyte": {
        "key": "a null acolyte",
        "short_name": "null acolyte",
        "aliases": ["acolyte", "null acolyte", "priest"],
        "level": 162,
        "max_hp": 74000,
        "dmg_min": 620,
        "dmg_max": 910,
        "xp": 3900000,
        "xp_reward": 3900000,
        "gold_min": 12400,
        "gold_max": 18200,
        "aggro": True,
        "attack_verb": "unravels",
        "vulnerabilities": ["physical", "holy"],
        "resistances": ["psionic", "cold"],
        "mechanics": ["healer_summoner_pack", "telegraphed_aoe"],
        "desc": (
            "A hooded choir-mage hovering upside down a metre off the flagstones. "
            "It weaves planar silence around its allies while charging a gravity collapse."
        ),
    },
    "gravity_knight": {
        "key": "a gravity knight",
        "short_name": "gravity knight",
        "aliases": ["knight", "gravity knight", "paladin"],
        "level": 174,
        "max_hp": 86000,
        "dmg_min": 680,
        "dmg_max": 990,
        "xp": 4350000,
        "xp_reward": 4350000,
        "gold_min": 14000,
        "gold_max": 20500,
        "aggro": True,
        "attack_verb": "crushes",
        "vulnerabilities": ["lightning", "acid"],
        "resistances": ["physical", "psionic"],
        "mechanics": ["tank_buster_cleave", "reflect_aura"],
        "desc": (
            "A massive suit of indigo plate orbiting a tiny dark star inside its "
            "visor. Its tower shield bends incoming spells straight back at the caster."
        ),
    },
    "rift_weaver": {
        "key": "a rift weaver",
        "short_name": "rift weaver",
        "aliases": ["weaver", "rift weaver", "mage"],
        "level": 186,
        "max_hp": 94000,
        "dmg_min": 740,
        "dmg_max": 1080,
        "xp": 4850000,
        "xp_reward": 4850000,
        "gold_min": 15800,
        "gold_max": 23000,
        "aggro": True,
        "attack_verb": "warps",
        "vulnerabilities": ["fire", "cold"],
        "resistances": ["psionic", "lightning", "poison"],
        "mechanics": ["elemental_vuln_rotation", "telegraphed_aoe"],
        "desc": (
            "A four-armed arcanist stitching torn reality with silver thread. "
            "Every third heartbeat its ward polarity flips to a new element."
        ),
    },
    "hollow_cantor": {
        "key": "a hollow cantor",
        "short_name": "hollow cantor",
        "aliases": ["cantor", "hollow cantor", "singer"],
        "level": 198,
        "max_hp": 104000,
        "dmg_min": 800,
        "dmg_max": 1160,
        "xp": 5350000,
        "xp_reward": 5350000,
        "gold_min": 17500,
        "gold_max": 25500,
        "aggro": True,
        "attack_verb": "shrieks at",
        "vulnerabilities": ["holy", "physical"],
        "resistances": ["psionic", "cold", "poison"],
        "mechanics": ["healer_summoner_pack", "corpse_detonation"],
        "desc": (
            "A faceless chorister whose ribs resonate like organ pipes. "
            "Fallen thralls around it swell with violet light and detonate on cue."
        ),
    },
    "void_juggernaut": {
        "key": "a void juggernaut",
        "short_name": "void juggernaut",
        "aliases": ["juggernaut", "void juggernaut", "golem"],
        "level": 210,
        "max_hp": 122000,
        "dmg_min": 870,
        "dmg_max": 1260,
        "xp": 5900000,
        "xp_reward": 5900000,
        "gold_min": 19500,
        "gold_max": 28500,
        "aggro": True,
        "attack_verb": "obliterates",
        "vulnerabilities": ["holy", "acid"],
        "resistances": ["physical", "psionic", "cold"],
        "mechanics": ["tank_buster_cleave", "enrage_timer", "reflect_aura"],
        "desc": (
            "A walking bastion of gravitic iron whose footsteps pull loose pebbles "
            "upward toward the ceiling. It accelerates relentlessly if left standing."
        ),
    },
    "chrono_stalker": {
        "key": "a chrono stalker",
        "short_name": "chrono stalker",
        "aliases": ["stalker", "chrono stalker", "assassin"],
        "level": 222,
        "max_hp": 132000,
        "dmg_min": 940,
        "dmg_max": 1370,
        "xp": 6400000,
        "xp_reward": 6400000,
        "gold_min": 21500,
        "gold_max": 31000,
        "aggro": True,
        "attack_verb": "blinks through",
        "vulnerabilities": ["lightning", "fire"],
        "resistances": ["psionic", "poison"],
        "mechanics": ["phase_shift", "corpse_detonation"],
        "desc": (
            "A predator trailed by three afterimages two seconds out of sync. "
            "When wounded it rewinds its position and leaves an unstable echo behind."
        ),
    },
    "planar_inquisitor": {
        "key": "a planar inquisitor",
        "short_name": "planar inquisitor",
        "aliases": ["inquisitor", "planar inquisitor", "judge"],
        "level": 234,
        "max_hp": 146000,
        "dmg_min": 1010,
        "dmg_max": 1470,
        "xp": 6900000,
        "xp_reward": 6900000,
        "gold_min": 23500,
        "gold_max": 34500,
        "aggro": True,
        "attack_verb": "condemns",
        "vulnerabilities": ["physical", "fire"],
        "resistances": ["psionic", "holy", "cold"],
        "mechanics": ["elemental_vuln_rotation", "telegraphed_aoe", "healer_summoner_pack"],
        "desc": (
            "An armoured magistrate bearing a halberd of solid static. "
            "It calls void-clerics through rifts and marks the floor with detonation seals."
        ),
    },
    "event_horizon_sentinel": {
        "key": "an event horizon sentinel",
        "short_name": "event horizon sentinel",
        "aliases": ["sentinel", "horizon sentinel", "guard"],
        "level": 244,
        "max_hp": 164000,
        "dmg_min": 1090,
        "dmg_max": 1590,
        "xp": 7350000,
        "xp_reward": 7350000,
        "gold_min": 26000,
        "gold_max": 38000,
        "aggro": True,
        "attack_verb": "shears",
        "vulnerabilities": ["holy", "lightning"],
        "resistances": ["physical", "psionic", "cold"],
        "mechanics": ["tank_buster_cleave", "reflect_aura", "enrage_timer"],
        "desc": (
            "A headless colossus wearing a halo of orbiting monoliths. "
            "Its polearm sweeps cleave through entire frontlines in a single arc."
        ),
    },
    "archon_veyra": {
        "key": "Archon Veyra of the Torn Oath",
        "short_name": "Archon Veyra",
        "aliases": ["veyra", "archon", "archon veyra"],
        "level": 252,
        "max_hp": 205000,
        "dmg_min": 1180,
        "dmg_max": 1720,
        "xp": 7700000,
        "xp_reward": 7700000,
        "gold_min": 34000,
        "gold_max": 50000,
        "aggro": True,
        "is_miniboss": True,
        "attack_verb": "smites",
        "vulnerabilities": ["holy", "fire"],
        "resistances": ["psionic", "lightning", "cold"],
        "mechanics": ["phase_shift", "telegraphed_aoe", "healer_summoner_pack", "elemental_vuln_rotation"],
        "desc": (
            "Once a paladin captain, now suspended in inverted silver armour at "
            "the spire's crown. She flips gravity mid-battle and summons oath-bound shades."
        ),
    },
    "malakor_void_sovereign": {
        "key": "Malakor, Sovereign of the Static",
        "short_name": "Malakor",
        "aliases": ["malakor", "void sovereign", "sovereign"],
        "level": 260,
        "max_hp": 275000,
        "dmg_min": 1290,
        "dmg_max": 1890,
        "xp": 8000000,
        "xp_reward": 8000000,
        "gold_min": 48000,
        "gold_max": 72000,
        "aggro": True,
        "is_boss": True,
        "attack_verb": "erases",
        "vulnerabilities": ["holy", "acid"],
        "resistances": ["psionic", "cold", "lightning", "physical"],
        "mechanics": [
            "phase_shift",
            "telegraphed_aoe",
            "elemental_vuln_rotation",
            "tank_buster_cleave",
            "reflect_aura",
            "enrage_timer",
        ],
        "desc": (
            "A towering monarch whose mantle is a curtain of roaring planar static. "
            "The Singularity Keep bends around his scepter, demanding tight party wards "
            "and constant vulnerability probes."
        ),
    },
}


# ---------------------------------------------------------------------------
# 2. Task-Point Overcap Quests (2) and Achievements (3)
# ---------------------------------------------------------------------------

QUESTS: dict[str, dict[str, Any]] = {
    "vc_q_anchor_the_spires": {
        "id": "vc_q_anchor_the_spires",
        "name": "Anchor the Inverted Spires",
        "area_id": AREA_ID,
        "giver_room": "vc_anchor_bastion",
        "giver_name": "Planar Cartographer Soren",
        "min_level": 150,
        "summary": (
            "Destroy 5 Rift Weavers and 4 Void Juggernauts so Soren's reality "
            "anchors can hold the Inverted Galleries steady."
        ),
        "objectives": [
            {"mob": "rift_weaver", "count": 5},
            {"mob": "void_juggernaut", "count": 4},
        ],
        "rewards": {
            "xp": 14000000,
            "gold": 95000,
            "task_points": 22,
            "overcap_note": "Task Points unlock skill mastery caps past 100%.",
        },
    },
    "vc_q_shatter_the_horizon": {
        "id": "vc_q_shatter_the_horizon",
        "name": "Shatter the Event Horizon",
        "area_id": AREA_ID,
        "giver_room": "vc_null_sanctuary",
        "giver_name": "Oath-Breaker Lyra",
        "min_level": 210,
        "summary": (
            "Defeat Archon Veyra atop the Spire of Torn Oaths and break Malakor "
            "inside the Event Horizon."
        ),
        "objectives": [
            {"mob": "archon_veyra", "count": 1},
            {"mob": "malakor_void_sovereign", "count": 1},
        ],
        "rewards": {
            "xp": 24000000,
            "gold": 210000,
            "task_points": 32,
            "overcap_note": "Task Points unlock skill mastery caps past 100%.",
        },
    },
}

ACHIEVEMENTS: dict[str, dict[str, Any]] = {
    "citadel_walker": {
        "name": "Static Walker",
        "lifespan": "legendary",
        "area_id": AREA_ID,
        "task_points": 6,
        "lines": [
            "You crossed every inverted hall and gravity-flipped span of the Void-Torn Citadel.",
            "Up and down are now mere suggestions to your boots.",
        ],
    },
    "gravity_defier": {
        "name": "Gravity Defier",
        "lifespan": "incarnation",
        "area_id": AREA_ID,
        "task_points": 8,
        "lines": [
            "You brought down Archon Veyra atop the Spire of Torn Oaths.",
            "Her inverted silver banner finally fell toward the floor.",
        ],
    },
    "horizon_breaker": {
        "name": "Horizon Breaker",
        "lifespan": "legendary",
        "area_id": AREA_ID,
        "task_points": 14,
        "lines": [
            "You slew Malakor, Sovereign of the Static, at the lip of the Event Horizon.",
            "The Singularity Keep fell silent for one impossible heartbeat.",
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

    # Region 1: Fractured Causeway (7 rooms, elevation 0 to +1)
    add(
        "vc_planar_threshold", "Threshold of Planar Static", "fractured_causeway",
        "A broken stone causeway floats inside a sky of crackling violet static. Distant fortress towers hang upside down in the mist like stone icicles.",
        landmark="Planar Threshold", elevation=0,
    )
    add(
        "vc_anchor_bastion", "Anchor Bastion", "fractured_causeway",
        "Heavy brass pylons pin this octagonal platform to normal gravity. Planar Cartographer Soren checks humming plumb-lines while travellers catch their breath.",
        safe_camp=True, landmark="Anchor Bastion", elevation=0,
    )
    add(
        "vc_drifting_span", "The Drifting Span", "fractured_causeway",
        "Shattered bridge blocks bob gently in place with metre-wide gaps of humming void between them. Iron chains bolted to the masonry keep the path passable.",
        mobs=["static_reaver"], elevation=0,
    )
    add(
        "vc_shattered_portcullis", "Shattered Portcullis", "fractured_causeway",
        "Half a wrought-iron gate hovers sideways across the archway, frozen mid-fall. Purple sparks dance along its rusted tips.",
        mobs=["static_reaver", "null_acolyte"], elevation=1,
    )
    add(
        "vc_watchtower_stump", "Severed Watchtower", "fractured_causeway",
        "The lower half of a guard tower ends abruptly in a clean diagonal cut where the upper storeys vanished into static. Broken halberds float near the ceiling.",
        mobs=["gravity_knight"], elevation=1,
    )
    add(
        "vc_echo_parapet", "Parapet of Echoing Steps", "fractured_causeway",
        "A curved battlement overlooks an endless drop of silver noise. Your footsteps echo a full second before your boot strikes stone.",
        mobs=["static_reaver"], elevation=1,
    )
    add(
        "vc_lost_armory", "The Floating Armory", "fractured_causeway",
        "A dead-end vault where racks of tarnished greatswords hang suspended in midair like a frozen chandelier. Dust motes orbit a cracked gravity crystal.",
        mobs=["gravity_knight"], landmark="Floating Armory", elevation=1,
    )

    # Region 2: The Inverted Galleries (9 rooms, elevation +2 to +3)
    add(
        "vc_inverted_foyer", "Inverted Grand Foyer", "inverted_galleries",
        "You walk across what was once a vaulted ceiling, stepping carefully around iron chandeliers pointing straight up like leafless trees.",
        mobs=["null_acolyte", "static_reaver"], landmark="Inverted Foyer", elevation=2,
    )
    add(
        "vc_chandelier_walk", "Chandelier Walkway", "inverted_galleries",
        "Shattered crystal sconces line the floor on either side of a painted fresco now underfoot. Doors set near the upper cornice hang unreachable.",
        mobs=["rift_weaver"], elevation=2,
    )
    add(
        "vc_mirror_reliquary", "The Mirror Reliquary", "inverted_galleries",
        "A dead-end hall of silvered glass cabinets reflects a version of the citadel still whole and sunlit. Shadows inside the glass move independently.",
        mobs=["rift_weaver", "gravity_knight"], landmark="Mirror Reliquary", elevation=2,
    )
    add(
        "vc_portrait_bend", "Gallery of Upside-Down Kings", "inverted_galleries",
        "Gilded portraits hang inverted along the walls, their painted eyes tracking movement through drifting violet haze.",
        mobs=["gravity_knight"], elevation=2,
    )
    add(
        "vc_warp_bridge", "The Diagonal Warp-Bridge", "inverted_galleries",
        "A ribbon of translucent force spans two mismatched balconies across a rift of roaring static. Wind tugs sideways across the span.",
        mobs=["static_reaver", "rift_weaver"], hazard="planar_static", elevation=3,
    )
    add(
        "vc_tilted_banquet", "Tilted Banquet Hall", "inverted_galleries",
        "Long oak tables nailed to the far wall still hold pewter goblets welded in place by warped time. Dust falls sideways across the room.",
        mobs=["hollow_cantor"], elevation=3,
    )
    add(
        "vc_tapestry_loft", "Loft of Torn Tapestries", "inverted_galleries",
        "Enormous woven banners billow upward from the floor like kelp in a current. Arcane threads hiss when brushed.",
        mobs=["null_acolyte", "rift_weaver"], elevation=3,
    )
    add(
        "vc_inverted_belfry", "The Inverted Belfry", "inverted_galleries",
        "A cracked bronze bell rests mouth-up on the floor, vibrating with a low hum that rattles teeth. Ropes dangle upward into the rafters.",
        mobs=["hollow_cantor"], landmark="Inverted Belfry", elevation=3,
    )
    add(
        "vc_cloister_breach", "Breach to the Cloisters", "inverted_galleries",
        "A jagged tear in the masonry opens onto a humming arcade of static-wrapped columns.",
        mobs=["gravity_knight"], elevation=2,
    )

    # Region 3: Static Cloisters (8 rooms, elevation +1 to +2)
    add(
        "vc_cloister_entry", "Static Cloister Arcade", "static_cloisters",
        "Pointed stone arches enclose a courtyard filled not with grass, but with a slow whirlpool of silver static sparks.",
        mobs=["null_acolyte", "hollow_cantor"], hazard="planar_static", elevation=2,
    )
    add(
        "vc_choir_loop_north", "Northern Choir Walk", "static_cloisters",
        "Carved stone lecterns hold hymnals whose pages turn backward on their own. Low chanting vibrates through the flagstones.",
        mobs=["hollow_cantor"], elevation=2,
    )
    add(
        "vc_scribe_archive", "Rift-Scribe Archive", "static_cloisters",
        "Tall shelves of iron-bound ledgers spiral around a central reading desk. Ink floats in dark beads above open parchment.",
        mobs=["rift_weaver", "planar_inquisitor"], landmark="Rift-Scribe Archive", elevation=2,
    )
    add(
        "vc_static_garth", "Edge of the Static Garth", "static_cloisters",
        "A waist-high parapet borders the central vortex. Lightning arcs harmlessly from gargoyle snouts until intruders step too close.",
        mobs=["void_juggernaut"], hazard="planar_static", elevation=1,
    )
    add(
        "vc_choir_loop_south", "Southern Choir Walk", "static_cloisters",
        "Cracked stained glass casts violet patterns over kneeling statues whose heads have been replaced by hovering spheres of force.",
        mobs=["hollow_cantor", "gravity_knight"], elevation=2,
    )
    add(
        "vc_silent_scriptorium", "The Silent Scriptorium", "static_cloisters",
        "No sound carries inside this dead-end chamber, not even steel striking stone. Only the scratch of a self-writing quill breaks the stillness.",
        mobs=["chrono_stalker"], landmark="Silent Scriptorium", elevation=2,
    )
    add(
        "vc_vesper_stairs", "The Vesper Ascent", "static_cloisters",
        "Floating stone treads climb in a gentle curve toward the towering arches of the Gravity-Flipped Nave.",
        mobs=["void_juggernaut"], elevation=2,
    )
    add(
        "vc_conduit_gallery", "Static Conduit Gallery", "static_cloisters",
        "Copper-wrapped pillars channel violet lightning from the cloister garth upward into the citadel's heart.",
        mobs=["planar_inquisitor"], elevation=1,
    )

    # Region 4: Gravity-Flipped Nave (8 rooms, elevation +3 to +4)
    add(
        "vc_nave_threshold", "Threshold of the Flipped Nave", "gravity_nave",
        "Gravity lurches ninety degrees as you cross the rune-inscribed sill. What was once the cathedral's eastern wall now stretches out before you as a broad marble boulevard.",
        mobs=["void_juggernaut"], landmark="Flipped Nave", elevation=3,
    )
    add(
        "vc_null_sanctuary", "Null-Field Sanctuary", "gravity_nave",
        "A quiet stone alcove shielded by overlapping Abjurer sigils holds steady against the warped pull of the nave. Oath-Breaker Lyra sharpens a silver dagger beside a warm lantern.",
        safe_camp=True, landmark="Null Sanctuary", elevation=3,
    )
    add(
        "vc_rose_window_floor", "The Rose-Window Floor", "gravity_nave",
        "You tread directly across an immense circular stained-glass window laid flat beneath your boots. Beneath the glass yawns an endless sea of violet clouds.",
        mobs=["planar_inquisitor", "chrono_stalker"], elevation=3,
    )
    add(
        "vc_pew_cliff", "Wall of Bolted Pews", "gravity_nave",
        "Rows of heavy oak pews jut horizontally from the sheer cliff that used to be the nave floor. Iron ladders link the tiers.",
        mobs=["hollow_cantor", "void_juggernaut"], elevation=4,
    )
    add(
        "vc_pulpit_overhang", "The Sideways Pulpit", "gravity_nave",
        "A marble pulpit juts sideways over the abyss like a diving board. From here you can see the entire Spire of Torn Oaths rising into the static.",
        mobs=["chrono_stalker"], landmark="Sideways Pulpit", elevation=4,
    )
    add(
        "vc_pendulum_shaft", "The Pendulum Shaft", "gravity_nave",
        "A vertical chimney lined with bronze gravity-rings lets climbers rise smoothly between the nave and the upper spire.",
        mobs=["event_horizon_sentinel"], elevation=4,
    )
    add(
        "vc_altar_transverse", "Transverse High Altar", "gravity_nave",
        "A cracked obsidian altar hangs sideways against the northern arch, bathed in cold violet rays. Planar magistrates patrol its steps.",
        mobs=["planar_inquisitor", "event_horizon_sentinel"], elevation=4,
    )
    add(
        "vc_nave_undercroft", "The Inverted Undercroft", "gravity_nave",
        "A vaulted crypt directly beneath the rose window holds stone sarcophagi whose lids hover a palm-width above the rim.",
        mobs=["chrono_stalker", "void_juggernaut"], elevation=3,
    )

    # Region 5: Spire of Torn Oaths (8 rooms, elevation +4 to +5)
    add(
        "vc_spire_base", "Base of the Torn Spire", "spire_of_oaths",
        "A corkscrew ramp of dark granite winds upward around a hollow core of roaring violet light. Shredded knightly standards snap in the updraft.",
        mobs=["event_horizon_sentinel"], elevation=4,
    )
    add(
        "vc_oath_gallery_west", "Western Oath Balcony", "spire_of_oaths",
        "Open archways look out over floating shards of the citadel's outer curtain wall. Runic vows chiselled into the stone have been gouged out by claws.",
        mobs=["planar_inquisitor", "chrono_stalker"], elevation=5,
    )
    add(
        "vc_chronos_vault", "The Chronos Vault", "spire_of_oaths",
        "A hidden dead-end treasury where brass astrolabes and hourglasses run backward in eerie unison. A single sentinel guards the reliquary.",
        mobs=["event_horizon_sentinel"], landmark="Chronos Vault", elevation=5,
    )
    add(
        "vc_oath_gallery_east", "Eastern Oath Balcony", "spire_of_oaths",
        "Lightning arcs between shattered buttresses along this exposed ledge. The air smells sharply of ozone and cold iron.",
        mobs=["void_juggernaut", "planar_inquisitor"], hazard="planar_static", elevation=5,
    )
    add(
        "vc_shattered_rotunda", "Shattered Rotunda", "spire_of_oaths",
        "Twelve broken pillars encircle a mosaic of a split crown. Echoes of old battle-oaths whisper from the cracks.",
        mobs=["chrono_stalker", "event_horizon_sentinel"], elevation=5,
    )
    add(
        "vc_veyra_aerie", "Archon Veyra's Aerie", "spire_of_oaths",
        "At the spire's jagged summit, silver banners hang straight upward into a bruised sky. Archon Veyra hovers in inverted plate, her blade humming with static.",
        mobs=["archon_veyra"], landmark="Veyra's Aerie", elevation=5,
    )
    add(
        "vc_singularity_well_top", "Lip of the Singularity Well", "spire_of_oaths",
        "A circular drop ringed with containment chains plunges straight through the heart of the fortress into a swirling dark star below.",
        mobs=["event_horizon_sentinel"], elevation=5,
    )
    add(
        "vc_oath_bridge", "Bridge of Broken Vows", "spire_of_oaths",
        "A narrow span of pale marble links the eastern balcony back to the well lip, trembling with every pulse from the keep below.",
        mobs=["planar_inquisitor"], elevation=5,
    )

    # Region 6: The Singularity Keep (5 rooms, elevation -3)
    add(
        "vc_well_bottom", "Floor of the Singularity Well", "singularity_keep",
        "Gravity settles with crushing weight as your boots meet black mirror-stone. Above, the spire stretches away like a distant pinprick.",
        mobs=["event_horizon_sentinel"], hazard="heavy_gravity", elevation=-3,
    )
    add(
        "vc_orbit_ring_west", "Western Orbit Walk", "singularity_keep",
        "Chunks of shattered masonry drift slowly around a dark central keep in silent rings. Blue runes flare underfoot with every step.",
        mobs=["event_horizon_sentinel", "chrono_stalker"], elevation=-3,
    )
    add(
        "vc_orbit_ring_east", "Eastern Orbit Walk", "singularity_keep",
        "The eastern curve of the keep's approach passes beneath an arch of frozen lightning. Static needles prick exposed skin.",
        mobs=["planar_inquisitor", "void_juggernaut"], elevation=-3,
    )
    add(
        "vc_horizon_gate", "Gate of the Event Horizon", "singularity_keep",
        "Two colossal obsidian doors stand parted by a curtain of silent violet light. Beyond lies the sovereign's throne.",
        mobs=["event_horizon_sentinel"], landmark="Horizon Gate", elevation=-3,
    )
    add(
        "vc_event_horizon", "Malakor's Event Horizon", "singularity_keep",
        "A circular dais of polished void-glass floats at the edge of a roaring dark singularity. Malakor rises from a throne of braided static, bending light and gravity to his will.",
        mobs=["malakor_void_sovereign"], landmark="Malakor's Event Horizon", hazard="singularity_pull", elevation=-3,
    )

    # Connect all 45 rooms organically (strictly zero 2x2 cardinal squares)
    # Region 1: Fractured Causeway
    _link(rooms, "vc_planar_threshold", "west", "vc_anchor_bastion")
    _link(rooms, "vc_planar_threshold", "northeast", "vc_drifting_span")
    _link(rooms, "vc_drifting_span", "north", "vc_shattered_portcullis")
    _link(rooms, "vc_shattered_portcullis", "northwest", "vc_watchtower_stump")
    _link(rooms, "vc_watchtower_stump", "west", "vc_lost_armory")  # dead end
    _link(rooms, "vc_shattered_portcullis", "east", "vc_echo_parapet")
    _link(rooms, "vc_echo_parapet", "up", "vc_inverted_foyer")

    # Region 2: Inverted Galleries
    _link(rooms, "vc_inverted_foyer", "northeast", "vc_chandelier_walk")
    _link(rooms, "vc_chandelier_walk", "north", "vc_mirror_reliquary")  # dead end
    _link(rooms, "vc_chandelier_walk", "southeast", "vc_portrait_bend")
    _link(rooms, "vc_portrait_bend", "southwest", "vc_cloister_breach")
    _link(rooms, "vc_cloister_breach", "northwest", "vc_inverted_foyer")  # organic loop
    _link(rooms, "vc_portrait_bend", "up", "vc_warp_bridge")
    _link(rooms, "vc_warp_bridge", "east", "vc_tilted_banquet")
    _link(rooms, "vc_tilted_banquet", "southeast", "vc_tapestry_loft")
    _link(rooms, "vc_tapestry_loft", "south", "vc_inverted_belfry")  # dead end landmark
    _link(rooms, "vc_cloister_breach", "south", "vc_cloister_entry")

    # Region 3: Static Cloisters
    _link(rooms, "vc_cloister_entry", "northeast", "vc_choir_loop_north")
    _link(rooms, "vc_choir_loop_north", "east", "vc_scribe_archive")
    _link(rooms, "vc_scribe_archive", "southeast", "vc_static_garth")
    _link(rooms, "vc_cloister_entry", "southeast", "vc_choir_loop_south")
    _link(rooms, "vc_choir_loop_south", "east", "vc_static_garth")  # loop
    _link(rooms, "vc_choir_loop_south", "southwest", "vc_silent_scriptorium")  # dead end
    _link(rooms, "vc_static_garth", "down", "vc_conduit_gallery")
    _link(rooms, "vc_conduit_gallery", "south", "vc_vesper_stairs")
    _link(rooms, "vc_vesper_stairs", "up", "vc_nave_threshold")

    # Region 4: Gravity-Flipped Nave
    _link(rooms, "vc_nave_threshold", "west", "vc_null_sanctuary")  # safe camp
    _link(rooms, "vc_nave_threshold", "southeast", "vc_rose_window_floor")
    _link(rooms, "vc_rose_window_floor", "down", "vc_nave_undercroft")  # dead end below glass
    _link(rooms, "vc_rose_window_floor", "east", "vc_pew_cliff")
    _link(rooms, "vc_pew_cliff", "northeast", "vc_pulpit_overhang")  # dead end overlook
    _link(rooms, "vc_pew_cliff", "south", "vc_altar_transverse")
    _link(rooms, "vc_nave_threshold", "south", "vc_pendulum_shaft")
    _link(rooms, "vc_pendulum_shaft", "southeast", "vc_altar_transverse")  # organic loop
    _link(rooms, "vc_pendulum_shaft", "up", "vc_spire_base")

    # Region 5: Spire of Torn Oaths
    _link(rooms, "vc_spire_base", "northwest", "vc_oath_gallery_west")
    _link(rooms, "vc_oath_gallery_west", "west", "vc_chronos_vault")  # dead end
    _link(rooms, "vc_oath_gallery_west", "northeast", "vc_shattered_rotunda")
    _link(rooms, "vc_spire_base", "northeast", "vc_oath_gallery_east")
    _link(rooms, "vc_oath_gallery_east", "northwest", "vc_shattered_rotunda")  # loop
    _link(rooms, "vc_shattered_rotunda", "up", "vc_veyra_aerie")
    _link(rooms, "vc_oath_gallery_east", "east", "vc_oath_bridge")
    _link(rooms, "vc_oath_bridge", "southeast", "vc_singularity_well_top")
    _link(rooms, "vc_veyra_aerie", "east", "vc_singularity_well_top")
    _link(rooms, "vc_singularity_well_top", "down", "vc_well_bottom")

    # Region 6: The Singularity Keep
    _link(rooms, "vc_well_bottom", "southwest", "vc_orbit_ring_west")
    _link(rooms, "vc_well_bottom", "southeast", "vc_orbit_ring_east")
    _link(rooms, "vc_orbit_ring_west", "southeast", "vc_horizon_gate")
    _link(rooms, "vc_orbit_ring_east", "southwest", "vc_horizon_gate")  # diamond loop
    _link(rooms, "vc_horizon_gate", "south", "vc_event_horizon")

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


def on_citadel_monster_round(char, target, rng=None) -> list[str]:
    """Run Void-Torn Citadel stolen endgame mechanics for one combat round."""
    r = rng or random
    mechs = list(getattr(target.db, "mechanics", None) or [])
    if not mechs or int(getattr(char.db, "hp", 0) or 0) <= 0:
        return []
    lines: list[str] = []
    name = getattr(target.db, "short_name", None) or target.key
    rounds = int(getattr(target.ndb, "citadel_rounds", 0) or 0) + 1
    target.ndb.citadel_rounds = rounds
    hp = int(getattr(target.db, "hp", 1) or 1)
    max_hp = max(1, int(getattr(target.db, "max_hp", hp) or hp))

    if "phase_shift" in mechs and hp * 2 <= max_hp and not getattr(target.ndb, "citadel_phase2", False):
        target.ndb.citadel_phase2 = True
        lines.append(f"|m[Gravity Flip]|n {name} inverts the chamber's pull, entering Phase 2!")

    if "elemental_vuln_rotation" in mechs and rounds % 3 == 0:
        cycle = ["holy", "fire", "acid", "lightning"]
        new_vuln = cycle[(rounds // 3) % len(cycle)]
        target.db.vulnerabilities = [new_vuln]
        lines.append(f"|Y[Polarity Flip]|n {name}'s static shield rotates. Witch probe reveals weakness to {new_vuln}!")

    if "telegraphed_aoe" in mechs and rounds % 4 == 0:
        warded = bool(getattr(char.ndb, "abjurer_ward_active", False))
        dmg = r.randint(360, 520) if warded else r.randint(1100, 1550)
        char.db.hp = max(0, int(char.db.hp or 0) - dmg)
        note = "Abjurer ward dampens the gravity collapse" if warded else "Gravity collapse crushes the unwarded room"
        lines.append(f"|m[Singularity Pulse]|n {note} for {dmg} psionic damage!")

    if "tank_buster_cleave" in mechs and r.random() < 0.25:
        dmg = r.randint(780, 1120)
        char.db.hp = max(0, int(char.db.hp or 0) - dmg)
        lines.append(f"|r[Void Shear]|n {name} tears through guard with a tank-buster cleave for {dmg} damage!")

    if "corpse_detonation" in mechs and rounds % 5 == 0:
        dmg = r.randint(480, 720)
        char.db.hp = max(0, int(char.db.hp or 0) - dmg)
        lines.append(f"|m[Echo Detonation]|n A fallen void-echo ruptures in static for {dmg} damage!")

    if "enrage_timer" in mechs and rounds >= 15:
        lines.append(f"|R[Horizon Collapse]|n {name} enters full planar enrage, doubling strike power!")

    return lines


def grant_quest_completion(char, quest_id: str) -> dict[str, Any]:
    """Award XP, gold, and Task Points for completing a Void-Torn Citadel quest."""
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


def ensure_void_citadel_area(spawn_mobs: bool = True) -> dict[str, Any]:
    """Idempotently build or update all 45 rooms, exits, and monsters for The Void-Torn Citadel."""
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
