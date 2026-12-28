"""
Evennia-native weird corpse dining buffs for HOLM.

Uses evennia.contrib.rpg.buffs.BaseBuff and Character.buffs (BuffHandler) so
timed 2-minute funny effects from eating slimes, oozes, insects, fungi, wisps,
or undead live on Evennia's native buff architecture instead of custom timers.
"""

import random
from evennia.contrib.rpg.buffs import BaseBuff

WEIRD_CORPSE_DURATION = 120  # 2 minutes

WEIRD_CORPSE_KEYWORDS = (
    "slime", "ooze", "jelly", "pudding", "blob", "gelatin", "amoeba",
    "spider", "arachnid", "tarantula", "scorpion", "widow",
    "insect", "beetle", "wasp", "ant", "hornet", "mantis", "roach", "cockroach",
    "moth", "bug", "fly", "larva", "maggot", "worm", "slug", "snail", "leech",
    "fungus", "fungal", "mushroom", "shroom", "mold", "spore", "myconid",
    "wisp", "sprite", "ghost", "specter", "spectre", "phantom", "ectoplasm",
    "undead", "skeleton", "skeletal", "zombie", "ghoul", "wight", "lich", "mummy",
    "imp", "gremlin", "gargoyle", "golem", "spark", "dough",
    "octopus", "squid", "jellyfish", "crab", "shrimp", "lobster", "crayfish", "pufferfish",
)

# 24 distinct weird-corpse 2-minute status effects: (key, label, onset_msg, wearoff_msg)
WEIRD_CORPSE_EFFECT_SPECS = (
    (
        "corpse_splurged",
        "Splurged",
        "Your stomach makes a wet, musical splurge. You feel weirdly gelatinous.",
        "Your insides stop sloshing. You are no longer Splurged.",
    ),
    (
        "corpse_translucent",
        "Mildly Translucent",
        "Your fingers turn faintly see-through in the light.",
        "Your skin regains its normal opacity. No longer Mildly Translucent.",
    ),
    (
        "corpse_squeaky",
        "Squeaky",
        "Every step you take now emits a tiny rubbery squeak.",
        "Your boots fall silent again. The Squeaky feeling fades.",
    ),
    (
        "corpse_glowing",
        "Glowing Slightly",
        "A faint bioluminescent sheen creeps across your knuckles.",
        "Your strange dim glow gutters out.",
    ),
    (
        "corpse_bouncy",
        "Bouncy",
        "Your knees feel alarmingly spring-loaded.",
        "Your knees settle back to normal stiffness. No longer Bouncy.",
    ),
    (
        "corpse_bubbles",
        "Hiccuping Bubbles",
        "You hiccup a small iridescent soap bubble.",
        "The last iridescent bubble pops. Your hiccups subside.",
    ),
    (
        "corpse_web_tongued",
        "Web-Tongued",
        "Sticky gossamer threads cling to the roof of your mouth.",
        "You spit out the last silk thread. No longer Web-Tongued.",
    ),
    (
        "corpse_static",
        "Static-Charged",
        "Your hair stands straight on end with a dry crackle.",
        "Your hair droops back down. The static charge dissipates.",
    ),
    (
        "corpse_floating",
        "Floating 2 cm Off the Floor",
        "Your heels lift 2 cm off the cobbles for no sensible reason.",
        "Gravity remembers you exist. Your boots touch down again.",
    ),
    (
        "corpse_spore_sneezy",
        "Spore-Sneezy",
        "You sneeze a tiny puff of harmless pale spores.",
        "Your sinuses clear. No more spore sneezes.",
    ),
    (
        "corpse_wobbly",
        "Wobbly Knees",
        "Your legs briefly remember what it felt like to be jelly.",
        "Your stance firms up. Your knees stop wobbling.",
    ),
    (
        "corpse_chitin_toothed",
        "Chitin-Toothed",
        "Your teeth click together like polished beetle shell.",
        "Your teeth feel like ordinary enamel again.",
    ),
    (
        "corpse_minty_ichor",
        "Minty-Ichor Breath",
        "Your breath smells strangely of peppermint and swamp moss.",
        "The bizarre minty-ichor aftertaste finally fades.",
    ),
    (
        "corpse_polka_dotted",
        "Polka-Dotted",
        "Faint lavender polka dots bloom across your forearms.",
        "The lavender polka dots fade from your skin.",
    ),
    (
        "corpse_echoing",
        "Echoing Voice",
        "Even your quiet breathing echoes as if you stood in a well.",
        "The hollow echo leaves your voice.",
    ),
    (
        "corpse_magnetized",
        "Magnetized",
        "Loose coins in your pouch rattle and cling to your belt buckle.",
        "Your belt buckle releases its grip on your loose change.",
    ),
    (
        "corpse_slimy",
        "Mildly Slimy",
        "A thin, slippery sheen coats your palms.",
        "Your palms dry out. No longer Mildly Slimy.",
    ),
    (
        "corpse_blinky",
        "Extra Blinky",
        "Your eyelids flutter twice on every blink like a startled toad.",
        "Your blinking returns to a normal rhythm.",
    ),
    (
        "corpse_glitter_burp",
        "Glitter-Burping",
        "You burp a tiny cloud of shimmering arcane dust.",
        "The shimmering burps finally settle down.",
    ),
    (
        "corpse_moss_eared",
        "Moss-Eared",
        "Tufts of soft green fuzz tickle the tips of your ears.",
        "The phantom ear-moss flakes away into nothing.",
    ),
    (
        "corpse_sideways_tilt",
        "Slightly Tilted",
        "The whole room feels tilted two degrees to the left.",
        "The horizon levels out. You feel upright again.",
    ),
    (
        "corpse_cold_shiver",
        "Cold-Blooded",
        "A sudden reptilian chill makes you crave a warm flat rock.",
        "Warmth returns to your fingertips. No longer Cold-Blooded.",
    ),
    (
        "corpse_humming",
        "Softly Humming",
        "Your ribcage vibrates with a low, pleasant kettle hum.",
        "The strange humming in your chest fades to silence.",
    ),
    (
        "corpse_purple_taste",
        "Tasting Purple",
        "For some inexplicable reason, your mouth tastes distinctly of purple.",
        "The taste of purple fades back into ordinary dungeon air.",
    ),
)

WEIRD_DINING_LINES = (
    "You slurp up a wobble of quivering goo. Questionable life choice.",
    "You scoop down a handful of strange translucent jelly.",
    "It crunches like stale brittle and tastes like copper.",
    "It dissolves on your tongue with a faint fizz.",
    "You chew bravely through something that definitely chewed back once.",
    "It slides down with the texture of cold porridge and bad decisions.",
    "You swallow a rubbery morsel that briefly hums in your throat.",
    "It tastes like wet moss, lightning, and mild regret.",
    "You choke down a spongy chunk that smells faintly of cellar stone.",
    "It snaps between your teeth like dried kelp and sparks slightly.",
    "You slurp a chilly spoonful of ectoplasmic residue.",
    "It has the consistency of warm wax and the aftertaste of rain.",
    "You nibble down a crusty shell bit with heroic stubbornness.",
    "It pops like a tiny blister of sour pond water.",
    "You gulp down a fibrous lump that tickles all the way down.",
    "It tastes like burnt sugar, chalk, and something unnameable.",
    "You swallow a slippery ribbon that refuses to sit still.",
    "It crumbles like dry fungus and leaves your tongue tingling.",
    "You munch through a chewy bit of chitin like an adventurous goblin.",
    "It goes down cold, fizzy, and deeply suspicious.",
)


class WeirdCorpseBaseBuff(BaseBuff):
    """Base Evennia BuffHandler buff for 2-minute funny weird-corpse effects."""

    duration = WEIRD_CORPSE_DURATION
    maxstacks = 1
    refresh = True
    is_weird_corpse_buff = True
    onset_msg = ""
    wearoff_msg = ""

    def at_apply(self, *args, **kwargs):
        if self.owner and self.onset_msg:
            self.owner.msg("|m%s|n" % self.onset_msg)

    def at_expire(self, *args, **kwargs):
        if self.owner and self.wearoff_msg:
            self.owner.msg("|x%s|n" % self.wearoff_msg)


WEIRD_CORPSE_BUFFS = []
WEIRD_CORPSE_BUFF_BY_KEY = {}

for _key, _label, _onset, _wearoff in WEIRD_CORPSE_EFFECT_SPECS:
    _cls_name = "WeirdCorpseBuff_" + _key
    _cls = type(
        _cls_name,
        (WeirdCorpseBaseBuff,),
        {
            "key": _key,
            "name": _label,
            "flavor": _onset,
            "onset_msg": _onset,
            "wearoff_msg": _wearoff,
            "duration": WEIRD_CORPSE_DURATION,
            "maxstacks": 1,
            "refresh": True,
        },
    )
    globals()[_cls_name] = _cls
    WEIRD_CORPSE_BUFFS.append(_cls)
    WEIRD_CORPSE_BUFF_BY_KEY[_key] = _cls


def is_weird_corpse(corpse):
    """Return True if corpse came from a slime, ooze, insect, spider, fungus, wisp, undead, etc."""
    if corpse is None:
        return False
    if getattr(corpse.db, "is_undead", False):
        return True
    blob = " ".join(
        str(x or "")
        for x in (
            getattr(corpse, "key", ""),
            getattr(corpse.db, "short_name", ""),
            getattr(corpse.db, "mob_key", ""),
            getattr(corpse.db, "species", ""),
            getattr(corpse.db, "anatomy_type", ""),
        )
    ).lower()
    if any(k in blob for k in WEIRD_CORPSE_KEYWORDS):
        return True
    try:
        from world import anatomy
        if anatomy.is_amorphous(corpse):
            return True
    except Exception:
        pass
    return False


def pick_weird_dining_line(rng=None):
    rng = rng or random
    return rng.choice(WEIRD_DINING_LINES)


def apply_weird_corpse_buff(char, rng=None):
    """Apply a random 2-minute funny weird-corpse buff via Evennia BuffHandler.

    Returns (buff_label, onset_msg) or (None, "") if char has no BuffHandler.
    """
    rng = rng or random
    buff_cls = rng.choice(WEIRD_CORPSE_BUFFS)
    handler = getattr(char, "buffs", None)
    if handler is not None:
        try:
            handler.add(buff_cls, duration=WEIRD_CORPSE_DURATION, to_cache={"weird_corpse": True})
            return buff_cls.name, buff_cls.onset_msg
        except Exception:
            pass
    return buff_cls.name, buff_cls.onset_msg


def active_corpse_buff_labels(char):
    """Return list of active weird-corpse buff labels on char (pruning expired ones)."""
    handler = getattr(char, "buffs", None)
    if handler is None:
        return []
    labels = []
    try:
        handler.cleanup()
        for buff in handler.get_all().values():
            if getattr(buff, "is_weird_corpse_buff", False) or buff.key in WEIRD_CORPSE_BUFF_BY_KEY:
                labels.append(buff.name)
    except Exception:
        pass
    return labels
