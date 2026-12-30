"""
The Obsidian Rift (True Endgame Zone 1, Levels 80 to 150).

A fractured volcanic shelf and subterranean glass canyons where 1B+ XP
adventurers push into high-tier mastery. 44 organic, non-grid rooms across
6 sub-regions, 11 monster species (1.5M to 4.0M XP), 2 Task-Point overcap
quests, and 3 achievements.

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

AREA_ID = "obsidian_rift"
AREA_NAME = "The Obsidian Rift"
LEVEL_MIN = 80
LEVEL_MAX = 150
ENTRY_ROOM_ID = "or_rift_overlook"

ROOM_TAG_CAT = "obsidian_rift_room"
EXIT_TAG_CAT = "obsidian_rift_exit"
MOB_TAG_CAT = "obsidian_rift_mob"

VALID_ELEMENTS = (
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
    "enter": "out",
}

ORTHOGONAL_PAIRS = (
    ("north", "east"),
    ("north", "west"),
    ("south", "east"),
    ("south", "west"),
)

REGIONS = {
    "basalt_rim": "Shattered Basalt Rim",
    "glass_canyons": "Glass-Edge Canyons",
    "sulphur_terrace": "Sulphur Vent Terrace",
    "vitrified_forge": "The Vitrified Forge",
    "magma_veins": "Magma Veins and Cinder Spires",
    "caldera_heart": "The Caldera Heart",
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
# 1. Monster Roster (11 Species, Levels 80 to 150, 1.5M to 4.0M XP)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    "basalt_stalker": {
        "key": "a basalt stalker",
        "short_name": "basalt stalker",
        "aliases": ["stalker", "basalt stalker", "hound"],
        "level": 80,
        "max_hp": 18500,
        "dmg_min": 210,
        "dmg_max": 310,
        "xp": 1500000,
        "xp_reward": 1500000,
        "gold_min": 4200,
        "gold_max": 6800,
        "aggro": True,
        "attack_verb": "rends",
        "vulnerabilities": ["cold", "lightning"],
        "resistances": ["fire", "physical"],
        "mechanics": ["ambush_bleed", "armor_sunder"],
        "desc": (
            "A six-legged volcanic predator plated in jagged black basalt. "
            "Its claws glow dull orange and carve clean grooves through plate mail."
        ),
    },
    "glass_wraith": {
        "key": "a glass wraith",
        "short_name": "glass wraith",
        "aliases": ["wraith", "glass wraith", "shade"],
        "level": 86,
        "max_hp": 21000,
        "dmg_min": 235,
        "dmg_max": 345,
        "xp": 1750000,
        "xp_reward": 1750000,
        "gold_min": 4800,
        "gold_max": 7400,
        "aggro": True,
        "attack_verb": "slices",
        "vulnerabilities": ["holy", "psionic"],
        "resistances": ["fire", "poison"],
        "mechanics": ["reflect_aura", "phase_shift"],
        "desc": (
            "A drifting silhouette of razor-thin volcanic glass shards held together "
            "by static heat. Incoming spells bounce wildly off its mirrored facets."
        ),
    },
    "cinder_pyromancer": {
        "key": "a cinder pyromancer",
        "short_name": "cinder pyromancer",
        "aliases": ["pyromancer", "cinder pyromancer", "caster"],
        "level": 92,
        "max_hp": 22500,
        "dmg_min": 265,
        "dmg_max": 390,
        "xp": 1950000,
        "xp_reward": 1950000,
        "gold_min": 5200,
        "gold_max": 8200,
        "aggro": True,
        "attack_verb": "scorches",
        "vulnerabilities": ["cold", "physical"],
        "resistances": ["fire", "acid"],
        "mechanics": ["telegraphed_aoe", "healer_summoner_pack"],
        "desc": (
            "A charred cultist draped in ash-woven robes, clutching a staff crowned "
            "with a caged ember. It chants in unison with lesser flame sprites."
        ),
    },
    "sulphur_behemoth": {
        "key": "a sulphur behemoth",
        "short_name": "sulphur behemoth",
        "aliases": ["behemoth", "sulphur behemoth", "brute"],
        "level": 98,
        "max_hp": 27000,
        "dmg_min": 290,
        "dmg_max": 420,
        "xp": 2200000,
        "xp_reward": 2200000,
        "gold_min": 6000,
        "gold_max": 9200,
        "aggro": True,
        "attack_verb": "crushes",
        "vulnerabilities": ["cold", "holy"],
        "resistances": ["fire", "poison", "acid"],
        "mechanics": ["corpse_detonation", "tank_buster_cleave"],
        "desc": (
            "A hulking mound of yellow brimstone and crusted slag that vents choking "
            "plumes with every step. Its bloated belly threatens to rupture on death."
        ),
    },
    "vitrified_golem": {
        "key": "a vitrified golem",
        "short_name": "vitrified golem",
        "aliases": ["golem", "vitrified golem", "construct"],
        "level": 106,
        "max_hp": 31000,
        "dmg_min": 320,
        "dmg_max": 465,
        "xp": 2500000,
        "xp_reward": 2500000,
        "gold_min": 6800,
        "gold_max": 10400,
        "aggro": True,
        "attack_verb": "slams",
        "vulnerabilities": ["lightning", "acid"],
        "resistances": ["fire", "physical", "poison"],
        "mechanics": ["elemental_vuln_rotation", "reflect_aura"],
        "desc": (
            "A four-metre titan of fused obsidian and brass runes forged in an older age. "
            "Its core shifts hue every few rounds, cycling which elements crack its shell."
        ),
    },
    "slag_warden": {
        "key": "a slag warden",
        "short_name": "slag warden",
        "aliases": ["warden", "slag warden", "knight"],
        "level": 114,
        "max_hp": 35500,
        "dmg_min": 355,
        "dmg_max": 510,
        "xp": 2800000,
        "xp_reward": 2800000,
        "gold_min": 7500,
        "gold_max": 11600,
        "aggro": True,
        "attack_verb": "cleaves",
        "vulnerabilities": ["cold", "psionic"],
        "resistances": ["fire", "physical"],
        "mechanics": ["tank_buster_cleave", "enrage_timer"],
        "desc": (
            "An iron-bound sentinel dragging a white-hot foundry cleaver. "
            "The longer a fight drags on, the brighter its furnace chest burns."
        ),
    },
    "ash_seraph": {
        "key": "an ash seraph",
        "short_name": "ash seraph",
        "aliases": ["seraph", "ash seraph", "angel"],
        "level": 122,
        "max_hp": 38000,
        "dmg_min": 390,
        "dmg_max": 560,
        "xp": 3100000,
        "xp_reward": 3100000,
        "gold_min": 8400,
        "gold_max": 12800,
        "aggro": True,
        "attack_verb": "sears",
        "vulnerabilities": ["cold", "poison"],
        "resistances": ["fire", "holy"],
        "mechanics": ["healer_summoner_pack", "telegraphed_aoe"],
        "desc": (
            "A six-winged construct of drifting grey embers and blackened gold wire. "
            "It mends nearby rift creatures while gathering a blinding solar flare."
        ),
    },
    "magma_wyrmling": {
        "key": "an elder magma wyrm",
        "short_name": "elder magma wyrm",
        "aliases": ["wyrm", "magma wyrm", "dragon"],
        "level": 130,
        "max_hp": 43000,
        "dmg_min": 425,
        "dmg_max": 615,
        "xp": 3400000,
        "xp_reward": 3400000,
        "gold_min": 9500,
        "gold_max": 14500,
        "aggro": True,
        "attack_verb": "incinerates",
        "vulnerabilities": ["cold", "lightning"],
        "resistances": ["fire", "acid"],
        "mechanics": ["phase_shift", "corpse_detonation"],
        "desc": (
            "A serpentine drake swimming through molten channels with scales like "
            "cooled slag. At half health it submerges in fire and sheds explosive scales."
        ),
    },
    "obsidian_colossus": {
        "key": "an obsidian colossus",
        "short_name": "obsidian colossus",
        "aliases": ["colossus", "obsidian colossus", "titan"],
        "level": 138,
        "max_hp": 49500,
        "dmg_min": 465,
        "dmg_max": 670,
        "xp": 3700000,
        "xp_reward": 3700000,
        "gold_min": 10800,
        "gold_max": 16200,
        "aggro": True,
        "attack_verb": "shatters",
        "vulnerabilities": ["lightning", "holy"],
        "resistances": ["fire", "physical", "poison"],
        "mechanics": ["tank_buster_cleave", "elemental_vuln_rotation", "enrage_timer"],
        "desc": (
            "A towering war-statue carved from a single spire of volcanic glass. "
            "Every footstep cracks the canyon floor and shifts its elemental ward."
        ),
    },
    "forge_lord_karak": {
        "key": "Forge-Lord Karak",
        "short_name": "Forge-Lord Karak",
        "aliases": ["karak", "forge lord", "forge-lord karak"],
        "level": 144,
        "max_hp": 62000,
        "dmg_min": 510,
        "dmg_max": 740,
        "xp": 3850000,
        "xp_reward": 3850000,
        "gold_min": 14000,
        "gold_max": 21000,
        "aggro": True,
        "is_miniboss": True,
        "attack_verb": "hammers",
        "vulnerabilities": ["cold", "acid"],
        "resistances": ["fire", "physical", "lightning"],
        "mechanics": ["telegraphed_aoe", "tank_buster_cleave", "healer_summoner_pack", "enrage_timer"],
        "desc": (
            "The undying master of the Vitrified Forge, clad in riveted slag-plate "
            "and wielding an anvil-headed maul. Molten thralls answer his bellows."
        ),
    },
    "ignis_vael_caldera_king": {
        "key": "Ignis-Vael, King of the Crucible",
        "short_name": "Ignis-Vael",
        "aliases": ["ignis", "ignis-vael", "caldera king", "king"],
        "level": 150,
        "max_hp": 84000,
        "dmg_min": 560,
        "dmg_max": 820,
        "xp": 4000000,
        "xp_reward": 4000000,
        "gold_min": 22000,
        "gold_max": 34000,
        "aggro": True,
        "is_boss": True,
        "attack_verb": "annihilates",
        "vulnerabilities": ["cold", "holy"],
        "resistances": ["fire", "poison", "physical"],
        "mechanics": [
            "phase_shift",
            "telegraphed_aoe",
            "elemental_vuln_rotation",
            "tank_buster_cleave",
            "enrage_timer",
        ],
        "desc": (
            "A crowned titan of liquid magma caged in black glass ribs, enthroned "
            "at the heart of the caldera. His roar ignites the entire chamber unless "
            "an Abjurer raises a ward in time."
        ),
    },
}


# ---------------------------------------------------------------------------
# 2. Task-Point Overcap Quests (2) and Achievements (3)
# ---------------------------------------------------------------------------

QUESTS: dict[str, dict[str, Any]] = {
    "or_q_quench_the_vents": {
        "id": "or_q_quench_the_vents",
        "name": "Quench the Glass Vents",
        "area_id": AREA_ID,
        "giver_room": "or_ashward_camp",
        "giver_name": "Warden Halvor Ash-Hand",
        "min_level": 80,
        "summary": (
            "Defeat 6 Sulphur Behemoths and 4 Vitrified Golems to seal the rogue "
            "fumaroles before the Glass-Edge Canyons collapse."
        ),
        "objectives": [
            {"mob": "sulphur_behemoth", "count": 6},
            {"mob": "vitrified_golem", "count": 4},
        ],
        "rewards": {
            "xp": 6000000,
            "gold": 45000,
            "task_points": 12,
            "overcap_note": "Task Points unlock skill mastery caps past 100%.",
        },
    },
    "or_q_crown_of_the_crucible": {
        "id": "or_q_crown_of_the_crucible",
        "name": "Crown of the Crucible",
        "area_id": AREA_ID,
        "giver_room": "or_slagwatch_ledge",
        "giver_name": "Pyre-Scholar Mira",
        "min_level": 120,
        "summary": (
            "Slay Forge-Lord Karak in the Vitrified Forge and topple Ignis-Vael "
            "in the Caldera Crucible to claim the Crucible Seal."
        ),
        "objectives": [
            {"mob": "forge_lord_karak", "count": 1},
            {"mob": "ignis_vael_caldera_king", "count": 1},
        ],
        "rewards": {
            "xp": 12000000,
            "gold": 110000,
            "task_points": 20,
            "overcap_note": "Task Points unlock skill mastery caps past 100%.",
        },
    },
}

ACHIEVEMENTS: dict[str, dict[str, Any]] = {
    "obsidian_rift_surveyor": {
        "name": "Rift Surveyor",
        "lifespan": "legendary",
        "area_id": AREA_ID,
        "task_points": 4,
        "lines": [
            "You mapped every shattered shelf and magma vein of the Obsidian Rift.",
            "Few mortals walk across living glass and return with both boots intact.",
        ],
    },
    "glass_breaker": {
        "name": "Glass Breaker",
        "lifespan": "incarnation",
        "area_id": AREA_ID,
        "task_points": 6,
        "lines": [
            "You shattered Forge-Lord Karak and broke the Vitrified Forge's guard.",
            "The volcanic anvil rings silent for the first time in three centuries.",
        ],
    },
    "caldera_regicide": {
        "name": "Caldera Regicide",
        "lifespan": "legendary",
        "area_id": AREA_ID,
        "task_points": 10,
        "lines": [
            "You dethroned Ignis-Vael at the boiling heart of the Obsidian Rift.",
            "Your mastery now echoes in the deep volcanic crust of Valenholm.",
        ],
    },
}


# ---------------------------------------------------------------------------
# 3. Non-Grid Room Graph (44 Rooms, 6 Sub-Regions, Zero 2x2 Cardinal Squares)
# ---------------------------------------------------------------------------

def _build_rooms() -> dict[str, dict[str, Any]]:
    rooms: dict[str, dict[str, Any]] = {}

    def add(*args, **kwargs):
        rm = _r(*args, **kwargs)
        rooms[rm["id"]] = rm

    # Region 1: Shattered Basalt Rim (7 rooms, elevation +2 to +3)
    add(
        "or_rift_overlook", "The Obsidian Rift Overlook", "basalt_rim",
        "A jagged shelf of black basalt hangs above a yawning volcanic gorge veined with orange light. Heat shimmers upward in dry waves, carrying the sharp tang of brimstone.",
        landmark="Rift Overlook", elevation=3,
    )
    add(
        "or_ashward_camp", "Ashward Survey Camp", "basalt_rim",
        "Warded iron stakes circle a flat shelf of cooled pumice where heat-shields hum softly. Warden Halvor Ash-Hand studies chalked depth charts beside a brazier of cold blue flame.",
        safe_camp=True, landmark="Ashward Camp", elevation=3,
    )
    add(
        "or_basalt_arch", "The Cracked Basalt Arch", "basalt_rim",
        "A natural bridge of hexagonal stone pillars spans a roaring vent far below. Scorch marks along the rail warn that something heavy patrols this ridge.",
        mobs=["basalt_stalker"], elevation=3,
    )
    add(
        "or_cinder_watch", "Cinder Watch Spur", "basalt_rim",
        "This exposed outcrop juts out over the glass canyons like a ship's prow. Shattered spyglasses and melted lantern husks litter the gravel.",
        mobs=["basalt_stalker", "glass_wraith"], landmark="Watch Spur", elevation=3,
    )
    add(
        "or_obsidian_steps", "The Obsidian Stair", "basalt_rim",
        "Broad steps cut directly into glossy black rock descend along the canyon wall. Each riser reflects the pulsing red glow from the depths.",
        mobs=["basalt_stalker"], elevation=2,
    )
    add(
        "or_pumice_switchback", "Pumice Switchback", "basalt_rim",
        "Loose grey gravel crunches underfoot as the trail doubles back beneath an overhang of fused ash. Glowing embers drift past like slow snow.",
        mobs=["glass_wraith"], elevation=2,
    )
    add(
        "or_rim_reliquary", "The Charred Wayshrine", "basalt_rim",
        "A dead-end alcove holds a half-melted obsidian obelisk carved with ancient rift warnings. Offerings of quenched iron coins lie fused into the stone.",
        mobs=["cinder_pyromancer"], landmark="Charred Wayshrine", elevation=2,
    )

    # Region 2: Glass-Edge Canyons (9 rooms, elevation 0 to +1)
    add(
        "or_glass_gate", "Mouth of the Glass-Edge Canyon", "glass_canyons",
        "Twin walls of mirror-smooth obsidian rise twenty metres on either side, narrowing the sky to a bright orange ribbon. Your reflection fractures into a dozen silhouettes.",
        mobs=["glass_wraith", "basalt_stalker"], landmark="Glass Gate", elevation=1,
    )
    add(
        "or_mirror_corridor", "Mirror-Shard Corridor", "glass_canyons",
        "The floor is paved in natural volcanic glass veined with silver quartz. Footsteps ring like struck bells down the curved passage.",
        mobs=["glass_wraith"], elevation=1,
    )
    add(
        "or_prism_alcove", "The Prism Alcove", "glass_canyons",
        "A secluded pocket of translucent volcanic crystal refracts distant magma light into bands of crimson and violet. Rare mineral nodules stud the back wall.",
        mobs=["vitrified_golem"], landmark="Prism Alcove", elevation=1,
    )
    add(
        "or_razor_bend", "Razor-Glass Bend", "glass_canyons",
        "Wind-carved blades of black glass jut from the canyon elbow at waist height. Cinder cultists have painted glowing runes along the sheltered curve.",
        mobs=["cinder_pyromancer", "glass_wraith"], elevation=1,
    )
    add(
        "or_echoing_chasm", "Echoing Glass Chasm", "glass_canyons",
        "A slender arch of fused stone crosses a sheer drop into steaming darkness. Every clang of armour rebounds three times off the polished walls.",
        mobs=["basalt_stalker", "cinder_pyromancer"], elevation=0,
    )
    add(
        "or_obsidian_gallery", "Gallery of Frozen Waves", "glass_canyons",
        "Ancient lava cooled mid-surge here, leaving smooth black swells frozen like a stormy sea. Ash drifts in the troughs between crests.",
        mobs=["glass_wraith", "vitrified_golem"], elevation=0,
    )
    add(
        "or_shard_pit", "The Shard Sink", "glass_canyons",
        "A sunken bowl carpeted in tinkling glass needles collects runoff from the upper rim. Heavy tracks lead deeper toward the sulphur vents.",
        mobs=["sulphur_behemoth"], hazard="glass_shards", elevation=0,
    )
    add(
        "or_scorch_archway", "Scorched Rune Archway", "glass_canyons",
        "Tall pillars of blackened basalt frame the passage between the glass canyons and the boiling terraces. Runes of containment still flicker weakly in the lintel.",
        mobs=["cinder_pyromancer"], elevation=0,
    )
    add(
        "or_crystal_spire_foot", "Base of the Black Spire", "glass_canyons",
        "A needle of pure obsidian spears up from the canyon floor toward the rim. Cracks at its base leak thin ribbons of bright yellow steam.",
        mobs=["vitrified_golem"], landmark="Black Spire", elevation=0,
    )

    # Region 3: Sulphur Vent Terrace (8 rooms, elevation -1 to 0)
    add(
        "or_vent_threshold", "Sulphur Terrace Threshold", "sulphur_terrace",
        "Yellow mineral crusts coat every boulder around dozens of hissing ground vents. The air tastes metallic and stings the eyes.",
        mobs=["sulphur_behemoth"], hazard="sulphur_fumes", elevation=0,
    )
    add(
        "or_brimstone_flats", "Brimstone Flats", "sulphur_terrace",
        "Cracked mud-pans bubble with pale yellow brine between islands of solid basalt. Steaming geysers erupt on an irregular rhythm.",
        mobs=["sulphur_behemoth", "cinder_pyromancer"], hazard="sulphur_fumes", elevation=-1,
    )
    add(
        "or_fumarole_ridge", "Fumarole Spine", "sulphur_terrace",
        "A raised rib of volcanic rock threads safely above the boiling pools. Cult braziers mark the ridge line like orange stars.",
        mobs=["cinder_pyromancer", "ash_seraph"], elevation=0,
    )
    add(
        "or_acidic_basin", "The Vitriol Basin", "sulphur_terrace",
        "A steaming emerald pool hisses against its stone rim, dissolving fallen shards into white froth. Heavy footsteps circle the far bank.",
        mobs=["sulphur_behemoth", "vitrified_golem"], hazard="acid_mist", elevation=-1,
    )
    add(
        "or_geyser_crossing", "Geyser Crossing", "sulphur_terrace",
        "Stepping-stones hammered with iron rings span a trench of venting steam. Timing the blasts is the only way across unscalded.",
        mobs=["slag_warden"], hazard="steam_burst", elevation=-1,
    )
    add(
        "or_ash_terrace", "Terrace of Grey Ash", "sulphur_terrace",
        "Ankle-deep drifts of warm volcanic ash muffle every step along this wide shelf. Charred banners of a long-dead expedition jut from the drifts.",
        mobs=["ash_seraph"], elevation=-1,
    )
    add(
        "or_brimstone_vault", "The Brimstone Pocket", "sulphur_terrace",
        "A dead-end cavern lined with fist-sized sulphur crystals hums with trapped pressure. The heat here warps metal hilts in minutes.",
        mobs=["sulphur_behemoth", "slag_warden"], landmark="Brimstone Pocket", elevation=-1,
    )
    add(
        "or_forge_approach", "Slag-Paved Causeway", "sulphur_terrace",
        "Broad slabs of poured iron slag form a straight road toward massive bronze doors set into the cliff face. Distant hammer-blows shake the dust.",
        mobs=["slag_warden", "vitrified_golem"], elevation=-1,
    )

    # Region 4: The Vitrified Forge (8 rooms, elevation -2 to -1)
    add(
        "or_forge_gates", "Bronze Gates of the Vitrified Forge", "vitrified_forge",
        "Ten-metre bronze doors hang half-melted off their hinges, opening into a cavernous titan foundry. Rivers of molten slag glow inside stone sluices.",
        mobs=["slag_warden"], landmark="Vitrified Forge Gates", elevation=-1,
    )
    add(
        "or_slagwatch_ledge", "Slagwatch Safe Ledge", "vitrified_forge",
        "A recessed stone gallery behind a cooling-rune curtain offers clean air and steady footing. Pyre-Scholar Mira tends a frosted lantern and trades supplies.",
        safe_camp=True, landmark="Slagwatch Ledge", elevation=-1,
    )
    add(
        "or_bellows_hall", "Hall of the Iron Bellows", "vitrified_forge",
        "Colossal leather-and-bronze bellows still wheeze on counterweights, feeding oxygen to subterranean hearths. Sparks rain down from the rafters.",
        mobs=["slag_warden", "ash_seraph"], elevation=-2,
    )
    add(
        "or_quench_tanks", "The Obsidian Quench Tanks", "vitrified_forge",
        "Deep rectangular vats of boiling oil and black water hiss as white-hot chains dip into them automatically. Steam clouds obscure the far catwalk.",
        mobs=["vitrified_golem", "magma_wyrmling"], elevation=-2,
    )
    add(
        "or_sluice_walk", "Molten Sluice Catwalk", "vitrified_forge",
        "An iron grate walkway suspends you directly over glowing channels of liquid rock. Railings blister the palm if touched without gauntlets.",
        mobs=["ash_seraph", "slag_warden"], hazard="radiant_heat", elevation=-2,
    )
    add(
        "or_mold_gallery", "Gallery of Titan Molds", "vitrified_forge",
        "Enormous clay and iron casts for colossal blades and war-helmets line the hall. Half-finished constructs twitch inside cracked shells.",
        mobs=["obsidian_colossus"], elevation=-2,
    )
    add(
        "or_karak_anvil", "The Great Anvil of Karak", "vitrified_forge",
        "A block of meteoric iron as wide as a cottage dominates this domed chamber, ringed by roaring hearths. Forge-Lord Karak strikes the iron and sends shockwaves across the floor.",
        mobs=["forge_lord_karak"], landmark="Karak's Anvil", elevation=-2,
    )
    add(
        "or_ash_chute", "The Slag Drainage Chute", "vitrified_forge",
        "A steep, grooved ramp coated in cooled lava descends from the forge floor into the natural magma veins below.",
        mobs=["magma_wyrmling"], elevation=-2,
    )

    # Region 5: Magma Veins and Cinder Spires (7 rooms, elevation -3 to -2)
    add(
        "or_magma_tube_north", "Upper Magma Tube", "magma_veins",
        "A smooth cylindrical tunnel hollowed by ancient lava flows curves downward into glowing mist. Stalactites of black glass hang like teeth overhead.",
        mobs=["magma_wyrmling", "ash_seraph"], elevation=-3,
    )
    add(
        "or_cinder_spire_bridge", "Cinder Spire Span", "magma_veins",
        "A razor-backed ridge of basalt threads between twin lakes of slow-churning magma. Plumes of flame lick the edges of the path.",
        mobs=["obsidian_colossus"], hazard="radiant_heat", elevation=-3,
    )
    add(
        "or_chimney_shaft", "The Thermal Chimney", "magma_veins",
        "A vertical flue climbs straight through layered obsidian, lined with iron handholds hammered by forge-thralls. Hot updrafts tug at cloaks.",
        mobs=["ash_seraph"], elevation=-2,
    )
    add(
        "or_braided_vein_east", "Eastern Magma Vein", "magma_veins",
        "The lava tube splits around a pillar of fused quartz glowing amber from within. Armored predators lurk in the shadow behind the column.",
        mobs=["magma_wyrmling", "slag_warden"], elevation=-3,
    )
    add(
        "or_obsidian_vault", "The Sealed Obsidian Vault", "magma_veins",
        "A hidden dead-end chamber behind a shattered glass seal holds racks of ancient titan ingots and glowing runes of mastery.",
        mobs=["obsidian_colossus"], landmark="Obsidian Vault", elevation=-3,
    )
    add(
        "or_vein_confluence", "Confluence of Fire", "magma_veins",
        "Three molten channels converge into a single roaring cataract that plunges into the caldera floor. The roar drowns out speech.",
        mobs=["obsidian_colossus", "magma_wyrmling"], elevation=-3,
    )
    add(
        "or_caldera_descent", "The Glass-Tooth Descent", "magma_veins",
        "Steep switchbacks carved along the inner caldera wall drop toward a vast circular lake of fire.",
        mobs=["ash_seraph", "obsidian_colossus"], elevation=-3,
    )

    # Region 6: The Caldera Heart (5 rooms, elevation -4)
    add(
        "or_caldera_ring_west", "Western Caldera Causeway", "caldera_heart",
        "A curved jetty of rune-bolted basalt extends into the glowing caldera lake. Heat lightning snaps between tall obsidian pylons.",
        mobs=["obsidian_colossus"], hazard="radiant_heat", elevation=-4,
    )
    add(
        "or_pylon_sanctum", "Sanctum of the First Pylon", "caldera_heart",
        "A cracked containment monolith hums with strained wards, holding back a wall of liquid flame. Scorched sigils warn of the king ahead.",
        mobs=["ash_seraph", "magma_wyrmling"], landmark="First Pylon", elevation=-4,
    )
    add(
        "or_caldera_ring_east", "Eastern Caldera Causeway", "caldera_heart",
        "The eastern arc of the basalt ring overlooks bubbling lava falls and a distant throne of black glass. Ash hangs thick as fog.",
        mobs=["obsidian_colossus", "slag_warden"], hazard="radiant_heat", elevation=-4,
    )
    add(
        "or_crucible_antechamber", "Threshold of the Crucible", "caldera_heart",
        "Twin statues of kneeling flame-knights guard the final obsidian bridge. The air vibrates with a deep, rhythmic pulse like a beating heart.",
        mobs=["obsidian_colossus"], elevation=-4,
    )
    add(
        "or_caldera_crucible", "Ignis-Vael's Crucible", "caldera_heart",
        "A circular island of mirror-black obsidian floats atop a churning sea of magma, ringed by seven blazing spires. Ignis-Vael rises from his liquid throne in a crown of white fire.",
        mobs=["ignis_vael_caldera_king"], landmark="Ignis-Vael's Crucible", hazard="crucible_heat", elevation=-4,
    )

    # Connect all 44 rooms organically (strictly zero 2x2 cardinal squares)
    # Region 1: Basalt Rim
    _link(rooms, "or_rift_overlook", "east", "or_ashward_camp")
    _link(rooms, "or_rift_overlook", "southeast", "or_basalt_arch")
    _link(rooms, "or_basalt_arch", "northeast", "or_cinder_watch")
    _link(rooms, "or_basalt_arch", "down", "or_obsidian_steps")
    _link(rooms, "or_obsidian_steps", "southwest", "or_pumice_switchback")
    _link(rooms, "or_pumice_switchback", "west", "or_rim_reliquary")  # dead end
    _link(rooms, "or_pumice_switchback", "down", "or_glass_gate")

    # Region 2: Glass-Edge Canyons (diagonal loop + dead ends)
    _link(rooms, "or_glass_gate", "southeast", "or_mirror_corridor")
    _link(rooms, "or_mirror_corridor", "northeast", "or_prism_alcove")  # dead end
    _link(rooms, "or_mirror_corridor", "south", "or_razor_bend")
    _link(rooms, "or_razor_bend", "southwest", "or_echoing_chasm")
    _link(rooms, "or_echoing_chasm", "northwest", "or_obsidian_gallery")
    _link(rooms, "or_obsidian_gallery", "north", "or_glass_gate")  # organic loop
    _link(rooms, "or_echoing_chasm", "south", "or_shard_pit")
    _link(rooms, "or_shard_pit", "southeast", "or_scorch_archway")
    _link(rooms, "or_shard_pit", "west", "or_crystal_spire_foot")  # dead end
    _link(rooms, "or_scorch_archway", "east", "or_vent_threshold")

    # Region 3: Sulphur Vent Terrace
    _link(rooms, "or_vent_threshold", "southeast", "or_brimstone_flats")
    _link(rooms, "or_vent_threshold", "northeast", "or_fumarole_ridge")
    _link(rooms, "or_fumarole_ridge", "southeast", "or_ash_terrace")
    _link(rooms, "or_brimstone_flats", "south", "or_acidic_basin")
    _link(rooms, "or_acidic_basin", "east", "or_geyser_crossing")
    _link(rooms, "or_geyser_crossing", "northeast", "or_ash_terrace")  # organic loop
    _link(rooms, "or_acidic_basin", "southwest", "or_brimstone_vault")  # dead end
    _link(rooms, "or_ash_terrace", "south", "or_forge_approach")
    _link(rooms, "or_forge_approach", "in", "or_forge_gates")

    # Region 4: The Vitrified Forge
    _link(rooms, "or_forge_gates", "north", "or_slagwatch_ledge")  # safe camp
    _link(rooms, "or_forge_gates", "down", "or_bellows_hall")
    _link(rooms, "or_bellows_hall", "east", "or_quench_tanks")
    _link(rooms, "or_quench_tanks", "southeast", "or_sluice_walk")
    _link(rooms, "or_bellows_hall", "southwest", "or_mold_gallery")
    _link(rooms, "or_mold_gallery", "southeast", "or_karak_anvil")
    _link(rooms, "or_sluice_walk", "southwest", "or_karak_anvil")  # organic diamond loop
    _link(rooms, "or_karak_anvil", "south", "or_ash_chute")
    _link(rooms, "or_ash_chute", "down", "or_magma_tube_north")

    # Region 5: Magma Veins and Cinder Spires
    _link(rooms, "or_magma_tube_north", "west", "or_cinder_spire_bridge")
    _link(rooms, "or_magma_tube_north", "northeast", "or_chimney_shaft")
    _link(rooms, "or_chimney_shaft", "northwest", "or_forge_gates")  # vertical shortcut back to camp!
    _link(rooms, "or_magma_tube_north", "southeast", "or_braided_vein_east")
    _link(rooms, "or_braided_vein_east", "east", "or_obsidian_vault")  # dead end
    _link(rooms, "or_cinder_spire_bridge", "southeast", "or_vein_confluence")
    _link(rooms, "or_braided_vein_east", "southwest", "or_vein_confluence")  # loop
    _link(rooms, "or_vein_confluence", "south", "or_caldera_descent")
    _link(rooms, "or_caldera_descent", "down", "or_caldera_ring_west")

    # Region 6: The Caldera Heart
    _link(rooms, "or_caldera_ring_west", "southeast", "or_pylon_sanctum")
    _link(rooms, "or_pylon_sanctum", "east", "or_crucible_antechamber")
    _link(rooms, "or_caldera_ring_west", "northeast", "or_caldera_ring_east")
    _link(rooms, "or_caldera_ring_east", "southeast", "or_crucible_antechamber")
    _link(rooms, "or_crucible_antechamber", "south", "or_caldera_crucible")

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


def on_rift_monster_round(char, target, rng=None) -> list[str]:
    """Run Obsidian Rift stolen endgame mechanics for one combat round."""
    r = rng or random
    mechs = list(getattr(target.db, "mechanics", None) or [])
    if not mechs or int(getattr(char.db, "hp", 0) or 0) <= 0:
        return []
    lines: list[str] = []
    name = getattr(target.db, "short_name", None) or target.key
    rounds = int(getattr(target.ndb, "rift_rounds", 0) or 0) + 1
    target.ndb.rift_rounds = rounds
    hp = int(getattr(target.db, "hp", 1) or 1)
    max_hp = max(1, int(getattr(target.db, "max_hp", hp) or hp))

    if "phase_shift" in mechs and hp * 2 <= max_hp and not getattr(target.ndb, "rift_phase2", False):
        target.ndb.rift_phase2 = True
        lines.append(f"|r[Phase Shift]|n {name} cracks open in molten fury, entering Phase 2!")

    if "elemental_vuln_rotation" in mechs and rounds % 3 == 0:
        cycle = ["cold", "lightning", "holy", "acid"]
        new_vuln = cycle[(rounds // 3) % len(cycle)]
        target.db.vulnerabilities = [new_vuln]
        lines.append(f"|Y[Vulnerability Shift]|n {name}'s obsidian core shifts. Witch probe reveals weakness to {new_vuln}!")

    if "telegraphed_aoe" in mechs and rounds % 4 == 0:
        warded = bool(getattr(char.ndb, "abjurer_ward_active", False))
        dmg = r.randint(180, 260) if warded else r.randint(520, 760)
        char.db.hp = max(0, int(char.db.hp or 0) - dmg)
        note = "Abjurer ward absorbs most of the blast" if warded else "Unwarded magma wave scorches the room"
        lines.append(f"|r[Caldera Eruption]|n {note} for {dmg} fire damage!")

    if "tank_buster_cleave" in mechs and r.random() < 0.25:
        dmg = r.randint(360, 520)
        char.db.hp = max(0, int(char.db.hp or 0) - dmg)
        lines.append(f"|r[Slag Cleave]|n {name} delivers a brutal tank-buster strike for {dmg} damage!")

    if "reflect_aura" in mechs and rounds % 5 == 0:
        target.ndb.reflect_aura_active = True
        lines.append(f"|c[Mirror Facets]|n {name} raises a volcanic glass reflect aura for one round!")

    if "enrage_timer" in mechs and rounds >= 15:
        lines.append(f"|R[Crucible Enrage]|n {name} overheats past critical mass, doubling all strike damage!")

    return lines


def grant_quest_completion(char, quest_id: str) -> dict[str, Any]:
    """Award XP, gold, and Task Points for completing an Obsidian Rift quest."""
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


def ensure_obsidian_rift_area(spawn_mobs: bool = True) -> dict[str, Any]:
    """Idempotently build or update all 44 rooms, exits, and monsters for The Obsidian Rift."""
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
