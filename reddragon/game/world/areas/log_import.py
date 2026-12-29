"""
Import manual MUD room walk logs and map them onto area pack log_slot entries.

Sebastian can paste a real walk log later. The parser is deliberately loose:
it recognises room titles, descriptions, exit lines and movement commands in
plain telnet logs, and ignores chat, combat and prompt noise.

    from world.areas.log_import import import_walk_log
    result = import_walk_log(log_text, area_key="emerald/newbie_forest")
    result["matched"]    list of {title, log_slot, room_key, area_key, exits, desc}
    result["unmatched"]  rooms seen in the log that no pack room title matched
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from world.areas import subareas_registry as reg

DIRECTIONS = {
    "n": "north", "s": "south", "e": "east", "w": "west",
    "ne": "northeast", "nw": "northwest", "se": "southeast", "sw": "southwest",
    "u": "up", "d": "down", "north": "north", "south": "south", "east": "east",
    "west": "west", "northeast": "northeast", "northwest": "northwest",
    "southeast": "southeast", "southwest": "southwest", "up": "up", "down": "down",
    "in": "in", "out": "out",
}

_EXIT_RE = re.compile(r"^\s*(?:\[\s*)?(?:obvious\s+)?exits?\s*:\s*(.*?)(?:\s*\])?\s*$", re.I)
_PROMPT_CMD_RE = re.compile(r"^\s*(?:>|\])\s*([a-z]+)\s*$", re.I)
_BARE_CMD_RE = re.compile(r"^\s*([a-z]+)\s*$", re.I)
_NOISE_RE = re.compile(
    r"(tells you|\bsays\b|shouts|whispers|you say|you tell|is dead!|hits you|you hit|"
    r"^\[login\]|new round \|)",
    re.I,
)
_ANSI_RE = re.compile("\x1b\\[[0-9;]*[A-Za-z]")


def _clean(line: str) -> str:
    return _ANSI_RE.sub("", line).replace("\r", "").rstrip()


def _norm_title(title: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", str(title).lower()).split())


def _split_exits(text: str) -> List[str]:
    text = re.sub(r"\band\b", ",", text, flags=re.I)
    out = []
    for part in re.split(r"[,;]", text):
        p = part.strip().strip(".").lower()
        if not p or p == "none":
            continue
        out.append(DIRECTIONS.get(p, p))
    return out


def _command_of(line: str) -> Optional[str]:
    m = _PROMPT_CMD_RE.match(line)
    if m:
        return m.group(1).lower()
    m = _BARE_CMD_RE.match(line)
    if m and m.group(1).lower() in set(DIRECTIONS) | {"look", "l"}:
        return m.group(1).lower()
    return None


def parse_walk_log(log_text: str) -> List[Dict[str, Any]]:
    """Split a walk log into room visits: title, desc, exits, moved_by."""
    lines = [_clean(ln) for ln in str(log_text or "").splitlines()]
    rooms: List[Dict[str, Any]] = []
    pending_move: Optional[str] = None
    expect_room = False
    current: Optional[Dict[str, Any]] = None
    saw_command = any(_command_of(ln.strip()) for ln in lines)
    prev_blank = True
    for raw in lines:
        line = raw.strip()
        if not line:
            prev_blank = True
            continue
        cmd = _command_of(line)
        if cmd is not None:
            if cmd in DIRECTIONS:
                pending_move = DIRECTIONS[cmd]
                expect_room = True
                current = None
            elif cmd in ("look", "l"):
                expect_room = True
                current = None
            else:
                current = None
            prev_blank = False
            continue
        em = _EXIT_RE.match(line)
        if em:
            if current is not None:
                current["exits"] = _split_exits(em.group(1))
                current = None
            expect_room = False
            prev_blank = False
            continue
        if _NOISE_RE.search(line):
            prev_blank = False
            continue
        if not expect_room and not saw_command and prev_blank and current is None:
            # Logs without typed commands: a title starts after a blank line.
            expect_room = True
        if expect_room:
            current = {"title": line, "desc": "", "exits": [], "moved_by": pending_move}
            rooms.append(current)
            pending_move = None
            expect_room = False
            prev_blank = False
            continue
        if current is not None:
            current["desc"] = (current["desc"] + " " + line).strip()
        prev_blank = False
    return rooms


def _title_index(area_keys: List[str]) -> Dict[str, List[Dict[str, Any]]]:
    idx: Dict[str, List[Dict[str, Any]]] = {}
    for ak in area_keys:
        pack = reg.load_pack(ak)
        if not pack:
            continue
        for room in list(pack.get("rooms") or []):
            title = room.get("name") or room.get("title")
            if not title:
                continue
            idx.setdefault(_norm_title(title), []).append({
                "area_key": ak,
                "room_key": room.get("key") or room.get("id"),
                "log_slot": reg.room_log_slot(ak, room),
                "title": title,
            })
    return idx


def import_walk_log(log_text: str, area_key: Optional[str] = None) -> Dict[str, Any]:
    """Parse a walk log and map each room to a matching log_slot.

    area_key limits the search to one pack (for example "emerald/newbie_forest"
    or "hell"). Without it, every registered pack is searched and the area that
    matches the most rooms is reported as area_key.
    """
    visits = parse_walk_log(log_text)
    resolved = reg.find_key(area_key) if area_key else None
    keys = [resolved] if resolved else reg.list_keys()
    titles = _title_index(keys)
    matched: List[Dict[str, Any]] = []
    unmatched: List[Dict[str, Any]] = []
    area_hits: Dict[str, int] = {}
    for visit in visits:
        hits = titles.get(_norm_title(visit["title"]), [])
        if not hits:
            unmatched.append(dict(visit))
            continue
        # Prefer a hit in the area already matched most often (repeated titles).
        hit = sorted(hits, key=lambda h: -area_hits.get(h["area_key"], 0))[0]
        area_hits[hit["area_key"]] = area_hits.get(hit["area_key"], 0) + 1
        matched.append({
            "title": visit["title"],
            "desc": visit["desc"],
            "exits": visit["exits"],
            "moved_by": visit["moved_by"],
            "area_key": hit["area_key"],
            "room_key": hit["room_key"],
            "log_slot": hit["log_slot"],
            "ambiguous": len(hits) > 1,
        })
    best = resolved
    if best is None and area_hits:
        best = max(sorted(area_hits), key=lambda k: area_hits[k])
    return {
        "area_key": best,
        "rooms_seen": len(visits),
        "matched": matched,
        "unmatched": unmatched,
    }
