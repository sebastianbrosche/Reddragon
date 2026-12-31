"""
Gnosis's Shop Tour: the first simple newbie quest in Valenholm (29 Dec 2026).

Gnosis, the Noob Helper, pays 2,000 gold once to any character who visits the
five shops of Valenholm (General Store, Armorer, Apothecary, Jeweler, Wand Shop)
and meets Sisong, Gnosis's sister, in the Newbie Guild Entrance, then reports
back to Gnosis in Gnosis's Shrine.

  talk gnosis quest     hear about the tour (also starts tracking)
  quests                shows tour progress
  walk into a shop      ticks that shop off
  talk gnosis           back at the shrine, pays 2,000 gold once all stops are seen
"""

QUEST_NAME = "Gnosis's Shop Tour"
REWARD_GOLD = 2000
ATTR_VISITED = "shop_tour_visited"
ATTR_DONE = "shop_tour_done"

SHOPS = (
    ("landmark_gen", "General Store"),
    ("landmark_ar", "Armorer"),
    ("landmark_ap", "Apothecary"),
    ("landmark_rs", "Jeweler"),
    ("landmark_toy", "Wand Shop"),
    ("sisong_newbie_guild", "Sisong in the Newbie Guild"),
)
SHOP_IDS = tuple(s[0] for s in SHOPS)
SHOP_NAMES = dict(SHOPS)

TOPIC_WORDS = ("quest", "tour", "shops", "shop", "gold", "errand", "job", "work", "reward")


def _is_player(char):
    if char is None or getattr(char.db, "is_monster", False):
        return False
    try:
        return char.is_typeclass("typeclasses.characters.Character", exact=False)
    except Exception:
        return False


def is_done(char):
    return bool(getattr(char.db, ATTR_DONE, False))


def visited(char):
    raw = getattr(char.db, ATTR_VISITED, None) or []
    return [s for s in SHOP_IDS if s in list(raw)]


def missing(char):
    seen = visited(char)
    return [SHOP_NAMES[s] for s in SHOP_IDS if s not in seen]


def room_shop_id(room):
    if room is None:
        return None
    rid = room.attributes.get("illium_id")
    if rid in SHOP_IDS:
        return rid
    if (room.key or "").strip().lower() == "newbie guild entrance":
        return "sisong_newbie_guild"
    try:
        for tag in room.tags.get(category="illium_id", return_list=True) or []:
            if tag in SHOP_IDS:
                return tag
    except Exception:
        pass
    return None


def check_visit(char):
    """Mark the shop the character just entered. Returns a message or None."""
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        return None
    if not _is_player(char) or is_done(char):
        return None
    sid = room_shop_id(char.location)
    if sid is None:
        return None
    seen = visited(char)
    if sid in seen:
        return None
    seen.append(sid)
    char.db.shop_tour_visited = [s for s in SHOP_IDS if s in seen]
    count = len(seen)
    if count >= len(SHOP_IDS) and char.db.shop_tour_reward_paid:
        msg = ("[Shop Tour] %s. Every stop found.\n"
               "Return to Gnosis and talk to Gnosis."
               % SHOP_NAMES[sid])
    elif count >= len(SHOP_IDS):
        msg = ("[Shop Tour] %s. That is every stop on the tour.\n"
               "Return to Gnosis in Gnosis's Shrine and talk to Gnosis for your 2,000 gold."
               % SHOP_NAMES[sid])
    else:
        left = ", ".join(missing(char))
        msg = "[Shop Tour] %s (%d of %d). Still to find: %s." % (SHOP_NAMES[sid], count, len(SHOP_IDS), left)
    char.msg(msg)
    return msg


def offer_text(char):
    if char.db.shop_tour_reward_paid:
        left = ", ".join(missing(char))
        if not left:
            return 'Gnosis says: "Every stop again. Come talk to me."'
        return "Gnosis says: \"Welcome back to the tour. Still to find: %s.\"" % left
    seen = visited(char)
    if len(seen) >= len(SHOP_IDS):
        return ('Gnosis says: "Every stop. Shocking.\n'
                'Talk to me again for your gold."')
    left = ", ".join(missing(char))
    return ('Gnosis says: "First job, rookie. Find\n'
            'five shops in Valenholm: General Store,\n'
            'Armorer, Apothecary, Jeweler and the\n'
            'Wand Shop. Then visit my sister Sisong\n'
            'in the Newbie Guild. She buys tails.\n'
            'The Armorer is on Longship Row,\n'
            'one street north of the guild.\n'
            'Come back here. Pays 2,000 gold.\n'
            'Still to find: %s."' % left)


def report_back(char):
    """Handle talking to Gnosis at the shrine. Returns reply text."""
    if is_done(char):
        return None
    seen = visited(char)
    if len(seen) < len(SHOP_IDS):
        return offer_text(char)
    from world import shop_economy

    char.db.shop_tour_done = True
    if char.db.shop_tour_reward_paid:
        return ("[Quest Complete: Gnosis's Shop Tour]\n"
                "Gnosis says: \"You found every shop\n"
                "again. Some habits survive\n"
                "reincarnation.\"")
    shop_economy.add_purse(char, REWARD_GOLD)
    return ('|g[Quest Complete: %s]|n\n'
            'Gnosis counts out 2,000 gold, looking\n'
            'faintly disappointed you survived.\n'
            '"Now go spend it before something\n'
            'eats you." You now carry %s.'
            % (QUEST_NAME, shop_economy.gold_text(shop_economy.purse(char))))


def quest_log_lines(char):
    if is_done(char):
        return ["%s: completed (2,000 gold received)" % QUEST_NAME]
    seen = visited(char)
    lines = ["%s: active (%d of %d stops found)" % (QUEST_NAME, len(seen), len(SHOP_IDS))]
    for sid, name in SHOPS:
        lines.append("  [%s] %s" % ("x" if sid in seen else " ", name))
    if len(seen) >= len(SHOP_IDS):
        if char.db.shop_tour_reward_paid:
            lines.append("Return to Gnosis and talk to Gnosis.")
        else:
            lines.append("Return to Gnosis in Gnosis's Shrine and talk to Gnosis for 2,000 gold.")
    else:
        if not char.db.shop_tour_reward_paid:
            lines.append("Reward: 2,000 gold from Gnosis, the Noob Helper.")
    return lines
