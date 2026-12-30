"""
Canonical Islands of Myth travel commands for HOLM:
  - rub <lodestone> : activate a lodestone to teleport to its inscribed destination
  - gp              : chant 'cape om ell' to open a magical portal to the Adventurers' Guild
  - ep              : enter an open magical portal in the room

Uses Evennia core objects and evennia.utils.delay for portal expiry.
"""

from evennia import Command
from evennia.objects.models import ObjectDB
from evennia.utils import delay
from evennia.utils.create import create_object

GUILD_PORTAL_SP_COST = 25
GUILD_PORTAL_LIFETIME = 120


def _find_adventurer_guild():
    dest = ObjectDB.objects.filter(db_key__iexact="Adventurer Guild Entrance").first()
    if not dest:
        dest = ObjectDB.objects.filter(db_key__icontains="Adventurer Guild Entrance").first()
    return dest


def _expire_portal(portal_id):
    obj = ObjectDB.objects.filter(id=portal_id).first()
    if obj:
        loc = obj.location
        if loc:
            loc.msg_contents("The magical portal shimmers and collapses into thin air.")
        obj.delete()


class CmdRub(Command):
    """
    Rub a lodestone to teleport to its inscribed destination.

    Usage:
      rub <lodestone>
    """

    key = "rub"
    locks = "cmd:all()"
    help_category = "Travel"

    def func(self):
        caller = self.caller
        query = (self.args or "").strip().lower()
        if not query:
            caller.msg("Rub what?")
            return
        candidates = list(caller.contents)
        if caller.location:
            candidates.extend(caller.location.contents)
        stone = None
        for obj in candidates:
            if obj is caller:
                continue
            key_l = (obj.key or "").lower()
            aliases_l = [a.lower() for a in obj.aliases.all()]
            if query == key_l or query in aliases_l or query in key_l:
                if getattr(obj.db, "is_lodestone", False) or "lodestone" in key_l:
                    stone = obj
                    break
        if stone is None:
            caller.msg("You do not see any lodestone like '%s' here." % query)
            return

        charges = getattr(stone.db, "charges", None)
        if charges is not None and int(charges) <= 0:
            caller.msg("The lodestone is spent and cold.")
            return

        from world import room_lock

        recall_ok, recall_msg = room_lock.can_recall_out(caller, caller.location)
        if not recall_ok:
            caller.msg(recall_msg)
            return

        dest = getattr(stone.db, "destination_room", None)
        if isinstance(dest, str):
            dest = ObjectDB.objects.filter(db_key__iexact=dest).first()
        if dest is None:
            dest = _find_adventurer_guild()
        if dest is None:
            caller.msg("The lodestone hums, but cannot find its destination.")
            return

        stone_name = stone.key or "a small lodestone"
        caller.msg(
            "You rub %s. You start to get fuzzy, and then fade from view completely." % stone_name
        )
        old_loc = caller.location
        if old_loc:
            old_loc.msg_contents(
                "%s rubs %s, turns fuzzy, and fades from view." % (caller.key, stone_name),
                exclude=[caller],
            )
        if charges is not None:
            new_charges = max(0, int(charges) - 1)
            stone.db.charges = new_charges
            if new_charges <= 0:
                caller.msg("The lodestone crumbles to dust.")
                stone.delete()
        caller.move_to(dest, quiet=False)


class CmdGuildPortal(Command):
    """
    Chant 'cape om ell' to open a magical portal to the Adventurers' Guild.

    Usage:
      gp
      guild portal
    """

    key = "gp"
    aliases = ["guild portal", "guildportal"]
    locks = "cmd:all()"
    help_category = "Travel"

    def func(self):
        caller = self.caller
        loc = caller.location
        if not loc:
            caller.msg("You have nowhere to open a portal.")
            return
        from world import room_lock

        recall_ok, recall_msg = room_lock.can_recall_out(caller, loc)
        if not recall_ok:
            caller.msg(recall_msg)
            return
        dest = _find_adventurer_guild()
        if dest is None:
            caller.msg("The Adventurers' Guild Entrance could not be found.")
            return

        if getattr(caller.db, "sp", None) is not None:
            sp = int(caller.db.sp or 0)
            if sp < GUILD_PORTAL_SP_COST:
                caller.msg("You do not have enough spell points to open a guild portal.")
                return
            caller.db.sp = sp - GUILD_PORTAL_SP_COST

        caller.msg(
            "You begin to chant.\n\n"
            "You finish the chant.\n"
            "You mutter the words 'cape om ell'\n"
            "You create a magical portal to the adventurers guild."
        )
        loc.msg_contents(
            "%s mutters 'cape om ell' and opens a shimmering portal to the Adventurers' Guild." % caller.key,
            exclude=[caller],
        )

        # Reuse existing open portal if one is already in the room
        existing = None
        for obj in loc.contents:
            if getattr(obj.db, "is_guild_portal", False):
                existing = obj
                break
        if existing is None:
            portal = create_object(
                "typeclasses.objects.Object",
                key="a magical portal",
                location=loc,
                aliases=["portal", "guild portal"],
            )
            portal.locks.add("get:false()")
            portal.db.is_guild_portal = True
            portal.db.portal_destination = dest
            portal.db.desc = "A shimmering oval portal leading back to the Adventurers' Guild Entrance. Type 'ep' to enter."
            try:
                delay(GUILD_PORTAL_LIFETIME, _expire_portal, portal.id)
            except Exception:
                pass


class CmdEnterPortal(Command):
    """
    Enter an open magical portal in the room.

    Usage:
      ep
      enter portal
    """

    key = "ep"
    aliases = ["enter portal", "enterportal"]
    locks = "cmd:all()"
    help_category = "Travel"

    def func(self):
        caller = self.caller
        loc = caller.location
        from world import reincarnation_portal
        if loc and reincarnation_portal.here(caller):
            verb = (self.cmdstring or "").lower()
            arg = (self.args or "").strip()
            if not arg and verb in ("ep", "enter portal", "enterportal"):
                arg = "portal"
            if reincarnation_portal.enter(caller, arg):
                return
        if not loc:
            caller.msg("There is no portal here.")
            return
        portal = None
        for obj in loc.contents:
            if getattr(obj.db, "is_guild_portal", False) or getattr(obj.db, "portal_destination", None) is not None:
                portal = obj
                break
        if portal is None:
            caller.msg("There is no open portal here to enter.")
            return
        from world import room_lock

        recall_ok, recall_msg = room_lock.can_recall_out(caller, loc)
        if not recall_ok:
            caller.msg(recall_msg)
            return
        dest = getattr(portal.db, "portal_destination", None) or _find_adventurer_guild()
        if dest is None:
            caller.msg("The portal flickers and leads nowhere.")
            return
        loc.msg_contents("%s steps into the magical portal and vanishes." % caller.key, exclude=[caller])
        caller.move_to(dest, quiet=False)


def travel_canon_commands():
    return [CmdRub(), CmdGuildPortal(), CmdEnterPortal()]
