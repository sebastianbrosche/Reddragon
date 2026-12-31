"""
HOLM shop economy: gold-only prices, mobile shop lists, buyback, Haggle.

Sebastian (28 Dec 2026):
  - Shop list rows must fit a phone. The Fado client wraps at about 38 to 40
    characters, so every list row stays at or under 38 visible characters.
  - Magic items show in their own colour (cyan).
  - keep / unkeep and sell all.
  - Anything a player sells to a shop stays in that shop's stock for buyback.
  - Standard magic items can be shop stock. Big-boss unique or artifact drops
    never enter random shop stock.
  - Prices depend on Charisma, Reputation and the Haggle skill.
  - Gold only. Shop prices are about ten times smaller than classic Islands of
    Myth numbers, and about 30 kills of your tier buys a solid normal weapon.
  - The Toy Store becomes a Wand Shop.
  - Potions are cheaper and well stocked, with short readable names.

Evennia first: prices ride on the existing merchant NPCs (world.evennia_systems
FOLK, CityNPC), loyalty moods (world.npc_loyalty), Haggle mastery (db.mastery,
trained with the existing train command) and potion buffs use Evennia contrib
buffs.
"""

import random
import time

from evennia.utils.ansi import strip_ansi

LIST_WIDTH = 38
MAGIC_COLOR = "|c"
NAME_WIDTH = 24

# Price spread. The shop markup is wide enough that even the best Charisma,
# Reputation and Haggle can never make buying and selling back profitable.
SELL_RATIO = 0.40
MAX_BUY_DISCOUNT = 0.25
MAX_SELL_BONUS = 0.25

HAGGLE_PASSIVE_CAP = 50
HAGGLE_MAX = 100
TRAVELERS = "Travelers' Guild"


def _w(key, price, weapon_type, length, weight, desc, two_handed=False, magic=False, aliases=None, material=None):
    return {
        "key": key, "price": price, "aliases": aliases or [], "magic": magic,
        "desc": desc, "material": material or "steel and leather", "weight": weight,
        "extra": {"category": "weapon", "slot": "weapon", "weapon_type": weapon_type,
                  "length": length, "two_handed": two_handed},
    }


def _a(key, price, slot, weight, desc, magic=False, aliases=None, material=None):
    return {
        "key": key, "price": price, "aliases": aliases or [], "magic": magic,
        "desc": desc, "material": material or "leather and iron", "weight": weight,
        "extra": {"category": "armor", "slot": slot},
    }


def _p(key, price, effect, desc, aliases=None):
    return {
        "key": key, "price": price, "aliases": aliases or [], "magic": True,
        "desc": desc, "material": "glass and potion", "weight": 0.3,
        "extra": {"category": "general", "consumable_type": "potion",
                  "valid_verbs": ["drink", "quaff", "sip", "use"], "effect": effect,
                  "shop_potion": True},
    }


def _wand(key, price, charges, effect, desc, aliases=None):
    return {
        "key": key, "price": price, "aliases": aliases or [], "magic": True,
        "desc": desc, "material": "carved wood", "weight": 0.2,
        "extra": {"category": "general", "is_wand": True, "wand_effect": effect,
                  "charges": charges, "max_charges": charges},
    }


CATALOG = {
    # Weapons (classic Islands of Myth prices divided by ten).
    "brass knuckles": _w("Brass knuckles", 22, "blunt", "12 cm", 0.5, "A plain pair of brass knuckles. Unarmed training works just as well with these on.", aliases=["knuckles"]),
    "leaf blade": _w("Leaf blade", 24, "slash", "55 cm", 0.7, "A living blade grown in the shape of a leaf. Grovekeepers favour it.", aliases=["leafblade", "leaf"], material="living leaf"),
    "wooden staff": _w("Wooden staff", 16, "blunt", "150 cm", 1.4, "A straight wooden staff, plain and sturdy.", aliases=["staff", "wood staff"], material="oak wood", two_handed=True),
    "wooden dagger": _w("Wooden dagger", 19, "pierce", "25 cm", 0.4, "A short dagger whittled from hard oak and hardened in a fire.", material="oak"),
    "iron knife": _w("Iron knife", 25, "pierce", "22 cm", 0.3, "A plain iron knife with a bone handle."),
    "iron dagger": _w("Iron dagger", 35, "pierce", "30 cm", 0.5, "A straight iron dagger with a leather wrapped grip."),
    "bronze long dagger": _w("Bronze long dagger", 38, "pierce", "38 cm", 0.6, "A long bronze dagger with a green patina near the guard.", material="bronze"),
    "bone shortsword": _w("Bone shortsword", 43, "slash", "55 cm", 1.1, "A shortsword carved from the dense leg bone of a great beast.", material="bone"),
    "bone longsword": _w("Bone longsword", 48, "slash", "85 cm", 1.6, "A longsword shaped from pale bone, lighter than steel.", material="bone"),
    "wooden club": _w("Wooden club", 52, "blunt", "70 cm", 1.8, "A heavy wooden club with a knot at the striking end.", material="oak"),
    "iron shortsword": _w("Iron shortsword", 65, "slash", "60 cm", 1.4, "A sturdy iron shortsword, the working blade of town guards."),
    "iron longsword": _w("Iron longsword", 85, "slash", "95 cm", 1.9, "A well balanced iron longsword with a plain crossguard."),
    "iron bastard sword": _w("Iron bastard sword", 95, "slash", "110 cm", 2.6, "A hand-and-a-half iron sword that can be swung with one hand or two."),
    "bronze two-handed sword": _w("Bronze two-handed sword", 108, "slash", "130 cm", 3.8, "A long bronze blade made to be swung with both hands.", two_handed=True, material="bronze"),
    "iron warhammer": _w("Iron warhammer", 92, "blunt", "80 cm", 3.2, "An iron warhammer with a square head and a short spike."),
    "coral blade": _w("Coral Blade", 445, "slash", "90 cm", 1.7, "A blade grown from red coral, hard as steel and warm to the touch. A faint shimmer runs along its edge.", magic=True, material="coral"),
    "glowing runesword": _w("Glowing runesword", 260, "slash", "95 cm", 1.8, "An iron longsword etched with runes that glow a soft blue.", magic=True),
    # Shields and armor.
    "small wooden shield": _a("Small wooden shield", 46, "shield", 2.0, "A small round shield of banded oak.", material="oak"),
    "large wooden shield": _a("Large wooden shield", 85, "shield", 3.5, "A large round shield of oak with an iron rim.", material="oak"),
    "red dragon shield": _a("Red dragon shield", 385, "shield", 4.0, "A shield faced with red dragon scales, warm as a hearthstone.", magic=True, material="dragon scale"),
    "leather vest": _a("Leather vest", 30, "torso", 2.5, "A vest of boiled leather with simple buckles.", material="leather"),
    "iron chain shirt": _a("Iron chain shirt", 120, "torso", 8.0, "A shirt of riveted iron rings.", material="iron"),
    "enchanted leather vest": _a("Enchanted leather vest", 150, "torso", 2.2, "A leather vest stitched with silver thread that hums faintly.", magic=True, material="leather"),
    "coral breastplate": _a("Coral Breastplate", 190, "torso", 6.0, "A breastplate of layered red coral, light and strong.", magic=True, material="coral"),
    # Potions. Short names so they fit a phone row.
    "hp healing potion": _p("Healing Potion", 20, {"heal_hp": 60}, "A small vial of red potion that closes wounds.", aliases=["healing potion", "hp potion", "healing", "hp healing potion", "healing potions"]),
    "sp mana potion": _p("Mana Potion", 25, {"heal_sp": 50}, "A small vial of blue potion that restores spell power.", aliases=["mana potion", "sp potion", "mana", "sp mana potion", "mana potions"]),
    "ep stamina potion": _p("Endurance Potion", 15, {"heal_ep": 60}, "A small vial of green potion that brings back endurance.", aliases=["stamina potion", "ep potion", "endurance potion", "ep stamina potion", "endurance potions"]),
    "potion of strength": _p("Potion of Strength", 30, {"buff_stat": "STR"}, "A thick orange potion that lends the drinker strength for a while.", aliases=["strength potion", "str potion"]),
    "potion of dexterity": _p("Potion of Dexterity", 30, {"buff_stat": "DEX"}, "A thin yellow potion that quickens the drinker's hands for a while.", aliases=["dexterity potion", "dex potion"]),
    "potion of constitution": _p("Potion of Constitution", 35, {"buff_stat": "CON"}, "A dark brown potion that toughens the drinker for a while.", aliases=["constitution potion", "con potion"]),
    "potion of intelligence": _p("Potion of Intelligence", 35, {"buff_stat": "INT"}, "A clear potion that sharpens the drinker's thoughts for a while.", aliases=["intelligence potion", "int potion"]),
    "potion of wisdom": _p("Potion of Wisdom", 35, {"buff_stat": "WIS"}, "A pale silver potion that calms and clears the mind for a while.", aliases=["wisdom potion", "wis potion"]),
    "potion of stamina": _p("Potion of Stamina", 25, {"buff_stat": "STA"}, "A cloudy grey potion that hardens the drinker's stamina for a while.", aliases=["sta potion"]),
    # Wands.
    "wand of spark": _wand("Wand of Spark", 60, 20, {"kind": "damage", "low": 4, "high": 9, "dtype": "lightning", "verb": "crackling spark"}, "A slim wand of ash tipped with a copper bead.", aliases=["spark wand", "spark"]),
    "wand of frostbite": _wand("Wand of Frostbite", 90, 20, {"kind": "damage", "low": 6, "high": 12, "dtype": "cold", "verb": "shard of frost"}, "A pale wand of birch, cold to the touch.", aliases=["frostbite wand", "frostbite", "frost wand"]),
    "wand of ember": _wand("Wand of Ember", 120, 20, {"kind": "damage", "low": 8, "high": 15, "dtype": "fire", "verb": "burning ember"}, "A dark wand of charred oak with a glowing tip.", aliases=["ember wand", "ember"]),
    "wand of mending": _wand("Wand of Mending", 100, 15, {"kind": "heal", "low": 15, "high": 30}, "A wand of willow wrapped in white linen.", aliases=["mending wand", "mending"]),
    "wand of light": _wand("Wand of Light", 40, 25, {"kind": "light"}, "A wand of pale hazel with a crystal at the tip.", aliases=["light wand"]),
    "wand of recall": _wand("Wand of Recall", 150, 5, {"kind": "recall"}, "A wand of blackthorn carved with a small doorway.", aliases=["recall wand", "blink wand", "wand of blink"]),
}

POTION_STOCK_QTY = 30
DEFAULT_STOCK_QTY = 10

SHOP_STOCK = {
    "sys_weaponsmith": [
        "wooden dagger", "iron knife", "iron dagger", "brass knuckles",
        "bronze long dagger", "bone shortsword",
        "bone longsword", "wooden club", "iron shortsword", "iron longsword", "iron bastard sword",
        "bronze two-handed sword", "iron warhammer", "small wooden shield", "large wooden shield",
        "red dragon shield", "coral blade", "glowing runesword",
    ],
    "sys_armorer": [
        "leather vest", "iron chain shirt", "small wooden shield", "large wooden shield",
        "red dragon shield", "enchanted leather vest", "coral breastplate",
    ],
    "sys_magicshop": [
        "glowing runesword", "coral blade", "enchanted leather vest", "wand of spark",
        "wand of light", "sp mana potion",
    ],
    "sys_wandshop": [
        "wand of spark", "wand of frostbite", "wand of ember", "wand of mending",
        "wand of light", "wand of recall",
    ],
    "sys_apothecary": [
        "moonleaf herbs", "empty vial", "flask of spring water",
        "hp healing potion", "sp mana potion", "ep stamina potion", "potion of strength",
        "potion of dexterity", "potion of constitution", "potion of intelligence",
        "potion of wisdom", "potion of stamina",
    ],
    "sys_eqtrader": ["leather strip", "leather vest", "iron shortsword", "small wooden shield"],
}


import sys as _sys
from world.masterwork_shop import install_masterwork as _install_masterwork

MASTERWORK_STOCK = _install_masterwork(_sys.modules[__name__])
for _sid, _names in MASTERWORK_STOCK.items():
    SHOP_STOCK[_sid].extend(_names)


def is_masterwork(name):
    spec = CATALOG.get(str(name).lower(), {})
    return bool((spec.get("extra") or {}).get("shop_level"))


def sync_masterwork(merchant):
    # Give existing merchants the new stock and updated catalog prices, once.
    sid = getattr(merchant.db, "system_id", None)
    if sid not in MASTERWORK_STOCK or merchant.db.masterwork_version == 1:
        return
    sells = [[e[0], e[1]] + list(e[2:]) for e in list(merchant.db.sells or [])]
    have = {e[0] for e in sells}
    for e in sells:
        if e[0] == "coral breastplate" and int(e[1]) == 108:
            e[1] = int(CATALOG["coral breastplate"]["price"])
    for name in MASTERWORK_STOCK[sid]:
        if name not in have:
            sells.append([name, int(CATALOG[name]["price"])])
    merchant.db.sells = sells
    merchant.db.masterwork_version = 1


def register_goods():
    """Add the shop catalog to world.evennia_systems.GOODS (idempotent)."""
    from world import evennia_systems as sysmod

    for name, spec in CATALOG.items():
        if name not in sysmod.GOODS:
            sysmod.GOODS[name] = spec
    try:
        from world import jeweler

        jeweler.register_goods()
    except Exception:
        pass
    from world import island_shops

    island_shops.register_exclusive_goods()
    return len(CATALOG)


def purse(char):
    """Gold the character carries. Old silver in the purse counts as gold."""
    from world import evennia_systems as sysmod

    gold = int(getattr(char.db, "gold", 0) or 0)
    silver = int(sysmod.silver(char) or 0)
    return gold + silver


def add_purse(char, amount):
    """Add (or with a negative amount, spend) gold. Keeps one gold purse."""
    from world import evennia_systems as sysmod

    sysmod.silver(char)
    total = max(0, purse(char) + int(amount))
    char.db.silver = total
    if int(getattr(char.db, "gold", 0) or 0):
        char.db.gold = 0
    return total


def gold_text(amount):
    amount = int(amount)
    return "%s gold" % format(amount, ",")


def charisma_of(char):
    try:
        from world import stat_engine

        return int(stat_engine.stats_of(char).get("CHA", 10))
    except Exception:
        return 10


def reputation_of(char):
    raw = getattr(char.db, "reputation", None)
    rep = 0
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        rep += int(raw)
    try:
        rep += int(getattr(char.db, "civic_reputation", 0) or 0)
    except Exception:
        pass
    return max(-100, min(100, rep))


def is_traveler(char):
    return getattr(char.db, "freestanding_guild", None) == TRAVELERS


def haggle_pct(char):
    bonus = 0
    try:
        from world import jeweler

        bonus = int(jeweler.jewelry_bonuses(char).get("haggle", 0) or 0)
    except Exception:
        bonus = 0
    try:
        m = char.db.mastery
        if m is None:
            return max(0, min(HAGGLE_MAX, bonus))
        return max(0, min(HAGGLE_MAX, int(m.get("haggle", 0) or 0) + bonus))
    except Exception:
        return max(0, min(HAGGLE_MAX, bonus))


def price_shift(char):
    """Fraction in [-0.25, 0.25]. Positive means better prices for the player."""
    cha = (charisma_of(char) - 10) * 0.01
    rep = reputation_of(char) * 0.0005
    hag = haggle_pct(char) * 0.001
    return max(-MAX_BUY_DISCOUNT, min(MAX_SELL_BONUS, cha + rep + hag))


def buy_price(char, base):
    base = int(base)
    if base <= 0:
        return base
    # At least 2 gold, so a shop always pays less than it charges.
    return max(2, int(round(base * (1.0 - price_shift(char)))))


def sell_price(char, base):
    """Gold a shop pays for an item with base value ``base``."""
    base = int(base)
    if base <= 0:
        return 1
    paid = int(round(base * SELL_RATIO * (1.0 + price_shift(char))))
    ceiling = max(1, int(base * (1.0 - MAX_BUY_DISCOUNT)) - 1)
    return max(1, min(paid, ceiling))



# ---------------------------------------------------------------------------
# Dynamic Merchant Stock Saturation (Sebastian, 30 Dec 2026)
# ---------------------------------------------------------------------------
# Buyback prices drop dynamically as a merchant accumulates copies of the same
# item (and mildly when their shelves fill with the same category), so farmers
# cannot dump unlimited identical drops at full value to one merchant.

SATURATION_ITEM_CURVE = (1.00, 0.85, 0.70, 0.55, 0.42, 0.30, 0.25)
SATURATION_FLOOR = 0.25
SATURATION_CATEGORY_THRESHOLD = 4
SATURATION_CATEGORY_STEP = 0.03
SATURATION_CATEGORY_FLOOR = 0.75
SATURATION_DECAY_SECONDS = 900  # 1 unit of buyback stock clears every 15 minutes


def item_saturation_key(item):
    """Normalized key used to count identical items held by a merchant."""
    if isinstance(item, str):
        return item.strip().lower()
    return str(getattr(item, "key", "") or "").strip().lower()


def item_category(item):
    """Normalized item category for mild category saturation."""
    if isinstance(item, dict):
        attrs = item.get("attrs") or {}
        raw = item.get("category") or attrs.get("category") or attrs.get("item_type") or ""
        slot = attrs.get("slot") or ""
    else:
        raw = (
            item.attributes.get("category")
            or item.attributes.get("item_type")
            or ""
        )
        slot = item.attributes.get("slot") or ""
    cat = str(raw).strip().lower()
    slot_s = str(slot).strip().lower()
    if cat in ("weapon", "weapons"):
        return "weapon"
    if cat in ("armor", "armour", "shield"):
        return "armor"
    if cat in ("valuable", "valuables", "jewelry", "jewellery", "treasure", "gem"):
        return "valuable"
    if slot_s in ("weapon", "mainhand", "twohand"):
        return "weapon"
    if slot_s in ("torso", "chest", "head", "helm", "legs", "feet", "hands", "arms", "cloak", "shield", "offhand", "body", "wrists"):
        return "armor"
    if slot_s in ("finger", "neck", "amulet", "ring"):
        return "valuable"
    return "general"


def decay_merchant_stock(merchant, now=None, force_reset=False):
    """Gradually decay merchant buyback stock over time, or clear it on reset."""
    if merchant is None:
        return []
    stock = [dict(x) for x in (merchant.db.buyback_stock or [])]
    if not stock:
        return []
    if force_reset:
        merchant.db.buyback_stock = []
        return []
    ts = float(time.time() if now is None else now)
    changed = False
    kept = []
    for entry in stock:
        qty = int(entry.get("qty", 0) or 0)
        if qty <= 0:
            changed = True
            continue
        updated = entry.get("updated_at")
        if updated is None:
            entry["updated_at"] = ts
            changed = True
            kept.append(entry)
            continue
        elapsed = ts - float(updated)
        if elapsed >= SATURATION_DECAY_SECONDS:
            decayed = int(elapsed // SATURATION_DECAY_SECONDS)
            new_qty = qty - decayed
            changed = True
            if new_qty > 0:
                entry["qty"] = new_qty
                entry["updated_at"] = float(updated) + decayed * SATURATION_DECAY_SECONDS
                kept.append(entry)
        else:
            kept.append(entry)
    if changed:
        merchant.db.buyback_stock = kept
    return kept


def merchant_stock_counts(merchant, item, now=None):
    """Return (same_item_qty, same_category_other_qty) currently in merchant buyback stock."""
    if merchant is None:
        return 0, 0
    stock = decay_merchant_stock(merchant, now=now)
    target_key = item_saturation_key(item)
    target_cat = item_category(item)
    same_item = 0
    other_cat = 0
    for entry in stock:
        qty = int(entry.get("qty", 0) or 0)
        if qty <= 0:
            continue
        ekey = str(entry.get("key", "")).strip().lower()
        ecat = item_category(entry)
        if ekey == target_key:
            same_item += qty
        elif ecat == target_cat:
            other_cat += qty
    return same_item, other_cat


def saturation_multiplier(same_item_qty, same_category_other_qty=0):
    """Return price multiplier in [SATURATION_FLOOR, 1.0] for merchant stock saturation."""
    idx = max(0, int(same_item_qty))
    if idx < len(SATURATION_ITEM_CURVE):
        item_mult = SATURATION_ITEM_CURVE[idx]
    else:
        item_mult = SATURATION_ITEM_CURVE[-1]
    cat_excess = max(0, int(same_category_other_qty) - SATURATION_CATEGORY_THRESHOLD)
    cat_mult = max(SATURATION_CATEGORY_FLOOR, 1.0 - cat_excess * SATURATION_CATEGORY_STEP)
    return max(SATURATION_FLOOR, min(1.0, item_mult * cat_mult))


def saturation_remark(merchant, item, price, same_item_qty, mult, category="general"):
    """Plain-text merchant flavor line when stock saturation reduces an offer."""
    if mult >= 0.999:
        return ""
    gp = format(int(price), ",")
    mname = getattr(merchant, "key", "The merchant") if merchant is not None else "The merchant"
    if same_item_qty >= 4:
        return '%s says, "My racks are overflowing with those. Best I can offer is %s gold, or try another merchant."' % (mname, gp)
    if same_item_qty >= 2:
        return '%s says, "I\'ve already got a rack full of those, best I can offer is %s gold."' % (mname, gp)
    if same_item_qty == 1:
        return '%s says, "I already have one of those in stock, so I can offer %s gold."' % (mname, gp)
    return '%s says, "I\'m heavy on %s stock right now, so %s gold is the best I can offer."' % (mname, category, gp)


def appraise_sell_offer(merchant, item, char=None, base_buyback=None, now=None):
    """Compute a merchant's saturation-adjusted sell offer and flavor remark."""
    if base_buyback is None:
        raw_base = base_value(item)
        if char is not None:
            base_buyback = sell_price(char, raw_base)
        else:
            base_buyback = max(1, int(round(raw_base * SELL_RATIO)))
    base_buyback = max(1, int(base_buyback))
    cat = item_category(item)
    if merchant is None or getattr(merchant.db, "no_saturation", False):
        return {
            "price": base_buyback,
            "base_buyback": base_buyback,
            "multiplier": 1.0,
            "same_item_qty": 0,
            "category": cat,
            "category_other_qty": 0,
            "remark": "",
        }
    same_qty, other_cat_qty = merchant_stock_counts(merchant, item, now=now)
    mult = saturation_multiplier(same_qty, other_cat_qty)
    adjusted = max(1, int(round(base_buyback * mult)))
    if char is not None:
        try:
            from world import town_reputation

            factor = town_reputation.price_factor(char, merchant, selling=True)
            if factor != 1.0:
                adjusted = max(1, int(round(adjusted * factor)))
        except Exception:
            pass
    remark = saturation_remark(merchant, item, adjusted, same_qty, mult, category=cat)
    return {
        "price": adjusted,
        "base_buyback": base_buyback,
        "multiplier": mult,
        "same_item_qty": same_qty,
        "category": cat,
        "category_other_qty": other_cat_qty,
        "remark": remark,
    }


def calculate_sell_price(merchant, item, base_buyback=None, char=None, now=None):
    """Return the gold a merchant pays for item after dynamic stock saturation."""
    return appraise_sell_offer(
        merchant, item, char=char, base_buyback=base_buyback, now=now
    )["price"]


def maybe_passive_haggle(char, rng=None):
    """Occasional passive Haggle gain on a shop trade, up to the 50% passive cap."""
    if not is_traveler(char):
        return False
    cur = haggle_pct(char)
    if cur >= HAGGLE_PASSIVE_CAP:
        return False
    gen = rng or random
    if gen.random() >= 0.20:
        return False
    m = dict(char.db.mastery or {})
    m["haggle"] = cur + 1
    char.db.mastery = m
    char.msg("|gYour Haggle skill improves to %d%%.|n" % (cur + 1))
    return True


def _truthy(obj, name):
    try:
        return bool(obj.attributes.get(name))
    except Exception:
        return False


def is_boss_drop(item):
    for flag in ("is_boss_drop", "boss_only", "boss_drop", "unique", "artifact", "is_artifact"):
        if _truthy(item, flag):
            return True
    for field in ("tier", "rarity", "item_class", "tier_group"):
        val = item.attributes.get(field)
        if isinstance(val, str) and val.strip().lower() in ("artifact", "unique", "legendary"):
            return True
    return False


def is_magic_item(item):
    if isinstance(item, str):
        spec = CATALOG.get(item.lower())
        return bool(spec and spec.get("magic"))
    for flag in ("magic", "is_magic", "enchanted", "rare", "magic_bonus"):
        if _truthy(item, flag):
            return True
    if _truthy(item, "glow") or _truthy(item, "is_wand"):
        return True
    good = item.attributes.get("shop_good")
    if good and CATALOG.get(str(good), {}).get("magic"):
        return True
    return False


def can_randomly_stock(name_or_item):
    """Standard magic items may be stocked. Boss unique or artifact drops may not."""
    if isinstance(name_or_item, str):
        low = name_or_item.lower()
        return not any(w in low for w in ("artifact", "boss"))
    return not is_boss_drop(name_or_item)


def base_value(item):
    """Base gold value of an item (before Charisma, Reputation and Haggle)."""
    if item.attributes.get("dropped_healing_potion"):
        return 5
    good = item.attributes.get("shop_good")
    if good and str(good) in CATALOG:
        return int(CATALOG[str(good)]["price"])
    stored = item.attributes.get("shop_base_price")
    if stored:
        return max(1, int(stored))
    val = item.attributes.get("value")
    if val:
        return max(1, int(val))
    vs = item.attributes.get("value_silver")
    if vs:
        return max(1, int(vs) // 10)
    cat = item.db.category
    if cat == "weapon":
        return 30
    if cat == "armor":
        return 25
    if item.db.consumable_type in ("potion", "balm"):
        return 10
    return 4


# Catalog stock slowly refills: one unit per item every STOCK_RESTOCK_SECONDS.
STOCK_RESTOCK_SECONDS = 600


def _default_qty(name):
    spec = CATALOG.get(name, {})
    return POTION_STOCK_QTY if spec.get("extra", {}).get("shop_potion") else DEFAULT_STOCK_QTY


def _qty_map(merchant):
    """Current catalog stock, after gradual restock toward the default quantity."""
    q = merchant.db.shop_qty
    qty = dict(q) if q else {}
    if not qty:
        return qty
    now = time.time()
    last = merchant.db.shop_qty_restock_at
    if last is None:
        merchant.db.shop_qty_restock_at = now
        return qty
    steps = int((now - float(last)) // STOCK_RESTOCK_SECONDS)
    if steps <= 0:
        return qty
    changed = False
    for name, have in list(qty.items()):
        target = _default_qty(name)
        have = int(have)
        if have < target:
            # Masterwork consumables refill faster so players can use them regularly.
            rate = 5 if is_masterwork(name) and target == POTION_STOCK_QTY else 1
            qty[name] = min(target, have + steps * rate)
            changed = True
    merchant.db.shop_qty = qty
    merchant.db.shop_qty_restock_at = float(last) + steps * STOCK_RESTOCK_SECONDS
    return qty


def stock_rows(merchant, buyer=None):
    """Rows for list: dicts with name, label, base, price, qty, magic, buyback."""
    register_goods()
    sync_masterwork(merchant)
    from world import evennia_systems as sysmod

    mood_mult = 1.0
    unlock = False
    try:
        from world import npc_loyalty

        _mood, mood_mult, _greet, unlock = npc_loyalty.mood_for(merchant)
    except Exception:
        mood_mult = 1.0
    try:
        from world import ruler_ascendancy as ASC

        mood_mult *= float(ASC.shop_price_multiplier())
    except Exception:
        pass
    try:
        from world import barbarian_raids as RAID

        mood_mult *= float(RAID.price_multiplier(merchant))
    except Exception:
        pass
    qty = _qty_map(merchant)
    rows = []
    seen = set()
    for entry in list(merchant.db.sells or []):
        name, price = entry[0], entry[1]
        if name in seen or name not in sysmod.GOODS:
            continue
        seen.add(name)
        base = max(1, int(round(int(price) * mood_mult)))
        spec = CATALOG.get(name, {})
        default_qty = _default_qty(name)
        rows.append({
            "name": name, "label": sysmod.GOODS[name]["key"], "base": base,
            "list_base": max(1, int(price)),
            "qty": int(qty.get(name, default_qty)),
            "magic": bool(spec.get("magic")),
            "buyback": False,
        })
    if unlock:
        try:
            from world import npc_loyalty

            for name, price in (npc_loyalty.loyalty_spec(merchant).get("secret_sells") or []):
                if name in seen or name not in sysmod.GOODS:
                    continue
                seen.add(name)
                rows.append({"name": name, "label": sysmod.GOODS[name]["key"],
                             "base": max(1, int(round(int(price) * mood_mult))),
                             "qty": int(qty.get(name, DEFAULT_STOCK_QTY)),
                             "list_base": max(1, int(price)),
                             "magic": is_magic_item(name), "buyback": False, "secret": True})
        except Exception:
            pass
    for idx, bb in enumerate(list(merchant.db.buyback_stock or [])):
        if int(bb.get("qty", 0)) <= 0:
            continue
        rows.append({
            "name": bb["key"], "label": bb["key"], "base": int(bb["base"]),
            "qty": int(bb["qty"]), "magic": bool(bb.get("magic")),
            "buyback": True, "bb_index": idx, "paid": int(bb.get("paid", 0) or 0),
        })
    from world import island_shops

    own = merchant.attributes.get("hidden_shop")
    allowed = []
    for row in rows:
        owner = island_shops.exclusive_owner(row["name"])
        if owner and owner != own:
            continue
        allowed.append(row)
    rows = allowed
    for row in rows:
        row["price"] = buy_price(buyer, row["base"]) if buyer is not None else row["base"]
        row["price"] = max(int(row["price"]), no_arbitrage_floor(row))
        if buyer is not None:
            try:
                from world import town_reputation

                factor = town_reputation.price_factor(buyer, merchant, selling=False)
                if factor != 1.0:
                    row["price"] = max(int(row["price"]), int(round(int(row["price"]) * factor)))
            except Exception:
                pass
    return rows


def max_shop_payout(base):
    """Most gold any shop can pay for an item with this base value (best Charisma, Reputation, Haggle)."""
    base = int(base)
    if base <= 0:
        return 1
    paid = int(round(base * SELL_RATIO * (1.0 + MAX_SELL_BONUS)))
    ceiling = max(1, int(base * (1.0 - MAX_BUY_DISCOUNT)) - 1)
    return max(1, min(paid, ceiling))


def no_arbitrage_floor(row):
    """Lowest buy price that cannot be turned into profit by selling the item back.

    During Absolute Chaos, shop prices can fall to 55% of base, and a buyer with
    the best Charisma, Reputation and Haggle then paid less than a shop pays
    for the same item. Loyalty discounts (80%) stay untouched.
    """
    if row.get("buyback"):
        # Never let a sold item be bought back for less than the shop paid for it.
        return int(row.get("paid", 0) or 0) + 1
    base = int(row.get("list_base", row.get("base", 1)) or 1)
    return max_shop_payout(base) + 1


def _fit_name(name, width):
    if len(name) <= width:
        return name
    return name[: max(1, width - 1)] + "."


def compact_price(price):
    price = int(price)
    text = format(price, ",")
    if len(text) <= 6:
        return text
    if price >= 10000000:
        return "%.0fM" % (price / 1000000.0)
    if price >= 1000000:
        return "%.2fM" % (price / 1000000.0)
    return "%dk" % (price // 1000)


def format_list(rows, width=LIST_WIDTH, masterwork=None):
    """Mobile shop list. Every line is at most ``width`` visible characters."""
    lines = [" # %-*s %6s %3s" % (NAME_WIDTH, "Name", "Gold", "Qty")]
    shown = 0
    for i, row in enumerate(rows, 1):
        if masterwork is not None:
            mw = (not row.get("buyback")) and is_masterwork(row["name"])
            if bool(masterwork) != mw:
                continue
        shown += 1
        label = _fit_name(str(row["label"]), NAME_WIDTH)
        price = compact_price(row["price"])
        qty = int(row["qty"])
        qty_text = "x%d" % qty if qty < 100 else "99+"
        line = "%2d %-*s %6s %3s" % (i, NAME_WIDTH, label, price, qty_text)
        if row.get("magic") and label:
            line = line.replace(label, "%s%s|n" % (MAGIC_COLOR, label), 1)
        lines.append(line)
    if not shown:
        lines.append(" Nothing today.")
    return lines


def visible_len(text):
    return len(strip_ansi(text))


def find_row(rows, text):
    text = (text or "").strip().lower()
    if not text:
        return None
    if text.isdigit():
        n = int(text)
        return rows[n - 1] if 1 <= n <= len(rows) else None
    from world import evennia_systems as sysmod

    for row in rows:
        if row["label"].lower() == text or row["name"].lower() == text:
            return row
    hits = []
    for row in rows:
        aliases = [row["label"].lower(), row["name"].lower()]
        aliases += [a.lower() for a in sysmod.GOODS.get(row["name"], {}).get("aliases", [])]
        if any(a == text or a.startswith(text) for a in aliases) or text in row["label"].lower():
            hits.append(row)
    return hits[0] if hits else None


_SNAPSHOT_SKIP = {"kept", "worn_slot", "wielded"}


def snapshot_item(item):
    attrs = {}
    for attr in item.attributes.all():
        key = attr.key
        if key in _SNAPSHOT_SKIP:
            continue
        val = attr.value
        if isinstance(val, (str, int, float, bool)) or val is None:
            attrs[key] = val
        elif isinstance(val, (list, tuple)):
            attrs[key] = [v for v in val if isinstance(v, (str, int, float, bool))]
        elif isinstance(val, dict):
            attrs[key] = {k: v for k, v in val.items() if isinstance(v, (str, int, float, bool))}
    return {
        "key": item.key,
        "typeclass": item.db_typeclass_path or "typeclasses.items.GameItem",
        "aliases": list(item.aliases.all()),
        "attrs": attrs,
        "base": base_value(item),
        "category": item_category(item),
        "magic": is_magic_item(item),
        "qty": 1,
        "updated_at": time.time(),
        "paid": int(getattr(item, "_holm_paid_gold", 0) or 0),
    }


def add_buyback(merchant, item):
    stock = decay_merchant_stock(merchant)
    snap = snapshot_item(item)
    for entry in stock:
        if entry["key"] == snap["key"] and int(entry["base"]) == int(snap["base"]):
            entry["qty"] = int(entry.get("qty", 0)) + 1
            entry["paid"] = max(int(entry.get("paid", 0) or 0), int(snap.get("paid", 0) or 0))
            entry["updated_at"] = snap["updated_at"]
            entry["category"] = entry.get("category") or snap["category"]
            merchant.db.buyback_stock = stock
            return entry
    stock.append(snap)
    merchant.db.buyback_stock = stock
    return snap


def spawn_row(merchant, row, location):
    """Create the bought item in ``location`` and reduce stock."""
    from evennia.utils.create import create_object
    from world import evennia_systems as sysmod

    if row.get("buyback"):
        stock = [dict(x) for x in (merchant.db.buyback_stock or [])]
        entry = stock[row["bb_index"]]
        tc = entry.get("typeclass") or "typeclasses.items.GameItem"
        if not str(tc).startswith("typeclasses."):
            tc = "typeclasses.items.GameItem"
        obj = create_object(tc, key=entry["key"], location=location)
        for k, v in dict(entry.get("attrs") or {}).items():
            obj.attributes.add(k, v)
        for a in entry.get("aliases") or []:
            obj.aliases.add(a)
        obj.db.kept = False
        obj.db.worn_slot = None
        obj.db.wielded = False
        entry["qty"] = int(entry.get("qty", 1)) - 1
        merchant.db.buyback_stock = [e for e in stock if int(e.get("qty", 0)) > 0]
        return obj
    obj = sysmod.spawn_good(row["name"], location)
    spec = CATALOG.get(row["name"])
    if spec:
        obj.db.shop_base_price = int(spec["price"])
        if spec.get("magic"):
            obj.db.magic = True
    qty = _qty_map(merchant)
    qty[row["name"]] = max(0, int(row["qty"]) - 1)
    merchant.db.shop_qty = qty
    if merchant.db.shop_qty_restock_at is None:
        merchant.db.shop_qty_restock_at = time.time()
    return obj


def sellable_reason(item):
    """None if the item can be sold with sell all, else why not."""
    from typeclasses.items import is_game_item

    if getattr(item, "db_typeclass_path", "") == "typeclasses.gifts.BoundGiftTicket":
        return "bound"
    if not is_game_item(item):
        return "not goods"
    if getattr(item, "destination", None) is not None:
        return "not goods"
    if getattr(item, "is_equipped", False):
        return "equipped"
    if getattr(item, "is_kept", False):
        return "kept"
    if item.contents:
        return "not empty"
    return None


# ---------------------------------------------------------------------------
# World setup: shop stock, new shopkeepers, Toy Store becomes Wand Shop
# ---------------------------------------------------------------------------

WAND_SHOP_TITLE = "Valenholm Wand Shop"
WAND_SHOP_DESC = (
    "Tall racks of slender wands line the walls of this narrow shop, each one resting on "
    "a velvet peg beneath a small brass label. Glass cases hold wands of ash, birch and "
    "blackthorn, and a faint crackle of stored magic hangs in the air. Behind the counter "
    "the wand seller polishes a wand that clearly does not need polishing."
)

NEW_SHOPKEEPERS = [
    {
        "id": "sys_armorer", "room": "landmark_ar", "key": "The Armorer of Valenholm",
        "aliases": ["armorer", "armourer"],
        "desc": "The armorer of Valenholm is a stocky figure in a leather apron hung with buckles and spare rings of mail. A measuring cord loops around one wrist, ready for the next customer.",
    },
    {
        "id": "sys_magicshop", "room": "landmark_ms", "key": "The Magic Shop Proprietor",
        "aliases": ["proprietor", "magic shop keeper", "magician"],
        "desc": "The proprietor of the Valenholm Magic Shop wears midnight blue robes and watches the shelves of enchanted curiosities with quiet pride. A faint shimmer clings to the fingertips.",
    },
    {
        "id": "sys_wandshop", "room": "landmark_toy", "key": "Perrin the Wand Seller",
        "aliases": ["perrin", "wand seller", "wand seller perrin", "seller"],
        "desc": "Perrin the Wand Seller is a thin, patient person with ink on the fingers and a wand tucked behind one ear. Perrin has sold wands to heroes, fools and several heroes who were also fools, and expects no surprises from you.",
    },
]


def _room(rid):
    from evennia.utils.search import search_object_by_tag

    found = search_object_by_tag(key=rid, category="illium_id")
    return found[0] if found else None


def setup_shops():
    """Stock the shops, add the Armorer, Magic Shop and Wand Shop keepers. Idempotent."""
    from evennia.utils.create import create_object
    from evennia.utils.search import search_object_by_tag

    register_goods()
    # Toy Store becomes the Wand Shop.
    toy = _room("landmark_toy")
    if toy is not None:
        toy.key = WAND_SHOP_TITLE
        toy.db.desc = WAND_SHOP_DESC

    for spec in NEW_SHOPKEEPERS:
        room = _room(spec["room"])
        if room is None:
            continue
        found = search_object_by_tag(key=spec["id"], category="systems_id")
        obj = found[0] if found else None
        if obj is None:
            obj = create_object("typeclasses.cityfolk.CityNPC", key=spec["key"], location=room)
            obj.tags.add(spec["id"], category="systems_id")
        obj.key = spec["key"]
        if obj.location != room:
            obj.location = room
        obj.db.desc = spec["desc"]
        obj.aliases.clear()
        for a in spec["aliases"]:
            obj.aliases.add(a)
        obj.db.gear = []
        obj.db.condition = "It looks calm and attentive."
        obj.db.illium_npc = True
        obj.db.system_role = "merchant"
        obj.db.system_id = spec["id"]
        obj.db.buys = True
        obj.locks.add("get:false()")
        obj.locks.add("puppet:false()")

    # Restock base goods for the shops we overhauled.
    from world import evennia_systems as sysmod

    for sid, names in SHOP_STOCK.items():
        found = search_object_by_tag(key=sid, category="systems_id")
        if not found:
            continue
        merchant = found[0]
        old = {entry[0]: entry[1] for entry in (merchant.db.sells or [])}
        sells = []
        for name in names:
            if name in CATALOG:
                sells.append([name, int(CATALOG[name]["price"])])
            elif name in old:
                sells.append([name, int(old[name])])
            elif name in sysmod.GOODS:
                sells.append([name, int(sysmod.GOODS[name].get("value", 1))])
        # keep any other goods the merchant already had that are not in our list
        for name, price in old.items():
            if name not in names and name not in CATALOG:
                sells.append([name, price])
        merchant.db.sells = sells
        merchant.db.buys = True
    try:
        from world import jeweler

        jeweler.setup_jeweler()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    return True
