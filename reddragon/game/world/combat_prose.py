"""
Short combat names and weapon-aware tiered combat prose for HOLM.

Keeps combat rounds crisp, punchy, and single-row on mobile:
- Short combat nouns ('rat', 'goblin', 'spider', 'mage') instead of full reborn titles.
- 20+ damage-scaled martial arts unarmed verbs per tier, zero 'sock'.
- Whole-body verb guard: throws/slams ('suplex', 'body slam', 'hip toss', 'tackle', etc.)
  always target the whole creature, never a body part.
- Anatomy-safe groin kicks (never on amorphous slimes/oozes) with deadpan reactions.
- Single-row combat lines everywhere (no forced internal newlines).
- 24-line 1-2 damage snarky taunt pool, 24-line tiny-critter attack opener pool,
  24-line timing-miss pool ("You hit where {D} was, but isn't."),
  24-line attack-named dodge pools (player & mob), and 24-line skill-gated parry pool.
"""

import random
import re

_ARTICLES = ("a ", "an ", "the ")

_STRIP_ADJECTIVES = {
    "reborn", "undead", "seasoned", "hardened", "experienced", "veteran",
    "battle-scarred", "grizzled", "relentless", "dreaded", "brown", "gray",
    "grey", "black", "white", "red", "green", "pale", "dark", "giant",
    "small", "large", "huge", "tiny", "feral", "wild", "sewer", "alley",
    "street", "dock", "cave", "forest", "rabid", "mangy", "plague", "blood",
    "young", "old", "elder", "rotting", "skeletal", "shadow", "mire", "swamp",
    "city", "town", "stray", "hungry", "vicious", "angry", "crazed",
}

_UNARMED_LIGHT = [
    "jab", "low kick", "calf kick", "chop", "palm strike",
    "snap kick", "body jab", "inside leg kick", "slap", "poke",
    "flick", "knuckle tap", "shin tap", "open-hand slap", "chin check",
    "wrist snap", "quick jab", "toe poke", "heel tap", "rib jab",
    "shoulder tap", "nose flick",
]

_UNARMED_MID = [
    "cross", "hook", "uppercut", "elbow", "knee",
    "front kick", "side kick", "backfist", "body shot", "headbutt",
    "shoulder check", "lead hook", "push kick", "lead elbow", "ridge hand",
    "hammerfist", "thigh kick", "chest kick", "short uppercut", "forearm smash",
    "hook punch", "palm heel",
]

_UNARMED_HEAVY = [
    "roundhouse kick", "superman punch", "flying knee", "spinning backfist", "spinning heel kick",
    "axe kick", "tornado kick", "overhand right", "liver shot", "jumping front kick",
    "sucker punch", "bitch slap", "backhand", "shin-kick", "haymaker",
    "spinning elbow", "crescent kick", "wheel kick", "dropkick", "knee strike",
    "throat chop", "groin kick",
]

_UNARMED_FINISHER = [
    "roundhouse kick", "superman punch", "flying knee", "spinning backfist", "spinning heel kick",
    "axe kick", "tornado kick", "overhand right", "liver shot", "jumping front kick",
    "suplex", "body slam", "hip toss", "pile-drive", "dropkick",
    "sucker punch", "bitch slap", "haymaker", "spinning elbow", "crescent kick",
    "wheel kick", "groin kick",
]

_UNARMED_DEVASTATE = [
    "obliterate", "devastate", "bone-break", "catapult", "ruin",
    "demolish", "mangle", "ravage", "suplex", "body slam",
    "hip toss", "tornado kick", "flying knee", "spinning heel kick", "axe kick",
    "superman punch", "overhand right", "pile-drive", "dropkick", "haymaker",
    "crushing roundhouse", "thunder-clap",
]

_UNARMED_ANNIHILATE = [
    "annihilate", "atomize", "vaporize", "unmake", "flatten",
    "launch skyward", "erase", "splatter", "suplex", "body slam",
    "tornado kick", "flying knee", "spinning heel kick", "axe kick", "superman punch",
    "pile-drive", "dropkick", "crushing roundhouse", "devastate", "obliterate",
    "demolish", "thunder-clap",
]

# Tier 1: dmg == 1
# Tier 2: dmg == 2
# Tier 3: dmg 3..5
# Tier 4: dmg 6..10
# Tier 5: dmg 11..19
# Tier 6: dmg 20..34
# Tier 7: dmg >= 35
PLAYER_VERBS = {
    "unarmed": {
        1: list(_UNARMED_LIGHT),
        2: list(_UNARMED_LIGHT),
        3: list(_UNARMED_MID),
        4: list(_UNARMED_HEAVY),
        5: list(_UNARMED_FINISHER),
        6: list(_UNARMED_DEVASTATE),
        7: list(_UNARMED_ANNIHILATE),
    },
    "bladed": {
        1: ["nick", "graze", "scratch", "prick", "score", "clip", "feather-cut", "skim", "tag"],
        2: ["slice", "cut", "slash", "jab", "carve", "rake", "gash", "open", "pare"],
        3: ["hack", "hew", "cleave", "lacerate", "rend", "whittle", "shear", "fillet", "rip"],
        4: ["carve a deep cut into", "maim", "hack apart", "deep-slice", "sunder", "butcher", "slash open", "split"],
        5: ["savage", "bisect", "dissect", "flay", "crimson-cleave", "savagely rend", "reap", "slaughter"],
        6: ["decimate", "sever", "dismember", "ruinously cleave", "unseam", "shred", "hew through", "ravage"],
        7: ["annihilate", "mince", "turn to ribbons", "unmake with steel", "obliterate", "erase", "sunder apart", "reap clean"],
    },
    "blunt": {
        1: ["bump", "tap", "bonk", "bruise", "thump", "rap", "knock", "jar", "boop"],
        2: ["whack", "clout", "thwack", "club", "bash", "wallop", "crack", "smack", "cudgel"],
        3: ["bludgeon", "hammer", "pummel", "pound", "batter", "clobber", "slam", "dent", "bop"],
        4: ["crush", "crunch", "pulverize", "flatten", "batter down", "mangle", "splinter", "wreck"],
        5: ["shatter", "demolish", "pancake", "bone-crush", "ruin", "squash", "break", "cave in"],
        6: ["obliterate", "devastate", "pulp", "smear", "wreck completely", "grind down", "splatter", "mangle clean"],
        7: ["annihilate", "atomize", "vaporize", "flatten to dust", "unmake", "erase", "turn to paste", "pulverize clean"],
    },
    "piercing": {
        1: ["poke", "prick", "graze", "prod", "nick", "jab", "sting", "scratch", "needle"],
        2: ["skewer", "thrust into", "lunge at", "pierce", "impale", "stab", "drive into", "lance", "spike"],
        3: ["perforate", "bore into", "run through", "harpoon", "goad", "puncture", "drill", "pin"],
        4: ["deep-stab", "skewering-thrust", "rivet", "impale clean", "lance through", "spike deep", "bore through", "punch through"],
        5: ["transfix", "shish-kebab", "core through", "deep-impale", "vital-pierce", "ruinously impale", "puncture deep", "skewer clean"],
        6: ["annihilate", "dissect", "unmake", "obliterate", "shred through", "pin to the earth", "savage", "rupture clean"],
        7: ["atomize", "vaporize", "erase from the map", "unmake completely", "turn to Swiss cheese", "obliterate clean", "unmake utterly", "skewer to dust"],
    },
}

# 24 crisp single-row timing-miss lines led by Sebastian's cadence.
TIMING_MISSES = [
    ("You hit where {D} was, but isn't.", "{A} hits where {D} used to be."),
    ("You swing where {D} stood a second ago.", "{A} swings where {D} just stood."),
    ("You strike {D}'s previous address.", "{A} strikes {D}'s previous spot."),
    ("You land a solid blow on {D}'s memory.", "{A} strikes where {D} used to be."),
    ("Your swing arrives right after {D} leaves.", "{A}'s swing arrives too late."),
    ("You punish the exact spot {D} vacated.", "{A} hits the empty spot {D} left."),
    ("You hit the air {D} just moved out of.", "{A} hits air where {D} just stood."),
    ("You ambush where {D} was, not where it is.", "{A} swings at {D}'s old footing."),
    ("You deliver a fierce blow to {D}'s afterimage.", "{A} hits {D}'s afterimage."),
    ("You clip the breeze {D} left behind.", "{A} clips the breeze behind {D}."),
    ("You attack {D}'s past location with conviction.", "{A} attacks {D}'s last position."),
    ("Your timing is impeccable, just one beat late.", "{A} swings a beat behind {D}."),
    ("You nail the space {D} occupied a moment ago.", "{A} misses {D} by half a beat."),
    ("You swing cleanly through where {D} was.", "{A} swings through {D}'s old spot."),
    ("You jab the echo of where {D} stood.", "{A} jabs the air where {D} stood."),
    ("You connect squarely with {D}'s former shadow.", "{A} strikes {D}'s former shadow."),
    ("You hit yesterday's {D}. Today's {D} moved.", "{A} swings behind {D}'s step."),
    ("You thrash the empty air {D} just abandoned.", "{A} thrashes the air behind {D}."),
    ("You lunge into {D}'s wake and hit nothing.", "{A} lunges into {D}'s wake."),
    ("Your blow lands on schedule. {D} left early.", "{A}'s blow lands after {D} moves."),
    ("You strike the exact inch {D} no longer uses.", "{A} misses {D} by an inch."),
    ("You hammer the space {D} just stepped off.", "{A} hammers empty space."),
    ("You swing at where {D} was, and air loses.", "{A} swings where {D} was."),
    ("You catch nothing but the draft behind {D}.", "{A} catches only the draft."),
]

# Deadpan snarky player misses (all single-row, zero internal newlines).
QUIRKY_MISSES = [
    ("You hit where {D} was, but isn't.", "{A} hits where {D} used to be."),
    ("You caress {D}. Why?", "{A} caresses {D}. Awkward."),
    ("You pat {D}. Explain yourself.", "{A} gently pats {D}."),
    ("You fumble your attack. Pathetic.", "{A} fumbles at {D}. Pathetic."),
    ("You stumble past {D}. Go train.", "{A} stumbles past {D}."),
    ("You miss {D}. Join a guild, FFS.", "{A} swings at empty air."),
    ("Your blade hits air. Air wins.", "{A} hits air. Air wins."),
    ("Even {D} looks disappointed.", "Even {D} pities {A}."),
    ("You miss {D} by a wide margin.", "{A} misses {D} by a mile."),
    ("Not an attack. Just a greeting.", "{A} greets {D} instead."),
    ("You swing and hit empty air.", "{A} swings at empty air."),
    ("You whiff. {D} looks bored.", "{A} whiffs at {D}."),
    ("You trip and miss {D}.", "{A} trips and misses {D}."),
    ("You poke the air beside {D}.", "{A} pokes air beside {D}."),
    ("You pat {D} by mistake.", "{A} pats {D} by mistake."),
    ("You lunge at {D}'s shadow.", "{A} lunges at {D}'s shadow."),
    ("You blink and lose track of {D}.", "{A} blinks and misses {D}."),
    ("You high-five {D} by mistake.", "{A} high-fives {D}."),
    ("Bold strategy. Zero damage.", "{A} tries zero damage."),
    ("You threaten {D}'s general area.", "{A} threatens the air."),
    ("You miss {D}. Gravity sighs.", "{A} misses {D}. Sad."),
    ("That swing owed {D} an apology.", "{A}'s swing misses badly."),
    ("You wave at {D}. Menacingly.", "{A} waves at {D}."),
    ("A brave attempt at nothing.", "{A} attempts nothing."),
    ("You miss {D}. Do not tell mom.", "{A} misses {D} completely."),
    ("Your aim took the day off.", "{A}'s aim took the day off."),
    ("You swipe at {D} and fail.", "{A} swipes at {D} and fails."),
    ("You bruise the air near {D}.", "{A} bruises empty air."),
    ("Close, if close meant wrong.", "{A} misses {D} cleanly."),
]

# Kept for backwards compatibility, strictly single-row (no internal newlines).
EXTENDED_MISSES = [
    ("You pat {D}. Please explain.", "{A} gently pats {D}."),
    ("You miss {D} by a wide margin.", "{A} misses {D} by a mile."),
    ("Not an attack on {D}, a greeting.", "{A} greets {D} instead."),
]

LOW_ATTACK_MISSES = [
    ("You stumble past {D}. Go train.", "{A} stumbles past {D}."),
    ("You whiff at {D}. Go train.", "{A} whiffs at {D}."),
    ("You fumble your attack. Pathetic.", "{A} fumbles at {D}. Pathetic."),
]

NO_GUILD_MISSES = [
    ("You miss {D}. Join a guild, FFS.", "{A} swings at empty air."),
    ("You miss {D}. Join a guild, FFS.", "{A} swings at empty air."),
]

MONSTER_MISSES = [
    ("{A} stumbles and misses you.", "{A} stumbles and misses {D}."),
    ("{A} lunges past you.", "{A} lunges past {D}."),
    ("{A} slips and whiffs.", "{A} slips and whiffs at {D}."),
    ("{A} snaps at empty air.", "{A} snaps at empty air."),
    ("{A} swings wide and misses.", "{A} swings wide at {D}."),
    ("{A} hits where you used to be.", "{A} hits where {D} used to be."),
]

# 24-line snarky taunt pool appended (~55%) to 1-2 damage player hits.
LOW_DAMAGE_TAUNTS = (
    "Please go train.",
    "Please level up.",
    "Please join a guild already.",
    "Are you even trying?",
    "It seems like you are faking it.",
    "Have you considered a weapon?",
    "That barely counts as rude.",
    "Did you mean to tickle it?",
    "A stiff breeze hits harder.",
    "Maybe swing with both eyes open.",
    "Even the floor felt nothing.",
    "Was that a love tap?",
    "Your ancestors are squinting.",
    "That felt more like a polite knock.",
    "Try putting your weight behind it.",
    "Bold choice, fighting with whispers.",
    "The guild master is crying.",
    "That could not bruise a ripe peach.",
    "Are we fighting or flirting?",
    "Next round, try hitting on purpose.",
    "A toddler with a spoon hits harder.",
    "You mildly inconvenienced it.",
    "Somewhere, a trainer sighs deeply.",
    "Is that your final answer?",
)

# 24-line snarky opener pool when attacking tiny / L1-2 critters.
TINY_CRITTER_WORDS = (
    "mouse", "rat", "guppy", "minnow", "sardine", "kitten", "beetle", "ant",
    "frog", "toad", "crab", "shrimp", "snail", "slug", "sparrow", "squirrel",
    "bunny", "hare", "moth", "wasp", "leech", "newt", "vole", "shroomling",
    "bat", "pigeon", "gull", "worm", "hedgehog", "chick", "roach", "cockroach",
    "spider", "bug", "fly", "gnat", "maggot", "larva", "perch", "crayfish",
    "sandpiper", "ferret", "weasel", "cat", "pufferfish", "urchin", "pip",
)

TINY_CRITTER_OPENERS = (
    "How brave of you.",
    "Truly, a hero of legend.",
    "The bards will omit this verse.",
    "Pick on someone your own gram weight.",
    "Valenholm sleeps safer tonight.",
    "A titanic clash for the history books.",
    "Truly fearless. It weighs almost nothing.",
    "Bold of you to challenge such a colossus.",
    "Surely songs will be sung of this.",
    "Try not to pull a muscle.",
    "The tavern crowd will pretend not to know you.",
    "A daring strike against a pocket-sized foe.",
    "Careful, it might sneeze on your boot.",
    "Peak heroism right here.",
    "A fearless warrior meets a tiny menace.",
    "You really woke up and chose bullying.",
    "High Sovereign Valen is slow-clapping.",
    "Somewhere, a real dragon yawns.",
    "An epic duel of questionable dignity.",
    "Truly, no critter is safe around you.",
    "You step up to a foe shorter than your ankle.",
    "History will politely look the other way.",
    "A masterclass in punching down.",
    "Nothing says champion like picking on tiny wildlife.",
)

# 24-line attack-named dodge pool when the PLAYER dodges an enemy attack.
# 'do a split' appears exactly once out of 24.
PLAYER_DODGE_LINES = (
    ("You sidestep {attack}.", "{D} sidesteps {attack}."),
    ("You duck under {attack}.", "{D} ducks under {attack}."),
    ("You slip cleanly past {attack}.", "{D} slips cleanly past {attack}."),
    ("You lean back and evade {attack}.", "{D} leans back and evades {attack}."),
    ("You pivot away from {attack}.", "{D} pivots away from {attack}."),
    ("You hop back from {attack}.", "{D} hops back from {attack}."),
    ("You weave right past {attack}.", "{D} weaves right past {attack}."),
    ("You sway out of {attack}'s path.", "{D} sways out of {attack}'s path."),
    ("You spin clear of {attack}.", "{D} spins clear of {attack}."),
    ("You drop low beneath {attack}.", "{D} drops low beneath {attack}."),
    ("You twist sideways past {attack}.", "{D} twists sideways past {attack}."),
    ("You bob clear of {attack}.", "{D} bobs clear of {attack}."),
    ("You step inside {attack} cleanly.", "{D} steps inside {attack} cleanly."),
    ("You skip lightly past {attack}.", "{D} skips lightly past {attack}."),
    ("You roll your shoulder past {attack}.", "{D} rolls past {attack}."),
    ("You pull back just clear of {attack}.", "{D} pulls back from {attack}."),
    ("You glide aside from {attack}.", "{D} glides aside from {attack}."),
    ("You tilt your head past {attack}.", "{D} tilts past {attack}."),
    ("You shift your footing and evade {attack}.", "{D} shifts footing and evades {attack}."),
    ("You dart clear of {attack}.", "{D} darts clear of {attack}."),
    ("You snap back from {attack}.", "{D} snaps back from {attack}."),
    ("You slide cleanly around {attack}.", "{D} slides around {attack}."),
    ("You vault clear of {attack}.", "{D} vaults clear of {attack}."),
    ("You do a split and dodge {attack}.", "{D} does a split and dodges {attack}."),
)

# 24-line attack-named dodge pool when a MOB dodges the player's attack.
MOB_DODGE_LINES = (
    ("{D} sidesteps {attack}.", "{D} sidesteps {A}'s attack."),
    ("{D} ducks under {attack}.", "{D} ducks under {A}'s attack."),
    ("{D} slips past {attack}.", "{D} slips past {A}'s attack."),
    ("{D} leans back from {attack}.", "{D} leans back from {A}'s attack."),
    ("{D} pivots away from {attack}.", "{D} pivots away from {A}'s attack."),
    ("{D} hops back from {attack}.", "{D} hops back from {A}'s attack."),
    ("{D} weaves past {attack}.", "{D} weaves past {A}'s attack."),
    ("{D} sways clear of {attack}.", "{D} sways clear of {A}'s attack."),
    ("{D} darts aside from {attack}.", "{D} darts aside from {A}'s attack."),
    ("{D} twists clear of {attack}.", "{D} twists clear of {A}'s attack."),
    ("{D} drops low beneath {attack}.", "{D} drops low beneath {A}'s attack."),
    ("{D} skips back from {attack}.", "{D} skips back from {A}'s attack."),
    ("{D} scurries clear of {attack}.", "{D} scurries clear of {A}'s attack."),
    ("{D} jerks away from {attack}.", "{D} jerks away from {A}'s attack."),
    ("{D} bobs under {attack}.", "{D} bobs under {A}'s attack."),
    ("{D} rolls away from {attack}.", "{D} rolls away from {A}'s attack."),
    ("{D} shifts clear of {attack}.", "{D} shifts clear of {A}'s attack."),
    ("{D} glides past {attack}.", "{D} glides past {A}'s attack."),
    ("{D} snaps back from {attack}.", "{D} snaps back from {A}'s attack."),
    ("{D} slides around {attack}.", "{D} slides around {A}'s attack."),
    ("{D} leaps clear of {attack}.", "{D} leaps clear of {A}'s attack."),
    ("{D} wriggles past {attack}.", "{D} wriggles past {A}'s attack."),
    ("{D} evades {attack} cleanly.", "{D} evades {A}'s attack cleanly."),
    ("{D} backs out of {attack}'s reach.", "{D} backs out of {A}'s reach."),
)

# 24-line skill-gated parry pool (ONLY used when defender has trained 'parry' > 0).
PLAYER_PARRY_LINES = (
    ("You parry {attack} cleanly.", "{D} parries {attack} cleanly."),
    ("You turn {attack} aside.", "{D} turns {attack} aside."),
    ("You deflect {attack} with practiced ease.", "{D} deflects {attack}."),
    ("You catch {attack} and guide it wide.", "{D} catches {attack} and guides it wide."),
    ("You knock {attack} off line.", "{D} knocks {attack} off line."),
    ("You check {attack} and shut it down.", "{D} checks {attack}."),
    ("You brush {attack} past your guard.", "{D} brushes {attack} aside."),
    ("You meet {attack} square and turn it away.", "{D} turns {attack} away."),
    ("You snap your guard up and parry {attack}.", "{D} parries {attack}."),
    ("You redirect {attack} into empty air.", "{D} redirects {attack}."),
    ("You intercept {attack} mid-motion.", "{D} intercepts {attack}."),
    ("You bat {attack} cleanly aside.", "{D} bats {attack} aside."),
    ("You slip your guard under {attack} and parry.", "{D} slips a guard under {attack}."),
    ("You angle your guard and glance {attack} off.", "{D} glances {attack} off."),
    ("You stop {attack} cold with a crisp parry.", "{D} stops {attack} cold."),
    ("You flick {attack} wide of your ribs.", "{D} flicks {attack} wide."),
    ("You block and turn {attack} away.", "{D} blocks and turns {attack} away."),
    ("You smother {attack} before it lands.", "{D} smothers {attack}."),
    ("You beat {attack} aside with calm timing.", "{D} beats {attack} aside."),
    ("You wedge {attack} off target.", "{D} wedges {attack} off target."),
    ("You read {attack} early and parry it.", "{D} reads {attack} and parries it."),
    ("You parry {attack} without breaking stride.", "{D} parries {attack} smoothly."),
    ("You sweep {attack} harmlessly wide.", "{D} sweeps {attack} wide."),
    ("You catch {attack} on the angle and deflect it.", "{D} deflects {attack} on the angle."),
)

GROIN_KICK_REACTIONS = (
    "Ow!",
    "Not cool.",
    "Cheap shot!",
    "Dirty move.",
    "Low blow!",
)

_BLUNT_WORDS = ("club", "mace", "hammer", "cudgel", "flail", "maul", "morningstar", "baton", "blackjack", "bat", "fist")
_PIERCING_WORDS = ("spear", "staff", "lance", "pike", "halberd", "rapier", "estoc", "trident", "javelin", "needle", "stiletto", "bow", "crossbow", "wand")
_BLADED_WORDS = ("sword", "dagger", "axe", "blade", "knife", "scimitar", "katana", "cleaver", "cutlass", "sabre", "saber", "dirk", "falchion", "claymore", "longsword", "shortsword")

# Grappling, throw, and slam verbs that MUST always target the whole creature
# ("You suplex runt."), NEVER attaching a body part ("You suplex runt's arm.").
WHOLE_BODY_VERBS = frozenset({
    "suplex", "body slam", "hip toss", "throw", "tackle", "sweep", "trip",
    "slam", "toss", "dropkick", "pile-drive", "catapult", "flatten",
    "launch skyward", "shoulder check", "shoulder-check",
})

# Verbs that name one specific body part. They must never be paired with a
# random body part ("You hamstring rat in the neck.").
BODY_PART_LOCKED_VERBS = frozenset({
    "hamstring", "gut", "decapitate", "behead", "kneecap", "eviscerate",
    "throat-slit", "slit throat", "disembowel", "scalp", "brain", "gut-slash",
    "gut-pierce", "heart-pierce", "viscera-slice",
})

SELF_LOCATED_VERBS = frozenset({
    "shin-kick", "knee", "groin kick", "calf kick", "inside leg kick",
    "thigh kick", "chest kick", "rib jab", "chin check", "nose flick",
    "liver shot", "throat chop", "cheek slap", "shoulder tap",
    "knee strike", "body jab", "body shot",
})

# Verbs where natural English requires '<verb> <target> in the <part>'.
IN_THE_VERBS = frozenset({
    "stab", "stabs", "strike", "strikes", "jab", "jabs", "quick jab",
    "punch", "punches", "kick", "kicks", "hit", "hits",
    "lightly hit", "lightly hits", "poke", "pokes", "toe poke",
    "whack", "whacks", "smack", "smacks", "wallop", "wallops",
    "thump", "thumps", "slap", "slaps", "open-hand slap", "bitch slap",
    "bonk", "bonks", "bop", "bops", "boop", "boops",
    "club", "clubs", "bash", "bashes", "clout", "clouts",
    "thwack", "thwacks", "tap", "taps", "knuckle tap", "shin tap", "heel tap",
    "rap", "raps", "knock", "knocks", "nudge", "nudges", "prod", "prods",
    "flick", "flicks", "elbow", "elbows", "lead elbow", "spinning elbow",
    "headbutt", "headbutts", "sucker punch", "sucker punches",
    "low kick", "low-kick", "low-kicks", "snap kick", "front kick",
    "side kick", "push kick", "roundhouse kick", "roundhouse", "roundhouses",
    "axe kick", "tornado kick", "spinning heel kick", "jumping front kick",
    "crescent kick", "wheel kick", "superman punch", "overhand right",
    "haymaker", "hook", "lead hook", "hook punch", "cross", "uppercut",
    "short uppercut", "backfist", "spinning backfist", "flying knee",
    "palm strike", "palm heel", "ridge hand", "hammerfist", "forearm smash",
    "backhand", "backhands", "chop", "chops", "hammer", "hammers",
    "pummel", "pummels", "pound", "pounds", "clobber", "clobbers",
    "bludgeon", "bludgeons", "cudgel", "cudgels", "spike", "spikes",
    "lance", "lances", "goad", "goads", "needle", "needles",
    "sting", "stings", "pin", "pins", "bite", "bites",
    "jar", "jars", "bump", "bumps", "pat", "pats", "pinch", "pinches",
    "prick", "pricks", "tag", "tags", "deep-stab", "deep-stabs",
})

# Explicit reference set of possessive-form verbs for tests and audits.
POSSESSIVE_VERBS = frozenset({
    "dissect", "cleave", "shred", "mangle", "maul", "crush", "rend",
    "sunder", "flay", "slice", "fillet", "hew", "shear", "hack",
    "carve", "nick", "gash", "rake", "rip", "split", "bruise", "batter",
    "graze", "cut", "slash", "score", "clip", "skim", "lacerate",
    "whittle", "maim", "butcher", "savage", "bisect", "reap", "slaughter",
    "decimate", "sever", "dismember", "unseam", "mince", "crunch",
    "pulverize", "splinter", "wreck", "shatter", "demolish",
    "pancake", "bone-crush", "ruin", "squash", "break", "dent",
    "skewer", "pierce", "impale", "perforate", "harpoon", "puncture",
    "drill", "claw", "scratch", "ravage",
})


def use_in_the_grammar(verb):
    """Return True only for verbs that take '<verb> <target> in the <part>'."""
    v = str(verb or "").strip().lower()
    if verb_has_preposition(v):
        return False
    return v in IN_THE_VERBS


def short_combat_name(target):
    """Return an ultra-short combat noun for a monster (e.g. 'rat', 'goblin', 'spider')."""
    if target is None:
        return "foe"
    try:
        explicit = getattr(target.db, "combat_name", None)
        if explicit:
            return str(explicit).strip()
    except Exception:
        pass
    try:
        if target.attributes.get("proper_name"):
            raw = str(getattr(target.db, "short_name", None) or target.key or "foe").strip()
            return raw.split()[0] if raw else "foe"
    except Exception:
        pass
    raw = ""
    try:
        raw = str(getattr(target.db, "short_name", None) or target.key or "foe").strip()
    except Exception:
        raw = str(getattr(target, "key", "foe") or "foe").strip()
    low = raw.lower()
    for art in _ARTICLES:
        if low.startswith(art):
            raw = raw[len(art):].strip()
            low = raw.lower()
            break
    tokens = [t for t in re.split(r"\s+", raw) if t]
    if not tokens:
        return "foe"
    core = [t for t in tokens if t.lower().strip(",.") not in _STRIP_ADJECTIVES]
    if core:
        return core[-1].lower()
    return tokens[-1].lower()


def short_attack_name(target):
    """Return crisp attack-opener name: rank + base species (e.g. 'seasoned slime', 'rat')."""
    if target is None:
        return "foe"
    try:
        if target.attributes.get("proper_name"):
            return str(getattr(target.db, "short_name", None) or target.key or "foe").strip()
    except Exception:
        pass
    species = short_combat_name(target)
    try:
        from typeclasses.monsters import tier_word
        lvl = int(getattr(getattr(target, "db", None), "level", 1) or 1)
        rank = tier_word(lvl)
        if rank:
            return "%s %s" % (rank, species)
    except Exception:
        pass
    return species


def is_tiny_critter(target):
    """Return True if target is a tiny or L1-2 critter worthy of a snarky opener."""
    if target is None:
        return False
    lvl = int(getattr(getattr(target, "db", None), "level", 1) or 1)
    blob = " ".join(
        str(x or "")
        for x in (
            getattr(target, "key", ""),
            getattr(getattr(target, "db", None), "short_name", ""),
            getattr(getattr(target, "db", None), "species", ""),
        )
    ).lower()
    if any(w in blob for w in TINY_CRITTER_WORDS):
        return lvl <= 3
    return False


def format_attack_opener(target, rng=None, force_quip=False):
    """Return the player's attack-start line, with snarky quip for tiny critters."""
    rng = rng or random
    name = short_attack_name(target)
    if is_tiny_critter(target) and (force_quip or rng.random() < 0.80):
        quip = rng.choice(TINY_CRITTER_OPENERS)
        return "You attack %s! %s" % (name, quip)
    return "You attack %s!" % name


def weapon_category(char):
    """Return 'unarmed', 'bladed', 'blunt', or 'piercing' based on wielded weapon."""
    if char is None:
        return "unarmed"
    wielded = None
    try:
        for obj in char.contents:
            if getattr(obj.db, "wielded", False):
                wielded = obj
                break
    except Exception:
        wielded = None
    if wielded is None:
        return "unarmed"
    wtype = ""
    dtype = ""
    key = ""
    try:
        wtype = str(getattr(wielded.db, "weapon_type", "") or "").lower()
        dtype = str(getattr(wielded.db, "damage_type", "") or "").lower()
        key = str(getattr(wielded, "key", "") or "").lower()
    except Exception:
        pass
    blob = " ".join((wtype, dtype, key))
    if any(w in blob for w in ("pierce", "piercing", "thrust", "staff")) or any(w in blob for w in _PIERCING_WORDS):
        return "piercing"
    if any(w in blob for w in ("blunt", "crush", "bash", "smash")) or any(w in blob for w in _BLUNT_WORDS):
        return "blunt"
    if any(w in blob for w in ("slash", "blade", "cut", "edge")) or any(w in blob for w in _BLADED_WORDS):
        return "bladed"
    return "bladed"


def incoming_attack_noun(attacker, rng=None):
    """Derive a natural attack noun ('the claw', 'the bite', 'the slash', 'the punch', etc.)."""
    rng = rng or random
    if attacker is None:
        return "the strike"
    # Check if attacker is a monster with species/archetype cues
    is_mob = bool(getattr(getattr(attacker, "db", None), "is_monster", False))
    if is_mob:
        blob = " ".join(
            str(x or "")
            for x in (
                getattr(attacker, "key", ""),
                getattr(attacker.db, "short_name", ""),
                getattr(attacker.db, "species", ""),
                getattr(attacker.db, "attack_verb", ""),
            )
        ).lower()
        if any(w in blob for w in ("slime", "ooze", "jelly", "blob", "pudding")):
            return rng.choice(("the pseudopod", "the lunge", "the splash", "the slime lash"))
        if any(w in blob for w in ("crab", "lobster", "scorpion", "crayfish")):
            return rng.choice(("the pincer", "the snap", "the claw", "the snip"))
        if any(w in blob for w in ("wasp", "hornet", "bee", "mantis", "beetle", "ant", "spider")):
            return rng.choice(("the sting", "the bite", "the mandibles", "the lunge"))
        if any(w in blob for w in ("gull", "crow", "owl", "vulture", "pigeon", "bat", "sandpiper", "sparrow")):
            return rng.choice(("the peck", "the talon", "the swoop", "the wing buffet"))
        if any(w in blob for w in ("rat", "mouse", "wolf", "hound", "fox", "badger", "boar", "otter", "vole", "kitten")):
            return rng.choice(("the bite", "the claw", "the lunge", "the swipe"))
        if any(w in blob for w in ("skeleton", "goblin", "orc", "bandit", "soldier", "imp", "gremlin", "gargoyle")):
            return rng.choice(("the slash", "the swing", "the strike", "the swipe"))
        return rng.choice(("the lunge", "the swipe", "the strike", "the bite"))

    # Player attacker: derive from wielded weapon category
    cat = weapon_category(attacker)
    if cat == "bladed":
        return rng.choice(("the slash", "the cut", "the blade", "the swing"))
    if cat == "blunt":
        return rng.choice(("the smash", "the swing", "the bash", "the blow"))
    if cat == "piercing":
        return rng.choice(("the thrust", "the lunge", "the stab", "the jab"))
    return rng.choice(("the punch", "the kick", "the jab", "the strike"))


def damage_tier(amount):
    """Map integer damage to prose tier 1..7."""
    dmg = int(amount or 0)
    if dmg <= 1:
        return 1
    if dmg == 2:
        return 2
    if dmg <= 5:
        return 3
    if dmg <= 10:
        return 4
    if dmg <= 19:
        return 5
    if dmg <= 34:
        return 6
    return 7


def pick_player_verb(char, amount, rng=None, category=None, target=None):
    """Pick a weapon-aware verb for the player's damage tier (anatomy-safe)."""
    rng = rng or random
    cat = category or weapon_category(char)
    tier = damage_tier(amount)
    pool = list(PLAYER_VERBS.get(cat, PLAYER_VERBS["unarmed"]).get(tier, PLAYER_VERBS["unarmed"][1]))
    if target is not None:
        try:
            from world import anatomy
            if anatomy.is_amorphous(target):
                pool = [v for v in pool if v != "groin kick"]
        except Exception:
            pass
    return rng.choice(pool)


_PREPOSITIONS = ("into", "through", "at", "onto", "in", "to", "on")


def verb_has_preposition(verb):
    words = str(verb or "").lower().split()
    return any(w in _PREPOSITIONS for w in words)


def possessive(name):
    name = str(name or "foe")
    if name.lower() == "you":
        return "your"
    return name + ("'" if name.endswith("s") else "'s")


def format_hit_phrase(attacker_name, verb, defender_name, part=None, target=None, rng=None, short=False):
    """Build a grammatically sound, single-row combat hit phrase.

    - Whole-body verbs ('suplex', 'body slam', 'hip toss', 'tackle', 'sweep', 'trip', etc.)
      ALWAYS target the whole creature ('You suplex runt.'), never a body part.
    - Body-part-locked verbs ('groin kick', 'calf kick', 'liver shot', etc.) never pair with
      a random extra body part; 'groin kick' appends a crisp deadpan reaction ('Ow!', 'Not cool.').
    - Amorphous targets (slime/ooze) use dedicated deadpan phrasing from world.anatomy.
    """
    rng = rng or random
    verb = str(verb or "hit").strip()
    vlow = verb.lower()
    part_str = str(part or "").strip()

    if vlow in WHOLE_BODY_VERBS:
        return "%s %s %s." % (attacker_name, verb, defender_name)

    if target is not None:
        try:
            from world import anatomy
            if anatomy.is_amorphous(target):
                if part_str:
                    return anatomy.format_amorphous_hit(
                        attacker_name, verb, defender_name, rng=rng, short=short
                    )
                return "%s %s %s." % (attacker_name, verb, defender_name)
        except Exception:
            pass

    if vlow == "groin kick":
        reaction = rng.choice(GROIN_KICK_REACTIONS)
        return "%s %s %s. %s" % (attacker_name, verb, defender_name, reaction)

    if not part_str or vlow in BODY_PART_LOCKED_VERBS or vlow in SELF_LOCATED_VERBS:
        return "%s %s %s." % (attacker_name, verb, defender_name)

    if use_in_the_grammar(verb):
        return "%s %s %s in the %s." % (attacker_name, verb, defender_name, part_str)
    return "%s %s %s %s." % (attacker_name, verb, possessive(defender_name), part_str)


def maybe_low_damage_taunt(amount, rng=None, force=False):
    """On 1-2 damage player hits, ~55% chance to return a deadpan snarky taunt."""
    dmg = int(amount or 0)
    if not force and dmg not in (1, 2):
        return ""
    rng = rng or random
    if force or rng.random() < 0.55:
        return rng.choice(LOW_DAMAGE_TAUNTS)
    return ""


def should_include_part(amount, crit=False, called_shot=False, rng=None):
    """Decide whether to mention a body part based on damage tier."""
    if crit or called_shot:
        return True
    rng = rng or random
    dmg = int(amount or 0)
    if dmg <= 3:
        return rng.random() < 0.20
    if dmg <= 6:
        return rng.random() < 0.50
    return rng.random() < 0.85


def third_person_verb(verb):
    """Convert a 2nd-person verb phrase into 3rd-person singular for room observers."""
    v = str(verb or "hit").strip()
    if not v:
        return "hits"
    parts = v.split(" ", 1)
    head = parts[0]
    tail = (" " + parts[1]) if len(parts) > 1 else ""
    if head.endswith(("sh", "ch", "x", "z", "s", "o")):
        head3 = head + "es"
    elif head.endswith("y") and len(head) > 1 and head[-2] not in "aeiou":
        head3 = head[:-1] + "ies"
    else:
        head3 = head + "s"
    return head3 + tail


def has_find_weakness(char):
    """Return True if char has trained 'find weakness' (or 'weakspot_sense')."""
    if char is None:
        return False
    try:
        from world import prestige
        for key in ("find weakness", "find_weakness", "weakspot_sense", "weakspot sense"):
            if prestige.mastery(char, key) > 0:
                return True
    except Exception:
        pass
    skills = getattr(getattr(char, "db", None), "skills", None)
    if hasattr(skills, "items"):
        for k, v in skills.items():
            kl = str(k).strip().lower().replace("_", " ")
            if kl in ("find weakness", "weakspot sense"):
                try:
                    if int(v or 0) > 0:
                        return True
                except (TypeError, ValueError):
                    pass
    if bool(getattr(getattr(char, "db", None), "weakspot_sense", False)):
        return True
    return False


def vulnerability_hint(target, amount, category="unarmed", part="ribs", rng=None, force=False, char=None):
    """Return a subtle diegetic vulnerability hint on strong hits (dmg >= 10)."""
    rng = rng or random
    if char is not None and not force and not has_find_weakness(char):
        return ""
    dmg = int(amount or 0)
    if not force and dmg < 10:
        return ""
    if not force and rng.random() > 0.55:
        return ""
    blob = ""
    try:
        blob = " ".join([
            str(getattr(target, "key", "") or ""),
            str(getattr(target.db, "short_name", "") or ""),
            str(getattr(target.db, "species", "") or ""),
        ]).lower()
    except Exception:
        pass
    if any(k in blob for k in ("skeleton", "skeletal", "bone", "lich", "undead", "wight")):
        if category == "blunt":
            return "Blunt force rattles its brittle bones twice as hard."
        return "Its dry bones shudder; heavy blunt force would shatter it."
    if any(k in blob for k in ("spider", "cockroach", "beetle", "crab", "scorpion", "carapace")):
        if category in ("bladed", "piercing"):
            return "Steel bites deep into the soft carapace seam, drawing a sharp hiss."
        return "You hear its carapace buckle along a thin joint."
    if any(k in blob for k in ("mage", "wizard", "warlock", "sorcerer", "acolyte", "cultist", "witch")):
        return "You hear a deep crack in its %s." % (part or "ribs")
    if any(k in blob for k in ("slime", "ooze", "jelly")):
        return "Its gelatinous core ripples; fire or lightning would boil it fast."
    return "You hear a deep crack in its %s, hinting at a weak spot." % (part or "ribs")


def format_player_miss(target, attacker_name="You", rng=None, char=None):
    """Return single-row (player_line, room_line) for a deadpan snarky player miss."""
    rng = rng or random
    short = short_combat_name(target)
    pool = list(QUIRKY_MISSES) + list(TIMING_MISSES) + list(EXTENDED_MISSES)

    if char is not None:
        no_guild = False
        low_attack = False
        try:
            from world import prestige
            cls = (prestige.char_class(char) or "Adventurer").strip().lower()
            no_guild = cls in ("", "adventurer", "none")
            atk = int(prestige.mastery(char, "attack") or 0)
            low_attack = atk < 25
        except Exception:
            pass
        if not no_guild:
            pool = [pair for pair in pool if "guild" not in pair[0].lower()]
        else:
            pool.extend(NO_GUILD_MISSES * 2)
        if not low_attack:
            pool = [pair for pair in pool if "train" not in pair[0].lower()]
        else:
            pool.extend(LOW_ATTACK_MISSES * 2)

    p_tmpl, r_tmpl = rng.choice(pool)
    return p_tmpl.format(A="You", D=short), r_tmpl.format(A=attacker_name, D=short)


def format_monster_miss(target, defender_name="you", rng=None):
    """Return single-row (player_line, room_line) for a monster miss."""
    rng = rng or random
    short_cap = short_combat_name(target).capitalize()
    p_tmpl, r_tmpl = rng.choice(MONSTER_MISSES)
    return p_tmpl.format(A=short_cap, D="you"), r_tmpl.format(A=short_cap, D=defender_name)


def format_player_dodge(attacker, defender_name="You", rng=None):
    """Return single-row (player_line, room_line) naming the incoming enemy attack."""
    rng = rng or random
    attack = incoming_attack_noun(attacker, rng=rng)
    p_tmpl, r_tmpl = rng.choice(PLAYER_DODGE_LINES)
    return p_tmpl.format(attack=attack, D="You"), r_tmpl.format(attack=attack, D=defender_name)


def format_mob_dodge(target, attacker=None, attacker_name="you", rng=None):
    """Return single-row (player_line, room_line) when a mob dodges the player's attack."""
    rng = rng or random
    short_cap = short_combat_name(target).capitalize()
    attack = incoming_attack_noun(attacker, rng=rng)
    p_tmpl, r_tmpl = rng.choice(MOB_DODGE_LINES)
    return p_tmpl.format(D=short_cap, attack=attack, A="you"), r_tmpl.format(D=short_cap, attack=attack, A=attacker_name)


def format_player_parry(attacker, defender_name="You", rng=None):
    """Return single-row (player_line, room_line) for a trained parry naming the attack."""
    rng = rng or random
    attack = incoming_attack_noun(attacker, rng=rng)
    p_tmpl, r_tmpl = rng.choice(PLAYER_PARRY_LINES)
    return p_tmpl.format(attack=attack, D="You"), r_tmpl.format(attack=attack, D=defender_name)
