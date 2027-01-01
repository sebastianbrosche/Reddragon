"""
Gnosis looks after scarred and hurt newbies (29 Dec 2026).

  - Notices scars once per new death and gives concrete advice.
  - Gives one free healing potion after each death.
  - ask gnosis for potion: free healing potion, max 5 per rolling hour,
    only through level 25.
  - Sells healing potions and scrolls of mending (stock set by build_onboarding).
"""

import random
import time

POTION_LIMIT = 5
POTION_WINDOW = 3600
POTION_MAX_LEVEL = 25

SCAR_OPENERS = (
    'Gnosis [|cnewbie|n]: "I see you died there."',
    'Gnosis looks you over. "I see you died there. Again, the world noticed."',
    'Gnosis [|cnewbie|n]: "I see you died there. The scar gives it away."',
    'Gnosis [|cnewbie|n]: "I see you died there. Let us make the next trip longer."',
    'Gnosis sighs. "I see you died there."',
    'Gnosis [|cnewbie|n]: "New scar. I see you died there."',
    'Gnosis [|cnewbie|n]: "I see you died there. It happens to the best. And to you."',
    'Gnosis [|cnewbie|n]: "I see you died there. Let me guess what went wrong."',
    'Gnosis squints at your scar. "I see you died there."',
    'Gnosis [|cnewbie|n]: "I see you died there. Here is some free advice."',
    'Gnosis [|cnewbie|n]: "I see you died there. Do not worry, scars suit you."',
    'Gnosis [|cnewbie|n]: "I see you died there. Listen for a moment."',
    'Gnosis [|cnewbie|n]: "Back from Hell, I see. You died there."',
    'Gnosis [|cnewbie|n]: "I see you died there. Rookies usually do."',
    'Gnosis [|cnewbie|n]: "I see you died there. Let us fix the reason."',
    'Gnosis [|cnewbie|n]: "That scar is fresh. I see you died there."',
    'Gnosis [|cnewbie|n]: "I see you died there. A few things would help."',
    'Gnosis [|cnewbie|n]: "I see you died there. No shame. Some advice, though."',
    'Gnosis [|cnewbie|n]: "I see you died there. Try this next time."',
    'Gnosis [|cnewbie|n]: "I see you died there. Let us keep the next scar away."',
)

REFUSE_OVER_LEVEL = (
    'Gnosis [|cnewbie|n]: "Level %d? You can buy your own potions now."',
    'Gnosis [|cnewbie|n]: "Free potions stop after level 25. You are past that."',
    'Gnosis [|cnewbie|n]: "You are too grown up for freebies. Buy one from me."',
    'Gnosis [|cnewbie|n]: "I help rookies. You are a veteran. Pay up."',
    'Gnosis [|cnewbie|n]: "No free potion above level 25. list shows my stock."',
    'Gnosis [|cnewbie|n]: "Your purse is old enough. Use it."',
    'Gnosis [|cnewbie|n]: "Free potions are for the young. You are not."',
    'Gnosis [|cnewbie|n]: "Level %d and begging? Buy one."',
    'Gnosis [|cnewbie|n]: "The free flask is closed to you now."',
    'Gnosis [|cnewbie|n]: "You survived this long. You can afford a potion."',
    'Gnosis [|cnewbie|n]: "Ask me again at a lower level. Oh wait."',
    'Gnosis [|cnewbie|n]: "Charity ends at level 25."',
    'Gnosis [|cnewbie|n]: "I sell potions. To you, I only sell."',
    'Gnosis [|cnewbie|n]: "Nice try, veteran."',
    'Gnosis [|cnewbie|n]: "Free potions are for levels 1 to 25."',
    'Gnosis [|cnewbie|n]: "You are past the free potion years."',
    'Gnosis [|cnewbie|n]: "Go earn gold and buy one. list."',
    'Gnosis [|cnewbie|n]: "I would, but rules are rules. Level 25 is the end."',
    'Gnosis [|cnewbie|n]: "You look far too capable for handouts."',
    'Gnosis [|cnewbie|n]: "No. Buy a potion like a grown adventurer."',
)

REFUSE_LIMIT = (
    'Gnosis [|cnewbie|n]: "Five potions an hour is plenty. Come back later."',
    'Gnosis [|cnewbie|n]: "You drank my whole shelf this hour. Wait a bit."',
    'Gnosis [|cnewbie|n]: "No more free potions this hour."',
    'Gnosis [|cnewbie|n]: "I am a helper, not a fountain. Later."',
    'Gnosis [|cnewbie|n]: "Limit reached. Try the Fountain of Healing."',
    'Gnosis [|cnewbie|n]: "Five per hour. You counted wrong."',
    'Gnosis [|cnewbie|n]: "My free stock is empty for now."',
    'Gnosis [|cnewbie|n]: "Slow down. Potions are not soup."',
    'Gnosis [|cnewbie|n]: "Come back in a while for another free one."',
    'Gnosis [|cnewbie|n]: "You have had your five. Rest instead."',
    'Gnosis [|cnewbie|n]: "Even my generosity has an hourly limit."',
    'Gnosis [|cnewbie|n]: "Ask again later. Much later."',
    'Gnosis [|cnewbie|n]: "The free flask needs time to refill."',
    'Gnosis [|cnewbie|n]: "Five this hour already. Buy one if you must."',
    'Gnosis [|cnewbie|n]: "No. Drink water. Or wait."',
    'Gnosis [|cnewbie|n]: "Hourly limit reached, rookie."',
    'Gnosis [|cnewbie|n]: "I have given you enough for one hour."',
    'Gnosis [|cnewbie|n]: "Patience. Free potions return within the hour."',
    'Gnosis [|cnewbie|n]: "That was five. The sixth costs gold."',
    'Gnosis [|cnewbie|n]: "Limit reached. The fountain is south of the Newbie Guild."',
)


def _level(char):
    from world.onboarding import level_of

    return level_of(char)


def give_healing_potion(char):
    from world import shop_economy, evennia_systems as sysmod

    shop_economy.register_goods()
    return sysmod.spawn_good("hp healing potion", char)


def potion_times(char, now=None):
    now = time.time() if now is None else now
    raw = list(getattr(char.db, "gnosis_potion_times", None) or [])
    return [float(t) for t in raw if now - float(t) < POTION_WINDOW]


def request_potion(char, now=None):
    """ask gnosis for potion. Returns the reply text (also sent)."""
    now = time.time() if now is None else now
    level = _level(char)
    if level > POTION_MAX_LEVEL:
        line = random.choice(REFUSE_OVER_LEVEL)
        reply = line % level if "%d" in line else line
    else:
        times = potion_times(char, now)
        if len(times) >= POTION_LIMIT:
            reply = random.choice(REFUSE_LIMIT)
        else:
            give_healing_potion(char)
            times.append(now)
            char.db.gnosis_potion_times = times
            reply = ('Gnosis sighs and hands you a healing potion.\n'
                     '"Drink it before something eats you."\n'
                     "Free potions this hour: %d of %d." % (len(times), POTION_LIMIT))
    char.msg(reply)
    return reply


def free_after_death(char):
    """One free healing potion per death, given when the player meets Gnosis."""
    if not getattr(char.db, "gnosis_free_potion_due", False):
        return None
    char.db.gnosis_free_potion_due = False
    seen = list(getattr(char.db, "gnosis_items_seen", None) or [])
    if "item:potion" not in seen:
        seen.append("item:potion")
        char.db.gnosis_items_seen = seen
    give_healing_potion(char)
    line = 'Gnosis [|cnewbie|n]: "Dying is thirsty work. Take this healing potion, free, just this once."'
    from world import gnosis_voice

    gnosis_voice.deliver(char, line, important=True, kind="death potion")
    return line


def _advice(char):
    from world import onboarding

    tips = []
    worn = any(getattr(o.db, "worn_slot", None) for o in char.contents)
    wielded = any(getattr(o.db, "wielded", False) for o in char.contents)
    potions = any("potion" in (o.key or "").lower() and "healing" in (o.key or "").lower()
                  for o in char.contents)
    if not worn:
        path = onboarding.path_from_here(char, ("tag", "landmark_ar", "illium_id"))
        tips.append("You wear no armor. Buy armor at the Valenholm Armorer%s." % (
            (", " + path) if path else " (n, nw from the guild)"))
    if not wielded:
        path = onboarding.path_from_here(char, ("tag", "landmark_wea", "illium_id"))
        tips.append("You wield no weapon. Buy one at the Valenholm Weaponsmith%s." % (
            (", " + path) if path else " (n, n from the guild)"))
    if not potions:
        tips.append("You carry no healing potion. Ask me: ask gnosis for potion.")
    if onboarding.level_of(char) < 3:
        tips.append("You are still low level. Hunt in my newbie areas first.")
    if not tips:
        tips.append("Your gear looks fine. Fight fewer monsters at once.")
    tips.append("Sister Aldith removes scars for gold. She waits by the Fountain of Healing (warp, se, s).")
    return tips


def scar_notice(char):
    """Once per new death, comment on scars and advise. Returns lines or None."""
    deaths = int(getattr(char.db, "scar_deaths", 0) or 0)
    seen = int(getattr(char.db, "gnosis_scar_seen", 0) or 0)
    if deaths <= seen:
        return None
    char.db.gnosis_scar_seen = deaths
    char.db.gnosis_death_pending = False
    scars = getattr(char.db, "scar_log", None) or []
    lines = [random.choice(SCAR_OPENERS)]
    if scars:
        last = scars[-1]
        lines.append("Slain by %s at %s." % (last.get("by", "something"), last.get("where", "somewhere")))
    lines.extend(_advice(char))
    from world import gnosis_voice

    body = " ".join([gnosis_voice.body_of(lines[0])] + [gnosis_voice.plain(x) for x in lines[1:]])
    gnosis_voice.deliver(char, body, important=True, kind="death")
    return lines


def on_meet_gnosis(char):
    if char is None:
        return
    try:
        scar_notice(char)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        free_after_death(char)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()


POTION_WORDS = ("potion", "potions", "heal", "healing")


def is_potion_request(topic):
    words = set((topic or "").lower().replace("?", "").split())
    return bool(words & set(POTION_WORDS))
