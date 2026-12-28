"""
Achievement and Reboot Meta commands for HOLM (Valenholm).

  ach / ar                          read newest unread decree, or list unlocked decrees
  ach list                          compact 38-column numbered list of unlocked decrees
  ach <number>                      read unlocked decree #<number>
  ach read <name or #>              read decree by title or number
  ach equip <name>                  equip a permanent Legendary Boon (at most 2)
  ach unequip <name>                unequip a Legendary Boon
  ach full                          full checklist of Reboot, Incarnation and Legendary feats
  snark quiet / snark on            toggle compact herald mode
  meta                              show the Reboot Meta: phase, age, mutator rumours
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
    Read Sovereign decrees quickly with 'ach', or browse and equip Legendary Boons.

    Usage:
      ach
      ach list
      ach <number>
      ach read <name or number>
      ach full
      ach equip <legendary achievement>
      ach unequip <legendary achievement>
    """

    key = "ach"
    aliases = ["ar", "achievements", "achievement", "boons", "titles"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        args = self.args.strip()
        if not args:
            decree = A.pop_unread_decree(caller)
            if decree:
                caller.msg(decree)
                return
            caller.msg(A.compact_achievements_list(caller))
            return

        if args.isdigit():
            caller.msg(A.read_decree_text(caller, args))
            return

        parts = args.split(None, 1)
        verb = parts[0].lower()
        rest = parts[1].strip() if len(parts) > 1 else ""

        if verb in ("list", "ls"):
            caller.msg(A.compact_achievements_list(caller))
            return
        if verb in ("full", "all"):
            caller.msg(A.achievements_text(caller))
            return
        if verb in ("read", "decree", "show", "view"):
            caller.msg(A.read_decree_text(caller, rest))
            return

        if verb not in ("equip", "unequip"):
            # Allow 'ach <title>' directly as shorthand for reading by title.
            if A.find_achievement(args):
                caller.msg(A.read_decree_text(caller, args))
                return
            caller.msg(
                "Usage: ach, ach list, ach <#>, ach read <name>, ach equip <name>."
            )
            return

        slug = A.find_achievement(rest)
        if not slug:
            caller.msg("Which Legendary achievement? Try: ach equip first oath of the silver dawn")
            return
        spec = A.ACHIEVEMENTS[slug]
        if spec["lifespan"] != "legendary":
            caller.msg("%s is a temporary %s achievement. Only permanent Legendary Boons use equip slots." % (
                spec["name"], A.LIFESPAN_LABEL[spec["lifespan"]].lower()))
            return
        if slug not in A.legendary_earned(caller):
            caller.msg("You have not earned %s yet. How: %s" % (spec["name"], spec["how"]))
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
                caller.msg("Both Legendary Boon slots are full (%s). Unequip one first: ach unequip <name>" % (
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
            caller.msg("Achievement herald set to quiet mode.")
            return
        if arg in ("on", "loud", "full"):
            caller.db.snark_quiet = False
            caller.msg("Achievement herald set to full mode.")
            return
        mode = "quiet" if getattr(caller.db, "snark_quiet", False) else "full"
        caller.msg("Achievement herald is currently %s. Use: snark on | snark quiet." % mode)


class CmdMeta(Command):
    """
    View the current Reboot Meta: phase, age, and mutator rumours.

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
