"""
Collared Town Pets, Scraps Loyalty, Neglect Level Decay, Kill Warning,
and Marked for Death Guard/Bounty System for HOLM.

Rules (Sebastian 30 Dec 2026):
  1. Collared & Named Town Pets (dogs, cats, or any collared animal):
     - Marked persistently: db.collared = True, db.pet_name, db.owner_key,
       db.home_town, db.loyalty_scores, db.last_cared_at.
     - Persist across server reboots (never deleted by ecosystem resets) and
       stay inside town boundaries; if displaced outside town without an
       online owner in the same room, they return home to town.
     - Login auto-follow: ~2 minutes (default 120s) after a player logs in,
       any collared pet whose top loyalty belongs to them trots into their
       room (if in town) and resumes following them.
     - Scraps loyalty: feeding scraps increments loyalty_scores[char.key]
       and shifts preferred owner/follow target to whoever feeds it most.
     - Neglect level decay: if nobody feeds, pets, or adopts a collared pet
       for 7 full days (7 * 86400 s), it loses 1 level per day down to
       level 1 minimum until someone cares for it again.
  2. Kill Warning on Collared Pets:
     - Attacking a collared pet does not start combat immediately. It warns:
       "Are you really sure about that? <PetName> is wearing a collar.
        Type 'kill <target> confirm' (or attack again within 15 seconds)
        if you really mean it."
     - Combat starts only on explicit confirmation or repeat within 15s.
  3. Marked for Death, Hostile Town Guards & Public Bounty:
     - Killing a collared pet sets killer.db.marked_for_death = True,
       records the murdered pet and owner, adds a serious gold bounty
       (5,000g base + 500g * pet_level), broadcasts a public crime notice,
       and makes town guards hunt and attack the killer on sight.
     - Slaying a Marked killer pays the gold bounty to a player slayer (or
       clears it if a guard collects justice), clears marked_for_death, and
       announces that justice was served.
"""

import time

from evennia.objects.models import ObjectDB
from evennia.utils.search import search_object_by_tag

COLLARED_PET_TAG = "collared_town_pet"
MARKED_TAG = "marked_for_death"
MARKED_TAG_CATEGORY = "pet_bounty"

LOGIN_FOLLOW_DELAY = 120.0
NEGLECT_GRACE_SECONDS = 7 * 86400.0
DECAY_STEP_SECONDS = 86400.0
KILL_CONFIRM_WINDOW = 15.0

BASE_BOUNTY_GOLD = 5000
PER_LEVEL_BOUNTY_GOLD = 500

COLLARABLE_ANIMAL_WORDS = frozenset({
    "dog", "mongrel", "hound", "pup", "puppy", "cur",
    "cat", "kitten", "kitty", "tom", "alleycat",
    "wolf", "fox", "ferret", "rabbit", "hare", "pig", "boar",
    "goat", "sheep", "deer", "stag", "pony", "horse",
    "raven", "crow", "owl", "parrot", "hawk", "falcon",
    "bear", "badger", "otter", "raccoon", "monkey", "pet",
})

NON_TOWN_HINTS = (
    "hell", "abyss", "wastes", "lair", "dungeon", "undercroft", "sewer",
    "swamp", "forest", "wilderness", "cavern", "cave", "crypt", "tomb",
    "island", "maw", "crown", "sanctum", "ruins", "spire",
)

TOWN_HINTS = (
    "valenholm", "illium", "town", "city", "square", "street", "road",
    "lane", "alley", "market", "bazaar", "plaza", "tavern", "inn",
    "shop", "guild", "harbor", "harbour", "dock", "cathedral", "temple",
    "gate", "court", "ward", "quarter", "hearth", "fountain", "smithy",
    "butcher", "bakery", "sisong",
)


# ------------------------------------------------------------------ predicates
def is_collared_pet(obj):
    """True for any animal that has been collared and named."""
    if obj is None or not hasattr(obj, "db"):
        return False
    db = obj.db
    if getattr(db, "is_corpse", False) or getattr(obj, "has_account", False):
        return False
    if bool(getattr(db, "collared", False)):
        return True
    if getattr(db, "pet_name", None) or getattr(db, "companion_name", None):
        return True
    try:
        if obj.tags.has(COLLARED_PET_TAG, category=COLLARED_PET_TAG):
            return True
    except Exception:
        pass
    return False


def is_collarable_animal(obj):
    """True for dogs, cats, and other tameable animals (not bosses/undead/players)."""
    if obj is None or not hasattr(obj, "db"):
        return False
    db = obj.db
    if getattr(obj, "has_account", False) or getattr(db, "is_corpse", False):
        return False
    if getattr(db, "is_undead", False) or getattr(db, "is_reanimated", False):
        return False
    if any(getattr(db, f, False) for f in ("is_boss", "sovereign_boss", "is_sovereign_boss", "undercroft_boss", "quest_boss")):
        return False
    if is_collared_pet(obj):
        return True
    if getattr(db, "eco_species", None) in ("dog", "cat"):
        return True
    try:
        from world.dog_companion import is_feedable_dog
        if is_feedable_dog(obj):
            return True
    except Exception:
        pass
    blob = " ".join([
        str(getattr(obj, "key", "") or ""),
        str(getattr(db, "short_name", "") or ""),
        str(getattr(db, "species", "") or ""),
    ] + [str(a) for a in obj.aliases.all()]).lower()
    words = set(blob.replace("_", " ").replace("-", " ").split())
    return bool(words & COLLARABLE_ANIMAL_WORDS)


def pet_display_name(pet):
    """Best display name for a collared pet."""
    if pet is None:
        return "the pet"
    db = getattr(pet, "db", None)
    if db is not None:
        for attr in ("pet_name", "companion_name"):
            val = getattr(db, attr, None)
            if val:
                return str(val)
    return str(getattr(pet, "key", "the pet"))


def is_town_room(room):
    """True when a room is inside a town boundary (Valenholm / Valenholm)."""
    if room is None:
        return False
    db = getattr(room, "db", None)
    if db is not None:
        if getattr(db, "is_town", None) is True:
            return True
        if getattr(db, "is_town", None) is False:
            return False
        if getattr(db, "illium_id", None):
            return True
        zone_blob = " ".join(str(x or "") for x in (
            getattr(db, "zone", ""),
            getattr(db, "area", ""),
            getattr(db, "region", ""),
        )).lower()
        if any(bad in zone_blob for bad in NON_TOWN_HINTS):
            return False
        if any(good in zone_blob for good in ("valenholm", "illium", "town", "city", "capital")):
            return True
    try:
        if room.tags.has("adv_guild_entrance", category="iom_id"):
            return True
    except Exception:
        pass
    key_low = str(getattr(room, "key", "") or "").lower()
    if any(bad in key_low for bad in NON_TOWN_HINTS):
        return False
    if any(good in key_low for good in TOWN_HINTS):
        return True
    return False


def infer_town_name(room):
    """Return a clean town name for a room (defaults to Valenholm)."""
    if room is None:
        return "Valenholm"
    db = getattr(room, "db", None)
    if db is not None:
        for attr in ("town_name", "city_name"):
            val = getattr(db, attr, None)
            if val:
                return str(val)
        area = str(getattr(db, "area", "") or getattr(db, "zone", "") or "").strip()
        if area and any(w in area.lower() for w in ("valenholm", "illium", "gnosis")):
            return area
    return "Valenholm"


def _find_town_home_room(pet):
    """Resolve the town room a collared pet should return to when displaced."""
    db = getattr(pet, "db", None)
    if db is not None:
        hid = getattr(db, "home_room_id", None)
        if hid:
            found = ObjectDB.objects.filter(id=hid).first()
            if found is not None and is_town_room(found):
                return found
    home = getattr(pet, "home", None)
    if home is not None and is_town_room(home):
        return home
    # Fall back to Valenholm Longship Row / Adventurer Guild Entrance.
    try:
        from world import ecosystem
        for rid in ("S_12_31", "I_12_30", "adv_guild_entrance"):
            rm = ecosystem._find_room(rid)
            if rm is not None:
                return rm
    except Exception:
        pass
    return None


def all_collared_pets():
    """Return all live collared pet objects in the world."""
    seen = {}
    try:
        for obj in search_object_by_tag(key=COLLARED_PET_TAG, category=COLLARED_PET_TAG):
            if obj is not None and obj.pk:
                seen[obj.id] = obj
    except Exception:
        pass
    # Also pick up any legacy named dogs that have companion_name or collared set.
    try:
        from evennia.typeclasses.attributes import Attribute
        attrs = Attribute.objects.filter(db_key__in=("collared", "pet_name", "companion_name"))
        for attr in attrs:
            for obj in attr.objectdb_set.all():
                if obj.id not in seen and is_collared_pet(obj):
                    seen[obj.id] = obj
    except Exception:
        pass
    return list(seen.values())


# ------------------------------------------------------------------ collaring & loyalty
def top_loyalty_owner(pet):
    """
    Return (owner_key, score) for the player with highest loyalty on this pet.
    Falls back to pet.db.owner_key if loyalty_scores is empty.
    """
    if pet is None or not hasattr(pet, "db"):
        return None, 0
    scores = dict(getattr(pet.db, "loyalty_scores", None) or {})
    # Merge any legacy bond_points if loyalty_scores has not been populated yet.
    if not scores:
        legacy = dict(getattr(pet.db, "bond_points", None) or {})
        scores = {str(k): int(v or 0) for k, v in legacy.items() if int(v or 0) > 0}
    if not scores:
        fallback = getattr(pet.db, "owner_key", None)
        return (str(fallback), 0) if fallback else (None, 0)
    current_owner = str(getattr(pet.db, "owner_key", "") or "")
    best_key = None
    best_score = -1
    for k, v in scores.items():
        val = int(v or 0)
        if val > best_score or (val == best_score and k == current_owner):
            best_key = str(k)
            best_score = val
    return best_key, best_score


def collar_pet(char, pet, name, home_town=None, now=None):
    """
    Mark an animal persistently as a collared, named town pet.
    Works for dogs, cats, or any collarable town animal.
    """
    ts = time.time() if now is None else float(now)
    pet.db.collared = True
    pet.db.pet_name = name
    pet.db.companion_name = name
    pet.db.owner_key = char.key
    pet.db.loyal_to = char.id
    pet.db.following_char_id = char.id
    pet.db.home_town = home_town or infer_town_name(pet.location)
    if pet.location is not None and is_town_room(pet.location):
        pet.db.home_room_id = pet.location.id
        pet.home = pet.location
    scores = dict(getattr(pet.db, "loyalty_scores", None) or {})
    legacy = dict(getattr(pet.db, "bond_points", None) or {})
    for k, v in legacy.items():
        scores[str(k)] = max(int(scores.get(str(k), 0) or 0), int(v or 0))
    scores[char.key] = max(2, int(scores.get(char.key, 0) or 0))
    pet.db.loyalty_scores = scores
    pet.db.bond_points = dict(scores)
    pet.db.last_cared_at = ts
    pet.db.decay_days_applied = 0
    pet.db.last_decay_at = None
    if not getattr(pet.db, "level", None):
        pet.db.level = 1
    try:
        pet.tags.add(COLLARED_PET_TAG, category=COLLARED_PET_TAG)
    except Exception:
        pass
    try:
        pet.aliases.add(name.lower())
    except Exception:
        pass
    return pet


def record_pet_care(char, pet, now=None):
    """Reset neglect timer whenever a pet is fed, petted, or adopted."""
    ts = time.time() if now is None else float(now)
    pet.db.last_cared_at = ts
    pet.db.decay_days_applied = 0
    pet.db.last_decay_at = None
    if char is not None and is_collared_pet(pet) and not getattr(pet.db, "owner_key", None):
        pet.db.owner_key = char.key


def record_scraps_fed(char, pet, points=1, now=None):
    """
    Record a scraps feeding from char to pet.
    Increments loyalty_scores[char.key], resets neglect decay, and shifts
    preferred owner/follow target when another player surpasses the current top.
    """
    ts = time.time() if now is None else float(now)
    prev_owner, _ = top_loyalty_owner(pet)
    scores = dict(getattr(pet.db, "loyalty_scores", None) or {})
    legacy = dict(getattr(pet.db, "bond_points", None) or {})
    for k, v in legacy.items():
        if str(k) not in scores:
            scores[str(k)] = int(v or 0)
    new_score = int(scores.get(char.key, 0) or 0) + int(points)
    scores[char.key] = new_score
    pet.db.loyalty_scores = scores
    pet.db.bond_points = dict(scores)
    pet.db.last_cared_at = ts
    pet.db.decay_days_applied = 0
    pet.db.last_decay_at = None

    top_key, top_score = top_loyalty_owner(pet)
    shifted = False
    if top_key == char.key:
        if prev_owner and prev_owner != char.key:
            shifted = True
        pet.db.owner_key = char.key
        pet.db.loyal_to = char.id
        pet.db.following_char_id = char.id
    return {
        "top_owner": top_key,
        "top_score": top_score,
        "feeder_score": new_score,
        "shifted": shifted,
    }


def return_pet_to_town(pet):
    """
    Ensure a collared pet stays inside town boundaries.
    If displaced outside town without its active owner in the same room,
    return it to its home town room.
    """
    if not is_collared_pet(pet) or int(getattr(pet.db, "hp", 1) or 0) <= 0:
        return False
    loc = getattr(pet, "location", None)
    if loc is not None and is_town_room(loc):
        if not getattr(pet.db, "home_room_id", None):
            pet.db.home_room_id = loc.id
        return False
    # If currently with its followed online owner in the same room, let it stay with them.
    fid = getattr(pet.db, "following_char_id", None)
    if fid and loc is not None:
        for obj in loc.contents:
            if obj.id == fid and getattr(obj, "has_account", False):
                return False
    home_room = _find_town_home_room(pet)
    if home_room is None or home_room == loc:
        return False
    name = pet_display_name(pet)
    if loc is not None:
        loc.msg_contents("%s trots back toward town." % name, exclude=[pet])
    pet.move_to(home_room, quiet=True)
    pet.db.following_char_id = None
    home_room.msg_contents("%s trots back into town and settles down." % name, exclude=[pet])
    return True


# ------------------------------------------------------------------ login auto-follow
def _is_char_online(char):
    try:
        if char.sessions.count() > 0:
            return True
    except Exception:
        pass
    return bool(getattr(char.ndb, "_pet_test_online", False))


def deliver_pet_to_owner(char_id, pet_id):
    """
    Delayed callback fired ~2 minutes after login:
    moves the collared pet into the owner's town room and resumes following.
    """
    char = ObjectDB.objects.filter(id=char_id).first()
    pet = ObjectDB.objects.filter(id=pet_id).first()
    if char is None or pet is None:
        return False
    if not is_collared_pet(pet) or int(getattr(pet.db, "hp", 1) or 0) <= 0:
        return False
    if not _is_char_online(char):
        return False
    loc = getattr(char, "location", None)
    if loc is None or not is_town_room(loc):
        return False
    top_key, _ = top_loyalty_owner(pet)
    if top_key != char.key:
        return False
    name = pet_display_name(pet)
    if pet.location != loc:
        if pet.location is not None:
            pet.location.msg_contents("%s perks up its ears and trots off." % name, exclude=[pet])
        pet.move_to(loc, quiet=True)
    pet.db.following_char_id = char.id
    pet.db.loyal_to = char.id
    char.msg("|g%s trots up, spots you, and falls in happily at your heels.|n" % name)
    loc.msg_contents("%s trots up and falls in at %s's heels." % (name, char.key), exclude=[char, pet])
    return True


def schedule_login_follow(char, delay_seconds=LOGIN_FOLLOW_DELAY, scheduler=None):
    """
    Schedule collared pets whose top loyalty belongs to char to trot over
    and follow them after delay_seconds (default 120s).
    """
    if char is None or not getattr(char, "id", None):
        return []
    if scheduler is None:
        from evennia.utils import delay as scheduler
    scheduled = []
    for pet in all_collared_pets():
        if int(getattr(pet.db, "hp", 1) or 0) <= 0:
            continue
        top_key, _ = top_loyalty_owner(pet)
        if top_key != char.key:
            continue
        scheduler(float(delay_seconds), deliver_pet_to_owner, char.id, pet.id)
        scheduled.append(pet)
    return scheduled


# ------------------------------------------------------------------ neglect level decay
def tick_pet_decay(now=None, pets=None):
    """
    Check all collared pets for 7-day neglect level decay and town boundary safety.
    If nobody has cared for or adopted a pet for 7 full days (7 * 86400 s),
    it drops 1 level per day down to level 1 minimum until cared for again.
    Returns a summary list of (pet, old_level, new_level) for any decayed pets.
    """
    ts = time.time() if now is None else float(now)
    pool = list(pets) if pets is not None else all_collared_pets()
    decayed = []
    for pet in pool:
        if not is_collared_pet(pet):
            continue
        # Keep displaced pets in town.
        return_pet_to_town(pet)
        if int(getattr(pet.db, "hp", 1) or 0) <= 0:
            continue
        last_cared = getattr(pet.db, "last_cared_at", None)
        if last_cared is None:
            pet.db.last_cared_at = ts
            pet.db.decay_days_applied = 0
            continue
        elapsed = ts - float(last_cared)
        if elapsed < NEGLECT_GRACE_SECONDS:
            continue
        due_days = int((elapsed - NEGLECT_GRACE_SECONDS) // DECAY_STEP_SECONDS) + 1
        applied = int(getattr(pet.db, "decay_days_applied", 0) or 0)
        to_drop = due_days - applied
        if to_drop <= 0:
            continue
        cur_level = max(1, int(getattr(pet.db, "level", 1) or 1))
        new_level = max(1, cur_level - to_drop)
        pet.db.decay_days_applied = due_days
        pet.db.last_decay_at = ts
        if new_level < cur_level:
            pet.db.level = new_level
            # Keep HP sane if max_hp was scaled up with level.
            if getattr(pet.db, "max_hp", None):
                base_hp = max(20, 24 + new_level * 10)
                if int(pet.db.max_hp) > base_hp:
                    pet.db.max_hp = base_hp
                    pet.db.hp = min(int(pet.db.hp or base_hp), base_hp)
            decayed.append((pet, cur_level, new_level))
            if pet.location is not None:
                pet.location.msg_contents(
                    "%s looks thin and neglected from going uncared for." % pet_display_name(pet),
                    exclude=[pet],
                )
    return decayed


# ------------------------------------------------------------------ kill warning
def check_kill_warning(caller, target, confirmed=False, now=None):
    """
    Guard against accidentally attacking a collared pet.
    Returns (allowed: bool, warning_message: str | None).
    """
    if not is_collared_pet(target):
        return True, None
    ts = time.time() if now is None else float(now)
    if confirmed:
        caller.ndb.pet_kill_warn = None
        return True, None
    pending = getattr(caller.ndb, "pet_kill_warn", None)
    if isinstance(pending, dict):
        if pending.get("target_id") == target.id and (ts - float(pending.get("at", 0))) <= KILL_CONFIRM_WINDOW:
            caller.ndb.pet_kill_warn = None
            return True, None
    caller.ndb.pet_kill_warn = {"target_id": target.id, "at": ts}
    name = pet_display_name(target)
    hint = name.lower()
    msg = (
        "|rAre you really sure about that? %s is wearing a collar. "
        "Type 'kill %s confirm' (or attack again within 15 seconds) if you really mean it.|n"
        % (name, hint)
    )
    return False, msg


# ------------------------------------------------------------------ Marked for Death & Bounty
def calculate_bounty(pet):
    """Calculate the gold bounty for murdering a collared pet."""
    level = max(1, int(getattr(pet.db, "level", 1) or 1))
    return BASE_BOUNTY_GOLD + PER_LEVEL_BOUNTY_GOLD * level


def is_marked_for_death(char):
    """True when a character is currently Marked for Death."""
    if char is None or not hasattr(char, "db"):
        return False
    return bool(getattr(char.db, "marked_for_death", False))


def is_town_guard(obj):
    """True for Valenholm / town guards and watchmen."""
    if obj is None or not hasattr(obj, "db"):
        return False
    if getattr(obj, "has_account", False) or getattr(obj.db, "is_corpse", False):
        return False
    try:
        from world import hell_overhaul
        if hell_overhaul.is_city_guard(obj):
            return True
    except Exception:
        pass
    db = obj.db
    if getattr(db, "city_guard", False) or getattr(db, "is_guard", False):
        return True
    name = str(getattr(obj, "key", "") or "").lower()
    if ("guard" in name or "watchman" in name) and is_town_room(getattr(obj, "location", None)):
        return True
    return False


def _ensure_guard_combat_ready(guard):
    """Give any town guard combat stats if it does not already have them."""
    try:
        from world import hell_overhaul
        if hell_overhaul.is_city_guard(guard):
            return hell_overhaul.make_guard_fightable(guard)
    except Exception:
        pass
    if not getattr(guard.db, "is_monster", False):
        guard.db.is_monster = True
        guard.db.city_guard = True
        guard.db.short_name = guard.key
        guard.db.proper_name = True
        guard.db.level = max(25, int(getattr(guard.db, "level", 25) or 25))
        guard.db.max_hp = max(900, int(getattr(guard.db, "max_hp", 900) or 900))
        guard.db.hp = guard.db.max_hp
        guard.db.dmg_min = max(14, int(getattr(guard.db, "dmg_min", 14) or 14))
        guard.db.dmg_max = max(24, int(getattr(guard.db, "dmg_max", 24) or 24))
        guard.db.xp_reward = 0
        guard.db.attack_verb = "strikes"
    return guard


def _broadcast_public(line, room=None):
    """Broadcast a public crime or justice notice to online players and [Death] channel."""
    delivered = set()
    try:
        from evennia.comms.models import ChannelDB
        for key in ("Death", "death", "Public"):
            ch = ChannelDB.objects.filter(db_key__iexact=key).first()
            if ch is not None:
                ch.msg(line)
                break
    except Exception:
        pass
    try:
        from evennia.server.sessionhandler import SESSIONS
        for sess in SESSIONS.get_sessions():
            puppet = sess.get_puppet()
            if puppet is not None and puppet.id not in delivered:
                puppet.msg(line)
                delivered.add(puppet.id)
    except Exception:
        pass
    if room is not None:
        for obj in room.contents:
            if getattr(obj, "has_account", False) and obj.id not in delivered:
                obj.msg(line)
                delivered.add(obj.id)


def on_collared_pet_killed(killer, pet, now=None):
    """
    Trigger Marked for Death when a collared pet is slain by a player.
    Sets killer.db.marked_for_death = True, adds gold bounty, broadcasts crime,
    and alerts any nearby town guards immediately.
    """
    if killer is None or pet is None or not is_collared_pet(pet):
        return None
    if getattr(killer.db, "is_monster", False):
        return None
    ts = time.time() if now is None else float(now)
    pet_name = pet_display_name(pet)
    owner_key = str(getattr(pet.db, "owner_key", None) or top_loyalty_owner(pet)[0] or "a citizen")
    pet_level = max(1, int(getattr(pet.db, "level", 1) or 1))
    bounty_gain = calculate_bounty(pet)

    killer.db.marked_for_death = True
    total_bounty = int(getattr(killer.db, "bounty_gold", 0) or 0) + bounty_gain
    killer.db.bounty_gold = total_bounty
    killer.db.bounty_pet_name = pet_name
    killer.db.bounty_pet_owner = owner_key
    crimes = list(getattr(killer.db, "bounty_crimes", None) or [])
    crimes.append({
        "pet_name": pet_name,
        "owner_key": owner_key,
        "pet_level": pet_level,
        "bounty": bounty_gain,
        "at": ts,
    })
    killer.db.bounty_crimes = crimes
    try:
        killer.tags.add(MARKED_TAG, category=MARKED_TAG_CATEGORY)
    except Exception:
        pass

    line = (
        "|r[WANTED] %s has murdered %s, the collared pet of %s, and is now MARKED FOR DEATH! "
        "Bounty: %d gold. Town guards will hunt them on sight.|n"
        % (killer.key, pet_name, owner_key, total_bounty)
    )
    _broadcast_public(line, room=getattr(killer, "location", None))
    killer.msg(
        "|rYou have been MARKED FOR DEATH for killing %s! "
        "A bounty of %d gold now sits on your head, and every town guard will hunt you on sight.|n"
        % (pet_name, total_bounty)
    )
    # Alert any town guards in the same room right away.
    guard_hunt_marked(killer)
    return {
        "killer": killer.key,
        "pet_name": pet_name,
        "owner_key": owner_key,
        "bounty_gain": bounty_gain,
        "total_bounty": total_bounty,
    }


def guard_hunt_marked(char):
    """
    If char is Marked for Death and shares a room with a town guard,
    the guard recognizes them immediately and starts combat.
    Returns the attacking guard, or None.
    """
    if char is None or not is_marked_for_death(char):
        return None
    room = getattr(char, "location", None)
    if room is None:
        return None
    try:
        from world import hell_overhaul
        if hell_overhaul.is_dead_soul(char):
            return None
    except Exception:
        pass
    if int(getattr(char.db, "hp", 1) or 0) <= 0:
        return None
    from world import combat
    if combat.in_combat(char):
        return None
    for obj in list(room.contents):
        if not is_town_guard(obj):
            continue
        raw_hp = getattr(obj.db, "hp", None)
        if raw_hp is not None and int(raw_hp) <= 0:
            continue
        _ensure_guard_combat_ready(obj)
        char.msg("|r%s locks eyes on you! 'Pet killer! Marked for death!' %s attacks!|n" % (obj.key, obj.key))
        room.msg_contents(
            "|r%s shouts: 'Pet killer! Marked for death!' and charges %s!|n" % (obj.key, char.key),
            exclude=[char, obj],
        )
        combat.start_combat(char, obj, announce=False)
        return obj
    return None


def guard_hunt_tick():
    """Periodic maintenance hook: guards in town spot and attack Marked for Death players."""
    attacked = []
    for entry in list_wanted():
        char = entry["char"]
        if not _is_char_online(char):
            continue
        guard = guard_hunt_marked(char)
        if guard is not None:
            attacked.append((char, guard))
    return attacked


def on_marked_player_slain(victim, slayer=None):
    """
    Resolve Marked for Death when a Marked player is slain.
    - Player slayer (not self): pays out bounty_gold to slayer.db.gold.
    - Guard or environment slayer: clears the bounty as justice served.
    Clears marked_for_death and broadcasts the outcome.
    """
    if victim is None or not is_marked_for_death(victim):
        return None
    bounty = int(getattr(victim.db, "bounty_gold", 0) or 0)
    pet_name = str(getattr(victim.db, "bounty_pet_name", None) or "a collared pet")

    victim.db.marked_for_death = False
    victim.db.bounty_gold = 0
    victim.db.bounty_pet_name = None
    victim.db.bounty_pet_owner = None
    try:
        victim.tags.remove(MARKED_TAG, category=MARKED_TAG_CATEGORY)
    except Exception:
        pass

    is_player_slayer = (
        slayer is not None
        and slayer != victim
        and not getattr(slayer.db, "is_monster", False)
        and (getattr(slayer, "has_account", False) or slayer.is_typeclass("typeclasses.characters.Character", exact=False))
    )

    if is_player_slayer:
        from world import shop_economy

        # The criminal funds half of the bounty when able. The town subsidy is
        # limited to once per 24 hours for each collector and each criminal.
        ts = time.time()
        transferred = min(int(shop_economy.purse(victim)), bounty // 2)
        if transferred > 0:
            shop_economy.add_purse(victim, -transferred)
        last_slayer = float(slayer.db.pet_bounty_subsidy_collected_at or 0)
        last_victim = float(victim.db.pet_bounty_subsidy_generated_at or 0)
        subsidy = 0
        if ts - last_slayer >= 86400 and ts - last_victim >= 86400:
            subsidy = min(bounty - transferred, 5500)
            slayer.db.pet_bounty_subsidy_collected_at = ts
            victim.db.pet_bounty_subsidy_generated_at = ts
        bounty = transferred + subsidy
        shop_economy.add_purse(slayer, bounty)
        line = (
            "|y[BOUNTY COLLECTED] %s has slain %s and collected the %d gold bounty! Justice for %s.|n"
            % (slayer.key, victim.key, bounty, pet_name)
        )
        slayer.msg("|yYou collect the %d gold bounty on %s's head!|n" % (bounty, victim.key))
        _broadcast_public(line, room=getattr(victim, "location", None))
        return {"paid_to": slayer.key, "bounty": bounty, "cleared": True}

    slayer_name = getattr(slayer, "key", None) or "the town watch"
    line = (
        "|y[JUSTICE SERVED] %s has been brought down by %s for killing %s. The %d gold bounty is cleared.|n"
        % (victim.key, slayer_name, pet_name, bounty)
    )
    _broadcast_public(line, room=getattr(victim, "location", None))
    return {"paid_to": None, "bounty": bounty, "cleared": True}


def list_wanted():
    """Return all characters currently Marked for Death, sorted by bounty desc."""
    found = {}
    try:
        for obj in search_object_by_tag(key=MARKED_TAG, category=MARKED_TAG_CATEGORY):
            if obj is not None and obj.pk and is_marked_for_death(obj):
                found[obj.id] = obj
    except Exception:
        pass
    try:
        from evennia.typeclasses.attributes import Attribute
        for attr in Attribute.objects.filter(db_key="marked_for_death"):
            for obj in attr.objectdb_set.all():
                if obj.id not in found and is_marked_for_death(obj):
                    found[obj.id] = obj
    except Exception:
        pass

    entries = []
    for char in found.values():
        entries.append({
            "char": char,
            "name": char.key,
            "bounty_gold": int(getattr(char.db, "bounty_gold", 0) or 0),
            "pet_name": str(getattr(char.db, "bounty_pet_name", None) or "a collared pet"),
            "owner_key": str(getattr(char.db, "bounty_pet_owner", None) or "a citizen"),
            "crimes": list(getattr(char.db, "bounty_crimes", None) or []),
        })
    entries.sort(key=lambda e: (-e["bounty_gold"], e["name"].lower()))
    return entries


def format_bounties_board():
    """Render the public Wanted / Marked for Death bounty board."""
    entries = list_wanted()
    if not entries:
        return (
            "|w=== WANTED: MARKED FOR DEATH ===|n\n"
            "The town gallows are quiet. No one is currently Marked for Death."
        )
    lines = ["|r=== WANTED: MARKED FOR DEATH ===|n"]
    for e in entries:
        lines.append(
            "  |w%-18s|n  |y%7d gold|n  (slaying %s, pet of %s)"
            % (e["name"], e["bounty_gold"], e["pet_name"], e["owner_key"])
        )
    lines.append("Slay a Marked outlaw to collect their bounty. Town guards hunt them on sight.")
    return "\n".join(lines)
