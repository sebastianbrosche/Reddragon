"""
Characters for HOLM.
"""

from evennia.objects.objects import DefaultCharacter
from evennia.utils.search import search_object_by_tag


def adventurer_guild_start():
    found = search_object_by_tag(key="adv_guild_entrance", category="iom_id")
    return found[0] if found else None


class Character(DefaultCharacter):
    def at_object_creation(self):
        room = adventurer_guild_start()
        if room:
            self.location = room
            self.home = room
        self.aliases.add("me")
        self.aliases.add("self")

    def at_post_puppet(self, **kwargs):
        # Character creation passes Limbo as the location, which overrides
        # at_object_creation. Move anyone still standing in Limbo into the
        # Adventurer Guild the first time they enter the game.
        room = adventurer_guild_start()
        if room and self.location and self.location.key == "Limbo":
            self.location = room
            self.home = room
        super().at_post_puppet(**kwargs)
        from commands.autowalk import mark_visited

        mark_visited(self)
        try:
            from world import player_stats

            player_stats.record_login(self)
        except Exception:
            pass
        try:
            from world import races as R

            R.ensure_race(self)
            if R.is_unchosen(self) and not getattr(self.ndb, "_race_prompt_shown", False):
                self.ndb._race_prompt_shown = True
                self.msg(R.format_race_creation_prompt())
        except Exception:
            pass

    def move_to(self, destination, quiet=False, move_type="move", **kwargs):
        # Walking through an exit shows the brief room view (name, exits, contents).
        brief = move_type == "traverse"
        if brief:
            self.ndb.reddragon_brief = True
        try:
            return super().move_to(destination, quiet=quiet, move_type=move_type, **kwargs)
        finally:
            if brief:
                self.ndb.reddragon_brief = False

    def at_post_move(self, source_location, move_type="move", **kwargs):
        super().at_post_move(source_location, move_type=move_type, **kwargs)
        from commands.autowalk import mark_visited

        mark_visited(self)
        try:
            from world.combat import disengage_if_left

            disengage_if_left(self, source_location)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        try:
            from world.quests import check_stop

            check_stop(self)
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

    def at_post_unpuppet(self, account, session=None, **kwargs):
        from commands.autowalk import stop_autopilot

        if not self.sessions.count():
            stop_autopilot(self)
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
