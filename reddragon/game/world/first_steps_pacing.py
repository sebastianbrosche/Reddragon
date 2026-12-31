"""
Paced beginner hints (31 Dec 2026).

One timed hint every two minutes, using Evennia's TICKER_HANDLER and the
cooldowns contrib. Entering a room, or a kind of room, the player has never
seen gives one immediate hint about what to do there.
"""

import random
import re

INTERVAL = 120
TICK = 10
COOLDOWN = "first_steps_hint"
ROOM_MAX_SHOWS = 3

# One message per shop visit would be too much, so shop actions are taught
# one at a time across new shops.
ROOM_HINTS = {
    "shop_list": ("Shop here. Type list to see the goods.", "Shop here. Type list to see wares.", "Want to shop? Type list for prices."),
    "shop_buy": ("Want something? Type buy 1 for it.", "Type buy 1 to buy the first item here."),
    "shop_sell": ("Spare gear? Type sell <item> for gold.", "Type sell all to sell spare goods."),
    "buyer": ("This buyer pays gold. Type list.", "Sell spare parts here with sell all."),
    "smith": ("A smith is here. Type repair estimate.", "Damaged gear? Type repair all here.", "Smith: repair all fixes your gear."),
    "trainer": ("A trainer is here. Type skills.", "Train here with train <skill>."),
    "skills": ("Type skills to see what you can train.",),
    "guilds": ("Guilds start here. Type guilds.", "Type guilds to choose how you fight."),
    "join": ("Found a guild? Type join <guild>.", "Type join <guild> to join a guild."),
    "guild_train": ("Your guild hall. Type train <skill>.", "Practise here: train <skill>.", "Guild lessons: type list skills."),
    "bank": ("This is the bank. Type bank.", "Keep gold safe here. Type bank."),
    "bar": ("A bar. Type menu for food and drink.", "Thirsty? Type menu to see the drinks."),
    "quest": ("Quest giver here. Try talk <name>.", "Need work? Type talk <name>."),
    "shrine": ("Portals to hunts: type list areas.", "Hunting grounds: type list areas.", "Type portal garden to start hunting."),
    "portal": ("Use this portal by typing portal.", "A portal is here. Type portal."),
    "magic_portal": ("Open portal here. Type ep to enter.",),
    "fountain": ("Healing fountain. Type drink fountain.", "Hurt? Type drink fountain to heal."),
    "heal": ("Need healing? Type heal here.",),
    "advance": ("Enough XP? Type advance to level up.", "Achman levels you up. Type advance."),
    "rest": ("A safe place to rest. Type rest.",),
}

LEARNED = {
    "shop_list": ("list", "wares", "shop"),
    "shop_buy": ("buy",),
    "shop_sell": ("sell",),
    "buyer": ("sell",),
    "smith": ("repair",),
    "trainer": ("train", "practice"),
    "skills": ("skills",),
    "guilds": ("guilds",),
    "join": ("join",),
    "guild_train": ("train", "practice"),
    "bank": ("bank",),
    "bar": ("menu",),
    "quest": ("talk", "ask", "quests", "quest"),
    "shrine": ("areas", "portal", "teleport"),
    "portal": ("portal", "return", "teleport"),
    "magic_portal": ("ep",),
    "fountain": ("fountain",),
    "heal": ("heal",),
    "advance": ("advance",),
    "rest": ("rest", "meditate", "med"),
}

_ticker = False


def _fs():
    from world import first_steps

    return first_steps


def ready(char):
    try:
        return char.cooldowns.ready(COOLDOWN)
    except Exception:
        import time

        return time.time() >= float(getattr(char.db, "first_steps_next", 0) or 0)


def start_cooldown(char):
    import time

    try:
        char.cooldowns.add(COOLDOWN, INTERVAL)
    except Exception:
        char.db.first_steps_next = time.time() + INTERVAL


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def note_input(char, text):
    """Mark contextual hints learned. Returns extra ids."""
    parts = text.split()
    if not parts:
        return []
    first = parts[0]
    out = [hid for hid, verbs in LEARNED.items() if first in verbs]
    if text in ("list areas", "newbie areas"):
        out.append("shrine")
        if "shop_list" in out:
            out.remove("shop_list")
    if text in ("list skills", "list spells"):
        out.append("guild_train")
        if "shop_list" in out:
            out.remove("shop_list")
    if first in ("drink", "sip", "fountain") and ("fountain" in text or first == "fountain"):
        out.append("fountain")
    if first == "enter" and "portal" in text:
        out.extend(["portal", "magic_portal"])
    if first == "go" and len(parts) > 1:
        # Using a named Gnosis portal from the shrine.
        if char.ndb.first_steps_from_shrine:
            out.append("shrine")
    if first == "menu":
        out.append("shop_list")
    if first == "class" and len(parts) > 1:
        out.append("join")
    return out


def room_types(char):
    """Kinds of useful places in the current room, most specific first."""
    fs = _fs()
    room = getattr(char, "location", None)
    if room is None or getattr(room.db, "hidden_shop", None):
        return []
    objs = fs._room_objects(char)
    found = []

    def add(kind):
        if kind not in found:
            found.append(kind)

    from world import gnosis

    if _safe(lambda: gnosis.gnosis_in_room(room)):
        add("shrine")
    if room.db.has_gnosis_return_portal:
        add("portal")
    if room.db.healing_fountain:
        add("fountain")

    from commands import playground as cp
    from world import playground as pg

    if _safe(lambda: pg.is_in_achman_room(char)):
        add("advance")

    from commands.gold_services import bank_here

    if _safe(lambda: bank_here(char)):
        add("bank")

    from world.gear_wear import repairer_in_room

    if _safe(lambda: repairer_in_room(char)):
        add("smith")

    from world import guild_menu as gm
    from world import quests

    guild = _safe(lambda: cp.guild_of_hall(room))
    masters = [g for g in (_safe(lambda o=o: gm.guild_master_guild(o)) for o in objs) if g]
    key = (room.key or "").strip().lower()
    if guild or masters or key in (
        "adventurer guild entrance", "adventurers' guild entrance",
        "hall of guild masters",
    ):
        mine = getattr(char.db, "char_class", None) or "Adventurer"
        here = guild or (masters[0] if len(masters) == 1 else None)
        if here and mine == here:
            add("guild_own")
        elif mine == "Adventurer":
            add("guild")
        elif here:
            add("guild")

    if _quest_giver(char, objs, quests):
        add("quest")

    for o in objs:
        if o.db.is_monster or o.has_account:
            continue
        name = str(o.key or "").lower()
        role = str(o.db.system_role or o.db.venue_role or "").lower()
        if o.db.is_trainer or role == "trainer" or re.search(r"\btrainer\b", name):
            add("trainer")

    from world import sisong

    if _safe(lambda: sisong.sisong_here(char)):
        add("buyer")

    from world.evennia_systems import merchants_here

    merchants = _safe(lambda: merchants_here(char), []) or []
    if merchants:
        bar = False
        for m in merchants:
            role = str(m.db.system_role or "").lower()
            venue = str(m.db.venue_role or "").lower()
            words = (str(m.key or "") + " " + role + " " + venue).lower()
            if venue == "orla" or re.search(r"\b(bar|bars|bartender|barkeeper|barkeep|barman|innkeeper|tavern|tavernkeeper|alehouse)\b", words):
                bar = True
        if not bar and re.search(r"\b(bar|tavern|inn|pub|taproom|alehouse)\b", key):
            bar = True
        add("bar" if bar else "shop")

    if _safe(lambda: sisong.sisong_here(char)):
        add("heal")

    for ex in room.exits:
        if (ex.key or "").lower() == "portal" and ex.access(char, "view"):
            add("portal")
    for o in objs:
        if o.db.portal_destination is not None:
            add("magic_portal")
    return found


def _quest_giver(char, objs, quests=None):
    if quests is None:
        from world import quests
    for o in objs:
        if o.db.is_monster:
            continue
        if o.db.is_quest_npc or o.db.is_quest_giver:
            return o
        if str(o.key or "").lower().startswith("maren vale"):
            return o
        if _safe(lambda o=o: quests.is_quest_giver(o)):
            return o
    return None


def _kind_hints(char, kind):
    if kind == "shop":
        from world.evennia_systems import merchants_here

        ms = _safe(lambda: merchants_here(char), []) or []
        out = []
        if any(m.db.sells for m in ms):
            out += ["shop_list", "shop_buy"]
        if any(m.db.buys for m in ms):
            out += ["shop_sell"]
        return out
    return {
        "shrine": ["shrine"],
        "portal": ["portal"],
        "magic_portal": ["magic_portal"],
        "fountain": ["fountain"],
        "advance": ["advance"],
        "bank": ["bank"],
        "smith": ["smith"],
        "guild": ["guilds", "join"],
        "guild_own": ["guild_train"],
        "quest": ["quest"],
        "trainer": ["trainer"],
        "buyer": ["buyer"],
        "bar": ["bar"],
        "heal": ["heal"],
    }.get(kind, [])


def choose(char, kinds):
    """Best unlearned hint for this room."""
    fs = _fs()
    done = set(fs._done(char))
    shown = dict(getattr(char.db, "first_steps_shown", None) or {})
    if fs._in_hall(char):
        return None if "race" in done else "race"

    seen_types = set(getattr(char.db, "first_steps_room_types", None) or [])
    # A kind of place never visited before wins over anything else.
    ordered = sorted(kinds, key=lambda k: k in seen_types)
    for kind in ordered:
        options = [h for h in _kind_hints(char, kind) if h not in done]
        if not options:
            continue
        if kind not in seen_types:
            return options[0]
        fresh = [h for h in options if int(shown.get(h, 0)) < ROOM_MAX_SHOWS]
        if fresh:
            return min(fresh, key=lambda h: int(shown.get(h, 0)))
    context = []
    if fs._has_monster(char):
        context += ["consider", "kill"]
        if "consider" in done:
            context = ["kill"]
    if fs._has_item(char):
        context.append("get")
    if fs._has_person(char):
        context.append("talk")
    general = ["look", "move", "prompt"]
    if "get" in done or any(getattr(o, "destination", None) is None for o in char.contents):
        general.append("inventory")
    if char.location and char.location.db.safe:
        general.append("rest")

    for group in (context, general):
        avail = [h for h in group if h not in done and int(shown.get(h, 0)) < ROOM_MAX_SHOWS]
        if avail:
            return min(avail, key=lambda h: int(shown.get(h, 0)))
    return None


def render(char, hid, rng=None):
    fs = _fs()
    rng = rng or random
    if hid in fs.HINTS and hid not in ROOM_HINTS:
        # Allow contextual display even if the timed counter differs.
        pool = fs.HINTS[hid]
    else:
        pool = ROOM_HINTS[hid]
    shown = dict(getattr(char.db, "first_steps_shown", None) or {})
    first = not shown
    shown[hid] = int(shown.get(hid, 0) or 0) + 1
    char.db.first_steps_shown = shown

    line = rng.choice(pool)
    if hid == "move" and char.location:
        ex = fs._context(char, "move")
        if ex and len("Try typing %s to walk that way." % ex) <= 38:
            line = "Try typing %s to walk that way." % ex
    if hid == "shop_sell":
        line = "Type sell all to sell spare goods." if not char.contents else line
    if hid == "quest":
        giver = _quest_giver(char, fs._room_objects(char))
        if giver:
            words = fs._short_name(giver)
            if words and len(line.replace("<name>", words[0])) <= 38:
                line = line.replace("<name>", words[0])
    for token in ("<item>", "<name>", "<monster>"):
        if token in line and hid in fs.HINTS:
            target = fs._context(char, hid)
            if target and len(line.replace(token, target)) <= 38:
                line = line.replace(token, target)
    if first:
        line += "\n" + fs.HINT_TAIL
    return line


def deliver(char, hid):
    if not hid:
        return None
    line = render(char, hid)
    char.ndb.first_steps_last = hid
    start_cooldown(char)
    char.msg(line)
    return line


def remember_current(char):
    room = getattr(char, "location", None)
    if room is None:
        return
    seen = list(getattr(char.db, "first_steps_rooms", None) or [])
    if room.pk not in seen:
        seen.append(room.pk)
        char.db.first_steps_rooms = seen


def on_move(char, source):
    fs = _fs()
    room = getattr(char, "location", None)
    if room is None or room == source:
        return
    if source is None:
        # Initial placement during character creation. The welcome covers it.
        remember_current(char)
        return
    if source is not None:
        try:
            from world import gnosis

            char.ndb.first_steps_from_shrine = bool(gnosis.gnosis_in_room(source))
        except Exception:
            pass
    seen = list(getattr(char.db, "first_steps_rooms", None) or [])
    if source is not None and source.pk not in seen:
        seen.append(source.pk)
    if not fs.active(char):
        if room.pk not in seen:
            seen.append(room.pk)
            char.db.first_steps_rooms = seen
        char.ndb.first_steps_pending = None
        return

    new_room = room.pk not in seen
    if new_room:
        seen.append(room.pk)
    char.db.first_steps_rooms = seen

    kinds = room_types(char)
    seen_types = list(getattr(char.db, "first_steps_room_types", None) or [])
    new_type = any(k not in seen_types for k in kinds)
    if not new_room and not new_type:
        # Walking on into a known room makes an older pending hint stale.
        char.ndb.first_steps_pending = None
        return

    hid = choose(char, kinds)
    for k in kinds:
        if k not in seen_types:
            seen_types.append(k)
    char.db.first_steps_room_types = seen_types
    char.ndb.first_steps_pending = (room.pk, hid) if hid else None

    if hid:
        from twisted.internet import reactor

        if reactor.running:
            from evennia.utils import delay

            delay(0.2, _later, char, room.pk)


def _later(char, pk):
    try:
        pending = char.ndb.first_steps_pending
        if pending and pending[0] == pk:
            flush(char)
    except Exception:
        from evennia.utils.logger import log_trace

        log_trace()


def flush(char):
    fs = _fs()
    pending = char.ndb.first_steps_pending
    char.ndb.first_steps_from_shrine = False
    if not pending:
        return None
    char.ndb.first_steps_pending = None
    pk, hid = pending
    if not char.pk or not fs.active(char) or getattr(char.location, "pk", None) != pk:
        return None
    if hid in fs._done(char):
        # The moving command may itself have taught this. Pick another.
        hid = choose(char, [])
        if not hid:
            return None
    return deliver(char, hid)


def timed(char):
    fs = _fs()
    if not fs.active(char):
        return None
    if not ready(char):
        return None
    if _safe(lambda: __import__("world.combat", fromlist=["in_combat"]).in_combat(char), False):
        return None
    # Initialize pacing for characters created before this change.
    hid = fs.next_hint(char)
    room_kinds = _safe(lambda: room_types(char), []) or []
    done = set(fs._done(char))
    shown = dict(getattr(char.db, "first_steps_shown", None) or {})
    # Prefer a useful hint about the place the player is standing in only
    # when the basic steps have all been taught.
    if not hid:
        for kind in room_kinds:
            for h in _kind_hints(char, kind):
                if h not in done and int(shown.get(h, 0)) < fs.MAX_SHOWS:
                    hid = h
                    break
            if hid:
                break
    if not hid:
        return None
    return deliver(char, hid)


def tick():
    from evennia.server.sessionhandler import SESSIONS

    seen = set()
    for session in SESSIONS.get_sessions():
        char = session.get_puppet() if hasattr(session, "get_puppet") else getattr(session, "puppet", None)
        if char is None or char.pk in seen:
            continue
        seen.add(char.pk)
        try:
            if _fs().active(char):
                if not char.db.first_steps_paced:
                    char.db.first_steps_paced = True
                    start_cooldown(char)
                    continue
                timed(char)
        except Exception:
            from evennia.utils.logger import log_trace

            log_trace()


def ensure_ticker(force=False):
    global _ticker
    if _ticker:
        return
    from twisted.internet import reactor

    if not force and not reactor.running:
        return
    from evennia.scripts.tickerhandler import TICKER_HANDLER

    TICKER_HANDLER.add(TICK, tick, idstring="first_steps_paced_hints", persistent=False)
    _ticker = True


def install():
    from typeclasses.characters import Character
    from evennia.utils import logger

    orig = Character.at_post_move
    if getattr(orig, "_first_steps_pacing", False):
        return

    def at_post_move(self, source_location, move_type="move", **kwargs):
        res = orig(self, source_location, move_type=move_type, **kwargs)
        try:
            from typeclasses.monsters import Monster

            if not isinstance(self, Monster) and getattr(self.db, "first_steps_active", False):
                if not getattr(self.db, "is_monster", False):
                    on_move(self, source_location)
        except Exception:
            logger.log_trace()
        return res

    at_post_move._first_steps_pacing = True
    Character.at_post_move = at_post_move
