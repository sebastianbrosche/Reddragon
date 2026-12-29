"""
Saved speedwalk routes and repeated-path hints (29 Dec 2026).

  dir <word> <path>   save a route, e.g. dir bank n,n,e,2w
  dir                 list saved routes
  dir del <word>      delete a route
  <word>              walk the saved route (speedwalk rules, EP per step)

Routes are stored per character in db.saved_paths, capped at 30.
"""

import random
import re

MAX_PATHS = 30
NAME_RE = re.compile(r"^[a-z][a-z0-9_]{1,15}$")

REPEAT_MIN_STEPS = 4
REPEAT_MAX_STEPS = 12
REPEAT_TIMES = 3
HISTORY_LEN = 80

REPEAT_HINTS = (
    "It seems like you're walking the same path over and over. Did you know you can type spw <path>, or save it with dir <word> <path>?",
    "That path again. Your boots know it by heart. Try spw <path>, or save it: dir <word> <path>.",
    "You have walked that route three times by hand. spw <path> walks it in one line.",
    "Same road, same steps, same tired feet. Save it with dir <word> <path>.",
    "The cobbles are getting bored of you. Type spw <path> instead.",
    "Three trips down the same path. dir <word> <path> saves it, then type <word>.",
    "You seem fond of that route. spw <path> does it faster.",
    "Walking in circles is a lifestyle. Or type spw <path>.",
    "That route again? Save it: dir bank n,n,e,2w. Then just type bank.",
    "Your feet filed a complaint. Use spw <path>, or dir <word> <path>.",
    "Same path, third time. Speedwalk it with spw <path>.",
    "You could be fighting instead. Save the route: dir <word> <path>.",
    "The path remembers you. Remember spw <path>.",
    "Repeating steps by hand is noble and slow. Try spw <path>.",
    "Three identical walks. dir <word> <path> would save you the typing.",
    "Even the rats noticed you pacing. spw <path> helps.",
    "That route is now a habit. Save it with dir <word> <path>.",
    "One line beats twelve steps. Type spw <path>.",
    "You walked that again. spw <path>, or dir <word> <path>.",
    "A shortcut for your shortcut: dir <word> <path>.",
    "Same path thrice. The realm suggests spw <path>.",
    "Save your thumbs. dir <word> <path>, then type <word>.",
)


def paths_of(char):
    raw = getattr(char.db, "saved_paths", None) or {}
    return dict(raw)


def parse_path(text):
    """Return steps list if text is a valid speedwalk path, else None."""
    from commands import speedwalk as sw
    from commands.movement import SHORT_TO_DIRECTION

    text = (text or "").strip()
    if not text:
        return None
    chain = sw.parse_speedwalk_chain(text)
    if chain is not None:
        return chain
    parsed = sw.parse_speedwalk(text)
    if parsed is not None:
        direction, count, counted = parsed
        return [(direction, count if counted else 1)]
    d = SHORT_TO_DIRECTION.get(text.lower())
    if d and d not in ("in", "out"):
        return [(d, 1)]
    return None


def name_problem(char, word):
    """Return why a route name is not allowed, or None."""
    from commands.movement import SHORT_TO_DIRECTION

    low = (word or "").lower()
    if not NAME_RE.match(low):
        return "Route names are 2 to 16 letters or digits, starting with a letter."
    if low in SHORT_TO_DIRECTION or low in ("in", "out", "spw", "dir"):
        return "'%s' is a direction or movement command." % low
    try:
        cmdset = char.cmdset.current
        for cmd in cmdset.commands:
            names = [str(cmd.key).lower()] + [str(a).lower() for a in (cmd.aliases or [])]
            if low in names:
                return "'%s' is already the command '%s'." % (low, cmd.key)
    except Exception:
        pass
    try:
        from commands.aliases import get_aliases

        if low in {k.lower() for k in (get_aliases(char) or {})}:
            return "'%s' is one of your saved shortcuts." % low
    except Exception:
        pass
    loc = getattr(char, "location", None)
    if loc is not None:
        for ex in loc.exits:
            names = [(ex.key or "").lower()] + [a.lower() for a in ex.aliases.all()]
            if low in names:
                return "'%s' is an exit here." % low
    return None


def save_path(char, word, path):
    low = (word or "").strip().lower()
    problem = name_problem(char, low)
    paths = paths_of(char)
    if problem and low not in paths:
        return False, problem
    if parse_path(path) is None:
        return False, "That is not a speedwalk path. Example: dir bank n,n,e,2w"
    if low not in paths and len(paths) >= MAX_PATHS:
        return False, "You already have %d saved routes. Delete one with dir del <word>." % MAX_PATHS
    paths[low] = (path or "").strip()
    char.db.saved_paths = paths
    char.db.used_dir = True
    return True, "Saved route '%s': %s" % (low, paths[low])


def delete_path(char, word):
    low = (word or "").strip().lower()
    paths = paths_of(char)
    if low not in paths:
        return "You have no saved route called '%s'." % low
    del paths[low]
    char.db.saved_paths = paths
    return "Deleted route '%s'." % low


def list_paths(char):
    paths = paths_of(char)
    if not paths:
        return "No saved routes.\nSave one: dir bank n,n,e,2w\nThen type bank to walk it."
    lines = ["Saved routes (%d of %d):" % (len(paths), MAX_PATHS)]
    for k in sorted(paths):
        lines.append("  %-10s %s" % (k, paths[k]))
    lines.append("Delete: dir del <word>")
    return "\n".join(lines)


def try_walk_saved(char, raw):
    """If raw is a saved route name, walk it. Returns True if handled."""
    word = (raw or "").strip().lower()
    if not word or " " in word:
        return False
    paths = paths_of(char)
    if word not in paths:
        return False
    from commands import speedwalk as sw

    steps = parse_path(paths[word])
    if not steps:
        char.msg("Saved route '%s' is broken." % word)
        return True
    char.msg("You follow your route '%s': %s" % (word, paths[word]))
    char.ndb.saved_path_walking = True
    try:
        if len(steps) == 1:
            sw.run_speedwalk(char, steps[0][0], steps[0][1], counted=steps[0][1] > 1, allow_revisit=True)
        else:
            sw.run_speedwalk_chain(char, steps)
    finally:
        char.ndb.saved_path_walking = False
    return True


# ------------------------------------------------------- repetition hint


def record_step(char, direction):
    if getattr(char.ndb, "saved_path_walking", False) or getattr(char.ndb, "speedwalking", False):
        return None
    hist = list(getattr(char.ndb, "step_history", None) or [])
    hist.append(direction)
    char.ndb.step_history = hist[-HISTORY_LEN:]
    return check_repeat(char)


def _occurrences(hist, seq):
    n = len(seq)
    count = 0
    i = 0
    while i + n <= len(hist):
        if hist[i:i + n] == seq:
            count += 1
            i += n
        else:
            i += 1
    return count


def check_repeat(char, rng=None):
    if getattr(char.db, "used_dir", False):
        return None
    from world import gnosis_voice

    if not gnosis_voice.in_realm(char) or gnosis_voice._muted(char):
        return None
    hist = list(getattr(char.ndb, "step_history", None) or [])
    hinted = set(getattr(char.db, "repeat_hinted", None) or [])
    for n in range(REPEAT_MAX_STEPS, REPEAT_MIN_STEPS - 1, -1):
        if len(hist) < n * REPEAT_TIMES:
            continue
        seq = hist[-n:]
        key = ",".join(seq)
        if key in hinted:
            continue
        if _occurrences(hist, seq) >= REPEAT_TIMES:
            hinted.add(key)
            char.db.repeat_hinted = sorted(hinted)
            line = "Gnosis [|cnewbie|n]: " + (rng or random).choice(REPEAT_HINTS)
            gnosis_voice.deliver(char, line, important=False, kind="path")
            return line
    return None
