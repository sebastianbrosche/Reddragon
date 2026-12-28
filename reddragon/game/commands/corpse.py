"""
Corpse interaction commands for HOLM:
  eat corpse / eat <corpse>         race-gated corpse eating (HP/EP/SP restore)
  dig grave / bury corpse / bury    lay a corpse to rest (XP, piety, grave mound)
  purify corpse / burn corpse       Paladin cleansing pyre (SP/EP + Righteous Fervor)
"""

from evennia.commands.command import Command

from commands.targeting import resolve
from world import corpse_ecosystem as eco


def _find_corpse(caller, text):
    room = getattr(caller, "location", None)
    if room is None:
        return None
    pool = [o for o in room.contents if getattr(o.db, "is_corpse", False)]
    if not pool:
        return None
    raw = (text or "").strip()
    if not raw or raw.lower() in ("corpse", "body", "grave"):
        return pool[0]
    obj, err, q = resolve(caller, raw, pool)
    if obj is not None:
        return obj
    low = raw.lower()
    for c in pool:
        if low in (c.key or "").lower() or low in str(getattr(c.db, "short_name", "") or "").lower():
            return c
    return None


class CmdEatCorpse(Command):
    """
    Feast on a raw corpse (feral and monstrous races only).

    Usage:
      eat corpse
      eat <corpse>
    """

    key = "eat"
    aliases = ["eat corpse", "devour", "feast"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        raw = self.args.strip()
        if raw.lower().startswith("corpse "):
            target_text = raw
        else:
            target_text = raw or "corpse"

        corpse = _find_corpse(caller, target_text)
        if corpse is None:
            # Check if player tried to eat a carried consumable item.
            if raw and raw.lower() not in ("corpse", "body"):
                for item in caller.contents:
                    if raw.lower() in (item.key or "").lower():
                        caller.msg("You cannot eat %s right now." % item.key)
                        return
            caller.msg("There is no corpse here to eat.")
            return

        _, msg = eco.eat_corpse(caller, corpse)
        caller.msg(msg)


class CmdBuryCorpse(Command):
    """
    Dig a grave and bury a corpse, shielding it from scavengers and dark rites.

    Usage:
      dig grave
      bury corpse
      bury <corpse>
    """

    key = "bury"
    aliases = ["dig grave", "bury corpse", "dig"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        raw = self.args.strip()
        low = raw.lower()
        if low == "grave":
            target_text = "corpse"
        elif low.startswith("grave "):
            target_text = raw[6:].strip() or "corpse"
        else:
            target_text = raw or "corpse"

        corpse = _find_corpse(caller, target_text)
        if corpse is None:
            caller.msg("There is no corpse here to bury.")
            return

        _, msg = eco.bury_corpse(caller, corpse)
        caller.msg(msg)


class CmdPurifyCorpse(Command):
    """
    Paladin rite: burn a corpse in sacred silver-gold flame for SP, EP, and Righteous Fervor.

    Usage:
      purify corpse
      burn corpse
      use purify corpse
    """

    key = "purify"
    aliases = ["purify corpse", "burn corpse", "burn"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        raw = self.args.strip()
        if (getattr(self, "cmdstring", "") or "").lower() == "burn" and raw and "corpse" not in raw.lower() and "body" not in raw.lower():
            from world import campfire as CF
            from commands.campfire import try_stoke_from_args
            if CF.has_campfire(caller.location):
                try_stoke_from_args(caller, raw)
                return
        if not eco.is_paladin(caller):
            caller.msg("Only sworn Paladins know the rite of the cleansing pyre.")
            return
        raw = self.args.strip()
        target_text = raw or "corpse"
        corpse = _find_corpse(caller, target_text)
        if corpse is None:
            caller.msg("There is no corpse here to purify.")
            return

        _, msg = eco.purify_corpse(caller, corpse)
        caller.msg(msg)


def corpse_commands():
    return [CmdEatCorpse(), CmdBuryCorpse(), CmdPurifyCorpse(), CmdAutoToggle()]


class CmdAutoToggle(Command):
    """
    Toggle automatic looting or grave digging after a kill.

    Usage:
      autoloot
      autoloot on/off
      autodig
      autodig on/off
    """

    key = "autoloot"
    aliases = ["autodig", "autobury"]
    locks = "cmd:all()"
    help_category = "Combat"
    attr = "autoloot"
    label = "Autoloot"

    def func(self):
        caller = self.caller
        cmd = (self.cmdstring or "autoloot").lower()
        if cmd in ("autodig", "autobury"):
            attr, label = "autodig", "Autodig"
        else:
            attr, label = "autoloot", "Autoloot"
        arg = (self.args or "").strip().lower()
        current = bool(getattr(caller.db, attr, False))
        if arg:
            if arg in ("on", "yes", "1"):
                current = True
            elif arg in ("off", "no", "0"):
                current = False
            else:
                caller.msg("Usage: %s on/off" % attr)
                return
            setattr(caller.db, attr, current)
        caller.msg("%s is %s." % (label, "on" if current else "off"))


def corpse_commands_extra():
    return [CmdAutoToggle()]
