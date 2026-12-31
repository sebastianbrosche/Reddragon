"""
Commands for Rogue/Assassin Shadow Eye, Room Search, and Shifting Secret Entrances (Wave F + G).
"""

from evennia.commands.command import Command
from world import secret_entrances


class CmdShadowEye(Command):
    """
    Train or inspect Shadow Eye to spot shifting secret entrances.

    Usage:
      shadoweye
      shadoweye train
    """

    key = "shadoweye"
    aliases = ["shadow_eye", "shadow eye"]
    locks = "cmd:all()"
    help_category = "Skills"

    def func(self):
        arg = (self.args or "").strip().lower()
        if arg == "train":
            ok, msg = secret_entrances.train_shadow_eye(self.caller)
            self.caller.msg(msg)
            return
        if secret_entrances.has_shadow_eye(self.caller):
            line = secret_entrances.shadow_eye_room_line(self.caller.location, self.caller)
            if line:
                self.caller.msg(line)
            else:
                self.caller.msg("Your Shadow Eye is active. No secret entrance is anchored in this room.")
        else:
            ok, reason = secret_entrances.can_train_shadow_eye(self.caller)
            if ok:
                self.caller.msg("You are eligible to train Shadow Eye. Type 'shadoweye train'.")
            else:
                self.caller.msg(reason)


class CmdSearchSecret(Command):
    """
    Search the room for full details, hidden seams, traps, or shifting secret entrances.

    Usage:
      search
      peer
    """

    key = "search"
    aliases = ["peer"]
    locks = "cmd:all()"
    help_category = "General"

    def func(self):
        caller = self.caller
        room = caller.location
        if not room:
            caller.msg("You are nowhere.")
            return
        from world import island_shops

        hidden_lines = island_shops.search_hidden(caller)
        from world import newbie_quests
        if newbie_quests.try_newbie_quest_search(caller):
            if hidden_lines:
                caller.msg("\n".join(hidden_lines))
            return
        from world import gossamer_swamp_quests
        if gossamer_swamp_quests.try_search(caller):
            if hidden_lines:
                caller.msg("\n".join(hidden_lines))
            return
        from typeclasses.rooms import full_room_desc
        lines = [full_room_desc(room, caller)]
        if secret_entrances.has_shadow_eye(caller):
            se_line = secret_entrances.shadow_eye_room_line(room, caller)
            if se_line:
                if se_line not in lines[0]:
                    lines.append(se_line)
            else:
                lines.append("You search the stonework carefully, but find no secret doorway here.")
        else:
            lines.append("You check the walls and floor carefully for anything out of place.")
        lines.extend(hidden_lines)
        caller.msg("\n".join(lines))


class CmdRevealEntrance(Command):
    """
    Expose a shifting secret entrance detected with Shadow Eye.

    Usage:
      reveal entrance
      open secret
    """

    key = "reveal entrance"
    aliases = ["open secret", "reveal secret", "reveal"]
    locks = "cmd:all()"
    help_category = "Skills"

    def func(self):
        ok, msg = secret_entrances.reveal_secret_entrance(self.caller)
        self.caller.msg(msg)


def secret_entrance_commands():
    return [CmdShadowEye(), CmdSearchSecret(), CmdRevealEntrance()]
