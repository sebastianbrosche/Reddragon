"""
Standalone validation for game/world/content_packs/races_enriched.py.

Run:
    /workspace/reddragon/venv/bin/python /workspace/reddragon/tests/test_races_enriched.py

Checks:
1. The pack has exactly the same 30 race keys as world.races.RACES (27 starter + 3 quest-locked).
2. Display names and quest_only flags match races.py.
3. Every entry has a populated description (2 to 4 sentences, with cm and kg),
   perk (name, summary, tags, strengths, weaknesses), homeland and reincarnation line.
4. Heights and weights are positive whole numbers in cm and kg, and the description states them.
5. Em dash and en dash count is zero across the whole pack file.
6. No clunky measurement titles such as "25 m" style quirks in names.
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
PACK_PATH = os.path.join(GAME, "world", "content_packs", "races_enriched.py")
sys.path.insert(0, GAME)

from world import races  # noqa: E402
from world.content_packs import races_enriched  # noqa: E402

EM_DASH = "\u2014"
EN_DASH = "\u2013"
OTHER_DASHES = {"\u2012": "figure dash", "\u2015": "horizontal bar", "\u2212": "minus sign"}

errors = []


def fail(msg):
    errors.append(msg)


def sentences(text):
    parts = [p for p in re.split(r"(?<=[.!?])\s+", text.strip()) if p]
    return len(parts)


def main():
    pack = races_enriched.RACES_ENRICHED
    source_keys = set(races.RACES)
    pack_keys = set(pack)

    if len(source_keys) != 30:
        fail("races.py has %d races, expected 30" % len(source_keys))
    missing = sorted(source_keys - pack_keys)
    extra = sorted(pack_keys - source_keys)
    if missing:
        fail("missing race keys: %s" % ", ".join(missing))
    if extra:
        fail("unknown race keys: %s" % ", ".join(extra))

    starters = [k for k, r in races.RACES.items() if not r["quest_only"]]
    locked = [k for k, r in races.RACES.items() if r["quest_only"]]
    if len(starters) != 27 or len(locked) != 3:
        fail("races.py split is %d starter / %d quest-locked, expected 27 / 3" % (len(starters), len(locked)))

    for key in sorted(source_keys & pack_keys):
        src = races.RACES[key]
        e = pack[key]
        if not isinstance(e, dict):
            fail("%s: entry is not a dict" % key)
            continue
        if e.get("name") != src["name"]:
            fail("%s: name %r != races.py %r" % (key, e.get("name"), src["name"]))
        if bool(e.get("quest_only")) != bool(src["quest_only"]):
            fail("%s: quest_only mismatch" % key)

        for field in ("description", "homeland", "reincarnation"):
            val = e.get(field)
            if not isinstance(val, str) or not val.strip():
                fail("%s: %s is empty" % (key, field))

        desc = e.get("description") or ""
        n = sentences(desc)
        if not 2 <= n <= 4:
            fail("%s: description has %d sentences, expected 2 to 4" % (key, n))
        if " cm" not in desc or " kg" not in desc:
            fail("%s: description lacks cm or kg measurement" % key)

        for field in ("height_cm", "weight_kg"):
            val = e.get(field)
            if not isinstance(val, int) or val <= 0:
                fail("%s: %s must be a positive whole number" % (key, field))
        if isinstance(e.get("height_cm"), int) and ("%d cm" % e["height_cm"]) not in desc:
            fail("%s: description does not state height %d cm" % (key, e["height_cm"]))
        if isinstance(e.get("weight_kg"), int) and ("%d kg" % e["weight_kg"]) not in desc:
            fail("%s: description does not state weight %d kg" % (key, e["weight_kg"]))

        perk = e.get("perk")
        if not isinstance(perk, dict):
            fail("%s: perk missing or not a dict" % key)
        else:
            for field in ("name", "summary"):
                if not isinstance(perk.get(field), str) or not perk[field].strip():
                    fail("%s: perk.%s is empty" % (key, field))
            for field in ("tags", "strengths", "weaknesses"):
                val = perk.get(field)
                if not isinstance(val, list) or not val or not all(isinstance(x, str) and x.strip() for x in val):
                    fail("%s: perk.%s is empty or invalid" % (key, field))

        home = e.get("homeland") or ""
        if len(home) < 40:
            fail("%s: homeland is too short" % key)
        reinc = e.get("reincarnation") or ""
        if len(reinc) < 20:
            fail("%s: reincarnation line is too short" % key)

    # Distinct perks: no two races share a perk name.
    names = [e.get("perk", {}).get("name") for e in pack.values() if isinstance(e, dict)]
    dupes = sorted({x for x in names if names.count(x) > 1})
    if dupes:
        fail("duplicate perk names: %s" % ", ".join(dupes))

    with open(PACK_PATH, encoding="utf-8") as fh:
        raw = fh.read()
    em = raw.count(EM_DASH)
    en = raw.count(EN_DASH)
    if em or en:
        fail("dash check failed: %d em dashes, %d en dashes" % (em, en))
    for ch, label in OTHER_DASHES.items():
        if ch in raw:
            fail("found %d %s characters" % (raw.count(ch), label))
    # Room geometry uses the design's 0.9 m tunnel width; any other bare meter figure is flagged.
    bare = [m for m in re.findall(r"\b\d+(?:\.\d+)?\s*m\b", raw) if m.replace(" ", "") != "0.9m"]
    if bare:
        fail("found bare meter measurements (use cm): %s" % ", ".join(bare))

    print("Race keys in races.py: %d (%d starter, %d quest-locked)" % (len(source_keys), len(starters), len(locked)))
    print("Race keys in pack:     %d" % len(pack_keys))
    print("Em dashes: %d   En dashes: %d" % (em, en))
    if errors:
        print("FAILED (%d problems):" % len(errors))
        for err in errors:
            print("  - " + err)
        return 1
    print("OK: all 30 races enriched, every field populated, zero em/en dashes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
