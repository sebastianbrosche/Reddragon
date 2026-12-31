"""
Necromancer branch commands for HOLM (Heathen > Necromancer, stored as Ossuary).

  animate [type] [corpse]             raise a minion from a corpse
  preserve corpse [corpse]            Death rites: keep a corpse fresh
  repair undead <minion> [with <corpse>]
  upgrade undead <minion> [with <corpse>]
  explode corpse [corpse]             Corpse explosion
  release <minion>                    Release undead
  store minion [minion]               Lethargy of Shirija
  recall minion [minion]
  recover <minion>                    bring back a fallen minion (gold, limit)
  minion equip <minion> = <item>
  minion unequip <minion>
  minions                             list your undead
  corpses                             corpses here and how fresh they are
  necro                               Necromancer arts in unlock order
  lichdom                             lich transformation ritual and status
  tend [minion] [with ...]            restore minion upkeep
  salvage corpse [corpse]             carry corpse supplies for later
  golem [bone|flesh|iron|blood]       summon a solo tank
  leash                               how long minions fight without you
  recall minions [minion]             call distant minions back

No em dashes or en dashes.
"""

from evennia.commands.command import Command

from world import necromancer as necro


class CmdAnimate(Command):
    """
    Raise an undead minion from a corpse.

    Usage:
      animate [corpse]
      animate <type> [corpse]

    Types: skeleton, skeleton warrior, bone archer, ghoul,
    zombie, abomination, mummy, wraith, vampire.
    """

    key = "animate"
    aliases = ["animate dead", "raise undead"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        self.caller.msg(necro.raise_minion(self.caller, self.args))


class CmdPreserveCorpse(Command):
    """
    Death rites: preserve a corpse so it does not decay.

    Usage:
      preserve corpse [corpse]
    """

    key = "preserve corpse"
    aliases = ["preserve", "death rites"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        text = self.args.strip()
        if self.cmdstring.lower() == "preserve" and not text:
            self.caller.msg("Preserve what? Try: preserve corpse.")
            return
        self.caller.msg(necro.preserve(self.caller, text))


class CmdRepairUndead(Command):
    """
    Repair a damaged minion with a corpse.

    Usage:
      repair undead <minion> [with <corpse>]
    """

    key = "repair undead"
    aliases = ["mend undead", "heal undead"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        self.caller.msg(necro.repair(self.caller, self.args))


class CmdUpgradeUndead(Command):
    """
    Mould a fresh corpse into a minion to upgrade it.

    Usage:
      upgrade undead <minion> [with <corpse>]
    """

    key = "upgrade undead"
    aliases = ["mould body", "mold body"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        self.caller.msg(necro.upgrade(self.caller, self.args))


class CmdExplodeCorpse(Command):
    """
    Corpse explosion: burst a corpse to hit every enemy here.

    Usage:
      explode corpse [corpse]
    """

    key = "explode corpse"
    aliases = ["corpse explosion", "detonate corpse"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        self.caller.msg(necro.explode(self.caller, self.args))


class CmdReleaseUndead(Command):
    """
    Release a minion. Its gear comes back to you.

    Usage:
      release <minion>
      release undead <minion>
    """

    key = "release undead"
    aliases = ["release minion"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        self.caller.msg(necro.release(self.caller, self.args))


class CmdStoreMinion(Command):
    """
    Store a minion so it costs no concentration.

    Usage:
      store minion [minion]
    """

    key = "store minion"
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        self.caller.msg(necro.store(self.caller, self.args))


class CmdRecallMinion(Command):
    """
    Recall a stored minion.

    Usage:
      recall minion [minion]
    """

    key = "recall minion"
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        self.caller.msg(necro.recall(self.caller, self.args))


class CmdRecoverMinion(Command):
    """
    Recover a fallen minion for gold, a few times per reboot.

    Usage:
      recover <minion>
      recover minion <minion>
    """

    key = "recover minion"
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        self.caller.msg(necro.recover(self.caller, self.args))


class CmdRecover(Command):
    """
    Recover a fallen minion, only if you have one by that name.

    Usage:
      recover <minion>
    """

    key = "recover"
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        text = self.args.strip()
        if text.lower().startswith("minion "):
            text = text[7:].strip()
        try:
            rec = necro.find_record(self.caller, text, states=("fallen",))
        except Exception:
            rec = None
        if rec is None or not necro.is_necromancer(self.caller):
            self.caller.msg("Recover what? Fallen minions: recover minion <minion>.")
            return
        self.caller.msg(necro.recover(self.caller, text))


class CmdMinion(Command):
    """
    Give gear to a minion or take it back.

    Usage:
      minion equip <minion> = <item>
      minion unequip <minion>
    """

    key = "minion"
    aliases = ["minion equip", "minion unequip"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        raw = self.args.strip()
        cmd = self.cmdstring.lower()
        low = raw.lower()
        if cmd == "minion equip" or low.startswith("equip "):
            rest = raw if cmd == "minion equip" else raw[6:]
            if "=" in rest:
                m, item = rest.split("=", 1)
            elif " with " in rest.lower():
                i = rest.lower().index(" with ")
                m, item = rest[:i], rest[i + 6:]
            else:
                self.caller.msg("Try: minion equip <minion> = <item>.")
                return
            self.caller.msg(necro.equip(self.caller, m.strip(), item.strip()))
            return
        if cmd == "minion unequip" or low.startswith("unequip "):
            rest = raw if cmd == "minion unequip" else raw[8:]
            self.caller.msg(necro.unequip(self.caller, rest.strip()))
            return
        self.caller.msg(necro.minions_text(self.caller))


class CmdMinions(Command):
    """
    List your undead minions.

    Usage:
      minions
    """

    key = "minions"
    aliases = ["undead"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        self.caller.msg(necro.minions_text(self.caller))


class CmdCorpses(Command):
    """
    Show corpses here and how fresh they are.

    Usage:
      corpses
    """

    key = "corpses"
    aliases = ["necromancy"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        refusal = necro.access_refusal(self.caller)
        self.caller.msg(refusal or necro.corpses_text(self.caller))


class CmdNecro(Command):
    """
    Necromancer arts in Islands of Myth unlock order.

    Usage:
      necro
    """

    key = "necro"
    aliases = ["necromancer"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        refusal = necro.access_refusal(self.caller)
        self.caller.msg(refusal or necro.unlock_text(self.caller))


class CmdLichdom(Command):
    """
    Begin or finish the lich transformation, or see lich status.

    Usage:
      lichdom
      lich status
    """

    key = "lichdom"
    aliases = ["lich", "lich status", "lich transformation"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        self.caller.msg(necro.lichdom(self.caller))


class CmdTendUndead(Command):
    """
    Patch, repair or feed an undead minion to restore its upkeep.

    Usage:
      tend [minion] [with corpse|spell|blood|supplies|part|gold]
      feed undead [minion]

    Skeletons need bone repairs, zombies need patches, ghouls and
    vampires need corpses or blood, golems need light patching.
    """

    key = "tend"
    aliases = ["tend undead", "feed undead", "patch undead"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        from world import necro_upkeep

        self.caller.msg(necro_upkeep.tend(self.caller, self.args))


class CmdSalvageCorpse(Command):
    """
    Strip a corpse into portable supplies for later minion upkeep.

    Usage:
      salvage corpse [corpse]
    """

    key = "salvage corpse"
    aliases = ["salvage"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        from world import necro_upkeep

        self.caller.msg(necro_upkeep.salvage(self.caller, self.args))


class CmdGolem(Command):
    """
    Summon one golem. It tanks for you only when you are solo.

    Usage:
      golem [bone|flesh|iron|blood] [corpse]

    Bone and flesh golems need a corpse, an iron golem needs gold,
    and a blood golem takes some of your health.
    """

    key = "golem"
    aliases = ["summon golem"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        from world import necro_upkeep

        self.caller.msg(necro_upkeep.summon_golem(self.caller, self.args))


class CmdLeash(Command):
    """
    Show how long your minions keep fighting after you leave a room.

    Usage:
      leash
    """

    key = "leash"
    aliases = ["long leash"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        from world import necro_upkeep

        self.caller.msg(necro_upkeep.leash_text(self.caller))


class CmdRecall(Command):
    """
    Call back minions fighting in another room, or a stored minion.

    Usage:
      recall
      recall <stored minion>
      recall minions [minion]
    """

    key = "recall minions"
    aliases = ["recall"]
    locks = "cmd:all()"
    help_category = "Necromancer"

    def func(self):
        from world import necro_upkeep

        char = self.caller
        text = self.args.strip()
        if self.cmdstring.lower() == "recall" and text:
            stored = necro.find_record(char, text, states=("stored",))
            active = necro.find_record(char, text, states=("active",))
            if stored is not None and not (active and necro_upkeep.find_leash(char, active["id"])):
                char.msg(necro.recall(char, text))
                return
        char.msg(necro_upkeep.recall_command(char, text))


def necromancer_commands():
    return [
        CmdAnimate(), CmdPreserveCorpse(), CmdRepairUndead(), CmdUpgradeUndead(),
        CmdExplodeCorpse(), CmdReleaseUndead(), CmdStoreMinion(), CmdRecallMinion(),
        CmdRecoverMinion(), CmdRecover(), CmdMinion(), CmdMinions(), CmdCorpses(),
        CmdNecro(), CmdLichdom(), CmdTendUndead(), CmdSalvageCorpse(), CmdGolem(),
        CmdLeash(), CmdRecall(),
    ]
