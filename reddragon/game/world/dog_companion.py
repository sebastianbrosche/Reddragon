"""Combat help from street dogs fed through the existing city ecosystem."""

import random
import re

SWALLOW_CHANCE = 0.5

BITE_LINES = (
    "{d} lunges in and bites {t}{p}.",
    "{d} darts in and nips {t}{p}.",
    "{d} snaps at {t}{p}.",
    "{d} jumps in for a quick bite. It catches {t}{p}.",
    "{d} barges in and chomps {t}{p}.",
    "{d} bites {t}{p}, then steps back.",
    "{d} rushes in and bites {t}{p}.",
    "{d} gives {t} a sharp bite.",
    "{d} joins in with a scrappy bite on {t}.",
    "{d} nips {t}{p}. It looks very pleased.",
    "{d} dives in and bites {t}{p}. Good dog.",
    "{d} charges in and chomps {t}{p}.",
    "{d} grabs {t}{p} with its teeth.",
    "{d} bounds over and bites {t}{p}.",
    "{d} snaps at {t}, then pretends to ignore it.",
    "{d} leaps in and bites {t}{p}.",
    "{d} takes a bite out of the situation. And {t}.",
    "{d} catches {t}{p} off guard with a bite.",
    "{d} nips {t} and barks furiously.",
    "{d} slips in and bites {t}{p}.",
    "{d} lunges at {t}. Its table manners are poor.",
)

BITE_SOFT = (
    "{d} nibbles at {t}.",
    "{d} scratches {t} with a paw.",
    "{d} gives {t} a half-hearted nip.",
    "{d} gums {t}. It counts, technically.",
    "{d} paws at {t}.",
    "{d} nips {t} on the way past.",
    "{d} grazes {t} with its teeth.",
    "{d} tugs at {t} and lets go.",
    "{d} snaps at {t} and barely connects.",
    "{d} gives {t} a quick, polite nibble.",
)

BITE_HARD = (
    "{d} sinks its teeth deep into {t}.",
    "{d} bites down hard on {t} and shakes.",
    "{d} savages {t}.",
    "{d} clamps its jaws on {t} and will not let go.",
    "{d} tears into {t} like a starving wolf.",
    "{d} mauls {t}. Good dog. Terrifying dog.",
    "{d} rips into {t} with a deep growl.",
    "{d} bites {t} hard enough to hear it.",
    "{d} goes for the throat. {T} regrets everything.",
    "{d} crunches into {t}. Something gives way.",
)

SWALLOW_LINES = (
    "{d} swallows {t} whole. It burps. Your fight is over.",
    "{d} eats your enemy. Rude, but effective.",
    "{d} gulps down {t}. No leftovers today.",
    "One bite. {T} is gone. {d} looks innocent.",
    "{d} swallows {t} and licks its lips.",
    "{d} snaps up {t} and swallows. Lunch is served.",
    "{d} eats {t}. Consider the matter closed.",
    "{d} swallows {t} whole. Now it wants a treat.",
    "{d} snaps once. {T} vanishes. So does your fight.",
    "{d} gulps {t} down. It looks around for seconds.",
    "{d} eats {t} without chewing. Show-off.",
    "{d} swallows {t}. Your loot is now dog dinner.",
    "{d} inhales {t} and sits down politely.",
    "{d} eats {t}. It seems very pleased with itself.",
    "{d} swallows {t} in one go. Fight over.",
    "{d} makes a snack of {t}. Nothing remains.",
    "{d} swallows {t}. Not even a receipt left.",
    "{d} gobbles up {t}. It declines to share.",
    "{d} eats {t} and stares innocently at the sky.",
    "{d} swallows {t} whole. Dinner is served.",
    "{d} slurps up {t}. Peace returns.",
    "{d} eats {t}, then begs you for food.",
    "{d} chomps {t}. Gone. Absolutely gone.",
    "{d} swallows {t}. It didn't even say thank you.",
)

FRIENDLY_FLAGS = (
    "is_friendly", "friendly", "is_peaceful", "no_attack", "peaceful",
    "is_shopkeeper", "is_guildmaster", "is_trainer", "is_quest_npc",
    "city_guard", "is_guard", "is_gnosis", "newbie_quest_area",
    "is_pet", "following_char_id", "loyal_to", "owner_id", "summoned",
)

EXTRA_TINY = {
    "hornet", "bee", "mosquito", "flea", "tick", "caterpillar", "insect",
    "centipede", "spiderling", "tadpole",
}


def _tokens(obj):
    db = obj.db
    text = " ".join(str(x or "") for x in (obj.key, db.short_name, db.species)).lower()
    words = set(re.findall(r"[a-z]+", text))
    extra = set()
    for w in words:
        if w == "mice":
            extra.add("mouse")
        if w.endswith("es"):
            extra.add(w[:-2])
        if w.endswith("s"):
            extra.add(w[:-1])
    return words | extra


def is_feedable_dog(obj):
    if obj is None or not hasattr(obj, "db"):
        return False
    db = obj.db
    if db.eco_species == "dog":
        return True
    if not db.is_monster or db.is_undead or db.is_reanimated:
        return False
    text = " ".join(str(x or "") for x in (obj.key, db.short_name, db.monster_id)).lower()
    text = text.replace("_", " ")
    return bool(re.search(r"\b(mongrel|street dog|stray dog)\b", text))


def is_companion(obj):
    try:
        return bool(obj is not None and is_feedable_dog(obj)
                    and (obj.db.following_char_id or obj.db.loyal_to))
    except Exception:
        return False


def is_loyal(dog, char):
    if char is None or not hasattr(dog, "db") or dog.db.following_char_id != char.id:
        return False
    if not is_feedable_dog(dog) or int(dog.db.hp or 0) <= 0:
        return False
    if dog.db.loyal_to == char.id:
        return True
    bonds = dog.db.bond_points or {}
    return int(bonds.get(char.key, 0) or 0) >= 2


def eligible_target(char, dog, target):
    from world import combat

    try:
        if target is None or not target.pk or target == char or target == dog:
            return False
        if not combat.is_attackable_mob(target):
            return False
        if char.location is None or target.location != char.location or dog.location != char.location:
            return False
        db = target.db
        if int(db.hp or 0) <= 0:
            return False
        if target.has_account or target.db_account_id or target.sessions.count():
            return False
        if target.is_typeclass("typeclasses.cityfolk.CityNPC"):
            return False
        if any(getattr(db, flag, False) for flag in FRIENDLY_FLAGS):
            return False
        if db.eco_species == "dog":
            return False
        if db.is_npc and not target.is_typeclass("typeclasses.monsters.Monster"):
            return False
        return True
    except Exception:
        return False


def is_swallowable(target):
    from world import combat_prose, monsters

    db = target.db
    lvl = int(db.level or 1)
    if lvl > 3:
        return False
    for flag in ("is_boss", "sovereign_boss", "is_sovereign_boss", "undercroft_boss",
                 "is_elite", "quest_boss"):
        if getattr(db, flag, False):
            return False
    from world import throne, pantheon
    if throne.is_sovereign_boss(target) or pantheon.is_divine_avatar(target):
        return False
    words = _tokens(target)
    if words & {"giant", "huge", "enormous", "colossal", "gargantuan", "king", "queen",
                "dog", "mongrel", "hound", "cat", "kitten", "ghost", "wraith", "spirit"}:
        return False
    if monsters.is_sentient_monster(target):
        return False
    weight = db.weight_kg
    try:
        weight = float(weight) if weight is not None else None
    except (TypeError, ValueError):
        weight = None
    size = str(db.size or "").lower()
    if size in {"medium", "large", "huge", "gigantic"}:
        return False
    if weight is not None and weight > 5.0:
        return False
    tiny = (set(combat_prose.TINY_CRITTER_WORDS) | EXTRA_TINY) - {"pip", "urchin"}
    if words & tiny:
        return True
    if lvl <= 2:
        if size in {"tiny", "small", "very small"}:
            return True
        if weight is not None and 0 < weight <= 3.0:
            return True
        if words & {"slime", "ooze"} and words & {"small", "tiny", "little", "wobbly", "mini"}:
            return True
    return False


def bite_range(dog):
    from world.monster_grading import monster_damage_for_level, monster_hit_cap
    lvl = dog_level(dog)
    if lvl <= 1:
        low, high = 1, 2
    else:
        low, high = monster_damage_for_level(lvl)
    # Sebastian 29 Dec: grows with level, but stays a helper (about 60% of a hit).
    high = max(2, int(round(min(high, monster_hit_cap(lvl)) * 0.6)))
    low = max(1, high // 2)
    return low, high


def bite_damage(dog, rng=None):
    from world.monster_grading import monster_damage_for_level, monster_hit_cap

    rng = rng or random
    low, high = bite_range(dog)
    return rng.randint(low, high)


def _dog_name(dog):
    if dog.db.companion_name:
        return str(dog.db.companion_name)
    if dog.db.eco_species == "dog":
        return "The street dog"
    if "mongrel" in _tokens(dog):
        return "The mongrel"
    return "The dog"


def _target_name(target):
    from world import combat_prose
    name = str(combat_prose.short_combat_name(target) or "foe").replace("|", "")
    if target.attributes.get("proper_name"):
        return name
    if name.lower().startswith(("a ", "an ", "the ")):
        return name
    return "the " + name.lower()


def _remove_contents(obj):
    for item in list(obj.contents):
        _remove_contents(item)
        item.delete()


def combat_assist(char, rng=None):
    """Called once at the end of each existing combat round."""
    from world import anatomy, combat, combat_prose
    from world.formatting import wrap_plain

    rng = rng or random
    if char is None or char.location is None or int(char.db.hp or 0) <= 0:
        return None
    if char.db.is_monster:
        return None
    dogs = [obj for obj in char.location.contents if is_loyal(obj, char)]
    # Count only while a loyal dog is present.
    if not dogs:
        return None

    next_dog = dogs[int(char.ndb.dog_assist_turn or 0) % len(dogs)]
    interval = assist_rounds(next_dog)
    left = char.ndb.dog_assist_rounds
    if left is None:
        left = rng.randint(*interval)
    elif int(left) > interval[1]:
        left = rng.randint(*interval)
    left = int(left) - 1
    if left > 0:
        char.ndb.dog_assist_rounds = left
        return None

    target = char.ndb.combat_target
    if target is None or not combat._alive_foe(char, target):
        # The player already won this round. Start a fresh interval.
        char.ndb.dog_assist_rounds = rng.randint(*interval)
        return None

    index = int(char.ndb.dog_assist_turn or 0) % len(dogs)
    dog = dogs[index]
    char.ndb.dog_assist_turn = index + 1
    char.ndb.dog_assist_rounds = rng.randint(*assist_rounds(dogs[(index + 1) % len(dogs)]))

    if not eligible_target(char, dog, target):
        return None
    mark_participant(dog, target, char)

    d = _dog_name(dog)
    t = _target_name(target)
    cap_t = t[:1].upper() + t[1:]

    if is_swallowable(target) and rng.random() < SWALLOW_CHANCE:
        line = rng.choice(SWALLOW_LINES).format(d=d, t=t, T=cap_t)
        wrapped = "\n".join(wrap_plain(line, 38))
        room = char.location
        from world.dog_collar import mark_fed
        mark_fed(dog)
        _remove_contents(target)
        target.db.hp = 0
        char.msg(wrapped)
        room.msg_contents(wrapped, exclude=[char])
        combat.monster_died(char, target, swallowed=True)
        try:
            from world.puke import maybe_puke
            maybe_puke(dog, t)
        except Exception:
            pass
        return "swallow"

    hp = int(target.db.hp or 0)
    raw = bite_damage(dog, rng)
    dmg = min(hp, raw)
    target.db.hp = hp - dmg
    # Sebastian 29 Dec: no numbers for the dog, the verb shows how hard it hit.
    low, high = bite_range(dog)
    frac = 0.0 if high <= low else (raw - low) / float(high - low)
    pool = BITE_SOFT if frac < 0.34 else (BITE_LINES if frac < 0.8 else BITE_HARD)
    if high <= low:
        pool = BITE_LINES
    line = rng.choice(pool).format(d=d, t=t, T=cap_t, p="")
    char.msg("\n".join(wrap_plain(line, 38)))
    char.location.msg_contents(line, exclude=[char])
    if int(target.db.hp or 0) <= 0:
        combat.monster_died(char, target)
    return "bite"


MAX_LEVEL = 10

# Rounds between companion attacks, by dog level.
ASSIST_ROUNDS = {
    1: (3, 8), 2: (3, 7), 3: (3, 7), 4: (2, 6), 5: (2, 6),
    6: (2, 5), 7: (2, 5), 8: (2, 4), 9: (2, 4), 10: (2, 4),
}

CORPSE_LINES = (
    "{d} tears into the {c}.",
    "{d} wolfs down the {c}.",
    "{d} munches happily on the {c}.",
    "{d} starts on the {c} with great enthusiasm.",
    "{d} devours the {c} and licks its nose.",
    "{d} gobbles up the {c}.",
    "{d} tugs a chunk from the {c}, then finishes the rest.",
    "{d} settles down to eat the {c}.",
    "{d} makes short work of the {c}.",
    "{d} sniffs the {c} and digs in.",
    "{d} gnaws on the {c} until nothing is left.",
    "{d} eats the {c}. It does not offer to share.",
    "{d} chews through the {c} with loud crunching.",
    "{d} helps itself to the {c}.",
    "{d} gulps down the {c} like it never saw food before.",
    "{d} finishes off the {c} and wipes its muzzle on the ground.",
    "{d} takes its time with the {c}. Barely a moment, really.",
    "{d} eats the {c} without asking if it was seasoned.",
    "{d} chomps away at the {c}.",
    "{d} pins the {c} with a paw and eats it.",
    "{d} polishes off the {c} and looks around for more.",
    "{d} drags the {c} aside and eats the whole thing.",
)


def dog_level(dog):
    try:
        return max(1, min(MAX_LEVEL, int(dog.db.level or 1)))
    except (TypeError, ValueError):
        return 1


def assist_rounds(dog):
    return ASSIST_ROUNDS[dog_level(dog)]


def xp_needed(level):
    """Kills needed to go from this companion level to the next.

    Sebastian 29 Dec: at least 20 kills per level, a bit more each level.
    """
    return 20 + 5 * (max(1, int(level)) - 1)


def owner_of(dog):
    from evennia.objects.models import ObjectDB

    cid = dog.db.following_char_id or dog.db.loyal_to
    if cid is None or not str(cid).isdigit():
        return None
    return ObjectDB.objects.filter(id=int(cid)).first()


def companion_busy(dog):
    """True while the dog, or its owner in the same room, is fighting."""
    from world import combat

    room = dog.location
    if room is None:
        return True
    target = dog.ndb.combat_target
    if target is not None and getattr(target, "pk", None) and target.location == room and int(target.db.hp or 0) > 0:
        return True
    owner = owner_of(dog)
    if owner is not None and owner.location == room:
        if combat.in_combat(owner):
            return True
        for foe in list(owner.ndb.engaged_mobs or []):
            if foe is not None and getattr(foe, "pk", None) and foe.location == room and int(foe.db.hp or 0) > 0 and foe.ndb.combat_target == owner:
                return True
    for obj in room.contents:
        if obj == dog:
            continue
        if obj.ndb.combat_target == dog:
            return True
    return False


def heal(dog, amount):
    hp = int(dog.db.hp or 0)
    mx = int(dog.db.max_hp or 0)
    if hp <= 0 or mx <= 0:
        return 0
    new = min(mx, hp + max(0, int(amount)))
    if new != hp:
        dog.db.hp = new
    if new >= mx and dog.db.wound:
        dog.db.wound = None
    return new - hp


def companion_regen_tick():
    """Passive healing, run by the existing five second monster maintenance tick."""
    from evennia.objects.models import ObjectDB
    from evennia.utils import logger
    from world import campfire

    healed = 0
    candidates = ObjectDB.objects.filter(
        db_attributes__db_key__in=["following_char_id", "loyal_to"],
        db_location__isnull=False,
    ).distinct()
    for dog in list(candidates):
        try:
            if not is_companion(dog):
                continue
            hp = int(dog.db.hp or 0)
            mx = int(dog.db.max_hp or 0)
            from world import dog_collar
            if hp > 0:
                dog_collar.hunger_tick(dog)
            if hp <= 0 or mx <= 0 or hp >= mx:
                continue
            if companion_busy(dog):
                continue
            rate = 0.06 if campfire.has_campfire(dog.location) else 0.02
            if dog_collar.is_hungry(dog):
                rate *= 0.5
            # Keep fractions so small dogs heal at the stated rate too.
            total = float(dog.db.companion_regen_frac or 0) + mx * rate
            whole = int(total + 1e-9)
            frac = max(0.0, total - whole)
            if whole:
                heal(dog, whole)
                healed += 1
            if int(dog.db.hp or 0) >= mx:
                frac = 0.0
            dog.db.companion_regen_frac = frac
        except Exception:
            logger.log_trace()
    return healed


def corpse_line(dog, corpse_name, gained):
    from world.formatting import wrap_plain

    line = random.choice(CORPSE_LINES).format(d=_dog_name(dog), c=str(corpse_name).replace("|", ""))
    if gained > 0:
        line += " It regains %d HP." % gained
    return "\n".join(wrap_plain(line, 38))


def mark_participant(dog, target, char):
    parts = dict(target.ndb.dog_participants or {})
    parts[int(dog.id)] = int(char.id)
    target.ndb.dog_participants = parts


def fight_snapshot(char, target, room):
    """Record which dogs took part before the defeated monster is deleted."""
    from evennia.objects.models import ObjectDB

    if char is None or target is None or char.db.is_monster:
        return None
    if is_companion(target) or target.db.eco_species == "dog":
        return None
    if target.ndb.dog_xp_awarded:
        return None
    target.ndb.dog_xp_awarded = True

    dogs = []
    if room is not None and char.location == room:
        dogs = [o for o in room.contents if o != target and is_loyal(o, char)]
    # A dog that already bit this foe still earns XP if it is elsewhere now.
    for dog_id, owner_id in dict(target.ndb.dog_participants or {}).items():
        if int(owner_id) != int(char.id):
            continue
        dog = ObjectDB.objects.filter(id=int(dog_id)).first()
        if dog is not None and dog not in dogs and dog != target and is_loyal(dog, char):
            dogs.append(dog)
    return dogs, max(1, int(target.db.level or 1))


def award_fight_xp(char, snapshot):
    """Give companion XP for a monster defeated by its owner."""
    from world.formatting import wrap_plain

    if not snapshot:
        return []
    dogs, foe_level = snapshot
    dogs = [dog for dog in dogs if dog.pk and is_loyal(dog, char)]
    gained = 1  # one kill; xp_needed counts kills
    try:
        owner_level = max(1, int(char.db.level or 1))
    except (TypeError, ValueError):
        owner_level = 1
    for dog in dogs:
        level = dog_level(dog)
        if level >= MAX_LEVEL:
            dog.db.level = MAX_LEVEL
            dog.db.companion_xp = 0
            continue
        xp = int(dog.db.companion_xp or 0) + gained
        start = level
        # Never above the owner (Sebastian 29 Dec).
        while level < MAX_LEVEL and level < owner_level and xp >= xp_needed(level):
            xp -= xp_needed(level)
            level += 1
            old_max = max(1, int(dog.db.max_hp or 20))
            if not dog.db.companion_base_hp:
                dog.db.companion_base_hp = old_max
            growth = max(6, int(round(int(dog.db.companion_base_hp) * 0.25)))
            dog.db.max_hp = old_max + growth
            dog.db.hp = min(old_max + growth, int(dog.db.hp or 0) + growth)
        if level >= MAX_LEVEL:
            xp = 0
        elif level >= owner_level:
            xp = min(xp, xp_needed(level) - 1)
        dog.db.level = level
        dog.db.companion_xp = xp
        dog.db.companion_growth = True
        if level > start:
            if dog.db.companion_name:
                line = "%s looks tougher. It is now level %d." % (dog.db.companion_name, level)
            else:
                label = _dog_name(dog)[4:]
                line = "Your %s looks tougher. It is now level %d." % (label, level)
            char.msg("\n".join(wrap_plain(line, 38)))
    return dogs


def condition_word(dog):
    hp = int(dog.db.hp or 0)
    mx = max(1, int(dog.db.max_hp or 1))
    if hp <= 0:
        return "dead"
    pct = 100.0 * hp / mx
    if pct >= 100:
        return "healthy"
    if pct >= 75:
        return "scratched"
    if pct >= 50:
        return "hurt"
    if pct >= 25:
        return "wounded"
    return "critical"

def companion_tag(obj):
    # Loyal dog shows (companion of Name) in room lists, Sebastian 29 Dec.
    try:
        if not is_companion(obj):
            return None
        cid = obj.db.following_char_id or obj.db.loyal_to
        from evennia.objects.models import ObjectDB
        owner = ObjectDB.objects.filter(id=int(cid)).first() if str(cid).isdigit() else None
        if owner is None:
            return None
        n = owner.key
        return "companion of %s" % (n[:1].upper() + n[1:])
    except Exception:
        return None
