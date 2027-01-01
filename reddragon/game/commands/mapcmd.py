"""
The Valenholm map command.

Draws Sebastian's ASCII Map of Valenholm with the legend, and marks the
player's current position with a bright yellow @.
"""

from evennia import Command

from commands.preferences import color_enabled

from world.illium import load_data


def _room_map_pos(room):
    if not room:
        return None, None
    zone = room.attributes.get("map_zone")
    pos = room.attributes.get("map_pos")
    if zone == "illium" and pos:
        return list(pos), room
    return None, room


def _hurt(char):
    hp = getattr(char.db, "hp", None)
    maximum = getattr(char.db, "max_hp", None)
    return bool(hp is not None and maximum and float(hp) < float(maximum) * 0.4)


class CmdMap(Command):
    """
    Show the map of Valenholm.

    Usage:
      map
      map mini

    A bright * marks where you are standing.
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

        from world import minimap
        if island_shops.is_hidden_room(room):
            caller.msg("You see no map of this area.")
            return
        mini = minimap.render(caller, room)
        if (self.args or "").strip().lower() == "mini":
            caller.msg(mini or "You see no map of this area.")
            return

        # Keep each existing map and add the local view beneath it.
        send = caller.msg
        def send_with_mini(text):
            send("%s\n\n%s" % (text, mini) if mini else text)

        local = island_shops.public_map(room)
        if local is not None:
            send_with_mini(local)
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
                send_with_mini(chr(10).join(open_lines))
                return
            lines.extend([""] + open_lines)
        if pos is None:
            send(mini or "You see no map of this area.")
            return
        row, col = int(pos[0]), int(pos[1])
        out = []
        in_legend = False
        for i, line in enumerate(lines):
            # Evennia treats | as markup. Double every pipe in the ASCII art.
            if line.strip() == "Legend":
                in_legend = True
            if in_legend or i == 0:
                out.append(line.replace("|", "||"))
                continue
            colored = color_enabled(caller)
            rendered = []
            last = None
            for j, ch in enumerate(line):
                marker = i == row and j == col
                if marker:
                    ch = "*"
                    color = "|r" if _hurt(caller) else "|W"
                elif ch == "?":
                    color = "|w"
                elif ch.isalnum() or ch in "+":
                    color = "|g"
                else:
                    color = "|w"
                literal = "||" if ch == "|" else ch
                if colored and color != last:
                    rendered.append(color)
                    last = color
                rendered.append(literal)
            out.append("".join(rendered) + ("|n" if colored and last else ""))
        kind = room.attributes.get("illium_kind")
        if room.tags.has("adv_guild_entrance", category="iom_id"):
            note = "You are inside the Adventurers' Guild."
        elif kind == "fountain":
            note = "You are inside the Heart of Valenholm, the fountain of Tidebell Square."
        elif kind == "landmark":
            note = "You are inside %s." % room.key
        out.append("")
        out.append("    %s*|n = You are here" % ("|r" if _hurt(caller) else "|W"))
        try:
            from world import ferry_service

            out.extend(ferry_service.map_lines())
        except Exception:
            pass
        if note:
            # Keep the note inside a phone screen (38 columns).
            import textwrap

            out.extend(textwrap.wrap(note, width=38, initial_indent="    ", subsequent_indent="    "))
        send_with_mini("\n".join(out))
