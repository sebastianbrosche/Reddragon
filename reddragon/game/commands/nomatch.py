"""
Handler for commands Evennia does not recognise.

First tries the text as a soul emote. Otherwise prints the classic
Islands of Myth style message instead of Evennia's
"Command 'x' is not available. Maybe you meant ...".
"""

from evennia import default_cmds
from evennia.commands.cmdhandler import CMD_NOMATCH

UNKNOWN_MSG = "You just entered something the MUD doesn't understand."


class CmdReddragonNoMatch(default_cmds.MuxCommand):
    key = CMD_NOMATCH
    locks = "cmd:all()"

    def func(self):
        caller = self.caller
        raw = self.raw_string or ""
        character = caller
        if not hasattr(caller, "contents_get"):
            character = getattr(self, "character", None) or caller
        try:
            from commands.emotes import try_emote

            if try_emote(character, raw):
                return
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        caller.msg(UNKNOWN_MSG)
