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
