"""
Combat, experience and monster commands for HOLM.

  kill <target>, ka, attack   start fighting a monster
  consider <target>, con      compare a monster's level with yours
  xp, score, ss               level, HP, XP, kills, coins, fullness
  flee                        break off the fight and step away
  combat ...                  combat display settings
  loot <corpse>               take the coins from a corpse
"""

import random
import re

from evennia import Command

from commands.targeting import resolve
from world import combat


def _room_monsters(caller):
    if not caller.location:
        return []
    mobs = [o for o in caller.location.contents if combat.is_monster(o)]
    mobs.sort(key=combat.monster_rank_order)
    return mobs


GENERIC_KILL_WORDS = frozenset({
    "monster", "mob", "enemy", "creature", "foe",
    "someone", "something", "anyone", "anything",
})

ALL_KILL_WORDS = frozenset({"all", "mobs", "monsters", "enemies", "everything", "everyone"})

EMPTY_LOOT_LINES = (
    "There is nothing left here to loot.",
    "Not a single unlooted corpse or stray coin in sight.",
    "The floor is picked clean. Not even a bent bronze coin.",
    "You pat the empty air. Zero loot found.",
    "Nothing to loot here unless you count dust.",
    "Every pocket in this room is already empty.",
    "No corpses, no coins, no free lunch.",
    "You scan the ground with greedy hope and find nothing.",
    "The room offers zero treasure and mild disappointment.",
    "Nothing here worth stuffing into your pack.",
    "If there was loot here, someone beat you to it.",
    "You check twice. Still nothing to loot.",
    "Only bare ground and broken dreams here.",
    "Not a coin, not a trinket, not a fresh corpse.",
    "Your looting hands find only empty space.",
    "Zero corpses waiting to be ransacked here.",
    "You look for spoils and come up empty-handed.",
    "Nothing left to pillage in this room.",
    "Clean floor, empty pockets, no loot.",
    "You rummage around dramatically and find nothing.",
    "No fallen foes left to pick clean here.",
    "Not a single copper hiding in the corners.",
    "The loot fairy skipped this room.",
    "Nothing to loot. Try winning a fight first.",
)


def _strip_article(text):
    return re.sub(r"^(?:a|an|the)\s+", "", (text or "").strip(), flags=re.IGNORECASE).strip()


def _weakest_attackable(caller):
    mobs = [
        m for m in _room_monsters(caller)
        if combat.is_attackable_mob(m) and int(getattr(m.db, "hp", 1) or 0) > 0
    ]
    if not mobs:
        return None
    mobs.sort(key=lambda m: (int(getattr(m.db, "level", 1) or 1), int(getattr(m.db, "hp", 0) or 0)))
    return mobs[0]


def _find_monster(caller, text):
    pool = _room_monsters(caller)
    try:
        from world import hell_overhaul

        if caller.location:
            for o in caller.location.contents:
                if o not in pool and hell_overhaul.is_city_guard(o):
                    pool.append(hell_overhaul.make_guard_fightable(o))
    except Exception:
        pass
    cleaned = _strip_article(text)
    if not cleaned or cleaned.lower() in GENERIC_KILL_WORDS:
        weakest = _weakest_attackable(caller)
        return (weakest if weakest is not None else (pool[0] if pool else None)), None
    obj, err, q = resolve(caller, cleaned, pool)
    return obj, err


def _split_kill_targets(text):
    """Split multi-target kill phrases such as 'rat and slime', 'rat, slime', 'rat, kill slime'."""
    if not text:
        return []
    parts = re.split(r"\s*,\s*|\s+and\s+", text.strip(), flags=re.IGNORECASE)
    cleaned = []
    for part in parts:
        p = re.sub(r"^(?:kill|attack|ka|k)\s+", "", part.strip(), flags=re.IGNORECASE).strip()
        if p:
            cleaned.append(p)
    return cleaned


class CmdKill(Command):
    """
    Attack one or more monsters.

    Usage:
      kill <target>
      kill <target1> and <target2>
      kill <target1>, <target2>
      ka <target>
      ka
    """

    key = "kill"
    aliases = ["ka", "attack", "k"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        text = self.args.strip()
        if _strip_article(text).lower() in ALL_KILL_WORDS:
            attackable = [m for m in _room_monsters(caller) if combat.is_attackable_mob(m)]
            if not attackable:
                caller.msg("There is nothing here to fight.")
                return
            if len(attackable) == 1:
                combat.start_combat(caller, attackable[0])
                return
            combat.start_multi_combat(caller, attackable, engage_all=True)
            return
        phrases = _split_kill_targets(text)
        if len(phrases) <= 1:
            target, err = _find_monster(caller, phrases[0] if phrases else "")
            if err:
                caller.msg(err)
                return
            if target is None:
                if text:
                    caller.msg("You see no %s here to fight." % text)
                else:
                    caller.msg("There is nothing here to fight.")
                return
            combat.start_combat(caller, target)
            return

        pool = _room_monsters(caller)
        try:
            from world import hell_overhaul
            if caller.location:
                for o in caller.location.contents:
                    if o not in pool and hell_overhaul.is_city_guard(o):
                        pool.append(hell_overhaul.make_guard_fightable(o))
        except Exception:
            pass
        remaining = list(pool)
        targets = []
        missing = []
        for phrase in phrases:
            obj, err, _q = resolve(caller, phrase, remaining)
            if obj is None:
                missing.append(phrase)
            else:
                targets.append(obj)
                remaining = [m for m in remaining if m != obj]
        if not targets:
            caller.msg("You see no %s here to fight." % ", ".join(missing))
            return
        if missing:
            caller.msg("You see no %s here to fight." % ", ".join(missing))
        combat.start_multi_combat(caller, targets)


class CmdConsider(Command):
    """
    Judge how strong a monster is compared with you.

    Usage:
      consider <target>
      con <target>
    """

    key = "consider"
    aliases = ["con"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        text = self.args.strip()
        target, err = _find_monster(caller, text)
        if err:
            caller.msg(err)
            return
        if target is None:
            caller.msg("Consider what?" if not text else "You see no %s here." % text)
            return
        caller.msg(combat.consider_text(caller, target))


class CmdExp(Command):
    """
    Show your character level, experience, and guild progress (<= 36 cols).

    Usage:
      exp
      xp
    """

    key = "exp"
    aliases = ["xp"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        combat.ensure_player_stats(caller)
        level = int(caller.db.level or 1)
        cur_xp = int(caller.db.xp or 0)
        need = combat.xp_to_next(level)
        shortfall = max(0, need - cur_xp)
        lines = [
            "Level: %d" % level,
            "XP: %d" % cur_xp,
        ]
        if shortfall == 0:
            lines.append("Next level: Ready to advance!")
        else:
            lines.append("Next level: %d (need %d)" % (need, shortfall))
        try:
            from world import prestige, guild_menu
            cls = prestige.char_class(caller) or "Adventurer"
            if cls.lower() != "adventurer":
                g_lvl = int(guild_menu.guild_level(caller) or 1)
                g_max = int(getattr(guild_menu, "MAX_GUILD_LEVEL", 20) or 20)
                if g_lvl >= g_max:
                    lines.append("Guild: %s %d/%d (max)" % (cls[:16], g_lvl, g_max))
                else:
                    g_need = int(guild_menu.guild_advance_cost(g_lvl + 1) or 0)
                    g_left = max(0, g_need - cur_xp)
                    lines.append("Guild: %s Lvl %d" % (cls[:18], g_lvl))
                    if g_left == 0:
                        lines.append("Next guild: Ready to advance!")
                    else:
                        lines.append("Next guild: need %d XP" % g_left)
            else:
                lines.append("Guild: None (Adventurer)")
        except Exception:
            pass
        caller.msg("\n".join(lines))


class CmdScore(Command):
    """
    Show your level, hit points, experience and kills.

    Usage:
      score
      sc
    """

    key = "score"
    aliases = ["sc"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        self.caller.msg(combat.score_text(self.caller))


class CmdShortStatus(Command):
    """
    Show a short status line.

    Usage:
      ss
    """

    key = "ss"
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        self.caller.msg(combat.short_status(self.caller))


class CmdFlee(Command):
    """
    Break off a fight and step away through a random exit.

    Usage:
      flee
    """

    key = "flee"
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        fighting = caller.ndb.combat_target is not None
        foe = caller.ndb.combat_target if fighting else None
        combat.stop_combat(caller)
        if foe is not None:
            try:
                from world import achievements

                achievements.on_flee(caller, foe)
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
        room = caller.location
        exits = [e for e in (room.exits if room else []) if e.destination is not None]
        if not fighting:
            caller.msg("You are not fighting anyone.")
        if not exits:
            if fighting:
                caller.msg("You break away from the fight, but there is nowhere to run.")
            return
        ex = random.choice(exits)
        if fighting:
            caller.msg("You flee %s!" % ex.key)
        caller.ndb.reddragon_brief = True
        try:
            ex.at_traverse(caller, ex.destination)
        finally:
            caller.ndb.reddragon_brief = False


def _onoff(word):
    word = (word or "").lower()
    if word in ("on", "yes", "1"):
        return True
    if word in ("off", "no", "0"):
        return False
    return None


class CmdCombat(Command):
    """
    Combat display settings.

    Usage:
      combat
      combat status
      combat silent on/off
      combat number on/off
      combat percent on/off
    """

    key = "combat"
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        s = combat.settings(caller)
        args = self.args.strip().lower().split()
        if args and args[0] != "status":
            name = args[0]
            if name not in ("silent", "number", "percent"):
                caller.msg("Usage: combat [status | silent on/off | number on/off | percent on/off]")
                return
            value = _onoff(args[1]) if len(args) > 1 else None
            if value is None:
                value = not s.get(name, False)
            s[name] = value
            caller.db.combat_settings = s
            caller.msg("Combat %s is now %s." % (name, "on" if value else "off"))
        caller.msg("Combat settings: silent %s, number %s, percent %s." % (
            "on" if s["silent"] else "off", "on" if s["number"] else "off", "on" if s["percent"] else "off"))


class CmdLoot(Command):
    """
    Take coins and loose loot from corpses in the room.

    Usage:
      loot
      loot all
      loot <corpse>
    """

    key = "loot"
    aliases = ["loot corpse"]
    locks = "cmd:all()"
    help_category = "Combat"

    def _loot_one_corpse(self, caller, obj):
        bronze = int(obj.db.bronze or 0)
        silver = int(obj.db.silver or 0)
        gold = int(obj.db.gold or 0)
        combat.ensure_player_stats(caller)
        caller.db.bronze = int(caller.db.bronze) + bronze
        try:
            from world.evennia_systems import add_silver
            add_silver(caller, silver)
        except Exception:
            caller.db.silver = int(caller.db.silver or 0) + silver
        if gold > 0:
            caller.db.gold = int(caller.db.gold or 0) + gold
        obj.db.looted = True
        return gold, silver, bronze

    def func(self):
        caller = self.caller
        room = caller.location
        if not room:
            caller.msg(random.choice(EMPTY_LOOT_LINES))
            return
        raw = self.args.strip()
        low = _strip_article(raw).lower()
        corpses = [o for o in room.contents if getattr(o.db, "is_corpse", False)]

        if not low or low in ("all", "everything", "corpses", "bodies"):
            unlooted = [c for c in corpses if not getattr(c.db, "looted", False)]
            loose_items = [
                o for o in list(room.contents)
                if o is not caller
                and not getattr(o.db, "is_corpse", False)
                and not combat.is_monster(o)
                and not getattr(o, "has_account", False)
                and (
                    getattr(o.db, "is_coin_pile", False)
                    or getattr(o.db, "loose_loot", False)
                    or getattr(o.db, "from_corpse", False)
                )
            ]
            if not unlooted and not loose_items:
                caller.msg(random.choice(EMPTY_LOOT_LINES))
                return
            tot_g = tot_s = tot_b = 0
            for c in unlooted:
                g, s, b = self._loot_one_corpse(caller, c)
                tot_g += g
                tot_s += s
                tot_b += b
            taken_names = []
            for item in loose_items:
                if getattr(item.db, "is_coin_pile", False):
                    g = int(item.db.gold or 0)
                    s = int(item.db.silver or 0)
                    b = int(item.db.bronze or 0)
                    combat.ensure_player_stats(caller)
                    caller.db.gold = int(caller.db.gold or 0) + g
                    caller.db.bronze = int(caller.db.bronze or 0) + b
                    try:
                        from world.evennia_systems import add_silver
                        add_silver(caller, s)
                    except Exception:
                        caller.db.silver = int(caller.db.silver or 0) + s
                    tot_g += g
                    tot_s += s
                    tot_b += b
                    item.delete()
                else:
                    if item.move_to(caller, quiet=True):
                        taken_names.append(item.key)
            parts = []
            if tot_g or tot_s or tot_b:
                if tot_g > 0:
                    parts.append("%d gold, %d silver and %d bronze coins" % (tot_g, tot_s, tot_b))
                else:
                    parts.append("%d silver and %d bronze coins" % (tot_s, tot_b))
            if taken_names:
                parts.append(", ".join(taken_names))
            src = (
                "the %s" % unlooted[0].key
                if len(unlooted) == 1
                else ("%d corpses" % len(unlooted) if unlooted else "the ground")
            )
            if parts:
                caller.msg("You loot %s from %s." % (" and ".join(parts), src))
            else:
                caller.msg("You search %s and find nothing of value." % src)
            return

        obj, err, q = resolve(caller, low, corpses)
        if obj is None and corpses and low in ("corpse", "body"):
            obj = corpses[0]
        if obj is None:
            caller.msg("You see no %s here." % raw)
            return
        if obj.db.looted:
            caller.msg("The %s has already been looted." % obj.key)
            return
        gold, silver, bronze = self._loot_one_corpse(caller, obj)
        if gold > 0:
            caller.msg("You loot %d gold, %d silver and %d bronze coins from the %s." % (gold, silver, bronze, obj.key))
        else:
            caller.msg("You loot %d silver and %d bronze coins from the %s." % (silver, bronze, obj.key))


def _is_builder(caller):
    if (caller.key or "").lower() == "builder":
        return True
    account = getattr(caller, "account", None)
    return bool(account and (account.username or "").lower() == "builder")


class CmdMonsterDebug(Command):
    """
    Builder tools for town monsters.

    Usage:
      monsterdebug status
      monsterdebug curve [monster id]
      monsterdebug respawn <slot id>
      monsterdebug delay <seconds> or default
      monsterdebug reset
    """

    key = "monsterdebug"
    locks = "cmd:perm(Builder)"
    help_category = "Combat"

    def func(self):
        from world import monsters

        caller = self.caller
        if not _is_builder(caller):
            caller.msg("Huh? (Type 'help' for help.)")
            return
        args = self.args.strip().split()
        action = args[0].lower() if args else "status"
        if action == "curve":
            mid, rows = monsters.scaling_table(args[1] if len(args) > 1 else None)
            lines = ["Scaling for %s (kill_count, level, max HP, damage, XP, power):" % mid]
            for r in rows:
                lines.append("  kills %3d  level %2d  hp %3d  dmg %d to %d  xp %3d  power %.3f" % (
                    r["kill_count"], r["level"], r["max_hp"], r["dmg_min"], r["dmg_max"], r["xp"], r["power"]))
            caller.msg("\n".join(lines))
            return
        if action == "respawn" and len(args) > 1:
            slot = args[1] if args[1].startswith("slot_") else "slot_" + args[1]
            mon = monsters.do_respawn(slot)
            caller.msg("Respawned %s: %s" % (slot, "none" if mon is None else "%s level %d in %s" % (
                mon.key, mon.db.level, mon.location.key if mon.location else "?")))
            return
        if action == "delay":
            if len(args) > 1 and args[1] != "default":
                monsters.set_respawn_delay(float(args[1]))
            else:
                monsters.set_respawn_delay(None)
            caller.msg("Respawn delay is now %s seconds." % monsters.respawn_delay())
            return
        if action == "reset":
            caller.msg("Reset: %s" % monsters.reset_all_monsters())
            return
        if action == "hurt":
            from world import combat
            combat.ensure_player_stats(caller)
            caller.db.hp = 1
            caller.msg("Test: your HP is now 1.")
            return
        if action == "collapse":
            from world import combat
            combat.ensure_player_stats(caller)
            caller.db.hp = 0
            combat.player_died(caller, None)
            return
        if action == "ensure":
            caller.msg("Ensure: %s" % monsters.ensure_slots())
            return
        lines = ["Respawn delay: %s s. Corpses: %d." % (monsters.respawn_delay(), len(monsters.corpses()))]
        for r in monsters.slot_report():
            lines.append("%s kills=%s alive=%s lvl=%s room=%s (%s) home=%s respawn_in=%s delay=%s last_dist=%s timer=%s" % (
                r["slot"], r["kill_count"], r["alive"], r["level"], r["room"], r["room_id"], r["home"],
                r["respawn_in"], r["scheduled_delay"], r["last_respawn_distance"], r["timer_active"]))
        caller.msg("\n".join(lines))


class CmdReportCrit(Command):
    """
    Show or hide the "You score a CRITICAL hit!" text.

    Usage:
      report crit on/off
      report
      critreport on/off

    Crits always show their damage number in bold bright white.
    Turning the text off only hides the extra sentence.
    """

    key = "report"
    aliases = ["critreport", "report crit"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        combat.ensure_player_stats(caller)
        words = [w for w in (self.args or "").strip().lower().split() if w != "crit"]
        if self.cmdstring.lower() == "report" and (self.args or "").strip() and "crit" not in (self.args or "").lower():
            caller.msg("Usage: report crit on/off")
            return
        current = caller.db.report_crit is not False
        if words:
            if words[0] in ("on", "yes", "1", "show"):
                current = True
            elif words[0] in ("off", "no", "0", "hide"):
                current = False
            else:
                caller.msg("Usage: report crit on/off")
                return
            caller.db.report_crit = current
        caller.msg("Critical hit text is %s. Crit damage numbers stay bold bright white." % ("on" if current else "off"))


def combat_commands():
    return [CmdKill(), CmdConsider(), CmdExp(), CmdScore(), CmdShortStatus(), CmdFlee(),
            CmdCombat(), CmdLoot(), CmdMonsterDebug(),
            CmdReportCrit()]
