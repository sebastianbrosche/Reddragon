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


EMPTY_EAT_ALL_LINES = (
    "There are no corpses here to feast on.",
    "Nothing dead and edible lies on the ground.",
    "The floor is sadly free of fresh carcasses.",
    "You lick your lips at an empty room.",
    "No corpses here. You will have to make some first.",
    "Not a single scrap of carrion in sight.",
    "Your stomach growls at the spotless floor.",
    "Nothing here to devour. Try killing something first.",
    "No bodies on the ground. Dining is postponed.",
    "You scan the room for snacks. Zero corpses.",
    "The buffet is empty. Not even a stray rat.",
    "There is nothing left here to chew on.",
    "Empty floor. No questionable organs available.",
    "Nothing edible lies here. Just dust and stone.",
    "You crouch to feast, then realize nothing is dead here.",
    "No fresh remains here. Your appetite waits.",
    "The ground is disappointingly corpse-free.",
    "Nothing to eat. Everything nearby is either alive or gone.",
    "Zero carcasses detected. Hunt first, dine second.",
    "No corpses around. Even a goblin would go hungry here.",
    "You find nothing worth biting on this floor.",
    "The pantry is bare. Slay a monster to restock.",
    "Not a bone, slime puddle, or morsel in sight.",
    "Nothing here to gobble down.",
)


def _next_empty_eat_line(caller):
    prev = getattr(caller.ndb, "_empty_eat_idx", None)
    idx = 0 if prev is None else (int(prev) + 1) % len(EMPTY_EAT_ALL_LINES)
    caller.ndb._empty_eat_idx = idx
    return EMPTY_EAT_ALL_LINES[idx]


def _all_corpses(caller):
    room = getattr(caller, "location", None)
    if room is None:
        return []
    return [o for o in room.contents if getattr(o.db, "is_corpse", False)]


class CmdEatCorpse(Command):
    """
    Feast on a raw corpse (feral and monstrous races only).

    Usage:
      eat
      eat corpse
      eat <corpse>
      eat all
    """

    key = "eat"
    aliases = ["eat corpse", "devour", "feast"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        raw = (self.args or "").strip()
        low = raw.lower()
        cmd = (getattr(self, "cmdstring", None) or "eat").strip().lower()

        if low == "all" or low == "all corpses" or low == "all corpse":
            corpses = _all_corpses(caller)
            if not corpses:
                caller.msg(_next_empty_eat_line(caller))
                return
            msgs = []
            for corpse in corpses:
                ok, msg = eco.eat_corpse(caller, corpse)
                msgs.append(msg)
                if not ok:
                    break
            caller.msg("\n".join(msgs))
            return

        if not raw and cmd != "eat corpse":
            corpses = _all_corpses(caller)
            if not corpses:
                caller.msg("Eat what?")
                return
            _, msg = eco.eat_corpse(caller, corpses[0])
            caller.msg(msg)
            return

        if low.startswith("corpse "):
            target_text = raw
        else:
            target_text = raw or "corpse"

        if raw and low not in ("corpse", "body"):
            try:
                from world import traveler_guild

                eaten = traveler_guild.eat_traveler_item(caller, raw)
            except Exception:
                eaten = None
            if eaten:
                caller.msg(traveler_guild.wrap(eaten))
                return

        corpse = _find_corpse(caller, target_text)
        if corpse is None:
            # Check if player tried to eat a carried consumable item.
            if raw and low not in ("corpse", "body"):
                for item in caller.contents:
                    ikey = (item.key or "").lower()
                    if low in ikey:
                        if "slime" in ikey and "jelly" in ikey:
                            import time as _time
                            item.delete()
                            caller.db.slime_debuff_until = _time.time() + 180
                            caller.db.slime_debuff_stats = {"DEX": -2, "CHA": -2}
                            hp = int(getattr(caller.db, "hp", 10) or 10)
                            if hp > 2:
                                caller.db.hp = hp - 2
                            caller.msg(
                                "You swallow %s whole. It tastes like stagnant pond water and "
                                "poor judgment. The warning was right there. "
                                "(Queasy: -2 DEX, -2 CHA for 3 minutes.)" % item.key
                            )
                            return
                        caller.msg("You cannot eat %s right now." % item.key)
                        return
                caller.msg("There is no '%s' here to eat." % raw)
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