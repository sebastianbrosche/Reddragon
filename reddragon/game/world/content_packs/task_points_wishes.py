"""
HOLM Task Points, Wishes, and Equipment Sacrifice: isolated content pack.

Pure Python data plus pure functions. Imports nothing from Evennia and changes
no live behaviour. It is NOT wired into default_cmdsets.py or equipment.py yet;
wiring is a later, separate integration step.

Sources (offline only, never the live Islands of Myth server):
  reference/daranmadrox/raw/guide/character/wishes.html  (wish catalog and TP costs)
  reference/daranmadrox/parsed/character.json           (same wish page, parsed)
  reference/daranmadrox/parsed/quests.json              (quest TP rewards 1 to 20)
  reference/daranmadrox/parsed/equipment.json           (per item TP sacrifice values 0 to 10)
  reference/silvanthalas/newbie/score.html              (20 TP per 2000 rooms explored)
  reference/silvanthalas/newbie/terms.html              (Sloatinok the Collector takes good eq for TP)

ZERO pay to win: Task Points can never be bought for real money, premium
currency, or any store purchase. They are earned only by quests, exploration,
hidden rooms, and permanently sacrificing equipment.

No em dashes or en dashes anywhere. Measurements are metric.
"""

from __future__ import annotations

import copy
import math
from typing import Dict, Iterable, List, Optional, Sequence

# ---------------------------------------------------------------------------
# Policy locks
# ---------------------------------------------------------------------------

PAY_TO_WIN_ALLOWED = False
TASK_POINTS_PURCHASABLE = False

TP_SOURCES = ("quest", "exploration_milestone", "hidden_room", "equipment_sacrifice")

SACRIFICE_ALTAR = "The Collector's Altar (HOLM homage to Sloatinok the Collector)"
WISH_GRANTER = "The Wishing Pool of Valenholm"


class TaskPointPurchaseForbidden(Exception):
    """Raised whenever anything tries to buy Task Points."""


def purchase_task_points(*args, **kwargs):
    """HOLM never sells Task Points. Always refuses."""
    raise TaskPointPurchaseForbidden(
        "Task Points cannot be bought. Earn them with quests, exploration, hidden rooms, "
        "or by sacrificing equipment at the altar."
    )


# ---------------------------------------------------------------------------
# Character record helpers (plain dicts, safe to store in a db attribute)
# ---------------------------------------------------------------------------

def new_character_record() -> Dict[str, object]:
    return {
        "tp": 0,
        "tp_earned_total": 0,
        "tp_ledger": [],
        "wishes": {},
        "greater_count": 0,
        "lesser_count": 0,
        "quests_rewarded": [],
        "exploration_milestones": [],
        "hidden_rooms_found": [],
        "sacrificed_items": [],
        "prestige_rank": 0,
    }


def _rec(record: Optional[Dict[str, object]]) -> Dict[str, object]:
    base = new_character_record()
    if record:
        base.update(copy.deepcopy(record))
    return base


def _credit(rec: Dict[str, object], amount: int, source: str, detail: str) -> None:
    rec["tp"] = int(rec["tp"]) + amount
    rec["tp_earned_total"] = int(rec["tp_earned_total"]) + amount
    rec["tp_ledger"].append({"source": source, "amount": amount, "detail": detail})


# ---------------------------------------------------------------------------
# 1a. Quest rewards (tiered, modelled on IoM quest rewards of 1 to 20 TP)
# ---------------------------------------------------------------------------

QUEST_TIER_TP = {
    "trivial": 1,
    "minor": 2,
    "standard": 5,
    "major": 10,
    "epic": 20,
    "legendary": 35,
}

# IoM "recommended worth" labels mapped onto HOLM tiers.
IOM_WORTH_TO_TIER = {
    "newbie": "trivial",
    "lowbie": "minor",
    "midbie": "standard",
    "highbie": "major",
}


def quest_tp_reward(tier: str, party: bool = False) -> int:
    """TP for one quest completion. Party quests pay a small bonus (+25 percent, rounded down)."""
    key = str(tier).strip().lower()
    key = IOM_WORTH_TO_TIER.get(key, key)
    if key not in QUEST_TIER_TP:
        raise ValueError("unknown quest tier %r" % (tier,))
    base = QUEST_TIER_TP[key]
    if party:
        base = base + base // 4
    return base


def award_quest_tp(record: Optional[Dict[str, object]], quest_id: str, tier: str, party: bool = False) -> Dict[str, object]:
    """Award quest TP once per quest id per reboot record. Returns a result dict."""
    rec = _rec(record)
    if quest_id in rec["quests_rewarded"]:
        return {"record": rec, "awarded": 0, "reason": "Quest %s already paid its Task Points." % quest_id}
    amount = quest_tp_reward(tier, party)
    rec["quests_rewarded"].append(quest_id)
    _credit(rec, amount, "quest", quest_id)
    return {"record": rec, "awarded": amount, "reason": "Quest complete: %d Task Points." % amount}


# ---------------------------------------------------------------------------
# 1b. Map exploration milestones and hidden rooms
# ---------------------------------------------------------------------------

# IoM paid 20 TP for every 2000 unique rooms. HOLM pays on percent of the
# archipelago discovered, so the reward scales with world size.
EXPLORATION_MILESTONES = (
    (5, 5),
    (10, 10),
    (25, 20),
    (50, 35),
    (75, 50),
    (90, 70),
    (100, 100),
)

HIDDEN_ROOM_TP = 3
SECRET_ROOM_TP = 5  # deeper secrets: puzzle rooms, sealed vaults


def exploration_percent(discovered_rooms: int, total_rooms: int) -> float:
    if total_rooms <= 0:
        return 0.0
    pct = 100.0 * max(0, int(discovered_rooms)) / int(total_rooms)
    return min(100.0, pct)


def award_exploration_tp(
    record: Optional[Dict[str, object]],
    discovered_rooms: Optional[int] = None,
    total_rooms: Optional[int] = None,
    percent: Optional[float] = None,
    hidden_rooms: Iterable[str] = (),
    secret_rooms: Iterable[str] = (),
) -> Dict[str, object]:
    """Award newly crossed exploration milestones and first time hidden or secret rooms.

    Pass either percent, or discovered_rooms plus total_rooms. Each milestone and
    each hidden room pays once per record.
    """
    rec = _rec(record)
    if percent is None:
        if discovered_rooms is None or total_rooms is None:
            raise ValueError("pass percent, or discovered_rooms and total_rooms")
        percent = exploration_percent(discovered_rooms, total_rooms)
    percent = max(0.0, min(100.0, float(percent)))

    awarded = 0
    notes: List[str] = []
    for threshold, reward in EXPLORATION_MILESTONES:
        if percent + 1e-9 >= threshold and threshold not in rec["exploration_milestones"]:
            rec["exploration_milestones"].append(threshold)
            _credit(rec, reward, "exploration_milestone", "%d%% explored" % threshold)
            awarded += reward
            notes.append("%d%% of the archipelago mapped: %d Task Points." % (threshold, reward))

    for room_id in hidden_rooms:
        if room_id not in rec["hidden_rooms_found"]:
            rec["hidden_rooms_found"].append(room_id)
            reward = hidden_room_tp_for(rec)
            _credit(rec, reward, "hidden_room", str(room_id))
            awarded += reward
            notes.append("Hidden room found: %d Task Points." % reward)
    for room_id in secret_rooms:
        if room_id not in rec["hidden_rooms_found"]:
            rec["hidden_rooms_found"].append(room_id)
            _credit(rec, SECRET_ROOM_TP, "hidden_room", str(room_id))
            awarded += SECRET_ROOM_TP
            notes.append("Secret room uncovered: %d Task Points." % SECRET_ROOM_TP)

    if not notes:
        notes.append("No new exploration rewards.")
    return {"record": rec, "awarded": awarded, "percent": percent, "notes": notes}


# ---------------------------------------------------------------------------
# 1c. Equipment sacrifice (anti power creep item sink)
# ---------------------------------------------------------------------------

RARITY_BASE_TP = {
    "common": 0,
    "uncommon": 1,
    "rare": 3,
    "set": 5,
    "unique": 8,
    "living": 8,
    "relic": 12,
}

ANTIQUE_REBOOTS = 3          # survived 3 or more reboots counts as antique
AGE_BONUS_PER_REBOOT = 0.25  # +25 percent per reboot survived
AGE_BONUS_CAP = 2.0          # at most +200 percent from age
INSCRIPTION_BONUS = 1        # per inscription or famous kill
INSCRIPTION_CAP = 5
LIVING_BOND_BONUS = 2        # a living item that bonded with its owner
SET_COMPLETE_BONUS = 3       # sacrificing a whole set at once


def _norm_rarity(item: Dict[str, object]) -> str:
    rarity = str(item.get("rarity", "common")).strip().lower()
    if item.get("living") and rarity in ("common", "uncommon", "rare"):
        # A living item is never treated as lesser than living tier.
        return "living"
    return rarity


def calculate_sacrifice_tp(item: Dict[str, object], set_complete: bool = False) -> Dict[str, object]:
    """Task Points an item yields when sacrificed. Does not modify the item.

    item keys used: name, rarity, reboots_survived, antique, inscriptions (list),
    famous_kills (int), living, bonded, quest_item, soulbound_unsacrificeable.
    """
    name = str(item.get("name", "item"))
    rarity = _norm_rarity(item)
    if item.get("quest_item"):
        return {"eligible": False, "tp": 0, "name": name, "reason": "%s is a quest item and cannot be sacrificed." % name}
    if rarity not in RARITY_BASE_TP:
        return {"eligible": False, "tp": 0, "name": name, "reason": "Unknown rarity %r." % rarity}
    base = RARITY_BASE_TP[rarity]
    if base <= 0:
        return {"eligible": False, "tp": 0, "name": name,
                "reason": "%s is common gear. The altar wants something rarer." % name}

    reboots = max(0, int(item.get("reboots_survived", 0) or 0))
    if item.get("antique") and reboots < ANTIQUE_REBOOTS:
        reboots = ANTIQUE_REBOOTS
    age_bonus = min(AGE_BONUS_CAP, AGE_BONUS_PER_REBOOT * reboots)

    marks = len(item.get("inscriptions", []) or []) + max(0, int(item.get("famous_kills", 0) or 0))
    history = min(INSCRIPTION_CAP, marks * INSCRIPTION_BONUS)

    living_bonus = LIVING_BOND_BONUS if (item.get("living") and item.get("bonded")) else 0
    set_bonus = SET_COMPLETE_BONUS if (set_complete and rarity == "set") else 0

    tp = int(math.floor(base * (1.0 + age_bonus) + 1e-9)) + history + living_bonus + set_bonus
    return {
        "eligible": True,
        "tp": tp,
        "name": name,
        "rarity": rarity,
        "base": base,
        "reboots_survived": reboots,
        "age_multiplier": round(1.0 + age_bonus, 2),
        "history_bonus": history,
        "living_bonus": living_bonus,
        "set_bonus": set_bonus,
        "reason": "%s yields %d Task Points." % (name, tp),
    }


def sacrifice_equipment(
    record: Optional[Dict[str, object]],
    items: Sequence[Dict[str, object]],
    at_altar: bool = True,
    confirm: bool = False,
) -> Dict[str, object]:
    """Permanently destroy items at the altar for Task Points.

    Requires confirm=True because the item is gone forever. Returns the list of
    destroyed item ids so the integration pass can delete them from the world.
    """
    rec = _rec(record)
    items = list(items)
    if not at_altar:
        return {"record": rec, "awarded": 0, "destroyed": [], "ok": False,
                "reason": "Sacrifices are only accepted at %s." % SACRIFICE_ALTAR}
    if not items:
        return {"record": rec, "awarded": 0, "destroyed": [], "ok": False, "reason": "Nothing offered."}

    set_ids = [str(i.get("set_id")) for i in items if _norm_rarity(i) == "set" and i.get("set_id")]
    complete_sets = set()
    for sid in set(set_ids):
        needed = max(int(i.get("set_size", 0) or 0) for i in items if str(i.get("set_id")) == sid)
        if needed and set_ids.count(sid) >= needed:
            complete_sets.add(sid)

    results = []
    for it in items:
        sid = str(it.get("set_id")) if it.get("set_id") else None
        results.append(calculate_sacrifice_tp(it, set_complete=bool(sid and sid in complete_sets)))

    eligible = [(it, r) for it, r in zip(items, results) if r["eligible"]]
    if not eligible:
        return {"record": rec, "awarded": 0, "destroyed": [], "ok": False,
                "reason": results[0]["reason"], "details": results}

    total = sum(r["tp"] for _, r in eligible)
    if not confirm:
        return {"record": rec, "awarded": 0, "destroyed": [], "ok": False, "preview_tp": total,
                "reason": "The altar will destroy %d item(s) forever for %d Task Points. Confirm to proceed."
                          % (len(eligible), total),
                "details": results}

    destroyed = []
    for it, r in eligible:
        iid = it.get("id", r["name"])
        destroyed.append(iid)
        rec["sacrificed_items"].append({"id": iid, "name": r["name"], "tp": r["tp"]})
        _credit(rec, r["tp"], "equipment_sacrifice", str(r["name"]))
    return {"record": rec, "awarded": total, "destroyed": destroyed, "ok": True,
            "reason": "The altar consumes %d item(s). You receive %d Task Points." % (len(destroyed), total),
            "details": results}


# ---------------------------------------------------------------------------
# 2. Wishes catalog
# ---------------------------------------------------------------------------

# Classic IoM escalating costs by how many wishes of that class you already hold.
GREATER_COSTS = (40, 90, 160, 250, 380, 530, 700, 900)
LESSER_COSTS = (20, 50, 90, 150, 230, 340, 470, 600)
MAX_CLASS_WISHES = 8

STATS = ("str", "dex", "con", "sta", "int", "wis", "cha")


def _w(key, name, tier, desc, effect, source, repeatable=True, max_ranks=None, cost=None,
       requires=(), excludes=(), permanent_cost=False):
    return {
        "key": key, "name": name, "tier": tier, "description": desc, "effect": effect,
        "source": source, "repeatable": repeatable,
        "max_ranks": max_ranks if max_ranks is not None else (MAX_CLASS_WISHES if repeatable else 1),
        "cost": cost, "requires": list(requires), "excludes": list(excludes),
        "permanent_cost": permanent_cost,
    }


IOM = "Islands of Myth (DaranMadrox wishes guide)"
HOLM = "HOLM original"

WISHES: Dict[str, Dict[str, object]] = {}


def _add(w):
    WISHES[w["key"]] = w


# Greater wishes (classic)
_add(_w("greater_exp_rate", "Greater XP Rate", "greater", "9% more experience from every source.",
        {"xp_rate_pct": 9}, IOM))
_add(_w("greater_regeneration", "Greater Regeneration", "greater", "Faster recovery: 40 HP, 40 SP and 40 EP per regen tick.",
        {"hp_regen": 40, "sp_regen": 40, "ep_regen": 40}, IOM))
_add(_w("greater_spell_max", "Greater Spell Max", "greater", "Raises your spell maximum cap by 10% (stacks with Lesser Spell Max for +15%).",
        category="cap_raise", mechanical_effect="all_spell_cap_plus_10", tp_cost=120))
_add(_w("greater_skill_max", "Greater Skill Max", "greater", "Raises your racial skill maximum by 10%.",
        {"skill_max_pct": 10}, IOM))
_add(_w("greater_spell_max", "Greater Spell Max", "greater", "Raises your racial spell maximum by 10%.",
        {"spell_max_pct": 10}, IOM))
_add(_w("greater_stats", "Greater Stats", "greater", "20 points to every stat.",
        {s: 20 for s in STATS}, IOM))
_add(_w("greater_hp", "Greater HP", "greater", "About 18% more hit points, based on base maximum HP.",
        {"hp_pct": 18}, IOM))
_add(_w("greater_sp", "Greater SP", "greater", "About 18% more spell points, based on base maximum SP.",
        {"sp_pct": 18}, IOM))
_add(_w("greater_ep", "Greater EP", "greater", "About 18% more endurance points, based on base maximum EP.",
        {"ep_pct": 18}, IOM))
_add(_w("greater_critical", "Greater Critical", "greater", "Critical melee hits land more often.",
        {"crit_tier": 2}, IOM))
_add(_w("greater_all_skills", "All Skills (Greater)", "greater", "7% to all skills, up to racial maximum.",
        {"all_skills_pct": 7}, IOM))
_add(_w("greater_all_spells", "All Spells (Greater)", "greater", "7% to all spells, up to racial maximum.",
        {"all_spells_pct": 7}, IOM))
for s in STATS:
    _add(_w("greater_stat_" + s, "Greater Stat: %s" % s.upper(), "greater", "40 %s." % s.upper(), {s: 40}, IOM))
_add(_w("giant_size", "Giant Size", "greater",
        "Extra growth: 30 cm more height and 40 kg more carry weight per rank. Giants stoop in low rooms and cannot enter the tightest tunnels.",
        {"height_cm": 30, "carry_kg": 40}, IOM, excludes=("midget_size",)))
_add(_w("midget_size", "Midget Size", "greater",
        "Shrinks you: 15 cm less height and 10 kg less carry weight per rank. Small folk slip through tunnels giants cannot enter.",
        {"height_cm": -15, "carry_kg": -10}, IOM, excludes=("giant_size",)))

# Lesser wishes (classic)
_add(_w("lesser_exp_rate", "Lesser XP Rate", "lesser", "4% more experience from every source.",
        {"xp_rate_pct": 4}, IOM))
_add(_w("lesser_regeneration", "Lesser Regeneration", "lesser", "Faster recovery: 20 HP, 20 SP and 20 EP per regen tick.",
        {"hp_regen": 20, "sp_regen": 20, "ep_regen": 20}, IOM))
_add(_w("lesser_spell_max", "Lesser Spell Max", "lesser", "Raises your spell maximum cap by 5% (stacks with Greater Spell Max for +15%).",
        category="cap_raise", mechanical_effect="all_spell_cap_plus_5", tp_cost=60))
_add(_w("lesser_skill_max", "Lesser Skill Max", "lesser", "Raises your racial skill maximum by 5%.",
        {"skill_max_pct": 5}, IOM))
_add(_w("lesser_spell_max", "Lesser Spell Max", "lesser", "Raises your racial spell maximum by 5%.",
        {"spell_max_pct": 5}, IOM))
_add(_w("lesser_stats", "Lesser Stats", "lesser", "10 points to every stat.",
        {s: 10 for s in STATS}, IOM))
_add(_w("lesser_hp", "Lesser HP", "lesser", "About 9% more hit points, based on base maximum HP.", {"hp_pct": 9}, IOM))
_add(_w("lesser_sp", "Lesser SP", "lesser", "About 9% more spell points, based on base maximum SP.", {"sp_pct": 9}, IOM))
_add(_w("lesser_ep", "Lesser EP", "lesser", "About 9% more endurance points, based on base maximum EP.", {"ep_pct": 9}, IOM))
_add(_w("lesser_critical", "Lesser Critical", "lesser", "Critical melee hits land somewhat more often.",
        {"crit_tier": 1}, IOM))
_add(_w("lesser_all_skills", "All Skills (Lesser)", "lesser", "3% to all skills, up to racial maximum.",
        {"all_skills_pct": 3}, IOM))
_add(_w("lesser_all_spells", "All Spells (Lesser)", "lesser", "3% to all spells, up to racial maximum.",
        {"all_spells_pct": 3}, IOM))
_add(_w("infravision", "Infravision", "lesser", "See warm shapes in darkness (kept as a HOLM night sight boon).",
        {"dark_sight": True}, IOM, repeatable=False))
_add(_w("never_hungry", "Never Hungry", "lesser", "Hunger never decreases naturally.",
        {"hunger_decay": 0}, IOM, repeatable=False))

# Other wishes (classic)
_add(_w("free_reinc", "Free Reincarnation", "other",
        "Reincarnate your current body at 0% tax. The TP cost is permanent and never refunded.",
        {"reinc_tax_pct": 0}, IOM, repeatable=False, cost=25, permanent_cost=True))

# HOLM original wishes
_add(_w("tunnel_slip", "Tunnel-Slip", "lesser",
        "You fold your shoulders and slide through tunnels 0.3 m narrower than normal, and stoop 20 cm lower under low ceilings.",
        {"tunnel_width_relief_m": 0.3, "stoop_relief_cm": 20}, HOLM, repeatable=False))
_add(_w("sea_legs", "Sea-Legs", "lesser",
        "No footing penalty on decks, tidal causeways and storm swells, and 10% faster sailing.",
        {"sea_footing_penalty": 0, "sail_speed_pct": 10}, HOLM, repeatable=False))
_add(_w("antique_preservation", "Antique Preservation", "greater",
        "Your antique gear loses wear 50% slower and keeps one extra level if it ever breaks.",
        {"antique_wear_pct": -50, "break_level_saved": 1}, HOLM, repeatable=False))
_add(_w("prestige_echo", "Prestige Echo", "greater",
        "Your True Prestige legacy skill starts each reboot 10% closer to mastery. Needs Prestige rank 1.",
        {"prestige_legacy_head_start_pct": 10}, HOLM, repeatable=False, requires=("prestige_rank_1",)))
_add(_w("pack_mule", "Pack Mule", "lesser", "Carry 25 kg more.", {"carry_kg": 25}, HOLM, max_ranks=3))
_add(_w("deep_vault", "Deep Vault", "lesser", "5 extra bank and keep storage slots.", {"storage_slots": 5}, HOLM, max_ranks=4))
_add(_w("soft_landing", "Soft Landing", "lesser", "Death costs 20% less experience and gold.",
        {"death_penalty_pct": -20}, HOLM, repeatable=False))
_add(_w("soul_attunement", "Soul Attunement", "other",
        "Shift your Soul alignment one step toward the pole you choose, once per reboot, without the alignment scar.",
        {"soul_shift_steps": 1}, HOLM, repeatable=False, cost=30))
_add(_w("keen_cartographer", "Keen Cartographer", "lesser",
        "Hidden room hints show on your map, and hidden room Task Point rewards rise by 1.",
        {"hidden_room_hints": True, "hidden_room_tp_bonus": 1}, HOLM, repeatable=False))
_add(_w("storm_lungs", "Storm Lungs", "lesser", "Hold your breath 60 seconds longer underwater and in smoke.",
        {"breath_seconds": 60}, HOLM, repeatable=False))


def list_wishes(tier: Optional[str] = None, record: Optional[Dict[str, object]] = None) -> List[Dict[str, object]]:
    """Catalog entries, optionally filtered by tier, with the cost you would pay next."""
    out = []
    for w in WISHES.values():
        if tier and w["tier"] != tier:
            continue
        entry = copy.deepcopy(w)
        try:
            entry["next_cost"] = wish_cost(w["key"], record)
        except ValueError:
            entry["next_cost"] = None
        if record is not None:
            entry["owned_ranks"] = int(_rec(record)["wishes"].get(w["key"], 0))
        out.append(entry)
    return out


def wish_cost(wish_key: str, record: Optional[Dict[str, object]] = None) -> int:
    w = WISHES.get(wish_key)
    if w is None:
        raise ValueError("unknown wish %r" % (wish_key,))
    if w["cost"] is not None:
        return int(w["cost"])
    rec = _rec(record)
    if w["tier"] == "greater":
        n = int(rec["greater_count"])
        table = GREATER_COSTS
    else:
        n = int(rec["lesser_count"])
        table = LESSER_COSTS
    if n >= len(table):
        raise ValueError("no more %s wishes can be granted (limit %d)" % (w["tier"], len(table)))
    return table[n]


def _prereq_met(req: str, rec: Dict[str, object]) -> bool:
    if req == "prestige_rank_1":
        return int(rec.get("prestige_rank", 0) or 0) >= 1
    if req.startswith("wish:"):
        return int(rec["wishes"].get(req[5:], 0)) > 0
    return False


def grant_wish(record: Optional[Dict[str, object]], wish_key: str) -> Dict[str, object]:
    """Spend TP on a wish. Returns {ok, record, cost, reason, wish}."""
    rec = _rec(record)
    w = WISHES.get(wish_key)
    if w is None:
        return {"ok": False, "record": rec, "cost": 0, "reason": "No such wish: %s." % wish_key}
    owned = int(rec["wishes"].get(wish_key, 0))
    if owned >= int(w["max_ranks"]):
        return {"ok": False, "record": rec, "cost": 0,
                "reason": "%s is already at its limit of %d." % (w["name"], w["max_ranks"])}
    for other in w["excludes"]:
        if int(rec["wishes"].get(other, 0)) > 0:
            return {"ok": False, "record": rec, "cost": 0,
                    "reason": "%s cannot be combined with %s." % (w["name"], WISHES[other]["name"])}
    for req in w["requires"]:
        if not _prereq_met(req, rec):
            return {"ok": False, "record": rec, "cost": 0,
                    "reason": "%s requires %s." % (w["name"], req.replace("_", " "))}
    try:
        cost = wish_cost(wish_key, rec)
    except ValueError as exc:
        return {"ok": False, "record": rec, "cost": 0, "reason": str(exc)}
    if int(rec["tp"]) < cost:
        return {"ok": False, "record": rec, "cost": cost,
                "reason": "%s costs %d Task Points, you have %d." % (w["name"], cost, int(rec["tp"]))}
    rec["tp"] = int(rec["tp"]) - cost
    rec["wishes"][wish_key] = owned + 1
    if w["cost"] is None and w["tier"] == "greater":
        rec["greater_count"] = int(rec["greater_count"]) + 1
    elif w["cost"] is None:
        rec["lesser_count"] = int(rec["lesser_count"]) + 1
    rec["tp_ledger"].append({"source": "wish", "amount": -cost, "detail": wish_key})
    return {"ok": True, "record": rec, "cost": cost, "wish": w["name"],
            "reason": "%s grants %s (rank %d) for %d Task Points." % (WISH_GRANTER, w["name"], owned + 1, cost)}


# ---------------------------------------------------------------------------
# Wish effects, including Giant Size vs Room Geometry
# ---------------------------------------------------------------------------

DEFAULT_HEIGHT_CM = 175
DEFAULT_CARRY_KG = 60
HEAD_CLEARANCE_CM = 10
SHOULDER_WIDTH_M = 0.6
GIANT_SHOULDER_PER_RANK_M = 0.1


def body_metrics(record: Optional[Dict[str, object]], base_height_cm: int = DEFAULT_HEIGHT_CM,
                 base_carry_kg: float = DEFAULT_CARRY_KG) -> Dict[str, float]:
    rec = _rec(record)
    wishes = rec["wishes"]
    height = base_height_cm
    carry = float(base_carry_kg)
    for key, w in WISHES.items():
        ranks = int(wishes.get(key, 0))
        if not ranks:
            continue
        height += int(w["effect"].get("height_cm", 0)) * ranks
        carry += float(w["effect"].get("carry_kg", 0)) * ranks
    giant = int(wishes.get("giant_size", 0))
    shoulder = SHOULDER_WIDTH_M + GIANT_SHOULDER_PER_RANK_M * giant
    return {"height_cm": height, "height_m": round(height / 100.0, 2), "carry_kg": max(0.0, carry),
            "shoulder_width_m": round(shoulder, 2), "giant_ranks": giant}


def geometry_fit(record: Optional[Dict[str, object]], room: Dict[str, object],
                 base_height_cm: int = DEFAULT_HEIGHT_CM) -> Dict[str, object]:
    """How a wished body fits a room tagged with width_m, ceiling_m, enclosure.

    Returns can_enter, stance (standing, stooping, crawling), combat_penalty
    (fraction of melee effectiveness lost) and a message.
    """
    rec = _rec(record)
    body = body_metrics(rec, base_height_cm=base_height_cm)
    width = float(room.get("width_m", 10.0))
    ceiling = float(room.get("ceiling_m", 10.0))
    enclosure = str(room.get("enclosure", "open"))
    slip = int(rec["wishes"].get("tunnel_slip", 0)) > 0
    relief_w = 0.3 if slip else 0.0
    relief_h = 20 if slip else 0

    if body["shoulder_width_m"] > width + relief_w:
        return {"can_enter": False, "stance": "blocked", "combat_penalty": 1.0, "body": body,
                "message": "Your shoulders span %.1f m and this passage is only %.1f m wide. You cannot fit."
                           % (body["shoulder_width_m"], width)}

    head_room_cm = ceiling * 100.0 + relief_h
    stance = "standing"
    penalty = 0.0
    msg = "You stand easily here."
    if body["height_cm"] + HEAD_CLEARANCE_CM > head_room_cm:
        if body["height_cm"] * 0.6 + HEAD_CLEARANCE_CM > head_room_cm:
            return {"can_enter": False, "stance": "blocked", "combat_penalty": 1.0, "body": body,
                    "message": "Even on hands and knees you are too tall for a ceiling of %.1f m." % ceiling}
        if enclosure == "tunnel" or body["height_cm"] * 0.8 + HEAD_CLEARANCE_CM > head_room_cm:
            stance, penalty = "crawling", 0.5
            msg = "You crawl under a ceiling of %.1f m. Fighting from your knees halves your blows." % ceiling
        else:
            stance, penalty = "stooping", 0.2
            msg = "You stoop under a ceiling of %.1f m and lose some reach." % ceiling
    return {"can_enter": True, "stance": stance, "combat_penalty": penalty, "body": body, "message": msg}


def hidden_room_tp_for(record: Optional[Dict[str, object]]) -> int:
    rec = _rec(record)
    bonus = 1 if int(rec["wishes"].get("keen_cartographer", 0)) else 0
    return HIDDEN_ROOM_TP + bonus
