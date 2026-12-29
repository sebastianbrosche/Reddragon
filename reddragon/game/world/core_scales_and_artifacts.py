"""
Lodestones, spellbooks, rings of knowledge and the canonical scales for HOLM.

Pure Python. No Evennia runtime import is needed, so this module can be unit
tested on its own and wired into commands and objects later.

Parts:

1. Lodestones (LODESTONE_TYPES, LODESTONE_COLORS). A lodestone lets any player
   travel without being a Navigator. Six types, seven colour tiers that set the
   number of uses, and Navigator gemstone crafting (evaluate_gemstone_value,
   craft_lodestone). Start (Adventurers' Guild) and unknown lodestones cannot
   be crafted by players.

2. Spellbooks (SPELLBOOKS, 23 spells) and Rings of Knowledge
   (RINGS_OF_KNOWLEDGE, 10 spells). While equipped, they let the wearer cast
   the inscribed spell as if it were studied at 75 percent (granted_spell_pct).

3. The canonical scales and effect messages: equipment condition (12 tiers,
   current and max), hunger (7), alignment (11), armor class (8), damage (19),
   damage types (11), statistics, and every stat, resistance and full pool
   effect message.
"""

import copy

# ---------------------------------------------------------------------------
# 1. Lodestones
# ---------------------------------------------------------------------------

ADVENTURERS_GUILD_ROOM = "valenholm_adventurers_guild_entrance"
ADVENTURERS_GUILD_ROOM_NAME = "the Adventurers' Guild Entrance in Valenholm"

#: Islands and domains a lodestone can carry a traveller to, just outside the docks.
ISLAND_DOCKS = {
    "valenholm": {"name": "Valenholm", "dock_room": "valenholm_harbour_docks_outside"},
    "verdant_holm": {"name": "Verdant Holm", "dock_room": "verdant_holm_emerald_ferry_dock_outside"},
    "ravenmoor": {"name": "Ravenmoor", "dock_room": "ravenmoor_docks_outside"},
    "sunward_cape": {"name": "Sunward Cape", "dock_room": "sunward_cape_docks_outside"},
    "north_twin_holm": {"name": "North Twin Holm", "dock_room": "north_twin_holm_dock_outside"},
    "frostmere": {"name": "Frostmere", "dock_room": "frostmere_docks_outside"},
}

LODESTONE_TYPES = {
    "adventurer_guild": {
        "key": "adventurer_guild",
        "name": "Adventurers' Guild lodestone",
        "destination_rule": "Always takes you to " + ADVENTURERS_GUILD_ROOM_NAME + ".",
        "player_craftable": False,
        "source": "start stone given to new adventurers, or a found drop",
        "rebounds_each_use": False,
    },
    "specific": {
        "key": "specific",
        "name": "Specific location lodestone",
        "destination_rule": "Bound to one random room, which stays the same for the life of the stone.",
        "player_craftable": True,
        "source": "Navigator crafting or drops",
        "rebounds_each_use": False,
    },
    "choice": {
        "key": "choice",
        "name": "Choice lodestone",
        "destination_rule": "A specific location lodestone, but you choose the room to bind it to, once.",
        "player_craftable": True,
        "source": "Navigator crafting or drops",
        "rebounds_each_use": False,
    },
    "island": {
        "key": "island",
        "name": "Island lodestone",
        "destination_rule": "Takes you to just outside the docks of its named island.",
        "player_craftable": True,
        "source": "Navigator crafting or drops",
        "rebounds_each_use": False,
    },
    "random": {
        "key": "random",
        "name": "Random lodestone",
        "destination_rule": "Takes you to a random room in the world on every use.",
        "player_craftable": True,
        "source": "Navigator crafting or drops",
        "rebounds_each_use": True,
    },
    "unknown": {
        "key": "unknown",
        "name": "Unknown lodestone",
        "destination_rule": "Takes you to a random room you have not explored yet, on every use.",
        "player_craftable": False,
        "source": "boss and world drops only",
        "rebounds_each_use": True,
    },
}

#: Colour tiers from worst to best. Better colour means more uses.
LODESTONE_COLORS = {
    "red": {"color": "red", "rank": 1, "charges": 2, "label": "worst"},
    "orange": {"color": "orange", "rank": 2, "charges": 4},
    "yellow": {"color": "yellow", "rank": 3, "charges": 7},
    "green": {"color": "green", "rank": 4, "charges": 10},
    "blue": {"color": "blue", "rank": 5, "charges": 13},
    "indigo": {"color": "indigo", "rank": 6, "charges": 15},
    "violet": {"color": "violet", "rank": 7, "charges": 18, "label": "best"},
}
LODESTONE_COLOR_ORDER = ["red", "orange", "yellow", "green", "blue", "indigo", "violet"]

# Gemstone value tables. Value runs roughly 0 to 100.
GEM_TYPE_VALUE = {
    "quartz": 10, "agate": 14, "jasper": 16, "garnet": 24, "amethyst": 30,
    "topaz": 38, "aquamarine": 44, "opal": 50, "emerald": 62, "sapphire": 68,
    "ruby": 74, "diamond": 90, "moonstone": 80, "star_sapphire": 96,
}
GEM_SIZE_FACTOR = {
    "tiny": 0.45, "small": 0.65, "medium": 0.85, "large": 1.0, "huge": 1.15,
}
GEM_CONDITION_FACTOR = {
    "cracked": 0.35, "chipped": 0.55, "flawed": 0.75, "clear": 0.9,
    "flawless": 1.0, "perfect": 1.1,
}
#: Colour only matters for some gem types (the canonical "in some cases").
GEM_COLOR_SENSITIVE = {"diamond", "sapphire", "quartz", "topaz", "moonstone", "opal"}
GEM_COLOR_FACTOR = {
    "cloudy": 0.8, "pale": 0.9, "clear": 1.0, "deep": 1.08, "vivid": 1.15,
    "blue": 1.05, "pink": 1.1, "black": 0.95,
}

#: Minimum craft score for each colour tier (score is 0 to 100).
_COLOR_THRESHOLDS = [
    (88, "violet"), (74, "indigo"), (60, "blue"), (46, "green"),
    (32, "yellow"), (18, "orange"), (0, "red"),
]

#: Minimum craft score to obtain each craftable lodestone type when requested.
_TYPE_REQUIREMENT = {"random": 0, "specific": 20, "island": 45, "choice": 70}


def _norm(text):
    return str(text or "").strip().lower().replace("-", "_").replace(" ", "_")


def evaluate_gemstone_value(gem_type, size, condition, color=None):
    """Return a gemstone value from 0 to 100.

    Value depends on type, size and condition, and on colour only for gem
    types where colour matters.
    """
    gtype = _norm(gem_type)
    base = GEM_TYPE_VALUE.get(gtype, 12)
    value = base * GEM_SIZE_FACTOR.get(_norm(size), 0.85)
    value *= GEM_CONDITION_FACTOR.get(_norm(condition), 0.75)
    if color and gtype in GEM_COLOR_SENSITIVE:
        value *= GEM_COLOR_FACTOR.get(_norm(color), 1.0)
    return round(max(0.0, min(100.0, value)), 2)


def _gem_value(gemstone):
    if isinstance(gemstone, (int, float)):
        return max(0.0, min(100.0, float(gemstone)))
    if isinstance(gemstone, dict):
        if "value" in gemstone and not gemstone.get("gem_type"):
            return max(0.0, min(100.0, float(gemstone["value"])))
        return evaluate_gemstone_value(
            gemstone.get("gem_type"), gemstone.get("size"),
            gemstone.get("condition"), gemstone.get("color"))
    raise TypeError("gemstone must be a dict or a numeric value")


def _color_for_score(score):
    for threshold, color in _COLOR_THRESHOLDS:
        if score >= threshold:
            return color
    return "red"


def _pick(items, rng_roll):
    items = list(items)
    if not items:
        return None
    roll = max(0.0, min(0.999999, float(rng_roll)))
    return items[int(roll * len(items))]


def make_lodestone(lodestone_type, color, destination=None, island=None, source=None):
    """Build a lodestone dict of a given type and colour (any source)."""
    ltype = _norm(lodestone_type)
    col = _norm(color)
    if ltype not in LODESTONE_TYPES:
        raise ValueError("unknown lodestone type: %s" % lodestone_type)
    if col not in LODESTONE_COLORS:
        raise ValueError("unknown lodestone color: %s" % color)
    charges = LODESTONE_COLORS[col]["charges"]
    stone = {
        "kind": "lodestone",
        "type": ltype,
        "name": LODESTONE_TYPES[ltype]["name"],
        "color": col,
        "charges": charges,
        "max_charges": charges,
        "destination": None,
        "island": None,
        "bound": False,
        "source": source or LODESTONE_TYPES[ltype]["source"],
        "weight_kg": 0.3,
    }
    if ltype == "adventurer_guild":
        stone["destination"] = ADVENTURERS_GUILD_ROOM
        stone["bound"] = True
    elif ltype == "specific" and destination:
        stone["destination"] = destination
        stone["bound"] = True
    elif ltype == "choice" and destination:
        stone["destination"] = destination
        stone["bound"] = True
    elif ltype == "island":
        isl = _norm(island) if island else None
        if isl and isl not in ISLAND_DOCKS:
            raise ValueError("unknown island: %s" % island)
        stone["island"] = isl
        if isl:
            stone["destination"] = ISLAND_DOCKS[isl]["dock_room"]
            stone["bound"] = True
    return stone


def craft_lodestone(nav_skill_pct, nav_mastery_pct, gemstone, desired_type,
                    rng_roll=0.5, world_rooms=None, island=None):
    """Navigator guild crafting of a lodestone from a gemstone.

    The colour (and so the number of uses) depends on navigation skill,
    navigation mastery, the gemstone value and a small luck factor. The type
    must be one the crafter can reach: choice and island stones need a high
    score. Start (adventurer_guild) and unknown lodestones are refused.
    """
    want = _norm(desired_type)
    if want in ("start", "adventurer_guild_entrance", "adventurers_guild"):
        want = "adventurer_guild"
    if want not in LODESTONE_TYPES:
        return {"ok": False, "lodestone": None,
                "message": "There is no lodestone type called %s." % desired_type}
    if not LODESTONE_TYPES[want]["player_craftable"]:
        if want == "adventurer_guild":
            msg = "Start lodestones can no longer be created by players."
        else:
            msg = "Unknown lodestones can no longer be created by players. They come from other sources."
        return {"ok": False, "lodestone": None, "message": msg}

    skill = max(0.0, min(100.0, float(nav_skill_pct)))
    mastery = max(0.0, min(100.0, float(nav_mastery_pct)))
    gem = _gem_value(gemstone)
    luck = (max(0.0, min(1.0, float(rng_roll))) - 0.5) * 10.0
    score = max(0.0, min(100.0, 0.35 * skill + 0.30 * mastery + 0.35 * gem + luck))

    need = _TYPE_REQUIREMENT[want]
    if score < need:
        return {
            "ok": False, "lodestone": None, "score": round(score, 2),
            "message": ("Your navigation is not steady enough to shape a %s. "
                        "The gem crumbles to dust." % LODESTONE_TYPES[want]["name"].lower()),
        }

    color = _color_for_score(score)
    destination = None
    if want == "specific":
        rooms = list(world_rooms or [])
        destination = _pick(rooms, rng_roll) if rooms else "unbound_random_room"
    if want == "island" and not island:
        island = _pick(sorted(ISLAND_DOCKS), rng_roll)
    stone = make_lodestone(want, color, destination=destination, island=island,
                           source="Navigator crafting")
    stone["craft_score"] = round(score, 2)
    stone["gem_value"] = round(gem, 2)
    return {
        "ok": True, "lodestone": stone, "score": round(score, 2),
        "message": "The gem hums, warms, and settles into a %s lodestone (%d uses)."
                   % (color, stone["charges"]),
    }


def bind_choice_lodestone(stone, room_id):
    """Bind a choice lodestone to a room, once. Later attempts are refused."""
    if not isinstance(stone, dict) or stone.get("type") != "choice":
        return {"ok": False, "message": "Only a choice lodestone can be bound to a place you pick."}
    if stone.get("bound"):
        return {"ok": False, "message": "This lodestone is already bound to %s." % stone.get("destination")}
    if not room_id:
        return {"ok": False, "message": "You must name a place to bind the lodestone to."}
    stone["destination"] = room_id
    stone["bound"] = True
    return {"ok": True, "destination": room_id,
            "message": "The lodestone pulses and remembers this place."}


def use_lodestone(stone, world_rooms=None, explored_rooms=None, rng_roll=0.5):
    """Rub a lodestone. Spends one charge and returns the destination room.

    world_rooms: every room id in the world (for random and specific stones).
    explored_rooms: room ids this player has already visited (for unknown stones).
    """
    if not isinstance(stone, dict) or stone.get("kind") != "lodestone":
        return {"ok": False, "destination": None, "message": "That is not a lodestone."}
    if stone.get("charges", 0) <= 0:
        return {"ok": False, "destination": None, "charges": 0,
                "message": "The lodestone is dull and lifeless. It has no uses left."}

    ltype = stone["type"]
    rooms = list(world_rooms or [])
    dest = None
    if ltype == "adventurer_guild":
        dest = ADVENTURERS_GUILD_ROOM
    elif ltype == "specific":
        if not stone.get("destination") or stone.get("destination") == "unbound_random_room":
            stone["destination"] = _pick(rooms, rng_roll) or stone.get("destination")
            stone["bound"] = True
        dest = stone.get("destination")
    elif ltype == "choice":
        if not stone.get("bound"):
            return {"ok": False, "destination": None, "charges": stone["charges"],
                    "message": "This choice lodestone is not bound yet. Bind it to a place first."}
        dest = stone.get("destination")
    elif ltype == "island":
        isl = stone.get("island")
        if not isl:
            return {"ok": False, "destination": None, "charges": stone["charges"],
                    "message": "This island lodestone is not tuned to any island."}
        dest = ISLAND_DOCKS[isl]["dock_room"]
    elif ltype == "random":
        dest = _pick(rooms, rng_roll)
    elif ltype == "unknown":
        seen = set(explored_rooms or [])
        dest = _pick([r for r in rooms if r not in seen], rng_roll)
        if dest is None:
            return {"ok": False, "destination": None, "charges": stone["charges"],
                    "message": "The lodestone finds nowhere you have not already explored."}

    if dest is None:
        return {"ok": False, "destination": None, "charges": stone["charges"],
                "message": "The lodestone fails to find a destination."}

    stone["charges"] -= 1
    spent = stone["charges"] <= 0
    msg = "You rub the %s lodestone and the world folds around you." % stone["color"]
    if spent:
        msg += " The stone crumbles to dust."
    return {"ok": True, "destination": dest, "charges": stone["charges"],
            "spent": spent, "type": ltype, "message": msg}


# ---------------------------------------------------------------------------
# 2. Spellbooks and Rings of Knowledge
# ---------------------------------------------------------------------------

GRANTED_SPELL_PCT = 75

SPELLBOOK_SPELLS = [
    "barkskin", "clairvoyance", "condition orbit", "carrier pigeon",
    "continual darkness", "continual light", "create food", "create nav stone",
    "cure light wounds", "diagnose", "distant sell", "enlarge weapon",
    "estimate worth", "heal all in mud", "heavy weight", "identify",
    "magical void", "remove scar", "shrink weapon", "know alignment",
    "mana drain", "prayer for mankind", "remove poison",
]

RING_OF_KNOWLEDGE_SPELLS = [
    "Air Shield", "Barkskin", "Create Food", "Darkness", "Distant Sell",
    "Flame Blade", "Guild Portal", "Identify", "Light", "Mist Form",
]

SPELLBOOK_DESC = (
    "This ancient tome is covered with many runes of various descriptions. "
    "Their meaning is totally uncomprehensible. However, on the spine of the "
    "book, in plain letters, can be read: \"%s\"."
)
RING_DESC = (
    "This small, silver ring has a red jewel affixed to it that seems to glow and "
    "glimmer under different lights. Under careful inspection, the following can be "
    "read on the face of the gem: \"%s\"."
)


def _spell_key(name):
    return " ".join(str(name or "").strip().lower().replace("_", " ").split())


def _book(spell):
    return {
        "key": "spellbook_" + _spell_key(spell).replace(" ", "_"),
        "name": "Spellbook of %s" % spell,
        "kind": "spellbook",
        "spell": spell,
        "slot": "right_hand",
        "material": "leather",
        "weight_kg": 0.45,
        "granted_pct": GRANTED_SPELL_PCT,
        "desc": SPELLBOOK_DESC % spell,
    }


def _ring(spell):
    return {
        "key": "ring_of_knowledge_" + _spell_key(spell).replace(" ", "_"),
        "name": "Ring of Knowledge (%s)" % spell,
        "kind": "ring_of_knowledge",
        "spell": spell,
        "slot": "finger",
        "material": "silver",
        "weight_kg": 0.45,
        "granted_pct": GRANTED_SPELL_PCT,
        "desc": RING_DESC % spell,
    }


SPELLBOOKS = {_spell_key(s).replace(" ", "_"): _book(s) for s in SPELLBOOK_SPELLS}
RINGS_OF_KNOWLEDGE = {_spell_key(s).replace(" ", "_"): _ring(s) for s in RING_OF_KNOWLEDGE_SPELLS}


def _item_grants(item):
    """Return the spell an equipped item grants, or None."""
    if not isinstance(item, dict):
        return None
    kind = item.get("kind")
    key = item.get("key", "")
    if kind == "spellbook" or str(key).startswith("spellbook_"):
        return item.get("spell")
    if kind == "ring_of_knowledge" or str(key).startswith("ring_of_knowledge_"):
        return item.get("spell")
    return None


def granted_spell_pct(equipped_items, spell_name):
    """Return 75 if an equipped spellbook or ring of knowledge grants the spell, else 0."""
    want = _spell_key(spell_name)
    if not want:
        return 0
    items = equipped_items or []
    if isinstance(items, dict):
        items = list(items.values())
    for item in items:
        spell = _item_grants(item)
        if spell and _spell_key(spell) == want:
            return GRANTED_SPELL_PCT
    return 0


def effective_spell_pct(studied_pct, equipped_items, spell_name):
    """Best of the studied percentage and any equipped grant."""
    return max(int(studied_pct or 0), granted_spell_pct(equipped_items, spell_name))


# ---------------------------------------------------------------------------
# 3. Canonical scales
# ---------------------------------------------------------------------------

_CONDITIONS = [
    ("Mint", "Brand new"),
    ("Near-mint", "As good as new"),
    ("Excellent", "Has seen some use"),
    ("Great", "Has been well repaired"),
    ("Good", "Has been patched a few times"),
    ("Somewhat scratched", "Has been heavily used"),
    ("Heavily scratched", "Is heavily decayed"),
    ("Battered", "Is nearly worn out"),
    ("Broken", "Unusable"),
]
REPAIR_PYRO_THRESHOLD_INDEX = 6  # Heavily scratched / Is heavily decayed

EQUIPMENT_CURRENT_CONDITIONS = [c for c, _ in _CONDITIONS]
EQUIPMENT_MAX_CONDITIONS = [m for _, m in _CONDITIONS]
EQUIPMENT_CONDITION_SCALE = [
    {
        "index": i,
        "current": c,
        "max": m,
        "repair_pyro_threshold": i == REPAIR_PYRO_THRESHOLD_INDEX,
    }
    for i, (c, m) in enumerate(_CONDITIONS)
]


def _condition_index(value, table):
    if isinstance(value, int):
        if 0 <= value < len(table):
            return value
        raise ValueError("condition index out of range: %s" % value)
    v = str(value).strip().lower()
    for i, label in enumerate(table):
        if label.lower() == v:
            return i
    # accept the other column's label too
    other = EQUIPMENT_MAX_CONDITIONS if table is EQUIPMENT_CURRENT_CONDITIONS else EQUIPMENT_CURRENT_CONDITIONS
    for i, label in enumerate(other):
        if label.lower() == v:
            return i
    raise ValueError("unknown condition: %s" % value)


def condition_label(index, column="current"):
    table = EQUIPMENT_CURRENT_CONDITIONS if column == "current" else EQUIPMENT_MAX_CONDITIONS
    return table[max(0, min(len(table) - 1, int(index)))]


def decay_equipment(item, steps=1):
    """Wear an item down by steps. Never goes past Broken. Max condition is unchanged."""
    cur = _condition_index(item.get("condition", "Mint"), EQUIPMENT_CURRENT_CONDITIONS)
    mx = _condition_index(item.get("max_condition", "Brand new"), EQUIPMENT_MAX_CONDITIONS)
    new = min(len(_CONDITIONS) - 1, cur + max(0, int(steps)))
    item["condition"] = EQUIPMENT_CURRENT_CONDITIONS[new]
    item["condition_index"] = new
    item["max_condition"] = EQUIPMENT_MAX_CONDITIONS[mx]
    item["broken"] = new == len(_CONDITIONS) - 1
    return item


def repair_equipment(item, steps=1, method="repair"):
    """Repair an item by steps, never better than its max condition.

    Each repair lowers the max condition by one tier once the item has fallen
    to Heavily scratched or worse (the Repair/Pyro threshold), so worn gear
    slowly loses its ceiling. Pyro works the same way.
    """
    cur = _condition_index(item.get("condition", "Mint"), EQUIPMENT_CURRENT_CONDITIONS)
    mx = _condition_index(item.get("max_condition", "Brand new"), EQUIPMENT_MAX_CONDITIONS)
    steps = max(0, int(steps))
    if steps == 0 or cur == 0:
        item["condition"] = EQUIPMENT_CURRENT_CONDITIONS[cur]
        item["max_condition"] = EQUIPMENT_MAX_CONDITIONS[mx]
        return item
    if cur >= REPAIR_PYRO_THRESHOLD_INDEX:
        mx = min(len(_CONDITIONS) - 2, mx + 1) if mx < len(_CONDITIONS) - 2 else mx
        mx = max(mx, 0)
    new = max(mx, cur - steps)
    item["condition"] = EQUIPMENT_CURRENT_CONDITIONS[new]
    item["condition_index"] = new
    item["max_condition"] = EQUIPMENT_MAX_CONDITIONS[mx]
    item["broken"] = new == len(_CONDITIONS) - 1
    item["last_repair_method"] = method
    return item


# Canonical DaranMadrox 7 Hunger bands:
#   0-2% Starved (regen stopped), 3-10% Craving, 11-20% Hungry,
#   21-50% Peckish, 51-75% Content, 76-95% Full (regen starts to suffer),
#   96-100% Stuffed.
HUNGER_SCALE = [
    {"tier": "Stuffed", "min_pct": 96, "max_pct": 100, "regen_multiplier": 0.70},
    {"tier": "Full", "min_pct": 76, "max_pct": 95, "regen_multiplier": 0.85},
    {"tier": "Content", "min_pct": 51, "max_pct": 75, "regen_multiplier": 1.00},
    {"tier": "Peckish", "min_pct": 21, "max_pct": 50, "regen_multiplier": 0.90},
    {"tier": "Hungry", "min_pct": 11, "max_pct": 20, "regen_multiplier": 0.75},
    {"tier": "Craving", "min_pct": 3, "max_pct": 10, "regen_multiplier": 0.55},
    {"tier": "Starved", "min_pct": 0, "max_pct": 2, "regen_multiplier": 0.00},
]


def get_hunger_tier(pct):
    """Hunger tier dict for a fullness percentage (100 full down to 0 empty)."""
    p = max(0.0, min(100.0, float(pct)))
    for row in HUNGER_SCALE:
        if p >= row["min_pct"]:
            return dict(row)
    return dict(HUNGER_SCALE[-1])


ALIGNMENT_SCALE = [
    "God Like", "Saint", "Holy man", "Good", "Slightly Good", "Neutral",
    "Slightly Evil", "Evil", "Very Evil", "Demonic", "Satanic",
]
#: Alignment score runs from +1000 (God Like) to -1000 (Satanic).
ALIGNMENT_MIN_SCORE = -1000
ALIGNMENT_MAX_SCORE = 1000


def get_alignment_label(score):
    s = max(ALIGNMENT_MIN_SCORE, min(ALIGNMENT_MAX_SCORE, float(score)))
    width = (ALIGNMENT_MAX_SCORE - ALIGNMENT_MIN_SCORE) / float(len(ALIGNMENT_SCALE))
    idx = int((ALIGNMENT_MAX_SCORE - s) / width)
    idx = max(0, min(len(ALIGNMENT_SCALE) - 1, idx))
    return ALIGNMENT_SCALE[idx]


ARMOR_CLASS_SCALE = ["None", "Low", "Average", "High", "Vhigh", "Great", "Super", "BEST"]
#: Lower bound of armor class points for each label.
ARMOR_CLASS_THRESHOLDS = [0, 1, 10, 25, 45, 70, 100, 140]


def get_armor_class_label(ac):
    a = float(ac)
    label = ARMOR_CLASS_SCALE[0]
    for threshold, name in zip(ARMOR_CLASS_THRESHOLDS, ARMOR_CLASS_SCALE):
        if a >= threshold:
            label = name
    return label


DAMAGE_SCALE = [
    "None", "Almost nothing", "Negligible", "Noticeable", "Extremely low",
    "Very low", "Low", "Small", "Under average", "Average", "Above average",
    "Important", "Impressive", "High", "Very high", "Extremely high",
    "Enormous", "HUGE", "Incredible",
]
#: Lower bound of damage for each label.
DAMAGE_THRESHOLDS = [0, 1, 2, 4, 6, 9, 12, 16, 20, 25, 31, 38, 46, 55, 66, 80, 100, 130, 170]


def get_damage_label(dmg):
    d = float(dmg)
    if d <= 0:
        return DAMAGE_SCALE[0]
    label = DAMAGE_SCALE[1]
    for threshold, name in zip(DAMAGE_THRESHOLDS[1:], DAMAGE_SCALE[1:]):
        if d >= threshold:
            label = name
    return label


DAMAGE_TYPES = {
    "acid": "acid",
    "asph": "asphyxiation",
    "cold": "cold",
    "elec": "electric",
    "fire": "fire",
    "holy": "holy",
    "mag": "magical",
    "phys": "physical",
    "pois": "poison",
    "psi": "psionic",
    "unho": "unholy",
}

STATISTICS_SCALE = {
    "str": "strength",
    "dex": "dexterity",
    "con": "constitution",
    "sta": "stamina",
    "int": "intelligence",
    "wis": "wisdom",
    "cha": "charisma",
    "hpr": "hit point regeneration",
    "spr": "spell point regeneration",
    "epr": "endurance point regeneration",
}

STAT_EFFECT_MESSAGES = {
    "str": {"increase": "You feel stronger.", "decrease": "You feel weaker."},
    "dex": {"increase": "You feel agile.", "decrease": "You feel slower."},
    "con": {"increase": "Your muscles swell.", "decrease": "Your muscles shrink."},
    "sta": {"increase": "You feel more endurant.", "decrease": "You feel a bit drained."},
    "int": {"increase": "Your brain feels like a sponge.", "decrease": "You are a little confused."},
    "wis": {"increase": "You feel witty.", "decrease": "You feel less witty."},
    "cha": {"increase": "You feel more charismatic.", "decrease": "You seem less of a leader."},
    "hpr": {"increase": "Your heart beats an extra beat.", "decrease": "Your heart skips a beat."},
    "spr": {"increase": "Your brain pulses.", "decrease": "Your brain slows down."},
    "epr": {"increase": "You feel refreshed.", "decrease": "You feel tired."},
    "height": {"increase": "Your body grows.", "decrease": "Your body shrinks."},
    "weight": {"increase": "You feel heavier than air.", "decrease": "You feel lighter than air."},
    "infravision": {"increase": "You no longer require light to see.", "decrease": "You require light to see."},
}

RESISTANCE_EFFECT_MESSAGES = {
    "acid": {"increase": "Your skin becomes resistant.", "decrease": "Your skin becomes less resistant."},
    "asphyxiation": {"increase": "Your throat clears.", "decrease": "Your throat clogs back up."},
    "cold": {"increase": "You feel warm.", "decrease": "You feel less resist to cold."},
    "electric": {"increase": "You feel less conductive.", "decrease": "You feel more conductive."},
    "fire": {"increase": "You feel cool.", "decrease": "You feel less resistant to fire."},
    "holy": {"increase": "You feel closer to the good gods.", "decrease": "You feel further from the good gods."},
    "magic": {"increase": "You feel arcane power.", "decrease": "You feel a loss of arcane power."},
    "physical": {"increase": "You feel resistant.", "decrease": "You feel less resistant."},
    "poison": {"increase": "You feel your internals strengthen.", "decrease": "You feel your internals weaken."},
    "psionic": {"increase": "You feel your brain structure align.", "decrease": "You feel your brain lose focus."},
    "shadow": {"increase": "You feel less afraid of the dark.", "decrease": "You feel more afraid of the dark."},
    "unholy": {"increase": "You feel closer to the evil gods.", "decrease": "You feel further from the evil gods."},
}

FULL_POOL_MESSAGES = {
    "full_hps": "You feel fully healed.",
    "full_sps": "Your body glows with magical energy.",
    "full_eps": "You feel refreshed.",
}

_EFFECT_ALIASES = {
    "strength": "str", "dexterity": "dex", "constitution": "con", "stamina": "sta",
    "intelligence": "int", "wisdom": "wis", "charisma": "cha",
    "asph": "asphyxiation", "elec": "electric", "mag": "magic", "phys": "physical",
    "pois": "poison", "psi": "psionic", "unho": "unholy",
    "full hps": "full_hps", "full sps": "full_sps", "full eps": "full_eps",
}


def get_effect_message(key, increased=True):
    """Canonical effect line for a stat, resistance or full pool key."""
    k = " ".join(str(key or "").strip().lower().split())
    k = _EFFECT_ALIASES.get(k, k)
    k2 = k.replace(" ", "_")
    if k2 in FULL_POOL_MESSAGES:
        return FULL_POOL_MESSAGES[k2]
    side = "increase" if increased else "decrease"
    if k in STAT_EFFECT_MESSAGES:
        return STAT_EFFECT_MESSAGES[k][side]
    if k in RESISTANCE_EFFECT_MESSAGES:
        return RESISTANCE_EFFECT_MESSAGES[k][side]
    return None


def snapshot():
    """Deep copy of the catalogs, handy for tests and tooling."""
    return copy.deepcopy({
        "lodestone_types": LODESTONE_TYPES,
        "lodestone_colors": LODESTONE_COLORS,
        "spellbooks": SPELLBOOKS,
        "rings_of_knowledge": RINGS_OF_KNOWLEDGE,
    })
