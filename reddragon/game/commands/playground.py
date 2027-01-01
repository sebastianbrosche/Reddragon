"""
Combat playground commands for HOLM:
  save [name]       Save a temporary N-login character under a permanent name.
  advance [guild]   Spend experience with Achman (east) to level up, or at the
                    Hall of Guild Masters (southwest) to advance guild levels.
  join <guild>      Join one of the fifteen guilds once you reach Level 3.
"""

import re
from evennia import Command
from evennia.accounts.models import AccountDB
from evennia.objects.models import ObjectDB

from world import combat, prestige as P
from world import playground as PG

RESERVED_NAMES = {
    "n", "new", "guest", "login", "connect", "conn", "con", "co",
    "quit", "exit", "logout", "builder", "sebastian", "admin", "wizard",
    "help", "save", "achman",
}

NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{1,19}$")


class CmdSave(Command):
    """
    Save your character permanently.

    Usage:
      save
      save <name> <password>

    Characters created by typing N at login start with a temporary name and
    do not auto-save on disconnect. Type 'save <name> <password>' to claim a
    permanent name and choose a password, so you can log back in next time
    with that name and password.
    """

    key = "save"
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        account = caller.account
        is_ephemeral = bool(caller.db.ephemeral) or (
            bool(account) and bool(account.db.ephemeral)
        )
        arg = self.args.strip()

        if not is_ephemeral:
            caller.msg(
                "%s is already saved permanently. Next time you connect, type |w%s|n and then "
                "your password at the login screen. To change your password, type "
                "|wsetpassword <new password>|n."
                % (caller.key, account.username if account else caller.key)
            )
            return

        if not arg:
            caller.msg(
                "You are playing an unsaved temporary character (%s).\n"
                "If you disconnect without saving, this character will vanish.\n"
                "Pick a permanent name with: |wsave <name> <password>|n"
                % caller.key
            )
            return

        words = arg.split(None, 1)
        name = words[0]
        new_password = words[1].strip() if len(words) > 1 else ""
        if not new_password:
            caller.msg(
                "Please also choose a password, so only you can log back in as %s:\n"
                "  |wsave %s <password>|n\n"
                "Use at least 6 characters." % (name, name)
            )
            return
        from server.conf.autologin import password_problem

        problem = password_problem(new_password)
        if problem:
            caller.msg(problem)
            return
        if not NAME_RE.match(name):
            caller.msg(
                "Please choose a name between 2 and 20 characters, starting with a letter "
                "and using only letters, numbers, hyphens, or underscores."
            )
            return

        if name.lower() in RESERVED_NAMES:
            caller.msg("The name '%s' is reserved. Please pick another name." % name)
            return

        existing_acc = AccountDB.objects.filter(username__iexact=name).first()
        if existing_acc and (not account or existing_acc.id != account.id):
            caller.msg("The name '%s' is already taken. Please pick another name." % name)
            return

        existing_char = ObjectDB.objects.filter(
            db_key__iexact=name,
            db_typeclass_path__icontains="characters",
        ).first()
        if existing_char and existing_char.id != caller.id:
            caller.msg("A character named '%s' already exists. Please pick another name." % name)
            return

        if account:
            account.username = name
            account.set_password(new_password)
            account.save()
            account.db.ephemeral = False
            account.db.holm_password_chosen = True
        caller.key = name
        caller.save()
        caller.db.ephemeral = False

        caller.msg(
            "|gSaved!|n You are now |w%s|n. Your character is permanent and will no longer "
            "vanish on disconnect. Next time you connect, type |w%s|n and then your password "
            "at the login screen."
            % (name, name)
        )


class CmdAdvance(Command):
    """
    Spend earned experience to gain a character level with Achman (east of the
    Adventurers' Guild Entrance) or a guild level in your guild hall.

    Usage:
      advance
      advance guild
    """

    key = "advance"
    aliases = ["levelup", "level up"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        combat.ensure_player_stats(caller)
        P.ensure(caller)
        arg = self.args.strip().lower()

        from world import guild_menu as GM, traveler_guild

        if arg in ("travelers", "traveller", "travellers", "traveler", "traveler guild",
                   "travelers guild", "travellers guild", "travelers' guild"):
            caller.msg(traveler_guild.wrap(traveler_guild.advance_travelers(caller)))
            return

        hall_guild = guild_of_hall(caller.location)
        if hall_guild and arg in ("", "guild", "order", "rank", "class"):
            if hall_guild == traveler_guild.GUILD:
                caller.msg(traveler_guild.wrap(traveler_guild.advance_travelers(caller)))
                return
            if GM.is_freestanding(hall_guild):
                if GM.member_of(caller, hall_guild) and P.freestanding_guild(caller) == hall_guild:
                    caller.msg(traveler_guild.wrap(GM.advance_guild(caller, hall_guild)))
                    return
            elif GM.member_of(caller, hall_guild):
                self._advance_guild(caller, guild=hall_guild)
                return
            cur = P.char_class(caller)
            if cur and cur != "Adventurer":
                caller.msg(traveler_guild.wrap(
                    "You have not joined %s. Type join guild to join, or return to "
                    "your own guild hall (%s) and type advance." % (hall_guild, cur)))
                return
            caller.msg(traveler_guild.wrap(
                "You have not joined %s. Type join guild to join, then type advance "
                "here to raise your guild level." % hall_guild))
            return

        loc = caller.location
        if arg == "" and loc is not None:
            sub = loc.db.subguild_key
            from world import subguilds
            if sub and sub in [spec["guild"] for spec in subguilds.SUB_GUILDS]:
                cur = P.char_class(caller)
                if cur and cur != "Adventurer":
                    caller.msg(traveler_guild.wrap(
                        "This hall teaches %s. Return to your own guild hall (%s) "
                        "and type advance to raise your guild level." % (sub, cur)))
                else:
                    caller.msg(traveler_guild.wrap(
                        "This hall teaches %s. Join a guild first, then type advance "
                        "in that guild hall." % sub))
                return

        wants_guild = arg in ("guild", "order", "rank", "class") or (
            arg == "" and PG.is_in_guild_masters_hall(caller) and P.char_class(caller) != "Adventurer"
        )

        if wants_guild:
            self._advance_guild(caller)
        else:
            self._advance_level(caller)

    def _advance_level(self, caller):
        loc = caller.location
        is_hall = bool(guild_of_hall(loc))
        if not is_hall and loc is not None and PG.is_in_guild_masters_hall(caller):
            is_hall = (loc.key or "").lower() not in ("portal room", "hall of guild masters")
        if not is_hall and loc is not None:
            is_hall = loc.tags.has(category="sub_guild_hall")
        if is_hall:
            from world import traveler_guild
            caller.msg(traveler_guild.wrap("Type advance here to raise your guild level."))
            return
        if not PG.is_in_achman_room(caller):
            caller.msg(
                "Visit Achman the Judge, east of the Adventurers' Guild Entrance, to advance your level."
            )
            return

        level = int(caller.db.level or 1)
        xp = int(caller.db.xp or 0)
        need = combat.xp_to_next(level)
        if xp < need:
            caller.msg(
                'Achman checks his ledger: "You hold %d experience and need %d for Level %d (%d more to go). '
                'Head north onto Longship Row and slay more monsters."'
                % (xp, need, level + 1, need - xp)
            )
            return

        caller.db.xp = xp - need
        new_level = level + 1
        caller.db.level = new_level
        try:
            from server.conf import autologin as _al
            _al.record_ip_autologin_on_levelup(caller)
        except Exception:
            pass
        try:
            from world import plaques

            plaques.on_advance(caller)
        except Exception:
            pass
        try:
            from world import achievements

            achievements.on_level_up(caller, new_level)
        except Exception:
            pass
        old_max_hp = int(caller.db.max_hp or combat.BASE_MAX_HP)
        stat_gains = {}
        try:
            from world import races, stat_engine

            stat_gains = races.roll_level_up_stats(caller, points=3, apply=True)
            stat_engine.apply_canonical_pools(caller)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        hp_gain = max(0, int(caller.db.max_hp or old_max_hp) - old_max_hp)
        caller.db.hp = int(caller.db.max_hp)
        sp_line = ""
        try:
            from world import spells

            spells.restore_sp(caller)
            sp_line = " and %d SP" % int(caller.db.max_sp or 0)
        except Exception:
            pass

        from world import guild_menu as GM

        max_sp_val = int(caller.db.max_sp) if caller.db.max_sp is not None else None
        caller.msg(
            GM.format_advance_level(
                new_level, need, int(caller.db.xp), int(caller.db.max_hp), hp_gain, max_sp=max_sp_val,
                stat_gains=stat_gains,
            )
        )
        if new_level == PG.GUILD_LEVEL_GATE and P.char_class(caller) == "Adventurer":
            caller.msg(
                "|yYou have reached Level %d!|n You may now walk |wsouthwest|n from the "
                "Adventurers' Guild Entrance into the Hall of Guild Masters, inspect all "
                "seven base guilds with |wguilds|n, and swear your oath with |wjoin <guild>|n."
                % PG.GUILD_LEVEL_GATE
            )
        elif int(caller.db.xp) >= combat.xp_to_next(new_level):
            caller.msg(
                "You still have enough experience (%d / %d) to advance again! Type |wadvance|n."
                % (int(caller.db.xp), combat.xp_to_next(new_level))
            )

    def _advance_guild(self, caller, guild=None):
        from world import guild_menu as GM

        if not PG.is_in_guild_masters_hall(caller) and not GM.in_guild_halls(caller):
            caller.msg("Visit your Guild Hall to advance\nyour guild level.")
            return

        cur_guild = guild or P.char_class(caller)
        level = int(caller.db.level or 1)
        loc = caller.location
        if loc is not None and (loc.key or "") == "Travelers' Guild":
            from world import traveler_guild

            caller.msg(traveler_guild.wrap(traveler_guild.advance_travelers(caller)))
            return
        if cur_guild == "Adventurer":
            from world import traveler_guild

            if traveler_guild.is_member(caller):
                caller.msg(traveler_guild.wrap(traveler_guild.advance_travelers(caller)))
                return
            caller.msg("Join a guild first with: join guild")
            return

        stored = caller.db.main_guild_levels
        has_stored = stored is not None and hasattr(stored, "get") and cur_guild in stored
        if cur_guild != P.char_class(caller):
            gl = GM.guild_level_of(caller, cur_guild)
        else:
            gl = int(caller.db.guild_level or 1)
            if has_stored:
                gl = max(gl, int(stored.get(cur_guild, 1) or 1))
        if gl >= GM.max_level_for(cur_guild):
            caller.msg("Already at max Guild Level (%d)." % gl)
            return
        next_gl = gl + 1
        if level < next_gl:
            caller.msg(
                "Reach Character Level %d before\nadvancing to Guild Level %d."
                % (next_gl, next_gl)
            )
            return
        need = PG.guild_xp_to_next(gl)
        if cur_guild == "Wayfarer":
            from world.guild_lineup import WAYFARER_XP_MULT
            need = max(1, int(round(PG.guild_xp_to_next(min(gl, 19)) * WAYFARER_XP_MULT)))
        else:
            from world.guild_lineup import guild_cost_mult
            need = max(1, int(round(need * guild_cost_mult(caller, cur_guild, next_level=next_gl))))
        xp = int(caller.db.xp or 0)
        if xp < need:
            caller.msg(
                "Guild Level %d costs %d XP.\nYou have %d XP (need %d more)."
                % (next_gl, need, xp, need - xp)
            )
            return

        caller.db.xp = xp - need
        if cur_guild == P.char_class(caller):
            caller.db.guild_level = next_gl
        if has_stored or cur_guild != P.char_class(caller):
            levels = dict(stored or {})
            levels[cur_guild] = next_gl
            caller.db.main_guild_levels = levels
        try:
            from world import plaques

            plaques.on_advance(caller)
        except Exception:
            pass
        caller.db.max_hp = int(caller.db.max_hp or combat.BASE_MAX_HP) + 5
        caller.db.hp = int(caller.db.max_hp)
        if caller.db.max_sp is not None:
            caller.db.max_sp = int(caller.db.max_sp) + 8
            caller.db.sp = int(caller.db.max_sp)

        fresh = [ab for ab, lvl in GM.guild_abilities(cur_guild) if lvl == next_gl]
        if fresh:
            GM.mark_learned(caller, cur_guild, fresh)

        caller.msg(GM.format_advance_guild(cur_guild, next_gl, need, int(caller.db.xp), unlocked=fresh))
        try:
            from world import guild_reveal
            for line in guild_reveal.announce_unlocks(caller):
                caller.msg(line)
        except Exception:
            pass


class CmdJoinGuild(Command):
    """
    Show your current guild or swear an oath to one of the fifteen HOLM guilds.
    Requires Level 3 (advance with Achman east of the Adventurers' Guild Entrance)
    and must be spoken in the Hall of Guild Masters (southwest).

    Usage:
      join <guild>
      class
      class <guild>
    """

    key = "class"
    aliases = ["classes", "choose class", "join", "joinguild"]
    locks = "cmd:all()"
    help_category = "Character"

    def func(self):
        caller = self.caller
        combat.ensure_player_stats(caller)
        P.ensure(caller)
        current = P.char_class(caller)
        level = int(caller.db.level or 1)
        gl = int(caller.db.guild_level or 0)
        name = self.args.strip()
        if not name or name.lower() in ("guild", "this guild", "here", "order"):
            loc = caller.location
            hall_guild = getattr(loc.db, "guild_hall_for", None) if loc else None
            if not hall_guild and loc:
                for obj in loc.contents:
                    gmf = getattr(obj.db, "guild_master_for", None)
                    if gmf:
                        hall_guild = gmf
                        break
            if hall_guild:
                name = hall_guild
        try:
            from world import subguilds

            low = name.lower()
            sub = None
            if low in ("firemage", "fire mage"):
                sub = "Firemage"
            elif low in ("air mage", "airmage"):
                sub = "Air Mage"
            elif low in ("water mage", "watermage"):
                sub = "Water Mage"
            if sub:
                loc = caller.location
                if any(subguilds.sub_master_guild(o) == sub for o in (loc.contents if loc else [])):
                    caller.msg(subguilds.join_sub_guild(caller, sub))
                else:
                    caller.msg("The master of the %s is not here. Their hall lies through the portals in Ether, down from the Elemental Guild Hall." % sub)
                return
        except Exception:
            from evennia.utils import logger

            logger.log_trace()

        if not name:
            lines = [
                "You are %s (%s), Level %d%s%s." % (
                    current,
                    P.CLASSES[current]["order"],
                    level,
                    (", Guild Level %d" % gl) if current != "Adventurer" and gl else "",
                    (", " + P.prestige_label(caller)) if P.prestige_rank(caller) else "",
                ),
                "Quick starter aliases: warrior (Ironbound), mage (Arcane Evoker), rogue (Nightblade), cleric (Dawnweaver).",
                "Type |wguilds|n to view the guilds open to you, or |wguild <name>|n to inspect a tree.",
            ]
            if current == "Adventurer":
                if level < PG.GUILD_LEVEL_GATE:
                    lines.append(
                        "Reach Level %d with Achman (east of the Adventurers' Guild Entrance), then visit the Hall of Guild Masters (southwest) and type: |wjoin <guild>|n."
                        % PG.GUILD_LEVEL_GATE
                    )
                else:
                    lines.append(
                        "You are Level %d! Walk southwest to the Hall of Guild Masters and swear your oath with: |wjoin <guild>|n."
                        % level
                    )
            else:
                lines.append(
                    "Advance your guild rank at the Hall of Guild Masters (southwest) with |wadvance guild|n, or respec with |wreincarnate <guild>|n."
                )
            caller.msg("\n".join(lines))
            return

        try:
            from world import freestanding_guilds as FG

            if name and FG.resolve_freestanding_guild(name):
                from commands.prestige import _join_guild_action

                _join_guild_action(caller, name)
                return
        except Exception:
            from evennia.utils import logger

            logger.log_trace()

        target = P.find_class(name)
        if target is not None and target != "Adventurer":
            try:
                from world import guild_reveal
                refusal = guild_reveal.join_refusal(caller, target)
                if refusal:
                    caller.msg(refusal)
                    return
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
        if target is None or target == "Adventurer":
            caller.msg("There is no guild called '%s' that takes walk-ins. Type |wguilds|n to see the guilds open to you." % name)
            return
        if current == target:
            caller.msg(
                "You are already a member of %s (Guild Level %d). Type |wadvance guild|n here to rise in rank."
                % (target, max(1, gl))
            )
            return
        if current != "Adventurer":
            caller.msg(
                "You are already sworn to %s. To change guilds, respec with: |wreincarnate %s|n"
                % (current, target.lower())
            )
            return

        if level < PG.GUILD_LEVEL_GATE:
            caller.msg(
                "You must reach Level %d before joining %s (you are currently Level %d).\n"
                "Slay monsters north of the Adventurers' Guild Entrance, visit Achman to the east, "
                "and type |wadvance|n until you reach Level %d."
                % (PG.GUILD_LEVEL_GATE, target, level, PG.GUILD_LEVEL_GATE)
            )
            return

        if not PG.is_in_guild_masters_hall(caller):
            caller.msg(
                "Walk |wsouthwest|n from the Adventurers' Guild Entrance into the Hall of Guild Masters "
                "to swear your oath to %s."
                % target
            )
            return

        from world import guild_menu as GM

        caller.db.char_class = target
        caller.db.guild_level = 1
        try:
            from world import achievements

            achievements.on_join_guild(caller, target)
        except Exception:
            pass
        starters = [ab for ab, lvl in GM.guild_abilities(target) if lvl <= 1]
        GM.mark_learned(caller, target, starters)
        leg = P.legacy_summary(caller) if P.legacies(caller) else None
        caller.msg(
            GM.format_join_guild(
                target,
                P.CLASSES[target]["order"],
                P.CLASSES[target]["desc"],
                unlocked=starters,
                legacies_txt=leg,
            )
        )


def playground_commands():
    return [CmdSave(), CmdAdvance(), CmdJoinGuild()]


def guild_of_hall(loc):
    """Return the guild taught in this dedicated hall, excluding the shared Portal Room."""
    if loc is None:
        return None
    g = loc.db.guild_hall_for
    if g:
        return g
    if (loc.key or "") == "Travelers' Guild":
        from world import traveler_guild
        return traveler_guild.GUILD
    key = (loc.key or "").strip()
    if key.lower().endswith(" guild hall"):
        from world import guild_menu as GM
        g = GM.canonical_guild(key[:-len(" guild hall")])
        if g and g != "Adventurer":
            return g
    return None
