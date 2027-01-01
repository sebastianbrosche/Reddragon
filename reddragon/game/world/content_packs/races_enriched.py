"""
Enriched lore for all 30 HOLM races (27 starter races and 3 quest-locked races).

Isolated content pack for the HOLM race lore pass. Keys match
world.races.RACES exactly (lowercase race names). Nothing in the live game
imports this module yet; wiring it into the race, pick and reincarnation
commands is a separate step.

Each entry holds:
- name: display name, as in world.races.RACES
- quest_only: True for the three quest-locked races
- height_cm, weight_kg: typical adult build (also written into the description)
- description: 2 to 4 sentences of literary fantasy prose
- perk: dict with name, summary, tags, strengths, weaknesses
- homeland: origin in the HOLM archipelago
- reincarnation: Ghost-to-flesh line shown when a Ghost chooses that race

All text is plain ASCII punctuation. No em dashes or en dashes.
"""

RACES_ENRICHED = {
    "cromagnon": {
        "name": "Cromagnon",
        "quest_only": False,
        "height_cm": 170,
        "weight_kg": 95,
        "description": (
            "The Cromagnon are living relics from the dawn of humanity, broad of shoulder and heavy of bone, "
            "standing about 170 cm and weighing near 95 kg. Ochre handprints and old hunting scars mark their "
            "skin, and their eyes hold the patient watchfulness of people who learned to fear the dark before "
            "anyone had a word for it. What they lack in letters and spellcraft they repay in raw endurance, "
            "shrugging off blows that would fell softer folk."
        ),
        "perk": {
            "name": "Thick Skull of the First Dawn",
            "summary": (
                "Physical blows land softer on a Cromagnon, and stuns wear off faster. In return, written clues, "
                "scrolls and arcane script are harder for them to puzzle out."
            ),
            "tags": ["resistance", "stun_recovery", "weakness_lore"],
            "strengths": ["Reduced physical damage taken", "Shorter stun duration"],
            "weaknesses": ["Poor at reading lore, scrolls and puzzle inscriptions"],
        },
        "homeland": (
            "The wind-scoured flint terraces and painted sea caves on the northern cliffs of Aethelgard, where "
            "old hearths and mammoth bones still lie under the grass. Younger Cromagnon drift down to the harbor "
            "to work as porters, brawlers and beast hunters."
        ),
        "reincarnation": (
            "The ghost thickens into muscle and hide, and your first breath tastes of woodsmoke, salt and old stone."
        ),
    },
    "drow": {
        "name": "Drow",
        "quest_only": False,
        "height_cm": 170,
        "weight_kg": 62,
        "description": (
            "The Drow are dark elves of the Underworld, slender and poised, about 170 cm tall and 62 kg, with "
            "skin like polished obsidian and pale eyes that drink the dark. They move with a grace that unsettles "
            "surface folk, and their voices carry a charm that is half invitation and half threat. Their "
            "spellcraft is feared across the archipelago, yet their bodies mend only where sunlight cannot reach."
        ),
        "perk": {
            "name": "Underworld Sight",
            "summary": (
                "A Drow sees clearly in darkness and keeps its bearings in fog and smoke better than most. Wounds "
                "close faster in unlit places, but healing slows in open daylight, and Valenholm's guards watch Drow "
                "with open suspicion."
            ),
            "tags": ["darkvision", "sensory", "healing", "social"],
            "strengths": ["Sees in darkness", "Faster healing in dark rooms"],
            "weaknesses": ["Slower healing in daylight", "Guards and priests are wary"],
        },
        "homeland": (
            "The drowned basalt galleries beneath the Umbral Skerry, where black water and lightless halls keep "
            "the sun out. A few Drow walk the alleys of Valenholm after dusk, veiled and quiet, trading in secrets."
        ),
        "reincarnation": (
            "Cold flesh settles over the ghost like a cloak of night, and your eyes open already knowing the dark."
        ),
    },
    "dwarf": {
        "name": "Dwarf",
        "quest_only": False,
        "height_cm": 140,
        "weight_kg": 78,
        "description": (
            "Dwarves are small, heavy-set and bearded, about 140 cm tall and 78 kg, built like the stone they love "
            "to cut. Their braided beards are hung with iron rings and forge tokens, and their hands are scarred "
            "by hammer and tongs. They are strong in battle and famed as the finest weaponsmiths, hardy and very "
            "resistant to poison, but magic sits poorly in their hands."
        ),
        "perk": {
            "name": "Stonewise Eye",
            "summary": (
                "A Dwarf sometimes spots gold, gems or worked metal that others walk past, sees well in the dark, "
                "and shrugs off poison more easily than most. Arcane study comes slowly, and a 0.9 m crawlway "
                "forces a Dwarf down onto hands and knees."
            ),
            "tags": ["darkvision", "treasure", "poison_resistance", "weakness_magic"],
            "strengths": ["Finds gold and gems", "Sees in darkness", "Strong poison resistance"],
            "weaknesses": ["Poor at magic", "Must crawl in 0.9 m tunnels"],
        },
        "homeland": (
            "The forge-holds of Brineholm, cut deep into the sea cliffs where salt wind feeds the bellows and "
            "dwarven blades are sold to both sides of the war fronts. Their traders keep a loud, well-guarded "
            "stall near Valenholm's harbor."
        ),
        "reincarnation": (
            "Weight returns all at once: boots firm on stone, a beard on your chest, and the old hunger for ore."
        ),
    },
    "elf": {
        "name": "Elf",
        "quest_only": False,
        "height_cm": 185,
        "weight_kg": 60,
        "description": (
            "Elves are slender, graceful and nearly ageless, about 185 cm tall and 60 kg, with keen eyes and a "
            "calm that can feel like distance. They move through forest and moonlight as if the world were making "
            "room for them. Wise and fascinating, they are at home with nature and holy magic, and their long "
            "memories make them patient allies and patient enemies."
        ),
        "perk": {
            "name": "Grove Hearing",
            "summary": (
                "In still air and forest shade an Elf hears quiet footsteps, hidden creatures and whispered "
                "conversation that others miss. Roaring surf, heavy rain or screaming monsters swallow those "
                "sounds, and crowded, stinking cellars dull their focus."
            ),
            "tags": ["hearing", "sensory", "nature"],
            "strengths": ["Hears stealthy movement in quiet rooms", "At home with nature and holy magic"],
            "weaknesses": ["Hearing perk fails under surf roar, storms and battle noise"],
        },
        "homeland": (
            "The silver groves on the sheltered lee side of Aethelgard, and older stands said to root on the "
            "Coral Reefs when the tide falls low. Elven envoys are welcomed at the Cathedral of Valenholm and "
            "treated with cooler courtesy in the rougher taverns."
        ),
        "reincarnation": (
            "The ghost lengthens into a light, long-limbed body, and the world arrives as birdsong and the scent of leaves."
        ),
    },
    "ent": {
        "name": "Ent",
        "quest_only": False,
        "height_cm": 450,
        "weight_kg": 900,
        "description": (
            "Ents are ancient tree shepherds of the forests, towering near 450 cm and weighing about 900 kg, "
            "bark-skinned and slow as the turning seasons. Moss, lichen and small nesting birds travel with them, "
            "and their voices creak like old timber in the wind. They are deeply wise and sturdy, but their limbs "
            "move with painful deliberation, and fire is their terror."
        ),
        "perk": {
            "name": "Sunroot",
            "summary": (
                "In daylight an Ent draws nourishment from sunlight as others draw it from food, and wild animals "
                "are slow to panic near it. Fire burns an Ent far worse than flesh, and low ceilings, tight rooms "
                "and narrow tunnels cannot hold its towering frame."
            ),
            "tags": ["sunlight", "animals", "fire_weakness", "geometry"],
            "strengths": ["Feeds on sunlight", "Animals are calmer nearby"],
            "weaknesses": ["Extreme fire vulnerability", "Blocked by low ceilings and tight tunnels"],
        },
        "homeland": (
            "The deep inland groves of Aethelgard, where old Ents still argue in long, rumbling sentences about "
            "weather, borders and the manners of younger races. Saplings of their kind are rumored on the quiet "
            "outer holms."
        ),
        "reincarnation": (
            "Bark closes over the ghost, your roots remember the ground, and your first thought is of sunlight on leaves."
        ),
    },
    "faerie": {
        "name": "Faerie",
        "quest_only": False,
        "height_cm": 35,
        "weight_kg": 2,
        "description": (
            "Faeries are tiny, mystical winged folk, about 35 cm tall and barely 2 kg, bright as sparks and frail "
            "as moths. Their wings shimmer like dragonfly glass, and a faint glow follows them through the dark. "
            "They are nimble, wise and quick to learn spells, and they can fly where others must climb, though "
            "their small bodies cannot take a heavy blow."
        ),
        "perk": {
            "name": "Wing and Whisper",
            "summary": (
                "A Faerie flies over gaps and floodwater, slips through 0.9 m corridors and crawlspaces without "
                "stooping, and sometimes gives a small heal to companions in the room. It cannot carry heavy "
                "loads, and a strong wind on an open beach can tumble it."
            ),
            "tags": ["flight", "tunnel_fit", "healing", "frailty"],
            "strengths": ["Flight", "Fits 0.9 m tunnels", "Small party heals"],
            "weaknesses": ["Very frail", "Blown about by strong wind"],
        },
        "homeland": (
            "The lantern-moss hollows of Palindrome Atoll, where mirrored pools throw their light back at them. "
            "Some nest in the eaves of Valenholm and spend their evenings arguing with the seagulls."
        ),
        "reincarnation": (
            "Wings unfold from the ghost like wet silk, and suddenly you are small, bright and airborne."
        ),
    },
    "gargoyle": {
        "name": "Gargoyle",
        "quest_only": False,
        "height_cm": 190,
        "weight_kg": 220,
        "description": (
            "Gargoyles are living stone statues made to guard holy places, about 190 cm tall and 220 kg, winged "
            "in outline and heavy in every step. Rain has worn their faces into solemn, weathered masks, and "
            "when they stand still it is easy to mistake them for part of the wall. They are clever and stony, "
            "resistant to physical harm, but clumsy on slick ground."
        ),
        "perk": {
            "name": "Cathedral Stone",
            "summary": (
                "Blades and clubs do less to a Gargoyle's hide, and it can cling motionless to a ledge or wall so "
                "that casual eyes pass over it. Its joints grind, and slick tidal caves and wet stone make its "
                "clumsiness worse."
            ),
            "tags": ["resistance", "stealth", "holy", "clumsy"],
            "strengths": ["Reduced physical damage taken", "Can pass as a statue"],
            "weaknesses": ["Clumsy, worse on wet or slick ground"],
        },
        "homeland": (
            "The carved eaves and bell towers of the Cathedral of Valenholm, and the older guardian statues on the "
            "Pestilent Skerry that woke when the plagues came. Priests still nod to them as kin of the stone saints."
        ),
        "reincarnation": (
            "Stone remembers its shape, your wings crack free of the ledge, and the ghost learns the weight of a guardian."
        ),
    },
    "giant": {
        "name": "Giant",
        "quest_only": False,
        "height_cm": 420,
        "weight_kg": 650,
        "description": (
            "Giants are huge humanoids of tremendous strength, about 420 cm tall and 650 kg, built to soak up "
            "punishment that would flatten a war horse. Their footsteps announce them long before their faces "
            "appear over the rooftops. They are natural tanks, but not very bright and almost unable to use "
            "magic, and a shouted war cry can break them out of a stun."
        ),
        "perk": {
            "name": "Open-Ground Might",
            "summary": (
                "On beaches, squares and other open ground a Giant's reach and sweeping blows land at full force. "
                "Low ceilings and tight rooms cramp those swings, 0.9 m tunnels shut Giants out entirely, and "
                "scholars often speak to them slowly, which they resent."
            ),
            "tags": ["geometry", "tank", "weakness_magic", "social"],
            "strengths": ["Full power for sweeps in open rooms", "Huge health and strength"],
            "weaknesses": ["Penalized in tight rooms", "Blocked by 0.9 m tunnels", "Almost no magic"],
        },
        "homeland": (
            "The basalt headlands of the Obsidian Caldera, where giant clans haul black stone and watch the smoke "
            "rise from the crater. A few work Valenholm's docks as living cranes, lifting cargo no team of sailors could move."
        ),
        "reincarnation": (
            "The ghost rises into a body that fills the room, and the first sound you hear is your own heartbeat, huge and slow."
        ),
    },
    "gnome": {
        "name": "Gnome",
        "quest_only": False,
        "height_cm": 105,
        "weight_kg": 30,
        "description": (
            "Gnomes are small cousins of the dwarves, helpful tinkerers about 105 cm tall and 30 kg, with bright "
            "eyes and pockets full of springs, lenses and odd little tools. They are forever taking things apart "
            "to see how they work and putting them back together slightly better. Very wise and magically "
            "gifted, they are weak of arm and prefer a clever ward to a heavy blow."
        ),
        "perk": {
            "name": "Burrow Fit",
            "summary": (
                "A Gnome walks or crawls through the 0.9 m corridors of the Cockroach Lair and similar tunnels "
                "without the penalties taller folk suffer, sees in the dark, and sometimes wraps itself in a "
                "minor protection. Open brawls favor bigger arms, and Gnomes know it."
            ),
            "tags": ["tunnel_fit", "darkvision", "protection", "weakness_strength"],
            "strengths": ["Fits 0.9 m tunnels", "Sees in darkness", "Minor self protection"],
            "weaknesses": ["Weak in open melee"],
        },
        "homeland": (
            "The workshop warrens under Valenholm's market quarter, linked by passages too low for humans. Gnome "
            "tinkers also trade clockwork charms along the Sunken Causeway whenever the tide allows."
        ),
        "reincarnation": (
            "Small, clever hands close around the ghost, and the world sharpens into gears, whispers and the smell of lamp oil."
        ),
    },
    "goblin": {
        "name": "Goblin",
        "quest_only": False,
        "height_cm": 120,
        "weight_kg": 32,
        "description": (
            "Goblins are mischievous little clan folk, about 120 cm tall and 32 kg, quick of foot and sharp of "
            "grin. They wear patchwork leather and trophies of bone, and they chatter constantly in a tongue full "
            "of clicks and laughter. Clever and quick, they are good at unarmed fighting and weak with magic, and "
            "they eat what others leave behind."
        ),
        "perk": {
            "name": "Scrap Fighter",
            "summary": (
                "A Goblin sometimes lands extra physical damage in a scrap, sees in the dark, and can squeeze "
                "through 0.9 m tunnels at a crouch. Innkeepers in Valenholm watch their purses when a Goblin grins, "
                "and some shops quietly raise their prices."
            ),
            "tags": ["darkvision", "tunnel_fit", "melee", "social"],
            "strengths": ["Occasional extra physical damage", "Sees in darkness", "Fits 0.9 m tunnels"],
            "weaknesses": ["Weak with magic", "Merchants are suspicious"],
        },
        "homeland": (
            "The clan warrens of the Cockroach Keys, where goblins bargain with roaches, rats and worse. Rafts of "
            "them wash up on Valenholm's tide line looking for work, trouble, or both."
        ),
        "reincarnation": (
            "A wiry little body snaps into place, your ears twitch, and you are already looking for the nearest shiny thing."
        ),
    },
    "grorrark": {
        "name": "Grorrark",
        "quest_only": False,
        "height_cm": 210,
        "weight_kg": 145,
        "description": (
            "Grorrarks are lion-blooded beast folk with human reason, about 210 cm tall and 145 kg, maned, "
            "clawed and proud. Their golden eyes miss little, and their deep chests can loose a roar that rolls "
            "across open ground like thunder. They are fierce, strong and agile, resistant to cold but extremely "
            "vulnerable to fire."
        ),
        "perk": {
            "name": "Winter Mane",
            "summary": (
                "Cold wind and icy spray trouble a Grorrark less than other folk, and its roar can stun a foe or "
                "send it fleeing. Fire burns a Grorrark badly, and under surf roar or storm its roar is harder "
                "for allies to hear. Townsfolk give a maned stranger plenty of room on the street."
            ),
            "tags": ["cold_resistance", "fire_weakness", "roar", "sensory"],
            "strengths": ["Cold resistance", "Roar stuns or frightens foes"],
            "weaknesses": ["Extreme fire vulnerability", "Roar masked by surf and storms"],
        },
        "homeland": (
            "The windy grass shelves of Brineholm, where prides hunt along the war-front cliffs and keep well "
            "clear of forge fires. Traders on both fronts know them as fierce and loyal escorts."
        ),
        "reincarnation": (
            "Fur, mane and claw close over the ghost, and your first breath leaves you as a low growl."
        ),
    },
    "halfelf": {
        "name": "Halfelf",
        "quest_only": False,
        "height_cm": 178,
        "weight_kg": 68,
        "description": (
            "Halfelves are children of humans and elves, about 178 cm tall and 68 kg, carrying human adaptability "
            "with a measure of elven grace. Their features blend both peoples, and they often walk between two "
            "worlds without fully belonging to either. They fit many guilds and many roads, and sometimes a spell "
            "leaves their hands in an instant, or a victory teaches them twice as much."
        ),
        "perk": {
            "name": "Between Two Peoples",
            "summary": (
                "Halfelves are welcomed more evenly by human and elven NPCs than either parent race is by the "
                "other, and they learn quickly. They lack the deepest gifts of either blood: no full Grove "
                "Hearing, and no pure human knack for every craft."
            ),
            "tags": ["social", "learning", "versatile"],
            "strengths": ["Even welcome among humans and elves", "Fast learners"],
            "weaknesses": ["No signature sense or craft of their own"],
        },
        "homeland": (
            "The mixed quarters of Valenholm's harbor, where human sailors and elven pilots share ropes, songs and "
            "children. Some keep cottages on the ferry road between the silver groves and the docks."
        ),
        "reincarnation": (
            "The ghost settles into a face that belongs to two shores, and both of them feel like home."
        ),
    },
    "hobbit": {
        "name": "Hobbit",
        "quest_only": False,
        "height_cm": 105,
        "weight_kg": 32,
        "description": (
            "Hobbits are small, cheerful and polite folk, about 105 cm tall and 32 kg, with curly hair and tough, "
            "hairy feet that rarely need shoes. They love good food, warm hearths and long stories, yet their "
            "courage is fierce when friends are in danger. Extremely nimble and resistant to poison, a well-fed "
            "Hobbit moves with even surer dexterity."
        ),
        "perk": {
            "name": "Low-Door Courage",
            "summary": (
                "A Hobbit slips through 0.9 m corridors and cellar squeezes that stop taller races, moves almost "
                "silently on bare hairy feet, and resists poison well. It fights best when well fed, and a hungry "
                "Hobbit loses that nimble edge. Innkeepers like Hobbits, because they always pay for seconds."
            ),
            "tags": ["tunnel_fit", "stealth", "poison_resistance", "food", "social"],
            "strengths": ["Fits 0.9 m tunnels", "Quiet footsteps", "Poison resistance", "Dexterity while well fed"],
            "weaknesses": ["Loses the dexterity bonus when hungry"],
        },
        "homeland": (
            "The round-door burrows in the green hills behind Valenholm's harbor, full of pantries, gardens and "
            "paths down to the tide pools. Hobbit cooks supply several of the town's inns."
        ),
        "reincarnation": (
            "Warm flesh, hairy feet on cool earth, and a sudden, honest wish for breakfast."
        ),
    },
    "human": {
        "name": "Human",
        "quest_only": False,
        "height_cm": 175,
        "weight_kg": 75,
        "description": (
            "Humans are the most common and most adaptable race, about 175 cm tall and 75 kg, found on every "
            "shore of the archipelago. They come in every shape, color and temperament, and their short lives "
            "seem only to make them hurry toward greatness. Balanced in every stat, they can master skills and "
            "spells equally, and sometimes a kill teaches them twice as much."
        ),
        "perk": {
            "name": "Adaptable Hands",
            "summary": (
                "Humans suffer no special weakness and gain no special sense, but they pick up tools, trades and "
                "local customs quickly, and most Valenholm NPCs treat them as ordinary neighbors. In 0.9 m tunnels "
                "they must crawl like any taller folk."
            ),
            "tags": ["versatile", "social", "learning"],
            "strengths": ["No racial weakness", "Learns trades and customs quickly", "Sometimes double experience"],
            "weaknesses": ["No special senses", "Must crawl in 0.9 m tunnels"],
        },
        "homeland": (
            "Aethelgard itself: its port, squares, guild halls and farms. Humans sail every ferry route and are "
            "usually the first to settle any new island that rises from the mist."
        ),
        "reincarnation": (
            "Ordinary breath, ordinary hands, and the wide freedom of a body that can become almost anything."
        ),
    },
    "kobold": {
        "name": "Kobold",
        "quest_only": False,
        "height_cm": 95,
        "weight_kg": 24,
        "description": (
            "Kobolds are small, dog-like tribal humanoids, about 95 cm tall and 24 kg, yapping, wiry and clever "
            "in packs. Their scaled snouts and bright eyes are always sniffing for traps, scraps and escape "
            "routes. Weak alone and strong in numbers, they are vulnerable to many kinds of harm, and they know "
            "exactly when to run."
        ),
        "perk": {
            "name": "Pack Escape",
            "summary": (
                "A Kobold can flee a room with no penalty, fits easily through 0.9 m tunnels, and fights harder "
                "when other Kobolds stand beside it. Alone it is fragile, and guards and merchants often treat "
                "Kobolds as pests."
            ),
            "tags": ["flee", "tunnel_fit", "pack", "social"],
            "strengths": ["Flees with no penalty", "Fits 0.9 m tunnels", "Stronger in a pack"],
            "weaknesses": ["Fragile alone", "Vulnerable to many kinds of harm", "Treated as pests"],
        },
        "homeland": (
            "The scrap dens of the Cockroach Keys and the rat runs under Valenholm's basements, where tribes mark "
            "their tunnels with bones and stolen buckles."
        ),
        "reincarnation": (
            "A small, quick body, a nose full of tunnel smells, and the instinct to count who stands beside you."
        ),
    },
    "leprechaun": {
        "name": "Leprechaun",
        "quest_only": False,
        "height_cm": 80,
        "weight_kg": 14,
        "description": (
            "Leprechauns are tiny, playful and mischievous, about 80 cm tall and 14 kg, dressed in neat green "
            "coats with buckled shoes and a knowing twinkle in the eye. They love tricks, riddles, coins and "
            "sudden exits, and they are never quite where you last saw them. Nimble, with a quick mind for "
            "magic, they are very weak in a straight fight."
        ),
        "perk": {
            "name": "Slipstep",
            "summary": (
                "A Leprechaun sometimes teleports away from a blow and reappears a step aside, and it can walk "
                "through 0.9 m corridors upright. Merchants watch their coin boxes closely, and some refuse to "
                "bargain with a Leprechaun unless a witness stands by."
            ),
            "tags": ["dodge", "teleport", "tunnel_fit", "social"],
            "strengths": ["Sometimes blinks away from a blow", "Fits 0.9 m tunnels"],
            "weaknesses": ["Very weak physically", "Merchants are distrustful"],
        },
        "homeland": (
            "The crooked lanes of Palindrome Atoll, where paths loop back on themselves and every joke has rules. "
            "A few keep hidden caches in Valenholm's alleys, not far from the Midnight Alley Auction."
        ),
        "reincarnation": (
            "A small grin arrives before the body does, and the ghost lands as light as a coin on stone."
        ),
    },
    "lizardman": {
        "name": "Lizardman",
        "quest_only": False,
        "height_cm": 195,
        "weight_kg": 100,
        "description": (
            "Lizardmen are savage, semi-aquatic reptilian humanoids, about 195 cm tall and 100 kg, scaled in "
            "greens and muddy browns, with long tails that balance every stride. They slip through reeds and "
            "shallows without a ripple and hunt with patient, unblinking focus. Strong, agile and sturdy, they "
            "are suited to the wild and to stealth."
        ),
        "perk": {
            "name": "Tideblood",
            "summary": (
                "In water, surf or freshly flooded rooms a Lizardman swims well, holds its breath longer, and "
                "regenerates faster, which matters when a rising tide traps someone in a sea tunnel. Dry inland "
                "heat slows that recovery. Some harbor folk respect Lizardmen as pilots, while others fear their teeth."
            ),
            "tags": ["swimming", "tidal", "regeneration", "social"],
            "strengths": ["Strong swimmer", "Long breath underwater", "Faster regeneration near water"],
            "weaknesses": ["Slower recovery in dry inland heat"],
        },
        "homeland": (
            "The Sunken Causeway and Coral Reefs, where Lizardman clans hunt between the tides and guide boats "
            "across the drowned road. They trade shells and fish in Valenholm whenever the causeway lies open."
        ),
        "reincarnation": (
            "Scales close over the ghost, cool and wet, and your first longing is for the pull of the tide."
        ),
    },
    "mindflayer": {
        "name": "Mindflayer",
        "quest_only": False,
        "height_cm": 175,
        "weight_kg": 65,
        "description": (
            "Mindflayers are tentacled horrors of the Underworld, about 175 cm tall and 65 kg, with glistening "
            "violet skin and four restless tentacles where a mouth should be. They speak without sound, straight "
            "into the thoughts of those nearby, and their pale eyes betray nothing. Brilliant and wise, with an "
            "evil genius unmatched, they are frail in body and repulsive to nearly everyone."
        ),
        "perk": {
            "name": "Thought Echo",
            "summary": (
                "A Mindflayer senses nearby minds even when fog, smoke or darkness hides bodies, and sometimes "
                "tortures a foe's mind for psionic damage. Roaring surf and screaming crowds blur that sense, and "
                "many shops and inns refuse Mindflayers or serve them from a distance."
            ),
            "tags": ["sensory", "psionic", "darkvision", "social"],
            "strengths": ["Senses minds through fog, smoke and darkness", "Psionic damage"],
            "weaknesses": ["Frail body", "Sense blurred by loud noise", "Widely shunned by NPCs"],
        },
        "homeland": (
            "The silent vaults under the Umbral Skerry, where thought is currency and sunlight is only a rumor. "
            "Exiles and scholars sometimes seek them out for forbidden lore, and rarely leave unchanged."
        ),
        "reincarnation": (
            "Tentacles uncurl where a mouth should be, and for the first time the ghost hears the noise of other minds."
        ),
    },
    "minotaur": {
        "name": "Minotaur",
        "quest_only": False,
        "height_cm": 245,
        "weight_kg": 270,
        "description": (
            "Minotaurs are huge bull-headed humanoids with horns, hooves and thick skin, about 245 cm tall and "
            "270 kg. Brass rings hang from their horns, and the ground trembles when they paw at it before a "
            "charge. They are strong and tough, but simple-minded, and sometimes one lowers its head and gores a foe."
        ),
        "perk": {
            "name": "Gore Charge",
            "summary": (
                "In open or wide rooms a Minotaur's charge hits hard. In tight corridors its horns scrape the "
                "stone and the charge fails or turns clumsy, low ceilings trouble it, and 0.9 m tunnels are "
                "impossible. Some NPCs step aside for a Minotaur, while others bar the door."
            ),
            "tags": ["charge", "geometry", "tank", "social"],
            "strengths": ["Powerful charge in open rooms", "Great strength and toughness"],
            "weaknesses": ["Charge fails in tight corridors", "Blocked by 0.9 m tunnels", "Simple-minded"],
        },
        "homeland": (
            "The maze-quarries of the Obsidian Caldera, where Minotaur clans cut black glass-stone and settle "
            "grudges with their horns. A few hire out as caravan guards on Brineholm."
        ),
        "reincarnation": (
            "Horns, hooves and a heavy breath, and the ghost feels the urge to lower its head and run."
        ),
    },
    "ogier": {
        "name": "Ogier",
        "quest_only": False,
        "height_cm": 310,
        "weight_kg": 290,
        "description": (
            "Ogiers are giant expert stonemasons, about 310 cm tall and 290 kg, with tufted ears, broad gentle "
            "faces and hands that can split granite or set a keystone with perfect care. They speak slowly and "
            "build to last for centuries. Strong, tough and surprisingly quick for their size, they are weak at "
            "magic and can repair their own stone and metal equipment."
        ),
        "perk": {
            "name": "Mason's Patience",
            "summary": (
                "An Ogier can mend its own cracked stone and metal gear, and it reads weak walls, hidden joins "
                "and loose masonry that others miss. Magic comes poorly, doorways built for humans force it to "
                "stoop, and 0.9 m tunnels are closed to it."
            ),
            "tags": ["repair", "stonework", "geometry", "weakness_magic"],
            "strengths": ["Repairs stone and metal equipment", "Spots weak walls and hidden joins"],
            "weaknesses": ["Weak at magic", "Blocked by 0.9 m tunnels"],
        },
        "homeland": (
            "The great stone quays, seawalls and citadel foundations of Valenholm, which Ogier masons raised and "
            "still maintain. Their lodges sit above the harbor, full of chisels and quiet songs."
        ),
        "reincarnation": (
            "Broad hands, patient breath, and the feel of stone that wants to be set right."
        ),
    },
    "phoenix": {
        "name": "Phoenix",
        "quest_only": False,
        "height_cm": 165,
        "weight_kg": 55,
        "description": (
            "Phoenixes are legendary birds of fire that return from beyond the grave, about 165 cm tall in their "
            "walking form and 55 kg, bright-feathered in gold, crimson and ember. Heat shimmers around them, and "
            "a few sparks drift from their wings whenever they are stirred to anger. They are clever casters, "
            "extremely resistant to fire and vulnerable to cold, and they can fly."
        ),
        "perk": {
            "name": "Ashen Wings",
            "summary": (
                "Fire harms a Phoenix little, and it can fly over gaps and flooded rooms that others must swim. "
                "Sometimes it bursts into flame and burns a foe. Cold harms it greatly, and rain or icy spray "
                "dulls its flame. People stare, and priests argue over whether a Phoenix is an omen."
            ),
            "tags": ["flight", "fire_resistance", "cold_weakness", "social"],
            "strengths": ["Extreme fire resistance", "Flight", "Fire burst"],
            "weaknesses": ["Cold vulnerability", "Flame dulled by rain and icy spray"],
        },
        "homeland": (
            "The smoking rims of the Obsidian Caldera, where Phoenixes nest in warm ash and rise again after "
            "every burning. Their feathers sometimes wash up on Valenholm's beaches after storms."
        ),
        "reincarnation": (
            "Heat blooms in your chest, your feathers catch the light, and the ghost remembers dying as only a pause."
        ),
    },
    "snakeman": {
        "name": "Snakeman",
        "quest_only": False,
        "height_cm": 190,
        "weight_kg": 72,
        "description": (
            "Snakemen are cold-blooded reptilian humanoids created by magic, about 190 cm tall and 72 kg, with "
            "patterned scales, slit pupils and a long, sinuous neck. They move with a slow, hypnotic grace and "
            "speak in soft hisses that carry farther than they should. Brilliant spellcasters and resistant to "
            "poison, they are frail in body and fully regenerate at sunrise in sunlight."
        ),
        "perk": {
            "name": "Suncoil",
            "summary": (
                "At sunrise, in open sunlight, a Snakeman's wounds close completely, and poison barely takes hold "
                "of it. Cold slows its reactions, and shade or night leaves it without that renewal."
            ),
            "tags": ["sunlight", "regeneration", "poison_resistance", "cold_weakness", "darkvision"],
            "strengths": ["Full regeneration at sunrise in sunlight", "Poison resistance", "Sees in darkness"],
            "weaknesses": ["Slowed by cold", "Frail body"],
        },
        "homeland": (
            "The warm mirror-flats of Palindrome Atoll, where mage-bred Snakemen bask at dawn and study spells in "
            "the reflected light. A few serve as court scholars on the exile islands of the fallen Great Ones."
        ),
        "reincarnation": (
            "Cool scales, a slow blink, and a hunger for the first sunlight of morning."
        ),
    },
    "thrikhren": {
        "name": "Thrikhren",
        "quest_only": False,
        "height_cm": 205,
        "weight_kg": 78,
        "description": (
            "Thrikhren are ancient mantis warriors, highly intelligent insectoids about 205 cm tall and 78 kg, "
            "with strong shells, folded blade-like forearms and great compound eyes. They hold perfectly still "
            "for long stretches, then strike faster than the eye can follow. Some of the finest mages in the "
            "archipelago, they gain constitution for a while after eating a corpse."
        ),
        "perk": {
            "name": "Compound Sight",
            "summary": (
                "Their many-faceted eyes catch motion at the edge of vision, so fog and smoke hinder a Thrikhren "
                "less than soft-eyed folk, though true darkness still blinds it. Eating a corpse hardens its "
                "shell for a while. Many NPCs find them alien and keep their distance."
            ),
            "tags": ["sensory", "motion_sight", "corpse_eating", "social"],
            "strengths": ["Spots motion through fog and smoke", "Constitution boost after eating a corpse"],
            "weaknesses": ["Blind in true darkness", "Seen as alien by many NPCs"],
        },
        "homeland": (
            "The chitin terraces of the Pestilent Skerry, where old mantis shrines stand among fever grass. "
            "Scholars travel there for spell lore and rarely stay long."
        ),
        "reincarnation": (
            "A shell locks into place, your claws unfold, and the world splits into a hundred small reflections."
        ),
    },
    "troll": {
        "name": "Troll",
        "quest_only": False,
        "height_cm": 290,
        "weight_kg": 340,
        "description": (
            "Trolls are tall, huge humanoids with rubbery green skin, about 290 cm tall and 340 kg, long-armed "
            "and stooped, with warty hides that knit themselves closed before your eyes. They smell of wet moss "
            "and river mud, and they are happiest in damp, shaded places. They have tremendous strength and "
            "constitution and the best regeneration of any race, but they are very stupid, with almost no gift for magic."
        ),
        "perk": {
            "name": "Rubbery Renewal",
            "summary": (
                "A Troll knits its wounds faster than any other race, and sometimes regenerates madly in the "
                "middle of a fight. Fire and acid slow that gift, Trolls cannot use 0.9 m tunnels, and townsfolk "
                "often bar them from fine shops."
            ),
            "tags": ["regeneration", "tank", "fire_weakness", "geometry", "social"],
            "strengths": ["Best regeneration of any race", "Huge strength and constitution"],
            "weaknesses": ["Regeneration slowed by fire and acid", "Very stupid", "Blocked by 0.9 m tunnels"],
        },
        "homeland": (
            "The boggy lee of the Pestilent Skerry and the wet caves under Valenholm's cliffs, where trolls heal, "
            "hunt and forget their grudges slowly. Dock bosses hire them for the heaviest lifting."
        ),
        "reincarnation": (
            "Green skin, heavy limbs, and a dull, stubborn joy as your wounds begin to close on their own."
        ),
    },
    "vampire": {
        "name": "Vampire",
        "quest_only": False,
        "height_cm": 180,
        "weight_kg": 70,
        "description": (
            "Vampires are pale, mysterious night folk with pointed ears, about 180 cm tall and 70 kg, elegant "
            "and cold as marble. They dress in dark, old-fashioned finery and speak with a courtesy that never "
            "quite hides the hunger beneath. Clever, wise and tough, they only heal in dark places and are very "
            "vulnerable to holy power."
        ),
        "perk": {
            "name": "Night Hunger",
            "summary": (
                "In darkness a Vampire sees clearly and heals, and its bite can leave a bleeding wound. Sunlight "
                "weakens it and holy power hurts it badly. Cathedral folk and dawn priests recoil from Vampires, "
                "while alley traders are happy to deal with them after dusk."
            ),
            "tags": ["darkvision", "healing", "holy_weakness", "bite", "social"],
            "strengths": ["Sees in darkness", "Heals in dark places", "Bleeding bite"],
            "weaknesses": ["Very vulnerable to holy power", "Weakened by sunlight", "Shunned by priests"],
        },
        "homeland": (
            "The shuttered manors and sea caves of the Umbral Skerry, and the night alleys of Valenholm where the "
            "lamps are kept low. They have no love for the open beach at noon."
        ),
        "reincarnation": (
            "Pale skin, sharp teeth, and a thirst that arrives with your first heartbeat."
        ),
    },
    "vinnipier": {
        "name": "Vinnipier",
        "quest_only": False,
        "height_cm": 188,
        "weight_kg": 74,
        "description": (
            "Vinnipiers are a warlike offshoot of the elves, about 188 cm tall and 74 kg, tall and striking, with "
            "the fine bones of their elven cousins hardened by generations of battle. They carry themselves like "
            "duelists and diplomats at once, and their banners are known on every war front. Strong, agile and "
            "fascinating, they are very resistant to magic."
        ),
        "perk": {
            "name": "Spellward Grace",
            "summary": (
                "Hostile magic slides off a Vinnipier more often than off other folk, and its charm can sometimes "
                "coax coins out of others in the room. They are proud, and some elven NPCs treat them as "
                "estranged kin."
            ),
            "tags": ["magic_resistance", "charm", "social"],
            "strengths": ["Very resistant to magic", "Charms coins from others"],
            "weaknesses": ["Proud reputation", "Cool reception from some elves"],
        },
        "homeland": (
            "The banner camps on the Krill Shoals war front, where Vinnipier companies sell blades and oaths to "
            "whichever side pays in glory. Their envoys are well known in the courts of Valenholm."
        ),
        "reincarnation": (
            "A duelist's poise settles into your limbs, and the ghost feels both elven memory and a taste for war."
        ),
    },
    "xorn": {
        "name": "Xorn",
        "quest_only": False,
        "height_cm": 165,
        "weight_kg": 260,
        "description": (
            "Xorn are wide, hulking beasts with thick green scales, about 165 cm tall but far broader than they "
            "are tall, weighing about 260 kg. Their three-sided bodies and stony hides let them burrow through "
            "rock as a fish moves through water, and they hunger endlessly for gems and ore. Incredibly strong "
            "and resistant to fire, cold and physical harm, they are hardly thinking creatures."
        ),
        "perk": {
            "name": "Stoneburrow",
            "summary": (
                "A Xorn shrugs off fire, cold and many blows, and can dig through stone to return to the "
                "Adventurers' Guild. Its great width jams in narrow tunnels, and conversation with it is short. "
                "Miners respect Xorn, while jewelers fear them, because Xorn eat gems."
            ),
            "tags": ["resistance", "digging", "geometry", "social"],
            "strengths": ["Resistant to fire, cold and physical harm", "Digs through stone to the Adventurers' Guild"],
            "weaknesses": ["Too wide for narrow tunnels", "Hardly thinking"],
        },
        "homeland": (
            "The gem veins under the Obsidian Caldera and the basalt roots of Brineholm, where Xorn tunnel and "
            "feed on stone. A few surface near the quarries of Valenholm, much to the jewelers' dismay."
        ),
        "reincarnation": (
            "Scales, weight, and a deep pull toward the stone beneath your feet."
        ),
    },
    "celestial mage": {
        "name": "Celestial Mage",
        "quest_only": True,
        "height_cm": 190,
        "weight_kg": 68,
        "description": (
            "Celestial Mages are rare ascended beings of starlight, about 190 cm tall and 68 kg, walking the line "
            "between Archangel and Archdemon. Faint constellations drift beneath their skin, and their eyes hold "
            "the cold brightness of distant stars. Brilliant at every kind of magic, they can stun foes or drain "
            "their spell points, and mortals are never sure whether to kneel or flee."
        ),
        "perk": {
            "name": "Starlit Mind",
            "summary": (
                "A Celestial Mage's spells come with unusual clarity, and moonlight or starlight steadies its "
                "casting. It can stun a foe or drink its spell points. Common folk stare in awe or fear, unsure "
                "which side of heaven it serves."
            ),
            "tags": ["magic", "starlight", "stun", "spell_drain", "social"],
            "strengths": ["Brilliant at every kind of magic", "Stuns foes or drains spell points"],
            "weaknesses": ["Quest-locked", "Unsettles common folk"],
        },
        "homeland": (
            "The high star-watching roofs of Valenholm and the lonely observatory terraces of the outer islands. "
            "Celestial Mages are not born so much as called, when a rare quest grants a vial of celestial essence."
        ),
        "reincarnation": (
            "Starlight pours into flesh, and you stand between blessing and ruin, choosing neither yet."
        ),
    },
    "ghyrdon": {
        "name": "Ghyrdon",
        "quest_only": True,
        "height_cm": 300,
        "weight_kg": 480,
        "description": (
            "Ghyrdons are rare living tree-kin of the deep groves, about 300 cm tall and 480 kg, with smooth "
            "silver bark, trailing moss and eyes like deep green pools. Birds and small animals rest on their "
            "shoulders without fear. Hardy and wise, they are at peace with animals and can calm animal foes so "
            "that combat with them stops."
        ),
        "perk": {
            "name": "Grove Peace",
            "summary": (
                "Animals hesitate to attack a Ghyrdon, and a calmed beast may simply stop fighting. Fire is a "
                "serious danger, as it is for all tree-kin, and low tunnels cannot hold their tall frames. "
                "Grovekeepers and travelers greet them warmly."
            ),
            "tags": ["animals", "calm", "fire_weakness", "geometry", "social"],
            "strengths": ["Calms animal foes and ends combat with them", "Hardy and wise"],
            "weaknesses": ["Quest-locked", "Vulnerable to fire", "Blocked by low tunnels"],
        },
        "homeland": (
            "The deep groves beyond Valenholm's tended woods, older than the harbor, where the bark remembers names. "
            "A piece of living bark, earned by a rare quest, is the key that lets a Ghost wear this form."
        ),
        "reincarnation": (
            "Living bark, slow sap, and a quiet that makes nearby animals lift their heads and listen."
        ),
    },
    "gnoll": {
        "name": "Gnoll",
        "quest_only": True,
        "height_cm": 200,
        "weight_kg": 115,
        "description": (
            "Gnolls are rare hyena-like pack hunters of the Dark Caverns, about 200 cm tall and 115 kg, lean and "
            "rangy, with spotted fur, crushing jaws and a laugh that echoes unpleasantly through stone. They "
            "travel in packs, scavenge what others leave, and never forget a scent. Strong, quick and tough, "
            "they sometimes cast a minor protection spell or regenerate faster."
        ),
        "perk": {
            "name": "Pack Scent",
            "summary": (
                "A Gnoll tracks blood, carrion and hidden prey by smell, even when surf or rain masks footsteps, "
                "though smoke dulls its nose. It sees in the dark and grows bolder in a pack. Townsfolk distrust "
                "the laugh in its throat."
            ),
            "tags": ["scent", "sensory", "darkvision", "pack", "social"],
            "strengths": ["Tracks by scent through masking noise", "Sees in darkness", "Minor protection or faster regeneration"],
            "weaknesses": ["Quest-locked", "Scent dulled by smoke", "Distrusted by townsfolk"],
        },
        "homeland": (
            "The Dark Caverns beneath the Cockroach Keys and the bone middens of the outer skerries, where packs "
            "scavenge what the tide and the wars leave behind. The quest 'Unlock the Secrets of the Gnolls' opens "
            "this form to a Ghost."
        ),
        "reincarnation": (
            "A hyena's grin, a hunter's nose, and the old pull of the pack."
        ),
    },
}


RACES_ENRICHED["ettin"] = {
    "name": "Ettin",
    "quest_only": False,
    "height_cm": 330,
    "weight_kg": 540,
    "description": (
        "Ettins are two-headed giants from the Twin Cairns of Frostmere. They are strong and hardy, but heavy "
        "and clumsy on their feet. Their two broad heads give enemies an easier target."
    ),
    "perk": {
        "name": "Two Heads",
        "summary": "An Ettin can wear a helmet on each head and receives the bonuses of both.",
        "tags": ["helmets", "two heads"],
        "strengths": ["Wears two helmets", "Strong and hardy"],
        "weaknesses": ["Clumsy", "Larger target for head criticals", "Cannot join Ashen Fist or Mage"],
    },
    "homeland": "The Twin Cairns, west of the Frostbitten Pine Edge on Frostmere.",
    "reincarnation": "Two voices wake at once, and neither agrees on who woke first.",
}


def get_enriched(key):
    """Return the enriched entry for a race key (lowercase), or None."""
    return RACES_ENRICHED.get((key or "").strip().lower())
