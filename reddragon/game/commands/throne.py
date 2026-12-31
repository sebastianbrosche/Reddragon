"""
Commands for the Ascendancy Games and the Sovereign Throne Room.

  throne [respawn]   inspect the sitting Sovereign Monarch and Regicide status
  challenge          challenge the sitting Sovereign Monarch in the Throne Room
"""

from evennia import Command

from world import throne


class CmdThrone(Command):
    """
    Inspect the sitting Sovereign Monarch of the Ascendancy Games.

    Usage:
      throne
      sovereign
      ascendancy
      throne respawn   (builders only)
    """

    key = "throne"
    aliases = ["sovereign", "ascendancy"]
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        caller = self.caller
        arg = (self.args or "").strip().lower()
        if arg == "respawn":
            if not caller.locks.check_lockstring(caller, "perm(Builder)"):
                caller.msg("Only builders may reset the Sovereign Throne.")
                return
            throne.ensure_throne_room(force_respawn=True)
            caller.msg("|gThe Sovereign Throne Room and sitting Monarch have been reset for this reboot.|n")
            return
        throne.ensure_throne_room()
        caller.msg(throne.throne_status_text(caller))


class CmdChallenge(Command):
    """
    Challenge the sitting Sovereign Monarch inside the Sovereign Throne Room.

    Usage:
      challenge
    """

    key = "challenge"
    aliases = ["regicide"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        throne.ensure_throne_room()
        loc = caller.location
        boss = None
        if loc:
            for obj in loc.contents:
                if throne.is_sovereign_boss(obj):
                    boss = obj
                    break
        if boss is None:
            if throne.is_monarch_slain():
                caller.msg("The Sovereign Throne stands empty! Regicide has already been committed this reboot.")
            else:
                caller.msg(
                    "The Sovereign Monarch does not sit here. Go to Tidebell Square, climb 'citadel', "
                    "and step 'north' into the Sovereign Throne Room."
                )
            return
        from world import combat
        combat.start_combat(caller, boss)


def throne_commands():
    return [CmdThrone(), CmdChallenge()]
