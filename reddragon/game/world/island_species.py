"""HOLM island species palette (Sebastian, 31 Dec 2026).

Pure rules shared by area loading, the monster spawn guard and the live
database migration. Internal monster ids, loot and combat values are never
changed by a reskin.
"""

import copy
import re
from functools import lru_cache

VERSION = 1

# island -> display name, humanoid replacement, beast replacement, lore
ISLANDS = {
    "gnosis": ("Gnosis", "shroomling", "meadow hare",
               "A mild starter island. Kobolds live in their village among fungal shroomlings, hares, pond toads and garden beetles."),
    "aethelgard": ("Aethelgard", "goblin", "bristle boar",
                   "The main island. Goblins hold the Goblin Mounds beyond the capital, among boars, badgers and city dogs and cats."),
    "misty_islands": ("Misty Islands", "elf", "silver owl",
                      "The only home of the elves. The Elf Forest, its gold and its silver birches are theirs."),
    "ironcoast_isle": ("Ironcoast Isle", "dwarf", "rust beetle",
                       "Ironworks and granite vaults. Dwarves and gnomes dig the halls and build the iron machines that guard them."),
    "verdant_holm": ("Verdant Holm", "ogre", "jungle panther",
                     "Formerly mapped as Emerald. Ogres rule Ogre Town and the surrounding villages in the hot jungle."),
    "ravenmoor": ("Ravenmoor", "ghoul", "grave spider",
                  "Fog and graveyards. The dead of Ravenmoor decline to stay buried."),
    "sunward_cape": ("Sunward Cape", "lizardman", "sun scorpion",
                     "Warm limestone cliffs and shifting sands, home to lizardmen, scorpions and giant bees."),
    "frostmere": ("Frostmere", "troll", "rime bear",
                  "The cold north. Trolls, frost giants, ettins and yetis share the glaciers, reluctantly."),
    "north_twin_holm": ("North Twin Holm", "harpy", "lighthouse griffin",
                        "Cliffs around an old lighthouse, nested by harpies and griffins."),
    "south_twin_holm": ("South Twin Holm", "sahuagin", "reef crab",
                        "A low southern shore around a corsair wreck, claimed by sahuagin and shell creatures."),
    "ashenreach_archipelago": ("Ashenreach Archipelago", "orc", "ash salamander",
                               "Volcanic skerries. Orc clans forge their weapons at the caldera."),
    "stormveil_atoll": ("Stormveil Atoll", "storm titan", "storm wisp",
                        "An atoll under endless storms, ruled by titans and storm elementals."),
    "obsidian_expanse": ("Obsidian Expanse", "glass gargoyle", "glass scuttler",
                         "Black volcanic glass shaped into living gargoyles and old watchers."),
    "shattered_wyrmspire": ("Shattered Wyrmspire", "astral seraph", "void crawler",
                            "The dragons left their bones here before withdrawing underground. Astral beings moved in."),
    "gloomhollow_isle": ("Dark Caverns", "demon", "cavern dragon",
                         "Gloomhollow Isle. Demons, dragons and draconne crowd the Dark Caverns."),
    "highmarch": ("Highmarch", "centaur", "plain lion",
                  "Open plains of centaurs, lions and prehistoric beasts."),
    "whimsey_isle": ("Whimsey Isle", "mimic", "clockwork beetle",
                     "A strange island of mimics, living toys and clockwork."),
    "greymoor_isles": ("Greymoor Isles", "minotaur", "grey wolf",
                       "Northern forests held by minotaur clans and grey wolf packs."),
    "sunken_causeway": ("Sunken Causeway", "merfolk", "deep eel",
                        "The drowned city and its reefs, home to merfolk and sea beasts."),
}

ALIASES = {
    "illium_holm": "aethelgard", "gossamer": "aethelgard", "illium": "aethelgard",
    "valenholm": "aethelgard", "main": "aethelgard", "main_island": "aethelgard",
    "misty": "misty_islands", "mists": "misty_islands", "mistveil_isle": "misty_islands",
    "misty_island": "misty_islands", "misty islands": "misty_islands",
    "emerald": "verdant_holm", "verdant": "verdant_holm", "blackavar": "ravenmoor",
    "everrest": "frostmere", "sunward": "sunward_cape", "southcape": "sunward_cape",
    "ironcoast": "ironcoast_isle", "ashenreach": "ashenreach_archipelago",
    "stormveil": "stormveil_atoll", "obsidian": "obsidian_expanse",
    "wyrmspire": "shattered_wyrmspire", "dark_caverns": "gloomhollow_isle",
    "dark caverns": "gloomhollow_isle", "gloomhollow": "gloomhollow_isle",
    "oddworld": "whimsey_isle", "sombre": "greymoor_isles", "underwater": "sunken_causeway",
    "hyboria": "highmarch", "twinned_holms": "north_twin_holm",
}

# species -> (homes, kind, word patterns)
# kind: humanoid or beast. Patterns are whole words or phrases.
_SPECIES = {
    # Shared pests
    "pest": ((), "pest", r"sea ?gulls?|gulls?|pigeons?|imps?|rats?|rats?king|ratlings?|mouses?|mice|cockroach(?:es)?|roaches|silverfish|fleas?|lice|mites?|maggots?"),

    "shroomling": (("gnosis",), "humanoid", r"shroomlings?|mushroom folk|mold puffs?"),
    "meadow": (("gnosis",), "beast", r"hares?|rabbits?|bunn(?:y|ies)|fox(?:es)?|squirrels?|frogs?|bullfrogs?|toads?|snails?|otters?|hedgehogs?|voles?|moles?|grasshoppers?|caterpillars?"),
    "goblin": (("aethelgard",), "humanoid", r"goblins?|goblinoid|hobgoblins?|gremlins?"),
    "mainland beast": (("aethelgard",), "beast", r"boars?|hogs?|badgers?|dogs?|hounds?|mongrels?|mastiffs?|pupp(?:y|ies)|cats?|kittens?|weasels?|ferrets?|sheep|ewes?"),
    "wererat": (("aethelgard",), "humanoid", r"wererats?|catfolk"),
    "slime": (("gnosis",), "beast", r"slimes?|oozes?|gelatinous cubes?"),

    "elf": (("misty_islands",), "humanoid", r"half[- ]?elf|half[- ]?elves|elves|elfs?|elven|elvish|elf|drows?|dark elves"),
    "fae": (("misty_islands",), "humanoid", r"dryads?|sprites?|fair(?:y|ies)|faeries?|fae|pixies?|pixie|treants?|nymphs?"),
    "owl": (("misty_islands",), "beast", r"owls?|silver owls?"),

    "dwarf": (("ironcoast_isle",), "humanoid", r"dwarfs?|dwarves|dwarven|dwarvish|gnomes?"),
    "kobold": (("gnosis",), "humanoid", r"kobolds?"),
    "construct": (("ironcoast_isle",), "beast", r"golems?|automatons?|automata|constructs?"),
    "beetle": (("gnosis",), "beast", r"scarabs?|beetles?|weevils?"),
    "rust beetle": (("ironcoast_isle",), "beast", r"rust beetles?|iron mites?"),

    "ogre": (("verdant_holm",), "humanoid", r"ogres?|ogress(?:es)?|ogrekin"),
    "bugbear": (("verdant_holm",), "humanoid", r"bugbears?"),
    "hag": (("verdant_holm",), "humanoid", r"hags?"),
    "jungle": (("verdant_holm",), "beast", r"panthers?|jaguars?|leopards?|tigers?|monkeys?|apes?|gorillas?|baboons?|mantis(?:es)?|wasps?|hornets?|crocodiles?|alligators?|gators?"),

    "undead": (("ravenmoor",), "humanoid", r"zombies?|skeletons?|skeletal|ghouls?|ghasts?|vampires?|nosferatu|lich(?:es)?|arch[- ]?lich(?:es)?|wights?|mumm(?:y|ies)|draugrs?|wraiths?|ghosts?|revenants?|banshees?|phantoms?|spect(?:er|re)s?"),
    "mindflayer": (("ravenmoor",), "humanoid", r"mind ?flayers?|illithids?"),
    "ravenmoor beast": (("ravenmoor",), "beast", r"ravens?|crows?|jackdaws?|magpies?|bats?|spiders?|tarantulas?|leeches"),

    "lizardman": (("sunward_cape",), "humanoid", r"lizard ?m[ae]n|lizardfolk|lizard people|lizalfos?|nagas?"),
    "halfling": (("sunward_cape",), "humanoid", r"halflings?|trobbits?|pygm(?:y|ies)|littlefolk"),
    "sun beast": (("sunward_cape",), "beast", r"scorpions?|lizards?|iguanas?|geckos?|vipers?|adders?|cobras?|pythons?|snakes?|serpents?|basilisks?|bees?|honeybees?|bumblebees?|jackals?|hyenas?"),

    "troll": (("frostmere",), "humanoid", r"trolls?|trollkin|ologhai"),
    "giant": (("frostmere",), "humanoid", r"(?:frost|hill|stone|fire|ice|mountain|storm|cloud|forest)[- ]giants?|giants?|giantess(?:es)?|cyclops(?:es)?|yetis?|onis?"),
    "ettin": (("frostmere",), "humanoid", r"ettins?|two[- ]headed giants?"),
    "frost beast": (("frostmere",), "beast", r"bears?|seals?|walrus(?:es)?|mammoths?|lynx(?:es)?|snow leopards?|yaks?"),

    "harpy": (("north_twin_holm",), "humanoid", r"harp(?:y|ies)|sirens?"),
    "sky beast": (("north_twin_holm",), "beast", r"griffins?|grif+ons?|gryphons?|hawks?|eagles?|falcons?|rocs?|vultures?"),

    "sahuagin": (("south_twin_holm",), "humanoid", r"sahuagins?|kuo[- ]toas?"),
    "shell beast": (("south_twin_holm",), "beast", r"crabs?|lobsters?|turtles?|tortoises?|crayfish"),

    "orc": (("ashenreach_archipelago",), "humanoid", r"half[- ]orcs?|orcs?|orcish|uruks?|uruk[- ]?hais?|wargs?"),
    "fire": (("ashenreach_archipelago",), "beast", r"(?:fire|flame|magma|lava|ash|cinder|brimstone)[- ]elementals?|salamanders?|phoenix(?:es)?|ifrits?|efreet(?:s|i)?|fire elementals?"),

    "titan": (("stormveil_atoll",), "humanoid", r"titans?|coloss(?:us|i|uses)"),
    "storm": (("stormveil_atoll",), "beast", r"(?:storm|lightning|thunder|air|wind|water|earth|stone)[- ]elementals?|djinns?|genies?|storm wisps?"),

    "gargoyle": (("obsidian_expanse",), "humanoid", r"gargoyles?|glass gargoyles?|beholders?"),
    "glass beast": (("obsidian_expanse",), "beast", r"glass scuttlers?|crystal scuttlers?"),

    "astral": (("shattered_wyrmspire",), "humanoid", r"seraphs?|seraphim|archons?|valkyr(?:ie|ies)|angels?"),
    "void beast": (("shattered_wyrmspire",), "beast", r"void crawlers?|star spawn|aberrations?"),

    "demon": (("gloomhollow_isle",), "humanoid", r"demons?|demoness(?:es)?|demonic|daemons?|devils?|fiends?|balrogs?|glabrezus?|succub(?:us|i)|succubuses|incub(?:us|i)|kytons?|hellhounds?|pit lords?|archfiends?|malacoda|lilith"),
    "dragon": (("gloomhollow_isle",), "beast", r"dracolich(?:es)?|dragonkin|draconic|dragons?|dragonets?|drakes?|wyrms?|wyrmlings?|wyverns?|hydras?|draconnes?|tiamat|bahamut|sindragor"),
    "gnoll": (("gloomhollow_isle",), "humanoid", r"gnolls?"),

    "centaur": (("highmarch",), "humanoid", r"centaurs?|satyrs?"),
    "plains beast": (("highmarch",), "beast", r"lions?|lioness(?:es)?|stags?|deer|elks?|horses?|destriers?|raptors?|stegosaur(?:us|s|es)?|dinosaurs?|bison|aurochs?|sphinx(?:es)?"),

    "whimsy": (("whimsey_isle",), "humanoid", r"mimics?|marionettes?|clockwork beetles?"),

    "minotaur": (("greymoor_isles",), "humanoid", r"minotaurs?"),
    "wolf": (("greymoor_isles",), "beast", r"wolf|wolves|werewolf|werewolves|dire ?wol(?:f|ves)|coyotes?|termites?"),

    "merfolk": (("sunken_causeway",), "humanoid", r"merfolk|merm[ae]n|mermaids?"),
    "sea beast": (("sunken_causeway",), "beast", r"sharks?|eels?|octopus(?:es)?|squids?|jellyfish|shrimps?|stingrays?|nautil(?:us|i)|krakens?|leviathans?"),

    "worm": (("greymoor_isles",), "beast", r"wurms?|sand ?worms?"),
    "elemental": (("stormveil_atoll",), "beast", r"elementals?"),
}

# Hell is the death realm. Its demons are a documented exile colony.
OUTLIERS = {
    ("hell", "demon"): "These demons lost a throne war in the Dark Caverns and were banished through the river gates of Hell, where they now serve the death courts.",
    ("ironcoast_isle", "ogre"): "This ogre came from Ogre Town on Verdant Holm with a trading caravan, swapping jungle hides for Ironcoast steel.",
    ("aethelgard", "orc"): "This orc belongs to an exiled clan driven out of Ashenreach after its chieftain refused to burn a rival's stronghold, and now raids the main island roads.",
    ("ravenmoor", "goblin"): "This goblin deserted the Goblin Mounds of Aethelgard during a feud between two mound clans and hides among the Ravenmoor graves.",
    ("frostmere", "dwarf"): "This dwarf is a Winter Lodge trader from Ironcoast Isle, bringing stove iron to Frostmere in exchange for glacier salt.",
    ("sunward_cape", "minotaur"): "This minotaur is part of a war party sent from the Greymoor Isles to seize the Sunward mines, and refuses to discuss the weather.",
}

# Most outlier species on one island would still look scattered, so only
# selected encounters remain. Value: regex matched against the monster name.
OUTLIER_MATCH = {
    ("hell", "demon"): r".*",
    ("ironcoast_isle", "ogre"): r"trader|merchant|envoy|caravan",
    ("aethelgard", "orc"): r"quarry[- ]hammer orc",
    ("ravenmoor", "goblin"): r"millstone goblin chief",
    ("frostmere", "dwarf"): r"trader|merchant|envoy|caravan",
    ("sunward_cape", "minotaur"): r".*",
}

AREA_ISLANDS = {
    "farmland": "aethelgard", "gossamer_swamp": "aethelgard", "illium_outskirts": "aethelgard",
    "coastlines": "aethelgard", "cockroach_lair": "aethelgard", "undercroft": "aethelgard",
    "illium": "aethelgard", "illium_city": "aethelgard", "aethelgard": "aethelgard",
    # Frostspire, Ashfall and the Drowned Reliquary open from the main island,
    # but their themed depths are treated as extensions of climate-matched lands
    # only when explicitly relocated. Physical map wins by default.
    "ashfall_citadel": "aethelgard", "frostspire_crags": "aethelgard",
    "drowned_reliquary": "aethelgard",
    "elf_forest": "misty_islands", "misty_islands": "misty_islands",
    "ravenmoor": "ravenmoor", "frostmere": "frostmere", "verdant_holm": "verdant_holm",
    "sunward_twinned": "sunward_cape", "gnosis": "gnosis",
    "blackspire_abyss": "ashenreach_archipelago",
    "fallen_stars": "shattered_wyrmspire", "primordial_maw": "shattered_wyrmspire",
    "obsidian_rift": "obsidian_expanse", "void_citadel": "obsidian_expanse",
    "shattered_astral_wastes": "stormveil_atoll", "storm_titan_crown": "stormveil_atoll",
    "lair_iron_warden": "aethelgard", "lair_whispering_ossuary": "aethelgard",
    "lair_molten_forge": "ashenreach_archipelago", "lair_astral_spire": "stormveil_atoll",
    "lair_tiamat_sanctum": "gloomhollow_isle",
    "dark_caverns": "gloomhollow_isle", "ogre_town": "verdant_holm", "twin_cairns": "frostmere",
    "hell": "hell",
}

TAG_ISLANDS = {
    "gnosis_newbie": "gnosis", "illium_id": "aethelgard", "outskirts_id": "aethelgard",
    "coast_id": "aethelgard", "roach_id": "aethelgard", "undercroft_id": "aethelgard",
    "farmland_room": "aethelgard", "gossamer_swamp_room": "aethelgard",
    "iom_id": "aethelgard", "guild_hall": "aethelgard", "throne_id": "aethelgard",
    "elf_forest_room": "misty_islands", "ravenmoor_id": "ravenmoor",
    "frostmere_id": "frostmere", "verdant_id": "verdant_holm",
    "hell_id": "hell", "bsa_room": "ashenreach_archipelago",
    "fs_room": "shattered_wyrmspire", "fallen_stars_room": "shattered_wyrmspire",
    "primordial_maw_room": "shattered_wyrmspire", "obsidian_rift_room": "obsidian_expanse",
    "void_citadel_room": "obsidian_expanse", "saw_room": "stormveil_atoll",
    "stc_room": "stormveil_atoll", "frostspire_crags_room": "aethelgard",
    "drowned_reliquary_room": "aethelgard", "ashfall_citadel_room": "aethelgard",
}

SUNWARD_NORTH = {
    "st_north_landing", "st_north_dock", "st_lighthouse_foot", "st_lamp_room",
    "st_drowned_chapel", "st_shore_path_north", "st_tidal_bridge",
}
SUNWARD_SOUTH = {
    "st_shore_path_south", "st_beach_hut", "st_south_dock", "st_reef_shallows",
    "st_corsair_wreck",
}


def canonical(island):
    if not island:
        return None
    s = str(island).strip().lower()
    if s == "hell":
        return "hell"
    if s in ISLANDS:
        return s
    return ALIASES.get(s) or ALIASES.get(s.replace(" ", "_"))


def area_island(area, room_id=None, zone=None):
    room_id = str(room_id or "").lower()
    if room_id in SUNWARD_NORTH:
        return "north_twin_holm"
    if room_id in SUNWARD_SOUTH:
        return "south_twin_holm"
    z = str(zone or "").lower()
    if z.startswith("twin_islands_") or z.startswith("twinned"):
        if any(w in z for w in ("south", "beach", "desert", "prison", "correctional", "slime", "seahorse")):
            return "south_twin_holm"
        return "north_twin_holm"
    if area:
        a = str(area).strip().lower()
        return AREA_ISLANDS.get(a) or canonical(a)
    return None


def _build():
    parts = []
    groups = {}
    # Longer alternatives are preferred within each species by ordering below.
    for idx, (sp, (_, _, pat)) in enumerate(SPECIES.items()):
        g = "s%d" % idx
        groups[g] = sp
        parts.append("(?P<%s>%s)" % (g, pat))
    return re.compile(r"(?<![a-zA-Z0-9])(?:%s)(?![a-zA-Z0-9])" % "|".join(parts), re.I), groups


SPECIES = _SPECIES

# Compile a single ordered expression so specific phrases win over shorter ones.
_ORDER = [
    "wererat", "dragon", "demon", "elf", "goblin", "bugbear", "pest",
]
_ordered = _ORDER + [s for s in SPECIES if s not in _ORDER]

# Prefix phrases that should beat generic tails.
_PRIORITY_PHRASES = [
    ("frost beast", r"snow leopards?"),
    ("fire", r"(?:fire|flame|magma|lava|ash|cinder|brimstone)[- ]elementals?"),
    ("storm", r"(?:storm|lightning|thunder|air|wind|water|earth|stone)[- ]elementals?"),
    ("giant", r"(?:frost|hill|stone|fire|ice|mountain|storm|cloud|forest)[- ]giants?"),
    ("undead", r"arch[- ]?lich(?:es)?"),
]


def _compile():
    pieces = []
    groups = {}
    n = 0
    for sp, pat in _PRIORITY_PHRASES:
        g = "p%d" % n
        n += 1
        pieces.append("(?P<%s>%s)" % (g, pat))
        groups[g] = sp
    for sp in _ordered:
        g = "p%d" % n
        n += 1
        pieces.append("(?P<%s>%s)" % (g, SPECIES[sp][2]))
        groups[g] = sp
    return re.compile(r"(?<![a-zA-Z0-9])(?:%s)(?![a-zA-Z0-9])" % "|".join(pieces), re.I), groups


_RE, _GROUPS = _compile()

# A person who hunts or studies a creature is not that creature.
_OCCUPATIONS = {
    "hunter", "hunters", "slayer", "slayers", "tamer", "tamers", "trainer",
    "trainers", "keeper", "keepers", "breeder", "worshipper", "worshiper",
    "cultist", "poacher", "handler", "master", "scholar", "killer",
}
_DETERMINERS = {"of", "the", "a", "an", "from", "in", "on"}


def matches(text):
    if not text:
        return []
    s = str(text).replace("_", " ")
    out = []
    for m in _RE.finditer(s):
        sp = _GROUPS[m.lastgroup]
        word = m.group(0).lower()
        if sp == "giant" and word in ("giant", "giants"):
            rest = s[m.end():].strip(" -").split()
            # "giant grasshopper" uses giant as an adjective.
            if rest and re.match(r"[a-z]", rest[0].lower()):
                nxt = re.sub(r"[^a-z]", "", rest[0].lower())
                if nxt not in {
                    "king", "queen", "chief", "chieftain", "elder", "warrior", "guard",
                    "guardian", "shaman", "hunter", "brute", "whelp", "youth", "child",
                    "lord", "sentry", "sentinel", "matriarch", "patriarch", "raider",
                    "warlord", "champion", "mage", "smith", "berserker", "soldier",
                    "scout", "of", "alpha", "widow", "son", "daughter", "cub",
                }:
                    continue
        out.append((m.start(), m.end(), sp))
    return out


@lru_cache(maxsize=32768)
def classify(name):
    """Return the species of a monster name, or None for local humans and unknowns."""
    if not name:
        return None
    s = str(name).replace("_", " ")
    found = matches(s)
    if not found:
        return None
    # "X of the Y": usually X is the creature, e.g. "Tiamat, Queen of Chromatic Dragons".
    # Keep the first creature if the later one is only part of a title.
    low = s.lower()
    title = re.search(r",|\bof the\b|\bof\b", low)
    if title:
        before = [f for f in found if f[1] <= title.start()]
        if before:
            found = before

    start, end, sp = found[-1]
    tail = re.findall(r"[a-z]+", low[end:])
    if tail and tail[-1] in _OCCUPATIONS and sp not in ("pest",):
        # "dragon hunter" is a human hunter. A race immediately before the
        # occupation still describes the hunter: "orc hunter", "elven scout".
        if SPECIES[sp][1] == "beast" or sp == "dragon":
            earlier = [f for f in found[:-1] if SPECIES[f[2]][1] == "humanoid"]
            return earlier[-1][2] if earlier else None
    return sp


def outlier_reason(name, island, species=None):
    sp = species or classify(name)
    key = (island, sp)
    if key in OUTLIERS and sp not in ("elf", "dragon"):
        if re.search(OUTLIER_MATCH.get(key, r".*"), str(name or ""), re.I):
            return OUTLIERS[key]
    return ""


def allowed(species, island):
    if not species or not island or species == "pest":
        return True
    if island == "hell":
        # Hell keeps its native undead population as part of the death realm.
        return species == "undead"
    info = SPECIES.get(species)
    return bool(info and island in info[0])


def _case(src, dst):
    if src.isupper() and len(src) > 1:
        return dst.upper()
    if src[:1].isupper():
        return dst[:1].upper() + dst[1:]
    return dst


def _plural(word):
    irregular = {
        "elf": "elves", "dwarf": "dwarves", "harpy": "harpies", "wolf": "wolves",
        "lizardman": "lizardmen", "merfolk": "merfolk", "dryad": "dryads",
    }
    head, _, last = word.rpartition(" ")
    if last in irregular:
        p = irregular[last]
    elif last.endswith(("s", "x", "ch", "sh")):
        p = last + "es"
    else:
        p = last + "s"
    return (head + " " + p) if head else p


def _is_plural(word):
    w = word.lower().split()[-1].split("-")[-1]
    if w in ("elves", "dwarves", "wolves", "mice", "lizardmen", "harpies", "mummies",
             "fairies", "octopuses", "foxes", "leeches", "liches"):
        return True
    if w in ("merfolk", "sheep", "deer", "cyclops", "basilisk", "mantis", "octopus",
             "colossus", "crayfish", "silverfish", "succubus", "incubus", "walrus"):
        return False
    return w.endswith("s") and not w.endswith(("ss", "us", "is"))


def fix_article(text):
    def rep(m):
        art, nxt = m.group(1), m.group(2)
        vowel = nxt[:1].lower() in "aeiou"
        new = "an" if vowel else "a"
        if art[:1].isupper():
            new = new.capitalize()
        return new + " " + nxt
    return re.sub(r"(?<![A-Za-z])([Aa]n?)\s+([A-Za-z]+)", rep, text)



# Additional local replacements keep small, flying and swimming creatures
# recognizable as the same kind of encounter.
VARIANTS = {
    "gnosis": ("shroomling sprout", "thistle wisp", "pond newt"),
    "aethelgard": ("hedge grub", "field lark", "river pike"),
    "misty_islands": ("mist moth", "silver owl", "moonwater newt"),
    "ironcoast_isle": ("rust beetle", "tinwing falconet", "oilwater minnow"),
    "verdant_holm": ("orchid mantis", "emerald toucan", "fen lungfish"),
    "ravenmoor": ("grave spider", "grave raven", "bog pike"),
    "sunward_cape": ("sun scorpion", "sunswift", "coral wrasse"),
    "frostmere": ("frost mite", "rime ptarmigan", "ice char"),
    "north_twin_holm": ("cliff creeper", "lighthouse griffin", "north tide cod"),
    "south_twin_holm": ("reef crab", "wreck tern", "wreck moray"),
    "ashenreach_archipelago": ("cinder mite", "ash swift", "lava eelspawn"),
    "stormveil_atoll": ("spark moth", "storm petrel", "storm jelly"),
    "obsidian_expanse": ("glass scuttler", "glasswing shard", "blackglass swimmer"),
    "shattered_wyrmspire": ("void crawler", "starwing", "aether swimmer"),
    "gloomhollow_isle": ("cavern dragonet", "cavern wyvern", "cavern dragonfry"),
    "highmarch": ("plains locust", "plain bustard", "highmarch carp"),
    "whimsey_isle": ("clockwork beetle", "paper birdling", "teacup fish"),
    "greymoor_isles": ("grey termite", "greymoor grouse", "frozen lake trout"),
    "sunken_causeway": ("deep barnacle", "drowned rayfish", "deep eel"),
}

_SMALL = {"beetle", "rust beetle", "slime", "worm", "whimsy"}
_BIRD_WORDS = ("owl", "raven", "crow", "jackdaw", "magpie", "bat", "hawk", "eagle",
               "falcon", "roc", "vulture", "griffin", "griffon", "gryphon")
_WATER_WORDS = ("crab", "lobster", "turtle", "tortoise", "crayfish", "shark", "eel",
                "octopus", "squid", "jellyfish", "shrimp", "stingray", "nautil",
                "kraken", "leviathan", "leech")


def replacement(species, island, original=""):
    data = ISLANDS.get(island)
    if not data:
        # Hell: keep exiled demons out of the generic path and use local dead.
        return "ghoul"
    kind = SPECIES.get(species, ((), "beast", ""))[1]
    if kind == "humanoid":
        return data[1]
    low = str(original or "").lower()
    small, bird, water = VARIANTS[island]
    if species in ("sea beast", "shell beast") or any(w in low for w in _WATER_WORDS):
        return water
    if species in ("owl", "sky beast") or any(re.search(r"(?<![a-z])" + w, low) for w in _BIRD_WORDS):
        return bird
    if species in _SMALL or species == "ravenmoor beast":
        return small
    return data[2]


def _register_variants():
    """Make every island-specific replacement exclusive to that island."""
    global _RE, _GROUPS
    extra = []
    groups = dict(_GROUPS)
    n = 0
    for island, variants in VARIANTS.items():
        for v in variants:
            words = [v, _plural(v)]
            sp = "local %s %s" % (island, v)
            current = classify(v)
            if current and SPECIES[current][0] == (island,) and v.lower() in (
                ISLANDS[island][1], ISLANDS[island][2]
            ):
                continue
            SPECIES[sp] = ((island,), "humanoid" if v == "shroomling sprout" else "beast",
                           "|".join(re.escape(w) for w in sorted(set(words), key=len, reverse=True)))
            g = "v%d" % n
            n += 1
            extra.append("(?P<%s>%s)" % (g, SPECIES[sp][2]))
            groups[g] = sp
    pattern = _RE.pattern
    prefix = r"(?<![a-zA-Z0-9])(?:"
    assert pattern.startswith(prefix)
    _RE = re.compile(prefix + "|".join(extra) + "|" + pattern[len(prefix):], re.I)
    _GROUPS = groups
    classify.cache_clear()


def _dedupe_words(text):
    parts = re.split("([ -]+)", text)
    out = []
    for i in range(0, len(parts), 2):
        word = parts[i]
        if len(out) >= 2 and word and out[-2].lower() == word.lower():
            continue
        out.append(word)
        if i + 1 < len(parts):
            out.append(parts[i + 1])
    return "".join(out).rstrip(" -")


@lru_cache(maxsize=32768)
def reskin_name(name, island):
    """Pure reskin of one monster name. Returns the original when it fits."""
    if not name or not island:
        return name
    name = str(name)
    sp = classify(name)
    if allowed(sp, island) or sp is None:
        return name
    if outlier_reason(name, island, sp):
        return name
    own = next((name.replace("_", " ")[a:b] for a, b, z in matches(name) if z == sp), "")
    rep = replacement(sp, island, own)
    s = name.replace("_", " ") if "_" in name else name
    out = []
    last = 0
    used = False
    found = matches(s)
    for start, end, found_sp in found:
        word = s[start:end]
        out.append(s[last:start])
        if allowed(found_sp, island) and found_sp != "pest":
            # A native modifier can stay only if it does not reintroduce confusion.
            out.append(word)
        elif found_sp == "pest":
            out.append(word)
        else:
            if not used and found_sp == sp:
                new = _plural(rep) if _is_plural(word) else rep
                out.append(_case(word, new))
                used = True
            elif found_sp == "undead" and SPECIES[sp][1] != "humanoid":
                # Preserve a grim modifier without keeping a foreign undead race.
                out.append(_case(word, "withered"))
            else:
                # Drop additional foreign species modifiers.
                out.append("")
        last = end
    out.append(s[last:])
    result = "".join(out)
    result = re.sub(r"\s*-\s*-\s*", "-", result)
    result = re.sub(r"(?<=\s)-|-(?=\s)", "", result)
    result = re.sub(r"\s{2,}", " ", result).strip(" -")
    if not used:
        result = (rep + " " + result).strip()
    result = fix_article(result)
    # Title-case the replacement when the original name is title-cased.
    words = [w for w in re.findall(r"[A-Za-z]+", name) if w.lower() not in ("a", "an", "the")]
    if len(words) > 1 and all(w[:1].isupper() for w in words):
        for v in (rep, _plural(rep)):
            titled = " ".join(w[:1].upper() + w[1:] for w in v.split())
            result = re.sub(re.escape(v), titled, result, flags=re.I)

    # Remove doubled words introduced by the replacement, such as "frost frost mite".
    result = _dedupe_words(result)

    # Ensure the result classifies into the destination palette.
    final = classify(result)
    if final and not allowed(final, island):
        result = fix_article("a " + rep)
    if not used and not result:
        result = fix_article("a " + rep)
    # Named bosses such as Tiamat should remain recognizable by proper name.
    for proper in ("Tiamat", "Bahamut", "Sindragor", "Lilith", "Malacoda"):
        if re.search(r"\b" + proper + r"\b", name, re.I) and proper.lower() not in result.lower():
            result = proper + " the " + rep
    return result


def reskin_text(text, island, old_name=None, new_name=None):
    """Rewrite species words in a description or alias."""
    if not text or not island:
        return text
    s = str(text)
    out = []
    last = 0
    changed = False
    for start, end, sp in matches(s):
        if allowed(sp, island):
            continue
        word = s[start:end]
        rep = replacement(sp, island, word)
        if _is_plural(word) and word.lower() not in ("elven", "elvish"):
            rep = _plural(rep)
        out.append(s[last:start])
        out.append(_case(word, rep))
        last = end
        changed = True
    if not changed:
        return text
    out.append(s[last:])
    return fix_article("".join(out))


LOCAL_TRAITS = {
    "gnosis": ("Its cap sheds a little glowing dust whenever it gets annoyed.",
               "Soft fur and a nervous twitch give it away among the meadow grass.",
               "It has the damp, earthy look of something raised under a garden stone.",
               "It flits low over the grass, looking for seeds and trouble.",
               "Its mottled skin blends into the muddy pond bottom."),
    "aethelgard": ("It carries a patched sack of things borrowed permanently from travellers.",
                   "A thick, bristly coat shows that it has survived several winters on the mainland.",
                   "Its segmented body wriggles out from under a damp leaf.",
                   "It hops between stones and watches hands for anything edible.",
                   "Narrow and quick, it waits in the shallows for smaller prey."),
    "misty_islands": ("Silver-threaded clothing disappears into the fog when it stands still.",
                      "It watches with wide eyes that seem to collect the moonlight.",
                      "Fine silver dust falls from it with every movement.",
                      "It watches with wide eyes that seem to collect the moonlight.",
                      "A pale sheen runs along its sides as it slips through the water."),
    "ironcoast_isle": ("Riveted armour and soot on its hands mark a childhood spent near the forges.",
                       "Its hard, jointed shell is pitted with rust.",
                       "Its hard, jointed shell is pitted with rust.",
                       "Metal-edged feathers click together when it shifts its weight.",
                       "A dark, oily film covers its scales."),
    "verdant_holm": ("Broad shoulders and a moss-stained hide suggest it has never needed to apologise.",
                     "Dark rosettes break up its outline beneath the hanging vines.",
                     "Green limbs stay perfectly still until something comes within reach.",
                     "A bright, heavy beak clacks as it shifts from branch to branch.",
                     "Thick fins let it crawl through mud when the water runs out."),
    "ravenmoor": ("Cold grave soil clings to it, and it smells faintly of wet wool.",
                  "Several legs tap an impatient rhythm on the ground.",
                  "Several legs tap an impatient rhythm on the ground.",
                  "Black feathers shine like wet slate.",
                  "Mud-brown scales hide it in the stagnant water."),
    "sunward_cape": ("Sun-baked scales cover its arms, and a woven belt carries a spare knife.",
                     "A curved stinger rises over its sand-coloured back.",
                     "A curved stinger rises over its sand-coloured back.",
                     "Long, narrow wings hold it almost motionless in the hot air.",
                     "Bright scales flash as it darts through the warm water."),
    "frostmere": ("Frost hangs from a matted mane, and its breath comes out in thick clouds.",
                  "Long white fur is crusted with ice around its paws.",
                  "Its tiny armoured body is coated in frost crystals.",
                  "Pale feathers fluff out against the cold.",
                  "Dark scales lie beneath a shimmer of ice-cold water."),
    "north_twin_holm": ("Wind-torn feathers frame a sharp, hungry face.",
                        "Hooked talons scrape the rock while its wings fold tight against the wind.",
                        "Many gripping feet hold it to the bare stone.",
                        "Hooked talons scrape the rock while its wings fold tight against the wind.",
                        "Grey scales blend into the dark northern water."),
    "south_twin_holm": ("Saltwater drips from a necklace of teeth taken from previous visitors.",
                        "Its barnacled shell has been patched with pieces of wrecked ships.",
                        "Its barnacled shell has been patched with pieces of wrecked ships.",
                        "It keeps one eye on the sea and the other on loose belongings.",
                        "A long, muscular body coils and uncoils among the submerged timber."),
    "ashenreach_archipelago": ("Blackened iron plates are strapped over thick, scarred skin.",
                               "Embers glow between the dark scales along its back.",
                               "Its charred shell glows orange along the cracks.",
                               "Soot-black wings leave a faint smell of smoke.",
                               "Tiny jaws glow red in the heat."),
    "stormveil_atoll": ("Blue sparks jump between its shoulders whenever it moves.",
                         "A flickering knot of lightning struggles to hold one shape.",
                         "Charged dust crackles around its delicate wings.",
                         "It rides the wind without seeming to flap at all.",
                         "A translucent body pulses with blue electricity."),
    "obsidian_expanse": ("Sharp black facets reflect a dozen fractured views of its surroundings.",
                         "Crystal legs click against the ground with each deliberate step.",
                         "Crystal legs click against the ground with each deliberate step.",
                         "Transparent edges cut the air with a high, thin whistle.",
                         "Its dark glassy body absorbs almost all the light around it."),
    "shattered_wyrmspire": ("Tiny stars move slowly beneath its pale surface.",
                            "It leaves a trail where the ground seems briefly to forget itself.",
                            "It leaves a trail where the ground seems briefly to forget itself.",
                            "Points of light outline wings that are otherwise invisible.",
                            "It drifts through the airless depths without disturbing anything."),
    "gloomhollow_isle": ("Brimstone rises from its skin, and its horns are notched from old quarrels.",
                         "Thick scales scrape together, and smoke curls from its nostrils.",
                         "Thick scales scrape together, and smoke curls from its nostrils.",
                         "Leathery wings stretch across the darkness.",
                         "A scaled snout breaks the surface, followed by a pair of burning eyes."),
    "highmarch": ("A long stride and a sun-faded cloak speak of many days on the open plains.",
                  "Tawny fur ripples as it lowers itself toward the ground.",
                  "Strong hind legs twitch, ready to spring.",
                  "Long legs carry it cautiously across the grassland.",
                  "Broad bronze scales glitter beneath the surface."),
    "whimsey_isle": ("Something about its smile is attached slightly off centre.",
                     "Brass gears tick somewhere inside it, slightly out of time.",
                     "Brass gears tick somewhere inside it, slightly out of time.",
                     "Folded paper wings rustle with every turn.",
                     "It swims in small circles, as though the water were a cup."),
    "greymoor_isles": ("Heavy horns are carved with the marks of its clan.",
                       "Its grey coat is thick with burrs from the northern forest.",
                       "Pale mandibles keep chewing even when nothing is there.",
                       "Brown feathers make it difficult to see against the heather.",
                       "Cold, speckled scales flash beneath the ice-edged water."),
    "sunken_causeway": ("Pearl scales and strands of seaweed cover its shoulders.",
                        "A long body winds through the water, lined with sharp teeth.",
                        "A jagged white shell opens just enough to show what lives inside.",
                        "A jagged white shell opens just enough to show what lives inside.",
                        "Flat fins ripple as it glides over the drowned stones."),
}


def _article(noun):
    noun = str(noun).strip()
    art = "an" if noun[:1].lower() in "aeiou" else "a"
    return "%s %s" % (art.capitalize(), noun)


def native_description(name, island):
    data = ISLANDS.get(island)
    bare = re.sub(r"^(a|an|the)\s+", "", str(name), flags=re.I)
    sp = classify(name)
    traits = LOCAL_TRAITS.get(island)
    if traits and sp in SPECIES:
        low = bare.lower()
        small, bird, water = VARIANTS[island]
        if any(v in low for v in (water, _plural(water))):
            idx = 4
        elif any(v in low for v in (small, _plural(small))):
            idx = 2
        elif any(v in low for v in (bird, _plural(bird))):
            idx = 3
        elif SPECIES[sp][1] == "humanoid":
            idx = 0
        else:
            idx = 1
        subject = bare if bare[:1].isupper() else _article(bare)
        subject = subject[:1].upper() + subject[1:]
        return "%s is native to %s. %s" % (subject, data[0], traits[idx])
    if not data:
        return "This is %s." % fix_article("a " + bare)
    return "%s belongs to %s. %s" % (fix_article("A " + bare), data[0], data[3])


def raid_story(name, island, species):
    """Explain why a non-dragon raid boss remains in its designed lair."""
    if not species or allowed(species, island) or species in ("elf", "dragon"):
        return ""
    known = {
        "Arch-Lich Malakor": "Exiled from Ravenmoor after the other dead refused his rule, Malakor came to the mainland with a frozen war party and built his throne here.",
    }
    if name in known:
        return known[name]
    homes = SPECIES.get(species, ((),))[0]
    home = ISLANDS[homes[0]][0] if homes and homes[0] in ISLANDS else "its homeland"
    place = ISLANDS[island][0] if island in ISLANDS else "this place"
    return ("%s was banished from %s after losing a war between rival clans, "
            "and seized this lair in %s with the survivors who followed." % (name, home, place))


def elf_area(pack):
    """True for an area pack devoted to elves."""
    title = "%s %s" % (pack.get("pack_id") or "", pack.get("name") or "")
    return bool(re.search(r"(?<![a-z])(elf|elves|elven|elvish|drow|lorien)(?![a-z])",
                          title.replace("_", " "), re.I))


def normalize_area_pack(pack):
    """Apply the palette to a normalized area pack without changing source data."""
    pack = dict(pack)
    move_elves = elf_area(pack) and canonical(pack.get("island")) != "misty_islands"
    if move_elves:
        pack["original_island"] = pack.get("island")
        pack["island"] = "misty_islands"

    base = canonical(pack.get("island"))
    rooms = []
    room_islands = {}
    for raw in pack.get("rooms") or []:
        if not isinstance(raw, dict):
            rooms.append(raw)
            continue
        r = dict(raw)
        if move_elves:
            r["island"] = "misty_islands"
        isl = "misty_islands" if move_elves else (
            area_island(None, r.get("key"), r.get("zone"))
            or canonical(r.get("island")) or base
        )
        # Sub-area zone ids carry their original pack names.
        if not move_elves and canonical(r.get("island")) not in (None, "north_twin_holm"):
            isl = canonical(r.get("island"))
        room_islands[r.get("key")] = isl
        if isl:
            title = str(r.get("name") or "")
            # Preserve city names; the city rename is handled separately.
            if isl != "aethelgard" and classify(title) in SPECIES and not allowed(classify(title), isl):
                if not outlier_reason(title, isl):
                    r["name"] = reskin_name(title, isl)
        rooms.append(r)

    monsters = []
    for raw in pack.get("monsters") or []:
        if not isinstance(raw, dict):
            monsters.append(raw)
            continue
        m = dict(raw)
        isl = room_islands.get(m.get("room")) or base
        if move_elves:
            isl = "misty_islands"
        if isl and "npc" not in (m.get("flags") or []):
            field = "key" if m.get("key") else "name"
            old = m.get(field)
            if not old:
                monsters.append(m)
                continue
            reason = outlier_reason(old, isl)
            new = reskin_name(str(old), isl)
            if new != old:
                m["original_species_name"] = old
                m[field] = new
                for other in ("name", "short", "short_name", "title"):
                    if other != field and isinstance(m.get(other), str):
                        m[other] = reskin_text(m[other], isl)
                m["desc"] = native_description(new, isl)
                if m.get("aliases"):
                    al = []
                    for a in m["aliases"]:
                        b = reskin_text(str(a), isl)
                        if b.lower() not in [x.lower() for x in al]:
                            al.append(b.lower())
                    m["aliases"] = al
                sp = classify(new)
                if sp:
                    m["species"] = sp
            elif reason:
                m["desc"] = (str(m.get("desc") or "").rstrip() + " " + reason).strip()
                m["species_story"] = reason
        monsters.append(m)
    pack["rooms"] = rooms
    pack["monsters"] = monsters
    return pack


def violations(pack):
    """List monsters in a normalized pack that break the island palette."""
    out = []
    rooms = {r.get("key"): r for r in pack.get("rooms") or [] if isinstance(r, dict)}
    for m in pack.get("monsters") or []:
        if not isinstance(m, dict) or "npc" in (m.get("flags") or []):
            continue
        r = rooms.get(m.get("room")) or {}
        isl = (area_island(None, r.get("key"), r.get("zone"))
               or canonical(r.get("island")) or canonical(pack.get("island")))
        if canonical(r.get("island")) not in (None, "north_twin_holm"):
            isl = canonical(r.get("island"))
        name = str(m.get("key") or m.get("name") or "")
        sp = classify(name)
        if isl and sp and not allowed(sp, isl) and not (m.get("species_story") or outlier_reason(name, isl, sp)):
            out.append((isl, name, sp))
    return out


_register_variants()
