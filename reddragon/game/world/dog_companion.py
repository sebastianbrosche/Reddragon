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
    "{d} nips {t} and wags its tail.",
    "{d} slips in and bites {t}{p}.",
    "{d} lunges at {t}. Its table manners are poor.",
)

SWALLOW_LINES = (
    "{d} swallows {t} whole. It burps. Your fight is over.",
    "The dog eats your enemy. Rude, but effective.",
    "{d} gulps down {t}. No leftovers today.",
    "One bite. {T} is gone. The dog looks innocent.",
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


def bite_damage(dog, rng=None):
    rng = rng or random
    lvl = max(1, int(dog.db.level or 1))
    low = 1 + (lvl - 1) // 2
    high = 2 + (lvl - 1) // 2
    return rng.randint(low, high)


def _dog_name(dog):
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

    left = char.ndb.dog_assist_rounds
    if left is None:
        left = rng.randint(3, 8)
    left = int(left) - 1
    if left > 0:
        char.ndb.dog_assist_rounds = left
        return None

    target = char.ndb.combat_target
    if target is None or not combat._alive_foe(char, target):
        # The player already won this round. Start a fresh interval.
        char.ndb.dog_assist_rounds = rng.randint(3, 8)
        return None

    index = int(char.ndb.dog_assist_turn or 0) % len(dogs)
    dog = dogs[index]
    char.ndb.dog_assist_turn = index + 1
    char.ndb.dog_assist_rounds = rng.randint(3, 8)

    if not eligible_target(char, dog, target):
        return None

    d = _dog_name(dog)
    t = _target_name(target)
    cap_t = t[:1].upper() + t[1:]

    if is_swallowable(target) and rng.random() < SWALLOW_CHANCE:
        line = rng.choice(SWALLOW_LINES).format(d=d, t=t, T=cap_t)
        wrapped = "\n".join(wrap_plain(line, 38))
        room = char.location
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
    dmg = min(hp, bite_damage(dog, rng))
    target.db.hp = hp - dmg
    pct = int(round(100.0 * dmg / combat._pct_max(target, dmg)))
    part = anatomy.pick_body_part(target, rng=rng)
    line = ""
    if part:
        possessive = combat_prose.possessive(t)
        variants = (
            "%s lunges in and bites %s %s." % (d, possessive, part),
            "%s darts in and nips %s %s." % (d, possessive, part),
        )
        if rng.random() < 0.5:
            line = rng.choice(variants)
    if not line:
        line = rng.choice(BITE_LINES).format(d=d, t=t, p="")
    char.msg("\n".join(wrap_plain(line + " (%d dmg, %d%%)" % (dmg, pct), 38)))
    char.location.msg_contents(line, exclude=[char])
    if int(target.db.hp or 0) <= 0:
        combat.monster_died(char, target)
    return "bite"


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
