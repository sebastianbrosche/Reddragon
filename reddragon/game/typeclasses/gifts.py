"""Bound gift tickets. They stay with the character who received them."""

from evennia.objects.models import ObjectDB
from typeclasses.items import GameItem


def _get_location(self):
    return self.db_location


def _set_location(self, location):
    owner = self.attributes.get("gift_owner") if self.pk else None
    if owner is not None:
        target = location
        if isinstance(location, (str, int)):
            from evennia.utils.utils import dbref
            ident = dbref(location)
            target = ObjectDB.objects.filter(id=ident).first() if ident else None
        if target is None or getattr(target, "pk", None) != owner.pk:
            from world.gifts import warn
            warn(owner, "%s is bound to you and stays in your inventory." % self.key)
            return
    ObjectDB.location.fset(self, location)


class BoundGiftTicket(GameItem):
    location = property(_get_location, _set_location)

    def at_pre_move(self, destination, move_type="move", **kwargs):
        owner = self.db.gift_owner
        if owner is not None and destination != owner:
            return False
        return super().at_pre_move(destination, move_type=move_type, **kwargs)

    def at_pre_get(self, getter, **kwargs):
        owner = self.db.gift_owner
        if owner is not None and getter != owner:
            return False
        return super().at_pre_get(getter, **kwargs)

    def at_pre_give(self, giver, getter, **kwargs):
        from world.gifts import warn
        warn(giver, "This ticket is bound to you. It cannot be traded or sold.")
        return False

    def at_pre_drop(self, dropper, **kwargs):
        from world.gifts import warn
        warn(dropper, "This ticket is bound to you and stays in your inventory.")
        return False

    @property
    def is_kept(self):
        return True

    def return_appearance(self, looker, **kwargs):
        from world.gifts import render
        return render(super().return_appearance(looker, **kwargs))
