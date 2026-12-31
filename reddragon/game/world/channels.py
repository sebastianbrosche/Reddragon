"""
Native Evennia DefaultChannel setup and Gnosis 2-minute Newbie tip broadcaster.

Channels (native evennia.comms.comms.DefaultChannel / typeclasses.channels.Channel):
  - Public  (pub)
  - Newbie  (new, newb)  -- ON by default, receives Gnosis tips every 120 seconds
  - Trade   (tr)
  - OOC     (chat, gchat)
  - Plaque  (plq)
"""

from evennia.comms.models import ChannelDB
from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_channel, create_script
from evennia.utils.search import search_script

CHANNEL_SPECS = (
    {
        "key": "Public",
        "aliases": ("pub", "holm", "home"),
        "desc": "Main realm channel (holm). Public discussion across Valenholm.",
        "locks": "control:perm(Admin);listen:all();send:all()",
        "color": "|r",
        "display": "holm",
    },
    {
        "key": "Newbie",
        "aliases": ("new", "newb"),
        "desc": "Newbie help, questions, and rotating tips from Gnosis.",
        "locks": "control:perm(Admin);listen:all();send:all()",
        "color": "|c",
        "display": "newbie",
    },
    {
        "key": "Trade",
        "aliases": ("tr", "sales"),
        "desc": "Buying, selling, and bartering gear with other adventurers.",
        "locks": "control:perm(Admin);listen:all();send:all()",
        "color": "|g",
        "display": "sales",
    },
    {
        "key": "OOC",
        "aliases": ("chat", "gchat", "public"),
        "desc": "Out-of-character global chat.",
        "locks": "control:perm(Admin);listen:all();send:all()",
        "color": "|y",
        "display": "chat",
    },
    {
        "key": "Plaque",
        "aliases": ("plq",),
        "desc": "Realm plaque milestones and top adventurer announcements.",
        "locks": "control:perm(Admin);listen:all();send:all()",
        "color": "|Y",
        "display": "plaque",
    },
    {
        "key": "Crown",
        "aliases": ("crown", "realmnews"),
        "desc": "Ruler coronations, political acts, strikes, and realm crises.",
        "locks": "control:perm(Admin);listen:all();send:perm(Admin)",
        "color": "|y",
        "display": "crown",
    },
)

CHANNEL_COLORS = {spec["key"].lower(): spec["color"] for spec in CHANNEL_SPECS}
# Private party channels (party_<id>) use the same formatting.
CHANNEL_COLORS["party"] = "|m"

GNOSIS_TIP_SCRIPT_KEY = "gnosis_newbie_tip_broadcaster"

GNOSIS_NEWBIE_TIPS = (
    "Type warp to get back to the Adventurers' Guild.",
    "Before a fight, type consider <monster> to see how dangerous it is. Confidence is cheaper beforehand.",
    "After a kill, type loot to collect coins and corpse loot. The gold will not follow you home.",
    "Sell beast parts to my sister Sisong in the Newbie Guild: type warp, go southeast, then sell all.",
    "Want to loot without thinking? Type autoloot on. Thinking remains recommended during combat.",
    "Need easy hunting? From warp, go southeast and east to my shrine, then type list areas.",
    "Enough experience to advance? Visit Achman east of the Adventurers' Guild and type advance.",
    "Buy a weapon with list and buy <item> in a shop, then type wield <weapon>.",
    "Armor protects you only while you wear it. Type wear <armor>, and check it with eq.",
    "Fight going badly? Type flee. A retreat is just a heroic story told from a safer room.",
    "Set wimpy <hp> to flee automatically when your health gets low.",
    "Hurt? Ask Sisong to heal you in the Newbie Guild, or drink from the Fountain of Healing north of my shrine.",
    "Loot a corpse, then type dig grave to bury it before it gets up and objects.",
    "Burying corpses is dull work. Type autodig on and let someone else hold the shovel. Actually, it is still you.",
    "Found a healing potion? Drink it when hurt, or type pour potion on dog to heal your companion.",
    "Type score to see your level, health, experience and money.",
    "Type inventory to see what you carry. If it smells of rat, start looking there.",
    "Type look <target> to examine a monster, item or person. Some of them would rather you did not.",
    "Lost? Type map to see your surroundings, or where <place> for directions.",
    "Type newbie to see your starter checklist, or newbie <message> to ask for help here.",
    "Type skills to check your skills. Practice improves them, as does hitting things that cannot hit back.",
    "Join a guild by going southwest from the Adventurers' Guild to the Portal Room.",
    "Returning to me from a hunting ground? Go to its entrance and type portal.",
    "Up to level 25 you can ask me for a free healing potion: ask gnosis for potion at my shrine.",
    "Warp works through level 25. After that, buy a lodestone at the General Store and rub lodestone.",
    "Type help <topic> for command help. Yes, I know, reading is a heavy burden.",
    "To stop these tips, type newbie off. To return to wisdom, type newbie on.",
)

GNOSIS_TIP_INTERVAL = 600
GNOSIS_TIP_MAX_LEVEL = 25


def get_channel(name):
    """Fetch a native Evennia DefaultChannel by key or alias (case-insensitive)."""
    if not name:
        return None
    low = str(name).strip().lower()
    # Direct key match first (never let another channel's alias shadow a key,
    # e.g. the alias 'public' on the chat channel vs the key 'Public').
    for ch in ChannelDB.objects.all():
        if ch.key.lower() == low:
            return ch
    for spec in CHANNEL_SPECS:
        if spec["key"].lower() == low or low in [a.lower() for a in spec["aliases"]]:
            chan = ChannelDB.objects.get_channel(spec["key"])
            if chan is not None:
                return chan
    # Fallback search across all channels
    for ch in ChannelDB.objects.all():
        if ch.key.lower() == low:
            return ch
        if any(a.lower() == low for a in ch.aliases.all()):
            return ch
    return None


def ensure_default_channels():
    """Idempotently create or verify all 5 native HOLM DefaultChannel objects in DB."""
    channels = {}
    for spec in CHANNEL_SPECS:
        chan = None
        for ch in ChannelDB.objects.all():
            if ch.key.lower() == spec["key"].lower():
                chan = ch
                break
        if chan is None:
            chan = create_channel(
                key=spec["key"],
                aliases=list(spec["aliases"]),
                desc=spec["desc"],
                locks=spec["locks"],
                typeclass="typeclasses.channels.Channel",
            )
        else:
            existing_aliases = {a.lower() for a in chan.aliases.all()}
            for alias in spec["aliases"]:
                if alias.lower() not in existing_aliases:
                    chan.aliases.add(alias)
        if chan is not None and not chan.is_typeclass("typeclasses.channels.Channel", exact=True):
            try:
                chan.swap_typeclass("typeclasses.channels.Channel", clean_attributes=False)
            except Exception:
                pass
        channels[spec["key"]] = chan
    owned = {}
    for spec in CHANNEL_SPECS:
        owned[spec["key"].lower()] = spec["key"]
        for alias in spec["aliases"]:
            owned[alias.lower()] = spec["key"]
    for spec_key, chan in channels.items():
        if chan is None:
            continue
        for alias in list(chan.aliases.all()):
            owner = owned.get(alias.lower())
            if owner is not None and owner != spec_key:
                chan.aliases.remove(alias)
    return channels


def _canonical_subscriber(subscriber):
    """Always subscribe the Account when present so Character+Account never double-deliver."""
    if subscriber is None:
        return None
    acct = getattr(subscriber, "account", None)
    return acct if acct is not None else subscriber


def subscribe_to_default_channels(subscriber):
    """Auto-subscribe an Account (or lone subscriber) once to all 5 native channels.

    Disconnects any duplicate Character subscription when an Account is present so
    messages are never delivered twice.
    """
    if subscriber is None:
        return []
    channels = ensure_default_channels()
    target = _canonical_subscriber(subscriber)
    connected = []
    for key, chan in channels.items():
        if chan is None:
            continue
        try:
            if target is not subscriber and chan.has_connection(subscriber):
                chan.disconnect(subscriber)
        except Exception:
            pass
        try:
            if not chan.has_connection(target):
                chan.connect(target)
        except Exception:
            pass
        connected.append(chan)
    try:
        from world.wizard_channel import subscribe

        subscribe(target)
    except Exception:
        pass
    try:
        from world import death_channel

        death_channel.subscribe(target, death_channel.get_death_channel() or death_channel.ensure_death_channel())
    except Exception:
        pass
    return connected


def is_muted(chan, subscriber):
    """Return True if subscriber (or their account) has muted this native channel."""
    if chan is None or subscriber is None:
        return False
    try:
        mutelist = chan.mutelist
        if subscriber in mutelist:
            return True
        account = getattr(subscriber, "account", None)
        if account is not None and account in mutelist:
            return True
    except Exception:
        pass
    return False


CHANNEL_DISPLAY = {spec["key"].lower(): spec["display"] for spec in CHANNEL_SPECS}


def channel_display_name(chan):
    """IOM style lowercase channel label shown inside the brackets."""
    key = str(getattr(chan, "key", chan) or "").lower()
    if key.startswith("party_"):
        return "party"
    return CHANNEL_DISPLAY.get(key, key)


def colored_channel_tag(chan):
    """Return '[|<color><channel>|n]' with plain brackets and only the name colored."""
    key = str(getattr(chan, "key", chan) or "").lower()
    if key.startswith("party_"):
        key = "party"
    color = CHANNEL_COLORS.get(key, "|w")
    return "[%s%s|n]" % (color, channel_display_name(chan))


def format_channel_line(chan, sender_name, message):
    """IOM channel line: 'Sebbe [|cnewbie|n]: test'."""
    tag = colored_channel_tag(chan)
    if sender_name:
        return "%s %s: %s" % (sender_name, tag, message)
    return "%s %s" % (tag, message)


def send_to_channel(chan, caller, message):
    """Send a message through a native Evennia DefaultChannel."""
    if chan is None:
        return False
    sub = _canonical_subscriber(caller)
    if sub is not caller and chan.has_connection(caller):
        try:
            chan.disconnect(caller)
        except Exception:
            pass
    if not chan.has_connection(sub):
        chan.connect(sub)
    if is_muted(chan, sub):
        try:
            chan.unmute(sub)
        except Exception:
            pass
    # Deliver via native DefaultChannel.msg(). The full IOM line is built here
    # (sender first, then the colored channel tag) and the channel prefix hook
    # returns ''. Sent without senders, because the receiver hook prepends
    # 'Sender: ' whenever senders are given.
    line = format_channel_line(chan, getattr(caller, "key", str(caller)), message)
    chan.msg(line, online=False, iom_formatted=True)
    return True


def low_level_listeners(chan):
    """Online low-level players who can hear the Newbie channel."""
    from evennia.server.sessionhandler import SESSION_HANDLER
    from world.onboarding import is_player, level_of

    found = []
    for session in SESSION_HANDLER.get_sessions():
        char = session.get_puppet()
        if char is None or char in found or not is_player(char):
            continue
        if level_of(char) > GNOSIS_TIP_MAX_LEVEL or is_muted(chan, char):
            continue
        account = getattr(char, "account", None)
        if chan.has_connection(char) or (account is not None and chan.has_connection(account)):
            found.append(char)
    return found


def broadcast_gnosis_tip(index=None):
    """Broadcast one rotating Gnosis tip to the native Newbie DefaultChannel."""
    import time
    from world.formatting import wrap_plain

    newbie = ChannelDB.objects.filter(db_key__iexact="Newbie").first()
    if newbie is None:
        newbie = ensure_default_channels().get("Newbie")
    if newbie is None:
        return None
    if not low_level_listeners(newbie):
        return None
    from evennia.contrib.game_systems.cooldowns.cooldowns import CooldownHandler

    cooldown = CooldownHandler(newbie)
    if not cooldown.ready("gnosis_newbie_tip"):
        return None
    scripts = search_script(GNOSIS_TIP_SCRIPT_KEY)
    if index is None:
        if scripts:
            idx = int(scripts[0].db.tip_index or 0) % len(GNOSIS_NEWBIE_TIPS)
            scripts[0].db.tip_index = (idx + 1) % len(GNOSIS_NEWBIE_TIPS)
        else:
            idx = 0
    else:
        idx = int(index) % len(GNOSIS_NEWBIE_TIPS)
    tip = GNOSIS_NEWBIE_TIPS[idx]
    body = "Gnosis %s: %s" % (colored_channel_tag(newbie), tip)
    body = "\n".join(wrap_plain(body, 38))
    cooldown.add("gnosis_newbie_tip", GNOSIS_TIP_INTERVAL)
    newbie.db.gnosis_last_tip_at = time.time()
    newbie.msg(body, emit=True, iom_formatted=True)
    return tip


class GnosisTipBroadcaster(DefaultScript):
    """Native Evennia DefaultScript broadcasting rotating Gnosis tips every 2 minutes."""

    def at_script_creation(self):
        self.key = GNOSIS_TIP_SCRIPT_KEY
        self.desc = "Broadcasts a rotating newbie tip from Gnosis to the Newbie channel every 2 minutes."
        self.interval = GNOSIS_TIP_INTERVAL
        self.persistent = True
        self.start_delay = True
        if self.db.tip_index is None:
            self.db.tip_index = 0

    def at_repeat(self, **kwargs):
        broadcast_gnosis_tip()


def ensure_gnosis_tip_script():
    """Ensure the persistent 2-minute Gnosis Newbie tip broadcaster script exists and runs."""
    ensure_default_channels()
    existing = list(search_script(GNOSIS_TIP_SCRIPT_KEY))
    if existing:
        script = existing[0]
        for extra in existing[1:]:
            try:
                extra.stop()
                extra.delete()
            except Exception:
                pass
        if int(script.interval or 0) != GNOSIS_TIP_INTERVAL:
            script.interval = GNOSIS_TIP_INTERVAL
        if not script.is_active:
            script.start()
        return script
    script = create_script(
        GnosisTipBroadcaster,
        key=GNOSIS_TIP_SCRIPT_KEY,
        interval=GNOSIS_TIP_INTERVAL,
        persistent=True,
        autostart=True,
    )
    return script
