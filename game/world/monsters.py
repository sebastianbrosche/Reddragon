"""
Illium City town monsters: spawning, neighborhood respawns, scaling and reset.

Each entry in data/illium_monsters.json is one spawn slot. A slot remembers
its kill_count (0 means the first, Level 1 incarnation). When a monster dies
its kill_count grows by one and it comes back 1 to 6 minutes later in
a different room of the same area, 1 to 5 steps (graph distance) from the kill.

Scaling uses a smooth diminishing returns curve, so monsters get harder with
every death but never grow without bound:

    curve(k)  = 1 - exp(-k / DECAY_K)
    level(k)  = 1 + round(MAX_EXTRA_LEVELS * curve(k))
    power(k)  = 1 + MAX_EXTRA_POWER * curve(k)      (HP, damage and XP)

Slot state lives on one persistent script (illium_monster_slots), so it
survives reloads. A small maintenance script also respawns anything whose
timer was lost in a reload and removes corpses that are past their decay.
"""

import json
import math
import os
import random
import time
from collections import deque

from evennia.objects.models import ObjectDB
from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_object, create_script
from evennia.utils.search import search_object_by_tag, search_script

DATA_PATH = os.environ.get("REDDRAGON_MONSTERS_JSON", "/workspace/reddragon/data/illium_monsters.json")

RESPAWN_DELAY = 0.5         # instant escalating respawn, seconds
MIN_STEPS = 5
MAX_STEPS = 10
CORPSE_DECAY_SECONDS = 240

ESCALATION_STEP = 1.25      # retained for compatibility; power_for_kills uses bounded curve
MAX_EXTRA_LEVELS = 15       # retained for compatibility
MAX_EXTRA_POWER = 2.5       # bounded ceiling: 1.0 + 2.5 = 3.5x max raw power
DECAY_K = 10.0              # strong early evolution, smooth diminishing-returns taper

EVOLUTION_TRAIT_MILESTONES = (
    (3, "scarred_hide"),
    (6, "relentless_pursuit"),
    (10, "keen_instinct"),
    (15, "apex_resolve"),
)

STATE_SCRIPT_KEY = "illium_monster_slots"
MAINT_SCRIPT_KEY = "illium_monster_maintenance"
MONSTER_TAG = "illium_monster"
SAFE_ROOM_NAMES = ("adventurer guild entrance", "level room", "hall of guild masters", "portal room")

# In memory only. Tests may shorten the delay; a reload restores the live default.
_respawn_delay_override = None
_pending_calls = {}


# ------------------------------------------------------------------ scaling
def curve(kill_count):
    kill_count = max(0, int(kill_count or 0))
    return 1.0 - math.exp(-kill_count / DECAY_K)


def level_for_kills(kill_count):
    """Each kill raises the monster by 1 full level (Lv 1 -> Lv 2 -> Lv 3...)."""
    return 1 + max(0, int(kill_count or 0))


def power_for_kills(kill_count):
    """Bounded diminishing-returns power curve: 1.0 + MAX_EXTRA_POWER * curve(k).

    Strong early evolution for the first few kills, tapering smoothly toward
    1.0 + MAX_EXTRA_POWER (3.5x) so evolved mobs never become infinite HP walls.
    """
    return 1.0 + MAX_EXTRA_POWER * curve(kill_count)


def evolution_traits_for_kills(kill_count):
    """Distinct evolutionary traits unlocked at kill milestones instead of runaway HP."""
    k = max(0, int(kill_count or 0))
    return [trait for threshold, trait in EVOLUTION_TRAIT_MILESTONES if k >= threshold]


# Cloud Road stays stocked with fresh Level 1 starter mobs while evolved
# Darwinism rebirths move onto immediately adjacent Valenholm city streets.
CLOUD_ROAD_ID = "S_12_31"
ADJACENT_EVOLVED_ROOMS = ("I_12_30", "I_12_36", "S_11_30", "I_13_30", "S_12_27", "S_11_36", "S_13_36")
STARTER_MAX_RESIST = 0.15
STARTER_HOME_PREFIXES = ("S_12_",)  # Cloud Road rooms
WANDER_MIN_SECONDS = 120.0
WANDER_MAX_SECONDS = 240.0


def is_starter_spec(spec):
    """True for starter and newbie-street monsters (base level 1 playground mobs)."""
    if not spec:
        return False
    if spec.get("playground") or spec.get("starter_ward"):
        return True
    home = str(spec.get("home") or "")
    if home.startswith(STARTER_HOME_PREFIXES):
        return True
    base = spec.get("level")
    try:
        return base is not None and int(base) <= 3
    except (TypeError, ValueError):
        return False


VERMIN_BEAST_KEYWORDS = (
    "rat", "dog", "mongrel", "hound", "cat", "tom", "wolf", "slime", "ooze",
    "jelly", "beetle", "insect", "spider", "boar", "piglet", "snake", "bird",
    "magpie", "pigeon", "ferret", "weasel", "crab", "jackal", "bat", "bear",
    "deer", "fox", "frog", "toad", "worm", "leech", "maggot", "ant", "wasp",
    "bee", "scorpion", "hyena", "cockroach", "roach", "mold", "fungus",
    "risen", "skeleton", "ghoul", "zombie",
)

SENTIENT_KEYWORDS = (
    "goblin", "bandit", "brigand", "cutpurse", "urchin", "brawler", "rag_picker",
    "rag picker", "rascal", "guard", "watchman", "cultist", "raider", "orc",
    "troll", "ogre", "giant", "drow", "elf", "dwarf", "human", "mage", "knight",
    "soldier", "pirate", "thief", "assassin", "imp", "kobold", "gnoll",
    "mercenary", "priest", "monk", "shaman", "warlock", "necromancer", "witch",
    "reaver", "sellsword", "pickpocket", "mugger", "thug", "ruffian",
)


def is_sentient_monster(monster_or_spec):
    """True if this monster is sentient and carries coins/forged gear.

    Vermin and beasts (rats, dogs, mongrels, cats, wolves, slimes, insects,
    spiders, boars, snakes, birds, etc.) never drop coins or forged weapons.
    """
    if monster_or_spec is None:
        return False
    if isinstance(monster_or_spec, dict):
        if monster_or_spec.get("sentient") is not None:
            return bool(monster_or_spec.get("sentient"))
        ident = " ".join(str(monster_or_spec.get(k) or "").lower() for k in ("id", "key", "short"))
    else:
        db = getattr(monster_or_spec, "db", None)
        if db is not None and getattr(db, "sentient", None) is not None:
            return bool(db.sentient)
        if db is not None and getattr(db, "risen_undead", False):
            return False
        ident = " ".join(
            str(x or "").lower()
            for x in (
                getattr(db, "monster_id", "") if db else "",
                getattr(db, "short_name", "") if db else "",
                getattr(monster_or_spec, "key", ""),
            )
        )
    if any(k in ident for k in SENTIENT_KEYWORDS):
        return True
    if any(k in ident for k in VERMIN_BEAST_KEYWORDS):
        return False
    return False


GOLD_DROP_BASE = 2.0
GOLD_DROP_PER_LEVEL = 0.25


def average_gold_drop(level):
    """Average gold per kill at a monster level (gold-only economy)."""
    lvl = max(1, int(level or 1))
    return GOLD_DROP_BASE + GOLD_DROP_PER_LEVEL * (lvl - 1)


def coin_drops_for_level(level, coin_mult=1.0, rng=None):
    """Return (bronze, silver, gold) for a kill. HOLM uses gold only.

    Starter monsters (level 1 to 5) drop about 2 to 3 gold on average, so about
    30 kills buys a solid normal weapon such as an iron longsword (85 gold).
    Drops scale smoothly with monster level.
    """
    rng = rng or random
    avg = average_gold_drop(level) * max(0.0, float(coin_mult))
    gold = int(round(avg * rng.uniform(0.6, 1.4)))
    if avg > 0 and gold < 1 and rng.random() < avg:
        gold = 1
    return 0, 0, max(0, gold)



MONSTER_XP_TIER_MULT = {
    "critter": 0.96,
    "normal": 1.0,
    "elite": 1.25,
    "dragon": 1.35,
    "boss": 1.65,
}

# Canonical anchor points (level -> baseline normal monster XP)
_MONSTER_XP_ANCHORS = (
    (1, 125),
    (2, 185),
    (5, 540),
    (10, 2100),
    (20, 11500),
    (30, 31000),
    (50, 95000),
    (65, 130000),
    (85, 215000),
    (100, 310000),
)


def canonical_monster_xp(level, tier="normal"):
    """Return canonical HOLM monster XP for a given level and tier.

    Starter Level 1 critters (rats) award ~120 to 130 XP; mid-tier mobs award
    thousands to tens of thousands; Red Dragon City dragons sit around 85k to
    135k XP; endgame monsters like Undead Blue Dragon award 200,000+ XP.
    """
    lvl = max(1, int(level or 1))
    mult = float(MONSTER_XP_TIER_MULT.get(str(tier or "normal").lower(), 1.0))
    anchors = _MONSTER_XP_ANCHORS
    if lvl <= anchors[0][0]:
        base = float(anchors[0][1])
    elif lvl >= anchors[-1][0]:
        # Smooth upward continuation past level 100
        extra = lvl - anchors[-1][0]
        base = float(anchors[-1][1]) * (1.0 + 0.04 * extra)
    else:
        base = float(anchors[0][1])
        for (l0, x0), (l1, x1) in zip(anchors, anchors[1:]):
            if l0 <= lvl <= l1:
                t = (lvl - l0) / float(l1 - l0)
                base = x0 + (x1 - x0) * t
                break
    return max(100, int(round(base * mult)))


def scaled_stats(spec, kill_count):
    """Scale HP, damage, XP, and expected coin value consistently on every rebirth."""
    kill_count = max(0, int(kill_count or 0))
    if spec.get("fixed_cockroach"):
        kill_count = 0
    level = level_for_kills(kill_count)
    power = power_for_kills(kill_count)
    hp = max(1, int(round(spec["hp"] * power)))
    dmin = max(1, int(round(spec["dmg"][0] * power)))
    dmax = max(dmin, int(round(spec["dmg"][1] * power)))
    from world.monster_grading import clamp_damage_range
    dmin, dmax = clamp_damage_range(level, dmin, dmax)
    xp = max(1, int(round(spec["xp"] * power)))
    coin_value = int(round((4 + level * 2) * (1.0 + 0.30 * (level - 1)))) + max(0, level - 1) * 10 + (max(0, (level - 2) // 2) * 100 if level >= 4 else 0)
    return {
        "level": level,
        "max_hp": hp,
        "dmg_min": dmin,
        "dmg_max": dmax,
        "xp": xp,
        "coin_value": coin_value,
        "power": round(power, 4),
    }


def scaling_table(monster_id=None, kills=(0, 1, 2, 3, 5, 10, 50, 100)):
    specs = load_roster()["monsters"]
    spec = specs[0]
    if monster_id:
        for s in specs:
            if s["id"] == monster_id:
                spec = s
    rows = []
    prev = None
    for k in kills:
        st = scaled_stats(spec, k)
        st["kill_count"] = k
        st["hp_gain_vs_previous_pct"] = None if prev is None else round((st["max_hp"] / prev - 1) * 100, 1)
        prev = st["max_hp"]
        rows.append(st)
    return spec["id"], rows


def respawn_delay():
    from world import monster_respawn
    return monster_respawn.random_delay()


def set_respawn_delay(seconds=None):
    """Test helper. Pass None to restore the live 60 second default."""
    global _respawn_delay_override
    _respawn_delay_override = None if seconds is None else max(0, float(seconds))
    return respawn_delay()


# ------------------------------------------------------------------ data
def load_roster(path=DATA_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _state_script():
    found = search_script(STATE_SCRIPT_KEY)
    if found:
        return found[0]
    scr = create_script("typeclasses.scripts.Script", key=STATE_SCRIPT_KEY, persistent=True, interval=0)
    scr.db.slots = {}
    return scr


def get_slots():
    scr = _state_script()
    slots = scr.db.slots
    if slots is None:
        slots = {}
        scr.db.slots = slots
    return scr, slots


def _save_slots(scr, slots):
    scr.db.slots = dict(slots)


# ------------------------------------------------------------------ rooms
def _illium_rooms():
    rooms = {}
    for obj in ObjectDB.objects.filter(db_tags__db_category="illium_id", db_location__isnull=True):
        iid = obj.db.illium_id
        if iid:
            rooms[iid] = obj
    return rooms


def guild_entrance():
    found = search_object_by_tag(key="adv_guild_entrance", category="iom_id")
    if found:
        return found[0]
    return ObjectDB.objects.filter(db_key__iexact="Adventurer Guild Entrance").first()


def is_safe_room(room):
    if not room:
        return True
    return (room.key or "").strip().lower() in SAFE_ROOM_NAMES


def is_street_room(room):
    if not room or is_safe_room(room):
        return False
    if not room.db.illium_room:
        return False
    if (room.db.illium_kind or "street") not in ("street", "square"):
        return False
    return len(room.exits) >= 2


def _neighbors(room):
    out = []
    for ex in room.exits:
        dest = ex.destination
        if dest is not None and dest.location is None:
            out.append(dest)
    return out


def graph_distances(start):
    dist = {start.id: 0}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        for nxt in _neighbors(cur):
            if nxt.id not in dist:
                dist[nxt.id] = dist[cur.id] + 1
                queue.append(nxt)
    return dist


def respawn_candidates(home_room):
    dist = graph_distances(home_room)
    out = []
    for room in _illium_rooms().values():
        d = dist.get(room.id)
        if d is None or d < MIN_STEPS or d > MAX_STEPS:
            continue
        if is_street_room(room):
            out.append((room, d))
    return out


def choose_respawn_room(home_room):
    candidates = respawn_candidates(home_room)
    if not candidates:
        return home_room, 0
    return random.choice(candidates)


def choose_adjacent_evolved_room(home_room):
    """Pick a Valenholm street room 1 to 2 steps from Cloud Road for evolved rebirths."""
    rooms = _illium_rooms()
    valid = []
    for rid in ADJACENT_EVOLVED_ROOMS:
        rm = rooms.get(rid)
        if rm is not None and is_street_room(rm):
            valid.append(rm)
    if valid:
        return random.choice(valid), 1
    if home_room is not None:
        return choose_respawn_room(home_room)
    return None, 0


def cloud_road_generation(monster_id):
    """Darwinism rebirth count for the Cloud Road line of a species.

    It follows the species slot kill_count (the original Cloud Road mob that
    died and moved off as an evolved rebirth) and the Cloud Road line's own
    deaths, whichever is higher. Level = 1 + generation.
    """
    scr, slots = get_slots()
    slot = slots.get("slot_" + str(monster_id)) or {}
    return max(int(slot.get("kill_count") or 0), int(slot.get("cloud_road_generation") or 0))


def advance_cloud_road_generation(monster_id):
    """Record one Cloud Road death for a species and return the new generation."""
    scr, slots = get_slots()
    slot_id = "slot_" + str(monster_id)
    slot = slots.get(slot_id)
    if slot is None:
        slot = {"slot_id": slot_id, "monster_id": monster_id, "home_room_key": CLOUD_ROAD_ID,
                "kill_count": 0, "current_room_key": CLOUD_ROAD_ID, "respawn_at": None,
                "pending_delay": None, "monster_id_dbref": None, "darwin_resist": {}}
    gen = max(int(slot.get("kill_count") or 0), int(slot.get("cloud_road_generation") or 0)) + 1
    slot["cloud_road_generation"] = gen
    slots[slot_id] = slot
    _save_slots(scr, slots)
    return gen


def respawn_arrival_line(mon):
    """Ultra-short respawn arrival line, e.g. 'A rat enters.'"""
    from world import combat_prose
    short = combat_prose.short_combat_name(mon)
    article = "An" if short[:1].lower() in "aeiou" else "A"
    return "%s %s enters." % (article, short)


def _apply_cloud_road_generation(mon, spec, gen):
    """Bring a living Cloud Road starter up to its species generation."""
    if mon.db.companion_growth:
        return mon
    stats = scaled_stats(spec, gen)
    if int(mon.db.level or 1) == stats["level"] and int(mon.db.kill_count or 0) == gen:
        return mon
    was_full = int(mon.db.hp or 0) >= int(mon.db.max_hp or 1)
    mon.db.kill_count = gen
    mon.db.level = stats["level"]
    mon.db.max_hp = stats["max_hp"]
    mon.db.hp = stats["max_hp"] if was_full else min(int(mon.db.hp or 1), stats["max_hp"])
    mon.db.dmg_min = stats["dmg_min"]
    mon.db.dmg_max = stats["dmg_max"]
    mon.db.xp_reward = stats["xp"]
    from world.monster_grading import grade_starter_hp
    grade_starter_hp(mon)
    return mon


def spawn_fresh_cloud_road_starter(spec, location=None):
    """Keep Cloud Road stocked with a starter mob of this species at its current Darwinism generation."""
    if not spec or spec.get("home") != CLOUD_ROAD_ID:
        return None
    rooms = _illium_rooms()
    cloud = rooms.get(CLOUD_ROAD_ID)
    if cloud is None:
        return None
    if location is None:
        from world import monster_respawn
        if monster_respawn.pending("fresh:" + str(spec["id"])):
            return None
    gen = cloud_road_generation(spec["id"])
    # Check worldwide if a fresh Cloud Road starter of this species is already alive.
    fresh_slot_id = "fresh_" + spec["id"]
    fresh_qs = (
        ObjectDB.objects.filter(
            db_tags__db_key=MONSTER_TAG,
            db_tags__db_category=MONSTER_TAG,
            db_location__isnull=False,
            db_attributes__db_key="cloud_road_fresh",
        )
        .select_related("db_location")
        .distinct()
    )
    for obj in fresh_qs:
        if obj.db.monster_id == spec["id"] and (
            getattr(obj.db, "cloud_road_fresh", False)
            or obj.db.spawn_slot_id == fresh_slot_id
        ):
            _apply_cloud_road_generation(obj, spec, gen)
            return obj
    # Also check if any Level 1 starter of this species is already on Cloud Road.
    for obj in cloud.contents:
        if (
            getattr(obj.db, "is_monster", False)
            and obj.db.monster_id == spec["id"]
            and int(obj.db.level or 1) == 1
        ):
            return obj
    stats = scaled_stats(spec, gen)
    cloud = location if location is not None else cloud
    mon = create_object("typeclasses.monsters.Monster", key=spec["key"], location=cloud)
    mon.tags.add(MONSTER_TAG, category=MONSTER_TAG)
    for a in spec.get("aliases", []):
        mon.aliases.add(a)
    mon.db.desc = spec["desc"]
    mon.db.short_name = spec.get("short") or spec["key"]
    mon.db.monster_id = spec["id"]
    mon.db.spawn_slot_id = "fresh_" + spec["id"]
    mon.db.home_room_key = CLOUD_ROAD_ID
    mon.db.kill_count = gen
    mon.db.level = stats["level"]
    mon.db.max_hp = stats["max_hp"]
    mon.db.hp = stats["max_hp"]
    mon.db.dmg_min = stats["dmg_min"]
    mon.db.dmg_max = stats["dmg_max"]
    mon.db.xp_reward = stats["xp"]
    mon.db.attack_verb = spec.get("attack") or "hits"
    mon.db.weight_kg = spec.get("weight_kg")
    mon.db.is_monster = True
    mon.db.starter_ward = True
    mon.db.base_level = 1
    mon.db.cloud_road_fresh = True
    mon.db.darwin_resist = {}
    mon.ndb.entered_room_at = time.time()
    mon.ndb.next_wander_at = time.time() + random.uniform(WANDER_MIN_SECONDS, WANDER_MAX_SECONDS)
    mon.locks.add("puppet:false()")
    cloud.msg_contents(respawn_arrival_line(mon))
    return mon


def dedupe_cloud_road_starters():
    """Remove duplicate fresh_* and unslotted orphan Cloud Road starter monsters, keeping at most 1 per species."""
    seen = set()
    removed = 0
    for mon in list(ObjectDB.objects.filter(db_typeclass_path="typeclasses.monsters.Monster")):
        slot_id = str(getattr(mon.db, "spawn_slot_id", "") or "")
        # Keep legitimate roster/evolved slot monsters.
        if slot_id.startswith("slot_"):
            continue
        is_fresh = bool(getattr(mon.db, "cloud_road_fresh", False)) or slot_id.startswith("fresh_") or not slot_id
        if not is_fresh:
            continue
        mid = str(getattr(mon.db, "monster_id", "") or mon.key)
        if mon.location is None or mid in seen:
            mon.delete()
            removed += 1
        else:
            seen.add(mid)
    return removed


def seed_adjacent_evolved_mobs():
    """Ensure adjacent streets 1 to 2 steps from Adventurers' Guild hold evolved Darwinism tiers."""
    roster = {s["id"]: s for s in load_roster()["monsters"]}
    rooms = _illium_rooms()
    seed_plan = [
        ("sewer_rat", "I_12_30", 1),        # Lv 2 seasoned sewer rat (1 step west)
        ("cobble_goblin", "I_12_36", 2),    # Lv 3 hardened cobble goblin (1 step east)
        ("stray_mongrel", "S_11_30", 3),    # Lv 4 experienced stray mongrel (2 steps NW)
        ("sewer_rat", "S_13_36", 4),        # Lv 5 veteran sewer rat (2 steps SE)
    ]
    seeded = 0
    for mid, room_id, kc in seed_plan:
        spec = roster.get(mid)
        room = rooms.get(room_id)
        if not spec or not room:
            continue
        target_lvl = level_for_kills(kc)
        tag_key = "seed_%s_%s" % (mid, room_id)
        _, seed_slots = get_slots()
        seed_slot = seed_slots.get("slot_evolved_" + tag_key)
        if seed_slot and seed_slot.get("respawn_at"):
            continue
        already = any(
            getattr(o.db, "is_monster", False) and getattr(o.db, "evolved_seed_key", None) == tag_key
            for o in living_monsters()
        )
        if already:
            continue
        stats = scaled_stats(spec, kc)
        mon = create_object("typeclasses.monsters.Monster", key=spec["key"], location=room)
        mon.tags.add(MONSTER_TAG, category=MONSTER_TAG)
        for a in spec.get("aliases", []):
            mon.aliases.add(a)
        mon.db.desc = spec["desc"]
        mon.db.short_name = spec.get("short") or spec["key"]
        mon.db.monster_id = spec["id"]
        mon.db.spawn_slot_id = "slot_evolved_" + tag_key
        mon.db.home_room_key = room_id
        mon.db.kill_count = kc
        mon.db.level = target_lvl
        mon.db.max_hp = stats["max_hp"]
        mon.db.hp = stats["max_hp"]
        mon.db.dmg_min = stats["dmg_min"]
        mon.db.dmg_max = stats["dmg_max"]
        mon.db.xp_reward = stats["xp"]
        mon.db.attack_verb = spec.get("attack") or "hits"
        mon.db.weight_kg = spec.get("weight_kg")
        mon.db.is_monster = True
        mon.db.starter_ward = False
        mon.db.base_level = target_lvl
        mon.db.evolved_seed_key = tag_key
        mon.db.darwin_resist = {}
        mon.locks.add("puppet:false()")
        scr, slots = get_slots()
        slot_id = mon.db.spawn_slot_id
        if slot_id not in slots:
            slots[slot_id] = {
                "slot_id": slot_id,
                "monster_id": spec["id"],
                "home_room_key": room_id,
                "kill_count": kc,
                "current_room_key": room_id,
                "respawn_at": None,
                "pending_delay": None,
                "monster_id_dbref": mon.id,
                "darwin_resist": {},
            }
            _save_slots(scr, slots)
        seeded += 1
    return seeded


# ------------------------------------------------------------------ monsters
def living_monsters():
    return list(
        ObjectDB.objects.filter(
            db_tags__db_key=MONSTER_TAG,
            db_tags__db_category=MONSTER_TAG,
            db_location__isnull=False,
        ).select_related("db_location")
    )


def corpses():
    return list(
        ObjectDB.objects.filter(
            db_typeclass_path="typeclasses.monsters.Corpse",
            db_location__isnull=False,
        ).select_related("db_location")
    )


def _slotted_living_monsters(slot_ids=None, dbref_hints=None):
    """Return {slot_id: monster} using dbref hints + single SQL values_list fallback."""
    out = {}
    if dbref_hints:
        valid_ids = [int(i) for i in dbref_hints if i]
        if valid_ids:
            for m in ObjectDB.objects.filter(id__in=valid_ids, db_location__isnull=False).select_related("db_location"):
                sid = m.db.spawn_slot_id
                if sid:
                    out[sid] = m
    if slot_ids is not None and len(out) >= len(slot_ids):
        return out
    wanted = set(slot_ids) if slot_ids is not None else None
    rows = ObjectDB.objects.filter(
        db_tags__db_key=MONSTER_TAG,
        db_tags__db_category=MONSTER_TAG,
        db_location__isnull=False,
        db_attributes__db_key="spawn_slot_id",
    ).values_list("id", "db_attributes__db_value")
    need_ids = []
    for oid, val in rows:
        if wanted is None:
            if val and val not in out:
                need_ids.append(oid)
        elif val in wanted and val not in out:
            need_ids.append(oid)
    if need_ids:
        for m in ObjectDB.objects.filter(id__in=need_ids, db_location__isnull=False).select_related("db_location"):
            sid = m.db.spawn_slot_id
            if sid:
                out[sid] = m
    return out


def _monster_for_slot(slot_id):
    return _slotted_living_monsters(slot_ids=[slot_id]).get(slot_id)


def refresh_starter_monster(mon, spec, slot):
    """Bring a live starter-street monster back within the newbie caps."""
    if mon.db.companion_growth:
        return mon
    stats = scaled_stats(spec, slot.get("kill_count"))
    mon.db.starter_ward = True
    mon.db.base_level = 1
    if int(mon.db.level or 1) != stats["level"]:
        mon.db.level = stats["level"]
        mon.db.max_hp = stats["max_hp"]
        mon.db.hp = min(int(mon.db.hp or stats["max_hp"]), stats["max_hp"])
        mon.db.dmg_min = stats["dmg_min"]
        mon.db.dmg_max = stats["dmg_max"]
        mon.db.xp_reward = stats["xp"]
    from world.monster_grading import grade_starter_hp
    grade_starter_hp(mon)
    res = mon.db.darwin_resist
    if hasattr(res, "items") and res:
        mon.db.darwin_resist = {k: min(float(v), STARTER_MAX_RESIST) for k, v in dict(res).items()}
    return mon


def _spec_home_room(spec, rooms):
    cat = spec.get("home_tag_category")
    if cat:
        return ObjectDB.objects.filter(db_tags__db_key=str(spec["home"]).lower(),
                                       db_tags__db_category=cat).first()
    return rooms.get(spec.get("home"))


def stamp_cockroach(mon):
    """Keep the tiny cockroach at its authored stats."""
    mon.db.fixed_cockroach = True
    mon.db.stomp_only = True
    mon.db.sentient = False
    mon.db.stationary = True
    mon.db.can_wander = False
    mon.db.wanders = False
    mon.db.anatomy_profile = "arachnid"
    return mon


def create_corpse_cockroach(room, expires_at):
    mon = create_object("typeclasses.monsters.Monster", key="a scuttling cockroach", location=None)
    stamp_cockroach(mon)
    mon.aliases.clear()
    mon.aliases.add("cockroach")
    mon.aliases.add("roach")
    mon.db.short_name = "scuttling cockroach"
    mon.db.monster_id = "scuttling_cockroach"
    mon.db.desc = 'A small brown cockroach hurries along as if late for a very dull appointment. It regards your boots as a temporary inconvenience.'
    mon.db.level = 1
    mon.db.base_level = 1
    mon.db.max_hp = 3
    mon.db.hp = 3
    mon.db.dmg_min = 1
    mon.db.dmg_max = 2
    mon.db.xp_reward = 50
    mon.db.attack_verb = "nibbles"
    mon.db.weight_kg = 0.002
    mon.db.is_monster = True
    mon.db.starter_ward = True
    mon.db.darwin_resist = {}
    # Temporary corpse roaches leave nothing behind, so they cannot multiply endlessly.
    mon.db.no_corpse = True
    mon.db.is_scavenger = False
    mon.db.corpse_roach_expires_at = float(expires_at)
    mon.db.spawn_slot_id = "slot_corpse_roach_%d" % mon.pk
    mon.tags.add("corpse_roach", category="corpse_roach")
    mon.locks.add("puppet:false()")
    mon.location = room
    return mon


def spawn_slot(slot_id, room=None):
    """Spawn (or refresh) the monster for a slot at its current kill_count."""
    roster = {s["id"]: s for s in load_roster()["monsters"]}
    scr, slots = get_slots()
    slot = slots.get(slot_id)
    if slot is None or slot["monster_id"] not in roster:
        return None
    spec = roster[slot["monster_id"]]
    existing = _monster_for_slot(slot_id)
    if existing is not None:
        if is_starter_spec(spec):
            refresh_starter_monster(existing, spec, slot)
        return existing
    rooms = _illium_rooms()
    if spec.get("fixed_cockroach"):
        if room is None:
            room = _spec_home_room(spec, rooms)
    elif room is None:
        room = rooms.get(slot.get("current_room_key") or slot["home_room_key"]) or rooms.get(slot["home_room_key"])
    if not spec.get("fixed_cockroach") and (room is None or is_safe_room(room)):
        room = rooms.get(slot["home_room_key"])
    if room is None:
        return None
    stats = scaled_stats(spec, slot["kill_count"])
    mon = create_object("typeclasses.monsters.Monster", key=spec["key"], location=room)
    mon.tags.add(MONSTER_TAG, category=MONSTER_TAG)
    mon.tags.add(slot_id, category="spawn_slot")
    mon.aliases.clear()
    for alias in spec.get("aliases") or []:
        mon.aliases.add(alias)
    mon.db.desc = spec["desc"]
    mon.db.short_name = spec.get("short") or spec["key"]
    mon.db.monster_id = spec["id"]
    mon.db.spawn_slot_id = slot_id
    mon.db.home_room_key = slot["home_room_key"]
    mon.db.kill_count = int(slot["kill_count"])
    mon.db.level = stats["level"]
    mon.db.max_hp = stats["max_hp"]
    mon.db.hp = stats["max_hp"]
    mon.db.dmg_min = stats["dmg_min"]
    mon.db.dmg_max = stats["dmg_max"]
    mon.db.xp_reward = stats["xp"]
    mon.db.attack_verb = spec.get("attack") or "hits"
    mon.db.weight_kg = spec.get("weight_kg")
    mon.db.is_monster = True
    if spec.get("fixed_cockroach"):
        stamp_cockroach(mon)
        mon.db.monster_id = "scuttling_cockroach"
    from world import darwinism
    darwinism.fade_slot(slot, time.time())
    if darwinism.is_starter_ward(mon.db.level if hasattr(mon.db, "level") else None,
                                 slot.get("zone_max_level"), bool(slot.get("starter_ward"))):
        mon.db.darwin_resist = {}
    else:
        mon.db.darwin_resist = dict(slot.get("darwin_resist") or {})
    mon.db.darwin_last_combat_at = slot.get("darwin_last_combat_at")
    mon.db.starter_ward = bool(slot.get("starter_ward")) or is_starter_spec(spec)
    mon.db.base_level = 1
    if mon.db.starter_ward and hasattr(mon.db.darwin_resist or {}, "items"):
        mon.db.darwin_resist = {k: min(float(v), STARTER_MAX_RESIST)
                                for k, v in dict(mon.db.darwin_resist or {}).items()}
    if slot.get("zone_max_level") is not None:
        mon.db.zone_max_level = slot.get("zone_max_level")
    mon.locks.add("puppet:false()")
    slot["monster_id_dbref"] = mon.id
    slot["current_room_key"] = room.db.illium_id or slot["home_room_key"]
    slot["respawn_at"] = None
    slot["pending_delay"] = None
    slots[slot_id] = slot
    _save_slots(scr, slots)
    return mon


def ensure_slots():
    """Create slot records for every roster entry and spawn missing monsters."""
    roster = load_roster()["monsters"]
    scr, slots = get_slots()
    created = 0
    for spec in roster:
        slot_id = "slot_" + spec["id"]
        if slot_id not in slots:
            slots[slot_id] = {"slot_id": slot_id, "monster_id": spec["id"],
                              "home_room_key": spec["home"], "kill_count": 0,
                              "current_room_key": spec["home"], "respawn_at": None,
                              "pending_delay": None, "monster_id_dbref": None, "darwin_resist": {}}
            created += 1
        else:
            slots[slot_id]["home_room_key"] = spec["home"]
            slots[slot_id]["monster_id"] = spec["id"]
    _save_slots(scr, slots)
    spawned = 0
    now = time.time()
    for slot_id, slot in list(slots.items()):
        if _monster_for_slot(slot_id) is not None:
            continue
        if slot.get("respawn_at") and slot["respawn_at"] > now:
            _schedule(slot_id, slot["respawn_at"] - now)
            continue
        if slot.get("respawn_at"):
            do_respawn(slot_id)
            spawned += 1
            continue
        if spawn_slot(slot_id) is not None:
            spawned += 1
    seed_adjacent_evolved_mobs()
    ensure_maintenance_script()
    return {"slots": len(slots), "slots_created": created, "spawned": spawned,
            "living": len(living_monsters())}


_pending_fresh_calls = {}


def _do_fresh_starter_respawn(monster_id):
    _pending_fresh_calls.pop(monster_id, None)
    roster = {s["id"]: s for s in load_roster()["monsters"]}
    spec = roster.get(monster_id)
    if spec and spec.get("home") == CLOUD_ROAD_ID:
        return spawn_fresh_cloud_road_starter(spec)
    return None


def _schedule_fresh_starter(monster_id, delay):
    from twisted.internet import reactor

    old = _pending_fresh_calls.pop(monster_id, None)
    if old is not None:
        try:
            if old.active():
                old.cancel()
        except Exception:
            pass
    _pending_fresh_calls[monster_id] = reactor.callLater(
        max(0.0, delay), _do_fresh_starter_respawn, monster_id
    )


def ensure_cloud_road_starters():
    """Ensure every Cloud Road starter species has a living Level 1 mob on Cloud Road."""
    spawned = 0
    for spec in load_roster()["monsters"]:
        if spec.get("home") != CLOUD_ROAD_ID:
            continue
        mid = spec["id"]
        if mid in _pending_fresh_calls:
            continue
        if spawn_fresh_cloud_road_starter(spec) is not None:
            spawned += 1
    return spawned


def _cancel_call(call):
    try:
        if call is not None and hasattr(call, "active") and call.active():
            call.cancel()
    except Exception:
        pass


def _schedule(slot_id, delay):
    from world import monster_respawn

    old = _pending_calls.pop(slot_id, None)
    if not isinstance(old, (int, float)):
        _cancel_call(old)
    _, slots = get_slots()
    slot = slots.get(slot_id) or {}
    due = float(slot.get("respawn_at") or (time.time() + max(0.0, delay)))
    _pending_calls[slot_id] = due
    monster_respawn.schedule_callback(delay, monster_respawn.timed_town_respawn, str(slot_id), due)


def on_monster_death(monster, killing_damage_type=None, slayer=None):
    """Record the kill, retire the monster and schedule its neighborhood respawn."""
    from world import monster_respawn

    if slayer is None:
        slayer = (
            getattr(getattr(monster, "db", None), "last_attacker", None)
            or getattr(getattr(monster, "ndb", None), "last_attacker", None)
        )
    try:
        from world import item_history
        if slayer is not None:
            item_history.record_notable_kill_for_character(slayer, monster)
    except Exception:
        pass
    try:
        from world import nemesis
        if nemesis.is_nemesis(monster):
            nemesis.on_nemesis_slain(monster, slayer=slayer)
    except Exception:
        pass

    if monster_respawn.temporary(monster):
        monster.delete()
        return 0
    kill_room = monster.location
    if getattr(monster.db, "newbie_area_id", None):
        from world import gnosis
        gnosis.schedule_newbie_respawn(monster, delay=None)
        pending = monster_respawn.pending("newbie:" + str(monster.db.spawn_slot_id or ""))
        wait = pending["delay"] if pending else gnosis.NEWBIE_RESPAWN_SECONDS
        monster.delete()
        return wait
    if getattr(monster.db, "cloud_road_fresh", False):
        mid = monster.db.monster_id
        delay = 0
        if mid:
            advance_cloud_road_generation(mid)
            delay = monster_respawn.add(
                "fresh:" + str(mid), "fresh", kill_room,
                home_room=_illium_rooms().get(CLOUD_ROAD_ID), mob_id=str(mid))
        monster.delete()
        return delay
    slot_id = monster.db.spawn_slot_id
    scr, slots = get_slots()
    slot = slots.get(slot_id)
    delay = respawn_delay()
    if slot is None:
        extra = monster_respawn.schedule_unslotted(monster)
        monster.delete()
        return extra or 0
    if slot is not None:
        slot["kill_count"] = int(slot.get("kill_count") or 0) + 1
        slot["kill_room_id"] = kill_room.id if kill_room is not None else None
        slot["respawn_at"] = time.time() + delay
        slot["pending_delay"] = delay
        slot["monster_id_dbref"] = None
        slot["deaths_total"] = int(slot.get("deaths_total") or 0) + 1
        dmg_type = killing_damage_type or getattr(monster.db, "last_damage_type", None)
        from world import darwinism
        now_combat = time.time()
        darwinism.fade_slot(slot, now_combat)
        starter = darwinism.is_starter_ward(
            getattr(monster.db, "level", None),
            slot.get("zone_max_level"),
            bool(slot.get("starter_ward") or getattr(monster.db, "starter_ward", False)),
        )
        if starter:
            slot["darwin_resist"] = {}
            slot["darwin_last_combat_at"] = now_combat
        elif dmg_type:
            dres, last_at, adapted = darwinism.record_adaptation(
                slot.get("darwin_resist") or {}, dmg_type, now_combat)
            nxt = float(dres.get(dmg_type, 0.0))
            slot["darwin_resist"] = dres
            slot["darwin_last_combat_at"] = last_at
            try:
                from world import chronicle
                chronicle.record_adaptation(
                    monster.db.short_name or monster.key,
                    dmg_type,
                    int(round(nxt * 100)),
                    int(slot["kill_count"]),
                )
            except Exception:
                pass
        slots[slot_id] = slot
        _save_slots(scr, slots)
    monster.delete()
    if slot is not None:
        _schedule(slot_id, delay)
    return delay


def do_respawn(slot_id):
    _pending_calls.pop(slot_id, None)
    scr, slots = get_slots()
    slot = slots.get(slot_id)
    if slot is None:
        return None
    if _monster_for_slot(slot_id) is not None:
        return _monster_for_slot(slot_id)
    from world import monster_respawn

    roster = {s["id"]: s for s in load_roster()["monsters"]}
    spec = roster.get(slot["monster_id"], {})
    rooms = _illium_rooms()
    home = _spec_home_room(spec, rooms) if spec.get("fixed_cockroach") else rooms.get(slot["home_room_key"])
    kill_room = monster_respawn.room_by_id(slot.get("kill_room_id"))
    if kill_room is None:
        kill_room = rooms.get(slot.get("current_room_key")) or home
    room, dist = monster_respawn.choose_room(
        kill_room, home_room=home, cockroach=bool(spec.get("fixed_cockroach")))
    if room is None:
        wait = respawn_delay()
        slot["respawn_at"] = time.time() + wait
        slot["pending_delay"] = wait
        slots[slot_id] = slot
        _save_slots(scr, slots)
        _schedule(slot_id, wait)
        from evennia.utils import logger
        logger.log_warn("No different room available for monster respawn %s; retrying later." % slot_id)
        return None
    slot["respawn_at"] = None
    slot["last_respawn_distance"] = dist
    slot["last_respawn_room"] = room.db.illium_id if room is not None else None
    if room is not None:
        slot["current_room_key"] = room.db.illium_id
    slots[slot_id] = slot
    _save_slots(scr, slots)
    mon = spawn_slot(slot_id, room=room)
    if mon is not None and mon.location:
        mon.location.msg_contents(respawn_arrival_line(mon))
    if spec.get("home") == CLOUD_ROAD_ID and int(slot.get("kill_count") or 0) >= 1:
        spawn_fresh_cloud_road_starter(spec)
    return mon


def drop_corpse(monster):
    room = monster.location
    if room is None:
        return None
    short = monster.db.short_name or monster.key
    corpse = create_object("typeclasses.monsters.Corpse", key="corpse of %s" % short, location=room)
    corpse.aliases.add("corpse")
    corpse.aliases.add("body")
    corpse.aliases.add("corpse of %s" % short)
    corpse.db.short_name = short
    corpse.db.source_desc = monster.db.desc
    corpse.db.is_corpse = True
    level = int(monster.db.level or 1)
    if is_sentient_monster(monster):
        coin_m = 1.0
        try:
            from world import dm_persona
            coin_m = dm_persona.coin_mult()
        except Exception:
            pass
        bronze, silver, gold = coin_drops_for_level(level, coin_mult=coin_m)
        corpse.db.bronze = bronze
        corpse.db.silver = silver
        corpse.db.gold = gold
        corpse.db.looted = False
    else:
        corpse.db.bronze = 0
        corpse.db.silver = 0
        corpse.db.gold = 0
        corpse.db.looted = False
    corpse.db.decay_at = time.time() + CORPSE_DECAY_SECONDS
    corpse.locks.add("get:false()")
    try:
        from world import corpse_ecosystem
        corpse_ecosystem.stamp_corpse_metadata(corpse, monster)
    except Exception:
        pass
    try:
        from world import corpse_ecosystem
        corpse_ecosystem.schedule_rise(corpse)
    except Exception:
        pass
    try:
        from world import beast_parts
        beast_parts.drop_part_in_corpse(monster, corpse)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world import healing_pours
        healing_pours.drop_potion_in_corpse(monster, corpse)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world import loot_regions
        loot_regions.drop_magic_in_corpse(monster, corpse)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world import farmland_loot
        farmland_loot.drop_farm_loot_in_corpse(monster, corpse)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    return corpse


def reset_all_monsters():
    """Daily reboot hook: every slot back to kill_count 0 (Level 1), corpses
    cleared, and every town monster freshly spawned at its home room."""
    for slot_id, call in list(_pending_calls.items()):
        _cancel_call(call)
        _pending_calls.pop(slot_id, None)
    from world import monster_respawn
    monster_respawn.clear()
    for mid, call in list(_pending_fresh_calls.items()):
        _cancel_call(call)
        _pending_fresh_calls.pop(mid, None)
    removed_corpses = 0
    for c in corpses():
        c.delete()
        removed_corpses += 1
    for m in living_monsters():
        m.delete()
    roster = load_roster()["monsters"]
    scr, slots = get_slots()
    rooms = _illium_rooms()
    for spec in roster:
        slot_id = "slot_" + spec["id"]
        slots[slot_id] = {"slot_id": slot_id, "monster_id": spec["id"],
                          "home_room_key": spec["home"], "kill_count": 0,
                          "current_room_key": spec["home"], "respawn_at": None,
                          "pending_delay": None, "monster_id_dbref": None}
    _save_slots(scr, slots)
    spawned = 0
    for spec in roster:
        if spawn_slot("slot_" + spec["id"], room=rooms.get(spec["home"])) is not None:
            spawned += 1
    ensure_maintenance_script()
    return {"slots": len(roster), "spawned": spawned, "corpses_removed": removed_corpses,
            "living": len(living_monsters())}


def reset_escalation():
    """Name looked up by world.reboot.reset_monster_escalation on the daily reboot."""
    return reset_all_monsters()


def slot_report():
    scr, slots = get_slots()
    rows = []
    now = time.time()
    for slot_id, slot in sorted(slots.items()):
        mon = _monster_for_slot(slot_id)
        rows.append({
            "slot": slot_id,
            "kill_count": slot.get("kill_count"),
            "next_level": level_for_kills(slot.get("kill_count")),
            "alive": mon is not None,
            "level": int(mon.db.level or 1) if mon else None,
            "room": (mon.location.key if mon and mon.location else None),
            "room_id": (mon.location.db.illium_id if mon and mon.location else None),
            "home": slot.get("home_room_key"),
            "respawn_in": (round(slot["respawn_at"] - now, 1) if slot.get("respawn_at") else None),
            "scheduled_delay": slot.get("pending_delay"),
            "last_respawn_distance": slot.get("last_respawn_distance"),
            "timer_active": slot_id in _pending_calls,
        })
    return rows


STATIONARY_KEYWORDS = ("rat", "slime", "beetle", "crab")
WANDERING_KEYWORDS = ("cat", "alley_tom", "dog", "mongrel", "hound", "goblin", "jackal")


def is_wandering_monster(mon):
    """True for roaming city mobs (cats, dogs, mongrels, goblins); False for rats, slimes, and guards."""
    if mon is None or not getattr(mon.db, "is_monster", False):
        return False
    if (
        getattr(mon.db, "city_guard", False)
        or getattr(mon.db, "stationary", False)
        or getattr(mon.db, "can_wander", True) is False
        or getattr(mon.db, "newbie_area_id", None)
    ):
        return False
    if getattr(mon.db, "wanders", False):
        return True
    ident = " ".join(
        str(x or "").lower()
        for x in (
            getattr(mon.db, "monster_id", ""),
            getattr(mon.db, "short_name", ""),
            getattr(mon, "key", ""),
        )
    )
    if any(k in ident for k in STATIONARY_KEYWORDS):
        return False
    return any(k in ident for k in WANDERING_KEYWORDS)


def is_in_combat_with_anyone(mon):
    """True if any character in the room is currently fighting mon."""
    if mon is None or not getattr(mon, "location", None):
        return False
    if getattr(mon.ndb, "combat_target", None) is not None:
        return True
    for obj in mon.location.contents:
        if obj == mon:
            continue
        if getattr(obj.ndb, "combat_target", None) == mon:
            return True
    return False


def wander_monster(mon, now=None, force=False, rng=None):
    """Move a wandering monster one step along Valenholm city streets when idle."""
    rng = rng or random
    now = time.time() if now is None else float(now)
    if not is_wandering_monster(mon):
        return False
    if not mon.location or is_in_combat_with_anyone(mon):
        return False
    from world.dog_companion import is_companion
    if is_companion(mon):
        return False
    if mon.db.scuffle_return or mon.db.scuffle_pending:
        return False
    entered = getattr(mon.ndb, "entered_room_at", None)
    if entered is None:
        mon.ndb.entered_room_at = now
        if not force:
            mon.ndb.next_wander_at = now + rng.uniform(WANDER_MIN_SECONDS, WANDER_MAX_SECONDS)
            return False
    elif not force and (now - float(entered)) < WANDER_MIN_SECONDS:
        return False
    due = getattr(mon.ndb, "next_wander_at", None)
    if due is None:
        mon.ndb.next_wander_at = now + rng.uniform(WANDER_MIN_SECONDS, WANDER_MAX_SECONDS)
        if not force:
            return False
    elif not force and now < float(due):
        return False
    is_fresh = bool(getattr(mon.db, "cloud_road_fresh", False))
    mon_mid = getattr(mon.db, "monster_id", None)
    valid_exits = []
    for ex in getattr(mon.location, "exits", []) or []:
        dest = ex.destination
        if dest is None or dest.location is not None or not is_street_room(dest):
            continue
        try:
            from world import pet_bounty
            if pet_bounty.is_collared_pet(mon) and not pet_bounty.is_town_room(dest):
                continue
        except Exception:
            pass
        if is_fresh and "cloud road" not in (dest.key or "").lower():
            continue
        if mon_mid:
            same_count = sum(
                1 for o in dest.contents
                if getattr(o.db, "is_monster", False) and getattr(o.db, "monster_id", None) == mon_mid
            )
            if same_count >= 2:
                continue
        valid_exits.append((ex, dest))
    mon.ndb.next_wander_at = now + rng.uniform(WANDER_MIN_SECONDS, WANDER_MAX_SECONDS)
    if not valid_exits:
        return False
    ex, dest = rng.choice(valid_exits)
    old_room = mon.location
    from world import combat_prose
    short = combat_prose.short_combat_name(mon).capitalize()
    old_room.msg_contents("%s leaves." % short, exclude=[mon])
    mon.move_to(dest, quiet=True)
    mon.ndb.entered_room_at = now
    mon.ndb.next_wander_at = now + rng.uniform(WANDER_MIN_SECONDS, WANDER_MAX_SECONDS)
    dest.msg_contents("%s enters." % short, exclude=[mon])
    return True


_ILLIUM_ROOM_ID_CACHE = {"at": 0.0, "ids": None}


def _illium_room_ids(now=None):
    """Cached set of Illium city room IDs (the only rooms where street wandering can occur)."""
    now = time.time() if now is None else float(now)
    cached = _ILLIUM_ROOM_ID_CACHE["ids"]
    if cached is not None and (now - _ILLIUM_ROOM_ID_CACHE["at"]) < 300.0:
        return cached
    ids = set(
        ObjectDB.objects.filter(
            db_location__isnull=True,
            db_attributes__db_key="illium_room",
        ).values_list("id", flat=True)
    )
    _ILLIUM_ROOM_ID_CACHE["ids"] = ids
    _ILLIUM_ROOM_ID_CACHE["at"] = now
    return ids


def wander_tick(now=None):
    """Periodic hook called from maintenance_tick to roam idle city mobs."""
    now = time.time() if now is None else float(now)
    city_rooms = _illium_room_ids(now)
    if not city_rooms:
        return 0
    moved = 0
    seen = set()
    cand_ids = set(
        ObjectDB.objects.filter(
            db_tags__db_key=MONSTER_TAG,
            db_tags__db_category=MONSTER_TAG,
            db_location_id__in=city_rooms,
        ).values_list("id", flat=True)
    )
    try:
        for oid in ObjectDB.objects.filter(
            db_tags__db_category="ecosystem",
            db_location_id__in=city_rooms,
        ).values_list("id", flat=True):
            cand_ids.add(oid)
    except Exception:
        pass
    if not cand_ids:
        return 0
    for mon in ObjectDB.objects.filter(id__in=cand_ids, db_location__isnull=False).select_related("db_location"):
        if mon.id in seen:
            continue
        seen.add(mon.id)
        if not getattr(mon.db, "is_monster", False):
            continue
        try:
            if wander_monster(mon, now=now):
                moved += 1
        except Exception:
            pass
    return moved


_MAINT_TICK_COUNTER = 0


def maintenance_tick():
    global _MAINT_TICK_COUNTER
    _MAINT_TICK_COUNTER += 1
    tick_n = _MAINT_TICK_COUNTER
    now = time.time()
    try:
        from world import corpse_ecosystem
        corpse_ecosystem.reanimation_tick(now)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    for c in corpses():
        decay_at = c.db.decay_at
        if decay_at and now >= decay_at:
            if c.location:
                c.location.msg_contents("The %s crumbles away into dust." % c.key)
            c.delete()
    try:
        from world import monster_respawn
        monster_respawn.tick(now)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    scr, slots = get_slots()
    slotted_live = _slotted_living_monsters(
        slot_ids=list(slots.keys()),
        dbref_hints=[s.get("monster_id_dbref") for s in slots.values() if s.get("monster_id_dbref")],
    )
    for slot_id, slot in list(slots.items()):
        if slot_id in slotted_live:
            continue
        due = slot.get("respawn_at")
        if due is None:
            spawn_slot(slot_id)
        elif now >= due:
            do_respawn(slot_id)
        elif slot_id not in _pending_calls:
            _schedule(slot_id, due - now)
    try:
        from world.combat import regen_tick
        regen_tick()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world import dog_companion
        dog_companion.companion_regen_tick()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    # Stagger ambient/non-urgent world sweeps so 5s regen ticks stay lightweight.
    if tick_n % 3 == 0:
        try:
            wander_tick(now)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        try:
            from world import scuffles
            scuffles.tick(now)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        try:
            from world import gnosis
            gnosis.newbie_idle_emote_tick(now)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        try:
            from world import corpse_ecosystem
            corpse_ecosystem.scavenger_feed_tick(now)
            corpse_ecosystem.cleanup_grave_mounds(now)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    if tick_n % 6 == 0:
        try:
            from world.undercroft import maintenance
            maintenance()
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        try:
            from world.playground import replenish_floor_weapons
            replenish_floor_weapons()
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        try:
            from world.ecosystem import ensure_ecosystem
            ensure_ecosystem()
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        try:
            ensure_cloud_road_starters()
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        try:
            from world import pet_bounty
            pet_bounty.tick_pet_decay(now)
            pet_bounty.guard_hunt_tick()
        except Exception:
            from evennia.utils import logger
            logger.log_trace()


class MonsterMaintenance(DefaultScript):
    def at_script_creation(self):
        self.key = MAINT_SCRIPT_KEY
        self.desc = "Illium monster respawns, corpse decay and player regeneration"
        self.interval = 5
        self.persistent = True


def ensure_maintenance_script():
    found = search_script(MAINT_SCRIPT_KEY)
    if found:
        scr = found[0]
        if scr.typeclass_path != "world.monsters.MonsterMaintenance":
            scr.swap_typeclass("world.monsters.MonsterMaintenance", clean_attributes=False)
        if not scr.is_active:
            scr.start()
        return scr
    return create_script("world.monsters.MonsterMaintenance", key=MAINT_SCRIPT_KEY,
                         persistent=True, interval=5)


def _maintenance_repeat(self):
    try:
        maintenance_tick()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()


MonsterMaintenance.at_repeat = _maintenance_repeat
