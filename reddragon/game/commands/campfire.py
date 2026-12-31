"""
Campfire posture and wood-stoking commands for HOLM.

  sit                     sit down (extra campfire regen)
  rest                    rest on the ground (extra campfire regen)
  stand                   stand back up
  burn / stoke <wood>     toss burnable wood onto the Tidebell Square campfire
  throw <wood> on fire    toss burnable wood onto the campfire
  put <wood> on fire      toss burnable wood onto the campfire
"""

import re

from evennia import Command

from world import campfire as CF


def _find_carried_item(caller, query):
    q = (query or "").strip().lower()
    if not q:
        return None
    items = [o for o in caller.contents if o.destination is None]
    for o in items:
        if (o.key or "").lower() == q:
            return o
    for o in items:
        if any(a.lower() == q for a in o.aliases.all()):
            return o
    for o in items:
        if q in (o.key or "").lower():
            return o
    return None


def _extract_wood_arg(raw):
    text = (raw or "").strip()
    if not text:
        return ""
    # Strip trailing "on fire", "on the fire", "into fire", "to fire", etc.
    text = re.sub(r"\s+(?:on|onto|in|into|to)\s+(?:the\s+)?(?:camp)?fire\s*$", "", text, flags=re.I)
    # Strip leading "fire with " or "campfire with " or "fire "
    text = re.sub(r"^(?:the\s+)?(?:camp)?fire\s+(?:with\s+)?", "", text, flags=re.I)
    return text.strip()


class CmdSit(Command):
    """Sit down to rest. Sitting makes spell points return four times as fast."""

    key = "sit"
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        caller.db.posture = "sitting"
        if CF.has_campfire(caller.location):
            caller.msg("|yYou sit by the warm campfire.|n")
        else:
            caller.msg("You sit down.")
        if caller.location:
            caller.location.msg_contents("%s sits down." % caller.key, exclude=[caller])


class CmdRest(Command):
    """Rest to recover faster. Resting makes spell points return four times as fast."""

    key = "rest"
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        caller.db.posture = "resting"
        if CF.has_campfire(caller.location):
            caller.msg("|yYou rest beside the crackling fire.|n")
        else:
            caller.msg("You settle down to rest.")
        if caller.location:
            caller.location.msg_contents("%s settles down to rest." % caller.key, exclude=[caller])


class CmdMeditate(Command):
    """Meditate to recover spell points faster.

    Usage:
      meditate

    Resting, sitting or meditating makes spell points return four times as fast.
    Moving, standing or fighting ends it.
    """

    key = "meditate"
    aliases = ["med"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        from world import combat

        if combat.in_combat(caller):
            caller.msg("You cannot meditate while fighting.")
            return
        caller.db.posture = "meditating"
        caller.msg("You sit down and meditate. Your spell points return faster.")
        if caller.location:
            caller.location.msg_contents("%s sits down to meditate." % caller.key, exclude=[caller])


class CmdStand(Command):
    """Stand back up."""

    key = "stand"
    aliases = ["stand up", "rise"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        caller.db.posture = "standing"
        caller.msg("You stand up.")
        if caller.location:
            caller.location.msg_contents("%s stands up." % caller.key, exclude=[caller])


class CmdStokeFire(Command):
    """
    Toss burnable wood onto a campfire to warm the square and build civic rep.

    Usage:
      burn <wood>
      stoke <wood>
      throw <wood> on fire
      put <wood> on fire
    """

    key = "stoke"
    aliases = ["put"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        verb = (self.cmdstring or "").lower()
        raw = (self.args or "").strip()
        if verb == "put" and "collar" in raw.lower():
            from world.dog_collar import use_collar
            use_collar(caller)
            return
        if verb == "put" and "fire" not in raw.lower():
            caller.msg("Try: %s <wood> on fire." % verb)
            return
        if not CF.has_campfire(caller.location):
            caller.msg("There is no campfire here.")
            return
        wood_q = _extract_wood_arg(raw)
        if not wood_q:
            caller.msg("Stoke the fire with what?")
            return
        item = _find_carried_item(caller, wood_q)
        if item is None:
            caller.msg("You are not carrying %s." % wood_q[:20])
            return
        _, msg = CF.stoke_campfire(caller, item)
        caller.msg(msg)


def campfire_commands():
    return [CmdSit(), CmdRest(), CmdMeditate(), CmdStand(), CmdStokeFire()]


def try_stoke_from_args(caller, raw):
    """Shared helper for burn/throw/feed commands when targeting a campfire."""
    if not CF.has_campfire(caller.location):
        return False
    wood_q = _extract_wood_arg(raw)
    if not wood_q:
        caller.msg("Stoke the fire with what?")
        return True
    item = _find_carried_item(caller, wood_q)
    if item is None:
        caller.msg("You are not carrying %s." % wood_q[:20])
        return True
    _, msg = CF.stoke_campfire(caller, item)
    caller.msg(msg)
    return True
