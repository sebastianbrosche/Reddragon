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
}

# Spell schools. Anything not listed falls back by spell style.
WIS_SPELLS = {
    # divine, holy and spirit
    "minor heal", "sanctify", "sunlit mend", "radiant ward", "cleanse spirit",
    "dawn judgment", "sunfire lance", "oathbreaker ward", "silver ward",
    "moon scrying", "starlight bolt", "starfall", "umbral eclipse",
    # nature and druid
    "earthen touch", "hurl boulder", "call tempest", "stone skin",
    "caustic gale", "willow roots", "ember infusion", "storm infusion",
    "squall", "earthbind", "mist shroud",
    # bardic spirit and song
    "warsong", "hymn of clarity", "glory ballad",
    # protection
    "warding veil", "mirror barrier", "runic shield", "aetheric shield",
}
INT_SPELLS = {
    # arcane and evocation
    "spark", "fire wave", "arcane light", "disrupt arcana", "frost lance",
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
FINESSE_WORDS = ("dagger", "knife", "rapier", "stiletto", "shortsword",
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
        return {s: int(raw.get(s, 10) or 10) for s in ("STR", "DEX", "CON", "INT", "WIS", "CHA")}


def stat(char, key):
    return int(stats_of(char).get(key, 10))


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


def carry_capacity_kg(char_or_race, str_value=None):
    """Max gear weight in kg: STR x 6.8 kg x size multiplier."""
    size = body_size(char_or_race)
    if str_value is None:
        if isinstance(char_or_race, str):
            from world import races

            spec = races.RACES.get(char_or_race.strip().lower())
            str_value = int(spec["stats"]["STR"]) if spec else 10
        else:
            str_value = stat(char_or_race, "STR")
    str_value = max(1, int(str_value))
    return round(str_value * KG_PER_STR * size_multiplier(size), 1)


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
    if any(w in blob for w in RANGED_WORDS):
        return "ranged"
    if any(w in blob for w in HEAVY_WORDS):
        return "heavy"
    if any(w in blob for w in FINESSE_WORDS) or any(w in blob for w in LIGHT_WORDS):
        return "finesse"
    return "melee"


def melee_damage_bonus(char):
    """Flat damage added to each swing from STR, or DEX for finesse and ranged weapons."""
    style = weapon_style(char)
    s_mod = mod(char, "STR")
    d_mod = mod(char, "DEX")
    if style == "ranged":
        return d_mod
    if style == "finesse":
        return max(s_mod, d_mod)
    if style == "heavy":
        # Heavy weapons reward strength with extra impact.
        return s_mod + (1 if s_mod >= 2 else 0)
    return s_mod


def accuracy_bonus(char):
    """Chance (0..1) subtracted from the player miss and monster dodge thresholds."""
    style = weapon_style(char)
    if style in ("ranged", "finesse"):
        m = mod(char, "DEX")
    elif style == "heavy":
        m = mod(char, "STR")
    else:
        best = max(mod(char, "STR"), mod(char, "DEX"))
        m = best // 2 if best > 0 else best
    bonus = 0.015 * m - encumbrance_penalty(char)
    return max(-0.06, min(0.08, bonus))


def dodge_chance(char, base=0.28, floor=0.15):
    """Chance the player dodges a monster blow. Base window is floor..base."""
    chance = base + 0.02 * mod(char, "DEX") - encumbrance_penalty(char)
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
    return max(1, base + mod(char, "CON"))


def sp_regen_amount(char):
    """SP regained per passive tick, scaled by WIS."""
    try:
        mx = int(char.db.max_sp or 40)
    except Exception:
        mx = 40
    base = max(1, int(round(mx * 0.05)))
    return max(1, base + mod(char, "WIS"))


def regen_line(hp_gain, sp_gain, hp, max_hp, sp, max_sp):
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
    line = "%s (%s)" % (", ".join(parts), ", ".join(pools))
    if len(line) > 36:
        line = "%s (%s)" % (" ".join(parts), " ".join(pools))
    return "|g%s|n" % line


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
    """Spell potency multiplier from WIS or INT: 4 percent per modifier point."""
    try:
        m = mod(char, spell_school_stat(key, style))
    except Exception:
        return 1.0
    return max(0.75, min(1.5, 1.0 + 0.04 * m))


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
