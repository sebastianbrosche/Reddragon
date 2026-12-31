"""
Ruler archetypes, procedural names, and deadpan prose pools for HOLM Ascendancy.

Pure Python catalog with 13 distinct ruler archetypes, each carrying its own
traits, likes/dislikes (for town reputation integration), ruling style,
preferred crises, and multi-act ascendancy storyline.

Flavour prose is uncoloured literary deadpan in 20+ line pools.
Zero em dashes or en dashes.
"""

from __future__ import annotations

import random

# ======================================================================
# Procedural name components
# ======================================================================

GIVEN_NAMES = (
    "Aldric", "Bramwell", "Corvin", "Dorian", "Edric", "Fenwick", "Gideon",
    "Halvar", "Ivor", "Joram", "Kestrel", "Leander", "Malric", "Nolan",
    "Oswin", "Perrin", "Quentin", "Rowan", "Soren", "Theron", "Ulric",
    "Vesper", "Wulfric", "Yorick", "Alara", "Brynna", "Celia", "Delphine",
    "Elowen", "Freya", "Gwendolyn", "Heloise", "Isolde", "Jocelyn", "Klara",
    "Linnea", "Maren", "Nadia", "Odette", "Petra", "Rosalind", "Signe",
    "Tamsin", "Valeria", "Wren",
)

HOUSE_NAMES = (
    "of the Seventh Seal", "of the White Ledger", "of the Brass Abacus",
    "of Blackwater", "of the Iron Kiln", "of Ashwick", "of Saltmere",
    "of the Grey Wharf", "of Highgable", "of the Copper Coin",
    "of Houndgate", "of the Inkwell", "of Coldharbour", "of Millstone",
    "of the Red Banner", "of Thornwall", "of Vane", "of Kettleburn",
    "of the Narrow Stair", "of Lantern Hill",
)

TITLES_BY_STYLE = {
    "calculating_lord": ("Lord", "Chancellor", "Regent", "Archon"),
    "tyrant": ("King", "Queen", "Iron Lord", "Overlord"),
    "reformer": ("Consul", "Regent", "First Citizen", "Steward"),
    "zealot": ("High Prelate", "Confessor", "Saint-Regent", "Arch-Deacon"),
    "merchant_prince": ("Doge", "Syndic", "Merchant Prince", "Factor-King"),
    "dog_lover": ("King", "Queen", "Kennel-Lord", "Sovereign"),
    "paranoid": ("Lord", "Lady", "Shuttered King", "Warden"),
    "drunkard": ("King", "Queen", "Barrel-Lord", "Sovereign"),
    "scholar_king": ("Arch-Provost", "Dean-King", "Magister", "Sovereign"),
    "pirate_lord": ("Captain-King", "Admiral", "Salt-Lord", "Corsair Queen"),
    "miser": ("Exchequer", "Lord", "Lady", "Treasurer-King"),
    "mad_architect": ("Grand Mason", "Master Builder", "Lord", "Lady"),
    "bureaucrat": ("First Clerk", "Chief Stamp", "Comptroller", "Regent"),
    "old_ways_snob": ("Lord Regent", "Lady Dowager", "High Steward", "Sovereign"),
    "peacemaker_queen": ("Queen", "Peace-Queen", "Sovereign", "High Steward"),
}

RIVAL_CLAIMS = (
    "produces a damp parchment signed by three dead cousins",
    "commands the loyalty of the unpaid harbour watch",
    "promises to halve the salt levy before sundown",
    "claims the previous coronation bell rang one beat flat",
    "arrived with four chests of silver and zero explanations",
    "holds the older seal and insists the new one is tin",
    "married into the guildmasters' council last Tuesday",
    "won an obscure legal dispute from forty winters ago",
    "has the backing of the ferry captains and two brewers",
    "swears the throne chair was built for a taller lineage",
)

# ======================================================================
# 13 Ruler Archetypes
# ======================================================================

ARCHETYPES = {
    "calculating_lord": {
        "key": "calculating_lord",
        "label": "The Calculating Lord",
        "style": "calculating_lord",
        "traits": ["ruthless", "courteous", "meticulous", "scheming"],
        "likes": ["obedience", "punctuality", "foreign_gadgets", "order"],
        "dislikes": ["sloppiness", "late_reports", "unscripted_rebels", "waste"],
        "price_bias": 1.05,
        "preferred_crises": ["ferry_strike", "shop_strike", "curfew", "blockade"],
        "storyline_title": "The Ledger of Quiet Disappearances",
        "summary": (
            "Plans forty moves ahead with smooth courtesy. Treats servants like "
            "kindling, prunes courtiers on a timetable, and secretly funds a "
            "rebellion to flush out rival houses."
        ),
        "acts": [
            (
                "The Polite Pruning",
                "Courtiers vanish on a printed Tuesday and Friday schedule while "
                "palace clerks issue courteous notes about harbour reassignments.",
            ),
            (
                "The Funded Spark",
                "A loud street rebellion appears overnight with suspiciously crisp "
                "banners and newly minted coin. Rumour links the purse to the palace.",
            ),
            (
                "The Double Ledger",
                "Handwritten errands reach adventurers on every side. Every favour "
                "for the court tightens a quiet snare around both rival and street.",
            ),
            (
                "The Firewood Test",
                "The Lord shutters the docks or guildhouses just to watch who blinks "
                "first. Servants who miss a chime are retired with spotless manners.",
            ),
            (
                "The Late Reveal",
                "The palace seal on the rebel payroll comes to light. Pawns who "
                "noticed the ink can flip the board before the final tally closes.",
            ),
        ],
        "coronation_line": (
            "%s accepts the crown with a bow so exact it measures three inches "
            "above the floor. Two pages who applauded out of time are quietly "
            "reassigned to the coal cellar."
        ),
        "reward_item": "a silver cipher signet",
        "reward_title_ruler": "Instrument of the Seventh Seal",
        "reward_title_people": "Breaker of the Double Ledger",
        "reward_title_rival": "Usurper of the Quiet Court",
    },
    "tyrant": {
        "key": "tyrant",
        "label": "The Iron Tyrant",
        "style": "tyrant",
        "traits": ["severe", "tax-hungry", "unforgiving"],
        "likes": ["guards", "taxes", "iron"],
        "dislikes": ["protests", "smugglers", "late_tolls"],
        "price_bias": 1.15,
        "preferred_crises": ["curfew", "riot", "shop_strike"],
        "storyline_title": "The Salt and Boot Levy",
        "summary": (
            "Rules by decree, double levies, and heavy boots on the cobbles "
            "until the market squares boil over."
        ),
        "acts": [
            ("The First Levy", "New excise boards go up at every harbour gate."),
            ("The Torch Curfew", "Lanterns are ordered out after the ninth bell."),
            ("The Baker's Lockout", "Merchants bolt shutters rather than pay the stamp."),
            ("The Iron Stand", "Guards ring the square while petitions burn in the gutter."),
            ("The Breaking Point", "Either the levy holds or the square takes the gates."),
        ],
        "coronation_line": (
            "%s tries on the crown, declares it too light, and orders the smiths "
            "to bolt another pound of iron onto the rim."
        ),
        "reward_item": "an iron excise baton",
        "reward_title_ruler": "Hand of the Iron Levy",
        "reward_title_people": "Breaker of the Salt Tax",
        "reward_title_rival": "Bannerman of the New Gate",
    },
    "reformer": {
        "key": "reformer",
        "label": "The Reluctant Reformer",
        "style": "reformer",
        "traits": ["earnest", "stubborn", "impractical"],
        "likes": ["charters", "fair_weights", "guilds"],
        "dislikes": ["monopolies", "bribes", "hoarding"],
        "price_bias": 0.92,
        "preferred_crises": ["shop_strike", "ferry_strike", "guard_withdrawal"],
        "storyline_title": "The Great Charter Audit",
        "summary": (
            "Audits every guild privilege and caps staple prices, infuriating "
            "merchants faster than the crowds can thank the throne."
        ),
        "acts": [
            ("The Scale Inspection", "Clerks confiscate every weighted scale in town."),
            ("The Guild Pushback", "Senior merchants threaten a coordinated lockout."),
            ("The Dockside Dispute", "Ferry captains demand back pay under the new charter."),
            ("The Empty Counters", "Cheap bread is decreed, and bread promptly vanishes."),
            ("The Charter Vote", "Townsfolk and guilds collide over who signs the final draft."),
        ],
        "coronation_line": (
            "%s refuses the velvet cushion and reads a forty-page charter to a "
            "hall that wanted a banquet."
        ),
        "reward_item": "a brass assay balance",
        "reward_title_ruler": "Keeper of the Fair Measure",
        "reward_title_people": "Signatory of the People's Charter",
        "reward_title_rival": "Restorer of Old Privileges",
    },
    "zealot": {
        "key": "zealot",
        "label": "The Ash Zealot",
        "style": "zealot",
        "traits": ["austere", "vigilant", "loud"],
        "likes": ["fasting", "bells", "tithes"],
        "dislikes": ["taverns", "dice", "heresy"],
        "price_bias": 1.08,
        "preferred_crises": ["curfew", "shop_strike", "riot"],
        "storyline_title": "The Bell and Cinder Vigil",
        "summary": (
            "Turns every civic dispute into a moral tribunal and rings the "
            "cathedral bells whenever trade looks too cheerful."
        ),
        "acts": [
            ("The Silent Bells", "Taverns are ordered to water the ale after dusk."),
            ("The Relic Audit", "Peddlers must swear their trinkets carry no curses."),
            ("The Alms Stand", "Crowds gather outside locked granaries demanding bread."),
            ("The Cinder March", "Processions block the quays and stall every wagon."),
            ("The Final Sermon", "The square decides whether faith or trade owns the bell."),
        ],
        "coronation_line": (
            "%s rubs ash across the throne seat and announces that comfort has "
            "been suspended until further notice."
        ),
        "reward_item": "a blackened censer chain",
        "reward_title_ruler": "Warden of the Ash Bell",
        "reward_title_people": "Voice of the Open Square",
        "reward_title_rival": "Scourge of the Tribunal",
    },
    "merchant_prince": {
        "key": "merchant_prince",
        "label": "The Merchant Prince",
        "style": "merchant_prince",
        "traits": ["shrewd", "flashy", "opportunistic"],
        "likes": ["tolls", "contracts", "silk"],
        "dislikes": ["free_ferries", "unlicensed_peddlers", "strikes"],
        "price_bias": 1.12,
        "preferred_crises": ["ferry_strike", "blockade", "shop_strike"],
        "storyline_title": "The Harbour Monopoly",
        "summary": (
            "Treats the realm as a warehouse ledger, auctioning dock rights "
            "until the ferrymen tie up their boats in protest."
        ),
        "acts": [
            ("The Wharf Lease", "Private tollbooths sprout along the harbour stones."),
            ("The Cartel Squeeze", "Small shopkeepers pay double for warehouse space."),
            ("The Boatmen's Knot", "Ferry crews threaten to moor every hull for an hour."),
            ("The Speculator's Panic", "Goods vanish into locked cellars ahead of the vote."),
            ("The Ledger Settlement", "Either the syndicate wins the docks or the town breaks it."),
        ],
        "coronation_line": (
            "%s weighs the crown on a pocket scale, mutters that the gold is "
            "eighteen carat at best, and puts it on anyway."
        ),
        "reward_item": "a gilded harbour bill of lading",
        "reward_title_ruler": "Factor of the Crown",
        "reward_title_people": "Breaker of the Wharf Cartel",
        "reward_title_rival": "Partner of the New Syndicate",
    },
    "dog_lover": {
        "key": "dog_lover",
        "label": "The Hound Sovereign",
        "style": "dog_lover",
        "traits": ["devoted", "eccentric", "protective"],
        "likes": ["street_dogs", "kennels", "hounds"],
        "dislikes": ["dog_killers", "butchers", "loud_carts"],
        "price_bias": 1.0,
        "preferred_crises": ["shop_strike", "guard_withdrawal", "riot"],
        "storyline_title": "The Edict of the Stray",
        "summary": (
            "Grants street dogs royal immunity, funds palace kennels from "
            "butcher taxes, and declares dog-killers outlaws on sight."
        ),
        "acts": [
            ("The Collar Decree", "Every stray hound receives a stamped brass tag."),
            ("The Butcher's Grumble", "Meat stalls protest the mandatory marrow tithe."),
            ("The Kennel Levy", "Guard barracks are converted into heated hound runs."),
            ("The Stray Riot", "Unpaid watchmen walk off while hounds nap on the benches."),
            ("The Pack Verdict", "The town decides if the hounds keep their palace charter."),
        ],
        "coronation_line": (
            "%s takes the oath while three damp terriers chew the tassels off "
            "the royal carpet. Nobody dares shoo them."
        ),
        "reward_item": "a stamped brass hound whistle",
        "reward_title_ruler": "First Keeper of the Royal Hounds",
        "reward_title_people": "Friend of the Honest Butcher",
        "reward_title_rival": "Claimant of the Quiet Streets",
    },
    "paranoid": {
        "key": "paranoid",
        "label": "The Shuttered Monarch",
        "style": "paranoid",
        "traits": ["suspicious", "sleepless", "guarded"],
        "likes": ["tasters", "locks", "informers"],
        "dislikes": ["strangers", "whispering", "closed_lanterns"],
        "price_bias": 1.10,
        "preferred_crises": ["curfew", "blockade", "ferry_strike"],
        "storyline_title": "The Season of Locked Gates",
        "summary": (
            "Sees poison in every soup bowl and plots behind every market stall, "
            "shutting harbours and alleys whenever a rumour blows through."
        ),
        "acts": [
            ("The Three Tasters", "Every kitchen in the palace hires a second taster."),
            ("The Lantern Rule", "Citizens walking after dusk must hum loudly."),
            ("The Pier Inspection", "Ferries are delayed while sacks are poked with spears."),
            ("The Great Lockout", "Gates bolt shut on a whispered tip about a bearded cousin."),
            ("The Unbolting", "Either the palace calms down or the town pries the hinges."),
        ],
        "coronation_line": (
            "%s checks under the throne, taps the armrests for hollow compartments, "
            "and sits down wearing mail gloves."
        ),
        "reward_item": "a silver poison-testing spoon",
        "reward_title_ruler": "Watcher of the Inner Bolt",
        "reward_title_people": "Opener of the Shuttered Gates",
        "reward_title_rival": "Shadow Behind the Curtain",
    },
    "drunkard": {
        "key": "drunkard",
        "label": "The Cellar King",
        "style": "drunkard",
        "traits": ["boisterous", "forgetful", "generous"],
        "likes": ["ale", "taverns", "songs"],
        "dislikes": ["mornings", "ledgers", "water"],
        "price_bias": 0.95,
        "preferred_crises": ["guard_withdrawal", "shop_strike", "ferry_strike"],
        "storyline_title": "The Missing Payroll",
        "summary": (
            "Subsidises tavern kegs while forgetting to sign the watch payroll, "
            "leaving guards sulking and ferrymen unpaid."
        ),
        "acts": [
            ("The Free Barrel", "The coronation toast lasts three full afternoons."),
            ("The Blank Ledger", "The treasury seal goes missing behind a wine rack."),
            ("The Unpaid Watch", "Guards lean on their halberds and refuse to chase thieves."),
            ("The Dry Strike", "Merchants lock up until someone finds a sober clerk."),
            ("The Morning After", "The realm decides whether to sober the throne or swap it."),
        ],
        "coronation_line": (
            "%s puts the crown on sideways, toasts the chandeliers, and forgets "
            "to sign the harbour payroll."
        ),
        "reward_item": "a dented royal pewter flagon",
        "reward_title_ruler": "Cupbearer of the Cellar",
        "reward_title_people": "Sober Hand of the Square",
        "reward_title_rival": "Steward of the Next Morning",
    },
    "scholar_king": {
        "key": "scholar_king",
        "label": "The Ink Sovereign",
        "style": "scholar_king",
        "traits": ["pedantic", "curious", "aloof"],
        "likes": ["books", "grammar", "catalogues"],
        "dislikes": ["typos", "shouting", "illiteracy"],
        "price_bias": 1.03,
        "preferred_crises": ["shop_strike", "curfew", "ferry_strike"],
        "storyline_title": "The Spelling Decree",
        "summary": (
            "Requires every shop sign and ferry manifest to pass a palace "
            "grammar exam, stalling trade in ink and red marks."
        ),
        "acts": [
            ("The Signboard Audit", "Clerks paint red corrections across tavern signs."),
            ("The Manifest Exam", "Ferry pilots must spell archipelago twice without blinking."),
            ("The Chalk Protest", "Shopkeepers close in fury over fines for stray commas."),
            ("The Quiet Hours", "Shouting prices in the square is outlawed as unseemly."),
            ("The Final Footnote", "Townsfolk decide whether to burn the grammar book or sign it."),
        ],
        "coronation_line": (
            "%s corrects a comma on the coronation scroll before consenting to "
            "sit down."
        ),
        "reward_item": "an ivory marginalia quill",
        "reward_title_ruler": "Fellow of the Crown Margin",
        "reward_title_people": "Speaker of Plain Words",
        "reward_title_rival": "Editor of the New Reign",
    },
    "pirate_lord": {
        "key": "pirate_lord",
        "label": "The Salt Usurper",
        "style": "pirate_lord",
        "traits": ["brazen", "nautical", "greedy"],
        "likes": ["ships", "rum", "privateers"],
        "dislikes": ["customs", "landlubbers", "calm_seas"],
        "price_bias": 1.10,
        "preferred_crises": ["blockade", "ferry_strike", "guard_withdrawal"],
        "storyline_title": "The Privateer Charter",
        "summary": (
            "Hands out letters of marque at breakfast and treats every ferry "
            "dock as a private toll pier."
        ),
        "acts": [
            ("The Pier Tax", "Armed sloops anchor across the harbour mouth."),
            ("The Smuggler's Boom", "Contraband floods the alleys while honest stalls starve."),
            ("The Ferry Refusal", "Island pilots refuse to sail under privateer guns."),
            ("The Harbour Chain", "A heavy iron chain is hauled across the main channel."),
            ("The High Tide", "The town rallies either to cut the chain or sail under it."),
        ],
        "coronation_line": (
            "%s nails a brass compass to the throne arm and declares the palace "
            "officially afloat."
        ),
        "reward_item": "a salt-pitted brass compass",
        "reward_title_ruler": "Quartermaster of the Crown",
        "reward_title_people": "Cutter of the Harbour Chain",
        "reward_title_rival": "Admiral of the Counter-Fleet",
    },
    "miser": {
        "key": "miser",
        "label": "The Copper Counter",
        "style": "miser",
        "traits": ["stingy", "suspicious", "exact"],
        "likes": ["vaults", "clipped_coins", "unlit_candles"],
        "dislikes": ["wages", "feasts", "charity"],
        "price_bias": 1.18,
        "preferred_crises": ["shop_strike", "ferry_strike", "guard_withdrawal"],
        "storyline_title": "The Thin Coin Winter",
        "summary": (
            "Freezes civic wages and trims lantern oil until guards walk off, "
            "ferries moor up, and shopkeepers refuse palace notes."
        ),
        "acts": [
            ("The Candle Cut", "Every second street lamp is left unlit to save tallow."),
            ("The Wage Freeze", "Dock hands and watchmen receive wooden chits instead of gold."),
            ("The Counter Strike", "Merchants post signs refusing chits and bolt their doors."),
            ("The Empty Watchhouse", "Guards hang their badges on the door and go fishing."),
            ("The Vault Reckoning", "Someone opens the treasury, willingly or with a crowbar."),
        ],
        "coronation_line": (
            "%s blows out six ceremonial candles during the oath and pockets "
            "the stubs."
        ),
        "reward_item": "a notched copper assay coin",
        "reward_title_ruler": "Auditor of the Tight Purse",
        "reward_title_people": "Opener of the Civic Vault",
        "reward_title_rival": "Heir to the Counting House",
    },
    "mad_architect": {
        "key": "mad_architect",
        "label": "The Grand Mason",
        "style": "mad_architect",
        "traits": ["obsessive", "grandiose", "dusty"],
        "likes": ["granite", "towers", "scaffolding"],
        "dislikes": ["old_stalls", "flat_roofs", "shortcuts"],
        "price_bias": 1.07,
        "preferred_crises": ["blockade", "shop_strike", "riot"],
        "storyline_title": "The Great Remodelling",
        "summary": (
            "Demolishes market lanes to build an unnecessary triumphal stair, "
            "choking streets with timber and furious tradesfolk."
        ),
        "acts": [
            ("The Chalk Lines", "Surveyors mark half the market square for realignment."),
            ("The Timber Jam", "Carts of granite block every exit from the docks."),
            ("The Stall Protest", "Shopkeepers chain themselves to their awnings."),
            ("The Mason's Walkout", "Quarry crews down tools over unpaid overtime."),
            ("The Final Keystone", "Either the stair rises or the scaffolding comes down."),
        ],
        "coronation_line": (
            "%s arrives with a plumb line, measures the throne room ceiling, "
            "and sighs loudly enough to rattle the windows."
        ),
        "reward_item": "a leaded mason's plumb bob",
        "reward_title_ruler": "Surveyor of the Grand Stair",
        "reward_title_people": "Defender of the Old Square",
        "reward_title_rival": "Wrecking Hand of the New Plan",
    },
    "old_ways_snob": {
        "key": "old_ways_snob",
        "label": "The Orthodox Traditionalist",
        "style": "old_ways_snob",
        "traits": ["snobbish", "orthodox", "archaic", "nostalgic"],
        "likes": ["old_guilds", "parchment", "wax_seals", "proper_speech"],
        "dislikes": ["new_fangled_goods", "slang", "contraptions", "improper_dress"],
        "price_bias": 1.14,
        "preferred_crises": ["old_ways_restoration", "shop_strike", "curfew"],
        "storyline_title": "The Restoration of the Old Ways",
        "summary": (
            "Speaks in grand archaic prose, fines citizens for modern slang or "
            "unseemly boots, honours only ancient guild customs, and tries to "
            "roll the whole realm back to the good old times."
        ),
        "acts": [
            (
                "The Edict of Proper Speech",
                "Verily, a notice nails itself to every post fining citizens two "
                "coppers for speaking without thee or thou in the market lane.",
            ),
            (
                "The Novelty Tax",
                "New-fangled contraptions, bright dyes, and modern shop wares are "
                "surcharged to fund ancient guild banners and velvet cuffs.",
            ),
            (
                "The Shutter of New Stalls",
                "Clerks inspect shop ledgers for lineage. Any stall younger than "
                "three grandfathers is warned to close its doors by dusk.",
            ),
            (
                "The Restoration of the Old Ways",
                "Forsooth, the throne decrees a full rollback to ancestral weights, "
                "old guild charters, and shuttered modern shops across the square.",
            ),
            (
                "The Reckoning of Yore",
                "Townsfolk, old guilds, and the rival claimant collide over whether "
                "the realm marches forward or stays pinned to a century ago.",
            ),
        ],
        "coronation_line": (
            "%s adjusts a starched ruff, sighs at the modern stonework, and "
            "declares, 'Forsooth, we shall mend these slovenly times ere sundown.'"
        ),
        "reward_item": "a starched ancestral signet ruff",
        "reward_title_ruler": "Keeper of the Good Old Times",
        "reward_title_people": "Speaker of Plain Modern Tongues",
        "reward_title_rival": "Herald of the New Century",
    },
    "peacemaker_queen": {
        "key": "peacemaker_queen",
        "label": "The Peacemaker Queen",
        "style": "peacemaker_queen",
        "traits": ["earnest", "warm", "idealistic", "peacemaking"],
        "likes": ["peace", "lentils", "herbal_tea", "amnesty", "flower_crowns"],
        "dislikes": ["violence", "meat", "brawls", "grudges"],
        "price_bias": 0.96,
        "preferred_crises": ["great_gathering", "shop_strike", "riot"],
        "storyline_title": "The Great Gathering of Valenholm",
        "summary": (
            "Desperately wants every faction to get along. Switches taverns to "
            "vegan lentil menus, grants outlaw amnesty, fines street violence, "
            "and hosts a realm-wide Great Gathering whose outcome hangs on "
            "player help, sabotage, and a touch of luck."
        ),
        "acts": [
            (
                "The Lentil Decree",
                "Taverns swap roast pork for spiced lentil stew and herbal tea. "
                "The butchers sigh, though two bakers admit the soup is decent.",
            ),
            (
                "The Amnesty Lanterns",
                "Outlaws are invited back to town with flower garlands and a fresh "
                "slate. Half of them behave; the other half steal the garlands.",
            ),
            (
                "The Invitations Go Out",
                "Scented parchment invitations to the Great Gathering reach every "
                "guild, dock captain, and even the rival claimant.",
            ),
            (
                "The Great Gathering",
                "Long tables fill the square with chickpea flatbread and warm cider. "
                "Guests need escorts, and someone is eyeing the punch bowl.",
            ),
            (
                "Peace or Punchbowl",
                "Either the factions toast to cheaper trade and harmony, or a "
                "historic brawl overturns every table in the square.",
            ),
        ],
        "coronation_line": (
            "%s sets the crown aside in favour of a woven clover wreath and "
            "warmly invites the rival claimant to stay for lentil soup."
        ),
        "reward_item": "a dried clover peace token",
        "reward_title_ruler": "Keeper of the Great Gathering",
        "reward_title_people": "Friend of the Open Table",
        "reward_title_rival": "Spiker of the Royal Punch",
    },
    "bureaucrat": {
        "key": "bureaucrat",
        "label": "The Stamp Sovereign",
        "style": "bureaucrat",
        "traits": ["methodical", "dry", "relentless"],
        "likes": ["forms", "queues", "triplicate_seals"],
        "dislikes": ["improvisation", "shortcuts", "unfiled_bread"],
        "price_bias": 1.06,
        "preferred_crises": ["ferry_strike", "shop_strike", "curfew"],
        "storyline_title": "Form 14-B and the Harbour Queue",
        "summary": (
            "Requires triplicate boarding passes for every ferry and stamped "
            "receipts for every turnip until the city grinds to a halt."
        ),
        "acts": [
            ("Form 14-A", "Every merchant must register the colour of their apron."),
            ("The Quay Queue", "Ferry boarding stalls while clerks count passengers twice."),
            ("The Ink Shortage", "Shops close because the official stamp pad ran dry."),
            ("The Clerks' Strike", "Even the clerks go on strike to protest the extra forms."),
            ("The Shredding", "The square decides whether to file the appeal or burn the desk."),
        ],
        "coronation_line": (
            "%s stamps the crown with an oval ink pad, initials the receipt, "
            "and files the old sceptre under Miscellaneous."
        ),
        "reward_item": "a brass triplicate date-stamp",
        "reward_title_ruler": "Senior Clerk of the Realm",
        "reward_title_people": "Burner of Form 14-B",
        "reward_title_rival": "Signer of the Clean Sheet",
    },
}

ARCHETYPE_KEYS = tuple(ARCHETYPES.keys())

# ======================================================================
# 20+ Line Literary Deadpan Prose Pools (uncoloured flavour)
# ======================================================================

TOWN_CRIER_POOL = (
    "The town crier rings a cracked bell and reads a notice nobody asked for.",
    "A crier clears his throat, checks the palace seal, and lowers his voice.",
    "Word from the square: the treasury insists everything is under control.",
    "A fresh parchment is nailed to the post. Someone has already drawn a turnip on it.",
    "The crier announces that rumours of unrest are strictly unlicensed.",
    "An official notice reminds citizens that grumbling is permitted only in pairs.",
    "The bellman reads a decree twice, just in case it starts making sense.",
    "A herald skips three paragraphs of the proclamation and mutters the price hike.",
    "The crier warns that ferry schedules are subject to the mood of the throne.",
    "A fresh edict is posted over yesterday's edict, which contradicted Tuesday's.",
    "The crier pauses to wipe rain from the seal and resumes in a flat monotone.",
    "Word reaches the alleys that the rival claimant has hired a louder drummer.",
    "A palace clerk pins a timetable to the fountain and walks away very quickly.",
    "The bellman declares that all is well, then checks over both shoulders.",
    "A courier shouts from the steps that the tax wagons will be late again.",
    "The crier reads out a list of approved complaints. The list is blank.",
    "An announcement from the citadel promises calm as soon as everyone stops talking.",
    "The crier rings once for noon and twice because the council changed its mind.",
    "A broadsheet flutters down the lane, offering three sides of the same quarrel.",
    "The town crier finishes his scroll, folds it neatly, and heads for the tavern.",
    "A palace beadle insists the harbour queue is a sign of healthy administration.",
    "The crier notes that the rival's banners are better stitched than the crown's.",
)

NPC_GOSSIP_POOL = (
    "A baker mutters that the flour costs more every time the throne changes cushions.",
    "Two dockhands argue over whether the rival is any less greedy than the crown.",
    "An old woman sweeps her steps and says kings come and go, but mud stays.",
    "A cooper whispers that the ferrymen are tying knots they only use before a strike.",
    "A watchman stares at his boots and pretends not to hear the tavern singing.",
    "A fishmonger says the palace clerk bought three locks and zero herring today.",
    "Someone near the well claims the rival's cousin was seen paying bar tabs in silver.",
    "A tailor remarks that half the council has ordered reversible cloaks this week.",
    "An apprentice whispers that the tax collectors now walk in threes.",
    "A lantern-maker says business is brisk whenever the palace gets nervous.",
    "A carter spits on the cobbles and says the ferries run better when nobody is king.",
    "A shopkeeper counts her copper twice and eyes the wooden shutter bar.",
    "A stableboy swears he saw sealed letters leaving the harbour at low tide.",
    "A brewer notes that politics always improves ale sales until the curfew bell rings.",
    "An elderly scribe says he has survived six reigns by never owning a banner.",
    "A peddler leans in and says the rival's supporters are buying boots, not bread.",
    "A laundress remarks that palace linen has been coming back oddly scorched.",
    "A smith hammers a horseshoe flat and says iron never votes.",
    "A ferry pilot taps the barometer and says the storm is indoors this week.",
    "A chandler whispers that two guildmasters stopped speaking at breakfast.",
    "A street sweeper says he found three palace wax seals in the rebel alley.",
    "A porter shrugs and says whoever wins will still want the crates carried.",
)

CALCULATING_LORD_NOTICES = (
    "Palace notice: the third assistant tea-steward has been retired for pouring tepid water.",
    "Court circular: Councillor Brek missed Tuesday roll call and has been moved to the harbour silt.",
    "Administrative memo: two lantern boys failed to bow in unison and have been reassigned as ballast.",
    "Palace clerk: the Lord sends his warmest regards to the widow of the late cellar-keeper.",
    "Court schedule: Friday's audience is moved up ten minutes. Do not be the eleventh minute.",
    "Harbour bulletin: a crate of foreign boots arrived for the palace. No questions are invited.",
    "Notice to guildmasters: your polite refusal has been filed under Future Fuel.",
    "Court circular: the rebel quartermaster's handwriting looks strangely like the palace notary's.",
    "Administrative memo: the seventh courier forgot a comma and is now serving on the seabed.",
    "Palace clerk: all servants are reminded that firewood is expensive and clerks are plentiful.",
    "Court schedule: Lord Vesper's cousin has departed on an indefinite voyage without a boat.",
    "Notice to the watch: please ignore the rebel rally at noon. It has a palace permit.",
    "Palace notice: the chief taster has been promoted to ancestor with full ceremonial courtesy.",
    "Court circular: three rival barons were invited to dinner. Four chairs were returned empty.",
    "Administrative memo: anyone asking who prints the rebel pamphlets will be given a tour of the kiln.",
    "Palace clerk: the Lord apologises for the smoke from the east wing. An audit concluded early.",
    "Notice to ferry pilots: your strike was pencilled into the royal calendar three weeks ago.",
    "Court schedule: the Deputy of Weights resigned abruptly while standing near an open window.",
    "Palace notice: the rebel banner-maker has been paid on time from the privy purse.",
    "Administrative memo: courtesy costs nothing, and failure to show it costs slightly more.",
    "Court circular: the Lord compliments the opposition on walking into the exact alley he swept.",
    "Palace clerk: please keep all double-crosses legible and submitted before the ninth bell.",
)

CRISIS_CHATTER_POOL = (
    "The harbour bell hangs silent while ferry crews fold their arms along the pier.",
    "Wooden shutters slam across the market lane one shop after another.",
    "A hand-painted plank leans against the door: Closed until the throne sees sense.",
    "Dockworkers sit on overturned barrels, trading dry jokes and watching the tide.",
    "The watchhouse door swings open onto an empty bench and a cold kettle.",
    "Merchants lean from upper windows, shouting down at passing tax clerks.",
    "A ferry pilot taps a cold pipe against the mooring post and shakes his head.",
    "Customers rattle a bolted shop latch, read the chalk note, and trudge away.",
    "Someone chalked a crude crown on the quay stones and drew an anchor through it.",
    "Guards have tucked their badges into their pockets and drifted toward the pier.",
    "The square feels too wide when every stall awning is rolled tight.",
    "A picket of bakers offers stale crusts to anyone who refuses to pay the levy.",
    "Two rival pamphlets blow past each other in the empty market lane.",
    "Harbour chains creak in the swell while the ferries bob empty at their ropes.",
    "A clerk tries to read an emergency decree, loses the wind, and gives up.",
    "The tavern door stays latched, which everyone agrees is the real emergency.",
    "Shopkeepers swap tea across the rooftops while their front doors stay barred.",
    "An impatient traveller offers double fare, and the ferryman laughs without moving.",
    "Lanterns stay unlit along the curfew line while boots echo two streets over.",
    "Even the stray hounds look bored with the closed butcher stalls.",
    "A rumour says the strike ends on the hour, right after the palace runs out of ink.",
    "The town holds its breath and waits to see whose patience snaps first.",
)



OLD_WAYS_PROCLAMATIONS = (
    "Prithee, cease thy dreadful modern muttering, forsooth it bruises the royal ear.",
    "Verily, any merchant caught selling new-fangled trinkets shall pay a double tithe.",
    "Hark ye, good folk: boots without buckles are henceforth deemed a civic disgrace.",
    "Forsooth, in my grandfather's day a turnip knew its place and cost half a farthing.",
    "Prithee explain why this tavern sign lacks a gilded border and three Latin mottos.",
    "Verily, the throne finds thy slang most unseemly; speak properly or pay the clerk.",
    "Nay, we shall not suffer contraptions of brass and steam whilst honest oxen yet breathe.",
    "Forsooth, only guilds older than the harbour wall may hang awnings on Tuesdays.",
    "Prithee, good baker, why is thy loaf not weighed by the ancient barleycorn standard?",
    "Verily, a citizen who says 'cheers' instead of 'gramercy' owes the bailiff a copper.",
    "Hark! The Restoration of the Old Ways begins at the bell; kindly un-invent thy habits.",
    "Forsooth, these modern ferries sail far too briskly; dignity requires a slower oar.",
    "Prithee close that novelty stall at once, lest the youth forget the noble wooden spoon.",
    "Verily, I wept to see a knight without a starched collar; such decay shall not stand.",
    "Nay, thou shalt not barter in brisk shorthand whilst an orthodox clerk holds the quill.",
    "Forsooth, the good old times were splendid, and thou shalt enjoy them whether willing or nay.",
    "Prithee note that bright dyes are taxed thrice, for grey wool sufficed our forebears.",
    "Verily, whoever shortened the guild oath by two paragraphs shall copy it ten times.",
    "Hark ye: improper hats in the square shall be confiscated for the royal museum of folly.",
    "Forsooth, the rival claimant speaks like a dockside peddler and knows not a single 'thee'.",
    "Prithee inform the apothecary that potions ought to taste bitter, as Providence intended.",
    "Verily, progress is merely impatience wearing an unpressed doublet; we shall halt it forthwith.",
)

QUEEN_GIVEN_NAMES = (
    "Alara", "Brynna", "Celia", "Delphine", "Elowen", "Freya", "Heloise",
    "Isolde", "Jocelyn", "Klara", "Linnea", "Maren", "Meadow", "Nadia",
    "Odette", "Rosalind", "Signe", "Tamsin", "Willow", "Wren",
)



PEACEMAKER_PROCLAMATIONS = (
    "Queen's note: 'If we all just listen to each other over warm lentil soup, half our troubles will melt away.' A guard quietly hides a ham sandwich.",
    "The Queen announces amnesty for every outlaw willing to hug a watchman. Two smugglers actually try it and look surprised.",
    "Tavern notice: roast mutton is suspended in favour of meadow herb stew. Somehow the dockhands finish the whole pot.",
    "Queen's speech: 'Why fight over a harbour toll when we can share a nice chamomile tea?' The wharf master blinks slowly.",
    "A royal decree fines anyone swinging a fist in town five gold, payable in apologies or fresh rosemary.",
    "The Queen weaves a clover chain for the rival claimant's horse. The horse eats it, which she counts as progress.",
    "Palace crier: 'Her Majesty sends warm hugs to the striking bakers and asks if oatcakes would help.'",
    "Two feuding guildmasters were locked in a garden with a kettle until they agreed on bread weights. Against all odds, it worked.",
    "Queen's note: 'I know the butcher is cross about the chickpea menu, so I sent him a lovely potted fern.'",
    "A town notice reminds brawlers that harsh words bruise the spirit, and also carry a ten-gold fine.",
    "The Queen invited three rival barons to paint pottery together. One mug survived; two barons are now speaking.",
    "Crier bulletin: 'The Great Gathering tables are set! Please leave daggers, grudges, and meat pies at the gate.'",
    "Queen's speech: 'Even the grumpiest pirate just needs a warm scarf and someone to ask about his day.'",
    "An amnesty clerk hands out forgiveness ribbons at the south gate. Remarkably, pickpocketing drops for an entire afternoon.",
    "Palace notice: taverns now serve spiced lentil bowls at half price. The tavern cat refuses to make eye contact.",
    "Queen's note: 'Let us turn our swords into soup ladles, or at least keep them sheathed until after dessert.'",
    "A herald reads out a heartfelt poem about ferrymen and merchants holding hands. One ferryman actually nods.",
    "The Queen tried mediating a dock dispute with wind chimes. The dockhands stopped shouting just to ask what the noise was.",
    "Court circular: 'Her Majesty believes the rival claimant simply feels left out and has saved him the best chair.'",
    "A butcher complains loudly about the vegan edict, then quietly asks the palace cook for the roasted root recipe.",
    "Queen's speech: 'Peace is just a big supper where nobody throws a bench.' Several guests immediately eye the benches.",
    "Palace crier: 'Remember, friends, kindness is free, whereas starting a riot in the square costs twenty gold.'",
)

VEGAN_MENU_ITEMS = (
    "warm lentil stew",
    "meadow herb tea",
    "spiced chickpea flatbread",
    "roasted root bowl",
    "clover honey oatcake",
)

def generate_ruler_name(style, rng=None, exclude=()):
    """Generate a procedural ruler name for the given archetype style."""
    r = rng or random
    titles = TITLES_BY_STYLE.get(style, ("Lord", "Lady", "King", "Queen"))
    excluded = {str(n).lower() for n in exclude}
    for _ in range(40):
        title = r.choice(titles)
        given = r.choice(QUEEN_GIVEN_NAMES if style == "peacemaker_queen" else GIVEN_NAMES)
        house = r.choice(HOUSE_NAMES)
        candidate = "%s %s %s" % (title, given, house)
        if candidate.lower() not in excluded:
            return candidate
    return "%s %s" % (r.choice(titles), r.choice(GIVEN_NAMES))


def build_ruler_profile(archetype_key=None, rng=None, exclude_names=(), exclude_archetypes=()):
    """Build a concrete ruler dict from an archetype with procedural name and traits."""
    r = rng or random
    if archetype_key and archetype_key in ARCHETYPES:
        key = archetype_key
    else:
        pool = [k for k in ARCHETYPE_KEYS if k not in set(exclude_archetypes)]
        if not pool:
            pool = list(ARCHETYPE_KEYS)
        key = r.choice(pool)
    spec = ARCHETYPES[key]
    name = generate_ruler_name(spec["style"], rng=r, exclude=exclude_names)
    return {
        "name": name,
        "archetype": spec["key"],
        "label": spec["label"],
        "style": spec["style"],
        "traits": list(spec["traits"]),
        "likes": list(spec["likes"]),
        "dislikes": list(spec["dislikes"]),
        "price_bias": float(spec["price_bias"]),
        "preferred_crises": list(spec["preferred_crises"]),
        "storyline_title": spec["storyline_title"],
        "summary": spec["summary"],
        "reward_item": spec["reward_item"],
        "reward_title_ruler": spec["reward_title_ruler"],
        "reward_title_people": spec["reward_title_people"],
        "reward_title_rival": spec["reward_title_rival"],
    }


def build_rival_profile(ruler, rng=None):
    """Build a distinct rival claimant vying for the throne."""
    r = rng or random
    rival = build_ruler_profile(
        archetype_key=None,
        rng=r,
        exclude_names=(ruler.get("name", ""),),
        exclude_archetypes=(ruler.get("archetype", ""),),
    )
    rival["claim"] = r.choice(RIVAL_CLAIMS)
    return rival


def pick_crier_line(archetype_key=None, rng=None):
    r = rng or random
    if archetype_key == "calculating_lord" and r.random() < 0.65:
        return r.choice(CALCULATING_LORD_NOTICES)
    if archetype_key == "old_ways_snob" and r.random() < 0.7:
        return r.choice(OLD_WAYS_PROCLAMATIONS)
    if archetype_key == "peacemaker_queen" and r.random() < 0.7:
        return r.choice(PEACEMAKER_PROCLAMATIONS)
    return r.choice(TOWN_CRIER_POOL)


def pick_gossip_line(archetype_key=None, crisis_active=False, rng=None):
    r = rng or random
    if crisis_active and r.random() < 0.6:
        return r.choice(CRISIS_CHATTER_POOL)
    if archetype_key == "calculating_lord" and r.random() < 0.5:
        return r.choice(CALCULATING_LORD_NOTICES)
    if archetype_key == "old_ways_snob" and r.random() < 0.55:
        return r.choice(OLD_WAYS_PROCLAMATIONS)
    if archetype_key == "peacemaker_queen" and r.random() < 0.55:
        return r.choice(PEACEMAKER_PROCLAMATIONS)
    return r.choice(NPC_GOSSIP_POOL)
