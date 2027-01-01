"""Additional gear and god procs, physical vulnerability, and hexing warlock foes."""

import importlib
import random
import re
import time
from collections.abc import Mapping

from world import combat_support as S

COOLDOWN = 3.0
_usage = {}
_adaptive = {"value": 1.0}


def _i(v):
    return S._i(v)


def _count(k):
    _usage[k] = _usage.get(k, 0) + 1


def equipped(char):
    return [o for o in char.contents if o.db.worn_slot or o.db.wielded]


def _words(item):
    return set(re.findall(r"[a-z]+", (str(item.key or "") + " " + str(item.db.worn_slot or "")).lower()))


def kind(item):
    custom = str(item.db.gear_blessing or "").lower()
    if custom in ("talisman", "cloak", "armor", "mask", "greedy", "weapon"):
        return custom
    w = _words(item)
    if w & {"talisman", "amulet", "pendant"}:
        return "talisman"
    if w & {"cloak", "cape", "mantle"}:
        return "cloak"
    if w & {"mask"}:
        return "mask"
    if w & {"breastplate", "cuirass", "chestplate", "mail"}:
        return "armor"
    if w & {"ring", "band"} and (w & {"meditation", "greedy", "leech"} or item.db.cursed):
        return "greedy"
    if item.db.wielded and (w & {"knuckles", "gauntlets", "cestus"}):
        return "weapon"
    return None


def magical(item):
    db = item.db
    if db.gear_blessing or db.magic or db.caster_proc:
        return True
    for src in (db.stats, db.jewel_bonuses):
        if isinstance(src, Mapping) and src:
            return True
    return False


def stun_resistance(obj):
    """Resistance between 0 and 1. Accepts fractions or percentages."""
    if obj is None or not hasattr(obj, "db"):
        return 0.0

    def norm(v):
        try:
            f = float(v or 0)
        except (TypeError, ValueError):
            return 0.0
        return f / 100.0 if f > 1 else max(0.0, f)

    total = norm(obj.db.stun_resistance)
    if not obj.db.is_monster:
        for item in equipped(obj):
            total += norm(item.db.stun_resistance)
            for src in (item.db.stats, item.db.jewel_bonuses):
                if isinstance(src, Mapping):
                    total += norm(src.get("stun_resistance", src.get("stun_resist", 0)))
        try:
            from world import ashen_fist as AF
            if AF.current_stance(obj) == "toad":
                total += 0.20
        except Exception:
            pass
    return max(0.0, min(1.0, total))


def _damage(char, target, amount):
    from world import combat
    dmg = max(1, int(round(float(amount) * float(_adaptive["value"]))))
    target.db.hp = max(0, _i(target.db.hp) - dmg)
    from world import caster_procs
    caster_procs.record_bonus(char, target, dmg)
    return dmg


def _cost_hp(char, pct):
    hp = _i(char.db.hp)
    cost = min(max(0, hp - 1), max(1, int(round(_i(char.db.max_hp) * pct))))
    char.db.hp = hp - cost
    return cost


def _cost_pool(char, pool, pct):
    cur = _i(getattr(char.db, pool))
    mx = _i(getattr(char.db, "max_" + pool))
    cost = min(cur, max(1, int(round(mx * pct)))) if mx else 0
    setattr(char.db, pool, cur - cost)
    return cost


def physical_mark(char, target, rng, out):
    candidates = []
    for item in equipped(char):
        w = _words(item)
        if item.db.gear_vulnerability or (
            magical(item) and (w & {"leg", "legs", "greaves", "tassets", "bracer", "bracers"})
        ):
            candidates.append(item)
    if not candidates or rng.random() >= 0.20:
        return
    item = candidates[rng.randrange(len(candidates))]
    from world import ashen_martial as AM
    try:
        from world import ashen_fist as AF
        resist = 0.25 + 0.50 * AF.boss_resist(target)
    except Exception:
        resist = 0.25
    if rng.random() < resist:
        out.append("%s deflects the marking blow." % AM.name(target))
        return
    target.ndb.holm_physical_vuln = time.time() + 9
    out.append("|Y%s is open to physical blows.|n" % AM.name(target))
    _count("vulnerability")


def trigger(char, target, amount, spell=False, rng=None, defer=False):
    """Roll complementary gear and god procs. Returns True if the target died."""
    from world import combat
    rng = rng or random
    if target is None or getattr(target, "pk", None) is None or _i(target.db.hp) <= 0:
        return False
    if not combat.is_monster(target) or float(amount or 0) <= 0:
        return False
    from world import combat_prose
    if combat_prose.is_stompable_roach(target):
        return False
    now = time.time()
    if now - float(char.ndb.holm_blessing_at or 0) >= COOLDOWN or not char.ndb.holm_blessing_at:
        options = []
        for item in equipped(char):
            k = kind(item)
            if not k or not magical(item):
                continue
            # Caster talismans also use this random proc, replacing the fixed one.
            options.append((item, k))
        marked_gear = any(
            o.db.gear_vulnerability or (magical(o) and (_words(o) & {"leg", "legs", "greaves", "tassets", "bracer", "bracers"}))
            for o in equipped(char)
        )
        if options or marked_gear:
            char.ndb.holm_blessing_at = now
        out = []
        if not spell and marked_gear:
            physical_mark(char, target, rng, out)
        for item, k in options:
            if target.pk is None or _i(target.db.hp) <= 0:
                break
            if rng.random() < 0.20:
                _count(k)
                base = float(amount)
                dmg = 0
                if k == "talisman":
                    if rng.random() < 0.65:
                        healed = S.restore(char, "hp", max(1, int(round(_i(char.db.max_hp) * 0.08))))
                        out.append("|GYour %s warms with renewed life.|n" % _label(item, "talisman"))
                        if healed:
                            out.append("You recover %d HP." % healed)
                    else:
                        char.ndb.holm_darkness = 1
                        paid = _damage(char, target, base * 0.65)
                        dmg = paid
                        out.append("|mYour %s swallows the daylight.|n" % _label(item, "talisman"))
                        out.append("Your next physical hit is weaker.")
                elif k == "cloak":
                    dmg = _damage(char, target, base * 0.35)
                    if item.db.cloak_spiders_next:
                        item.db.cloak_spiders_next = False
                        out.append("|mYour cloak bursts into spiders!|n")
                        out.append("|mThe spiders bite your foe.|n")
                    else:
                        item.db.cloak_spiders_next = True
                        S.restore(char, "hp", max(1, dmg // 2))
                        out.append("Your cloak draws a |YVIOLET|n stream of life.")
                elif k == "armor":
                    dmg = _damage(char, target, base * 0.35)
                    out.append("Breastplate |WFLASHES|n, firing a bolt.")
                elif k == "mask":
                    if rng.random() < 0.5:
                        S.apply(char, "mask", ("armor",), 12, announce=True)
                        out.append("|YA small wyrm curls from your mask.|n")
                    else:
                        dmg = _damage(char, target, base * 0.40)
                        out.append("|RYour mask sneezes a gout of fire!|n")
                elif k == "greedy":
                    allies = [m for m in S.party(char) if m != char and m.location == char.location and _i(m.db.hp) > 0 and _i(m.db.ep) > 0]
                    payer = allies[0] if allies else char
                    paid = _cost_pool(payer, "ep", 0.03)
                    S.restore(char, "sp", max(1, paid))
                    dmg = _damage(char, target, base * 0.55)
                    if payer != char:
                        out.append("|yYour greedy ring borrows an ally's breath.|n")
                        payer.msg("|y%s's ring borrows your breath.|n" % char.key)
                    else:
                        out.append("|yYour greedy ring borrows your breath.|n")
                elif k == "weapon":
                    _cost_hp(char, 0.02)
                    dmg = _damage(char, target, base * 0.70)
                    out.append("|RYour knuckles blaze. Ouch.|n")
                if dmg:
                    out.append("Your gear deals %d damage." % dmg)
        for line in out:
            send_blessing(char, line)
        if _i(target.db.hp) <= 0:
            if not defer:
                combat.monster_died(char, target, via_spell=spell)
            return True

    if divine(char, target, amount, spell=spell, rng=rng, defer=defer):
        return True
    return False


BLESSING_LINES = (
    ("warms with renewed life", "talisman life"),
    ("swallows the daylight", "talisman darkness"),
    ("bursts into spiders", "cloak spiders"),
    ("draws a", "cloak drain"),
    ("breastplate", "breastplate bolt"),
    ("wyrm curls", "mask wyrm"),
    ("mask sneezes", "mask fire"),
    ("greedy ring", "greedy ring"),
    ("knuckles blaze", "knuckles blaze"),
)


def send_blessing(char, line):
    from world import combat_output as O
    text = O.plain(line)
    for marker, short in BLESSING_LINES:
        if marker in text:
            if short not in ("breastplate bolt", "cloak drain"):
                words = {
                    "talisman life": ("renewed life", "RENEWED LIFE"),
                    "talisman darkness": ("daylight", "DAYLIGHT"),
                    "cloak spiders": ("spiders", "SPIDERS"),
                    "mask wyrm": ("wyrm", "WYRM"),
                    "mask fire": ("fire", "FIRE"),
                    "greedy ring": ("breath", "BREATH"),
                    "knuckles blaze": ("blaze", "BLAZE"),
                }
                word, cap = words[short]
                line = text.replace(word, "|Y" + cap + "|n", 1)
            else:
                line = line
            O.emit(char, "blessing:" + short, short, line)
            return
    if "is open to physical blows." in text:
        line = text.replace("open to physical blows", "|YEXPOSED|n")
        O.emit(char, "blessing:physical mark", "physical mark", line)
        return
    char.msg(line)


def _label(item, fallback):
    w = str(item.key or "").lower().split()
    for x in ("talisman", "amulet", "pendant"):
        if x in w:
            return x
    return fallback


def divine(char, target, amount, spell=False, rng=None, defer=False):
    from world import combat, pantheon
    rng = rng or random
    god = pantheon.primary_god(char)
    if not god:
        return False
    now = time.time()
    last = float(char.ndb.holm_divine_at or 0)
    if last and now - last < 6.0:
        return False
    dev = pantheon.devotion(char, god)
    chance = min(0.20, 0.10 + max(0, dev) / 1000.0)
    if rng.random() >= chance:
        return False
    char.ndb.holm_divine_at = now
    roll = rng.random()
    _count("divine")
    if roll < 0.35:
        S.restore(char, "hp", max(1, int(round(_i(char.db.max_hp) * 0.05))))
        S.restore(char, "ep", max(1, int(round(_i(char.db.max_ep) * 0.05))))
        char.msg("|WYour god lends you a warm blessing.|n")
        S.apply(char, "divine", ("str", "hpr"), 15)
    elif roll < 0.70:
        if spell or _i(char.db.max_sp) > 0:
            char.ndb.holm_divine_instant = True
            char.msg("|WYour god hurries your next chant.|n")
        else:
            S.apply(char, "divine", ("crit",), 15, announce=False)
            char.msg("|WYour god points out a weak spot.|n")
    else:
        _cost_hp(char, 0.03)
        dmg = _damage(char, target, float(amount) * 0.80)
        char.msg("|mYour god takes a tithe in blood.|n")
        char.msg("Divine strike: %d." % dmg)
        if _i(target.db.hp) <= 0:
            if not defer:
                combat.monster_died(char, target, via_spell=spell)
            return True
    return False


def guarded(char, dmg, attacker=None, rng=None):
    if dmg <= 0:
        return dmg
    import random as _random
    from world import combat_output as O
    rng = rng or _random
    mult = 1.0
    if char.db.holm_support and S.active(char, "mask"):
        mult *= 0.85
    dmg = max(1, int(round(dmg * mult))) if mult != 1.0 else dmg

    defensive = [(o, kind(o)) for o in equipped(char)
                 if kind(o) in ("mask", "armor", "cloak") and magical(o)]
    now = time.time()
    cloak_drained = False
    for item, k in defensive:
        if float(char.ndb.holm_immunity_at or 0) <= now and (
            item.db.damage_immunity or rng.random() < 0.05
        ):
            if item.db.damage_immunity and rng.random() >= 0.12:
                continue
            char.ndb.holm_immunity_at = now + 30.0
            char.ndb.holm_last_immune = True
            _count("immunity")
            O.emit(char, "gear:immunity", "immunity ward",
                   "Your gear raises a |YWARDED|n shell. You feel nothing.")
            return 0
        if k == "cloak" and not cloak_drained and rng.random() < 0.15:
            if attacker is not None and getattr(attacker, "pk", None) is not None and _i(attacker.db.hp) > 1:
                if int(char.db.hp or 0) < int(char.db.max_hp or 0):
                    drain = min(_i(attacker.db.hp) - 1, max(1, int(dmg)))
                    healed = S.restore(char, "hp", drain)
                    if healed:
                        attacker.db.hp = _i(attacker.db.hp) - healed
                        _count("cloak drain")
                        O.emit(char, "gear:cloak drain", "cloak drain",
                               "Your cloak siphons a |YVIOLET|n thread of life.")
                        char.msg("You recover %d HP." % healed)
                        cloak_drained = True
    return dmg


def melee(char, target, dmg):
    if char.ndb.holm_melee_proc_round and char.ndb.holm_melee_proc_round == (int(char.ndb.combat_round or 0) + 1):
        return
    char.ndb.holm_melee_proc_round = int(char.ndb.combat_round or 0) + 1
    trigger(char, target, dmg, spell=False, defer=True)


# ---------------------------------------------------------------- warlocks
WARLOCK_WORDS = {"warlock", "warlocks", "witch", "witches", "hexer", "sorcerer", "sorceress"}


def is_warlock(mob):
    if mob is None or not hasattr(mob, "db"):
        return False
    kit = str(mob.db.mob_kit or "").lower()
    if kit:
        return kit == "warlock"
    if _i(mob.db.level) < 6 or mob.db.companion_growth or mob.db.city_guard:
        return False
    words = set(re.findall(r"[a-z]+", (str(mob.key or "") + " " + str(mob.db.short_name or "")).lower()))
    return bool(words & WARLOCK_WORDS)


def broom(mob, rng=None):
    from world import high_combat
    if high_combat.uses_defence(mob):
        mob.ndb.holm_last_avoid = high_combat.avoid_attack(mob, rng)
        return bool(mob.ndb.holm_last_avoid)
    if not is_warlock(mob):
        return False
    rng = rng or random
    from world import ashen_martial as AM
    if AM.helpless(mob):
        return False
    if rng.random() < 0.20:
        _count("broom")
        return True
    return False


def warlock_turn(char, mob, lines, rng=None):
    """Run a warlock special. True means the monster used its whole turn."""
    if not is_warlock(mob) or _i(mob.db.hp) <= 0 or _i(char.db.hp) <= 0:
        return False
    rng = rng or random
    from world import ashen_martial as AM
    t = AM.name(mob)
    cd = _i(mob.ndb.holm_scream_cd)
    if cd > 0:
        mob.ndb.holm_scream_cd = cd - 1
    roll = rng.random()
    if roll < 0.20 and cd <= 0:
        mob.ndb.holm_scream_cd = 3
        _count("scream")
        lines.append("|c%s lets out a freezing shriek.|n" % t)
        immune = _i(char.ndb.holm_freeze_immune)
        if immune or rng.random() < stun_resistance(char) or char.ndb.holm_frozen:
            lines.append("You resist the freezing shriek.")
        else:
            char.ndb.holm_frozen = 1
            lines.append("|c%s|n" % "You turn grey and freeze stiff.")
            AM.interrupt_player(char)
        return True
    if roll < 0.40:
        low = max(1, _i(mob.db.dmg_min) or 1)
        high = max(low, _i(mob.db.dmg_max) or low)
        from world import monster_grading, high_combat
        dmg = max(1, int(round((low + high) / 2.0 * 0.35)))
        cap = monster_grading.monster_hit_cap(mob.db.level)
        if cap is not None:
            dmg = min(dmg, max(1, cap // 3))
        dmg = high_combat.incoming(char, dmg)
        dmg = AM.reduce_incoming(char, dmg, [])
        # The extra wand blast leaves at least 1 HP; the normal attack follows.
        dmg = min(dmg, max(0, _i(char.db.hp) - 1))
        if dmg > 0:
            char.db.hp = _i(char.db.hp) - dmg
            lines.append("|m%s's wand spits a blast (%d).|n" % (t, dmg))
            _count("wand")
    return False


def absorb_player_freeze(char):
    if char.ndb.holm_freeze_immune:
        char.ndb.holm_freeze_immune = max(0, _i(char.ndb.holm_freeze_immune) - 1)
    if char.ndb.holm_frozen:
        char.ndb.holm_frozen = 0
        char.ndb.holm_freeze_immune = 2
        return ["You thaw out. That was unpleasant."]
    return None


def martial_defender(char):
    return any(g in ("Ashen Fist", "Nightblade", "Ironbound", "Sylvan Warden") for g in
               ([char.db.char_class] + list(char.db.main_guilds or [])))


def defence_line(char, mob):
    from world import ashen_martial as AM
    t = AM.name(mob).lower()
    choices = [
        "You block %s with two fingers." % t,
        "You block %s with four fingers." % t,
        "Your forearm deflects %s." % t,
        "You swipe %s aside with your forearm." % t,
        "You shift right of %s." % t,
        "You leap over %s's strike." % t,
        "You tumble away from %s." % t,
        "You split and drop under %s." % t,
    ]
    line = random.choice(choices)
    if len(line) > 36:
        line = random.choice(("You block it with two fingers.", "Your forearm deflects the blow."))
    return line


def _lever(value=None):
    if value is not None:
        _adaptive["value"] = max(0.5, min(1.5, float(value)))
    return _adaptive["value"]


def register_adaptive():
    try:
        director = importlib.import_module("world.adaptive_world")
    except ModuleNotFoundError as exc:
        if exc.name != "world.adaptive_world":
            raise
        return
    director.register_signal("gear_blessings_usage", lambda: dict(_usage), description="Gear, god and warlock procs.")
    director.register_lever("gear_blessings_damage", _lever,
                            reset_handler=lambda: _adaptive.update(value=1.0),
                            description="Damage from gear and god procs.")


ADAPTIVE_FEATURES = {
    "gear_blessings": {
        "signal": lambda: dict(_usage),
        "lever": _lever,
        "description": "Gear, god and warlock procs.",
    }
}
