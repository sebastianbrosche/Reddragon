"""
Player display and notification preferences for HOLM:
  color [on|off]     toggle ANSI colors (ON by default)
  ambient [on|off]   toggle room ambient messages (ON by default)
  width [32..120]    set screen column width (default 38 for mobile portrait)
  brief [on|off]     toggle brief room view (title, exits, items, mobs only)
"""

from evennia.commands.command import Command
from evennia.utils import ansi

from world.formatting import DEFAULT_WIDTH, MAX_WIDTH, MIN_WIDTH, screen_width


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


def brief_enabled(char):
    """Return True if the character toggled persistent brief room mode on."""
    if char is None:
        return False
    try:
        return bool(getattr(char.db, "brief_mode", False))
    except Exception:
        return False


def strip_ansi_markup(text):
    """Strip both Evennia |c markup codes and raw ANSI escape sequences."""
    if text is None:
        return text
    if not isinstance(text, str):
        return text
    # Protect literal resource separators from being parsed twice.
    import re

    protected, count = re.subn(
        r"(HP: \d+)\|\|(\d+ SP: \d+)\|\|(\d+ EP: \d+)\|\|(\d+)",
        lambda m: "/placeholder/".join(m.groups()),
        text,
    )
    if count:
        protected = protected.replace("/placeholder/", "")
        cleaned = ansi.parse_ansi(protected, strip_ansi=True)
        return ansi.strip_ansi(cleaned).replace("", "|")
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


class CmdWidth(Command):
    """
    Set your screen column width for tables and dividers.

    Usage:
      width
      width <32..120>

    Default is 38 columns for portrait mobile play. Use 'width 80' for desktop.
    """

    key = "width"
    aliases = ["cols", "columns", "screenwidth"]
    locks = "cmd:all()"
    help_category = "Preferences"

    def func(self):
        caller = self.caller
        arg = (self.args or "").strip()
        if not arg:
            cur = screen_width(caller)
            caller.msg(
                "Screen width: %d columns (default %d). Use |wwidth <32..120>|n to change."
                % (cur, DEFAULT_WIDTH)
            )
            return
        try:
            val = int(arg)
        except ValueError:
            caller.msg("Usage: width <32..120> (for example: width 38 or width 80).")
            return
        if val < MIN_WIDTH or val > MAX_WIDTH:
            caller.msg("Screen width must be between %d and %d columns." % (MIN_WIDTH, MAX_WIDTH))
            return
        caller.db.screen_width = val
        caller.msg("Screen width set to %d columns." % val)


class CmdBrief(Command):
    """
    Toggle brief room mode (title, exits, items, and mobs only).

    Usage:
      brief
      brief on
      brief off

    When brief is ON, 'look' omits room descriptions for fast scanning.
    Use 'examine room', 'search', or 'scan' anytime for full lore and clues.
    """

    key = "brief"
    aliases = ["briefmode"]
    locks = "cmd:all()"
    help_category = "Preferences"

    def func(self):
        caller = self.caller
        arg = (self.args or "").strip().lower()
        if not arg:
            new_state = not brief_enabled(caller)
            caller.db.brief_mode = new_state
            caller.msg("Brief room mode is now %s." % ("ON" if new_state else "OFF"))
            return
        if arg in ("on", "yes", "1", "true", "enable"):
            caller.db.brief_mode = True
            caller.msg("Brief room mode enabled.")
            return
        if arg in ("off", "no", "0", "false", "disable"):
            caller.db.brief_mode = False
            caller.msg("Brief room mode disabled.")
            return
        caller.msg("Usage: brief | brief on | brief off")


def preference_commands():
    return [CmdColor(), CmdAmbient(), CmdWidth(), CmdBrief()]
