"""
Short benefit asides during a new character's first session.

Each aside is an unlabeled system line, shown once. Their state lives in
the character's Evennia attribute "benefit_asides".
"""

import functools
import time

from evennia.contrib.game_systems.cooldowns import CooldownHandler
from evennia.utils import logger

ATTR = "benefit_asides"
COLOR = "|154"  # light aqua, #5FFFD7, distinct from the cyan learning banner
SPACING = 180
GRACE = 120

ASIDES = {
    "open": (
        "Yes, this is a game. Surprising, we know. It also gives your mind some exercise. "
        "The curtain closes. Welcome to Valenholm."
    ),
    "spatial": (
        "There is no map here, so build one in your head. Remembering the way trains spatial memory "
        "and navigation, which GPS style minimaps mostly do for you."
    ),
    "words": (
        "You meet new English words here and work them out from context. The locals consider this "
        "a perfectly normal side effect of reading walls."
    ),
    "typing": (
        "HOLM is not a typing game, but typing commands correctly gives your fingers a little practice anyway."
    ),
}


def color(text):
    return COLOR + text + "|n"


def help_text():
    return "\n\n".join(color(text) for text in ASIDES.values())


def help_dict():
    return {
        "key": "why",
        "aliases": ["why play", "why holm"],
        "category": "General",
        "text": help_text(),
    }


def _player_class(char):
    from typeclasses.characters import Character
    from typeclasses.cityfolk import CityNPC
    from typeclasses.monsters import Monster

    return isinstance(char, Character) and not isinstance(char, (Monster, CityNPC))


def _load(char):
    if not getattr(char, "pk", None) or not _player_class(char):
        return None
    st = char.attributes.get(ATTR)
    if not st:
        return None
    return {
        "active": bool(st["active"]),
        "seen": list(st.get("seen", [])),
        "disconnected": st.get("disconnected"),
        "read": list(st.get("read", [])),
        "visited": list(st.get("visited", [])),
    }


def _save(char, st):
    char.attributes.add(ATTR, st)


def _end(char, st):
    _save(char, {
        "active": False,
        "seen": list(st["seen"]),
        "disconnected": None,
        "read": [],
        "visited": [],
    })
    CooldownHandler(char, db_attribute="benefit_asides_cooldown").reset("spacing")


def _active(char):
    st = _load(char)
    if not st or not st["active"]:
        return None
    off = st["disconnected"]
    if off is not None:
        # An offline character gets no asides. Expiry is permanent.
        if time.time() - off > GRACE:
            _end(char, st)
        return None
    return st


def on_puppet(char):
    if not getattr(char, "pk", None) or not _player_class(char):
        return
    st = _load(char)
    if st is None:
        from world import character_creation, races

        # Only characters that have not yet entered the world are enrolled.
        if not char.db.character_creation_finished and (
            char.db.character_creation_pending
            or character_creation.in_hall(char.location)
            or races.is_unchosen(char)
        ):
            _save(char, {
                "active": True,
                "seen": [],
                "disconnected": None,
                "read": [],
                "visited": [],
            })
        return
    if st["active"] and st["disconnected"] is not None:
        if time.time() - st["disconnected"] > GRACE:
            _end(char, st)
        else:
            st["disconnected"] = None
            _save(char, st)


def on_unpuppet(char):
    st = _load(char)
    if not st or not st["active"] or char.sessions.count():
        return
    if char.ndb.benefit_asides_quitting:
        _end(char, st)
    elif st["disconnected"] is None:
        st["disconnected"] = time.time()
        _save(char, st)


def unmapped(room):
    """Match the places where HOLM's map command offers no map."""
    if room is None:
        return False
    from commands.mapcmd import _room_map_pos
    from world import island_shops, newbie_rotation

    if island_shops.is_hidden_room(room):
        return True
    _, other = _town(room)
    if other is not None:
        return False
    pos, _ = _room_map_pos(room)
    if pos is not None:
        return False
    if room.attributes.get("area_id") == "gnosis_shrine" and newbie_rotation.active():
        return False
    return True


def _town(room):
    from world.island_shops import town_for

    return town_for(room)


def _ready(char, st, key):
    if key in st["seen"]:
        return False
    if key == "open":
        return True
    if "open" not in st["seen"]:
        return False
    from world import character_creation, combat

    if character_creation.in_hall(char.location) or combat.in_combat(char):
        return False
    cd = CooldownHandler(char, db_attribute="benefit_asides_cooldown")
    return cd.time_left("spacing") <= 0


def _take(char, st, key):
    if not _ready(char, st, key):
        return None
    st["seen"].append(key)
    CooldownHandler(char, db_attribute="benefit_asides_cooldown").add("spacing", SPACING)
    _save(char, st)
    return color(ASIDES[key])


def before_move(char, destination):
    st = _active(char)
    if not st or destination is None:
        return
    destination = destination.destination or destination
    from world import character_creation, races

    if (
        character_creation.in_hall(char.location)
        and not character_creation.in_hall(destination)
        and not races.is_unchosen(char)
    ):
        line = _take(char, st, "open")
        if line:
            char.msg(line)


def after_look(char, target, description):
    if not isinstance(description, str) or target is None or target != char.location:
        return description
    st = _active(char)
    if not st or "open" not in st["seen"]:
        return description
    from world import character_creation
    from typeclasses.rooms import short_room_desc
    from evennia.utils import ansi

    if character_creation.in_hall(target):
        return description

    line = None
    arriving = bool(char.ndb.benefit_asides_arriving)
    char.ndb.benefit_asides_arriving = False

    plain = ansi.strip_ansi(ansi.parse_ansi(description, strip_ansi=True))
    desc = short_room_desc(target)
    desc = ansi.strip_ansi(ansi.parse_ansi(desc, strip_ansi=True)).strip() if desc else ""
    changed = False
    if desc and desc in plain and target.pk not in st["read"] and len(st["read"]) < 3:
        st["read"].append(target.pk)
        changed = True
    if arriving and target.pk not in st["visited"] and len(st["visited"]) < 4:
        st["visited"].append(target.pk)
        changed = True

    if arriving and "spatial" not in st["seen"] and _ready(char, st, "spatial") and unmapped(target):
        line = _take(char, st, "spatial")
    elif "words" not in st["seen"]:
        read_now = bool(desc and desc in plain)
        full = len(st["read"]) >= 3 and read_now
        # HOLM shows brief rooms when walking. Players who keep walking still
        # meet new words, so a few distinct new rooms also qualify.
        walked = arriving and len(st["visited"]) >= 4
        if full or walked:
            line = _take(char, st, "words")
    if changed and not line:
        _save(char, st)
    if line:
        return description + "\n" + line
    return description


def on_map(char):
    st = _active(char)
    if st and _ready(char, st, "spatial") and unmapped(char.location):
        line = _take(char, st, "spatial")
        if line:
            char.msg(line)


def on_typo(char):
    st = _active(char)
    if st:
        line = _take(char, st, "typing")
        if line:
            char.msg(line)


def _safe(fn):
    @functools.wraps(fn)
    def wrapped(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception:
            logger.log_trace()
            if fn.__name__ == "after_look":
                return args[2]
            return None

    return wrapped


before_move = _safe(before_move)
after_look = _safe(after_look)
on_map = _safe(on_map)
on_typo = _safe(on_typo)


def _wrap(cls, name, factory):
    orig = getattr(cls, name)
    if getattr(orig, "_benefit_asides", False):
        return
    new = factory(orig)
    functools.update_wrapper(new, orig)
    new._benefit_asides = True
    setattr(cls, name, new)


_installed = False


def install():
    global _installed
    if _installed:
        return
    from evennia.commands.default.account import CmdOOC, CmdQuit
    from typeclasses.characters import Character
    from commands.nomatch import CmdReddragonNoMatch
    from commands.mapcmd import CmdMap
    from commands.smart_help import CmdSmartHelp
    from evennia.server.signals import SIGNAL_OBJECT_POST_UNPUPPET

    def puppet(orig):
        def inner(self, *a, **kw):
            _safe(on_puppet)(self)
            return orig(self, *a, **kw)
        return inner

    def move(orig):
        def inner(self, destination, quiet=False, move_type="move", **kw):
            if not _active_safe(self):
                return orig(self, destination, quiet=quiet, move_type=move_type, **kw)
            before_move(self, destination)
            source = self.location
            previous = self.ndb.benefit_asides_arriving
            self.ndb.benefit_asides_arriving = bool(destination is not None and destination != source)
            try:
                return orig(self, destination, quiet=quiet, move_type=move_type, **kw)
            finally:
                self.ndb.benefit_asides_arriving = previous
        return inner

    def look(orig):
        def inner(self, target, **kw):
            description = orig(self, target, **kw)
            return after_look(self, target, description)
        return inner

    def nomatch(orig):
        def inner(self, *a, **kw):
            caller = self.caller
            char = caller
            if not hasattr(caller, "contents_get"):
                char = getattr(self, "character", None) or caller
            res = orig(self, *a, **kw)
            try:
                if char.ndb.cmd_failed and (self.raw_string or "").strip():
                    on_typo(char)
            except Exception:
                logger.log_trace()
            return res
        return inner

    def mapcmd(orig):
        def inner(self, *a, **kw):
            res = orig(self, *a, **kw)
            on_map(self.caller)
            return res
        return inner

    def quitcmd(orig):
        def inner(self, *a, **kw):
            account = self.account
            chars = []
            try:
                if "all" in getattr(self, "switches", []):
                    chars = [s.puppet for s in account.sessions.all() if s.puppet]
                else:
                    s = self.session
                    chars = [s.puppet] if s and s.puppet else []
            except Exception:
                logger.log_trace()
            for c in chars:
                c.ndb.benefit_asides_quitting = True
            try:
                return orig(self, *a, **kw)
            finally:
                for c in chars:
                    try:
                        c.ndb.benefit_asides_quitting = False
                    except Exception:
                        pass
        return inner

    def helped(orig):
        def inner(self, *a, **kw):
            topic = (self.args or "").strip().lower()
            if topic in ("why", "why play", "why holm"):
                self.caller.msg(help_text())
                return
            return orig(self, *a, **kw)
        return inner

    def unpuppet(sender, **kw):
        _safe(on_unpuppet)(sender)

    SIGNAL_OBJECT_POST_UNPUPPET.connect(unpuppet, weak=False, dispatch_uid="holm_benefit_asides_unpuppet")
    _wrap(Character, "at_post_puppet", puppet)
    _wrap(Character, "move_to", move)
    _wrap(Character, "at_look", look)
    _wrap(CmdReddragonNoMatch, "func", nomatch)
    _wrap(CmdMap, "func", mapcmd)
    _wrap(CmdQuit, "func", quitcmd)
    try:
        from commands.retention_cmds import CmdQuit as RetentionQuit

        if "func" in RetentionQuit.__dict__:
            _wrap(RetentionQuit, "func", quitcmd)
    except ImportError:
        pass
    _wrap(CmdOOC, "func", quitcmd)
    _wrap(CmdSmartHelp, "func", helped)
    _installed = True


@_safe
def _active_safe(char):
    return bool(_active(char))
