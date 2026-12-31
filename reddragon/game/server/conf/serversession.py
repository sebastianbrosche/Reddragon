"""
ServerSession for HOLM.
"""

from evennia.server.serversession import ServerSession as BaseServerSession

from server.conf.autologin import (
    cancel_autologin,
    handle_prelogin_text,
    schedule_autologin,
    schedule_ephemeral_cleanup,
)


class ServerSession(BaseServerSession):
    """Session subclass handling pre-login name/N entry and ephemeral cleanup."""

    def at_sync(self):
        """Called on new connections and when sessions resync after a reload."""
        super().at_sync()
        if not self.logged_in:
            schedule_autologin(self)
        else:
            # Refresh the browser client's signed resume token (also after reloads).
            try:
                from server.conf.login_tokens import send_token

                send_token(self)
            except Exception:
                from evennia.utils import logger

                logger.log_trace()

    def at_disconnect(self, reason=None):
        """Cancel pending auto-login and purge unsaved ephemeral characters."""
        cancel_autologin(self)
        account = getattr(self, "account", None)
        super().at_disconnect(reason=reason)
        if account and getattr(account.db, "ephemeral", False):
            schedule_ephemeral_cleanup(account)

    def data_in(self, **kwargs):
        """Catch pre-login text so players can type a name or N."""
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
