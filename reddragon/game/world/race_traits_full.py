"""
Full Wildchild race traits for HOLM: every field of the 27 individual race pages.

Pure Python. No Evennia runtime import is needed, so this module can be unit
tested on its own and wired into commands later.

Sources (all local offline files, no connection to islandsofmyth.org):
- The 27 individual Wildchild race pages (the "race <name>" pages), kept as a
  local offline capture. Each page gives the stat tiers, skill and spell
  training caps, experience rate, average height, average mass, charisma
  wording, skill and spell learning speeds, and every special trait,
  resistance and vulnerability line.
- reference/silvanthalas/races/specials.txt and the local Daran Madrox guide
  for the racial specials (for example the Kobold flee with no penalty).
- world/races.py for the canonical race keys, and world/potions_and_scrolls.py
  for the training caps (Mind Flayer spell max 110 by Sebastian's design).

Units are metric: height in cm (feet and inches times 2.54, rounded to the
nearest cm) and mass in kg (pounds times 0.45359237, rounded to 0.1 kg).

Note on experience rates: the individual race pages are newer than the 2002
race table, and several rates differ by about 2 points (Kobold is 119 on its
page and 117 in the table). This module follows the individual pages, as
Sebastian pasted them.

The three quest-only super races (Celestial Mage, Ghyrdon, Gnoll) have no
published individual page, so their entries are HOLM estimates marked
estimated=True, using the height and mass already in
world/content_packs/races_enriched.py.
"""

import copy

try:
    from world import races as _races
except ImportError:  # pragma: no cover - direct import from the world folder
    import races as _races

try:
    from world import potions_and_scrolls as _potions
except ImportError:  # pragma: no cover
    import potions_and_scrolls as _potions


# ---------------------------------------------------------------------------
# Scales
# ---------------------------------------------------------------------------

LB_TO_KG = 0.45359237
INCH_TO_CM = 2.54

# Charisma wording on the race pages, mapped to the Wildchild charisma step
# (totally repulsive -3 up to fascinating +3) and to a HOLM modifier that Bard
# skills, shop prices and City Reputation can use directly.
CHARISMA_SCALE = {
    "totally repulsive": (-3, -20),
    "quite repulsive": (-2, -15),
    "rather unattractive": (-1, -10),
    "average": (0, 0),
    "rather attractive": (1, 5),
    "quite attractive": (2, 10),
    "fascinating": (3, 20),
}

# Learning speed wording to a multiplier relative to Human (1.0).
LEARN_SPEED_SCALE = {
    "MUCH slower than humans": 0.55,
    "much slower than humans": 0.70,
    "slower than humans": 0.85,
    "about as fast as humans": 1.00,
    "faster than humans": 1.15,
    "much faster than humans": 1.30,
    "MUCH faster than humans": 1.45,
}

# Damage reduction for resistances, and extra damage fraction for vulnerabilities.
RESISTANT = 0.20
EXTREMELY_RESISTANT = 0.40
IMMUNE = 1.00
VULNERABLE = 0.20
EXTREMELY_VULNERABLE = 0.35

# Lowest damage a non-immune hit can be reduced to.
MIN_DAMAGE_AFTER_RESIST = 1


# ---------------------------------------------------------------------------
# Page data, one entry per individual race page
# ---------------------------------------------------------------------------

_PAGE_DATA = {
    'cromagnon': dict(
        name='Cromagnon', description='Cromagnons are living relics from the early dawn of humanity. They are living ancestors of humans and are thought of as Humans by most. Actually, they are quite a bit different; Cromagnons lack the ability for magic completely, but they possess a better grasp of basic skills and are a bit stronger because of their tougher lifestyle.',
        stat_labels={'strength': 'Good', 'constitution': 'Good', 'hp_max': 'Average', 'hp_regen': 'Above Ave', 'dexterity': 'Above Ave', 'stamina': 'Above Ave', 'ep_max': 'Average', 'ep_regen': 'Above Ave', 'intelligence': 'Bad', 'wisdom': 'Bad', 'sp_max': 'Terrible', 'sp_regen': 'Terrible'},
        xp_rate_pct=106, height_cm=165, mass_kg=83.5, source_height='5 feet 5 inches', source_mass_lb=184,
        charisma_label='rather unattractive',
        skill_learn_label='much faster than humans', spell_learn_label='slower than humans',
        page_skill_max_pct=90, page_spell_max_pct=70,
        page_traits=(),
        resistances={'physical': 0.4},
        vulnerabilities={'magical': 0.2},
    ),
    'drow': dict(
        name='Drow', description='Drow are the Dark Elves of the Underworld - fearless killers who are known for both their spellcasting and fighting ability. Though more frail than humans, they are solid fighters with a great reputation of ruthlessness and precision. Those who cross a dark elf usually meet a swift demise. Drow are tallish elves with indigo skin and white hair, and usually have either red or golden eyes.',
        stat_labels={'strength': 'Average', 'constitution': 'Below Ave', 'hp_max': 'Average', 'hp_regen': 'Below Ave', 'dexterity': 'Good', 'stamina': 'Below Ave', 'ep_max': 'Below Ave', 'ep_regen': 'Average', 'intelligence': 'Above Ave', 'wisdom': 'Good', 'sp_max': 'Average', 'sp_regen': 'Very Good'},
        xp_rate_pct=84, height_cm=163, mass_kg=60.3, source_height='5 feet 4 inches', source_mass_lb=133,
        charisma_label='fascinating',
        skill_learn_label='slower than humans', spell_learn_label='about as fast as humans',
        page_skill_max_pct=95, page_spell_max_pct=100,
        page_traits=('darkvision', 'heal_only_in_dark'),
        resistances={'unholy': 0.2, 'magical': 0.2},
        vulnerabilities={'holy': 0.35},
    ),
    'dwarf': dict(
        name='Dwarf', description="Dwarves are small heavy-set humanoids who usually sport large beards. But never let a Dwarf's size fool you, they are known for their strength in character and in battle. They are excellent craftsmen and make the best of weaponsmiths due to their keen abilities in manual labor. Dwarves are not adepts of magic, even though they have some limited potential.",
        stat_labels={'strength': 'Good', 'constitution': 'Good', 'hp_max': 'Good', 'hp_regen': 'Average', 'dexterity': 'Above Ave', 'stamina': 'Above Ave', 'ep_max': 'Average', 'ep_regen': 'Above Ave', 'intelligence': 'Poor', 'wisdom': 'Above Ave', 'sp_max': 'Terrible', 'sp_regen': 'Poor'},
        xp_rate_pct=88, height_cm=122, mass_kg=79.8, source_height='4 feet', source_mass_lb=176,
        charisma_label='average',
        skill_learn_label='much faster than humans', spell_learn_label='much slower than humans',
        page_skill_max_pct=100, page_spell_max_pct=85,
        page_traits=('darkvision',),
        resistances={'poison': 0.4, 'physical': 0.2},
        vulnerabilities={},
    ),
    'elf': dict(
        name='Elf', description='Elves are slender and graceful humanoids, with fair faces and slightly pointed ears. Elves are a very ancient and highly advanced race with a long history steeped in mystery and magic. Elves are all long-lived, almost immortal, living through centuries and seeming ageless to humans.',
        stat_labels={'strength': 'Below Ave', 'constitution': 'Below Ave', 'hp_max': 'Average', 'hp_regen': 'Average', 'dexterity': 'Above Ave', 'stamina': 'Poor', 'ep_max': 'Poor', 'ep_regen': 'Above Ave', 'intelligence': 'Average', 'wisdom': 'Very Good', 'sp_max': 'Average', 'sp_regen': 'Very Good'},
        xp_rate_pct=95, height_cm=157, mass_kg=51.3, source_height='5 feet 2 inches', source_mass_lb=113,
        charisma_label='fascinating',
        skill_learn_label='much slower than humans', spell_learn_label='about as fast as humans',
        page_skill_max_pct=95, page_spell_max_pct=95,
        page_traits=('darkvision',),
        resistances={},
        vulnerabilities={},
    ),
    'ent': dict(
        name='Ent', description='From the Dawn of Time, they came, an ancient race. Moving among the forests and trees as kin, the Ents govern the growth of the Forests. Though they have had some relations with Elves, Ents are seldom seen adventuring, and are often only known as a legend by some Humans.',
        stat_labels={'strength': 'Above Ave', 'constitution': 'Good', 'hp_max': 'Above Ave', 'hp_regen': 'Below Ave', 'dexterity': 'Terrible', 'stamina': 'Bad', 'ep_max': 'Bad', 'ep_regen': 'Below Ave', 'intelligence': 'Average', 'wisdom': 'Excellent', 'sp_max': 'Good', 'sp_regen': 'Very Good'},
        xp_rate_pct=90, height_cm=234, mass_kg=171.0, source_height='7 feet 8 inches', source_mass_lb=377,
        charisma_label='quite attractive',
        skill_learn_label='much slower than humans', spell_learn_label='about as fast as humans',
        page_skill_max_pct=90, page_spell_max_pct=95,
        page_traits=('darkvision',),
        resistances={'physical': 0.4},
        vulnerabilities={'fire': 0.35},
    ),
    'faerie': dict(
        name='Faerie', description='Faeries are a race of tiny, mystical creatures. Although they are equipped with a set of insect-like wings, evolution has left them unable to fly. Although they are small and ineffective in physical combat, they are quick learners of spells, and have been known to make very able mages and clerics. Their size and agility also have lead some of them to become thieves.',
        stat_labels={'strength': 'Terrible', 'constitution': 'Poor', 'hp_max': 'Below Ave', 'hp_regen': 'Below Ave', 'dexterity': 'Very Good', 'stamina': 'Poor', 'ep_max': 'Below Ave', 'ep_regen': 'Poor', 'intelligence': 'Above Ave', 'wisdom': 'Very Good', 'sp_max': 'Very Good', 'sp_regen': 'Very Good'},
        xp_rate_pct=97, height_cm=71, mass_kg=7.3, source_height='2 feet 4 inches', source_mass_lb=16,
        charisma_label='quite attractive',
        skill_learn_label='slower than humans', spell_learn_label='much faster than humans',
        page_skill_max_pct=95, page_spell_max_pct=100,
        page_traits=('darkvision',),
        resistances={'psionic': 0.2, 'magical': 0.2},
        vulnerabilities={'physical': 0.2},
    ),
    'gargoyle': dict(
        name='Gargoyle', description='Gargoyles are magical creatures that were originally created by a very powerful cleric from stone statues. The first gargoyles were terrible winged stone monsters, designed to protect holy places from evil spirits. Still, during a huge magical battle, their inner being was altered and they became fully conscious creatures that have a very high affinity for magic. After centuries of magical modifications and enhancements, gargoyles are nowadays a very much changed race that is not warlike at all but rely entirely upon magic.',
        stat_labels={'strength': 'Below Ave', 'constitution': 'Good', 'hp_max': 'Below Ave', 'hp_regen': 'Poor', 'dexterity': 'Poor', 'stamina': 'Poor', 'ep_max': 'Poor', 'ep_regen': 'Poor', 'intelligence': 'Very Good', 'wisdom': 'Average', 'sp_max': 'Very Good', 'sp_regen': 'Excellent'},
        xp_rate_pct=90, height_cm=203, mass_kg=139.7, source_height='6 feet 8 inches', source_mass_lb=308,
        charisma_label='rather unattractive',
        skill_learn_label='about as fast as humans', spell_learn_label='much faster than humans',
        page_skill_max_pct=90, page_spell_max_pct=95,
        page_traits=('darkvision',),
        resistances={'physical': 0.2},
        vulnerabilities={},
    ),
    'giant': dict(
        name='Giant', description="Giants are huge humanoids. They are non-magical by nature but in a combat situation, their tremendous strength and ability to take damage creates chaos among their enemies. Giants are naturally gifted fighters, that make for great party leaders as 'tanks', even though they are not very bright. They are known to get inordinately excited at the prospect of the blood of Englishmun, and when they shout Fee, fie, fo, fum! , it reminds them of such blood, occasionally breaking them out of shock.",
        stat_labels={'strength': 'Excellent', 'constitution': 'Excellent', 'hp_max': 'Excellent', 'hp_regen': 'Good', 'dexterity': 'Average', 'stamina': 'Above Ave', 'ep_max': 'Above Ave', 'ep_regen': 'Good', 'intelligence': 'Bad', 'wisdom': 'Terrible', 'sp_max': 'Terrible', 'sp_regen': 'Terrible'},
        xp_rate_pct=85, height_cm=305, mass_kg=235.4, source_height='10 feet', source_mass_lb=519,
        charisma_label='rather unattractive',
        skill_learn_label='much slower than humans', spell_learn_label='MUCH slower than humans',
        page_skill_max_pct=95, page_spell_max_pct=20,
        page_traits=(),
        resistances={'physical': 0.4},
        vulnerabilities={},
    ),
    'gnome': dict(
        name='Gnome', description='Gnomes are small cousins of the Dwarves, and are often found to be helping someone in need.  They have rich brown skin, white hair, and china-blue eyes, both sexes have rounded ears and very large noses. The male gnomes prefer to keep their beards short and stylishly-trimmed. They are excellent tinkers, constantly inventing something to make life easier (or more chaotic if something goes wrong). Gnomes are a very wise race, well known for their magical abilities; they are sometimes able to freely use minor protective spells on themselves.',
        stat_labels={'strength': 'Poor', 'constitution': 'Below Ave', 'hp_max': 'Below Ave', 'hp_regen': 'Below Ave', 'dexterity': 'Below Ave', 'stamina': 'Poor', 'ep_max': 'Below Ave', 'ep_regen': 'Poor', 'intelligence': 'Above Ave', 'wisdom': 'Excellent', 'sp_max': 'Very Good', 'sp_regen': 'Very Good'},
        xp_rate_pct=106, height_cm=107, mass_kg=55.3, source_height='3 feet 6 inches', source_mass_lb=122,
        charisma_label='average',
        skill_learn_label='slower than humans', spell_learn_label='about as fast as humans',
        page_skill_max_pct=85, page_spell_max_pct=95,
        page_traits=('darkvision',),
        resistances={'magical': 0.2},
        vulnerabilities={},
    ),
    'goblin': dict(
        name='Goblin', description='Goblins are a race of mischevious little beings who love to wreak havoc upon others. They are not very intelligent, as the word is normally used, but they are clever little buggers nonetheless. They lack real strength, and therefore prefer to live in clans, though they often fight amongst themselves. Although they are rather weak, they are very nimble, and perform the most complicated skills with ease. Also, their aptitude for stealthy movement greatly aides them when they are carrying out their ornery plans.',
        stat_labels={'strength': 'Average', 'constitution': 'Below Ave', 'hp_max': 'Average', 'hp_regen': 'Average', 'dexterity': 'Very Good', 'stamina': 'Above Ave', 'ep_max': 'Above Ave', 'ep_regen': 'Good', 'intelligence': 'Poor', 'wisdom': 'Poor', 'sp_max': 'Bad', 'sp_regen': 'Bad'},
        xp_rate_pct=104, height_cm=142, mass_kg=72.6, source_height='4 feet 8 inches', source_mass_lb=160,
        charisma_label='rather unattractive',
        skill_learn_label='about as fast as humans', spell_learn_label='MUCH slower than humans',
        page_skill_max_pct=95, page_spell_max_pct=60,
        page_traits=('darkvision', 'eat_corpses'),
        resistances={},
        vulnerabilities={'magical': 0.2},
    ),
    'grorrark': dict(
        name='Grorrark', description='Grorrarks are the result of an ill-starred breeding between a human and a lion. Although they remain mostly beast, they have retained the ability to reason and learn as a human would. Still, they have kept the ferocity and fierceness of lions, and have an instinctive and natural grasp for learning skills, which allow them to be among the most feared and able fighters.  They are sometimes able to draw on their lion half, and roar , or roar LIV .',
        stat_labels={'strength': 'Good', 'constitution': 'Good', 'hp_max': 'Above Ave', 'hp_regen': 'Average', 'dexterity': 'Excellent', 'stamina': 'Above Ave', 'ep_max': 'Below Ave', 'ep_regen': 'Above Ave', 'intelligence': 'Poor', 'wisdom': 'Poor', 'sp_max': 'Bad', 'sp_regen': 'Bad'},
        xp_rate_pct=88, height_cm=203, mass_kg=121.1, source_height='6 feet 8 inches', source_mass_lb=267,
        charisma_label='average',
        skill_learn_label='faster than humans', spell_learn_label='MUCH slower than humans',
        page_skill_max_pct=100, page_spell_max_pct=80,
        page_traits=('darkvision', 'eat_corpses'),
        resistances={'cold': 0.2},
        vulnerabilities={'fire': 0.35},
    ),
    'halfelf': dict(
        name='Halfelf', description="Halfelves are the offspring of humans and elves. They get a mixed characteristics from their parents races, keeping humans' all around abilities but still keeping some of the elven wisdom and grace.",
        stat_labels={'strength': 'Good', 'constitution': 'Above Ave', 'hp_max': 'Average', 'hp_regen': 'Average', 'dexterity': 'Good', 'stamina': 'Below Ave', 'ep_max': 'Poor', 'ep_regen': 'Above Ave', 'intelligence': 'Average', 'wisdom': 'Above Ave', 'sp_max': 'Below Ave', 'sp_regen': 'Average'},
        xp_rate_pct=90, height_cm=173, mass_kg=64.0, source_height='5 feet 8 inches', source_mass_lb=141,
        charisma_label='quite attractive',
        skill_learn_label='slower than humans', spell_learn_label='faster than humans',
        page_skill_max_pct=95, page_spell_max_pct=95,
        page_traits=('darkvision',),
        resistances={},
        vulnerabilities={},
    ),
    'hobbit': dict(
        name='Hobbit', description='Hobbits are very small humanoids, shorter than dwarves. They are about the size of a ten-years old human child, though they tend to be much heavier than a child. They are cheerful fellows that enjoy eating and singing. Their politeness and peaceful attitude conceal the fierce courage of this race that can do amazing things when needed. They are well known for their agility and nimbleness.',
        stat_labels={'strength': 'Below Ave', 'constitution': 'Above Ave', 'hp_max': 'Average', 'hp_regen': 'Below Ave', 'dexterity': 'Excellent', 'stamina': 'Above Ave', 'ep_max': 'Above Ave', 'ep_regen': 'Good', 'intelligence': 'Below Ave', 'wisdom': 'Poor', 'sp_max': 'Bad', 'sp_regen': 'Bad'},
        xp_rate_pct=99, height_cm=97, mass_kg=36.7, source_height='3 feet 2 inches', source_mass_lb=81,
        charisma_label='average',
        skill_learn_label='faster than humans', spell_learn_label='much slower than humans',
        page_skill_max_pct=100, page_spell_max_pct=75,
        page_traits=(),
        resistances={'poison': 0.2, 'magical': 0.2},
        vulnerabilities={},
    ),
    'human': dict(
        name='Human', description='The humans of Islands of Myth are the most common race, and also the more adaptable one. Though less gifted than other races in a specific guild, they are good learners, able to master skills and spells equally. They can be both fierce fighters and learned spellcasters.',
        stat_labels={'strength': 'Average', 'constitution': 'Average', 'hp_max': 'Average', 'hp_regen': 'Average', 'dexterity': 'Average', 'stamina': 'Average', 'ep_max': 'Average', 'ep_regen': 'Average', 'intelligence': 'Average', 'wisdom': 'Average', 'sp_max': 'Average', 'sp_regen': 'Average'},
        xp_rate_pct=100, height_cm=173, mass_kg=79.8, source_height='5 feet 8 inches', source_mass_lb=176,
        charisma_label='average',
        skill_learn_label='about as fast as humans', spell_learn_label='about as fast as humans',
        page_skill_max_pct=95, page_spell_max_pct=95,
        page_traits=(),
        resistances={},
        vulnerabilities={},
    ),
    'kobold': dict(
        name='Kobold', description='Kobold are small, dog-like humanoids, with very few redeeming qualities. They usually live in large tribes for a lone kobold cannot expect to survive long. Numbers make their strength, since a crowd of kobold can overrun large foes. Kobolds generally live short and violent lives. Most other races shun the kobold. They are such cowardly, craven creatures, used to running away, that they can often flee combat with no ill effects.',
        stat_labels={'strength': 'Below Ave', 'constitution': 'Below Ave', 'hp_max': 'Below Ave', 'hp_regen': 'Above Ave', 'dexterity': 'Good', 'stamina': 'Above Ave', 'ep_max': 'Average', 'ep_regen': 'Above Ave', 'intelligence': 'Poor', 'wisdom': 'Poor', 'sp_max': 'Bad', 'sp_regen': 'Bad'},
        xp_rate_pct=119, height_cm=117, mass_kg=38.6, source_height='3 feet 10 inches', source_mass_lb=85,
        charisma_label='quite repulsive',
        skill_learn_label='about as fast as humans', spell_learn_label='slower than humans',
        page_skill_max_pct=90, page_spell_max_pct=75,
        page_traits=('darkvision', 'eat_corpses'),
        resistances={},
        vulnerabilities={'asphyxiation': 0.2, 'fire': 0.2, 'cold': 0.2, 'psionic': 0.2, 'magical': 0.2, 'physical': 0.2},
    ),
    'leprechaun': dict(
        name='Leprechaun', description='Leprechauns are very small beings that are distantly related to hobbits, though both races have gone separate ways a long time ago. Leprechauns are usually playful and cheerful, being sometimes mischievous. They are nimble and have a quick mind, which gives them natural abilities at magic, even though they are a bit erratic and sometimes lack proper concentration for rituals and enchantments.',
        stat_labels={'strength': 'Terrible', 'constitution': 'Poor', 'hp_max': 'Poor', 'hp_regen': 'Poor', 'dexterity': 'Above Ave', 'stamina': 'Poor', 'ep_max': 'Poor', 'ep_regen': 'Poor', 'intelligence': 'Above Ave', 'wisdom': 'Good', 'sp_max': 'Good', 'sp_regen': 'Good'},
        xp_rate_pct=118, height_cm=86, mass_kg=33.1, source_height='2 feet 10 inches', source_mass_lb=73,
        charisma_label='quite attractive',
        skill_learn_label='slower than humans', spell_learn_label='much faster than humans',
        page_skill_max_pct=80, page_spell_max_pct=90,
        page_traits=(),
        resistances={'magical': 0.4},
        vulnerabilities={},
    ),
    'lizardman': dict(
        name='Lizardman', description='Lizardmen are savage, semi-aquatic, reptilian humanoids that live through scavenging, raiding, and in less hostile areas, by fishing and gathering. Adult lizardmen stand 6-7 feet tall, weighing 200 to 250 pounds. Skin tones range from dark green to grey and brown. They are scaled and have a flecked appearance. Their tails are 3-4 feet long and although not prehensile are quite expressive. Males are nearly impossible to distinguish from females without either asking or close inspection. About one tribe in ten has evolved to a higher state and it is these lizardmen that are sometimes seen adventuring.',
        stat_labels={'strength': 'Above Ave', 'constitution': 'Above Ave', 'hp_max': 'Above Ave', 'hp_regen': 'Below Ave', 'dexterity': 'Good', 'stamina': 'Average', 'ep_max': 'Average', 'ep_regen': 'Above Ave', 'intelligence': 'Poor', 'wisdom': 'Above Ave', 'sp_max': 'Bad', 'sp_regen': 'Average'},
        xp_rate_pct=87, height_cm=193, mass_kg=115.2, source_height='6 feet 4 inches', source_mass_lb=254,
        charisma_label='quite attractive',
        skill_learn_label='slower than humans', spell_learn_label='much slower than humans',
        page_skill_max_pct=95, page_spell_max_pct=90,
        page_traits=('eat_corpses',),
        resistances={},
        vulnerabilities={},
    ),
    'mindflayer': dict(
        name='Mindflayer', description="Mindflayers come from the Dark of the Underworld, far from the light of the sun. Their tentacled heads contain evil genius unmatched in any other of the world's races. Said to feed on the brains of the fallen, mindflayers are also reputed to gain psionic power by feeding thus. Mindflayers are highly magical, and can cast magics unknown to any other mortal. They are of average height, but have purplish skin and over-large eyes. Where most races have their mouths, mindflayers have a nest of foot-long tentacles, which they use to eat. Their voices are guttural, and they have a hard time pronouncing certain words.",
        stat_labels={'strength': 'Poor', 'constitution': 'Poor', 'hp_max': 'Poor', 'hp_regen': 'Poor', 'dexterity': 'Below Ave', 'stamina': 'Poor', 'ep_max': 'Bad', 'ep_regen': 'Poor', 'intelligence': 'Excellent', 'wisdom': 'Excellent', 'sp_max': 'Excellent', 'sp_regen': 'Excellent'},
        xp_rate_pct=89, height_cm=163, mass_kg=45.4, source_height='5 feet 4 inches', source_mass_lb=100,
        charisma_label='totally repulsive',
        skill_learn_label='MUCH slower than humans', spell_learn_label='much faster than humans',
        page_skill_max_pct=90, page_spell_max_pct=100,
        page_traits=('darkvision', 'eat_corpses'),
        resistances={'psionic': 0.4},
        vulnerabilities={'fire': 0.2, 'physical': 0.2},
    ),
    'minotaur': dict(
        name='Minotaur', description="Minotaurs are very large hairy humanoids, with the head and hind-quarters of a bull and torso and arms similar to those of a human. Horns, hooves and hands together create an effective offense in most situations; combined with the Minotaur's naturally thick skin, they create fearsome combatant. Strong and robust, large and powerful, the Minotaur main weakness is their stupidity. They are as well known for their simple-mindedness as they are for their combat abilities.",
        stat_labels={'strength': 'Excellent', 'constitution': 'Excellent', 'hp_max': 'Very Good', 'hp_regen': 'Above Ave', 'dexterity': 'Good', 'stamina': 'Above Ave', 'ep_max': 'Average', 'ep_regen': 'Above Ave', 'intelligence': 'Bad', 'wisdom': 'Bad', 'sp_max': 'Terrible', 'sp_regen': 'Terrible'},
        xp_rate_pct=92, height_cm=211, mass_kg=125.2, source_height='6 feet 11 inches', source_mass_lb=276,
        charisma_label='rather unattractive',
        skill_learn_label='about as fast as humans', spell_learn_label='MUCH slower than humans',
        page_skill_max_pct=100, page_spell_max_pct=50,
        page_traits=(),
        resistances={'physical': 0.2},
        vulnerabilities={'psionic': 0.35},
    ),
    'ogier': dict(
        name='Ogier', description='Widely known as expert stonemasons, the Ogier were first seen in Islands of Myth during the construction of the city, and the mysterious tunnels beneath it. Their excellent eye for detail, speed of work and ability to work long hours throughout the year led them to be much sought after. Known as a pacific people who long for the old ways of tending living and growing thing, the Ogier were not always this way. They were quick to act and quick on their feet and considered some of the fiercest warriors. Unfortunately, in the ages since the Ogier left their homes, the Stedding, to come to Islands of Myth, they have become withdrawn and lost much of their mental capacity, now reputably slow to recover magical energies and slow learners of spells and skills. Ogier resemble humans in general build, with long tufted ears and broad, vaguely snoutlike noses. However they are much larger and much longer lived, and can be most often seen adventuring as woodsmen, rogues and fighters.',
        stat_labels={'strength': 'Good', 'constitution': 'Very Good', 'hp_max': 'Good', 'hp_regen': 'Average', 'dexterity': 'Excellent', 'stamina': 'Above Ave', 'ep_max': 'Above Ave', 'ep_regen': 'Above Ave', 'intelligence': 'Bad', 'wisdom': 'Poor', 'sp_max': 'Bad', 'sp_regen': 'Bad'},
        xp_rate_pct=87, height_cm=305, mass_kg=221.8, source_height='10 feet', source_mass_lb=489,
        charisma_label='average',
        skill_learn_label='much slower than humans', spell_learn_label='MUCH slower than humans',
        page_skill_max_pct=95, page_spell_max_pct=60,
        page_traits=('darkvision',),
        resistances={},
        vulnerabilities={},
    ),
    'phoenix': dict(
        name='Phoenix', description='The phoenix is a legendary bird of fire, with the ability to return from beyond the grave. They are fierce in combat, but would rather use their great intellect as their weapon. The phoenix are renowned for their abandon in battle. They have been known to charge into combat against great odds, and with little hope for survival. When their great intelligence and fighting spirit are coupled with their magical nature, it is easy to see why the phoenix is one of the most feared races on Islands of Myth.',
        stat_labels={'strength': 'Below Ave', 'constitution': 'Below Ave', 'hp_max': 'Below Ave', 'hp_regen': 'Below Ave', 'dexterity': 'Average', 'stamina': 'Below Ave', 'ep_max': 'Poor', 'ep_regen': 'Poor', 'intelligence': 'Good', 'wisdom': 'Above Ave', 'sp_max': 'Good', 'sp_regen': 'Very Good'},
        xp_rate_pct=102, height_cm=152, mass_kg=49.4, source_height='5 feet', source_mass_lb=109,
        charisma_label='quite attractive',
        skill_learn_label='much slower than humans', spell_learn_label='faster than humans',
        page_skill_max_pct=90, page_spell_max_pct=95,
        page_traits=('darkvision', 'flight'),
        resistances={'fire': 0.4},
        vulnerabilities={'cold': 0.35},
    ),
    'snakeman': dict(
        name='Snakeman', description='Snakemen are a race of humanoid shaped reptiles. They have most of the features of the snake, with their scaly hide and their cold blood. Snakemen were created a long time ago by magic by a powerful mage that intended to use them as his servants. The experiment was a bit too successful and they proved themselves more intelligent than their creator and eliminated him. Since then, snakemen have always produced some of the best mages of the Islands of Myth world.',
        stat_labels={'strength': 'Poor', 'constitution': 'Poor', 'hp_max': 'Poor', 'hp_regen': 'Below Ave', 'dexterity': 'Below Ave', 'stamina': 'Poor', 'ep_max': 'Poor', 'ep_regen': 'Below Ave', 'intelligence': 'Excellent', 'wisdom': 'Average', 'sp_max': 'Very Good', 'sp_regen': 'Excellent'},
        xp_rate_pct=98, height_cm=132, mass_kg=49.4, source_height='4 feet 4 inches', source_mass_lb=109,
        charisma_label='quite repulsive',
        skill_learn_label='much slower than humans', spell_learn_label='much faster than humans',
        page_skill_max_pct=95, page_spell_max_pct=100,
        page_traits=('darkvision',),
        resistances={'poison': 0.2},
        vulnerabilities={'physical': 0.2},
    ),
    'thrikhren': dict(
        name='Thrikhren', description="Thrikhren are an ancient race of Mantis warriors and are very intelligent insectoids. Thrikhrens are some of the most proficient mages in the world. Their main area of expertise is in the mind; but this doesn't mean their bodies are lacking. They have strong shells and sharp claws that confer to them natural abilites welcome to any spellcaster.",
        stat_labels={'strength': 'Below Ave', 'constitution': 'Average', 'hp_max': 'Average', 'hp_regen': 'Poor', 'dexterity': 'Above Ave', 'stamina': 'Poor', 'ep_max': 'Poor', 'ep_regen': 'Poor', 'intelligence': 'Excellent', 'wisdom': 'Above Ave', 'sp_max': 'Above Ave', 'sp_regen': 'Very Good'},
        xp_rate_pct=87, height_cm=140, mass_kg=51.7, source_height='4 feet 7 inches', source_mass_lb=114,
        charisma_label='average',
        skill_learn_label='slower than humans', spell_learn_label='about as fast as humans',
        page_skill_max_pct=95, page_spell_max_pct=95,
        page_traits=('darkvision', 'eat_corpses'),
        resistances={'poison': 0.2, 'acid': 0.2, 'physical': 0.2},
        vulnerabilities={},
    ),
    'troll': dict(
        name='Troll', description='Trolls are tall and huge humanoids, covered with rubbery green skin. they have wiry, blackhair, and dull, black eyes. Trolls skin is thick enough to deflect some attacks, and their regenerative powers are better than any other race. Trolls, however, are very stupid creatures, with little gift for magic, and who learn very slowly.',
        stat_labels={'strength': 'Excellent', 'constitution': 'Excellent', 'hp_max': 'Very Good', 'hp_regen': 'Excellent', 'dexterity': 'Average', 'stamina': 'Above Ave', 'ep_max': 'Above Ave', 'ep_regen': 'Good', 'intelligence': 'Terrible', 'wisdom': 'Terrible', 'sp_max': 'Terrible', 'sp_regen': 'Terrible'},
        xp_rate_pct=89, height_cm=259, mass_kg=200.9, source_height='8 feet 6 inches', source_mass_lb=443,
        charisma_label='quite repulsive',
        skill_learn_label='much slower than humans', spell_learn_label='MUCH slower than humans',
        page_skill_max_pct=90, page_spell_max_pct=10,
        page_traits=('darkvision', 'eat_corpses'),
        resistances={'physical': 0.2},
        vulnerabilities={},
    ),
    'vampire': dict(
        name='Vampire', description='Vampires are wrapped in mystery. Very little is known about this race. The only thing known for sure is that they have a definite aversion to light of any type. Another tell tale sign is that of the pointed ears and pale skin. Vampires almost always have a deathly white pallor to their skin.',
        stat_labels={'strength': 'Average', 'constitution': 'Good', 'hp_max': 'Average', 'hp_regen': 'Below Ave', 'dexterity': 'Average', 'stamina': 'Below Ave', 'ep_max': 'Bad', 'ep_regen': 'Poor', 'intelligence': 'Excellent', 'wisdom': 'Good', 'sp_max': 'Good', 'sp_regen': 'Very Good'},
        xp_rate_pct=82, height_cm=191, mass_kg=78.5, source_height='6 feet 3 inches', source_mass_lb=173,
        charisma_label='rather unattractive',
        skill_learn_label='slower than humans', spell_learn_label='about as fast as humans',
        page_skill_max_pct=95, page_spell_max_pct=100,
        page_traits=('darkvision', 'heal_only_in_dark'),
        resistances={'unholy': 0.2, 'magical': 0.2},
        vulnerabilities={'holy': 0.35},
    ),
    'vinnipier': dict(
        name='Vinnipier', description='Vinnipier are a genetic mistake in an elf offbreed. They have small pointy ears like elves do, but are physically stronger being a race much more warlike than elves. They have small oval shaped blue eyes and an awkward slanted head. They stagger constantly, possibly due to the genetic mistake. This makes them appear to be intoxicated almost constantly.',
        stat_labels={'strength': 'Good', 'constitution': 'Above Ave', 'hp_max': 'Average', 'hp_regen': 'Above Ave', 'dexterity': 'Very Good', 'stamina': 'Below Ave', 'ep_max': 'Average', 'ep_regen': 'Above Ave', 'intelligence': 'Below Ave', 'wisdom': 'Below Ave', 'sp_max': 'Bad', 'sp_regen': 'Poor'},
        xp_rate_pct=94, height_cm=157, mass_kg=58.5, source_height='5 feet 2 inches', source_mass_lb=129,
        charisma_label='fascinating',
        skill_learn_label='about as fast as humans', spell_learn_label='about as fast as humans',
        page_skill_max_pct=100, page_spell_max_pct=80,
        page_traits=(),
        resistances={'magical': 0.4},
        vulnerabilities={},
    ),
    'xorn': dict(
        name='Xorn', description='Xorns are wide hulking beasts with thick green scale hide. It is not  very clear where this hardly thinking race came from, but they imposed their presence and power on most battlefields. They are fearsome warriors, that possess incredible strength and impressive dexterity considering their size.  Having a natural affinity for stone, they are known to be able to dig through solid rock to places ( dig to <loc> ).',
        stat_labels={'strength': 'Excellent', 'constitution': 'Good', 'hp_max': 'Good', 'hp_regen': 'Above Ave', 'dexterity': 'Above Ave', 'stamina': 'Good', 'ep_max': 'Above Ave', 'ep_regen': 'Good', 'intelligence': 'Terrible', 'wisdom': 'Terrible', 'sp_max': 'Terrible', 'sp_regen': 'Terrible'},
        xp_rate_pct=94, height_cm=254, mass_kg=196.9, source_height='8 feet 4 inches', source_mass_lb=434,
        charisma_label='quite repulsive',
        skill_learn_label='slower than humans', spell_learn_label='MUCH slower than humans',
        page_skill_max_pct=90, page_spell_max_pct=25,
        page_traits=('darkvision',),
        resistances={'cold': 0.2, 'physical': 0.2, 'fire': 0.2},
        vulnerabilities={},
    ),
}

# Traits drawn from the page description text, the racial specials list and the
# local Daran Madrox guide, beyond the plain "They can ..." lines.
_EXTRA_TRAITS = {
    "cromagnon": ("stun_senseless",),
    "drow": ("instant_cast",),
    "dwarf": ("find_gold_or_gems", "master_smith"),
    "elf": ("instant_cast", "long_lived"),
    "ent": ("photosynthesis", "tree_kin"),
    "faerie": ("wings_cannot_fly", "party_heal"),
    "gargoyle": ("stone_skin", "hideous_stun"),
    "giant": ("break_stun",),
    "gnome": ("minor_protection", "tinkerer"),
    "goblin": ("swarm_strip",),
    "grorrark": ("roar",),
    "halfelf": ("instant_cast", "double_xp"),
    "hobbit": ("well_fed_dex",),
    "human": ("double_xp",),
    "kobold": ("cowardly_flee",),
    "leprechaun": ("dodge_teleport",),
    "lizardman": ("aquatic", "water_regen"),
    "mindflayer": ("mind_torture", "brain_eater"),
    "minotaur": ("thick_skin", "gore_charge"),
    "ogier": ("repair_gear", "stonemason"),
    "phoenix": ("fire_rebirth", "flame_burst"),
    "snakeman": ("cold_blooded", "sunrise_regen"),
    "thrikhren": ("natural_shell", "corpse_brain_con"),
    "troll": ("thick_skin", "extra_regen"),
    "vampire": ("sunlight_vulnerability", "blood_drinker"),
    "vinnipier": ("charm_coins",),
    "xorn": ("stone_affinity", "dig_through_stone"),
}

# Quest-only super races: no individual Wildchild page exists, HOLM estimates.
_QUEST_FALLBACK = {
    "celestial mage": dict(
        name="Celestial Mage",
        description="A rare ascended being of starlight, walking the line between Archangel and Archdemon. Brilliant at every kind of magic.",
        stat_labels={},
        xp_rate_pct=100, height_cm=190, mass_kg=68.0, source_height=None, source_mass_lb=None,
        charisma_label="fascinating",
        skill_learn_label="about as fast as humans", spell_learn_label="about as fast as humans",
        page_skill_max_pct=90, page_spell_max_pct=105,
        page_traits=(),
        resistances={},
        vulnerabilities={},
        extra_traits=("stun_or_spell_drain", "starlight"),
    ),
    "ghyrdon": dict(
        name="Ghyrdon",
        description="A rare living tree-kin of the deep groves. Hardy and wise, at peace with animals.",
        stat_labels={},
        xp_rate_pct=88, height_cm=300, mass_kg=480.0, source_height=None, source_mass_lb=None,
        charisma_label="rather attractive",
        skill_learn_label="about as fast as humans", spell_learn_label="about as fast as humans",
        page_skill_max_pct=95, page_spell_max_pct=90,
        page_traits=("darkvision",),
        resistances={},
        vulnerabilities={"fire": VULNERABLE},
        extra_traits=("tree_kin", "calm_animals"),
    ),
    "gnoll": dict(
        name="Gnoll",
        description="A rare hyena-like pack hunter of the Dark Caverns. Strong, quick and tough, with a scavenger's instincts.",
        stat_labels={},
        xp_rate_pct=92, height_cm=200, mass_kg=115.0, source_height=None, source_mass_lb=None,
        charisma_label="quite repulsive",
        skill_learn_label="about as fast as humans", spell_learn_label="about as fast as humans",
        page_skill_max_pct=100, page_spell_max_pct=75,
        page_traits=("darkvision", "eat_corpses"),
        resistances={},
        vulnerabilities={},
        extra_traits=("pack_hunter", "scent_tracking"),
    ),
}

STARTER_RACE_KEYS = tuple(_PAGE_DATA.keys())
QUEST_RACE_KEYS = tuple(_QUEST_FALLBACK.keys())


def _build():
    out = {}
    for key, page in list(_PAGE_DATA.items()) + list(_QUEST_FALLBACK.items()):
        estimated = key in _QUEST_FALLBACK
        step, mod = CHARISMA_SCALE[page["charisma_label"]]
        caps = _potions.RACIAL_TRAINING_CAPS.get(key, {})
        traits = list(page["page_traits"])
        for t in page.get("extra_traits", _EXTRA_TRAITS.get(key, ())):
            if t not in traits:
                traits.append(t)
        spell_max = int(caps.get("spell_max_pct", page["page_spell_max_pct"]))
        out[key] = {
            "key": key,
            "name": page["name"],
            "quest_only": estimated,
            "estimated": estimated,
            "description": page["description"],
            "stat_labels": dict(page["stat_labels"]),
            "xp_rate_pct": int(page["xp_rate_pct"]),
            "height_cm": int(page["height_cm"]),
            "mass_kg": float(page["mass_kg"]),
            "source_height": page["source_height"],
            "source_mass_lb": page["source_mass_lb"],
            "charisma_label": page["charisma_label"],
            "charisma_step": step,
            "charisma_mod": mod,
            "skill_learn_label": page["skill_learn_label"],
            "spell_learn_label": page["spell_learn_label"],
            "skill_learn_speed": LEARN_SPEED_SCALE[page["skill_learn_label"]],
            "spell_learn_speed": LEARN_SPEED_SCALE[page["spell_learn_label"]],
            "skill_max_pct": int(caps.get("skill_max_pct", page["page_skill_max_pct"])),
            "spell_max_pct": spell_max,
            "page_skill_max_pct": int(page["page_skill_max_pct"]),
            "page_spell_max_pct": int(page["page_spell_max_pct"]),
            "special_traits": tuple(traits),
            "resistances": dict(page["resistances"]),
            "vulnerabilities": dict(page["vulnerabilities"]),
        }
    return out


FULL_RACE_TRAITS = _build()

_EXTRA_ALIASES = {
    "dark elf": "drow",
    "darkelf": "drow",
    "halfling": "hobbit",
    "mind flayer": "mindflayer",
    "mind-flayer": "mindflayer",
    "mindflayer": "mindflayer",
    "illithid": "mindflayer",
    "half elf": "halfelf",
    "half-elf": "halfelf",
    "snake man": "snakeman",
    "lizard man": "lizardman",
    "cro magnon": "cromagnon",
    "cro-magnon": "cromagnon",
    "high elf": "elf",
}


def normalize_race_key(race_key):
    """Return the canonical world.races key for a race name, or None."""
    t = " ".join(str(race_key or "").strip().lower().replace("_", " ").split())
    if not t:
        return None
    if t in _EXTRA_ALIASES:
        return _EXTRA_ALIASES[t]
    if t in FULL_RACE_TRAITS:
        return t
    compact = t.replace(" ", "").replace("-", "")
    if compact in _EXTRA_ALIASES:
        return _EXTRA_ALIASES[compact]
    for key in FULL_RACE_TRAITS:
        if key.replace(" ", "") == compact:
            return key
    found = _races.find_race(t)
    if found:
        key = found["name"].lower()
        if key in FULL_RACE_TRAITS:
            return key
    hits = [k for k in FULL_RACE_TRAITS if k.startswith(t)]
    if len(hits) == 1:
        return hits[0]
    return None


def _profile(race_key):
    key = normalize_race_key(race_key)
    if key is None:
        raise KeyError("Unknown race: %r" % (race_key,))
    return FULL_RACE_TRAITS[key]


def get_race_full_profile(race_key):
    """Return a copy of the full trait profile for a race (aliases accepted)."""
    return copy.deepcopy(_profile(race_key))


def _damage_key(damage_type):
    t = " ".join(str(damage_type or "").strip().lower().replace("_", " ").replace("-", " ").split())
    aliases = {
        "magic": "magical",
        "psi": "psionic",
        "asphyxia": "asphyxiation",
        "suffocation": "asphyxiation",
        "physical damage": "physical",
    }
    return aliases.get(t, t)


def racial_damage_multiplier(race_key, damage_type):
    """Combined multiplier: (1 - resistance) times (1 + vulnerability)."""
    p = _profile(race_key)
    dt = _damage_key(damage_type)
    mult = 1.0
    if dt in p["resistances"]:
        mult *= max(0.0, 1.0 - float(p["resistances"][dt]))
    if dt in p["vulnerabilities"]:
        mult *= 1.0 + float(p["vulnerabilities"][dt])
    return mult


def apply_racial_damage_modifiers(race_key, damage_type, raw_damage):
    """Apply racial resistance or vulnerability to raw damage. Returns an int."""
    raw = float(raw_damage)
    if raw <= 0:
        return 0
    p = _profile(race_key)
    dt = _damage_key(damage_type)
    mult = racial_damage_multiplier(race_key, dt)
    if dt in p["resistances"] and float(p["resistances"][dt]) >= IMMUNE:
        return 0
    result = int(raw * mult + 0.5)
    return max(MIN_DAMAGE_AFTER_RESIST, result)


def apply_racial_xp_rate(race_key, raw_xp):
    """Scale raw experience by the race experience rate (Human 100)."""
    p = _profile(race_key)
    raw = float(raw_xp)
    if raw <= 0:
        return 0
    return int(raw * p["xp_rate_pct"] / 100.0 + 0.5)


def get_racial_charisma_mod(race_key):
    """Charisma modifier for Bard skills, shop prices and City Reputation."""
    return int(_profile(race_key)["charisma_mod"])


def has_racial_trait(race_key, trait_tag):
    """True if the race has the canonical trait tag (for example 'darkvision')."""
    p = _profile(race_key)
    tag = "_".join(str(trait_tag or "").strip().lower().replace("-", " ").split())
    return tag in p["special_traits"]


def get_racial_learn_speeds(race_key):
    """Return (skill_learn_speed, spell_learn_speed) multipliers."""
    p = _profile(race_key)
    return p["skill_learn_speed"], p["spell_learn_speed"]


def format_race_traits_lines(race_key):
    """Short plain lines describing a race profile, handy for 'race <name>'."""
    p = _profile(race_key)
    lines = [
        "%s: experience rate %d%%, about %d cm tall and %.1f kg." % (
            p["name"], p["xp_rate_pct"], p["height_cm"], p["mass_kg"]),
        "Charisma: %s (%+d)." % (p["charisma_label"], p["charisma_mod"]),
        "Learns skills %s, spells %s." % (p["skill_learn_label"], p["spell_learn_label"]),
        "Trains skills up to %d%%, studies spells up to %d%%." % (p["skill_max_pct"], p["spell_max_pct"]),
    ]
    if p["special_traits"]:
        lines.append("Traits: %s." % ", ".join(t.replace("_", " ") for t in p["special_traits"]))
    if p["resistances"]:
        lines.append("Resistant to: %s." % ", ".join(
            "%s (%d%%)" % (k, int(round(v * 100))) for k, v in sorted(p["resistances"].items())))
    if p["vulnerabilities"]:
        lines.append("Vulnerable to: %s." % ", ".join(
            "%s (+%d%%)" % (k, int(round(v * 100))) for k, v in sorted(p["vulnerabilities"].items())))
    return lines
