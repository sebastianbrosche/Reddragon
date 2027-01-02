"""
Ashen Fist and Nightblade complete Islands of Myth skill and spell sweep (BBSB-332).

Covers all 19 Islands of Myth guilds in the Ashen Fist (Martial Artist) and
Nightblade (Lurker) families:
  Ashen Fist tree (9):
    Martial Artist, Dragonfist Fighter, Mystic Warriors, Crane Master,
    Order of the Crescent Moon, Snake Master, Tiger Master, Toad Master,
    Dragon Master.
  Nightblade tree (7 + 3 historical):
    Lurker, Assassin, Poison Brewer, Trickster, Disciple of Shadow,
    Master Assassin, Silent Hand, Black Hand Ninja, Brotherhood of Thanatos,
    Thief.

Evennia first: active buffs use contrib.rpg.buffs (BaseBuff via BuffHandler),
cooldowns use contrib.game_systems.cooldowns (cooldowns_of), stun/paralyze use
world.combat_control (percentage chance, anti perma-stun respected).
Shared combat/prestige/spell hooks wrap at import time so shared files stay
untouched for parallel workers.

No em dashes or en dashes.
"""

from __future__ import annotations

import random
import time

from evennia.contrib.rpg.buffs import BaseBuff

from world import ashen_nightblade_prose as PROSE

ASHEN = "Ashen Fist"
NIGHTBLADE = "Nightblade"

# ------------------------------------------------------------------ branches
# key: (display_name, tree, tier, max_level, requires)
BRANCHES = {
    # Ashen Fist (Martial Artist) branches
    "dragonfist_fighter": ("Wyrmfist Disciple", "ashen_fist", "gamma", 10, [("base", 20)]),
    "mystic_warriors": ("Stillwater Mystic", "ashen_fist", "gamma", 10, [("base", 20)]),
    "crane_master": ("Crane Sage", "ashen_fist", "bravo", 10, [("dragonfist_fighter", 5)]),
    "order_of_the_crescent_moon": ("Crescent Moon Initiate", "ashen_fist", "bravo", 5, [("mystic_warriors", 5)]),
    "snake_master": ("Viper Sage", "ashen_fist", "bravo", 10, [("dragonfist_fighter", 5)]),
    "tiger_master": ("Tiger Sage", "ashen_fist", "bravo", 10, [("dragonfist_fighter", 5)]),
    "toad_master": ("Toad Sage", "ashen_fist", "bravo", 10, [("dragonfist_fighter", 10)]),
    "dragon_master": ("Wyrm Sovereign", "ashen_fist", "omicron", 12, [("crane_master", 10), ("tiger_master", 10), ("snake_master", 10), ("toad_master", 10)]),
    # Nightblade (Lurker) branches
    "assassin": ("Whisper Assassin", "nightblade", "gamma", 10, [("base", 20)]),
    "poison_brewer": ("Venom Brewer", "nightblade", "gamma", 10, [("base", 20)]),
    "trickster": ("Veil Trickster", "nightblade", "gamma", 10, [("base", 20)]),
    "disciple_of_shadow": ("Shadow Disciple", "nightblade", "bravo", 10, [("trickster", 10)]),
    "master_assassin": ("Master Assassin", "nightblade", "bravo", 10, [("assassin", 10), ("poison_brewer", 10), ("trickster", 10)]),
    "silent_hand": ("Silent Hand", "nightblade", "omicron", 12, [("disciple_of_shadow", 10), ("master_assassin", 10)]),
    # Historical Nightblade traditions (2003 IoM)
    "black_hand_ninja": ("Black Hand Ninja", "nightblade", "bravo", 10, [("assassin", 5)]),
    "brotherhood_of_thanatos": ("Brotherhood of Thanatos", "nightblade", "bravo", 10, [("assassin", 5)]),
    "thief": ("Thief", "nightblade", "beta", 10, [("base", 5)]),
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
    "dragonfist": "dragonfist_fighter", "dragonfist fighter": "dragonfist_fighter",
    "wyrmfist": "dragonfist_fighter", "wyrmfist disciple": "dragonfist_fighter",
    "mystic": "mystic_warriors", "mystic warriors": "mystic_warriors",
    "stillwater": "mystic_warriors", "stillwater mystic": "mystic_warriors",
    "crane": "crane_master", "crane master": "crane_master", "crane sage": "crane_master",
    "crescent": "order_of_the_crescent_moon", "crescent moon": "order_of_the_crescent_moon",
    "order of the crescent moon": "order_of_the_crescent_moon", "crescent moon initiate": "order_of_the_crescent_moon",
    "snake": "snake_master", "snake master": "snake_master", "viper sage": "snake_master",
    "tiger": "tiger_master", "tiger master": "tiger_master", "tiger sage": "tiger_master",
    "toad": "toad_master", "toad master": "toad_master", "toad sage": "toad_master",
    "dragon": "dragon_master", "dragon master": "dragon_master", "wyrm sovereign": "dragon_master",
    "assassin": "assassin", "whisper assassin": "assassin",
    "poison": "poison_brewer", "poison brewer": "poison_brewer", "venom brewer": "poison_brewer",
    "trickster": "trickster", "veil trickster": "trickster",
    "shadow": "disciple_of_shadow", "disciple of shadow": "disciple_of_shadow", "shadow disciple": "disciple_of_shadow",
    "master assassin": "master_assassin",
    "silent hand": "silent_hand",
    "black hand": "black_hand_ninja", "black hand ninja": "black_hand_ninja", "ninja": "black_hand_ninja",
    "thanatos": "brotherhood_of_thanatos", "brotherhood of thanatos": "brotherhood_of_thanatos",
    "thief": "thief",
}

# Exact Islands of Myth unlock order from /workspace/holm_research/iom_guilds/skill_order.md
IOM_ORDER = {
    "martial_artist": [
        (1, "attack", "skill"), (1, "tanking", "skill"), (3, "flesh of stone", "skill"),
        (4, "honor of the gods", "skill"), (6, "punch", "skill"), (8, "martial arts", "skill"),
        (10, "essence eye", "skill"), (12, "meditation", "skill"), (15, "off hand attack", "skill"),
        (17, "power kick", "skill"), (18, "defensive maneuvers", "skill"), (19, "stun", "skill"),
        (20, "fists of fury", "skill"),
    ],
    "dragonfist_fighter": [
        (2, "deliver criticals", "skill"), (3, "focus chi", "skill"), (4, "defensive prowess", "skill"),
        (5, "resist pain", "skill"), (7, "counter dodge", "skill"), (8, "empower will", "skill"),
        (9, "dragonfist", "skill"),
    ],
    "mystic_warriors": [
        (1, "chi bolt", "spell"), (3, "inner peace", "skill"), (4, "motion control", "skill"),
        (5, "restore self", "skill"), (5, "mastery of chi", "skill"), (6, "force of will", "skill"),
        (8, "split essence", "skill"), (9, "fists of legend", "skill"),
    ],
    "crane_master": [
        (1, "soul of the crane", "skill"), (1, "nerve strike", "skill"), (1, "style preference", "skill"),
        (2, "pluck the thorn", "skill"), (4, "cranes gait", "skill"), (5, "endowment of the gods", "skill"),
        (6, "chi of yin", "skill"), (6, "martial parry", "skill"), (8, "chi of yang", "skill"),
    ],
    "order_of_the_crescent_moon": [
        (1, "fists of elements", "skill"), (1, "neutralize fists", "skill"), (1, "chi polarity", "skill"),
        (2, "fire fists", "skill"), (3, "freezing fists", "skill"), (4, "lightning fists", "skill"),
    ],
    "snake_master": [
        (1, "soul of the snake", "skill"), (1, "viper strike", "skill"), (1, "style preference", "skill"),
        (2, "enhance criticals", "skill"), (5, "armor piercing", "skill"), (5, "endowment of the gods", "skill"),
        (6, "fury of the snake", "skill"), (7, "lightning strike", "skill"), (9, "snake gaze", "skill"),
    ],
    "tiger_master": [
        (1, "soul of the tiger", "skill"), (1, "pounce attack", "skill"), (1, "style preference", "skill"),
        (2, "tiger claw", "skill"), (5, "double claw attack", "skill"), (5, "endowment of the gods", "skill"),
        (7, "tiger aggression", "skill"), (8, "focus tiger claw", "skill"),
    ],
    "toad_master": [
        (1, "soul of the toad", "skill"), (1, "flying kick", "skill"), (1, "style preference", "skill"),
        (2, "toad armor", "skill"), (4, "bouncing toad", "skill"), (5, "endowment of the gods", "skill"),
        (6, "toad leg power", "skill"), (7, "mind over body", "skill"), (8, "forged ego", "skill"),
    ],
    "dragon_master": [
        (1, "soul of the dragon", "skill"), (1, "dragon strength", "skill"), (2, "sharpen claw", "skill"),
        (4, "dragon tail sweep", "skill"), (6, "nature of the beast", "skill"), (6, "dragon reflexes", "skill"),
        (10, "poison claw", "skill"), (11, "scaled hide", "skill"), (11, "dragon possession", "skill"),
    ],
    "lurker": [
        (1, "attack", "skill"), (2, "weapon skill piercing", "skill"), (2, "weapon skill slashing", "skill"),
        (3, "punch", "skill"), (4, "stab", "skill"), (5, "arcane light", "spell"),
        (5, "darkness", "spell"), (6, "honor of the gods", "skill"), (7, "flight", "skill"),
        (8, "kick", "skill"), (9, "stealth", "skill"), (10, "essence eye", "skill"),
        (11, "limber up", "skill"), (12, "acrobat stance", "skill"), (16, "tumbling", "skill"),
        (18, "sleight of hand", "skill"), (20, "double stab", "skill"),
    ],
    "assassin": [
        (1, "backstab", "skill"), (3, "armor piercing", "skill"), (5, "counter dodge", "skill"),
        (6, "stun", "skill"), (6, "track", "skill"), (7, "knowledge of pressure points", "skill"),
        (7, "multiweapons", "skill"), (8, "motion control", "skill"), (9, "bleed", "skill"),
        (10, "triple stab", "skill"),
    ],
    "poison_brewer": [
        (1, "brew confusing poison", "skill"), (2, "apply poison", "skill"), (2, "mastery of poisons", "skill"),
        (3, "brew numbing poison", "skill"), (5, "brew paralyzing poison", "skill"),
        (7, "brew lethal poison", "skill"), (9, "brew stunning poison", "skill"),
    ],
    "trickster": [
        (1, "art of deception", "skill"), (2, "confuse opponent", "skill"), (3, "anger opponent", "skill"),
        (4, "intimidate opponent", "skill"), (5, "fast talk", "skill"), (6, "conceal skill", "skill"),
        (7, "pickpocket", "skill"), (7, "hide", "skill"), (8, "false alliance", "skill"),
        (10, "disarm", "skill"),
    ],
    "disciple_of_shadow": [
        (1, "touch of darkness", "spell"), (1, "awaken shadow", "spell"), (2, "shadow lore", "skill"),
        (3, "dark arrow", "spell"), (4, "shadow control", "skill"), (5, "fluttering wall", "spell"),
        (6, "stretch shadow", "skill"), (6, "shadow manipulation", "skill"), (7, "impaling shadow", "spell"),
        (7, "shape shadow", "skill"), (8, "shaded ally", "spell"), (9, "split shadow", "skill"),
        (10, "tendrils of darkness", "spell"),
    ],
    "master_assassin": [
        (1, "art of concealment", "skill"), (3, "piercing weapons mastery", "skill"),
        (4, "psychotic stabbing", "skill"), (5, "whirlwind attack", "skill"),
        (6, "sharpen weapon", "skill"), (8, "endowment of the gods", "skill"),
        (8, "fatal strike", "skill"), (9, "strangle", "skill"),
    ],
    "silent_hand": [
        (1, "uncanny stabbing", "skill"), (1, "mastery of shadows", "skill"),
        (2, "advanced whirlwind attack", "skill"), (3, "honed perception", "skill"),
        (5, "unbelievable stealth", "skill"), (6, "fan of shadows", "spell"),
        (7, "inflict pain", "skill"), (8, "uncanny dodge", "skill"),
        (10, "art of assassination", "skill"), (10, "manipulate aura", "skill"),
    ],
    "black_hand_ninja": [
        (2, "whirlwind attack", "skill"), (4, "strangle", "skill"), (5, "multiweapons", "skill"),
        (6, "counter dodge", "skill"), (8, "piercing weapons mastery", "skill"), (10, "disarm", "skill"),
    ],
    "brotherhood_of_thanatos": [
        (2, "armor piercing", "skill"), (3, "bleed", "skill"), (5, "endowment of the gods", "skill"),
        (6, "conceal skill", "skill"), (8, "psychotic stabbing", "skill"), (10, "fatal strike", "skill"),
    ],
    "thief": [
        (1, "stab", "skill"), (3, "weapon skill slashing", "skill"), (7, "doublehit", "skill"),
        (9, "dodge", "skill"), (10, "stealth", "skill"),
    ],
}

# Keep every branch ability reachable within the guild's 6 to 10 levels.
for _bk, _rows in IOM_ORDER.items():
    if _bk in BRANCHES:
        IOM_ORDER[_bk] = [(min(int(r[0]), BRANCHES[_bk][3]), r[1], r[2]) for r in _rows]


# Alpha additions to base Ashen Fist and Nightblade (existing levels never raised)
ASHEN_ALPHA_PLAN = {
    "flesh of stone": 3,
    "honor of the gods": 4,
    "essence eye": 10,
    "meditation": 12,
    "off hand attack": 15,
    "power kick": 17,
    "defensive maneuvers": 18,
    "stun": 19,
    "fists of fury": 20,
}

NIGHTBLADE_ALPHA_PLAN = {
    "weapon skill piercing": 2,
    "weapon skill slashing": 2,
    "punch": 3,
    "arcane light": 5,
    "darkness": 5,
    "honor of the gods": 6,
    "flight": 7,
    "kick": 8,
    "essence eye": 10,
    "acrobat stance": 12,
    "tumbling": 16,
    "sleight of hand": 18,
    "double stab": 20,
}


# ------------------------------------------------------------------ ability specs
def _sk(style, desc, cost=0, power=1.0, aliases=()):
    return {
        "kind": "skill", "origin": "main", "style": style, "cost": cost,
        "power": power, "desc": desc, "aliases": list(aliases), "max_pct": 100,
    }


def _sp(style, desc, cost=8, low=12, high=22, element="shadow", chant="umbra silentium",
        flourish="Cold shadow gathers around your hands.", instant=False, aliases=()):
    return {
        "kind": "spell", "origin": "main", "style": style, "cost": cost,
        "low": low, "high": high, "element": element, "chant": chant,
        "flourish": flourish, "instant": instant, "desc": desc,
        "aliases": list(aliases), "max_pct": 100,
    }


ABILITY_SPECS = {
    # --- Spells (10 custom/upgraded; arcane light already exists in world.guilds) ---
    "chi bolt": _sp("attack", "Channel focused chi into a crisp bolt of force.", cost=8, low=14, high=24,
                    element="chi", chant="ki no ya", flourish="Still air snaps around your open palm.", instant=True),
    "darkness": _sp("utility", "Shroud yourself in an aura of darkness that boosts dodge and stealth.",
                    cost=6, low=0, high=0, element="shadow", chant="nox velum",
                    flourish="The light around you dims to a quiet hush.", instant=True),
    "touch of darkness": _sp("heal", "Draw on shadow magic to mend health and steady endurance.",
                             cost=9, low=16, high=28, element="shadow", chant="umbra sana",
                             flourish="Cool darkness threads across your wounds.", instant=True),
    "awaken shadow": _sp("summon", "Breathe fighting life into your own shadow to strike beside you.",
                         cost=12, low=0, high=0, element="shadow", chant="umbra surge",
                         flourish="Your shadow peels itself off the floor and stands upright.", instant=True),
    "dark arrow": _sp("attack", "Fire a condensed arrow of living shadow straight through armour.",
                      cost=10, low=18, high=30, element="shadow", chant="sagitta umbrae",
                      flourish="Shadow coils into your grip and shoots forward."),
    "fluttering wall": _sp("ward", "Weave solidified shadows around yourself. Stacks up to twice.",
                           cost=10, low=0, high=0, element="shadow", chant="murus umbrae",
                           flourish="Layers of dark silk stiffen around your shoulders.", instant=True),
    "impaling shadow": _sp("attack", "Hurl an elongated shadow spear that pierces armour and opens a bleed.",
                           cost=14, low=24, high=40, element="shadow", chant="hasta noctis",
                           flourish="Your shadow stretches into a long black spear."),
    "shaded ally": _sp("buff", "Cloak yourself or an ally in living shade for heavy dodge and concealment.",
                       cost=10, low=0, high=0, element="shadow", chant="velum socii",
                       flourish="The outline around your ally blurs into cool gloom.", instant=True),
    "tendrils of darkness": _sp("attack", "Conjure writhing tendrils of darkness that damage and bind a foe.",
                                cost=14, low=18, high=30, element="shadow", chant="vincula noctis",
                                flourish="Black tendrils rise from the floor around your target."),
    "fan of shadows": _sp("aoe", "Unleash a sweeping fan of shadow blades across every foe in the room.",
                          cost=16, low=20, high=34, element="shadow", chant="flabellum noctis",
                          flourish="Your shadow splits into a dozen silent blades."),

    # --- Martial Artist active strikes & AoE ---
    "fists of elements": _sk("strike", "Imbue your fists with fire, cold, or lightning and strike.", cost=6, power=1.45),
    "tiger claw": _sk("strike", "Fast Tiger claw rake. Scales with focus, double claw, and poison claw.", cost=5, power=1.40),
    "dragon tail sweep": _sk("aoe", "Agile Dragon tail sweep across all foes, with a chance to knock down.", cost=8, power=1.25),
    "power kick": _sk("strike", "A heavy spinning kick that hits hard and can stagger a foe.", cost=5, power=1.55),
    "dragonfist": _sk("strike", "Ancient Wyrmfist blow that punches through 25% of armour.", cost=8, power=1.95),
    "nerve strike": _sk("strike", "Crane strike on nerve clusters that weakens foe blows for 3 rounds.", cost=6, power=1.25),
    "pluck the thorn": _sk("strike", "Crane deflection that knocks a foe's weapon off line for 3 rounds.", cost=6, power=1.10),
    "viper strike": _sk("strike", "Fast Snake puncture that opens a bleeding wound.", cost=6, power=1.35),
    "snake gaze": _sk("strike", "Rapid Snake flurry landing 2 to 3 fast punches in one motion.", cost=9, power=0.75),
    "pounce attack": _sk("strike", "Leaping Tiger opener that hits harder on the first strike.", cost=6, power=1.60, aliases=("pounce",)),
    "force of will": _sk("aoe", "Strike every foe in the room with a sweeping wave of chi.", cost=10, power=1.30),
    "neutralize fists": _sk("strike", "Discharge your elemental fist imbue in a sharp elemental burst.", cost=4, power=1.40),

    # --- Nightblade active strikes & AoE ---
    "kick": _sk("strike", "A sharp balance kick that works armed or unarmed.", cost=3, power=1.15),
    "whirlwind attack": _sk("aoe", "Spin through every foe in the room. Double-spins with advanced whirlwind.", cost=8, power=1.30),
    "fatal strike": _sk("strike", "Find the heart for a killing blow. Massive bonus below 35% HP.", cost=10, power=2.10),
    "strangle": _sk("strike", "Garrote a foe, choking off its action for 1 to 2 rounds.", cost=9, power=1.20),

    # --- Poison Brewer ---
    "brew confusing poison": _sk("utility", "Brew a vial of confusing poison that rattles enemy aim.", cost=5),
    "brew numbing poison": _sk("utility", "Brew a vial of numbing poison that weakens enemy blows.", cost=5),
    "brew paralyzing poison": _sk("utility", "Brew a vial of paralyzing poison that can lock limbs.", cost=6),
    "brew lethal poison": _sk("utility", "Brew a vial of lethal venom that burns HP each round.", cost=6),
    "brew stunning poison": _sk("utility", "Brew a vial of stunning poison with a stun proc chance.", cost=6),
    "apply poison": _sk("utility", "Coat your wielded blade with a brewed poison vial.", cost=3),
    "mastery of poisons": _sk("passive", "Improves brewed poison potency, charges, and proc chance."),

    # --- Trickster ---
    "art of deception": _sk("passive", "Raises success and duration of all Trickster deceptions."),
    "confuse opponent": _sk("utility", "Whisper a deception that makes an enemy strike itself.", cost=6, aliases=("confuse",)),
    "anger opponent": _sk("utility", "Enrage a foe up to 3 stacks: lowers its guard while raising its fury.", cost=5, aliases=("anger",)),
    "intimidate opponent": _sk("utility", "Rattle a foe so its blows hit softer for 4 rounds.", cost=5, aliases=("intimidate",)),
    "fast talk": _sk("utility", "Distract a foe mid-fight so it loses its next turn.", cost=6),
    "conceal skill": _sk("buff", "Hide your preparation so your next active skill hits 25% harder.", cost=5),
    "pickpocket": _sk("utility", "Lift coins from a humanoid foe before or during trouble.", cost=4),
    "hide": _sk("utility", "Fade into the background of a room unseen.", cost=4),
    "false alliance": _sk("utility", "Talk a non-boss foe out of combat under a brief false truce.", cost=12),
    "disarm": _sk("utility", "Knock a foe's weapon aside, cutting its physical damage for 4 rounds.", cost=6),

    # --- Shadow crafting / control ---
    "shadow lore": _sk("passive", "Deepens shadow spell power and shadow companion strength."),
    "shadow control": _sk("passive", "Lets you sustain split shadows and extends shadow duration."),
    "stretch shadow": _sk("buff", "Pour vitality into your awakened shadow for +25% strike power.", cost=6),
    "shadow manipulation": _sk("passive", "Improves armour woven with shape shadow."),
    "shape shadow": _sk("buff", "Weave living shadows at your feet into silent armour.", cost=7),
    "split shadow": _sk("buff", "Split your awakened shadow into two fighting shadows.", cost=9),
    "mastery of shadows": _sk("passive", "Enhances all shadow spells, shadow stealth, and companions."),
    "manipulate aura": _sk("buff", "Attune your blade aura to fire, cold, lightning, or shadow.", cost=6),

    # --- Active buffs, recovery & utility ---
    "meditation": _sk("buff", "Sit still out of combat to restore HP, EP, and SP.", cost=0),
    "restore self": _sk("buff", "Draw chi inward to mend HP and endurance even in a fight.", cost=6),
    "focus chi": _sk("buff", "Focus inner chi into +15% to +25% melee damage.", cost=5),
    "empower will": _sk("buff", "Harden your will for stun resistance and +10% crit chance.", cost=6),
    "inner peace": _sk("buff", "Calm focus that boosts crit chance and endurance recovery.", cost=5),
    "split essence": _sk("buff", "Project a faint double that grants +12% to +20% dodge.", cost=6),
    "chi of yin": _sk("ward", "Prepare a defensive chi guard that retaliates when struck.", cost=6),
    "chi of yang": _sk("buff", "Balance offence and defence, empowering chi of yin and melee blows.", cost=6),
    "style preference": _sk("utility", "Commit to an animal stance for +20% stronger bonuses in it.", cost=2),
    "bouncing toad": _sk("ward", "Active toad leaps granting dodge and softer incoming blows.", cost=5),
    "toad armor": _sk("buff", "Deaden your skin to pain for 10% to 18% physical reduction.", cost=5),
    "dragon possession": _sk("buff", "Channel ancient wyrm power for +25% damage, +10% armour, +15% crit.", cost=10),
    "essence eye": _sk("utility", "Read your active buffs, cooldowns, and your target's state.", cost=0),
    "flight": _sk("utility", "Slip cleanly out of a bad fight through an available exit.", cost=4),
    "limber up": _sk("buff", "Loosen joints for +10% dodge, better sleight, and a small EP lift.", cost=3),
    "acrobat stance": _sk("buff", "Nimble acrobat posture granting +10% dodge and +10% crit.", cost=4),
    "sleight of hand": _sk("utility", "Pick up a room item quietly without alerting onlookers.", cost=2),
    "track": _sk("utility", "Read tracks and scent trails in this and adjacent rooms.", cost=3),
    "honed perception": _sk("buff", "Clear your mind to spot hidden threats and boost accuracy.", cost=5),
    "sharpen weapon": _sk("buff", "Hone your piercing blade for +15% to +25% melee damage.", cost=5),

    # --- Passives (all wired into real combat math) ---
    "flesh of stone": _sk("passive", "Mental toughness that reduces incoming physical damage."),
    "honor of the gods": _sk("passive", "Spiritual favour granting tougher health and mitigation."),
    "endowment of the gods": _sk("passive", "Spiritual endurance that lowers skill EP costs."),
    "off hand attack": _sk("passive", "Use every limb unarmed for an extra-hit chance."),
    "defensive maneuvers": _sk("passive", "Block and slip blows with finesse, boosting dodge."),
    "stun": _sk("passive", "Raises your percentage chance to stun foes in combat."),
    "fists of fury": _sk("passive", "Unarmed speed that grants multi-hit procs in combat."),
    "deliver criticals": _sk("passive", "Increases critical hit chance on martial strikes."),
    "defensive prowess": _sk("passive", "Amplifies all defensive skills, adding dodge and armour."),
    "resist pain": _sk("passive", "Shrug off blows to take less damage in battle."),
    "counter dodge": _sk("passive", "Read and punish enemy dodges for surer hits."),
    "motion control": _sk("passive", "Economical movement that adds dodge and trims EP cost."),
    "mastery of chi": _sk("passive", "Strengthens chi bolt, restore self, focus chi, and fists of legend."),
    "soul of the crane": _sk("passive", "Perfects Crane stance and Crane techniques."),
    "cranes gait": _sk("passive", "Fluid Crane footwork that adds dodge and counter force."),
    "martial parry": _sk("passive", "Knock aside enemy blows unarmed, reducing damage taken."),
    "chi polarity": _sk("passive", "Extends duration and power of fists of elements."),
    "fire fists": _sk("passive", "Improves fire proficiency for elemental fists."),
    "freezing fists": _sk("passive", "Improves cold proficiency for elemental fists."),
    "lightning fists": _sk("passive", "Improves lightning proficiency for elemental fists."),
    "soul of the snake": _sk("passive", "Perfects Snake stance and Snake techniques."),
    "enhance criticals": _sk("passive", "Increases critical hit damage on martial blows."),
    "armor piercing": _sk("passive", "Find seams in armour for stronger piercing and martial hits."),
    "fury of the snake": _sk("passive", "Adds speed and extra-hit chance in unarmed combat."),
    "lightning strike": _sk("passive", "Accelerates martial attack skills with extra-hit procs."),
    "soul of the tiger": _sk("passive", "Perfects Tiger stance and Tiger techniques."),
    "double claw attack": _sk("passive", "Chance to land a second strike during tiger claw."),
    "tiger aggression": _sk("passive", "Relentless Tiger instinct adding melee damage and extra hits."),
    "focus tiger claw": _sk("passive", "Drives tiger claw deeper through enemy defences."),
    "soul of the toad": _sk("passive", "Perfects Toad stance and Toad techniques."),
    "toad leg power": _sk("passive", "Channels full body weight into kicks and unarmed blows."),
    "mind over body": _sk("passive", "Endure punishment longer with damage and stun resistance."),
    "forged ego": _sk("passive", "Ignore a share of incoming physical hits."),
    "soul of the dragon": _sk("passive", "Perfects Dragon stance and Dragon techniques."),
    "dragon strength": _sk("passive", "Raw wyrm power boosting unarmed damage."),
    "sharpen claw": _sk("passive", "Turns claw attacks vicious with bonus damage and crit."),
    "nature of the beast": _sk("passive", "Innate Dragon resistance against physical and magic blows."),
    "dragon reflexes": _sk("passive", "Lightning-fast reflexes adding dodge even against packs."),
    "poison claw": _sk("passive", "Coats tiger claw strikes in a venomous DoT."),
    "scaled hide": _sk("passive", "Hardened skin reducing mundane physical damage."),
    "weapon skill piercing": _sk("passive", "Mastery of daggers and piercing weapons."),
    "weapon skill slashing": _sk("passive", "Mastery of slashing blades."),
    "tumbling": _sk("passive", "Acrobatic rolls that add dodge and shrug off knockdowns."),
    "double stab": _sk("passive", "Chance to land a second dagger stab automatically."),
    "knowledge of pressure points": _sk("passive", "Vital-organ knowledge boosting stab and backstab damage."),
    "multiweapons": _sk("passive", "Fight effectively with multiple weapons for bonus hits."),
    "triple stab": _sk("passive", "Chance to land a third dagger stab in a chain."),
    "art of concealment": _sk("passive", "Slip into rooms unseen and strengthen stealth."),
    "piercing weapons mastery": _sk("passive", "Deep mastery of piercing weapons, boosting damage and crit."),
    "psychotic stabbing": _sk("passive", "Frantic stabbing flurry chance on dagger strikes."),
    "uncanny stabbing": _sk("passive", "Peak Silent Hand stabbing precision and damage."),
    "advanced whirlwind attack": _sk("passive", "Spin twice during whirlwind attack for an extra hit."),
    "unbelievable stealth": _sk("passive", "Near-invisible stealth with longer duration and ambush bonus."),
    "inflict pain": _sk("passive", "Increases pain and bleed damage of all melee attacks."),
    "uncanny dodge": _sk("passive", "Anticipate enemy swings to avoid blows altogether."),
    "art of assassination": _sk("passive", "Raises fatal strike and backstab lethality."),
    "doublehit": _sk("passive", "Chance to score an extra melee hit in combat."),
}

# ------------------------------------------------------------------ Evennia buffs
def _mk_buff(cls_name, key, name, duration=300):
    return type(cls_name, (BaseBuff,), {
        "key": key, "name": name, "duration": duration, "refresh": True, "unique": True,
    })

FocusChiBuff = _mk_buff("FocusChiBuff", "an_focus_chi", "Focus Chi", 180)
EmpowerWillBuff = _mk_buff("EmpowerWillBuff", "an_empower_will", "Empower Will", 300)
InnerPeaceBuff = _mk_buff("InnerPeaceBuff", "an_inner_peace", "Inner Peace", 300)
SplitEssenceBuff = _mk_buff("SplitEssenceBuff", "an_split_essence", "Split Essence", 180)
ChiOfYinBuff = _mk_buff("ChiOfYinBuff", "an_chi_of_yin", "Chi of Yin", 240)
ChiOfYangBuff = _mk_buff("ChiOfYangBuff", "an_chi_of_yang", "Chi of Yang", 300)
BouncingToadBuff = _mk_buff("BouncingToadBuff", "an_bouncing_toad", "Bouncing Toad", 240)
ToadArmorBuff = _mk_buff("ToadArmorBuff", "an_toad_armor", "Toad Armor", 300)
DragonPossessionBuff = _mk_buff("DragonPossessionBuff", "an_dragon_possession", "Dragon Possession", 120)
ElementalFistsBuff = _mk_buff("ElementalFistsBuff", "an_elemental_fists", "Elemental Fists", 300)
DarknessAuraBuff = _mk_buff("DarknessAuraBuff", "an_darkness_aura", "Darkness Aura", 300)
FlutteringWallBuff = _mk_buff("FlutteringWallBuff", "an_fluttering_wall", "Fluttering Wall", 300)
ShadedAllyBuff = _mk_buff("ShadedAllyBuff", "an_shaded_ally", "Shaded Ally", 300)
ShadowArmorBuff = _mk_buff("ShadowArmorBuff", "an_shadow_armor", "Shadow Armor", 900)
ShadowCompanionBuff = _mk_buff("ShadowCompanionBuff", "an_shadow_companion", "Awakened Shadow", 300)
PoisonCoatBuff = _mk_buff("PoisonCoatBuff", "an_poison_coat", "Poison Coat", 600)
LimberUpBuff = _mk_buff("LimberUpBuff", "an_limber_up", "Limber Up", 300)
AcrobatStanceBuff = _mk_buff("AcrobatStanceBuff", "an_acrobat_stance", "Acrobat Stance", 600)
ConcealSkillBuff = _mk_buff("ConcealSkillBuff", "an_conceal_skill", "Concealed Skill", 60)
HonedPerceptionBuff = _mk_buff("HonedPerceptionBuff", "an_honed_perception", "Honed Perception", 300)
SharpenWeaponBuff = _mk_buff("SharpenWeaponBuff", "an_sharpen_weapon", "Sharpened Blade", 600)
AuraShiftBuff = _mk_buff("AuraShiftBuff", "an_aura_shift", "Manipulated Aura", 300)

ALL_BUFF_KEYS = (
    "an_focus_chi", "an_empower_will", "an_inner_peace", "an_split_essence",
    "an_chi_of_yin", "an_chi_of_yang", "an_bouncing_toad", "an_toad_armor",
    "an_dragon_possession", "an_elemental_fists", "an_darkness_aura",
    "an_fluttering_wall", "an_shaded_ally", "an_shadow_armor", "an_shadow_companion",
    "an_poison_coat", "an_limber_up", "an_acrobat_stance", "an_conceal_skill",
    "an_honed_perception", "an_sharpen_weapon", "an_aura_shift",
)


def _buff_handler(obj):
    try:
        from evennia.contrib.rpg.buffs import BuffHandler
        h = getattr(obj, "buffs", None)
        if isinstance(h, BuffHandler):
            return h
        return BuffHandler(obj)
    except Exception:
        return None


def has_buff(obj, key):
    h = _buff_handler(obj)
    if h is None:
        return False
    try:
        b = h.get(key)
        if b is None:
            return False
        if b.timeleft is not None and b.timeleft <= 0:
            return False
        return True
    except Exception:
        return False


def add_buff(obj, buff_cls, duration=None):
    h = _buff_handler(obj)
    if h is not None:
        kw = {"duration": duration} if duration is not None else {}
        h.add(buff_cls, **kw)


def remove_buff(obj, key):
    h = _buff_handler(obj)
    if h is not None:
        try:
            h.remove(key)
        except Exception:
            pass


def _cd(obj):
    try:
        from world.evennia_systems import cooldowns_of
        return cooldowns_of(obj)
    except Exception:
        return None


def _cd_check(char, cd_key, label):
    cd = _cd(char)
    if cd is None:
        return None
    try:
        left = cd.time_left(cd_key)
        if left and left > 0:
            return "You need %d s before using %s again." % (int(round(left)), label)
    except Exception:
        pass
    return None


def _cd_set(char, cd_key, seconds):
    cd = _cd(char)
    if cd is not None:
        try:
            cd.add(cd_key, seconds)
        except Exception:
            pass


# ------------------------------------------------------------------ helpers
def _m(char, key):
    try:
        from world import prestige
        return float(prestige.mastery(char, key))
    except Exception:
        return 0.0


def _knows(char, key):
    try:
        from world import prestige
        return prestige.knows(char, key)
    except Exception:
        return False


def _practice(char, key):
    try:
        from world import prestige
        prestige.practice(char, key)
    except Exception:
        pass


def _name(obj):
    if obj is None:
        return "your foe"
    return getattr(obj.db, "short_name", None) or obj.key


def _pay_ep(char, skill, base_cost):
    if base_cost <= 0:
        return True
    # Endowment of the gods and motion control trim EP costs
    disc = 1.0
    if _knows(char, "endowment of the gods"):
        disc -= 0.15 * _m(char, "endowment of the gods") / 100.0
    if _knows(char, "motion control"):
        disc -= 0.10 * _m(char, "motion control") / 100.0
    cost = max(1, int(round(base_cost * max(0.55, disc))))
    from world import combat
    combat.ensure_player_stats(char)
    ep = int(char.db.ep or 0)
    if ep < cost:
        char.msg("You need %d endurance for %s (%d left)." % (cost, skill, ep))
        return False
    char.db.ep = ep - cost
    return True


def _consume_conceal_bonus(char):
    if has_buff(char, "an_conceal_skill"):
        remove_buff(char, "an_conceal_skill")
        return 1.25
    return 1.0


def _style_pref_bonus(char, style_name):
    pref = getattr(char.db, "ashen_style_preference", None)
    return 1.20 if pref == style_name else 1.0


def _soul_mult(char, style_name):
    key = "soul of the %s" % style_name
    if _knows(char, key):
        return 1.0 + 0.20 * _m(char, key) / 100.0
    return 1.0


def _deal_hit(char, target, mult, verb="strike", skill=None, armor_pierce=0.0, bonus_crit=0.0):
    from world import ashen_fist as AF, combat, guild_spike
    if AF.is_unconscious(target):
        AF.wake(target, "%s jolts awake." % _name(target).capitalize())
    low, high = combat.player_damage_range(char)
    raw = random.randint(low, high)
    conceal = _consume_conceal_bonus(char)
    # Anger stacks on target increase damage taken by +10% per stack
    anger = int(getattr(target.ndb, "an_anger_stacks", 0) or 0)
    anger_mult = 1.0 + 0.10 * min(3, anger)
    # Armor piercing passive
    ap = armor_pierce + (0.15 * _m(char, "armor piercing") / 100.0 if _knows(char, "armor piercing") else 0.0)
    dmg = max(1, int(round(raw * mult * conceal * anger_mult * (1.0 + ap * 0.5))))
    # Crit check
    crit_c = 0.08 + bonus_crit
    if _knows(char, "deliver criticals"):
        crit_c += 0.10 * _m(char, "deliver criticals") / 100.0
    if has_buff(char, "an_empower_will"):
        crit_c += 0.10
    if has_buff(char, "an_inner_peace"):
        crit_c += 0.10
    if has_buff(char, "an_dragon_possession"):
        crit_c += 0.15
    if has_buff(char, "an_acrobat_stance"):
        crit_c += 0.10
    if has_buff(char, "an_honed_perception"):
        crit_c += 0.10
    from world import ashen_martial as _AM
    _helpless = bool(target.db.is_monster and _AM.helpless(target))
    if _helpless:
        crit_c += _AM.HELPLESS_CRIT
        dmg = max(1, int(round(dmg * _AM.HELPLESS_MULT)))
        is_crit = random.random() < min(0.90, crit_c)
    else:
        is_crit = random.random() < min(0.65, crit_c)
    if is_crit:
        cmult = 1.45 + (0.30 * _m(char, "enhance criticals") / 100.0 if _knows(char, "enhance criticals") else 0.0)
        dmg = int(round(dmg * cmult))
    try:
        _cap = guild_spike.crit_cap(char.db.level)
        from world import high_combat
        _ratio = high_combat.ratio(char.db.level)
        if _ratio > 1.0:
            _cap = max(_cap, int(round(_cap * _ratio)), low if not is_crit else high * 2)
        dmg = min(dmg, _cap)
    except Exception:
        pass
    if _helpless:
        dmg = _AM.crit_bonus(target, dmg, is_crit)
    from world import combat_support
    dmg, _support_notes = combat_support.physical_bonus(char, target, dmg, is_crit)
    target.db.hp = int(target.db.hp or 0) - dmg
    if skill:
        _practice(char, skill)
    tag = " (critical)" if is_crit else ""
    line = "[%d] Your %s hits %s%s." % (dmg, verb, _name(target), tag)
    # Poison coat proc on melee hit
    extra_lines = _maybe_proc_poison(char, target)
    if _helpless:
        extra_lines = ["You exploit your helpless foe."] + list(extra_lines)
    extra_lines = list(_support_notes) + list(extra_lines)
    extra_lines += _AM.existing_skill_effect(char, target, skill, dmg, is_crit)
    extra_lines += _AM.crit_chain(char, target, is_crit)
    return dmg, [line] + extra_lines, is_crit


def _finish(char, target, lines):
    from world import combat
    for line in lines:
        if line:
            char.msg(line)
    if int(target.db.hp or 0) <= 0:
        combat.monster_died(char, target)
    elif not combat.in_combat(char):
        combat.start_combat(char, target, announce=False)


def _apply_paralyze(char, target, ability_key, rounds=1):
    try:
        from world import combat_control
        if hasattr(combat_control, "PARALYZE_ABILITIES"):
            combat_control.PARALYZE_ABILITIES.setdefault(
                ability_key,
                {"name": ability_key.title(), "min_rounds": 1, "max_rounds": max(1, rounds), "base_chance": 0.55, "apply_line": "{target} is locked in place ({rounds} rounds)!", "room_line": "{attacker} locks {target} in place!"},
            )
        if hasattr(combat_control, "try_apply_paralyze"):
            res = combat_control.try_apply_paralyze(char, target, ability_key)
            if isinstance(res, dict):
                return res
        return combat_control.apply_stun(target, rounds=rounds, attacker=char)
    except Exception:
        return {"applied": False}


def _find_foe(char, target_text, verb):
    from commands.prestige import _find_monster
    return _find_monster(char, (target_text or "").strip(), verb)


# ------------------------------------------------------------------ poisons
POISON_TYPES = {
    "confusing": ("brew confusing poison", "rattles the foe's aim"),
    "numbing": ("brew numbing poison", "weakens the foe's blows"),
    "paralyzing": ("brew paralyzing poison", "locks the foe's limbs"),
    "lethal": ("brew lethal poison", "burns health every round"),
    "stunning": ("brew stunning poison", "can stun the foe mid-fight"),
}


def poison_vials(char):
    d = dict(getattr(char.db, "an_poison_vials", None) or {})
    return d


def do_brew_poison(char, kind):
    skill = "brew %s poison" % kind
    if not _knows(char, skill):
        return ["You have not learned %s." % skill]
    err = _cd_check(char, "an_brew", skill)
    if err:
        return [err]
    if not _pay_ep(char, skill, ABILITY_SPECS[skill]["cost"]):
        return []
    vials = poison_vials(char)
    vials[kind] = int(vials.get(kind, 0)) + 1
    char.db.an_poison_vials = vials
    _practice(char, skill)
    if _knows(char, "mastery of poisons"):
        _practice(char, "mastery of poisons")
    _cd_set(char, "an_brew", 15)
    return [PROSE.pick("poison_brew"), "Brewed 1 %s poison vial (%d carried)." % (kind, vials[kind])]


def do_apply_poison(char, args=""):
    if not _knows(char, "apply poison"):
        return ["You have not learned apply poison."]
    vials = poison_vials(char)
    want = (args or "").strip().lower().replace(" poison", "")
    if want and want in POISON_TYPES:
        if int(vials.get(want, 0)) <= 0:
            return ["You have no %s poison vials. Brew one first." % want]
        chosen = want
    else:
        avail = [k for k in ("lethal", "paralyzing", "stunning", "numbing", "confusing") if int(vials.get(k, 0)) > 0]
        if not avail:
            return ["You have no brewed poison vials to apply."]
        chosen = avail[0]
    if not _pay_ep(char, "apply poison", 3):
        return []
    vials[chosen] = max(0, int(vials.get(chosen, 0)) - 1)
    char.db.an_poison_vials = vials
    charges = 6 + int(round(6 * _m(char, "apply poison") / 100.0)) + int(round(4 * _m(char, "mastery of poisons") / 100.0))
    char.db.an_active_poison = chosen
    char.db.an_poison_charges = charges
    add_buff(char, PoisonCoatBuff, duration=600)
    _practice(char, "apply poison")
    return [PROSE.pick("poison_apply"), "Your blade is coated in %s poison (%d hits)." % (chosen, charges)]


def _maybe_proc_poison(char, target):
    if not has_buff(char, "an_poison_coat") or int(target.db.hp or 0) <= 0:
        return []
    kind = getattr(char.db, "an_active_poison", None)
    charges = int(getattr(char.db, "an_poison_charges", 0) or 0)
    if not kind or charges <= 0:
        remove_buff(char, "an_poison_coat")
        return []
    char.db.an_poison_charges = charges - 1
    if charges - 1 <= 0:
        remove_buff(char, "an_poison_coat")
    pot = 1.0 + 0.5 * _m(char, "mastery of poisons") / 100.0
    lines = []
    if kind == "lethal":
        target.ndb.an_poison_dot_rounds = 3
        target.ndb.an_poison_dot_dmg = max(3, int(round(6 * pot + 0.8 * int(char.db.level or 1))))
        lines.append("Lethal poison sinks into %s." % _name(target))
    elif kind == "numbing":
        target.ndb.an_numbed_until = time.time() + 18
        lines.append("Numbing poison slows %s's swings." % _name(target))
    elif kind == "confusing":
        if random.random() < min(0.55, 0.25 * pot):
            target.ndb.an_confused_rounds = max(1, int(getattr(target.ndb, "an_confused_rounds", 0) or 0))
            lines.append("Confusing poison clouds %s's mind." % _name(target))
    elif kind == "paralyzing":
        if random.random() < min(0.35, 0.18 * pot):
            try:
                from world import combat_control
                res = _apply_paralyze(char, target, "paralyzing poison", rounds=1)
                if res.get("applied"):
                    lines.append("Paralyzing poison locks %s's limbs." % _name(target))
            except Exception:
                pass
    elif kind == "stunning":
        if random.random() < min(0.35, 0.20 * pot):
            try:
                from world import combat_control
                res = combat_control.apply_stun(target, rounds=1, attacker=char)
                if res.get("applied"):
                    lines.append("Stunning poison jolts %s senseless." % _name(target))
            except Exception:
                pass
    return lines


# ------------------------------------------------------------------ active skills
def do_active_skill(char, key, target_text=""):
    """Execute any Ashen Fist or Nightblade active skill with a real effect."""
    spec = ABILITY_SPECS.get(key)
    if spec is None:
        return False
    if not _knows(char, key):
        char.msg("You have not learned %s." % key)
        return True

    # Poison brewing & application
    if key.startswith("brew ") and key.endswith(" poison"):
        kind = key[5:-7].strip()
        for line in do_brew_poison(char, kind):
            char.msg(line)
        return True
    if key == "apply poison":
        for line in do_apply_poison(char, target_text):
            char.msg(line)
        return True

    # Style preference
    if key == "style preference":
        arg = (target_text or "").strip().lower()
        if arg not in ("tiger", "toad", "crane", "snake", "dragon"):
            cur = getattr(char.db, "ashen_style_preference", None) or "none"
            char.msg("Current style preference: %s. Usage: use style preference <tiger|toad|crane|snake|dragon>" % cur)
            return True
        if not _pay_ep(char, key, 2):
            return True
        char.db.ashen_style_preference = arg
        _practice(char, key)
        char.msg("You commit your training to the %s style (+20%% stance and form bonus)." % arg)
        return True

    # Fists of elements (imbue + strike)
    if key == "fists of elements":
        elem = (target_text or "").strip().lower()
        if elem in ("fire", "cold", "frost", "ice", "lightning", "storm"):
            norm = "cold" if elem in ("cold", "frost", "ice") else ("lightning" if elem in ("lightning", "storm") else "fire")
            if not _pay_ep(char, key, 5):
                return True
            dur = int(300 * (1.0 + 0.5 * _m(char, "chi polarity") / 100.0))
            char.db.an_fist_element = norm
            add_buff(char, ElementalFistsBuff, duration=dur)
            _practice(char, key)
            char.msg(PROSE.pick("elemental", t="the air"))
            char.msg("Your fists take on %s energy for %d minutes." % (norm, max(1, dur // 60)))
            return True
        # Otherwise strike with current element (or auto-imbue fire)
        target, err = _find_foe(char, target_text, key)
        if err:
            char.msg(err)
            return True
        if not _pay_ep(char, key, 6):
            return True
        elem = getattr(char.db, "an_fist_element", None) or "fire"
        if not has_buff(char, "an_elemental_fists"):
            char.db.an_fist_element = elem
            add_buff(char, ElementalFistsBuff, duration=300)
        prof_key = {"fire": "fire fists", "cold": "freezing fists", "lightning": "lightning fists"}[elem]
        mult = 1.45 + 0.45 * _m(char, key) / 100.0 + (0.35 * _m(char, prof_key) / 100.0 if _knows(char, prof_key) else 0.0)
        _, lines, _ = _deal_hit(char, target, mult, verb="%s fist" % elem, skill=key)
        _finish(char, target, [PROSE.pick("elemental", t=_name(target))] + lines)
        return True

    if key == "neutralize fists":
        if not has_buff(char, "an_elemental_fists"):
            char.msg("Your fists hold no elemental charge to neutralize.")
            return True
        elem = getattr(char.db, "an_fist_element", "fire")
        remove_buff(char, "an_elemental_fists")
        char.db.an_fist_element = None
        _practice(char, key)
        from world import combat
        if target_text or combat.in_combat(char):
            target, err = _find_foe(char, target_text, key)
            if not err and target is not None:
                mult = 1.55 + 0.5 * _m(char, key) / 100.0
                _, lines, _ = _deal_hit(char, target, mult, verb="%s discharge" % elem, skill=key)
                _finish(char, target, ["You release your %s charge straight into %s." % (elem, _name(target))] + lines)
                return True
        char.msg("You ground your %s charge cleanly into the floor." % elem)
        return True

    # Manipulate aura
    if key == "manipulate aura":
        elem = (target_text or "shadow").strip().lower()
        if elem not in ("fire", "cold", "lightning", "shadow"):
            elem = "shadow"
        if not _pay_ep(char, key, 6):
            return True
        char.db.an_blade_aura = elem
        add_buff(char, AuraShiftBuff, duration=300)
        _practice(char, key)
        char.msg(PROSE.pick("shadow_craft"))
        char.msg("Your blade aura shifts to %s (+20%% weapon damage)." % elem)
        return True

    # Recovery & utility
    if key == "meditation":
        from world import combat, spells
        if combat.in_combat(char):
            char.msg("You cannot meditate while someone is swinging at you.")
            return True
        err = _cd_check(char, "an_meditation", "meditation")
        if err:
            char.msg(err)
            return True
        combat.ensure_player_stats(char)
        spells.ensure_sp(char)
        scale = 0.20 + 0.20 * _m(char, key) / 100.0
        hp_g = max(8, int(round(int(char.db.max_hp or 50) * scale)))
        ep_g = max(8, int(round(int(char.db.max_ep or 50) * scale)))
        sp_g = max(6, int(round(int(char.db.max_sp or 40) * scale)))
        char.db.hp = min(int(char.db.max_hp), int(char.db.hp) + hp_g)
        char.db.ep = min(int(char.db.max_ep), int(char.db.ep) + ep_g)
        char.db.sp = min(int(char.db.max_sp), int(char.db.sp) + sp_g)
        _practice(char, key)
        _cd_set(char, "an_meditation", 20)
        char.msg(PROSE.pick("recovery"))
        char.msg("Recovered +%d HP, +%d EP, +%d SP." % (hp_g, ep_g, sp_g))
        return True

    if key == "restore self":
        from world import combat
        err = _cd_check(char, "an_restore_self", "restore self")
        if err:
            char.msg(err)
            return True
        if not _pay_ep(char, key, 6):
            return True
        combat.ensure_player_stats(char)
        chi_b = 1.0 + 0.4 * _m(char, "mastery of chi") / 100.0
        hp_g = max(12, int(round((15 + 3 * int(char.db.level or 1)) * (1.0 + 0.5 * _m(char, key) / 100.0) * chi_b)))
        char.db.hp = min(int(char.db.max_hp), int(char.db.hp) + hp_g)
        _practice(char, key)
        _cd_set(char, "an_restore_self", 30)
        char.msg(PROSE.pick("recovery"))
        char.msg("Inner chi restores %d HP (%d/%d)." % (hp_g, int(char.db.hp), int(char.db.max_hp)))
        return True

    if key == "essence eye":
        from world import combat
        combat.ensure_player_stats(char)
        active = []
        h = _buff_handler(char)
        if h is not None:
            for bk in ALL_BUFF_KEYS:
                try:
                    b = h.get(bk)
                    if b is not None and (b.timeleft is None or b.timeleft > 0):
                        active.append("%s (%ds)" % (b.name, int(b.timeleft or 0)))
                except Exception:
                    pass
        _practice(char, key)
        char.msg(PROSE.pick("utility"))
        char.msg("Readiness: HP %d/%d, EP %d/%d, SP %d/%d." % (
            int(char.db.hp or 0), int(char.db.max_hp or 0),
            int(char.db.ep or 0), int(char.db.max_ep or 0),
            int(char.db.sp or 0), int(char.db.max_sp or 0),
        ))
        char.msg("Active buffs: %s." % (", ".join(active) if active else "none"))
        tgt = getattr(char.ndb, "combat_target", None)
        if tgt is not None and int(getattr(tgt.db, "hp", 0) or 0) > 0:
            char.msg("Target %s: %d/%d HP." % (_name(tgt), int(tgt.db.hp), int(tgt.db.max_hp or 1)))
        return True

    if key == "flight":
        from world import combat, travel_eligibility

        if not travel_eligibility.travel_allowed(char):
            return True
        err = _cd_check(char, "an_flight", "flight")
        if err:
            char.msg(err)
            return True
        if not _pay_ep(char, key, 4):
            return True
        loc = char.location
        exits = [o for o in (loc.contents if loc else []) if getattr(o, "destination", None)]
        if combat.in_combat(char):
            try:
                combat.stop_combat(char)
            except Exception:
                char.ndb.combat_target = None
        _practice(char, key)
        _cd_set(char, "an_flight", 15)
        if exits:
            ex = random.choice(exits)
            char.msg("You slip past the fight and vanish toward %s." % ex.key)
            char.move_to(ex.destination, quiet=True)
        else:
            char.msg("You break contact and fade back from the fight.")
        return True

    if key == "sleight of hand":
        loc = char.location
        want = (target_text or "").strip().lower()
        if not want:
            char.msg("Sleight of hand what? Usage: use sleight of hand <item>")
            return True
        if not _pay_ep(char, key, 2):
            return True
        item = None
        for o in (loc.contents if loc else []):
            if o is char or getattr(o.db, "is_monster", False) or getattr(o, "destination", None):
                continue
            if getattr(o, "has_account", False):
                continue
            if want in (o.key or "").lower():
                item = o
                break
        if item is None:
            char.msg("You see no %s loose enough to pocket." % want)
            return True
        item.move_to(char, quiet=True)
        _practice(char, key)
        char.msg("You palm %s without a sound." % item.key)
        return True

    if key == "track":
        if not _pay_ep(char, key, 3):
            return True
        loc = char.location
        want = (target_text or "").strip().lower()
        found = []
        if loc:
            for o in loc.contents:
                if getattr(o.db, "is_monster", False) and int(getattr(o.db, "hp", 0) or 0) > 0:
                    if not want or want in _name(o).lower():
                        found.append("%s (here)" % _name(o))
            for ex in loc.contents:
                dest = getattr(ex, "destination", None)
                if not dest:
                    continue
                for o in dest.contents:
                    if getattr(o.db, "is_monster", False) and int(getattr(o.db, "hp", 0) or 0) > 0:
                        if not want or want in _name(o).lower():
                            found.append("%s (%s)" % (_name(o), ex.key))
        _practice(char, key)
        char.msg(PROSE.pick("utility"))
        if found:
            char.msg("Tracks lead to: %s." % ", ".join(found[:6]))
        else:
            char.msg("No fresh tracks match %s nearby." % (want or "anything"))
        return True

    if key == "hide":
        from world import ashen_fist as AF
        out = AF.do_stealth(char) if _knows(char, "stealth") else None
        if out is None:
            from world import combat
            if combat.in_combat(char):
                char.msg("You cannot hide in the middle of a fight.")
                return True
            if not _pay_ep(char, key, 4):
                return True
            dur = 120 + (60 if _knows(char, "unbelievable stealth") else 0)
            add_buff(char, AF.StealthBuff, duration=dur)
            _practice(char, key)
            char.msg(PROSE.pick("utility"))
            char.msg("You fade quietly into the shadows.")
        else:
            _practice(char, key)
            char.msg(out)
        return True

    # Self-buffs via Evennia contrib.rpg.buffs
    BUFF_MAP = {
        "focus chi": (FocusChiBuff, 180, "chi", "Inner chi sharpens your blows (+20% melee damage)."),
        "empower will": (EmpowerWillBuff, 300, "chi", "Your will hardens (+20% control resist, +10% crit)."),
        "inner peace": (InnerPeaceBuff, 300, "recovery", "Stillness settles in (+10% crit, steadier endurance)."),
        "split essence": (SplitEssenceBuff, 180, "chi", "A faint double shimmers beside you (+15% dodge)."),
        "chi of yin": (ChiOfYinBuff, 240, "chi", "Your defensive chi waits to answer every blow."),
        "chi of yang": (ChiOfYangBuff, 300, "chi", "Offensive chi surges (+15% damage, empowers chi of yin)."),
        "bouncing toad": (BouncingToadBuff, 240, "animal_strike", "Springy toad leaps make you harder to pin (+12% dodge)."),
        "toad armor": (ToadArmorBuff, 300, "animal_strike", "Your skin deadens against physical blows (-14% damage taken)."),
        "dragon possession": (DragonPossessionBuff, 120, "animal_strike", "Ancient wyrm ferocity floods your limbs (+25% dmg, +15% crit)."),
        "limber up": (LimberUpBuff, 300, "utility", "You loosen up (+10% dodge, +15% sleight)."),
        "acrobat stance": (AcrobatStanceBuff, 600, "utility", "You drop into an acrobat stance (+10% dodge, +10% crit)."),
        "conceal skill": (ConcealSkillBuff, 60, "trickster", "Your next active skill strikes from surprise (+25% damage)."),
        "honed perception": (HonedPerceptionBuff, 300, "utility", "Your senses sharpen (+10% crit, keen awareness)."),
        "sharpen weapon": (SharpenWeaponBuff, 600, "assassin_strike", "Your piercing blade gleams with a razor edge (+20% damage)."),
        "shape shadow": (ShadowArmorBuff, 900, "shadow_craft", "Living shadow weaves into silent armour around you."),
    }
    if key in BUFF_MAP:
        bcls, dur, prose_k, note = BUFF_MAP[key]
        if key == "dragon possession":
            err = _cd_check(char, "an_dragon_poss", key)
            if err:
                char.msg(err)
                return True
        if not _pay_ep(char, key, spec["cost"]):
            return True
        add_buff(char, bcls, duration=dur)
        if key == "dragon possession":
            _cd_set(char, "an_dragon_poss", 60)
        if key == "limber up":
            from world import combat
            combat.ensure_player_stats(char)
            char.db.ep = min(int(char.db.max_ep), int(char.db.ep) + 8)
        _practice(char, key)
        char.msg(PROSE.pick(prose_k, t="the air"))
        char.msg(note)
        return True

    # Shadow companion skills
    if key == "stretch shadow":
        if not has_buff(char, "an_shadow_companion"):
            char.msg("You have no awakened shadow to stretch. Cast awaken shadow first.")
            return True
        if not _pay_ep(char, key, 6):
            return True
        char.db.an_shadow_stretched = True
        add_buff(char, ShadowCompanionBuff, duration=360)
        _practice(char, key)
        char.msg(PROSE.pick("shadow_craft"))
        char.msg("Your awakened shadow swells in vitality (+25% shadow strike damage).")
        return True

    if key == "split shadow":
        if not has_buff(char, "an_shadow_companion"):
            char.msg("You have no awakened shadow to split. Cast awaken shadow first.")
            return True
        if not _pay_ep(char, key, 9):
            return True
        char.db.an_shadow_count = 2
        _practice(char, key)
        char.msg(PROSE.pick("shadow_craft"))
        char.msg("Your awakened shadow splits cleanly into two fighting shadows.")
        return True

    # Trickster targeted skills
    if key in ("confuse opponent", "anger opponent", "intimidate opponent", "fast talk", "pickpocket", "false alliance", "disarm"):
        target, err = _find_foe(char, target_text, key)
        if err:
            char.msg(err)
            return True
        if not _pay_ep(char, key, spec["cost"]):
            return True
        dec = 1.0 + 0.35 * _m(char, "art of deception") / 100.0
        _practice(char, key)
        char.msg(PROSE.pick("trickster", t=_name(target)))
        if key == "confuse opponent":
            rounds = 2 if random.random() < 0.35 * dec else 1
            target.ndb.an_confused_rounds = rounds
            char.msg("%s looks bewildered and turns its next blow inward." % _name(target).capitalize())
            _finish(char, target, [])
        elif key == "anger opponent":
            stacks = min(3, int(getattr(target.ndb, "an_anger_stacks", 0) or 0) + 1)
            target.ndb.an_anger_stacks = stacks
            char.msg("%s snarls in rage (stack %d/3, +%d%% damage taken)." % (_name(target).capitalize(), stacks, stacks * 10))
            _finish(char, target, [])
        elif key == "intimidate opponent":
            target.ndb.an_intimidated_until = time.time() + int(18 * dec)
            char.msg("%s flinches back, swinging with less force." % _name(target).capitalize())
            _finish(char, target, [])
        elif key == "fast talk":
            from world import combat_control
            res = combat_control.apply_stun(target, rounds=1, attacker=char)
            if res.get("applied"):
                char.msg("%s blinks, losing its next turn to your patter." % _name(target).capitalize())
            else:
                char.msg("%s refuses to listen." % _name(target).capitalize())
            _finish(char, target, [])
        elif key == "pickpocket":
            if getattr(target.ndb, "an_pickpocketed", False):
                char.msg("%s has nothing left worth lifting." % _name(target).capitalize())
                return True
            chance = min(0.90, 0.50 + 0.25 * _m(char, key) / 100.0 + (0.15 if has_buff(char, "an_limber_up") else 0.0))
            if random.random() < chance:
                target.ndb.an_pickpocketed = True
                loot = max(5, int(round((10 + 4 * int(getattr(target.db, "level", 1) or 1)) * dec)))
                char.db.bronze = int(char.db.bronze or 0) + loot
                char.msg("You lift %d bronze from %s unnoticed." % (loot, _name(target)))
            else:
                char.msg("%s catches your hand and lunges!" % _name(target).capitalize())
                _finish(char, target, [])
        elif key == "false alliance":
            err_cd = _cd_check(char, "an_false_alliance", key)
            if err_cd:
                char.msg(err_cd)
                return True
            from world import ashen_fist as AF, combat
            if AF.boss_resist(target) >= 0.5:
                char.msg("%s sees straight through your truce." % _name(target).capitalize())
                return True
            try:
                combat.stop_combat(char)
            except Exception:
                char.ndb.combat_target = None
            _cd_set(char, "an_false_alliance", 45)
            char.msg("%s lowers its guard under a brief false truce." % _name(target).capitalize())
        elif key == "disarm":
            err_cd = _cd_check(char, "an_disarm", key)
            if err_cd:
                char.msg(err_cd)
                return True
            target.ndb.an_disarmed_until = time.time() + 18
            _cd_set(char, "an_disarm", 20)
            char.msg("You knock %s's weapon aside (-30%% damage for 4 rounds)." % _name(target))
            _finish(char, target, [])
        return True

    # Room-wide AoE skills
    if key in ("force of will", "whirlwind attack", "dragon tail sweep"):
        from world import combat, monster_grading
        ready, rem = monster_grading.aoe_cooldown_ready(char, key, seconds=3.0)
        if not ready:
            char.msg("You need %.1f s before using %s again." % (rem, key))
            return True
        loc = char.location
        foes = [o for o in (loc.contents if loc else []) if combat.is_monster(o) and int(getattr(o.db, "hp", 0) or 0) > 0]
        if not foes:
            char.msg("There are no enemies here for %s." % key)
            return True
        if not _pay_ep(char, key, spec["cost"]):
            return True
        char.msg(PROSE.pick("chi" if key == "force of will" else "assassin_strike", t="every foe here"))
        spins = 2 if (key == "whirlwind attack" and _knows(char, "advanced whirlwind attack")) else 1
        for spin in range(spins):
            mult = float(spec["power"]) * (0.65 if spin > 0 else 1.0) + 0.4 * _m(char, key) / 100.0
            for foe in list(foes):
                if int(getattr(foe.db, "hp", 0) or 0) <= 0:
                    continue
                _, lines, _ = _deal_hit(char, foe, mult, verb=key, skill=key)
                if key == "dragon tail sweep" and int(foe.db.hp or 0) > 0:
                    from world import ashen_fist as AF
                    if random.random() < 0.35 * (1.0 - AF.boss_resist(foe)):
                        foe.ndb.ashen_down_rounds = max(1, int(getattr(foe.ndb, "ashen_down_rounds", 0) or 0))
                        lines.append("%s is swept off its feet!" % _name(foe).capitalize())
                for line in lines:
                    char.msg(line)
                if int(foe.db.hp or 0) <= 0:
                    combat.monster_died(char, foe, keep_engaged=True)
                elif not combat.in_combat(char):
                    combat.start_combat(char, foe, announce=False)
        if spins == 2:
            _practice(char, "advanced whirlwind attack")
        return True

    # Single-target active strikes
    target, err = _find_foe(char, target_text, key)
    if err:
        char.msg(err)
        return True
    if not _pay_ep(char, key, spec["cost"]):
        return True

    m_pct = _m(char, key) / 100.0
    if key == "tiger claw":
        focus = 0.25 * _m(char, "focus tiger claw") / 100.0 if _knows(char, "focus tiger claw") else 0.0
        mult = (1.40 + 0.40 * m_pct + focus) * _soul_mult(char, "tiger") * _style_pref_bonus(char, "tiger")
        all_lines = [PROSE.pick("animal_strike", t=_name(target))]
        _, lines, _ = _deal_hit(char, target, mult, verb="tiger claw", skill=key, armor_pierce=focus)
        all_lines.extend(lines)
        if int(target.db.hp or 0) > 0 and _knows(char, "double claw attack"):
            if random.random() < 0.35 + 0.35 * _m(char, "double claw attack") / 100.0:
                _, lines2, _ = _deal_hit(char, target, mult * 0.70, verb="double claw", skill="double claw attack")
                all_lines.extend(lines2)
        if int(target.db.hp or 0) > 0 and _knows(char, "poison claw"):
            target.ndb.an_poison_dot_rounds = max(3, int(getattr(target.ndb, "an_poison_dot_rounds", 0) or 0))
            target.ndb.an_poison_dot_dmg = max(4, int(round(6 + 0.8 * int(char.db.level or 1))))
            all_lines.append("Venom from your dragon claws sinks into %s." % _name(target))
            _practice(char, "poison claw")
        _finish(char, target, all_lines)
        return True

    if key == "power kick":
        mult = (1.55 + 0.45 * m_pct) * (1.0 + 0.2 * _m(char, "toad leg power") / 100.0 if _knows(char, "toad leg power") else 1.0)
        _, lines, _ = _deal_hit(char, target, mult, verb="power kick", skill=key)
        if int(target.db.hp or 0) > 0 and random.random() < 0.22:
            from world import combat_control
            res = combat_control.apply_stun(target, rounds=1, attacker=char)
            if res.get("applied"):
                lines.append("%s staggers from the kick." % _name(target).capitalize())
        _finish(char, target, [PROSE.pick("animal_strike", t=_name(target))] + lines)
        return True

    if key == "dragonfist":
        mult = 1.95 + 0.55 * m_pct
        _, lines, _ = _deal_hit(char, target, mult, verb="dragonfist", skill=key, armor_pierce=0.25, bonus_crit=0.12)
        _finish(char, target, [PROSE.pick("chi", t=_name(target))] + lines)
        return True

    if key == "nerve strike":
        mult = (1.25 + 0.35 * m_pct) * _soul_mult(char, "crane") * _style_pref_bonus(char, "crane")
        _, lines, _ = _deal_hit(char, target, mult, verb="nerve strike", skill=key)
        if int(target.db.hp or 0) > 0:
            target.ndb.an_nerve_until = time.time() + 14
            lines.append("%s's limbs twitch, weakening its blows." % _name(target).capitalize())
            if random.random() < 0.20:
                from world import combat_control
                res = _apply_paralyze(char, target, "nerve strike", rounds=1)
                if res.get("applied"):
                    lines.append("%s freezes in place." % _name(target).capitalize())
        _finish(char, target, [PROSE.pick("animal_strike", t=_name(target))] + lines)
        return True

    if key == "pluck the thorn":
        mult = (1.10 + 0.30 * m_pct) * _soul_mult(char, "crane")
        _, lines, _ = _deal_hit(char, target, mult, verb="pluck the thorn", skill=key)
        if int(target.db.hp or 0) > 0:
            target.ndb.an_disarmed_until = time.time() + 14
            lines.append("You knock %s's weapon out of line." % _name(target))
        _finish(char, target, [PROSE.pick("animal_strike", t=_name(target))] + lines)
        return True

    if key == "viper strike":
        mult = (1.35 + 0.40 * m_pct) * _soul_mult(char, "snake") * _style_pref_bonus(char, "snake")
        _, lines, _ = _deal_hit(char, target, mult, verb="viper strike", skill=key, bonus_crit=0.10)
        if int(target.db.hp or 0) > 0:
            target.ndb.ashen_bleed_rounds = max(3, int(getattr(target.ndb, "ashen_bleed_rounds", 0) or 0))
            lines.append("%s bleeds from the puncture." % _name(target).capitalize())
        _finish(char, target, [PROSE.pick("animal_strike", t=_name(target))] + lines)
        return True

    if key == "snake gaze":
        hits = 3 if random.random() < 0.35 + 0.30 * m_pct else 2
        mult = (0.75 + 0.25 * m_pct) * _soul_mult(char, "snake")
        all_lines = [PROSE.pick("animal_strike", t=_name(target))]
        for _ in range(hits):
            if int(target.db.hp or 0) <= 0:
                break
            _, lines, _ = _deal_hit(char, target, mult, verb="snake strike", skill=key, bonus_crit=0.08)
            all_lines.extend(lines)
        _finish(char, target, all_lines)
        return True

    if key == "pounce attack":
        from world import combat
        opener = 1.30 if not combat.in_combat(char) else 1.0
        mult = (1.60 + 0.40 * m_pct) * opener * _soul_mult(char, "tiger") * _style_pref_bonus(char, "tiger")
        _, lines, _ = _deal_hit(char, target, mult, verb="pounce", skill=key, bonus_crit=0.10)
        if int(target.db.hp or 0) > 0 and random.random() < 0.40:
            target.ndb.ashen_bleed_rounds = max(2, int(getattr(target.ndb, "ashen_bleed_rounds", 0) or 0))
            lines.append("Your claws rake %s open." % _name(target))
        _finish(char, target, [PROSE.pick("animal_strike", t=_name(target))] + lines)
        return True

    if key == "kick":
        mult = 1.15 + 0.30 * m_pct
        _, lines, _ = _deal_hit(char, target, mult, verb="kick", skill=key)
        _finish(char, target, [PROSE.pick("animal_strike", t=_name(target))] + lines)
        return True

    if key == "fatal strike":
        hp = int(target.db.hp or 0)
        mx = max(1, int(target.db.max_hp or 1))
        execute = 1.40 if (hp / float(mx)) <= 0.35 else 1.0
        art = 1.0 + (0.30 * _m(char, "art of assassination") / 100.0 if _knows(char, "art of assassination") else 0.0)
        mult = (2.10 + 0.60 * m_pct) * execute * art
        _, lines, _ = _deal_hit(char, target, mult, verb="fatal strike", skill=key, armor_pierce=0.20, bonus_crit=0.18)
        _finish(char, target, [PROSE.pick("assassin_strike", t=_name(target))] + lines)
        return True

    if key == "strangle":
        mult = 1.20 + 0.35 * m_pct
        _, lines, _ = _deal_hit(char, target, mult, verb="strangle", skill=key)
        if int(target.db.hp or 0) > 0:
            from world import combat_control
            res = _apply_paralyze(char, target, "strangle", rounds=2)
            if res.get("applied"):
                lines.append("%s gasps for air and cannot act." % _name(target).capitalize())
            target.ndb.ashen_bleed_rounds = max(2, int(getattr(target.ndb, "ashen_bleed_rounds", 0) or 0))
        _finish(char, target, [PROSE.pick("assassin_strike", t=_name(target))] + lines)
        return True

    return False


# ------------------------------------------------------------------ custom spells
CUSTOM_SPELLS = {
    "chi bolt", "darkness", "touch of darkness", "awaken shadow", "dark arrow",
    "fluttering wall", "impaling shadow", "shaded ally", "tendrils of darkness",
    "fan of shadows",
}


def dispatch_spell(char, key, spec, target_text=""):
    """Handle our 10 Ashen Fist / Nightblade spells with full real effects."""
    from world import combat, prestige, spells
    spells.ensure_sp(char)
    cost = prestige.spell_cost(char, key, spec["cost"])
    if int(char.db.sp or 0) < cost:
        char.msg("You need %d SP for %s (%d left)." % (cost, key, int(char.db.sp or 0)))
        return True
    char.db.sp = int(char.db.sp) - cost
    _practice(char, key)
    m_pct = _m(char, key) / 100.0
    sh_mult = 1.0 + 0.25 * _m(char, "shadow lore") / 100.0 + 0.25 * _m(char, "mastery of shadows") / 100.0

    if key == "darkness":
        add_buff(char, DarknessAuraBuff, duration=300)
        char.msg(PROSE.pick("shadow_spell", t="the room"))
        char.msg("An aura of darkness wraps around you (+12% dodge and stealth).")
        return True

    if key == "touch of darkness":
        combat.ensure_player_stats(char)
        gain = max(14, int(round(random.randint(spec["low"], spec["high"]) * (1.0 + 0.5 * m_pct) * sh_mult)))
        char.db.hp = min(int(char.db.max_hp), int(char.db.hp) + gain)
        char.db.ep = min(int(char.db.max_ep), int(char.db.ep) + max(4, gain // 4))
        char.msg(PROSE.pick("shadow_spell", t="your wounds"))
        char.msg("Touch of darkness restores %d HP (%d/%d)." % (gain, int(char.db.hp), int(char.db.max_hp)))
        return True

    if key == "awaken shadow":
        dur = int(300 * (1.0 + 0.4 * _m(char, "shadow control") / 100.0))
        char.db.an_shadow_count = max(1, int(getattr(char.db, "an_shadow_count", 1) or 1))
        char.db.an_shadow_stretched = False
        add_buff(char, ShadowCompanionBuff, duration=dur)
        char.msg(PROSE.pick("shadow_craft"))
        char.msg("Your living shadow rises beside you and prepares to fight.")
        return True

    if key == "fluttering wall":
        stacks = min(2, (int(getattr(char.db, "an_flutter_stacks", 0) or 0) if has_buff(char, "an_fluttering_wall") else 0) + 1)
        char.db.an_flutter_stacks = stacks
        add_buff(char, FlutteringWallBuff, duration=300)
        char.msg(PROSE.pick("shadow_craft"))
        char.msg("Solidified shadows wrap around you (stack %d/2, -%d%% physical damage)." % (stacks, stacks * 10))
        return True

    if key == "shaded ally":
        add_buff(char, ShadedAllyBuff, duration=300)
        char.msg(PROSE.pick("shadow_spell", t="your silhouette"))
        char.msg("Living shade cloaks you (+18% dodge and concealment).")
        return True

    if key == "fan of shadows":
        loc = char.location
        foes = [o for o in (loc.contents if loc else []) if combat.is_monster(o) and int(getattr(o.db, "hp", 0) or 0) > 0]
        if not foes:
            char.msg("There are no foes here for fan of shadows.")
            return True
        char.msg(PROSE.pick("shadow_spell", t="every foe here"))
        for foe in list(foes):
            dmg = max(1, int(round(random.randint(spec["low"], spec["high"]) * (1.0 + 0.5 * m_pct) * sh_mult)))
            foe.db.hp = int(foe.db.hp or 0) - dmg
            char.msg("[%d] Your fan of shadows slices %s." % (dmg, _name(foe)))
            if int(foe.db.hp) <= 0:
                combat.monster_died(char, foe, keep_engaged=True)
            elif not combat.in_combat(char):
                combat.start_combat(char, foe, announce=False)
        return True

    # Targeted attack spells: chi bolt, dark arrow, impaling shadow, tendrils of darkness
    target, err = _find_foe(char, target_text, key)
    if err:
        char.msg(err)
        return True
    scale = (1.0 + 0.4 * _m(char, "mastery of chi") / 100.0) if key == "chi bolt" else sh_mult
    dmg = max(1, int(round(random.randint(spec["low"], spec["high"]) * (1.0 + 0.5 * m_pct) * scale)))
    target.db.hp = int(target.db.hp or 0) - dmg
    prose_k = "chi" if key == "chi bolt" else "shadow_spell"
    lines = [PROSE.pick(prose_k, t=_name(target)), "[%d] Your %s hits %s." % (dmg, key, _name(target))]
    if key == "impaling shadow" and int(target.db.hp or 0) > 0:
        target.ndb.ashen_bleed_rounds = max(2, int(getattr(target.ndb, "ashen_bleed_rounds", 0) or 0))
        lines.append("%s bleeds from the shadow spear." % _name(target).capitalize())
    elif key == "tendrils of darkness" and int(target.db.hp or 0) > 0:
        from world import combat_control
        res = _apply_paralyze(char, target, "tendrils of darkness", rounds=2)
        if res.get("applied"):
            lines.append("Dark tendrils bind %s fast." % _name(target))
    _finish(char, target, lines)
    return True


# ------------------------------------------------------------------ branches API
def resolve_branch(name):
    key = (name or "").strip().lower().replace("-", " ")
    if key in BRANCHES:
        return key
    return BRANCH_ALIASES.get(key)


def known_branch_abilities(char):
    """All abilities unlocked by char's Ashen Fist / Nightblade main guilds and branches."""
    out = []
    mg_levels = dict(getattr(char.db, "main_guild_levels", None) or {})
    mgs = list(getattr(char.db, "main_guilds", None) or [])
    for gname, iom_key in ((ASHEN, "martial_artist"), (NIGHTBLADE, "lurker")):
        if gname in mgs or getattr(char.db, "char_class", None) == gname:
            gl = int(mg_levels.get(gname, getattr(char.db, "guild_level", 1) or 1) or 1)
            for req_lvl, ab, _kind in IOM_ORDER.get(iom_key, ()):
                if gl >= req_lvl and ab not in out:
                    out.append(ab)
    levels = dict(getattr(char.db, "sub_guild_levels", None) or {})
    for bkey, blvl in levels.items():
        if bkey not in BRANCHES:
            continue
        lvl = int(blvl or 0)
        for req_lvl, ab, _kind in IOM_ORDER.get(bkey, ()):
            if lvl >= req_lvl and ab not in out:
                out.append(ab)
    return out


def join_branch(char, name):
    bkey = resolve_branch(name)
    if not bkey:
        return "Unknown branch '%s'. Type 'branch' to list Ashen Fist and Nightblade branches." % name
    disp, tree, tier, cap, reqs = BRANCHES[bkey]
    levels = dict(getattr(char.db, "sub_guild_levels", None) or {})
    if bkey in levels:
        return "You already belong to %s (level %d/%d)." % (disp, int(levels[bkey]), cap)
    from world import guild_menu as GM
    parent = ASHEN if tree == "ashen_fist" else NIGHTBLADE
    if not GM.member_of(char, parent):
        return "Only members of %s can join %s." % (parent, disp)
    missing = []
    for req, need in reqs:
        have = GM.guild_level_of(char, parent) if req == "base" else int(levels.get(req, 0) or 0)
        if have < need:
            label = parent if req == "base" else BRANCHES[req][0]
            missing.append("%s (%d/%d)" % (label, have, need))
    if missing:
        return "Max %s before joining %s." % (" and ".join(missing), disp)
    levels[bkey] = 1
    char.db.sub_guild_levels = levels
    return "You join %s (%s, level 1/%d)." % (disp, tier, cap)


def advance_branch(char, name):
    bkey = resolve_branch(name)
    if not bkey:
        return "Unknown branch '%s'." % name
    disp, tree, tier, cap, reqs = BRANCHES[bkey]
    levels = dict(getattr(char.db, "sub_guild_levels", None) or {})
    cur = int(levels.get(bkey, 0) or 0)
    if cur <= 0:
        return "You have not joined %s yet. Type: branch join %s" % (disp, bkey)
    if cur >= cap:
        return "You have mastered %s (level %d/%d)." % (disp, cur, cap)
    levels[bkey] = cur + 1
    char.db.sub_guild_levels = levels
    unlocked = [ab for rl, ab, _k in IOM_ORDER.get(bkey, ()) if rl == cur + 1]
    extra = " Unlocked: %s." % ", ".join(unlocked) if unlocked else ""
    return "You advance %s to level %d/%d.%s" % (disp, cur + 1, cap, extra)


def branch_status(char):
    levels = dict(getattr(char.db, "sub_guild_levels", None) or {})
    lines = ["Ashen Fist and Nightblade branches:"]
    for bkey, (disp, tree, tier, cap, _reqs) in BRANCHES.items():
        cur = int(levels.get(bkey, 0) or 0)
        tag = "L%d/%d" % (cur, cap) if cur > 0 else "not joined"
        lines.append("  %-24s [%s, %s] %s" % (disp, tree.replace("_", " "), tier, tag))
    lines.append("Use: branch join <name> | branch advance <name>")
    return "\n".join(lines)


# ------------------------------------------------------------------ combat hooks
def on_mob_turn_extra(mob, attacker=None):
    """Poison DoT ticks, confusion self-hits, awakened shadow attacks, chi of yin."""
    lines = []
    blocked = False
    # Poison DoT
    pr = int(getattr(mob.ndb, "an_poison_dot_rounds", 0) or 0)
    if pr > 0 and int(getattr(mob.db, "hp", 0) or 0) > 0:
        dmg = max(2, int(getattr(mob.ndb, "an_poison_dot_dmg", 4) or 4))
        mob.db.hp = int(mob.db.hp or 0) - dmg
        mob.ndb.an_poison_dot_rounds = pr - 1
        lines.append("%s suffers lethal poison (%d)." % (_name(mob).capitalize(), dmg))
    # Confusion self-hit
    cr = int(getattr(mob.ndb, "an_confused_rounds", 0) or 0)
    if cr > 0 and int(getattr(mob.db, "hp", 0) or 0) > 0:
        self_dmg = max(2, int(getattr(mob.db, "dmg_min", 3) or 3))
        mob.db.hp = int(mob.db.hp or 0) - self_dmg
        mob.ndb.an_confused_rounds = cr - 1
        lines.append("%s strikes itself in confusion (%d)!" % (_name(mob).capitalize(), self_dmg))
        blocked = True
    # Awakened shadow companion attack
    if attacker is not None and has_buff(attacker, "an_shadow_companion") and int(getattr(mob.db, "hp", 0) or 0) > 0:
        count = 2 if int(getattr(attacker.db, "an_shadow_count", 1) or 1) >= 2 else 1
        stretch = 1.25 if getattr(attacker.db, "an_shadow_stretched", False) else 1.0
        base = max(4, int(round((6 + 1.5 * int(attacker.db.level or 1)) * stretch)))
        for idx in range(count):
            sdmg = int(round(base * (0.60 if idx > 0 else 1.0)))
            mob.db.hp = int(mob.db.hp or 0) - sdmg
            lines.append("Your awakened shadow slashes %s (%d)." % (_name(mob), sdmg))
    # Chi of Yin counter-retaliation
    if attacker is not None and has_buff(attacker, "an_chi_of_yin") and not blocked and int(getattr(mob.db, "hp", 0) or 0) > 0:
        yang = 1.50 if has_buff(attacker, "an_chi_of_yang") else 1.0
        cdmg = max(3, int(round((5 + 1.2 * int(attacker.db.level or 1)) * yang)))
        mob.db.hp = int(mob.db.hp or 0) - cdmg
        lines.append("Chi of yin snaps back at %s (%d)." % (_name(mob), cdmg))
    return {"blocked": blocked, "lines": lines}


def mob_outgoing_mult(mob):
    now = time.time()
    m = 1.0
    if float(getattr(mob.ndb, "an_disarmed_until", 0) or 0) > now:
        m *= 0.70
    if float(getattr(mob.ndb, "an_nerve_until", 0) or 0) > now:
        m *= 0.80
    if float(getattr(mob.ndb, "an_intimidated_until", 0) or 0) > now:
        m *= 0.75
    if float(getattr(mob.ndb, "an_numbed_until", 0) or 0) > now:
        m *= 0.75
    anger = int(getattr(mob.ndb, "an_anger_stacks", 0) or 0)
    if anger > 0:
        m *= 1.0 + 0.08 * min(3, anger)
    return m


def passive_melee_mult(char):
    m = 1.0
    for key, w in (
        ("dragon strength", 0.14), ("toad leg power", 0.10), ("tiger aggression", 0.12),
        ("sharpen claw", 0.12), ("armor piercing", 0.10), ("weapon skill piercing", 0.10),
        ("weapon skill slashing", 0.10), ("piercing weapons mastery", 0.14),
        ("knowledge of pressure points", 0.12), ("inflict pain", 0.14),
        ("uncanny stabbing", 0.14), ("multiweapons", 0.12), ("doublehit", 0.10),
        ("off hand attack", 0.10), ("fists of fury", 0.14), ("fury of the snake", 0.12),
        ("lightning strike", 0.12), ("counter dodge", 0.08),
    ):
        if _knows(char, key):
            m *= 1.0 + w * max(0.2, _m(char, key) / 100.0)
    if has_buff(char, "an_focus_chi"):
        m *= 1.20
    if has_buff(char, "an_chi_of_yang"):
        m *= 1.15
    if has_buff(char, "an_dragon_possession"):
        m *= 1.25
    if has_buff(char, "an_sharpen_weapon"):
        m *= 1.20
    if has_buff(char, "an_aura_shift"):
        m *= 1.20
    if has_buff(char, "an_elemental_fists"):
        m *= 1.15
    return min(m, 3.0)


def passive_dodge_bonus(char):
    b = 0.0
    for key, w in (
        ("defensive maneuvers", 0.05), ("defensive prowess", 0.05), ("cranes gait", 0.06),
        ("dragon reflexes", 0.07), ("tumbling", 0.05), ("uncanny dodge", 0.08),
        ("motion control", 0.04), ("art of concealment", 0.04), ("unbelievable stealth", 0.05),
    ):
        if _knows(char, key):
            b += w * max(0.25, _m(char, key) / 100.0)
    if has_buff(char, "an_split_essence"):
        b += 0.14
    if has_buff(char, "an_bouncing_toad"):
        b += 0.12
    if has_buff(char, "an_limber_up"):
        b += 0.10
    if has_buff(char, "an_acrobat_stance"):
        b += 0.10
    if has_buff(char, "an_shaded_ally"):
        b += 0.16
    if has_buff(char, "an_darkness_aura"):
        b += 0.10
    return min(b, 0.45)


def passive_armor_bonus(char):
    a = 0.0
    for key, w in (
        ("flesh of stone", 0.06), ("honor of the gods", 0.04), ("resist pain", 0.06),
        ("defensive prowess", 0.05), ("martial parry", 0.06), ("mind over body", 0.07),
        ("forged ego", 0.08), ("nature of the beast", 0.08), ("scaled hide", 0.09),
    ):
        if _knows(char, key):
            a += w * max(0.25, _m(char, key) / 100.0)
    if has_buff(char, "an_toad_armor"):
        a += 0.14
    if has_buff(char, "an_dragon_possession"):
        a += 0.10
    if has_buff(char, "an_shadow_armor"):
        a += 0.10 + (0.08 * _m(char, "shadow manipulation") / 100.0 if _knows(char, "shadow manipulation") else 0.0)
    if has_buff(char, "an_fluttering_wall"):
        stacks = min(2, int(getattr(char.db, "an_flutter_stacks", 1) or 1))
        a += 0.10 * stacks
    return min(a, 0.45)


_HOOKS_INSTALLED = False


def install_hooks():
    global _HOOKS_INSTALLED
    if _HOOKS_INSTALLED:
        return
    from world import combat, combat_control, prestige, spells

    # 1. prestige.available: add unlocked branch abilities
    orig_avail = prestige.available

    def available(char):
        out = list(orig_avail(char))
        try:
            for k in known_branch_abilities(char):
                if k not in out:
                    out.append(k)
        except Exception:
            pass
        return out

    prestige.available = available

    # 2. prestige.melee_damage_mult
    orig_melee = prestige.melee_damage_mult

    def melee_damage_mult(char):
        val = orig_melee(char)
        try:
            val *= passive_melee_mult(char)
        except Exception:
            pass
        return val

    prestige.melee_damage_mult = melee_damage_mult

    # 3. prestige.dodge_bonus
    orig_dodge = prestige.dodge_bonus

    def dodge_bonus(char):
        val = orig_dodge(char)
        try:
            val += passive_dodge_bonus(char)
        except Exception:
            pass
        return min(0.80, val)

    prestige.dodge_bonus = dodge_bonus

    # 4. combat.armor_reduction
    orig_armor = combat.armor_reduction

    def armor_reduction(char):
        val = orig_armor(char)
        try:
            bonus = passive_armor_bonus(char)
            if bonus > 0:
                if isinstance(val, float) and val <= 1.0:
                    val = min(0.85, val + bonus)
                else:
                    val = int(val) + max(1, int(round(bonus * 20)))
        except Exception:
            pass
        return val

    combat.armor_reduction = armor_reduction

    # 5. combat.wound_damage (mob outgoing debuffs)
    orig_wound = combat.wound_damage

    def wound_damage(attacker, dmg):
        dmg = orig_wound(attacker, dmg)
        try:
            m = mob_outgoing_mult(attacker)
            if m != 1.0 and dmg > 0:
                dmg = max(1, int(round(dmg * m)))
        except Exception:
            pass
        return dmg

    combat.wound_damage = wound_damage

    # 6. combat_control.compute_stun_chance (stun passive, strictly percentage)
    orig_stun = combat_control.compute_stun_chance

    def compute_stun_chance(attacker, target, is_crit=False):
        c = orig_stun(attacker, target, is_crit=is_crit)
        try:
            if _knows(attacker, "stun"):
                c = min(0.65, c + 0.08 * max(0.25, _m(attacker, "stun") / 100.0))
            if has_buff(target, "an_empower_will"):
                c *= 0.80
        except Exception:
            pass
        return c

    combat_control.compute_stun_chance = compute_stun_chance

    # 7. combat_control.consume_control_turn (poison DoT, confusion, shadow pet, chi of yin)
    orig_consume = combat_control.consume_control_turn

    def consume_control_turn(mob, attacker=None):
        res = orig_consume(mob, attacker=attacker)
        try:
            extra = on_mob_turn_extra(mob, attacker=attacker)
            if int(mob.db.hp or 0) <= 0 and mob.ndb.ashen_martial_by and not mob.ndb.ashen_bleed_killer:
                mob.ndb.ashen_bleed_killer = int(mob.ndb.ashen_martial_by)
                extra["blocked"] = True
            if extra["lines"]:
                res = dict(res)
                res["lines"] = list(res.get("lines") or []) + extra["lines"]
            if extra["blocked"] and not res.get("blocked"):
                res = dict(res)
                res["blocked"] = True
                res["kind"] = res.get("kind") or "confusion"
        except Exception:
            pass
        return res

    combat_control.consume_control_turn = consume_control_turn

    # 8. world.spells._dispatch for our 10 custom spells
    if hasattr(spells, "_dispatch"):
        orig_dispatch = spells._dispatch

        def _dispatch(char, key, spec, target_text=""):
            if key in CUSTOM_SPELLS:
                return dispatch_spell(char, key, spec, target_text)
            return orig_dispatch(char, key, spec, target_text)

        spells._dispatch = _dispatch

    # 9. commands.prestige.CmdUse.func hook so 'use <skill>' runs real handlers
    try:
        from commands import prestige as cmd_prestige
        orig_use_func = cmd_prestige.CmdUse.func

        def _wrapped_use(self):
            key, target_text = cmd_prestige._match_skill_and_target(self.args)
            if key in ABILITY_SPECS and ABILITY_SPECS[key]["kind"] == "skill" and ABILITY_SPECS[key]["style"] != "passive":
                if do_active_skill(self.caller, key, target_text):
                    return
            return orig_use_func(self)

        cmd_prestige.CmdUse.func = _wrapped_use
    except Exception:
        pass

    _HOOKS_INSTALLED = True


# ------------------------------------------------------------------ registration
def _sync_spells_module():
    import sys
    sp = sys.modules.get("world.spells")
    if sp is None:
        return
    for key, ab in ABILITY_SPECS.items():
        if ab["kind"] != "spell":
            continue
        sp.SPELLS[key] = {
            "name": key,
            "aliases": list(ab.get("aliases", [])),
            "cost": int(ab.get("cost", 8)),
            "kind": ab.get("style", "attack"),
            "low": int(ab.get("low", 12)),
            "high": int(ab.get("high", 22)),
            "chant": __import__("world.chant_data", fromlist=["words"]).words(key),
            "flourish": ab.get("flourish", "Power gathers around your hands."),
            "origin": ab.get("origin", "main"),
            "element": ab.get("element", ""),
            "desc": ab["desc"],
            "instant": bool(ab.get("instant", False)),
            "outdoors_only": False,
        }
        if key not in sp.SPELL_ORDER:
            sp.SPELL_ORDER.append(key)


def register_into(guilds_mod):
    for key, spec in ABILITY_SPECS.items():
        # Update/register into ABILITIES and ALL_ABILITIES (upgrading stubs cleanly)
        guilds_mod.ABILITIES[key] = dict(spec)
        guilds_mod.ALL_ABILITIES[key] = dict(spec)
        if key not in guilds_mod.ABILITY_ORDER:
            guilds_mod.ABILITY_ORDER.append(key)
        if key not in guilds_mod.ALL_ABILITY_ORDER:
            guilds_mod.ALL_ABILITY_ORDER.append(key)
        for al in spec.get("aliases") or ():
            guilds_mod.ABILITY_ALIASES.setdefault(al, key)
    guilds_mod.ABILITY_ALIASES.setdefault("light", "arcane light")

    ashen = guilds_mod.GUILDS.get(ASHEN)
    if ashen is not None:
        skills = ashen.setdefault("skills", [])
        for key in ASHEN_ALPHA_PLAN:
            if key not in skills:
                skills.append(key)
    nb = guilds_mod.GUILDS.get(NIGHTBLADE)
    if nb is not None:
        skills = nb.setdefault("skills", [])
        for key in NIGHTBLADE_ALPHA_PLAN:
            if key not in skills:
                skills.append(key)

    try:
        from world import guild_kit_expansion as gke
        plan = gke.GUILD_LEVEL_PLANS.get(ASHEN)
        if plan is not None:
            for k, v in ASHEN_ALPHA_PLAN.items():
                plan[k] = min(int(plan.get(k, v)), v)
        plan = gke.GUILD_LEVEL_PLANS.get(NIGHTBLADE)
        if plan is not None:
            for k, v in NIGHTBLADE_ALPHA_PLAN.items():
                plan[k] = min(int(plan.get(k, v)), v)
    except Exception:
        pass

    _sync_spells_module()
