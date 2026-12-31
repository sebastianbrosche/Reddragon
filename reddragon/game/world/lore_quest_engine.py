"""
Lore quest chains for HOLM (Sebastian, 31 Dec 2026).

Every lore entry has a quest. Doing the quest explains the lore, and the
lore you learn hints at new things, such as where a branch trainer keeps
hall. Quests are data: world/lore_quests/*.yaml, loaded at use.

Step types (in order, one at a time):
  talk     talk to or ask an NPC (optional topic)
  goto     enter a room
  kill     slay a kind of monster (optional count)
  fetch    carry an item
  examine  look at an object
  say      say a phrase
  deliver  give a carried quest item to an NPC (ask <npc> about <item>)

On completion a quest may give XP (a small share of the next level, never
a shortcut), gold, items, lore unlocks and hints. Lore unlocks are stored
in char.db.lore_unlocked (a list of topic keys) for the lore command.
Hints are stored in char.db.lore_hints and read with journal.

Evennia native check: contrib.tutorials.evadventure.quests keeps one Python
class per quest and stores those classes on the character, so it cannot
load quests from data. contrib.game_systems.achievements tracks counts of
one condition, not ordered steps. Quest state here is plain Evennia
Attributes, like the other HOLM quests.

State on the character:
  db.lore_quest_state  {quest key: {"status", "step", "count"}}
  db.lore_unlocked     list of lore topic keys
  db.lore_hints        list of {"id", "text", "kind", "target", "quest"}

No em dashes or en dashes.
"""

import glob
import re
import os
import textwrap

import yaml

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lore_quests")
LORE_DIR = "/workspace/holm_research/lore"
WIDTH = 38
STEP_TYPES = ("talk", "goto", "kill", "fetch", "examine", "say", "deliver")
XP_SHARE = 0.25

_CACHE = {"stamp": None, "quests": None, "lore": None}


# ------------------------------------------------------------------ loading
def _files():
    files = sorted(glob.glob(os.path.join(DATA_DIR, "*.yaml")))
    if not any(os.path.basename(f) == "20_lore_quests.yaml" for f in files):
        path = os.path.join(LORE_DIR, "quests.yaml")
        if os.path.exists(path):
            files.append(path)
    return files


def _stamp(files):
    out = []
    for f in files:
        try:
            out.append((f, os.path.getmtime(f)))
        except OSError:
            pass
    return tuple(out)


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]


def _norm(text):
    return " ".join(str(text or "").lower().replace("_", " ").replace("-", " ").split())


def _load_yaml(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return yaml.safe_load(fh) or {}
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return {}


def _quest_list(data):
    if isinstance(data, list):
        return [q for q in data if isinstance(q, dict)]
    if isinstance(data, dict):
        raw = data.get("quests", data)
        if isinstance(raw, dict):
            out = []
            for key, q in raw.items():
                if isinstance(q, dict):
                    q = dict(q)
                    q.setdefault("key", key)
                    out.append(q)
            return out
        if isinstance(raw, list):
            return [q for q in data.get("quests", []) if isinstance(q, dict)]
    return []


def _lore_entries(data):
    """Lore topic texts, if the file carries them: {key: {title, text}}."""
    out = {}
    if not isinstance(data, dict):
        return out
    raw = data.get("lore") or data.get("topics") or data.get("entries")
    if isinstance(raw, dict):
        for key, val in raw.items():
            if isinstance(val, dict):
                out[str(key)] = {"title": val.get("title") or val.get("name") or str(key),
                                 "text": val.get("text") or val.get("body") or ""}
            elif isinstance(val, str):
                out[str(key)] = {"title": str(key), "text": val}
    elif isinstance(raw, list):
        for val in raw:
            if isinstance(val, dict) and (val.get("key") or val.get("id")):
                key = str(val.get("key") or val.get("id"))
                out[key] = {"title": val.get("title") or val.get("name") or key,
                            "text": val.get("text") or val.get("body") or ""}
    return out


def _normalize(q):
    q = dict(q)
    key = q.get("key") or q.get("id") or q.get("slug")
    if not key:
        return None
    q["key"] = str(key)
    q["name"] = str(q.get("name") or q.get("title") or key)
    giver = q.get("giver") or q.get("npc") or q.get("quest_giver") or {}
    if isinstance(giver, str):
        giver = {"npc": giver}
    giver = dict(giver or {})
    if q.get("giver_room") and not giver.get("room"):
        giver["room"] = q.get("giver_room")
    topics = giver.get("topics") or giver.get("topic") or q.get("topics") or q.get("ask") or []
    giver["topics"] = [str(t) for t in _as_list(topics)]
    q["giver"] = giver
    steps = []
    for s in _as_list(q.get("steps")):
        if isinstance(s, str):
            s = {"type": "talk", "text": s}
        if not isinstance(s, dict):
            continue
        s = dict(s)
        kind = str(s.get("type") or s.get("kind") or s.get("action") or "").lower()
        kind = {"go": "goto", "visit": "goto", "room": "goto", "slay": "kill",
                "get": "fetch", "collect": "fetch", "look": "examine",
                "inspect": "examine", "speak": "say", "give": "deliver"}.get(kind, kind)
        if kind not in STEP_TYPES:
            continue
        s["type"] = kind
        steps.append(s)
    q["steps"] = steps
    q["requires"] = [str(r) for r in _as_list(q.get("requires") or q.get("prereq"))]
    rewards = dict(q.get("rewards") or q.get("reward") or {})
    lore = _as_list(rewards.get("lore")) + _as_list(q.get("unlocks_lore")) + _as_list(q.get("lore_unlock"))
    if q.get("lore") and isinstance(q.get("lore"), str):
        lore.append(q["lore"])
    rewards["lore"] = [str(x) for x in lore]
    rewards["hints"] = _as_list(rewards.get("hints")) + _as_list(q.get("hints"))
    q["rewards"] = rewards
    return q


def load(force=False):
    files = _files()
    stamp = _stamp(files)
    if not force and _CACHE["quests"] is not None and _CACHE["stamp"] == stamp:
        return _CACHE["quests"]
    quests = {}
    lore = {}
    for path in files:
        data = _load_yaml(path)
        lore.update(_lore_entries(data))
        for raw in _quest_list(data):
            q = _normalize(adapt_lore_quest(raw))
            if q:
                quests[q["key"]] = q  # later files override earlier ones
    _apply_webs(quests)
    _CACHE.update({"stamp": stamp, "quests": quests, "lore": lore})
    return quests


def lore_texts():
    load()
    return _CACHE["lore"] or {}



# ------------------------------------------------------------------ lore YAML adapter
# The lore worker writes quests as prose ("Ask Orla about the rats."). The
# adapter turns each prose step into an engine step, using the places and
# people the sentence names. Sentences that name nothing the engine can
# watch become a talk with the giver, who tells that part of the story.

GIVER_ALIASES = {
    "master alaric": [],
    "master aldric": ["master aldric", "ironbound master", "way of steel master"],
    "master veyra": ["master veyra", "arcane evoker master", "mage master"],
    "master fenris": ["master fenris", "shapeshifter master", "druid master"],
    "master morvane": ["master morvane", "ossuary master", "necromancer master"],
    "elder heathen": ["elder heathen", "heathen master"],
    "elder wayfarer": ["elder wayfarer", "wayfarer master"],
}

# Where a missing giver's story is told instead, and where its steps happen.
FALLBACK_GIVERS = ["Maren Vale", "Innkeeper Orla", "Prelate Aldric"]

ROOM_WORDS = [
    ("gnosis's shrine", "Gnosis's Shrine"),
    ("cathedral", "Cathedral of Valenholm"),
    ("necropolis", "Necropolis"),
    ("gallery of kin", "Gallery of Kin"),
    ("race museum", "Gallery of Kin"),
    ("south holm", "South Holm Dock"),
    ("north holm", "North Holm Dock"),
    ("ironcoast", "Ironcoast Iron-Spiked Pier"),
    ("sunward dock", "Sunward Quay"),
    ("ravenmoor dock", "Ravenmoor Wharf"),
    ("harbour", "Valenholm Harbor Quays"),
    ("harbor", "Valenholm Harbor Quays"),
    ("beach", "Beach"),
    ("bank", "Valenholm City Bank"),
    ("ascendancy signpost", "Ascendancy signpost"),
    ("elf forest", "Elf Forest"),
    ("elven forest", "Elf Forest"),
    ("grove", "Grove of the Elder Dryad"),
    ("traveler's clearing", "Traveler's Campfire Hollow"),
    ("cartographers", "Cartographers' Guild"),
    ("ether", "Ether"),
    ("seed library", "Seed Library"),
    ("drowned dragon", "The Drowned Dragon"),
    ("fiery flagon", "The Drowned Dragon"),
    ("tidebell square", "Tidebell Square"),
    ("central square", "Tidebell Square"),
    ("portal room", "Portal Room"),
]

KNOWN_NPCS = [
    "Maren Vale", "Prelate Aldric", "Innkeeper Orla", "Sisong", "Master Callen Mere",
    "Broker Vesper", "Forgemaster Torin", "Brannock", "Scout-Captain Bjorn",
    "Rune-Carver Astrid", "Mira the Fog-Pilot", "Bell-Keeper Tomas", "A Bank Clerk",
    "A Watchman of Valenholm", "A Valenholm City Guard", "A Priest of the Cathedral",
    "The Enchanter of the Mage Guild", "The Valenholm Equipment Trader",
    "Master Aldric", "Master Veyra", "Master Kaelen", "Elder Heathen", "Master Morvane",
    "Master Helena", "Master Fenris", "Elder Wayfarer", "Iron-Yard Foreman",
]

# Quest webs from the lore bible, section 12. A quest opens when the one
# before it in its web is done.
WEBS = [
    ["q_flood_breath", "q_first_shore", "q_tidewright_table"],
    ["q_valenholm_name", "q_reddragon_ruins", "q_ascendancy", "q_gear_origins", "q_caster_sets"],
    ["q_verdant_garden", "q_ogre_feud"],
    ["q_elves_fog", "q_winterleaf", "q_mistveil_dwarves"],
    ["q_dark_caverns", "q_dragon_lord", "q_crystal_dragon", "q_chromatic_exile"],
    ["q_ravenmoor_dead", "q_vampires_tribute", "q_orc_exiles"],
    ["q_heathen", "q_necromancer_cost"],
]

# Extra hints that point at branch trainers, added to the lore guild quests.
BRANCH_HINTS = {
    "q_way_of_steel": [("Paladin", "Ser Aldric Vance trains the Paladins, the oath branch of the Way of Steel, in the Paladin Guild Hall off the Portal Room.")],
    "q_mage": [("Stormbinder", "Master Lyra trains the Stormbinders, the elemental branch of the Mage, in the Stormbinder Guild Hall off the Portal Room. Ether lies below it.")],
    "q_ashen_fist": [("Nightblade", "Master Vex trains the Nightblades, the shadow branch of the Ashen Fist, in the Nightblade Guild Hall off the Portal Room.")],
    "q_heathen": [
        ("Ossuary", "Master Morvane trains the Necromancers of the Ossuary in the Ossuary Guild Hall off the Portal Room."),
        ("Coven of Mind", "Master Sylas trains the Coven of Mind, the Witch branch, in the Coven of Mind Guild Hall off the Portal Room."),
        ("Inquisitor of Dusk", "Master Corvus trains the Inquisitors of Dusk in the Inquisitor of Dusk Guild Hall off the Portal Room."),
    ],
    "q_dawnweaver": [("Aegisweaver", "Master Orin trains the Aegisweavers, the ward branch of the Dawnweaver, in the Aegisweaver Guild Hall off the Portal Room.")],
    "q_druid": [
        ("Thornblade", "Master Elowen trains the Thornblades, the fighting branch of the Druid, in the Thornblade Guild Hall off the Portal Room."),
        ("Shapeshifter", "Master Fenris teaches the beast forms in the Shapeshifter Guild Hall off the Portal Room."),
    ],
    "q_wayfarer": [
        ("Gilded Troupe", "Master Julian trains the Gilded Troupe, the Bard branch of the Wayfarer, in the Gilded Troupe Guild Hall off the Portal Room."),
        ("Cosmologist", "Master Asterion trains the Cosmologists in the Cosmologist Guild Hall off the Portal Room."),
    ],
}

GENERIC_WORDS = {"guild", "clerk", "trader", "master", "captain", "worker", "guard",
                 "watchman", "herald", "elder", "sentry", "diver", "servant", "priest",
                 "keeper", "cathedral", "valenholm", "foreman"}

_STOP = {"the", "a", "an", "of", "and", "about", "why", "how", "its", "their", "is", "are"}


def _giver_names(giver):
    giver = str(giver or "")
    head = giver.split(",")[0].strip()
    names = [head] if head else []
    low = head.lower()
    for key, aliases in GIVER_ALIASES.items():
        if low == key:
            names.extend(aliases)
    # short name: "Innkeeper Orla" -> "Orla", "Master Callen Mere" -> "Callen Mere"
    words = head.split()
    if len(words) >= 2 and words[0].lower() in ("innkeeper", "broker", "forgemaster"):
        names.append(words[-1])
    if head.lower().startswith("master ") and len(words) >= 3:
        names.append(" ".join(words[1:]))
    return names


def _topics_for(q):
    topics = []
    title = str(q.get("title") or q.get("name") or "")
    topics.append(title)
    for t in _as_list(q.get("lore_topics_unlocked")):
        topics.append(str(t).replace("_", " "))
    for step in _as_list(q.get("steps")):
        if isinstance(step, str):
            m = re.search(r"\babout (?:the |a |an )?(.+?)[.?]?$", step, re.I)
            if m:
                topics.append(m.group(1))
                break
    key = str(q.get("id") or q.get("key") or "")
    if key.startswith("q_"):
        topics.append(key[2:].replace("_", " "))
    out = []
    for t in topics:
        t = t.strip()
        if t and t.lower() not in [o.lower() for o in out]:
            out.append(t)
    return out


def _room_in(sentence):
    low = sentence.lower()
    for word, room in ROOM_WORDS:
        if word in low:
            return room
    return None


def _npc_in(sentence, giver_names):
    low = sentence.lower()
    for npc in list(giver_names) + KNOWN_NPCS:
        if npc and npc.lower() in low:
            return npc
    for npc in list(giver_names) + KNOWN_NPCS:
        last = npc.split()[-1].lower() if npc else ""
        if last in GENERIC_WORDS:
            continue
        if len(last) > 3 and re.search(r"\b%s\b" % re.escape(last), low):
            return npc
    return None


def _prose_step(sentence, giver_names):
    s = str(sentence).strip()
    low = s.lower()
    npc = _npc_in(s, giver_names)
    room = _room_in(s)
    giver = giver_names[0] if giver_names else None
    if low.startswith(("ask", "talk", "speak", "report", "tell", "return", "learn", "hear", "bring the marks back")):
        target = npc or giver
        if low.startswith(("return", "learn", "hear")) or "back" in low or low.startswith("report"):
            target = npc or giver
        return {"type": "talk", "npc": target, "text": s}
    if low.startswith(("read", "look", "examine", "study")):
        if "signpost" in low:
            return {"type": "examine", "object": "Ascendancy signpost", "text": s}
        if "plaque" in low:
            return {"type": "goto", "room": "Cathedral of Valenholm", "text": s}
        if room:
            return {"type": "goto", "room": room, "text": s}
        return {"type": "talk", "npc": giver, "text": s}
    if low.startswith(("visit", "go ", "walk", "reach", "explore", "follow", "sail", "cross",
                       "dive", "approach", "search", "find", "witness", "watch")):
        if room:
            return {"type": "goto", "room": room, "text": s}
        if "scavenger" in low:
            return {"type": "kill", "mob": ["crab", "gull", "seagull", "scavenger"], "text": s}
        return {"type": "talk", "npc": giver, "text": s}
    if low.startswith(("kill", "slay", "defeat")):
        return {"type": "kill", "mob": ["crab", "gull", "seagull", "scavenger"], "text": s}
    if low.startswith(("collect", "bring", "carry", "gather")):
        if "corpse" in low:
            return {"type": "fetch", "item": "corpse", "text": s}
        return {"type": "talk", "npc": giver, "text": s}
    if low.startswith(("practise", "practice")):
        return {"type": "say", "phrase": "stance", "text": s}
    if low.startswith("light"):
        return {"type": "say", "phrase": "light", "text": s}
    if low.startswith("choose"):
        return {"type": "talk", "npc": giver, "text": s}
    if low.startswith(("sell", "show")):
        return {"type": "talk", "npc": npc or giver, "text": s}
    return {"type": "talk", "npc": giver, "text": s}


def adapt_lore_quest(q):
    """Turn a prose lore quest into engine data. Typed quests pass through."""
    q = dict(q)
    steps = _as_list(q.get("steps"))
    if not any(isinstance(s, str) for s in steps):
        return q
    names = _giver_names(q.get("giver"))
    q["steps"] = [_prose_step(s, names) if isinstance(s, str) else s for s in steps]
    giver_npc = names or [""]
    q["giver"] = {"npc": giver_npc, "topics": _topics_for(q), "fallback": FALLBACK_GIVERS}
    for s in q["steps"]:
        if isinstance(s, dict) and s.get("type") == "talk":
            s["giver"] = giver_npc
            s["fallback"] = FALLBACK_GIVERS
    rewards = q.get("rewards")
    xp = None
    if isinstance(rewards, str):
        m = re.search(r"(\d[\d,]*)\s*XP", rewards, re.I)
        if m:
            xp = int(m.group(1).replace(",", ""))
        rewards = {}
    rewards = dict(rewards or {})
    if xp is not None:
        rewards["xp"] = xp
    rewards.setdefault("xp_share", 0.15)
    rewards["lore"] = _as_list(rewards.get("lore")) + _as_list(q.get("lore_topics_unlocked"))
    hints = []
    for h in _as_list(q.get("hints")):
        hints.append({"text": h} if isinstance(h, str) else h)
    key = str(q.get("id") or q.get("key") or "")
    for target, text in BRANCH_HINTS.get(key, []):
        hints.append({"id": "hint_%s_%s" % (key, _norm(target).replace(" ", "_")),
                      "kind": "guild_master", "target": target, "text": text})
    rewards["hints"] = hints
    q["rewards"] = rewards
    q["lore_adapted"] = True
    return q


def _apply_webs(quests):
    for web in WEBS:
        for prev, nxt in zip(web, web[1:]):
            if nxt in quests and prev in quests:
                req = quests[nxt].setdefault("requires", [])
                if prev not in req:
                    req.append(prev)
    return quests


# ------------------------------------------------------------------ state
def _plain(value):
    """Copy Evennia SaverDict/SaverList containers into plain Python."""
    if hasattr(value, "items"):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)) or type(value).__name__ == "_SaverList":
        return [_plain(v) for v in value]
    return value


def _mapping(char, key):
    raw = char.attributes.get(key)
    return _plain(raw) if hasattr(raw, "items") else {}


def _sequence(char, key):
    raw = char.attributes.get(key)
    if raw is None or isinstance(raw, str) or hasattr(raw, "items"):
        return []
    try:
        return _plain(list(raw))
    except TypeError:
        return []


def state(char):
    return _mapping(char, "lore_quest_state")


def _save_state(char, st):
    char.db.lore_quest_state = st


def quest_status(char, key):
    return (state(char).get(key) or {}).get("status")


def unlocked_lore(char):
    return _sequence(char, "lore_unlocked")


def hints(char):
    return _sequence(char, "lore_hints")


def _available(char, q):
    return all(quest_status(char, r) == "complete" for r in q.get("requires", []))


def _is_player(obj):
    return bool(obj is not None and getattr(obj, "has_account", False))


# ------------------------------------------------------------------ matching
def _names(obj):
    names = [getattr(obj, "key", "") or ""]
    try:
        names.extend(obj.aliases.all())
    except Exception:
        pass
    return [_norm(n) for n in names if n]


def _match_name(obj, wanted):
    wanted = [_norm(w) for w in _as_list(wanted) if w]
    if not wanted:
        return True
    names = _names(obj)
    for w in wanted:
        for n in names:
            if w == n or w in n:
                return True
    return False


def _match_room(room, step):
    if room is None:
        return False
    tag = step.get("tag") or step.get("room_tag")
    if tag:
        try:
            if room.tags.has(str(tag)) or room.tags.has(str(tag), category="illium_id"):
                return True
        except Exception:
            pass
        if not (step.get("room") or step.get("target")):
            return False
    wanted = step.get("room") or step.get("target") or step.get("where")
    if not wanted:
        return bool(tag)
    return _match_name(room, wanted)


def _npc_exists(names):
    names = [str(n) for n in _as_list(names) if n]
    if not names:
        return True
    cache = _CACHE.setdefault("npc_exists", {})
    key = tuple(sorted(n.lower() for n in names))
    if key in cache:
        return cache[key]
    found = False
    try:
        from evennia.objects.models import ObjectDB

        for n in names:
            if ObjectDB.objects.filter(db_key__icontains=n).exclude(
                    db_typeclass_path__endswith="Room").exists():
                found = True
                break
    except Exception:
        found = True
    cache[key] = found
    return found


def _talk_step_matches(npc, step, q):
    """A talk step matches its NPC. If that NPC is the quest giver and the
    giver does not exist in the world, a fallback storyteller in Valenholm
    tells that part of the story instead."""
    want = step.get("npc") or step.get("target")
    if _match_name(npc, want):
        return True
    fallback = step.get("fallback") or []
    if not fallback or not _match_name(npc, fallback):
        return False
    giver = step.get("giver") or (q.get("giver") or {}).get("npc")
    if want and not _match_name_text(want, giver):
        # the step names someone other than the giver: accept the fallback
        # only when that someone does not exist anywhere
        return not _npc_exists(want)
    return not _npc_exists(giver)


def _match_name_text(a, b):
    aa = [_norm(x) for x in _as_list(a) if x]
    bb = [_norm(x) for x in _as_list(b) if x]
    for x in aa:
        for y in bb:
            if x == y or x in y or y in x:
                return True
    return False


def _topic_matches(topic, topics):
    topic = _norm(topic)
    if topic.startswith("about "):
        topic = topic[6:]
    if not topic:
        return False
    for t in topics:
        t = _norm(t)
        if t and (t == topic or t in topic or topic in t):
            return True
    return False


def _wrap(text):
    lines = []
    for para in str(text or "").split("\n"):
        lines.extend(textwrap.wrap(para, WIDTH) or [""])
    return "\n".join(lines)


# ------------------------------------------------------------------ progress
def _entry(st, key):
    return st.setdefault(key, {"status": "active", "step": 0, "count": 0})


def start(char, key, announce=True):
    q = load().get(key)
    if not q or not _is_player(char):
        return False
    st = state(char)
    if key in st:
        return False
    if not _available(char, q):
        return False
    _entry(st, key)
    _save_state(char, st)
    if announce:
        char.msg(_wrap("New lore quest: %s. Type quest %s to read it." % (q["name"], q["name"])))
        intro = q.get("intro") or q.get("start_text")
        if intro:
            char.msg(_wrap(intro))
    _check_passive(char)
    return True


def _current_step(q, entry):
    idx = int(entry.get("step", 0) or 0)
    steps = q.get("steps") or []
    return (idx, steps[idx]) if 0 <= idx < len(steps) else (idx, None)


def _advance(char, key, q, st):
    entry = st[key]
    idx, step = _current_step(q, entry)
    entry["step"] = idx + 1
    entry["count"] = 0
    _save_state(char, st)
    done_text = (step or {}).get("done") or (step or {}).get("done_text")
    if done_text:
        char.msg(_wrap(done_text))
    if entry["step"] >= len(q.get("steps") or []):
        _complete(char, key, q, st)
    else:
        nxt = q["steps"][entry["step"]]
        if not done_text and nxt.get("text"):
            char.msg(_wrap("%s: %s" % (q["name"], nxt["text"])))
        _check_passive(char)


def _complete(char, key, q, st):
    entry = st[key]
    if entry.get("status") == "complete":
        return
    entry["status"] = "complete"
    _save_state(char, st)
    char.msg(_wrap("Lore quest complete: %s." % q["name"]))
    outro = q.get("outro") or q.get("complete_text")
    if outro:
        char.msg(_wrap(outro))
    _give_rewards(char, q)
    for nxt in _as_list(q.get("unlocks") or q.get("next")):
        start(char, str(nxt))


def _xp_reward(char, rewards):
    share = rewards.get("xp_share")
    flat = rewards.get("xp")
    try:
        from world import combat

        level = int(char.db.level or 1)
        need = int(combat.xp_to_next(level))
    except Exception:
        need = 200
    if share is None:
        share = XP_SHARE if flat is None else None
    if share is not None:
        amount = int(need * max(0.0, min(float(share), XP_SHARE)))
    else:
        amount = int(flat or 0)
    return max(0, min(amount, int(need * XP_SHARE)))


def _give_rewards(char, q):
    rewards = q.get("rewards") or {}
    xp = _xp_reward(char, rewards)
    if xp:
        try:
            from world.city_quests import grant_xp

            grant_xp(char, xp)
            char.msg("You gain %d experience." % xp)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
    gold = int(rewards.get("gold", 0) or 0)
    if gold > 0:
        try:
            from world import shop_economy

            shop_economy.add_purse(char, gold)
            char.msg("You receive %d gold." % gold)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
    for item in _as_list(rewards.get("items")):
        _make_item(char, item)
    lore = [LORE_KEY_MAP.get(x, x) for x in rewards.get("lore", []) if x]
    lore = list(dict.fromkeys(lore))
    if lore:
        have = unlocked_lore(char)
        new = [x for x in lore if x not in have]
        if new:
            char.db.lore_unlocked = have + new
            notes = _mapping(char, "lore_notes")
            note = q.get("learned") or q.get("outro") or q.get("complete_text") or ""
            if not note:
                bits = [h.get("text") if isinstance(h, dict) else str(h)
                        for h in rewards.get("hints", [])]
                note = " ".join(b for b in bits if b)
            for topic in new:
                if note:
                    notes.setdefault(topic, [])
                    if note not in notes[topic]:
                        notes[topic].append(note)
            char.db.lore_notes = notes
            titles = [_lore_title(t) for t in new]
            char.msg(_wrap("You understand more now. Read lore %s." % titles[0]))
    got = hints(char)
    ids = {h.get("id") for h in got if isinstance(h, dict)}
    added = 0
    for h in rewards.get("hints", []):
        if isinstance(h, str):
            h = {"text": h}
        if not isinstance(h, dict) or not h.get("text"):
            continue
        hid = str(h.get("id") or _norm(h["text"])[:60])
        if hid in ids:
            continue
        got.append({"id": hid, "text": str(h["text"]), "kind": str(h.get("kind") or h.get("type") or ""),
                    "target": str(h.get("target") or h.get("points_to") or ""), "quest": q["key"]})
        ids.add(hid)
        added += 1
    if added:
        char.db.lore_hints = got
        char.msg(_wrap("A hint is written in your journal."))
    try:
        from world.quest_tp import award_quest

        award_quest(char, "lore_" + q["key"])
    except Exception:
        pass


def _make_item(char, item):
    from evennia.utils.create import create_object

    if isinstance(item, str):
        item = {"key": item}
    if not isinstance(item, dict) or not item.get("key"):
        return None
    obj = create_object("typeclasses.objects.Object", key=str(item["key"]), location=char)
    for alias in _as_list(item.get("aliases")):
        obj.aliases.add(str(alias))
    obj.db.desc = str(item.get("desc") or "A small token from a finished errand.")
    obj.db.lore_reward = True
    char.msg(_wrap("You receive %s." % obj.key))
    return obj


def _has_item(char, step):
    wanted = step.get("item") or step.get("target") or step.get("object")
    for obj in char.contents:
        if _match_name(obj, wanted):
            return obj
    return None


def _check_passive(char):
    """Advance fetch steps whose item is already carried, and goto steps
    when the player already stands in the room."""
    quests = load()
    for _ in range(10):
        st = state(char)
        moved = False
        for key, entry in list(st.items()):
            q = quests.get(key)
            if not q or entry.get("status") != "active":
                continue
            idx, step = _current_step(q, entry)
            if step is None:
                _complete(char, key, q, st)
                moved = True
                break
            if step["type"] == "fetch" and _has_item(char, step):
                _advance(char, key, q, st)
                moved = True
                break
            if step["type"] == "goto" and _match_room(char.location, step) and step.get("arrive_ok", True) \
                    and entry.get("arrived"):
                _advance(char, key, q, st)
                moved = True
                break
        if not moved:
            return


def _active(char):
    quests = load()
    st = state(char)
    for key, entry in st.items():
        q = quests.get(key)
        if q and entry.get("status") == "active":
            yield key, q, entry


# ------------------------------------------------------------------ events
def on_talk(char, npc, topic=""):
    """Handle ask <npc> about <topic> and talk for lore quests.

    Returns True if the lore quests answered."""
    if not _is_player(char) or npc is None:
        return False
    quests = load()
    topic_clean = (topic or "").strip()
    low = _norm(topic_clean)
    if low.startswith("about "):
        low = low[6:]

    # deliver steps first
    st = state(char)
    for key, q, entry in list(_active(char)):
        idx, step = _current_step(q, entry)
        if step and step["type"] == "deliver" and _match_name(npc, step.get("npc") or step.get("target")):
            item = _has_item(char, step)
            if item is None:
                continue
            if step.get("consume", True):
                item.delete()
            if step.get("reply"):
                char.msg(_wrap(step["reply"]))
            _advance(char, key, q, state(char))
            return True

    # progress talk steps
    progressed = False
    for key, q, entry in list(_active(char)):
        idx, step = _current_step(q, entry)
        if not step or step["type"] != "talk":
            continue
        if not _talk_step_matches(npc, step, q):
            continue
        want = [str(t) for t in _as_list(step.get("topic"))]
        if want and not _topic_matches(low, want):
            continue
        if step.get("reply"):
            char.msg(_wrap(step["reply"]))
        _advance(char, key, q, state(char))
        progressed = True
    if progressed:
        return True

    # start quests: ask <npc> about <topic>, or talk <npc> quests
    started = False
    lines = []
    st = state(char)
    for key, q in quests.items():
        giver = q.get("giver") or {}
        if key in st or not _available(char, q):
            continue
        topics = giver.get("topics") or []
        is_giver = _match_name(npc, giver.get("npc") or giver.get("name"))
        is_fallback = ((not is_giver) and bool(giver.get("fallback")) and _match_name(npc, giver["fallback"])
                       and not _npc_exists(giver.get("npc")))
        if not (is_giver or is_fallback):
            continue
        if low in ("quests", "quest", "lore", "work", "errand", "errands"):
            lines.append("%s: ask about %s" % (q["name"], topics[0] if topics else q["name"]))
        elif low and _topic_matches(low, topics):
            if start(char, key):
                started = True
                # Asking the giver is itself the opening talk step.
                st2 = state(char)
                entry = st2.get(key)
                if entry and entry.get("status") == "active":
                    idx, step = _current_step(q, entry)
                    if step and step["type"] == "talk" and _talk_step_matches(npc, step, q):
                        _advance(char, key, q, st2)
    if started:
        return True
    if lines and low in ("quests", "quest", "lore", "work", "errand", "errands"):
        char.msg(_wrap("%s knows of these matters:" % npc.key))
        for line in lines:
            char.msg(_wrap("  " + line))
        char.msg(_wrap("Ask about one of them."))
        return True
    # completed quest turn-in flavour: asking the giver again repeats the hint
    return False


def on_enter(char, room):
    if not _is_player(char) or room is None:
        return
    for key, q, entry in list(_active(char)):
        idx, step = _current_step(q, entry)
        if step and step["type"] == "goto" and _match_room(room, step):
            st = state(char)
            st[key]["arrived"] = True
            _save_state(char, st)
            _advance(char, key, q, state(char))


def on_kill(char, mob):
    if not _is_player(char) or mob is None:
        return
    for key, q, entry in list(_active(char)):
        idx, step = _current_step(q, entry)
        if not step or step["type"] != "kill":
            continue
        if not _match_name(mob, step.get("mob") or step.get("target")):
            continue
        if step.get("room") and not _match_room(mob.location or char.location, step):
            continue
        st = state(char)
        count = int(st[key].get("count", 0) or 0) + 1
        st[key]["count"] = count
        _save_state(char, st)
        need = int(step.get("count", 1) or 1)
        if count >= need:
            _advance(char, key, q, st)
        else:
            char.msg("%s: %d of %d." % (q["name"], count, need))
        return


def on_get(char, obj):
    if not _is_player(char) or obj is None:
        return
    _check_passive(char)


def on_examine(char, obj):
    if not _is_player(char) or obj is None:
        return
    for key, q, entry in list(_active(char)):
        idx, step = _current_step(q, entry)
        if step and step["type"] == "examine" and obj is not char.location \
                and _match_name(obj, step.get("object") or step.get("target")):
            if step.get("reply"):
                char.msg(_wrap(step["reply"]))
            _advance(char, key, q, state(char))


def on_say(char, speech):
    if not _is_player(char) or not speech:
        return
    said = _norm(speech).strip("'.!?, ")
    for key, q, entry in list(_active(char)):
        idx, step = _current_step(q, entry)
        if not step or step["type"] != "say":
            continue
        phrases = [_norm(p) for p in _as_list(step.get("phrase") or step.get("text_said") or step.get("target"))]
        if not any(p and (p == said or p in said) for p in phrases):
            continue
        if step.get("room") and not _match_room(char.location, step):
            continue
        _advance(char, key, q, state(char))
        return


def safe(func, *args):
    """Run an event hook; a quest bug must never break play."""
    try:
        return func(*args)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return None


# ------------------------------------------------------------------ views
def _find_quest(char, name):
    quests = load()
    want = _norm(name)
    st = state(char)
    pool = [q for k, q in quests.items() if k in st] or list(quests.values())
    for q in pool:
        if _norm(q["name"]) == want or _norm(q["key"]) == want:
            return q
    for q in pool:
        if want and (want in _norm(q["name"]) or want in _norm(q["key"])):
            return q
    return None


def quest_detail(char, name):
    q = _find_quest(char, name)
    if not q:
        return None
    entry = state(char).get(q["key"])
    lines = [q["name"]]
    if not entry:
        lines.append("Not started.")
        giver = (q.get("giver") or {}).get("npc")
        if giver:
            topics = (q.get("giver") or {}).get("topics") or []
            if topics:
                lines.append(_wrap("Ask %s about %s." % (giver, topics[0])))
        return "\n".join(lines)
    lines.append("Status: %s" % ("complete" if entry.get("status") == "complete" else "active"))
    idx = int(entry.get("step", 0) or 0)
    for i, step in enumerate(q.get("steps") or []):
        if entry.get("status") == "complete" or i < idx:
            mark = "x"
        elif i == idx:
            mark = ">"
        else:
            mark = " "
        text = step.get("text") or _default_step_text(step)
        if step["type"] == "kill" and int(step.get("count", 1) or 1) > 1 and i == idx:
            text = "%s (%d of %d)" % (text, int(entry.get("count", 0) or 0), int(step["count"]))
        lines.append(_wrap("[%s] %s" % (mark, text)))
    if entry.get("status") == "complete":
        for h in hints(char):
            if isinstance(h, dict) and h.get("quest") == q["key"]:
                lines.append(_wrap("Hint: " + h["text"]))
    return "\n".join(lines)


def _default_step_text(step):
    kind = step["type"]
    tgt = step.get("npc") or step.get("room") or step.get("mob") or step.get("item") \
        or step.get("object") or step.get("phrase") or step.get("target") or ""
    if isinstance(tgt, (list, tuple)):
        tgt = tgt[0] if tgt else ""
    return {
        "talk": "Speak with %s.", "goto": "Go to %s.", "kill": "Slay %s.",
        "fetch": "Bring %s.", "examine": "Look at %s.", "say": "Say %s.",
        "deliver": "Deliver %s.",
    }.get(kind, "%s") % tgt


def log_lines(char):
    quests = load()
    st = state(char)
    mine = [(k, v) for k, v in st.items() if k in quests]
    if not mine:
        return []
    lines = ["", "Lore quests"]
    for key, entry in mine:
        q = quests[key]
        if entry.get("status") == "complete":
            lines.append(_wrap("  %s: complete" % q["name"]))
        else:
            idx = int(entry.get("step", 0) or 0)
            steps = q.get("steps") or []
            cur = steps[idx] if idx < len(steps) else None
            text = (cur.get("text") or _default_step_text(cur)) if cur else ""
            lines.append(_wrap("  %s: %s" % (q["name"], text)))
    lines.append("Type quest <name> for details, journal for hints.")
    return lines


def journal_text(char):
    got = [h for h in hints(char) if isinstance(h, dict)]
    lines = ["Journal"]
    if not got:
        lines.append(_wrap("Your journal is empty. Lore quests write hints here."))
        return "\n".join(lines)
    labels = {"guild_master": "Guild master", "branch_trainer": "Guild master",
              "hidden_shop": "Hidden shop", "shop": "Hidden shop", "area": "Area",
              "secret_guild": "Secret guild", "gear": "Gear"}
    for i, h in enumerate(got, 1):
        label = labels.get(h.get("kind", ""), "")
        text = ("%s: %s" % (label, h.get("text", ""))) if label else h.get("text", "")
        wrapped = textwrap.wrap("%d. %s" % (i, text), WIDTH,
                                subsequent_indent="   ") or [""]
        lines.extend(wrapped)
    return "\n".join(lines)


LORE_KEY_MAP = {
    "way_of_steel_guard": "way_of_steel",
    "paladin_vigil": "way_of_steel",
    "mage_school": "mage",
    "elemental_ether": "mage",
    "ashen_fist_temple": "ashen_fist",
    "nightblade_quiet": "ashen_fist",
    "heathen_path": "heathen",
    "ossuary_dead": "necromancer",
    "coven_mind": "heathen",
    "inquisitor_dusk": "heathen",
    "dawnweaver_light": "dawnweaver",
    "aegisweaver_wards": "dawnweaver",
    "druid_grove": "druid",
    "thornblade_grove": "druid",
    "shapeshifter_beasts": "druid",
    "wayfarer_roads": "wayfarer",
    "bard_songs": "wayfarer",
    "cosmologist_stars": "wayfarer",
}


def _lore_title(topic):
    try:
        from world import lore

        if topic in lore.ENTRIES:
            return lore.ENTRIES[topic][0]
    except Exception:
        pass
    return str(topic).replace("_", " ")


def lore_notes(char, topic):
    """Extra lines a character learned about a lore topic from quests."""
    notes = _mapping(char, "lore_notes")
    out = []
    for n in notes.get(topic, []) or []:
        out.extend(_wrap(n).split("\n"))
    return out
