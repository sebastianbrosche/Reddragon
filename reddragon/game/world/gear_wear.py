"""
HOLM gear wear and smith repair (Sebastian, 31 Dec 2026).

After hundreds of fights, armor and weapons wear down. The smith or armorer
repairs them for gold.

  - Every armor piece and weapon carries a condition from 100 (pristine)
    down to 0 (broken). Stored in the Attribute gear_condition.
  - Wear comes from combat rounds: a wielded weapon wears from hits dealt,
    worn armor wears from hits taken. Tuned so gear drops from pristine to
    scuffed after roughly 250 to 300 fights.
  - Condition words: pristine, scuffed, worn, battered, falling apart, broken.
    Stat penalties start at battered. Broken gear gives no stats but is never
    destroyed.
  - One colored warning the first time an item drops into a lower tier.
  - Repair at smith and armorer NPCs: repair <item>, repair all,
    repair estimate. Price scales with item value and damage.

Evennia first: Attributes hold the condition, and the combat, look and eq
hooks are installed at runtime from the command set (same pattern as
world.session_summary.install_hooks).
Mist Mages wear no equipment, so they are unaffected.
"""

import math
import random

MAX_CONDITION = 100.0

# Wear per 3 second combat round.
# Each wielded weapon and each worn armor piece wears about 0.010 per
# round, so a full set wears at the same pace as a single piece.
WEAPON_WEAR_PER_ROUND = 0.010
ARMOR_WEAR_PER_PIECE = 0.010
WEAR_JITTER = (0.8, 1.2)

# (minimum condition, word). Checked from the top.
TIERS = (
    (90.0, "pristine"),
    (75.0, "scuffed"),
    (50.0, "worn"),
    (25.0, "battered"),
    (0.0001, "falling apart"),
    (0.0, "broken"),
)
TIER_ORDER = [word for _, word in TIERS]

# Stat share kept at each tier. Penalties only at low condition.
TIER_STAT_MULT = {
    "pristine": 1.0,
    "scuffed": 1.0,
    "worn": 1.0,
    "battered": 0.85,
    "falling apart": 0.5,
    "broken": 0.0,
}

CONDITION_SENTENCES = {
    "pristine": "It is in pristine condition.",
    "scuffed": "It is scuffed from use, but still sound.",
    "worn": "It is worn, with dents and frayed straps.",
    "battered": "It is battered. It no longer protects as well as it should.",
    "falling apart": "It is falling apart. A smith should see it soon.",
    "broken": "It is broken. It gives no protection or bonus until a smith repairs it.",
}

TIER_WARNINGS = {
    "scuffed": "%s is starting to look scuffed.",
    "worn": "%s is getting worn. A smith can fix that.",
    "battered": "%s is battered and works less well now.",
    "falling apart": "%s is falling apart. Visit a smith soon.",
    "broken": "%s is broken and gives no bonus until repaired.",
}

# Smiths and armorers who repair gear, by NPC tag.
REPAIRER_TAGS = (
    "sys_blacksmith",       # Forgemaster Torin, Valenholm Blacksmith (Valenholm)
    "sys_weaponsmith",      # The Weaponsmith of Valenholm
    "sys_armorer",          # The Armorer of Valenholm
    "sys_misty_armorer",    # Brannock the Dockside Armorer, Misty Islands
    "exiled_smith_darek",   # Exiled Smith Darek, Blackspire
)

# Repair price: share of item value for a full repair from broken, times damage.
REPAIR_FULL_SHARE = 0.50
REPAIR_MIN_COST = 1

SMITH_REMARKS = (
    "The smith turns it over twice. 'It has seen things. Mostly other things hitting it.'",
    "'Hold still,' says the smith. The hammer does not hold still.",
    "The smith sighs like a man who has sighed at better armor.",
    "'You again. And it again.' The smith reaches for the tongs.",
    "Sparks jump. The smith ignores them out of long habit.",
    "'This was fine once,' the smith says. 'So was I.'",
    "The smith taps it, listens, and taps it again, disappointed both times.",
    "'Bring it back when it breaks. You will.'",
    "The smith hums a tune with no clear beginning and no plans for an ending.",
    "'Gold first,' says the smith. 'Sentiment later. Preferably never.'",
    "The anvil rings. Somewhere a dog decides to be elsewhere.",
    "'I have fixed worse,' says the smith. 'Not often. But I have.'",
    "The smith squints at the damage as if it owes money.",
    "'Whoever made this did their best. Their best was a Tuesday.'",
    "The smith oils it, hammers it, and looks at you as if you did this on purpose.",
    "'Adventurers,' says the smith. 'Always surprised that armor is not forever.'",
    "A dent pops out with a small, embarrassed sound.",
    "'Next time, try not being hit,' the smith suggests, without hope.",
    "The smith wipes both hands on an apron that gave up years ago.",
    "'It will hold,' says the smith. 'Until it does not. Then come back.'",
    "The quench trough hisses. The smith nods as if it said something wise.",
    "'Good steel,' the smith admits. 'Shame about the owner.'",
    "The smith counts your gold twice, then counts it again for pleasure.",
    "'Repaired,' says the smith. 'Try to look surprised.'",
)


# ---------------------------------------------------------------- condition
def _db(item):
    return getattr(item, "db", None)


def is_gear(item):
    """True for armor and weapons that can wear down."""
    db = _db(item)
    if db is None:
        return False
    if getattr(db, "consumable_type", None) or getattr(db, "is_wand", False):
        return False
    cat = str(getattr(db, "category", "") or "").lower()
    if cat in ("weapon", "armor", "armour"):
        return True
    if getattr(db, "weapon_type", None):
        return True
    slot = getattr(db, "slot", None)
    if slot and cat not in ("general", "consumable", "food", "quest"):
        return True
    return False


def get_condition(item):
    db = _db(item)
    val = getattr(db, "gear_condition", None) if db is not None else None
    if val is None:
        return MAX_CONDITION
    try:
        return max(0.0, min(MAX_CONDITION, float(val)))
    except (TypeError, ValueError):
        return MAX_CONDITION


def set_condition(item, value):
    item.db.gear_condition = max(0.0, min(MAX_CONDITION, float(value)))


def tier_of(item_or_value):
    val = item_or_value if isinstance(item_or_value, (int, float)) else get_condition(item_or_value)
    for minimum, word in TIERS:
        if val >= minimum:
            return word
    return "broken"


def stat_multiplier(item):
    """Share of the item's stats that still apply at its condition."""
    if not is_gear(item):
        return 1.0
    return TIER_STAT_MULT.get(tier_of(item), 1.0)


def condition_sentence(item):
    return CONDITION_SENTENCES.get(tier_of(item), CONDITION_SENTENCES["pristine"])


def _tier_index(word):
    try:
        return TIER_ORDER.index(word)
    except ValueError:
        return 0


def _warn_if_dropped(item, owner, before_word):
    after = tier_of(item)
    if _tier_index(after) <= _tier_index(before_word):
        return None
    warned = getattr(item.db, "gear_warned_tier", None) or "pristine"
    if _tier_index(after) <= _tier_index(warned):
        return None
    item.db.gear_warned_tier = after
    text = "|y" + (TIER_WARNINGS.get(after, "%s has worn down.") % item.key) + "|n"
    if owner is not None:
        try:
            owner.msg(text)
        except Exception:
            pass
    return text


def apply_wear(item, amount, owner=None):
    """Lower an item's condition. Returns the warning text if a tier dropped."""
    if amount <= 0 or not is_gear(item):
        return None
    before = tier_of(item)
    set_condition(item, get_condition(item) - float(amount))
    return _warn_if_dropped(item, owner, before)


def _mist_mage(char):
    try:
        from world import extreme_classes

        return bool(extreme_classes.gear_bonuses_blocked(char))
    except Exception:
        return False


def equipped_gear(char):
    """Return (wielded weapons, worn armor) on the character."""
    weapons, armor = [], []
    try:
        contents = list(char.contents)
    except Exception:
        return weapons, armor
    for obj in contents:
        db = _db(obj)
        if db is None or not is_gear(obj):
            continue
        if getattr(db, "wielded", False):
            weapons.append(obj)
        elif getattr(db, "worn_slot", None):
            armor.append(obj)
    return weapons, armor


def wear_combat_round(char, rng=None):
    """Apply one combat round of wear to wielded weapons and worn armor."""
    if char is None or getattr(getattr(char, "db", None), "is_monster", False):
        return []
    if _mist_mage(char):
        return []
    rng = rng or random
    warnings = []
    weapons, armor = equipped_gear(char)
    for w in weapons:
        amt = WEAPON_WEAR_PER_ROUND * rng.uniform(*WEAR_JITTER)
        msg = apply_wear(w, amt, owner=char)
        if msg:
            warnings.append(msg)
    if armor:
        for a in armor:
            amt = ARMOR_WEAR_PER_PIECE * rng.uniform(*WEAR_JITTER)
            msg = apply_wear(a, amt, owner=char)
            if msg:
                warnings.append(msg)
    return warnings


# ---------------------------------------------------------------- repair
def is_repairer(obj):
    if obj is None:
        return False
    try:
        tags = [str(t) for t in obj.tags.all()]
    except Exception:
        tags = []
    if any(t in REPAIRER_TAGS for t in tags):
        return True
    return bool(getattr(getattr(obj, "db", None), "gear_repairer", False))


def repairer_in_room(char):
    room = getattr(char, "location", None)
    if room is None:
        return None
    for obj in room.contents:
        if obj is char:
            continue
        if is_repairer(obj):
            return obj
    return None


def item_value(item):
    try:
        from world import shop_economy

        return max(1, int(shop_economy.base_value(item)))
    except Exception:
        cat = str(getattr(item.db, "category", "") or "")
        return 30 if cat == "weapon" else 25


def repair_cost(item, owner=None):
    """Gold to restore the item to pristine. Scales with value, damage and smith labour."""
    missing = (MAX_CONDITION - get_condition(item)) / MAX_CONDITION
    if missing <= 0.0005:
        return 0
    value = item_value(item)
    cost = value * REPAIR_FULL_SHARE * missing
    if owner is not None:
        from world.economy_balance import curve
        cost += curve("repair", owner.db.level or 1) * missing
    # Broken gear needs reforging: a small surcharge.
    if get_condition(item) <= 0.0:
        cost *= 1.25
    return max(REPAIR_MIN_COST, int(math.ceil(cost - 1e-9)))


def purse(char):
    from world import shop_economy

    return int(shop_economy.purse(char))


def spend(char, amount):
    from world import shop_economy

    return shop_economy.add_purse(char, -int(amount))


def repair_item(item):
    set_condition(item, MAX_CONDITION)
    item.db.gear_warned_tier = None


def carried_gear(char):
    return [o for o in char.contents if is_gear(o)]


def damaged_gear(char):
    return [o for o in carried_gear(char) if repair_cost(o) > 0]


def smith_remark(rng=None):
    return (rng or random).choice(SMITH_REMARKS)


# ---------------------------------------------------------------- display
def eq_suffix(item):
    word = tier_of(item)
    return "" if word == "pristine" else " (%s)" % word


def look_lines_with_condition(item, text):
    """Replace the static catalog condition line with the live condition."""
    if not is_gear(item):
        return text
    sentence = condition_sentence(item)
    static = getattr(item.db, "condition", None)
    lines = str(text).split("\n")
    if static and static in lines:
        lines[lines.index(static)] = sentence
    elif sentence not in lines:
        lines.append(sentence)
    return "\n".join(lines)


def add_eq_conditions(character, text):
    """Append condition words to eq rows for gear that is not pristine."""
    weapons, armor = equipped_gear(character)
    items = weapons + armor
    if not items:
        return text
    lines = str(text).split("\n")
    used = set()
    for item in items:
        suffix = eq_suffix(item)
        if not suffix:
            continue
        needle = item.key + " ["
        for i, line in enumerate(lines):
            if i in used or needle not in line:
                continue
            used.add(i)
            stripped = line.rstrip()
            try:
                from world.formatting import screen_width

                width = screen_width(character)
            except Exception:
                width = 80
            if width < 64:
                width = max(30, min(36, width))
                from evennia.utils.ansi import strip_ansi

                if len(strip_ansi(stripped)) + len(suffix) > width:
                    # Keep the condition word; trim the item name instead.
                    lead = len(stripped) - len(stripped.lstrip())
                    keep = max(8, width - len(suffix) - lead)
                    stripped = stripped[:lead + keep].rstrip()
            lines[i] = stripped + suffix
            break
    return "\n".join(lines)


# ---------------------------------------------------------------- hooks
_HOOKED = False


def install_hooks():
    """Install runtime hooks on combat, item look and the eq display."""
    global _HOOKED
    if _HOOKED:
        return
    _HOOKED = True
    try:
        from world import combat

        orig_round = combat.combat_round
        if not getattr(orig_round, "_gear_wear", False):

            def combat_round(char, *a, _orig=orig_round, **kw):
                res = _orig(char, *a, **kw)
                try:
                    wear_combat_round(char)
                except Exception:
                    pass
                return res

            combat_round._gear_wear = True
            combat.combat_round = combat_round

        orig_wb = combat.weapon_bonus
        if not getattr(orig_wb, "_gear_wear", False):

            def weapon_bonus(char, _orig=orig_wb):
                base = _orig(char)
                if not base:
                    return base
                weapons, _armor = equipped_gear(char)
                if not weapons:
                    return base
                mult = sum(stat_multiplier(w) for w in weapons) / len(weapons)
                return int(round(base * mult))

            weapon_bonus._gear_wear = True
            combat.weapon_bonus = weapon_bonus

        orig_ar = combat.armor_reduction
        if not getattr(orig_ar, "_gear_wear", False):

            def armor_reduction(char, _orig=orig_ar):
                base = _orig(char)
                if not base:
                    return base
                _weapons, armor = equipped_gear(char)
                lost = 0.0
                for piece in armor:
                    m = stat_multiplier(piece)
                    if m >= 1.0:
                        continue
                    worth = 1.0
                    stats = piece.db.stats if isinstance(piece.db.stats, dict) else {}
                    if "phys" in str(stats.get("resists", "")):
                        worth += 1.0
                    try:
                        worth += float(piece.db.armor_bonus or 0)
                    except Exception:
                        pass
                    lost += worth * (1.0 - m)
                return max(0, int(round(base - lost)))

            armor_reduction._gear_wear = True
            combat.armor_reduction = armor_reduction
    except Exception:
        from evennia.utils import logger

        logger.log_trace()

    try:
        from world import gear_sets_bis

        orig_extract = gear_sets_bis.extract_item_stats
        if not getattr(orig_extract, "_gear_wear", False):

            def extract_item_stats(item_or_spec, _orig=orig_extract):
                st = _orig(item_or_spec)
                try:
                    if hasattr(item_or_spec, "db") and st:
                        m = stat_multiplier(item_or_spec)
                        if m < 1.0:
                            return {k: v * m for k, v in st.items()}
                except Exception:
                    pass
                return st

            extract_item_stats._gear_wear = True
            gear_sets_bis.extract_item_stats = extract_item_stats
    except Exception:
        pass

    try:
        from typeclasses.items import GameItem

        orig_app = GameItem.return_appearance
        if not getattr(orig_app, "_gear_wear", False):

            def return_appearance(self, looker, *a, _orig=orig_app, **kw):
                text = _orig(self, looker, *a, **kw)
                try:
                    return look_lines_with_condition(self, text)
                except Exception:
                    return text

            return_appearance._gear_wear = True
            GameItem.return_appearance = return_appearance
    except Exception:
        pass

    try:
        from commands import equipment as eqmod

        orig_box = eqmod.equipment_box
        if not getattr(orig_box, "_gear_wear", False):

            def equipment_box(character, _orig=orig_box):
                text = _orig(character)
                try:
                    return add_eq_conditions(character, text)
                except Exception:
                    return text

            equipment_box._gear_wear = True
            eqmod.equipment_box = equipment_box
    except Exception:
        pass
