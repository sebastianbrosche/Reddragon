"""
Global chat channel for HOLM.

Usage:
  chat <message>
  ooc <message>
  gchat <message>
  chat off
  chat on
"""

from evennia.commands.command import Command
from commands.preferences import chat_enabled


def _online_characters():
    """Return all currently connected character objects."""
    from evennia.objects.models import ObjectDB

    recipients = []
    seen = set()
    try:
        from evennia.server.sessionhandler import SESSIONS

        for sess in SESSIONS.get_sessions():
            puppet = sess.get_puppet()
            if puppet and puppet.id not in seen:
                seen.add(puppet.id)
                recipients.append(puppet)
    except Exception:
        pass
    for obj in ObjectDB.objects.filter(db_account__isnull=False):
        try:
            if obj.id not in seen and obj.sessions.count():
                seen.add(obj.id)
                recipients.append(obj)
        except Exception:
            pass
    return recipients


class CmdChat(Command):
    """
    Send a message to the global chat channel shared by all online players.

    Usage:
      chat <message>
      ooc <message>
      gchat <message>
      chat off
      chat on
    """

    key = "chat"
    aliases = ["ooc", "gchat"]
    locks = "cmd:all()"
    help_category = "Communication"

    def func(self):
        caller = self.caller
        msg = (self.args or "").strip()
        if not msg:
            state = "ON" if chat_enabled(caller) else "OFF"
            caller.msg(
                "Global chat is currently %s. Usage: |wchat <message>|n, |wchat off|n, or |wchat on|n."
                % state
            )
            return
        low = msg.lower()
        if low == "off":
            caller.db.chat_enabled = False
            caller.msg("Global chat muted. Type |wchat on|n to rejoin.")
            return
        if low == "on":
            caller.db.chat_enabled = True
            caller.msg("|cGlobal chat enabled.|n")
            return
        if not chat_enabled(caller):
            caller.db.chat_enabled = True
        line = "|c[chat]|n |m%s|n: %s" % (caller.key, msg)
        recipients = _online_characters()
        sent_to_caller = False
        for char in recipients:
            if not chat_enabled(char):
                continue
            char.msg(line)
            if char == caller:
                sent_to_caller = True
        if not sent_to_caller:
            caller.msg(line)


def chat_commands():
    return [CmdChat()]
