"""
Command for the Dungeon Crawler Carl inspired Blood Bar and L80+ tuning.

  bloodburn                drain your full Blood Bar in combat (or fire tuned skill)
  bloodburn status         show Blood Bar charge and L80+ tuned skill
  bloodburn list           list all tunable L80+ Blood Burn skills
  bloodburn set <skill>    tune which skill fires at 100% Blood Bar (L80+)
  bloodburn clear          clear tuned skill and return to manual Blood Burn
"""

from evennia import Command

from world import blood_bar, combat_control


class CmdBloodBurn(Command):
    """
    Drain your charged Blood Bar in combat, or tune your L80+ Blood Burn skill.

    Usage:
      bloodburn                (aliases: bburn, boom, bb, unleash, burnblood)
      bloodburn status
      bloodburn list
      bloodburn set <skill>
      bloodburn clear
    """

    key = "bloodburn"
    aliases = ["bburn", "boom", "bb", "unleash", "burnblood"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        raw = (self.args or "").strip()
        if not raw:
            ok, msg = blood_bar.execute_bloodburn(self.caller)
            if msg:
                self.caller.msg(msg)
            return

        parts = raw.split(None, 1)
        sub = parts[0].lower()
        rest = parts[1].strip() if len(parts) > 1 else ""

        if sub == "status":
            self.caller.msg(combat_control.blood_burn_status_text(self.caller))
            return
        if sub == "list":
            self.caller.msg(combat_control.blood_burn_list_text(self.caller))
            return
        if sub == "clear":
            _, msg = combat_control.clear_tuned_blood_burn(self.caller)
            self.caller.msg(msg)
            return
        if sub == "set":
            if not rest:
                self.caller.msg("Usage: bloodburn set <skill>. Type 'bloodburn list' to see choices.")
                return
            _, msg = combat_control.set_tuned_blood_burn(self.caller, rest)
            self.caller.msg(msg)
            return

        self.caller.msg(
            "Usage: bloodburn | bloodburn status | bloodburn list | bloodburn set <skill> | bloodburn clear"
        )


def blood_bar_commands():
    return [CmdBloodBurn()]
