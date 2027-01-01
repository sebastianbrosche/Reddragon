"""
HOLM six-stat and body-size simulation engine.

Ability scores sit on the HOLM baseline of 10 (see world/races.py). Every
derived value uses the clean D&D style modifier:

    modifier = (stat - 10) // 2

so 10 and 11 give +0, 12 and 13 give +1, 8 and 9 give -1, and so on. Race
baselines run from about 6 to 14 and rolled stats from about 3 to 20, which
keeps modifiers between roughly -4 and +5. That is meaningful at Level 1
(a Level 1 swing does 1 to 3 damage) and still matters at high levels
because spell scaling is a percentage.

Stat roles:
  STR  melee damage, heavy weapon accuracy and impact, carry capacity
  DEX  dodge chance, finesse, light and ranged accuracy and damage
  CON  max HP (already applied by races.apply_pools), HP regen, endurance
  WIS  max SP (applied by races.sp_bonus), SP regen, divine and nature spells
  INT  arcane, elemental, psionic, necromancy and blood spells, training cost
  CHA  merchant buy and sell prices, social checks

Body size comes from the race and multiplies carry capacity, following the
D&D rule that each size above Medium doubles capacity and Tiny halves it.
All weights are in kg.
"""

import random
import time

# kg a Medium creature can carry per point of STR (D&D: 15 lb per STR, about 6.8 kg).
KG_PER_STR = 6.8

SIZE_MULTIPLIER = {
    "Tiny": 0.5,
    "Small": 1.0,
    "Medium": 1.0,
    "Large": 2.0,
    "Huge": 4.0,
    "Gargantuan": 8.0,
}

RACE_SIZE = {
    "faerie": "Tiny",
    "leprechaun": "Tiny",
    "dwarf": "Small",
    "gnome": "Small",
    "goblin": "Small",
    "hobbit": "Small",
    "kobold": "Small",
    "cromagnon": "Medium",
    "drow": "Medium",
    "elf": "Medium",
    "gargoyle": "Medium",
    "grorrark": "Medium",
    "halfelf": "Medium",
    "human": "Medium",
    "mindflayer": "Medium",
    "phoenix": "Medium",
    "snakeman": "Medium",
    "thrikhren": "Medium",
    "vampire": "Medium",
    "vinnipier": "Medium",
    "celestial mage": "Medium",
    "ghyrdon": "Medium",
    "gnoll": "Medium",
    "lizardman": "Medium",
    "ent": "Large",
    "minotaur": "Large",
    "ogier": "Large",
    "troll": "Large",
    "xorn": "Large",
    "giant": "Huge",
    "ettin": "Huge",
}

SIZE_ORDER = ("Tiny", "Small", "Medium", "Large", "Huge", "Gargantuan")

# Adult baseline (height_cm, weight_kg) per race. All metric.
RACE_BODY = {
    "faerie": (45, 4.0),
    "leprechaun": (75, 18.0),
    "dwarf": (135, 72.0),
    "gnome": (105, 28.0),
    "goblin": (115, 32.0),
    "hobbit": (105, 30.0),
    "kobold": (100, 24.0),
    "cromagnon": (182, 92.0),
    "drow": (172, 60.0),
    "elf": (180, 64.0),
    "gargoyle": (190, 130.0),
    "grorrark": (188, 110.0),
    "halfelf": (178, 70.0),
    "human": (176, 78.0),
    "mindflayer": (180, 65.0),
    "phoenix": (178, 66.0),
    "snakeman": (185, 76.0),
    "thrikhren": (186, 82.0),
    "vampire": (178, 72.0),
    "vinnipier": (176, 68.0),
    "celestial mage": (180, 68.0),
    "ghyrdon": (184, 86.0),
    "gnoll": (192, 96.0),
    "lizardman": (186, 88.0),
    "ent": (290, 320.0),
    "minotaur": (235, 220.0),
    "ogier": (260, 250.0),
    "troll": (255, 240.0),
    "xorn": (220, 260.0),
    "giant": (360, 650.0),
    "ettin": (330, 540.0),
}

FULL_GROWTH_DAYS = 30.0
MIN_MATURITY = 0.55


# Spell schools. Anything not listed falls back by spell style.
WIS_SPELLS = {
    # divine, holy and spirit
    "minor heal", "sanctify", "sunlit mend", "radiant ward", "cleanse spirit",
    "dawn judgment", "sunfire lance", "oathbreaker ward", "silver ward",
    "moon scrying", "starlight bolt", "starfall", "umbral eclipse",
    "arrow of light", "solar flare", "hand of balance", "dawn reckoning",
    "judgment of the sun", "cure light wounds", "prayer for mankind",
    # nature and druid
    "earthen touch", "hurl boulder", "call tempest", "stone skin",
    "caustic gale", "willow roots", "ember infusion", "storm infusion",
    "squall", "earthbind", "mist shroud",
    "gem blast", "call bear", "call wolf", "caustic cyclone",
    "worldroot quake", "spirit wind", "rock rain", "gaian touch", "wyvern rend",
    # bardic spirit and song
    "warsong", "hymn of clarity", "glory ballad",
    "allegory of athol", "epic of aurvex", "glory of kreativ", "grand finale",
    # protection and abjuration
    "warding veil", "mirror barrier", "runic shield", "aetheric shield",
    "spellbreaker", "nullify bolt", "disrupt arcana",
}
INT_SPELLS = {
    # arcane and evocation
    "spark", "fire wave", "arcane light", "frost lance",
    "magma boulder", "chain tempest", "prismatic bolt", "force lance",
    "aether surge", "diffuse magic", "blink step", "crown of the red dragon",
    "eye of the eclipsed sun", "cinder armor",
    # elemental storm
    "lightning bolt", "chain lightning", "shocking grasp", "call lightning",
    "thunderhead", "acid mist",
    # psionic
    "mind rend", "mind lance", "clairvoyance", "dream of titans",
    # necromancy
    "siphon life", "corpse burst", "bone ward", "grave rites", "corpse rite",
    # dusk, blood and shadow
    "dusk brand", "soul flay", "blood tithe", "anathema", "iron penance",
    "crimson tide", "ashen siphon", "inscribe lure", "blood curse",
    "crimson tether", "hemorrhage", "blood boil", "sanguine pact",
    "arterial lance", "coagulate", "exsanguinate",
}

HEAVY_WORDS = ("greatsword", "great sword", "greataxe", "great axe", "maul",
               "warhammer", "war hammer", "two-handed", "two handed", "halberd",
               "pike", "claymore", "greatclub", "great club", "heavy")
FINESSE_WORDS = ("wand", "dagger", "knife", "rapier", "stiletto", "shortsword",
                 "short sword", "dirk", "sickle", "whip", "claw", "kris")
LIGHT_WORDS = ("dagger", "knife", "dirk", "stiletto", "sickle", "handaxe",
               "hand axe", "club", "light")
RANGED_WORDS = ("bow", "crossbow", "sling", "arrow", "javelin", "throwing",
                "dart", "chakram")


def ability_mod(value):
    """D&D style ability modifier: (stat - 10) // 2."""
    try:
        value = int(value)
    except (TypeError, ValueError):
        value = 10
    return (value - 10) // 2


def stats_of(char):
    from world import races

    try:
        return races.current_stats(char)
    except Exception:
        raw = getattr(getattr(char, "db", None), "stats", None) or {}
        return {s: int(raw.get(s, 10) or 10) for s in ("STR", "DEX", "CON", "STA", "INT", "WIS", "CHA")}


# Canonical DaranMadrox 10 stat pool formulas:
#   STR: +0.5 HP/pt, DEX: +0.5 EP/pt, CON: +2.5 HP/pt, STA: +2.5 EP/pt,
#   INT: +2.0 SP/pt, WIS: +2.0 SP/pt, CHA: shop prices,
#   HP Max: +5 HP/pt, SP Max: +5 SP/pt, EP Max: +5 EP/pt
BASE_CANONICAL_HP = 30
BASE_CANONICAL_SP = 20
BASE_CANONICAL_EP = 30


def stat_pool_contributions(stats, hp_max_pts=0, sp_max_pts=0, ep_max_pts=0):
    """Return exact pool deltas from the 10 canonical DaranMadrox stat formulas."""
    s = {k: int((stats or {}).get(k, 10) or 10) for k in ("STR", "DEX", "CON", "STA", "INT", "WIS", "CHA")}
    hp = (s["STR"] * 0.5) + (s["CON"] * 2.5) + (int(hp_max_pts or 0) * 5.0)
    sp = (s["INT"] * 2.0) + (s["WIS"] * 2.0) + (int(sp_max_pts or 0) * 5.0)
    ep = (s["DEX"] * 0.5) + (s["STA"] * 2.5) + (int(ep_max_pts or 0) * 5.0)
    return {
        "hp": hp,
        "sp": sp,
        "ep": ep,
        "max_hp": int(round(BASE_CANONICAL_HP + hp)),
        "max_sp": int(round(BASE_CANONICAL_SP + sp)),
        "max_ep": int(round(BASE_CANONICAL_EP + ep)),
    }


def apply_canonical_pools(char):
    """Recalculate and apply max_hp, max_sp, max_ep from char's 7 stats + level + pool training."""
    if char is None or not hasattr(char, "db"):
        return {}
    st = stats_of(char)
    lvl = max(1, int(getattr(char.db, "level", 1) or 1))
    hp_pts = int(getattr(char.db, "hp_max_trained", 0) or 0)
    sp_pts = int(getattr(char.db, "sp_max_trained", 0) or 0)
    ep_pts = int(getattr(char.db, "ep_max_trained", 0) or 0)
    pools = stat_pool_contributions(st, hp_max_pts=hp_pts, sp_max_pts=sp_pts, ep_max_pts=ep_pts)
    # Max HP is derived directly from stats (STR and CON) plus any trained HP pool,
    # never from a flat per-level HP bump.
    level_sp = max(0, lvl - 1) * 4
    level_ep = max(0, lvl - 1) * 4
    new_hp = max(10, pools["max_hp"])
    new_sp = max(10, pools["max_sp"] + level_sp)
    new_ep = max(10, pools["max_ep"] + level_ep)
    char.db.max_hp = new_hp
    char.db.max_sp = new_sp
    char.db.max_ep = new_ep
    if char.db.hp is None or int(char.db.hp) > new_hp:
        char.db.hp = new_hp
    if char.db.sp is None or int(char.db.sp) > new_sp:
        char.db.sp = new_sp
    if char.db.ep is None or int(char.db.ep) > new_ep:
        char.db.ep = new_ep
    return {"max_hp": new_hp, "max_sp": new_sp, "max_ep": new_ep}


def stat_training_cost(train_level):
    """Mount Olympus stat training cost (levels 1 to 31).

    Exp cost grows x1.25 each level from 200,000; gold grows x1.15 from 30,000.
    """
    n = max(1, min(31, int(train_level or 1)))
    exp_cost = int(200_000 * (1.25 ** (n - 1)))
    gold_cost = int(30_000 * (1.15 ** (n - 1)))
    return {"level": n, "exp": exp_cost, "gold": gold_cost}


def stat(char, key):
    if key == "STA":
        raw = getattr(getattr(char, "db", None), "stamina", None)
        if raw is None:
            try:
                raw = (getattr(char.db, "stats", None) or {}).get("STA")
            except Exception:
                raw = None
        if raw is None:
            raw = stats_of(char).get("CON", 10)
        val = int(raw)
    else:
        val = int(stats_of(char).get(key, 10))
    if not isinstance(char, str) and char is not None and hasattr(char, "contents"):
        try:
            from world import jeweler

            val += int(jeweler.jewelry_bonuses(char).get(key, 0) or 0)
            jeweler.sync_charm_pools(char)
        except Exception:
            pass
    if not isinstance(char, str) and char is not None and hasattr(char, "db"):
        try:
            from world import wands

            val += wands.potion_stat_bonus(char, key)
        except Exception:
            pass
    if key in ("INT", "WIS") and not isinstance(char, str) and char is not None:
        try:
            from world import gear_sets_bis

            val += int(gear_sets_bis.equipped_stat_bonus(char, key) or 0)
        except Exception:
            pass
    if key == "CON" and not isinstance(char, str) and char is not None:
        val += con_growth_bonus(char)
    try:
        from world import global_events

        mult = global_events.stat_multiplier(char)
        if mult != 1:
            val = int(round(val * mult))
    except Exception:
        pass
    if key in ("STR", "DEX", "CON", "INT", "WIS") and not isinstance(char, str) and hasattr(char, "db"):
        try:
            if char.db.holm_support:
                from world import combat_support
                buffs = combat_support.active(char)
                if key in ("INT", "WIS") and "song_scholar" in buffs:
                    val += 3
                if key in ("STR", "CON") and "song_ox" in buffs:
                    val += 5 if key == "STR" else 3
                if key in ("STR", "DEX") and "wyrm" in buffs:
                    val += 5 if key == "STR" else 3
                if key == "STR" and "divine" in buffs and "str" in buffs["divine"].get("stats", []):
                    val += 2
            if key in ("STR", "DEX") and char.ndb.ashen_tiger:
                from world import ashen_martial
                if ashen_martial.buff(char):
                    val += 3 if key == "STR" else 2
        except Exception:
            pass
    return val


def mod(char, key):
    return ability_mod(stat(char, key))


# ------------------------------------------------------------ body size and carry
def body_size(char_or_race):
    """Return the body size category of a character or race name."""
    if isinstance(char_or_race, str):
        name = char_or_race
    else:
        try:
            from world import races

            name = races.current_race(char_or_race)
        except Exception:
            name = str(getattr(getattr(char_or_race, "db", None), "race", "") or "")
    return RACE_SIZE.get(str(name).strip().lower(), "Medium")


def size_multiplier(size):
    return float(SIZE_MULTIPLIER.get(str(size).title(), 1.0))


def _race_key(char_or_race):
    if isinstance(char_or_race, str):
        return char_or_race.strip().lower()
    try:
        from world import races
        return str(races.current_race(char_or_race) or "").strip().lower()
    except Exception:
        return str(getattr(getattr(char_or_race, "db", None), "race", "") or "").strip().lower()


def character_age_days(char, now=None):
    """Character age in days (driven by created_at or explicit db.age_days)."""
    if isinstance(char, str) or char is None:
        return FULL_GROWTH_DAYS
    db = getattr(char, "db", None)
    if db is None:
        return FULL_GROWTH_DAYS
    explicit = getattr(db, "age_days", None)
    if explicit is not None:
        try:
            return max(0.0, float(explicit))
        except (TypeError, ValueError):
            pass
    now = time.time() if now is None else float(now)
    created = getattr(db, "created_at", None)
    if created is None:
        try:
            db.created_at = now
        except Exception:
            pass
        return 0.0
    try:
        return max(0.0, (now - float(created)) / 86400.0)
    except (TypeError, ValueError):
        return 0.0


def maturity_factor(char_or_race, now=None):
    """Growth maturity in [0.55, 1.0]. New chars start young (~55%) and mature over ~30 days."""
    if isinstance(char_or_race, str) or char_or_race is None:
        return 1.0
    db = getattr(char_or_race, "db", None)
    if db is None:
        return 1.0
    age_days = character_age_days(char_or_race, now=now)
    age_frac = min(1.0, age_days / FULL_GROWTH_DAYS)
    try:
        lvl = max(1, int(getattr(db, "level", 1) or 1))
    except (TypeError, ValueError):
        lvl = 1
    lvl_frac = min(1.0, (lvl - 1) / 29.0)
    progress = min(1.0, 0.80 * age_frac + 0.20 * lvl_frac)
    return round(MIN_MATURITY + (1.0 - MIN_MATURITY) * progress, 4)


def maturity_label(char_or_race, now=None):
    m = maturity_factor(char_or_race, now=now)
    if m < 0.72:
        return "Young"
    if m < 0.90:
        return "Growing"
    return "Adult"


def con_growth_bonus(char, now=None):
    """Constitution growth bonus: 0 on Day 1, scaling up to +3 at full 30-day maturity."""
    m = maturity_factor(char, now=now)
    frac = max(0.0, min(1.0, (m - MIN_MATURITY) / (1.0 - MIN_MATURITY)))
    return int(round(3.0 * frac))


def body_weight_kg(char_or_race, now=None):
    """Current character body weight in kg, scaled by age and maturity."""
    rk = _race_key(char_or_race)
    _, adult_kg = RACE_BODY.get(rk, (176, 78.0))
    return round(adult_kg * maturity_factor(char_or_race, now=now), 1)


def body_height_cm(char_or_race, now=None):
    """Current character height in cm, scaled by age and maturity."""
    rk = _race_key(char_or_race)
    adult_cm, _ = RACE_BODY.get(rk, (176, 78.0))
    m = maturity_factor(char_or_race, now=now)
    return int(round(adult_cm * (0.72 + 0.28 * m)))


def effective_size(char_or_race, now=None):
    """Effective grip/body size tier; juveniles under 80% maturity step down 1 tier."""
    adult = body_size(char_or_race)
    if isinstance(char_or_race, str) or char_or_race is None:
        return adult
    m = maturity_factor(char_or_race, now=now)
    if m >= 0.80:
        return adult
    idx = SIZE_ORDER.index(adult) if adult in SIZE_ORDER else 2
    if idx <= 1:
        return adult
    return SIZE_ORDER[idx - 1]


def growth_line(char, now=None):
    """Compact age, maturity, height (cm), and body weight (kg) line <= 36 cols."""
    days = int(character_age_days(char, now=now))
    lbl = maturity_label(char, now=now)
    h = body_height_cm(char, now=now)
    w = _fmt_kg(body_weight_kg(char, now=now))
    return "Age:%dd (%s) %dcm %skg" % (days, lbl, h, w)


def carry_capacity_kg(char_or_race, str_value=None):
    """Max gear weight in kg: STR x 6.8 kg x effective size multiplier x maturity."""
    if isinstance(char_or_race, str):
        size = body_size(char_or_race)
        mat = 1.0
        if str_value is None:
            from world import races
            spec = races.RACES.get(char_or_race.strip().lower())
            str_value = int(spec["stats"]["STR"]) if spec else 10
    else:
        size = effective_size(char_or_race)
        mat = maturity_factor(char_or_race)
        if str_value is None:
            str_value = stat(char_or_race, "STR")
    str_value = max(1, int(str_value))
    return round(str_value * KG_PER_STR * size_multiplier(size) * mat, 1)


_COLOSSAL_WORDS = ("colossal", "titan", "giant's", "massive")
_TWO_HANDED_WORDS = (
    "greatsword", "claymore", "halberd", "pike", "maul", "greataxe",
    "two-handed", "two handed", "zweihander", "warhammer", "greatclub",
)
_LIGHT_WEAPON_WORDS = ("dagger", "knife", "dirk", "stiletto", "wand", "dart", "shiv")


def weapon_handedness(char, item, now=None):
    """Determine dynamic 1H/2H weapon grip from effective body size, maturity, and STR.

    Returns dict: {"can_wield": bool, "hands": 0|1|2, "label": "1H"|"2H"|"", "reason": str}.
    """
    if item is None:
        return {"can_wield": False, "hands": 0, "label": "", "reason": "No weapon."}
    key_l = str(getattr(item, "key", "") or "").lower()
    wtype_l = str(getattr(item.db, "weapon_type", "") or "").lower()
    blob = key_l + " " + wtype_l
    try:
        weight = float(getattr(item.db, "weight", 0) or 0)
    except (TypeError, ValueError):
        weight = 0.0
    is_two_handed = bool(getattr(item.db, "two_handed", False))
    size_cls = str(getattr(item.db, "size_class", "") or "").lower()

    if size_cls == "colossal" or weight >= 6.0 or any(w in blob for w in _COLOSSAL_WORDS):
        tier = "colossal"
    elif is_two_handed or weight >= 2.8 or any(w in blob for w in _TWO_HANDED_WORDS):
        tier = "two_handed"
    elif (weight > 0 and weight < 1.2) or any(w in blob for w in _LIGHT_WEAPON_WORDS):
        tier = "light"
    else:
        tier = "one_handed"

    eff = effective_size(char, now=now)
    mat = maturity_factor(char, now=now)
    s = stat(char, "STR")

    if tier == "colossal":
        if eff in ("Huge", "Gargantuan") and mat >= 0.85 and s >= 16:
            return {"can_wield": True, "hands": 2, "label": "2H", "reason": ""}
        if eff == "Large" and mat >= 0.90 and s >= 20:
            return {"can_wield": True, "hands": 2, "label": "2H", "reason": ""}
        return {"can_wield": False, "hands": 0, "label": "", "reason": "Too colossal for your grip."}

    if tier == "two_handed":
        if (eff in ("Huge", "Gargantuan") and mat >= 0.85 and s >= 16) or (
            eff == "Large" and mat >= 0.85 and s >= 18
        ):
            return {"can_wield": True, "hands": 1, "label": "1H", "reason": ""}
        if eff == "Tiny" or (eff == "Small" and s < 10):
            return {"can_wield": False, "hands": 0, "label": "", "reason": "Too big for your hands."}
        return {"can_wield": True, "hands": 2, "label": "2H", "reason": ""}

    if tier == "one_handed":
        if eff == "Tiny":
            if weight >= 2.5:
                return {"can_wield": False, "hands": 0, "label": "", "reason": "Too heavy for tiny hands."}
            return {"can_wield": True, "hands": 2, "label": "2H", "reason": ""}
        if eff == "Small" and s < 10:
            return {"can_wield": True, "hands": 2, "label": "2H", "reason": ""}
        return {"can_wield": True, "hands": 1, "label": "1H", "reason": ""}

    return {"can_wield": True, "hands": 1, "label": "1H", "reason": ""}


def carried_kg(char):
    """Total kg of gear the character carries, wears and wields."""
    total = 0.0
    try:
        contents = list(char.contents)
    except Exception:
        return 0.0
    for obj in contents:
        w = getattr(obj.db, "weight", None)
        if w is None:
            w = getattr(obj.db, "weight_kg", None)
        try:
            total += float(w or 0)
        except (TypeError, ValueError):
            pass
    return round(total, 1)


def _fmt_kg(value):
    value = round(float(value or 0), 1)
    if value == int(value):
        return str(int(value))
    return "%.1f" % value


def load_line(char):
    """Compact carried / capacity line, always 36 columns or less."""
    cur = carried_kg(char)
    cap = carry_capacity_kg(char)
    line = "Load: %s/%s kg (%s)" % (_fmt_kg(cur), _fmt_kg(cap), body_size(char))
    if cur > cap:
        line = "Load: %s/%s kg OVER" % (_fmt_kg(cur), _fmt_kg(cap))
    return line


def can_carry(char, extra_kg):
    """True if picking up extra_kg keeps the character within capacity."""
    try:
        return carried_kg(char) + float(extra_kg or 0) <= carry_capacity_kg(char) + 1e-9
    except Exception:
        return True


def encumbrance_penalty(char):
    """Hit and dodge penalty when overloaded (0.0 normally, 0.05 when over capacity)."""
    return 0.05 if carried_kg(char) > carry_capacity_kg(char) else 0.0


# ------------------------------------------------------------ weapons
def _wielded_blob(char):
    try:
        for obj in char.contents:
            if getattr(obj.db, "wielded", False):
                return " ".join((
                    str(getattr(obj.db, "weapon_type", "") or ""),
                    str(getattr(obj.db, "damage_type", "") or ""),
                    str(getattr(obj, "key", "") or ""),
                )).lower()
    except Exception:
        pass
    return ""


def weapon_style(char):
    """Return 'unarmed', 'heavy', 'ranged', 'finesse' or 'melee'."""
    blob = _wielded_blob(char)
    if not blob:
        return "unarmed"
    if "knuckle" in blob or "cestus" in blob:
        from world.guild_weapons import counts_as_unarmed

        if counts_as_unarmed(char):
            return "unarmed"
    if any(w in blob for w in RANGED_WORDS):
        return "ranged"
    if any(w in blob for w in HEAVY_WORDS):
        return "heavy"
    if any(w in blob for w in FINESSE_WORDS) or any(w in blob for w in LIGHT_WORDS):
        return "finesse"
    return "melee"


def _smooth_dex_damage_mod(dex_val):
    """Smooth DEX damage modifier so DEX 11+ finesse/ranged users gain an immediate +1 edge."""
    try:
        dex_val = int(dex_val)
    except (TypeError, ValueError):
        dex_val = 10
    if dex_val > 10:
        return (dex_val - 9) // 2
    return (dex_val - 10) // 2


def melee_damage_bonus(char):
    """Flat damage added to each swing from STR, or smooth DEX for finesse and ranged weapons."""
    style = weapon_style(char)
    s_mod = mod(char, "STR")
    d_mod = _smooth_dex_damage_mod(stat(char, "DEX"))
    if style == "ranged":
        return d_mod
    if style == "finesse":
        return max(s_mod, d_mod)
    if style == "heavy":
        # Heavy weapons reward strength with extra impact.
        return s_mod + (1 if s_mod >= 2 else 0)
    return s_mod


def accuracy_bonus(char):
    """Chance (0..1) subtracted from the player miss and monster dodge thresholds.

    Uses smooth per-point DEX scaling for finesse and ranged weapons so DEX 11
    races (Elf, Dwarf) gain a real accuracy edge over baseline DEX 10.
    """
    style = weapon_style(char)
    if style in ("ranged", "finesse"):
        bonus = 0.0075 * (stat(char, "DEX") - 10) - encumbrance_penalty(char)
    elif style == "heavy":
        bonus = 0.015 * mod(char, "STR") - encumbrance_penalty(char)
    else:
        best_delta = max(stat(char, "STR") - 10, stat(char, "DEX") - 10)
        bonus = 0.004 * best_delta - encumbrance_penalty(char)
    return max(-0.06, min(0.08, bonus))


def dodge_chance(char, base=0.28, floor=0.15):
    """Chance the player dodges a monster blow. Smooth per-point DEX scaling from baseline 10."""
    dex_delta = stat(char, "DEX") - 10
    chance = base + 0.01 * dex_delta - encumbrance_penalty(char)
    return max(floor + 0.03, min(0.45, chance))


# ------------------------------------------------------------ endurance and regen
REGEN_TICK_SECONDS = 25  # passive HP/SP regen cadence (20 to 30 seconds)


def endurance_bonus(char):
    """CON resilience: chance to shrug off a stun or hold concentration."""
    return max(0.0, min(0.25, 0.03 * mod(char, "CON")))


def hp_regen_amount(char):
    """HP regained per passive tick, scaled by CON."""
    try:
        mx = int(char.db.max_hp or 60)
    except Exception:
        mx = 60
    base = max(2, int(round(mx * 0.04)))
    extra = 0
    try:
        from world import jeweler

        extra = int(jeweler.jewelry_bonuses(char).get("regen", 0) or 0)
    except Exception:
        extra = 0
    gear_hp = 0
    try:
        from world import gear_sets_bis

        gear_hp = int(gear_sets_bis.equipped_hp_regen_bonus(char) or 0)
    except Exception:
        gear_hp = 0
    return max(1, base + mod(char, "CON") + extra + gear_hp)


def sp_pool_multiplier(char):
    """Max SP multiplier from WIS (primary) and INT (secondary) relative to baseline 10.

    Human baseline (WIS 10, INT 10) is exact 1.00x.
    Troll (WIS 6, INT 6) is 0.68x; Elf (WIS 13, INT 10) is 1.15x.
    """
    try:
        wis_d = stat(char, "WIS") - 10
        int_d = stat(char, "INT") - 10
    except Exception:
        return 1.0
    return max(0.55, min(1.75, 1.0 + 0.05 * wis_d + 0.03 * int_d))


def max_sp(char, base_sp):
    """Scale a level-based SP pool by the character's WIS, INT, and equipped caster gear."""
    base = max(1, int(base_sp or 1))
    gear_sp = 0
    try:
        from world import gear_sets_bis

        gear_sp = int(gear_sets_bis.equipped_sp_pool_bonus(char) or 0)
    except Exception:
        gear_sp = 0
    return max(5, int(round(base * sp_pool_multiplier(char))) + gear_sp)


def sp_regen_multiplier(char):
    """SP regen rate multiplier from WIS (primary) and INT (secondary) relative to baseline 10.

    Human baseline (WIS 10, INT 10) is exact 1.00x.
    Troll (WIS 6, INT 6) is 0.66x; Elf (WIS 13, INT 10) is 1.18x.
    """
    try:
        wis_d = stat(char, "WIS") - 10
        int_d = stat(char, "INT") - 10
    except Exception:
        return 1.0
    return max(0.45, min(1.80, 1.0 + 0.06 * wis_d + 0.025 * int_d))


def sp_regen_amount(char):
    """SP regained per passive tick, scaled by WIS, INT, and equipped SP-regen gear."""
    try:
        mx = int(char.db.max_sp or 40)
    except Exception:
        mx = 40
    from world import spells

    base = max(1, int(round(mx * spells.SP_STAND_REGEN_FRACTION)))
    gear_sp = 0
    try:
        from world import gear_sets_bis

        gear_sp = int(gear_sets_bis.equipped_sp_regen_bonus(char) or 0)
    except Exception:
        gear_sp = 0
    from world import caster_niches

    base_amount = base * sp_regen_multiplier(char)
    regen_mult = caster_niches.midgame_caster_sp(char)[1]
    return max(1, int(round(base_amount * regen_mult)) + gear_sp)


def regen_line(hp_gain, sp_gain, hp, max_hp, sp, max_sp, campfire_warmth=False):
    """Short tick-up status line, 36 columns or less where numbers allow."""
    parts = []
    if hp_gain > 0:
        parts.append("+%d HP" % hp_gain)
    if sp_gain > 0:
        parts.append("+%d SP" % sp_gain)
    if not parts:
        return ""
    pools = []
    if hp_gain > 0:
        pools.append("%d/%d HP" % (hp, max_hp))
    if sp_gain > 0:
        pools.append("%d/%d SP" % (sp, max_sp))
    tag = " [fire]" if campfire_warmth else ""
    line = "%s (%s)%s" % (", ".join(parts), ", ".join(pools), tag)
    if len(line) > 36:
        line = "%s (%s)%s" % (" ".join(parts), " ".join(pools), tag)
    if len(line) > 36 and campfire_warmth:
        short_pools = []
        if hp_gain > 0:
            short_pools.append("%d/%d" % (hp, max_hp))
        if sp_gain > 0:
            short_pools.append("%d/%d" % (sp, max_sp))
        line = "%s (%s) [fire]" % (" ".join(parts), " ".join(short_pools))
    return "|y%s|n" % line if campfire_warmth else "|g%s|n" % line


# ------------------------------------------------------------ spells
def spell_school_stat(key, style=None):
    """Return 'WIS' or 'INT' for the stat that scales this spell."""
    k = str(key or "").strip().lower()
    if k in WIS_SPELLS:
        return "WIS"
    if k in INT_SPELLS:
        return "INT"
    if str(style or "").lower() in ("heal", "ward"):
        return "WIS"
    return "INT"


def spell_multiplier(char, key, style=None):
    """Spell potency multiplier from WIS or INT: 7 percent per stat point from baseline 10.

    Human baseline (10) is exact 1.00x.
    Troll (INT 6 / WIS 6) is 0.72x; Elf (WIS 13 / INT 10) is 1.21x on WIS spells, 1.00x on INT spells.
    """
    try:
        delta = stat(char, spell_school_stat(key, style)) - 10
    except Exception:
        return 1.0
    return max(0.55, min(1.80, 1.0 + 0.07 * delta))


def training_cost(char, xp_cost):
    """INT learning efficiency: each INT modifier point cuts training XP by 3 percent."""
    try:
        m = mod(char, "INT")
    except Exception:
        return int(xp_cost)
    factor = max(0.8, min(1.2, 1.0 - 0.03 * m))
    return max(1, int(round(int(xp_cost) * factor)))


# ------------------------------------------------------------ charisma
def cha_price_shift(char):
    """Fraction: positive means the player is charming (pays less, earns more)."""
    try:
        m = mod(char, "CHA")
    except Exception:
        return 0.0
    return max(-0.15, min(0.15, 0.02 * m))


def buy_price(char, price):
    price = int(price)
    return max(1, int(round(price * (1.0 - cha_price_shift(char))))) if price > 0 else price


def sell_price(char, price):
    price = int(price)
    return max(1, int(round(price * (1.0 + cha_price_shift(char))))) if price > 0 else price


def persuasion_bonus(char):
    """CHA social bonus as a percentage point shift for persuasion style checks."""
    return 5 * mod(char, "CHA")


# ------------------------------------------------------------ derived display
def derived_lines(char):
    """Derived stat lines for the stats sheet, each 36 columns or less."""
    st = stats_of(char)
    m = {k: ability_mod(v) for k, v in st.items()}

    def f(v):
        return "%+d" % v

    lines = [
        "Mods STR %s DEX %s CON %s" % (f(m["STR"]), f(m["DEX"]), f(m["CON"])),
        "     INT %s WIS %s CHA %s" % (f(m["INT"]), f(m["WIS"]), f(m["CHA"])),
        "Size: %s (x%g carry)" % (body_size(char), size_multiplier(body_size(char))),
        growth_line(char),
        load_line(char),
        "Melee dmg %s  Dodge %d%%" % (f(melee_damage_bonus(char)), int(round(dodge_chance(char) * 100))),
        "Regen/25s: +%d HP, +%d SP" % (hp_regen_amount(char), sp_regen_amount(char)),
        "Spells: holy %s%% arcane %s%%" % (
            f(int(round((max(0.75, min(1.5, 1 + 0.04 * m["WIS"])) - 1) * 100))),
            f(int(round((max(0.75, min(1.5, 1 + 0.04 * m["INT"])) - 1) * 100)))),
        "Training XP %s%%  Trade %s%%" % (
            f(int(round((max(0.8, min(1.2, 1 - 0.03 * m["INT"])) - 1) * 100))),
            f(int(round(cha_price_shift(char) * 100)))),
    ]
    return lines
