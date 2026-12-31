"""
HOLM Ruler Ascendancy World Events (Evennia-native DefaultScript).

When a ruler is crowned, a slow-burning diplomatic and political ascendancy arc
begins as an Evennia DefaultScript state machine. Tension rises with time and
player actions, driving escalating world effects (town criers, NPC gossip,
price shifts, curfews, and 1-hour hard-capped crises such as ferry strikes,
shop closures, guard withdrawals, riots, and harbour blockades).

Players pick a side (the people, the ruler, or the rival claimant) via commands
or EvMenu NPC conversations and perform actions that decide the reign's outcome:
  - ruler wins:  the throne stabilises
  - people win:  a civic charter reform passes
  - rival wins:  the rival is crowned, launching a new reign arc

Coordination interface for town reputation (BBSB-312), ferries, and shops:
  - get_ruler(town=None)
  - on_coronation(ruler=None, town=None, reason="coronation", archetype=None, announced=True)
  - is_ferry_strike(town=None)
  - is_shops_closed(town=None)
  - is_curfew_active(town=None)
  - is_guards_withdrawn(town=None)
  - shop_price_multiplier(town=None)
  - npc_gossip_line(town=None)
  - town_crier_line(town=None)

Zero em dashes or en dashes.
"""

from __future__ import annotations

from collections.abc import Mapping

import random
import time

from evennia.objects.models import ObjectDB
from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_object, create_script
from evennia.utils.search import search_script

from world import ruler_archetypes as RA

SCRIPT_KEY = "holm_ruler_ascendancy"
CROWN_CHANNEL_KEY = "Crown"
CROWN_COLOR = "|y"

# Pacing defaults (seconds)
DEFAULT_TICK_INTERVAL = 60
DEFAULT_CRISIS_COOLDOWN = 7200       # At most one crisis every 2 hours
DEFAULT_REIGN_MIN_DURATION = 21600   # 6 hours before decisive score ends reign
DEFAULT_REIGN_MAX_DURATION = 172800  # 48 hours maximum reign length
DEFAULT_ACTION_COOLDOWN = 120        # 2 minutes between player political actions
DEFAULT_TENSION_DRIFT_PER_HOUR = 2.0 # Slow ambient rise in tension
DECISIVE_SCORE = 100

# Hard maximum duration for any world-disrupting crisis (1 hour real time)
HARD_MAX_EFFECT_DURATION = 3600

EFFECT_SPECS = {
    "ferry_strike": {
        "label": "Ferry Strike",
        "duration": 3600,
        "blocks_ferries": True,
        "blocks_shops": False,
        "price_mult": 1.05,
        "reason": "The island ferrymen have tied up their hulls on strike.",
        "start_msg": (
            "Ferry crews across the archipelago have tied up their boats in protest "
            "against %s. Ferries will not sail for up to one hour."
        ),
        "end_msg": (
            "The ferrymen untie their mooring lines and return to the tillers. "
            "Island ferries are sailing again."
        ),
    },
    "shop_strike": {
        "label": "Shopkeepers' Lockout",
        "duration": 3600,
        "blocks_ferries": False,
        "blocks_shops": True,
        "price_mult": 1.0,
        "reason": "Merchants have bolted their shutters in a town-wide strike.",
        "start_msg": (
            "Shopkeepers across the realm have bolted their shutters in protest "
            "against %s. Shops are closed for up to one hour."
        ),
        "end_msg": (
            "Wooden shutter bars lift along the market lanes. "
            "Merchants have reopened their doors."
        ),
    },
    "guard_withdrawal": {
        "label": "Watch Walkout",
        "duration": 3600,
        "blocks_ferries": False,
        "blocks_shops": False,
        "price_mult": 1.10,
        "guards_withdrawn": True,
        "reason": "The town watch has hung up its badges and withdrawn from patrol.",
        "start_msg": (
            "Unpaid watchmen have walked off patrol under %s. "
            "Streets are unguarded for up to one hour."
        ),
        "end_msg": (
            "The watchmen buckle their belts and resume regular patrols."
        ),
    },
    "curfew": {
        "label": "Palace Curfew",
        "duration": 2400,
        "blocks_ferries": False,
        "blocks_shops": False,
        "price_mult": 1.12,
        "curfew": True,
        "reason": "A palace curfew keeps lanterns dimmed and prices steep.",
        "start_msg": (
            "%s has declared a strict curfew across the town squares. "
            "Prices rise and criers warn citizens indoors for forty minutes."
        ),
        "end_msg": (
            "The curfew bells fall silent and the market lanes clear."
        ),
    },
    "riot": {
        "label": "Market Square Riot",
        "duration": 2400,
        "blocks_ferries": False,
        "blocks_shops": False,
        "price_mult": 1.25,
        "reason": "Crowds choke the market square and merchants hike prices.",
        "start_msg": (
            "Crowds have poured into the square over the policies of %s. "
            "Market prices surge as stalls scramble to stay stocked."
        ),
        "end_msg": (
            "The crowds disperse from the square and stall prices settle back."
        ),
    },
    "old_ways_restoration": {
        "label": "Restoration of the Old Ways",
        "duration": 3600,
        "blocks_ferries": False,
        "blocks_shops": True,
        "price_mult": 1.22,
        "reason": "Forsooth, modern stalls are shuttered by royal decree for the Restoration of the Old Ways.",
        "start_msg": (
            "%s proclaims the Restoration of the Old Ways! Verily, modern shops are "
            "shuttered and novelty wares taxed for up to one hour."
        ),
        "end_msg": (
            "The royal beadles pack away their ancient measuring rods. "
            "Modern shops unbolt their shutters and trade resumes."
        ),
    },
    "great_gathering": {
        "label": "The Great Gathering",
        "duration": 1800,
        "blocks_ferries": False,
        "blocks_shops": False,
        "price_mult": 0.95,
        "reason": "The Great Gathering fills the square with rival factions, guilds, and warm lentil soup.",
        "start_msg": (
            "%s opens the Great Gathering! Rival factions, guilds, and the rival claimant "
            "are all invited to the square. Escort guests to help peace hold, or sabotage the punch."
        ),
        "end_msg": (
            "The Great Gathering draws to a close as the lanterns flicker over the square."
        ),
    },
    "great_gathering_peace": {
        "label": "Great Gathering Accord",
        "duration": 3600,
        "blocks_ferries": False,
        "blocks_shops": False,
        "price_mult": 0.85,
        "ferry_discount": 0.5,
        "reason": "The Great Gathering succeeded! Shops are 15% cheaper and ferrymen sail in high spirits.",
        "start_msg": (
            "Against all odds, the Great Gathering of %s succeeds! Rival factions toast in peace: "
            "shops cut prices by 15%% and travellers enjoy smooth ferries for one hour."
        ),
        "end_msg": (
            "The glow of the Great Gathering fades and shop prices return to normal."
        ),
    },
    "great_gathering_brawl": {
        "label": "Great Gathering Brawl",
        "duration": 3600,
        "blocks_ferries": False,
        "blocks_shops": False,
        "price_mult": 1.22,
        "reason": "Someone spiked the punch at the Great Gathering and a famous brawl swept the square.",
        "start_msg": (
            "Disaster at the Great Gathering of %s! Someone spiked the herbal punch and a legendary "
            "brawl erupts across the square. Prices jump and unrest spreads for up to one hour."
        ),
        "end_msg": (
            "Benches are uprighted in the square and the Great Gathering brawl finally cools."
        ),
    },
    "blockade": {
        "label": "Harbour Blockade",
        "duration": 3600,
        "blocks_ferries": True,
        "blocks_shops": False,
        "price_mult": 1.18,
        "reason": "Chains and protest barges block the harbour mouth.",
        "start_msg": (
            "Protest barges and harbour chains have sealed the docks under %s. "
            "Ferries are halted and prices climb for up to one hour."
        ),
        "end_msg": (
            "The harbour chains drop back into the silt and the docks reopen."
        ),
    },
}

VALID_SIDES = ("people", "ruler", "rival")

SIDE_LABELS = {
    "people": "The People",
    "ruler": "The Crown",
    "rival": "The Rival Claimant",
}

SIDE_ACTIONS = {
    "people": {
        "deliver": {
            "label": "Deliver goods to strikers",
            "points": 10,
            "tension_delta": -4.0,
            "desc": "Carry bread, lantern oil, and dry boots to striking workers.",
            "msg": (
                "You haul supplies down the back lane to the strikers. "
                "Grateful dockhands chalk your name on the tally board."
            ),
        },
        "petition": {
            "label": "Rally guild workers",
            "points": 8,
            "tension_delta": 3.0,
            "desc": "Collect guild signatures demanding a fair charter.",
            "msg": (
                "You gather fresh marks on the guild petition outside the square. "
                "Two clerks hurry past without meeting your eye."
            ),
        },
        "expose": {
            "label": "Investigate palace ledgers",
            "points": 12,
            "tension_delta": 5.0,
            "desc": "Trace wax seals and hidden payrolls behind street unrest.",
            "msg": (
                "You compare torn wax seals from the alley against palace tallies "
                "and pass the proof to the guild stewards."
            ),
        },
    },
    "ruler": {
        "escort": {
            "label": "Escort tax collectors",
            "points": 10,
            "tension_delta": -6.0,
            "desc": "Walk the excise clerks safely through the market lanes.",
            "msg": (
                "You walk the tax collectors past a silent crowd. "
                "The ledgers balance and the clerk notes your service."
            ),
        },
        "patrol": {
            "label": "Keep order in the square",
            "points": 8,
            "tension_delta": -5.0,
            "desc": "Stand watch by the fountain and quiet rowdy pickets.",
            "msg": (
                "You steady the crowd near the fountain and keep the lane clear. "
                "The palace steward marks you down as reliable."
            ),
        },
        "inform": {
            "label": "Report dissidents to the clerk",
            "points": 11,
            "tension_delta": 2.0,
            "desc": "Deliver names and meeting times to the palace secretariat.",
            "msg": (
                "You slide a folded list under the secretariat door. "
                "A polite voice thanks you from the other side."
            ),
        },
    },
    "rival": {
        "spy": {
            "label": "Spy on court timetables",
            "points": 10,
            "tension_delta": 4.0,
            "desc": "Track vanished courtiers and palace courier routes.",
            "msg": (
                "You shadow a palace courier to the wharf and copy the schedule "
                "for the rival's agents."
            ),
        },
        "sabotage": {
            "label": "Disrupt supply wagons",
            "points": 12,
            "tension_delta": 8.0,
            "desc": "Loosen axle pins on royal toll carts before dawn.",
            "msg": (
                "A royal toll cart loses a wheel outside the south gate. "
                "The rival's faction gains ground while clerks scramble."
            ),
        },
        "bribe": {
            "label": "Sway harbour captains",
            "points": 9,
            "tension_delta": 5.0,
            "desc": "Pass silver and promises to undecided wharf masters.",
            "msg": (
                "You buy a quiet round for three wharf masters and leave "
                "the rival's seal beside the tankards."
            ),
        },
    },
}

_CORONATION_LISTENERS = []


def register_coronation_listener(callback):
    """Register a callable(ruler_dict, town, reason) invoked on coronation."""
    if callable(callback) and callback not in _CORONATION_LISTENERS:
        _CORONATION_LISTENERS.append(callback)


# ======================================================================
# Channel & broadcast helpers
# ======================================================================

def _announce_crown(text):
    """Announce a major political beat on the Crown channel (named colour allowed)."""
    msg = "%s[Crown]|n %s" % (CROWN_COLOR, text)
    sent = False
    try:
        from evennia.comms.models import ChannelDB

        chan = ChannelDB.objects.filter(db_key__iexact=CROWN_CHANNEL_KEY).first()
        if chan is not None:
            chan.msg(text, header="%s[Crown]|n " % CROWN_COLOR)
            sent = True
    except Exception:
        pass
    if not sent:
        try:
            from evennia.server.sessionhandler import SESSION_HANDLER

            for sess in SESSION_HANDLER.get_sessions():
                try:
                    sess.msg(msg)
                except Exception:
                    pass
        except Exception:
            pass
    return msg


def _notify_char(char, text):
    if char is not None and hasattr(char, "msg"):
        try:
            char.msg(text)
        except Exception:
            pass


# ======================================================================
# Script lifecycle & state helpers
# ======================================================================

def _find_script():
    found = search_script(SCRIPT_KEY)
    return found[0] if found else None


def _phase_for_tension(tension):
    t = float(tension)
    if t >= 75.0:
        return "crisis"
    if t >= 50.0:
        return "unrest"
    if t >= 25.0:
        return "grumbling"
    return "honeymoon"


def _act_for_tension(tension):
    t = float(tension)
    if t >= 85.0:
        return 4
    if t >= 65.0:
        return 3
    if t >= 45.0:
        return 2
    if t >= 20.0:
        return 1
    return 0


def _prune_expired_effects(script, now=None, announce=True):
    """Remove any crisis effect past its expires_at or hard maximum cap."""
    now = float(now if now is not None else time.time())
    effects = list(getattr(script.db, "active_effects", None) or [])
    kept = []
    expired = []
    for eff in effects:
        started = float(eff.get("started_at", now))
        hard_cap = started + HARD_MAX_EFFECT_DURATION
        expires = min(float(eff.get("expires_at", hard_cap)), hard_cap)
        eff["expires_at"] = expires
        if now >= expires:
            expired.append(eff)
        else:
            kept.append(eff)
    if len(kept) != len(effects):
        script.db.active_effects = kept
        if announce:
            for eff in expired:
                spec = EFFECT_SPECS.get(eff.get("kind", ""), {})
                end_msg = spec.get("end_msg")
                if end_msg:
                    _announce_crown(end_msg)
    return kept


def _init_script_defaults(script, now=None):
    now = float(now if now is not None else time.time())
    if getattr(script.db, "reign_number", None) is None:
        script.db.reign_number = 0
    if getattr(script.db, "history", None) is None:
        script.db.history = []
    if getattr(script.db, "crisis_cooldown", None) is None:
        script.db.crisis_cooldown = DEFAULT_CRISIS_COOLDOWN
    if getattr(script.db, "reign_min_duration", None) is None:
        script.db.reign_min_duration = DEFAULT_REIGN_MIN_DURATION
    if getattr(script.db, "reign_max_duration", None) is None:
        script.db.reign_max_duration = DEFAULT_REIGN_MAX_DURATION
    if getattr(script.db, "action_cooldown", None) is None:
        script.db.action_cooldown = DEFAULT_ACTION_COOLDOWN
    if getattr(script.db, "tension_drift_per_hour", None) is None:
        script.db.tension_drift_per_hour = DEFAULT_TENSION_DRIFT_PER_HOUR
    if getattr(script.db, "last_crisis_at", None) is None:
        script.db.last_crisis_at = 0.0
    if getattr(script.db, "last_tick_at", None) is None:
        script.db.last_tick_at = now
    if getattr(script.db, "last_notice_at", None) is None:
        script.db.last_notice_at = now
    if getattr(script.db, "active_effects", None) is None:
        script.db.active_effects = []
    if not getattr(script.db, "ruler", None):
        on_coronation(announced=False, now=now, script=script)


class AscendancyScript(DefaultScript):
    """Persistent Evennia DefaultScript driving ruler ascendancy arcs."""

    def at_script_creation(self):
        self.key = SCRIPT_KEY
        self.desc = "HOLM ruler ascendancy political state machine and world crises."
        self.interval = DEFAULT_TICK_INTERVAL
        self.persistent = True
        self.repeats = 0
        self.start_delay = True
        _init_script_defaults(self)

    def at_repeat(self):
        tick_ascendancy(script=self)


def ensure_ascendancy_script(interval=None):
    """Idempotently ensure the persistent AscendancyScript exists and is running."""
    scr = _find_script()
    if scr is None:
        scr = create_script(
            "world.ruler_ascendancy.AscendancyScript",
            key=SCRIPT_KEY,
            interval=int(interval or DEFAULT_TICK_INTERVAL),
            persistent=True,
            autostart=True,
        )
    _init_script_defaults(scr)
    if interval is not None and int(interval) >= 10:
        scr.interval = int(interval)
    if not scr.is_active:
        scr.start()
    return scr


# ======================================================================
# Public Coordination Interface (BBSB-312, ferries, shops, guards)
# ======================================================================

def get_ruler(town=None):
    """Return the active ruler dict for a town or the realm.

    If a town-reputation module exposes a town-specific ruler, merges it
    gracefully; otherwise returns the sitting sovereign from AscendancyScript.
    """
    if town:
        for mod_name in ("world.town_reputation", "world.reputation"):
            try:
                mod = __import__(mod_name, fromlist=["get_ruler"])
                fn = getattr(mod, "get_ruler", None)
                if callable(fn):
                    ext = fn(town)
                    if isinstance(ext, Mapping) and ext.get("name"):
                        return dict(ext)
            except Exception:
                pass
    scr = ensure_ascendancy_script()
    ruler = dict(getattr(scr.db, "ruler", None) or {})
    return ruler


def get_rival():
    """Return the active rival claimant dict."""
    scr = ensure_ascendancy_script()
    return dict(getattr(scr.db, "rival", None) or {})


def get_state(now=None):
    """Return a clean snapshot of the current ascendancy state."""
    scr = ensure_ascendancy_script()
    now = float(now if now is not None else time.time())
    effects = _prune_expired_effects(scr, now=now, announce=False)
    ruler = dict(scr.db.ruler or {})
    rival = dict(scr.db.rival or {})
    spec = RA.ARCHETYPES.get(ruler.get("archetype", ""), {})
    acts = spec.get("acts") or []
    act_idx = int(ruler.get("act_index", 0))
    act_title, act_desc = acts[min(act_idx, len(acts) - 1)] if acts else ("", "")
    return {
        "reign_number": int(scr.db.reign_number or 1),
        "ruler": ruler,
        "rival": rival,
        "tension": round(float(scr.db.tension or 0.0), 1),
        "phase": str(scr.db.phase or "honeymoon"),
        "act_index": act_idx,
        "act_title": act_title,
        "act_desc": act_desc,
        "double_cross_revealed": bool(ruler.get("double_cross_revealed", False)),
        "side_scores": dict(scr.db.side_scores or {"people": 0, "ruler": 0, "rival": 0}),
        "active_effects": [
            dict(eff, remaining_seconds=max(0, int(eff["expires_at"] - now)))
            for eff in effects
        ],
        "crowned_at": float(ruler.get("crowned_at", now)),
        "history": list(scr.db.history or []),
    }


def active_effects(town=None, now=None):
    """Return currently active non-expired world effects (auto-pruned)."""
    scr = ensure_ascendancy_script()
    now = float(now if now is not None else time.time())
    effects = _prune_expired_effects(scr, now=now, announce=False)
    out = []
    for eff in effects:
        eff_town = eff.get("town")
        if town and eff_town and str(eff_town).lower() != str(town).lower():
            continue
        item = dict(eff)
        item["remaining_seconds"] = max(0, int(eff["expires_at"] - now))
        out.append(item)
    return out


def is_ferry_strike(town=None, now=None):
    """Return (True, reason_line) if ferries are currently halted by a crisis."""
    for eff in active_effects(town=town, now=now):
        spec = EFFECT_SPECS.get(eff.get("kind", ""), {})
        if spec.get("blocks_ferries"):
            mins = max(1, (eff["remaining_seconds"] + 59) // 60)
            return True, "%s Expect service back within %d min." % (
                eff.get("reason") or spec.get("reason", "The ferries are on strike."),
                mins,
            )
    return False, ""


def is_shops_closed(town=None, now=None):
    """Return (True, reason_line) if shops are closed by a lockout or strike."""
    for eff in active_effects(town=town, now=now):
        spec = EFFECT_SPECS.get(eff.get("kind", ""), {})
        if spec.get("blocks_shops"):
            mins = max(1, (eff["remaining_seconds"] + 59) // 60)
            return True, "%s Shutters should lift within %d min." % (
                eff.get("reason") or spec.get("reason", "Shops are closed on strike."),
                mins,
            )
    return False, ""


def is_curfew_active(town=None, now=None):
    """Return (True, reason_line) if a palace curfew is active."""
    for eff in active_effects(town=town, now=now):
        spec = EFFECT_SPECS.get(eff.get("kind", ""), {})
        if spec.get("curfew"):
            return True, eff.get("reason") or spec.get("reason", "A palace curfew is in force.")
    return False, ""


def is_guards_withdrawn(town=None, now=None):
    """Return (True, reason_line) if town guards have walked off patrol."""
    for eff in active_effects(town=town, now=now):
        spec = EFFECT_SPECS.get(eff.get("kind", ""), {})
        if spec.get("guards_withdrawn"):
            return True, eff.get("reason") or spec.get("reason", "The watch has withdrawn.")
    return False, ""


def shop_price_multiplier(town=None, now=None):
    """Return price multiplier from current ruler style, tension, and crises."""
    scr = ensure_ascendancy_script()
    ruler = getattr(scr.db, "ruler", None) or {}
    mult = float(ruler.get("price_bias", 1.0))
    tension = float(getattr(scr.db, "tension", 0.0) or 0.0)
    if tension >= 50.0:
        mult *= 1.0 + ((tension - 50.0) / 500.0)
    for eff in active_effects(town=town, now=now):
        spec = EFFECT_SPECS.get(eff.get("kind", ""), {})
        mult *= float(spec.get("price_mult", 1.0))
    return round(max(0.80, min(1.40, mult)), 3)



def is_vegan_edict_active(town=None):
    """Return (True, VEGAN_MENU_ITEMS) when the Peacemaker Queen's vegan edict is active."""
    ruler = get_ruler(town=town)
    if ruler.get("archetype") == "peacemaker_queen":
        return True, list(RA.VEGAN_MENU_ITEMS)
    return False, []


def vegan_item_price_multiplier(item_name, town=None):
    """Return price multiplier for meat vs vegan goods under the Peacemaker Queen."""
    active, _ = is_vegan_edict_active(town=town)
    if not active:
        return 1.0
    low = str(item_name or "").lower()
    if any(w in low for w in ("meat", "beef", "pork", "mutton", "steak", "ham", "venison", "sausage", "roast", "bacon")):
        return 1.50
    if any(w in low for w in ("lentil", "herb", "tea", "chickpea", "root", "oat", "bread", "soup", "salad")):
        return 0.85
    return 1.0


def is_outlaw_amnesty_active(town=None):
    """Return True when the sitting ruler grants amnesty to town outlaws."""
    ruler = get_ruler(town=town)
    return ruler.get("archetype") == "peacemaker_queen"


def town_violence_fine(town=None):
    """Return gold fine for starting violence in town under the sitting ruler."""
    ruler = get_ruler(town=town)
    if ruler.get("archetype") == "peacemaker_queen":
        return 10
    return 0


def resolve_great_gathering(now=None, script=None, rng=None):
    """Resolve an active Great Gathering into peace perks or a famous brawl.

    Outcome depends partly on chance and partly on player actions (gathering_harmony).
    """
    scr = script or ensure_ascendancy_script()
    now = float(now if now is not None else time.time())
    r = rng or random
    harmony = float(getattr(scr.db, "gathering_harmony", 0.0) or 0.0)
    # Base 45% chance so her peace attempts genuinely land sometimes and fail sometimes
    success_chance = max(0.10, min(0.90, 0.45 + harmony * 0.015))
    succeeded = r.random() < success_chance

    # Remove the in-progress gathering effect
    effects = [e for e in list(scr.db.active_effects or []) if e.get("kind") != "great_gathering"]
    scr.db.active_effects = effects

    if succeeded:
        set_tension(float(scr.db.tension or 0.0) - 20.0, script=scr, announce_act=False)
        eff = trigger_crisis(kind="great_gathering_peace", force=True, now=now, script=scr, rng=r)
        return "peace", eff
    set_tension(float(scr.db.tension or 0.0) + 15.0, script=scr, announce_act=False)
    eff = trigger_crisis(kind="great_gathering_brawl", force=True, now=now, script=scr, rng=r)
    return "brawl", eff

def npc_gossip_line(town=None, rng=None):
    """Return an uncoloured literary deadpan gossip line for the current reign."""
    scr = ensure_ascendancy_script()
    ruler = getattr(scr.db, "ruler", None) or {}
    has_crisis = bool(active_effects(town=town))
    return RA.pick_gossip_line(
        archetype_key=ruler.get("archetype"),
        crisis_active=has_crisis,
        rng=rng,
    )


def town_crier_line(town=None, rng=None):
    """Return an uncoloured literary deadpan town crier announcement."""
    scr = ensure_ascendancy_script()
    ruler = getattr(scr.db, "ruler", None) or {}
    return RA.pick_crier_line(archetype_key=ruler.get("archetype"), rng=rng)


# ======================================================================
# Coronation & Reign Arc Transitions
# ======================================================================

def on_coronation(
    ruler=None,
    town=None,
    reason="coronation",
    archetype=None,
    announced=True,
    now=None,
    script=None,
    rng=None,
):
    """Start a fresh ascendancy reign arc upon a ruler's coronation."""
    scr = script or ensure_ascendancy_script()
    now = float(now if now is not None else time.time())
    r = rng or random

    prev_ruler = dict(getattr(scr.db, "ruler", None) or {})
    exclude_names = (prev_ruler.get("name", ""),) if prev_ruler else ()
    exclude_arch = (prev_ruler.get("archetype", ""),) if (prev_ruler and not archetype and not ruler) else ()

    if isinstance(ruler, Mapping) and ruler.get("name"):
        arch_key = ruler.get("archetype") or archetype
        if arch_key not in RA.ARCHETYPES:
            arch_key = r.choice(RA.ARCHETYPE_KEYS)
        base = RA.build_ruler_profile(archetype_key=arch_key, rng=r)
        base.update({k: v for k, v in ruler.items() if v is not None})
        new_ruler = base
    else:
        new_ruler = RA.build_ruler_profile(
            archetype_key=archetype,
            rng=r,
            exclude_names=exclude_names,
            exclude_archetypes=exclude_arch,
        )

    new_ruler["crowned_at"] = now
    new_ruler["act_index"] = 0
    new_ruler["double_cross_revealed"] = False
    new_ruler["town"] = town or "Valenholm"
    new_rival = RA.build_rival_profile(new_ruler, rng=r)

    scr.db.reign_number = int(getattr(scr.db, "reign_number", 0) or 0) + 1
    scr.db.ruler = new_ruler
    scr.db.rival = new_rival
    scr.db.tension = 5.0
    scr.db.phase = "honeymoon"
    scr.db.side_scores = {"people": 0, "ruler": 0, "rival": 0}
    scr.db.player_records = {}
    scr.db.active_effects = []
    scr.db.gathering_harmony = 0.0
    scr.db.last_tick_at = now
    scr.db.last_notice_at = now

    if announced:
        spec = RA.ARCHETYPES.get(new_ruler["archetype"], {})
        coronation_line = spec.get("coronation_line", "%s takes the throne.") % new_ruler["name"]
        _announce_crown(
            "Reign #%d begins: %s (%s) is crowned! %s Rival claimant %s %s."
            % (
                scr.db.reign_number,
                new_ruler["name"],
                new_ruler["label"],
                coronation_line,
                new_rival["name"],
                new_rival["claim"],
            )
        )

    for listener in list(_CORONATION_LISTENERS):
        try:
            listener(dict(new_ruler), town, reason)
        except Exception:
            pass

    return new_ruler


def trigger_crisis(kind=None, duration=None, town=None, force=False, now=None, script=None, rng=None):
    """Start a time-capped world crisis (max 1 hour real time)."""
    scr = script or ensure_ascendancy_script()
    now = float(now if now is not None else time.time())
    r = rng or random
    _prune_expired_effects(scr, now=now, announce=True)
    try:
        from world import ruler_masquerade as MASQ

        MASQ.tick_masquerade(now=now, script=scr, rng=r)
    except Exception:
        pass

    cooldown = float(getattr(scr.db, "crisis_cooldown", DEFAULT_CRISIS_COOLDOWN) or DEFAULT_CRISIS_COOLDOWN)
    last_crisis = float(getattr(scr.db, "last_crisis_at", 0.0) or 0.0)
    if not force and last_crisis > 0 and (now - last_crisis) < cooldown:
        return None

    ruler = dict(scr.db.ruler or {})
    if kind not in EFFECT_SPECS:
        preferred = list(ruler.get("preferred_crises") or [])
        pool = [k for k in preferred if k in EFFECT_SPECS] or list(EFFECT_SPECS.keys())
        kind = r.choice(pool)

    spec = EFFECT_SPECS[kind]
    dur = int(duration if duration is not None else spec["duration"])
    dur = max(30, min(HARD_MAX_EFFECT_DURATION, dur))
    eff = {
        "kind": kind,
        "label": spec["label"],
        "town": town,
        "started_at": now,
        "expires_at": now + dur,
        "max_duration": dur,
        "reason": spec["reason"],
    }
    effects = [e for e in list(scr.db.active_effects or []) if e.get("kind") != kind]
    effects.append(eff)
    scr.db.active_effects = effects
    scr.db.last_crisis_at = now
    scr.db.phase = "crisis"

    msg = spec["start_msg"] % ruler.get("name", "the throne")
    _announce_crown(msg)
    return eff


def clear_crises(script=None, announce=True):
    """Clear all active crisis effects immediately."""
    scr = script or ensure_ascendancy_script()
    had = list(getattr(scr.db, "active_effects", None) or [])
    scr.db.active_effects = []
    if had and announce:
        _announce_crown("Order is restored across the docks and market lanes.")
    return len(had)


def set_tension(value, script=None, announce_act=True):
    """Set world tension (0-100) and advance storyline acts when crossed."""
    scr = script or ensure_ascendancy_script()
    old_tension = float(getattr(scr.db, "tension", 0.0) or 0.0)
    new_tension = max(0.0, min(100.0, float(value)))
    scr.db.tension = new_tension
    scr.db.phase = _phase_for_tension(new_tension)

    ruler = dict(scr.db.ruler or {})
    old_act = int(ruler.get("act_index", 0))
    new_act = max(old_act, _act_for_tension(new_tension))
    if new_act > old_act:
        ruler["act_index"] = new_act
        if ruler.get("archetype") == "calculating_lord" and new_act >= 4 and not ruler.get("double_cross_revealed"):
            ruler["double_cross_revealed"] = True
            if announce_act:
                _announce_crown(
                    "The double-cross breaks open! Palace seals are found on the rebel "
                    "payroll under %s. Pawns on every side now see the board."
                    % ruler.get("name", "the Calculating Lord")
                )
        scr.db.ruler = ruler
        spec = RA.ARCHETYPES.get(ruler.get("archetype", ""), {})
        acts = spec.get("acts") or []
        if announce_act and new_act < len(acts):
            act_title, act_desc = acts[new_act]
            _announce_crown(
                "%s (%s): %s" % (ruler.get("storyline_title", "The Reign"), act_title, act_desc)
            )
    return old_tension, new_tension


# ======================================================================
# Player Side Choice, Political Actions & Standing
# ======================================================================

def _char_key(char):
    dbref = getattr(char, "dbref", None)
    if dbref:
        return str(dbref)
    return str(getattr(char, "id", getattr(char, "key", id(char))))


def get_player_record(char, script=None):
    scr = script or ensure_ascendancy_script()
    records = dict(getattr(scr.db, "player_records", None) or {})
    key = _char_key(char)
    rec = dict(records.get(key) or {})
    if not rec:
        rec = {
            "name": getattr(char, "key", "Adventurer"),
            "side": None,
            "points": 0,
            "actions": 0,
            "last_action_at": 0.0,
            "revealed_scheme": False,
        }
    return rec


def choose_side(char, side, script=None):
    """Align a player with 'people', 'ruler', or 'rival'."""
    side = str(side or "").strip().lower()
    if side in ("crown", "king", "queen", "throne"):
        side = "ruler"
    elif side in ("citizens", "strikers", "town"):
        side = "people"
    elif side in ("claimant", "usurper", "pretender"):
        side = "rival"
    if side not in VALID_SIDES:
        return False, "Choose one of: people, ruler, or rival."

    scr = script or ensure_ascendancy_script()
    records = dict(getattr(scr.db, "player_records", None) or {})
    key = _char_key(char)
    rec = get_player_record(char, script=scr)
    old_side = rec.get("side")
    rec["name"] = getattr(char, "key", "Adventurer")
    rec["side"] = side
    records[key] = rec
    scr.db.player_records = records

    ruler = dict(scr.db.ruler or {})
    rival = dict(scr.db.rival or {})
    if side == "people":
        line = "You side with %s against the court's games." % SIDE_LABELS[side]
    elif side == "ruler":
        line = "You pledge your hand to %s (%s)." % (ruler.get("name", "the Crown"), SIDE_LABELS[side])
    else:
        line = "You throw in with rival claimant %s (%s)." % (rival.get("name", "the Rival"), SIDE_LABELS[side])
    if old_side and old_side != side:
        line += " Word travels quickly that you left %s." % SIDE_LABELS[old_side]
    return True, line


def perform_action(char, action_key=None, now=None, script=None):
    """Execute a political action for the player's chosen side."""
    scr = script or ensure_ascendancy_script()
    now = float(now if now is not None else time.time())
    rec = get_player_record(char, script=scr)
    side = rec.get("side")
    if side not in VALID_SIDES:
        return False, "Pick a side first with: realm side <people|ruler|rival>"

    _raw_cd = getattr(scr.db, "action_cooldown", None)
    cooldown = float(DEFAULT_ACTION_COOLDOWN if _raw_cd is None else _raw_cd)
    last_at = float(rec.get("last_action_at", 0.0) or 0.0)
    if last_at > 0 and (now - last_at) < cooldown:
        wait = int(cooldown - (now - last_at)) + 1
        return False, "Easy there. Wait %d seconds before your next political move." % wait

    actions = SIDE_ACTIONS[side]
    if not action_key:
        action_key = next(iter(actions.keys()))
    else:
        action_key = str(action_key).strip().lower()
    if action_key not in actions:
        valid = ", ".join(actions.keys())
        return False, "Unknown action for %s. Try: %s." % (SIDE_LABELS[side], valid)

    spec = actions[action_key]
    points = int(spec["points"])
    tension_delta = float(spec["tension_delta"])
    ruler = dict(scr.db.ruler or {})
    extra_note = ""

    # Calculating Lord signature twist: before the double-cross is exposed,
    # unexamined rebel or rival moves secretly feed the Lord's ledger unless
    # a player investigates ('expose' or 'spy') and uncovers the palace seal.
    if ruler.get("archetype") == "calculating_lord" and not ruler.get("double_cross_revealed"):
        if action_key in ("expose", "spy"):
            ruler["double_cross_revealed"] = True
            scr.db.ruler = ruler
            rec["revealed_scheme"] = True
            points += 8
            extra_note = (
                " You spot the palace wax seal stamped inside the rebel payroll! "
                "The Calculating Lord's fake rebellion is exposed across the realm."
            )
            _announce_crown(
                "%s has exposed the palace seal on the rebel payroll! %s was "
                "funding both sides of the street quarrel all along."
                % (getattr(char, "key", "An adventurer"), ruler.get("name", "the Calculating Lord"))
            )
        elif side in ("people", "rival"):
            scores = dict(scr.db.side_scores or {"people": 0, "ruler": 0, "rival": 0})
            scores["ruler"] = int(scores.get("ruler", 0)) + 4
            scr.db.side_scores = scores
            extra_note = (
                " Strangely, the rebel quartermaster's coin looks freshly minted "
                "at the palace. Someone may be playing both sides."
            )

    # Peacemaker Queen Great Gathering: player actions sway harmony vs brawl odds
    if ruler.get("archetype") == "peacemaker_queen":
        harmony = float(getattr(scr.db, "gathering_harmony", 0.0) or 0.0)
        if side in ("ruler", "people") and action_key in ("escort", "patrol", "deliver", "petition"):
            harmony += points
            extra_note += " Your calm hand raises the odds of peace at the Great Gathering."
        elif side == "rival" and action_key in ("sabotage", "spy", "bribe"):
            harmony -= points
            extra_note += " Someone quietly spikes the herbal punch before the Great Gathering."
        scr.db.gathering_harmony = harmony

    # Update aggregate side scores and player standing
    scores = dict(scr.db.side_scores or {"people": 0, "ruler": 0, "rival": 0})
    scores[side] = int(scores.get(side, 0)) + points
    scr.db.side_scores = scores

    rec["name"] = getattr(char, "key", "Adventurer")
    rec["points"] = int(rec.get("points", 0)) + points
    rec["actions"] = int(rec.get("actions", 0)) + 1
    rec["last_action_at"] = now

    records = dict(getattr(scr.db, "player_records", None) or {})
    records[_char_key(char)] = rec
    scr.db.player_records = records

    # Persist per-player faction standing on the character
    if hasattr(char, "db"):
        standing = dict(getattr(char.db, "faction_standing", None) or {})
        standing[side] = int(standing.get(side, 0)) + points
        char.db.faction_standing = standing

    # Shift tension
    set_tension(float(scr.db.tension or 0.0) + tension_delta, script=scr, announce_act=True)

    # Calming actions during a crisis shave time off active crisis timers
    if tension_delta < 0 and active_effects(now=now):
        effects = list(scr.db.active_effects or [])
        for eff in effects:
            eff["expires_at"] = max(now + 10, float(eff["expires_at"]) - 180)
        scr.db.active_effects = effects
        extra_note += " Your efforts ease the crisis by a few minutes."

    return True, "%s (+%d %s standing)%s" % (spec["msg"], points, SIDE_LABELS[side], extra_note)


# ======================================================================
# Reign Resolution & Scaled Rewards
# ======================================================================

def _grant_rewards(scr, winner, ruler, rival):
    """Distribute gold, titles, unique items, and reputation scaled by contribution."""
    records = dict(getattr(scr.db, "player_records", None) or {})
    rewarded = []
    title_key = "reward_title_%s" % winner
    win_title = ruler.get(title_key) or "Veteran of the Ascendancy"
    item_name = ruler.get("reward_item") or "a stamped realm seal"

    for dbref, rec in records.items():
        pts = int(rec.get("points", 0))
        if pts <= 0:
            continue
        won = rec.get("side") == winner
        gold = max(25, pts * (12 if won else 5))
        char = None
        try:
            if str(dbref).startswith("#"):
                char = ObjectDB.objects.filter(id=int(str(dbref).lstrip("#"))).first()
        except Exception:
            char = None
        if char is None:
            continue

        # Gold reward
        try:
            from world import shop_economy as SE

            SE.add_purse(char, gold)
        except Exception:
            if hasattr(char, "db"):
                char.db.gold = int(getattr(char.db, "gold", 0) or 0) + gold

        # Reputation / standing bonus
        if hasattr(char, "db"):
            standing = dict(getattr(char.db, "faction_standing", None) or {})
            standing[winner] = int(standing.get(winner, 0)) + (pts if won else pts // 2)
            char.db.faction_standing = standing

        # Title reward for winning contributors
        awarded_title = None
        if won and pts >= 10 and hasattr(char, "db"):
            titles = list(getattr(char.db, "titles", None) or [])
            if win_title not in titles:
                titles.append(win_title)
            char.db.titles = titles
            char.db.realm_title = win_title
            awarded_title = win_title

        # Unique commemorative item for strong contributors
        awarded_item = None
        if won and pts >= 15:
            try:
                obj = create_object("typeclasses.items.GameItem", key=item_name, location=char)
                obj.db.desc = (
                    "A keepsake from Reign #%d under %s, awarded for decisive "
                    "service to %s."
                    % (int(scr.db.reign_number or 1), ruler.get("name", "the Crown"), SIDE_LABELS[winner])
                )
                obj.db.category = "keepsake"
                obj.db.value = max(50, pts * 4)
                awarded_item = item_name
            except Exception:
                pass

        parts = ["You receive %d gold" % gold]
        if awarded_title:
            parts.append("the title '%s'" % awarded_title)
        if awarded_item:
            parts.append(awarded_item)
        _notify_char(
            char,
            "Reign #%d concludes (%s prevails). %s."
            % (int(scr.db.reign_number or 1), SIDE_LABELS[winner], ", ".join(parts)),
        )
        rewarded.append({"name": char.key, "gold": gold, "title": awarded_title, "item": awarded_item})
    return rewarded


def resolve_reign(force_winner=None, now=None, script=None, rng=None):
    """Resolve the current reign arc, grant rewards, and launch the next reign."""
    scr = script or ensure_ascendancy_script()
    now = float(now if now is not None else time.time())
    ruler = dict(scr.db.ruler or {})
    rival = dict(scr.db.rival or {})
    scores = dict(scr.db.side_scores or {"people": 0, "ruler": 0, "rival": 0})

    if force_winner in VALID_SIDES:
        winner = force_winner
    else:
        best_score = max(int(scores.get(s, 0)) for s in VALID_SIDES)
        if best_score <= 0:
            winner = "ruler"
        else:            winner = max(VALID_SIDES, key=lambda s: int(scores.get(s, 0)))

    clear_crises(script=scr, announce=False)
    rewarded = _grant_rewards(scr, winner, ruler, rival)

    outcome_labels = {
        "ruler": "Ruler Stabilises",
        "people": "Charter Reform",
        "rival": "Rival Crowned",
    }
    outcome = outcome_labels[winner]

    hist = list(getattr(scr.db, "history", None) or [])
    hist.append({
        "reign_number": int(scr.db.reign_number or 1),
        "ruler": ruler.get("name", "Unknown"),
        "archetype": ruler.get("label", ""),
        "rival": rival.get("name", "Unknown"),
        "winner": winner,
        "outcome": outcome,
        "scores": dict(scores),
        "ended_at": now,
    })
    scr.db.history = hist[-20:]

    if winner == "ruler":
        _announce_crown(
            "Reign #%d ends: %s stabilises the throne! Loyalists collect their "
            "rewards before the succession bell rings anew."
            % (int(scr.db.reign_number or 1), ruler.get("name", "The Crown"))
        )
        new_ruler = on_coronation(reason="succession", announced=True, now=now, script=scr, rng=rng)
    elif winner == "people":
        _announce_crown(
            "Reign #%d ends in Charter Reform! The people force %s to sign a "
            "new civic charter, clearing the court for a fresh sovereign."
            % (int(scr.db.reign_number or 1), ruler.get("name", "the Crown"))
        )
        new_ruler = on_coronation(reason="charter_reform", announced=True, now=now, script=scr, rng=rng)
    else:
        _announce_crown(
            "Reign #%d ends: rival claimant %s seizes the throne from %s!"
            % (
                int(scr.db.reign_number or 1),
                rival.get("name", "The Rival"),
                ruler.get("name", "the Crown"),
            )
        )
        new_ruler = on_coronation(
            ruler=rival,
            reason="rival_victory",
            announced=True,
            now=now,
            script=scr,
            rng=rng,
        )

    return {
        "winner": winner,
        "outcome": outcome,
        "rewarded": rewarded,
        "next_ruler": new_ruler,
    }


# ======================================================================
# Periodic State Machine Tick
# ======================================================================

def tick_ascendancy(now=None, script=None, rng=None):
    """Advance the ascendancy state machine by one tick."""
    scr = script or ensure_ascendancy_script()
    now = float(now if now is not None else time.time())
    r = rng or random

    _prune_expired_effects(scr, now=now, announce=True)
    try:
        from world import ruler_masquerade as MASQ

        MASQ.tick_masquerade(now=now, script=scr, rng=r)
    except Exception:
        pass

    last_tick = float(getattr(scr.db, "last_tick_at", now) or now)
    elapsed = max(0.0, now - last_tick)
    scr.db.last_tick_at = now

    drift_per_hr = float(getattr(scr.db, "tension_drift_per_hour", DEFAULT_TENSION_DRIFT_PER_HOUR) or 0.0)
    if elapsed > 0 and drift_per_hr > 0:
        delta = (elapsed / 3600.0) * drift_per_hr
        set_tension(float(scr.db.tension or 0.0) + delta, script=scr, announce_act=True)

    last_notice = float(getattr(scr.db, "last_notice_at", 0.0) or 0.0)
    if (now - last_notice) >= 1200:
        scr.db.last_notice_at = now
        ruler = dict(scr.db.ruler or {})
        if ruler.get("archetype") == "calculating_lord":
            _announce_crown(r.choice(RA.CALCULATING_LORD_NOTICES))
        elif ruler.get("archetype") == "old_ways_snob":
            _announce_crown(r.choice(RA.OLD_WAYS_PROCLAMATIONS))
        elif ruler.get("archetype") == "peacemaker_queen":
            _announce_crown(r.choice(RA.PEACEMAKER_PROCLAMATIONS))
        elif float(scr.db.tension or 0.0) >= 25.0:
            _announce_crown(town_crier_line(rng=r))

    if float(scr.db.tension or 0.0) >= 75.0 and not active_effects(now=now):
        ruler_cur = dict(scr.db.ruler or {})
        if ruler_cur.get("archetype") == "peacemaker_queen":
            from world import ruler_masquerade as MASQ

            ms = MASQ.get_masquerade(script=scr)
            if not ms or not ms.get("active"):
                MASQ.start_masquerade(now=now, script=scr, rng=r)
        else:
            trigger_crisis(force=False, now=now, script=scr, rng=r)

    ruler = dict(scr.db.ruler or {})
    crowned_at = float(ruler.get("crowned_at", now))
    age = now - crowned_at
    min_dur = float(getattr(scr.db, "reign_min_duration", DEFAULT_REIGN_MIN_DURATION) or DEFAULT_REIGN_MIN_DURATION)
    max_dur = float(getattr(scr.db, "reign_max_duration", DEFAULT_REIGN_MAX_DURATION) or DEFAULT_REIGN_MAX_DURATION)
    scores = dict(scr.db.side_scores or {"people": 0, "ruler": 0, "rival": 0})
    top_score = max(int(scores.get(s, 0)) for s in VALID_SIDES)

    if age >= max_dur or (age >= min_dur and top_score >= DECISIVE_SCORE):
        resolve_reign(now=now, script=scr, rng=r)


# ======================================================================
# Compact Mobile-Friendly Status Formatter (36-38 chars wide, no hard wraps)
# ======================================================================

def render_realm_status(char=None, now=None):
    """Render a compact realm/politics overview for a player."""
    st = get_state(now=now)
    ruler = st["ruler"]
    rival = st["rival"]
    scores = st["side_scores"]
    lines = [
        "=== REALM POLITICS (REIGN #%d) ===" % st["reign_number"],
        "Ruler: %s" % ruler.get("name", "Unknown"),
        "Style: %s" % ruler.get("label", "Unknown"),
        "Arc: %s" % ruler.get("storyline_title", ""),
        "Act %d: %s" % (st["act_index"] + 1, st["act_title"]),
        st["act_desc"],
        "Rival: %s (%s)" % (rival.get("name", "Unknown"), rival.get("label", "")),
        "Tension: %d/100 (%s)" % (int(round(st["tension"])), st["phase"]),
        "Prices: %d%% of normal" % int(round(shop_price_multiplier(now=now) * 100)),
    ]
    if st["active_effects"]:
        lines.append("Active crises:")
        for eff in st["active_effects"]:
            mins = max(1, (eff["remaining_seconds"] + 59) // 60)
            lines.append("  %s (%d min left)" % (eff["label"], mins))
    else:
        lines.append("Active crises: none")
    lines.append(
        "Standings: People %d | Crown %d | Rival %d"
        % (scores.get("people", 0), scores.get("ruler", 0), scores.get("rival", 0))
    )
    if char is not None:
        rec = get_player_record(char)
        side = rec.get("side")
        if side:
            acts = ", ".join(SIDE_ACTIONS[side].keys())
            lines.append("Your side: %s (%d pts)" % (SIDE_LABELS[side], int(rec.get("points", 0))))
            lines.append("Actions: realm act <%s>" % acts)
        else:
            lines.append("Your side: undecided")
            lines.append("Join: realm side <people|ruler|rival>")
            lines.append("Or talk to an envoy: realm talk")
    return "\n".join(lines)
