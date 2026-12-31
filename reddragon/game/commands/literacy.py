"""
Typing and English progress commands for HOLM: typing, words.

Tracking lives in world/literacy_stats.py.
"""

from evennia.commands.command import Command


class CmdTyping(Command):
    """
    See how your typing is coming along.

    Usage:
      typing
      typestats

    Shows how many commands and characters you have typed, your chat
    speed (words per minute on longer lines, timed from the previous
    prompt, so pauses while you read or think are included), how often
    the game understood what you typed, and how this week compares
    with last week.
    """

    key = "typing"
    aliases = ["typestats", "typingspeed"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import literacy_stats

        literacy_stats.install()
        literacy_stats.flush(self.caller)
        self.caller.msg(literacy_stats.format_typing(self.caller))


class CmdWords(Command):
    """
    See how many English words you have met in HOLM.

    Usage:
      words
      vocabulary
      vocab

    Shows how many different words you have read in room, item and
    creature descriptions, how many different words you have written
    yourself in say, tell, chat and emotes, and five less-common words
    you met recently.
    Use define <word> to see what a word means and
    define <word> save to keep it in mywords.
    """

    key = "words"
    aliases = ["vocabulary", "vocab"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import literacy_stats

        literacy_stats.install()
        literacy_stats.flush(self.caller)
        self.caller.msg(literacy_stats.format_words(self.caller))


def literacy_commands():
    from world import literacy_stats

    try:
        literacy_stats.install()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    return [CmdTyping(), CmdWords()]
