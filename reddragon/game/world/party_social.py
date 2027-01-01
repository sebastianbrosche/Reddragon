"""Party following, assisting and private party chat."""

from world import party_system as ps


def find_member(caller, party, text):
    text = (text or "").strip().lower()
    if not text or text == "leader":
        return ps.leader_of(party)
    for m in ps.members_of(party):
        if m.key.lower() == text:
            return m
    hits = [m for m in ps.members_of(party) if m.key.lower().startswith(text)]
    return hits[0] if len(hits) == 1 else None


def _followed(char, party=None):
    data = getattr(char.db, "party_follow", None)
    if not data:
        return None
    party = party or ps.party_of(char)
    if not party or str(data.get("party")) != str(party["id"]):
        return None
    target = ps._obj(data.get("target"))
    if target is None or target.id not in [int(i) for i in party["members"]]:
        return None
    return target


def follow(caller, text=""):
    if ps.dragon_blocked(caller):
        if (text or "").strip().lower() in ("off", "stop", "none"):
            caller.db.party_follow = None
            return True, "You stop following."
        return False, ps.DRAGON_PARTY_LINE
    party = ps.party_of(caller)
    if not party:
        return False, "You are not in a party."
    text = (text or "").strip()
    if text.lower() in ("off", "stop", "none"):
        caller.db.party_follow = None
        return True, "You stop following."
    target = find_member(caller, party, text)
    if target is None:
        return False, "Follow whom? Try: party follow <player>"
    if target == caller:
        return False, "Name another party member to follow."
    if caller.location is None or target.location != caller.location:
        return False, "%s is not here." % target.key
    seen = {caller.id}
    cur = target
    while cur is not None:
        if cur.id in seen:
            return False, "That would make you follow each other in circles."
        seen.add(cur.id)
        cur = _followed(cur, party)
    caller.db.party_follow = {"party": party["id"], "target": target.id}
    target.msg("%s starts following you." % caller.key)
    return True, "You follow %s. Type party follow off to stop." % target.key


def followers(char, source):
    try:
        if source is None or getattr(char.db, "holm_party_id", None) is None:
            return []
        candidates = [
            o for o in source.contents
            if o != char and getattr(o.db, "party_follow", None)
        ]
        from world import delayed_followers
        from evennia.objects.models import ObjectDB
        for pk, state in list(delayed_followers._pending.items()):
            if state.get("kind") == "party" and state.get("leader") == char.pk:
                obj = ObjectDB.objects.filter(id=pk).first()
                if obj is not None and obj not in candidates:
                    candidates.append(obj)
        if not candidates:
            return []
        party = ps.party_of(char)
        if not party:
            return []
        if ps.dragon_blocked(char):
            return []
        return [o for o in candidates if _followed(o, party) == char and not ps.dragon_blocked(o)]
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return []


def after_walk(char, source, exit_obj, waiting, independent=True):
    from world import party_dice

    try:
        if char.location == source:
            return
        # Walking on your own stops you following someone else.
        if independent and not getattr(char.ndb, "_party_following_now", False):
            if getattr(char.db, "party_follow", None):
                char.db.party_follow = None
                char.msg("You walk away and stop following.")
        if not waiting or exit_obj is None:
            return
        from world import combat

        from world import delayed_followers

        for follower in waiting:
            already = delayed_followers._pending.get(follower.pk)
            continuing = bool(already and already.get("kind") == "party"
                              and already.get("leader") == char.pk)
            if continuing and _followed(follower) == char:
                if exit_obj.location == source:
                    delayed_followers.schedule_party(follower, char, exit_obj)
                continue
            if follower.location != source or _followed(follower) != char:
                continue
            if getattr(follower.db, "in_hell", False) or not ps._alive(follower):
                continue
            account = getattr(follower, "account", None)
            if account is not None and not follower.sessions.count():
                continue
            if combat.in_combat(follower):
                follower.msg("You stay here to finish your fight.")
                continue
            if exit_obj.location != source:
                continue
            if not exit_obj.access(follower, "traverse"):
                follower.msg(party_dice.render(["You cannot follow %s that way." % party_dice.clean(char.key)]))
                continue
            delayed_followers.schedule_party(follower, char, exit_obj)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()


def assist(caller, text=""):
    from world import combat

    party = ps.party_of(caller)
    if not party:
        caller.msg("You are not in a party.")
        return False
    if getattr(caller.db, "in_hell", False):
        caller.msg("You cannot assist from Hell.")
        return False
    if (text or "").strip():
        target = find_member(caller, party, text)
        candidates = [target] if target is not None and target != caller else []
    else:
        leader = ps.leader_of(party)
        candidates = [leader] if leader is not None and leader != caller else []
        candidates += [m for m in ps.members_of(party) if m != caller and m not in candidates]
    for member in candidates:
        if member.location != caller.location:
            continue
        mob = getattr(member.ndb, "combat_target", None)
        if mob is None or mob.location != caller.location:
            continue
        if not combat.is_attackable_mob(mob) or int(mob.db.hp or 0) <= 0:
            continue
        if combat.in_combat(caller) and caller.ndb.combat_target == mob:
            caller.msg("You are already fighting that monster.")
            return False
        combat.start_combat(caller, mob)
        return caller.ndb.combat_target == mob or mob in list(caller.ndb.engaged_mobs or [])
    caller.msg("No party member here is fighting a monster you can join.")
    return False


def channel_key(party_id):
    return "party_%s" % party_id


def _channel(party_id):
    from evennia.comms.models import ChannelDB

    return ChannelDB.objects.filter(db_key=channel_key(party_id)).first()


def chat(caller, text):
    from evennia.utils.create import create_channel
    from world import channels

    party = ps.party_of(caller)
    if not party:
        caller.msg("You are not in a party.")
        return False
    text = (text or "").strip()
    if not text:
        caller.msg("Usage: pt <message> (or party chat <message>)")
        return False
    members = ps.members_of(party)
    allowed = " OR ".join("id(%d)" % m.id for m in members)
    locks = "listen:%s;send:%s;control:perm(Admin);view:%s" % (allowed, allowed, allowed)
    chan = _channel(party["id"])
    if chan is None:
        chan = create_channel(
            key=channel_key(party["id"]),
            desc="Private party chat.",
            locks=locks,
            keep_log=False,
            typeclass="typeclasses.channels.Channel",
        )
        # Refresh party data before storing the flag.
        fresh = ps.party_of(caller)
        if fresh:
            fresh["has_channel"] = True
            ps._store(fresh)
    current = " OR ".join("id(%d)" % m.id for m in members) or "false()"
    lock = "listen:%s;send:%s;control:perm(Admin);view:%s" % (current, current, current)
    chan.locks.add(lock)
    for sub in list(chan.subscriptions.all()):
        if sub not in members:
            chan.disconnect(sub)
    for m in members:
        if not chan.has_connection(m):
            chan.connect(m)
    from world.party_dice import clean

    # Preserve the message but do not let players inject color codes.
    message = " ".join(text.replace("|", "").split())[:500]
    line = channels.format_channel_line(chan, clean(caller.key), message)
    chan.msg(line, online=False, iom_formatted=True)
    return True


def member_left(party_id, char=None, ended=False):
    """Disconnect a former member, or delete the channel of an ended party."""
    try:
        chan = _channel(party_id)
        if chan is None:
            return
        if ended:
            chan.delete()
        elif char is not None and chan.has_connection(char):
            chan.disconnect(char)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
