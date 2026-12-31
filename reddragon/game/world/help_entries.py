"""
File-based help entries. These complements command-based help and help entries
added in the database using the `sethelp` command in-game.

Control where Evennia reads these entries with `settings.FILE_HELP_ENTRY_MODULES`,
which is a list of python-paths to modules to read.

A module like this should hold a global `HELP_ENTRY_DICTS` list, containing
dicts that each represent a help entry. If no `HELP_ENTRY_DICTS` variable is
given, all top-level variables that are dicts in the module are read as help
entries.

Each dict is on the form
::

    {'key': <str>,
     'text': <str>}``     # the actual help text. Can contain # subtopic sections
     'category': <str>,   # optional, otherwise settings.DEFAULT_HELP_CATEGORY
     'aliases': <list>,   # optional
     'locks': <str>       # optional, 'view' controls seeing in help index, 'read'
                          #           if the entry can be read. If 'view' is unset,
                          #           'read' is used for the index. If unset, everyone
                          #           can read/view the entry.

"""

HELP_ENTRY_DICTS = [
    {
        "key": "casting time",
        "aliases": ["cast time", "chanting", "chant"],
        "category": "Magic",
        "text": (
            "Casting a spell takes two combat rounds of three seconds each, both in and out of combat. This includes healing spells, wards, buffs, clouds and attacks. Only spells marked instant, or spells released by instant quick chant mastery above 100%, are cast immediately. "
            "You begin chanting when you cast, and the spell resolves at the end of the second round. You cannot start another spell while chanting. "
            "Being knocked out, fleeing, moving to another room, or having your target die or leave cancels the spell. Spell points are spent only when the spell resolves, so a cancelled spell costs nothing. "
            "The quick chant skill can shorten your chants. See also: help quick chant."
        ),
    },
    {
        "key": "quick chant",
        "aliases": ["quickchant", "quick_chant"],
        "category": "Magic",
        "text": (
            "Quick chant is a passive skill taught by Arcane Evoker, Stormbinder, Coven of Mind, Cosmologist, Ossuary, Aegisweaver, Dawnweaver, Grovekeeper, Inquisitor of Dusk and the Navigators' Guild. "
            "It opens in the third tier, at Guild Level 12, which requires character level 12. "
            "Each cast has a chance equal to your quick chant mastery of finishing in one round instead of two: 0% mastery gives 0%, 50% gives 50%, and 100% gives 100%. You can train quick chant up to 115%. Above 100%, each extra point gives a 1% chance to cast instantly with no chant: at 115%, 15% of casts are instant and the other 85% take one round. "
            "Completed spells practise the skill if your first guild teaches it, up to 50% mastery. Train it with your guild master to raise it further, up to 115%. See also: help casting time."
        ),
    },
    {
        "key": "evennia",
        "aliases": ["ev"],
        "category": "General",
        "locks": "read:perm(Developer)",
        "text": """
            Evennia is a MU-game server and framework written in Python. You can read more
            on https://www.evennia.com.

            # subtopics

            ## Installation

            You'll find installation instructions on https://www.evennia.com.

            ## Community

            There are many ways to get help and communicate with other devs!

            ### Discussions

            The Discussions forum is found at https://github.com/evennia/evennia/discussions.

            ### Discord

            There is also a discord channel for chatting - connect using the
            following link: https://discord.gg/AJJpcRUhtF

        """,
    },
]

from world.island_shops import help_dict as _island_shop_help

HELP_ENTRY_DICTS.append(_island_shop_help())

from world.benefit_asides import help_dict as _benefit_asides_help

HELP_ENTRY_DICTS.append({
    "key": "raid",
    "aliases": ["raids", "barbarian raid", "longships"],
    "category": "World",
    "text": (
        "Now and then a horn sounds on the horizon and Viking longships land at a coastal town's ferry dock. "
        "A warband of raiders, led by a chieftain and a few named champions, pushes through the town toward the square over twenty to forty minutes. "
        "The town levy fights them, and the shops bar their shutters while the raid lasts. "
        "Type raid to see what is happening. "
        "Type raid join town to fight for the town. Every raider you slay counts for the defence. "
        "If the whole warband, chieftain included, is slain, great warrior equipment is left where they fell: a raven-crested war helm, a bearded war axe, a painted round shield and a riveted sea mail shirt. "
        "Defenders also gain standing in the town, and the mayor pays them gold. "
        "Type raid join raiders to fight for the raiders. You fight the town levy, and if the raid wins you share the plunder from the shop tills. "
        "Joining the raiders makes you an Outlaw in that town. "
        "If the raiders win, they occupy the town. Shops sell at raider prices and the townsfolk speak differently. "
        "Slay the raiders holding the square to retake the town. The next Great Flood also ends every occupation. "
        "The sitting ruler changes the odds a little. A paranoid ruler keeps a stronger levy, and a pirate lord draws more raids."
    ),
})

HELP_ENTRY_DICTS.append(_benefit_asides_help())

from world.tracking import help_dict as _tracking_help

HELP_ENTRY_DICTS.append(_tracking_help())

from world.lore import help_dict as _lore_help

HELP_ENTRY_DICTS.append(_lore_help())

from world.god_worship import help_dict as _gods_help

HELP_ENTRY_DICTS.append(_gods_help())
