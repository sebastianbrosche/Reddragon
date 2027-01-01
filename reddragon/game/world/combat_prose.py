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
    "throat chop", "groin kick", "groin punch",
]

_UNARMED_FINISHER = [
    "roundhouse kick", "superman punch", "flying knee", "spinning backfist", "spinning heel kick",
    "axe kick", "tornado kick", "overhand right", "liver shot", "jumping front kick",
    "suplex", "body slam", "hip toss", "pile-drive", "dropkick",
    "sucker punch", "bitch slap", "haymaker", "spinning elbow", "crescent kick",
    "wheel kick", "groin kick", "groin punch",
]

_UNARMED_DEVASTATE = [
    "obliterate", "devastate", "bone-break", "catapult", "ruin",
    "demolish", "mangle", "ravage", "suplex", "body slam",
    "hip toss", "tornado kick", "flying knee", "spinning heel kick", "axe kick",
    "superman punch", "overhand right", "pile-drive", "dropkick", "haymaker",
    "meteor kick", "dragon uppercut",
]

_UNARMED_ANNIHILATE = [
    "annihilate", "atomize", "vaporize", "unmake", "flatten",
    "launch skyward", "erase", "splatter", "suplex", "body slam",
    "tornado kick", "flying knee", "spinning heel kick", "axe kick", "superman punch",
    "pile-drive", "dropkick", "spinning axe kick", "devastate", "obliterate",
    "demolish", "meteor kick",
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
    ("You land a solid blow on {D}'s shadow.", "{A} strikes where {D} used to be."),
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
    ("You almost fumble your blow.", "{A} almost fumbles at {D}."),
    ("You swing, confused, at thin air.", "{A} swings confused at {D}."),
    ("You miss like a fresh recruit.", "{A} misses like a fresh recruit."),
    ("You slip and fail to make contact.", "{A} slips and misses {D}."),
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
    ('You miss {D}. Join a guild, FFS.', "{A} swings at empty air."),
    ('You miss {D}. Please join a guild already.', "{A} swings at empty air."),
    ('You miss {D}. Six doors are open. Pick one.', "{A} swings at empty air."),
    ('You miss {D}. The guild masters are not coming to you.', "{A} swings at empty air."),
    ('You miss {D}. Even a guildless swing needs a plan.', "{A} swings at empty air."),
    ('You miss {D}. Try joining a guild before trying again.', "{A} swings at empty air."),
    ('You miss {D}. The Portal Room is southwest. Just saying.', "{A} swings at empty air."),
    ('You miss {D}. No guild, no shame, but maybe a guild.', "{A} swings at empty air."),
    ('You miss {D}. Ironbound would like a word.', "{A} swings at empty air."),
    ('You miss {D}. Ashen Fist does not miss like that.', "{A} swings at empty air."),
    ('You miss {D}. An Evoker would have blamed the air.', "{A} swings at empty air."),
    ('You miss {D}. A Dawnweaver would call this a lesson.', "{A} swings at empty air."),
    ('You miss {D}. A Nightblade misses on purpose. You did not.', "{A} swings at empty air."),
    ('You miss {D}. A Shapeshifter at least has an excuse.', "{A} swings at empty air."),
    ('You miss {D}. Six base guilds. Zero joined.', "{A} swings at empty air."),
    ('You miss {D}. The guild rolls remain unsigned.', "{A} swings at empty air."),
    ('You miss {D}. Others exist. They are not taking walk-ins.', "{A} swings at empty air."),
    ('You miss {D}. Your form is freelance. It shows.', "{A} swings at empty air."),
    ('You miss {D}. Consider an oath. Any of the six.', "{A} swings at empty air."),
    ('You miss {D}. Guildless and aimless, a matched pair.', "{A} swings at empty air."),
    ('You miss {D}. The guild hall door is still open.', "{A} swings at empty air."),
    ('You miss {D}. Somewhere a guild master sighs.', "{A} swings at empty air."),
]

MONSTER_MISSES = [
    ("{A} trips and misses you.", "{A} trips and misses {D}."),
    ("{A} slips on loose grit.", "{A} slips and misses {D}."),
    ("{A} almost fumbles the blow.", "{A} almost fumbles at {D}."),
    ("{A} gets confused and misses.", "{A} is confused and misses {D}."),
    ("{A} fails to make contact.", "{A} fails to touch {D}."),
    ("{A} flails like a new recruit.", "{A} flails and misses {D}."),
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
    "Really?!",
    "I wonder why you're the first.",
    "How brave of you?!",
    "Truly, a hero of legend.",
    "The bards will omit this verse.",
    "Pick on someone your own gram weight.",
    "Valenholm sleeps safer tonight.",
    "A titanic clash for the history books?!",
    "Truly fearless. That guy is smaller than your shoe.",
    "Bold of you to challenge such a colossus.",
    "Surely songs will be sung of this.",
    "Try not to pull a muscle.",
    "The tavern crowd will pretend not to know you.",
    "A daring strike against a pocket-sized foe.",
    "Careful, it might sneeze on your boot.",
    "Peak heroism right here?!",
    "You really woke up and chose bullying.",
    "High Sovereign Valen is slow-clapping.",
    "Somewhere, a real dragon yawns.",
    "An epic duel of questionable dignity.",
    "Truly, no critter is safe around you.",
    "History will politely look the other way.",
    "A masterclass in punching down.",
    "Nothing says champion like picking on tiny wildlife.",
    "Are you sure you can handle that?!",
    "Bold move. Nobody else dared, obviously.",
    "You're not messing around, are you?",
    "No mercy. Not even a little.",
    "Straight for the throat. Its tiny throat.",
    "Someone skipped breakfast and chose violence.",
    "Absolutely ruthless. Mildly embarrassing.",
    "Calm down, it was just standing there.",
    "You came here to win, clearly.",
    "Somebody has a point to prove.",
    "That escalated quickly.",
    "Its mother will hear about this.",
    "Merciless. Also, unnecessary.",
    "Overkill is still a kind of kill.",
    "That will surely give you bragging rights.",
    "Books will be written of this epic clash.",
    "The bards are already tuning their lutes.",
    "Historians will argue about this one for centuries.",
    "A saga in the making. A short saga.",
    "Frame this moment. Tell your grandchildren.",
    "Write it in your memoirs, chapter one.",
    "The guild will put up a small plaque.",
    "Brag about this one at the tavern. Quietly.",
    "A trophy for the shelf. A very small shelf.",
    "Don't tell anyone about this, please.",
    "We will keep this between us.",
    "Nobody needs to hear about this.",
    "What happens here stays here.",
    "Best not mention this at the guild.",
    "Your secret is safe. Mostly.",
    "Let us never speak of this again.",
    "Quick, before anyone sees.",
    "Pull your hood up first.",
    "Make sure nobody is watching.",
    "This stays off your record.",
    "Gnosis saw that. He will not say anything. Probably.",
    "Leave this out of your memoirs.",
    "Do it quick and act natural.",
    "If anyone asks, it was a dragon.",
    "Tell them it was twice your size.",
    "Close the door first. Oh wait.",
    "Your guildmaster must never know.",
    "Sisong would be disappointed.",
    "Lower your voice. People talk.",
    "Blame the dog if anyone asks.",
)

# 24-line disappointed-monster miss/fumble pool (single-row, <= 36-friendly where possible).
DISAPPOINTED_MISS_LINES = (
    ("Even {D} looks disappointed as you wildly miss.", "Even {D} looks disappointed as {A} wildly misses."),
    ("Even {D} is disappointed at your pathetic failure.", "Even {D} is disappointed at {A}'s pathetic failure."),
    ("Even {D} sighs as you fumble your attack.", "Even {D} sighs as {A} fumbles the attack."),
    ("Even {D} looks embarrassed for you as you miss.", "Even {D} looks embarrassed as {A} misses."),
    ("{D} stares in disbelief as you whiff completely.", "{D} stares in disbelief as {A} whiffs completely."),
    ("Even {D} shakes its head at that pathetic swing.", "Even {D} shakes its head at {A}'s swing."),
    ("Even {D} expected better than that wild miss.", "Even {D} expected better than {A}'s miss."),
    ("{D} blinks slowly as you hit nothing at all.", "{D} blinks slowly as {A} hits nothing."),
    ("Even {D} looks bored by your clumsy fumble.", "Even {D} looks bored by {A}'s fumble."),
    ("Even {D} feels sorry for you after that miss.", "Even {D} feels sorry for {A} after that miss."),
    ("{D} yawns loudly as your attack sails wide.", "{D} yawns loudly as {A}'s attack sails wide."),
    ("Even {D} is judging your footwork right now.", "Even {D} is judging {A}'s footwork."),
    ("Even {D} looks let down by that sad swing.", "Even {D} looks let down by {A}'s swing."),
    ("{D} tilts its head at your terrible aim.", "{D} tilts its head at {A}'s aim."),
    ("Even {D} seems offended by how badly you missed.", "Even {D} seems offended by {A}'s miss."),
    ("Even {D} winces out of secondhand shame.", "Even {D} winces out of secondhand shame."),
    ("{D} does not even flinch as you whiff past it.", "{D} does not even flinch as {A} whiffs."),
    ("Even {D} thought you would at least come close.", "Even {D} thought {A} would come close."),
    ("Even {D} looks mildly depressed by your form.", "Even {D} looks depressed by {A}'s form."),
    ("{D} watches your wild miss with quiet pity.", "{D} watches {A}'s miss with quiet pity."),
    ("Even {D} is unimpressed by your flailing.", "Even {D} is unimpressed by {A}'s flailing."),
    ("Even {D} stops bracing when it sees your swing.", "Even {D} stops bracing at {A}'s swing."),
    ("{D} looks genuinely concerned for your training.", "{D} looks concerned for {A}'s training."),
    ("Even {D} wonders how you missed from here.", "Even {D} wonders how {A} missed from here."),
)

# 24-line affectionate 1-2 damage graze pool (single-row).
AFFECTIONATE_GRAZE_LINES = (
    "You pet {D}. Why tho?",
    "You stroke {D}. Consider adopting it.",
    "You pat {D}. It is not a dog.",
    "You boop {D}. Bold strategy.",
    "You caress {D}. Get a room.",
    "You tickle {D}. It is now your friend.",
    "You pet {D}. It purrs. Wrong outcome.",
    "You stroke {D}. Have you named it yet?",
    "You nudge {D}. Swipe right?",
    "You pat {D}. Very supportive.",
    "You stroke {D}. It expects treats now.",
    "You pet {D}. Fetch the leash.",
    "You give {D} a cuddle. Why tho?",
    "You tap {D}. It asks if you are okay.",
    "You pet {D}. Write it a poem next.",
    "You stroke {D}. It is going on your fridge.",
    "You pat {D}. Adoption papers pending.",
    "You pet {D}. Your guild master weeps.",
    "You boop {D} on the nose. Why tho?",
    "You stroke {D}. Combat, not courtship.",
    "You pet {D}. It will follow you home now.",
    "You pat {D}. Ten out of ten good boy.",
    "You hug {D} with a weapon. Odd.",
    "You pet {D}. It sends you a friend request.",
    "You punch {D} in the shoulder. How old are you? Twelve?",
    "You give {D} a dead arm. Recess is over.",
    "You flick {D} on the ear. Grow up.",
    "You punch {D} in the shoulder. Tag, you're it?",
    "You noogie {D}. Is this the playground?",
    "You poke {D} in the ribs. Twelve. You are twelve.",
    "You slap {D} on the arm. Did your mum see that?",
    "You punch {D} lightly. Want a juice box?",
    "You give {D} a wet willy. Seriously?",
    "You shove {D}. Teacher is coming.",
    "You punch {D} in the shoulder. Go stand in the corner.",
    "You flick {D}. Bedtime is at eight, champ.",
)

# 24-line underwater player dodge pool (ZERO dry-land verbs, names {attack}).
UNDERWATER_PLAYER_DODGE_LINES = (
    ("You glide aside past {attack}.", "{D} glides aside past {attack}."),
    ("You kick backward through the current past {attack}.", "{D} kicks backward through the current past {attack}."),
    ("You twist aside in a swirl of bubbles from {attack}.", "{D} twists aside in a swirl of bubbles from {attack}."),
    ("You drift clear of {attack}.", "{D} drifts clear of {attack}."),
    ("You dive below {attack} cleanly.", "{D} dives below {attack} cleanly."),
    ("You roll through the current past {attack}.", "{D} rolls through the current past {attack}."),
    ("You bank sideways away from {attack}.", "{D} banks sideways away from {attack}."),
    ("You tuck and slip under {attack}.", "{D} tucks and slips under {attack}."),
    ("You fin backward out of {attack}'s reach.", "{D} fins backward out of {attack}'s reach."),
    ("You dart sideways through the kelp past {attack}.", "{D} darts sideways past {attack}."),
    ("You rise cleanly above {attack}.", "{D} rises cleanly above {attack}."),
    ("You corkscrew away from {attack}.", "{D} corkscrews away from {attack}."),
    ("You float calmly clear of {attack}.", "{D} floats calmly clear of {attack}."),
    ("You swim wide around {attack}.", "{D} swims wide around {attack}."),
    ("You sink beneath {attack} in a trail of bubbles.", "{D} sinks beneath {attack}."),
    ("You veer smoothly past {attack}.", "{D} veers smoothly past {attack}."),
    ("You ride the swell clear of {attack}.", "{D} rides the swell clear of {attack}."),
    ("You sweep sideways out of {attack}'s path.", "{D} sweeps sideways out of {attack}'s path."),
    ("You curl through the tide past {attack}.", "{D} curls through the tide past {attack}."),
    ("You slip through the undertow away from {attack}.", "{D} slips through the undertow away from {attack}."),
    ("You paddle clear of {attack} just in time.", "{D} paddles clear of {attack}."),
    ("You angle downward beneath {attack}.", "{D} angles downward beneath {attack}."),
    ("You sway with the current past {attack}.", "{D} sways with the current past {attack}."),
    ("You kick upward cleanly over {attack}.", "{D} kicks upward cleanly over {attack}."),
)

# 24-line underwater mob dodge pool (ZERO dry-land verbs, names {attack}).
UNDERWATER_MOB_DODGE_LINES = (
    ("{D} glides aside past {attack}.", "{D} glides aside past {A}'s attack."),
    ("{D} darts through the current past {attack}.", "{D} darts through the current past {A}'s attack."),
    ("{D} twists away in a swirl of bubbles from {attack}.", "{D} twists away in bubbles from {A}'s attack."),
    ("{D} drifts clear of {attack}.", "{D} drifts clear of {A}'s attack."),
    ("{D} dives beneath {attack}.", "{D} dives beneath {A}'s attack."),
    ("{D} banks sideways past {attack}.", "{D} banks sideways past {A}'s attack."),
    ("{D} slips cleanly under {attack}.", "{D} slips cleanly under {A}'s attack."),
    ("{D} rolls through the water past {attack}.", "{D} rolls through the water past {A}'s attack."),
    ("{D} rises swiftly above {attack}.", "{D} rises swiftly above {A}'s attack."),
    ("{D} corkscrews clear of {attack}.", "{D} corkscrews clear of {A}'s attack."),
    ("{D} floats calmly out of {attack}'s path.", "{D} floats calmly out of {A}'s path."),
    ("{D} swims wide around {attack}.", "{D} swims wide around {A}'s attack."),
    ("{D} sinks beneath {attack} in a cloud of bubbles.", "{D} sinks beneath {A}'s attack."),
    ("{D} veers smoothly past {attack}.", "{D} veers smoothly past {A}'s attack."),
    ("{D} rides the current clear of {attack}.", "{D} rides the current clear of {A}'s attack."),
    ("{D} sweeps sideways away from {attack}.", "{D} sweeps sideways away from {A}'s attack."),
    ("{D} curls through the tide past {attack}.", "{D} curls through the tide past {A}'s attack."),
    ("{D} slips through the undertow from {attack}.", "{D} slips through the undertow from {A}'s attack."),
    ("{D} flicks its tail and clears {attack}.", "{D} flicks its tail and clears {A}'s attack."),
    ("{D} angles downward beneath {attack}.", "{D} angles downward beneath {A}'s attack."),
    ("{D} sways with the swell past {attack}.", "{D} sways with the swell past {A}'s attack."),
    ("{D} shoots upward cleanly over {attack}.", "{D} shoots upward cleanly over {A}'s attack."),
    ("{D} weaves through the current past {attack}.", "{D} weaves through the current past {A}'s attack."),
    ("{D} ghosts sideways through the water past {attack}.", "{D} ghosts sideways past {A}'s attack."),
)

# Locomotion-specific mob dodge pools so winged/scuttle/ooze creatures never hop.
WINGED_MOB_DODGE_LINES = (
    ("{D} flutters aside past {attack}.", "{D} flutters aside past {A}'s attack."),
    ("{D} swoops clear of {attack}.", "{D} swoops clear of {A}'s attack."),
    ("{D} banks sharply away from {attack}.", "{D} banks sharply away from {A}'s attack."),
    ("{D} veers aloft past {attack}.", "{D} veers aloft past {A}'s attack."),
    ("{D} darts overhead, dodging {attack}.", "{D} darts overhead, dodging {A}'s attack."),
    ("{D} dips cleanly under {attack}.", "{D} dips cleanly under {A}'s attack."),
    ("{D} zigzags through the air past {attack}.", "{D} zigzags past {A}'s attack."),
    ("{D} beats its wings and clears {attack}.", "{D} beats its wings and clears {A}'s attack."),
)

SCUTTLE_MOB_DODGE_LINES = (
    ("{D} scuttles sideways past {attack}.", "{D} scuttles sideways past {A}'s attack."),
    ("{D} skitters clear of {attack}.", "{D} skitters clear of {A}'s attack."),
    ("{D} scrambles under {attack}.", "{D} scrambles under {A}'s attack."),
    ("{D} sidles rapidly away from {attack}.", "{D} sidles rapidly away from {A}'s attack."),
)

OOZE_MOB_DODGE_LINES = (
    ("{D} oozes flat beneath {attack}.", "{D} oozes flat beneath {A}'s attack."),
    ("{D} squelches aside past {attack}.", "{D} squelches aside past {A}'s attack."),
    ("{D} wobbles cleanly out of {attack}'s path.", "{D} wobbles out of {A}'s path."),
    ("{D} quivers sideways past {attack}.", "{D} quivers sideways past {A}'s attack."),
)

# 24-line low-level mob swarm friendly-fire pool (single-row).
SWARM_FRIENDLY_FIRE_LINES = (
    "{A} lunges at you and accidentally clips {B} instead!",
    "{A} swings wildly at you and smacks {B} right in the face!",
    "{A} trips over {B} and nails {B} in the confusion!",
    "{A} crowds in too close and whacks {B} instead of you!",
    "{A} misses you completely and slams straight into {B}!",
    "{A} tries to flank you and collides hard with {B}!",
    "{A} overreaches at you and catches {B} across the flank!",
    "{A} stumbles in the scrum and hits {B} by mistake!",
    "{A} elbows {B} out of the way and wounds {B} in the process!",
    "{A} swings blindly in the crowd and clobbers {B}!",
    "{A} aims for your shins and tags {B} instead!",
    "{A} rushes in clumsily and knocks into {B}!",
    "{A} gets tangled with {B} and lands a blow on {B}!",
    "{A} whiffs past your ribs and connects squarely with {B}!",
    "{A} dives at you and accidentally mauls {B}!",
    "{A} loses track of you in the pileup and strikes {B}!",
    "{A} slips on its own feet and crashes into {B}!",
    "{A} throws a desperate strike that lands right on {B}!",
    "{A} tries to cut you off and clips {B} hard!",
    "{A} gets in {B}'s way and ends up bruising {B}!",
    "{A} flails wildly in the swarm and tags {B}!",
    "{A} lunges past your shoulder and hits {B} instead!",
    "{A} misjudges the spacing and wallops {B}!",
    "{A} blunders through the pack and strikes {B} by accident!",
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
    'Ow!',
    'Not cool.',
    'Cheap shot!',
    'Dirty move.',
    'Low blow!',
    'Hey, that breaks bro code.',
    'Bro code, violated.',
    'Not cool, bro. Not cool.',
    'Somewhere, every bro just winced.',
    'That is a bro code violation.',
    'The bro council will hear of this.',
    'You will answer to the bro tribunal.',
    'Even the referee looks away.',
    'Dude. Not the jewels.',
    'Below the belt. Literally.',
    'Its eyes water. Yours should too.',
    'A bro does not do that to a bro.',
    'Rude.',
    'Unsportsmanlike. Effective, but unsportsmanlike.',
    'Every guild frowns on that one.',
    'Its voice goes up an octave.',
    'Bro code, article one. You just broke it.',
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
    "shin-kick", "knee", "groin kick", "groin punch", "calf kick", "inside leg kick",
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
            low = raw.lower()
            for art in _ARTICLES:
                if low.startswith(art):
                    raw = raw[len(art):].strip()
                    break
            words = raw.split()
            return words[0] if words else "foe"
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


def format_attack_opener(target, rng=None, force_quip=False, player=None):
    """Return the player's attack-start line, with snarky quip for tiny or low-level critters."""
    rng = rng or random
    name = short_attack_name(target)
    roach = is_stompable_roach(target)
    overleveled = False
    if player is not None and target is not None:
        try:
            plvl = int(getattr(player.db, "level", 1) or 1)
            tlvl = int(getattr(target.db, "level", 1) or 1)
            if plvl - tlvl >= 3:
                overleveled = True
        except Exception:
            pass
    if (is_tiny_critter(target) or overleveled) and (force_quip or rng.random() < 0.80):
        quip = rng.choice(TINY_CRITTER_OPENERS)
        if roach:
            return "You try to stomp on %s! %s" % (name, quip)
        return "You attack %s! %s" % (name, quip)
    if roach:
        return "You try to stomp on %s!" % name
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
    from world.guild_weapons import is_family

    if is_family(wielded, "knuckles"):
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
    if target is not None and is_stompable_roach(target):
        return "stomp on"
    cat = category or weapon_category(char)
    tier = damage_tier(amount)
    pool = list(PLAYER_VERBS.get(cat, PLAYER_VERBS["unarmed"]).get(tier, PLAYER_VERBS["unarmed"][1]))
    if target is not None:
        try:
            from world import anatomy
            if anatomy.is_amorphous(target):
                pool = [v for v in pool if v not in ("groin kick", "groin punch")]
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



NOUN_PHRASE_STRIKES = frozenset({
    "roundhouse kick", "superman punch", "flying knee", "spinning backfist",
    "spinning heel kick", "axe kick", "tornado kick", "overhand right",
    "liver shot", "jumping front kick", "sucker punch", "shin-kick",
    "haymaker", "spinning elbow", "crescent kick", "wheel kick",
    "knee strike", "throat chop", "groin kick", "groin punch", "low kick", "calf kick",
    "palm strike", "snap kick", "body jab", "inside leg kick", "knuckle tap",
    "shin tap", "open-hand slap", "chin check", "wrist snap", "quick jab",
    "toe poke", "heel tap", "rib jab", "shoulder tap", "nose flick",
    "front kick", "side kick", "backfist", "body shot", "shoulder check",
    "lead hook", "push kick", "lead elbow", "ridge hand", "hammerfist",
    "thigh kick", "chest kick", "short uppercut", "forearm smash",
    "hook punch", "palm heel", "bitch slap",
    "meteor kick", "spinning axe kick", "dragon uppercut", "shattering palm",
    "cross", "uppercut", "hook",
})


def _indefinite(noun):
    n = str(noun or "").strip().lower()
    return "an" if n and n[0] in "aeiou" else "a"


def _format_noun_phrase_strike(attacker_name, noun, defender_name, part_str="", rng=None):
    rng = rng or random
    art = _indefinite(noun)
    is_you = str(attacker_name).strip().lower() == "you"
    templates = (
        ("land", "lands", "on"),
        ("drive", "drives", "into"),
        ("deliver", "delivers", "to"),
    )
    choices = list(templates)
    if str(noun).strip().lower().startswith("snap"):
        choices = [t for t in choices if t[0] != "snap"]
    v_you, v_3p, prep = rng.choice(choices)
    lead = v_you if is_you else v_3p
    if part_str:
        return "%s %s %s %s %s %s %s." % (
            attacker_name, lead, art, noun, prep, possessive(defender_name), part_str
        )
    return "%s %s %s %s %s %s." % (attacker_name, lead, art, noun, prep, defender_name)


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

    if vlow in ("groin kick", "groin punch"):
        reaction = rng.choice(GROIN_KICK_REACTIONS)
        base = _format_noun_phrase_strike(attacker_name, verb, defender_name, "", rng=rng)
        return "%s %s" % (base, reaction)

    if vlow in WHOLE_BODY_VERBS:
        if vlow in NOUN_PHRASE_STRIKES:
            return _format_noun_phrase_strike(attacker_name, verb, defender_name, "", rng=rng)
        return "%s %s %s." % (attacker_name, verb, defender_name)

    if target is not None:
        try:
            from world import anatomy
            if anatomy.is_amorphous(target):
                if part_str:
                    return anatomy.format_amorphous_hit(
                        attacker_name, verb, defender_name, rng=rng, short=short
                    )
                if vlow in NOUN_PHRASE_STRIKES:
                    return _format_noun_phrase_strike(attacker_name, verb, defender_name, "", rng=rng)
                return "%s %s %s." % (attacker_name, verb, defender_name)
        except Exception:
            pass

    if vlow in NOUN_PHRASE_STRIKES:
        use_part = "" if (not part_str or vlow in BODY_PART_LOCKED_VERBS or vlow in SELF_LOCATED_VERBS) else part_str
        return _format_noun_phrase_strike(attacker_name, verb, defender_name, use_part, rng=rng)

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
    if is_stompable_roach(target):
        return format_roach_stomp(target, miss=True, rng=rng), "%s stomps at the cockroach and misses." % attacker_name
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


def _is_underwater_context(*objs, underwater=False):
    if underwater:
        return True
    for obj in objs:
        if obj is None:
            continue
        loc = getattr(obj, "location", None)
        db = getattr(loc, "db", None) if loc is not None else None
        if db is not None and bool(getattr(db, "underwater", False)):
            return True
    return False


def format_affectionate_graze(target, rng=None):
    """Return a deadpan 1-2 damage affectionate graze line ('You pet octopus. Be serious.')."""
    rng = rng or random
    short = short_combat_name(target)
    if short[:1].islower() and not short.lower().startswith(("the ", "a ", "an ")):
        short = "the " + short
    return rng.choice(AFFECTIONATE_GRAZE_LINES).format(D=short)


def format_swarm_friendly_fire(attacker_mob, victim_mob, dmg=None, rng=None):
    """Return a single-row deadpan friendly-fire line when a low-level mob hits another mob."""
    rng = rng or random
    a_name = short_combat_name(attacker_mob).capitalize()
    b_name = short_combat_name(victim_mob)
    line = rng.choice(SWARM_FRIENDLY_FIRE_LINES).format(A=a_name, B=b_name)
    if dmg is not None:
        return "%s (%d)" % (line, int(dmg))
    return line


def format_player_dodge(attacker, defender_name="You", rng=None, defender=None, underwater=False):
    """Return single-row (player_line, room_line) naming the incoming enemy attack."""
    rng = rng or random
    attack = incoming_attack_noun(attacker, rng=rng)
    if _is_underwater_context(attacker, defender, underwater=underwater):
        p_tmpl, r_tmpl = rng.choice(UNDERWATER_PLAYER_DODGE_LINES)
    else:
        p_tmpl, r_tmpl = rng.choice(PLAYER_DODGE_LINES)
    return p_tmpl.format(attack=attack, D="You"), r_tmpl.format(attack=attack, D=defender_name)


def format_mob_dodge(target, attacker=None, attacker_name="you", rng=None, underwater=False):
    """Return single-row (player_line, room_line) when a mob dodges the player's attack."""
    rng = rng or random
    if is_stompable_roach(target):
        return format_roach_stomp(target, miss=True, rng=rng), "%s stomps at the cockroach and misses." % attacker_name
    short_cap = short_combat_name(target).capitalize()
    attack = incoming_attack_noun(attacker, rng=rng)
    if _is_underwater_context(target, attacker, underwater=underwater):
        pool = UNDERWATER_MOB_DODGE_LINES
    else:
        style = "walk"
        try:
            from world import anatomy
            style = anatomy.locomotion_style(target)
        except Exception:
            pass
        if style == "winged":
            pool = WINGED_MOB_DODGE_LINES
        elif style == "aquatic":
            pool = UNDERWATER_MOB_DODGE_LINES
        elif style == "scuttle":
            pool = SCUTTLE_MOB_DODGE_LINES
        elif style == "ooze":
            pool = OOZE_MOB_DODGE_LINES
        elif style == "hop":
            pool = MOB_DODGE_LINES
        else:
            pool = tuple(pair for pair in MOB_DODGE_LINES if "hop" not in pair[0].lower())
    p_tmpl, r_tmpl = rng.choice(pool)
    return p_tmpl.format(D=short_cap, attack=attack, A="you"), r_tmpl.format(D=short_cap, attack=attack, A=attacker_name)


def format_player_parry(attacker, defender_name="You", rng=None):
    """Return single-row (player_line, room_line) for a trained parry naming the attack."""
    rng = rng or random
    attack = incoming_attack_noun(attacker, rng=rng)
    p_tmpl, r_tmpl = rng.choice(PLAYER_PARRY_LINES)
    return p_tmpl.format(attack=attack, D="You"), r_tmpl.format(attack=attack, D=defender_name)


# Non-sapient creatures (toads, rats, bugs, beasts) may emote (rolls eyes, shrugs, LOLs)
# but never speak sentences or mouth words.
ANIMAL_LOW_DAMAGE_REACTIONS = (
    "{N} LOLs.",
    "{N} rolls its eyes.",
    "{N} shrugs.",
    "{N} yawns.",
    "{N} snorts with contempt.",
    "{N} looks at you with pity.",
    "{N} smirks.",
    "{N} blinks slowly, unimpressed.",
    "{N} rolls on the floor laughing.",
    "{N} winks at you.",
    "{N} sighs, disappointed in you.",
)

LOW_DAMAGE_REACTIONS = ANIMAL_LOW_DAMAGE_REACTIONS + (
    "{N} sniggers at you.",
    "{N} laughs out loud.",
    "{N} giggles. Actually giggles.",
    "{N} pats you on the head.",
    "{N} checks if that was a hit.",
    "{N} slow claps.",
    "{N} pretends to be hurt. Badly.",
    "{N} wheezes with laughter.",
    "{N} looks around for the real attack.",
    "{N} mouths 'that's it?'",
    "{N} cackles.",
    "{N} chuckles politely.",
    "{N} files a noise complaint.",
)


def _is_sapient_name(name, target=None):
    if target is not None and hasattr(target, "db"):
        val = getattr(target.db, "sentient", None)
        if val is not None:
            return bool(val)
    low = str(name or "").lower()
    if any(w in low for w in TINY_CRITTER_WORDS):
        return False
    beast_words = ("wolf", "bear", "boar", "hound", "dog", "deer", "stag", "slime",
                   "ooze", "jelly", "crocodile", "gator", "shark", "beast", "lizard")
    if any(w in low for w in beast_words):
        return False
    return True


def low_damage_reaction(name, rng=None, target=None):
    """Opponent reaction line for a 1-2 damage hit (sapience-aware)."""
    rng = rng or random
    if re.search(r"\b(?:cock)?roach(?:es)?\b", str(name or "").lower()):
        return rng.choice(ROACH_STOMP_LOW)
    n = str(name or "Your opponent").strip()
    if n[:1].islower() and not n.lower().startswith(("the ", "a ", "an ")):
        n = "the " + n
    n = n[:1].upper() + n[1:]
    pool = LOW_DAMAGE_REACTIONS if _is_sapient_name(name, target=target) else ANIMAL_LOW_DAMAGE_REACTIONS
    return rng.choice(pool).format(N=n)


# Every player attack on a cockroach is a stomp.
ROACH_STOMP_MISS = (
    'You stomp. The cockroach sidesteps.\nThe floor takes full damage.',
    'Your boot meets empty floor.\nThe roach watches from a safe spot.',
    'You bring your heel down hard.\nThe cockroach has already left.',
    'You stomp at the cockroach.\nIt slips between your feet.',
    'A mighty stomp. A missed roach.\nYour timing could use some work.',
    'You stamp down. The roach darts off.\nThe floor files no complaint.',
    'You try to stomp the cockroach.\nIt runs across your other boot.',
    'Your boot lands with a mighty thud.\nThe roach is elsewhere entirely.',
)

ROACH_STOMP_LOW = (
    'You stomp on the cockroach.\nIt springs back up, unbothered.',
    'Your boot comes down. The roach\npops back out, a little flatter\nand a lot angrier.',
    'You stomp the roach.\nIt pops up and dusts itself off.',
    'Your heel clips the cockroach.\nIt bounces back like nothing happened.',
    'You stomp. The roach flattens,\nthen reinflates out of spite.',
    'You press down on the cockroach.\nIt springs back up and glares.',
    'You stomp the cockroach lightly.\nIt stands up, mildly inconvenienced.',
    'Your sole descends on the roach.\nIt peels itself off and resumes duty.',
    'You stomp on the cockroach.\nIt springs up. Another life spent.',
    'Your boot pins the roach briefly.\nIt pops back out, antennae twitching.',
    'You stomp the cockroach.\nIt wobbles, then stands up straighter.',
    'You bring a heel down on the roach.\nIt rebounds with insulting energy.',
    'You stomp the cockroach.\nIt pops back up, now slightly oval.',
    'Your boot squishes the roach a bit.\nIt springs back up for another round.',
    'You stamp on the cockroach.\nIt springs right back. Unbelievable.',
    'You stomp the roach underfoot.\nIt climbs out and stretches its legs.',
)

ROACH_STOMP_HEAVY = (
    'You stomp hard on the cockroach.\nIt gets back up, noticeably flatter.',
    'A devastating stomp hits the roach.\nIt pops back up anyway.',
    'You stomp the roach with passion.\nIt stands up and pretends not to care.',
)

ROACH_STOMP_KILL = (
    'You give the roach one final stomp.\nThis time, it stays flat.',
    'Your boot comes down. Crunch.\nThe cockroach is now floor decoration.',
    'You stomp the roach into oblivion.\nCheck your sole when you get inside.',
    'One last stomp. The cockroach\nretires, permanently and horizontally.',
    'You flatten the cockroach for good.\nYour boot accepts no applause.',
    'A perfect stomp ends the roach.\nThe floor is only slightly worse off.',
)


def is_stompable_roach(target):
    """True for cockroaches, which players can only attack by stomping."""
    if target is None:
        return False
    db = getattr(target, "db", None)
    try:
        if db is not None and getattr(db, "stomp_only", False):
            return True
        if db is not None and (getattr(db, "is_boss", False) or getattr(db, "is_reanimated", False)):
            return False
        if db is not None and not getattr(db, "is_monster", False):
            return False
        text = " ".join(str(x or "") for x in (
            getattr(target, "key", ""),
            getattr(db, "short_name", "") if db is not None else "",
        )).lower()
    except Exception:
        return False
    return bool(re.search(r"\b(?:cock)?roach(?:es)?\b", text))


def format_roach_stomp(target, amount=0, miss=False, rng=None):
    """Describe a player attack on a cockroach as a stomp."""
    rng = rng or random
    if miss:
        return rng.choice(ROACH_STOMP_MISS)
    if int(getattr(target.db, "hp", 0) or 0) <= 0:
        return rng.choice(ROACH_STOMP_KILL)
    if int(amount or 0) <= 2:
        return rng.choice(ROACH_STOMP_LOW)
    return rng.choice(ROACH_STOMP_HEAVY)


def format_roach_stomp_hit(target, amount, display=None):
    """Stomp text preceded by an optional plain damage count."""
    text = format_roach_stomp(target, amount)
    if display is not None and display.get("number", True):
        from world.combat_display import damage_tier
        tier = damage_tier(amount)
        return "[%s%d]\n%s" % (" " if tier < 10 else "", tier, text)
    return text

