"""
Gentle first steps for people who have never played a text game (31 Dec 2026).

  - short one-line hints after creation: race pick, look, exits, get,
    inventory, talking, consider, kill, and reading the prompt
  - each hint goes away once the player has used that command
  - hints off / hints on toggle
  - plain-English phrasings mapped to real commands (go north, walk n,
    pick up sword, look at rat)
  - "Did you mean north?" for typos
  - a plain-English help newbie page

State lives on Attributes:
  db.first_steps_active   True for characters created after this shipped
  db.first_steps_done     list of learned hint ids
  db.first_steps_shown    dict hint id -> times shown
  db.first_steps_off      True when the player typed hints off

Hooks are installed at runtime by install(), called from the command
parser module, so no other module needs editing.
"""

import difflib
import random
import re

MAX_SHOWS = 3

# ---------------------------------------------------------------- hint pools
# Every line is plain text and at most 38 characters.

WELCOME_LINES = (
    "Welcome. No experience needed here.",
    "Welcome. You cannot break this.",
    "Welcome. The rats can wait for you.",
    "Welcome. Typing is the whole game.",
    "Welcome. Confusion is normal here.",
    "Welcome. Heroes began with look too.",
    "Welcome. No buttons, just words.",
    "Welcome. The realm is patient. Mostly.",
    "Welcome. Read, type, see what happens.",
    "Welcome. Mistakes cost only pride.",
    "Welcome. Small words do big things.",
    "Welcome. You are new. So was everyone.",
    "Welcome. Curiosity is the best weapon.",
    "Welcome. Slowly. The loot will wait.",
    "Welcome. A calm game for typists.",
    "Welcome. Nobody is timing you.",
    "Welcome. Try things. It is only words.",
    "Welcome. The world answers typing.",
    "Welcome. Start small. Type look.",
    "Welcome. Lost is a fine start.",
    "Welcome. Your keyboard is your sword.",
    "Welcome. Breathe. Then type something.",
)

HINTS = {
    "race": (
        "New here? Type look human.",
        "Type pick human, then accept.",
        "Curious? Type look dwarf.",
        "Type pick elf, then accept.",
        "Stuck? pick human, then accept.",
    ),
    "look": (
        "Type look to see the room around you.",
        "Start simple. Type look.",
        "Curious what is here? Type look.",
        "Type look to read this place again.",
        "Lost already? Type look. It helps.",
    ),
    "move": (
        "See Exits? Type one, like north or n.",
        "To walk, type an exit, like east or e.",
        "Type an exit name, like south.",
        "Exits are doors. Type one to walk.",
        "Try typing west, or just w, to walk.",
    ),
    "get": (
        "On the ground? Type get <item>.",
        "Pick things up with get <item>.",
        "Item lying there? Type get <item>.",
        "Type get <item> to put it in your bag.",
    ),
    "inventory": (
        "Type inventory or i to see your bag.",
        "What do you carry? Type inventory.",
        "Type i to check what you are carrying.",
        "Your bag answers to inventory.",
    ),
    "talk": (
        "Someone is here. Try talk <name>.",
        "People talk back. Try talk <name>.",
        "Try talk <name> to speak with someone.",
        "Say hello properly: talk <name>.",
    ),
    "consider": (
        "Before fights: consider <monster>.",
        "Size up a foe: consider <monster>.",
        "Dangerous? Type consider <monster>.",
        "Wise fighters type consider <monster>.",
    ),
    "kill": (
        "Feeling brave? Type kill <monster>.",
        "To fight, type kill <monster>.",
        "Type kill <monster> to start a fight.",
        "Try kill <monster> to start a fight.",
    ),
    "prompt": (
        "Type prompt to see your health and XP.",
        "Curious how hurt you are? Type prompt.",
        "Type prompt to read your health line.",
        "Your health and XP: type prompt.",
    ),
}

HINT_TAIL = "Type hints off to hide these tips."
PROMPT_EXPLANATION = (
    "Reading the prompt: hp is your health, shown as current/maximum. "
    "sp is spell points. tnl is your progress toward the next level. "
    "[SAFE] means you are safe here. [WILD], [PARTY] and [LAIR] are places "
    "where monsters may attack."
)

LEARNED = {
    "look": ("look", "l", "examine", "inspect"),
    "move": (),
    "get": ("get", "take", "grab", "ga", "loot"),
    "inventory": ("inventory", "i", "inv", "equipment", "eq"),
    "talk": ("talk", "greet", "hail", "ask", "speak", "say"),
    "consider": ("consider", "con"),
    "kill": ("kill", "k", "ka", "attack"),
    "prompt": ("prompt", "tnl", "score", "sc"),
    "race": ("pick", "accept", "choose"),
}

DIRECTIONS = {
    "north": "north", "n": "north",
    "south": "south", "s": "south",
    "east": "east", "e": "east",
    "west": "west", "w": "west",
    "northeast": "northeast", "ne": "northeast",
    "northwest": "northwest", "nw": "northwest",
    "southeast": "southeast", "se": "southeast",
    "southwest": "southwest", "sw": "southwest",
    "up": "up", "u": "up",
    "down": "down", "d": "down",
    "in": "in", "out": "out",
    "inside": "in", "outside": "out",
}

MOVE_VERBS = ("go", "walk", "head", "move", "run", "travel", "proceed", "step", "climb")

# ---------------------------------------------------------------- helpers


def _is_player(char):
    if char is None or not hasattr(char, "db"):
        return False
    if getattr(char.db, "is_monster", False):
        return False
    return hasattr(char, "contents_get") or hasattr(char, "sessions")


def _in_hall(char):
    try:
        from world.character_creation import in_hall

        return in_hall(char.location)
    except Exception:
        return False


def active(char):
    return bool(getattr(char.db, "first_steps_active", False)) and not bool(
        getattr(char.db, "first_steps_off", False)
    )


def mark_new(char):
    try:
        if _is_player(char) and getattr(char.db, "first_steps_active", None) is None:
            char.db.first_steps_active = True
    except Exception:
        pass


def _done(char):
    return list(getattr(char.db, "first_steps_done", None) or [])


def _room_objects(char):
    room = getattr(char, "location", None)
    if room is None:
        return []
    try:
        return [o for o in room.contents if o != char and o.destination is None]
    except Exception:
        return []


def _has_item(char):
    try:
        from commands.equipment import takeable_in_room

        return any(not getattr(o.db, "is_monster", False) for o in takeable_in_room(char))
    except Exception:
        return False


def _has_monster(char):
    return any(getattr(o.db, "is_monster", False) for o in _room_objects(char))


def _has_person(char):
    for o in _room_objects(char):
        if getattr(o.db, "is_monster", False):
            continue
        if o.has_account:
            continue
        if getattr(o, "destination", None) is not None:
            continue
        # NPCs are characters without accounts
        if o.is_typeclass("typeclasses.characters.Character", exact=False):
            return True
    return False


def _short_name(obj):
    name = re.sub(r"\|.", "", str(getattr(obj, "key", "") or ""))
    name = name.split(",")[0].strip().lower()
    words = [w for w in re.findall(r"[a-z]+(?:'[a-z]+)?", name)]
    return words


def _context(char, hid):
    """Return a concrete command for something actually in the room, if any."""
    try:
        if hid == "move" and char.location:
            for ex in char.location.exits:
                if ex.key and ex.access(char, "view") and not getattr(ex.db, "hidden_shop", None):
                    return ex.key.lower()
        objs = _room_objects(char)
        if hid == "get":
            from commands.equipment import takeable_in_room

            for o in takeable_in_room(char):
                if getattr(o.db, "is_monster", False):
                    continue
                words = _short_name(o)
                if words:
                    return words[-1]
        elif hid in ("consider", "kill"):
            for o in objs:
                if getattr(o.db, "is_monster", False):
                    words = _short_name(o)
                    if words:
                        return words[-1]
        elif hid == "talk":
            for o in objs:
                if getattr(o.db, "is_monster", False) or o.has_account:
                    continue
                if o.is_typeclass("typeclasses.characters.Character", exact=False):
                    words = _short_name(o)
                    if words:
                        return words[0]
    except Exception:
        pass
    return None


def next_hint(char):
    done = set(_done(char))
    if _in_hall(char):
        return None if "race" in done else "race"
    order = ["look", "move"]
    if _has_item(char):
        order.append("get")
    if "get" in done:
        order.append("inventory")
    if _has_monster(char):
        order.extend(["consider", "kill"])
    if _has_person(char):
        order.append("talk")
    order.extend(["inventory", "get", "talk", "consider", "kill", "prompt"])
    shown = dict(getattr(char.db, "first_steps_shown", None) or {})
    remaining = [hid for hid in order if hid not in done]
    for hid in remaining:
        if int(shown.get(hid, 0) or 0) < MAX_SHOWS:
            return hid
    return None


def hint_line(char, hid, rng=None):
    pool = HINTS.get(hid) or ()
    if not pool:
        return None
    shown = dict(getattr(char.db, "first_steps_shown", None) or {})
    count = int(shown.get(hid, 0) or 0)
    if count >= MAX_SHOWS:
        return None
    shown[hid] = count + 1
    char.db.first_steps_shown = shown
    line = (rng or random).choice(pool)
    if hid == "move":
        ex = _context(char, "move")
        if ex:
            concrete = "Try typing %s to walk that way." % ex
            if len(concrete) <= 38:
                line = concrete
    for token in ("<item>", "<name>", "<monster>"):
        if token in line:
            target = _context(char, hid)
            if target:
                concrete = line.replace(token, target)
                if len(concrete) <= 38:
                    line = concrete

    if sum(int(v or 0) for k, v in shown.items() if k in HINTS) == 1:
        line = line + "\n" + HINT_TAIL
    return line


def note_input(char, raw):
    """Mark hint ids learned from what the player typed."""
    text = rewrite_plain_english(raw or "") if isinstance(raw, str) else ""
    text = (text or "").strip().lower()
    if not text:
        return
    first = text.split()[0]
    done = _done(char)
    changed = False
    if first in DIRECTIONS or text in DIRECTIONS:
        if "move" not in done:
            done.append("move")
            changed = True
    for hid, verbs in LEARNED.items():
        if first in verbs and hid not in done:
            done.append(hid)
            changed = True
    from world.first_steps_pacing import note_input as room_input

    for hid in room_input(char, text):
        if hid not in done:
            done.append(hid)
            changed = True
    if changed:
        char.db.first_steps_done = done


def after_command(char, raw):
    if not _is_player(char) or not getattr(char.db, "first_steps_active", False):
        return
    from world import first_steps_pacing as pacing

    note_input(char, raw)
    if not active(char):
        char.ndb.first_steps_pending = None
        char.ndb.first_steps_from_shrine = False
        return
    text = (raw or "").strip().lower()
    if text in ("hints", "hint", "tips") or text.startswith(("hints ", "hint ", "tips ", "quit")):
        char.ndb.first_steps_pending = None
        return
    if text in ("prompt", "tnl", "prompt on") and not char.db.first_steps_prompt_explained:
        char.db.first_steps_prompt_explained = True
        char.msg(PROMPT_EXPLANATION)
    # Ordinary hints arrive on the two-minute timer. Only a new room gives
    # an immediate hint, after the room description.
    pacing.ensure_ticker()
    pacing.flush(char)


def _safe_after(result, char, raw):
    try:
        if getattr(char, "pk", None):
            after_command(char, raw)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    return result


def after_result(char, raw, res):
    """Send the hint after the command finishes, including async commands."""
    from twisted.internet.defer import Deferred
    from twisted.python.failure import Failure

    if isinstance(res, Deferred):
        def done(result):
            if isinstance(result, Failure):
                return result
            return _safe_after(result, char, raw)
        return res.addBoth(done)
    _safe_after(None, char, raw)
    return res


def live_input(session, args, kwargs, handler):
    """Real client input goes straight to Evennia's command handler, so it
    never passes through Character.execute_cmd. Track it here instead."""
    raw = args[0] if args else None
    char = getattr(session, "puppet", None) if getattr(session, "logged_in", False) else None
    try:
        track = bool(
            isinstance(raw, str) and raw.strip() and char is not None
            and _is_player(char) and getattr(char.db, "first_steps_active", False)
        )
    except Exception:
        track = False
    if not track:
        return handler(session, *args, **kwargs)
    install()
    # Capture the Deferred returned by the command handler for this input.
    from evennia.server import inputfuncs as base_inputfuncs

    captured = []
    current = base_inputfuncs.cmdhandler

    def capture(*a, **kw):
        d = current(*a, **kw)
        captured.append(d)
        return d

    char.ndb._first_steps_live = True
    base_inputfuncs.cmdhandler = capture
    try:
        res = handler(session, *args, **kwargs)
    except Exception:
        char.ndb._first_steps_live = False
        raise
    finally:
        base_inputfuncs.cmdhandler = current

    from twisted.internet.defer import Deferred
    from twisted.python.failure import Failure

    def finish(result=None):
        char.ndb._first_steps_live = False
        if not isinstance(result, Failure):
            _safe_after(None, char, raw)
        return result

    if captured and isinstance(captured[0], Deferred):
        captured[0].addBoth(finish)
    else:
        finish()
    return res


def on_puppet(char):
    if not _is_player(char):
        return
    # Characters still in creation when this ships are new players too.
    if getattr(char.db, "first_steps_active", None) is None:
        try:
            from world import races

            if races.is_unchosen(char) or _in_hall(char):
                char.db.first_steps_active = True
        except Exception:
            pass
    if not active(char):
        return
    from world import first_steps_pacing as pacing

    pacing.ensure_ticker()
    pacing.remember_current(char)
    if getattr(char.ndb, "first_steps_welcomed", False):
        return
    char.ndb.first_steps_welcomed = True
    if pacing.ready(char):
        pacing.start_cooldown(char)
    char.db.first_steps_paced = True
    if _done(char) and not _in_hall(char):
        return
    hid = next_hint(char)
    lines = [random.choice(WELCOME_LINES)]
    if hid:
        line = hint_line(char, hid)
        if line:
            lines.append(line)
            char.ndb.first_steps_last = hid
            pacing.start_cooldown(char)
    char.msg("\n".join(lines))


def toggle_text(char, arg):
    arg = (arg or "").strip().lower()
    if arg in ("off", "hide", "stop", "disable"):
        char.db.first_steps_off = True
        if getattr(char.db, "party_hints_off", None) is not None:
            char.db.party_hints_off = None
        char.ndb.first_steps_pending = None
        return "Hints are off. Type hints on to bring them back."
    if arg in ("on", "show", "start", "enable"):
        was_off = bool(char.db.first_steps_off)
        char.db.first_steps_off = False
        if getattr(char.db, "party_hints_off", None) is not None:
            char.db.party_hints_off = None
        if was_off:
            from world import first_steps_pacing as pacing

            pacing.start_cooldown(char)
        if not getattr(char.db, "first_steps_active", False):
            char.db.first_steps_active = True
        from world import first_steps_pacing as pacing

        pacing.ensure_ticker()
        return "Hints are on. They stop once you use each command."
    state = "off" if not active(char) else "on"
    lines = ["Hints are %s. Usage: hints off, hints on." % state]
    if active(char):
        hid = next_hint(char)
        if hid:
            pool = HINTS.get(hid) or ()
            if pool:
                lines.append(pool[0])
        else:
            lines.append("You have learned every first step. Well typed.")
    return "\n".join(lines)


# ---------------------------------------------------------------- phrasing

_ART = r"(?:the|a|an|some|my)\s+"


def _strip_article(text):
    return re.sub(r"^" + _ART, "", text.strip(), flags=re.I)


_SKIP_PREFIX = ("say ", "'", '"', "emote ", "pose ", ":", ";", "wiz ", "@", "alias ")


def rewrite_plain_english(raw):
    """Map common plain-English phrasings to real commands. Returns raw if none."""
    if not raw or not isinstance(raw, str):
        return raw
    text = raw.strip()
    low = text.lower()
    if not text or low.startswith(_SKIP_PREFIX):
        return raw

    if low.rstrip("?.!") in (
        "what am i carrying", "what do i have", "what am i holding",
        "show inventory", "my inventory", "check inventory", "show my bag",
        "what is in my bag", "what's in my bag",
    ):
        return "inventory"
    if low.rstrip("?.!") in ("where am i", "look around", "look about", "what is here", "what's here"):
        return "look"
    if low.rstrip("?.!") in ("what can i do", "what do i do", "help me", "i am lost", "i'm lost", "im lost"):
        return "help newbie"

    m = re.match(r"^(\w+)\s+(?:to\s+(?:the\s+)?|towards?\s+(?:the\s+)?|the\s+)?(\w+)\s*[.!]?$", low)
    if m and m.group(1) in MOVE_VERBS and m.group(2) in DIRECTIONS:
        return DIRECTIONS[m.group(2)]

    m = re.match(r"^(?:look|stare|glance|gaze)\s+(?:at|around at|upon)\s+(.+)$", text, re.I)
    if m:
        return "look " + _strip_article(m.group(1))
    m = re.match(r"^(?:examine|inspect)\s+(.+)$", text, re.I)
    if m:
        return "look " + _strip_article(m.group(1))

    m = re.match(r"^pick\s+up\s+(.+)$", text, re.I)
    if m:
        return "get " + _strip_article(m.group(1))
    m = re.match(r"^pick\s+(?!up\b)(.+)\s+up$", text, re.I)
    if m:
        return "get " + _strip_article(m.group(1))
    m = re.match(r"^(?:grab|take)\s+(?:up\s+)?(.+)$", text, re.I)
    if m and m.group(1).strip().lower() not in ("",):
        return "get " + _strip_article(m.group(1))

    m = re.match(r"^(?:talk|speak|chat)\s+(?:to|with)\s+(.+)$", text, re.I)
    if m:
        return "talk " + _strip_article(m.group(1))

    m = re.match(r"^(?:fight|hit|slay|attack)\s+(?:the\s+|a\s+|an\s+)?(.+)$", text, re.I)
    if m and low.split()[0] in ("fight", "hit", "slay"):
        return "kill " + m.group(1).strip()

    m = re.match(r"^(?:put on|don)\s+(.+)$", text, re.I)
    if m:
        return "wear " + _strip_article(m.group(1))
    return raw


# ---------------------------------------------------------------- typos

DID_YOU_MEAN = (
    "Did you mean %s?",
    "Did you mean %s? The realm is guessing.",
    "Perhaps you meant %s?",
    "Did you mean %s? Close enough to ask.",
    "Maybe you meant %s?",
    "Did you mean %s? Spelling is a journey.",
)

EXTRA_WORDS = (
    "look", "inventory", "score", "prompt", "kill", "consider", "get", "talk",
    "loot", "warp", "help", "newbie", "hints", "who", "say", "wear", "wield",
    "drop", "buy", "sell", "list", "map", "where", "accept", "roll", "quit",
    "flee", "rest", "eat", "drink", "fountain", "checklist", "equipment",
)


def _known_words(char):
    words = set(DIRECTIONS.keys()) | set(EXTRA_WORDS)
    try:
        for cmd in char.cmdset.current.commands:
            key = (cmd.key or "").lower()
            if key and not key.startswith(("@", "_", "__")) and " " not in key and len(key) > 1:
                if cmd.access(char, "cmd"):
                    words.add(key)
            for a in cmd.aliases or []:
                a = (a or "").lower()
                if a and len(a) > 2 and " " not in a and not a.startswith(("@", "_")):
                    words.add(a)
    except Exception:
        pass
    try:
        for ex in char.location.exits:
            if getattr(ex.db, "hidden_shop", None):
                continue
            words.add((ex.key or "").lower())
            for a in ex.aliases.all():
                words.add(a.lower())
    except Exception:
        pass
    words.discard("")
    return words


def suggest(char, raw):
    text = (raw or "").strip().lower()
    if not text or not _is_player(char):
        return None
    first = text.split()[0]
    if len(first) < 2 or first.startswith(("@",)):
        return None
    words = _known_words(char)
    if first in words:
        return None
    cutoff = 0.6 if len(first) <= 3 else 0.7
    matches = difflib.get_close_matches(first, sorted(words), n=1, cutoff=cutoff)
    if not matches:
        return None
    best = matches[0]
    if best in DIRECTIONS:
        best = DIRECTIONS[best] if len(best) > 2 else best
    rest = text[len(first):].strip()
    guess = (best + " " + rest).strip()
    return random.choice(DID_YOU_MEAN) % guess


# ---------------------------------------------------------------- help page

NEWBIE_HELP = (
    "HOLM FOR FIRST-TIME PLAYERS",
    "",
    "You type short commands.",
    "The world answers in words.",
    "",
    "look: describe the room you are in.",
    "north, south, east, west: walk out.",
    "Short forms work too: n, s, e, w.",
    "get <item>: pick something up.",
    "inventory (or i): see what you carry.",
    "talk <name>: speak with a person.",
    "consider <monster>: how dangerous?",
    "kill <monster>: start a fight.",
    "loot: take what a fallen monster left.",
    "prompt: show your health and progress.",
    "warp: return to the Adventurers Guild.",
    "",
    "Plain English works too:",
    "go north, pick up sword, look at rat.",
    "Misspelled a command?",
    "The game suggests the closest one.",
    "",
    "hints off: hide the beginner tips.",
    "hints on: bring them back.",
    "newbie: your checklist of tasks.",
)


def newbie_help_text():
    lines = list(NEWBIE_HELP)
    from world import newbie_rotation as nr
    if nr.active():
        lines.extend([
            "",
            "Gnosis hunting grounds now open:",
        ])
        lines.extend(nr.short_area_list())
        lines.extend([
            "warp, se, e takes you to Gnosis.",
            "These portals change at each reboot.",
        ])
    return "\n".join(lines)


# ---------------------------------------------------------------- install

_INSTALLED = False
_DONE = set()


def install():
    """Install hooks once each. Retries parts that were not importable yet."""
    global _INSTALLED
    _install_extra()
    if _INSTALLED:
        return
    if {"character", "nomatch", "help"} <= _DONE:
        _INSTALLED = True
        return
    from evennia.utils import logger

    try:
        from typeclasses.characters import Character

        orig_exec = Character.execute_cmd
        if not getattr(orig_exec, "_first_steps", False):
            def execute_cmd(self, raw_string="", session=None, _orig=orig_exec, **kwargs):
                res = _orig(self, raw_string=raw_string, session=session, **kwargs)
                try:
                    if not getattr(self.ndb, "_first_steps_live", False):
                        after_result(self, raw_string, res)
                except Exception:
                    logger.log_trace()
                return res

            execute_cmd._first_steps = True
            Character.execute_cmd = execute_cmd

        orig_create = Character.at_object_creation
        if not getattr(orig_create, "_first_steps", False):
            def at_object_creation(self, _orig=orig_create, *a, **kw):
                res = _orig(self, *a, **kw)
                mark_new(self)
                return res

            at_object_creation._first_steps = True
            Character.at_object_creation = at_object_creation

        orig_puppet = Character.at_post_puppet
        if not getattr(orig_puppet, "_first_steps", False):
            def at_post_puppet(self, _orig=orig_puppet, *a, **kw):
                res = _orig(self, *a, **kw)
                try:
                    on_puppet(self)
                except Exception:
                    logger.log_trace()
                return res

            at_post_puppet._first_steps = True
            Character.at_post_puppet = at_post_puppet
        _DONE.add("character")
    except Exception:
        logger.log_trace()

    try:
        from commands.nomatch import CmdReddragonNoMatch

        orig_nomatch = CmdReddragonNoMatch.func
        if not getattr(orig_nomatch, "_first_steps", False):
            def nomatch_func(self, _orig=orig_nomatch):
                caller = self.caller
                character = caller
                if not hasattr(caller, "contents_get"):
                    character = getattr(self, "character", None) or caller
                raw = self.raw_string or ""
                suggestion = None
                try:
                    suggestion = suggest(character, raw)
                except Exception:
                    suggestion = None
                _orig(self)
                if suggestion and getattr(character.ndb, "cmd_failed", False):
                    caller.msg(suggestion)

            nomatch_func._first_steps = True
            CmdReddragonNoMatch.func = nomatch_func
        _DONE.add("nomatch")
    except (ImportError, AttributeError):
        pass
    except Exception:
        logger.log_trace()

    try:
        from commands.smart_help import CmdSmartHelp

        orig_help = CmdSmartHelp.func
        if not getattr(orig_help, "_first_steps", False):
            def help_func(self, _orig=orig_help):
                topic = (self.args or "").strip().lower()
                if topic in ("newbie", "new player", "new players", "first steps", "hints", "beginner", "start here"):
                    self.caller.msg(newbie_help_text())
                    return
                return _orig(self)

            help_func._first_steps = True
            CmdSmartHelp.func = help_func
        _DONE.add("help")
    except (ImportError, AttributeError):
        pass
    except Exception:
        logger.log_trace()


def _install_extra():
    if "benefit_asides" not in _DONE:
        try:
            from world import benefit_asides

            benefit_asides.install()
            _DONE.add("benefit_asides")
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
    if "pacing" in _DONE and "level_up" in _DONE:
        try:
            from world import first_steps_pacing as pacing

            pacing.ensure_ticker()
        except Exception:
            pass
        return
    from evennia.utils import logger

    if "pacing" not in _DONE:
        try:
            from world import first_steps_pacing as pacing

            pacing.install()
            _DONE.add("pacing")
        except (ImportError, AttributeError):
            pass
        except Exception:
            logger.log_trace()
    if "level_up" not in _DONE:
        try:
            from world import level_up_cheers

            level_up_cheers.install()
            _DONE.add("level_up")
        except (ImportError, AttributeError):
            pass
        except Exception:
            logger.log_trace()
