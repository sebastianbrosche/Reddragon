"""
Signed, expiring per-account resume tokens for the HOLM browser client.

After a successful login the server sends the webclient a token:

    holm1.<account id>.<expiry unix time>.<hmac sha256 hex>

The signature covers the account id, the expiry and a fingerprint of the
account's current password hash, and is keyed with Django's SECRET_KEY.
Changing the password therefore revokes every older token. The browser keeps
the token in localStorage and sends it back (inputfunc holm_resume) when a
new connection is not restored by Evennia's own browser-session login, for
example after the phone discarded the tab. A token only ever logs in the
account it was issued for, and only until it expires.
"""

import hashlib
import hmac
import time

TOKEN_PREFIX = "holm1"
TOKEN_TTL_SECONDS = 7 * 24 * 3600


def _secret():
    from django.conf import settings

    key = settings.SECRET_KEY
    if isinstance(key, str):
        key = key.encode("utf-8")
    return b"holm-resume-token-v1:" + key


def _password_fingerprint(account):
    pw = getattr(account, "password", "") or ""
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()[:32]


def _sign(account, expires):
    msg = "%s.%s.%s.%s" % (TOKEN_PREFIX, account.id, int(expires), _password_fingerprint(account))
    return hmac.new(_secret(), msg.encode("utf-8"), hashlib.sha256).hexdigest()


def issue_token(account, ttl=TOKEN_TTL_SECONDS, now=None):
    if account is None or getattr(account, "id", None) is None:
        return None
    if getattr(account.db, "ephemeral", False):
        return None
    now = time.time() if now is None else now
    expires = int(now + ttl)
    return "%s.%s.%s.%s" % (TOKEN_PREFIX, account.id, expires, _sign(account, expires))


def verify_token(token, now=None):
    """Return the account for a valid token, else None."""
    if not token or not isinstance(token, str) or len(token) > 200:
        return None
    parts = token.strip().split(".")
    if len(parts) != 4 or parts[0] != TOKEN_PREFIX:
        return None
    try:
        account_id = int(parts[1])
        expires = int(parts[2])
    except ValueError:
        return None
    now = time.time() if now is None else now
    if expires <= now:
        return None
    from evennia.accounts.models import AccountDB

    account = AccountDB.objects.filter(id=account_id).first()
    if account is None:
        return None
    if not hmac.compare_digest(_sign(account, expires), parts[3]):
        return None
    if hasattr(account, "is_active") and not account.is_active:
        return None
    if getattr(account.db, "ephemeral", False):
        return None
    return account


def is_webclient(session):
    proto = str(getattr(session, "protocol_key", "") or "")
    return "webclient" in proto or "websocket" in proto or "ajax" in proto


def send_token(session, account=None):
    """Send a fresh resume token to a logged-in browser client."""
    try:
        if not getattr(session, "logged_in", False):
            return False
        if not is_webclient(session):
            return False
        account = account or getattr(session, "account", None)
        token = issue_token(account)
        if not token:
            # Temporary characters get no token. Send nothing, so a saved
            # character's stored token on this browser is not wiped by accident.
            return False
        session.msg(holm_resume_token=[[token], {}])
        return True
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return False
