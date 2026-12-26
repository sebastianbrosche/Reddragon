"""
Reddragon command parser.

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
    return default_cmdparser(raw_string, cmdset, caller, match_index=match_index, **kwargs)
