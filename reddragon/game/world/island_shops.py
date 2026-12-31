"""
Public trading towns and rare hidden shops on the islands of HOLM.

Small islands get one combined merchant, medium islands three combined shops,
and large islands six specialised shops. Every merchant buys all sellable goods
for gold and keeps its own buyback stock, so merchant saturation is per merchant.
Runs at server start and is safe to repeat.
"""


TAG = "island_shop"

# kind: (label, source merchants, aliases, teaching, crafting tools)
KINDS = {
    "weapons": ("Weapons", ["sys_weaponsmith"], ["weaponsmith", "weapon smith"], [], []),
    "armour": ("Armour", ["sys_armorer"], ["armorer", "armourer"], [], []),
    "general": ("General goods", ["sys_shopkeeper"], ["general"], [], []),
    "potions": ("Potions", ["sys_apothecary"], ["apothecary", "herbalist"], ["healing salve", "healing potion"], ["mortar"]),
    "magic": ("Magic", ["sys_magicshop"], ["magic seller"], [], []),
    "wands": ("Wands", ["sys_wandshop"], ["wand seller"], [], []),
    "jewellery": ("Jewellery", ["sys_jeweler"], ["jeweler", "jeweller"], [], ["jeweler_bench"]),
    "blacksmith": ("Smithing", ["sys_blacksmith"], ["blacksmith", "smith"], ["simple blade"], ["forge"]),
    "pawn": ("Pawn", ["sys_pawnbroker"], ["pawnbroker", "broker"], [], []),
    "equipment": ("Equipment", ["sys_eqtrader"], ["equipment trader"], [], []),
    "enchanting": ("Enchanting", ["sys_enchanter"], ["enchanter"], ["mana charm", "dexterity anklet"], ["lectern"]),
    "food": ("Food and drink", ["venue_orla"], ["innkeeper", "cook"], [], []),
}

ALL = list(KINDS)

# group id: (exit name, room suffix, categories)
LAYOUTS = {
    "small": [
        ("all", "trading post", "Trading Post", ALL),
    ],
    "medium": [
        ("arms", "armoury lane", "Armoury and Forge", ["weapons", "armour", "blacksmith", "equipment"]),
        ("provisions", "provision lane", "Provision House", ["general", "potions", "food", "pawn"]),
        ("curios", "curiosity row", "Curiosity Shop", ["magic", "wands", "jewellery", "enchanting"]),
    ],
    "large": [
        ("weapons", "sword court", "Weaponsmith", ["weapons", "blacksmith"]),
        ("armour", "shield court", "Armourer", ["armour", "equipment"]),
        ("provisions", "provision lane", "General Store", ["general", "food", "pawn"]),
        ("potions", "herb walk", "Apothecary", ["potions"]),
        ("magic", "lantern walk", "Magic and Wands", ["magic", "wands", "enchanting"]),
        ("jewellery", "silver steps", "Jeweller", ["jewellery"]),
    ],
}

# anchor and town are (tag category, key, fallback room name)
def _i(name, size, distance, anchor, town, material, flavor, existing=False):
    return {"name": name, "size": size, "distance": distance, "anchor": anchor,
            "town": town, "material": material, "flavor": flavor, "existing": existing}


ISLANDS = {
    "aethelgard": _i("Aethelgard", "main", 1, ("illium_id", "landmark_gen", "Valenholm General Store"),
                     "Valenholm", "oak", "Valenholm"),
    "gnosis": _i("Gnosis", "small", 0, ("island_dock_room", "gnosis_harbor_road", "Gnosis Harbor Road"),
                 "Gnosis Harbor Square", "pine", "the timber pier",),
    "misty_islands": _i("Misty Islands", "large", 2, ("elf_forest_room", "ef_misty_dock", "Misty Islands Dock and Trading Quay"),
                        "Misty Islands Dock and Trading Quay", "silver birch", "the silver mist", existing=True),
    "ironcoast_isle": _i("Ironcoast Isle", "large", 2, ("island_dock_room", "ironcoast_landing_pier", "Ironcoast Iron-Spiked Pier"),
                         "Ironcoast Harbor Square", "black iron", "the ironworks"),
    "verdant_holm": _i("Verdant Holm", "medium", 2, ("verdant_id", "vh_landing", "Vine-Draped Landing"),
                       "Verdant Holm Harbor Square", "woven cane", "the flowering jungle"),
    "ravenmoor": _i("Ravenmoor", "medium", 2, ("ravenmoor_id", "rm_wharf", "Ravenmoor Wharf"),
                    "Ravenmoor Harbor Square", "black timber", "the fog and the ravens"),
    "sunward_cape": _i("Sunward Cape", "medium", 2, ("sunward_id", "st_cliff_market", "Cliffside Market"),
                       "Cliffside Market", "white limestone", "the sunny cliffs", existing=True),
    "frostmere": _i("Frostmere", "medium", 3, ("frostmere_id", "fm_anchorage", "Ice-Locked Anchorage"),
                    "Frostmere Harbor Square", "fur and packed snow", "the northern ice"),
    "north_twin_holm": _i("North Twin Holm", "small", 2, ("sunward_id", "st_north_dock", "North Holm Dock"),
                          "North Twin Holm Harbor Square", "lighthouse stone", "the old lighthouse"),
    "south_twin_holm": _i("South Twin Holm", "small", 2, ("sunward_id", "st_south_dock", "South Holm Dock"),
                          "South Twin Holm Harbor Square", "salvaged shipwood", "the corsair wreck"),
    "ashenreach_archipelago": _i("Ashenreach Archipelago", "medium", 3, ("island_dock_room", "ashenreach_basalt_quay", "Ashenreach Basalt Quay"),
                                 "Ashenreach Harbor Square", "basalt", "the cooling ash"),
    "stormveil_atoll": _i("Stormveil Atoll", "small", 4, ("island_dock_room", "stormveil_reef_mooring", "Stormveil Reef Mooring"),
                          "Stormveil Harbor Square", "pale coral", "the endless storms"),
    "obsidian_expanse": _i("Obsidian Expanse", "small", 5, ("island_dock_room", "obsidian_glass_wharf", "Obsidian Glass Wharf"),
                           "Obsidian Harbor Square", "volcanic glass", "the black glass"),
    "shattered_wyrmspire": _i("Shattered Wyrmspire", "small", 6, ("island_dock_room", "wyrmspire_chain_anchorage", "Wyrmspire Chain Anchorage"),
                              "Wyrmspire Harbor Square", "dragon bone", "the shattered spires"),
}

NAMES = [
    "Adra", "Bellin", "Corra", "Dovin", "Elske", "Fenric", "Gilla", "Harrow", "Ilsa", "Joren",
    "Kessa", "Ludo", "Merrit", "Nessa", "Orvik", "Pella", "Quill", "Rhosyn", "Sorenna", "Tamsin",
    "Ulmer", "Veyla", "Wend", "Xara", "Yorin", "Zella", "Ansel", "Brisa", "Cedda", "Dara",
    "Eamon", "Ferra", "Gorin", "Hesta", "Ivo", "Junia", "Kellan", "Liora", "Moss", "Nerin",
    "Oda", "Pask", "Rell", "Sabba", "Tovin", "Una",
]

TRADE_LINES = {
    "all": "sells nearly everything a traveller needs and buys the rest without asking too many questions",
    "arms": "sharpens blades on a wheel that has outlived three wars",
    "provisions": "keeps a kettle warm and a very exact ledger",
    "curios": "polishes strange objects until they start polishing themselves",
    "weapons": "tests every blade twice, once on wood and once for dramatic effect",
    "armour": "taps each breastplate and listens for bad news",
    "potions": "labels every bottle in handwriting only mostly readable",
    "magic": "keeps the more excitable wands tied to the counter",
    "jewellery": "weighs rings against a collection of deliberately identical pebbles",
}

FLAVOR_LINES = {
    "gnosis": "The welcome sign has been repainted so often that nobody remembers the original colour.",
    "misty_islands": "Moisture beads on the counter, but the goods remain inexplicably dry.",
    "ironcoast_isle": "A hammer rings somewhere nearby, and customers have learned to nod instead of shouting.",
    "verdant_holm": "Vines grow through the window and have been trained to hold up a price board.",
    "ravenmoor": "A raven watches from the rafters and appears to disapprove of most purchases.",
    "sunward_cape": "The awning has faded in the sun, unlike the owner's enthusiasm for gold.",
    "frostmere": "The owner wears three pairs of gloves and still considers the day mild.",
    "north_twin_holm": "By habit, the owner checks the lighthouse whenever a customer hesitates.",
    "south_twin_holm": "Several shelves were once part of a pirate ship and still smell faintly of rum.",
    "ashenreach_archipelago": "Every morning the ash is swept out, and every afternoon it comes back.",
    "stormveil_atoll": "Thunder rattles the shutters, which the owner uses to end negotiations.",
    "obsidian_expanse": "The owner ignores the many reflections in the walls with practised discipline.",
    "shattered_wyrmspire": "The counter is chained to the floor, a sensible precaution when the ground disagrees with itself.",
}

# Hidden shop definitions. Items: (name, kind, description)
def _h(island, anchor, entrance, room, room_desc, clue, keeper, keeper_desc, rumor, level, items):
    return dict(island=island, anchor=anchor, entrance=entrance, room=room, room_desc=room_desc,
                clue=clue, keeper=keeper, keeper_desc=keeper_desc, rumor=rumor, level=level, items=items)


HIDDEN = {
    "valenholm_apothecary": _h(
        "aethelgard", ("coast_id", "cl_fishmarket", "Herring Landing"), "washhouse",
        "The Washhouse Cellar",
        "Below an abandoned washhouse, shelves of stoppered bottles stand in cool, dry racks. It smells of mint and old money.",
        "Violet stains lead toward the steps of an old washhouse.",
        "Morwenna Quist", "Morwenna Quist brews potions in copper stills and insists she used to be a perfectly ordinary laundress.",
        "They say the fish sellers at Herring Landing avoid the old washhouse. Something down there restores more than laundry.",
        10,
        [("Tidewright Draught", "fighter", "A violet draught that sharpens strength and dexterity."),
         ("Harbor Moon Tonic", "caster", "A pale tonic that clears the mind and restores focus."),
         ("Quist's Second Wind", "heal", "A thick red tonic that closes even stubborn wounds.")]),
    "valenholm_jewels": _h(
        "aethelgard", ("illium_id", "landmark_ff", "The Drowned Dragon"), "barrel rack",
        "The Drowned Dragon Back Room",
        "Velvet cloth covers a long table behind the tavern barrels. Lamps here burn lower than in the common room, for perfectly innocent reasons.",
        "One barrel rack stands slightly away from the wall.",
        "Cassian Vole", "Cassian Vole turns a loupe between two fingers and admits to nothing.",
        "Orla's regulars mention a back room behind the barrels at the Drowned Dragon, usually after their fourth drink.",
        10,
        [("Smuggler's Sapphire Ring", "ring", "A dark ring set with a sapphire no customs officer has ever recorded."),
         ("Dragonwake Pendant", "amulet", "A pendant of moon silver that hums when its wearer casts a spell.")]),
    "misty_moon": _h(
        "misty_islands", ("elf_forest_room", "ef_lantern_pier", "Harbor Lantern Pier"), "lantern niche",
        "Moonroot Distillery",
        "Silver roots curl around glass stills in a chamber beneath the pier. Moonlight filters through gaps even when the sky is clouded.",
        "A sweet herbal scent drifts from the niche beneath the oldest lantern.",
        "Eirlys Moonfen", "Eirlys Moonfen measures out mist with a silver spoon and finds this entirely reasonable.",
        "On the Misty Islands, someone brews strange potions near Harbor Lantern Pier.",
        10,
        [("Moonroot Elixir", "caster", "Moonroot distillate that strengthens intelligence and wisdom."),
         ("Silverdew Remedy", "heal", "Silver dew gathered at dawn, a powerful remedy."),
         ("Mistweave Cloak", "cloak", "A cloak that seems to borrow its shape from the surrounding fog.")]),
    "ironcoast_forge": _h(
        "ironcoast_isle", ("island_dock_room", "ironcoast_landing_pier", "Ironcoast Iron-Spiked Pier"), "rusted hatch",
        "The Cold Anvil Workshop",
        "A dry workshop sits beneath the pier. Weapons hang above a cold anvil that is somehow never rusty.",
        "The rusted hatch under the pier crane has unusually well oiled hinges.",
        "Dagma Brusk", "Dagma Brusk distrusts open markets and trusts a well balanced hammer.",
        "Ironcoast sailors whisper about a smith working below the Iron-Spiked Pier.",
        30,
        [("Cold Anvil Saber", "weapon", "A saber forged without fire and quenched in deep seawater."),
         ("Brusk's War Plate", "armour", "Layered plate made to survive a falling anchor.")]),
    "verdant_grove": _h(
        "verdant_holm", ("verdant_id", "vh_campfire", "Traveler's Campfire Hollow"), "willow curtain",
        "Willowroot Apothecary",
        "Hanging bundles of leaves fill a hollow behind a curtain of willow branches. A spring bubbles into a stone basin.",
        "The willow branches part slightly, although there is no wind.",
        "Omi Fern", "Omi Fern grows half of the stock on the spot and barters with the other half.",
        "Travellers at the campfire on Verdant Holm talk about a healer who lives among willow branches.",
        10,
        [("Heartleaf Tonic", "heal", "Heartleaf tonic restores health quickly."),
         ("Fernwalker Brew", "fighter", "A green brew that gives fighters strength and speed."),
         ("Willowwater Staff", "staff", "A staff of living willow that gathers spell power.")]),
    "ravenmoor_crypt": _h(
        "ravenmoor", ("ravenmoor_id", "rm_causeway_middle", "Lantern Row"), "funeral curtain",
        "The Undertaker's Back Room",
        "Black curtains surround shelves of wands and amulets. Nothing here is haunted, according to a handwritten sign.",
        "A black funeral curtain hangs over one wall, though no funeral is under way.",
        "Aldous Mourn", "Aldous Mourn speaks softly and has never once smiled at a customer who complained.",
        "People on Ravenmoor say an undertaker along Lantern Row still sells to the living.",
        30,
        [("Wand of Gravefire", "wand", "A wand of black yew that hurls pale fire."),
         ("Mourner's Amulet", "amulet", "An amulet worn by those who prefer not to be mourned yet."),
         ("Gravewatch Blade", "weapon", "A dark blade carried by the watchers of Ravenmoor.")]),
    "frostmere_lodge": _h(
        "frostmere", ("frostmere_id", "fm_spring", "Hot-Spring Shelter"), "frost panel",
        "The Rimeglass Lodge",
        "Warm stones heat a lodge lined with white furs and clear crystals of everlasting ice.",
        "One frost covered panel remains warm while the rest of the wall is cold.",
        "Svala Norn", "Svala Norn stitches fur with a bone needle and considers complaining a form of weakness.",
        "Hunters warming themselves at Frostmere's Hot-Spring Shelter mention a lodge behind the walls.",
        30,
        [("Rimeglass Hauberk", "armour", "Armour of clear ice that refuses to melt or break."),
         ("Winter Pell Cloak", "cloak", "A white fur cloak lined with warming runes."),
         ("Glacier Heart Brew", "fighter", "A frozen drink that leaves fighters remarkably energetic.")]),
    "sunward_attic": _h(
        "sunward_cape", ("sunward_id", "st_cliff_stair", "Cliff Stair"), "salt shutter",
        "Sunbleached Curiosity Loft",
        "Sunlight falls through slatted shutters onto cases of jewellery and crystal wands.",
        "A salt crusted shutter sits in the cliff beside the stair.",
        "Luz Amaro", "Luz Amaro fans herself with a chart of tides that were last accurate a century ago.",
        "On Sunward Cape, the cliff stair hides more than loose stones, if you believe the boatmen.",
        10,
        [("Sundrop Ring", "ring", "A golden ring holding a drop of amber."),
         ("Wand of High Noon", "wand", "A bright wand that throws concentrated sunlight."),
         ("Sunsilk Cloak", "cloak", "A light cloak that keeps its wearer cool.")]),
    "ashenreach_cellar": _h(
        "ashenreach_archipelago", ("island_dock_room", "ashenreach_basalt_quay", "Ashenreach Basalt Quay"), "soot wall",
        "Emberglass Cellar",
        "Heat glows behind thick basalt walls. The bottles here are sealed with black wax.",
        "Ash never settles on one section of the basalt wall.",
        "Brakka Soot", "Brakka Soot has singed eyebrows and a flourishing business.",
        "Deckhands say someone on Ashenreach keeps an ember cellar beneath the Basalt Quay.",
        60,
        [("Cinderfang Blade", "weapon", "A blade streaked with slow moving embers."),
         ("Emberglass Brew", "heal", "A warm brew that mends burns and wounds."),
         ("Basalt Guard Plate", "armour", "Heavy basalt plate fitted with surprising care.")]),
    "stormveil_grotto": _h(
        "stormveil_atoll", ("island_dock_room", "stormveil_reef_mooring", "Stormveil Reef Mooring"), "coral screen",
        "Thunderpearl Grotto",
        "Pearls glow in a dry grotto while storms rumble overhead.",
        "Tiny sparks dance across a screen of pale coral.",
        "Neris Gale", "Neris Gale collects lightning in bottles and charges accordingly.",
        "Sailors at Stormveil Reef Mooring claim a pearl dealer lives somewhere inside the reef.",
        60,
        [("Thunderpearl Staff", "staff", "A staff crowned with a storm charged pearl."),
         ("Stormmilk Tonic", "caster", "A crackling tonic favoured by storm mages."),
         ("Thunderpearl Pendant", "amulet", "A pendant that stores a faint charge of the storm.")]),
    "obsidian_mirror": _h(
        "obsidian_expanse", ("island_dock_room", "obsidian_glass_wharf", "Obsidian Glass Wharf"), "dark mirror",
        "The Mirror Market",
        "Black mirrors line a silent hall. Only one of them fails to reflect the visitor.",
        "One slab of volcanic glass shows a reflection a moment too late.",
        "Ixen Vale", "Ixen Vale appears in every mirror at once and prefers to negotiate through the nearest one.",
        "Few travellers to the Obsidian Glass Wharf mention the mirror that opens.",
        200,
        [("Mirror Edge", "weapon", "A blade that reflects light nobody else can see."),
         ("Obsidian Mirror Mail", "armour", "Flexible mail set with black glass."),
         ("Mirrorwater Elixir", "caster", "A black elixir that restores mental clarity.")]),
    "wyrmspire_hoard": _h(
        "shattered_wyrmspire", ("island_dock_room", "wyrmspire_chain_anchorage", "Wyrmspire Chain Anchorage"), "broken chain",
        "The Retired Wyrm's Exchange",
        "A cavern of neatly sorted treasures surrounds a counter made from a single dragon scale.",
        "One broken chain has fresh finger marks on its links.",
        "Vhorra the Retired", "Vhorra the Retired dragon took up retail after finding that terror produced unreliable customers.",
        "Even hardened sailors tell of a retired dragon selling treasures near the Wyrmspire anchorage.",
        350,
        [("Wyrmscale Fang", "weapon", "A sword cut from the fang of a dragon, sold with the dragon's permission."),
         ("Wyrmheart Amulet", "amulet", "A warm red stone bound in dragon gold."),
         ("Wyrmblood Draught", "heal", "A potent draught. The dragon assures you it was donated voluntarily.")]),
}


BASE_GOODS = {
    "weapons": ["simple iron blade", "iron shortsword", "iron longsword", "iron warhammer", "wooden staff"],
    "armour": ["leather vest", "iron chain shirt", "small wooden shield", "large wooden shield"],
    "general": ["moonleaf herbs", "empty vial", "leather strip", "iron ingot"],
    "potions": ["hp healing potion", "sp mana potion", "ep stamina potion", "potion of strength", "potion of intelligence"],
    "magic": ["glowing runesword", "enchanted leather vest"],
    "wands": ["wand of spark", "wand of light", "wand of mending", "wand of recall"],
    "jewellery": ["iron band ring", "silver ring", "moon ring", "river necklace", "bear amulet"],
    "blacksmith": ["iron ingot", "leather strip"],
    "pawn": ["silver chain", "moonstone"],
    "equipment": ["iron knife", "leather vest"],
    "enchanting": ["silver chain", "moonstone"],
    "food": ["loaf of bread", "flask of spring water", "roasted boar pie", "valenholm ale", "spiced mead"],
}

# Additional better goods by distance.
EXTRA_GOODS = {
    "weapons": ["coral blade", "red dragon shield"],
    "armour": ["coral breastplate", "red dragon shield"],
    "magic": ["coral blade", "coral breastplate"],
    "wands": ["wand of frostbite", "wand of ember"],
    "jewellery": ["grand mind charm", "grand bulwark charm", "sage amulet"],
    "potions": ["potion of wisdom", "potion of constitution", "potion of dexterity"],
    "general": ["silver chain"],
}

TOOLS = {
    "forge": ("A stone forge", ["forge"], "A stone forge with a steady bed of coals, free for customers to use."),
    "mortar": ("A stone mortar", ["mortar", "pestle"], "A stone mortar and pestle for grinding herbs."),
    "lectern": ("An enchanting lectern", ["lectern"], "A lectern inlaid with silver runes for enchanting."),
    "jeweler_bench": ("A jeweller's workbench", ["bench", "jeweler's bench", "workbench"], "A workbench fitted for setting gems into jewellery."),
}


def _tier_for_level(level):
    from world.masterwork_shop import MASTERWORK_TIERS

    chosen = None
    for t in MASTERWORK_TIERS:
        if t[0] <= level:
            chosen = t
    return chosen


def register_exclusive_goods():
    from world import shop_economy as SE, evennia_systems as sysmod, jeweler
    from world.masterwork_shop import MASTERWORK_TIERS

    for hid, h in HIDDEN.items():
        tier = _tier_for_level(h["level"]) or MASTERWORK_TIERS[0]
        lvl, _pre, weapon, potion, elixir, dmg, armor, bonus = tier
        for key, kind, desc in h["items"]:
            name = key.lower()
            if name in SE.CATALOG and (SE.CATALOG[name].get("extra") or {}).get("exclusive_shop") == hid:
                sysmod.GOODS.setdefault(name, SE.CATALOG[name])
                continue
            if kind == "weapon":
                spec = SE._w(key, int(weapon * 1.3), "slash", "95 cm", 1.8, desc, magic=True)
                spec["extra"].update({"damage_bonus": dmg + max(3, dmg // 3),
                                      "stats": {"hpr": bonus // 2 + 2, "str": bonus // 2 + 1}})
            elif kind == "staff":
                spec = SE._w(key, int(weapon * 1.3), "blunt", "150 cm", 1.4, desc, magic=True, material="carved wood")
                spec["extra"].update({"damage_bonus": max(2, dmg // 2 + 2),
                                      "stats": {"spr": bonus + 4, "int": bonus // 2 + 2}})
            elif kind == "armour":
                spec = SE._a(key, int(weapon * 1.2), "torso", 6.0, desc, magic=True)
                spec["extra"].update({"armor_bonus": armor + 1,
                                      "stats": {"hpr": bonus // 2 + 3, "con": bonus // 2 + 1}})
            elif kind == "cloak":
                spec = SE._a(key, int(weapon * 0.85), "cloak", 1.0, desc, magic=True, material="woven cloth")
                spec["extra"].update({"armor_bonus": armor,
                                      "stats": {"spr": bonus + 3, "wis": bonus // 2 + 1}})
            elif kind == "ring":
                spec = jeweler._piece(key, int(weapon * 0.6), "ring",
                                      {"STR": bonus + 1, "DEX": bonus + 1}, desc, roles=("melee", "rogue"))
            elif kind == "amulet":
                spec = jeweler._piece(key, int(weapon * 0.6), "amulet",
                                      {"INT": bonus + 1, "WIS": bonus + 1}, desc, roles=("caster",))
            elif kind == "wand":
                spec = SE._wand(key, int(elixir * 2), 40,
                                {"kind": "damage", "low": 20 + lvl * 2, "high": 40 + lvl * 3,
                                 "dtype": "fire", "verb": "brilliant flame"}, desc)
            elif kind == "heal":
                spec = SE._p(key, int(potion * 1.5), {"heal_hp": 200 + lvl * 8, "hp_percent": 75},
                             desc + " Restores at least 75% of your maximum HP.")
            elif kind in ("fighter", "caster"):
                stats = ["STR", "DEX", "CON"] if kind == "fighter" else ["INT", "WIS"]
                amount = bonus + 2
                spec = SE._p(key, int(elixir * 1.5), {"buff_stats": stats, "buff_amount": amount},
                             desc + " Raises %s by %d for 20 minutes." % (", ".join(stats), amount))
                spec["extra"]["buff_duration"] = 1200
            else:
                raise ValueError(kind)
            spec["extra"]["shop_level"] = lvl
            spec["extra"]["exclusive_shop"] = hid
            spec["extra"]["value"] = int(spec["price"])
            if "Requires level" not in spec["desc"]:
                spec["desc"] += " Requires level %d." % lvl
            SE.CATALOG[name] = spec
            sysmod.GOODS[name] = spec


def exclusive_owner(name):
    from world import shop_economy as SE

    spec = SE.CATALOG.get(str(name).lower()) or {}
    return (spec.get("extra") or {}).get("exclusive_shop")


def _find(key, category=TAG):
    from evennia.utils.search import search_object_by_tag

    found = search_object_by_tag(key=key, category=category)
    return found[0] if found else None


def _resolve(anchor):
    from evennia.objects.models import ObjectDB

    category, key, fallback = anchor
    obj = _find(key, category)
    if obj is not None:
        return obj
    if fallback:
        return ObjectDB.objects.filter(db_key=fallback, db_typeclass_path="typeclasses.rooms.Room").first()
    return None


def _spawn(typeclass, key, tag, location=None, destination=None, aliases=None, attrs=None):
    from evennia.prototypes import spawner

    proto = {
        "prototype_key": "holm_island_" + tag.replace(":", "_"),
        "typeclass": typeclass,
        "key": key,
        "aliases": list(aliases or []),
        "attrs": list((attrs or {}).items()),
        "tags": [(tag, TAG)],
    }
    if location is not None:
        proto["location"] = location
    if destination is not None:
        proto["destination"] = destination
    obj = spawner.spawn(proto)[0]
    if location is not None:
        # New characters may be placed at the default start room during creation.
        if obj.location != location:
            obj.location = location
        obj.home = location
    return obj


def _free_exit_name(src, wanted):
    used = set()
    for ex in src.exits:
        used.add((ex.key or "").lower())
        used.update(a.lower() for a in ex.aliases.all())
    name = wanted
    n = 2
    while name.lower() in used:
        name = "%s %d" % (wanted, n)
        n += 1
    return name


def _link(src, dst, name, tag, hidden=None, aliases=None):
    ex = _find(tag)
    if ex is not None:
        return ex
    for other in src.exits:
        if other.destination == dst:
            other.tags.add(tag, category=TAG)
            return other
    key = _free_exit_name(src, name)
    attrs = {}
    if hidden:
        attrs = {"hidden": True, "hidden_shop": hidden}
    safe_aliases = [a for a in (aliases or []) if _free_exit_name(src, a) == a]
    ex = _spawn("typeclasses.exits.Exit", key, tag, location=src, destination=dst,
                aliases=safe_aliases, attrs=attrs)
    if hidden:
        ex.locks.add("view:false()")
    return ex


def _room(tag, title, desc, island, parent, hidden=None):
    room = _find(tag)
    if room is not None:
        return room
    attrs = {"desc": desc, "safe": True, "shop_island": island, "room_id": tag}
    if parent is not None and getattr(parent.db, "area_id", None) == "gnosis":
        attrs["area_id"] = "gnosis"
    if hidden:
        attrs["hidden_shop"] = hidden
        attrs["exclude_from_map"] = True
    else:
        attrs["public_shop_room"] = True
    return _spawn("typeclasses.rooms.Room", title, tag, attrs=attrs)


def price_of(name):
    from world import shop_economy as SE, evennia_systems as sysmod

    if name in SE.CATALOG:
        return int(SE.CATALOG[name]["price"])
    spec = sysmod.GOODS.get(name)
    if spec is None:
        return None
    fixed = {
        "loaf of bread": 2, "roasted boar pie": 6, "valenholm ale": 3, "spiced mead": 5,
        "lodestone": 150,
    }
    return int(fixed.get(name, spec.get("value", 1)))


def stock_for(island, kinds):
    from world import evennia_systems as sysmod

    distance = int(island["distance"])
    level = {0: 0, 1: 10, 2: 10, 3: 30, 4: 60, 5: 100, 6: 200}.get(distance, 10 if distance else 0)
    tier = _tier_for_level(level) if level else None
    prefix = tier[1].lower() if tier else None
    tier_goods = {
        "weapons": ["%s blade"],
        "armour": ["%s plate"],
        "magic": ["%s staff", "%s cloak"],
        "potions": ["%s life potion", "%s mana potion"],
    }
    names = []
    for kind in kinds:
        names.extend(BASE_GOODS[kind])
        if distance >= 3:
            names.extend(EXTRA_GOODS.get(kind, []))
        if prefix:
            names.extend(p % prefix for p in tier_goods.get(kind, []))
    markup = 1.0 + (0.05 * min(distance, 6) if distance >= 2 else 0.0)
    out = []
    seen = set()
    for name in names:
        if name in seen or name not in sysmod.GOODS:
            continue
        seen.add(name)
        base = price_of(name)
        # Basic food and healing stay affordable for travellers.
        price = base if name in ("loaf of bread", "flask of spring water") else max(base, int(round(base * markup)))
        out.append([name, int(price)])
    return out


def _unique_name(index, used):
    for n in range(len(NAMES) * 3):
        base = NAMES[(index + n) % len(NAMES)]
        if n >= len(NAMES):
            base = "%s %s" % (base, ["Vale", "Holt", "Marsh"][min(2, n // len(NAMES) - 1)])
        if base.lower() not in used:
            used.add(base.lower())
            return base
    raise RuntimeError("No merchant names left")


def _merchant(tag, room, island_id, name, desc, kinds, sells, hidden=None):
    merchant = _find(tag)
    if merchant is not None:
        if merchant.location is None:
            merchant.location = room
        return merchant, False
    teaches = []
    tools = []
    aliases = ["merchant", "shopkeeper", name.split()[0].lower()]
    for kind in kinds:
        _label, _src, kalias, kteach, ktools = KINDS[kind]
        teaches.extend(t for t in kteach if t not in teaches)
        tools.extend(t for t in ktools if t not in teaches and t not in tools)
        aliases.extend(a for a in kalias if a not in aliases)
    attrs = {
        "desc": desc,
        "gear": [],
        "condition": "It looks calm and attentive.",
        "system_role": "crafter" if teaches else "merchant",
        "system_id": "island_" + tag.replace(":", "_"),
        "teaches": teaches,
        "sells": sells,
        "buys": True,
        "buyback_stock": [],
        "shop_kinds": list(kinds),
        "shop_island": island_id,
    }
    if "jewellery" in kinds:
        attrs["is_jeweler"] = True
    if any(k in kinds for k in ("weapons", "armour", "blacksmith")):
        attrs["gear_repairer"] = True
    if hidden:
        attrs["hidden_shop"] = hidden
    merchant = _spawn("typeclasses.cityfolk.CityNPC", name, tag, location=room, aliases=aliases, attrs=attrs)
    merchant.locks.add("get:false()")
    merchant.locks.add("puppet:false()")
    for tool in tools:
        ttag = "%s:tool:%s" % (tag, tool)
        if _find(ttag) is None:
            title, taliases, tdesc = TOOLS[tool]
            fixture = _spawn("typeclasses.objects.Object", title, ttag, location=room, aliases=taliases,
                             attrs={"desc": tdesc})
            fixture.tags.add(tool, category="crafting_tool")
            fixture.locks.add("get:false()")
    return merchant, True


def _all_islands():
    """Known islands plus any later island added to the live world."""
    from evennia.objects.models import ObjectDB

    islands = dict(ISLANDS)
    for room in ObjectDB.objects.filter(db_typeclass_path="typeclasses.rooms.Room",
                                        db_tags__db_category="island_zone").order_by("id"):
        iid = room.db.island_id
        if not iid or iid in islands or room.db.boss_room:
            continue
        if "ferry" not in " ".join((e.key or "").lower() for e in room.exits) and int(room.db.steps_from_dock or 0) != 0:
            continue
        name = str(iid).replace("_", " ").title()
        rid = room.db.room_id
        if not rid:
            continue
        islands[iid] = _i(name, "small", 2, ("island_dock_room", rid, room.key),
                          "%s Harbor Square" % name, "local timber", "the local shore")
    return islands


def setup_island(island_id, island, index=0, used=None):
    result = {"merchants": 0, "town": None}
    if island["size"] == "main":
        return result
    town = _find("town:" + island_id)
    if town is None:
        anchor = _resolve(island["anchor"])
        if anchor is None:
            return result
        if island["existing"]:
            town = anchor
            town.tags.add("town:" + island_id, category=TAG)
            town.db.shop_island = island_id
        else:
            desc = ("A sheltered harbour square near %s, with shopfronts built of %s. "
                    "A public fountain stands in the middle, and every merchant here buys goods for gold."
                    % (island["flavor"], island["material"]))
            town = _room("town:" + island_id, island["town"], desc, island_id, anchor)
            _link(anchor, town, "town", "exit:%s:town" % island_id, aliases=["market"])
            _link(town, anchor, "out", "exit:%s:harbour" % island_id, aliases=["leave"])
    result["town"] = town.key
    if used is None:
        used = set()

    layout = LAYOUTS[island["size"]]
    # Reuse any existing public merchants in this town that already declare their categories.
    covered = set()
    area_rooms = [town]
    for group, *_ in layout:
        r = _find("shop:%s:%s" % (island_id, group))
        if r is not None:
            area_rooms.append(r)
    for r in area_rooms:
        for obj in r.contents:
            if obj.db.hidden_shop:
                continue
            if obj.db.buys and obj.db.sells and obj.db.shop_kinds:
                covered.update(obj.db.shop_kinds or [])

    rumors = [h["rumor"] for h in HIDDEN.values() if h["island"] == island_id]
    for gindex, (group, entrance, suffix, kinds) in enumerate(layout):
        mtag = "merchant:%s:%s" % (island_id, group)
        rtag = "shop:%s:%s" % (island_id, group)
        if _find(mtag) is not None:
            _merchant(mtag, _find(rtag) or town, island_id, "", "", kinds, [])
            continue
        missing = [k for k in kinds if k not in covered]
        if not missing:
            continue
        desc = ("Shelves of %s line this shop, which trades in %s. The owner buys anything else you bring."
                % (island["material"], ", ".join(KINDS[k][0].lower() for k in missing)))
        room = _room(rtag, "%s %s" % (island["name"], suffix), desc, island_id, town)
        _link(town, room, entrance, "exit:%s:%s" % (island_id, group))
        _link(room, town, "out", "exit:%s:%s:back" % (island_id, group), aliases=["leave"])
        first = _unique_name(index + gindex, used)
        trade = {"all": "Trader", "arms": "Armourer", "provisions": "Provisioner", "curios": "Curio Dealer",
                 "weapons": "Weaponsmith", "armour": "Armourer", "potions": "Apothecary",
                 "magic": "Magic Seller", "jewellery": "Jeweller"}[group]
        name = "%s the %s" % (first, trade)
        flavor = FLAVOR_LINES.get(island_id, "The counter bears the marks of many seasons.")
        mdesc = "%s %s. %s" % (first, TRADE_LINES[group], flavor)
        merchant, created = _merchant(mtag, room, island_id, name, mdesc, missing, stock_for(island, missing))
        if rumors:
            merchant.db.island_rumors = rumors
        result["merchants"] += int(created)
        covered.update(missing)
    return result


def setup_hidden(hid, h):
    anchor = _resolve(h["anchor"])
    existing = _find("hidden:" + hid)
    if anchor is None:
        return 0
    room = existing or _room("hidden:" + hid, h["room"], h["room_desc"], h["island"], anchor, hidden=hid)
    _link(anchor, room, h["entrance"], "exit:hidden:%s" % hid, hidden=hid)
    _link(room, anchor, "out", "exit:hidden:%s:back" % hid, aliases=["leave"])
    if anchor.db.hidden_shop_clue != h["clue"]:
        anchor.db.hidden_shop_clue = h["clue"]
    from world import shop_economy as SE

    sells = [[name.lower(), int(SE.CATALOG[name.lower()]["price"])] for name, _kind, _desc in h["items"]]
    _m, created = _merchant("merchant:hidden:" + hid, room, h["island"], h["keeper"], h["keeper_desc"],
                            [], sells, hidden=hid)
    return int(created)


def setup_island_shops():
    """Create missing island shops and hide nothing on public maps. Idempotent."""
    from django.db import transaction
    from world import shop_economy as SE

    SE.register_goods()
    register_exclusive_goods()
    used = set()
    for npc in _existing_npc_names():
        used.add(npc.split()[0].lower())
    report = {"merchants": 0, "hidden": 0, "towns": {}, "missing": []}
    islands = _all_islands()
    index = 0
    for iid, island in islands.items():
        with transaction.atomic():
            res = setup_island(iid, island, index=index, used=used)
        index += len(LAYOUTS.get(island["size"], []))
        report["merchants"] += res["merchants"]
        if island["size"] != "main":
            if res["town"]:
                report["towns"][iid] = res["town"]
            else:
                report["missing"].append(iid)
    for hid, h in HIDDEN.items():
        with transaction.atomic():
            report["hidden"] += setup_hidden(hid, h)
    return report


def _existing_npc_names():
    from evennia.objects.models import ObjectDB

    return list(ObjectDB.objects.filter(db_typeclass_path="typeclasses.cityfolk.CityNPC")
                .values_list("db_key", flat=True))


def safe_setup():
    try:
        return setup_island_shops()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return None


# ---------------------------------------------------------------------------
# Display, discovery and secrecy
# ---------------------------------------------------------------------------

def flag(obj, name):
    try:
        return obj.attributes.get(name) if obj is not None else None
    except Exception:
        return None


def is_hidden_exit(ex):
    return bool(flag(ex, "hidden_shop"))


def is_hidden_room(room):
    return bool(flag(room, "hidden_shop"))


def discovered(char, hid):
    try:
        return hid in list(char.db.island_hidden_shops or [])
    except Exception:
        return False


def search_hidden(char):
    """Reveal hidden shop entrances in the caller's room. Returns lines."""
    room = getattr(char, "location", None)
    if room is None:
        return []
    lines = []
    for ex in room.exits:
        hid = flag(ex, "hidden_shop")
        if not hid:
            continue
        known = list(char.db.island_hidden_shops or [])
        if hid not in known:
            known.append(hid)
            char.db.island_hidden_shops = known
        lines.append("You find a concealed passage. Type '%s' to enter." % ex.key)
    return lines


def town_for(room):
    if room is None or is_hidden_room(room):
        return None, None
    iid = flag(room, "shop_island")
    if not iid:
        # Docks and other anchors point to the new town.
        for ex in room.exits:
            if not is_hidden_exit(ex) and ex.destination is not None:
                other = ex.destination
                oi = flag(other, "shop_island")
                if oi and ex.tags.has("exit:%s:town" % oi, category=TAG):
                    return oi, other
        return None, None
    return iid, _find("town:" + iid)


def public_map(room):
    """Public town map, or None outside island towns and inside hidden shops."""
    iid, town = town_for(room)
    if town is None:
        return None
    lines = [town.key + (" (@)" if room == town else "")]
    for ex in sorted(town.exits, key=lambda e: e.id):
        dst = ex.destination
        if dst is None or is_hidden_exit(ex) or is_hidden_room(dst):
            continue
        mark = " (@)" if dst == room else ""
        import textwrap

        lines.extend(textwrap.wrap("- %s: %s%s" % (ex.key, dst.key, mark), width=38,
                                   subsequent_indent="  "))
    lines.append("@ = You are here")
    return "\n".join(lines)


def talk_reply(npc, topic=""):
    rumors = list(flag(npc, "island_rumors") or [])
    if npc is not None and not rumors and npc.tags.has("venue_orla", category="systems_id"):
        rumors = [h["rumor"] for h in HIDDEN.values() if h["island"] == "aethelgard"]
    if flag(npc, "hidden_shop"):
        return "%s says, \"You found me. Look at the goods, and keep your voice down.\"" % npc.key
    if not flag(npc, "shop_kinds") and not rumors:
        return None
    topic = (topic or "").strip().lower()
    if rumors and topic in ("rumor", "rumors", "rumour", "rumours", "news", "gossip", "secrets"):
        import random

        return "%s says, \"%s\"" % (npc.key, rumors[0] if len(rumors) == 1 else random.choice(rumors))
    if not flag(npc, "shop_kinds"):
        return None
    if rumors:
        return "%s says, \"%s\" Then adds, \"Type list to see my goods.\"" % (npc.key, rumors[0])
    return "%s says, \"Type list to see my goods. I buy whatever you need to sell, for gold.\"" % npc.key


CATEGORY_ALIASES = {
    "weapons": "weapons", "weapon": "weapons", "armour": "armour", "armor": "armour",
    "general": "general", "potions": "potions", "magic goods": "magic", "wands": "wands",
    "jewellery": "jewellery", "jewelry": "jewellery", "food": "food", "smithing": "blacksmith",
}


def filtered_category(merchant, buyer, text):
    kinds = list(flag(merchant, "shop_kinds") or [])
    kind = CATEGORY_ALIASES.get((text or "").strip().lower())
    if not kinds or kind is None:
        return None
    from world import shop_economy as SE

    rows = SE.stock_rows(merchant, buyer)
    extra = set(EXTRA_GOODS.get(kind, [])) | set(BASE_GOODS.get(kind, []))
    if kind == "weapons":
        extra |= {"%s blade" % t for t in _prefixes()}
    elif kind == "armour":
        extra |= {"%s plate" % t for t in _prefixes()}
    elif kind == "magic":
        extra |= {"%s %s" % (t, x) for t in _prefixes() for x in ("staff", "cloak")}
    elif kind == "potions":
        extra |= {"%s %s" % (t, x) for t in _prefixes() for x in ("life potion", "mana potion")}
    lines = ["%s, %s:" % (merchant.key, KINDS[kind][0].lower())]
    keep = [i for i, r in enumerate(rows, 1) if not r.get("buyback") and r["name"] in extra]
    formatted = SE.format_list(rows, masterwork=None)
    # format_list writes one line per row in order.
    out = [lines[0], formatted[0]]
    for i in keep:
        out.append(formatted[i])
    if not keep:
        out.append(" Nothing in this category.")
    out.append("Buy: buy <#> or buy <item>")
    return "\n".join(out)


def _prefixes():
    from world.masterwork_shop import MASTERWORK_TIERS

    return [t[1].lower() for t in MASTERWORK_TIERS]


def help_dict():
    lines = [
        "Every island has a main town where you can buy weapons, armour, potions, magic, wands, jewellery, food and general goods.",
        "Small islands combine these trades in one shop. Larger islands have several shops.",
        "From a ferry dock, type town if the harbour has no market. Type map to see the public town map.",
        "Every shopkeeper buys goods for gold. Each one pays less for repeated sales of the same item.",
        "In a combined shop, list a category, for example list weapons, list armour, list potions or list jewellery.",
        "",
    ]
    for island in ISLANDS.values():
        if island["existing"] or island["size"] == "main":
            lines.append("%s: %s." % (island["name"], island["town"]))
        else:
            lines.append("%s: %s, from %s." % (island["name"], island["town"], island["anchor"][2]))
    return {"key": "island shops", "aliases": ["island shop", "island towns", "island markets"],
            "category": "Trade", "text": "\n".join(lines)}
