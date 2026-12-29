"""
Magical loot table and corpse drop hook for The Long Fields Farmland.

Sebastian (29 Dec 2026):
  - Gnosis (the newbie region) does not drop magical jewelry or charms.
  - Once players step outside Gnosis into the level 10 to 20 farmland, monsters
    begin dropping magical charms, amulets, and rings compatible with
    world.jeweler (passive inventory charms up to 5 active, wearable rings and
    amulets that apply jewel_bonuses).
"""

from __future__ import annotations

import random
from evennia.utils.create import create_object

ITEM_TYPECLASS = "typeclasses.items.GameItem"


def _bonus_text(bonuses: dict) -> str:
    parts = []
    for stat, val in bonuses.items():
        parts.append("%+d %s" % (int(val), str(stat)))
    return ", ".join(parts) if parts else "none"


def _item_spec(key, kind, tier, bonuses, value_gold, desc, aliases=None, roles=()):
    """Build a farmland magical item spec matching world.jeweler attributes."""
    if kind == "ring":
        slot, category = "finger", "armor"
    elif kind == "amulet":
        slot, category = "amulet", "armor"
    else:
        slot, category = None, "general"
    return {
        "key": key,
        "kind": kind,
        "tier": int(tier),
        "slot": slot,
        "category": category,
        "bonuses": dict(bonuses),
        "value": int(value_gold),
        "desc": desc,
        "aliases": list(aliases or []),
        "roles": list(roles),
    }


# 18 magical drop items across 3 tiers (6 charms, 6 rings, 6 amulets)
FARM_LOOT_POOL = {
    # --- Tier 1: small animals and early pasture drops ---
    "cloverleaf_luck_charm": _item_spec(
        "Cloverleaf Luck Charm", "charm", 1, {"DEX": 1, "CHA": 1}, 65,
        "A four-leaf clover pressed between two discs of clouded horn and bound in brass wire. "
        "It smells faintly of dry hay and stubborn good fortune. Passive charm: carry it in your pack.",
        aliases=["cloverleaf charm", "luck charm", "charm"], roles=("agile",),
    ),
    "spurred_rooster_charm": _item_spec(
        "Spurred Rooster Charm", "charm", 1, {"STR": 1, "DEX": 1}, 70,
        "A silvered cockspur etched with tiny tally marks. Carrying it makes your elbows feel "
        "unreasonably ready for an argument. Passive charm: carry it in your pack.",
        aliases=["rooster charm", "spur charm", "charm"], roles=("melee", "agile"),
    ),
    "twisted_copper_field_ring": _item_spec(
        "Twisted Copper Field-Ring", "ring", 1, {"DEX": 1, "STA": 1}, 60,
        "Two strands of farmyard copper braided tight and quenched in creek water. "
        "A faint green patina clings to the inside of the band.",
        aliases=["copper field-ring", "field ring", "copper ring", "ring"], roles=("agile", "melee"),
    ),
    "tarnished_yeoman_band": _item_spec(
        "Tarnished Yeoman's Band", "ring", 1, {"STR": 1, "CON": 1}, 75,
        "A thick iron ring stamped with a sheaf of barley. Heavy enough to bruise knuckles "
        "and stubborn enough to outlast three generations of ploughing.",
        aliases=["yeoman band", "yeoman ring", "iron ring", "ring"], roles=("tank", "melee"),
    ),
    "straw_woven_talisman": _item_spec(
        "Straw-Woven Talisman", "amulet", 1, {"CON": 1, "WIS": 1}, 65,
        "A harvest knot of gilded wheat straw dipped in clear resin so it never crumbles. "
        "It sits light against the collarbone and hums softly in damp air.",
        aliases=["straw talisman", "woven talisman", "talisman", "amulet"], roles=("healer", "tank"),
    ),
    "amber_honey_amulet": _item_spec(
        "Amber Honey Amulet", "amulet", 1, {"INT": 1, "CHA": 1}, 70,
        "A drop of dark orchard amber trapping a single wingless bee, hung on waxed linen cord. "
        "Hold it to the light and the gold inside seems to move.",
        aliases=["honey amulet", "amber amulet", "amulet"], roles=("caster",),
    ),

    # --- Tier 2: livestock, horses, and deeper fields ---
    "oat_sheaf_charm": _item_spec(
        "Oat-Sheaf Charm", "charm", 2, {"STA": 2, "CON": 1}, 125,
        "A thumb-sized bundle of bronze oat stalks tied with braided horsehair. "
        "Pasture hands swear it keeps a runner's lungs steady across six kilometers of mud. "
        "Passive charm: carry it in your pack.",
        aliases=["oat charm", "sheaf charm", "charm"], roles=("tank", "agile"),
    ),
    "iron_horseshoe_charm": _item_spec(
        "Iron Horseshoe Charm", "charm", 2, {"STR": 2, "AC": 1}, 140,
        "A miniature horseshoe hammered from cold-forged wagon tire iron, notched along the toe. "
        "It clinks with a reassuring weight at the bottom of a pack. Passive charm: carry it in your pack.",
        aliases=["horseshoe charm", "iron charm", "charm"], roles=("tank", "melee"),
    ),
    "shepherd_silver_ring": _item_spec(
        "Shepherd's Silver Ring", "ring", 2, {"WIS": 2, "INT": 1}, 130,
        "A narrow silver hoop incised with a crook and three stars. "
        "Cold to the touch, and it clears a fogged head faster than creek water.",
        aliases=["shepherd ring", "silver ring", "ring"], roles=("healer", "caster"),
    ),
    "creek_pebble_ring": _item_spec(
        "Creek-Pebble Ring", "ring", 2, {"INT": 2, "AC": 1}, 135,
        "A smooth blue river stone set in hammered pewter. The stone stays dry even in "
        "pouring rain and lends a quiet steadiness to spellwork.",
        aliases=["pebble ring", "creek ring", "ring"], roles=("caster",),
    ),
    "millstone_pendant": _item_spec(
        "Millstone Pendant", "amulet", 2, {"CON": 2, "AC": 1}, 145,
        "A disc of grey millstone grit no wider than a coin, bored through the center and "
        "strung on leather. Wearing it makes blows land like rain on slate.",
        aliases=["millstone amulet", "pendant", "amulet"], roles=("tank",),
    ),
    "bronze_bell_amulet": _item_spec(
        "Bronze Bell Amulet", "amulet", 2, {"DEX": 2, "AC": 1}, 135,
        "A tiny sheep-bell cast in bright bronze with its clapper soldered silent. "
        "It swings toward trouble half a heartbeat before you notice it yourself.",
        aliases=["bell amulet", "bronze bell", "amulet"], roles=("agile", "melee"),
    ),

    # --- Tier 3: goblin warren, cursed furrow, and named bosses ---
    "goblin_tooth_fetish": _item_spec(
        "Goblin Tooth Fetish", "charm", 3, {"STR": 2, "DEX": 2}, 220,
        "Three yellowed goblin tusks wired to a scrap of stolen brass kettle. "
        "Ugly enough to offend a jeweler, yet it sharpens every strike you throw. "
        "Passive charm: carry it in your pack.",
        aliases=["tooth fetish", "goblin fetish", "goblin charm", "charm"], roles=("melee", "agile"),
    ),
    "star_touched_corn_charm": _item_spec(
        "Star-Touched Corn Charm", "charm", 3, {"INT": 2, "WIS": 2}, 230,
        "A blackened kernel of blight-field maize veined with pale silver frost. "
        "It radiates a crisp, dry chill that steadies the mind in long fights. "
        "Passive charm: carry it in your pack.",
        aliases=["corn charm", "star charm", "charm"], roles=("caster", "healer"),
    ),
    "raider_iron_signet": _item_spec(
        "Raider's Iron Signet", "ring", 3, {"STR": 2, "CON": 1, "AC": 1}, 240,
        "A looted yeoman signet re-stamped by a goblin smith with a crude grinning snout. "
        "The iron is dense, heavy, and stubbornly lucky in a brawl.",
        aliases=["raider signet", "iron signet", "signet", "ring"], roles=("melee", "tank"),
    ),
    "blight_ward_ring": _item_spec(
        "Blight-Ward Ring", "ring", 3, {"INT": 2, "WIS": 1, "AC": 1}, 245,
        "A band of pale ash-wood wrapped in silver wire, carved with an old boundary rune. "
        "Frost refuses to form within a hand's span of it.",
        aliases=["blight ring", "ward ring", "ring"], roles=("caster", "healer"),
    ),
    "warren_glass_amulet": _item_spec(
        "Warren-Glass Amulet", "amulet", 3, {"INT": 2, "CHA": 2}, 225,
        "A shard of green bottle glass fused with copper slag in a goblin forge, polished "
        "to a wicked gleam. Spells slip off the tongue a fraction quicker while you wear it.",
        aliases=["warren amulet", "glass amulet", "amulet"], roles=("caster",),
    ),
    "reaper_ward_medallion": _item_spec(
        "Reaper's Ward Medallion", "amulet", 3, {"STR": 2, "CON": 2, "AC": 1}, 260,
        "A hammered bronze medallion stamped with a broken scythe. Cold as winter ploughland, "
        "and tough enough to turn a killing stroke.",
        aliases=["reaper medallion", "ward medallion", "medallion", "amulet"], roles=("tank", "melee"),
    ),
}

# Quest reward magical items (4 unique pieces, one per farmland quest)
FARM_QUEST_REWARDS = {
    "bramwell_fleece_charm": _item_spec(
        "Bramwell's Fleece-Lined Charm", "charm", 2, {"CON": 1, "AC": 1}, 160,
        "A brass medallion wrapped in a tuft of Barnaby's prize merino wool. "
        "Farmer Bramwell pressed it into your palm with rare, unsentimental gratitude. "
        "Passive charm: carry it in your pack.",
        aliases=["fleece charm", "bramwell charm", "charm"], roles=("tank",),
    ),
    "signet_of_the_long_fields": _item_spec(
        "Signet of the Long Fields", "ring", 3, {"STR": 2, "CON": 1, "AC": 1}, 280,
        "A heavy gold-washed bronze signet showing a ploughshare crossed with a spear. "
        "Awarded to those who drove the goblin raiders out from under the Great Hay Barn.",
        aliases=["long fields signet", "farm signet", "signet", "ring"], roles=("melee", "tank"),
    ),
    "hilda_hearthstone_amulet": _item_spec(
        "Hilda's Hearthstone Amulet", "amulet", 3, {"WIS": 2, "INT": 2, "AC": 1}, 270,
        "A warm flake of kitchen hearthstone caged in twisted silver wire. "
        "Hilda Bramwell swears it keeps frost, hexes, and foolishness equally at bay.",
        aliases=["hearthstone amulet", "hilda amulet", "amulet"], roles=("caster", "healer"),
    ),
    "horseshoe_luck_charm": _item_spec(
        "Joric's Horseshoe Luck Charm", "charm", 3, {"DEX": 2, "STA": 1, "AC": 1}, 260,
        "A cold-worked iron nail bent into a tidy horseshoe by Old Stablehand Joric himself. "
        "Balanced, light, and uncommonly lucky in open pasture. Passive charm: carry it in your pack.",
        aliases=["joric charm", "luck charm", "horseshoe charm", "charm"], roles=("agile", "melee"),
    ),
}

LOOT_BY_TIER = {
    1: [k for k, v in FARM_LOOT_POOL.items() if v["tier"] == 1],
    2: [k for k, v in FARM_LOOT_POOL.items() if v["tier"] == 2],
    3: [k for k, v in FARM_LOOT_POOL.items() if v["tier"] == 3],
}


def create_farm_magic_item(item_id: str, location=None):
    """Instantiate one magical charm, ring, or amulet with world.jeweler attributes."""
    spec = FARM_LOOT_POOL.get(item_id) or FARM_QUEST_REWARDS.get(item_id)
    if spec is None:
        return None
    obj = create_object(ITEM_TYPECLASS, key=spec["key"], location=location)
    for alias in spec.get("aliases") or []:
        obj.aliases.add(alias)
    obj.db.desc = spec["desc"]
    obj.db.value = int(spec["value"])
    obj.db.weight = 0.08
    obj.db.material = "enchanted metal and bone"
    obj.db.category = spec["category"]
    obj.db.magic = True
    obj.db.jewelry = True
    obj.db.jewelry_kind = spec["kind"]
    obj.db.jewel_bonuses = dict(spec["bonuses"])
    obj.db.build_roles = list(spec["roles"])
    obj.db.stats_text = "Bonuses: %s." % _bonus_text(spec["bonuses"])
    obj.db.farmland_loot_id = item_id
    if spec["slot"]:
        obj.db.slot = spec["slot"]
        obj.db.valid_verbs = ["wear"]
    if spec["kind"] == "charm":
        obj.db.is_charm = True
        obj.db.charm_tier = {1: "small", 2: "medium", 3: "large"}.get(spec["tier"], "small")
    return obj


def is_in_gnosis(monster) -> bool:
    """Return True if a monster belongs to Gnosis / the newbie region (never drops magic loot)."""
    if monster is None:
        return True
    db = getattr(monster, "db", None)
    if db is not None and getattr(db, "newbie_area_id", None):
        return True
    loc = getattr(monster, "location", None)
    if loc is not None and hasattr(loc, "db"):
        if getattr(loc.db, "gnosis_area", None) or getattr(loc.db, "newbie_area", None):
            return True
        aid = str(getattr(loc.db, "area_id", "") or "")
        if aid.startswith("gnosis"):
            return True
    return False


def drop_farm_loot_in_corpse(monster, corpse, rng=None):
    """Roll magical charm/ring/amulet drops for Long Fields Farmland monsters."""
    if monster is None or corpse is None:
        return None
    if is_in_gnosis(monster):
        return None
    db = getattr(monster, "db", None)
    if db is None or getattr(db, "area_id", None) != "farmland":
        return None

    r = rng if rng is not None else random
    loot_tier = int(getattr(db, "farm_loot_tier", 1) or 1)
    guaranteed = bool(getattr(db, "farm_guaranteed_loot", False))

    chance = {1: 0.06, 2: 0.12, 3: 0.22}.get(loot_tier, 0.08)
    if not guaranteed and r.random() > chance:
        return None

    if loot_tier >= 3:
        pool = LOOT_BY_TIER[3] if guaranteed or r.random() < 0.70 else LOOT_BY_TIER[2]
    elif loot_tier == 2:
        pool = LOOT_BY_TIER[2] if r.random() < 0.65 else LOOT_BY_TIER[1]
    else:
        pool = LOOT_BY_TIER[1]

    item_id = r.choice(pool)
    return create_farm_magic_item(item_id, location=corpse)
