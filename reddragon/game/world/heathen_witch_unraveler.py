"""
HOLM Heathen branches: Witch (Coven of Mind) and Unraveler (Inquisitor of Dusk).

Sebastian, 31 Dec 2026. Built from the Islands of Myth research in
/workspace/holm_research/iom_guilds/necromancer.md (Psychics and Unraveller
sections) and the listed skill order in skill_order.md.

Witch (Coven of Mind):
  charge broom banks spell points in the broom out of combat (at most half a
  pool). A charged broom powers Wrath of the covenant, Nerves of fire, a stun
  wave and broom healing. The cauldron brews thrown potions that work inside
  locked rooms. Hexes (Evil eye and the nightmares) weaken a foe without
  stacking.

Unraveler (Inquisitor of Dusk), HOLM's psionic branch:
  direct mental damage (Pierce thought, Mind lash, Shock, Cytokinesis,
  Mind shout) and debuffs (Memory lapse, Power leak, Hypnotic gaze). Blood
  and souls are collected from corpses and offered to one dark patron.
  Blood is kept in a vessel that the later Bloodmancer can read
  (char.db.unraveler_blood).

Unlock order follows the Islands of Myth listed order. Existing abilities
never move to a later guild level, so existing characters keep everything.

Evennia native: potion effects and cooldowns use contrib.rpg.buffs and
contrib.game_systems.cooldowns. Stun and paralyze go through
world.combat_control so the anti perma stun rules apply.

No em dashes or en dashes.
"""

import random
import time

from evennia.contrib.rpg.buffs import BaseBuff

WITCH_GUILD = "Coven of Mind"
UNRAVELER_GUILD = "Inquisitor of Dusk"
HEATHEN_GUILD = "Heathen"

WITCH_NAMES = {"coven of mind", "witch", "psychics", "psychic", "coven", "warlock", "hearth witch"}
UNRAVELER_NAMES = {"inquisitor of dusk", "unraveler", "unraveller", "inquisitor", "dusk", "dark cleric"}

PATRONS = {
    "mordulak": {
        "name": "Mordulak",
        "holm": "the Iron Patron",
        "gift": "blood",
        "line": "Mordulak accepts blood and nothing else. He is not sentimental about it.",
    },
    "shirija": {
        "name": "Shirija",
        "holm": "the Ash Patron",
        "gift": "souls",
        "line": "Shirija counts souls the way other gods count prayers.",
    },
    "lloth": {
        "name": "Lloth",
        "holm": "the Shadow Patron",
        "gift": "souls",
        "line": "Lloth listens from somewhere with too many legs.",
    },
    "talakh": {
        "name": "Talakh",
        "holm": "the Ruin Patron",
        "gift": "blood",
        "line": "Talakh prefers offerings that fought back.",
    },
}

VESSEL_CAP = 100
SOUL_CAP = 20
BROOM_BANK_FRACTION = 0.5
POTION_CAP = 6

# ------------------------------------------------------------------ prose pools
BROOM_CHARGE_LINES = (
    "You mutter the old coven words and the broom drinks them in.",
    "The bristles stiffen. Somewhere a cat decides to be elsewhere.",
    "Power settles into the broom like rain into old wood.",
    "The broom hums a note only witches and unhappy dogs can hear.",
    "You charge the broom. It accepts, with the grace of a tax collector.",
    "A thin silver thread runs from your palm into the handle.",
    "The broom grows heavier with borrowed thought.",
    "You whisper. The broom, being a broom, does not whisper back.",
    "Sparks crawl along the straw and decide to stay.",
    "The handle warms. Your spell points, notably, do not.",
    "Old covenant magic folds itself into the birch.",
    "The broom crackles once, politely, and waits.",
    "You feed the broom. It has never once said thank you.",
    "A smell of ozone and hearth smoke rises from the bristles.",
    "The broom remembers every witch who held it, and judges you mildly.",
    "Light gathers at the tip and sinks into the wood.",
    "You press your will into the broom until the grain darkens.",
    "The broom is now slightly more dangerous than a broom.",
    "Charge settles in. The floor remains, regrettably, unswept.",
    "The coven's old bargain holds: your power, the broom's patience.",
    "A low crackle runs up the handle and stops at your fingers.",
    "The broom stores the charge the way a miser stores coins.",
)

MENTAL_LINES = (
    "Your thought arrives in its head without knocking.",
    "You press a single sharp idea through its skull.",
    "Its mind flinches before its body understands why.",
    "You find the loose thread in its thinking and pull.",
    "A cold pressure blooms behind its eyes.",
    "You speak no word. Its thoughts hear you anyway.",
    "The inside of its head becomes briefly uninhabitable.",
    "You fold its attention in half and crease it hard.",
    "Something behind its eyes gives way with a small sound.",
    "Your will lands like a stone dropped down a well.",
    "It forgets, for a moment, which way is up.",
    "You knock on the door of its mind and then kick it in.",
    "Its thoughts scatter like startled birds.",
    "A thin spike of intent slides between its memories.",
    "You let it feel exactly how little you think of it.",
    "Its skull stays whole. The contents are less fortunate.",
    "You hand it a thought it cannot put down.",
    "The air between you does nothing. The damage is elsewhere.",
    "It stares at you as if you had said something rude. You had.",
    "Your mind closes around its mind and squeezes.",
    "A silent blow lands where no armor was ever fitted.",
    "It reels from an injury nobody watching can see.",
)

HEX_LINES = (
    "You fix it with the Evil eye. It feels seen, and not kindly.",
    "Your gaze settles on it like frost on a window.",
    "It meets your eye and immediately regrets the introduction.",
    "The hex takes hold with the patience of old grudges.",
    "You blink once, slowly. It wishes you had not.",
    "A small misfortune is filed under its name.",
    "Your stare leaves a mark no mirror will show.",
    "It feels its luck quietly pack its bags.",
    "The Evil eye does not shout. It does not need to.",
    "You look at it the way a ledger looks at a debt.",
    "Something in its stance loosens, as if a strap were cut.",
    "The hex is subtle, which is how hexes prefer it.",
    "It shivers, though the room has not changed.",
    "Your eye finds the crack in its confidence and widens it.",
    "A witch's regard is a poor thing to carry into a fight.",
    "It tries to look away. The hex does not.",
    "You curse nothing aloud. That is the unsettling part.",
    "The old covenant watches through you for a moment.",
    "Its next few moves will be slightly worse than planned.",
    "You give it the look your grandmother warned you about.",
    "Bad luck arrives, takes off its coat, and sits down.",
)

BLOOD_LINES = (
    "You draw the blood carefully. Waste is for amateurs.",
    "The vessel accepts the offering with a dull red gleam.",
    "Blood runs into the vessel and settles without a ripple.",
    "Your patron will notice. Your patron always notices.",
    "You collect what the corpse no longer needs.",
    "The dagger does its small work and the vessel fills.",
    "A dark tithe, gathered one corpse at a time.",
    "The blood is warm. The vessel is not.",
    "You offer nothing yet. You are only saving up.",
    "The corpse gives up its blood without complaint.",
    "Red threads climb the inside of the vessel.",
    "You stopper the vessel. It smells of iron and old stone.",
    "Another measure for the patron's ledger.",
    "The blood remembers the fight. It will be useful later.",
    "You work neatly. The patron prefers neat.",
    "A slow drip becomes a respectable pool.",
    "The vessel grows heavier by exactly one death.",
    "You thank nobody. Heathens do not thank gods, they bill them.",
    "The blood settles. Somewhere, a patron makes a note.",
    "You wipe the dagger on the grass and move on.",
    "The vessel hums faintly, pleased in its small way.",
)

SOUL_LINES = (
    "A pale wisp lifts from the corpse and drifts to your hand.",
    "You catch the soul before it remembers to leave.",
    "The soul resists briefly, then gives up out of habit.",
    "Something cold and thin settles into your keeping.",
    "You fold the soul away like a letter you may answer later.",
    "The corpse looks lighter. It is not.",
    "A whisper with no mouth follows you now.",
    "The soul is quiet. Most of them are, at first.",
    "You gather it gently. Gentleness is not kindness here.",
    "One more soul for the patron's shelf.",
    "It flickers once, like a candle deciding.",
    "The air chills where the soul used to be.",
    "You close your fist. The wisp does not escape.",
    "The dead have little use for souls. You do.",
    "A faint sigh, then silence, then your count goes up.",
    "The soul smells faintly of rain on stone.",
    "You tuck it beside the others. They do not mingle.",
    "Death left it behind. You picked it up.",
    "The wisp circles your wrist and stays.",
    "Your patron appreciates a tidy collection.",
    "Another small light goes out and into your keeping.",
)

BREW_LINES = (
    "The cauldron bubbles in a color no kitchen should allow.",
    "You stir three times widdershins and once for luck.",
    "The mixture thickens and begins to mutter.",
    "Steam rises in the shape of something best ignored.",
    "The cauldron accepts your work with a satisfied glorp.",
    "You bottle the brew before it changes its mind.",
    "It smells of pepper, lightning and regret.",
    "The potion settles, which is more than most potions do.",
    "A thin skin forms on top and pops politely.",
    "You cork the flask. It ticks once.",
    "The brew is ready. The cauldron looks smug.",
    "Bubbles rise, burst, and leave a smell of copper.",
    "You ladle the mixture into a flask with care.",
    "The cauldron burps. You choose to take it as approval.",
    "Something in the pot blinks. You put the lid on.",
    "The potion glows faintly, like a bad idea at dusk.",
    "You finish the brew and wipe your hands on your robe.",
    "The mixture swirls against the direction you stirred.",
    "A good brew, by the modest standards of cauldrons.",
    "The flask is warm and faintly impatient.",
    "You set the potion aside. It waits to be thrown.",
)


def pick(pool, rng=None):
    return (rng or random).choice(pool)


# ------------------------------------------------------------------ membership
def _guild_names(char):
    names = set()
    try:
        from world import guild_menu as GM

        for g in GM.main_guilds_of(char):
            names.add(str(g).strip().lower())
    except Exception:
        pass
    try:
        cls = getattr(char.db, "char_class", None)
        if cls:
            names.add(str(cls).strip().lower())
    except Exception:
        pass
    return names


def branch_level(char, guild):
    try:
        from world import guild_menu as GM

        return int(GM.guild_level_of(char, guild) or 0)
    except Exception:
        return 0


def is_witch(char):
    return bool(_guild_names(char) & WITCH_NAMES)


def is_unraveler(char):
    return bool(_guild_names(char) & UNRAVELER_NAMES)


def is_heathen(char):
    return HEATHEN_GUILD.lower() in _guild_names(char)


def knows(char, ability):
    """True if the ability is unlocked for this character (guild level or legacy)."""
    try:
        from world import prestige

        if prestige.knows(char, ability):
            return True
    except Exception:
        pass
    # Branch members whose active class is another guild: check branch level.
    try:
        from world import guild_menu as GM

        for guild in (WITCH_GUILD, UNRAVELER_GUILD):
            if GM.member_of(char, guild):
                lvl = GM.unlock_level(guild, ability)
                if lvl is not None and lvl <= GM.guild_level_of(char, guild):
                    return True
    except Exception:
        pass
    return False


def mastery(char, ability):
    try:
        from world import prestige

        return int(prestige.mastery(char, ability))
    except Exception:
        return 0


def race_note(char):
    """Show the Heathen race bars that apply to this character, if any."""
    try:
        from world import guild_lineup as GL

        out = []
        for guild in (HEATHEN_GUILD, WITCH_GUILD, UNRAVELER_GUILD):
            bar = GL.race_bar(char, guild)
            if bar:
                out.append(bar)
        return out
    except Exception:
        return []


# ------------------------------------------------------------------ helpers
def _sp(char):
    from world import spells

    spells.ensure_sp(char)
    return int(char.db.sp or 0)


def _spend_sp(char, amount):
    char.db.sp = max(0, int(char.db.sp or 0) - int(amount))


def _level(char):
    return max(1, int(getattr(char.db, "level", 1) or 1))


def _monsters(char):
    from world import combat

    if not char.location:
        return []
    return [o for o in char.location.contents if combat.is_monster(o) and int(o.db.hp or 0) > 0]


def find_monster(char, text):
    pool = _monsters(char)
    text = (text or "").strip()
    if text.lower().startswith(("at ", "on ")):
        text = text.split(None, 1)[1]
    if text:
        try:
            from commands.targeting import resolve

            obj, err, _q = resolve(char, text, pool)
            if obj is not None:
                return obj, None
        except Exception:
            pass
        low = text.lower()
        for m in pool:
            if low in (m.key or "").lower() or low in str(getattr(m.db, "short_name", "") or "").lower():
                return m, None
        return None, "You see no %s here." % text
    cur = char.ndb.combat_target
    if cur is not None and cur in pool:
        return cur, None
    if len(pool) == 1:
        return pool[0], None
    if not pool:
        return None, "There is no monster here."
    return None, "Which monster? Several are here."


def _name(obj):
    try:
        return obj.tier_name()
    except Exception:
        return obj.key


def _engage(char, target):
    try:
        from world import combat

        if char.ndb.combat_target is None:
            combat.start_combat(char, target)
    except Exception:
        try:
            char.ndb.combat_target = target
        except Exception:
            pass


WITCH_OFFENSIVE = frozenset((
    "broom wave", "mind lance", "synaptic jolt", "psychic fury", "cytokinesis",
    "psychic wave", "evil eye", "wrath of the covenant", "nerves of fire",
    "nightmare of medusa", "nightmare of hemophilia", "nightmare of lucifer",
    "nightmare of vertigo", "nightmare of oedipus", "recurring nightmare",
))


def is_witch_offense(label):
    label = str(label or "").lower()
    return label in WITCH_OFFENSIVE or label in POTION_BY_NAME


def deal(char, target, amount, label):
    """Apply damage through the spell damage path (resist, adaptation, death)."""
    from world import spells

    _engage(char, target)
    amount = max(1, int(amount))
    if getattr(char.db, "necro_minions", None) and is_witch_offense(label):
        from world import necromancer, necro_upkeep

        # Witch attacks carry the same concentration cost as other personal spells.
        if necromancer.is_necromancer(char):
            amount = max(1, int(round(
                amount * necromancer.spell_power_mult(char) * (1.0 + necro_upkeep.witch_bonus(char)))))
    return spells._hit(char, target, amount, label)


def caster_power(char, ability, base):
    """Caster damage: base scaled by level and mastery, casters hit hard."""
    lvl = _level(char)
    m = mastery(char, ability) / 100.0
    val = base * (1.0 + 0.22 * (lvl - 1)) * (1.0 + 0.5 * m)
    return max(1, int(round(val * random.uniform(0.9, 1.1))))


def _room(char, text):
    if char.location:
        char.location.msg_contents(text, exclude=[char])


# ------------------------------------------------------------------ unlock order
# Each entry: (ability, guild level). Order is the Islands of Myth listed order.
# Psychics (alpha) mapped over Coven guild levels 1 to 10, Witch and Cauldron
# mapped over 11 to 20.
WITCH_PLAN = [
    ("spellcraft", 1),
    ("arcane light", 1),          # Psychics 1: Light
    ("darkness", 1),              # Psychics 1: Darkness
    ("mind lance", 1),            # existing starter attack, kept at 1
    ("magic dart", 2),            # Psychics 2
    ("clairvoyance", 2),          # existing, kept at 2
    ("ceremony", 3),              # Psychics 3
    ("mind sponge", 3),           # Psychics 4 (existing 8)
    ("synaptic jolt", 4),         # existing, kept at 4
    ("essence eye", 4),           # Psychics 5
    ("spectral push", 4),         # Psychics 6
    ("aetheric shield", 5),       # existing, kept at 5
    ("magical economy", 5),       # Psychics 8
    ("honor of the gods", 5),     # Psychics 9
    ("augment", 6),               # existing, kept at 6
    ("magic blast", 6),           # Psychics 10 (existing 11)
    ("psychic fury", 6),          # Psychics 11
    ("dream of titans", 7),       # existing, kept at 7
    ("transfer object", 7),       # Psychics 13
    ("psychic container", 7),     # Psychics 13
    ("meditate", 8),              # Psychics 14
    ("determine effectiveness", 8),
    ("casting", 8),
    ("identify", 8),              # Psychics 15
    ("floating disc", 9),         # Psychics 16
    ("cytokinesis", 9),           # existing, kept at 9
    ("psychic transfer", 9),      # Psychics 17
    ("distant sell", 9),          # Psychics 20
    ("diffuse magic", 10),        # existing, kept at 10
    ("evil eye", 11),             # Witch 1
    ("charge broom", 12),         # Witch 3
    ("wrath of the covenant", 13),  # Witch 5
    ("quick chant", 13),          # Witch 5 (existing 12)
    ("nerves of fire", 14),       # Witch 7
    ("lore of the elders", 14),   # Witch 8
    ("recall to covenant", 15),   # Witch 9
    ("remove curse", 15),         # Witch 10
    ("high energy focus", 15),    # Witch 10
    ("summon cauldron", 16),      # Cauldron 1
    ("fill cauldron", 16),        # Cauldron 1
    ("stir mixture of tremors", 17),  # Cauldron 3
    ("stir explosive mixture", 18),   # Cauldron 4
    ("brewing lore", 18),         # Cauldron 4
    ("stir poisonous mixture", 19),   # Cauldron 6
    ("stir magical mixture", 19),     # Cauldron 8
    ("stir corrosive mixture", 20),   # Cauldron 9
]

# Unraveler: psionic Psychics order first (direct mental damage and debuffs),
# then the Unraveller blood and soul order, then the patron servants.
UNRAVELER_PLAN = [
    ("mace mastery", 1),
    ("sanctify", 1),
    ("dusk brand", 1),
    ("pierce thought", 1),        # Psionists 1
    ("mental tide", 1),           # Psionists 1
    ("mind orbit", 1),            # Psionists 1
    ("soul flay", 2),
    ("mind lash", 2),             # Mystics 2
    ("arrow of light", 3),
    ("memory lapse", 3),          # Psionists 3
    ("harm body", 4),
    ("shock", 4),                 # Psionists 4
    ("blood tithe", 5),
    ("power leak", 5),            # Psionists 6
    ("hypnotic gaze", 5),         # Psionists 6
    ("scourge of dusk", 6),
    ("arc impulse", 6),           # Psionists 7
    ("anathema", 7),
    ("cytokinesis", 7),           # Psionists 9
    ("blood oath", 8),
    ("mind shout", 8),            # Psionists 10
    ("hand of balance", 9),       # Unraveller 2
    ("know alignment", 9),        # Unraveller 2
    ("nightmare of medusa", 9),   # Watchers 1
    ("iron penance", 10),
    ("cause light wounds", 10),   # Unraveller 4
    ("nightmare of hemophilia", 10),  # Watchers 4
    ("mana drain", 11),
    ("armor of scorn", 11),       # Unraveller 10
    ("nightmare of vertigo", 11),     # Watchers 5
    ("quick chant", 12),
    ("burning aura", 12),         # Unraveller 15
    ("nightmare of lucifer", 12),     # Watchers 6
    ("censure", 13),
    ("scar", 13),                 # Unraveller 17
    ("nightmare of oedipus", 13),     # Watchers 7
    ("shroud of penance", 14),
    ("darkflame", 14),            # Unraveller 20
    ("recurring nightmare", 14),      # Watchers 9
    ("dusk tempest", 15),
    ("summon ritual dagger", 15),     # Sacrificer 1
    ("crimson sentence", 16),
    ("summon vessel", 16),        # Sacrificer 2
    ("offer blood", 16),          # Sacrificer 2
    ("inquisition wave", 17),
    ("dark ritual", 17),          # Sacrificer 4
    ("life drain", 17),           # Sacrificer 5
    ("dark absolution", 18),
    ("blood brotherhood", 18),    # Sacrificer 7
    ("blood healing", 18),        # Sacrificer 8
    ("unravelling verdict", 19),
    ("energy drain", 19),         # Sacrificer 9
    ("bloodletting", 19),         # Sacrificer 10
    ("eclipse of judgment", 20),
    ("imprison soul", 20),        # Servant of Shirija 3
    ("soul drain", 20),           # Servant of Shirija 4
]

# Existing unlock levels before this change (guild_kit_expansion plans).
OLD_LEVELS = {
    WITCH_GUILD: {
        "spellcraft": 1, "arcane light": 1, "mind lance": 1, "clairvoyance": 2, "magic dart": 3,
        "synaptic jolt": 4, "aetheric shield": 5, "augment": 6, "dream of titans": 7, "mind sponge": 8,
        "cytokinesis": 9, "diffuse magic": 10, "magic blast": 11, "quick chant": 12, "dream of anticipation": 13,
        "mind shatter": 14, "psychic wave": 15, "dream of delaeus": 16, "ethereal siphon": 17,
        "psionic storm": 18, "astral focus": 19, "mental collapse": 20,
    },
    UNRAVELER_GUILD: {
        "mace mastery": 1, "sanctify": 1, "dusk brand": 1, "soul flay": 2, "arrow of light": 3,
        "harm body": 4, "blood tithe": 5, "scourge of dusk": 6, "anathema": 7, "blood oath": 8,
        "hand of balance": 9, "iron penance": 10, "mana drain": 11, "quick chant": 12, "censure": 13,
        "shroud of penance": 14, "dusk tempest": 15, "crimson sentence": 16, "inquisition wave": 17,
        "dark absolution": 18, "unravelling verdict": 19, "eclipse of judgment": 20,
    },
}


def ordered_plan(guild):
    """[(ability, level)] in IoM order, never later than the old unlock level."""
    if guild == "Ossuary":
        from world import necro_subbranches as _ns
        return _ns.ordered_ossuary_plan()
    plan = WITCH_PLAN if guild == WITCH_GUILD else UNRAVELER_PLAN if guild == UNRAVELER_GUILD else None
    if plan is None:
        return None
    from world import heathen_sweep as _hs
    extra = _hs.COVEN_SWEEP_PLAN if guild == WITCH_GUILD else _hs.UNRAVELER_SWEEP_PLAN
    old = OLD_LEVELS[guild]
    out = []
    seen = set()
    for ab, lvl in list(plan) + list(extra):
        if ab in seen:
            continue
        seen.add(ab)
        if ab in old:
            lvl = min(lvl, old[ab])
        out.append((ab, int(lvl)))
    for ab, lvl in old.items():
        if ab not in seen:
            out.append((ab, int(lvl)))
            seen.add(ab)
    order = {ab: i for i, (ab, _l) in enumerate(out)}
    out.sort(key=lambda x: (x[1], order[x[0]]))
    return out


def _sk(desc, style="passive", aliases=None):
    return {"kind": "skill", "origin": "main", "style": style, "cost": 0, "desc": desc,
            "aliases": list(aliases or [])}


def _sp_def(desc, cost, style, low, high, chant, flourish, aliases=None, element="psionic"):
    return {"kind": "spell", "origin": "main", "style": style, "cost": cost, "low": low, "high": high,
            "chant": chant, "flourish": flourish, "element": element, "desc": desc,
            "aliases": list(aliases or [])}


NEW_ABILITIES = {
    # Psychics utility
    "darkness": _sp_def("Draw a pool of darkness around you.", 4, "utility", 0, 0, "nox obscura", "The light thins and gives up."),
    "ceremony": _sk("Coven ceremony. Steadies ritual work with broom and cauldron."),
    "essence eye": _sk("Read the essence of a foe: level, health and resistances."),
    "spectral push": _sp_def("A shove of spectral force.", 7, "attack", 9, 15, "pelle spectralis", "A pale hand gathers and pushes."),
    "magical economy": _sk("Spend spell points more carefully."),
    "honor of the gods": _sk("Old rite of respect. Heathens perform it ironically."),
    "psychic fury": _sp_def("A burst of raw psychic anger.", 12, "attack", 16, 26, "furor mentis", "Your thoughts sharpen into fury."),
    "transfer object": _sp_def("Send a carried item to another player.", 10, "utility", 0, 0, "transfero rem", "The air folds around the item."),
    "psychic container": _sp_def("Shape a small container out of thought.", 8, "utility", 0, 0, "vas mentis", "A faint outline hardens into a box."),
    "meditate": _sp_def("Sink into meditation. Resting spell point recovery.", 0, "utility", 0, 0, "meditor", "Your breathing slows."),
    "determine effectiveness": _sk("Judge how well your magic will work on a foe."),
    "casting": _sk("Casting practice. Fewer fizzled chants."),
    "identify": _sp_def("Identify a carried item.", 6, "utility", 0, 0, "nosco rem", "The item's nature comes into focus."),
    "floating disc": _sp_def("A disc of force that carries your burdens.", 8, "utility", 0, 0, "discus volans", "A pale disc forms at knee height."),
    "psychic transfer": _sp_def("Send an item to a player far away.", 14, "utility", 0, 0, "transfero longe", "The item fades from your hands."),
    "distant sell": _sp_def("Sell an item to a shop from far away.", 12, "utility", 0, 0, "vendo longe", "A distant merchant counts coins."),
    # Witch
    "evil eye": _sp_def("Hex a foe with the Evil eye. It deals less damage for a while. Hexes do not stack.", 10, "attack", 8, 14, "oculus malus", "Your gaze darkens and settles."),
    "charge broom": _sp_def("Bank spell points in your broom, out of combat.", 0, "utility", 0, 0, "scopa imbuo", "You chant evilly over the broom.", ["charge broom"]),
    "wrath of the covenant": _sp_def("Release the broom's charge as a psionic blast on every foe.", 18, "aoe", 22, 34, "ira foederis", "The charged broom screams without sound."),
    "nerves of fire": _sp_def("Electric fire along the foe's nerves. Needs a charged broom.", 14, "attack", 20, 32, "nervi ignis", "Blue fire crawls along the broom."),
    "lore of the elders": _sk("Lore of the coven elders. Stronger broom charge."),
    "recall to covenant": _sp_def("Recall to the covenant hall. Never out of a locked room.", 16, "utility", 0, 0, "revoco foedus", "The covenant tugs at you."),
    "remove curse": _sp_def("Try to lift a curse from yourself. A weak witch may be hurt.", 12, "utility", 0, 0, "solvo maledictum", "You pick at the curse's knots."),
    "high energy focus": _sk("Focus high energy. Bigger broom bank."),
    "summon cauldron": _sp_def("Summon your witch's cauldron.", 10, "utility", 0, 0, "cortina veni", "An iron cauldron settles on three legs."),
    "fill cauldron": _sp_def("Fill the cauldron with dark water.", 6, "utility", 0, 0, "cortina impleo", "Dark water rises in the cauldron."),
    "stir mixture of tremors": _sp_def("Brew a tremor potion.", 12, "utility", 0, 0, "misceo tremores", "The cauldron shivers."),
    "stir explosive mixture": _sp_def("Brew an explosive potion.", 14, "utility", 0, 0, "misceo fragorem", "The cauldron bangs once."),
    "brewing lore": _sk("Brewing lore. Stronger cauldron potions."),
    "stir poisonous mixture": _sp_def("Brew a poisonous potion.", 14, "utility", 0, 0, "misceo venenum", "Green fumes curl up."),
    "stir magical mixture": _sp_def("Brew a potion of raw magic.", 16, "utility", 0, 0, "misceo magiam", "The water turns violet."),
    "stir corrosive mixture": _sp_def("Brew a corrosive acid potion.", 16, "utility", 0, 0, "misceo acidum", "The iron rim hisses."),
    # Unraveler psionics
    "pierce thought": _sp_def("Drive a spike of thought into a foe's mind.", 8, "attack", 14, 22, "pungo mentem", "Your thoughts narrow to a point."),
    "mental tide": _sk("Mental tide. Deepens psionic damage."),
    "mind orbit": _sk("Mind orbit. Steadies psionic focus."),
    "mind lash": _sp_def("Lash a foe's mind.", 9, "attack", 15, 24, "flagello mentem", "A whip of thought uncoils."),
    "memory lapse": _sp_def("Make a foe forget its training. It hits weaker for a while.", 10, "attack", 6, 10, "oblivio", "You reach into its memory."),
    "shock": _sp_def("Shock a foe with psionic lightning.", 12, "attack", 20, 30, "ictus mentis", "Crackling thought gathers."),
    "power leak": _sp_def("Open a leak in the foe's power. It deals less damage.", 11, "attack", 8, 14, "effluo vis", "You find a seam in its power."),
    "hypnotic gaze": _sk("Hypnotic gaze. Chance to stun with psionic spells, never perma."),
    "arc impulse": _sp_def("An arc of psionic force across every foe.", 20, "aoe", 18, 28, "arcus impulsus", "An arc jumps from foe to foe."),
    "mind shout": _sp_def("A shout inside every foe's head.", 26, "aoe", 26, 40, "clamor mentis", "You draw a breath nobody hears."),
    "nightmare of medusa": _sp_def("Nightmare of Medusa. Paralyzes for 1 to 4 rounds, with resistance after.", 16, "attack", 6, 10, "somnium medusae", "Stone cold dread gathers."),
    "nightmare of hemophilia": _sp_def("Nightmare of hemophilia. The foe bleeds more from every wound.", 14, "attack", 8, 12, "somnium sanguinis", "A red dream unfolds."),
    "nightmare of vertigo": _sp_def("Nightmare of vertigo. The foe lands fewer critical hits.", 12, "attack", 6, 10, "somnium vertiginis", "The floor tilts in its mind."),
    "nightmare of lucifer": _sp_def("Nightmare of Lucifer. The foe suffers more from heavy blows.", 14, "attack", 6, 10, "somnium luciferi", "A bright and cruel dream opens."),
    "nightmare of oedipus": _sp_def("Nightmare of Oedipus. The foe is blinded in its mind and misses more.", 14, "attack", 6, 10, "somnium oedipi", "Darkness folds over its eyes."),
    "recurring nightmare": _sp_def("Recurring nightmare. The foe sometimes loses its turn.", 18, "attack", 8, 12, "somnium recurrens", "The dream returns, and returns."),
    # Unraveller blood and souls
    "know alignment": _sp_def("Know a foe's alignment.", 4, "utility", 0, 0, "nosco animum", "You weigh its soul."),
    "cause light wounds": _sp_def("Open light wounds on a foe.", 7, "attack", 10, 16, "vulnero leviter", "A thin red line appears.", element="unholy"),
    "armor of scorn": _sp_def("Armor of scorn. A ward of contempt.", 10, "ward", 0, 0, "lorica contemptus", "Cold scorn hardens around you.", element="unholy"),
    "burning aura": _sp_def("Burning aura around every foe.", 18, "aoe", 16, 26, "aura ardens", "Dark fire licks outward.", element="unholy"),
    "scar": _sp_def("Leave a lasting scar on a foe.", 12, "attack", 18, 28, "cicatrix", "A dark brand glows.", element="unholy"),
    "darkflame": _sp_def("Darkflame. Lingering fire and unholy damage.", 20, "attack", 28, 42, "flamma atra", "Black flame curls in your palm.", element="unholy"),
    "summon ritual dagger": _sp_def("Summon the ritual dagger.", 6, "utility", 0, 0, "pugio veni", "A thin dark dagger forms.", element="unholy"),
    "summon vessel": _sp_def("Summon the blood vessel.", 6, "utility", 0, 0, "vas sanguinis", "A dark vessel forms.", element="unholy"),
    "offer blood": _sk("Offer collected blood to your dark patron."),
    "dark ritual": _sk("Dark ritual. Better blood and soul yields."),
    "life drain": _sp_def("Drain life from a foe into your vessel.", 12, "drain", 16, 26, "haurio vitam", "A red thread runs from the foe.", element="unholy"),
    "blood brotherhood": _sp_def("Bind a party member in blood brotherhood.", 14, "utility", 0, 0, "frater sanguinis", "A red cord ties two wrists.", element="unholy"),
    "blood healing": _sp_def("Turn stored blood into healing.", 6, "utility", 0, 0, "sano sanguine", "The blood in the vessel stirs.", element="unholy"),
    "energy drain": _sp_def("Drain energy from a foe.", 14, "drain", 18, 28, "haurio vim", "Its strength thins.", element="unholy"),
    "bloodletting": _sk("Bloodletting. More blood from each corpse."),
    "imprison soul": _sp_def("Imprison the soul of a corpse.", 10, "utility", 0, 0, "capio animam", "You cup your hands around a wisp.", element="unholy"),
    "soul drain": _sp_def("Drain a foe's soul for damage and a chance at a soul.", 16, "drain", 22, 34, "haurio animam", "A grey thread pulls free.", element="unholy"),
}

SKILL_KEYS = {k for k, v in NEW_ABILITIES.items() if v["kind"] == "skill"}


def register_into(guilds_mod):
    for key, spec in NEW_ABILITIES.items():
        if key not in guilds_mod.ALL_ABILITIES:
            guilds_mod.ALL_ABILITIES[key] = dict(spec)
        if key not in guilds_mod.ALL_ABILITY_ORDER:
            guilds_mod.ALL_ABILITY_ORDER.append(key)
        for al in spec.get("aliases", []):
            guilds_mod.ABILITY_ALIASES.setdefault(al.lower(), key)
    for guild, plan in ((WITCH_GUILD, WITCH_PLAN), (UNRAVELER_GUILD, UNRAVELER_PLAN)):
        gdata = guilds_mod.GUILDS.get(guild)
        if not gdata:
            continue
        skills = gdata.setdefault("skills", [])
        for ab, _lvl in plan:
            if ab != "quick chant" and ab not in skills:
                skills.append(ab)
    from world import heathen_sweep as _hs, necro_subbranches as _ns
    _hs.register_into(guilds_mod)
    _ns.register_into(guilds_mod)


# ------------------------------------------------------------------ Witch: broom
def broom_charge(char):
    return max(0, int(getattr(char.db, "witch_broom_charge", 0) or 0))


def broom_cap(char):
    from world import spells

    spells.ensure_sp(char)
    frac = BROOM_BANK_FRACTION
    if knows(char, "lore of the elders"):
        frac += 0.1
    if knows(char, "high energy focus"):
        frac += 0.1
    return max(5, int(int(char.db.max_sp or 40) * frac))


def charge_broom(char, amount=None):
    if not is_witch(char):
        return False, "Only a Witch of the Coven of Mind can charge a broom."
    if not knows(char, "charge broom"):
        return False, "You have not learned Charge broom yet (Coven of Mind guild level 12)."
    from world import combat

    if combat.in_combat(char):
        return False, "The broom will not take a charge while you are fighting. Charge it before the fight."
    sp = _sp(char)
    cap = broom_cap(char)
    cur = broom_charge(char)
    room = cap - cur
    if room <= 0:
        return False, "Your broom is already charged to its limit (%d/%d)." % (cur, cap)
    want = room if amount is None else max(1, min(room, int(amount)))
    if sp <= 1:
        return False, "You have too few spell points to charge the broom."
    put = min(want, sp - 1)
    if put <= 0:
        return False, "You have too few spell points to charge the broom."
    _spend_sp(char, put)
    char.db.witch_broom_charge = cur + put
    return True, "%s\nBroom charge: %d/%d. Spell Points: %d." % (pick(BROOM_CHARGE_LINES), cur + put, cap, int(char.db.sp))


def _take_charge(char, amount):
    cur = broom_charge(char)
    if cur < amount:
        return False
    char.db.witch_broom_charge = cur - amount
    return True


def wave_broom(char, mode, target_text=""):
    if not is_witch(char):
        return False, "Only a Witch can wave a charged broom."
    if not knows(char, "charge broom"):
        return False, "You have not learned Charge broom yet."
    need = 8
    if broom_charge(char) < need:
        return False, "Your broom holds too little charge (%d). Wave needs %d." % (broom_charge(char), need)
    if mode == "heal":
        targets = [char]
        try:
            from world import party_system as PS

            party = PS.party_of(char)
            if party:
                targets = [m for m in PS.members_of(party) if m.location == char.location] or [char]
        except Exception:
            pass
        _take_charge(char, need)
        lines = []
        for t in targets:
            mx = int(t.db.max_hp or 1)
            heal = min(mx - int(t.db.hp or 0), max(4, int(mx * 0.15) + _level(char)))
            if heal > 0:
                t.db.hp = int(t.db.hp or 0) + heal
            lines.append("%s recovers %d HP." % ("You" if t == char else t.key, max(0, heal)))
            if t != char:
                t.msg("A witch waves a charged broom over you and warmth spreads through you.")
        return True, "You wave the charged broom in a slow healing circle.\n" + "\n".join(lines)
    target, err = find_monster(char, target_text)
    if target is None:
        return False, err
    _take_charge(char, need)
    from world import combat_control

    chance = 0.30 + 0.20 * mastery(char, "charge broom") / 100.0
    if random.random() < chance:
        res = combat_control.apply_stun(target, rounds=1, attacker=char)
        if res.get("applied"):
            return True, "You wave the charged broom at %s. %s" % (_name(target), res.get("line") or "It reels, stunned.")
        return True, "You wave the charged broom at %s. %s" % (_name(target), res.get("line") or "It shakes the daze off.")
    dmg = caster_power(char, "charge broom", 6)
    deal(char, target, dmg, "broom wave")
    return True, "You wave the charged broom at %s, but it keeps its feet." % _name(target)


# ------------------------------------------------------------------ Witch: hexes and debuffs
class TimedMark(BaseBuff):
    """A timed mark on a monster. Stored on the monster's ndb as well for combat reads."""

    duration = 60
    refresh = True


def _marks(target):
    marks = getattr(target.ndb, "holm_marks", None)
    if not isinstance(marks, dict):
        marks = {}
        target.ndb.holm_marks = marks
    now = time.time()
    for k in [k for k, v in marks.items() if v.get("until", 0) <= now]:
        marks.pop(k, None)
    return marks


def set_mark(target, key, seconds, **data):
    marks = _marks(target)
    data["until"] = time.time() + seconds
    marks[key] = data
    try:
        from world import evennia_systems as sysmod

        handler = getattr(target, "buffs", None)
        if handler is not None:
            handler.add(TimedMark, key="mark_%s" % key, duration=seconds)
    except Exception:
        pass
    return data


def get_mark(target, key):
    return _marks(target).get(key)


def outgoing_damage_mult(attacker):
    """Monster damage multiplier from Witch hexes, Unraveler debuffs and Necro curses."""
    try:
        marks = _marks(attacker)
    except Exception:
        return 1.0
    mult = 1.0
    for mkey, data in marks.items():
        if not isinstance(data, dict):
            continue
        if mkey == "hex":
            mult *= 1.0 - float(data.get("weaken", 0.15))
        elif mkey in ("power leak", "memory lapse"):
            mult *= 0.85
        elif float(data.get("weaken", 0) or 0) > 0:
            mult *= 1.0 - float(data.get("weaken", 0))
    return max(0.5, mult)


def incoming_damage_mult(target):
    try:
        marks = _marks(target)
    except Exception:
        return 1.0
    mult = 1.0
    if marks.get("nightmare of hemophilia"):
        mult *= 1.10
    if marks.get("nightmare of lucifer"):
        mult *= 1.12
    for _mkey, data in marks.items():
        if isinstance(data, dict) and float(data.get("vuln", 0) or 0) > 0:
            mult *= 1.0 + float(data.get("vuln", 0))
    return min(1.75, mult)


# ------------------------------------------------------------------ cauldron potions
POTIONS = {
    "stir mixture of tremors": {"name": "tremor potion", "base": 14, "duration": 60, "effect": "stun"},
    "stir explosive mixture": {"name": "explosive potion", "base": 22, "duration": 45, "effect": "blast"},
    "stir poisonous mixture": {"name": "poison potion", "base": 18, "duration": 90, "effect": "poison"},
    "stir magical mixture": {"name": "magic potion", "base": 24, "duration": 60, "effect": "blast"},
    "stir corrosive mixture": {"name": "corrosive potion", "base": 26, "duration": 75, "effect": "corrode"},
}
POTION_BY_NAME = {v["name"]: k for k, v in POTIONS.items()}


def _carried_potions(char):
    return [o for o in char.contents if getattr(o.db, "witch_potion", None)]


def summon_cauldron(char):
    char.db.witch_cauldron = "empty"
    return True, pick(BREW_LINES) + "\nYour cauldron is here, empty. Next: cast fill cauldron."


def fill_cauldron(char):
    if not getattr(char.db, "witch_cauldron", None):
        return False, "You have no cauldron here. Cast summon cauldron first."
    char.db.witch_cauldron = "filled"
    return True, "Dark water fills the cauldron. Stir a mixture: tremors, explosive, poisonous, magical or corrosive."


def brew(char, spell_key):
    spec = POTIONS[spell_key]
    if not is_witch(char):
        return False, "Only a Witch brews in a cauldron."
    if getattr(char.db, "witch_cauldron", None) != "filled":
        return False, "Your cauldron is not ready. Cast summon cauldron, then fill cauldron."
    if len(_carried_potions(char)) >= POTION_CAP:
        return False, "You already carry %d cauldron potions. Throw some first." % POTION_CAP
    from evennia.utils.create import create_object

    pot = create_object("typeclasses.items.GameItem", key="a %s" % spec["name"], location=char,
                        aliases=[spec["name"], "potion"])
    pot.db.witch_potion = spell_key
    pot.db.desc = "A stoppered flask of witch's brew (%s). Throw it at a monster." % spec["name"]
    char.db.witch_cauldron = "empty"
    return True, "%s\nYou bottle a %s. Throw it with: throw %s <monster>." % (pick(BREW_LINES), spec["name"], spec["name"].split()[0])


def throw_potion(char, text):
    pots = _carried_potions(char)
    if not pots:
        return False, "You carry no cauldron potions."
    words = (text or "").strip().split()
    pot = None
    rest = []
    for i, w in enumerate(words):
        for p in pots:
            if w.lower() in p.key.lower():
                pot = p
                rest = words[i + 1:]
                break
        if pot:
            break
    if pot is None:
        pot = pots[0]
        rest = words
    if rest and rest[0].lower() == "at":
        rest = rest[1:]
    target, err = find_monster(char, " ".join(rest))
    if target is None:
        return False, err
    spec = POTIONS[pot.db.witch_potion]
    from world import evennia_systems as sysmod

    lane = "witch_potion"
    cds = sysmod.cooldowns_of(char)
    left = float(cds.time_left(lane) or 0)
    if left > 0:
        return False, "Your throwing arm still tingles from the last potion (%d s)." % int(left)
    duration = int(spec["duration"])
    cds.add(lane, duration)
    power = caster_power(char, "brewing lore" if knows(char, "brewing lore") else pot.db.witch_potion, spec["base"])
    if knows(char, "brewing lore"):
        power = int(power * 1.15)
    name = pot.key
    pot.delete()
    foes = _monsters(char)
    lines = ["You hurl %s at %s and it bursts." % (name, _name(target))]
    # Thrown potions work inside locked rooms: no need to leave.
    if random.random() < 0.10 and _level(target) > _level(char) + 5:
        lines.append("The monster bats it back! You take part of the blast.")
        char.db.hp = max(1, int(char.db.hp or 1) - max(1, power // 3))
    hit_list = foes if spec["effect"] in ("blast", "stun", "poison") else [target]
    for foe in list(hit_list):
        if int(foe.db.hp or 0) <= 0:
            continue
        dmg = power if foe == target else int(power * 0.7)
        died = deal(char, foe, dmg, spec["name"])
        if died:
            continue
        if spec["effect"] == "stun" and random.random() < 0.35:
            from world import combat_control

            res = combat_control.apply_stun(foe, rounds=1, attacker=char)
            if res.get("applied"):
                lines.append("%s staggers in the tremors." % _name(foe))
        elif spec["effect"] == "corrode":
            set_mark(foe, "hex", duration, weaken=0.10)
    # Effect duration equals the cooldown (HOLM potion rule).
    char.db.witch_potion_effect_until = time.time() + duration
    lines.append("Potion cooldown: %d s, equal to its %d s effect." % (duration, duration))
    return True, "\n".join(lines)


# ------------------------------------------------------------------ Unraveler: blood and souls
def blood(char):
    return max(0, int(getattr(char.db, "unraveler_blood", 0) or 0))


def souls(char):
    return max(0, int(getattr(char.db, "unraveler_souls", 0) or 0))


def patron(char):
    return getattr(char.db, "unraveler_patron", None) or None


def _find_corpse(char, text=None):
    if not char.location:
        return None
    q = (text or "").strip().lower()
    for obj in char.location.contents:
        if getattr(obj.db, "is_corpse", False) or "corpse" in (obj.key or "").lower():
            if not q or q in (obj.key or "").lower():
                return obj
    return None


def collect_blood(char, text=""):
    if not is_unraveler(char):
        return False, "Only an Unraveler collects blood for a patron."
    if not knows(char, "offer blood"):
        return False, "You have not learned to work with blood yet (Unraveler guild level 16)."
    if not getattr(char.db, "unraveler_vessel", False):
        return False, "You have no vessel. Cast summon vessel first."
    corpse = _find_corpse(char, text)
    if corpse is None:
        return False, "There is no corpse here to draw blood from."
    if getattr(corpse.db, "unraveler_bled", False):
        return False, "%s has already been drained of blood." % corpse.key
    gain = 10 + min(20, int(getattr(corpse.db, "mob_level", 1) or 1))
    if knows(char, "bloodletting"):
        gain = int(gain * 1.5)
    if knows(char, "dark ritual"):
        gain = int(gain * 1.2)
    cur = blood(char)
    new = min(VESSEL_CAP, cur + gain)
    corpse.db.unraveler_bled = True
    char.db.unraveler_blood = new
    return True, "%s\nVessel blood: %d/%d." % (pick(BLOOD_LINES), new, VESSEL_CAP)


def collect_soul(char, text=""):
    if not is_unraveler(char):
        return False, "Only an Unraveler imprisons souls."
    if not knows(char, "imprison soul"):
        return False, "You have not learned Imprison soul yet (Unraveler guild level 20)."
    corpse = _find_corpse(char, text)
    if corpse is None:
        return False, "There is no corpse here with a soul to take."
    if getattr(corpse.db, "unraveler_soul_taken", False):
        return False, "The soul of %s is already gone." % corpse.key
    if souls(char) >= SOUL_CAP:
        return False, "You can keep no more souls (%d)." % SOUL_CAP
    corpse.db.unraveler_soul_taken = True
    char.db.unraveler_souls = souls(char) + 1
    return True, "%s\nSouls kept: %d/%d." % (pick(SOUL_LINES), souls(char), SOUL_CAP)


def choose_patron(char, name):
    if not is_unraveler(char):
        return False, "Only an Unraveler serves a dark patron."
    key = (name or "").strip().lower()
    alias = {"iron": "mordulak", "ash": "shirija", "shadow": "lloth", "shadows": "lloth", "ruin": "talakh"}
    key = alias.get(key, key)
    if not key:
        cur = patron(char)
        lines = ["Dark patrons: Mordulak (blood), Shirija (souls), Lloth (souls), Talakh (blood)."]
        lines.append("You serve %s." % PATRONS[cur]["name"] if cur else "You serve no patron yet.")
        lines.append("Choose with: patron <name>. The choice is exclusive.")
        return True, "\n".join(lines)
    if key not in PATRONS:
        return False, "No dark patron by that name. Try Mordulak, Shirija, Lloth or Talakh."
    cur = patron(char)
    if cur == key:
        return False, "You already serve %s." % PATRONS[key]["name"]
    if cur and _level(char) < 80:
        return False, "%s does not release its servants lightly. Changing patron opens at level 80." % PATRONS[cur]["name"]
    char.db.unraveler_patron = key
    p = PATRONS[key]
    return True, "You kneel to %s, %s. %s" % (p["name"], p["holm"], p["line"])


def offer(char, what="blood"):
    if not is_unraveler(char):
        return False, "Only an Unraveler makes offerings."
    cur = patron(char)
    if not cur:
        return False, "You serve no patron yet. Choose one with: patron <name>."
    p = PATRONS[cur]
    if what == "souls":
        if souls(char) <= 0:
            return False, "You keep no souls to offer."
        n = souls(char)
        char.db.unraveler_souls = 0
        favor = n * (3 if p["gift"] == "souls" else 2)
    else:
        if blood(char) <= 0:
            return False, "Your vessel is empty."
        n = blood(char)
        char.db.unraveler_blood = 0
        favor = max(1, n // 10) * (3 if p["gift"] == "blood" else 2)
    char.db.unraveler_favor = int(getattr(char.db, "unraveler_favor", 0) or 0) + favor
    heal = min(int(char.db.max_hp or 1) - int(char.db.hp or 0), favor * 2)
    if heal > 0:
        char.db.hp = int(char.db.hp or 0) + heal
    return True, "%s accepts your offering of %d %s. Favor: %d. You recover %d HP." % (
        p["name"], n, "souls" if what == "souls" else "blood", int(char.db.unraveler_favor), max(0, heal))


def blood_heal(char):
    if blood(char) < 10:
        return False, "You need at least 10 blood in the vessel."
    char.db.unraveler_blood = blood(char) - 10
    mx = int(char.db.max_hp or 1)
    heal = min(mx - int(char.db.hp or 0), max(6, int(mx * 0.2)))
    char.db.hp = int(char.db.hp or 0) + max(0, heal)
    return True, "The stored blood sinks into your wounds (%d HP). Vessel blood: %d/%d." % (max(0, heal), blood(char), VESSEL_CAP)


def status(char):
    lines = []
    if is_witch(char):
        lines.append("Witch broom charge: %d/%d" % (broom_charge(char), broom_cap(char)))
        lines.append("Cauldron: %s" % (getattr(char.db, "witch_cauldron", None) or "none"))
        lines.append("Cauldron potions carried: %d/%d" % (len(_carried_potions(char)), POTION_CAP))
    if is_unraveler(char):
        cur = patron(char)
        lines.append("Patron: %s" % (PATRONS[cur]["name"] if cur else "none"))
        lines.append("Vessel blood: %d/%d" % (blood(char), VESSEL_CAP))
        lines.append("Souls kept: %d/%d" % (souls(char), SOUL_CAP))
        lines.append("Patron favor: %d" % int(getattr(char.db, "unraveler_favor", 0) or 0))
    if not lines:
        lines.append("You are not in the Witch or Unraveler branch.")
        if is_heathen(char):
            lines.append("Heathen branches: Witch at Heathen guild level 10, Unraveler at 15.")
    lines.extend(race_note(char))
    return "\n".join(lines)


# ------------------------------------------------------------------ spell dispatch
def _cost(char, key, spec):
    from world import prestige

    return int(prestige.spell_cost(char, key, spec.get("cost", 0)))


def _pay(char, key, spec):
    cost = _cost(char, key, spec)
    if key in ("magical economy",) or knows(char, "magical economy"):
        cost = max(1, int(round(cost * 0.95)))
    if _sp(char) < cost:
        char.msg("You do not have enough spell points for %s (%d needed)." % (key, cost))
        return False
    _spend_sp(char, cost)
    try:
        from world import prestige

        prestige.practice(char, key)
    except Exception:
        pass
    return True


def _hypnotic(char, target):
    if not knows(char, "hypnotic gaze"):
        return
    if random.random() < 0.12 + 0.10 * mastery(char, "hypnotic gaze") / 100.0:
        from world import combat_control

        res = combat_control.apply_stun(target, rounds=1, attacker=char)
        if res.get("applied"):
            char.msg("Your hypnotic gaze holds %s for a moment." % _name(target))


def _mental_single(char, key, spec, target_text, base, drain=False):
    target, err = find_monster(char, target_text)
    if target is None:
        char.msg(err)
        return
    if not _pay(char, key, spec):
        return
    dmg = caster_power(char, key, base)
    if knows(char, "mental tide"):
        dmg = int(dmg * 1.08)
    char.msg(pick(MENTAL_LINES))
    died = deal(char, target, dmg, key)
    if died:
        return
    if drain:
        gain = max(1, dmg // 6)
        if key == "life drain":
            char.db.unraveler_blood = min(VESSEL_CAP, blood(char) + max(2, gain // 2))
        heal = min(int(char.db.max_hp or 1) - int(char.db.hp or 0), gain)
        if heal > 0:
            char.db.hp = int(char.db.hp or 0) + heal
    if key == "soul drain" and random.random() < 0.35 and souls(char) < SOUL_CAP:
        char.db.unraveler_souls = souls(char) + 1
        char.msg(pick(SOUL_LINES))
    _hypnotic(char, target)


def _mental_aoe(char, key, spec, base):
    foes = _monsters(char)
    if not foes:
        char.msg("There is no monster here.")
        return
    if not _pay(char, key, spec):
        return
    char.msg(pick(MENTAL_LINES))
    for foe in list(foes):
        deal(char, foe, int(caster_power(char, key, base) * 0.7), key)


def _debuff_single(char, key, spec, target_text, seconds, base, **mark):
    target, err = find_monster(char, target_text)
    if target is None:
        char.msg(err)
        return None
    if not _pay(char, key, spec):
        return None
    deal(char, target, caster_power(char, key, base), key)
    if int(target.db.hp or 0) <= 0:
        return None
    set_mark(target, key, seconds, **mark)
    return target


HANDLED = set()


def handle_spell(char, key, spec, target_text):
    """Return True if this module handled the spell."""
    from world import heathen_sweep as _hs, necro_subbranches as _ns
    if _hs.handle_spell(char, key, spec, target_text):
        return True
    if _ns.handle_spell(char, key, spec, target_text):
        return True
    if key not in NEW_ABILITIES:
        return False
    # ---- Witch broom and cauldron
    if key == "charge broom":
        char.msg(charge_broom(char)[1])
        return True
    if key == "summon cauldron":
        if _pay(char, key, spec):
            char.msg(summon_cauldron(char)[1])
        return True
    if key == "fill cauldron":
        if getattr(char.db, "witch_cauldron", None) is None:
            char.msg("You have no cauldron here. Cast summon cauldron first.")
            return True
        if _pay(char, key, spec):
            char.msg(fill_cauldron(char)[1])
        return True
    if key in POTIONS:
        if getattr(char.db, "witch_cauldron", None) != "filled":
            char.msg("Your cauldron is not ready. Cast summon cauldron, then fill cauldron.")
            return True
        if _pay(char, key, spec):
            char.msg(brew(char, key)[1])
        return True
    if key == "wrath of the covenant":
        foes = _monsters(char)
        if not foes:
            char.msg("There is no monster here.")
            return True
        if broom_charge(char) < 10:
            char.msg("Wrath of the covenant needs a charged broom (10 charge). Charge it out of combat.")
            return True
        if not _pay(char, key, spec):
            return True
        charge = broom_charge(char)
        _take_charge(char, charge)
        boost = 1.0 + min(0.6, charge / 100.0)
        char.msg("The broom's charge bursts out across the room.")
        for foe in list(foes):
            deal(char, foe, int(caster_power(char, key, 22) * 0.7 * boost), key)
        # can get out of hand: small backlash chance
        if random.random() < 0.08:
            char.db.hp = max(1, int(char.db.hp or 1) - max(1, _level(char) // 2))
            char.msg("|yThe covenant's wrath spills back over you.|n")
        return True
    if key == "nerves of fire":
        if broom_charge(char) < 6:
            char.msg("Nerves of fire needs a charged broom (6 charge).")
            return True
        target, err = find_monster(char, target_text)
        if target is None:
            char.msg(err)
            return True
        if not _pay(char, key, spec):
            return True
        _take_charge(char, 6)
        char.msg("Blue fire runs from the broom into %s." % _name(target))
        deal(char, target, caster_power(char, key, 20), key)
        return True
    if key == "evil eye":
        target = _debuff_single(char, key, spec, target_text, 60, 8)
        if target is not None:
            # Hexes do not stack: a new hex replaces the old one.
            set_mark(target, "hex", 60, weaken=0.15 + 0.10 * mastery(char, key) / 100.0)
            char.msg(pick(HEX_LINES))
        return True
    if key == "recall to covenant":
        from world import combat

        try:
            from world import room_lock

            ok, msg = room_lock.can_recall_out(char, char.location)
            if not ok:
                char.msg(msg)
                return True
        except Exception:
            pass
        if combat.in_combat(char):
            char.msg("You cannot recall while fighting.")
            return True
        if _pay(char, key, spec):
            from evennia.objects.models import ObjectDB

            hall = ObjectDB.objects.filter(db_key="Coven of Mind Guild Hall").first()
            if hall is None:
                char.msg("The covenant does not answer. Its hall cannot be found.")
                return True
            char.msg("The covenant pulls, and the room folds away.")
            char.move_to(hall, quiet=True)
            char.msg("You stand in the Coven of Mind Guild Hall.")
        return True
    if key == "remove curse":
        if _pay(char, key, spec):
            marks = _marks(char)
            if marks:
                marks.clear()
                char.msg("You pick the curse apart, knot by knot. It lets go.")
            else:
                char.msg("You find no curse on yourself to remove.")
        return True
    # ---- Unraveler psionics
    if key in ("pierce thought", "mind lash", "shock", "psychic fury", "spectral push", "cause light wounds", "scar", "darkflame"):
        base = {"pierce thought": 15, "mind lash": 16, "shock": 21, "psychic fury": 17, "spectral push": 10,
                "cause light wounds": 11, "scar": 19, "darkflame": 29}[key]
        _mental_single(char, key, spec, target_text, base)
        return True
    if key in ("life drain", "energy drain", "soul drain"):
        base = {"life drain": 17, "energy drain": 19, "soul drain": 23}[key]
        _mental_single(char, key, spec, target_text, base, drain=True)
        return True
    if key in ("arc impulse", "mind shout", "burning aura"):
        base = {"arc impulse": 19, "mind shout": 27, "burning aura": 17}[key]
        _mental_aoe(char, key, spec, base)
        return True
    if key == "memory lapse":
        t = _debuff_single(char, key, spec, target_text, 45, 6)
        if t is not None:
            char.msg("%s forgets what it was doing, and how hard it meant to hit." % _name(t))
        return True
    if key == "power leak":
        t = _debuff_single(char, key, spec, target_text, 45, 8)
        if t is not None:
            char.msg("Power leaks out of %s like water from a cracked jar." % _name(t))
        return True
    if key == "nightmare of medusa":
        target, err = find_monster(char, target_text)
        if target is None:
            char.msg(err)
            return True
        if not _pay(char, key, spec):
            return True
        deal(char, target, caster_power(char, key, 6), key)
        if int(target.db.hp or 0) > 0:
            rounds = random.randint(1, 4)
            immune = int(getattr(target.ndb, "paralyze_immune_rounds", 0) or 0)
            if immune > 0 or int(getattr(target.ndb, "paralyzed_rounds", 0) or 0) > 0:
                char.msg("%s shakes off the nightmare of stone." % _name(target))
            else:
                target.ndb.paralyzed_rounds = rounds
                target.ndb.paralyze_immune_rounds = rounds + 3
                char.msg("%s stiffens in a nightmare of stone (%d rounds)." % (_name(target), rounds))
        return True
    if key in ("nightmare of hemophilia", "nightmare of lucifer", "nightmare of vertigo",
               "nightmare of oedipus", "recurring nightmare"):
        t = _debuff_single(char, key, spec, target_text, 60, 6)
        if t is not None:
            set_mark(t, key, 60)
            char.msg(pick(HEX_LINES))
            if key == "recurring nightmare" and random.random() < 0.3:
                from world import combat_control

                combat_control.apply_stun(t, rounds=1, attacker=char)
        return True
    # ---- blood and souls
    if key == "summon ritual dagger":
        if _pay(char, key, spec):
            char.db.unraveler_dagger = True
            char.msg("A thin ritual dagger settles into your hand.")
        return True
    if key == "summon vessel":
        if _pay(char, key, spec):
            char.db.unraveler_vessel = True
            char.msg("A dark vessel forms at your belt. Vessel blood: %d/%d." % (blood(char), VESSEL_CAP))
        return True
    if key == "imprison soul":
        if _sp(char) < _cost(char, key, spec):
            char.msg("You do not have enough spell points.")
            return True
        ok, msg = collect_soul(char, target_text)
        if ok:
            _pay(char, key, spec)
        char.msg(msg)
        return True
    if key == "blood healing":
        ok, msg = blood_heal(char)
        if ok:
            _pay(char, key, spec)
        char.msg(msg)
        return True
    if key == "know alignment":
        target, err = find_monster(char, target_text)
        if target is None:
            char.msg(err)
            return True
        if _pay(char, key, spec):
            al = getattr(target.db, "alignment", None) or "hard to read"
            char.msg("%s: alignment %s." % (_name(target), al))
        return True
    if key == "essence eye" or key == "determine effectiveness":
        return False
    if key == "meditate":
        char.db.resting = True
        try:
            char.db.position = "meditating"
        except Exception:
            pass
        char.msg("You sink into meditation. Spell points return faster while you rest.")
        return True
    if key == "blood brotherhood":
        if _pay(char, key, spec):
            char.msg("Blood brotherhood waits for the Bloodmancer's bonded tank. The rite is remembered.")
        return True
    # generic utility
    if spec.get("kind") == "utility" or NEW_ABILITIES[key].get("style") == "utility":
        if _pay(char, key, spec):
            char.msg("%s" % NEW_ABILITIES[key]["flourish"])
        return True
    if NEW_ABILITIES[key].get("style") == "ward":
        if _pay(char, key, spec):
            char.attributes.add("sanctify_until", time.time() + 240)
            char.msg("Cold scorn hardens around you like armor.")
        return True
    return False
