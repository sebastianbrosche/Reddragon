"""
NPC Factional Loyalties to the Seven Sovereigns of the Ascendancy Games.

Town barkeepers, smiths, apothecaries, and merchants each favour one of the
Seven Monarchs. When their favoured Monarch rules from the Sovereign Throne,
they are delighted, greet players warmly, grant a 20% discount, and unlock
exclusive secret menu items. When a rival sits on the throne, they are grumpy,
complain about the Ascendancy Games, charge +15% markup, and keep their finest
wares locked under the counter.

If President Halden has been slain (Regicide Backlash: Absolute Chaos), shop
prices swing wildly as civic order collapses.
"""

import random

# Maps systems_id -> loyalty spec
NPC_LOYALTIES = {
    "venue_orla": {
        "favors": "bureaucrat",
        "happy_greeting": (
            "Orla beams and polishes a stamped pewter tankard. 'Grand Vizier "
            "President Halden keeps the excise forms crisp and the tavern tabs honest! "
            "Friends of order drink at 20% off, and I have unlocked the cellar reserve.'"
        ),
        "grumpy_greeting": (
            "Orla scowls into a sour rag. 'My Grand Vizier lost the Ascendancy "
            "Games, and now half the ale kegs are missing their tax stamps. Full "
            "prices plus a surcharge, and do not ask for the good brandy.'"
        ),
        "chaos_greeting": (
            "Orla waves a torn license in panic. 'President Halden is dead! Nobody "
            "knows what a tankard costs anymore! Pay whatever the dice say!'"
        ),
        "secret_sells": [
            ("stamped reserve brandy", 18),
            ("auditor's honey cake", 10),
        ],
    },
    "sys_blacksmith": {
        "favors": "warlord",
        "happy_greeting": (
            "The Blacksmith strikes the anvil with a proud grin. 'Dictator Kael rules "
            "from the Citadel! Steel is respected again. Take 20% off my iron, and "
            "have a look at my Citadel-tempered stock.'"
        ),
        "grumpy_greeting": (
            "The Blacksmith spits into the quench trough. 'Soft hands sit upon the "
            "throne this reboot. No discounts while Dictator Kael's banners gather dust.'"
        ),
        "secret_sells": [
            ("citadel tempered blade", 28),
        ],
    },
    "sys_weaponsmith": {
        "favors": "butcher",
        "happy_greeting": (
            "The Weaponsmith tests a wicked edge with a chuckle. 'King Aldric holds "
            "the throne! Best season for heavy blades in years. Twenty percent off "
            "today, plus a special cleaver from the back rack.'"
        ),
        "grumpy_greeting": (
            "The Weaponsmith sets down the honing stone with a grunt. 'Bah. The "
            "King Aldric should have won the Ascendancy. Prices are up until real steel "
            "rules Valenholm again.'"
        ),
        "secret_sells": [
            ("butcher's heavy cleaver", 26),
        ],
    },
    "sys_apothecary": {
        "favors": "starseed",
        "happy_greeting": (
            "The Apothecary smiles serenely through a drift of lavender smoke. 'Queen "
            "Queen Maren's alignment blesses our herbs! Enjoy 20% off, and I have set "
            "out my secret chamomile aura tonics.'"
        ),
        "grumpy_greeting": (
            "The Apothecary sighs and corks a vial sharply. 'The energy in this city "
            "is dreadful since Queen Maren fell in the Ascendancy. Standard markup "
            "today, and the rare tonics stay locked away.'"
        ),
        "secret_sells": [
            ("chamomile aura tonic", 12),
            ("rose quartz charm", 16),
        ],
    },
    "sys_shopkeeper": {
        "favors": "gossip",
        "happy_greeting": (
            "The General Store Shopkeeper leans over the counter, eyes twinkling. "
            "'Queen Countess Vespera is on the throne and business has never been juicier! "
            "Take 20% off, and peek under the ledger for my off-the-record wares.'"
        ),
        "grumpy_greeting": (
            "The Shopkeeper snaps the ledger shut with a frown. 'Dullest reign in "
            "memory since Countess Vespera lost the Ascendancy. Prices are higher today, "
            "and my lips are sealed.'"
        ),
        "secret_sells": [
            ("scandalous broadsheet", 9),
        ],
    },
    "sys_pawnbroker": {
        "favors": "jester",
        "happy_greeting": (
            "The Pawnbroker grins crookedly behind the brass cage. 'Lord Torin sits "
            "upon the throne! Fortune favours the nimble. Take 20% off, and I have "
            "pulled out my favourite palindromic trinkets.'"
        ),
        "grumpy_greeting": (
            "The Pawnbroker drums bony fingers on the coin box. 'Not a shred of wit "
            "on the throne this reboot. Expect a markup, and do not ask for the "
            "loaded dice.'"
        ),
        "secret_sells": [
            ("palindrome ring", 20),
        ],
    },
    "sys_enchanter": {
        "favors": "astronomer",
        "happy_greeting": (
            "The Enchanter inclines a silver-stitched hood. 'Emperor Vorik watches "
            "from the dome, and the moons align in our favour. Twenty percent off "
            "all foci, plus a star-blessed phial from the vault.'"
        ),
        "grumpy_greeting": (
            "The Enchanter sighs over a dimmed astrolabe. 'Earthbound fools sit upon "
            "the throne while Emperor Vorik waits in exile. Higher prices today.'"
        ),
        "secret_sells": [
            ("silver moon phial", 22),
        ],
    },
    "sys_eqtrader": {
        "favors": "warlord",
        "happy_greeting": (
            "The Equipment Trader salutes briskly. 'With Dictator Kael crowning the "
            "Citadel, proper kit moves fast! Take 20% off and inspect my garrison "
            "reserve cloak.'"
        ),
        "grumpy_greeting": (
            "The Equipment Trader mutters while folding a cape. 'Not my Monarch on "
            "the throne, so no favours on the price tag today.'"
        ),
        "secret_sells": [
            ("ironclad garrison cloak", 24),
        ],
    },
}

SECRET_GOODS = {
    "stamped reserve brandy": {
        "key": "a bottle of Stamped Reserve Brandy",
        "aliases": ["brandy", "reserve brandy", "stamped brandy", "drink"],
        "plural": "bottles of Stamped Reserve Brandy",
        "desc": (
            "A squat bottle of amber Valenholm brandy sealed with official crimson wax "
            "and a neat tax stamp. Warm, velvety, and beloved by clerks and off-duty "
            "watchmen alike."
        ),
        "material": "glass and spirits",
        "weight": 0.6,
        "value": 18,
    },
    "auditor's honey cake": {
        "key": "an Auditor's Honey Cake",
        "aliases": ["honey cake", "cake", "auditor cake"],
        "plural": "Auditor's Honey Cakes",
        "desc": (
            "A dense square of spiced rye cake glazed with wildflower honey and "
            "measured to precisely 12 cm per side so no baker can skimp on the crust."
        ),
        "material": "baked pastry",
        "weight": 0.3,
        "value": 10,
    },
    "citadel tempered blade": {
        "key": "a Citadel-Tempered Blade",
        "aliases": ["citadel blade", "tempered blade", "blade"],
        "plural": "Citadel-Tempered Blades",
        "desc": (
            "A crisp 85 cm arming sword folded twice in coal-fire and quenched in "
            "salted oil. Its balance sits cleanly two centimetres above the crossguard."
        ),
        "material": "tempered steel",
        "weight": 1.3,
        "value": 28,
    },
    "butcher's heavy cleaver": {
        "key": "a King Aldric's Heavy Cleaver",
        "aliases": ["cleaver", "heavy cleaver", "butcher cleaver"],
        "plural": "King Aldric's Heavy Cleavers",
        "desc": (
            "A broad 45 cm iron cleaver weighing 1.8 kg, honed to a gleaming bevel "
            "and wrapped in ribbed ox-hide at the tang."
        ),
        "material": "forged iron",
        "weight": 1.8,
        "value": 26,
    },
    "chamomile aura tonic": {
        "key": "a phial of Chamomile Aura Tonic",
        "aliases": ["tonic", "chamomile tonic", "aura tonic"],
        "plural": "phials of Chamomile Aura Tonic",
        "desc": (
            "A translucent green bottle smelling strongly of chamomile blossoms, "
            "crushed lavender, and unwarranted spiritual optimism."
        ),
        "material": "herbal infusion",
        "weight": 0.25,
        "value": 12,
    },
    "rose quartz charm": {
        "key": "a Rose Quartz Charm",
        "aliases": ["quartz", "quartz charm", "rose quartz"],
        "plural": "Rose Quartz Charms",
        "desc": (
            "A thumb-sized pebble of pale pink quartz wrapped in braided hemp cord. "
            "It feels faintly warm against the palm."
        ),
        "material": "rose quartz",
        "weight": 0.08,
        "value": 16,
    },
    "scandalous broadsheet": {
        "key": "a Scandalous Valenholm Broadsheet",
        "aliases": ["broadsheet", "paper", "scandal"],
        "plural": "Scandalous Valenholm Broadsheets",
        "desc": (
            "A damp sheet of cheap rag paper packed with anonymous whispers about "
            "guild masters, crooked dice in the Drowned Dragon, and the latest Ascendancy gossip."
        ),
        "material": "printed paper",
        "weight": 0.04,
        "value": 9,
    },
    "palindrome ring": {
        "key": "a Brass Palindrome Ring",
        "aliases": ["palindrome ring", "ring", "brass ring"],
        "plural": "Brass Palindrome Rings",
        "desc": (
            "A bright brass band engraved inside and out with 'LEVEL NOON RADAR'. "
            "It spins with suspicious ease around the finger."
        ),
        "material": "brass",
        "weight": 0.03,
        "value": 20,
    },
    "silver moon phial": {
        "key": "a Silver Moon Phial",
        "aliases": ["moon phial", "phial", "silver phial"],
        "plural": "Silver Moon Phials",
        "desc": (
            "A slender crystal ampoule filled with rainwater gathered under the full "
            "Silver Moon. Faint sparks drift across its meniscus."
        ),
        "material": "crystal and moonlight",
        "weight": 0.15,
        "value": 22,
    },
    "ironclad garrison cloak": {
        "key": "an Ironclad Garrison Cloak",
        "aliases": ["garrison cloak", "ironclad cloak", "cloak"],
        "plural": "Ironclad Garrison Cloaks",
        "desc": (
            "A heavy slate-grey wool cloak reinforced along the shoulders with sewn "
            "iron rings, weighing 2.1 kg and built for foul weather and foul company."
        ),
        "material": "reinforced wool",
        "weight": 2.1,
        "value": 24,
    },
}


def _sys_id(npc):
    if npc is None:
        return ""
    for sid in NPC_LOYALTIES:
        if npc.tags.has(sid, category="systems_id"):
            return sid
    return getattr(npc.db, "systems_id", "") or ""


def loyalty_spec(npc):
    return NPC_LOYALTIES.get(_sys_id(npc))


def mood_for(npc):
    """
    Return (mood_key, price_mult, greeting, unlock_secret) for an NPC based on
    the sitting Sovereign Monarch and any active Regicide Backlash.
    """
    spec = loyalty_spec(npc)
    if not spec:
        return "neutral", 1.0, "", False

    try:
        from world import dm_persona, throne
        active = dm_persona.active_slug()
        backlash = throne.active_backlash()
        slain = throne.is_monarch_slain()
    except Exception:
        active, backlash, slain = "", "", False

    if backlash == "absolute_chaos":
        mult = round(random.uniform(0.55, 1.75), 2)
        greet = spec.get("chaos_greeting") or (
            "%s glances nervously at the street. 'With President Halden dead, nobody "
            "keeps honest ledgers anymore! Prices are pure chaos today!'" % npc.key
        )
        return "chaos", mult, greet, False

    if not slain and active == spec["favors"]:
        return "happy", 0.80, spec["happy_greeting"], True

    return "grumpy", 1.15, spec["grumpy_greeting"], False


# ------------------------------------------------------------ Starter-Ward Sanctuary Rationing
# During Regicide Backlash (President Halden's Absolute Chaos) prices swing wildly.
# Newbies must never be soft-locked out of food, so basic starter rations sold by
# starter-ward vendors stay at fair base prices for Level 1 to 5 characters.
# High-tier gear, secret menus and outer vendors still swing with the chaos.
SANCTUARY_MAX_LEVEL = 5
SANCTUARY_RATIONS = ("loaf of bread", "flask of spring water", "valenholm ale")
SANCTUARY_VENDORS = ("venue_orla", "venue_baker")


def sanctuary_active():
    try:
        from world import throne
        return throne.active_backlash() == "absolute_chaos"
    except Exception:
        return False


def is_sanctuary_ration(npc, item_name, is_secret, buyer):
    if is_secret or buyer is None:
        return False
    if not sanctuary_active():
        return False
    if _sys_id(npc) not in SANCTUARY_VENDORS:
        return False
    if item_name not in SANCTUARY_RATIONS:
        return False
    lvl = int(getattr(buyer.db, "level", 1) or 1)
    return lvl <= SANCTUARY_MAX_LEVEL


def effective_stock(npc, buyer=None):
    """
    Return (mood_key, greeting, [(item_name, adjusted_price, is_secret), ...]).
    Pass the buyer so Starter-Ward Sanctuary Rationing can protect newbies.
    """
    mood, mult, greeting, unlock_secret = mood_for(npc)
    items = []
    for name, base_price in (npc.db.sells or []):
        if mood == "chaos" and is_sanctuary_ration(npc, name, False, buyer):
            items.append((name, max(1, int(base_price)), False))
            continue
        adj = max(1, int(round(base_price * mult)))
        items.append((name, adj, False))
    if unlock_secret:
        spec = loyalty_spec(npc)
        for name, base_price in (spec.get("secret_sells") or []):
            adj = max(1, int(round(base_price * mult)))
            items.append((name, adj, True))
    if buyer is not None:
        try:
            from world import stat_engine

            items = [(n, stat_engine.buy_price(buyer, p), sec) for n, p, sec in items]
        except Exception:
            pass
    return mood, greeting, items
