"""
HOLM barbarian invasions: Viking longship raids on coastal towns.

Sebastian (31 Dec 2026): now and then barbarians come in Viking longships and
try to take over a town. Players either help the town or help the raiders.
Slaying all the raiders wins great warrior equipment.

Flow of one raid:
  1. Horn.    A horn sounds on the horizon (one broadcast line).
  2. Landing. After HORN_LEAD seconds, 8 to 20 raiders land at a ferry dock:
              a chieftain, two or three named champions, and raiders.
  3. March.   The warband pushes from the dock to the town square or hall
              over 20 to 40 minutes. Town levy meet them on the way and the
              two sides fight each other on every tick.
  4. Result.  Town wins if the whole warband, chieftain included, is slain.
              Raiders win if the chieftain holds the square when the march
              time runs out, or if the levy is wiped out while he holds it.
  5. After.   A raider win leaves the town occupied until players slay the
              occupation garrison, or until the next Great Flood.

Players pick a side with "raid join town" or "raid join raiders".

Evennia first: one persistent DefaultScript drives every raid, raiders and
levy are ordinary Monster objects so normal combat works, state lives on the
script so reloads keep it, and the odds read the sitting ruler from
world.ruler_ascendancy. Reputation and Outlaw status use
world.town_reputation. Gold uses world.shop_economy.

Lines are plain and uncoloured. No em dashes or en dashes.
"""

from __future__ import annotations

import random
import time

from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_object, create_script
from evennia.utils.search import search_script

SCRIPT_KEY = "holm_barbarian_raids"
TICK = 30

HORN_LEAD = 120                 # seconds between the horn and the landing
MARCH_MIN = 20 * 60             # shortest march from dock to square
MARCH_MAX = 40 * 60             # longest march
GAP_MIN = 3 * 3600              # quiet time between raids
GAP_MAX = 6 * 3600
FIRST_GAP_MIN = 45 * 60         # quiet time after the script first starts
FIRST_GAP_MAX = 90 * 60
WARBAND_MIN = 8
WARBAND_MAX = 20
GARRISON_SIZE = 5               # occupiers left behind after a raider win
RETREAT_SECONDS = 90            # beaten raiders linger this long, then sail

SIDE_TOWN = "town"
SIDE_RAIDERS = "raiders"

DEFENDER_REP = 15
RAIDER_REP = -30
MAYOR_GOLD_BASE = 150
MAYOR_GOLD_PER_KILL = 25
MAYOR_GOLD_CAP = 600
PLUNDER_BASE = 120
PLUNDER_PER_RAIDER = 30
RETAKE_REP = 10
RETAKE_GOLD = 100
RAIDER_PRICE_MULT = 1.5

RAID_TAG = "holm_raid"
RAID_CAT = "barbarian_raid"

# Ferry dock id (world.ferry_service) -> town id (world.town_reputation).
# Gnosis is left out: it is the newbie island.
DOCK_TOWNS = {
    "main:misty": "valenholm",
    "main:ravenmoor": "valenholm",
    "main:verdant": "valenholm",
    "main:frostmere": "valenholm",
    "main:sunward": "valenholm",
    "main:ironcoast": "valenholm",
    "main:ashenreach": "valenholm",
    "misty_dock": "misty_islands",
    "ravenmoor_wharf": "ravenmoor",
    "verdant_landing": "verdant_holm",
    "frostmere_anchorage": "frostmere",
    "sunward_quay": "sunward_cape",
    "north_twin_dock": "north_twin_holm",
    "south_twin_dock": "south_twin_holm",
    "ironcoast_pier": "ironcoast_isle",
    "ashenreach_quay": "ashenreach_archipelago",
    "stormveil_mooring": "stormveil_atoll",
    "obsidian_wharf": "obsidian_expanse",
    "wyrmspire_anchorage": "shattered_wyrmspire",
}

# Raider level by island distance band (world.island_shops distance).
TOWN_LEVEL = {
    "valenholm": 22,
    "gnosis": 12,
    "misty_islands": 22,
    "ironcoast_isle": 24,
    "verdant_holm": 24,
    "ravenmoor": 24,
    "sunward_cape": 24,
    "north_twin_holm": 24,
    "south_twin_holm": 24,
    "frostmere": 28,
    "ashenreach_archipelago": 28,
    "stormveil_atoll": 32,
    "obsidian_expanse": 36,
    "shattered_wyrmspire": 40,
}

# Sitting ruler archetype (world.ruler_archetypes) shifts the odds lightly.
# levy: levy strength multiplier. raid: raid chance multiplier.
# reward: defender gold multiplier.
RULER_EFFECTS = {
    "tyrant": {"levy": 1.25, "raid": 1.0, "reward": 1.0},
    "paranoid": {"levy": 1.3, "raid": 0.8, "reward": 1.0},
    "bureaucrat": {"levy": 1.1, "raid": 1.0, "reward": 1.0},
    "pirate_lord": {"levy": 0.8, "raid": 1.5, "reward": 1.1},
    "drunkard": {"levy": 0.75, "raid": 1.2, "reward": 1.0},
    "miser": {"levy": 0.85, "raid": 1.0, "reward": 0.7},
    "merchant_prince": {"levy": 1.0, "raid": 1.1, "reward": 1.3},
    "peacemaker_queen": {"levy": 1.1, "raid": 0.6, "reward": 1.0},
    "zealot": {"levy": 1.15, "raid": 1.0, "reward": 1.0},
    "calculating_lord": {"levy": 1.05, "raid": 1.0, "reward": 1.0},
}

CHIEFTAIN_NAMES = (
    "Skarde Ironjaw", "Hrolf the Red", "Yngvar Crow-Feeder", "Bersi Shipbreaker",
    "Orm Wave-Wolf", "Ketil Broadaxe", "Hallvard Grim", "Styrkar Saltbeard",
)
CHAMPION_NAMES = (
    "Svala Shieldbreaker", "Ulf One-Ear", "Ragna Axe-Hand", "Toki the Tall",
    "Ingrid Skullsplitter", "Harek Mast-Climber", "Thorvald Ox", "Astrid Keen-Edge",
    "Egil Frost-Eye", "Gudrun Bear-Cloak",
)
RAIDER_KINDS = (
    "a longship raider", "a fur-cloaked raider", "a scarred shieldman",
    "a raider axeman", "a spear-armed sea rover",
)
LEVY_KINDS = ("a spearman of the town levy", "a levy bowman", "a levy shieldbearer")

# Great warrior equipment. Mid tier, matched to Dharan tier 3 pieces such as
# the Ancient axe of the vikings, the Round steel shield and the War helmet.
WARRIOR_GEAR = {
    "raven_crested_helm": {
        "key": "a raven-crested war helm",
        "aliases": ["war helm", "raven helm", "helm"],
        "category": "armor", "slot": "head", "material": "iron and raven feathers",
        "weight": 2.4, "armor_bonus": 3, "tier": 3,
        "stats": {"ac": 26, "str": 12, "con": 6, "tier": 3},
        "armor_proc": "raven_cry", "proc_chance": 0.15,
        "desc": "A heavy iron helm with a raven worked into the brow. The feathers along the crest are stiff with old salt.",
    },
    "bearded_war_axe": {
        "key": "a bearded war axe",
        "aliases": ["war axe", "bearded axe", "axe"],
        "category": "weapon", "slot": "weapon", "weapon_type": "axe", "length": "90 cm",
        "material": "iron and ash wood", "weight": 3.1, "damage_bonus": 7, "tier": 3,
        "stats": {"min_dmg": 40, "max_dmg": 93, "str": 10, "tier": 3},
        "proc_type": "sunder_crack", "proc_chance": 0.21, "proc_power": 1.2,
        "desc": "The lower edge of the blade hooks down like a beard, made to catch a shield rim and drag it aside.",
    },
    "longship_broadaxe": {
        "key": "a longship broadaxe",
        "aliases": ["broadaxe", "longship axe"],
        "category": "weapon", "slot": "weapon", "weapon_type": "axe", "length": "120 cm",
        "two_handed": True, "material": "iron and oak", "weight": 4.6,
        "damage_bonus": 9, "tier": 3,
        "stats": {"min_dmg": 45, "max_dmg": 100, "str": 14, "tier": 3},
        "proc_type": "thunder_thump", "proc_chance": 0.22, "proc_power": 1.25,
        "desc": "A wide axe head on a long oak haft, the kind swung from a deck rail. It rings when it lands.",
    },
    "painted_round_shield": {
        "key": "a painted round shield",
        "aliases": ["round shield", "painted shield", "shield"],
        "category": "armor", "slot": "shield", "material": "lime wood, leather and iron",
        "weight": 5.0, "armor_bonus": 4, "tier": 3,
        "stats": {"ac": 46, "con": 8, "dex": 6, "block_bonus": 4, "tier": 3},
        "armor_proc": "shield_bash", "proc_chance": 0.15,
        "desc": "A round lime wood shield with an iron boss, painted in red and white quarters that have faded to rust and bone.",
    },
    "riveted_sea_mail": {
        "key": "a riveted sea mail shirt",
        "aliases": ["sea mail", "mail shirt", "mail"],
        "category": "armor", "slot": "torso", "material": "riveted iron rings",
        "weight": 9.0, "armor_bonus": 4, "tier": 3,
        "stats": {"ac": 36, "con": 12, "tier": 3, "resistances": {"physical": 3}},
        "armor_proc": "mail_shrug", "proc_chance": 0.15,
        "desc": "Thousands of riveted rings, oiled against the sea. The hem is patched where an older owner was less lucky.",
    },
}

ARMOR_PROC_LINES = {
    "raven_cry": "The raven on your war helm seems to shriek, and your blow lands harder for {damage} extra damage.",
    "shield_bash": "You turn the blow on your round shield and bash back for {damage} damage.",
    "mail_shrug": "Your sea mail turns the worst of it, and you recover {heal} health.",
}


# ----------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------

def _now():
    return time.time()


def _is_player(char):
    if char is None or not hasattr(char, "db"):
        return False
    if getattr(char.db, "is_monster", False):
        return False
    try:
        return bool(char.has_account)
    except Exception:
        return False


def town_name(town):
    try:
        from world import town_reputation
        return town_reputation.town_name(town)
    except Exception:
        return str(town or "").replace("_", " ").title()


def _plain(value):
    from collections.abc import Mapping
    if isinstance(value, Mapping):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


def broadcast(text):
    """One short line to everyone connected."""
    try:
        from evennia.server.sessionhandler import SESSION_HANDLER
        for sess in SESSION_HANDLER.get_sessions():
            try:
                sess.msg(text)
            except Exception:
                pass
    except Exception:
        pass


def _room_msg(room, text):
    if room is None:
        return
    try:
        room.msg_contents(text)
    except Exception:
        pass


def _obj(pk):
    if not pk:
        return None
    from evennia.objects.models import ObjectDB
    return ObjectDB.objects.filter(id=int(pk)).first()


def _alive(obj):
    if obj is None or getattr(obj, "pk", None) is None:
        return False
    try:
        return int(obj.db.hp or 0) > 0 and obj.location is not None
    except Exception:
        return False


# ----------------------------------------------------------------------
# Script and state
# ----------------------------------------------------------------------

class BarbarianRaidScript(DefaultScript):
    """Persistent ticker for longship raids."""

    def at_script_creation(self):
        self.key = SCRIPT_KEY
        self.desc = "HOLM barbarian longship raids on coastal towns."
        self.interval = TICK
        self.persistent = True
        self.start_delay = True
        _init_defaults(self)

    def at_start(self, **kwargs):
        _init_defaults(self)

    def at_repeat(self):
        try:
            tick(script=self)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()


def _find_script():
    found = search_script(SCRIPT_KEY)
    return found[0] if found else None


def _init_defaults(scr, now=None, rng=None):
    now = float(now if now is not None else _now())
    rng = rng or random
    if getattr(scr.db, "raids", None) is None:
        scr.db.raids = {}
    if getattr(scr.db, "occupied", None) is None:
        scr.db.occupied = {}
    if getattr(scr.db, "next_raid_at", None) is None:
        scr.db.next_raid_at = now + rng.uniform(FIRST_GAP_MIN, FIRST_GAP_MAX)
    if getattr(scr.db, "raid_counter", None) is None:
        scr.db.raid_counter = 0
    if getattr(scr.db, "enabled", None) is None:
        scr.db.enabled = True


def ensure_raid_script(now=None):
    scr = _find_script()
    if scr is None:
        scr = create_script(
            "world.barbarian_raids.BarbarianRaidScript",
            key=SCRIPT_KEY, interval=TICK, persistent=True, autostart=True,
        )
    _init_defaults(scr, now=now)
    try:
        if not scr.is_active:
            scr.start()
    except Exception:
        pass
    install_hooks()
    return scr


def _raids(scr):
    return _plain(getattr(scr.db, "raids", None) or {})


def _save_raids(scr, raids):
    scr.db.raids = raids


def _occupied(scr):
    return _plain(getattr(scr.db, "occupied", None) or {})


def startup():
    """Called from server start and reload."""
    ensure_raid_script()
    install_hooks()


# ----------------------------------------------------------------------
# Ruler hook
# ----------------------------------------------------------------------

def ruler_effect(town=None):
    """Light odds shift from the sitting ruler archetype."""
    archetype = None
    name = None
    try:
        from world import ruler_ascendancy
        ruler = ruler_ascendancy.get_ruler() or {}
        archetype = ruler.get("archetype")
        name = ruler.get("name")
    except Exception:
        pass
    eff = dict(RULER_EFFECTS.get(archetype or "", {"levy": 1.0, "raid": 1.0, "reward": 1.0}))
    try:
        from world import ruler_ascendancy
        if ruler_ascendancy.is_guards_withdrawn(town=town)[0]:
            eff["levy"] = eff.get("levy", 1.0) * 0.6
    except Exception:
        pass
    eff["archetype"] = archetype
    eff["name"] = name
    return eff


# ----------------------------------------------------------------------
# Towns, docks and paths
# ----------------------------------------------------------------------

def resolve_town(text):
    """Town id from a player typed name, or None."""
    want = " ".join(str(text or "").lower().replace("_", " ").replace("-", " ").split())
    if not want:
        return None
    towns = sorted(set(DOCK_TOWNS.values()))
    for town in towns:
        names = {town.replace("_", " "), town_name(town).lower()}
        if want in names:
            return town
    for town in towns:
        names = {town.replace("_", " "), town_name(town).lower()}
        if any(want in n or n.startswith(want) for n in names):
            return town
    if want in ("valenholm", "illium", "aethelgard", "main island", "city"):
        return "valenholm"
    return None


def docks_for_town(town):
    return [dock for dock, t in DOCK_TOWNS.items() if t == town]


def _dock_room(dock_id):
    try:
        from world import ferry_service
        room = ferry_service.dock_room(dock_id)
        if room is not None:
            return room
        if dock_id in ferry_service.ISLAND_DOCKS:
            return ferry_service.find_room_by_key(ferry_service.ISLAND_DOCKS[dock_id])
    except Exception:
        pass
    return None


def _is_ferry_exit(ex):
    key = (ex.key or "").lower()
    if key.startswith("ferry") or key.startswith("gangway"):
        return True
    try:
        from world import ferry_service
        if ferry_service.is_deck(ex.destination):
            return True
    except Exception:
        pass
    return False


def _goal_room(town, dock):
    """The square or hall the warband marches on."""
    from evennia.objects.models import ObjectDB
    if town == "valenholm":
        tagged = list(ObjectDB.objects.get_by_tag(key="I_15_26", category="illium_id"))
        tagged = [r for r in tagged if r.location is None and r.destination is None]
        if tagged:
            return tagged[0]
        hit = ObjectDB.objects.filter(db_key__iexact="Tidebell Square").first()
        if hit is not None:
            return hit
    try:
        from world import island_shops
        hit = island_shops._find("town:" + town)
        if hit is not None:
            return hit
    except Exception:
        pass
    name = town_name(town).lower()
    for room in ObjectDB.objects.filter(db_typeclass_path__icontains="Room"):
        key = (room.key or "").lower()
        if name in key and ("square" in key or "hall" in key):
            return room
    return None


def _neighbours(room):
    out = []
    for ex in list(getattr(room, "exits", []) or []):
        dest = ex.destination
        if dest is None or _is_ferry_exit(ex):
            continue
        if getattr(dest.db, "hidden_shop", None):
            continue
        out.append(dest)
    return out


def find_path(start, goal, max_depth=14):
    """Shortest room path from start to goal, as a list of rooms."""
    if start is None:
        return []
    if goal is None or start == goal:
        return [start]
    prev = {start.id: None}
    rooms = {start.id: start}
    frontier = [start]
    for _ in range(max_depth):
        nxt = []
        for room in frontier:
            for dest in _neighbours(room):
                if dest.id in prev:
                    continue
                prev[dest.id] = room.id
                rooms[dest.id] = dest
                if dest.id == goal.id:
                    path = [dest.id]
                    while prev[path[-1]] is not None:
                        path.append(prev[path[-1]])
                    return [rooms[i] for i in reversed(path)]
                nxt.append(dest)
        frontier = nxt
        if not frontier:
            break
    return [start]


def _inland_path(start, steps=3):
    """Fallback when no square is found: walk inland away from the dock."""
    path = [start]
    seen = {start.id}
    cur = start
    for _ in range(steps):
        options = [d for d in _neighbours(cur) if d.id not in seen]
        if not options:
            break
        cur = options[0]
        seen.add(cur.id)
        path.append(cur)
    return path


# ----------------------------------------------------------------------
# Spawning
# ----------------------------------------------------------------------

def _monster_stats(level):
    try:
        from world import monster_grading as MG
        hp = int(MG.monster_hp_for_level(level))
        lo, hi = MG.monster_damage_for_level(level)
        return hp, int(lo), int(hi)
    except Exception:
        return 40 + 12 * level, 4 + level, 8 + 2 * level


def _spawn_fighter(room, key, level, raid_id, town, role, hp_mult=1.0, dmg_mult=1.0, desc=""):
    mob = create_object("typeclasses.monsters.Monster", key=key, location=None)
    hp, lo, hi = _monster_stats(level)
    mob.db.level = int(level)
    mob.db.max_hp = max(10, int(round(hp * hp_mult)))
    mob.db.hp = mob.db.max_hp
    mob.db.dmg_min = max(1, int(round(lo * dmg_mult)))
    mob.db.dmg_max = max(mob.db.dmg_min + 1, int(round(hi * dmg_mult)))
    mob.db.xp_reward = int(level) * 60 * (3 if role == "chieftain" else 2 if role == "champion" else 1)
    mob.db.fixed_custom_stats = True
    mob.db.fixed_xp_reward = True
    mob.db.short_name = key
    mob.db.desc = desc
    mob.db.raid_id = raid_id
    mob.db.raid_town = town
    mob.db.raid_role = role
    mob.db.aggressive = role not in ("levy",)
    mob.tags.add(RAID_TAG, category=RAID_CAT)
    if role in ("chieftain", "champion"):
        mob.db.proper_name = True
    # Move without hooks: island shop rooms refuse ordinary monsters.
    mob.move_to(room, quiet=True, move_hooks=False)
    return mob


def _spawn_warband(raid, dock, rng):
    size = rng.randint(WARBAND_MIN, WARBAND_MAX)
    level = int(TOWN_LEVEL.get(raid["town"], 24))
    champ_count = 2 if size < 14 else 3
    chief_name = rng.choice(CHIEFTAIN_NAMES)
    champ_names = rng.sample(CHAMPION_NAMES, champ_count)
    ids = {"chieftain": None, "champions": [], "raiders": []}
    chief = _spawn_fighter(
        dock, chief_name, level + 3, raid["id"], raid["town"], "chieftain",
        hp_mult=2.2, dmg_mult=1.3,
        desc="The chieftain of the longship warband, heavy with rings taken from other towns.",
    )
    ids["chieftain"] = chief.id
    for name in champ_names:
        champ = _spawn_fighter(
            dock, name, level + 1, raid["id"], raid["town"], "champion",
            hp_mult=1.5, dmg_mult=1.15,
            desc="A named champion of the warband, sworn to the chieftain.",
        )
        ids["champions"].append(champ.id)
    for i in range(size - 1 - champ_count):
        raider = _spawn_fighter(
            dock, rng.choice(RAIDER_KINDS), level, raid["id"], raid["town"], "raider",
            desc="A sea raider in salt-stiff leather, shield slung on the back.",
        )
        ids["raiders"].append(raider.id)
    return ids, size


def _spawn_levy(raid, path, rng, levy_mult):
    size = max(4, int(round(raid["size"] * 0.7 * levy_mult)))
    level = int(TOWN_LEVEL.get(raid["town"], 24))
    ids = []
    spots = path[1:] or path
    for i in range(size):
        room = spots[min(len(spots) - 1, (i * len(spots)) // max(1, size))]
        if i >= size - 2:
            room = path[-1]
        levy = _spawn_fighter(
            room, rng.choice(LEVY_KINDS), level, raid["id"], raid["town"], "levy",
            desc="A townsfolk levy fighter, holding a spear that was a hay fork last week.",
        )
        ids.append(levy.id)
    raid["levy_start"] = size
    return ids


# ----------------------------------------------------------------------
# Raid lifecycle
# ----------------------------------------------------------------------

def _active_raid_for_town(raids, town):
    for raid in raids.values():
        if raid.get("town") == town and raid.get("phase") in ("horn", "march"):
            return raid
    return None


def start_raid(town=None, now=None, rng=None, script=None, horn_lead=None, march=None):
    """Sound the horn for a raid on a town. Returns the raid dict or None."""
    scr = script or ensure_raid_script(now=now)
    rng = rng or random
    now = float(now if now is not None else _now())
    raids = _raids(scr)
    occupied = _occupied(scr)
    if town is None:
        choices = sorted(set(DOCK_TOWNS.values()))
        choices = [t for t in choices if not _active_raid_for_town(raids, t) and t not in occupied
                   and any(_dock_room(d) is not None for d in docks_for_town(t))]
        if not choices:
            return None
        town = rng.choice(choices)
    town = resolve_town(town) or town
    if town not in set(DOCK_TOWNS.values()):
        return None
    if _active_raid_for_town(raids, town):
        return None
    docks = [d for d in docks_for_town(town) if _dock_room(d) is not None]
    if not docks:
        return None
    dock_id = rng.choice(docks)
    dock = _dock_room(dock_id)
    goal = _goal_room(town, dock)
    path = find_path(dock, goal) if goal is not None else [dock]
    if len(path) < 2:
        path = _inland_path(dock)
    scr.db.raid_counter = int(scr.db.raid_counter or 0) + 1
    raid_id = "raid%d" % int(scr.db.raid_counter)
    lead = float(HORN_LEAD if horn_lead is None else horn_lead)
    duration = float(march if march is not None else rng.uniform(MARCH_MIN, MARCH_MAX))
    raid = {
        "id": raid_id,
        "town": town,
        "dock": dock_id,
        "phase": "horn",
        "horn_at": now,
        "land_at": now + lead,
        "march_seconds": duration,
        "path": [r.id for r in path],
        "step": 0,
        "size": 0,
        "units": {},
        "levy": [],
        "sides": {},
        "kills": {},
        "levy_kills": {},
        "retake": bool(town in occupied),
    }
    raids[raid_id] = raid
    _save_raids(scr, raids)
    broadcast("A horn sounds on the horizon, out beyond the %s." % _dock_label(dock_id))
    return raid


def _dock_label(dock_id):
    try:
        from world import ferry_service
        return ferry_service.short_name(dock_id).lower() + " sea road"
    except Exception:
        return "sea"


def _land(scr, raid, now, rng):
    dock = _dock_room(raid["dock"]) or _obj((raid.get("path") or [None])[0])
    if dock is None:
        raid["phase"] = "done"
        return
    units, size = _spawn_warband(raid, dock, rng)
    raid["units"] = units
    raid["size"] = size
    path = [_obj(pk) for pk in raid["path"]]
    path = [r for r in path if r is not None]
    raid["path"] = [r.id for r in path]
    eff = ruler_effect(raid["town"])
    raid["levy"] = _spawn_levy(raid, path, rng, float(eff.get("levy", 1.0)))
    raid["phase"] = "march"
    raid["landed_at"] = now
    raid["ends_at"] = now + float(raid["march_seconds"])
    steps = max(1, len(path) - 1)
    raid["step_seconds"] = float(raid["march_seconds"]) / steps
    raid["next_step_at"] = now + raid["step_seconds"]
    _room_msg(dock, "Longships grind onto the stones. Raiders jump down with their shields high.")
    broadcast("Longships have landed at the %s. Raiders march on %s." % (
        _dock_room_name(dock), town_name(raid["town"])))


def _dock_room_name(dock):
    return dock.key if dock is not None else "docks"


def _warband_ids(raid):
    units = raid.get("units") or {}
    ids = []
    if units.get("chieftain"):
        ids.append(units["chieftain"])
    ids.extend(units.get("champions") or [])
    ids.extend(units.get("raiders") or [])
    return ids


_DYING = set()


def _living(ids):
    return [o for o in (_obj(pk) for pk in ids or []) if _alive(o) and o.id not in _DYING]


def _move_unit(mob, room):
    if mob is None or room is None or mob.location == room:
        return
    try:
        mob.move_to(room, move_hooks=False)
    except Exception:
        pass


def _advance(raid, now):
    path = raid["path"]
    if raid["step"] >= len(path) - 1:
        return
    if now < float(raid.get("next_step_at") or 0):
        return
    raid["step"] += 1
    raid["next_step_at"] = float(raid.get("next_step_at") or now) + float(raid.get("step_seconds") or 60)
    room = _obj(path[raid["step"]])
    for mob in _living(_warband_ids(raid)):
        _move_unit(mob, room)
    # Levy fall back toward the square ahead of the warband.
    levy = _living(raid.get("levy"))
    if levy and raid["step"] < len(path) - 1:
        hold = _obj(path[min(len(path) - 1, raid["step"] + 1)])
        for guard in levy:
            if guard.location != room:
                _move_unit(guard, hold)
    _room_msg(room, "The warband pushes in, shields locked, and the town levy meets them.")


def _npc_battle(raid, rng):
    """Levy and raiders in the same room trade blows."""
    raiders = _living(_warband_ids(raid))
    levy = _living(raid.get("levy"))
    if not raiders or not levy:
        return
    rooms = {}
    for mob in raiders:
        rooms.setdefault(mob.location.id, {"r": [], "l": []})["r"].append(mob)
    for guard in levy:
        if guard.location.id in rooms:
            rooms[guard.location.id]["l"].append(guard)
    for group in rooms.values():
        r_side, l_side = group["r"], group["l"]
        if not r_side or not l_side:
            continue
        # Each levy fighter has a small chance to fell a raider, and the reverse.
        for _ in l_side:
            if rng.random() < 0.06 and r_side:
                victim = _pick_victim(r_side, rng)
                _fell(victim, None)
                r_side = [m for m in r_side if _alive(m)]
        for _ in r_side:
            if rng.random() < 0.07 and l_side:
                victim = rng.choice(l_side)
                _fell(victim, None)
                l_side = [m for m in l_side if _alive(m)]


def _pick_victim(raiders, rng):
    """Levy prefer ordinary raiders, then champions, and the chieftain last."""
    ordinary = [m for m in raiders if m.db.raid_role == "raider"]
    champs = [m for m in raiders if m.db.raid_role == "champion"]
    pool = ordinary or champs or raiders
    return rng.choice(pool)


def _fell(mob, killer):
    if mob is None or not _alive(mob):
        return
    room = mob.location
    from world.combat_display import colored_death_line
    death = colored_death_line(mob)
    try:
        mob.delete()
    except Exception:
        return
    if room is not None:
        _room_msg(room, death)


def _chieftain_alive(raid):
    units = raid.get("units") or {}
    return _alive(_obj(units.get("chieftain")))


def _at_goal(raid):
    return raid.get("step", 0) >= len(raid.get("path") or [1]) - 1


def _resolve_check(scr, raid, now, rng):
    if raid["phase"] != "march":
        return
    if not _living(_warband_ids(raid)):
        _town_wins(scr, raid, now)
        return
    levy_gone = not _living(raid.get("levy"))
    if _chieftain_alive(raid) and _at_goal(raid) and (now >= float(raid["ends_at"]) or levy_gone):
        _raiders_win(scr, raid, now)
        return
    if not _chieftain_alive(raid) and now >= float(raid["ends_at"]):
        # The chieftain is dead and the clock ran out: the rest break and flee.
        _town_wins(scr, raid, now, fled=True)
        return
    if levy_gone and not _chieftain_alive(raid):
        return
    if now >= float(raid["ends_at"]) + 10 * 60:
        # Safety: a stalled warband gives up.
        _town_wins(scr, raid, now, fled=True)


def _participants(raid, side):
    out = []
    for pk, s in (raid.get("sides") or {}).items():
        if s == side:
            obj = _obj(pk)
            if obj is not None:
                out.append(obj)
    return out


def _town_wins(scr, raid, now, fled=False):
    town = raid["town"]
    raid["phase"] = "done"
    raid["result"] = "town"
    kills = raid.get("kills") or {}
    defenders = {p.id: p for p in _participants(raid, SIDE_TOWN)}
    for pk in kills:
        obj = _obj(pk)
        if obj is not None and (raid.get("sides") or {}).get(str(pk)) != SIDE_RAIDERS:
            defenders[obj.id] = obj
    whole = not fled
    eff = ruler_effect(town)
    drop_room = _obj(raid["path"][-1]) if raid.get("path") else None
    if whole and drop_room is not None:
        for key in ("raven_crested_helm", "bearded_war_axe", "painted_round_shield", "riveted_sea_mail"):
            spawn_gear(key, drop_room)
        if int(raid.get("size") or 0) >= 14:
            spawn_gear("longship_broadaxe", drop_room)
    from world import shop_economy, town_reputation
    for p in defenders.values():
        n = int(kills.get(str(p.id), 0))
        try:
            town_reputation.adjust(p, town, DEFENDER_REP + 2 * n, "defended the town")
        except Exception:
            pass
        gold = int(round((MAYOR_GOLD_BASE + MAYOR_GOLD_PER_KILL * n) * float(eff.get("reward", 1.0))))
        gold = min(MAYOR_GOLD_CAP, gold)
        try:
            shop_economy.add_purse(p, gold)
        except Exception:
            pass
        try:
            p.msg("The mayor of %s thanks you and pays you %d gold. Your standing in %s rises." % (
                town_name(town), gold, town_name(town)))
            if whole:
                p.msg("Great warrior equipment lies where the warband fell.")
        except Exception:
            pass
    occupied = _occupied(scr)
    if raid.get("retake") and town in occupied:
        _clear_occupation(scr, town, announce=False)
    if fled:
        broadcast("The raiders of %s break and flee to their longships." % town_name(town))
    else:
        broadcast("%s holds. The last of the raiders lies dead in the streets." % town_name(town))
    _cleanup_levy(raid)


def _raiders_win(scr, raid, now):
    town = raid["town"]
    raid["phase"] = "done"
    raid["result"] = "raiders"
    plunderers = _participants(raid, SIDE_RAIDERS)
    levy_kills = raid.get("levy_kills") or {}
    from world import shop_economy, town_reputation
    pot = PLUNDER_BASE + PLUNDER_PER_RAIDER * len(_living(_warband_ids(raid)))
    share = int(pot // max(1, len(plunderers))) if plunderers else 0
    for p in plunderers:
        try:
            if share:
                shop_economy.add_purse(p, share)
                p.msg("You share the plunder from the shop tills of %s: %d gold." % (town_name(town), share))
        except Exception:
            pass
        try:
            town_reputation.make_outlaw(p, town, kind="raid")
        except Exception:
            pass
    # Surviving warband becomes the occupation garrison.
    survivors = _living(_warband_ids(raid))
    goal = _obj(raid["path"][-1]) if raid.get("path") else None
    garrison = []
    for i, mob in enumerate(survivors):
        if i < GARRISON_SIZE or mob.db.raid_role == "chieftain":
            mob.db.raid_role = "garrison" if mob.db.raid_role != "chieftain" else "chieftain"
            mob.db.raid_occupier = True
            _move_unit(mob, goal)
            garrison.append(mob.id)
        else:
            try:
                mob.delete()
            except Exception:
                pass
    occupied = _occupied(scr)
    occupied[town] = {"since": now, "garrison": garrison, "raid": raid["id"],
                      "room": goal.id if goal is not None else None}
    scr.db.occupied = occupied
    _cleanup_levy(raid)
    broadcast("%s has fallen. Raiders hold the town and its shops." % town_name(town))


def _cleanup_levy(raid):
    for guard in _living(raid.get("levy")):
        try:
            guard.delete()
        except Exception:
            pass


def _clear_occupation(scr, town, announce=True):
    occupied = _occupied(scr)
    info = occupied.pop(town, None)
    scr.db.occupied = occupied
    if info:
        for mob in _living(info.get("garrison")):
            try:
                mob.delete()
            except Exception:
                pass
    if announce and info:
        broadcast("%s is free again. The raiders are gone and the shops reopen." % town_name(town))
    return bool(info)


def on_great_flood():
    """The Great Flood washes every occupation away. Call from the flood reboot."""
    scr = _find_script()
    if scr is None:
        return 0
    count = 0
    for town in list(_occupied(scr)):
        if _clear_occupation(scr, town, announce=False):
            count += 1
    raids = _raids(scr)
    for raid in raids.values():
        if raid.get("phase") in ("horn", "march"):
            for mob in _living(_warband_ids(raid)) + _living(raid.get("levy")):
                try:
                    mob.delete()
                except Exception:
                    pass
            raid["phase"] = "done"
    _save_raids(scr, raids)
    return count


def retake_check(scr, town, killer=None):
    occupied = _occupied(scr)
    info = occupied.get(town)
    if not info:
        return False
    if _living(info.get("garrison")):
        return False
    _clear_occupation(scr, town, announce=True)
    return True


# ----------------------------------------------------------------------
# Tick
# ----------------------------------------------------------------------

def tick(now=None, script=None, rng=None):
    scr = script or ensure_raid_script(now=now)
    rng = rng or random
    now = float(now if now is not None else _now())
    raids = _raids(scr)
    for raid in list(raids.values()):
        phase = raid.get("phase")
        if phase == "horn" and now >= float(raid["land_at"]):
            _land(scr, raid, now, rng)
            phase = raid.get("phase")
        if phase == "march":
            _advance(raid, now)
            _npc_battle(raid, rng)
            _resolve_check(scr, raid, now, rng)
    # Drop finished raids older than a day.
    raids = {k: v for k, v in raids.items()
             if v.get("phase") != "done" or now - float(v.get("horn_at") or now) < 86400}
    _save_raids(scr, raids)

    if getattr(scr.db, "enabled", True) and now >= float(scr.db.next_raid_at or 0):
        active = [r for r in raids.values() if r.get("phase") in ("horn", "march")]
        if not active:
            towns = sorted(set(DOCK_TOWNS.values()))
            weight = sum(float(ruler_effect(t).get("raid", 1.0)) for t in towns) / max(1, len(towns))
            if rng.random() < min(1.0, weight):
                start_raid(None, now=now, rng=rng, script=scr)
        gap = rng.uniform(GAP_MIN, GAP_MAX)
        scr.db.next_raid_at = now + gap
    return raids


# ----------------------------------------------------------------------
# Kills
# ----------------------------------------------------------------------

def on_monster_died(char, target):
    """Credit raid kills. Called before the corpse is removed."""
    if target is None:
        return
    raid_id = getattr(target.db, "raid_id", None)
    if not raid_id:
        return
    _DYING.add(target.id)
    try:
        _on_monster_died(char, target, raid_id)
    finally:
        _DYING.discard(target.id)


def _on_monster_died(char, target, raid_id):
    scr = _find_script()
    if scr is None:
        return
    role = getattr(target.db, "raid_role", None)
    town = getattr(target.db, "raid_town", None)
    raids = _raids(scr)
    raid = raids.get(raid_id)
    player = char if _is_player(char) else None
    if getattr(target.db, "raid_occupier", False):
        occupied = _occupied(scr)
        info = occupied.get(town)
        if info:
            info["garrison"] = [pk for pk in info.get("garrison") or [] if pk != target.id]
            occupied[town] = info
            scr.db.occupied = occupied
            if not _living(info["garrison"]):
                _clear_occupation(scr, town, announce=True)
                if player is not None:
                    from world import shop_economy, town_reputation
                    town_reputation.adjust(player, town, RETAKE_REP, "retook the town")
                    shop_economy.add_purse(player, RETAKE_GOLD)
                    player.msg("The mayor of %s pays you %d gold for driving out the raiders." % (
                        town_name(town), RETAKE_GOLD))
        return
    if raid is None or raid.get("phase") != "march":
        return
    if role == "levy":
        if player is not None and (raid.get("sides") or {}).get(str(player.id)) != SIDE_RAIDERS:
            try:
                from world import town_reputation
                town_reputation.adjust(player, town, -10, "struck the town levy")
            except Exception:
                pass
        if player is not None:
            raid.setdefault("levy_kills", {})[str(player.id)] = int(
                raid.get("levy_kills", {}).get(str(player.id), 0)) + 1
    elif role in ("raider", "champion", "chieftain"):
        if player is not None:
            raid.setdefault("kills", {})[str(player.id)] = int(
                raid.get("kills", {}).get(str(player.id), 0)) + 1
            if (raid.get("sides") or {}).get(str(player.id)) is None:
                raid.setdefault("sides", {})[str(player.id)] = SIDE_TOWN
                player.msg("You strike down a raider. You fight for %s now." % town_name(town))
    raids[raid_id] = raid
    _save_raids(scr, raids)
    # Resolve right away if that was the last raider.
    if role in ("raider", "champion", "chieftain"):
        _resolve_check(scr, raid, _now(), random)
        raids = _raids(scr)
        raids[raid_id] = raid
        _save_raids(scr, raids)


# ----------------------------------------------------------------------
# Sides and status
# ----------------------------------------------------------------------

def current_raid(town=None, script=None):
    scr = script or _find_script()
    if scr is None:
        return None
    for raid in _raids(scr).values():
        if raid.get("phase") in ("horn", "march") and (town is None or raid.get("town") == town):
            return raid
    return None


def join_side(char, side, script=None):
    scr = script or _find_script()
    if scr is None:
        return "No raid is coming."
    raids = _raids(scr)
    here = None
    try:
        from world import town_reputation
        here = town_reputation.town_of(char)
    except Exception:
        pass
    raid = None
    for r in raids.values():
        if r.get("phase") in ("horn", "march") and (here is None or r.get("town") == here):
            raid = r
            break
    if raid is None:
        raid = next((r for r in raids.values() if r.get("phase") in ("horn", "march")), None)
    if raid is None:
        occupied = _occupied(scr)
        if here in occupied and side == SIDE_TOWN:
            return "%s is occupied. Slay the raiders holding the square to retake it." % town_name(here)
        return "No raid is under way."
    sides = raid.setdefault("sides", {})
    sides[str(char.id)] = side
    raids[raid["id"]] = raid
    _save_raids(scr, raids)
    town = town_name(raid["town"])
    if side == SIDE_TOWN:
        return "You stand with %s. Every raider you slay counts for the defence." % town
    try:
        from world import town_reputation
        town_reputation.adjust(char, raid["town"], RAIDER_REP, "joined the raiders")
        if not town_reputation.is_outlaw(char, raid["town"]):
            town_reputation.make_outlaw(char, raid["town"], kind="raid")
    except Exception:
        pass
    return ("You join the raiders against %s. Slay the town levy. "
            "If the raid wins you share the plunder.") % town


def status_lines(char=None, script=None):
    scr = script or _find_script()
    if scr is None:
        return ["No raid is under way."]
    lines = []
    now = _now()
    for raid in _raids(scr).values():
        if raid.get("phase") == "horn":
            lines.append("Horns were heard off %s. Longships are coming." % town_name(raid["town"]))
        elif raid.get("phase") == "march":
            left = len(_living(_warband_ids(raid)))
            levy = len(_living(raid.get("levy")))
            where = _obj(raid["path"][min(raid.get("step", 0), len(raid["path"]) - 1)])
            mins = max(0, int((float(raid["ends_at"]) - now) // 60))
            lines.append("Raid on %s: %d raiders and %d levy still stand." % (
                town_name(raid["town"]), left, levy))
            lines.append("The warband is at %s, %d min left." % (
                where.key if where is not None else "the streets", mins))
            side = (raid.get("sides") or {}).get(str(getattr(char, "id", "")))
            if side:
                lines.append("You fight for the %s." % side)
    for town in _occupied(scr):
        lines.append("%s is held by raiders." % town_name(town))
    if not lines:
        lines.append("No raid is under way.")
    lines.append("Join a side: raid join town, or raid join raiders.")
    return lines


# ----------------------------------------------------------------------
# Shops, prices and NPC lines
# ----------------------------------------------------------------------

def _town_of_merchant(merchant):
    iid = getattr(getattr(merchant, "db", None), "shop_island", None)
    if iid:
        return "valenholm" if iid in ("aethelgard", "valenholm", "illium") else str(iid)
    try:
        from world import town_reputation
        return town_reputation.town_of(merchant)
    except Exception:
        return None


def shop_closed(merchant):
    """(closed, line) while a raid runs in the merchant's town, or None."""
    scr = _find_script()
    if scr is None or merchant is None:
        return None
    town = _town_of_merchant(merchant)
    if not town:
        return None
    raid = current_raid(town, script=scr)
    if raid is not None:
        return True, "%s has barred the shutters until the raid is over." % merchant.key
    return None


def price_multiplier(merchant):
    scr = _find_script()
    if scr is None or merchant is None:
        return 1.0
    town = _town_of_merchant(merchant)
    if town and town in _occupied(scr):
        return RAIDER_PRICE_MULT
    return 1.0


def occupation_line(room):
    scr = _find_script()
    if scr is None or room is None:
        return None
    try:
        from world import town_reputation
        town = town_reputation.town_of(room)
    except Exception:
        town = None
    if not town:
        return None
    if town in _occupied(scr):
        return "Raiders lounge here as if the town were theirs. The townsfolk keep their eyes down."
    raid = current_raid(town, script=scr)
    if raid is not None and raid.get("phase") == "march":
        return "Shutters are barred and the streets are tense. Raiders are in the town."
    return None


OCCUPIED_NPC_LINES = (
    "Keep your voice down. They take what they like now.",
    "The tills are theirs. We sell at their prices and smile.",
    "Come back when the longships are gone. Or drive them out yourself.",
)
RAID_NPC_LINES = (
    "Not now. Can you not hear them at the docks?",
    "Bar the door behind you, and pray the levy holds.",
)


def npc_line(npc):
    scr = _find_script()
    if scr is None or npc is None:
        return None
    town = _town_of_merchant(npc)
    if not town:
        return None
    if town in _occupied(scr):
        return "%s says, \"%s\"" % (npc.key, random.choice(OCCUPIED_NPC_LINES))
    raid = current_raid(town, script=scr)
    if raid is not None:
        return "%s says, \"%s\"" % (npc.key, random.choice(RAID_NPC_LINES))
    return None


# ----------------------------------------------------------------------
# Gear
# ----------------------------------------------------------------------

def spawn_gear(key, location):
    spec = WARRIOR_GEAR[key]
    obj = create_object("typeclasses.items.GameItem", key=spec["key"], location=location)
    for field in ("category", "slot", "material", "weight", "armor_bonus", "damage_bonus",
                  "weapon_type", "length", "two_handed", "proc_type", "proc_chance",
                  "proc_power", "armor_proc", "tier"):
        if field in spec:
            setattr(obj.db, field, spec[field])
    obj.db.stats = dict(spec.get("stats") or {})
    obj.db.desc = spec["desc"]
    obj.db.raid_gear = key
    for alias in spec.get("aliases") or []:
        obj.aliases.add(alias)
    if spec.get("proc_type"):
        obj.db.weapon_proc = True
    return obj


def armor_proc_tick(char, target=None, rng=None):
    """Worn raid armour procs on the wearer's swing."""
    if char is None or getattr(char.db, "is_monster", False):
        return None
    rng = rng or random
    from world import combat
    foe = target if target is not None else getattr(char.ndb, "combat_target", None)
    if foe is None or not combat._alive_foe(char, foe):
        return None
    fired = None
    for obj in list(char.contents):
        kind = getattr(obj.db, "armor_proc", None)
        if not kind or not getattr(obj.db, "worn_slot", None):
            continue
        if rng.random() >= float(getattr(obj.db, "proc_chance", 0.15) or 0.15):
            continue
        if kind == "mail_shrug":
            heal = rng.randint(6, 14)
            mx = int(char.db.max_hp or 1)
            char.db.hp = min(mx, int(char.db.hp or 0) + heal)
            char.msg(ARMOR_PROC_LINES[kind].format(heal=heal))
        else:
            damage = rng.randint(8, 18) if kind == "shield_bash" else rng.randint(7, 16)
            foe.db.hp = max(0, int(foe.db.hp or 0) - damage)
            char.msg(ARMOR_PROC_LINES[kind].format(damage=damage))
            if int(foe.db.hp or 0) <= 0:
                combat.monster_died(char, foe)
                return kind
        fired = kind
    return fired


# ----------------------------------------------------------------------
# Hooks installed at server start (no edits to shared combat code)
# ----------------------------------------------------------------------

_HOOKED = False


def install_hooks():
    global _HOOKED
    from world import combat
    current = combat.monster_died
    if not getattr(current, "_barbarian_raids", False):
        def monster_died(char, target, *a, _orig=current, **kw):
            try:
                on_monster_died(char, target)
            except Exception:
                from evennia.utils import logger
                logger.log_trace()
            return _orig(char, target, *a, **kw)
        monster_died._barbarian_raids = True
        combat.monster_died = monster_died
    try:
        from world import weapon_procs
        cur = weapon_procs.proc_combat_hit
        if not getattr(cur, "_barbarian_raids", False):
            def proc_combat_hit(char, target=None, rng=None, _orig=cur):
                res = _orig(char, target=target, rng=rng)
                try:
                    armor_proc_tick(char, target=target, rng=rng)
                except Exception:
                    pass
                return res
            proc_combat_hit._barbarian_raids = True
            weapon_procs.proc_combat_hit = proc_combat_hit
    except Exception:
        pass
    _HOOKED = True


def allows_monster(room, obj):
    """Island shop rooms refuse monsters, except raid fighters."""
    return bool(getattr(getattr(obj, "db", None), "raid_id", None))
