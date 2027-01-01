"""
Exits for HOLM.
"""

from evennia.objects.objects import DefaultExit


def has_underwater_breathing(obj):
    """Return True if obj is wearing an underwater-breathing item (e.g. Ahab's ring)."""
    if obj is None:
        return False
    for item in getattr(obj, "contents", []) or []:
        if getattr(item.db, "underwater_breathing", False) and (
            getattr(item, "is_worn", False) or bool(getattr(item.db, "worn_slot", None))
        ):
            return True
    return False


class Exit(DefaultExit):
    def at_traverse(self, traversing_object, target_location, **kwargs):
        hidden_shop = getattr(self.db, "hidden_shop", None)
        if hidden_shop:
            from world import island_shops

            if not island_shops.discovered(traversing_object, hidden_shop):
                traversing_object.msg("You see nothing unusual there.")
                return
        if target_location is not None and getattr(target_location.db, "area_id", None):
            from world import newbie_rotation as nr
            if nr.is_player(traversing_object) and nr.blocked_entry(traversing_object.location, target_location):
                traversing_object.msg(nr.CLOSED_MESSAGE)
                return False
        guild = getattr(self.db, "guild_reveal_for", None)
        if guild:
            try:
                from world import guild_reveal
                if not guild_reveal.portal_visible_exit(traversing_object, self):
                    traversing_object.msg(guild_reveal.door_refusal(traversing_object, guild))
                    return
            except Exception:
                pass
        if not getattr(getattr(traversing_object, "ndb", None), "_room_lock_flee_pass", False):
            try:
                from world import room_lock

                allowed, lock_msg = room_lock.can_walk_out(traversing_object, traversing_object.location)
                if not allowed:
                    traversing_object.msg(lock_msg)
                    return
            except Exception:
                pass
        if target_location is not None and getattr(target_location.db, "is_underwater", False):
            # Only check players / characters (not monsters or NPCs)
            if not getattr(traversing_object.db, "is_monster", False):
                if not has_underwater_breathing(traversing_object):
                    traversing_object.msg(
                        "|rYour lungs burn! You cannot breathe\n"
                        "underwater without Ahab's ring!|n"
                    )
                    # Light non-lethal choking damage (never kills)
                    hp = getattr(traversing_object.db, "hp", None)
                    if hp is not None and int(hp) > 1:
                        dmg = min(3, int(hp) - 1)
                        traversing_object.db.hp = int(hp) - dmg
                        traversing_object.msg(
                            "You swallow saltwater (-%d HP) and\n"
                            "gasp back toward the beach." % dmg
                        )
                    # If somehow already underwater without the ring, bounce back to surface
                    cur = getattr(traversing_object, "location", None)
                    if cur is not None and getattr(cur.db, "is_underwater", False):
                        surf_id = getattr(cur.db, "surface_room_id", None)
                        if surf_id:
                            from world.gnosis import _find_by_tag
                            surf = _find_by_tag("room_" + surf_id)
                            if surf is not None:
                                traversing_object.move_to(surf, quiet=False)
                    return
                cur = getattr(traversing_object, "location", None)
                if cur is None or not getattr(cur.db, "is_underwater", False):
                    traversing_object.msg(
                        "|cAhab's ring hums as you dive\n"
                        "beneath the waves.|n"
                    )
        try:
            from world import gossamer_swamp
            if gossamer_swamp.is_dragged_under(traversing_object):
                traversing_object.msg("|rYou are pinned in the mire and cannot break free yet!|n")
                return
            target_location = gossamer_swamp.maybe_wisp_mislead(traversing_object, self, target_location)
        except Exception:
            pass
        super().at_traverse(traversing_object, target_location, **kwargs)

    def at_failed_traverse(self, traversing_object, **kwargs):
        from commands.movement import NO_EXIT_MSG
        traversing_object.msg(NO_EXIT_MSG)


class BoundaryExit(DefaultExit):
    """An exit that leads somewhere not built yet. It never moves the player."""

    def at_traverse(self, traversing_object, target_location, **kwargs):
        from commands.movement import NO_EXIT_MSG
        traversing_object.msg(NO_EXIT_MSG)
