"""
Commands for the Bloodmancer Playable Sub-Guild (12 skills/spells) (Wave F).
"""

from evennia.commands.command import Command
from world import bloodmancer


def _find_target_mob(caller, arg):
    if arg:
        return caller.search(arg, location=caller.location)
    # Default to current combat target or first hostile in room
    tid = getattr(caller.db, "combat_target_id", None)
    if tid and caller.location:
        for o in caller.location.contents:
            if o.id == tid:
                return o
    hostiles = bloodmancer._room_hostiles(caller.location)
    return hostiles[0] if hostiles else None


class CmdBloodmancer(Command):
    """
    Inspect or join the Bloodmancer prestige sub-guild (Necromancer + Witch).

    Usage:
      bloodmancer
      bloodmancer join
    """

    key = "bloodmancer"
    locks = "cmd:all()"
    help_category = "Guilds"

    def func(self):
        arg = (self.args or "").strip().lower()
        if arg == "join":
            ok, msg = bloodmancer.join_bloodmancer(self.caller)
            self.caller.msg(msg)
            return
        if bloodmancer.is_bloodmancer(self.caller):
            self.caller.msg(
                "|r=== Bloodmancer Sub-Guild ===|n\n"
                "Your 12 Bloodmancer arts:\n"
                "  extract blood, inscribe lure, blood curse, corpse rite, crimson tether,\n"
                "  hemorrhage, blood boil, sanguine pact, arterial lance, coagulate,\n"
                "  exsanguinate, crimson distillation."
            )
            return
        ok, reason = bloodmancer.can_join_bloodmancer(self.caller)
        self.caller.msg(
            "|r=== Bloodmancer Sub-Guild ===|n\n"
            "Status: %s\n"
            "Type 'bloodmancer join' (Necromancers/Ossuary and Witches/Coven of Mind) to swear the oath."
            % reason
        )


class CmdExtractBlood(Command):
    """Extract a tiered blood vial from a fallen corpse."""
    key = "extract blood"
    aliases = ["bleed corpse", "extract"]
    locks = "cmd:all()"
    help_category = "Bloodmancer"

    def func(self):
        _, msg, _ = bloodmancer.extract_blood(self.caller, self.args.strip())
        self.caller.msg(msg)


class CmdInscribeLure(Command):
    """Paint Bloodmancer lure graffiti on a room to draw packs of monsters over time."""
    key = "inscribe lure"
    aliases = ["blood graffiti", "draw lure", "lure graffiti"]
    locks = "cmd:all()"
    help_category = "Bloodmancer"

    def func(self):
        _chant_blood(self.caller, "inscribe lure")


def _chant_blood(caller, key, targeted=False, arg=""):
    from world import spell_chant, guilds

    if spell_chant.blocked(caller):
        return
    ok, err = bloodmancer._require_bloodmancer(caller)
    if not ok:
        caller.msg(err)
        return
    target = _find_target_mob(caller, arg) if targeted else None
    data = guilds.ALL_ABILITIES.get(key, {})
    spec = {
        "name": key, "chant": data.get("chant", "sanguis veritas"),
        "instant": bool(data.get("instant", False)),
    }
    func = getattr(bloodmancer, key.replace(" ", "_"))

    def finish():
        result = func(caller, target) if targeted else func(caller)
        caller.msg(result[1])
        return bool(result[0])

    if targeted:
        valid = target is not None and getattr(target.db, "is_monster", False)
        if not valid:
            return finish()
        if int(target.db.hp or 0) <= 0:
            caller.msg("%s is already dead." % target.key)
            return
    cost = int(data.get("cost", 0) or 0)
    if cost and int(getattr(caller.db, "sp", 0) or 0) < cost:
        caller.msg("Not enough SP (need %d, have %d)." % (cost, int(getattr(caller.db, "sp", 0) or 0)))
        return
    if spell_chant.is_instant(spec):
        from world import chant_data
        line = chant_data.line(key)
        if line:
            caller.msg(line)
        return finish()
    group = []
    if key == "blood boil":
        group = bloodmancer._room_hostiles(caller.location)
    return spell_chant.start(caller, key, spec, finish, target=target, group=group)


class CmdBloodCurse(Command):
    """Draw a blood-chalk curse on the room, inflicting Holy Dread."""
    key = "blood curse"
    aliases = ["inscribe curse", "draw curse"]
    locks = "cmd:all()"
    help_category = "Bloodmancer"

    def func(self):
        _chant_blood(self.caller, "blood curse")


class CmdPurifyCurse(Command):
    """Purify a blood-chalk curse on the room (Paladin/Dawnweaver counter)."""
    key = "purify curse"
    aliases = ["consecrate", "cleanse curse"]
    locks = "cmd:all()"
    help_category = "Skills"

    def func(self):
        _, msg = bloodmancer.purify_blood_curse(self.caller)
        self.caller.msg(msg)


class CmdCorpseRite(Command):
    """Begin a Bloodmancer Corpse Rite to raise Blood Demons from corpses."""
    key = "corpse rite"
    aliases = ["demon ritual", "blood ritual"]
    locks = "cmd:all()"
    help_category = "Bloodmancer"

    def func(self):
        _chant_blood(self.caller, "corpse rite")


class CmdCrimsonTether(Command):
    """Link yourself to a hostile target with Crimson Tether."""
    key = "crimson tether"
    aliases = ["tether"]
    locks = "cmd:all()"
    help_category = "Bloodmancer"

    def func(self):
        _chant_blood(self.caller, "crimson tether", targeted=True, arg=self.args.strip())


class CmdHemorrhage(Command):
    """Inflict stacking Hemorrhage bleed on a hostile monster."""
    key = "hemorrhage"
    aliases = ["bleed"]
    locks = "cmd:all()"
    help_category = "Bloodmancer"

    def func(self):
        _chant_blood(self.caller, "hemorrhage", targeted=True, arg=self.args.strip())


class CmdBloodBoil(Command):
    """AoE spell detonating blood across every hostile monster in the room."""
    key = "blood boil"
    aliases = ["boil"]
    locks = "cmd:all()"
    help_category = "Bloodmancer"

    def func(self):
        _chant_blood(self.caller, "blood boil")


class CmdSanguinePact(Command):
    """Sacrifice HP to surge SP and spell power."""
    key = "sanguine pact"
    aliases = ["pact"]
    locks = "cmd:all()"
    help_category = "Bloodmancer"

    def func(self):
        _chant_blood(self.caller, "sanguine pact")


class CmdArterialLance(Command):
    """Fire a piercing Arterial Lance scaling with missing HP."""
    key = "arterial lance"
    aliases = ["lance"]
    locks = "cmd:all()"
    help_category = "Bloodmancer"

    def func(self):
        _chant_blood(self.caller, "arterial lance", targeted=True, arg=self.args.strip())


class CmdCoagulate(Command):
    """Harden spilled blood into a temporary Crimson Carapace."""
    key = "coagulate"
    locks = "cmd:all()"
    help_category = "Bloodmancer"

    def func(self):
        _chant_blood(self.caller, "coagulate")


class CmdExsanguinate(Command):
    """Execute a low-HP or bleeding foe and harvest a superior blood vial."""
    key = "exsanguinate"
    locks = "cmd:all()"
    help_category = "Bloodmancer"

    def func(self):
        _chant_blood(self.caller, "exsanguinate", targeted=True, arg=self.args.strip())


class CmdCrimsonDistillation(Command):
    """Distill a Bloodmancer blood vial into a potent Sanguine Elixir."""
    key = "crimson distillation"
    aliases = ["distill blood", "distill"]
    locks = "cmd:all()"
    help_category = "Bloodmancer"

    def func(self):
        _, msg, _ = bloodmancer.crimson_distillation(self.caller)
        self.caller.msg(msg)


def bloodmancer_commands():
    return [
        CmdBloodmancer(),
        CmdExtractBlood(),
        CmdInscribeLure(),
        CmdBloodCurse(),
        CmdPurifyCurse(),
        CmdCorpseRite(),
        CmdCrimsonTether(),
        CmdHemorrhage(),
        CmdBloodBoil(),
        CmdSanguinePact(),
        CmdArterialLance(),
        CmdCoagulate(),
        CmdExsanguinate(),
        CmdCrimsonDistillation(),
    ]
