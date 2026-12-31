"""
Blacksmith shared utility guild skills for HOLM (31 Dec 2026).

No archived Islands of Myth detail page exists for Blacksmith, so this
module provides a clean, mechanically real 6-skill smithing progression
wired into the standard ability catalogue and Evennia cooldowns.

No em dashes or en dashes.
"""

import time

from evennia.utils.create import create_object

GUILD = "Blacksmith"

SKILL_LEVELS = {
    "metallurgy": 1,
    "field repair": 2,
    "sharpen blade": 4,
    "reinforce armor": 6,
    "temper steel": 8,
    "masterwork smithing": 10,
}

SKILL_ORDER = list(SKILL_LEVELS)

SKILL_DESCS = {
    "metallurgy": "Inspect the metal, wear, and temper of any weapon or armor.",
    "field repair": "Mend worn gear in the field without visiting a smithy.",
    "sharpen blade": "Hone a weapon for +6% damage for 10 minutes.",
    "reinforce armor": "Rivet and brace armor for +6% guard for 10 minutes.",
    "temper steel": "Permanently temper a weapon or armor piece (up to +3).",
    "masterwork smithing": "Forge a sturdy masterwork blade or shield for gold.",
}


def is_member(char):
    db = getattr(char, "db", None)
    if db is None:
        return False
    fg = str(getattr(db, "freestanding_guild", "") or "")
    if fg == GUILD:
        return True
    fl = getattr(db, "freestanding_levels", None)
    if hasattr(fl, "get") and int(fl.get(GUILD, 0) or 0) > 0:
        return True
    return False


def guild_level(char):
    fl = getattr(getattr(char, "db", None), "freestanding_levels", None)
    if hasattr(fl, "get") and int(fl.get(GUILD, 0) or 0) > 0:
        return int(fl.get(GUILD, 0) or 0)
    return 1 if is_member(char) else 0


def knows_skill(char, skill):
    need = SKILL_LEVELS.get(skill)
    if need is None:
        return False
    return is_member(char) and guild_level(char) >= need


def _find_item(char, query):
    q = (query or "").strip().lower()
    items = [o for o in char.contents if not getattr(o.db, "is_monster", False)]
    if not items:
        return None
    if q:
        for o in items:
            if q in str(o.key).lower():
                return o
        return None
    return items[0]


def _cooldown_ready(char, key, seconds):
    try:
        from evennia.contrib.game_systems.cooldowns import CooldownHandler
        cd = CooldownHandler(char, db_attribute="smith_cooldowns")
        if not cd.ready(key):
            return False, cd.time_left(key)
        cd.add(key, seconds)
        return True, 0
    except Exception:
        return True, 0


def do_metallurgy(char, query=""):
    if not knows_skill(char, "metallurgy"):
        return "You have not learned metallurgy yet (Blacksmith level 1)."
    item = _find_item(char, query)
    if item is None:
        return "Inspect which carried piece of gear?"
    wear = int(getattr(item.db, "wear", 0) or 0)
    temper = int(getattr(item.db, "smith_temper", 0) or 0)
    val = int(getattr(item.db, "value", 0) or 0)
    return "Metallurgy on %s: wear %d, temper +%d, value ~%d gold." % (item.key, wear, temper, val)


def do_field_repair(char, query=""):
    if not knows_skill(char, "field repair"):
        return "You have not learned field repair yet (Blacksmith level 2)."
    item = _find_item(char, query)
    if item is None:
        return "Repair which carried item?"
    ready, left = _cooldown_ready(char, "smith_repair", 30)
    if not ready:
        return "Your tools need %d more seconds." % max(1, int(round(left)))
    wear = int(getattr(item.db, "wear", 0) or 0)
    item.db.wear = max(0, wear - 50)
    return "You hammer out the dents in %s (wear %d -> %d)." % (item.key, wear, int(item.db.wear))


def do_sharpen_blade(char, query=""):
    if not knows_skill(char, "sharpen blade"):
        return "You have not learned sharpen blade yet (Blacksmith level 4)."
    item = _find_item(char, query)
    if item is None:
        return "Sharpen which weapon?"
    item.db.smith_sharpen_until = time.time() + 600
    return "You draw a whetstone along %s (+6%% weapon damage for 10 minutes)." % item.key


def do_reinforce_armor(char, query=""):
    if not knows_skill(char, "reinforce armor"):
        return "You have not learned reinforce armor yet (Blacksmith level 6)."
    item = _find_item(char, query)
    if item is None:
        return "Reinforce which piece of armor?"
    item.db.smith_reinforce_until = time.time() + 600
    return "You tighten the straps and rivets on %s (+6%% guard for 10 minutes)." % item.key


def do_temper_steel(char, query=""):
    if not knows_skill(char, "temper steel"):
        return "You have not learned temper steel yet (Blacksmith level 8)."
    item = _find_item(char, query)
    if item is None:
        return "Temper which item?"
    cur = int(getattr(item.db, "smith_temper", 0) or 0)
    if cur >= 3:
        return "%s is already tempered to +3." % item.key
    ready, left = _cooldown_ready(char, "smith_temper", 120)
    if not ready:
        return "The forge-heat needs %d more seconds." % max(1, int(round(left)))
    item.db.smith_temper = cur + 1
    return "You temper %s cleanly. Its steel holds a +%d edge." % (item.key, cur + 1)


def do_masterwork_smithing(char, query=""):
    if not knows_skill(char, "masterwork smithing"):
        return "You have not learned masterwork smithing yet (Blacksmith level 10)."
    ready, left = _cooldown_ready(char, "smith_masterwork", 300)
    if not ready:
        return "Masterwork smithing needs %d more seconds." % max(1, int(round(left)))
    gold = int(getattr(char.db, "gold", 0) or 0)
    if gold < 50:
        return "Masterwork smithing needs 50 gold in iron and charcoal."
    char.db.gold = gold - 50
    kind = "shield" if "shield" in (query or "").lower() else "blade"
    key = "a masterwork iron %s" % kind
    obj = create_object("typeclasses.objects.Object", key=key, location=char)
    obj.db.category = "armor" if kind == "shield" else "weapon"
    obj.db.smith_temper = 2
    obj.db.value = 60
    obj.db.desc = "Forged by %s with steady hammerwork and no shortcuts." % char.key
    return "You forge %s for 50 gold. Honest steel." % obj.key


def register_abilities(guilds_mod=None):
    if guilds_mod is None:
        from world import guilds as guilds_mod
    for name in SKILL_ORDER:
        if name not in guilds_mod.ALL_ABILITIES:
            entry = {
                "kind": "skill",
                "origin": "freestanding",
                "style": "utility",
                "cost": 0,
                "power": 1.0,
                "desc": SKILL_DESCS.get(name, name.capitalize() + "."),
            }
            guilds_mod.ABILITIES.setdefault(name, dict(entry))
            guilds_mod.ALL_ABILITIES[name] = dict(entry)
            if name not in guilds_mod.ALL_ABILITY_ORDER:
                guilds_mod.ALL_ABILITY_ORDER.append(name)
        guilds_mod.ABILITY_ALIASES.setdefault(name.replace(" ", "_"), name)


def try_use_skill(char, key, target_text=""):
    k = " ".join(str(key or "").lower().replace("_", " ").split())
    if k not in SKILL_LEVELS:
        return False, ""
    if not is_member(char):
        return False, ""
    dispatch = {
        "metallurgy": lambda: do_metallurgy(char, target_text),
        "field repair": lambda: do_field_repair(char, target_text),
        "sharpen blade": lambda: do_sharpen_blade(char, target_text),
        "reinforce armor": lambda: do_reinforce_armor(char, target_text),
        "temper steel": lambda: do_temper_steel(char, target_text),
        "masterwork smithing": lambda: do_masterwork_smithing(char, target_text),
    }
    fn = dispatch.get(k)
    return (True, fn()) if fn else (False, "")
