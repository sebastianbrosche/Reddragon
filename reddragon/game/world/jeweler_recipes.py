"""
Gem + gold forging recipes for the Valenholm Jeweler.

Built on Evennia's own crafting contrib (evennia.contrib.game_systems.crafting).
Each recipe consumes one gem (a crafting material) at the Jeweler's bench (a
crafting tool) and charges gold from the crafter's purse.

This module holds only recipe classes, because Evennia loads every public
callable in a CRAFT_RECIPE_MODULES module as a recipe class.

Set in server/conf/settings.py:
    CRAFT_RECIPE_MODULES = ["world.crafting_recipes", "world.jeweler_recipes"]
"""

from evennia.contrib.game_systems.crafting import CraftingRecipe
from evennia.contrib.game_systems.crafting.crafting import CraftingValidationError

from world import jeweler as JW

ITEM = "typeclasses.items.GameItem"
_CHARM_TIER_BY_GEM = {1: "small", 2: "grand", 3: "relic"}


class _JewelerRecipeBase(CraftingRecipe):
    """Base for gem + gold forging at the Jeweler's bench."""

    tool_tags = ["jeweler_bench"]
    tool_names = ["the jeweler's bench"]
    gem = None
    form = None
    gold_fee = 0

    error_tool_missing_message = "Daphne needs {missing} to forge that. Visit the Valenholm Jeweler."
    success_message = "Daphne sets the gem, works the metal and hands you {outputs}."

    def pre_craft(self, **kwargs):
        from world import shop_economy as SE

        super().pre_craft(**kwargs)
        if JW.jeweler_here(self.crafter) is None:
            err = "Only the Jeweler can forge gems. Go to Daphne in the Valenholm Jeweler."
            self.msg(err)
            raise CraftingValidationError(err)
        have = SE.purse(self.crafter)
        if have < int(self.gold_fee):
            err = "Daphne asks %s to forge %s, but you carry only %s." % (
                SE.gold_text(self.gold_fee), self.name, SE.gold_text(have))
            self.msg(err)
            raise CraftingValidationError(err)

    def post_craft(self, craft_result, **kwargs):
        from world import shop_economy as SE

        result = super().post_craft(craft_result, **kwargs)
        if craft_result:
            SE.add_purse(self.crafter, -int(self.gold_fee))
            for obj in craft_result:
                obj.location = self.crafter
            self.msg("Daphne takes %s for the work. You carry %s." % (
                SE.gold_text(self.gold_fee), SE.gold_text(SE.purse(self.crafter))))
        return result


def _make_recipe(gem, form):
    bonuses = JW.forged_bonuses(gem, form)
    fee = JW.forge_fee(gem, form)
    key = JW.forged_key(gem, form)
    piece = JW._piece(key, fee * 2, JW.FORMS[form]["kind"], bonuses,
                   "A %s forged by Daphne the Master Jeweler, set with %s %s." % (
                       JW.FORMS[form]["noun"].lower(), "an" if gem[0] in "aeiou" else "a", gem),
                   tier=_CHARM_TIER_BY_GEM[JW.GEMS[gem]["tier"]] if form == "charm" else None,
                   weight=0.1 if form != "necklace" else 0.2,
                   roles=JW.GEMS[gem]["roles"])
    attrs = [(k, v) for k, v in piece["extra"].items()]
    attrs += [("material", piece["material"]), ("weight", piece["weight"]),
              ("desc_unused", ""), ("value", fee * 2), ("shop_base_price", fee * 2),
              ("crafted", True), ("condition", "It is freshly forged.")]
    proto = {
        "key": key,
        "aliases": [key.lower(), "%s %s" % (gem, form), form],
        "typeclass": ITEM,
        "desc": piece["desc"],
        "attrs": [a for a in attrs if a[0] != "desc_unused"],
    }
    gem_tag = gem
    cls = type(
        "Recipe%s%s" % (gem.capitalize(), form.capitalize()),
        (_JewelerRecipeBase,),
        {
            "name": "%s %s" % (gem, form),
            "gem": gem,
            "form": form,
            "gold_fee": fee,
            "consumable_tags": [gem_tag],
            "consumable_names": ["%s %s" % ("an" if gem[0] in "aeiou" else "a", gem)],
            "output_prototypes": [proto],
            "__doc__": "Forge %s %s from %s %s and %d gold at the Jeweler." % (
                "an" if gem[0] in "aeiou" else "a", gem, "a", form, fee),
        },
    )
    return cls


JEWELER_RECIPES = {}
for _gem_name in JW.GEMS:
    for _form in JW.FORMS:
        _cls = _make_recipe(_gem_name, _form)
        JEWELER_RECIPES[_cls.name] = _cls
        globals()[_cls.__name__] = _cls


