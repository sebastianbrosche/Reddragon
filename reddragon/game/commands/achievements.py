"""
Achievement and Reboot Meta commands for HOLM (Valenholm).

  achievements                      list Reboot, Incarnation and Legendary achievements
  achievements read <name or #>     read the full Sovereign decree for an unlocked feat
  achievements equip <name>         equip a permanent Legendary Boon (at most 2)
  achievements unequip <name>       unequip a Legendary Boon
  snark quiet / snark on            toggle compact herald mode
  meta                              show the Reboot Meta: phase, age, mutator rumours
  meta rotate                       builders: start a fresh reboot meta
"""

from evennia.commands.command import Command

from world import achievements as A


def _is_builder(caller):
    if (caller.key or "").lower() == "builder":
        return True
    try:
        return caller.locks.check_lockstring(caller, "perm(Builder)")
    except Exception:
        return False


class CmdAchievements(Command):
    """
    Show your achievements, read Sovereign decrees, and manage Legendary Boons.

    Usage:
      achievements
      achievements read <name or number>
      achievements equip <legendary achievement>
      achievements unequip <legendary achievement>
    """

    key = "achievements"
    aliases = ["ach", "boons", "titles", "achievement"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        args = self.args.strip()
        if not args:
            caller.msg(A.achievements_text(caller))
            return
        parts = args.split(None, 1)
        verb = parts[0].lower()
        rest = parts[1].strip() if len(parts) > 1 else ""

        if verb in ("read", "decree", "show", "view"):
            caller.msg(A.read_decree_text(caller, rest))
            return

        if verb not in ("equip", "unequip"):
            caller.msg(
                "Usage: achievements, achievements read <name or number>, "
                "achievements equip <name>, achievements unequip <name>."
            )
            return

        slug = A.find_achievement(rest)
        if not slug:
            caller.msg("Which Legendary achievement? Try: achievements equip first oath of the silver dawn")
            return
        spec = A.ACHIEVEMENTS[slug]
        if spec["lifespan"] != "legendary":
            caller.msg("%s is a temporary %s achievement. Only permanent Legendary Boons use the equip slots." % (
                spec["name"], A.LIFESPAN_LABEL[spec["lifespan"]].lower()))
            return
        if slug not in A.legendary_earned(caller):
            caller.msg("You have not earned %s yet. How to earn it: %s" % (spec["name"], spec["how"]))
            return
        allowed, why = A.boon_swap_check(caller)
        if not allowed:
            caller.msg(why)
            return
        eq = A.equipped_legendaries(caller)
        if verb == "equip":
            if slug in eq:
                caller.msg("%s is already equipped." % spec["name"])
                return
            if len(eq) >= A.LEGENDARY_SLOTS:
                caller.msg("Both Legendary Boon slots are full (%s). Unequip one first: achievements unequip <name>" % (
                    ", ".join(A.ACHIEVEMENTS[s]["name"] for s in eq)))
                return
            eq.append(slug)
            caller.db.ach_legendary_equipped = eq
            caller.msg("You equip the Legendary Boon %s (%d of %d slots used)." % (
                spec["name"], len(eq), A.LEGENDARY_SLOTS))
            return
        if slug not in eq:
            caller.msg("%s is not equipped." % spec["name"])
            return
        eq.remove(slug)
        caller.db.ach_legendary_equipped = eq
        caller.msg("You unequip the Legendary Boon %s. It stays unlocked." % spec["name"])


class CmdSnark(Command):
    """
    Toggle herald voice preferences for achievements.

    Usage:
      snark
      snark on
      snark quiet
    """

    key = "snark"
    aliases = ["snarky"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        arg = self.args.strip().lower()
        if arg in ("quiet", "off", "short"):
            caller.db.snark_quiet = True
            caller.msg("Achievement alerts set to compact mode. Use 'achievements read <name>' anytime for full decrees.")
        elif arg in ("on", "full", "loud"):
            caller.db.snark_quiet = False
            caller.msg("Achievement alerts stay compact by default. Use 'achievements read <name>' anytime for full decrees.")
        else:
            mode = "quiet" if A.quiet(caller) else "standard"
            caller.msg("Achievement alert mode is %s. Use 'achievements read <name>' to read any Sovereign decree." % mode)


class CmdMeta(Command):
    """
    Show the current Reboot Meta: how long this reboot has run, its phase,
    and rumours of this reboot's world mutators.

    Usage:
      meta
      meta rotate           (builders only) start a fresh reboot meta
      meta persona <name>   (builders only) switch Dungeon Master persona live
    """

    key = "meta"
    aliases = ["rebootmeta", "reboot meta"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world import reboot_meta

        caller = self.caller
        arg = self.args.strip().lower()
        builder = _is_builder(caller)
        if arg == "rotate":
            if not builder:
                caller.msg("Only builders may rotate the reboot meta.")
                return
            rid = reboot_meta.rotate(reason="manual")
            caller.msg("A fresh reboot meta begins: %s. Old reboot achievements have expired." % rid)
        elif arg.startswith("persona"):
            if not builder:
                caller.msg("Only builders may switch the Dungeon Master persona.")
                return
            parts = arg.split(None, 1)
            if len(parts) < 2:
                from world import dm_persona
                caller.msg("Available personas: %s (or 'auto')." % ", ".join(dm_persona.PERSONA_ORDER))
                return
            from world import dm_persona
            persona, forced = dm_persona.set_override(parts[1])
            if persona is None:
                caller.msg("Unknown persona '%s'. Choose: %s, or auto." % (parts[1], ", ".join(dm_persona.PERSONA_ORDER)))
                return
            mode = "forced" if forced else "restored to reboot roll"
            caller.msg("Dungeon Master persona %s: |c%s|n (%s)." % (mode, persona["name"], persona["nudge_desc"]))
        elif arg and arg != "full":
            caller.msg("Usage: meta")
            return
        caller.msg(reboot_meta.meta_text(caller, reveal=builder or arg == "full"))


def achievement_commands():
    return [CmdAchievements(), CmdSnark(), CmdMeta()]
