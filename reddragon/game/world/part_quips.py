"""Deadpan quips when a player picks up a beast part (Sebastian 29 Dec 2026).

Plain text only (color is reserved for warnings). Specific parts get their own
pools; everything else draws from a generic pool. Not every pickup quips, so
it stays fresh instead of spammy.
"""
import random

SPECIFIC_CHANCE = 0.6
GENERIC_CHANCE = 0.25

GENERIC = (
    "Yuck.",
    "Lovely. Into the bag it goes.",
    "It is still warm. Try not to think about it.",
    "Sisong will pay for this. Nobody else would.",
    "Your mother would be so proud.",
    "Somewhere, a tanner smiles.",
    "That is going to smell by tomorrow.",
    "You wipe your hands on your trousers. It does not help.",
    "Adventuring is glamorous, they said.",
    "The bards never sing about this part.",
    "Gold is gold, even when it is sticky.",
    "You try not to make eye contact with it.",
    "A fine addition to your collection of regrets.",
    "It squelches. Of course it squelches.",
    "You will wash your hands later. Probably.",
    "Grim work, but it pays.",
    "Your pack now smells like a butcher's apron.",
    "Somebody has to do it. Today that somebody is you.",
    "Heroism, one sticky trophy at a time.",
    "You hold it at arm's length. Your arms are not long enough.",
    "Nothing says hero like a pocket full of giblets.",
    "Your backpack sighs.",
)

SPECIFIC = {
    "frog_leg": (
        "Find a Frenchman. He will know what to do with these.",
        "Somewhere a French chef just felt a disturbance.",
        "Fry these in garlic and butter and you have a delicacy.",
        "Ooh la la. Dinner, if you know a good cook.",
        "They are still twitching. Very fresh.",
        "A French innkeeper would weep with joy.",
    ),
    "rat_tail": (
        "Bald, long and faintly greasy. Lovely.",
        "It is still swinging. Stop looking at it.",
        "The rat will not miss it. The rat is past missing things.",
        "Forty gold for a tail. The economy is strange.",
    ),
    "cat_whiskers": (
        "Wand makers love these. Cats do not.",
        "Somewhere, every cat in Valenholm glares at you.",
        "Bad luck, surely. Then again, gold is gold.",
    ),
    "monkey_paw": (
        "Do not make a wish. Seriously.",
        "It curls a finger. You decide you imagined it.",
        "Every story with one of these ends badly.",
    ),
    "hare_foot": (
        "Lucky for you. Not so lucky for the hare.",
        "Supposedly lucky. The hare would disagree.",
    ),
    "slime_jelly": (
        "It wobbles. You wobble back. Nobody wins.",
        "It is trying to crawl out of your hand.",
        "Do not eat it. People have tried.",
    ),
    "bee_stinger": (
        "Careful. It still has opinions.",
        "There is honey on it. Do not lick it.",
    ),
    "wolf_pelt": (
        "Warm, thick and only a little bloody.",
        "A furrier will pay well. The wolf paid more.",
    ),
    "octopus_ink_sac": (
        "Squeeze it and you will be writing letters for a year.",
        "Do not squeeze it. Too late.",
    ),
    "mushroom_cap": (
        "Do not eat this one. Probably.",
        "It smells like a forest floor and a bad idea.",
    ),
    "brass_gear": (
        "It still turns. Someone built that rat-trap well.",
        "A gear from a monster. Do not ask how.",
    ),
    "crab_claw": (
        "Free lunch inside, if you can crack it.",
        "It snaps shut once more, out of habit.",
    ),
    "snail_shell": (
        "Empty. You hope.",
        "Someone's former house. Now your property.",
    ),
    "bat_wing": (
        "Every witch in the realm wants one of these.",
        "Thin as parchment and twice as creepy.",
    ),
    "spider_fang": (
        "Still glossy with venom. Hold it by the blunt end.",
        "Eight legs, two fangs and zero friends.",
    ),
}


def quip_for(part_id, rng=None):
    """Return a quip line or None (chance-gated so it never spams)."""
    rng = rng or random
    pool = SPECIFIC.get(str(part_id or ""))
    if pool:
        if rng.random() < SPECIFIC_CHANCE:
            return rng.choice(pool)
        return None
    if rng.random() < GENERIC_CHANCE:
        return rng.choice(GENERIC)
    return None


def on_pickup(obj, getter, source=None):
    """Message the getter a quip when they take a beast part from a corpse or the ground."""
    if getter is None or not getattr(getter, "has_account", False):
        return
    if not getattr(obj.db, "beast_part", False):
        return
    if source is not None and getattr(source, "has_account", False):
        return  # handed over by another player, no quip
    line = quip_for(getattr(obj.db, "beast_part_id", ""))
    if line:
        # During loot the quip waits until after the loot line (one per loot).
        held = getattr(getter.ndb, "loot_quips", None)
        if isinstance(held, list):
            held.append(line)
        else:
            # Sebastian 29 Dec: the pickup line always comes first, the quip after.
            from evennia.utils import delay
            delay(0.3, getter.msg, line)
