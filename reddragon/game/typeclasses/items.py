"""
Game items for HOLM: equipment, weapons and consumables.

Every spawned starter item is a GameItem tagged with its catalog id in the
tag category "starter_eq". State that changes while playing (kept, worn,
wielded, empty) lives in Attributes on the object.
"""

from evennia.objects.objects import DefaultObject

from .objects import ObjectParent

STARTER_TAG_CATEGORY = "starter_eq"

# Order used by the equipment box.
SLOT_ORDER = [
    "head", "second head", "eyes", "neck", "cloak", "torso", "amulet",
    "arms", "left arm", "right arm", "hands", "left hand", "right hand",
    "left finger", "right finger", "belt", "legs", "left leg", "right leg",
    "feet", "left foot", "right foot", "held", "weapon",
]

# Slots an item can go into, by the slot named on the item.
SLOT_CHOICES = {
    "finger": ["left finger", "right finger"],
    "arms": ["arms"],
    "hands": ["hands"],
    "legs": ["legs"],
    "foot": ["left foot", "right foot"],
}

# Paired generic vs split left/right body slot conflicts.
# Wearing a paired piece blocks both split slots, and wearing either split
# slot blocks the paired piece so players cannot stack 3 pieces on one limb pair.
PAIRED_SLOT_CONFLICTS = {
    "feet": ("left foot", "right foot"),
    "left foot": ("feet",),
    "right foot": ("feet",),
    "legs": ("left leg", "right leg"),
    "left leg": ("legs",),
    "right leg": ("legs",),
    "arms": ("left arm", "right arm"),
    "left arm": ("arms",),
    "right arm": ("arms",),
    "hands": ("left hand", "right hand"),
    "left hand": ("hands",),
    "right hand": ("hands",),
}

SLOT_NAME_ALIASES = {
    "lfoot": "left foot",
    "rfoot": "right foot",
    "left boot": "left foot",
    "right boot": "right foot",
    "boots": "feet",
    "lleg": "left leg",
    "rleg": "right leg",
    "left legging": "left leg",
    "right legging": "right leg",
    "larm": "left arm",
    "rarm": "right arm",
    "lhand": "left hand",
    "rhand": "right hand",
    "lfinger": "left finger",
    "rfinger": "right finger",
    "ring": "finger",
    "rings": "finger",
}


def normalize_slot_name(slot_name):
    """Normalize slot names across underscore/space forms and common aliases."""
    if not slot_name:
        return ""
    key = " ".join(str(slot_name).strip().lower().replace("_", " ").split())
    return SLOT_NAME_ALIASES.get(key, key)


def is_game_item(obj):
    return bool(obj) and obj.is_typeclass("typeclasses.items.GameItem", exact=False)


class GameItem(ObjectParent, DefaultObject):
    """A takeable item: general item, weapon, armor or consumable."""

    def at_post_move(self, source_location, move_type="move", **kwargs):
        super().at_post_move(source_location, move_type=move_type, **kwargs)
        if getattr(self.db, "beast_part", False) and getattr(self.location, "has_account", False):
            try:
                from world import part_quips

                part_quips.on_pickup(self, self.location, source=source_location)
            except Exception:
                pass
        if self.location is not None and (
            getattr(self.location, "has_account", False)
            or str(getattr(self.location, "db_typeclass_path", "") or "").endswith("characters.Character")
        ):
            try:
                from world import item_history

                item_history.record_owner(self, self.location)
            except Exception:
                pass


    def at_object_creation(self):
        self.db.category = "general"
        self.db.slot = None
        self.db.material = None
        self.db.weight = 0.5
        self.db.condition = "It is in near-mint condition and is as good as new."
        self.db.weapon_type = None
        self.db.length = None
        self.db.two_handed = False
        self.db.stats = None
        self.db.stats_text = None
        self.db.glow = None
        self.db.craft = None
        self.db.kept = False
        self.db.worn_slot = None
        self.db.wielded = False
        self.db.consumable_type = None
        self.db.valid_verbs = []
        self.db.preferred_verb = None
        self.db.uses_left = None
        self.db.empty = False
        self.db.plural = None
        self.locks.add("get:true()")

    # ----- state helpers -------------------------------------------------
    @property
    def is_worn(self):
        return bool(self.db.worn_slot)

    @property
    def is_wielded(self):
        return bool(self.db.wielded)

    @property
    def is_equipped(self):
        return self.is_worn or self.is_wielded

    @property
    def is_kept(self):
        return bool(self.db.kept)

    def state_flags(self):
        flags = []
        if self.db.consumable_type == "flask" and self.db.empty:
            flags.append("(empty)")
        if self.is_worn:
            flags.append("(worn)")
        if self.is_wielded:
            flags.append("(wielded)")
        if self.is_kept:
            flags.append("[kept]")
        try:
            if self.attributes.get("is_charm"):
                from world import jeweler

                holder = self.location
                active = holder is not None and any(o.id == self.id for o in jeweler.active_charms(holder))
                flags.append("(charm)" if active else "(charm inactive)")
        except Exception:
            pass
        return flags

    def inventory_label(self):
        flags = self.state_flags()
        return self.key + (" " + " ".join(flags) if flags else "")

    def slot_choices(self):
        slot = (self.db.slot or "").lower()
        if slot in SLOT_CHOICES:
            return list(SLOT_CHOICES[slot])
        return [slot] if slot else []

    def plural_name(self):
        def _strip_article(text):
            low = text.lower()
            if low.startswith("an "):
                return text[3:].strip()
            if low.startswith("a "):
                return text[2:].strip()
            return text.strip()

        if self.db.plural:
            return _strip_article(str(self.db.plural))
        key = _strip_article(str(self.key or ""))
        if key.endswith(("s", "x", "ch", "sh")):
            return key + "es"
        return key + "s"

    # ----- appearance ----------------------------------------------------
    def get_display_name(self, looker=None, **kwargs):
        name = super().get_display_name(looker, **kwargs)
        if self.db.glow:
            name += " (glowing)"
        return name

    def return_appearance(self, looker, **kwargs):
        lines = [self.db.desc or "You see nothing special."]
        if self.db.glow:
            lines.append(self.db.glow)
        category = self.db.category
        if category == "armor" and self.db.slot:
            slot = self.db.worn_slot or self.db.slot
            lines.append("This armor covers the %s." % slot)
        if category == "weapon":
            if self.db.weapon_type:
                lines.append("It is a %s type weapon." % self.db.weapon_type)
            if self.db.length:
                lines.append("It is about %s long." % self.db.length)
        if self.db.material:
            verb = "made" if category == "weapon" else "constructed"
            lines.append("It is %s from %s." % (verb, self.db.material))
        if self.is_kept:
            lines.append("Marked as 'Kept'")
        weight = self.db.weight
        if weight is not None:
            try:
                kg = float(weight)
            except (TypeError, ValueError):
                kg = None
            if kg is not None:
                # Sebastian 29 Dec: describe weight in words, not exact kg.
                if kg < 0.5:
                    lines.append("It is very light.")
                elif kg <= 1.5:
                    lines.append("It is lightweight.")
                elif kg <= 4:
                    lines.append("It has a decent heft.")
                elif kg <= 10:
                    lines.append("It is heavy.")
                else:
                    lines.append("It is very heavy.")
        if self.db.craft:
            lines.append(self.db.craft)
        if category == "weapon" and self.db.two_handed:
            lines.append("You feel you can wield it with both hands.")
        if self.db.consumable_type == "flask" and self.db.empty:
            lines.append("It is empty.")
        if self.db.condition:
            lines.append(self.db.condition)
        if category == "weapon" and (self.db.magic or self.db.weapon_proc):
            lines.append("Now and then its magic lashes out for extra damage.")
        if self.db.slot_starter and looker is not None:
            # Sebastian 29 Dec: set pieces say they match on look, only if you own another.
            try:
                from world.slot_machine import owned_items
                others = [o for objs in owned_items(looker).values() for o in objs if o.pk != self.pk and o.db.slot_starter]
                if others:
                    lines.append("It looks like it is from the same batch as your other equipment. Same smell, too.")
            except Exception:
                pass
        try:
            from world import item_history
            prov = item_history.format_provenance(self)
            if prov:
                lines.append(prov)
        except Exception:
            pass
        if self.db.stats_text:
            lines.append(self.db.stats_text)
        return "\n".join(lines)
