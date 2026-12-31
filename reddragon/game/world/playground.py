"""
Combat playground setup for HOLM:
  - Starter newbie weapons lying on the ground at the Adventurers\' Guild Entrance
    and on Longship Row just to the north (with automatic floor replenishment).
  - Achman the Judge in the Level Room (east of Adventurers\' Guild Entrance).
  - Hall of Guild Masters (southwest of Adventurers\' Guild Entrance) populated
    with Guild Master NPCs for every HOLM guild.
  - Conversation handlers for Achman and all Guild Masters.
"""

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

WEAPON_TAG_CATEGORY = "playground_weapon"
ACHMAN_TAG = "achman_judge"
GUILD_MASTER_TAG = "guild_master"

GUILD_LEVEL_GATE = 1

PLAYGROUND_WEAPONS = [
    {
        "id": "rusty_shortsword",
        "key": "a rusty shortsword",
        "aliases": ["shortsword", "sword", "rusty shortsword", "blade"],
        "weapon_type": "short blade",
        "weight": 1.1,
        "length": 62,
        "two_handed": False,
        "damage_bonus": 2,
        "stats": {"tp": 6},
        "stats_text": "Light iron shortsword (+2 melee damage, 1.1 kg, 62 cm).",
        "material": "iron",
        "condition": "worn but serviceable",
        "room": "guild",
        "desc": (
            "A well-used iron shortsword measuring 62 cm from pommel to point, "
            "weighing 1.1 kg in the hand. Patches of russet tarnish speckle the "
            "fuller, yet the bevelled edge still bites cleanly enough for a novice "
            "testing their nerve on Longship Row."
        ),
    },
    {
        "id": "notched_handaxe",
        "key": "a notched handaxe",
        "aliases": ["handaxe", "axe", "notched handaxe", "hatchet"],
        "weapon_type": "axe",
        "weight": 1.4,
        "length": 40,
        "two_handed": False,
        "damage_bonus": 3,
        "stats": {"tp": 7},
        "stats_text": "Heavy-headed iron handaxe (+3 melee damage, 1.4 kg, 40 cm).",
        "material": "iron and ash",
        "condition": "nicked along the beard",
        "room": "guild",
        "desc": (
            "A stout 40 cm ash haft fitted with a 1.4 kg wedge of forged iron. "
            "Three small notches mark the beard of the blade from old street "
            "brawls, and the balance favours brisk, chopping blows."
        ),
    },
    {
        "id": "ashwood_quarterstaff",
        "key": "an ashwood quarterstaff",
        "aliases": ["quarterstaff", "staff", "ashwood quarterstaff", "ashwood staff"],
        "weapon_type": "staff",
        "weight": 1.8,
        "length": 175,
        "two_handed": True,
        "damage_bonus": 2,
        "stats": {"tp": 6},
        "stats_text": "Two-handed ashwood quarterstaff (+2 melee damage, 1.8 kg, 175 cm).",
        "material": "ashwood",
        "condition": "smooth and sturdy",
        "room": "guild",
        "desc": (
            "A straight 175 cm length of seasoned ash weighing 1.8 kg, bound at "
            "both ends with hammered brass ferrules. Generations of guild "
            "apprentices have worn a pale sheen into its grip."
        ),
    },
    {
        "id": "iron_dagger",
        "key": "an iron dagger",
        "aliases": ["dagger", "iron dagger", "knife"],
        "weapon_type": "dagger",
        "weight": 0.45,
        "length": 28,
        "two_handed": False,
        "damage_bonus": 2,
        "stats": {"tp": 5},
        "stats_text": "Quick iron dagger (+2 melee damage, 0.45 kg, 28 cm).",
        "material": "iron",
        "condition": "keen and plain",
        "room": "both",
        "desc": (
            "A slim 28 cm iron dagger weighing only 0.45 kg, with a leather-wrapped "
            "hilt and a modest crossguard. Fast to draw and effortless to conceal "
            "against the ribs."
        ),
    },
    {
        "id": "studded_cudgel",
        "key": "a studded cudgel",
        "aliases": ["cudgel", "club", "studded cudgel", "mace"],
        "weapon_type": "blunt",
        "weight": 1.6,
        "length": 58,
        "two_handed": False,
        "damage_bonus": 3,
        "stats": {"tp": 7},
        "stats_text": "Oak cudgel with iron studs (+3 melee damage, 1.6 kg, 58 cm).",
        "material": "oak and iron",
        "condition": "solid and bruised",
        "room": "both",
        "desc": (
            "A 58 cm billet of knotted oak weighing 1.6 kg, banded near its "
            "heavy crown with two rings of blunt iron studs. Simple, brutal, "
            "and forgiving in an untrained fist."
        ),
    },
    {
        "id": "copper_spear",
        "key": "a copper spear",
        "aliases": ["spear", "copper spear", "pike"],
        "weapon_type": "polearm",
        "weight": 2.1,
        "length": 195,
        "two_handed": True,
        "damage_bonus": 3,
        "stats": {"tp": 8},
        "stats_text": "Two-handed copper-tipped spear (+3 melee damage, 2.1 kg, 195 cm).",
        "material": "pine and copper",
        "condition": "brightly burnished",
        "room": "guild",
        "desc": (
            "A 195 cm pine shaft weighing 2.1 kg, capped with a leaf-shaped "
            "copper spearhead riveted tight through a green-patinated socket. "
            "Its reach keeps snapping fangs and street blades at arm's length."
        ),
    },
]

# Evocative personal names for the Guild Masters of the fifteen guilds.
GUILD_MASTER_NAMES = {
    "Ironbound": "Master Aldric",
    "Sunblade": "Master Seraphina",
    "Iron Palm": "Master Kaelen",
    "Wardkeeper": "Master Orin",
    "Stormcaller": "Master Lyra",
    "Arcane Evoker": "Master Veyra",
    "Bonebinder": "Master Morvane",
    "Mindweaver": "Master Sylas",
    "Dawnweaver": "Master Helena",
    "Duskwarden": "Master Corvus",
    "Nightblade": "Master Vex",
    "Silvertongue": "Master Julian",
    "Earthshaper": "Master Rowan",
    "Wildshifter": "Master Fenris",
    "Cosmologist": "Master Asterion",
    "Ashen Fist": "Master Kaelen",
    "Sylvan Warden": "Master Rowan",
    "Stormbinder": "Master Lyra",
    "Aegisweaver": "Master Orin",
    "Ossuary": "Master Morvane",
    "Coven of Mind": "Master Sylas",
    "Inquisitor of Dusk": "Master Corvus",
    "Gilded Troupe": "Master Julian",
    "Grovekeeper": "Master Elowen",
    "Shapeshifter": "Master Fenris",
    "Paladin": "Ser Aldric Vance",
    "Cartographers' Guild": "Master Callen Mere",
    "Travelers' Guild": "Master Mira Wayfarer",
    "Navigators' Guild": "Captain Torin Sails",
    "Order of the Trap Assassin": "Master Nyx Harrow",
}


def guild_master_title(guild):
    """Return a clean, non-duplicated Guild Master display name and short title."""
    personal = GUILD_MASTER_NAMES.get(guild)
    if not personal or personal.startswith("Master of "):
        personal = "Elder %s" % guild
    shown = {"Shapeshifter": "Druid", "Grovekeeper": "Thornblade"}.get(guild, guild)
    if guild in ("Shapeshifter", "Grovekeeper"):
        personal = personal.replace(guild, shown)
    return "%s, %s Master" % (personal, shown)

FALLBACK_GUILDS = {
    "Ironbound": {
        "order": "Order of Steel",
        "aliases": ["ironbound", "warrior", "war"],
        "role": "Heavy-armoured frontline fighters and masters of melee steel.",
        "desc": "Steadfast soldiers who meet every blow head-on with broadsword and shield.",
    },
    "Arcane Evoker": {
        "order": "Order of the Veil",
        "aliases": ["evoker", "arcane evoker", "mage"],
        "role": "Scholars of destructive elemental and arcane fire.",
        "desc": "Channelers of raw flame, frost, and lightning.",
    },
    "Nightblade": {
        "order": "Order of Shadows",
        "aliases": ["nightblade", "rogue", "assassin"],
        "role": "Silent stalkers, ambushers, and blades in the dark.",
        "desc": "Opportunists who strike first from shadow and vanish before the reply.",
    },
    "Dawnweaver": {
        "order": "Order of Dawn and Dusk",
        "aliases": ["dawnweaver", "cleric", "healer"],
        "role": "Healers and bearers of sunlit wards.",
        "desc": "Devoted menders who sustain allies and turn back the dark.",
    },
}


def _guild_catalog():
    try:
        from world.guilds import GUILDS

        return {k: v for k, v in GUILDS.items() if k != "Adventurer"}
    except Exception:
        return dict(FALLBACK_GUILDS)


def guild_entrance():
    found = search_object_by_tag(key="adv_guild_entrance", category="iom_id")
    if found:
        return found[0]
    return ObjectDB.objects.filter(db_key__iexact="Adventurer Guild Entrance").first()


def cloud_road_north():
    ge = guild_entrance()
    if ge:
        for ex in ge.exits:
            if ex.key.lower() == "north" and ex.destination:
                return ex.destination
    return ObjectDB.objects.filter(db_key__icontains="Longship Row").first()


def achman_room():
    ge = guild_entrance()
    if ge:
        for ex in ge.exits:
            if ex.key.lower() == "east" and ex.destination:
                return ex.destination
    return ObjectDB.objects.filter(db_key__iexact="Level Room").first()


def guild_masters_room():
    ge = guild_entrance()
    if ge:
        for ex in ge.exits:
            if ex.key.lower() == "southwest" and ex.destination:
                return ex.destination
    found = ObjectDB.objects.filter(db_key__iexact="Hall of Guild Masters").first()
    if found:
        return found
    return ObjectDB.objects.filter(db_key__iexact="Portal Room").first()


def is_in_achman_room(char):
    loc = getattr(char, "location", None)
    ar = achman_room()
    if not loc:
        return False
    if ar and loc.id == ar.id:
        return True
    return (loc.key or "").strip().lower() in ("level room", "achman's hall")


def is_in_guild_masters_hall(char):
    loc = getattr(char, "location", None)
    gm = guild_masters_room()
    if not loc:
        return False
    if gm and loc.id == gm.id:
        return True
    key = (loc.key or "").strip().lower()
    if key in ("hall of guild masters", "portal room"):
        return True
    try:
        if loc.tags.get(category="guild_hall"):
            return True
    except Exception:
        pass
    return key.endswith("guild hall")


def _apply_weapon_spec(obj, spec):
    obj.key = spec["key"]
    obj.aliases.clear()
    for al in spec.get("aliases") or []:
        obj.aliases.add(al)
    obj.db.desc = spec["desc"]
    obj.db.category = "weapon"
    obj.db.slot = "wield"
    obj.db.weapon_type = spec["weapon_type"]
    obj.db.weight = spec["weight"]
    obj.db.length = spec["length"]
    obj.db.two_handed = bool(spec.get("two_handed", False))
    obj.db.damage_bonus = int(spec.get("damage_bonus", 2))
    obj.db.stats = dict(spec.get("stats") or {})
    obj.db.stats_text = spec.get("stats_text") or ""
    obj.db.material = spec.get("material") or "iron"
    obj.db.condition = spec.get("condition") or "serviceable"
    obj.db.playground_weapon_id = spec["id"]


def _floor_has_weapon(room, weapon_id):
    if not room:
        return True
    for obj in room.contents:
        if obj.db.playground_weapon_id == weapon_id:
            return True
    return False


def remove_loose_floor_weapons():
    """Remove loose starter/forged weapons scattered on starter and city floors."""
    removed = 0
    rooms = []
    ge = guild_entrance()
    if ge:
        rooms.append(ge)
    for r in ObjectDB.objects.filter(db_key__icontains="Longship Row"):
        if r not in rooms:
            rooms.append(r)
    for room in rooms:
        for obj in list(room.contents):
            if getattr(obj.db, "playground_weapon_id", None) or obj.tags.get(category=WEAPON_TAG_CATEGORY):
                obj.delete()
                removed += 1
    return removed


def cleanup_central_square():
    """Remove Birthday Machine and all Guild Masters from Tidebell Square, and ensure the campfire."""
    cs = ObjectDB.objects.filter(db_key__iexact="Tidebell Square").first()
    removed = 0
    if cs is not None:
        for obj in list(cs.contents):
            key_l = (obj.key or "").lower()
            if "birthday" in key_l:
                obj.delete()
                removed += 1
            elif getattr(obj.db, "guild_master_for", None) or "guild master of" in key_l:
                obj.delete()
                removed += 1
        try:
            from world import campfire
            campfire.ensure_central_square_campfire(room=cs)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    return removed


def ensure_playground_weapons():
    """No longer scatters loose forged weapons on floors; gear comes from sentient mobs and shops."""
    return 0


def replenish_floor_weapons():
    """No-op: gear comes from sentient monsters and shops, not room floors."""
    return 0


def ensure_achman_room():
    """Ensure Achman the Judge is properly configured east of the Adventurers\' Guild Entrance."""
    room = achman_room()
    if not room:
        return None
    room.db.desc = (
        "This grand chamber rises to a lofty, vaulted ceiling, lending it the solemn "
        "air of a hall of judgment. At its centre stands a towering podium of dark, "
        "polished wood, and upon it sits Achman the Judge, enthroned in a high-backed "
        "chair built into the podium itself. He governs the levels of HOLM and "
        "raises worthy adventurers as their experience grows. Type |wtalk achman|n "
        "to hear his counsel, or |wadvance|n when you have earned enough experience "
        "to gain a level."
    )
    achman = None
    for obj in room.contents:
        if "achman" in (obj.key or "").lower() or obj.tags.get(ACHMAN_TAG, category="playground_npc"):
            achman = obj
            break
    if achman is None:
        achman = create_object("typeclasses.cityfolk.CityNPC", key="Achman the Judge", location=room)
    achman.tags.add(ACHMAN_TAG, category="playground_npc")
    achman.locks.add("puppet:false();get:false()")
    achman.aliases.add("achman")
    achman.aliases.add("judge")
    achman.aliases.add("achman the judge")
    achman.db.desc = (
        "Achman sits erect upon his tall wooden dais, a silver-haired veteran whose "
        "steady grey eyes have weighed ten thousand novices. Ledger books stacked in "
        "neat columns rest at his elbow, recording every blow struck and every level "
        "earned in Valenholm. Speak with him (|wtalk achman|n) or type |wadvance|n to "
        "spend your earned experience and rise in level."
    )
    achman.db.condition = "He sits in calm authority."
    return achman


def ensure_guild_masters_hall():
    """Configure the Portal Room (southwest) and give each guild its own Guild Hall."""
    room = guild_masters_room()
    if not room:
        return 0
    try:
        from world.guild_menu import ensure_portal_room

        result = ensure_portal_room()
        if result.get("portal"):
            return int(result.get("halls", 0))
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    if room.key != "Hall of Guild Masters":
        room.key = "Hall of Guild Masters"
    room.aliases.add("Portal Room")
    room.aliases.add("guild masters")
    room.db.desc = (
        "This wide circular chamber hums with quiet arcane power beneath a ring of "
        "stone banners, one for each of the six Alpha Orders. Until their permanent guildhalls are raised "
        "across Valenholm and the wider realm, the Guild Masters of every HOLM "
        "order gather here together to greet promising recruits. Newcomers must "
        "first reach Level 3 with Achman (east of the Adventurers\' Guild Entrance) "
        "before swearing to a guild with |wjoin <guild>|n, and may then rise in "
        "their chosen order with |wadvance guild|n. Type |wguilds|n to list every "
        "order, or |wtalk <master>|n to speak with any Guild Master."
    )
    catalog = _guild_catalog()
    existing = {}
    for obj in room.contents:
        gname = obj.db.guild_master_for
        if gname:
            existing[gname] = obj

    created = 0
    for gname, gdata in catalog.items():
        personal = GUILD_MASTER_NAMES.get(gname, "Elder %s" % gname)
        npc_key = guild_master_title(gname)
        npc = existing.get(gname)
        if npc is None:
            npc = create_object("typeclasses.cityfolk.CityNPC", key=npc_key, location=room)
            created += 1
        else:
            npc.key = npc_key
        npc.tags.add(GUILD_MASTER_TAG, category="playground_npc")
        npc.locks.add("puppet:false();get:false()")
        npc.db.guild_master_for = gname
        npc.db.guild_order = gdata.get("order", "HOLM Order")
        npc.aliases.clear()
        npc.aliases.add(personal.lower())
        parts = personal.lower().split()
        if len(parts) >= 2:
            npc.aliases.add(parts[-1])
        npc.aliases.add(gname.lower())
        npc.aliases.add("master " + gname.lower())
        for al in gdata.get("aliases") or []:
            npc.aliases.add(al.lower())
        npc.db.desc = (
            "%s stands beneath the banner of %s (%s). %s "
            "Type |wtalk %s|n to hear what this order teaches, or |wguild %s|n to "
            "inspect its full skill and spell tree."
            % (
                personal,
                {"Shapeshifter": "Druid", "Grovekeeper": "Thornblade"}.get(gname, gname),
                gdata.get("order", ""),
                gdata.get("desc", ""),
                parts[-1] if parts else gname.lower(),
                {"Shapeshifter": "druid", "Grovekeeper": "thornblade"}.get(gname, gname.lower()),
            )
        )
        npc.db.condition = "They watch the hall with seasoned composure."
    return created


def ensure_guild_entrance_signpost():
    """Add a concise signpost hint inside Adventurers\' Guild Entrance if not already mentioned."""
    ge = guild_entrance()
    if not ge:
        return
    desc = ge.db.desc or ""
    marker = "Longship Row to the north"
    if marker not in desc:
        ge.db.desc = (
            desc.rstrip()
            + "\n\nNewcomers will find starter weapons lying on the floor, escalating "
            "monsters prowling just outside on Longship Row to the north, Achman the "
            "Judge waiting to the east to raise your level, and the Hall of Guild "
            "Masters to the southwest once you reach Level 3."
        )


def ensure_playground():
    """Idempotent setup called on server start."""
    ensure_guild_entrance_signpost()
    ensure_achman_room()
    masters = ensure_guild_masters_hall()
    # Guild halls are rebuilt above, so seat the Travelers' master after that.
    try:
        from world import traveler_guild

        traveler_guild.ensure_guild_master()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    cleaned_cs = cleanup_central_square()
    removed_floor = remove_loose_floor_weapons()
    try:
        from world import monsters as _mon
        _mon.dedupe_cloud_road_starters()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    return {
        "masters_created": masters,
        "weapons_created": 0,
        "central_square_cleaned": cleaned_cs,
        "floor_weapons_removed": removed_floor,
    }


# ------------------------------------------------------------ NPC dialogue
def guild_xp_to_next(guild_level):
    from world.canonical_levels import xp_to_next_guild

    return int(xp_to_next_guild(max(0, int(guild_level or 0))))


def handle_playground_talk(caller, target, topic=""):
    """Handle talk/greet/hail/ask with Achman or any Guild Master."""
    from world.combat import ensure_player_stats, xp_to_next
    from world import prestige as P

    if target is None:
        return None
    ensure_player_stats(caller)
    P.ensure(caller)

    if target.tags.get(ACHMAN_TAG, category="playground_npc") or "achman" in (target.key or "").lower():
        level = int(caller.db.level or 1)
        xp = int(caller.db.xp or 0)
        need = xp_to_next(level)
        cur_guild = P.char_class(caller)
        lines = [
            'Achman the Judge looks down from his podium and says: "Welcome, %s. You stand at Level %d with %d experience."'
            % (caller.key, level, xp),
        ]
        if xp >= need:
            lines.append(
                '"You have enough experience (%d / %d) to advance to Level %d. Type |wadvance|n right now and I shall raise you."'
                % (xp, need, level + 1)
            )
        else:
            lines.append(
                '"You need %d experience for Level %d (%d more to go). Step north from the Adventurers\' Guild Entrance onto Longship Row and slay the escalating foes there."'
                % (need, level + 1, need - xp)
            )
        if cur_guild == "Adventurer":
            if level < GUILD_LEVEL_GATE:
                lines.append(
                    '"Once you reach Level %d, walk southwest from the Adventurers\' Guild Entrance to the Hall of Guild Masters to swear your oath to one of the seven base guilds."'
                    % GUILD_LEVEL_GATE
                )
            else:
                lines.append(
                    '"You have already proven yourself past Level %d! Visit the Hall of Guild Masters southwest of the guild entrance and choose your calling with |wjoin <guild>|n."'
                    % GUILD_LEVEL_GATE
                )
        else:
            gl = int(caller.db.guild_level or 1)
            lines.append(
                '"You serve %s at Guild Level %d. Keep advancing your character levels here, and visit the Guild Masters southwest to raise your guild rank."'
                % (cur_guild, gl)
            )
        return "\n".join(lines)

    gname = target.db.guild_master_for
    if gname:
        catalog = _guild_catalog()
        gdata = catalog.get(gname, {})
        personal = GUILD_MASTER_NAMES.get(gname, target.key)
        level = int(caller.db.level or 1)
        cur_guild = P.char_class(caller)
        lines = [
            '%s inclines their head beneath the banner of %s (%s).'
            % (personal, gname, gdata.get("order", "")),
            '"%s"' % gdata.get("desc", "We train dedicated adventurers."),
        ]
        if cur_guild == gname:
            gl = int(caller.db.guild_level or 1)
            gneed = guild_xp_to_next(gl)
            xp = int(caller.db.xp or 0)
            lines.append(
                '"You stand with us at Guild Level %d. Raising your guild rank to %d requires %d experience (you hold %d). Type |wadvance guild|n when ready."'
                % (gl, gl + 1, gneed, xp)
            )
        elif cur_guild == "Adventurer":
            if level < GUILD_LEVEL_GATE:
                lines.append(
                    '"Before you may swear to %s, earn %d levels with Achman (east of the Adventurers\' Guild Entrance). You are currently Level %d. Type |wguild %s|n anytime to study our tree."'
                    % (gname, GUILD_LEVEL_GATE, level, gname.lower())
                )
            else:
                lines.append(
                    '"You have reached Level %d and earned the right to choose an order. Type |wguild %s|n to inspect our full tree, or |wjoin %s|n to swear your oath today."'
                    % (level, gname.lower(), gname.lower())
                )
        else:
            lines.append(
                '"You are already sworn to %s. Should you wish to change your path, use |wreincarnate %s|n."'
                % (cur_guild, gname.lower())
            )
        return "\n".join(lines)

    return None
