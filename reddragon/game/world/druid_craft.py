"""Druid crafting helpers and flavour pools. Recipes live in world/druid_recipes.py.

No em dashes or en dashes.
"""

import random
CRAFT_LINES = [
    "You twist the roots together until they agree to be a staff.",
    "The roots creak, settle, and decide to hold.",
    "You bind the work with patience and a little spit.",
    "It is not pretty. It is sturdy. The grove approves, barely.",
    "You shape it the way a woodsman does, slowly and without witnesses.",
    "The wood remembers being alive and behaves accordingly.",
    "You finish. It smells of earth and mild success.",
    "A few leaves fall off. The rest stay, out of loyalty.",
    "You turn it over. It is a weapon now, and it knows it.",
    "The roots knot themselves where you told them to. Eventually.",
    "You press the leaves flat until they take an edge.",
    "It took longer than buying one. It is yours, though.",
    "You hum nothing in particular. The work gets done.",
    "The binding holds. You tug it once, for luck.",
    "Sap on your fingers. A weapon in your hands.",
    "You set it down, pick it up, and call it finished.",
    "The grove gave the parts. You gave the stubbornness.",
    "It is rough, green, and ready to be swung.",
    "You trim the last stray root. It was showing off.",
    "Done. No smith was involved, and none is owed.",
    "The staff stands straight, which is more than most roots manage.",
    "The leaf blade gleams faintly, like a leaf with ambitions.",
]

NOT_DRUID_LINES = [
    "Only a Druid or Thornblade knows how to grow a weapon.",
    "The roots stay roots in your hands. This is Druid work.",
    "You are not a Druid. The leaves refuse to cooperate.",
    "Woodcraft like this is taught to Druids, early and firmly.",
    "You bundle the parts. They remain a bundle.",
    "A smith could sell you something. You cannot make this.",
    "The grove shares its craft with Druids and Thornblades only.",
    "You try. The binding unties itself, politely.",
    "This is woodsman work for the nature guild. Not yours.",
    "The roots do not know you. They stay roots.",
    "You lack the Druid lessons for this.",
    "Nothing grows. It is not personal. It is guild policy.",
    "Join the Druids if you want to craft from roots and leaves.",
    "Your hands are willing. The wood is not.",
    "This recipe belongs to the Druid base and its Thornblades.",
    "The leaves curl away from you.",
    "You are not taught this. Druids are, early on.",
    "It stays a pile of forest floor.",
    "Only Druids and Thornblades craft a root staff or leaf blade.",
    "The forest keeps its secrets from you today.",
    "You need to be a Druid or Thornblade to craft this.",
    "The binding slips. So does your claim to this craft.",
]


def is_druid_crafter(char):
    if char is None:
        return False
    names = set()
    db = char.db
    if db.char_class:
        names.add(db.char_class)
    for attr in ("main_guilds", "sub_guilds"):
        try:
            names.update(g for g in (getattr(db, attr, None) or []) if g)
        except Exception:
            pass
    try:
        for g in dict(db.sub_guild_levels or {}):
            names.add(g)
    except Exception:
        pass
    return bool(names & {"Shapeshifter", "Grovekeeper", "Druid", "Thornblade"})


