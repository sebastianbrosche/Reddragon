"""
The Valenholm map command.

Draws Sebastian's ASCII Map of Valenholm with the legend, and marks the
player's current position with a bright yellow @.
"""

from evennia import Command

from world.illium import load_data


def _room_map_pos(room):
    if not room:
        return None, None
    zone = room.attributes.get("map_zone")
    pos = room.attributes.get("map_pos")
    if zone == "illium" and pos:
        return list(pos), room
    return None, room


class CmdMap(Command):
    """
    Show the map of Valenholm.

    Usage:
      map

    A bright @ marks where you are standing.
    """

    key = "map"
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        data = load_data()
        lines = list(data["map"])
        room = caller.location
        from world import island_shops

        if island_shops.is_hidden_room(room):
            caller.msg("You see no map of this area.")
            return
        local = island_shops.public_map(room)
        if local is not None:
            caller.msg(local)
            return
        pos, _ = _room_map_pos(room)
        note = None
        from world import newbie_rotation as nr
        at_shrine = bool(room is not None and getattr(room.db, "area_id", None) == "gnosis_shrine")
        if nr.active() and (at_shrine or nr.room_area(room)):
            open_lines = ["Open portals at Gnosis's Shrine:"] + nr.short_area_list()
            if pos is None:
                here = nr.room_area(room)
                from world.gnosis import AREAS_BY_ID
                if here:
                    current = AREAS_BY_ID[here]
                    open_lines.insert(0, "You are in %s: %s" % (current["name"], room.key))
                    open_lines.insert(1, "Head to the entrance and type portal to return to Gnosis.")
                caller.msg(chr(10).join(open_lines))
                return
            lines.extend([""] + open_lines)
        if pos is None:
            caller.msg("You see no map of this area.")
            return
        row, col = int(pos[0]), int(pos[1])
        out = []
        for i, line in enumerate(lines):
            # Evennia treats | as markup. Double every pipe in the ASCII art
            # before inserting the coloured @ marker.
            if i == row and 0 <= col < len(line):
                left = line[:col].replace("|", "||")
                right = line[col + 1:].replace("|", "||")
                line = left + "|Y@|n" + right
            else:
                line = line.replace("|", "||")
            out.append(line)
        kind = room.attributes.get("illium_kind")
        if room.tags.has("adv_guild_entrance", category="iom_id"):
            note = "You are inside the Adventurers' Guild."
        elif kind == "fountain":
            note = "You are inside the Heart of Valenholm, the fountain of Tidebell Square."
        elif kind == "landmark":
            note = "You are inside %s." % room.key
        out.append("")
        out.append("    |Y@|n = You are here")
        try:
            from world import ferry_service

            out.extend(ferry_service.map_lines())
        except Exception:
            pass
        if note:
            # Keep the note inside a phone screen (38 columns).
            import textwrap

            out.extend(textwrap.wrap(note, width=38, initial_indent="    ", subsequent_indent="    "))
        caller.msg("\n".join(out))
