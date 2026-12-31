"""
Beast and vermin body parts for HOLM (Gnosis rebalance, 29 Dec 2026).

Every beast or vermin kill (a non-sentient monster that leaves a corpse) leaves
one sellable body part inside its corpse: a rat tail, wolf pelt, spider fang,
bat wing and so on, fitting the species. Parts are plain GameItems with a base
value set so a normal character (Charisma 10, no Reputation, no Haggle) is paid
40 to 60 gold by any shop that buys goods, after the shop sell formula
(base * SELL_RATIO 0.40 * (1 + price shift)).

Parts sit in the corpse, so autoloot and the loot command pick them up.
They work with sell, sell all and keep like any other item.
"""

from evennia.utils.create import create_object

PART_TAG_CAT = "beast_part"

# part id: (item key, base value, weight kg, short description)
# Sell price for a normal character = round(base * 0.40): base 100 -> 40 gold,
# base 125 -> 50 gold, base 150 -> 60 gold.
PARTS = {
    "rat_tail": ("a rat tail", 100, 0.05, "A long, bald rat tail. Tanners and alchemists pay well for these."),
    "wolf_pelt": ("a wolf pelt", 150, 1.2, "A thick, warm pelt, neatly taken. Furriers pay top gold for it."),
    "spider_fang": ("a spider fang", 125, 0.05, "A curved spider fang, still glossy with dried venom."),
    "bat_wing": ("a bat wing", 105, 0.04, "A leathery bat wing, thin as old parchment."),
    "beetle_shell": ("a beetle shell", 110, 0.1, "A hard, shiny beetle shell that clicks when tapped."),
    "cockroach_shell": ("a cockroach shell", 100, 0.002, "A tiny brown shell, somewhat flatter than its owner preferred."),
    "slime_jelly": ("a blob of slime jelly", 100, 0.3, "A quivering blob of slime jelly in a skin that refuses to leak."),
    "termite_mandible": ("a termite mandible", 115, 0.03, "A serrated termite mandible, sharp enough to shave wood."),
    "crab_claw": ("a crab claw", 120, 0.2, "A heavy crab claw. The meat inside is a bonus."),
    "snake_skin": ("a snake skin", 130, 0.15, "A shed-smooth snake skin with a fine scale pattern."),
    "bird_feather": ("a bundle of bird feathers", 100, 0.05, "A bundle of clean feathers, good for fletching and pillows."),
    "frog_leg": ("a pair of frog legs", 105, 0.1, "A pair of plump frog legs. Inns buy them by the dozen."),
    "boar_tusk": ("a boar tusk", 145, 0.3, "A curved boar tusk, yellowed and very hard."),
    "hare_foot": ("a hare foot", 110, 0.08, "A lucky hare foot. Lucky for the seller, at least."),
    "fox_brush": ("a fox brush", 140, 0.3, "A bushy fox tail with a pale tip."),
    "fish_scale": ("a handful of fish scales", 100, 0.05, "A handful of glittering fish scales."),
    "snail_shell": ("a snail shell", 100, 0.1, "A spiral snail shell, polished by rain."),
    "moth_wing": ("a moth wing", 105, 0.01, "A dusty moth wing patterned like an old carpet."),
    "cat_whiskers": ("a tuft of cat whiskers", 110, 0.01, "A tuft of stiff cat whiskers, prized by wand makers."),
    "goat_horn": ("a goat horn", 135, 0.4, "A ridged goat horn, good for cups and knife handles."),
    "sheep_wool": ("a fleece of sheep wool", 125, 0.8, "A soft fleece of wool, still smelling faintly of meadow."),
    "lobster_claw": ("a lobster claw", 130, 0.3, "A heavy lobster claw with a crushing grip."),
    "octopus_ink_sac": ("an octopus ink sac", 140, 0.1, "An octopus ink sac, full of very black ink."),
    "bone_shard": ("a bone shard", 115, 0.2, "A clean shard of old bone."),
    "brass_gear": ("a brass gear", 120, 0.2, "A small brass gear, still turning if you flick it."),
    "mushroom_cap": ("a mushroom cap", 105, 0.1, "A broad mushroom cap with spotted skin."),
    "wisp_essence": ("a vial of wisp essence", 150, 0.1, "A faint glow sealed in a tiny vial."),
    "bee_stinger": ("a bee stinger", 110, 0.01, "A barbed stinger with a drop of honey stuck to it."),
    "lizard_skin": ("a lizard skin", 115, 0.1, "A dry lizard skin with fine beaded scales."),
    "turtle_shell": ("a turtle shell", 145, 0.9, "A domed turtle shell, hard as a shield."),
    "hedgehog_spines": ("a bunch of hedgehog spines", 110, 0.05, "A bunch of sharp hedgehog spines."),
    "squirrel_tail": ("a squirrel tail", 105, 0.05, "A fluffy squirrel tail."),
    "grub_fat": ("a lump of grub fat", 100, 0.1, "A pale lump of grub fat, prized by candle makers."),
    "eel_skin": ("an eel skin", 120, 0.1, "A slippery eel skin, tough as wet leather."),
    "sea_urchin_spines": ("a cluster of sea urchin spines", 110, 0.05, "A cluster of purple sea urchin spines."),
    "scorpion_stinger": ("a scorpion stinger", 135, 0.03, "A hooked scorpion stinger."),
    "bear_claw": ("a bear claw", 150, 0.2, "A long bear claw."),
    "monkey_paw": ("a monkey paw", 125, 0.1, "A small monkey paw. Nobody has made a wish on it yet."),
    "glass_shard": ("a bright glass shard", 120, 0.1, "A bright shard of smooth glass."),
    "dough_lump": ("a lump of strange dough", 100, 0.3, "A lump of dough that twitches now and then."),
    "fairy_dust": ("a pinch of fairy dust", 150, 0.01, "A pinch of glittering dust."),
    "tentacle": ("a rubbery tentacle", 125, 0.3, "A rubbery tentacle with neat rows of suckers."),
    "cricket_leg": ("a cricket leg", 100, 0.01, "A long, spiny cricket leg."),
    "mole_paw": ("a mole paw", 110, 0.05, "A broad mole paw with digging claws."),
    "centipede_legs": ("a string of centipede legs", 110, 0.02, "A string of tiny centipede legs."),
    "flea_husk": ("a dead flea", 100, 0.01, "A dead flea. Even dead, it looks ready to jump."),
    "mite_husk": ("a dead mite", 100, 0.01, "A dead mite, barely visible. Sisong will need her glasses."),
    "mantis_claw": ("a mantis claw", 115, 0.01, "A folded, spiny mantis claw, still in prayer position."),
}

# Keyword -> part id. First match wins, so specific words come first.
KEYWORD_PARTS = (
    ("termite", "termite_mandible"),
    ("dough", "dough_lump"),
    ("lump", "dough_lump"),
    ("alate", "termite_mandible"),
    ("termite", "termite_mandible"),
    ("rat", "rat_tail"),
    ("mouse", "rat_tail"),
    ("vole", "rat_tail"),
    ("dormouse", "rat_tail"),
    ("wolf", "wolf_pelt"),
    ("hound", "wolf_pelt"),
    ("dog", "wolf_pelt"),
    ("pup", "wolf_pelt"),
    ("hyena", "wolf_pelt"),
    ("spider", "spider_fang"),
    ("widow", "spider_fang"),
    ("bat", "bat_wing"),
    ("termite", "termite_mandible"),
    ("cockroach", "cockroach_shell"),
    ("roach", "cockroach_shell"),
    ("beetle", "beetle_shell"),
    ("weevil", "beetle_shell"),
    ("scarab", "beetle_shell"),
    ("woodlouse", "beetle_shell"),
    ("slime", "slime_jelly"),
    ("ooze", "slime_jelly"),
    ("jelly", "slime_jelly"),
    ("puff", "slime_jelly"),
    ("bloom", "slime_jelly"),
    ("blob", "slime_jelly"),
    ("lobster", "lobster_claw"),
    ("crayfish", "crab_claw"),
    ("crab", "crab_claw"),
    ("shrimp", "crab_claw"),
    ("adder", "snake_skin"),
    ("snake", "snake_skin"),
    ("viper", "snake_skin"),
    ("serpent", "snake_skin"),
    ("eel", "eel_skin"),
    ("scorpion", "scorpion_stinger"),
    ("bee", "bee_stinger"),
    ("wasp", "bee_stinger"),
    ("hornet", "bee_stinger"),
    ("moth", "moth_wing"),
    ("butterfly", "moth_wing"),
    ("cricket", "cricket_leg"),
    ("grasshopper", "cricket_leg"),
    ("flea", "flea_husk"),
    ("mantis", "mantis_claw"),
    ("dragonfly", "moth_wing"),
    ("centipede", "centipede_legs"),
    ("caterpillar", "grub_fat"),
    ("grub", "grub_fat"),
    ("worm", "grub_fat"),
    ("leech", "grub_fat"),
    ("maggot", "grub_fat"),
    ("silverfish", "beetle_shell"),
    ("ant", "beetle_shell"),
    ("alate", "beetle_shell"),
    ("mite", "mite_husk"),
    ("octopus", "octopus_ink_sac"),
    ("cuttlefish", "octopus_ink_sac"),
    ("squid", "octopus_ink_sac"),
    ("tentacle", "tentacle"),
    ("urchin", "sea_urchin_spines"),
    ("starfish", "sea_urchin_spines"),
    ("cucumber", "slime_jelly"),
    ("jellyfish", "slime_jelly"),
    ("nudibranch", "slime_jelly"),
    ("snail", "snail_shell"),
    ("clam", "snail_shell"),
    ("nautilus", "snail_shell"),
    ("turtle", "turtle_shell"),
    ("tortoise", "turtle_shell"),
    ("frog", "frog_leg"),
    ("toad", "frog_leg"),
    ("newt", "lizard_skin"),
    ("salamander", "lizard_skin"),
    ("lizard", "lizard_skin"),
    ("boar", "boar_tusk"),
    ("pig", "boar_tusk"),
    ("bear", "bear_claw"),
    ("cub", "bear_claw"),
    ("hare", "hare_foot"),
    ("rabbit", "hare_foot"),
    ("fox", "fox_brush"),
    ("weasel", "fox_brush"),
    ("marten", "fox_brush"),
    ("otter", "fox_brush"),
    ("badger", "fox_brush"),
    ("squirrel", "squirrel_tail"),
    ("hedgehog", "hedgehog_spines"),
    ("mole", "mole_paw"),
    ("monkey", "monkey_paw"),
    ("cat", "cat_whiskers"),
    ("kitten", "cat_whiskers"),
    ("tabby", "cat_whiskers"),
    ("tom", "cat_whiskers"),
    ("sheep", "sheep_wool"),
    ("lamb", "sheep_wool"),
    ("goat", "goat_horn"),
    ("owl", "bird_feather"),
    ("crow", "bird_feather"),
    ("gull", "bird_feather"),
    ("seagull", "bird_feather"),
    ("pigeon", "bird_feather"),
    ("goose", "bird_feather"),
    ("hawk", "bird_feather"),
    ("magpie", "bird_feather"),
    ("heron", "bird_feather"),
    ("kingfisher", "bird_feather"),
    ("vulture", "bird_feather"),
    ("flamingo", "bird_feather"),
    ("sandpiper", "bird_feather"),
    ("jackdaw", "bird_feather"),
    ("woodpecker", "bird_feather"),
    ("bird", "bird_feather"),
    ("fish", "fish_scale"),
    ("guppy", "fish_scale"),
    ("minnow", "fish_scale"),
    ("perch", "fish_scale"),
    ("sardine", "fish_scale"),
    ("clownfish", "fish_scale"),
    ("lionfish", "fish_scale"),
    ("pufferfish", "fish_scale"),
    ("anglerfish", "fish_scale"),
    ("stingray", "fish_scale"),
    ("seahorse", "fish_scale"),
    ("cavefish", "fish_scale"),
    ("skeleton", "bone_shard"),
    ("bone", "bone_shard"),
    ("rib", "bone_shard"),
    ("marrow", "bone_shard"),
    ("wight", "bone_shard"),
    ("husk", "bone_shard"),
    ("dweller", "bone_shard"),
    ("shroom", "mushroom_cap"),
    ("fungus", "mushroom_cap"),
    ("toadstool", "mushroom_cap"),
    ("mycelium", "mushroom_cap"),
    ("mold", "mushroom_cap"),
    ("spore", "mushroom_cap"),
    ("dough", "dough_lump"),
    ("pastry", "dough_lump"),
    ("wisp", "wisp_essence"),
    ("sprite", "fairy_dust"),
    ("shade", "wisp_essence"),
    ("lantern", "wisp_essence"),
    ("elemental", "wisp_essence"),
    ("glass", "glass_shard"),
    ("mirror", "glass_shard"),
    ("gear", "brass_gear"),
    ("golem", "brass_gear"),
    ("construct", "brass_gear"),
    ("clockwork", "brass_gear"),
    ("tin", "brass_gear"),
    ("brass", "brass_gear"),
    ("windup", "brass_gear"),
    ("marionette", "brass_gear"),
    ("doll", "brass_gear"),
    ("ballerina", "brass_gear"),
    ("soldier", "brass_gear"),
    ("horse", "brass_gear"),
    ("broom", "brass_gear"),
    ("jack", "brass_gear"),
    ("mimic", "brass_gear"),
    ("gargoyle", "bone_shard"),
    ("creeper", "slime_jelly"),
    ("stole", "sheep_wool"),
    ("vine", "mushroom_cap"),
)

# Anatomy archetype fallback when no keyword matches.
ANATOMY_PARTS = {
    "quadruped": "wolf_pelt",
    "avian": "bird_feather",
    "arachnid": "beetle_shell",
    "serpent": "snake_skin",
    "aquatic": "fish_scale",
    "amorphous": "slime_jelly",
    "skeletal": "bone_shard",
    "construct": "brass_gear",
    "spectral": "wisp_essence",
    "humanoid": "bone_shard",
}


def part_for_monster(monster):
    """Return the part id this monster leaves, or None if it leaves none."""
    from world import monsters

    if monster is None:
        return None
    db = monster.db
    if getattr(db, "is_reanimated", False) or getattr(db, "no_corpse", False):
        return None
    if monsters.is_sentient_monster(monster):
        return None
    ident = " ".join(
        str(x or "").lower()
        for x in (getattr(db, "monster_id", ""), getattr(db, "short_name", ""), monster.key)
    ).replace("_", " ")
    words = ident.replace("-", " ").split()

    def hit(kw, w):
        if kw == w:
            return True
        # Compound names such as honeybee, glowworm or starfish.
        return len(kw) >= 3 and len(w) > len(kw) and (w.endswith(kw) or (len(kw) >= 5 and w.startswith(kw)))

    # Species words that beat the last noun (a termite soldier is a termite).
    for kw, part in (("termite", "termite_mandible"), ("dough", "dough_lump")):
        if kw in words:
            return part
    # The last noun names the creature (cave bat pup is a bat pup, mouser hound is a hound).
    if words:
        for kw, part in KEYWORD_PARTS:
            if hit(kw, words[-1]):
                return part
    for kw, part in KEYWORD_PARTS:
        if any(hit(kw, w) for w in words):
            return part
    arch = str(getattr(db, "anatomy_profile", "") or "")
    return ANATOMY_PARTS.get(arch, "bone_shard")


def make_part(part_id, location):
    """Create one body part item at location."""
    key, base, weight, desc = PARTS[part_id]
    # Build the part first, then move it in, so inventory hooks see beast_part.
    obj = create_object("typeclasses.items.GameItem", key=key)
    noun = key.split()[-1]
    obj.aliases.add(noun)
    obj.aliases.add(key[2:] if key.startswith("a ") else key)
    obj.db.desc = desc
    obj.db.category = "general"
    obj.db.weight = float(weight)
    obj.db.value = int(base)
    obj.db.shop_base_price = int(base)
    obj.db.beast_part = True
    obj.db.beast_part_id = part_id
    obj.db.from_corpse = True
    obj.tags.add(part_id, category=PART_TAG_CAT)
    if location is not None:
        obj.move_to(location, quiet=True)
    return obj


def drop_part_in_corpse(monster, corpse):
    """Put one sellable body part inside the corpse of a beast or vermin."""
    if corpse is None:
        return None
    part_id = part_for_monster(monster)
    if not part_id:
        return None
    from world.economy_balance import curve, is_elf_forest

    # Elf Forest keeps its established rewards, including its generic remains.
    if is_elf_forest(monster):
        return make_part(part_id, corpse)
    obj = make_part(part_id, corpse)
    factor = curve("beast", monster.db.level or 1)
    value = max(1, int(round(int(obj.db.value) * factor)))
    obj.db.value = value
    obj.db.shop_base_price = value
    return obj
