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




class _CmdHeathenActive(Command):
    locks = "cmd:all()"
    help_category = "Guild"
    skill_key = ""

    def func(self):
        from world import heathen_sweep as HS

        _ok, msg = HS.use_active_skill(self.caller, self.skill_key, self.args)
        self.caller.msg(msg)


class CmdThumbScrews(_CmdHeathenActive):
    key = "thumb screws"
    skill_key = "thumb screws"


class CmdRack(_CmdHeathenActive):
    key = "rack"
    skill_key = "rack"


class CmdInterrogation(_CmdHeathenActive):
    key = "interrogation"
    aliases = ["interrogate"]
    skill_key = "interrogation"


class CmdIntimidation(_CmdHeathenActive):
    key = "intimidation"
    aliases = ["intimidate"]
    skill_key = "intimidation"


class CmdTaunt(_CmdHeathenActive):
    key = "taunt"
    skill_key = "taunt"


class CmdSacrificeRuin(_CmdHeathenActive):
    key = "sacrifice to ruin"
    aliases = ["sacrifice to talakh"]
    skill_key = "sacrifice to ruin"


class CmdDrawRitualCircle(_CmdHeathenActive):
    key = "draw ritual circle"
    aliases = ["draw circle"]
    skill_key = "draw ritual circle"


class CmdSacrificeCorpse(_CmdHeathenActive):
    key = "sacrifice corpse"
    skill_key = "sacrifice corpse"


class CmdJoinHands(_CmdHeathenActive):
    key = "join hands"
    skill_key = "join hands"


class CmdDarkPrayer(Command):
    key = "prayer of trickery"
    aliases = [
        "prayer to loke",
        "prayer of rot", "prayer to grithmal",
        "prayer of slaughter", "prayer to kali",
        "prayer of iron", "prayer to mordulak",
        "prayer of the abyss", "prayer to morgoth",
    ]
    locks = "cmd:all()"
    help_category = "Guild"

    _MAP = {
        "prayer of trickery": "prayer of trickery",
        "prayer to loke": "prayer of trickery",
        "prayer of rot": "prayer of rot",
        "prayer to grithmal": "prayer of rot",
        "prayer of slaughter": "prayer of slaughter",
        "prayer to kali": "prayer of slaughter",
        "prayer of iron": "prayer of iron",
        "prayer to mordulak": "prayer of iron",
        "prayer of the abyss": "prayer of the abyss",
        "prayer to morgoth": "prayer of the abyss",
    }

    def func(self):
        from world import heathen_sweep as HS

        sk = self._MAP.get(self.cmdstring.lower(), "prayer of iron")
        _ok, msg = HS.use_active_skill(self.caller, sk, self.args)
        self.caller.msg(msg)


class CmdChargeTalisman(Command):
    key = "charge talisman"
    aliases = ["talisman"]
    locks = "cmd:all()"
    help_category = "Guild"

    def func(self):
        from world import heathen_sweep as HS

        args = (self.args or "").strip()
        if self.cmdstring.lower() == "talisman" and not args:
            self.caller.msg("Talisman charge: %d/%d." % (HS.talisman_charge(self.caller), HS.talisman_cap(self.caller)))
            return
        _ok, msg = HS.use_active_skill(self.caller, "charge talisman", args)
        self.caller.msg(msg)


class CmdSleepTrance(_CmdHeathenActive):
    key = "sleep trance"
    skill_key = "sleep trance"


class CmdBondPreference(Command):
    key = "bond preference"
    locks = "cmd:all()"
    help_category = "Guild"

    def func(self):
        from world import necro_subbranches as NS

        _ok, msg = NS.use_active_skill(self.caller, "bond preference", self.args)
        self.caller.msg(msg)


def witch_unraveler_commands():
    return [
        CmdBroom(), CmdWaveBroom(), CmdThrowPotion(), CmdCollectBlood(),
        CmdCollectSoul(), CmdPatron(), CmdOffer(), CmdCoven(),
        CmdThumbScrews(), CmdRack(), CmdInterrogation(), CmdIntimidation(),
        CmdTaunt(), CmdSacrificeRuin(), CmdDrawRitualCircle(), CmdSacrificeCorpse(),
        CmdJoinHands(), CmdDarkPrayer(), CmdChargeTalisman(), CmdSleepTrance(),
        CmdBondPreference(),
    ]
