"""One-time party hints, stored with the existing HOLM first-steps hints."""


from world import party_system as ps

# (text, optional command). Existing HOLM hints leave command names uncoloured.
HINTS = {
    "party_invite": (
        "The leader invites friends with",
        "party invite <player>",
        "To join someone, type\nparty join <leader>",
    ),
    "party_positions": (
        "Position 1 takes all physical hits.",
        "",
        "Single target spells mostly hit 1,\nsometimes 2. Area spells hit everyone.",
    ),
    "party_change_position": (
        "The leader changes positions with",
        "party position <player> <1-6>",
        "Positions are listed by party score.",
    ),
    "party_follow": (
        "To walk with your leader, type",
        "party follow",
        "party follow off stops following.",
    ),
    "party_chat": (
        "Talk to your party wherever they are:",
        "pt <message>",
        "",
    ),
    "party_assist": (
        "To join a party member's fight, type",
        "party assist",
        "This joins the fight against the same monster.",
    ),
    "party_xp": (
        "Fight the same monster in the same room to share XP automatically.",
        "",
        "party score shows your party's XP.",
    ),
    "party_dice": (
        "Boss loot. One person can loot everything, then roll for each item:",
        "party dice <item>",
        "Hand the winner the item:\ngive <item> to <player>",
    ),
    "party_death": (
        "You died. The party is still your party.",
        "",
        "Type hell to see how to get back, then regroup with your friends.",
    ),
    "party_leave": (
        "Had enough company? Type",
        "party leave",
        "Nobody will take it personally. Officially.",
    ),
}

TAIL = "party help shows this guide again.\nparty hints off hides party tips."


def safe(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return None


def enabled(char):
    pref = getattr(char.db, "party_hints_off", None)
    if pref is not None:
        return not bool(pref)
    return not bool(getattr(char.db, "first_steps_off", False))


def learn(char, ids):
    if char is None or not hasattr(char, "db"):
        return
    from world import first_steps

    done = first_steps._done(char)
    changed = False
    for hid in ids:
        if hid not in done:
            done.append(hid)
            changed = True
    if changed:
        char.db.first_steps_done = done


def format_hint(hid, item=None):
    from world.party_dice import bare_name, lines

    before, command, after = HINTS[hid]
    if hid == "party_dice" and item is not None:
        command = "party dice %s" % bare_name(item)
    out = lines(before) if before else []
    if command:
        out.append(command)
    if after:
        out.extend(lines(after))
    return "\n".join(out)


def send(char, ids, item=None, skip_tail=False):
    if char is None or not hasattr(char, "db") or not enabled(char):
        return False
    from world import first_steps

    done = set(first_steps._done(char))
    shown = dict(getattr(char.db, "first_steps_shown", None) or {})
    chosen = []
    for hid in ids:
        if hid in HINTS and hid not in done and int(shown.get(hid, 0) or 0) < 1:
            chosen.append(hid)
            shown[hid] = 1
    if not chosen:
        return False
    char.db.first_steps_shown = shown
    out = [format_hint(hid, item=item) for hid in chosen]
    if not skip_tail:
        out.append(TAIL)
    char.msg("\n".join(out))
    return True


def help_text(char):
    # Asking for help is explicit, so always show the full guide.
    out = ["HOLM party guide", "Start a party with party create <name>."]
    for hid in HINTS:
        out.append(format_hint(hid))
    out.append("party dice log shows the last 10 rolls.")
    out.append(TAIL)
    out.append("party hints on brings party tips back.")
    return "\n".join(out)


def toggle(char, arg):
    arg = (arg or "").strip().lower()
    if arg in ("off", "hide", "stop", "disable"):
        char.db.party_hints_off = True
        return "Party hints are off. party hints on brings them back."
    if arg in ("on", "show", "start", "enable"):
        char.db.party_hints_off = False
        return "Party hints are on. Each new tip shows once."
    return "Party hints are %s. Usage: party hints off, party hints on." % (
        "on" if enabled(char) else "off"
    )


def welcome(char, kind):
    if getattr(char.ndb, "_defer_party_hints", False):
        char.ndb._pending_party_welcome = kind
        return
    ids = [
        "party_invite",
        "party_positions",
        "party_change_position",
        "party_follow",
        "party_chat",
        "party_leave",
    ]
    send(char, ids)


def flush(char):
    kind = getattr(char.ndb, "_pending_party_welcome", None)
    if kind:
        char.ndb._pending_party_welcome = None
        safe(welcome, char, kind)


def _party(char):
    if char is None or getattr(getattr(char, "db", None), "holm_party_id", None) is None:
        return None
    party = ps.party_of(char)
    if not party or len(party.get("members", [])) < 2:
        return None
    return party


def on_fight(char, target):
    party = _party(char)
    if not party or target is None or not getattr(target.db, "is_monster", False):
        return
    for m in ps.members_of(party):
        if m.location == char.location and not getattr(m.db, "in_hell", False):
            send(m, ["party_assist", "party_xp"])


def _is_boss(target):
    db = target.db
    flags = any(getattr(db, flag, False) for flag in (
        "is_boss", "sovereign_boss", "is_raid_boss", "is_equipment_mob",
        "divine_avatar", "is_divine_avatar",
    ))
    if flags:
        return True
    try:
        from world import pantheon, throne

        return bool(throne.is_sovereign_boss(target) or pantheon.is_divine_avatar(target))
    except Exception:
        return False


def _inventory_objects(room, members):
    out = {}

    def add(obj):
        if obj is not None and getattr(obj, "id", None) is not None:
            out[obj.id] = obj

    if room is not None:
        for obj in list(room.contents):
            add(obj)
            if getattr(obj.db, "is_corpse", False):
                for child in list(obj.contents):
                    add(child)
    for m in members:
        for obj in list(m.contents):
            add(obj)
    return out


def _is_item(obj):
    if obj is None or not getattr(obj, "pk", None):
        return False
    db = obj.db
    if obj.destination is not None or getattr(db, "is_corpse", False) or getattr(db, "is_monster", False):
        return False
    if getattr(db, "is_coin_pile", False) or ps.is_player(obj):
        return False
    if str(getattr(obj, "db_typeclass_path", "")).endswith(".Monster"):
        return False
    return True


def _priority(item):
    db = item.db
    if getattr(db, "slot", None) or getattr(db, "category", None) in ("weapon", "armor"):
        return 0
    if getattr(db, "beast_part", False) or getattr(db, "consumable_type", None):
        return 2
    return 1


def before_kill(char, target):
    if char is None or target is None or not getattr(target, "pk", None):
        return None
    room = target.location
    parties = []
    candidates = [char]
    if room is not None:
        candidates += [o for o in room.contents if o != char]
    for candidate in candidates:
        if getattr(getattr(candidate, "db", None), "holm_party_id", None) is None:
            continue
        if candidate != char:
            fighting = getattr(candidate.ndb, "combat_target", None) == target
            if not fighting:
                fighting = target in list(getattr(candidate.ndb, "engaged_mobs", None) or [])
            if not fighting:
                continue
        party = _party(candidate)
        if party and party["id"] not in [p["id"] for p in parties]:
            parties.append(party)
    if not parties or not _is_boss(target):
        return None
    members = []
    for party in parties:
        members.extend(ps.members_of(party))
    before = _inventory_objects(room, members)
    # Items still carried by the boss count as new drops after it dies.
    for obj in list(target.contents):
        before.pop(obj.id, None)
    return {
        "room": room,
        "parties": [p["id"] for p in parties],
        "members": members,
        "before": set(before),
    }


def after_kill(ctx):
    if not ctx:
        return
    room, members = ctx["room"], ctx["members"]
    after = _inventory_objects(room, members)
    drops = [o for oid, o in after.items() if oid not in ctx["before"] and _is_item(o)]
    if not drops:
        return
    drops.sort(key=_priority)
    for item in drops:
        item.db.party_boss_loot = list(ctx["parties"])
    collected = False
    for m in members:
        held = [o for o in drops if o.location == m]
        if held:
            on_collect(m, held[0])
            collected = True
            break
    if not collected:
        # Boss loot is on the corpse or floor: tell everyone here how to split it.
        for m in members:
            if room is not None and m.location == room:
                send(m, ["party_dice"], item=drops[0])


def on_collect(char, item):
    if char is None or item is None:
        return
    party_ids = getattr(item.db, "party_boss_loot", None)
    if not party_ids:
        return
    party = _party(char)
    if not party or party["id"] not in list(party_ids):
        return
    for m in ps.members_of(party):
        if m == char or m.location == char.location:
            send(m, ["party_dice"], item=item)


def on_death(char):
    party = _party(char)
    if party:
        send(char, ["party_death"])
