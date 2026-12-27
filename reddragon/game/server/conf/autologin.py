"""
Delayed auto login for Reddragon.

A new telnet or webclient session waits 3 seconds. If nothing is typed,
the session logs in as the wizard account "sebastian".

Any input during those 3 seconds cancels the timer:
  Enter (empty line) logs in as sebastian immediately.
  login builder, builder, or connect builder [password] logs in as builder.
  login sebastian or connect sebastian logs in as sebastian.
  Anything else stays on the unlogged-in command set.

The timer is also cancelled if the session disconnects.
"""

from twisted.internet import reactor

WIZARD_ACCOUNT = "sebastian"
BUILDER_ACCOUNT = "builder"
AUTOLOGIN_DELAY = 3.0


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


def schedule_autologin(session):
    """Wait 3 seconds, then log in as sebastian if the client stayed silent."""
    if getattr(session, "logged_in", False):
        return
    if getattr(session, "_reddragon_autologin_cancelled", False):
        return
    if getattr(session, "_reddragon_autologin_pending", False):
        return
    session._reddragon_autologin_pending = True
    session._reddragon_autologin_call = reactor.callLater(
        AUTOLOGIN_DELAY, autologin, session, WIZARD_ACCOUNT
    )
    try:
        session.msg(
            "Connecting as sebastian in 3s... (or type 'login builder' now)"
        )
    except Exception:
        pass


def _session_alive(session):
    handler = getattr(session, "sessionhandler", None)
    if handler is None:
        return False
    return handler.get(session.sessid) is session


def login_named(session, account_name):
    """Log this session into the named account, if it still exists and is unlogged."""
    if getattr(session, "logged_in", False):
        return False
    if not _session_alive(session):
        return False
    from evennia.accounts.models import AccountDB

    account = AccountDB.objects.filter(username__iexact=account_name).first()
    if not account:
        session.msg("Login failed: account %s was not found." % account_name)
        return False
    session.sessionhandler.login(session, account)
    return True


def autologin(session, account_name=WIZARD_ACCOUNT):
    session._reddragon_autologin_call = None
    session._reddragon_autologin_pending = False
    if getattr(session, "_reddragon_autologin_cancelled", False):
        return
    if getattr(session, "logged_in", False):
        return
    if not _session_alive(session):
        return
    login_named(session, account_name)


def _parse_login_request(text):
    """
    Return (account_name, password_or_none) for a recognized login line.
    Return ("", None) for an empty line (Enter).
    Return None if the line is not a login request.
    """
    stripped = (text or "").strip()
    if stripped == "":
        return "", None
    parts = stripped.split()
    verb = parts[0].lower()
    if verb in ("login", "connect", "conn", "con", "co") and len(parts) >= 2:
        name = parts[1].lower()
        password = parts[2] if len(parts) >= 3 else None
        if name in (BUILDER_ACCOUNT, WIZARD_ACCOUNT):
            return name, password
        return None
    if len(parts) == 1 and verb == BUILDER_ACCOUNT:
        return BUILDER_ACCOUNT, None
    return None


def handle_prelogin_text(session, text):
    """
    Handle one line typed before login.

    Returns True if the line was consumed and must not reach the command parser.
    """
    if getattr(session, "logged_in", False):
        return False
    # Any input cancels the delayed sebastian login.
    session._reddragon_autologin_cancelled = True
    cancel_autologin(session)

    parsed = _parse_login_request(text)
    if parsed is None:
        return False
    name, password = parsed
    if name == "":
        login_named(session, WIZARD_ACCOUNT)
        return True
    if name == BUILDER_ACCOUNT and password is not None:
        from evennia.accounts.models import AccountDB

        account = AccountDB.objects.filter(username__iexact=BUILDER_ACCOUNT).first()
        if not account or not account.check_password(password):
            session.msg("Login failed: wrong password for builder.")
            return True
    login_named(session, name)
    return True
