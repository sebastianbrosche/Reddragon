"""
HOLM command parser.

Expands the player's custom command aliases (see commands/aliases.py) and
then hands the text to Evennia's default parser.
"""

from evennia.commands.cmdparser import cmdparser as default_cmdparser


def _character_for(caller):
    if caller is None:
        return None
    if hasattr(caller, "puppet"):
        # account
        return None
    if hasattr(caller, "get_puppet"):
        return None
    return caller


try:
    from world import first_steps as _first_steps

    _first_steps.install()
except Exception:
    from evennia.utils import logger

    logger.log_trace()


def cmdparser(raw_string, cmdset, caller, match_index=None, **kwargs):
    character = caller
    session = kwargs.get("session")
    if character is not None and not hasattr(character, "contents_get"):
        # account caller: find the puppeted character
        try:
            if session is not None:
                character = caller.get_puppet(session)
            else:
                puppets = caller.puppets.all() if hasattr(caller.puppets, "all") else list(caller.puppets)
                character = puppets[0] if puppets else None
        except Exception:
            character = None
    try:
        from commands.aliases import expand_alias

        raw_string = expand_alias(character, raw_string)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Classic speedwalking: capital runs (S, NE, NORTH) and counted walks
    # (10 west). Lowercase directions fall through to the normal one-step move.
    if match_index is None and character is not None:
        try:
            from commands.speedwalk import CmdSpeedwalk, parse_speedwalk

            from commands.speedwalk import parse_speedwalk_chain

            # Comma chains (north, south, 3 west) arrive as one line and are
            # split by the game itself, never by the client.
            if parse_speedwalk(raw_string) is not None or parse_speedwalk_chain(raw_string) is not None:
                cmd = CmdSpeedwalk()
                token = (raw_string or "").strip()
                return [(cmd.key, "", cmd, len(token), 1.0, token)]
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
    try:
        from world import first_steps as _fs_retry

        _fs_retry.install()
    except Exception:
        pass
    # Plain-English phrasings from first-time players (go north, pick up sword).
    if match_index is None and character is not None:
        try:
            from world import first_steps

            raw_string = first_steps.rewrite_plain_english(raw_string)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
    matches = default_cmdparser(raw_string, cmdset, caller, match_index=match_index, **kwargs)
    # Newbie area gates have both a return exit and a return command.
    # Both lead back to Gnosis's Shrine, so prefer the exit.
    if len(matches) > 1 and match_index is None and character is not None:
        loc = getattr(character, "location", None)
        if (
            loc is not None
            and getattr(loc.db, "has_gnosis_return_portal", False)
            and (raw_string or "").strip().lower() in ("portal", "return")
        ):
            from evennia.objects.objects import ExitCommand
            exits = [
                m for m in matches
                if isinstance(m[2], ExitCommand)
                and getattr(m[2].obj, "destination", None) is not None
                and m[2].obj.destination.tags.has("gnosis_shrine", category="gnosis_newbie")
            ]
            if len(exits) == 1:
                return exits
    return matches
