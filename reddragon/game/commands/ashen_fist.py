"""
Ashen Fist commands (BBSB-182, 31 Dec 2026).

  stance [animal|none]   clinch [foe]   hip toss [foe]   body slam [foe]
  armbar [foe]   choke [foe]   counter [foe]   interrupt [foe]
  punch [foe]    stealth     stab [foe]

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


def _make(name, aliases=()):
    cls = type("Cmd_" + name.replace(" ", "_"), (_Move,), {"key": name, "aliases": list(aliases), "move": name,
               "__doc__": "Ashen Fist move: %s.\n\nUsage:\n  %s [monster]" % (name, name)})
    return cls()


def ashen_fist_commands():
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
    ]
