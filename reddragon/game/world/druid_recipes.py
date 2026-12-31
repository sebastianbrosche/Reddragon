"""
Druid woodsman recipes: root staff and leaf blade.

Built on Evennia's own crafting contrib
(evennia.contrib.game_systems.crafting.CraftingRecipe). Only Druids (the
nature base, stored as Shapeshifter) and Thornblades (stored as
Grovekeeper) may craft these. Ingredients are gathered in forests and
groves with: gather roots, gather leaves, gather binding.

This module holds only recipe classes, because Evennia loads every public
callable in a CRAFT_RECIPE_MODULES module as a recipe class.

No em dashes or en dashes.
"""

import random

from evennia.contrib.game_systems.crafting import CraftingRecipe
from world import druid_craft
from evennia.contrib.game_systems.crafting.crafting import CraftingValidationError

ITEM = "typeclasses.items.GameItem"

class _DruidRecipe(CraftingRecipe):
    error_tool_missing_message = "You need {missing}."

    def pre_craft(self, **kwargs):
        super().pre_craft(**kwargs)
        if not druid_craft.is_druid_crafter(self.crafter):
            err = random.choice(druid_craft.NOT_DRUID_LINES)
            self.msg(err)
            raise CraftingValidationError(err)

    def post_craft(self, craft_result, **kwargs):
        result = super().post_craft(craft_result, **kwargs)
        if craft_result:
            for obj in craft_result:
                obj.location = self.crafter
            self.msg(random.choice(druid_craft.CRAFT_LINES))
        return result


class RootStaffRecipe(_DruidRecipe):
    """Craft a root staff from two roots gathered in a forest or grove."""

    name = "root staff"
    consumable_tags = ["druid root", "druid root"]
    consumable_names = ["a root", "a second root"]
    output_prototypes = [{
        "key": "Root staff",
        "aliases": ["root staff", "staff", "rootstaff"],
        "typeclass": ITEM,
        "desc": "A staff grown from twisted roots, bound by a Druid woodsman. Rough, heavy and stubborn.",
        "attrs": [
            ("category", "weapon"), ("slot", "weapon"), ("weight", 1.4), ("value", 16),
            ("material", "root"), ("weapon_type", "blunt"), ("weapon_family", "staff"),
            ("damage_type", "blunt"), ("length", "150 cm"), ("two_handed", True),
            ("damage_bonus", 2), ("stats_text", "Stats: damage bonus 2."),
            ("valid_verbs", ["wield"]), ("preferred_verb", "wield"),
            ("druid_weapon", "root staff"), ("crafted", True),
        ],
    }]


class LeafBladeRecipe(_DruidRecipe):
    """Craft a leaf blade from leaves and a binding gathered in a forest or grove."""

    name = "leaf blade"
    consumable_tags = ["druid leaf", "druid leaf", "druid binding"]
    consumable_names = ["a handful of leaves", "a second handful of leaves", "a binding"]
    output_prototypes = [{
        "key": "Leaf blade",
        "aliases": ["leaf blade", "leafblade"],
        "typeclass": ITEM,
        "desc": "A living blade of layered leaves, bound at the grip by a Druid woodsman.",
        "attrs": [
            ("category", "weapon"), ("slot", "weapon"), ("weight", 0.7), ("value", 24),
            ("material", "living leaf"), ("weapon_type", "slash"), ("weapon_family", "leaf"),
            ("damage_type", "slash"), ("length", "55 cm"), ("two_handed", False),
            ("damage_bonus", 2), ("stats_text", "Stats: damage bonus 2."),
            ("valid_verbs", ["wield"]), ("preferred_verb", "wield"),
            ("druid_weapon", "leaf blade"), ("crafted", True),
        ],
    }]
