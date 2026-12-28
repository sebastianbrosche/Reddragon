"""
Rogue / Assassin 'shadow_eye' and Shifting Secret Entrances for HOLM (Wave F).

Design:
- High-value secret areas (The Sunken Vault, Smuggler's Reliquary, Bloodmancer's
  Undertomb) are not accessible from fixed public exits.
- Their hidden entrances anchor to a rotating pool of Valenholm and outskirt rooms,
  shifting on Three-Moon reboot (or explicit shift_secret_entrances()), never every
  few minutes, so a scout can lead a party in without the doorway vanishing mid-run.
- Normal players see nothing in 'look'.
- Rogues and Assassins (Nightblade, Gilded Troupe, Order of the Trap Assassin) who
  train 'shadow_eye' spot subtle structural tells in 'look' and can 'reveal entrance'
  ('open secret') to expose a temporary doorway for their party.
"""

import json
import random
import time

from evennia.objects.models import ObjectDB
from evennia.utils import delay as ev_delay
from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

SECRET_TAG = "wavef_secret_id"
CONF_ANCHORS = "wavef_secret_entrance_anchors"
REVEAL_DURATION_SECONDS = 120.0

SHADOW_EYE_GUILDS = frozenset({
    "nightblade", "gilded troupe", "order of the trap assassin",
    "rogue", "assassin", "thief",
})

SECRET_DESTINATIONS = [
    {
        "id": "sunken_vault",
        "name": "The Sunken Vault",
        "exit_key": "vault",
        "exit_aliases": ["secret", "enter vault", "enter secret", "sunken vault", "secret door"],
        "tell": "A hairline seam of damp mortar along the plinth breathes cold river air.",
        "desc": (
            "Water beads on vaulted granite ribs beneath Valenholm's oldest foundations. "
            "Sunken iron coffers sit half-submerged in clear runoff, untouched by ordinary citizens. "
            "A narrow stone stair leads back out to the city above."
        ),
        "uv_clue": "Faint violet thief-cant on the arch warns: 'Take only what fits in one quiet pocket.'",
    },
    {
        "id": "smugglers_reliquary",
        "name": "Smuggler's Reliquary",
        "exit_key": "reliquary",
        "exit_aliases": ["secret", "enter reliquary", "enter secret", "smugglers reliquary", "trapdoor"],
        "tell": "One flagstone sits a finger-width proud, its edges polished smooth by gloved hands.",
        "desc": (
            "Lanterns shrouded in blue silk illuminate shelves of contraband Oddworld curios, "
            "wax-sealed ledgers, and unmarked spice casks. Only sharp-eyed scouts ever find the "
            "shifting hatch down here. A runged ladder climbs back out."
        ),
        "uv_clue": "Ultraviolet tally marks record three recent shipments of Oddworld spider silk.",
    },
    {
        "id": "bloodmancer_undertomb",
        "name": "Bloodmancer's Undertomb",
        "exit_key": "undertomb",
        "exit_aliases": ["secret", "enter undertomb", "enter secret", "sanctum", "crimson door"],
        "tell": "Dried iron-dark chalk flakes cling to a disguised keystone set into the masonry.",
        "desc": (
            "A circular sanctum of black slate hums with iron and old incense. At the center "
            "stands the Crimson Altar, carved with blood-chalk channels where Necromancers (Ossuary) "
            "and Witches (Coven of Mind) swear the oath of the Bloodmancer ('bloodmancer join'). "
            "A shadowed stair leads back out."
        ),
        "uv_clue": "Glowing violet blood-script circles the altar: 'Blood remembers what bone forgets.'",
        "is_bloodmancer_sanctum": True,
    },
]


def _conf(key, default=None, value=None, set_=False):
    try:
        from evennia.server.models import ServerConfig
        if set_:
            ServerConfig.objects.conf(key, value=value)
            return value
        return ServerConfig.objects.conf(key, default=default)
    except Exception:
        return value if set_ else default


def _find_tagged(tid):
    found = search_object_by_tag(key=tid, category=SECRET_TAG)
    return found[0] if found else None


def _char_guilds(char):
    out = set()
    if char is None:
        return out
    try:
        from world import prestige
        cls = (prestige.char_class(char) or "").strip().lower()
        if cls:
            out.add(cls)
        fg = (prestige.freestanding_guild(char) or "").strip().lower()
        if fg:
            out.add(fg)
    except Exception:
        pass
    sub = str(getattr(char.db, "subguild", "") or "").strip().lower()
    if sub:
        out.add(sub)
    return out


def _is_staff(char):
    if char is None:
        return False
    try:
        return bool(char.locks.check_lockstring(char, "perm(Builder)"))
    except Exception:
        return False


def can_train_shadow_eye(char):
    if char is None:
        return False, "No character."
    if _char_guilds(char) & SHADOW_EYE_GUILDS or _is_staff(char):
        return True, "Rogue/Assassin keen perception"
    return False, (
        "Shadow Eye is a Rogue and Assassin discipline (Nightblade, Gilded Troupe, "
        "or Order of the Trap Assassin)."
    )


def has_shadow_eye(char):
    if char is None:
        return False
    if bool(getattr(char.db, "shadow_eye_learned", False)):
        return True
    try:
        from world import prestige
        if prestige.mastery(char, "shadow_eye") > 0 or prestige.mastery(char, "shadow eye") > 0:
            return True
    except Exception:
        pass
    return False


def train_shadow_eye(char):
    ok, reason = can_train_shadow_eye(char)
    if not ok:
        return False, reason
    char.db.shadow_eye_learned = True
    pct = 30
    try:
        from world import prestige
        prestige.ensure(char)
        cur = int(prestige.mastery(char, "shadow_eye") or 0)
        pct = min(100, max(30, cur + 20))
        skills = dict(char.db.mastery or {})
        skills["shadow_eye"] = pct
        char.db.mastery = skills
    except Exception:
        pass
    return True, (
        "|mYou sharpen your Shadow Eye (%d%% mastery).|n Hidden seams, shifting keystones, "
        "and secret entrances will now reveal themselves when you 'look' or 'search'."
        % pct
    )


def _candidate_anchor_rooms():
    """Return a list of valid Valenholm/outskirt room objects for secret anchors."""
    rooms = []
    seen = set()

    def _add(r):
        if r is not None and r.id not in seen and r.location is None:
            # Never anchor inside our own secret destinations
            if not r.tags.get(category=SECRET_TAG):
                seen.add(r.id)
                rooms.append(r)

    for tag_key, cat in (
        ("I_15_26", "illium_id"),
        ("I_15_25", "illium_id"),
        ("I_16_26", "illium_id"),
        ("I_14_26", "illium_id"),
        ("I_15_27", "illium_id"),
        ("adv_guild_entrance", "iom_id"),
    ):
        for r in search_object_by_tag(key=tag_key, category=cat):
            _add(r)

    if len(rooms) < 6:
        for r in ObjectDB.objects.filter(db_location__isnull=True)[:25]:
            name = (r.key or "").lower()
            if any(k in name for k in ("road", "square", "street", "alley", "lane", "market", "harbor", "gate", "cloud")):
                _add(r)
    return rooms


def ensure_secret_destinations():
    """Create the 3 hidden destination rooms if they do not exist yet."""
    created = {}
    for spec in SECRET_DESTINATIONS:
        room = _find_tagged(spec["id"])
        if room is None:
            room = create_object("typeclasses.rooms.Room", key=spec["name"])
            room.tags.add(spec["id"], category=SECRET_TAG)
        room.db.desc = spec["desc"]
        room.db.uv_clue = spec["uv_clue"]
        if spec.get("is_bloodmancer_sanctum"):
            room.db.is_bloodmancer_sanctum = True
        created[spec["id"]] = room
    return created


def load_anchors():
    raw = _conf(CONF_ANCHORS, default=None)
    if isinstance(raw, dict):
        return dict(raw)
    if isinstance(raw, str) and raw.strip():
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_anchors(anchors):
    _conf(CONF_ANCHORS, value=json.dumps(anchors), set_=True)


def shift_secret_entrances(candidate_rooms=None):
    """
    Assign each secret destination to a room from candidate_rooms, preferring a
    different room than its previous anchor. Called on Three-Moon reboot.
    """
    dests = ensure_secret_destinations()
    pool = list(candidate_rooms) if candidate_rooms is not None else _candidate_anchor_rooms()
    if not pool:
        return {}

    prev = load_anchors()
    new_anchors = {}
    used_ids = set()

    for spec in SECRET_DESTINATIONS:
        sid = spec["id"]
        old_id = prev.get(sid)
        choices = [r for r in pool if r.id not in used_ids and r.id != old_id]
        if not choices:
            choices = [r for r in pool if r.id not in used_ids] or pool
        chosen = random.choice(choices)
        used_ids.add(chosen.id)
        new_anchors[sid] = chosen.id

        # Ensure return exit from secret room back to current anchor
        dest_room = dests[sid]
        ret_tag = "ret_%s" % sid
        ret_ex = _find_tagged(ret_tag)
        if ret_ex is None:
            ret_ex = create_object(
                "typeclasses.exits.Exit",
                key="out",
                aliases=["leave", "back", "up"],
                location=dest_room,
                destination=chosen,
            )
            ret_ex.tags.add(ret_tag, category=SECRET_TAG)
        else:
            ret_ex.location = dest_room
            ret_ex.destination = chosen

    save_anchors(new_anchors)
    return new_anchors


def ensure_secret_entrances(candidate_rooms=None):
    """Ensure destinations exist and every secret entrance has a valid anchor."""
    ensure_secret_destinations()
    anchors = load_anchors()
    valid = True
    for spec in SECRET_DESTINATIONS:
        rid = anchors.get(spec["id"])
        if not rid or not ObjectDB.objects.filter(id=rid).exists():
            valid = False
            break
    if not valid:
        anchors = shift_secret_entrances(candidate_rooms=candidate_rooms)
    return anchors


def secret_at_room(room):
    """Return the SECRET_DESTINATIONS spec anchored at this room, or None."""
    if room is None:
        return None
    anchors = load_anchors()
    for spec in SECRET_DESTINATIONS:
        if anchors.get(spec["id"]) == room.id:
            return spec
    return None


def shadow_eye_room_line(room, looker, colored=True):
    """Return the subtle structural tell line for a shadow_eye looker, or ''."""
    if room is None or looker is None:
        return ""
    if not has_shadow_eye(looker):
        return ""
    spec = secret_at_room(room)
    if spec is None:
        return ""
    prefix = "|m[Shadow Eye]|n " if colored else "[Shadow Eye] "
    return "%s%s (Use 'reveal entrance' to open the way to %s.)" % (
        prefix, spec["tell"], spec["name"]
    )


def _close_revealed_exit(exit_id, room_id, dest_name):
    ex = ObjectDB.objects.filter(id=exit_id).first()
    if ex is not None:
        ex.delete()
    room = ObjectDB.objects.filter(id=room_id).first()
    if room is not None:
        room.msg_contents("The hidden passage to %s slides silently shut." % dest_name)


def reveal_secret_entrance(char, duration=REVEAL_DURATION_SECONDS):
    """
    Reveal the secret entrance anchored at char.location if char has shadow_eye.
    Creates a temporary Exit for duration seconds so the whole party can enter.
    """
    if char is None or char.location is None:
        return False, "You are nowhere."
    if not has_shadow_eye(char):
        return False, (
            "You run your hands over the stone, but without Shadow Eye ('shadoweye train') "
            "you cannot find any hidden latch."
        )
    room = char.location
    spec = secret_at_room(room)
    if spec is None:
        return False, "Your Shadow Eye scans the walls, but no shifting secret entrance is anchored here."

    dests = ensure_secret_destinations()
    dest_room = dests[spec["id"]]

    # Check if already revealed here
    open_tag = "open_%s" % spec["id"]
    existing = _find_tagged(open_tag)
    if existing is not None and existing.location == room:
        return True, "The secret passage to |c%s|n is already open ('%s')." % (spec["name"], spec["exit_key"])
    if existing is not None:
        existing.delete()

    ex = create_object(
        "typeclasses.exits.Exit",
        key=spec["exit_key"],
        aliases=list(spec["exit_aliases"]),
        location=room,
        destination=dest_room,
    )
    ex.tags.add(open_tag, category=SECRET_TAG)
    ex.db.secret_expires_at = time.time() + float(duration)

    if duration and duration > 0:
        try:
            ev_delay(float(duration), _close_revealed_exit, ex.id, room.id, spec["name"])
        except Exception:
            pass

    room.msg_contents(
        "|m%s triggers a hidden catch, exposing a secret passage to %s!|n (Type '|w%s|n' to enter.)"
        % (char.key, spec["name"], spec["exit_key"]),
        exclude=[char],
    )
    try:
        from world import kings_grace
        kings_grace.record_whim_action(char, "reveal_secret_entrance")
    except Exception:
        pass
    return True, (
        "|mYou press the hidden catch and slide open the secret entrance to %s!|n "
        "(Type '|w%s|n' to enter; it will stay open for %d seconds.)"
        % (spec["name"], spec["exit_key"], int(duration))
    )
