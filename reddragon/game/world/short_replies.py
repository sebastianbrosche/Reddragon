"""Short replies for simple command errors (Sebastian, 1 Jan 2027)."""

import re

MAX_LENGTH = 36

EXACT = {
    "It doesn't seem possible to go that direction.": "You can't go that way.",
    "It doesn't seem possible to go in that direction.": "You can't go that way.",
    "The rock is too hard to let you through.": "Solid rock blocks your way.",
    "The water blocks your way in that direction.": "Water blocks your way.",
    "You just entered something the MUD doesn't understand.": "Unknown command.",
    "You have no location to examine!": "Nothing to look at.",
    "You have no location to look at!": "Nothing to look at.",
    "The Adventurers' Guild Entrance could not be found.": "Guild entrance not found.",
    "You are already in the Adventurers' Guild Entrance.": "You're already at the guild.",
    "Your current animal form cannot carry items. Shift back first.": "Shift back to carry items.",
    "Your current animal form cannot wear gear. Shift back first.": "Shift back to wear gear.",
    "Your current animal form cannot wield weapons. Shift back first.": "Shift back to wield weapons.",
    "You are not carrying anything you can wear. Armor, clothing and jewelry can be worn; weapons are wielded instead.": "Nothing to wear.",
    "Give what to whom? Try: give <item> to <target>": "Give what to whom?",
    "Usage: give <inventory object> = <target>": "Give what to whom?",
    "No items are marked as kept. Type keep <item> to protect one from sell all and drop.": "No items marked as kept.",
    "Gift tickets are bound to you. They cannot be traded or sold.": "Gift tickets can't be traded.",
    "Your lungs burn! You cannot breathe\nunderwater without Ahab's ring!": "You need Ahab's ring to dive.",
    "You are pinned in the mire and cannot break free yet!": "You're stuck in the mire.",
    "You are not carrying a wand like that. Usage: zap <wand> [target]": "No such wand.",
    "You are not carrying any items.": "You aren't carrying anything.",
    "You do not see anyone by that name here.": "Nobody like that here.",
    "You are already in a party. Leave it first.": "You're already in a party.",
    "You cannot use guild services during combat.": "Not during combat.",
    "You cannot hide in the middle of a fight.": "You can't hide while fighting.",
    "Unknown party option. Try: party help.": "Unknown party option.",
    "You have no items stored in the bank.": "Your bank storage is empty.",
    "You need butcher scraps or leftover food to bait rats.": "You need food scraps.",
    "There are no forest roots or leaves here. Try a forest or grove.": "Nothing to gather here.",
    "Nobody here offers healing. Sisong does, or drink a potion.": "No healer here.",
    "Zap what? Usage: zap <wand> [target]": "Zap what?",
    "Attune to which monster? Use: cast elemental attunement with <monster>.": "Attune to which monster?",
    "You need a breather. Rest, or drink an endurance potion.": "You need to rest.",
    "You try to break away, but there is nowhere to run.": "You have nowhere to run.",
    "You have no bound guild item like that.": "No such guild item.",
    "You have nothing to sell. Kept, worn and wielded items stay with you.": "Nothing to sell.",
    "You have no beast parts to sell. Kept parts stay with you. Sisong only buys beast parts.": "No beast parts to sell.",
    "You are too heavy to be carried by the circle.": "You're too heavy to carry.",
    "You do not have enough blood for a blood golem.": "Not enough blood.",
    "You reach for everything. There is nothing here.": "Nothing here to take.",
    "There is nothing lying around to pocket.": "Nothing here to take.",
    "Nothing to take. Just dust and your ambitions.": "Nothing here to take.",
    "Nothing here is loose enough to steal.": "Nothing here to take."
}

PATTERNS = [
    [
        "Command '.*' is not available\\.",
        "Unknown command."
    ],
    [
        "Could not find ['\"].*['\"]\\.",
        "You don't see that here."
    ],
    [
        "Could not find topic ['\"].*['\"].*",
        "Help topic not found."
    ],
    [
        "Could not find one character called .*",
        "Character not found."
    ],
    [
        "There is no .* here\\.",
        "You don't see that here."
    ],
    [
        "You see no .* here to fight\\.",
        "No such target here."
    ],
    [
        "You see no .* here\\.",
        "You don't see that here."
    ],
    [
        "You see no .* in .+\\.",
        "That's not in there."
    ],
    [
        "You do not see ['\"].*['\"] here to feed\\.",
        "No such animal here."
    ],
    [
        "You (?:do not|don't) see .* here\\.",
        "You don't see that here."
    ],
    [
        "You can(?:not|'t) take .+\\.",
        "You can't take that."
    ],
    [
        "You can(?:not|'t) drop .* because it is marked as ['\\\"]Kept['\\\"].*",
        "Unkeep that item first."
    ],
    [
        "You are (?:wearing|wielding|holding) .+\\. Use ['\\\"].+['\\\"] first\\.",
        "Remove that item first."
    ],
    [
        "You can(?:not|'t) drop .+\\.",
        "You can't drop that."
    ],
    [
        "You are not carrying anything you can wear\\..*",
        "Nothing to wear."
    ],
    [
        "You (?:are not|aren't) carrying .+",
        "You aren't carrying that."
    ],
    [
        "You can(?:not|'t) wear .+\\.",
        "You can't wear that."
    ],
    [
        "You can(?:not|'t) wield .+\\.",
        "You can't wield that."
    ],
    [
        "You are not wearing .+\\.",
        "You're not wearing that."
    ],
    [
        "You are not wielding .+\\.",
        "You're not wielding that."
    ],
    [
        "You are already wearing .*\\. Use ['\\\"].+['\\\"] first\\.",
        "Remove your current gear first."
    ],
    [
        "You are already wearing .+\\.",
        "You're already wearing that."
    ],
    [
        "You are already wielding .+\\.",
        "You're already wielding that."
    ],
    [
        "You are already completely full.*",
        "You're completely full."
    ],
    [
        "You could not give that to .+\\.",
        "You can't give that away."
    ],
    [
        "You could not give that to .*",
        "You can't give that away."
    ],
    [
        ".* is too heavy for you\\.",
        "That's too heavy."
    ],
    [
        "You can only \\w+ one thing at a time\\.",
        "One thing at a time."
    ],
    [
        "Cauldron potions are thrown, not drunk\\..*",
        "Throw that potion instead."
    ],
    [
        "['\"].*['\"] is not a proper command\\. Try .* instead\\.",
        "Wrong command for that item."
    ],
    [
        "You can't attack .+\\..*friendly NPC.*",
        "That's a friendly NPC."
    ],
    [
        ".* is a friendly NPC, not a fight\\.",
        "That's a friendly NPC."
    ],
    [
        "You are already fighting .+\\.",
        "You're already fighting."
    ],
    [
        "Unknown combat argument .*",
        "Unknown combat option."
    ],
    [
        "The .+ has already been looted\\.",
        "Already looted."
    ],
    [
        "You search .+ (?:and find nothing of value|find no gold)\\.",
        "Nothing to loot."
    ],
    [
        "You (?:do not|don't) have enough (?:spell points|SP|mana).*",
        "Not enough SP."
    ],
    [
        "(?:You have )?not enough (?:SP|spell points|mana).*",
        "Not enough SP."
    ],
    [
        "You need \\d+ (?:SP|spell points).*",
        "Not enough SP."
    ],
    [
        "You (?:do not|don't) have enough (?:endurance|EP).*",
        "Not enough EP."
    ],
    [
        "Not enough (?:EP|endurance).*",
        "Not enough EP."
    ],
    [
        "You (?:do not|don't) have enough gold.*",
        "Not enough gold."
    ],
    [
        "Not enough gold.*",
        "Not enough gold."
    ],
    [
        "You need open sky overhead to cast .*",
        "You need open sky."
    ],
    [
        "There is no monster here to cast .*",
        "No target here."
    ],
    [
        "There is no target here for .*",
        "No target here."
    ],
    [
        "Cast .+ at which monster\\?.*",
        "Cast at which monster?"
    ],
    [
        "(?:Zap|Study|Attune to|Freeze|Petrify) which monster\\?.*",
        "Choose a monster."
    ],
    [
        "That way leads to .*, which is not built yet\\.",
        "You can't go that way."
    ],
    [
        ".* is not here\\.",
        "That's not here."
    ],
    [
        "There is no skill or spell called .*",
        "Unknown skill or spell."
    ],
    [
        "There is no guild called .*",
        "Unknown guild."
    ],
    [
        "You must wait \\d+ more seconds before using .+\\.",
        "You must wait a moment."
    ],
    [
        "You need .+ s before using .+ again\\.",
        "You must wait a moment."
    ]
]

_COMPILED = [(re.compile(p, re.S | re.I), short) for p, short in PATTERNS]
_COLOR = re.compile(r"\|(?:\[[^\]]*\]|[a-zA-Z0-9])")


def shorten(text):
    if not isinstance(text, str) or not text:
        return text
    # Long room descriptions and help pages are never simple command replies.
    if len(text) > 2000:
        return text
    plain = _COLOR.sub("", text).strip()
    first, sep, rest = plain.partition("\n")
    if sep and re.match(r"More than one match for .*", first):
        return "Which one?\n" + rest
    if plain in EXACT:
        return EXACT[plain]
    if "\n" in plain and not plain.startswith("You are already completely full"):
        return text
    if len(plain) <= MAX_LENGTH and "\n" not in plain:
        return text
    for pattern, short in _COMPILED:
        if pattern.fullmatch(plain):
            return short
    return text
