"""
Guild roster, multi-tier branch trees, and ability catalogue for HOLM.

Adapted from the classic guild-tree MUD progression and renamed into original
HOLM fantasy orders, now arranged under Sebastian's six Alpha Orders:
Steel, Matter, Void (and Chaos), Protectors, Blood, and Shadows.

Every skill and spell carries an explicit origin tag:
  main    guild tree ability trained in your guild (or carried via True Prestige)
  quest   rare ability unlocked only by completing a specific quest
  item    ability available only while wielding or wearing a bound artifact
  unique  one-of-a-kind realm relic usable by only one adventurer at a time
"""

ALPHA_ORDERS = [
    ("Order of Steel", "Blades, blunt weapons, shields, archery, and projectiles."),
    ("Order of Matter", "Magic rooted in this world, its elements, and living nature."),
    ("Order of the Void", "Unseen dimensions, planar magic, chaos, and the turning heavens."),
    ("Order of the Protectors", "Wards, healing, auras, and offensive holy protection."),
    ("Order of Blood", "Dark magic, death, blood, dread, curses, and mental attacks."),
    ("Order of Shadows", "Stealth, rogues, assassins, acrobats, and shadow mystics."),
]

# Older Alpha Order names, kept so notes and references still make sense.
LEGACY_ORDER_MAP = {
    "Order of the Veil": "Order of the Void",
    "Order of Dawn and Dusk": "Order of the Protectors",
    "Order of the Wild": "Order of Matter",
}

# Placement notes shown under a guild in the roster.
ORDER_NOTES = {
    "Ashen Fist": "Martial Artist placement: Order of Steel, since the trained body strikes like a blunt weapon. Sebastian may move it to Order of Shadows later.",
    "Cosmologist": "Bridges Order of Matter and Order of the Void: it reads the real sky of this world, yet draws on unseen tides.",
}

# Backward-compatible starter names mapped to canonical HOLM guilds.
LEGACY_CLASS_MAP = {
    "warrior": "Ironbound",
    "mage": "Arcane Evoker",
    "rogue": "Nightblade",
    "cleric": "Dawnweaver",
}

# Level 15 Area Attack for every main guild (Diablo 2 pack-clearing power spike).
GUILD_L15_AOE = {
    "Ironbound": "steel tempest",
    "Ashen Fist": "shockwave palm",
    "Sylvan Warden": "briar storm",
    "Stormbinder": "maelstrom",
    "Grovekeeper": "earthshaker",
    "Shapeshifter": "primal roar",
    "Arcane Evoker": "arcane nova",
    "Cosmologist": "meteor shower",
    "Aegisweaver": "runic nova",
    "Paladin": "consecrated wave",
    "Dawnweaver": "radiant burst",
    "Ossuary": "bone storm",
    "Inquisitor of Dusk": "dusk tempest",
    "Coven of Mind": "psychic wave",
    "Gilded Troupe": "dazzling crescendo",
    "Nightblade": "fan of knives",
}


class GuildRegistry(dict):
    """Guild roster that still resolves the former name of a renamed guild."""

    @staticmethod
    def _name(key):
        if isinstance(key, str) and key == "Skinchanger":
            return "Shapeshifter"
        return key

    def __getitem__(self, key):
        return super().__getitem__(self._name(key))

    def get(self, key, default=None):
        return super().get(self._name(key), default)

    def __contains__(self, key):
        return super().__contains__(self._name(key))


def guild_display_name(name):
    if isinstance(name, str) and name.strip().lower().replace("_", "") in ("skinchanger", "skin changer"):
        return "Shapeshifter"
    return name


GUILDS = GuildRegistry({
    "Adventurer": {
        "order": "Unaligned",
        "aliases": ["adventurer", "adv", "none"],
        "role": "Unaligned newcomer of the Adventurers' Guild.",
        "desc": "A newcomer of the guild who has not yet sworn to one of the fifteen guilds. Knows the basic attack and four starter spells.",
        "skills": ["attack", "spark", "fire wave", "minor heal", "arcane light"],
        "tree": [
            {"tier": 1, "name": "Adventurer", "prereq": "None", "grants": ["attack", "spark", "fire wave", "minor heal", "arcane light"]},
        ],
    },
    # ------------------------------------------------- Order of Steel
    "Ironbound": {
        "order": "Order of Steel",
        "aliases": ["ironbound", "warrior", "war", "fighter", "way of steel", "wayofsteel", "steel"],
        "role": "Armored frontline fighters of steel, shield, and battle stances.",
        "desc": "Masters of steel and shield who anchor the line with heavy blows, iron stances, and war cries.",
        "skills": ["attack", "parry", "cleave", "iron stance", "sunder blow", "war cry", "shield wall", "blade dance", "steel tempest"],
        "tree": [
            {"tier": 1, "name": "Ironbound", "prereq": "None", "grants": ["attack", "parry", "cleave"]},
            {"tier": 2, "name": "Bloodreaver", "prereq": "20 levels in Ironbound", "grants": ["sunder blow", "war cry"]},
            {"tier": 2, "name": "Bulwark of the Crown", "prereq": "20 levels in Ironbound", "grants": ["iron stance", "shield wall"]},
            {"tier": 2, "name": "Oathknight", "prereq": "20 levels in Ironbound", "grants": ["blade dance"]},
            {"tier": 3, "name": "Wildlander", "prereq": "10 Bloodreaver + 10 Bulwark or Oathknight", "grants": ["war cry"]},
            {"tier": 3, "name": "Steel Dancer", "prereq": "10 Oathknight + 10 Bloodreaver or Bulwark", "grants": ["blade dance"]},
            {"tier": 3, "name": "Lashwarden", "prereq": "10 Bloodreaver + 10 Bulwark or Oathknight", "grants": ["sunder blow"]},
            {"tier": 3, "name": "Aegis Master", "prereq": "10 Bulwark + 10 Oathknight", "grants": ["shield wall"]},
            {"tier": 3, "name": "Spearbreaker", "prereq": "10 Oathknight + 5 Bulwark or Bloodreaver", "grants": ["impale"]},
            {"tier": 4, "name": "Crown Sovereign", "prereq": "All three first branches at 10 + 5 in a weapon specialty", "grants": ["charge", "champion trance"]},
        ],
    },
    "Ashen Fist": {
        "order": "Order of Steel",
        "aliases": ["ashen fist", "ashenfist", "martial artist", "martialartist", "monk", "ma"],
        "role": "Unarmed disciplinarians of breath, stance forms, and blistering hand strikes.",
        "desc": "Ascetics of the open palm who temper bone and breath into lethal animal forms and wyrm strikes.",
        "skills": ["attack", "unarmed strike", "focus breath", "tiger claw", "whirlwind", "iron palm", "inner calm", "wyrm palm", "shockwave palm"],
        "tree": [
            {"tier": 1, "name": "Ashen Fist", "prereq": "None", "grants": ["attack", "unarmed strike", "focus breath"]},
            {"tier": 2, "name": "Wyrmfist Disciple", "prereq": "20 levels in Ashen Fist", "grants": ["tiger claw", "iron palm"]},
            {"tier": 2, "name": "Stillwater Mystic", "prereq": "20 levels in Ashen Fist", "grants": ["inner calm"]},
            {"tier": 3, "name": "Crane, Viper, Tiger, and Toad Sages", "prereq": "10 levels in Wyrmfist Disciple", "grants": ["tiger claw", "iron palm"]},
            {"tier": 3, "name": "Crescent Moon Initiate", "prereq": "10 levels in Stillwater Mystic", "grants": ["inner calm"]},
            {"tier": 4, "name": "Wyrm Sovereign", "prereq": "Mastery across the four animal forms", "grants": ["wyrm palm"]},
        ],
    },
    # ------------------------------------------------- Orders of the Protectors, Matter, Void, and Blood
    "Aegisweaver": {
        "order": "Order of the Protectors",
        "aliases": ["aegisweaver", "abjurer", "abj"],
        "role": "Arcane wardens of reflective barriers, runic shields, and spell disruption.",
        "desc": "Scholars of protective geometry who turn hostile sorcery aside and seal foes beneath earthen wards.",
        "skills": ["spellcraft", "arcane light", "warding veil", "mirror barrier", "disrupt arcana", "earthbind", "runic shield", "runic nova"],
        "tree": [
            {"tier": 1, "name": "Aegisweaver", "prereq": "None", "grants": ["spellcraft", "arcane light", "warding veil"]},
            {"tier": 2, "name": "Prism Warden", "prereq": "20 levels in Aegisweaver", "grants": ["mirror barrier"]},
            {"tier": 2, "name": "Conduit Master", "prereq": "20 levels in Aegisweaver", "grants": ["disrupt arcana"]},
            {"tier": 2, "name": "Earthguard", "prereq": "20 levels in Aegisweaver", "grants": ["earthbind"]},
            {"tier": 2, "name": "Dread Herald", "prereq": "20 levels in Aegisweaver", "grants": ["disrupt arcana"]},
            {"tier": 3, "name": "High Sentinel, Mirror Magus, Unbinder, Arch-Aegis", "prereq": "10 levels in two Tier 2 branches", "grants": ["runic shield"]},
        ],
    },
    "Stormbinder": {
        "order": "Order of Matter",
        "aliases": ["stormbinder", "elemental", "elementalist", "elem", "elemental mage"],
        "role": "Elementalists who fuse air, earth, fire, and water into magma, mist, and void.",
        "desc": "Commanders of primal elements who hurl frost lances, volcanic stone, and chaining tempests.",
        "skills": ["spellcraft", "fire wave", "arcane light", "cinder armor", "frost lance", "magma boulder", "mist shroud", "chain tempest", "lightning bolt", "chain lightning", "shocking grasp", "maelstrom"],
        "tree": [
            {"tier": 1, "name": "Stormbinder", "prereq": "None", "grants": ["spellcraft", "fire wave", "arcane light"]},
            {"tier": 2, "name": "Gale, Stone, Cinder, and Tide Shapers", "prereq": "20 levels in Stormbinder", "grants": ["cinder armor", "frost lance"]},
            {"tier": 3, "name": "Magma Shaper", "prereq": "10 Stone Shaper + 10 Cinder Shaper", "grants": ["magma boulder"]},
            {"tier": 3, "name": "Vapor Shaper", "prereq": "10 Gale Shaper + 10 Tide Shaper", "grants": ["mist shroud"]},
            {"tier": 4, "name": "Void Shaper", "prereq": "10 Magma Shaper + 10 Vapor Shaper", "grants": ["chain tempest"]},
        ],
    },
    "Arcane Evoker": {
        "order": "Order of the Void",
        "aliases": ["arcane evoker", "evoker", "mage", "sorcerer", "evo", "chaos", "void mage"],
        "role": "High-output arcane artillery weaving elemental and aetheric blasts.",
        "desc": "Scholars of pure arcane force who channel sparks, rolling fire waves, prismatic bolts, and aether surges.",
        "skills": ["spellcraft", "spark", "fire wave", "arcane light", "prismatic bolt", "force lance", "aether surge", "lightning bolt", "shocking grasp", "arcane nova"],
        "tree": [
            {"tier": 1, "name": "Arcane Evoker", "prereq": "None", "grants": ["spellcraft", "spark", "fire wave", "arcane light"]},
            {"tier": 2, "name": "Conduit of Elements", "prereq": "20 levels in Arcane Evoker", "grants": ["prismatic bolt"]},
            {"tier": 2, "name": "Conduit of Aether", "prereq": "20 levels in Arcane Evoker", "grants": ["force lance"]},
            {"tier": 3, "name": "Eight Convergent Aspects (Acid, Flame, Force, Frost, Storm, Arcana, Venom, Vacuum)", "prereq": "10 Conduit of Elements + 10 Conduit of Aether", "grants": ["prismatic bolt", "force lance"]},
            {"tier": 4, "name": "Arch-Sorcerer", "prereq": "Progressive mastery across 3 to all 8 Aspects", "grants": ["aether surge"]},
        ],
    },
    "Ossuary": {
        "order": "Order of Blood",
        "aliases": ["ossuary", "necromancer", "necro"],
        "role": "Scholars of bone, grave rites, life-siphoning, and grim soul craft.",
        "desc": "Quiet keepers of the bone halls who drain vitality from foes, shatter remains, and cloak themselves in marrow wards.",
        "skills": ["spellcraft", "spark", "siphon life", "corpse burst", "mind rend", "bone ward", "grave rites", "bone storm"],
        "tree": [
            {"tier": 1, "name": "Ossuary", "prereq": "None", "grants": ["spellcraft", "spark", "siphon life"]},
            {"tier": 2, "name": "Marrow Weaver", "prereq": "20 levels in Ossuary", "grants": ["bone ward"]},
            {"tier": 2, "name": "Grave Speaker", "prereq": "20 levels in Ossuary", "grants": ["grave rites", "corpse burst"]},
            {"tier": 2, "name": "Hex Binder", "prereq": "20 levels in Ossuary", "grants": ["mind rend"]},
            {"tier": 3, "name": "Dread Sovereign, Ash Embalmer, Plague Scourge, Stygian Adept", "prereq": "10 levels in two Tier 2 branches", "grants": ["corpse burst", "mind rend"]},
            {"tier": 4, "name": "Crimson Kin and Monarch of Ash", "prereq": "Mastery across Tier 3 orders", "grants": ["siphon life", "bone ward"]},
        ],
    },
    "Coven of Mind": {
        "order": "Order of Blood",
        "aliases": ["coven of mind", "coven", "psychic", "psychics", "witch", "warlock"],
        "role": "Dreamweavers, telekinetics, and coven warlocks bending thought and talismans.",
        "desc": "Seers of nocturnal visions and psychic force who pierce minds, weave aetheric shields, and unspool enemy charms.",
        "skills": ["spellcraft", "arcane light", "clairvoyance", "aetheric shield", "mind lance", "dream of titans", "diffuse magic", "psychic wave"],
        "tree": [
            {"tier": 1, "name": "Coven of Mind", "prereq": "None", "grants": ["spellcraft", "arcane light", "clairvoyance"]},
            {"tier": 2, "name": "Dream Mystic", "prereq": "20 levels in Coven of Mind", "grants": ["dream of titans"]},
            {"tier": 2, "name": "Force Bender", "prereq": "20 levels in Coven of Mind", "grants": ["mind lance", "aetheric shield"]},
            {"tier": 2, "name": "Hearth Witch", "prereq": "20 levels in Coven of Mind", "grants": ["diffuse magic"]},
            {"tier": 3, "name": "Cauldron Sage, Dreamweaver, Mind Sovereign, Night Watcher", "prereq": "10 levels in two Tier 2 branches", "grants": ["dream of titans", "diffuse magic"]},
        ],
    },
    # ------------------------------------------------- Protectors and Blood
    "Paladin": {
        "order": "Order of the Protectors",
        "aliases": ["paladin", "crusader", "holy warrior", "templar"],
        "role": "Holy warriors and Crusaders who channel Pantheon devotion into steel, shields, and secret multi-god oaths.",
        "desc": (
            "Oath-bound champions of the Order of the Protectors who pair heavy arms with "
            "direct Pantheon synergy (+25% devotion and miracle grace). Veteran Paladins "
            "branch into Crusader and unlock secret multi-god worship at Level 20+."
        ),
        "skills": ["attack", "mace mastery", "sanctify", "radiant ward", "dawn judgment", "parry", "consecrated wave"],
        "tree": [
            {"tier": 1, "name": "Paladin", "prereq": "None", "grants": ["attack", "mace mastery", "sanctify", "purify corpse"]},
            {"tier": 2, "name": "Crusader", "prereq": "20 levels in Paladin", "grants": ["radiant ward", "dawn judgment"]},
            {"tier": 2, "name": "Oathkeeper", "prereq": "20 levels in Paladin", "grants": ["parry", "sanctify"]},
            {"tier": 3, "name": "Secret Polytheist / High Crusader", "prereq": "Level 20+ Paladin devotion", "grants": ["dawn judgment"]},
        ],
    },
    "Dawnweaver": {
        "order": "Order of the Protectors",
        "aliases": ["dawnweaver", "cleric", "weaver", "priest", "healer"],
        "role": "Radiance-sworn healers, confessors, and templars who mend and ward.",
        "desc": "Servants of the dawn who knit torn flesh, raise sunlit shields, and call down radiant judgment.",
        "skills": ["staff mastery", "minor heal", "sanctify", "arcane light", "sunlit mend", "radiant ward", "cleanse spirit", "dawn judgment", "radiant burst"],
        "tree": [
            {"tier": 1, "name": "Dawnweaver", "prereq": "None", "grants": ["staff mastery", "minor heal", "sanctify", "arcane light"]},
            {"tier": 2, "name": "Oath Confessor", "prereq": "20 levels in Dawnweaver", "grants": ["cleanse spirit"]},
            {"tier": 2, "name": "Sun Mender", "prereq": "20 levels in Dawnweaver", "grants": ["sunlit mend"]},
            {"tier": 2, "name": "Vow Martyr", "prereq": "20 levels in Dawnweaver", "grants": ["radiant ward"]},
            {"tier": 3, "name": "Living Avatar, Banisher, Shield of Dawn, Sun Templar", "prereq": "10 levels in two Tier 2 branches", "grants": ["dawn judgment"]},
            {"tier": 4, "name": "High Prelate", "prereq": "Mastery across Tier 3 branches", "grants": ["sunlit mend", "dawn judgment"]},
        ],
    },
    "Inquisitor of Dusk": {
        "order": "Order of Blood",
        "aliases": ["inquisitor of dusk", "inquisitor", "unraveller", "unraveler", "dusk", "dark cleric"],
        "role": "Stern zealots who brand foes with penance, flay spirits, and trade blood for ruin.",
        "desc": "Judges of the twilight cloister who scour enemies with dusk brands, blood tithes, and unyielding iron penance.",
        "skills": ["mace mastery", "sanctify", "dusk brand", "soul flay", "blood tithe", "anathema", "iron penance", "dusk tempest"],
        "tree": [
            {"tier": 1, "name": "Inquisitor of Dusk", "prereq": "None", "grants": ["mace mastery", "sanctify", "dusk brand"]},
            {"tier": 2, "name": "Pain Binder", "prereq": "20 levels in Inquisitor of Dusk", "grants": ["iron penance"]},
            {"tier": 2, "name": "Hex Tormentor", "prereq": "20 levels in Inquisitor of Dusk", "grants": ["soul flay"]},
            {"tier": 2, "name": "Blood Offerer", "prereq": "20 levels in Inquisitor of Dusk", "grants": ["blood tithe"]},
            {"tier": 3, "name": "Votaries of Shadows, Iron, Ash, and Ruin", "prereq": "10 levels in two or three Tier 2 branches", "grants": ["anathema"]},
        ],
    },
    # ------------------------------------------------- Order of Shadows
    "Gilded Troupe": {
        "order": "Order of Shadows",
        "aliases": ["gilded troupe", "troupe", "acrobat", "bard", "minstrel"],
        "role": "Nimble performers, brawlers, and balladeers whose songs rally and unsettle.",
        "desc": "Tumbling duelists and silver-tongued minstrels who weave acrobatic footwork with inspiring warsongs.",
        "skills": ["attack", "dodge", "troupe stance", "warsong", "hymn of clarity", "glory ballad", "limber grace", "dazzling crescendo"],
        "tree": [
            {"tier": 1, "name": "Gilded Troupe", "prereq": "None", "grants": ["attack", "dodge", "troupe stance"]},
            {"tier": 2, "name": "Balladeer", "prereq": "20 levels in Gilded Troupe", "grants": ["warsong", "hymn of clarity"]},
            {"tier": 2, "name": "Blade Juggler", "prereq": "20 levels in Gilded Troupe", "grants": ["limber grace"]},
            {"tier": 2, "name": "Alley Brawler", "prereq": "20 levels in Gilded Troupe", "grants": ["troupe stance"]},
            {"tier": 3, "name": "Standard Bearer, Tavern Keeper, Court Minstrel", "prereq": "10 levels in two Tier 2 branches", "grants": ["glory ballad"]},
            {"tier": 4, "name": "Master Gleeman and Grand Troubadour", "prereq": "10 levels in all three Tier 3 branches", "grants": ["warsong", "glory ballad"]},
        ],
    },
    "Nightblade": {
        "order": "Order of Shadows",
        "aliases": ["nightblade", "rogue", "lurker", "thief", "assassin"],
        "role": "Shadow-walkers, venom brewers, and sudden assassins striking from ambush.",
        "desc": "Swift shadows who slip behind unguarded foes to deliver devastating backstabs, venom coats, and throat strikes.",
        "skills": ["attack", "dodge", "backstab", "shadowstep", "flurry", "venom coat", "honed eye", "throat strike", "fan of knives"],
        "tree": [
            {"tier": 1, "name": "Nightblade", "prereq": "None", "grants": ["attack", "dodge", "backstab"]},
            {"tier": 2, "name": "Whisper Assassin", "prereq": "20 levels in Nightblade", "grants": ["throat strike"]},
            {"tier": 2, "name": "Venom Brewer", "prereq": "20 levels in Nightblade", "grants": ["venom coat"]},
            {"tier": 2, "name": "Alley Brawler", "prereq": "20 levels in Nightblade", "grants": ["honed eye"]},
            {"tier": 2, "name": "Veil Trickster", "prereq": "20 levels in Nightblade", "grants": ["shadowstep"]},
            {"tier": 3, "name": "Shadow Disciple, Silent Hand, Tavern Keeper, Master Assassin", "prereq": "10 levels in two Tier 2 branches", "grants": ["throat strike", "shadowstep"]},
        ],
    },
    # ------------------------------------------------- Order of Matter (and the Sylvan Warden of Steel)
    "Grovekeeper": {
        "order": "Order of Matter",
        "aliases": ["grovekeeper", "thornblade", "grove"],
        "role": "Custodians of stone, soil, herbs, and storm channeling the living earth.",
        "desc": "Wardens of ancient roots who hurl stone, summon tempests, harden flesh like granite, and mend with earthen warmth.",
        "skills": ["mace mastery", "minor heal", "earthen touch", "hurl boulder", "call tempest", "call lightning", "stone skin", "wild harmony", "thunderhead", "squall", "acid mist", "earthshaker"],
        "tree": [
            {"tier": 1, "name": "Grovekeeper", "prereq": "None", "grants": ["mace mastery", "minor heal", "earthen touch"]},
            {"tier": 2, "name": "Beast Speaker", "prereq": "20 levels in Grovekeeper", "grants": ["wild harmony"]},
            {"tier": 2, "name": "Root Herbalist", "prereq": "20 levels in Grovekeeper", "grants": ["earthen touch"]},
            {"tier": 2, "name": "Sky Watcher", "prereq": "20 levels in Grovekeeper", "grants": ["call tempest"]},
            {"tier": 3, "name": "Stone Adept", "prereq": "10 Beast Speaker + 10 Sky Watcher", "grants": ["hurl boulder", "stone skin"]},
            {"tier": 3, "name": "Soil Shaman", "prereq": "10 Beast Speaker + 10 Root Herbalist", "grants": ["wild harmony"]},
            {"tier": 4, "name": "Deep Earth Chanter", "prereq": "10 Stone Adept + 10 Soil Shaman", "grants": ["call tempest", "stone skin"]},
        ],
    },
    "Shapeshifter": {
        "order": "Order of Matter",
        "aliases": ["skinchanger", "shapeshifter", "shifter", "druid", "druids"],
        "role": "Primal shapeshifters calling upon lupine, ursine, feline, avian, and wyrm forms.",
        "desc": "Fierce changelings who rend prey with feral claws, savage bites, and caustic wyrm breath.",
        "skills": ["attack", "dodge", "feral claw", "rending bite", "beast shift", "caustic gale", "predator instinct", "primal roar"],
        "tree": [
            {"tier": 1, "name": "Shapeshifter", "prereq": "None", "grants": ["attack", "dodge", "feral claw"]},
            {"tier": 2, "name": "Beast Speaker", "prereq": "20 levels in Shapeshifter", "grants": ["predator instinct"]},
            {"tier": 2, "name": "Feral Aspect", "prereq": "20 levels in Shapeshifter", "grants": ["beast shift"]},
            {"tier": 2, "name": "Savage Fang", "prereq": "20 levels in Shapeshifter", "grants": ["rending bite"]},
            {"tier": 3, "name": "Pack Mender, Pack Trainer, Alpha Beast", "prereq": "10 levels in two Tier 2 branches", "grants": ["beast shift", "rending bite"]},
            {"tier": 4, "name": "Wyrm Aspect", "prereq": "Mastery across Tier 3 forms", "grants": ["caustic gale"]},
        ],
    },
    "Sylvan Warden": {
        "order": "Order of Steel",
        "aliases": ["sylvan warden", "woodsman", "ranger", "sylvan", "warden", "archer"],
        "role": "Woodland rangers who infuse steel with ember and storm and bind foes in roots.",
        "desc": "Tireless scouts of the deep boughs who lash out with whirling branches, snare foes in willow roots, and channel storm infusions.",
        "skills": ["attack", "dodge", "willow roots", "whirling boughs", "ember infusion", "storm infusion", "pathfinder", "briar storm"],
        "tree": [
            {"tier": 1, "name": "Sylvan Warden", "prereq": "None", "grants": ["attack", "dodge", "willow roots"]},
            {"tier": 2, "name": "Beast Speaker", "prereq": "20 levels in Sylvan Warden", "grants": ["pathfinder"]},
            {"tier": 2, "name": "Root Herbalist", "prereq": "20 levels in Sylvan Warden", "grants": ["ember infusion"]},
            {"tier": 2, "name": "Bough Guard", "prereq": "20 levels in Sylvan Warden", "grants": ["whirling boughs"]},
            {"tier": 2, "name": "Glade Ward", "prereq": "20 levels in Sylvan Warden", "grants": ["storm infusion"]},
            {"tier": 3, "name": "Grove Protector, Canopy Scout, Pack Trainer", "prereq": "10 levels in two Tier 2 branches", "grants": ["ember infusion", "storm infusion"]},
            {"tier": 4, "name": "Timber Sovereign", "prereq": "10 Grove Protector + 10 Canopy Scout", "grants": ["whirling boughs"]},
        ],
    },
    "Cosmologist": {
        "order": "Order of the Void",
        "aliases": ["cosmologist", "cosmo", "cosmology", "stargazer", "astrologer", "moon mage"],
        "role": "Readers of the three moons and the stars, whose spells rise and fall with the living sky.",
        "desc": "Cosmologists chart the Silver, Crimson and Umbral Moons and the stars between them. Their art grows stronger under starlight, bright moons, conjunctions and eclipses, and some of their spells can be woven only when the heavens are right. Mastery runs along three moon paths of 10 levels each, 30 levels in all: the Crimson Moon (offense, blood-tide and gravity), the Silver Moon (time, mana, wards and scrying), and the Dark Umbral Moon (eclipses, void and silence).",
        "skills": ["spellcraft", "arcane light", "starlight bolt", "crimson tide", "silver ward", "moon scrying", "starfall", "umbral eclipse", "meteor shower"],
        "tree": [
            {"tier": 1, "name": "Cosmologist", "prereq": "None", "grants": ["spellcraft", "arcane light", "starlight bolt", "moon scrying"]},
            {"tier": 2, "name": "Path of the Crimson Moon (10 levels)", "prereq": "10 levels in Cosmologist", "grants": ["crimson tide"]},
            {"tier": 2, "name": "Path of the Silver Moon (10 levels)", "prereq": "10 levels in Cosmologist", "grants": ["silver ward"]},
            {"tier": 2, "name": "Path of the Dark Umbral Moon (10 levels)", "prereq": "10 levels in Cosmologist", "grants": ["umbral eclipse"]},
            {"tier": 3, "name": "Crimson and Silver Conjunction", "prereq": "10 Crimson Moon + 10 Silver Moon", "grants": ["starfall"]},
            {"tier": 3, "name": "Silver and Umbral Conjunction", "prereq": "10 Silver Moon + 10 Umbral Moon", "grants": ["silver ward", "moon scrying"]},
            {"tier": 3, "name": "Crimson and Umbral Conjunction", "prereq": "10 Crimson Moon + 10 Umbral Moon", "grants": ["crimson tide", "umbral eclipse"]},
            {"tier": 4, "name": "Triple Conjunction Master (all three moons, 30 levels)", "prereq": "10 levels in each of the three moon paths", "grants": ["starfall", "umbral eclipse"]},
        ],
    },
    "Heathen": {
        "order": "Order of Blood",
        "aliases": ["heathen", "heathens", "godless", "unbeliever"],
        "role": "The non-godly path, where no god is thanked and none is blamed.",
        "desc": "Students of the powers the temples refuse to name. Heathens begin with small grave magic and later walk toward the Necromancer, the Witch, and the Unraveler.",
        "skills": ["spellcraft", "spark", "siphon life", "magic dart", "corpse burst", "bone ward"],
        "tree": [
            {"tier": 1, "name": "Heathen", "prereq": "None", "grants": ["spellcraft", "spark", "siphon life"]},
            {"tier": 2, "name": "Grave Student", "prereq": "Heathen Guild Level 5", "grants": ["corpse burst"]},
            {"tier": 2, "name": "Bone Student", "prereq": "Heathen Guild Level 8", "grants": ["bone ward"]},
        ],
    },
    "Wayfarer": {
        "order": "Order of the Road",
        "aliases": ["wayfarer", "wayfarers", "support"],
        "role": "Support for everyone else: songs, drinks, runes, and enchantments.",
        "desc": "Travelling helpers who keep a party standing. Wayfarers start with the acrobat's footing and songs, then choose the Bard path or the Cosmologist and Enchanter path.",
        "skills": ["attack", "dodge", "vaulting strike", "troupe stance", "warsong", "hymn of clarity", "glory ballad", "limber grace", "dazzling crescendo"],
        "tree": [
            {"tier": 1, "name": "Wayfarer", "prereq": "None", "grants": ["attack", "dodge", "troupe stance"]},
            {"tier": 2, "name": "Bard path", "prereq": "Wayfarer Guild Level 5", "grants": ["warsong", "hymn of clarity"]},
            {"tier": 2, "name": "Cosmologist path", "prereq": "Wayfarer Guild Level 10", "grants": ["glory ballad"]},
        ],
    },
})

GUILD_ORDER = [
    "Adventurer",
    "Ironbound", "Ashen Fist", "Sylvan Warden",
    "Stormbinder", "Grovekeeper", "Shapeshifter",
    "Arcane Evoker", "Cosmologist",
    "Aegisweaver", "Paladin", "Dawnweaver",
    "Ossuary", "Inquisitor of Dusk", "Coven of Mind",
    "Gilded Troupe", "Nightblade",
    "Heathen", "Wayfarer",
]
PLAYABLE_GUILDS = [g for g in GUILD_ORDER if g != "Adventurer"]


# ------------------------------------------------------------ abilities catalogue
ABILITIES = {
    # --- Core skills (kept verbatim for full backward compatibility)
    "attack": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
               "desc": "Melee weapon mastery. Raises your chance to hit and the damage of every blow."},
    "parry": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
              "desc": "Defensive deflection. Sometimes turns an incoming blow aside with your weapon."},
    "cleave": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.5,
               "desc": "A heavy two-handed strike that bites deep. Use: cleave <monster>."},
    "flurry": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
               "desc": "Rogue multi-strike. Each 20% lets you strike one more engaged foe per round, if your DEX allows. Each extra strike costs 2 EP."},
    "whirlwind": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                  "desc": "Martial Artist multi-strike. Each 20% lets you strike one more engaged foe per round, if your DEX allows. Each extra strike costs 2 EP."},
    "dodge": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
              "desc": "Footwork and instinct. Gives you extra evasion against monster attacks."},
    "backstab": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.8, "ambush": True,
                 "desc": "A vicious opening strike from surprise, often a critical hit. Use: backstab <monster>."},
    "staff mastery": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                     "desc": "Staff mastery. Adds damage to every melee blow, more with a staff."},
    "mace mastery": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                     "desc": "Blunt weapon mastery. Adds damage to every melee blow, more with a mace, hammer or staff."},
    "spellcraft": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                   "desc": "Arcane discipline. Boosts spell damage and lowers the spell point cost of your spells."},

    # --- Core starter spells
    "spark": {"kind": "spell", "origin": "main", "style": "attack", "cost": 5, "low": 10, "high": 16,
              "chant": "sil ven ori", "flourish": "A bright spark of arcane force leaps from your fingertips!",
              "aliases": ["sparks"],
              "desc": "A bright bead of arcane force leaps from your fingertips and bursts against one foe."},
    "fire wave": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 10, "low": 10, "high": 16,
                  "chant": "fieir pahr too", "flourish": "You make the air CLAP with arcane magic!",
                  "aliases": ["firewave", "fire", "wave", "fw"],
                  "desc": "A rolling sheet of flame sweeps the room, searing your chosen foe or every hostile monster near you."},
    "minor heal": {"kind": "spell", "origin": "main", "style": "heal", "cost": 6, "low": 10, "high": 16,
                   "chant": "ver solis mend", "flourish": "Warm amber light knits your wounds.",
                   "aliases": ["heal", "minorheal"],
                   "desc": "A gentle warmth knits torn flesh and steadies the breath, restoring a portion of your hit points."},
    "arcane light": {"kind": "spell", "origin": "main", "style": "light", "cost": 3, "low": 0, "high": 0,
                     "chant": "lumos verin", "flourish": "A pale lantern-mote gathers above your shoulder.",
                     "aliases": ["light", "arcanelight"],
                     "desc": "A floating mote of pale lantern-light gathers about you, brightening the dark and sharpening your spells."},
    "sanctify": {"kind": "spell", "origin": "main", "style": "ward", "cost": 8, "low": 0, "high": 0,
                 "chant": "lux aegis dawn", "flourish": "A holy ward settles over you like warm dawn light.",
                 "aliases": ["sanct", "ward"],
                 "desc": "A holy ward settles over you like warm dawn light, softening the blows of your enemies for a time."},

    # --- Ironbound & Ashen Fist skills
    "iron stance": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                    "desc": "Grounded martial posture that bolsters parry and softens incoming blows."},
    "sunder blow": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.65,
                    "desc": "A bone-rattling overhead blow that cracks guard and armor. Use: use sunder blow <monster>."},
    "war cry": {"kind": "skill", "origin": "main", "style": "buff", "cost": 0, "power": 1.0,
                "desc": "A thunderous battle shout that steels your nerves and restores vigor. Use: use war cry."},
    "shield wall": {"kind": "skill", "origin": "main", "style": "ward", "cost": 0, "power": 1.0,
                    "desc": "Brace behind steel to turn away incoming strikes for a time. Use: use shield wall."},
    "blade dance": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.75,
                    "desc": "A whirling sequence of steel arcs that slices deep. Use: use blade dance <monster>."},
    "unarmed strike": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                       "desc": "Hardened fists and palms that turn bare-handed blows into lethal strikes."},
    "focus breath": {"kind": "skill", "origin": "main", "style": "buff", "cost": 0, "power": 1.0,
                     "desc": "Draw breath to center your spirit and knit light wounds. Use: use focus breath."},
    "tiger claw": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.6,
                   "desc": "A raking feline strike aimed at vulnerable joints. Use: use tiger claw <monster>."},
    "iron palm": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.7,
                  "desc": "A resonant palm thrust that rattles bone through armor. Use: use iron palm <monster>."},
    "inner calm": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                   "desc": "Stillwater discipline that sharpens evasion and steadies combat tempo."},
    "wyrm palm": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.95,
                  "desc": "A blistering master strike carrying the shockwave of a dragon's roar. Use: use wyrm palm <monster>."},

    # --- Aegisweaver, Stormbinder, Arcane Evoker, Ossuary, Coven of Mind spells
    "warding veil": {"kind": "spell", "origin": "main", "style": "ward", "cost": 7,
                     "chant": "velum aegis", "flourish": "A translucent veil of runes wraps around your shoulders.",
                     "desc": "Weaves a shimmering arcane veil that blunts incoming blows."},
    "mirror barrier": {"kind": "spell", "origin": "main", "style": "ward", "cost": 10,
                       "chant": "speculum arcanum", "flourish": "Glass-bright wards orbit you like mirrored shards.",
                       "desc": "Raises a reflective barrier that absorbs heavy punishment."},
    "disrupt arcana": {"kind": "spell", "origin": "main", "style": "attack", "cost": 8, "low": 11, "high": 17,
                       "chant": "frangere nexus", "flourish": "A jagged pulse of unbinding force snaps outward!",
                       "desc": "Tears at a foe's magical essence with a sharp bolt of disruption."},
    "earthbind": {"kind": "spell", "origin": "main", "style": "attack", "cost": 9, "low": 11, "high": 16,
                  "chant": "terra vinculum", "flourish": "Crag-stones erupt around your foe's feet!",
                  "desc": "Calls up crushing stone tendrils to bruise and anchor a single foe."},
    "runic shield": {"kind": "spell", "origin": "main", "style": "ward", "cost": 11,
                     "chant": "sigillum ferri", "flourish": "An interlocking ring of iron-bright runes locks into place.",
                     "desc": "Forges an arch-aegis of layered runes around your body."},
    "cinder armor": {"kind": "spell", "origin": "main", "style": "ward", "cost": 8,
                     "chant": "cinis lorica", "flourish": "A mantle of glowing embers settles over your cloak.",
                     "desc": "Cloaks you in a crackling shell of living cinders."},
    "frost lance": {"kind": "spell", "origin": "main", "style": "attack", "cost": 7, "low": 9, "high": 15,
                    "chant": "glacies hasta", "flourish": "A spear of rime-white ice streaks from your outstretched palm!",
                    "desc": "Hurls a razor-edged lance of winter frost at one foe."},
    "magma boulder": {"kind": "spell", "origin": "main", "style": "attack", "cost": 11, "low": 11, "high": 18,
                      "chant": "ignis petra", "flourish": "A molten sphere of volcanic stone hurtles forward!",
                      "desc": "Fuses earth and fire into a searing volcanic boulder."},
    "mist shroud": {"kind": "spell", "origin": "main", "style": "ward", "cost": 9,
                    "chant": "nebula velum", "flourish": "Cool silver mist coils around your silhouette.",
                    "desc": "Blurs your outline in swirling vapor, turning strikes aside."},
    "chain tempest": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 14, "low": 13, "high": 20,
                      "chant": "fulgur catenam", "flourish": "Forked arcs of violet lightning leap across the room!",
                      "desc": "Unleashes a roaring elemental storm that strikes every hostile foe nearby."},
    "prismatic bolt": {"kind": "spell", "origin": "main", "style": "attack", "cost": 8, "low": 10, "high": 16,
                       "chant": "prisma sagitta", "flourish": "A multi-hued lance of pure evocation streaks forth!",
                       "desc": "Fires a refracted bolt cycling through flame, frost, and storm."},
    "force lance": {"kind": "spell", "origin": "main", "style": "attack", "cost": 10, "low": 11, "high": 18,
                    "chant": "vis aetheris", "flourish": "A colorless spear of raw kinetic force slams into your foe!",
                    "desc": "Drives an unstoppable lance of compressed aether through a target."},
    "aether surge": {"kind": "spell", "origin": "main", "style": "buff", "cost": 4,
                     "chant": "aether renascor", "flourish": "A bright tide of arcane clarity floods your veins.",
                     "desc": "Draws ambient aether back into your spirit, steadying health and focus."},
    "siphon life": {"kind": "spell", "origin": "main", "style": "drain", "cost": 9, "low": 9, "high": 15,
                    "chant": "vita haurio", "flourish": "A pallid thread of crimson vitality coils back into your palm.",
                    "desc": "Drains a foe's life force to knit your own wounds."},
    "corpse burst": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 12, "high": 18,
                     "chant": "ossa fractura", "flourish": "A grim concussive wave of grave-ash tears through the room!",
                     "desc": "Detonates lingering grave resonance against every hostile creature present."},
    "mind rend": {"kind": "spell", "origin": "main", "style": "attack", "cost": 10, "low": 12, "high": 18,
                  "chant": "mens scindo", "flourish": "An unseen spike of cold dread pierces your enemy's skull.",
                  "desc": "Lacerates a foe's thoughts with ruthless necromantic focus."},
    "bone ward": {"kind": "spell", "origin": "main", "style": "ward", "cost": 9,
                  "chant": "ossea murus", "flourish": "Pale splinters of spectral marrow knit into a ribs-like shield.",
                  "desc": "Surrounds you with a rattling bulwark of conjured bone."},
    "grave rites": {"kind": "spell", "origin": "main", "style": "buff", "cost": 6,
                    "chant": "requiem umbra", "flourish": "Cold lantern-smoke curls around you, restoring dark vigor.",
                    "desc": "Performs a quiet ossuary rite that restores vitality."},
    "clairvoyance": {"kind": "spell", "origin": "main", "style": "buff", "cost": 5,
                     "chant": "oculus mentis", "flourish": "Your inner sight widens, clarifying every shadow nearby.",
                     "desc": "Sharpens psychic awareness and steadies your composure."},
    "aetheric shield": {"kind": "spell", "origin": "main", "style": "ward", "cost": 9,
                        "chant": "scutum mentis", "flourish": "A taut dome of telekinetic pressure hums around you.",
                        "desc": "Bends kinetic force into a resilient psychic barrier."},
    "mind lance": {"kind": "spell", "origin": "main", "style": "attack", "cost": 9, "low": 11, "high": 17,
                   "chant": "cuspis psychis", "flourish": "A needle of white-hot thought drives straight into your foe!",
                   "desc": "Impales a single target with focused telekinetic will."},
    "dream of titans": {"kind": "spell", "origin": "main", "style": "buff", "cost": 8,
                        "chant": "somnium gigantum", "flourish": "Ancient dream-strength surges through your limbs.",
                        "desc": "Channels titanic dream-vitality to mend and fortify you."},
    "diffuse magic": {"kind": "spell", "origin": "main", "style": "attack", "cost": 8, "low": 10, "high": 15,
                      "chant": "solvere arcanum", "flourish": "A rippling wave of coven silver unravels hostile energy!",
                      "desc": "Strikes a target with unraveling coven force."},

    # --- Dawnweaver & Inquisitor of Dusk spells
    "sunlit mend": {"kind": "spell", "origin": "main", "style": "heal", "cost": 10, "low": 18, "high": 28,
                    "chant": "solis sanitas", "flourish": "Golden warmth pours over you like morning light.",
                    "desc": "Calls down rich sunlit healing to restore substantial hit points."},
    "radiant ward": {"kind": "spell", "origin": "main", "style": "ward", "cost": 10,
                     "chant": "corona fidei", "flourish": "A halo of steady dawn-fire shields your frame.",
                     "desc": "Surrounds you in consecrated radiance that blunts enemy blows."},
    "cleanse spirit": {"kind": "spell", "origin": "main", "style": "heal", "cost": 7, "low": 12, "high": 19,
                       "chant": "purga anima", "flourish": "A cool breeze of chapel incense washes fatigue away.",
                       "desc": "Purifies spirit and body, restoring health and calm."},
    "dawn judgment": {"kind": "spell", "origin": "main", "style": "attack", "cost": 8, "low": 11, "high": 17,
                      "chant": "judicium lucis", "flourish": "A pillar of incandescent dawn light crashes downward!",
                      "desc": "Smites a single foe with unforgiving sunlit radiance."},
    "dusk brand": {"kind": "spell", "origin": "main", "style": "attack", "cost": 8, "low": 11, "high": 17,
                   "chant": "nota vesperi", "flourish": "A smoldering sigil of dusk sears across your foe!",
                   "desc": "Marks a target with a burning brand of twilight judgment."},
    "soul flay": {"kind": "spell", "origin": "main", "style": "attack", "cost": 10, "low": 11, "high": 18,
                  "chant": "anima flagella", "flourish": "Violet lashes of dusk light scourge your enemy!",
                  "desc": "Scourges a target's spirit with relentless inquisitorial power."},
    "blood tithe": {"kind": "spell", "origin": "main", "style": "drain", "cost": 9, "low": 10, "high": 16,
                    "chant": "sanguis decima", "flourish": "Dark penitential fire draws strength from your foe into you.",
                    "desc": "Exacts a crimson tithe, wounding a foe to restore your own health."},
    "anathema": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 13, "low": 12, "high": 19,
                 "chant": "maledictio vesperi", "flourish": "A booming decree of dusk shakes the stones underfoot!",
                 "desc": "Pronounces ruin upon every hostile creature in the room."},
    "iron penance": {"kind": "spell", "origin": "main", "style": "ward", "cost": 9,
                     "chant": "ferrum paenitentia", "flourish": "Stern iron-gray light hardens around your shoulders.",
                     "desc": "Turns suffering into resolve, softening incoming blows."},

    # --- Gilded Troupe & Nightblade skills/songs
    "troupe stance": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                      "desc": "Balanced acrobatic footing that heightens dodge and deft movement."},
    "warsong": {"kind": "spell", "origin": "main", "style": "buff", "cost": 6,
                "chant": "cantus ferri", "flourish": "Your ringing battle ballad lifts your heart and steadies your sword arm!",
                "desc": "A stirring ballad that restores vigor and steel resolve."},
    "hymn of clarity": {"kind": "spell", "origin": "main", "style": "heal", "cost": 7, "low": 12, "high": 18,
                        "chant": "hymnus lucidus", "flourish": "Clear notes echo through the air, knitting your breath and wounds.",
                        "desc": "A lyrical hymn that mends weariness and light wounds."},
    "glory ballad": {"kind": "spell", "origin": "main", "style": "ward", "cost": 8,
                     "chant": "gloria cantata", "flourish": "An inspiring refrain surrounds you with bold poise.",
                     "desc": "Rallies your spirit with legendary verse, turning aside blows."},
    "limber grace": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                     "desc": "Supple tumbling reflexes that add steady evasion in combat."},
    "shadowstep": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.65,
                   "desc": "Slip through the dim edge of sight to strike an exposed flank. Use: use shadowstep <monster>."},
    "venom coat": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.55,
                   "desc": "Lash out with a venom-slick blade that bites deep. Use: use venom coat <monster>."},
    "honed eye": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                  "desc": "Razor-sharp perception that improves accuracy and critical openings."},
    "throat strike": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.85,
                      "desc": "A lethal, surgical lunge aimed at a foe's weakest point. Use: use throat strike <monster>."},

    # --- Cosmologist abilities (attuned to the live sky, see world.celestial)
    "starlight bolt": {"kind": "spell", "origin": "main", "style": "attack", "cost": 7, "low": 10, "high": 16,
                       "chant": "astra lucis", "flourish": "A slender lance of gathered starlight leaps from your open palm!",
                       "aliases": ["starlight", "starbolt"],
                       "desc": "Hurls a lance of starlight. Grows stronger under stars, bright moons, and alignments."},
    "crimson tide": {"kind": "spell", "origin": "main", "style": "attack", "cost": 10, "low": 11, "high": 17,
                     "chant": "cruor lunae trahit", "flourish": "The pull of the Crimson Moon drags a red tide of force down upon your foe!",
                     "aliases": ["crimson", "blood tide", "bloodtide"],
                     "desc": "Crimson Moon path: offense, blood-tide and crushing lunar gravity."},
    "silver ward": {"kind": "spell", "origin": "main", "style": "ward", "cost": 9,
                    "chant": "argentum tuetur", "flourish": "A cool silver halo, thin as moonlight on water, settles around you.",
                    "aliases": ["silverward"],
                    "desc": "Silver Moon path: a lunar ward of time and stillness that softens incoming blows."},
    "moon scrying": {"kind": "spell", "origin": "main", "style": "buff", "cost": 5,
                     "chant": "speculum lunae", "flourish": "You gaze into an imagined mirror of moonlit water and feel the sky answer.",
                     "aliases": ["scry", "scrying"],
                     "desc": "Silver Moon path: scrying that steadies your vigor and reads the heavens."},
    "starfall": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 13, "low": 11, "high": 17,
                 "chant": "cadunt stellae", "flourish": "Burning shards of starlight rain down across the chamber!",
                 "aliases": ["star fall", "falling stars"],
                 "desc": "Phase-gated: calls down falling stars, only while stars are out (dusk, night, dawn). Stronger under full or aligned moons."},
    "umbral eclipse": {"kind": "spell", "origin": "main", "style": "attack", "cost": 13, "low": 11, "high": 18,
                       "chant": "umbra obscurat", "flourish": "A disc of perfect darkness swallows the light around your foe!",
                       "aliases": ["eclipse", "umbral"],
                       "desc": "Dark Umbral Moon path, phase-gated: void and silence, only under a New Umbral Moon or any eclipse. Far stronger during an eclipse."},
    # --- Grovekeeper, Shapeshifter, Sylvan Warden abilities
    "earthen touch": {"kind": "spell", "origin": "main", "style": "heal", "cost": 8, "low": 14, "high": 22,
                      "chant": "terra tactus", "flourish": "Deep moss-cool vitality rises from the ground into your limbs.",
                      "desc": "Draws quiet restorative strength from soil and root."},
    "hurl boulder": {"kind": "spell", "origin": "main", "style": "attack", "cost": 9, "low": 11, "high": 17,
                     "chant": "saxum jacio", "flourish": "A jagged slab of granite tears free and slams into your foe!",
                     "desc": "Launches a heavy stone boulder with crushing earth magic."},
    "call tempest": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                     "chant": "procella veni", "flourish": "Thunder cracks overhead as gale and hail sweep the room!",
                     "desc": "Summons a localized storm that batters every hostile foe nearby."},
    "stone skin": {"kind": "spell", "origin": "main", "style": "ward", "cost": 9,
                   "chant": "cutis lapidis", "flourish": "Your skin takes on the slate-gray resilience of riverbed stone.",
                   "desc": "Hardens your body against blades and claws."},
    "wild harmony": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                     "desc": "Attunement with the living wild that sharpens both spell and staff."},
    "feral claw": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.55,
                   "desc": "A savage sweeping rake with shifted claws. Use: use feral claw <monster>."},
    "rending bite": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.75,
                     "desc": "Lunges forward with lupine jaws to tear deep. Use: use rending bite <monster>."},
    "beast shift": {"kind": "skill", "origin": "main", "style": "ward", "cost": 0, "power": 1.0,
                    "desc": "Assume a thickened ursine hide that shrugs off punishment. Use: use beast shift."},
    "caustic gale": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 12, "high": 18,
                     "chant": "draco halitus", "flourish": "An acrid, emerald wind rolls across every enemy before you!",
                     "desc": "Exhales a wyrm-born gust of caustic vapor across the room."},
    "predator instinct": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                          "desc": "Hunter's reflexes that heighten both evasion and melee ferocity."},
    "willow roots": {"kind": "spell", "origin": "main", "style": "attack", "cost": 8, "low": 11, "high": 16,
                     "chant": "salix radix", "flourish": "Tough, whipping roots burst from the floor to snare your foe!",
                     "desc": "Calls up lashing woodland roots to bruise and bind a target."},
    "whirling boughs": {"kind": "skill", "origin": "main", "style": "strike", "cost": 0, "power": 1.65,
                        "desc": "A sweeping woodland flourish that batters an enemy back. Use: use whirling boughs <monster>."},
    "ember infusion": {"kind": "spell", "origin": "main", "style": "attack", "cost": 9, "low": 11, "high": 17,
                       "chant": "ignis infusio", "flourish": "Crackling hearth-flame arcs from your weapon into your foe!",
                       "desc": "Channels woodland ember force into a searing burst."},
    "storm infusion": {"kind": "spell", "origin": "main", "style": "attack", "cost": 10, "low": 12, "high": 18,
                       "chant": "tonitrus infusio", "flourish": "Bright lightning snaps along your forearm and strikes home!",
                       "desc": "Channels crackling sky-fire into a blistering shock."},
    "pathfinder": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                   "desc": "Woodland instinct that improves footing, dodge, and precision."},

    # --- Wave E Lightning & Druid Cloud abilities
    "lightning bolt": {"kind": "spell", "origin": "main", "style": "attack", "element": "lightning", "cost": 7, "low": 10, "high": 16,
                       "chant": "fulgur telum", "flourish": "A jagged spear of blue-white lightning leaps from your palm!",
                       "aliases": ["lbolt"],
                       "desc": "Hurls a jagged bolt of crackling lightning at a single foe."},
    "chain lightning": {"kind": "spell", "origin": "main", "style": "aoe", "element": "lightning", "cost": 12, "low": 11, "high": 17,
                        "chant": "fulgur catena", "flourish": "Forked arcs of lightning snap from foe to foe across the room!",
                        "aliases": ["clightning"],
                        "desc": "Unleashes forked arcs of lightning across hostile monsters in the room."},
    "shocking grasp": {"kind": "spell", "origin": "main", "style": "attack", "element": "lightning", "cost": 4, "low": 7, "high": 11,
                       "chant": "tactus fulgur", "flourish": "Bright static crackles across your fingertips as you strike!",
                       "aliases": ["shock", "grasp"],
                       "desc": "Delivers a tight, low-cost jolt of close-range electric force into one foe."},
    "call lightning": {"kind": "spell", "origin": "main", "style": "aoe", "element": "lightning", "cost": 11, "low": 12, "high": 18,
                       "chant": "caelum fulgur", "flourish": "A booming spear of sky-lightning crashes down from above!",
                       "aliases": ["call_lightning"],
                       "desc": "Calls down a booming spear of sky-lightning upon your enemies."},
    "thunderhead": {"kind": "spell", "origin": "main", "style": "cloud", "element": "lightning", "cost": 10, "low": 0, "high": 0,
                    "chant": "nimbus tonitrus", "flourish": "A crackling thunderhead rolls in overhead!",
                    "aliases": ["storm cloud", "lightning cloud"],
                    "desc": "Summons a crackling storm cloud overhead for 90 seconds (+40% lightning, +1 arc target)."},
    "squall": {"kind": "spell", "origin": "main", "style": "cloud", "element": "water", "cost": 8, "low": 0, "high": 0,
               "chant": "nimbus imber", "flourish": "A cold rain cloud bursts overhead, soaking the ground!",
               "aliases": ["drenching squall", "rain cloud"],
               "desc": "Summons a cold rain cloud that soaks the room for 90 seconds (-25% fire, douses burning)."},
    "acid mist": {"kind": "spell", "origin": "main", "style": "cloud", "element": "acid", "cost": 10, "low": 0, "high": 0,
                  "chant": "nebula acidum", "flourish": "Biting green vapor billows across the ground!",
                  "aliases": ["acid cloud"],
                  "desc": "Fills the room with biting green vapor for 60 seconds (+20% physical taken, explodes on fire)."},

    # --- Special Quest-Locked Abilities (scaffolding hooks)
    "sunfire lance": {"kind": "spell", "origin": "quest", "style": "attack", "cost": 12, "low": 16, "high": 24,
                      "chant": "solis hasta", "flourish": "A blinding spear of solar fire tears across the chamber!",
                      "source_note": "Quest unlock: Trials of the Sunken Spire",
                      "desc": "A forbidden solar incantation earned only through ancient questing."},
    "oathbreaker ward": {"kind": "spell", "origin": "quest", "style": "ward", "cost": 10,
                         "chant": "foedus fractum", "flourish": "Obsidian ribbons of sworn defiance coil about you.",
                         "source_note": "Quest unlock: The Oathbreaker's Vault",
                         "desc": "A defiant ward granted only to those who survive the Oathbreaker's trial."},
    "whisper of the old city": {"kind": "skill", "origin": "quest", "style": "strike", "cost": 0, "power": 1.9,
                                "source_note": "Quest unlock: Secrets of Old Red Dragon City",
                                "desc": "A forgotten street-fighter's feint passed down in the old ruins."},
    "wyrmscale fortitude": {"kind": "skill", "origin": "quest", "style": "passive", "cost": 0, "power": 1.0,
                            "source_note": "Quest unlock: The Wyrm's Crucible",
                            "desc": "Hardens skin and nerve against lethal blows."},

    # --- Special Item-Bound Abilities (scaffolding hooks)
    "blink step": {"kind": "spell", "origin": "item", "style": "buff", "cost": 6,
                   "chant": "passus lucis", "flourish": "You flicker half a pace through lantern-light, shrugging off fatigue.",
                   "source_note": "Item-bound: Boots of the Flickering Lantern",
                   "desc": "A swift displacement charm usable only while wearing its bound boots."},
    "ashen siphon": {"kind": "spell", "origin": "item", "style": "drain", "cost": 10, "low": 12, "high": 19,
                     "chant": "cinis haurio", "flourish": "Gray sparks leap from the Ashen Signet, draining your foe.",
                     "source_note": "Item-bound: Ashen Signet",
                     "desc": "A life-drinking signet spell that vanishes the instant the ring is removed."},

    # --- Special One-of-a-Kind Realm Relics (single holder at a time)
    "crown of the red dragon": {"kind": "spell", "origin": "unique", "style": "aoe", "cost": 15, "low": 18, "high": 28,
                                "chant": "draco ruber imperat", "flourish": "A phantom crown of crimson fire blazes above your brow!",
                                "source_note": "One-of-a-kind realm relic: only one adventurer in the world may hold it at a time.",
                                "desc": "Calls down the sovereign breath of the Red Dragon upon every hostile foe in sight."},
    "eye of the eclipsed sun": {"kind": "spell", "origin": "unique", "style": "attack", "cost": 14, "low": 20, "high": 30,
                                "chant": "sol obscuratus", "flourish": "A ring of black-gold fire opens in the air and sears your foe!",
                                "source_note": "One-of-a-kind realm relic: stealable and requires active use to retain.",
                                "desc": "Unleashes an eclipsed solar beam known to only one soul across the realm."},

    # --- Level 15 Guild Area Attacks (pack-clearing power spike)
    "steel tempest": {"kind": "skill", "origin": "main", "style": "aoe", "cost": 0, "power": 1.35,
                      "desc": "A wide sweeping arc of steel that strikes every enemy in the room. Use: use steel tempest."},
    "shockwave palm": {"kind": "skill", "origin": "main", "style": "aoe", "cost": 0, "power": 1.35,
                       "desc": "Releases a concussive wave of ki that batters every enemy in the room. Use: use shockwave palm."},
    "briar storm": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                    "chant": "spina procella", "flourish": "A whirling wall of barbed briars lashes every enemy in the room!",
                    "desc": "Summons a storm of whipping thorns across every foe in the room."},
    "maelstrom": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                  "chant": "vortex elementis", "flourish": "Fire, hail, and lightning converge into a room-wide maelstrom!",
                  "desc": "Unleashes a raging elemental maelstrom against every enemy in the room."},
    "earthshaker": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                    "chant": "terra quassare", "flourish": "The ground splits and heaves beneath every enemy in the room!",
                    "desc": "Sends a crushing seismic shockwave through every foe in the room."},
    "primal roar": {"kind": "skill", "origin": "main", "style": "aoe", "cost": 0, "power": 1.35,
                    "desc": "Unleashes a feral shockwave roar that mauls every enemy in the room. Use: use primal roar."},
    "arcane nova": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                    "chant": "nova arcana", "flourish": "A blinding ring of pure arcane force detonates across the room!",
                    "desc": "Detonates an expanding ring of arcane energy against every enemy in the room."},
    "meteor shower": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                      "chant": "caelum lapides", "flourish": "Blazing stones streak down across every enemy in the room!",
                      "desc": "Calls down a barrage of celestial meteors on every foe in the room."},
    "runic nova": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                   "chant": "sigillum fractura", "flourish": "Shattering ward-runes burst outward into every enemy in the room!",
                   "desc": "Shatters protective runes into a blast that strikes every foe in the room."},
    "consecrated wave": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                         "chant": "lux consecrata", "flourish": "A tide of holy light sweeps through every enemy in the room!",
                         "desc": "Sends a consecrated wave of holy light across every foe, dealing bonus damage to undead."},
    "radiant burst": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                      "chant": "aurora fulgor", "flourish": "Blazing dawn-light erupts across every enemy in the room!",
                      "desc": "Erupts with holy dawn-light against every foe in the room, dealing bonus damage to undead."},
    "bone storm": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                   "chant": "ossa turbo", "flourish": "A cyclone of jagged bone shards tears through every enemy in the room!",
                   "desc": "Whips a storm of razor bone fragments across every foe in the room."},
    "dusk tempest": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                     "chant": "crepusculum ira", "flourish": "A freezing squall of dusk-fire engulfs every enemy in the room!",
                     "desc": "Sweeps the room with a tempest of dusk-fire, striking every foe."},
    "psychic wave": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                     "chant": "mens unda", "flourish": "A silent psionic shockwave hammers the mind of every enemy here!",
                     "desc": "Sends a crushing wave of mental force through every foe in the room."},
    "dazzling crescendo": {"kind": "spell", "origin": "main", "style": "aoe", "cost": 12, "low": 11, "high": 17,
                           "chant": "cantus fulmen", "flourish": "A thunderous chord bursts across every enemy in the room!",
                           "desc": "Strikes every foe in the room with a concussive sonic crescendo."},
    "fan of knives": {"kind": "skill", "origin": "main", "style": "aoe", "cost": 0, "power": 1.35,
                      "desc": "Hurls a razor fan of hidden blades into every enemy in the room. Use: use fan of knives."},
}

FREESTANDING_GUILD_ORDER = []


def _register_freestanding():
    try:
        from world import freestanding_guilds as FG
    except Exception:
        return
    for gname in FG.FREESTANDING_GUILD_ORDER:
        spec = FG.FREESTANDING_GUILDS[gname]
        if gname not in GUILDS:
            GUILDS[gname] = {
                "order": FG.FREESTANDING_ORDER,
                "aliases": list(spec.get("aliases", [])),
                "role": spec.get("role", ""),
                "desc": spec.get("desc", ""),
                "skills": list(spec.get("skills", [])),
                "tree": list(spec.get("tree", [])),
                "freestanding": True,
                "max_level": int(spec.get("max_level", 20)),
                "join_note": spec.get("join_note", ""),
            }
        if gname not in GUILD_ORDER:
            GUILD_ORDER.append(gname)
        if gname not in FREESTANDING_GUILD_ORDER:
            FREESTANDING_GUILD_ORDER.append(gname)
    for key, ab in FG.FREESTANDING_ABILITIES.items():
        if key not in ALL_ABILITIES:
            entry = dict(ab)
            entry.setdefault("origin", "freestanding")
            entry.setdefault("cost", 0)
            entry.setdefault("power", 1.0)
            ALL_ABILITIES[key] = entry


ALL_ABILITIES = dict(ABILITIES)
_register_freestanding()

ABILITY_ORDER = list(ABILITIES.keys())
ALL_ABILITY_ORDER = list(ALL_ABILITIES.keys())

ABILITY_ALIASES = {
    "mace": "mace mastery", "maces": "mace mastery", "macemastery": "mace mastery",
    "staff": "staff mastery", "staves": "staff mastery", "staffmastery": "staff mastery",
    "firewave": "fire wave", "fire": "fire wave", "fw": "fire wave",
    "heal": "minor heal", "minorheal": "minor heal",
    "light": "arcane light", "arcanelight": "arcane light",
    "spell craft": "spellcraft", "back stab": "backstab",
    "sunder": "sunder blow", "warcry": "war cry", "shieldwall": "shield wall",
    "bladedance": "blade dance", "unarmed": "unarmed strike",
    "tiger": "tiger claw", "ironpalm": "iron palm", "wyrmpalm": "wyrm palm",
    "frost": "frost lance", "magma": "magma boulder", "tempest": "chain tempest",
    "prismatic": "prismatic bolt", "forcelance": "force lance", "siphon": "siphon life",
    "corpse": "corpse burst", "mindrend": "mind rend", "mindlance": "mind lance",
    "sunlit": "sunlit mend", "judgment": "dawn judgment", "duskbrand": "dusk brand",
    "soulflay": "soul flay", "bloodtithe": "blood tithe", "throat": "throat strike",
    "boulder": "hurl boulder", "stoneskin": "stone skin", "claw": "feral claw",
    "bite": "rending bite", "roots": "willow roots", "boughs": "whirling boughs",
    "starlight": "starlight bolt", "crimson": "crimson tide", "blood tide": "crimson tide",
    "scry": "moon scrying", "scrying": "moon scrying", "eclipse": "umbral eclipse", "umbral": "umbral eclipse",
}

# In-memory registry of single-holder unique realm abilities (persisted via Evennia ServerConfig when available).
try:
    from world import freestanding_guilds as _FG_ALIAS
    for _al, _canon in _FG_ALIAS.FREESTANDING_ABILITY_ALIASES.items():
        ABILITY_ALIASES.setdefault(_al, _canon)
except Exception:
    pass


def is_freestanding(guild_name):
    return guild_name in FREESTANDING_GUILD_ORDER


_UNIQUE_HOLDERS = {}


# ------------------------------------------------------------ lookups & views
def resolve_guild(name):
    """Resolve a guild name, legacy starter class, or alias to its canonical guild key."""
    text = " ".join((name or "").strip().lower().replace("_", " ").split())
    if not text:
        return None
    if text in LEGACY_CLASS_MAP:
        return LEGACY_CLASS_MAP[text]
    for gname in GUILD_ORDER:
        if gname.lower() == text:
            return gname
    for gname in GUILD_ORDER:
        if text in GUILDS[gname].get("aliases", []):
            return gname
    hits = [gname for gname in GUILD_ORDER if gname.lower().startswith(text)]
    if len(hits) == 1:
        return hits[0]
    alias_hits = [gname for gname in GUILD_ORDER if any(a.startswith(text) for a in GUILDS[gname].get("aliases", []))]
    uniq = list(dict.fromkeys(alias_hits))
    if len(uniq) == 1:
        return uniq[0]
    return None


def quest_abilities(char):
    raw = char.attributes.get("quest_abilities") or []
    return [k for k in raw if k in ABILITIES and ABILITIES[k]["origin"] == "quest"]


def item_abilities(char):
    found = []
    for obj in getattr(char, "contents", []) or []:
        if getattr(obj.db, "worn", False) or getattr(obj.db, "wielded", False):
            grants = getattr(obj.db, "grants_ability", None)
            if isinstance(grants, str) and grants in ABILITIES and grants not in found:
                found.append(grants)
            elif isinstance(grants, (list, tuple)):
                for g in grants:
                    if g in ABILITIES and g not in found:
                        found.append(g)
    return found


def unique_holder(key):
    return _UNIQUE_HOLDERS.get(key)


def claim_unique_ability(char, key):
    if key not in ABILITIES or ABILITIES[key]["origin"] != "unique":
        return False
    _UNIQUE_HOLDERS[key] = char.key
    return True


def unique_abilities(char):
    return [k for k, holder in _UNIQUE_HOLDERS.items() if holder == char.key and k in ABILITIES]


def guilds_roster_text(char=None):
    if char is not None:
        try:
            from world import guild_reveal
            return guild_reveal.roster_text(char)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    lines = [
        "The Six Alpha Orders and Fifteen Guilds of HOLM",
        "=" * 72,
    ]
    for order_name, order_desc in ALPHA_ORDERS:
        lines.append("")
        lines.append("%s (%s)" % (order_name, order_desc))
        for gname in PLAYABLE_GUILDS:
            spec = GUILDS[gname]
            if spec["order"] != order_name:
                continue
            starter = ""
            for leg, canon in LEGACY_CLASS_MAP.items():
                if canon == gname:
                    starter = " [alias: %s]" % leg
                    break
            lines.append("  %-19s %s%s" % (gname, spec["role"], starter))
            if gname in ORDER_NOTES:
                lines.append("  %-19s Note: %s" % ("", ORDER_NOTES[gname]))
    if FREESTANDING_GUILD_ORDER:
        lines.append("")
        lines.append("Freestanding Guilds (Cross-Order secondary guilds; hold one alongside your Alpha guild)")
        for gname in FREESTANDING_GUILD_ORDER:
            spec = GUILDS[gname]
            lines.append("  %-26s %s" % (gname, spec["role"]))
    lines.append("")
    lines.append("Inspect any guild's full tree with: guild <name>")
    lines.append("Join an Alpha or Freestanding guild with: guild join <name> (or join <name>)")
    lines.append("Respec into another Alpha guild anytime with: reincarnate <name>")
    return "\n".join(lines)


def guild_detail_text(guild_name, char=None):
    gname = resolve_guild(guild_name)
    if not gname:
        if char is not None:
            try:
                from world import guild_reveal
                key = guild_reveal.tree_key_for(guild_name)
                if key and guild_reveal.can_see_tree_guild(char, key):
                    from world import guild_trees_200 as T
                    return T.format_guild_tree(key) if key in T.TREES_200 else None
            except Exception:
                pass
        return None
    if char is not None:
        try:
            from world import guild_reveal
            if not guild_reveal.can_see_guild(char, gname):
                return None
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    spec = GUILDS[gname]
    lines = [
        "%s (%s)" % (gname, spec["order"]),
        "=" * 72,
        spec["desc"],
    ]
    if gname == "Shapeshifter":
        lines.append("Branches: Thornblade and Adept of the Stones.")
        lines.append("Beast forms: Shapeshifter.")
    if gname in ORDER_NOTES:
        lines.append("Note: %s" % ORDER_NOTES[gname])
    lines += [
        "",
        "Guild Progression Tree:",
    ]
    for node in spec["tree"]:
        grants = ", ".join(node["grants"])
        lines.append("  Tier %d | %-28s | Prereq: %s" % (node["tier"], node["name"], node["prereq"]))
        lines.append("         Grants: %s" % grants)
    lines.append("")
    lines.append("Main Guild Skills and Spells (%d):" % len(spec["skills"]))
    for key in spec["skills"]:
        ab = ALL_ABILITIES[key]
        tag = "spell, %d SP" % ab["cost"] if ab["kind"] == "spell" else "skill"
        lines.append("  %-16s (%-12s) %s" % (key, tag, ab["desc"]))
    aliases = [a for a in spec.get("aliases", []) if a != gname.lower()]
    if aliases:
        lines.append("")
        lines.append("Accepted aliases: %s" % ", ".join(aliases))
    try:
        from world import guild_lineup as _GL
        _race_lines = _GL.guild_race_lines(gname)
        if _race_lines:
            lines.append("")
            lines.extend(_race_lines)
    except Exception:
        pass
    if is_freestanding(gname):
        if spec.get("join_note"):
            lines.append("Eligibility: %s" % spec["join_note"])
        lines.append("Join alongside your Alpha guild with: guild join %s" % gname.lower())
    else:
        lines.append("Join at the Adventurers' Guild Entrance with: guild join %s (or join %s)" % (gname.lower(), gname.lower()))
    return "\n".join(lines)

# Wave F: Bloodmancer sub-guild arts + Rogue/Assassin shadow_eye + weakspot_sense
_WAVE_F_ABILITIES = {
    "extract blood": {"kind": "skill", "origin": "subguild", "style": "ritual", "cost": 0, "power": 1.0,
                      "desc": "Harvest a tiered blood vial from a fallen corpse."},
    "inscribe lure": {"kind": "spell", "origin": "subguild", "style": "ritual", "cost": 6, "power": 1.0,
                      "desc": "Paint blood-lure graffiti to draw extra monster packs over time (plant-and-return)."},
    "blood curse": {"kind": "spell", "origin": "subguild", "style": "curse", "cost": 8, "power": 1.0,
                    "desc": "Inscribe a blood-chalk curse inducing Holy Dread on the room."},
    "corpse rite": {"kind": "spell", "origin": "subguild", "style": "ritual", "cost": 10, "power": 1.0,
                    "desc": "Trace a blood circle over corpses to raise Blood Demons after incubation."},
    "crimson tether": {"kind": "spell", "origin": "subguild", "style": "drain", "cost": 7, "power": 1.0,
                       "desc": "Link yourself to a foe, redirecting 25% of incoming damage and leeching HP."},
    "hemorrhage": {"kind": "spell", "origin": "subguild", "style": "attack", "cost": 6, "low": 7, "high": 15,
                   "desc": "Inflict stacking bleed that tears open whenever the target attacks or moves."},
    "blood boil": {"kind": "spell", "origin": "subguild", "style": "aoe", "cost": 12, "low": 10, "high": 22,
                   "desc": "Detonate blood across every hostile in the room, crushing bleeding packs."},
    "sanguine pact": {"kind": "spell", "origin": "subguild", "style": "buff", "cost": 0, "power": 1.3,
                      "desc": "Sacrifice HP to surge SP and +30% spell power."},
    "arterial lance": {"kind": "spell", "origin": "subguild", "style": "attack", "cost": 8, "low": 10, "high": 24,
                       "desc": "Piercing blood spike scaling with missing HP on caster or target."},
    "coagulate": {"kind": "spell", "origin": "subguild", "style": "buff", "cost": 7, "power": 1.0,
                  "desc": "Harden spilled blood into a temporary Crimson Carapace (+armor)."},
    "exsanguinate": {"kind": "spell", "origin": "subguild", "style": "attack", "cost": 10, "low": 18, "high": 34,
                     "desc": "Execute a low-HP or bleeding target and auto-harvest a superior blood vial."},
    "crimson distillation": {"kind": "skill", "origin": "subguild", "style": "craft", "cost": 0, "power": 1.4,
                             "desc": "Distill extracted blood vials into potent Sanguine Elixirs."},
    "shadow_eye": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                   "desc": "Rogue/Assassin keen sight that detects shifting secret entrances."},
    "weakspot_sense": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                       "desc": "Witch/Psychic infrared attunement revealing overheated monster weak spots."},
    "find weakness": {"kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
                      "desc": "High-level precision training revealing anatomical weak spots and unlocking called shots."},
}
for _wk, _wab in _WAVE_F_ABILITIES.items():
    ALL_ABILITIES.setdefault(_wk, _wab)


# Quick chant (Sebastian, 30 Dec 2026). Caster guilds teach it in their third
# tier, which opens at Guild Level 12 and therefore character level 12.
QUICK_CHANT = "quick chant"
QUICK_CHANT_TIER = 3
QUICK_CHANT_LEVEL = 12
QUICK_CHANT_MAX = 115
_QUICK_CHANT_CORE = (
    "Arcane Evoker", "Stormbinder", "Coven of Mind", "Cosmologist",
    "Ossuary", "Aegisweaver", "Dawnweaver", "Grovekeeper",
)


def _register_quick_chant():
    entry = {
        "kind": "skill", "origin": "main", "style": "passive", "cost": 0, "power": 1.0,
        "desc": "Shortens spell casting. Each chant has a chance equal to your quick chant mastery percentage to finish in one combat round instead of two. This skill can be trained to 115%; above 100%, each extra point gives a 1% chance to cast instantly.",
    }
    ABILITIES[QUICK_CHANT] = entry
    ALL_ABILITIES[QUICK_CHANT] = entry
    ABILITY_ORDER.append(QUICK_CHANT)
    ALL_ABILITY_ORDER.append(QUICK_CHANT)
    ABILITY_ALIASES.setdefault("quickchant", QUICK_CHANT)
    ABILITY_ALIASES.setdefault("quick_chant", QUICK_CHANT)
    teachers = []
    for name in GUILD_ORDER:
        data = GUILDS.get(name) or {}
        if name == "Adventurer":
            continue
        tree = data.get("tree") or []
        listed = set()
        for node in tree:
            listed.update(node.get("grants") or [])
        if not listed:
            listed.update(data.get("skills") or [])
        n_spells = sum(1 for k in listed if ALL_ABILITIES.get(k, {}).get("kind") == "spell")
        if name not in _QUICK_CHANT_CORE and n_spells * 2 <= len(listed):
            continue
        skills = list(data.get("skills") or [])
        if QUICK_CHANT not in skills:
            skills.append(QUICK_CHANT)
        data["skills"] = skills
        nodes = [node for node in tree if int(node.get("tier", 1)) == QUICK_CHANT_TIER]
        if not nodes and tree:
            nodes = [tree[0]]
        new_tree = []
        for node in tree:
            if any(node is n for n in nodes):
                node = dict(node)
                node["grants"] = list(node.get("grants") or []) + [QUICK_CHANT]
            new_tree.append(node)
        data["tree"] = new_tree
        teachers.append(name)
    return tuple(teachers)


QUICK_CHANT_GUILDS = _register_quick_chant()

try:
    import sys as _sys
    from world import guild_kit_expansion as _gke
    _gke.register_into(_sys.modules[__name__])
    # Druid deepening: IoM skill order for the Druid base and Thornblade.
    from world import druid_arts as _druid_arts
    _druid_arts.register_into(_sys.modules[__name__], _gke)
except Exception:
    pass

try:
    import sys as _sys2
    from world import heathen_witch_unraveler as _hwu
    _hwu.register_into(_sys2.modules[__name__])
except Exception:
    pass

try:
    import sys as _sys3
    from world import way_of_steel as _wos
    _wos.register_abilities(_sys3.modules[__name__])
except Exception:
    pass

try:
    import sys as _sys4
    from world import wayfarer as _wf_reg
    _wf_reg.register_abilities(_sys4.modules[__name__])
except Exception:
    pass

try:
    import sys as _sys5
    from world import traveler_guild as _tg_reg
    _tg_reg.register_abilities(_sys5.modules[__name__])
except Exception:
    pass

try:
    import sys as _sys6
    from world import blacksmith_guild as _bs_reg
    _bs_reg.register_abilities(_sys6.modules[__name__])
except Exception:
    pass

# Mage deepening (31 Dec 2026): Islands of Myth Evoker and Elemental abilities.
try:
    from world import mage_guild as _mage_guild
    _mage_guild.register()
except Exception:
    pass

try:
    from world import ashen_fist as _ashen_fist
    import sys as _sys2
    _ashen_fist.register_into(_sys2.modules[__name__])
except Exception:
    pass

try:
    from world import openings as _openings
    import sys as _openings_sys
    _openings.register_into(_openings_sys.modules[__name__])
except Exception:
    from evennia.utils import logger as _openings_logger
    _openings_logger.log_trace()
