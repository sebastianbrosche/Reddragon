"""
Druid gathering: roots, leaves and bindings in forests and groves.

Usage:
  gather roots
  gather leaves
  gather binding

No em dashes or en dashes.
"""

import random
import time

from evennia import Command
from evennia.utils.create import create_object

FOREST_WORDS = (
    "forest", "grove", "wood", "pinewood", "glade", "canopy", "tree", "trees",
    "birch", "oak", "cedar", "root", "druid", "thicket", "copse", "hollow",
)
NOT_FOREST = ("bench", "pile", "kelp", "driftwood", "wooden", "guild hall")

GATHER_WAIT = 20

ITEMS = {
    "roots": ("Root", "druid root", ["root", "roots"], "A thick, flexible root pulled from forest soil."),
    "leaves": ("Handful of leaves", "druid leaf", ["leaves", "leaf", "handful of leaves"],
               "A handful of broad, tough leaves, good for a leaf blade."),
    "binding": ("Binding vine", "druid binding", ["binding", "vine", "bindings"],
                "A tough vine that binds roots and leaves together."),
}

FOUND = {
    "roots": ["You dig out a root. It comes up reluctantly.", "You pull a root free. The ground sighs.",
              "A root, still holding a little dirt and pride."],
    "leaves": ["You gather a handful of tough leaves.", "You pick leaves that look willing to be sharp.",
               "Leaves. More than you need, fewer than the tree had."],
    "binding": ["You cut a length of tough vine.", "You find a vine strong enough to bind.",
                "A binding vine, twisted and useful."],
}


def is_forest(room):
    if room is None:
        return False
    text = " ".join([
        str(room.key or ""),
        str(getattr(room.db, "terrain", "") or ""),
        str(getattr(room.db, "area", "") or ""),
        str(getattr(room.db, "zone", "") or ""),
    ]).lower()
    if any(w in str(room.key or "").lower() for w in NOT_FOREST):
        return False
    return any(w in text for w in FOREST_WORDS)


class CmdGatherDruid(Command):
    """
    Gather roots, leaves or bindings in a forest or grove, for Druid crafting.

    Usage:
      gather roots
      gather leaves
      gather binding
    """

    key = "gather roots"
    aliases = ["gather leaves", "gather binding", "gather root", "gather leaf",
               "gather vines", "gather vine", "gather bindings"]
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        caller = self.caller
        text = (self.cmdstring + " " + (self.args or "")).lower()
        kind = None
        for k, words in (("roots", ("root",)), ("leaves", ("leaf", "leaves")), ("binding", ("binding", "vine"))):
            if any(w in text for w in words):
                kind = k
                break
        if kind is None:
            caller.msg("Gather what? Try: gather roots, gather leaves, gather binding.")
            return
        if not is_forest(caller.location):
            caller.msg(random.choice([
                "There are no forest roots or leaves here. Try a forest or grove.",
                "This is not a forest or a grove. Nothing here is worth gathering.",
                "You look for roots. You find floor. Try a forest or grove.",
            ]))
            return
        last = float(caller.db.druid_gather_at or 0)
        left = GATHER_WAIT - (time.time() - last)
        if left > 0:
            caller.msg("You just gathered here. Wait %d seconds." % max(1, int(left)))
            return
        key, tag, aliases, desc = ITEMS[kind]
        obj = create_object("typeclasses.items.GameItem", key=key, location=caller)
        for a in aliases:
            obj.aliases.add(a)
        obj.tags.add(tag, category="crafting_material")
        obj.db.desc = desc
        obj.db.weight = 0.3
        obj.db.value = 1
        caller.db.druid_gather_at = time.time()
        caller.msg(random.choice(FOUND[kind]))


def gather_commands():
    return [CmdGatherDruid()]
