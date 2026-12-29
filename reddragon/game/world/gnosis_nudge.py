"""
Gnosis notices beast parts in a player's inventory and nudges them to sell
those parts to his sister Sisong in the Newbie Guild Entrance (29 Dec 2026).

Personal message to that player only, never a channel broadcast. Triggers:
  - when the player enters the Newbie Guild Entrance or Gnosis's Shrine
  - when the player picks up or loots a beast part (checked on inventory gain)
Only when the player carries 3 or more beast parts, at most once per 10
minutes per player, and never for players who muted the Newbie channel
(newbie off).
"""

import random
import time

MIN_PARTS = 3
COOLDOWN_SECONDS = 600
ATTR_LAST = "gnosis_part_nudge_at"

NUDGE_ROOMS = ("newbie guild entrance", "gnosis's shrine")

# 20+ deadpan, slightly pushy nudges with sibling pride.
# {count} is the number carried, {part} the plural part name.
NUDGES = (
    'Gnosis glances at your pack. "I see you got a lot of {part} there, {count} of them. You should talk to my sister Sisong and sell those. Those are worth a lot of gold."',
    'Gnosis says: "{count} {part}. My sister Sisong in the Newbie Guild pays real gold for those. Go. She is nicer than me. Slightly."',
    'Gnosis says: "You are carrying {count} {part} like a pack mule with no plan. Sisong, my sister, buys them in the Newbie Guild."',
    'Gnosis says: "Those {count} {part} are worth a lot of gold at Sisong\'s table in the Newbie Guild. She is my sister. She is also the family accountant."',
    'Gnosis says: "Rookie, {count} {part} will not sell themselves. Talk to Sisong in the Newbie Guild. Tell her I sent you. She hates that."',
    'Gnosis says: "I count {count} {part} in your inventory. Sisong pays well for parts. She is my sister, and annoyingly good at it."',
    'Gnosis says: "Sell the {count} {part} to my sister Sisong in the Newbie Guild. She pays a lot of gold. Do not ask me how much. Ask her."',
    'Gnosis says: "You got a lot of {part} there. {count}, to be exact. Sisong in the Newbie Guild buys beast parts. Go see her before something eats your pack."',
    'Gnosis says: "{count} {part} and no gold to show for it. My sister Sisong fixes that. Newbie Guild, west of my shrine."',
    'Gnosis says: "Advice, free, as always: take those {count} {part} to Sisong in the Newbie Guild. She pays well. I take no commission. I asked."',
    'Gnosis says: "Look at you, {count} {part}. Sisong, my sister, turns those into gold. She is in the Newbie Guild, looking unimpressed."',
    'Gnosis says: "Those {count} {part} are worth a lot of gold. Not to me. To my sister Sisong in the Newbie Guild. Go talk to her."',
    'Gnosis says: "I see {count} {part} in there. Sisong buys every one. She is my sister and she never lets me forget who earns more."',
    'Gnosis says: "Carrying {count} {part}? Bold. Selling them to Sisong in the Newbie Guild? Smarter. She pays a lot of gold."',
    'Gnosis says: "Psst. {count} {part}. Sisong. Newbie Guild. Gold. That is the whole lesson."',
    'Gnosis says: "My sister Sisong buys {part}, and you have {count}. She is in the Newbie Guild. She pays well and complains about me for free."',
    'Gnosis says: "You should talk to my sister and sell those {count} {part}. Sisong, Newbie Guild. Those are worth a lot of gold."',
    'Gnosis says: "{count} {part} sitting in your pack earning nothing. Sisong in the Newbie Guild pays a lot of gold for them. Family business."',
    'Gnosis says: "I would keep the {count} {part} too, if I liked clutter. I do not. Sisong in the Newbie Guild buys them for good gold."',
    'Gnosis says: "Nice haul, {count} {part}. Now go sell them to my sister Sisong in the Newbie Guild. She pays well, and she will pretend not to know me."',
    'Gnosis says: "Those {count} {part} could be gold in your purse. Sisong, my sister, in the Newbie Guild, handles that. Off you go."',
    'Gnosis says: "Between you and me, {count} {part} is a fortune waiting for Sisong\'s scale. She is in the Newbie Guild. Tell her the rats send regards."',
)


def _is_player(char):
    if char is None or getattr(char.db, "is_monster", False):
        return False
    try:
        return char.is_typeclass("typeclasses.characters.Character", exact=False)
    except Exception:
        return False


def parts_in_inventory(char):
    counts = {}
    for obj in getattr(char, "contents", []) or []:
        if getattr(obj.db, "beast_part", False):
            counts[obj.key] = counts.get(obj.key, 0) + 1
    return counts


def plural(key, count):
    name = key[2:] if key.startswith("a ") else (key[3:] if key.startswith("an ") else key)
    if count == 1:
        return name
    words = name.split()
    last = words[-1]
    if last.endswith(("s", "x", "ch", "sh")):
        plural_last = last + "es"
    elif last.endswith("y") and last[-2:-1] not in "aeiou":
        plural_last = last[:-1] + "ies"
    elif last == "foot":
        plural_last = "feet"
    else:
        plural_last = last + "s"
    # "blob of slime jelly" -> "blobs of slime jelly", "pair of frog legs" stays sensible
    if len(words) > 2 and words[1] == "of":
        words[0] = plural(words[0], 2)
        return " ".join(words)
    words[-1] = plural_last
    return " ".join(words)


def newbie_tips_muted(char):
    try:
        from evennia.comms.models import ChannelDB
        from world import channels

        chan = ChannelDB.objects.filter(db_key__iexact="Newbie").first()
        if chan is None:
            return False
        return bool(channels.is_muted(chan, char))
    except Exception:
        return False


def on_cooldown(char, now=None):
    now = time.time() if now is None else now
    last = getattr(char.db, ATTR_LAST, None)
    if not last:
        return False
    return (now - float(last)) < COOLDOWN_SECONDS


def format_nudge(char, rng=None):
    counts = parts_in_inventory(char)
    if not counts:
        return None
    key, count = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    total = sum(counts.values())
    rng = rng or random
    line = rng.choice(NUDGES).format(count=count, part=plural(key, count))
    if len(counts) > 1:
        line += " (You carry %d beast parts in all.)" % total
    return line


def maybe_nudge(char, reason="enter", now=None, rng=None):
    """Send the personal nudge if all conditions hold. Returns the line or None."""
    if not _is_player(char):
        return None
    from world import gnosis_voice

    if not gnosis_voice.in_realm(char):
        return None
    if reason == "enter":
        room = getattr(char, "location", None)
        if room is None or (room.key or "").strip().lower() not in NUDGE_ROOMS:
            return None
    counts = parts_in_inventory(char)
    if sum(counts.values()) < MIN_PARTS:
        return None
    if on_cooldown(char, now):
        return None
    if newbie_tips_muted(char):
        return None
    # Once the player has sold to Sisong, they know the way. Never nudge again.
    if getattr(char.db, "sold_to_sisong", False):
        return None
    line = format_nudge(char, rng)
    if not line:
        return None
    first = not getattr(char.db, "gnosis_bulk_parts_told", False)
    char.db.gnosis_part_nudge_at = time.time() if now is None else now
    gnosis_voice.deliver(char, line, important=first, kind="parts", now=now)
    char.db.gnosis_bulk_parts_told = True
    return line


def on_inventory_gain(char, obj):
    """Called when something lands in a player's inventory."""
    if obj is None:
        return None
    from world import gnosis_voice

    first = gnosis_voice.first_item_tip(char, obj)
    if first:
        return first
    if not getattr(obj.db, "beast_part", False):
        return None
    return maybe_nudge(char, reason="pickup")
