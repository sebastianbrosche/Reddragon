"""
Class, mastery, Reincarnation and Prestige commands for Reddragon.

  class [name]                         show or choose a starter class (at the Adventurers' Guild Entrance)
  skills                               class, skills, spells, mastery %, Prestige rank and Legacies
  train <skill or spell> [amount]      spend experience to raise mastery (default 10%)
  reincarnate [class] [confirm]        respec: refund training experience minus a 10% tax, choose a class
  prestige [skill or spell] [confirm]  start over at level 1 and 0 XP, keeping one 100% skill or spell forever
  cleave <monster>                     Warrior heavy strike
  backstab <monster>                   Rogue opening strike from surprise
"""

from evennia import Command

from world import prestige as P


class CmdClass(Command):
    """
    Show or choose your starter class.

    Usage:
      class
      class warrior, mage, rogue or cleric
    """

    key = "class"
    aliases = ["classes", "choose class"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        P.ensure(caller)
        current = P.char_class(caller)
        name = self.args.strip()
        if not name:
            lines = ["You are %s%s." % (current, (", " + P.prestige_label(caller)) if P.prestige_rank(caller) else ""),
                     "Starter classes of the Adventurers' Guild:"]
            for c in P.STARTER_CLASSES:
                lines.append("  %-8s %s" % (c, P.CLASSES[c]["desc"]))
            if current == "Adventurer":
                lines.append("Choose one at the Adventurers' Guild Entrance with: class <name>.")
            else:
                lines.append("To change your calling later, use reincarnate <class> (a respec with a modest tax).")
            caller.msg("\n".join(lines))
            return
        target = P.find_class(name)
        if target is None or target == "Adventurer":
            caller.msg("There is no starter class called '%s'. Choose warrior, mage, rogue or cleric." % name)
            return
        if current == target:
            caller.msg("You are already a %s." % target)
            return
        if current != "Adventurer":
            caller.msg("You are already a %s. To change your calling, respec with: reincarnate %s" % (current, target.lower()))
            return
        if P.guild_required(caller, "class"):
            return
        caller.db.char_class = target
        caller.msg("The guild masters record your name in the rolls of the %s." % target)
        caller.msg("You are now a %s. %s" % (target, P.CLASSES[target]["desc"]))
        if P.legacies(caller):
            caller.msg("Your Prestige Legacies remain with you: %s." % P.legacy_summary(caller))
        caller.msg("Type skills to see your skills, spells and mastery.")


def _parse_train(args):
    words = args.strip().split()
    amount = None
    if words and words[-1].isdigit():
        amount = int(words[-1])
        words = words[:-1]
    if words and words[-1].lower() in ("max", "full", "all"):
        amount = "max"
        words = words[:-1]
    return " ".join(words), amount


class CmdTrain(Command):
    """
    Spend experience to raise the mastery of a skill or spell.

    Usage:
      train <skill or spell>
      train <skill or spell> <amount>
      train <skill or spell> max

    Without an amount, training raises mastery by 10%. Training draws on your
    lifetime experience, so spending a lot may lower your level.
    """

    key = "train"
    aliases = ["practice"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        P.ensure(caller)
        name, amount = _parse_train(self.args)
        if not name:
            caller.msg("Train which skill or spell? Usage: train <skill or spell> [amount]. Type skills to see yours.")
            return
        key = P.normalize(name)
        if key is None:
            caller.msg("There is no skill or spell called '%s'. Type skills to see the ones you know." % name)
            return
        if not P.knows(caller, key):
            caller.msg("As %s %s you cannot train %s. It belongs to another calling, unless you keep it as a Prestige Legacy." % (
                "an" if P.char_class(caller)[0] in "AEIOU" else "a", P.char_class(caller), key))
            return
        cur = P.mastery(caller, key)
        if cur >= 100:
            caller.msg("Your %s is already mastered to 100%%%s." % (key, " as a Prestige Legacy" if key in P.legacies(caller) else ""))
            return
        if amount is None:
            goal = min(100, cur + P.TRAIN_STEP)
        elif amount == "max":
            goal = 100
        elif amount <= 0:
            caller.msg("Train by how much? Give a number of percent, for example: train %s 10" % key)
            return
        else:
            goal = min(100, cur + amount)
        pool = P.total_xp(caller)
        target = cur
        spent = 0
        while target < goal:
            c = P.step_cost(target)
            if spent + c > pool:
                break
            spent += c
            target += 1
        if target == cur:
            caller.msg("Raising your %s from %d%% to %d%% costs %d experience, and you have only %d available." % (
                key, cur, goal, P.cost_between(cur, goal), pool))
            return
        from world import combat

        before_level = int(caller.db.level)
        P.set_total_xp(caller, pool - spent)
        m = dict(caller.db.mastery)
        m[key] = target
        caller.db.mastery = m
        s = dict(caller.db.mastery_spent)
        s[key] = int(s.get(key, 0)) + spent
        caller.db.mastery_spent = s
        caller.msg("You train %s diligently and spend %d experience. Your %s mastery rises from %d%% to %d%%." % (
            key, spent, key, cur, target))
        if target < goal:
            caller.msg("You ran short of experience before reaching %d%%." % goal)
        if int(caller.db.level) < before_level:
            caller.msg("The effort draws deeply on your experience. You are now level %d." % int(caller.db.level))
        if target >= 100:
            caller.msg("|YYour %s is now mastered to 100%%! You may keep it forever through Prestige (type prestige).|n" % key)
        caller.msg("Experience left for training: %d. Level %d, experience %d." % (
            P.total_xp(caller), int(caller.db.level), int(caller.db.xp)))


def _refund_info(char):
    legs = P.legacies(char)
    spent = {k: int(v) for k, v in dict(char.db.mastery_spent or {}).items() if k not in legs and int(v) > 0}
    total = sum(spent.values())
    tax = int(round(total * P.REINCARNATION_TAX))
    return spent, total, tax, total - tax


class CmdReincarnate(Command):
    """
    Respec: refund the experience spent on training, minus a 10% reincarnation tax,
    reset non legacy skills and spells, and choose a class.

    Usage:
      reincarnate
      reincarnate <class>
      reincarnate <class> confirm
    """

    key = "reincarnate"
    aliases = ["reinc", "respec"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        P.ensure(caller)
        words = self.args.strip().split()
        confirm = bool(words) and words[-1].lower() == "confirm"
        if confirm:
            words = words[:-1]
        target = None
        if words:
            target = P.find_class(" ".join(words))
            if target is None:
                caller.msg("There is no class called '%s'. Choose adventurer, warrior, mage, rogue or cleric." % " ".join(words))
                return
        spent, total, tax, refund = _refund_info(caller)
        legs = P.legacies(caller)
        current = P.char_class(caller)
        if not confirm:
            lines = ["Reincarnation is a respec. The guild masters return the experience you spent on training,",
                     "minus a modest reincarnation tax of %d%%, and reset your non legacy skills and spells." % int(P.REINCARNATION_TAX * 100),
                     "Your level and unspent experience stay as they are, and Prestige Legacies stay at 100% forever.",
                     "",
                     "Current class: %s" % current,
                     "Experience spent on training: %d" % total,
                     "Reincarnation tax (%d%%): %d" % (int(P.REINCARNATION_TAX * 100), tax),
                     "Experience refunded: %d" % refund,
                     "Prestige Legacies kept: %s" % P.legacy_summary(caller)]
            trained = [k for k in P.SKILL_ORDER if k not in legs and P.mastery(caller, k) > 0]
            lines.append("Mastery that would reset: %s" % (", ".join("%s %d%%" % (k, P.mastery(caller, k)) for k in trained) or "none"))
            lines.append("")
            if target:
                lines.append("To reincarnate as %s %s, type: reincarnate %s confirm" % (
                    "an" if target[0] in "AEIOU" else "a", target, target.lower()))
            else:
                lines.append("Choose your new class with: reincarnate <adventurer, warrior, mage, rogue or cleric> confirm")
            caller.msg("\n".join(lines))
            return
        if target is None:
            caller.msg("Confirm which class? Usage: reincarnate <class> confirm")
            return
        if P.guild_required(caller, "reincarnation"):
            return
        pool = P.total_xp(caller)
        P.set_total_xp(caller, pool + refund)
        m = {k: v for k, v in dict(caller.db.mastery).items() if k in legs}
        caller.db.mastery = m
        caller.db.mastery_spent = {}
        caller.db.char_class = target
        caller.msg("The guild masters unbind your old training. %d experience returns to you (%d kept as the reincarnation tax)." % (refund, tax))
        caller.msg("You are reincarnated as %s %s. Level %d, experience %d." % (
            "an" if target[0] in "AEIOU" else "a", target, int(caller.db.level), int(caller.db.xp)))
        if legs:
            caller.msg("Your Prestige Legacies remain at 100%%: %s." % P.legacy_summary(caller))
        caller.msg("Type skills to see your skills, spells and mastery.")
        try:
            from world import races

            races.reset_to_ghost(caller)
            caller.msg("Your old race fades away and you are a Ghost once more, with the neutral baseline of 10 in every stat.")
            caller.msg("Pick a new race and roll fresh stats with: race pick <race> (type races to see them).")
        except Exception:
            from evennia.utils import logger

            logger.log_trace()


def _eligible(char):
    legs = P.legacies(char)
    return [k for k in P.SKILL_ORDER if k not in legs and P.mastery(char, k) >= 100]


class CmdPrestige(Command):
    """
    True Prestige: start over at level 1 with 0 experience and permanently keep
    one skill or spell that you have mastered to 100%, in any future class.

    Usage:
      prestige
      prestige <skill or spell>
      prestige <skill or spell> confirm
    """

    key = "prestige"
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        P.ensure(caller)
        words = self.args.strip().split()
        confirm = bool(words) and words[-1].lower() == "confirm"
        if confirm:
            words = words[:-1]
        eligible = _eligible(caller)
        legs = P.legacies(caller)
        key = None
        if words:
            key = P.normalize(" ".join(words))
            if key is None:
                caller.msg("There is no skill or spell called '%s'." % " ".join(words))
                return
        if key is None:
            lines = ["True Prestige is the path of those willing to begin again.",
                     "If you have mastered a skill or spell to 100%, you may surrender all your levels and experience",
                     "and keep that one mastery forever, at 100%, as a Prestige Legacy. A Legacy works in any class,",
                     "so a Mage may carry a Warrior's attack, and a Rogue may carry a Cleric's minor heal.",
                     "Everything else you trained is lost, and you return to level 1 with 0 experience as an Adventurer.",
                     "Your equipment, coins and completed quests stay with you.",
                     "",
                     "Prestige rank: %s" % (P.prestige_label(caller) or "none"),
                     "Prestige Legacies: %s" % P.legacy_summary(caller),
                     "Eligible (mastered to 100%%): %s" % (", ".join(eligible) or "none yet")]
            if eligible:
                lines.append("To preview, type: prestige %s" % eligible[0])
            else:
                lines.append("Train a skill or spell to 100% first (type skills, then train <skill or spell>).")
            caller.msg("\n".join(lines))
            return
        if key in legs:
            caller.msg("Your %s is already a Prestige Legacy. Choose a different skill or spell." % key)
            return
        if key not in eligible:
            caller.msg("Your %s is at %d%% mastery. Only a skill or spell mastered to 100%% can become a Prestige Legacy." % (
                key, P.mastery(caller, key)))
            return
        if not confirm:
            lost = [k for k in P.SKILL_ORDER if k != key and k not in legs and P.mastery(caller, k) > 0]
            lines = ["Prestige preview: %s" % key,
                     "You would keep %s at 100%% forever, as a Prestige Legacy usable in any class." % key,
                     "You would become Prestige %s." % P.roman(P.prestige_rank(caller) + 1),
                     "You would restart at level 1 with 0 experience (now level %d with %d experience, %d lifetime)." % (
                         int(caller.db.level), int(caller.db.xp), P.total_xp(caller)),
                     "Mastery you would lose: %s" % (", ".join("%s %d%%" % (k, P.mastery(caller, k)) for k in lost) or "none"),
                     "Your class would return to Adventurer, ready to choose a new calling.",
                     "Your equipment, coins and completed quests stay with you.",
                     "",
                     "This cannot be undone. To accept, type: prestige %s confirm" % key]
            caller.msg("\n".join(lines))
            return
        if P.guild_required(caller, "Prestige"):
            return
        from world import combat, spells

        combat.stop_combat(caller)
        new_legs = legs + [key]
        caller.db.prestige_legacies = new_legs
        caller.db.prestige_rank = P.prestige_rank(caller) + 1
        caller.db.mastery = {key: 100 for key in new_legs}
        caller.db.mastery_spent = {}
        caller.db.char_class = "Adventurer"
        P.set_total_xp(caller, 0)
        caller.db.hp = int(caller.db.max_hp)
        spells.restore_sp(caller)
        rank = P.prestige_label(caller)
        bar = "*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*"
        lines = [bar,
                 "The guild bells fall silent. You kneel before the eternal flame of the Adventurers' Guild",
                 "and offer up every victory, every level and every hard won lesson of this life.",
                 "The flame accepts your sacrifice, and in its heart one mastery endures, bright and unbroken:",
                 "  %s, mastered to 100%%, now a Prestige Legacy forever." % key,
                 "",
                 "You rise again as a new adventurer, %s." % rank,
                 "You are level 1 with 0 experience, an Adventurer once more, ready to choose a new calling.",
                 "Your Prestige Legacies: %s" % P.legacy_summary(caller),
                 bar]
        caller.msg("\n".join(lines))
        if caller.location:
            caller.location.msg_contents("A column of golden flame rises around %s, who emerges reborn as %s." % (
                caller.key, rank), exclude=[caller])
        caller.msg("Choose your new calling with: class warrior, class mage, class rogue or class cleric.")


def _room_monsters(caller):
    from world import combat

    if not caller.location:
        return []
    return [o for o in caller.location.contents if combat.is_monster(o)]


def _find_monster(caller, text, verb):
    from commands.targeting import resolve
    from world import combat

    pool = _room_monsters(caller)
    text = (text or "").strip()
    if not text:
        current = caller.ndb.combat_target
        if current is not None and combat.is_monster(current) and current.location == caller.location:
            return current, None
        if len(pool) == 1:
            return pool[0], None
        return None, ("%s which monster? Usage: %s <monster>" % (verb.capitalize(), verb)) if pool else "There is nothing here to fight."
    obj, err, q = resolve(caller, text, pool)
    if err:
        return None, err
    if obj is None:
        return None, "You see no %s here." % text
    return obj, None


def _special_strike(caller, target, skill, mult, crit_chance, opening):
    import random
    from world import combat

    combat.ensure_player_stats(caller)
    s = combat.settings(caller)
    low, high = combat.player_damage_range(caller)
    dmg = int(round(random.randint(low, high) * mult * P.melee_damage_mult(caller)))
    crit = random.random() < crit_chance
    if crit:
        dmg *= 2
    target.db.hp = int(target.db.hp or 0) - dmg
    line = combat._hit_line("You", target.tier_name(), "slash" if skill == "backstab" else "slam",
                            "back" if skill == "backstab" else random.choice(combat.BODY_PARTS),
                            dmg, int(target.db.max_hp or 1), s, crit)
    if skill == "backstab":
        caller.msg("You slip behind %s and drive your strike home!" % target.tier_name())
    else:
        caller.msg("You wind up and cleave down with all your strength!")
    caller.msg(line)
    if caller.location:
        caller.location.msg_contents("%s %s %s!" % (caller.key, "backstabs" if skill == "backstab" else "cleaves", target.tier_name()), exclude=[caller])
    P.practice(caller, skill)
    if skill != "attack":
        P.practice(caller, "attack", chance=P.PRACTICE_CHANCE / 2)
    if int(target.db.hp) <= 0:
        combat.monster_died(caller, target)
        return
    if opening or not combat.in_combat(caller):
        combat.start_combat(caller, target, announce=False)
        caller.msg("You are now fighting %s." % target.tier_name())


class CmdCleave(Command):
    """
    A heavy strike of the Warrior.

    Usage:
      cleave <monster>
    """

    key = "cleave"
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        if not P.knows(caller, "cleave"):
            caller.msg("You have not learned to cleave. It is a skill of the Warrior.")
            return
        target, err = _find_monster(caller, self.args, "cleave")
        if err:
            caller.msg(err)
            return
        m = P.mastery(caller, "cleave")
        _special_strike(caller, target, "cleave", 1.5 + 1.0 * m / 100.0, 0.10 + 0.15 * m / 100.0, False)


class CmdBackstab(Command):
    """
    A Rogue opening strike from surprise, before the fight begins.

    Usage:
      backstab <monster>
    """

    key = "backstab"
    aliases = ["bs"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        from world import combat

        caller = self.caller
        if not P.knows(caller, "backstab"):
            caller.msg("You have not learned to backstab. It is a skill of the Rogue.")
            return
        if combat.in_combat(caller):
            caller.msg("You cannot backstab in the middle of a fight. Strike from surprise before combat begins.")
            return
        target, err = _find_monster(caller, self.args, "backstab")
        if err:
            caller.msg(err)
            return
        m = P.mastery(caller, "backstab")
        _special_strike(caller, target, "backstab", 1.8 + 1.2 * m / 100.0, P.backstab_crit_chance(caller), True)


def prestige_commands():
    return [CmdClass(), CmdTrain(), CmdReincarnate(), CmdPrestige(), CmdCleave(), CmdBackstab()]


class CmdSkills(Command):
    """
    Show your class, skills, spells, mastery and Prestige Legacies.

    Usage:
      skills
    """

    key = "skills"
    aliases = ["skill", "mastery"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        self.caller.msg(P.skills_text(self.caller))
