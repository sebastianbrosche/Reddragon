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
        "aliases": ("pub",),
        "desc": "Public realm discussion across Valenholm.",
        "locks": "control:perm(Admin);listen:all();send:all()",
        "color": "|c",
    },
    {
        "key": "Newbie",
        "aliases": ("new", "newb"),
        "desc": "Newbie help, questions, and rotating tips from Gnosis.",
        "locks": "control:perm(Admin);listen:all();send:all()",
        "color": "|g",
    },
    {
        "key": "Trade",
        "aliases": ("tr",),
        "desc": "Buying, selling, and bartering gear with other adventurers.",
        "locks": "control:perm(Admin);listen:all();send:all()",
        "color": "|y",
    },
    {
        "key": "OOC",
        "aliases": ("chat", "gchat"),
        "desc": "Out-of-character global chat.",
        "locks": "control:perm(Admin);listen:all();send:all()",
        "color": "|m",
    },
    {
        "key": "Plaque",
        "aliases": ("plq",),
        "desc": "Realm plaque milestones and top adventurer announcements.",
        "locks": "control:perm(Admin);listen:all();send:all()",
        "color": "|Y",
    },
)

CHANNEL_COLORS = {spec["key"].lower(): spec["color"] for spec in CHANNEL_SPECS}

GNOSIS_TIP_SCRIPT_KEY = "gnosis_newbie_tip_broadcaster"

GNOSIS_NEWBIE_TIPS = (
    "Type 'warp' anytime out of combat to snap straight back to the Adventurer Guild Entrance.",
    "Need starter hunting grounds? From warp go 'se' then 'e' to reach Gnosis's Shrine and 12 newbie zones.",
    "Low on health? Walk to the Central Square campfire and rest by the flames for cozy HP ticks.",
    "Type 'list' in any Valenholm shop to browse gear, 'buy <item>' to purchase, and 'sell <item>' to cash out loot.",
    "Ready to level up? Visit Achman at the Adventurer Guild Entrance and type 'advance' or 'ask achman'.",
    "Go 'sw' from the Adventurer Guild Entrance into the Portal Room to inspect and join the Alpha Guilds.",
    "Hungry or bruised after a fight? Type 'eat all' to devour corpses in the room for HP, EP, and SP.",
    "Feeling bold? Type 'kill all' to engage every monster in the room at once, or 'kill monster' for the weakest one.",
    "Type 'loot' or 'loot all' after a fight to grab coins from every corpse and loose pile in the room.",
    "Save typing on mobile with personal shortcuts: 'command k=kill monster' or 'command la=loot all'.",
    "Exploring Newbie Ocean? Visit Ahab's Shack by the pier for a Ring of Underwater Action before you dive.",
    "Got a question? Type 'newbie <message>' to ask on the [Newbie] channel anytime.",
    "Graduated past the basics? Mute these tips anytime with 'newbie off' or 'channel/mute Newbie'.",
    "Check how tough a foe is before swinging by typing 'consider <target>' (or 'con <target>').",
    "Fight going badly? Type 'flee' to break off combat and scramble out through a random exit.",
    "Grab everything loose on the ground in one stroke with 'get all' (or 'get all from <container>').",
    "Type 'score' or 'ss' for a quick read on your level, HP, XP, silver, gold, and race bonus.",
    "Type 'skills' to check your mastery percentages. Combat skills practice passively up to 50%.",
    "Past 50% mastery, spend XP at a trainer with 'train <skill>'. Past 75%, bring both XP and gold.",
    "Visit the Blacksmith or Apothecary and type 'recipes' then 'craft <recipe>' to make your own gear.",
    "Lost in the streets of Valenholm? Type 'map' to see your surroundings and nearby exits.",
    "Track your active tasks with 'quests' and check your unlocked realm bonuses with 'achievements'.",
    "Curious who leads the realm? Type 'plaque' to read the Hall of Adventurers standings.",
    "Type 'help <topic>' for plain-English guides on combat, guilds, crafting, and world commands.",
    "Equip new finds with 'wield <weapon>' and 'wear <armor>', and check your gear with 'eq'.",
    "Use 'public <msg>', 'trade <msg>', and 'ooc <msg>' to chat across Valenholm's native channels.",
    "Type 'channels' to see every realm channel and whether you are currently listening or muted.",
    "Set an automatic panic retreat with 'wimpy <hp>' so you bolt before taking a fatal blow.",
    "Want cleaner combat spam? Type 'report crit off' to hide extra critical-hit sentences while keeping bold numbers.",
    "Type 'look' (or 'l') to inspect the full room, or 'look <target>' to examine any monster or item.",
    "Watch your manners around guards and shopkeepers: kicking or slapping NPCs has real consequences.",
    "Leave corpses lying around too long and they may rise as aggressive zombies or ghouls. Eat or bury them!",
)


def get_channel(name):
    """Fetch a native Evennia DefaultChannel by key or alias (case-insensitive)."""
    if not name:
        return None
    low = str(name).strip().lower()
    # Direct key match first
    chan = ChannelDB.objects.get_channel(name)
    if chan is not None:
        return chan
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
        chan = ChannelDB.objects.get_channel(spec["key"])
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
        channels[spec["key"]] = chan
    return channels


def subscribe_to_default_channels(subscriber):
    """Auto-subscribe a Character (and its Account if present) to all 5 native channels.

    Keeps [Newbie] ON by default unless the subscriber explicitly muted it.
    """
    if subscriber is None:
        return []
    channels = ensure_default_channels()
    targets = [subscriber]
    connected = []
    for key, chan in channels.items():
        if chan is None:
            continue
        for tgt in targets:
            try:
                if not chan.has_connection(tgt):
                    chan.connect(tgt)
            except Exception:
                pass
        connected.append(chan)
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


def format_channel_line(chan, sender_name, message):
    color = CHANNEL_COLORS.get(chan.key.lower(), "|c")
    if sender_name:
        return "%s[%s]|n |w%s:|n %s" % (color, chan.key, sender_name, message)
    return "%s[%s]|n %s" % (color, chan.key, message)


def send_to_channel(chan, caller, message):
    """Send a message through a native Evennia DefaultChannel."""
    if chan is None:
        return False
    if not chan.has_connection(caller):
        chan.connect(caller)
    if is_muted(chan, caller):
        try:
            chan.unmute(caller)
        except Exception:
            pass
    # Deliver via native DefaultChannel.msg()
    chan.msg(message, senders=caller, online=False)
    return True


def broadcast_gnosis_tip(index=None):
    """Broadcast one rotating Gnosis tip to the native Newbie DefaultChannel."""
    channels = ensure_default_channels()
    newbie = channels.get("Newbie")
    if newbie is None:
        return None
    if index is None:
        scripts = search_script(GNOSIS_TIP_SCRIPT_KEY)
        if scripts:
            idx = int(scripts[0].db.tip_index or 0)
            scripts[0].db.tip_index = (idx + 1) % len(GNOSIS_NEWBIE_TIPS)
        else:
            idx = 0
    else:
        idx = int(index) % len(GNOSIS_NEWBIE_TIPS)
    tip = GNOSIS_NEWBIE_TIPS[idx]
    body = "|cGnosis says:|n %s" % tip
    newbie.msg(body, emit=True)
    return tip


class GnosisTipBroadcaster(DefaultScript):
    """Native Evennia DefaultScript broadcasting rotating Gnosis tips every 2 minutes."""

    def at_script_creation(self):
        self.key = GNOSIS_TIP_SCRIPT_KEY
        self.desc = "Broadcasts a rotating newbie tip from Gnosis to the Newbie channel every 2 minutes."
        self.interval = 120
        self.persistent = True
        self.start_delay = True
        if self.db.tip_index is None:
            self.db.tip_index = 0

    def at_repeat(self, **kwargs):
        idx = int(self.db.tip_index or 0) % len(GNOSIS_NEWBIE_TIPS)
        self.db.tip_index = (idx + 1) % len(GNOSIS_NEWBIE_TIPS)
        broadcast_gnosis_tip(index=idx)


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
        if int(script.interval or 0) != 120:
            script.interval = 120
        if not script.is_active:
            script.start()
        return script
    script = create_script(
        GnosisTipBroadcaster,
        key=GNOSIS_TIP_SCRIPT_KEY,
        interval=120,
        persistent=True,
        autostart=True,
    )
    return script
