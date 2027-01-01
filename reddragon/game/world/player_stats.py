"""
Live session and lifetime player statistics for HOLM.

Backs the classic Islands of Myth commands la, xpwho and summary.

Storage (per character):
  char.db.lifetime_stats  dict of lifetime counters
  char.db.session_stats   dict of current session counters plus login_ts
  char.db.xp_history      list of (timestamp, amount) XP gains, last 2 hours

Every public helper is safe to call from the combat loop: failures are
swallowed and logged, never raised into gameplay.
"""

import time
from collections.abc import Mapping

WINDOW = 7200          # xpwho looks back 2 hours
BUCKETS = (1800, 3600, 5400, 7200)
UPDATE_PERIOD = 1800   # xpwho footer counts down to the next 30 minute boundary

COUNTERS = (
    "exp_earned",
    "crits_inflicted",
    "crits_taken",
    "stuns_inflicted",
    "stuns_taken",
    "dodges",
    "deaths",
    "reincs",
)

SUMMARY_ROWS = (
    ("Experience per minute", "exp_per_minute"),
    ("Criticals inflicted", "crits_inflicted"),
    ("Criticals taken", "crits_taken"),
    ("Stuns inflicted", "stuns_inflicted"),
    ("Stuns taken", "stuns_taken"),
    ("Dodges performed", "dodges"),
    ("# deaths", "deaths"),
    ("# reincs", "reincs"),
)


def _log():
    try:
        from evennia.utils import logger

        logger.log_trace()
    except Exception:
        pass


def _is_player(obj):
    if obj is None:
        return False
    try:
        if getattr(obj.db, "is_monster", False):
            return False
    except Exception:
        pass
    try:
        if getattr(obj, "has_account", False) or getattr(obj, "db_account", None):
            return True
        return bool(obj.is_typeclass("typeclasses.characters.Character", exact=False))
    except Exception:
        return False


def _blank():
    return {k: 0 for k in COUNTERS}


def _get_dict(char, name):
    try:
        val = getattr(char.db, name, None)
    except Exception:
        val = None
    data = _blank()
    if isinstance(val, Mapping):
        for k, v in val.items():
            data[k] = v
    return data


def _set_dict(char, name, data):
    setattr(char.db, name, dict(data))


def ensure(char, now=None):
    """Make sure both stat dicts exist. Returns (lifetime, session)."""
    now = time.time() if now is None else now
    life = _get_dict(char, "lifetime_stats")
    life.setdefault("playtime_seconds", 0)
    sess = _get_dict(char, "session_stats")
    if not sess.get("login_ts"):
        sess["login_ts"] = now
    _set_dict(char, "lifetime_stats", life)
    _set_dict(char, "session_stats", sess)
    return life, sess


def _bump(char, key, amount=1):
    if char is None or not amount:
        return
    life, sess = ensure(char)
    life[key] = int(life.get(key, 0) or 0) + int(amount)
    sess[key] = int(sess.get(key, 0) or 0) + int(amount)
    _set_dict(char, "lifetime_stats", life)
    _set_dict(char, "session_stats", sess)


# ------------------------------------------------------------------ login
def record_login(char, now=None):
    """Start a fresh session for this character."""
    try:
        now = time.time() if now is None else now
        life = _get_dict(char, "lifetime_stats")
        life.setdefault("playtime_seconds", 0)
        _set_dict(char, "lifetime_stats", life)
        sess = _blank()
        sess["login_ts"] = now
        _set_dict(char, "session_stats", sess)
    except Exception:
        _log()


def record_logout(char, now=None):
    """Fold the finished session's play time into the lifetime total."""
    try:
        now = time.time() if now is None else now
        life, sess = ensure(char, now)
        start = float(sess.get("login_ts") or now)
        elapsed = max(0.0, now - start)
        if sess.get("closed"):
            return
        life["playtime_seconds"] = float(life.get("playtime_seconds", 0) or 0) + elapsed
        sess["closed"] = True
        sess["closed_ts"] = now
        _set_dict(char, "lifetime_stats", life)
        _set_dict(char, "session_stats", sess)
    except Exception:
        _log()


def session_seconds(char, now=None):
    now = time.time() if now is None else now
    _, sess = ensure(char, now)
    start = float(sess.get("login_ts") or now)
    end = float(sess.get("closed_ts") or now) if sess.get("closed") else now
    return max(0.0, end - start)


def lifetime_seconds(char, now=None):
    now = time.time() if now is None else now
    life, sess = ensure(char, now)
    total = float(life.get("playtime_seconds", 0) or 0)
    if not sess.get("closed"):
        total += session_seconds(char, now)
    return total


# ------------------------------------------------------------------ events
def _history(char):
    try:
        hist = getattr(char.db, "xp_history", None) or []
        return [(float(t), int(a)) for t, a in hist]
    except Exception:
        return []


def record_xp(char, amount, now=None):
    try:
        amount = int(amount or 0)
        if char is None or amount <= 0:
            return
        from world.character_creation import rewards_allowed
        if not rewards_allowed(char):
            return
        now = time.time() if now is None else now
        _bump(char, "exp_earned", amount)
        hist = _history(char)
        hist.append((now, amount))
        horizon = max([now, time.time()] + [t for t, _ in hist])
        hist = [(t, a) for t, a in hist if horizon - t <= WINDOW]
        char.db.xp_history = hist
    except Exception:
        _log()


def record_crit(attacker, defender):
    """A critical hit landed: count it for the attacker and the defender."""
    try:
        if _is_player(attacker):
            _bump(attacker, "crits_inflicted")
        if _is_player(defender):
            _bump(defender, "crits_taken")
    except Exception:
        _log()


def record_stun(attacker, defender):
    try:
        if _is_player(attacker):
            _bump(attacker, "stuns_inflicted")
        if _is_player(defender):
            _bump(defender, "stuns_taken")
    except Exception:
        _log()


def record_dodge(defender):
    try:
        if _is_player(defender):
            _bump(defender, "dodges")
    except Exception:
        _log()


def record_death(char):
    try:
        if char is not None:
            from world import llm_ruler
            llm_ruler.record_death(char)
    except Exception:
        pass
    try:
        if char is not None:
            _bump(char, "deaths")
    except Exception:
        _log()


def record_reinc(char):
    try:
        if char is not None:
            _bump(char, "reincs")
    except Exception:
        _log()


# ------------------------------------------------------------------ summary
def _per_minute(exp, seconds):
    minutes = seconds / 60.0
    if minutes < 1.0:
        minutes = 1.0 if seconds > 0 else 0.0
    if minutes <= 0:
        return 0
    return int(round(exp / minutes))


def get_summary_rows(char, now=None):
    """Return dict with login_seconds, session_exp and rows [(label, sess, life)]."""
    now = time.time() if now is None else now
    life, sess = ensure(char, now)
    s_secs = session_seconds(char, now)
    l_secs = lifetime_seconds(char, now)
    rows = []
    for label, key in SUMMARY_ROWS:
        if key == "exp_per_minute":
            s_val = _per_minute(int(sess.get("exp_earned", 0) or 0), s_secs)
            l_val = _per_minute(int(life.get("exp_earned", 0) or 0), l_secs)
        else:
            s_val = int(sess.get(key, 0) or 0)
            l_val = int(life.get(key, 0) or 0)
        rows.append((label, s_val, l_val))
    return {
        "login_seconds": s_secs,
        "session_exp": int(sess.get("exp_earned", 0) or 0),
        "rows": rows,
    }


def fmt_duration(seconds):
    seconds = int(max(0, seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return "%dh%02dm%02ds" % (h, m, s)
    return "%dm%02ds" % (m, s)


def format_summary(char, now=None):
    data = get_summary_rows(char, now)
    top = "_" * 38
    bot = "'" + "-" * 36 + "'"
    short_labels = {
        "Experience per minute": "Exp/min",
        "Criticals inflicted": "Crits dealt",
        "Criticals taken": "Crits taken",
        "Stuns inflicted": "Stuns dealt",
        "Stuns taken": "Stuns taken",
        "Dodges performed": "Dodges",
        "# deaths": "Deaths",
        "# reincs": "Reincs",
    }
    lines = [
        "SUMMARY",
        "Login time: %s  Exp Earned: %s" % (fmt_duration(data["login_seconds"]), "{:,}".format(data["session_exp"])),
        top,
        "|Today's session   |   Total to date |",
        "|%-16s|%9s|%9s|" % ("Category", "Session", "Total"),
        bot,
    ]
    for label, s_val, l_val in data["rows"]:
        sl = short_labels.get(label, label)[:16]
        lines.append("|%-16s|%9s|%9s|" % (sl, "{:,}".format(s_val), "{:,}".format(l_val)))
    lines.append(bot)
    return "\n".join(lines)


# ------------------------------------------------------------------ xpwho
def xp_buckets(char, now=None):
    now = time.time() if now is None else now
    hist = _history(char)
    out = []
    for span in BUCKETS:
        out.append(sum(a for t, a in hist if 0 <= now - t <= span))
    return out


def next_update_seconds(now=None):
    now = time.time() if now is None else now
    return int(UPDATE_PERIOD - (now % UPDATE_PERIOD))


def get_xpwho_rows(online_chars, now=None):
    now = time.time() if now is None else now
    rows = []
    for ch in online_chars or []:
        try:
            rows.append((ch.key, xp_buckets(ch, now)))
        except Exception:
            _log()
    rows.sort(key=lambda r: (-r[1][3], r[0].lower()))
    return rows


def format_xpwho(online_chars, now=None):
    now = time.time() if now is None else now
    sep = "+=" * 19
    lines = [
        "Exp earned over the last 2 hours",
        "30 Minutes to 120 Minutes",
        "%-9s %6s %6s %6s %7s" % ("Name", "30m", "60m", "90m", "120m"),
        sep,
    ]
    rows = get_xpwho_rows(online_chars, now)
    for name, b in rows:
        lines.append("%-9s %6s %6s %6s %7s" % (
            name[:9], "{:,}".format(b[0]), "{:,}".format(b[1]), "{:,}".format(b[2]), "{:,}".format(b[3])))
    lines.append(sep)
    lines.append("Next update in %s." % fmt_duration(next_update_seconds(now)))
    return "\n".join(lines)


# ------------------------------------------------------------------ la
LA_BAR = "=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-"


def _pronouns(char):
    g = str(getattr(char.db, "gender", "") or "").lower()
    if g in ("male", "m", "he"):
        return "He"
    if g in ("female", "f", "she"):
        return "She"
    return "They"


def _verb(pronoun, singular, plural):
    return plural if pronoun == "They" else singular


def _race_name(char):
    race = getattr(char.db, "race", None)
    return str(race) if race else "adventurer"


def _gear_rows(char):
    rows = []
    try:
        from commands.equipment import SLOT_ORDER, wielded_items, worn_map

        worn = worn_map(char)
        for slot in SLOT_ORDER:
            if slot == "weapon":
                for w in wielded_items(char):
                    rows.append("%s [%s]" % (w.key, "both hands" if w.db.two_handed else "weapon"))
                continue
            item = worn.get(slot)
            if item:
                rows.append("%s [%s]" % (item.key, slot))
        for slot, item in worn.items():
            if slot not in SLOT_ORDER:
                rows.append("%s [%s]" % (item.key, slot))
    except Exception:
        _log()
    return rows


# Canonical DaranMadrox 10 health condition bands (percent -> phrase).
HEALTH_PHRASE_BANDS = (
    (100, "in excellent shape"),
    (80, "in good shape"),
    (65, "suffering from minor cuts"),
    (60, "somewhat hurt"),
    (50, "somewhat hurt"),
    (40, "not in good shape"),
    (35, "not in good shape"),
    (20, "in bad shape"),
    (5, "in very bad shape"),
    (0, "in awful shape"),
)


def health_condition_for_pct(pct):
    """Return canonical health phrase for a 0..100 health percentage."""
    p = max(0.0, float(pct))
    for threshold, phrase in HEALTH_PHRASE_BANDS:
        if p >= threshold:
            return phrase
    return HEALTH_PHRASE_BANDS[-1][1]


def health_phrase(char, pronoun="They"):
    try:
        hp = int(char.db.hp or 0)
        mx = int(char.db.max_hp or 0)
    except Exception:
        hp, mx = 0, 0
    pct = (100.0 * hp / float(mx)) if mx > 0 else 100.0
    is_ = _verb(pronoun, "is", "are")
    cond = health_condition_for_pct(pct)
    return "%s %s %s." % (pronoun, is_, cond)


def format_la(char):
    pronoun = _pronouns(char)
    race = _race_name(char)
    lines = [LA_BAR]
    title = getattr(char.db, "la_title", None)
    if title:
        lines.append(str(title))
    elif race.lower() in ("adventurer", "ghost"):
        lines.append("%s the Adventurer  " % char.key)
    else:
        lines.append("%s the %s  " % (char.key, race[:1].upper() + race[1:]))
    lines.append("%s %s a member of the %s race." % (pronoun, _verb(pronoun, "is", "are"), race.lower()))
    badges = getattr(char.db, "event_badges", None) or []
    for badge in badges:
        lines.append(str(badge))
    try:
        from world import prestige

        if prestige.prestige_rank(char):
            lines.append("%s %s %s." % (pronoun, _verb(pronoun, "is", "are"), prestige.prestige_label(char)))
    except Exception:
        pass
    bio = getattr(char.db, "bio", None) or getattr(char.db, "plan", None)
    if bio:
        lines.append(str(bio))
    lines.append(" ")
    lines.append(LA_BAR)
    lines.append(" ")
    inner = 70
    border = "   " + "." * inner
    rows = _gear_rows(char) or ["(wearing nothing notable)"]
    lines.append(border)
    for row in rows:
        lines.append("   ." + row.center(inner - 2) + ".")
    lines.append(border)
    scars = getattr(char.db, "scars", None)
    if scars is None:
        life = _get_dict(char, "lifetime_stats")
        scars = int(life.get("deaths", 0) or 0)
    scars = int(scars or 0)
    lines.append("%s %s %d scar%s." % (pronoun, _verb(pronoun, "has", "have"), scars, "" if scars == 1 else "s"))
    clan = getattr(char.db, "clan", None)
    if clan:
        lines.append("%s %s a tattoo of %s." % (pronoun, _verb(pronoun, "wears", "wear"), clan))
    lines.append(health_phrase(char, pronoun))
    return "\n".join(lines)
