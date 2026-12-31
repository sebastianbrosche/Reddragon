"""
Starter crafting recipes for HOLM, built on Evennia's own crafting contrib
(evennia.contrib.game_systems.crafting).

Each recipe is a CraftingRecipe. Ingredients carry a tag in the category
"crafting_material" and are used up. Tools carry a tag in the category
"crafting_tool" and are kept. Tools may be in the crafter's inventory or in
the room (the forge, the mortar, the enchanting lectern).

Set in server/conf/settings.py:
    CRAFT_RECIPE_MODULES = ["world.crafting_recipes"]
"""

from evennia.contrib.game_systems.crafting import CraftingRecipe

ITEM = "typeclasses.items.GameItem"


class RecipeHealingSalve(CraftingRecipe):
    """Two bundles of moonleaf herbs, ground in a mortar, make a healing salve."""

    name = "healing salve"
    tool_tags = ["mortar"]
    tool_names = ["a mortar and pestle"]
    consumable_tags = ["herbs", "herbs"]
    consumable_names = ["moonleaf herbs", "moonleaf herbs"]
    output_prototypes = [
        {
            "key": "Healing salve",
            "aliases": ["salve", "healing salve"],
            "typeclass": ITEM,
            "desc": (
                "This small clay pot holds a fresh healing salve, pale green and glossy, "
                "with the clean scent of crushed moonleaf and honey. Rubbed into a wound, "
                "it knits torn skin and eases the ache within moments."
            ),
            "attrs": [
                ("category", "general"),
                ("material", "clay and herbal salve"),
                ("weight", 0.3),
                ("condition", "It is freshly made."),
                ("consumable_type", "balm"),
                ("uses_left", 1),
                ("valid_verbs", ["apply", "use", "rub"]),
                ("preferred_verb", "apply"),
                ("effect", {"heal_hp": "minor"}),
                ("crafted", True),
            ],
            "tags": [("salve", "crafting_material")],
        }
    ]
    success_message = "You grind the moonleaf herbs in the mortar until they turn to a smooth green paste, then press the paste into a clay pot. You have made {outputs}."


class RecipeHealingPotion(CraftingRecipe):
    """A healing salve steeped in spring water and sealed in a vial."""

    name = "healing potion"
    tool_tags = ["mortar"]
    tool_names = ["a mortar and pestle"]
    consumable_tags = ["salve", "vial", "water"]
    consumable_names = ["a healing salve", "an empty vial", "a flask of spring water"]
    output_prototypes = [
        {
            "key": "Lesser healing potion",
            "aliases": ["potion", "healing potion", "lesser healing potion"],
            "typeclass": ITEM,
            "desc": (
                "This small glass vial holds a lesser healing potion, a clear crimson liquid "
                "that swirls gently as though alive. A warm, herbal fragrance rises from the "
                "stopper, promising to mend wounds and restore a weary body."
            ),
            "attrs": [
                ("category", "general"),
                ("material", "glass"),
                ("weight", 0.5),
                ("condition", "It is sealed and ready to drink."),
                ("consumable_type", "potion"),
                ("uses_left", 1),
                ("valid_verbs", ["drink", "quaff", "sip"]),
                ("preferred_verb", "drink"),
                ("effect", {"heal_hp": "lesser"}),
                ("crafted", True),
            ],
        }
    ]
    success_message = "You thin the salve with spring water, warm it over a low flame and pour the crimson draught into the vial. You have made {outputs}."


class RecipeSimpleBlade(CraftingRecipe):
    """An iron ingot and a leather strip, worked at the forge, make a simple blade."""

    name = "simple blade"
    tool_tags = ["forge"]
    tool_names = ["a forge"]
    consumable_tags = ["iron", "leather"]
    consumable_names = ["an iron ingot", "a leather strip"]
    output_prototypes = [
        {
            "key": "Simple iron blade",
            "aliases": ["blade", "iron blade", "simple blade", "simple iron blade", "knife"],
            "typeclass": ITEM,
            "desc": (
                "This simple iron blade is short and straight, with a plain edge that still "
                "holds the faint marks of the hammer. A strip of leather is wound tightly "
                "around the grip, giving a sure hold."
            ),
            "attrs": [
                ("category", "weapon"),
                ("slot", "weapon"),
                ("weapon_type", "slash"),
                ("length", "35 cm"),
                ("material", "iron and leather"),
                ("weight", 0.8),
                ("condition", "It is newly forged and sharp."),
                ("craft", "It was well crafted."),
                ("valid_verbs", ["wield"]),
                ("value", 12),
                ("crafted", True),
            ],
        }
    ]
    success_message = "You heat the iron ingot in the forge, hammer it into a short straight blade and wind the leather strip around the grip. You have made {outputs}."


class RecipeManaCharm(CraftingRecipe):
    """Uses the existing Formula: Chest: Lesser Mana as the tool (kept, not consumed)."""

    name = "mana charm"
    tool_tags = ["lectern", "formula_mana"]
    tool_names = ["an enchanting lectern", "Formula: Chest: Lesser Mana"]
    consumable_tags = ["silver", "moonstone"]
    consumable_names = ["a silver chain", "a moonstone"]
    output_prototypes = [
        {
            "key": "Lesser Mana Charm",
            "aliases": ["charm", "mana charm", "lesser mana charm"],
            "typeclass": ITEM,
            "desc": (
                "This small moonstone hangs from a fine silver chain. Faint blue letters, "
                "copied from the formula Chest: Lesser Mana, shimmer just beneath the "
                "surface of the stone and pulse slowly like a sleeping heartbeat."
            ),
            "attrs": [
                ("category", "armor"),
                ("slot", "neck"),
                ("material", "silver and moonstone"),
                ("weight", 0.1),
                ("condition", "It is newly enchanted."),
                ("glow", "It glows with a feeble blue glow."),
                ("stats_text", "It holds the enchantment Lesser Mana."),
                ("valid_verbs", ["wear"]),
                ("value", 30),
                ("crafted", True),
            ],
        }
    ]
    success_message = "You set the moonstone on the lectern, read the formula aloud and thread the silver chain through it as the letters sink into the stone. You have made {outputs}. The formula is unharmed."


class RecipeDexterityAnklet(CraftingRecipe):
    """Uses the existing Formula: Feet: Lesser Dexterity as the tool (kept, not consumed)."""

    name = "dexterity anklet"
    tool_tags = ["lectern", "formula_dex"]
    tool_names = ["an enchanting lectern", "Formula: Feet: Lesser Dexterity"]
    consumable_tags = ["leather", "moonstone"]
    consumable_names = ["a leather strip", "a moonstone"]
    output_prototypes = [
        {
            "key": "Lesser Dexterity Anklet",
            "aliases": ["anklet", "dexterity anklet", "lesser dexterity anklet"],
            "typeclass": ITEM,
            "desc": (
                "This anklet is a supple leather strip set with a small moonstone. Tiny "
                "silver stitches along the leather trace the formula Feet: Lesser "
                "Dexterity, and the stone feels light, almost eager to move."
            ),
            "attrs": [
                ("category", "armor"),
                ("slot", "feet"),
                ("material", "leather and moonstone"),
                ("weight", 0.1),
                ("condition", "It is newly enchanted."),
                ("glow", "It glows with a feeble white glow."),
                ("stats_text", "It holds the enchantment Lesser Dexterity."),
                ("valid_verbs", ["wear"]),
                ("value", 30),
                ("crafted", True),
            ],
        }
    ]
    success_message = "You lay the leather strip on the lectern, stitch the formula into it with silver thread and set the moonstone in place. You have made {outputs}. The formula is unharmed."


# Plain data used by the recipes command and by the crafter NPCs.
RECIPE_INFO = [
    {
        "name": "healing salve",
        "needs": "2 moonleaf herbs",
        "tool": "a mortar and pestle",
        "where": "Valenholm Apothecary",
        "teacher": "The Apothecary of Valenholm",
        "makes": "Healing salve (rub it on a wound)",
    },
    {
        "name": "healing potion",
        "needs": "1 healing salve, 1 empty vial, 1 flask of spring water",
        "tool": "a mortar and pestle",
        "where": "Valenholm Apothecary",
        "teacher": "The Apothecary of Valenholm",
        "makes": "Lesser healing potion (drink it)",
    },
    {
        "name": "simple blade",
        "needs": "1 iron ingot, 1 leather strip",
        "tool": "a forge",
        "where": "Valenholm Blacksmith",
        "teacher": "The Blacksmith of Valenholm",
        "makes": "Simple iron blade (wield it)",
    },
    {
        "name": "mana charm",
        "needs": "1 silver chain, 1 moonstone, and Formula: Chest: Lesser Mana (kept)",
        "tool": "an enchanting lectern",
        "where": "Mage Guild",
        "teacher": "The Enchanter of the Mage Guild",
        "makes": "Lesser Mana Charm (wear it)",
    },
    {
        "name": "dexterity anklet",
        "needs": "1 leather strip, 1 moonstone, and Formula: Feet: Lesser Dexterity (kept)",
        "tool": "an enchanting lectern",
        "where": "Mage Guild",
        "teacher": "The Enchanter of the Mage Guild",
        "makes": "Lesser Dexterity Anklet (wear it)",
    },
]

# ---------------------------------------------------------------------------
# Native Evennia CraftingRecipe port for world.alchemy_crafting.CRAFT_RECIPES
# ---------------------------------------------------------------------------
ALCHEMY_EVENNIA_RECIPES = {}


def _build_alchemy_crafting_recipes():
    """Register native evennia.contrib.game_systems.crafting.CraftingRecipe classes
    for every recipe in world.alchemy_crafting.CRAFT_RECIPES so Evennia's native
    crafting system and CmdCraft can discover and craft them directly.
    """
    try:
        from world.alchemy_crafting import CRAFT_RECIPES
    except Exception:
        return {}

    guild_tool = {
        "alchemy": ("alembic", "an alchemical alembic"),
        "poisoncraft": ("mortar", "a poisoner's mortar"),
        "bartender": ("shaker", "a tavern mixing shaker"),
    }
    built = {}
    for slug, spec in CRAFT_RECIPES.items():
        rname = slug.replace("_", " ")
        display = str(spec.get("name") or rname.title())
        guild = str(spec.get("guild") or "alchemy")
        tool_tag, tool_label = guild_tool.get(guild, ("mortar", "a mortar and pestle"))
        reagents = spec.get("reagents") or {}
        c_tags = []
        c_names = []
        for rkey, qty in reagents.items():
            for _ in range(max(1, int(qty))):
                c_tags.append(str(rkey))
                c_names.append(str(rkey).replace("_", " "))
        cls_name = "Recipe" + "".join(p.capitalize() for p in slug.split("_"))
        proto = {
            "key": display,
            "aliases": [rname, slug, display.lower()],
            "typeclass": ITEM,
            "desc": "A freshly crafted %s (%s)." % (display, guild),
            "attrs": [
                ("category", "consumable"),
                ("item_slug", slug),
                ("crafting_guild", guild),
                ("crafted", True),
                ("uses_left", 1),
            ],
            "tags": [(slug, "crafting_material")],
        }
        recipe_cls = type(
            cls_name,
            (CraftingRecipe,),
            {
                "__doc__": "Evennia CraftingRecipe ported from alchemy_crafting: %s." % display,
                "name": rname,
                "aliases": [slug],
                "tool_tags": [tool_tag],
                "tool_names": [tool_label],
                "consumable_tags": c_tags,
                "consumable_names": c_names,
                "output_prototypes": [proto],
                "success_message": "You finish crafting {outputs}.",
            },
        )
        globals()[cls_name] = recipe_cls
        built[slug] = recipe_cls
    return built


ALCHEMY_EVENNIA_RECIPES = _build_alchemy_crafting_recipes()
