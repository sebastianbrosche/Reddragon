"""
World lore of HOLM: opt-in lore for players who dig.

Everything here is opt-in. Nothing is broadcast and nothing is ambient.
Players meet the lore through:

  lore                      list the lore topics
  lore <topic>              read one short entry (race, island, guild, flood...)
  look <lore plaque|book>   read a lore plaque or book in a library or temple
  read <lore plaque|book>   the same
  ask <npc> about <topic>   a few NPCs answer lore questions
  look <item|npc|room>      a short origin line on notable gear, and a one or
                            two sentence hook on a few key rooms and NPCs

The full background lives in /workspace/holm_research/lore/lore_bible.md.
Names follow the HOLM names.

No em dashes or en dashes.
"""

LORE_TAG_CATEGORY = "holm_lore"

# topic: (title, aliases, lines)
ENTRIES = {
    "flood": ("The Great Flood", ["great flood", "submersion", "tidewright"], [
        "Every seven days and eight hours the three moons line up and the sea covers the holms for about five minutes.",
        "The songs say the Tidewright, asleep under the world, breathes in, and the sea rises with the breath. It resets grown monsters, restocks shops and seats a new ruler.",
    ]),
    "origin": ("The First Shore", ["sundering", "first shore", "origin"], [
        "Once there was one land, the First Shore. Its peoples dug down to the Tidewright's sleep. It did not wake. It turned over.",
        "The land broke into the holms, each keeping its own peoples. Three stones thrown up became the three moons.",
    ]),
    "moons": ("The Three Moons", ["moon", "three moons"], [
        "The Silver Moon rules time and mana, the Crimson Moon blood and battle, the Umbral Moon eclipses and silence.",
        "When they line up, the Great Flood comes. When Silver and Crimson stand opposite, old drowned roads appear.",
    ]),
    "gnosis": ("Gnosis", ["starter island"], [
        "Gnosis was a school island of the First Shore, where the children of every people learned together.",
        "Nobody rules it. Its guides keep the monsters small, and there are no equipment bosses here. Gnosis wants its students to leave.",
    ]),
    "valenholm": ("Valenholm", ["aethelgard", "valenholm isle", "main island", "illium"], [
        "Survivors of many peoples washed ashore on Aethelgard and built Valenholm, a harbour city among the saltpines.",
        "Old Reddragon, drowned early, lies in ruins nearby. The throne changes hands after each Flood.",
    ]),
    "verdant_holm": ("Verdant Holm", ["verdant", "emerald", "emerald isle"], [
        "Verdant Holm was the garden of the First Shore, and it stayed green. The ogres who tended its kitchens built Ogre Town in the middle of the island.",
        "Around them live bugbears, kobolds, minotaurs, hags and storybook knights. The ogre clans are ruled by clan mothers, and two clans have feuded for generations.",
    ]),
    "mistveil": ("Mistveil Isle", ["misty islands", "misty island", "mists"], [
        "Mistveil is wrapped in fog. It was the deep forest of the First Shore, and it is the only home of the elves.",
        "The elves say the fog is the breath of the old forest, and that it keeps strangers out. Dwarves, paladins, mist mages and pirates share the island with them, uneasily.",
    ]),
    "gloomhollow": ("Gloomhollow Isle", ["dark caverns", "gloomhollow isle"], [
        "Gloomhollow is more cave than island. It was the deep roots of the First Shore, where the diggers went furthest.",
        "Demons came up from below and dragons came to sleep in the warm dark beside them. They do not like each other, but they share the heat. Kobolds, orcs, drow and gnolls live between them.",
    ]),
    "ravenmoor": ("Ravenmoor", [], [
        "Ravenmoor was the burial land of the First Shore. Some of its buried kings did not stay buried.",
        "Vampires rule from the Castle of the Night Count, and the human lords of Ravenmoor City pay them quiet tribute. Mindflayers keep a city beneath the moors, and giants sleep in the Valley of Giants.",
    ]),
    "frostmere": ("Frostmere", [], [
        "Frostmere was the high cold of the First Shore. Cracks opened under its ice and fire came up through them, which is why it holds both tundra and the Nine Rings of Fire.",
        "The Elven Camp here belongs to the Winterleaf exiles, banished from Mistveil.",
    ]),
    "highmarch": ("Highmarch", [], [
        "Highmarch was the horse land of the First Shore. Aquilonia, ruled from Tarantia, claims to be the oldest human kingdom. Valenholm disputes this, loudly.",
        "Kozaki raiders hold a desert fortress, lizardmen keep their temple, and trolls collect tolls on the mountainside.",
    ]),
    "sunward_cape": ("Sunward Cape", ["sunward"], [
        "Sunward Cape was a trading coast. Its greatest port, Heracleion, sank in an early flood and stayed sunk.",
        "Merchants run the docks and the Smiles Hotel. The Littlefolk Tribe keeps the hills, and the dead keep the catacombs.",
    ]),
    "twinned_holms": ("The Twinned Holms", ["twin holms", "twinned"], [
        "The Twinned Holms were one island until a flood split them. In the channel between them the merfolk built Seahorse City.",
        "Hefnoin City runs on trade and gambling. The Prison Isle holds the realm's worst. The chromatic dragons nearby are exiles.",
    ]),
    "greymoor": ("The Greymoor Isles", ["greymoor isles", "sombre"], [
        "The Greymoor Isles were the mountain roots of the First Shore. The dwarves dug here before the Sundering, and they stayed.",
        "Dwarf clans hold Greymoor City. Above it floats the Kingdom of Icarus, whose people look down on everyone, literally.",
    ]),
    "whimsey": ("Whimsey Isle", ["oddworld"], [
        "Whimsey Isle was the dreaming place of the First Shore. After the Sundering the dreams did not stop, and the island never quite woke up.",
        "Demons rent rooms at the Demon Motel. The Living Chessboard plays itself.",
    ]),
    "madesco": ("Madesco", ["sunken causeway", "drowned city"], [
        "Madesco was a city of the First Shore that sank in the Sundering and never rose.",
        "Its mayor governs the drowned streets and wants the surface to remember them. The whale king rules the deep water around. The drowned lands are said to be waiting.",
    ]),
    "far_shards": ("The Far Shards", ["outer islands", "wyrmspire"], [
        "Ironcoast, Ashenreach, Stormveil, the Obsidian Expanse and Shattered Wyrmspire are pieces of the First Shore that drifted furthest, toward the edge of the sleeper's breath.",
        "Further away means harder foes. Tiamat, the eldest dragon, waits on Wyrmspire.",
    ]),
    "elves": ("Elves", ["elf"], [
        "Elves live only on the Misty Islands, in the Elven Forest of Mistveil. They want the fog kept and strangers out.",
        "The Winterleaf exiles on Frostmere were banished after a quarrel that has lasted three hundred years.",
    ]),
    "ogres": ("Ogres", ["ogre", "ogre town"], [
        "Ogres live in Ogre Town on Verdant Holm, loud, hungry and loyal to clan.",
        "The Ashkettle and Redknuckle clans feud over the old cooking pits. Losing clans send young warriors out, which is why ogre outposts appear beyond Ogre Town.",
    ]),
    "demons": ("Demons", ["demon"], [
        "Demons are dense in the Dark Caverns of Gloomhollow and want a way up into the light.",
        "Demons elsewhere came through rift leaks, cracks under the ice of Frostmere, or on holiday to Whimsey. Imps are small demons pushed out, and wander everywhere.",
    ]),
    "dragons": ("Dragons", ["dragon"], [
        "Dragons live in the Dark Caverns, sleeping in the warm dark and taking tribute for the Dragon Lord.",
        "Dragons elsewhere are exiles or refugees: the crystal dragon hiding on Aethelgard, the chromatic brood that refused tribute, and Tiamat on the far edge.",
    ]),
    "dwarves": ("Dwarves", ["dwarf"], [
        "Dwarves come from the Greymoor Isles, the mountain roots of the First Shore. They are smiths and miners who keep grudges written in stone.",
        "The Dwarven Village on Mistveil is a colony sent to trade iron for elf wood. The dwarves stayed.",
    ]),
    "drow": ("Drow", [], [
        "Drow are dark elves who followed the diggers down and stayed in the deep places of Gloomhollow. They heal only in darkness.",
        "They want to hold the deep against the demons, and one day return to the surface on their own terms.",
    ]),
    "goblins": ("Goblins", ["goblin"], [
        "Goblins live in the Goblin Mounds on Aethelgard. They are scrap fighters and collectors of shiny rubbish.",
        "They want to be left alone to dig, and to be respected a little. They despise kobolds and are despised by dwarves.",
    ]),
    "kobolds": ("Kobolds", ["kobold"], [
        "Kobolds come from the Kobold Cave of Gloomhollow, where they serve the dragons and hope to be spared.",
        "Kobolds follow dragons. The Kobold Warren on Aethelgard serves the crystal dragon. The Emerald Kobold Village has no dragon now, and is looking for one.",
    ]),
    "orcs": ("Orcs", ["orc"], [
        "Orcs come from Dismal Fort on Gloomhollow. They are soldiers who are proud of scars.",
        "The orcs of the Orc Mine on Ravenmoor are exiles, driven out after a failed revolt against the fort's chief. They dig for the Ravenmoor lords and plan to return.",
    ]),
    "trolls": ("Trolls", ["troll"], [
        "Trolls come from the Troll Mountainside on Highmarch. They are slow, tough and fond of bridges and tolls.",
        "The stone trolls of the Stone Troll Cave on Aethelgard were carried there on a raft of flood debris long ago, and stayed.",
    ]),
    "vampires": ("Vampires", ["vampire"], [
        "Vampires live on Ravenmoor, around the Castle of the Night Count. They are elegant, cruel and patient.",
        "They want to rule Ravenmoor openly one day. Dawnweaver priests and paladins stand against them, as does sunlight.",
    ]),
    "humans": ("Humans", ["human"], [
        "Humans are the majority in Valenholm and hold kingdoms on Highmarch. They are adaptable, short lived and busy, and they rename their cities often.",
        "They want trade, rule and expansion.",
    ]),
    "everywhere": ("The Everywhere Creatures", ["seagulls", "rats", "imps", "pigeons"], [
        "Seagulls, pigeons, imps and rats live on every island.",
        "Seagulls follow the ferries and fishing boats. Pigeons descend from the message birds of the First Shore. Imps are small demons pushed out of the Dark Caverns. Rats came ashore from ships and from the drowned storehouses after every Flood.",
    ]),
    "cockroaches": ("The Cockroach Cleanup Trade", ["cockroach", "roaches", "roach", "cleanup crew"], [
        "Cockroaches followed the trading ships to every island, hiding in sacks of grain and ships' biscuit.",
        "Now they run the cleanup trade. When a slain creature is left lying about, they come out to eat it and leave its belongings on the ground. Wary ones watch from behind the walls when too many of their crew are squashed.",
    ]),
    "guilds": ("The Seven Guilds", ["guild"], [
        "Seven base guilds stand open: Way of Steel, Mage, Ashen Fist, Heathen, Dawnweaver, Druid and Wayfarer.",
        "Each began for a reason after the Sundering: to guard, to study, to heal, to bargain, to keep the wild, or to walk the roads. Each has branches, and some branches keep their masters hidden.",
    ]),
    "way_of_steel": ("Way of Steel", ["steel"], [
        "The Way of Steel began as the harbour guard of Reddragon and survived its fall.",
        "Its branch is the Paladin, who adds oaths and holy arts. Some paladins secretly honour more than one god.",
    ]),
    "mage": ("Mage", ["mages"], [
        "Mages study at the Mage School and the Evoker Tower in Valenholm. They watch the moons, because the moons pull on mana.",
        "The Elemental branch shapes fire, water, air and earth. Mist Mages, who wear no equipment, hide in the Foggy Valley.",
    ]),
    "ashen_fist": ("Ashen Fist", ["ashen"], [
        "The Ashen Fist trains unarmed fighters and knife fighters, in the tradition of the Temple of the Dragon Masters on Mistveil.",
        "Its branch is the Nightblade. The Order of the Trap Assassin is a secret path.",
    ]),
    "heathen": ("Heathen", ["heathens"], [
        "Heathens walk the path without gods. They draw power from bargains, blood and the dead.",
        "Its branches are the Necromancer, the Witch and the Unraveler. The Bloodmancer is a secret path.",
    ]),
    "necromancer": ("Necromancer", ["necromancers"], [
        "The Necromancer is a Heathen branch, and the most expensive guild to train. It is also the hardest to play.",
        "A Necromancer fights through minions. One minion needs light upkeep. A full horde costs steeply more, and with the Witch path deals the most damage in the world. A summoned golem tanks for a solo Necromancer, never for a party.",
    ]),
    "dawnweaver": ("Dawnweaver", ["dawnweavers"], [
        "Dawnweavers are healers and keepers of light, based in the Cathedral of Valenholm.",
        "Their branch is the Abjurer, who raises shields. Dawnweavers stand against the vampires of Ravenmoor.",
    ]),
    "druid": ("Druid", ["druids"], [
        "Druids keep the wild, based in the Druid's Grove near Valenholm.",
        "The Shapeshifter branch earns each beast form by beating a spirit beast. The Thornblade branch fights with leaf blade and root staff. The Dragon Lord is a secret Druid path in Gloomhollow.",
    ]),
    "wayfarer": ("Wayfarer", ["wayfarers"], [
        "Wayfarers began as nimble acrobats who walked the roads between the holms.",
        "The Bard branch sings long songs and brews drinks that shops will buy. The Cosmologist branch enchants items and sets lodestones for travel.",
    ]),
    "ascendancy": ("The Ruler Ascendancy", ["ruler", "rulers", "throne"], [
        "After each Great Flood a new ruler takes the throne of Valenholm. Fifteen kinds have sat there, from tyrant to dog lover.",
        "The myth says the Tidewright chooses. In truth nobles, guilds and merchants bargain through the flood.",
    ]),
    "vikings": ("The Viking Raiders", ["viking", "raiders", "longships"], [
        "Viking raiders come from the far cold seas in longships. They land at coastal towns and push for the town hall.",
        "Their own shores are poor, and the Flood takes their harvests. You may defend the town or join the raid. Defenders who wipe out the warband earn Norse warrior gear.",
    ]),
    "gods": ("The Gods", ["pantheon"], [
        "The major gods are Solarius of dawn and oaths, Vaelora of mercy and healing, and Khorvath of war and the forge.",
        "The small gods are Nyxara of lost secrets, Pippin of gutter luck and Vexis of decay. The gods believe they rule. The Tidewright does not notice them.",
    ]),
    "gear": ("Old Gear", ["equipment", "dharan", "gear sets"], [
        "Much gear predates the Sundering or came up with the Flood.",
        "Lost Relics of Valenholm are Reddragon treasure. Lava mage gear comes from Ashenreach.",
        "The INT and WIS caster regalia belonged to old masters, scattered across many floods.",
    ]),
    "events": ("World Events", ["golden rain", "lottery"], [
        "Now and then the moons pull oddly.",
        "Golden Rain drops gold washed from the drowned storehouses over the city. A Stat Surge is a breath of the Tidewright. In Skill Reversal the world briefly forgets and remembers what people learned. The city runs lotteries to keep spirits up between floods.",
    ]),
}


def _add_god_lore():
    try:
        from world.god_worship import lore_entries

        ENTRIES.update(lore_entries())
    except Exception:
        pass


_add_god_lore()

GROUPS = [
    ("World", ["flood", "origin", "moons", "ascendancy", "gods", "events", "vikings"]),
    ("Islands", ["gnosis", "valenholm", "verdant_holm", "mistveil", "gloomhollow",
                 "ravenmoor", "frostmere", "highmarch", "sunward_cape",
                 "twinned_holms", "greymoor", "whimsey", "madesco", "far_shards"]),
    ("Races", ["elves", "ogres", "demons", "dragons", "dwarves", "drow", "goblins",
               "kobolds", "orcs", "trolls", "vampires", "humans", "everywhere",
               "cockroaches"]),
    ("Guilds", ["guilds", "way_of_steel", "mage", "ashen_fist", "heathen",
                "necromancer", "dawnweaver", "druid", "wayfarer"]),
    ("Things", ["gear"]),
]


def _norm(text):
    return " ".join(str(text or "").lower().replace("_", " ").replace("'", "").split())


def find_topic(text):
    """Return the topic key for a query, or None."""
    q = _norm(text)
    if not q:
        return None
    for key, (title, aliases, _lines) in ENTRIES.items():
        names = [_norm(key), _norm(title)] + [_norm(a) for a in aliases]
        if q in names:
            return key
    # prefix match, if unique
    hits = []
    for key, (title, aliases, _lines) in ENTRIES.items():
        names = [_norm(key), _norm(title)] + [_norm(a) for a in aliases]
        if any(n.startswith(q) for n in names):
            hits.append(key)
    if len(set(hits)) == 1:
        return hits[0]
    # contains match on any word, if unique
    hits = []
    for key, (title, aliases, _lines) in ENTRIES.items():
        names = [_norm(key), _norm(title)] + [_norm(a) for a in aliases]
        if any(q in n for n in names):
            hits.append(key)
    if len(set(hits)) == 1:
        return hits[0]
    return None


def _wrap(text, width=38):
    import textwrap
    return textwrap.wrap(text, width) or [""]


def render_entry(key):
    title, _aliases, paras = ENTRIES[key]
    out = [title]
    for p in paras:
        out.append("")
        out.extend(_wrap(p))
    return "\n".join(out)


def render_index():
    out = ["Lore of HOLM", "", "Type lore <topic> to read one.", ""]
    for group, keys in GROUPS:
        out.append("%s:" % group)
        names = [ENTRIES[k][0] for k in keys]
        line = "  "
        for n in names:
            piece = n + ", "
            if len(line) + len(piece) > 38 and line.strip():
                out.append(line.rstrip(", "))
                line = "  "
            line += piece
        if line.strip():
            out.append(line.rstrip(", "))
        out.append("")
    out.append("Lore is also found on plaques and in")
    out.append("books, and by asking some people.")
    return "\n".join(out)


def help_dict():
    return {
        "key": "lore",
        "aliases": ["world lore", "lore topics"],
        "category": "General",
        "text": (
            "The world of HOLM has a history, and everything in it is somewhere for a reason.\n\n"
            "  lore                 list the lore topics\n"
            "  lore <topic>         read about a race, island, guild, the Flood and more\n\n"
            "Lore is opt-in. You can also find it by looking at lore plaques and books "
            "in the Cathedral, the Gallery of Kin and the Cartographers' Guild, by asking "
            "some people about a topic (ask <person> about <topic>), and by looking "
            "closely at old gear, which sometimes tells where it came from.\n\n"
            "Examples: lore flood, lore elves, lore ogres, lore necromancer."
        ),
    }


# ---------------------------------------------------------------------------
# Lore plaques and books placed in libraries and temples.
# Each: key, aliases, room tag (category, key), room name fallback, topics.
# ---------------------------------------------------------------------------

PLACEMENTS = [
    {
        "id": "cathedral_flood_plaque",
        "key": "a worn stone plaque of the Flood",
        "aliases": ["lore plaque", "flood plaque", "plaque of the flood", "stone plaque"],
        "room_tags": [("landmark_ca", "illium_id")],
        "room_names": ["Cathedral of Valenholm"],
        "desc": "A worn stone plaque set beside the altar. Its letters are cut deep, as if the carver feared the water might wash them away. Type read lore plaque.",
        "topics": ["flood", "origin"],
    },
    {
        "id": "race_museum_book",
        "key": "a leather-bound book of peoples",
        "aliases": ["lore book", "book of peoples", "peoples book", "book"],
        "room_tags": [("landmark_rm", "illium_id")],
        "room_names": ["Gallery of Kin"],
        "desc": "A heavy book chained to a reading stand. Its pages list the peoples of the holms and where each one lives. Type read lore book.",
        "topics": ["elves", "ogres", "demons", "dragons", "everywhere"],
    },
    {
        "id": "cartographers_chart",
        "key": "a salt-stained chart of the holms",
        "aliases": ["lore chart", "chart of the holms", "chart"],
        "room_tags": [("cartographers' guild", "guild_hall")],
        "room_names": ["Cartographers' Guild"],
        "desc": "A salt-stained chart pinned to a drafting table. Notes in the margins explain why each island lies where it does. Type read lore chart.",
        "topics": ["moons", "valenholm", "madesco", "far_shards"],
    },
    {
        "id": "hall_of_races_plaque",
        "key": "a bronze lore plaque",
        "aliases": ["lore plaque", "bronze plaque"],
        "room_tags": [("hall_of_races", "holm_id")],
        "room_names": ["Hall of Races"],
        "desc": "A bronze plaque beneath the statues. It tells how the Sundering left each people on its own island. Type read lore plaque.",
        "topics": ["origin", "elves", "ogres"],
    },
]


def _find_room(place):
    from evennia.objects.models import ObjectDB
    for cat_key, cat in place.get("room_tags", []):
        rooms = list(ObjectDB.objects.get_by_tag(key=cat_key, category=cat))
        rooms = [r for r in rooms if r.location is None and r.destination is None]
        if rooms:
            return rooms[0]
    for name in place.get("room_names", []):
        rooms = [r for r in ObjectDB.objects.filter(db_key__iexact=name)
                 if r.location is None and r.destination is None]
        if rooms:
            return rooms[0]
    return None


def ensure_lore_objects():
    """Place lore plaques and books once. Safe to call on every start."""
    from evennia.objects.models import ObjectDB
    from evennia.utils.create import create_object
    placed = []
    for place in PLACEMENTS:
        if ObjectDB.objects.get_by_tag(key=place["id"], category=LORE_TAG_CATEGORY):
            continue
        room = _find_room(place)
        if room is None:
            continue
        obj = create_object(
            "typeclasses.objects.Object",
            key=place["key"],
            location=room,
            home=room,
            aliases=place["aliases"],
            tags=[(place["id"], LORE_TAG_CATEGORY)],
        )
        obj.db.desc = place["desc"]
        obj.db.lore_topics = list(place["topics"])
        obj.locks.add("get:false();puppet:false()")
        placed.append(place["id"])
    return placed


def safe_setup():
    try:
        return ensure_lore_objects()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
        return []


def is_lore_object(obj):
    try:
        return bool(obj is not None and obj.tags.has(category=LORE_TAG_CATEGORY))
    except Exception:
        return False


def read_object_text(obj):
    topics = list(obj.attributes.get("lore_topics") or [])
    parts = [str(obj.db.desc or "").replace(" Type read", "").strip()]
    for t in topics:
        if t in ENTRIES:
            parts.append("")
            parts.append(render_entry(t))
    parts.append("")
    parts.append("Type lore for more topics.")
    return "\n".join(parts)


def find_lore_object_here(caller, query):
    """Find a lore plaque or book in the room matching the query."""
    room = getattr(caller, "location", None)
    if room is None:
        return None
    q = _norm(query).replace("the ", "", 1) if _norm(query).startswith("the ") else _norm(query)
    objs = [o for o in room.contents if is_lore_object(o)]
    if not objs:
        return None
    if not q:
        return objs[0] if len(objs) == 1 else None
    for o in objs:
        names = [_norm(o.key)] + [_norm(a) for a in o.aliases.all()]
        if any(q == n or q in n or n in q for n in names):
            return o
    return None


# ---------------------------------------------------------------------------
# NPC ask topics: ask <npc> about <lore topic>
# ---------------------------------------------------------------------------

NPC_TOPICS = {
    "maren vale": ["gnosis", "guilds", "valenholm"],
    "prelate aldric": ["flood", "origin", "gods", "dawnweaver"],
    "priest of the cathedral": ["flood", "gods", "origin"],
    "callen mere": ["flood", "moons", "madesco", "far_shards", "events"],
    "innkeeper orla": ["everywhere", "vikings", "flood", "events"],
    "broker vesper": ["gear", "valenholm"],
    "equipment trader": ["gear"],
    "enchanter of the mage guild": ["gear", "mage"],
    "watchman of valenholm": ["valenholm", "ascendancy", "vikings"],
    "city guard": ["ascendancy", "valenholm"],
    "aldric, ironbound master": ["way_of_steel", "guilds"],
    "veyra, arcane evoker master": ["mage", "guilds"],
    "kaelen, ashen fist master": ["ashen_fist", "guilds"],
    "elder heathen": ["heathen", "necromancer", "guilds"],
    "morvane, ossuary master": ["necromancer", "heathen"],
    "helena, dawnweaver master": ["dawnweaver", "guilds"],
    "fenris, shapeshifter master": ["druid", "guilds"],
    "elder wayfarer": ["wayfarer", "guilds"],
    "brannock": ["elves", "mistveil", "dwarves"],
    "mira the fog-pilot": ["gloomhollow", "dragons", "demons"],
}


def _npc_topics(npc):
    name = _norm(getattr(npc, "key", ""))
    for frag, topics in NPC_TOPICS.items():
        if _norm(frag) in name:
            return topics
    return None


def ask_reply(npc, topic):
    """Reply for 'ask <npc> about <topic>', or None to leave normal handling."""
    topics = _npc_topics(npc)
    if not topics:
        return None
    t = _norm(topic)
    changed = True
    while changed:
        changed = False
        for prep in ("about ", "of ", "lore ", "the lore of ", "the "):
            if t.startswith(prep):
                t = t[len(prep):]
                changed = True
    if t in ("", "lore", "history", "stories", "story"):
        names = ", ".join(ENTRIES[k][0] for k in topics)
        return "%s says, 'Ask me about %s.'" % (npc.key, names)
    key = find_topic(t)
    if key is None or key not in topics:
        return None
    return "%s tells you:\n\n%s" % (npc.key, render_entry(key))


def try_ask(caller, words, verb="ask"):
    """Handle 'ask <npc> about <lore topic>'. Returns True if handled."""
    if verb != "ask" or not words:
        return False
    low = [w.lower() for w in words]
    if "about" not in low and "lore" not in low:
        return False
    room = getattr(caller, "location", None)
    if room is None:
        return False
    people = [o for o in room.contents if o != caller and o.destination is None
              and _npc_topics(o)]
    if not people:
        return False
    text = " ".join(low)
    if text.startswith(("to ", "at ")):
        text = text.split(" ", 1)[1]
    for npc in people:
        name = _norm(npc.key)
        first = name.split(",")[0]
        cands = [name, first] + [_norm(a) for a in npc.aliases.all()]
        cands += [w for w in first.split() if len(w) > 3]
        for c in cands:
            if text == c or text.startswith(c + " "):
                reply = ask_reply(npc, text[len(c):].strip())
                if reply:
                    caller.msg(reply)
                    return True
                return False
    return False


# ---------------------------------------------------------------------------
# Look hooks: item origins, and short hooks on key rooms and NPCs.
# ---------------------------------------------------------------------------

GEAR_ORIGINS = [
    (("lost relics", "reddragon relic"), "It is one of the Lost Relics of Valenholm, treasure of old Reddragon."),
    (("lava mage",), "It was forged by the lava mages in the fires of Ashenreach."),
    (("viking", "norse"), "It is Norse warrior gear, taken from a Viking raider chief."),
    (("witch set", "witch's"), "It is part of the old Witch regalia."),
    (("black dragon bone staff", "red satin headband", "golden idol", "phoenix egg", "legendary focus crystal"),
     "It is part of the INT regalia of the old Evoker masters."),
    (("misletoe crown", "mistletoe crown", "cloak of reflections", "stone staff", "laurel wreath"),
     "It is part of the WIS regalia of the old Dawnweaver and Druid elders."),
    (("tiamat",), "It was cut from Tiamat, the eldest dragon of the far edge."),
    (("galadriel", "celeborn"), "It is an elf heirloom of the Elven Forest on Mistveil."),
    (("xillion",), "It was made in Xillion's Tower on the Twinned Holms."),
    (("mindflayer",), "It is a relic of the mindflayer cult beneath Ravenmoor."),
    (("driftwood",), "It washed up after a Great Flood."),
]

ROOM_HOOKS = [
    (("landmark_rm", "illium_id"), "Gallery of Kin",
     "The murals show each people on its own island, as the Sundering left them."),
    (("landmark_ca", "illium_id"), "Cathedral of",
     "The oldest carvings show the First Shore breaking apart under a rising sea."),
    (("cartographers' guild", "guild_hall"), "Cartographers' Guild",
     "The salt-stained maps are redrawn after every Great Flood."),
]

NPC_HOOKS = [
    ("prelate aldric", "He keeps the Cathedral's flood records, older than the city itself."),
    ("callen mere", "He believes the holms breathe, and redraws the coasts after every Flood."),
    ("morvane, ossuary master", "His training is the costliest in the world, and he sees no reason to apologise."),
]


def _is_room(obj):
    return obj is not None and obj.location is None and obj.destination is None


def look_suffix(looker, target):
    """Short opt-in lore line for look <target>, or ''."""
    if target is None:
        return ""
    if is_lore_object(target):
        return "Type read %s to read it." % ("lore plaque" if "plaque" in target.key else "lore book" if "book" in target.key else "lore chart")
    try:
        if _is_room(target):
            for (tk, tc), name, hook in ROOM_HOOKS:
                if target.tags.has(tk, category=tc) or str(target.key).startswith(name):
                    return hook
            return ""
        key = _norm(target.key)
        for frag, hook in NPC_HOOKS:
            if _norm(frag) in key:
                return hook
        if target.destination is not None:
            return ""
        cat = target.attributes.get("category")
        if cat in ("weapon", "armor") or target.attributes.get("slot"):
            for names, line in GEAR_ORIGINS:
                if any(n in key for n in names):
                    return line
    except Exception:
        return ""
    return ""
