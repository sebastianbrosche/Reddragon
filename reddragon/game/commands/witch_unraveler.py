"""
Commands for the HOLM Witch and Unraveler branches.

  broom                  broom charge status
  charge broom [amount]  bank spell points in the broom (out of combat)
  wave broom [monster]   stun wave with the charged broom
  wave broom heal        heal yourself and party members here
  throw <potion> [monster]  throw a cauldron potion
  blood [corpse]         draw blood from a corpse into the vessel
  soul [corpse]          imprison a corpse's soul
  patron [name]          show or choose a dark patron
  offer blood|souls      offer to your patron
  coven                  Witch and Unraveler branch status

No em dashes or en dashes.
"""

from evennia import Command

from world import heathen_witch_unraveler as HWU


class CmdBroom(Command):
    key = "broom"
    aliases = ["charge broom"]
    locks = "cmd:all()"
    help_category = "Guild"

    def func(self):
        char = self.caller
        args = (self.args or "").strip()
        if self.cmdstring.lower() == "broom" and not args:
            if not HWU.is_witch(char):
                char.msg("Only a Witch of the Coven of Mind carries a charged broom.")
                return
            char.msg("Broom charge: %d/%d. Charge it out of combat: charge broom." % (HWU.broom_charge(char), HWU.broom_cap(char)))
            return
        amount = None
        if args:
            try:
                amount = int(args)
            except ValueError:
                char.msg("Charge how much? Use: charge broom [amount]")
                return
        char.msg(HWU.charge_broom(char, amount)[1])


class CmdWaveBroom(Command):
    key = "wave broom"
    aliases = ["wave"]
    locks = "cmd:all()"
    help_category = "Guild"

    def func(self):
        args = (self.args or "").strip()
        if self.cmdstring.lower() == "wave" and not args.lower().startswith("broom"):
            self.caller.msg("Wave what? Try: wave broom [monster] or wave broom heal.")
            return
        if args.lower().startswith("broom"):
            args = args[5:].strip()
        if args.lower() in ("heal", "party", "heal party"):
            self.caller.msg(HWU.wave_broom(self.caller, "heal")[1])
            return
        self.caller.msg(HWU.wave_broom(self.caller, "stun", args)[1])


class CmdThrowPotion(Command):
    key = "throw"
    aliases = ["hurl"]
    locks = "cmd:all()"
    help_category = "Guild"
    priority = 5

    def func(self):
        char = self.caller
        args = (self.args or "").strip().lower()
        pots = [o for o in char.contents if getattr(o.db, "witch_potion", None)]
        first = args.split()[0] if args.split() else ""
        named = bool(first) and any(first in o.key.lower() or first in ("potion", "brew") for o in pots)
        if not pots or (first and not named):
            # Not a cauldron potion: hand over to the older throw command.
            from commands.v5_commands import CmdThrow

            cmd = CmdThrow()
            cmd.caller = char
            cmd.args = self.args
            cmd.cmdstring = self.cmdstring
            cmd.func()
            return
        char.msg(HWU.throw_potion(char, self.args)[1])


class CmdCollectBlood(Command):
    key = "blood"
    aliases = ["draw blood", "collect blood"]
    locks = "cmd:all()"
    help_category = "Guild"

    def func(self):
        self.caller.msg(HWU.collect_blood(self.caller, self.args)[1])


class CmdCollectSoul(Command):
    key = "soul"
    aliases = ["imprison soul", "collect soul"]
    locks = "cmd:all()"
    help_category = "Guild"

    def func(self):
        self.caller.msg(HWU.collect_soul(self.caller, self.args)[1])


class CmdPatron(Command):
    key = "patron"
    aliases = ["dark patron"]
    locks = "cmd:all()"
    help_category = "Guild"

    def func(self):
        self.caller.msg(HWU.choose_patron(self.caller, self.args)[1])


class CmdOffer(Command):
    key = "offer"
    aliases = ["offer blood", "offer souls"]
    locks = "cmd:all()"
    help_category = "Guild"

    def func(self):
        what = "souls" if "soul" in (self.cmdstring + " " + (self.args or "")).lower() else "blood"
        self.caller.msg(HWU.offer(self.caller, what)[1])


class CmdCoven(Command):
    key = "coven"
    aliases = ["witchcraft", "unraveler", "unraveller"]
    locks = "cmd:all()"
    help_category = "Guild"

    def func(self):
        self.caller.msg(HWU.status(self.caller))


def witch_unraveler_commands():
    return [CmdBroom(), CmdWaveBroom(), CmdThrowPotion(), CmdCollectBlood(),
            CmdCollectSoul(), CmdPatron(), CmdOffer(), CmdCoven()]
