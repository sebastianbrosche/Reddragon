"""
Quest, conversation, fullness and reboot commands for HOLM.

  talk / greet / hail / ask <npc>   speak with someone (Maren Vale gives her quest)
  quest / quests                    show quest progress and reward status
  full / hunger / status            show whether you are full until the next reboot
  reboot / uptime                   show the last and next daily reboot
  @reboot now                       builders: run the daily world reboot now
"""

from evennia import Command

from commands.targeting import match_candidates, parse_query


def _people_here(caller):
    if not caller.location:
        return []
    return [o for o in caller.location.contents if o != caller and o.destination is None]


def _find_person(caller, text):
    text = (text or "").strip()
    if not text:
        return None
    q = parse_query(text)
    matches = match_candidates(_people_here(caller), q.text)
    return matches[0] if matches else None


class CmdTalk(Command):
    """
    Speak with someone.

    Usage:
      talk <person>
      greet <person>
      hail <person>
      ask <person> [quest|hint]

    Speaking with Maren Vale, Keeper of the Guild Hearth, in the
    Adventurers' Guild Entrance begins or continues her errand.
    """

    key = "talk"
    aliases = ["greet", "hail", "ask", "speak"]
    locks = "cmd:all()"
    help_category = "Quests"

    def func(self):
        from commands.emotes import try_emote
        from world.quests import is_quest_giver, talk_to_giver

        caller = self.caller
        verb = (self.cmdstring or "talk").lower()
        args = self.args.strip()
        if not args:
            if verb in ("greet", "hail", "talk") and try_emote(caller, verb):
                return
            caller.msg("%s to whom?" % verb.capitalize())
            return

        try:
            from world import sisong as _sis
            if _sis.wants_heal(args) and _sis.request_heal(caller):
                return
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        words = args.split()
        # drop a leading preposition: "talk to maren"
        if len(words) > 1 and words[0].lower() in ("to", "with", "at"):
            words = words[1:]
        from commands.gifts import handle_talk
        if handle_talk(caller, words, verb):
            return
        target = None
        topic = ""
        for split in range(len(words), 0, -1):
            cand = _find_person(caller, " ".join(words[:split]))
            if cand is not None:
                target = cand
                topic = " ".join(words[split:])
                break
        if target is not None and topic:
            from world import overcap_play as _oc_talk
            if _oc_talk.try_talk(caller, target, topic):
                return
        if target is not None:
            from world.guild_display import ZENA_LINES, is_zena

            if is_zena(target) and not is_quest_giver(target):
                caller.msg("\n".join(ZENA_LINES))
                return
        if target is not None:
            try:
                from world import lore_quest_engine

                if lore_quest_engine.safe(lore_quest_engine.on_talk, caller, target, topic):
                    return
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
        # Lore answers: ask <person> about <lore topic>. Lore quests get
        # the question first, so asking a giver about a quest topic starts it.
        try:
            from world import lore
            if lore.try_ask(caller, words, verb):
                return
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        if target is not None:
            try:
                from world import town_reputation

                if town_reputation.handle_talk(caller, target, topic, verb):
                    return
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
        if target is not None and (target.attributes.get("shop_kinds") or target.attributes.get("hidden_shop")
                                   or (target.tags.has("venue_orla", category="systems_id")
                                       and topic.lower() in ("rumor", "rumors", "rumour", "rumours", "news", "gossip", "secrets"))):
            from world import island_shops

            reply = island_shops.talk_reply(target, topic)
            if reply:
                caller.msg(reply)
                return
        if target is not None:
            from world.guild_menu import guild_master_guild

            if guild_master_guild(target):
                from world import guild_weapons

                guild_weapons.safe(caller, target)
        if target is not None and ("ferryman" in (target.key or "").lower()
                                   or "ferryman" in [a.lower() for a in target.aliases.all()]):
            try:
                from commands.v5_commands import try_ferryman_request

                if try_ferryman_request(caller, topic):
                    return
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
        if target is not None:
            try:
                from world import sisong

                if sisong.is_sisong(target):
                    reply = sisong.talk_reply(caller, topic=topic)
                    if reply:
                        caller.msg(reply)
                    return
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
            try:
                from world import onboarding_npcs

                if onboarding_npcs.try_talk(caller, target, topic):
                    return
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
            try:
                from world import overcap_play

                if overcap_play.try_talk(caller, target, topic):
                    return
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
        if target is not None:
            try:
                from world import gnosis as _gnosis_mod

                try_gnosis_talk = getattr(_gnosis_mod, "try_gnosis_talk", None)
                if try_gnosis_talk is not None and try_gnosis_talk(caller, target, topic):
                    return
                from world.newbie_quests import try_newbie_quest_talk
                if try_newbie_quest_talk(caller, target, topic):
                    return
                from world import gossamer_swamp_quests
                if gossamer_swamp_quests.try_talk(caller, target, topic):
                    return
                from world.farmland_quests import try_farmland_talk
                if try_farmland_talk(caller, target, topic):
                    return
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
        if target is not None and not is_quest_giver(target):
            try:
                from world.guild_menu import try_guild_master_talk

                if try_guild_master_talk(caller, target, topic):
                    return
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
        if target is not None:
            try:
                from world import jeweler

                if jeweler.is_jeweler(target):
                    reply = jeweler.jeweler_reply(caller, topic)
                    if reply:
                        caller.msg(reply)
                        return
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
        if target is not None and not is_quest_giver(target):
            try:
                from world.city_quests import handle_talk

                reply = handle_talk(caller, target, topic)
                if reply is None:
                    from world.playground import handle_playground_talk

                    reply = handle_playground_talk(caller, target, topic)
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
                reply = None
            if reply is not None:
                caller.msg(reply)
                if caller.location:
                    caller.location.msg_contents(
                        "%s speaks with %s." % (caller.key, target.key), exclude=[caller])
                return
        if target is not None and is_quest_giver(target):
            caller.msg(talk_to_giver(caller, topic))
            if caller.location:
                caller.location.msg_contents(
                    "%s speaks with %s." % (caller.key, target.key), exclude=[caller])
            return
        if verb == "ask":
            if target is None:
                caller.msg("You see no %s here." % " ".join(words))
            else:
                caller.msg("%s has nothing to tell you right now." % target.key)
            return
        # Talking to someone who is not here should say so plainly, not fall
        # through to a social emote such as "You talk maren."
        if target is None and verb in ("talk", "greet", "hail"):
            caller.msg("You do not see anyone by that name here.")
            return
        # Not the quest giver: behave like the usual social emote.
        if try_emote(caller, self.raw_string.strip()):
            return
        if target is not None:
            caller.msg("%s has nothing to tell you right now." % target.key)
            return
        caller.msg("You do not see anyone by that name here.")


class CmdQuests(Command):
    """
    Show your quests and progress.

    Usage:
      quests
      quest
      quest <name>
      journal
    """

    key = "quests"
    aliases = ["quest", "journal"]
    locks = "cmd:all()"
    help_category = "Quests"

    def func(self):
        from world.quests import quest_log

        args = (self.args or "").strip()
        if (self.cmdstring or "").lower() in ("journal", "lorejournal"):
            from world import lore_quest_engine

            self.caller.msg(lore_quest_engine.journal_text(self.caller))
            return
        if args and (self.cmdstring or "").lower() == "quest":
            from world import lore_quest_engine

            detail = lore_quest_engine.quest_detail(self.caller, args)
            if detail:
                self.caller.msg(detail)
                return
        text = quest_log(self.caller)
        try:
            from world import lore_quest_engine

            extra = lore_quest_engine.log_lines(self.caller)
            if extra:
                text = text + "\n" + "\n".join(extra)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        self.caller.msg(text)


class CmdFullness(Command):
    """
    Show whether you are full.

    Usage:
      full
      hunger
      status
    """

    key = "full"
    aliases = ["hunger", "status"]
    locks = "cmd:all()"
    help_category = "Quests"

    def func(self):
        from world.quests import fullness_line

        self.caller.msg(fullness_line(self.caller))


class CmdReboot(Command):
    """
    Show the daily reboot schedule.

    Usage:
      reboot
      uptime
      reboot now      (builders only) run the daily world reboot now
    """

    key = "reboot"
    aliases = []
    locks = "cmd:perm(Builder)"
    help_category = "Building"

    def func(self):
        from world.reboot import perform_reboot, reboot_status

        caller = self.caller
        arg = self.args.strip().lower()
        if arg == "now":
            if not caller.locks.check_lockstring(caller, "perm(Builder)"):
                caller.msg("Only builders may reboot the world on demand.")
                return
            stats = perform_reboot(reason="manual")
            caller.msg(reboot_report(stats))
            return
        caller.msg(reboot_status(caller))


class CmdAdminReboot(CmdReboot):
    """
    Run the daily world reboot now.

    Usage:
      @reboot now
      worldreboot
    """

    key = "@reboot"
    aliases = ["worldreboot"]
    locks = "cmd:perm(Builder)"
    help_category = "Building"

    def func(self):
        from world.reboot import perform_reboot, reboot_status

        arg = self.args.strip().lower()
        if (self.cmdstring or "").lower() == "worldreboot" or arg == "now":
            stats = perform_reboot(reason="manual")
            self.caller.msg(reboot_report(stats))
            return
        self.caller.msg(reboot_status(self.caller))


def reboot_report(stats):
    return (
        "World reboot %d complete (%s). Ground clutter removed: %d. Starter items cleared from "
        "the ground: %d, respawned: %d, now on the guild floor: %d. Valenholm NPCs respawned: %d of "
        "%d. Monster escalation reset: %d objects%s. Fullness cleared on %d characters."
        % (
            stats["reboot_count"], stats["reason"], stats["ground_clutter_removed"],
            stats["starter_items_cleared_from_ground"], stats["starter_items_respawned"],
            stats["starter_items_on_guild_floor"], stats["npcs_respawned"], stats["npcs_total"],
            stats["monster_tiers_reset"],
            (" via " + stats["monster_manager"]) if stats.get("monster_manager") else "",
            stats["fullness_cleared"],
        ) + ((" Sunken Cisterns reset: %d dungeon monsters removed, %d respawned, %d pieces of "
              "dungeon clutter cleared.") % (stats.get("dungeon_monsters_removed", 0),
                                             stats.get("dungeon_monsters_living", 0),
                                             stats.get("dungeon_clutter_removed", 0))
             if "dungeon_monsters_living" in stats else "")
    )


class CmdUptime(Command):
    """
    Inspect world uptime and the next scheduled Three-Moon reboot.

    Usage:
      uptime
    """

    key = "uptime"
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        from world.reboot import reboot_status

        self.caller.msg(reboot_status(self.caller))


def quest_commands():
    return [CmdTalk(), CmdQuests(), CmdFullness(), CmdUptime(), CmdReboot(), CmdAdminReboot()]
