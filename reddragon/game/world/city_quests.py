"""
Living venue folk of Valenholm and three new quests.

Venue folk
  The shop keepers already exist as systems folk (world.evennia_systems FOLK).
  They are renamed in place to Forgemaster Torin, Herbalist Sela, Merchant Bram
  and Broker Vesper, so no duplicates appear. Innkeeper Orla (Drowned Dragon) and
  Prelate Aldric (Cathedral) are added by setup_systems as well. The Watchman
  posted on Longship Row outside the Adventurers' Guild (illium id watchman_2)
  becomes the giver of the street bounty.

Quests (state on the character)
  quest_bounty_*    Quest 2, The Watchman's Street Bounty
  quest_artisan_*   Quest 3, The Artisan's Trial
  quest_cisterns_*  Quest 4, The Sunken Cisterns
"""

from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

VENUE_TAG = "venue_role"

# systems_id -> venue identity
VENUE_FOLK = {
    "sys_blacksmith": {
        "role": "torin", "key": "Forgemaster Torin",
        "aliases": ["torin", "forgemaster", "forgemaster torin", "blacksmith", "smith", "the smith"],
        "desc": "Forgemaster Torin is a barrel chested smith whose forearms are roped with muscle and mapped by pale scars from old sparks. A scorched leather apron hangs to his knees, and a hammer with a hickory haft worn smooth by decades of use rests against the anvil beside him. His beard is braided and singed at the tips, and his eyes, bright beneath heavy brows, judge iron the way a jeweller judges gems. He looks up from a half finished blade and gives you a short, measuring nod.",
        "condition": "He is in excellent shape, and pleasantly warm from the forge.",
    },
    "sys_apothecary": {
        "role": "sela", "key": "Herbalist Sela",
        "aliases": ["sela", "herbalist", "herbalist sela", "apothecary"],
        "desc": "Herbalist Sela is a slender woman in a moss green linen smock, her silver streaked hair pinned up with a polished bone comb. Her fingers are stained faintly jade from years of crushing moonleaf, and small glass vials chime softly in her pockets whenever she moves. She works a stone pestle with unhurried precision, pausing now and then to breathe in the fragrance of the drying herbs overhead. When she notices you, she smiles with the quiet warmth of someone who has mended many hurts.",
        "condition": "She looks calm and attentive.",
    },
    "sys_shopkeeper": {
        "role": "bram", "key": "Merchant Bram",
        "aliases": ["bram", "merchant", "merchant bram", "shopkeeper", "keeper", "storekeeper"],
        "desc": "Merchant Bram is a brisk, round cheeked man with a pencil tucked behind one ear and a ledger bound in red leather open on the counter. His waistcoat is crowded with useful pockets, and a brass tape measure dangles from one of them. Every shelf of the cluttered emporium seems within his easy reach, and he can find the smallest needle among the rope and lanterns in moments. He greets you with a cheerful clap of his hands, already wondering what you might need.",
        "condition": "He looks cheerful and attentive.",
    },
    "sys_pawnbroker": {
        "role": "vesper", "key": "Broker Vesper",
        "aliases": ["vesper", "broker", "broker vesper", "pawnbroker"],
        "desc": "Broker Vesper sits behind the caged counter of the pawnshop, a lean figure in a charcoal coat with silver buttons, a jeweller's lens hanging from a cord around the neck. Long, careful fingers turn a tarnished locket over and over, as if listening to the secrets it might tell. Sharp grey eyes weigh every object, and every visitor, with practised patience. A locked coin box rests close at hand, and a faint smile suggests that Vesper knows more of Valenholm's hidden corners than most.",
        "condition": "Vesper looks calm and watchful.",
    },
}

NEW_FOLK = [
    {
        "id": "venue_orla", "room": "landmark_ff", "role": "orla", "key": "Innkeeper Orla",
        "aliases": ["orla", "innkeeper", "innkeeper orla", "tavernkeeper", "barkeep", "bartender"],
        "desc": "Innkeeper Orla stands behind the polished bar of the Drowned Dragon, a broad, generous woman with copper curls escaping from a green kerchief and sleeves rolled to the elbow. She draws ale with one hand and slides a platter of roast meat along the bar with the other, never losing the thread of three conversations at once. Her laugh is loud and welcoming, and her sharp eyes miss nothing that happens in her smoky common room. She wipes her hands on her apron and beckons you closer to the warmth of the great hearth.",
    },
    {
        "id": "venue_aldric", "room": "landmark_ca", "role": "aldric", "key": "Prelate Aldric",
        "aliases": ["aldric", "prelate", "prelate aldric", "high priest"],
        "desc": "Prelate Aldric is a tall, silver haired elder in robes of ivory and deep sapphire, a slender staff of pale wood resting in the crook of his arm. His face is lined with years of patient service, yet his gaze is clear and kind, and the jewelled light of the stained glass seems to gather softly around him. A bronze key, green with age, hangs from a cord at his belt. He inclines his head in welcome, as though every visitor to the sanctuary were expected and dear.",
    },
]

WATCHMAN_ID = "watchman_2"


def _find_tag(key, category):
    found = search_object_by_tag(key=key, category=category)
    return found[0] if found else None


def apply_venue_identity():
    """Rename the existing shop keepers in place and mark the guild watchman."""
    changed = 0
    for sid, spec in VENUE_FOLK.items():
        obj = _find_tag(sid, "systems_id")
        if obj is None:
            continue
        obj.key = spec["key"]
        obj.db.desc = spec["desc"]
        obj.db.condition = spec["condition"]
        obj.aliases.clear()
        for a in spec["aliases"]:
            obj.aliases.add(a)
        obj.db.venue_role = spec["role"]
        changed += 1
    for spec in NEW_FOLK:
        obj = _find_tag(spec["id"], "systems_id")
        if obj is None:
            continue
        obj.key = spec["key"]
        obj.db.desc = spec["desc"]
        obj.db.condition = "It looks calm and attentive." if spec["role"] == "vesper" else "They look calm and attentive."
        if spec["role"] == "orla":
            obj.db.condition = "She looks cheerful and attentive."
        if spec["role"] == "aldric":
            obj.db.condition = "He looks serene and attentive."
        obj.aliases.clear()
        for a in spec["aliases"]:
            obj.aliases.add(a)
        obj.db.venue_role = spec["role"]
        changed += 1
    watch = _find_tag(WATCHMAN_ID, "illium_id")
    if watch is not None:
        watch.db.venue_role = "watchman"
        for a in ("watch captain", "captain"):
            if a not in [x.lower() for x in watch.aliases.all()]:
                watch.aliases.add(a)
        changed += 1
    return changed


def role_of(obj):
    try:
        return obj.attributes.get("venue_role")
    except Exception:
        return None


# ------------------------------------------------------------------ rewards
def grant_xp(char, amount):
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        return []
    from world import combat

    combat.ensure_player_stats(char)
    char.db.xp = int(char.db.xp) + int(amount)
    try:
        from world import player_stats

        player_stats.record_xp(char, int(amount))
    except Exception:
        pass
    ups = []
    while int(char.db.xp) >= combat.xp_to_next(int(char.db.level)):
        if not ups:
            from world.level_up_cheers import snapshot

            char.ndb.level_up_before = snapshot(char)
        char.db.xp = int(char.db.xp) - combat.xp_to_next(int(char.db.level))
        char.db.level = int(char.db.level) + 1
        try:
            from world import llm_ruler
            llm_ruler.record_level(char, char.db.level)
        except Exception:
            pass
        char.db.max_hp = combat.BASE_MAX_HP + combat.HP_PER_LEVEL * (int(char.db.level) - 1)
        char.db.hp = int(char.db.max_hp)
        ups.append("You have gained a level! You are now level %d." % int(char.db.level))
    return ups


def grant_silver(char, amount):
    try:
        from world.evennia_systems import add_silver
        return add_silver(char, amount)
    except Exception:
        char.db.silver = int(char.db.silver or 0) + int(amount)
        return char.db.silver


REWARDS = {
    "cloak": {
        "key": "a watchman's woven grey cloak",
        "aliases": ["cloak", "grey cloak", "gray cloak", "watchman's cloak", "watchman cloak", "woven cloak"],
        "desc": "This long cloak is woven from dense grey wool in the sober style of the Valenholm Watch, with a deep hood and a clasp of dark iron shaped like a watchful eye. The weave is tight enough to turn a light blade and warm enough for the cold hours before dawn. A narrow band of darker thread runs along the hem, the quiet mark of a bounty honourably earned.",
        "category": "armor", "slot": "cloak", "material": "wool", "weight": 1.6,
        "armor_bonus": 2, "stats_text": "Stats: armor bonus 2 (absorbs 2 extra damage while worn).",
        "verbs": ["wear"],
    },
    "compass": {
        "key": "an artisan's brass compass",
        "aliases": ["compass", "brass compass", "artisan's compass", "artisans compass"],
        "desc": "This pocket compass is set in a case of polished brass no wider than a plum, its glass face protecting a needle of blued steel that trembles faithfully toward the north. Forgemaster Torin engraved the rim with tiny marks for the quarters of Valenholm, and the lid bears a small anvil and a sprig of moonleaf side by side. Worn on a cord around the neck, it lends its bearer a steady, craftsman's confidence.",
        "category": "armor", "slot": "neck", "material": "brass and glass", "weight": 0.2,
        "armor_bonus": 1, "stats_text": "Stats: armor bonus 1 (absorbs 1 extra damage while worn).",
        "verbs": ["wear"],
    },
    "dawnbreaker": {
        "key": "Dawnbreaker Shortblade",
        "aliases": ["dawnbreaker", "shortblade", "dawnbreaker shortblade", "blade", "short blade"],
        "desc": "Dawnbreaker is a shortblade of pale, radiant steel, its straight blade tapering to a keen point and its crossguard shaped like the first rays of sunrise. The Cathedral smiths forged it long ago for champions of the sanctuary, and a line of delicate script along the fuller reads: 'Light returns to the deep places.' The grip is wrapped in white leather, and the pommel holds a small golden sunstone that glows faintly even in darkness.",
        "category": "weapon", "slot": "weapon", "material": "radiant steel and white leather", "weight": 1.1,
        "damage_bonus": 5, "stats_text": "Stats: weapon damage bonus +5 when wielded.",
        "weapon_type": "slash", "length": "60 cm", "verbs": ["wield"],
    },
}


def make_reward(char, kind):
    spec = REWARDS[kind]
    obj = create_object("typeclasses.items.GameItem", key=spec["key"], location=char)
    for a in spec["aliases"]:
        obj.aliases.add(a)
    obj.db.desc = spec["desc"]
    obj.db.category = spec["category"]
    obj.db.slot = spec["slot"]
    obj.db.material = spec["material"]
    obj.db.weight = spec["weight"]
    obj.db.stats_text = spec["stats_text"]
    obj.db.quest_reward = kind
    if spec.get("armor_bonus"):
        obj.db.armor_bonus = spec["armor_bonus"]
    if spec.get("damage_bonus"):
        obj.db.damage_bonus = spec["damage_bonus"]
    if spec.get("weapon_type"):
        obj.db.weapon_type = spec["weapon_type"]
    if spec.get("length"):
        obj.db.length = spec["length"]
    obj.db.valid_verbs = list(spec["verbs"])
    obj.db.preferred_verb = spec["verbs"][0]
    obj.db.condition = "It is in excellent condition."
    obj.locks.add("get:true()")
    return obj


def _has_reward(char, kind):
    return any(o.attributes.get("quest_reward") == kind for o in char.contents)


# ------------------------------------------------------------------ quest 2
BOUNTY_NAME = "The Watchman's Street Bounty"
BOUNTY_GOAL = 3


def bounty_status(char):
    return char.attributes.get("quest_bounty_status")


def bounty_kills(char):
    return int(char.attributes.get("quest_bounty_kills") or 0)


def talk_watchman(char, topic=""):
    st = bounty_status(char)
    if st is None:
        char.db.quest_bounty_status = "active"
        char.db.quest_bounty_kills = 0
        return ("The Watchman of Valenholm turns its hooded head toward you, and cold starlight glimmers "
                "beneath the cowl.\n"
                "\"The streets of Valenholm swarm with vermin and strays,\" the Watchman says in a voice like "
                "wind over stone. \"The Watch posts a bounty for any adventurer willing to thin them. Slay "
                "three of the creatures that prowl the city streets, then return to me here before the "
                "guild doors.\"\n"
                "\"You will be paid in silver, and you will earn a grey cloak of the Watch for your trouble.\"\n"
                "(Quest started: %s. Type 'quests' to review your progress.)" % BOUNTY_NAME)
    if st == "active":
        kills = bounty_kills(char)
        if kills >= BOUNTY_GOAL:
            char.db.quest_bounty_status = "complete"
            from world.quest_tp import award_quest
            award_quest(char, "city_watchman_bounty", "minor")
            grant_silver(char, 25)
            ups = grant_xp(char, 120)
            cloak = make_reward(char, "cloak")
            lines = ["The Watchman listens to your tally and inclines its horned head.",
                     "\"Three beasts slain in the streets of Valenholm. The Watch is grateful,\" it says. "
                     "\"Take your silver, and wear this cloak with honour.\"",
                     "The Watchman counts 25 silver coins into your palm and lays a folded grey cloak "
                     "across your arms. It weighs about %g kg." % cloak.db.weight,
                     "(Quest complete: %s. You receive 25 silver coins, 120 XP and %s. Wear it with "
                     "'wear cloak'.)" % (BOUNTY_NAME, cloak.key)]
            lines.extend(ups)
            return "\n".join(lines)
        return ("The Watchman regards you steadily. \"The bounty stands. Slay three creatures in the "
                "streets of Valenholm, then return to me.\"\n(Street beasts slain: %d of %d.)" % (kills, BOUNTY_GOAL))
    if not _has_reward(char, "cloak") and topic in ("cloak", "reward"):
        make_reward(char, "cloak")
        return "The Watchman produces another grey cloak. \"Take better care of this one.\"\n(You receive a watchman's woven grey cloak.)"
    return ("The Watchman nods to you. \"You served the Watch well, adventurer. The streets are safer "
            "for your blade.\" It adds, more quietly, \"If you seek sterner foes, the prelate in the "
            "Cathedral knows of the old cisterns beneath the city.\"")


def on_monster_kill(char, monster):
    """Called from combat.monster_died for every slain monster."""
    msgs = []
    try:
        from world.undercroft import is_dungeon_monster
        dungeon = is_dungeon_monster(monster)
    except Exception:
        dungeon = False
    if not dungeon and bounty_status(char) == "active" and bounty_kills(char) < BOUNTY_GOAL:
        char.db.quest_bounty_kills = bounty_kills(char) + 1
        kills = bounty_kills(char)
        if kills >= BOUNTY_GOAL:
            msgs.append("[Quest] You have slain %d of %d street beasts. Return to the Watchman on Longship "
                        "Row before the Adventurers' Guild and speak with it to claim the bounty."
                        % (kills, BOUNTY_GOAL))
        else:
            msgs.append("[Quest] Street beasts slain for the Watchman's bounty: %d of %d." % (kills, BOUNTY_GOAL))
    if monster.attributes.get("undercroft_boss") and cisterns_status(char) == "active":
        msgs.append("[Quest] Vaelgor has fallen. Take the tarnished warden's signet from the floor "
                    "('get signet') and carry it back to Prelate Aldric in the Cathedral of Valenholm.")
    for m in msgs:
        char.msg(m)
    return msgs


# ------------------------------------------------------------------ quest 3
ARTISAN_NAME = "The Artisan's Trial"
STARTER_CRAFTS = ("healing salve", "simple iron blade", "simple blade", "lesser healing potion",
                  "healing potion")


def artisan_status(char):
    return char.attributes.get("quest_artisan_status")


def _is_crafted_starter(obj):
    if not obj.attributes.get("crafted"):
        return False
    key = (obj.key or "").lower()
    return any(n in key for n in ("healing salve", "simple iron blade", "healing potion"))


def crafted_items(char):
    return [o for o in char.contents if _is_crafted_starter(o)]


def on_craft(char):
    """Called after a successful craft. Credits the artisan trial if active."""
    if artisan_status(char) != "active":
        return
    items = crafted_items(char)
    if items and not char.attributes.get("quest_artisan_crafted"):
        char.db.quest_artisan_crafted = True
        char.db.quest_artisan_item = items[-1].key
        char.msg("[Quest] You have crafted %s. Return to Forgemaster Torin in the Valenholm Blacksmith "
                 "or Herbalist Sela in the Valenholm Apothecary and show it to them." % items[-1].key)


def _artisan_offer(char, who):
    char.db.quest_artisan_status = "active"
    char.db.quest_artisan_crafted = bool(crafted_items(char))
    if who == "torin":
        intro = ("Forgemaster Torin sets down his hammer. \"So you want to learn the worth of your own "
                 "hands,\" he rumbles. \"Here is my trial. Make something yourself. Buy an iron ingot and "
                 "a leather strip from me with 'buy iron ingot' and 'buy leather strip', then work them "
                 "at my forge with 'craft simple blade'. Or, if herbs suit you better, buy moonleaf from "
                 "Herbalist Sela and craft a healing salve at her mortar.\"")
    else:
        intro = ("Herbalist Sela sets down her pestle. \"Every healer begins with a single salve,\" she "
                 "says gently. \"Here is my trial. Buy two bundles of moonleaf herbs from me with 'buy "
                 "moonleaf herbs', then grind them in the mortar with 'craft healing salve'. Or, if the "
                 "forge calls to you, Forgemaster Torin will gladly see you craft a simple blade.\"")
    tail = "\n\"Bring your work back to either of us, and you will be rewarded as a true artisan.\""
    note = "\n(Quest started: %s. Type 'quests' to review your progress.)" % ARTISAN_NAME
    if char.db.quest_artisan_crafted:
        note += "\n[Quest] You already carry crafted work. Speak with us again to present it."
    return intro + tail + note


def talk_artisan(char, who, topic=""):
    st = artisan_status(char)
    name = "Forgemaster Torin" if who == "torin" else "Herbalist Sela"
    if st is None:
        if topic in ("quest", "trial", "work", "task", "artisan"):
            return _artisan_offer(char, who)
        if who == "torin":
            return ("Forgemaster Torin runs a thumb along the edge of a cooling blade. \"Good steel wants "
                    "patience,\" he says. \"Iron and leather, a hot forge and a steady hammer, that is all "
                    "a simple blade asks. I sell ingots and leather strips, and the forge is free to use.\"\n"
                    "He glances at you. \"If you want to prove your craft, ask me about the artisan's trial.\"")
        return ("Herbalist Sela smiles over her mortar. \"Moonleaf is the heart of every healing salve,\" "
                "she says. \"Two bundles, ground fine, and you have something that closes a wound by "
                "morning.\" She lowers her voice. \"Some of my rarer roots once grew in the damp below the "
                "city, in the old cisterns. Strange things live down there now.\"\n"
                "\"If you wish to try your hand at the craft, ask me about the artisan's trial.\"")
    if st == "active":
        items = crafted_items(char)
        if items or char.attributes.get("quest_artisan_crafted"):
            char.db.quest_artisan_status = "complete"
            from world.quest_tp import award_quest
            award_quest(char, "city_artisan_trial", "minor")
            grant_silver(char, 20)
            ups = grant_xp(char, 100)
            compass = make_reward(char, "compass")
            shown = items[0].key if items else (char.attributes.get("quest_artisan_item") or "your crafted work")
            lines = ["%s examines %s closely, turning it in the light." % (name, shown),
                     "\"Well made,\" %s says with genuine approval. \"You have the patience of an artisan. "
                     "Take this compass, crafted by my own hands. May it always guide you home.\"" % name,
                     "%s gives you 20 silver coins and %s, which weighs about %g kg."
                     % (name, compass.key, compass.db.weight),
                     "(Quest complete: %s. You receive 20 silver coins, 100 XP and %s. Wear it with "
                     "'wear compass'.)" % (ARTISAN_NAME, compass.key)]
            lines.extend(ups)
            return "\n".join(lines)
        return ("%s looks at your empty hands. \"The trial is not done,\" %s. \"Craft a simple blade "
                "at the forge, or a healing salve at the mortar, then bring it back to me.\" Type 'recipes' "
                "to see what each recipe needs." % (name, "he says" if who == "torin" else "she says"))
    return ("%s greets you warmly. \"The artisan who passed my trial,\" %s. \"Keep making things "
            "with your own hands. That is how mastery begins.\"" % (name, "he says" if who == "torin" else "she says"))


# ------------------------------------------------------------------ quest 4
CISTERNS_NAME = "The Sunken Cisterns"


def cisterns_status(char):
    return char.attributes.get("quest_cisterns_status")


def signets(char):
    return [o for o in char.contents if o.attributes.get("quest_trophy") == "cisterns"]


def talk_aldric(char, topic=""):
    st = cisterns_status(char)
    if topic in ("blessing", "bless", "blessings"):
        return "Prelate Aldric smiles serenely. \"Kneel if you wish, and type bless to receive the blessing of the Cathedral.\""
    if st is None:
        if topic in ("quest", "cisterns", "cistern", "task", "warden", "help"):
            char.db.quest_cisterns_status = "active"
            char.db.quest_cisterns_boss = False
            return ("Prelate Aldric's serene expression grows grave. \"Long ago the Cathedral kept the "
                    "waters of Valenholm pure, and the cisterns beneath the city were guarded by a bronze "
                    "warden. Something has gone wrong below. The guardian, Vaelgor, has tarnished in body "
                    "and spirit, and foul things breed in the flooded halls.\"\n"
                    "\"Descend through the old iron grate in Tidebell Square, go down into the Sunken "
                    "Cisterns, and defeat Vaelgor, the Tarnished Warden. Bring me his signet, the seal of "
                    "the cistern keepers, as proof that the waters may rest.\"\n"
                    "(Quest started: %s. Type 'quests' to review your progress.)" % CISTERNS_NAME)
        return ("Prelate Aldric bows his head in welcome. \"Peace be upon you in the sanctuary of "
                "Valenholm,\" he says softly. \"Here the weary may rest, and the faithful may ask for a "
                "blessing. Type bless, if you wish it.\"\n"
                "He glances toward the floor, as if listening to water far below. \"If you are brave and "
                "seek a worthy task, ask me about the cisterns.\"")
    if st == "active":
        held = signets(char)
        if held:
            for s in held:
                s.delete()
            char.db.quest_cisterns_status = "complete"
            from world.quest_tp import award_quest
            award_quest(char, "city_sunken_cisterns", "standard")
            grant_silver(char, 60)
            ups = grant_xp(char, 300)
            blade = make_reward(char, "dawnbreaker")
            lines = ["Prelate Aldric receives the tarnished warden's signet with both hands and studies "
                     "the seal of the tower and the three waves.",
                     "\"Vaelgor is at rest, and the waters of Valenholm may flow clean again,\" he says. "
                     "\"You have gone where few dare to go, and returned. The Cathedral will not forget.\"",
                     "He lifts a shortblade wrapped in white cloth from the altar and places it in your "
                     "hands, then counts 60 silver coins into your purse. The blade weighs about %g kg."
                     % blade.db.weight,
                     "(Quest complete: %s. You receive 60 silver coins, 300 XP and %s. Wield it with "
                     "'wield dawnbreaker'.)" % (CISTERNS_NAME, blade.key)]
            lines.extend(ups)
            return "\n".join(lines)
        return ("Prelate Aldric regards you with quiet hope. \"The iron grate in Tidebell Square leads "
                "down to the Sunken Cisterns,\" he says. \"Defeat Vaelgor, the Tarnished Warden, in the "
                "deepest reservoir, and bring me his signet.\"")
    return ("Prelate Aldric greets you with a warm smile. \"Welcome back, champion of the sanctuary. "
            "The cisterns are quiet now, thanks to you.\"")


# ------------------------------------------------------------------ flavour folk
def talk_bram(char, topic=""):
    return ("Merchant Bram leans on his counter with a grin. \"Welcome to the General Store, where we "
            "stock everything from rope to moonleaf,\" he says. \"Type list to see my wares, and I pay "
            "fair silver for spare goods.\"\n"
            "He lowers his voice. \"Street rumours, you ask? The Watch is paying a bounty on the beasts "
            "prowling the streets. Speak with the Watchman outside the Adventurers' Guild. And the "
            "smith, Torin, is looking for someone to take his artisan's trial.\"")


def talk_vesper(char, topic=""):
    return ("Broker Vesper sets down the tarnished locket and studies you through the jeweller's lens. "
            "\"Everything has a price, and most things have a story,\" Vesper says softly. \"I appraise "
            "and buy almost anything. Type list to see what I sell.\"\n"
            "Vesper taps the counter. \"A diver once pawned a bronze seal marked with a tower and three "
            "waves. He swore it came from the Sunken Cisterns beneath Tidebell Square, and that a "
            "tarnished warden still guards the deepest reservoir. Prelate Aldric at the Cathedral would "
            "know more.\"")


def talk_orla(char, topic=""):
    return ("Innkeeper Orla slides a foaming tankard aside and beams at you. \"Welcome to the Drowned "
            "Dragon, love. Sit by the hearth and rest your feet,\" she says.\n"
            "She leans closer, delighted to share gossip. \"The Watchman by the guild is paying silver "
            "for every street beast slain, three for a full bounty. And old Aldric at the Cathedral has "
            "been asking after brave souls willing to go down the grate in Tidebell Square, into the "
            "Sunken Cisterns. Something old and bronze stirs down there, they say.\"")


def talk_other_watchman(char, topic=""):
    return ("The Watchman turns its hooded gaze upon you. \"Keep the peace, adventurer,\" it says in a "
            "voice like wind over stone. \"If you seek the street bounty, speak with the Watchman posted "
            "on Longship Row before the Adventurers' Guild.\"")


HANDLERS = {
    "watchman": talk_watchman,
    "torin": lambda c, t: talk_artisan(c, "torin", t),
    "sela": lambda c, t: talk_artisan(c, "sela", t),
    "aldric": talk_aldric,
    "bram": talk_bram,
    "vesper": talk_vesper,
    "orla": talk_orla,
}


def handle_talk(char, target, topic=""):
    """Return reply text if target is a venue NPC, else None."""
    role = role_of(target)
    if role in HANDLERS:
        return HANDLERS[role](char, (topic or "").strip().lower())
    try:
        kind = target.attributes.get("illium_kind")
        if kind in ("watchman", "guard") and target.tags.has(category="illium_id"):
            return talk_other_watchman(char, topic)
    except Exception:
        pass
    return None


# ------------------------------------------------------------------ journal
def _mark(done):
    return "x" if done else " "


def quest_lines(char):
    lines = []
    st = bounty_status(char)
    lines.append("")
    if st is None:
        lines.append("%s: not started. Speak with the Watchman on Longship Row before the Adventurers' "
                     "Guild ('talk watchman')." % BOUNTY_NAME)
    else:
        lines.append("%s: %s" % (BOUNTY_NAME, "completed" if st == "complete" else "active"))
        k = min(BOUNTY_GOAL, bounty_kills(char))
        lines.append("  [%s] Slay 3 town monsters in Valenholm (%d of 3)" % (_mark(k >= BOUNTY_GOAL or st == "complete"), k))
        lines.append("  [%s] Return to the Watchman on Longship Row before the guild" % _mark(st == "complete"))
        lines.append("  Reward: 25 silver coins, 120 XP and a watchman's woven grey cloak.")

    st = artisan_status(char)
    lines.append("")
    if st is None:
        lines.append("%s: not started. Ask Forgemaster Torin (Valenholm Blacksmith) or Herbalist Sela "
                     "(Valenholm Apothecary) about the artisan's trial." % ARTISAN_NAME)
    else:
        lines.append("%s: %s" % (ARTISAN_NAME, "completed" if st == "complete" else "active"))
        crafted = st == "complete" or bool(char.attributes.get("quest_artisan_crafted")) or bool(crafted_items(char))
        lines.append("  [%s] Craft a simple blade or a healing salve" % _mark(crafted))
        lines.append("  [%s] Show your work to Forgemaster Torin or Herbalist Sela" % _mark(st == "complete"))
        lines.append("  Reward: 20 silver coins, 100 XP and an artisan's brass compass.")

    st = cisterns_status(char)
    lines.append("")
    if st is None:
        lines.append("%s: not started. Ask Prelate Aldric in the Cathedral of Valenholm about the "
                     "cisterns." % CISTERNS_NAME)
    else:
        lines.append("%s: %s" % (CISTERNS_NAME, "completed" if st == "complete" else "active"))
        has_sig = bool(signets(char))
        lines.append("  [%s] Descend into the Sunken Cisterns through the grate in Tidebell Square"
                     % _mark(st == "complete" or has_sig or char.attributes.get("quest_cisterns_boss")))
        lines.append("  [%s] Defeat Vaelgor, the Tarnished Warden" % _mark(st == "complete" or has_sig or char.attributes.get("quest_cisterns_boss")))
        lines.append("  [%s] Carry the tarnished warden's signet to Prelate Aldric" % _mark(st == "complete"))
        lines.append("  Reward: 60 silver coins, 300 XP and Dawnbreaker Shortblade.")
    return lines
