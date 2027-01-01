"""Messages for wearing, wielding, removing and keeping gear (Islands of Myth style)."""

import math
import re
from collections.abc import Mapping

from evennia.utils import ansi

from world.core_scales_and_artifacts import RESISTANCE_EFFECT_MESSAGES, STAT_EFFECT_MESSAGES

# stat: (line when the stat rises, line when the stat falls)
MESSAGES = {
    key: (value["increase"], value["decrease"])
    for key, value in STAT_EFFECT_MESSAGES.items()
}
MESSAGES.update({
    "hp": ("Your blood runs warmer.", "Your blood runs cooler."),
    "size": ("You tower over your own shadow.", "You return to your normal size."),
    "sp": ("Your mind hums.", "Your mind grows quiet."),
    "ep": ("Your step feels lighter.", "Your legs feel heavy."),
    "armor": ("You feel protected.", "You feel exposed."),
    "damage": ("You feel ready to strike.", "You feel less ready to strike."),
    "parry": ("Your guard sharpens.", "Your guard loosens."),
    "dodge": ("You feel harder to hit.", "You feel easier to hit."),
    "block": ("You brace yourself.", "Your stance loosens."),
    "crit": ("You spot your foe's weak points.", "Your foe's weak points fade."),
    "spell_power": ("Power gathers at your fingertips.", "Power leaves your fingertips."),
    "heal_power": ("Your hands feel soothing.", "Your hands feel less soothing."),
    "speed": ("Your feet itch to run.", "Your feet feel slower."),
    "quick_chant": ("Chant words come quickly.", "Chant words come slowly."),
    "high_energy_focus": ("Your focus sharpens.", "Your focus blurs."),
    "attack": ("Your aim steadies.", "Your aim wavers."),
    "haggle": ("You sense a good bargain.", "Bargains seem harder to find."),
    "regen": ("You feel renewed.", "You feel less renewed."),
    "light": ("A soft light surrounds you.", "The soft light fades."),
    "waterwalking": ("The water feels solid.", "The water feels deep again."),
    "water_breath": ("You breathe easily underwater.", "You need air to breathe."),
    "lifesteal": ("You feel a hungry thirst.", "Your hungry thirst fades."),
    "all_res": ("You feel shielded from all harm.", "Your warding shield fades."),
    "cleanse_poison": ("Your blood feels pure.", "Your blood loses its purity."),
    "navigation": ("You always know the way.", "You feel less sure of the way."),
    "holy": ("Your strikes glow with holy light.", "Your holy light fades."),
    "enchant": ("Enchanted power surrounds you.", "The enchantment leaves you."),
})

RESIST_ELEMENTS = dict(RESISTANCE_EFFECT_MESSAGES)
RESIST_ELEMENTS["water"] = {
    "increase": "You feel dry and sheltered.",
    "decrease": "You feel damp.",
}

# Most existing resistance lines fit; shorten or distinguish the rest.
_RES_OVERRIDES = {
    "asphyxiation": ("Your throat clears.", "Your throat clogs back up."),
    "cold": ("Your skin turns warm.", "The cold starts to bite."),
    "electric": ("You feel less conductive.", "You feel more conductive."),
    "fire": ("Your skin feels cool.", "You fear fire more."),
    "holy": ("You feel closer to the good gods.", "The good gods seem farther away."),
    "magic": ("You feel arcane power.", "You feel a loss of arcane power."),
    "poison": ("Your gut grows stronger.", "Your gut grows weaker."),
    "psionic": ("Your thoughts become guarded.", "Your thoughts feel unguarded."),
    "shadow": ("You feel less afraid of the dark.", "The dark feels scarier."),
    "unholy": ("You feel closer to the evil gods.", "The evil gods seem nearer."),
    "acid": ("Your skin becomes resistant.", "Your skin becomes softer."),
}
for _el, _v in RESIST_ELEMENTS.items():
    MESSAGES["resist_" + _el] = _RES_OVERRIDES.get(_el, (_v["increase"], _v["decrease"]))

ELEMENT_ALIASES = {
    "asph": "asphyxiation", "asphyx": "asphyxiation",
    "elec": "electric", "lightning": "electric",
    "mag": "magic", "magical": "magic",
    "phys": "physical",
    "pois": "poison", "poi": "poison",
    "psi": "psionic",
    "unho": "unholy",
}

ALIASES = {
    "strength": "str", "dexterity": "dex", "constitution": "con",
    "stamina": "sta", "intelligence": "int", "wisdom": "wis", "charisma": "cha",
    "hpmax": "hp", "hp_max": "hp", "max_hp": "hp", "health_max": "hp", "hp_bonus": "hp",
    "spmax": "sp", "sp_max": "sp", "max_sp": "sp", "mana_max": "sp", "sp_bonus": "sp",
    "epmax": "ep", "ep_max": "ep", "max_ep": "ep", "ep_bonus": "ep",
    "hp_regen": "hpr", "sp_regen": "spr", "spirit": "spr", "ep_regen": "epr",
    "mana_regen": "epr",
    "ac": "armor", "armour": "armor", "armor_bonus": "armor", "armour_bonus": "armor",
    "ac_bonus": "armor",
    "damage_bonus": "damage", "min_dmg": "damage", "max_dmg": "damage",
    "dmg": "damage",
    "parry_bonus": "parry", "dodge_bonus": "dodge", "block_bonus": "block",
    "spellpower": "spell_power",
    "attack_pct_bonus": "attack",
    "underwater_breathing": "water_breath",
    "enchant_bonus": "enchant",
}

# Stored on items, but not benefits granted while wearing them.
METADATA = {
    "base", "guild", "healer_set", "information", "note", "source", "scales_with",
    "weapon_class", "tier", "level", "level_tier", "tp", "teaches_spell", "value",
    "weight", "weight_kg", "special_effects", "effects", "effect", "id",
}

DIRECT_ATTRS = (
    "armor", "ac", "armor_bonus", "ac_bonus", "damage_bonus",
    "sp_regen", "spr", "hp_regen", "hpr", "ep_regen", "epr",
    "spellpower", "sp_max", "spmax", "attack_pct_bonus",
    "underwater_breathing", "enchant_bonus",
)

FLAVOUR_WEAR = (
    "wear_message", "wear_msg", "wear_text", "wear_flavour", "wear_flavor",
    "equip_message", "equip_msg", "equip_text",
)
FLAVOUR_WIELD = (
    "wield_message", "wield_msg", "wield_text", "wield_flavour", "wield_flavor",
) + FLAVOUR_WEAR
FLAVOUR_REMOVE = (
    "remove_message", "remove_msg", "remove_text", "remove_flavour", "remove_flavor",
    "unequip_message", "unequip_msg", "unwield_message", "unwield_msg",
)


def _num(value):
    if value is None:
        return 0.0
    try:
        n = float(value)
    except (TypeError, ValueError):
        return 0.0
    return n if math.isfinite(n) else 0.0


def _norm(key):
    return re.sub(r"[\s\-]+", "_", str(key).strip().lower())


def _element(key):
    k = _norm(key)
    return ELEMENT_ALIASES.get(k, k)


def _resistance(key):
    e = _element(key)
    return "resist_" + e if "resist_" + e in MESSAGES else None


def _canonical(key):
    k = _norm(key)
    if k in ALIASES:
        return ALIASES[k]
    if k in MESSAGES:
        return k
    for pattern in (r"(?:resist|res|resistance)_(.+)", r"(.+)_(?:res|resist|resistance)"):
        m = re.fullmatch(pattern, k)
        if m:
            return _resistance(m.group(1))
    return None


def _collect(raw):
    out = {}

    def add(key, value):
        n = _num(value)
        if key and n:
            out[key] = out.get(key, 0.0) + n

    if not isinstance(raw, Mapping):
        return out
    normalized = {_norm(k): v for k, v in raw.items()}
    for k, value in normalized.items():
        if k in METADATA:
            continue
        if k in ("resistances", "resists", "resistance"):
            if isinstance(value, Mapping):
                for el, amount in value.items():
                    add(_resistance(el), amount)
            elif isinstance(value, str):
                for el in re.split(r"[\s,]+", value):
                    add(_resistance(el), 1)
            elif isinstance(value, (list, tuple)):
                for el in value:
                    add(_resistance(str(el)), 1)
            continue
        if k in ("min_dmg", "max_dmg"):
            continue
        canon = _canonical(k)
        if canon:
            add(canon, value)
        elif isinstance(value, (int, float)) and value and not isinstance(k, int):
            add("other:" + k, value)
    weapon_damage = _num(normalized.get("max_dmg")) or _num(normalized.get("min_dmg"))
    add("damage", weapon_damage)
    return {k: v for k, v in out.items() if v}


def _attrs(item):
    return {
        a.key: a.value
        for a in item.attributes.all()
        if not a.category
    }


def _bonuses(attrs):
    stats = attrs.get("stats")
    result = _collect(stats)
    for k, v in _collect(attrs.get("jewel_bonuses")).items():
        result[k] = result.get(k, 0.0) + v

    direct = {k: attrs[k] for k in DIRECT_ATTRS if attrs.get(k) is not None}
    direct_bonuses = _collect(direct)
    direct_bonuses.update(_collect({"resistances": attrs.get("resistances")}))
    # Some items store the same bonus both in stats and directly on the item.
    for k, v in direct_bonuses.items():
        result.setdefault(k, v)

    if isinstance(stats, Mapping) and attrs.get("category") == "weapon":
        tp = _num(stats.get("tp"))
        # Wielded weapons gain a little damage from the tp stored on them.
        if int(tp) // 8 and "damage" not in result:
            result["damage"] = float(int(tp) // 8)
    return {k: v for k, v in result.items() if v}


def item_bonuses(item):
    return _bonuses(_attrs(item))


def _stat_lines(attrs, removing=False):
    lines = []
    for key, value in _bonuses(attrs).items():
        rises = (value > 0) != bool(removing)
        if key in MESSAGES:
            lines.append(MESSAGES[key][0 if rises else 1])
        elif key.startswith("other:"):
            label = re.sub(r"[^a-z0-9 ]", "", key[6:].replace("_", " ")).strip()[:20].strip()
            if label:
                lines.append(("Your %s rises." if rises else "Your %s falls.") % label)
    return lines


def _stored(attrs, names):
    candidates = [attrs]
    if isinstance(attrs.get("stats"), Mapping):
        candidates.append(attrs["stats"])
    for source in candidates:
        for name in names:
            value = source.get(name)
            if isinstance(value, str) and value.strip():
                return [value]
    return []


def _name(item):
    return ansi.parse_ansi(str(item.key), strip_ansi=True).replace("|", "||")


def bracket(item, status):
    return "|g[ %s ]|n: %s." % (_name(item), status)


def equip_text(item, wield=False):
    attrs = _attrs(item)
    lines = _stat_lines(attrs)
    lines += _stored(attrs, FLAVOUR_WIELD if wield else FLAVOUR_WEAR)
    lines.append(bracket(item, "Worn"))
    return "\n".join(lines)


def remove_text(item, message):
    attrs = _attrs(item)
    return "\n".join(_stat_lines(attrs, removing=True) + _stored(attrs, FLAVOUR_REMOVE) + [message])


def summarize(caller, items):
    if not items:
        return
    names = [_name(i) for i in items]
    joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    caller.msg("You wear %s." % joined)
