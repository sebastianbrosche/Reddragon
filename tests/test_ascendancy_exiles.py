"""Standalone tests for the HOLM Exiled Monarchs and Dynasties content pack."""

import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PACK = os.path.join(ROOT, "game", "world", "content_packs", "ascendancy_exiles.py")

spec = importlib.util.spec_from_file_location("ascendancy_exiles", PACK)
ax = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ax)

PASSED = []
FAILED = []


def check(name, cond, detail=""):
    if cond:
        PASSED.append(name)
    else:
        FAILED.append("%s %s" % (name, detail))


def raises(fn, *a, **kw):
    try:
        fn(*a, **kw)
    except ax.AscendancyError:
        return True
    return False


def persona_keys():
    path = os.path.join(ROOT, "game", "world", "dm_persona.py")
    ns = {}
    with open(path, "r", encoding="utf-8") as fh:
        src = fh.read()
    # dm_persona imports only stdlib, so it can be executed directly.
    exec(compile(src, path, "exec"), ns)
    return ns


def test_keys_match_personas():
    ns = persona_keys()
    check("keys match dm_persona PERSONA_ORDER", tuple(ns["PERSONA_ORDER"]) == ax.MONARCH_KEYS)
    check("keys match dm_persona PERSONAS", set(ns["PERSONAS"]) == set(ax.MONARCH_KEYS))
    for k in ax.MONARCH_KEYS:
        check("name matches %s" % k, ns["PERSONAS"][k]["name"] == ax.MONARCH_NAMES[k])
        check("title matches %s" % k, ns["PERSONAS"][k]["monarch_title"] == ax.MONARCH_TITLES[k])


def test_islands():
    check("seven islands", set(ax.EXILE_ISLANDS) == set(ax.MONARCH_KEYS))
    strongholds = set()
    quest_ids = set()
    room_ids = set()
    for k in ax.MONARCH_KEYS:
        isl = ax.EXILE_ISLANDS[k]
        strongholds.add(isl["stronghold_name"])
        rooms = isl["rooms"]
        check("%s has 3 to 4 rooms" % k, 3 <= len(rooms) <= 4, str(len(rooms)))
        for r in rooms:
            room_ids.add(r["id"])
            check("%s width_m metric" % r["id"], isinstance(r["width_m"], float) and r["width_m"] > 0)
            check("%s ceiling_m" % r["id"], r["ceiling_m"] is None or r["ceiling_m"] > 0)
            check("%s enclosure" % r["id"], r["enclosure"] in ax.ENCLOSURES)
            check("%s noise" % r["id"], r["noise"] in ax.NOISE_LEVELS)
            check("%s visibility" % r["id"], r["visibility"] in ax.VISIBILITY_LEVELS)
            check("%s literary desc" % r["id"], len(r["desc"]) >= 200)
        env = isl["envoy"]
        check("%s envoy in a room" % k, env["room_id"] in [r["id"] for r in rooms])
        qs = isl["quests"]
        check("%s has 2 quests" % k, len(qs) == 2)
        for q in qs:
            quest_ids.add(q["id"])
            check("%s quest giver is envoy" % q["id"], q["giver"] == env["id"])
            check("%s quest odds positive" % q["id"], q["odds_delta"] > 0)
            check("%s quest brand" % q["id"], q["brand_offered"] == k)
            check("%s crisp title" % q["id"], len(q["title"]) <= 40 and "metre" not in q["title"])
    check("distinct strongholds", len(strongholds) == 7)
    check("unique quest ids", len(quest_ids) == 14)
    all_rooms = sum(len(ax.EXILE_ISLANDS[k]["rooms"]) for k in ax.MONARCH_KEYS)
    check("unique room ids", len(room_ids) == all_rooms)
    for sitting in ax.MONARCH_KEYS:
        ex = ax.exiled_monarchs(sitting)
        check("six exiles when %s rules" % sitting, len(ex) == 6 and sitting not in ex)


def test_odds():
    odds = ax.new_odds("warlord")
    check("odds sum 100", abs(sum(odds.values()) - 100.0) < 0.01)
    check("incumbent ahead", odds["warlord"] > odds["gossip"])
    res = ax.complete_kingmaker_quest(odds, "gossip_scandal_broadsheets", "warlord")
    check("kingmaker raises exile odds", res["odds"]["gossip"] > odds["gossip"])
    check("kingmaker keeps sum", abs(sum(res["odds"].values()) - 100.0) < 0.01)
    check("kingmaker offers brand", res["brand_offered"] == "gossip")
    loy = ax.complete_kingmaker_quest(odds, "gossip_scandal_broadsheets", "warlord", loyalist=True)
    check("loyalist raises sitting odds", loy["odds"]["warlord"] > odds["warlord"])
    check("sitting monarch quest rejected", raises(ax.complete_kingmaker_quest, odds, "warlord_iron_company", "warlord"))
    check("original odds untouched", odds == ax.new_odds("warlord"))


def test_brands():
    ps = ax.new_player_state("Tester")
    r = ax.swear_brand(ps, "starseed")
    check("first brand", ps["brand"] == "starseed" and r["scarred"] is None)
    r = ax.swear_brand(ps, "starseed")
    check("same brand no change", r["changed"] is False and ps["brand_scars"] == [])
    r = ax.swear_brand(ps, "warlord")
    check("one brand at a time", ps["brand"] == "warlord")
    check("old brand scarred", ps["brand_scars"] == ["starseed"] and r["scarred"] == "starseed")
    check("jilted resentment", ps["resentment"].get("starseed") == 1)
    ax.swear_brand(ps, "starseed")
    check("rebrand scars warlord", ps["brand"] == "starseed" and ps["brand_scars"] == ["starseed", "warlord"])
    check("warlord resentment", ps["resentment"].get("warlord") == 1)
    check("unknown monarch rejected", raises(ax.swear_brand, ps, "dragon"))

    win = ax.evaluate_reboot_transition(ps, "starseed")
    check("royal favor", win["outcome"] == "royal_favor")
    perks = " ".join(win["perks"]).lower()
    check("favor has tax immunity", "tax immunity" in perks)
    check("favor has vault", "vault" in perks)
    check("favor has patron quests", "patron quests" in perks)
    check("favor no damage inflation", "damage" not in perks and "pvp" not in perks)
    check("favor tax free", win["tax_multiplier"] == 0.0)

    lose = ax.evaluate_reboot_transition(ps, "butcher")
    check("traitor mark", lose["outcome"] == "traitors_mark")
    check("traitor consequences", any("Traitor" in c for c in lose["consequences"]))
    check("traitor higher taxes", lose["tax_multiplier"] > 1.0)

    neutral = ax.evaluate_reboot_transition(ax.new_player_state(), "butcher")
    check("no brand neutral", neutral["outcome"] == "neutral")

    g = ax.new_player_state()
    ax.swear_brand(g, "gossip")
    caught = ax.inspect_brand(g, "bureaucrat")
    check("guard inspection catches rebel brand", caught["caught"] is True and "traitors_mark" in g["marks"])
    check("inspection safe for loyal brand", ax.inspect_brand(g, "gossip")["caught"] is False)


def test_double_agent():
    ps = ax.new_player_state("Spy")
    ax.swear_brand(ps, "jester")
    check("betray without manifest rejected", raises(ax.betray_exile, ps, "jester", "bureaucrat"))
    ax.receive_manifest(ps, "jester", "bureaucrat")
    odds = ax.new_odds("bureaucrat")
    r = ax.betray_exile(ps, "jester", "bureaucrat", odds)
    check("betrayal gold", ps["gold"] == ax.BETRAYAL_GOLD)
    check("betrayal favor", ps["crown_favor"].get("bureaucrat") == ax.BETRAYAL_FAVOR)
    check("betrayal crashes exile odds", r["odds"]["jester"] < odds["jester"])
    check("betrayal odds sum", abs(sum(r["odds"].values()) - 100.0) < 0.01)
    check("blood feud recorded", "jester" in ps["blood_feuds"])
    check("betrayed brand lost", ps["brand"] is None and r["lost_brand"] == "jester")
    check("manifest consumed", ps["manifest"] is None)
    feud = ax.evaluate_reboot_transition(ps, "jester")
    check("feud triggers when exile wins later", feud["outcome"] == "blood_feud")
    check("cannot betray sitting monarch", raises(ax.receive_manifest, ps, "bureaucrat", "bureaucrat"))


def test_dynasties():
    for k in ax.MONARCH_KEYS:
        ag = ax.RULING_AGENDAS[k]
        check("%s agenda" % k, bool(ag["agenda"]) and bool(ag["summary"]))
        check("%s extinction" % k, bool(ag["mass_extinction"]["name"]))
    check("bureaucrat tax agenda", ax.RULING_AGENDAS["bureaucrat"]["stash_raids"] is True)
    check("street dog cull exists", any("street dogs" in ax.RULING_AGENDAS[k]["mass_extinction"]["targets"] for k in ax.MONARCH_KEYS))
    check("demon release exists", any(ax.RULING_AGENDAS[k]["mass_extinction"].get("unleashes_demons") for k in ax.MONARCH_KEYS))

    r1 = ax.evaluate_dynasty_stage("warlord", 1)
    check("reign 1 fresh crown", r1["stage_name"] == "Fresh Crown")
    check("reign 1 no relocation", r1["relocated_merchants"] == [])
    r2 = ax.evaluate_dynasty_stage("warlord", 2)
    check("reign 2 entrenched", r2["stage_name"] == "Entrenched")
    check("reign 2 stronger boss", r2["throne_boss_hp_multiplier"] > 1.0)
    check("reign 2 deeper vault", r2["loyalist_vault_depth"] > r1["loyalist_vault_depth"])
    check("reign 2 protests", r2["merchant_status"]["venue_orla"] == "protest")
    check("reign 2 loyal merchant happy", r2["merchant_status"]["sys_blacksmith"] == "delighted")
    r3 = ax.evaluate_dynasty_stage("warlord", 3)
    check("reign 3 terror", r3["stage_name"] == "Reign of Terror")
    relocated = {m["merchant_id"]: m for m in r3["relocated_merchants"]}
    check("reign 3 relocates opposing merchants", "venue_orla" in relocated and "sys_blacksmith" not in relocated)
    check("orla goes to bureaucrat island", relocated["venue_orla"]["host_island"] == ax.EXILE_ISLANDS["bureaucrat"]["island_name"])
    check("illium shop boarded", relocated["venue_orla"]["illium_shop_state"] == "boarded up")
    check("smuggled gear", relocated["venue_orla"]["smuggled_gear"] is True)
    check("regicide bounty", r3["regicide_bounty"] > 0)
    r5 = ax.evaluate_dynasty_stage("warlord", 5)
    check("reign 5 still terror", r5["stage_name"] == "Reign of Terror")
    check("bounty escalates", r5["regicide_bounty"] > r3["regicide_bounty"])
    check("boss grows", r5["throne_boss_hp_multiplier"] > r3["throne_boss_hp_multiplier"])
    check("bad reign count rejected", raises(ax.evaluate_dynasty_stage, "warlord", 0))
    check("dynasty continues", ax.dynasty_after_transition("warlord", 2, "warlord") == 3)
    check("dynasty resets", ax.dynasty_after_transition("warlord", 2, "gossip") == 1)


def test_no_dashes_and_isolation():
    with open(PACK, "r", encoding="utf-8") as fh:
        src = fh.read()
    with open(os.path.abspath(__file__), "r", encoding="utf-8") as fh:
        tsrc = fh.read()
    em = src.count("\u2014") + tsrc.count("\u2014")
    en = src.count("\u2013") + tsrc.count("\u2013")
    check("em dash count 0", em == 0, str(em))
    check("en dash count 0", en == 0, str(en))
    check("no feet or miles", " feet" not in src and " miles" not in src)
    check("pack does not import evennia", "import evennia" not in src and "from evennia" not in src)
    print("em dash count: %d" % em)
    print("en dash count: %d" % en)


def main():
    for fn in (
        test_keys_match_personas,
        test_islands,
        test_odds,
        test_brands,
        test_double_agent,
        test_dynasties,
        test_no_dashes_and_isolation,
    ):
        fn()
    print("passed: %d" % len(PASSED))
    print("failed: %d" % len(FAILED))
    for f in FAILED:
        print("FAIL " + f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
