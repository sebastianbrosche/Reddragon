"""
Rotating World Event and Quest Pool for HOLM.

HOLM draws its noise from a large pool of events and quests. Not every event
runs at once: each entry in the pool waits for its own trigger (storms and
tides, the Blood Moon, town civic life, the night alleys, or simply roaming),
and only a few may be live together (MAX_ACTIVE).

Visibility:
  public  announced to the whole realm when it begins.
  hidden  never announced; a player discovers it by walking into its district
          while it is live (the Midnight Alley Auction hides on Midnight Street).

Quests come in two kinds:
  standing     always available (The Three Hearths, the Watchman's bounty, ...).
  event-bound  offered only while their event is live.

State lives in ServerConfig (no polling, no routines). Expired events are
pruned lazily whenever the pool is read.
"""

import json
import math
import random
import time

MAX_ACTIVE = 3
CONFIG_KEY = "holm_world_events"

EVENTS = {
    "powder_keg_galleon": {
        "name": "The Powder-Keg Galleon",
        "visibility": "public",
        "trigger": "storm_tide",
        "duration_min": 5,
        "quest": "Scoop the Rain of Silver",
        "quest_hook": "Gather 20 storm-thrown coins or rings before the gulls carry them off.",
        "announce": (
            "A thunderclap rolls in from the reef. A treasure galleon has struck the rocks and "
            "its powder magazine blows sky-high! Silver coins, wet gemstones and unidentified "
            "rings rain down across every beach and dock, and the seagulls are already diving."
        ),
        "effects": "Loot rains on beach and dock rooms for 5 minutes; dive-bombing gulls steal loose coins.",
    },
    "ghost_ship_boarding": {
        "name": "The Ghost Ship Boarding",
        "visibility": "public",
        "trigger": "storm_tide",
        "duration_min": 15,
        "quest": "The Captain's Last Cabin",
        "quest_hook": "Board the rotting frigate and find the antique chest before she sinks.",
        "announce": (
            "A silent, rotting frigate drifts into the bay through the storm murk. No bell rings. "
            "No lantern burns. Her gangway bumps the pier as if inviting you aboard."
        ),
        "effects": "A 15 minute boarding mini-dungeon; the chest cabin is randomized and the sinking time varies.",
    },
    "leviathan_carcass": {
        "name": "The Beached Leviathan",
        "visibility": "public",
        "trigger": "storm_tide",
        "duration_min": 25,
        "quest": "Carve the Leviathan",
        "quest_hook": "Carve alchemy organs, oil and bone before crabs, dogs and reef sharks strip the carcass.",
        "announce": (
            "Fifty seagulls wheel screaming over the north beach. Beneath them, a 25 m leviathan "
            "lies washed up on the sand, vast and glistening, and every crab and feral dog on the "
            "holm has smelled it."
        ),
        "effects": "Signalled by 50 circling seagulls; carcass is contested by crabs, feral dogs and reef sharks.",
    },
    "krakens_reach": {
        "name": "The Kraken's Reach",
        "visibility": "public",
        "trigger": "storm_tide",
        "duration_min": 12,
        "quest": "Eight Arms, Eight Beaches",
        "quest_hook": "Spread out along the coast and chop down all eight tentacles before the timer runs out.",
        "announce": (
            "The surf boils white. Eight tentacles, each thick as a mast, erupt from the sea in "
            "eight different beach rooms at the very same moment. The kraken wants the shore."
        ),
        "effects": "8 tentacles across 8 beach rooms; felling all eight before the timer fountains sunken treasure.",
    },
    "blood_moon_frenzy": {
        "name": "The Blood Moon Frenzy",
        "visibility": "public",
        "trigger": "blood_moon",
        "duration_min": 20,
        "quest": "Red Harvest",
        "quest_hook": "Slay 15 foes under the Blood Moon, and put down any shadows that rise.",
        "announce": (
            "The Crimson Moon swells overhead, fat and red as a butcher's thumb. Every blade feels "
            "lighter, every kill sweeter, and the dead do not always stay down."
        ),
        "effects": "2x XP and 2x Blood Bar charge on every kill; slain monsters may rise as faster shadow versions.",
    },
    "living_bounty": {
        "name": "The Living Bounty",
        "visibility": "public",
        "trigger": "roaming",
        "duration_min": 30,
        "quest": "Corner the Crowned",
        "quest_hook": "Track the crowned Nemesis by its prints (Cartographers read them best) and corner it.",
        "announce": (
            "A bounty crown of pale fire settles on the brow of a Nemesis somewhere on the holm. "
            "Sensing the price on its head, it bolts, and it means to hide."
        ),
        "effects": "A crowned Nemesis flees and hides across the holm; Cartographers track its prints for a jackpot.",
    },
    "taxman_broken_axle": {
        "name": "The Taxman's Broken Axle",
        "visibility": "public",
        "trigger": "town_civic",
        "duration_min": 10,
        "quest": "The Taxman's Lost Bags",
        "quest_hook": "Return stamped coin bags to the treasury wagon, or keep them and dodge the watch.",
        "announce": (
            "CRACK! An armored treasury wagon loses a wheel in the square, and stamped coin bags "
            "spill and roll down every alley. Street dogs, pickpockets and a great many citizens "
            "suddenly remember urgent business in that direction."
        ),
        "effects": "Grabbing spilled bags flags you Tax Evader for 10 minutes; town guards chase flagged players.",
    },
    "great_tavern_brawl": {
        "name": "The Great Tavern Brawl",
        "visibility": "public",
        "trigger": "town_civic",
        "duration_min": 10,
        "quest": "Last One on Their Feet",
        "quest_hook": "Be the last adventurer standing in the brawl to win free drinks at Orla's.",
        "announce": (
            "Someone in the Drowned Dragon has insulted a guild master, loudly, and with adjectives. "
            "Chairs scrape. A mug sails. For the next 10 minutes the brawl is non-lethal, and "
            "nobody dies of anything worse than embarrassment."
        ),
        "effects": "Non-lethal brawl with mugs and chairs, no death penalty; winner drinks free at Orla's all reboot.",
    },
    "escaped_menagerie": {
        "name": "The Escaped Menagerie",
        "visibility": "public",
        "trigger": "town_civic",
        "duration_min": 20,
        "quest": "Bring Them Back Alive",
        "quest_hook": "Calm or catch the escaped animals alive; killing them pays far less.",
        "announce": (
            "A travelling circus cage bursts open at the harbor. A confused lion pads into the "
            "blacksmith's shop, a pickpocketing monkey chatters in the cathedral, and greased pigs "
            "sprint squealing through the alleys."
        ),
        "effects": "Calming animals alive pays huge XP and coin, especially while Queen Maren sits on the Throne.",
    },
    "midnight_alley_auction": {
        "name": "The Midnight Alley Auction",
        "visibility": "hidden",
        "trigger": "night_alley",
        "duration_min": 10,
        "quest": "Five Crates and a Badger",
        "quest_hook": "Bid on the hooded merchant's five mystery crates, if you dare open them.",
        "announce": (
            "In a back alley off Midnight Street, a hooded merchant lights a shuttered lantern "
            "and taps five crates with a cane. Something inside one of them growls."
        ),
        "effects": "Hidden until discovered; 5 mystery crates hold antique gear, maps, or an angry badger.",
    },
}

EVENT_ORDER = list(EVENTS)

ALIASES = {
    "galleon": "powder_keg_galleon", "powder": "powder_keg_galleon", "powderkeg": "powder_keg_galleon",
    "ghost": "ghost_ship_boarding", "ghostship": "ghost_ship_boarding", "ghost_ship": "ghost_ship_boarding",
    "leviathan": "leviathan_carcass", "carcass": "leviathan_carcass",
    "kraken": "krakens_reach",
    "bloodmoon": "blood_moon_frenzy", "blood_moon": "blood_moon_frenzy", "frenzy": "blood_moon_frenzy",
    "bounty": "living_bounty", "living": "living_bounty",
    "taxman": "taxman_broken_axle", "axle": "taxman_broken_axle",
    "brawl": "great_tavern_brawl", "tavern": "great_tavern_brawl",
    "menagerie": "escaped_menagerie", "circus": "escaped_menagerie",
    "auction": "midnight_alley_auction", "midnight": "midnight_alley_auction",
}

STANDING_QUESTS = (
    "The Three Hearths of Valenholm (Maren Vale)",
    "The Watchman's Street Bounty",
    "The Artisan's Trial",
    "The Sunken Cisterns (Prelate Aldric)",
)

TRIGGER_LABEL = {
    "storm_tide": "storms and tides",
    "blood_moon": "the Blood Moon",
    "roaming": "roaming (any time)",
    "town_civic": "town civic life",
    "night_alley": "night in the alleys",
}

CABINS = ("the aft cabin", "the chart room", "the captain's day cabin", "the locked stern gallery")

TAX_EVADER_SECONDS = 600


# ------------------------------------------------------------ storage
def _conf(value=None, set_=False):
    from evennia.server.models import ServerConfig
    if set_:
        ServerConfig.objects.conf(CONFIG_KEY, value=value)
        return value
    return ServerConfig.objects.conf(CONFIG_KEY)


def _load():
    raw = _conf()
    if not raw:
        return {"active": {}, "history": []}
    try:
        data = json.loads(raw)
    except Exception:
        return {"active": {}, "history": []}
    data.setdefault("active", {})
    data.setdefault("history", [])
    return data


def _save(data):
    _conf(value=json.dumps(data), set_=True)


def find_event(text):
    t = (text or "").strip().lower().replace("-", " ").replace("'", "")
    if not t:
        return None
    k = t.replace(" ", "_")
    if k in EVENTS:
        return k
    if k in ALIASES:
        return ALIASES[k]
    hits = [key for key, spec in EVENTS.items() if t in spec["name"].lower() or k in key]
    return hits[0] if len(hits) == 1 else None


# ------------------------------------------------------------ world conditions
def tide_height_m(when=None):
    """
    Prototype tide height in meters from the live three-moon clock.
    Each moon pulls by its illumination and position; the sum is scaled into
    the design range of about -2.4 m (Abyssal Low Tide) to +3.1 m (Crimson Spring Surge).
    """
    from world import celestial
    st = celestial.sky_state(when)
    pull = 0.0
    weight = {"silver": 1.0, "crimson": 1.2, "umbral": 0.8}
    for m in st["moons"]:
        pull += weight.get(m["key"], 1.0) * math.cos(math.radians(m["longitude"] - st["sun_longitude"]))
    return round(0.35 + pull * 0.92, 2)


def conditions(when=None):
    from world import celestial
    st = celestial.sky_state(when)
    tide = tide_height_m(when)
    crimson = next((m for m in st["moons"] if m["key"] == "crimson"), None)
    blood = bool(crimson and crimson["phase"] == "Full")
    night = st["time_of_day"] == "starlit night"
    storm = tide >= 1.4 or bool(st.get("eclipses"))
    return {
        "time_of_day": st["time_of_day"],
        "tide_m": tide,
        "storm": storm,
        "blood_moon": blood,
        "crimson_phase": crimson["phase"] if crimson else "?",
        "night": night,
    }


def eligible(trigger, cond=None):
    cond = cond or conditions()
    if trigger == "storm_tide":
        return cond["storm"]
    if trigger == "blood_moon":
        return cond["blood_moon"]
    if trigger == "night_alley":
        return cond["night"]
    return True


# ------------------------------------------------------------ active pool
def active_events():
    """Return {key: record} of live events, pruning expired ones."""
    data = _load()
    now = time.time()
    changed = False
    for key in list(data["active"]):
        rec = data["active"][key]
        if now >= rec.get("ends_at", 0):
            data["history"].append({"key": key, "ended_at": now})
            del data["active"][key]
            changed = True
    if changed:
        data["history"] = data["history"][-40:]
        _save(data)
    return data["active"]


def is_active(key):
    return key in active_events()


def start_event(key, force=False):
    """Start an event. Returns (ok, message)."""
    spec = EVENTS.get(key)
    if not spec:
        return False, "No such event."
    act = active_events()
    if key in act:
        return False, "%s is already under way." % spec["name"]
    if len(act) >= MAX_ACTIVE:
        return False, "The realm is already busy with %d events. Clear one first." % len(act)
    cond = conditions()
    if not force and not eligible(spec["trigger"], cond):
        return False, "%s waits for %s, and the world is not ready." % (spec["name"], TRIGGER_LABEL[spec["trigger"]])
    now = time.time()
    minutes = spec["duration_min"]
    rec = {"started_at": now, "ends_at": now + minutes * 60}
    if key == "ghost_ship_boarding":
        rec["chest_cabin"] = random.choice(CABINS)
        sink = minutes + random.uniform(-2.0, 2.0)
        rec["ends_at"] = now + sink * 60
        rec["sink_minutes"] = round(sink, 1)
    data = _load()
    data["active"][key] = rec
    _save(data)
    if spec["visibility"] == "public":
        _announce("|Y[WORLD EVENT]|n " + spec["announce"])
    return True, "%s begins." % spec["name"]


def clear_events():
    data = _load()
    n = len(data["active"])
    data["active"] = {}
    _save(data)
    return n


def _announce(text):
    try:
        from evennia.server.sessionhandler import SESSIONS
        for sess in SESSIONS.get_sessions():
            if sess.logged_in:
                sess.msg(text)
    except Exception:
        pass


# ------------------------------------------------------------ discovery of hidden events
def _room_ids(room):
    ids = set()
    if room is None:
        return ids
    for cat in ("illium_id", "iom_id"):
        try:
            ids.update(room.tags.get(category=cat, return_list=True) or [])
        except Exception:
            pass
    return ids


def _in_midnight_district(room):
    if room is None:
        return False
    title = (room.key or "").lower()
    return "midnight" in title


def discover_hidden(char):
    """Mark hidden live events discovered when the player stands in their district."""
    act = active_events()
    found = list(getattr(char.db, "events_discovered", None) or [])
    newly = []
    for key, rec in act.items():
        spec = EVENTS[key]
        if spec["visibility"] != "hidden":
            continue
        token = "%s:%d" % (key, int(rec["started_at"]))
        if token in found:
            continue
        if key == "midnight_alley_auction" and _in_midnight_district(char.location):
            found.append(token)
            newly.append(key)
    if newly:
        char.db.events_discovered = found[-20:]
    return newly


def _hidden_visible(char, key, rec, builder=False):
    if builder:
        return True
    found = list(getattr(char.db, "events_discovered", None) or [])
    return "%s:%d" % (key, int(rec["started_at"])) in found


# ------------------------------------------------------------ active effects
def blood_moon_active():
    return "blood_moon_frenzy" in active_events()


def xp_mult():
    return 2.0 if blood_moon_active() else 1.0


def blood_mult():
    return 2.0 if blood_moon_active() else 1.0


def menagerie_reward_mult():
    mult = 2.0
    try:
        from world import dm_persona, throne
        if not throne.is_monarch_slain() and dm_persona.active_slug() == "starseed":
            mult = 3.0
    except Exception:
        pass
    return mult


def flag_tax_evader(char):
    char.db.tax_evader_until = time.time() + TAX_EVADER_SECONDS


def is_tax_evader(char):
    return float(getattr(char.db, "tax_evader_until", 0) or 0) > time.time()


# ------------------------------------------------------------ display
def _mins_left(rec):
    return max(0, int(round((rec["ends_at"] - time.time()) / 60.0)))


def events_text(char, builder=False):
    newly = discover_hidden(char)
    act = active_events()
    cond = conditions()
    bar = "=" * 66
    lines = [bar, " HOLM World Events and Quest Pool", bar]
    for key in newly:
        lines.append("|YYou notice something in the shadows: %s!|n" % EVENTS[key]["announce"])
        lines.append("")
    lines.append("Sky and sea right now: %s, tide %+.1f m, Crimson Moon %s." % (
        cond["time_of_day"], cond["tide_m"], cond["crimson_phase"]))
    lines.append("  Storm and tide events : %s" % ("|geligible|n" if cond["storm"] else "waiting for a storm or high tide"))
    lines.append("  Blood Moon events     : %s" % ("|rELIGIBLE, the Crimson Moon is full|n" if cond["blood_moon"] else "waiting for a full Crimson Moon"))
    lines.append("  Night alley events    : %s" % ("|geligible|n" if cond["night"] else "waiting for night"))
    lines.append("  Town civic and roaming: |geligible|n")
    lines.append("")
    lines.append("|WLive events:|n")
    shown = 0
    for key in EVENT_ORDER:
        if key not in act:
            continue
        rec = act[key]
        spec = EVENTS[key]
        if spec["visibility"] == "hidden" and not _hidden_visible(char, key, rec, builder):
            continue
        shown += 1
        vis = "hidden, discovered" if spec["visibility"] == "hidden" else "public"
        lines.append("  |Y%s|n (%s, about %d min left)" % (spec["name"], vis, _mins_left(rec)))
        lines.append("     %s" % spec["effects"])
        if key == "ghost_ship_boarding":
            lines.append("     The antique chest is said to be hidden somewhere aboard.")
        if key == "escaped_menagerie":
            lines.append("     Live-capture reward multiplier right now: x%.1f." % menagerie_reward_mult())
        if key == "taxman_broken_axle" and is_tax_evader(char):
            lines.append("     |rYou are flagged Tax Evader. The watch is looking for you.|n")
        lines.append("     Event quest: |c%s|n. %s" % (spec["quest"], spec["quest_hook"]))
    if not shown:
        lines.append("  Nothing stirs right now. The holm is quiet, which never lasts.")
    lines.append("")
    lines.append("|WStanding quests (always available):|n")
    for q in STANDING_QUESTS:
        lines.append("  - %s" % q)
    lines.append("")
    lines.append("Event pool: %d events. At most %d run at the same time." % (len(EVENTS), MAX_ACTIVE))
    if builder:
        lines.append("")
        lines.append("|WBuilder view of the pool:|n")
        for key in EVENT_ORDER:
            spec = EVENTS[key]
            state = "LIVE" if key in act else ("ready" if eligible(spec["trigger"], cond) else "not eligible")
            lines.append("  %-22s %-11s %-11s %s" % (key, spec["visibility"], spec["trigger"], state))
        lines.append("Builder: events trigger <key> [force], events clear")
    lines.append(bar)
    return "\n".join(lines)
