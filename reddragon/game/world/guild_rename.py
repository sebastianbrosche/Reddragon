"""Saved-data migration for the Shapeshifter rename and Dawnweaver staff mastery."""

import re
from collections.abc import Mapping, Sequence, Set

from django.db import transaction

OLD = "Skinchanger"
NEW = "Shapeshifter"
PATTERN = re.compile(r"skin[ _-]?changer", re.I)

GUILD_ATTRS = (
    "char_class", "main_guilds", "main_guild_levels", "freestanding_guild",
    "freestanding_levels", "sub_guilds", "sub_guild_levels", "guild_memberships",
    "guild_menu_learned", "guild_master_for", "guild_hall_for", "guild_order",
    "plaque_guild", "holm_plaque", "guild_spare",
)
SKILL_ATTRS = (
    "mastery", "mastery_spent", "practice_uses", "skills", "prestige_legacies",
    "guild_menu_learned", "guild_mastery_state",
)
DAWN = ("Dawnweaver", "cleric")
OTHER_MACE = ("Paladin", "Inquisitor of Dusk", "Grovekeeper", "warrior")


def rename_text(text):
    def sub(m):
        old = m.group(0)
        if old.isupper():
            return "SHAPESHIFTER"
        if old[:1].isupper():
            return "Shapeshifter"
        return "shapeshifter"
    return PATTERN.sub(sub, text)


def transform(value, fn):
    if isinstance(value, str):
        return fn(value)
    if isinstance(value, Mapping):
        return {transform(k, fn): transform(v, fn) for k, v in value.items()}
    if isinstance(value, Set):
        return {transform(v, fn) for v in value}
    if isinstance(value, tuple):
        return tuple(transform(v, fn) for v in value)
    if isinstance(value, Sequence) and not isinstance(value, (bytes, bytearray)):
        return [transform(v, fn) for v in value]
    return value


def _get(obj, key):
    return obj.attributes.get(key)


def migrate_character(obj):
    """Migrate one saved character or object in a short transaction."""
    changed = []
    with transaction.atomic():
        for key in GUILD_ATTRS:
            value = _get(obj, key)
            if value is None:
                continue
            plain = transform(value, lambda x: x)
            new = transform(value, rename_text)
            if new != plain:
                obj.attributes.add(key, new)
                changed.append(key)

        guilds = []
        for key in ("char_class", "main_guilds"):
            value = _get(obj, key)
            if isinstance(value, str):
                guilds.append(value)
            elif value is not None and hasattr(value, "__iter__"):
                guilds.extend(list(value))

        if any(g in DAWN for g in guilds) and not _get(obj, "dawnweaver_staff_migrated"):
            keep_mace = any(g in OTHER_MACE for g in guilds)
            for key in SKILL_ATTRS:
                value = _get(obj, key)
                if value is None:
                    continue
                plain = transform(value, lambda x: x)
                new = _move_skill(plain, keep_mace, key)
                if new != plain:
                    obj.attributes.add(key, new)
                    if key not in changed:
                        changed.append(key)
            obj.attributes.add("dawnweaver_staff_migrated", True)
    return changed


def _move_skill(value, keep_mace, parent=None):
    old, new = "mace mastery", "staff mastery"
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if parent == "guild_menu_learned" and isinstance(v, list):
                if k == "Dawnweaver":
                    out[k] = list(dict.fromkeys(new if x == old else x for x in v))
                else:
                    out[k] = v
                continue
            if k == old:
                if keep_mace:
                    out[k] = v
                existing = value.get(new)
                if isinstance(v, (int, float)) and isinstance(existing, (int, float)):
                    out[new] = max(v, existing)
                elif new not in value:
                    out[new] = v
                else:
                    out[new] = existing
            elif k == new and old in value:
                continue
            else:
                nested = parent in ("guild_mastery_state", "skills", "skill_deeds")
                out[k] = _move_skill(v, keep_mace, k) if nested and isinstance(v, (dict, list)) else v
        return out
    if isinstance(value, list):
        out = []
        for v in value:
            if v == old:
                if keep_mace:
                    out.append(v)
                out.append(new)
            else:
                out.append(v)
        return list(dict.fromkeys(out)) if all(isinstance(x, str) for x in out) else out
    return value


def migrate_object(obj):
    """Migrate world objects, including visible names, descriptions and tags."""
    changed = migrate_character(obj)
    with transaction.atomic():
        key = obj.key or ""
        if PATTERN.search(key):
            obj.key = rename_text(key)
            changed.append("key")
        is_guild_object = bool(
            _get(obj, "guild_master_for") or _get(obj, "guild_hall_for")
            or _get(obj, "plaque_guild") or obj.destination is not None
        )
        if is_guild_object:
            for attr in ("desc", "guild_mastery_state"):
                value = _get(obj, attr)
                if isinstance(value, str):
                    new = rename_text(value)
                elif attr == "guild_mastery_state" and isinstance(value, Mapping):
                    new = transform(value, rename_text)
                else:
                    continue
                if new != transform(value, lambda x: x):
                    obj.attributes.add(attr, new)
                    changed.append(attr)
            for tk, category in list(obj.tags.all(return_key_and_category=True)):
                tk = tk or ""
                if not PATTERN.search(tk):
                    continue
                obj.tags.add(rename_text(tk), category=category)
                # Old aliases remain usable when typed, but old lookup tags are removed.
                if category is not None:
                    obj.tags.remove(tk, category=category)
                changed.append("tag")
            for alias in list(obj.aliases.all()):
                if PATTERN.search(str(alias)):
                    new_alias = rename_text(str(alias))
                    if new_alias not in obj.aliases.all():
                        obj.aliases.add(new_alias)
                        changed.append("alias")
            if _get(obj, "guild_master_for") == NEW:
                obj.aliases.add("master shapeshifter")
                obj.aliases.add("shapeshifter")
            if _get(obj, "guild_hall_for") == NEW:
                obj.aliases.add("shapeshifter guild hall")
    return changed


def migrate_all(startup=False):
    """Idempotent startup migration. Each object is saved in its own short transaction."""
    from evennia.objects.models import ObjectDB
    from evennia.server.models import ServerConfig
    from evennia.typeclasses.models import Attribute

    once = "guild_rename_shapeshifter_dawnweaver_v1"
    full = not startup or not ServerConfig.objects.conf(once)
    ids = set(ObjectDB.objects.filter(db_key__icontains="skinchanger").values_list("id", flat=True))
    keys = set(GUILD_ATTRS)
    if full:
        keys.update(("mastery", "skills"))
    for attr in Attribute.objects.filter(db_key__in=sorted(keys)).iterator():
        value = attr.value
        text = repr(value)
        relevant = bool(PATTERN.search(text))
        if not relevant and attr.db_key in ("char_class", "main_guilds"):
            relevant = any(g == d for g in ([value] if isinstance(value, str) else list(value or [])) for d in DAWN)
        if relevant:
            ids.update(ObjectDB.objects.filter(db_attributes=attr).values_list("id", flat=True))

    report = {}
    seen = set()
    for oid in sorted(ids):
        obj = ObjectDB.objects.filter(id=oid).first()
        if obj is None:
            continue
        targets = [obj]
        if _get(obj, "guild_hall_for") in (OLD, NEW):
            targets.extend(list(ObjectDB.objects.filter(db_destination=obj)))
        for target in targets:
            if target.id in seen:
                continue
            seen.add(target.id)
            changed = migrate_object(target)
            if changed:
                report[target.id] = (target.key, changed)
    if startup and full:
        ServerConfig.objects.conf(once, True)
    return report


def safe_migrate_all():
    try:
        return migrate_all(startup=True)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return {}
