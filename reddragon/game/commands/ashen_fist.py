"""
Ashen Fist and Nightblade commands (BBSB-182, BBSB-332, 31 Dec 2026).

  stance [animal|none]   clinch [foe]   hip toss [foe]   body slam [foe]
  armbar [foe]   choke [foe]   counter [foe]   interrupt [foe]
  punch [foe]    stealth     stab [foe]
  branch [join|advance <name>]
  plus direct shortcuts for key Ashen Fist and Nightblade active skills.

No em dashes or en dashes.
"""

from evennia import Command


def _target(caller, text, verb):
    from commands.prestige import _find_monster
    return _find_monster(caller, (text or "").strip(), verb)


class _Move(Command):
    locks = "cmd:all()"
    help_category = "Combat"
    move = ""
    needs_target = True

    def func(self):
        from world import ashen_fist as AF
        caller = self.caller
        if self.move == "stance":
            out = AF.do_stance(caller, self.args)
            if out:
                caller.msg(out)
            return
        if self.move == "stealth":
            out = AF.do_stealth(caller)
            if out:
                caller.msg(out)
            return
        target, err = _target(caller, self.args, self.move)
        if err:
            caller.msg(err)
            return
        fn = {
            "clinch": AF.do_clinch, "hip toss": AF.do_hip_toss, "body slam": AF.do_body_slam,
            "armbar": AF.do_armbar, "choke": AF.do_choke, "counter": AF.do_counter,
            "interrupt": AF.do_interrupt, "stab": AF.do_stab, "punch": AF.do_punch,
        }[self.move]
        for line in fn(caller, target) or []:
            caller.msg(line)


class _SkillMove(Command):
    locks = "cmd:all()"
    help_category = "Combat"
    skill_key = ""

    def func(self):
        from world import ashen_nightblade_skills as AN
        AN.do_active_skill(self.caller, self.skill_key, self.args)


class CmdAshenBranch(Command):
    """
    View, join, or advance Ashen Fist and Nightblade subguild branches.

    Usage:
      branch
      branch join <branch name>
      branch advance <branch name>
    """

    key = "branch"
    aliases = ["afbranch", "nbbranch", "subguild"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import ashen_nightblade_skills as AN
        parts = (self.args or "").strip().split(None, 1)
        if not parts:
            self.caller.msg(AN.branch_status(self.caller))
            return
        sub = parts[0].lower()
        rest = parts[1].strip() if len(parts) > 1 else ""
        if sub == "join" and rest:
            self.caller.msg(AN.join_branch(self.caller, rest))
        elif sub in ("advance", "adv", "level") and rest:
            self.caller.msg(AN.advance_branch(self.caller, rest))
        else:
            self.caller.msg(AN.branch_status(self.caller))


def _make(name, aliases=()):
    cls = type("Cmd_" + name.replace(" ", "_"), (_Move,), {"key": name, "aliases": list(aliases), "move": name,
               "__doc__": "Ashen Fist move: %s.\n\nUsage:\n  %s [monster]" % (name, name)})
    return cls()


def _make_skill(name, aliases=()):
    cls = type("CmdAN_" + name.replace(" ", "_"), (_SkillMove,), {
        "key": name, "aliases": list(aliases), "skill_key": name,
        "__doc__": "Ashen Fist / Nightblade skill: %s.\n\nUsage:\n  %s [target]" % (name, name),
    })
    return cls()


def ashen_fist_commands():
    try:
        from world import ashen_nightblade_skills as _AN
        _AN.install_hooks()
    except Exception:
        pass
    return [
        _make("stance", ["stances"]),
        _make("clinch", ["grip"]),
        _make("hip toss", ["hiptoss"]),
        _make("body slam", ["bodyslam"]),
        _make("armbar"),
        _make("choke", ["choke out"]),
        _make("counter"),
        _make("interrupt"),
        _make("punch"),
        _make("stealth", ["sneak"]),
        _make("stab"),
        CmdAshenBranch(),
        _make_skill("power kick"),
        _make_skill("dragonfist"),
        _make_skill("nerve strike"),
        _make_skill("viper strike"),
        _make_skill("pounce attack", ["pounce"]),
        _make_skill("fatal strike"),
        _make_skill("strangle"),
        _make_skill("disarm"),
        _make_skill("pickpocket"),
        _make_skill("flight"),
        _make_skill("essence eye"),
        _make_skill("restore self"),
    ]
