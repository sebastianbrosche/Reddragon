"""
Characters for HOLM.
"""

from evennia.contrib.game_systems.cooldowns import CooldownHandler
from evennia.contrib.rpg.buffs import BuffHandler
from evennia.objects.objects import DefaultCharacter
from evennia.utils import lazy_property
from evennia.utils.search import search_object_by_tag


OPPOSITE_DIR = {
    "north": "south",
    "south": "north",
    "east": "west",
    "west": "east",
    "northeast": "southwest",
    "southwest": "northeast",
    "northwest": "southeast",
    "southeast": "northwest",
    "up": "below",
    "down": "above",
    "in": "outside",
    "out": "inside",
}

NON_ARTICLE_DIRS = {"below", "above", "outside", "inside"}


def adventurer_guild_start():
    found = search_object_by_tag(key="adv_guild_entrance", category="iom_id")
    return found[0] if found else None


PLAYBOT_DISPLAY_NAMES = (
    "Bram", "Tilda", "Orin", "Mina", "Kael", "Sora", "Dax", "Wren",
    "Bryn", "Nora", "Corvo", "Lira", "Garrick", "Vesper", "Tamsin", "Ronan",
    "Halvar", "Edda", "Stellan", "Freja",
)


def is_playbot_name(name):
    low = str(name or "").strip().lower()
    return low.startswith("playbot_") or low.startswith("mapbot_")


def playbot_display_name(raw_key):
    """Map internal playbot_* / mapbot_* key to a real-sounding name with * prefix."""
    import hashlib
    h = int(hashlib.md5(str(raw_key or "").lower().encode("utf-8")).hexdigest(), 16)
    return "*" + PLAYBOT_DISPLAY_NAMES[h % len(PLAYBOT_DISPLAY_NAMES)]


class Character(DefaultCharacter):
    def get_display_name(self, looker=None, **kwargs):
        from world.player_homage import entry_for
        entry = entry_for(self)
        if entry:
            return entry[3]
        if is_playbot_name(self.key):
            return playbot_display_name(self.key)
        return super().get_display_name(looker=looker, **kwargs)
    def at_object_receive(self, moved_obj, source_location, **kwargs):
        """Gnosis nudges players who pick up several beast parts to sell them to Sisong."""
        if moved_obj is not None and getattr(self.db, "holm_party_id", None) is not None:
            if getattr(moved_obj.db, "party_boss_loot", None):
                from world import party_hints

                party_hints.safe(party_hints.on_collect, self, moved_obj)
        try:
            from world import gnosis_nudge

            gnosis_nudge.on_inventory_gain(self, moved_obj)
        except Exception:
            pass
        try:
            from world import lore_quest_engine

            lore_quest_engine.safe(lore_quest_engine.on_get, self, moved_obj)
        except Exception:
            pass

    def at_look(self, target, **kwargs):
        desc = super().at_look(target, **kwargs)
        from world.player_homage import NPCS, entry_for
        entry = entry_for(target) if target is not self and target is not self.location else None
        if entry and isinstance(desc, str) and entry[5] not in desc:
            desc = desc.rstrip() + "\n" + entry[5]
        try:
            from world import lore_quest_engine

            lore_quest_engine.safe(lore_quest_engine.on_examine, self, target)
        except Exception:
            pass
        return desc

    def at_say(self, message, *args, **kwargs):
        result = super().at_say(message, *args, **kwargs)
        try:
            from world import lore_quest_engine

            lore_quest_engine.safe(lore_quest_engine.on_say, self, message)
        except Exception:
            pass
        return result

    def at_object_creation(self):
        room = adventurer_guild_start()
        if room:
            # Evennia re-applies the location passed to create_object after this
            # hook (ObjectDB.at_first_save) by saving db_location directly. If we
            # moved the character here to a different room, that direct save
            # undoes the move and forces contents_cache.init() on every object
            # in the world (about 5 to 8 s of blocked reactor per new account).
            # Only place the character here when creation gave no location.
            created = getattr(self, "_createdict", None) or {}
            if not created.get("location") and self.location != room:
                self.location = room
            self.home = room
        self.aliases.add("me")
        self.aliases.add("self")
        try:
            from world.channels import subscribe_to_default_channels

            subscribe_to_default_channels(self)
        except Exception:
            pass

    def msg(self, text=None, from_obj=None, session=None, options=None, **kwargs):
        from world import combat_output
        if combat_output._capture is not None:
            if combat_output.capture(self, text, from_obj, session, options, **kwargs):
                return
        # A remote minion kill is reported later in one leash summary line.
        if getattr(self.ndb, "necro_remote_kill", False):
            return
        # Do not rewrite speech or other messages sent by another object.
        if from_obj is None or from_obj == self:
            from world.short_replies import shorten
            if isinstance(text, str):
                text = shorten(text)
            elif isinstance(text, tuple) and text and isinstance(text[0], str):
                meta = text[1] if len(text) > 1 else None
                kind = meta.get("type") if isinstance(meta, dict) else meta
                if kind in (None, "text"):
                    text = (shorten(text[0]),) + text[1:]
        try:
            from world.guild_display import rename_outgoing

            text = rename_outgoing(text)
        except Exception:
            pass
        try:
            from world.player_homage import rewrite_for_player
            text = rewrite_for_player(self, text)
        except Exception:
            pass
        try:
            from commands.preferences import color_enabled, strip_ansi_markup
            from world.formatting import apply_mud_green

            if not color_enabled(self):
                if isinstance(text, str):
                    text = strip_ansi_markup(text)
                elif isinstance(text, tuple) and len(text) >= 1 and isinstance(text[0], str):
                    text = (strip_ansi_markup(text[0]),) + text[1:]
                opts = dict(options) if isinstance(options, dict) else {}
                opts["nocolor"] = True
                options = opts
            else:
                if isinstance(text, str):
                    text = apply_mud_green(text)
                elif isinstance(text, tuple) and len(text) >= 1 and isinstance(text[0], str):
                    text = (apply_mud_green(text[0]),) + text[1:]
        except Exception:
            pass
        try:
            from world import live_log

            live_log.log_output(self, text)
        except Exception:
            pass
        return super().msg(text=text, from_obj=from_obj, session=session, options=options, **kwargs)

    def at_pre_channel_msg(self, message, channel, senders=None, **kwargs):
        prefix = channel.channel_prefix() if hasattr(channel, "channel_prefix") else ("[%s] " % channel.key)
        sender_str = ""
        if senders:
            names = [getattr(s, "key", str(s)) for s in senders]
            sender_str = "%s: " % ", ".join(names)
        return "%s%s%s" % (prefix, sender_str, message)

    def channel_msg(self, message, channel, senders=None, **kwargs):
        self.msg(text=(message, {"type": "channel", "channel": channel.key}))

    def at_post_channel_msg(self, message, channel, senders=None, **kwargs):
        pass

    @lazy_property
    def buffs(self) -> BuffHandler:
        return BuffHandler(self)

    @lazy_property
    def cooldowns(self) -> CooldownHandler:
        return CooldownHandler(self)

    def execute_cmd(self, raw_string="", session=None, **kwargs):
        if raw_string and isinstance(raw_string, str):
            try:
                if self.db.necro_minions:
                    from world import necro_upkeep

                    necro_upkeep.note_input(self, raw_string)
            except Exception:
                pass
        try:
            if raw_string and isinstance(raw_string, str):
                from world import live_log

                live_log.log_command(self, raw_string)
        except Exception:
            pass
        if raw_string and isinstance(raw_string, str) and not getattr(self.ndb, "_alias_depth", 0):
            try:
                from commands.aliases import expand_alias_chain

                chain = expand_alias_chain(self, raw_string)
            except Exception:
                chain = None
            if chain:
                self.ndb._alias_depth = 1
                try:
                    last_res = None
                    for expanded in chain:
                        last_res = super().execute_cmd(raw_string=expanded, session=session, **kwargs)
                    return last_res
                finally:
                    self.ndb._alias_depth = 0
        try:
            if isinstance(raw_string, str):
                from world import traveler_autowalk

                traveler_autowalk.note_manual_command(self, raw_string)
        except Exception:
            pass
        result = super().execute_cmd(raw_string=raw_string, session=session, **kwargs)
        try:
            from world import onboarding_hints

            onboarding_hints.note_command(self, raw_string, failed=bool(getattr(self.ndb, "cmd_failed", False)))
            self.ndb.cmd_failed = False
        except Exception:
            pass
        return result

    def announce_move_from(self, destination, msg=None, mapping=None, move_type="move", **kwargs):
        """Short classic MUD departure line: 'Kaelen leaves south.'"""
        if not self.location:
            return
        if msg:
            return super().announce_move_from(
                destination, msg=msg, mapping=mapping, move_type=move_type, **kwargs
            )
        location = self.location
        exit_obj = kwargs.get("exit_obj")
        if exit_obj is None:
            exits = [
                o for o in location.contents
                if o.location is location and o.destination is destination
            ]
            exit_obj = exits[0] if exits else None
        if exit_obj is not None and getattr(exit_obj.db, "hidden_shop", None):
            text = "|m%s|n slips out of sight." % self.key
        elif exit_obj is not None and exit_obj.key:
            text = "|m%s|n leaves %s." % (self.key, exit_obj.key)
        else:
            text = "|m%s|n leaves." % self.key
        location.msg_contents((text, {"type": move_type}), exclude=(self,), from_obj=self)

    def announce_move_to(self, source_location, msg=None, mapping=None, move_type="move", **kwargs):
        """Short classic MUD arrival line: 'Kaelen arrives from the north.' or 'Kaelen arrives.'"""
        if not source_location and self.location and self.location.has_account:
            return super().announce_move_to(
                source_location, msg=msg, mapping=mapping, move_type=move_type, **kwargs
            )
        if not self.location:
            return
        if msg:
            return super().announce_move_to(
                source_location, msg=msg, mapping=mapping, move_type=move_type, **kwargs
            )
        destination = self.location
        exit_obj = kwargs.get("exit_obj")
        dir_key = None
        if exit_obj is not None and exit_obj.key:
            dir_key = exit_obj.key.lower()
        elif source_location:
            exits = [
                o for o in source_location.contents
                if o.location is source_location and o.destination is destination
            ]
            if exits and exits[0].key:
                dir_key = exits[0].key.lower()
        opp = OPPOSITE_DIR.get(dir_key) if dir_key else None
        if opp:
            if opp in NON_ARTICLE_DIRS:
                text = "|m%s|n arrives from %s." % (self.key, opp)
            else:
                text = "|m%s|n arrives from the %s." % (self.key, opp)
        else:
            text = "|m%s|n arrives." % self.key
        destination.msg_contents((text, {"type": move_type}), exclude=(self,), from_obj=self)

    def at_pre_puppet(self, account, session=None, **kwargs):
        # Sebastian 29 Dec: a real login (back from logout) starts in the Adventurers Guild.
        self.ndb.fresh_login = self.location is None
        super().at_pre_puppet(account, session=session, **kwargs)

    def at_post_puppet(self, **kwargs):
        self.ndb.holm_seen_procs = []
        # Fresh Unchosen characters begin in the Hall of Races instead of Limbo.
        from world import combat_support
        combat_support.resume(self)
        try:
            from world import races as R

            R.ensure_race(self)
            if R.is_unchosen(self):
                hall = R.ensure_hall_of_races()
                if hall and (not self.location or self.location.key == "Limbo" or self.location == adventurer_guild_start()):
                    self.location = hall
                from world.character_creation import begin, in_hall
                if in_hall(self.location) and not self.db.character_creation_finished:
                    # Keep rewards working for legacy characters already playing elsewhere.
                    begin(self)
        except Exception:
            pass
        room = adventurer_guild_start()
        if room and self.location and self.location.key == "Limbo":
            self.location = room
            self.home = room
        try:
            from world import races as R2
            if room and self.ndb.fresh_login and not R2.is_unchosen(self) and self.location != room:
                self.location = room
        except Exception:
            pass
        self.ndb.fresh_login = False
        super().at_post_puppet(**kwargs)
        try:
            if self.db.necro_minions:
                from world import necro_upkeep

                necro_upkeep.on_login(self)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        _is_new_unchosen = False
        try:
            from world import races as _R_login
            _is_new_unchosen = _R_login.is_unchosen(self)
        except Exception:
            pass
        if not _is_new_unchosen:
            try:
                from world import newbie_rotation as nr
                nr.on_login(self)
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
        try:
            if self.db.v5_audio_prefs:
                from commands.v5_commands import audio_settings_payload

                session = kwargs.get("session")
                if session:
                    self.msg(audio_cue=audio_settings_payload(self), session=[session])
                else:
                    self.msg(audio_cue=audio_settings_payload(self))
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        from commands.autowalk import mark_visited

        mark_visited(self)
        if not _is_new_unchosen:
            try:
                from world import gifts
                gifts.on_login(self, notify=not kwargs.get("is_reload", False))
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
            try:
                from world import traveler_autowalk

                traveler_autowalk.note_hand_visit(self)
            except Exception:
                pass
            try:
                from world import pet_bounty

                pet_bounty.schedule_login_follow(self)
            except Exception:
                pass
        try:
            from world import player_stats

            player_stats.record_login(self)
        except Exception:
            pass
        try:
            from world.channels import subscribe_to_default_channels

            subscribe_to_default_channels(self)
        except Exception:
            pass
        try:
            from world import races as R

            R.ensure_race(self)
            if R.is_unchosen(self) and not getattr(self.ndb, "_race_prompt_shown", False):
                self.ndb._race_prompt_shown = True
                self.msg(R.format_race_creation_prompt(self))
        except Exception:
            pass

    def move_to(self, destination, quiet=False, move_type="move", **kwargs):
        if destination is not None:
            target_area = getattr(destination.db, "area_id", None)
            if target_area and getattr(self, "db_typeclass_path", "") == "typeclasses.characters.Character":
                from world import newbie_rotation as nr
                if nr.blocked_entry(self.location, destination):
                    self.msg(nr.CLOSED_MESSAGE)
                    return False
        if move_type == "traverse" and destination is not None:
            if not getattr(self.ndb, "_room_lock_flee_pass", False):
                try:
                    from world import room_lock

                    allowed, lock_msg = room_lock.can_walk_out(self, self.location)
                    if not allowed:
                        self.msg(lock_msg)
                        return False
                except Exception:
                    pass
            try:
                from world import consequences

                banned, ban_msg = consequences.check_premises_ban(self, destination)
                if banned:
                    self.msg(ban_msg)
                    return False
            except Exception:
                pass
        # Walking through an exit shows the brief room view (name, exits, contents).
        brief = move_type == "traverse"
        if brief:
            self.ndb.reddragon_brief = True
        track_party = brief and getattr(self.db, "holm_party_id", None) is not None
        waiting = []
        source = self.location
        if track_party:
            from world import party_social

            waiting = party_social.followers(self, source)
        try:
            moved = super().move_to(destination, quiet=quiet, move_type=move_type, **kwargs)
        finally:
            if brief:
                self.ndb.reddragon_brief = False
        if moved and track_party:
            party_social.after_walk(self, source, kwargs.get("exit_obj"), waiting)
        return moved

    def at_post_move(self, source_location, move_type="move", **kwargs):
        super().at_post_move(source_location, move_type=move_type, **kwargs)
        if getattr(self.db, "posture", None) in ("sitting", "resting", "meditating"):
            self.db.posture = "standing"
        from world import spell_chant

        if spell_chant.ACTIVE:
            spell_chant.on_move(self, source_location)
        from world.character_creation import on_move
        if not on_move(self, source_location):
            return
        try:
            if self.location and getattr(self.location.db, "is_still_room", False):
                from world import puzzles_kol
                puzzles_kol.begin_still_wait(self)
        except Exception:
            pass
        from commands.autowalk import mark_visited

        mark_visited(self)
        try:
            from world.score_sheet import record_room_explored

            record_room_explored(self)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        try:
            if self.db.necro_minions:
                from world import necro_upkeep

                necro_upkeep.capture_fight(self, source_location)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        try:
            from world.combat import disengage_if_left

            disengage_if_left(self, source_location)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        try:
            from world import corpse_ecosystem

            corpse_ecosystem.check_aggro_on_enter(self, self.location)
        except Exception:
            pass
        try:
            from world.quests import check_stop

            check_stop(self)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        # Pace room-entry extras: never dump greetings, tours, nudges and hints all at once.
        import time as _time
        _now = _time.time()
        _last_extra = float(getattr(self.ndb, "_room_extra_at", 0.0) or 0.0)
        _can_extra = (_now - _last_extra) >= 8.0
        _extra_sent = False

        try:
            from world import shop_tour

            if shop_tour.check_visit(self):
                _extra_sent = True
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        try:
            from world import onboarding_quests, onboarding_hints

            onboarding_quests.on_room_enter(self)
            if _can_extra and not _extra_sent:
                if onboarding_hints.on_enter(self):
                    _extra_sent = True
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        if _can_extra and not _extra_sent:
            try:
                from world import sisong

                if sisong.greet_on_enter(self, self.location):
                    _extra_sent = True
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
        if _can_extra and not _extra_sent:
            try:
                from world import gnosis_nudge

                if gnosis_nudge.maybe_nudge(self, reason="enter"):
                    _extra_sent = True
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
        if self.db.race == "Ettin" or self.db.race == "ettin":
            from world import ettin
            ettin.maybe_disagree(self)
        if self.db.lava_golem_id:
            from world import lava_golem
            try:
                lava_golem.on_move(self)
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
        try:
            from world.ecosystem import on_player_move

            on_player_move(self, source_location)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        try:
            from world import necromancer

            necromancer.follow(self, source_location)
        except Exception:
            pass
        # The dog follows after Sisong's greeting, so give the collar now.
        if not self.db.is_monster:
            try:
                from world.dog_collar import give_first_collar

                if not self.db.sisong_collar_given:
                    give_first_collar(self)
                elif _can_extra and not _extra_sent:
                    from world.dog_collar import nag_unnamed
                    if nag_unnamed(self):
                        _extra_sent = True
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
        try:
            from commands.wave3_commands import record_visit

            record_visit(self)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        try:
            from world import hell_overhaul

            hell_overhaul.on_enter_room(self, source_location)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        if _can_extra and not _extra_sent:
            try:
                from world import gnosis

                if gnosis.greet_on_shrine_arrival(self, self.location):
                    _extra_sent = True
            except Exception:
                pass
        if _can_extra and not _extra_sent:
            try:
                from world import newbie_quests

                if newbie_quests.greet_quest_npcs_on_enter(self, self.location):
                    _extra_sent = True
            except Exception:
                pass
        if _can_extra and not _extra_sent:
            try:
                if self.location and self.location.key == "Travelers' Guild":
                    from world import traveler_guild

                    if traveler_guild.greet_on_enter(self, source_location):
                        _extra_sent = True
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
        if _extra_sent:
            self.ndb._room_extra_at = _now
        try:
            from world import town_reputation

            town_reputation.on_enter(self, self.location)
        except Exception:
            pass
        from world import guild_weapons

        guild_weapons.safe(self)
        try:
            from world import tracking

            tracking.record_move(self, source_location, move_type=move_type,
                                 exit_obj=kwargs.get("exit_obj"))
        except Exception:
            pass

    def at_post_unpuppet(self, account, session=None, **kwargs):
        from commands.autowalk import stop_autopilot

        if not self.sessions.count():
            try:
                if self.db.necro_minions:
                    from world import necro_upkeep

                    necro_upkeep.on_logout(self)
            except Exception:
                from evennia.utils import logger

                logger.log_trace()
            stop_autopilot(self)
            try:
                from world import traveler_autowalk

                if traveler_autowalk.is_active(self):
                    traveler_autowalk.stop(self, "logout", tell=False)
            except Exception:
                pass
            try:
                from world import player_stats

                player_stats.record_logout(self)
            except Exception:
                pass
        super().at_post_unpuppet(account, session=session, **kwargs)

    def return_appearance(self, looker, **kwargs):
        text = super().return_appearance(looker, **kwargs)
        from commands.equipment import equipment_box

        return text + "\n\n" + equipment_box(self)


    def return_appearance(self, looker, **kwargs):
        base = super().return_appearance(looker, **kwargs)
        try:
            from world import weakspots
            line = weakspots.inspect_weakspot_line(self, looker)
            if line:
                base = "%s\n%s" % (base, line)
        except Exception:
            pass
        return base
