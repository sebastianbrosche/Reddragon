"""Dog collars, naming and hunger for loyal street dogs (Sebastian 29 Dec 2026)."""

import random
import re
import time

from world import dog_companion as dc

HUNGER_SECONDS = 300
HUNGER_INTERVAL = (90, 120)

COLLAR_LINES = (
    "Sisong crouches and scratches the dog's ears. 'Every good dog needs a name. Here.' She hands you a leather collar. 'I like this one better than you already. Do not tell it.'",
    "Sisong kneels and coos at your dog. 'Who is a lovely creature? You are. Not you, the other one.' She hands you a leather collar. 'Now write a name on it.'",
    "Sisong abandons her scales to hug your dog. 'This dog rescued you, did it? Thought so.' She hands you a leather collar. 'Give the poor thing a name.'",
    "Sisong beams and rubs your dog's belly. 'A dog! Finally, a customer with manners.' She hands you a leather collar. 'Every good dog needs a name.'",
    "Sisong lets your dog lick her hand and smiles. 'Best thing you have brought me, and I do mean ever.' She hands you a leather collar. 'Put a name on it.'",
    "Sisong hurries out from behind her table. 'Come here, sweet thing.' She scratches the dog's chin and hands you a leather collar. 'Choose a name worthy of it. So, nothing like yours.'",
    "Sisong lowers her voice. 'I do not give things away. Except to dogs.' She hands you a leather collar. 'Name your friend. Try to spell it right.'",
    "Sisong strokes your dog's back. 'Look at that face. So much kinder than my brother's.' She hands you a leather collar. 'Write a name on it. Careful, the dog is watching.'",
    "Sisong gasps. 'You have a dog!' She pets it with both hands, then hands you a leather collar. 'There. Now we just need a name. Can you manage that?'",
    "Sisong crouches to greet your dog. 'Hello, handsome. Or hello, beautiful. Either works.' She hands you a leather collar. 'Pick a name and write it down.'",
    "Sisong checks your dog over and nods approvingly. 'Healthy, loyal, and somehow stuck with you.' She hands you a leather collar. 'Give it a name, at least.'",
    "Sisong looks at your dog with pure adoration. 'I would trade Gnosis for this dog in a heartbeat.' She hands you a leather collar. 'Every good dog needs a name. Here.'",
    "Sisong pats your dog's head. 'What a sweetheart.' She glances at you. 'Take notes.' She hands you a leather collar. 'Write the dog a name.'",
    "Sisong lets the dog sniff her sleeve. 'Good judge of character.' She hands you a leather collar. 'Name it something nice. It has earned that much.'",
    "Sisong sits on the floor with your dog. 'Ignore me, I am busy.' She eventually hands you a leather collar. 'There is your collar. The name is your job.'",
    "Sisong tickles your dog behind the ears. 'Oh, I keep these for friends like you.' She hands you a leather collar. 'The dog is the friend, in case that was unclear.'",
    "Sisong smiles at your dog. 'Who needs a name? This one does.' She hands you a leather collar. 'Go on, then.'",
    "Sisong kneels beside your dog. 'Lovely paws. Lovely nose. Excellent company.' She hands you a leather collar. 'I am talking about the dog. Write its name here.'",
    "Sisong scratches your dog's back and sighs happily. 'This is why I open in the morning.' She hands you a leather collar. 'Name the dog. No pressure. Some pressure.'",
    "Sisong welcomes your dog with open arms. 'There you are!' She hands you a leather collar almost as an afterthought. 'Write a name on it. The dog deserves one.'",
    "Sisong ruffles your dog's fur. 'A fine animal. Gnosis could learn loyalty from it.' She hands you a leather collar. 'Every good dog needs a name. Here.'",
)

# Written to the owner. {you} and {your} become the owner's name for other people.
HUNGRY_LINES = (
    "{d} whines and stares at {your} pack.",
    "{d} howls. Nothing edible answers.",
    "{d} scratches {your} leg and looks pointedly hungry.",
    "{d} sniffs around for food. The floor offers nothing.",
    "{d} rests its head against {your} pack. Still waiting.",
    "{d} lets out a long, wounded whine.",
    "{d} sniffs {your} pockets twice to be sure.",
    "{d} scratches the ground, hoping dinner is buried there.",
    "{d} howls at the ceiling. The ceiling remains unmoved.",
    "{d} licks its lips and watches {your} every move.",
    "{d} nudges {your} pack with its nose.",
    "{d} whimpers as if no meal had ever existed.",
    "{d} follows an imaginary smell in a circle.",
    "{d} scratches {your} leg again. Persistence is its only plan.",
    "{d} sits down and stares. The stare means food.",
    "{d} sniffs under everything that might hide a crumb.",
    "{d} howls once more, in case {you} missed the first one.",
    "{d} puts a paw on {your} pack. A polite request, apparently.",
    "{d}'s stomach growls louder than {d} usually does.",
    "{d} sighs heavily and lies across {your} feet.",
    "{d} sniffs the air for corpses. None so far.",
    "{d} whines, then licks an empty patch of ground.",
    "{d} noses {your} hand, searching for scraps.",
    "{d} scratches at {your} leg and whines for emphasis.",
)

GRUMPY_LINES = (
    "Sisong looks up. 'Oh, there you are.' She sees the bare neck of your dog and frowns. 'Wait. No name yet? I gave you a collar.'",
    "Sisong crosses her arms. 'The collar I gave you. Where is it? In your pack. Not on the dog. Lovely.'",
    "Sisong scratches your dog and glares at you. 'Still no name. This poor creature deserves better.'",
    "Sisong sighs. 'I give you one free thing in my whole life and you leave it in your pack.'",
    "Sisong pets the dog, then turns to you, grumpy. 'Name. Collar. Dog. It is not complicated.'",
    "Sisong narrows her eyes. 'Did you lose the pen, or the will to live?'",
    "Sisong says: 'Your dog still has no name. I am judging you. Silently. Mostly.'",
    "Sisong mutters: 'Even Gnosis named his goose.'",
    "Sisong taps the counter. 'The collar. On the dog. With a name. Today.'",
    "Sisong kneels by your dog. 'He forgot about you, did he? I did not.'",
    "Sisong looks grumpy. 'That collar cost me nothing and you still wasted it.'",
    "Sisong shakes her head. 'A nameless dog and a careless owner. Classic.'",
    "Sisong says: 'I see the collar sticking out of your pack. I see everything.'",
    "Sisong frowns at you. 'You had one job. One small, dog shaped job.'",
    "Sisong whispers to the dog. 'Bite him until he names you.'",
    "Sisong sniffs. 'No name yet. I would have named it three times by now.'",
    "Sisong rolls her eyes. 'If you cannot think of a name, call it Better Than You.'",
    "Sisong grumbles: 'Write a name on that collar before I adopt it.'",
    "Sisong says: 'Oh, there you are. Still unnamed, the dog. And you, unforgiven.'",
    "Sisong eyes your pack. 'That collar is not a souvenir.'",
    "Sisong pets the dog with exaggerated sympathy. 'Poor nameless thing.'",
)

PROFANITY_EXACT = {
    "ass", "arse", "asshole", "bastard", "bitch", "bollocks", "cock", "crap",
    "cunt", "dick", "dildo", "fag", "faggot", "fuck", "fucker", "fucking",
    "motherfucker", "nigger", "nigga", "penis", "piss", "porn", "prick",
    "pussy", "rape", "rapist", "shit", "slut", "twat", "vagina", "whore",
    "hitler", "nazi", "fuckoff", "bullshit",
}
PROFANITY_PARTS = ("fuck", "shit", "cunt", "nigger", "whore")

USAGE = "Usage: write <name> on collar, name dog <name>, or collar dog <name>."


def say(char, text):
    from world.formatting import wrap_plain

    lines = []
    for part in str(text).split("\n"):
        lines.extend(wrap_plain(part, 38))
    wrapped = "\n".join(lines)
    char.msg(wrapped)
    return wrapped


def loyal_dogs(char):
    if char is None or char.location is None:
        return []
    return [o for o in char.location.contents if dc.is_loyal(o, char)]


def carried_collar(char):
    for obj in char.contents:
        if obj.db.sisong_dog_collar and obj.db.collar_owner_id == char.id:
            return obj
    return None


def _create_collar(char, text):
    from evennia.utils.create import create_object

    collar = create_object("typeclasses.items.GameItem", key="a leather dog collar", location=char)
    collar.db.category = "misc"
    for alias in ("collar", "dog collar", "leather collar", "leather dog collar"):
        collar.aliases.add(alias)
    collar.db.sisong_dog_collar = True
    collar.db.collar_owner_id = char.id
    collar.db.weight = 0.1
    collar.db.weight_kg = 0.1
    collar.db.value = 0
    collar.db.desc = (
        "A soft leather dog collar from Sisong, with a blank tag. "
        "Write a name on it: write <name> on collar."
    )
    char.db.sisong_collar_given = True
    return say(char, text + "\nWrite a name: write <name> on collar.")


def give_first_collar(char, rng=None):
    """First collar, once per player, when the player is with a loyal dog at Sisong."""
    from world import sisong

    if char is None or char.location is None or char.db.is_monster:
        return None
    if not char.is_typeclass("typeclasses.characters.Character", exact=False):
        return None
    if sisong.sisong_here(char) is None or not loyal_dogs(char):
        return None
    if char.db.sisong_collar_given:
        return None
    rng = rng or random
    return _create_collar(char, rng.choice(COLLAR_LINES))


def request_collar(char):
    """Replacement collar for renaming, or for a lost collar."""
    from world import sisong

    if sisong.sisong_here(char) is None:
        if carried_collar(char):
            return say(char, "You have a leather collar. " + USAGE)
        return say(char, "Sisong, the parts trader, keeps collars.")
    dogs = loyal_dogs(char)
    if not dogs:
        return say(char, 'Sisong says: "Collars are for dogs. Come back with a loyal one."')
    if carried_collar(char):
        return say(char, 'Sisong says: "You already have a collar. Use that one."')
    if not char.db.sisong_collar_given:
        return give_first_collar(char)
    dog = dogs[0]
    if dog.db.companion_name:
        text = ("Sisong pats %s. 'Changing the name already? Dogs remember kindness, "
                "not spelling.' She hands you another leather collar." % dog.db.companion_name)
    else:
        text = "Sisong scratches the dog's ears. 'Another collar. Try to keep this one.' She hands you a leather collar."
    return _create_collar(char, text)


def use_collar(char):
    """use/put collar on dog: the name goes on the tag first."""
    collar = carried_collar(char)
    dogs = loyal_dogs(char)
    if collar is None:
        return say(char, "You have no dog collar. Sisong, the parts trader, keeps collars.")
    if not dogs:
        return say(char, "Your dog is not here to wear it.")
    return say(char, "The tag is blank. Write a name first: write <name> on collar.")


def nag_unnamed(char, rng=None, cooldown=180):
    """Sisong grumbles when you bring the dog back still unnamed."""
    from world import sisong
    if char is None or char.db.is_monster or sisong.sisong_here(char) is None:
        return None
    dogs = loyal_dogs(char)
    if not dogs or not carried_collar(char) or any(d.db.companion_name for d in dogs):
        return None
    now = time.time()
    if now - float(char.db.sisong_nag_at or 0) < cooldown:
        return None
    char.db.sisong_nag_at = now
    rng = rng or random
    return say(char, rng.choice(GRUMPY_LINES) + "\nType: write <name> on collar.")


def validate_name(raw):
    """Return (capitalised name, error)."""
    name = str(raw or "").strip()
    if len(name) >= 2 and name[0] == name[-1] and name[0] in "\"'":
        name = name[1:-1].strip()
    if not (2 <= len(name) <= 16) or not name.isalpha():
        return None, "A dog's name needs 2 to 16 letters, and nothing else."
    low = name.lower()
    if low in PROFANITY_EXACT or any(p in low for p in PROFANITY_PARTS):
        return None, "Sisong would not approve of that name. Choose another."
    return name[0].upper() + name[1:].lower(), None


def name_dog(char, raw):
    dogs = loyal_dogs(char)
    if not dogs:
        say(char, "You have no loyal dog here to name.")
        return False
    name, error = validate_name(raw)
    if error:
        say(char, error)
        return False
    collar = carried_collar(char)
    dogs = sorted(dogs, key=lambda o: bool(o.db.companion_name))
    dog = dogs[0]
    if collar is None:
        if dog.db.companion_name:
            say(char, "%s already has a name. To rename your dog, get a new collar from Sisong. Type collar in her shop." % dog.db.companion_name)
        else:
            say(char, "You need a dog collar. Sisong, the parts trader, keeps collars.")
        return False

    old = dog.db.companion_name
    if old:
        old_alias = str(old).lower()
        aliases = [str(a).lower() for a in dog.aliases.all()]
        if old_alias != name.lower() and old_alias in aliases and dog.db.companion_name_alias_added:
            dog.aliases.remove(old_alias)

    if old and str(old).lower() == name.lower():
        added = bool(dog.db.companion_name_alias_added)
    else:
        existing = [str(a).lower() for a in dog.aliases.all()]
        added = name.lower() not in existing
    dog.db.companion_name = name
    dog.db.companion_name_alias_added = added
    dog.aliases.add(name.lower())
    if "dog" not in [str(a).lower() for a in dog.aliases.all()]:
        dog.aliases.add("dog")
    collar.delete()
    say(char, "You write %s on the collar and buckle it on. %s wags its tail." % (name, name))
    if char.location:
        from world.formatting import wrap_plain
        char.location.msg_contents(
            "\n".join(wrap_plain("%s puts a collar on the dog. Its name is %s." % (char.key, name), 38)),
            exclude=[char, dog],
        )
    register_named_dog_mark(dog, char, name)
    return True


NAMED_DOGS_CONFIG_KEY = "holm_named_dogs_registry"
MAX_NAMED_DOGS = 30
NAMED_DOG_TTL_SECONDS = 14 * 86400


def register_named_dog_mark(dog, owner, name, now=None):
    """Persist a player-named street dog as a lasting world mark, capped and aged out so marks never pile up."""
    try:
        from evennia.server.models import ServerConfig
        ts = time.time() if now is None else float(now)
        raw = ServerConfig.objects.conf(NAMED_DOGS_CONFIG_KEY, default=None)
        entries = list(raw) if isinstance(raw, list) else []
        entries = [
            e for e in entries
            if isinstance(e, dict)
            and (ts - float(e.get("ts", 0))) < NAMED_DOG_TTL_SECONDS
            and int(e.get("dog_id", -1)) != int(getattr(dog, "id", -2))
        ]
        entries.append({
            "dog_id": int(getattr(dog, "id", 0) or 0),
            "name": str(name),
            "owner": str(getattr(owner, "key", "someone")),
            "room_id": int(getattr(getattr(dog, "location", None), "id", 0) or 0),
            "ts": ts,
        })
        if len(entries) > MAX_NAMED_DOGS:
            entries = entries[-MAX_NAMED_DOGS:]
        ServerConfig.objects.conf(NAMED_DOGS_CONFIG_KEY, value=entries)
        dog.db.lasting_impact_dog = True
        dog.db.lasting_impact_ts = ts
        return entries
    except Exception:
        return []


def list_named_dog_marks(now=None):
    """Return active non-expired named street dog marks."""
    try:
        from evennia.server.models import ServerConfig
        ts = time.time() if now is None else float(now)
        raw = ServerConfig.objects.conf(NAMED_DOGS_CONFIG_KEY, default=None)
        entries = [
            e for e in (raw or [])
            if isinstance(e, dict) and (ts - float(e.get("ts", 0))) < NAMED_DOG_TTL_SECONDS
        ]
        return entries[-MAX_NAMED_DOGS:]
    except Exception:
        return []


def mark_fed(dog, now=None):
    if dog is None or not getattr(dog, "pk", None):
        return
    dog.db.companion_last_fed = time.time() if now is None else float(now)


def is_hungry(dog, now=None):
    now = time.time() if now is None else float(now)
    last = dog.db.companion_last_fed
    if last is None:
        # Existing companions get a fresh five minutes when this feature starts.
        last = now
        dog.db.companion_last_fed = last
    return now - float(last) >= HUNGER_SECONDS


def hunger_tick(dog, now=None, rng=None):
    """Called by the existing monster maintenance tick."""
    from evennia.utils import logger

    try:
        now = time.time() if now is None else float(now)
        rng = rng or random
        if int(dog.db.hp or 0) <= 0:
            return False
        owner = dc.owner_of(dog)
        if owner is None or not dc.is_loyal(dog, owner):
            return False
        if not is_hungry(dog, now):
            return False
        if owner.location is None or owner.location != dog.location:
            return False
        last = dog.db.companion_hunger_at
        gap = float(dog.db.companion_hunger_gap or HUNGER_INTERVAL[0])
        if last is not None and now - float(last) < max(HUNGER_INTERVAL[0], gap):
            return False
        if dc.companion_busy(dog):
            return False

        from world.formatting import wrap_plain

        previous = dog.db.companion_hunger_line
        choices = [line for line in HUNGRY_LINES if line != previous]
        line = rng.choice(choices)
        d = dc._dog_name(dog)
        owner_name = owner.key[:1].upper() + owner.key[1:]
        mine = "\n".join(wrap_plain(line.format(d=d, your="your", you="you"), 38))
        theirs = "\n".join(wrap_plain(
            line.format(d=d, your=owner_name + "'s", you=owner_name), 38))
        dog.db.companion_hunger_at = now
        dog.db.companion_hunger_gap = rng.uniform(*HUNGER_INTERVAL)
        dog.db.companion_hunger_line = line
        owner.msg(mine)
        owner.location.msg_contents(theirs, exclude=[owner, dog])
        return True
    except Exception:
        logger.log_trace()
        return False
