"""
Zero-typing auto login for Reddragon.

Every new telnet or webclient session is logged in as the wizard account
"sebastian" and puppets his character, with no connect command and no password.
"""

from twisted.internet import reactor

WIZARD_ACCOUNT = "sebastian"


def schedule_autologin(session):
    """Log the session in shortly, after the session handler has registered it."""
    if getattr(session, "logged_in", False):
        return
    if getattr(session, "_reddragon_autologin_pending", False):
        return
    session._reddragon_autologin_pending = True
    reactor.callLater(0.05, autologin, session)


def autologin(session):
    session._reddragon_autologin_pending = False
    if getattr(session, "logged_in", False):
        return
    handler = getattr(session, "sessionhandler", None)
    if handler is None or handler.get(session.sessid) is not session:
        # session went away before we got here
        return
    from evennia.accounts.models import AccountDB

    account = AccountDB.objects.filter(username__iexact=WIZARD_ACCOUNT).first()
    if not account:
        session.msg("Auto login failed: wizard account sebastian was not found.")
        return
    handler.login(session, account)
