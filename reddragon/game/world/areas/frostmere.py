"""
HOLM Frostmere: the frozen peak and glacier domain of the northern island.

Twenty six interconnected rooms on the classic Everrest cold north, rebuilt
for HOLM as Frostmere. Ships tie up at the Ice-Locked Anchorage, climb past
the seal rookery and the drifting snowfield to the Wind-Scoured Ridge, where
a blizzard howls (sound_mask "thunderstorm", sight_mask "fog"), and reach the
Frozen Watchtower, the Hot-Spring Shelter and the mouth of the glacier. The
Glacial Crevasse tunnels are 1.0 m wide (enclosure "tight"), so wide sweeping
attacks are penalised and piercing or ranged strikes gain the narrow bonus.
The crevasse ends at the Frost Giant Hall and the throne of the Jarl of the
Glacier.

Four rooms are hidden or secret for Task Point discovery: the Smuggler's Ice
Cellar, the Chapel Under the Ice, the Crevasse Yeti Den (hidden rooms, 3 Task
Points each) and the Jarl's Sealed Vault (secret room, 5 Task Points). Each
carries a "hidden" block with the discovery hint and the Task Point tier that
matches world.content_packs.task_points_wishes (HIDDEN_ROOM_TP, SECRET_ROOM_TP).

The Hot-Spring Shelter has a stone hearth and open sky above the steam vent,
so Traveler campfires are allowed there (campfire_allowed True).

The layout borrows the diamond lattice of the offline Arctic Tundra map
(reference/silvanthalas/maps/everrest/arctic_tundra.html). No live site was
contacted. This module is pure content: importing it does not touch the
database and it is not wired into the live world yet.
"""

AREA_ID = "frostmere"
AREA_NAME = "Frostmere: The Frozen Peak and Glacier"
ISLAND = "frostmere"
ZONE = "frostmere_glacier"
LEVEL_BAND = [12, 34]

OPPOSITE = {
    "north": "south", "south": "north", "east": "west", "west": "east",
    "northeast": "southwest", "southwest": "northeast",
    "northwest": "southeast", "southeast": "northwest",
    "up": "down", "down": "up", "in": "out", "out": "in",
}

# Proposed link for the integrator: a ship from Valenholm Harbor lands here.
ENTRANCES = [
    {
        "external_room": "coastlines:cl_quays",
        "external_title": "Valenholm Harbor Quays",
        "direction": "north",
        "area_room": "fm_anchorage",
        "return_direction": "south",
        "sentence": "A northern trader ties up at the Valenholm Harbor Quays, bound for the ice locked harbors of Frostmere.",
    },
]

HIDDEN_ROOM_TP = 3
SECRET_ROOM_TP = 5


def _room(rid, title, desc, exits, width_m, ceiling_m, enclosure,
          sound_mask="quiet", sight_mask="clear", terrain="snow",
          ambient=None, details=None, hooks=None, safe=False,
          hidden=None, campfire_allowed=False, single_file=False):
    room = {
        "key": rid,
        "name": title,
        "desc": desc,
        "exits": exits,
        "width_m": width_m,
        "ceiling_m": ceiling_m,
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
        "campfire_allowed": campfire_allowed,
        "single_file": single_file,
    }
    if hidden:
        room["hidden"] = hidden
    return room


_CREVASSE_NOTE = (
    "The walls press close, barely a meter apart, and the blue ice swallows "
    "every sound but the groan of the glacier."
)

ROOMS = [
    _room(
        "fm_anchorage", "Ice-Locked Anchorage",
        "A horseshoe of black rock shelters a small harbor where the sea has frozen into a sheet of grey ice. Three trading cogs sit locked in the ice up to their waterlines, their rigging furred with frost, and a stone quay runs along the western side, stacked with barrels and bundles of dried fish. Smoke rises from a squat harbor master's hut, and the air smells of tar, seal oil and cold iron. The quay is broad, some 18 m across, open to a pale sky. A frozen pier runs north, a shingle beach climbs east toward the seal rookery, and a gap between the quay stones drops down into darkness.",
        {"north": "fm_pier", "east": "fm_rookery", "down": "fm_ice_cellar"},
        18.0, None, "open", sound_mask="quiet", terrain="harbor",
        ambient=[
            "Ice groans against the hulls of the trapped cogs.",
            "A harbor hand stamps his feet and blows on his fingers.",
            "Somewhere under the ice, water knocks against stone.",
        ],
        details={
            "cogs": "The cogs have been frozen in since the first hard frost. Their crews live ashore and wait for the thaw.",
            "hut": "The harbor master's hut has a peat fire, a ledger of ships, and a notice offering pay for wolf pelts.",
        },
        hooks=["harbor_master_quests", "ship_arrival"], safe=True,
    ),
    _room(
        "fm_ice_cellar", "Smuggler's Ice Cellar",
        "Beneath the quay lies a low cellar carved into the rock and lined with blocks of clear ice. Crates stamped with faded foreign marks are stacked against the walls, and a lantern long since burned out hangs from an iron hook. Frost feathers the ceiling, and the cold here is still and dry, the cold of a place nobody visits. Scratched into the ice beside the crates is a tally of barrels and a crude drawing of a crowned giant. The only way out is the gap in the quay stones above.",
        {"up": "fm_anchorage"},
        4.0, 2.1, "confined", sight_mask="darkness", terrain="cellar",
        ambient=["Meltwater drips from the ceiling and freezes before it reaches the floor."],
        details={"crates": "Smuggled brandy, spices and bolts of wool, hidden from the harbor master's ledger."},
        hooks=["hidden_room", "smuggler_lore"],
        hidden={"kind": "hidden", "task_points": HIDDEN_ROOM_TP,
                "discover": "Search the quay stones at the Ice-Locked Anchorage to find the gap.",
                "hint": "One of the quay stones sits lower than the rest, and its edges are worn smooth."},
    ),
    _room(
        "fm_pier", "Frozen Supply Pier",
        "A timber pier juts north from the anchorage, its planks glazed with ice and its pilings locked in frozen sea. Sledges loaded with firewood, salt and iron wait in a row, their runners frozen fast. The wind comes straight off the glacier here and carries a fine, stinging snow. To the south the harbor master's hut smokes, and to the north the pier ends at a snowfield that rises toward the ridge.",
        {"south": "fm_anchorage", "north": "fm_snowfield"},
        5.0, None, "open", terrain="pier",
        ambient=["The pier timbers creak as the ice shifts beneath them.", "Snow skitters across the planks in thin white snakes."],
        details={"sledges": "Supply sledges for the watchtower garrison, waiting for dogs or oxen that never came."},
    ),
    _room(
        "fm_rookery", "Seal Rookery",
        "East of the anchorage the shore becomes a tumble of ice floes and dark shingle where seals haul out to rest. Fat grey bodies lie packed together on the ice, barking and grunting, and the smell of fish and wet fur hangs heavy. Gulls wheel overhead, waiting for scraps. The beach is wide and open, and a tongue of the glacier reaches the sea to the northeast, blue and cracked.",
        {"west": "fm_anchorage", "northeast": "fm_tongue"},
        25.0, None, "open", sound_mask="surf_roar", terrain="shore",
        ambient=["A seal barks sharply and the whole rookery answers.", "Waves slap against the floes and throw up cold spray."],
        details={"seals": "Harbor seals and a few great grey seals. Hunters from the anchorage take only what they need."},
        hooks=["seal_hunt"],
    ),
    _room(
        "fm_snowfield", "Drifting Snowfield",
        "North of the pier the land opens into a broad snowfield, sculpted by wind into long frozen waves. Tracks cross it in every direction: the splayed prints of hares, the neat line of fox tracks, and the heavy pads of wolves. In the distance the Wind-Scoured Ridge rises white against the sky, and a thin plume of steam marks the hot springs to the east. The snowfield runs south to the pier, north to the ridge, east to a stand of frostbitten pines and west to an abandoned hunter's camp.",
        {"south": "fm_pier", "north": "fm_ridge", "east": "fm_pines", "west": "fm_hunter_camp"},
        60.0, None, "open", terrain="snowfield",
        ambient=["Wind lifts a veil of snow and lays it down again.", "A wolf howls somewhere to the north, and another answers."],
        details={"tracks": "Wolf tracks, fresh and many. The pack has been circling closer to the harbor each night."},
        hooks=["wolf_tracks"],
    ),
    _room(
        "fm_hunter_camp", "Abandoned Hunter's Camp",
        "A ring of hides stretched over bent poles stands half buried in snow, west of the snowfield. The fire pit in the middle is cold and full of ash, and a drying rack still holds a few stiff pelts. Someone left in a hurry: a knife lies in the snow beside a torn mitten, and claw marks score the hides. The camp is sheltered from the worst of the wind by a low bank of snow.",
        {"east": "fm_snowfield"},
        7.0, None, "open", terrain="camp",
        ambient=["The hides flap and snap in the wind.", "Snow sifts through a tear in the roof."],
        details={"knife": "A hunter's skinning knife, good steel, dropped in flight.", "claw marks": "Long, deep gouges, far too large for a wolf."},
        hooks=["lost_hunter_clue"], campfire_allowed=True,
    ),
    _room(
        "fm_pines", "Frostbitten Pine Edge",
        "A thin stand of pines grows at the eastern edge of the snowfield, every branch bowed under snow and rimed with ice. The trees creak and shed powdery snow in soft thumps. Between the trunks, steam drifts from the north, warm and smelling faintly of sulphur. The snowfield lies west, and a path of melted footprints leads north toward the Hot-Spring Shelter.",
        {"west": "fm_snowfield", "north": "fm_spring"},
        14.0, None, "open", terrain="forest",
        ambient=["A clump of snow drops from a branch with a muffled thud.", "A white hare bolts between the trunks."],
        details={"pines": "Hardy northern pines, their needles dark green beneath the frost."},
    ),
    _room(
        "fm_spring", "Hot-Spring Shelter",
        "A ring of dark stones shelters a steaming pool, and around it someone has built a low wall of stacked turf and timber to break the wind. A stone hearth sits in the middle, blackened by many fires, with a pile of dry driftwood beside it. The air is warm and damp, and the snow melts in a circle around the pool. Travellers have carved their names into the turf wall. The pines lie south, the steaming pool itself can be entered, and a rocky trail climbs north toward the watchtower.",
        {"south": "fm_pines", "in": "fm_pool", "north": "fm_stair"},
        9.0, None, "open", terrain="hot_spring",
        ambient=["The pool bubbles softly and sends up curls of steam.", "Water drips from the turf wall where the snow has melted."],
        details={"hearth": "A stone hearth built for travellers. A Traveler can lay a campfire here even in the worst blizzard.", "names": "Names of travellers from many islands, some dated years ago."},
        hooks=["traveler_campfire", "rest_point"], safe=True, campfire_allowed=True,
    ),
    _room(
        "fm_pool", "Steaming Hot-Spring Pool",
        "The pool is a bowl of smooth dark rock filled with water so hot it steams even in the freezing air. Mineral crusts of yellow and white ring the edge, and the water is a pale milky blue. The heat soaks into cold bones, and the steam hides the pool from the shelter outside. A shelf of rock at the back holds folded cloths left by earlier bathers.",
        {"out": "fm_spring"},
        5.0, 3.0, "confined", sight_mask="fog", terrain="hot_spring",
        ambient=["Bubbles rise and burst on the surface of the pool.", "Steam curls around you and beads on your armour."],
        details={"cloths": "Clean linen cloths, left by the shelter keeper for bathers."},
        hooks=["rest_bonus"], safe=True,
    ),
    _room(
        "fm_ridge", "Wind-Scoured Ridge",
        "The ridge is a long spine of bare rock and wind packed snow running north across the island. Here the blizzard never truly stops. Snow drives sideways in white sheets, thunder rolls somewhere inside the storm, and the wind screams so loudly that shouted words are torn away. Visibility shrinks to a few paces, and shapes loom out of the white and vanish again. The snowfield lies south, the ridge climbs north to a stone cairn, a stair climbs northeast toward the Frozen Watchtower, and a crack in the ice opens to the northwest.",
        {"south": "fm_snowfield", "north": "fm_cairn", "northeast": "fm_stair", "northwest": "fm_mouth"},
        12.0, None, "open", sound_mask="thunderstorm", sight_mask="fog", terrain="ridge",
        ambient=[
            "The blizzard howls and a roll of thunder shakes the ridge.",
            "Snow stings your face like thrown sand.",
            "A pale shape moves in the white and is gone.",
        ],
        details={"storm": "The storm masks both sound and sight. Ranged shots go wide, and ambushers strike unseen."},
        hooks=["blizzard_sensory_mask", "ice_wraith_ambush"],
    ),
    _room(
        "fm_cairn", "Cairn of the Lost Patrol",
        "At the northern end of the ridge a cairn of flat stones stands taller than a man, each stone pinned by ice. Frozen offerings lie at its foot: a rusted helm, a bundle of arrows, a carved bone charm. Names are scratched into the stones, the names of watchtower soldiers who never came home. The blizzard is thinner here, though the wind still moans through the gaps in the cairn. The ridge runs south, the Frozen Watchtower stands east, and behind the cairn a narrow cleft leads into the ice.",
        {"south": "fm_ridge", "east": "fm_watch", "in": "fm_chapel"},
        8.0, None, "open", sound_mask="thunderstorm", sight_mask="fog", terrain="ridge",
        ambient=["The wind moans through the gaps in the cairn like a low voice.", "Snow hisses across the offerings."],
        details={"names": "Eleven names, and beneath them a line: They held the stair."},
        hooks=["lost_patrol_lore"],
    ),
    _room(
        "fm_chapel", "Chapel Under the Ice",
        "Behind the cairn a cleft leads down into a small chapel hollowed from the glacier itself. The walls are clear blue ice, and light filters through them in a cold, gentle glow. A simple altar of white stone stands at the far end, carved with the sign of a sheltering hand, and candles of frozen tallow stand unlit around it. The dead of the lost patrol lie in niches cut into the ice, their faces peaceful beneath the frost. The cleft leads back out to the cairn.",
        {"out": "fm_cairn"},
        5.0, 3.2, "confined", terrain="ice_chapel",
        ambient=["The ice walls tick softly as the glacier shifts.", "Blue light moves across the altar as clouds pass above."],
        details={"altar": "The altar is cold but not hostile. Those who kneel here feel the chill leave their limbs for a while.", "niches": "Eleven soldiers of the watch, laid to rest in the ice."},
        hooks=["hidden_room", "shrine_blessing"], safe=True,
        hidden={"kind": "hidden", "task_points": HIDDEN_ROOM_TP,
                "discover": "Search behind the Cairn of the Lost Patrol to find the cleft.",
                "hint": "The snow behind the cairn is melted in a thin line, as if warm breath rose from below."},
    ),
    _room(
        "fm_stair", "Watchtower Stair",
        "A stair of rough stone blocks climbs the flank of the peak, cut long ago by the builders of the watchtower. Ice fills the corners of every step, and an iron chain bolted to the rock serves as a rail. The wind funnels up the stair and tugs at cloaks and shields. Below, to the southwest, the ridge disappears into the blizzard, and a path leads south down to the hot springs. Above, the Frozen Watchtower rises dark against the snow.",
        {"southwest": "fm_ridge", "south": "fm_spring", "up": "fm_watch"},
        2.5, None, "open", sound_mask="thunderstorm", terrain="stair",
        ambient=["The iron chain rattles against the rock.", "Ice cracks underfoot on the steps."],
        details={"chain": "The chain is cold enough to burn bare skin."},
    ),
    _room(
        "fm_watch", "Frozen Watchtower",
        "The Frozen Watchtower is a squat round tower of grey stone, its walls sheathed in ice so thick that the arrow slits are narrowed to thin dark lines. Inside, a guardroom holds a cold hearth, overturned benches and a rack of spears furred with frost. A spiral stair climbs to the battlements, and the door to the west opens toward the cairn. The stair down leads back to the ridge. Something has been living here: bones are piled in one corner, gnawed clean.",
        {"down": "fm_stair", "up": "fm_battlements", "west": "fm_cairn"},
        7.0, 4.0, "confined", terrain="tower",
        ambient=["Wind whistles through the arrow slits.", "Frost crackles on the stone walls."],
        details={"bones": "Seal bones and wolf bones, gnawed by something with very large teeth.", "hearth": "The hearth has been cold for a long time."},
        hooks=["watchtower_garrison_lore"],
    ),
    _room(
        "fm_battlements", "Watchtower Battlements",
        "The battlements crown the tower, a ring of ice glazed stone open to the sky. From here the whole of Frostmere spreads out below: the anchorage and its frozen ships to the south, the white ridge, and to the north the vast glacier, split by dark crevasses. A signal brazier stands in the centre, filled with frozen ash. On a clear day the outer islands can be seen on the horizon, but today the storm hides everything beyond the ridge.",
        {"down": "fm_watch"},
        6.0, None, "open", sound_mask="thunderstorm", sight_mask="fog", terrain="tower",
        ambient=["The storm tears at the battlements and screams past the merlons.", "The signal brazier rattles on its iron stand."],
        details={"brazier": "The signal brazier once warned the anchorage of raiders from the glacier."},
        hooks=["signal_brazier"],
    ),
    _room(
        "fm_tongue", "Glacier Tongue",
        "The glacier reaches the sea here in a broad tongue of blue ice, cracked and buckled where it meets the waves. Blocks of ice the size of houses have broken away and lie stranded on the shore. The ice groans and pops, and now and then a crack races across it with a sound like a whip. The seal rookery lies southwest, and to the west a great crevasse opens in the glacier wall.",
        {"southwest": "fm_rookery", "west": "fm_mouth"},
        30.0, None, "open", sound_mask="surf_roar", terrain="glacier",
        ambient=["The glacier groans like a sleeping beast.", "A slab of ice calves into the sea with a boom."],
        details={"ice blocks": "Clear blue ice, old and dense. Ice cutters from the anchorage prize it."},
    ),
    _room(
        "fm_mouth", "Crevasse Mouth",
        "A crevasse splits the glacier wall, its mouth wide enough for a cart but narrowing quickly as it descends. Icicles hang from the lip like teeth, and cold air breathes out of the depths, carrying a smell of wet fur and old blood. The walls are banded blue and white, layer upon layer of ancient snow. The ridge lies southeast, the glacier tongue lies east, and the crevasse drops down into blue darkness.",
        {"southeast": "fm_ridge", "east": "fm_tongue", "down": "fm_throat"},
        4.0, None, "open", terrain="crevasse",
        ambient=["Cold air sighs out of the crevasse.", "An icicle breaks loose and shatters below."],
        details={"smell": "The smell of wet fur. Something large lives in the ice."},
        hooks=["crevasse_entrance"],
    ),
    _room(
        "fm_throat", "Blue Ice Throat",
        "The crevasse narrows into a throat of blue ice that descends steeply from the mouth. " + _CREVASSE_NOTE + " The floor is slick and slopes downward, and frozen handholds have been hacked into the wall by earlier climbers. Light from above turns everything a deep, luminous blue. The mouth is up, and the passage continues north.",
        {"up": "fm_mouth", "north": "fm_knife"},
        1.0, 6.0, "tight", sight_mask="clear", terrain="crevasse",
        ambient=["The ice creaks and settles around you.", "Your breath echoes off the narrow walls."],
        details={"handholds": "Axe cuts in the ice, old and refrozen."},
        hooks=["narrow_crevasse"], single_file=True,
    ),
    _room(
        "fm_knife", "Knife-Edge Crevasse",
        "The passage runs along a ledge no wider than a man's shoulders, with a black drop on one side and a wall of ice on the other. " + _CREVASSE_NOTE + " Far below, something pale moves in the darkness at the bottom of the drop. The throat lies south, the passage turns east, and a steep chute drops down into the depths.",
        {"south": "fm_throat", "east": "fm_hanging", "down": "fm_yeti_den"},
        1.0, 8.0, "tight", sight_mask="darkness", terrain="crevasse",
        ambient=["Pebbles of ice skitter off the ledge and fall for a long time.", "A deep grunt echoes up from below."],
        details={"drop": "The bottom of the crevasse is lost in darkness, but the smell of wet fur is strong."},
        hooks=["narrow_crevasse", "fall_risk"], single_file=True,
    ),
    _room(
        "fm_yeti_den", "Crevasse Yeti Den",
        "At the bottom of the chute lies a den hollowed into the ice, floored with frozen bones and clumps of white fur. The walls are scratched and stained, and a nest of hides and branches sits at the back. Half eaten seals and a soldier's breastplate lie among the bones. The air is close and rank. The chute climbs back up to the Knife-Edge Crevasse.",
        {"up": "fm_knife"},
        3.5, 2.6, "confined", sight_mask="darkness", terrain="den",
        ambient=["Something breathes slowly in the dark.", "Bones crunch underfoot."],
        details={"breastplate": "A watchtower breastplate, crushed as if by a giant hand.", "nest": "A nest of hides, large enough for a creature twice the height of a man."},
        hooks=["hidden_room", "yeti_lair"],
        hidden={"kind": "hidden", "task_points": HIDDEN_ROOM_TP,
                "discover": "Climb down the chute from the Knife-Edge Crevasse.",
                "hint": "White fur is caught on the ice at the lip of the chute."},
    ),
    _room(
        "fm_hanging", "Hanging Ice Passage",
        "The crevasse runs east beneath a ceiling of hanging ice, great frozen blades that reach down toward the ledge. " + _CREVASSE_NOTE + " The blades chime faintly when the glacier shifts, a thin, glassy music. The Knife-Edge Crevasse lies west, and to the north a bridge of ice spans a wider gap.",
        {"west": "fm_knife", "north": "fm_bridge"},
        1.0, 2.4, "tight", terrain="crevasse",
        ambient=["The hanging ice chimes softly.", "A sliver of ice drops and rings on the floor."],
        details={"blades": "The hanging blades are sharp enough to cut. Tall fighters must duck."},
        hooks=["narrow_crevasse"], single_file=True,
    ),
    _room(
        "fm_bridge", "Span of Blue Ice",
        "A natural bridge of blue ice arches across a wide gap in the glacier, barely a meter across and slick as glass. On either side the gap falls away into darkness. The wind funnels through the gap and pushes at anyone crossing. Beyond the bridge, to the north, a gate of carved ice stands between two pillars, and the Hanging Ice Passage lies south.",
        {"south": "fm_hanging", "north": "fm_gate"},
        1.0, None, "tight", terrain="ice_bridge",
        ambient=["Wind whistles up from the gap below.", "The bridge groans underfoot."],
        details={"bridge": "The bridge is old ice, strong but slippery. Crossing in a fight is dangerous."},
        hooks=["narrow_crevasse", "fall_risk"], single_file=True,
    ),
    _room(
        "fm_gate", "Gate of the Rime Host",
        "Two pillars of carved ice flank a gate of frozen slabs, each pillar carved with the figures of tall, bearded giants bearing axes. The slabs stand open, and frost spreads from them across the floor in fern like patterns. Beyond the gate a hall of ice opens, lit by a cold blue glow. The Span of Blue Ice lies south, and the Frost Giant Hall lies north.",
        {"south": "fm_bridge", "north": "fm_hall"},
        4.0, 7.0, "confined", terrain="giant_hall",
        ambient=["Frost crackles as it spreads across the floor.", "A deep voice rumbles somewhere ahead."],
        details={"pillars": "The carved giants wear crowns of icicles. This is the gate of the rime host."},
        hooks=["frost_giant_lore"],
    ),
    _room(
        "fm_hall", "Frost Giant Hall",
        "The Frost Giant Hall is a vast chamber carved from the heart of the glacier, its ceiling lost in blue shadow high above. Long tables of ice run down its length, set with frozen joints of meat and horns of dark ale frozen solid. Braziers of blue flame burn without heat along the walls, and shields as tall as a man hang between them. Frost giants feast and wrestle here, their laughter booming off the ice. The gate lies south, and to the north a dais rises toward the throne of the Jarl.",
        {"south": "fm_gate", "north": "fm_throne"},
        22.0, 14.0, "confined", terrain="giant_hall",
        ambient=["A frost giant laughs and slams a horn on the table.", "Blue flames hiss in the braziers.", "Ice groans in the high ceiling."],
        details={"tables": "The tables are cut for giants. A human could sit beneath them unseen.", "braziers": "Blue flame that gives light but no warmth."},
        hooks=["frost_giant_feast"],
    ),
    _room(
        "fm_throne", "Throne of the Glacier Jarl",
        "At the north end of the hall a dais of clear ice rises to a throne carved from a single block of glacier ice, shot through with veins of silver frost. The Jarl of the Glacier sits here when he holds court, and the cold around the throne is so deep that breath falls as snow. Trophies hang on the wall behind: shields of the watchtower garrison, a ship's figurehead, and the skull of a great white bear. The hall lies south, and behind the throne a seam in the ice marks a sealed door.",
        {"south": "fm_hall", "north": "fm_vault"},
        12.0, 12.0, "confined", terrain="throne",
        ambient=["Frost creeps across the floor toward your boots.", "The throne crackles as the cold deepens."],
        details={"trophies": "Trophies taken from the watchtower and the anchorage over many winters.", "seam": "A seam in the ice behind the throne, too straight to be natural."},
        hooks=["jarl_boss"],
    ),
    _room(
        "fm_vault", "Jarl's Sealed Vault",
        "Behind the throne a sealed door of ice opens into a vault where the Jarl keeps his tribute. Chests of frozen iron stand in rows, heaped with silver, amber and furs, and weapons taken from fallen heroes rest on racks of ice. At the centre, on a pedestal, lies a horn bound in silver, the old signal horn of the Frozen Watchtower. The cold here is absolute and silent. The only way out is south, back to the throne.",
        {"south": "fm_throne"},
        6.0, 4.0, "confined", terrain="vault",
        ambient=["Silver gleams faintly in the blue light.", "The silence is so deep that your heartbeat sounds loud."],
        details={"horn": "The signal horn of the watchtower, lost when the garrison fell.", "chests": "Tribute taken from ships frozen in the anchorage."},
        hooks=["secret_room", "treasure_vault"],
        hidden={"kind": "secret", "task_points": SECRET_ROOM_TP,
                "discover": "Defeat the Jarl of the Glacier and press the silver vein in the throne to open the sealed door.",
                "hint": "A seam in the ice behind the throne, too straight to be natural."},
    ),
]


def _monster(mid, key, short, aliases, room, level, hp, dmg, xp, attack, desc,
             loot=None, behavior=None, count=1, flags=None, species=None):
    return {
        "id": mid, "key": key, "short": short, "aliases": aliases, "room": room,
        "species": species or mid,
        "level": level, "hp": hp, "dmg": list(dmg), "xp": xp, "attack": attack,
        "desc": desc, "loot": loot or [], "behavior": behavior or {},
        "count": count, "flags": flags or [],
    }


MONSTERS = [
    _monster(
        "harbor_seal", "a fat harbor seal", "fat harbor seal",
        ["seal", "harbor seal", "fat seal"],
        "fm_rookery", 12, 90, (4, 8), 110, "bites",
        "A fat harbor seal lies on the ice, its mottled grey coat glistening. It looks lazy until something comes too close, and then it lunges with surprising speed and bites hard.",
        loot=["seal_pelt"], behavior={"neutral_until_attacked": True, "food_chain": "prey"}, count=3, species="harbor_seal",
    ),
    _monster(
        "frost_hare", "a white frost hare", "white frost hare",
        ["hare", "frost hare", "rabbit"],
        "fm_pines", 10, 40, (2, 4), 60, "kicks",
        "A white frost hare sits motionless under the pines, its fur blending with the snow. Only the twitch of its black tipped ears gives it away.",
        loot=["hare_pelt"], behavior={"flees_at_hp_pct": 50, "food_chain": "prey"}, count=2, species="frost_hare",
    ),
    _monster(
        "snow_wolf", "a lean snow wolf", "lean snow wolf",
        ["wolf", "snow wolf", "lean wolf"],
        "fm_snowfield", 14, 120, (6, 11), 160, "bites",
        "A lean snow wolf pads across the snowfield, its coat white and grey, its eyes pale yellow. Ribs show faintly beneath its fur, and hunger makes it bold.",
        loot=["wolf_pelt", "wolf_fang"], behavior={"pack": True, "food_chain": "predator"}, count=3, species="snow_wolf",
    ),
    _monster(
        "pier_snow_wolf", "a hungry snow wolf", "hungry snow wolf",
        ["wolf", "snow wolf", "hungry wolf"],
        "fm_pier", 14, 115, (6, 11), 155, "bites",
        "A hungry snow wolf sniffs around the supply sledges on the frozen pier, drawn by the smell of dried fish. Frost clings to its muzzle.",
        loot=["wolf_pelt"], behavior={"pack": True, "food_chain": "predator"}, count=2, species="snow_wolf",
    ),
    _monster(
        "snow_wolf_alpha", "the snow wolf alpha", "snow wolf alpha",
        ["alpha", "wolf alpha", "snow wolf alpha"],
        "fm_hunter_camp", 18, 210, (9, 15), 320, "savages",
        "The snow wolf alpha is a huge beast, scarred across the muzzle, with a thick ruff of silver fur. It stands in the ruined hunter's camp as if it owns it, and the rest of the pack watches from the snow behind it.",
        loot=["alpha_pelt", "wolf_fang"], behavior={"pack_leader": True, "calls_pack": "snow_wolf", "food_chain": "predator"},
        flags=["elite"], species="snow_wolf",
    ),
    _monster(
        "rime_fox", "a sly rime fox", "sly rime fox",
        ["fox", "rime fox", "sly fox"],
        "fm_pines", 13, 70, (4, 8), 120, "snaps at",
        "A sly rime fox slips between the pines, its white coat glittering with frost. It steals food from camps and vanishes before anyone can catch it.",
        loot=["fox_tail"], behavior={"steals_items": True, "flees_at_hp_pct": 40}, species="rime_fox",
    ),
    _monster(
        "ice_wraith", "a moaning ice wraith", "moaning ice wraith",
        ["wraith", "ice wraith", "moaning wraith"],
        "fm_ridge", 20, 180, (8, 14), 340, "freezes",
        "A moaning ice wraith drifts through the blizzard on the ridge, a pale shape of frost and grief. Its face is that of a frozen soldier, and the cold that pours from it numbs flesh and slows the blood.",
        loot=["wraith_frost"], behavior={"incorporeal": True, "hidden_in_blizzard": True, "chill_touch": True}, count=2, species="ice_wraith",
    ),
    _monster(
        "cairn_ice_wraith", "an ice wraith of the lost patrol", "ice wraith of the lost patrol",
        ["wraith", "ice wraith", "patrol wraith"],
        "fm_cairn", 21, 195, (9, 15), 370, "freezes",
        "An ice wraith of the lost patrol circles the cairn, still wearing the frozen tatters of a watchtower cloak. It moans the names scratched into the stones.",
        loot=["wraith_frost", "patrol_badge"], behavior={"incorporeal": True, "hidden_in_blizzard": True}, species="ice_wraith",
    ),
    _monster(
        "frost_spider", "a crystalline frost spider", "crystalline frost spider",
        ["spider", "frost spider", "crystalline spider"],
        "fm_watch", 17, 130, (7, 12), 240, "bites",
        "A crystalline frost spider clings to the icy ceiling of the watchtower guardroom, its legs clear as glass. Its bite carries a venom that stiffens the limbs with cold.",
        loot=["frost_silk"], behavior={"venom": "chill", "ambush": True}, count=2, species="frost_spider",
    ),
    _monster(
        "frozen_watchman", "a frozen watchman", "frozen watchman",
        ["watchman", "frozen watchman", "undead watchman"],
        "fm_watch", 19, 170, (8, 13), 300, "strikes",
        "A frozen watchman stands guard in the tower, dead for many winters but still holding his spear. Ice fills his eye sockets, and his armour creaks as he turns toward any intruder.",
        loot=["watch_spear", "patrol_badge"], behavior={"undead": True, "cold_resistant": True}, count=2, species="frozen_watchman",
    ),
    _monster(
        "battlement_frost_hawk", "a frost hawk", "frost hawk",
        ["hawk", "frost hawk"],
        "fm_battlements", 16, 100, (6, 10), 210, "dives at",
        "A frost hawk perches on the battlements, its feathers white and edged with blue. It dives at intruders with talons like ice picks.",
        loot=["hawk_feather"], behavior={"flies": True, "dive_attack": True}, count=2, species="frost_hawk",
    ),
    _monster(
        "crevasse_yeti", "a hulking crevasse yeti", "hulking crevasse yeti",
        ["yeti", "crevasse yeti", "hulking yeti"],
        "fm_knife", 24, 320, (12, 19), 560, "mauls",
        "A hulking crevasse yeti squeezes along the narrow ledge, more than 3 m tall, its shaggy white fur crusted with ice. Its long arms reach easily across the passage, and its breath steams in great clouds.",
        loot=["yeti_fur", "yeti_claw"], behavior={"narrow_passage_grappler": True, "cold_resistant": True}, species="crevasse_yeti",
    ),
    _monster(
        "yeti_den_mother", "the yeti den mother", "yeti den mother",
        ["yeti", "den mother", "yeti den mother"],
        "fm_yeti_den", 27, 420, (14, 22), 780, "mauls",
        "The yeti den mother crouches in her nest of hides at the bottom of the crevasse, a massive creature with fur stained yellow and brown. She guards her den with savage fury, and her roar shakes loose ice from the walls.",
        loot=["yeti_fur", "yeti_claw", "crushed_breastplate"], behavior={"enraged_in_den": True, "boss_minor": True},
        flags=["elite"], species="crevasse_yeti",
    ),
    _monster(
        "glacier_crawler", "a pale glacier crawler", "pale glacier crawler",
        ["crawler", "glacier crawler", "pale crawler"],
        "fm_throat", 18, 140, (7, 12), 250, "claws",
        "A pale glacier crawler clings to the blue ice of the throat, its flat body almost invisible against the wall. It waits for climbers to pass and then drops onto their backs.",
        loot=["crawler_chitin"], behavior={"ambush": True, "wall_climber": True}, count=2, species="glacier_crawler",
    ),
    _monster(
        "ice_shard_elemental", "an ice shard elemental", "ice shard elemental",
        ["elemental", "ice elemental", "ice shard elemental"],
        "fm_hanging", 23, 260, (10, 17), 480, "pierces",
        "An ice shard elemental drifts through the hanging ice passage, a swirling mass of glittering shards shaped roughly like a man. When it strikes, the shards fly outward like a storm of knives.",
        loot=["pure_ice_shard"], behavior={"shard_burst": True, "cold_immune": True}, species="ice_elemental",
    ),
    _monster(
        "bridge_ice_troll", "a blue ice troll", "blue ice troll",
        ["troll", "ice troll", "blue troll"],
        "fm_bridge", 25, 380, (13, 20), 640, "clubs",
        "A blue ice troll crouches at the far end of the Span of Blue Ice, its hide the colour of glacier ice and its long arms ending in blunt, heavy fists. It waits for travellers to reach the middle of the bridge before it charges.",
        loot=["troll_hide"], behavior={"knockback": True, "regenerates": True}, species="ice_troll",
    ),
    _monster(
        "frost_forged_sentinel", "a frost-forged sentinel", "frost-forged sentinel",
        ["sentinel", "frost sentinel", "frost-forged sentinel"],
        "fm_gate", 28, 460, (15, 23), 820, "cleaves",
        "A frost-forged sentinel stands beside the Gate of the Rime Host, a towering figure of ice and black iron shaped by giant smiths. Blue light burns in the slits of its helm, and it holds a great axe of frozen steel.",
        loot=["sentinel_iron", "frozen_axe_head"], behavior={"construct": True, "cold_immune": True, "guards": "Frost Giant Hall"}, count=2,
        flags=["elite"], species="frost_sentinel",
    ),
    _monster(
        "frost_giant_warrior", "a frost giant warrior", "frost giant warrior",
        ["giant", "frost giant", "frost giant warrior"],
        "fm_hall", 30, 560, (17, 26), 980, "smashes",
        "A frost giant warrior rises from the feast table, nearly 5 m tall, with pale blue skin and a beard braided with icicles. He swings a stone headed maul that could flatten a horse.",
        loot=["giant_maul_head", "giant_fur_cloak"], behavior={"cold_resistant": True}, count=2, species="frost_giant",
    ),
    _monster(
        "frost_giant_shieldmaiden", "a frost giant shieldmaiden", "frost giant shieldmaiden",
        ["giant", "shieldmaiden", "frost giant shieldmaiden"],
        "fm_hall", 31, 540, (16, 25), 1000, "slashes",
        "A frost giant shieldmaiden stands near the dais, her white hair bound in iron rings and a shield of ice rimmed steel on her arm. She fights with a long spear and guards the way to the throne.",
        loot=["giant_shield_boss"], behavior={"shield_block": True, "guards": "Throne of the Glacier Jarl"}, species="frost_giant",
    ),
    _monster(
        "rime_hound", "a rime hound", "rime hound",
        ["hound", "rime hound"],
        "fm_tongue", 22, 230, (10, 16), 430, "bites",
        "A rime hound prowls the glacier tongue, a wolf like beast bred by the frost giants, its fur white and its breath a cloud of freezing mist.",
        loot=["rime_hound_pelt"], behavior={"frost_breath": True, "pack": True}, count=2, species="rime_hound",
    ),
    _monster(
        "jarl_of_the_glacier", "the Jarl of the Glacier", "Jarl of the Glacier",
        ["jarl", "glacier jarl", "jarl of the glacier"],
        "fm_throne", 34, 1400, (22, 34), 3200, "cleaves",
        "The Jarl of the Glacier sits upon his throne of ice, a frost giant king more than 6 m tall, crowned with a circlet of frozen silver. His beard is white as snow and braided with rings of bone, and he holds a great sword of blue ice that steams with cold. His eyes are pale and patient, the eyes of a ruler who has watched many winters bury his enemies.",
        loot=["jarl_circlet", "glacier_greatsword", "vault_ice_key"],
        behavior={"boss": True, "cold_immune": True, "frost_nova_every_rounds": 4, "opens": "fm_vault", "respawn": "next reboot"},
        flags=["boss"], species="frost_giant",
    ),
    _monster(
        "vault_sentinel", "a vault sentinel", "vault sentinel",
        ["sentinel", "vault sentinel"],
        "fm_vault", 32, 600, (18, 27), 1100, "cleaves",
        "A vault sentinel stands among the tribute chests, a frost-forged guardian bound to protect the Jarl's hoard. Frost rimes its iron joints, and its axe is notched from old battles.",
        loot=["sentinel_iron"], behavior={"construct": True, "cold_immune": True, "guards": "Jarl's tribute"},
        flags=["elite"], species="frost_sentinel",
    ),
    _monster(
        "stair_watchman", "a frostbitten watchtower sentinel", "frostbitten watchtower sentinel",
        ["watchman", "sentinel", "frozen watchman"],
        "fm_stair", 18, 155, (7, 12), 275, "thrusts at",
        "A frostbitten watchtower sentinel guards the ice glazed steps, spear lowered across the stair. Frozen mail rattles as it shifts its footing against the wind.",
        loot=["watch_spear", "patrol_badge"], behavior={"undead": True, "cold_resistant": True},
        species="frozen_watchman",
    ),
    _monster(
        "mouth_rime_hound", "a prowling rime hound", "prowling rime hound",
        ["hound", "rime hound", "prowling hound"],
        "fm_mouth", 21, 210, (9, 15), 390, "snaps at",
        "A prowling rime hound paces the rim of the glacial crevasse, frost crusting its muzzle and white hackles raised against anyone descending toward the giant halls.",
        loot=["rime_hound_pelt"], behavior={"frost_breath": True, "pack": True}, count=2,
        species="rime_hound",
    ),
]

LOOT = {
    "seal_pelt": {"key": "a glossy seal pelt", "aliases": ["pelt", "seal pelt"], "weight": 2.0,
                  "desc": "A glossy grey seal pelt, warm and water resistant."},
    "hare_pelt": {"key": "a soft hare pelt", "aliases": ["pelt", "hare pelt"], "weight": 0.3,
                  "desc": "A soft white hare pelt, prized for lining gloves."},
    "wolf_pelt": {"key": "a thick snow wolf pelt", "aliases": ["pelt", "wolf pelt", "snow wolf pelt"], "weight": 1.5,
                  "desc": "A thick white and grey wolf pelt. The harbor master pays for these."},
    "wolf_fang": {"key": "a snow wolf fang", "aliases": ["fang", "wolf fang"], "weight": 0.05,
                  "desc": "A long yellow fang from a snow wolf."},
    "alpha_pelt": {"key": "the snow wolf alpha's pelt", "aliases": ["pelt", "alpha pelt"], "weight": 2.4,
                   "desc": "The silver ruffed pelt of the snow wolf alpha, a trophy worth showing."},
    "fox_tail": {"key": "a rime fox tail", "aliases": ["tail", "fox tail"], "weight": 0.2,
                 "desc": "A bushy white fox tail, glittering with frost."},
    "wraith_frost": {"key": "a shard of wraith frost", "aliases": ["frost", "wraith frost", "shard"], "weight": 0.1,
                     "desc": "A shard of frost left when an ice wraith fades, cold even through gloves."},
    "patrol_badge": {"key": "a frozen patrol badge", "aliases": ["badge", "patrol badge"], "weight": 0.1,
                     "desc": "A bronze badge of the watchtower garrison, crusted with ice."},
    "frost_silk": {"key": "a strand of frost silk", "aliases": ["silk", "frost silk"], "weight": 0.05,
                   "desc": "Silk spun by a frost spider, cold and strong."},
    "watch_spear": {"key": "a frost rimed watch spear", "aliases": ["spear", "watch spear"], "weight": 3.0,
                    "desc": "A spear of the watchtower garrison, its head rimed with frost."},
    "hawk_feather": {"key": "a frost hawk feather", "aliases": ["feather", "hawk feather"], "weight": 0.02,
                     "desc": "A white feather edged with blue from a frost hawk."},
    "yeti_fur": {"key": "a hank of yeti fur", "aliases": ["fur", "yeti fur"], "weight": 1.2,
                 "desc": "A hank of coarse white yeti fur, warm and heavy."},
    "yeti_claw": {"key": "a curved yeti claw", "aliases": ["claw", "yeti claw"], "weight": 0.4,
                  "desc": "A curved black claw from a crevasse yeti."},
    "crushed_breastplate": {"key": "a crushed watchtower breastplate", "aliases": ["breastplate", "crushed breastplate"], "weight": 6.0,
                            "desc": "A watchtower breastplate crushed by a giant hand. Proof of what happened to the patrol."},
    "crawler_chitin": {"key": "a plate of crawler chitin", "aliases": ["chitin", "crawler chitin"], "weight": 0.5,
                       "desc": "A clear plate of chitin from a glacier crawler."},
    "pure_ice_shard": {"key": "a pure ice shard", "aliases": ["shard", "ice shard", "pure shard"], "weight": 0.3,
                       "desc": "A shard of pure ice that never melts, left by an ice shard elemental."},
    "troll_hide": {"key": "a slab of ice troll hide", "aliases": ["hide", "troll hide"], "weight": 3.5,
                   "desc": "A thick slab of blue ice troll hide."},
    "sentinel_iron": {"key": "a frost-forged iron plate", "aliases": ["plate", "iron plate", "sentinel iron"], "weight": 4.0,
                      "desc": "A plate of black iron forged with frost by giant smiths."},
    "frozen_axe_head": {"key": "a frozen axe head", "aliases": ["axe head", "frozen axe"], "weight": 5.0,
                        "desc": "The axe head of a frost-forged sentinel, made of frozen steel."},
    "giant_maul_head": {"key": "a giant's maul head", "aliases": ["maul head", "maul"], "weight": 12.0,
                        "desc": "A stone maul head bound with iron, far too heavy for most fighters."},
    "giant_fur_cloak": {"key": "a giant fur cloak", "aliases": ["cloak", "fur cloak"], "weight": 5.0,
                        "desc": "A cloak of heavy fur worn by a frost giant. It could serve a human as a tent."},
    "giant_shield_boss": {"key": "a giant shield boss", "aliases": ["boss", "shield boss"], "weight": 3.0,
                          "desc": "An iron shield boss from a frost giant shieldmaiden's shield."},
    "rime_hound_pelt": {"key": "a rime hound pelt", "aliases": ["pelt", "hound pelt"], "weight": 1.8,
                        "desc": "A white rime hound pelt, faintly cold to the touch."},
    "jarl_circlet": {"key": "the Jarl's frozen silver circlet", "aliases": ["circlet", "jarl circlet", "crown"], "weight": 1.0,
                     "desc": "A circlet of frozen silver worn by the Jarl of the Glacier."},
    "glacier_greatsword": {"key": "the glacier greatsword", "aliases": ["greatsword", "sword", "glacier sword"], "weight": 9.0,
                           "desc": "A great sword of blue ice that steams with cold and never melts."},
    "vault_ice_key": {"key": "a key of clear ice", "aliases": ["key", "ice key", "vault key"], "weight": 0.2,
                      "desc": "A key of clear ice taken from the Jarl. It fits the seam behind the throne."},
    "watchtower_signal_horn": {"key": "the watchtower signal horn", "aliases": ["horn", "signal horn"], "weight": 1.1,
                               "desc": "The old signal horn of the Frozen Watchtower, bound in silver."},
    "smuggler_brandy": {"key": "a cask of smuggled brandy", "aliases": ["brandy", "cask"], "weight": 4.0,
                        "desc": "A small cask of smuggled brandy from the ice cellar under the quay."},
    "hunter_knife": {"key": "a hunter's skinning knife", "aliases": ["knife", "skinning knife"], "weight": 0.3,
                     "desc": "A hunter's skinning knife of good steel, dropped in the abandoned camp."},
}

QUESTS = [
    {
        "id": "q_wolves_at_the_anchorage",
        "title": "Wolves at the Anchorage",
        "giver": "The harbor master of the Ice-Locked Anchorage",
        "start_room": "fm_anchorage",
        "summary": "Snow wolves have grown bold and raid the supply sledges on the frozen pier. The harbor master pays for pelts, and more for the alpha that leads the pack from the abandoned hunter's camp.",
        "objectives": ["Kill 5 snow wolves on the Frozen Supply Pier or the Drifting Snowfield", "Slay the snow wolf alpha in the Abandoned Hunter's Camp", "Bring the pelts to the harbor master"],
        "rewards": {"xp": 900, "gold": 80, "items": ["hunter_knife"]},
    },
    {
        "id": "q_the_silent_watchtower",
        "title": "The Silent Watchtower",
        "giver": "The harbor master of the Ice-Locked Anchorage",
        "start_room": "fm_anchorage",
        "summary": "No signal has come from the Frozen Watchtower in many winters. Climb the stair through the blizzard, clear the frozen watchmen, and learn what happened to the garrison.",
        "objectives": ["Reach the Frozen Watchtower", "Defeat the frozen watchmen", "Read the names on the Cairn of the Lost Patrol", "Report to the harbor master"],
        "rewards": {"xp": 1200, "gold": 110, "items": ["watch_spear"]},
        "unlocks": "q_the_horn_of_the_watch",
    },
    {
        "id": "q_warmth_at_the_hot_spring",
        "title": "Warmth at the Hot Spring",
        "giver": "A shivering Traveler at the Hot-Spring Shelter",
        "start_room": "fm_spring",
        "summary": "A Traveler sheltering at the hot spring wants to teach the way of the campfire, but the driftwood is wet and wolves prowl the pines. Gather dry wood, drive off the wolves, and rest by the hearth.",
        "objectives": ["Gather dry driftwood", "Drive the wolves from the Frostbitten Pine Edge", "Lay a campfire at the stone hearth"],
        "rewards": {"xp": 600, "gold": 40, "items": ["hare_pelt"]},
        "hooks": ["traveler_campfire"],
    },
    {
        "id": "q_the_jarl_of_the_glacier",
        "title": "The Jarl of the Glacier",
        "giver": "The harbor master of the Ice-Locked Anchorage",
        "start_room": "fm_anchorage",
        "summary": "The frost giants of the glacier demand tribute from the frozen ships. Descend the crevasse, pass the frost-forged sentinels, and end the reign of the Jarl of the Glacier.",
        "objectives": ["Descend the Glacial Crevasse", "Defeat the frost-forged sentinels at the Gate of the Rime Host", "Slay the Jarl of the Glacier", "Bring the Jarl's circlet to the harbor master"],
        "rewards": {"xp": 4000, "gold": 450, "items": ["glacier_greatsword"]},
        "unlocks": "q_the_horn_of_the_watch",
    },
    {
        "id": "q_the_horn_of_the_watch",
        "title": "The Horn of the Watch",
        "giver": "The ice wraith of the lost patrol at the Cairn of the Lost Patrol",
        "start_room": "fm_cairn",
        "summary": "The lost patrol cannot rest while the watchtower signal horn lies in the Jarl's vault. Find the hidden chapel, learn the patrol's fate, open the Jarl's Sealed Vault, and sound the horn from the battlements.",
        "objectives": ["Find the Chapel Under the Ice", "Open the Jarl's Sealed Vault", "Recover the watchtower signal horn", "Sound the horn from the Watchtower Battlements"],
        "rewards": {"xp": 2200, "gold": 200, "items": ["watchtower_signal_horn"]},
        "requires": ["q_the_silent_watchtower"],
    },
]


def rooms_by_key():
    return {r["key"]: r for r in ROOMS}


def hidden_rooms():
    """Rooms that pay Task Points on first discovery."""
    return {r["key"]: r["hidden"] for r in ROOMS if "hidden" in r}


def validate():
    """Offline validation beyond loader.py. Returns a list of problems."""
    import os
    problems = []
    rooms = rooms_by_key()
    if len(rooms) != len(ROOMS):
        problems.append("duplicate room keys")
    if not 20 <= len(ROOMS) <= 28:
        problems.append("room count %d outside 20 to 28" % len(ROOMS))
    for r in ROOMS:
        for d, dest in r["exits"].items():
            if dest not in rooms:
                problems.append("%s %s -> unknown %s" % (r["key"], d, dest))
            elif r["key"] not in rooms[dest]["exits"].values():
                problems.append("%s %s -> %s has no way back" % (r["key"], d, dest))
    required = {
        "Ice-Locked Anchorage", "Wind-Scoured Ridge", "Frozen Watchtower",
        "Hot-Spring Shelter", "Frost Giant Hall",
    }
    names = {r["name"] for r in ROOMS}
    for need in sorted(required - names):
        problems.append("missing required room %s" % need)
    ridge = rooms["fm_ridge"]
    if (ridge["sound_mask"], ridge["sight_mask"]) != ("thunderstorm", "fog"):
        problems.append("Wind-Scoured Ridge lacks blizzard masking")
    tunnels = [r for r in ROOMS if r["width_m"] == 1.0]
    if len(tunnels) < 3:
        problems.append("too few 1.0 m crevasse tunnels")
    for r in tunnels:
        if r["enclosure"] != "tight":
            problems.append("%s crevasse tunnel not tight" % r["key"])
    if not rooms["fm_spring"]["campfire_allowed"]:
        problems.append("Hot-Spring Shelter does not allow campfires")
    hidden = hidden_rooms()
    if len(hidden) < 3:
        problems.append("fewer than 3 hidden rooms")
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
    if len(MONSTERS) < 15:
        problems.append("fewer than 15 monsters")
    if "jarl_of_the_glacier" not in mids:
        problems.append("missing Jarl of the Glacier")
    if len(QUESTS) < 4:
        problems.append("fewer than 4 quests")
    for q in QUESTS:
        if q["start_room"] not in rooms:
            problems.append("quest %s starts in unknown room" % q["id"])
        for item in q["rewards"]["items"]:
            if item not in LOOT:
                problems.append("quest %s rewards unknown loot %s" % (q["id"], item))
    with open(os.path.abspath(__file__), encoding="utf-8") as f:
        text = f.read()
    for ch, name in ((chr(0x2014), "em dash"), (chr(0x2013), "en dash")):
        if ch in text:
            problems.append("file contains %s" % name)
    return problems


if __name__ == "__main__":
    issues = validate()
    print("frostmere: %d rooms, %d monsters, %d quests, %d hidden" % (
        len(ROOMS), len(MONSTERS), len(QUESTS), len(hidden_rooms())))
    print("OK" if not issues else "\n".join(issues))
