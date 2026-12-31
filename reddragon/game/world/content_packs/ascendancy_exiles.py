"""
HOLM content and logic pack: Exiled Monarch Islands, Sovereign Brands, and Dynasties.

Isolated pack. It imports nothing from Evennia and nothing from the live world
modules, so it can be loaded, tested, and reviewed on its own. The seven
Sovereign keys mirror world.dm_persona.PERSONA_ORDER exactly:
butcher, starseed, bureaucrat, jester, astronomer, warlord, gossip.

Canon covered (DESIGN_VISION.md sections 25.1 to 25.3):
  1. The six Monarchs who do not hold the Sovereign Throne are banished to
     outer holms, each with a stronghold, an Exile Envoy, and two Kingmaker
     Intrigue Quests that shift Ascendancy Odds for the next reboot.
  2. Persistent Sovereign Brands: one Brand at a time, Royal Favor or the
     Traitor's Mark after a reboot, and the Double Agent betrayal.
  3. Multi-reboot Dynasties and the Tyrant's Spiral, plus each Monarch's
     Ruling Agenda and Mass Extinction Event.

All lengths are metric. No em dashes or en dashes appear anywhere in this file.
"""

import copy

MONARCH_KEYS = (
    "butcher",
    "starseed",
    "bureaucrat",
    "jester",
    "astronomer",
    "warlord",
    "gossip",
)

MONARCH_NAMES = {
    "butcher": "King Aldric",
    "starseed": "Queen Maren",
    "bureaucrat": "President Halden",
    "jester": "Lord Torin",
    "astronomer": "Emperor Vorik",
    "warlord": "Dictator Kael",
    "gossip": "Countess Vespera",
}

MONARCH_TITLES = {
    "butcher": "Sovereign King of Gore and the Red Ledger",
    "starseed": "Sovereign Queen of Lavender, Quartz, and Stray Hounds",
    "bureaucrat": "Grand Vizier of Form, Seal, and Triplicate Order",
    "jester": "Sovereign Monarch of Palindromes and Crooked Rules",
    "astronomer": "Sovereign Queen of the Silver Orbits and Celestial Silence",
    "warlord": "Sovereign King of Might, Conquest, and Iron Discipline",
    "gossip": "Sovereign Queen of Whispers, Rumour, and Velvet Scandal",
}

ENCLOSURES = ("open", "tight", "confined")
NOISE_LEVELS = ("quiet", "moderate", "loud", "deafening")
VISIBILITY_LEVELS = ("clear", "dim", "fog", "smoke", "dark")

# Odds tuning. Odds are percentage points and always sum to 100.
BASE_ODDS = 10.0
INCUMBENT_BONUS = 30.0
MIN_ODDS = 1.0
BETRAYAL_ODDS_CRASH = 12.0
LOYALIST_ODDS_GAIN = 5.0

# Double Agent payout.
BETRAYAL_GOLD = 250
BETRAYAL_FAVOR = 3


class AscendancyError(ValueError):
    """Raised when a political action breaks the rules of the Ascendancy."""


def _check_monarch(key):
    if key not in MONARCH_KEYS:
        raise AscendancyError("Unknown Sovereign key: %r" % (key,))
    return key


# ---------------------------------------------------------------------------
# 1. Exile Island Strongholds
# ---------------------------------------------------------------------------

EXILE_ISLANDS = {
    "butcher": {
        "monarch_key": "butcher",
        "island_name": "Marrow Holm",
        "stronghold_name": "The Red Smokehouse",
        "bearing": "northwest of Valenholm, past the seal rocks",
        "rooms": [
            {
                "id": "butcher_landing",
                "name": "The Blood Tide Landing",
                "desc": (
                    "A timber jetty juts forty metres into a cove stained rust red by "
                    "the runoff of the smokehouse above. Gulls scream over floating "
                    "offal, and the surf hammers the pilings hard enough to swallow "
                    "footsteps. Hooks the size of a man's forearm hang from a drying "
                    "frame, each one polished bright by use."
                ),
                "width_m": 40.0,
                "ceiling_m": None,
                "enclosure": "open",
                "noise": "deafening",
                "visibility": "clear",
                "sensory": ["surf roar", "gull cries", "smell of brine and blood"],
            },
            {
                "id": "butcher_hall",
                "name": "The Hall of Hooks",
                "desc": (
                    "The smokehouse hall is a long, low room twelve metres wide, its "
                    "beams black with generations of hickory soot. Sides of salted meat "
                    "hang in rows so dense that a wide swing would catch a carcass "
                    "before it caught a foe. At the far end a butcher block the size of "
                    "a cartwheel serves as the exile court, scarred by a thousand "
                    "cleaver strokes."
                ),
                "width_m": 12.0,
                "ceiling_m": 3.0,
                "enclosure": "tight",
                "noise": "moderate",
                "visibility": "smoke",
                "sensory": ["hickory smoke", "dripping brine", "cleaver on wood"],
            },
            {
                "id": "butcher_cellar",
                "name": "The Brine Cellar",
                "desc": (
                    "Stone steps descend into a cold cellar barely three metres across, "
                    "lined with oak barrels of pickling brine. The air is wet, sour, and "
                    "close, and a single tallow candle gutters in the draught from the "
                    "stair. Ledgers wrapped in oilcloth are stacked beside the barrels, "
                    "each page listing a debt of meat or blood owed to King Aldric."
                ),
                "width_m": 3.0,
                "ceiling_m": 2.2,
                "enclosure": "confined",
                "noise": "quiet",
                "visibility": "dim",
                "sensory": ["sour brine", "cold damp", "candle flicker"],
            },
            {
                "id": "butcher_yard",
                "name": "The Kennel Yard of the Red Pack",
                "desc": (
                    "Behind the smokehouse a walled yard thirty metres across holds the "
                    "Red Pack, lean war hounds bred for King Aldric's return. Their "
                    "handlers drill them with whistles and raw bones, and the smell of "
                    "the yard carries far out to sea. A chalk board on the wall lists "
                    "mercenary companies willing to sail for meat and coin."
                ),
                "width_m": 30.0,
                "ceiling_m": None,
                "enclosure": "open",
                "noise": "loud",
                "visibility": "clear",
                "sensory": ["hounds baying", "whistles", "smell of raw meat"],
            },
        ],
        "envoy": {
            "id": "envoy_butcher",
            "name": "Marta Cleaverhand",
            "title": "Envoy of the Red Ledger",
            "room_id": "butcher_hall",
            "desc": (
                "Marta Cleaverhand is a broad shouldered woman in a blood stiffened "
                "apron, her forearms crosshatched with old scars. She weighs every "
                "visitor the way a butcher weighs a carcass, and she speaks for The "
                "King Aldric with blunt, cheerful menace."
            ),
            "greeting": (
                "Marta wipes her cleaver on her apron. 'King Aldric remembers who "
                "brought him meat and men. Bring him either, and the Red Ledger "
                "writes your name in gold.'"
            ),
        },
        "quests": [
            {
                "id": "butcher_red_pack_muster",
                "title": "Muster the Red Pack",
                "kind": "recruit_army",
                "giver": "envoy_butcher",
                "summary": (
                    "Hire three mercenary kennel companies for King Aldric and bring "
                    "their signed contracts to the Hall of Hooks."
                ),
                "steps": [
                    "Read the chalk board in the Kennel Yard of the Red Pack.",
                    "Pay or fight the kennel captains until three companies sign.",
                    "Deliver the contracts to Marta Cleaverhand.",
                ],
                "odds_delta": 6.0,
                "brand_offered": "butcher",
            },
            {
                "id": "butcher_meat_barge",
                "title": "Sink the Tithe Barge",
                "kind": "sabotage_tax_convoy",
                "giver": "envoy_butcher",
                "summary": (
                    "Slip aboard the Crown's tithe barge on its night run to Valenholm "
                    "and scuttle its hold, starving the sitting Monarch's kitchens."
                ),
                "steps": [
                    "Learn the barge schedule from the Blood Tide Landing smugglers.",
                    "Board the barge under cover of the surf roar.",
                    "Open the sea cocks and escape before the hold floods.",
                ],
                "odds_delta": 5.0,
                "brand_offered": "butcher",
            },
        ],
    },
    "starseed": {
        "monarch_key": "starseed",
        "island_name": "Lavender Holm",
        "stronghold_name": "The Quartz Sanctuary",
        "bearing": "west of Valenholm, where the warm current turns",
        "rooms": [
            {
                "id": "starseed_beach",
                "name": "The Spiral Pebble Beach",
                "desc": (
                    "Pale quartz pebbles cover a crescent beach sixty metres wide, "
                    "raked into spirals that nobody admits to tending. Warm wind "
                    "carries lavender and salt, and stray hounds doze in the sun "
                    "between the spirals, lifting their heads at every new arrival. "
                    "A path of flat stones climbs toward a domed sanctuary on the hill."
                ),
                "width_m": 60.0,
                "ceiling_m": None,
                "enclosure": "open",
                "noise": "moderate",
                "visibility": "clear",
                "sensory": ["warm wind", "lavender scent", "soft surf"],
            },
            {
                "id": "starseed_dome",
                "name": "The Amethyst Dome",
                "desc": (
                    "The sanctuary dome is twenty metres across, its ceiling a lattice "
                    "of quartz panes that breaks daylight into violet ribbons. Cushions "
                    "of unbleached linen ring a shallow pool, and brass singing bowls "
                    "hum faintly even when nobody touches them. Queen Maren's exile "
                    "court meets here, barefoot, over endless pots of chamomile."
                ),
                "width_m": 20.0,
                "ceiling_m": 9.0,
                "enclosure": "open",
                "noise": "quiet",
                "visibility": "clear",
                "sensory": ["humming bowls", "chamomile steam", "violet light"],
            },
            {
                "id": "starseed_grotto",
                "name": "The Whispering Crystal Grotto",
                "desc": (
                    "A narrow grotto four metres wide winds beneath the sanctuary, its "
                    "walls furred with rose quartz. Sea mist drifts in through cracks "
                    "and softens every outline, so visitors navigate by the faint chime "
                    "of crystals brushing one another. Pilgrims leave folded wishes in "
                    "the niches, and some of those wishes name the next Crown."
                ),
                "width_m": 4.0,
                "ceiling_m": 2.5,
                "enclosure": "tight",
                "noise": "quiet",
                "visibility": "fog",
                "sensory": ["sea mist", "crystal chimes", "cool stone"],
            },
        ],
        "envoy": {
            "id": "envoy_starseed",
            "name": "Brother Fennel",
            "title": "Keeper of the Sanctuary Hounds",
            "room_id": "starseed_dome",
            "desc": (
                "Brother Fennel wears hemp robes and a necklace of polished quartz, "
                "and three grey hounds follow him everywhere. He smiles with patient "
                "serenity and speaks of alignment, abundance, and the unfortunate "
                "need to remove whoever currently sits on the Throne."
            ),
            "greeting": (
                "Brother Fennel offers you tea. 'Queen Maren senses a generous aura "
                "about you. Help the hounds, help the Queen, and the universe will "
                "remember your kindness.'"
            ),
        },
        "quests": [
            {
                "id": "starseed_hound_haven",
                "title": "Haven for the Stray Hounds",
                "kind": "recruit_army",
                "giver": "envoy_starseed",
                "summary": (
                    "Smuggle Valenholm's stray hounds and their handlers out to Lavender "
                    "Holm, where they become Queen Maren's loyal pack guard."
                ),
                "steps": [
                    "Befriend the stray packs in the alleys of Valenholm.",
                    "Arrange passage with a sympathetic fishing boat.",
                    "Land the hounds safely on the Spiral Pebble Beach.",
                ],
                "odds_delta": 5.0,
                "brand_offered": "starseed",
            },
            {
                "id": "starseed_harbour_blessing",
                "title": "Blessings for the Harbourmasters",
                "kind": "bribe_harbourmasters",
                "giver": "envoy_starseed",
                "summary": (
                    "Deliver quartz charms and pouches of silver to three Valenholm "
                    "harbourmasters so their berths quietly favour Queen Maren ships."
                ),
                "steps": [
                    "Collect the charged charms from the Amethyst Dome.",
                    "Visit three harbourmasters without alerting the harbour watch.",
                    "Report the promised berths to Brother Fennel.",
                ],
                "odds_delta": 4.0,
                "brand_offered": "starseed",
            },
        ],
    },
    "bureaucrat": {
        "monarch_key": "bureaucrat",
        "island_name": "Ledger Holm",
        "stronghold_name": "The Triplicate Archive",
        "bearing": "north of Valenholm, behind the grey skerries",
        "rooms": [
            {
                "id": "bureaucrat_quay",
                "name": "The Stamped Quay",
                "desc": (
                    "Every crate on this granite quay carries a wax seal and a numbered "
                    "tag, stacked in rows as straight as ruled lines. Clerks with "
                    "clipboards check each arrival against a manifest, and the scratch "
                    "of quills competes with the slap of water on stone. A brass sign "
                    "reminds visitors that unregistered weapons must be declared."
                ),
                "width_m": 35.0,
                "ceiling_m": None,
                "enclosure": "open",
                "noise": "moderate",
                "visibility": "clear",
                "sensory": ["quills scratching", "water on stone", "smell of ink"],
            },
            {
                "id": "bureaucrat_stacks",
                "name": "The Endless Stacks",
                "desc": (
                    "Shelves of beige ledgers rise six metres to the ceiling of the "
                    "archive, separated by aisles barely two metres wide. Rolling "
                    "ladders creak along brass rails, and dust hangs in the lamplight "
                    "like pale smoke. Somewhere deep in the stacks a clerk is still "
                    "filing appeals from President Halden's last reign."
                ),
                "width_m": 2.0,
                "ceiling_m": 6.0,
                "enclosure": "tight",
                "noise": "quiet",
                "visibility": "dim",
                "sensory": ["dust", "creaking ladders", "rustle of paper"],
            },
            {
                "id": "bureaucrat_vault",
                "name": "The Seal Vault",
                "desc": (
                    "Behind an iron door sits a square vault three metres on each side, "
                    "its shelves holding rubber stamps, brass seals, and ribboned writs "
                    "in locked glass cases. The air is dry and smells of sealing wax. "
                    "A single hooded lamp lights the central table, where blank decrees "
                    "wait for a signature that exile has denied them."
                ),
                "width_m": 3.0,
                "ceiling_m": 2.4,
                "enclosure": "confined",
                "noise": "quiet",
                "visibility": "dim",
                "sensory": ["sealing wax", "dry air", "ticking clock"],
            },
            {
                "id": "bureaucrat_office",
                "name": "The Office of Pending Appeals",
                "desc": (
                    "A tidy office ten metres wide holds a mahogany desk, two hard "
                    "chairs, and a queue rope that nobody has moved in months. Framed "
                    "ordinances cover the walls, each stamped in triplicate. The window "
                    "looks south toward Valenholm, and the telescope beside it is always "
                    "pointed at the Citadel."
                ),
                "width_m": 10.0,
                "ceiling_m": 3.5,
                "enclosure": "open",
                "noise": "quiet",
                "visibility": "clear",
                "sensory": ["ticking clock", "smell of ink", "distant gulls"],
            },
        ],
        "envoy": {
            "id": "envoy_bureaucrat",
            "name": "Clerk Adjutant Pell",
            "title": "Adjutant of Pending Appeals",
            "room_id": "bureaucrat_office",
            "desc": (
                "Clerk Adjutant Pell is thin, precise, and dressed in a grey coat with "
                "ink stained cuffs. He records every conversation in shorthand and "
                "treats loyalty as a contract with clearly stated penalties."
            ),
            "greeting": (
                "Pell looks up from his ledger. 'State your business, your name, and "
                "your allegiance. The Grand Vizier rewards useful service, and he "
                "audits everyone eventually.'"
            ),
        },
        "quests": [
            {
                "id": "bureaucrat_royal_seal",
                "title": "The Missing Royal Seal",
                "kind": "steal_royal_seal",
                "giver": "envoy_bureaucrat",
                "summary": (
                    "Steal the sitting Monarch's royal seal from the Citadel chancery "
                    "so President Halden can stamp his own decrees as lawful."
                ),
                "steps": [
                    "Obtain a forged chancery pass from the Seal Vault.",
                    "Enter the Citadel chancery during the night watch.",
                    "Carry the royal seal back to Clerk Adjutant Pell.",
                ],
                "odds_delta": 7.0,
                "brand_offered": "bureaucrat",
            },
            {
                "id": "bureaucrat_tax_convoy",
                "title": "Audit the Tax Convoy",
                "kind": "sabotage_tax_convoy",
                "giver": "envoy_bureaucrat",
                "summary": (
                    "Intercept the Crown's tax convoy on the coast road and replace "
                    "its strongboxes with sealed crates of worthless receipts."
                ),
                "steps": [
                    "Learn the convoy route from the Stamped Quay clerks.",
                    "Ambush or bribe the convoy escort.",
                    "Swap the strongboxes and hide the silver.",
                ],
                "odds_delta": 5.0,
                "brand_offered": "bureaucrat",
            },
        ],
    },
    "jester": {
        "monarch_key": "jester",
        "island_name": "Motley Holm",
        "stronghold_name": "The Crooked Pavilion",
        "bearing": "southwest of Valenholm, where the currents spin",
        "rooms": [
            {
                "id": "jester_pier",
                "name": "The Upside Down Pier",
                "desc": (
                    "Painted boards lead from the water to a pier whose railings are "
                    "fixed to the underside and whose lanterns hang upward from the "
                    "planks. Bells jingle somewhere out of sight, and painted dice the "
                    "size of barrels serve as bollards. Visitors often find their own "
                    "pockets jingling before they reach the shore."
                ),
                "width_m": 25.0,
                "ceiling_m": None,
                "enclosure": "open",
                "noise": "loud",
                "visibility": "clear",
                "sensory": ["jingling bells", "laughter", "creaking boards"],
            },
            {
                "id": "jester_tent",
                "name": "The Pavilion of Crooked Mirrors",
                "desc": (
                    "Inside the striped pavilion, eighteen metres across, warped mirrors "
                    "line the canvas walls and throw back bent reflections of everyone "
                    "who enters. A trapeze hangs from the centre pole, and confetti "
                    "drifts down whenever the wind catches the roof. Lord Torin's exile "
                    "court performs here, and every performance hides a plot."
                ),
                "width_m": 18.0,
                "ceiling_m": 8.0,
                "enclosure": "open",
                "noise": "loud",
                "visibility": "clear",
                "sensory": ["laughter", "bells", "rustling canvas"],
            },
            {
                "id": "jester_maze",
                "name": "The Palindrome Maze",
                "desc": (
                    "Hedge walls two metres apart twist through a maze whose every path "
                    "reads the same forward and back. Evening fog settles between the "
                    "hedges and turns the painted signposts into pale blurs. Somewhere "
                    "in the centre a laughing voice offers riddles, and wrong answers "
                    "send the hedges rustling closer."
                ),
                "width_m": 2.0,
                "ceiling_m": None,
                "enclosure": "tight",
                "noise": "moderate",
                "visibility": "fog",
                "sensory": ["evening fog", "rustling hedges", "distant laughter"],
            },
        ],
        "envoy": {
            "id": "envoy_jester",
            "name": "Tuppence the Tumbler",
            "title": "Herald of Crooked Rules",
            "room_id": "jester_tent",
            "desc": (
                "Tuppence the Tumbler is a wiry acrobat in patched motley, with bells "
                "sewn to every seam. She walks on her hands as often as she walks upright and "
                "answers serious questions with riddles that turn out to be orders."
            ),
            "greeting": (
                "Tuppence flips upright and bows. 'Step right up! Lord Torin needs "
                "clever hands and crooked hearts. Win a wager, lose a throne, it is "
                "all the same game.'"
            ),
        },
        "quests": [
            {
                "id": "jester_carnival_company",
                "title": "Hire the Carnival Company",
                "kind": "recruit_army",
                "giver": "envoy_jester",
                "summary": (
                    "Win over a travelling carnival of knife throwers, tumblers, and "
                    "illusionists, and sign them as Lord Torin's secret army."
                ),
                "steps": [
                    "Beat the carnival master at a rigged wager.",
                    "Survive the knife throwers' initiation act.",
                    "Bring the signed troupe charter to Tuppence the Tumbler.",
                ],
                "odds_delta": 5.0,
                "brand_offered": "jester",
            },
            {
                "id": "jester_crooked_decree",
                "title": "The Crooked Decree",
                "kind": "steal_royal_seal",
                "giver": "envoy_jester",
                "summary": (
                    "Swap the sitting Monarch's next public decree for a palindrome "
                    "forgery, making the Crown a laughing stock across Valenholm."
                ),
                "steps": [
                    "Copy the royal seal in the Pavilion of Crooked Mirrors.",
                    "Slip into the town crier's office before dawn.",
                    "Replace the decree and leave before the reading.",
                ],
                "odds_delta": 6.0,
                "brand_offered": "jester",
            },
        ],
    },
    "astronomer": {
        "monarch_key": "astronomer",
        "island_name": "Orrey Holm",
        "stronghold_name": "The Silent Observatory",
        "bearing": "east of Valenholm, under the clearest night sky",
        "rooms": [
            {
                "id": "astronomer_stair",
                "name": "The Moon Stair",
                "desc": (
                    "A stair of pale basalt climbs the cliff from a narrow cove, three "
                    "hundred steps lit only by the three moons. The wind is cold and "
                    "steady, and the sea below is a black sheet flecked with silver. "
                    "Carved into every tenth step is a date of an eclipse long past."
                ),
                "width_m": 3.0,
                "ceiling_m": None,
                "enclosure": "tight",
                "noise": "moderate",
                "visibility": "dim",
                "sensory": ["cold wind", "distant surf", "moonlight"],
            },
            {
                "id": "astronomer_dome",
                "name": "The Dome of Three Moons",
                "desc": (
                    "The observatory dome is twenty five metres across, open at the top "
                    "to the night sky through a bronze oculus. Three clockwork orreries "
                    "turn in silence around a central dais, their brass rings catching "
                    "moonlight. Emperor Vorik keeps her exile court here, speaking "
                    "rarely and watching everything."
                ),
                "width_m": 25.0,
                "ceiling_m": 14.0,
                "enclosure": "open",
                "noise": "quiet",
                "visibility": "dim",
                "sensory": ["silent clockwork", "cold air", "moonlight"],
            },
            {
                "id": "astronomer_archive",
                "name": "The Ephemeris Archive",
                "desc": (
                    "Below the dome, a round chamber eight metres wide stores star "
                    "charts in cedar drawers stacked to the ceiling. The darkness is "
                    "nearly complete, broken only by faint phosphorescent ink on the "
                    "chart labels. Every chart marks not only the moons but the rise "
                    "and fall of Crowns."
                ),
                "width_m": 8.0,
                "ceiling_m": 3.0,
                "enclosure": "confined",
                "noise": "quiet",
                "visibility": "dark",
                "sensory": ["cedar scent", "darkness", "faint phosphorescence"],
            },
        ],
        "envoy": {
            "id": "envoy_astronomer",
            "name": "Sister Vesper",
            "title": "Warden of the Ephemeris",
            "room_id": "astronomer_dome",
            "desc": (
                "Sister Vesper wears indigo robes stitched with silver star charts and "
                "carries a brass astrolabe on a chain. She speaks softly, measures "
                "visitors against the charts, and never repeats herself."
            ),
            "greeting": (
                "Sister Vesper inclines her head. 'The moons have marked your arrival. "
                "Emperor Vorik has use for patient hands. Serve the orbits, and the "
                "orbits will serve you.'"
            ),
        },
        "quests": [
            {
                "id": "astronomer_eclipse_omen",
                "title": "The Eclipse Omen",
                "kind": "spread_omen",
                "giver": "envoy_astronomer",
                "summary": (
                    "Place silver omen tablets in Valenholm's taverns foretelling that "
                    "the next Crown belongs to Emperor Vorik, swaying the rumour."
                ),
                "steps": [
                    "Collect the omen tablets from the Ephemeris Archive.",
                    "Leave a tablet in three taverns without being seen.",
                    "Return to Sister Vesper once the rumour spreads.",
                ],
                "odds_delta": 4.0,
                "brand_offered": "astronomer",
            },
            {
                "id": "astronomer_star_charts",
                "title": "Theft of the Tide Charts",
                "kind": "steal_royal_seal",
                "giver": "envoy_astronomer",
                "summary": (
                    "Steal the Crown's sealed tide charts from the Valenholm harbour "
                    "office so only Emperor Vorik's navigators know the safe routes."
                ),
                "steps": [
                    "Watch the harbour office to learn the clerk's rounds.",
                    "Enter through the roof under a moonless sky.",
                    "Bring the sealed charts to the Dome of Three Moons.",
                ],
                "odds_delta": 6.0,
                "brand_offered": "astronomer",
            },
        ],
    },
    "warlord": {
        "monarch_key": "warlord",
        "island_name": "Iron Holm",
        "stronghold_name": "The Blackened Bastion",
        "bearing": "southeast of Valenholm, on the stormward rocks",
        "rooms": [
            {
                "id": "warlord_gate",
                "name": "The Stormward Gate",
                "desc": (
                    "A gatehouse of black basalt guards the only landing on the stormward "
                    "rocks, its iron portcullis raised just high enough for a soldier to "
                    "pass. Waves break against the rocks below with a boom that shakes "
                    "the stones. Drill sergeants bark orders in the yard beyond, and "
                    "every visitor is sized up as a recruit or a spy."
                ),
                "width_m": 6.0,
                "ceiling_m": 5.0,
                "enclosure": "tight",
                "noise": "deafening",
                "visibility": "clear",
                "sensory": ["waves booming", "barked orders", "salt spray"],
            },
            {
                "id": "warlord_yard",
                "name": "The Drill Yard",
                "desc": (
                    "The drill yard is a square of packed earth fifty metres across, "
                    "ringed by racks of spears and wooden practice posts scarred by "
                    "countless blows. Recruits march in tight ranks while iron braziers "
                    "burn pitch at each corner. Captured banners from old campaigns "
                    "hang from the walls, waiting for Dictator Kael's return."
                ),
                "width_m": 50.0,
                "ceiling_m": None,
                "enclosure": "open",
                "noise": "loud",
                "visibility": "smoke",
                "sensory": ["marching boots", "pitch smoke", "clashing wood"],
            },
            {
                "id": "warlord_war_room",
                "name": "The War Table Chamber",
                "desc": (
                    "A stone chamber fourteen metres wide holds a great oak table carved "
                    "with the map of the whole archipelago. Iron figurines mark fleets, "
                    "garrisons, and the Citadel itself. Braziers light the room in a "
                    "red glow, and the walls are hung with campaign maps annotated in "
                    "a hard, angular hand."
                ),
                "width_m": 14.0,
                "ceiling_m": 4.0,
                "enclosure": "open",
                "noise": "moderate",
                "visibility": "dim",
                "sensory": ["brazier crackle", "smell of pitch", "iron scrape"],
            },
            {
                "id": "warlord_armoury",
                "name": "The Sunken Armoury",
                "desc": (
                    "A passage barely two metres wide descends to an armoury cut into "
                    "the rock below the bastion. Racks of blades, shields, and blackened "
                    "plate fill the narrow aisles, and the air is thick with oil and "
                    "rust. Torches burn low here, leaving the far racks in darkness."
                ),
                "width_m": 2.0,
                "ceiling_m": 2.3,
                "enclosure": "confined",
                "noise": "quiet",
                "visibility": "dark",
                "sensory": ["weapon oil", "rust", "low torches"],
            },
        ],
        "envoy": {
            "id": "envoy_warlord",
            "name": "Captain Harrow Vane",
            "title": "Marshal of the Exile Garrison",
            "room_id": "warlord_war_room",
            "desc": (
                "Captain Harrow Vane is a scarred veteran in blackened half plate, "
                "missing two fingers from his left hand. He speaks in short commands "
                "and judges everyone by whether they stand straight."
            ),
            "greeting": (
                "Captain Vane looks you over. 'Dictator Kael needs soldiers, steel, and "
                "nerve. Prove you have one of them, and the garrison will remember "
                "your name when the banners rise again.'"
            ),
        },
        "quests": [
            {
                "id": "warlord_iron_company",
                "title": "Raise the Iron Company",
                "kind": "recruit_army",
                "giver": "envoy_warlord",
                "summary": (
                    "Recruit a company of discharged garrison veterans from the Valenholm "
                    "docks and bring them to the Drill Yard on Iron Holm."
                ),
                "steps": [
                    "Find the discharged veterans in the dockside taverns.",
                    "Win their respect in a duel or a contest of strength.",
                    "Escort the company to Captain Harrow Vane.",
                ],
                "odds_delta": 7.0,
                "brand_offered": "warlord",
            },
            {
                "id": "warlord_armoury_raid",
                "title": "Raid the Crown Armoury",
                "kind": "sabotage_tax_convoy",
                "giver": "envoy_warlord",
                "summary": (
                    "Raid the Crown's armoury convoy as it leaves Valenholm and carry "
                    "its steel back to the Sunken Armoury."
                ),
                "steps": [
                    "Scout the convoy route from the Stormward Gate.",
                    "Ambush the escort at the coastal ford.",
                    "Load the steel onto a waiting longboat.",
                ],
                "odds_delta": 6.0,
                "brand_offered": "warlord",
            },
        ],
    },
    "gossip": {
        "monarch_key": "gossip",
        "island_name": "Whisper Holm",
        "stronghold_name": "The Velvet Parlour",
        "bearing": "south of Valenholm, hidden by morning fog",
        "rooms": [
            {
                "id": "gossip_cove",
                "name": "The Fogbound Cove",
                "desc": (
                    "Morning fog lies thick over a sheltered cove, hiding the small "
                    "boats that slip in and out with letters and secrets. Voices carry "
                    "strangely across the water, and it is hard to tell who is speaking "
                    "or how close they are. Lanterns glow faintly along a path that "
                    "climbs to a shuttered house on the bluff."
                ),
                "width_m": 45.0,
                "ceiling_m": None,
                "enclosure": "open",
                "noise": "quiet",
                "visibility": "fog",
                "sensory": ["morning fog", "muffled voices", "lapping water"],
            },
            {
                "id": "gossip_parlour",
                "name": "The Parlour of Velvet Scandal",
                "desc": (
                    "The parlour is sixteen metres wide, hung with velvet curtains and "
                    "lit by rose tinted lamps. Silk bolsters surround low tables where "
                    "guests trade rumours over sweet wine. Silver speaking tubes run "
                    "along the ceiling and down the walls, carrying whispers from "
                    "every corner of the house."
                ),
                "width_m": 16.0,
                "ceiling_m": 4.0,
                "enclosure": "open",
                "noise": "moderate",
                "visibility": "dim",
                "sensory": ["whispered voices", "rose perfume", "clinking glasses"],
            },
            {
                "id": "gossip_listening",
                "name": "The Listening Gallery",
                "desc": (
                    "A gallery barely two metres wide runs behind the parlour walls, "
                    "lined with the open ends of dozens of speaking tubes. Listeners "
                    "sit on narrow stools with notebooks, recording every word from "
                    "the rooms beyond. The gallery is dim and hushed, and a careless "
                    "cough can betray the listener to the listened."
                ),
                "width_m": 2.0,
                "ceiling_m": 2.4,
                "enclosure": "confined",
                "noise": "quiet",
                "visibility": "dim",
                "sensory": ["whispers in tubes", "scratching pens", "hush"],
            },
        ],
        "envoy": {
            "id": "envoy_gossip",
            "name": "Madame Lisette Quill",
            "title": "Mistress of the Speaking Tubes",
            "room_id": "gossip_parlour",
            "desc": (
                "Madame Lisette Quill wears a plum silk gown and carries a lacquered "
                "fan painted with tiny portraits. She knows something embarrassing "
                "about nearly everyone, and she lets visitors guess how much."
            ),
            "greeting": (
                "Madame Quill lowers her fan. 'Darling, I already know why you came. "
                "Countess Vespera rewards those who bring her secrets, and she never "
                "forgets those who bring them to someone else.'"
            ),
        },
        "quests": [
            {
                "id": "gossip_scandal_broadsheets",
                "title": "The Scandal Broadsheets",
                "kind": "spread_omen",
                "giver": "envoy_gossip",
                "summary": (
                    "Print and distribute broadsheets exposing the sitting Monarch's "
                    "secrets, turning tavern talk across Valenholm against the Crown."
                ),
                "steps": [
                    "Gather three secrets from the Listening Gallery.",
                    "Run the press in the cellar of the Velvet Parlour.",
                    "Leave broadsheets in the Valenholm taverns overnight.",
                ],
                "odds_delta": 5.0,
                "brand_offered": "gossip",
            },
            {
                "id": "gossip_harbour_secrets",
                "title": "Secrets for the Harbourmasters",
                "kind": "bribe_harbourmasters",
                "giver": "envoy_gossip",
                "summary": (
                    "Trade compromising letters to three harbourmasters in exchange "
                    "for quiet berths and sealed lips for Countess Vespera couriers."
                ),
                "steps": [
                    "Collect the sealed letters from Madame Lisette Quill.",
                    "Deliver each letter in private.",
                    "Return with the harbourmasters' promises.",
                ],
                "odds_delta": 5.0,
                "brand_offered": "gossip",
            },
        ],
    },
}


def exiled_monarchs(sitting_monarch_key):
    """Return the six Monarch keys banished to outer holms this reboot."""
    _check_monarch(sitting_monarch_key)
    return [k for k in MONARCH_KEYS if k != sitting_monarch_key]


def exile_islands_for(sitting_monarch_key):
    """Return island records for the six exiled Monarchs."""
    return [copy.deepcopy(EXILE_ISLANDS[k]) for k in exiled_monarchs(sitting_monarch_key)]


def all_kingmaker_quests():
    quests = []
    for key in MONARCH_KEYS:
        quests.extend(copy.deepcopy(EXILE_ISLANDS[key]["quests"]))
    return quests


def find_quest(quest_id):
    for key in MONARCH_KEYS:
        for q in EXILE_ISLANDS[key]["quests"]:
            if q["id"] == quest_id:
                return key, copy.deepcopy(q)
    raise AscendancyError("Unknown Kingmaker quest: %r" % (quest_id,))


# ---------------------------------------------------------------------------
# Ascendancy Odds
# ---------------------------------------------------------------------------

def new_odds(sitting_monarch_key):
    """Starting odds for the next Crown. The incumbent starts ahead."""
    _check_monarch(sitting_monarch_key)
    odds = {k: BASE_ODDS for k in MONARCH_KEYS}
    odds[sitting_monarch_key] += INCUMBENT_BONUS
    return _normalize(odds)


def _normalize(odds):
    total = sum(odds.values())
    if total <= 0:
        return {k: 100.0 / len(MONARCH_KEYS) for k in MONARCH_KEYS}
    scaled = {k: odds[k] * 100.0 / total for k in MONARCH_KEYS}
    return {k: round(v, 4) for k, v in scaled.items()}


def shift_odds(odds, monarch_key, delta):
    """Add delta points to one Monarch (never below MIN_ODDS) and renormalize."""
    _check_monarch(monarch_key)
    new = {k: float(odds[k]) for k in MONARCH_KEYS}
    new[monarch_key] = max(MIN_ODDS, new[monarch_key] + float(delta))
    return _normalize(new)


def complete_kingmaker_quest(odds, quest_id, sitting_monarch_key, loyalist=False):
    """
    Finish a Kingmaker Intrigue Quest.

    Aiding the exile raises that exile's odds. Playing Loyalist sabotages the
    plot instead, which raises the sitting Monarch's odds of keeping the Crown.
    """
    exile_key, quest = find_quest(quest_id)
    _check_monarch(sitting_monarch_key)
    if exile_key == sitting_monarch_key:
        raise AscendancyError(
            "%s holds the Throne this reboot and runs no exile plots."
            % MONARCH_NAMES[exile_key]
        )
    if loyalist:
        new = shift_odds(odds, sitting_monarch_key, LOYALIST_ODDS_GAIN)
        return {
            "odds": new,
            "quest_id": quest_id,
            "side": "loyalist",
            "beneficiary": sitting_monarch_key,
            "text": "You sabotage the plot '%s'. %s tightens its grip on the Crown."
            % (quest["title"], MONARCH_NAMES[sitting_monarch_key]),
        }
    new = shift_odds(odds, exile_key, quest["odds_delta"])
    return {
        "odds": new,
        "quest_id": quest_id,
        "side": "exile",
        "beneficiary": exile_key,
        "brand_offered": quest["brand_offered"],
        "text": "You complete '%s'. %s rises in the Ascendancy odds."
        % (quest["title"], MONARCH_NAMES[exile_key]),
    }


# ---------------------------------------------------------------------------
# 2. Persistent Sovereign Brands and the Double Agent
# ---------------------------------------------------------------------------

def new_player_state(name="Adventurer"):
    """Fresh persistent political state for one character."""
    return {
        "name": name,
        "brand": None,
        "brand_scars": [],
        "resentment": {},
        "blood_feuds": [],
        "betrayals": [],
        "gold": 0,
        "crown_favor": {},
        "marks": [],
        "manifest": None,
        "log": [],
    }


def swear_brand(player_state, monarch_key):
    """
    Swear to one Sovereign. Only one Brand is held at a time.

    Swearing to a rival burns and scars over the previous Brand, and the jilted
    Monarch's resentment grows by one.
    """
    _check_monarch(monarch_key)
    previous = player_state.get("brand")
    if previous == monarch_key:
        return {
            "changed": False,
            "brand": monarch_key,
            "scarred": None,
            "text": "You already bear the Sovereign Brand of %s." % MONARCH_NAMES[monarch_key],
        }
    scarred = None
    if previous:
        scarred = previous
        player_state.setdefault("brand_scars", []).append(previous)
        res = player_state.setdefault("resentment", {})
        res[previous] = int(res.get(previous, 0)) + 1
    player_state["brand"] = monarch_key
    if scarred:
        text = (
            "The Brand of %s burns and scars over as the Sovereign Brand of %s "
            "sears into your skin. %s will remember the slight."
            % (MONARCH_NAMES[scarred], MONARCH_NAMES[monarch_key], MONARCH_NAMES[scarred])
        )
    else:
        text = "The Sovereign Brand of %s sears into your skin." % MONARCH_NAMES[monarch_key]
    player_state.setdefault("log", []).append(text)
    return {"changed": True, "brand": monarch_key, "scarred": scarred, "text": text}


ROYAL_FAVOR_PERKS = {
    "butcher": ["tax immunity on meat and blade trade", "access to the Red Ledger Vault", "King Aldric Patron quests"],
    "starseed": ["tax immunity on herbs and tonics", "access to the Quartz Vault", "Queen Maren Patron quests"],
    "bureaucrat": ["full tax immunity", "access to the Royal Vaults", "President Halden Patron quests"],
    "jester": ["tax immunity on wagers and trade", "access to the Crooked Vault", "Lord Torin Patron quests"],
    "astronomer": ["tax immunity on charts and foci", "access to the Star Vault", "Emperor Vorik Patron quests"],
    "warlord": ["tax immunity on arms and armour", "access to the Garrison Vault", "Dictator Kael Patron quests"],
    "gossip": ["tax immunity on market stalls", "access to the Whisper Vault", "Countess Vespera Patron quests"],
}

ROYAL_FAVOR_COMMON = [
    "private island port berths",
    "Citadel Guard backup when attacked in Valenholm",
]


def royal_favor_perks(monarch_key):
    """Political and economic perks only. Never raw combat or PvP damage."""
    _check_monarch(monarch_key)
    return list(ROYAL_FAVOR_PERKS[monarch_key]) + list(ROYAL_FAVOR_COMMON)


def evaluate_reboot_transition(player_state, new_monarch_key, brand_discovered=False):
    """
    Resolve a character's Brand when a new reboot crowns new_monarch_key.

    Royal Favor: the Brand matches the new Monarch.
    Blood Feud: the new Monarch was betrayed by this character as a Double Agent.
    Traitor's Mark: the Brand backs a rival, or guards discovered a rebel Brand.
    """
    _check_monarch(new_monarch_key)
    brand = player_state.get("brand")
    feuds = player_state.get("blood_feuds", [])
    result = {
        "new_monarch": new_monarch_key,
        "brand": brand,
        "outcome": "neutral",
        "perks": [],
        "consequences": [],
        "tax_multiplier": 1.0,
        "text": "",
    }

    if new_monarch_key in feuds:
        result["outcome"] = "blood_feud"
        result["tax_multiplier"] = 2.0
        result["consequences"] = [
            "Blood Feud: %s remembers your betrayal" % MONARCH_NAMES[new_monarch_key],
            "double taxes on every purchase",
            "royal bounty hunters hunt you across the archipelago",
            "exile agents ambush you on sight",
        ]
        if "blood_feud" not in player_state.setdefault("marks", []):
            player_state["marks"].append("blood_feud")
        result["text"] = (
            "%s takes the Crown and remembers that you sold its secrets. "
            "A lasting Blood Feud begins." % MONARCH_NAMES[new_monarch_key]
        )
        return result

    if brand is None:
        result["text"] = "You bear no Sovereign Brand. The new reign treats you as a stranger."
        return result

    if brand == new_monarch_key and not brand_discovered:
        result["outcome"] = "royal_favor"
        result["perks"] = royal_favor_perks(new_monarch_key)
        result["tax_multiplier"] = 0.0
        favor = player_state.setdefault("crown_favor", {})
        favor[new_monarch_key] = int(favor.get(new_monarch_key, 0)) + 1
        result["text"] = (
            "%s is crowned, and your Sovereign Brand marks you as Royal Favored."
            % MONARCH_NAMES[new_monarch_key]
        )
        return result

    result["outcome"] = "traitors_mark"
    result["tax_multiplier"] = 1.5
    result["consequences"] = [
        "Traitor's Mark",
        "taxes raised by half",
        "bounty hunters posted at the city gates",
        "outlaw status in Valenholm unless disguised",
    ]
    if "traitors_mark" not in player_state.setdefault("marks", []):
        player_state["marks"].append("traitors_mark")
    if brand == new_monarch_key and brand_discovered:
        result["text"] = (
            "Your Brand matches the Crown, but the guards already caught you "
            "wearing it while it was a rebel mark. The suspicion sticks."
        )
    else:
        result["text"] = (
            "%s is crowned, and your Brand of %s marks you as a Traitor."
            % (MONARCH_NAMES[new_monarch_key], MONARCH_NAMES[brand])
        )
    return result


def inspect_brand(player_state, sitting_monarch_key):
    """Main island guard inspection. A rebel Brand is spotted and marked."""
    _check_monarch(sitting_monarch_key)
    brand = player_state.get("brand")
    if brand is None or brand == sitting_monarch_key:
        return {"caught": False, "text": "The guards wave you through."}
    if "traitors_mark" not in player_state.setdefault("marks", []):
        player_state["marks"].append("traitors_mark")
    player_state["brand_discovered"] = True
    return {
        "caught": True,
        "text": "A guard spots the Brand of %s under your sleeve. You are marked a Traitor."
        % MONARCH_NAMES[brand],
    }


def receive_manifest(player_state, exile_key, sitting_monarch_key):
    """Helping an exile's plot can hand the player its secret manifest."""
    _check_monarch(exile_key)
    _check_monarch(sitting_monarch_key)
    if exile_key == sitting_monarch_key:
        raise AscendancyError("The sitting Monarch is not in exile.")
    player_state["manifest"] = exile_key
    return {"manifest": exile_key, "text": "You carry the secret manifest of %s." % MONARCH_NAMES[exile_key]}


def betray_exile(player_state, exile_key, sitting_monarch_key, odds=None):
    """
    The Double Agent: sell an exile's secret manifest to the sitting Monarch.

    Pays instant gold and Crown favor, crashes the exile's odds, and records a
    permanent Blood Feud with that exile.
    """
    _check_monarch(exile_key)
    _check_monarch(sitting_monarch_key)
    if exile_key == sitting_monarch_key:
        raise AscendancyError("You cannot sell out the sitting Monarch as an exile.")
    if player_state.get("manifest") != exile_key:
        raise AscendancyError(
            "You do not carry the secret manifest of %s." % MONARCH_NAMES[exile_key]
        )

    player_state["gold"] = int(player_state.get("gold", 0)) + BETRAYAL_GOLD
    favor = player_state.setdefault("crown_favor", {})
    favor[sitting_monarch_key] = int(favor.get(sitting_monarch_key, 0)) + BETRAYAL_FAVOR
    player_state["manifest"] = None
    player_state.setdefault("betrayals", []).append(
        {"exile": exile_key, "sold_to": sitting_monarch_key}
    )
    if exile_key not in player_state.setdefault("blood_feuds", []):
        player_state["blood_feuds"].append(exile_key)

    lost_brand = None
    if player_state.get("brand") == exile_key:
        player_state.setdefault("brand_scars", []).append(exile_key)
        player_state["brand"] = None
        lost_brand = exile_key

    new_odds = None
    if odds is not None:
        new_odds = shift_odds(odds, exile_key, -BETRAYAL_ODDS_CRASH)
        new_odds = shift_odds(new_odds, sitting_monarch_key, BETRAYAL_ODDS_CRASH / 2.0)

    text = (
        "You sell the manifest of %s to the Spymaster of %s. You receive %d gold "
        "and royal favor, and %s swears a lasting Blood Feud against you."
        % (
            MONARCH_NAMES[exile_key],
            MONARCH_NAMES[sitting_monarch_key],
            BETRAYAL_GOLD,
            MONARCH_NAMES[exile_key],
        )
    )
    player_state.setdefault("log", []).append(text)
    return {
        "gold_gained": BETRAYAL_GOLD,
        "favor_gained": BETRAYAL_FAVOR,
        "blood_feud": exile_key,
        "lost_brand": lost_brand,
        "odds": new_odds,
        "text": text,
    }


# ---------------------------------------------------------------------------
# 3. Ruling Agendas, Mass Extinctions, and the Tyrant's Spiral
# ---------------------------------------------------------------------------

RULING_AGENDAS = {
    "butcher": {
        "agenda": "The Red Tithe",
        "summary": (
            "King Aldric levies a tithe of meat and blood on every household to "
            "fill the smokehouses of the Red Ledger."
        ),
        "tax_multiplier": 1.25,
        "innkeeper_mood": "Innkeepers grumble as the tithe collectors carry off their best cuts.",
        "guard_policy": "Guards seize hidden larders and meat stores from anyone behind on the tithe.",
        "stash_raids": True,
        "mass_extinction": {
            "name": "The Night of Long Knives",
            "summary": (
                "King Aldric orders every stray beast and feral cat in Valenholm "
                "slaughtered to stock the royal smokehouses."
            ),
            "targets": ["stray cats", "feral beasts"],
        },
    },
    "starseed": {
        "agenda": "The Alignment Levy",
        "summary": (
            "Queen Maren taxes iron, blades, and butchers to fund crystal gardens "
            "and public kennels for the stray hounds."
        ),
        "tax_multiplier": 1.15,
        "innkeeper_mood": "Innkeepers sigh over herbal decrees and the rising cost of iron cookware.",
        "guard_policy": "Guards confiscate unblessed blades from travellers who have not paid the levy.",
        "stash_raids": False,
        "mass_extinction": {
            "name": "The Great Unmaking of Iron",
            "summary": (
                "Queen Maren orders the city forges drowned and every war hound "
                "kennel of the old garrisons broken apart."
            ),
            "targets": ["city forges", "garrison war hounds"],
        },
    },
    "bureaucrat": {
        "agenda": "The Grand Archive Project",
        "summary": (
            "President Halden raises taxes across Valenholm to fund a Grand Archive "
            "of every citizen, debt, and deed."
        ),
        "tax_multiplier": 1.5,
        "innkeeper_mood": "Innkeepers are grumpy, squeezed by excise stamps and rising ale duties.",
        "guard_policy": (
            "Guards attack tax dodgers on sight and raid the hidden stashes of "
            "anyone with unpaid assessments."
        ),
        "stash_raids": True,
        "mass_extinction": {
            "name": "The Purge of Unregistered Beasts",
            "summary": (
                "President Halden decrees that every unregistered animal in Valenholm "
                "is contraband, and the catchers empty the alleys."
            ),
            "targets": ["unregistered animals", "alley vermin"],
        },
    },
    "jester": {
        "agenda": "The Crooked Lottery",
        "summary": (
            "Lord Torin funds his carnival court with a mandatory lottery whose "
            "rules change every day."
        ),
        "tax_multiplier": 1.2,
        "innkeeper_mood": "Innkeepers laugh nervously as lottery collectors rewrite the odds at the bar.",
        "guard_policy": "Guards challenge passers by to riddles and fine anyone who answers wrong.",
        "stash_raids": False,
        "mass_extinction": {
            "name": "The Silencing of Songbirds",
            "summary": (
                "Tired of any song but his own bells, Lord Torin orders every "
                "songbird in Valenholm caged or culled."
            ),
            "targets": ["songbirds"],
        },
    },
    "astronomer": {
        "agenda": "The Lantern Tax",
        "summary": (
            "Emperor Vorik taxes lanterns and hearth fires so the night sky over "
            "Valenholm stays dark for her observations."
        ),
        "tax_multiplier": 1.2,
        "innkeeper_mood": "Innkeepers mutter as they dim their lamps and pay for every candle.",
        "guard_policy": "Night watch guards fine anyone carrying an untaxed light after dusk.",
        "stash_raids": False,
        "mass_extinction": {
            "name": "The Eclipse Breach",
            "summary": (
                "Emperor Vorik opens a rift at the height of a triple eclipse and "
                "lets cold star demons loose on the streets of Valenholm."
            ),
            "targets": ["citizens caught outdoors at night"],
            "unleashes_demons": True,
        },
    },
    "warlord": {
        "agenda": "The Iron Conscription",
        "summary": (
            "Dictator Kael raises a war tax and conscripts able citizens to rebuild "
            "the Citadel garrison."
        ),
        "tax_multiplier": 1.35,
        "innkeeper_mood": "Innkeepers scowl as soldiers drink on credit and the war tax bites.",
        "guard_policy": "Guards drag off draft dodgers and search cellars for hidden deserters.",
        "stash_raids": True,
        "mass_extinction": {
            "name": "The Street Dog Cull",
            "summary": (
                "Dictator Kael despises the stray dogs of Valenholm as gutter vermin and "
                "orders the garrison to hunt them all down."
            ),
            "targets": ["street dogs"],
        },
    },
    "gossip": {
        "agenda": "The Whisper Tariff",
        "summary": (
            "Countess Vespera charges a tariff on letters, couriers, and private rooms "
            "to fund her network of listeners."
        ),
        "tax_multiplier": 1.2,
        "innkeeper_mood": "Innkeepers whisper carefully, knowing every private room is taxed and overheard.",
        "guard_policy": "Guards stop couriers and open sealed letters from anyone behind on the tariff.",
        "stash_raids": False,
        "mass_extinction": {
            "name": "The Purge of the Ravens",
            "summary": (
                "Countess Vespera will tolerate no messenger she does not control, and "
                "orders the messenger ravens of Valenholm shot from the rooftops."
            ),
            "targets": ["messenger ravens"],
        },
    },
}

# Merchants of Valenholm and the Monarch each favours (mirrors npc_loyalty.py).
ILLIUM_MERCHANTS = {
    "venue_orla": {"name": "Orla", "shop": "The Drowned Dragon", "favors": "bureaucrat"},
    "sys_blacksmith": {"name": "The Blacksmith", "shop": "The Blacksmith Forge", "favors": "warlord"},
    "sys_weaponsmith": {"name": "The Weaponsmith", "shop": "The Weaponsmith Shop", "favors": "butcher"},
    "sys_apothecary": {"name": "The Apothecary", "shop": "The Apothecary", "favors": "starseed"},
    "sys_shopkeeper": {"name": "The General Store Shopkeeper", "shop": "The General Store", "favors": "gossip"},
    "sys_pawnbroker": {"name": "The Pawnbroker", "shop": "The Pawnbroker", "favors": "jester"},
    "sys_enchanter": {"name": "The Enchanter", "shop": "The Enchanter", "favors": "astronomer"},
    "sys_eqtrader": {"name": "The Equipment Trader", "shop": "The Equipment Trader", "favors": "warlord"},
}

DYNASTY_STAGES = {
    1: "Fresh Crown",
    2: "Entrenched",
    3: "Reign of Terror",
}

BASE_REGICIDE_BOUNTY = 500


def opposing_merchants(monarch_key):
    _check_monarch(monarch_key)
    return [mid for mid, m in ILLIUM_MERCHANTS.items() if m["favors"] != monarch_key]


def evaluate_dynasty_stage(monarch_key, consecutive_reigns):
    """
    Describe the Tyrant's Spiral for a Monarch in its Nth consecutive reign.

    Reign 1: Fresh Crown. Reign 2: Entrenched. Reign 3 and beyond: Reign of
    Terror, where opposing merchants board up in Valenholm and reopen on their
    favoured exile's outer island with smuggled gear and Regicide Bounties.
    """
    _check_monarch(monarch_key)
    reigns = int(consecutive_reigns)
    if reigns < 1:
        raise AscendancyError("consecutive_reigns must be at least 1.")
    stage_no = min(reigns, 3)
    agenda = copy.deepcopy(RULING_AGENDAS[monarch_key])
    result = {
        "monarch_key": monarch_key,
        "consecutive_reigns": reigns,
        "stage": stage_no,
        "stage_name": DYNASTY_STAGES[stage_no],
        "ruling_agenda": agenda,
        "mass_extinction": agenda["mass_extinction"],
        "throne_boss_hp_multiplier": 1.0,
        "throne_boss_level_bonus": 0,
        "loyalist_vault_depth": 1,
        "merchant_status": {},
        "relocated_merchants": [],
        "regicide_bounty": 0,
        "capital_mood": "A new Crown, and the city waits to see what it brings.",
    }

    for mid, m in ILLIUM_MERCHANTS.items():
        if m["favors"] == monarch_key:
            result["merchant_status"][mid] = "delighted"
        else:
            result["merchant_status"][mid] = "normal"

    if stage_no == 2:
        result["throne_boss_hp_multiplier"] = 1.15
        result["throne_boss_level_bonus"] = 2
        result["loyalist_vault_depth"] = 2
        for mid in opposing_merchants(monarch_key):
            result["merchant_status"][mid] = "protest"
        result["capital_mood"] = (
            "The entrenched Crown grows bolder, and opposing merchants cut stock "
            "and hike prices in protest."
        )
    elif stage_no == 3:
        extra = reigns - 3
        result["throne_boss_hp_multiplier"] = round(1.3 + 0.05 * extra, 4)
        result["throne_boss_level_bonus"] = 5 + extra
        result["loyalist_vault_depth"] = 3
        result["regicide_bounty"] = BASE_REGICIDE_BOUNTY * (reigns - 1)
        for mid in opposing_merchants(monarch_key):
            m = ILLIUM_MERCHANTS[mid]
            host = m["favors"]
            result["merchant_status"][mid] = "relocated"
            result["relocated_merchants"].append(
                {
                    "merchant_id": mid,
                    "name": m["name"],
                    "illium_shop": m["shop"],
                    "illium_shop_state": "boarded up",
                    "favors": host,
                    "host_island": EXILE_ISLANDS[host]["island_name"],
                    "host_stronghold": EXILE_ISLANDS[host]["stronghold_name"],
                    "new_role": "black-market vendor",
                    "smuggled_gear": True,
                    "regicide_bounty": result["regicide_bounty"],
                }
            )
        result["capital_mood"] = (
            "A Reign of Terror. Opposing shops in Valenholm are boarded up, and "
            "their owners trade in secret on the outer holms."
        )
    return result


def dynasty_after_transition(previous_monarch_key, previous_reigns, new_monarch_key):
    """Return the consecutive reign count after a reboot crowns new_monarch_key."""
    _check_monarch(new_monarch_key)
    if previous_monarch_key is None:
        return 1
    _check_monarch(previous_monarch_key)
    if previous_monarch_key == new_monarch_key:
        return int(previous_reigns) + 1
    return 1


# ---------------------------------------------------------------------------
# 4. Wave 3 fairness fixes: Crown votes, Sovereign Brand limits,
#    Weight of the Crown, and the 24 hour Empty Chair
# ---------------------------------------------------------------------------

# Bot swarm characters carry no political weight. Only real players vote.
BOT_VOTE_WEIGHT = 0.0
REAL_VOTE_WEIGHT = 1.0


def _voter_is_bot(vote):
    if isinstance(vote, dict):
        if vote.get("is_bot") or vote.get("bot") or vote.get("bot_swarm"):
            return True
        name = str(vote.get("voter", vote.get("name", "")) or "").lower()
        return name.startswith("bot_") or name.startswith("swarm_")
    return False


def _vote_choice(vote):
    if isinstance(vote, dict):
        return vote.get("choice", vote.get("monarch", vote.get("agenda")))
    if isinstance(vote, (list, tuple)) and vote:
        return vote[0]
    return None


def tally_crown_votes(votes, choices=None):
    """Tally Ascendancy Crown or Ruling Agenda votes from real players only.

    Each vote is a dict {"voter": name, "choice": key, "is_bot": bool} or a
    pair (choice, is_bot). Bot swarm characters contribute 0 percent weight,
    so a swarm can never crown a Monarch or set the Ruling Agenda.
    """
    tally = {}
    if choices:
        for c in choices:
            tally[c] = 0.0
    real_votes = 0
    bot_votes = 0
    for vote in votes or ():
        choice = _vote_choice(vote)
        is_bot = _voter_is_bot(vote)
        if isinstance(vote, (list, tuple)) and len(vote) > 1:
            is_bot = is_bot or bool(vote[1])
        if choice is None:
            continue
        if is_bot:
            bot_votes += 1
            tally.setdefault(choice, 0.0)
            tally[choice] += BOT_VOTE_WEIGHT
            continue
        real_votes += 1
        tally.setdefault(choice, 0.0)
        tally[choice] += REAL_VOTE_WEIGHT
    total = sum(tally.values())
    winner = None
    if total > 0:
        best = max(tally.values())
        leaders = sorted(c for c, v in tally.items() if v == best)
        winner = leaders[0] if len(leaders) == 1 else None
    return {
        "tally": tally,
        "real_votes": real_votes,
        "bot_votes_ignored": bot_votes,
        "bot_weight": BOT_VOTE_WEIGHT,
        "total_weight": total,
        "winner": winner,
        "tie": total > 0 and winner is None,
    }


def tally_agenda_votes(votes, choices=None):
    """Ruling Agenda votes use the same real-players-only rule as Crown votes."""
    return tally_crown_votes(votes, choices)


# Sovereign Brand debuff limits. Negative Brand outcomes never lock a player
# out forever: taxes are capped, debuffs expire, and cleansing is possible.
BRAND_NEGATIVE_TAX_CAP = 1.5
BRAND_DEBUFF_MAX_REBOOTS = 2
BRAND_DEBUFF_SECONDS = 48 * 60 * 60
BRAND_DEBUFF_MARKS = ("traitors_mark", "blood_feud")


def capped_brand_tax(tax_multiplier):
    """Cap a negative Brand tax multiplier at BRAND_NEGATIVE_TAX_CAP."""
    mult = float(tax_multiplier)
    if mult <= 1.0:
        return mult
    return min(mult, BRAND_NEGATIVE_TAX_CAP)


def limit_brand_debuff(result, player_state=None, reboot_index=0, now=None):
    """Apply fair limits to a reboot transition result.

    Blood Feud and Traitor's Mark taxes are capped, and the debuff records
    when it expires (after 2 reboots or 48 hours, whichever comes first).
    """
    out = copy.deepcopy(result)
    if out.get("outcome") in ("blood_feud", "traitors_mark"):
        before = float(out.get("tax_multiplier", 1.0))
        out["tax_multiplier"] = capped_brand_tax(before)
        out["tax_capped"] = out["tax_multiplier"] < before
        out["permanent"] = False
        out["expires_after_reboot"] = int(reboot_index) + BRAND_DEBUFF_MAX_REBOOTS
        if now is not None:
            out["expires_at"] = float(now) + BRAND_DEBUFF_SECONDS
        out["cleanse_hint"] = "Seek atonement at the Cathedral to cleanse this mark early."
        if player_state is not None:
            debuffs = player_state.setdefault("brand_debuffs", {})
            debuffs[out["outcome"]] = {
                "since_reboot": int(reboot_index),
                "expires_after_reboot": out["expires_after_reboot"],
                "expires_at": out.get("expires_at"),
            }
    else:
        out["permanent"] = False
    return out


def expire_brand_debuffs(player_state, reboot_index=0, now=None):
    """Remove Brand debuffs that reached their reboot or time limit."""
    expired = []
    debuffs = player_state.get("brand_debuffs") or {}
    for name, info in list(debuffs.items()):
        by_reboot = int(reboot_index) >= int(info.get("expires_after_reboot", 10 ** 9))
        by_time = (
            now is not None
            and info.get("expires_at") is not None
            and float(now) >= float(info["expires_at"])
        )
        if by_reboot or by_time:
            expired.append(name)
            del debuffs[name]
            marks = player_state.setdefault("marks", [])
            if name in marks:
                marks.remove(name)
            if name == "blood_feud":
                player_state["blood_feuds"] = []
    player_state["brand_debuffs"] = debuffs
    return {"expired": expired, "marks": list(player_state.get("marks", []))}


def cleanse_sovereign_brand(player_state):
    """Cleanse negative Brand marks, Blood Feuds and debuffs (atonement)."""
    marks = player_state.setdefault("marks", [])
    removed = [m for m in marks if m in BRAND_DEBUFF_MARKS]
    player_state["marks"] = [m for m in marks if m not in BRAND_DEBUFF_MARKS]
    feuds = list(player_state.get("blood_feuds", []))
    player_state["blood_feuds"] = []
    player_state["brand_debuffs"] = {}
    player_state["brand_discovered"] = False
    return {
        "cleansed_marks": removed,
        "cleansed_feuds": feuds,
        "text": "The old grudges burn away. Your name is clean before the Crown once more.",
    }


# Weight of the Crown. Each consecutive reign adds upkeep and fracture risk,
# so no dynasty can hold an unbreakable permanent monopoly.
CROWN_UPKEEP_PER_REIGN = 0.20
CROWN_FRACTURE_PER_REIGN = 0.12
CROWN_FRACTURE_MAX = 0.85
CROWN_CRACK_THRESHOLD = 0.50


def weight_of_the_crown(consecutive_reigns):
    """Upkeep multiplier, fracture risk and cracks for a dynasty's Nth reign."""
    reigns = int(consecutive_reigns)
    if reigns < 1:
        raise AscendancyError("consecutive_reigns must be at least 1.")
    extra = reigns - 1
    fracture = round(min(CROWN_FRACTURE_MAX, CROWN_FRACTURE_PER_REIGN * extra), 4)
    return {
        "consecutive_reigns": reigns,
        "weight": extra,
        "upkeep_multiplier": round(1.0 + CROWN_UPKEEP_PER_REIGN * extra, 4),
        "fracture_risk": fracture,
        "cracked": fracture >= CROWN_CRACK_THRESHOLD,
        "text": (
            "The Crown sits lightly on a new dynasty."
            if extra == 0
            else "The Weight of the Crown grows with every consecutive reign. Upkeep rises and cracks spread through the dynasty."
        ),
    }


# 24 hour Empty Chair Regicide.
EMPTY_CHAIR_SECONDS = 24 * 60 * 60


def empty_chair_status(last_active_at, now):
    """If the ruling Monarch has been inactive for 24 hours, the throne opens."""
    if last_active_at is None:
        inactive = float(EMPTY_CHAIR_SECONDS)
    else:
        inactive = max(0.0, float(now) - float(last_active_at))
    opens = inactive >= EMPTY_CHAIR_SECONDS
    return {
        "inactive_seconds": inactive,
        "inactive_hours": round(inactive / 3600.0, 2),
        "empty_chair": opens,
        "challenge_open": opens,
        "text": (
            "The throne has stood empty for a full day. Any worthy challenger may claim it by regicide."
            if opens
            else "The ruling Monarch is still active. The throne is not open to an Empty Chair claim."
        ),
    }


def claim_empty_chair(last_active_at, now, challenger, challenger_is_bot=False):
    """Claim an abandoned throne. Only real players may claim it."""
    status = empty_chair_status(last_active_at, now)
    if challenger_is_bot:
        return {"claimed": False, "reason": "bot", "text": "Bot swarm characters cannot claim the Crown."}
    if not status["empty_chair"]:
        return {"claimed": False, "reason": "monarch_active", "text": status["text"]}
    return {
        "claimed": True,
        "challenger": challenger,
        "reason": "empty_chair",
        "text": "%s claims the empty throne. The absent Monarch is deposed by regicide." % challenger,
    }
