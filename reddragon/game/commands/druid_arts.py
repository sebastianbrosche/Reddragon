"""
Druid deepening commands (BBSB-306, 31 Dec 2026).

  druid                         overview of Druid arts
  druid branch <branch>         choose shapeshifter, stones or thornblade
  form quest <form>             start a risky form quest
  form quest abandon
  forms                         list forms, roles, drawbacks
  shift <form> | shift back
  pack                          Dragon Lord animal pack
  breath                        dragon breath
  scout <monster>               read a monster before enchanting
  infuse <kind>                 infusion on leaf blade or root staff
  ward <kind>                   defensive ward, root staff only
  enchants                      show weapon enchantments
  release spirits
  merge crystals
  drain crystal
  gem blast [monster]
  gem flash
  scent                         read tracks nearby
  camp                          light a small druid campfire
  companion [call <kind>|gather|dismiss]

No em dashes or en dashes.
"""

from evennia import Command


class _DruidCmd(Command):
    locks = "cmd:all()"
    help_category = "Guilds"

    def reply(self, text):
        if text:
            self.caller.msg(text)


class CmdDruid(_DruidCmd):
    """
    Show Druid arts or choose a Druid branch.

    Usage:
      druid
      druid branch <shapeshifter|stones|thornblade>
    """

    key = "druid"
    aliases = ["druid arts", "druid branch"]

    def func(self):
        from world import druid_arts as DA
        args = (self.args or "").strip()
        if self.cmdstring == "druid branch":
            return self.reply(DA.choose_branch(self.caller, args))
        if args.lower().startswith("branch"):
            return self.reply(DA.choose_branch(self.caller, args[6:]))
        if not DA.is_druid(self.caller):
            return self.reply("Only Druids use the Druid arts.")
        self.reply(DA.overview(self.caller))


class CmdFormQuest(_DruidCmd):
    """
    Start a risky quest to earn an animal form.

    Usage:
      form quest <wolf|cat|falcon|bear|tiger|eagle|dragon>
      form quest abandon
    """

    key = "form quest"
    aliases = ["formquest"]

    def func(self):
        from world import druid_arts as DA
        args = (self.args or "").strip().lower()
        if args in ("abandon", "cancel", "stop"):
            return self.reply(DA.form_quest_abandon(self.caller))
        self.reply(DA.form_quest_start(self.caller, args))


class CmdForms(_DruidCmd):
    """List Shapeshifter forms, roles and drawbacks. Usage: forms"""

    key = "forms"

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.forms_text(self.caller))


class CmdShift(_DruidCmd):
    """
    Take an earned animal form, or return to natural form.

    Usage:
      shift <form>
      shift back
    """

    key = "shift"

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.shift(self.caller, self.args))


class CmdPack(_DruidCmd):
    """Dragon Lord: call an animal pack. Usage: pack"""

    key = "pack"

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.call_pack(self.caller))


class CmdBreath(_DruidCmd):
    """Dragon form: breathe on every foe in the room. Usage: breath"""

    key = "breath"
    aliases = ["dragon breath"]

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.dragon_breath(self.caller, self.args))


class CmdScout(_DruidCmd):
    """
    Scout a monster before choosing an enchantment.

    Usage:
      scout [monster]
    """

    key = "scout"
    aliases = ["gauge opponent", "gauge"]

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.scout(self.caller, self.args))


class CmdInfuse(_DruidCmd):
    """
    Infuse a wielded leaf blade or root staff.

    Usage:
      infuse <fire|strength|acid|poison|lightning>
    """

    key = "infuse"

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.infuse(self.caller, self.args))


class CmdWard(_DruidCmd):
    """
    Ward a wielded root staff.

    Usage:
      ward <bark|fire|power>
    """

    key = "ward"

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.ward(self.caller, self.args))


class CmdEnchants(_DruidCmd):
    """Show enchantments on your leaf blade or root staff. Usage: enchants"""

    key = "enchants"
    aliases = ["enchantments"]

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.enchants_text(self.caller))


class CmdReleaseSpirits(_DruidCmd):
    """Clear enchantments from your wielded Druid weapons. Usage: release spirits"""

    key = "release spirits"

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.release_spirits(self.caller))


class CmdMergeCrystals(_DruidCmd):
    """Merge power crystals into your focus crystal. Usage: merge crystals"""

    key = "merge crystals"
    aliases = ["merge power crystals"]

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.merge_crystals(self.caller))


class CmdDrainCrystal(_DruidCmd):
    """Charge your focus crystal with spell points. Usage: drain crystal"""

    key = "drain crystal"
    aliases = ["drain power crystal"]

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.drain_crystal(self.caller))


class CmdGemBlast(_DruidCmd):
    """Spend stored crystal charge on one foe. Usage: gem blast [monster]"""

    key = "gem blast"

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.gem_spell(self.caller, self.args, area=False))


class CmdGemFlash(_DruidCmd):
    """Spend stored crystal charge on every foe. Usage: gem flash"""

    key = "gem flash"

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.gem_spell(self.caller, self.args, area=True))


class CmdScent(_DruidCmd):
    """Read tracks of creatures nearby. Usage: scent"""

    key = "scent"
    aliases = ["druid track", "search tracks"]

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.scent(self.caller, self.args))


class CmdCamp(_DruidCmd):
    """Light a small druid campfire outdoors. Usage: camp"""

    key = "camp"
    aliases = ["make camp"]

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.camp(self.caller))


class CmdCompanion(_DruidCmd):
    """
    Animal companions.

    Usage:
      companion
      companion call <falcon|wolf|eagle|bear>
      companion gather
      companion dismiss
    """

    key = "companion"
    aliases = ["companions"]

    def func(self):
        from world import druid_arts as DA
        self.reply(DA.companion_command(self.caller, self.args))


def druid_arts_commands():
    return [
        CmdDruid(), CmdFormQuest(), CmdForms(), CmdShift(), CmdPack(), CmdBreath(),
        CmdScout(), CmdInfuse(), CmdWard(), CmdEnchants(), CmdReleaseSpirits(),
        CmdMergeCrystals(), CmdDrainCrystal(), CmdGemBlast(), CmdGemFlash(),
        CmdScent(), CmdCamp(), CmdCompanion(),
    ]
