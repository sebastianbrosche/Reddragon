"""
Plaque, portal and sub-guild commands for HOLM.

  plaques                      show the global top players (anywhere)
  read plaque / read <plaque>  read the plaque here (guild plaque in a Guild Hall)
  enter <portal>               step through an Ether portal
  join <sub-guild>             ask a sub-guild master to join (elementals only)
"""

from evennia import Command


class CmdPlaques(Command):
    """
    Show the plaques of the realm's top players.

    Usage:
      plaques
      read plaque
    """

    key = "plaques"
    aliases = ["plaque", "read"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import plaques

        caller = self.caller
        verb = (self.cmdstring or "").lower()
        args = (self.args or "").strip()
        if verb == "read":
            low = args.lower()
            from world import reincarnation_portal
            if reincarnation_portal.here(caller) and low in ("sign", "the sign"):
                caller.msg(reincarnation_portal.SIGN_TEXT)
                return
            # Lore plaques, books and charts (world.lore).
            try:
                from world import lore
                lore_obj = lore.find_lore_object_here(caller, low)
                if lore_obj is not None and ("lore" in low or "book" in low or "chart" in low
                                             or "plaque" not in low):
                    caller.msg(lore.read_object_text(lore_obj))
                    return
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
            if "plaque" in low:
                text = plaques.read_plaque(caller, low.replace("the ", ""))
                if text is None:
                    text = plaques.read_plaque(caller, "")
                if text is None:
                    caller.msg("There is no plaque here to read. Type |wplaques|n to see the realm rankings.")
                    return
                caller.msg(text)
                return
            # Not a plaque: behave like the scroll reader.
            from commands.v5_commands import CmdReadScroll
            cmd = CmdReadScroll()
            cmd.caller = caller
            cmd.session = self.session
            cmd.cmdstring = self.cmdstring
            cmd.args = self.args
            cmd.raw_string = self.raw_string
            cmd.func()
            return
        text = plaques.read_plaque(caller, args)
        if text is None:
            text = plaques.global_plaque_text()
        caller.msg(text)


class CmdEnterPortal(Command):
    """
    Step through a portal, such as the Ether portals under the Elemental Guild Hall.

    Usage:
      enter <portal>
      enter fire portal / enter air portal / enter water portal
      enter 1st portal / enter 2nd portal / enter 3rd portal
    """

    key = "enter"
    aliases = ["enter portal"]
    locks = "cmd:all()"
    help_category = "Movement"

    def func(self):
        from world import subguilds

        caller = self.caller
        arg = (self.args or "").strip()
        if (self.cmdstring or "").lower() == "enter portal" and not arg:
            arg = "portal"
        from world import reincarnation_portal
        if reincarnation_portal.enter(caller, arg):
            return
        if subguilds.enter_portal(caller, arg):
            return
        from world import gnosis
        if gnosis.try_gnosis_enter(caller, arg):
            return
        low = arg.lower()
        if "boat" in low or "longboat" in low:
            from commands.hell_commands import CmdBoardBoat
            cmd = CmdBoardBoat()
            cmd.caller = caller
            cmd.session = self.session
            cmd.cmdstring = "enter boat"
            cmd.args = ""
            cmd.func()
            return
        if not arg:
            caller.msg("Enter what?")
        else:
            caller.msg("There is no %s here to enter." % arg)


class CmdJoinSubGuild(Command):
    """
    Ask an Elemental sub-guild master (Firemage, Air Mage, Water Mage) to join.

    Usage:
      join firemage
      join air mage
      join water mage
    """

    key = "join subguild"
    aliases = ["join firemage", "join fire mage", "join air mage", "join airmage",
               "join water mage", "join watermage"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import subguilds

        caller = self.caller
        text = ((self.cmdstring or "") + " " + (self.args or "")).lower()
        guild = None
        if "fire" in text:
            guild = "Firemage"
        elif "air" in text:
            guild = "Air Mage"
        elif "water" in text:
            guild = "Water Mage"
        if guild is None:
            caller.msg("Join which sub-guild? Firemage, Air Mage or Water Mage.")
            return
        loc = caller.location
        present = any(subguilds.sub_master_guild(o) == guild for o in (loc.contents if loc else []))
        if not present:
            spec = subguilds._spec_for_guild(guild)
            caller.msg("The master of the %s is not here. Find %s through the portals in Ether, down from the Elemental Guild Hall." % (
                guild, spec["master_short"]))
            return
        caller.msg(subguilds.join_sub_guild(caller, guild))


def plaque_commands():
    return [CmdPlaques(), CmdEnterPortal(), CmdJoinSubGuild()]
