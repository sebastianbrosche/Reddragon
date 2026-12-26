#!/usr/bin/env python3
"""Islands of Myth telnet crawler for the Adventurer Guild.

Pure Python socket client (Python 3.13 has no telnetlib).
Logs in, walks to the Adventurer Guild, maps only the guild rooms (bounded),
looks at notable items and NPCs, and writes structured JSON.

Usage:
  IOM_PASSWORD=... python3 iom_crawler.py
  python3 iom_crawler.py --password-file /workspace/reddragon/.iom_scout_pw

The password is never written to the JSON or the transcript.
"""
import argparse
import json
import os
import re
import socket
import sys
import time
from datetime import datetime, timezone

HOST = "islandsofmyth.org"
PORT = 3000
CHAR = "rdscout"

IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b.")
PROMPT_RE = re.compile(r"^hp\(\d+/\d+\) sp\(\d+/\d+\) ep\(\d+/\d+\)\s*>\s*$")
TITLE_RE = re.compile(r"^(?P<title>.+?) \[exits: (?P<exits>.*)$")

DIRS = {
    "north": "south", "south": "north", "east": "west", "west": "east",
    "northeast": "southwest", "southwest": "northeast",
    "northwest": "southeast", "southeast": "northwest",
    "up": "down", "down": "up", "in": "out", "out": "in",
}

# Rooms that belong to the Adventurer Guild for this milestone.
GUILD_ROOMS = {
    "Adventurer Guild Entrance",
    "Level Room",
    "Plaque Rooms",
    "Myth Room",
    "Portal Room",
    "Silent room",
    "Newbie Guild Entrance",
}

# Extra look targets per room, beyond objects listed in the room.
EXTRA_LOOKS = {
    "Plaque Rooms": [
        "plaques", "experience plaque", "weekly plaque", "monthly plaque",
        "age plaque", "clan exp plaque", "kills plaque", "explore plaque",
        "deaths plaque",
    ],
    "Level Room": ["achman", "podium", "chair"],
    "Myth Room": [
        "tigran", "cebcurg", "zifnab", "friski", "nyx", "magneto", "khosan",
        "vor", "drabit", "daneel", "ant", "sigwald", "marvin",
    ],
    "Adventurer Guild Entrance": [
        "formula: chest: lesser mana", "formula: feet: lesser dexterity",
    ],
}

ROOM_IDS = {
    "Adventurer Guild Entrance": "adv_guild_entrance",
    "Level Room": "level_room",
    "Plaque Rooms": "plaque_rooms",
    "Myth Room": "myth_room",
    "Portal Room": "portal_room",
    "Silent room": "silent_room",
    "Newbie Guild Entrance": "newbie_guild_entrance",
}


class Mud:
    def __init__(self, host, port, log_path, secrets):
        self.sock = socket.create_connection((host, port), timeout=20)
        self.log = open(log_path, "a", encoding="utf-8")
        self.secrets = [s for s in secrets if s]
        self.pending = b""

    def close(self):
        try:
            self.sock.close()
        finally:
            self.log.close()

    def _strip_telnet(self, data):
        data = self.pending + data
        self.pending = b""
        out = bytearray()
        i = 0
        n = len(data)
        while i < n:
            b = data[i]
            if b != IAC:
                out.append(b)
                i += 1
                continue
            if i + 1 >= n:
                self.pending = data[i:]
                break
            c = data[i + 1]
            if c == IAC:
                out.append(IAC)
                i += 2
                continue
            if c in (DO, DONT, WILL, WONT):
                if i + 2 >= n:
                    self.pending = data[i:]
                    break
                opt = data[i + 2]
                if c == DO:
                    self.sock.sendall(bytes([IAC, WONT, opt]))
                elif c == WILL:
                    self.sock.sendall(bytes([IAC, DONT, opt]))
                i += 3
                continue
            if c == SB:
                j = data.find(bytes([IAC, SE]), i + 2)
                if j < 0:
                    self.pending = data[i:]
                    break
                i = j + 2
                continue
            i += 2
        return bytes(out)

    def read_until_prompt(self, quiet=1.2, maxt=25):
        buf = b""
        start = time.time()
        last = time.time()
        self.sock.settimeout(0.25)
        while time.time() - start < maxt:
            try:
                d = self.sock.recv(8192)
                if not d:
                    break
                buf += self._strip_telnet(d)
                last = time.time()
                text = ANSI_RE.sub("", buf.decode("utf-8", "replace"))
                lines = text.replace("\r", "").split("\n")
                if lines and PROMPT_RE.match(lines[-1].strip() if lines[-1].strip() else (lines[-2].strip() if len(lines) > 1 else "")):
                    # prompt reached
                    if PROMPT_RE.match(lines[-1].strip()) or (lines[-1] == "" and len(lines) > 1 and PROMPT_RE.match(lines[-2].strip())):
                        break
                if "--More--" in text and time.time() - last > 0.4:
                    break
            except socket.timeout:
                if buf and time.time() - last > quiet:
                    break
        text = ANSI_RE.sub("", buf.decode("utf-8", "replace")).replace("\r\n", "\n").replace("\r", "\n")
        for s in self.secrets:
            text = text.replace(s, "[pw]")
        self.log.write(text)
        self.log.flush()
        return text

    def send(self, cmd):
        shown = cmd
        for s in self.secrets:
            shown = shown.replace(s, "[pw]")
        self.log.write("\n>>> " + shown + "\n")
        self.log.flush()
        self.sock.sendall((cmd + "\r\n").encode())
        text = self.read_until_prompt()
        # clear pagers
        hops = 0
        while ("--More--" in text or "Help topic?" in text) and hops < 8:
            self.sock.sendall(b" \r\n")
            text += self.read_until_prompt()
            hops += 1
        return text

    def read_banner(self):
        return self.read_until_prompt(quiet=1.5, maxt=15)


def parse_exits(blob):
    blob = blob.replace("]", " ")
    blob = blob.replace(" and ", ", ")
    parts = [p.strip().lower() for p in blob.split(",")]
    return [p for p in parts if p]


def is_noise(line):
    s = line.strip()
    if not s:
        return False
    if PROMPT_RE.match(s):
        return True
    if s.startswith("[") and "]:" in s[:40]:
        return True
    if s.startswith("Sisong sings"):
        return True
    if s.startswith("Glowing wisps"):
        return True
    if "watches you log on" in s:
        return True
    return False


def parse_room(text):
    lines = [ln.rstrip() for ln in text.split("\n")]
    lines = [ln for ln in lines if not is_noise(ln)]
    # find title line
    idx = None
    for i, ln in enumerate(lines):
        if TITLE_RE.match(ln.strip()):
            idx = i
            break
    if idx is None:
        return None
    title_line = lines[idx].strip()
    m = TITLE_RE.match(title_line)
    title = m.group("title").strip()
    exit_blob = m.group("exits")
    j = idx
    while "]" not in exit_blob and j + 1 < len(lines):
        j += 1
        exit_blob += " " + lines[j].strip()
    exits = parse_exits(exit_blob)
    body = lines[j + 1:]
    # drop trailing prompt leftovers
    while body and (not body[-1].strip() or PROMPT_RE.match(body[-1].strip())):
        body.pop()
    # split description and contents on blank line
    desc_lines = []
    rest = []
    seen_blank = False
    for ln in body:
        if not seen_blank:
            if ln.strip() == "" and desc_lines:
                seen_blank = True
                continue
            if ln.strip() == "":
                continue
            desc_lines.append(ln.strip())
        else:
            if ln.strip():
                rest.append(ln.strip())
    return {
        "title": title,
        "exits_listed": exits,
        "description": " ".join(desc_lines).strip(),
        "contents": rest,
        "raw": "\n".join(body).strip(),
    }


def clean_look(text):
    lines = []
    for ln in text.split("\n"):
        if is_noise(ln):
            continue
        lines.append(ln.rstrip())
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines).strip()


def login(mud, password):
    mud.read_banner()
    mud.send(CHAR)
    resp = mud.send(password)
    if "Wrong password" in resp or "incorrect" in resp.lower():
        raise SystemExit("login failed")
    return mud.send("look")


def current_room(mud):
    return parse_room(mud.send("look"))


def goto_guild(mud):
    room = current_room(mud)
    if room and room["title"] in GUILD_ROOMS:
        return room
    title = room["title"] if room else ""
    # Best-effort route from the known new-player path.
    if title == "Welcome to Islands of Myth!":
        mud.send("north")
        room = current_room(mud)
        title = room["title"]
    if title == "Hall of Races":
        mud.send("touch human")
        room = current_room(mud)
        title = room["title"]
    if title == "At the Gates of Islands of Myth":
        mud.send("read sign")
        mud.send(" ")
        mud.send(" ")
        mud.send("enter portal")
        room = current_room(mud)
        title = room["title"]
    if title == "Entrance to the Newbie Guild":
        mud.send("west")
        mud.send("northwest")
        room = current_room(mud)
    if room and room["title"] not in GUILD_ROOMS:
        # try to walk back toward entrance from adjacent known rooms
        pass
    if not room or room["title"] not in GUILD_ROOMS:
        raise SystemExit("could not reach Adventurer Guild, currently: %s" % (room["title"] if room else "?"))
    # normalize to entrance
    if room["title"] != "Adventurer Guild Entrance":
        # walk listed reverse if we know it; otherwise look around later
        pass
    return room


def slug(title):
    return ROOM_IDS.get(title) or re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


def crawl(mud):
    start = goto_guild(mud)
    # If not at entrance, move toward it using reverse exits when possible.
    if start["title"] != "Adventurer Guild Entrance":
        back = {
            "Level Room": "west",
            "Plaque Rooms": "east",
            "Myth Room": "north",
            "Portal Room": "northeast",
            "Silent room": "southwest",
            "Newbie Guild Entrance": "northwest",
        }.get(start["title"])
        if back:
            mud.send(back)
        start = current_room(mud)
    if not start or start["title"] != "Adventurer Guild Entrance":
        raise SystemExit("not at Adventurer Guild Entrance")

    rooms = {}
    # queue items: (title, path_from_entrance)
    queue = [("Adventurer Guild Entrance", [])]
    seen = set()

    def walk(path):
        for step in path:
            mud.send(step)

    def walk_back(path):
        for step in reversed(path):
            mud.send(DIRS.get(step, step))

    while queue:
        title, path = queue.pop(0)
        if title in seen:
            continue
        seen.add(title)
        walk(path)
        info = current_room(mud)
        if not info or info["title"] != title:
            # movement failed or unexpected
            walk_back(path)
            continue
        looks = {}
        targets = []
        for item in info["contents"]:
            targets.append(item)
        targets.extend(EXTRA_LOOKS.get(title, []))
        # unique preserve order
        uniq = []
        for t in targets:
            if t not in uniq:
                uniq.append(t)
        for t in uniq:
            cmd = "look " + t
            looks[t] = clean_look(mud.send(cmd))
        if title == "Plaque Rooms":
            looks["read plaque"] = clean_look(mud.send("read plaque"))
            looks["look plaque"] = clean_look(mud.send("look plaque"))
            looks["look at plaque"] = clean_look(mud.send("look at plaque"))
        if title == "Level Room":
            looks["look at achman"] = clean_look(mud.send("look at achman"))

        exits = {}
        boundary = {}
        for direction in info["exits_listed"]:
            if direction not in DIRS and direction not in (
                "abjurer", "elemental", "woodsman", "shifter", "martial_artist",
                "lurker", "druid", "acrobat", "weaver", "evoker", "unraveller",
                "psychics", "warrior",
            ):
                boundary[direction] = {"to": None, "note": "nonstandard exit, not followed"}
                continue
            if direction not in DIRS:
                boundary[direction] = {
                    "to": direction,
                    "note": "alpha guild portal, outside Adventurer Guild, not followed",
                }
                continue
            moved = mud.send(direction)
            dest = parse_room(moved) or current_room(mud)
            dest_title = dest["title"] if dest else None
            if dest_title in GUILD_ROOMS:
                exits[direction] = slug(dest_title)
                if dest_title not in seen:
                    queue.append((dest_title, path + [direction]))
                mud.send(DIRS[direction])
            else:
                boundary[direction] = {
                    "to_title": dest_title,
                    "note": "leaves Adventurer Guild, not entered further",
                }
                if dest_title:
                    mud.send(DIRS[direction])
        rooms[slug(title)] = {
            "id": slug(title),
            "title": title,
            "description": info["description"],
            "exits": exits,
            "boundary_exits": boundary,
            "contents": info["contents"],
            "looks": looks,
        }
        walk_back(path)

    return rooms


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--password-file", default="/workspace/reddragon/.iom_scout_pw")
    ap.add_argument("--out", default="/workspace/reddragon/data/adventurer_guild.json")
    ap.add_argument("--log", default="/workspace/reddragon/data/crawl_log.txt")
    args = ap.parse_args()
    password = os.environ.get("IOM_PASSWORD")
    if not password and os.path.exists(args.password_file):
        password = open(args.password_file).read().strip()
    if not password:
        raise SystemExit("missing password")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    mud = Mud(HOST, PORT, args.log, [password])
    try:
        login(mud, password)
        rooms = crawl(mud)
        mud.send("quit")
    finally:
        mud.close()

    data = {
        "source": {"host": HOST, "port": PORT, "character": CHAR, "guest_login": "disabled by Islands of Myth"},
        "crawled_at": datetime.now(timezone.utc).isoformat(),
        "area": "Adventurer Guild",
        "start_room": "adv_guild_entrance",
        "rooms": rooms,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("rooms", len(rooms))
    for rid, r in rooms.items():
        print(rid, "|", r["title"], "| exits", r["exits"], "| boundary", list(r["boundary_exits"]))


if __name__ == "__main__":
    main()
