"""
Player display and notification preferences for HOLM:
  color [on|off]     toggle ANSI colors (ON by default)
  ambient [on|off]   toggle room ambient messages (ON by default)
"""

from evennia.commands.command import Command
from evennia.utils import ansi


def color_enabled(char):
    """Return True unless the character explicitly disabled ANSI colors."""
    if char is None:
        return True
    try:
        return getattr(char.db, "color_enabled", True) is not False
    except Exception:
        return True


def ambient_enabled(char):
    """Return True unless the character explicitly disabled ambient messages."""
    if char is None:
        return True
    try:
        return getattr(char.db, "ambient_enabled", True) is not False
    except Exception:
        return True


def chat_enabled(char):
    """Return True unless the character explicitly muted global chat."""
    if char is None:
        return True
    try:
        return getattr(char.db, "chat_enabled", True) is not False
    except Exception:
        return True


def strip_ansi_markup(text):
    """Strip both Evennia |c markup codes and raw ANSI escape sequences."""
    if text is None:
        return text
    if not isinstance(text, str):
        return text
    cleaned = ansi.parse_ansi(text, strip_ansi=True)
    return ansi.strip_ansi(cleaned)


class CmdColor(Command):
    """
    Toggle ANSI colors on or off.

    Usage:
      color
      color on
      color off
      colour on | off

    Colors are ON by default for easy scanning on phone and desktop screens.
    """

    key = "color"
    aliases = ["colour", "ansi"]
    locks = "cmd:all()"
    help_category = "Preferences"

    def func(self):
        caller = self.caller
        arg = (self.args or "").strip().lower()
        if not arg:
            state = "ON" if color_enabled(caller) else "OFF"
            caller.msg(
                "ANSI colors are currently %s. Type |wcolor on|n or |wcolor off|n to change."
                % state
            )
            return
        if arg in ("on", "yes", "1", "true", "enable"):
            caller.db.color_enabled = True
            caller.msg("|gANSI colors enabled.|n")
            return
        if arg in ("off", "no", "0", "false", "disable"):
            caller.db.color_enabled = False
            caller.msg("ANSI colors disabled.")
            return
        caller.msg("Usage: color on | color off")


class CmdAmbient(Command):
    """
    Toggle room ambient environmental messages on or off.

    Usage:
      ambient
      ambient on
      ambient off

    Ambient cues are ON by default and highlight moon tides, ley surges,
    nearby roaming monsters, and city life.
    """

    key = "ambient"
    aliases = ["ambients"]
    locks = "cmd:all()"
    help_category = "Preferences"

    def func(self):
        caller = self.caller
        arg = (self.args or "").strip().lower()
        if not arg:
            state = "ON" if ambient_enabled(caller) else "OFF"
            caller.msg(
                "Ambient environmental messages are currently %s. Type |wambient on|n or |wambient off|n to change."
                % state
            )
            return
        if arg in ("on", "yes", "1", "true", "enable"):
            caller.db.ambient_enabled = True
            caller.msg("|gAmbient environmental messages enabled.|n")
            return
        if arg in ("off", "no", "0", "false", "disable"):
            caller.db.ambient_enabled = False
            caller.msg("Ambient environmental messages disabled.")
            return
        caller.msg("Usage: ambient on | ambient off")


def preference_commands():
    return [CmdColor(), CmdAmbient()]
