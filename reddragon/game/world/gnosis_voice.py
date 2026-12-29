"""Route Gnosis's personal messages: local speech in his room, tells for
important advice inside his realm, and a short queue saved for the shrine."""

import random
import re
import time

QUEUE_ATTR = "gnosis_shrine_queue"
QUEUE_MAX = 2
QUEUE_TTL = 20 * 60
FIRST_TIP_GAP = 45

_COLOR = re.compile(r"\|[0-9A-Za-z]|\x1b\[[0-9;]*m")


def plain(text):
    return _COLOR.sub("", str(text or ""))


def body_of(text):
    """Remove old speaker prefixes and return only what Gnosis says."""
    text = plain(text).strip()
    text = re.sub(r"^Gnosis \[[^\]]+\]:\s*", "", text)
    text = re.sub(r"^Gnosis tells you:\s*", "", text)
    quoted = re.match(r'^Gnosis\b[^"]*:?\s*"(.*)"(.*)$', text, re.S)
    if quoted:
        text = (quoted.group(1).strip() + " " + quoted.group(2).strip()).strip()
    elif text.startswith('"') and text.endswith('"') and len(text) > 1:
        text = text[1:-1].strip()
    else:
        text = re.sub(r"^Gnosis (?:says|tells you)(?: dryly)?:\s*", "", text)
    return " ".join(text.split())


def realm_ids():
    from world import gnosis

    return set(a["id"] for a in gnosis.NEWBIE_AREAS)


def room_in_realm(room):
    """His shrine plus the hunting areas offered by Gnosis's travel list."""
    if room is None:
        return False
    from world import gnosis

    aid = getattr(room.db, "area_id", None)
    if aid == "gnosis_shrine" or (aid and aid in realm_ids()):
        return True
    return False


def in_realm(char):
    if char is None:
        return False
    return room_in_realm(getattr(char, "location", None))


def local_npc(char):
    room = getattr(char, "location", None)
    if room is None:
        return None
    from world import gnosis

    return gnosis.gnosis_in_room(room)


def _emit(char, body, local=None):
    from world import gnosis
    from world.formatting import screen_width, wrap_plain

    npc = local if local is not None else gnosis.get_gnosis()
    if local is not None:
        line = 'Gnosis says: "%s"' % body
        kind = "say"
    else:
        line = 'Gnosis tells you: "%s"' % body
        kind = "page"
    wrapped = "\n".join(wrap_plain(line, min(38, screen_width(char))))
    if npc is not None:
        char.msg(text=(wrapped, {"type": kind}), from_obj=npc)
    else:
        char.msg(text=(wrapped, {"type": kind}))
    return wrapped


def _muted(char):
    try:
        from world.gnosis_nudge import newbie_tips_muted

        return newbie_tips_muted(char)
    except Exception:
        return False


def _stale(char, entry, now):
    if now - float(entry.get("at", 0)) > QUEUE_TTL:
        return True
    kind = entry.get("kind")
    if kind in ("loot", "grave", "idle", "fail", "lowhp"):
        state = getattr(char.db, "hint_state", None) or {}
        if state.get("learned_" + kind):
            return True
    if kind == "path" and getattr(char.db, "used_dir", False):
        return True
    if kind == "parts":
        from world.gnosis_nudge import parts_in_inventory

        if getattr(char.db, "sold_to_sisong", False) or not parts_in_inventory(char):
            return True
    return False


def pending(char, now=None):
    now = time.time() if now is None else now
    raw = getattr(char.db, QUEUE_ATTR, None) or []
    fresh = [dict(e) for e in raw if not _stale(char, e, now)]
    return fresh[-QUEUE_MAX:]


def queue(char, body, kind="idle", now=None):
    now = time.time() if now is None else now
    entries = [e for e in pending(char, now) if e.get("kind") != kind and e.get("body") != body]
    entries.append({"body": body, "kind": kind, "at": now})
    setattr(char.db, QUEUE_ATTR, entries[-QUEUE_MAX:])


def deliver(char, text, important=False, kind="idle", now=None):
    """Send or queue one personal Gnosis message. Returns delivered text or None."""
    if char is None or not text:
        return None
    if not in_realm(char):
        return None
    body = body_of(text)
    if not body:
        return None
    npc = local_npc(char)
    if npc is not None:
        return _emit(char, body, local=npc)
    if important:
        return _emit(char, body)
    queue(char, body, kind=kind, now=now)
    return None


def flush(char, now=None):
    """Say saved chatter when the player reaches Gnosis at his shrine."""
    if char is None:
        return []
    room = getattr(char, "location", None)
    if room is None or getattr(room.db, "area_id", None) != "gnosis_shrine":
        return []
    npc = local_npc(char)
    if npc is None:
        return []
    now = time.time() if now is None else now
    entries = pending(char, now)
    if getattr(char.db, QUEUE_ATTR, None):
        setattr(char.db, QUEUE_ATTR, [])
    if _muted(char):
        return []
    sent = []
    for e in entries:
        body = e.get("body", "")
        if e.get("kind") == "parts":
            from world import gnosis_nudge

            line = gnosis_nudge.format_nudge(char)
            if not line:
                continue
            body = body_of(line)
        sent.append(_emit(char, body, local=npc))
    return sent


PART_TIPS = (
    "I can see you have {item}. Sisong, my sister, pays gold for beast parts in the Newbie Guild. She also enjoys discussing grammar, but only the first part concerns you.",
    "That is {item} in your pack. My sister Sisong buys such things at the Newbie Guild (warp, se). Try not to wear it to dinner.",
    "I see {item}. Take beast parts to Sisong in the Newbie Guild and type sell to turn them into gold.",
    "Through the pool I see {item}. A fine trophy, if one lowers one's standards. Sisong buys beast parts at the Newbie Guild.",
    "You picked up {item}. Sisong, west of my shrine, pays for beast parts. Bring her whatever you can bear to carry.",
    "I notice {item} among your belongings. My sister Sisong buys beast parts in the Newbie Guild.",
    "So that is {item}. It will not improve with age, though the smell may try. Sell beast parts to Sisong at the Newbie Guild.",
    "I see you have {item}. Save your beast parts for Sisong in the Newbie Guild, southeast from warp.",
    "The scrying pool shows {item}. I have seen stranger things in it, though not much stranger. Sisong buys beast parts at the Newbie Guild.",
    "{item} is now yours, I see. Sisong pays gold for beast parts in the Newbie Guild. Tell her I said nothing.",
    "I can see {item} in your bag. My sister Sisong will buy beast parts from you at the Newbie Guild.",
    "Ah, {item}. Nature produces many things, and my sister prices most of them. Sell beast parts to Sisong at the Newbie Guild.",
    "I see {item}. Loot first, bury later, and sell beast parts to Sisong at the Newbie Guild.",
    "You have {item}. Do not cook it unless you are very sure. Sisong buys beast parts in the Newbie Guild.",
    "The pool shows me you carry {item}. Sisong, my sister, pays for beast parts at the Newbie Guild.",
    "I see {item}. A modest beginning for a grand fortune, or just a moderately clean bag. Sisong buys beast parts at the Newbie Guild.",
    "That looks like {item}. It is, unfortunately. Sisong buys beast parts at the Newbie Guild, southeast from warp.",
    "I see you found {item}. Hang onto useful gear and sell beast parts to Sisong in the Newbie Guild.",
    "My pool tells me you have {item}. It tells me far too much, really. Sisong buys beast parts at the Newbie Guild.",
    "You carry {item}. Sisong has a jar waiting for nearly everything. Sell beast parts to her at the Newbie Guild.",
)

ITEM_TIPS = {
    "potion": (
        "I see you have {item}. Drink it when you are badly hurt, or type pour potion on dog to heal your companion. Pouring it on an enemy is also possible, if you dislike winning.",
    ),
    "weapon": (
        "I see you have {item}. Type wield {name} to hold it. Most monsters are less impressed by weapons left in bags.",
    ),
    "armor": (
        "I see you have {item}. Type wear {name} to put it on. Your skin is not, contrary to local folklore, a suit of armor.",
    ),
}


def _article(name):
    name = str(name or "something")
    low = name.lower()
    if low.startswith(("a ", "an ", "the ", "some ")):
        return name
    return ("an " if low[:1] in "aeiou" else "a ") + name


def first_item_tip(char, obj, now=None, rng=None):
    """One tip the first time a player gets a given part or kind of useful item."""
    if char is None or obj is None or not in_realm(char) or _muted(char):
        return None
    from world.onboarding import is_player, level_of

    if not is_player(char) or level_of(char) > 25:
        return None
    db = obj.db
    key = str(obj.key or "")
    category = str(getattr(db, "category", "") or "").lower()
    if getattr(db, "beast_part", False):
        topic = "part:" + str(getattr(db, "beast_part_id", None) or key.lower())
        pool = PART_TIPS
        if getattr(char.db, "sold_to_sisong", False):
            return None
    elif "healing potion" in key.lower():
        topic = "item:potion"
        pool = ITEM_TIPS["potion"]
    elif category == "weapon":
        topic = "item:weapon"
        pool = ITEM_TIPS["weapon"]
    elif category == "armor":
        topic = "item:armor"
        pool = ITEM_TIPS["armor"]
    else:
        return None

    seen = list(getattr(char.db, "gnosis_items_seen", None) or [])
    if topic in seen:
        return None
    now = time.time() if now is None else now
    last = float(getattr(char.db, "gnosis_item_tip_at", 0) or 0)
    if last and now - last < FIRST_TIP_GAP:
        return None
    name = key[2:] if key.lower().startswith("a ") else (key[3:] if key.lower().startswith("an ") else key)
    line = (rng or random).choice(pool).format(item=_article(key), name=name)
    if line:
        line = line[0].upper() + line[1:]
    sent = deliver(char, line, important=True, kind="item", now=now)
    if sent:
        seen.append(topic)
        char.db.gnosis_items_seen = seen
        char.db.gnosis_item_tip_at = now
    return sent


def check_progress(char):
    """Important periodic checks, using the existing onboarding ticker."""
    if char is None or not in_realm(char):
        return
    from world.onboarding import is_player, level_of

    if not is_player(char) or _muted(char):
        return
    if getattr(char.db, "in_hell", False) or getattr(char.db, "dead", False):
        return

    death = getattr(char.db, "gnosis_death_pending", None)
    if death:
        from world import gnosis_care

        char.db.gnosis_death_pending = False
        # At the shrine, arriving already triggers the in-person death advice.
        gnosis_care.scar_notice(char)

    if level_of(char) > 25:
        return
    from world import onboarding_hints

    if onboarding_hints.low_hp(char):
        onboarding_hints.send_hint(char, "lowhp")
