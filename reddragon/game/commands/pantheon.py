"""
Commands for the Pantheon of Gods and Deity Worship (Third Character Pillar).

  pantheon [god]          view all gods, Belief counts, and your devotion
  worship <god> [secret]  swear devotion (or secret multi-god oath for Paladins)
  pray                    pray to your patron deity (stronger at Cathedral altar)
  tithe <silver>          sacrifice silver to boost Devotion and your god's Belief
  forsake                 abandon your deity and suffer Apostasy Wrath
  atone                   pay penance (20 silver) to lift Apostasy Wrath
  godbane                 use a Shard of Unbelief to make a Divine Avatar mortal
  descent [god]           trigger a Divine Descent event (builders / test harness)
"""

from evennia import Command

from world import pantheon


class CmdPantheon(Command):
    """
    Inspect the Pantheon of Valenholm, live Belief counts, and your devotion.

    Usage:
      pantheon
      pantheon <god>
    """

    key = "pantheon"
    aliases = ["gods", "deities", "devotion"]
    locks = "cmd:all()"
    help_category = "Pantheon"

    def func(self):
        from world import god_worship as GW

        arg = self.args.strip()
        if arg:
            self.caller.msg(GW.god_detail(self.caller, arg))
            return
        self.caller.msg(GW.pantheon_lines(self.caller))


class CmdWorship(Command):
    """
    Swear devotion to a deity of the Pantheon. High-level Paladins/Crusaders
    (or Level 50+ veterans) may add up to two secret deities with 'secret'.

    Usage:
      worship <god>
      worship <god> secret
    """

    key = "worship"
    locks = "cmd:all()"
    help_category = "Pantheon"

    def func(self):
        parts = (self.args or "").strip().split()
        if not parts:
            self.caller.msg("Worship whom? Type 'pantheon' to see the gods of Valenholm.")
            return
        secret = False
        if len(parts) >= 2 and parts[-1].lower() == "secret":
            secret = True
            parts = parts[:-1]
        god_name = " ".join(parts)
        if secret:
            # Secret oaths keep the old Paladin path, but the alignment gates apply.
            from world import god_worship as GW

            slug = GW.resolve(god_name)
            refusal = GW.gate_refusal(self.caller, slug) if slug else None
            if refusal:
                self.caller.msg(refusal)
                return
        from world import god_worship as GW

        _, msg = GW.worship(self.caller, god_name, secret=secret)
        self.caller.msg(msg)


class CmdPray(Command):
    """
    Pray to your patron deity to raise Devotion and receive a small grace.
    Praying inside the Cathedral of Valenholm or Ninefold Hearth grants double favour.

    Usage:
      pray
    """

    key = "pray"
    locks = "cmd:all()"
    help_category = "Pantheon"

    def func(self):
        _, msg = pantheon.pray(self.caller)
        self.caller.msg(msg)


class CmdTithe(Command):
    """
    Sacrifice silver coins to your deity to raise Devotion and strengthen
    their live Belief power in the cosmos.

    Usage:
      tithe <amount>
    """

    key = "tithe"
    locks = "cmd:all()"
    help_category = "Pantheon"

    def func(self):
        raw = (self.args or "").strip()
        parts = raw.split()
        if len(parts) >= 2:
            from world import dawnweaver
            self.caller.msg(dawnweaver.tithe_healer(self.caller, raw))
            return
        if not raw.isdigit():
            self.caller.msg("Usage: tithe <amount> (to your deity) or tithe <player> <amount> (to a healer).")
            return
        _, msg = pantheon.tithe(self.caller, int(raw))
        self.caller.msg(msg)


class CmdForsake(Command):
    """
    Renounce your patron deity. Beware: Apostasy triggers immediate divine wrath!

    Usage:
      forsake
    """

    key = "forsake"
    aliases = ["apostasy"]
    locks = "cmd:all()"
    help_category = "Pantheon"

    def func(self):
        from world import god_worship as GW

        if GW.current_deity(self.caller):
            _, msg = GW.renounce(self.caller)
            self.caller.msg(msg)
            return
        _, msg = pantheon.forsake(self.caller)
        self.caller.msg(msg)


class CmdAtone(Command):
    """
    Pay a 20-silver penance offering to lift an Apostasy brand.

    Usage:
      atone
    """

    key = "atone"
    locks = "cmd:all()"
    help_category = "Pantheon"

    def func(self):
        _, msg = pantheon.atone(self.caller)
        self.caller.msg(msg)


class CmdGodBane(Command):
    """
    Unleash a Shard of Unbelief (God-Bane Relic) to strip a manifesting God
    Avatar's immortality for 45 seconds so mortal steel can slay it.

    Usage:
      godbane
    """

    key = "godbane"
    aliases = ["unbelief"]
    locks = "cmd:all()"
    help_category = "Pantheon"

    def func(self):
        _, msg = pantheon.use_godbane(self.caller)
        self.caller.msg(msg)


class CmdDescent(Command):
    """
    Summon a Divine Descent world event in your current room (or the Cathedral).

    Usage:
      descent [god]
    """

    key = "descent"
    locks = "cmd:perm(Builder)"
    help_category = "Pantheon"

    def func(self):
        god = (self.args or "").strip() or "vexis"
        avatar, relic = pantheon.spawn_divine_descent(god, room=self.caller.location)
        if avatar is None:
            self.caller.msg("Could not trigger Divine Descent here.")
            return
        self.caller.msg(
            "|YDivine Descent triggered:|n %s now manifests in %s (alongside %s)."
            % (avatar.key, avatar.location.key, relic.key if relic else "no relic")
        )


class CmdPreach(Command):
    """
    Invite a player in the same room to worship your god.

    Usage:
      preach <player>
      proselytize <player>
    """

    key = "preach"
    aliases = ["proselytize", "proselytise"]
    locks = "cmd:all()"
    help_category = "Pantheon"

    def func(self):
        from world import god_worship as GW

        _, msg = GW.preach(self.caller, self.args)
        self.caller.msg(msg)


class CmdRenounce(Command):
    """
    Renounce the god you worship. Any Celestial Boon fades until you return
    and stay faithful for seven days.

    Usage:
      renounce
    """

    key = "renounce"
    locks = "cmd:all()"
    help_category = "Pantheon"

    def func(self):
        from world import god_worship as GW

        _, msg = GW.renounce(self.caller)
        self.caller.msg(msg)


def pantheon_commands():
    return [
        CmdPantheon(),
        CmdWorship(),
        CmdPray(),
        CmdTithe(),
        CmdForsake(),
        CmdAtone(),
        CmdDescent(),
        CmdPreach(),
        CmdRenounce(),
    ]
