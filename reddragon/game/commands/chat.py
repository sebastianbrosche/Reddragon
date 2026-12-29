"""
Native Evennia DefaultChannel commands for HOLM.

Channels:
  holm <message>   | holm off   | holm on       (alias: home)  main channel, red
  public <message> | public off | public on     (alias: pub)   goes to chat
  newbie <message> | newbie off | newbie on     (alias: newb)
  sales <message>  | sales off  | sales on      (aliases: trade, tr)
  ooc <message>    | ooc off    | ooc on        (aliases: chat, gchat)
  plq <message>    | plq off    | plq on        (Plaque channel)
  channels                                      (list channels & status)
  channel ...                                   (Evennia native channel management)
"""

from evennia.commands.command import Command
from evennia.commands.default.comms import CmdChannel as EvenniaCmdChannel
from evennia.comms.models import ChannelDB

from commands.preferences import chat_enabled
from world import channels as ch_mod


class _BaseChannelSpeak(Command):
    channel_key = "Public"
    locks = "cmd:all()"
    help_category = "Communication"

    def func(self):
        caller = self.caller
        ch_mod.ensure_default_channels()
        chan = ch_mod.get_channel(self.channel_key)
        if chan is None:
            caller.msg("Channel %s is not available right now." % self.channel_key)
            return
        if not chan.has_connection(caller):
            chan.connect(caller)
        msg = (self.args or "").strip()
        if self.channel_key == "Trade" and msg.lower() not in ("off", "mute", "on", "unmute"):
            try:
                from world import newbie_quests
                if newbie_quests.try_newbie_quest_action(caller, "trade", msg):
                    return
            except Exception:
                pass
        if not msg and self.channel_key == "Newbie":
            from world import onboarding_quests

            caller.msg(onboarding_quests.checklist_text(caller))
            muted = ch_mod.is_muted(chan, caller)
            caller.msg("[%s] channel is %s. Usage: newbie <message>, newbie off, newbie on."
                       % (chan.key, "OFF (muted)" if muted else "ON"))
            return
        if not msg:
            muted = ch_mod.is_muted(chan, caller)
            if self.channel_key == "OOC" and not chat_enabled(caller):
                muted = True
            state = "OFF (muted)" if muted else "ON"
            caller.msg(
                "[%s] channel is currently %s. Usage: |w%s <message>|n, |w%s off|n, or |w%s on|n."
                % (chan.key, state, self.key, self.key, self.key)
            )
            return
        low = msg.lower()
        if low in ("off", "mute"):
            chan.mute(caller)
            if self.channel_key == "OOC":
                caller.db.chat_enabled = False
            caller.msg("[%s] channel muted. Type |w%s on|n to rejoin." % (chan.key, self.key))
            return
        if low in ("on", "unmute"):
            chan.unmute(caller)
            if self.channel_key == "OOC":
                caller.db.chat_enabled = True
            caller.msg("|c[%s] channel enabled.|n" % chan.key)
            return
        if self.channel_key == "Trade":
            try:
                from world import newbie_quests
                if newbie_quests.try_newbie_quest_action(caller, "trade", msg):
                    return
            except Exception:
                pass
        if self.channel_key == "OOC" and not chat_enabled(caller):
            caller.db.chat_enabled = True
        ch_mod.send_to_channel(chan, caller, msg)


class CmdHolm(_BaseChannelSpeak):
    """Send a message to the main holm channel (shown in red)."""

    key = "holm"
    aliases = ["home"]
    channel_key = "Public"


class CmdPublic(_BaseChannelSpeak):
    """Send a message to the chat channel (IOM: 'public' is an alias of chat)."""

    key = "public"
    aliases = ["pub"]
    channel_key = "OOC"


class CmdNewbie(_BaseChannelSpeak):
    """Send a message to the native Newbie channel or mute/unmute Gnosis tips."""

    key = "newbie"
    aliases = ["newb"]
    channel_key = "Newbie"


class CmdTrade(_BaseChannelSpeak):
    """Send a message to the native Trade channel."""

    key = "trade"
    aliases = ["tr", "sales"]
    channel_key = "Trade"
    priority = 20


class CmdChat(_BaseChannelSpeak):
    """Send a message to the native OOC / global chat channel."""

    key = "ooc"
    aliases = ["chat", "gchat"]
    channel_key = "OOC"


class CmdPlaqueChannel(_BaseChannelSpeak):
    """Send a message to the native Plaque channel."""

    key = "plaquechan"
    aliases = ["plq"]
    channel_key = "Plaque"


class CmdWizard(Command):
    """
    Send a private message to Builder on the wizard channel.

    Usage:
      wizard <message>
      wiz <message>
    """

    key = "wizard"
    aliases = ["wiz"]
    locks = "cmd:false()"
    help_category = "Communication"
    priority = 20
    account_caller = False
    arg_regex = r"\s|$"

    def access(self, srcobj, access_type="cmd", default=False, session=None):
        from world.wizard_channel import get_wizard_channel

        chan = get_wizard_channel()
        if chan is None:
            return False
        return bool(chan.access(srcobj, "listen" if access_type == "view" else "send"))

    def func(self):
        from world import wizard_channel as wiz

        caller = self.caller
        chan = wiz.get_wizard_channel() or wiz.ensure_wizard_channel()
        if not chan.access(caller, "send"):
            from commands.nomatch import UNKNOWN_MSG

            caller.msg(UNKNOWN_MSG)
            return
        # Keep the player's text as typed, removing only surrounding whitespace.
        raw = getattr(self, "raw_string", None)
        text = (self.args or "").strip()
        if isinstance(raw, str):
            parts = raw.strip().split(None, 1)
            if parts and parts[0].lstrip("@").lower() in ("wizard", "wiz"):
                text = parts[1].strip() if len(parts) > 1 else ""
        if not text:
            caller.msg("Usage: wizard <message>, or wiz <message>.")
            return
        wiz.sync_subscriptions(chan)
        target = wiz.subscriber(caller)
        for sub in (caller, target):
            if sub is not None and sub in chan.mutelist:
                chan.unmute(sub)
        chan.msg(text, wizard_sender=caller)


class CmdChannels(Command):
    """
    List all native Evennia channels and your listening status.

    Usage:
      channels
    """

    key = "channels"
    aliases = ["chanlist"]
    locks = "cmd:all()"
    help_category = "Communication"

    def func(self):
        caller = self.caller
        ch_mod.ensure_default_channels()
        chans = list(ChannelDB.objects.all().order_by("db_key"))
        # Phone-first (Sebastian 29 Dec 20:20): one short line per channel.
        short = {"newbie": ("newbie", "Help and tips"), "ooc": ("chat", "Global chat"),
                 "plaque": ("plq", "Milestones"), "public": ("holm", "Public talk"),
                 "trade": ("trade", "Buy and sell"), "wizard": ("wiz", "Talk to Builder"),
                 "mudinfo": ("mudinfo", "Login log")}
        lines = ["|wChannels|n"]
        for chan in chans:
            if chan.key.lower() == "wizard" and not chan.access(caller, "listen"):
                continue
            connected = chan.has_connection(caller)
            muted = ch_mod.is_muted(chan, caller)
            status = "|gON |n" if (connected and not muted) else "OFF"
            word, desc = short.get(chan.key.lower(), (chan.key.lower(), (chan.db.desc or "")[:16]))
            lines.append(" %s  %-8s %s" % (status, word, desc))
        lines.append("")
        lines.append("Talk: |wnewbie hello|n")
        lines.append("Toggle: |wnewbie off|n or |wnewbie on|n")
        caller.msg("\n".join(lines))


class CmdHolmChannel(EvenniaCmdChannel):
    """Evennia native channel management command (channel/mute, channel/unmute, channel/list, etc.)."""

    key = "channel"
    aliases = ["chan"]
    locks = "cmd:all()"
    help_category = "Communication"

    def list_channels(self, *args, **kwargs):
        subscribed, available = super().list_channels(*args, **kwargs)
        visible = lambda chan: (
            chan.key.lower() != "wizard" or chan.access(self.caller, "listen")
        )
        return [c for c in subscribed if visible(c)], [c for c in available if visible(c)]


def chat_commands():
    return [
        CmdHolm(),
        CmdPublic(),
        CmdNewbie(),
        CmdTrade(),
        CmdChat(),
        CmdPlaqueChannel(),
        CmdWizard(),
        CmdChannels(),
        CmdHolmChannel(),
    ]


class CmdLast(Command):
    """
    Show recent messages from a channel.

    Usage:
      last <channel>    (e.g. last wizard)
    """

    key = "last"
    locks = "cmd:all()"
    help_category = "Communication"
    arg_regex = r"\s|$"

    HIDE = ("playbot_", "mapbot_", "builder-test")

    def func(self):
        import os, re
        from evennia.comms.models import ChannelDB

        name = (self.args or "").strip().lower() or "wizard"
        if name == "wiz":
            name = "wizard"
        chan = ChannelDB.objects.channel_search(name)
        if not chan:
            self.caller.msg("No channel called %s." % name)
            return
        chan = chan[0]
        if not chan.access(self.caller, "listen"):
            self.caller.msg("You are not on that channel.")
            return
        path = os.path.join("server", "logs", "channel_%s.log" % chan.key.lower())
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                lines = fh.read().splitlines()
        except OSError:
            lines = []
        rx = re.compile(r"^\d\d-\d\d-\d\d (\d\d:\d\d):\d\d \[-\] (.*)$")
        out = []
        for ln in lines:
            m = rx.match(ln)
            if not m:
                continue
            body = m.group(2)
            low = body.lower()
            if any(("|n" + h) in low[:20] or low.startswith(h) for h in self.HIDE):
                continue
            out.append("%s %s" % (m.group(1), body))
        out = out[-15:]
        if not out:
            self.caller.msg("Nothing said on %s yet." % chan.key)
            return
        self.caller.msg("Last %d on %s:\n" % (len(out), chan.key) + "\n".join(out))
