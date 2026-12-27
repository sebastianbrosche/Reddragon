"""
Alchemy, Poisoncraft, and Bartender crafting and grafting engine for HOLM.

Pure Python (no Evennia imports). Covers:
1. Three crafting disciplines (CRAFTING_GUILDS): bartender, alchemy, poisoncraft.
2. Reagents, recipes, and grafting modifiers (REAGENTS, CRAFT_RECIPES, GRAFT_MODIFIERS).
3. Concoction crafting with skill/mastery scaling, quality tiers, and botch handling.
4. Reagent grafting to transform base drinks, potions, and venoms into hybrids
   and weaponized deliverables (such as healing_potion + sanctified_salt -> undead_bomb).
5. Throwable consumable resolution (healing vials vs undead/living, AoE undead bombs,
   poison/acid/smoke/fire flasks).
"""

import copy

# ---------------------------------------------------------------------------
# 1. Crafting Disciplines
# ---------------------------------------------------------------------------

CRAFTING_GUILDS = {
    "bartender": {
        "key": "bartender",
        "name": "Valenholm Taproom & Bartender Guild",
        "hall_location": "Valenholm Market Quarter, Copper Keg Cellar",
        "primary_skill": "bartending",
        "mastery_skill": "master_mixology",
        "focus": "Tavern drafts, restorative ales, courage spirits, hangover cures, festival charisma drinks, and firebreath flasks.",
        "signature_traits": [
            "Restores stamina and morale alongside modest HP.",
            "Cleanses hangover and potion-sickness penalties.",
            "Boosts pub-gig tips, charisma, and party courage.",
        ],
        "recipes": [
            "spiced_valenholm_ale",
            "ironbelly_stout",
            "morning_clear_tonic",
            "festival_honey_mead",
            "hearthfire_brandy",
            "firebreath_flask",
        ],
    },
    "alchemy": {
        "key": "alchemy",
        "name": "Order of the Crucible (Alchemy Guild)",
        "hall_location": "Valenholm Scholar's Row, Glass Alembic Hall",
        "primary_skill": "alchemy",
        "mastery_skill": "alchemical_mastery",
        "focus": "Healing and mana potions, elemental wards, transmutation oils, Undead Bombs, volatile flasks, and over-cap legendary catalysts.",
        "signature_traits": [
            "Produces tiered restorative potions that double as holy weapons against undead.",
            "Grafts blessed salts and rare shards into splash bombs and hybrid elixirs.",
            "Refines over-cap legendary catalysts for mythic breakthroughs.",
        ],
        "recipes": [
            "minor_healing_potion",
            "healing_potion",
            "greater_healing_potion",
            "mana_draft",
            "frostward_elixir",
            "transmutation_oil",
            "undead_bomb",
            "volatile_acid_flask",
            "hell_kissed_catalyst",
        ],
    },
    "poisoncraft": {
        "key": "poisoncraft",
        "name": "Nightshade Apothecary (Poisoncraft Guild)",
        "hall_location": "Valenholm Old Sewers Annex, Velvet Mortar Den",
        "primary_skill": "poisoncraft",
        "mastery_skill": "venom_mastery",
        "focus": "Blade venoms (bleed, cripple, mana-burn, anti-heal), gas and choking vials, antidote neutralizers, and spider/wyvern toxin refinement.",
        "signature_traits": [
            "Coats weapons with lingering bleed, cripple, mana-burn, and anti-heal venoms.",
            "Distills area-denial choking clouds and rapid-acting antidote serums.",
            "Refines raw spider and wyvern glands into lethal boss-grade toxins.",
        ],
        "recipes": [
            "viper_venom",
            "hobble_cripple_paste",
            "mindleech_toxin",
            "gravechill_antiheal_oil",
            "choking_miasma_vial",
            "widow_antidote_serum",
            "refined_wyvern_venom",
        ],
    },
}


# ---------------------------------------------------------------------------
# 2. Reagents Catalog
# ---------------------------------------------------------------------------

def _reagent(key, name, category, rarity, weight_kg, value_cp, sources, description):
    return {
        "key": key,
        "name": name,
        "category": category,
        "rarity": rarity,
        "weight_kg": float(weight_kg),
        "value_cp": int(value_cp),
        "sources": list(sources),
        "description": description,
    }


REAGENTS = {
    "silverleaf_herb": _reagent(
        "silverleaf_herb", "Silverleaf Herb", "herb", "common", 0.05, 8,
        ["Valenholm Outskirts", "Stony Brook Forest"],
        "Cool, serrated leaves that knit shallow wounds when steeped.",
    ),
    "crystal_water": _reagent(
        "crystal_water", "Crystal Spring Water", "liquid", "common", 0.25, 4,
        ["Valenholm Wells", "Mountain Path"],
        "Clean spring water drawn before dawn for clear alchemical bases.",
    ),
    "sanctified_salt": _reagent(
        "sanctified_salt", "Sanctified Salt", "catalyst", "uncommon", 0.10, 22,
        ["Old Church", "Valenholm Temple Quarter"],
        "Coarse white salt blessed over silver censers; violent when mixed with healing drafts.",
    ),
    "silver_filings": _reagent(
        "silver_filings", "Pure Silver Filings", "catalyst", "uncommon", 0.12, 30,
        ["Valenholm Smiths", "Lynne Mine"],
        "Fine metallic shavings that sear undead flesh and conduct arcane oil.",
    ),
    "frost_moss": _reagent(
        "frost_moss", "Frost Moss", "catalyst", "uncommon", 0.06, 18,
        ["Jagged Peaks", "Highland Keep"],
        "Pale blue lichen that stays cold to the touch and tempers flame.",
    ),
    "void_shard": _reagent(
        "void_shard", "Void Shard", "catalyst", "rare", 0.15, 75,
        ["Mindflayer City", "Abandoned Tower"],
        "A humming sliver of dark crystal that amplifies mana flow at a volatile cost.",
    ),
    "shadow_ash": _reagent(
        "shadow_ash", "Shadow Ash", "catalyst", "uncommon", 0.08, 28,
        ["Sunken Ossuary", "Necropolis"],
        "Soot scraped from cursed braziers; turns simple venoms into wound-rotting oils.",
    ),
    "ember_pepper": _reagent(
        "ember_pepper", "Ember Pepper", "catalyst", "common", 0.04, 14,
        ["Desert Oasis", "Valenholm Spice Stalls"],
        "Wrinkled scarlet pods that ignite high-proof liquor on contact with air.",
    ),
    "valenholm_malt": _reagent(
        "valenholm_malt", "Valenholm Roasted Malt", "grain", "common", 0.30, 6,
        ["Valenholm Market", "Trading Post"],
        "Toasted barley malt forming the backbone of Valenholm tavern ales.",
    ),
    "golden_hops": _reagent(
        "golden_hops", "Golden Hops", "herb", "common", 0.05, 7,
        ["Newbie Valley", "Valenholm Outskirts"],
        "Aromatic cones that steady nerves and brighten heavy brews.",
    ),
    "oak_aged_rum": _reagent(
        "oak_aged_rum", "Oak-Aged Rum", "spirit", "common", 0.40, 18,
        ["Valenholm Docks", "Curly Grubb Inn"],
        "Dark, high-proof cane spirit prized for courage drafts and fire flasks.",
    ),
    "ginger_root": _reagent(
        "ginger_root", "Sharp Ginger Root", "herb", "common", 0.08, 9,
        ["Trading Post", "Cat Jungle"],
        "Pungent root that settles churning stomachs and clears heavy heads.",
    ),
    "honeycomb": _reagent(
        "honeycomb", "Wildflower Honeycomb", "sweetener", "common", 0.15, 12,
        ["Dryad Forest", "Newbie Valley"],
        "Thick amber comb that turns rough mead into a festival crowd-pleaser.",
    ),
    "mint_sprig": _reagent(
        "mint_sprig", "River Mint Sprig", "herb", "common", 0.03, 5,
        ["Stony Brook Forest", "Valenholm Outskirts"],
        "Crisp leaves that cut alcohol bite and soothe potion sickness.",
    ),
    "viper_gland": _reagent(
        "viper_gland", "Viper Venom Gland", "toxin", "common", 0.07, 16,
        ["Old Sewers", "Southern Wastes"],
        "Intact fang sac brimming with fast-acting hemotoxic venom.",
    ),
    "widow_silk_sac": _reagent(
        "widow_silk_sac", "Widow Spider Sac", "toxin", "uncommon", 0.09, 26,
        ["Insect Mound", "Forlorn Forest"],
        "Sticky neurotoxic gland used for crippling pastes and antivenom bases.",
    ),
    "wyvern_stinger": _reagent(
        "wyvern_stinger", "Wyvern Tail Stinger", "toxin", "rare", 0.35, 95,
        ["Wyvern Cave", "Jagged Peaks"],
        "Barbed gland pulsing with corrosive, deep-burning wyvern toxin.",
    ),
    "nightshade_extract": _reagent(
        "nightshade_extract", "Nightshade Extract", "toxin", "uncommon", 0.10, 24,
        ["Forlorn Forest", "Old Sewers"],
        "Bitter purple oil that clouds thoughts and drains arcane reserves.",
    ),
    "sulfur_powder": _reagent(
        "sulfur_powder", "Yellow Sulfur Powder", "mineral", "common", 0.12, 11,
        ["Orc Mine", "Mountain Dungeon"],
        "Acrid mineral dust used in choking bombs and blistering clouds.",
    ),
    "charcoal_dust": _reagent(
        "charcoal_dust", "Activated Charcoal Dust", "mineral", "common", 0.10, 8,
        ["Valenholm Smiths", "Trading Post"],
        "Fine black powder that binds swallowed toxins and thickens smoke.",
    ),
    "corrosive_bile": _reagent(
        "corrosive_bile", "Corrosive Slime Bile", "toxin", "uncommon", 0.20, 25,
        ["Old Sewers", "Mountain Dungeon"],
        "Hissing green ooze that chews through iron plate and boiled leather.",
    ),
    "moon_dew": _reagent(
        "moon_dew", "Three-Moons Dew", "catalyst", "rare", 0.08, 60,
        ["Spirit Temple", "Enchanted Forest"],
        "Luminous dew harvested under aligned moons; amplifies healing and arcane potency.",
    ),
    "hellfire_cinder": _reagent(
        "hellfire_cinder", "Hellfire Cinder", "catalyst", "legendary", 0.20, 240,
        ["Hell", "Underworld"],
        "An ever-glowing ember from the lower planes used to forge over-cap catalysts.",
    ),
    "glass_vial": _reagent(
        "glass_vial", "Thin Glass Vial", "container", "common", 0.05, 3,
        ["Valenholm Market", "Glassblowers"],
        "Light stopper vial designed to drink cleanly or shatter on impact.",
    ),
    "reinforced_flask": _reagent(
        "reinforced_flask", "Reinforced Throwing Flask", "container", "common", 0.15, 10,
        ["Valenholm Market", "Alchemy Guild"],
        "Ribbed 15 cm flask with a wax-sealed wick for pressurized splashes.",
    ),
}


# ---------------------------------------------------------------------------
# 3. Craft Recipes (Bartender, Alchemy, Poisoncraft)
# ---------------------------------------------------------------------------

def _recipe(
    key,
    name,
    guild,
    difficulty,
    reagents,
    category,
    base_potency,
    base_duration_sec,
    tier=1,
    throwable=False,
    aoe=False,
    aoe_radius_m=0.0,
    damage_type=None,
    effects=None,
    description="",
):
    return {
        "key": key,
        "name": name,
        "guild": guild,
        "difficulty": int(difficulty),
        "reagents": dict(reagents),
        "category": category,
        "base_potency": int(base_potency),
        "base_duration_sec": int(base_duration_sec),
        "tier": int(tier),
        "throwable": bool(throwable),
        "aoe": bool(aoe),
        "aoe_radius_m": float(aoe_radius_m),
        "damage_type": damage_type,
        "effects": dict(effects or {}),
        "description": description,
    }


CRAFT_RECIPES = {
    # --- BARTENDER ---
    "spiced_valenholm_ale": _recipe(
        "spiced_valenholm_ale", "Spiced Valenholm Ale", "bartender", 18,
        {"valenholm_malt": 1, "golden_hops": 1, "crystal_water": 1},
        "tavern_draft", base_potency=45, base_duration_sec=180, tier=1,
        effects={"hp_restore": 35, "stamina_restore": 45, "morale_bonus": 5},
        description="Warm amber ale spiced with clove and hops; steadies tired legs between runs.",
    ),
    "ironbelly_stout": _recipe(
        "ironbelly_stout", "Ironbelly Courage Stout", "bartender", 32,
        {"valenholm_malt": 2, "oak_aged_rum": 1, "golden_hops": 1},
        "courage_spirit", base_potency=60, base_duration_sec=300, tier=2,
        effects={"fear_resist_pct": 35, "temp_hp": 50, "con_bonus": 2},
        description="Thick black stout laced with dark rum that steels fighters against terror.",
    ),
    "morning_clear_tonic": _recipe(
        "morning_clear_tonic", "Morning Clear Hangover Cure", "bartender", 24,
        {"ginger_root": 1, "mint_sprig": 1, "crystal_water": 1, "charcoal_dust": 1},
        "hangover_cure", base_potency=50, base_duration_sec=60, tier=1,
        effects={"clears": ["hangover", "drunk", "potion_sickness"], "stamina_restore": 30},
        description="Biting ginger-and-mint draft that wipes away liquor fog and potion nausea.",
    ),
    "festival_honey_mead": _recipe(
        "festival_honey_mead", "Valenholm Festival Honey Mead", "bartender", 36,
        {"honeycomb": 2, "golden_hops": 1, "crystal_water": 1},
        "festival_drink", base_potency=55, base_duration_sec=420, tier=2,
        effects={"cha_bonus": 4, "pub_gig_tip_pct": 25, "party_morale": 10},
        description="Sweet golden mead poured during Valenholm street gigs to loosen coin purses.",
    ),
    "hearthfire_brandy": _recipe(
        "hearthfire_brandy", "Hearthfire Reserve Brandy", "bartender", 45,
        {"oak_aged_rum": 2, "ember_pepper": 1, "honeycomb": 1},
        "courage_spirit", base_potency=70, base_duration_sec=360, tier=2,
        effects={"cold_resist_pct": 30, "fear_resist_pct": 25, "hp_regen_bonus": 8},
        description="Burnished cellar spirit that keeps frostbite out of bones on mountain roads.",
    ),
    "firebreath_flask": _recipe(
        "firebreath_flask", "Bartender's Firebreath Flask", "bartender", 48,
        {"oak_aged_rum": 1, "ember_pepper": 2, "reinforced_flask": 1},
        "throwable_flask", base_potency=75, base_duration_sec=12, tier=2,
        throwable=True, aoe=True, aoe_radius_m=3.0, damage_type="fire",
        effects={"fire_damage": 75, "debuff": "burning", "dot_per_tick": 14, "ticks": 3},
        description="High-proof spiced liquor sealed in a throwing flask that erupts in a 3 m fireball.",
    ),

    # --- ALCHEMY ---
    "minor_healing_potion": _recipe(
        "minor_healing_potion", "Minor Healing Potion", "alchemy", 15,
        {"silverleaf_herb": 1, "crystal_water": 1, "glass_vial": 1},
        "healing_potion", base_potency=60, base_duration_sec=0, tier=1,
        throwable=True, damage_type="holy",
        effects={"heal_hp": 60, "undead_holy_damage": 65},
        description="Clear crimson vial that mends living flesh and sears undead on contact.",
    ),
    "healing_potion": _recipe(
        "healing_potion", "Healing Potion", "alchemy", 35,
        {"silverleaf_herb": 2, "crystal_water": 1, "glass_vial": 1},
        "healing_potion", base_potency=130, base_duration_sec=0, tier=2,
        throwable=True, damage_type="holy",
        effects={"heal_hp": 130, "undead_holy_damage": 140},
        description="Bright ruby restorative draft; shatters in white positive energy against the dead.",
    ),
    "greater_healing_potion": _recipe(
        "greater_healing_potion", "Greater Healing Potion", "alchemy", 60,
        {"silverleaf_herb": 3, "moon_dew": 1, "crystal_water": 1, "glass_vial": 1},
        "healing_potion", base_potency=260, base_duration_sec=0, tier=3,
        throwable=True, damage_type="holy",
        effects={"heal_hp": 260, "undead_holy_damage": 280},
        description="Luminous crimson elixir brewed with Three-Moons Dew for severe wounds or undead foes.",
    ),
    "mana_draft": _recipe(
        "mana_draft", "Clear Mana Draft", "alchemy", 32,
        {"moon_dew": 1, "crystal_water": 1, "glass_vial": 1},
        "mana_potion", base_potency=110, base_duration_sec=0, tier=2,
        effects={"restore_mana": 110},
        description="Cool sapphire draft that refills spent spell reserves.",
    ),
    "frostward_elixir": _recipe(
        "frostward_elixir", "Frostward Resistance Elixir", "alchemy", 44,
        {"frost_moss": 2, "crystal_water": 1, "glass_vial": 1},
        "resistance_draft", base_potency=40, base_duration_sec=300, tier=2,
        effects={"fire_resist_pct": 35, "cold_resist_pct": 35},
        description="Chilled silvery draft that shields skin against both flame and bitter cold.",
    ),
    "transmutation_oil": _recipe(
        "transmutation_oil", "Silveredge Transmutation Oil", "alchemy", 52,
        {"silver_filings": 2, "moon_dew": 1, "glass_vial": 1},
        "transmutation_oil", base_potency=30, base_duration_sec=360, tier=2,
        effects={"weapon_damage_type": "silver_arcane", "bonus_vs_undead_pct": 25},
        description="Quicksilver oil brushed onto steel to bite ghosts, lycanthropes, and stone hide.",
    ),
    "undead_bomb": _recipe(
        "undead_bomb", "Holy Splash Undead Bomb", "alchemy", 55,
        {"sanctified_salt": 2, "silver_filings": 1, "silverleaf_herb": 2, "reinforced_flask": 1},
        "undead_bomb", base_potency=220, base_duration_sec=0, tier=3,
        throwable=True, aoe=True, aoe_radius_m=5.0, damage_type="holy",
        effects={
            "undead_aoe_damage": 220,
            "fragile_cursed_bonus_pct": 30,
            "living_mist_heal": 30,
        },
        description="Pressurized holy restorative bomb that blasts every undead within 5 m and mists living allies.",
    ),
    "volatile_acid_flask": _recipe(
        "volatile_acid_flask", "Volatile Acid Flask", "alchemy", 46,
        {"corrosive_bile": 2, "sulfur_powder": 1, "reinforced_flask": 1},
        "acid_flask", base_potency=95, base_duration_sec=24, tier=2,
        throwable=True, aoe=False, damage_type="acid",
        effects={"acid_damage": 95, "debuff": "armor_shred", "armor_reduction": 18},
        description="Fuming green flask that eats straight through plate seams and shield straps.",
    ),
    "hell_kissed_catalyst": _recipe(
        "hell_kissed_catalyst", "Hell-Kissed Over-Cap Catalyst", "alchemy", 82,
        {"hellfire_cinder": 1, "moon_dew": 2, "void_shard": 1, "reinforced_flask": 1},
        "legendary_catalyst", base_potency=10, base_duration_sec=600, tier=4,
        effects={"overcap_bonus_pct": 10, "cooldown_reduction_pct": 15, "legendary": True},
        description="Seething mythic catalyst capable of pushing a trained skill or spell past racial limits.",
    ),

    # --- POISONCRAFT ---
    "viper_venom": _recipe(
        "viper_venom", "Viper Blade Venom", "poisoncraft", 25,
        {"viper_gland": 1, "glass_vial": 1},
        "blade_venom", base_potency=65, base_duration_sec=240, tier=1,
        throwable=True, damage_type="poison",
        effects={"debuff": "bleed_venom", "dot_per_tick": 16, "ticks": 4},
        description="Thin emerald oil that keeps blade wounds bleeding and burning.",
    ),
    "hobble_cripple_paste": _recipe(
        "hobble_cripple_paste", "Hobble Cripple Paste", "poisoncraft", 38,
        {"widow_silk_sac": 1, "viper_gland": 1, "glass_vial": 1},
        "blade_venom", base_potency=55, base_duration_sec=240, tier=2,
        throwable=True, damage_type="poison",
        effects={"debuff": "crippled", "slow_pct": 30, "dot_per_tick": 10, "ticks": 3},
        description="Thick spider-gland paste that locks tendons and slows counterattacks.",
    ),
    "mindleech_toxin": _recipe(
        "mindleech_toxin", "Mindleech Mana-Burn Venom", "poisoncraft", 48,
        {"nightshade_extract": 2, "viper_gland": 1, "glass_vial": 1},
        "blade_venom", base_potency=75, base_duration_sec=240, tier=2,
        throwable=True, damage_type="poison",
        effects={"debuff": "mana_burn", "mana_drain_per_tick": 22, "dot_per_tick": 12, "ticks": 4},
        description="Violet caster-bane coating that scrambles focus and drains mana every round.",
    ),
    "gravechill_antiheal_oil": _recipe(
        "gravechill_antiheal_oil", "Gravechill Anti-Heal Oil", "poisoncraft", 54,
        {"shadow_ash": 1, "nightshade_extract": 1, "viper_gland": 1, "glass_vial": 1},
        "blade_venom", base_potency=80, base_duration_sec=240, tier=3,
        throwable=True, damage_type="poison",
        effects={"debuff": "anti_heal", "heal_reduction_pct": 55, "dot_per_tick": 15, "ticks": 4},
        description="Cold dark blade oil that spoils healing spells and regenerative hides.",
    ),
    "choking_miasma_vial": _recipe(
        "choking_miasma_vial", "Choking Miasma Gas Vial", "poisoncraft", 44,
        {"sulfur_powder": 2, "charcoal_dust": 1, "nightshade_extract": 1, "reinforced_flask": 1},
        "gas_vial", base_potency=60, base_duration_sec=18, tier=2,
        throwable=True, aoe=True, aoe_radius_m=4.0, damage_type="poison",
        effects={"debuff": "blind_and_choke", "blind_sec": 8, "dot_per_tick": 14, "ticks": 3},
        description="Shatters into a 4 m yellow-black cloud that blinds eyes and seizes lungs.",
    ),
    "widow_antidote_serum": _recipe(
        "widow_antidote_serum", "Widow Antidote Neutralizer", "poisoncraft", 30,
        {"widow_silk_sac": 1, "charcoal_dust": 1, "mint_sprig": 1, "crystal_water": 1},
        "antidote", base_potency=85, base_duration_sec=120, tier=2,
        effects={"clears": ["poison", "bleed_venom", "crippled", "mana_burn", "anti_heal"], "poison_resist_pct": 40},
        description="Chalky pale serum that neutralizes spider, snake, and wyvern toxins fast.",
    ),
    "refined_wyvern_venom": _recipe(
        "refined_wyvern_venom", "Refined Wyvern Toxin", "poisoncraft", 72,
        {"wyvern_stinger": 1, "widow_silk_sac": 1, "corrosive_bile": 1, "glass_vial": 1},
        "blade_venom", base_potency=145, base_duration_sec=300, tier=4,
        throwable=True, damage_type="poison",
        effects={"debuff": "wyvern_rot", "dot_per_tick": 32, "ticks": 5, "armor_reduction": 10},
        description="Distilled amber wyvern venom that boils blood and eats through tough scales.",
    ),
}


# ---------------------------------------------------------------------------
# 4. Grafting Engine Definitions (Base Item + Catalyst -> Hybrid / Weaponized)
# ---------------------------------------------------------------------------

def _graft(
    output_key,
    name,
    base_item_key,
    catalyst_key,
    guild,
    difficulty,
    category,
    base_potency,
    base_duration_sec,
    tier=2,
    instability_pct=0,
    throwable=False,
    aoe=False,
    aoe_radius_m=0.0,
    damage_type=None,
    effects=None,
    description="",
):
    return {
        "output_key": output_key,
        "name": name,
        "base_item_key": base_item_key,
        "catalyst_key": catalyst_key,
        "guild": guild,
        "difficulty": int(difficulty),
        "category": category,
        "base_potency": int(base_potency),
        "base_duration_sec": int(base_duration_sec),
        "tier": int(tier),
        "instability_pct": int(instability_pct),
        "throwable": bool(throwable),
        "aoe": bool(aoe),
        "aoe_radius_m": float(aoe_radius_m),
        "damage_type": damage_type,
        "effects": dict(effects or {}),
        "description": description,
    }


GRAFT_MODIFIERS = {
    ("minor_healing_potion", "sanctified_salt"): _graft(
        "lesser_undead_bomb", "Lesser Undead Bomb",
        "minor_healing_potion", "sanctified_salt", "alchemy", 30,
        "undead_bomb", base_potency=125, base_duration_sec=0, tier=2,
        throwable=True, aoe=True, aoe_radius_m=4.0, damage_type="holy",
        effects={"undead_aoe_damage": 125, "fragile_cursed_bonus_pct": 30, "living_mist_heal": 18},
        description="A hasty holy splash bomb grafted from a minor healing vial and blessed salt.",
    ),
    ("healing_potion", "sanctified_salt"): _graft(
        "undead_bomb", "Holy Splash Undead Bomb",
        "healing_potion", "sanctified_salt", "alchemy", 45,
        "undead_bomb", base_potency=220, base_duration_sec=0, tier=3,
        throwable=True, aoe=True, aoe_radius_m=5.0, damage_type="holy",
        effects={"undead_aoe_damage": 220, "fragile_cursed_bonus_pct": 30, "living_mist_heal": 30},
        description="Sanctified salt pressurizes a healing potion into a radiant AoE bomb that ruins undead.",
    ),
    ("healing_potion", "silver_filings"): _graft(
        "undead_bomb", "Holy Splash Undead Bomb",
        "healing_potion", "silver_filings", "alchemy", 48,
        "undead_bomb", base_potency=230, base_duration_sec=0, tier=3,
        throwable=True, aoe=True, aoe_radius_m=5.0, damage_type="holy",
        effects={"undead_aoe_damage": 230, "fragile_cursed_bonus_pct": 35, "living_mist_heal": 28},
        description="Silver filings suspended in healing draft burst into razor-bright positive energy.",
    ),
    ("greater_healing_potion", "sanctified_salt"): _graft(
        "greater_undead_bomb", "Greater Holy Undead Bomb",
        "greater_healing_potion", "sanctified_salt", "alchemy", 65,
        "undead_bomb", base_potency=380, base_duration_sec=0, tier=4,
        throwable=True, aoe=True, aoe_radius_m=6.0, damage_type="holy",
        effects={"undead_aoe_damage": 380, "fragile_cursed_bonus_pct": 35, "living_mist_heal": 55},
        description="Heavy radiant glass charge that clears crypt packs and bathes living allies in restorative mist.",
    ),
    ("healing_potion", "frost_moss"): _graft(
        "chilled_restorative_tonic", "Chilled Restorative Tonic",
        "healing_potion", "frost_moss", "alchemy", 40,
        "healing_potion", base_potency=145, base_duration_sec=90, tier=2,
        throwable=True, damage_type="holy",
        effects={"heal_hp": 145, "fire_resist_pct": 30, "undead_holy_damage": 145},
        description="Cool blue-red draft that mends wounds and wraps the drinker in brief fire resistance.",
    ),
    ("mana_draft", "void_shard"): _graft(
        "volatile_void_draught", "Volatile Void Draught",
        "mana_draft", "void_shard", "alchemy", 62,
        "mana_potion", base_potency=175, base_duration_sec=120, tier=3,
        instability_pct=28,
        effects={"restore_mana": 175, "void_focus_charges": 2, "spell_power_pct": 18},
        description="Crackling violet mana draught that charges Void Focus at the risk of arcane feedback.",
    ),
    ("viper_venom", "shadow_ash"): _graft(
        "soul_rot_blade_oil", "Soul-Rot Blade Oil",
        "viper_venom", "shadow_ash", "poisoncraft", 50,
        "blade_venom", base_potency=110, base_duration_sec=240, tier=3,
        throwable=True, damage_type="poison",
        effects={"debuff": "soul_rot", "dot_per_tick": 24, "ticks": 4, "heal_reduction_pct": 60},
        description="Ash-darkened venom that eats flesh and blocks enemy healing.",
    ),
    ("spiced_valenholm_ale", "ember_pepper"): _graft(
        "dragonbreath_shot", "Dragonbreath Shot",
        "spiced_valenholm_ale", "ember_pepper", "bartender", 42,
        "throwable_flask", base_potency=90, base_duration_sec=180, tier=2,
        throwable=True, aoe=True, aoe_radius_m=3.5, damage_type="fire",
        effects={"str_bonus": 3, "fire_damage": 90, "debuff": "burning", "dot_per_tick": 16, "ticks": 3},
        description="Fiery Valenholm bar shot granting raw strength or erupting as a thrown flame cone.",
    ),
    ("refined_wyvern_venom", "sulfur_powder"): _graft(
        "blistering_wyvern_bomb", "Blistering Wyvern Bomb",
        "refined_wyvern_venom", "sulfur_powder", "poisoncraft", 75,
        "gas_vial", base_potency=165, base_duration_sec=24, tier=4,
        instability_pct=15, throwable=True, aoe=True, aoe_radius_m=4.5, damage_type="poison",
        effects={"debuff": "wyvern_cloud", "dot_per_tick": 30, "ticks": 4, "armor_reduction": 16},
        description="Pressurized wyvern-and-sulfur bomb that coats a 4.5 m zone in armor-eating venom.",
    ),
    ("frostward_elixir", "hellfire_cinder"): _graft(
        "hell_tempered_ward", "Hell-Tempered Ward Elixir",
        "frostward_elixir", "hellfire_cinder", "alchemy", 80,
        "resistance_draft", base_potency=60, base_duration_sec=360, tier=4,
        instability_pct=20,
        effects={"fire_resist_pct": 55, "cold_resist_pct": 55, "overcap_bonus_pct": 5},
        description="Steaming obsidian draft balancing extreme frost and infernal heat.",
    ),
}


# Index grafted outputs by output_key for lookup in throw_consumable / get_item_spec.
GRAFTED_ITEMS = {}
for _graft_spec in GRAFT_MODIFIERS.values():
    if _graft_spec["output_key"] not in GRAFTED_ITEMS:
        GRAFTED_ITEMS[_graft_spec["output_key"]] = _graft_spec


# ---------------------------------------------------------------------------
# 5. Quality, Scaling, and Backfire Helpers
# ---------------------------------------------------------------------------

QUALITY_TIERS = {
    "flawed": {"potency_mult": 0.75, "duration_mult": 0.80, "label": "Flawed"},
    "standard": {"potency_mult": 1.00, "duration_mult": 1.00, "label": "Standard"},
    "potent": {"potency_mult": 1.25, "duration_mult": 1.20, "label": "Potent"},
    "masterwork": {"potency_mult": 1.50, "duration_mult": 1.45, "label": "Masterwork"},
}

BACKFIRE_PROFILES = {
    "bartender": {
        "kind": "spill_and_singe",
        "self_damage": 8,
        "status": "sticky_fumes",
        "message": "The draft foams over the rim and flares across your knuckles, wasting the batch.",
    },
    "alchemy": {
        "kind": "alchemical_flash",
        "self_damage": 18,
        "status": "alchemical_singed",
        "message": "The alembic cracks with a sharp violet flash, scorching your sleeves and ruining the mix.",
    },
    "poisoncraft": {
        "kind": "venom_prick",
        "self_damage": 15,
        "status": "mild_toxin",
        "message": "A drop of raw toxin splashes onto your wrist with a cold sting; the vial spoils.",
    },
}


def _clamp(value, low, high):
    return max(low, min(high, value))


def _resolve_quality(difficulty, skill_pct, mastery_pct, rng_roll):
    """Determine botch vs flawed/standard/potent/masterwork from skill, mastery, and roll."""
    effective_skill = float(skill_pct) + float(mastery_pct) * 0.45
    margin = effective_skill - float(difficulty)
    roll = _clamp(float(rng_roll), 0.0, 1.0)
    score = (margin / 100.0) + roll
    if score < 0.12:
        return "botch", score
    if score < 0.30:
        return "flawed", score
    if score < 0.75:
        return "standard", score
    if score < 1.05:
        return "potent", score
    return "masterwork", score


def _scale_stats(base_potency, base_duration_sec, quality, skill_pct, mastery_pct):
    tier_info = QUALITY_TIERS[quality]
    skill_bonus = max(0.0, (float(skill_pct) - 50.0)) * 0.004
    mastery_bonus = max(0.0, float(mastery_pct)) * 0.005
    potency_mult = tier_info["potency_mult"] * (1.0 + skill_bonus + mastery_bonus)
    duration_mult = tier_info["duration_mult"] * (1.0 + max(0.0, float(mastery_pct)) * 0.003)
    potency = max(1, int(round(float(base_potency) * potency_mult))) if base_potency > 0 else 0
    duration = int(round(float(base_duration_sec) * duration_mult)) if base_duration_sec > 0 else 0
    return potency, duration, round(potency_mult, 3), round(duration_mult, 3)


def _scale_effects(effects, potency_mult):
    scaled = {}
    numeric_scale_keys = {
        "hp_restore", "stamina_restore", "temp_hp", "heal_hp",
        "undead_holy_damage", "restore_mana", "undead_aoe_damage",
        "living_mist_heal", "acid_damage", "fire_damage", "dot_per_tick",
        "mana_drain_per_tick", "armor_reduction",
    }
    for k, v in effects.items():
        if k in numeric_scale_keys and isinstance(v, (int, float)):
            scaled[k] = max(1, int(round(v * potency_mult)))
        else:
            scaled[k] = copy.deepcopy(v)
    return scaled


# ---------------------------------------------------------------------------
# 6. Core Crafting & Grafting Functions
# ---------------------------------------------------------------------------

def craft_concoction(recipe_key, inventory, skill_pct, mastery_pct=0, rng_roll=0.5):
    """
    Craft a recipe from CRAFT_RECIPES.

    Checks and consumes reagents from inventory (a dict of reagent_key -> qty).
    If reagents are missing, nothing is consumed and ok=False is returned.
    On attempt, rolls quality (flawed, standard, potent, masterwork, or botch),
    scales potency and duration with skill_pct + mastery_pct, and handles backfire cleanly.
    """
    if recipe_key not in CRAFT_RECIPES:
        raise KeyError(f"Unknown crafting recipe: {recipe_key}")

    recipe = CRAFT_RECIPES[recipe_key]
    required = recipe["reagents"]
    missing = {}
    for reagent_key, need_qty in required.items():
        have_qty = int(inventory.get(reagent_key, 0))
        if have_qty < need_qty:
            missing[reagent_key] = need_qty - have_qty

    if missing:
        return {
            "ok": False,
            "reason": "missing_reagents",
            "recipe_key": recipe_key,
            "guild": recipe["guild"],
            "missing": missing,
            "consumed": {},
            "item": None,
            "backfire": None,
            "message": f"Missing reagents to craft {recipe['name']}: {', '.join(sorted(missing))}.",
        }

    consumed = {}
    for reagent_key, need_qty in required.items():
        inventory[reagent_key] = int(inventory.get(reagent_key, 0)) - need_qty
        if inventory[reagent_key] <= 0:
            inventory.pop(reagent_key, None)
        consumed[reagent_key] = need_qty

    quality, score = _resolve_quality(recipe["difficulty"], skill_pct, mastery_pct, rng_roll)

    if quality == "botch":
        bf = dict(BACKFIRE_PROFILES[recipe["guild"]])
        bf["self_damage"] = max(4, int(round(bf["self_damage"] * (1.0 + recipe["tier"] * 0.25))))
        return {
            "ok": False,
            "reason": "botch",
            "recipe_key": recipe_key,
            "guild": recipe["guild"],
            "quality": "botch",
            "score": round(score, 3),
            "consumed": consumed,
            "item": None,
            "backfire": bf,
            "message": bf["message"],
        }

    potency, duration_sec, pot_mult, dur_mult = _scale_stats(
        recipe["base_potency"], recipe["base_duration_sec"], quality, skill_pct, mastery_pct
    )
    scaled_effects = _scale_effects(recipe["effects"], pot_mult)
    label = QUALITY_TIERS[quality]["label"]
    display_name = recipe["name"] if quality == "standard" else f"{label} {recipe['name']}"

    item = {
        "item_key": recipe_key,
        "name": display_name,
        "base_name": recipe["name"],
        "guild": recipe["guild"],
        "category": recipe["category"],
        "tier": recipe["tier"],
        "quality": quality,
        "potency": potency,
        "duration_sec": duration_sec,
        "potency_mult": pot_mult,
        "duration_mult": dur_mult,
        "throwable": recipe["throwable"],
        "aoe": recipe["aoe"],
        "aoe_radius_m": recipe["aoe_radius_m"],
        "damage_type": recipe["damage_type"],
        "effects": scaled_effects,
    }

    return {
        "ok": True,
        "reason": "crafted",
        "recipe_key": recipe_key,
        "guild": recipe["guild"],
        "quality": quality,
        "score": round(score, 3),
        "consumed": consumed,
        "item": item,
        "backfire": None,
        "message": f"You craft a {display_name} ({quality}, potency {potency}).",
    }


def find_graft(base_item_key, catalyst_key):
    """Return the graft specification for (base_item_key, catalyst_key), or None."""
    return GRAFT_MODIFIERS.get((base_item_key, catalyst_key))


def list_grafts_for_item(base_item_key):
    """Return all graft specs that start from base_item_key."""
    return [spec for (base, _cat), spec in GRAFT_MODIFIERS.items() if base == base_item_key]


def graft_concoction(base_item_key, catalyst_key, skill_pct, mastery_pct=0, rng_roll=0.5, inventory=None):
    """
    Combine or graft a base potion, drink, or venom with a catalyst reagent to create
    a hybrid or weaponized concoction (for example healing_potion + sanctified_salt -> undead_bomb).

    If inventory is provided, checks and consumes 1 of base_item_key and 1 of catalyst_key.
    """
    spec = find_graft(base_item_key, catalyst_key)
    if spec is None:
        return {
            "ok": False,
            "reason": "incompatible_graft",
            "base_item_key": base_item_key,
            "catalyst_key": catalyst_key,
            "item": None,
            "backfire": None,
            "message": f"{base_item_key} and {catalyst_key} refuse to bind into a stable graft.",
        }

    consumed = {}
    if inventory is not None:
        missing = {}
        for key in (base_item_key, catalyst_key):
            if int(inventory.get(key, 0)) < 1:
                missing[key] = 1
        if missing:
            return {
                "ok": False,
                "reason": "missing_ingredients",
                "base_item_key": base_item_key,
                "catalyst_key": catalyst_key,
                "missing": missing,
                "consumed": {},
                "item": None,
                "backfire": None,
                "message": f"Missing ingredients for graft: {', '.join(sorted(missing))}.",
            }
        for key in (base_item_key, catalyst_key):
            inventory[key] = int(inventory.get(key, 0)) - 1
            if inventory[key] <= 0:
                inventory.pop(key, None)
            consumed[key] = 1

    quality, score = _resolve_quality(spec["difficulty"], skill_pct, mastery_pct, rng_roll)

    if quality == "botch":
        bf = dict(BACKFIRE_PROFILES[spec["guild"]])
        bf["self_damage"] = max(6, int(round(bf["self_damage"] * (1.2 + spec["instability_pct"] * 0.02))))
        return {
            "ok": False,
            "reason": "botch",
            "base_item_key": base_item_key,
            "catalyst_key": catalyst_key,
            "output_key": spec["output_key"],
            "guild": spec["guild"],
            "quality": "botch",
            "score": round(score, 3),
            "consumed": consumed,
            "item": None,
            "backfire": bf,
            "message": bf["message"],
        }

    potency, duration_sec, pot_mult, dur_mult = _scale_stats(
        spec["base_potency"], spec["base_duration_sec"], quality, skill_pct, mastery_pct
    )
    scaled_effects = _scale_effects(spec["effects"], pot_mult)
    instability = max(0, int(round(spec["instability_pct"] * (1.0 - max(0.0, float(mastery_pct)) * 0.005))))
    label = QUALITY_TIERS[quality]["label"]
    display_name = spec["name"] if quality == "standard" else f"{label} {spec['name']}"

    item = {
        "item_key": spec["output_key"],
        "name": display_name,
        "base_name": spec["name"],
        "guild": spec["guild"],
        "category": spec["category"],
        "tier": spec["tier"],
        "quality": quality,
        "potency": potency,
        "duration_sec": duration_sec,
        "potency_mult": pot_mult,
        "duration_mult": dur_mult,
        "instability_pct": instability,
        "throwable": spec["throwable"],
        "aoe": spec["aoe"],
        "aoe_radius_m": spec["aoe_radius_m"],
        "damage_type": spec["damage_type"],
        "effects": scaled_effects,
        "grafted_from": (base_item_key, catalyst_key),
    }

    return {
        "ok": True,
        "reason": "grafted",
        "base_item_key": base_item_key,
        "catalyst_key": catalyst_key,
        "output_key": spec["output_key"],
        "guild": spec["guild"],
        "quality": quality,
        "score": round(score, 3),
        "consumed": consumed,
        "item": item,
        "backfire": None,
        "message": f"You graft {base_item_key} with {catalyst_key}, creating a {display_name}!",
    }


# ---------------------------------------------------------------------------
# 7. Item Lookup & Throwable Consumable Resolution
# ---------------------------------------------------------------------------

def get_item_spec(item_key):
    """Look up an item spec from CRAFT_RECIPES or GRAFTED_ITEMS."""
    if item_key in CRAFT_RECIPES:
        return CRAFT_RECIPES[item_key]
    if item_key in GRAFTED_ITEMS:
        return GRAFTED_ITEMS[item_key]
    raise KeyError(f"Unknown concoction item: {item_key}")


def list_guild_recipes(guild_key):
    """Return all recipe dicts belonging to guild_key."""
    if guild_key not in CRAFTING_GUILDS:
        raise KeyError(f"Unknown crafting guild: {guild_key}")
    return [CRAFT_RECIPES[k] for k in CRAFTING_GUILDS[guild_key]["recipes"]]


def _is_fragile_or_cursed_undead(target):
    if not target.get("is_undead"):
        return False
    if target.get("is_fragile_undead") or target.get("is_cursed"):
        return True
    tags = {str(t).lower() for t in target.get("tags", ())}
    return bool(tags & {"fragile", "cursed", "skeleton", "wraith", "shade"})


def throw_consumable(item_key, target_profile, room_targets=None, skill_pct=50):
    """
    Resolve throwing a potion, Undead Bomb, poison vial, acid flask, gas bomb,
    or firebreath flask at target_profile (and optional room_targets for AoE).

    Key behaviors:
    - Healing Potion thrown at an Undead target (is_undead=True): deals direct
      positive-energy/holy damage scaled by potion tier and skill_pct.
    - Healing Potion thrown at a living target (is_undead=False): heals them instead.
    - Undead Bomb (lesser_undead_bomb, undead_bomb, greater_undead_bomb): AoE holy burst
      hitting every undead entity in room_targets (with bonus damage vs fragile/cursed
      undead) while leaving living allies unharmed and splashing them with restorative mist.
    - Poison vials, acid flasks, gas/choking vials, firebreath flasks: apply damage,
      DoT, armor shred, blind, or burning debuffs cleanly.
    """
    spec = get_item_spec(item_key)
    if not spec.get("throwable"):
        return {
            "ok": False,
            "reason": "not_throwable",
            "item_key": item_key,
            "item_name": spec["name"],
            "message": f"{spec['name']} is meant to be drunk or applied, not hurled in combat.",
        }

    skill_mult = _clamp(1.0 + (float(skill_pct) - 50.0) * 0.005, 0.70, 1.40)
    category = spec["category"]
    effects = spec["effects"]
    primary_name = target_profile.get("name", "the target")

    targets = list(room_targets) if room_targets is not None else [target_profile]
    if target_profile is not None and not any(t is target_profile for t in targets):
        targets.insert(0, target_profile)

    hits = []
    heals = []
    debuffs_applied = []
    buffs_applied = []
    target_messages = []

    # --- CASE 1: Healing Potions thrown directly ---
    if category == "healing_potion":
        if target_profile.get("is_undead"):
            base_dmg = effects.get("undead_holy_damage", spec["base_potency"])
            tier_bonus = 1.0 + (spec["tier"] - 1) * 0.10
            damage = max(1, int(round(base_dmg * tier_bonus * skill_mult)))
            if _is_fragile_or_cursed_undead(target_profile):
                damage = int(round(damage * 1.15))
            msg = f"The glass vial shatters across {primary_name}'s ribs in a hiss of white light for {damage} holy damage!"
            hits.append({
                "target": primary_name,
                "damage": damage,
                "damage_type": "holy",
                "is_undead": True,
            })
            target_messages.append(msg)
            return {
                "ok": True,
                "item_key": item_key,
                "item_name": spec["name"],
                "mode": "single",
                "damage_type": "holy",
                "primary_target": primary_name,
                "hits": hits,
                "heals": heals,
                "debuffs_applied": debuffs_applied,
                "buffs_applied": buffs_applied,
                "total_damage": damage,
                "total_healed": 0,
                "undead_hit_count": 1,
                "living_misted_count": 0,
                "message": msg,
                "target_messages": target_messages,
            }

        base_heal = effects.get("heal_hp", spec["base_potency"])
        heal_amt = max(1, int(round(base_heal * skill_mult)))
        heals.append({"target": primary_name, "healed": heal_amt, "is_undead": False})
        msg = f"The {spec['name']} bursts in a cool restorative spray over {primary_name}, healing {heal_amt} HP!"
        if effects.get("fire_resist_pct"):
            buffs_applied.append({
                "target": primary_name,
                "buff": "fire_resist",
                "value_pct": effects["fire_resist_pct"],
                "duration_sec": spec["base_duration_sec"],
            })
            msg += f" Frost mist clings to them (+{effects['fire_resist_pct']}% fire resist)."
        target_messages.append(msg)
        return {
            "ok": True,
            "item_key": item_key,
            "item_name": spec["name"],
            "mode": "single",
            "damage_type": "positive",
            "primary_target": primary_name,
            "hits": hits,
            "heals": heals,
            "debuffs_applied": debuffs_applied,
            "buffs_applied": buffs_applied,
            "total_damage": 0,
            "total_healed": heal_amt,
            "undead_hit_count": 0,
            "living_misted_count": 1,
            "message": msg,
            "target_messages": target_messages,
        }

    # --- CASE 2: Undead Bomb (AoE Holy Burst + Living Restorative Mist) ---
    if category == "undead_bomb":
        base_aoe = effects.get("undead_aoe_damage", spec["base_potency"])
        bonus_pct = effects.get("fragile_cursed_bonus_pct", 30)
        mist_heal = max(1, int(round(effects.get("living_mist_heal", 25) * skill_mult)))

        for t in targets:
            t_name = t.get("name", "unknown")
            if t.get("is_undead"):
                dmg = max(1, int(round(base_aoe * skill_mult)))
                fragile_bonus = False
                if _is_fragile_or_cursed_undead(t):
                    dmg = int(round(dmg * (1.0 + bonus_pct / 100.0)))
                    fragile_bonus = True
                hits.append({
                    "target": t_name,
                    "damage": dmg,
                    "damage_type": "holy",
                    "is_undead": True,
                    "fragile_or_cursed_bonus": fragile_bonus,
                })
                extra = " (shattering its cursed frame!)" if fragile_bonus else "!"
                target_messages.append(
                    f"White radiance slams into {t_name} for {dmg} holy damage{extra}"
                )
            else:
                heals.append({"target": t_name, "healed": mist_heal, "is_undead": False})
                target_messages.append(
                    f"A cool restorative mist washes harmlessly over {t_name}, restoring {mist_heal} HP."
                )

        total_dmg = sum(h["damage"] for h in hits)
        total_heal = sum(h["healed"] for h in heals)
        headline = (
            f"The {spec['name']} detonates in a blinding {spec['aoe_radius_m']:.1f} m sphere of holy light! "
            f"{len(hits)} undead seared for {total_dmg} total holy damage; "
            f"{len(heals)} living bathed in restorative mist."
        )
        return {
            "ok": True,
            "item_key": item_key,
            "item_name": spec["name"],
            "mode": "aoe",
            "damage_type": "holy",
            "primary_target": primary_name,
            "hits": hits,
            "heals": heals,
            "debuffs_applied": debuffs_applied,
            "buffs_applied": buffs_applied,
            "total_damage": total_dmg,
            "total_healed": total_heal,
            "undead_hit_count": len(hits),
            "living_misted_count": len(heals),
            "message": headline,
            "target_messages": target_messages,
        }

    # --- CASE 3: Acid Flask ---
    if category == "acid_flask":
        dmg = max(1, int(round(effects.get("acid_damage", spec["base_potency"]) * skill_mult)))
        shred = max(1, int(round(effects.get("armor_reduction", 15) * skill_mult)))
        hits.append({"target": primary_name, "damage": dmg, "damage_type": "acid"})
        debuffs_applied.append({
            "target": primary_name,
            "debuff": "armor_shred",
            "armor_reduction": shred,
            "duration_sec": spec["base_duration_sec"],
        })
        msg = (
            f"The {spec['name']} bursts across {primary_name} for {dmg} acid damage, "
            f"melting {shred} armor!"
        )
        target_messages.append(msg)
        return {
            "ok": True,
            "item_key": item_key,
            "item_name": spec["name"],
            "mode": "single",
            "damage_type": "acid",
            "primary_target": primary_name,
            "hits": hits,
            "heals": heals,
            "debuffs_applied": debuffs_applied,
            "buffs_applied": buffs_applied,
            "total_damage": dmg,
            "total_healed": 0,
            "undead_hit_count": 1 if target_profile.get("is_undead") else 0,
            "living_misted_count": 0,
            "message": msg,
            "target_messages": target_messages,
        }

    # --- CASE 4: Gas / Choking Vials & Blistering Wyvern Bombs (AoE) ---
    if category == "gas_vial":
        for t in targets:
            t_name = t.get("name", "unknown")
            dot = max(1, int(round(effects.get("dot_per_tick", 14) * skill_mult)))
            ticks = int(effects.get("ticks", 3))
            if t.get("is_undead"):
                dot = max(1, int(round(dot * 0.4)))
            debuff_entry = {
                "target": t_name,
                "debuff": effects.get("debuff", "blind_and_choke"),
                "dot_per_tick": dot,
                "ticks": ticks,
                "duration_sec": spec["base_duration_sec"],
            }
            if effects.get("blind_sec"):
                debuff_entry["blind_sec"] = effects["blind_sec"]
            if effects.get("armor_reduction"):
                debuff_entry["armor_reduction"] = effects["armor_reduction"]
            debuffs_applied.append(debuff_entry)
            hits.append({"target": t_name, "damage": dot, "damage_type": "poison"})
            target_messages.append(
                f"Acrid fumes engulf {t_name}, dealing {dot} poison damage and inflicting {debuff_entry['debuff']}!"
            )

        total_dmg = sum(h["damage"] for h in hits)
        headline = (
            f"The {spec['name']} shatters into a {spec['aoe_radius_m']:.1f} m choking cloud, "
            f"catching {len(hits)} targets!"
        )
        return {
            "ok": True,
            "item_key": item_key,
            "item_name": spec["name"],
            "mode": "aoe",
            "damage_type": "poison",
            "primary_target": primary_name,
            "hits": hits,
            "heals": heals,
            "debuffs_applied": debuffs_applied,
            "buffs_applied": buffs_applied,
            "total_damage": total_dmg,
            "total_healed": 0,
            "undead_hit_count": sum(1 for t in targets if t.get("is_undead")),
            "living_misted_count": 0,
            "message": headline,
            "target_messages": target_messages,
        }

    # --- CASE 5: Firebreath / Dragonbreath Throwables (AoE Fire) ---
    if category == "throwable_flask":
        for t in targets:
            t_name = t.get("name", "unknown")
            dmg = max(1, int(round(effects.get("fire_damage", spec["base_potency"]) * skill_mult)))
            dot = max(1, int(round(effects.get("dot_per_tick", 12) * skill_mult)))
            hits.append({"target": t_name, "damage": dmg, "damage_type": "fire"})
            debuffs_applied.append({
                "target": t_name,
                "debuff": effects.get("debuff", "burning"),
                "dot_per_tick": dot,
                "ticks": int(effects.get("ticks", 3)),
            })
            target_messages.append(f"Flames roar over {t_name} for {dmg} fire damage!")

        total_dmg = sum(h["damage"] for h in hits)
        headline = (
            f"The {spec['name']} erupts in a {spec['aoe_radius_m']:.1f} m sheet of tavern fire "
            f"for {total_dmg} total fire damage!"
        )
        return {
            "ok": True,
            "item_key": item_key,
            "item_name": spec["name"],
            "mode": "aoe",
            "damage_type": "fire",
            "primary_target": primary_name,
            "hits": hits,
            "heals": heals,
            "debuffs_applied": debuffs_applied,
            "buffs_applied": buffs_applied,
            "total_damage": total_dmg,
            "total_healed": 0,
            "undead_hit_count": sum(1 for t in targets if t.get("is_undead")),
            "living_misted_count": 0,
            "message": headline,
            "target_messages": target_messages,
        }

    # --- CASE 6: Thrown Poison / Blade Venom Vials (Single Target DoT + Debuff) ---
    dot = max(1, int(round(effects.get("dot_per_tick", 15) * skill_mult)))
    ticks = int(effects.get("ticks", 4))
    splash_dmg = max(1, int(round(dot * 1.2)))
    debuff_entry = {
        "target": primary_name,
        "debuff": effects.get("debuff", "poisoned"),
        "dot_per_tick": dot,
        "ticks": ticks,
        "duration_sec": spec["base_duration_sec"],
    }
    for extra_key in ("heal_reduction_pct", "slow_pct", "mana_drain_per_tick", "armor_reduction"):
        if extra_key in effects:
            debuff_entry[extra_key] = effects[extra_key]
    hits.append({"target": primary_name, "damage": splash_dmg, "damage_type": "poison"})
    debuffs_applied.append(debuff_entry)
    msg = (
        f"The {spec['name']} splashes across {primary_name} for {splash_dmg} poison damage "
        f"and applies {debuff_entry['debuff']} ({dot}/tick for {ticks} ticks)!"
    )
    target_messages.append(msg)
    return {
        "ok": True,
        "item_key": item_key,
        "item_name": spec["name"],
        "mode": "single",
        "damage_type": "poison",
        "primary_target": primary_name,
        "hits": hits,
        "heals": heals,
        "debuffs_applied": debuffs_applied,
        "buffs_applied": buffs_applied,
        "total_damage": splash_dmg,
        "total_healed": 0,
        "undead_hit_count": 1 if target_profile.get("is_undead") else 0,
        "living_misted_count": 0,
        "message": msg,
        "target_messages": target_messages,
    }


def format_recipe_card(recipe_key):
    """Return a clean 78-char MUD display card for a crafting recipe."""
    r = CRAFT_RECIPES[recipe_key]
    guild_name = CRAFTING_GUILDS[r["guild"]]["name"]
    reagent_list = ", ".join(
        f"{qty}x {REAGENTS[k]['name']}" for k, qty in r["reagents"].items()
    )
    lines = [
        f"=== {r['name']} ({r['guild'].title()}, Tier {r['tier']}) ===",
        f"Guild:      {guild_name}",
        f"Difficulty: {r['difficulty']}% | Potency: {r['base_potency']} | Duration: {r['base_duration_sec']}s",
        f"Reagents:   {reagent_list}",
        f"Notes:      {r['description']}",
    ]
    return "\n".join(lines)
