"""
Guided Gnosis quest chain and the newbie checklist (29 Dec 2026).

Each step names the exact command. The checklist records progress silently.
The Shop Tour (2,000 gold) is one step of the chain.
"""

ATTR = "onboarding_steps"

# id, checklist label, exact command hint, gold reward
STEPS = (
    ("gnosis", "Meet Gnosis", "warp, se, e, talk gnosis", 0),
    ("tour", "Finish the Shop Tour", "talk gnosis quest", 0),
    ("weapon", "Buy a weapon", "n, n, list, buy <nr>", 0),
    ("armor", "Buy armor", "n, nw, list, buy <nr>", 0),
    ("wear", "Wield it and wear armor", "wield <weapon>, wear <armor>", 0),
    ("hunt", "Kill a monster", "warp, n, kill <monster>", 0),
    ("loot", "Loot the corpse", "loot", 0),
    ("sisong", "Sell parts to Sisong", "warp, se, sell all", 0),
    ("fountain", "Drink at the fountain", "warp, se, e, n, drink fountain", 0),
    ("slot", "Try the slot machine", "warp, se, e, s, pull", 0),
    ("level", "Reach level 2 with Achman", "warp, e, advance", 0),
    ("lodestone", "Buy a lodestone", "where general, buy lodestone", 0),
)
STEP_IDS = tuple(s[0] for s in STEPS)
STEP_INFO = {s[0]: s for s in STEPS}


def _is_player(char):
    from world.onboarding import is_player

    return is_player(char)


def done_steps(char):
    raw = getattr(char.db, ATTR, None) or []
    return [s for s in STEP_IDS if s in list(raw)]


def refresh(char):
    from world.character_creation import rewards_allowed

    char_ready = rewards_allowed(char)
    if not char_ready:
        return done_steps(char)
    """Mark steps that can be read from the character state."""
    done = set(done_steps(char))
    try:
        from world import shop_tour

        if shop_tour.is_done(char):
            done.add("tour")
    except Exception:
        pass
    if getattr(char.db, "sold_to_sisong", False):
        done.add("sisong")
    if int(getattr(char.db, "kills", 0) or 0) > 0:
        done.add("hunt")
    if int(getattr(char.db, "level", 1) or 1) >= 2:
        done.add("level")
    try:
        wielded = any(getattr(o.db, "wielded", False) for o in char.contents)
        worn = any(getattr(o.db, "worn_slot", None) for o in char.contents)
        if wielded and worn:
            done.add("wear")
        if any("lodestone" in (o.key or "").lower() for o in char.contents):
            done.add("lodestone")
    except Exception:
        pass
    char.db.onboarding_steps = [s for s in STEP_IDS if s in done]
    return done_steps(char)


def mark_step(char, step):
    """Record a checklist step once, without announcements or gold."""
    if step not in STEP_INFO or not _is_player(char):
        return False
    from world.character_creation import rewards_allowed

    if not rewards_allowed(char):
        return False
    done = done_steps(char)
    if step in done:
        return False
    done.append(step)
    char.db.onboarding_steps = [s for s in STEP_IDS if s in done]
    if len(done_steps(char)) >= len(STEP_IDS) and not getattr(char.db, "onboarding_complete", False):
        char.db.onboarding_complete = True
    return True


def on_room_enter(char):
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        return None
    if not _is_player(char):
        return
    room = char.location
    if room is None:
        return
    key = (room.key or "").strip().lower()
    if key == "gnosis's shrine":
        mark_step(char, "gnosis")
    rid = room.attributes.get("illium_id")
    if rid == "landmark_wea":
        pass
    refresh_and_pay(char)


def refresh_and_pay(char):
    before = set(done_steps(char))
    after = refresh(char)
    for step in after:
        if step not in before:
            # refresh already stored it; pay by temporarily removing then marking
            stored = [s for s in done_steps(char) if s != step]
            char.db.onboarding_steps = stored
            mark_step(char, step)


def on_buy(char, item):
    if item is None or not _is_player(char):
        return
    room = char.location
    rid = room.attributes.get("illium_id") if room is not None else None
    if rid == "landmark_wea":
        mark_step(char, "weapon")
    elif rid == "landmark_ar":
        mark_step(char, "armor")
    if "lodestone" in (item.key or "").lower():
        mark_step(char, "lodestone")


def checklist_text(char):
    refresh_and_pay(char)
    done = set(done_steps(char))
    lines = ["[Newbie] Your checklist (%d of %d)" % (len(done), len(STEPS))]
    for sid, label, cmd, gold in STEPS:
        mark = "x" if sid in done else " "
        pay = " (2,000 gold)" if sid == "tour" and not char.db.shop_tour_reward_paid else ""
        lines.append("[%s] %s%s" % (mark, label, pay))
        if sid not in done:
            lines.append("    %s" % cmd)
    if len(done) >= len(STEPS):
        lines.append("All done. Well fought, rookie.")
    else:
        lines.append("Paths: where <place>, e.g. where armor")
    return "\n".join(lines)
