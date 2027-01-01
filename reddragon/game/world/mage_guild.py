"""
HOLM Mage guild deepening: Evoker (Arcane Evoker) and Elemental (Stormbinder).

Built 31 Dec 2026 from /workspace/holm_research/iom_guilds/mage.md and the
Islands of Myth listed skill order in skill_order.md. Sebastian's rule: the
listed order on the original guild pages is the order abilities are gained,
and one guild level can grant two or more.

What lives here:
  - Every Islands of Myth Evoker and Elemental ability, registered into the
    existing world.guilds ability catalogue (no parallel catalogue).
  - The base guild unlock plans for Arcane Evoker and Stormbinder, in the
    original listed order. Existing HOLM abilities keep their old levels.
  - Branch guilds (Evoker of Elements, the eight Aspects, Fire Mage, Lava
    Mage, Mist Mage, Nether Mage, Arch-Evoker) with join and advance, stored
    in db.sub_guild_levels, which score and guild reveal already read.
  - Evoker play: resistance study, slow cheap versus fast expensive blasts,
    the prismatic amulet (charge, focus), and Sorcerer's stored spell.
  - Elemental play: cheaper area magic, defences, body forms, walls,
    conjured weapons, lava molding, mists, and the optional Nether branch.
  - Mist Mage: no equipment except conjured elemental items.

Forms, walls and amplifications use Evennia contrib.rpg.buffs through
world.evennia_systems.buffs_of. Stun uses world.combat_control.apply_stun,
which already carries the anti perma-stun diminishing returns.

No em dashes or en dashes.
"""

from __future__ import annotations

import random
import time

# ------------------------------------------------------------------ branches
# key: (display name, tree, tier, cap, requires)
BRANCHES = {
    "evoker_of_elements": ("Evoker of Elements", "evoker", "gamma", 10, [("base", 20)]),
    "evoker_of_ether": ("Evoker of Ether", "evoker", "gamma", 10, [("base", 20)]),
    "evoker_of_acid": ("Evoker of Acid", "evoker", "bravo", 5, [("evoker_of_elements", 10), ("evoker_of_ether", 10)]),
    "evoker_of_flames": ("Evoker of Flames", "evoker", "bravo", 5, [("evoker_of_elements", 10), ("evoker_of_ether", 10)]),
    "evoker_of_force": ("Evoker of Force", "evoker", "bravo", 5, [("evoker_of_elements", 10), ("evoker_of_ether", 10)]),
    "evoker_of_ice": ("Evoker of Ice", "evoker", "bravo", 5, [("evoker_of_elements", 10), ("evoker_of_ether", 10)]),
    "evoker_of_lightning": ("Evoker of Lightning", "evoker", "bravo", 5, [("evoker_of_elements", 10), ("evoker_of_ether", 10)]),
    "evoker_of_magic": ("Evoker of Magic", "evoker", "bravo", 5, [("evoker_of_elements", 10), ("evoker_of_ether", 10)]),
    "evoker_of_poison": ("Evoker of Poison", "evoker", "bravo", 5, [("evoker_of_elements", 10), ("evoker_of_ether", 10)]),
    "evoker_of_vacuum": ("Evoker of Vacuum", "evoker", "bravo", 5, [("evoker_of_elements", 10), ("evoker_of_ether", 10)]),
    "arch_evoker": ("Arch-Evoker", "evoker", "omicron", 15, [("evoker_of_elements", 10), ("evoker_of_ether", 10)]),
    "fire_mage": ("Fire Mage", "elemental", "gamma", 10, [("base", 20)]),
    "earth_mage": ("Earth Mage", "elemental", "gamma", 10, [("base", 20)]),
    "air_mage": ("Air Mage", "elemental", "gamma", 10, [("base", 20)]),
    "water_mage": ("Water Mage", "elemental", "gamma", 10, [("base", 20)]),
    "lava_mage": ("Lava Mage", "elemental", "bravo", 10, [("fire_mage", 10), ("earth_mage", 10)]),
    "mist_mage": ("Mist Mage", "elemental", "bravo", 10, [("air_mage", 10), ("water_mage", 10)]),
    "nether_mage": ("Nether Mage", "elemental", "omicron", 15, [("lava_mage", 10), ("mist_mage", 10)]),
}

# HOLM branch guilds have 6 to 10 levels.
OLD_BRANCH_CAPS = {k: v[3] for k, v in BRANCHES.items()}
for _k, _v in list(BRANCHES.items()):
    _cap = min(10, max(6, int(_v[3])))
    _reqs = [(r, 20 if r == "base" else None) for r, _n in _v[4]]
    BRANCHES[_k] = (_v[0], _v[1], _v[2], _cap, _reqs)
for _k, _v in list(BRANCHES.items()):
    _reqs = [(r, 20 if r == "base" else BRANCHES[r][3]) for r, _n in _v[4]]
    BRANCHES[_k] = (_v[0], _v[1], _v[2], _v[3], _reqs)

BRANCH_ALIASES = {
    "conduit of elements": "evoker_of_elements", "conduit of aether": "evoker_of_ether",
    "conduit of ether": "evoker_of_ether", "aspect of acid": "evoker_of_acid",
    "aspect of flame": "evoker_of_flames", "aspect of flames": "evoker_of_flames",
    "aspect of force": "evoker_of_force", "aspect of frost": "evoker_of_ice",
    "aspect of ice": "evoker_of_ice", "aspect of storm": "evoker_of_lightning",
    "aspect of pure arcana": "evoker_of_magic", "aspect of venom": "evoker_of_poison",
    "aspect of poison": "evoker_of_poison", "aspect of vacuum": "evoker_of_vacuum",
    "firemage": "fire_mage", "cinder shaper": "fire_mage", "stone shaper": "earth_mage",
    "gale shaper": "air_mage", "tide shaper": "water_mage", "magma shaper": "lava_mage",
    "vapor shaper": "mist_mage", "void shaper": "nether_mage", "arch evoker": "arch_evoker",
    "sorcerer of evocation": "arch_evoker",
}

# Islands of Myth listed order: branch -> [(guild_level, ability, kind)]
IOM_ORDER = {
    "evoker": [
        (1, "light", "spell"), (1, "darkness", "spell"), (2, "magic dart", "spell"),
        (3, "ceremony", "skill"), (4, "mind sponge", "spell"), (5, "essence eye", "skill"),
        (6, "spectral push", "spell"), (8, "magical economy", "skill"),
        (9, "honor of the gods", "skill"), (10, "magic blast", "spell"), (11, "fire dart", "spell"),
        (13, "determine effectiveness", "skill"), (14, "ice dart", "spell"),
        (16, "floating disc", "spell"), (16, "casting", "skill"), (16, "evocation", "skill"),
        (17, "magic wind", "spell"), (19, "channel energy", "spell"),
    ],
    "elemental": [
        (1, "light", "spell"), (1, "darkness", "spell"), (2, "magic dart", "spell"),
        (3, "ceremony", "skill"), (4, "mind sponge", "spell"), (5, "essence eye", "skill"),
        (6, "spectral push", "spell"), (8, "magical economy", "skill"),
        (9, "honor of the gods", "skill"), (10, "magic blast", "spell"), (11, "stone fist", "spell"),
        (13, "flame tongue", "spell"), (14, "determine effectiveness", "skill"),
        (15, "floating disc", "spell"), (16, "cold flesh", "spell"), (17, "casting", "skill"),
        (18, "stone rain", "spell"), (20, "stun shield", "spell"),
    ],
    "evoker_of_elements": [
        (1, "fire bolt", "spell"), (3, "ice bolt", "spell"), (5, "power bolt", "spell"),
        (6, "quick chant", "skill"), (8, "vacuum bolt", "spell"), (9, "regeneration trance", "skill"),
        (10, "high energy focus", "skill"),
    ],
    "evoker_of_ether": [
        (1, "acid arrow", "spell"), (3, "lightning arrow", "spell"), (5, "poison arrow", "spell"),
        (6, "quick chant", "skill"), (7, "magical arrow", "spell"), (8, "dispel magic", "spell"),
        (9, "focused mind", "skill"), (10, "high energy focus", "skill"),
    ],
    "evoker_of_acid": [
        (1, "acidic ray", "spell"), (1, "acid evocation", "skill"), (2, "acid focus", "skill"),
        (3, "corrosive cloud", "spell"), (4, "dissolving spray", "spell"),
    ],
    "evoker_of_flames": [
        (1, "flame strike", "spell"), (1, "fire evocation", "skill"), (2, "fire focus", "skill"),
        (3, "fire wave", "spell"), (4, "immolate", "spell"),
    ],
    "evoker_of_force": [
        (1, "hammering blow", "spell"), (1, "force evocation", "skill"), (2, "physical focus", "skill"),
        (3, "hail of stones", "spell"), (4, "concussive force", "spell"),
    ],
    "evoker_of_ice": [
        (1, "hypothermia", "spell"), (1, "cold evocation", "skill"), (2, "cold focus", "skill"),
        (3, "cone of cold", "spell"), (4, "freezing sphere", "spell"),
    ],
    "evoker_of_lightning": [
        (1, "electrocution", "spell"), (1, "lightning evocation", "skill"), (2, "electric focus", "skill"),
        (3, "chain lightning", "spell"), (4, "static discharge", "spell"),
    ],
    "evoker_of_magic": [
        (1, "breath of magic", "spell"), (1, "magic evocation", "skill"), (2, "magical focus", "skill"),
        (3, "mana storm", "spell"), (4, "magical fury", "spell"),
    ],
    "evoker_of_poison": [
        (1, "venomous bite", "spell"), (1, "poison evocation", "skill"), (2, "poison focus", "skill"),
        (3, "killing plague", "spell"), (4, "virulent strike", "spell"),
    ],
    "evoker_of_vacuum": [
        (1, "suffocating force", "spell"), (1, "vacuum evocation", "skill"), (2, "asphyxiation focus", "skill"),
        (3, "void vortex", "spell"), (4, "choking strike", "spell"),
    ],
    "arch_evoker": [
        (1, "mastery of evocation", "skill"), (3, "condition orbit", "spell"), (4, "casting efficiency", "skill"),
        (6, "prismatic spray", "spell"), (6, "estimate efficiency", "skill"), (8, "dampen magic", "spell"),
        (8, "amplify magic", "spell"), (8, "mind peace", "skill"), (10, "store spell", "spell"),
    ],
    "air_mage": [
        (1, "aura of air", "spell"), (2, "tornado", "spell"), (3, "air shield", "spell"),
        (4, "quick chant", "skill"), (7, "asphyxiate", "spell"), (7, "high energy focus", "skill"),
        (9, "mastery of air", "skill"), (10, "body of air", "spell"), (10, "revert form", "spell"),
    ],
    "earth_mage": [
        (1, "stoneskin", "spell"), (2, "sand storm", "spell"), (3, "earthstaff", "spell"),
        (4, "quick chant", "skill"), (7, "earth quake", "spell"), (7, "high energy focus", "skill"),
        (9, "mastery of earth", "skill"), (10, "body of stone", "spell"), (10, "petrify", "spell"),
        (10, "revert form", "spell"),
    ],
    "fire_mage": [
        (1, "armor of flame", "spell"), (3, "fireball", "spell"), (4, "flame blade", "spell"),
        (4, "quick chant", "skill"), (7, "immunity to fire", "spell"), (7, "high energy focus", "skill"),
        (9, "mastery of fire", "skill"), (10, "body of fire", "spell"), (10, "incinerate", "spell"),
        (10, "revert form", "spell"),
    ],
    "water_mage": [
        (1, "wild flood", "spell"), (2, "lightning bolt", "spell"), (3, "ice pick", "spell"),
        (4, "quick chant", "skill"), (6, "body of water", "spell"), (7, "revert form", "spell"),
        (7, "high energy focus", "skill"), (8, "wall of water", "spell"), (9, "freeze", "spell"),
        (9, "mastery of water", "skill"), (10, "call for storm", "spell"),
    ],
    "lava_mage": [
        (1, "summon molding gloves", "spell"), (2, "magma boulder", "spell"), (4, "create raw lava", "spell"),
        (5, "eruption", "spell"), (6, "mold lava", "skill"), (7, "wall of lava", "spell"),
        (9, "body of lava", "spell"), (10, "mastery of molding", "skill"),
    ],
    "mist_mage": [
        (1, "yellow mist", "spell"), (2, "blue mist", "spell"), (4, "black mist", "spell"),
        (4, "mist lore", "skill"), (6, "green mist", "spell"), (8, "wall of mist", "spell"),
        (9, "mist form", "spell"), (10, "solidify", "spell"),
    ],
    "nether_mage": [
        (1, "body of nether", "spell"), (1, "dispel nether energy", "spell"),
        (1, "summon elemental matter", "spell"), (1, "control elemental energy", "spell"),
        (1, "project energy blast", "spell"), (1, "estimate elemental abundance", "skill"),
        (5, "elemental strand weaving", "skill"), (6, "wall of elemental energy", "spell"),
        (8, "elemental wave blast", "spell"), (8, "mastery of elements", "skill"),
        (9, "elemental attunement", "spell"), (11, "absorb elemental energy", "spell"),
        (11, "nether body harmony", "spell"), (13, "chain elemental bolts", "spell"),
    ],
}

# Keep every branch ability reachable within the guild's 6 to 10 levels.
for _bk, _rows in IOM_ORDER.items():
    if _bk in BRANCHES:
        IOM_ORDER[_bk] = [(min(int(r[0]), BRANCHES[_bk][3]), r[1], r[2]) for r in _rows]


# Bravo aspect schools: (school damage type, efficient slow spell, area spell, fast spell)
ASPECTS = {
    "evoker_of_acid": ("acid", "acidic ray", "corrosive cloud", "dissolving spray"),
    "evoker_of_flames": ("fire", "flame strike", "fire wave", "immolate"),
    "evoker_of_force": ("physical", "hammering blow", "hail of stones", "concussive force"),
    "evoker_of_ice": ("cold", "hypothermia", "cone of cold", "freezing sphere"),
    "evoker_of_lightning": ("lightning", "electrocution", "chain lightning", "static discharge"),
    "evoker_of_magic": ("magical", "breath of magic", "mana storm", "magical fury"),
    "evoker_of_poison": ("poison", "venomous bite", "killing plague", "virulent strike"),
    "evoker_of_vacuum": ("vacuum", "suffocating force", "void vortex", "choking strike"),
}

SCHOOL_OF = {}
TEMPO_OF = {}
for _b, (_school, _slow, _area, _fast) in ASPECTS.items():
    for _s, _t in ((_slow, "slow"), (_area, "area"), (_fast, "fast")):
        SCHOOL_OF[_s] = _school
        TEMPO_OF[_s] = _t
SCHOOL_OF.update({
    "fire dart": "fire", "fire bolt": "fire", "flame tongue": "fire", "flame blade": "fire",
    "incinerate": "fire", "magma boulder": "fire", "eruption": "fire",
    "ice dart": "cold", "ice bolt": "cold", "cold flesh": "cold", "ice pick": "cold",
    "acid arrow": "acid", "green mist": "acid", "poison arrow": "poison", "black mist": "poison",
    "lightning arrow": "lightning", "lightning bolt": "lightning", "call for storm": "lightning",
    "magical arrow": "magical", "magic dart": "magical", "magic blast": "magical",
    "power bolt": "physical", "spectral push": "physical", "stone fist": "physical",
    "stone rain": "physical", "sand storm": "physical", "earth quake": "physical",
    "vacuum bolt": "vacuum", "asphyxiate": "vacuum", "tornado": "physical", "fireball": "fire",
    "wild flood": "cold", "magic wind": "magical", "prismatic spray": "prismatic",
})

# Cast tempo in rounds. Slow cheap blasts take longer; fast blasts cost more SP.
CAST_ROUNDS = {}
for _s, _t in TEMPO_OF.items():
    CAST_ROUNDS[_s] = {"slow": 4, "area": 4, "fast": 1}[_t]
CAST_ROUNDS.update({"eruption": 5, "call for storm": 4, "magic wind": 3, "chain elemental bolts": 4})

DAMAGE_TYPES = ("fire", "cold", "acid", "lightning", "poison", "magical", "physical", "vacuum")

# ------------------------------------------------------------------ prose pools (literary deadpan)
EVOKE_LINES = (
    "The air agrees to burn, mostly out of politeness.",
    "You finish the syllables and the room takes notes.",
    "Magic arrives on schedule, which is suspicious but welcome.",
    "Something bright leaves your hands and declines to explain itself.",
    "The spell lands with the confidence of a bill collector.",
    "You pronounce the last word carefully. It works anyway.",
    "A tidy burst of power, filed under unavoidable.",
    "The target learns a small lesson about standing still.",
    "Your amulet hums like a kettle that has opinions.",
    "The weave holds. You try not to look surprised.",
    "Energy crosses the room faster than an apology.",
    "You gesture once. The gesture is taken seriously.",
    "The spell is brief, bright, and entirely uninterested in mercy.",
    "A line of force draws itself between you and the problem.",
    "You release the chant, and the chant releases everything else.",
    "The magic behaves, which is more than can be said for most things.",
    "Light bends around your fingers and then gets to work.",
    "You cast as if the outcome were already written down.",
    "The target is struck by a well-reasoned argument made of fire.",
    "Power gathers, departs, and leaves a faint smell of certainty.",
    "You complete the spell with the calm of a clerk stamping forms.",
    "The blast is precise. The aftermath is someone else's paperwork.",
)

ELEMENT_LINES = (
    "The stone remembers it used to be angry.",
    "A draft crosses the room with somewhere better to be.",
    "The floor shifts its weight and chooses a side.",
    "Water arrives without being invited and stays anyway.",
    "Fire takes the hint and spreads it around.",
    "The elements cooperate, grudgingly, like old neighbours.",
    "You ask the ground for a favour. It grants it loudly.",
    "Mist gathers with the patience of weather.",
    "The air thickens into something with opinions.",
    "Lava considers the request and finds it reasonable.",
    "A rumble passes underfoot, looking for a target.",
    "The wind picks up a handful of grit and throws it.",
    "Frost sketches a pattern and then fills it in.",
    "The room smells briefly of rain on hot rock.",
    "You borrow a piece of the world and return it as damage.",
    "Stone, flame and weather hold a short meeting.",
    "The elements answer in their usual blunt dialect.",
    "Something old in the ground turns over and strikes.",
    "The spell smells of wet earth and hot iron.",
    "Nature, consulted, gives a firm and painful reply.",
    "The walls sweat a little. Nobody mentions it.",
    "You let the elements do the shouting.",
)

AMULET_LINES = (
    "Your spell surges into a huge blast of power as magical energy is poured from your amulet into the spell!",
    "The prismatic amulet brightens and lends the spell its stored temper.",
    "Your amulet gives a small, satisfied pulse, and the spell grows teeth.",
    "Light from the amulet folds into the spell on its way out.",
    "The amulet spends a little of itself, and the spell spends the rest.",
    "A prismatic flicker runs down your arm and into the spell.",
    "Your amulet decides this spell deserves a second helping.",
    "The stored charge leaps from the amulet like a spark from flint.",
    "Your amulet brightens briefly, pleased with its own contribution.",
    "The amulet adds its voice to the spell, and the spell gets louder.",
    "Prismatic light spills from the amulet into the weave.",
    "The amulet hums once, and the spell leaves heavier than it arrived.",
    "Your amulet lends the spell a colour it did not have before.",
    "The charge in your amulet finds the spell and joins it.",
    "A thread of stored power slips from the amulet into the blast.",
    "Your amulet flares, then settles back to a patient glow.",
    "The amulet contributes, as amulets of ambition tend to do.",
    "Stored magic leaves the amulet and rides the spell outward.",
    "Your amulet pays its share of the spell, with interest.",
    "The prismatic amulet flashes, and the target feels the difference.",
    "Your amulet offers its reserves, and the spell accepts.",
    "A bright bead of power drops from the amulet into the spell.",
)

MIST_LINES = (
    "Your body loosens into drifting mist.",
    "You thin out until the torchlight passes through you.",
    "Your edges forget where they were.",
    "You become weather, briefly and on purpose.",
    "The mist takes your shape and then improves on it.",
    "Your hands fade first, which is always unsettling.",
    "You dissolve politely, leaving your boots behind.",
    "The fog accepts you as one of its own.",
    "You spread out into a pale, patient cloud.",
    "Your outline gives up and drifts.",
    "Mist fills the space where you were standing.",
    "You become difficult to hit and harder to describe.",
    "The air around you thickens into you.",
    "You let go of being solid. It is a relief.",
    "Your form turns to vapour with a faint sigh.",
    "You drift, and the floor stops mattering.",
    "The mist wears you like a borrowed coat.",
    "You fade until only your intentions remain visible.",
    "Your body becomes a rumour told by fog.",
    "You slip into mist, and the mist slips into you.",
    "Solid things fall through you with mild embarrassment.",
    "You are mist now. The room adjusts.",
)


def pick(pool):
    return random.choice(pool)


# ------------------------------------------------------------------ registration
_REGISTERED = False


def _spec(kind, style, cost, low, high, desc, element="", rounds=None):
    d = {
        "kind": kind, "origin": "main", "style": style, "cost": cost, "low": low, "high": high,
        "chant": "arcanum veritas", "flourish": "Arcane power gathers around your hands!",
        "element": element, "desc": desc, "aliases": [], "mage_deep": True,
    }
    if rounds:
        d["cast_rounds"] = rounds
    return d


def _ability_table():
    S, K = "spell", "skill"
    t = {}
    util = lambda desc, cost=6: _spec(S, "utility", cost, 0, 0, desc)
    buff = lambda desc, cost=8: _spec(S, "buff", cost, 0, 0, desc)
    ward = lambda desc, cost=8: _spec(S, "ward", cost, 0, 0, desc)
    skill = lambda desc: _spec(K, "passive", 0, 0, 0, desc)
    atk = lambda desc, cost, low, high, el: _spec(S, "attack", cost, low, high, desc, el)
    aoe = lambda desc, cost, low, high, el: _spec(S, "aoe", cost, low, high, desc, el)

    t["darkness"] = util("Snuff the light in the room for a short while.", 3)
    t["ceremony"] = skill("Honour the gods of magic so your next spell is surer.")
    t["essence eye"] = skill("Sense how long your own spells take to form.")
    t["magical economy"] = skill("Lose fewer spell points when a spell fails.")
    t["honor of the gods"] = skill("Slowly restore health through divine favour.")
    t["determine effectiveness"] = skill("Study a monster and read how each damage type affects it.")
    t["casting"] = skill("Fail fewer spells.")
    t["evocation"] = skill("Strengthen evocation blasts.")
    t["spectral push"] = atk("Shove a target with a fist of invisible force.", 7, 9, 14, "physical")
    t["fire dart"] = atk("Flick a small dart of fire at one target.", 6, 9, 14, "fire")
    t["ice dart"] = atk("Flick a small dart of ice at one target.", 6, 9, 14, "cold")
    t["floating disc"] = util("Conjure a floating disc that carries extra weight.", 8)
    t["magic wind"] = aoe("Sweep every opponent here with a howling magical wind.", 18, 14, 22, "magical")
    t["stone fist"] = atk("Strike one target with a fist of packed stone.", 6, 9, 14, "physical")
    t["flame tongue"] = atk("Lash one target with a tongue of flame.", 6, 9, 14, "fire")
    t["cold flesh"] = atk("Chill one target to the bone.", 6, 9, 14, "cold")
    t["stone rain"] = aoe("Drop a rain of stones on every enemy here.", 11, 11, 17, "physical")
    t["stun shield"] = ward("Raise a crackling shield that can stun attackers.", 10)

    t["fire bolt"] = atk("Hurl a bolt of fire at one target.", 11, 16, 24, "fire")
    t["ice bolt"] = atk("Hurl a bolt of ice at one target.", 11, 16, 24, "cold")
    t["power bolt"] = atk("Hurl a bolt of raw force at one target.", 11, 16, 24, "physical")
    t["vacuum bolt"] = atk("Tear the air from around one target.", 11, 16, 24, "vacuum")
    t["regeneration trance"] = skill("Sink into a trance that restores spell points faster.")
    t["high energy focus"] = skill("Strengthen all your offensive spells.")
    t["acid arrow"] = atk("Loose an arrow of hissing acid at one target.", 11, 16, 24, "acid")
    t["lightning arrow"] = atk("Loose an arrow of lightning at one target.", 11, 16, 24, "lightning")
    t["poison arrow"] = atk("Loose an arrow of venom at one target.", 11, 16, 24, "poison")
    t["magical arrow"] = atk("Loose an arrow of pure magic at one target.", 11, 16, 24, "magical")
    t["dispel magic"] = util("Strip magical effects from a target.", 10)
    t["focused mind"] = skill("Sharpen your grasp of magic, at the cost of endurance.")

    for b, (school, slow, area, fast) in ASPECTS.items():
        t[slow] = atk("Slow, cheap %s blast for long fights." % school, 14, 26, 38, school)
        t[area] = aoe("Huge %s blast across every enemy here." % school, 36, 30, 44, school)
        t[fast] = atk("Fast, expensive %s blast for dangerous fights." % school, 24, 27, 39, school)
        for ab, lvl, kind in IOM_ORDER[b]:
            if kind == "skill":
                t[ab] = skill("Focus your amulet or mastery on %s magic." % school)
    # Existing shared spells keep their definitions; tempo is applied at cast time.

    t["mastery of evocation"] = skill("Deepen every evocation blast.")
    t["condition orbit"] = util("Scout the rooms next to this one.", 8)
    t["casting efficiency"] = skill("Make your blasts cheaper.")
    t["prismatic spray"] = atk("Spray every school you know at one target, stronger for each school.", 16, 22, 32, "prismatic")
    t["estimate efficiency"] = skill("Read a monster's resistances on a fine scale.")
    t["dampen magic"] = util("Dampen magic on a target, lowering damage and healing alike.", 12)
    t["amplify magic"] = util("Amplify magic on a target, raising damage and healing alike.", 12)
    t["mind peace"] = skill("Calm your mind so spell points return faster.")
    t["store spell"] = util("Store one spell in your amulet, or release the stored spell.", 10)

    t["aura of air"] = ward("Wrap yourself in a moving aura of air.", 7)
    t["tornado"] = aoe("Spin a cheap tornado through every enemy here.", 9, 10, 16, "physical")
    t["asphyxiate"] = atk("Steal the breath from one target.", 10, 15, 23, "vacuum")
    t["revert form"] = util("Leave your elemental body form.", 2)
    t["stoneskin"] = ward("Harden your skin to stone for a short while.", 7)
    t["sand storm"] = aoe("Scour every enemy here with driven sand.", 10, 11, 17, "physical")
    t["earthstaff"] = util("Conjure a staff of living earth.", 9)
    t["earth quake"] = aoe("Shake the ground under every enemy here.", 12, 13, 20, "physical")
    t["body of stone"] = buff("Turn your body to stone: tougher, stronger, harder to move.", 12)
    t["petrify"] = atk("Turn a weakened target to stone outright.", 18, 20, 30, "physical")
    t["armor of flame"] = ward("Clothe yourself in armour of flame.", 7)
    t["fireball"] = aoe("Burst a fireball over every enemy here, sparing your party.", 11, 12, 19, "fire")
    t["immunity to fire"] = ward("Make yourself or an ally immune to fire for a while.", 9)
    t["incinerate"] = atk("Burn one target from the inside.", 14, 22, 32, "fire")
    t["wild flood"] = aoe("Flood the room around every enemy here.", 10, 11, 17, "cold")
    t["ice pick"] = util("Conjure a pick of solid ice.", 9)
    t["body of water"] = buff("Turn your body to flowing water.", 12)
    t["wall of water"] = ward("Raise an immovable wall of water in this room.", 12)
    t["freeze"] = util("Freeze a target in place and cancel its current action.", 10)
    t["call for storm"] = aoe("Call a long storm down on every enemy here. It can bite back.", 26, 30, 44, "lightning")
    t["summon molding gloves"] = util("Conjure gloves that can shape raw lava.", 6)
    t["create raw lava"] = util("Draw raw lava out of the ground. It can leave you drained.", 14)
    t["mold lava"] = skill("Mold raw lava into armour that lasts until the realm reboots.")
    t["eruption"] = aoe("Split the ground and erupt lava over every enemy here.", 34, 40, 58, "fire")
    t["wall of lava"] = ward("Raise a wall of lava in this room.", 14)
    t["body of lava"] = buff("Turn your body to slow, burning lava.", 14)
    t["mastery of molding"] = skill("Mold better lava armour.")
    t["yellow mist"] = aoe("Fill the room with yellow mist that smothers casting.", 10, 4, 8, "magical")
    t["blue mist"] = aoe("Fill the room with blue mist that hampers physical blows.", 10, 4, 8, "cold")
    t["green mist"] = aoe("Fill the room with burning green mist.", 12, 12, 18, "acid")
    t["mist lore"] = skill("Understand the moods of mist.")
    t["wall of mist"] = ward("Raise a wall of mist in this room.", 10)
    t["mist form"] = buff("Become mist: no gear but conjured items, nearly immune to blows.", 16)
    t["solidify"] = util("Leave mist form and become solid again.", 2)
    t["body of nether"] = buff("Turn your body to nether and open the nether meter.", 16)
    t["dispel nether energy"] = util("Safely vent stored nether energy.", 4)
    t["summon elemental matter"] = util("Draw elemental matter into your nether body.", 12)
    t["control elemental energy"] = buff("Keep stored nether energy under control.", 8)
    t["project energy blast"] = atk("Blast one target with stored nether energy.", 10, 24, 36, "magical")
    t["estimate elemental abundance"] = skill("Read how much nether energy you hold.")
    t["elemental strand weaving"] = skill("Weave elemental strands into steadier nether energy.")
    t["wall of elemental energy"] = ward("Raise a wall of elemental energy in this room.", 14)
    t["elemental wave blast"] = aoe("Send a wave of nether energy over every enemy here.", 20, 28, 40, "magical")
    t["mastery of elements"] = skill("Master all four elements as one.")
    t["elemental attunement"] = util("Attune your nether energy to a target.", 8)
    t["absorb elemental energy"] = util("Absorb elemental energy from around you.", 6)
    t["nether body harmony"] = _spec(S, "heal", 12, 20, 30, "Heal yourself with balanced nether energy.")
    for k, r in CAST_ROUNDS.items():
        if k in t:
            t[k]["cast_rounds"] = r
    return t


MAGE_ABILITIES = _ability_table()

# Abilities that already existed keep their old definitions.
KEEP_EXISTING = {
    "light", "magic dart", "mind sponge", "magic blast", "quick chant", "channel energy",
    "corrosive cloud", "dissolving spray", "fire wave", "concussive force", "cone of cold",
    "chain lightning", "breath of magic", "air shield", "body of air", "flame blade",
    "body of fire", "lightning bolt", "magma boulder", "black mist", "chain elemental bolts",
}


def register():
    """Add the Mage abilities to world.guilds and world.spells (idempotent)."""
    global _REGISTERED
    from world import guilds as G

    for key, spec in MAGE_ABILITIES.items():
        if key in KEEP_EXISTING and key in G.ALL_ABILITIES:
            continue
        if key in G.ALL_ABILITIES and not G.ALL_ABILITIES[key].get("mage_deep"):
            continue
        G.ALL_ABILITIES[key] = dict(spec)
        if hasattr(G, "ABILITIES"):
            G.ABILITIES[key] = dict(spec)
        if key not in G.ALL_ABILITY_ORDER:
            G.ALL_ABILITY_ORDER.append(key)
        G.ABILITY_ALIASES.setdefault(key, key)
    # Tempo for existing shared aspect spells.
    import sys
    sp = sys.modules.get("world.spells")
    if sp is not None:
        for key, spec in MAGE_ABILITIES.items():
            if key in KEEP_EXISTING and key in sp.SPELLS:
                continue
            if spec["kind"] != "spell":
                continue
            if key in sp.SPELLS and not G.ALL_ABILITIES.get(key, {}).get("mage_deep"):
                continue
            ab = G.ALL_ABILITIES[key]
            sp.SPELLS[key] = {
                "name": key, "aliases": list(ab.get("aliases", [])), "cost": int(ab.get("cost", 6)),
                "kind": ab.get("style", "attack"), "low": int(ab.get("low", 8)), "high": int(ab.get("high", 14)),
                "chant": __import__("world.chant_data", fromlist=["words"]).words(key),
                "flourish": ab.get("flourish", "Arcane power gathers around your hands!"),
                "origin": ab.get("origin", "main"), "element": ab.get("element", ""), "desc": ab["desc"],
                "instant": bool(ab.get("instant", False)), "outdoors_only": False,
            }
            if key not in sp.SPELL_ORDER:
                sp.SPELL_ORDER.append(key)
    _REGISTERED = True


def tempo_rounds(key):
    return CAST_ROUNDS.get(key)


# ------------------------------------------------------------------ guild identity
def _cls(char):
    try:
        from world import prestige
        return prestige.char_class(char)
    except Exception:
        return getattr(char.db, "char_class", None)


def base_side(char):
    """'evoker', 'elemental' or None for the character's Mage side."""
    cls = _cls(char)
    mains = list(getattr(char.db, "main_guilds", None) or [])
    names = [cls] + mains
    if "Stormbinder" in names and cls == "Stormbinder":
        return "elemental"
    if cls in ("Arcane Evoker", "Mage"):
        return "evoker"
    if "Stormbinder" in names:
        return "elemental"
    return None


def is_mage(char):
    return base_side(char) is not None


def base_level(char):
    side = base_side(char)
    if not side:
        return 0
    guild = "Arcane Evoker" if side == "evoker" else "Stormbinder"
    try:
        from world import guild_menu as GM
        lvl = GM.guild_level_of(char, guild)
    except Exception:
        lvl = 0
    return int(lvl or 0)


def branch_levels(char):
    raw = getattr(char.db, "sub_guild_levels", None) or {}
    out = {}
    try:
        items = dict(raw).items()
    except Exception:
        items = []
    for k, v in items:
        kk = resolve_branch(k) or str(k)
        try:
            out[kk] = max(out.get(kk, 0), int(v or 0))
        except Exception:
            pass
    for s in list(getattr(char.db, "sub_guilds", None) or []):
        kk = resolve_branch(s)
        if kk and out.get(kk, 0) < 1:
            out[kk] = 1
    return out


def resolve_branch(text):
    t = " ".join(str(text or "").strip().lower().replace("_", " ").split())
    if not t:
        return None
    if t.replace(" ", "_") in BRANCHES:
        return t.replace(" ", "_")
    if t in BRANCH_ALIASES:
        return BRANCH_ALIASES[t]
    hits = [k for k, v in BRANCHES.items() if v[0].lower().startswith(t)]
    if len(hits) == 1:
        return hits[0]
    hits = [k for k, v in BRANCHES.items() if t in v[0].lower()]
    return hits[0] if len(hits) == 1 else None


def branch_level(char, key):
    return branch_levels(char).get(key, 0)


def is_sorcerer(char):
    """HOLM Sorcerer keeps its existing requirement: both Mage trees maxed."""
    if branch_level(char, "sorcerer") > 0:
        return True
    try:
        from world import guild_trees_200 as T
        lv = T._char_subguild_levels(char)
        if lv.get("sorcerer", 0) > 0:
            return True
    except Exception:
        pass
    names = [str(x).lower() for x in list(getattr(char.db, "sub_guilds", None) or [])]
    if "sorcerer" in names:
        return True
    try:
        from world import guild_trees_200 as T
        return T.is_tree_maxed(char, "evoker") and T.is_tree_maxed(char, "elemental")
    except Exception:
        return False


def known_branch_abilities(char):
    out = []
    levels = branch_levels(char)
    for b, lvl in levels.items():
        for gl, ab, kind in IOM_ORDER.get(b, []):
            if gl <= lvl and ab not in out:
                out.append(ab)
    if is_sorcerer(char) and base_side(char):
        # Sorcerer keeps the stored-spell trick.
        for ab in ("store spell", "prismatic spray", "estimate efficiency"):
            if ab not in out:
                out.append(ab)
    return out


# ------------------------------------------------------------------ branch join and advance
def _req_met(char, req):
    what, need = req
    if what == "base":
        return base_level(char) >= need
    return branch_level(char, what) >= need


def _req_text(req):
    what, need = req
    if what == "base":
        return "Guild Level %d in your Mage guild" % need
    return "%s level %d" % (BRANCHES[what][0], need)


def branches_text(char):
    side = base_side(char)
    if not side:
        return "Only a Mage follows Evoker or Elemental branches."
    lines = ["Mage branches (%s):" % ("Evoker" if side == "evoker" else "Elemental")]
    levels = branch_levels(char)
    for k, (name, tree, tier, cap, reqs) in BRANCHES.items():
        if tree != side:
            continue
        lvl = levels.get(k, 0)
        if lvl:
            lines.append("  %s: level %d/%d" % (name, lvl, cap))
        else:
            ok = all(_req_met(char, r) for r in reqs)
            need = ", ".join(_req_text(r) for r in reqs)
            if k == "arch_evoker":
                middle = [m for m, v in BRANCHES.items() if v[1] == "evoker" and v[2] == "bravo"]
                ok = ok and any(branch_level(char, m) >= BRANCHES[m][3] for m in middle)
                need += " and one maxed Evoker aspect"
            lines.append("  %s: %s (needs %s)" % (name, "open" if ok else "locked", need))
    if side == "evoker":
        lines.append("  Sorcerer: %s" % ("joined" if is_sorcerer(char) else "after maxing Arcane Evoker and Stormbinder"))
    lines.append("Join with: join branch <name>. Advance with: advance branch <name>.")
    return "\n".join(lines)


def join_branch(char, text):
    side = base_side(char)
    if not side:
        return "Only a Mage joins Evoker or Elemental branches."
    key = resolve_branch(text)
    if not key:
        return "Which branch? Type branches to see them."
    name, tree, tier, cap, reqs = BRANCHES[key]
    if tree != side:
        return "%s belongs to the %s side of Mage." % (name, "Evoker" if tree == "evoker" else "Elemental")
    if branch_level(char, key) > 0:
        return "You already belong to %s." % name
    missing = [_req_text(r) for r in reqs if not _req_met(char, r)]
    if key == "arch_evoker":
        middle = [k for k, v in BRANCHES.items() if v[1] == "evoker" and v[2] == "bravo"]
        if not any(branch_level(char, k) >= BRANCHES[k][3] for k in middle):
            missing.append("one maxed Evoker aspect")
    if missing:
        return "%s needs %s first." % (name, " and ".join(missing))
    if key == "mist_mage":
        pass
    levels = dict(getattr(char.db, "sub_guild_levels", None) or {})
    levels[key] = 1
    char.db.sub_guild_levels = levels
    subs = list(getattr(char.db, "sub_guilds", None) or [])
    if name not in subs:
        subs.append(name)
    char.db.sub_guilds = subs
    fresh = [ab for gl, ab, kind in IOM_ORDER.get(key, []) if gl <= 1]
    msg = "|gYou join %s at level 1.|n" % name
    if fresh:
        msg += "\n|cYou learn: %s.|n" % ", ".join(fresh)
    if key == "mist_mage":
        msg += "\nMist Mages wear no equipment. Only conjured elemental items stay on you."
        try:
            from world import extreme_classes
            extreme_classes.strip_mist_mage_equipment(char)
        except Exception:
            pass
    return msg


def _slot(char, tree):
    try:
        from world import guild_trees_200 as T
        return T.tree_slot_for(char, tree)
    except Exception:
        return 1


def branch_cost(char, key, target):
    from world import guild_trees_200 as T
    tree = BRANCHES[key][1]
    try:
        return int(T.guild_level_xp_cost(key, target, tree_slot=_slot(char, tree)))
    except Exception:
        return 1_000_000 * target


def advance_branch(char, text):
    key = resolve_branch(text)
    if not key:
        return "Advance which branch? Type branches to see them."
    name, tree, tier, cap, reqs = BRANCHES[key]
    lvl = branch_level(char, key)
    if lvl <= 0:
        return "You have not joined %s. Type join branch %s." % (name, name.lower())
    if lvl >= cap:
        return "You are already level %d in %s." % (cap, name)
    nxt = lvl + 1
    if int(getattr(char.db, "level", 1) or 1) < nxt:
        return "Reach Character Level %d before advancing %s to level %d." % (nxt, name, nxt)
    need = branch_cost(char, key, nxt)
    xp = int(getattr(char.db, "xp", 0) or 0)
    if xp < need:
        return "You still need %d more experience to advance %s to level %d." % (need - xp, name, nxt)
    char.db.xp = xp - need
    levels = dict(getattr(char.db, "sub_guild_levels", None) or {})
    levels[key] = nxt
    char.db.sub_guild_levels = levels
    fresh = [ab for gl, ab, kind in IOM_ORDER.get(key, []) if gl == nxt]
    msg = "You advance to level %d in %s (%d experience spent)." % (nxt, name, need)
    if fresh:
        msg += "\n|cYou learn: %s.|n" % ", ".join(fresh)
    return msg


def branch_abilities_text(char, text):
    key = resolve_branch(text)
    if not key:
        return "Which branch? Type branches to see them."
    lvl = branch_level(char, key)
    lines = ["%s, in the order they are learned:" % BRANCHES[key][0]]
    for gl, ab, kind in IOM_ORDER.get(key, []):
        mark = "*" if gl <= lvl else " "
        lines.append(" %s %2d  %s (%s)" % (mark, gl, ab, kind))
    return "\n".join(lines)


# ------------------------------------------------------------------ buffs (Evennia contrib.rpg.buffs)
FORM_SECONDS = 12 * 6      # about 12 combat rounds
WALL_SECONDS = 10 * 6
AMP_SECONDS = 8 * 6

_BUFF_CLASSES = {}


def _buff_class(key, name):
    if key in _BUFF_CLASSES:
        return _BUFF_CLASSES[key]
    from evennia.contrib.rpg.buffs import BaseBuff

    cls = type("MageBuff_" + key.replace(" ", "_"), (BaseBuff,), {"key": key, "name": name, "duration": FORM_SECONDS})
    _BUFF_CLASSES[key] = cls
    return cls


def _buffs(char):
    from world.evennia_systems import buffs_of
    return buffs_of(char)


def add_buff(char, key, name, seconds):
    try:
        h = _buffs(char)
        if h.has(key):
            h.remove(key)
        h.add(_buff_class(key, name), duration=seconds)
        return True
    except Exception:
        return False


def has_buff(char, key):
    try:
        return bool(_buffs(char).has(key))
    except Exception:
        return False


def remove_buff(char, key):
    try:
        h = _buffs(char)
        if h.has(key):
            h.remove(key)
    except Exception:
        pass


FORMS = {
    "body of fire": ("fire", "Body of fire"),
    "body of stone": ("stone", "Body of stone"),
    "body of air": ("air", "Body of air"),
    "body of water": ("water", "Body of water"),
    "body of lava": ("lava", "Body of lava"),
    "body of nether": ("nether", "Body of nether"),
}
WALLS = {
    "wall of water": "Wall of water",
    "wall of lava": "Wall of lava",
    "wall of mist": "Wall of mist",
    "wall of elemental energy": "Wall of elemental energy",
}
DEFENCES = {
    "stun shield": "Stun shield", "stoneskin": "Stoneskin", "armor of flame": "Armor of flame",
    "air shield": "Air shield", "aura of air": "Aura of air", "immunity to fire": "Immunity to fire",
}


def current_form(char):
    for key, (form, name) in FORMS.items():
        if has_buff(char, "mage_" + key.replace(" ", "_")):
            return form
    return None


def active_walls(room):
    if room is None:
        return []
    out = []
    now = time.time()
    walls = dict(getattr(room.db, "mage_walls", None) or {})
    changed = False
    for k, until in list(walls.items()):
        if float(until or 0) <= now:
            walls.pop(k, None)
            changed = True
        else:
            out.append(k)
    if changed:
        room.db.mage_walls = walls
    return out


# ------------------------------------------------------------------ conjured items
CONJURED = {
    "flame blade": ("a conjured flame blade", "weapon", {"damage_bonus": 6}),
    "earthstaff": ("a conjured earthstaff", "weapon", {"damage_bonus": 4, "ac_bonus": 3}),
    "ice pick": ("a conjured ice pick", "weapon", {"damage_bonus": 5}),
    "summon molding gloves": ("conjured molding gloves", "hands", {"ac_bonus": 1}),
    "summon elemental matter": ("a shard of conjured elemental matter", "weapon", {"damage_bonus": 7}),
}


def is_conjured(item):
    try:
        return bool(getattr(item.db, "conjured", False)) or bool(getattr(item.db, "usable_in_mist_form", False))
    except Exception:
        return False


def conjure(char, key):
    from evennia.utils.create import create_object

    name, slot, stats = CONJURED[key]
    for obj in list(char.contents):
        if getattr(obj.db, "conjured", False) and obj.key == name:
            return "You already carry %s." % name
    item = create_object("typeclasses.items.GameItem", key=name, location=char)
    item.db.conjured = True
    item.db.usable_in_mist_form = True
    item.db.reboot_bound = True
    item.db.slot = slot
    item.db.item_slot = slot
    for k, v in stats.items():
        setattr(item.db, k, v)
    item.db.desc = "%s. It lasts until the realm reboots, and a Mist Mage may use it." % name.capitalize()
    return "You shape %s out of raw element. It settles into your hands." % name


# ------------------------------------------------------------------ resistance study
def _res_map(monster):
    """Damage type -> multiplier for this monster (below 1 resists, above 1 vulnerable)."""
    out = {t: 1.0 for t in DAMAGE_TYPES}
    resists = getattr(monster.db, "resistances", None)
    vulns = getattr(monster.db, "vulnerabilities", None)
    if isinstance(resists, dict):
        for k, v in resists.items():
            if k in out:
                try:
                    out[k] *= max(0.1, 1.0 - float(v))
                except Exception:
                    pass
    else:
        for k in list(resists or []):
            k = str(k).lower()
            if k in out:
                out[k] *= 0.65
            if k == "electric" and "lightning" in out:
                out["lightning"] *= 0.65
    if isinstance(vulns, dict):
        for k, v in vulns.items():
            if k in out:
                try:
                    out[k] *= float(v)
                except Exception:
                    pass
    else:
        for k in list(vulns or []):
            k = str(k).lower()
            if k in out:
                out[k] *= 1.35
    dres = getattr(monster.db, "darwin_resist", None)
    if hasattr(dres, "items"):
        for k, v in dict(dres).items():
            kk = "lightning" if k in ("electric", "lightning") else k
            if kk in out:
                try:
                    out[kk] *= max(0.2, 1.0 - float(v) / 100.0 if float(v) > 1 else 1.0 - float(v))
                except Exception:
                    pass
    try:
        from world import monster_grading
        mres = monster_grading.area_magic_resist(monster)
        if mres > 0:
            for k in out:
                if k != "physical":
                    out[k] *= (1.0 - mres)
    except Exception:
        pass
    vuln_until = getattr(monster.db, "mage_vulnerable", None) or {}
    if isinstance(vuln_until, dict):
        now = time.time()
        for k, pair in vuln_until.items():
            try:
                mult, until = pair
                if float(until) > now and k in out:
                    out[k] *= float(mult)
            except Exception:
                pass
    return out


def _word(mult, fine=False):
    if fine:
        if mult <= 0.05:
            return "no effect"
        return "%d%%" % int(round(mult * 100))
    if mult <= 0.05:
        return "none"
    if mult <= 0.7:
        return "small"
    if mult < 0.9:
        return "fair"
    if mult <= 1.1:
        return "full"
    return "weak spot"


def study(char, monster, fine=False):
    res = _res_map(monster)
    name = getattr(monster.db, "short_name", None) or monster.key
    parts = ["%s: %s" % (t, _word(res[t], fine)) for t in DAMAGE_TYPES]
    lines = ["You study %s." % name, ", ".join(parts[:4]), ", ".join(parts[4:])]
    best = max(DAMAGE_TYPES, key=lambda t: res[t])
    worst = min(DAMAGE_TYPES, key=lambda t: res[t])
    if res[best] > res[worst]:
        lines.append("Best school: %s. Worst: %s." % (best, worst))
    else:
        lines.append("Every school reads about the same.")
    kit = getattr(monster.db, "guild_kit", None) or getattr(monster.db, "reboot_guild", None)
    if kit:
        lines.append("Guild kit this reboot: %s." % kit)
    return "\n".join(lines)


def _find_monster(char, text):
    from world import spells
    target, err, pool = spells._resolve_monster(char, text or "")
    if target is None and not text:
        cur = getattr(char.ndb, "combat_target", None)
        if cur is not None:
            target = cur
        elif len(pool) == 1:
            target = pool[0]
    return target


# ------------------------------------------------------------------ amulet
AMULET_MAX = 5


def amulet_charge(char):
    return max(0, min(AMULET_MAX, int(getattr(char.db, "mage_amulet_charge", 0) or 0)))


def amulet_focus(char):
    return getattr(char.db, "mage_amulet_focus", None) or None


def charge_amulet(char):
    c = amulet_charge(char)
    if c >= AMULET_MAX:
        return "Your prismatic amulet is already fully charged (%d/%d)." % (c, AMULET_MAX)
    char.db.mage_amulet_charge = c + 1
    return "You channel energy into your prismatic amulet. Charge: %d/%d." % (c + 1, AMULET_MAX)


FOCUS_WORDS = {
    "acid": "acid", "fire": "fire", "flame": "fire", "flames": "fire", "cold": "cold", "ice": "cold",
    "lightning": "lightning", "electric": "lightning", "poison": "poison", "magic": "magical",
    "magical": "magical", "physical": "physical", "force": "physical", "vacuum": "vacuum",
    "asphyxiation": "vacuum", "none": None, "clear": None,
}


def focus_amulet(char, word):
    w = (word or "").strip().lower()
    if w not in FOCUS_WORDS:
        return "Focus the amulet on which school? acid, fire, cold, lightning, poison, magic, force or vacuum."
    school = FOCUS_WORDS[w]
    sp = int(getattr(char.db, "sp", 0) or 0)
    if school is None:
        char.db.mage_amulet_focus = None
        return "Your prismatic amulet loses its focus and shines plain white."
    if sp < 20:
        return "Focusing the amulet costs 20 SP. You have %d." % sp
    char.db.sp = sp - 20
    char.db.mage_amulet_focus = school
    return "You focus your prismatic amulet on %s. Matching blasts now carry its bite." % school


def stored_spell(char):
    return getattr(char.db, "mage_stored_spell", None) or None


def store_or_release(char, text):
    from world import prestige, spells

    text = (text or "").strip().lower()
    if text.startswith("with "):
        text = text[5:].strip()
    stored = stored_spell(char)
    if not text or text in ("release", "release spell"):
        if not stored:
            return "Your amulet holds no stored spell. Store one with: cast store spell with <spell>."
        if stored not in spells.SPELLS:
            char.db.mage_stored_spell = None
            return "The stored spell has faded from your amulet."
        char.db.mage_stored_spell = None
        spec = dict(spells.SPELLS[stored])
        char.msg("Your amulet releases %s at once, without a chant." % stored)
        char.ndb.mage_released = True
        try:
            spells._dispatch(char, stored, spec, "")
        finally:
            char.ndb.mage_released = False
        return None
    key, _rest = spells.find_spell(text.split())
    if key is None or key == "store spell":
        return "Store which spell? Use: cast store spell with <spell>."
    if not prestige.knows(char, key):
        return "You do not know %s, so you cannot store it." % key
    spec = spells.SPELLS[key]
    if spec["kind"] not in ("attack", "aoe", "drain"):
        return "Only damaging spells can be stored in the amulet."
    if stored:
        return "Your amulet already holds %s. Release it first." % stored
    char.db.mage_stored_spell = key
    return "You fold %s into your prismatic amulet. It waits there for release." % key


# ------------------------------------------------------------------ nether meter
NETHER_MAX = 100
NETHER_WARN = 80


def nether(char):
    return max(0, int(getattr(char.db, "mage_nether", 0) or 0))


def nether_text(char):
    n = nether(char)
    state = "calm"
    if n > NETHER_MAX:
        state = "overflowing"
    elif n >= NETHER_WARN:
        state = "strained"
    elif n < 20:
        state = "thin"
    ctrl = "controlled" if has_buff(char, "mage_control_elemental_energy") else "uncontrolled"
    return "Nether energy: %d/%d (%s, %s)." % (n, NETHER_MAX, state, ctrl)


def _nether_add(char, amount):
    n = nether(char) + amount
    lines = []
    if n > NETHER_MAX:
        over = n - NETHER_MAX
        if has_buff(char, "mage_control_elemental_energy") and over <= 20:
            n = NETHER_MAX
            lines.append("|yYour nether energy strains, and the excess bleeds away.|n")
        else:
            hurt = max(5, over * 2)
            char.db.hp = max(1, int(char.db.hp or 1) - hurt)
            n = NETHER_WARN
            lines.append("|rNether energy overflows and burns you for %d HP!|n" % hurt)
    char.db.mage_nether = n
    return lines


# ------------------------------------------------------------------ special casts
SPECIAL = set([
    "darkness", "floating disc", "dispel magic", "condition orbit", "dampen magic", "amplify magic",
    "store spell", "revert form", "earthstaff", "ice pick", "wall of water", "freeze",
    "summon molding gloves", "create raw lava", "wall of lava", "wall of mist", "mist form", "solidify",
    "body of nether", "dispel nether energy", "summon elemental matter", "control elemental energy",
    "estimate elemental abundance", "wall of elemental energy", "elemental attunement",
    "absorb elemental energy", "channel energy", "flame blade", "petrify",
] + list(FORMS) + list(DEFENCES))

STUDY = {"determine effectiveness", "estimate efficiency"}


def handles(key):
    return key in SPECIAL or key in STUDY


def _spend(char, key, spec):
    from world import prestige, spells
    cost = prestige.spell_cost(char, key, spec["cost"])
    char.db.sp = max(0, int(char.db.sp or 0) - int(cost))
    try:
        prestige.practice(char, key)
    except Exception:
        pass
    return spells._sp_note(char)


def cast_special(char, key, spec, target_text):
    """Resolve a Mage utility, form, wall, study or amulet spell. SP is spent here."""
    from world import combat

    if key in STUDY:
        target = _find_monster(char, target_text)
        if target is None:
            char.msg("Study which monster? Try: cast %s <monster>" % key)
            return
        note = _spend(char, key, spec)
        fine = key == "estimate efficiency" or branch_level(char, "arch_evoker") >= 6
        char.msg(study(char, target, fine=fine))
        char.msg(note)
        return

    if key == "store spell":
        if not (target_text or "").strip() and not stored_spell(char):
            char.msg("Store which spell? Use: cast store spell with <spell>.")
            return
        if (target_text or "").strip():
            note = _spend(char, key, spec)
        else:
            note = ""
        msg = store_or_release(char, target_text)
        if msg:
            char.msg(msg)
        if note:
            char.msg(note)
        return

    if key == "channel energy":
        note = _spend(char, key, spec)
        char.msg(charge_amulet(char))
        char.msg(note)
        return

    if key in CONJURED:
        note = _spend(char, key, spec)
        char.msg(conjure(char, key))
        char.msg(note)
        return

    if key in FORMS:
        form, name = FORMS[key]
        cur = current_form(char)
        if cur:
            char.msg("You are already in a body form. Cast revert form first.")
            return
        note = _spend(char, key, spec)
        add_buff(char, "mage_" + key.replace(" ", "_"), name, FORM_SECONDS)
        if key == "body of nether":
            char.msg("Your body turns to shifting nether. " + nether_text(char))
        else:
            char.msg("Your body turns to %s. Blows land softer, and your %s spells bite harder." % (form, form))
        char.msg(note)
        return

    if key in ("revert form", "solidify"):
        cur = current_form(char)
        mist = bool(getattr(char.db, "mist_form", False))
        if not cur and not mist:
            char.msg("You are already in your own shape.")
            return
        note = _spend(char, key, spec)
        for f in FORMS:
            remove_buff(char, "mage_" + f.replace(" ", "_"))
        if mist:
            try:
                from world import extreme_classes
                extreme_classes.leave_mist_form(char)
            except Exception:
                char.db.mist_form = False
            char.msg("You solidify. Your body remembers its weight.")
        else:
            char.msg("You leave your body of %s and return to flesh." % cur)
        char.msg(note)
        return

    if key == "mist form":
        note = _spend(char, key, spec)
        try:
            from world import extreme_classes
            extreme_classes.enter_mist_form(char)
        except Exception:
            char.db.mist_form = True
        char.msg(pick(MIST_LINES))
        char.msg("Only conjured elemental items stay with you in mist form.")
        char.msg(note)
        return

    if key in WALLS:
        note = _spend(char, key, spec)
        room = char.location
        walls = dict(getattr(room.db, "mage_walls", None) or {})
        walls[key] = time.time() + WALL_SECONDS
        room.db.mage_walls = walls
        char.msg("You raise a %s across the room. It stands until it fades." % key)
        room.msg_contents("%s raises a %s." % (char.key, key), exclude=[char])
        char.msg(note)
        return

    if key in DEFENCES:
        note = _spend(char, key, spec)
        target = char
        if key == "immunity to fire" and target_text:
            found = char.search(target_text, location=char.location, quiet=True)
            if found:
                target = found[0]
        add_buff(target, "mage_" + key.replace(" ", "_"), DEFENCES[key], FORM_SECONDS)
        if target is char:
            char.msg("You raise %s around yourself." % DEFENCES[key].lower())
        else:
            char.msg("You wrap %s in %s." % (target.key, DEFENCES[key].lower()))
        char.msg(note)
        return

    if key in ("amplify magic", "dampen magic"):
        target = None
        if target_text:
            target = _find_monster(char, target_text)
            if target is None:
                found = char.search(target_text, location=char.location, quiet=True)
                target = found[0] if found else None
        if target is None:
            target = char
        note = _spend(char, key, spec)
        if key == "amplify magic":
            target.db.mage_amplify_until = time.time() + AMP_SECONDS
            target.db.mage_dampen_until = 0
            char.msg("Magic swells around %s. Spells and healing both land harder." % target.key)
        else:
            target.db.mage_dampen_until = time.time() + AMP_SECONDS
            target.db.mage_amplify_until = 0
            char.msg("Magic dulls around %s. Spells and healing both land softer." % target.key)
        char.msg(note)
        return

    if key == "condition orbit":
        note = _spend(char, key, spec)
        lines = ["Your sight orbits the neighbouring rooms:"]
        for ex in list(getattr(char.location, "exits", []) or []):
            dest = ex.destination
            if dest is None:
                continue
            mons = [m for m in dest.contents if combat.is_monster(m) and int(m.db.hp or 0) > 0]
            folk = [o for o in dest.contents if o is not char and not combat.is_monster(o) and getattr(o, "has_account", False)]
            lines.append("  %s: %d monster%s, %d player%s" % (
                ex.key, len(mons), "" if len(mons) == 1 else "s", len(folk), "" if len(folk) == 1 else "s"))
        char.msg("\n".join(lines))
        char.msg(note)
        return

    if key == "freeze":
        target = _find_monster(char, target_text)
        if target is None:
            char.msg("Freeze which monster?")
            return
        note = _spend(char, key, spec)
        try:
            from world import combat_control
            res = combat_control.apply_stun(target, rounds=1, attacker=char)
            char.msg(res.get("line") or "%s is frozen mid-motion." % target.key)
        except Exception:
            char.msg("%s is frozen mid-motion." % target.key)
        char.msg(note)
        return

    if key == "petrify":
        target = _find_monster(char, target_text)
        if target is None:
            char.msg("Petrify which monster?")
            return
        note = _spend(char, key, spec)
        hp, mx = int(target.db.hp or 0), int(target.db.max_hp or hp or 1)
        if hp <= mx * 0.25:
            target.db.hp = 0
            char.msg("%s turns to grey stone and stops moving forever." % target.key)
            combat.monster_died(char, target, via_spell=True)
        else:
            dmg = max(1, int(mx * 0.08))
            target.db.hp = hp - dmg
            char.msg("%s stiffens as stone creeps over its skin (%d damage)." % (target.key, dmg))
            if int(target.db.hp) <= 0:
                combat.monster_died(char, target, via_spell=True)
        char.msg(note)
        return

    if key == "create raw lava":
        note = _spend(char, key, spec)
        char.db.mage_raw_lava = int(getattr(char.db, "mage_raw_lava", 0) or 0) + 1
        drain = max(1, int(int(char.db.max_sp or 10) * 0.05))
        char.db.sp = max(0, int(char.db.sp or 0) - drain)
        char.msg("Raw lava wells up and cools into a lump at your feet. You carry %d lump%s. The draw leaves you %d SP lighter." % (
            char.db.mage_raw_lava, "" if char.db.mage_raw_lava == 1 else "s", drain))
        char.msg(note)
        return

    if key == "dispel nether energy":
        note = _spend(char, key, spec)
        char.db.mage_nether_ring = int(getattr(char.db, "mage_nether_ring", 0) or 0) + nether(char)
        char.db.mage_nether = 0
        char.msg("You vent your nether energy safely into your guild ring.")
        char.msg(note)
        return

    if key in ("summon elemental matter", "absorb elemental energy"):
        note = _spend(char, key, spec)
        lines = _nether_add(char, 25 if key == "absorb elemental energy" else 15)
        if key == "summon elemental matter":
            char.msg(conjure(char, key))
        char.msg("You draw elemental energy into yourself.")
        for l in lines:
            char.msg(l)
        char.msg(nether_text(char))
        char.msg(note)
        return

    if key == "control elemental energy":
        note = _spend(char, key, spec)
        add_buff(char, "mage_control_elemental_energy", "Control elemental energy", FORM_SECONDS)
        char.msg("You take hold of the nether energy inside you.")
        char.msg(note)
        return

    if key == "elemental attunement":
        target = _find_monster(char, target_text)
        if target is None:
            char.msg("Attune to which monster? Use: cast elemental attunement with <monster>.")
            return
        note = _spend(char, key, spec)
        char.db.mage_attuned = target.id
        char.msg("You attune your nether energy to %s." % target.key)
        char.msg(study(char, target))
        char.msg(note)
        return

    if key == "dispel magic":
        note = _spend(char, key, spec)
        target = _find_monster(char, target_text) if target_text else char
        if target is None:
            found = char.search(target_text, location=char.location, quiet=True) if target_text else []
            target = found[0] if found else char
        cleared = 0
        for attr in ("mage_amplify_until", "mage_dampen_until"):
            if float(getattr(target.db, attr, 0) or 0) > time.time():
                cleared += 1
            setattr(target.db, attr, 0)
        try:
            from world import dawnweaver as _dw
            h = _dw._handler(target)
            for bkey in list(_dw._shield_keys(target)) + ["dw_reflect", "dw_curse", "dw_weaken_will"]:
                if _dw._get_buff(target, bkey) is not None:
                    h.remove(bkey)
                    cleared += 1
        except Exception:
            pass
        char.msg("Loose magic around %s unravels and fades (%d effect%s stripped)." % (
            target.key, cleared, "" if cleared == 1 else "s"))
        char.msg(note)
        return

    if key == "darkness":
        note = _spend(char, key, spec)
        if char.location is not None:
            char.location.db.darkness_until = time.time() + 300
            char.location.msg_contents("The light in the room thins to a stubborn gloom.", exclude=[char])
        char.msg("You snap your fingers and snuff the light in the room for five minutes.")
        char.msg(note)
        return

    if key == "floating disc":
        note = _spend(char, key, spec)
        add_buff(char, "mage_floating_disc", "Floating disc", 900)
        char.db.floating_disc_until = time.time() + 900
        char.msg("A faintly glowing disc unfolds beside you, lightening your pack for fifteen minutes.")
        char.msg(note)
        return

    if key == "estimate elemental abundance":
        note = _spend(char, key, spec)
        loc = char.location
        rname = str(getattr(loc, "key", "") or "").lower()
        rdesc = str(getattr(getattr(loc, "db", None), "desc", "") or "").lower()
        text = rname + " " + rdesc
        scores = {"fire": "steady", "cold": "steady", "lightning": "steady", "earth": "steady", "air": "steady", "water": "steady"}
        if getattr(getattr(loc, "db", None), "is_underwater", False) or "water" in text or "sea" in text or "river" in text:
            scores["water"] = "abundant"
            scores["fire"] = "drowned"
        if any(w in text for w in ("lava", "volcan", "forge", "fire", "ash")):
            scores["fire"] = "abundant"
            scores["cold"] = "thin"
        if any(w in text for w in ("ice", "frost", "snow", "glacier", "frozen")):
            scores["cold"] = "abundant"
            scores["fire"] = "thin"
        if any(w in text for w in ("cave", "stone", "mine", "mountain", "cavern", "crypt")):
            scores["earth"] = "abundant"
            scores["air"] = "cramped"
        if any(w in text for w in ("peak", "cliff", "sky", "storm", "wind", "open")):
            scores["air"] = "abundant"
            scores["lightning"] = "charged"
        walls = active_walls(loc)
        lines = ["Elemental abundance here (%s):" % (getattr(loc, "key", "here"))]
        for el, val in scores.items():
            lines.append("  %-10s: %s" % (el.capitalize(), val))
        if walls:
            lines.append("  Active walls: %s" % ", ".join(walls))
        char.msg("\n".join(lines))
        char.msg(note)
        return

    note = _spend(char, key, spec)
    char.msg("You weave %s." % key)
    char.msg(note)


def mold_lava(char, what=""):
    if branch_level(char, "lava_mage") < 6:
        return "Only a Lava Mage of level 6 or more molds lava."
    lumps = int(getattr(char.db, "mage_raw_lava", 0) or 0)
    if lumps <= 0:
        return "You have no raw lava. Cast create raw lava first."
    if not any(getattr(o.db, "conjured", False) and "molding gloves" in o.key for o in char.contents):
        return "You need your conjured molding gloves to shape raw lava."
    from evennia.utils.create import create_object

    char.db.mage_raw_lava = lumps - 1
    kinds = [("a molded lava breastplate", "chest", 6), ("a molded lava helm", "head", 3),
             ("a molded lava shield", "shield", 4), ("molded lava greaves", "legs", 4)]
    name, slot, ac = random.choice(kinds)
    item = create_object("typeclasses.items.GameItem", key=name, location=char)
    item.db.conjured = True
    item.db.usable_in_mist_form = True
    item.db.reboot_bound = True
    item.db.slot = slot
    item.db.item_slot = slot
    item.db.ac_bonus = ac + (1 if branch_level(char, "lava_mage") >= 10 else 0)
    item.db.desc = "%s, still warm. It crumbles when the realm reboots." % name.capitalize()
    return "You mold the raw lava into %s (+%d AC). It will not survive the next reboot." % (name, item.db.ac_bonus)


# ------------------------------------------------------------------ damage hooks
def school_resist_mult(target, school):
    if not school or school == "prismatic":
        return 1.0
    try:
        return float(_res_map(target).get(school, 1.0))
    except Exception:
        return 1.0


def schools_known(char):
    n = 0
    for b in ASPECTS:
        if branch_level(char, b) > 0:
            n += 1
    return n


def damage_mult(char, target, spell_key, spell_name):
    """Multiplier for Mage spells: school resistance, tempo, amulet, forms, amplify."""
    mult = 1.0
    key = (spell_key or spell_name or "").lower()
    school = SCHOOL_OF.get(key)
    if school and school != "prismatic" and key in SCHOOL_OF and is_mage(char):
        # Listed resistances and vulnerabilities matter for Mage schools.
        listed = getattr(target.db, "resistances", None)
        vulns = getattr(target.db, "vulnerabilities", None)
        if listed or vulns or getattr(target.db, "mage_vulnerable", None):
            mult *= school_resist_mult(target, school)
    if key == "prismatic spray":
        mult *= 1.0 + 0.08 * schools_known(char)
    form = current_form(char)
    if form and school and {"fire": "fire", "lava": "fire", "stone": "physical", "air": "physical",
                            "water": "cold", "nether": "magical"}.get(form) == school:
        mult *= 1.15
    now = time.time()
    if float(getattr(target.db, "mage_amplify_until", 0) or 0) > now:
        mult *= 1.25
    if float(getattr(target.db, "mage_dampen_until", 0) or 0) > now:
        mult *= 0.75
    if key in ("project energy blast", "elemental wave blast", "chain elemental bolts"):
        n = nether(char)
        if n > 0:
            mult *= 1.0 + min(n, NETHER_MAX) / 200.0
    return mult


def after_hit(char, target, spell_key, died=False):
    """Amulet surge and focus effects, school riders, prismatic vulnerability."""
    lines = []
    key = (spell_key or "").lower()
    school = SCHOOL_OF.get(key)
    if not is_mage(char):
        return lines
    if died:
        return lines
    if key in TEMPO_OF or key in ("fire bolt", "ice bolt", "power bolt", "vacuum bolt", "acid arrow",
                                  "lightning arrow", "poison arrow", "magical arrow", "fire dart", "ice dart"):
        c = amulet_charge(char)
        if c > 0 and random.random() < 0.15 + 0.05 * c:
            char.db.mage_amulet_charge = c - 1
            bonus = max(1, int(int(getattr(target.db, "max_hp", 10) or 10) * 0.04 * c))
            target.db.hp = int(target.db.hp or 0) - bonus
            lines.append(pick(AMULET_LINES) + " (%d)" % bonus)
        focus = amulet_focus(char)
        if focus and school == focus:
            lines.extend(_focus_effect(char, target, focus))
    if school == "poison" and key in TEMPO_OF:
        target.db.mage_poison_ticks = 3
        lines.append("Venom settles into %s and keeps working." % target.key)
    if school == "fire" and TEMPO_OF.get(key) == "fast":
        target.db.mage_burn_ticks = 2
        lines.append("%s keeps burning." % target.key)
    if school == "cold" and key in TEMPO_OF and random.random() < 0.20:
        lines.append("The cold interrupts %s mid-motion." % target.key)
    if school == "vacuum" and key in TEMPO_OF:
        target.db.mage_weakened_until = time.time() + 18
        lines.append("%s gasps and strikes weaker." % target.key)
    if key == "prismatic spray":
        big = int(getattr(target.db, "xp_reward", 0) or 0) >= 500_000
        chance = 0.10 if big else 0.30
        if random.random() < chance:
            best = max(DAMAGE_TYPES, key=lambda t: _res_map(target)[t])
            vul = dict(getattr(target.db, "mage_vulnerable", None) or {})
            vul[best] = (1.25, time.time() + 24)
            target.db.mage_vulnerable = vul
            lines.append("|y%s turns briefly vulnerable to %s.|n" % (target.key, best))
    if int(getattr(target.db, "hp", 0) or 0) <= 0:
        from world import combat
        combat.monster_died(char, target, via_spell=True)
    return lines


def _focus_effect(char, target, focus):
    lines = []
    try:
        from world import combat_control
    except Exception:
        combat_control = None
    if focus in ("lightning", "physical") and combat_control is not None:
        if random.random() < 0.25:
            res = combat_control.apply_stun(target, rounds=1, attacker=char)
            if res.get("line"):
                lines.append(res["line"])
    elif focus == "acid":
        target.db.mage_skills_locked_until = time.time() + 9
        lines.append("Acid eats at %s, and its skills falter." % target.key)
    elif focus == "magical":
        target.db.mage_spells_locked_until = time.time() + 9
        lines.append("The magical surge locks %s out of its spells." % target.key)
    elif focus == "fire":
        target.db.mage_forget_until = time.time() + 9
        lines.append("%s forgets what it was doing." % target.key)
    elif focus == "cold":
        lines.append("Cold focus slows %s to a crawl." % target.key)
    elif focus == "poison":
        target.db.mage_poison_ticks = 4
        lines.append("Poison focus leaves %s sick and weakening." % target.key)
    elif focus == "vacuum":
        target.db.mage_weakened_until = time.time() + 18
        lines.append("%s chokes and loses strength." % target.key)
    return lines


def incoming_mult(victim):
    """Damage taken by a player, softened by forms, defences, walls and mist."""
    mult = 1.0
    form = current_form(victim)
    if form in ("stone", "lava"):
        mult *= 0.80
    elif form:
        mult *= 0.90
    for key in DEFENCES:
        if has_buff(victim, "mage_" + key.replace(" ", "_")):
            mult *= 0.90
    walls = active_walls(getattr(victim, "location", None))
    if walls:
        mult *= max(0.75, 1.0 - 0.08 * len(walls))
    return mult


def tick_dots(monster):
    """Apply poison and burn ticks at the end of a combat round."""
    out = []
    for attr, label in (("mage_poison_ticks", "Venom"), ("mage_burn_ticks", "Burns")):
        n = int(getattr(monster.db, attr, 0) or 0)
        if n > 0 and int(getattr(monster.db, "hp", 0) or 0) > 0:
            dmg = max(1, int(int(getattr(monster.db, "max_hp", 10) or 10) * 0.03))
            monster.db.hp = int(monster.db.hp) - dmg
            setattr(monster.db, attr, n - 1)
            out.append("%s eat at %s (%d)." % (label, monster.key, dmg))
    return out


# ------------------------------------------------------------------ trance
def trance(char, stop=False):
    from world import evennia_systems

    if stop:
        if not getattr(char.db, "mage_trance", False):
            return "You are not in a trance."
        char.db.mage_trance = False
        return "You rise out of your regeneration trance."
    if not is_mage(char):
        return "Only a Mage sinks into a regeneration trance."
    known = known_branch_abilities(char)
    if "regeneration trance" not in known:
        return "You have not learned regeneration trance."
    try:
        from world import combat
        if combat.in_combat(char):
            return "You cannot sink into a trance while fighting."
    except Exception:
        pass
    char.db.mage_trance = True
    mx = int(getattr(char.db, "max_sp", 0) or 0)
    gain = max(2, int(mx * 0.08))
    char.db.sp = min(mx, int(getattr(char.db, "sp", 0) or 0) + gain)
    return "You sink into a regeneration trance and recover %d SP (%d/%d). Type breaktrance to stop." % (
        gain, int(char.db.sp), mx)


def amulet_text(char):
    lines = ["Prismatic amulet: charge %d/%d." % (amulet_charge(char), AMULET_MAX)]
    f = amulet_focus(char)
    lines.append("Focus: %s." % (f or "none"))
    s = stored_spell(char)
    lines.append("Stored spell: %s." % (s or "none"))
    if current_form(char):
        lines.append("Body form: %s." % current_form(char))
    if getattr(char.db, "mist_form", False):
        lines.append("Mist form: yes.")
    if branch_level(char, "nether_mage") > 0 or current_form(char) == "nether":
        lines.append(nether_text(char))
    lines.append("Focus with: focus amulet <school>. Release with: release spell.")
    return "\n".join(lines)


register()
