"""
Combat, experience and monster commands for HOLM.

  kill <target>, ka, attack   start fighting a monster
  consider <target>, con      judge how likely you are to beat a monster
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
    from world.dog_companion import is_companion
    mobs = [o for o in caller.location.contents if combat.is_monster(o) and not is_companion(o)]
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


def _find_monster(caller, text, consider=False):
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
    if not cleaned or cleaned.lower() in GENERIC_KILL_WORDS or (consider and cleaned.lower() == "npc"):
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


FRIENDLY_NPC_LINES = (
    "You can't attack {name}. They're a friendly NPC. Try talking to them instead.",
    "{name} is a friendly NPC. Your weapon stays where it is. Try |wask {short} help|n.",
    "No. {name} is a friendly NPC, not a target. Talking works better here.",
    "You raise your weapon at {name}, then remember they are a friendly NPC. Try talking.",
    "{name} is on your side. Friendly NPCs are not for killing. Try |wtalk {short}|n.",
    "Attacking {name} is not allowed. They are a friendly NPC. Ask them for help instead.",
    "{name} looks at you, unimpressed. Friendly NPC. Try |wask {short} help|n.",
    "You can't attack {name}. Friendly NPC. They might even have a job for you.",
    "The game declines your request to hit {name}. Friendly NPC. Try talking to them.",
    "{name} is a friendly NPC. Save the violence for things that bite back.",
    "That would be rude, and also impossible. {name} is a friendly NPC. Try |wtalk {short}|n.",
    "You can't attack {name}. They're a friendly NPC. Type |wask {short} help|n to hear them out.",
    "{name} is a friendly NPC. Your sword refuses to cooperate. Try talking instead.",
    "Friendly NPC detected: {name}. No attacking. Talking is the approved approach.",
    "{name} has done nothing to deserve this, and is a friendly NPC besides. Try |wtalk {short}|n.",
    "You can't attack {name}. Friendly NPCs give quests, not experience. Try |wask {short} help|n.",
    "Put that away. {name} is a friendly NPC. See what they have to say first.",
    "{name} is not a monster. They are a friendly NPC. Try |wtalk {short}|n.",
    "Attacking {name} would upset everyone, including the rules. Friendly NPC. Try talking.",
    "You can't attack {name}. They're a friendly NPC. Maybe they need help. Try |wask {short} help|n.",
    "{name} is a friendly NPC and stays that way. Talk to them instead of swinging at them.",
    "Nice try. {name} is a friendly NPC. Type |wtalk {short}|n to see what they want.",
)

_FRIENDLY_LINE_INDEX = [0]


def _is_friendly_npc(obj):
    """True for quest, shop, trainer, guide and other peaceful NPCs."""
    if obj is None:
        return False
    db = getattr(obj, "db", None)
    if db is None:
        return False
    if getattr(db, "newbie_quest_area", None) or getattr(db, "is_gnosis", False):
        return True
    flags = ("is_peaceful", "no_attack", "peaceful", "is_shopkeeper", "is_guildmaster",
             "is_trainer", "is_quest_npc", "city_guard", "is_guard")
    if any(getattr(db, flag, False) for flag in flags):
        # Players are never friendly NPCs
        if getattr(obj, "has_account", False):
            return False
        return True
    if combat.is_monster(obj) and not combat.is_attackable_mob(obj):
        return True
    return False


def _friendly_npc_match(caller, text):
    """Find a friendly NPC in the room matching the typed name."""
    if not caller.location:
        return None
    cleaned = _strip_article(text).lower()
    if not cleaned or cleaned in GENERIC_KILL_WORDS or cleaned in ALL_KILL_WORDS:
        return None
    pool = [
        o for o in caller.location.contents
        if o is not caller and _is_friendly_npc(o)
    ]
    if not pool:
        return None
    for o in pool:
        names = [str(o.key or "").lower()] + [a.lower() for a in o.aliases.all()]
        if cleaned in names:
            return o
    for o in pool:
        names = [str(o.key or "").lower()] + [a.lower() for a in o.aliases.all()]
        if any(n.startswith(cleaned) or cleaned in n.split() for n in names):
            return o
    return None


def friendly_npc_refusal(npc):
    """Pick the next deadpan refusal line for attacking a friendly NPC."""
    name = str(getattr(npc, "key", "") or "them")
    aliases = list(npc.aliases.all()) if hasattr(npc, "aliases") else []
    short = min(aliases, key=len) if aliases else name.lower()
    line = FRIENDLY_NPC_LINES[_FRIENDLY_LINE_INDEX[0] % len(FRIENDLY_NPC_LINES)]
    _FRIENDLY_LINE_INDEX[0] += 1
    return line.format(name=name, short=short)


class CmdKill(Command):
    """
    Attack one or more monsters.

    Usage:
      kill <target>
      kill <target1> and <target2>
      kill <target1>, <target2>
      ka <target>
      ka            (attack everything here)
    """

    key = "kill"
    aliases = ["ka", "attack", "k"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        text = self.args.strip()
        # Bare "ka" means kill all (Sebastian 29 Dec 2026).
        if not text and (getattr(self, "cmdstring", "") or "").strip().lower() == "ka":
            text = "all"
        if _strip_article(text).lower() in ALL_KILL_WORDS:
            attackable = [m for m in _room_monsters(caller) if combat.is_attackable_mob(m)]
            if not attackable:
                caller.msg("There is nothing here to fight.")
                return
            if len(attackable) == 1:
                combat.start_combat(caller, attackable[0])
                return
            combat.engage_foes(caller, attackable, announce=True)
            return
        confirmed_pet_kill = False
        if re.search(r"\s+confirm$", text, re.IGNORECASE):
            confirmed_pet_kill = True
            text = re.sub(r"\s+confirm$", "", text, flags=re.IGNORECASE).strip()
        phrases = _split_kill_targets(text)
        if len(phrases) <= 1:
            raw_phrase = phrases[0] if phrases else text
            # Check explicit targeting of a collared pet first so warning/confirm always fires.
            collared_target = None
            if raw_phrase and caller.location:
                from world import pet_bounty
                collared_pool = [
                    o for o in caller.location.contents
                    if pet_bounty.is_collared_pet(o) and int(getattr(o.db, "hp", 1) or 0) > 0
                ]
                if collared_pool:
                    c_obj, _c_err, _c_q = resolve(caller, _strip_article(raw_phrase), collared_pool)
                    if c_obj is not None:
                        collared_target = c_obj
            if collared_target is not None:
                from world import pet_bounty
                allowed, warn_msg = pet_bounty.check_kill_warning(caller, collared_target, confirmed=confirmed_pet_kill)
                if not allowed:
                    caller.msg(warn_msg)
                    return
                combat.start_combat(caller, collared_target, confirm_pet=True)
                return
            friendly = _friendly_npc_match(caller, raw_phrase)
            if friendly is not None:
                caller.msg(friendly_npc_refusal(friendly))
                return
            target, err = _find_monster(caller, raw_phrase)
            if target is not None and not combat.is_attackable_mob(target) and _is_friendly_npc(target):
                caller.msg(friendly_npc_refusal(target))
                return
            if err:
                caller.msg(err)
                return
            if target is None:
                if text:
                    caller.msg("You see no %s here to fight." % text)
                else:
                    caller.msg("There is nothing here to fight.")
                return
            combat.start_combat(caller, target, confirm_pet=confirmed_pet_kill)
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


def _consider_friendly(obj):
    """Peaceful NPCs, including city folk that are not in the monster pool."""
    if obj is None or not hasattr(obj, "db"):
        return False
    if getattr(obj, "has_account", False) or getattr(obj, "destination", None) is not None:
        return False
    if getattr(obj.db, "is_corpse", False):
        return False
    try:
        if obj.is_typeclass("typeclasses.cityfolk.CityNPC"):
            return True
    except Exception:
        pass
    if getattr(obj.db, "is_npc", False):
        return not (combat.is_monster(obj) and combat.is_attackable_mob(obj)
                    and not _is_friendly_npc(obj))
    return _is_friendly_npc(obj)


class CmdConsider(Command):
    """
    Judge how strong a monster is compared with you.

    Usage:
      consider <target>
      con <target>

    Consider monster or consider npc picks the weakest monster here.
    """

    key = "consider"
    aliases = ["con"]
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        from world.formatting import wrap_plain

        caller = self.caller
        text = self.args.strip()
        target, err = _find_monster(caller, text, consider=True)
        if err:
            caller.msg(err)
            return
        cleaned = _strip_article(text).lower()
        friendly = None
        if cleaned == "npc":
            if target is not None and not combat.is_attackable_mob(target):
                target = None
            if target is None and caller.location:
                friendly = next((o for o in caller.location.contents
                                 if o is not caller and _consider_friendly(o)), None)
        elif cleaned and cleaned not in GENERIC_KILL_WORDS and caller.location:
            pool = [o for o in caller.location.contents
                    if o is not caller and _consider_friendly(o)]
            exact = [o for o in pool if cleaned in
                     [str(o.key or "").lower()] + [str(a).lower() for a in o.aliases.all()]]
            if exact:
                friendly = exact[0]
            elif target is None and pool:
                friendly, _e, _q = resolve(caller, cleaned, pool)
        if friendly is None and target is not None and _consider_friendly(target):
            friendly = target
        if friendly is not None:
            name = str(friendly.key or "That").strip()
            name = name[:1].upper() + name[1:]
            caller.msg("\n".join(wrap_plain("%s is a friendly NPC, not a fight." % name, 38)))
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
        if fighting and combat.is_exhausted(caller):
            caller.msg("You are too exhausted to flee. " + combat.exhausted_hint(caller))
            return
        from world import room_lock, spell_chant

        room = caller.location
        exits = [e for e in (room.exits if room else []) if e.destination is not None]
        lock_state = room_lock.get_room_lock_state(room, caller)
        locked = bool(lock_state["locked"])

        chanting = spell_chant.pending(caller) is not None
        can_leave = bool(exits)
        if chanting and (fighting or can_leave or locked):
            spell_chant.cancel(caller, "flee")

        if not exits:
            if not locked:
                combat.stop_combat(caller)
            if fighting or locked:
                caller.msg("You try to break away, but there is nowhere to run.")
            else:
                caller.msg("You are not fighting anyone.")
            return

        if locked:
            res = room_lock.attempt_locked_flee(caller, room)
            if res["message"]:
                caller.msg(res["message"])
            if not res["escaped"]:
                return

        combat.stop_combat(caller)
        if foe is not None:
            try:
                from world import achievements

                achievements.on_flee(caller, foe)
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
        if not fighting and not locked:
            caller.msg("You are not fighting anyone.")
        ex = random.choice(exits)
        if fighting or locked:
            caller.msg("You flee %s!" % ex.key)
        caller.ndb.reddragon_brief = True
        caller.ndb._room_lock_flee_pass = True
        try:
            ex.at_traverse(caller, ex.destination)
        finally:
            caller.ndb._room_lock_flee_pass = False
            caller.ndb.reddragon_brief = False


def _onoff(word):
    word = (word or "").lower()
    if word in ("on", "yes", "1"):
        return True
    if word in ("off", "no", "0"):
        return False
    return None


COMBAT_HELP_TEXT = """USAGE: combat <arg>
combat blocks on|off: show A/D and
both fighters' conditions on your hits.
combat reporter on|off: show your HP,
SP, EP and each fighter's condition
after every round.
Also works with reporting, report,
status, hp or percentage.
Both are on by default.

Possible arguments are:
  'status'                    - Current settings.
  'percent'                   - How effective did the hit appear to be.
  'blocks'                    - A shows your condition and D your target's
                                condition on your own hits.
  'number'                    - Numerical indexing of hit strength. The larger
                                value, the harder the hit was.
  'reporter'                  - Report the conditions of you and your target.
  'silent on'                 - Toggle combat spam off.
  'silent off'                - Toggle combat spam on.
  'silent generic'            - Toggle most fighter spam.
  'silent start use'          - Toggle skill/spell start messages.
  'silent finish use'         - Toggle skill/spell finish messages.
  'silent words'              - Toggle spell words.
  'silent skill action'       - Toggle skill/spell action messages.
  'silent round'              - Toggle 'New Round' messages on and off.
  'silent generic other'      - Toggle most fighter spam from others.
  'silent start use other'    - Toggle skill/spell start messages from others.
  'silent finish use other'   - Toggle skill/spells finish messages from others.
  'silent words other'        - Toggle spell words from others.
  'silent skill action other' - Toggle skill/spell action messages from others.
  'attack'                    - Toggle whether or not you will melee with your target.
  'defend'                    - Toggle whether or not you will dodge your target.
  'tank'                      - Toggle whether or not you will tank for those behind you."""

_SIMPLE_COMBAT_TOGGLES = {
    "percent": ("percent", "Percent"),
    "blocks": ("blocks", "Blocks"),
    "number": ("number", "Number"),
    "attack": ("attack", "Attacking"),
    "defend": ("defend", "Defending"),
    "tank": ("tank", "Tanking"),
}

_SILENT_SUB_TOGGLES = {
    "generic": ("silent_generic", "Silent (generic)"),
    "start use": ("silent_start_use", "Silent (start use)"),
    "finish use": ("silent_finish_use", "Silent (finish use)"),
    "words": ("silent_words", "Silent (words)"),
    "skill action": ("silent_skill_action", "Silent (skill action)"),
    "round": ("silent_round", "Silent (round)"),
    "generic other": ("silent_generic_other", "Silent (generic other)"),
    "start use other": ("silent_start_use_other", "Silent (start use other)"),
    "finish use other": ("silent_finish_use_other", "Silent (finish use other)"),
    "words other": ("silent_words_other", "Silent (words other)"),
    "skill action other": ("silent_skill_action_other", "Silent (skill action other)"),
}


class CmdCombat(Command):
    """
    Canonical Islands of Myth combat display and stance settings.

    Usage:
      combat
      combat help
      combat status
      combat <reporter|report|reporting|status|hp|percentage> <on|off>
      combat <percent|blocks|number|reporter|attack|defend|tank> [on|off]
      combat silent <on|off|generic|start use|finish use|words|skill action|round> [other]
    """

    key = "combat"
    locks = "cmd:all()"
    help_category = "Combat"

    def func(self):
        caller = self.caller
        s = combat.settings(caller)
        raw = " ".join((self.args or "").strip().lower().split())
        report_words = ("reporter", "report", "reporting", "status", "hp", "percentage")
        rp = raw.split()
        if len(rp) == 2 and rp[0] in report_words and rp[1] in ("on", "off"):
            val = rp[1] == "on"
            s["report"] = s["reporter"] = val
            caller.db.combat_settings = s
            caller.msg("Combat reporter is now %s." % ("On" if val else "Off"))
            return
        if raw in ("reporter", "report", "reporting", "hp"):
            val = not s.get("report", True)
            s["report"] = s["reporter"] = val
            caller.db.combat_settings = s
            caller.msg("Combat reporter is now %s." % ("On" if val else "Off"))
            return
        if not raw or raw == "status":
            caller.msg(combat.format_combat_status(caller))
            return
        if raw in ("help", "?"):
            caller.msg(COMBAT_HELP_TEXT)
            return

        parts = raw.split()
        head = parts[0]

        if head in _SIMPLE_COMBAT_TOGGLES:
            key, label = _SIMPLE_COMBAT_TOGGLES[head]
            explicit = _onoff(parts[1]) if len(parts) > 1 else None
            val = (not s.get(key, False)) if explicit is None else explicit
            s[key] = val
            caller.db.combat_settings = s
            caller.msg("%s is now %s." % (label, "On" if val else "Off"))
            return

        if head == "silent":
            rest = " ".join(parts[1:]).strip()
            if not rest:
                val = not s.get("silent", False)
                s["silent"] = val
                s["silent_generic"] = val
                caller.db.combat_settings = s
                caller.msg("Silent (generic) is now %s." % ("On" if val else "Off"))
                return
            if rest in ("on", "off"):
                val = rest == "on"
                s["silent"] = val
                for k in combat.SILENT_SETTING_KEYS:
                    s[k] = val
                caller.db.combat_settings = s
                caller.msg("All combat silent filters are now %s." % ("On" if val else "Off"))
                return
            # Check optional trailing on/off after sub-flag name
            explicit = None
            sub_tokens = parts[1:]
            if sub_tokens and _onoff(sub_tokens[-1]) is not None:
                explicit = _onoff(sub_tokens[-1])
                sub_tokens = sub_tokens[:-1]
            sub_key = " ".join(sub_tokens)
            if sub_key in _SILENT_SUB_TOGGLES:
                key, label = _SILENT_SUB_TOGGLES[sub_key]
                val = (not s.get(key, False)) if explicit is None else explicit
                s[key] = val
                if key == "silent_generic":
                    s["silent"] = val
                caller.db.combat_settings = s
                caller.msg("%s is now %s." % (label, "On" if val else "Off"))
                return

        caller.msg("Unknown combat argument '%s'. Type 'combat help' for options." % raw)


def _group_names(names):
    """'a blob of slime jelly, a blob of slime jelly' becomes 'a blob of slime jelly x2'."""
    counts = []
    for n in names:
        for row in counts:
            if row[0] == n:
                row[1] += 1
                break
        else:
            counts.append([n, 1])
    return ", ".join(n if k == 1 else "%s x%d" % (n, k) for n, k in counts)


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
        # Body parts and loose items inside the corpse come along with the coins.
        for item in list(getattr(obj, "contents", []) or []):
            if item.move_to(caller, quiet=True):
                self._taken_items.append(item.key)
        mc = int(obj.db.moon_crystals or 0)
        bp = int(obj.db.brine_pearls or 0)
        if mc or bp:
            from world import newbie_economy as NE
            if mc:
                setattr(caller.db, NE.MOON_CRYSTAL, int(getattr(caller.db, NE.MOON_CRYSTAL, 0) or 0) + mc)
                self._taken_items.append("a Moon Crystal" if mc == 1 else "%d Moon Crystals" % mc)
            if bp:
                setattr(caller.db, NE.BRINE_PEARL, int(getattr(caller.db, NE.BRINE_PEARL, 0) or 0) + bp)
                self._taken_items.append("a brine pearl" if bp == 1 else "%d brine pearls" % bp)
            obj.db.moon_crystals = 0
            obj.db.brine_pearls = 0
        bronze = int(obj.db.bronze or 0)
        silver = int(obj.db.silver or 0)
        gold = int(obj.db.gold or 0)
        combat.ensure_player_stats(caller)
        # Gold-only economy: every coin on a corpse is gold.
        gold = gold + silver + bronze
        silver = bronze = 0
        if gold > 0:
            from world import shop_economy
            shop_economy.add_purse(caller, gold)
        obj.db.looted = True
        return gold, silver, bronze

    def func(self):
        caller = self.caller
        caller.ndb.loot_quips = []
        try:
            self._loot_func()
        finally:
            quips = caller.ndb.loot_quips or []
            caller.ndb.loot_quips = None
            if quips:
                caller.msg(quips[0])

    def _loot_func(self):
        caller = self.caller
        room = caller.location
        if not room:
            caller.msg(random.choice(EMPTY_LOOT_LINES))
            return
        raw = self.args.strip()
        low = _strip_article(raw).lower()
        corpses = [o for o in room.contents if getattr(o.db, "is_corpse", False)]
        self._taken_items = []

        if not low or low in ("all", "everything", "corpses", "bodies"):
            unlooted = [
                c for c in corpses
                if not getattr(c.db, "looted", False) or getattr(c, "contents", None)
            ]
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
            taken_names = list(self._taken_items)
            for item in loose_items:
                if getattr(item.db, "is_coin_pile", False):
                    g = int(item.db.gold or 0)
                    s = int(item.db.silver or 0)
                    b = int(item.db.bronze or 0)
                    combat.ensure_player_stats(caller)
                    from world import shop_economy
                    shop_economy.add_purse(caller, g + s + b)
                    g, s, b = g + s + b, 0, 0
                    tot_g += g
                    tot_s += s
                    tot_b += b
                    item.delete()
                else:
                    if item.move_to(caller, quiet=True):
                        taken_names.append(item.key)
            parts = []
            if tot_g or tot_s or tot_b:
                parts.append("%d gold" % (tot_g + tot_s + tot_b))
            if taken_names:
                parts.append(_group_names(taken_names))
            src = (
                "the %s" % unlooted[0].key
                if len(unlooted) == 1
                else ("%d corpses" % len(unlooted) if unlooted else ("the remains" if any(getattr(i.db, "from_corpse", False) for i in loose_items) else "the ground"))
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
        if obj.db.looted and not getattr(obj, "contents", None):
            caller.msg("The %s has already been looted." % obj.key)
            return
        gold, silver, bronze = self._loot_one_corpse(caller, obj)
        total = gold + silver + bronze
        taken = list(self._taken_items)
        if total > 0 and taken:
            caller.msg("You loot %d gold and %s from the %s." % (total, _group_names(taken), obj.key))
        elif total > 0:
            caller.msg("You loot %d gold from the %s." % (total, obj.key))
        elif taken:
            caller.msg("You loot %s from the %s." % (_group_names(taken), obj.key))
        else:
            caller.msg("You search the %s and find no gold." % obj.key)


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
