"""
Guild, class, mastery, Reincarnation, and True Prestige commands for HOLM.

  guilds                               list all 5 Alpha Orders and 14 playable guilds
  guild <name>                         inspect a guild's full skill/spell tree and prerequisites
  join <name> / class [name]           show or join any guild (at the Adventurers' Guild Entrance)
  skills                               guild, skills, spells, mastery %, Prestige rank and Legacies
  train <skill or spell> [amount]      spend experience to raise mastery (default 10%)
  reincarnate [guild] [confirm]        respec: refund training experience minus a 10% tax, choose a guild
  prestige [skill or spell] [confirm]  start over at level 1 and 0 XP, keeping one 100% skill or spell forever
  use <skill> [target]                 execute any active guild combat skill you know
  cleave <monster>                     Ironbound heavy strike
  backstab <monster>                   Nightblade opening strike from surprise
"""

import random
import time
from evennia import Command

from world import guilds as G
from world import prestige as P


class CmdGuilds(Command):
    """
    List all six Alpha Orders and fifteen playable guilds of HOLM.

    Usage:
      guilds
    """

    key = "guilds"
    aliases = ["guildlist", "orders"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        self.caller.msg(G.guilds_roster_text(self.caller))
        try:
            from world import guild_reveal
            for line in guild_reveal.announce_unlocks(self.caller):
                self.caller.msg(line)
        except Exception:
            pass


def _join_guild_action(caller, name):
    P.ensure(caller)
    current = P.char_class(caller)
    target = P.find_class(name)
    from world.guild_lineup import BRANCH_ROOTS as _branches
    from world import guild_menu as _GM
    if target in _branches and current != "Adventurer":
        _parent = _branches[target][0]
        if _GM.member_of(caller, _parent) or not _GM.member_of(caller, target):
            _master = None
            if caller.location:
                _master = next((o for o in caller.location.contents
                                if _GM.guild_master_guild(o) == target), None)
            if _master is None:
                caller.msg("Visit the %s Guild Master in its guild hall to join." % target)
                return
            caller.msg(_GM.join_guild(caller, target, _master))
            return
    if target is None or target == "Adventurer":
        caller.msg("There is no guild called '%s' that takes walk-ins. Type guilds to see the guilds open to you." % name)
        return
    try:
        from world import guild_reveal
        refusal = guild_reveal.join_refusal(caller, target)
        if refusal:
            caller.msg(refusal)
            return
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    if G.is_freestanding(target):
        from world import freestanding_guilds as FG
        cur_fg = P.freestanding_guild(caller)
        alpha_lvl = int(caller.db.level or 1)
        ok, reason = FG.can_join(
            target,
            None if current == "Adventurer" else current,
            alpha_level=alpha_lvl,
            current_freestanding=cur_fg,
        )
        if not ok:
            from world import traveler_guild
            if target == traveler_guild.GUILD and traveler_guild.is_member(caller):
                caller.msg(traveler_guild.wrap(
                    "You already walk with the Traveler Guild. "
                    "Type advance in the Traveler Guild hall when you have an open guild level."))
                return
            caller.msg(reason)
            return
        caller.db.freestanding_guild = target
        levels = dict(caller.db.freestanding_levels or {})
        levels.setdefault(target, 1)
        caller.db.freestanding_levels = levels
        from world import traveler_guild, guild_menu as GM
        if target == traveler_guild.GUILD:
            starters = [s for s in traveler_guild.SKILL_ORDER if traveler_guild.SKILL_LEVELS[s] <= 1]
            GM.mark_learned(caller, target, starters)
            caller.msg(traveler_guild.welcome_text(caller))
            return
        caller.msg(
            "|gYou are inscribed on the rolls of the %s (Freestanding Guild).|n\n"
            "Type |wskills|n to see your new abilities and |wtrain <ability>|n to practise them."
            % target
        )
        return
    if current == target:
        caller.msg("You are already a member of %s." % target)
        return
    if current != "Adventurer":
        caller.msg("You are already in %s. To change guilds, respec with: reincarnate %s" % (current, target.lower()))
        return
    if P.guild_required(caller, "guild enrollment"):
        return
    caller.db.char_class = target
    caller.msg("The guild masters inscribe your name upon the rolls of %s (%s)." % (target, P.CLASSES[target]["order"]))
    try:
        from world import guild_lineup as _GL
        for _line in _GL.guild_race_lines(target):
            caller.msg(_line)
    except Exception:
        pass
    try:
        from world import achievements

        achievements.on_join_guild(caller, target)
    except Exception:
        pass


class CmdGuild(Command):
    """
    Inspect a guild's full multi-tier progression tree, or join a guild.

    Usage:
      guild <name>
      guild join <name>
      guild leave
      guild
    """

    key = "guild"
    # guildtree belongs to the guild mastery tree command; sharing it
    # removed this guild info command from the cmdset.
    aliases = ["tree"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        P.ensure(caller)
        name = self.args.strip()
        low = name.lower()
        if low == "leave":
            fg = P.freestanding_guild(caller)
            if not fg:
                caller.msg("You do not currently belong to a Freestanding guild. To change your Alpha guild, use: reincarnate <guild>")
                return
            caller.db.freestanding_guild = None
            caller.msg("You turn in your charter and leave the %s." % fg)
            return
        if low.startswith("join "):
            _join_guild_action(caller, name[5:].strip())
            return
        if not name:
            current = P.char_class(caller)
            if current == "Adventurer":
                caller.msg(G.guilds_roster_text(caller))
                return
            name = current
        text = G.guild_detail_text(name, caller)
        if not text:
            caller.msg("There is no guild called '%s'. Type guilds to see all Alpha and Freestanding guilds." % name)
            return
        caller.msg(text)


class CmdClass(Command):
    """
    Show or join a HOLM guild (starter aliases warrior, mage, rogue, cleric also work).

    Usage:
      class
      join <guild>
      class <guild>
    """

    key = "class"
    aliases = ["classes", "choose class", "join", "joinguild"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        P.ensure(caller)
        current = P.char_class(caller)
        name = self.args.strip()
        if not name:
            lines = [
                "You are %s (%s)%s." % (
                    current,
                    P.CLASSES[current]["order"],
                    (", " + P.prestige_label(caller)) if P.prestige_rank(caller) else "",
                ),
                "Quick starter aliases: warrior (Ironbound), mage (Arcane Evoker), rogue (Nightblade), cleric (Dawnweaver).",
                "Type guilds to view the guilds open to you, or guild <name> to inspect a tree.",
            ]
            if current == "Adventurer":
                lines.append("Join any guild at the Adventurers' Guild Entrance with: join <guild> (or class <guild>).")
            else:
                lines.append("To change your guild later, use reincarnate <guild> (a respec with a 10% tax).")
            caller.msg("\n".join(lines))
            return
        _join_guild_action(caller, name)
        caller.msg("You are now %s %s. %s" % ("an" if target[0] in "AEIOU" else "a", target, P.CLASSES[target]["desc"]))
        if P.legacies(caller):
            caller.msg("Your Prestige Legacies remain with you: %s." % P.legacy_summary(caller))
        caller.msg("Type skills to see your skills and spells, or guild %s to inspect your progression tree." % target.lower())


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
    Spend unspent experience to raise the mastery of a skill or spell in 5% steps.

    Usage:
      train <skill or spell>
      train <skill or spell> <amount>
      train <skill or spell> max
    """

    key = "train"
    aliases = ["practice"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        from world import combat

        caller = self.caller
        combat.ensure_player_stats(caller)
        P.ensure(caller)
        name, amount = _parse_train(self.args)
        if not name:
            caller.msg("Usage: train <skill> [amount|max]")
            return
        key = P.normalize(name)
        if key is None:
            caller.msg("No skill or spell called '%s'." % name[:24])
            return
        if not P.knows(caller, key):
            cls = P.char_class(caller)
            try:
                from world import guild_menu as GM

                ul = GM.unlock_level(cls, key)
            except Exception:
                ul = None
            if ul is not None and key == "lava golem":
                caller.msg("Lava golem unlocks at level 45.")
            elif ul is not None:
                caller.msg("%s unlocks at Guild Level %d." % (key, ul))
            else:
                caller.msg("You cannot train %s." % key)
            return
        cur = P.mastery(caller, key)
        cap = int(P.racial_mastery_cap(caller, key))
        from world import overcap_play as _OC
        cur = max(cur, _OC.raw_mastery(caller, key))
        cap = max(cap, _OC.skill_cap(caller, key))
        from world import guild_master_training as _MT
        _overcap_here, _overcap_why = True, ""
        if cap > _OC.normal_ceiling(caller, key) or cap > 100:
            _overcap_here, _overcap_why = _MT.location_check(caller, key)
        _ordinary_cap = min(100, _OC.normal_ceiling(caller, key))
        if not _overcap_here:
            if cur >= _ordinary_cap:
                caller.msg(_overcap_why)
                return
            cap = min(cap, _ordinary_cap)
        if (
            (P.is_combat_skill(key) or P.is_use_trained(caller, key))
            and cur >= P.COMBAT_PASSIVE_CAP
            and P.char_class(caller) == "Adventurer"
            and not P.freestanding_guild(caller)
        ):
            caller.msg("Past %d%%, %s needs a guild trainer. Join a guild first." % (P.COMBAT_PASSIVE_CAP, key))
            return
        if cur >= cap:
            if cur >= min(100, _OC.normal_ceiling(caller, key)):
                _ok, _why = _MT.location_check(caller, key)
                if not _ok:
                    caller.msg(_why)
                    return
                caller.msg("%s is at its ceiling (%d%%). You can train past 100%% here. "
                           "Use overcap buy %s or overcap deed %s to raise its ceiling." % (key, cap, key, key))
                return
            caller.msg("%s is already at cap (%d%%)." % (key, cap))
            return
        if amount is None:
            goal = min(cap, cur + P.TRAIN_STEP)
        elif amount == "max":
            goal = cap
        elif amount <= 0:
            caller.msg("Give a positive percent, e.g. 5.")
            return
        else:
            goal = min(cap, cur + amount)

        xp_avail = int(caller.db.xp or 0)
        # Gold lives in the shared purse (db.silver, plus any legacy db.gold).
        from world import shop_economy as _SE
        gold_avail = int(_SE.purse(caller))
        target = cur
        spent = 0
        gold_spent = 0
        stopped_by_gold = False
        while target < goal:
            nxt = min(goal, target + P.TRAIN_STEP)
            if nxt > 100:
                c = _OC.xp_cost_step(caller, key, target, nxt)
            else:
                c = P.cost_between(target, nxt, ability=key, char=caller)
            g = P.training_gold_cost(target, nxt, ability=key, char=caller)
            if spent + c > xp_avail:
                break
            if gold_spent + g > gold_avail:
                stopped_by_gold = True
                break
            spent += c
            gold_spent += g
            target = nxt

        if target == cur:
            nxt = min(goal, cur + P.TRAIN_STEP)
            if nxt > 100:
                need = _OC.xp_cost_step(caller, key, cur, nxt)
            else:
                need = P.cost_between(cur, nxt, ability=key, char=caller)
            need_gold = P.training_gold_cost(cur, nxt, ability=key, char=caller)
            verb = "study" if (getattr(self, "cmdstring", "") or "").strip().lower() == "study" else "train"
            if stopped_by_gold or (xp_avail >= need and gold_avail < need_gold):
                g_short = max(1, need_gold - gold_avail)
                caller.msg(
                    "You need %d more gold to %s %s past %d%%. (Costs %d gold, you have %d gold.)"
                    % (g_short, verb, key, int(cur), need_gold, gold_avail)
                )
                return
            shortfall = max(1, need - xp_avail)
            caller.msg(
                "You need %d more experience to %s %s. (Costs %d XP, you have %d XP.)"
                % (shortfall, verb, key, need, xp_avail)
            )
            return

        caller.db.xp = xp_avail - spent
        if gold_spent > 0:
            _SE.add_purse(caller, -gold_spent)
        m = dict(caller.db.mastery or {})
        m[key] = target
        caller.db.mastery = m
        s = dict(caller.db.mastery_spent or {})
        s[key] = int(s.get(key, 0) or 0) + spent
        caller.db.mastery_spent = s

        spent_line = "Spent: %d XP (Left: %d XP)" % (spent, int(caller.db.xp))
        if gold_spent > 0:
            spent_line = "Spent: %d XP and %d gold (Left: %d XP, %d gold)" % (
                spent, gold_spent, int(caller.db.xp), int(_SE.purse(caller))
            )
        lines = [
            "|wTrained %s:|n %d%% -> %d%%" % (key, cur, target),
            spent_line,
            "Level %d" % int(caller.db.level or 1),
        ]
        if target < goal:
            if stopped_by_gold:
                lines.append("Short of gold before %d%%." % goal)
            else:
                lines.append("Short of XP before %d%%." % goal)
        if target >= 100:
            lines.append("|YMastered 100%%! Prestige eligible.|n")
        caller.msg("\n".join(lines))


class CmdReincarnate(Command):
    """
    Respec: refund the experience spent on training, minus a 10% reincarnation tax,
    reset non-legacy skills and spells, and choose any guild.

    Usage:
      reincarnate
      reincarnate <guild>
      reincarnate <guild> confirm
    """

    key = "respec"
    aliases = []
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
                caller.msg("There is no guild called '%s'. Type guilds to see the guilds open to you." % " ".join(words))
                return
        spent, total, tax, refund = _refund_info(caller)
        legs = P.legacies(caller)
        current = P.char_class(caller)
        if not confirm:
            lines = [
                "Reincarnation is a respec. The guild masters return the experience you spent on training,",
                "minus a modest reincarnation tax of %d%%, and reset your non-legacy skills and spells." % int(P.REINCARNATION_TAX * 100),
                "Your level and unspent experience stay as they are, and Prestige Legacies stay at 100% forever.",
                "",
                "Current guild: %s" % current,
                "Experience spent on training: %d" % total,
                "Reincarnation tax (%d%%): %d" % (int(P.REINCARNATION_TAX * 100), tax),
                "Experience refunded: %d" % refund,
                "Prestige Legacies kept: %s" % P.legacy_summary(caller),
            ]
            trained = [k for k in P.SKILL_ORDER if k not in legs and P.mastery(caller, k) > 0]
            lines.append("Mastery that would reset: %s" % (", ".join("%s %d%%" % (k, P.mastery(caller, k)) for k in trained) or "none"))
            lines.append("")
            if target:
                lines.append("To reincarnate as %s %s, type: reincarnate %s confirm" % (
                    "an" if target[0] in "AEIOU" else "a", target, target.lower()))
            else:
                lines.append("Choose your new guild with: reincarnate <guild> confirm (type guilds to see the guilds open to you).")
            caller.msg("\n".join(lines))
            return
        if target is None:
            caller.msg("Confirm which guild? Usage: reincarnate <guild> confirm")
            return
        if P.guild_required(caller, "reincarnation"):
            return
        try:
            from world import guild_reveal
            refusal = guild_reveal.join_refusal(caller, target)
            if refusal:
                caller.msg(refusal)
                return
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        pool = P.total_xp(caller)
        P.set_total_xp(caller, pool + refund)
        m = {k: v for k, v in dict(caller.db.mastery).items() if k in legs}
        caller.db.mastery = m
        caller.db.mastery_spent = {}
        caller.db.practice_uses = {}
        caller.db.main_guilds = [target]
        caller.db.char_class = target
        try:
            from world import player_stats

            player_stats.record_reinc(caller)
        except Exception:
            pass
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
        try:
            from world import achievements

            had = bool(caller.db.ach_incarnation)
            achievements.clear_incarnation(caller)
            caller.msg("Your Incarnation achievements fade with your old life. Reboot and Legendary achievements remain.")
        except Exception:
            from evennia.utils import logger

            logger.log_trace()


def _eligible(char):
    legs = P.legacies(char)
    return [
        k for k in P.SKILL_ORDER
        if k not in legs and P.mastery(char, k) >= P.racial_mastery_cap(char, k) and P.legacy_allowed(k)
    ]


class CmdPrestige(Command):
    """
    True Prestige: start over at level 1 with 0 experience and permanently keep
    one skill or spell that you have mastered to 100%, in any future guild.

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
            lines = [
                "True Prestige is the path of those willing to begin again.",
                "If you have mastered a skill or spell to 100%, you may surrender all your levels and experience",
                "and keep that one mastery forever, at 100%, as a Prestige Legacy. A Legacy works in any guild,",
                "so an Arcane Evoker may carry an Ironbound cleave, and a Nightblade may carry a Dawnweaver heal.",
                "Everything else you trained is lost, and you return to level 1 with 0 experience as an Adventurer.",
                "Your equipment, coins and completed quests stay with you.",
                "",
                "Prestige rank: %s" % (P.prestige_label(caller) or "none"),
                "Prestige Legacies: %s" % P.legacy_summary(caller),
                "Eligible (mastered to 100%%): %s" % (", ".join(eligible) or "none yet"),
            ]
            if eligible:
                lines.append("To preview, type: prestige %s" % eligible[0])
            else:
                lines.append("Train a skill or spell to 100% first (type skills, then train <skill or spell>).")
            caller.msg("\n".join(lines))
            return
        if key in legs:
            caller.msg("Your %s is already a Prestige Legacy. Choose a different skill or spell." % key)
            return
        blocked = P.legacy_block_reason(key)
        if blocked:
            caller.msg(blocked)
            return
        if key not in eligible:
            req_cap = P.racial_mastery_cap(caller, key)
            caller.msg("Your %s is at %d%% mastery. Reach your racial mastery cap (%d%%) to make it a Prestige Legacy." % (
                key, P.mastery(caller, key), req_cap))
            return
        if not confirm:
            lost = [k for k in P.SKILL_ORDER if k != key and k not in legs and P.mastery(caller, k) > 0]
            lines = [
                "Prestige preview: %s" % key,
                "You would keep %s at 100%% forever, as a Prestige Legacy usable in any guild." % key,
                "You would become Prestige %s." % P.roman(P.prestige_rank(caller) + 1),
                "You would restart at level 1 with 0 experience (now level %d with %d experience, %d lifetime)." % (
                    int(caller.db.level), int(caller.db.xp), P.total_xp(caller)),
                "Mastery you would lose: %s" % (", ".join("%s %d%%" % (k, P.mastery(caller, k)) for k in lost) or "none"),
                "Your guild would return to Adventurer, ready to choose a new order.",
                "Your equipment, coins and completed quests stay with you.",
                "",
                "This cannot be undone. To accept, type: prestige %s confirm" % key,
            ]
            caller.msg("\n".join(lines))
            return
        if P.guild_required(caller, "Prestige"):
            return
        from world import combat, spells

        combat.stop_combat(caller)
        new_legs = legs + [key]
        caller.db.prestige_legacies = new_legs
        caller.db.prestige_rank = P.prestige_rank(caller) + 1
        caller.db.mastery = {k: 100 for k in new_legs}
        caller.db.mastery_spent = {}
        caller.db.char_class = "Adventurer"
        P.set_total_xp(caller, 0)
        caller.db.hp = int(caller.db.max_hp)
        spells.restore_sp(caller)
        rank = P.prestige_label(caller)
        bar = "*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*~*"
        lines = [
            bar,
            "The guild bells fall silent. You kneel before the eternal flame of the Adventurers' Guild",
            "and offer up every victory, every level and every hard-won lesson of this life.",
            "The flame accepts your sacrifice, and in its heart one mastery endures, bright and unbroken:",
            "  %s, mastered to 100%%, now a Prestige Legacy forever." % key,
            "",
            "You rise again as a new adventurer, %s." % rank,
            "You are level 1 with 0 experience, an Adventurer once more, ready to join any guild.",
            "Your Prestige Legacies: %s" % P.legacy_summary(caller),
            bar,
        ]
        caller.msg("\n".join(lines))
        if caller.location:
            caller.location.msg_contents("A column of golden flame rises around %s, who emerges reborn as %s." % (
                caller.key, rank), exclude=[caller])
        caller.msg("Browse all 14 guilds with: guilds. Join one with: join <guild>.")
        try:
            from world import achievements

            achievements.clear_incarnation(caller)
            achievements.on_true_prestige(caller)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()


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
    try:
        from world import sensory_geometry
        geom = sensory_geometry.geometry_from_room(caller.location)
        if geom is not None:
            geo = sensory_geometry.resolve_geometry(geom, skill=skill)
            if geo.blocked:
                caller.msg("|y%s|n" % geo.message)
                return
            if geo.penalized and geo.message:
                caller.msg("|y%s|n" % geo.message)
            mult *= geo.damage_multiplier
            crit_chance += geo.crit_bonus
    except Exception:
        pass
    s = combat.settings(caller)
    low, high = combat.player_damage_range(caller)
    pf_mult = 1.0
    try:
        from world import guild_spike as _gs

        pf_mult = _gs.pure_fighter_strike_mult(caller)
    except Exception:
        pf_mult = 1.0
    dmg = int(round(random.randint(low, high) * mult * P.melee_damage_mult(caller) * pf_mult))
    crit = random.random() < crit_chance
    from world import openings
    _opening = openings.take(caller, target)
    _natural = crit
    _base = max(1, dmg)
    if _opening:
        crit = True
    if crit:
        dmg *= 2
        try:
            from world import player_stats

            player_stats.record_crit(caller, target)
        except Exception:
            pass
    try:
        from world import guild_spike

        # Strike skills respect the level strike cap (L1 to L11 classic 2x level;
        # L12+ pure fighters scale smoothly with level, weapon quality, and STR/DEX).
        dmg = min(dmg, guild_spike.strike_cap(caller, crit=crit))
        _base = min(_base, guild_spike.strike_cap(caller, crit=False))
    except Exception:
        pass
    if _opening:
        dmg = openings.skill_damage(caller, target, _base, dmg, _opening, natural=_natural)
    target.db.hp = int(target.db.hp or 0) - dmg
    line = combat._hit_line(
        "You",
        target.tier_name(),
        "slash" if skill in ("backstab", "throat strike", "shadowstep", "tiger claw", "feral claw") else "slam",
        "back" if skill == "backstab" else random.choice(combat.BODY_PARTS),
        dmg,
        int(target.db.max_hp or 1),
        s,
        crit,
        target=target,
        attacker=caller,
        defender=target,
    )
    from world import combat_prose
    roach = combat_prose.is_stompable_roach(target)
    if roach:
        pass
    elif skill == "backstab":
        caller.msg("You slip behind %s and drive your strike home!" % target.tier_name())
    elif skill == "cleave":
        caller.msg("You wind up and cleave down with all your strength!")
    else:
        caller.msg("You unleash %s against %s!" % (skill, target.tier_name()))
    caller.msg(line)
    if _opening:
        if _opening.get("guild") == "Aegisweaver":
            caller.msg("A holy smite breaks through.")
        else:
            caller.msg("You strike through the opening.")
        _stun = openings.stun(caller, target, _opening)
        if _stun:
            caller.msg(_stun)
    if caller.location:
        if roach:
            caller.location.msg_contents("%s stomps on the cockroach." % caller.key, exclude=[caller])
        else:
            caller.location.msg_contents("%s strikes %s with %s!" % (caller.key, target.tier_name(), skill), exclude=[caller])
    P.practice(caller, skill)
    if int(target.db.hp) <= 0:
        combat.monster_died(caller, target)
        return
    if opening or not combat.in_combat(caller):
        combat.start_combat(caller, target, announce=False)
        caller.msg("You are now fighting %s." % target.tier_name())


def _match_skill_and_target(args):
    words = (args or "").strip().split()
    if not words:
        return None, ""
    from world import guilds as _G
    for n in range(min(5, len(words)), 0, -1):
        cand = " ".join(words[:n]).lower()
        if cand in _G.ALL_ABILITIES:
            return cand, " ".join(words[n:]).strip()
        if cand in _G.ABILITY_ALIASES:
            return _G.ABILITY_ALIASES[cand], " ".join(words[n:]).strip()
        try:
            key = P.normalize(cand)
        except Exception:
            key = None
        if key is not None:
            return key, " ".join(words[n:]).strip()
    return None, args.strip()


class CmdUse(Command):
    """
    Use any active combat skill, stance ward, or martial technique you know.

    Usage:
      use <skill> [monster]
    """

    key = "use"
    aliases = ["ability", "strike"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        from world.gifts import try_use
        if try_use(self.caller, self.args):
            return
        from world import combat, spells

        caller = self.caller
        P.ensure(caller)
        key, target_text = _match_skill_and_target(self.args)
        if key is None:
            caller.msg("Use which skill? Usage: use <skill> [monster]. Type skills to see yours.")
            return
        try:
            from world import guild_lineup as _GL
            _wr = _GL.weapon_refusal(caller, key)
            if _wr:
                caller.msg(_wr)
                return
        except Exception:
            pass
        # Guild-family active skill dispatch (steel_wayfarer sweep, 31 Dec 2026)
        for _mod_name in ("way_of_steel", "wayfarer", "traveler_guild", "blacksmith_guild"):
            try:
                _m = __import__("world." + _mod_name, fromlist=["try_use_skill"])
                _handled, _msg = _m.try_use_skill(caller, key, target_text)
                if _handled:
                    if _msg:
                        caller.msg(_msg)
                    return
            except Exception:
                pass
        spec = P.SKILLS[key]
        if spec["kind"] == "spell":
            spells.cast(caller, self.args)
            return
        if not P.knows(caller, key):
            caller.msg("You have not learned %s." % key)
            return
        style = spec.get("style", "passive")
        if style == "passive":
            caller.msg("%s is a passive mastery (%s) that works automatically in battle." % (key.capitalize(), P.mastery_tag(caller, key)))
            return
        try:
            from world import druid_sweep as _ds

            if _ds.handle_use(caller, key, target_text):
                return
        except Exception:
            pass
        if style == "ward":
            secs = int(300 * (1.0 + 0.5 * P.mastery(caller, key) / 100.0))
            caller.attributes.add("sanctify_until", time.time() + secs)
            caller.attributes.add("ward_skill", key)
            P.practice(caller, key)
            pct = int(round(P.sanctify_reduction(caller) * 100))
            caller.msg("You activate %s, softening incoming blows by %d%% for about %d minutes." % (
                key, pct, max(1, int(round(secs / 60.0)))))
            return
        if style == "aoe":
            from world import monster_grading

            ready, rem = monster_grading.aoe_cooldown_ready(caller, key, seconds=3.0)
            if not ready:
                caller.msg("You need %.1f s before using %s again." % (rem, key))
                return
            loc = caller.location
            foes = [o for o in (loc.contents if loc else []) if combat.is_monster(o) and int(getattr(o.db, "hp", 0) or 0) > 0]
            if not foes:
                caller.msg("There are no enemies here for %s." % key)
                return
            m = P.mastery(caller, key)
            low, high = combat.player_damage_range(caller)
            power = float(spec.get("power", 1.35)) + 0.65 * m / 100.0
            spike = monster_grading.power_spike_mult(caller)
            P.practice(caller, key)
            from world import combat_prose
            if all(combat_prose.is_stompable_roach(foe) for foe in foes):
                caller.msg("You lift your boot over the cockroaches.")
            else:
                caller.msg("You unleash %s across every foe here!" % key)
            for foe in list(foes):
                if not combat.is_monster(foe) or int(getattr(foe.db, "hp", 0) or 0) <= 0:
                    continue
                pres = monster_grading.area_physical_resist(foe)
                dmg = max(1, int(round(random.randint(low, high) * power * spike * (1.0 - pres))))
                try:
                    from world import guild_spike

                    dmg = min(dmg, guild_spike.crit_cap(caller.db.level))
                except Exception:
                    pass
                foe.db.hp = int(foe.db.hp or 0) - dmg
                display = combat.settings(caller)
                if combat_prose.is_stompable_roach(foe):
                    caller.msg(combat_prose.format_roach_stomp_hit(foe, dmg, display))
                elif display.get("blocks", True):
                    prefix = combat._prefix(dmg, int(foe.db.max_hp or 1), {"number": True, "percent": False, "blocks": True},
                                            attacker=caller, defender=foe)
                    caller.msg("%sYour %s hits %s." % (prefix, key, foe.tier_name()))
                else:
                    from world.combat_display import damage_tier
                    tier = damage_tier(dmg)
                    caller.msg("[%s%d] Your %s hits %s." % (" " if tier < 10 else "", tier, key, foe.tier_name()))
                if int(foe.db.hp) <= 0:
                    combat.monster_died(caller, foe, keep_engaged=True)
                elif not (caller.ndb.combat_target is foe and combat.in_combat(caller)):
                    combat.engage_additional_mob(caller, foe)
            return
        if style == "buff":
            from world import guild_kit_expansion as GKE
            combat.ensure_player_stats(caller)
            hp, mx = int(caller.db.hp), int(caller.db.max_hp)
            gain = max(4, int(round((8 + 2 * int(caller.db.level or 1)) * (1.0 + 0.5 * P.mastery(caller, key) / 100.0))))
            caller.db.hp = min(mx, hp + gain)
            P.practice(caller, key)
            caller.msg("You draw on %s, recovering %d HP (%d/%d). %s" % (
                key, int(caller.db.hp) - hp, int(caller.db.hp), mx, GKE.pick_flavor(GKE.BUFF_FLAVOR_LINES)))
            return
        if style == "trap":
            from world import freestanding_guilds as FG, guild_kit_expansion as GKE, guild_spike
            loc = caller.location
            m = P.mastery(caller, key)
            P.practice(caller, key)
            foes = [o for o in (loc.contents if loc else []) if combat.is_monster(o) and int(getattr(o.db, "hp", 0) or 0) > 0]
            if foes:
                target = foes[0]
                dmg = max(2, int(round(FG.trap_damage(key, room=loc, mastery_pct=m) * (0.6 + 0.04 * int(caller.db.level or 1)))))
                dmg = min(dmg, guild_spike.crit_cap(caller.db.level))
                target.db.hp = int(target.db.hp or 0) - dmg
                caller.msg("Your %s snaps on %s for %d damage! %s" % (
                    key, target.tier_name(), dmg, GKE.pick_flavor(GKE.TRAP_FLAVOR_LINES)))
                if int(target.db.hp) <= 0:
                    combat.monster_died(caller, target, keep_engaged=True)
                elif not combat.in_combat(caller):
                    combat.engage(caller, target)
            else:
                traps = list(getattr(loc.db, "active_traps", None) or []) if loc else []
                if loc is not None and FG.can_place_trap(loc, traps):
                    traps.append({"trap": key, "owner": caller.id, "mastery": m})
                    loc.db.active_traps = traps
                caller.msg("You arm %s here. %s" % (key, GKE.pick_flavor(GKE.TRAP_FLAVOR_LINES)))
            return
        if style == "utility":
            from world import guild_kit_expansion as GKE
            P.practice(caller, key)
            caller.msg("You use %s. %s" % (key, GKE.pick_flavor(GKE.UTILITY_FLAVOR_LINES)))
            return
        # strike
        if spec.get("ambush") and combat.in_combat(caller):
            caller.msg("You cannot use %s in the middle of a fight. Strike from surprise before combat begins." % key)
            return
        target, err = _find_monster(caller, target_text, key)
        if err:
            caller.msg(err)
            return
        m = P.mastery(caller, key)
        base_power = float(spec.get("power", 1.5))
        crit = P.backstab_crit_chance(caller) if key == "backstab" else (0.12 + 0.18 * m / 100.0)
        _special_strike(caller, target, key, base_power + 1.0 * m / 100.0, crit, bool(spec.get("ambush")))


class CmdCleave(Command):
    """
    A heavy strike of the Ironbound.

    Usage:
      cleave <monster>
    """

    key = "cleave"
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        if not P.knows(caller, "cleave"):
            caller.msg("You have not learned to cleave. It is a skill of the Ironbound.")
            return
        target, err = _find_monster(caller, self.args, "cleave")
        if err:
            caller.msg(err)
            return
        m = P.mastery(caller, "cleave")
        _special_strike(caller, target, "cleave", 1.5 + 1.0 * m / 100.0, 0.10 + 0.15 * m / 100.0, False)


class CmdBackstab(Command):
    """
    A Nightblade opening strike from surprise, before the fight begins.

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
        from world import guild_lineup as _GL
        _wr = _GL.weapon_refusal(caller, "backstab")
        if _wr:
            caller.msg(_wr)
            return
        if not P.knows(caller, "backstab"):
            caller.msg("You have not learned to backstab. It is a skill of the Nightblade.")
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
    return [CmdGuilds(), CmdGuild(), CmdClass(), CmdTrain(), CmdReincarnate(), CmdPrestige(), CmdUse()]


class CmdSkills(Command):
    """
    Show your guild, skills, spells, mastery and Prestige Legacies.

    Usage:
      skills
    """

    key = "skills"
    aliases = ["skill", "mastery"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        self.caller.msg(P.skills_text(self.caller))
