"""Magic weapon proc (Sebastian 29 Dec 2026).

Every 3 to 5 combat rounds a wielded magic weapon lashes out for an
extra 1 to 6 damage on the current target.
"""
import random

PROC_ROUNDS = (3, 5)
PROC_DAMAGE = (1, 6)

PROC_LINES = (
    "Your {w} flares and bites into {t}.",
    "A pulse of magic runs down your {w} into {t}.",
    "Your {w} hums, then hits {t} on its own initiative.",
    "Your {w} twitches in your hand and finds {t} again.",
    "Something in your {w} wakes up and stabs {t}.",
    "Your {w} glows briefly. {T} does not enjoy it.",
    "A spark leaps from your {w} into {t}.",
    "Your {w} strikes twice. You only swung once.",
    "Your {w} remembers how to fight and reminds {t}.",
    "The old magic in your {w} lands a cheap shot on {t}.",
    "Your {w} crackles and {t} flinches.",
    "Your {w} gets ideas. {T} pays for them.",
    "A ghost of a swing follows yours. It hits {t}.",
    "Your {w} shudders and slices {t} anyway.",
    "The enchantment in your {w} sneezes on {t}. It hurts.",
    "Your {w} lunges ahead of your arm and catches {t}.",
    "Your {w} flickers and {t} gets an extra helping.",
    "Faint runes on your {w} light up. {T} regrets it.",
    "Your {w} sings a sour note and cuts {t}.",
    "Your {w} does the extra work you were too tired for.",
    "A crack of magic from your {w} snaps at {t}.",
    "Your {w} hits {t} with all the grudges of its former owners.",
)


def magic_weapon(char):
    for obj in char.contents:
        if getattr(obj.db, "wielded", False) and str(obj.db.category or "").lower() == "weapon":
            if obj.db.magic or obj.db.weapon_proc:
                return obj
    return None


def proc_tick(char, rng=None):
    """Called once at the end of each completed player combat round."""
    from world import combat
    from world.formatting import wrap_plain
    rng = rng or random
    if char is None or char.location is None or char.db.is_monster:
        return None
    if int(char.db.hp or 0) <= 0:
        return None
    weapon = magic_weapon(char)
    if weapon is None:
        char.ndb.weapon_proc_rounds = None
        return None
    left = char.ndb.weapon_proc_rounds
    if left is None:
        left = rng.randint(*PROC_ROUNDS)
    left = int(left) - 1
    if left > 0:
        char.ndb.weapon_proc_rounds = left
        return None
    char.ndb.weapon_proc_rounds = rng.randint(*PROC_ROUNDS)
    target = char.ndb.combat_target
    if target is None or not combat._alive_foe(char, target):
        return None
    hp = int(target.db.hp or 0)
    dmg = min(hp, rng.randint(*PROC_DAMAGE))
    if dmg <= 0:
        return None
    target.db.hp = hp - dmg
    pct = int(round(100.0 * dmg / combat._pct_max(target, dmg)))
    w = str(weapon.key or "weapon")
    for art in ("a ", "an ", "the "):
        if w.lower().startswith(art):
            w = w[len(art):]
    from world.dog_companion import _target_name
    t = _target_name(target)
    line = rng.choice(PROC_LINES).format(w=w, t=t, T=t[:1].upper() + t[1:])
    from world import combat_output
    words = w.lower().split()
    noun = words[-1] if words else "weapon"
    noun = "".join(ch for ch in noun if ch.isalpha())[:12] or "weapon"
    combat_output.emit(char, "weapon:magic", noun + " magic", line)
    char.msg("Your %s deals %d damage." % (noun, dmg))
    char.location.msg_contents(line, exclude=[char])
    if int(target.db.hp or 0) <= 0:
        combat.monster_died(char, target)
    return dmg
