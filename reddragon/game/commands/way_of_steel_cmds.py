"""
Way of Steel branch, stance, warcry and lay hands commands.

  branch                      show the Way of Steel paths and your progress
  branch join <name>          take up a branch
  branch advance <name>       raise a branch one level (spends experience)
  branch skills <name>        skills of a branch in learning order
  stance [aggressive|defensive|balanced]
  warcry                      party warcry, gated by stance
  layhands [ally]             Paladin heal paid with endurance

No em dashes or en dashes.
"""

from commands.command import Command
from world import way_of_steel as WS


class CmdBranch(Command):
    """
    Way of Steel branches and weapon specialties.

    Usage:
      branch
      branch join <name>
      branch advance <name>
      branch skills <name>
    """

    key = "branch"
    aliases = ["branches", "paths"]
    locks = "cmd:all()"
    help_category = "Guild"

    def func(self):
        caller = self.caller
        args = (self.args or "").strip()
        if not args:
            caller.msg(WS.tree_text(caller))
            return
        parts = args.split(None, 1)
        verb = parts[0].lower()
        rest = parts[1] if len(parts) > 1 else ""
        if verb in ("join", "advance", "skills", "skill") and rest:
            key = WS.resolve_branch(rest)
            if not key:
                caller.msg("No such branch. Type branch to see the paths.")
                return
            if verb == "join":
                caller.msg(WS.join_branch(caller, key))
            elif verb == "advance":
                caller.msg(WS.advance_branch(caller, key))
            else:
                caller.msg(WS.branch_skills_text(key))
            return
        key = WS.resolve_branch(args)
        if key:
            caller.msg(WS.branch_skills_text(key))
            return
        caller.msg("Usage: branch join|advance|skills <name>")


class CmdStance(Command):
    """
    Switch between aggressive, defensive and balanced stance.

    Usage:
      stance
      stance aggressive
      stance defensive
      stance balanced
    """

    key = "stance"
    aliases = ["steelstance"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        arg = (self.args or "").strip()
        if not WS.is_steel(caller):
            caller.msg("Only followers of the Way of Steel fight in stances.")
            return
        if not arg:
            caller.msg("Your stance: %s. Use: stance aggressive|defensive|balanced" % WS.stance(caller))
            return
        msg = WS.set_stance(caller, arg)
        caller.msg(msg or "Choose aggressive, defensive or balanced.")


class CmdWarcry(Command):
    """
    Raise a party warcry. Defenders warcry works in the defensive stance,
    cry of the berserker in the aggressive stance.

    Usage:
      warcry
    """

    key = "warcry"
    aliases = ["war cry steel"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        self.caller.msg(WS.warcry(self.caller))


class CmdLayHands(Command):
    """
    Paladin: spend endurance to heal yourself or an ally in the room.

    Usage:
      layhands
      layhands <ally>
    """

    key = "layhands"
    aliases = ["lay hands", "lay on hands"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        target = None
        arg = (self.args or "").strip()
        if arg:
            target = caller.search(arg)
            if not target:
                return
        caller.msg(WS.lay_hands(caller, target))


def way_of_steel_commands():
    return [CmdBranch(), CmdStance(), CmdWarcry(), CmdLayHands()]
