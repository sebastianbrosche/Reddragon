"""
HOLM Clover Masquerade: Prisoner's Dilemma Finale for the Peacemaker Queen.

A masked palace ball under a Sacred Truce Pact. Players and invited NPC guests
(rival factions, monster emissaries, provocateurs, and one hidden traitor) all
wear masks.

Prisoner's Dilemma:
  - Hold the truce until the end -> huge shared boon for attendees and realm
    (20% cheaper shops for 1h, gold, standing, title, +50% pledge dividend).
  - Break the pact first -> big personal reward (rare item 'the Velvet Fang',
    600 gold, notorious title) while everyone else loses the boon and all hell
    breaks loose (factions turn hostile, doors lock via world.room_lock style,
    masks obscure who is who).

Counter-play so attentive players usually save the truce:
  - watch: spot telltale signs on nervous guests and monitor unmasked suspects
  - unmask <target>: pull off a suspect's mask to reveal traitor/provocateur
  - eject <target>: vote / call stewards to remove a suspect before they strike
  - bribe <target>: pay 50 gold to buy off a provocateur or wavering guest
  - pledge <gold>: stake 50-500 gold in escrow (forfeited if you break pact)
  - subdue: stop a breaker during the 30-second warning window after first blow

Outcomes are logged to script.db.masquerade_log and
server/logs/masquerade_outcomes.jsonl for balance tuning.

Zero em dashes or en dashes.
"""

from __future__ import annotations

from collections.abc import Mapping

import json
import os
import random
import time

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object

MASQUERADE_DURATION = 1800          # 30 minutes default ball duration
HARD_MAX_MASQUERADE_DURATION = 3600 # 1 hour hard cap
WARNING_WINDOW_SECONDS = 30         # Group subdue window after first hostile act
BRIBE_COST = 50
MIN_PLEDGE = 50
MAX_PLEDGE = 500
BREAKER_GOLD = 600
BOON_GOLD = 250
BREAKER_ITEM = "the Velvet Fang"

MASKS = (
    "a velvet owl mask",
    "a gilded hare mask",
    "a willow-leaf domino",
    "a brass moth mask",
    "a painted fox mask",
    "a silver stag mask",
    "a copper crow mask",
    "a porcelain moth domino",
    "a moss-green badger mask",
    "a lacquered heron mask",
    "a pale crescent mask",
    "a tin jester mask",
)

NPC_GUEST_TEMPLATES = (
    {"id": "envoy_guilds", "name": "Guild Envoy", "faction": "Merchants' Guild", "role": "guest", "base_tempt": 0.14},
    {"id": "envoy_docks", "name": "Harbour Captain", "faction": "Ferrymen's Union", "role": "guest", "base_tempt": 0.16},
    {"id": "envoy_monsters", "name": "Goblin Emissary", "faction": "Outland Clans", "role": "provocateur", "base_tempt": 0.36},
    {"id": "envoy_rival", "name": "Rival's Cousin", "faction": "Rival Court", "role": "provocateur", "base_tempt": 0.40},
    {"id": "envoy_traitor", "name": "Quiet Diplomat", "faction": "Unaligned", "role": "traitor", "base_tempt": 0.62},
)

TELL_LINES_HOSTILE = (
    "%s keeps one hand tucked inside a velvet sleeve near a hidden hilt.",
    "%s glances twice at the heavy brass bolt on the ballroom door.",
    "%s whispers sharply to a waiter and slips a dark vial back into a pocket.",
    "%s has not touched the lentil punch and keeps counting the exits.",
)

TELL_LINES_CALM = (
    "%s is genuinely enjoying the chickpea flatbread and humming along.",
    "%s trades polite nods with the orchestra and keeps both hands on a teacup.",
    "%s adjusts a crooked mask ribbon and compliments the clover garlands.",
)

OUTCOME_LOG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "server",
    "logs",
    "masquerade_outcomes.jsonl",
)


def _char_key(char):
    dbref = getattr(char, "dbref", None)
    if dbref:
        return str(dbref)
    return str(getattr(char, "id", getattr(char, "key", id(char))))


def _announce(text):
    from world import ruler_ascendancy as ASC

    return ASC._announce_crown(text)


def _set_hall_lock(room_id, locked):
    """Apply or release HOLM's native room_lock style on the masquerade hall."""
    if not room_id:
        return
    try:
        room = ObjectDB.objects.filter(id=int(room_id)).first()
        if room is None:
            return
        from world import room_lock as RL

        if locked:
            room.db.room_lock_tier = RL.LOCK_SEALED
            room.db.masquerade_locked = True
        else:
            if getattr(room.db, "masquerade_locked", False):
                room.db.room_lock_tier = RL.LOCK_NONE
                room.db.masquerade_locked = False
    except Exception:
        pass


def _log_outcome(scr, record):
    logs = list(getattr(scr.db, "masquerade_log", None) or [])
    logs.append(record)
    scr.db.masquerade_log = logs[-50:]
    try:
        os.makedirs(os.path.dirname(OUTCOME_LOG_PATH), exist_ok=True)
        with open(OUTCOME_LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except Exception:
        pass


def get_masquerade(script=None):
    from world import ruler_ascendancy as ASC

    scr = script or ASC.ensure_ascendancy_script()
    state = getattr(scr.db, "masquerade", None)
    if not isinstance(state, Mapping):
        return None
    out = dict(state)
    if 'guests' in out:
        out['guests'] = [dict(g) for g in list(out['guests'] or [])]
    if 'attendees' in out and isinstance(out['attendees'], Mapping):
        out['attendees'] = {k: dict(v) for k, v in out['attendees'].items()}
    return out


def start_masquerade(duration=None, room=None, now=None, script=None, rng=None):
    """Start the Peacemaker Queen's finale Clover Masquerade."""
    from world import ruler_ascendancy as ASC

    scr = script or ASC.ensure_ascendancy_script()
    now = float(now if now is not None else time.time())
    r = rng or random
    dur = max(60, min(HARD_MAX_MASQUERADE_DURATION, int(duration or MASQUERADE_DURATION)))

    masks = list(MASKS)
    r.shuffle(masks)
    guests = []
    for idx, tpl in enumerate(NPC_GUEST_TEMPLATES):
        guests.append({
            "id": tpl["id"],
            "name": tpl["name"],
            "faction": tpl["faction"],
            "role": tpl["role"],
            "mask": masks[idx % len(masks)],
            "base_tempt": float(tpl["base_tempt"]),
            "unmasked": False,
            "watched": False,
            "bribed": False,
            "ejected": False,
            "votes": [],
        })

    ruler = dict(scr.db.ruler or {})
    state = {
        "active": True,
        "status": "truce",  # truce | warning | shattered | ended
        "started_at": now,
        "ends_at": now + dur,
        "room_id": getattr(room, "id", None) if room is not None else None,
        "ruler_name": ruler.get("name", "The Peacemaker Queen"),
        "reign_number": int(scr.db.reign_number or 1),
        "guests": guests,
        "attendees": {},    # char_key -> {name, mask, pledged, unmasked, watched}
        "pending_breach": None,  # {actor_key, actor_name, is_npc, expires_at}
        "breaker": None,
        "attentive_actions": 0,
        "bribes_paid": 0,
        "ejected_count": 0,
        "unmasked_count": 0,
    }
    scr.db.masquerade = state
    _announce(
        "%s opens the Clover Masquerade! All factions, monster emissaries, and the "
        "rival claimant arrive in masks under a Sacred Truce Pact. Hold the peace "
        "for a huge realm boon, or watch for traitors tempted by %s."
        % (state["ruler_name"], BREAKER_ITEM)
    )
    return state


def join_masquerade(char, script=None, rng=None):
    """Give a player a mask and register them as an attendee of the active ball."""
    from world import ruler_ascendancy as ASC

    scr = script or ASC.ensure_ascendancy_script()
    st = get_masquerade(script=scr)
    if not st or not st.get("active"):
        return False, "No masquerade is currently underway."
    key = _char_key(char)
    attendees = dict(st.get("attendees") or {})
    if key in attendees:
        return True, "You adjust %s and rejoin the masked crowd." % attendees[key]["mask"]
    r = rng or random
    mask = r.choice(MASKS)
    attendees[key] = {
        "name": getattr(char, "key", "Adventurer"),
        "mask": mask,
        "pledged": 0,
        "unmasked": False,
        "watched": False,
    }
    st["attendees"] = attendees
    scr.db.masquerade = st
    return True, (
        "A palace steward hands you %s. The Sacred Truce Pact holds: no blood "
        "until the final bell, or the doors lock and every faction turns hostile."
        % mask
    )


def _find_guest(st, query):
    q = str(query or "").strip().lower()
    if not q:
        return None
    for g in st.get("guests") or []:
        if g.get("ejected"):
            continue
        if q in g["id"].lower() or q in g["mask"].lower() or q in g["name"].lower():
            return g
    return None


def watch_crowd(char, script=None, rng=None):
    """Spot telltale signs on nervous masked guests."""
    from world import ruler_ascendancy as ASC

    scr = script or ASC.ensure_ascendancy_script()
    st = get_masquerade(script=scr)
    if not st or not st.get("active"):
        return False, "No masquerade is currently underway."
    r = rng or random
    active_guests = [g for g in st["guests"] if not g.get("ejected")]
    hostile = [g for g in active_guests if g["role"] in ("traitor", "provocateur") and not g.get("bribed")]
    lines = ["You scan the masked crowd from behind a pillar:"]
    if hostile:
        pick = r.choice(hostile)
        label = pick["name"] if pick["unmasked"] else pick["mask"]
        pick["watched"] = True
        lines.append("  " + (r.choice(TELL_LINES_HOSTILE) % label))
    for g in active_guests:
        if g["role"] == "guest":
            label = g["name"] if g["unmasked"] else g["mask"]
            lines.append("  " + (r.choice(TELL_LINES_CALM) % label))
            break
    st["attentive_actions"] = int(st.get("attentive_actions", 0)) + 1
    scr.db.masquerade = st
    return True, "\n".join(lines)


def unmask_suspect(char, target_query, script=None):
    """Pull the mask off a suspect to reveal their role and put eyes on them."""
    from world import ruler_ascendancy as ASC

    scr = script or ASC.ensure_ascendancy_script()
    st = get_masquerade(script=scr)
    if not st or not st.get("active"):
        return False, "No masquerade is currently underway."
    guest = _find_guest(st, target_query)
    if guest is None:
        return False, "No masked guest matches '%s'." % target_query
    guest["unmasked"] = True
    guest["watched"] = True
    st["unmasked_count"] = int(st.get("unmasked_count", 0)) + 1
    st["attentive_actions"] = int(st.get("attentive_actions", 0)) + 2
    scr.db.masquerade = st
    if guest["role"] == "traitor":
        return True, (
            "You tug off %s, revealing %s (%s) with a concealed blade! "
            "Every eye in the hall locks onto them. Use 'realm masquerade eject %s' to remove them."
            % (guest["mask"], guest["name"], guest["faction"], guest["id"])
        )
    if guest["role"] == "provocateur":
        return True, (
            "You pull off %s, exposing %s (%s), a known provocateur. "
            "Now unmasked and watched, they can be bribed or ejected."
            % (guest["mask"], guest["name"], guest["faction"])
        )
    return True, (
        "You lift %s to find %s (%s), looking startled with a plate of oatcakes. "
        "Harmless, though mildly offended."
        % (guest["mask"], guest["name"], guest["faction"])
    )


def eject_suspect(char, target_query, script=None):
    """Vote or call the hall stewards to eject a suspect before they strike."""
    from world import ruler_ascendancy as ASC

    scr = script or ASC.ensure_ascendancy_script()
    st = get_masquerade(script=scr)
    if not st or not st.get("active"):
        return False, "No masquerade is currently underway."
    guest = _find_guest(st, target_query)
    if guest is None:
        return False, "No masked guest matches '%s'." % target_query
    ckey = _char_key(char)
    votes = list(guest.get("votes") or [])
    if ckey not in votes:
        votes.append(ckey)
    guest["votes"] = votes
    needed = 1 if (guest["unmasked"] and guest["role"] in ("traitor", "provocateur")) else 2
    st["attentive_actions"] = int(st.get("attentive_actions", 0)) + 2
    if len(votes) >= needed:
        guest["ejected"] = True
        st["ejected_count"] = int(st.get("ejected_count", 0)) + 1
        scr.db.masquerade = st
        return True, (
            "The hall stewards escort %s (%s) smoothly out the side door before "
            "any blood is spilled. The truce breathes easier."
            % (guest["name"] if guest["unmasked"] else guest["mask"], guest["role"])
        )
    scr.db.masquerade = st
    return True, (
        "You report %s to the stewards (%d/%d votes needed to eject, or unmask them first)."
        % (guest["mask"], len(votes), needed)
    )


def bribe_suspect(char, target_query, script=None):
    """Pay gold to buy off a provocateur or wavering guest."""
    from world import ruler_ascendancy as ASC

    scr = script or ASC.ensure_ascendancy_script()
    st = get_masquerade(script=scr)
    if not st or not st.get("active"):
        return False, "No masquerade is currently underway."
    guest = _find_guest(st, target_query)
    if guest is None:
        return False, "No masked guest matches '%s'." % target_query
    try:
        from world import shop_economy as SE

        if SE.purse(char) < BRIBE_COST:
            return False, "Bribing a guest costs %d gold." % BRIBE_COST
        SE.add_purse(char, -BRIBE_COST)
    except Exception:
        pass
    guest["bribed"] = True
    st["bribes_paid"] = int(st.get("bribes_paid", 0)) + 1
    st["attentive_actions"] = int(st.get("attentive_actions", 0)) + 2
    scr.db.masquerade = st
    return True, (
        "You slip %d gold into the palm of %s. They pocket the coin, step away "
        "from the punch bowl, and promise to keep their blade sheathed."
        % (BRIBE_COST, guest["name"] if guest["unmasked"] else guest["mask"])
    )


def pledge_trust(char, amount, script=None):
    """Stake gold in the Truce Escrow; returned with +50% if pact holds, lost if you break it."""
    from world import ruler_ascendancy as ASC

    scr = script or ASC.ensure_ascendancy_script()
    st = get_masquerade(script=scr)
    if not st or not st.get("active"):
        return False, "No masquerade is currently underway."
    amt = int(amount)
    if amt < MIN_PLEDGE or amt > MAX_PLEDGE:
        return False, "Trust pledges must be between %d and %d gold." % (MIN_PLEDGE, MAX_PLEDGE)
    join_masquerade(char, script=scr)
    st = get_masquerade(script=scr)
    try:
        from world import shop_economy as SE

        if SE.purse(char) < amt:
            return False, "You do not carry %d gold to pledge." % amt
        SE.add_purse(char, -amt)
    except Exception:
        pass
    ckey = _char_key(char)
    st["attendees"][ckey]["pledged"] = int(st["attendees"][ckey].get("pledged", 0)) + amt
    st["attentive_actions"] = int(st.get("attentive_actions", 0)) + 1
    scr.db.masquerade = st
    return True, (
        "You place %d gold into the Truce Escrow. If the pact holds, you collect "
        "+50%% profit; if you break the pact, your stake is forfeited."
        % amt
    )


def attempt_breach(char=None, npc_guest=None, now=None, script=None):
    """Start the 30-second warning window for a hostile act against the truce."""
    from world import ruler_ascendancy as ASC

    scr = script or ASC.ensure_ascendancy_script()
    st = get_masquerade(script=scr)
    now = float(now if now is not None else time.time())
    if not st or not st.get("active"):
        return False, "No masquerade is currently underway."
    if st["status"] == "shattered":
        return False, "The truce is already shattered!"
    if st["status"] == "warning":
        return False, "A breach is already underway! Type 'realm masquerade subdue' to stop it."

    if char is not None:
        join_masquerade(char, script=scr)
        st = get_masquerade(script=scr)
        actor_key = _char_key(char)
        att = st["attendees"][actor_key]
        actor_name = att["name"] if att.get("unmasked") else att["mask"]
        is_npc = False
        # Forfeit any trust pledge immediately on attempting betrayal
        forfeited = int(att.get("pledged", 0))
        att["pledged"] = 0
    else:
        actor_key = npc_guest["id"]
        actor_name = npc_guest["name"] if npc_guest.get("unmasked") else npc_guest["mask"]
        is_npc = True
        forfeited = 0

    st["status"] = "warning"
    st["pending_breach"] = {
        "actor_key": actor_key,
        "actor_name": actor_name,
        "is_npc": is_npc,
        "started_at": now,
        "expires_at": now + WARNING_WINDOW_SECONDS,
    }
    scr.db.masquerade = st
    _announce(
        "WARNING! %s draws steel inside the Clover Masquerade! You have %d seconds "
        "to type 'realm masquerade subdue' before the Sacred Truce shatters!"
        % (actor_name, WARNING_WINDOW_SECONDS)
    )
    extra = " Your %d-gold trust pledge is forfeited!" % forfeited if forfeited else ""
    return True, (
        "You lunge for the first kill! The hall gasps (%d seconds before the truce shatters).%s"
        % (WARNING_WINDOW_SECONDS, extra)
    )


def subdue_breaker(char, now=None, script=None):
    """Subdue a would-be breaker during the 30-second warning window and save the truce."""
    from world import ruler_ascendancy as ASC

    scr = script or ASC.ensure_ascendancy_script()
    st = get_masquerade(script=scr)
    now = float(now if now is not None else time.time())
    if not st or not st.get("active") or st.get("status") != "warning":
        return False, "No active breach is in progress right now."
    breach = st.get("pending_breach") or {}
    if now > float(breach.get("expires_at", 0.0)):
        return False, "Too late! The warning window has already closed."
    if not breach.get("is_npc") and breach.get("actor_key") == _char_key(char):
        return False, "You cannot subdue yourself after lunging with a blade."

    if breach.get("is_npc"):
        for g in st["guests"]:
            if g["id"] == breach.get("actor_key"):
                g["ejected"] = True
                st["ejected_count"] = int(st.get("ejected_count", 0)) + 1
    st["status"] = "truce"
    st["pending_breach"] = None
    st["attentive_actions"] = int(st.get("attentive_actions", 0)) + 3
    scr.db.masquerade = st
    _announce(
        "%s tackles %s to the marble floor before blood touches the carpet! "
        "The Sacred Truce Pact is saved!"
        % (getattr(char, "key", "An adventurer"), breach.get("actor_name", "the attacker"))
    )
    return True, "You wrestle %s down and hand them to the stewards. The truce holds!" % breach.get("actor_name", "the attacker")


def _shatter_truce(scr, st, now):
    """Finalize truce collapse: award breaker temptation, lock hall, turn factions hostile."""
    from world import ruler_ascendancy as ASC

    breach = st.get("pending_breach") or {}
    st["status"] = "shattered"
    st["active"] = False
    st["breaker"] = breach.get("actor_name", "a masked guest")
    st["pending_breach"] = None
    _set_hall_lock(st.get("room_id"), True)

    # Grant the big personal reward if a player broke the pact
    if not breach.get("is_npc") and str(breach.get("actor_key", "")).startswith("#"):
        try:
            cid = int(str(breach["actor_key"]).lstrip("#"))
            breaker_char = ObjectDB.objects.filter(id=cid).first()
            if breaker_char is not None:
                try:
                    from world import shop_economy as SE

                    SE.add_purse(breaker_char, BREAKER_GOLD)
                except Exception:
                    pass
                obj = create_object("typeclasses.items.GameItem", key=BREAKER_ITEM, location=breaker_char)
                obj.db.desc = "A razor-thin obsidian dagger claimed by drawing first blood at the Clover Masquerade."
                obj.db.category = "weapon"
                obj.db.value = 400
                if hasattr(breaker_char, "db"):
                    titles = list(getattr(breaker_char.db, "titles", None) or [])
                    if "Breaker of the Clover Truce" not in titles:
                        titles.append("Breaker of the Clover Truce")
                    breaker_char.db.titles = titles
                    breaker_char.db.realm_title = "Breaker of the Clover Truce"
        except Exception:
            pass

    scr.db.masquerade = st
    ASC.trigger_crisis(kind="great_gathering_brawl", force=True, now=now, script=scr)
    _announce(
        "ALL HELL BREAKS LOOSE! %s shatters the Sacred Truce Pact! Doors seal shut, "
        "every masked faction turns hostile, and the shared boon is lost!"
        % st["breaker"]
    )
    _log_outcome(scr, {
        "timestamp": now,
        "reign_number": st["reign_number"],
        "ruler": st["ruler_name"],
        "outcome": "shattered",
        "breaker": st["breaker"],
        "breaker_is_npc": bool(breach.get("is_npc")),
        "attentive_actions": int(st.get("attentive_actions", 0)),
        "unmasked_count": int(st.get("unmasked_count", 0)),
        "ejected_count": int(st.get("ejected_count", 0)),
        "bribes_paid": int(st.get("bribes_paid", 0)),
    })
    return "shattered"


def _conclude_boon(scr, st, now):
    """Finalize successful truce: grant huge shared boon and return pledged stakes + 50%."""
    from world import ruler_ascendancy as ASC

    st["status"] = "ended"
    st["active"] = False
    _set_hall_lock(st.get("room_id"), False)

    for ckey, att in (st.get("attendees") or {}).items():
        if not str(ckey).startswith("#"):
            continue
        try:
            char = ObjectDB.objects.filter(id=int(str(ckey).lstrip("#"))).first()
            if char is None:
                continue
            pledged = int(att.get("pledged", 0))
            payout = BOON_GOLD + int(round(pledged * 1.5))
            try:
                from world import shop_economy as SE

                SE.add_purse(char, payout)
            except Exception:
                pass
            if hasattr(char, "db"):
                titles = list(getattr(char.db, "titles", None) or [])
                if "Keeper of the Velvet Truce" not in titles:
                    titles.append("Keeper of the Velvet Truce")
                char.db.titles = titles
                char.db.realm_title = "Keeper of the Velvet Truce"
            char.msg(
                "The Clover Masquerade concludes without a drop of blood! "
                "You receive %d gold (including pledge dividend) and the title 'Keeper of the Velvet Truce'."
                % payout
            )
        except Exception:
            pass

    scr.db.masquerade = st
    ASC.trigger_crisis(kind="great_gathering_peace", force=True, now=now, script=scr)
    _announce(
        "The Clover Masquerade ends in unbroken peace! Every guest removes their mask "
        "in applause, and the whole realm receives a grand boon of cheaper trade!"
    )
    _log_outcome(scr, {
        "timestamp": now,
        "reign_number": st["reign_number"],
        "ruler": st["ruler_name"],
        "outcome": "boon",
        "breaker": None,
        "breaker_is_npc": False,
        "attentive_actions": int(st.get("attentive_actions", 0)),
        "unmasked_count": int(st.get("unmasked_count", 0)),
        "ejected_count": int(st.get("ejected_count", 0)),
        "bribes_paid": int(st.get("bribes_paid", 0)),
    })
    return "boon"


def npc_defection_probability(guest, st):
    """Compute per-tick NPC defection chance, shifted strongly by player attention."""
    if guest.get("ejected") or guest.get("bribed"):
        return 0.0
    p = float(guest.get("base_tempt", 0.15))
    if guest.get("unmasked"):
        p *= 0.35
    if guest.get("watched"):
        p *= 0.45
    total_pledged = sum(int(a.get("pledged", 0)) for a in (st.get("attendees") or {}).values())
    if total_pledged > 0:
        p *= max(0.30, 1.0 - (total_pledged / 1000.0))
    # Scale per-minute tick so careless balls often break and attentive balls mostly hold
    return max(0.0, min(0.50, p * 0.25))


def tick_masquerade(now=None, script=None, rng=None):
    """Advance an active masquerade by one tick."""
    from world import ruler_ascendancy as ASC

    scr = script or ASC.ensure_ascendancy_script()
    st = get_masquerade(script=scr)
    if not st or not st.get("active"):
        return None
    now = float(now if now is not None else time.time())
    r = rng or random

    # Check if an unanswered warning window expired -> shatter!
    if st.get("status") == "warning":
        breach = st.get("pending_breach") or {}
        if now >= float(breach.get("expires_at", 0.0)):
            return _shatter_truce(scr, st, now)
        return "warning"

    # Check if ball reached natural end without bloodshed -> huge boon!
    if now >= float(st.get("ends_at", now)):
        return _conclude_boon(scr, st, now)

    # Otherwise, NPC guests weigh the Prisoner's Dilemma temptation
    for guest in st.get("guests") or []:
        chance = npc_defection_probability(guest, st)
        if chance > 0 and r.random() < chance:
            attempt_breach(npc_guest=guest, now=now, script=scr)
            return "warning"
    return "truce"


def render_masquerade_status(char=None, now=None, script=None):
    st = get_masquerade(script=script)
    if not st or not st.get("active"):
        return "No masquerade ball is currently underway."
    now = float(now if now is not None else time.time())
    mins = max(1, int((float(st["ends_at"]) - now + 59) // 60))
    lines = [
        "=== THE CLOVER MASQUERADE ===",
        "Host: %s" % st["ruler_name"],
        "Pact: %s (%d min left)" % (st["status"].upper(), mins),
        "Temptation: %s + %d gold" % (BREAKER_ITEM, BREAKER_GOLD),
        "Masked guests:",
    ]
    for g in st["guests"]:
        if g.get("ejected"):
            continue
        label = "%s [%s]" % (g["name"], g["role"]) if g["unmasked"] else g["mask"]
        flags = []
        if g.get("watched"):
            flags.append("watched")
        if g.get("bribed"):
            flags.append("bribed")
        suffix = " (%s)" % ", ".join(flags) if flags else ""
        lines.append("  %s: %s%s" % (g["id"], label, suffix))
    lines.append("Cmds: join, watch, unmask <id>,")
    lines.append("  eject <id>, bribe <id>, pledge <gp>,")
    lines.append("  subdue, strike")
    return "\n".join(lines)
