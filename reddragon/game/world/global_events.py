"""
HOLM Timed Global Events & Lotteries (Evennia-native DefaultScript).

Runs timed global realm events on a configurable interval (default 600s = 10 min):
  1. golden_rain      - Rains shimmering gold piles across main city rooms.
  2. stat_surge       - Multiplies player stats by 10x (configurable 5x-10x) for 180s.
  3. skills_maxed     - Temporarily boosts all player skills to 100% for 180s.
  4. skills_reversed  - Flips trained skills (>5%) to 5% and untrained (<=5%) to 100% for 180s.
  5. xp_lottery       - Picks a random online player and awards a scaled XP bonus.
  6. ticket_lottery   - Draws a winning ticket from player-bought tickets and pays the gold jackpot.

All timed stat and skill effects are pure overlays read via stat_multiplier() and
effective_skill_mastery(), so permanent DB stats and skill values are never mutated
and revert cleanly when the timer expires.
"""

from collections.abc import Mapping
import random
import time

from evennia.objects.models import ObjectDB
from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_object, create_script
from evennia.utils.search import search_script

SCRIPT_KEY = "holm_global_events"
DEFAULT_INTERVAL = 600
MIN_INTERVAL = 30
DEFAULT_DURATION = 180
DEFAULT_STAT_MULTIPLIER = 10
TICKET_PRICE = 250
LOTTERY_SEED_POT = 100
LOTTERY_ROLLOVER_BONUS = 0  # Empty draws carry the existing pot forward without creating gold.
LOTTERY_HOUSE_PERCENT = 10
LOTTERY_VERSION = 2
MAX_TICKETS_PER_BUY = 100
GOLDEN_RAIN_ROOM_CAP = 12
GOLDEN_RAIN_MIN_GOLD = 50
GOLDEN_RAIN_MAX_GOLD = 150

EVENT_KEYS = (
    "golden_rain",
    "stat_surge",
    "skills_maxed",
    "skills_reversed",
    "xp_lottery",
    "ticket_lottery",
)

EVENT_LABELS = {
    "golden_rain": "Golden Rain",
    "stat_surge": "10x Stat Surge",
    "skills_maxed": "Mastery Surge",
    "skills_reversed": "Skill Reversal",
    "xp_lottery": "XP Lottery",
    "ticket_lottery": "Grand Ticket Lottery",
}

EVENT_DESCRIPTIONS = {
    "golden_rain": "Shimmering gold piles rain down across the streets of the main city.",
    "stat_surge": "All player stats are multiplied by 10x for 3 minutes.",
    "skills_maxed": "All player skills surge to 100% mastery for 3 minutes.",
    "skills_reversed": "Trained skills (>5%) drop to 5% and untrained skills (<=5%) jump to 100% for 3 minutes.",
    "xp_lottery": "One lucky online adventurer wins a bonus XP windfall.",
    "ticket_lottery": "One winning lottery ticket takes home the entire gold jackpot.",
}

# Fast in-process cache so stat() and mastery() never hit the DB on every swing.
_CACHE = {
    "loaded": False,
    "active": None,
}


def _now():
    return time.time()


def _is_monster(obj):
    if obj is None or isinstance(obj, str):
        return False
    db = getattr(obj, "db", None)
    if db is None:
        return False
    return bool(getattr(db, "is_monster", False))


def _announce_all(message):
    """Broadcast an important global event notice to all connected sessions."""
    try:
        from evennia.server.sessionhandler import SESSION_HANDLER

        for sess in SESSION_HANDLER.get_sessions():
            try:
                sess.msg(message)
            except Exception:
                pass
    except Exception:
        pass


def _find_script():
    found = search_script(SCRIPT_KEY)
    if found:
        return found[0]
    return None


def _init_script_defaults(script):
    if getattr(script.db, "active_event", None) is None:
        script.db.active_event = None
    if getattr(script.db, "event_history", None) is None:
        script.db.event_history = []
    if getattr(script.db, "last_event_key", None) is None:
        script.db.last_event_key = None
    if getattr(script.db, "lottery_tickets", None) is None:
        script.db.lottery_tickets = []
    if getattr(script.db, "lottery_pot", None) is None:
        script.db.lottery_pot = LOTTERY_SEED_POT
    if getattr(script.db, "lottery_version", None) != LOTTERY_VERSION:
        # Remove the old subsidy once, but keep every gold paid for outstanding tickets.
        pending = list(getattr(script.db, "lottery_tickets", None) or [])
        migration_pot = LOTTERY_SEED_POT + len(pending) * TICKET_PRICE
        script.db.lottery_pot = migration_pot
        script.db.lottery_version = LOTTERY_VERSION
    if getattr(script.db, "last_lottery_winner", None) is None:
        script.db.last_lottery_winner = None
    if getattr(script.db, "stat_surge_multiplier", None) is None:
        script.db.stat_surge_multiplier = DEFAULT_STAT_MULTIPLIER
    if getattr(script.db, "event_duration", None) is None:
        script.db.event_duration = DEFAULT_DURATION


def _sync_cache(active):
    _CACHE["loaded"] = True
    _CACHE["active"] = dict(active) if isinstance(active, Mapping) else None


def _load_active_fast():
    if not _CACHE["loaded"]:
        scr = _find_script()
        if scr is not None:
            raw = getattr(scr.db, "active_event", None)
            _sync_cache(dict(raw) if isinstance(raw, Mapping) else None)
        else:
            _sync_cache(None)
    active = _CACHE["active"]
    if not active:
        return None
    expires_at = float(active.get("expires_at", 0) or 0)
    if expires_at and _now() >= expires_at:
        expire_active_event(announce=True)
        return None
    return dict(active)


class GlobalEventScript(DefaultScript):
    """Evennia DefaultScript driving timed global events every interval seconds."""

    def at_script_creation(self):
        self.key = SCRIPT_KEY
        self.desc = "HOLM timed global events and lotteries scheduler."
        self.interval = DEFAULT_INTERVAL
        self.persistent = True
        self.start_delay = True
        _init_script_defaults(self)

    def at_start(self):
        _init_script_defaults(self)
        raw = getattr(self.db, "active_event", None)
        _sync_cache(dict(raw) if isinstance(raw, Mapping) else None)

    def at_repeat(self):
        # Clear any expired timed event before rolling the next one.
        _load_active_fast()
        try:
            trigger_event(None)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()


def ensure_global_event_script(interval=None):
    """Idempotently ensure the persistent GlobalEventScript exists and is running."""
    scr = _find_script()
    if scr is None:
        scr = create_script(
            "world.global_events.GlobalEventScript",
            key=SCRIPT_KEY,
            interval=int(interval) if interval is not None else DEFAULT_INTERVAL,
            persistent=True,
            start_delay=True,
        )
    _init_script_defaults(scr)
    if interval is not None:
        set_event_interval(interval)
    raw = getattr(scr.db, "active_event", None)
    _sync_cache(dict(raw) if isinstance(raw, Mapping) else None)
    return scr


def set_event_interval(seconds):
    """Configure the delay between global events (minimum 30 seconds)."""
    secs = max(MIN_INTERVAL, int(seconds))
    scr = ensure_global_event_script()
    scr.interval = secs
    try:
        if scr.is_active:
            scr.restart(interval=secs, start_delay=True)
    except Exception:
        pass
    return secs


def get_active_event():
    """Return the currently active timed global event dict, or None if expired/idle."""
    active = _load_active_fast()
    if not active:
        return None
    remaining = max(0, int(round(float(active.get("expires_at", 0) or 0) - _now())))
    out = dict(active)
    out["remaining"] = remaining
    return out


def expire_active_event(announce=True):
    """Clear the active timed event and optionally announce its end."""
    prev = _CACHE.get("active")
    scr = _find_script()
    if scr is not None:
        if prev is None:
            raw = getattr(scr.db, "active_event", None)
            prev = dict(raw) if isinstance(raw, Mapping) else None
        scr.db.active_event = None
    _sync_cache(None)
    if announce and prev:
        key = prev.get("key")
        if key == "stat_surge":
            _announce_all("|Y[GLOBAL EVENT]|n The Stat Surge fades. Your stats return to normal.")
        elif key == "skills_maxed":
            _announce_all("|Y[GLOBAL EVENT]|n The Mastery Surge fades. Your skills return to normal.")
        elif key == "skills_reversed":
            _announce_all("|Y[GLOBAL EVENT]|n The Skill Reversal ends. Your trained skills snap back into place.")
    return prev


def stat_multiplier(char=None):
    """Return the active global stat multiplier (10 during stat_surge, 1 otherwise)."""
    if char is not None and _is_monster(char):
        return 1
    active = _load_active_fast()
    if active and active.get("key") == "stat_surge":
        mult = int(active.get("multiplier", DEFAULT_STAT_MULTIPLIER) or DEFAULT_STAT_MULTIPLIER)
        return max(1, mult)
    return 1


def effective_skill_mastery(char, skill_name, raw_val):
    """Return skill mastery adjusted for any active global skill event."""
    if char is not None and _is_monster(char):
        return raw_val
    active = _load_active_fast()
    if not active:
        return raw_val
    key = active.get("key")
    try:
        num = float(raw_val or 0)
    except (TypeError, ValueError):
        num = 0.0
    is_int = isinstance(raw_val, int) and not isinstance(raw_val, bool)
    if key == "skills_maxed":
        res = max(100.0, num)
        return int(round(res)) if is_int else res
    if key == "skills_reversed":
        res = 5.0 if num > 5.0 else 100.0
        return int(round(res)) if is_int else res
    return raw_val


# ------------------------------------------------------------------ city rooms
def get_main_city_rooms(limit=GOLDEN_RAIN_ROOM_CAP):
    """Return main city rooms (Valenholm / Valenholm / Gnosis streets and squares)."""
    rooms = []
    seen_ids = set()

    def _add_room(obj):
        if obj is None or obj.id in seen_ids:
            return
        if getattr(obj, "location", None) is not None:
            return
        seen_ids.add(obj.id)
        rooms.append(obj)

    for cat in ("illium_id", "valenholm_id", "main_city"):
        try:
            qs = ObjectDB.objects.filter(db_tags__db_category=cat, db_location__isnull=True)
            for obj in qs:
                _add_room(obj)
        except Exception:
            pass

    # Fallback if rooms only have db attributes or city keys (useful in isolated tests).
    if not rooms:
        try:
            for obj in ObjectDB.objects.filter(db_location__isnull=True):
                if getattr(obj.db, "illium_id", None) or getattr(obj.db, "illium_room", False):
                    _add_room(obj)
                    continue
                low_key = (obj.key or "").lower()
                if any(tok in low_key for tok in ("illium", "valenholm", "town square", "market square", "gnosis")):
                    _add_room(obj)
        except Exception:
            pass

    if limit and len(rooms) > limit:
        return random.sample(rooms, limit)
    return rooms


def get_online_players():
    """Return a list of currently online puppeted player characters."""
    players = []
    seen = set()
    try:
        from evennia.server.sessionhandler import SESSION_HANDLER

        for sess in SESSION_HANDLER.get_sessions():
            puppet = sess.get_puppet()
            if puppet is None or puppet.id in seen:
                continue
            if _is_monster(puppet):
                continue
            seen.add(puppet.id)
            players.append(puppet)
    except Exception:
        pass
    return players


# ------------------------------------------------------------------ lottery API
def get_lottery_status(char=None):
    """Return current Grand Ticket Lottery pot, ticket counts, and last winner."""
    scr = ensure_global_event_script()
    tickets = list(getattr(scr.db, "lottery_tickets", None) or [])
    pot = int(getattr(scr.db, "lottery_pot", LOTTERY_SEED_POT) or LOTTERY_SEED_POT)
    last_winner = getattr(scr.db, "last_lottery_winner", None)
    player_tickets = 0
    if char is not None:
        cid = getattr(char, "id", None)
        player_tickets = sum(1 for t in tickets if t.get("char_id") == cid)
    return {
        "pot": pot,
        "ticket_price": TICKET_PRICE,
        "total_tickets": len(tickets),
        "player_tickets": player_tickets,
        "last_winner": dict(last_winner) if isinstance(last_winner, Mapping) else None,
    }


def buy_lottery_tickets(char, count=1):
    """Buy one or more lottery tickets with gold from char's purse."""
    if char is None:
        return {"ok": False, "error": "No character specified."}
    try:
        qty = int(count)
    except (TypeError, ValueError):
        return {"ok": False, "error": "Ticket count must be a positive whole number."}
    if qty < 1 or qty > MAX_TICKETS_PER_BUY:
        return {"ok": False, "error": "You can buy between 1 and %d tickets at a time." % MAX_TICKETS_PER_BUY}

    from world import shop_economy

    cost = qty * TICKET_PRICE
    available = shop_economy.purse(char)
    if available < cost:
        return {
            "ok": False,
            "error": "You need %d gold for %d ticket%s (you carry %d gold)."
            % (cost, qty, "" if qty == 1 else "s", available),
        }

    shop_economy.add_purse(char, -cost)
    scr = ensure_global_event_script()
    tickets = list(getattr(scr.db, "lottery_tickets", None) or [])
    for _ in range(qty):
        tickets.append({"char_id": char.id, "char_key": char.key})
    scr.db.lottery_tickets = tickets
    contribution = cost - (cost * LOTTERY_HOUSE_PERCENT // 100)
    pot = int(getattr(scr.db, "lottery_pot", LOTTERY_SEED_POT) or 0) + contribution
    scr.db.lottery_pot = pot
    player_tickets = sum(1 for t in tickets if t.get("char_id") == char.id)
    return {
        "ok": True,
        "count": qty,
        "cost": cost,
        "pot": pot,
        "total_tickets": len(tickets),
        "player_tickets": player_tickets,
    }


# ------------------------------------------------------------------ event runners
def _run_golden_rain(scr, rooms=None, rng=None):
    rng = rng or random
    targets = list(rooms) if rooms is not None else get_main_city_rooms()
    spawned = []
    total_gold = 0
    for room in targets:
        amount = rng.randint(GOLDEN_RAIN_MIN_GOLD, GOLDEN_RAIN_MAX_GOLD)
        pile = create_object(
            "typeclasses.objects.Object",
            key="shimmering pile of gold (%d gold)" % amount,
            location=room,
        )
        pile.aliases.add("gold")
        pile.aliases.add("coins")
        pile.aliases.add("pile")
        pile.aliases.add("pile of gold")
        pile.aliases.add("pile of coins")
        pile.aliases.add("golden rain")
        pile.db.is_coin_pile = True
        pile.db.golden_rain = True
        pile.db.gold = amount
        pile.db.silver = 0
        pile.db.bronze = 0
        pile.db.desc = "A glittering heap of %d gold coins fallen from the Golden Rain." % amount
        total_gold += amount
        spawned.append({"room_id": room.id, "room_key": room.key, "gold": amount, "pile": pile})
        try:
            room.msg_contents(
                "|YGolden coins clatter down from the sky!|n A shimmering pile of |Y%d gold|n lands at your feet."
                % amount
            )
        except Exception:
            pass
    _announce_all(
        "|Y[GLOBAL EVENT] Golden Rain!|n Shimmering gold pours down across %d city streets "
        "(|Y%s gold|n total). Grab it with 'get gold'!"
        % (len(spawned), format(total_gold, ","))
    )
    return {
        "key": "golden_rain",
        "name": EVENT_LABELS["golden_rain"],
        "rooms_hit": len(spawned),
        "total_gold": total_gold,
        "piles": [s["pile"] for s in spawned],
    }


def _run_stat_surge(scr, duration=None, multiplier=None):
    dur = int(duration if duration is not None else getattr(scr.db, "event_duration", DEFAULT_DURATION) or DEFAULT_DURATION)
    mult = int(multiplier if multiplier is not None else getattr(scr.db, "stat_surge_multiplier", DEFAULT_STAT_MULTIPLIER) or DEFAULT_STAT_MULTIPLIER)
    mult = max(5, min(10, mult))
    started = _now()
    active = {
        "key": "stat_surge",
        "name": "%dx Stat Surge" % mult,
        "started_at": started,
        "expires_at": started + dur,
        "duration": dur,
        "multiplier": mult,
        "summary": "All player stats are multiplied by %dx (+%d%%) for %d seconds." % (mult, (mult - 1) * 100, dur),
    }
    scr.db.active_event = dict(active)
    _sync_cache(active)
    _announce_all(
        "|Y[GLOBAL EVENT] %dx Stat Surge!|n Power floods the realm: every player's stats are multiplied by %dx for %d seconds."
        % (mult, mult, dur)
    )
    return active


def _run_skills_maxed(scr, duration=None):
    dur = int(duration if duration is not None else getattr(scr.db, "event_duration", DEFAULT_DURATION) or DEFAULT_DURATION)
    started = _now()
    active = {
        "key": "skills_maxed",
        "name": EVENT_LABELS["skills_maxed"],
        "started_at": started,
        "expires_at": started + dur,
        "duration": dur,
        "summary": "All player skills are boosted to 100%% mastery for %d seconds." % dur,
    }
    scr.db.active_event = dict(active)
    _sync_cache(active)
    _announce_all(
        "|Y[GLOBAL EVENT] Mastery Surge!|n Every skill surges to 100%% mastery for %d seconds." % dur
    )
    return active


def _run_skills_reversed(scr, duration=None):
    dur = int(duration if duration is not None else getattr(scr.db, "event_duration", DEFAULT_DURATION) or DEFAULT_DURATION)
    started = _now()
    active = {
        "key": "skills_reversed",
        "name": EVENT_LABELS["skills_reversed"],
        "started_at": started,
        "expires_at": started + dur,
        "duration": dur,
        "summary": "Trained skills (>5%%) drop to 5%% and untrained skills (<=5%%) jump to 100%% for %d seconds." % dur,
    }
    scr.db.active_event = dict(active)
    _sync_cache(active)
    _announce_all(
        "|Y[GLOBAL EVENT] Skill Reversal!|n Chaos flips your muscle memory: trained skills drop to 5%% "
        "and untrained skills jump to 100%% for %d seconds." % dur
    )
    return active


def _run_xp_lottery(scr, candidates=None, rng=None):
    rng = rng or random
    pool = list(candidates) if candidates is not None else get_online_players()
    if not pool:
        _announce_all("|Y[GLOBAL EVENT] XP Lottery!|n No adventurers were online to claim the XP windfall.")
        return {
            "key": "xp_lottery",
            "name": EVENT_LABELS["xp_lottery"],
            "winner": None,
            "xp_awarded": 0,
        }
    winner = rng.choice(pool)
    lvl = max(1, int(getattr(winner.db, "level", 1) or 1))
    bonus = max(5000, lvl * 2500)
    try:
        from world import races as _races

        r_mult = _races.exp_multiplier(winner)
        if r_mult != 1.0:
            bonus = max(1, int(round(bonus * r_mult)))
    except Exception:
        pass
    try:
        from world import extreme_classes as _extreme

        d_mult = _extreme.dragon_xp_multiplier(winner)
        if d_mult != 1.0:
            bonus = max(1, int(round(bonus * d_mult)))
    except Exception:
        pass
    try:
        from world import combat

        combat.ensure_player_stats(winner)
    except Exception:
        pass
    winner.db.xp = int(getattr(winner.db, "xp", 0) or 0) + bonus
    try:
        from world import player_stats

        player_stats.record_xp(winner, bonus)
    except Exception:
        pass
    try:
        winner.msg(
            "|Y[XP LOTTERY]|n Fortune smiles on you! You win %s bonus XP!" % format(bonus, ",")
        )
    except Exception:
        pass
    _announce_all(
        "|Y[GLOBAL EVENT] XP Lottery!|n %s wins the draw and claims %s bonus XP!"
        % (winner.key, format(bonus, ","))
    )
    return {
        "key": "xp_lottery",
        "name": EVENT_LABELS["xp_lottery"],
        "winner": winner,
        "winner_key": winner.key,
        "xp_awarded": bonus,
    }


def _run_ticket_lottery(scr, rng=None):
    rng = rng or random
    tickets = list(getattr(scr.db, "lottery_tickets", None) or [])
    pot = int(getattr(scr.db, "lottery_pot", LOTTERY_SEED_POT) or LOTTERY_SEED_POT)
    if not tickets:
        new_pot = pot + LOTTERY_ROLLOVER_BONUS
        scr.db.lottery_pot = new_pot
        _announce_all(
            "|Y[GLOBAL EVENT] Grand Ticket Lottery!|n No tickets were bought this draw, so the jackpot "
            "rolls over to |Y%s gold|n! Buy tickets anytime with 'lottery buy'."
            % format(new_pot, ",")
        )
        return {
            "key": "ticket_lottery",
            "name": EVENT_LABELS["ticket_lottery"],
            "winner": None,
            "pot": new_pot,
            "tickets_sold": 0,
            "rollover": True,
        }

    winning_ticket = rng.choice(tickets)
    winner_id = winning_ticket.get("char_id")
    winner_key = winning_ticket.get("char_key") or "Unknown"
    winner = ObjectDB.objects.filter(id=winner_id).first()

    if winner is not None:
        from world import shop_economy

        shop_economy.add_purse(winner, pot)
        winner_key = winner.key
        try:
            winner.msg(
                "|Y[GRAND LOTTERY WINNER]|n Your ticket won! |Y%s gold|n has been added to your purse!"
                % format(pot, ",")
            )
        except Exception:
            pass

    record = {
        "char_id": winner_id,
        "char_key": winner_key,
        "pot": pot,
        "tickets_sold": len(tickets),
        "drawn_at": _now(),
    }
    scr.db.last_lottery_winner = record
    scr.db.lottery_tickets = []
    scr.db.lottery_pot = LOTTERY_SEED_POT

    _announce_all(
        "|Y[GLOBAL EVENT] Grand Ticket Lottery!|n %s holds the winning ticket out of %d sold "
        "and takes home |Y%s gold|n! The new jackpot starts at |Y%s gold|n."
        % (winner_key, len(tickets), format(pot, ","), format(LOTTERY_SEED_POT, ","))
    )
    return {
        "key": "ticket_lottery",
        "name": EVENT_LABELS["ticket_lottery"],
        "winner": winner,
        "winner_key": winner_key,
        "pot": pot,
        "tickets_sold": len(tickets),
        "rollover": False,
    }


def trigger_event(event_key=None, **kwargs):
    """Trigger a specific global event by key, or pick a random one if None."""
    scr = ensure_global_event_script()
    rng = kwargs.get("rng") or random
    if event_key is None:
        last_key = getattr(scr.db, "last_event_key", None)
        choices = [k for k in EVENT_KEYS if k != last_key] or list(EVENT_KEYS)
        chosen = rng.choice(choices)
    else:
        chosen = str(event_key).strip().lower().replace("-", "_").replace(" ", "_")
        if chosen not in EVENT_KEYS:
            raise ValueError("Unknown global event: %s. Valid: %s" % (event_key, ", ".join(EVENT_KEYS)))

    if chosen == "golden_rain":
        result = _run_golden_rain(scr, rooms=kwargs.get("rooms"), rng=rng)
    elif chosen == "stat_surge":
        result = _run_stat_surge(scr, duration=kwargs.get("duration"), multiplier=kwargs.get("multiplier"))
    elif chosen == "skills_maxed":
        result = _run_skills_maxed(scr, duration=kwargs.get("duration"))
    elif chosen == "skills_reversed":
        result = _run_skills_reversed(scr, duration=kwargs.get("duration"))
    elif chosen == "xp_lottery":
        result = _run_xp_lottery(scr, candidates=kwargs.get("candidates"), rng=rng)
    elif chosen == "ticket_lottery":
        result = _run_ticket_lottery(scr, rng=rng)
    else:
        raise ValueError("Unhandled event key: %s" % chosen)

    scr.db.last_event_key = chosen
    history = list(getattr(scr.db, "event_history", None) or [])
    history.insert(0, {"key": chosen, "name": EVENT_LABELS[chosen], "at": _now()})
    scr.db.event_history = history[:10]
    return result


def get_event_status():
    """Return full status summary for the 'events' command."""
    scr = ensure_global_event_script()
    active = get_active_event()
    next_in = None
    try:
        rem = scr.time_until_next_repeat()
        if rem is not None:
            next_in = max(0, int(round(rem)))
    except Exception:
        pass
    return {
        "active": active,
        "interval": int(getattr(scr, "interval", DEFAULT_INTERVAL) or DEFAULT_INTERVAL),
        "next_in": next_in,
        "history": list(getattr(scr.db, "event_history", None) or [])[:5],
        "lottery": get_lottery_status(),
    }
