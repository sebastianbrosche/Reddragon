"""
NPC role hints, town reputation, rulers with tastes, and outlaws.

Sebastian (31 Dec 2026):
  - Every functional NPC gives a short how-I-work hint the first time a
    player under level 10 talks to or looks at it. One hint per NPC type per
    character, then it disappears. 'ask <npc> help' repeats it under level 10.
  - Town reputation per town or island. Kills of town creatures and citizens,
    theft and helping quests move it. Tiers: honoured, liked, neutral,
    disliked, despised. From level 10, disliked NPCs are curt and charge more,
    despised NPCs refuse service and guards may shoo you off.
  - Each town has a ruler with tastes (the Sovereign of the Ascendancy Games
    rules Valenholm). Acts against what the ruler loves cost extra. Killing
    10 street dogs under a dog loving ruler makes you an Outlaw there.

Evennia first: rulers ride on world.dm_persona and world.throne, kills ride on
the combat kill hook next to world.ecosystem, prices ride on
world.shop_economy, and quest credit rides on world.quest_tp.award_quest.
Lines are plain and uncoloured, except the Outlaw warning.
"""

import random
import time

HINT_LEVEL = 10          # hints for players below this level
EFFECT_LEVEL = 10        # reputation effects start at this level
RECOVER_SECONDS = 3600   # one point back toward neutral per hour
DONATE_GOLD_PER_POINT = 10
PARDON_FINE_BASE = 250
PARDON_QUEST_GOAL = 3
OUTLAW_BOUNTY_BASE = 100

TIERS = ("honoured", "liked", "neutral", "disliked", "despised")
HONOURED_AT = 50
LIKED_AT = 15
DISLIKED_AT = -15
DESPISED_AT = -50

# Reputation change per deed.
DEEDS = {
    "dog": -4,
    "cat": -2,
    "town_creature": -2,
    "citizen": -25,
    "guard": -40,
    "theft": -15,
    "quest": 8,
    "pardon_deed": 10,
}

# Loved or hated kinds and the ruler taste that cares about them.
TASTES = {
    "dog_lover": {"label": "a dog lover", "loves": ("dog",), "hates": (), "outlaw_kind": "dog", "threshold": 10},
    "cat_lover": {"label": "a cat lover", "loves": ("cat",), "hates": ("dog",), "outlaw_kind": "cat", "threshold": 10},
    "cat_hater": {"label": "a cat hater", "loves": (), "hates": ("cat",), "outlaw_kind": None, "threshold": 10},
    "merchant_friend": {"label": "a friend of merchants", "loves": ("merchant", "citizen"), "hates": (),
                        "outlaw_kind": "merchant", "threshold": 3},
    "guard_friend": {"label": "a friend of the Watch", "loves": ("guard",), "hates": (),
                     "outlaw_kind": "guard", "threshold": 2},
    "rat_hater": {"label": "a rat hater", "loves": (), "hates": ("rat",), "outlaw_kind": None, "threshold": 10},
}

# The Seven Sovereigns of the Ascendancy Games rule Valenholm (world.dm_persona).
SOVEREIGN_TASTES = {
    "starseed": "dog_lover",        # Queen Maren, Queen of Stray Hounds
    "astronomer": "cat_lover",      # Emperor Vorik
    "butcher": "cat_hater",         # King Aldric
    "bureaucrat": "merchant_friend",  # President Halden
    "warlord": "guard_friend",      # Dictator Kael
    "jester": "rat_hater",          # Lord Torin
    "gossip": "dog_lover",          # Countess Vespera
}

ISLAND_RULERS = {
    "gnosis": ("Warden Pell", "cat_hater"),
    "misty_islands": ("Mistwarden Oona", "cat_lover"),
    "ironcoast_isle": ("Forge Lord Brakka", "merchant_friend"),
    "verdant_holm": ("Grove Reeve Tamsin", "dog_lover"),
    "ravenmoor": ("Moor Baron Corvane", "rat_hater"),
    "sunward_cape": ("Cape Magistrate Solen", "merchant_friend"),
    "frostmere": ("Ice Jarl Hroth", "dog_lover"),
    "north_twin_holm": ("Lighthouse Keeper Ysolde", "cat_lover"),
    "south_twin_holm": ("Harbour Reeve Drake", "guard_friend"),
    "ashenreach_archipelago": ("Ash Elder Morra", "dog_lover"),
    "stormveil_atoll": ("Storm Speaker Kestrel", "cat_lover"),
    "obsidian_expanse": ("Glass Regent Vitrin", "merchant_friend"),
    "shattered_wyrmspire": ("Spire Warden Ossar", "guard_friend"),
}
ISLAND_TASTE_CYCLE = ("dog_lover", "cat_lover", "merchant_friend", "cat_hater", "guard_friend", "rat_hater")

TOWN_NAMES = {"valenholm": "Valenholm"}

ROOM_TAG_TOWNS = {
    "illium_id": "valenholm",
    "verdant_id": "verdant_holm",
    "ravenmoor_id": "ravenmoor",
    "frostmere_id": "frostmere",
}


# ------------------------------------------------------------------ small helpers
def _is_player(char):
    if char is None or not hasattr(char, "db"):
        return False
    if getattr(char.db, "is_monster", False):
        return False
    try:
        return bool(char.has_account)
    except Exception:
        return False


def level_of(char):
    try:
        return max(1, int(getattr(char.db, "level", 1) or 1))
    except (TypeError, ValueError):
        return 1


def _reboot_id():
    try:
        from world import reboot_meta
        return str(reboot_meta.reboot_id())
    except Exception:
        return "R1"


def town_name(town):
    if town in TOWN_NAMES:
        return TOWN_NAMES[town]
    try:
        from world import island_shops
        if town in island_shops.ISLANDS:
            return island_shops.ISLANDS[town]["name"]
    except Exception:
        pass
    return str(town or "").replace("_", " ").title()


def _room_tags(room):
    try:
        return set(cat for _key, cat in room.tags.all(return_key_and_category=True) if cat)
    except Exception:
        return set()


def town_of(obj):
    """Town or island id for a room or an object in a room, or None."""
    if obj is None:
        return None
    room = obj
    try:
        if not obj.is_typeclass("typeclasses.rooms.Room", exact=False):
            room = obj.location
    except Exception:
        room = getattr(obj, "location", None) or obj
    for _ in range(3):
        if room is None:
            return None
        iid = getattr(room.db, "shop_island", None) or getattr(room.db, "island_id", None)
        if iid:
            return "valenholm" if iid in ("aethelgard", "valenholm", "illium") else str(iid)
        cats = _room_tags(room)
        for cat, town in ROOM_TAG_TOWNS.items():
            if cat in cats:
                return town
        if "sunward_id" in cats:
            key = (room.key or "").lower()
            if "north" in key:
                return "north_twin_holm"
            if "south" in key:
                return "south_twin_holm"
            return "sunward_cape"
        if "gnosis_newbie" in cats:
            return "gnosis"
        if getattr(room.db, "ferry_dock", None):
            return str(room.db.ferry_dock)
        # Hidden shops and interiors may sit inside another room.
        room = room.location
    return None


# ------------------------------------------------------------------ rulers
def ruler_of(town):
    """Return dict(name, taste, taste_label, key) for the ruler of a town this reboot."""
    rid = _reboot_id()
    if town == "valenholm":
        try:
            from world import dm_persona, throne
            persona = dm_persona.active_persona()
            slug = persona["slug"]
            if throne.is_monarch_slain():
                return {"name": "the Empty Throne", "taste": None, "taste_label": "no taste at all",
                        "key": "valenholm:%s:empty" % rid}
            taste = SOVEREIGN_TASTES.get(slug)
            return {"name": persona["name"], "taste": taste,
                    "taste_label": TASTES[taste]["label"] if taste else "hard to please",
                    "key": "valenholm:%s:%s" % (rid, slug)}
        except Exception:
            return {"name": "the Sovereign", "taste": "dog_lover", "taste_label": "a dog lover",
                    "key": "valenholm:%s" % rid}
    name, taste = ISLAND_RULERS.get(town, ("%s Reeve" % town_name(town), "dog_lover"))
    # Island rulers can change on reboot: a seeded pick among the tastes.
    import hashlib
    seed = int(hashlib.sha256(("ruler:%s:%s" % (town, rid)).encode("utf-8")).hexdigest()[:8], 16)
    if seed % 3 == 0:
        taste = ISLAND_TASTE_CYCLE[seed % len(ISLAND_TASTE_CYCLE)]
    return {"name": name, "taste": taste, "taste_label": TASTES[taste]["label"],
            "key": "%s:%s:%s" % (town, rid, taste)}


# ------------------------------------------------------------------ reputation store
def _store(char):
    from collections.abc import Mapping

    data = getattr(char.db, "town_reputation", None)
    if not isinstance(data, Mapping):
        return {}
    # Evennia stores dicts as _SaverDict, which is not a dict subclass.
    return {k: (dict(v) if isinstance(v, Mapping) else v) for k, v in data.items()}


def _save(char, data):
    char.db.town_reputation = data


def _plain(value):
    from collections.abc import Mapping

    return dict(value) if isinstance(value, Mapping) else value


def _entry(data, town):
    from collections.abc import Mapping

    e = _plain(data.get(town))
    if not isinstance(e, dict):
        e = {}
    e.setdefault("score", 0)
    e.setdefault("updated", time.time())
    e.setdefault("offenses", {})
    e["offenses"] = _plain(e["offenses"]) if isinstance(_plain(e["offenses"]), dict) else {}
    e.setdefault("outlaw", None)
    e.setdefault("pardon", None)
    e["outlaw"] = _plain(e["outlaw"])
    e["pardon"] = _plain(e["pardon"])
    return e


def _recover(e, now=None):
    now = now or time.time()
    last = float(e.get("updated") or now)
    steps = int((now - last) // RECOVER_SECONDS)
    if steps > 0:
        s = int(e.get("score", 0))
        if s > 0:
            s = max(0, s - steps)
        elif s < 0:
            s = min(0, s + steps)
        e["score"] = s
        e["updated"] = last + steps * RECOVER_SECONDS
    return e


def _sync_ruler(char, town, e):
    """Outlaw status ends when the ruler who declared it is gone."""
    out = e.get("outlaw")
    if out and out.get("ruler") != ruler_of(town)["key"]:
        e["outlaw"] = None
        e["offenses"] = {}
        e["pardon"] = None
        if int(e.get("score", 0)) < DESPISED_AT:
            e["score"] = DESPISED_AT + 5
        try:
            char.msg("The ruler of %s has changed. Your outlawry there is forgotten." % town_name(town))
        except Exception:
            pass
    return e


def score_of(char, town):
    if not town:
        return 0
    data = _store(char)
    e = _sync_ruler(char, town, _recover(_entry(data, town)))
    data[town] = e
    _save(char, data)
    return int(e.get("score", 0))


def tier_for(score):
    if score >= HONOURED_AT:
        return "honoured"
    if score >= LIKED_AT:
        return "liked"
    if score > DISLIKED_AT:
        return "neutral"
    if score > DESPISED_AT:
        return "disliked"
    return "despised"


def tier_of(char, town):
    return tier_for(score_of(char, town))


def is_outlaw(char, town):
    if not town or char is None:
        return False
    data = _store(char)
    e = _sync_ruler(char, town, _entry(data, town))
    data[town] = e
    _save(char, data)
    return bool(e.get("outlaw"))


def outlaw_towns(char):
    data = _store(char)
    out = []
    for town in list(data):
        if is_outlaw(char, town):
            out.append(town)
    return out


def adjust(char, town, delta, reason=""):
    if not town or char is None or not delta:
        return None
    data = _store(char)
    e = _sync_ruler(char, town, _recover(_entry(data, town)))
    before = tier_for(int(e["score"]))
    e["score"] = max(-100, min(100, int(e["score"]) + int(delta)))
    data[town] = e
    _save(char, data)
    after = tier_for(int(e["score"]))
    if before != after and _is_player(char):
        char.msg("%s now considers you %s." % (town_name(town), after))
    return int(e["score"])


def standing(char, town):
    """Effective standing used for NPC behaviour: outlaw beats the tier."""
    if is_outlaw(char, town):
        return "outlaw"
    return tier_of(char, town)


# ------------------------------------------------------------------ deeds
def creature_kind(target):
    """dog, cat, rat, guard, citizen or town_creature for a town victim."""
    if target is None:
        return None
    db = target.db
    text = " ".join(str(x or "") for x in (target.key, getattr(db, "short_name", ""),
                                           getattr(db, "monster_id", ""))).lower()
    if getattr(db, "city_guard", False) or getattr(db, "illium_kind", None) in ("guard", "watchman") \
            or "guard" in text or "watchman" in text:
        return "guard"
    try:
        from world import ecosystem
        sp = ecosystem.species_of_monster(target)
    except Exception:
        sp = getattr(db, "eco_species", None)
    if sp in ("dog", "cat", "rat"):
        if sp == "dog" and not any(w in text for w in ("street", "stray", "mongrel", "alley")) \
                and getattr(db, "eco_species", None) != "dog":
            return "town_creature"
        return sp
    if "mongrel" in text:
        return "dog"
    if getattr(db, "illium_npc", False) or getattr(db, "system_role", None) or getattr(db, "guild_master_for", None):
        return "citizen"
    return "town_creature"


def on_kill(char, target):
    """Called from combat.monster_died for every slain monster."""
    if not _is_player(char) or target is None:
        return
    town = town_of(target) or town_of(char)
    if not town:
        return
    kind = creature_kind(target)
    if kind is None:
        return
    delta = DEEDS.get(kind, -2)
    ruler = ruler_of(town)
    taste = TASTES.get(ruler.get("taste") or "", {})
    loved = kind in taste.get("loves", ()) or (kind == "citizen" and "citizen" in taste.get("loves", ()))
    if loved:
        delta *= 2
    elif kind in taste.get("hates", ()):
        delta = abs(delta) // 2 or 1
    adjust(char, town, delta)
    offense = kind
    if kind == "citizen" and "merchant" in taste.get("loves", ()) and (
            getattr(target.db, "sells", None) or getattr(target.db, "buys", None)):
        offense = "merchant"
    _count_offense(char, town, offense, ruler)


def _count_offense(char, town, kind, ruler):
    taste = TASTES.get(ruler.get("taste") or "", {})
    if not taste.get("outlaw_kind") or taste.get("outlaw_kind") != kind:
        return False
    data = _store(char)
    e = _entry(data, town)
    if e.get("outlaw"):
        return False
    counts = dict(e.get("offenses") or {})
    if counts.get("ruler") != ruler["key"]:
        counts = {"ruler": ruler["key"]}
    counts[kind] = int(counts.get(kind, 0)) + 1
    e["offenses"] = counts
    data[town] = e
    _save(char, data)
    threshold = int(taste.get("threshold", 10))
    if counts[kind] >= threshold:
        make_outlaw(char, town, ruler, kind, counts[kind])
        return True
    left = threshold - counts[kind]
    if _is_player(char) and left <= 3:
        char.msg("|yThe ruler of %s, %s, is %s. %d more and you are an Outlaw here.|n"
                 % (town_name(town), ruler["name"], ruler["taste_label"], left))
    return False


def make_outlaw(char, town, ruler=None, kind="dog", count=10):
    ruler = ruler or ruler_of(town)
    data = _store(char)
    e = _entry(data, town)
    bounty = OUTLAW_BOUNTY_BASE + 10 * level_of(char)
    e["outlaw"] = {"ruler": ruler["key"], "since": time.time(), "bounty": bounty, "kind": kind}
    e["score"] = min(int(e.get("score", 0)), DESPISED_AT - 10)
    e["pardon"] = None
    data[town] = e
    _save(char, data)
    if _is_player(char):
        char.msg("|rOUTLAW! %s, %s of %s, has branded you an Outlaw. Bounty: %d gold. Guards will hunt you. Type pardon to see a way back.|n"
                 % (ruler["name"], ruler["taste_label"], town_name(town), bounty))
    return bounty


def on_theft(char, town=None):
    town = town or town_of(char)
    if not town:
        return
    adjust(char, town, DEEDS["theft"])
    ruler = ruler_of(town)
    _count_offense(char, town, "merchant", ruler)


def on_quest_complete(char, quest_id=""):
    """Helping quests raise standing in the town where the player stands."""
    if not _is_player(char):
        return
    town = town_of(char)
    if not town:
        return
    data = _store(char)
    e = _entry(data, town)
    pardon = e.get("pardon")
    if isinstance(pardon, dict) and e.get("outlaw"):
        pardon["done"] = int(pardon.get("done", 0)) + 1
        e["pardon"] = pardon
        data[town] = e
        _save(char, data)
        if pardon["done"] >= PARDON_QUEST_GOAL:
            clear_outlaw(char, town, "pardon quest")
            return
        char.msg("Pardon quest in %s: %d of %d helping quests done." % (
            town_name(town), pardon["done"], PARDON_QUEST_GOAL))
    adjust(char, town, DEEDS["quest"])


def clear_outlaw(char, town, how="pardon"):
    data = _store(char)
    e = _entry(data, town)
    e["outlaw"] = None
    e["offenses"] = {}
    e["pardon"] = None
    e["score"] = max(int(e.get("score", 0)), DISLIKED_AT + 1)
    data[town] = e
    _save(char, data)
    char.msg("%s is no longer an Outlaw in %s (%s)." % (char.key, town_name(town), how))


# ------------------------------------------------------------------ NPC behaviour
def service_refusal(char, npc=None, town=None):
    """Text if this NPC refuses to serve char, else None. Only from level 10."""
    if not _is_player(char) or level_of(char) < EFFECT_LEVEL:
        return None
    town = town or town_of(npc) or town_of(char)
    if not town:
        return None
    st = standing(char, town)
    if st == "outlaw":
        return "%s says, \"%s\"" % (npc.key if npc else "The keeper", pick(OUTLAW_LINES, char, npc))
    if st == "despised":
        return "%s says, \"%s\"" % (npc.key if npc else "The keeper", pick(DESPISED_LINES, char, npc))
    return None


def curt_line(char, npc=None, town=None):
    if not _is_player(char) or level_of(char) < EFFECT_LEVEL:
        return None
    town = town or town_of(npc) or town_of(char)
    if town and standing(char, town) == "disliked":
        return "%s says, \"%s\"" % (npc.key if npc else "The keeper", pick(DISLIKED_LINES, char, npc))
    return None


def price_factor(char, merchant=None, selling=False):
    """Multiplier for prices from level 10. Buying costs more, selling pays less."""
    if not _is_player(char) or level_of(char) < EFFECT_LEVEL:
        return 1.0
    town = town_of(merchant) or town_of(char)
    if not town:
        return 1.0
    st = standing(char, town)
    if st == "honoured":
        return 0.95 if not selling else 1.05
    if st == "disliked":
        return 1.15 if not selling else 0.85
    if st in ("despised", "outlaw"):
        return 1.30 if not selling else 0.70
    return 1.0


def pick(pool, char=None, npc=None):
    return random.choice(pool)


# ------------------------------------------------------------------ guards
def is_guard(obj):
    if obj is None:
        return False
    db = obj.db
    text = (obj.key or "").lower()
    return bool(getattr(db, "city_guard", False) or getattr(db, "illium_kind", None) in ("guard", "watchman")
                or "guard" in text or "watchman" in text)


def on_enter(char, room=None):
    """Guards react to despised players and hunt outlaws, from level 10."""
    if not _is_player(char) or level_of(char) < EFFECT_LEVEL:
        return None
    room = room or char.location
    town = town_of(room)
    if not town:
        return None
    guards = [o for o in room.contents if o is not char and is_guard(o)]
    if not guards:
        return None
    st = standing(char, town)
    guard = guards[0]
    if st == "outlaw":
        char.msg("|r%s draws steel. \"%s\"|n" % (guard.key, pick(GUARD_OUTLAW_LINES, char, guard)))
        last = float(getattr(char.ndb, "outlaw_guard_hit", 0) or 0)
        if time.time() - last > 20:
            char.ndb.outlaw_guard_hit = time.time()
            try:
                hp = int(char.db.hp or 0)
                dmg = max(1, int(getattr(char.db, "max_hp", hp) or hp) // 10)
                if hp > dmg + 1:
                    char.db.hp = hp - dmg
                    char.msg("%s strikes you for %d damage." % (guard.key, dmg))
            except Exception:
                pass
        return "outlaw"
    if st == "despised":
        char.msg("%s says, \"%s\"" % (guard.key, pick(GUARD_DESPISED_LINES, char, guard)))
        return "despised"
    return None


# ------------------------------------------------------------------ NPC role hints
ROLE_HINTS = {
    "shopkeeper": "Type list to see my goods, buy <number> to buy, and sell <item> to sell. I pay gold.",
    "trainer": "I teach crafts. Type train <craft> here, and recipes to see what you can make.",
    "guild_master": "I am a Guild Master. Type talk <me> to join or advance, and train <skill> to learn.",
    "ferry_captain": "I run the ferry. Type ferries for the times. Boats leave every minute.",
    "banker": "I keep the bank. Type bank to see your account, deposit and withdraw move gold.",
    "healer": "I heal the hurt. Type talk <me> heal, or ask me about blessings.",
    "quest_giver": "I have work for you. Type talk <me> quest, then quests to see your progress.",
    "guard": "I keep the peace. Type talk guard to hear about bounties on street beasts.",
    "innkeeper": "I serve food and drink. Type list to see the menu, and talk <me> rumors for news.",
    "jeweler": "I sell rings and charms. Type list rings or list charms to see them.",
    "beast_buyer": "I buy beast parts for gold. Type list to see my prices, sell <part> to sell.",
    "priest": "I bless adventurers. Type talk <me> to hear what the Cathedral offers.",
}


def npc_role(npc):
    """Role key for a functional NPC, or None if it is not one."""
    if npc is None or not hasattr(npc, "db"):
        return None
    db = npc.db
    if getattr(db, "is_monster", False) and not is_guard(npc):
        return None
    key = (npc.key or "").lower()
    try:
        aliases = [a.lower() for a in npc.aliases.all()]
    except Exception:
        aliases = []
    names = " ".join([key] + aliases)
    if getattr(db, "is_sisong", False):
        return "beast_buyer"
    if getattr(db, "guild_master_for", None):
        return "guild_master"
    if "ferry" in names or "ferryman" in names or "fog-pilot" in names:
        return "ferry_captain"
    if is_guard(npc) and not (getattr(db, "sells", None) or getattr(db, "buys", None)):
        return "guard"
    role = getattr(db, "system_role", None)
    sid = str(getattr(db, "system_id", "") or "")
    if role == "mail" or "bank" in sid or "bank" in key:
        return "banker"
    if role == "blesser" or "priest" in key or "prelate" in key:
        return "priest"
    if "healer" in key or "heal" in sid:
        return "healer"
    if getattr(db, "is_jeweler", False):
        return "jeweler"
    if "orla" in sid or "innkeeper" in key:
        return "innkeeper"
    if getattr(db, "quest_giver_id", None) or getattr(db, "is_quest_npc", False) \
            or getattr(db, "illium_kind", None) == "questgiver":
        return "quest_giver"
    if role == "crafter" or getattr(db, "teaches", None):
        return "trainer"
    if getattr(db, "sells", None) or getattr(db, "buys", None) or role == "merchant":
        return "shopkeeper"
    if getattr(db, "is_npc", False):
        return "quest_giver"
    try:
        if npc.is_typeclass("typeclasses.cityfolk.CityNPC", exact=False):
            return "quest_giver"
    except Exception:
        pass
    return None


def role_hint(npc, role=None):
    role = role or npc_role(npc)
    if not role:
        return None
    text = ROLE_HINTS[role]
    short = (getattr(npc.db, "short_name", None) or npc.key or "").strip()
    from world.formatting import wrap_plain
    text = text.replace("<me>", short.split(",")[0].lower() if short else "me")
    return "\n".join(wrap_plain(text, 38))


def maybe_hint(char, npc, repeat=False):
    """Hint text for a player under level 10, or None. Marks the role as seen."""
    if not _is_player(char) or level_of(char) >= HINT_LEVEL:
        return None
    role = npc_role(npc)
    if not role:
        return None
    seen = list(getattr(char.db, "npc_role_hints_seen", None) or [])
    if role in seen and not repeat:
        return None
    if role not in seen:
        seen.append(role)
        char.db.npc_role_hints_seen = seen
    return role_hint(npc, role)


def look_suffix(looker, obj):
    """Extra text appended when looking at an NPC or a player."""
    out = []
    try:
        if obj is not looker and _is_player(obj):
            towns = outlaw_towns(obj)
            if towns:
                out.append("|r[Outlaw of %s]|n" % ", ".join(town_name(t) for t in towns))
        hint = maybe_hint(looker, obj)
        if hint:
            out.append(hint)
    except Exception:
        pass
    return "\n".join(out)


def handle_talk(caller, target, topic, verb="talk"):
    """Talk hook. Returns True if the reply was fully handled here."""
    if target is None or not _is_player(caller):
        return False
    topic = (topic or "").strip().lower()
    role = npc_role(target)
    wants_help = verb == "ask" and topic in ("help", "hint", "hints", "how")
    if wants_help and role:
        if level_of(caller) < HINT_LEVEL:
            caller.msg("%s says, \"%s\"" % (target.key, maybe_hint(caller, target, repeat=True)))
        else:
            caller.msg("%s says, \"You are past needing my hints.\"" % target.key)
        return True
    refusal = service_refusal(caller, target)
    if refusal and role and role != "guard":
        caller.msg(refusal)
        return True
    try:
        from world import barbarian_raids

        raid_line = barbarian_raids.npc_line(target)
        if raid_line and role:
            caller.msg(raid_line)
            return True
    except Exception:
        pass
    curt = curt_line(caller, target)
    if curt and role:
        caller.msg(curt)
    hint = maybe_hint(caller, target)
    if hint:
        caller.msg(hint)
    return False


# ------------------------------------------------------------------ commands text
def reputation_text(char):
    data = _store(char)
    towns = sorted(set(list(data) + ["valenholm"]))
    here = town_of(char)
    if here and here not in towns:
        towns.append(here)
    lines = ["Your standing in the towns:"]
    for town in towns:
        ruler = ruler_of(town)
        st = standing(char, town)
        score = score_of(char, town)
        mark = " (here)" if town == here else ""
        lines.append("%s%s: %s (%d)" % (town_name(town), mark, st, score))
        lines.append("  Ruler: %s, %s" % (ruler["name"], ruler["taste_label"]))
        e = _entry(_store(char), town)
        if e.get("outlaw"):
            lines.append("|r  OUTLAW. Bounty %d gold.|n" % int(e["outlaw"].get("bounty", 0)))
            if isinstance(e.get("pardon"), dict):
                lines.append("  Pardon quest: %d of %d" % (int(e["pardon"].get("done", 0)), PARDON_QUEST_GOAL))
    lines.append("Donate gold or finish helping")
    lines.append("quests to improve your standing.")
    return "\n".join(lines)


def donate(char, amount):
    town = town_of(char)
    if not town:
        return "There is no town treasury here."
    try:
        amount = int(amount)
    except (TypeError, ValueError):
        return "Donate how much gold? Try donate 50."
    if amount <= 0:
        return "Donate a positive amount of gold."
    from world import shop_economy
    have = shop_economy.purse(char)
    if have < amount:
        return "You carry only %s." % shop_economy.gold_text(have)
    shop_economy.add_purse(char, -amount)
    pts = max(1, amount // DONATE_GOLD_PER_POINT)
    adjust(char, town, pts)
    return "You donate %d gold to %s. Your standing there rises by %d." % (amount, town_name(town), pts)


def pardon(char, arg=""):
    town = town_of(char)
    if not town:
        return "There is no ruler here to pardon you."
    if not is_outlaw(char, town):
        return "You are not an Outlaw in %s." % town_name(town)
    data = _store(char)
    e = _entry(data, town)
    fine = PARDON_FINE_BASE + int(e["outlaw"].get("bounty", 0))
    arg = (arg or "").strip().lower()
    if arg == "fine":
        from world import shop_economy
        have = shop_economy.purse(char)
        if have < fine:
            return "The fine is %d gold. You carry only %s." % (fine, shop_economy.gold_text(have))
        shop_economy.add_purse(char, -fine)
        clear_outlaw(char, town, "fine of %d gold paid" % fine)
        return ""
    if arg == "quest":
        e["pardon"] = {"done": 0}
        data[town] = e
        _save(char, data)
        return "Pardon quest accepted. Finish %d helping quests in %s to earn your pardon." % (
            PARDON_QUEST_GOAL, town_name(town))
    return "\n".join([
        "You are an Outlaw in %s." % town_name(town),
        "Pay the fine: pardon fine (%d gold)" % fine,
        "Or earn it: pardon quest",
        "(%d helping quests in this town)" % PARDON_QUEST_GOAL,
        "Or wait for the ruler to change.",
    ])


def who_tag(char):
    towns = outlaw_towns(char)
    return " |r[OUTLAW]|n" if towns else ""


# ------------------------------------------------------------------ line pools (plain, deadpan)
DISLIKED_LINES = (
    "I serve you. Enjoying it is optional.",
    "Prices are higher for people like you.",
    "Make it quick. Others pay better.",
    "I remember what you did. Sadly.",
    "Coin first. Conversation never.",
    "You again. The day was going well.",
    "I will sell to you. I will not smile.",
    "Keep your hands where I can see them.",
    "The town talks. None of it is kind.",
    "Buy something, or admire the door.",
    "I am polite by contract only.",
    "Your bad name arrived before you.",
    "Do not lean on the counter.",
    "I have served worse. Give me a moment.",
    "State your business. Briefly.",
    "Not friends. Barely trade, even.",
    "The good stock is not for you today.",
    "I count the goods after you leave.",
    "You may look. You may pay more.",
    "Speak, pay, and go.",
    "My patience is on back order.",
    "I heard about the dogs. Everyone did.",
)

DESPISED_LINES = (
    "No. Not to you. Not today.",
    "I do not trade with the despised.",
    "The door is behind you. Use it.",
    "My goods are not for your hands.",
    "Come back when the town forgets you.",
    "I would rather sell to a rat.",
    "You are not welcome in this shop.",
    "Leave, before I call the Watch.",
    "Nothing here is for sale to you.",
    "I know your face. That is the problem.",
    "The town has decided about you.",
    "Try another town. Or another life.",
    "I am closed. To you, specifically.",
    "Your gold spends. Your name does not.",
    "I will not be seen dealing with you.",
    "Go. The floor is cleaner without you.",
    "Despised means despised. Ask anyone.",
    "Even the rats avoid your company.",
    "I have nothing to say to you.",
    "Not a crumb. Not a nail. Nothing.",
    "Do your penance, then come back.",
    "The ledger says no, in red.",
)

OUTLAW_LINES = (
    "Outlaws get nothing here but the door.",
    "There is a bounty on you. Tempting.",
    "The ruler wants you gone. So do I.",
    "Guards! No? Then leave anyway.",
    "An Outlaw in my shop. Bold. Still no.",
    "Your poster is up. Not flattering.",
    "Pay your fine, then we can talk.",
    "I do not sell to wanted criminals.",
    "The Watch is looking for you.",
    "Out. Now. Before I shout.",
    "The law is clear. So is my answer.",
    "No goods, no gold, no welcome.",
    "You should be running, not shopping.",
    "I will not hang for selling to you.",
    "Come back pardoned or not at all.",
    "Every guard in town knows your name.",
    "Outlaws pay with necks, not coin.",
    "You were never here. I saw nothing.",
    "The ruler has spoken. I agree.",
    "Try the dungeon. They serve everyone.",
    "Wanted posters make poor customers.",
    "Leave, Outlaw, while you can walk.",
)

GUARD_OUTLAW_LINES = (
    "Outlaw! You have some nerve.",
    "There is a bounty on your head.",
    "The ruler wants you in chains.",
    "Stop there, Outlaw.",
    "You are wanted. Hold still.",
    "I know that face from the poster.",
    "Outlaws do not stroll through here.",
    "Surrender, or keep bleeding.",
    "The Watch remembers the dogs.",
    "Your bounty would fix my roof.",
)

GUARD_DESPISED_LINES = (
    "Move along. You are not liked here.",
    "The town despises you. So do I.",
    "Keep walking. I am watching.",
    "Do not start trouble.",
    "We know what you are.",
    "Behave, or leave town.",
    "Eyes on you, troublemaker.",
    "No sudden moves.",
    "You are not welcome. Noted.",
    "Step carefully.",
)
