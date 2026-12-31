"""
Valenholm Jeweler: rings, necklaces, amulets, Diablo-style passive inventory charms,
and gem + gold custom forging.

Sebastian (28 Dec 2026):
  - The Ring Store becomes a full Jeweler (Daphne the Master Jeweler).
  - Many rings, necklaces, amulets and charms to choose from, for every build.
  - Bring a gem (amethyst, ruby, ...) and gold, and the Jeweler forges it into a
    ring, necklace, amulet or charm.
  - Charms work like Diablo charms: they give passive bonuses while they sit in
    your inventory, without being worn. At most 5 charms are active at once.
  - Look at a shop item before buying it (inspect <#>).
  - Ask the Jeweler for a build or a stat (ask jeweler tank, list strength).

Evennia first: gem forging uses Evennia's own crafting contrib
(evennia.contrib.game_systems.crafting.CraftingRecipe). Gems are crafting
materials tagged in the category "crafting_material", and the Jeweler's bench is
a crafting tool tagged "jeweler_bench" in the category "crafting_tool".
"""

from evennia.contrib.game_systems.crafting import CraftingRecipe
from evennia.contrib.game_systems.crafting.crafting import CraftingValidationError

ITEM = "typeclasses.items.GameItem"

JEWELER_ID = "sys_jeweler"
JEWELER_ROOM = "landmark_rs"
JEWELER_KEY = "Daphne the Master Jeweler"
JEWELER_TITLE = "Valenholm Jeweler"
JEWELER_ROOM_DESC = (
    "The Valenholm Jeweler is a bright workshop and boutique in one. Glass cases hold "
    "rings, necklaces and amulets on black velvet, and a shallow tray of small carved "
    "charms sits beside the counter. At the back, a jeweler's bench holds tiny files, "
    "a setting punch and a dish of loose gems. Daphne works there with a lens screwed "
    "into one eye, and does not look up until you speak."
)
JEWELER_DESC = (
    "Daphne the Master Jeweler is a spare, grey-haired craftsperson with burnished "
    "fingertips and a jeweler's lens pushed up on the forehead. Daphne sells finished "
    "rings, necklaces, amulets and charms, and will forge a gem you bring into a piece "
    "of your choice, for gold. Daphne speaks little and measures everything."
)
BENCH_ID = "sys_jeweler_bench"

CHARM_CAP = 5
CHARM_TIERS = {"small": 1, "grand": 2, "relic": 3}

STAT_NAMES = {
    "STR": "Strength", "DEX": "Dexterity", "CON": "Constitution", "INT": "Intelligence",
    "WIS": "Wisdom", "CHA": "Charisma", "STA": "Stamina",
}
POOL_NAMES = {"HP": "max HP", "SP": "max SP", "EP": "max EP", "AC": "AC"}
UTILITY_NAMES = {
    "haggle": "Haggle", "infravision": "Infravision", "waterwalking": "Waterwalking",
    "light": "Light", "regen": "Regeneration",
}

SLOT_TEXT = {
    "finger": "Finger (left or right)",
    "neck": "Neck",
    "amulet": "Amulet (neck)",
}


def bonus_text(bonuses):
    """Short human text for a bonus dict, for example '+1 STR, +6 max HP'."""
    parts = []
    for key, val in (bonuses or {}).items():
        if key in UTILITY_NAMES:
            if key == "haggle":
                parts.append("+%d%% Haggle" % int(val))
            elif key == "regen":
                parts.append("+%d Regeneration" % int(val))
            else:
                parts.append(UTILITY_NAMES[key])
            continue
        label = key if key in STAT_NAMES or key in POOL_NAMES else str(key)
        if key in POOL_NAMES:
            label = POOL_NAMES[key]
        parts.append("%+d %s" % (int(val), label))
    return ", ".join(parts) if parts else "none"


# ---------------------------------------------------------------------------
# Catalog
# ---------------------------------------------------------------------------

def _piece(key, price, kind, bonuses, desc, tier=None, weight=0.05, aliases=None, roles=()):
    """kind: ring, necklace, amulet, charm."""
    if kind == "ring":
        slot, category = "finger", "armor"
    elif kind == "necklace":
        slot, category = "neck", "armor"
    elif kind == "amulet":
        slot, category = "amulet", "armor"
    else:
        slot, category = None, "general"
    extra = {
        "category": category,
        "magic": True,
        "jewelry": True,
        "jewelry_kind": kind,
        "jewel_bonuses": dict(bonuses),
        "build_roles": list(roles),
        "stats_text": "Bonuses: %s." % bonus_text(bonuses),
    }
    if slot:
        extra["slot"] = slot
        extra["valid_verbs"] = ["wear"]
    if kind == "charm":
        extra["is_charm"] = True
        extra["charm_tier"] = tier or "small"
    return {
        "key": key, "price": int(price), "aliases": list(aliases or []), "magic": True,
        "desc": desc, "material": "gold, silver and gemstone", "weight": weight,
        "extra": extra,
    }


def _gem(key, price, tag, desc, aliases=None):
    return {
        "key": key, "price": int(price), "aliases": list(aliases or []), "magic": False,
        "desc": desc, "material": "gemstone", "weight": 0.05, "tag": tag,
        "extra": {"category": "general", "is_gem": True, "gem_tag": tag},
    }


JEWELRY = {
    # Rings (finger)
    "iron band ring": _piece("Iron Band Ring", 45, "ring", {"STR": 1},
        "A plain, heavy band of dark iron, sized for a strong hand.", roles=("tank", "melee")),
    "oakheart ring": _piece("Oakheart Ring", 55, "ring", {"CON": 1},
        "A ring of polished oak heartwood bound with a thin copper wire.", roles=("tank",)),
    "granite ring": _piece("Granite Ring", 70, "ring", {"AC": 1},
        "A grey granite ring carved with a simple shield knot.", roles=("tank",)),
    "copper ring": _piece("Copper Ring", 50, "ring", {"DEX": 1},
        "A slim copper ring, light enough that you forget it is there.", roles=("agile", "melee")),
    "bone ring": _piece("Bone Ring", 50, "ring", {"STA": 1},
        "A ring cut from pale bone and rubbed smooth by long use.", roles=("agile", "melee")),
    "silver ring": _piece("Silver Ring", 60, "ring", {"INT": 1},
        "A silver ring engraved with tiny, neat letters in an old script.", roles=("caster",)),
    "moon ring": _piece("Moon Ring", 60, "ring", {"WIS": 1},
        "A pale ring set with a sliver of moonstone.", roles=("caster",)),
    "gilt ring": _piece("Gilt Ring", 55, "ring", {"CHA": 1},
        "A gilt ring that catches the light whenever you gesture.", roles=("utility",)),
    # Necklaces (neck)
    "iron torque": _piece("Iron Torque", 80, "necklace", {"STR": 1, "HP": 4},
        "A twisted iron torque that sits heavy on the collarbone.", weight=0.3, roles=("tank", "melee")),
    "river necklace": _piece("River Necklace", 75, "necklace", {"DEX": 1, "STA": 1},
        "A necklace of smooth river pebbles strung on waxed cord.", weight=0.2, roles=("agile",)),
    "scholar necklace": _piece("Scholar Necklace", 90, "necklace", {"INT": 1, "SP": 4},
        "A necklace hung with a small brass tablet of old formulae.", weight=0.2, roles=("caster",)),
    "trader necklace": _piece("Trader Necklace", 85, "necklace", {"CHA": 1, "haggle": 5},
        "A necklace of bright trade beads from the southern caravans.", weight=0.2, roles=("utility",)),
    # Amulets (amulet slot)
    "bear amulet": _piece("Bear Amulet", 110, "amulet", {"CON": 1, "HP": 6},
        "An amulet carved as a bear, warm to the touch.", weight=0.15, roles=("tank",)),
    "ward amulet": _piece("Ward Amulet", 120, "amulet", {"AC": 2},
        "A flat amulet of layered bronze, etched with ward signs.", weight=0.15, roles=("tank",)),
    "sage amulet": _piece("Sage Amulet", 115, "amulet", {"WIS": 1, "SP": 5},
        "An amulet of blue glass that hums faintly near spellcasters.", weight=0.1, roles=("caster",)),
    "runner amulet": _piece("Runner Amulet", 100, "amulet", {"STA": 1, "EP": 5},
        "An amulet shaped like a running hare.", weight=0.1, roles=("agile", "melee")),
    "lantern amulet": _piece("Lantern Amulet", 95, "amulet", {"light": 1},
        "An amulet holding a bead of steady golden light.", weight=0.1, roles=("utility",)),
    # Passive inventory charms (Diablo style)
    "small might charm": _piece("Small Might Charm", 60, "charm", {"STR": 1},
        "A small carved charm. Carried in your pack, it lends strength to your arms.", tier="small", weight=0.05, roles=("tank", "melee")),
    "small vigor charm": _piece("Small Vigor Charm", 60, "charm", {"CON": 1},
        "A small carved charm. Carried in your pack, it steadies your body.", tier="small", weight=0.05, roles=("tank",)),
    "small grace charm": _piece("Small Grace Charm", 60, "charm", {"DEX": 1},
        "A small carved charm. Carried in your pack, it lightens your step.", tier="small", weight=0.05, roles=("agile",)),
    "small barter charm": _piece("Small Barter Charm", 65, "charm", {"haggle": 5},
        "A small charm stamped like a coin. Merchants seem to like you better.", tier="small", weight=0.05, roles=("utility",)),
    "grand mind charm": _piece("Grand Mind Charm", 160, "charm", {"INT": 1, "WIS": 1},
        "A grand charm of dark wood inlaid with silver thought-lines.", tier="grand", weight=0.1, roles=("caster",)),
    "grand bulwark charm": _piece("Grand Bulwark Charm", 180, "charm", {"AC": 1, "HP": 8},
        "A grand charm shaped like a tower shield, heavy for its size.", tier="grand", weight=0.15, roles=("tank",)),
    "grand renewal charm": _piece("Grand Renewal Charm", 170, "charm", {"regen": 1, "SP": 4},
        "A grand charm of green stone that feels faintly alive.", tier="grand", weight=0.1, roles=("caster", "utility")),
    "relic wanderer charm": _piece("Relic Wanderer Charm", 300, "charm", {"infravision": 1, "DEX": 1},
        "An old relic charm. Carried, it lets you see warm shapes in the dark.", tier="relic", weight=0.1, roles=("utility", "agile")),
    "relic tide charm": _piece("Relic Tide Charm", 320, "charm", {"waterwalking": 1, "STA": 1},
        "A relic charm of blue shell. Carried, it lets you walk on still water.", tier="relic", weight=0.1, roles=("utility",)),
    "relic sovereign charm": _piece("Relic Sovereign Charm", 350, "charm", {"STR": 1, "CON": 1, "HP": 10},
        "A relic charm crowned with a tiny gold circlet, made for those who stand in front.", tier="relic", weight=0.15, roles=("tank",)),
}

# Gems: tag in crafting_material, tier sets the forging fee and bonus size.
GEMS = {
    "amethyst": {"key": "Amethyst", "tier": 1, "fee": 100, "bonuses": {"WIS": 1, "SP": 3}, "roles": ("caster",),
                 "desc": "A violet amethyst, cut clean and cool."},
    "garnet": {"key": "Garnet", "tier": 1, "fee": 100, "bonuses": {"HP": 6, "CON": 1}, "roles": ("tank",),
               "desc": "A deep red garnet with a dull inner glow."},
    "topaz": {"key": "Topaz", "tier": 1, "fee": 110, "bonuses": {"STA": 1, "EP": 5}, "roles": ("agile", "melee"),
              "desc": "A golden topaz, bright as late afternoon."},
    "moonstone": {"key": "Moonstone", "tier": 1, "fee": 110, "bonuses": {"WIS": 1, "regen": 1}, "roles": ("caster", "utility"),
                  "desc": "A polished moonstone, milky white with a soft blue sheen."},
    "onyx": {"key": "Onyx", "tier": 2, "fee": 160, "bonuses": {"CON": 1, "AC": 1}, "roles": ("tank",),
             "desc": "A black onyx, smooth and heavy for its size."},
    "emerald": {"key": "Emerald", "tier": 2, "fee": 170, "bonuses": {"DEX": 1, "STA": 1}, "roles": ("agile", "melee"),
                "desc": "A green emerald with a clear, sharp heart."},
    "ruby": {"key": "Ruby", "tier": 2, "fee": 180, "bonuses": {"STR": 2}, "roles": ("tank", "melee"),
             "desc": "A ruby the colour of fresh coals."},
    "sapphire": {"key": "Sapphire", "tier": 2, "fee": 180, "bonuses": {"INT": 2, "SP": 4}, "roles": ("caster",),
                 "desc": "A blue sapphire, deep as evening water."},
    "opal": {"key": "Opal", "tier": 3, "fee": 240, "bonuses": {"CHA": 2, "haggle": 5}, "roles": ("utility",),
             "desc": "An opal that shifts colour as it turns."},
    "diamond": {"key": "Diamond", "tier": 3, "fee": 320, "bonuses": {"AC": 2, "HP": 8}, "roles": ("tank",),
                "desc": "A clear diamond that throws tiny sparks of light."},
}

GEM_GOODS = {}
for _g, _spec in GEMS.items():
    if _g == "moonstone":
        continue  # already sold by the Mage Guild enchanter
    GEM_GOODS[_g] = _gem(_spec["key"], max(12, _spec["fee"] // 5), _g, _spec["desc"], aliases=[_g, "gem"])

JEWELER_STOCK = list(JEWELRY.keys()) + list(GEM_GOODS.keys())

FORMS = {
    "ring": {"kind": "ring", "noun": "Ring", "mult": 1.0},
    "necklace": {"kind": "necklace", "noun": "Necklace", "mult": 1.2},
    "amulet": {"kind": "amulet", "noun": "Amulet", "mult": 1.3},
    "charm": {"kind": "charm", "noun": "Charm", "mult": 1.1},
}


def forge_fee(gem, form):
    fee = GEMS[gem]["fee"] * FORMS[form]["mult"]
    return int(round(fee / 5.0) * 5)


def forged_bonuses(gem, form):
    bonuses = dict(GEMS[gem]["bonuses"])
    if form in ("amulet", "necklace"):
        # Neck pieces are larger and hold a little more of the gem.
        for pool in ("HP", "SP", "EP"):
            if pool in bonuses:
                bonuses[pool] += 2
    return bonuses


def forged_key(gem, form):
    return "%s %s" % (GEMS[gem]["key"], FORMS[form]["noun"])


def register_goods():
    from world import evennia_systems as sysmod

    for name, spec in list(JEWELRY.items()) + list(GEM_GOODS.items()):
        sysmod.GOODS[name] = spec
    return len(JEWELRY)


# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

def setup_jeweler():
    """Turn the Ring Shop into the Valenholm Jeweler and stock Daphne. Idempotent."""
    from evennia.utils.create import create_object
    from evennia.utils.search import search_object_by_tag
    from world import shop_economy as SE

    register_goods()
    SE.register_goods()
    room = SE._room(JEWELER_ROOM)
    if room is None:
        return False
    room.key = JEWELER_TITLE
    room.db.desc = JEWELER_ROOM_DESC

    found = search_object_by_tag(key=JEWELER_ID, category="systems_id")
    npc = found[0] if found else None
    if npc is None:
        npc = create_object("typeclasses.cityfolk.CityNPC", key=JEWELER_KEY, location=room)
        npc.tags.add(JEWELER_ID, category="systems_id")
    npc.key = JEWELER_KEY
    if npc.location != room:
        npc.location = room
    npc.db.desc = JEWELER_DESC
    npc.aliases.clear()
    for a in ("daphne", "jeweler", "jeweller", "master jeweler", "ringmaker", "ring maker", "daphne the master jeweler"):
        npc.aliases.add(a)
    npc.db.gear = []
    npc.db.condition = "Daphne looks calm and attentive."
    npc.db.illium_npc = True
    npc.db.system_role = "merchant"
    npc.db.system_id = JEWELER_ID
    npc.db.is_jeweler = True
    npc.db.buys = True
    sells = [[n, int(JEWELRY[n]["price"])] for n in JEWELRY]
    sells += [[n, int(GEM_GOODS[n]["price"])] for n in GEM_GOODS]
    old = {e[0]: e[1] for e in (npc.db.sells or [])}
    for name, price in old.items():
        if name not in JEWELRY and name not in GEM_GOODS:
            sells.append([name, price])
    npc.db.sells = sells
    npc.locks.add("get:false()")
    npc.locks.add("puppet:false()")

    found = search_object_by_tag(key=BENCH_ID, category="systems_id")
    bench = found[0] if found else None
    if bench is None:
        bench = create_object("typeclasses.objects.Object", key="A jeweler's bench", location=room)
        bench.tags.add(BENCH_ID, category="systems_id")
    if bench.location != room:
        bench.location = room
    bench.db.desc = (
        "A sturdy jeweler's bench with tiny files, a setting punch, a small anvil and a "
        "dish of loose gems. Daphne forges gems into jewelry here."
    )
    bench.aliases.clear()
    for a in ("bench", "jeweler's bench", "jewelers bench", "jeweler bench"):
        bench.aliases.add(a)
    bench.tags.add("jeweler_bench", category="crafting_tool")
    bench.locks.add("get:false()")
    return True


def is_jeweler(npc):
    try:
        return bool(npc.attributes.get("is_jeweler")) or npc.attributes.get("system_id") == JEWELER_ID
    except Exception:
        return False


def jeweler_here(caller):
    room = getattr(caller, "location", None)
    if not room:
        return None
    for obj in room.contents:
        if is_jeweler(obj):
            return obj
    return None


# ---------------------------------------------------------------------------
# Passive charms
# ---------------------------------------------------------------------------

def is_charm(obj):
    try:
        return bool(obj.attributes.get("is_charm"))
    except Exception:
        return False


def carried_charms(char):
    try:
        contents = list(char.contents)
    except Exception:
        return []
    return [o for o in contents if is_charm(o)]


def _tier(obj):
    return CHARM_TIERS.get(str(obj.attributes.get("charm_tier") or "small").lower(), 1)


def active_charms(char):
    """Up to CHARM_CAP active charms: kept charms first, then highest tier, then carried order."""
    charms = carried_charms(char)
    order = {id(o): i for i, o in enumerate(charms)}
    ranked = sorted(charms, key=lambda o: (0 if getattr(o, "is_kept", False) else 1, -_tier(o), order[id(o)]))
    return ranked[:CHARM_CAP]


def _worn_jewelry(char):
    try:
        contents = list(char.contents)
    except Exception:
        return []
    out = []
    for o in contents:
        try:
            if o.attributes.get("jewelry") and not is_charm(o) and getattr(o.db, "worn_slot", None):
                out.append(o)
        except Exception:
            pass
    return out


def _add(total, bonuses):
    for k, v in dict(bonuses or {}).items():
        try:
            total[k] = total.get(k, 0) + int(v)
        except (TypeError, ValueError):
            if v:
                total[k] = 1


def jewelry_bonuses(char):
    """All bonuses from active charms plus worn rings, necklaces and amulets."""
    total = {}
    for o in active_charms(char):
        _add(total, o.attributes.get("jewel_bonuses"))
    for o in _worn_jewelry(char):
        _add(total, o.attributes.get("jewel_bonuses"))
    return total


def charm_bonus(char, key):
    if char is None or isinstance(char, str) or not hasattr(char, "contents"):
        return 0
    try:
        return int(jewelry_bonuses(char).get(str(key).upper() if len(str(key)) <= 3 else str(key), 0))
    except Exception:
        return 0


def sync_charm_pools(char):
    """Apply HP, SP and EP bonuses from jewelry to the stored max pools, by delta."""
    if char is None or isinstance(char, str) or not hasattr(char, "attributes"):
        return
    if getattr(char, "_holm_charm_sync", False):
        return
    try:
        char._holm_charm_sync = True
        bonuses = jewelry_bonuses(char)
        for pool, attr in (("HP", "max_hp"), ("SP", "max_sp"), ("EP", "max_ep")):
            want = int(bonuses.get(pool, 0))
            current = char.attributes.get(attr)
            if current is None:
                continue
            current = int(current)
            applied = int(char.attributes.get("charm_%s_applied" % pool.lower()) or 0)
            stamp = char.attributes.get("charm_%s_stamp" % pool.lower())
            if stamp is not None and int(stamp) != current:
                applied = 0  # something else reset the pool
            if want == applied and stamp is not None:
                continue
            new = max(1, current - applied + want)
            char.attributes.add(attr, new)
            char.attributes.add("charm_%s_applied" % pool.lower(), want)
            char.attributes.add("charm_%s_stamp" % pool.lower(), new)
            cur_attr = attr.replace("max_", "")
            cur = char.attributes.get(cur_attr)
            if cur is not None:
                if want > applied and int(cur) >= current:
                    char.attributes.add(cur_attr, min(new, int(cur) + (want - applied)))
                elif int(cur) > new:
                    char.attributes.add(cur_attr, new)
    except Exception:
        pass
    finally:
        try:
            char._holm_charm_sync = False
        except Exception:
            pass


def charm_ac_bonus(char):
    return charm_bonus(char, "AC")


def has_utility(char, name):
    try:
        return bool(jewelry_bonuses(char).get(name))
    except Exception:
        return False


def charms_text(char):
    charms = carried_charms(char)
    active = active_charms(char)
    active_ids = {o.id for o in active}
    lines = ["Charms (%d of %d active):" % (len(active), CHARM_CAP)]
    if not charms:
        lines.append(" You carry no charms.")
    for o in sorted(charms, key=lambda o: (o.id not in active_ids, -_tier(o))):
        state = "active" if o.id in active_ids else "inactive"
        kept = " [kept]" if getattr(o, "is_kept", False) else ""
        lines.append(" %s%s (%s, %s)" % (o.key, kept, o.attributes.get("charm_tier") or "small", state))
        lines.append("   %s" % bonus_text(o.attributes.get("jewel_bonuses")))
    total = jewelry_bonuses(char)
    if total:
        lines.append("Total jewelry bonus: %s" % bonus_text(total))
    lines.append("Keep a charm to make it active first.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Inspect before buying
# ---------------------------------------------------------------------------

def _spec_for_row(merchant, row):
    from world import evennia_systems as sysmod

    if row.get("buyback"):
        stock = list(merchant.db.buyback_stock or [])
        idx = row.get("bb_index")
        if idx is not None and 0 <= idx < len(stock):
            entry = stock[idx]
            attrs = dict(entry.get("attrs") or {})
            return {"key": entry["key"], "desc": attrs.get("desc"), "weight": attrs.get("weight"),
                    "material": attrs.get("material"), "extra": attrs, "magic": entry.get("magic")}
        return {}
    return dict(sysmod.GOODS.get(row["name"], {}))


def inspect_text(merchant, row, number=None):
    spec = _spec_for_row(merchant, row)
    extra = dict(spec.get("extra") or {})
    lines = []
    head = row["label"]
    if number:
        head = "#%d %s" % (number, head)
    lines.append(head)
    kind = extra.get("jewelry_kind")
    category = extra.get("category") or "general"
    if extra.get("is_charm"):
        lines.append("Type: Passive Inventory Charm (%s)" % (extra.get("charm_tier") or "small"))
        lines.append("Slot: none, works from your inventory")
    elif kind:
        lines.append("Type: %s" % kind.capitalize())
        lines.append("Slot: %s" % SLOT_TEXT.get(extra.get("slot"), extra.get("slot") or "none"))
    elif extra.get("is_gem"):
        lines.append("Type: Gem (for forging at the Jeweler)")
    elif category == "weapon":
        lines.append("Type: Weapon")
        lines.append("Slot: Weapon hand")
    elif category == "armor":
        lines.append("Type: Armor")
        lines.append("Slot: %s" % (extra.get("slot") or "none"))
    else:
        ctype = extra.get("consumable_type")
        if extra.get("is_wand"):
            lines.append("Type: Wand")
        elif ctype:
            lines.append("Type: %s" % str(ctype).capitalize())
        else:
            lines.append("Type: Item")
    bonuses = extra.get("jewel_bonuses")
    if bonuses:
        lines.append("Bonuses: %s" % bonus_text(bonuses))
    stats = extra.get("stats")
    if isinstance(stats, dict) and stats:
        bits = []
        for k, v in stats.items():
            if isinstance(v, (int, float)):
                bits.append("%+d %s" % (v, str(k).replace("_", " ")))
        if bits:
            lines.append("Stats: %s" % ", ".join(bits))
    if extra.get("armor_bonus"):
        lines.append("AC: +%s" % extra.get("armor_bonus"))
    if category == "weapon":
        if extra.get("weapon_type"):
            lines.append("Damage type: %s" % extra.get("weapon_type"))
        if extra.get("damage_bonus"):
            lines.append("Damage: +%s" % extra.get("damage_bonus"))
        if extra.get("two_handed"):
            lines.append("Hands: both")
    if extra.get("is_wand"):
        lines.append("Charges: %s" % extra.get("charges"))
    effect = extra.get("effect")
    if isinstance(effect, dict) and effect:
        lines.append("Effect: %s" % ", ".join("%s %s" % (str(k).replace("_", " "), v) for k, v in effect.items()))
    if extra.get("stats_text") and not bonuses:
        lines.append(str(extra.get("stats_text")))
    if row.get("magic") or spec.get("magic"):
        lines.append("Magic: yes")
    weight = spec.get("weight")
    if weight is not None:
        try:
            lines.append("Weight: %g kg" % float(weight))
        except (TypeError, ValueError):
            lines.append("Weight: %s" % weight)
    desc = spec.get("desc")
    if desc:
        lines.append(str(desc))
    lines.append("Price: %s gold" % format(int(row["price"]), ","))
    lines.append("In stock: %d" % int(row["qty"]))
    lines.append("Buy it with: buy %s" % (number if number else row["label"]))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Filtering by build or stat
# ---------------------------------------------------------------------------

FILTERS = {
    "tank": ("role", "tank"), "tanks": ("role", "tank"), "defense": ("role", "tank"),
    "caster": ("role", "caster"), "casters": ("role", "caster"), "mage": ("role", "caster"),
    "magic": ("role", "caster"), "spellcaster": ("role", "caster"),
    "agile": ("role", "agile"), "melee": ("role", "melee"), "fighter": ("role", "melee"),
    "rogue": ("role", "agile"), "utility": ("role", "utility"),
    "strength": ("bonus", "STR"), "str": ("bonus", "STR"),
    "dexterity": ("bonus", "DEX"), "dex": ("bonus", "DEX"),
    "constitution": ("bonus", "CON"), "con": ("bonus", "CON"),
    "intelligence": ("bonus", "INT"), "int": ("bonus", "INT"),
    "wisdom": ("bonus", "WIS"), "wis": ("bonus", "WIS"),
    "charisma": ("bonus", "CHA"), "cha": ("bonus", "CHA"),
    "stamina": ("bonus", "STA"), "sta": ("bonus", "STA"),
    "ac": ("bonus", "AC"), "armor": ("bonus", "AC"), "armour": ("bonus", "AC"),
    "hp": ("bonus", "HP"), "health": ("bonus", "HP"), "hit points": ("bonus", "HP"),
    "sp": ("bonus", "SP"), "mana": ("bonus", "SP"),
    "ep": ("bonus", "EP"), "endurance": ("bonus", "EP"),
    "haggle": ("bonus", "haggle"), "infravision": ("bonus", "infravision"),
    "waterwalking": ("bonus", "waterwalking"), "light": ("bonus", "light"),
    "regen": ("bonus", "regen"), "regeneration": ("bonus", "regen"),
    "charm": ("kind", "charm"), "charms": ("kind", "charm"),
    "ring": ("kind", "ring"), "rings": ("kind", "ring"),
    "necklace": ("kind", "necklace"), "necklaces": ("kind", "necklace"),
    "amulet": ("kind", "amulet"), "amulets": ("kind", "amulet"),
    "gem": ("kind", "gem"), "gems": ("kind", "gem"),
}


def _matches(extra, kind_filter):
    mode, want = kind_filter
    if mode == "kind":
        if want == "gem":
            return bool(extra.get("is_gem"))
        return extra.get("jewelry_kind") == want
    bonuses = dict(extra.get("jewel_bonuses") or {})
    if mode == "bonus":
        return want in bonuses
    roles = set(extra.get("build_roles") or [])
    if want in roles:
        return True
    role_bonus = {
        "tank": ("STR", "CON", "AC", "HP"),
        "caster": ("INT", "WIS", "SP"),
        "agile": ("DEX", "STA", "EP"),
        "melee": ("STR", "DEX", "STA"),
        "utility": ("CHA", "haggle", "infravision", "waterwalking", "light", "regen"),
    }
    return any(b in bonuses for b in role_bonus.get(want, ()))


def filter_rows(rows, text):
    """Return (filtered rows with original numbers, label) or (None, None)."""
    key = (text or "").strip().lower()
    if key.startswith("for "):
        key = key[4:].strip()
    if key.startswith("with "):
        key = key[5:].strip()
    spec = FILTERS.get(key)
    if spec is None:
        return None, None
    from world import evennia_systems as sysmod

    out = []
    for i, row in enumerate(rows, 1):
        if row.get("buyback"):
            extra = {}
        else:
            extra = dict(sysmod.GOODS.get(row["name"], {}).get("extra") or {})
        if _matches(extra, spec):
            r = dict(row)
            r["number"] = i
            out.append(r)
    return out, key


def format_filtered(rows, width=38):
    """Mobile list that keeps the original shop numbers. Rows <= width chars."""
    from world import shop_economy as SE

    lines = [" # %-*s %6s" % (SE.NAME_WIDTH, "Name", "Gold")]
    for row in rows:
        label = SE._fit_name(str(row["label"]), SE.NAME_WIDTH)
        price = format(int(row["price"]), ",")
        if len(price) > 6:
            price = price[-6:]
        line = "%2d %-*s %6s" % (int(row["number"]), SE.NAME_WIDTH, label, price)
        if row.get("magic") and label:
            line = line.replace(label, "%s%s|n" % (SE.MAGIC_COLOR, label), 1)
        lines.append(line)
    if not rows:
        lines.append(" Nothing matches.")
    return lines


def matching_recipes(text):
    key = (text or "").strip().lower()
    for pre in ("for ", "with "):
        if key.startswith(pre):
            key = key[len(pre):]
    spec = FILTERS.get(key)
    if spec is None:
        return []
    mode, want = spec
    out = []
    for gem, g in GEMS.items():
        for form in FORMS:
            bonuses = forged_bonuses(gem, form)
            extra = {"jewel_bonuses": bonuses, "build_roles": list(g["roles"]),
                     "jewelry_kind": form, "is_charm": form == "charm"}
            if mode == "kind" and want == "gem":
                continue
            if _matches(extra, spec):
                out.append((gem, form, forge_fee(gem, form), bonuses))
    return out


def recipes_text(filter_text=None):
    lines = []
    if filter_text:
        matches = matching_recipes(filter_text)
        lines.append("Gem forging for %s:" % filter_text)
    else:
        matches = [(g, f, forge_fee(g, f), forged_bonuses(g, f)) for g in GEMS for f in FORMS]
        lines.append("Daphne forges gems with gold:")
    if not matches:
        lines.append(" No gem recipes match.")
    for gem, form, fee, bonuses in matches:
        lines.append(" %s %s: %d gold" % (gem, form, fee))
        lines.append("   %s" % bonus_text(bonuses))
    lines.append("Bring the gem. Example: forge ruby ring")
    lines.append("Forms: ring, necklace, amulet, charm.")
    return "\n".join(lines)


def filter_text_for_shop(caller, merchant, text):
    from world import shop_economy as SE

    rows = SE.stock_rows(merchant, caller)
    picked, key = filter_rows(rows, text)
    if picked is None:
        return None
    jeweler = is_jeweler(merchant)
    lines = ["%s, %s:" % (merchant.key, key)]
    lines.extend(format_filtered(picked))
    if jeweler:
        lines.append("")
        lines.append(recipes_text(key))
    lines.append("See stats first: inspect <#>")
    return "\n".join(lines)


def jeweler_reply(caller, topic):
    """Reply for ask jeweler <topic>. None if the topic is not a jeweler topic."""
    jeweler = jeweler_here(caller)
    if jeweler is None:
        return None
    topic = (topic or "").strip().lower()
    if topic.startswith("about "):
        topic = topic[6:].strip()
    if topic in ("", "help", "jewelry", "jewellery"):
        return (
            "Daphne says, \"Tell me what you fight as. Ask me about tank, caster, "
            "strength, constitution or charms. Bring a gem and gold, and I will forge it: "
            "forge <gem> <ring|necklace|amulet|charm>. Ask me about gems to see the fees.\""
        )
    if topic in ("craft", "crafting", "forge", "forging", "gems", "gem", "recipes", "recipe"):
        return recipes_text()
    text = filter_text_for_shop(caller, jeweler, topic)
    return text


def parse_forge(text):
    """'ruby amulet' or 'amulet ruby' or 'amethyst ring' -> recipe name or None."""
    words = (text or "").lower().replace("a ", " ").split()
    gem = next((w for w in words if w in GEMS), None)
    form = next((w for w in words if w in FORMS), None)
    if gem and form:
        return "%s %s" % (gem, form)
    return None


def jeweler_recipes():
    from world import jeweler_recipes

    return jeweler_recipes.JEWELER_RECIPES
