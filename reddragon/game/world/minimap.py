"""Compact local map in the Islands of Myth colours."""

from collections import deque

DIRECTIONS = {
    "north": (0, -1), "n": (0, -1),
    "south": (0, 1), "s": (0, 1),
    "east": (1, 0), "e": (1, 0),
    "west": (-1, 0), "w": (-1, 0),
    "northeast": (1, -1), "ne": (1, -1),
    "northwest": (-1, -1), "nw": (-1, -1),
    "southeast": (1, 1), "se": (1, 1),
    "southwest": (-1, 1), "sw": (-1, 1),
}

TERRAIN = (
    (("forest", "wood", "grove", "tree"), "T"),
    (("river", "lake", "sea", "harbour", "harbor", "dock", "shore", "beach"), "W"),
    (("swamp", "marsh", "bog", "mire"), "M"),
    (("cave", "cavern", "tunnel", "mine", "undercroft", "crypt"), "C"),
    (("field", "meadow", "plains", "farm", "hill"), "F"),
    (("street", "road", "lane", "square", "plaza", "market", "alley"), "S"),
    (("path", "trail"), "P"),
)


def terrain(room):
    text = str(getattr(room, "key", "") or "").lower()
    for words, letter in TERRAIN:
        if any(word in text for word in words):
            return letter
    return "R"


def render(char, room=None):
    room = room or getattr(char, "location", None)
    if room is None:
        return ""
    from commands.preferences import color_enabled
    from typeclasses import rooms as room_types
    from world.score_sheet import _explored_ids

    seen = _explored_ids(char)
    seen.add(room.id)
    cells = {(0, 0): "*"}
    placed = {room.id}
    queue = deque([(room, 0, 0)])
    while queue:
        current, x, y = queue.popleft()
        for ex in current.exits:
            dest = ex.destination
            direction = DIRECTIONS.get(str(ex.key or "").lower())
            if dest is None or direction is None:
                continue
            if (getattr(dest.db, "hidden_shop", None) or getattr(ex.db, "hidden_shop", None)
                    or not ex.access(char, "view") or not dest.access(char, "view")
                    or not room_types._guild_door_visible(ex, char)
                    or room_types._rotation_closed(ex)):
                continue
            nx, ny = x + direction[0], y + direction[1]
            if abs(nx) > 3 or abs(ny) > 2 or (nx, ny) in cells or dest.id in placed:
                continue
            placed.add(dest.id)
            if dest.id in seen:
                cells[(nx, ny)] = terrain(dest)
                queue.append((dest, nx, ny))
            else:
                cells[(nx, ny)] = "?"

    colored = color_enabled(char)
    hp = getattr(char.db, "hp", None)
    maximum = getattr(char.db, "max_hp", None)
    hurt = hp is not None and maximum and float(hp) < float(maximum) * 0.4
    lines = []
    for y in range(-2, 3):
        row = []
        for x in range(-3, 4):
            value = cells.get((x, y), " ")
            if value == " ":
                row.append(value)
            elif colored:
                color = ("|r" if hurt else "|W") if value == "*" else ("|w" if value == "?" else "|g")
                row.append(color + value + "|n")
            else:
                row.append(value)
        lines.append(" ".join(row).rstrip())
    star = ("|r*|n" if hurt else "|W*|n") if colored else "*"
    unknown = "|w?|n" if colored else "?"
    lines.append("%s = you   %s = unknown" % (star, unknown))
    return "\n".join(lines)
