"""
HOLM retention glue: LFG and helper flags, server-wide Double XP
milestone celebrations, quit session summary with deadpan fortunes,
prompt helper (TNL% and zone safety) and screen-reader toggle.
"""

import random
import time

DOUBLE_XP_SECONDS = 15 * 60
LEVEL_MILESTONES = (10, 20, 30, 50, 75, 100)
DOUBLE_XP_KEY = "holm_double_xp"

FORTUNES = (
    "Your gear will wait for you. So will your enemies.",
    "The road home is shorter than the road back. Nobody knows why.",
    "Somewhere, a goblin is telling the others about you. It is not flattering.",
    "Rest well. The rats have already held their meeting.",
    "You logged out. The world, regrettably, did not.",
    "Every hero needs sleep. Every villain is counting on it.",
    "The innkeeper kept your room. He also kept your tab.",
    "Fortune favours the bold. It merely tolerates the rest of us.",
    "A wise adventurer quits while ahead. A wise monster notices.",
    "Your sword misses you already. It has no other friends.",
    "Come back soon. The dungeon has been rearranging itself out of spite.",
    "The stars watched you play today. They were mildly impressed.",
    "Nothing was lost today except time, and time was going to be lost anyway.",
    "Somewhere a dragon is asleep on your future loot. Let it sleep.",
    "You have left the realm. The realm has not left you.",
    "Good night. Mind the skeletons on the way out. They mind you.",
    "Tomorrow the monsters will be exactly where you left them. Sadly.",
    "The bards will sing of today. Briefly, and for a small fee.",
    "Even legends log out. They just pretend otherwise.",
    "Your boots are tired. Your ambitions are not. Negotiate.",
    "The guild master says you did fine. The guild master says that to everyone.",
    "Leave quietly. The wolves prefer a dramatic exit and should be denied one.",
    "Holm keeps your place in line. It is a long line.",
    "Until next time. The treasure is patient. The tax collector is not.",
)


# ------------------------------------------------------------------ server state
def _conf_get(key, default=None):
    try:
        from evennia.server.models import ServerConfig

        return ServerConfig.objects.conf(key, default=default)
    except Exception:
        return default


def _conf_set(key, value):
    try:
        from evennia.server.models import ServerConfig

        ServerConfig.objects.conf(key, value=value)
    except Exception:
        pass


def broadcast(text):
    from evennia.server.sessionhandler import SESSIONS

    count = 0
    for session in SESSIONS.get_sessions():
        try:
            session.msg(text)
            count += 1
        except Exception:
            pass
    return count


# ------------------------------------------------------------------ double XP
def double_xp_state():
    state = _conf_get(DOUBLE_XP_KEY, None)
    return dict(state) if hasattr(state, "get") else {}


def double_xp_remaining(now=None):
    now = time.time() if now is None else now
    until = float(double_xp_state().get("until", 0) or 0)
    return max(0, int(round(until - now)))


def double_xp_active(now=None):
    return double_xp_remaining(now) > 0


def xp_multiplier(now=None):
    """Multiply kill XP by this. 2.0 during a celebration, else 1.0."""
    return 2.0 if double_xp_active(now) else 1.0


def apply_xp_multiplier(amount, now=None):
    return int(round(int(amount or 0) * xp_multiplier(now)))


def start_double_xp(who, reason, now=None, seconds=DOUBLE_XP_SECONDS):
    """Open (or extend) a server-wide Double XP window and announce it."""
    now = time.time() if now is None else now
    name = getattr(who, "key", who) or "Someone"
    _conf_set(DOUBLE_XP_KEY, {"until": now + seconds, "who": str(name), "reason": str(reason), "started": now})
    mins = int(round(seconds / 60.0))
    broadcast("|yDouble XP for everyone!|n %s %s. Double experience for %d minutes." % (name, reason, mins))
    return now + seconds


def clear_double_xp():
    _conf_set(DOUBLE_XP_KEY, {})


def double_xp_status(now=None):
    left = double_xp_remaining(now)
    if left <= 0:
        return "Double XP is not active right now."
    st = double_xp_state()
    m, s = divmod(left, 60)
    return "Double XP is active: %s %s. %dm %02ds left." % (
        st.get("who", "Someone"), st.get("reason", "hit a milestone"), m, s)


def _level(char):
    try:
        return int(getattr(char.db, "level", 1) or 1)
    except (TypeError, ValueError):
        return 1


def check_level_milestones(char, now=None):
    """Celebrate the first time a player reaches L10, L20, L30, L50 and beyond."""
    if char is None or getattr(char.db, "is_monster", False):
        return []
    lvl = _level(char)
    seen = getattr(char.db, "doublexp_levels_seen", None)
    if seen is None:
        # First look: record what is already achieved without a retroactive party.
        char.db.doublexp_levels_seen = [m for m in LEVEL_MILESTONES if lvl >= m]
        return []
    seen = set(int(x) for x in seen)
    hit = []
    for m in LEVEL_MILESTONES:
        if lvl >= m and m not in seen:
            seen.add(m)
            hit.append(m)
    if hit:
        char.db.doublexp_levels_seen = sorted(seen)
        start_double_xp(char, "reached level %d" % hit[-1], now=now)
    return hit


def is_boss(target):
    if target is None:
        return False
    db = target.db
    for attr in ("is_boss", "sovereign_boss", "undercroft_boss", "boss", "equipment_boss"):
        if getattr(db, attr, False):
            return True
    return False


def check_boss_kill(char, target, now=None):
    if char is None or not is_boss(target):
        return False
    killed = list(getattr(char.db, "bosses_slain", None) or [])
    first = not killed
    key = str(getattr(target, "key", "boss"))
    if key not in killed:
        killed.append(key)
        char.db.bosses_slain = killed
    if first:
        start_double_xp(char, "slew %s, a first boss kill" % key, now=now)
    return first


def on_monster_died(orig, char, target, args, kwargs):
    """Runtime wrapper around combat.monster_died."""
    before = {}
    boss = is_boss(target)
    active = double_xp_active()
    if active:
        for p in _online_characters():
            before[p.id] = int(getattr(p.db, "xp", 0) or 0)
        if char is not None:
            before[char.id] = int(getattr(char.db, "xp", 0) or 0)
    result = orig(char, target, *args, **kwargs)
    try:
        if active:
            pool = {p.id: p for p in _online_characters()}
            if char is not None:
                pool[char.id] = char
            for pid, p in pool.items():
                gain = int(getattr(p.db, "xp", 0) or 0) - before.get(pid, int(getattr(p.db, "xp", 0) or 0))
                if gain > 0:
                    p.db.xp = int(p.db.xp) + gain
                    p.msg("|yDouble XP: +%d bonus experience.|n" % gain)
                    try:
                        from world import player_stats

                        player_stats.record_xp(p, gain)
                    except Exception:
                        pass
        if char is not None and not getattr(char.db, "is_monster", False):
            if boss:
                check_boss_kill(char, target)
            check_level_milestones(char)
    except Exception:
        pass
    return result


# ------------------------------------------------------------------ online players
def _online_characters():
    from evennia.server.sessionhandler import SESSIONS

    out = []
    seen = set()
    for s in SESSIONS.get_sessions():
        try:
            p = s.get_puppet()
        except Exception:
            p = None
        if p is not None and p.id not in seen:
            seen.add(p.id)
            out.append(p)
    return out


# ------------------------------------------------------------------ LFG and helper
def set_lfg(char, args=""):
    args = (args or "").strip()
    low = args.lower()
    if low in ("off", "no", "stop", "clear"):
        char.db.lfg = False
        char.db.lfg_note = ""
        return "You are no longer looking for a group."
    if low in ("on", ""):
        if not args and getattr(char.db, "lfg", False):
            char.db.lfg = False
            char.db.lfg_note = ""
            return "You are no longer looking for a group."
        char.db.lfg = True
    else:
        char.db.lfg = True
        char.db.lfg_note = args[:60]
    note = getattr(char.db, "lfg_note", "") or ""
    return "You are now looking for a group.%s" % ((" Note: " + note) if note else "")


def set_helper(char, args=""):
    low = (args or "").strip().lower()
    if low in ("off", "no", "stop"):
        char.db.helper = False
        return "You are no longer marked as a helper."
    if low in ("on",):
        char.db.helper = True
    else:
        char.db.helper = not bool(getattr(char.db, "helper", False))
    if char.db.helper:
        return "You are now marked as a helper. New players can find you with who helper."
    return "You are no longer marked as a helper."


def _flag(char, kind):
    if kind == "lfg":
        return bool(getattr(char.db, "lfg", False))
    return bool(getattr(char.db, "helper", False))


def who_filtered(kind, viewer=None):
    rows = [p for p in _online_characters() if _flag(p, kind)]
    rows.sort(key=lambda p: p.key.lower())
    if kind == "lfg":
        title = "LOOKING FOR GROUP (%d)" % len(rows)
        empty = "Nobody is looking for a group."
    else:
        title = "HELPERS ONLINE (%d)" % len(rows)
        empty = "No helpers are online right now."
    lines = [title]
    if not rows:
        lines.append(empty)
        lines.append("Mark yourself with: %s" % kind)
        return "\n".join(lines)
    for p in rows:
        lvl = _level(p)
        guild = str(getattr(p.db, "char_class", "") or "Adventurer")
        lines.append("%s, level %d" % (p.key, lvl))
        lines.append("  %s" % guild[:34])
        note = (getattr(p.db, "lfg_note", "") or "") if kind == "lfg" else ""
        if note:
            lines.append("  %s" % note[:34])
        where = getattr(getattr(p, "location", None), "key", None)
        if where:
            lines.append("  at %s" % str(where)[:31])
    return "\n".join(lines)


# ------------------------------------------------------------------ session summary
def _gold(char):
    try:
        from world.score_sheet import gold_on_hand

        return int(gold_on_hand(char))
    except Exception:
        return int(getattr(char.db, "gold", 0) or 0)


def _rooms(char):
    try:
        from world import explorer_rank

        return len(explorer_rank.explored_ids(char))
    except Exception:
        return 0


def start_session(char, now=None):
    if char is None:
        return
    now = time.time() if now is None else now
    char.db.retention_session = {
        "start": now,
        "gold": _gold(char),
        "kills": int(getattr(char.db, "kills", 0) or 0),
        "rooms": _rooms(char),
        "xp": 0,
    }
    check_level_milestones(char, now=now)


def note_new_room(char):
    pass


def _session_xp(char, start):
    try:
        hist = getattr(char.db, "xp_history", None) or []
        return sum(int(a) for t, a in hist if float(t) >= start)
    except Exception:
        return 0


def fmt_duration(seconds):
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return "%dh %02dm" % (h, m)
    if m:
        return "%dm %02ds" % (m, s)
    return "%ds" % s


def fortune(rng=None):
    return (rng or random).choice(FORTUNES)


def session_summary(char, now=None, rng=None):
    now = time.time() if now is None else now
    sess = getattr(char.db, "retention_session", None)
    if not hasattr(sess, "get") or not sess.get("start"):
        start = now
        try:
            from world import player_stats

            start = float((player_stats._get_dict(char, "session_stats") or {}).get("login_ts") or now)
        except Exception:
            pass
        sess = {"start": start, "gold": _gold(char), "kills": int(getattr(char.db, "kills", 0) or 0),
                "rooms": _rooms(char)}
    lines = ["SESSION SUMMARY"]
    lines.append("Time played: %s" % fmt_duration(now - float(sess["start"])))
    lines.append("XP earned: %d" % _session_xp(char, float(sess["start"])))
    lines.append("Gold earned: %d" % max(0, _gold(char) - int(sess.get("gold", 0) or 0)))
    lines.append("Monsters slain: %d" % max(0, int(getattr(char.db, "kills", 0) or 0) - int(sess.get("kills", 0) or 0)))
    lines.append("New rooms explored: %d" % max(0, _rooms(char) - int(sess.get("rooms", 0) or 0)))
    lines.append("")
    lines.append(fortune(rng))
    return "\n".join(lines)


# ------------------------------------------------------------------ prompt helper
PARTY_AREAS = ("gossamer_swamp", "goblin_warren", "farmland")


def zone_tag(room):
    if room is None:
        return "[WILD]"
    db = room.db
    area = str(getattr(db, "area_id", "") or "").lower()
    if getattr(db, "safe", False) or getattr(db, "is_safe", False):
        return "[SAFE]"
    if getattr(db, "is_lair", False) or getattr(db, "boss_lair", False) or "lair" in area:
        return "[LAIR]"
    if getattr(db, "party_zone", False) or area in PARTY_AREAS or "party" in area:
        return "[PARTY]"
    if getattr(db, "is_dungeon", False):
        return "[LAIR]"
    return "[WILD]"


def tnl_pct(char):
    """Percent progress through the current level, 0 to 100."""
    try:
        from world import combat

        lvl = _level(char)
        need = int(combat.xp_to_next(lvl))
        xp = int(getattr(char.db, "xp", 0) or 0)
        if need <= 0:
            return 100.0
        return max(0.0, min(100.0, 100.0 * xp / float(need)))
    except Exception:
        return 0.0


def prompt_text(char):
    hp = int(getattr(char.db, "hp", 0) or 0)
    mhp = int(getattr(char.db, "max_hp", hp) or hp)
    sp = getattr(char.db, "sp", None)
    parts = ["%d/%dhp" % (hp, mhp)]
    if sp is not None:
        parts.append("%dsp" % int(sp or 0))
    parts.append("%d%%tnl" % int(tnl_pct(char)))
    return "%s <%s>" % (zone_tag(getattr(char, "location", None)), " ".join(parts))


# ------------------------------------------------------------------ screen reader
def screenreader_state(session):
    try:
        return bool(session.protocol_flags.get("SCREENREADER", False))
    except Exception:
        return False


def set_screenreader(session, on):
    session.protocol_flags["SCREENREADER"] = bool(on)
    try:
        session.sessionhandler.server_data_out(session, "client_options", SCREENREADER=bool(on))
    except Exception:
        pass
    return bool(on)


# ------------------------------------------------------------------ login and logout hooks
_HOOKED = False


def install_hooks():
    global _HOOKED
    if _HOOKED:
        return
    _HOOKED = True
    try:
        from typeclasses.characters import Character

        orig_post = Character.at_post_puppet
        orig_un = Character.at_post_unpuppet
        if not getattr(orig_post, "_retention", False):
            def at_post_puppet(self, *a, _orig=orig_post, **kw):
                res = _orig(self, *a, **kw)
                try:
                    if not getattr(self.db, "is_monster", False):
                        start_session(self)
                except Exception:
                    pass
                return res

            def at_post_unpuppet(self, *a, _orig=orig_un, **kw):
                try:
                    if not getattr(self.db, "is_monster", False) and self.sessions.count() <= 1:
                        self.msg(session_summary(self))
                except Exception:
                    pass
                return _orig(self, *a, **kw)

            at_post_puppet._retention = True
            at_post_unpuppet._retention = True
            Character.at_post_puppet = at_post_puppet
            Character.at_post_unpuppet = at_post_unpuppet
    except Exception:
        pass
    try:
        from world import explorer_rank

        explorer_rank.install()
    except Exception:
        pass
