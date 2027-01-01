"""
Newbie onboarding world changes for HOLM (29 Dec 2026). Idempotent.

Run at server start and after the daily world reboot:
  - Valenholm Weaponsmith moves to Longship Row, one step north of the
    Adventurers' Guild, on the way to Tidebell Square: from the guild, n, n.
  - Valenholm Armorer moves to the same stretch of Longship Row: from the
    guild, n, nw.
  - A Fountain of Healing opens south of the Newbie Guild Entrance.
  - A Travelers' Guild master and a scar healer stand in the Newbie Guild
    Entrance, next to Sisong and one room from Gnosis.
  - The General Store sells a lodestone keyed to the Adventurers' Guild.
  - Gnosis stocks healing potions and healing scrolls.
  - The stuck-hint ticker script is ensured.

Old street doors are removed. data/illium_city.json no longer lists them,
so the daily Valenholm sync does not put them back.
"""

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

TAG_CAT = "onboarding"

DIR_ALIAS = {
    "north": "n", "south": "s", "east": "e", "west": "w",
    "northeast": "ne", "northwest": "nw", "southeast": "se", "southwest": "sw",
    "up": "u", "down": "d",
}

FOUNTAIN_KEY = "Fountain of Healing"
FOUNTAIN_DESC = (
    "A round stone basin stands in the middle of this quiet court, fed by a "
    "spring that rises from somewhere far below the guild. The water is clear "
    "and cold, and it smells faintly of mint and old prayers. Worn steps lead "
    "down to the rim, polished smooth by generations of bruised adventurers. "
    "South returns to Gnosis's Shrine. Drink from the fountain to "
    "restore your health, spell points and endurance."
)

TRAVEL_MASTER_KEY = "Master Corin Vale, Travelers' Guild Master"
HEALER_KEY = "Sister Aldith, Scar Healer"

MOVED_SIGN_KEY = "a painted wooden sign"


def _room_by_tag(key, category):
    found = search_object_by_tag(key=key, category=category)
    return found[0] if found else None


def guild_entrance():
    room = _room_by_tag("adv_guild_entrance", "iom_id")
    if room is None:
        room = ObjectDB.objects.filter(db_key__iexact="Adventurer Guild Entrance").first()
    return room


def _landmark(rid):
    return _room_by_tag(rid, "illium_id")


def _tagged(key):
    return _room_by_tag(key, TAG_CAT)


def _exit_in_direction(room, direction):
    names = {direction, DIR_ALIAS.get(direction, direction)}
    for ex in room.exits:
        keys = {(ex.key or "").lower()} | {a.lower() for a in ex.aliases.all()}
        if keys & names:
            return ex
    return None


def _ensure_exit(tag, direction, src, dest):
    ex = _tagged(tag)
    if ex is None:
        existing = _exit_in_direction(src, direction)
        if existing is not None and existing.destination == dest:
            ex = existing
            ex.tags.add(tag, category=TAG_CAT)
    if ex is None:
        ex = create_object("typeclasses.exits.Exit", key=direction, location=src, destination=dest)
        ex.tags.add(tag, category=TAG_CAT)
    ex.key = direction
    if ex.location != src:
        ex.location = src
    ex.destination = dest
    alias = DIR_ALIAS.get(direction)
    if alias:
        ex.aliases.add(alias)
    ex.locks.add("get:false()")
    for other in list(src.exits):
        if other.id != ex.id and (other.key or "").lower() == direction.lower() and other.destination == dest:
            other.delete()
    return ex


def _remove_exits_between(a, b):
    """Delete every exit that links rooms a and b, in either direction."""
    removed = 0
    if a is None or b is None:
        return 0
    for src, dst in ((a, b), (b, a)):
        for ex in list(src.exits):
            if ex.destination == dst:
                ex.delete()
                removed += 1
    return removed


def _sign(room, tag, text):
    if room is None:
        return None
    obj = _tagged(tag)
    if obj is None:
        obj = create_object("typeclasses.objects.Object", key=MOVED_SIGN_KEY, location=room)
        obj.tags.add(tag, category=TAG_CAT)
        obj.aliases.add("sign")
        obj.aliases.add("wooden sign")
        obj.locks.add("get:false()")
    obj.db.desc = text
    return obj


def _npc(tag, key, room, desc, aliases, **attrs):
    obj = _tagged(tag)
    if obj is None:
        obj = create_object("typeclasses.cityfolk.CityNPC", key=key, location=room)
        obj.tags.add(tag, category=TAG_CAT)
    obj.key = key
    if obj.location != room:
        obj.location = room
    obj.db.desc = desc
    for a in aliases:
        obj.aliases.add(a)
    obj.db.illium_npc = True
    obj.locks.add("get:false()")
    obj.locks.add("puppet:false()")
    for k, v in attrs.items():
        obj.attributes.add(k, v)
    return obj


def _detach_shop(shop, keep_rooms, sign_tag, sign_text):
    """Remove every link between the shop and rooms other than keep_rooms."""
    if shop is None:
        return
    for ex in list(shop.exits):
        if ex.destination not in keep_rooms:
            _sign(ex.destination, sign_tag, sign_text)
            ex.delete()
    for ex in ObjectDB.objects.filter(db_destination=shop):
        if ex.location not in keep_rooms:
            _sign(ex.location, sign_tag, sign_text)
            ex.delete()


def path_room():
    """The room one step north of the Adventurers' Guild, on the way to Tidebell Square."""
    guild = guild_entrance()
    if guild is None:
        return None
    ex = _exit_in_direction(guild, "north")
    return ex.destination if ex is not None else None


def move_shops():
    """Put both shops on Longship Row, one step north of the Adventurers' Guild.

    Weapon shop: north from Longship Row. Armor shop: northwest from Longship Row.
    Both entrances show in the exit list on the walk to Tidebell Square.
    """
    stats = {"weaponsmith": False, "armorer": False}
    street = path_room()
    if street is None:
        return stats
    level_room = _room_by_tag("level_room", "iom_id")
    plaque_room = _room_by_tag("plaque_rooms", "iom_id")
    weaponsmith = _landmark("landmark_wea")
    armorer = _landmark("landmark_ar")

    if weaponsmith is not None:
        square = _landmark("I_15_26")
        keep = (street,) if square is None else (street, square)
        _detach_shop(weaponsmith, keep, "sign_weaponsmith_moved",
                     "A painted sign reads: The Weaponsmith has moved. "
                     "It now stands one street north of the Adventurers' Guild, on Longship Row.")
        # Undo the earlier side-room placement if it was ever applied.
        if level_room is not None:
            _remove_exits_between(level_room, weaponsmith)
        _ensure_exit("exit_cloud_road_north_weaponsmith", "north", street, weaponsmith)
        _ensure_exit("exit_weaponsmith_south_cloud_road", "south", weaponsmith, street)
        stats["weaponsmith"] = True

    if armorer is not None:
        _detach_shop(armorer, (street,), "sign_armorer_moved",
                     "A painted sign reads: The Armorer has moved. "
                     "It now stands one street north of the Adventurers' Guild, on Longship Row.")
        if plaque_room is not None:
            _remove_exits_between(plaque_room, armorer)
        _ensure_exit("exit_cloud_road_northwest_armorer", "northwest", street, armorer)
        _ensure_exit("exit_armorer_southeast_cloud_road", "southeast", armorer, street)
        stats["armorer"] = True
    return stats


def ensure_fountain():
    nge = ObjectDB.objects.filter(db_key__iexact="Gnosis's Shrine").first()
    if nge is None:
        return None
    old_nge = ObjectDB.objects.filter(db_key__iexact="Newbie Guild Entrance").first()
    room = _tagged("fountain_of_healing")
    if room is not None and old_nge is not None:
        _remove_exits_between(old_nge, room)
    if room is None:
        room = create_object("typeclasses.rooms.Room", key=FOUNTAIN_KEY)
        room.tags.add("fountain_of_healing", category=TAG_CAT)
    room.key = FOUNTAIN_KEY
    room.db.desc = FOUNTAIN_DESC
    room.db.healing_fountain = True
    room.db.safe = True
    _ensure_exit("exit_shrine_north_fountain", "north", nge, room)
    _ensure_exit("exit_fountain_south_shrine", "south", room, nge)
    basin = _tagged("fountain_basin")
    if basin is None:
        basin = create_object("typeclasses.objects.Object", key="a fountain of healing", location=room)
        basin.tags.add("fountain_basin", category=TAG_CAT)
        basin.locks.add("get:false()")
    for a in ("fountain", "basin", "water", "healing fountain"):
        basin.aliases.add(a)
    basin.db.desc = "Clear cold water fills the stone basin. Drink from the fountain to heal."
    return room



def ensure_slot_room():
    shrine = ObjectDB.objects.filter(db_key__iexact="Gnosis's Shrine").first()
    if shrine is None:
        return None
    room = _tagged("slot_machine_room")
    if room is None:
        room = create_object("typeclasses.rooms.Room", key="Lucky Lever Room")
        room.tags.add("slot_machine_room", category=TAG_CAT)
    room.key = "Lucky Lever Room"
    room.db.desc = (
        "One lantern lights this small room.\n"
        "A brass slot machine stands here,\n"
        "its three wheels behind glass.\n"
        "A pull costs 10 gold. Type pull.\n"
        "North returns to Gnosis's Shrine."
    )
    # The normal room view flattens desc; explicit short_desc preserves its lines.
    room.db.short_desc = room.db.desc
    room.db.safe = True
    _ensure_exit("exit_shrine_south_slot", "south", shrine, room)
    _ensure_exit("exit_slot_north_shrine", "north", room, shrine)
    machine = _tagged("slot_machine")
    if machine is None:
        machine = create_object("typeclasses.objects.Object", key="a brass slot machine", location=room)
        machine.tags.add("slot_machine", category=TAG_CAT)
        machine.locks.add("get:false()")
    if machine.location != room:
        machine.location = room
    for a in ("slot machine", "machine", "slot", "lever", "button"):
        machine.aliases.add(a)
    machine.db.slot_machine = True
    from world.slot_machine import DESCRIPTION
    machine.db.desc = DESCRIPTION
    return room


def ensure_travel_master_and_healer():
    nge = ObjectDB.objects.filter(db_key__iexact="Newbie Guild Entrance").first()
    if nge is None:
        return None, None
    master = _npc(
        "travelers_master_newbie", TRAVEL_MASTER_KEY, nge,
        "Master Corin Vale of the Travelers' Guild leans on a walking staff worn "
        "pale by a thousand roads. A rolled map sticks out of his pack, and his "
        "boots have outlived several owners. He knows every road out of Valenholm "
        "and most of the shortcuts. Type talk corin to hear about the guild, "
        "or join travelers to sign on. Anyone may join at any level.",
        ["corin", "vale", "master corin", "travelers master", "travel master",
         "traveler master", "wayfarer master", "travelers' guild master"],
        travelers_master_newbie=True,
    )
    fountain = ObjectDB.objects.filter(db_key__iexact=FOUNTAIN_KEY).first() or nge
    healer = _npc(
        "scar_healer_newbie", HEALER_KEY, fountain,
        "Beside the healing fountain, Sister Aldith keeps a small table of salves, "
        "clean linen and a bowl of spring water. She has the calm hands of someone "
        "who has stitched up more adventurers than she can count, and removes death "
        "scars for gold.",
        ["aldith", "sister aldith", "healer", "scar healer", "sister"],
        scar_healer=True,
    )
    return master, healer


def stock_lodestone():
    from world import evennia_systems as sysmod

    sysmod.GOODS.setdefault("lodestone", LODESTONE_GOOD)
    found = search_object_by_tag(key="sys_shopkeeper", category="systems_id")
    if not found:
        return False
    merchant = found[0]
    sells = [list(x) for x in (merchant.db.sells or [])]
    if not any(x[0] == "lodestone" for x in sells):
        sells.append(["lodestone", LODESTONE_PRICE])
        merchant.db.sells = sells
    return True


SCROLL_GOOD = {
    "key": "Scroll of Mending",
    "aliases": ["scroll", "mending", "scroll of mending", "healing scroll"],
    "plural": "scrolls of mending",
    "desc": "A strip of soft vellum inked with a gentle prayer. Read scroll to heal.",
    "material": "vellum",
    "weight": 0.05,
    "value": 25,
    "extra": {"consumable_id": "scroll_of_mending", "item_slug": "scroll_of_mending", "magic": True},
}

LODESTONE_PRICE = 150
LODESTONE_GOOD = {
    "key": "a lodestone",
    "aliases": ["lodestone", "stone", "guild lodestone", "lodestones"],
    "plural": "lodestones",
    "desc": ("A smooth grey stone, warm to the touch. Faint letters under the "
             "surface read: Adventurer Guild Entrance. Rub the lodestone to "
             "return there."),
    "material": "stone",
    "weight": 0.2,
    "value": 150,
    "extra": {"is_lodestone": True, "magic": True,
              "destination_name": "Adventurer Guild Entrance"},
}


def stock_gnosis():
    from world import gnosis, shop_economy

    shop_economy.register_goods()
    from world import evennia_systems as sysmod

    sysmod.GOODS.setdefault("scroll of mending", SCROLL_GOOD)
    g = gnosis.get_gnosis()
    if g is None:
        return False
    g.db.system_role = "merchant"
    g.db.sells = [["hp healing potion", 20], ["scroll of mending", 25]]
    g.db.buys = False
    return True


def build_onboarding():
    """Apply every onboarding world change. Safe to run repeatedly."""
    from world import evennia_systems as sysmod

    sysmod.GOODS.setdefault("lodestone", LODESTONE_GOOD)
    stats = {}
    try:
        from world.illium import sync_illium

        sync_illium()
        from world.town_portrait import apply_portrait_town

        stats["portrait"] = apply_portrait_town()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    stats["shops"] = move_shops()
    stats["fountain"] = bool(ensure_fountain())
    stats["slot"] = bool(ensure_slot_room())
    from world.reincarnation_portal import ensure_room as ensure_reincarnation_portal

    stats["reincarnation_portal"] = bool(ensure_reincarnation_portal())

    master, healer = ensure_travel_master_and_healer()

    try:
        from world import traveler_guild

        traveler_guild.ensure_guild_master()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    stats["travel_master"] = bool(master)
    stats["healer"] = bool(healer)
    stats["lodestone"] = stock_lodestone()
    stats["gnosis_stock"] = stock_gnosis()
    try:
        from world import onboarding_hints

        onboarding_hints.ensure_hint_script()
        stats["hint_script"] = True
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    return stats
