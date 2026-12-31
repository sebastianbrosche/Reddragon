"""
The 7-Personality Dungeon Master and the Seven Sovereigns of the Ascendancy Games.

Between every reboot, the Seven Great Ones wage the Ascendancy Games. Six fall,
and the sole survivor claims the Sovereign Throne above Valenholm until the next
reboot (or until a raid party commits Regicide).

Regular players discover who holds the throne from NEW ACHIEVEMENT! banners,
rhyming omens in chronicle, NPC tavern loyalties, and the throne command.

Builders may inspect and override the active persona with:
  meta persona <name>
  meta persona auto
"""

import hashlib
import random

PERSONAS = {
    "butcher": {
        "slug": "butcher",
        "name": "King Aldric",
        "title": "Lord of the Cleaver",
        "monarch_title": "Sovereign King of Gore and the Red Ledger",
        "mood_hint": "The Dungeon Master's mood feels... bloody, wet, and eager for carnage.",
        "omen": "The cobbles smell of copper before a single blade is drawn. Someone upstairs wants red on the flagstones.",
        "nudge_desc": "+5% critical hit damage and extra gore flavour",
        "court_desc": (
            "King Aldric slouches across the Sovereign Throne in a stiff leather apron "
            "caked with dried rust, boots planted upon a footstool of butchered oak. "
            "Across his lap rests a two-metre iron cleaver notched like a saw, its edge "
            "still weeping dark marrow onto the marble steps. His crown is a hoop of "
            "hammered hooks that clink softly whenever he laughs, and the entire throne "
            "room reeks of brine, tallow, and wet copper."
        ),
        "battle_taunts": [
            "King Aldric drags his cleaver along the marble, throwing bright sparks. 'Step closer. I prefer fresh cuts.'",
            "King Aldric weighs your ribs with a squinting eye. 'Too stringy for roast, good enough for mince.'",
            "King Aldric licks a drop of crimson from his knuckle. 'Now that is the colour a throne room ought to wear!'",
        ],
        "death_verse": (
            "King Aldric's cleaver split upon the floor,",
            "His red ledger closed, and drank no more.",
        ),
        "backlash_slug": "blood_famine",
        "backlash_name": "The Blood Famine",
        "backlash_desc": (
            "With King Aldric slain, the realm starves for carnage. Blades thirst twice as "
            "fiercely and every kill charges your Blood Bar 50% faster, yet monsters strike "
            "with feral desperation."
        ),
        "backlash_announcement": (
            "The cleaver shatters! A hollow hunger sweeps across Valenholm as The Blood Famine "
            "takes hold, sharpening every blade and maddening every beast in the alleys."
        ),
        "ach_intro": "King Aldric wipes a cleaver on a stained apron and grins down at you.",
        "ach_signoffs": [
            "More blood next time. Do not make me ask twice.",
            "Messy. Raw. Acceptable. Keep swinging.",
            "The slaughterhouse ledger approves. Now go crack something bigger.",
        ],
    },
    "starseed": {
        "slug": "starseed",
        "name": "Queen Maren",
        "title": "Channeler of Cosmic Alignment",
        "monarch_title": "Sovereign Queen of Lavender, Quartz, and Stray Hounds",
        "mood_hint": "The Dungeon Master's mood feels... barefoot, crystal-charged, and smelling of herbal tea.",
        "omen": "Quartz pebbles have arranged themselves into spirals along Longship Row, and the stray dogs look like they are about to get their own talk-show giveaway.",
        "nudge_desc": "+10% healing power and street dogs bond in 2 feeds instead of 3",
        "court_desc": (
            "Queen Maren sits cross-legged atop a cushion of lavender velvet draped over "
            "the Sovereign Throne, barefoot and swathed in seven metres of unbleached linen. "
            "Amethyst clusters orbit her temples at a leisurely drift while a pack of "
            "pampered stray hounds dozes across the dais, each wearing a woven hemp collar. "
            "She sips lukewarm chamomile from a cracked clay mug and regards mortal violence "
            "with the serene condescension of someone who insists she was born in the Pleiades."
        ),
        "battle_taunts": [
            "Queen Maren tilts her head and chimes a tiny brass bowl. 'Your aura is honestly embarrassing right now.'",
            "Queen Maren sighs over her herbal tea. 'I am sending your violence right back to the universe, darling.'",
            "Queen Maren snaps her fingers and the stray hounds bare their teeth. 'Manifest some manners!'",
        ],
        "death_verse": (
            "Her quartz ring shattered in a lavender haze,",
            "And stray hounds howled beneath the broken rays.",
        ),
        "backlash_slug": "shattered_chakras",
        "backlash_name": "Shattered Chakras",
        "backlash_desc": (
            "With Queen Maren dethroned, cosmic harmony fractures across Valenholm. Stray "
            "hounds howl in wild packs and crystal static jolts every spellcaster."
        ),
        "backlash_announcement": (
            "A discordant chime rings from the Citadel! Queen Maren's crystals burst into "
            "glittering dust, plunging Valenholm into Shattered Chakras."
        ),
        "ach_intro": "Queen Maren aligns three quartz crystals, sips chamomile tea, and beams at your aura.",
        "ach_signoffs": [
            "You get a street dog! And you get a street dog! Put down the rusty sword and manifest abundance.",
            "Your chakra is vibrating at a gorgeous frequency, though the carnage is really lowering the room's vibe.",
            "Live your truth, hydrate, and stop hitting the sewer rats with blunt trauma.",
        ],
    },
    "bureaucrat": {
        "slug": "bureaucrat",
        "name": "President Halden",
        "title": "Chief Clerk of the Realm",
        "monarch_title": "Grand Vizier of Form, Seal, and Triplicate Order",
        "mood_hint": "The Dungeon Master's mood feels... pedantic, dry, and smelling of ink.",
        "omen": "Freshly stamped ordinances flutter from every lamppost, and every corpse left unlooted feels like an audit waiting to happen.",
        "nudge_desc": "+10% coin drops from slain foes",
        "court_desc": (
            "President Halden sits ramrod straight behind a three-metre mahogany desk bolted "
            "directly over the Sovereign Throne, spectacles perched halfway down a sharp nose. "
            "Towers of beige ledgers rise on either side like battlements, each tied with "
            "crimson ribbon and weighed down by brass inkwells. A heavy rubber seal hangs "
            "from his golden chain of office, and his quill scratches without pause as he "
            "tallies every unpaid tax, untidy satchel, and unpermitted sword-swing in Valenholm."
        ),
        "battle_taunts": [
            "President Halden peers over his spectacles. 'Did you file Form 19-C for lethal assault? I thought not.'",
            "President Halden stamps a parchment with deafening force. 'That swing incurs a forty-silver surcharge.'",
            "President Halden tuts at your posture. 'Disorderly conduct, unlicensed blade, and atrocious footwork.'",
        ],
        "death_verse": (
            "The Grand Vizier fell among his ink and seals,",
            "And order broke beneath chaotic heels.",
        ),
        "backlash_slug": "absolute_chaos",
        "backlash_name": "Absolute Chaos",
        "backlash_desc": (
            "With President Halden dead, every ordinance in Valenholm collapses overnight. "
            "Merchants panic and swing prices wildly, guards abandon their ledgers, and "
            "chaotic critical hits surge across the realm."
        ),
        "backlash_announcement": (
            "Ledgers rain like snow from the Citadel windows! With President Halden slain, "
            "Valenholm devolves into Absolute Chaos: shop prices swing wildly and lawless "
            "critical strikes erupt in every alley."
        ),
        "ach_intro": "The Sovereign Chancery seals the dispatch.",
        "ach_signoffs": [
            "Logged, initialled, and filed under Minor Disturbances. Please tidy your corpses.",
            "Your compliance has been noted. Your inventory, however, remains a disgrace.",
            "A modest stipend has been authorised. Keep your receipts.",
        ],
    },
    "jester": {
        "slug": "jester",
        "name": "Lord Torin",
        "title": "Prince of Pratfalls",
        "monarch_title": "Sovereign Monarch of Palindromes and Crooked Rules",
        "mood_hint": "The Dungeon Master's mood feels... crooked, giggly, and deeply untrustworthy.",
        "omen": "Bells jingle in empty alleys with nobody in sight, and the dice rattle inside pockets all by themselves.",
        "nudge_desc": "+5% dodge chance and chaotic critical hit variance",
        "court_desc": (
            "Lord Torin hangs upside down from the canopy of the Sovereign Throne, booted "
            "heels hooked over the gilded finials while motley sleeves trail nearly to the "
            "floor. Three weighted brass dice orbit his gloved fingertips and a silver crown "
            "worn sideways carries tiny bells that chime in perfect palindromic rhythm. "
            "His grin is painted two centimetres wider than a human mouth has any right to be."
        ),
        "battle_taunts": [
            "Lord Torin cackles and flips mid-air. 'Madam, in Eden, I am Adam! Now catch this!'",
            "Lord Torin tosses a handful of painted confetti that stings like iron filings.",
            "Lord Torin points at your boots. 'A Toyota! Racecar! Wait, why are you bleeding?'",
        ],
        "death_verse": (
            "The motley bells fell silent on the stair,",
            "And half a punchline froze upon the air.",
        ),
        "backlash_slug": "solemn_silence",
        "backlash_name": "The Solemn Silence",
        "backlash_desc": (
            "With Lord Torin gone, mirth drains from Valenholm. Every jest falls flat, "
            "crooked luck stiffens into grim certainty, and every blow lands harder and heavier."
        ),
        "backlash_announcement": (
            "Every bell in the Citadel cracks at once. Lord Torin is dead, and The Solemn "
            "Silence settles over Valenholm like damp wool."
        ),
        "ach_intro": "Lord Torin tumbles out of nowhere with a handful of confetti and a wicked cackle.",
        "ach_signoffs": [
            "Oh, that was hilarious. Do something even dumber next!",
            "Ten out of ten for comedy, zero out of ten for dignity.",
            "The crowd loves a disaster, darling. Keep tripping upward.",
        ],
    },
    "astronomer": {
        "slug": "astronomer",
        "name": "Emperor Vorik",
        "title": "Watcher of Three Moons",
        "monarch_title": "Sovereign Queen of the Silver Orbits and Celestial Silence",
        "mood_hint": "The Dungeon Master's mood feels... distant, starlit, and hushed.",
        "omen": "Brass astrolabes tick in the towers of Valenholm, and the three moons seem to lean a fraction closer to the rooftops.",
        "nudge_desc": "+8% celestial spell power",
        "court_desc": (
            "Emperor Vorik sits motionless beneath a vaulted oculus open to the cold sky, "
            "wrapped in velvet indigo stitched with silver ephemerides. Three clockwork "
            "orreries turn around the Sovereign Throne without a sound, mirroring the red, "
            "silver, and pale blue moons above Valenholm. Her eyes reflect starlight rather "
            "than torchlight, and she speaks as though your whole life were a brief footnote "
            "between two eclipses."
        ),
        "battle_taunts": [
            "Emperor Vorik adjusts a brass lens. 'Your trajectory terminates four centimetres left of glory.'",
            "Emperor Vorik lifts one gloved hand and starlight bends through the dome.",
            "Emperor Vorik murmurs coldly. 'Three moons witness your hubris, little spark.'",
        ],
        "death_verse": (
            "Her brass astrolabe stopped at a broken hour,",
            "And three cold moons withdrew their silver power.",
        ),
        "backlash_slug": "lunar_eclipse",
        "backlash_name": "The Triple Eclipse",
        "backlash_desc": (
            "With Emperor Vorik slain, the three moons lock into a dark syzygy. Arcane "
            "currents surge unpredictably and shadows lengthen across every street."
        ),
        "backlash_announcement": (
            "The sky above Valenholm dims as all three moons slide into alignment! The Triple "
            "Eclipse begins, flooding every alley with volatile starlight."
        ),
        "ach_intro": "Emperor Vorik turns a brass telescope down from the heavens and murmurs your name.",
        "ach_signoffs": [
            "The Silver Moon remembers. Look up before you strike.",
            "A small spark beneath cold stars, yet the charts foresaw it.",
            "Every orbit closes. Yours has barely begun.",
        ],
    },
    "warlord": {
        "slug": "warlord",
        "name": "Dictator Kael",
        "title": "Iron Taskmaster",
        "monarch_title": "Sovereign King of Might, Conquest, and Iron Discipline",
        "mood_hint": "The Dungeon Master's mood feels... stern, armoured, and contemptuous of cowards.",
        "omen": "Drums echo faintly from the outer wall, and weak prey suddenly feels beneath a true warrior's steel.",
        "nudge_desc": "+10% experience against monsters higher level than you",
        "court_desc": (
            "Dictator Kael occupies the Sovereign Throne in full blackened plate weighing "
            "forty kilograms, gauntleted fists resting upon the pommel of a notched "
            "greatsword planted upright between his greaves. Captured guild banners hang "
            "in ragged rows behind the dais, and iron braziers burn with acrid pitch. "
            "His scarred jaw never softens; he rules Valenholm by the simple creed that the "
            "strong take the high road and the weak keep their heads down in the gutters."
        ),
        "battle_taunts": [
            "Dictator Kael rises two full metres in blackened steel. 'At last, someone who dares punch upward!'",
            "Dictator Kael bangs his gauntlet against his breastplate. 'Citadel Guard, hold the line!'",
            "Dictator Kael sneers through his visor. 'Is that a sword-arm or a soup-ladle?'",
        ],
        "death_verse": (
            "The Iron King crashed down upon his shield,",
            "And every gutter rebel claimed the field.",
        ),
        "backlash_slug": "uprising_of_the_suppressed",
        "backlash_name": "Uprising of the Suppressed",
        "backlash_desc": (
            "With Dictator Kael broken, the underclass he crushed rises up overnight! "
            "Gutter rats, stray beasts, and alley rebels surge in power and boldness, "
            "rewarding extra XP to anyone brave enough to hold the streets."
        ),
        "backlash_announcement": (
            "Iron drums fall silent, and a roar rises from the slums! With Dictator Kael "
            "slain, the Uprising of the Suppressed erupts across Valenholm as every downtrodden "
            "beast and street rebel surges in fury."
        ),
        "ach_intro": "Dictator Kael slams a gauntleted fist against a war table and barks an order.",
        "ach_signoffs": [
            "Adequate. Now find something stronger than you and break it.",
            "Do not grow soft on gutter vermin. Punch upward or stay home.",
            "Steel proves itself against heavier steel. March.",
        ],
    },
    "gossip": {
        "slug": "gossip",
        "name": "Countess Vespera",
        "title": "Whisper of the Alleys",
        "monarch_title": "Sovereign Queen of Whispers, Rumour, and Velvet Scandal",
        "mood_hint": "The Dungeon Master's mood feels... nosy, amused, and hungry for scandal.",
        "omen": "Shutters creak open a crack along Longship Row, and half the city already seems to know what you did before you do it.",
        "nudge_desc": "+10% experience on your first kill of each new species",
        "court_desc": (
            "Countess Vespera reclines on silk bolsters across the Sovereign Throne, snapping a "
            "lacquered fan painted with the floor-plan of every tavern bedroom in Valenholm. "
            "Silver speaking-tubes snake down from the ceiling beside her ear, carrying "
            "faint murmurs from the market, the cathedral, and the guild halls. Her eyes "
            "glitter with wicked delight; she knows which knight cheated his tailor and "
            "which priest pockets the bronze tithes."
        ),
        "battle_taunts": [
            "Countess Vespera fans herself languidly. 'Oh, everyone already heard how badly you rolled your stats.'",
            "Countess Vespera leans forward with a poisonous smile. 'Wait until I tell the Guild Master about that gap in your guard!'",
            "Countess Vespera laughs behind her sleeve. 'Darling, your reputation is bleeding faster than you are.'",
        ],
        "death_verse": (
            "TQueen of Whispers choked on her last tale,",
            "And every secret spilled beyond the pale.",
        ),
        "backlash_slug": "great_exposure",
        "backlash_name": "The Great Exposure",
        "backlash_desc": (
            "With Countess Vespera silenced, her sealed whisper-tubes burst open across Valenholm. "
            "Every hidden flaw is exposed, raising critical hit chances across the city."
        ),
        "backlash_announcement": (
            "A thousand sealed letters flutter down from the Citadel spire! Countess Vespera is "
            "slain, and The Great Exposure lays bare every weak spot in Valenholm."
        ),
        "ach_intro": "Countess Vespera leans over a windowsill, eyes bright with fresh scandal.",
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
    mult = 1.0
    if slug == "butcher":
        mult *= 1.05
    elif slug == "jester":
        mult *= random.choice([0.92, 1.0, 1.12, 1.18])
    try:
        from world import throne
        bl = throne.active_backlash()
        if bl == "absolute_chaos":
            mult *= random.choice([0.85, 1.15, 1.35])
        elif bl == "solemn_silence":
            mult *= 1.15
    except Exception:
        pass
    return mult


def crit_chance_bonus():
    try:
        from world import throne
        bl = throne.active_backlash()
        if bl in ("absolute_chaos", "great_exposure"):
            return 0.08
    except Exception:
        pass
    return 0.0


def heal_mult():
    return 1.10 if active_slug() == "starseed" else 1.0


def coin_mult():
    return 1.10 if active_slug() == "bureaucrat" else 1.0


def dodge_bonus():
    try:
        from world import throne
        if throne.active_backlash() == "solemn_silence":
            return 0.0
    except Exception:
        pass
    return 0.05 if active_slug() == "jester" else 0.0


def celestial_bonus():
    bonus = 0.08 if active_slug() == "astronomer" else 0.0
    try:
        from world import throne
        if throne.active_backlash() == "lunar_eclipse":
            bonus += 0.12
    except Exception:
        pass
    return bonus


def higher_level_xp_mult(char, target):
    mult = 1.0
    if active_slug() == "warlord":
        try:
            if int(target.db.level or 1) > int(char.db.level or 1):
                mult *= 1.10
        except Exception:
            pass
    try:
        from world import throne
        if throne.active_backlash() == "uprising_of_the_suppressed":
            mult *= 1.15
    except Exception:
        pass
    return mult


def new_species_xp_mult(char, target):
    if active_slug() != "gossip":
        return 1.0
    try:
        from world import achievements, reboot_meta
        species = achievements.first_kill_species(target)
        decision = char.ndb.first_kill_decision
        char.ndb.first_kill_decision = None
        if decision and decision[0] == getattr(target, "pk", None) and decision[1] == species:
            return 1.10 if decision[2] else 1.0
        seen = reboot_meta.persistent_first_kill_species(char)
        if achievements.first_kill_seen(species, seen):
            return 1.0
        seen.append(species)
        char.db.first_kill_species = list(seen)
        return 1.10
    except Exception:
        return 1.0


def dog_bond_threshold():
    return 2 if active_slug() == "starseed" else 3
