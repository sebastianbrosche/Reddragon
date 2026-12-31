"""One-time free reincarnation portal, two rooms south of Gnosis's Shrine."""

import textwrap

ROOM_KEY = "Small Room Bathed in a Soft Glow"
ROOM_TAG = "reincarnation_portal_room"
PORTAL_TAG = "reincarnation_portal"
SIGN_TAG = "reincarnation_portal_sign"
USED = "free_reincarnation_portal_used"
XP_LIMIT = 1_000_000

SIGN_KEY = 'A sign labelled "Read me to find out about this portal!"'


def _wrap(paragraphs):
    return "\n\n".join(textwrap.fill(p, width=38) for p in paragraphs)


SIGN_TEXT = "Reincarnation Portal. Please read.\n" + "-" * 36 + "\n\n" + _wrap([
    "Only characters with less than 1,000,000 XP may use this portal. Veterans must live with their choices.",
    "This portal reincarnates you for free, resetting your race and guilds.",
    "You return to the Hall of Races to pick a new race, then start the newbie tour again. You keep your level, experience, gold and belongings.",
    "Type enter portal when you are sure. This portal works only once per character.",
])

ROOM_DESC = (
    "Soft light fills this small room.\n"
    "Nobody has found out where it comes\n"
    "from. North returns to the Lucky\n"
    "Lever Room."
)


def _object(room, tag, key, aliases):
    from evennia.utils.create import create_object
    from world.build_onboarding import TAG_CAT, _tagged

    obj = _tagged(tag)
    if obj is None:
        obj = create_object("typeclasses.objects.Object", key=key, location=room)
        obj.tags.add(tag, category=TAG_CAT)
    obj.key = key
    if obj.location != room:
        obj.location = room
    for alias in aliases:
        obj.aliases.add(alias)
    obj.locks.add("get:false()")
    return obj


def ensure_room():
    from evennia.utils.create import create_object
    from world.build_onboarding import TAG_CAT, _ensure_exit, _sign, _tagged
    from world.town_portrait import NEWBIE_CLUSTER_POS

    slot = _tagged("slot_machine_room")
    if slot is None:
        return None
    room = _tagged(ROOM_TAG)
    if room is None:
        room = create_object("typeclasses.rooms.Room", key=ROOM_KEY)
        room.tags.add(ROOM_TAG, category=TAG_CAT)
    room.key = ROOM_KEY
    room.db.desc = ROOM_DESC
    room.db.short_desc = ROOM_DESC
    room.db.safe = True
    room.db.map_zone = "illium"
    room.db.map_pos = list(NEWBIE_CLUSTER_POS[ROOM_KEY])
    _ensure_exit("exit_slot_south_reincarnation", "south", slot, room)
    _ensure_exit("exit_reincarnation_north_slot", "north", room, slot)

    portal = _object(room, PORTAL_TAG, "A mirrored portal", ["portal", "mirrored portal", "mirror"])
    portal.db.desc = _wrap([
        "Your reflection stands in the silver surface, looking rather hopeful about a fresh start.",
        "Read the sign before you decide.",
    ])
    sign = _sign(room, SIGN_TAG, SIGN_TEXT)
    sign.key = SIGN_KEY
    if sign.location != room:
        sign.location = room
    sign.locks.add("get:false()")
    for alias in ("sign", "read me"):
        sign.aliases.add(alias)

    notice = "South leads to the free\nreincarnation portal."
    desc = str(slot.db.desc or "")
    if notice not in desc:
        slot.db.desc = desc.rstrip() + "\n" + notice if desc else notice
    return room


def here(caller):
    from world.build_onboarding import TAG_CAT

    loc = getattr(caller, "location", None)
    return bool(loc is not None and loc.tags.has(ROOM_TAG, category=TAG_CAT))


def _say(caller, text, color=None):
    text = textwrap.fill(text, width=38)
    if color:
        text = color + text + "|n"
    caller.msg(text)


def refusal(caller):
    from world import onboarding, prestige

    if not onboarding.is_player(caller):
        return "Only adventurers can use this portal."
    if caller.db.free_reincarnation_portal_used:
        return "You already used your free reincarnation."
    xp = max(int(caller.db.xp or 0), int(prestige.total_xp(caller)))
    if xp >= XP_LIMIT:
        return "Only characters under 1,000,000 XP may enter."
    from world import combat

    if combat.in_combat(caller):
        return "Finish your fight before entering."
    return None


def reset_guilds_and_race(char):
    """Free version of the existing reincarnation reset: no tax, no chosen guild."""
    from world import prestige as P
    from world import races

    legs = P.legacies(char)
    kept = {}
    for key, value in dict(char.db.mastery or {}).items():
        if key in legs or P.ability_origin(key) in ("quest", "item", "unique"):
            kept[key] = value

    # Return all recorded training experience, without changing the character's level.
    refund = 0
    for key, value in dict(char.db.mastery_spent or {}).items():
        if key not in kept:
            try:
                refund += max(0, int(value or 0))
            except (TypeError, ValueError):
                pass

    char.db.mastery = kept
    char.db.mastery_spent = {}
    char.db.practice_uses = {}
    char.db.main_guilds = []
    char.db.char_class = "Adventurer"
    char.db.main_guild_levels = {}
    char.db.guild_level = 1
    char.db.freestanding_guild = None
    char.db.freestanding_levels = {}
    char.db.sub_guilds = []
    char.db.sub_guild_levels = {}
    char.db.subguild = None
    char.db.guild_memberships = {}
    char.db.guild_menu_learned = {}
    if refund:
        char.db.xp = int(char.db.xp or 0) + refund
    races.reset_to_ghost(char, reason="reincarnation")
    from world import achievements, player_stats

    achievements.clear_incarnation(char)
    try:
        player_stats.record_reinc(char)
    except Exception:
        pass
    return refund


def enter(caller, arg):
    """Handle entry when the caller is in this portal room."""
    from world.build_onboarding import _tagged

    if not here(caller):
        return False
    low = " ".join((arg or "").lower().split())
    if low not in ("portal", "the portal", "mirrored portal", "the mirrored portal"):
        return False
    portal = _tagged(PORTAL_TAG)
    if portal is None or portal.location != caller.location:
        _say(caller, "There is no portal here to enter.", "|R")
        return True
    reason = refusal(caller)
    if reason:
        _say(caller, reason, "|R")
        return True

    return _perform(caller, ticket=False)


def redeem_ticket(caller):
    """Use the free portal's reincarnation with a gift ticket, from the current room."""
    return _perform(caller, ticket=True)


def _perform(caller, ticket=False):
    from world import races

    hall = races.ensure_hall_of_races()
    source = caller.location
    # Move first, so a failed move cannot consume the character's only use.
    old_finished = caller.db.character_creation_finished
    old_pending = caller.db.character_creation_pending
    caller.db.character_creation_finished = False
    caller.db.character_creation_pending = True
    _say(caller, "Your reincarnation ticket opens a mirrored portal." if ticket else "You step into the mirrored portal.")
    moved = caller.move_to(hall, quiet=True, move_type="teleport")
    if not moved or caller.location != hall:
        caller.db.character_creation_finished = old_finished
        caller.db.character_creation_pending = old_pending
        _say(caller, "The portal did not open. Nothing changed.", "|R")
        return False if ticket else True

    source.msg_contents("%s steps into the mirrored portal and disappears." % caller.key, exclude=[caller])
    refund = reset_guilds_and_race(caller)
    if not ticket:
        caller.attributes.add(USED, True)

    if caller.db.shop_tour_done:
        caller.db.shop_tour_reward_paid = True
    caller.db.shop_tour_done = False
    caller.db.shop_tour_visited = []
    caller.db.onboarding_steps = []
    caller.db.onboarding_complete = False
    caller.db.free_reincarnation_tour = True

    if refund:
        _say(caller, "You get back %d XP spent on training." % refund)
    _say(caller, "Your old race and guilds are gone.")
    caller.msg(races.format_race_creation_prompt(caller))
    _say(caller, "After choosing a race, type newbie to begin the newbie tour again.")
    return True


def restart_tour_notice(char):
    if not char.db.free_reincarnation_tour:
        return
    char.attributes.remove("free_reincarnation_tour")
    _say(char, "Your newbie tour starts again. Type newbie to see the checklist, or talk to Gnosis about the quest.")
