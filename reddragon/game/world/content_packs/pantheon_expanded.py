"""
HOLM Pantheon Expanded: isolated content pack (gods, altar rituals, Divine Descent, multi-god intrigue).

This module is pure content plus small lookup helpers. It imports nothing from
Evennia and changes no live behaviour. It is NOT wired into pantheon.py or
default_cmdsets.py yet; wiring is a later, separate step.

Deity keys mirror world.pantheon.DEITIES exactly:
    solarius, vaelora, khorvath (Major Gods)
    nyxara, pippin, vexis (Small Gods)

Style: Discworld meets Malazan. Belief is power, gods are petty and grand at
once, and every miracle has a price. No em dashes or en dashes anywhere.
Measurements are metric.
"""

DEITY_KEYS = ["solarius", "vaelora", "khorvath", "nyxara", "pippin", "vexis"]
MAJOR_GODS = ["solarius", "vaelora", "khorvath"]
SMALL_GODS = ["nyxara", "pippin", "vexis"]

# Rival links copied from world.pantheon.DEITIES (not always symmetric).
RIVALS = {
    "solarius": "vexis",
    "vaelora": "khorvath",
    "khorvath": "vaelora",
    "nyxara": "solarius",
    "pippin": "khorvath",
    "vexis": "solarius",
}

SHORT_NAMES = {
    "solarius": "Solarius",
    "vaelora": "Vaelora",
    "khorvath": "Khorvath",
    "nyxara": "Nyxara",
    "pippin": "Pippin",
    "vexis": "Vexis",
}

MORTAL_WINDOW_SECONDS = 45


# ---------------------------------------------------------------------------
# 1. Deep Deity Profiles and Altar Rituals
# ---------------------------------------------------------------------------

DEITY_PROFILES = {
    "solarius": {
        "slug": "solarius",
        "name": "Solarius, the Golden Scales",
        "tier": "major",
        "temperament": (
            "Patient as a magistrate and twice as hard to bribe. Solarius keeps a ledger "
            "of every oath ever sworn in Valenholm, and the clergy swear the ledger writes "
            "itself. He is slow to anger, slower to forgive, and never, ever late."
        ),
        "holy_symbol": "A pair of brass scales balanced on the tip of a sun-forged glaive.",
        "sacred_hour": "Sunrise, when the first light crosses the cathedral rose window.",
        "cathedral": {
            "name": "The Nave of the Golden Scales, Cathedral of Valenholm",
            "desc": (
                "White marble columns rise twelve metres to a vault painted the colour of "
                "early morning. At the altar stands a brass balance taller than a man, its "
                "pans worn smooth by ten thousand sworn hands. Sunlight falls through the "
                "rose window in a straight gold bar, and the priests say that anyone who "
                "steps into that bar while lying aloud will feel the floor tilt beneath "
                "them. Nobody has tested this twice."
            ),
        },
        "shrine": {
            "name": "Wayside Scales of the Harbour Gate",
            "desc": (
                "A knee-high stone pillar beside the harbour gate holds a small brass "
                "balance under a copper hood gone green with salt. Merchants touch it "
                "before signing contracts, sailors before promising to come home. A clay "
                "bowl at its foot collects coppers, and a painted sign reads: WEIGH YOUR "
                "WORD BEFORE YOU GIVE IT."
            ),
        },
        "prayers": [
            "Solarius, keeper of the dawn and the sworn word, weigh my deeds and find them true.",
            "Let the light fall straight on me, Golden Scales, and let my shield not fail the weak.",
            "I stand in daylight and hold my word. Witness me, Solarius, and hold yours.",
        ],
        "offerings": [
            {"item": "a beeswax candle poured at dawn", "meaning": "Light freely given, as an oath freely kept."},
            {"item": "a written promise, signed and sealed", "meaning": "The clergy burn it at sunrise; a kept promise feeds the god, a broken one smokes."},
            {"item": "a polished brass weight of one hundred grams", "meaning": "Fair measure in trade, the merchant's tithe."},
        ],
        "altar_ritual": {
            "name": "The Weighing of the Word",
            "steps": [
                "Stand inside the gold bar of the rose window at sunrise.",
                "Place your right hand on the left pan of the brass balance and speak one true oath aloud.",
                "Lay your offering on the right pan and wait until the beam settles level.",
                "Bow once to the scales, never twice, for twice suggests you doubt the verdict.",
            ],
            "success_line": (
                "The brass beam settles level with a soft chime. Somewhere very far above, "
                "Solarius makes a small, satisfied mark in his ledger."
            ),
        },
        "miracle_save": (
            "The killing stroke falls, and a brass scale pan swings out of empty air to "
            "catch it with a clang like a cathedral bell. Golden light floods your veins "
            "and sets you back on your feet at 1 HP. A calm voice says, 'Your account is "
            "not yet balanced.' Then the scales are gone."
        ),
        "apostasy_wrath": {
            "brand": "Oathbreaker's Shadow",
            "curse": (
                "Your own shadow turns its back on you. In daylight it points the wrong "
                "way, and every honest merchant in Valenholm notices. Sworn contracts with "
                "you are void, guards watch you twice as closely, and Miracle Saves from "
                "Solarius are refused until you atone."
            ),
            "prose": (
                "The brass scales tip with a shriek of metal. Your shadow peels off the "
                "floor, turns its face away, and settles back down facing the wrong "
                "direction. From now on, the sun itself seems to look past you."
            ),
        },
        "atone_quest": {
            "title": "The Unpaid Debt",
            "giver": "High Arbiter Maelis, keeper of the Golden Scales",
            "steps": [
                "Find the person you wronged by breaking your word, or the nearest wronged party the Arbiter names.",
                "Repay the debt in full, in silver or in service, witnessed by two citizens of Valenholm.",
                "Carry a sealed confession up the cathedral steps at dawn without speaking to anyone.",
                "Lay the confession on the left pan of the brass balance and wait for the beam to settle.",
            ],
            "completion_line": (
                "The beam settles level. Your shadow swings back around to face the sun, "
                "and High Arbiter Maelis nods once, which from her is a parade."
            ),
        },
    },
    "vaelora": {
        "slug": "vaelora",
        "name": "Vaelora, Mother of the Hearth",
        "tier": "major",
        "temperament": (
            "Warm, practical, and quietly terrifying when someone hurts a child or a "
            "beggar. Vaelora remembers every kindness done in her name and every cruelty "
            "done within smelling distance of fresh bread. Her clergy feed half of Valenholm "
            "and know all of its secrets."
        ),
        "holy_symbol": "A clay bread oven with a small flame burning in its mouth.",
        "sacred_hour": "Evening, when the soup kettles are lifted off the fire.",
        "cathedral": {
            "name": "The Hearth Chapel, east transept of the Cathedral of Valenholm",
            "desc": (
                "The east transept is warmer than the rest of the cathedral and smells of "
                "cinnamon, tallow, and clean linen. A great clay oven glows behind the "
                "altar, and its fire has not gone out in living memory. Benches along the "
                "walls hold the sick, the cold, and the hungry, and nobody is asked their "
                "name or their faith before being handed a bowl."
            ),
        },
        "shrine": {
            "name": "The Beggar's Oven, Lantern Lane",
            "desc": (
                "A waist-high brick oven stands at the corner of Lantern Lane, its iron "
                "door always warm. Each morning the Hearth Sisters leave loaves inside for "
                "anyone who needs one. A chalk drawing of a smiling flame decorates the "
                "bricks, redrawn by children whenever rain washes it away."
            ),
        },
        "prayers": [
            "Vaelora, Mother of the Hearth, keep the fire lit and the door unbarred.",
            "Warm what is cold in me, mend what is broken, and let me shelter one more stray.",
            "For bread shared and wounds bound, I thank you, Hearth Mother.",
        ],
        "offerings": [
            {"item": "a fresh loaf of bread", "meaning": "Given to the oven, then given again to the hungry by the Sisters."},
            {"item": "a roll of clean bandages", "meaning": "Mercy made ready in advance."},
            {"item": "a bundle of dry firewood", "meaning": "Keeps the sacred fire and the soup kettles burning."},
        ],
        "altar_ritual": {
            "name": "The Breaking of Bread",
            "steps": [
                "Wash your hands in the basin by the chapel door.",
                "Break a loaf in two before the clay oven.",
                "Eat one half yourself and give the other half to someone who has less than you.",
                "Sit a while by the fire, and leave when the warmth has reached your hands.",
            ],
            "success_line": (
                "The oven fire flares gently, the colour of honey. The ache in your bones "
                "eases, and for a moment the whole chapel smells like your childhood kitchen."
            ),
        },
        "miracle_save": (
            "The blow lands, and the world goes dark and smells of woodsmoke. Then warm "
            "hands press against your chest, and the taste of fresh hearth-bread fills "
            "your mouth. Your wounds close like dough rising. You wake on your knees at "
            "the brink of death, breathing, and someone unseen tucks a blanket around "
            "your shoulders before the warmth fades."
        ),
        "apostasy_wrath": {
            "brand": "Cold Hearth",
            "curse": (
                "No fire warms you. Campfires, hearths, and inn stoves give you light but "
                "no heat, and healing from food and rest is halved. Innkeepers find their "
                "soup goes cold when you sit down, and they do not hide their displeasure."
            ),
            "prose": (
                "The oven fire shrinks to a blue spark and goes out, the first time in "
                "living memory. Cold settles into your marrow like wet sand. Behind you, "
                "a Hearth Sister quietly begins to weep and relight the flame."
            ),
        },
        "atone_quest": {
            "title": "Three Bowls of Soup",
            "giver": "Sister Ondrel, eldest of the Hearth Sisters",
            "steps": [
                "Serve three full evenings in the cathedral soup kitchen without complaint.",
                "Give your own cloak to someone sleeping rough in Lantern Lane.",
                "Carry a live coal from the Beggar's Oven back to the Hearth Chapel in a clay pot, keeping it lit the whole way.",
                "Return the coal to the sacred oven and share bread with Sister Ondrel.",
            ],
            "completion_line": (
                "The coal catches, and the oven fire roars up gold and orange. Warmth "
                "floods back into your bones, and Sister Ondrel presses a hot loaf into "
                "your hands as if nothing had ever happened."
            ),
        },
    },
    "khorvath": {
        "slug": "khorvath",
        "name": "Khorvath, Lord of the Iron Anvil",
        "tier": "major",
        "temperament": (
            "Loud, blunt, and loyal to anyone who stands their ground. Khorvath respects "
            "courage more than victory and good iron more than gold. He despises cowards, "
            "adores a fair fight, and has never once whispered."
        ),
        "holy_symbol": "A black iron anvil crossed by a smith's hammer.",
        "sacred_hour": "Noon, when the forges burn hottest.",
        "cathedral": {
            "name": "The Forge of Vows, undercroft of the Cathedral of Valenholm",
            "desc": (
                "Beneath the cathedral, a vaulted forge hall rings with hammers day and "
                "night. The altar is a single anvil of black iron, two metres long, set on "
                "a block of basalt. Soldiers lay their blades on it before battle, and "
                "smiths lay their first finished work on it to be blessed. The air is hot, "
                "smoky, and smells of coal and honest sweat."
            ),
        },
        "shrine": {
            "name": "The Soldiers' Anvil, Barracks Yard",
            "desc": (
                "A squat iron anvil stands in the barracks yard, dented by generations of "
                "nervous fists. Recruits strike it once before their first posting and "
                "veterans strike it once for every comrade lost. The dents have a rhythm "
                "to them, and old soldiers say it sounds like marching."
            ),
        },
        "prayers": [
            "Khorvath of the Iron Anvil, steady my arm and harden my nerve.",
            "Let me strike first, stand firm, and never shame good steel.",
            "Forge me true, Iron Lord, and let me break before I bend.",
        ],
        "offerings": [
            {"item": "a bar of good iron", "meaning": "The smith's tithe, melted down for temple blades."},
            {"item": "a weapon broken in honest battle", "meaning": "Proof of courage; reforged for a recruit who needs it."},
            {"item": "a sack of coal", "meaning": "Feeds the forge fire that never sleeps."},
        ],
        "altar_ritual": {
            "name": "The Striking of the Anvil",
            "steps": [
                "Lay your weapon or your bare fist on the black iron anvil.",
                "Strike the anvil three times with a hammer, once for courage, once for iron, once for the fallen.",
                "Speak the name of a foe you faced and did not flee.",
                "Leave a bar of iron or a broken blade beside the basalt block.",
            ],
            "success_line": (
                "The third strike rings out far louder than it should, echoing up through "
                "the cathedral floor. Your grip feels surer, and the forge fire leaps as "
                "if cheering."
            ),
        },
        "miracle_save": (
            "You fall, and the ground rings like struck iron. A voice like a hammer on an "
            "anvil bellows, 'GET UP, SOLDIER!' Heat floods your limbs, your grip closes "
            "on your weapon again, and you rise at 1 HP with the taste of smoke and blood "
            "in your mouth and absolutely no intention of staying down."
        ),
        "apostasy_wrath": {
            "brand": "Craven Iron",
            "curse": (
                "Your weapons feel heavy and unwilling. Melee damage drops, and every "
                "critical hit you land rings dull instead of true. Smiths refuse to repair "
                "your gear, and soldiers spit when you pass the barracks yard."
            ),
            "prose": (
                "The forge fire gutters and turns sullen red. Your blade grows cold and "
                "heavy in your hand, as if the iron itself has decided you are not worth "
                "the trouble. Somewhere below, a hammer stops mid-swing."
            ),
        },
        "atone_quest": {
            "title": "Reforge the Broken Blade",
            "giver": "Forge-Priest Durnak, master of the Forge of Vows",
            "steps": [
                "Recover a blade broken in battle from the battlefield where it fell.",
                "Work the bellows of the Forge of Vows for one full hour without rest.",
                "Reforge the blade yourself under Forge-Priest Durnak's eye.",
                "Give the reforged blade to a recruit who cannot afford one, and strike the Soldiers' Anvil once.",
            ],
            "completion_line": (
                "The reforged blade rings clear when the recruit tests it. Your own weapon "
                "grows light and eager again, and Durnak grunts, 'Good iron. Better soldier.'"
            ),
        },
    },
    "nyxara": {
        "slug": "nyxara",
        "name": "Nyxara, the Moth of Forgotten Names",
        "tier": "small",
        "temperament": (
            "Nervous, clever, and desperately lonely. Nyxara collects names that nobody "
            "else remembers and trades them like coins. She loves her few faithful with "
            "a frightening intensity, and her miracles are generous, wild, and never "
            "quite safe."
        ),
        "holy_symbol": "A pale moth with blank wings, resting on a closed eye.",
        "sacred_hour": "Dusk, when names are easiest to forget.",
        "cathedral": {
            "name": "The Cracked Alcove, behind the third pillar of the Cathedral of Valenholm",
            "desc": (
                "Behind the third pillar of the nave, a narrow alcove holds a shelf of "
                "cracked stone and three candles that never burn at the same height. The "
                "walls are covered in tiny scratched names, most worn away to ghosts of "
                "letters. Pale moths gather here at dusk, and the cathedral priests pretend "
                "not to notice the alcove at all."
            ),
        },
        "shrine": {
            "name": "The Nameless Grave, old cemetery wall",
            "desc": (
                "A single unmarked headstone leans against the old cemetery wall, its face "
                "smooth and blank. Visitors leave folded slips of paper in the cracks, each "
                "bearing a name they do not want forgotten. At dusk, moths settle on the "
                "stone and their wings flutter as if reading."
            ),
        },
        "prayers": [
            "Nyxara, keeper of forgotten names, remember me when all others forget.",
            "Moth of dusk, lend me your silence and your sudden sting.",
            "I speak the names nobody remembers. Hear me, Nyxara, and remember.",
        ],
        "offerings": [
            {"item": "a slip of paper bearing a forgotten name", "meaning": "The most precious gift to a god of lost memory."},
            {"item": "a grey moth wing, found and never plucked", "meaning": "Left whole, it is a sign of respect."},
            {"item": "a stub of candle burned at dusk", "meaning": "Light for the hour when she is strongest."},
        ],
        "altar_ritual": {
            "name": "The Whispering of Names",
            "steps": [
                "Come to the Cracked Alcove at dusk, alone.",
                "Light one of the three candles, whichever burns lowest.",
                "Whisper three forgotten names into the crack in the stone.",
                "Leave a folded slip of paper in the crack and walk away without looking back.",
            ],
            "success_line": (
                "The candle flame bends toward you as if listening. Pale moths rise from "
                "the crack and circle your head once, and a thin voice sighs your own name "
                "with obvious relief."
            ),
        },
        "miracle_save": (
            "Death reaches for you, and a cloud of pale moths bursts from your shadow and "
            "swarms the killing blow, smothering it in soft wings. Frost races across your "
            "hands and your breath turns white. You gasp back to life at 1 HP while a "
            "desperate voice hisses, 'I remember you. I remember you. Do not make me "
            "forget you.'"
        ),
        "apostasy_wrath": {
            "brand": "Forgotten Face",
            "curse": (
                "People struggle to remember you. Shopkeepers forget your orders, guards "
                "forget your name, and friends greet you a heartbeat too late. Reputation "
                "gains are halved, and Nyxara's desperate saves are refused until you atone."
            ),
            "prose": (
                "The three candles go out together. The scratched names on the alcove wall "
                "blur, and one of them, you realise with a chill, was yours. From now on, "
                "eyes slide off you like rain off glass."
            ),
        },
        "atone_quest": {
            "title": "The Names in the Wall",
            "giver": "Old Sella, the last candle-keeper of the Cracked Alcove",
            "steps": [
                "Visit the Nameless Grave and collect five folded slips left by mourners.",
                "Learn the story behind each forgotten name from someone who still remembers it.",
                "Scratch each name back into the alcove wall at dusk, clearly and carefully.",
                "Light all three candles and whisper your own name into the crack.",
            ],
            "completion_line": (
                "The three candles flare up to the same height. Your name reappears on the "
                "wall in fresh, pale scratches, and Old Sella smiles as if she has been "
                "waiting a very long time to see it."
            ),
        },
    },
    "pippin": {
        "slug": "pippin",
        "name": "Pippin, Patron of Cracked Cobbles and Stray Coins",
        "tier": "small",
        "temperament": (
            "Cheerful, shameless, and lucky in ways that make statisticians cry. Pippin "
            "loves guttersnipes, gamblers, and anyone who laughs when things go wrong. "
            "His miracles are absurd and brilliant, and they sometimes cost you your purse."
        ),
        "holy_symbol": "A bent bronze coin resting in a crack between two cobbles.",
        "sacred_hour": "Midnight, when lost coins are easiest to find.",
        "cathedral": {
            "name": "The Crate Altar, behind the cathedral steps of Valenholm",
            "desc": (
                "Behind the grand cathedral steps, an overturned wooden crate serves as an "
                "altar to a god the priests would rather not discuss. The crate is covered "
                "in scratched jokes, lucky charms, and dribbles of candle wax. A chipped "
                "bowl holds stray coins, buttons, and one very old fish hook. Somehow, the "
                "bowl is never empty and never full."
            ),
        },
        "shrine": {
            "name": "The Lucky Crack, Market Square",
            "desc": (
                "One cobblestone in Market Square has a crack shaped a little like a grin. "
                "Locals drop a copper into it before a gamble, a journey, or a difficult "
                "conversation. Street children guard it fiercely and will tell you, for a "
                "small fee, which way the crack pointed this morning."
            ),
        },
        "prayers": [
            "Pippin of the cracked cobbles, trip me into luck and out of trouble.",
            "Keep a coin in my pocket and a laugh in my throat, little god.",
            "If the roof leaks, let it leak on someone richer. Thanks, Pippin.",
        ],
        "offerings": [
            {"item": "a stray coin found in the gutter", "meaning": "Luck passed along, never hoarded."},
            {"item": "a shiny button", "meaning": "Pippin is not proud and loves buttons."},
            {"item": "a stale crust of bread", "meaning": "Shared with the street children who keep his shrine."},
        ],
        "altar_ritual": {
            "name": "The Toss and the Laugh",
            "steps": [
                "Crouch beside the Crate Altar, or the Lucky Crack if you are in Market Square.",
                "Toss a found coin into the air and let it land where it will.",
                "Laugh out loud, whatever the result, because Pippin hates a sour face.",
                "Leave the coin where it fell for the next lucky fool to find.",
            ],
            "success_line": (
                "The coin spins, wobbles, and lands on its edge in a crack, which should "
                "be impossible. Somewhere nearby, a small voice giggles, and you feel "
                "unreasonably certain that today will be interesting."
            ),
        },
        "miracle_save": (
            "The killing blow whistles down, and at the exact last instant your boot "
            "catches on a loose cobble. You fall flat on your face as the strike passes "
            "over your head and smashes a market stall instead. A bronze coin rolls out "
            "of the crack and stops against your nose. You are alive at 1 HP, bruised, "
            "and laughing despite yourself."
        ),
        "apostasy_wrath": {
            "brand": "Rotten Luck",
            "curse": (
                "Small misfortunes follow you everywhere. Coins slip through holes in your "
                "pockets, doors stick, and rain finds you specifically. Loot drops are "
                "slightly worse, and Pippin's absurd escapes are refused until you atone."
            ),
            "prose": (
                "The chipped bowl on the crate tips over by itself, and every coin rolls "
                "away from you into the gutter. A roof tile slides loose overhead and "
                "lands exactly where you were standing a moment ago. The laughter has "
                "stopped, and that is the worst part."
            ),
        },
        "atone_quest": {
            "title": "Seven Stray Coins",
            "giver": "Tam the Button, leader of the Market Square street children",
            "steps": [
                "Find seven stray coins in the gutters and cracks of Valenholm without buying any.",
                "Give three of them to the street children who keep the Lucky Crack.",
                "Drop three into the Lucky Crack, one at a time, laughing each time.",
                "Leave the last coin on the Crate Altar and tell Pippin a joke he has not heard.",
            ],
            "completion_line": (
                "The last coin spins on the crate and lands on its edge. A small voice "
                "laughs so hard it snorts, and Tam the Button declares you forgiven, "
                "mostly, and asks if you have any buttons."
            ),
        },
    },
    "vexis": {
        "slug": "vexis",
        "name": "Vexis, the Whispering Rust",
        "tier": "small",
        "temperament": (
            "Bitter, patient, and hungry beyond reason. Vexis believes every empire, "
            "sword, and god will one day crumble, and intends to be there when they do. "
            "It offers terrible power to its single faithful and whispers promises of "
            "ruin in a voice like flakes falling from old iron."
        ),
        "holy_symbol": "A rusted nail driven through a broken crown.",
        "sacred_hour": "The dead hour before dawn, when iron sweats in the damp.",
        "cathedral": {
            "name": "The Gutter Nail, rain gutter of the Cathedral of Valenholm",
            "desc": (
                "High on the cathedral's north wall, a single rusted nail juts from the "
                "lead gutter, streaked with orange tears that run down the stone. Few know "
                "it is an altar. Those who do climb the drainpipe in the dead hour before "
                "dawn and press offerings into the rust. The nail is always warm, and "
                "always wet, even in dry weather."
            ),
        },
        "shrine": {
            "name": "The Scrap Heap Shrine, Tanners' Yard",
            "desc": (
                "Behind the tanners' yard, a heap of broken tools, snapped blades, and "
                "rotted armour slowly turns to red dust. At its centre sits a broken iron "
                "crown, pierced by a nail. The air smells of wet metal, and rats avoid "
                "the heap entirely, which the locals find more unsettling than rats."
            ),
        },
        "prayers": [
            "Vexis, the Whispering Rust, let all proud iron crumble and feed you.",
            "Eat the blade that threatens me, Rust, and leave me standing.",
            "I remember you, forgotten one. Let the empires fall.",
        ],
        "offerings": [
            {"item": "a handful of rust flakes", "meaning": "The god's own substance, returned to it."},
            {"item": "a broken blade left to corrode", "meaning": "A promise that all steel ends the same way."},
            {"item": "a scrap of a fallen banner", "meaning": "Proof that empires rot like iron."},
        ],
        "altar_ritual": {
            "name": "The Feeding of the Nail",
            "steps": [
                "Come to the Gutter Nail or the Scrap Heap Shrine in the dead hour before dawn.",
                "Scrape rust from an old piece of iron with your bare fingers.",
                "Press the flakes onto the rusted nail or the broken crown.",
                "Whisper one thing you wish to see crumble, and leave before dawn breaks.",
            ],
            "success_line": (
                "The rust drinks the flakes with a faint, dry hiss. The nail grows warmer "
                "under your fingers, and a voice like falling flakes whispers, 'Soon. "
                "Everything, soon.'"
            ),
        },
        "miracle_save": (
            "The killing blow descends, and the enemy's weapon blooms with sudden red "
            "rust and crumbles to powder a few centimetres from your throat. Jagged iron wire "
            "bursts from the ground and binds your broken ribs together with a scream of "
            "metal. You hang there at 1 HP, bleeding and shaking, while Vexis hisses, "
            "'Not yet, my last vessel. Not yet.'"
        ),
        "apostasy_wrath": {
            "brand": "Creeping Rust",
            "curse": (
                "Rust follows you. Metal armour and weapons lose durability twice as fast, "
                "and wounds you take weep orange stains that slow healing. Smiths' tools "
                "corrode in your presence, and they bar their doors when they see you."
            ),
            "prose": (
                "The rusted nail weeps a long orange tear down the cathedral wall. Your "
                "sword blooms with red flakes in its sheath, and the buckles of your "
                "armour crumble between your fingers. A dry whisper laughs, very softly, "
                "and promises that you will crumble too."
            ),
        },
        "atone_quest": {
            "title": "The Unbroken Chain",
            "giver": "The Hollow Beggar, the only soul who admits to serving Vexis",
            "steps": [
                "Gather rust flakes from three different ruins outside Valenholm.",
                "Find an unbroken iron chain in the Scrap Heap Shrine and clean it of rust.",
                "Carry the clean chain to the Gutter Nail in the dead hour before dawn.",
                "Break the chain with your own hands before the nail, and offer the rust you scraped away.",
            ],
            "completion_line": (
                "The chain snaps with a dry crack. The rust on your gear flakes away and "
                "drifts to the nail, which drinks it greedily. The Hollow Beggar nods and "
                "says, 'It remembers you again. Try not to make it angry.'"
            ),
        },
    },
}


# ---------------------------------------------------------------------------
# 2. Divine Descent World Events
# ---------------------------------------------------------------------------

DIVINE_DESCENTS = {
    "solarius": {
        "slug": "solarius",
        "event_title": "The Noon That Would Not End",
        "manifestation_site": "The Cathedral Square of Valenholm, at the stroke of noon",
        "manifestation": (
            "Every shadow in Valenholm snaps to attention and points straight north. The sun "
            "stops at noon and stays there, white and pitiless, while a figure of brass "
            "and daylight steps down onto the cathedral steps. Solarius stands four metres "
            "tall, scales in one hand and a sun-forged glaive in the other, and reads "
            "aloud from a ledger the size of a door. Every lie told in the square that "
            "day is spoken back to its speaker in their own voice."
        ),
        "world_effects": [
            "Night does not fall anywhere in the archipelago while the Avatar stands.",
            "Oathbreakers glow faintly gold and cannot hide, sneak, or disguise themselves.",
            "Undead and shadow creatures in daylight take steady radiant damage.",
            "City guards become incorruptible and refuse every bribe.",
        ],
        "invulnerability_aura": {
            "name": "The Verdict Unbroken",
            "desc": (
                "A shell of balanced golden light surrounds the Avatar. Every blow is "
                "weighed, found wanting, and returned to the air as harmless sparks. "
                "Spells unravel into neat columns of light. The Avatar cannot be harmed "
                "until the scales themselves are made to tip."
            ),
        },
        "god_bane": {
            "relic": "The Unsworn Scale Pan",
            "relic_desc": (
                "A brass scale pan, cracked across the middle, that once hung from the "
                "Golden Scales before a king swore falsely upon them. It weighs nothing "
                "and everything. It is cold to the touch and hums when a lie is spoken "
                "nearby."
            ),
            "ritual_steps": [
                "Recover the Unsworn Scale Pan from the sealed vault beneath the Hall of Records.",
                "Find three written oaths that were broken and never repaid, and place them in the pan.",
                "Carry the pan into the gold bar of sunlight at the cathedral steps and speak one oath you yourself broke.",
                "Hang the pan from the Avatar's own scales. The beam tips, the Verdict Unbroken shatters, and Solarius is mortal for 45 seconds.",
            ],
            "strip_line": (
                "The cracked pan swings onto the golden scales, and the beam slams down "
                "on one side with a sound like a bell cracking. The Verdict Unbroken "
                "splinters into falling shards of light. SOLARIUS IS MORTAL FOR 45 SECONDS!"
            ),
        },
        "deicide_fallout": {
            "prose": (
                "The Avatar falls, and the sun finally moves. It drops toward the horizon "
                "so fast that noon becomes dusk in a single breath. The ledger bursts into "
                "burning pages that scatter across the archipelago, and every oath written "
                "in it is released. Contracts fail, treaties loosen, and sworn enemies find "
                "their promises suddenly weightless."
            ),
            "realm_effects": [
                "All sworn oaths and contracts lose their divine enforcement for the rest of the reboot.",
                "Vexis gains belief as rust creeps across the cathedral's brass fittings.",
                "The Golden Scales in the nave hang crooked until the next reboot.",
                "The Godslayer is branded Oathbreaker by the surviving clergy of Solarius.",
            ],
        },
    },
    "vaelora": {
        "slug": "vaelora",
        "event_title": "The Hearth That Walked",
        "manifestation_site": "Lantern Lane, beside the Beggar's Oven, at evening",
        "manifestation": (
            "The Beggar's Oven cracks open and a warm golden light pours out, gathering "
            "itself into a tall woman in a flour-dusted apron with fire in her hair. "
            "Vaelora walks down Lantern Lane carrying a ladle the size of an oar, and "
            "every hearth in Valenholm flares up as she passes. The sick rise from their "
            "beds. The hungry find bread in their hands. And anyone who has ever struck "
            "a beggar feels the warmth turn and look at them."
        ),
        "world_effects": [
            "All players in Valenholm slowly regenerate HP while near any lit hearth.",
            "Food restores double hunger and HP across the archipelago.",
            "Beggars and stray animals follow the Avatar and cannot be harmed.",
            "Anyone who attacks a beggar or a healer is marked by the Hearth and glows warm red.",
        ],
        "invulnerability_aura": {
            "name": "The Unbroken Welcome",
            "desc": (
                "A haze of hearth-warmth surrounds the Avatar. Weapons soften like wax "
                "before they touch her, and hostile spells are folded into the warmth and "
                "turned into gentle light. The Avatar cannot be harmed while every door "
                "in Lantern Lane stands open to her."
            ),
        },
        "god_bane": {
            "relic": "The Cold Ladle",
            "relic_desc": (
                "An iron ladle, black with age, that hung in a house where a starving "
                "traveller was turned away from the door on a winter night. It is always "
                "cold, and frost forms on it even beside a fire."
            ),
            "ritual_steps": [
                "Find the Cold Ladle in the abandoned house at the end of Lantern Lane.",
                "Close and bar three doors in Lantern Lane that have always stood open, one for each refusal of shelter.",
                "Fill the Cold Ladle with water from the cathedral font and let it freeze in the warmth of the Avatar's presence.",
                "Pour the frozen water onto the Beggar's Oven. The fire hisses out, the Unbroken Welcome fails, and Vaelora is mortal for 45 seconds.",
            ],
            "strip_line": (
                "The frozen water strikes the Beggar's Oven and the sacred fire goes out "
                "with a long, grieving hiss. The hearth-warmth around the Avatar drains "
                "away into the cobbles. VAELORA IS MORTAL FOR 45 SECONDS!"
            ),
        },
        "deicide_fallout": {
            "prose": (
                "The Avatar sinks to her knees, and every fire in Valenholm goes out at once. "
                "Hearths, ovens, torches, and forge coals all die in the same cold breath. "
                "The soup kettles freeze. Across the archipelago, the night turns bitter, "
                "and the hungry gather at doors that no longer have warmth behind them."
            ),
            "realm_effects": [
                "Resting and food restore no HP anywhere until fires are relit by players.",
                "Khorvath gains belief as soldiers light the forges and become the only source of warmth.",
                "Healing miracles fail for the rest of the reboot.",
                "The Hearth Sisters close their soup kitchens and mourn in silence.",
            ],
        },
    },
    "khorvath": {
        "slug": "khorvath",
        "event_title": "The Anvil Falls from the Sky",
        "manifestation_site": "The Barracks Yard of Valenholm, at noon",
        "manifestation": (
            "A sound like a hammer on an anvil rolls across the sky, and a black iron "
            "anvil the size of a cart plunges from the clouds into the barracks yard, "
            "cracking the stones for twenty metres around. From the smoke steps Khorvath, "
            "broad as a gatehouse, soot on his apron and a hammer across his shoulder. "
            "He laughs like a forge bellows and challenges the bravest soul in earshot "
            "to stand before him."
        ),
        "world_effects": [
            "Melee damage rises for every fighter in the archipelago while the Avatar stands.",
            "Fleeing from combat fails more often; courage is rewarded and cowardice punished.",
            "Smiths can reforge broken gear for free at any forge.",
            "Weapons glow faintly red and never dull.",
        ],
        "invulnerability_aura": {
            "name": "The Unbroken Steel",
            "desc": (
                "The Avatar's skin is iron fresh from the forge, glowing dull red. Blades "
                "shatter against it, arrows melt, and spells ring off like hammer blows. "
                "The Avatar cannot be harmed while the fallen anvil still burns hot."
            ),
        },
        "god_bane": {
            "relic": "The Coward's Hammer",
            "relic_desc": (
                "A smith's hammer with a cracked head, dropped by a champion who fled a "
                "worthy foe and never returned. It is heavier than it looks, and it rings "
                "with a dull, ashamed note when struck."
            ),
            "ritual_steps": [
                "Recover the Coward's Hammer from the battlefield grave of the champion who fled.",
                "Carry it to the Soldiers' Anvil and strike the anvil once for every comrade the champion abandoned.",
                "Heat the Coward's Hammer in the Forge of Vows until it glows white.",
                "Strike the fallen sky-anvil with the white-hot hammer. The anvil cracks, the Unbroken Steel cools, and Khorvath is mortal for 45 seconds.",
            ],
            "strip_line": (
                "The white-hot hammer crashes into the sky-anvil, and the great iron block "
                "splits down the middle with a groan like a dying bell. The red glow drains "
                "from the Avatar's skin, leaving dull grey iron. KHORVATH IS MORTAL FOR 45 SECONDS!"
            ),
        },
        "deicide_fallout": {
            "prose": (
                "The Avatar topples like a felled tower, and every piece of iron in the "
                "archipelago rings once in grief. Then the ringing stops, and the silence "
                "is worse. Blades lose their edge, armour loses its temper, and soldiers "
                "across Valenholm feel their courage drain away like heat from cooling slag."
            ),
            "realm_effects": [
                "All metal weapons and armour lose durability twice as fast for the rest of the reboot.",
                "Vaelora gains belief as frightened soldiers crowd the Hearth Chapel.",
                "Pippin gains belief as cowards and gamblers celebrate the fall of the war god.",
                "The Forge of Vows goes cold until the next reboot.",
            ],
        },
    },
    "nyxara": {
        "slug": "nyxara",
        "event_title": "The Night of Remembered Names",
        "manifestation_site": "The old cemetery wall, beside the Nameless Grave, at dusk",
        "manifestation": (
            "At dusk, every moth in the archipelago rises at once and flies toward the "
            "old cemetery wall. They gather in a pale, fluttering column ten metres high, "
            "and out of it steps Nyxara, a slender figure wrapped in grey wings, her face "
            "a soft blur that looks like someone you once knew. She walks through Valenholm "
            "whispering names, and wherever she speaks one, the dead remember themselves "
            "and the living forget."
        ),
        "world_effects": [
            "Dusk lasts twice as long across the archipelago while the Avatar walks.",
            "Players occasionally forget the name of a skill or item for a few moments.",
            "Ghosts and restless dead rise in graveyards and ruins.",
            "Hidden rooms and secret passages glow faintly to devoted followers of Nyxara.",
        ],
        "invulnerability_aura": {
            "name": "The Unremembered Form",
            "desc": (
                "The Avatar is made of forgotten things. Blows pass through her because "
                "the weapon forgets what it was striking, and spells fade because the "
                "caster forgets the words halfway through. The Avatar cannot be harmed "
                "while nobody living can speak her true name."
            ),
        },
        "god_bane": {
            "relic": "The Moth-Wing Palimpsest",
            "relic_desc": (
                "A sheet of scraped vellum, thin as a moth's wing, on which a true name "
                "was written, erased, and written again. Holding it up to candlelight "
                "reveals faint letters that shift when you try to read them."
            ),
            "ritual_steps": [
                "Recover the Moth-Wing Palimpsest from the sealed library beneath the old cemetery chapel.",
                "Gather three forgotten names from the scratched walls of the Cracked Alcove.",
                "Hold the palimpsest over the lowest candle in the alcove at dusk until the hidden letters appear.",
                "Speak the true name revealed on the vellum aloud to the Avatar. She remembers herself, the Unremembered Form fails, and Nyxara is mortal for 45 seconds.",
            ],
            "strip_line": (
                "You speak the true name, and the column of moths scatters in a sudden "
                "panic. The Avatar's blurred face sharpens into something frightened and "
                "terribly mortal. NYXARA IS MORTAL FOR 45 SECONDS!"
            ),
        },
        "deicide_fallout": {
            "prose": (
                "The Avatar dissolves into a drift of grey wings that settle over Valenholm "
                "like ash. By morning, nobody can remember the names of the dead. "
                "Gravestones go blank, family records fade, and old friends greet each "
                "other with polite confusion. Somewhere, a great many secrets are lost "
                "forever, and a few dangerous ones are lost just in time."
            ),
            "realm_effects": [
                "Lore, history, and map discovery rewards are halved for the rest of the reboot.",
                "Solarius gains belief as people turn to written oaths and records to remember.",
                "Ghosts across the archipelago forget their grudges and fade away.",
                "The Cracked Alcove is bricked over by the cathedral priests.",
            ],
        },
    },
    "pippin": {
        "slug": "pippin",
        "event_title": "The Day Everything Went Sideways",
        "manifestation_site": "Market Square, beside the Lucky Crack, at midnight",
        "manifestation": (
            "At midnight, every loose cobble in Market Square flips over at once, and "
            "every dropped coin in Valenholm rolls toward the Lucky Crack. Out of the crack "
            "climbs Pippin, barely a metre tall, in a coat made of patched pockets and a "
            "grin made of pure mischief. He grows, and grows, until he is three metres of "
            "ragged god, juggling roof tiles and laughing. Then the accidents begin, and "
            "every one of them is hilarious, and several of them are deadly."
        ),
        "world_effects": [
            "Random lucky and unlucky events strike players across the archipelago.",
            "Coins and small items drop from pockets and roll into gutters.",
            "Critical hits and critical misses both become more common.",
            "Street children and gamblers gain sudden, suspicious fortune.",
        ],
        "invulnerability_aura": {
            "name": "The Impossible Odds",
            "desc": (
                "Nothing can hit the Avatar, because everything goes wrong for anyone who "
                "tries. Bowstrings snap, swords slip, spells fizzle into confetti, and "
                "attackers trip over cobbles at the worst possible moment. The Avatar "
                "cannot be harmed while luck itself is on his side."
            ),
        },
        "god_bane": {
            "relic": "The Coin That Never Landed",
            "relic_desc": (
                "A bent bronze coin tossed by a gambler who lost everything. It was "
                "flipped, and it never came down. It hangs in the air wherever it is "
                "placed, spinning slowly, and refuses to land on either side."
            ),
            "ritual_steps": [
                "Find the Coin That Never Landed, spinning above the rafters of the Drowned Dragon.",
                "Lose three honest wagers in Market Square without complaining, paying each loss in full.",
                "Catch the spinning coin and carry it to the Lucky Crack at midnight.",
                "Drop the coin into the Lucky Crack. It finally lands, luck turns its back on Pippin, the Impossible Odds collapse, and Pippin is mortal for 45 seconds.",
            ],
            "strip_line": (
                "The spinning coin drops into the Lucky Crack and lands flat with a small, "
                "final clink. The Avatar stumbles over his own patched coat and stares at "
                "the crack in disbelief. PIPPIN IS MORTAL FOR 45 SECONDS!"
            ),
        },
        "deicide_fallout": {
            "prose": (
                "The Avatar falls, and luck leaves the archipelago with him. For the rest "
                "of the reboot, nothing funny happens by accident. Coins land flat, dice "
                "land dull, and every gamble comes out exactly as the odds predict. The "
                "street children of Market Square sit quietly by the Lucky Crack, which "
                "no longer looks like a grin."
            ),
            "realm_effects": [
                "Random lucky events stop, and critical hit chances drop for the rest of the reboot.",
                "Khorvath gains belief as soldiers welcome a world where skill beats chance.",
                "Loot drops become predictable and slightly poorer.",
                "The Crate Altar behind the cathedral steps is found empty and swept away.",
            ],
        },
    },
    "vexis": {
        "slug": "vexis",
        "event_title": "The Red Rain",
        "manifestation_site": "The Tanners' Yard, beside the Scrap Heap Shrine, before dawn",
        "manifestation": (
            "In the dead hour before dawn, a fine red rain begins to fall over Valenholm. "
            "It is not water. It is rust, drifting down like dry snow, and wherever it "
            "lands, iron weeps and stone crumbles. From the Scrap Heap Shrine rises "
            "Vexis, a towering figure of corroded plates and flaking chains, crowned "
            "with the broken iron crown. It says nothing at first. Then it whispers, and "
            "the whisper is heard in every rusted hinge in the city."
        ),
        "world_effects": [
            "Metal gear across the archipelago corrodes steadily while the Avatar stands.",
            "Stone walls and gates weaken, and some collapse to open new paths.",
            "Constructs and armoured foes take steady corrosion damage.",
            "The faithful of Solarius find their brass symbols tarnished and dull.",
        ],
        "invulnerability_aura": {
            "name": "The Endless Corrosion",
            "desc": (
                "A cloud of screaming red rust surrounds the Avatar. Any weapon that "
                "enters it crumbles to powder before it strikes, and spells corrode into "
                "drifting flakes. The Avatar cannot be harmed while the rust still falls."
            ),
        },
        "god_bane": {
            "relic": "The Unrusted Pin",
            "relic_desc": (
                "A slender iron pin, bright and clean, that has never known a spot of "
                "rust. It was kept oiled and wrapped in wax by a smith who refused to "
                "believe that all iron must crumble. It gleams even in darkness."
            ),
            "ritual_steps": [
                "Recover the Unrusted Pin from the locked chest of the smith who kept it.",
                "Polish three pieces of corroded iron until they shine, and lay them at the Scrap Heap Shrine.",
                "Carry the pin through the red rain to the Gutter Nail before dawn, keeping it dry.",
                "Drive the Unrusted Pin through the rusted Gutter Nail. The red rain stops, the Endless Corrosion falls away, and Vexis is mortal for 45 seconds.",
            ],
            "strip_line": (
                "The bright pin punches through the rusted nail with a clean metallic "
                "snap. The red rain stops in mid-air and drops to the ground as harmless "
                "dust. The cloud around the Avatar falls away. VEXIS IS MORTAL FOR 45 SECONDS!"
            ),
        },
        "deicide_fallout": {
            "prose": (
                "The Avatar collapses into a heap of red dust, and a wind rises to carry "
                "it across the archipelago. Where the dust settles, old ruins crumble "
                "further, and buried things are uncovered. Forgotten vaults open, sealed "
                "tombs crack, and the sea gives up wrecks it has held for centuries. "
                "Decay has won a battle, and left treasure in the rubble."
            ),
            "realm_effects": [
                "Ruins and wrecks across the archipelago open, revealing hidden loot and new dangers.",
                "Solarius gains belief as people rebuild and restore what crumbled.",
                "Metal gear stops corroding and slowly regains durability.",
                "The Gutter Nail falls from the cathedral wall and is never found again.",
            ],
        },
    },
}



# ---------------------------------------------------------------------------
# 3. Paladin / Crusader Secret Multi-God Intrigue
# ---------------------------------------------------------------------------
# Keys are "<public patron>|<secret god>". Every ordered pair of different gods
# has its own Jealous Discovery confrontation. Rival pairs (see RIVALS) are the
# most dangerous and carry the harshest faction fallout.

JEALOUS_DISCOVERY_SCRIPTS = {
    "solarius|vaelora": (
        "The brass scales chime in a minor key. Golden light falls on you and finds a "
        "second warmth beneath it, the smell of hearth-bread hidden under your armour. "
        "'You swore to me in daylight,' says Solarius, 'and kept a kitchen fire for "
        "another.' The light does not burn you. It simply withdraws, and the cold that "
        "follows is worse. Vaelora's warmth gutters out a moment later, offended to have "
        "been kept like a secret recipe."
    ),
    "solarius|khorvath": (
        "A hammer blow rings through the cathedral, and the brass scales swing wildly. "
        "'Justice is not a forge, Paladin,' Solarius says, cold as dawn. 'You cannot "
        "swear to the balance and keep a war god in your pocket for when balance fails.' "
        "Khorvath bellows from below, furious at being hidden rather than honoured. "
        "Twin verdicts fall on you: one of light, one of iron."
    ),
    "solarius|nyxara": (
        "The gold bar of the rose window slides across the floor and stops at your "
        "shadow, where pale moths are hiding. 'You pray to the dawn,' Solarius says, "
        "'and keep dusk in your sleeve.' The moths scatter into the light and burn like "
        "paper. Nyxara shrieks your name, then forgets it on purpose. The ledger snaps "
        "shut, and something in your chest snaps with it."
    ),
    "solarius|pippin": (
        "A bronze coin rolls across the marble and stops against the foot of the Golden "
        "Scales. Solarius looks down at it for a long, terrible moment. 'Luck,' he says, "
        "'is what oathbreakers call it when they are not caught.' The coin flips into "
        "the air and lands on its edge, and Pippin's giggle dies in the silence. Then "
        "the scales tip, and you feel the weight of both gods land on you at once."
    ),
    "solarius|vexis": (
        "Orange rust blooms across the brass scales like a spreading wound. The "
        "cathedral goes silent. 'RUST,' says Solarius, and the word is a verdict. 'You "
        "brought the Whispering Rust into my house, under my light, behind my oath.' "
        "Vexis laughs from the gutter, delighted to be discovered and to drag you down "
        "with it. Golden fire and red corrosion strike you together, and neither god "
        "cares which one hurts more."
    ),
    "vaelora|solarius": (
        "The oven fire flares white, then gold, and the smell of bread turns sharp as "
        "sunlight. 'I fed you, child,' Vaelora says softly, 'and you kept a judge in "
        "your heart to weigh me.' Solarius, discovered in a kitchen, is coldly offended "
        "at being anyone's secret. The warmth around you turns to a hard, bright glare, "
        "and you are judged and cast out in the same breath."
    ),
    "vaelora|khorvath": (
        "The clay oven cracks from top to bottom, and smoke pours out smelling of coal "
        "and iron. 'War,' Vaelora whispers, and for the first time her voice is not "
        "warm. 'You knelt at my hearth with a war god's hammer hidden behind your back.' "
        "From the undercroft, Khorvath roars in fury at being smuggled into a soup "
        "kitchen. Fire and forge-heat collide inside you, and mercy is nowhere to be found."
    ),
    "vaelora|nyxara": (
        "Pale moths flutter out of the soup steam and settle on the rim of the clay "
        "oven. Vaelora sighs, a sound like a door closing gently. 'Secrets are cold "
        "things, child. I keep a warm house.' The moths curl and crisp at the edges. "
        "Nyxara wails from the alcove, hurt more than angry. The warmth leaves you, and "
        "the forgetting settles in, and you stand alone between them."
    ),
    "vaelora|pippin": (
        "A crust of bread on the altar sprouts a bronze coin, as if baked inside it. "
        "Vaelora picks it up and turns it over. 'Luck is a poor meal, little one,' she "
        "says, 'and you have been stealing bites from another table.' Pippin, caught, "
        "laughs nervously and then not at all. The oven fire dims, your stomach growls, "
        "and every coin in your purse suddenly feels very heavy."
    ),
    "vaelora|vexis": (
        "Rust stains spread across the clean bandages stacked by the hearth, orange on "
        "white. Vaelora's face hardens like cooling bread. 'You brought decay to the "
        "place where I mend things,' she says. 'That is not a secret. That is a wound.' "
        "Vexis hisses with pleasure from the gutter. Healing warmth and creeping "
        "corrosion tear through you from opposite sides."
    ),
    "khorvath|solarius": (
        "The forge fire turns from red to gold, and Khorvath slams his hammer down so "
        "hard the anvil jumps. 'A JUDGE?' he bellows. 'You swore to the Iron Anvil and "
        "kept a magistrate behind your shield?' Solarius answers from above, cold and "
        "precise, offended to be kept like a hidden clause. Iron and sunlight hammer "
        "you together, and the forge hall rings with your punishment."
    ),
    "khorvath|vaelora": (
        "The smell of cinnamon drifts through the forge smoke, and every hammer in the "
        "undercroft stops. 'MERCY?' Khorvath roars. 'You swore to strike first, and you "
        "keep a hearth goddess to soften the blow?' Vaelora's warmth flares in hurt "
        "surprise, then turns away. The forge fire surges and the warmth vanishes, and "
        "you are left scorched and shivering at once."
    ),
    "khorvath|nyxara": (
        "Moths flutter through the forge smoke and vanish in tiny puffs of sparks. "
        "Khorvath snorts like a bellows. 'Whispers and dusk? In MY forge?' Nyxara "
        "shrieks from the alcove, furious at being mocked and exposed. The anvil rings, "
        "the candles gutter, and you are struck by iron fury and desperate shadow in "
        "the same heartbeat."
    ),
    "khorvath|pippin": (
        "A bronze coin bounces off the black anvil with a tiny, mocking ping. Khorvath "
        "stares at it, and his face darkens like cooling slag. 'LUCK,' he growls. 'You "
        "swore to courage and iron, and you pray to a gutter god for luck?' Pippin yelps "
        "and tries to hide behind a crate. The hammer falls, the coin melts, and you "
        "learn exactly how little luck helps against an angry war god."
    ),
    "khorvath|vexis": (
        "Red rust crawls across the black anvil, and the forge fire hisses as if spat "
        "upon. 'RUST IN MY FORGE!' Khorvath bellows, and the walls shake. Vexis whispers "
        "back, delighted, 'All iron crumbles, war god. Even yours.' The two tear at each "
        "other through you, hammer against corrosion, and your armour flakes away as "
        "the blows land."
    ),
    "nyxara|solarius": (
        "A thin line of golden light slips into the Cracked Alcove, and the three "
        "candles gutter in alarm. 'You brought the DAWN here?' Nyxara whispers, and her "
        "voice cracks. 'To my little dark, where I keep my names?' Solarius, found "
        "hiding in shadow, is coldly furious at the insult. Light floods the alcove, "
        "moths burn, and you are scorched by a small god's heartbreak and a great god's pride."
    ),
    "nyxara|vaelora": (
        "The smell of hearth-bread drifts into the alcove, warm and out of place. "
        "Nyxara's moths flutter in confusion. 'Warmth?' she whispers. 'You kept warmth "
        "from me? I only have you.' Vaelora, discovered in the dark, withdraws her "
        "kindness with quiet disappointment. The candles flare and die, and you feel "
        "both forgotten and unwelcome."
    ),
    "nyxara|khorvath": (
        "A hammer rings somewhere far below, and the scratched names on the alcove wall "
        "tremble. 'Iron,' Nyxara hisses. 'Loud, proud iron, hidden in my silence.' "
        "Khorvath roars at being tucked away like a shameful secret. The alcove shakes, "
        "dust falls from the ceiling, and shadow and forge-fire strike you together."
    ),
    "nyxara|pippin": (
        "A bronze coin rolls into the alcove and clinks against the candle shelf. "
        "Nyxara's moths swarm it suspiciously. 'Luck?' she whispers. 'You trust luck "
        "more than me?' Pippin giggles, then realises he has been caught too, and stops. "
        "The candles flicker wildly, and you are pinched by two small, jealous gods "
        "who each believe they deserve all of you."
    ),
    "nyxara|vexis": (
        "Orange rust stains creep across the scratched names on the alcove wall, eating "
        "the letters away. Nyxara screams, a thin sound like tearing paper. 'You brought "
        "the thing that EATS names into my alcove!' Vexis laughs dryly from the gutter. "
        "Moths and rust swirl around you in a furious storm, and every forgotten name "
        "on the wall seems to accuse you."
    ),
    "pippin|solarius": (
        "A gold gleam falls across the Crate Altar, and the chipped bowl of coins "
        "rattles. 'Oh no,' Pippin squeaks. 'You brought the SCALES? To my crate?' "
        "Solarius looks down at the overturned crate with immense, judicial distaste. "
        "The coins jump into the air and hang there, weighed and found wanting. Luck "
        "and judgement fall on you together, and neither is kind."
    ),
    "pippin|vaelora": (
        "A warm smell of bread drifts behind the cathedral steps, and Pippin sniffs "
        "suspiciously. 'You have a kitchen goddess on the side?' he says, hurt. 'Am I "
        "not enough fun?' Vaelora sighs from the hearth, disappointed to be anyone's "
        "side dish. The crate tips over, the warmth fades, and you are left hungry and "
        "unlucky."
    ),
    "pippin|khorvath": (
        "The Crate Altar shudders as a hammer blow rings from below. Pippin dives behind "
        "the crate. 'The ANVIL? You hid the ANVIL in my alley?' Khorvath bellows in "
        "outrage at being hidden behind a crate by a gutter god's follower. Roof tiles "
        "rain down, the ground rings like iron, and you are battered by slapstick and "
        "fury at once."
    ),
    "pippin|nyxara": (
        "Pale moths flutter around the Crate Altar, and Pippin swats at them with his "
        "patched sleeve. 'Secrets? Moths? You have a dusk goddess too?' Nyxara whispers "
        "from the alcove, wounded and jealous. The coins scatter, the moths swarm, and "
        "you are caught between a laughing god and a weeping one, both angry at you."
    ),
    "pippin|vexis": (
        "Red rust spots bloom across the bronze coins in the chipped bowl. Pippin stops "
        "laughing entirely. 'Rust,' he whispers. 'You brought rust to my lucky crate?' "
        "Vexis hisses with delight from the gutter. The coins crumble to orange powder, "
        "and you feel your luck rot away as corrosion bites into your gear."
    ),
    "vexis|solarius": (
        "Golden light touches the rusted Gutter Nail, and the rust screams. 'LIGHT,' "
        "Vexis hisses. 'You swore to feed me ruin, and you keep the dawn hidden in your "
        "heart?' Solarius answers with cold fury at being the secret of a rust god's "
        "follower. Corrosion and radiance tear through you, and the nail weeps orange "
        "tears down the cathedral wall."
    ),
    "vexis|vaelora": (
        "The smell of warm bread reaches the gutter, and the rust recoils. 'Warmth?' "
        "Vexis whispers. 'Mending? You swore to ruin and keep a healer?' Vaelora's "
        "warmth flares in quiet anger at being hidden beside decay. Rust and hearth-fire "
        "clash inside you, and you are left corroded and burned."
    ),
    "vexis|khorvath": (
        "A hammer rings below, and the rusted nail vibrates. 'IRON,' Vexis hisses. "
        "'Proud iron, hidden from me, when you promised me dust?' Khorvath roars from "
        "the forge, furious at being the secret of a god of decay. Corrosion and hammer "
        "blows strike you together, and your armour groans."
    ),
    "vexis|nyxara": (
        "Pale moths flutter around the Gutter Nail and land in the rust, where their "
        "wings stain orange. 'The moth,' Vexis whispers. 'You keep the moth as well?' "
        "Nyxara shrieks from the alcove, jealous and afraid. Rust and moth wings swirl "
        "around you, and two starving gods fight over the last scraps of your devotion."
    ),
    "vexis|pippin": (
        "A bronze coin rolls down the gutter and sticks in the rust beneath the nail. "
        "'Luck,' Vexis whispers, amused and furious. 'You swore to ruin and pray for "
        "luck?' Pippin yelps from behind his crate, caught and offended. The coin "
        "crumbles, the rust spreads, and you learn that luck and decay make poor partners."
    ),
}

# Triple oaths: public patron plus two secret gods. Key is
# "<patron>|<secret a>+<secret b>" with the secrets sorted alphabetically.
TRIPLE_DISCOVERY_SCRIPTS = {
    "solarius|khorvath+vaelora": (
        "The brass scales swing between fire and warmth. Solarius finds hearth-smoke "
        "and forge-coal on the same soul and speaks one word: 'Both.' Vaelora and "
        "Khorvath, rivals even in secret, turn on each other and on you. Three verdicts "
        "fall at once, and the cathedral bells ring without anyone touching them."
    ),
    "solarius|nyxara+vexis": (
        "Moths and rust spill from your shadow into the gold bar of the rose window. "
        "Solarius rises from his ledger. 'Dusk and decay,' he says, 'hidden behind my "
        "dawn.' Nyxara shrieks and Vexis laughs, and the light burns all three secrets "
        "out of you in a single blinding flash."
    ),
    "vaelora|khorvath+pippin": (
        "The oven fire catches the smell of coal, and a bronze coin rolls out of the "
        "ashes. Vaelora looks at the coin, then toward the forge. 'War and luck,' she "
        "says sadly. 'You brought both into my kitchen.' Khorvath roars, Pippin yelps, "
        "and the hearth fire flares up around you like a closing fist."
    ),
    "khorvath|pippin+vaelora": (
        "Cinnamon and gutter dust drift through the forge smoke together. Khorvath "
        "slams his hammer down twice. 'Mercy AND luck? You trust everything but iron?' "
        "Vaelora turns away and Pippin hides, and the forge answers for all three gods "
        "with a blast of white-hot fury."
    ),
    "nyxara|pippin+solarius": (
        "A bronze coin and a sliver of golden light enter the Cracked Alcove together. "
        "Nyxara's candles flare in panic. 'Luck and the dawn,' she whispers. 'You kept "
        "both from me.' Pippin giggles nervously, Solarius judges coldly, and the alcove "
        "fills with jealous light and frantic wings."
    ),
    "pippin|nyxara+vexis": (
        "Moths and rust settle on the Crate Altar at the same moment. Pippin stares at "
        "them, and for once has no joke ready. 'You brought the moth AND the rust?' "
        "Nyxara wails, Vexis hisses, and the crate splits down the middle as three small "
        "gods fight over one unlucky soul."
    ),
    "vexis|nyxara+solarius": (
        "Moth wings and golden light drift down to the Gutter Nail together. The rust "
        "screams. 'The moth and the dawn,' Vexis whispers. 'Both hidden from me.' "
        "Nyxara shrieks and Solarius burns, and the red rain falls upward around you as "
        "three jealous powers tear at your devotion."
    ),
}

# Faction reactions: how each god's clergy and followers respond when one of
# their Paladins or Crusaders is caught keeping secret oaths.
FACTION_REACTIONS = {
    "solarius": {
        "clergy": (
            "The Arbiters of the Golden Scales strike your name from the dawn roll and "
            "post a notice on the cathedral door: OATH IN DOUBT. Paladins of Solarius "
            "will not fight beside you until you have been weighed again."
        ),
        "faithful": (
            "Merchants who follow Solarius refuse to sign contracts with you, and guards "
            "ask to see your papers twice."
        ),
        "rival_faction": (
            "The followers of Vexis scratch a small rusted nail into your doorframe, a "
            "quiet invitation to join those who believe all oaths crumble."
        ),
    },
    "vaelora": {
        "clergy": (
            "The Hearth Sisters quietly remove your bowl from the soup kitchen shelf. "
            "Nobody scolds you. The empty place at the bench says everything."
        ),
        "faithful": (
            "Innkeepers who honour Vaelora serve you last and let your food go cold."
        ),
        "rival_faction": (
            "Khorvath's soldiers laugh openly and offer you a place in the barracks yard, "
            "if you are willing to swear to iron alone."
        ),
    },
    "khorvath": {
        "clergy": (
            "Forge-Priest Durnak turns your weapon away from the anvil. 'Come back when "
            "your oath is as solid as your steel,' he says, and returns to his hammer."
        ),
        "faithful": (
            "Soldiers of Khorvath refuse to spar with you and mutter 'two shields' as "
            "you pass."
        ),
        "rival_faction": (
            "The Hearth Sisters leave a warm loaf on your doorstep with a note: There is "
            "always room at our fire, if you choose it honestly."
        ),
    },
    "nyxara": {
        "clergy": (
            "Old Sella blows out one of the three candles in the Cracked Alcove and does "
            "not relight it. 'She remembers,' Sella says. 'That is the trouble.'"
        ),
        "faithful": (
            "The few followers of Nyxara avoid your eyes and scratch your name off the "
            "alcove wall."
        ),
        "rival_faction": (
            "The Arbiters of Solarius offer to record your true allegiance in the dawn "
            "ledger, in exchange for a full confession."
        ),
    },
    "pippin": {
        "clergy": (
            "Tam the Button and the street children move the Lucky Crack's offerings to "
            "a new crack and refuse to tell you where."
        ),
        "faithful": (
            "Gamblers and guttersnipes stop sharing tips with you, and your luck at dice "
            "turns sour in their company."
        ),
        "rival_faction": (
            "Khorvath's recruits mock you in the barracks yard and offer a fair fight, "
            "no luck allowed."
        ),
    },
    "vexis": {
        "clergy": (
            "The Hollow Beggar shrugs and scrapes a little rust from the Scrap Heap "
            "Shrine. 'It does not forgive,' he says. 'It just waits.'"
        ),
        "faithful": (
            "The rare followers of Vexis leave orange handprints on your gear, marking "
            "you as untrustworthy even among the ruined."
        ),
        "rival_faction": (
            "The Arbiters of Solarius watch you closely and offer a public weighing, "
            "where every secret oath will be read aloud."
        ),
    },
}


# ---------------------------------------------------------------------------
# Lookup helpers (pure, no side effects)
# ---------------------------------------------------------------------------

def is_rival_pair(a, b):
    """True if either god lists the other as its rival."""
    return RIVALS.get(a) == b or RIVALS.get(b) == a


def profile(slug):
    return DEITY_PROFILES.get(slug)


def descent(slug):
    return DIVINE_DESCENTS.get(slug)


def jealous_discovery_script(patron, secrets):
    """
    Return the bespoke Jealous Discovery confrontation for a public patron and
    one or two secret gods, plus faction reaction lines.
    """
    secrets = [s for s in secrets if s != patron]
    if not secrets:
        return None
    if len(secrets) == 1:
        text = JEALOUS_DISCOVERY_SCRIPTS.get("%s|%s" % (patron, secrets[0]))
    else:
        key = "%s|%s" % (patron, "+".join(sorted(secrets[:2])))
        text = TRIPLE_DISCOVERY_SCRIPTS.get(key)
        if text is None:
            parts = [JEALOUS_DISCOVERY_SCRIPTS.get("%s|%s" % (patron, s), "") for s in secrets[:2]]
            text = " ".join(p for p in parts if p)
    reactions = []
    for g in [patron] + secrets:
        fr = FACTION_REACTIONS.get(g)
        if fr:
            reactions.append(fr["clergy"])
    return {
        "patron": patron,
        "secrets": list(secrets),
        "rival": any(is_rival_pair(patron, s) for s in secrets),
        "script": text,
        "faction_reactions": reactions,
    }



# ---------------------------------------------------------------------------
# Share-of-Belief God Tiers (Wave 3 fix)
# ---------------------------------------------------------------------------
# A god's power tier depends on its SHARE of active worshippers, not on raw
# counts. Raw counts drift upward as the world fills with characters, and bot
# swarm characters would inflate them further, so only real, active
# worshippers count. A small floor keeps the tiers sensible when only a
# handful of real players are online (3 players still work great).

BELIEF_ACTIVE_FLOOR = 3
# Share thresholds (fraction of the effective worshipper pool).
SHARE_MAJOR = 0.40
SHARE_RISING = 0.25
SHARE_SMALL = 0.10

SHARE_TIER_LABELS = {
    "major": "Major God (Mighty and Stable)",
    "rising": "Rising God (Steady)",
    "small": "Small God (Hungry and Reckless)",
    "starving": "Starving Small God (Desperate and Volatile)",
}


def _is_bot_record(rec):
    if isinstance(rec, dict):
        if rec.get("is_bot") or rec.get("bot"):
            return True
        name = str(rec.get("name", "") or "").lower()
        return name.startswith("bot_") or name.startswith("swarm_")
    return False


def real_worshipper_counts(worshippers):
    """Count real active worshippers per god.

    worshippers may be a mapping of god to a raw count, a mapping of god to a
    list of worshipper records (names or dicts with is_bot), or a flat list of
    records with a "god" key. Bot swarm characters are never counted.
    """
    counts = {}
    if isinstance(worshippers, dict):
        for god, val in worshippers.items():
            if isinstance(val, (int, float)):
                counts[god] = counts.get(god, 0) + max(0, int(val))
            elif isinstance(val, (list, tuple, set)):
                counts[god] = counts.get(god, 0) + sum(1 for r in val if not _is_bot_record(r))
    else:
        for rec in worshippers or ():
            if _is_bot_record(rec):
                continue
            if isinstance(rec, dict) and rec.get("active", True) is False:
                continue
            god = rec.get("god") if isinstance(rec, dict) else None
            if god:
                counts[god] = counts.get(god, 0) + 1
    return counts


def belief_shares(worshippers, floor=BELIEF_ACTIVE_FLOOR):
    """Share of active worshippers for each god.

    The denominator is the larger of the real worshipper total and the floor,
    so with very few players online one worshipper does not make a god
    overwhelmingly dominant, while 3 real players still produce clear tiers.
    """
    counts = real_worshipper_counts(worshippers)
    total = sum(counts.values())
    denom = float(max(total, int(floor), 1))
    return {god: round(n / denom, 4) for god, n in counts.items()}


def tier_for_share(share):
    if share >= SHARE_MAJOR:
        return "major"
    if share >= SHARE_RISING:
        return "rising"
    if share >= SHARE_SMALL:
        return "small"
    return "starving"


def god_power_tier(slug, worshippers, floor=BELIEF_ACTIVE_FLOOR):
    """Power tier of one god from its share of active real worshippers."""
    counts = real_worshipper_counts(worshippers)
    shares = belief_shares(worshippers, floor)
    share = shares.get(slug, 0.0)
    tier = tier_for_share(share)
    return {
        "god": slug,
        "real_worshippers": counts.get(slug, 0),
        "share": share,
        "tier": tier,
        "label": SHARE_TIER_LABELS[tier],
        "small_god": tier in ("small", "starving"),
    }


def all_god_power_tiers(worshippers, floor=BELIEF_ACTIVE_FLOOR):
    gods = list(DEITY_KEYS)
    for g in real_worshipper_counts(worshippers):
        if g not in gods:
            gods.append(g)
    return {g: god_power_tier(g, worshippers, floor) for g in gods}
