"""
Guided Gnosis quest chain and the newbie checklist (29 Dec 2026).

Each step names the exact command and pays gold once when done.
The Shop Tour (2,000 gold) is one step of the chain.
"""

ATTR = "onboarding_steps"

# id, checklist label, exact command hint, gold reward
STEPS = (
    ("gnosis", "Meet Gnosis", "warp, se, e, talk gnosis", 100),
    ("tour", "Finish the Shop Tour", "talk gnosis quest", 0),
    ("weapon", "Buy a weapon", "n, n, list, buy <nr>", 150),
    ("armor", "Buy armor", "n, nw, list, buy <nr>", 150),
    ("wear", "Wield it and wear armor", "wield <weapon>, wear <armor>", 100),
    ("hunt", "Kill a monster", "warp, n, kill <monster>", 100),
    ("loot", "Loot the corpse", "loot", 100),
    ("sisong", "Sell parts to Sisong", "warp, se, sell all", 150),
    ("fountain", "Drink at the fountain", "warp, se, e, n, drink fountain", 100),
    ("slot", "Try the slot machine", "warp, se, e, s, pull lever", 50),
    ("level", "Reach level 2 with Achman", "warp, e, advance", 200),
    ("lodestone", "Buy a lodestone", "where general, buy lodestone", 100),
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
    """Complete a step once and pay its gold. Returns True if newly done."""
    if step not in STEP_INFO or not _is_player(char):
        return False
    done = done_steps(char)
    if step in done:
        return False
    done.append(step)
    char.db.onboarding_steps = [s for s in STEP_IDS if s in done]
    _sid, label, _cmd, gold = STEP_INFO[step]
    if gold > 0:
        from world import shop_economy

        shop_economy.add_purse(char, gold)
        char.msg("[Newbie] Done: %s. Gnosis pays %d gold." % (label, gold))
    else:
        char.msg("[Newbie] Done: %s." % label)
    if len(done_steps(char)) >= len(STEP_IDS) and not getattr(char.db, "onboarding_complete", False):
        char.db.onboarding_complete = True
        from world import shop_economy

        shop_economy.add_purse(char, 1000)
        char.msg("[Newbie] Every step done. Gnosis adds 1,000 gold.\nYou are ready for the wider world.")
    return True


def on_room_enter(char):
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
        pay = " (%d gold)" % gold if gold else " (2,000 gold)"
        lines.append("[%s] %s%s" % (mark, label, pay))
        if sid not in done:
            lines.append("    %s" % cmd)
    if len(done) >= len(STEPS):
        lines.append("All done. Well fought, rookie.")
    else:
        lines.append("Paths: where <place>, e.g. where armor")
    return "\n".join(lines)
