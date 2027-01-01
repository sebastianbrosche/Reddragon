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


class _MartialMove(Command):
    locks = "cmd:all()"
    help_category = "Combat"
    move = ""

    def func(self):
        from world import ashen_martial as AM
        caller = self.caller
        text = (self.args or "").strip()
        if self.move == "chi":
            out = AM.status(caller)
        elif self.move == "regain stance":
            out = AM.regain(caller)
        elif self.move in ("kiln fists", "wyrm surge"):
            out = AM.use(caller, self.move, part=text)
        elif self.move == "tiger spirit":
            out = AM.use(caller, self.move)
        else:
            part = None
            if self.move == "joint crack":
                bits = text.rsplit(" ", 1)
                if bits[-1].lower() in ("knee", "arm"):
                    candidate = bits[0] if len(bits) == 2 else ""
                    # A monster name ending in the same word still wins if it matches exactly.
                    from commands.prestige import _room_monsters
                    exact = any(text.lower() in (o.key or "").lower() for o in _room_monsters(caller))
                    if not exact:
                        part = bits[-1].lower()
                        text = candidate
            target, err = _target(caller, text, self.move)
            if err:
                caller.msg(err)
                return
            out = AM.use(caller, self.move, target, part=part)
        for line in out or []:
            caller.msg(line)


def _make_martial(name, aliases=()):
    usage = name if name in ("chi", "regain stance", "tiger spirit", "wyrm surge") else name + " [monster]"
    if name == "kiln fists":
        usage = "kiln fists <kiln|frost|storm|neutral>"
    if name == "joint crack":
        usage += " [knee|arm]"
    return type("CmdMartial_" + name.replace(" ", "_"), (_MartialMove,), {
        "key": name, "aliases": list(aliases), "move": name,
        "__doc__": "Ashen Fist move: %s.\n\nUsage:\n  %s" % (name, usage),
    })()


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


class _SupportCommand(Command):
    locks = "cmd:all()"
    help_category = "Combat"
    ability = ""

    def func(self):
        from world import combat_support as S
        text = (self.args or "").strip()
        if self.ability == "chorus":
            out = S.chorus(self.caller, text)
        elif self.ability == "stillwater trance":
            out = S.trance(self.caller, text)
        elif self.ability == "flying kick":
            from world import ashen_martial as AM
            target, err = _target(self.caller, text, self.ability)
            if err:
                self.caller.msg(err)
                return
            for line in AM.use(self.caller, "flying kick", target) or []:
                self.caller.msg(line)
            return
        else:
            out = S.support(self.caller, self.ability, text)
        if out:
            self.caller.msg(out)


def _support_command(name, usage):
    return type("CmdSupport_" + name.replace(" ", "_"), (_SupportCommand,), {
        "key": name, "aliases": [], "ability": name,
        "__doc__": "%s.\n\nUsage:\n  %s" % (name, usage),
    })()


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
        _make_martial("cinder sweep"),
        _make_martial("cinder rake"),
        _make_martial("joint crack"),
        _make_martial("tiger spirit"),
        _make_martial("tiger shred"),
        _make_martial("ember pounce"),
        _make_martial("last embers"),
        _make_martial("bell palm"),
        _make_martial("furnace roar"),
        _make_martial("spitting viper"),
        _make_martial("kiln fists"),
        _make_martial("wyrm surge"),
        _support_command("chorus", "chorus <ox|mountain|bellows|lantern|hearth|scholar|list>"),
        _support_command("mending warmth", "mending warmth [ally]"),
        _support_command("kindle vigor", "kindle vigor [ally]"),
        _support_command("stillwater trance", "stillwater trance [stop]"),
        _support_command("flying kick", "flying kick [monster]"),
        _make_martial("chi"),
        _make_martial("regain stance"),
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
