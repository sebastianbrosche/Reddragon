"""
Two Playable Kingdom-of-Loathing-Inspired Puzzle Rooms for HOLM (Wave F):

1. The Still Room:
   - Counterintuitive KoL 'do nothing' room.
   - Entering starts a quiet-wait clock. Loud fidgeting resets it with a snarky line.
   - Waiting quietly without acting for STILL_REQUIRED_SECONDS opens the hidden
     alabaster cache.

2. The Shattered Mirror Chamber:
   - Multi-solution puzzle with delayed consequences + UV-ink hint layer.
   - Riddle path: 'turn mirror east' (moonrise) then 'solve mirror wodahs' (reversed
     SHADOW, hinted in UV ink) opens the Archive Cache and grants Lunar Clarity.
   - Brute-force path: 'smash mirror' breaks the glass, opens the cache immediately,
     but inflicts Seven Moons' Luck (Cursed) and amuses the Sovereign.
"""

import time

from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

PUZZLE_TAG = "wavef_puzzle_id"
STILL_ROOM_ID = "kol_still_room"
MIRROR_ROOM_ID = "kol_shattered_mirror_chamber"
STILL_REQUIRED_SECONDS = 10.0


def _find(pid):
    found = search_object_by_tag(key=pid, category=PUZZLE_TAG)
    return found[0] if found else None


def _anchor_room():
    for tag_key, cat in (("I_15_26", "illium_id"), ("adv_guild_entrance", "iom_id")):
        found = search_object_by_tag(key=tag_key, category=cat)
        if found:
            return found[0]
    return None


def _upsert_exit(eid, key, aliases, source, dest):
    ex = _find(eid)
    if ex is None:
        ex = create_object(
            "typeclasses.exits.Exit",
            key=key,
            aliases=list(aliases),
            location=source,
            destination=dest,
        )
        ex.tags.add(eid, category=PUZZLE_TAG)
    else:
        ex.location = source
        ex.destination = dest
    return ex


def ensure_kol_puzzles():
    """Create and link The Still Room and The Shattered Mirror Chamber."""
    anchor = _anchor_room()

    still = _find(STILL_ROOM_ID)
    if still is None:
        still = create_object("typeclasses.rooms.Room", key="The Still Room")
        still.tags.add(STILL_ROOM_ID, category=PUZZLE_TAG)
    still.db.is_still_room = True
    still.db.desc = (
        "A hushed octagonal chamber of pale alabaster. Dust hangs completely motionless "
        "in the air. An unlabelled brass latch sits flush in the center pedestal, trembling "
        "whenever anyone fidgets. Carved over the arch: 'Those who hurry leave empty-handed. "
        "Stand still ('wait' or 'still') and do nothing.'"
    )
    still.db.uv_clue = "Faint violet script along the pedestal reads: 'Ten quiet seconds. Not a twitch.'"

    mirror = _find(MIRROR_ROOM_ID)
    if mirror is None:
        mirror = create_object("typeclasses.rooms.Room", key="The Shattered Mirror Chamber")
        mirror.tags.add(MIRROR_ROOM_ID, category=PUZZLE_TAG)
    mirror.db.is_mirror_chamber = True
    mirror.db.mirror_facing = mirror.db.mirror_facing or "north"
    mirror.db.desc = (
        "Ankle-deep harbor water laps around three silvered mirrors on brass stands. "
        "A half-submerged plaque reads: 'I show you the truth, but only backwards. "
        "Turn me to the moon and I show you the door.'\n"
        "You may |wturn mirror <dir>|n, |wsolve mirror <word>|n, or simply |wsmash mirror|n."
    )
    mirror.db.uv_clue = (
        "Ultraviolet ink gleams across the silver frame: 'The three moons rise in the EAST. "
        "Speak the reversed word of SHADOW (WODAHS) once the glass faces east.'"
    )

    if anchor is not None:
        _upsert_exit("ex_to_still", "stillroom", ["still room", "alabaster door"], anchor, still)
        _upsert_exit("ex_from_still", "out", ["leave", "back"], still, anchor)
        _upsert_exit("ex_to_mirror", "mirrorchamber", ["mirror chamber", "mirror room"], anchor, mirror)
        _upsert_exit("ex_from_mirror", "out", ["leave", "back"], mirror, anchor)

    return still, mirror


# ---------------------------------------------------------------------------
# THE STILL ROOM MECHANICS
# ---------------------------------------------------------------------------

def begin_still_wait(char, now=None):
    if char is None:
        return
    t = time.time() if now is None else float(now)
    char.db.still_room_since = t


def disturb_still_room(char):
    """Reset quiet timer when the player acts loudly in The Still Room."""
    if char is None or not getattr(getattr(char, "location", None), "db", None):
        return False, ""
    if not getattr(char.location.db, "is_still_room", False):
        return False, ""
    char.db.still_room_since = time.time()
    return True, (
        "The Still Room flinches at the commotion. The brass latch clicks firmly shut again, "
        "resetting your quiet wait."
    )


def check_still_room(char, required_seconds=STILL_REQUIRED_SECONDS, now=None):
    if char is None or char.location is None or not getattr(char.location.db, "is_still_room", False):
        return False, "You are not in The Still Room."
    t = time.time() if now is None else float(now)
    since = float(getattr(char.db, "still_room_since", 0) or 0)
    if since <= 0:
        char.db.still_room_since = t
        return False, (
            "You fold your hands and stand completely still. Wait quietly for %d seconds, "
            "then type 'still' again without fidgeting." % int(required_seconds)
        )
    elapsed = t - since
    if elapsed < float(required_seconds):
        rem = max(1, int(round(float(required_seconds) - elapsed)))
        return False, (
            "The dust has almost settled... hold still for about %d more second(s)." % rem
        )

    char.db.still_room_since = t
    solved = bool(getattr(char.db, "solved_still_room", False))
    char.db.solved_still_room = True
    reward_coins = 40 if not solved else 10
    char.db.coins = int(getattr(char.db, "coins", 0) or 0) + reward_coins
    try:
        from world import kings_grace
        kings_grace.record_whim_action(char, "solve_still_room")
    except Exception:
        pass
    return True, (
        "|gSilence wins. With a soft chime, the alabaster pedestal slides open, revealing a hidden "
        "cache of %d copper and a quiet sense of triumph!|n" % reward_coins
    )


# ---------------------------------------------------------------------------
# THE SHATTERED MIRROR CHAMBER MECHANICS
# ---------------------------------------------------------------------------

def turn_mirror(char, direction):
    if char is None or char.location is None or not getattr(char.location.db, "is_mirror_chamber", False):
        return False, "There is no puzzle mirror here."
    d = str(direction or "").strip().lower()
    if d not in ("north", "south", "east", "west"):
        return False, "Turn the mirror north, south, east, or west."
    char.location.db.mirror_facing = d
    if d == "east":
        return True, (
            "|cYou pivot the silvered mirror EAST toward the moonrise.|n Pale moonlight catches "
            "the glass, revealing a reversed shadow-script: 'WODAHS'."
        )
    return True, (
        "You turn the mirror %s. Only dim harbor ripples stare back. Try turning it toward the moonrise." % d
    )


def solve_mirror(char, word):
    if char is None or char.location is None or not getattr(char.location.db, "is_mirror_chamber", False):
        return False, "There is no mirror riddle here."
    facing = str(getattr(char.location.db, "mirror_facing", "north") or "north").lower()
    if facing != "east":
        return False, "The mirror is facing %s instead of the moonrise (east). Turn it first." % facing
    w = str(word or "").strip().lower()
    if w != "wodahs":
        return False, (
            "The glass ripples and rejects '%s'. (Hint: look at the mirror once it faces east, "
            "or toggle Ultraviolet Sight.)" % word
        )
    char.db.solved_mirror_riddle = True
    char.db.lunar_clarity_until = time.time() + 300.0
    char.db.coins = int(getattr(char.db, "coins", 0) or 0) + 55
    return True, (
        "|g'WODAHS!' The silvered glass parts like water, opening the Archive Cache (+55 copper) "
        "and bathing you in Lunar Clarity (+precision for 5 minutes)!|n"
    )


def smash_mirror(char):
    if char is None or char.location is None or not getattr(char.location.db, "is_mirror_chamber", False):
        return False, "There is no mirror here to smash."
    char.db.smashed_mirror_chamber = True
    char.db.mirror_cursed_until = time.time() + 600.0
    char.db.coins = int(getattr(char.db, "coins", 0) or 0) + 55
    try:
        from world import kings_grace
        kings_grace.record_whim_action(char, "smash_mirror")
    except Exception:
        pass
    return True, (
        "|RCRASH! You smash the silvered mirror to splinters!|n The Archive Cache pops open "
        "immediately (+55 copper), but Seven Moons' Luck (Cursed) settles onto your shoulders "
        "for 10 minutes. Somewhere, the Sovereign applauds your brute-force elegance."
    )
