"""Eaters getting sick after nasty food (Sebastian 29 Dec 2026).

Any monster or companion that eats a slime, wasp, bee, hornet, toad and the
like may throw it back up a few seconds later. Plain text, no color.
"""
import random

NASTY = ("slime", "jelly", "ooze", "wasp", "bee", "hornet", "toad", "spider",
         "beetle", "cockroach", "roach", "moth", "slug", "leech", "maggot", "centipede")

LINES = (
    "{e} goes very still. Then it throws up the {f} in one heroic heave.",
    "{e} coughs, gags and returns the {f} to the world.",
    "{e} turns a shade of green that nature never intended.",
    "{e} retches. The {f} comes back up, looking smug.",
    "{e} hiccups. Something buzzes. {e} pukes.",
    "{e} barfs noisily. Nobody claps.",
    "{e} makes a sound like a drain giving up.",
    "{e} hurls. The {f} did not agree with it. The {f} rarely agrees with anyone.",
    "{e} spits out a wing, then everything else.",
    "{e} staggers in a circle and vomits on its own feet.",
    "{e} regrets its life choices out loud, and wetly.",
    "{e} heaves twice. Round two is worse.",
    "{e} gags. The {f} is trying to leave the way it came.",
    "{e} lies down, whimpers, and pukes sideways.",
    "Lesson learned: {e} will not eat that again. Probably.",
    "{e} looks betrayed by its own stomach.",
    "{e} burps. It smells like {f}. Then it pukes.",
    "{e} trembles, then decorates the floor.",
    "{e} spews. You step back just in time.",
    "{e} makes eye contact with you while it vomits. Unsettling.",
    "{e} throws up. A small, damp, angry {f} crawls away.",
    "{e} sneezes, coughs and throws up, all at once. Impressive, in a way.",
)


def is_nasty(food_name):
    low = (food_name or "").lower()
    return any(w in low for w in NASTY)


def _name(eater):
    try:
        n = eater.db.companion_name or eater.tier_name()
    except Exception:
        n = getattr(eater.db, "short_name", None) or eater.key
    return (n[0].upper() + n[1:]) if n else "It"


def maybe_puke(eater, food_name, chance=0.7):
    """Schedule a puke line a few seconds after eating something nasty."""
    if eater is None or not is_nasty(food_name) or random.random() > chance:
        return False
    food = (food_name or "thing").lower()
    for pre in ("corpse of ", "a ", "an ", "the "):
        if food.startswith(pre):
            food = food[len(pre):]
    for w in NASTY:
        if w in food:
            food = w
            break
    room = eater.location
    line = random.choice(LINES)

    def _go():
        if eater.pk and eater.location is room and room is not None:
            room.msg_contents(line.format(e=_name(eater), f=food))

    from evennia.utils import delay
    delay(random.uniform(3, 6), _go)
    return True
