"""
Login handler for HOLM.

  <name>            Ask for the password of an existing saved character.
  <name> <password> Log in to an existing account with its password.
  connect <name> <password>
                    Same as above (login, conn, con and co also work).
  N                 Create a fresh Level 1 ephemeral character with a temporary
                    name (e.g. Kaelen) and enter the Adventurers' Guild
                    Entrance immediately. Does NOT auto-save on disconnect; type
                    'save <name> <password>' in-game to claim a permanent name,
                    choose a password and keep it.

Saved characters always need their password. The browser client can also
resume a dropped session with a signed, expiring per-account token (see
server.conf.login_tokens), which keeps mobile auto-reconnect seamless.
"""

import random
import secrets
import time

from twisted.internet import reactor

WIZARD_ACCOUNT = "sebastian"
BUILDER_ACCOUNT = "builder"
AUTOLOGIN_DELAY = 3.0

MIN_PASSWORD_LEN = 6

# Brute-force throttle. After this many wrong passwords inside the window,
# the address (or the targeted account) is locked out for a cooling period.
MAX_FAILURES = 5
FAILURE_WINDOW = 300.0
LOCKOUT_SECONDS = 300.0

# Lines that belong to Evennia's own unlogged-in command set when typed alone.
PASSTHROUGH_VERBS = {
    "help", "quit", "look", "l", "create", "cre", "cr", "encoding",
    "screenreader", "info", "who", "guest",
}
LOGIN_VERBS = ("login", "connect", "conn", "con", "co")

GENERIC_FAIL = "Login failed: wrong character name or password."
LOCKED_MSG = "Too many failed login attempts. Please wait a few minutes and try again."
PASSWORD_PROMPT = "Password for %s (not shown to others, just type it and press Enter):"

_failures = {}
_locked_until = {}


def cancel_autologin(session):
    """Stop a pending auto login for this session."""
    call = getattr(session, "_reddragon_autologin_call", None)
    session._reddragon_autologin_call = None
    session._reddragon_autologin_pending = False
    if call is not None:
        try:
            if call.active():
                call.cancel()
        except Exception:
            pass


IP_AUTOLOGIN_TTL = 7 * 86400
IP_AUTOLOGIN_CONFIG_KEY = "holm_ip_autologin_map"
_IGNORED_AUTOLOGIN_IPS = {"", "127.0.0.1", "::1", "localhost", "0.0.0.0"}


def _load_ip_autologin_map():
    try:
        from evennia.server.models import ServerConfig
        raw = ServerConfig.objects.conf(IP_AUTOLOGIN_CONFIG_KEY, default=None)
        return dict(raw) if isinstance(raw, dict) else {}
    except Exception:
        return {}


def _save_ip_autologin_map(data):
    try:
        from evennia.server.models import ServerConfig
        ServerConfig.objects.conf(IP_AUTOLOGIN_CONFIG_KEY, value=dict(data))
    except Exception:
        pass


def record_ip_autologin_on_levelup(char):
    """Once a character levels up (level >= 2), auto-save it and bind it to its IP for ~7 days."""
    if char is None or not hasattr(char, "db"):
        return False
    if int(getattr(char.db, "level", 1) or 1) < 2:
        return False
    acct = getattr(char, "account", None)
    if acct is None:
        return False
    uname = str(getattr(acct, "username", "") or "")
    low = uname.lower()
    if low in (WIZARD_ACCOUNT, BUILDER_ACCOUNT) or low.startswith(("playbot_", "mapbot_")):
        return False
    # Auto-save ephemeral character on first level-up so it survives disconnects.
    if getattr(acct.db, "ephemeral", False):
        acct.db.ephemeral = False
        char.db.ephemeral = False
        char.msg("|gLevel 2 reached. Your character is now auto-saved to your connection for 7 days.|n")
    sessions = []
    try:
        sessions = list(char.sessions.all())
    except Exception:
        sessions = []
    if not sessions:
        return False
    ip = _client_ip(sessions[0])
    if ip in _IGNORED_AUTOLOGIN_IPS:
        return False
    now = time.time()
    mapping = _load_ip_autologin_map()
    # Prune expired entries
    mapping = {k: v for k, v in mapping.items() if isinstance(v, dict) and (now - float(v.get("ts", 0))) < IP_AUTOLOGIN_TTL}
    mapping[ip] = {"account": uname, "char_id": char.id, "ts": now}
    _save_ip_autologin_map(mapping)
    return True


def try_ip_autologin(session):
    """If this non-loopback IP has an auto-saved character within 7 days, log straight into it."""
    if getattr(session, "logged_in", False) or not _session_alive(session):
        return False
    ip = _client_ip(session)
    if ip in _IGNORED_AUTOLOGIN_IPS:
        return False
    mapping = _load_ip_autologin_map()
    entry = mapping.get(ip)
    if not isinstance(entry, dict):
        return False
    now = time.time()
    if (now - float(entry.get("ts", 0))) >= IP_AUTOLOGIN_TTL:
        mapping.pop(ip, None)
        _save_ip_autologin_map(mapping)
        return False
    uname = str(entry.get("account") or "").strip()
    if not uname:
        return False
    ok = login_named(session, uname)
    if ok:
        entry["ts"] = now
        mapping[ip] = entry
        _save_ip_autologin_map(mapping)
    return ok


def schedule_autologin(session):
    """Auto-login returning players by IP if they have a levelled character within 7 days."""
    if getattr(session, "logged_in", False):
        return
    session._reddragon_autologin_pending = False
    try:
        if try_ip_autologin(session):
            return
    except Exception:
        pass


def _session_alive(session):
    handler = getattr(session, "sessionhandler", None)
    if handler is None:
        return False
    return handler.get(session.sessid) is session


def login_named(session, account_name):
    """Log this session into the named account. Only call after a credential check."""
    if getattr(session, "logged_in", False):
        return False
    if not _session_alive(session):
        return False
    from evennia.accounts.models import AccountDB

    account = AccountDB.objects.filter(username__iexact=account_name).first()
    if not account:
        session.msg(GENERIC_FAIL)
        return False
    session.sessionhandler.login(session, account)
    return True


NAMED_ADVENTURERS = (
    "Kaelen",
    "Bram",
    "Lyra",
    "Torin",
    "Vesper",
    "Doran",
    "Sera",
    "Mirek",
    "Orla",
    "Fenris",
)

FALLBACK_ADVENTURERS = (
    "Alden",
    "Corin",
    "Elowen",
    "Garrick",
    "Halvar",
    "Isolde",
    "Joren",
    "Kestrel",
    "Linden",
    "Nolan",
    "Oswin",
    "Perrin",
    "Rowan",
    "Soren",
    "Talia",
    "Ulric",
    "Varen",
    "Wren",
    "Yorick",
    "Zara",
)


def _name_is_free(cand):
    from evennia.accounts.models import AccountDB
    from evennia.objects.models import ObjectDB

    return (
        not AccountDB.objects.filter(username__iexact=cand).exists()
        and not ObjectDB.objects.filter(db_key__iexact=cand).exists()
    )


def _unique_temp_name():
    for cand in NAMED_ADVENTURERS:
        if _name_is_free(cand):
            return cand
    pool = list(FALLBACK_ADVENTURERS)
    random.shuffle(pool)
    for cand in pool:
        if _name_is_free(cand):
            return cand
    for suffix in range(2, 100):
        base = random.choice(NAMED_ADVENTURERS)
        cand = "%s%d" % (base, suffix)
        if _name_is_free(cand):
            return cand
    return "Adventurer%s" % secrets.token_hex(2)


def login_new_ephemeral(session):
    """Create a fresh Level 1 ephemeral character with a temporary name and log in."""
    if getattr(session, "logged_in", False):
        return False
    if not _session_alive(session):
        return False

    from evennia.utils import logger
    from typeclasses.accounts import Account
    from typeclasses.characters import adventurer_guild_start
    from world.combat import ensure_player_stats
    from world import prestige as P

    from django.conf import settings
    from evennia.comms.models import ChannelDB
    from evennia.utils import create as ev_create

    temp_name = _unique_temp_name()
    # Create ephemeral account without PBKDF2 password hashing (~1.6s saved on 1 vCPU).
    # A real password is set when the player runs 'save <name> <password>'.
    try:
        account = ev_create.create_account(
            temp_name,
            "",
            None,
            permissions=settings.PERMISSION_ACCOUNT_DEFAULT,
            typeclass=Account,
        )
        account.set_unusable_password()
        account.save(update_fields=["password"])
        account.db.FIRST_LOGIN = True
        for chan_info in getattr(settings, "DEFAULT_CHANNELS", ()):
            chankey = chan_info.get("key") if isinstance(chan_info, dict) else None
            if chankey:
                channel = ChannelDB.objects.get_channel(chankey)
                if channel and channel.access(account, "listen"):
                    channel.connect(account)
    except Exception:
        logger.log_trace()
        session.msg("Could not create a temporary character right now. Please try again.")
        return False

    account.db.ephemeral = True
    start_room = adventurer_guild_start()
    existing_chars = list(account.characters.all())
    char = existing_chars[0] if existing_chars else None
    char_errs = []
    if char is None:
        char, char_errs = account.create_character(
            key=temp_name,
            typeclass="typeclasses.characters.Character",
            location=start_room,
            home=start_room,
        )
    if not char:
        logger.log_err("Ephemeral character creation failed: %s" % (char_errs,))
        try:
            account.delete()
        except Exception:
            pass
        session.msg("Could not create a temporary character right now. Please try again.")
        return False

    if start_room:
        char.location = start_room
        char.home = start_room
    char.db.ephemeral = True
    char.db.level = 1
    char.db.xp = 0
    char.db.guild_level = 0
    from world import races as R
    ensure_player_stats(char)
    R.ensure_race(char)
    P.ensure(char)
    char.ndb._race_prompt_shown = True

    session.sessionhandler.login(session, account)
    session.msg(
        "Welcome, %s. You start at Level 1 with a temporary name.\n"
        "Take your time and look around. If you would like to keep this character, "
        "type |wsave <name> <password>|n before you leave, replacing <name> with the name you want "
        "and <password> with a password only you know.\n\n%s"
        % (temp_name, R.format_race_creation_prompt())
    )
    return True


def _cleanup_ephemeral_account(account_id):
    """Delete an unsaved ephemeral account and its character after disconnect."""
    from evennia.accounts.models import AccountDB
    from evennia.utils import logger
    from typeclasses.characters import adventurer_guild_start

    try:
        account = AccountDB.objects.filter(id=account_id).first()
        if not account:
            return
        if not account.db.ephemeral:
            return
        if account.sessions.all():
            return
        start_room = adventurer_guild_start()
        chars = list(account.characters.all())
        for char in chars:
            try:
                from world.combat import stop_combat
                stop_combat(char)
            except Exception:
                pass
            # Return any playground floor weapons back to the guild entrance before deletion.
            for item in list(char.contents):
                if item.db.playground_weapon_id and start_room:
                    item.db.wielded = False
                    item.db.worn_slot = None
                    item.move_to(start_room, quiet=True)
            try:
                char.delete()
            except Exception:
                logger.log_trace()
        try:
            account.delete()
        except Exception:
            logger.log_trace()
    except Exception:
        logger.log_trace()


def schedule_ephemeral_cleanup(account):
    """Schedule deletion of an unsaved ephemeral account once disconnect finishes."""
    if not account or not getattr(account.db, "ephemeral", False):
        return
    reactor.callLater(0.5, _cleanup_ephemeral_account, account.id)


def autologin(session, account_name=WIZARD_ACCOUNT):
    """Kept for compatibility. Never logs anyone in without credentials."""
    session._reddragon_autologin_call = None
    session._reddragon_autologin_pending = False
    return None


# ---------------------------------------------------------------------------
# Brute-force throttle
# ---------------------------------------------------------------------------

def _client_ip(session):
    addr = getattr(session, "address", None)
    if isinstance(addr, (tuple, list)) and addr:
        addr = addr[0]
    return str(addr or "unknown")


# Every browser player reaches the game through the local relay, so all web
# sessions share 127.0.0.1. Locking by address would let one attacker lock out
# everybody, so throttling is per targeted account plus per connection.
LOOPBACK = {"127.0.0.1", "::1", "localhost", "unknown"}


def _keys(session, name):
    keys = []
    if name:
        keys.append("acct:" + name.lower())
    ip = _client_ip(session)
    if ip not in LOOPBACK:
        keys.append("ip:" + ip)
    return keys


def is_locked(session, name=None, now=None):
    now = time.time() if now is None else now
    if getattr(session, "_holm_locked_until", 0) > now:
        return True
    for key in _keys(session, name):
        until = _locked_until.get(key, 0)
        if until > now:
            return True
        if until:
            _locked_until.pop(key, None)
    return False


def note_failure(session, name=None, now=None):
    now = time.time() if now is None else now
    session._holm_session_failures = getattr(session, "_holm_session_failures", 0) + 1
    if session._holm_session_failures >= MAX_FAILURES:
        session._holm_locked_until = now + LOCKOUT_SECONDS
        session._holm_session_failures = 0
    for key in _keys(session, name):
        stamps = [t for t in _failures.get(key, []) if now - t < FAILURE_WINDOW]
        stamps.append(now)
        _failures[key] = stamps
        if len(stamps) >= MAX_FAILURES:
            _locked_until[key] = now + LOCKOUT_SECONDS
            _failures[key] = []


def note_success(session, name=None):
    session._holm_session_failures = 0
    for key in _keys(session, name):
        _failures.pop(key, None)
        _locked_until.pop(key, None)


def reset_throttle():
    """Clear throttle state (tests)."""
    _failures.clear()
    _locked_until.clear()


# ---------------------------------------------------------------------------
# Password checks
# ---------------------------------------------------------------------------

_dummy_hash = None


def _dummy_check(password):
    """Spend the same hashing time for unknown names, to avoid enumeration by timing."""
    global _dummy_hash
    from django.contrib.auth.hashers import check_password, make_password

    if _dummy_hash is None:
        _dummy_hash = make_password(secrets.token_urlsafe(12))
    check_password(password or "", _dummy_hash)


def password_problem(password):
    """Return an error string if the password is not acceptable, else None."""
    if not password or len(password) < MIN_PASSWORD_LEN:
        return "Please choose a password with at least %d characters." % MIN_PASSWORD_LEN
    if len(password) > 128:
        return "Please choose a password with at most 128 characters."
    return None


def check_credentials(session, name, password):
    """
    Verify name and password with throttling. Logs the session in on success.
    Returns True on success.
    """
    from evennia.accounts.models import AccountDB
    from evennia.utils import logger

    if is_locked(session, name):
        session.msg(LOCKED_MSG)
        return False
    account = AccountDB.objects.filter(username__iexact=name).first() if name else None
    ok = False
    if account is not None and password:
        try:
            ok = bool(account.check_password(password))
        except Exception:
            ok = False
        if ok and hasattr(account, "is_active") and not account.is_active:
            ok = False
        if ok and getattr(account.db, "ephemeral", False):
            # Unsaved temporary characters cannot be reclaimed by name.
            ok = False
    else:
        _dummy_check(password)
    if not ok:
        note_failure(session, name)
        logger.log_sec(
            "HOLM failed login for %r from %s." % (name, _client_ip(session))
        )
        session.msg(GENERIC_FAIL)
        if is_locked(session, name):
            session.msg(LOCKED_MSG)
        return False
    note_success(session, name)
    session._holm_pending_login = None
    return login_named(session, account.username)


def _split_login_line(text):
    """Split a login line, honouring double quotes around names or passwords."""
    parts = []
    cur = ""
    in_quote = False
    seen = False
    for ch in text:
        if ch == '"':
            in_quote = not in_quote
            seen = True
            continue
        if ch.isspace() and not in_quote:
            if cur or seen:
                parts.append(cur)
            cur = ""
            seen = False
            continue
        cur += ch
    if cur or seen:
        parts.append(cur)
    return parts


def _account_exists(name):
    from evennia.accounts.models import AccountDB

    return AccountDB.objects.filter(username__iexact=name).exists()


def handle_prelogin_text(session, text):
    """
    Handle one line typed before login.

    Returns True if the line was consumed and must not reach the command parser.
    """
    if getattr(session, "logged_in", False):
        return False
    session._reddragon_autologin_cancelled = True
    cancel_autologin(session)

    raw = text or ""
    stripped = raw.strip()

    # Evennia runs its unlogged-in look command on connect to show the
    # connection screen. It is not player input, so never treat it as a name.
    if stripped.startswith("__unloggedin_"):
        return False

    pending = getattr(session, "_holm_pending_login", None)
    if pending:
        # This line is the password. Keep it exactly as typed apart from line ends.
        password = raw.strip("\r\n")
        session._holm_pending_login = None
        if not password.strip():
            session.msg("Login cancelled.")
            return True
        check_credentials(session, pending, password)
        return True

    if stripped == "":
        session.msg(
            "Welcome to HOLM. If you are new, type N to start. "
            "If you have played before, type your character name and then your password."
        )
        return True

    parts = _split_login_line(stripped)
    verb = parts[0].lower()

    if len(parts) == 1 and verb in ("n", "new"):
        login_new_ephemeral(session)
        return True

    if verb in LOGIN_VERBS and len(parts) >= 2:
        if len(parts) == 2 and parts[1].lower() == "guest":
            return False
        name = parts[1]
        if len(parts) >= 3:
            password = parts[2] if len(parts) == 3 else " ".join(parts[2:])
            check_credentials(session, name, password)
            return True
        session._holm_pending_login = name
        session.msg(PASSWORD_PROMPT % name)
        return True

    if verb in LOGIN_VERBS and len(parts) == 1:
        session.msg("Usage: connect <character name> <password>")
        return True

    if len(parts) == 1:
        if verb in PASSTHROUGH_VERBS:
            return False
        # A bare word: treat it as a character name and ask for the password.
        # Ask even when the name does not exist, so the prompt does not reveal
        # which character names are registered.
        session._holm_pending_login = parts[0]
        session.msg(PASSWORD_PROMPT % parts[0])
        return True

    if len(parts) == 2 and verb not in PASSTHROUGH_VERBS:
        # "<name> <password>" on one line.
        check_credentials(session, parts[0], parts[1])
        return True

    return False
