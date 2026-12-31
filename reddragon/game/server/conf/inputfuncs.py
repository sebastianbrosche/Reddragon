"""
Input functions

Input functions are always called from the client (they handle server
input, hence the name).

This module is loaded by being included in the
settings.INPUT_FUNC_MODULES tuple.
"""

from evennia.server.inputfuncs import text as _default_text


def text(session, *args, **kwargs):
    """Wrap Evennia's text inputfunc to record live player commands."""
    try:
        raw = args[0] if args else None
        if raw is not None and isinstance(raw, str):
            puppet = getattr(session, "puppet", None)
            if puppet is not None:
                from world import live_log

                live_log.log_command(puppet, raw)
    except Exception:
        pass
    try:
        raw = args[0] if args else None
        if isinstance(raw, str):
            puppet = getattr(session, "puppet", None)
            if puppet is not None:
                from world import traveler_autowalk

                traveler_autowalk.note_player_input(puppet, raw)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world import first_steps
    except Exception:
        return _default_text(session, *args, **kwargs)
    return first_steps.live_input(session, args, kwargs, _default_text)


def holm_resume(session, *args, **kwargs):
    """
    Browser client asks to resume a saved character with a signed token.

    Sent only by the HOLM reconnect plugin. A valid, unexpired token for an
    account logs this session in as that account. Anything else is ignored
    and the normal login screen stays in charge.
    """
    from server.conf import autologin, login_tokens

    if getattr(session, "logged_in", False):
        account = getattr(session, "account", None)
        login_tokens.send_token(session, account)
        return
    token = args[0] if args else None
    if not isinstance(token, str):
        return
    if autologin.is_locked(session):
        session.msg(autologin.LOCKED_MSG)
        return
    account = login_tokens.verify_token(token)
    if account is None:
        autologin.note_failure(session)
        session.msg(holm_resume_token=[[""], {}])
        return
    if not autologin._session_alive(session):
        return
    session._holm_pending_login = None
    session.sessionhandler.login(session, account)
