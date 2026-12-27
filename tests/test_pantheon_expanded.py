"""
Standalone test for the isolated HOLM pantheon content pack.

Run:
    /workspace/reddragon/venv/bin/python /workspace/reddragon/tests/test_pantheon_expanded.py

Reads deity keys from world/pantheon.py with ast (no Evennia or Django needed)
and checks that the content pack matches them exactly, is complete, and
contains zero em dashes or en dashes.
"""

import ast
import importlib.util
import itertools
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANTHEON = os.path.join(ROOT, "game", "world", "pantheon.py")
PACK = os.path.join(ROOT, "game", "world", "content_packs", "pantheon_expanded.py")

EM_DASH = "\u2014"
EN_DASH = "\u2013"

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


def literal_assignment(path, varname):
    tree = ast.parse(open(path, encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == varname:
                    return ast.literal_eval(node.value)
    raise KeyError("%s not found in %s" % (varname, path))


def walk_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk_strings(k)
            yield from walk_strings(v)
    elif isinstance(obj, (list, tuple, set)):
        for v in obj:
            yield from walk_strings(v)


def load_pack():
    spec = importlib.util.spec_from_file_location("pantheon_expanded", PACK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    deities = literal_assignment(PANTHEON, "DEITIES")
    order = literal_assignment(PANTHEON, "DEITY_ORDER")
    keys = set(deities)
    pack = load_pack()

    check("pack keys equal pantheon DEITIES keys", set(pack.DEITY_KEYS) == keys,
          "%s vs %s" % (sorted(pack.DEITY_KEYS), sorted(keys)))
    check("pack key order equals DEITY_ORDER", list(pack.DEITY_KEYS) == list(order))
    check("profiles cover every deity", set(pack.DEITY_PROFILES) == keys)
    check("descents cover every deity", set(pack.DIVINE_DESCENTS) == keys)
    check("faction reactions cover every deity", set(pack.FACTION_REACTIONS) == keys)
    check("rivals copied correctly",
          all(pack.RIVALS.get(k) == deities[k]["rival"] for k in keys))
    check("major/small tiers match pantheon",
          set(pack.MAJOR_GODS) == {k for k in keys if deities[k]["tier"] == "major"}
          and set(pack.SMALL_GODS) == {k for k in keys if deities[k]["tier"] == "small"})

    for k in sorted(keys):
        p = pack.DEITY_PROFILES.get(k, {})
        check("%s profile slug matches" % k, p.get("slug") == k)
        check("%s profile tier matches" % k, p.get("tier") == deities[k]["tier"])
        for field in ("temperament", "holy_symbol", "sacred_hour", "miracle_save"):
            check("%s profile has %s" % (k, field), isinstance(p.get(field), str) and len(p.get(field, "")) > 20)
        for place in ("cathedral", "shrine"):
            d = p.get(place) or {}
            check("%s %s described" % (k, place), bool(d.get("name")) and len(d.get("desc", "")) > 80)
        check("%s has 3 prayers" % k, len(p.get("prayers") or []) >= 3)
        offs = p.get("offerings") or []
        check("%s has 3 offerings" % k, len(offs) >= 3 and all(o.get("item") and o.get("meaning") for o in offs))
        rit = p.get("altar_ritual") or {}
        check("%s altar ritual has 3+ steps" % k,
              bool(rit.get("name")) and len(rit.get("steps") or []) >= 3 and bool(rit.get("success_line")))
        wr = p.get("apostasy_wrath") or {}
        check("%s apostasy wrath complete" % k, all(wr.get(f) for f in ("brand", "curse", "prose")))
        aq = p.get("atone_quest") or {}
        check("%s atone quest complete" % k,
              bool(aq.get("title")) and bool(aq.get("giver")) and len(aq.get("steps") or []) >= 3
              and bool(aq.get("completion_line")))

        d = pack.DIVINE_DESCENTS.get(k, {})
        check("%s descent slug matches" % k, d.get("slug") == k)
        for field in ("event_title", "manifestation_site", "manifestation"):
            check("%s descent has %s" % (k, field), len(d.get(field, "") or "") > 10)
        check("%s descent has world effects" % k, len(d.get("world_effects") or []) >= 3)
        aura = d.get("invulnerability_aura") or {}
        check("%s invulnerability aura" % k, bool(aura.get("name")) and len(aura.get("desc", "")) > 60)
        gb = d.get("god_bane") or {}
        check("%s god-bane relic and ritual" % k,
              bool(gb.get("relic")) and len(gb.get("relic_desc", "")) > 40
              and len(gb.get("ritual_steps") or []) >= 4 and "45 seconds" in gb.get("strip_line", "").lower())
        fo = d.get("deicide_fallout") or {}
        check("%s deicide fallout" % k, len(fo.get("prose", "")) > 80 and len(fo.get("realm_effects") or []) >= 3)

        fr = pack.FACTION_REACTIONS.get(k, {})
        check("%s faction reactions complete" % k, all(fr.get(f) for f in ("clergy", "faithful", "rival_faction")))

    relics = [pack.DIVINE_DESCENTS[k]["god_bane"]["relic"] for k in keys]
    check("each god has a distinct God-Bane Relic", len(set(relics)) == len(relics))

    pairs = [(a, b) for a in order for b in order if a != b]
    missing = ["%s|%s" % pr for pr in pairs if not pack.JEALOUS_DISCOVERY_SCRIPTS.get("%s|%s" % pr)]
    check("jealous discovery script for every ordered pair (30)", not missing and len(pairs) == 30,
          "missing: %s" % missing)
    extra = [x for x in pack.JEALOUS_DISCOVERY_SCRIPTS if tuple(x.split("|")) not in pairs]
    check("no unknown keys in pair scripts", not extra, str(extra))
    texts = list(pack.JEALOUS_DISCOVERY_SCRIPTS.values())
    check("pair scripts are bespoke (all distinct)", len(set(texts)) == len(texts))

    for a, b in pairs:
        r = pack.jealous_discovery_script(a, [b])
        check("lookup %s|%s works" % (a, b), r and r["script"] and r["rival"] == pack.is_rival_pair(a, b))

    triples = 0
    for a in order:
        for combo in itertools.combinations([x for x in order if x != a], 2):
            r = pack.jealous_discovery_script(a, list(combo))
            triples += 1
            if not (r and r["script"]):
                check("triple %s|%s" % (a, "+".join(combo)), False)
    check("all 60 triple oaths resolve to a script", triples == 60)
    bad_triples = [x for x in pack.TRIPLE_DISCOVERY_SCRIPTS
                   if x.split("|")[0] not in keys
                   or any(s not in keys for s in x.split("|")[1].split("+"))]
    check("bespoke triple scripts use valid keys", not bad_triples, str(bad_triples))

    # Dash check across both files, raw text and parsed strings.
    for path in (PACK, os.path.abspath(__file__)):
        raw = open(path, encoding="utf-8").read()
        n = raw.count(EM_DASH) + raw.count(EN_DASH)
        check("zero em/en dashes in %s" % os.path.basename(path), n == 0, "count=%d" % n)
    parsed = sum(s.count(EM_DASH) + s.count(EN_DASH)
                 for name in dir(pack) if name.isupper()
                 for s in walk_strings(getattr(pack, name)))
    check("zero em/en dashes in parsed content", parsed == 0, "count=%d" % parsed)

    # Isolation: pack must not import Evennia or live game modules.
    tree = ast.parse(open(PACK, encoding="utf-8").read())
    imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
    check("content pack has no imports (fully isolated)", not imports)

    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        if not ok:
            print("FAIL  %s  %s" % (name, detail))
    print("%d/%d checks passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
