"""Rename the saved Valenholm city and its streets, once, at server start.

Illium and Valenholm were two names for the same harbour capital on Aethelgard.
The migration updates existing objects in place, so rooms, exits, inventories
and player homes remain connected. Internal builder tags and module paths stay
stable. Historical Islands of Myth archives are not part of this migration.
"""

import base64
import re
from collections import Counter, OrderedDict, defaultdict, deque

from django.db import transaction

VERSION_KEY = "valenholm_city_rename_v1"

GLOBAL = (('Illium City Bank', 'Valenholm City Bank'),
 ('Illium City Guards', 'Valenholm City Guards'),
 ('Illium City Guard', 'Valenholm City Guard'),
 ('Illium City Ecosystem', 'Valenholm City Ecosystem'),
 ('Illium city watch', 'Valenholm city watch'),
 ('Illium City', 'Valenholm'),
 ('Illium Holm', 'Aethelgard'),
 ('Illium', 'Valenholm'),
 ('Valenholm Central Square', 'Tidebell Square'),
 ('On Cloud Road between Gossamer and Titan', 'Longship Row'),
 ('Intersection of Gossamer and Cloud', 'Longship Row'),
 ('corner of Gossamer and Cloud', 'corner of Selvar Quay and Longship Row'),
 ('junction of Enchant and Cloud', 'junction of Juniper Walk and Longship Row'),
 ('Intersection of Azure and Illium', 'Keelward Gate'),
 ('On Azure Street between Enchant and Titan', 'Herring Row'),
 ('Intersection of Illium and Southern Wall', 'Wolfpine Gate'),
 ('Azure Street', 'Herring Row'),
 ('East Cloud Lane', 'Gullwind Lane'),
 ('West Cloud Lane', 'Ropewalk Lane'),
 ('Cloud Road', 'Longship Row'),
 ('North Market Street', 'Ambermarket Rise'),
 ('South Market Street', 'Anvilsmoke Street'),
 ('West Market Street', 'Juniper Walk'),
 ('East Market Street', "Bellkeepers' Walk"),
 ("Fishmongers' Street", 'Herring Row'),
 ("Fishmongers' Landing", 'Herring Landing'),
 ("Veldren's Tower", 'Skarvold Spire'),
 ("Flagon's Back Room", 'Drowned Dragon Back Room'),
 ('Flagon Moon Pendant', 'Dragonwake Pendant'),
 ('Fiery Flagon', 'Drowned Dragon'),
 ('Blu Moon', 'Saltglass Lantern'),
 ('Greasy Spoon', 'Tarred Kettle'),
 ('Pavilion of Gods', 'Ninefold Hearth'),
 ('Hall of Clans', 'Shieldfellow Longhouse'),
 ('Race Museum', 'Gallery of Kin'),
 ('Gossamer River', 'Selvar River'),
 ('Lorlings', 'Saltpines'),
 ('Lorling', 'Saltpine'),
 ('Myth Room', 'Hall of Sagas'))

LOCAL = (('Illium Central Square', 'Tidebell Square'),
 ('Central Square', 'Tidebell Square'),
 ('East Lane', 'Oarwright Alley'),
 ('South Gate Road', 'Wolfpine Road'),
 ('South Gate', 'Wolfpine Gate'),
 ('Harbor Gate', 'Keelward Gate'))

# Lowercase standalone "illium" is usually a stable map or zone identifier.
# Only these lowercase phrases are display text.
LOWER_CITY = {
    "illium ale",
    "illium's heart",
    "illium city guard",
    "illium city",
    "watchman of illium",
    "heart of illium",
    "fountain of illium",
    "cathedral of illium",
    "illium harbor quays",
}
RIGHT = r"(?![A-Za-z0-9_])"
LEFT = r"(?:(?<![A-Za-z0-9_])|(?<=\|[A-Za-z])|(?<=\\[nrt]))"


def _phrase(old):
    parts = []
    for ch in old:
        if ch == "'":
            parts.append(r"(?:\\'|['’])")
        elif ch == " ":
            parts.append(" ")
        else:
            parts.append(re.escape(ch))
    return "".join(parts)


def _compile(pairs):
    lookup = {}
    for old, new in pairs:
        key = old.lower()
        lookup.setdefault(key, (old, new))
    ordered = sorted(lookup, key=len, reverse=True)
    pattern = re.compile(
        LEFT + "(" + "|".join(_phrase(k) for k in ordered) + ")" + RIGHT,
        re.IGNORECASE,
    )
    return pattern, lookup


def _full(local):
    pairs = list(GLOBAL)
    if local:
        pairs += LOCAL
    # Correct the article before replacing the vowel-starting city name.
    for old, new in list(pairs):
        if old.lower().startswith("illium"):
            pairs.append(("an " + old, "a " + new))
    return _compile(pairs)


_GLOBAL = _full(False)
_LOCAL = _full(True)

LOWER_LOCAL = {
    "central square", "east lane", "south gate", "south gate road", "harbor gate",
}


def _case(found, old, new):
    normal = found.replace("\\'", "'").replace("’", "'")
    letters = [c for c in found if c.isalpha()]
    if len(letters) > 1 and found.isupper():
        result = new.upper()
    elif found.islower():
        result = new.lower()
    elif found[:1].islower() and new[:1].isupper():
        result = new[:1].lower() + new[1:]
    elif found.startswith("An ") and normal.lower().startswith("an illium"):
        result = "A " + new[2:]
    else:
        result = new
    if "\\'" in found:
        result = result.replace("'", "\\'")
    elif "’" in found:
        result = result.replace("'", "’")
    if found.startswith("An "):
        result = "A" + result[1:]
    return result


def _boundary(text, pos):
    return pos >= len(text) or not (text[pos].isalnum() or text[pos] == "_")


def rename_text(text, local=True, lowercase_local=False):
    """Return text with player-facing city names replaced. Safe to repeat."""
    if not text or not isinstance(text, str):
        return text
    pattern, lookup = _LOCAL if local else _GLOBAL

    def sub(m):
        found = m.group(1)
        normal = found.replace("\\'", "'").replace("’", "'").lower()
        old, new = lookup[normal]
        if normal == "east lane":
            before = m.string[max(0, m.start(1) - 9):m.start(1)].lower()
            if before.endswith("flooded "):
                return found
        if found.islower():
            # Keep stable lowercase identifiers unless they are known display text.
            if "illium" in normal and normal not in LOWER_CITY:
                whole = m.string[max(0, m.start(1) - 1):m.end(1) + 1]
                phrase = m.string[max(0, text.rfind(" ", 0, m.start(1))) : ]
                before = m.string[:m.start(1)]
                after = m.string[m.end(1):]
                # Multiword lowercase aliases and item names are display text.
                # Bare zone identifiers, paths and underscored keys stay unchanged.
                adjacent_words = (
                    bool(re.search(r"[a-z] $", before[-40:]))
                    or bool(re.match(r"(?: [a-z]|'s)", after[:3]))
                )
                internal = bool(re.search(r"[/\\]$", before)) or bool(re.match(r"[/\\.]", after))
                if not (normal in ("illium", "an illium") and adjacent_words and not internal):
                    return found
            if normal in LOWER_LOCAL and not lowercase_local:
                return found
        elif not (found[:1].isupper() or normal.startswith("an ") or normal.startswith("corner of")
                  or normal.startswith("junction of")):
            return found
        if normal.startswith("an illium") and found.startswith("An "):
            return "A " + new[2:]
        return _case(found, old, new)

    return pattern.sub(sub, text)


CITY_TAGS = ("illium_id", "valenholm_id", "main_city", "undercroft_id")
ATTACHED_ROOMS = {
    "fishmongers' landing", "south gate road", "valenholm harbor quays",
    "illium harbor quays", "valenholm merchant road", "cellar of the greasy spoon",
    "adventurer guild entrance", "portal room", "level room", "plaque rooms",
    "myth room", "newbie guild entrance", "silent room", "fountain of healing",
    "lucky lever room", "the sovereign antechamber", "the sovereign throne room",
}
SKIP_ATTRS = {
    "literacy", "illium_id", "iom_id", "map_zone", "area_id", "zone_id",
    "source_map", "log_slot",
}
PRESERVE_DICT_KEYS = {"source_map", "classic_name", "log_slot"}


def transform(value, local=True, context=None):
    if context is not None and isinstance(value, str):
        return rename_text(value, local=value_is_local(value, context))
    """Copy only containers that change, preserving packed object references."""
    t = type(value)
    if isinstance(value, str):
        return rename_text(value, local)
    if t in (dict, OrderedDict, defaultdict, Counter):
        changed = False
        out = []
        for k, v in value.items():
            nk = transform(k, local, context)
            nv = v if isinstance(k, str) and k in PRESERVE_DICT_KEYS else transform(v, local, context)
            if nk is not k and nk != k or nv is not v and not (isinstance(v, str) and nv == v):
                changed = True
            out.append((nk, nv))
        if not changed:
            return value
        if t is defaultdict:
            return defaultdict(value.default_factory, out)
        if t is Counter:
            return Counter(dict(out))
        return t(out)
    if t in (list, tuple, set, frozenset, deque):
        if t is tuple and value and value[0] in ("__packed_dbobj__", "__packed_session__"):
            return value
        out = [transform(v, local, context) for v in value]
        if not any(a is not b and not (isinstance(a, str) and a == b) for a, b in zip(value, out)):
            return value
        if t is deque:
            return deque(out, maxlen=value.maxlen)
        return t(out)
    return value


_PREFILTER = re.compile(
    "|".join(re.escape(w) for w in sorted({
        "illium", "cloud", "central", "gossamer", "enchant", "azure",
        "market", "fishmongers", "veldren", "flagon", "blu moon",
        "greasy spoon", "pavilion of gods", "hall of clans", "race museum",
        "lorling", "myth room", "east lane", "south gate", "harbor gate",
    })),
    re.IGNORECASE,
)


def _may_match(value):
    stack = [value]
    while stack:
        v = stack.pop()
        t = type(v)
        if isinstance(v, str):
            if _PREFILTER.search(v):
                return True
        elif t in (dict, OrderedDict, defaultdict, Counter):
            stack.extend(v.keys())
            stack.extend(v.values())
        elif t in (list, tuple, set, frozenset, deque):
            stack.extend(v)
    return False


def _changed(a, b):
    return a is not b and not (type(a) is str and type(b) is str and a == b)


def migrate_all(startup=False):
    from django.apps import apps
    from django.db.models import Q
    from evennia.objects.models import ObjectDB
    from evennia.server.models import ServerConfig
    from evennia.typeclasses.models import Attribute, Tag

    if startup and ServerConfig.objects.conf(VERSION_KEY):
        return {"skipped": True}

    report = {"objects": 0, "attributes": 0, "aliases": 0, "other": 0}
    with transaction.atomic():
        objects = {
            row[0]: row
            for row in ObjectDB.objects.values_list(
                "id", "db_key", "db_location_id", "db_destination_id",
                "db_home_id", "db_account_id", "db_typeclass_path",
            )
        }

        city = set(
            ObjectDB.objects.filter(db_tags__db_category__in=CITY_TAGS)
            .values_list("id", flat=True)
        )
        zone_ids = []
        # Collect zone markers below while scanning all attributes.
        for oid, row in objects.items():
            key = (row[1] or "").lower()
            if key in ATTACHED_ROOMS and "room" in (row[6] or "").lower():
                city.add(oid)
            elif "illium" in key and "room" in (row[6] or "").lower():
                city.add(oid)

        # Read packed values directly so this single pass does not instantiate
        # every game object or fill Evennia's shared memory caches.
        candidates = []
        for aid, key, value, strvalue, category, attrtype in (
            Attribute.objects.values_list(
                "id", "db_key", "db_value", "db_strvalue", "db_category", "db_attrtype"
            ).iterator(chunk_size=2000)
        ):
            if key == "map_zone" and value == "illium":
                zone_ids.append(aid)
            if (key or "").lower() in SKIP_ATTRS:
                continue
            actual = strvalue if strvalue is not None else value
            if _may_match(actual):
                candidates.append((aid, key, actual, strvalue is not None, category, attrtype))

        if zone_ids:
            city.update(
                ObjectDB.objects.filter(db_attributes__id__in=zone_ids).values_list("id", flat=True)
            )

        owners = defaultdict(list)
        candidate_ids = {c[0] for c in candidates}
        for model in apps.get_models():
            for field in model._meta.local_many_to_many:
                if field.related_model is not Attribute:
                    continue
                through = field.remote_field.through
                src = dst = None
                for f in through._meta.fields:
                    if f.is_relation and f.related_model is Attribute:
                        dst = f.attname
                    elif f.is_relation and f.related_model is model:
                        src = f.attname
                if src and dst and candidate_ids:
                    ids = list(candidate_ids)
                    for start in range(0, len(ids), 800):
                        qs = through.objects.filter(
                            **{dst + "__in": ids[start:start + 800]}
                        ).values_list(dst, src)
                        for aid, oid in qs:
                            owners[aid].append((model, oid))

        contents = defaultdict(list)
        for oid, row in objects.items():
            if row[2] is not None:
                contents[row[2]].append(oid)
        scoped = set(city)
        pending = list(city)
        while pending:
            parent = pending.pop()
            for child in contents.get(parent, ()):
                if child in scoped:
                    continue
                row = objects[child]
                # Player inventories are handled by the general rules below.
                if row[5] is not None:
                    continue
                scoped.add(child)
                pending.append(child)

        for aid, key, value, is_strvalue, category, attrtype in candidates:
            own = owners.get(aid, [])
            local = any(model is ObjectDB and oid in scoped for model, oid in own)
            if local:
                new = transform(value, local=True)
            else:
                home_like = bool(re.search(
                    r"home|location|room|place|destination|respawn|spawn|visited|discovered|travel|quest",
                    key or "", re.I,
                ))
                # A saved home reference is local when the object's home is in Valenholm.
                home_in_city = any(
                    model is ObjectDB and oid in objects and objects[oid][4] in city
                    for model, oid in own
                )
                new = transform(value, local=False,
                                context="home" if (home_like and home_in_city) or
                                (attrtype == "nick" and not own) else "other")
            if not local and home_like:
                # Exact saved destinations also occur on characters away from town.
                if isinstance(value, str) and value in EXACT_LOCAL:
                    is_other_room = any(
                        model is ObjectDB and oid in objects
                        and "room" in (objects[oid][6] or "").lower()
                        and oid not in city
                        for model, oid in own
                    )
                    if not is_other_room:
                        npc_outside = any(
                            model is ObjectDB and oid in objects and objects[oid][5] is None
                            and "character" not in (objects[oid][6] or "").lower()
                            for model, oid in own
                        )
                        if not npc_outside:
                            new = rename_text(value, local=True)
            if _changed(value, new):
                attr = Attribute.objects.get(pk=aid)
                if is_strvalue:
                    attr.db_strvalue = new
                    attr.save(update_fields=["db_strvalue"])
                else:
                    # Stored value is already packed. Write the packed form back.
                    attr.db_value = new
                    attr.save(update_fields=["db_value"])
                report["attributes"] += 1

        # Determine object changes after scanning, without loading unrelated objects.
        for oid, row in objects.items():
            key = row[1] or ""
            if not key or not _PREFILTER.search(key):
                continue
            if row[5] is not None or (row[6] or "") == "typeclasses.characters.Character":
                continue  # Never rename a player's character.
            local = oid in scoped or row[3] in city
            new = rename_text(key, local=local)
            if new != key:
                obj = ObjectDB.objects.get(pk=oid)
                obj.key = new
                report["objects"] += 1

        q = Q()
        for word in (
            "illium", "cloud", "central square", "gossamer", "enchant", "azure",
            "market street", "fishmongers", "veldren", "flagon", "blu moon",
            "greasy spoon", "pavilion of gods", "hall of clans", "race museum",
            "lorling", "myth room", "east lane", "south gate", "harbor gate",
        ):
            q |= Q(db_key__icontains=word)
        alias_targets = Q(db_tagtype="alias") | Q(db_category__in=("zone", "area", "city", "town", "district", "region"))
        tags = list(Tag.objects.filter(q & alias_targets))
        for tag in tags:
            for model in apps.get_models():
                for field in model._meta.local_many_to_many:
                    if field.related_model is not Tag:
                        continue
                    through = field.remote_field.through
                    if not through.objects.filter(**{
                        next(f.attname for f in through._meta.fields
                             if f.is_relation and f.related_model is Tag): tag.pk
                    }).exists():
                        continue
                    lookup = {field.name: tag.pk}
                    for obj in model.objects.filter(**lookup):
                        oid = obj.pk
                        if model is ObjectDB:
                            row = objects.get(oid)
                            if row and row[5] is not None:
                                continue
                            local = oid in scoped or bool(row and row[3] in city)
                        else:
                            local = False
                        new = rename_text(tag.db_key or "", local=local, lowercase_local=local)
                        if new == (tag.db_key or ""):
                            continue
                        if tag.db_tagtype == "alias":
                            handler = obj.aliases
                            old = tag.db_key
                            handler.remove(old)
                            handler.add(new)
                        else:
                            getattr(obj, field.name).remove(tag)
                            replacement, _ = Tag.objects.get_or_create(
                                db_key=new.lower(),
                                db_category=tag.db_category,
                                db_tagtype=tag.db_tagtype,
                                db_model=tag.db_model,
                                defaults={"db_data": tag.db_data},
                            )
                            getattr(obj, field.name).add(replacement)
                        report["aliases"] += 1

        from evennia.help.models import HelpEntry
        for entry in HelpEntry.objects.all().iterator():
            fields = []
            for name in ("db_key", "db_entrytext"):
                old = getattr(entry, name)
                new = rename_text(old, local=True)
                if old != new:
                    setattr(entry, name, new)
                    fields.append(name)
            if fields:
                entry.save(update_fields=fields)
                report["other"] += 1

        from evennia.scripts.models import ScriptDB
        for script in ScriptDB.objects.exclude(db_desc__isnull=True).exclude(db_desc=""):
            new = rename_text(script.db_desc, local=True)
            if new != script.db_desc:
                script.db_desc = new
                script.save(update_fields=["db_desc"])
                report["other"] += 1

        for conf in ServerConfig.objects.exclude(
            db_key__in=(VERSION_KEY, "delayed_tasks", "ticker_storage", "runtime", "on_demand_timers")
        ):
            value = conf.db_value
            if _may_match(value):
                new = transform(value, local=False)
                if _changed(value, new):
                    conf.db_value = new
                    conf.save(update_fields=["db_value"])
                    report["other"] += 1

        ServerConfig.objects.conf(VERSION_KEY, True)
    return report


EXACT_LOCAL = {old for old, _ in LOCAL}


def value_is_local(value, context):
    if context == "home" and value.strip().lower() in {x.lower() for x in EXACT_LOCAL}:
        return True
    low = value.lower()
    return "valenholm" in low or bool(re.search(r"(?<![a-z0-9_])illium(?![a-z0-9_])", low))


def safe_migrate_all():
    try:
        return migrate_all(startup=True)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return {}
