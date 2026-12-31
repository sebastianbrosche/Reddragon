"""Dictionary and personal word list commands."""
import re

from evennia import Command

from world import glossary as G


class CmdDefine(Command):
    """
    Look up an English word or a word used in HOLM.

    Usage:
      define <word>
      define <word> save
      define <word> /english
      define sources

    Shows the part of speech, a short meaning, and an example sentence.
    Add save to keep the word in your personal list.
    Add /english to see the ordinary English meaning of a HOLM word.
    """

    key = "define"
    aliases = ["dictionary"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        arg = " ".join((self.args or "").split())
        if not arg:
            caller.msg(
                "Type define <word> to see what a word means.\n"
                "Type define lantern save to save it.\n"
                "Type mywords to see your saved words."
            )
            return
        if arg.lower() == "sources":
            caller.msg(
                "Definitions come from Simple English Wiktionary contributors "
                "(CC BY-SA 4.0) and Princeton WordNet 3.0.\n"
                "HOLM definitions are written for this game."
            )
            return
        if len(arg) > 100:
            caller.msg("That is a lot of word. Try one word or a short phrase.")
            return

        english_only = False
        saving = False
        # Accept both "define ghost /english save" and "define ghost save /english".
        for _ in range(2):
            m = re.search(r"\s+(save|/english)$", arg, flags=re.I)
            if not m:
                break
            if m.group(1).lower() == "save":
                saving = True
            else:
                english_only = True
            arg = arg[:m.start()].strip()

        try:
            entry = G.lookup(arg, english_only=english_only)
        except Exception:
            from evennia.utils import logger
            logger.log_trace("Glossary lookup failed.")
            caller.msg("The dictionary is closed for a moment. Try again later.")
            return
        if not entry:
            shown = G.clean(G.normalize(arg))
            caller.msg(
                f'The dictionary has never met "{shown}".\n'
                "Check the spelling, or ask another player. They may also be guessing."
            )
            return
        out = G.render(entry, arg)
        if saving:
            state = G.save(caller, entry["key"])
            if state == "saved":
                out += "\nSaved to your words."
            elif state == "exists":
                out += "\nThis word is already in your words."
            else:
                out += (
                    f"\nYour list is full ({G.MAX_SAVED} words).\n"
                    "Type mywords remove <word> to make room."
                )
        caller.msg(out)


class CmdMyWords(Command):
    """
    Show or change your personal list of saved words.

    Usage:
      mywords
      mywords <page>
      mywords remove <word>
      words learned
    """

    key = "mywords"
    aliases = ["words learned", "my words"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        arg = " ".join((self.args or "").split())
        if not arg:
            caller.msg(G.render_saved(caller))
            return
        if arg.isascii() and arg.isdigit() and len(arg) <= 4:
            caller.msg(G.render_saved(caller, int(arg)))
            return
        m = re.match(r"(?:remove|forget|delete)\s+(.+)$", arg, flags=re.I)
        if m:
            removed = G.remove(caller, m.group(1))
            if removed:
                caller.msg(f"Removed {G.clean(removed)} from your words.")
            else:
                caller.msg("That word is not in your saved words.")
            return
        caller.msg(
            "Type mywords to see your saved words.\n"
            "Type mywords 2 for the next page.\n"
            "Type mywords remove <word> to forget a word."
        )


def glossary_commands():
    return [CmdDefine(), CmdMyWords()]
