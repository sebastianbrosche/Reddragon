"""
ServerSession

The serversession is the Server-side in-memory representation of a
user connecting to the game.  Evennia manages one Session per
connection to the game. So a user logged into the game with multiple
clients (if Evennia is configured to allow that) will have multiple
sessions tied to one Account object. All communication between Evennia
and the real-world user goes through the Session(s) associated with that user.

It should be noted that modifying the Session object is not usually
necessary except for the most custom and exotic designs - and even
then it might be enough to just add custom session-level commands to
the SessionCmdSet instead.

This module is not normally called. To tell Evennia to use the class
in this module instead of the default one, add the following to your
settings file:

    SERVER_SESSION_CLASS = "server.conf.serversession.ServerSession"

"""

from evennia.server.serversession import ServerSession as BaseServerSession

from server.conf.autologin import cancel_autologin, handle_prelogin_text, schedule_autologin


class ServerSession(BaseServerSession):
    """
    This class represents a player's session and is a template for
    individual protocols to communicate with Evennia.

    Each account gets one or more sessions assigned to them whenever they connect
    to the game server. All communication between game and account goes
    through their session(s).
    """

    def at_sync(self):
        """Called on new connections and when sessions resync after a reload."""
        super().at_sync()
        if not self.logged_in:
            schedule_autologin(self)

    def at_disconnect(self, reason=None):
        """Cancel a pending auto login when the client leaves."""
        cancel_autologin(self)
        super().at_disconnect(reason=reason)

    def data_in(self, **kwargs):
        """Catch pre-login text so a tester can choose the builder account."""
        if not self.logged_in and "text" in kwargs:
            raw = kwargs.get("text")
            line = ""
            if isinstance(raw, (list, tuple)) and raw:
                first = raw[0]
                if isinstance(first, (list, tuple)) and first:
                    line = first[0]
                else:
                    line = first
            elif isinstance(raw, str):
                line = raw
            if isinstance(line, bytes):
                line = line.decode("utf-8", "replace")
            if handle_prelogin_text(self, line if isinstance(line, str) else ""):
                return
        super().data_in(**kwargs)
