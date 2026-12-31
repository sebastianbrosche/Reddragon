"""
The Three Hearths of Valenholm: a simple three stop exploration quest.

Maren Vale, Keeper of the Guild Hearth, waits in the Adventurers' Guild
Entrance. She sends willing adventurers to three landmarks of Valenholm.
Each stop carries its clue to the next one inside its room description.
When all three have been visited, Maren rewards the traveller with a golden
honey-spiced hearthloaf that keeps them completely full until the next
daily reboot.

Quest state lives on the character:
  db.quest_illium_status   None, "active" or "complete"
  db.quest_illium_visited  list of stop numbers already discovered
  db.quest_illium_reward   True once the hearthloaf has been handed over
  db.quest_illium_eaten    True once the hearthloaf has been eaten
"""

from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

QUEST_NAME = "The Three Hearths of Valenholm"
GIVER_TAG = "quest_maren_vale"
GIVER_NAME = "Maren Vale"

STOPS = [
    {"n": 1, "illium_id": "landmark_ca", "name": "the Cathedral of Valenholm"},
    {"n": 2, "illium_id": "heart_of_illium", "name": "the Heart of Valenholm"},
    {"n": 3, "illium_id": "landmark_ff", "name": "the Drowned Dragon"},
]
STOP_BY_ID = {s["illium_id"]: s for s in STOPS}

FOOD_KEY = "a golden honey-spiced hearthloaf"
FOOD_ALIASES = ["hearthloaf", "loaf", "honey-spiced hearthloaf", "golden hearthloaf",
                "golden honey-spiced hearthloaf", "bread"]
FOOD_DESC = (
    "This plump, braided loaf glows like burnished gold beneath a glaze of wildflower honey "
    "and a fragrant dusting of cinnamon, cardamom and toasted nutmeg. It is still warm from "
    "the guild hearth, and its crust crackles softly when pressed, releasing a scent so rich "
    "and comforting that it seems to promise a whole day's contentment in a single mouthful. "
    "Maren Vale baked it herself as a reward for those who complete her errands."
)
FOOD_WEIGHT_KG = 0.8

FIRST_CLUE = (
    "\"Gladly,\" Maren says, brushing flour from her hands. \"I have a small errand, and a warm "
    "reward for anyone who sees it through. Visit three places in Valenholm for me, and read each "
    "place carefully, for every one of them hides the way to the next.\"\n"
    "\"Begin at the Cathedral of Valenholm. Leave the guild to the north, follow Longship Row east, "
    "then turn south and east again, and the cathedral doors will open before you. Look around "
    "inside, and the sanctuary itself will tell you where to go next.\""
)


def is_quest_giver(obj):
    try:
        return bool(obj) and obj.tags.has(GIVER_TAG, category="illium_id")
    except Exception:
        return False


def find_giver():
    found = search_object_by_tag(key=GIVER_TAG, category="illium_id")
    return found[0] if found else None


def status(char):
    return char.attributes.get("quest_illium_status")


def visited(char):
    return sorted(set(char.attributes.get("quest_illium_visited") or []))


def all_visited(char):
    return len(visited(char)) >= len(STOPS)


def next_missing(char):
    seen = visited(char)
    for s in STOPS:
        if s["n"] not in seen:
            return s
    return None


def giver_here(char):
    if not char.location:
        return None
    for obj in char.location.contents:
        if is_quest_giver(obj):
            return obj
    return None


def make_food(char):
    loaf = create_object("typeclasses.items.GameItem", key=FOOD_KEY, location=char)
    for a in FOOD_ALIASES:
        loaf.aliases.add(a)
    loaf.db.desc = FOOD_DESC
    loaf.db.category = "general"
    loaf.db.weight = FOOD_WEIGHT_KG
    loaf.db.consumable_type = "food"
    loaf.db.valid_verbs = ["eat"]
    loaf.db.preferred_verb = "eat"
    loaf.db.quest_food = True
    loaf.db.condition = "It is fresh, fragrant and perfectly baked."
    loaf.locks.add("get:true()")
    return loaf


def has_food(char):
    return any(o.attributes.get("quest_food") for o in char.contents)


def talk_to_giver(char, topic=None):
    """Handle a conversation with Maren Vale. Returns the reply text."""
    st = status(char)
    topic = (topic or "").strip().lower()

    if st is None:
        char.db.quest_illium_status = "active"
        char.db.quest_illium_visited = []
        # If the adventurer already stands at a stop, count it straight away.
        lines = ["You approach Maren Vale, Keeper of the Guild Hearth, and she greets you with a kindly smile.",
                 FIRST_CLUE,
                 "(Quest started: %s. Type 'quests' at any time to review your progress.)" % QUEST_NAME]
        reply = "\n".join(lines)
        here = check_stop(char, announce=False)
        if here:
            reply += "\n" + here
        return reply

    if st == "active":
        seen = visited(char)
        if all_visited(char):
            make_food(char)
            char.db.quest_illium_reward = True
            char.db.quest_illium_status = "complete"
            try:
                from world.quest_tp import award_quest
                award_quest(char, "illium_three_hearths", "minor")
            except Exception:
                pass
            return (
                "Maren Vale listens as you describe the cathedral candle, the shimmering letters in "
                "the fountain and the plaque above the tavern hearth, and her face brightens with "
                "delight.\n"
                "\"All three hearths of Valenholm,\" she says warmly. \"The candle, the water and the fire. "
                "You read them well, and you walked the whole city to do it. Here, this is for you.\"\n"
                "She lifts a golden honey-spiced hearthloaf from the warming stones beside the fire, "
                "wraps it in clean linen and places it in your hands. It weighs about %g kg.\n"
                "(You receive %s. Eat it with 'eat hearthloaf' to stay completely full until the next "
                "daily reboot.)" % (FOOD_WEIGHT_KG, FOOD_KEY)
            )
        progress = "You have found %d of 3 places." % len(seen)
        if not seen:
            return ("Maren Vale nods toward the guild doors. \"The Cathedral of Valenholm is your first "
                    "stop,\" she reminds you. \"North out of the guild, east along Longship Row, then south "
                    "and east. Read what you find there.\"\n(%s)" % progress)
        nxt = next_missing(char)
        if topic in ("hint", "clue", "clues"):
            return ("Maren smiles. \"I would not spoil the pleasure of discovery. The clue you need is "
                    "written into the place you last visited. Go back and look around carefully.\"\n"
                    "(%s The next place you still need to find is stop %d of 3.)" % (progress, nxt["n"]))
        return ("Maren Vale looks up from the hearth. \"You are doing well,\" she says. \"Keep reading "
                "the places you visit, for each one points onward.\"\n(%s)" % progress)

    # complete
    if char.attributes.get("quest_illium_eaten"):
        return ("Maren Vale beams at you. \"Welcome back, wanderer. You walked all three hearths of "
                "Valenholm for me, and I have not forgotten it.\"")
    if not has_food(char):
        make_food(char)
        return ("Maren Vale notices your empty hands and chuckles. \"Lost my hearthloaf, did you? No "
                "matter, I baked another.\" She places a fresh golden honey-spiced hearthloaf in your "
                "hands.\n(You receive %s.)" % FOOD_KEY)
    return ("Maren Vale glances at the hearthloaf in your hands. \"Go on, eat it while it is warm,\" "
            "she says. \"It will keep you full until the next reboot.\"")


def check_stop(char, announce=True):
    """Record a quest stop if the character stands in one. Returns a message or None."""
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        return None
    if status(char) != "active" or not char.location:
        return None
    rid = char.location.attributes.get("illium_id")
    stop = STOP_BY_ID.get(rid)
    if not stop:
        return None
    seen = visited(char)
    if stop["n"] in seen:
        return None
    expected = next_missing(char)
    seen.append(stop["n"])
    char.db.quest_illium_visited = sorted(seen)
    count = len(seen)
    lines = ["[Quest] You have discovered %s, stop %d of 3 on Maren Vale's errand. (%d of 3 found)"
             % (stop["name"], stop["n"], count)]
    if expected and expected["n"] != stop["n"]:
        lines.append("This is not the place your last clue named, but it still counts toward the errand.")
    if count >= 3:
        lines.append("You have visited all three places. Return to Maren Vale in the Adventurers' "
                     "Guild Entrance and speak with her to receive your reward.")
    elif stop["n"] == 1:
        lines.append("Look around you, for the cathedral holds the clue to the next place.")
    elif stop["n"] == 2:
        lines.append("Look around you, for the fountain holds the clue to the next place.")
    else:
        lines.append("Look around you and read your surroundings for any further clue.")
    msg = "\n".join(lines)
    if announce:
        char.msg(msg)
    return msg


def quest_log(char):
    st = status(char)
    lines = ["Quests"]
    if st is None:
        giver = find_giver()
        where = giver.location.key if giver and giver.location else "the Adventurers' Guild Entrance"
        lines.append("You have no quests yet. Maren Vale, Keeper of the Guild Hearth, waits in %s. "
                     "Try 'talk maren'." % where)
    else:
        seen = visited(char)
        lines.append("%s: %s" % (QUEST_NAME, "completed" if st == "complete" else "active"))
        for s in STOPS:
            mark = "x" if s["n"] in seen else " "
            lines.append("  [%s] Stop %d of 3: %s" % (mark, s["n"], s["name"][0].upper() + s["name"][1:]))
        lines.append("Places found: %d of 3." % len(seen))
        if st == "active":
            if len(seen) >= 3:
                lines.append("All three places visited. Return to Maren Vale in the Adventurers' "
                             "Guild Entrance and speak with her for your reward.")
            elif not seen:
                lines.append("Current clue: Maren asked you to begin at the Cathedral of Valenholm, north "
                             "out of the guild, east along Longship Row, then south and east.")
            else:
                lines.append("Current clue: read the description of the last place you found, it points "
                             "onward. Use 'look' to read the room.")
        lines.append("Reward received: %s" % ("yes, the golden honey-spiced hearthloaf"
                                              if char.attributes.get("quest_illium_reward") else "not yet"))
        if char.attributes.get("quest_illium_eaten"):
            lines.append("Reward eaten: yes.")
    try:
        from world.city_quests import quest_lines

        lines.extend(quest_lines(char))
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world.newbie_quests import newbie_quest_log_lines
        lines.extend(newbie_quest_log_lines(char))
    except Exception:
        pass
    try:
        from world import shop_tour

        lines.extend(shop_tour.quest_log_lines(char))
    except Exception:
        pass
    try:
        from world import gossamer_swamp_quests

        lines.extend(gossamer_swamp_quests.quest_log_lines(char))
    except Exception:
        pass
    try:
        from world.farmland_quests import farmland_quest_log_lines

        lines.extend(farmland_quest_log_lines(char))
    except Exception:
        pass
    lines.append(fullness_line(char))
    return "\n".join(lines)


def fullness_line(char):
    from world.reboot import next_reboot_text

    if char.attributes.get("full_until_reboot"):
        return "Hunger: you are completely full until the next daily reboot (%s)." % next_reboot_text()
    return "Hunger: you are not full. A good meal would be welcome."
