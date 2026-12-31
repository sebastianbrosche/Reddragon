"""
Commands for Gnosis the Newbie Guide and Wildchild newbie area portals.

Supported commands:
  list areas / areas / newbie areas / gnosis
  teleport <area> / portal <area> / go <area>
  return (from a newbie area entrance portal back to Gnosis's Shrine)
"""

from evennia import Command


class CmdGnosisList(Command):
    """
    List the newbie hunting grounds offered by Gnosis.

    Usage:
      list areas
      areas
      gnosis
    """

    key = "list areas"
    aliases = ["areas", "newbie areas", "gnosis"]
    locks = "cmd:all()"
    help_category = "Travel"

    def func(self):
        from world import gnosis

        caller = self.caller
        if gnosis.gnosis_in_room(caller.location) is None:
            caller.msg(
                "Gnosis waits at Gnosis's Shrine.\n"
                "Type |wwarp|n, then |wse|n, then |we|n."
            )
            return
        caller.msg(gnosis.gnosis_menu_text())


class CmdGnosisTeleport(Command):
    """
    Use Gnosis's portals to travel to a newbie hunting ground, or return.

    Usage:
      teleport <area>
      portal <area>
      go <area>
      portal            (at a newbie area gate to return to Gnosis)
    """

    key = "teleport"
    aliases = ["portal", "go"]
    locks = "cmd:all()"
    help_category = "Travel"

    def func(self):
        from world import gnosis

        caller = self.caller
        verb = (self.cmdstring or "teleport").strip().lower()
        arg = (self.args or "").strip()
        loc = caller.location

        # Do not interfere with "go with <race/guild>" in Hall of Races/Guilds
        if verb == "go" and arg.lower().startswith("with "):
            from commands.races import CmdChooseRace
            cmd = CmdChooseRace()
            cmd.caller = caller
            cmd.session = self.session
            cmd.cmdstring = "go with"
            cmd.args = arg[5:].strip()
            cmd.func()
            return

        # Return portal at any newbie area entrance room
        if loc is not None and getattr(loc.db, "has_gnosis_return_portal", False):
            low = arg.lower()
            if not low or low in ("back", "gnosis", "shrine", "return", "portal", "out"):
                gnosis.return_to_gnosis(caller)
                return

        # At Gnosis's Shrine: list or teleport to a newbie area
        if gnosis.gnosis_in_room(loc) is not None:
            if not arg or arg.lower() in ("list", "areas", "help"):
                caller.msg(gnosis.gnosis_menu_text())
                return
            gnosis.teleport_to_area(caller, arg)
            return

        # If player typed "go <direction>" elsewhere, check room exits cleanly
        if verb == "go" and arg and loc is not None:
            low = arg.lower()
            for ex in loc.exits:
                names = [(ex.key or "").lower()] + [a.lower() for a in ex.aliases.all()]
                if low in names:
                    ex.at_traverse(caller, ex.destination)
                    return

        caller.msg(
            "Gnosis's portals are at Gnosis's\n"
            "Shrine (|wwarp|n, |wse|n, |we|n)."
        )


class CmdGnosisReturn(Command):
    """
    Step back through a newbie area's return portal to Gnosis's Shrine.

    Usage:
      return
    """

    key = "return"
    locks = "cmd:all()"
    help_category = "Travel"

    def func(self):
        from world import gnosis

        gnosis.return_to_gnosis(self.caller)



class CmdGnosisSay(Command):
    """
    Speak in the room. In Gnosis's Shrine, say a number or area name to travel.

    Usage:
      say <message>
      say 1
      say one
      say <area name>
      '1
      "1
    """

    key = "say"
    aliases = ['"', "'"]
    locks = "cmd:all()"
    arg_regex = None
    help_category = "Travel"

    def func(self):
        from world import gnosis

        caller = self.caller
        if not self.args:
            caller.msg("Say what?")
            return
        speech = caller.at_pre_say(self.args)
        if not speech:
            return
        # A missing Gnosis hook must never break plain speech.
        gnosis_say = getattr(gnosis, "try_gnosis_say", None)
        if gnosis_say is not None and gnosis_say(caller, speech):
            return
        from world import newbie_quests
        if newbie_quests.try_newbie_quest_say(caller, speech):
            return
        caller.at_say(speech, msg_self=True)
        try:
            from world import sisong
            if sisong.wants_heal(speech):
                sisong.request_heal(caller)
        except Exception:
            pass


class CmdHealRequest(Command):
    """
    Ask a healer in the room to heal you.

    Usage:
      heal
      heal please
      heal me
    """

    key = "heal"
    aliases = ["heal me", "heal please"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import sisong

        if sisong.request_heal(self.caller):
            return
        self.caller.msg("Nobody here offers healing. Sisong does, or drink a potion.")


class CmdNewbieRotate(Command):
    """
    Reroll or inspect the open Gnosis newbie areas (wizards only).

    Usage:
      newbierotate
      newbierotate list
      newbierotate cap <number>
      newbierotate cap default

    Running newbierotate without arguments immediately chooses new areas.
    newbierotate list only shows the current open areas.
    """

    key = "newbierotate"
    locks = "cmd:perm(Admin)"
    help_category = "Building"

    def func(self):
        from world import newbie_rotation as nr

        caller = self.caller
        if not (caller.is_superuser or caller.check_permstring("Admin")):
            account = getattr(caller, "account", None)
            if not account or not (account.is_superuser or account.check_permstring("Admin")):
                caller.msg("Only wizards can use newbierotate.")
                return
        args = (self.args or "").strip().lower().split()
        try:
            if not args or args == ["reroll"]:
                nr.rotate(reason="wizard reroll")
                caller.msg("Gnosis has opened a new set of portals.")
            elif args == ["list"]:
                pass
            elif len(args) == 2 and args[0] == "cap":
                if args[1] == "default":
                    nr.reset_cap()
                else:
                    nr.set_cap(int(args[1]))
            else:
                caller.msg("Usage: newbierotate [list|reroll|cap <number>|cap default]")
                return
        except ValueError:
            caller.msg("Choose a cap from 1 to %d." % nr.DEFAULT_CAP)
            return
        lines = ["Open newbie areas: %d (cap %d)" % (len(nr.open_areas()), nr.get_cap())]
        lines.extend(nr.short_area_list())
        caller.msg(chr(10).join(lines))


def gnosis_commands():
    return [CmdNewbieRotate(), CmdGnosisList(), CmdGnosisTeleport(), CmdGnosisReturn(), CmdGnosisSay(), CmdHealRequest()]
