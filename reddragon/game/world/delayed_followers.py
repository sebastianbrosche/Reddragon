"""Pets and followers arrive a little after the player they follow."""

import random
import re
import time

from evennia.objects.models import ObjectDB

_pending = {}


def _valid(follower, leader, kind):
    if follower is None or leader is None or not follower.pk or not leader.pk:
        return False
    if follower.location is None or leader.location is None:
        return False
    if kind == "lava":
        return (follower.db.following_char_id == leader.id and int(follower.db.hp or 0) > 0
                and float(follower.db.lava_golem_expires or 0) > time.time())
    if kind == "dog":
        return follower.db.following_char_id == leader.id and int(follower.db.hp or 0) > 0
    if kind == "necro":
        from world import necromancer, necro_upkeep
        if int(follower.db.hp or 0) <= 0:
            return False
        for rec in necromancer.records(leader):
            if rec.get("obj_id") == follower.id or str(rec.get("obj_id")) == str(follower.id):
                if rec.get("state") != "active":
                    return False
                return int(rec.get("id", 0)) not in necro_upkeep.leashed_ids(leader)
        return False
    if kind == "party":
        from world import party_social
        return party_social._followed(follower) == leader
    if follower.location == leader:
        return False
    return True


def arrival_line(follower):
    name = str(follower.db.pet_name or follower.db.companion_name or follower.db.short_name or follower.key or "Pet")
    name = re.sub(r"\|(?:\[[^\]]*\]|[a-zA-Z0-9])", "", name)
    name = name.replace("|", " ").replace("\n", " ").strip()
    name = re.sub(r"\s*[\u2013\u2014]\s*", ", ", name)
    if name:
        name = name[0].upper() + name[1:]
    line = "%s catches up." % name
    if len(line) > 36:
        line = "%s arrives." % name
    if len(line) > 36:
        return "Your follower catches up."
    return line


def schedule(follower, leader, kind="dog", seconds=None):
    from django.db import transaction
    from evennia.utils import utils

    if follower is None or leader is None or not follower.pk or not leader.pk:
        return False
    pk = follower.pk
    existing = _pending.get(pk)
    if existing and existing["leader"] == leader.pk:
        # Keep the first deadline and go wherever the leader is then.
        return True
    wait = random.randint(1, 10) if seconds is None else max(0.0, float(seconds))
    state = {
        "leader": leader.pk,
        "kind": kind,
        "due": time.time() + wait,
        "source": follower.location.pk if follower.location else None,
    }
    _pending[pk] = state
    follower.db.delayed_follow = dict(state)

    def fire():
        if _pending.get(pk) is state:
            arrive(pk)

    transaction.on_commit(lambda: utils.delay(wait, fire))
    return True


def pending(follower):
    return bool(follower is not None and follower.pk and follower.pk in _pending)


def arrive(pk):
    state = _pending.pop(pk, None)
    follower = ObjectDB.objects.filter(id=pk).first()
    if follower is None:
        return False
    if state is None:
        saved = follower.db.delayed_follow
        state = dict(saved) if saved else None
    follower.db.delayed_follow = None
    if not state:
        return False
    leader = ObjectDB.objects.filter(id=int(state["leader"])).first()
    kind = state["kind"]
    if not _valid(follower, leader, kind):
        return False
    dest = leader.location
    if follower.location == dest:
        return False
    if kind == "party":
        from world import travel_eligibility

        if not travel_eligibility.can_move_player(follower):
            return False
    if kind == "party":
        return _arrive_party(follower, leader, state)
    source = follower.location
    moved = follower.move_to(dest, quiet=True)
    if moved is False or follower.location != dest:
        return False
    name = arrival_line(follower).rsplit(" ", 1)[0]
    if kind == "dog" or kind == "ferry":
        if source is not None:
            source.msg_contents("%s trots out after %s." % (name, leader.key))
    dest.msg_contents(arrival_line(follower))
    if kind == "dog":
        try:
            from world.dog_collar import give_first_collar
            if not leader.db.sisong_collar_given:
                give_first_collar(leader)
            else:
                from world.dog_collar import nag_unnamed
                nag_unnamed(leader)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    return True


def _arrive_party(follower, leader, state):
    """Walk the route the leader took, respecting every exit's access rules."""
    from world import travel_eligibility as _travel
    if not _travel.can_move_player(follower):
        return False
    from world import party_social, party_dice
    from world import combat

    route = list(state.get("route") or [])
    if getattr(follower.db, "in_hell", False) or not party_social.ps._alive(follower):
        return False
    account = getattr(follower, "account", None)
    if account is not None and not follower.sessions.count():
        return False
    if combat.in_combat(follower):
        follower.msg("You stay here to finish your fight.")
        return False

    moved = False
    for exit_id in route:
        ex = ObjectDB.objects.filter(id=int(exit_id)).first()
        if ex is None or ex.location != follower.location:
            break
        if not ex.access(follower, "traverse"):
            follower.msg(party_dice.render(["You cannot follow %s that way." % party_dice.clean(leader.key)]))
            break
        before = follower.location
        follower.ndb._party_following_now = True
        try:
            ex.at_traverse(follower, ex.destination)
        finally:
            follower.ndb._party_following_now = False
        if follower.location == before:
            break
        moved = True
        if follower.location == leader.location:
            break
    if moved and follower.location == leader.location:
        follower.msg("You catch up with %s." % leader.key if len("You catch up with %s." % leader.key) <= 36
                     else "You catch up with your leader.")
    return moved


def schedule_party(follower, leader, exit_obj):
    pk = follower.pk
    if pk in _pending and _pending[pk].get("kind") == "party":
        _pending[pk].setdefault("route", []).append(exit_obj.pk)
        follower.db.delayed_follow = dict(_pending[pk])
        return
    schedule(follower, leader, kind="party")
    if pk in _pending:
        _pending[pk]["route"] = [exit_obj.pk]
        follower.db.delayed_follow = dict(_pending[pk])


_restored = False


def restore_once(now=None):
    global _restored
    if not _restored:
        _restored = True
        restore(now)


def restore(now=None):
    """Restore followers whose nonpersistent timer was lost during a reload."""
    now = time.time() if now is None else now
    for follower in ObjectDB.objects.filter(db_attributes__db_key="delayed_follow"):
        try:
            saved = follower.db.delayed_follow
            if not saved or follower.pk in _pending:
                continue
            leader = ObjectDB.objects.filter(id=int(saved["leader"])).first()
            if leader is None:
                follower.db.delayed_follow = None
                continue
            remaining = max(0.0, min(10.0, float(saved["due"]) - now))
            schedule(follower, leader, kind=saved["kind"], seconds=remaining)
            if saved.get("route"):
                _pending[follower.pk]["route"] = list(saved["route"])
                follower.db.delayed_follow = dict(_pending[follower.pk])
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
