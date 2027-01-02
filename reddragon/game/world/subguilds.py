"""
Elemental sub-guild portals for HOLM (Ether beneath the Elemental Guild Hall).

  Elemental Guild Hall (Stormbinder) -> down -> Ether
  Ether: enter fire portal / enter air portal / enter water portal
         enter 1st portal / enter 2nd portal / enter 3rd portal
  Firemage hall : Esssthr'sss, a flame serpent
  Air Mage hall : Yyvonne, a golden dragon in human form
  Water Mage hall: Nerissa, a water mage

Joining a sub-guild requires being an elemental (Stormbinder). Otherwise:
  You need to be elemental to even consider joining. <Master> shakes their head at you.
Elementals also need Guild Level 20 in Stormbinder (classic prerequisite).

No em dashes or en dashes.
"""

ETHER_TAG = "ether_room"
SUB_TAG_CATEGORY = "sub_guild_hall"
PARENT_GUILD = "Stormbinder"
SUB_GUILD_LEVEL_REQ = 20

SUB_GUILDS = [
    {
        "guild": "Firemage",
        "portal": "a swirling fire portal",
        "portal_aliases": ["fire portal", "fire", "1st portal", "first portal", "1st", "portal 1"],
        "ordinal": "1st",
        "master": "Esssthr'sss, the flame serpent",
        "master_short": "Esssthr'sss",
        "master_aliases": ["esssthr'sss", "esssthr", "esssthrss", "flame serpent", "serpent", "firemage", "fire mage"],
        "master_desc": "Esssthr'sss is a great serpent of living flame, coiled upon a bed of glowing coals. "
                       "Every breath sends sparks drifting up toward the scorched ceiling. Talk to Esssthr'sss to learn the ways of the Firemage.",
        "room": "Hall of the Firemage",
        "room_desc": "Heat rolls through this round chamber of black basalt. Channels of fire run along the walls, "
                     "and the air shimmers above the stone floor. A swirling fire portal leads back to Ether.",
    },
    {
        "guild": "Air Mage",
        "portal": "a whirling air portal",
        "portal_aliases": ["air portal", "air", "2nd portal", "second portal", "2nd", "portal 2"],
        "ordinal": "2nd",
        "master": "Yyvonne, a golden dragon in human form",
        "master_short": "Yyvonne",
        "master_aliases": ["yyvonne", "golden dragon", "dragon", "air mage", "airmage"],
        "master_desc": "Yyvonne looks like a tall woman in pale gold robes, but her eyes are slit like a dragon's, "
                       "and the air around her stirs even when the room is still. Talk to Yyvonne to learn the ways of the Air Mage.",
        "room": "Hall of the Air Mage",
        "room_desc": "This airy hall opens to a sky of drifting clouds held inside high arched windows. "
                     "A steady wind circles the room. A whirling air portal leads back to Ether.",
    },
    {
        "guild": "Water Mage",
        "portal": "a rippling water portal",
        "portal_aliases": ["water portal", "water", "3rd portal", "third portal", "3rd", "portal 3"],
        "ordinal": "3rd",
        "master": "Nerissa, the water mage",
        "master_short": "Nerissa",
        "master_aliases": ["nerissa", "water mage", "watermage"],
        "master_desc": "Nerissa wears robes the deep blue of the open sea, and droplets gather and fall from her sleeves "
                       "without ever wetting the floor. Talk to Nerissa to learn the ways of the Water Mage.",
        "room": "Hall of the Water Mage",
        "room_desc": "Clear water runs down the walls of this cool hall and gathers in a still pool at its centre. "
                     "A rippling water portal leads back to Ether.",
    },
]


def _find_tagged(key, category):
    from evennia.objects.models import ObjectDB
    for obj in ObjectDB.objects.filter(db_tags__db_category=category):
        if obj.db.subguild_key == key:
            return obj
    return None


def elemental_hall():
    from evennia.objects.models import ObjectDB
    for hall in ObjectDB.objects.filter(db_tags__db_category="guild_hall"):
        if hall.db.guild_hall_for == PARENT_GUILD:
            return hall
    return ObjectDB.objects.filter(db_key__iexact="%s Guild Hall" % PARENT_GUILD).first()


def ensure_ether():
    from evennia.utils.create import create_object
    from world.guild_menu import _ensure_exit

    hall = elemental_hall()
    if hall is None:
        return None
    ether = _find_tagged(ETHER_TAG, SUB_TAG_CATEGORY)
    if ether is None:
        ether = create_object("typeclasses.rooms.Room", key="Ether")
        ether.tags.add(ETHER_TAG, category=SUB_TAG_CATEGORY)
        ether.db.subguild_key = ETHER_TAG
    ether.key = "Ether"
    ether.db.desc = (
        "You stand in Ether, a quiet hollow beneath the Elemental Guild Hall where raw elemental "
        "power gathers. Three portals hang in the air: the 1st portal burns with fire, the 2nd "
        "portal spins with wind, and the 3rd portal ripples like water. Enter one with "
        "|wenter fire portal|n, |wenter air portal|n or |wenter water portal|n. Steps lead up to the Elemental Guild Hall."
    )
    _ensure_exit(hall, "down", ether, aliases=("d",))
    _ensure_exit(ether, "up", hall, aliases=("u",))

    for spec in SUB_GUILDS:
        sub = _find_tagged(spec["guild"], SUB_TAG_CATEGORY)
        if sub is None:
            sub = create_object("typeclasses.rooms.Room", key=spec["room"])
            sub.tags.add(spec["guild"], category=SUB_TAG_CATEGORY)
            sub.db.subguild_key = spec["guild"]
        sub.key = spec["room"]
        sub.db.desc = spec["room_desc"]
        portal = None
        for obj in ether.contents:
            if obj.db.ether_portal == spec["guild"]:
                portal = obj
                break
        if portal is None:
            portal = create_object("typeclasses.items.GameItem", key=spec["portal"], location=ether)
            portal.db.ether_portal = spec["guild"]
            portal.locks.add("get:false()")
        for al in spec["portal_aliases"] + ["portal"]:
            portal.aliases.add(al)
        portal.db.desc = "%s hangs in the air here, the %s portal. Type |wenter %s portal|n or |wenter %s portal|n." % (
            spec["portal"][0].upper() + spec["portal"][1:], spec["ordinal"],
            spec["portal_aliases"][0].split()[0], spec["ordinal"])
        back = None
        for obj in sub.contents:
            if obj.db.ether_portal == "back":
                back = obj
                break
        if back is None:
            back = create_object("typeclasses.items.GameItem", key=spec["portal"], location=sub)
            back.db.ether_portal = "back"
            back.locks.add("get:false()")
        back.aliases.add("portal")
        back.db.desc = "The portal back to Ether."
        master = None
        for obj in sub.contents:
            if obj.db.sub_guild_master == spec["guild"]:
                master = obj
                break
        if master is None:
            master = create_object("typeclasses.cityfolk.CityNPC", key=spec["master"], location=sub)
            master.db.sub_guild_master = spec["guild"]
        master.key = spec["master"]
        master.locks.add("puppet:false();get:false()")
        for al in spec["master_aliases"]:
            master.aliases.add(al)
        master.db.desc = spec["master_desc"] + " You can train this guild's skills and spells past 100% here."
    return ether


def _spec_for_guild(guild):
    for spec in SUB_GUILDS:
        if spec["guild"] == guild:
            return spec
    return None


def sub_master_guild(npc):
    if npc is None:
        return None
    return getattr(npc.db, "sub_guild_master", None)


def resolve_portal(location, text):
    """Return (spec, direction) for a portal phrase in this room, or (None, None)."""
    t = " ".join((text or "").lower().replace("the ", "").split())
    if location is None:
        return None, None
    portals = [o for o in location.contents if getattr(o.db, "ether_portal", None)]
    if not portals:
        return None, None
    for obj in portals:
        tag = obj.db.ether_portal
        if tag == "back":
            if t in ("", "portal", "fire portal", "air portal", "water portal", "ether"):
                return {"guild": None}, "back"
            continue
        spec = _spec_for_guild(tag)
        if spec and (t in spec["portal_aliases"] or t == "portal" and False):
            return spec, "in"
    return None, None


def enter_portal(caller, text):
    """Try to enter a portal. Returns True if handled."""
    from world import travel_eligibility as _travel
    if not _travel.travel_allowed(caller, voluntary=True, notify=True):
        return True
    loc = caller.location
    spec, direction = resolve_portal(loc, text)
    if spec is None:
        return False
    if direction == "back":
        ether = _find_tagged(ETHER_TAG, SUB_TAG_CATEGORY)
        if ether:
            caller.msg("You step through the portal and emerge in Ether.")
            caller.move_to(ether, quiet=True)
            return True
        return False
    sub = _find_tagged(spec["guild"], SUB_TAG_CATEGORY)
    if sub is None:
        return False
    caller.msg("You step into the %s and the world shifts around you." % spec["portal"][2:])
    caller.move_to(sub, quiet=True)
    return True


def sub_guilds_of(char):
    subs = char.db.sub_guilds
    return list(subs) if subs else []


def join_sub_guild(char, guild):
    spec = _spec_for_guild(guild)
    name = spec["master_short"] if spec else "The Guild Master"
    subs = sub_guilds_of(char)
    if guild in subs:
        return "You are already a %s." % guild
    if (char.db.char_class or "Adventurer") != PARENT_GUILD:
        return "You need to be elemental to even consider joining. %s shakes their head at you." % name
    from world import guild_menu as GM
    gl = GM.guild_level_of(char, PARENT_GUILD)
    if gl < SUB_GUILD_LEVEL_REQ:
        return ("You need %d guild levels in elemental to join the %s (you have %d). %s shakes their head at you."
                % (SUB_GUILD_LEVEL_REQ, guild, gl, name))
    branches = {"Firemage": "fire_mage", "Air Mage": "air_mage", "Water Mage": "water_mage"}
    levels = dict(char.db.sub_guild_levels or {})
    levels.setdefault(branches[guild], 1)
    char.db.sub_guild_levels = levels
    subs.append(guild)
    char.db.sub_guilds = subs
    return "|g%s accepts you as a %s.|n" % (name, guild)


def talk_sub_master(caller, master, topic=""):
    guild = sub_master_guild(master)
    if not guild:
        return None
    spec = _spec_for_guild(guild)
    topic = (topic or "").lower()
    if "join" in topic:
        return join_sub_guild(caller, guild)
    lines = [
        "%s turns to you." % spec["master_short"],
        "|250%s says, 'Welcome to the hall of the %s. You must max Stormbinder to join us.'|n" % (spec["master_short"], guild),
        "|250You can train this guild's skills and spells past 100% here.|n",
    ]
    if guild in sub_guilds_of(caller):
        lines.append("'You already walk our path.'")
    else:
        lines.append("Say |wtalk %s join|n or |wjoin %s|n to ask to join." % (spec["master_aliases"][0], guild.lower()))
    return "\n".join(lines)
