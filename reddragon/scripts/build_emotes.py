"""Build data/emotes.json from the already-captured local Islands of Myth emote lists.

Offline only. Reads files under /workspace/reddragon/data and the saved
mud/iom_chunk14_ferry_admin_emotes.md table. Never connects anywhere.
"""
import collections
import json
import os
import re

DATA = "/workspace/reddragon/data"
CHUNK = "/workspace/reddragon-repo/mud/iom_chunk14_ferry_admin_emotes.md"
TYPES = {"LIV", "STR", "OBJ", "WRD"}
PREPS = {"at", "to", "with"}


def clean(line):
    s = line.rstrip("\r\n")
    s = re.sub(r"^---- \([^)]*\)\[h\]: ?", "", s)
    return s.strip()


def parse_lines(lines, rules):
    for line in lines:
        s = clean(line)
        if not s or s.startswith(("hp(", ">>>", "Souls that", "[", "You ")):
            continue
        parts = s.split()
        name = parts[0].lower()
        rest = parts[1:]
        if not re.fullmatch(r"[a-z0-9'_]+", name):
            continue
        if any(p not in TYPES and p not in PREPS for p in rest):
            continue
        if not any(p in TYPES for p in rest) and rest:
            continue
        rules[name].add(" ".join(rest))


def main():
    rules = collections.defaultdict(set)
    log = open(os.path.join(DATA, "iom_emote_session.log"), encoding="utf-8", errors="replace").read().split("\n")
    parse_lines(log, rules)
    for fn in sorted(os.listdir(DATA)):
        if fn.startswith("iom_emoteapropos_") and fn.endswith(".txt"):
            parse_lines(open(os.path.join(DATA, fn), encoding="utf-8", errors="replace").read().split("\n"), rules)
    if os.path.exists(CHUNK):
        for line in open(CHUNK, encoding="utf-8"):
            m = re.match(r"^\|\s*([A-Za-z0-9'_]+)\s*\|\s*(.+?)\s*\|\s*$", line.strip())
            if not m or m.group(1).lower() == "emote":
                continue
            name = m.group(1).lower()
            for piece in m.group(2).split(","):
                piece = piece.strip()
                if piece in ("\u2014", "-", ""):
                    piece = ""
                toks = piece.split()
                if any(t not in TYPES and t not in PREPS for t in toks):
                    continue
                rules[name].add(" ".join(toks))
    out = {name: sorted(rules[name]) for name in sorted(rules)}
    path = os.path.join(DATA, "emotes.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print("emotes", len(out), "rules", sum(len(v) for v in out.values()))
    for n in ("smile", "bow", "laugh", "wave", "nod", "grin"):
        print(n, out.get(n))


if __name__ == "__main__":
    main()
