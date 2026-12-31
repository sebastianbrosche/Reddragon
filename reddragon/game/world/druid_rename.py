"""
Druid and Thornblade rename migration (Sebastian, 31 Dec 2026, 12:14).

Stored guild keys stay as they are: the nature base is stored as
"Shapeshifter" and shown as Druid, the druid fighter branch is stored as
"Grovekeeper" and shown as Thornblade. So no character loses its guild.

This migration only repairs saved data that holds a display name:
  "Druid" -> "Shapeshifter", "Thornblade" -> "Grovekeeper"
in char_class, guild lists and guild level dicts.

It also fixes the Portal Room doors: the old "druid" door led to the
Grovekeeper hall. It now leads to the nature base hall, and the fighter
branch gets a "thornblade" door.

No em dashes or en dashes.
"""

FIX = {"druid": "Shapeshifter", "thornblade": "Grovekeeper"}

LIST_ATTRS = ("main_guilds", "sub_guilds")
DICT_ATTRS = ("main_guild_levels", "sub_guild_levels", "freestanding_levels",
              "guild_memberships", "guild_menu_learned")
SINGLE_ATTRS = ("char_class", "freestanding_guild", "subguild")


def _fix(name):
    if isinstance(name, str) and name.strip().lower() in FIX:
        return FIX[name.strip().lower()]
    return name


def migrate_character(char):
    changed = []
    for attr in SINGLE_ATTRS:
        val = char.attributes.get(attr)
        new = _fix(val)
        if new != val:
            char.attributes.add(attr, new)
            changed.append(attr)
    for attr in LIST_ATTRS:
        val = char.attributes.get(attr)
        if val is not None and not isinstance(val, (str, dict)) and hasattr(val, "__iter__"):
            new = []
            for g in val:
                g2 = _fix(g)
                if g2 not in new:
                    new.append(g2)
            if list(val) != new:
                char.attributes.add(attr, new)
                changed.append(attr)
    for attr in DICT_ATTRS:
        val = char.attributes.get(attr)
        if isinstance(val, dict) or hasattr(val, "items"):
            data = dict(val)
            new = {}
            for k, v in data.items():
                k2 = _fix(k)
                if k2 in new and isinstance(v, list) and isinstance(new[k2], list):
                    new[k2] = list(new[k2]) + [x for x in v if x not in new[k2]]
                else:
                    new[k2] = v
            if new != data:
                char.attributes.add(attr, new)
                changed.append(attr)
    return changed


def migrate_portal():
    from world import guild_menu as GM

    portal = GM._portal_room()
    if portal is None:
        return "no portal room"
    notes = []
    base_hall = GM._find_hall("Shapeshifter")
    fighter_hall = GM._find_hall("Grovekeeper")
    druid_exit = None
    thorn_exit = None
    for ex in portal.exits:
        if ex.key.lower() == "druid":
            druid_exit = ex
        elif ex.key.lower() == "thornblade":
            thorn_exit = ex
    if druid_exit is not None and base_hall is not None and druid_exit.destination != base_hall:
        if fighter_hall is not None and thorn_exit is None:
            from evennia.utils.create import create_object
            thorn_exit = create_object("typeclasses.exits.Exit", key="thornblade", location=portal,
                                      destination=fighter_hall)
            thorn_exit.db.guild_reveal_for = "Grovekeeper"
            for acc in ("view", "traverse"):
                thorn_exit.locks.add("%s:guild_revealed()" % acc)
            notes.append("thornblade door created")
        druid_exit.destination = base_hall
        notes.append("druid door now leads to the Druid base hall")
    if druid_exit is not None:
        for al in ("grove", "grovekeeper", "thornblade"):
            if al in [str(a).lower() for a in druid_exit.aliases.all()]:
                druid_exit.aliases.remove(al)
        for al in ("shapeshifter", "shifter", "druids"):
            druid_exit.aliases.add(al)
        druid_exit.db.guild_reveal_for = "Shapeshifter"
    if thorn_exit is not None:
        for al in ("grovekeeper", "grove"):
            thorn_exit.aliases.add(al)
    return "; ".join(notes) or "portal doors already right"


def migrate_all():
    from evennia.objects.models import ObjectDB

    count = 0
    for obj in ObjectDB.objects.filter(db_typeclass_path__contains="characters.Character"):
        try:
            if migrate_character(obj):
                count += 1
        except Exception:
            pass
    portal = ""
    try:
        portal = migrate_portal()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
        portal = "portal migration failed"
    return {"characters_fixed": count, "portal": portal}


def safe_migrate_all():
    try:
        return migrate_all()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
        return {}
