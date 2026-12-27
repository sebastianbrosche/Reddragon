"""
The 7-Personality Dungeon Master for Reddragon.

Each reboot deterministically crowns one of seven distinct Dungeon Master
personalities from the reboot_id. Regular players are not told bluntly at login
who holds the throne; they discover it from the attitude of NEW ACHIEVEMENT!
banners, subtle world omens in chronicle, and the rumours on meta.

Builders may inspect the active persona on meta and test any persona live with:
  meta persona <name>
  meta persona auto
"""

import hashlib
import random

PERSONAS = {
    "butcher": {
        "slug": "butcher",
        "name": "The Butcher",
        "title": "Lord of the Cleaver",
        "mood_hint": "The Dungeon Master's mood feels... bloody, wet, and eager for carnage.",
        "omen": "The cobbles smell of copper before a single blade is drawn. Someone upstairs wants red on the flagstones.",
        "nudge_desc": "+5% critical hit damage and extra gore flavour",
        "ach_intro": "The Butcher wipes a cleaver on a stained apron and grins down at you.",
        "ach_signoffs": [
            "More blood next time. Do not make me ask twice.",
            "Messy. Raw. Acceptable. Keep swinging.",
            "The slaughterhouse ledger approves. Now go crack something bigger.",
        ],
    },
    "starseed": {
        "slug": "starseed",
        "name": "The Starseed",
        "title": "Channeler of Cosmic Alignment",
        "mood_hint": "The Dungeon Master's mood feels... barefoot, crystal-charged, and smelling of herbal tea.",
        "omen": "Quartz pebbles have arranged themselves into spirals along Cloud Road, and the stray dogs look like they are about to get their own talk-show giveaway.",
        "nudge_desc": "+10% healing power and street dogs bond in 2 feeds instead of 3",
        "ach_intro": "The Starseed aligns three quartz crystals, sips chamomile tea, and beams at your aura.",
        "ach_signoffs": [
            "You get a street dog! And you get a street dog! Put down the rusty sword and manifest abundance.",
            "Your chakra is vibrating at a gorgeous frequency, though the carnage is really lowering the room's vibe.",
            "Live your truth, hydrate, and stop hitting the sewer rats with blunt trauma.",
        ],
    },
    "bureaucrat": {
        "slug": "bureaucrat",
        "name": "The Bureaucrat",
        "title": "Chief Clerk of the Realm",
        "mood_hint": "The Dungeon Master's mood feels... pedantic, dry, and smelling of ink.",
        "omen": "Freshly stamped ordinances flutter from every lamppost, and every corpse left unlooted feels like an audit waiting to happen.",
        "nudge_desc": "+10% coin drops from slain foes",
        "ach_intro": "The Bureaucrat adjusts brass spectacles and stamps Form 44-B in triplicate.",
        "ach_signoffs": [
            "Logged, initialled, and filed under Minor Disturbances. Please tidy your corpses.",
            "Your compliance has been noted. Your inventory, however, remains a disgrace.",
            "A modest stipend has been authorised. Keep your receipts.",
        ],
    },
    "jester": {
        "slug": "jester",
        "name": "The Jester",
        "title": "Prince of Pratfalls",
        "mood_hint": "The Dungeon Master's mood feels... crooked, giggly, and deeply untrustworthy.",
        "omen": "Bells jingle in empty alleys with nobody in sight, and the dice rattle inside pockets all by themselves.",
        "nudge_desc": "+5% dodge chance and chaotic critical hit variance",
        "ach_intro": "The Jester tumbles out of nowhere with a handful of confetti and a wicked cackle.",
        "ach_signoffs": [
            "Oh, that was hilarious. Do something even dumber next!",
            "Ten out of ten for comedy, zero out of ten for dignity.",
            "The crowd loves a disaster, darling. Keep tripping upward.",
        ],
    },
    "astronomer": {
        "slug": "astronomer",
        "name": "The Astronomer",
        "title": "Watcher of Three Moons",
        "mood_hint": "The Dungeon Master's mood feels... distant, starlit, and hushed.",
        "omen": "Brass astrolabes tick in the towers of Illium, and the three moons seem to lean a fraction closer to the rooftops.",
        "nudge_desc": "+8% celestial spell power",
        "ach_intro": "The Astronomer turns a brass telescope down from the heavens and murmurs your name.",
        "ach_signoffs": [
            "The Silver Moon remembers. Look up before you strike.",
            "A small spark beneath cold stars, yet the charts foresaw it.",
            "Every orbit closes. Yours has barely begun.",
        ],
    },
    "warlord": {
        "slug": "warlord",
        "name": "The Warlord",
        "title": "Iron Taskmaster",
        "mood_hint": "The Dungeon Master's mood feels... stern, armoured, and contemptuous of cowards.",
        "omen": "Drums echo faintly from the outer wall, and weak prey suddenly feels beneath a true warrior's steel.",
        "nudge_desc": "+10% experience against monsters higher level than you",
        "ach_intro": "The Warlord slams a gauntleted fist against a war table and barks an order.",
        "ach_signoffs": [
            "Adequate. Now find something stronger than you and break it.",
            "Do not grow soft on gutter vermin. Punch upward or stay home.",
            "Steel proves itself against heavier steel. March.",
        ],
    },
    "gossip": {
        "slug": "gossip",
        "name": "The Gossip",
        "title": "Whisper of the Alleys",
        "mood_hint": "The Dungeon Master's mood feels... nosy, amused, and hungry for scandal.",
        "omen": "Shutters creak open a crack along Cloud Road, and half the city already seems to know what you did before you do it.",
        "nudge_desc": "+10% experience on your first kill of each new species this reboot",
        "ach_intro": "The Gossip leans over a windowsill, eyes bright with fresh scandal.",
        "ach_signoffs": [
            "Oh, wait until the tavern hears about this one.",
            "Everyone is talking about you now. Try not to bore them.",
            "Delicious. Go stir up a new corner of the city and give me more material.",
        ],
    },
}

PERSONA_ORDER = [
    "butcher",
    "starseed",
    "bureaucrat",
    "jester",
    "astronomer",
    "warlord",
    "gossip",
]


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


def rolled_slug(rid=None):
    rid = rid or _reboot_id()
    seed = int(hashlib.sha256(("dm:" + rid).encode("utf-8")).hexdigest()[:12], 16)
    return PERSONA_ORDER[seed % len(PERSONA_ORDER)]


def active_slug():
    override = _conf("reddragon_dm_persona_override", "") or ""
    if override in PERSONAS:
        return override
    return rolled_slug()


def active_persona():
    return PERSONAS[active_slug()]


def clear_override():
    _conf("reddragon_dm_persona_override", value="", set_=True)


def set_override(name):
    raw = (name or "").strip().lower()
    if raw in ("flower", "flower child", "hippie"):
        raw = "starseed"
    if raw in ("auto", "clear", "reset", "default"):
        clear_override()
        return active_persona(), False
    for slug in PERSONA_ORDER:
        p = PERSONAS[slug]
        if raw == slug or raw in p["name"].lower():
            _conf("reddragon_dm_persona_override", value=slug, set_=True)
            return p, True
    return None, False


def banner_flair(slug_seed=""):
    """Return (intro, signoff) from the active Dungeon Master persona."""
    p = active_persona()
    signoffs = p["ach_signoffs"]
    idx = sum(ord(c) for c in (slug_seed or p["slug"])) % len(signoffs)
    return p["ach_intro"], signoffs[idx]


# ------------------------------------------------------------ live nudges
def crit_damage_mult():
    slug = active_slug()
    if slug == "butcher":
        return 1.05
    if slug == "jester":
        return random.choice([0.92, 1.0, 1.12, 1.18])
    return 1.0


def heal_mult():
    return 1.10 if active_slug() == "starseed" else 1.0


def coin_mult():
    return 1.10 if active_slug() == "bureaucrat" else 1.0


def dodge_bonus():
    return 0.05 if active_slug() == "jester" else 0.0


def celestial_bonus():
    return 0.08 if active_slug() == "astronomer" else 0.0


def higher_level_xp_mult(char, target):
    if active_slug() != "warlord":
        return 1.0
    try:
        if int(target.db.level or 1) > int(char.db.level or 1):
            return 1.10
    except Exception:
        pass
    return 1.0


def new_species_xp_mult(char, target):
    if active_slug() != "gossip":
        return 1.0
    try:
        from world import achievements
        rid = _reboot_id()
        species = achievements.species_of(target)
        data = char.db.dm_gossip_species
        if not hasattr(data, "get") or data.get("reboot_id") != rid:
            data = {"reboot_id": rid, "species": []}
        seen = list(data.get("species") or [])
        if species in seen:
            return 1.0
        seen.append(species)
        char.db.dm_gossip_species = {"reboot_id": rid, "species": seen}
        return 1.10
    except Exception:
        return 1.0


def dog_bond_threshold():
    return 2 if active_slug() == "starseed" else 3
