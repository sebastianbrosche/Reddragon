"""
Handler for commands Evennia does not recognise.

In the Hall of Races, bare race names (like 'giant' or 'human') pick that race.
Otherwise tries the text as a soul emote, or prints a clear unknown-command line
without echoing 'You <input>.'.
"""

# Imported from its own module: evennia.default_cmds is still None while
# evennia.commands.cmdhandler is loading, which broke startup on 1 Jan 2027.
from evennia.commands.default.muxcommand import MuxCommand
# Evennia's CMD_NOMATCH, set directly so importing this module never re-enters
# evennia.commands.cmdhandler while it is still loading (circular import).
CMD_NOMATCH = "__nomatch_command"

UNKNOWN_MSG = "You just entered something the MUD doesn't understand."


def _try_bare_race_pick(character, raw):
    text = (raw or "").strip()
    if not text or text.isdigit():
        return False
    loc = getattr(character, "location", None)
    in_hall = bool(
        loc and (
            "hall of races" in (loc.key or "").lower()
            or getattr(loc.db, "is_hall_of_races", False)
            or loc.tags.has("hall_of_races", category="holm_id")
        )
    )
    try:
        from world import races as R
        if not in_hall and not R.is_unchosen(character):
            return False
        race = R.find_race(text)
        if not race:
            return False
        from commands.races import CmdRace
        CmdRace()._pick(character, race)
        return True
    except Exception:
        return False


class CmdReddragonNoMatch(MuxCommand):
    key = CMD_NOMATCH
    locks = "cmd:all()"

    def func(self):
        caller = self.caller
        raw = self.raw_string or ""
        character = caller
        if not hasattr(caller, "contents_get"):
            character = getattr(self, "character", None) or caller
        text = raw.strip()
        if text.isdigit():
            from commands.races import route_gnosis_pick
            if route_gnosis_pick(character, text):
                return
        if _try_bare_race_pick(character, raw):
            return
        try:
            from world import saved_paths

            if saved_paths.try_walk_saved(character, raw):
                return
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        try:
            from commands.emotes import try_emote

            if try_emote(character, raw):
                return
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        try:
            character.ndb.cmd_failed = True
        except Exception:
            pass
        caller.msg(UNKNOWN_MSG)
