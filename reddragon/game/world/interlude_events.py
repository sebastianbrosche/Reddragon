"""
Planned no-kill social interlude events for HOLM.

Occasional brief world interludes where nothing can be killed, pulling players
into the same gathering room (Tidebell Square) to socialize and trade stories.
"""

import random
import time

INTERLUDE_CONFIG_KEY = "holm_active_interlude"
INTERLUDE_DURATION_SECONDS = 300   # 5 minutes
INTERLUDE_INTERVAL_SECONDS = 5400  # every 90 minutes

INTERLUDES = (
    {
        "key": "sovereign_tea_pause",
        "title": "The Sovereign's Mandatory Tea Pause",
        "room_key": "Tidebell Square",
        "start_msg": (
            "|c[WORLD INTERLUDE]|n Brass bells chime across Valenholm. "
            "The Sovereign has declared a 5-minute Mandatory Tea Pause. "
            "All weapons are peace-bonded and nothing can be killed. "
            "Gather in |wTidebell Square|n to chat and share a cup."
        ),
        "end_msg": (
            "|c[WORLD INTERLUDE]|n The brass bells fade. The Tea Pause ends "
            "and steel may be drawn again."
        ),
    },
    {
        "key": "tidebell_tax_audit",
        "title": "The Great Tidebell Ledger Count",
        "room_key": "Tidebell Square",
        "start_msg": (
            "|c[WORLD INTERLUDE]|n Guild clerks roll out wax-sealed tables in "
            "|wTidebell Square|n. Combat is suspended for 5 minutes while the "
            "city counts its adventurers. Stop by and say hello."
        ),
        "end_msg": (
            "|c[WORLD INTERLUDE]|n The clerks pack up their ledgers. "
            "Normal combat resumes across the islands."
        ),
    },
    {
        "key": "clockwork_brass_parade",
        "title": "The Clockwork Brass Parade",
        "room_key": "Tidebell Square",
        "start_msg": (
            "|c[WORLD INTERLUDE]|n A brass band of wind-up golems marches "
            "through |wTidebell Square|n! No blood may be spilled for the next "
            "5 minutes. Come watch the parade with whoever is online."
        ),
        "end_msg": (
            "|c[WORLD INTERLUDE]|n The wind-up band winds down with a final "
            "cymbal crash. Combat is open again."
        ),
    },
)


def active_interlude(now=None):
    try:
        from evennia.server.models import ServerConfig
        ts = time.time() if now is None else float(now)
        data = ServerConfig.objects.conf(INTERLUDE_CONFIG_KEY, default=None)
        if not isinstance(data, dict):
            return None
        if ts >= float(data.get("ends_at", 0)):
            return None
        return data
    except Exception:
        return None


def is_no_kill_active(now=None):
    return active_interlude(now=now) is not None


def no_kill_message(now=None):
    ev = active_interlude(now=now)
    if not ev:
        return ""
    rem = max(1, int(float(ev.get("ends_at", 0)) - (time.time() if now is None else float(now))))
    return (
        "|c%s|n is in effect (%ds left). Nothing can be killed right now. "
        "Head to |w%s|n to socialize."
    ) % (ev.get("title", "Peace Interlude"), rem, ev.get("room_key", "Tidebell Square"))


def start_interlude(event_key=None, duration=INTERLUDE_DURATION_SECONDS, gather_online=True, announce=True):
    from evennia.server.models import ServerConfig
    from evennia.objects.models import ObjectDB
    from evennia.server.sessionhandler import SESSIONS

    ev = None
    if event_key:
        for item in INTERLUDES:
            if item["key"] == event_key:
                ev = dict(item)
                break
    if ev is None:
        ev = dict(random.choice(INTERLUDES))
    now = time.time()
    ev["started_at"] = now
    ev["ends_at"] = now + max(30, int(duration))
    ServerConfig.objects.conf(INTERLUDE_CONFIG_KEY, value=ev)

    hub = ObjectDB.objects.filter(db_key__iexact=ev["room_key"]).first()
    for sess in SESSIONS.get_sessions():
        puppet = getattr(sess, "puppet", None)
        if puppet is None:
            continue
        try:
            from world import travel_eligibility

            if not travel_eligibility.can_move_player(puppet):
                continue
            if announce:
                puppet.msg(ev["start_msg"])
            if gather_online and hub is not None and puppet.location != hub:
                if not getattr(puppet.ndb, "combat_target", None):
                    from world import room_lock
                    ok_move, _ = room_lock.can_recall_out(puppet, puppet.location)
                    if ok_move and travel_eligibility.can_move_player(puppet):
                        puppet.move_to(hub, quiet=True)
                        if announce:
                            puppet.msg("|cYou are drawn into %s for the interlude.|n" % hub.key)
        except Exception:
            pass
    return ev


def end_interlude_if_expired():
    from evennia.server.models import ServerConfig
    from evennia.server.sessionhandler import SESSIONS

    data = ServerConfig.objects.conf(INTERLUDE_CONFIG_KEY, default=None)
    if not isinstance(data, dict) or not data.get("ends_at"):
        return False
    if time.time() < float(data["ends_at"]):
        return False
    ServerConfig.objects.conf(INTERLUDE_CONFIG_KEY, value=None)
    msg = data.get("end_msg") or "|c[WORLD INTERLUDE]|n The interlude has ended."
    from world import travel_eligibility

    for sess in SESSIONS.get_sessions():
        puppet = getattr(sess, "puppet", None)
        if puppet is not None and travel_eligibility.can_move_player(puppet):
            try:
                puppet.msg(msg)
            except Exception:
                pass
    return True


def _interlude_tick():
    from evennia.server.models import ServerConfig
    from evennia.server.sessionhandler import SESSIONS

    try:
        end_interlude_if_expired()
        if is_no_kill_active():
            return
        last_at = float(ServerConfig.objects.conf("holm_last_interlude_at", default=0) or 0)
        now = time.time()
        if now - last_at < INTERLUDE_INTERVAL_SECONDS:
            return
        from world import travel_eligibility

        online = [s for s in SESSIONS.get_sessions() if getattr(s, "puppet", None) is not None
                  and travel_eligibility.can_move_player(s.puppet)]
        if not online:
            return
        ServerConfig.objects.conf("holm_last_interlude_at", value=now)
        start_interlude()
    except Exception:
        pass


def ensure_interlude_ticker():
    try:
        from twisted.internet.task import LoopingCall
        global _LOOP
        if _LOOP is not None and _LOOP.running:
            return _LOOP
        _LOOP = LoopingCall(_interlude_tick)
        _LOOP.start(60.0, now=False)
        return _LOOP
    except Exception:
        return None


_LOOP = None
