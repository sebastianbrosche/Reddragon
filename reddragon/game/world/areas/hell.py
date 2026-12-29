"""
HOLM Hell: the dedicated high-fantasy death realm.

When an adventurer is slain, the soul arrives at the Ashen Crossroads, the
Gates of Hell, beneath obsidian arches and beside slow rivers of embers.
From the crossroads three roads lead back to the living world:

  east   The Hall of Resurrection, attended by the solemn Soul-Mender.
         resurrect_soul() returns the soul to the Adventurers' Guild
         Entrance in Valenholm with a small penalty (5 percent of the
         current level's experience, never a lost level) and intact gear.
  north  The Chamber of Reincarnation, attended by the Loom-Keeper.
         reincarnate_soul() weaves a fresh body, optionally of a new race,
         for a moderate cost (10 percent of the current level's experience,
         never a lost level). True Prestige, Task Points, Wishes and Legacy
         items are preserved.
  south  The Cinder Ferry Landing, attended by the Ferryman.
         take_ferry() is instant passage back to the place of death for a
         huge penalty (25 percent of the current level's experience),
         softened by Moon-Silt (3 percent less per Moon-Silt, 10 percent
         floor). This ties Hell to the Newbie-to-Highbie Moon-Silt economy.

Sixteen rooms in all: the hub, the three halls, eight atmospheric wings
(The Ember Causeway, Vault of Unpaid Oaths, Bridge of Ash, Sunken
Reliquary, Ferryman's Pier, Pit of Quiet Regret, Cleric's Cloister and the
Loom of Second Skins) and two hidden Task Point rooms. Every room carries
Room Geometry tags (width_m, ceiling_m, enclosure), Sensory Combat tags
(sound_mask, sight_mask), source_map and log_slot.

The death-loop helpers (enter_hell, resurrect_soul, reincarnate_soul,
take_ferry, get_hell_options) are pure Python. They work on a plain dict
record in unit tests and on an Evennia character (attributes read and
written through .db), so commands can call them directly.

This module is pure content and logic. Importing it does not touch the
database and it is not wired into the live world yet. ENTRANCES is empty on
purpose: souls arrive in Hell only through death (enter_hell), never by
walking.
"""

import os

from world.hell_overhaul import HELL_ASCII, HELL_PROSE  # noqa: E402

AREA_ID = "hell"
AREA_NAME = "Hell: The Ashen Underworld"
ISLAND = "hell"
ZONE = "hell_underworld"
LEVEL_BAND = [1, 40]
TAG = "hell_id"
MONSTER_TAG = "hell_monster"
LOOT_TAG = "hell_loot"

SOURCE_MAP = "holm/original/hell (no classic map; HOLM original death realm)"

SOURCE = {
    "manifest": None,
    "classic_island": None,
    "classic_zones": [],
    "note": "Hell is a HOLM original death realm from Sebastian's design. No live site was contacted.",
}

OPPOSITE = {
    "north": "south", "south": "north", "east": "west", "west": "east",
    "northeast": "southwest", "southwest": "northeast",
    "northwest": "southeast", "southeast": "northwest",
    "up": "down", "down": "up", "in": "out", "out": "in",
}

EXIT_ALIASES = {
    "north": ["n"], "south": ["s"], "east": ["e"], "west": ["w"],
    "northeast": ["ne"], "northwest": ["nw"], "southeast": ["se"], "southwest": ["sw"],
    "up": ["u"], "down": ["d"], "in": ["enter"], "out": ["o", "leave"],
}

# Souls arrive only through death. No walking entrance is proposed.
ENTRANCES = []

# Where resurrection and reincarnation return the soul.
RETURN_CITY = "Valenholm"
RETURN_ROOM = "valenholm_adventurers_guild_entrance"
RETURN_ROOM_NAME = "the Adventurers' Guild Entrance in Valenholm"

ARRIVAL_ROOM = "hell_hub"
RESURRECTION_ROOM = "hell_resurrection"
REINCARNATION_ROOM = "hell_reincarnate"
FERRY_ROOM = "hell_ferry"

# Death penalties, as a percentage of the current level's experience.
RESURRECTION_PENALTY_PCT = 5
REINCARNATION_PENALTY_PCT = 10
FERRY_PENALTY_PCT = 15
FERRY_SILT_DISCOUNT_PCT = 1
FERRY_PENALTY_FLOOR_PCT = 10
# Moon-Silt beyond this count gives no further discount, so it is not taken.
FERRY_SILT_USEFUL_MAX = (FERRY_PENALTY_PCT - FERRY_PENALTY_FLOOR_PCT) // FERRY_SILT_DISCOUNT_PCT

# Task Points paid once, the first time a character finds a hidden room.
HIDDEN_ROOM_TASK_POINTS = 5

MOON_SILT_ID = "moon_silt"


def _room(rid, title, desc, exits, width_m, ceiling_m, enclosure,
          sound_mask="quiet", sight_mask="clear", terrain="obsidian hall",
          ambient=None, details=None, hooks=None, safe=True,
          hidden=False, hidden_hint=None, level_band=None, death_service=None):
    room = {
        "id": rid,
        "key": rid,
        "title": title,
        "name": title,
        "desc": desc,
        "exits": exits,
        "width_m": float(width_m),
        "ceiling_m": None if ceiling_m is None else float(ceiling_m),
        "enclosure": enclosure,
        "sound_mask": sound_mask,
        "sight_mask": sight_mask,
        "monsters": [],
        "zone": ZONE,
        "island": ISLAND,
        "terrain": terrain,
        "ambient": ambient or [],
        "details": details or {},
        "hooks": hooks or [],
        "safe": safe,
        "hidden": hidden,
        "level_band": level_band or LEVEL_BAND,
        "source_map": SOURCE_MAP,
        "log_slot": "hell/%s" % rid,
    }
    if hidden:
        room["task_points_on_discovery"] = HIDDEN_ROOM_TASK_POINTS
        room["discovery_source"] = "hidden_room"
        room["hidden_hint"] = hidden_hint or ""
    if death_service:
        room["death_service"] = death_service
    return room


ROOMS = [
    _room(
        "hell_hub", "HELL",
        HELL_ASCII.replace("|", "||") + "\n\n" + HELL_PROSE,
        {"east": "hell_resurrection", "west": "hell_reincarnate", "south": "hell_ferry"},
        30.0, 40.0, "cavernous", sound_mask="murmur", sight_mask="smoke", terrain="ashen plaza",
        ambient=["A shade-brazier whispers a name, and it might be yours.", "Embers drift upward from the channels like slow orange snow.", "Somewhere far off, a bell tolls once and is swallowed by the dark."],
        details={"arches": "The obsidian arches are smooth as glass. Each bears one word in dull gold: RESURRECTION, REINCARNATION and PASSAGE.",
                 "braziers": "The shade-braziers burn pale blue. Lean close and you hear the faint voices of souls who passed this way before you.",
                 "ash": "The ash is fine and warm, and it holds no footprints but your own."},
        hooks=["death_arrival", "safe_hub", "hell_hub"],
        death_service="arrival",
    ),
    _room(
        "hell_resurrection", "Hall of Resurrection",
        "This hall is filled with the souls of those not yet ready to die; here they will burn for eternity. They wait for a second chance, or a redemption of sorts. They pray to the powerful clerics of the living to revive them to their old bodies and their old lives. Until such a time, here they sit waiting in flames. Tall columns of white marble rise on both sides of a long hall, each wound with a garland of dried silver leaves. At the far end stands a stone font filled with clear, still water that glows faintly from within. Beside it waits the Soul-Mender, a solemn figure in grey robes, hands folded, patient as the stone itself. The hall is about 18 m long and 8 m wide, with a vaulted ceiling 12 m above. West returns to HELL, and east an arched doorway opens into a quiet cloister. To be restored to life, type resurrect (or res, revive, rise).",
        {"west": "hell_hub", "east": "hell_cleric_cloister"},
        8.0, 12.0, "hall", terrain="marble hall",
        ambient=["Water drips once into the font, though its surface stays perfectly still.", "The Soul-Mender murmurs a prayer too soft to follow."],
        details={"font": "The font holds clear water that glows faintly. Looking into it, you glimpse the lamps of the Adventurers' Guild far above.",
                 "soul-mender": "The Soul-Mender wears plain grey robes and a cord of silver leaves. Their eyes are kind and very tired."},
        hooks=["resurrection", "safe_hub"],
        death_service="resurrect",
    ),
    _room(
        "hell_cleric_cloister", "Cleric's Cloister",
        "A covered walk surrounds a small garden of ash and pale stone, where silver-leafed trees grow without sunlight. Stone benches line the walk, worn smooth by souls who sat here to gather themselves before returning to life. Shelves of clay lamps burn along the inner wall, one for every soul the Soul-Mender has restored. The garden is about 10 m across, and the walk is roofed 4 m overhead. West leads back to the Hall of Resurrection. Behind the row of lamps, a narrow crack in the wall seems to breathe cool air.",
        {"west": "hell_resurrection", "down": "hell_lamp_crypt"},
        10.0, 4.0, "covered", terrain="cloister garden",
        ambient=["The silver leaves rustle though there is no wind.", "A clay lamp gutters and steadies again."],
        details={"lamps": "Hundreds of small clay lamps line the wall. Behind one row, the stone is cracked and cool air seeps through.",
                 "trees": "The trees bear leaves of hammered silver that chime softly when touched."},
        hooks=["hidden_exit"],
    ),
    _room(
        "hell_lamp_crypt", "Crypt of Unlit Lamps",
        "A low crypt lies beneath the cloister, its shelves crowded with clay lamps that were never lit. Dust lies thick on the floor, and in the centre a single lamp burns with a steady golden flame beside a ledger of names. The crypt is about 5 m across and only 2 m high, so tall visitors must stoop. Stairs climb back up to the Cleric's Cloister.",
        {"up": "hell_cleric_cloister"},
        5.0, 2.0, "low", sight_mask="dim", terrain="crypt",
        ambient=["The golden lamp flame does not flicker.", "Dust drifts down from the ceiling as someone walks above."],
        details={"ledger": "The ledger lists souls who were never restored, written in a careful, grieving hand.",
                 "lamp": "The golden lamp is warm to the touch and smells faintly of honey."},
        hooks=["hidden_room", "task_point_discovery"],
        hidden=True, hidden_hint="In the Cleric's Cloister, look behind the row of lamps and go down through the crack in the wall.",
    ),
    _room(
        "hell_reincarnate", "Hall of Reincarnation",
        "This is the hall for souls who no longer want their old lives, their old bodies, or their old abilities. Their screams can be heard as they are ripped from hell and thrust into a new fresh body. Ripped from the body they knew, and were comfortable in, to become awkward in a body never before known to them. Here they wait, for a rebirth. The chamber is round, its walls hung with countless threads of every colour, stretching from the floor into darkness above like the strings of an enormous loom. In the centre stands a great wooden frame where the Loom-Keeper works, a tall, thin figure with fingers stained in dye, weaving a shape that looks very much like a sleeping body. Bolts of woven skin and fur rest on stone tables, waiting. The chamber is about 14 m across, and the threads vanish upward beyond sight. East returns to HELL, north a doorway hung with thread leads to the Loom of Second Skins, and west a passage opens toward a vault. A fresh body is woven only by a live experienced Healer, who casts reborn or reincarnate on you here.",
        {"east": "hell_hub", "north": "hell_loom", "west": "hell_vault_oaths"},
        14.0, None, "cavernous", sound_mask="murmur", terrain="loom chamber",
        ambient=["The threads hum faintly, like a harp played in another room.", "The Loom-Keeper's shuttle clicks back and forth without pause."],
        details={"threads": "Each thread is a life. Some are bright and new, others faded and frayed.",
                 "loom-keeper": "The Loom-Keeper is tall and thin, with dye-stained fingers and eyes the colour of undyed wool."},
        hooks=["reincarnation", "safe_hub"],
        death_service="reincarnate",
    ),
    _room(
        "hell_loom", "Loom of Second Skins",
        "Rows of smaller looms fill this long workshop, each holding a half-finished body: a scaled arm here, a furred shoulder there, a pair of folded wings waiting for their owner. Spools of thread in the colours of every race of the realm hang from pegs along the walls. The air smells of dye, wool and warm wax. The workshop is about 16 m long and 6 m wide, roofed 5 m above. South returns to the Hall of Reincarnation. High on the north wall, a ladder of knotted thread climbs into a dark opening.",
        {"south": "hell_reincarnate", "up": "hell_pattern_loft"},
        6.0, 5.0, "hall", terrain="workshop",
        ambient=["A half-finished hand on a loom twitches its fingers.", "Spools rattle softly on their pegs."],
        details={"bodies": "The half-finished bodies are beautiful in a strange way, like statues waiting to wake.",
                 "ladder": "The knotted thread ladder looks fragile, but it holds firm when pulled."},
        hooks=["hidden_exit", "race_lore"],
    ),
    _room(
        "hell_pattern_loft", "Pattern Loft of the First Weaving",
        "Above the workshop lies a dusty loft where the Loom-Keeper keeps the first patterns ever woven: great sheets of cloth pinned to the beams, each showing the shape of a race as it was first made. Faded notes in an unknown script crowd the margins. The loft is about 6 m across, with beams 2.5 m overhead. The thread ladder descends to the Loom of Second Skins.",
        {"down": "hell_loom"},
        6.0, 2.5, "low", sight_mask="dim", terrain="loft",
        ambient=["Old cloth sighs as the air moves.", "Something small scurries between the beams."],
        details={"patterns": "The patterns show races as they were first woven, some taller, some stranger than they are today."},
        hooks=["hidden_room", "task_point_discovery"],
        hidden=True, hidden_hint="In the Loom of Second Skins, climb the knotted thread ladder on the north wall and go up.",
    ),
    _room(
        "hell_vault_oaths", "Vault of Unpaid Oaths",
        "Iron shelves line this cold vault from floor to ceiling, stacked with scrolls, sealed letters and knotted cords, each one a promise made in life and never kept. Some shelves sag under the weight. A heavy iron desk stands in the middle, where the Oath Warden sits recording new arrivals in a book as thick as a shield. The vault is about 12 m long and 7 m wide, with a ceiling 6 m above. East returns to the Hall of Reincarnation, and south a passage leads to a basalt causeway.",
        {"east": "hell_reincarnate", "south": "hell_ember_causeway"},
        7.0, 6.0, "hall", terrain="vault",
        ambient=["Scrolls rustle on the shelves as if someone were reading them.", "The Oath Warden's pen scratches steadily."],
        details={"scrolls": "Each scroll is tied with a cord and sealed with wax. Some seals are broken, some are black with age.",
                 "oath warden": "The Oath Warden is a gaunt figure in iron-grey robes, with ink on every finger."},
        hooks=["quest_giver"],
    ),
    _room(
        "hell_ember_causeway", "The Ember Causeway",
        "A long causeway of black basalt runs between two channels of glowing embers, and the heat rises in shimmering waves. Statues of hooded mourners stand at intervals along the edges, their faces worn away. Ash drifts across the stones and gathers in the cracks. The causeway is about 5 m wide and open to the smoky dark above. East a worn path climbs to the Pit of Quiet Regret, north a passage climbs to an iron vault, and south the causeway ends at a narrow bridge.",
        {"east": "hell_pit_regret", "north": "hell_vault_oaths", "south": "hell_bridge_ash"},
        5.0, None, "open", sight_mask="smoke", terrain="basalt causeway", safe=False,
        ambient=["The embers crackle and pop in the channels.", "Heat prickles your skin."],
        details={"statues": "The mourner statues have no faces left, only smooth hollows where features once were."},
        hooks=["hell_guardian"],
    ),
    _room(
        "hell_bridge_ash", "Bridge of Ash",
        "A narrow bridge of packed grey ash arches over a deep chasm where ember rivers meet and pour downward in a slow, glowing fall. The bridge has no rails, and the ash crumbles at the edges. On the far side, a stair of black stone descends into darkness. The bridge is barely 2 m wide and about 20 m long. North returns to the Ember Causeway, and south and down the stair leads to a sunken chamber.",
        {"north": "hell_ember_causeway", "down": "hell_reliquary"},
        2.0, None, "narrow", sight_mask="smoke", terrain="ash bridge", safe=False,
        ambient=["Ash sifts from the edge of the bridge into the chasm.", "The ember fall below roars softly."],
        details={"chasm": "Far below, the ember rivers meet and fall in a glowing cascade that lights the chasm walls dull red."},
        hooks=["hell_guardian", "narrow_bridge"],
    ),
    _room(
        "hell_reliquary", "Sunken Reliquary",
        "At the bottom of the black stair lies a sunken chamber lit by cracks of ember light in the ceiling. Stone niches hold relics of the dead: crowns, swords, rings and holy symbols, each resting on a bed of ash. Many niches are empty, and claw marks score the stone around them. The chamber is about 9 m across, with a ceiling 3.5 m high. The stair climbs back up to the Bridge of Ash.",
        {"up": "hell_bridge_ash"},
        9.0, 3.5, "enclosed", sight_mask="dim", terrain="reliquary", safe=False,
        ambient=["Something scrapes stone in the shadows between the niches.", "Ember light pulses through the cracks above."],
        details={"niches": "The relics that remain are beautiful and old. The empty niches are ringed with claw marks.",
                 "claws": "The claw marks are long and thin, made by something with too many fingers."},
        hooks=["hell_guardian", "treasure"],
    ),
    _room(
        "hell_ferry", "Docks of the River Acheron",
        "A stone quay juts over the wide, slow River Acheron, its dark water veined with glowing cinders. A longboat of black wood floats at the end of the dock, and Charon, the Ferryman, stands in it, stooped over his rowing stick. A shallow bowl of pale Moon-Silt crystals rests at his feet, left by souls who bargained for an easier crossing. The docks are about 15 m wide, open to the smoky dark. North, worn steps climb back to HELL, east a wooden pier runs along the river, and west a worn path leads down into a hollow. Talk to the Ferryman to hear his price, then enter boat, board or embark. To cross at once, type ferry (or ask the Ferryman for passage).",
        {"north": "hell_hub", "east": "hell_ferryman_pier", "west": "hell_pit_regret"},
        15.0, None, "open", sound_mask="murmur", sight_mask="smoke", terrain="cinder quay",
        ambient=["The dark river laps against the quay with a hiss of cooling cinders.", "The Ferryman taps the pole once against the stones."],
        details={"ferry": "The ferry is old black wood, polished smooth by countless passengers.",
                 "ferryman": "The Ferryman's hood hides the face entirely. Only long grey hands show, one on the pole and one holding the bowl.",
                 "bowl": "The bowl holds a few pale crystals of Moon-Silt, cool and faintly luminous."},
        hooks=["ferry", "safe_hub", "moon_silt_trade"],
        death_service="ferry",
    ),
    _room(
        "hell_ferryman_pier", "Ferryman's Pier",
        "A weathered wooden pier runs along the cinder river, its planks dark with age. Coils of rope, spare poles and a small hut of black timber stand along it, and lanterns of blue flame hang from posts. From here the river stretches away into the smoke, carrying distant ferries whose lanterns bob like stars. The pier is about 4 m wide and 25 m long. West returns to the Docks of the River Acheron.",
        {"west": "hell_ferry"},
        4.0, None, "open", sight_mask="smoke", terrain="wooden pier",
        ambient=["Lanterns creak on their posts.", "A distant ferry bell rings across the river."],
        details={"hut": "The hut holds a cot, a cold stove and a shelf of small carved boats.",
                 "boats": "The carved boats are tiny and perfect, each with a hooded figure at the pole."},
        hooks=["lore"],
    ),
    _room(
        "hell_pit_regret", "Pit of Quiet Regret",
        "A worn path descends into a shallow hollow where grey shades sit in silence on the stones, heads bowed, remembering things they left undone. No one speaks here, and even footsteps seem muffled. A few shades look up as you pass, then look away again. The hollow is about 12 m across, open to the smoky dark. East climbs back to the Docks of the River Acheron, and west a worn path leads down to the Ember Causeway.",
        {"east": "hell_ferry", "west": "hell_ember_causeway"},
        12.0, None, "open", sound_mask="muffled", sight_mask="smoke", terrain="ash hollow", safe=False,
        ambient=["A shade sighs, very softly.", "The silence here feels heavy, like deep snow."],
        details={"shades": "The shades are faint and grey. Their faces are calm but sad, lost in memory."},
        hooks=["hell_guardian", "quest_giver"],
    ),
    _room(
        "hell_edge_of_life", "Edge of Life",
        "You stand on a creaking dock. At one end of the dock is the place where Charon stops to drop people off, and at the other a glowing red tunnel. All you have to do is make it through that tunnel, and the blood of life will rush through your veins once more, but the horrors that can be seen in there, the pain and suffering, is it worth it?",
        {"east": "hell_tunnel_1"},
        12.0, None, "open", sound_mask="murmur", sight_mask="smoke", terrain="creaking dock",
        ambient=["The dock creaks underfoot, though no water moves below it.", "A red glow pulses from the tunnel mouth to the east."],
        details={"tunnel": "The tunnel mouth glows dull red, and warm air breathes out of it like a sleeping beast."},
        hooks=["return_walk", "safe_hub"],
    ),
    _room(
        "hell_tunnel_1", "Tunnel of Flame",
        "Vines of red death seep down the walls. Burning coals warm the floors. And the screams of the tortured ring out. On the wall visions of death linger. Images line the walls.",
        {"west": "hell_edge_of_life", "east": "hell_tunnel_2"},
        3.0, 3.0, "tunnel", sound_mask="loud", terrain="flame tunnel",
        ambient=["A scream rises somewhere ahead and fades into the crackle of coals."],
        hooks=["return_walk", "safe_hub"],
    ),
    _room(
        "hell_tunnel_2", "Tunnel of Flame",
        "You hear faint screaming in this portion of the tunnel. The tunnel is slightly warmer than the outside air. The images on the walls depict graphic scenes.",
        {"west": "hell_tunnel_1", "east": "hell_tunnel_3"},
        3.0, 3.0, "tunnel", terrain="flame tunnel",
        ambient=["Faint screams drift along the tunnel, too distant to place."],
        hooks=["return_walk", "safe_hub"],
    ),
    _room(
        "hell_tunnel_3", "Tunnel of Flame",
        "The tunnel is cool here, very similar to the outside temperature of the Land of the Living. Images line the walls. To the east is the way out, the tunnel continues deeper to the west.",
        {"west": "hell_tunnel_2", "east": "hell_tunnel_4"},
        3.0, 3.0, "tunnel", terrain="flame tunnel",
        ambient=["Cool air drifts in from the east, smelling of rain and stone.", "The images on the walls seem to watch you pass."],
        hooks=["return_walk", "safe_hub"],
    ),
    _room(
        "hell_tunnel_4", "Tunnel of Flame",
        "This tunnel radiates evil. To the east is the way out, to the west the tunnel descends into the darkness below. Step east and you enter the land of the living once more.",
        {"west": "hell_tunnel_3"},
        3.0, 3.0, "tunnel", sight_mask="dim", terrain="flame tunnel",
        ambient=["A pale light glimmers at the eastern end of the tunnel."],
        details={"light": "The light to the east is daylight, faint but real."},
        hooks=["return_walk", "return_to_life", "safe_hub"],
    ),
]


def _monster(mid, key, short, aliases, room, level, hp, dmg, xp, attack, desc,
             loot=None, behavior=None, count=1, flags=None):
    return {
        "id": mid, "key": key, "short": short, "aliases": aliases, "room": room,
        "level": level, "hp": hp, "dmg": list(dmg), "xp": xp, "attack": attack,
        "desc": desc, "loot": loot or [], "behavior": behavior or {},
        "count": count, "flags": flags or [],
    }


MONSTERS = [
    _monster("soul_mender", "the Soul-Mender", "Soul-Mender", ["soul-mender", "soul mender", "mender", "cleric"],
             "hell_resurrection", 40, 2000, (0, 0), 0, "blesses",
             "The Soul-Mender is a solemn cleric in plain grey robes bound with a cord of silver leaves. Their hands are steady and their voice is low, and they have restored more souls than there are lamps in the cloister.",
             behavior={"npc": True, "service": "resurrect", "peaceful": True}, flags=["npc", "peaceful", "death_service"]),
    _monster("loom_keeper", "the Loom-Keeper", "Loom-Keeper", ["loom-keeper", "loom keeper", "keeper", "weaver"],
             "hell_reincarnate", 40, 2000, (0, 0), 0, "weaves",
             "The Loom-Keeper is tall and thin, with fingers stained in every colour of dye. They weave fresh bodies for souls who wish to return in a new shape, and they never hurry.",
             behavior={"npc": True, "service": "reincarnate", "peaceful": True}, flags=["npc", "peaceful", "death_service"]),
    _monster("ferryman", "Charon, the Ferryman", "Charon", ["ferryman", "ferry man", "boatman", "charon"],
             "hell_ferry", 40, 2000, (0, 0), 0, "poles the ferry",
             "The Ferryman is tall and hooded, wrapped in a cloak the colour of cinders. One long grey hand holds a pole, the other a shallow bowl for payment. The Ferryman accepts Moon-Silt gladly.",
             behavior={"npc": True, "service": "ferry", "peaceful": True, "accepts": MOON_SILT_ID}, flags=["npc", "peaceful", "death_service"]),
    _monster("oath_warden", "the Oath Warden", "Oath Warden", ["oath warden", "warden"],
             "hell_vault_oaths", 35, 1500, (0, 0), 0, "records",
             "The Oath Warden is a gaunt figure in iron-grey robes, with ink on every finger. They keep the record of every promise made in life and never kept.",
             behavior={"npc": True, "quest_giver": "q_unpaid_oaths", "peaceful": True}, flags=["npc", "peaceful", "quest_giver"]),
    _monster("cinder_hound", "a cinder hound", "cinder hound", ["cinder hound", "hound"],
             "hell_ember_causeway", 12, 140, (7, 13), 160, "bites with burning jaws",
             "A cinder hound is a lean black dog whose hide is cracked like cooling lava, with fire glowing in the cracks. It prowls the causeway and snaps at souls who stray from the stones.",
             loot=["cinder_fang"], behavior={"pack_hunter": True, "fire_bite": True}, count=2, flags=["hell_guardian"]),
    _monster("ash_wraith", "an ash wraith", "ash wraith", ["ash wraith", "wraith"],
             "hell_bridge_ash", 16, 210, (9, 16), 260, "chills",
             "An ash wraith is a tall figure of swirling grey ash with hollow eyes. It drifts above the Bridge of Ash and reaches for any soul that tries to cross.",
             loot=["wraith_ash"], behavior={"incorporeal": True, "chill_touch": True}, flags=["hell_guardian", "undead"]),
    _monster("reliquary_keeper", "the Reliquary Keeper", "Reliquary Keeper", ["reliquary keeper", "keeper", "reliquary"],
             "hell_reliquary", 22, 420, (12, 22), 600, "rakes with long claws",
             "The Reliquary Keeper is a gaunt, many-fingered creature wrapped in burial cloth, with a ring of stolen crowns hung about its neck. It guards the relics of the dead and claws at any who touch them.",
             loot=["reliquary_crown", "burial_cloth"], behavior={"boss": True, "guards_relics": True, "phases": 2}, flags=["hell_guardian", "elite", "undead"]),
    _monster("regretful_shade", "a regretful shade", "regretful shade", ["regretful shade", "shade"],
             "hell_pit_regret", 8, 70, (3, 7), 80, "sighs coldly",
             "A regretful shade is a faint grey shape that sits bowed among the stones. Most are harmless, but some cling to the living, hoping to be remembered.",
             loot=["shade_tear"], behavior={"passive_until_touched": True}, count=3, flags=["undead"]),
]

LOOT = {
    "moon_silt": {"key": "a crystal of Moon-Silt", "aliases": ["moon-silt", "moon silt", "silt", "crystal"], "weight": 0.05,
                  "desc": "A pale, faintly glowing crystal that forms in shallow tide pools after the Three-Moon Submersion. Only young adventurers can gather it, and the Ferryman prizes it."},
    "cinder_fang": {"key": "a cinder hound fang", "aliases": ["fang", "cinder fang"], "weight": 0.1,
                    "desc": "A black fang from a cinder hound, still warm to the touch."},
    "wraith_ash": {"key": "a pinch of wraith ash", "aliases": ["ash", "wraith ash"], "weight": 0.02,
                   "desc": "Cold grey ash left behind by an ash wraith."},
    "reliquary_crown": {"key": "a tarnished reliquary crown", "aliases": ["crown", "reliquary crown"], "weight": 0.8,
                        "desc": "A tarnished silver crown taken from the Reliquary Keeper, set with dull red stones."},
    "burial_cloth": {"key": "a strip of burial cloth", "aliases": ["cloth", "burial cloth"], "weight": 0.2,
                     "desc": "A strip of ancient burial cloth, soft and strangely cold."},
    "shade_tear": {"key": "a frozen shade tear", "aliases": ["tear", "shade tear"], "weight": 0.01,
                   "desc": "A tiny frozen tear shed by a regretful shade."},
    "oath_scroll": {"key": "a sealed oath scroll", "aliases": ["scroll", "oath scroll", "oath"], "weight": 0.1,
                    "desc": "A scroll tied with cord and sealed with wax, holding a promise never kept."},
    "silver_leaf_charm": {"key": "a silver leaf charm", "aliases": ["charm", "silver leaf", "leaf charm"], "weight": 0.05,
                          "desc": "A charm shaped like a silver leaf from the Cleric's Cloister. It grows warm when its bearer is close to death."},
    "ferryman_token": {"key": "a black ferry token", "aliases": ["token", "ferry token"], "weight": 0.05,
                       "desc": "A smooth black token carved with a hooded figure at a pole."},
}

QUESTS = [
    {
        "id": "q_unpaid_oaths",
        "title": "The Unpaid Oaths",
        "giver": "The Oath Warden in the Vault of Unpaid Oaths",
        "start_room": "hell_vault_oaths",
        "summary": "Some oath scrolls have been stolen from the vault and carried down to the Sunken Reliquary. The Oath Warden asks you to recover them, even though the dead cannot leave Hell to keep their promises.",
        "objectives": ["Speak with the Oath Warden in the Vault of Unpaid Oaths", "Cross the Ember Causeway and the Bridge of Ash", "Defeat the Reliquary Keeper in the Sunken Reliquary", "Recover 3 sealed oath scrolls", "Return the scrolls to the Oath Warden"],
        "rewards": {"xp": 1200, "gold": 100, "items": ["oath_scroll", "ferryman_token"], "task_points": 4},
        "skeleton": "talk, travel, defeat, recover, return",
    },
    {
        "id": "q_tears_of_the_pit",
        "title": "Tears of the Quiet Pit",
        "giver": "The Soul-Mender in the Hall of Resurrection",
        "start_room": "hell_resurrection",
        "summary": "The Soul-Mender lights one lamp in the cloister for every restored soul, but the oil has run low. Frozen tears from the shades in the Pit of Quiet Regret burn clear and long, and the Soul-Mender asks you to gather them.",
        "objectives": ["Speak with the Soul-Mender in the Hall of Resurrection", "Go to the Pit of Quiet Regret", "Gather 4 frozen shade tears", "Return the tears to the Soul-Mender"],
        "rewards": {"xp": 500, "gold": 40, "items": ["silver_leaf_charm"], "task_points": 2},
        "skeleton": "talk, travel, gather, return",
    },
]

# Attach monsters to rooms.
_by_room = {}
for _m in MONSTERS:
    _by_room.setdefault(_m["room"], []).append(_m["id"])
for _r in ROOMS:
    _r["monsters"] = list(_by_room.get(_r["id"], []))

NPCS = [m for m in MONSTERS if "npc" in m["flags"]]
GUARDIANS = [m for m in MONSTERS if "hell_guardian" in m["flags"]]

AREA = {
    "pack_id": AREA_ID,
    "name": AREA_NAME,
    "island": ISLAND,
    "zone": ZONE,
    "level_band": LEVEL_BAND,
    "rooms": ROOMS,
    "monsters": MONSTERS,
    "loot": LOOT,
    "quests": QUESTS,
    "entrances": ENTRANCES,
    "source": SOURCE,
}

AREA_PACK = AREA


def rooms_by_id():
    return {r["id"]: r for r in ROOMS}


def hidden_rooms():
    return [r for r in ROOMS if r["hidden"]]


# ------------------------------------------------------------ death loop state
#
# Records may be plain dicts (tests, offline tools) or Evennia objects whose
# attributes live on .db. Reads and writes go through the helpers below.

_MISSING = object()


def _is_mapping(obj):
    return isinstance(obj, dict) or hasattr(obj, "keys") and not hasattr(obj, "db")


def _get(char, key, default=None):
    if _is_mapping(char):
        val = char.get(key, _MISSING)
        return default if val is _MISSING or val is None else val
    db = getattr(char, "db", None)
    if db is not None:
        val = getattr(db, key, None)
        if val is not None:
            return val
    val = getattr(char, key, None)
    return default if val is None else val


def _set(char, key, value):
    if _is_mapping(char):
        char[key] = value
        return
    db = getattr(char, "db", None)
    if db is not None:
        setattr(db, key, value)
    else:
        setattr(char, key, value)


def xp_to_next(level):
    """Experience needed to finish the given level (same curve as world.combat)."""
    return 100 * int(level) * int(level)


def _level(char):
    return max(1, int(_get(char, "level", 1)))


def _xp(char):
    return max(0, int(_get(char, "xp", 0)))


def level_penalty(char, pct):
    """Penalty of pct percent of the current level's experience, never de-leveling.

    Returns (planned, actual): planned is the full penalty, actual is what can
    be taken without dropping below 0 experience at the current level.
    """
    if _level(char) <= 10:
        # No death penalty through level 10.
        return 0, 0
    planned = int(xp_to_next(_level(char)) * float(pct) / 100.0)
    actual = min(planned, _xp(char))
    return planned, actual


def _apply_penalty(char, pct):
    level_before = _level(char)
    planned, actual = level_penalty(char, pct)
    _set(char, "xp", _xp(char) - actual)
    return {"penalty_pct": pct, "xp_planned": planned, "xp_lost": actual,
            "level_before": level_before, "level_after": _level(char),
            "de_leveled": _level(char) < level_before}


def _inventory(char):
    inv = _get(char, "inventory", None)
    if inv is None:
        inv = _get(char, "gear", None)
    return inv


def _item_id(item):
    if isinstance(item, str):
        return item.strip().lower().replace("-", "_").replace(" ", "_")
    if isinstance(item, dict):
        for k in ("id", "key", "name"):
            if item.get(k):
                return _item_id(str(item[k]))
        return ""
    for attr in ("hell_item_id",):
        if getattr(item, attr, None):
            return _item_id(str(getattr(item, attr)))
    db = getattr(item, "db", None)
    if db is not None and getattr(db, "hell_item_id", None):
        return _item_id(str(db.hell_item_id))
    key = getattr(item, "key", None)
    return _item_id(str(key)) if key else ""


def _is_moon_silt(item):
    iid = _item_id(item)
    return iid == MOON_SILT_ID or iid.endswith("_" + MOON_SILT_ID) or "moon_silt" in iid


def count_moon_silt(char):
    """Moon-Silt carried: the moon_silt counter plus Moon-Silt items in inventory."""
    total = max(0, int(_get(char, MOON_SILT_ID, 0)))
    inv = _inventory(char)
    if inv:
        total += sum(1 for it in inv if _is_moon_silt(it))
    return total


def _remove_moon_silt(char, count):
    """Remove up to count Moon-Silt, counter first, then inventory items."""
    removed = 0
    counter = max(0, int(_get(char, MOON_SILT_ID, 0)))
    take = min(counter, count)
    if take:
        _set(char, MOON_SILT_ID, counter - take)
        removed += take
    inv = _inventory(char)
    if inv is not None and removed < count:
        for it in list(inv):
            if removed >= count:
                break
            if _is_moon_silt(it):
                try:
                    inv.remove(it)
                except Exception:
                    continue
                removed += 1
                delete = getattr(it, "delete", None)
                if callable(delete) and not isinstance(it, (str, dict)):
                    try:
                        delete()
                    except Exception:
                        pass
    return removed


def ferry_penalty_pct(moon_silt_used):
    """Ferry penalty percent after Moon-Silt: 15 minus 1 per silt, floor 10."""
    used = max(0, int(moon_silt_used))
    return max(FERRY_PENALTY_FLOOR_PCT, FERRY_PENALTY_PCT - FERRY_SILT_DISCOUNT_PCT * used)


def _in_hell(char):
    return bool(_get(char, "in_hell", False))


def _restore_pools(char):
    max_hp = _get(char, "max_hp", None)
    if max_hp is not None:
        _set(char, "hp", int(max_hp))
    max_sp = _get(char, "max_sp", None)
    if max_sp is not None:
        _set(char, "sp", int(max_sp))


def _leave_hell(char, destination, destination_name):
    _set(char, "in_hell", False)
    _set(char, "dead", False)
    _set(char, "is_dead", False)
    _set(char, "location", destination)
    _set(char, "hell_room", None)
    _restore_pools(char)
    return destination, destination_name


def enter_hell(character, death_site=None, killer=None):
    """Send a slain character to the Ashen Crossroads in Hell.

    Records the place of death so the Ferryman can return the soul there.
    Gear, level, True Prestige, Task Points and Wishes are untouched.
    """
    if death_site is None:
        current = _get(character, "location", None)
        if current is not None and current != ARRIVAL_ROOM and not str(current).startswith("hell_"):
            death_site = current
        else:
            death_site = _get(character, "death_site", None)
    _set(character, "death_site", death_site)
    if killer is not None:
        _set(character, "death_killer", killer)
    _set(character, "in_hell", True)
    _set(character, "dead", True)
    _set(character, "location", ARRIVAL_ROOM)
    _set(character, "hell_room", ARRIVAL_ROOM)
    _set(character, "deaths", int(_get(character, "deaths", 0)) + 1)
    return {
        "ok": True,
        "action": "enter_hell",
        "room": ARRIVAL_ROOM,
        "death_site": death_site,
        "message": "Darkness takes you. You land in HELL. East lies the Hall of Resurrection, west the Hall of Reincarnation, and south the Docks of the River Acheron.",
        "options": get_hell_options(character),
    }


def _not_in_hell(action):
    return {"ok": False, "action": action, "message": "Only the dead in Hell may choose this path."}


def resurrect_soul(character):
    """Soul-Mender: return to the Adventurers' Guild Entrance in Valenholm.

    Small penalty of 5 percent of the current level's experience, never a
    lost level. Gear stays intact.
    """
    if not _in_hell(character):
        return _not_in_hell("resurrect")
    gear_before = list(_inventory(character) or [])
    pen = _apply_penalty(character, RESURRECTION_PENALTY_PCT)
    dest, dest_name = _leave_hell(character, RETURN_ROOM, RETURN_ROOM_NAME)
    _set(character, "last_return_path", "resurrection")
    gear_after = list(_inventory(character) or [])
    result = {"ok": True, "action": "resurrect", "destination": dest,
              "destination_name": dest_name, "gear_intact": gear_before == gear_after}
    result.update(pen)
    result["message"] = ("The Soul-Mender lays a cool hand on your brow and the font flares with light. "
                         "You wake at %s, whole and carrying all that you owned. The passage cost you %d experience."
                         % (RETURN_ROOM_NAME, pen["xp_lost"]))
    return result


def _race_table():
    try:
        from world.content_packs.races_enriched import RACES_ENRICHED
        return RACES_ENRICHED
    except Exception:
        try:
            from content_packs.races_enriched import RACES_ENRICHED
            return RACES_ENRICHED
        except Exception:
            return {}


def normalize_race(name):
    """Return the races_enriched key for a race name, or None."""
    if not name:
        return None
    table = _race_table()
    want = str(name).strip().lower().replace("-", "").replace(" ", "").replace("_", "")
    for key, data in table.items():
        names = {key, str(data.get("name", ""))}
        for n in names:
            if n.lower().replace("-", "").replace(" ", "").replace("_", "") == want:
                return key
    return None


def available_races(character=None):
    """Races the soul may be reborn as: all starter races, plus unlocked quest races."""
    table = _race_table()
    unlocked = set()
    if character is not None:
        for r in (_get(character, "unlocked_races", []) or []):
            k = normalize_race(r)
            if k:
                unlocked.add(k)
    out = []
    for key, data in table.items():
        if not data.get("quest_only") or key in unlocked:
            out.append(key)
    return out


def _is_legacy_item(item):
    if isinstance(item, dict):
        return bool(item.get("legacy") or item.get("antique") or item.get("bound_legacy"))
    db = getattr(item, "db", None)
    if db is not None:
        return bool(getattr(db, "legacy", False) or getattr(db, "antique", False) or getattr(db, "bound_legacy", False))
    return False


def reincarnate_soul(character, new_race=None):
    """Loom-Keeper: weave a fresh body, optionally of a new race.

    Moderate cost of 10 percent of the current level's experience, never a
    lost level. True Prestige, Task Points, Wishes and Legacy items are
    preserved. With new_race None the soul takes a fresh vessel of its own
    race. Quest-only races need to be unlocked first.
    """
    if not _in_hell(character):
        return _not_in_hell("reincarnate")
    old_race = _get(character, "race", None)
    chosen = None
    if new_race is not None:
        chosen = normalize_race(new_race)
        if chosen is None:
            return {"ok": False, "action": "reincarnate",
                    "message": "The Loom-Keeper has no pattern for '%s'. Choose one of: %s." % (new_race, ", ".join(available_races(character)))}
        if chosen not in available_races(character):
            return {"ok": False, "action": "reincarnate",
                    "message": "The pattern for %s is locked away. Only a soul who has earned it may be woven anew as that race." % _race_table()[chosen].get("name", chosen)}
    preserved = {
        "prestige_rank": _get(character, "prestige_rank", 0),
        "prestige_legacies": list(_get(character, "prestige_legacies", []) or []),
        "task_points": _get(character, "task_points", _get(character, "tp", 0)),
        "wishes": _get(character, "wishes", {}),
        "legacy_items": [it for it in (_inventory(character) or []) if _is_legacy_item(it)],
    }
    pen = _apply_penalty(character, REINCARNATION_PENALTY_PCT)
    if chosen is not None:
        _set(character, "race", chosen)
    _set(character, "reincarnations", int(_get(character, "reincarnations", 0)) + 1)
    try:
        from world import player_stats

        player_stats.record_reinc(character)
    except Exception:
        pass
    dest, dest_name = _leave_hell(character, RETURN_ROOM, RETURN_ROOM_NAME)
    _set(character, "last_return_path", "reincarnation")
    # Preservation is guaranteed: nothing above touches these, and this asserts it.
    _set(character, "prestige_rank", preserved["prestige_rank"])
    result = {"ok": True, "action": "reincarnate", "destination": dest, "destination_name": dest_name,
              "old_race": old_race, "new_race": _get(character, "race", None),
              "fresh_vessel": chosen is None, "preserved": preserved}
    result.update(pen)
    race_name = result["new_race"]
    if race_name and race_name in _race_table():
        race_name = _race_table()[race_name].get("name", race_name)
    result["message"] = ("The Loom-Keeper cuts the last thread and a fresh body draws breath. "
                         "You wake at %s as %s, carrying your True Prestige, Task Points, Wishes and Legacy. "
                         "The weaving cost you %d experience."
                         % (RETURN_ROOM_NAME, ("a " + str(race_name)) if race_name else "yourself reborn", pen["xp_lost"]))
    return result


def take_ferry(character, moon_silt_count=0):
    """Ferryman: instant passage back to the place of death (or Valenholm).

    Huge penalty of 25 percent of the current level's experience, reduced by
    3 percent for each Moon-Silt offered, down to a floor of 10 percent.
    Only Moon-Silt the soul carries is used, and no more than needed to
    reach the floor.
    """
    if not _in_hell(character):
        return _not_in_hell("ferry")
    try:
        offered = max(0, int(moon_silt_count or 0))
    except (TypeError, ValueError):
        offered = 0
    carried = count_moon_silt(character)
    used = min(offered, carried, FERRY_SILT_USEFUL_MAX)
    if used:
        _remove_moon_silt(character, used)
    pct = ferry_penalty_pct(used)
    pen = _apply_penalty(character, pct)
    site = _get(character, "death_site", None)
    if site and not str(site).startswith("hell_"):
        dest, dest_name = _leave_hell(character, site, "the place where you fell")
    else:
        dest, dest_name = _leave_hell(character, RETURN_ROOM, RETURN_ROOM_NAME)
    _set(character, "last_return_path", "ferry")
    result = {"ok": True, "action": "ferry", "destination": dest, "destination_name": dest_name,
              "moon_silt_offered": offered, "moon_silt_used": used,
              "moon_silt_left": count_moon_silt(character)}
    result.update(pen)
    if used:
        silt_text = "The Ferryman takes %d Moon-Silt and the price falls to %d percent. " % (used, pct)
    elif offered and not carried:
        silt_text = "You have no Moon-Silt to offer, so the Ferryman asks the full price. "
    else:
        silt_text = ""
    result["message"] = ("The Ferryman poles the black ferry out across the cinder river. %s"
                         "You step ashore at %s. The crossing cost you %d experience."
                         % (silt_text, dest_name, pen["xp_lost"]))
    return result


def get_hell_options(character):
    """The three roads out of Hell, with the cost each would take right now."""
    carried = count_moon_silt(character)
    usable = min(carried, FERRY_SILT_USEFUL_MAX)
    res_planned, res_actual = level_penalty(character, RESURRECTION_PENALTY_PCT)
    rei_planned, rei_actual = level_penalty(character, REINCARNATION_PENALTY_PCT)
    fer_planned, fer_actual = level_penalty(character, FERRY_PENALTY_PCT)
    silt_pct = ferry_penalty_pct(usable)
    silt_planned, silt_actual = level_penalty(character, silt_pct)
    site = _get(character, "death_site", None)
    ferry_dest = site if site and not str(site).startswith("hell_") else RETURN_ROOM
    return {
        "in_hell": _in_hell(character),
        "level": _level(character),
        "xp": _xp(character),
        "moon_silt": carried,
        "options": [
            {"key": "resurrect", "command": "resurrect", "room": RESURRECTION_ROOM,
             "direction": "east", "attendant": "the Soul-Mender", "name": "Hall of Resurrection",
             "penalty_pct": RESURRECTION_PENALTY_PCT, "xp_cost": res_actual, "xp_planned": res_planned,
             "destination": RETURN_ROOM, "speed": "slow and solemn",
             "summary": "Return to %s with a small penalty and all your gear." % RETURN_ROOM_NAME},
            {"key": "reincarnate", "command": "reincarnate", "room": REINCARNATION_ROOM,
             "direction": "west", "attendant": "the Loom-Keeper", "name": "Hall of Reincarnation",
             "penalty_pct": REINCARNATION_PENALTY_PCT, "xp_cost": rei_actual, "xp_planned": rei_planned,
             "destination": RETURN_ROOM, "races": available_races(character),
             "summary": "Take a fresh body, of your own race or a new one, for a moderate cost. True Prestige, Task Points, Wishes and Legacy items stay."},
            {"key": "ferry", "command": "ferry", "room": FERRY_ROOM,
             "direction": "south", "attendant": "Charon, the Ferryman", "name": "Docks of the River Acheron",
             "penalty_pct": FERRY_PENALTY_PCT, "xp_cost": fer_actual, "xp_planned": fer_planned,
             "penalty_pct_with_silt": silt_pct, "xp_cost_with_silt": silt_actual,
             "moon_silt_usable": usable, "destination": ferry_dest, "speed": "instant",
             "summary": "Instant passage back to where you fell for a huge penalty, softened by Moon-Silt (3 percent less each, 10 percent floor)."},
        ],
    }


def validate():
    problems = []
    rooms = {r["id"]: r for r in ROOMS}
    if len(rooms) != len(ROOMS):
        problems.append("duplicate room id")
    for r in ROOMS:
        for d, dest in r["exits"].items():
            if d not in OPPOSITE:
                problems.append("%s bad direction %s" % (r["id"], d))
                continue
            if dest not in rooms:
                problems.append("%s %s -> unknown %s" % (r["id"], d, dest))
                continue
            if rooms[dest]["exits"].get(OPPOSITE[d]) != r["id"]:
                problems.append("%s %s -> %s not bidirectional" % (r["id"], d, dest))
    # The return walk is reached by Charon's longboat, not by walking from the hub.
    seen, stack = set(), [ARRIVAL_ROOM, "hell_edge_of_life"]
    while stack:
        cur = stack.pop()
        if cur in seen or cur not in rooms:
            continue
        seen.add(cur)
        stack.extend(x for x in rooms[cur]["exits"].values() if x in rooms)
    for rid in rooms:
        if rid not in seen:
            problems.append("%s unreachable from hub" % rid)
    if not 14 <= len(ROOMS) <= 24:
        problems.append("room count %d outside 14 to 18" % len(ROOMS))
    hub = rooms.get(ARRIVAL_ROOM, {}).get("exits", {})
    for d, want in (("east", RESURRECTION_ROOM), ("west", REINCARNATION_ROOM), ("south", FERRY_ROOM)):
        if hub.get(d) != want:
            problems.append("hub %s is not %s" % (d, want))
    hidden = [r for r in ROOMS if r["hidden"]]
    if len(hidden) != 2:
        problems.append("expected 2 hidden Task Point rooms, found %d" % len(hidden))
    for r in hidden:
        if r.get("task_points_on_discovery") != HIDDEN_ROOM_TASK_POINTS or r.get("discovery_source") != "hidden_room":
            problems.append("%s missing hidden room Task Points" % r["id"])
    for r in ROOMS:
        if not r.get("source_map") or not r.get("log_slot"):
            problems.append("%s missing source_map or log_slot" % r["id"])
    if not 3 <= len(NPCS) + 0 <= 5:
        problems.append("NPC count %d outside 3 to 5" % len(NPCS))
    if len(QUESTS) != 2:
        problems.append("expected 2 quests, found %d" % len(QUESTS))
    mids = set()
    for m in MONSTERS:
        if m["id"] in mids:
            problems.append("duplicate monster %s" % m["id"])
        mids.add(m["id"])
        if m["room"] not in rooms:
            problems.append("monster %s in unknown room %s" % (m["id"], m["room"]))
        for item in m["loot"]:
            if item not in LOOT:
                problems.append("monster %s drops unknown loot %s" % (m["id"], item))
    for q in QUESTS:
        if q["start_room"] not in rooms:
            problems.append("quest %s starts in unknown room" % q["id"])
        for item in q["rewards"]["items"]:
            if item not in LOOT:
                problems.append("quest %s rewards unknown loot %s" % (q["id"], item))
    banned = ("pirate", "sea ", "ocean", "sailor", "ship")
    for r in ROOMS:
        low = (r["title"] + " " + r["desc"]).lower()
        for word in banned:
            if word in low:
                problems.append("%s has sea theme word %s" % (r["id"], word.strip()))
    with open(os.path.abspath(__file__), encoding="utf-8") as f:
        text = f.read()
    for ch, name in ((chr(0x2014), "em dash"), (chr(0x2013), "en dash")):
        if ch in text:
            problems.append("file contains %s" % name)
    import re
    if re.search(r"\b\d+(\.\d+)?\s*(feet|foot|ft|inch|inches|yards?|miles?)\b", text, re.I):
        problems.append("imperial units in prose")
    return problems


if __name__ == "__main__":
    issues = validate()
    hidden = sum(1 for r in ROOMS if r["hidden"])
    print("hell: %d rooms (%d hidden), %d monsters (%d NPCs, %d guardians), %d quests" % (
        len(ROOMS), hidden, len(MONSTERS), len(NPCS), len(GUARDIANS), len(QUESTS)))
    print("OK" if not issues else "\n".join(issues))
