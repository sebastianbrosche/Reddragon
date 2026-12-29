"""
Lucky Lever slot machine, south of Gnosis's Shrine (29 Dec 2026).

  press button, pull lever, play, spin, gamble

Costs 10 gold per pull. At most one pull per 2 seconds per character.
"""

import random
import time

COST = 10
PULL_GAP = 2.0

NEWBIE_GEAR = ("wooden dagger", "iron knife", "iron dagger", "bone shortsword",
               "wooden club", "leather vest", "small wooden shield")
BETTER_GEAR = ("iron shortsword", "iron longsword", "iron chain shirt", "large wooden shield")
JACKPOT_GEAR = ("glowing runesword", "enchanted leather vest", "coral blade")

JUNK_LINES = (
    "The wheels spin and stop on three boots. Nothing. The machine looks smug.",
    "Clunk. A skull, a boot, a lemon. You win nothing, generously.",
    "The lever squeaks. The wheels shrug. No prize.",
    "Three skulls grin at you. They keep the gold.",
    "The machine whirs, thinks about it, and decides against you.",
    "A boot, a fish, a boot. The fish looks disappointed too.",
    "Nothing. The machine thanks you for your donation.",
    "The wheels stop on junk. Honest junk, but junk.",
    "Whirr, clack, nothing. Try again, says the lever.",
    "The machine pays out a small puff of dust.",
    "Two skulls and a boot. Close, if close meant anything.",
    "The lever snaps back. Your gold does not.",
    "A lemon. Just a lemon. The machine is not sorry.",
    "The wheels spin beautifully and deliver nothing.",
    "Clunk. The machine hums a little victory tune.",
    "No prize. The lantern flickers in secondhand embarrassment.",
    "The machine considers your gold a gift.",
    "Three boots. Somewhere, a cobbler laughs.",
    "Nothing this time. The odds were never your friend.",
    "The wheels stop. The prize slot stays empty.",
    "A skull winks. You lose, politely.",
    "The machine rattles and keeps everything.",
)


def machine_here(char):
    room = getattr(char, "location", None)
    if room is None:
        return None
    for o in room.contents:
        if getattr(o.db, "slot_machine", False):
            return o
    return None


def _spawn(name, char):
    from world import shop_economy, evennia_systems as sysmod

    shop_economy.register_goods()
    if name not in sysmod.GOODS:
        return None
    return sysmod.spawn_good(name, char)


def pull(char, rng=None):
    from world import shop_economy

    rng = rng or random
    if machine_here(char) is None:
        char.msg("There is no slot machine here.\nIt is south of Gnosis's Shrine.")
        return None
    now = time.time()
    last = float(getattr(char.ndb, "slot_last_pull", 0) or 0)
    if now - last < PULL_GAP:
        char.msg("The wheels are still spinning. Wait a moment.")
        return None
    if shop_economy.purse(char) < COST:
        char.msg("A pull costs %d gold. You carry %s." % (COST, shop_economy.gold_text(shop_economy.purse(char))))
        return None
    char.ndb.slot_last_pull = now
    shop_economy.add_purse(char, -COST)
    roll = rng.random() * 100
    result = None
    if roll < 55:
        char.msg(rng.choice(JUNK_LINES))
        result = "junk"
    elif roll < 75:
        gold = rng.randint(5, 30)
        shop_economy.add_purse(char, gold)
        char.msg("The wheels clink. %d gold rattles into the tray." % gold)
        result = "gold"
    elif roll < 93:
        name = rng.choice(NEWBIE_GEAR)
        obj = _spawn(name, char)
        char.msg("The wheels line up. %s drops into the tray, and you take it." % (obj.key if obj else name))
        result = "gear"
    elif roll < 99:
        name = rng.choice(BETTER_GEAR)
        obj = _spawn(name, char)
        char.msg("Bells ring softly. A better prize: %s. You take it." % (obj.key if obj else name))
        result = "better"
    else:
        name = rng.choice(JACKPOT_GEAR)
        obj = _spawn(name, char)
        if obj is not None:
            obj.db.magic = True
        char.msg("|cJACKPOT!|n The machine groans and yields |c%s|n." % (obj.key if obj else name))
        result = "jackpot"
    char.msg("You carry %s." % shop_economy.gold_text(shop_economy.purse(char)))
    try:
        from world import onboarding_quests

        onboarding_quests.mark_step(char, "slot")
    except Exception:
        pass
    return result
