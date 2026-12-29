"""
City Ecosystem, Street Dog, Baiting, and Reboot Chronicle commands for HOLM.

  feed <dog>            offer butcher scraps to a street dog so it follows and bonds
  bait                  drop butcher scraps on the ground to lure sewer rats
  ecosystem             inspect live Rat/Cat/Dog populations, Soul, and followers
  chronicle             read Last Reboot's Record and Omens of This Reboot
"""

from evennia.commands.command import Command

from world import ecosystem as E
from world import chronicle as C


class CmdFeed(Command):
    """
    Feed butcher scraps or leftover food to a street dog so it follows you
    around Valenholm and bonds as a reboot companion.

    Usage:
      feed <dog>
    """

    key = "feed"
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        caller = self.caller
        arg = self.args.strip().lower()
        room = caller.location
        if room is None:
            caller.msg("There is nothing here to feed.")
            return
        from world.dog_companion import is_feedable_dog
        dogs = [
            obj for obj in room.contents
            if is_feedable_dog(obj) and int(obj.db.hp or 0) > 0
        ]
        if not dogs:
            caller.msg("There is no street dog here to feed.")
            return
        target = None
        if not arg or arg in ("dog", "street dog", "hound"):
            target = dogs[0]
        else:
            for d in dogs:
                if arg in (d.key or "").lower() or arg in (d.db.short_name or "").lower():
                    target = d
                    break
                if any(arg == a.lower() for a in d.aliases.all()):
                    target = d
                    break
        if target is None:
            caller.msg("You do not see '%s' here to feed." % self.args.strip())
            return
        caller.msg(E.feed_dog(caller, target))


class CmdBait(Command):
    """
    Drop butcher scraps on the street to bait sewer rats out of the gutters.

    Usage:
      bait
    """

    key = "bait"
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        caller = self.caller
        room = caller.location
        if room is None:
            caller.msg("Nowhere to lay bait.")
            return
        scrap = None
        for obj in caller.contents:
            if getattr(obj.db, "is_food_scrap", False):
                scrap = obj
                break
        if scrap is None:
            caller.msg("You need butcher scraps or leftover food to bait rats.")
            return
        scrap.location = room
        caller.msg("You scatter %s near the gutter grate." % scrap.key)
        room.msg_contents("%s scatters %s near the gutter grate." % (caller.key, scrap.key), exclude=[caller])
        E.on_drop_item(caller, scrap)


class CmdEcosystem(Command):
    """
    Inspect the live Valenholm city food chain (rats, stray cats, street dogs),
    your Soul alignment, and any street dogs following you.

    Usage:
      ecosystem
      dogs
    """

    key = "ecosystem"
    aliases = ["eco", "dogs", "foodchain", "soul"]
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        self.caller.msg(E.ecosystem_text(self.caller))


class CmdChronicle(Command):
    """
    Read The Reboot Chronicle: Last Reboot's Record and Omens of This Reboot.

    Usage:
      chronicle
    """

    key = "chronicle"
    aliases = ["chron", "omens"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        self.caller.msg(C.chronicle_text(self.caller))


def ecosystem_commands():
    from commands.dog_collar import dog_collar_commands
    return [CmdBait(), CmdEcosystem(), CmdChronicle()] + dog_collar_commands()
