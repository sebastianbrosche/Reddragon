"""Caster equipment procs and staff melee lines."""

import random
import re
import time
from collections.abc import Mapping

PROC_CHANCE = 0.25
COOLDOWN = 2.0

CASTER_STATS = {
    "int", "wis", "spr", "sp", "spmax", "sp_max", "spell_power", "spellpower",
    "high_energy_focus", "heal_power", "mana_max", "mana_regen", "intelligence", "wisdom",
}

# kind: (colour, message, short item word)
PROCS = {
    "flame": ("Y", "Your %s belch GOLDEN FLAMES!"),
    "charge": ("m", "Your %s sips your focus."),
    "release": ("m", "Your %s flashes VIOLET SPARKS!"),
    "whisper": ("r", "Your %s mumbles bad advice."),
    "frost": ("c", "Your %s breathes BLUE FROST!"),
}
_usage = {}
_adaptive = {"value": 1.0}


def _word(item):
    words = re.findall(r"[A-Za-z]+", str(item.key or "").lower())
    for w in ("greaves", "boots", "slippers", "sandals", "shoes", "talisman", "amulet",
              "necklace", "pendant", "ring", "circlet", "crown", "hat", "hood", "staff",
              "wand", "orb", "crystal", "robe", "cloak", "gloves", "belt", "bracelet"):
        if w in words:
            return w
    slot = str(item.db.worn_slot or item.db.slot or "").lower()
    if getattr(item.db, "wielded", False):
        return "weapon"
    return {
        "feet": "boots", "left foot": "boots", "right foot": "boots",
        "legs": "greaves", "left leg": "greaves", "right leg": "greaves",
        "neck": "amulet", "amulet": "amulet", "left finger": "ring",
        "right finger": "ring", "finger": "ring", "head": "crown",
        "cloak": "cloak", "torso": "robe",
    }.get(slot, "gear")


def kind_of(item):
    custom = str(item.db.caster_proc or "").lower()
    if custom in ("flame", "charge", "whisper", "frost"):
        return custom
    word = _word(item)
    if word in ("greaves", "boots", "slippers", "sandals", "shoes"):
        return "flame"
    if word == "ring":
        return "charge"
    if word in ("talisman", "amulet", "necklace", "pendant"):
        return "whisper"
    if word in ("staff", "wand", "orb", "crystal", "crown", "circlet", "hat", "hood"):
        return "frost"
    return "flame" if (item.id or 0) % 2 else "frost"


def is_caster_gear(item):
    db = item.db
    if not (db.worn_slot or db.wielded):
        return False
    if db.caster_proc:
        return True
    for source in (db.stats, db.jewel_bonuses):
        if isinstance(source, Mapping):
            for k, v in source.items():
                if str(k).lower() in CASTER_STATS:
                    try:
                        if float(v or 0) > 0:
                            return True
                    except (TypeError, ValueError):
                        pass
    if db.wielded:
        from world import guild_weapons
        return guild_weapons.is_family(item, "staff") or guild_weapons.is_family(item, "wand")
    return bool(db.magic and (db.spellpower or db.spr))


def line(kind, item):
    colour, template = PROCS[kind]
    word = _word(item)
    if kind == "flame" and word not in ("greaves", "boots", "slippers", "sandals", "shoes", "gloves"):
        template = "Your %s belches GOLDEN FLAMES!"
    return "|%s%s|n" % (colour, template % word)


def on_spell(char, target, amount, spell=None, rng=None):
    """Maybe trigger one equipped caster item. Returns True if the target died."""
    from world import combat
    rng = rng or random
    if target is None or getattr(target, "pk", None) is None or int(target.db.hp or 0) <= 0:
        return False
    if not combat.is_monster(target) or float(amount or 0) <= 0:
        return False
    now = time.time()
    last = float(char.ndb.caster_proc_at or 0)
    if now - last < COOLDOWN:
        return False
    gear = [o for o in char.contents if is_caster_gear(o)]
    if not gear:
        return False
    # Charged rings build on every cast, but release only when the shared cooldown allows.
    charged = [o for o in gear if kind_of(o) == "charge"]
    item = None
    kind = None
    for ring in charged:
        sp = int(char.db.sp or 0)
        charge = int(ring.db.caster_charge or 0)
        if charge >= 2:
            item, kind = ring, "release"
            ring.db.caster_charge = 0
            break
        if rng.random() < PROC_CHANCE and sp >= 1:
            char.db.sp = sp - 1
            ring.db.caster_charge = charge + 1
            item, kind = ring, "charge"
            break
    if item is None:
        if rng.random() >= PROC_CHANCE:
            return False
        others = [o for o in gear if kind_of(o) != "charge"]
        if not others:
            return False
        item = others[rng.randrange(len(others))]
        kind = kind_of(item)
    char.ndb.caster_proc_at = now
    _usage[kind] = _usage.get(kind, 0) + 1
    custom = item.db.caster_proc_text
    char.msg(str(custom) if isinstance(custom, str) and custom.strip() else line(kind, item))
    if kind == "charge":
        char.msg("Charge: %d of 2." % int(item.db.caster_charge or 0))
        return False
    if kind == "whisper":
        mx = int(char.db.max_sp or 0)
        before = int(char.db.sp or 0)
        gain = max(1, int(round(mx * 0.03)))
        after = min(mx, before + gain) if mx else before
        char.db.sp = max(before, after)
        char.msg("You recover %d SP." % (max(before, after) - before))
    share = {"flame": 0.30, "release": 0.50, "frost": 0.20, "whisper": 0.10}[kind]
    dmg = max(1, int(round(float(amount) * share * float(_adaptive["value"]))))
    target.db.hp = max(0, int(target.db.hp or 0) - dmg)
    char.msg("Your %s deals %d damage." % (_word(item), dmg))
    if int(target.db.hp or 0) <= 0:
        combat.monster_died(char, target, via_spell=True)
        return True
    return False


def staff(char):
    from world import guild_weapons
    for obj in char.contents:
        if getattr(obj.db, "wielded", False):
            if guild_weapons.is_family(obj, "staff") or guild_weapons.is_family(obj, "wand"):
                return obj
    return None


def staff_line(char, target, prefix, verb=None):
    from world import combat_prose
    if combat_prose.is_stompable_roach(target):
        return None
    item = staff(char)
    if item is None:
        return None
    from world import guild_weapons
    word = "wand" if guild_weapons.is_family(item, "wand") else "staff"
    verb = verb or random.choice(("bonk", "thwack", "whack", "poke", "clobber"))
    foe = str(combat_prose.short_combat_name(target) or "foe")
    phrase = "You %s %s with your %s." % (verb, foe, word)
    if len(phrase) > 36:
        phrase = "You %s %s." % (verb, foe)
    return phrase, verb


def _lever(value=None):
    if value is not None:
        _adaptive["value"] = max(0.5, min(1.5, float(value)))
    return _adaptive["value"]


def _reset():
    _adaptive["value"] = 1.0
    _usage.clear()


ADAPTIVE_FEATURES = {
    "caster_procs": {
        "signal": lambda: dict(_usage),
        "lever": _lever,
        "description": "Damage and recovery from caster equipment procs.",
    }
}


def register_adaptive():
    import importlib
    try:
        director = importlib.import_module("world.adaptive_world")
    except ModuleNotFoundError as exc:
        if exc.name != "world.adaptive_world":
            raise
        return
    director.register_signal("caster_proc_usage", lambda: dict(_usage), description="Caster equipment proc use.")
    director.register_lever("caster_proc_damage", _lever, reset_handler=_reset,
                            description="Damage dealt by caster equipment procs.")
