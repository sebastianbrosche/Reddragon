"""
Exits for Reddragon.
"""

from evennia.objects.objects import DefaultExit


class Exit(DefaultExit):
    pass


class BoundaryExit(DefaultExit):
    """An exit that leads somewhere not built yet. It never moves the player."""

    def at_traverse(self, traversing_object, target_location, **kwargs):
        dest = self.db.boundary_dest or "somewhere not built yet"
        traversing_object.msg(f"That way leads to {dest}, which is not built yet.")
