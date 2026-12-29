"""
Commands for Hexing, Mechanical Blender, Dwarf & Troll Workshop, and Alchemy Journal (Wave F).
"""

from evennia.commands.command import Command
from evennia.commands.default.muxcommand import MuxCommand
from world import hexing


def _split_prep(text, preps=(" on ", " onto ", " to ", " into ", " with ")):
    low = text.lower()
    for p in preps:
        idx = low.find(p)
        if idx != -1:
            return text[:idx].strip(), text[idx + len(p):].strip()
    return text.strip(), ""


class CmdBlend(Command):
    """
    Blend 1 or 2 reagents in a Dwarven mechanical blender or Troll bone grinder.

    Usage:
      blend <item>
      blend <item1> with <item2>
    """

    key = "blend"
    aliases = ["grind"]
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        raw = (self.args or "").strip()
        if not raw:
            self.caller.msg("Blend what? Usage: blend <item> [with <item2>]")
            return
        a, b = _split_prep(raw, (" with ", " and ", " + "))
        _, msg, _ = hexing.blend_items(self.caller, a, b or None)
        self.caller.msg(msg)


class CmdPour(MuxCommand):
    """
    Pour a healing potion, or an alchemical dud, onto a target.

    Usage:
      pour <potion> on <target>
      pour <potion> <target>

    Examples:
      pour potion on dog
      pour potion dog
      pour healing potion on me

    Healing potions heal any living creature, including enemies. Pouring one
    over an object only makes the object wet. Other items keep their usual
    alchemical uses.
    """

    key = "pour"
    aliases = ["splash", "sprinkle"]
    locks = "cmd:all()"
    help_category = "Crafting"
    rhs_split = (" on ", " onto ", " over ", " into ")

    def parse(self):
        # Match the delimiters regardless of capitalization.
        text = self.args or ""
        low = text.lower()
        if len(low) == len(text):
            for delimiter in self.rhs_split:
                idx = low.find(delimiter)
                if idx != -1:
                    text = text[:idx] + delimiter + text[idx + len(delimiter):]
                    low = text.lower()
        self.args = text
        super().parse()

    def func(self):
        raw = (self.args or "").strip()
        self.parse()
        from world import healing_pours

        if self.rhs is None and (self.lhs or "").strip():
            handled = healing_pours.handle_pour(self.caller, self.lhs, None)
        else:
            handled = healing_pours.handle_pour(self.caller, self.lhs, self.rhs)
        if handled:
            return
        item_q, target_q = _split_prep(raw, (" on ", " onto ", " over ", " into "))
        if not item_q:
            self.caller.msg("Usage: pour <item> on <target>")
            return
        _, msg = hexing.apply_hex_interaction(self.caller, "pour", item_q, target_q)
        self.caller.msg(msg)


class CmdSmear(Command):
    """
    Smear or rub an alchemical dud onto a blade, wall, lock, or wound.

    Usage:
      smear <item> on <target>
      rub <item> on <target>
    """

    key = "smear"
    aliases = ["rub", "dab", "press"]
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        raw = (self.args or "").strip()
        if (self.cmdstring or "").lower() == "press" and raw.lower() in ("button", "lever", "slot", "machine", "slot machine", "the button"):
            from world import slot_machine
            if slot_machine.machine_here(self.caller) is not None:
                slot_machine.pull(self.caller)
                return
        item_q, target_q = _split_prep(raw, (" on ", " onto ", " into ", " over "))
        if not item_q:
            self.caller.msg("Usage: smear <item> on <target>")
            return
        _, msg = hexing.apply_hex_interaction(self.caller, "smear", item_q, target_q)
        self.caller.msg(msg)


class CmdFeed(Command):
    """
    Feed a concoction or dud to a creature (such as an alley cat).

    Usage:
      feed <item> to <target>
    """

    key = "feed"
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        raw = (self.args or "").strip()
        item_q, target_q = _split_prep(raw, (" to ", " on "))
        if not item_q:
            self.caller.msg("Usage: feed <item> to <target>")
            return
        _, msg = hexing.apply_hex_interaction(self.caller, "feed", item_q, target_q)
        self.caller.msg(msg)


class CmdHex(Command):
    """
    Experiment wildly with items and surroundings ('hexing' in Valenholm witch-cant).
    All attempts are logged to the hex telemetry ledger for future recipes.

    Usage:
      hex <anything>
    """

    key = "hex"
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        raw = (self.args or "").strip()
        if not raw:
            self.caller.msg("Usage: hex <item> on <target>  (or try any weird combination!)")
            return
        item_q, target_q = _split_prep(raw)
        if item_q and hexing._find_inv_item(self.caller, item_q):
            _, msg = hexing.apply_hex_interaction(self.caller, "hex", item_q, target_q)
            self.caller.msg(msg)
            return
        hexing.log_hex_experiment(self.caller, "hex", raw, result_tag="freeform_hex")
        try:
            from world import kings_grace
            kings_grace.record_whim_action(self.caller, "hex_experiment")
        except Exception:
            pass
        self.caller.msg(
            "You improvise a reckless hex ('%s'). Sparks pop harmlessly, and your strange "
            "experiment is etched into the realm's hexing ledger." % raw
        )


class CmdAlchemyJournal(Command):
    """
    View your persistent Alchemy & Hexing Journal of all blends and duds discovered.

    Usage:
      journal
      discoveries
    """

    key = "journal"
    aliases = ["discoveries", "alchemy journal"]
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        self.caller.msg(hexing.render_alchemy_journal(self.caller))


class CmdWorkshopBrowse(Command):
    """
    Browse the Dwarf & Troll Contraption Workshop catalog, or buy an item.

    Usage:
      workshop
      workshop buy <item>
    """

    key = "workshop"
    aliases = ["tinker shop"]
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        arg = (self.args or "").strip()
        if arg.lower().startswith("buy "):
            _, msg, _ = hexing.buy_workshop_item(self.caller, arg[4:].strip())
            self.caller.msg(msg)
            return
        self.caller.msg(hexing.render_workshop_catalog())


class CmdBuyWorkshop(Command):
    """
    Buy a contraption, insulated boots, or Oddworld reagent inside the workshop.

    Usage:
      buy <item>
    """

    key = "buy"
    locks = "cmd:all()"
    help_category = "Crafting"

    def func(self):
        arg = (self.args or "").strip()
        if not arg:
            self.caller.msg("Buy what? Type 'workshop' to browse.")
            return
        if getattr(getattr(self.caller, "location", None), "db", None) and getattr(
            self.caller.location.db, "is_contraption_workshop", False
        ):
            _, msg, _ = hexing.buy_workshop_item(self.caller, arg)
            self.caller.msg(msg)
            return
        self.caller.msg("There is no merchant selling '%s' here. Visit the Dwarf & Troll Contraption Workshop." % arg)


def hexing_commands():
    return [
        CmdBlend(),
        CmdPour(),
        CmdSmear(),
        CmdHex(),
        CmdAlchemyJournal(),
        CmdWorkshopBrowse(),
    ]
