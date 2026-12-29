"""
Full Wildchild / Islands of Myth guild tree, Snoop Necromancer mechanics,
mastery-to-ability math, cross-skill synergies, reboot-bound conjured gear,
and NPC Guild Master fallback vs. player service pricing for HOLM.

Pure Python (zero Evennia imports). Built strictly from local offline archives
under /workspace/reddragon/reference/ and existing HOLM world modules.
Never connects to any external server.
"""

from __future__ import annotations

from typing import Any


# ======================================================================
# 1. Helper builders for concise, validated definitions
# ======================================================================

def _guild(
    name: str,
    tier: int,
    alpha_root: str,
    holm_name: str,
    holm_order: str,
    parent: str | None = None,
    prereq: str = "None",
    max_level: int = 20,
    skills: list[str] | None = None,
    spells: list[str] | None = None,
    masteries: list[str] | None = None,
    guild_item: str = "",
    ranks: list[str] | None = None,
    freestanding: bool = False,
    exclusive_with: list[str] | None = None,
    notes: str = "",
) -> dict[str, Any]:
    return {
        "name": name,
        "tier": tier,
        "alpha_root": alpha_root,
        "holm_name": holm_name,
        "holm_order": holm_order,
        "parent": parent,
        "prereq": prereq,
        "max_level": max_level,
        "skills": list(skills or []),
        "spells": list(spells or []),
        "masteries": list(masteries or []),
        "guild_item": guild_item,
        "ranks": list(ranks or []),
        "freestanding": freestanding,
        "exclusive_with": list(exclusive_with or []),
        "notes": notes,
    }


def _skill(
    name: str,
    guild: str,
    base_power: float = 30.0,
    ep_cost: int = 10,
    cast_rounds: int = 1,
    duration_rounds: int = 0,
    damage_type: str = "physical",
    is_mastery: bool = False,
    reboot_bound: bool = False,
    desc: str = "",
) -> dict[str, Any]:
    return {
        "name": name,
        "kind": "skill",
        "guild": guild,
        "base_power": float(base_power),
        "mana_cost": 0,
        "ep_cost": int(ep_cost),
        "cast_rounds": int(cast_rounds),
        "duration_rounds": int(duration_rounds),
        "damage_type": damage_type,
        "is_mastery": is_mastery,
        "reboot_bound": reboot_bound,
        "base_crit_chance": 0.05,
        "base_misfire_chance": 0.02 if not is_mastery else 0.0,
        "desc": desc or f"{name} ({guild} skill).",
    }


def _spell(
    name: str,
    guild: str,
    base_power: float = 40.0,
    mana_cost: int = 20,
    cast_rounds: int = 2,
    duration_rounds: int = 0,
    damage_type: str = "magical",
    reboot_bound: bool = False,
    desc: str = "",
) -> dict[str, Any]:
    return {
        "name": name,
        "kind": "spell",
        "guild": guild,
        "base_power": float(base_power),
        "mana_cost": int(mana_cost),
        "ep_cost": 0,
        "cast_rounds": int(cast_rounds),
        "duration_rounds": int(duration_rounds),
        "damage_type": damage_type,
        "is_mastery": False,
        "reboot_bound": reboot_bound,
        "base_crit_chance": 0.05,
        "base_misfire_chance": 0.12,
        "desc": desc or f"{name} ({guild} spell).",
    }


# ======================================================================
# 2. Full Wildchild Guild Tree (15 Alpha Trees + 11 Freestanding Guilds)
# ======================================================================

WILDCHILD_GUILDS: dict[str, dict[str, Any]] = {
    # ------------------------------------------------------------------
    # 1. WARRIOR (HOLM: Ironbound, Order of Steel)
    # ------------------------------------------------------------------
    "warrior": _guild(
        "Warrior", 1, "warrior", "Ironbound", "Order of Steel",
        parent=None, prereq="None", max_level=20,
        skills=["attack", "parry", "dodge", "kick", "punch", "strike", "weaponmaster"],
        masteries=["weaponmaster"],
        guild_item="warrior battle emblem",
        ranks=["Recruit", "Footman", "Man-at-Arms", "Veteran", "Blademaster", "Warlord", "Grand Champion"],
        notes="Heavily armored frontline fighters who master blades, shields, and battlefield stances.",
    ),
    "berserker": _guild(
        "Berserker", 2, "warrior", "Bloodreaver", "Order of Steel",
        parent="warrior", prereq="20 levels in Warrior", max_level=15,
        skills=["cry_of_the_berserker", "resist_pain", "bladed_fury", "mastery_of_rage"],
        masteries=["mastery_of_rage"],
    ),
    "defender_of_the_crown": _guild(
        "Defender of the Crown", 2, "warrior", "Bulwark of the Crown", "Order of Steel",
        parent="warrior", prereq="20 levels in Warrior", max_level=15,
        skills=["shield_wall", "iron_stance", "biofeedback", "mastery_of_defense"],
        masteries=["mastery_of_defense"],
    ),
    "knight": _guild(
        "Knight", 2, "warrior", "Oathknight", "Order of Steel",
        parent="warrior", prereq="20 levels in Warrior", max_level=15,
        skills=["charge", "impale", "singing_blade", "mastery_of_arms"],
        masteries=["mastery_of_arms"],
    ),
    "barbarian": _guild(
        "Barbarian", 3, "warrior", "Wildlander", "Order of Steel",
        parent="berserker", prereq="10 levels in Berserker and 10 in Defender of the Crown or Knight", max_level=15,
        skills=["cleave", "sunder_blow", "cry_of_the_berserker"],
        masteries=["mastery_of_rage"],
    ),
    "blade_dancer": _guild(
        "Blade Dancer", 3, "warrior", "Steel Dancer", "Order of Steel",
        parent="knight", prereq="10 levels in Knight and 10 in Berserker or Defender of the Crown", max_level=15,
        skills=["blade_dance", "singing_blade", "unbalancing_blow"],
        masteries=["mastery_of_arms"],
    ),
    "flogger": _guild(
        "Flogger", 3, "warrior", "Lashwarden", "Order of Steel",
        parent="berserker", prereq="10 levels in Berserker and 10 in Defender of the Crown or Knight", max_level=15,
        skills=["unbalancing_blow", "bladed_fury"],
        masteries=["mastery_of_rage"],
    ),
    "shield_master": _guild(
        "Shield Master", 3, "warrior", "Aegis Master", "Order of Steel",
        parent="defender_of_the_crown", prereq="10 levels in Defender of the Crown and 10 in Berserker or Knight", max_level=15,
        skills=["shield_wall", "biofeedback", "iron_stance"],
        masteries=["mastery_of_defense"],
    ),
    "thruster": _guild(
        "Thruster", 3, "warrior", "Spearbreaker", "Order of Steel",
        parent="knight", prereq="10 levels in Knight and 10 in Berserker or Defender of the Crown", max_level=15,
        skills=["impale", "deathblow"],
        masteries=["mastery_of_arms"],
    ),
    "champion_of_the_crown": _guild(
        "Champion of the Crown", 4, "warrior", "Crown Sovereign", "Order of Steel",
        parent="knight", prereq="10 levels in any 3 of 5 Warrior bravo guilds", max_level=15,
        skills=["deathblow", "blade_dance", "shield_wall", "weaponmaster"],
        masteries=["weaponmaster", "mastery_of_arms"],
    ),

    # ------------------------------------------------------------------
    # 2. MARTIAL ARTIST (HOLM: Ashen Fist, Order of Steel)
    # ------------------------------------------------------------------
    "martial_artist": _guild(
        "Martial Artist", 1, "martial_artist", "Ashen Fist", "Order of Steel",
        parent=None, prereq="None", max_level=20,
        skills=["unarmed_strike", "focus_chi", "resist_pain", "style_preference", "fists_of_fury"],
        masteries=["fists_of_fury"],
        guild_item="ashen sash",
        ranks=["White Belt", "Novice", "Disciple", "Adept", "Sensei", "Master", "Grandmaster"],
    ),
    "dragonfist_fighter": _guild(
        "Dragonfist Fighter", 2, "martial_artist", "Wyrmfist Disciple", "Order of Steel",
        parent="martial_artist", prereq="20 levels in Martial Artist", max_level=15,
        skills=["dragonfist", "iron_palm", "fists_of_elements"],
        masteries=["dragonfist"],
    ),
    "mystic_warriors": _guild(
        "Mystic Warriors", 2, "martial_artist", "Stillwater Mystic", "Order of Steel",
        parent="martial_artist", prereq="20 levels in Martial Artist", max_level=15,
        skills=["chi_of_yin", "inner_calm", "split_essence", "mastery_of_chi"],
        masteries=["mastery_of_chi"],
    ),
    "crane_master": _guild(
        "Crane Master", 3, "martial_artist", "Crane Sage", "Order of Steel",
        parent="dragonfist_fighter", prereq="10 levels in Dragonfist Fighter", max_level=10,
        skills=["nature_of_the_beast", "fists_of_fury"],
        masteries=["fists_of_fury"],
    ),
    "snake_master": _guild(
        "Snake Master", 3, "martial_artist", "Viper Sage", "Order of Steel",
        parent="dragonfist_fighter", prereq="10 levels in Dragonfist Fighter", max_level=10,
        skills=["iron_palm", "split_essence"],
        masteries=["dragonfist"],
    ),
    "tiger_master": _guild(
        "Tiger Master", 3, "martial_artist", "Tiger Sage", "Order of Steel",
        parent="dragonfist_fighter", prereq="10 levels in Dragonfist Fighter", max_level=10,
        skills=["tiger_claw", "fists_of_elements"],
        masteries=["dragonfist"],
    ),
    "toad_master": _guild(
        "Toad Master", 3, "martial_artist", "Toad Sage", "Order of Steel",
        parent="dragonfist_fighter", prereq="10 levels in Dragonfist Fighter", max_level=10,
        skills=["toad_leg_power", "resist_pain"],
        masteries=["fists_of_fury"],
    ),
    "order_of_the_crescent_moon": _guild(
        "Order of the Crescent Moon", 3, "martial_artist", "Crescent Moon Initiate", "Order of Steel",
        parent="mystic_warriors", prereq="10 levels in Mystic Warriors", max_level=10,
        skills=["chi_of_yin", "fists_of_legend"],
        masteries=["mastery_of_chi"],
    ),
    "dragon_master": _guild(
        "Dragon Master", 4, "martial_artist", "Wyrm Sovereign", "Order of Steel",
        parent="dragonfist_fighter", prereq="10 levels in Crane, Snake, Tiger, and Toad Masters plus Mystic Warriors", max_level=15,
        skills=["dragon_possession", "fists_of_legend", "dragonfist"],
        masteries=["dragonfist", "mastery_of_chi"],
    ),

    # ------------------------------------------------------------------
    # 3. WOODSMAN (HOLM: Sylvan Warden, Order of Steel)
    # ------------------------------------------------------------------
    "woodsman": _guild(
        "Woodsman", 1, "woodsman", "Sylvan Warden", "Order of Steel",
        parent=None, prereq="None", max_level=20,
        skills=["pathfinding", "build_campfire", "find_herbs", "natural_weapon_lore"],
        spells=["magical_growth"],
        masteries=["natural_weapon_lore"],
        guild_item="sylvan cloak",
    ),
    "woodsman_animal_tamer": _guild(
        "Animal Tamer (Woodsman)", 2, "woodsman", "Beast Speaker", "Order of Steel",
        parent="woodsman", prereq="20 levels in Woodsman", max_level=15,
        spells=["call_for_wolf", "call_for_falcon", "call_for_bear"],
        skills=["mastery_of_beasts"],
        masteries=["mastery_of_beasts"],
    ),
    "woodsman_herbalist": _guild(
        "Herbalist (Woodsman)", 2, "woodsman", "Root Herbalist", "Order of Steel",
        parent="woodsman", prereq="20 levels in Woodsman", max_level=15,
        skills=["herb_gathering", "find_herbs"],
        spells=["willow_roots"],
        masteries=["lore_of_herbs"],
    ),
    "sylvan_guard": _guild(
        "Sylvan Guard", 2, "woodsman", "Bough Guard", "Order of Steel",
        parent="woodsman", prereq="20 levels in Woodsman", max_level=15,
        skills=["drumming_limbs", "natural_weapon_lore"],
        spells=["infuse_fire_power", "infuse_lightning_power"],
        masteries=["natural_weapon_lore"],
    ),
    "sylvan_ward": _guild(
        "Sylvan Ward", 2, "woodsman", "Glade Ward", "Order of Steel",
        parent="woodsman", prereq="20 levels in Woodsman", max_level=15,
        skills=["inner_walls"],
        spells=["magical_growth", "willow_roots"],
        masteries=["natural_weapon_lore"],
    ),
    "sylvan_protector": _guild(
        "Sylvan Protector", 3, "woodsman", "Grove Protector", "Order of Steel",
        parent="sylvan_ward", prereq="10 levels in Herbalist and 10 levels in Sylvan Ward", max_level=15,
        skills=["inner_walls"],
        spells=["willow_roots", "magical_growth"],
        masteries=["lore_of_herbs"],
    ),
    "sylvan_scout": _guild(
        "Sylvan Scout", 3, "woodsman", "Canopy Scout", "Order of Steel",
        parent="sylvan_guard", prereq="10 levels in Animal Tamer and 10 levels in Sylvan Guard", max_level=15,
        skills=["pathfinding", "drumming_limbs"],
        spells=["call_for_eagle"],
        masteries=["natural_weapon_lore"],
    ),
    "woodsman_animal_trainer": _guild(
        "Animal Trainer (Woodsman)", 3, "woodsman", "Pack Trainer", "Order of Steel",
        parent="woodsman_animal_tamer", prereq="10 levels in Animal Tamer and 10 levels in Herbalist", max_level=15,
        skills=["mastery_of_beasts"],
        spells=["call_for_bear", "call_for_eagle"],
        masteries=["mastery_of_beasts"],
    ),
    "sylvan_woodlord": _guild(
        "Sylvan Woodlord", 4, "woodsman", "Timber Sovereign", "Order of Steel",
        parent="sylvan_protector", prereq="10 levels in Sylvan Protector and 10 levels in Sylvan Scout", max_level=15,
        skills=["drumming_limbs", "natural_weapon_lore"],
        spells=["infuse_fire_power", "infuse_lightning_power", "call_for_dryad"],
        masteries=["natural_weapon_lore", "mastery_of_beasts"],
    ),

    # ------------------------------------------------------------------
    # 4. ELEMENTAL (HOLM: Stormbinder, Order of Matter) - INCLUDES LAVA MAGE
    # ------------------------------------------------------------------
    "elemental": _guild(
        "Elemental", 1, "elemental", "Stormbinder", "Order of Matter",
        parent=None, prereq="None", max_level=20,
        skills=["quick_chant", "mastery_of_elements", "control_elemental_energy"],
        spells=["fireball", "chain_elemental_bolts", "mind_sponge"],
        masteries=["quick_chant", "mastery_of_elements"],
        guild_item="ring of the elements",
        ranks=["Apprentice Elemental Mage", "Student of Elemental Lore", "Elemental Mage", "Senior Elemental Mage", "Master Elemental Mage", "Arch-Elementalist", "Lord of Elements"],
    ),
    "air_mage": _guild(
        "Air Mage", 2, "elemental", "Gale Shaper", "Order of Matter",
        parent="elemental", prereq="20 levels in Elemental", max_level=15,
        skills=["mastery_of_air"],
        spells=["air_shield", "body_of_air", "call_for_storm"],
        masteries=["mastery_of_air"],
    ),
    "earth_mage": _guild(
        "Earth Mage", 2, "elemental", "Stone Shaper", "Order of Matter",
        parent="elemental", prereq="20 levels in Elemental", max_level=15,
        skills=["mastery_of_earth"],
        spells=["earthstaff", "earth_quake"],
        masteries=["mastery_of_earth"],
    ),
    "fire_mage": _guild(
        "Fire Mage", 2, "elemental", "Cinder Shaper", "Order of Matter",
        parent="elemental", prereq="20 levels in Elemental", max_level=15,
        skills=["mastery_of_fire"],
        spells=["flame_blade", "armor_of_flame", "fireball"],
        masteries=["mastery_of_fire"],
    ),
    "water_mage": _guild(
        "Water Mage", 2, "elemental", "Tide Shaper", "Order of Matter",
        parent="elemental", prereq="20 levels in Elemental", max_level=15,
        skills=["mastery_of_water"],
        spells=["ice_pick", "body_of_water"],
        masteries=["mastery_of_water"],
    ),
    "lava_mage": _guild(
        "Lava Mage", 3, "elemental", "Magma Shaper", "Order of Matter",
        parent="fire_mage", prereq="10 levels in Earth Mage and 10 levels in Fire Mage", max_level=15,
        skills=["mold_lava", "mastery_of_lava"],
        spells=["eruption", "magma_boulder"],
        masteries=["mastery_of_lava"],
        notes="Mold Lava creates high-stat volcanic equipment that lasts only for the current reboot and turns to ash on the next Three-Moon Submersion reboot. Usable in Mist Form.",
    ),
    "mist_mage": _guild(
        "Mist Mage", 3, "elemental", "Vapor Shaper", "Order of Matter",
        parent="water_mage", prereq="10 levels in Air Mage and 10 levels in Water Mage", max_level=15,
        skills=["mastery_of_elements"],
        spells=["mist_form", "black_mist", "blue_mist", "green_mist"],
        masteries=["mastery_of_elements"],
        notes="Mist Form scales with Body of Air and Body of Water rather than air/water mastery; Black Mist lingers for multiple rounds.",
    ),
    "nether_mage": _guild(
        "Nether Mage", 4, "elemental", "Void Shaper", "Order of Matter",
        parent="lava_mage", prereq="10 levels in Lava Mage and 10 levels in Mist Mage", max_level=15,
        skills=["mastery_of_elements", "mastery_of_lava"],
        spells=["body_of_nether", "chain_elemental_bolts", "eruption"],
        masteries=["mastery_of_elements", "mastery_of_lava"],
        notes="Dying in Nether Form drains nether energy into the Elemental Ring for recovery into a new nether body.",
    ),

    # ------------------------------------------------------------------
    # 5. DRUID (HOLM: Grovekeeper, Order of Matter)
    # ------------------------------------------------------------------
    "druid": _guild(
        "Druid", 1, "druid", "Grovekeeper", "Order of Matter",
        parent=None, prereq="None", max_level=20,
        skills=["quick_chant", "herb_gathering", "find_herbs", "lore_of_the_soil_shaman", "crystal_efficiency"],
        spells=["gaian_touch", "regrowth"],
        masteries=["quick_chant", "lore_of_the_soil_shaman", "crystal_efficiency"],
        guild_item="druidic staff",
        ranks=["Novice", "Initiate of Gaia", "Affiliate of Gaia", "Druid of Gaia", "Priest of Gaia", "Master Druid", "Druid Lord"],
    ),
    "druid_animal_tamer": _guild(
        "Animal Tamer (Druid)", 2, "druid", "Wild Tamer", "Order of Matter",
        parent="druid", prereq="20 levels in Druid", max_level=15,
        skills=["mastery_of_beasts"],
        spells=["call_for_wolf", "call_for_falcon", "call_for_bear", "call_for_eagle"],
        masteries=["mastery_of_beasts"],
    ),
    "druid_herbalist": _guild(
        "Herbalist (Druid)", 2, "druid", "Gaian Herbalist", "Order of Matter",
        parent="druid", prereq="20 levels in Druid", max_level=15,
        skills=["herb_gathering", "find_herbs", "lore_of_herbs"],
        spells=["regrowth"],
        masteries=["lore_of_herbs"],
    ),
    "weather_watcher": _guild(
        "Weather Watcher", 2, "druid", "Storm Caller", "Order of Matter",
        parent="druid", prereq="20 levels in Druid", max_level=15,
        skills=["quick_chant"],
        spells=["call_clouds", "purifying_drizzle", "call_for_storm"],
        masteries=["quick_chant"],
    ),
    "adept_of_the_stones": _guild(
        "Adept of the Stones", 3, "druid", "Stone Adept", "Order of Matter",
        parent="weather_watcher", prereq="10 levels in Animal Tamer and 10 levels in Weather Watcher", max_level=15,
        skills=["crystal_efficiency"],
        spells=["gem_blast", "gem_flash", "merge_power_crystals", "drain_power_crystal"],
        masteries=["crystal_efficiency"],
        notes="Uses a focus crystal charged by merged power crystals (up to shining purple) to cast dual-damage Gem Blast.",
    ),
    "shaman_of_soil": _guild(
        "Shaman of Soil", 3, "druid", "Soil Shaman", "Order of Matter",
        parent="druid_herbalist", prereq="10 levels in Animal Tamer and 10 levels in Herbalist", max_level=15,
        skills=["lore_of_the_soil_shaman"],
        spells=["drain_soil_energy", "call_for_dryad"],
        masteries=["lore_of_the_soil_shaman"],
    ),
    "chanter_of_deep_earth": _guild(
        "Chanter of Deep Earth", 4, "druid", "Deep Earth Chanter", "Order of Matter",
        parent="adept_of_the_stones", prereq="10 levels in Adept of the Stones and 10 levels in Shaman of Soil", max_level=15,
        skills=["crystal_efficiency", "lore_of_the_soil_shaman"],
        spells=["gem_blast", "call_for_dryad", "purifying_drizzle"],
        masteries=["crystal_efficiency", "lore_of_the_soil_shaman"],
    ),

    # ------------------------------------------------------------------
    # 6. SHAPESHIFTER (HOLM: Shapeshifter, Order of Matter)
    # ------------------------------------------------------------------
    "shapeshifter": _guild(
        "Shapeshifter", 1, "shapeshifter", "Shapeshifter", "Order of Matter",
        parent=None, prereq="None", max_level=20,
        skills=["shape_shift", "bite_attack", "claw_attack", "reverse_transformation", "avian_lore", "canine_lore", "feline_lore", "ursine_lore"],
        masteries=["avian_lore", "canine_lore", "feline_lore", "ursine_lore"],
        guild_item="totem clasp",
    ),
    "shifter_animal_tamer": _guild(
        "Animal Tamer (Shapeshifter)", 2, "shapeshifter", "Pack Binder", "Order of Matter",
        parent="shapeshifter", prereq="20 levels in Shapeshifter", max_level=15,
        skills=["mastery_of_beasts"],
        spells=["call_for_wolf", "call_for_falcon", "call_for_bear"],
        masteries=["mastery_of_beasts"],
    ),
    "bestial_seccedaneum": _guild(
        "Bestial Seccedaneum", 2, "shapeshifter", "Feral Aspect", "Order of Matter",
        parent="shapeshifter", prereq="20 levels in Shapeshifter", max_level=15,
        skills=["shape_shift", "canine_lore", "feline_lore"],
        masteries=["canine_lore", "feline_lore"],
    ),
    "savager": _guild(
        "Savager", 2, "shapeshifter", "Fang Reaver", "Order of Matter",
        parent="shapeshifter", prereq="20 levels in Shapeshifter", max_level=15,
        skills=["bite_attack", "claw_attack", "ursine_lore"],
        masteries=["ursine_lore"],
    ),
    "animal_healer": _guild(
        "Animal Healer", 3, "shapeshifter", "Kin Mender", "Order of Matter",
        parent="shifter_animal_tamer", prereq="10 levels in Animal Tamer and Bestial Seccedaneum", max_level=15,
        skills=["herb_gathering"],
        spells=["regrowth"],
        masteries=["mastery_of_beasts"],
    ),
    "shifter_animal_trainer": _guild(
        "Animal Trainer (Shapeshifter)", 3, "shapeshifter", "Alpha Trainer", "Order of Matter",
        parent="shifter_animal_tamer", prereq="10 levels in Animal Tamer and 10 in Bestial Seccedaneum or Savager", max_level=15,
        skills=["mastery_of_beasts"],
        spells=["call_for_eagle", "call_for_bear"],
        masteries=["mastery_of_beasts"],
    ),
    "beast_lord": _guild(
        "Beast Lord", 3, "shapeshifter", "Prime Beast", "Order of Matter",
        parent="savager", prereq="10 levels in Bestial Seccedaneum and 10 levels in Savager", max_level=15,
        skills=["shape_shift", "bite_attack", "claw_attack", "ursine_lore", "avian_lore"],
        masteries=["ursine_lore", "avian_lore"],
    ),
    "dragon_lord": _guild(
        "Dragon Lord", 4, "shapeshifter", "Wyrmshifter", "Order of Matter",
        parent="beast_lord", prereq="10 levels in Animal Healer, Animal Trainer, and Beast Lord", max_level=15,
        skills=["draconian_lore", "shape_shift"],
        spells=["caustic_cyclone"],
        masteries=["draconian_lore"],
    ),

    # ------------------------------------------------------------------
    # 7. EVOKER (HOLM: Arcane Evoker, Order of the Void)
    # ------------------------------------------------------------------
    "evoker": _guild(
        "Evoker", 1, "evoker", "Arcane Evoker", "Order of the Void",
        parent=None, prereq="None", max_level=20,
        skills=["mastery_of_evocation", "quick_chant", "channel_energy"],
        spells=["breath_of_magic", "condition_orbit"],
        masteries=["mastery_of_evocation", "quick_chant"],
        guild_item="prismatic amulet",
        ranks=["Initiate Evoker", "Apprentice Evoker", "Evoker", "Senior Evoker", "Master Evoker", "Arch-Evoker", "Grandmaster of Evocation"],
    ),
    "evoker_of_elements": _guild(
        "Evoker of Elements", 2, "evoker", "Conduit of Elements", "Order of the Void",
        parent="evoker", prereq="20 levels in Evoker", max_level=15,
        skills=["mastery_of_evocation"],
        spells=["cone_of_cold", "electrocution"],
        masteries=["mastery_of_evocation"],
    ),
    "evoker_of_ether": _guild(
        "Evoker of Ether", 2, "evoker", "Conduit of Aether", "Order of the Void",
        parent="evoker", prereq="20 levels in Evoker", max_level=15,
        skills=["channel_energy"],
        spells=["breath_of_magic", "force_lance"],
        masteries=["mastery_of_evocation"],
    ),
    "evoker_of_acid": _guild(
        "Evoker of Acid", 3, "evoker", "Aspect of Acid", "Order of the Void",
        parent="evoker_of_elements", prereq="10 in Evoker of Elements and 10 in Evoker of Ether", max_level=10,
        skills=["acid_focus"],
        spells=["acidic_spray", "corrosive_cloud"],
        masteries=["mastery_of_evocation"],
    ),
    "evoker_of_flames": _guild(
        "Evoker of Flames", 3, "evoker", "Aspect of Flame", "Order of the Void",
        parent="evoker_of_elements", prereq="10 in Evoker of Elements and 10 in Evoker of Ether", max_level=10,
        skills=["mastery_of_fire"],
        spells=["fireball", "prismatic_bolt"],
        masteries=["mastery_of_evocation"],
    ),
    "evoker_of_force": _guild(
        "Evoker of Force", 3, "evoker", "Aspect of Force", "Order of the Void",
        parent="evoker_of_ether", prereq="10 in Evoker of Elements and 10 in Evoker of Ether", max_level=10,
        skills=["mastery_of_evocation"],
        spells=["force_lance"],
        masteries=["mastery_of_evocation"],
    ),
    "evoker_of_ice": _guild(
        "Evoker of Ice", 3, "evoker", "Aspect of Frost", "Order of the Void",
        parent="evoker_of_elements", prereq="10 in Evoker of Elements and 10 in Evoker of Ether", max_level=10,
        skills=["cold_focus"],
        spells=["cone_of_cold"],
        masteries=["mastery_of_evocation"],
    ),
    "evoker_of_lightning": _guild(
        "Evoker of Lightning", 3, "evoker", "Aspect of Storm", "Order of the Void",
        parent="evoker_of_elements", prereq="10 in Evoker of Elements and 10 in Evoker of Ether", max_level=10,
        skills=["electric_focus"],
        spells=["electrocution"],
        masteries=["mastery_of_evocation"],
    ),
    "evoker_of_magic": _guild(
        "Evoker of Magic", 3, "evoker", "Aspect of Pure Arcana", "Order of the Void",
        parent="evoker_of_ether", prereq="10 in Evoker of Elements and 10 in Evoker of Ether", max_level=10,
        skills=["mastery_of_evocation"],
        spells=["breath_of_magic", "prismatic_bolt"],
        masteries=["mastery_of_evocation"],
    ),
    "evoker_of_poison": _guild(
        "Evoker of Poison", 3, "evoker", "Aspect of Venom", "Order of the Void",
        parent="evoker_of_elements", prereq="10 in Evoker of Elements and 10 in Evoker of Ether", max_level=10,
        skills=["mastery_of_poisons"],
        spells=["corrosive_cloud"],
        masteries=["mastery_of_evocation"],
    ),
    "evoker_of_vacuum": _guild(
        "Evoker of Vacuum", 3, "evoker", "Aspect of Vacuum", "Order of the Void",
        parent="evoker_of_ether", prereq="10 in Evoker of Elements and 10 in Evoker of Ether", max_level=10,
        skills=["asphyxiation_focus"],
        spells=["vacuum_implosion"],
        masteries=["mastery_of_evocation"],
    ),
    "sorcerer": _guild(
        "Sorcerer", 4, "evoker", "Arch-Sorcerer", "Order of the Void",
        parent="evoker_of_magic", prereq="5 levels in 3 to all 8 Evoker bravo guilds", max_level=15,
        skills=["mastery_of_evocation", "channel_energy"],
        spells=["prismatic_bolt", "aether_surge", "vacuum_implosion"],
        masteries=["mastery_of_evocation"],
    ),

    # ------------------------------------------------------------------
    # 8. COSMOLOGIST (HOLM Original Alpha Guild, Order of the Void)
    # ------------------------------------------------------------------
    "cosmologist": _guild(
        "Cosmologist", 1, "cosmologist", "Cosmologist", "Order of the Void",
        parent=None, prereq="None", max_level=20,
        skills=["mastery_of_cosmology", "quick_chant"],
        spells=["starlight_bolt", "moon_scrying"],
        masteries=["mastery_of_cosmology", "quick_chant"],
        guild_item="astrolabe pendant",
    ),
    "crimson_moon_path": _guild(
        "Path of the Crimson Moon", 2, "cosmologist", "Path of the Crimson Moon", "Order of the Void",
        parent="cosmologist", prereq="10 levels in Cosmologist", max_level=10,
        skills=["mastery_of_cosmology"],
        spells=["crimson_tide"],
        masteries=["mastery_of_cosmology"],
    ),
    "silver_moon_path": _guild(
        "Path of the Silver Moon", 2, "cosmologist", "Path of the Silver Moon", "Order of the Void",
        parent="cosmologist", prereq="10 levels in Cosmologist", max_level=10,
        skills=["mastery_of_cosmology"],
        spells=["silver_ward", "moon_scrying"],
        masteries=["mastery_of_cosmology"],
    ),
    "umbral_moon_path": _guild(
        "Path of the Umbral Moon", 2, "cosmologist", "Path of the Umbral Moon", "Order of the Void",
        parent="cosmologist", prereq="10 levels in Cosmologist", max_level=10,
        skills=["mastery_of_cosmology"],
        spells=["umbral_eclipse"],
        masteries=["mastery_of_cosmology"],
    ),
    "triple_conjunction_master": _guild(
        "Triple Conjunction Master", 4, "cosmologist", "Triple Conjunction Master", "Order of the Void",
        parent="cosmologist", prereq="10 levels in all three Moon Paths", max_level=15,
        skills=["mastery_of_cosmology"],
        spells=["starfall", "umbral_eclipse", "crimson_tide"],
        masteries=["mastery_of_cosmology"],
    ),

    # ------------------------------------------------------------------
    # 9. ABJURER (HOLM: Aegisweaver, Order of the Protectors)
    # ------------------------------------------------------------------
    "abjurer": _guild(
        "Abjurer", 1, "abjurer", "Aegisweaver", "Order of the Protectors",
        parent=None, prereq="None", max_level=20,
        skills=["enhance_abjuration", "lengthen_abjuration", "strengthen_abjuration"],
        spells=["warding_veil", "runic_shield"],
        masteries=["enhance_abjuration", "lengthen_abjuration", "strengthen_abjuration"],
        guild_item="mystical shield",
        ranks=["Novice Abjurer", "Apprentice Abjurer", "Abjurer Trainee", "Adept Abjurer", "Expert Abjurer", "Master Abjurer", "Grand Abjurer"],
    ),
    "prism_warden": _guild(
        "Prism Warden", 2, "abjurer", "Prism Warden", "Order of the Protectors",
        parent="abjurer", prereq="20 levels in Abjurer", max_level=15,
        skills=["enhance_abjuration"],
        spells=["mirror_barrier"],
        masteries=["enhance_abjuration"],
    ),
    "conduit_master": _guild(
        "Conduit Master", 2, "abjurer", "Conduit Master", "Order of the Protectors",
        parent="abjurer", prereq="20 levels in Abjurer", max_level=15,
        skills=["lengthen_abjuration"],
        spells=["disrupt_arcana"],
        masteries=["lengthen_abjuration"],
    ),
    "earthguard": _guild(
        "Earthguard", 2, "abjurer", "Earthguard", "Order of the Protectors",
        parent="abjurer", prereq="20 levels in Abjurer", max_level=15,
        skills=["strengthen_abjuration"],
        spells=["earthbind"],
        masteries=["strengthen_abjuration"],
    ),
    "dread_herald": _guild(
        "Dread Herald", 2, "abjurer", "Dread Herald", "Order of the Protectors",
        parent="abjurer", prereq="20 levels in Abjurer", max_level=15,
        skills=["enhance_abjuration"],
        spells=["disrupt_arcana", "warding_veil"],
        masteries=["enhance_abjuration"],
    ),
    "high_sentinel": _guild(
        "High Sentinel", 3, "abjurer", "High Sentinel", "Order of the Protectors",
        parent="earthguard", prereq="10 levels in two Abjurer Tier 2 branches", max_level=15,
        skills=["strengthen_abjuration"],
        spells=["runic_shield", "earthbind"],
        masteries=["strengthen_abjuration"],
    ),
    "mirror_magus": _guild(
        "Mirror Magus", 3, "abjurer", "Mirror Magus", "Order of the Protectors",
        parent="prism_warden", prereq="10 levels in two Abjurer Tier 2 branches", max_level=15,
        skills=["enhance_abjuration"],
        spells=["mirror_barrier"],
        masteries=["enhance_abjuration"],
    ),
    "unbinder": _guild(
        "Unbinder", 3, "abjurer", "Unbinder", "Order of the Protectors",
        parent="conduit_master", prereq="10 levels in two Abjurer Tier 2 branches", max_level=15,
        skills=["lengthen_abjuration"],
        spells=["disrupt_arcana"],
        masteries=["lengthen_abjuration"],
    ),
    "arch_aegis": _guild(
        "Arch-Aegis", 4, "abjurer", "Arch-Aegis", "Order of the Protectors",
        parent="high_sentinel", prereq="10 levels in two Abjurer Tier 3 branches", max_level=15,
        skills=["enhance_abjuration", "lengthen_abjuration", "strengthen_abjuration"],
        spells=["runic_shield", "mirror_barrier", "warding_veil"],
        masteries=["enhance_abjuration", "lengthen_abjuration", "strengthen_abjuration"],
    ),

    # ------------------------------------------------------------------
    # 10. WEAVER / CLERIC / HEALER / PALADIN (HOLM: Dawnweaver, Order of the Protectors)
    # ------------------------------------------------------------------
    "weaver": _guild(
        "Weaver", 1, "weaver", "Dawnweaver", "Order of the Protectors",
        parent=None, prereq="None", max_level=20,
        skills=["mastery_of_healing", "enhance_healing", "quick_chant"],
        spells=["cure_light_wounds", "create_holy_water", "armor_of_faith"],
        masteries=["mastery_of_healing", "enhance_healing", "quick_chant"],
        guild_item="radiant stole",
    ),
    "confessor": _guild(
        "Confessor", 2, "weaver", "Oath Confessor", "Order of the Protectors",
        parent="weaver", prereq="20 levels in Weaver", max_level=15,
        skills=["enhance_healing"],
        spells=["cleanse_soul", "consecrate_ground"],
        masteries=["enhance_healing"],
    ),
    "healer": _guild(
        "Healer", 2, "weaver", "Sun Mender", "Order of the Protectors",
        parent="weaver", prereq="20 levels in Weaver", max_level=15,
        skills=["mastery_of_healing", "enhance_healing"],
        spells=["cure_light_wounds", "encourage_regeneration", "reincarnate", "reborn"],
        masteries=["mastery_of_healing", "enhance_healing"],
        notes="Live player Healers exclusively perform reincarnate and reborn; NPC Guild Masters never substitute.",
    ),
    "martyr": _guild(
        "Martyr", 2, "weaver", "Vow Martyr", "Order of the Protectors",
        parent="weaver", prereq="20 levels in Weaver", max_level=15,
        skills=["mastery_of_healing"],
        spells=["armor_of_faith", "consecrate_shield"],
        masteries=["mastery_of_healing"],
    ),
    "avatar": _guild(
        "Avatar", 3, "weaver", "Living Avatar", "Order of the Protectors",
        parent="healer", prereq="10 levels in Healer and 10 in Confessor or Martyr", max_level=15,
        skills=["mastery_of_healing"],
        spells=["avatar_regeneration", "reincarnate"],
        masteries=["mastery_of_healing"],
    ),
    "exorcist": _guild(
        "Exorcist", 3, "weaver", "Banisher", "Order of the Protectors",
        parent="martyr", prereq="10 levels in Martyr and 10 in Confessor or Healer", max_level=15,
        skills=["enhance_healing"],
        spells=["cleanse_soul", "consecrate_ground"],
        masteries=["enhance_healing"],
    ),
    "shields_of_faith": _guild(
        "Shields of Faith", 3, "weaver", "Shield of Dawn", "Order of the Protectors",
        parent="martyr", prereq="10 levels in Martyr and 10 in Confessor or Healer", max_level=15,
        skills=["mastery_of_healing"],
        spells=["consecrate_shield", "armor_of_faith"],
        masteries=["mastery_of_healing"],
    ),
    "templar": _guild(
        "Templar", 3, "weaver", "Sun Templar", "Order of the Protectors",
        parent="confessor", prereq="10 levels in Confessor and 10 levels in Healer", max_level=15,
        skills=["weaponmaster"],
        spells=["consecrate_weapon", "dawn_judgment"],
        masteries=["enhance_healing"],
    ),
    "paladin": _guild(
        "Paladin", 3, "weaver", "Paladin", "Order of the Protectors",
        parent="templar", prereq="10 levels in Confessor and 10 in Martyr or Healer", max_level=15,
        skills=["shield_wall", "weaponmaster"],
        spells=["consecrate_weapon", "dawn_judgment", "armor_of_faith"],
        masteries=["enhance_healing", "weaponmaster"],
    ),
    "high_priest": _guild(
        "High Priest", 4, "weaver", "High Prelate", "Order of the Protectors",
        parent="avatar", prereq="10 levels in any 3 of 4 Weaver bravo guilds", max_level=15,
        skills=["mastery_of_healing", "enhance_healing"],
        spells=["chant_of_the_high_priest", "reborn", "avatar_regeneration"],
        masteries=["mastery_of_healing", "enhance_healing"],
    ),

    # ------------------------------------------------------------------
    # 11. NECROMANCER - FULL SNOOP NECROMANCER TREE (HOLM: Ossuary, Order of Blood)
    # ------------------------------------------------------------------
    "necromancer": _guild(
        "Necromancer", 1, "necromancer", "Ossuary", "Order of Blood",
        parent=None, prereq="None", max_level=20,
        skills=["mastery_of_undeath", "mastery_of_mummification", "preserve_corpse", "combine_corpses"],
        spells=["death_rites", "mind_blast", "mind_sponge", "repair_undead", "raise_zombie"],
        masteries=["mastery_of_undeath", "mastery_of_mummification"],
        guild_item="necromancer staff (negative bonuses until Lich transformation, positive once High Lich)",
        notes="Snoop's intricate Necromancer tree: undead thrall raising and XP training, preserved-corpse flesh molding, stacking Touch of Decay, and High Lich transformation.",
    ),
    "bone_mage": _guild(
        "Bone Mage", 2, "necromancer", "Marrow Weaver", "Order of Blood",
        parent="necromancer", prereq="20 levels in Necromancer", max_level=15,
        skills=["mastery_of_undeath", "combine_corpses"],
        spells=["bone_ward", "raise_abomination", "corpse_explosion"],
        masteries=["mastery_of_undeath"],
    ),
    "necroscope": _guild(
        "Necroscope", 2, "necromancer", "Grave Speaker", "Order of Blood",
        parent="necromancer", prereq="20 levels in Necromancer", max_level=15,
        skills=["mastery_of_undeath"],
        spells=["mind_surge", "speak_with_magi", "raise_wraith"],
        masteries=["mastery_of_undeath"],
    ),
    "voodooist": _guild(
        "Voodooist", 2, "necromancer", "Hex Binder", "Order of Blood",
        parent="necromancer", prereq="20 levels in Necromancer", max_level=15,
        skills=["preserve_corpse", "mastery_of_mummification"],
        spells=["touch_of_decay", "parenga", "roro", "torkaha"],
        masteries=["mastery_of_mummification"],
    ),
    "dreadlord": _guild(
        "Dreadlord", 3, "necromancer", "Dread Sovereign", "Order of Blood",
        parent="bone_mage", prereq="10 levels in Bone Mage and 10 levels in Voodooist", max_level=15,
        skills=["mastery_of_undeath"],
        spells=["raise_abomination", "touch_of_decay", "energy_field"],
        masteries=["mastery_of_undeath"],
    ),
    "embalmer": _guild(
        "Embalmer", 3, "necromancer", "Ash Embalmer", "Order of Blood",
        parent="voodooist", prereq="10 levels in Necroscope and 10 levels in Voodooist", max_level=15,
        skills=["mastery_of_mummification", "preserve_corpse"],
        spells=["raise_mummy", "kaha_o_tunana", "pupuhi", "tauoranga", "tumatarau"],
        masteries=["mastery_of_mummification"],
    ),
    "scourge": _guild(
        "Scourge", 3, "necromancer", "Plague Scourge", "Order of Blood",
        parent="voodooist", prereq="10 levels in Bone Mage, Necroscope, and Voodooist", max_level=15,
        skills=["mastery_of_undeath"],
        spells=["corpse_explosion", "touch_of_decay", "regeneration_pile"],
        masteries=["mastery_of_undeath"],
    ),
    "stygian_sorcerer": _guild(
        "Stygian Sorcerer", 3, "necromancer", "Stygian Adept", "Order of Blood",
        parent="necroscope", prereq="10 levels in Bone Mage and 10 levels in Necroscope", max_level=15,
        skills=["mastery_of_undeath"],
        spells=["raise_wraith", "mind_surge", "energy_field"],
        masteries=["mastery_of_undeath"],
    ),
    "blood_brother": _guild(
        "Blood Brother", 4, "necromancer", "Crimson Kin", "Order of Blood",
        parent="dreadlord", prereq="Senior Necromancer dark pact", max_level=15,
        skills=["mastery_of_undeath"],
        spells=["raise_vampire", "siphon_life"],
        masteries=["mastery_of_undeath"],
    ),
    "lords_of_undeath": _guild(
        "Lords of Undeath", 4, "necromancer", "Monarch of Ash", "Order of Blood",
        parent="dreadlord", prereq="7 Dreadlord, 7 Embalmer, 9 Scourge, and 7 Stygian Sorcerer", max_level=15,
        skills=["mastery_of_undeath", "mastery_of_mummification"],
        spells=["raise_abomination", "raise_mummy", "raise_wraith", "raise_vampire"],
        masteries=["mastery_of_undeath", "mastery_of_mummification"],
    ),
    "high_lich": _guild(
        "High Lich", 4, "necromancer", "High Lich", "Order of Blood",
        parent="lords_of_undeath", prereq="Max Necromancer guild rank plus Lich Transformation ritual", max_level=15,
        skills=["mastery_of_undeath", "mastery_of_mummification"],
        spells=["lich_transformation", "lich_reincarnate_thrall", "lich_blood_mend"],
        masteries=["mastery_of_undeath", "mastery_of_mummification"],
        notes="Flips the Necromancer staff from negative to positive stats and unlocks two secret spells: reincarnating undead thralls and healing thralls through XP sacrifice.",
    ),

    # ------------------------------------------------------------------
    # 12. UNRAVELLER / INQUISITOR (HOLM: Inquisitor of Dusk, Order of Blood)
    # ------------------------------------------------------------------
    "unraveller": _guild(
        "Unraveller", 1, "unraveller", "Inquisitor of Dusk", "Order of Blood",
        parent=None, prereq="None", max_level=20,
        skills=["mastery_of_inquisition"],
        spells=["dusk_brand", "soul_flay"],
        masteries=["mastery_of_inquisition"],
        guild_item="ceremonial robe",
    ),
    "harmer": _guild(
        "Harmer", 2, "unraveller", "Pain Binder", "Order of Blood",
        parent="unraveller", prereq="20 levels in Unraveller", max_level=15,
        skills=["mastery_of_inquisition"],
        spells=["dusk_brand", "iron_penance"],
        masteries=["mastery_of_inquisition"],
    ),
    "magical_torturer": _guild(
        "Magical Torturer", 2, "unraveller", "Hex Tormentor", "Order of Blood",
        parent="unraveller", prereq="20 levels in Unraveller", max_level=15,
        skills=["mastery_of_inquisition"],
        spells=["soul_flay", "torment_seal"],
        masteries=["mastery_of_inquisition"],
    ),
    "sacrificer": _guild(
        "Sacrificer", 2, "unraveller", "Blood Offerer", "Order of Blood",
        parent="unraveller", prereq="20 levels in Unraveller", max_level=15,
        skills=["mastery_of_inquisition"],
        spells=["blood_tithe", "sacrificial_rite"],
        masteries=["mastery_of_inquisition"],
    ),
    "servant_of_lloth": _guild(
        "Servant of Lloth", 3, "unraveller", "Votary of Shadows", "Order of Blood",
        parent="harmer", prereq="10 levels in Harmer and 10 levels in Magical Torturer", max_level=15,
        spells=["anathema", "torment_seal"],
        masteries=["mastery_of_inquisition"],
    ),
    "servant_of_mordulak": _guild(
        "Servant of Mordulak", 3, "unraveller", "Votary of Iron", "Order of Blood",
        parent="harmer", prereq="10 levels in Harmer and 10 levels in Sacrificer", max_level=15,
        spells=["iron_penance", "blood_tithe"],
        masteries=["mastery_of_inquisition"],
    ),
    "servant_of_shirija": _guild(
        "Servant of Shirija", 3, "unraveller", "Votary of Ash", "Order of Blood",
        parent="sacrificer", prereq="10 levels in Magical Torturer and 10 levels in Sacrificer", max_level=15,
        spells=["sacrificial_rite", "soul_flay"],
        masteries=["mastery_of_inquisition"],
    ),
    "servant_of_talakh": _guild(
        "Servant of Talakh", 3, "unraveller", "Votary of Ruin", "Order of Blood",
        parent="magical_torturer", prereq="10 levels in Harmer and 10 levels in Magical Torturer", max_level=15,
        spells=["anathema", "dusk_brand"],
        masteries=["mastery_of_inquisition"],
    ),
    "elder_of_mordulak": _guild(
        "Elder of Mordulak", 4, "unraveller", "Elder of Iron", "Order of Blood",
        parent="servant_of_mordulak", prereq="10 in all 4 Servant guilds (exclusive)", max_level=15,
        spells=["iron_penance", "anathema"],
        masteries=["mastery_of_inquisition"],
        exclusive_with=["patriarch_of_shirija", "primate_of_lloth", "sword_of_talakh"],
    ),
    "patriarch_of_shirija": _guild(
        "Patriarch of Shirija", 4, "unraveller", "Patriarch of Ash", "Order of Blood",
        parent="servant_of_shirija", prereq="10 in all 4 Servant guilds (exclusive)", max_level=15,
        spells=["sacrificial_rite", "anathema"],
        masteries=["mastery_of_inquisition"],
        exclusive_with=["elder_of_mordulak", "primate_of_lloth", "sword_of_talakh"],
    ),
    "primate_of_lloth": _guild(
        "Primate of Lloth", 4, "unraveller", "Primate of Shadows", "Order of Blood",
        parent="servant_of_lloth", prereq="10 in all 4 Servant guilds (exclusive)", max_level=15,
        spells=["torment_seal", "anathema"],
        masteries=["mastery_of_inquisition"],
        exclusive_with=["elder_of_mordulak", "patriarch_of_shirija", "sword_of_talakh"],
    ),
    "sword_of_talakh": _guild(
        "Sword of Talakh", 4, "unraveller", "Sword of Ruin", "Order of Blood",
        parent="servant_of_talakh", prereq="10 in all 4 Servant guilds (exclusive)", max_level=15,
        spells=["dusk_brand", "anathema"],
        masteries=["mastery_of_inquisition"],
        exclusive_with=["elder_of_mordulak", "patriarch_of_shirija", "primate_of_lloth"],
    ),

    # ------------------------------------------------------------------
    # 13. PSYCHICS & WITCH (HOLM: Coven of Mind, Order of Blood)
    # ------------------------------------------------------------------
    "psychics": _guild(
        "Psychics", 1, "psychics", "Coven of Mind", "Order of Blood",
        parent=None, prereq="None", max_level=20,
        skills=["mental_tide", "lore_of_the_elders"],
        spells=["clairvoyance", "mind_lance", "ethereal_shield"],
        masteries=["mental_tide", "lore_of_the_elders"],
        guild_item="coven talisman",
    ),
    "mystics": _guild(
        "Mystics", 2, "psychics", "Dream Mystic", "Order of Blood",
        parent="psychics", prereq="20 levels in Psychics", max_level=15,
        skills=["dreamweaving_lore"],
        spells=["dream_of_delaeus", "clairvoyance"],
        masteries=["dreamweaving_lore"],
    ),
    "telekinetics": _guild(
        "Telekinetics", 2, "psychics", "Force Bender", "Order of Blood",
        parent="psychics", prereq="20 levels in Psychics", max_level=15,
        skills=["mental_tide"],
        spells=["cytokinesis", "diffuse_magic"],
        masteries=["mental_tide"],
    ),
    "witch": _guild(
        "Witch", 2, "psychics", "Hearth Witch", "Order of Blood",
        parent="psychics", prereq="20 levels in Psychics", max_level=15,
        skills=["brewing_lore", "talisman_ceremonies"],
        spells=["charge_broom", "create_ethereal_talisman"],
        masteries=["brewing_lore", "talisman_ceremonies"],
    ),
    "cauldron_magic": _guild(
        "Cauldron Magic", 3, "psychics", "Cauldron Sage", "Order of Blood",
        parent="witch", prereq="10 in Witch and 10 in Mystics or Telekinetics", max_level=15,
        skills=["brewing_lore"],
        spells=["augment", "create_ethereal_talisman"],
        masteries=["brewing_lore"],
    ),
    "oneiromancers": _guild(
        "Oneiromancers", 3, "psychics", "Dreamweaver", "Order of Blood",
        parent="mystics", prereq="10 in Mystics and 10 in Telekinetics or Witch", max_level=15,
        skills=["dreamweaving_lore"],
        spells=["dream_of_delaeus"],
        masteries=["dreamweaving_lore"],
    ),
    "psionists": _guild(
        "Psionists", 3, "psychics", "Mind Sovereign", "Order of Blood",
        parent="telekinetics", prereq="10 in any 2 of 3 Psychics gamma guilds", max_level=15,
        skills=["mental_tide", "lore_of_the_elders"],
        spells=["mind_lance", "diffuse_magic"],
        masteries=["mental_tide", "lore_of_the_elders"],
    ),
    "watchers_of_the_night": _guild(
        "Watchers of the Night", 3, "psychics", "Night Watcher", "Order of Blood",
        parent="telekinetics", prereq="10 in Telekinetics and 10 in Mystics or Witch", max_level=15,
        skills=["lore_of_the_watchers"],
        spells=["ethereal_shield", "clairvoyance"],
        masteries=["lore_of_the_watchers"],
    ),
    "talisman_magic": _guild(
        "Talisman Magic", 4, "psychics", "Grand Talismanist", "Order of Blood",
        parent="cauldron_magic", prereq="10 in any 3 of 4 Psychics bravo guilds", max_level=15,
        skills=["talisman_ceremonies"],
        spells=["create_ethereal_talisman", "charge_talisman"],
        masteries=["talisman_ceremonies"],
    ),

    # ------------------------------------------------------------------
    # 14. ACROBAT / BARD (HOLM: Gilded Troupe, Order of Shadows)
    # ------------------------------------------------------------------
    "acrobat": _guild(
        "Acrobat", 1, "acrobat", "Gilded Troupe", "Order of Shadows",
        parent=None, prereq="None", max_level=20,
        skills=["limber_up", "storytelling", "please_audience", "mastery_of_song"],
        masteries=["mastery_of_song", "storytelling"],
        guild_item="bard feathered hat",
        ranks=["Busker", "Tumper", "Jongleur", "Balladeer", "Master Bard", "Master Composer", "Grand Troubadour"],
    ),
    "bard": _guild(
        "Bard", 2, "acrobat", "Balladeer", "Order of Shadows",
        parent="acrobat", prereq="20 levels in Acrobat", max_level=15,
        skills=["warsong", "hymn_of_enlightenment", "please_audience"],
        masteries=["mastery_of_song"],
    ),
    "juggler": _guild(
        "Juggler", 2, "acrobat", "Blade Juggler", "Order of Shadows",
        parent="acrobat", prereq="20 levels in Acrobat", max_level=15,
        skills=["limber_up", "blade_juggle"],
        masteries=["mastery_of_song"],
    ),
    "street_brawler": _guild(
        "Street Brawler", 2, "acrobat", "Alley Brawler", "Order of Shadows",
        parent="acrobat", prereq="20 levels in Acrobat", max_level=15,
        skills=["punch", "kick", "unbalancing_blow"],
        masteries=["weaponmaster"],
    ),
    "bannerman": _guild(
        "Bannerman", 3, "acrobat", "Standard Bearer", "Order of Shadows",
        parent="bard", prereq="10 in Bard and 10 in Street Brawler or Juggler", max_level=15,
        skills=["glory_of_kreativ", "warsong"],
        masteries=["mastery_of_song"],
    ),
    "minstrel": _guild(
        "Minstrel", 3, "acrobat", "Court Minstrel", "Order of Shadows",
        parent="bard", prereq="10 in Street Brawler and 10 in Bard", max_level=15,
        skills=["allegory_of_athol", "epic_of_endowment"],
        masteries=["storytelling"],
    ),
    "gleeman": _guild(
        "Gleeman", 4, "acrobat", "Master Gleeman", "Order of Shadows",
        parent="minstrel", prereq="10 in Bannerman, Bartender, and Minstrel", max_level=15,
        skills=["epic_of_endowment", "glory_of_kreativ", "storytelling"],
        masteries=["mastery_of_song", "storytelling"],
    ),
    "troubadour": _guild(
        "Troubadour", 4, "acrobat", "Grand Troubadour", "Order of Shadows",
        parent="bannerman", prereq="10 in Bannerman, Bartender, and Minstrel", max_level=15,
        skills=["hymn_of_enlightenment", "glory_of_kreativ", "mastery_of_song"],
        masteries=["mastery_of_song", "storytelling"],
    ),

    # ------------------------------------------------------------------
    # 15. LURKER / THIEF / ASSASSIN (HOLM: Nightblade, Order of Shadows)
    # ------------------------------------------------------------------
    "lurker": _guild(
        "Lurker", 1, "lurker", "Nightblade", "Order of Shadows",
        parent=None, prereq="None", max_level=20,
        skills=["backstab", "honed_perception", "sharpen_weapon", "mastery_of_shadows"],
        masteries=["mastery_of_shadows"],
        guild_item="shadow cowl",
    ),
    "assassin": _guild(
        "Assassin", 2, "lurker", "Whisper Assassin", "Order of Shadows",
        parent="lurker", prereq="20 levels in Lurker", max_level=15,
        skills=["backstab", "throat_strike", "shadowstep"],
        masteries=["mastery_of_shadows"],
    ),
    "poison_brewer": _guild(
        "Poison Brewer", 2, "lurker", "Venom Brewer", "Order of Shadows",
        parent="lurker", prereq="20 levels in Lurker", max_level=15,
        skills=["venom_coat", "distill_venom", "mastery_of_poisons"],
        masteries=["mastery_of_poisons"],
    ),
    "trickster": _guild(
        "Trickster", 2, "lurker", "Veil Trickster", "Order of Shadows",
        parent="lurker", prereq="20 levels in Lurker", max_level=15,
        skills=["awaken_shadow", "split_shadow", "limber_up"],
        masteries=["mastery_of_shadows"],
    ),
    "disciple_of_shadow": _guild(
        "Disciple of Shadow", 3, "lurker", "Shadow Disciple", "Order of Shadows",
        parent="trickster", prereq="10 in Assassin and 10 in Trickster", max_level=15,
        skills=["shadowstep", "awaken_shadow", "split_shadow"],
        masteries=["mastery_of_shadows"],
    ),
    "silent_hand": _guild(
        "Silent Hand", 3, "lurker", "Silent Hand", "Order of Shadows",
        parent="assassin", prereq="10 in Assassin and 10 in Poison Brewer", max_level=15,
        skills=["throat_strike", "venom_coat"],
        masteries=["mastery_of_shadows", "mastery_of_poisons"],
    ),
    "master_assassin": _guild(
        "Master Assassin", 4, "lurker", "Master Assassin", "Order of Shadows",
        parent="silent_hand", prereq="10 in Disciple of Shadow and 10 in Silent Hand", max_level=15,
        skills=["backstab", "throat_strike", "shadowstep", "mastery_of_shadows"],
        masteries=["mastery_of_shadows"],
    ),

    # ------------------------------------------------------------------
    # 16. FREESTANDING & SPECIALIST GUILDS (11 Guilds)
    # ------------------------------------------------------------------
    "blacksmith": _guild(
        "Blacksmith", 1, "freestanding", "Blacksmith", "Freestanding",
        parent=None, prereq="20 levels in any 1 of the Alpha guilds", max_level=10,
        skills=["repair_equipment", "forge_weapon", "temper_steel", "armorsmithing", "mastery_of_forging"],
        masteries=["mastery_of_forging"],
        freestanding=True,
        notes="NPC Guild Master in Valenholm repairs for full coin fallback; player Blacksmiths undercut or repair free for friends.",
    ),
    "enchanter": _guild(
        "Enchanter", 1, "freestanding", "Enchanter", "Freestanding",
        parent=None, prereq="10 levels in any 2 caster gamma guilds", max_level=10,
        skills=["mastery_of_enchantment"],
        spells=["enchant_armor", "empower_weapon", "enlarge_weapon", "shrink_weapon", "identify_item"],
        masteries=["mastery_of_enchantment"],
        freestanding=True,
        notes="Enchant Armor grants Power (+STR/CON/HPR), Speed (+DEX/STA/EPR), or Wit (+INT/WIS/SPR).",
    ),
    "master_enchanter": _guild(
        "Master Enchanter", 2, "freestanding", "Master Enchanter", "Freestanding",
        parent="enchanter", prereq="10 levels in Enchanter", max_level=5,
        skills=["mastery_of_enchantment"],
        spells=["protect_armor", "strengthen_armor", "remove_enchantment", "empower_weapon"],
        masteries=["mastery_of_enchantment"],
        freestanding=True,
    ),
    "navigator": _guild(
        "Navigator", 1, "freestanding", "Navigators' Guild", "Freestanding",
        parent=None, prereq="10 levels in any spellcasting Alpha guild", max_level=10,
        skills=["mastery_of_navigation"],
        spells=["create_navigation_stone", "word_of_recall", "guild_portal", "heavy_weight"],
        masteries=["mastery_of_navigation"],
        freestanding=True,
        notes="Creates Lodestones from gemstones and can anchor them to drawn chalk sigils once Navigation reaches 60%.",
    ),
    "master_navigator": _guild(
        "Master Navigator", 2, "freestanding", "Master Navigators", "Freestanding",
        parent="navigator", prereq="10 levels in Navigator", max_level=10,
        skills=["mastery_of_navigation"],
        spells=["create_shimmering_portal", "party_summon", "call_beacon"],
        masteries=["mastery_of_navigation"],
        freestanding=True,
    ),
    "traveler": _guild(
        "Traveler", 1, "freestanding", "Travelers' Guild", "Freestanding",
        parent=None, prereq="20 levels in any 1 of the Alpha guilds", max_level=10,
        skills=["scavenge_wood", "herb_gathering", "camp_lore", "forced_march"],
        masteries=["lore_of_herbs"],
        freestanding=True,
    ),
    "cartographers_guild": _guild(
        "Cartographers' Guild", 1, "freestanding", "Cartographers' Guild", "Freestanding",
        parent=None, prereq="Any Alpha Order guild", max_level=10,
        skills=["survey_room", "chart_region", "deep_mapping"],
        masteries=["mastery_of_navigation"],
        freestanding=True,
    ),
    "bartender": _guild(
        "Bartender", 1, "freestanding", "Tavern Keeper", "Freestanding",
        parent=None, prereq="10 Street Brawler and 10 Juggler/Trickster, or freestanding craft license", max_level=10,
        skills=["brew_festival_mead", "mix_firebreath_flask", "pour_stout_round", "brewing_lore"],
        masteries=["brewing_lore"],
        freestanding=True,
    ),
    "alchemist": _guild(
        "Alchemist", 1, "freestanding", "Alchemists' Guild", "Freestanding",
        parent=None, prereq="Any Alpha Order guild", max_level=10,
        skills=["distill_healing_potion", "alchemical_identify", "graft_undead_bomb", "brew_elixir", "mastery_of_alchemy"],
        masteries=["mastery_of_alchemy"],
        freestanding=True,
    ),
    "poisoncraft": _guild(
        "Poisoncraft", 1, "freestanding", "Poisoncraft Guild", "Freestanding",
        parent=None, prereq="Any Alpha Order guild", max_level=10,
        skills=["distill_venom", "coat_blade_poison", "craft_gas_vial", "mastery_of_poisons"],
        masteries=["mastery_of_poisons"],
        freestanding=True,
    ),
    "order_of_the_trap_assassin": _guild(
        "Order of the Trap Assassin", 1, "lurker", "Order of the Trap Assassin", "Order of Shadows",
        parent=None, prereq="None (full guild under Order of Shadows)", max_level=20,
        skills=["set_snare_trap", "corrupt_lodestone", "disarm_mechanism", "tripwire_ambush", "mastery_of_traps"],
        masteries=["mastery_of_traps"],
        freestanding=False,
        notes="Can corrupt bound Lodestones into offensive 3-second Trap Lodestones that teleport targets to a bound room or boss lair.",
    ),
}


# ======================================================================
# 3. Full Wildchild Skills Catalogue (Combat, Utility, Crafting, Masteries)
# ======================================================================

WILDCHILD_SKILLS: dict[str, dict[str, Any]] = {
    # Warrior / Ironbound
    "attack": _skill("Attack", "warrior", 24, 5, 1, 0, "physical"),
    "parry": _skill("Parry", "warrior", 20, 6, 1, 2, "physical"),
    "dodge": _skill("Dodge", "warrior", 20, 6, 1, 2, "physical"),
    "kick": _skill("Kick", "warrior", 22, 8, 1, 0, "physical"),
    "punch": _skill("Punch", "warrior", 20, 6, 1, 0, "physical"),
    "strike": _skill("Strike", "warrior", 32, 12, 1, 0, "physical"),
    "cleave": _skill("Cleave", "barbarian", 44, 16, 1, 0, "physical"),
    "sunder_blow": _skill("Sunder Blow", "barbarian", 48, 18, 1, 3, "physical"),
    "cry_of_the_berserker": _skill("Cry of the Berserker", "berserker", 35, 15, 1, 6, "physical"),
    "resist_pain": _skill("Resist Pain", "berserker", 30, 12, 1, 8, "physical"),
    "bladed_fury": _skill("Bladed Fury", "berserker", 52, 20, 1, 0, "physical"),
    "shield_wall": _skill("Shield Wall", "defender_of_the_crown", 42, 14, 1, 6, "physical"),
    "iron_stance": _skill("Iron Stance", "defender_of_the_crown", 34, 12, 1, 8, "physical"),
    "biofeedback": _skill("Biofeedback", "defender_of_the_crown", 36, 14, 1, 6, "physical"),
    "charge": _skill("Charge", "knight", 46, 16, 1, 0, "physical"),
    "impale": _skill("Impale", "knight", 54, 18, 1, 0, "physical"),
    "singing_blade": _skill("Singing Blade", "knight", 45, 16, 1, 5, "physical"),
    "blade_dance": _skill("Blade Dance", "blade_dancer", 58, 22, 1, 4, "physical"),
    "unbalancing_blow": _skill("Unbalancing Blow", "flogger", 40, 14, 1, 2, "physical"),
    "deathblow": _skill("Deathblow", "champion_of_the_crown", 72, 26, 2, 0, "physical"),

    # Martial Artist / Ashen Fist
    "unarmed_strike": _skill("Unarmed Strike", "martial_artist", 28, 6, 1, 0, "physical"),
    "focus_chi": _skill("Focus Chi", "martial_artist", 32, 10, 1, 6, "psionic"),
    "style_preference": _skill("Style Preference", "martial_artist", 20, 4, 1, 10, "physical"),
    "iron_palm": _skill("Iron Palm", "dragonfist_fighter", 46, 14, 1, 0, "physical"),
    "fists_of_elements": _skill("Fists of Elements", "dragonfist_fighter", 52, 18, 1, 5, "fire"),
    "chi_of_yin": _skill("Chi of Yin", "mystic_warriors", 40, 14, 1, 8, "psionic"),
    "inner_calm": _skill("Inner Calm", "mystic_warriors", 34, 10, 1, 8, "psionic"),
    "split_essence": _skill("Split Essence", "mystic_warriors", 48, 18, 1, 4, "psionic"),
    "nature_of_the_beast": _skill("Nature of the Beast", "crane_master", 44, 14, 1, 6, "physical"),
    "tiger_claw": _skill("Tiger Claw", "tiger_master", 54, 16, 1, 0, "physical"),
    "toad_leg_power": _skill("Toad Leg Power", "toad_master", 48, 16, 1, 4, "physical"),
    "fists_of_legend": _skill("Fists of Legend", "dragon_master", 68, 22, 1, 5, "physical"),
    "dragon_possession": _skill("Dragon Possession", "dragon_master", 74, 26, 2, 8, "fire"),

    # Woodsman / Druid / Shapeshifter
    "pathfinding": _skill("Pathfinding", "woodsman", 25, 8, 1, 10, "physical"),
    "build_campfire": _skill("Build Campfire", "woodsman", 22, 10, 2, 15, "fire"),
    "find_herbs": _skill("Find Herbs", "woodsman", 26, 8, 2, 0, "physical"),
    "herb_gathering": _skill("Herb Gathering", "druid", 28, 8, 2, 0, "physical"),
    "drumming_limbs": _skill("Drumming Limbs", "sylvan_guard", 46, 16, 1, 0, "physical"),
    "inner_walls": _skill("Inner Walls", "sylvan_ward", 38, 12, 1, 8, "physical"),
    "shape_shift": _skill("Shape Shift", "shapeshifter", 50, 18, 2, 12, "physical"),
    "bite_attack": _skill("Bite Attack", "shapeshifter", 42, 12, 1, 0, "physical"),
    "claw_attack": _skill("Claw Attack", "shapeshifter", 44, 12, 1, 0, "physical"),
    "reverse_transformation": _skill("Reverse Transformation", "shapeshifter", 20, 6, 1, 0, "physical"),

    # Elemental / Lava Mage / Evoker / Necromancer utility skills
    "control_elemental_energy": _skill("Control Elemental Energy", "elemental", 36, 10, 1, 6, "magical"),
    "mold_lava": _skill(
        "Mold Lava", "lava_mage", 78, 24, 3, 0, "fire", reboot_bound=True,
        desc="Forges high-stat volcanic weapons and armor that last only for the current reboot and crumble to ash at the next reboot.",
    ),
    "channel_energy": _skill("Channel Energy", "evoker", 40, 10, 1, 6, "magical"),
    "acid_focus": _skill("Acid Focus", "evoker_of_acid", 35, 8, 1, 8, "acid"),
    "cold_focus": _skill("Cold Focus", "evoker_of_ice", 35, 8, 1, 8, "cold"),
    "electric_focus": _skill("Electric Focus", "evoker_of_lightning", 35, 8, 1, 8, "electric"),
    "asphyxiation_focus": _skill("Asphyxiation Focus", "evoker_of_vacuum", 35, 8, 1, 8, "asphyxiation"),
    "preserve_corpse": _skill("Preserve Corpse", "necromancer", 34, 10, 2, 20, "unholy"),
    "combine_corpses": _skill("Combine Corpses", "necromancer", 48, 16, 3, 0, "unholy"),

    # Acrobat / Bard / Lurker
    "limber_up": _skill("Limber Up", "acrobat", 30, 8, 1, 10, "physical"),
    "please_audience": _skill("Please Audience", "acrobat", 34, 10, 2, 8, "psionic"),
    "warsong": _skill("Warsong", "bard", 44, 14, 2, 8, "psionic"),
    "hymn_of_enlightenment": _skill("Hymn of Enlightenment", "bard", 42, 14, 2, 10, "holy"),
    "blade_juggle": _skill("Blade Juggle", "juggler", 40, 12, 1, 0, "physical"),
    "glory_of_kreativ": _skill("Glory of Kreativ", "bannerman", 52, 18, 2, 10, "holy"),
    "allegory_of_athol": _skill("Allegory of Athol", "minstrel", 46, 14, 2, 8, "psionic"),
    "epic_of_endowment": _skill("Epic of Endowment", "minstrel", 50, 16, 2, 10, "psionic"),
    "backstab": _skill("Backstab", "lurker", 64, 18, 1, 0, "physical"),
    "honed_perception": _skill("Honed Perception", "lurker", 32, 8, 1, 12, "physical"),
    "sharpen_weapon": _skill("Sharpen Weapon", "lurker", 30, 10, 2, 15, "physical"),
    "throat_strike": _skill("Throat Strike", "assassin", 68, 20, 1, 2, "physical"),
    "shadowstep": _skill("Shadowstep", "assassin", 46, 14, 1, 3, "physical"),
    "venom_coat": _skill("Venom Coat", "poison_brewer", 44, 12, 1, 10, "poison"),
    "awaken_shadow": _skill("Awaken Shadow", "trickster", 42, 14, 1, 6, "unholy"),
    "split_shadow": _skill("Split Shadow", "trickster", 50, 16, 1, 6, "unholy"),

    # Freestanding & Trap Assassin
    "repair_equipment": _skill("Repair Equipment", "blacksmith", 40, 12, 2, 0, "physical"),
    "forge_weapon": _skill("Forge Weapon", "blacksmith", 55, 20, 3, 0, "physical"),
    "temper_steel": _skill("Temper Steel", "blacksmith", 50, 16, 2, 15, "physical"),
    "armorsmithing": _skill("Armorsmithing", "blacksmith", 52, 18, 3, 0, "physical"),
    "scavenge_wood": _skill("Scavenge Wood", "traveler", 22, 6, 1, 0, "physical"),
    "camp_lore": _skill("Camp Lore", "traveler", 30, 8, 2, 12, "physical"),
    "forced_march": _skill("Forced March", "traveler", 34, 12, 1, 10, "physical"),
    "survey_room": _skill("Survey Room", "cartographers_guild", 28, 6, 1, 0, "physical"),
    "chart_region": _skill("Chart Region", "cartographers_guild", 42, 10, 2, 0, "physical"),
    "deep_mapping": _skill("Deep Mapping", "cartographers_guild", 56, 14, 2, 0, "physical"),
    "brew_festival_mead": _skill("Brew Festival Mead", "bartender", 38, 10, 2, 12, "physical"),
    "mix_firebreath_flask": _skill("Mix Firebreath Flask", "bartender", 48, 14, 2, 3, "fire"),
    "pour_stout_round": _skill("Pour Stout Round", "bartender", 34, 10, 1, 8, "physical"),
    "distill_healing_potion": _skill("Distill Healing Potion", "alchemist", 46, 12, 2, 0, "holy"),
    "alchemical_identify": _skill("Alchemical Identify", "alchemist", 36, 8, 1, 0, "magical"),
    "graft_undead_bomb": _skill("Graft Undead Bomb", "alchemist", 66, 18, 2, 0, "holy"),
    "brew_elixir": _skill("Brew Elixir", "alchemist", 54, 16, 3, 12, "magical"),
    "distill_venom": _skill("Distill Venom", "poisoncraft", 48, 14, 2, 0, "poison"),
    "coat_blade_poison": _skill("Coat Blade Poison", "poisoncraft", 46, 12, 1, 10, "poison"),
    "craft_gas_vial": _skill("Craft Gas Vial", "poisoncraft", 56, 16, 2, 4, "poison"),
    "set_snare_trap": _skill("Set Snare Trap", "order_of_the_trap_assassin", 48, 12, 2, 15, "physical"),
    "corrupt_lodestone": _skill(
        "Corrupt Lodestone", "order_of_the_trap_assassin", 62, 18, 2, 3, "unholy",
        desc="Corrupts a bound Lodestone into an offensive 3-second trap that teleports its target to the bound room.",
    ),
    "disarm_mechanism": _skill("Disarm Mechanism", "order_of_the_trap_assassin", 44, 10, 1, 0, "physical"),
    "tripwire_ambush": _skill("Tripwire Ambush", "order_of_the_trap_assassin", 58, 16, 2, 10, "physical"),

    # Canonical Wildchild Mastery Skills (37 masteries)
    "weaponmaster": _skill("Weaponmaster", "warrior", 10, 0, 0, 0, "physical", is_mastery=True),
    "mastery_of_rage": _skill("Mastery of Rage", "berserker", 10, 0, 0, 0, "physical", is_mastery=True),
    "mastery_of_defense": _skill("Mastery of Defense", "defender_of_the_crown", 10, 0, 0, 0, "physical", is_mastery=True),
    "mastery_of_arms": _skill("Mastery of Arms", "knight", 10, 0, 0, 0, "physical", is_mastery=True),
    "fists_of_fury": _skill("Fists of Fury", "martial_artist", 10, 0, 0, 0, "physical", is_mastery=True),
    "dragonfist": _skill("Dragonfist", "dragonfist_fighter", 10, 0, 0, 0, "physical", is_mastery=True),
    "mastery_of_chi": _skill("Mastery of Chi", "mystic_warriors", 10, 0, 0, 0, "psionic", is_mastery=True),
    "natural_weapon_lore": _skill("Natural Weapon Lore", "woodsman", 10, 0, 0, 0, "physical", is_mastery=True),
    "mastery_of_beasts": _skill("Mastery of Beasts", "woodsman_animal_tamer", 10, 0, 0, 0, "physical", is_mastery=True),
    "lore_of_herbs": _skill("Lore of Herbs", "druid_herbalist", 10, 0, 0, 0, "physical", is_mastery=True),
    "quick_chant": _skill("Quick Chant", "elemental", 10, 0, 0, 0, "magical", is_mastery=True),
    "mastery_of_elements": _skill("Mastery of Elements", "elemental", 10, 0, 0, 0, "magical", is_mastery=True),
    "mastery_of_air": _skill("Mastery of Air", "air_mage", 10, 0, 0, 0, "electric", is_mastery=True),
    "mastery_of_earth": _skill("Mastery of Earth", "earth_mage", 10, 0, 0, 0, "physical", is_mastery=True),
    "mastery_of_fire": _skill("Mastery of Fire", "fire_mage", 10, 0, 0, 0, "fire", is_mastery=True),
    "mastery_of_water": _skill("Mastery of Water", "water_mage", 10, 0, 0, 0, "cold", is_mastery=True),
    "mastery_of_lava": _skill("Mastery of Lava", "lava_mage", 10, 0, 0, 0, "fire", is_mastery=True),
    "lore_of_the_soil_shaman": _skill("Lore of the Soil Shaman", "druid", 10, 0, 0, 0, "magical", is_mastery=True),
    "crystal_efficiency": _skill("Crystal Efficiency", "druid", 10, 0, 0, 0, "magical", is_mastery=True),
    "avian_lore": _skill("Avian Lore", "shapeshifter", 10, 0, 0, 0, "physical", is_mastery=True),
    "canine_lore": _skill("Canine Lore", "shapeshifter", 10, 0, 0, 0, "physical", is_mastery=True),
    "feline_lore": _skill("Feline Lore", "shapeshifter", 10, 0, 0, 0, "physical", is_mastery=True),
    "ursine_lore": _skill("Ursine Lore", "shapeshifter", 10, 0, 0, 0, "physical", is_mastery=True),
    "draconian_lore": _skill("Draconian Lore", "dragon_lord", 10, 0, 0, 0, "fire", is_mastery=True),
    "mastery_of_evocation": _skill("Mastery of Evocation", "evoker", 10, 0, 0, 0, "magical", is_mastery=True),
    "mastery_of_cosmology": _skill("Mastery of Cosmology", "cosmologist", 10, 0, 0, 0, "magical", is_mastery=True),
    "enhance_abjuration": _skill("Enhance Abjuration", "abjurer", 10, 0, 0, 0, "magical", is_mastery=True),
    "lengthen_abjuration": _skill("Lengthen Abjuration", "abjurer", 10, 0, 0, 0, "magical", is_mastery=True),
    "strengthen_abjuration": _skill("Strengthen Abjuration", "abjurer", 10, 0, 0, 0, "magical", is_mastery=True),
    "mastery_of_healing": _skill("Mastery of Healing", "weaver", 10, 0, 0, 0, "holy", is_mastery=True),
    "enhance_healing": _skill("Enhance Healing", "weaver", 10, 0, 0, 0, "holy", is_mastery=True),
    "mastery_of_undeath": _skill("Mastery of Undeath", "necromancer", 10, 0, 0, 0, "unholy", is_mastery=True),
    "mastery_of_mummification": _skill("Mastery of Mummification", "necromancer", 10, 0, 0, 0, "unholy", is_mastery=True),
    "mastery_of_inquisition": _skill("Mastery of Inquisition", "unraveller", 10, 0, 0, 0, "unholy", is_mastery=True),
    "mental_tide": _skill("Mental Tide", "psychics", 10, 0, 0, 0, "psionic", is_mastery=True),
    "lore_of_the_elders": _skill("Lore of the Elders", "psychics", 10, 0, 0, 0, "psionic", is_mastery=True),
    "dreamweaving_lore": _skill("Dreamweaving Lore", "mystics", 10, 0, 0, 0, "psionic", is_mastery=True),
    "lore_of_the_watchers": _skill("Lore of the Watchers", "watchers_of_the_night", 10, 0, 0, 0, "psionic", is_mastery=True),
    "brewing_lore": _skill("Brewing Lore", "witch", 10, 0, 0, 0, "magical", is_mastery=True),
    "talisman_ceremonies": _skill("Talisman Ceremonies", "witch", 10, 0, 0, 0, "magical", is_mastery=True),
    "mastery_of_song": _skill("Mastery of Song", "acrobat", 10, 0, 0, 0, "psionic", is_mastery=True),
    "storytelling": _skill("Storytelling", "acrobat", 10, 0, 0, 0, "psionic", is_mastery=True),
    "mastery_of_shadows": _skill("Mastery of Shadows", "lurker", 10, 0, 0, 0, "physical", is_mastery=True),
    "mastery_of_forging": _skill("Mastery of Forging", "blacksmith", 10, 0, 0, 0, "physical", is_mastery=True),
    "mastery_of_enchantment": _skill("Mastery of Enchantment", "enchanter", 10, 0, 0, 0, "magical", is_mastery=True),
    "mastery_of_navigation": _skill("Mastery of Navigation", "navigator", 10, 0, 0, 0, "magical", is_mastery=True),
    "mastery_of_alchemy": _skill("Mastery of Alchemy", "alchemist", 10, 0, 0, 0, "magical", is_mastery=True),
    "mastery_of_poisons": _skill("Mastery of Poisons", "poisoncraft", 10, 0, 0, 0, "poison", is_mastery=True),
    "mastery_of_traps": _skill("Mastery of Traps", "order_of_the_trap_assassin", 10, 0, 0, 0, "physical", is_mastery=True),
}


# ======================================================================
# 4. Full Wildchild Spells Catalogue
# ======================================================================

WILDCHILD_SPELLS: dict[str, dict[str, Any]] = {
    # Elemental & Lava Mage
    "fireball": _spell("Fireball", "elemental", 52, 24, 2, 0, "fire"),
    "chain_elemental_bolts": _spell("Chain Elemental Bolts", "elemental", 68, 36, 3, 0, "electric"),
    "mind_sponge": _spell("Mind Sponge", "elemental", 18, 12, 1, 4, "psionic"),
    "air_shield": _spell("Air Shield", "air_mage", 42, 22, 2, 12, "electric", reboot_bound=True),
    "body_of_air": _spell("Body of Air", "air_mage", 48, 28, 2, 12, "electric"),
    "call_for_storm": _spell("Call for Storm", "air_mage", 64, 34, 3, 4, "electric"),
    "earthstaff": _spell("Earthstaff", "earth_mage", 54, 26, 2, 0, "physical", reboot_bound=True),
    "earth_quake": _spell("Earth Quake", "earth_mage", 66, 36, 3, 0, "physical"),
    "flame_blade": _spell("Flame Blade", "fire_mage", 56, 26, 2, 0, "fire", reboot_bound=True),
    "armor_of_flame": _spell("Armor of Flame", "fire_mage", 44, 24, 2, 10, "fire"),
    "ice_pick": _spell("Ice Pick", "water_mage", 52, 24, 2, 0, "cold", reboot_bound=True),
    "body_of_water": _spell("Body of Water", "water_mage", 48, 28, 2, 12, "cold"),
    "eruption": _spell("Eruption", "lava_mage", 78, 42, 3, 3, "fire"),
    "magma_boulder": _spell("Magma Boulder", "lava_mage", 70, 36, 2, 0, "fire"),
    "mist_form": _spell("Mist Form", "mist_mage", 56, 32, 2, 12, "cold"),
    "black_mist": _spell("Black Mist", "mist_mage", 62, 34, 2, 5, "asphyxiation"),
    "blue_mist": _spell("Blue Mist", "mist_mage", 46, 26, 2, 6, "cold"),
    "green_mist": _spell("Green Mist", "mist_mage", 52, 28, 2, 5, "acid"),
    "body_of_nether": _spell("Body of Nether", "nether_mage", 82, 48, 3, 15, "magical"),

    # Druid / Woodsman / Shapeshifter
    "gaian_touch": _spell("Gaian Touch", "druid", 40, 18, 2, 0, "holy"),
    "regrowth": _spell("Regrowth", "druid", 54, 26, 2, 6, "holy"),
    "call_for_wolf": _spell("Call for Wolf", "druid_animal_tamer", 42, 24, 2, 20, "physical"),
    "call_for_falcon": _spell("Call for Falcon", "druid_animal_tamer", 34, 18, 2, 20, "physical"),
    "call_for_bear": _spell("Call for Bear", "druid_animal_tamer", 56, 32, 3, 20, "physical"),
    "call_for_eagle": _spell("Call for Eagle", "druid_animal_tamer", 50, 28, 2, 20, "physical"),
    "call_for_dryad": _spell("Call for Dryad", "shaman_of_soil", 64, 36, 3, 20, "magical"),
    "call_clouds": _spell("Call Clouds", "weather_watcher", 36, 20, 2, 12, "cold"),
    "purifying_drizzle": _spell("Purifying Drizzle", "weather_watcher", 62, 34, 2, 4, "magical"),
    "gem_blast": _spell("Gem Blast", "adept_of_the_stones", 72, 34, 2, 0, "magical"),
    "gem_flash": _spell("Gem Flash", "adept_of_the_stones", 58, 26, 2, 2, "magical"),
    "merge_power_crystals": _spell("Merge Power Crystals", "adept_of_the_stones", 45, 22, 3, 0, "magical"),
    "drain_power_crystal": _spell("Drain Power Crystal", "adept_of_the_stones", 40, 10, 2, 0, "magical"),
    "drain_soil_energy": _spell("Drain Soil Energy", "shaman_of_soil", 46, 12, 2, 0, "magical"),
    "magical_growth": _spell("Magical Growth", "woodsman", 40, 20, 2, 10, "physical"),
    "willow_roots": _spell("Willow Roots", "woodsman_herbalist", 46, 22, 2, 5, "physical"),
    "infuse_fire_power": _spell("Infuse Fire Power", "sylvan_guard", 54, 26, 2, 10, "fire"),
    "infuse_lightning_power": _spell("Infuse Lightning Power", "sylvan_guard", 56, 28, 2, 10, "electric"),
    "caustic_cyclone": _spell("Caustic Cyclone", "dragon_lord", 76, 40, 3, 4, "acid"),

    # Evoker & Cosmologist
    "breath_of_magic": _spell("Breath of Magic", "evoker", 54, 24, 2, 0, "magical"),
    "condition_orbit": _spell("Condition Orbit", "evoker", 38, 18, 2, 10, "magical"),
    "acidic_spray": _spell("Acidic Spray", "evoker_of_acid", 60, 28, 2, 0, "acid"),
    "corrosive_cloud": _spell("Corrosive Cloud", "evoker_of_acid", 64, 32, 2, 4, "acid"),
    "cone_of_cold": _spell("Cone of Cold", "evoker_of_ice", 62, 30, 2, 0, "cold"),
    "electrocution": _spell("Electrocution", "evoker_of_lightning", 66, 32, 2, 0, "electric"),
    "force_lance": _spell("Force Lance", "evoker_of_force", 64, 30, 2, 0, "magical"),
    "prismatic_bolt": _spell("Prismatic Bolt", "evoker_of_magic", 72, 36, 2, 0, "magical"),
    "vacuum_implosion": _spell("Vacuum Implosion", "evoker_of_vacuum", 76, 38, 3, 0, "asphyxiation"),
    "aether_surge": _spell("Aether Surge", "sorcerer", 84, 46, 3, 0, "magical"),
    "starlight_bolt": _spell("Starlight Bolt", "cosmologist", 56, 24, 2, 0, "magical"),
    "moon_scrying": _spell("Moon Scrying", "cosmologist", 36, 18, 2, 10, "psionic"),
    "crimson_tide": _spell("Crimson Tide", "crimson_moon_path", 68, 34, 2, 4, "magical"),
    "silver_ward": _spell("Silver Ward", "silver_moon_path", 58, 28, 2, 12, "magical"),
    "umbral_eclipse": _spell("Umbral Eclipse", "umbral_moon_path", 78, 42, 3, 6, "unholy"),
    "starfall": _spell("Starfall", "triple_conjunction_master", 88, 48, 3, 3, "magical"),

    # Abjurer & Weaver / Healer / Paladin
    "warding_veil": _spell("Warding Veil", "abjurer", 48, 22, 2, 12, "magical"),
    "runic_shield": _spell("Runic Shield", "abjurer", 56, 28, 2, 14, "magical"),
    "mirror_barrier": _spell("Mirror Barrier", "prism_warden", 62, 32, 2, 10, "magical"),
    "disrupt_arcana": _spell("Disrupt Arcana", "conduit_master", 58, 26, 2, 4, "magical"),
    "earthbind": _spell("Earthbind", "earthguard", 54, 24, 2, 6, "physical"),
    "cure_light_wounds": _spell("Cure Light Wounds", "weaver", 44, 18, 2, 0, "holy"),
    "create_holy_water": _spell("Create Holy Water", "weaver", 30, 14, 2, 0, "holy"),
    "armor_of_faith": _spell("Armor of Faith", "weaver", 50, 24, 2, 12, "holy"),
    "cleanse_soul": _spell("Cleanse Soul", "confessor", 52, 24, 2, 0, "holy"),
    "consecrate_ground": _spell("Consecrate Ground", "confessor", 56, 28, 2, 8, "holy"),
    "consecrate_shield": _spell("Consecrate Shield", "martyr", 52, 24, 2, 14, "holy"),
    "consecrate_weapon": _spell("Consecrate Weapon", "templar", 56, 26, 2, 14, "holy"),
    "encourage_regeneration": _spell("Encourage Regeneration", "healer", 54, 26, 2, 12, "holy"),
    "avatar_regeneration": _spell("Avatar Regeneration", "avatar", 70, 34, 2, 14, "holy"),
    "dawn_judgment": _spell("Dawn Judgment", "paladin", 72, 34, 2, 0, "holy"),
    "chant_of_the_high_priest": _spell("Chant of the High Priest", "high_priest", 80, 42, 3, 12, "holy"),
    "reincarnate": _spell(
        "Reincarnate", "healer", 90, 60, 4, 0, "holy",
        desc="Live player Healer ritual that restores a fallen adventurer into a new incarnation. Never available via NPC Guild Master.",
    ),
    "reborn": _spell(
        "Reborn", "healer", 95, 70, 4, 0, "holy",
        desc="Live player Healer rebirth rite. Never available via NPC Guild Master.",
    ),

    # Snoop Necromancer Tree
    "death_rites": _spell("Death Rites", "necromancer", 40, 18, 2, 0, "unholy"),
    "mind_blast": _spell("Mind Blast", "necromancer", 52, 24, 2, 0, "psionic"),
    "repair_undead": _spell("Repair Undead", "necromancer", 50, 22, 2, 0, "unholy"),
    "raise_zombie": _spell("Raise Zombie", "necromancer", 46, 28, 3, 0, "unholy"),
    "bone_ward": _spell("Bone Ward", "bone_mage", 54, 24, 2, 12, "unholy"),
    "raise_abomination": _spell("Raise Abomination", "bone_mage", 74, 44, 3, 0, "unholy"),
    "corpse_explosion": _spell("Corpse Explosion", "bone_mage", 68, 32, 2, 0, "unholy"),
    "mind_surge": _spell("Mind Surge", "necroscope", 58, 16, 2, 0, "psionic"),
    "speak_with_magi": _spell("Speak with Magi", "necroscope", 32, 14, 2, 6, "psionic"),
    "raise_wraith": _spell("Raise Wraith", "necroscope", 76, 46, 3, 0, "unholy"),
    "touch_of_decay": _spell(
        "Touch of Decay", "voodooist", 60, 26, 2, 8, "unholy",
        desc="Stacks physical, fire, cold, poison, and acid vulnerability on the target.",
    ),
    "energy_field": _spell("Energy Field", "dreadlord", 60, 30, 2, 10, "unholy"),
    "raise_mummy": _spell("Raise Mummy", "embalmer", 74, 44, 3, 0, "unholy"),
    "regeneration_pile": _spell("Regeneration Pile", "scourge", 62, 30, 2, 8, "unholy"),
    "raise_vampire": _spell("Raise Vampire", "blood_brother", 80, 50, 3, 0, "unholy"),
    "siphon_life": _spell("Siphon Life", "blood_brother", 66, 30, 2, 0, "unholy"),
    # Snoop Preserved-Corpse Flesh-Molding Spells
    "parenga": _spell("Parenga", "voodooist", 52, 24, 2, 0, "unholy", desc="Creates a glowing lump of flesh from a preserved corpse for undead STR molding."),
    "roro": _spell("Roro", "voodooist", 52, 24, 2, 0, "unholy", desc="Creates a glowing lump of flesh from a preserved corpse for undead CON molding."),
    "torkaha": _spell("Torkaha", "voodooist", 56, 26, 2, 0, "fire", desc="Creates a glowing lump of flesh that grants melee fire damage to an undead familiar."),
    "kaha_o_tunana": _spell("Kaha o Tunana", "embalmer", 58, 28, 2, 0, "unholy", desc="Creates a glowing lump of flesh granting elemental resistances to an undead familiar."),
    "pupuhi": _spell("Pupuhi", "embalmer", 54, 26, 2, 0, "unholy", desc="Creates a glowing lump of flesh granting corpse-eating sustenance to an undead familiar."),
    "tauoranga": _spell("Tauoranga", "embalmer", 58, 28, 2, 0, "unholy", desc="Creates a glowing lump of flesh granting passive undead regeneration."),
    "tumatarau": _spell("Tumatarau", "embalmer", 62, 30, 2, 0, "unholy", desc="Creates a glowing lump of flesh empowering undead combat reflexes and healing."),
    # High Lich Secret Spells
    "lich_transformation": _spell("Lich Transformation", "high_lich", 92, 60, 4, 0, "unholy"),
    "lich_reincarnate_thrall": _spell("Lich Reincarnate Thrall", "high_lich", 85, 50, 4, 0, "unholy"),
    "lich_blood_mend": _spell("Lich Blood Mend", "high_lich", 88, 20, 2, 0, "unholy", desc="Secret High Lich spell that heals undead familiars by sacrificing caster XP."),

    # Unraveller / Inquisitor
    "dusk_brand": _spell("Dusk Brand", "unraveller", 54, 24, 2, 6, "unholy"),
    "soul_flay": _spell("Soul Flay", "unraveller", 60, 28, 2, 0, "psionic"),
    "iron_penance": _spell("Iron Penance", "harmer", 58, 26, 2, 6, "physical"),
    "torment_seal": _spell("Torment Seal", "magical_torturer", 62, 30, 2, 8, "unholy"),
    "blood_tithe": _spell("Blood Tithe", "sacrificer", 64, 20, 2, 6, "unholy"),
    "sacrificial_rite": _spell("Sacrificial Rite", "sacrificer", 70, 34, 3, 0, "unholy"),
    "anathema": _spell("Anathema", "servant_of_lloth", 76, 38, 3, 8, "unholy"),

    # Psychics & Witch
    "clairvoyance": _spell("Clairvoyance", "psychics", 36, 16, 2, 10, "psionic"),
    "mind_lance": _spell("Mind Lance", "psychics", 62, 28, 2, 0, "psionic"),
    "ethereal_shield": _spell("Ethereal Shield", "psychics", 52, 24, 2, 12, "psionic"),
    "dream_of_delaeus": _spell("Dream of Delaeus", "mystics", 60, 28, 2, 10, "psionic"),
    "cytokinesis": _spell("Cytokinesis", "telekinetics", 64, 30, 2, 0, "psionic"),
    "diffuse_magic": _spell("Diffuse Magic", "telekinetics", 58, 26, 2, 6, "magical"),
    "charge_broom": _spell("Charge Broom", "witch", 38, 18, 2, 15, "magical"),
    "create_ethereal_talisman": _spell("Create Ethereal Talisman", "witch", 54, 28, 3, 0, "magical"),
    "charge_talisman": _spell("Charge Talisman", "talisman_magic", 62, 30, 2, 12, "magical"),
    "augment": _spell("Augment", "cauldron_magic", 56, 26, 2, 10, "magical"),

    # Freestanding Spells (Enchanter & Navigator)
    "enchant_armor": _spell("Enchant Armor", "enchanter", 54, 28, 3, 0, "magical"),
    "empower_weapon": _spell("Empower Weapon", "enchanter", 58, 30, 3, 0, "magical"),
    "enlarge_weapon": _spell("Enlarge Weapon", "enchanter", 44, 22, 2, 0, "magical"),
    "shrink_weapon": _spell("Shrink Weapon", "enchanter", 44, 22, 2, 0, "magical"),
    "identify_item": _spell("Identify", "enchanter", 34, 14, 1, 0, "magical"),
    "protect_armor": _spell("Protect Armor", "master_enchanter", 64, 34, 3, 0, "magical"),
    "strengthen_armor": _spell("Strengthen Armor", "master_enchanter", 66, 34, 3, 0, "magical"),
    "remove_enchantment": _spell("Remove Enchantment", "master_enchanter", 50, 26, 2, 0, "magical"),
    "create_navigation_stone": _spell("Create Navigation Stone", "navigator", 56, 32, 3, 0, "magical"),
    "word_of_recall": _spell("Word of Recall", "navigator", 42, 24, 2, 0, "magical"),
    "guild_portal": _spell("Guild Portal", "navigator", 48, 28, 2, 6, "magical"),
    "heavy_weight": _spell("Heavy Weight", "navigator", 40, 20, 2, 8, "physical"),
    "create_shimmering_portal": _spell("Create Shimmering Portal", "master_navigator", 68, 40, 3, 10, "magical"),
    "party_summon": _spell("Party Summon", "master_navigator", 66, 38, 3, 0, "magical"),
    "call_beacon": _spell("Call Beacon", "master_navigator", 54, 26, 2, 12, "magical"),
}


# ======================================================================
# 5. Snoop Necromancer Deep Specification
# ======================================================================

SNOOP_NECROMANCER_SPEC: dict[str, Any] = {
    "designer_tribute": "Original HOLM recreation inspired by Snoop's classic intricate Necromancer design.",
    "resources": ["preserved_corpses", "bone_shards", "soul_essence", "familiar_xp"],
    "familiar_training_rule": "Undead familiars require only XP to train skills and study spells, never gold.",
    "reincarnate_warning": "Undead familiars perish if the Necromancer reincarnates without saving them first.",
    "familiars": {
        "walking_dead": {"max_level": 35, "start_level": 1, "skill_learn_pct": 30, "spell_learn_pct": 0, "equipment": "none", "role": "starter fodder"},
        "skeletal_warrior": {"max_level": 40, "start_level": 1, "skill_learn_pct": 32, "spell_learn_pct": 0, "equipment": "weapons", "role": "melee skirmisher"},
        "skeletal_mage": {"max_level": 40, "start_level": 1, "skill_learn_pct": 0, "spell_learn_pct": 32, "equipment": "none", "role": "minor caster"},
        "zombie": {"max_level": 60, "start_level": 10, "skill_learn_pct": 56, "spell_learn_pct": 48, "equipment": "armor_only", "role": "disease infector"},
        "abomination": {"max_level": 75, "start_level": 10, "skill_learn_pct": 80, "spell_learn_pct": 0, "equipment": "weapons_only", "role": "heavy tank (requires Combine Corpses)"},
        "mummy": {"max_level": 75, "start_level": 10, "skill_learn_pct": 80, "spell_learn_pct": 0, "equipment": "armor_only", "role": "damage martial artist"},
        "wraith": {"max_level": 75, "start_level": 10, "skill_learn_pct": 88, "spell_learn_pct": 72, "equipment": "armor_and_weapons", "role": "damage blaster"},
        "vampire": {"max_level": 75, "start_level": 10, "skill_learn_pct": 60, "spell_learn_pct": 60, "equipment": "armor_and_weapons", "role": "damage warrior"},
    },
    "flesh_molding_rituals": {
        "parenga": {"bonus": "strength", "requires": "preserved_corpse"},
        "roro": {"bonus": "constitution", "requires": "preserved_corpse"},
        "torkaha": {"bonus": "melee_fire_damage", "requires": "preserved_corpse"},
        "kaha_o_tunana": {"bonus": "elemental_resistances", "requires": "preserved_corpse"},
        "pupuhi": {"bonus": "eat_corpses", "requires": "preserved_corpse"},
        "tauoranga": {"bonus": "passive_healing", "requires": "preserved_corpse"},
        "tumatarau": {"bonus": "combat_healing_and_reflexes", "requires": "preserved_corpse"},
    },
    "high_lich": {
        "unlock_condition": "Max Necromancer guild rank plus Lich Transformation ritual.",
        "staff_polarity_flip": "Guild staff flips from negative stat penalties to strong positive bonuses upon completion.",
        "secret_spells": ["lich_reincarnate_thrall", "lich_blood_mend"],
    },
}


# ======================================================================
# 6. Mastery-to-Ability Links (All 49 Mastery Skills Wired to Targets)
# ======================================================================

def _mlink(
    targets: list[str],
    power_mult: float = 0.0,
    mana_cost_mult: float = 0.0,
    cast_rounds_delta: float = 0.0,
    duration_mult: float = 0.0,
    resist_penetration: float = 0.0,
    crit_chance_bonus: float = 0.0,
    misfire_reduction: float = 0.0,
    applies_to_all_spells: bool = False,
    note: str = "",
) -> dict[str, Any]:
    return {
        "targets": list(targets),
        "applies_to_all_spells": applies_to_all_spells,
        "effects": {
            "power_mult": float(power_mult),
            "mana_cost_mult": float(mana_cost_mult),
            "cast_rounds_delta": float(cast_rounds_delta),
            "duration_mult": float(duration_mult),
            "resist_penetration": float(resist_penetration),
            "crit_chance_bonus": float(crit_chance_bonus),
            "misfire_reduction": float(misfire_reduction),
        },
        "note": note,
    }


MASTERY_LINKS: dict[str, dict[str, Any]] = {
    "weaponmaster": _mlink(
        ["attack", "strike", "cleave", "sunder_blow", "charge", "impale", "blade_dance", "deathblow"],
        power_mult=0.35, crit_chance_bonus=0.14, misfire_reduction=0.02,
        note="Raises physical weapon power and critical strike rate across Fighter techniques.",
    ),
    "mastery_of_rage": _mlink(
        ["cry_of_the_berserker", "resist_pain", "bladed_fury", "cleave", "sunder_blow", "unbalancing_blow"],
        power_mult=0.40, duration_mult=0.35, crit_chance_bonus=0.12,
        note="Amplifies Berserker fury damage, duration, and critical blows.",
    ),
    "mastery_of_defense": _mlink(
        ["parry", "shield_wall", "iron_stance", "biofeedback"],
        power_mult=0.30, duration_mult=0.50,
        note="Extends defensive stance duration and hardens shield absorption.",
    ),
    "mastery_of_arms": _mlink(
        ["charge", "impale", "singing_blade", "blade_dance", "deathblow"],
        power_mult=0.36, resist_penetration=0.18, crit_chance_bonus=0.15,
        note="Sharpens Knight and Blade Dancer armor penetration and lethal strikes.",
    ),
    "fists_of_fury": _mlink(
        ["unarmed_strike", "punch", "kick", "nature_of_the_beast", "toad_leg_power", "fists_of_legend"],
        power_mult=0.38, crit_chance_bonus=0.16,
        note="Accelerates unarmed strikes and boosts martial arts crit rates.",
    ),
    "dragonfist": _mlink(
        ["iron_palm", "fists_of_elements", "tiger_claw", "dragon_possession", "fists_of_legend"],
        power_mult=0.42, resist_penetration=0.20, duration_mult=0.30,
        note="Empowers Dragonfist animal forms and elemental palm strikes.",
    ),
    "mastery_of_chi": _mlink(
        ["focus_chi", "chi_of_yin", "inner_calm", "split_essence", "dragon_possession"],
        power_mult=0.32, duration_mult=0.45, misfire_reduction=0.05,
        note="Deepens chi reserves, extending Mystic Warrior buffs and stability.",
    ),
    "natural_weapon_lore": _mlink(
        ["drumming_limbs", "inner_walls", "infuse_fire_power", "infuse_lightning_power", "magical_growth"],
        power_mult=0.34, mana_cost_mult=-0.18, duration_mult=0.35,
        note="Boosts Woodsman weapon infusions and natural limb strikes.",
    ),
    "mastery_of_beasts": _mlink(
        ["call_for_wolf", "call_for_falcon", "call_for_bear", "call_for_eagle", "call_for_dryad"],
        power_mult=0.35, mana_cost_mult=-0.20, duration_mult=0.50,
        note="Strengthens summoned animal familiars and lowers upkeep mana.",
    ),
    "lore_of_herbs": _mlink(
        ["herb_gathering", "find_herbs", "willow_roots", "regrowth", "camp_lore"],
        power_mult=0.35, mana_cost_mult=-0.15, duration_mult=0.30,
        note="Improves herbal yields, root bindings, and restorative potency.",
    ),
    "quick_chant": _mlink(
        ["fireball", "chain_elemental_bolts", "gem_blast", "cure_light_wounds", "breath_of_magic", "starlight_bolt"],
        cast_rounds_delta=-1.0, mana_cost_mult=-0.10, misfire_reduction=0.05,
        applies_to_all_spells=True,
        note="Shaves casting rounds off spells and smooths incantation flow.",
    ),
    "mastery_of_elements": _mlink(
        ["fireball", "chain_elemental_bolts", "control_elemental_energy", "black_mist", "blue_mist", "green_mist", "body_of_nether"],
        power_mult=0.38, mana_cost_mult=-0.22, resist_penetration=0.18, misfire_reduction=0.08,
        note="Governs core Elemental blasts and mist/nether forms (Mist Form itself scales from Body of Air/Water).",
    ),
    "mastery_of_air": _mlink(
        ["air_shield", "body_of_air", "call_for_storm"],
        power_mult=0.36, mana_cost_mult=-0.20, duration_mult=0.35, misfire_reduction=0.08,
        note="Boosts Air Mage shields, storms, and backlash control.",
    ),
    "mastery_of_earth": _mlink(
        ["earthstaff", "earth_quake"],
        power_mult=0.38, mana_cost_mult=-0.18, resist_penetration=0.16,
        note="Increases Earthstaff conjuration quality and Earth Quake tremor damage.",
    ),
    "mastery_of_fire": _mlink(
        ["flame_blade", "armor_of_flame", "fireball"],
        power_mult=0.40, mana_cost_mult=-0.18, resist_penetration=0.20,
        note="Intensifies Fire Mage burns and flame weapon conjurations.",
    ),
    "mastery_of_water": _mlink(
        ["ice_pick", "body_of_water"],
        power_mult=0.36, mana_cost_mult=-0.20, duration_mult=0.40,
        note="Sharpens Ice Pick conjurations and extends Body of Water.",
    ),
    "mastery_of_lava": _mlink(
        ["mold_lava", "eruption", "magma_boulder", "body_of_nether"],
        power_mult=0.45, mana_cost_mult=-0.20, resist_penetration=0.25, crit_chance_bonus=0.10,
        note="Increases Mold Lava reboot-gear stats and volcanic spell devastation.",
    ),
    "lore_of_the_soil_shaman": _mlink(
        ["gaian_touch", "regrowth", "drain_soil_energy", "call_for_dryad", "call_clouds", "purifying_drizzle"],
        power_mult=0.36, mana_cost_mult=-0.22, duration_mult=0.35,
        note="Amplifies Druid earth-channeling, dryad summons, and storm cleansing.",
    ),
    "crystal_efficiency": _mlink(
        ["gem_blast", "gem_flash", "merge_power_crystals", "drain_power_crystal"],
        power_mult=0.40, mana_cost_mult=-0.28, resist_penetration=0.18,
        note="Maximizes focus-crystal efficiency for dual-damage Gem Blast and crystal merging.",
    ),
    "avian_lore": _mlink(
        ["shape_shift", "call_for_eagle", "call_for_falcon"],
        power_mult=0.30, duration_mult=0.40, crit_chance_bonus=0.10,
        note="Refines avian forms and aerial agility.",
    ),
    "canine_lore": _mlink(
        ["shape_shift", "bite_attack", "call_for_wolf"],
        power_mult=0.34, crit_chance_bonus=0.12,
        note="Boosts canine bite ferocity and pack coordination.",
    ),
    "feline_lore": _mlink(
        ["shape_shift", "claw_attack"],
        power_mult=0.34, crit_chance_bonus=0.15,
        note="Sharpens feline claw strikes and ambush precision.",
    ),
    "ursine_lore": _mlink(
        ["shape_shift", "bite_attack", "claw_attack", "call_for_bear"],
        power_mult=0.38, duration_mult=0.35,
        note="Adds ursine bulk, durability, and heavy mauling power.",
    ),
    "draconian_lore": _mlink(
        ["shape_shift", "caustic_cyclone"],
        power_mult=0.46, mana_cost_mult=-0.18, resist_penetration=0.24,
        note="Unlocks Dragon Lord breath penetration and wyrm-form might.",
    ),
    "mastery_of_evocation": _mlink(
        ["breath_of_magic", "condition_orbit", "acidic_spray", "corrosive_cloud", "cone_of_cold", "electrocution", "force_lance", "prismatic_bolt", "vacuum_implosion", "aether_surge"],
        power_mult=0.44, mana_cost_mult=-0.20, resist_penetration=0.22, crit_chance_bonus=0.12, misfire_reduction=0.08,
        note="Core Evoker mastery scaling all elemental and aetheric artillery spells.",
    ),
    "mastery_of_cosmology": _mlink(
        ["starlight_bolt", "moon_scrying", "crimson_tide", "silver_ward", "umbral_eclipse", "starfall"],
        power_mult=0.42, mana_cost_mult=-0.20, duration_mult=0.35, resist_penetration=0.20,
        note="Aligns Three-Moon spells with celestial conjunctions.",
    ),
    "enhance_abjuration": _mlink(
        ["warding_veil", "mirror_barrier", "disrupt_arcana", "runic_shield"],
        power_mult=0.38, misfire_reduction=0.08,
        note="Increases raw barrier potency and reflective ward strength.",
    ),
    "lengthen_abjuration": _mlink(
        ["warding_veil", "mirror_barrier", "disrupt_arcana", "earthbind", "runic_shield"],
        duration_mult=0.60, mana_cost_mult=-0.15,
        note="Greatly extends Abjurer ward and disruption durations.",
    ),
    "strengthen_abjuration": _mlink(
        ["warding_veil", "earthbind", "runic_shield"],
        power_mult=0.34, resist_penetration=0.16,
        note="Reinforces Abjurer barriers against dispel and heavy impact.",
    ),
    "mastery_of_healing": _mlink(
        ["cure_light_wounds", "encourage_regeneration", "avatar_regeneration", "chant_of_the_high_priest", "reincarnate", "reborn"],
        power_mult=0.42, mana_cost_mult=-0.24, cast_rounds_delta=-1.0, misfire_reduction=0.10,
        note="Reduces healing mana cost and cast time while lifting restoration output.",
    ),
    "enhance_healing": _mlink(
        ["cure_light_wounds", "cleanse_soul", "consecrate_ground", "consecrate_shield", "consecrate_weapon", "dawn_judgment", "armor_of_faith"],
        power_mult=0.36, duration_mult=0.40,
        note="Boosts Weaver consecrations, cleansing, and holy protection.",
    ),
    "mastery_of_undeath": _mlink(
        ["death_rites", "repair_undead", "raise_zombie", "bone_ward", "raise_abomination", "corpse_explosion", "mind_surge", "raise_wraith", "touch_of_decay", "energy_field", "raise_vampire", "siphon_life", "lich_transformation", "lich_reincarnate_thrall", "lich_blood_mend"],
        power_mult=0.42, mana_cost_mult=-0.22, duration_mult=0.35, resist_penetration=0.22, misfire_reduction=0.08,
        note="Governs Snoop Necromancer thrall raising, Touch of Decay penetration, and High Lich rites.",
    ),
    "mastery_of_mummification": _mlink(
        ["preserve_corpse", "combine_corpses", "raise_mummy", "parenga", "roro", "torkaha", "kaha_o_tunana", "pupuhi", "tauoranga", "tumatarau"],
        power_mult=0.44, mana_cost_mult=-0.20, duration_mult=0.45,
        note="Amplifies preserved-corpse flesh-molding rituals and Mummy thrall potency.",
    ),
    "mastery_of_inquisition": _mlink(
        ["dusk_brand", "soul_flay", "iron_penance", "torment_seal", "blood_tithe", "sacrificial_rite", "anathema"],
        power_mult=0.40, mana_cost_mult=-0.18, duration_mult=0.35, resist_penetration=0.22,
        note="Deepens Unraveller curses, anti-healing seals, and blood sacrifices.",
    ),
    "mental_tide": _mlink(
        ["mind_lance", "cytokinesis", "diffuse_magic", "clairvoyance", "ethereal_shield"],
        power_mult=0.38, mana_cost_mult=-0.22, resist_penetration=0.20,
        note="Drives Psionic offense and telekinetic force efficiency.",
    ),
    "lore_of_the_elders": _mlink(
        ["mind_lance", "diffuse_magic", "augment", "clairvoyance"],
        power_mult=0.34, duration_mult=0.35, misfire_reduction=0.08,
        note="Stabilizes elder psychic rites and arcane diffusion.",
    ),
    "dreamweaving_lore": _mlink(
        ["dream_of_delaeus", "clairvoyance"],
        power_mult=0.40, duration_mult=0.50, mana_cost_mult=-0.18,
        note="Extends Oneiromancer dream buffs and visions.",
    ),
    "lore_of_the_watchers": _mlink(
        ["ethereal_shield", "clairvoyance"],
        power_mult=0.34, duration_mult=0.45,
        note="Hardens nocturnal shields and watch-wards.",
    ),
    "brewing_lore": _mlink(
        ["augment", "brew_festival_mead", "mix_firebreath_flask", "pour_stout_round"],
        power_mult=0.38, duration_mult=0.40,
        note="Improves Witch cauldron brews and Bartender tavern flasks.",
    ),
    "talisman_ceremonies": _mlink(
        ["create_ethereal_talisman", "charge_talisman", "charge_broom"],
        power_mult=0.42, mana_cost_mult=-0.22, duration_mult=0.45,
        note="Increases talisman charge capacity and ritual reliability.",
    ),
    "mastery_of_song": _mlink(
        ["warsong", "hymn_of_enlightenment", "glory_of_kreativ", "please_audience", "blade_juggle"],
        power_mult=0.38, duration_mult=0.45,
        note="Amplifies Bardic party hymns, warsongs, and pub audience pull.",
    ),
    "storytelling": _mlink(
        ["allegory_of_athol", "epic_of_endowment", "please_audience"],
        power_mult=0.36, duration_mult=0.50,
        note="Deepens Minstrel legends and crowd fascination.",
    ),
    "mastery_of_shadows": _mlink(
        ["backstab", "throat_strike", "shadowstep", "awaken_shadow", "split_shadow", "honed_perception", "sharpen_weapon"],
        power_mult=0.42, crit_chance_bonus=0.18, resist_penetration=0.18,
        note="Raises stealth ambush damage, throat-strike crits, and shadow clones.",
    ),
    "mastery_of_forging": _mlink(
        ["repair_equipment", "forge_weapon", "temper_steel", "armorsmithing"],
        power_mult=0.40, duration_mult=0.35, crit_chance_bonus=0.12,
        note="Improves Blacksmith repair ceilings, weapon forging, and masterwork rolls.",
    ),
    "mastery_of_enchantment": _mlink(
        ["enchant_armor", "empower_weapon", "enlarge_weapon", "shrink_weapon", "protect_armor", "strengthen_armor", "remove_enchantment", "identify_item"],
        power_mult=0.42, mana_cost_mult=-0.22, misfire_reduction=0.10,
        note="Increases Enchanter armor/weapon stat bonuses and prevents fizzles.",
    ),
    "mastery_of_navigation": _mlink(
        ["create_navigation_stone", "word_of_recall", "guild_portal", "create_shimmering_portal", "party_summon", "call_beacon", "heavy_weight", "survey_room", "chart_region", "deep_mapping"],
        power_mult=0.38, mana_cost_mult=-0.25, duration_mult=0.40, misfire_reduction=0.10,
        note="Improves Lodestone color/charge tier, portal stability, and chalk sigil anchoring.",
    ),
    "mastery_of_alchemy": _mlink(
        ["distill_healing_potion", "alchemical_identify", "graft_undead_bomb", "brew_elixir"],
        power_mult=0.42, duration_mult=0.35, crit_chance_bonus=0.12,
        note="Boosts Alchemist potion potency and Undead Bomb holy blast damage.",
    ),
    "mastery_of_poisons": _mlink(
        ["distill_venom", "coat_blade_poison", "craft_gas_vial", "venom_coat", "corrosive_cloud"],
        power_mult=0.40, duration_mult=0.40, resist_penetration=0.20,
        note="Makes blade venoms and gas vials deadlier and harder to resist.",
    ),
    "mastery_of_traps": _mlink(
        ["set_snare_trap", "corrupt_lodestone", "disarm_mechanism", "tripwire_ambush"],
        power_mult=0.42, duration_mult=0.35, crit_chance_bonus=0.14,
        note="Improves Trap Assassin snare lethality and Corrupted Lodestone lock-on.",
    ),
}


# ======================================================================
# 7. Cross-Skill Synergies
# ======================================================================

CROSS_SKILL_SYNERGIES: list[dict[str, Any]] = [
    {
        "id": "body_of_air_water_mist_form",
        "name": "Vapor Body Resonance",
        "required_skills": {"mist_form": 40, "body_of_air": 50, "body_of_water": 50},
        "target_abilities": ["mist_form", "black_mist"],
        "power_mult_bonus": 0.25,
        "duration_mult_bonus": 0.30,
        "note": "Mist Form scales directly from Body of Air and Body of Water mastery.",
    },
    {
        "id": "call_clouds_purifying_drizzle",
        "name": "Cloudburst Purge",
        "required_skills": {"call_clouds": 40, "purifying_drizzle": 40},
        "target_abilities": ["purifying_drizzle"],
        "power_mult_bonus": 0.30,
        "duration_mult_bonus": 0.20,
        "note": "Active room clouds amplify Purifying Drizzle strip potency.",
    },
    {
        "id": "focus_crystal_gem_blast",
        "name": "Shining Purple Focus",
        "required_skills": {"merge_power_crystals": 50, "gem_blast": 50},
        "target_abilities": ["gem_blast", "gem_flash"],
        "power_mult_bonus": 0.28,
        "duration_mult_bonus": 0.0,
        "note": "High-grade merged power crystals supercharge dual-type Gem Blast.",
    },
    {
        "id": "touch_of_decay_corpse_explosion",
        "name": "Rotting Detonation",
        "required_skills": {"touch_of_decay": 50, "corpse_explosion": 50},
        "target_abilities": ["corpse_explosion"],
        "power_mult_bonus": 0.32,
        "duration_mult_bonus": 0.0,
        "note": "Stacked Touch of Decay vulnerabilities multiply Corpse Explosion fallout.",
    },
    {
        "id": "preserve_corpse_flesh_molding",
        "name": "Embalmer's Graft",
        "required_skills": {"preserve_corpse": 50, "mastery_of_mummification": 50},
        "target_abilities": ["parenga", "roro", "torkaha", "kaha_o_tunana", "pupuhi", "tauoranga", "tumatarau"],
        "power_mult_bonus": 0.25,
        "duration_mult_bonus": 0.25,
        "note": "Well-preserved corpses yield denser glowing flesh lumps for thrall molding.",
    },
    {
        "id": "mold_lava_mist_form",
        "name": "Steaming Magma Harness",
        "required_skills": {"mold_lava": 50, "mist_form": 50},
        "target_abilities": ["mold_lava", "eruption"],
        "power_mult_bonus": 0.20,
        "duration_mult_bonus": 0.15,
        "note": "Lava-forged equipment remains usable inside Mist Form without dissolving.",
    },
    {
        "id": "chalk_sigil_lodestone",
        "name": "Chalk Sigil Anchor",
        "required_skills": {"create_navigation_stone": 60, "survey_room": 40},
        "target_abilities": ["create_navigation_stone", "word_of_recall"],
        "power_mult_bonus": 0.20,
        "duration_mult_bonus": 0.35,
        "note": "Binds a Lodestone to a chalk sigil drawn on the floor for the entire reboot.",
    },
    {
        "id": "trap_corrupt_lodestone",
        "name": "Banishment Snare",
        "required_skills": {"corrupt_lodestone": 50, "set_snare_trap": 50},
        "target_abilities": ["corrupt_lodestone"],
        "power_mult_bonus": 0.28,
        "duration_mult_bonus": 0.0,
        "note": "Conceals a 3-second Corrupted Trap Lodestone inside a physical snare.",
    },
    {
        "id": "alchemist_undead_bomb",
        "name": "Sanctified Volatile Flask",
        "required_skills": {"distill_healing_potion": 50, "graft_undead_bomb": 50},
        "target_abilities": ["graft_undead_bomb"],
        "power_mult_bonus": 0.30,
        "duration_mult_bonus": 0.0,
        "note": "High-purity healing drafts produce devastating room-wide Undead Bombs.",
    },
    {
        "id": "bartender_bard_round",
        "name": "Tavern Encore",
        "required_skills": {"brew_festival_mead": 40, "warsong": 40},
        "target_abilities": ["warsong", "please_audience", "glory_of_kreativ"],
        "power_mult_bonus": 0.22,
        "duration_mult_bonus": 0.25,
        "note": "Festival mead boosts Bardic crowd sway and City Reputation gigs.",
    },
    {
        "id": "enchanter_blacksmith_temper",
        "name": "Runed Temper",
        "required_skills": {"temper_steel": 50, "empower_weapon": 50},
        "target_abilities": ["temper_steel", "empower_weapon"],
        "power_mult_bonus": 0.26,
        "duration_mult_bonus": 0.20,
        "note": "Freshly tempered steel holds Enchanter weapon runes with higher stability.",
    },
    {
        "id": "shadowstep_backstab",
        "name": "Silent Opening",
        "required_skills": {"shadowstep": 50, "backstab": 50},
        "target_abilities": ["backstab", "throat_strike"],
        "power_mult_bonus": 0.28,
        "duration_mult_bonus": 0.0,
        "note": "Stepping out of shadow guarantees a cleaner opening-breath strike.",
    },
]


# ======================================================================
# 8. Reboot-Bound Conjured / Forged Gear (Lava Mage & Elemental Gamma)
# ======================================================================

REBOOT_BOUND_GEAR: dict[str, dict[str, Any]] = {
    "lava_greatsword": {
        "name": "Volcanic Obsidian Greatsword",
        "guild": "lava_mage",
        "source_ability": "mold_lava",
        "slot": "weapon",
        "weight_kg": 4.2,
        "damage_bonus": 42,
        "ac_bonus": 0,
        "stat_bonuses": {"str": 6, "con": 4},
        "reboot_bound": True,
        "usable_in_mist_form": True,
        "crumbles_msg": "Your Volcanic Obsidian Greatsword cools and crumbles into warm grey ash.",
    },
    "lava_breastplate": {
        "name": "Cinder-Forged Lava Breastplate",
        "guild": "lava_mage",
        "source_ability": "mold_lava",
        "slot": "torso",
        "weight_kg": 9.5,
        "damage_bonus": 0,
        "ac_bonus": 34,
        "stat_bonuses": {"con": 8, "hpr": 10},
        "reboot_bound": True,
        "usable_in_mist_form": True,
        "crumbles_msg": "Your Cinder-Forged Lava Breastplate fractures and turns to dust as the tide resets.",
    },
    "lava_helm": {
        "name": "Magma-Crowned Helm",
        "guild": "lava_mage",
        "source_ability": "mold_lava",
        "slot": "head",
        "weight_kg": 2.4,
        "damage_bonus": 0,
        "ac_bonus": 18,
        "stat_bonuses": {"int": 5, "wis": 4},
        "reboot_bound": True,
        "usable_in_mist_form": True,
        "crumbles_msg": "Your Magma-Crowned Helm flakes away into fine volcanic ash.",
    },
    "lava_shield": {
        "name": "Basalt Bulwark Shield",
        "guild": "lava_mage",
        "source_ability": "mold_lava",
        "slot": "shield",
        "weight_kg": 5.0,
        "damage_bonus": 0,
        "ac_bonus": 26,
        "stat_bonuses": {"con": 5, "sta": 5},
        "reboot_bound": True,
        "usable_in_mist_form": True,
        "crumbles_msg": "Your Basalt Bulwark Shield turns to dry ash on reboot.",
    },
    "earthstaff": {
        "name": "Conjured Earthstaff",
        "guild": "earth_mage",
        "source_ability": "earthstaff",
        "slot": "weapon",
        "weight_kg": 3.1,
        "damage_bonus": 30,
        "ac_bonus": 6,
        "stat_bonuses": {"con": 4, "int": 4},
        "reboot_bound": True,
        "usable_in_mist_form": True,
        "crumbles_msg": "Your Conjured Earthstaff dissolves back into loose gravel.",
    },
    "ice_pick": {
        "name": "Conjured Glacier Pick",
        "guild": "water_mage",
        "source_ability": "ice_pick",
        "slot": "weapon",
        "weight_kg": 2.0,
        "damage_bonus": 28,
        "ac_bonus": 0,
        "stat_bonuses": {"dex": 4, "int": 4},
        "reboot_bound": True,
        "usable_in_mist_form": True,
        "crumbles_msg": "Your Conjured Glacier Pick melts into a puddle of cold water.",
    },
    "air_shield": {
        "name": "Conjured Gale Shield",
        "guild": "air_mage",
        "source_ability": "air_shield",
        "slot": "shield",
        "weight_kg": 0.5,
        "damage_bonus": 0,
        "ac_bonus": 20,
        "stat_bonuses": {"dex": 5, "spr": 6},
        "reboot_bound": True,
        "usable_in_mist_form": True,
        "crumbles_msg": "Your Conjured Gale Shield scatters into a passing breeze.",
    },
    "flame_blade": {
        "name": "Conjured Flame Blade",
        "guild": "fire_mage",
        "source_ability": "flame_blade",
        "slot": "weapon",
        "weight_kg": 1.8,
        "damage_bonus": 34,
        "ac_bonus": 0,
        "stat_bonuses": {"int": 5, "str": 3},
        "reboot_bound": True,
        "usable_in_mist_form": True,
        "crumbles_msg": "Your Conjured Flame Blade gutters out into drifting cinders.",
    },
}


def create_reboot_gear(gear_slug: str, mastery_pct: float = 50.0) -> dict[str, Any]:
    """Instantiate a reboot-bound conjured/forged item scaled by mastery."""
    if gear_slug not in REBOOT_BOUND_GEAR:
        raise KeyError(f"Unknown reboot-bound gear: {gear_slug}")
    template = REBOOT_BOUND_GEAR[gear_slug]
    scale = 1.0 + max(0.0, min(125.0, float(mastery_pct))) / 250.0
    item = {
        "slug": gear_slug,
        "name": template["name"],
        "guild": template["guild"],
        "source_ability": template["source_ability"],
        "slot": template["slot"],
        "weight_kg": template["weight_kg"],
        "damage_bonus": round(template["damage_bonus"] * scale),
        "ac_bonus": round(template["ac_bonus"] * scale),
        "stat_bonuses": {k: round(v * scale) for k, v in template["stat_bonuses"].items()},
        "reboot_bound": True,
        "usable_in_mist_form": template["usable_in_mist_form"],
        "crumbles_msg": template["crumbles_msg"],
    }
    return item


def expire_reboot_gear(inventory: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Run at the Three-Moon Submersion reboot.
    Returns (surviving_items, crumbled_items) where every item with
    reboot_bound=True turns to ash and is removed from inventory.
    """
    surviving: list[dict[str, Any]] = []
    crumbled: list[dict[str, Any]] = []
    for item in inventory:
        if item.get("reboot_bound", False):
            crumbled.append(item)
        else:
            surviving.append(item)
    return surviving, crumbled


# ======================================================================
# 9. Guild Services: NPC Guild Master Fallback vs. Player Pricing
# ======================================================================

GUILD_SERVICES: dict[str, dict[str, Any]] = {
    "blacksmith_repair": {
        "name": "Equipment Repair",
        "guild": "blacksmith",
        "ability": "repair_equipment",
        "npc_fallback": True,
        "npc_gold": 120,
        "player_typical_gold": 45,
        "friend_free_allowed": True,
        "note": "Solo players can pay the Valenholm Blacksmith Guild Master full gold; player Blacksmiths undercut or repair free.",
    },
    "blacksmith_temper": {
        "name": "Weapon Steel Tempering",
        "guild": "blacksmith",
        "ability": "temper_steel",
        "npc_fallback": True,
        "npc_gold": 250,
        "player_typical_gold": 90,
        "friend_free_allowed": True,
        "note": "NPC Guild Master charges premium rates; player Blacksmiths scale quality with Mastery of Forging.",
    },
    "enchanter_armor_enchant": {
        "name": "Armor Enchantment (Power / Speed / Wit)",
        "guild": "enchanter",
        "ability": "enchant_armor",
        "npc_fallback": True,
        "npc_gold": 380,
        "player_typical_gold": 140,
        "friend_free_allowed": True,
        "note": "Enchanter Guild Master charges full gold fallback; player Enchanters are cheaper and stronger at high mastery.",
    },
    "enchanter_weapon_empower": {
        "name": "Weapon Empowerment",
        "guild": "enchanter",
        "ability": "empower_weapon",
        "npc_fallback": True,
        "npc_gold": 420,
        "player_typical_gold": 160,
        "friend_free_allowed": True,
        "note": "NPC fallback available at steep markup.",
    },
    "enchanter_identify": {
        "name": "Arcane Item Identification",
        "guild": "enchanter",
        "ability": "identify_item",
        "npc_fallback": True,
        "npc_gold": 80,
        "player_typical_gold": 25,
        "friend_free_allowed": True,
        "note": "Identifies item stats, resistances, and hidden curses.",
    },
    "alchemist_identify": {
        "name": "Alchemical Potion & Reagent Identify",
        "guild": "alchemist",
        "ability": "alchemical_identify",
        "npc_fallback": True,
        "npc_gold": 75,
        "player_typical_gold": 20,
        "friend_free_allowed": True,
        "note": "Identifies unknown potions, venoms, and reagents.",
    },
    "alchemist_potion_brew": {
        "name": "Custom Potion Distillation",
        "guild": "alchemist",
        "ability": "distill_healing_potion",
        "npc_fallback": True,
        "npc_gold": 150,
        "player_typical_gold": 55,
        "friend_free_allowed": True,
        "note": "NPC Alchemist sells standard drafts; player Alchemists brew stronger masterwork flasks for less.",
    },
    "navigator_lodestone_craft": {
        "name": "Lodestone Creation",
        "guild": "navigator",
        "ability": "create_navigation_stone",
        "npc_fallback": True,
        "npc_gold": 300,
        "player_typical_gold": 110,
        "friend_free_allowed": True,
        "note": "Requires a gemstone; player Navigators yield higher color charge tiers for lower fee.",
    },
    "bartender_festival_round": {
        "name": "Festival Mead Round",
        "guild": "bartender",
        "ability": "brew_festival_mead",
        "npc_fallback": True,
        "npc_gold": 90,
        "player_typical_gold": 30,
        "friend_free_allowed": True,
        "note": "Tavern NPC charges full price; player Bartenders pour cheaper or free rounds.",
    },
    "healer_reincarnate": {
        "name": "Reincarnate",
        "guild": "healer",
        "ability": "reincarnate",
        "npc_fallback": False,
        "npc_gold": None,
        "player_typical_gold": 200,
        "friend_free_allowed": True,
        "note": "Strictly live-Healer-only. NPC Guild Masters never perform reincarnate.",
    },
    "healer_reborn": {
        "name": "Reborn",
        "guild": "healer",
        "ability": "reborn",
        "npc_fallback": False,
        "npc_gold": None,
        "player_typical_gold": 250,
        "friend_free_allowed": True,
        "note": "Strictly live-Healer-only. NPC Guild Masters never perform reborn.",
    },
}


def quote_guild_service(
    service_slug: str,
    provider: str = "npc",
    player_skill_pct: float = 50.0,
    friend_discount: bool = False,
) -> dict[str, Any]:
    """
    Quote a guild service from either an NPC Guild Master fallback or a live player.
    Enforces that reincarnate and reborn refuse NPC fallback.
    """
    if service_slug not in GUILD_SERVICES:
        raise KeyError(f"Unknown guild service: {service_slug}")
    if provider not in ("npc", "player"):
        raise ValueError("provider must be 'npc' or 'player'")

    svc = GUILD_SERVICES[service_slug]
    if provider == "npc":
        if not svc["npc_fallback"]:
            return {
                "service": service_slug,
                "provider": "npc",
                "allowed": False,
                "gold_cost": None,
                "reason": "Live player Healer required. NPC Guild Masters cannot perform this rite.",
            }
        return {
            "service": service_slug,
            "provider": "npc",
            "allowed": True,
            "gold_cost": int(svc["npc_gold"]),
            "quality_mult": 1.0,
            "reason": "NPC Guild Master fallback pricing.",
        }

    # Live player provider
    pct = max(0.0, min(125.0, float(player_skill_pct)))
    gold = 0 if (friend_discount and svc["friend_free_allowed"]) else int(svc["player_typical_gold"])
    return {
        "service": service_slug,
        "provider": "player",
        "allowed": True,
        "gold_cost": gold,
        "quality_mult": round(1.0 + pct / 200.0, 3),
        "reason": "Free friend service." if gold == 0 else "Player crafter service (cheaper than NPC Guild Master).",
    }


# ======================================================================
# 10. Real Mastery-to-Ability & Synergy Math
# ======================================================================

def _clamp_pct(value: float) -> float:
    return max(0.0, min(125.0, float(value)))


def get_ability(ability_slug: str) -> dict[str, Any]:
    """Look up an ability from WILDCHILD_SPELLS or WILDCHILD_SKILLS."""
    if ability_slug in WILDCHILD_SPELLS:
        return WILDCHILD_SPELLS[ability_slug]
    if ability_slug in WILDCHILD_SKILLS:
        return WILDCHILD_SKILLS[ability_slug]
    raise KeyError(f"Unknown Wildchild ability: {ability_slug}")


def compute_mastery_modifiers(
    ability_slug: str,
    player_skills: dict[str, float],
) -> dict[str, Any]:
    """
    Compute concrete mastery modifiers for a given skill or spell based on
    every governing mastery skill in MASTERY_LINKS.
    Supports standard 0 to 100% and legendary over-cap skills up to 125%.
    """
    ability = get_ability(ability_slug)
    is_spell = ability["kind"] == "spell"

    power_mult = 1.0
    mana_cost_mult = 1.0
    cast_rounds_raw = 0.0
    duration_mult = 1.0
    resist_penetration = 0.0
    crit_chance_bonus = 0.0
    misfire_reduction = 0.0
    applied: list[dict[str, Any]] = []

    for mastery_slug, link in MASTERY_LINKS.items():
        governs = (ability_slug in link["targets"]) or (is_spell and link["applies_to_all_spells"])
        if not governs:
            continue
        pct = _clamp_pct(player_skills.get(mastery_slug, 0.0))
        if pct <= 0.0:
            continue
        ratio = pct / 100.0
        eff = link["effects"]
        power_mult += eff["power_mult"] * ratio
        mana_cost_mult += eff["mana_cost_mult"] * ratio
        cast_rounds_raw += eff["cast_rounds_delta"] * ratio
        duration_mult += eff["duration_mult"] * ratio
        resist_penetration += eff["resist_penetration"] * ratio
        crit_chance_bonus += eff["crit_chance_bonus"] * ratio
        misfire_reduction += eff["misfire_reduction"] * ratio
        applied.append({"mastery": mastery_slug, "pct": pct})

    # Cast rounds delta steps down cleanly at >= 50% mastery
    cast_rounds_delta = int(round(cast_rounds_raw)) if abs(cast_rounds_raw) >= 0.5 else 0

    return {
        "power_mult": round(power_mult, 4),
        "mana_cost_mult": round(max(0.35, mana_cost_mult), 4),
        "cast_rounds_delta": cast_rounds_delta,
        "duration_mult": round(duration_mult, 4),
        "resist_penetration": round(min(0.75, resist_penetration), 4),
        "crit_chance_bonus": round(min(0.50, crit_chance_bonus), 4),
        "misfire_reduction": round(min(0.50, misfire_reduction), 4),
        "applied_masteries": applied,
    }


def evaluate_ability(
    ability_slug: str,
    player_skills: dict[str, float],
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Evaluate an ability's live combat/crafting output combining:
      - Base ability stats
      - Character's trained skill/spell percentage (0 to 125%)
      - All governing mastery modifiers from compute_mastery_modifiers()
      - Active CROSS_SKILL_SYNERGIES
    """
    ability = get_ability(ability_slug)
    ctx = context or {}

    base_pct = _clamp_pct(player_skills.get(ability_slug, 50.0))
    proficiency_mult = 0.50 + (base_pct / 100.0) * 0.50  # 0.50x at 0%, 1.00x at 100%, 1.125x at 125%

    mods = compute_mastery_modifiers(ability_slug, player_skills)

    synergy_power_bonus = 0.0
    synergy_duration_bonus = 0.0
    active_synergies: list[str] = []
    for syn in CROSS_SKILL_SYNERGIES:
        if ability_slug not in syn["target_abilities"]:
            continue
        if all(_clamp_pct(player_skills.get(req, 0.0)) >= min_pct for req, min_pct in syn["required_skills"].items()):
            active_synergies.append(syn["id"])
            synergy_power_bonus += float(syn["power_mult_bonus"])
            synergy_duration_bonus += float(syn["duration_mult_bonus"])

    total_power_mult = mods["power_mult"] + synergy_power_bonus
    total_duration_mult = mods["duration_mult"] + synergy_duration_bonus

    effective_power = round(ability["base_power"] * proficiency_mult * total_power_mult, 2)
    effective_mana_cost = (
        max(1, int(round(ability["mana_cost"] * mods["mana_cost_mult"])))
        if ability["mana_cost"] > 0
        else 0
    )
    effective_cast_rounds = (
        max(1, ability["cast_rounds"] + mods["cast_rounds_delta"])
        if ability["cast_rounds"] > 0
        else 0
    )
    effective_duration_rounds = (
        max(1, int(round(ability["duration_rounds"] * total_duration_mult)))
        if ability["duration_rounds"] > 0
        else 0
    )
    crit_chance = round(min(0.75, ability["base_crit_chance"] + mods["crit_chance_bonus"]), 4)
    misfire_chance = round(max(0.0, ability["base_misfire_chance"] - mods["misfire_reduction"]), 4)

    return {
        "ability": ability_slug,
        "name": ability["name"],
        "kind": ability["kind"],
        "guild": ability["guild"],
        "damage_type": ability["damage_type"],
        "reboot_bound": ability["reboot_bound"],
        "base_skill_pct": base_pct,
        "effective_power": effective_power,
        "effective_mana_cost": effective_mana_cost,
        "effective_ep_cost": ability["ep_cost"],
        "effective_cast_rounds": effective_cast_rounds,
        "effective_duration_rounds": effective_duration_rounds,
        "resist_penetration": mods["resist_penetration"],
        "crit_chance": crit_chance,
        "misfire_chance": misfire_chance,
        "modifiers": mods,
        "active_synergies": active_synergies,
        "context_used": bool(ctx),
    }


# ======================================================================
# 11. Coverage Audit Helper
# ======================================================================

def audit_guild_tree_coverage() -> dict[str, int]:
    """Return exact counts of guilds, sub-guilds, skills, spells, masteries, and synergies."""
    alpha_roots = [k for k, g in WILDCHILD_GUILDS.items() if g["tier"] == 1 and not g["freestanding"]]
    freestanding = [k for k, g in WILDCHILD_GUILDS.items() if g["freestanding"]]
    sub_guilds = [k for k, g in WILDCHILD_GUILDS.items() if g["tier"] > 1]
    necro_guilds = [k for k, g in WILDCHILD_GUILDS.items() if g["alpha_root"] == "necromancer"]
    mastery_skills = [k for k, s in WILDCHILD_SKILLS.items() if s["is_mastery"]]

    return {
        "total_guilds": len(WILDCHILD_GUILDS),
        "alpha_root_guilds": len(alpha_roots),
        "sub_guilds": len(sub_guilds),
        "freestanding_guilds": len(freestanding),
        "skills_count": len(WILDCHILD_SKILLS),
        "spells_count": len(WILDCHILD_SPELLS),
        "total_abilities": len(WILDCHILD_SKILLS) + len(WILDCHILD_SPELLS),
        "mastery_skills_count": len(mastery_skills),
        "mastery_links_count": len(MASTERY_LINKS),
        "cross_skill_synergies_count": len(CROSS_SKILL_SYNERGIES),
        "snoop_necromancer_guilds_count": len(necro_guilds),
        "snoop_necromancer_familiars_count": len(SNOOP_NECROMANCER_SPEC["familiars"]),
        "snoop_necromancer_flesh_rituals_count": len(SNOOP_NECROMANCER_SPEC["flesh_molding_rituals"]),
        "reboot_bound_gear_count": len(REBOOT_BOUND_GEAR),
        "guild_services_count": len(GUILD_SERVICES),
    }
