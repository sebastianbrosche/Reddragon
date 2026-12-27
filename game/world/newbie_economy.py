"""
Newbie to highbie economy for HOLM, inspired by the Project Entropia idea that
new players gather something veterans need.

Moon Crystals and Moon-Silt:
  Moon Crystals grow in level-capped newbie zones: post-flood tide pools on the
  island shores, and the shallow flats and tide pools of the Exposed Seabed
  Crossing at Abyssal Low Tide. Only characters of level 1 to 15 with Prestige 0
  may enter these zones (can_enter_moon_crystal_zone). Crushing Moon Crystals
  gives Moon-Silt. Brine pearls are a rarer find in the same zones.

  Veterans (level 16+ or Prestige 1+) cannot enter, so they buy or barter
  Moon-Silt and brine pearls from newbies.

Highbie sinks:
  stabilize_living_gear               repair Living and Antique gear safely
  fuel_lunar_ritual                   boost a Cosmologist three-moon ritual
  soften_ferry_penalty                reduce the XP penalty of Hell's South Ferry
  inscribe_sovereign_brand_reagent    brine pearls as the Sovereign Brand catalyst

Market board:
  post_silt_offer, fill_silt_offer, list_silt_market, cancel_silt_offer

Party Balance:
  evaluate_party_balance(party_members) rewards mixed parties that bring at
  least one newbie (Prestige 0, level 20 or lower) along with veterans.
"""

import copy
import itertools

NEWBIE_ZONE_MAX_LEVEL = 15
NEWBIE_ZONE_PRESTIGE = 0

PARTY_NEWBIE_MAX_LEVEL = 20
PARTY_NEWBIE_PRESTIGE = 0

MOON_CRYSTAL = "moon_crystal"
MOON_SILT = "moon_silt"
BRINE_PEARL = "brine_pearl"

ITEM_NAMES = {
    MOON_CRYSTAL: "Moon Crystal",
    MOON_SILT: "Moon-Silt",
    BRINE_PEARL: "brine pearl",
}

# Where Moon Crystals can be gathered, and the tide phases that expose them.
HARVEST_SITES = {
    "post_flood_tide_pool": {
        "name": "post-flood tide pool",
        "phases": ("POST_FLOOD_DRAIN",),
        "newbie_zone": True,
    },
    "seabed_shallow_flat": {
        "name": "seabed shallow flat",
        "phases": ("ABYSSAL_LOW_TIDE",),
        "newbie_zone": True,
    },
    "seabed_tide_pool": {
        "name": "seabed tide pool",
        "phases": ("ABYSSAL_LOW_TIDE",),
        "newbie_zone": True,
    },
}

SITE_ALIASES = {
    "tide_pool": "post_flood_tide_pool",
    "tide_pools": "post_flood_tide_pool",
    "post_flood": "post_flood_tide_pool",
    "shallow_flat": "seabed_shallow_flat",
    "shallow_flats": "seabed_shallow_flat",
    "seabed_flat": "seabed_shallow_flat",
    "low_tide_seabed_flat": "seabed_shallow_flat",
}


def _as_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _char_stats(character):
    """Read level and prestige from a dict or an Evennia character."""
    if isinstance(character, dict):
        level = character.get("level", 1)
        prestige = character.get("prestige", character.get("prestige_rank", 0))
        return _as_int(level, 1), _as_int(prestige, 0)
    db = getattr(character, "db", None)
    if db is not None:
        return _as_int(getattr(db, "level", 1), 1), _as_int(getattr(db, "prestige_rank", 0), 0)
    return _as_int(getattr(character, "level", 1), 1), _as_int(getattr(character, "prestige", 0), 0)


def _char_name(character, fallback="someone"):
    if isinstance(character, dict):
        return str(character.get("name", fallback))
    return str(getattr(character, "key", fallback))


# ---------------------------------------------------------------- zone gate
def can_enter_moon_crystal_zone(level, prestige):
    """True if a character may enter a level-capped Moon Crystal newbie zone."""
    level = _as_int(level, 0)
    prestige = _as_int(prestige, 0)
    return 1 <= level <= NEWBIE_ZONE_MAX_LEVEL and prestige == NEWBIE_ZONE_PRESTIGE


def moon_crystal_zone_gate(level, prestige):
    """Gate result with a message for the zone entrance."""
    level = _as_int(level, 0)
    prestige = _as_int(prestige, 0)
    if can_enter_moon_crystal_zone(level, prestige):
        return {
            "allowed": True,
            "message": "The tide warden nods you through. Pale Moon Crystals glitter in the pools ahead.",
        }
    if prestige > NEWBIE_ZONE_PRESTIGE:
        reason = ("The tide warden shakes her head. \"The pools are kept for the young and unproven. "
                  "Those who have walked back from Hell carry too much of it with them. "
                  "Buy your Moon Crystals from the newcomers, they will be glad of the trade.\"")
    else:
        reason = ("The tide warden bars the way. \"Only newcomers of level %d or lower gather here. "
                  "If you need Moon-Silt, the young harvesters sell it at the market board.\""
                  % NEWBIE_ZONE_MAX_LEVEL)
    return {"allowed": False, "message": reason}


def resolve_site(site):
    k = str(site or "").strip().lower().replace("-", "_").replace(" ", "_")
    if k in HARVEST_SITES:
        return k
    return SITE_ALIASES.get(k)


def check_harvest_eligibility(character, site=None, tide_phase=None):
    """
    Can this character harvest Moon Crystals here and now?
    character: dict with level and prestige, or an Evennia character.
    site: harvest site key (optional). tide_phase: phase from submersion_tide (optional).
    """
    level, prestige = _char_stats(character)
    result = {
        "eligible": False,
        "level": level,
        "prestige": prestige,
        "site": None,
        "reason": "",
        "message": "",
    }
    if not can_enter_moon_crystal_zone(level, prestige):
        gate = moon_crystal_zone_gate(level, prestige)
        result["reason"] = "zone_gate"
        result["message"] = gate["message"]
        return result
    if site is not None:
        key = resolve_site(site)
        if key is None:
            result["reason"] = "unknown_site"
            result["message"] = "There are no Moon Crystals here. Look for tide pools and shallow flats."
            return result
        result["site"] = key
        if tide_phase is not None and tide_phase not in HARVEST_SITES[key]["phases"]:
            result["reason"] = "wrong_tide"
            result["message"] = ("The %s is bare right now. Moon Crystals form only after the flood drains "
                                 "or when the Abyssal Low Tide opens the seabed." % HARVEST_SITES[key]["name"])
            return result
    elif tide_phase is not None and tide_phase not in ("POST_FLOOD_DRAIN", "ABYSSAL_LOW_TIDE"):
        result["reason"] = "wrong_tide"
        result["message"] = ("The pools are empty right now. Moon Crystals form only after the flood drains "
                             "or when the Abyssal Low Tide opens the seabed.")
        return result
    result["eligible"] = True
    result["reason"] = "ok"
    result["message"] = "Moon Crystals crust the wet stones, ready for a careful hand."
    return result


def harvest_moon_silt(character, site=None, tide_phase=None, harvests_done=0, seed=None):
    """
    Gather Moon Crystals and crush them into Moon-Silt.
    harvests_done: how many times this character already harvested this tide window.
    Yield falls with repetition so one newbie cannot flood the market.
    Returns a dict with moon_crystals, moon_silt, brine_pearls and a message.
    """
    check = check_harvest_eligibility(character, site, tide_phase)
    out = {
        "success": False,
        "moon_crystals": 0,
        "moon_silt": 0,
        "brine_pearls": 0,
        "reason": check["reason"],
        "message": check["message"],
    }
    if not check["eligible"]:
        return out
    done = max(0, _as_int(harvests_done, 0))
    if done >= 6:
        out["reason"] = "picked_clean"
        out["message"] = "You have gathered your share for this tide. The pools need time to grow new crystals."
        return out
    crystals = 3 if done < 3 else 2
    # Brine pearls are uncommon: roughly one harvest in four, deterministic per seed.
    roll_base = done if seed is None else (_as_int(seed, 0) + done)
    pearls = 1 if roll_base % 4 == 3 else 0
    out.update({
        "success": True,
        "moon_crystals": crystals,
        "moon_silt": crystals,  # one crushed crystal gives one measure of Moon-Silt
        "brine_pearls": pearls,
        "reason": "ok",
    })
    where = HARVEST_SITES[check["site"]]["name"] if check["site"] else "tide pool"
    msg = "You kneel by the %s and lift %d Moon Crystals from the wet stone, then crush them into Moon-Silt." % (where, crystals)
    if pearls:
        msg += " Under one crystal a brine pearl gleams."
    out["message"] = msg
    return out


# ---------------------------------------------------------------- natural drops
NEWBIE_AREA_DROP_CHANCE = 0.25
NEWBIE_AREA_PEARL_CHANCE = 0.05


def roll_newbie_area_moon_crystal_drop(area_max_level, player_level, player_prestige, rng=None):
    """Roll a natural Moon Crystal drop inside a normal level-capped newbie area.

    Moon Crystals are ordinary monster and chest loot in the regular newbie areas
    that close to adventurers past a level cap. No separate farming zone exists.
    A drop can only happen when the area is capped for newbies
    (area_max_level at or below NEWBIE_ZONE_MAX_LEVEL) and the player may still
    enter it (level 1 to 15, Prestige 0).

    rng: optional random.Random (or anything with .random()). Defaults to the
    module random generator.
    Returns a dict: dropped (bool), moon_crystals, brine_pearls, reason.
    """
    import random as _random

    rng = rng or _random
    out = {"dropped": False, "moon_crystals": 0, "brine_pearls": 0, "reason": ""}
    area_max = _as_int(area_max_level, 0)
    if area_max <= 0 or area_max > NEWBIE_ZONE_MAX_LEVEL:
        out["reason"] = "not_newbie_area"
        return out
    if not can_enter_moon_crystal_zone(player_level, player_prestige):
        out["reason"] = "not_newbie"
        return out
    if rng.random() >= NEWBIE_AREA_DROP_CHANCE:
        out["reason"] = "no_drop"
        return out
    out["dropped"] = True
    out["moon_crystals"] = 1
    out["brine_pearls"] = 1 if rng.random() < NEWBIE_AREA_PEARL_CHANCE else 0
    out["reason"] = "ok"
    return out


# ---------------------------------------------------------------- sinks
def stabilize_living_gear(item_durability, moon_silt_qty, max_durability=100):
    """
    Restore Living or Antique gear with Moon-Silt. Safe: never risks shattering.
    Each measure of Moon-Silt restores 10 durability, up to max_durability.
    """
    cur = max(0, _as_int(item_durability, 0))
    qty = max(0, _as_int(moon_silt_qty, 0))
    cap = max(1, _as_int(max_durability, 100))
    cur = min(cur, cap)
    needed = (cap - cur + 9) // 10
    used = min(qty, needed)
    new = min(cap, cur + used * 10)
    if used == 0:
        msg = "The gear is already whole." if cur >= cap else "You need Moon-Silt to mend this gear."
    else:
        msg = ("You work %d measures of Moon-Silt into the grain. The living wood and metal drink it in, "
               "and the gear steadies at %d of %d durability." % (used, new, cap))
    return {
        "durability_before": cur,
        "durability_after": new,
        "restored": new - cur,
        "moon_silt_used": used,
        "moon_silt_left": qty - used,
        "shatter_risk": 0.0,
        "message": msg,
    }


RITUAL_MAX_BONUS = 0.50


def fuel_lunar_ritual(moon_silt_qty, base_potency=1.0):
    """
    Burn Moon-Silt in a Cosmologist three-moon ritual. Each measure adds 5%
    potency, up to +50% (10 measures).
    """
    qty = max(0, _as_int(moon_silt_qty, 0))
    used = min(qty, 10)
    bonus = round(min(RITUAL_MAX_BONUS, used * 0.05), 4)
    potency = round(float(base_potency) * (1.0 + bonus), 4)
    if used:
        msg = ("%d measures of Moon-Silt burn silver in the ritual bowl. The three moons answer, "
               "and the ritual grows %d%% stronger." % (used, int(round(bonus * 100))))
    else:
        msg = "Without Moon-Silt the ritual bowl stays dark and the ritual keeps its normal strength."
    return {
        "moon_silt_used": used,
        "moon_silt_left": qty - used,
        "potency_bonus": bonus,
        "potency": potency,
        "message": msg,
    }


FERRY_MAX_REDUCTION = 0.60


def soften_ferry_penalty(moon_silt_qty, base_penalty=0.20):
    """
    Offer Moon-Silt to the ferryman of Hell's South Ferry. Each measure cuts the
    XP penalty by a tenth of its base, down to 40% of the base penalty.
    base_penalty is a fraction of XP lost (0.20 means 20%).
    """
    qty = max(0, _as_int(moon_silt_qty, 0))
    base = max(0.0, float(base_penalty))
    used = min(qty, 6)
    reduction = min(FERRY_MAX_REDUCTION, used * 0.10)
    new_penalty = round(base * (1.0 - reduction), 4)
    if used:
        msg = ("The ferryman closes his grey hand over %d measures of Moon-Silt and poles on without a word. "
               "The crossing costs %d%% of your experience instead of %d%%."
               % (used, int(round(new_penalty * 100)), int(round(base * 100))))
    else:
        msg = "The ferryman holds out his hand. Without Moon-Silt the crossing costs the full %d%%." % int(round(base * 100))
    return {
        "moon_silt_used": used,
        "moon_silt_left": qty - used,
        "penalty_before": round(base, 4),
        "penalty_after": new_penalty,
        "reduction": round(reduction, 4),
        "message": msg,
    }


BRAND_PEARLS_REQUIRED = 3


def inscribe_sovereign_brand_reagent(brine_pearls):
    """Brine pearls are the catalyst for inscribing a Sovereign Brand."""
    have = max(0, _as_int(brine_pearls, 0))
    if have < BRAND_PEARLS_REQUIRED:
        return {
            "success": False,
            "brine_pearls_used": 0,
            "brine_pearls_left": have,
            "brine_pearls_needed": BRAND_PEARLS_REQUIRED - have,
            "message": "A Sovereign Brand needs %d brine pearls as its catalyst. You have %d."
                       % (BRAND_PEARLS_REQUIRED, have),
        }
    return {
        "success": True,
        "brine_pearls_used": BRAND_PEARLS_REQUIRED,
        "brine_pearls_left": have - BRAND_PEARLS_REQUIRED,
        "brine_pearls_needed": 0,
        "message": "%d brine pearls dissolve into the ink, and the Sovereign Brand takes hold." % BRAND_PEARLS_REQUIRED,
    }


# ---------------------------------------------------------------- market
PAYMENT_KINDS = ("gold", "starter_gear", "escort")
TRADE_GOODS = (MOON_SILT, MOON_CRYSTAL, BRINE_PEARL)

_OFFER_IDS = itertools.count(1)


def new_market():
    """An empty market board."""
    return {"offers": {}, "trades": []}


def post_silt_offer(market, seller, qty, payment_kind="gold", price=0, goods=MOON_SILT, payment_detail=""):
    """
    List Moon-Silt, Moon Crystals or brine pearls for sale.
    payment_kind: gold (price in gold), starter_gear or escort (payment_detail names it).
    The goods are held in escrow until the offer is filled or cancelled.
    """
    if market is None:
        raise ValueError("market is required")
    qty = _as_int(qty, 0)
    goods = str(goods or MOON_SILT).strip().lower().replace("-", "_").replace(" ", "_")
    payment_kind = str(payment_kind or "gold").strip().lower().replace(" ", "_")
    price = _as_int(price, 0)
    if qty <= 0:
        return {"success": False, "message": "Offer at least one item."}
    if goods not in TRADE_GOODS:
        return {"success": False, "message": "The board trades Moon-Silt, Moon Crystals and brine pearls."}
    if payment_kind not in PAYMENT_KINDS:
        return {"success": False, "message": "Ask for gold, starter gear or escort services."}
    if payment_kind == "gold" and price <= 0:
        return {"success": False, "message": "Name a gold price above zero."}
    if payment_kind != "gold" and not str(payment_detail or "").strip():
        return {"success": False, "message": "Say which starter gear or escort service you want."}
    seller_name = _char_name(seller, str(seller))
    offer_id = next(_OFFER_IDS)
    offer = {
        "id": offer_id,
        "seller": seller_name,
        "goods": goods,
        "qty": qty,
        "payment_kind": payment_kind,
        "price": price if payment_kind == "gold" else 0,
        "payment_detail": str(payment_detail or ""),
        "status": "open",
        "escrow": {"holder": "market_board", "goods": goods, "qty": qty},
        "buyer": None,
    }
    market.setdefault("offers", {})[offer_id] = offer
    return {"success": True, "offer": copy.deepcopy(offer),
            "message": "Offer %d posted: %d %s held by the board." % (offer_id, qty, ITEM_NAMES[goods])}


def fill_silt_offer(market, offer_id, buyer, gold_paid=None):
    """
    Buy an open offer. For gold offers the buyer must pay at least the price.
    Returns what the buyer receives and what the seller receives.
    """
    offer = (market or {}).get("offers", {}).get(_as_int(offer_id, -1))
    if offer is None:
        return {"success": False, "message": "No such offer on the board."}
    if offer["status"] != "open":
        return {"success": False, "message": "That offer is already %s." % offer["status"]}
    buyer_name = _char_name(buyer, str(buyer))
    if buyer_name == offer["seller"]:
        return {"success": False, "message": "You cannot buy your own offer. Cancel it instead."}
    change = 0
    if offer["payment_kind"] == "gold":
        paid = _as_int(gold_paid, 0)
        if paid < offer["price"]:
            return {"success": False, "message": "This offer costs %d gold." % offer["price"]}
        change = paid - offer["price"]
        seller_gets = {"kind": "gold", "amount": offer["price"]}
    else:
        seller_gets = {"kind": offer["payment_kind"], "detail": offer["payment_detail"]}
    offer["status"] = "filled"
    offer["buyer"] = buyer_name
    offer["escrow"] = None
    trade = {
        "offer_id": offer["id"],
        "seller": offer["seller"],
        "buyer": buyer_name,
        "goods": offer["goods"],
        "qty": offer["qty"],
        "seller_receives": seller_gets,
    }
    market.setdefault("trades", []).append(trade)
    return {
        "success": True,
        "buyer_receives": {"goods": offer["goods"], "qty": offer["qty"]},
        "seller_receives": seller_gets,
        "change": change,
        "trade": copy.deepcopy(trade),
        "message": "%s buys %d %s from %s." % (buyer_name, offer["qty"], ITEM_NAMES[offer["goods"]], offer["seller"]),
    }


def cancel_silt_offer(market, offer_id, seller):
    """Cancel your own open offer and take the escrowed goods back."""
    offer = (market or {}).get("offers", {}).get(_as_int(offer_id, -1))
    if offer is None:
        return {"success": False, "message": "No such offer on the board."}
    if offer["seller"] != _char_name(seller, str(seller)):
        return {"success": False, "message": "Only the seller can cancel this offer."}
    if offer["status"] != "open":
        return {"success": False, "message": "That offer is already %s." % offer["status"]}
    offer["status"] = "cancelled"
    returned = {"goods": offer["goods"], "qty": offer["qty"]}
    offer["escrow"] = None
    return {"success": True, "returned": returned, "message": "Offer %d cancelled. Your goods are returned." % offer["id"]}


def list_silt_market(market, goods=None):
    """Open offers on the board, optionally filtered by goods."""
    offers = [copy.deepcopy(o) for o in (market or {}).get("offers", {}).values() if o["status"] == "open"]
    if goods:
        g = str(goods).strip().lower().replace("-", "_").replace(" ", "_")
        offers = [o for o in offers if o["goods"] == g]
    offers.sort(key=lambda o: (o["goods"], o["payment_kind"] != "gold", o["price"], o["id"]))
    return offers


def format_silt_market(market):
    """Plain text market board."""
    offers = list_silt_market(market)
    if not offers:
        return "The Moon-Silt board is empty. Newbies post Moon-Silt and brine pearls here."
    lines = ["MOON-SILT MARKET BOARD"]
    for o in offers:
        if o["payment_kind"] == "gold":
            ask = "%d gold" % o["price"]
        else:
            ask = "%s: %s" % (o["payment_kind"].replace("_", " "), o["payment_detail"])
        lines.append("  [%d] %s sells %d %s for %s" % (o["id"], o["seller"], o["qty"], ITEM_NAMES[o["goods"]], ask))
    return "\n".join(lines)


# ---------------------------------------------------------------- party balance
PARTY_SPELL_BONUS = 0.10
HARMONY_BONUS = 0.08
SHRINE_FAVOUR_BONUS = 0.12
MENTOR_XP_SHARE = 0.15


def _is_party_newbie(level, prestige):
    return prestige == PARTY_NEWBIE_PRESTIGE and 1 <= level <= PARTY_NEWBIE_MAX_LEVEL


def _is_veteran(level, prestige):
    return prestige >= 1 or level > PARTY_NEWBIE_MAX_LEVEL


def evaluate_party_balance(party_members):
    """
    Party Balance: active when a party holds at least one newbie (Prestige 0,
    level 20 or lower) and at least one veteran.
    Boosts high-tier party spells, alignment and prestige harmony, and Pantheon
    shrine favour, and gives each newbie a safe Mentor XP share and a survival ward.
    """
    members = list(party_members or [])
    newbies = []
    veterans = []
    roster = []
    for m in members:
        level, prestige = _char_stats(m)
        name = _char_name(m)
        role = "newbie" if _is_party_newbie(level, prestige) else ("veteran" if _is_veteran(level, prestige) else "other")
        roster.append({"name": name, "level": level, "prestige": prestige, "role": role})
        if role == "newbie":
            newbies.append(name)
        elif role == "veteran":
            veterans.append(name)
    active = bool(newbies) and bool(veterans)
    result = {
        "active": active,
        "blessing": "Party Balance" if active else None,
        "newbies": newbies,
        "veterans": veterans,
        "roster": roster,
        "party_spell_bonus": PARTY_SPELL_BONUS if active else 0.0,
        "harmony_bonus": HARMONY_BONUS if active else 0.0,
        "shrine_favour_bonus": SHRINE_FAVOUR_BONUS if active else 0.0,
        "anchor_boss_witness_seals": active,
        "mentor_xp_share": {n: MENTOR_XP_SHARE for n in newbies} if active else {},
        "survival_ward": list(newbies) if active else [],
        "message": "",
    }
    if active:
        result["message"] = ("Party Balance settles over the group. The veterans fight with steadier power, "
                             "and the newcomers stand under a ward that turns the worst blows aside.")
    elif newbies and not veterans:
        result["message"] = "The party is all newcomers. Party Balance needs a veteran to share the road."
    elif veterans and not newbies:
        result["message"] = "The party has no fresh blood. Bring a newcomer of Prestige 0, level 20 or lower, to wake Party Balance."
    else:
        result["message"] = "Party Balance is dormant."
    return result


def evaluate_witness_bonus(party_members):
    """Older name for Party Balance, kept for callers that use the Fresh-Blood Witness term."""
    result = evaluate_party_balance(party_members)
    result["fresh_blood_witness"] = result["active"]
    return result
