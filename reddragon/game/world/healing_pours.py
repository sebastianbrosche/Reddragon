"""Random healing potion loot and pouring healing potions onto things."""

import random
import re
import time
from collections.abc import Mapping

NORMAL_CHANCE = 0.06
BOSS_CHANCE = 0.15
DROP_BASE_VALUE = 5
POTION_GOOD = "hp healing potion"

_rng = random.Random()

DOG_LINES = (
    "You pour the potion over {t}. It licks the bottle clean and looks offended that there is no more.",
    "You pour the potion over {t}. It shakes itself, healing three nearby pebbles.",
    "You soak {t} in red potion. It looks much healthier and slightly betrayed.",
    "You tip the potion onto {t}. The wounds close. The indignity remains.",
    "You pour the potion over {t}. It wags its tail and waits for a second course.",
    "The potion runs over {t}. It smells itself and approves of the new perfume.",
    "You empty the vial over {t}. It licks every reachable drop, including some of your boot.",
    "You pour the potion onto {t}. It perks up and asks, with its eyes, where the snack is.",
    "A splash of red potion lands on {t}. It looks at you as if you just invented rain.",
    "You pour the potion over {t}. It gives a contented grunt and rolls over for the other side.",
    "You baptize {t} in healing potion. It accepts the religion and requests another.",
    "The potion closes the wounds of {t}. It scratches behind an ear to test the repair.",
    "You pour the potion over {t}. It sniffs the empty bottle twice. Still empty.",
    "You douse {t} with healing potion. It stands taller, mostly to see into your pockets.",
    "You pour the potion over {t}. Not a scratch left. It seems disappointed about the bath.",
    "You tip your potion onto {t}. It nudges your hand, checking for a refill.",
    "The healing potion soaks into {t}. It yawns as though this happens every day.",
    "You pour the potion over {t}. It circles twice and declares itself fully serviced.",
    "You splash the potion over {t}. It examines one paw, then offers the other.",
    "You pour the potion onto {t}. It rubs against your leg, sharing the dampness.",
    "You empty the potion over {t}. It looks fine now and already bored with good health.",
    "You pour the potion over {t}. It perks up with the energy of something that just found a sausage.",
)

ENEMY_LINES = (
    "You heal {t}. It looks confused, then grateful, then stabs you.",
    "You pour a healing potion over {t}. It thanks you by aiming for your throat.",
    "You heal {t}. It seems touched. Not touched enough to stop fighting.",
    "You douse {t} with healing potion. Mercy was a tactical error, as usual.",
    "You heal {t}. It tests its restored limbs by swinging at you.",
    "You pour the potion onto {t}. It feels wonderful and remains deeply unpleasant.",
    "You heal {t}. Somewhere, your guild instructor wakes up in a cold sweat.",
    "You heal {t}. It nods politely and resumes trying to kill you.",
    "You splash healing potion over {t}. It appears ready for another round. You less so.",
    "You heal {t}. It looks at you with suspicion, then with renewed enthusiasm.",
    "You waste a perfectly good potion on {t}. Congratulations to both of you, mostly to {t}.",
    "You heal {t}. It stretches, cracks a joint, and charges again.",
    "You pour your potion over {t}. Charity begins at home. This is elsewhere.",
    "You heal {t}. It gives you a look that says the fight is still on.",
    "You heal {t}. It admires the results and prepares to undo your hard work.",
    "You drench {t} in healing potion. It grins. You have made its day.",
    "You heal {t}. The two of you now share a bond. It is still mostly violence.",
    "You empty your potion onto {t}. It reconsiders nothing.",
    "You heal {t}. It accepts your gift and declines to leave a tip.",
    "You heal {t}. It stands up straight and chooses violence once more.",
    "You pour the potion over {t}. If kindness won battles, this would be over.",
    "You heal {t}. Its wounds vanish. So does your advantage.",
)

OBJECT_LINES = (
    "You pour the potion over {t}. Now it is wet. The potion is wasted.",
    "You splash the potion onto {t}. It gleams briefly and remains exactly what it was.",
    "You empty the potion onto {t}. Red liquid drips off. A fine polishing job, at a terrible price.",
    "You douse {t} with healing potion. It is now damp and no healthier.",
    "You pour the potion onto {t}. The stain will outlive your embarrassment.",
    "You tip the vial over {t}. Nothing happens, but in red.",
    "The potion washes over {t}. At least that spot is clean now.",
    "You pour the potion onto {t}. It absorbs the attention and very little of the liquid.",
    "You soak {t} with healing potion. The apothecary would like a word.",
    "You pour the potion over {t}. A small red puddle forms. The puddle feels great.",
    "You splash {t} with potion. It did not ask for this. It cannot ask for anything.",
    "You empty the potion onto {t}. Your bottle is empty and your target is sticky.",
    "You pour the potion over {t}. It has never been wetter. That is the full report.",
    "The healing potion drips down {t}. Magic is wasted on some things.",
    "You pour the potion onto {t}. You have successfully invented a wet object.",
    "You splash the potion over {t}. It sits there, moist and unimpressed.",
    "You drench {t} with healing potion. The liquid runs away, as if embarrassed for you.",
    "You pour the potion onto {t}. It develops a lovely crimson sheen. Useless, but lovely.",
    "You tip the potion over {t}. Drip. Drip. That was your potion.",
    "You pour the potion onto {t}. Whatever you expected, the result is dampness.",
    "You empty your potion over {t}. The only thing healed is a patch of thirsty dust.",
    "You soak {t} with potion. You could have just drunk it. Hindsight is wonderful.",
)

SELF_LINES = (
    "You pour the potion over your own head. It heals you, and your hair will smell of yarrow for days.",
    "You empty the potion onto yourself. There is a simpler method. It is called drinking.",
    "You splash the healing potion over yourself. Effective, if unnecessarily theatrical.",
    "You pour the potion down your collar. Your wounds close. Your shirt files a complaint.",
    "You douse yourself with healing potion. At least the potion found you.",
    "You pour the potion over your arms. The magic works. The laundry does not.",
    "You tip the vial onto yourself and catch a few drops with your tongue.",
    "You soak yourself in healing potion. You feel better and look ridiculous.",
    "You pour the potion over yourself. A strange ritual, but your wounds approve.",
    "You empty the potion over yourself. The mouth was right there.",
    "You splash healing potion on yourself. You are cured, sticky, and slightly proud.",
    "You pour the potion onto your shoulders. Gravity does most of the healing.",
    "You drench yourself with the potion. You heal. So does a cut you had forgotten about.",
    "You pour the potion over yourself. Nobody here questions your methods. Out loud.",
    "You tip the healing potion onto your head. Health is health.",
    "You pour the potion over your hands. Clean hands, closed wounds.",
    "You splash yourself with healing potion. It beats standing still and bleeding.",
    "You pour the potion down your front. The apothecary never specified the entrance.",
    "You empty the vial over yourself. You feel refreshed, like a very expensive plant.",
    "You pour the potion over yourself. It works, against all dignity.",
)

FRIEND_LINES = (
    "You pour the potion over {t}. It works, which excuses very little.",
    "You splash healing potion onto {t}. A thank you would be nice.",
    "You empty the potion over {t}. Consider it a very damp act of kindness.",
    "You pour the potion onto {t}. The wounds close, and the surprise lingers.",
    "You douse {t} with healing potion. An unorthodox bedside manner.",
    "You tip the potion over {t}. The bottle is empty. The good deed is done.",
    "You pour the potion over {t}. They wipe their face and feel much better.",
    "You splash potion over {t}. It is free medicine. Nobody promised it would be dry.",
    "You pour the potion onto {t}. A little warning might have been polite.",
    "You drench {t} with healing potion. Health restored, composure pending.",
    "You empty the vial over {t}. The magic sinks in. The rest drips onto the floor.",
    "You pour the potion over {t}. They look healed and mildly damp.",
    "You splash the potion onto {t}. A generous gesture with questionable aim.",
    "You pour the potion over {t}. They wring out a sleeve.",
    "You tip the healing potion onto {t}. It is the thought that counts.",
    "You pour the potion over {t}. The wounds vanish under a red shower.",
    "You give {t} a generous dose of potion, mostly on the outside.",
    "You pour the potion onto {t}. They blink, then seem grateful.",
    "You splash {t} with healing potion. Another satisfied, slightly wet patient.",
    "You empty the potion over {t}. The healer's guild prefers cups, but this works.",
)


def _int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def is_boss(monster):
    db = monster.db
    for flag in ("is_boss", "boss", "is_world_boss", "sovereign_boss", "is_sovereign_boss",
                 "undercroft_boss", "quest_boss", "lowbie_boss", "secret_boss"):
        if getattr(db, flag, False):
            return True
    behavior = db.behavior
    if isinstance(behavior, Mapping) and behavior.get("boss"):
        return True
    flags = db.flags
    if isinstance(flags, (list, tuple, set)) or hasattr(flags, "__contains__") and isinstance(flags, str):
        if any(f in flags for f in ("lowbie_boss", "secret_boss")) or (
            not isinstance(flags, str) and "boss" in flags
        ):
            return True
    for key in ("tier", "monster_tier", "xp_tier", "rank", "surge_tier"):
        if str(getattr(db, key, "") or "").lower() in ("boss", "world_boss", "sovereign"):
            return True
    name = " ".join(str(x or "") for x in (monster.key, db.short_name)).lower()
    if re.search(r"\b(boss|chieftain|chief|warlord|overlord|matriarch|brood queen)\b", name):
        return True
    try:
        if monster.tags.has("boss"):
            return True
    except Exception:
        pass
    return False


def drop_chance(monster, corpse=True):
    if monster is None or corpse is None:
        return 0.0
    from world import combat_prose, corpse_ecosystem, dog_companion, monsters

    db = monster.db
    if db.no_corpse or db.fixed_cockroach or db.stomp_only or corpse_ecosystem.is_risen_undead(monster):
        return 0.0
    words = dog_companion._tokens(monster)
    if words & {"roach", "cockroach"}:
        return 0.0
    if db.summoned or combat_prose.is_stompable_roach(monster):
        return 0.0
    if is_boss(monster):
        return BOSS_CHANCE
    lvl = _int(db.level, 1) or 1
    tiny = (set(combat_prose.TINY_CRITTER_WORDS) | set(dog_companion.EXTRA_TINY)) - {"pip", "urchin"}
    large = words & {"giant", "huge", "enormous", "colossal", "gargantuan", "king", "queen"}
    if lvl <= 3 and words & tiny and not large and not monsters.is_sentient_monster(monster):
        return 0.0
    if dog_companion.is_swallowable(monster):
        return 0.0
    return NORMAL_CHANCE


def drop_potion_in_corpse(monster, corpse, rng=None):
    if corpse is None or corpse.attributes.get("potion_roll_done"):
        return None
    corpse.db.potion_roll_done = True
    chance = drop_chance(monster, corpse)
    if chance <= 0:
        return None
    rng = rng or _rng
    if rng.random() >= chance:
        return None
    from world import evennia_systems, shop_economy

    shop_economy.register_goods()
    potion = evennia_systems.spawn_good(POTION_GOOD, corpse)
    if "potion" not in [a.lower() for a in potion.aliases.all()]:
        potion.aliases.add("potion")
    potion.db.dropped_healing_potion = True
    potion.db.from_corpse = True
    potion.db.value = DROP_BASE_VALUE
    potion.db.shop_base_price = DROP_BASE_VALUE
    return potion


def healing_amount(item):
    """Return the same HP amount the item restores when drunk, or 0."""
    if item is None or not hasattr(item, "db"):
        return 0
    db = item.db
    if db.empty or db.alchemical_dud_id:
        return 0
    from world.potions_and_scrolls import ALL_CONSUMABLES

    cid = re.sub(r"[^a-z0-9]+", "_", str(db.consumable_id or "").strip().lower()).strip("_")
    if cid in ALL_CONSUMABLES:
        spec = ALL_CONSUMABLES[cid]
        if spec.get("lane") != "potion" and spec.get("lane") != "legendary":
            return 0
        return max(0, _int(spec.get("effects", {}).get("heal_hp")))
    name = str(item.key or "").lower()
    if db.consumable_type != "potion" and not (
        db.shop_potion or ("potion" in name and (db.effect or db.effects))
    ):
        return 0
    for raw in (db.effect, db.effects):
        if isinstance(raw, Mapping) or hasattr(raw, "items"):
            eff = dict(raw)
            if "heal_hp" in eff:
                value = eff["heal_hp"]
                if isinstance(value, str) and not value.isdigit():
                    return {"minor": 25, "lesser": 60, "normal": 120, "greater": 260,
                            "superior": 520}.get(value.lower(), 60)
                return max(0, _int(value))
    return 0


def _clean(text):
    return " ".join(str(text or "").replace("|", "").split())


def _tell(char, text):
    from world.formatting import wrap_plain

    char.msg("\n".join(wrap_plain(text, width=38)))


def _cap(text):
    return text[:1].upper() + text[1:]


def _is_creature(obj):
    if obj.db.is_corpse:
        return False
    return bool(obj.db.is_monster or obj.is_typeclass("typeclasses.characters.Character"))


def _player(obj):
    try:
        return bool(not obj.db.is_monster and (
            obj.has_account or obj.db_account_id or obj.sessions.count()
        ))
    except Exception:
        return False


def _name(obj, caller):
    if obj == caller:
        return "yourself"
    raw = _clean(obj.key if (_player(obj) or obj.is_typeclass("typeclasses.cityfolk.CityNPC"))
                 else (obj.db.short_name or obj.key))
    raw = re.sub(r"^corpse of ", "corpse of ", raw)
    if _player(obj) or obj.db.proper_name or obj.is_typeclass("typeclasses.cityfolk.CityNPC"):
        return raw
    low = raw.lower()
    for article in ("a ", "an ", "the "):
        if low.startswith(article):
            raw = raw[len(article):]
            break
    return "the " + raw.lower()


SELF_WORDS = {"me", "myself", "self", "my self"}
SCENERY = {
    "ground", "floor", "wall", "walls", "ceiling", "air", "thin air", "water", "puddle",
    "fire", "grave", "door", "room", "here", "sky", "dirt", "grass", "stone", "stones",
}


def _strip_possessive(text, caller):
    q = str(text or "").strip().lower()
    q = " ".join(q.split())
    for prefix in ("the ", "a ", "an ", "my ", "your "):
        if q.startswith(prefix):
            q = q[len(prefix):]
            break
    return q


def find_target(caller, text, item=None):
    """Return (object, abstract description)."""
    from commands import targeting
    from world.dog_companion import is_loyal

    raw = " ".join(str(text or "").split())
    q = _strip_possessive(raw, caller)
    if not q:
        return None, None
    if q in SELF_WORDS or q == str(caller.key).lower():
        return caller, None
    room = caller.location
    nearby = []
    if room:
        nearby.extend(o for o in room.contents if o != caller)
    inventory = list(caller.contents)
    candidates = []
    for o in nearby + inventory:
        if o not in candidates and o.access(caller, "view"):
            candidates.append(o)

    parsed = targeting.parse_query(q)
    if parsed.all:
        parsed_text = parsed.text
    else:
        parsed_text = parsed.text

    if parsed_text in ("enemy", "foe", "target", "mob", "opponent"):
        current = caller.ndb.combat_target
        if current and current.location == room and current in candidates:
            return current, None

    matches = targeting.match_candidates(candidates, parsed_text) if parsed_text else []
    if parsed_text:
        for o in candidates:
            short = str(o.db.short_name or "").lower()
            if short and parsed_text in short and o not in matches:
                matches.append(o)
            elif is_loyal(o, caller) and parsed_text in ("dog", "companion", "pet", "puppy") and o not in matches:
                matches.append(o)
    if parsed_text in ("companion", "pet"):
        for o in candidates:
            if o not in matches and (is_loyal(o, caller)):
                matches.append(o)
    if parsed_text in ("mob", "monster", "monsters", "enemy", "foe") and not matches:
        matches = [o for o in nearby if o.db.is_monster and o in candidates and not is_loyal(o, caller)]

    # Prefer the caller's own dog unless the player names an exact other object.
    loyal = [o for o in matches if is_loyal(o, caller)]
    exact = [o for o in matches if parsed_text in [n.lower() for n in [o.key] + list(o.aliases.all()) if n]]
    ordered = []
    rest = [o for o in matches if o not in ordered]
    if loyal and not (exact and not any(o in exact for o in loyal) and parsed_text != "dog"):
        ordered.extend(loyal)
    for group in (
        [o for o in exact if o.location == room],
        [o for o in exact if o.location == caller],
        [o for o in rest if o.location == room and _is_creature(o)],
        [o for o in rest if o.location == room],
        [o for o in rest if o.location == caller and o != item],
        rest,
    ):
        for o in group:
            if o not in ordered:
                ordered.append(o)
    if ordered:
        if parsed.ordinal is not None:
            if 1 <= parsed.ordinal <= len(ordered):
                return ordered[parsed.ordinal - 1], None
        else:
            return ordered[0], None
    return None, _clean(q)


def _potion_match(item, query):
    """0 no match, 1 partial, 2 exact name."""
    q = " ".join(str(query or "").lower().split())
    for prefix in ("the ", "a ", "an ", "my "):
        if q.startswith(prefix):
            q = q[len(prefix):]
            break
    if not q:
        return 0
    names = [str(item.key or "").lower()] + [str(a).lower() for a in item.aliases.all()]
    if q in names:
        return 2
    from commands.targeting import match_candidates

    return 1 if match_candidates([item], q) else 0


def _find_potion(potions, query):
    best = None
    score = 0
    for p in potions:
        s = _potion_match(p, query)
        if s > score:
            best, score = p, s
    return best, score


def _has_other_item(caller, query):
    q = " ".join(str(query or "").lower().split())
    for prefix in ("the ", "a ", "an ", "my "):
        if q.startswith(prefix):
            q = q[len(prefix):]
            break
    if not q:
        return False
    for o in caller.contents:
        if healing_amount(o):
            continue
        names = [str(o.key or "").lower()] + [str(a).lower() for a in o.aliases.all()]
        if q in names:
            return True
    return False


def _enemy(caller, target):
    from world.dog_companion import is_companion

    if target == caller:
        return False
    fighting = list(caller.ndb.engaged_mobs or [])
    if caller.ndb.combat_target:
        fighting.append(caller.ndb.combat_target)
    if target in fighting or target.ndb.combat_target == caller:
        return True
    db = target.db
    if is_companion(target):
        return False
    if db.following_char_id == caller.id or db.loyal_to == caller.id or db.owner_id == caller.id:
        return False
    if db.is_monster:
        if any(getattr(db, f, False) for f in ("is_friendly", "friendly", "is_peaceful", "peaceful", "is_pet")):
            return False
        return True
    return False


def _animal(target):
    from world import corpse_ecosystem, monsters
    from world.dog_companion import is_feedable_dog

    if is_feedable_dog(target):
        return True
    if target.is_typeclass("typeclasses.monsters.Monster") or target.db.is_monster:
        return not monsters.is_sentient_monster(target) and not corpse_ecosystem.is_undead_monster(target)
    return False


def handle_pour(caller, lhs, rhs):
    """Handle pouring a healing potion. Return False to preserve other pour uses."""
    potions = [o for o in caller.contents if healing_amount(o) > 0]
    if not potions:
        return False
    lhs = " ".join(str(lhs or "").split())
    if rhs is not None:
        lhs_parts = (lhs, " ".join(str(rhs).split()))
        item, _ = _find_potion(potions, lhs_parts[0])
        if item is None or _has_other_item(caller, lhs_parts[0]):
            return False
        target_text = lhs_parts[1]
    else:
        words = lhs.split()
        if len(words) < 2:
            item, _ = _find_potion(potions, lhs)
            if item is None or _has_other_item(caller, lhs):
                return False
            _tell(caller, "Pour the potion on what? Usage: pour <potion> on <target>")
            return True
        options = []
        for i in range(1, len(words)):
            left = " ".join(words[:i])
            right = " ".join(words[i:])
            found, score = _find_potion(potions, left)
            if found is None:
                continue
            target, _ = find_target(caller, right, found)
            options.append((int(target is not None), score, -i, found, right))
        if not options:
            return False
        options.sort(key=lambda x: x[:3], reverse=True)
        _, _, neg_i, item, target_text = options[0]
        if _has_other_item(caller, " ".join(words[:-neg_i])):
            return False

    if not target_text:
        _tell(caller, "Pour the potion on what? Usage: pour <potion> on <target>")
        return True

    target, abstract = find_target(caller, target_text, item)
    amount = healing_amount(item)
    room = caller.location
    status = ""

    creature = target is not None and _is_creature(target)
    if creature:
        db = target.db
        if target == caller or (_player(target)) or target.is_typeclass("typeclasses.cityfolk.CityNPC"):
            from world import combat
            combat.ensure_player_stats(target)
        if db.hp is not None and _int(db.hp) <= 0:
            creature = False

    if target is not None:
        t = _name(target, caller)
    else:
        abstract = abstract or "the air"
        t = "the " + abstract

    if creature:
        db = target.db
        before = _int(db.hp)
        mx = _int(db.max_hp, before) or max(before, 1)
        after = before if before >= mx else min(mx, before + amount)
        db.hp = after
        healed = after - before
        if target == caller:
            pool = SELF_LINES
        elif _enemy(caller, target):
            pool = ENEMY_LINES
        elif _animal(target):
            pool = DOG_LINES
        else:
            pool = FRIEND_LINES
        status = "%s %s %d HP (%d/%d)." % ("You" if target == caller else _cap(t), "recover" if target == caller else "recovers", healed, after, mx)
        target_message_hp = healed
    else:
        pool = OBJECT_LINES
        target_message_hp = 0

    line = random.choice(pool).format(t=t)

    cid = re.sub(r"[^a-z0-9]+", "_", str(item.db.consumable_id or "").strip().lower()).strip("_")
    if cid:
        # Start the usual cooldown without refusing the pour if one is already running.
        from world.potions_and_scrolls import ALL_CONSUMABLES
        if cid in ALL_CONSUMABLES:
            from commands.v5_commands import _get_cooldown_tracker
            tracker = _get_cooldown_tracker(caller)
            spec = ALL_CONSUMABLES[cid]
            now = time.time()
            lane = spec["lane"]
            if tracker.remaining(lane, now) <= 0:
                tracker.start(lane, tracker.effective_cooldown(lane, spec["base_cooldown_s"], now), now)

    item.delete()
    _tell(caller, line + ("\n" + status if status else ""))
    if room:
        if target == caller:
            action = "%s pours a healing potion over themselves." % caller.key
        else:
            action = "%s pours a healing potion over %s." % (caller.key, t)
        excluded = [caller]
        if creature and target != caller:
            excluded.append(target)
            _tell(target, "%s pours a healing potion over you. You recover %d HP (%d/%d)." % (
                caller.key, target_message_hp, _int(target.db.hp), _int(target.db.max_hp)))
        room.msg_contents(action, exclude=excluded)
    return True
