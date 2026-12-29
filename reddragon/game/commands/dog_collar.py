"""Commands for naming a loyal street dog with Sisong's collar."""

import re

from evennia.commands.command import Command


class CmdWriteCollar(Command):
    """
    Write your dog's name on the collar from Sisong and put it on the dog.

    Usage:
      write <name> on collar
    """

    key = "write"
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        from world import dog_collar

        m = re.match(r"^(.+?)\s+on\s+(?:(?:the|my|a)\s+)?(?:leather\s+)?(?:dog\s+)?collar$",
                     (self.args or "").strip(), re.I)
        if not m:
            dog_collar.say(self.caller, dog_collar.USAGE)
            return
        dog_collar.name_dog(self.caller, m.group(1))


class CmdNameDog(Command):
    """
    Name your loyal dog. Needs a collar from Sisong.

    Usage:
      name dog <name>
    """

    key = "name dog"
    aliases = ["name my dog", "name street dog"]
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        from world import dog_collar

        if not (self.args or "").strip():
            dog_collar.say(self.caller, dog_collar.USAGE)
            return
        dog_collar.name_dog(self.caller, self.args.strip())


class CmdCollarDog(Command):
    """
    Put a named collar from Sisong on your loyal dog.
    Type collar by itself in Sisong's shop to ask for a new collar.

    Usage:
      collar dog <name>
      collar
    """

    key = "collar"
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        from world import dog_collar

        args = (self.args or "").strip()
        if not args:
            dog_collar.request_collar(self.caller)
            return
        m = re.match(r"^(?:(?:my|the)\s+)?(?:street\s+)?dog(?:\s+(.+))?$", args, re.I)
        if not m or not m.group(1):
            dog_collar.say(self.caller, dog_collar.USAGE)
            return
        dog_collar.name_dog(self.caller, m.group(1))


def dog_collar_commands():
    return [CmdWriteCollar(), CmdNameDog(), CmdCollarDog()]
