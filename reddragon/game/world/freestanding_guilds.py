"""
Freestanding cross-order guilds and the Trap Assassin for HOLM.

Isolated module. Nothing here changes world.guilds or the command sets; an
integration pass wires it in later. The data follows the conventions of
world.guilds exactly:

  guild:   order, aliases, role, desc, skills, tree (tier, name, prereq, grants)
  ability: kind, origin, style, cost, power, desc (plus low/high, chant,
           flourish and aliases where they fit)

Every ability also carries max_pct (the mastery ceiling, 100 to match the
0 to 100 percent mastery in world.prestige) and requires (the freestanding
guild level needed before it can be trained).

Freestanding guilds sit beside a character's Alpha Order guild. They never
replace it. A character may hold one freestanding guild at a time.

  Cartographers' Guild   any Alpha Order guild
  Travelers' Guild       any Alpha Order guild (Islands of Myth style)
  Navigators' Guild      caster guilds only (Mage, Cleric, Cosmologist, Druid
                         and the other spellcasting guilds)
  Order of the Trap Assassin   a full guild under Order of Shadows
"""

try:
    from world import guilds as G
except Exception:  # pragma: no cover - allows standalone import checks
    G = None


FREESTANDING_ORDER = "Freestanding"

# Alpha Order guilds, mirrored from world.guilds so this module stays usable
# even if the roster import fails. Checked against world.guilds by the tests.
ALPHA_GUILD_ORDERS = {
    "Ironbound": "Order of Steel",
    "Ashen Fist": "Order of Steel",
    "Sylvan Warden": "Order of Steel",
    "Stormbinder": "Order of Matter",
    "Grovekeeper": "Order of Matter",
    "Shapeshifter": "Order of Matter",
    "Arcane Evoker": "Order of the Void",
    "Cosmologist": "Order of the Void",
    "Aegisweaver": "Order of the Protectors",
    "Paladin": "Order of the Protectors",
    "Dawnweaver": "Order of the Protectors",
    "Ossuary": "Order of Blood",
    "Inquisitor of Dusk": "Order of Blood",
    "Coven of Mind": "Order of Blood",
    "Gilded Troupe": "Order of Shadows",
    "Nightblade": "Order of Shadows",
}

# Caster guilds that may join the Navigators. Traditions named by Sebastian:
# Mage, Cleric, Cosmologist, Druid. The other spellcasting guilds are casters
# too, matching the Islands of Myth Navigator prerequisites (Abjurer,
# Elemental, Evoker, Inquisitor, Necromancer, Psychics, Weaver).
CASTER_TRADITIONS = {
    "Arcane Evoker": "Mage",
    "Stormbinder": "Mage",
    "Aegisweaver": "Mage",
    "Ossuary": "Mage",
    "Inquisitor of Dusk": "Mage",
    "Coven of Mind": "Mage",
    "Dawnweaver": "Cleric",
    "Paladin": "Cleric",
    "Cosmologist": "Cosmologist",
    "Grovekeeper": "Druid",
}
CASTER_GUILDS = list(CASTER_TRADITIONS.keys())

ANY_ALPHA = list(ALPHA_GUILD_ORDERS.keys())


def _alpha_orders():
    if G is None:
        return dict(ALPHA_GUILD_ORDERS)
    return {g: G.GUILDS[g]["order"] for g in G.PLAYABLE_GUILDS if g in G.GUILDS}


# ------------------------------------------------------------ guild roster
FREESTANDING_GUILDS = {
    "Cartographers' Guild": {
        "order": FREESTANDING_ORDER,
        "freestanding": True,
        "aliases": ["cartographers' guild", "cartographers guild", "cartographer", "cartographers", "cartography", "mapper"],
        "role": "Surveyors who chart shifting holms, find hidden doors, and sell the maps they draw.",
        "desc": (
            "The Cartographers keep a long hall above the Valenholm chart house, where salt-stained maps hang from "
            "the rafters on brass rods and the floor is chalked with coastlines that no longer match the sea. "
            "They believe the holms breathe. A cave that opened at low tide last reboot may be a wall of basalt "
            "the next, and a stair that led to a shrine may now end in black water. So the guild walks first and "
            "draws second, measuring doorways, counting steps, and listening for the hollow knock of a hidden "
            "passage behind old plaster. Any sworn member of the Six Alpha Orders may study here without leaving "
            "their own guild, and a good chart is worth more to a party than a sharp sword when the fog rolls in."
        ),
        "compatible_orders": "any",
        "compatible_guilds": list(ANY_ALPHA),
        "requirements": {
            "min_alpha_guild_level": 5,
            "alpha_guilds": list(ANY_ALPHA),
            "text": "5 levels in any Alpha Order guild.",
        },
        "max_levels": 20,
        "skills": [
            "survey", "sketch map", "detect secret doors", "read terrain", "sense shift",
            "counter navigate", "send scout", "chart island", "copy map", "sell map",
        ],
        "tree": [
            {"tier": 1, "name": "Apprentice Surveyor", "prereq": "5 levels in any Alpha Order guild",
             "grants": ["survey", "sketch map", "detect secret doors"]},
            {"tier": 2, "name": "Doorfinder", "prereq": "5 levels in Cartographers' Guild",
             "grants": ["read terrain"]},
            {"tier": 2, "name": "Fog Pilot", "prereq": "5 levels in Cartographers' Guild",
             "grants": ["counter navigate"]},
            {"tier": 2, "name": "Drift Reader", "prereq": "5 levels in Cartographers' Guild",
             "grants": ["sense shift"]},
            {"tier": 3, "name": "Scoutmaster", "prereq": "10 levels in Cartographers' Guild",
             "grants": ["send scout", "chart island"]},
            {"tier": 3, "name": "Chart Merchant", "prereq": "10 levels in Cartographers' Guild",
             "grants": ["copy map", "sell map"]},
            {"tier": 4, "name": "Master Cartographer", "prereq": "20 levels in Cartographers' Guild",
             "grants": ["chart island", "sell map"]},
        ],
    },
    "Travelers' Guild": {
        "order": FREESTANDING_ORDER,
        "freestanding": True,
        "aliases": ["travelers' guild", "travelers guild", "travellers' guild", "traveler", "traveller", "travelers", "travellers"],
        "role": "Wayfarers who pitch a soothing campfire, forage, cook, and read the trail in any weather.",
        "desc": (
            "The Travelers have no hall worth the name, only a ring of flat stones in a clearing where the smoke "
            "always smells of pine and salt fish. They are the old road people of the holms, the ones who know "
            "which berries swell after rain, which roots keep a fever down, and how to stack driftwood so a fire "
            "burns low and steady through a gale. Their gift is the campfire. When a Traveler lays the stones and "
            "strikes the flint, the glow settles over everyone resting nearby, and wounds close and spell strength "
            "returns faster than they would in any inn. Like the Travelers of the old Islands of Myth, they open "
            "their circle to any Alpha Order, and a party with a Traveler in it walks farther and comes home."
        ),
        "compatible_orders": "any",
        "compatible_guilds": list(ANY_ALPHA),
        "requirements": {
            "min_alpha_guild_level": 0,
            "alpha_guilds": list(ANY_ALPHA),
            "text": "None. Anyone may join at any level, beside their own guild.",
        },
        "max_levels": 10,
        "skills": [
            "light", "find firewood", "campfire", "forage", "herb gathering", "cook",
            "trail rations", "track", "camp lore", "forced march", "weather endurance", "haggle",
        ],
        "tree": [
            {"tier": 1, "name": "Traveler", "prereq": "None. Anyone may join at any level.",
             "grants": ["light", "find firewood", "campfire", "forage"]},
            {"tier": 2, "name": "Field Cook", "prereq": "3 levels in Travelers' Guild",
             "grants": ["cook", "herb gathering"]},
            {"tier": 2, "name": "Trail Reader", "prereq": "5 levels in Travelers' Guild",
             "grants": ["track", "trail rations"]},
            {"tier": 2, "name": "Storm Walker", "prereq": "7 levels in Travelers' Guild",
             "grants": ["forced march", "weather endurance", "camp lore"]},
            {"tier": 3, "name": "Master Traveler", "prereq": "10 levels in Travelers' Guild",
             "grants": ["autowalk"]},
        ],
    },
    "Navigators' Guild": {
        "order": FREESTANDING_ORDER,
        "freestanding": True,
        "aliases": ["navigators' guild", "navigators guild", "navigator", "navigators", "master navigator"],
        "role": "Caster wayfinders who anchor beacons, open portals between holms, and summon their party.",
        "desc": (
            "The Navigators meet where the tide caves breathe, in a hall of pale stone lit by lodestones that "
            "glow faintly toward true north. They are casters who learned that distance is only a habit of the "
            "world. A Navigator sets a beacon, a small knot of anchored light, and later steps back to it across "
            "open water. With enough study they weave shimmering portals from one holm to another, call their "
            "whole party to their side, and read the tidal rifts that open when the three moons pull the sea "
            "apart. Only those trained in the casting arts may join: the Mages, the Clerics, the Cosmologists, "
            "the Druids, and the other guilds that speak spells."
        ),
        "compatible_orders": "casters",
        "compatible_guilds": list(CASTER_GUILDS),
        "requirements": {
            "min_alpha_guild_level": 8,
            "alpha_guilds": list(CASTER_GUILDS),
            "text": "8 levels in a caster guild (Mage, Cleric, Cosmologist, Druid, or another spellcasting guild).",
        },
        "max_levels": 20,
        "skills": [
            "call beacon", "navigation stone", "shimmering portal", "guild portal", "summon",
            "party summon", "teleport", "word of recall", "read tidal rift",
        ],
        "tree": [
            {"tier": 1, "name": "Navigator", "prereq": "10 levels in a caster guild",
             "grants": ["call beacon", "navigation stone", "guild portal"]},
            {"tier": 2, "name": "Beacon Keeper", "prereq": "5 levels in Navigators' Guild",
             "grants": ["word of recall", "read tidal rift"]},
            {"tier": 2, "name": "Portal Weaver", "prereq": "5 levels in Navigators' Guild",
             "grants": ["shimmering portal", "summon"]},
            {"tier": 3, "name": "Master Navigator", "prereq": "10 levels in Navigators' Guild",
             "grants": ["party summon", "teleport"]},
            {"tier": 4, "name": "Rift Navigator", "prereq": "20 levels in Navigators' Guild",
             "grants": ["teleport", "read tidal rift"]},
        ],
    },
    "Order of the Trap Assassin": {
        "order": "Order of Shadows",
        "freestanding": False,
        "aliases": ["order of the trap assassin", "trap assassin", "trapassassin", "trapper", "assassin"],
        "role": "Shadow killers who rig rooms with blades, fire, and lightning, and turn narrow tunnels into killing grounds.",
        "desc": (
            "The Trap Assassins keep their workshop beneath a shuttered chandlery in the Valenholm back lanes, where "
            "the benches are scarred by springs and the air smells of lamp oil and hot brass. They do not meet an "
            "enemy in the open if they can help it. They study the ground, the width of a passage, the place where "
            "a stair narrows, and they leave something waiting there. A blade sentinel spins down a corridor. A "
            "wake of fire rolls along the floor. A lightning sentry spits arcs at whatever walks past, and a death "
            "sentry turns the fallen into a blast. In a wide square their traps are clever. In a tunnel barely "
            "wide enough for one body, where nothing can step aside, they are devastating."
        ),
        "compatible_orders": ["Order of Shadows"],
        "compatible_guilds": ["Order of the Trap Assassin"],
        "requirements": {
            "min_alpha_guild_level": 0,
            "alpha_guilds": [],
            "text": "Join at the Adventurers' Guild Entrance as a full Order of Shadows guild.",
        },
        "max_levels": 30,
        "skills": [
            "attack", "dodge", "caltrops", "tripwire", "blade sentinel", "wake of fire",
            "lightning sentry", "death sentry", "cloak of shadows", "burst of speed",
            "remote trigger", "disarm trap",
        ],
        "tree": [
            {"tier": 1, "name": "Trap Assassin", "prereq": "None",
             "grants": ["attack", "dodge", "caltrops", "tripwire", "blade sentinel"]},
            {"tier": 2, "name": "Fire Trapper", "prereq": "20 levels in Trap Assassin",
             "grants": ["wake of fire", "remote trigger"]},
            {"tier": 2, "name": "Storm Trapper", "prereq": "20 levels in Trap Assassin",
             "grants": ["lightning sentry", "burst of speed"]},
            {"tier": 2, "name": "Shadow Veil", "prereq": "20 levels in Trap Assassin",
             "grants": ["cloak of shadows", "disarm trap"]},
            {"tier": 3, "name": "Sentry Master", "prereq": "10 levels in two Tier 2 branches",
             "grants": ["death sentry"]},
            {"tier": 4, "name": "Grand Trapwright", "prereq": "10 Sentry Master + 10 in a Tier 2 branch",
             "grants": ["death sentry", "remote trigger"]},
        ],
    },
}

FREESTANDING_GUILD_ORDER = [
    "Cartographers' Guild",
    "Travelers' Guild",
    "Navigators' Guild",
    "Order of the Trap Assassin",
]


# ------------------------------------------------------------ abilities
def _skill(desc, requires, style="utility", power=1.0, aliases=None, max_pct=100, **extra):
    d = {"kind": "skill", "origin": "main", "style": style, "cost": 0, "power": power,
         "max_pct": max_pct, "requires": requires, "desc": desc}
    if aliases:
        d["aliases"] = aliases
    d.update(extra)
    return d


def _spell(desc, requires, cost, style="utility", chant="", flourish="", aliases=None, max_pct=100, **extra):
    d = {"kind": "spell", "origin": "main", "style": style, "cost": cost, "power": 1.0,
         "max_pct": max_pct, "requires": requires, "chant": chant, "flourish": flourish, "desc": desc}
    if aliases:
        d["aliases"] = aliases
    d.update(extra)
    return d


FREESTANDING_ABILITIES = {
    # ------------------------------------------------ Cartographers' Guild
    "survey": _skill(
        "Stand still and take the measure of the rooms around you, noting exits, slopes, and the width of each passage before you commit to a path. Use: survey.",
        {"guild": "Cartographers' Guild", "level": 1}, aliases=["survey area"]),
    "sketch map": _skill(
        "Draw the rooms you have surveyed onto a fresh chart in ink and charcoal. The chart records exits and landmarks, and it can be copied or sold. Use: sketch map.",
        {"guild": "Cartographers' Guild", "level": 1}, aliases=["sketch", "draw map"]),
    "detect secret doors": _skill(
        "Run your fingers along seams and listen for the hollow note behind stone. Reveals hidden doors and concealed passages in the room. Use: detect secret doors.",
        {"guild": "Cartographers' Guild", "level": 1}, aliases=["secret doors", "find secret door", "search doors"]),
    "read terrain": _skill(
        "Read bottlenecks, doorways, and narrow stairs for signs of traps, ambush, and unstable ground. Warns the party before anyone steps onto a rigged tile. Use: read terrain.",
        {"guild": "Cartographers' Guild", "level": 5}, aliases=["read ground"]),
    "sense shift": _skill(
        "Feel when a shifting area has changed since it was last charted, so an old map is marked stale instead of trusted blindly. Use: sense shift.",
        {"guild": "Cartographers' Guild", "level": 5}, aliases=["sense drift"]),
    "counter navigate": _skill(
        "Keep your bearings by touch, echo, and counted steps when fog, smoke, or darkness hides the way. Lets you move through masked rooms without losing direction. Use: counter navigate.",
        {"guild": "Cartographers' Guild", "level": 5}, aliases=["counternavigate", "dead reckoning"]),
    "send scout": _skill(
        "Send a pigeon, a dog, or a hired runner ahead into unmapped rooms. The scout reports what it sees, and a scout that never returns is itself a warning. Use: send scout <direction>.",
        {"guild": "Cartographers' Guild", "level": 10}, aliases=["scout"]),
    "chart island": _skill(
        "Combine your sketches into a full chart of one holm, with coastlines, harbors, shrines, and known hazards. Use: chart island.",
        {"guild": "Cartographers' Guild", "level": 10}, aliases=["chart", "island chart"]),
    "copy map": _skill(
        "Trace a chart you carry onto new parchment, making a copy you can give or sell to another adventurer. Use: copy map <chart>.",
        {"guild": "Cartographers' Guild", "level": 10}, aliases=["copy chart", "share map"]),
    "sell map": _skill(
        "Sell a crafted chart to a merchant or another adventurer. Fresher and more complete charts fetch a better price. Use: sell map <chart> [to <buyer>].",
        {"guild": "Cartographers' Guild", "level": 10}, aliases=["sell chart"]),

    # ------------------------------------------------ Travelers' Guild
    "campfire": _skill(
        "Lay stones, stack gathered wood, and light a soothing campfire. Everyone in your party resting nearby recovers hit points and spell points faster while it burns. Use: campfire.",
        {"guild": "Travelers' Guild", "level": 1}, aliases=["pitch campfire", "light campfire", "make camp"]),
    "find firewood": _skill(
        "Gather dry driftwood and fallen branches for a campfire. Use: find firewood.",
        {"guild": "Travelers' Guild", "level": 1}, aliases=["scavenge wood", "gather wood", "firewood", "find wood"]),
    "light": _spell(
        "A warm mote of light that follows you and brightens dark places. Use: light.",
        {"guild": "Travelers' Guild", "level": 1}, cost=3, style="light", chant="lux viae",
        flourish="A warm mote of light settles above you."),
    "camp lore": _skill(
        "Know how to lay a fire that burns longer and warms better. Passive.",
        {"guild": "Travelers' Guild", "level": 6}, style="passive"),
    "forced march": _skill(
        "Settle into a steady march and recover energy on the road. Use: forced march.",
        {"guild": "Travelers' Guild", "level": 7}),
    "forage": _skill(
        "Search the outdoors for roots, berries, mushrooms, and small game that can be cooked into a meal. Use: forage.",
        {"guild": "Travelers' Guild", "level": 1}, aliases=["hunt food"]),
    "haggle": _skill(
        "Bargain with shopkeepers for better prices. Haggle works on its own whenever you buy or sell: higher Haggle lowers what you pay and raises what shops pay you, together with your Charisma and Reputation. Trading now and then raises Haggle slowly up to 50 percent. Train it higher at the guild, up to 100 percent. Passive.",
        {"guild": "Travelers' Guild", "level": 9}, style="passive", aliases=["bargain", "negotiate", "haggling"]),
    "herb gathering": _skill(
        "Find one of the healing herbs of the holms outdoors. Each herb treats a different hurt when brewed or eaten. Use: herb gathering.",
        {"guild": "Travelers' Guild", "level": 2}, aliases=["gather herbs", "herbs"]),
    "cook": _skill(
        "Cook foraged food over a campfire into a hot meal that restores more than raw food and keeps the party warm. Use: cook <ingredient>.",
        {"guild": "Travelers' Guild", "level": 3}, aliases=["cook meal", "field cook"]),
    "trail rations": _skill(
        "Pack cooked food into dried trail rations that keep for days and can be eaten on the move. Use: trail rations.",
        {"guild": "Travelers' Guild", "level": 4}, aliases=["rations", "pack rations"]),
    "track": _skill(
        "Follow prints, broken stems, and blood trails left by creatures or fleeing quarry, including a crowned Nemesis on the run. Use: track [target].",
        {"guild": "Travelers' Guild", "level": 5}, aliases=["tracking", "follow tracks"]),
    "weather endurance": _skill(
        "Harden yourself to cold rain, sea wind, and heat, reducing the fatigue and movement penalties of harsh weather. Use: weather endurance.",
        {"guild": "Travelers' Guild", "level": 8}, style="passive", aliases=["endure weather"]),

    # ------------------------------------------------ Navigators' Guild
    "call beacon": _spell(
        "Anchor a small knot of light to the room you stand in. The beacon stays until it fades, and you can return to it later. Use: call beacon.",
        {"guild": "Navigators' Guild", "level": 1}, cost=8, chant="lux ancora",
        flourish="You press your palm to the air and a steady knot of light takes root.", aliases=["beacon", "anchor beacon"]),
    "navigation stone": _spell(
        "Channel your strength into a gem to create a lodestone that points toward your beacon. Finer gems make truer stones. Use: navigation stone <gem>.",
        {"guild": "Navigators' Guild", "level": 1}, cost=12, chant="lapis viae",
        flourish="The gem in your hand hums, warms, and settles into a small lodestone.", aliases=["lodestone", "create navigation stone"]),
    "guild portal": _spell(
        "Open a short-lived portal back to the Adventurers' Guild in Valenholm. Use: guild portal.",
        {"guild": "Navigators' Guild", "level": 1}, cost=10, chant="porta domus",
        flourish="A pale doorway folds open, showing the familiar lamps of the Adventurers' Guild.", aliases=["portal guild"]),
    "word of recall": _spell(
        "Speak the word that pulls you back to your anchored beacon, wherever it stands. Use: word of recall.",
        {"guild": "Navigators' Guild", "level": 5}, cost=14, chant="verbum reditus",
        flourish="The world tilts, and the light of your beacon rises around you.", aliases=["recall"]),
    "read tidal rift": _spell(
        "Read the tidal rifts that open between holms when the moons pull the sea, revealing where a portal can safely cross and where it would tear. Use: read tidal rift.",
        {"guild": "Navigators' Guild", "level": 5}, cost=6, chant="aestus rima",
        flourish="Threads of moonlit water shimmer in the air, tracing the seams between the holms.", aliases=["tidal rift", "read rift"]),
    "shimmering portal": _spell(
        "Weave a shimmering portal from your holm to another holm you have charted or visited. Anyone may step through while it holds. Use: shimmering portal <holm>.",
        {"guild": "Navigators' Guild", "level": 5}, cost=18, chant="porta micans",
        flourish="You whisper the words and a shimmering portal appears!", aliases=["portal", "island portal"]),
    "summon": _spell(
        "Call one willing party member across the holms to stand beside you. Use: summon <player>.",
        {"guild": "Navigators' Guild", "level": 5}, cost=16, chant="voca socium",
        flourish="You lift one hand and beckon, and the air beside you ripples.", aliases=["summon player"]),
    "party summon": _spell(
        "Point in several directions and summon your whole party to yourself. Use: party summon.",
        {"guild": "Navigators' Guild", "level": 10}, cost=28, chant="voca comites",
        flourish="You point in several different directions, summoning your party to yourself.", aliases=["summon party"]),
    "teleport": _spell(
        "Step yourself, or your party, to a beacon, a known holm landing, or a rift you have read. Use: teleport <destination>.",
        {"guild": "Navigators' Guild", "level": 10}, cost=22, chant="transitus",
        flourish="Space folds like wet silk and sets you down somewhere else.", aliases=["tele"]),

    # ------------------------------------------------ Order of the Trap Assassin
    "caltrops": _skill(
        "Scatter iron caltrops across the floor. Enemies that cross them are slowed and bleed a little with every step. Use: caltrops.",
        {"guild": "Order of the Trap Assassin", "level": 1}, style="trap", power=0.6, aliases=["scatter caltrops"]),
    "tripwire": _skill(
        "String a thin wire across a doorway or stair. The first enemy to cross it stumbles, and it can be linked to another trap. Use: tripwire.",
        {"guild": "Order of the Trap Assassin", "level": 1}, style="trap", power=0.8, aliases=["wire"]),
    "blade sentinel": _skill(
        "Set a spinning blade sentinel on the ground. It glides back and forth along its path, cutting enemies it meets. In narrow tunnels it has nowhere to miss. Use: blade sentinel.",
        {"guild": "Order of the Trap Assassin", "level": 1}, style="trap", power=1.3, aliases=["blade_sentinel", "sentinel"]),
    "wake of fire": _skill(
        "Drop a fire trap that releases rolling waves of flame across the floor. Confined rooms hold the heat and burn harder. Use: wake of fire.",
        {"guild": "Order of the Trap Assassin", "level": 20}, style="trap", power=1.5, aliases=["wake_of_fire", "fire trap"]),
    "lightning sentry": _skill(
        "Raise a sentry that spits arcs of lightning at enemies that come near. Arcs jump farther down a straight, narrow passage. Use: lightning sentry.",
        {"guild": "Order of the Trap Assassin", "level": 20}, style="trap", power=1.45, aliases=["lightning_sentry", "sentry"]),
    "death sentry": _skill(
        "Raise a sentry that detonates nearby corpses, blasting every enemy around them. Stronger where bodies cannot be scattered. Use: death sentry.",
        {"guild": "Order of the Trap Assassin", "level": 25}, style="trap", power=1.8, aliases=["death_sentry", "corpse sentry"]),
    "cloak of shadows": _skill(
        "Throw a veil of shadow over the room that blinds enemies and shrinks how far they can see. Counters sight masks such as fog, smoke, and darkness by blinding foes that rely on sight, while you keep your bearings. Use: cloak of shadows.",
        {"guild": "Order of the Trap Assassin", "level": 20}, style="buff", aliases=["cloak_of_shadows", "cloak"]),
    "burst of speed": _skill(
        "Flood your limbs with speed, letting you move, strike, and lay traps faster for a short time. Use: burst of speed.",
        {"guild": "Order of the Trap Assassin", "level": 20}, style="buff", aliases=["burst_of_speed", "burst"]),
    "remote trigger": _skill(
        "Spring a rigged trap from a distance by tossing a stone, firing a bolt, or pulling a linked wire. Needs line of sight, a projectile, a linked wire, or a fresh Cartographer scout ping. Use: remote trigger <trap>.",
        {"guild": "Order of the Trap Assassin", "level": 20}, aliases=["remote_trigger", "spring trap"]),
    "disarm trap": _skill(
        "Carefully take apart a trap, your own or an enemy's, and recover some of its parts. Use: disarm trap <trap>.",
        {"guild": "Order of the Trap Assassin", "level": 20}, aliases=["disarm"]),
}

FREESTANDING_ABILITY_ALIASES = {}
for _k, _v in FREESTANDING_ABILITIES.items():
    for _a in _v.get("aliases", []):
        FREESTANDING_ABILITY_ALIASES[_a] = _k
    FREESTANDING_ABILITY_ALIASES[_k.replace(" ", "_")] = _k


def resolve_ability(name):
    text = " ".join((name or "").strip().lower().replace("_", " ").split())
    if text in FREESTANDING_ABILITIES:
        return text
    raw = (name or "").strip().lower()
    if raw in FREESTANDING_ABILITY_ALIASES:
        return FREESTANDING_ABILITY_ALIASES[raw]
    return FREESTANDING_ABILITY_ALIASES.get(text)


# ------------------------------------------------------------ guild lookup and joining
def resolve_freestanding_guild(name):
    text = " ".join((name or "").strip().lower().replace("_", " ").split())
    if not text:
        return None
    for g in FREESTANDING_GUILD_ORDER:
        if g.lower() == text or text in FREESTANDING_GUILDS[g]["aliases"]:
            return g
    hits = [g for g in FREESTANDING_GUILD_ORDER
            if g.lower().startswith(text) or any(a.startswith(text) for a in FREESTANDING_GUILDS[g]["aliases"])]
    hits = list(dict.fromkeys(hits))
    return hits[0] if len(hits) == 1 else None


def _canon_alpha(alpha_guild):
    if not alpha_guild:
        return None
    if G is not None:
        r = G.resolve_guild(alpha_guild)
        if r:
            return r
    for g in ALPHA_GUILD_ORDERS:
        if g.lower() == str(alpha_guild).strip().lower():
            return g
    return None


def compatible_guilds(guild_name):
    g = resolve_freestanding_guild(guild_name)
    if not g:
        return []
    return list(FREESTANDING_GUILDS[g]["compatible_guilds"])


def can_join(guild_name, alpha_guild, alpha_level=0, current_freestanding=None):
    """Return (ok, reason). alpha_guild is the character's Alpha Order guild."""
    g = resolve_freestanding_guild(guild_name)
    if not g:
        return False, "No such guild."
    spec = FREESTANDING_GUILDS[g]
    if not spec["freestanding"]:
        return True, "The %s is a full guild under %s. Join it as your main guild." % (g, spec["order"])
    if g == "Travelers' Guild":
        # Standalone guild: anyone may join at any level, beside their main guild.
        if current_freestanding:
            cur = resolve_freestanding_guild(current_freestanding)
            if cur == g:
                return False, "You already walk with the Travelers' Guild."
            if cur:
                return False, "You already study with the %s. Leave it before joining the Travelers' Guild." % cur
        return True, "You may join the Travelers' Guild."
    alpha = _canon_alpha(alpha_guild)
    if not alpha or alpha == "Adventurer":
        return False, "Join an Alpha Order guild before studying with the %s." % g
    if alpha not in spec["compatible_guilds"]:
        return False, "The %s accepts only caster guilds. %s is not a caster guild." % (g, alpha)
    need = spec["requirements"]["min_alpha_guild_level"]
    if int(alpha_level or 0) < need:
        return False, "The %s requires %d levels in your Alpha Order guild." % (g, need)
    if current_freestanding:
        cur = resolve_freestanding_guild(current_freestanding)
        if cur == g:
            return False, "You already study with the %s." % g
        if cur:
            return False, "You already study with the %s. Leave it before joining the %s." % (cur, g)
    return True, "You may join the %s." % g


def can_train(ability, guild_name, guild_level, mastery_pct=0):
    key = resolve_ability(ability)
    if not key:
        return False, "No such ability."
    ab = FREESTANDING_ABILITIES[key]
    g = resolve_freestanding_guild(guild_name)
    req = ab["requires"]
    if key in ("attack", "dodge"):
        return mastery_pct < ab["max_pct"], "Core skill."
    if g != req["guild"]:
        return False, "%s is taught by the %s." % (key, req["guild"])
    if int(guild_level or 0) < req["level"]:
        return False, "%s requires %d levels in the %s." % (key, req["level"], req["guild"])
    if mastery_pct >= ab["max_pct"]:
        return False, "%s is already at its mastery ceiling of %d%%." % (key, ab["max_pct"])
    return True, "You may train %s." % key


# ------------------------------------------------------------ Travelers: campfire, cooking
CAMPFIRE_BASE_BONUS = 0.50   # +50% HP and SP recovery at 0% mastery
CAMPFIRE_MAX_BONUS = 1.00    # +100% at 100% mastery
CAMPFIRE_BURN_TICKS = 30


def campfire_recovery_multiplier(mastery_pct=0, near_fire=True):
    """Multiplier applied to HP and SP recovery per rest tick for party members near the fire."""
    if not near_fire:
        return 1.0
    m = max(0, min(100, int(mastery_pct))) / 100.0
    return round(1.0 + CAMPFIRE_BASE_BONUS + (CAMPFIRE_MAX_BONUS - CAMPFIRE_BASE_BONUS) * m, 3)


def campfire_party_recovery(party, base_hp, base_sp, mastery_pct=0, outdoors=True, wood=1):
    """Return {member: (hp_gain, sp_gain)} for a party resting at a campfire."""
    if not outdoors:
        return {"error": "A campfire needs open sky or a proper hearth."}
    if wood < 1:
        return {"error": "You need firewood. Try scavenge wood."}
    mult = campfire_recovery_multiplier(mastery_pct)
    return {p: (int(round(base_hp * mult)), int(round(base_sp * mult))) for p in party}


COOK_RECIPES = {
    "fish": {"meal": "salt-grilled fish", "hp": 14, "sp": 4},
    "crab": {"meal": "cracked pepper crab", "hp": 16, "sp": 4},
    "mushrooms": {"meal": "pan mushrooms", "hp": 8, "sp": 10},
    "roots": {"meal": "ash-roasted roots", "hp": 12, "sp": 2},
    "berries": {"meal": "berry mash", "hp": 6, "sp": 8},
    "game": {"meal": "spit-roast game", "hp": 22, "sp": 4},
}


def cook(ingredient, mastery_pct=0, has_fire=True):
    if not has_fire:
        return {"error": "You need a campfire to cook."}
    key = (ingredient or "").strip().lower()
    if key not in COOK_RECIPES:
        return {"error": "You cannot make a meal from that."}
    r = COOK_RECIPES[key]
    scale = 1.0 + 0.5 * max(0, min(100, int(mastery_pct))) / 100.0
    return {"meal": r["meal"], "hp": int(round(r["hp"] * scale)), "sp": int(round(r["sp"] * scale))}


def trail_rations(meal, mastery_pct=0):
    """Pack a cooked meal into rations: keeps, but gives a little less than a hot meal."""
    if not meal or "hp" not in meal:
        return {"error": "Cook a meal before packing rations."}
    portions = 2 + (1 if mastery_pct >= 50 else 0)
    return {"item": "trail rations (%s)" % meal.get("meal", "meal"), "portions": portions,
            "hp": int(round(meal["hp"] * 0.7)), "sp": int(round(meal["sp"] * 0.7)), "keeps_days": 7}


def weather_penalty_multiplier(mastery_pct=0, weather="clear"):
    """Share of the harsh-weather fatigue and movement penalty that still applies."""
    harsh = {"rain": 0.2, "heavy rain": 0.4, "storm": 0.5, "gale": 0.45, "cold": 0.3, "heat": 0.25}
    base = harsh.get((weather or "clear").lower(), 0.0)
    resist = 0.8 * max(0, min(100, int(mastery_pct))) / 100.0
    return round(max(0.0, base * (1.0 - resist)), 3)


# ------------------------------------------------------------ Cartographers: maps
def secret_door_chance(mastery_pct=0, searched=False):
    m = max(0, min(100, int(mastery_pct))) / 100.0
    base = 0.35 + 0.6 * m
    if searched:
        base += 0.05
    return round(min(0.98, base), 3)


SIGHT_MASKS = ("fog", "smoke", "darkness", "surf spray", "heavy rain")


def counter_navigate_chance(mastery_pct=0, mask="fog", has_chart=False):
    """Chance to keep bearings and pick the right exit in a sight-masked room."""
    m = max(0, min(100, int(mastery_pct))) / 100.0
    chance = 0.40 + 0.5 * m
    if has_chart:
        chance += 0.08
    if (mask or "").lower() == "darkness":
        chance -= 0.05
    return round(max(0.05, min(0.98, chance)), 3)


def scout_report(scout="pigeon", returns=True, seen=None):
    if not returns:
        return "Your %s does not come back. Whatever waits ahead, it does not welcome visitors." % scout
    seen = seen or []
    if not seen:
        return "Your %s returns and seems untroubled. The way ahead looks quiet." % scout
    return "Your %s returns. Ahead you learn of: %s." % (scout, ", ".join(seen))


def make_chart(name, rooms_charted, rooms_total, reboot=1, island=False):
    total = max(1, int(rooms_total))
    charted = max(0, min(total, int(rooms_charted)))
    return {"name": name, "rooms_charted": charted, "rooms_total": total,
            "complete": charted >= total, "reboot": int(reboot), "island": bool(island), "copies": 0}


def chart_is_stale(chart, current_reboot, area_shifted=False):
    return bool(area_shifted) or int(chart.get("reboot", 0)) < int(current_reboot)


def map_value(chart, current_reboot=None, area_shifted=False):
    """Gold value of a crafted chart. Complete island charts are worth the most; stale charts lose value."""
    coverage = chart["rooms_charted"] / max(1, chart["rooms_total"])
    value = 5 + 40 * coverage
    if chart.get("island"):
        value *= 1.5
    if chart.get("complete"):
        value *= 1.25
    if current_reboot is not None and chart_is_stale(chart, current_reboot, area_shifted):
        value *= 0.4
    return max(1, int(round(value)))


def copy_map(chart):
    c = dict(chart)
    c["copies"] = 0
    chart["copies"] = chart.get("copies", 0) + 1
    return c


# ------------------------------------------------------------ Navigators: beacons and portals
BEACON_LIFETIME_TICKS = 120


def place_beacon(owner, room, now=0):
    return {"owner": owner, "room": room, "placed": now, "expires": now + BEACON_LIFETIME_TICKS}


def beacon_active(beacon, now=0):
    return bool(beacon) and now < beacon.get("expires", 0)


def portal_allowed(origin_holm, dest_holm, mastery_pct=0, rift_read=False, storm=False):
    if origin_holm == dest_holm:
        return False, "You are already on that holm."
    if storm and not rift_read and mastery_pct < 60:
        return False, "The storm tears at the weave. Read the tidal rift first."
    return True, "A shimmering portal opens to %s." % dest_holm


def summon_allowed(caster, target, same_party=True, target_willing=True, in_combat=False):
    if caster == target:
        return False, "You cannot summon yourself."
    if not same_party:
        return False, "You can only summon members of your party."
    if not target_willing:
        return False, "%s resists the summons." % target
    if in_combat:
        return False, "You cannot hold the summons steady while fighting."
    return True, "%s is summoned to your side." % target


# ------------------------------------------------------------ Trap Assassin: traps and geometry
TRAPS_PER_ROOM_CAP = 3
TRAP_KEYS = ("caltrops", "tripwire", "blade sentinel", "wake of fire", "lightning sentry", "death sentry")

TRAP_BASE_DAMAGE = {
    "caltrops": (3, 6),
    "tripwire": (4, 8),
    "blade sentinel": (10, 16),
    "wake of fire": (12, 20),
    "lightning sentry": (11, 19),
    "death sentry": (14, 22),
}


def room_geometry(room):
    """Normalize room geometry tags. Defaults describe an ordinary open room."""
    if not room:
        room = {}
    if isinstance(room, dict):
        width = room.get("width_m", 6.0)
        ceiling = room.get("ceiling_m", 4.0)
        enclosure = (room.get("enclosure") or "open").lower()
    else:
        db = getattr(room, "db", None)
        width = getattr(db, "width_m", None) if db is not None else None
        ceiling = getattr(db, "ceiling_m", None) if db is not None else None
        enclosure = (getattr(db, "enclosure", None) or "open").lower() if db is not None else "open"
        if width is None:
            width = 6.0
        if ceiling is None:
            ceiling = 4.0
    try:
        width = float(width)
    except Exception:
        width = 6.0
    return {"width_m": width, "ceiling_m": ceiling, "enclosure": enclosure}


def trap_geometry_multiplier(room):
    """Traps hit harder where enemies cannot step aside. Narrow tunnels are devastating."""
    g = room_geometry(room)
    mult = 1.0
    if g["enclosure"] == "tight":
        mult = 1.35
    elif g["enclosure"] == "confined":
        mult = 1.5
    if g["width_m"] <= 1.0:
        mult += 0.5
    elif g["width_m"] <= 2.0:
        mult += 0.25
    return round(min(2.0, mult), 3)


def trap_limit_for_room(room):
    """Narrow rooms hold fewer traps, so a doorway never becomes an unavoidable one-shot stack."""
    g = room_geometry(room)
    if g["width_m"] <= 1.0:
        return 2
    return TRAPS_PER_ROOM_CAP


def can_place_trap(room, existing_traps):
    limit = trap_limit_for_room(room)
    if len(existing_traps or []) >= limit:
        return False, "This room already holds %d traps, the most it can take." % limit
    return True, "You can rig a trap here."


def trap_damage(trap, room=None, mastery_pct=0, corpses=0, roll=0.5):
    key = resolve_ability(trap)
    if key not in TRAP_BASE_DAMAGE:
        return 0
    low, high = TRAP_BASE_DAMAGE[key]
    base = low + (high - low) * max(0.0, min(1.0, roll))
    base *= 1.0 + 0.5 * max(0, min(100, int(mastery_pct))) / 100.0
    if key == "death sentry":
        if corpses <= 0:
            return 0
        base *= min(3, corpses)
    return int(round(base * trap_geometry_multiplier(room)))


def remote_trigger_allowed(line_of_sight=False, projectile=False, linked_wire=False, scout_ping=False):
    if linked_wire:
        return True, "You pull the linked wire."
    if scout_ping:
        return True, "The Cartographer's scout ping marks the trap, and you spring it."
    if line_of_sight and projectile:
        return True, "Your shot strikes the rigged tile and springs the trap."
    if line_of_sight:
        return False, "You see the trap, but you need a stone, a bolt, or a linked wire to spring it."
    return False, "You cannot spring a trap you cannot reach, see, or link to."


def cloak_of_shadows(mask=None, mastery_pct=0):
    """Enemy sight radius and hit chance under Cloak of Shadows. Works through sight masks."""
    m = max(0, min(100, int(mastery_pct))) / 100.0
    return {
        "enemy_sight_radius": max(1, int(round(4 - 3 * m))),
        "enemy_hit_penalty": round(0.10 + 0.20 * m, 3),
        "masked_room": (mask or "").lower() in SIGHT_MASKS,
        "assassin_blinded": False,
    }


def burst_of_speed(mastery_pct=0):
    m = max(0, min(100, int(mastery_pct))) / 100.0
    return {"move_speed": round(1.20 + 0.30 * m, 3), "trap_lay_speed": round(1.15 + 0.35 * m, 3),
            "attack_speed": round(1.10 + 0.20 * m, 3), "duration_ticks": 8 + int(round(6 * m))}


# ------------------------------------------------------------ views
def freestanding_roster_text():
    lines = ["Freestanding Guilds and the Trap Assassin", "=" * 72]
    for g in FREESTANDING_GUILD_ORDER:
        spec = FREESTANDING_GUILDS[g]
        lines.append("  %-28s %s" % (g, spec["role"]))
        lines.append("  %-28s Requires: %s" % ("", spec["requirements"]["text"]))
    return "\n".join(lines)


def freestanding_detail_text(guild_name):
    g = resolve_freestanding_guild(guild_name)
    if not g:
        return None
    spec = FREESTANDING_GUILDS[g]
    lines = ["%s (%s)" % (g, spec["order"]), "=" * 72, spec["desc"], "",
             "Requires: %s" % spec["requirements"]["text"], "", "Guild Progression Tree:"]
    for node in spec["tree"]:
        lines.append("  Tier %d | %-22s | Prereq: %s" % (node["tier"], node["name"], node["prereq"]))
        lines.append("         Grants: %s" % ", ".join(node["grants"]))
    lines.append("")
    lines.append("Guild Skills and Spells (%d):" % len(spec["skills"]))
    for key in spec["skills"]:
        if key in FREESTANDING_ABILITIES:
            ab = FREESTANDING_ABILITIES[key]
            tag = "spell, %d SP" % ab["cost"] if ab["kind"] == "spell" else "skill"
            lines.append("  %-20s (%-12s) %s" % (key, tag, ab["desc"]))
        elif G is not None and key in G.ABILITIES:
            ab = G.ABILITIES[key]
            lines.append("  %-20s (%-12s) %s" % (key, "skill", ab["desc"]))
    return "\n".join(lines)
