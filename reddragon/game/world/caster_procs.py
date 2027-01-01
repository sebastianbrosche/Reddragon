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
    "frost": ("Y", "Your %s breathes BLUE FROST!"),
    "crystal": ("Y", "Your %s focuses a blinding LENS!"),
    "staff": ("Y", "Your %s flashes and SURGES!"),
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
    if custom in ("flame", "charge", "whisper", "frost", "crystal", "staff"):
        return custom
    word = _word(item)
    if word == "crystal":
        return "crystal"
    if word == "staff":
        return "staff" 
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
    if kind == "flame":
        template = "Your %s ignite: GOLDEN FLAMES!"
        if word not in ("greaves", "boots", "slippers", "sandals", "shoes", "gloves"):
            template = "Your %s ignites: GOLDEN FLAMES!"
    if kind == "charge":
        template = "Your %s charges from your spell."
    text = template % word
    return re.sub(r"\b[A-Z]{3,}(?: [A-Z]{3,})*\b", lambda m: "|Y" + m.group(0) + "|n", text)


def on_spell(char, target, amount, spell=None, rng=None):
    """Roll each equipped caster item separately so procs can stack."""
    from world import combat, combat_output as O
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
    triggered = False
    for item in gear:
        if target.pk is None or int(target.db.hp or 0) <= 0:
            break
        kind = kind_of(item)
        charge = int(item.db.caster_charge or 0)
        if kind == "charge":
            if charge >= 2:
                kind = "release"
                item.db.caster_charge = 0
            elif rng.random() < PROC_CHANCE and int(char.db.sp or 0) >= 1:
                char.db.sp = int(char.db.sp or 0) - 1
                # A strong focused cast can add two charges at once.
                state = char.ndb.holm_focus_cast or {}
                adds = 2 if float(state.get("mult") or 1.0) > 1.0 else 1
                adds = min(adds, 2 - charge)
                item.db.caster_charge = charge + adds
                O.emit(char, "ring charge:%s" % _word(item), "%s charge" % _word(item), line("charge", item))
                for _ in range(adds - 1):
                    O.emit(char, "ring charge:%s" % _word(item), "%s charge" % _word(item), line("charge", item))
                _usage[kind] = _usage.get(kind, 0) + adds
                triggered = True
                continue
            else:
                continue
        elif rng.random() >= PROC_CHANCE:
            continue

        triggered = True
        _usage[kind] = _usage.get(kind, 0) + 1
        custom = item.db.caster_proc_text
        text = str(custom) if isinstance(custom, str) and custom.strip() else line(kind, item)
        word = _word(item)
        short = {
            "flame": "golden flames",
            "release": "%s release" % word,
            "whisper": "%s whisper" % word,
            "frost": "blue frost",
            "crystal": "focus crystal",
            "staff": "%s boost" % word,
        }[kind]
        O.emit(char, "caster:%s:%s" % (kind, word), short, text)
        if kind == "whisper":
            mx = int(char.db.max_sp or 0)
            before = int(char.db.sp or 0)
            gain = max(1, int(round(mx * 0.03)))
            after = min(mx, before + gain) if mx else before
            char.db.sp = max(before, after)
            char.msg("You recover %d SP." % (max(before, after) - before))
        share = {
            "flame": 0.30, "release": 0.50, "frost": 0.20, "whisper": 0.10,
            "crystal": 0.40, "staff": 0.45,
        }[kind]
        dmg = max(1, int(round(float(amount) * share * float(_adaptive["value"]))))
        target.db.hp = max(0, int(target.db.hp or 0) - dmg)
        record_bonus(char, target, dmg)
        char.msg("Your %s deals %d damage." % (word, dmg))
        if int(target.db.hp or 0) <= 0:
            char.ndb.caster_proc_at = now
            combat.monster_died(char, target, via_spell=True)
            return True
    if triggered:
        char.ndb.caster_proc_at = now
    return False


def record_bonus(char, target, dmg):
    ctx = char.ndb.holm_spell_proc_context
    if ctx is not None and ctx.get("target") == getattr(target, "pk", None):
        ctx["bonus"] = int(ctx.get("bonus", 0)) + int(dmg)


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
