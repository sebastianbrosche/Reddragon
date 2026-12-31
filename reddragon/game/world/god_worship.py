"""
HOLM gods and alignment-gated worship (31 Dec 2026).

Layers alignment, altars, blessings, preaching and Celestial Boons on top of
the existing pantheon in world/pantheon.py. The god list itself stays in
world.pantheon.DEITIES; this module adds the alignment band, altar, lore,
blessing and boon data for each god.

Lore follows the world lore bible: Solarius, Vaelora and Khorvath are the
major gods, Nyxara, Pippin and Vexis the small gods. The four dark patrons
of the Unraveler (Lloth, Mordulak, Shirija, Talakh) are the Votaries of
Shadows, Iron, Ash and Ruin. The Tidewright is not a god.

Evennia native: blessings are contrib.rpg.buffs buffs, counts are cached in
ServerConfig, achievements go through world.achievements.

No em dashes or en dashes.
"""

import ipaddress
import os
import time

DAY = 86400.0
HOUR = 3600.0

CATHEDRAL = "the Cathedral of Valenholm"
PAVILION = "the Ninefold Hearth"

# band: light, neutral or dark
GODS = {
    "solarius": {
        "band": "light",
        "holm": "Solarius, the Golden Scales",
        "altar_ids": ("landmark_ca",),
        "altar_words": ("cathedral",),
        "altar_name": CATHEDRAL,
        "lore": (
            "Solarius keeps the oaths of the harbour guard that outlived "
            "Reddragon. He wants promises kept and the weak shielded, and "
            "he weighs both on brass scales."
        ),
        "quest": "A paladin's broken oath is scratched into the cathedral steps. Someone wants it mended.",
        "blessing": {"kind": "heal", "base": 2, "label": "a steady warmth that knits small wounds"},
        "boons": (
            ("halo", "Halo of the Scales", "A faint halo mends you as you walk."),
            ("oathward", "Oathward Halo", "The halo thickens and closes your hurts faster."),
            ("dawnlord", "Dawnlord of the Scales", "Your halo mends those beside you as well."),
        ),
        "titles": ("Oathkeeper", "Scalebearer", "Dawnlord"),
    },
    "vaelora": {
        "band": "light",
        "holm": "Vaelora, Mother of the Hearth",
        "altar_ids": ("landmark_ca",),
        "altar_words": ("cathedral",),
        "altar_name": CATHEDRAL,
        "lore": (
            "Vaelora feeds the soup kitchens of Valenholm and asks only that "
            "nobody strike a beggar. She wants the broken mended and the "
            "stray sheltered."
        ),
        "quest": "The hearth priest needs bandages carried to the flood shelters before the moons line up.",
        "blessing": {"kind": "heal", "base": 2, "label": "a hearth warmth that mends small wounds"},
        "boons": (
            ("hearthhalo", "Hearth Halo", "A warm halo closes small wounds over time."),
            ("hearthward", "Mother's Hearthward", "The halo grows and your hurts close faster."),
            ("hearthmother", "Hearthmother's Grace", "The halo warms your whole party."),
        ),
        "titles": ("Hearth Friend", "Keeper of the Hearth", "Hearthmother's Hand"),
    },
    "khorvath": {
        "band": "light",
        "holm": "Khorvath, Lord of the Iron Anvil",
        "altar_ids": ("landmark_ca",),
        "altar_words": ("cathedral", "forge altar"),
        "altar_name": CATHEDRAL,
        "lore": (
            "Khorvath hammers iron for soldiers who stand their ground. He "
            "wants courage in the line and good steel in the hand, and he "
            "has no patience for deserters."
        ),
        "quest": "The forge altar has gone cold. Bring it coal from a smith who still honours the anvil.",
        "blessing": {"kind": "heal", "base": 1, "label": "iron grit that shrugs off small hurts"},
        "boons": (
            ("forgehalo", "Forge Halo", "Forge heat knits your wounds between blows."),
            ("anvilward", "Anvil Ward", "The heat hardens and steadies you."),
            ("ironlord", "Guard of the Anvil", "The forge heat steadies your party too."),
        ),
        "titles": ("Anvil Sworn", "Forge Veteran", "Ironlord's Hammer"),
    },
    "nyxara": {
        "band": "neutral",
        "holm": "Nyxara, the Moth of Forgotten Names",
        "altar_ids": ("landmark_pv",),
        "altar_words": ("ninefold hearth", "pavilion of gods", "moth alcove"),
        "altar_name": PAVILION,
        "lore": (
            "Nyxara gathers names nobody remembers, from a cracked alcove "
            "behind a pillar. She wants to be remembered, and she pays "
            "recklessly for every prayer."
        ),
        "quest": "Three candles burn in her alcove. A fourth name is missing from the wax.",
        "blessing": {"kind": "sp", "base": 2, "label": "a whisper that returns a little spell power"},
        "boons": (
            ("mothwing", "Mothwing Whisper", "Forgotten names drift back to you as spell power."),
            ("duskwing", "Duskwing Whisper", "The whispers return more spell power."),
            ("namekeeper", "Keeper of Forgotten Names", "The whispers reach your party as well."),
        ),
        "titles": ("Name Whisperer", "Moth Friend", "Keeper of Forgotten Names"),
    },
    "pippin": {
        "band": "neutral",
        "holm": "Pippin, Patron of Cracked Cobbles and Stray Coins",
        "altar_ids": ("landmark_pv",),
        "altar_words": ("ninefold hearth", "pavilion of gods", "overturned crate"),
        "altar_name": PAVILION,
        "lore": (
            "Pippin lives on an overturned crate and the coins that fall "
            "between cobbles. He wants believers who laugh when the roof "
            "leaks, and he bends luck to keep them breathing."
        ),
        "quest": "A bronze coin is wedged in the cracked cobble by the crate. Pippin says it is not yours. Yet.",
        "blessing": {"kind": "sp", "base": 1, "label": "a little gutter luck"},
        "boons": (
            ("luckcoin", "Lucky Coin", "A coin in your pocket finds lost spell power."),
            ("luckpurse", "Lucky Purse", "The coin finds more."),
            ("lucklord", "Lord of Stray Coins", "Coins rattle in your party's pockets too."),
        ),
        "titles": ("Coin Finder", "Cobble Lucky", "Lord of Stray Coins"),
    },
    "vexis": {
        "band": "dark",
        "holm": "Vexis, the Whispering Rust",
        "altar_ids": ("landmark_pv",),
        "altar_words": ("rusted nail", "cathedral gutter", "vexis"),
        "altar_name": "the Ninefold Hearth, by the rusted nail",
        "lore": (
            "Vexis clings to one rusted nail in the cathedral gutter and "
            "waits for every empire to turn to red dust. It wants ruin, "
            "and it is not fussy about whose."
        ),
        "quest": "The nail in the gutter is warm to the touch. Something under the rust wants feeding.",
        "blessing": {"kind": "dread", "base": 1, "label": "a rust red chill that unsettles foes"},
        "boons": (
            ("rust", "Rust Whisper", "A dread aura clings to you."),
            ("redrust", "Red Rust Aura", "The dread aura deepens."),
            ("ruinwhisper", "Voice of the Whispering Rust", "The dread aura spreads to those near you."),
        ),
        "titles": ("Rust Touched", "Red Dust Herald", "Voice of the Rust"),
    },
    "lloth": {
        "band": "dark",
        "holm": "Lloth, Votary of Shadows",
        "patron": "lloth",
        "altar_ids": ("landmark_pv",),
        "altar_words": ("shadow altar", "altar of shadows", "lloth"),
        "altar_name": "the Ninefold Hearth, at the altar of the Votary of Shadows",
        "lore": (
            "Lloth listens from somewhere with too many legs. The Votary of "
            "Shadows wants souls, gathered quietly, and servants who are "
            "never seen arriving."
        ),
        "quest": "A web across the shadow altar holds a soul jar with your name scratched on it.",
        "blessing": {"kind": "dread", "base": 2, "label": "a shadow that unsettles foes"},
        "boons": (
            ("shadowdread", "Shadow Dread", "A dread aura of shadow clings to you."),
            ("webdread", "Web of Dread", "The shadow dread deepens."),
            ("shadowvotary", "Voice of the Votary of Shadows", "The dread spreads to those near you."),
        ),
        "titles": ("Shadow Servant", "Web Bound", "Voice of Shadows"),
    },
    "mordulak": {
        "band": "dark",
        "holm": "Mordulak, Votary of Iron",
        "patron": "mordulak",
        "altar_ids": ("landmark_pv",),
        "altar_words": ("mordulak", "iron altar"),
        "altar_name": "the Ninefold Hearth, at the altar of the Votary of Iron",
        "lore": (
            "Mordulak accepts blood and nothing else. The Votary of Iron "
            "wants full vessels and servants who do not ask why."
        ),
        "quest": "The iron altar is dry. A vessel of blood would change that.",
        "blessing": {"kind": "dread", "base": 2, "label": "an iron dread that unsettles foes"},
        "boons": (
            ("irondread", "Iron Dread", "An iron dread aura clings to you."),
            ("bloodiron", "Blood Iron Dread", "The iron dread deepens."),
            ("ironvotary", "Voice of the Votary of Iron", "The dread spreads to those near you."),
        ),
        "titles": ("Iron Servant", "Blood Ledger", "Voice of Iron"),
    },
    "shirija": {
        "band": "dark",
        "holm": "Shirija, Votary of Ash",
        "patron": "shirija",
        "altar_ids": ("landmark_pv",),
        "altar_words": ("shirija", "ash altar"),
        "altar_name": "the Ninefold Hearth, at the altar of the Votary of Ash",
        "lore": (
            "Shirija counts souls the way other gods count prayers. The "
            "Votary of Ash wants every soul shelved and labelled, and "
            "hates a gap in the count."
        ),
        "quest": "One shelf on the ash altar is empty. Shirija has noticed.",
        "blessing": {"kind": "dread", "base": 2, "label": "an ashen dread that unsettles foes"},
        "boons": (
            ("ashdread", "Ashen Dread", "An ashen dread aura clings to you."),
            ("cinderdread", "Cinder Dread", "The ashen dread deepens."),
            ("ashvotary", "Voice of the Votary of Ash", "The dread spreads to those near you."),
        ),
        "titles": ("Ash Servant", "Soul Counter", "Voice of Ash"),
    },
    "talakh": {
        "band": "dark",
        "holm": "Talakh, Votary of Ruin",
        "patron": "talakh",
        "altar_ids": ("landmark_pv",),
        "altar_words": ("talakh", "ruin altar"),
        "altar_name": "the Ninefold Hearth, at the altar of the Votary of Ruin",
        "lore": (
            "Talakh prefers offerings that fought back. The Votary of Ruin "
            "wants blood spilled in a struggle, and despises an easy kill."
        ),
        "quest": "The ruin altar bears claw marks. Whatever was offered here did not go quietly.",
        "blessing": {"kind": "dread", "base": 2, "label": "a ruinous dread that unsettles foes"},
        "boons": (
            ("ruindread", "Ruin Dread", "A ruinous dread aura clings to you."),
            ("wrackdread", "Wrack Dread", "The ruin dread deepens."),
            ("ruinvotary", "Voice of the Votary of Ruin", "The dread spreads to those near you."),
        ),
        "titles": ("Ruin Servant", "Wrack Bringer", "Voice of Ruin"),
    },
}

GOD_ORDER = [
    "solarius", "vaelora", "khorvath",
    "nyxara", "pippin",
    "vexis", "lloth", "mordulak", "shirija", "talakh",
]

DARK_PATRONS = ("lloth", "mordulak", "shirija", "talakh")

ALIASES = {
    "shadow": "lloth", "shadows": "lloth", "votary of shadows": "lloth",
    "iron": "mordulak", "votary of iron": "mordulak",
    "ash": "shirija", "votary of ash": "shirija",
    "ruin": "talakh", "votary of ruin": "talakh",
}

HOLY_WORDS = (
    "dawnweaver", "aegisweaver", "paladin", "sun templar", "sun mender",
    "vow martyr", "oath confessor", "living avatar", "banisher",
    "shield of dawn", "high prelate", "order of the protectors",
)
UNRAVELER_WORDS = ("inquisitor of dusk", "unraveler", "unraveller")

LIGHT_OK = {"god like", "saint", "holy man", "good", "slightly good", "neutral"}
DARK_OK = {"neutral", "slightly evil", "evil", "very evil", "demonic", "satanic"}
NEUTRAL_OK = {"slightly good", "neutral", "slightly evil"}
BAND_OK = {"light": LIGHT_OK, "dark": DARK_OK, "neutral": NEUTRAL_OK}

PROVEN_LEVEL = 10
PROVEN_ACTIVE_SECONDS = 3 * HOUR
PROVEN_FAITH_SECONDS = 7 * DAY
ACTIVE_WINDOW = 7 * DAY
NEW_ACCOUNT_WINDOW = 48 * HOUR
CLUSTER_WINDOW = 30 * DAY
PREACH_WINDOW = 24 * HOUR
RETURN_STAY = 7 * DAY
CACHE_SECONDS = 300.0
IDLE_LIMIT = 300.0
SAMPLE_CAP = 600.0

BOON_TIERS = (5, 15, 50)

SKEPTIC_LINE = "Your god squints at your new flock. It has seen sock puppets before."


def resolve(text):
    raw = " ".join(str(text or "").strip().lower().split())
    if not raw:
        return None
    if raw in GODS:
        return raw
    if raw in ALIASES:
        return ALIASES[raw]
    hits = []
    for slug in GOD_ORDER:
        short = GODS[slug]["holm"].lower().split(",")[0]
        if short.startswith(raw) or slug.startswith(raw):
            hits.append(slug)
    hits = sorted(set(hits))
    return hits[0] if len(hits) == 1 else None


def short_name(slug):
    return GODS[slug]["holm"].split(",")[0]


def _names(char):
    names = set()
    try:
        from world import guild_menu as GM

        for g in GM.main_guilds_of(char):
            names.add(str(g).strip().lower())
    except Exception:
        pass
    for attr in ("char_class", "guild"):
        v = getattr(char.db, attr, None)
        if v:
            names.add(str(v).strip().lower())
    try:
        raw = getattr(char.db, "sub_guild_levels", None) or {}
        for k, v in dict(raw).items():
            if int(v or 0) > 0:
                names.add(str(k).strip().lower().replace("_", " "))
    except Exception:
        pass
    return names


def is_holy(char):
    return any(w in n for n in _names(char) for w in HOLY_WORDS)


def is_unraveler(char):
    return any(w in n for n in _names(char) for w in UNRAVELER_WORDS)


def alignment_label(char):
    try:
        from world.score_sheet import alignment_label as _lbl

        return str(_lbl(char) or "Neutral").strip()
    except Exception:
        return "Neutral"


def alignment_fits(char, slug):
    return alignment_label(char).lower() in BAND_OK[GODS[slug]["band"]]


def account_of(char):
    try:
        acc = char.account
        if acc:
            return acc
    except Exception:
        pass
    try:
        sessions = char.sessions.all()
        if sessions:
            return sessions[0].account
    except Exception:
        pass
    return None


def account_id(char):
    acc = account_of(char)
    try:
        return int(acc.id) if acc is not None else None
    except Exception:
        return None


def is_bot(char):
    names = [str(getattr(char, "key", "") or "").lower()]
    acc = account_of(char)
    if acc is not None:
        names.append(str(getattr(acc, "username", "") or "").lower())
    return any(n.startswith("playbot_") or n.startswith("mapbot_") for n in names)


def account_created(char):
    acc = account_of(char)
    try:
        return acc.date_created.timestamp()
    except Exception:
        return None


def current_deity(char):
    slug = getattr(char.db, "deity", None) or getattr(char.db, "pantheon_god", None)
    return slug if slug in GODS else None


def set_deity(char, slug):
    char.db.deity = slug
    char.db.pantheon_god = slug


def clear_deity(char):
    char.db.deity = None
    char.db.pantheon_god = None


def _room_ids(room):
    ids = set()
    try:
        iid = room.db.illium_id
        if iid:
            ids.add(str(iid))
    except Exception:
        pass
    try:
        for t in room.tags.all(return_objs=True) or []:
            ids.add(str(t.db_key))
    except Exception:
        pass
    return ids


def at_altar(char, slug):
    room = getattr(char, "location", None)
    if room is None:
        return False
    g = GODS[slug]
    try:
        if getattr(room.db, "god_altar", None) == slug:
            return True
    except Exception:
        pass
    if _room_ids(room) & set(g["altar_ids"]):
        return True
    key = str(getattr(room, "key", "") or "").lower()
    if any(w in key for w in g["altar_words"]):
        return True
    # Dark altars with no built temple yet: a room holding an altar object
    # named for the god, or a room tagged for that god.
    if g["band"] == "dark":
        try:
            for obj in room.contents:
                ok = str(obj.key or "").lower()
                if "altar" in ok and (slug in ok or short_name(slug).lower() in ok):
                    return True
        except Exception:
            pass
    return False


def gate_refusal(char, slug):
    """Return a refusal line if char may not worship slug, else None."""
    band = GODS[slug]["band"]
    if band == "dark" and is_holy(char):
        return (
            "%s turns its face from you. Your holy vows forbid "
            "the dark gods. Light serves light." % short_name(slug)
        )
    if is_unraveler(char):
        patron = getattr(char.db, "unraveler_patron", None)
        if slug not in DARK_PATRONS:
            return (
                "An Unraveler serves a dark patron only. The Votaries "
                "of Shadows, Iron, Ash and Ruin are listening. The "
                "others are not."
            )
        if patron in DARK_PATRONS and patron != slug:
            return (
                "You already serve %s. An Unraveler worships its own "
                "dark god." % short_name(patron)
            )
    if not alignment_fits(char, slug):
        return (
            "%s looks at your soul (%s) and finds it outside its %s "
            "fold. It will not take your oath."
            % (short_name(slug), alignment_label(char), band)
        )
    return None


def sample_activity(char, now=None):
    """Credit non-idle online time since the last sample, capped."""
    now = time.time() if now is None else now
    try:
        sessions = list(char.sessions.all())
    except Exception:
        sessions = []
    last = float(getattr(char.db, "worship_sample_at", 0) or 0)
    char.db.worship_sample_at = now
    if not sessions or not last:
        return 0.0
    idle = None
    for s in sessions:
        try:
            v = now - float(s.cmd_last_visible)
            idle = v if idle is None else min(idle, v)
        except Exception:
            pass
    if idle is None or idle > IDLE_LIMIT:
        return 0.0
    gained = max(0.0, min(now - last, SAMPLE_CAP))
    if current_deity(char) and getattr(char.db, "worship_since", None):
        char.db.worship_active_seconds = (
            float(getattr(char.db, "worship_active_seconds", 0) or 0) + gained
        )
    return gained


def record_addresses(char, now=None):
    """Remember session addresses privately for cluster checks."""
    now = time.time() if now is None else now
    hist = [list(h) for h in (getattr(char.db, "worship_addr_hist", None) or [])]
    try:
        for s in char.sessions.all():
            addr = getattr(s, "address", None)
            if isinstance(addr, (tuple, list)):
                addr = addr[0] if addr else None
            if addr:
                hist.append([str(addr), now])
    except Exception:
        pass
    hist = [h for h in hist if now - float(h[1]) <= CLUSTER_WINDOW]
    char.db.worship_addr_hist = hist[-40:]


def address_keys(char):
    out = set()
    for h in list(getattr(char.db, "worship_addr_hist", None) or []):
        host = str(h[0])
        if host.count(":") == 1:
            host = host.split(":")[0]
        try:
            ip = ipaddress.ip_address(host)
        except Exception:
            out.add("raw:" + host)
            continue
        out.add("ip:" + str(ip))
        prefix = "/24" if ip.version == 4 else "/48"
        out.add("net:" + str(ipaddress.ip_network(host + prefix, strict=False)))
    return out


def staff_log(line):
    try:
        from django.conf import settings

        base = getattr(settings, "LOG_DIR", None) or "server/logs"
    except Exception:
        base = "server/logs"
    try:
        os.makedirs(base, exist_ok=True)
        with open(os.path.join(base, "pantheon_clusters.log"), "a") as fh:
            fh.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), line))
    except Exception:
        pass


# ------------------------------------------------------------------ buffs
BLESSING_BUFF_KEY = "god_blessing"
TICK_SECONDS = 60


def _buff_class():
    from evennia.contrib.rpg.buffs import BaseBuff

    class GodBlessingBuff(BaseBuff):
        name = "God's Blessing"
        flavor = "A small blessing from the god you worship."
        duration = -1
        tickrate = TICK_SECONDS
        refresh = True

        def at_tick(self, initial=True, *args, **kwargs):
            if initial:
                return
            try:
                blessing_tick(self.owner)
            except Exception:
                pass

    return GodBlessingBuff


def _handler(obj):
    try:
        from evennia.contrib.rpg.buffs import BuffHandler

        h = getattr(obj, "buffs", None)
        if isinstance(h, BuffHandler):
            return h
        return BuffHandler(obj)
    except Exception:
        return None


def apply_blessing_buff(char, slug):
    h = _handler(char)
    if h is None:
        return False
    try:
        h.add(_buff_class(), key=BLESSING_BUFF_KEY, to_cache={"god": slug})
        return True
    except Exception:
        return False


def remove_blessing_buff(char):
    h = _handler(char)
    if h is None:
        return
    try:
        b = h.get(BLESSING_BUFF_KEY)
        if b:
            b.remove(loud=False)
    except Exception:
        pass


# ------------------------------------------------------------------ worshipper scaling
def follower_bonus(n):
    """+5% per proven believer up to 10, then +2.5% each up to 20, then +1%, capped at +75%."""
    n = max(0, int(n))
    bonus = 0.05 * min(n, 10)
    if n > 10:
        bonus += 0.025 * min(n - 10, 10)
    if n > 20:
        bonus += 0.01 * (n - 20)
    return min(0.75, round(bonus, 4))


def follower_tier(n):
    n = int(n)
    if n <= 0:
        return "none proven"
    if n < 10:
        return "handful"
    if n < 30:
        return "congregation"
    return "multitude"


_MEM_CACHE = {}


def _all_characters():
    try:
        from evennia.objects.models import ObjectDB

        return list(ObjectDB.objects.filter(db_typeclass_path__contains="characters.Character"))
    except Exception:
        return []


def _last_active(char):
    acc = account_of(char)
    try:
        if acc is not None and acc.last_login:
            return acc.last_login.timestamp()
    except Exception:
        pass
    return 0.0


def worshipper_proven(char, now=None):
    """A worshipper counts for scaling only when proven (same rule as converts)."""
    now = time.time() if now is None else now
    if is_bot(char):
        return False
    if not current_deity(char):
        return False
    if int(getattr(char.db, "level", 1) or 1) < PROVEN_LEVEL:
        return False
    since = float(getattr(char.db, "worship_since", 0) or 0)
    if not since or now - since < PROVEN_FAITH_SECONDS:
        return False
    if float(getattr(char.db, "worship_active_seconds", 0) or 0) < PROVEN_ACTIVE_SECONDS:
        return False
    if now - _last_active(char) > ACTIVE_WINDOW:
        return False
    return True


def proven_worshipper_counts(now=None, force=False):
    """Cached per-god count of proven worshippers, one per account."""
    now = time.time() if now is None else now
    cached = _MEM_CACHE.get("counts")
    if cached and not force and now - cached[0] < CACHE_SECONDS:
        return dict(cached[1])
    seen = {}
    for ch in _all_characters():
        try:
            sample_activity(ch, now)
            if not worshipper_proven(ch, now):
                continue
            slug = current_deity(ch)
            aid = account_id(ch)
            key = ("acc", aid) if aid is not None else ("char", ch.id)
            seen.setdefault(slug, set()).add(key)
        except Exception:
            continue
    counts = {slug: len(seen.get(slug, ())) for slug in GOD_ORDER}
    _MEM_CACHE["counts"] = (now, counts)
    return dict(counts)


def proven_count(slug, now=None):
    return int(proven_worshipper_counts(now).get(slug, 0))


# ------------------------------------------------------------------ boons
def convert_records(char):
    raw = getattr(char.db, "preach_converts", None) or {}
    try:
        return {str(k): dict(v) for k, v in dict(raw).items()}
    except Exception:
        return {}


def proven_converts(char, now=None, log=False):
    """Return (proven_count, pending_count) after anti-cheat rules."""
    now = time.time() if now is None else now
    recs = convert_records(char)
    preacher_keys = address_keys(char)
    preacher_acc = account_id(char)
    proven = []
    pending = 0
    for cid, rec in recs.items():
        ok, why = _convert_proven(rec, preacher_acc, now)
        if ok:
            proven.append((cid, rec))
        else:
            pending += 1
    # Cluster rule: converts sharing an IP or /24 with the preacher or each
    # other count at most once in total.
    groups = []
    for cid, rec in proven:
        keys = set(rec.get("addr_keys") or [])
        merged = [keys | preacher_keys if keys & preacher_keys else set(keys)]
        groups.append({"ids": [cid], "keys": set(keys)})
    changed = True
    while changed:
        changed = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if groups[i] is None or groups[j] is None:
                    continue
                if groups[i]["keys"] & groups[j]["keys"]:
                    groups[i]["ids"] += groups[j]["ids"]
                    groups[i]["keys"] |= groups[j]["keys"]
                    groups[j] = None
                    changed = True
    groups = [g for g in groups if g]
    count = 0
    for g in groups:
        shares_preacher = bool(g["keys"] & preacher_keys)
        if len(g["ids"]) > 1 or shares_preacher:
            count += 1
            if log:
                staff_log(
                    "cluster preacher=%s converts=%s shares_preacher_net=%s"
                    % (getattr(char, "key", "?"), ",".join(g["ids"]), shares_preacher)
                )
        else:
            count += 1
    return count, pending


def _convert_proven(rec, preacher_acc, now):
    if rec.get("bot"):
        return False, "bot"
    if preacher_acc is not None and rec.get("account") == preacher_acc:
        return False, "same account"
    created = rec.get("account_created")
    preached = float(rec.get("preached_at") or 0)
    if created is not None and preached and float(created) > preached - NEW_ACCOUNT_WINDOW:
        return False, "new account"
    if int(rec.get("level", 1) or 1) < PROVEN_LEVEL:
        return False, "level"
    if float(rec.get("active_seconds", 0) or 0) < PROVEN_ACTIVE_SECONDS:
        return False, "active"
    converted = float(rec.get("converted_at") or 0)
    if not converted or now - converted < PROVEN_FAITH_SECONDS:
        return False, "faith time"
    if rec.get("god") != rec.get("current_god"):
        return False, "left"
    if now - float(rec.get("last_active", 0) or 0) > ACTIVE_WINDOW:
        return False, "inactive"
    return True, ""


def boon_tier(count):
    tier = 0
    for i, need in enumerate(BOON_TIERS):
        if count >= need:
            tier = i + 1
    return tier


def active_boon_tier(char, now=None):
    """Boon tier currently in effect: lost on renounce, back after 7 days of return."""
    now = time.time() if now is None else now
    slug = current_deity(char)
    if not slug:
        return 0
    earned = dict(getattr(char.db, "celestial_boons", None) or {})
    tier = int(earned.get(slug, 0) or 0)
    if tier <= 0:
        return 0
    lost = dict(getattr(char.db, "celestial_lost", None) or {})
    back_at = lost.get(slug)
    if back_at is not None:
        returned = float(getattr(char.db, "worship_since", 0) or 0)
        if not returned or now - returned < RETURN_STAY:
            return 0
        lost.pop(slug, None)
        char.db.celestial_lost = lost
    return tier


def refresh_boons(char, now=None):
    now = time.time() if now is None else now
    slug = current_deity(char)
    if not slug:
        return 0, 0, False
    count, pending = proven_converts(char, now, log=True)
    tier = boon_tier(count)
    earned = dict(getattr(char.db, "celestial_boons", None) or {})
    new = False
    if tier > int(earned.get(slug, 0) or 0):
        earned[slug] = tier
        char.db.celestial_boons = earned
        new = True
        try:
            from world import achievements

            achievements.award(char, "celestial_boon_%d" % tier)
        except Exception:
            pass
    return count, pending, new


def boon_title(char, now=None):
    slug = current_deity(char)
    tier = active_boon_tier(char, now)
    if not slug or tier <= 0:
        return None
    return GODS[slug]["titles"][tier - 1]


# ------------------------------------------------------------------ blessing strength
def blessing_state(char, now=None):
    """Return dict describing the current blessing, or None."""
    now = time.time() if now is None else now
    slug = current_deity(char)
    if not slug:
        return None
    cold = bool(getattr(char.db, "deity_cold", False))
    n = proven_count(slug, now)
    scale = 1.0 + follower_bonus(n)
    tier = active_boon_tier(char, now)
    base = float(GODS[slug]["blessing"]["base"])
    amount = 0.0 if cold else base * scale * (1.0 + 0.5 * tier)
    return {
        "god": slug,
        "cold": cold,
        "followers": n,
        "scale": scale,
        "boon_tier": tier,
        "kind": GODS[slug]["blessing"]["kind"],
        "amount": amount,
    }


def check_drift(char):
    """Warn once, then let the god go cold if alignment leaves its band."""
    slug = current_deity(char)
    if not slug:
        return None
    if alignment_fits(char, slug) and not (GODS[slug]["band"] == "dark" and is_holy(char)):
        if getattr(char.db, "deity_cold", False) or getattr(char.db, "deity_warned", False):
            char.db.deity_cold = False
            char.db.deity_warned = False
            return "%s warms to you again. The blessing returns." % short_name(slug)
        return None
    if getattr(char.db, "deity_cold", False):
        return None
    if not getattr(char.db, "deity_warned", False):
        char.db.deity_warned = True
        return (
            "|y%s grows distant. Your soul (%s) is drifting out of its "
            "fold. Mend your ways, or its blessing will go cold.|n"
            % (short_name(slug), alignment_label(char))
        )
    char.db.deity_cold = True
    return (
        "|y%s has gone cold. Its blessing stops until your soul "
        "returns to its fold.|n" % short_name(slug)
    )


def _heal(obj, amount):
    try:
        if obj.db.hp is None or obj.db.max_hp is None:
            return
        obj.db.hp = min(int(obj.db.max_hp), int(obj.db.hp) + int(amount))
    except Exception:
        pass


def _restore_sp(obj, amount):
    try:
        if obj.db.sp is None or obj.db.max_sp is None:
            return
        obj.db.sp = min(int(obj.db.max_sp), int(obj.db.sp) + int(amount))
    except Exception:
        pass


def blessing_tick(char, now=None):
    drift = check_drift(char)
    if drift:
        try:
            char.msg(drift)
        except Exception:
            pass
    st = blessing_state(char, now)
    if not st or st["cold"] or st["amount"] <= 0:
        return st
    amount = max(1, int(round(st["amount"])))
    kind = st["kind"]
    if kind == "heal":
        _heal(char, amount)
    elif kind == "sp":
        _restore_sp(char, amount)
    # dread: stored as an aura others can read; no self heal.
    char.db.deity_aura = {"god": st["god"], "kind": kind, "power": amount} if kind == "dread" else None
    if st["boon_tier"] >= 3 and char.location is not None:
        for other in list(char.location.contents):
            if other is char or not getattr(other, "has_account", False):
                continue
            if kind == "heal":
                _heal(other, max(1, amount // 2))
            elif kind == "sp":
                _restore_sp(other, max(1, amount // 2))
    return st


def dread_aura(char):
    """Dread power a dark worshipper projects (0 if none). Other systems may read it."""
    st = blessing_state(char)
    if st and st["kind"] == "dread" and not st["cold"]:
        return max(1, int(round(st["amount"])))
    return 0


# ------------------------------------------------------------------ worship
def worship(char, text, secret=False, now=None):
    from world import pantheon

    now = time.time() if now is None else now
    sample_activity(char, now)
    record_addresses(char, now)
    slug = resolve(text)
    if not slug:
        return False, "No god answers to '%s'. Type 'pantheon' to see the gods." % text
    name = short_name(slug)

    refusal = gate_refusal(char, slug)
    if refusal:
        return False, refusal

    if secret:
        ok, msg = pantheon.worship_god(char, slug, secret=True)
        return ok, msg

    cur = current_deity(char)
    if cur == slug:
        return True, "You already worship %s." % GODS[slug]["holm"]
    if cur:
        return False, (
            "You already worship %s. Renounce first with 'renounce'." % short_name(cur)
        )
    if not at_altar(char, slug):
        return False, (
            "You must kneel at the altar of %s, in %s, to swear worship."
            % (name, GODS[slug]["altar_name"])
        )

    set_deity(char, slug)
    char.db.worship_since = now
    char.db.worship_active_seconds = 0.0
    char.db.worship_sample_at = now
    char.db.deity_cold = False
    char.db.deity_warned = False
    if is_unraveler(char) and slug in DARK_PATRONS and not getattr(char.db, "unraveler_patron", None):
        char.db.unraveler_patron = slug
    try:
        pantheon.add_belief(slug, 1)
        pantheon.add_devotion(char, slug, 10)
    except Exception:
        pass
    apply_blessing_buff(char, slug)

    lines = [
        "You kneel at the altar and swear worship to %s." % GODS[slug]["holm"],
        "Alignment: %s. Blessing: %s." % (GODS[slug]["band"], GODS[slug]["blessing"]["label"]),
    ]
    welcome = _credit_preach(char, slug, now)
    if welcome:
        lines.append(welcome)
    # Returning worshipper: boon comes back after 7 days of staying.
    lost = dict(getattr(char.db, "celestial_lost", None) or {})
    if slug in lost:
        lines.append(
            "%s remembers your old flock. Stay faithful for seven days "
            "and your Celestial Boon returns." % name
        )
    return True, "\n".join(lines)


def renounce(char, now=None):
    now = time.time() if now is None else now
    slug = current_deity(char)
    if not slug:
        return False, "You worship no god. There is nothing to renounce."
    sample_activity(char, now)
    earned = dict(getattr(char.db, "celestial_boons", None) or {})
    if int(earned.get(slug, 0) or 0) > 0:
        lost = dict(getattr(char.db, "celestial_lost", None) or {})
        lost[slug] = now
        char.db.celestial_lost = lost
    clear_deity(char)
    char.db.worship_since = None
    char.db.deity_cold = False
    char.db.deity_warned = False
    char.db.deity_aura = None
    try:
        secrets = list(getattr(char.db, "pantheon_secret_gods", None) or [])
        char.db.pantheon_secret_gods = secrets
    except Exception:
        pass
    remove_blessing_buff(char)
    _mark_convert_left(char)
    line = "You renounce %s. The altar says nothing, which is worse." % GODS[slug]["holm"]
    if slug in (getattr(char.db, "celestial_lost", None) or {}):
        line += "\nYour Celestial Boon fades with your faith."
    return True, line


def _mark_convert_left(char):
    """Tell the preacher's record that this convert stopped worshipping."""
    ref = getattr(char.db, "preached_by", None)
    if not ref:
        return
    try:
        from evennia.objects.models import ObjectDB

        preacher = ObjectDB.objects.filter(id=int(ref)).first()
        if preacher is None:
            return
        recs = convert_records(preacher)
        key = str(char.id)
        if key in recs:
            recs[key]["current_god"] = None
            preacher.db.preach_converts = recs
    except Exception:
        pass


# ------------------------------------------------------------------ preach
def _is_player(obj):
    return bool(getattr(obj, "has_account", False)) or account_of(obj) is not None


def preach(char, text, now=None):
    now = time.time() if now is None else now
    sample_activity(char, now)
    record_addresses(char, now)
    slug = current_deity(char)
    if not slug:
        return False, "You worship no god yet. Nobody joins a faith you do not have."
    if not (text or "").strip():
        return False, "Preach to whom? Try: preach <player>"
    room = char.location
    target = None
    q = text.strip().lower()
    for obj in list(getattr(room, "contents", []) or []):
        if obj is char or not _is_player(obj):
            continue
        if str(obj.key).lower().startswith(q):
            target = obj
            break
    if target is None:
        return False, "There is no player called '%s' here." % text.strip()
    if is_bot(target) or is_bot(char):
        return False, "Test players cannot preach or be preached to."
    refusal = gate_refusal(target, slug)
    if refusal:
        return False, "%s cannot join %s. Their path or soul forbids it." % (target.key, short_name(slug))
    pairs = dict(getattr(char.db, "preach_pairs", None) or {})
    tid = str(target.id)
    if tid in pairs:
        return False, "You have already preached to %s. Once is faith, twice is nagging." % target.key
    pairs[tid] = {"god": slug, "at": now}
    char.db.preach_pairs = pairs
    invites = list(getattr(target.db, "preach_invites", None) or [])
    invites.append({"from": char.id, "name": char.key, "god": slug, "at": now})
    target.db.preach_invites = invites[-20:]
    record_addresses(target, now)
    try:
        target.msg(
            "%s speaks to you of %s: \"Walk with %s. The altar is open, "
            "and the company is mostly bearable.\"" % (char.key, GODS[slug]["holm"], short_name(slug))
        )
    except Exception:
        pass
    return True, (
        "You invite %s to worship %s. If they swear within a day, "
        "%s will note it." % (target.key, short_name(slug), short_name(slug))
    )


def _credit_preach(char, slug, now):
    invites = list(getattr(char.db, "preach_invites", None) or [])
    welcome = None
    for inv in reversed(invites):
        if inv.get("god") != slug:
            continue
        if now - float(inv.get("at") or 0) > PREACH_WINDOW:
            continue
        try:
            from evennia.objects.models import ObjectDB

            preacher = ObjectDB.objects.filter(id=int(inv["from"])).first()
        except Exception:
            preacher = None
        if preacher is None or preacher.id == char.id:
            continue
        recs = convert_records(preacher)
        key = str(char.id)
        if key in recs:
            recs[key]["current_god"] = slug
            preacher.db.preach_converts = recs
            break
        recs[key] = {
            "name": char.key,
            "god": slug,
            "current_god": slug,
            "preached_at": float(inv.get("at") or now),
            "converted_at": now,
            "account": account_id(char),
            "account_created": account_created(char),
            "bot": is_bot(char),
            "level": int(getattr(char.db, "level", 1) or 1),
            "active_seconds": 0.0,
            "last_active": now,
            "addr_keys": sorted(address_keys(char)),
        }
        preacher.db.preach_converts = recs
        char.db.preached_by = preacher.id
        try:
            from world import pantheon

            pantheon.add_devotion(preacher, current_deity(preacher) or slug, 5)
        except Exception:
            pass
        try:
            preacher.msg(
                "%s has joined %s after your preaching. Your god notes "
                "the favour, and squints a little." % (char.key, short_name(slug))
            )
        except Exception:
            pass
        welcome = (
            "Welcome to %s. %s spoke for you, and the god heard."
            % (short_name(slug), inv.get("name") or "Someone")
        )
        break
    return welcome


def sync_convert_records(char, now=None):
    """Update the preacher's snapshot of this convert's progress."""
    now = time.time() if now is None else now
    ref = getattr(char.db, "preached_by", None)
    if not ref:
        return
    try:
        from evennia.objects.models import ObjectDB

        preacher = ObjectDB.objects.filter(id=int(ref)).first()
        if preacher is None:
            return
        recs = convert_records(preacher)
        key = str(char.id)
        if key not in recs:
            return
        rec = recs[key]
        rec["level"] = int(getattr(char.db, "level", 1) or 1)
        rec["active_seconds"] = float(getattr(char.db, "worship_active_seconds", 0) or 0)
        rec["last_active"] = _last_active(char) or now
        rec["current_god"] = current_deity(char)
        rec["addr_keys"] = sorted(set(rec.get("addr_keys") or []) | address_keys(char))
        recs[key] = rec
        preacher.db.preach_converts = recs
    except Exception:
        pass


# ------------------------------------------------------------------ displays
def pantheon_lines(char, now=None):
    now = time.time() if now is None else now
    sample_activity(char, now)
    counts = proven_worshipper_counts(now)
    lines = ["The gods of the holms"]
    last_band = None
    for slug in GOD_ORDER:
        g = GODS[slug]
        if g["band"] != last_band:
            lines.append("")
            lines.append("%s gods:" % g["band"].capitalize())
            last_band = g["band"]
        lines.append(" %s (%s)" % (short_name(slug), follower_tier(counts.get(slug, 0))))
        lines.append("   %s" % _domain(slug))
    lines.append("")
    slug = current_deity(char)
    if slug:
        st = blessing_state(char, now)
        state = "cold" if st and st["cold"] else "warm"
        lines.append("You worship %s (%s)." % (short_name(slug), state))
        title = boon_title(char, now)
        if title:
            lines.append("Title: %s" % title)
    else:
        lines.append("You worship no god.")
    lines.append("Your soul: %s." % alignment_label(char))
    lines.append("See: pantheon <god>, worship <god>,")
    lines.append("preach <player>, renounce.")
    return "\n".join(lines)


def _domain(slug):
    try:
        from world import pantheon

        d = pantheon.DEITIES.get(slug)
        if d:
            return d["domain"]
    except Exception:
        pass
    return {
        "lloth": "Shadows, secrets and gathered souls",
        "mordulak": "Iron, blood and obedience",
        "shirija": "Ash, souls and careful ledgers",
        "talakh": "Ruin, struggle and spilled blood",
    }.get(slug, "")


def god_detail(char, text):
    slug = resolve(text)
    if not slug:
        return "No god is named '%s'. Type 'pantheon' to see them all." % text
    g = GODS[slug]
    n = proven_count(slug)
    lines = [
        g["holm"],
        "Alignment: %s" % g["band"],
        "Domain: %s" % _domain(slug),
        "Altar: %s" % g["altar_name"],
        "Followers: %s" % follower_tier(n),
        "Blessing: %s" % g["blessing"]["label"],
        "",
        g["lore"],
        "",
        g["quest"],
    ]
    if g["band"] == "dark":
        lines.append("")
        lines.append("Holy orders may not worship here.")
    return "\n".join(lines)


def achievements_lines(char, now=None):
    now = time.time() if now is None else now
    sample_activity(char, now)
    sync_convert_records(char, now)
    count, pending, new = refresh_boons(char, now)
    recs = convert_records(char)
    if not recs and not (getattr(char.db, "celestial_boons", None) or {}):
        return ""
    lines = ["", "Faith"]
    lines.append(" Proven converts: %d" % count)
    if pending:
        lines.append(" Pending converts: %d" % pending)
        lines.append(" " + SKEPTIC_LINE)
    active = active_boon_tier(char, now)
    for i, need in enumerate(BOON_TIERS):
        mark = "[x]" if count >= need else "[ ]"
        slug = current_deity(char)
        boon = GODS[slug]["boons"][i][1] if slug else "Celestial Boon"
        state = "" if (count < need or active > i) else " (dormant)"
        lines.append(" %s %d converts: %s%s" % (mark, need, boon, state))
    if new:
        lines.append(" Your god grants a Celestial Boon.")
    return "\n".join(lines)


def help_dict():
    return {
        "key": "gods",
        "aliases": ["worship", "pantheon", "preach", "renounce", "celestial boon"],
        "category": "Pantheon",
        "text": (
            "The gods fall into three folds. Light: Solarius, Vaelora and Khorvath. "
            "Neutral: Nyxara and Pippin. Dark: Vexis and the Votaries of Shadows, Iron, Ash and Ruin "
            "(Lloth, Mordulak, Shirija and Talakh). "
            "pantheon lists the gods with their fold and follower tier. pantheon <god> tells its lore. "
            "worship <god> swears faith at that god's altar. renounce leaves your god. "
            "Dawnweavers, their branches, Paladins and Sun Templars may not worship dark gods. "
            "Unravelers worship their own dark patron. A god whose fold your soul leaves warns you, then goes cold. "
            "Each god gives a small blessing that grows with its proven followers. "
            "preach <player> invites someone in the room to your god. Proven converts earn Celestial Boons at 5, 15 and 50. "
            "A convert is proven when it is a separate, older account, level 10 or more, with three hours of active play, still faithful after seven days. "
            "See also: lore gods."
        ),
    }


def lore_entries():
    out = {}
    for slug in GOD_ORDER:
        g = GODS[slug]
        short = short_name(slug)
        aliases = [short.lower()]
        if slug in DARK_PATRONS:
            aliases.append(slug)
        out["god_" + slug] = (
            short,
            aliases,
            [
                "%s is a %s god. %s" % (short, g["band"], g["lore"]),
                "Altar: %s. %s" % (g["altar_name"], g["quest"]),
            ],
        )
    return out
