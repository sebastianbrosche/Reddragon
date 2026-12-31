"""
Mage branch and amulet commands for HOLM.

  branches                  list your Evoker or Elemental branches
  join branch <name>        join an open branch
  advance branch <name>     spend experience to raise a branch level
  branch <name>             show a branch's abilities in learning order
  amulet                    prismatic amulet charge, focus and stored spell
  focus amulet <school>     focus the amulet on one damage type
  release spell             release the spell stored in your amulet
  trance / breaktrance      regeneration trance
  mold lava [item]          Lava Mage: mold raw lava into reboot-bound armour

No em dashes or en dashes.
"""

from evennia import Command


class CmdBranches(Command):
    key = "branches"
    aliases = ["mage branches", "branch list"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        from world import mage_guild
        self.caller.msg(mage_guild.branches_text(self.caller))


class CmdBranch(Command):
    key = "branch"
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        from world import mage_guild
        self.caller.msg(mage_guild.branch_abilities_text(self.caller, self.args))


class CmdJoinBranch(Command):
    key = "join branch"
    aliases = ["joinbranch"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        from world import mage_guild
        self.caller.msg(mage_guild.join_branch(self.caller, self.args))


class CmdAdvanceBranch(Command):
    key = "advance branch"
    aliases = ["advancebranch"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        from world import mage_guild
        self.caller.msg(mage_guild.advance_branch(self.caller, self.args))


class CmdAmulet(Command):
    key = "amulet"
    aliases = ["prismatic amulet"]
    locks = "cmd:all()"
    help_category = "Magic"

    def func(self):
        from world import mage_guild
        self.caller.msg(mage_guild.amulet_text(self.caller))


class CmdFocusAmulet(Command):
    key = "focus amulet"
    aliases = ["focus"]
    locks = "cmd:all()"
    help_category = "Magic"

    def func(self):
        from world import mage_guild
        self.caller.msg(mage_guild.focus_amulet(self.caller, self.args))


class CmdReleaseSpell(Command):
    key = "release spell"
    aliases = ["release stored spell", "release"]
    locks = "cmd:all()"
    help_category = "Magic"

    def func(self):
        from world import mage_guild
        msg = mage_guild.store_or_release(self.caller, "")
        if msg:
            self.caller.msg(msg)


class CmdTrance(Command):
    key = "trance"
    aliases = ["regeneration trance"]
    locks = "cmd:all()"
    help_category = "Magic"

    def func(self):
        from world import mage_guild
        self.caller.msg(mage_guild.trance(self.caller))


class CmdBreakTrance(Command):
    key = "breaktrance"
    aliases = ["break trance"]
    locks = "cmd:all()"
    help_category = "Magic"

    def func(self):
        from world import mage_guild
        self.caller.msg(mage_guild.trance(self.caller, stop=True))


class CmdMoldLava(Command):
    key = "mold lava"
    aliases = ["use mold lava"]
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        from world import mage_guild
        self.caller.msg(mage_guild.mold_lava(self.caller, self.args))


class CmdStudy(Command):
    """
    Study a monster's resistances (Determine effectiveness, Estimate efficiency).

    Usage:
      study <monster>
    """

    key = "study"
    aliases = ["determine effectiveness", "estimate efficiency"]
    locks = "cmd:all()"
    help_category = "Magic"

    def func(self):
        from world import mage_guild, prestige

        char = self.caller
        known = set(prestige.available(char))
        if not ({{"determine effectiveness", "estimate efficiency"}} & known):
            char.msg("You have not learned to study a monster's resistances yet.")
            return
        target = mage_guild._find_monster(char, self.args.strip())
        if target is None:
            char.msg("Study which monster? Try: study <monster>")
            return
        char.msg(mage_guild.study(char, target, fine="estimate efficiency" in known))


def mage_commands():
    return [CmdBranches(), CmdBranch(), CmdJoinBranch(), CmdAdvanceBranch(), CmdAmulet(),
            CmdFocusAmulet(), CmdReleaseSpell(), CmdTrance(), CmdBreakTrance(), CmdMoldLava(), CmdStudy()]
