"""Runtime guard, home regions and startup migration for HOLM island species."""

import time

from django.db import transaction
from evennia.scripts.scripts import DefaultScript

from world import island_species as S

CONFIG_KEY = "holm_island_species_version"
HOME_TAG = "holm_species_home"
MOB_TAG = "holm_species_home_mob"

EXCLUDE_FLAGS = (
    "is_pet", "necro_minion", "summoned", "is_summoned", "companion_name",
    "companion_growth", "is_companion", "is_reanimated", "risen_undead",
    "druid_companion", "is_npc", "owner_key",
)


def island_of(room):
    if room is None:
        return None
    db = room.db
    explicit = S.canonical(db.species_island)
    if explicit:
        return explicit
    # Only rooms define geography.
    if getattr(room, "destination", None) is not None or db.is_monster:
        return None
    tags = list(room.tags.all(return_key_and_category=True))
    for key, cat in tags:
        if cat == "gnosis_newbie":
            return "gnosis"
    twin = S.area_island(None, db.room_id)
    if twin:
        return twin
    for value in (db.island_id, db.shop_island, db.island):
        found = S.canonical(value) if isinstance(value, str) else None
        if found:
            if found in ("north_twin_holm",) and str(value) == "twinned_holms":
                return S.area_island(None, db.room_id, db.zone) or found
            return found
    lair = db.lair_id
    if lair:
        # An unmodified Tiamat lair is still on Wyrmspire until its entrance moves.
        if lair == "lair_tiamat_sanctum":
            return "shattered_wyrmspire"
        if lair in S.AREA_ISLANDS:
            return S.AREA_ISLANDS[lair]
    found = S.area_island(db.area_id, db.room_id, db.zone)
    if found:
        return found
    for key, cat in tags:
        if cat == "island_zone":
            found = S.canonical(key)
            if found:
                return found
        if cat == "boss_lair_id":
            return "shattered_wyrmspire" if key == "lair_tiamat_sanctum" else S.AREA_ISLANDS.get(key)
        if cat in S.TAG_ISLANDS:
            return S.TAG_ISLANDS[cat]
        if cat == "sunward_id":
            return S.area_island("sunward_twinned", key)
    return None


def is_monster(obj):
    from typeclasses.monsters import Monster
    return isinstance(obj, Monster) or getattr(obj, "db_typeclass_path", "") == "typeclasses.monsters.Monster"


def excluded(mon):
    db = mon.db
    if getattr(mon, "has_account", False):
        return True
    return any(getattr(db, flag, None) for flag in EXCLUDE_FLAGS)


def raid_boss(mon):
    db = mon.db
    return bool(db.is_raid_boss or db.raid_boss or db.is_sovereign_boss
                or db.is_divine_avatar or (db.lair_id and db.is_boss))


def _set_aliases(mon, island):
    old = [str(a) for a in mon.aliases.all()]
    for a in old:
        new = S.reskin_text(a, island)
        if new != a:
            mon.aliases.remove(a)
            if new:
                mon.aliases.add(new)
    for key, cat in list(mon.tags.all(return_key_and_category=True)):
        if cat in (None, ""):
            # "me" and other harmless aliases are separate from tags.
            sp = S.classify(str(key))
            if sp and not S.allowed(sp, island):
                new = S.reskin_text(str(key), island)
                mon.tags.remove(key, category=cat)
                if new and new != key:
                    mon.tags.add(new, category=cat)


def enforce(mon, force=False):
    """Make one monster fit its island. Returns True if it changed anything."""
    if mon is None or not getattr(mon, "pk", None):
        return False
    room = mon.location
    if room is None:
        return False
    name = str(mon.key or "")
    marker = (room.pk, name)
    if not force and getattr(mon, "_species_checked", None) == marker:
        return False

    # Fast path: unknown and shared species need no room lookup.
    sp = S.classify(name)
    source_sp = None
    species_attr = mon.db.species
    if isinstance(species_attr, str) and species_attr:
        source_sp = S.classify(species_attr)
    if not sp and source_sp and not mon.db.species_original_name:
        sp = source_sp
    if not sp:
        mon._species_checked = marker
        return False
    if sp == "pest":
        mon._species_checked = marker
        return False

    island = island_of(room)
    if not island:
        mon._species_checked = marker
        return False
    if excluded(mon):
        mon._species_checked = marker
        return False

    db = mon.db
    if S.allowed(sp, island):
        mon._species_checked = marker
        return False

    story = db.species_story or S.outlier_reason(name, island, sp)
    if story and sp not in ("elf", "dragon"):
        db.species_story = str(story)
        desc = str(db.desc or "")
        if str(story) not in desc:
            db.desc = (desc.rstrip() + " " + str(story)).strip()
        mon._species_checked = marker
        return False

    if raid_boss(mon):
        if sp == "dragon":
            dest = home_room("dc_dragon_deep")
            if dest is not None:
                db.species_original_location = room.pk
                mon.location = dest
                mon.home = dest
                mon._species_checked = (dest.pk, name)
                return True
        # Other raid bosses remain in their designed lairs.
        reason = S.raid_story(name, island, sp)
        if reason:
            db.species_story = reason
            desc = str(db.desc or "")
            if reason not in desc:
                db.desc = (desc.rstrip() + " " + reason).strip()
        mon._species_checked = marker
        return False

    new = S.reskin_name(name, island)
    if new == name and source_sp and not S.allowed(source_sp, island):
        rep = S.replacement(source_sp, island)
        new = "%s the %s" % (name, rep) if db.proper_name else S.fix_article("a " + rep)

    from world import anatomy, mob_reboot_kits, monsters

    # Freeze name-derived mechanics before changing the visible species.
    if db.sentient is None:
        db.sentient = bool(monsters.is_sentient_monster(mon))
    if not db.anatomy_profile:
        db.anatomy_profile = anatomy.archetype_for(mon)
    if not any(getattr(db, a, None) for a in ("archetype", "reboot_archetype", "combat_archetype")):
        db.reboot_archetype = mob_reboot_kits.infer_mob_archetype(mon)

    if not db.species_original_name:
        db.species_original_name = name
        if db.short_name:
            db.species_original_short_name = str(db.short_name)
    db.species_island = island

    mon.key = new
    if db.short_name:
        short = str(db.short_name)
        rewritten = S.reskin_text(short, island)
        if rewritten == short:
            rewritten = new
            for art in ("a ", "an ", "the "):
                if rewritten.lower().startswith(art):
                    rewritten = rewritten[len(art):]
                    break
        db.short_name = rewritten
    if db.title:
        db.title = S.reskin_text(str(db.title), island)
    desc = str(db.desc or "")
    db.desc = S.native_description(new, island)

    new_sp = S.classify(new)
    if db.species:
        db.species = new_sp or new
    _set_aliases(mon, island)
    if new_sp:
        bare = new.lower()
        for art in ("a ", "an ", "the "):
            if bare.startswith(art):
                bare = bare[len(art):]
                break
        mon.aliases.add(bare)
    mon._species_checked = (room.pk, new)
    return True


def home_room(key):
    from evennia.objects.models import ObjectDB
    return ObjectDB.objects.filter(db_tags__db_category=HOME_TAG, db_tags__db_key=key).first()


def _tag(key, cat):
    from evennia.objects.models import ObjectDB
    return ObjectDB.objects.filter(db_tags__db_category=cat, db_tags__db_key=key).first()


# Compact playable home regions. The larger original Dark Caverns and Ogre
# Villages packs remain available as offline area data.
REGIONS = {
    "dark_caverns": {
        "island": "gloomhollow_isle",
        "anchors": [
            ("island_dock_room", "ashenreach_serpent_cove"),
            ("island_dock_room", "ashenreach_basalt_quay"),
        ],
        "entry": "dc_gate",
        "in": "dark caverns",
        "safe": "dc_gate",
        "rooms": [
            ("dc_gate", "Dark Caverns Landing", "A dry ledge marks the end of the undersea passage from Ashenreach. Warm air rises from the Dark Caverns beneath Gloomhollow Isle, carrying the smell of sulphur and old scales.", None),
            ("dc_demon_1", "Brimstone Descent", "Charred steps descend between pillars carved with horned faces. Demons crowd the lower steps, arguing over territory they all claim to own.", "demon"),
            ("dc_demon_2", "Demon Market of Cinders", "Rows of black stone stalls fill a vast chamber. The demons here trade in chains, contracts and occasionally one another.", "demon"),
            ("dc_demon_3", "Pit of Lesser Fiends", "A red glow leaks from cracks in the floor. Lesser demons scramble over one another toward the hottest cracks.", "demon"),
            ("dc_demon_4", "Hall of the Infernal Captains", "Iron banners hang from the ceiling, none of them quite straight. Demon captains muster their followers beneath them.", "demon"),
            ("dc_dragon_1", "Scaled Passage", "The walls have been polished smooth by centuries of passing scales. Dragons nest in the alcoves on either side.", "dragon"),
            ("dc_dragon_2", "Dragon Nursery Cavern", "Broken eggshells litter the gravel. Young dragons watch every step, while older ones pretend to sleep.", "dragon"),
            ("dc_dragon_3", "Hoard of the Sleeping Wings", "Coins and bent armour cover the floor beneath a ceiling lost in darkness. Several dragons lie across the hoard.", "dragon"),
            ("dc_dragon_4", "Sulphur Roost", "High ledges ring a lake of black water. Dragons crowd the ledges and glare down at intruders.", "dragon"),
            ("dc_dragon_deep", "Deep Dragon Throne", "The deepest chamber of the Dark Caverns opens into a vault large enough for the oldest dragons. A sealed stone arch leads toward the oldest royal sanctum.", "dragon"),
        ],
    },
    "ogre_town": {
        "island": "verdant_holm",
        "anchors": [
            ("verdant_id", "vh_campfire"),
            ("verdant_id", "vh_landing"),
        ],
        "entry": "ot_gate",
        "in": "ogre town",
        "safe": "ot_gate",
        "rooms": [
            ("ot_gate", "Ogre Town Gate", "Two tree trunks hold up a lintel three times the height of a person. Beyond it lies Ogre Town, home of every ogre clan on Verdant Holm.", None),
            ("ot_square", "Ogre Town Square", "Huge log huts surround a square of packed mud. Ogres haul baskets of fruit through the crowd and settle disputes by sitting on each other.", "ogre"),
            ("ot_market", "Ogre Town Market", "Market tables are single slabs of stone. Ogres trade whole roasted hogs, clubs and whatever else fits in a very large hand.", "ogre"),
            ("ot_hall", "Ogre Town Long Hall", "The long hall smells of smoke and wet bark. Ogre elders keep the clan records by scratching marks into the support beams.", "ogre"),
            ("ot_fields", "Ogre Town Yam Fields", "Broad fields of yams spread behind the town palisade. Ogres tend them between the villages that surround Ogre Town.", "ogre"),
            ("ot_pit", "Ogre Town Wrestling Pit", "A ring of boulders surrounds a muddy pit. Young ogres prove themselves here, usually with great enthusiasm and little technique.", "ogre"),
        ],
    },
    "misty_elf_camp": {
        "island": "misty_islands",
        "anchors": [
            ("elf_forest_room", "ef_misty_dock"),
            ("island_dock_room", "misty_dock"),
        ],
        "entry": "me_camp_1",
        "in": "misty elf settlements",
        "safe": "me_camp_1",
        "rooms": [
            ("me_camp_1", "Misty Elf Settlements", "The elves who once kept camps and silver groves beyond the Misty Islands returned here. A path leads north to their camp and east into the returned silver wood.", None),
            ("me_camp_2", "Elven Camp", "Green tents stand between silver birches. The elves dismantled their old camp on Frostmere and rebuilt it here, where the mist keeps outsiders guessing.", "elf"),
            ("me_camp_3", "Elven Camp Watch Posts", "Elven sentries sit on platforms tied into the birches. They insist this is a temporary camp, as they have for several generations.", "elf"),
            ("me_wood_1", "Silver Bough Wood", "Silver leaves hang motionless in the mist. These woods shelter the elves who left Highmarch and carried their saplings home.", "elf"),
            ("me_wood_2", "Silver Bough Hall", "A hall has been grown rather than built around living trunks. The elves here keep the songs of the people who returned to the Misty Islands.", "elf"),
        ],
    },
}


REGIONS["twin_cairns"] = {
    "island": "frostmere",
    "anchors": [("frostmere_id", "fm_pines"), ("frostmere_id", "fm_ridge"), ("frostmere_id", "fm_anchorage")],
    "entry": "et_gate",
    "in": "twin cairns",
    "safe": "et_gate",
    "rooms": [
        ("et_gate", "Twin Cairns Approach", "Two stacks of black stones stand on either side of a broad path through the snow. Each stack is carved with a different face.", None),
        ("et_longhouse", "Ettin Longhouse Yard", "A longhouse of mammoth ribs and timber shelters the Ettins of Frostmere. Paired hooks hold helmets beside every doorway.", "ettin"),
        ("et_quarry", "Frostmere Quarry of Echoes", "Ettins haul granite here for their cairns. One voice calls directions and a second voice from the same body corrects them.", "ettin"),
    ],
}


def _stats(kind, idx):
    if kind == "ettin":
        names = ["an ettin youth", "an ettin hunter", "an ettin warrior", "an ettin guard"]
        level = 10 + (idx % 4) * 2
        name = names[idx % len(names)]
        hp = 40 + level * 18
        return {
            "key": name,
            "desc": S.native_description(name, "frostmere"),
            "short_name": "ettin",
            "level": level,
            "base_level": level,
            "hp": hp,
            "max_hp": hp,
            "dmg_min": max(1, level // 2),
            "dmg_max": max(2, level),
            "xp_reward": level * level * 4,
            "attack_verb": "strikes",
            "sentient": True,
            "fixed_custom_stats": True,
            "stationary": True,
        }
    if kind == "demon":
        names = ["a brimstone demon", "a horned pit demon", "a chain-bound fiend", "a cinder demon"]
        level = 30 + (idx % 4) * 5
    elif kind == "dragon":
        names = ["a cavern dragon", "a black-scaled drake", "a deep cavern wyrm", "a bone-white dragon"]
        level = 35 + (idx % 5) * 5
    elif kind == "ogre":
        names = ["an ogre youth", "an ogre warrior", "an ogre hunter", "an ogre brute"]
        level = 11 + (idx % 4) * 3
    else:
        names = ["an elven scout", "an elven ranger", "an elven blade-dancer"]
        level = 12 + (idx % 4) * 3
    name = names[idx % len(names)]
    hp = 40 + level * 18
    return {
        "key": name,
        "desc": S.native_description(name, {
            "demon": "gloomhollow_isle", "dragon": "gloomhollow_isle",
            "ogre": "verdant_holm", "elf": "misty_islands",
        }[kind]),
        "short_name": name.split(" ", 1)[1],
        "level": level,
        "base_level": level,
        "hp": hp,
        "max_hp": hp,
        "dmg_min": max(1, level // 2),
        "dmg_max": max(2, level),
        "xp_reward": level * level * 4,
        "attack_verb": "strikes",
        "sentient": kind != "dragon",
        "fixed_custom_stats": True,
        "stationary": True,
    }


def _spawn_home(slot):
    from evennia.prototypes.spawner import spawn

    region, rid, idx = slot.split(":")
    idx = int(idx)
    rows = {r[0]: r for r in REGIONS[region]["rooms"]}
    kind = rows[rid][3]
    room = home_room(rid)
    if room is None or not kind:
        return None
    attrs = _stats(kind, idx)
    key = attrs.pop("key")
    attrs["species_home_slot"] = slot
    aliases = [attrs["short_name"], kind]
    objs = spawn({
        "typeclass": "typeclasses.monsters.Monster",
        "key": key,
        "location": room,
        "aliases": aliases,
        "tags": [(slot, MOB_TAG)],
        "attrs": list(attrs.items()),
    })
    return objs[0] if objs else None


def _connect(src, dst, key, tag):
    from evennia.utils.create import create_object
    ex = _tag(tag, HOME_TAG + "_exit")
    if ex is None:
        used = {str(e.key).lower() for e in src.exits}
        final = key
        if final.lower() in used:
            final = key + " passage"
        ex = create_object("typeclasses.exits.Exit", key=final, location=src, destination=dst)
        ex.tags.add(tag, category=HOME_TAG + "_exit")
    return ex


def build_homes():
    """Build playable homes for the Dark Caverns, ogres and returning elves."""
    from evennia.utils.create import create_object

    built = {}
    for region, spec in REGIONS.items():
        anchor = None
        for cat, key in spec["anchors"]:
            anchor = _tag(key, cat)
            if anchor is not None:
                break
        if anchor is None:
            continue
        rooms = {}
        for rid, title, desc, kind in spec["rooms"]:
            room = _tag(rid, HOME_TAG)
            if room is None:
                room = create_object("typeclasses.rooms.Room", key=title)
                room.tags.add(rid, category=HOME_TAG)
                room.db.desc = desc
                room.db.area_id = region
                room.db.room_id = rid
                room.db.species_island = spec["island"]
                room.db.safe = kind is None
                room.db.width_m = 30.0 if region == "dark_caverns" else 16.0
                room.db.ceiling_m = 25.0 if region == "dark_caverns" else None
                room.db.enclosure = "open"
            rooms[rid] = room
        ids = list(rooms)
        entry = rooms[spec["entry"]]
        _connect(anchor, entry, spec["in"], region + ":in")
        _connect(entry, anchor, "out", region + ":out")
        for i in range(1, len(ids)):
            a, b = rooms[ids[i - 1]], rooms[ids[i]]
            _connect(a, b, "north", "%s:%d:n" % (region, i))
            _connect(b, a, "south", "%s:%d:s" % (region, i))
        for rid, room in rooms.items():
            kind = next(r[3] for r in spec["rooms"] if r[0] == rid)
            if not kind:
                continue
            for j in range(3):
                idx = ids.index(rid) + j
                slot = "%s:%s:%d" % (region, rid, idx)
                _spawn_home(slot)
        built[region] = len(rooms)

    _explain_teacher_npcs()
    if built:
        _ensure_respawn_script()
    return built


TEACHER_STORIES = {
    "Yyvonne, a golden dragon in human form":
        "Yyvonne left the Dark Caverns after quarrelling with the dragon elders over who owned the warmest roost, and now teaches in this separate guild realm.",
    "Esssthr'sss, the flame serpent":
        "Esssthr'sss arrived from Sunward Cape as an emissary of the lizardmen, bringing a trade pact that the guild has been reading for three hundred years.",
}


def _explain_teacher_npcs():
    from evennia.objects.models import ObjectDB

    for obj in ObjectDB.objects.filter(db_typeclass_path__endswith="CityNPC",
                                       db_key__in=list(TEACHER_STORIES)):
        reason = TEACHER_STORIES[obj.key]
        desc = str(obj.db.desc or "")
        if reason not in desc:
            obj.db.desc = (desc.rstrip() + " " + reason).strip()
            obj.db.species_story = reason


class SpeciesHomeRespawnScript(DefaultScript):
    def at_script_creation(self):
        self.key = "holm_species_home_respawn"
        self.desc = "Restores slain monsters in the species home regions."
        self.interval = 300
        self.persistent = True

    def at_repeat(self):
        from evennia.objects.models import ObjectDB

        alive = set(
            ObjectDB.objects.filter(db_tags__db_category=MOB_TAG)
            .values_list("db_tags__db_key", flat=True)
        )
        existing_rooms = set(
            ObjectDB.objects.filter(db_tags__db_category=HOME_TAG)
            .values_list("db_tags__db_key", flat=True)
        )
        for region, spec in REGIONS.items():
            ids = [r[0] for r in spec["rooms"]]
            for rid, _, _, kind in spec["rooms"]:
                if not kind or rid not in existing_rooms:
                    continue
                for j in range(3):
                    slot = "%s:%s:%d" % (region, rid, ids.index(rid) + j)
                    if slot not in alive:
                        _spawn_home(slot)


def _restore_species_due(self, now=None):
    import time
    from evennia.objects.models import ObjectDB

    now = time.time() if now is None else now
    alive = set(
        ObjectDB.objects.filter(db_tags__db_category=MOB_TAG)
        .values_list("db_tags__db_key", flat=True)
    )
    existing_rooms = set(
        ObjectDB.objects.filter(db_tags__db_category=HOME_TAG)
        .values_list("db_tags__db_key", flat=True)
    )
    before = dict(self.db.missing_since or {})
    missing = {}
    for region, spec in REGIONS.items():
        ids = [r[0] for r in spec["rooms"]]
        for rid, _, _, kind in spec["rooms"]:
            if not kind or rid not in existing_rooms:
                continue
            for j in range(3):
                slot = "%s:%s:%d" % (region, rid, ids.index(rid) + j)
                if slot in alive:
                    continue
                since = float(before.get(slot, now))
                # Detected within 60 seconds, restored after 160 seconds,
                # and checked again within another 60 seconds.
                if now - since >= 160:
                    _spawn_home(slot)
                else:
                    missing[slot] = since
    if missing != before:
        self.db.missing_since = missing


SpeciesHomeRespawnScript.restore_due = _restore_species_due
SpeciesHomeRespawnScript.at_repeat = _restore_species_due


def _ensure_respawn_script():
    from evennia.scripts.models import ScriptDB
    from evennia.utils.create import create_script

    if not ScriptDB.objects.filter(db_key="holm_species_home_respawn").exists():
        create_script("world.island_species_runtime.SpeciesHomeRespawnScript",
                      key="holm_species_home_respawn")


def move_tiamat_lair():
    """Reconnect Tiamat's intact lair to the deepest Dark Cavern."""
    from evennia.objects.models import ObjectDB

    dest = home_room("dc_dragon_deep")
    if dest is None:
        return False
    inside = _tag("lair_tiamat_sanctum_secret_in", "boss_lair_exit")
    outside = _tag("lair_tiamat_sanctum_secret_out", "boss_lair_exit")
    rooms = list(ObjectDB.objects.filter(db_tags__db_category="boss_lair_id",
                                         db_tags__db_key="lair_tiamat_sanctum",
                                         db_typeclass_path="typeclasses.rooms.Room"))
    if not inside or not outside or not rooms:
        return False
    inside.location = dest
    outside.destination = dest
    for room in rooms:
        room.db.species_island = "gloomhollow_isle"
    return True


def migrate_rooms():
    """Rename non-city wilderness rooms that still advertise a foreign race."""
    from django.db.models import Q
    from evennia.objects.models import ObjectDB

    q = Q()
    for word in ("elf", "elven", "elves", "drow", "goblin", "orc", "kobold",
                 "troll", "ogre", "dragon", "demon", "dwarf", "dwarven"):
        q |= Q(db_key__icontains=word)
    changed = 0
    for room in ObjectDB.objects.filter(q, db_typeclass_path="typeclasses.rooms.Room").distinct():
        if room.db.species_island or room.db.lair_id:
            continue
        island = island_of(room)
        # Leave the capital and its streets to the separate city rename.
        if not island or island == "aethelgard":
            continue
        title = str(room.key or "")
        sp = S.classify(title)
        if not sp or S.allowed(sp, island):
            continue
        if room.db.safe or room.db.public_shop_room:
            continue
        new = S.reskin_name(title, island)
        if new != title:
            room.db.species_original_room_name = title
            room.aliases.add(title)
            room.key = new
            desc = str(room.db.desc or "")
            room.db.desc = S.reskin_text(desc, island)
            changed += 1
    return changed


def monster_type_paths():
    from django.db.models import Q
    from evennia.objects.models import ObjectDB

    paths = set(ObjectDB.objects.filter(
        Q(db_typeclass_path="typeclasses.monsters.Monster")
        | Q(db_typeclass_path__endswith=".Monster")
    ).values_list("db_typeclass_path", flat=True).distinct())
    # Include subclasses of Monster already loaded by the game.
    from typeclasses.monsters import Monster
    stack = list(Monster.__subclasses__())
    while stack:
        cls = stack.pop()
        paths.add(cls.__module__ + "." + cls.__name__)
        stack.extend(cls.__subclasses__())
    return paths or {"typeclasses.monsters.Monster"}


def ensure_ettin_home():
    """Build only the new Ettin home on servers that already ran the species migration."""
    from evennia.utils.create import create_object

    spec = REGIONS["twin_cairns"]
    if home_room(spec["entry"]) is not None:
        return False
    anchor = None
    for cat, key in spec["anchors"]:
        anchor = _tag(key, cat)
        if anchor is not None:
            break
    if anchor is None:
        return False
    with transaction.atomic():
        previous = None
        for i, (rid, title, desc, kind) in enumerate(spec["rooms"]):
            room = create_object("typeclasses.rooms.Room", key=title)
            room.tags.add(rid, category=HOME_TAG)
            room.db.desc = desc
            room.db.area_id = "twin_cairns"
            room.db.room_id = rid
            room.db.species_island = "frostmere"
            room.db.safe = kind is None
            room.db.width_m = 24.0
            room.db.enclosure = "open"
            if previous is None:
                _connect(anchor, room, spec["in"], "twin_cairns:in")
                _connect(room, anchor, "out", "twin_cairns:out")
            else:
                _connect(previous, room, "north", "twin_cairns:%d:n" % i)
                _connect(room, previous, "south", "twin_cairns:%d:s" % i)
            previous = room
            if kind:
                for j in range(3):
                    _spawn_home("twin_cairns:%s:%d" % (rid, i + j))
        _ensure_respawn_script()
    return True


def migrate(force=False):
    """Version-flagged, idempotent migration. Returns counts or a skipped result."""
    from evennia.objects.models import ObjectDB
    from evennia.server.models import ServerConfig

    if not force and str(ServerConfig.objects.conf(CONFIG_KEY, default="") or "") == str(S.VERSION):
        if ensure_ettin_home():
            return {"skipped": True, "ettin_home": True}
        return {"skipped": True}

    started = time.time()
    result = {"reskinned": 0, "scanned": 0}
    with transaction.atomic():
        result["homes"] = build_homes()
        result["tiamat_moved"] = move_tiamat_lair()
        rows = list(ObjectDB.objects.filter(
            db_typeclass_path__in=monster_type_paths(),
            db_location__isnull=False,
        ).values_list("id", "db_key", "db_location_id"))
        result["scanned"] = len(rows)
        islands = {}
        candidates = []
        for oid, name, loc in rows:
            sp = S.classify(str(name or ""))
            if not sp or sp == "pest":
                continue
            if loc not in islands:
                room = ObjectDB.objects.filter(id=loc).first()
                islands[loc] = island_of(room)
            island = islands[loc]
            if island and not S.allowed(sp, island):
                candidates.append(oid)
        for start in range(0, len(candidates), 200):
            for mon in ObjectDB.objects.filter(id__in=candidates[start:start + 200]):
                if enforce(mon, force=True):
                    result["reskinned"] += 1
        result["rooms"] = migrate_rooms()
        ServerConfig.objects.conf(CONFIG_KEY, value=S.VERSION)
    result["seconds"] = round(time.time() - started, 3)
    return result


def safe_migrate():
    try:
        result = migrate()
        if not result.get("skipped"):
            from evennia.utils import logger
            logger.log_info("HOLM island species migration: %s" % result)
        return result
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
        return None
