"""
The Pantheon of Gods and Deity Worship (Third Character Pillar for HOLM).

Completely separate from the Sovereign Dungeon Master AI! The gods think they
rule the cosmos, while the snarky Sovereign on the Citadel Throne treats them
like unruly guests in their own dungeon.

Core pillars implemented here:
  1. Belief Is Power (Discworld): Major Gods with dozens of worshippers are
     strong and stable; starving Small Gods with only 1 to 3 fanatics are
     desperate and reckless, granting huge high-risk miracles that can scorch
     or drain the worshipper.
  2. Prayer & Gold Tithing: Pray and tithe silver at the Cathedral of Valenholm
     (landmark_ca) or the Ninefold Hearth (landmark_pv) to build Devotion and
     raise your deity's live Belief count.
  3. Combat Miracles: High devotion can trigger a Miracle Save (cheat death at
     1 HP in the nick of time) or a Divine Smite (finishing off a wounded foe).
  4. Apostasy Wrath: Forsaking a god brands you as Smited, Tainted, or Marked
     for Death with real combat penalties until you atone.
  5. Paladin / Crusader Synergy & Secret Multi-God Worship: Paladins, Crusaders,
     and Dawnweavers gain +25% devotion and +15% miracle triggers. High-level
     Paladins/Crusaders (or Level 50+ veterans, including Level 1,000 raid bots)
     can secretly worship up to 2 extra deities ('worship <god> secret') for
     stacked boons, carrying a juicy Jealous Discovery risk (highest when
     stacking rival deities!).
  6. Divine Descent & God-Bane Deicide: When a God physically manifests in
     Valenholm ('descent <god>'), they are completely INVULNERABLE unless an
     attacker uses a God-Bane Relic (Shard of Unbelief, via 'godbane') to strip
     their immortality for a 45-second kill window!
"""

import json
import random
import time

from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

DEITIES = {
    "solarius": {
        "slug": "solarius",
        "name": "Solarius, the Golden Scales",
        "short": "Solarius",
        "tier": "major",
        "base_worshippers": 48,
        "domain": "Dawn, Oaths, Justice, and Radiant Shields",
        "dogma": "Hold your word, shield the weak, and stand firm in daylight.",
        "boon": "Steady Miracle Saves and radiant smites that never misfire.",
        "rival": "vexis",
        "desc": (
            "Solarius is venerated across the marble nave of Valenholm as a stern figure "
            "bearing brass scales and a sun-forged glaive. Fed by forty-eight devout "
            "tithes each week, Solarius answers prayers with calm, dependable radiance."
        ),
        "smite_line": "A pillar of measured golden sunlight drops from the heavens upon {foe}!",
        "save_line": "Golden scales chime in the air! Solarius stays the fatal blow and leaves you standing at 1 HP!",
    },
    "vaelora": {
        "slug": "vaelora",
        "name": "Vaelora, Mother of the Hearth",
        "short": "Vaelora",
        "tier": "major",
        "base_worshippers": 41,
        "domain": "Mercy, Healing, Sanctuary, and Warm Bread",
        "dogma": "Mend the broken, shelter the stray, and never strike a beggar.",
        "boon": "Generous nick-of-time saves that restore extra HP and steady healing grace.",
        "rival": "khorvath",
        "desc": (
            "Vaelora's altar smells of cinnamon, tallow, and clean bandages. She is a "
            "well-fed Major Goddess whose clergy run half the soup kitchens in Valenholm."
        ),
        "smite_line": "Warm hearth-fire flares white-hot and sears {foe} back from the innocent!",
        "save_line": "The scent of hearth-bread wraps around your ribs! Vaelora knits your breath back at the brink of death!",
    },
    "khorvath": {
        "slug": "khorvath",
        "name": "Khorvath, Lord of the Iron Anvil",
        "short": "Khorvath",
        "tier": "major",
        "base_worshippers": 35,
        "domain": "War, Forge-Fire, Valour, and Unbroken Steel",
        "dogma": "Strike first, never flee a worthy foe, and honour good iron.",
        "boon": "Reliable forge-fire Divine Smites on wounded enemies.",
        "rival": "vaelora",
        "desc": (
            "Khorvath sits behind a roaring brazier in a soot-blackened smith's apron, "
            "broad as a gatehouse. Soldiers and smiths keep his coffers heavy with silver."
        ),
        "smite_line": "An anvil-bell tolls in the clouds! Khorvath slams white-hot slag straight into {foe}!",
        "save_line": "Khorvath bellows from the forge: 'Get up, soldier!' Iron grit keeps you alive at 1 HP!",
    },
    "nyxara": {
        "slug": "nyxara",
        "name": "Nyxara, the Moth of Forgotten Names",
        "short": "Nyxara",
        "tier": "small",
        "base_worshippers": 3,
        "domain": "Lost Secrets, Dusk, and Desperate Critical Strikes",
        "dogma": "Whisper names nobody remembers and gamble in the dark.",
        "boon": "Reckless Small God: massive shadow smites, with a risk of scorching your own nerves.",
        "rival": "solarius",
        "desc": (
            "Nyxara's shrine is a cracked alcove behind a pillar where three trembling "
            "candles flicker. Starving for belief, she bargains wildly and pours far "
            "more power into a single prayer than is safe for mortal bones."
        ),
        "smite_line": "A swarm of pale spectral moths erupts from your shadow and shreds {foe}!",
        "save_line": "Nyxara shrieks in desperation and yanks your soul back from the brink, leaving frostbite across your hands!",
    },
    "pippin": {
        "slug": "pippin",
        "name": "Pippin, Patron of Cracked Cobbles and Stray Coins",
        "short": "Pippin",
        "tier": "small",
        "base_worshippers": 2,
        "domain": "Gutter Luck, Found Bronze, and Absurd Escapes",
        "dogma": "Pocket every dropped coin and laugh when the roof leaks.",
        "boon": "Reckless Small God: outrageous last-second saves and lucky coin bursts that can scatter your own purse.",
        "rival": "khorvath",
        "desc": (
            "Pippin is a ragged little deity about ninety centimetres tall whose altar "
            "is an overturned crate behind the cathedral steps. With barely two faithful "
            "left in Valenholm, Pippin will bend probability like a wet pretzel just to keep "
            "one more worshipper breathing."
        ),
        "smite_line": "A loose roof-tile falls from a clear sky and clocks {foe} square on the skull!",
        "save_line": "You trip over a lucky bronze coin at the exact millisecond the killing blow whistles past your ear!",
    },
    "vexis": {
        "slug": "vexis",
        "name": "Vexis, the Whispering Rust",
        "short": "Vexis",
        "tier": "small",
        "base_worshippers": 1,
        "domain": "Decay, Ruin, Corroded Steel, and Forbidden Fury",
        "dogma": "Let all empires turn to red dust and feed the rust.",
        "boon": "Starving Small God: terrifying corrosive smites that bite deep into foes and sometimes drink your own HP.",
        "rival": "solarius",
        "desc": (
            "Vexis clings to existence by a single rusted nail driven into the cathedral "
            "gutter. Almost wholly forgotten, Vexis is frantic, vicious, and eager to "
            "grant ruinous power to anyone foolish enough to whisper its name."
        ),
        "smite_line": "Clouds of screaming red rust burst from the flagstones and dissolve {foe}'s hide!",
        "save_line": "Vexis hisses 'Not yet, my last vessel!' and binds your ribs together with jagged iron wire!",
    },
    "lloth": {
        "slug": "lloth",
        "name": "Lloth, Votary of Shadows",
        "short": "Lloth",
        "tier": "dark",
        "base_worshippers": 6,
        "domain": "Shadows, Secrets, and Gathered Souls",
        "dogma": "Serve the dark patron and bring what it asks.",
        "boon": "A dread aura that unsettles foes.",
        "rival": "solarius",
        "desc": "Lloth is one of the dark patrons the Unravelers serve.",
        "smite_line": "A cold dread falls out of the dark upon {foe}!",
        "save_line": "Lloth drags you back from the brink, and asks for payment later.",
    },
    "mordulak": {
        "slug": "mordulak",
        "name": "Mordulak, Votary of Iron",
        "short": "Mordulak",
        "tier": "dark",
        "base_worshippers": 6,
        "domain": "Iron, Blood, and Obedience",
        "dogma": "Serve the dark patron and bring what it asks.",
        "boon": "A dread aura that unsettles foes.",
        "rival": "solarius",
        "desc": "Mordulak is one of the dark patrons the Unravelers serve.",
        "smite_line": "A cold dread falls out of the dark upon {foe}!",
        "save_line": "Mordulak drags you back from the brink, and asks for payment later.",
    },
    "shirija": {
        "slug": "shirija",
        "name": "Shirija, Votary of Ash",
        "short": "Shirija",
        "tier": "dark",
        "base_worshippers": 6,
        "domain": "Ash, Souls, and Careful Ledgers",
        "dogma": "Serve the dark patron and bring what it asks.",
        "boon": "A dread aura that unsettles foes.",
        "rival": "solarius",
        "desc": "Shirija is one of the dark patrons the Unravelers serve.",
        "smite_line": "A cold dread falls out of the dark upon {foe}!",
        "save_line": "Shirija drags you back from the brink, and asks for payment later.",
    },
    "talakh": {
        "slug": "talakh",
        "name": "Talakh, Votary of Ruin",
        "short": "Talakh",
        "tier": "dark",
        "base_worshippers": 6,
        "domain": "Ruin, Struggle, and Spilled Blood",
        "dogma": "Serve the dark patron and bring what it asks.",
        "boon": "A dread aura that unsettles foes.",
        "rival": "solarius",
        "desc": "Talakh is one of the dark patrons the Unravelers serve.",
        "smite_line": "A cold dread falls out of the dark upon {foe}!",
        "save_line": "Talakh drags you back from the brink, and asks for payment later.",
    },
}

DEITY_ORDER = ["solarius", "vaelora", "khorvath", "nyxara", "pippin", "vexis", "lloth", "mordulak", "shirija", "talakh"]

APOSTASY_WRATHS = [
    ("smited", "Smited", "Divine lightning scorched your spirit (-10% max damage until you atone)."),
    ("tainted", "Tainted", "A dark brand mars your brow (shops and altars recoil, +15% damage taken until you atone)."),
    ("marked_for_death", "Marked for Death", "Zealots and omens hound your footsteps (no Miracle Saves, +20% damage taken until you atone)."),
]

AVATAR_TAG = "divine_avatar_id"
RELIC_TAG = "godbane_relic_id"
MORTAL_WINDOW_SECONDS = 45.0


def _conf(key, default=None, value=None, set_=False):
    from evennia.server.models import ServerConfig
    if set_:
        ServerConfig.objects.conf(key, value=value)
        return value
    return ServerConfig.objects.conf(key, default=default)


def _belief_map():
    raw = _conf("reddragon_pantheon_belief", "")
    if raw:
        try:
            d = json.loads(raw)
            if isinstance(d, dict):
                return d
        except Exception:
            pass
    return {}


def _save_belief_map(d):
    _conf("reddragon_pantheon_belief", value=json.dumps(d), set_=True)


def worshipper_count(slug):
    spec = DEITIES.get(slug)
    if not spec:
        return 0
    bonus = int(_belief_map().get(slug, 0) or 0)
    return max(0, int(spec["base_worshippers"]) + bonus)


def add_belief(slug, delta=1):
    d = _belief_map()
    d[slug] = max(-int(DEITIES[slug]["base_worshippers"]), int(d.get(slug, 0) or 0) + int(delta))
    _save_belief_map(d)


def is_small_god(slug):
    return worshipper_count(slug) < 10


def stability_label(slug):
    cnt = worshipper_count(slug)
    if cnt >= 25:
        return "Major God (Mighty and Stable)"
    if cnt >= 10:
        return "Rising God (Steady)"
    if cnt >= 3:
        return "Small God (Hungry and Reckless)"
    return "Starving Small God (Desperate and Volatile)"


def resolve_deity(text):
    raw = (text or "").strip().lower()
    if not raw:
        return None
    if raw in DEITIES:
        return DEITIES[raw]
    for slug in DEITY_ORDER:
        d = DEITIES[slug]
        if raw == d["short"].lower() or raw in d["name"].lower() or slug.startswith(raw):
            return d
    return None


def is_altar_room(char):
    loc = getattr(char, "location", None)
    if not loc:
        return False
    iid = loc.db.illium_id or ""
    if iid in ("landmark_ca", "landmark_pv"):
        return True
    key = (loc.key or "").lower()
    return "cathedral" in key or "ninefold hearth" in key or "altar" in key


def is_paladin_class(char):
    """True if the character belongs to Paladin, Crusader, or Dawnweaver (Order of the Protectors)."""
    try:
        from world import prestige
        cls = (prestige.char_class(char) or "").lower()
        return any(w in cls for w in ("paladin", "crusader", "dawnweaver", "templar"))
    except Exception:
        return False


def can_secret_multigod(char):
    """High-level Paladins/Crusaders (Level >= 20) or Level >= 50 veterans may secretly worship multiple gods."""
    lvl = int(getattr(char.db, "level", 1) or 1)
    if is_paladin_class(char) and lvl >= 20:
        return True
    return lvl >= 50


def primary_god(char):
    slug = getattr(char.db, "pantheon_god", None)
    if slug not in DEITIES:
        # character.db.deity is the shared worship record (altar prayers read it).
        slug = getattr(char.db, "deity", None)
    return slug if slug in DEITIES else None


def secret_gods(char):
    raw = list(getattr(char.db, "pantheon_secret_gods", None) or [])
    return [s for s in raw if s in DEITIES and s != primary_god(char)]


def all_gods(char):
    out = []
    pg = primary_god(char)
    if pg:
        out.append(pg)
    for sg in secret_gods(char):
        if sg not in out:
            out.append(sg)
    return out


def devotion(char, slug=None):
    slug = slug or primary_god(char)
    if not slug:
        return 0
    scores = dict(getattr(char.db, "pantheon_devotion", None) or {})
    return int(scores.get(slug, 0) or 0)


def add_devotion(char, slug, amount):
    if is_paladin_class(char):
        amount = int(round(amount * 1.25))
    scores = dict(getattr(char.db, "pantheon_devotion", None) or {})
    scores[slug] = max(0, int(scores.get(slug, 0) or 0) + int(amount))
    char.db.pantheon_devotion = scores
    return scores[slug]


def apostasy_status(char):
    st = getattr(char.db, "pantheon_apostasy", None)
    if st and hasattr(st, "get") and st.get("slug"):
        return st
    return None


def worship_god(char, deity_text, secret=False):
    d = resolve_deity(deity_text)
    if not d:
        return False, "No deity answers to '%s'. Type 'pantheon' to see the gods of Valenholm." % deity_text
    slug = d["slug"]

    if secret:
        if not can_secret_multigod(char):
            return False, (
                "Secret multi-god worship requires a high-level Paladin/Crusader (Level 20+) "
                "or a Level 50+ veteran."
            )
        pg = primary_god(char)
        if not pg:
            return False, "Swear to a primary deity first with 'worship <god>' before taking secret oaths."
        if pg == slug:
            return False, "You already worship %s openly as your primary deity." % d["short"]
        slist = secret_gods(char)
        if slug in slist:
            return False, "You already keep a secret shrine to %s." % d["short"]
        if len(slist) >= 2:
            return False, "Even a seasoned Paladin dares hold at most two secret oaths at once."
        slist.append(slug)
        char.db.pantheon_secret_gods = slist
        add_belief(slug, 1)
        add_devotion(char, slug, 15)
        rival_warn = ""
        if DEITIES[pg]["rival"] == slug or d["rival"] == pg:
            rival_warn = (
                " |RWarning: %s and %s are bitter RIVALS! Every prayer and miracle now "
                "carries a steep Jealous Discovery risk!|n" % (DEITIES[pg]["short"], d["short"])
            )
        return True, (
            "Beneath a hooded cloak, you whisper a secret oath to |Y%s|n while keeping %s "
            "as your public patron.%s" % (d["name"], DEITIES[pg]["short"], rival_warn)
        )

    cur = primary_god(char)
    if cur == slug:
        return True, "You already stand in the faithful flock of %s (Devotion: %d)." % (d["name"], devotion(char, slug))
    if cur is not None:
        return False, (
            "You already worship %s! If you wish to abandon them, type 'forsake' first "
            "(and brace for Apostasy Wrath), or if you are a high-level Paladin try "
            "'worship %s secret'." % (DEITIES[cur]["name"], slug)
        )

    char.db.pantheon_god = slug
    add_belief(slug, 1)
    dev = add_devotion(char, slug, 10)
    extra = " Your Paladin vows deepen this bond (+25% devotion and miracle grace)." if is_paladin_class(char) else ""
    return True, (
        "You kneel and swear your devotion to |Y%s|n (%s).%s\n"
        "  Dogma    : %s\n"
        "  Devotion : %d  (Visit the Cathedral of Valenholm to pray and tithe silver!)"
        % (d["name"], stability_label(slug), extra, d["dogma"], dev)
    )


def _check_jealous_discovery(char, trigger_context="prayer"):
    """
    If a character secretly worships multiple gods, roll for Jealous Discovery.
    Stacking rival gods has a much higher chance of being caught!
    """
    pg = primary_god(char)
    slist = secret_gods(char)
    if not pg or not slist:
        return None
    rival_hit = None
    for sg in slist:
        if DEITIES[pg]["rival"] == sg or DEITIES[sg]["rival"] == pg:
            rival_hit = sg
            break
    chance = 0.35 if rival_hit else 0.12
    if random.random() >= chance:
        return None
    caught = rival_hit or slist[-1]
    scene = _jealous_scene(pg, list(slist))
    slist = [s for s in slist if s != caught]
    char.db.pantheon_secret_gods = slist
    # Both gods unleash jealous wrath!
    burn = max(10, int(int(char.db.max_hp or 60) * 0.25))
    char.db.hp = max(1, int(char.db.hp or 1) - burn)
    char.db.pantheon_apostasy = {
        "slug": "tainted",
        "name": "Tainted by Divine Jealousy",
        "god": DEITIES[pg]["short"] + " and " + DEITIES[caught]["short"],
        "desc": "Both deities caught your secret double-dealing (+15% damage taken until you atone).",
    }
    scene_text = scene.get("scene") if isinstance(scene, dict) else ""
    header = "|R*** JEALOUS DISCOVERY! ***|n"
    if scene_text:
        return (
            "%s\n%s\n"
            "Twin bolts of jealous lightning slam into you for %d damage, shattering your "
            "secret oath to %s and branding you |rTainted by Divine Jealousy|n!"
            % (header, scene_text, burn, DEITIES[caught]["short"])
        )
    return (
        "%s\n"
        "During your %s, |Y%s|n catches the unmistakable scent of |Y%s|n upon your soul! "
        "Twin bolts of jealous lightning slam into you for %d damage, shattering your "
        "secret oath to %s and branding you |rTainted by Divine Jealousy|n!"
        % (header, trigger_context, DEITIES[pg]["short"], DEITIES[caught]["short"], burn, DEITIES[caught]["short"])
    )


def pray(char):
    pg = primary_god(char)
    if not pg:
        return False, "You worship no deity yet. Type 'pantheon' and then 'worship <god>'."
    now = time.time()
    last = float(getattr(char.db, "pantheon_last_pray", 0) or 0)
    if now - last < 8.0:
        return False, "Your last prayer still lingers in the air. Wait a moment before praying again."
    char.db.pantheon_last_pray = now

    at_altar = is_altar_room(char)
    gain = 12 if at_altar else 5
    dev = add_devotion(char, pg, gain)
    # Also nourish secret gods slightly.
    for sg in secret_gods(char):
        add_devotion(char, sg, max(2, gain // 2))

    # Small heal on prayer.
    if char.db.hp is not None and char.db.max_hp is not None:
        heal = 12 if at_altar else 5
        char.db.hp = min(int(char.db.max_hp), int(char.db.hp) + heal)

    d = DEITIES[pg]
    lines = [
        "You bow your head and pray to |Y%s|n%s."
        % (d["name"], " before the Cathedral altar" if at_altar else ""),
        "  Devotion rises to %d (%s)." % (dev, stability_label(pg)),
    ]
    if is_small_god(pg):
        lines.append(
            "  |m%s drinks your prayer with starving eagerness, whispering reckless promises.|n"
            % d["short"]
        )
    jealous = _check_jealous_discovery(char, "prayer")
    if jealous:
        lines.append(jealous)
    return True, "\n".join(lines)


def tithe(char, amount):
    from world import evennia_systems as sysmod

    pg = primary_god(char)
    if not pg:
        return False, "You worship no deity yet. Choose a patron with 'worship <god>' first."
    if amount <= 0:
        return False, "Tithe a positive number of silver coins, for example: tithe 10"
    have = sysmod.silver(char)
    if have < amount:
        return False, "You carry only %d silver, not enough to tithe %d." % (have, amount)

    at_altar = is_altar_room(char)
    sysmod.add_silver(char, -amount)
    mult = 2.0 if at_altar else 1.0
    gain = max(1, int(round(amount * mult)))
    dev = add_devotion(char, pg, gain)
    belief_gain = max(1, amount // 10)
    add_belief(pg, belief_gain)

    # Clear apostasy if they tithe at least 20 silver at an altar!
    atoned_msg = ""
    if apostasy_status(char) and amount >= 20:
        char.db.pantheon_apostasy = None
        atoned_msg = "\n  |gYour generous penance lifts the stain of Apostasy from your brow!|n"

    d = DEITIES[pg]
    lines = [
        "You lay %d silver upon the offering plate for |Y%s|n%s."
        % (amount, d["name"], " at the Cathedral altar" if at_altar else ""),
        "  Devotion: %d  |  %s's Belief count is now %d (%s).%s"
        % (dev, d["short"], worshipper_count(pg), stability_label(pg), atoned_msg),
    ]
    jealous = _check_jealous_discovery(char, "tithing")
    if jealous:
        lines.append(jealous)
    return True, "\n".join(lines)


def forsake(char):
    pg = primary_god(char)
    if not pg:
        return False, "You have no patron deity to forsake."
    d = DEITIES[pg]
    char.db.pantheon_god = None
    char.db.pantheon_secret_gods = []
    add_belief(pg, -1)

    slug, wname, wdesc = random.choice(APOSTASY_WRATHS)
    prof = _expanded_profile(pg)
    aw = prof.get("apostasy_wrath") if isinstance(prof.get("apostasy_wrath"), dict) else {}
    brand_display = aw.get("brand") or wname
    curse_display = aw.get("curse") or wdesc
    prose_display = aw.get("prose") or ("You spit upon the altar of %s and renounce your vows! The heavens crack open!" % d["name"])
    char.db.pantheon_apostasy = {
        "slug": slug,
        "name": brand_display,
        "god": d["short"],
        "desc": curse_display,
    }
    # Immediate divine smite sting!
    if char.db.hp is not None and char.db.max_hp is not None:
        sting = max(8, int(int(char.db.max_hp) * 0.20))
        char.db.hp = max(1, int(char.db.hp) - sting)
    else:
        sting = 8

    return True, (
        "|R*** APOSTASY WRATH! ***|n\n"
        "%s (-%d HP)\n"
        "  Brand : |r%s|n\n"
        "  Curse : %s\n"
        "  (To lift this curse, swear to a deity and tithe at least 20 silver, or type 'atone' at the Cathedral.)"
        % (prose_display, sting, brand_display, curse_display)
    )


def atone(char):
    from world import evennia_systems as sysmod

    st = apostasy_status(char)
    if not st:
        return False, "No stain of Apostasy rests upon your soul."
    cost = 20
    have = sysmod.silver(char)
    if have < cost:
        return False, "Atonement requires a penance offering of %d silver (you carry %d)." % (cost, have)
    sysmod.add_silver(char, -cost)
    char.db.pantheon_apostasy = None
    return True, (
        "|gYou kneel in quiet penance and lay %d silver upon the stones. The brand of "
        "%s fades from your brow.|n" % (cost, st.get("name", "Apostasy"))
    )


# ---------------------------------------------------------------------------
# Combat Miracle Integration (Miracle Save + Divine Smite + Apostasy Penalties)
# ---------------------------------------------------------------------------

def apostasy_damage_taken_mult(char):
    st = apostasy_status(char)
    if not st:
        return 1.0
    if st.get("slug") == "marked_for_death":
        return 1.20
    if st.get("slug") == "tainted":
        return 1.15
    return 1.0


def apostasy_damage_dealt_mult(char):
    st = apostasy_status(char)
    if st and st.get("slug") == "smited":
        return 0.90
    return 1.0


def try_miracle_save(char):
    """
    Called when a player's HP hits <= 0. If devoted enough (and not Marked for Death),
    their deity can intervene in the nick of time and keep them alive!
    Returns (saved_bool, message).
    """
    st = apostasy_status(char)
    if st and st.get("slug") == "marked_for_death":
        return False, ""

    gods = all_gods(char)
    if not gods:
        return False, ""

    # Cooldown so a single fight cannot spam infinite saves.
    now = time.time()
    last = float(getattr(char.ndb, "last_miracle_save", 0) or 0)
    if now - last < 30.0:
        return False, ""

    for slug in gods:
        dev = devotion(char, slug)
        if dev < 20:
            continue
        chance = min(0.55, 0.12 + (dev / 200.0))
        if is_paladin_class(char):
            chance += 0.15
        if is_small_god(slug):
            chance += 0.10
        if random.random() < chance:
            char.ndb.last_miracle_save = now
            d = DEITIES[slug]
            restore = 1 if slug != "vaelora" else max(5, int(int(char.db.max_hp or 60) * 0.15))
            char.db.hp = restore
            prof = _expanded_profile(slug)
            save_prose = prof.get("miracle_save") or d["save_line"]
            msg = "|Y[DIVINE MIRACLE SAVE]|n %s" % save_prose
            if is_small_god(slug):
                msg += " |m(A starving Small God drains your breath to keep you upright!)|n"
            return True, msg
    return False, ""


def try_divine_smite(char, target):
    """
    Called during combat rounds when the target is wounded (<= 45% HP).
    Devoted worshippers may trigger a Divine Smite from their primary or secret god!
    Returns (extra_damage, [lines]).
    """
    if is_invulnerable_avatar(target):
        return 0, []
    gods = all_gods(char)
    if not gods:
        return 0, []
    hp = int(getattr(target.db, "hp", 1) or 1)
    mhp = max(1, int(getattr(target.db, "max_hp", 1) or 1))
    if hp <= 0 or (hp / float(mhp)) > 0.45:
        return 0, []

    total_dmg = 0
    lines = []
    for slug in gods:
        dev = devotion(char, slug)
        if dev < 15:
            continue
        chance = min(0.45, 0.10 + (dev / 250.0))
        if is_paladin_class(char):
            chance += 0.15
        if random.random() < chance:
            d = DEITIES[slug]
            base = max(6, int(10 + dev * 0.4 + int(char.db.level or 1) * 1.2))
            if is_small_god(slug):
                # Starving Small God: huge reckless smite, small chance of self-scorch!
                base = int(round(base * 1.65))
                if random.random() < 0.25:
                    backlash = max(3, int(base * 0.15))
                    char.db.hp = max(1, int(char.db.hp) - backlash)
                    lines.append(
                        "|m%s's starving fervor scorches your own palms for %d backlash damage!|n"
                        % (d["short"], backlash)
                    )
            total_dmg += base
            lines.append(
                "|Y[DIVINE SMITE - %s]|n %s (%d radiant damage!)"
                % (d["short"], d["smite_line"].format(foe=target.tier_name()), base)
            )
    if total_dmg > 0 and secret_gods(char):
        jealous = _check_jealous_discovery(char, "divine smite")
        if jealous:
            lines.append(jealous)
    return total_dmg, lines


# ---------------------------------------------------------------------------
# Divine Descent & God-Bane Deicide
# ---------------------------------------------------------------------------

def is_divine_avatar(target):
    return bool(getattr(target, "db", None) and target.db.is_divine_avatar)


def is_invulnerable_avatar(target):
    if not is_divine_avatar(target):
        return False
    until = float(getattr(target.db, "mortal_until", 0) or 0)
    return time.time() > until


def spawn_divine_descent(god_text="vexis", room=None):
    """Manifest a God Avatar in Valenholm and drop a Shard of Unbelief (God-Bane Relic) nearby."""
    d = resolve_deity(god_text) or DEITIES["vexis"]
    slug = d["slug"]

    if room is None:
        found = search_object_by_tag(key="landmark_ca", category="illium_id")
        if not found:
            found = search_object_by_tag(key="I_15_26", category="illium_id")
        room = found[0] if found else None
    if room is None:
        return None, None

    # Clean up any old avatar first.
    for old in search_object_by_tag(key=AVATAR_TAG, category="pantheon"):
        old.delete()

    avatar = create_object("typeclasses.monsters.Monster", key="Avatar of %s" % d["short"], location=room)
    avatar.tags.add(AVATAR_TAG, category="pantheon")
    avatar.aliases.clear()
    for al in (slug, d["short"].lower(), "avatar", "god", "deity", "divine avatar"):
        avatar.aliases.add(al)
    avatar.db.short_name = "Avatar of %s" % d["short"]
    avatar.db.desc = (
        "Towering three metres tall in blinding divine radiance, the physical Avatar of "
        "%s has stepped into mortal Valenholm! Ordinary steel and magic part harmlessly "
        "around its immortal form unless shattered by a God-Bane Relic." % d["name"]
    )
    avatar.db.level = 120
    avatar.db.max_hp = 12000
    avatar.db.hp = 12000
    avatar.db.dmg_min = 38
    avatar.db.dmg_max = 80
    avatar.db.xp_reward = 200000
    avatar.db.is_divine_avatar = True
    avatar.db.god_slug = slug
    avatar.db.mortal_until = 0.0
    avatar.db.attack_verb = "smites"

    # Ensure a Shard of Unbelief (God-Bane Relic) exists in the room for testing/play.
    relic = None
    for obj in room.contents:
        if obj.tags.has(RELIC_TAG, category="pantheon"):
            relic = obj
            break
    if relic is None:
        relic = create_object("typeclasses.items.GameItem", key="a Shard of Unbelief", location=room)
        relic.tags.add(RELIC_TAG, category="pantheon")
        relic.aliases.clear()
        for al in ("shard", "unbelief", "godbane", "god-bane", "relic"):
            relic.aliases.add(al)
        relic.db.desc = (
            "A jagged ten-centimetre sliver of matte black obsidian weighing 0.3 kg. "
            "It refuses to reflect starlight or candlelight alike. Brandish it with "
            "'godbane' in the presence of a manifesting God to strip their immortality "
            "for 45 seconds."
        )
        relic.db.weight = 0.3

    try:
        from evennia.server.sessionhandler import SESSIONS
        SESSIONS.announce_all(
            "\n|Y*** DIVINE DESCENT! ***|n\n"
            "%s has physically descended into %s! The Avatar is IMMORTAL unless struck "
            "with a God-Bane Relic (Shard of Unbelief)!" % (d["name"], room.key)
        )
    except Exception:
        pass
    return avatar, relic


def use_godbane(char):
    """Use a carried or room Shard of Unbelief to strip a Divine Avatar's immortality for 45 s."""
    loc = getattr(char, "location", None)
    if not loc:
        return False, "You are nowhere."
    avatar = None
    for obj in loc.contents:
        if is_divine_avatar(obj):
            avatar = obj
            break
    if avatar is None:
        return False, "There is no manifesting Divine Avatar here to strike with God-Bane."

    relic = None
    for obj in list(char.contents) + list(loc.contents):
        if obj.tags.has(RELIC_TAG, category="pantheon"):
            relic = obj
            break
    if relic is None:
        return False, "You need a God-Bane Relic (such as a Shard of Unbelief) to strip a god's immortality!"

    avatar.db.mortal_until = time.time() + MORTAL_WINDOW_SECONDS
    return True, (
        "|R*** GOD-BANE UNLEASHED! ***|n\n"
        "You raise %s and drive its cold silence straight into %s's aura! "
        "Divine golden blood spills onto the stones: %s is now MORTAL AND KILLABLE "
        "for the next %d seconds! STRIKE NOW!"
        % (relic.key, avatar.key, avatar.key, int(MORTAL_WINDOW_SECONDS))
    )


def on_divine_avatar_slain(killer, avatar):
    """Record Deicide in the rhyming Chronicle and award Legendary Achievement: Godslayer."""
    slug = getattr(avatar.db, "god_slug", "vexis")
    d = DEITIES.get(slug, DEITIES["vexis"])
    add_belief(slug, -max(1, worshipper_count(slug) // 3))

    banner = "\n".join([
        "",
        "|R" + "=" * 68 + "|n",
        "|Y  DEICIDE IN VALENHOLM!  %s HAS SLAIN THE AVATAR OF %s!|n" % (killer.key.upper(), d["short"].upper()),
        "  The heavens shudder as mortal steel cuts down an immortal god!",
        "|R" + "=" * 68 + "|n",
    ])
    try:
        from evennia.server.sessionhandler import SESSIONS
        SESSIONS.announce_all(banner)
    except Exception:
        killer.msg(banner)

    try:
        from world import chronicle
        chronicle.record_deicide(killer.key, d["name"])
    except Exception:
        from evennia.utils import logger
        logger.log_trace()

    try:
        from world import achievements
        achievements.award(killer, "godslayer", foe=d["name"])
    except Exception:
        from evennia.utils import logger
        logger.log_trace()

    try:
        avatar.delete()
    except Exception:
        pass


def _expanded_profile(slug):
    try:
        from world.content_packs.pantheon_expanded import profile
        return profile(slug) or {}
    except Exception:
        return {}


def _expanded_descent(slug):
    try:
        from world.content_packs.pantheon_expanded import descent
        return descent(slug) or {}
    except Exception:
        return {}


def _jealous_scene(patron, secrets):
    try:
        from world.content_packs.pantheon_expanded import jealous_discovery_script
        return jealous_discovery_script(patron, secrets) or {}
    except Exception:
        return {}


def pantheon_text(char, detail_arg=""):
    if detail_arg:
        d = resolve_deity(detail_arg)
        if not d:
            return "No deity is named '%s'. Type 'pantheon' to see all gods." % detail_arg
        slug = d["slug"]
        rival = DEITIES.get(d["rival"], {}).get("short", "None")
        prof = _expanded_profile(slug)
        desc_ev = _expanded_descent(slug)
        out = [
            "|Y%s|n" % d["name"],
            "  Status       : %s (%d worshippers)" % (stability_label(slug), worshipper_count(slug)),
            "  Domain       : %s" % d["domain"],
            "  Dogma        : %s" % d["dogma"],
            "  Miracles     : %s" % d["boon"],
            "  Rival Deity  : %s" % rival,
            "  Lore         : %s" % d["desc"],
        ]
        if prof:
            if prof.get("holy_symbol"):
                out.append("  Holy Symbol  : %s" % prof["holy_symbol"])
            if prof.get("sacred_hour"):
                out.append("  Sacred Hour  : %s" % prof["sacred_hour"])
            if prof.get("temperament"):
                out.append("  Temperament  : %s" % prof["temperament"])
            ritual = prof.get("altar_ritual")
            if isinstance(ritual, dict) and ritual.get("name"):
                out.append("  Altar Ritual : %s" % ritual["name"])
            cathedral = prof.get("cathedral")
            if isinstance(cathedral, dict) and cathedral.get("name"):
                out.append("  Cathedral    : %s" % cathedral["name"])
        if desc_ev and desc_ev.get("event_title"):
            relic_name = ""
            gb = desc_ev.get("god_bane")
            if isinstance(gb, dict) and gb.get("relic"):
                relic_name = " (God-Bane Relic: %s)" % gb["relic"]
            out.append("  Descent Event: %s%s" % (desc_ev["event_title"], relic_name))
        out.append("  Your Devotion: %d" % devotion(char, slug))
        return "\n".join(out)

    bar = "=" * 72
    lines = [
        bar,
        " THE PANTHEON OF VALENHOLM (BELIEF IS POWER)".center(72),
        bar,
        "  Separate from the Sovereign Dungeon Master AI, the Gods feed on worship",
        "  and tithed silver. Major Gods are steady; starving Small Gods are wild.",
        "",
    ]
    for slug in DEITY_ORDER:
        d = DEITIES[slug]
        cnt = worshipper_count(slug)
        tag = "MAJOR" if cnt >= 10 else "SMALL"
        lines.append(
            "  %-10s [%-5s | %3d faithful]  %s"
            % (d["short"], tag, cnt, d["domain"])
        )
    lines.append("")
    pg = primary_god(char)
    if pg:
        lines.append("  Your Patron    : |Y%s|n (Devotion: %d)" % (DEITIES[pg]["name"], devotion(char, pg)))
    else:
        lines.append("  Your Patron    : None (type 'worship <god>' to choose a deity)")
    slist = secret_gods(char)
    if slist:
        sdesc = ", ".join("%s (%d)" % (DEITIES[s]["short"], devotion(char, s)) for s in slist)
        lines.append("  Secret Oaths   : |m%s|n (Jealous Discovery active!)" % sdesc)
    elif can_secret_multigod(char):
        lines.append("  Secret Oaths   : Eligible! Use 'worship <god> secret' to stack boons.")
    st = apostasy_status(char)
    if st:
        lines.append("  Apostasy Brand : |r%s|n (%s)" % (st["name"], st["desc"]))
    lines.append("")
    lines.append("  Commands: pantheon <god>, worship <god> [secret], pray, tithe <silver>, forsake, atone, godbane")
    lines.append(bar)
    return "\n".join(lines)
