"""
Tidebell Square crackling campfire: passive regen hearth and wood-stoking civic rep.

Out of combat in a room with a campfire:
  - Standing: +75% passive HP and SP regen per tick.
  - Sitting or resting: +100% passive HP and SP regen per tick.

Players carrying burnable wood (driftwood, branch, stick, kindling, firewood,
log, plank, wood, twig) can stoke the fire for a small civic reputation bump
(with a cooldown) and a dry ruler-whim comment. All output stays <= 36 cols.
"""

import time

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object

CAMPFIRE_TAG = "central_square_campfire"
STOKE_COOLDOWN_SECONDS = 60.0

BURNABLE_WOOD_KEYWORDS = (
    "driftwood",
    "branch",
    "stick",
    "kindling",
    "firewood",
    "log",
    "plank",
    "wood",
    "twig",
)

RULER_WHIM_LINES = {
    "butcher": "Good kindling. Better than bones.",
    "starseed": "Warm embers. Your aura still reeks.",
    "bureaucrat": "Civic duty logged. Form 9B filed.",
    "jester": "Fire works. Unlike you. Rep up.",
    "astronomer": "Steady flame. City standing up.",
    "warlord": "Keep the watchfire lit. Well done.",
    "gossip": "Everyone saw. Still judging you.",
}
DEFAULT_WHIM_LINE = "Communal work. Reputation improved."


def central_square_room():
    return ObjectDB.objects.filter(db_key__iexact="Tidebell Square").first()


def ensure_central_square_campfire(room=None):
    """Ensure Tidebell Square has a permanent un-gettable crackling campfire and no Birthday Machine."""
    room = room or central_square_room()
    if room is None:
        return None
    for obj in list(room.contents):
        if "birthday" in (obj.key or "").lower():
            obj.delete()
    fire = None
    for obj in list(room.contents):
        if getattr(obj.db, "is_campfire", False) or obj.tags.has(CAMPFIRE_TAG, category="holm_id"):
            fire = obj
            break
    if fire is None:
        fire = create_object("typeclasses.objects.Object", key="a crackling campfire", location=room)
    fire.key = "a crackling campfire"
    fire.tags.add(CAMPFIRE_TAG, category="holm_id")
    fire.locks.add("get:false()")
    fire.aliases.clear()
    for al in ("campfire", "fire", "hearth", "crackling campfire"):
        fire.aliases.add(al)
    fire.db.is_campfire = True
    fire.db.desc = (
        "A ring of blackened cobbles cradles a lively campfire at the heart of "
        "Tidebell Square. Orange sparks curl upward and the steady heat eases "
        "tired bones. Sit or rest nearby to mend faster, or toss burnable wood "
        "onto the embers with |wstoke <wood>|n."
    )
    return fire


def has_campfire(room):
    """True if room contains a crackling campfire."""
    if room is None:
        return False
    import time

    for obj in list(getattr(room, "contents", []) or []):
        if getattr(obj.db, "is_campfire", False) or obj.tags.has(CAMPFIRE_TAG, category="holm_id"):
            until = getattr(obj.db, "traveler_fire_until", None)
            if until and time.time() >= float(until):
                try:
                    if obj.location:
                        obj.location.msg_contents("The campfire burns down to grey ash.")
                    obj.delete()
                except Exception:
                    pass
                continue
            return True
    return False


def is_resting_or_sitting(char):
    """True if the character is currently sitting or resting."""
    posture = str(getattr(getattr(char, "db", None), "posture", "") or "").strip().lower()
    return posture in ("sitting", "resting")


def regen_multiplier(char):
    """Return passive HP/SP regen multiplier for char's current room and posture."""
    room = getattr(char, "location", None)
    if not has_campfire(room):
        return 1.0
    if is_resting_or_sitting(char):
        return 2.0
    return 1.75


def is_burnable_wood(item):
    """True if item is burnable wood that can stoke a campfire."""
    if item is None:
        return False
    if getattr(item.db, "is_campfire", False) or getattr(item, "destination", None) is not None:
        return False
    if getattr(item, "has_account", False) or getattr(item.db, "is_monster", False):
        return False
    if getattr(item.db, "is_burnable_wood", False):
        return True
    key_l = str(getattr(item, "key", "") or "").lower()
    mat_l = str(getattr(item.db, "material", "") or "").lower()
    # Do not accidentally burn kept or wielded weapons unless explicitly marked as wood kindling.
    if getattr(item.db, "wielded", False) or getattr(item.db, "worn_slot", None):
        return False
    if getattr(item.db, "category", None) == "weapon" and not any(
        w in key_l for w in ("driftwood", "branch", "stick", "kindling", "firewood", "log", "plank", "twig")
    ):
        return False
    combined = key_l + " " + mat_l
    return any(kw in combined for kw in BURNABLE_WOOD_KEYWORDS)


def ruler_whim_line():
    """Return a short dry ruler-whim comment (<= 36 cols)."""
    try:
        from world import dm_persona
        slug = dm_persona.active_slug()
        if slug in RULER_WHIM_LINES:
            return RULER_WHIM_LINES[slug]
    except Exception:
        pass
    return DEFAULT_WHIM_LINE


def stoke_campfire(char, item, now=None):
    """Consume burnable wood to flare the campfire and grant civic rep (with cooldown)."""
    room = getattr(char, "location", None)
    if not has_campfire(room):
        return False, "There is no campfire here."
    if item is None:
        return False, "Burn what on the fire?"
    if not is_burnable_wood(item):
        return False, "That will not burn well here."
    if getattr(item.db, "kept", False):
        return False, "Unkeep %s before burning it." % item.key[:20]

    now = time.time() if now is None else float(now)
    item_name = str(item.key)
    item.delete()

    last_at = getattr(char.db, "last_stoke_at", None)
    on_cd = last_at is not None and (now - float(last_at)) < STOKE_COOLDOWN_SECONDS

    lines = ["|yYou toss %s on the fire.|n" % item_name[:20]]
    lines.append("Sparks leap up in a warm flare.")
    if not on_cd:
        char.db.civic_reputation = int(getattr(char.db, "civic_reputation", 0) or 0) + 1
        char.db.last_stoke_at = now
        lines.append("|g%s|n" % ruler_whim_line())
    else:
        lines.append("The fire crackles appreciatively.")

    if room:
        room.msg_contents(
            "%s tosses %s onto the campfire." % (char.key, item_name),
            exclude=[char],
        )
    return True, "\n".join(lines)

import random

CAMPFIRE_TICK_LINES = (
    "The fire flickers merrily.",
    "The embers glow warmly.",
    "The flames crackle cozily.",
    "Sparks drift up from the coals.",
    "Warmth settles into your bones.",
    "A log pops softly in the hearth.",
    "Golden light dances over the stone.",
    "The campfire hums with gentle heat.",
    "A cozy wave of warmth washes over.",
    "Glowing coals hiss in the cool air.",
    "The fire snaps and brightens.",
    "Woodsmoke curls toward the sky.",
    "Amber embers pulse with quiet heat.",
    "The hearthfire eases your aches.",
    "Bright sparks swirl up and fade.",
    "The steady blaze warms your hands.",
    "A knot of pine crackles happily.",
    "Firelight chases the chill away.",
    "Warm ash shifts beneath the logs.",
    "Cozy heat radiates from the ring.",
    "The flames sway in a gentle draft.",
    "Dry kindling snaps with a warm glow.",
    "The embers sigh and glow brighter.",
    "Peaceful warmth lingers by the fire.",
)


def pick_campfire_tick_line(char=None, rng=None):
    """Pick a rotating warm campfire atmospheric line (<= 36 cols)."""
    rng = rng or random
    if char is not None:
        last = getattr(char.ndb, "_last_campfire_line", None)
        choices = [ln for ln in CAMPFIRE_TICK_LINES if ln != last] or list(CAMPFIRE_TICK_LINES)
        line = rng.choice(choices)
        char.ndb._last_campfire_line = line
        return line
    return rng.choice(CAMPFIRE_TICK_LINES)


def campfire_heal_amount(rng=None):
    """Random varied 5 to 15 HP healed per campfire regen tick."""
    rng = rng or random
    return rng.randint(5, 15)
