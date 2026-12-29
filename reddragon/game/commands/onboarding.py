"""
Newbie onboarding commands (29 Dec 2026).

  where [place]        comma speedwalk path to a place
  newbie checklist     checklist (bare 'newbie' also shows it)
  fountain             drink from the Fountain of Healing
  scars                list your death scars
  heal scar            Sister Aldith removes one scar for gold
  gnosis potion        ask Gnosis for a free healing potion
  beg gnosis           same
"""

from evennia import Command


class CmdWhere(Command):
    """
    Show a comma speedwalk path to a place.

    Usage:
      where <place>
      where
    """

    key = "where"
    aliases = ["whereis", "directions"]
    locks = "cmd:all()"
    help_category = "Travel"

    def func(self):
        from world import onboarding

        self.caller.msg(onboarding.where_text(self.caller, self.args))


class CmdChecklist(Command):
    """
    Show your newbie checklist.

    Usage:
      checklist
      newbie checklist
    """

    key = "checklist"
    aliases = ["newbie checklist", "todo"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import onboarding_quests

        self.caller.msg(onboarding_quests.checklist_text(self.caller))


class CmdFountain(Command):
    """
    Drink from the Fountain of Healing.

    Usage:
      fountain
      drink fountain
      drink from fountain
    """

    key = "fountain"
    aliases = ["drink fountain", "drink from fountain", "sip fountain"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import onboarding

        onboarding.drink_fountain(self.caller)


class CmdScars(Command):
    """
    List your death scars.

    Usage:
      scars
    """

    key = "scars"
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import onboarding

        self.caller.msg(onboarding.scars_text(self.caller))


class CmdHealScar(Command):
    """
    Have Sister Aldith remove one death scar for gold.

    Usage:
      heal scar
      remove scar
    """

    key = "heal scar"
    aliases = ["remove scar", "heal scars", "remove scars", "mend scar"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import onboarding

        onboarding.heal_scar(self.caller)


class CmdGnosisPotion(Command):
    """
    Ask Gnosis for a free healing potion.

    Usage:
      gnosis potion
      beg gnosis
      ask gnosis for potion
    """

    key = "gnosis potion"
    aliases = ["beg gnosis", "gnosis potions", "beg gnosis for potion"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import gnosis, gnosis_care

        caller = self.caller
        if gnosis.gnosis_in_room(caller.location) is None:
            caller.msg("Gnosis is at Gnosis's Shrine.\nType warp, se, e.")
            return
        gnosis_care.request_potion(caller)


def onboarding_commands():
    return [CmdWhere(), CmdChecklist(), CmdFountain(), CmdScars(), CmdHealScar(), CmdGnosisPotion(), CmdDir(), CmdSlotPull()]


class CmdDir(Command):
    """
    Save, list or delete named speedwalk routes.

    Usage:
      dir <word> <path>    e.g. dir bank n,n,e,2w
      dir                  list saved routes
      dir del <word>       delete a route

    Type <word> alone to walk a saved route.
    spw is short for speedwalk.
    """

    key = "dir"
    aliases = ["dirs", "routes"]
    locks = "cmd:all()"
    help_category = "Movement"

    def func(self):
        from world import saved_paths

        caller = self.caller
        args = (self.args or "").strip()
        if not args:
            caller.msg(saved_paths.list_paths(caller))
            return
        parts = args.split(None, 1)
        if parts[0].lower() in ("del", "delete", "remove") and len(parts) > 1:
            caller.msg(saved_paths.delete_path(caller, parts[1].strip()))
            return
        if len(parts) < 2:
            caller.msg("Usage: dir <word> <path>, e.g. dir bank n,n,e,2w")
            return
        _ok, msg = saved_paths.save_path(caller, parts[0], parts[1])
        caller.msg(msg)


class CmdSlotPull(Command):
    """
    Pull the slot machine south of Gnosis's Shrine. Costs 10 gold.

    Usage:
      press button
      pull lever
      play
      spin
      gamble
    """

    # Never use "play" here: it is an alias of the race-pick command, and
    # taking it would remove `pick <race>` from the Hall of Races.
    # Bare `play` reaches the slot machine through commands.races.CmdPickRace.
    key = "gamble"
    aliases = ["spin", "press button", "pull lever", "play slot", "slot"]
    locks = "cmd:all()"
    help_category = "General"

    def run_cmd_delegate(self, cls):
        cmd = cls()
        cmd.caller = self.caller
        cmd.args = self.args
        cmd.cmdstring = self.cmdstring
        cmd.raw_string = self.raw_string
        cmd.session = self.session
        return cmd.func()

    def func(self):
        from world import slot_machine

        caller = self.caller
        verb = (self.cmdstring or "").lower()
        arg = (self.args or "").strip().lower()
        if verb == "play" and arg and arg not in ("slot", "slots", "machine", "slot machine", "the slot machine"):
            from world import slot_machine

            if slot_machine.machine_here(caller) is None:
                    from commands.races import CmdPickRace

                    return self.run_cmd_delegate(CmdPickRace)
        if verb in ("press", "pull") and arg not in ("button", "lever", "slot", "machine", "slot machine", ""):
            caller.msg("You cannot %s %s." % (verb, arg))
            return
        slot_machine.pull(caller)
