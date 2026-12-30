"""
Native Evennia [Death] channel (Sebastian, 30 Dec 2026).

When someone dies, every player sees one red-tagged line on the native
Death channel, naming who or what killed them:

    |r[Death]|n playbot_nyx was slain by a cave goblin.
    |r[Death]|n playbot_milo was blown apart by an exploding box.

The channel is read-only for players (send:perm(Builder)); only the server
posts deaths. Everyone is subscribed automatically.
"""

import random

CHANNEL_KEY = "Death"
CHANNEL_ALIASES = ("deaths",)
CHANNEL_LOCKS = "control:perm(Admin);listen:all();send:perm(Builder);edit:perm(Builder);delete:perm(Admin)"
CHANNEL_DESC = "Read-only record of every adventurer who falls, and what felled them."
TAG = "|r[Death]|n"

# Deadpan death lines. {v} is the victim, {k} the killer, {c} the cause.
MONSTER_LINES = (
    "{v} was slain by {k}.",
    "{v} was cut down by {k}.",
    "{v} lost an argument with {k}.",
    "{v} was killed by {k}.",
    "{v} was sent to Hell by {k}.",
    "{v} discovered that {k} was not bluffing.",
    "{v} made a poor impression on {k}.",
    "{v} underestimated {k}. The correction was final.",
    "{v} ran out of clever ideas against {k}.",
    "{v} was introduced to the floor by {k}, permanently.",
    "{v} has left the conversation, courtesy of {k}.",
    "{v} was retired from the living by {k}.",
    "{v} picked a fight with {k} and lost it thoroughly.",
    "{v} fell to {k}. A moment of silence, please. Thank you.",
)

CAUSE_LINES = (
    "{v} was killed by {c}.",
    "{v} was undone by {c}.",
    "{v} was claimed by {c}.",
    "{v} lost a quiet disagreement with {c}.",
    "{v} met {c} and did not recover from the introduction.",
    "{v} was finished by {c}, with very little ceremony.",
    "{v} died thanks to {c}. Curiosity remains expensive.",
)

EXPLOSION_LINES = (
    "{v} was blown apart by {c}.",
    "{v} was scattered across the room by {c}.",
    "{v} opened {c} and regretted the curiosity.",
)

UNKNOWN_LINES = (
    "{v} died of misadventure.",
    "{v} has died, and declined to explain how.",
    "{v} departed this life without naming a culprit.",
    "{v} is dead. The details remain unhelpfully vague.",
    "{v} has fallen. Nobody is claiming responsibility.",
)

ALL_LINES = MONSTER_LINES + CAUSE_LINES + EXPLOSION_LINES + UNKNOWN_LINES

_EXPLOSION_WORDS = ("explod", "blast", "bomb")


def _escape(text):
    return str(text or "").replace("|", "||")


def _name_of(obj):
    if obj is None:
        return None
    if isinstance(obj, str):
        return obj.strip() or None
    name = None
    try:
        if hasattr(obj, "tier_name"):
            name = obj.tier_name()
    except Exception:
        name = None
    if not name:
        name = getattr(getattr(obj, "db", None), "short_name", None) or getattr(obj, "key", None)
    name = str(name or "").strip()
    return name or None


def _is_monster(obj):
    if obj is None or isinstance(obj, str):
        return False
    db = getattr(obj, "db", None)
    if db is not None and getattr(db, "is_monster", False):
        return True
    path = str(getattr(obj, "db_typeclass_path", "") or "")
    return path.endswith("monsters.Monster") or hasattr(obj, "tier_name")


def _is_player(obj):
    if obj is None or isinstance(obj, str):
        return False
    if getattr(obj, "has_account", False):
        return True
    path = str(getattr(obj, "db_typeclass_path", "") or "")
    return path.endswith("characters.Character")


def _with_article(name):
    low = name.lower()
    if low.startswith(("a ", "an ", "the ", "some ")):
        return name
    return ("an " if low[:1] in "aeiou" else "a ") + name


def format_death_line(victim, killer=None, cause=None, rng=None):
    """Build the full |r[Death]|n line for one death."""
    r = rng or random
    vname = _escape(getattr(victim, "key", victim) if not isinstance(victim, str) else victim)
    if cause is None and killer is not None and not isinstance(killer, str):
        try:
            cause = getattr(killer.db, "death_cause", None)
        except Exception:
            cause = None
    if cause is None and isinstance(killer, str):
        cause, killer = killer, None
    if cause is None and killer is not None and not _is_monster(killer) and not _is_player(killer):
        # A trap, box or hazard object: name it as the cause.
        cause, killer = killer, None

    if cause:
        cname = _escape(_name_of(cause))
        pool = CAUSE_LINES
        if any(w in cname.lower() for w in _EXPLOSION_WORDS):
            pool = CAUSE_LINES + EXPLOSION_LINES
        template = r.choice(pool)
        body = template.format(v=vname, c=cname)
    elif killer is not None and _name_of(killer):
        kname = _name_of(killer)
        proper = False
        try:
            proper = bool(killer.attributes.get("proper_name"))
        except Exception:
            proper = False
        if _is_monster(killer) and not proper:
            kname = _with_article(kname)
        template = r.choice(MONSTER_LINES)
        body = template.format(v=vname, k=_escape(kname))
    else:
        body = r.choice(UNKNOWN_LINES).format(v=vname)
    return "%s %s" % (TAG, body)


# ------------------------------------------------------------------ channel
def get_death_channel():
    from evennia.comms.models import ChannelDB

    for chan in ChannelDB.objects.filter(db_key__iexact=CHANNEL_KEY):
        return chan
    return None


def _subscriber(obj):
    if obj is None:
        return None
    account = getattr(obj, "account", None)
    return account if account is not None else obj


def subscribe(obj, chan=None):
    """Subscribe an account (or a lone character) to the Death channel."""
    chan = chan if chan is not None else get_death_channel()
    target = _subscriber(obj)
    if chan is None or target is None:
        return False
    try:
        if target is not obj and chan.has_connection(obj):
            chan.disconnect(obj)
        if not chan.has_connection(target):
            return bool(chan.connect(target))
        return True
    except Exception:
        return False


def ensure_death_channel():
    """Create or verify the native Death channel and subscribe active accounts."""
    from evennia.accounts.models import AccountDB
    from evennia.utils.create import create_channel

    chan = get_death_channel()
    if chan is None:
        chan = create_channel(
            key=CHANNEL_KEY,
            aliases=list(CHANNEL_ALIASES),
            desc=CHANNEL_DESC,
            locks=CHANNEL_LOCKS,
            typeclass="typeclasses.channels.Channel",
        )
    else:
        if not chan.is_typeclass("typeclasses.channels.Channel", exact=True):
            try:
                chan.swap_typeclass("typeclasses.channels.Channel", clean_attributes=False)
            except Exception:
                pass
        if chan.locks.get() != CHANNEL_LOCKS and chan.db_lock_storage != CHANNEL_LOCKS:
            chan.locks.clear()
            chan.locks.add(CHANNEL_LOCKS)
    for account in AccountDB.objects.filter(is_active=True):
        subscribe(account, chan)
    return chan


def _fallback_broadcast(line, victim):
    """Deliver straight to online characters when the channel has no listeners."""
    sent = 0
    try:
        from evennia.objects.models import ObjectDB

        for obj in ObjectDB.objects.filter(db_typeclass_path__endswith="characters.Character"):
            try:
                if obj.sessions.count():
                    obj.msg(line)
                    sent += 1
            except Exception:
                pass
    except Exception:
        pass
    if not sent and victim is not None and not isinstance(victim, str):
        try:
            victim.msg(line)
        except Exception:
            pass
    return line


def announce_player_death(victim, killer=None, cause=None, rng=None):
    """Post one death to the native Death channel. Returns the line sent."""
    if cause is None and victim is not None and not isinstance(victim, str):
        cause = getattr(getattr(victim, "ndb", None), "death_cause", None)
        if cause:
            try:
                victim.ndb.death_cause = None
            except Exception:
                pass
    line = format_death_line(victim, killer=killer, cause=cause, rng=rng)
    if killer is not None and _is_monster(killer) and victim is not None and not isinstance(victim, str):
        try:
            from world import nemesis
            nemesis.promote_nemesis(killer, victim)
        except Exception:
            pass
    try:
        chan = get_death_channel() or ensure_death_channel()
        listeners = [s for s in chan.subscriptions.all()] if chan is not None else []
        if chan is None or not listeners:
            if chan is not None:
                try:
                    chan.msg(line, senders=None, no_prefix=True)
                except Exception:
                    pass
            return _fallback_broadcast(line, victim)
        chan.msg(line, senders=None, bypass_mute=False, no_prefix=True)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return _fallback_broadcast(line, victim)
    return line
