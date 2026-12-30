"""
City Food Chain and Soul Alignment for HOLM.

Implements the living urban ecosystem around Illium:
  - Ubiquitous city populations: Sewer Rats -> Stray Cats -> Street Dogs.
  - Food-scrap baiting: dropping butcher scraps in a town room attracts fresh
    sewer rats out of the gutters.
  - Three-way food chain fallout:
      * Wipe out all city rats -> Pied Piper achievement (and Master Pied Piper
        Legendary progression) + Stray Cats go feral and hunt the rat culprit on sight.
      * Wipe out all stray cats -> Rat Surge pours into the alleys.
      * Kill street dogs -> Soul plummets toward Abyssal; if all dogs die, feral
        cats claim the streets.
  - Street Dog following and bonding (feed <dog>):
      * First feed: the dog trots at your heels from room to room.
      * Bond threshold (2 feeds): upgrades into a
        reboot-long loyal pet with a utility quirk (sentinel, scavenger, guardian)
        and awards the Hound-Friend achievement.
  - Soul alignment: numeric -100 to +100 (Abyssal, Tainted, Balanced, Devout, Radiant).
"""

import json
import random
import time

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

ECO_MOB_TAG = "city_ecosystem_mob"
ECO_SCRAP_TAG = "city_food_scrap"

SOUL_TIERS = (
    (50, "Radiant"),
    (15, "Devout"),
    (-14, "Balanced"),
    (-49, "Tainted"),
    (-100, "Abyssal"),
)

DOG_QUIRKS = {
    "sentinel": "barks a sharp warning when trouble lurks nearby",
    "scavenger": "noses extra bronze coins out of the cobbles after fights",
    "guardian": "leaps in to bite feral cats that ambush you",
}

STRAY_CAT_SPECS = [
    {
        "eco_id": "stray_cat_cloud",
        "key": "a lean alley cat",
        "short": "lean alley cat",
        "aliases": ["cat", "stray cat", "alley cat"],
        "room_id": "S_12_31",
        "hp": 22,
        "dmg": (2, 4),
        "xp": 28,
        "weight_kg": 4.2,
        "attack": "rakes",
        "desc": (
            "A lean alley cat with a notched ear and yellow eyes sits on a low kerb, "
            "tail twitching slowly over the stones. Roughly 4.2 kg of sinew and spite, "
            "it watches the gutter grates for rats and measures every passer-by with cool suspicion."
        ),
    },
    {
        "eco_id": "stray_cat_lane",
        "key": "a soot-streaked stray cat",
        "short": "soot-streaked stray cat",
        "aliases": ["cat", "stray cat", "soot cat"],
        "room_id": "I_12_30",
        "hp": 24,
        "dmg": (2, 4),
        "xp": 30,
        "weight_kg": 4.5,
        "attack": "claws",
        "desc": (
            "A soot-streaked stray cat weighing perhaps 4.5 kg crouches beside a rain barrel, "
            "its paws tucked neat and its claws hidden for now. So long as the rats keep running, "
            "it has better things to do than bother armed travellers."
        ),
    },
]

STREET_DOG_SPECS = [
    {
        "eco_id": "street_dog_cloud",
        "key": "a scruffy street dog",
        "short": "scruffy street dog",
        "aliases": ["dog", "street dog", "scruffy dog", "hound"],
        "room_id": "S_12_31",
        "quirk": "guardian",
        "hp": 34,
        "dmg": (2, 5),
        "xp": 35,
        "weight_kg": 19.0,
        "attack": "snaps at",
        "desc": (
            "A scruffy street dog of about 19 kg with a brindled coat and one floppy ear "
            "trots along the cobbles, nose lifted toward anyone carrying meat scraps. "
            "Its ribs show slightly, yet its tail gives a cautious half-wag at kind voices."
        ),
    },
    {
        "eco_id": "street_dog_square",
        "key": "a brindled street dog",
        "short": "brindled street dog",
        "aliases": ["dog", "street dog", "brindled dog", "hound"],
        "room_id": "I_12_30",
        "quirk": "scavenger",
        "hp": 36,
        "dmg": (2, 5),
        "xp": 36,
        "weight_kg": 21.0,
        "attack": "bites",
        "desc": (
            "A brindled street dog weighing around 21 kg loiters near the gutter, "
            "bright eyes tracking tossed scraps and dropped coins alike. "
            "Old scars cross its snout from run-ins with feral alley cats."
        ),
    },
    {
        "eco_id": "street_dog_north",
        "key": "a wiry street dog",
        "short": "wiry street dog",
        "aliases": ["dog", "street dog", "wiry dog", "hound"],
        "room_id": "S_11_30",
        "quirk": "sentinel",
        "hp": 32,
        "dmg": (2, 4),
        "xp": 34,
        "weight_kg": 16.5,
        "attack": "nips",
        "desc": (
            "A wiry street dog of roughly 16.5 kg watches every corner with pricked ears. "
            "It keeps a wary distance from boots, yet softens at the scent of butcher scraps."
        ),
    },
]

SCRAP_ROOMS = ("adv_guild_entrance", "S_12_31")


# ------------------------------------------------------------ Soul alignment
def soul_score(char):
    val = getattr(char.db, "soul", None)
    if val is None:
        char.db.soul = 0
        return 0
    return max(-100, min(100, int(val)))


def soul_label(score):
    for floor, label in SOUL_TIERS:
        if score >= floor:
            return label
    return "Abyssal"


SOUL_PROSE_ADJ = {
    "Abyssal": "abyssal",
    "Tainted": "tainted",
    "Balanced": "balanced",
    "Devout": "devout",
    "Radiant": "spotless",
}


def reputation_prose(char):
    """Return clean literary reputation prose without raw numbers."""
    label = soul_label(soul_score(char))
    adj = SOUL_PROSE_ADJ.get(label, label.lower())
    return "Your reputation is %s." % adj


def soul_text(char):
    """Clean soul label for score/status displays (no raw minus numbers)."""
    label = soul_label(soul_score(char))
    return "Spotless" if label == "Radiant" else label


# ------------------------------------------------------------ Soul Ping-Pong lock
# Trivial loops such as "feed 5 dogs, then kill 5 dogs" used to flip a soul
# between Radiant and Abyssal on demand. Rapid swings to the opposite side now
# meet a cooldown, and merchants remember the smell of opportunism.
SOUL_FLIP_WINDOW = 600.0      # seconds in which opposite swings are counted
SOUL_FLIP_LIMIT = 2          # opposite swings inside the window before the lock bites
SOUL_COOLDOWN = 900.0        # seconds during which opposite swings are refused
SOUL_SCAR_SECONDS = 3600.0   # seconds merchants remember the scar


def soul_scar_active(char):
    return float(getattr(char.db, "soul_scar_until", 0) or 0) > time.time()


def soul_cooldown_left(char):
    return max(0, int(float(getattr(char.db, "soul_cooldown_until", 0) or 0) - time.time()))


def _soul_pingpong_gate(char, delta):
    """Return True if this soul shift is allowed, False if the cooldown refuses it."""
    now = time.time()
    direction = 1 if delta > 0 else -1
    last_dir = int(getattr(char.db, "soul_last_dir", 0) or 0)
    if soul_cooldown_left(char) > 0 and last_dir and direction != last_dir:
        mins = max(1, int(round(soul_cooldown_left(char) / 60.0)))
        char.msg(
            "|yYour Soul is still settling from swinging back and forth. It refuses to turn "
            "the other way for about %d more minute%s.|n" % (mins, "" if mins == 1 else "s")
        )
        return False
    if last_dir and direction != last_dir:
        flips = [t for t in (getattr(char.db, "soul_flip_times", None) or []) if now - float(t) <= SOUL_FLIP_WINDOW]
        flips.append(now)
        char.db.soul_flip_times = flips
        if len(flips) >= SOUL_FLIP_LIMIT:
            char.db.soul_cooldown_until = now + SOUL_COOLDOWN
            char.db.soul_scar_until = now + SOUL_SCAR_SECONDS
            char.db.soul_flip_times = []
            char.msg(
                "[Soul] You swung light, dark and back\ntoo fast. For 15 minutes your Soul\nwill not turn the other way."
            )
    char.db.soul_last_dir = direction
    return True


def shift_soul(char, delta, reason=""):
    if not delta:
        return soul_score(char)
    if not _soul_pingpong_gate(char, delta):
        return soul_score(char)
    old = soul_score(char)
    old_label = soul_label(old)
    new = max(-100, min(100, old + int(delta)))
    char.db.soul = new
    new_label = soul_label(new)
    if new_label != old_label:
        colour = "|g" if delta > 0 else "|r"
        feel = "Your soul feels lighter." if delta > 0 else "Your soul feels heavy."
        char.msg("%s%s %s|n" % (colour, feel, reputation_prose(char)))
    elif abs(delta) >= 10:
        colour = "|g" if delta > 0 else "|r"
        feel = "Your soul feels lighter." if delta > 0 else "Your soul feels heavy."
        char.msg("%s%s %s|n" % (colour, feel, reputation_prose(char)))
    return new


# ------------------------------------------------------------ state storage
def _conf(key, default=None, value=None, set_=False):
    from evennia.server.models import ServerConfig
    if set_:
        ServerConfig.objects.conf(key, value=value)
        return value
    return ServerConfig.objects.conf(key, default=default)


def _reboot_id():
    try:
        from world import reboot_meta
        return reboot_meta.reboot_id()
    except Exception:
        return "R1"


def get_state():
    rid = _reboot_id()
    raw = _conf("reddragon_ecosystem_state", "")
    state = None
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and parsed.get("reboot_id") == rid:
                state = parsed
        except Exception:
            state = None
    if state is None:
        state = {
            "reboot_id": rid,
            "rat_culprits": [],
            "cat_culprits": [],
            "dog_culprits": [],
            "feral_cats": False,
            "rat_surge": False,
            "dogs_extinct": False,
        }
        save_state(state)
    return state


def save_state(state):
    _conf("reddragon_ecosystem_state", value=json.dumps(state), set_=True)


def reset_ecosystem():
    state = {
        "reboot_id": _reboot_id(),
        "rat_culprits": [],
        "cat_culprits": [],
        "dog_culprits": [],
        "feral_cats": False,
        "rat_surge": False,
        "dogs_extinct": False,
    }
    save_state(state)
    from world import pet_bounty
    for obj in list(search_object_by_tag(category=ECO_MOB_TAG)):
        if pet_bounty.is_collared_pet(obj):
            pet_bounty.return_pet_to_town(obj)
            continue
        obj.delete()
    ensure_ecosystem()


# ------------------------------------------------------------ room lookup
def _find_room(room_id):
    if room_id == "adv_guild_entrance":
        found = search_object_by_tag(key="adv_guild_entrance", category="iom_id")
        if found:
            return found[0]
    for obj in ObjectDB.objects.filter(db_typeclass_path__icontains="rooms"):
        if obj.db.illium_id == room_id:
            return obj
    found = search_object_by_tag(key=room_id, category="iom_id")
    return found[0] if found else None


def _spawn_eco_mob(spec, species, location=None):
    existing = search_object_by_tag(key=spec["eco_id"], category=ECO_MOB_TAG)
    if existing:
        return existing[0]
    from world import monster_respawn
    if location is None and monster_respawn.pending("ecosystem:" + str(spec["eco_id"])):
        return None
    room = location if location is not None else _find_room(spec["room_id"])
    if room is None:
        return None
    mon = create_object("typeclasses.monsters.Monster", key=spec["key"], location=room)
    mon.tags.add(spec["eco_id"], category=ECO_MOB_TAG)
    mon.tags.add(species, category="eco_species")
    mon.aliases.clear()
    for alias in spec.get("aliases") or []:
        mon.aliases.add(alias)
    mon.db.desc = spec["desc"]
    mon.db.short_name = spec["short"]
    mon.db.monster_id = spec["eco_id"]
    mon.db.eco_species = species
    mon.db.level = 1
    mon.db.max_hp = spec["hp"]
    mon.db.hp = spec["hp"]
    mon.db.dmg_min = spec["dmg"][0]
    mon.db.dmg_max = spec["dmg"][1]
    mon.db.xp_reward = spec["xp"]
    mon.db.attack_verb = spec["attack"]
    mon.db.weight_kg = spec["weight_kg"]
    mon.db.is_monster = True
    if species == "dog":
        mon.db.dog_quirk = spec.get("quirk", "guardian")
        mon.db.bond_points = {}
        mon.db.following_char_id = None
        mon.db.loyal_to = None
    if species == "cat":
        mon.db.is_feral = bool(get_state().get("feral_cats"))
    mon.locks.add("puppet:false()")
    return mon


def spawn_scrap_in_room(room):
    if room is None:
        return None
    for obj in room.contents:
        if getattr(obj.db, "is_food_scrap", False):
            return obj
    scrap = create_object("typeclasses.objects.Object", key="a bundle of butcher scraps", location=room)
    scrap.tags.add("butcher_scraps", category=ECO_SCRAP_TAG)
    for alias in ("scraps", "butcher scraps", "food scraps", "leftover food", "food", "meat"):
        scrap.aliases.add(alias)
    scrap.db.is_food_scrap = True
    scrap.db.weight = 0.4
    scrap.db.weight_kg = 0.4
    scrap.db.desc = (
        "A damp paper parcel of trimmings and bone scraps from the Illium butcher, "
        "weighing roughly 0.4 kg. Drop it in a street corner to bait sewer rats out "
        "of the gutters, or feed it to a street dog to earn a loyal companion."
    )
    return scrap


def ensure_ecosystem():
    """Idempotently seed Illium stray cats, street dogs, and butcher scraps."""
    for spec in STRAY_CAT_SPECS:
        _spawn_eco_mob(spec, "cat")
    for spec in STREET_DOG_SPECS:
        _spawn_eco_mob(spec, "dog")
    for rid in SCRAP_ROOMS:
        room = _find_room(rid)
        if room is not None:
            spawn_scrap_in_room(room)


# ------------------------------------------------------------ population queries
def _all_living_monsters():
    return [
        obj for obj in ObjectDB.objects.filter(db_typeclass_path__icontains="monsters.Monster")
        if obj.location is not None and int(obj.db.hp or 0) > 0
    ]


def species_of_monster(mon):
    sp = getattr(mon.db, "eco_species", None)
    if sp in ("rat", "cat", "dog"):
        return sp
    text = " ".join(str(x or "") for x in (
        getattr(mon.db, "monster_id", ""), getattr(mon.db, "short_name", ""), mon.key
    )).lower()
    if "rat" in text:
        return "rat"
    if "cat" in text or "tom" in text:
        return "cat"
    if "dog" in text or "hound" in text or "mongrel" in text:
        return "dog"
    return None


def population_counts():
    counts = {"rats": 0, "cats": 0, "dogs": 0}
    for mon in _all_living_monsters():
        sp = species_of_monster(mon)
        if sp == "rat":
            counts["rats"] += 1
        elif sp == "cat":
            counts["cats"] += 1
        elif sp == "dog":
            counts["dogs"] += 1
    return counts


# ------------------------------------------------------------ baiting
def spawn_baited_rat(room, label="a gutter rat"):
    rat = create_object("typeclasses.monsters.Monster", key=label, location=room)
    rat.tags.add("baited_rat", category=ECO_MOB_TAG)
    rat.tags.add("rat", category="eco_species")
    for alias in ("rat", "gutter rat", "sewer rat"):
        rat.aliases.add(alias)
    rat.db.desc = (
        "A bold gutter rat weighing about 1.1 kg and measuring 42 cm from nose to tail, "
        "drawn straight out of the drains by the smell of discarded meat scraps."
    )
    rat.db.short_name = "gutter rat"
    rat.db.monster_id = "gutter_rat"
    rat.db.eco_species = "rat"
    rat.db.level = 1
    rat.db.max_hp = 20
    rat.db.hp = 20
    rat.db.dmg_min = 1
    rat.db.dmg_max = 3
    rat.db.xp_reward = 26
    rat.db.attack_verb = "bites"
    rat.db.weight_kg = 1.1
    rat.db.is_monster = True
    rat.locks.add("puppet:false()")
    return rat


def on_drop_item(char, obj):
    """If food scraps are dropped in a room, bait rats out of the gutters."""
    if not getattr(obj.db, "is_food_scrap", False):
        return False
    room = char.location
    if room is None:
        return False
    room.db.baited_until = time.time() + 180
    room.msg_contents("The smell of meat scraps drifts across the cobbles. The gutter grates begin to stir.")
    existing_rats = [m for m in room.contents if getattr(m.db, "eco_species", None) == "rat"]
    if len(existing_rats) < 3:
        spawn_baited_rat(room)
        room.msg_contents("|yA scurry of rats darts out from the gutters toward the dropped food scraps!|n")
    return True


# ------------------------------------------------------------ kill fallout
def _is_evil_foe(mon):
    text = " ".join(str(x or "") for x in (
        getattr(mon.db, "monster_id", ""), getattr(mon.db, "short_name", ""), mon.key
    )).lower()
    return any(w in text for w in ("demon", "undead", "skeleton", "ghoul", "wraith", "zombie", "fiend", "cultist", "necromancer"))


def on_kill(char, target):
    """Update Soul alignment and trigger three-way Rat/Cat/Dog ecosystem fallout."""
    sp = species_of_monster(target)
    if _is_evil_foe(target):
        shift_soul(char, 4, "slaying an unholy foe")
    elif sp == "dog":
        shift_soul(char, -20, "slaying a street dog")
    elif sp == "cat":
        shift_soul(char, -8, "slaying a stray cat")

    if sp not in ("rat", "cat", "dog"):
        return

    state = get_state()
    culprit_key = sp + "_culprits"
    culprits = list(state.get(culprit_key) or [])
    if char.key not in culprits:
        culprits.append(char.key)
    state[culprit_key] = culprits

    # Count remaining living members (target has already been deleted or has hp <= 0).
    counts = population_counts()

    if sp == "rat" and counts["rats"] == 0:
        state["feral_cats"] = True
        save_state(state)
        for mon in _all_living_monsters():
            if species_of_monster(mon) == "cat":
                mon.db.is_feral = True
        char.msg("|rWith the last city rat dead, the stray cats of Illium go feral with hunger! They know who took their prey.|n")
        if char.location:
            char.location.msg_contents(
                "|rA chorus of feral yowls rises from the alleys of Illium as the city's stray cats turn starving and hostile.|n",
                exclude=[char],
            )
        try:
            from world import achievements, chronicle
            achievements.award(char, "pied_piper")
            total_pp = int(getattr(char.db, "pied_piper_count", 0) or 0) + 1
            char.db.pied_piper_count = total_pp
            if total_pp >= 3:
                achievements.award(char, "master_pied_piper")
            chronicle.record_ecosystem_event("%s wiped out the city rats; Illium's stray cats went feral." % char.key)
        except Exception:
            pass
        return

    if sp == "cat" and counts["cats"] == 0:
        state["rat_surge"] = True
        save_state(state)
        for rid in ("S_12_31", "I_12_30"):
            rm = _find_room(rid)
            if rm is not None:
                spawn_baited_rat(rm, label="a bold surge rat")
        char.msg("|yWith no cats left to prowl the alleys, a surge of sewer rats pours out of the drains!|n")
        try:
            from world import chronicle
            chronicle.record_ecosystem_event("%s culled the last stray cat; a rat surge overran the alleys." % char.key)
        except Exception:
            pass
        return

    if sp == "dog" and counts["dogs"] == 0:
        state["dogs_extinct"] = True
        state["feral_cats"] = True
        save_state(state)
        char.msg("|rThe last street dog falls. Feral cats claim the streets, and townsfolk recoil from your shadow.|n")
        try:
            from world import chronicle
            chronicle.record_ecosystem_event("%s slew the last street dog; feral cats claimed Illium." % char.key)
        except Exception:
            pass
        return

    save_state(state)


# ------------------------------------------------------------ street dog followers & feral cat ambushes
def following_dogs(char):
    from world.dog_companion import is_feedable_dog
    return [
        obj for obj in _all_living_monsters()
        if getattr(obj.db, "following_char_id", None) == char.id
        and is_feedable_dog(obj)
    ]
def feed_dog(char, dog):
    """Feed food scraps to a street dog to make it follow and bond with char."""
    scrap = None
    for obj in char.contents:
        if getattr(obj.db, "is_food_scrap", False):
            scrap = obj
            break
    if scrap is None:
        return "You are not carrying any butcher scraps or leftover food to offer %s." % dog.tier_name()

    scrap.delete()
    from world.dog_collar import mark_fed
    mark_fed(dog)
    shift_soul(char, 5, "feeding a street dog")

    from world import pet_bounty
    loyalty_info = pet_bounty.record_scraps_fed(char, dog, points=1)
    bonds = dict(getattr(dog.db, "bond_points", None) or {})
    pts = int(bonds.get(char.key, 0))
    if not pet_bounty.is_collared_pet(dog) or loyalty_info["top_owner"] == char.key:
        dog.db.following_char_id = char.id

    threshold = 2

    quirk = getattr(dog.db, "dog_quirk", "guardian")
    quirk_desc = DOG_QUIRKS.get(quirk, "stays close at your heels")

    dog_label = dog.db.companion_name or dog.tier_name()
    dog_start = dog.db.companion_name or dog.tier_name().capitalize()
    lines = [
        "You crouch and offer the butcher scraps to %s. It wolfs them down, licks your fingers, and falls in beside your heels."
        % dog_label
    ]
    if char.location:
        char.location.msg_contents(
            "%s feeds butcher scraps to %s, which promptly trots over to follow at %s's heels."
            % (char.key, dog_label, char.key),
            exclude=[char],
        )

    if loyalty_info.get("shifted"):
        lines.append(
            "|g%s seems to prefer your scraps now and decides to follow you instead!|n"
            % dog_start
        )
    if pts >= threshold and getattr(dog.db, "loyal_to", None) != char.id and loyalty_info["top_owner"] == char.key:
        dog.db.loyal_to = char.id
        char.db.bonded_dog_id = dog.id
        lines.append(
            "|g%s is now your loyal companion! (Quirk: %s, %s)|n"
            % (dog_start, quirk, quirk_desc)
        )
        if not dog.db.companion_name_prompted:
            dog.db.companion_name_prompted = True
            if not dog.db.companion_name:
                lines.append("Your new friend needs a name.\n"
                             "Sisong, the parts trader,\n"
                             "keeps collars.")
        try:
            from world import achievements, chronicle
            achievements.award(char, "hound_friend", foe=dog.tier_name())
            chronicle.record_ecosystem_event("%s won the loyalty of %s." % (char.key, dog.tier_name()))
        except Exception:
            pass
    elif getattr(dog.db, "loyal_to", None) == char.id:
        lines.append("%s wags its tail warmly and leans against your shin." % dog_start)
    else:
        lines.append(
            "%s now follows you from room to room (%d of %d feeds to become a loyal reboot companion)."
            % (dog.tier_name().capitalize(), pts, threshold)
        )
    return "\n".join(lines)


def on_player_move(char, source_location):
    """Bring following street dogs along and check for feral cat ambushes."""
    dest = char.location
    if dest is None or dest == source_location:
        return

    dogs = following_dogs(char)
    for dog in dogs:
        if dog.location != dest:
            old_loc = dog.location
            dog.move_to(dest, quiet=True)
            if old_loc:
                old_loc.msg_contents("%s trots out after %s." % (dog.db.companion_name or dog.tier_name().capitalize(), char.key))
            dest.msg_contents("%s trots in at %s's heels." % (dog.db.companion_name or dog.tier_name().capitalize(), char.key), exclude=[char])
            char.msg("|g%s trots at your heels.|n" % (dog.db.companion_name or dog.tier_name().capitalize()))

    state = get_state()
    if state.get("feral_cats") and char.key in (state.get("rat_culprits") or []):
        for obj in list(dest.contents):
            if species_of_monster(obj) == "cat" and int(obj.db.hp or 0) > 0:
                char.msg("|r%s hisses wildly, recognising the one who starved the alleys, and lunges at you!|n"
                         % obj.tier_name().capitalize())
                dest.msg_contents(
                    "|r%s hisses and lunges at %s!|n" % (obj.tier_name().capitalize(), char.key),
                    exclude=[char],
                )
                for dog in dogs:
                    if getattr(dog.db, "loyal_to", None) == char.id:
                        bite = random.randint(4, 7)
                        obj.db.hp = max(1, int(obj.db.hp or 1) - bite)
                        char.msg("|g%s snarls and snaps at %s for %d damage to defend you!|n"
                                 % (dog.db.companion_name or dog.tier_name().capitalize(), obj.tier_name(), bite))
                        break
                try:
                    from world import combat
                    if not combat.in_combat(char):
                        combat.start_combat(char, obj, announce=False)
                except Exception:
                    pass
                break


def ecosystem_text(char):
    counts = population_counts()
    state = get_state()
    dogs = following_dogs(char)
    bar = "=" * 64
    lines = [bar, " Illium City Ecosystem & Soul", bar]
    lines.append("Your Soul:         |W%s|n" % soul_text(char))
    if soul_cooldown_left(char) > 0:
        lines.append("Soul Cooldown:     |yopposite swings refused for about %d min|n" % max(1, int(round(soul_cooldown_left(char) / 60.0))))
    if soul_scar_active(char):
        pass
    lines.append("")
    lines.append("Live City Populations:")
    lines.append("  Sewer Rats       : %d" % counts["rats"])
    lines.append("  Stray Cats       : %d%s" % (counts["cats"], "  |r(FERAL!)|n" if state.get("feral_cats") else ""))
    lines.append("  Street Dogs      : %d" % counts["dogs"])
    lines.append("")
    flags = []
    if state.get("feral_cats"):
        flags.append("Stray cats are FERAL and attack rat culprits on sight.")
    if state.get("rat_surge"):
        flags.append("Rat Surge active in the alleys.")
    if state.get("dogs_extinct"):
        flags.append("Street dogs have been wiped out.")
    lines.append("Food Chain Status: " + (" ".join(flags) if flags else "Balanced truce between rats, cats, and street dogs."))
    lines.append("")
    if dogs:
        lines.append("Street Dogs Following You:")
        for d in dogs:
            loyal = "loyal companion" if getattr(d.db, "loyal_to", None) == char.id else "following"
            quirk = getattr(d.db, "dog_quirk", "guardian")
            lines.append("  - %s (%s, quirk: %s)" % (d.tier_name(), loyal, quirk))
    else:
        lines.append("Street Dogs Following You: none (offer butcher scraps with: feed dog)")
    lines.append("Tip: drop butcher scraps (or type bait) in a street room to lure sewer rats.")
    lines.append(bar)
    return "\n".join(lines)
