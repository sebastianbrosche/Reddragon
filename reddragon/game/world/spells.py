"""
Starter spellcasting for Reddragon.

Every adventurer knows four small spells from level 1:

  spark          a low cost arcane bolt at one monster
  fire wave      a searing wave that burns one monster, or every hostile monster in the room
  minor heal     turns spell points into hit points, in or out of combat
  arcane light   a floating mote of pale lantern-light for several minutes

Spell points (SP) scale gently with level, return slowly while out of combat,
and are fully restored when a fallen adventurer wakes in the guild.
"""

import random
import time

BASE_MAX_SP = 40
SP_PER_LEVEL = 6
SP_REGEN_FRACTION = 0.10
SP_REGEN_MIN = 2
ARCANE_LIGHT_SECONDS = 10 * 60
ARCANE_LIGHT_BONUS = 1

SPELLS = {
    "spark": {
        "name": "spark",
        "aliases": ["sparks"],
        "cost": 4,
        "kind": "attack",
        "desc": "A bright bead of arcane force leaps from your fingertips and bursts against one foe.",
    },
    "fire wave": {
        "name": "fire wave",
        "aliases": ["firewave", "fire", "wave", "fw"],
        "cost": 10,
        "kind": "attack",
        "desc": "A rolling sheet of flame sweeps the room, searing your chosen foe or every hostile monster near you.",
    },
    "minor heal": {
        "name": "minor heal",
        "aliases": ["heal", "minorheal"],
        "cost": 6,
        "kind": "heal",
        "desc": "A gentle warmth knits torn flesh and steadies the breath, restoring a portion of your hit points.",
    },
    "arcane light": {
        "name": "arcane light",
        "aliases": ["light", "arcanelight"],
        "cost": 3,
        "kind": "light",
        "desc": "A floating mote of pale lantern-light gathers about you, brightening the dark and sharpening your spells.",
    },
    "sanctify": {
        "name": "sanctify",
        "aliases": ["sanct", "ward"],
        "cost": 8,
        "kind": "ward",
        "desc": "A holy ward settles over you like warm dawn light, softening the blows of your enemies for a time.",
    },
}
SPELL_ORDER = ["spark", "fire wave", "minor heal", "arcane light", "sanctify"]
SANCTIFY_SECONDS = 5 * 60


# ------------------------------------------------------------ spell points
def max_sp_for_level(level):
    return BASE_MAX_SP + SP_PER_LEVEL * (int(level) - 1)


def ensure_sp(char):
    from world.combat import ensure_player_stats

    ensure_player_stats(char)
    level = int(char.db.level or 1)
    expected = max_sp_for_level(level)
    try:
        # Race stat bonus (negative for low INT/WIS races) shifts the floor.
        expected = max(5, expected + int(char.attributes.get("race_sp_bonus") or 0))
    except Exception:
        pass
    if char.db.max_sp is None or int(char.db.max_sp) < expected:
        char.db.max_sp = expected
    if char.db.sp is None:
        char.db.sp = int(char.db.max_sp)
    if int(char.db.sp) > int(char.db.max_sp):
        char.db.sp = int(char.db.max_sp)


def restore_sp(char):
    ensure_sp(char)
    char.db.sp = int(char.db.max_sp)


def regen_sp_tick():
    """Passive SP regeneration for players out of combat, called with HP regen."""
    from world import combat

    now = time.time()
    for obj in combat.ObjectDB_players():
        try:
            if obj.db.max_hp is None:
                continue
            if combat.in_combat(obj):
                continue
            last = obj.ndb.last_combat_time
            if last and now - last < combat.ROUND_SECONDS:
                continue
            ensure_sp(obj)
            sp, mx = int(obj.db.sp), int(obj.db.max_sp)
            if sp < mx:
                obj.db.sp = min(mx, sp + max(SP_REGEN_MIN, int(round(mx * SP_REGEN_FRACTION))))
        except Exception:
            from evennia.utils import logger

            logger.log_trace()


# ------------------------------------------------------------ arcane light
def light_active(char):
    until = char.attributes.get("arcane_light_until")
    if not until:
        return False
    if time.time() >= float(until):
        char.attributes.remove("arcane_light_until")
        return False
    return True


def light_minutes_left(char):
    if not light_active(char):
        return 0
    return max(1, int((float(char.db.arcane_light_until) - time.time() + 59) // 60))


def light_bonus(char):
    return ARCANE_LIGHT_BONUS if light_active(char) else 0


def light_line(looker):
    if looker is not None and getattr(looker, "has_account", False) and light_active(looker):
        return "A floating mote of pale lantern-light drifts beside you, casting a soft glow."
    return ""


# ------------------------------------------------------------ listing
def known_spells(char):
    from world import prestige

    avail = prestige.available(char)
    return [k for k in SPELL_ORDER if k in avail]


def spells_text(char):
    from world import prestige

    ensure_sp(char)
    prestige.ensure(char)
    cls = prestige.char_class(char)
    head = "Spells known by %s (level %d, %s" % (char.key, int(char.db.level), cls)
    if prestige.prestige_rank(char):
        head += ", " + prestige.prestige_label(char)
    lines = [head + "):",
             "Spell Points: %d (%d)" % (int(char.db.sp), int(char.db.max_sp)),
             ""]
    known = known_spells(char)
    for key in known:
        spec = SPELLS[key]
        lines.append("  %-13s %2d SP   %-12s cast %s%s" % (
            spec["name"], prestige.spell_cost(char, key, spec["cost"]), prestige.mastery_tag(char, key), spec["name"],
            " <monster>" if key == "spark" else (" [monster]" if key == "fire wave" else "")))
        lines.append("      %s" % spec["desc"])
    if not known:
        lines.append("  You know no spells in your current calling.")
    lines.append("")
    skills = [k for k in prestige.SKILL_ORDER if prestige.SKILLS[k]["kind"] == "skill" and prestige.knows(char, k)]
    if skills:
        lines.append("Skills: %s" % ", ".join("%s %s" % (k, prestige.mastery_tag(char, k)) for k in skills))
    if prestige.legacies(char):
        lines.append("Prestige Legacies: %s" % prestige.legacy_summary(char))
    lines.append("Spell points return slowly while you rest out of combat. Raise mastery with train <spell>, see all with skills.")
    if light_active(char):
        lines.append("Arcane light: a pale mote still floats beside you (%d minute%s left)." % (
            light_minutes_left(char), "" if light_minutes_left(char) == 1 else "s"))
    return "\n".join(lines)


def find_spell(words):
    """Match the longest spell name or alias at the start of words.

    Returns (spell key, remaining words) or (None, words).
    """
    low = [w.lower() for w in words]
    best = None
    for key, spec in SPELLS.items():
        for name in [spec["name"]] + spec["aliases"]:
            parts = name.split()
            if low[:len(parts)] == parts and (best is None or len(parts) > best[2]):
                best = (key, len(parts), len(parts))
    if best is None:
        # prefix match on a single word, e.g. "spa" for spark
        if low:
            hits = [k for k, spec in SPELLS.items()
                    if any(n.startswith(low[0]) for n in [spec["name"]] + spec["aliases"])]
            if len(set(hits)) == 1:
                return hits[0], words[1:]
        return None, words
    return best[0], words[best[1]:]


# ------------------------------------------------------------ casting
def _room_monsters(char):
    from world import combat

    if not char.location:
        return []
    return [o for o in char.location.contents if combat.is_monster(o)]


def _chant(char, words, flourish):
    char.msg("You begin to chant.")
    char.msg("You finish the chant.")
    char.msg("You mutter the words '%s'" % words)
    char.msg(flourish)


def _room_tell(char, text):
    if char.location:
        char.location.msg_contents(text, exclude=[char])


def _engage(char, target):
    from world import combat

    if combat.is_monster(target) and not (char.ndb.combat_target is target and combat.in_combat(char)):
        combat.start_combat(char, target, announce=False)
        char.msg("You are now fighting %s." % target.tier_name())


def _damage_line(char, target, amount, spell):
    from world import combat

    s = combat.settings(char)
    pct = ""
    if s.get("percent", True):
        pct = " (%d%%)" % int(round(100.0 * amount / max(1, int(target.db.max_hp or 1))))
    num = ("[%2d] " % amount) if s.get("number", True) else ""
    return "%sYou hit %s with your %s.%s" % (num, target.tier_name(), spell, pct)


def _spell_damage(char, low, high):
    from world.combat import weapon_bonus

    level = int(char.db.level or 1)
    return random.randint(low + level, high + 2 * level) + light_bonus(char)


def _scaled(char, amount, key):
    from world import prestige

    return max(1, int(round(amount * prestige.spell_power_mult(char, key))))


def _hit(char, target, amount, spell):
    """Apply spell damage. Returns True if the monster died."""
    from world import combat

    target.db.hp = int(target.db.hp or 0) - amount
    char.msg(_damage_line(char, target, amount, spell))
    if int(target.db.hp) <= 0:
        combat.monster_died(char, target)
        return True
    return False


def _resolve_monster(char, text):
    from commands.targeting import resolve

    pool = _room_monsters(char)
    if not text:
        return None, None, pool
    obj, err, q = resolve(char, text, pool)
    return obj, err, pool


def cast(char, args):
    from world import combat

    ensure_sp(char)
    args = (args or "").strip()
    if not args:
        char.msg("Cast which spell? Usage: cast <spell> [target]. Type spells to see the spells you know.")
        return
    words = args.split()
    if words[0].lower() in ("spell",) and len(words) > 1:
        words = words[1:]
    key, rest = find_spell(words)
    if key is None:
        char.msg("You do not know a spell called '%s'. Type spells to see the spells you know." % " ".join(words))
        return
    spec = SPELLS[key]
    from world import prestige

    if not prestige.knows(char, key):
        char.msg("As %s %s you do not know %s. Type spells to see the spells you know." % (
            "an" if prestige.char_class(char)[0] in "AEIOU" else "a", prestige.char_class(char), spec["name"]))
        return
    target_text = " ".join(rest).strip()
    if target_text.lower().startswith(("at ", "on ")):
        target_text = target_text.split(None, 1)[1] if len(target_text.split(None, 1)) > 1 else ""

    cost = prestige.spell_cost(char, key, spec["cost"])
    if int(char.db.sp) < cost:
        char.msg("You do not have enough spell points to cast %s. It needs %d SP and you have %d. Rest a while out of combat." % (
            spec["name"], cost, int(char.db.sp)))
        return

    if spec["kind"] == "attack":
        _cast_attack(char, key, spec, target_text)
    elif spec["kind"] == "heal":
        _cast_heal(char, spec)
    elif spec["kind"] == "ward":
        _cast_sanctify(char, spec)
    else:
        _cast_light(char, spec)


def _spend(char, spec):
    from world import prestige

    char.db.sp = int(char.db.sp) - prestige.spell_cost(char, spec["name"], spec["cost"])


def _practise(char, key):
    from world import prestige

    prestige.practice(char, key)
    if prestige.knows(char, "spellcraft"):
        prestige.practice(char, "spellcraft", chance=prestige.PRACTICE_CHANCE / 2)


def _sp_note(char):
    return "Spell Points: %d (%d)" % (int(char.db.sp), int(char.db.max_sp))


def _cast_attack(char, key, spec, target_text):
    from world import combat

    target, err, pool = _resolve_monster(char, target_text)
    if err:
        char.msg(err)
        return
    if target_text and target is None:
        char.msg("You see no %s here to cast %s at." % (target_text, spec["name"]))
        return

    if key == "spark":
        if target is None:
            current = char.ndb.combat_target
            if current is not None and combat.is_monster(current) and current.location == char.location:
                target = current
            elif len(pool) == 1:
                target = pool[0]
            elif len(pool) > 1:
                char.msg("Cast spark at which monster? Try: cast spark %s" % (pool[0].db.short_name or pool[0].key))
                return
            else:
                char.msg("There is no monster here to cast spark at. Usage: cast spark <monster>")
                return
        _spend(char, spec)
        _chant(char, "sil ven ori", "A bright spark of arcane force leaps from your fingertips!")
        _room_tell(char, "%s casts spark at %s." % (char.key, target.tier_name()))
        dmg = _scaled(char, _spell_damage(char, 6, 10), "spark")
        _practise(char, "spark")
        died = _hit(char, target, dmg, "spark")
        char.msg(_sp_note(char))
        if not died:
            _engage(char, target)
        return

    # fire wave
    if target_text:
        targets = [target]
    elif pool:
        current = char.ndb.combat_target
        targets = list(pool)
        if current in targets:
            targets.remove(current)
            targets.insert(0, current)
    else:
        char.msg("There is no monster here for your fire wave to burn. Usage: cast fire wave [monster]")
        return
    _spend(char, spec)
    _chant(char, "fieir pahr too", "You make the air CLAP with arcane magic!")
    char.msg("You unleash a terrible wave of fire energy!")
    _room_tell(char, "%s unleashes a terrible wave of fire energy!" % char.key)
    survivors = []
    _practise(char, "fire wave")
    for mon in targets:
        if not combat.is_monster(mon) or mon.location != char.location:
            continue
        dmg = _scaled(char, _spell_damage(char, 9, 14), "fire wave")
        if not _hit(char, mon, dmg, "fire wave"):
            survivors.append(mon)
    char.msg(_sp_note(char))
    if survivors:
        _engage(char, survivors[0])


def _cast_heal(char, spec):
    ensure_sp(char)
    hp, mx = int(char.db.hp), int(char.db.max_hp)
    if hp >= mx:
        char.msg("You are already at full health, so you save your spell points.")
        return
    _spend(char, spec)
    _chant(char, "men sae lor", "A gentle golden warmth gathers in your hands.")
    level = int(char.db.level or 1)
    amount = _scaled(char, random.randint(14, 20) + 2 * level, "minor heal")
    _practise(char, "minor heal")
    healed = min(amount, mx - hp)
    char.db.hp = hp + healed
    char.msg("You feel your wounds close as the warmth spreads through you. You recover %d hit points." % healed)
    char.msg("HP: %d (%d)  %s" % (int(char.db.hp), mx, _sp_note(char)))
    _room_tell(char, "A gentle golden warmth surrounds %s." % char.key)


def _cast_light(char, spec):
    again = light_active(char)
    _spend(char, spec)
    _chant(char, "lue min ael", "A mote of pale lantern-light kindles in the air before you.")
    from world import prestige

    duration = prestige.light_seconds(char, ARCANE_LIGHT_SECONDS)
    char.db.arcane_light_until = time.time() + duration
    _practise(char, "arcane light")
    char.msg("The mote drifts close and circles you slowly, shedding a soft glow that follows wherever you go. "
             "It will stay with you for %d minutes%s." % (max(1, duration // 60), ", renewed" if again else ""))
    char.msg(_sp_note(char))
    _room_tell(char, "A mote of pale lantern-light kindles beside %s." % char.key)


def _cast_sanctify(char, spec):
    from world import prestige

    again = prestige.sanctify_active(char)
    _spend(char, spec)
    _chant(char, "sahnc tee fah", "A warm dawn light gathers above your head.")
    m = prestige.mastery(char, "sanctify")
    duration = int(SANCTIFY_SECONDS * (1.0 + 0.5 * m / 100.0))
    char.db.sanctify_until = time.time() + duration
    _practise(char, "sanctify")
    char.msg("A holy ward settles over you like warm dawn light. It softens the blows of your enemies by %d%% for %d minutes%s." % (
        int(round(prestige.sanctify_reduction(char) * 100)), max(1, duration // 60), ", renewed" if again else ""))
    char.msg(_sp_note(char))
    _room_tell(char, "A warm dawn light settles over %s." % char.key)
