"""
Island ferry network and the Valenholm Central Square Guild Master plaza for HOLM.

Pure Python (zero Evennia imports). Nothing here touches the database; the
live integration step reads these tables and calls these functions.

1. Archipelago Ferry Network (FERRY_DOCKS, FERRY_ROUTES).
   Every island and major domain dock has a two way ferry to the Valenholm
   Docks, so a traveller (or a map bot) can sail out to any island and sail
   home again. Dock keys reuse the lodestone island dock rooms from
   world.core_scales_and_artifacts.ISLAND_DOCKS, and each dock also records
   the real area pack room where the ferry lands (for example
   "ravenmoor:rm_wharf" or "coastlines:cl_quays").
   Travellers of level 1 to 5 ride every ferry for free.

2. Central Square Guild Master Training Plaza (CENTRAL_SQUARE_GUILD_MASTERS).
   Every Guild Master stands at Valenholm Central Square so players and bots
   can join and train without walking the city. Guild Masters announce new
   tricks when a skill crosses a threshold (Navigation 60 percent unlocks
   chalk sigil lodestone anchoring, and so on). NPC Guild Masters offer
   fallback services at a premium over live player crafters, and they refuse
   reincarnate and reborn, which need a live Healer player.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

# ======================================================================
# 1. Ferry docks
# ======================================================================

VALENHOLM_DOCK = "valenholm_docks"
CENTRAL_SQUARE_ROOM_KEY = "I_15_26"
CENTRAL_SQUARE_NAME = "Valenholm Central Square"

#: Levels at or below this ride every ferry for free.
NEWBIE_FREE_FARE_MAX_LEVEL = 5

FERRY_DOCKS: Dict[str, Dict[str, Any]] = {
    "valenholm_docks": {
        "dock": "valenholm_docks",
        "name": "Valenholm Docks",
        "island": "valenholm",
        "island_name": "Valenholm",
        "lodestone_dock_room": "valenholm_harbour_docks_outside",
        "area_pack": "coastlines",
        "area_room_key": "cl_quays",
        "landing_room": "coastlines:cl_quays",
        "landing_name": "Valenholm Harbor Quays",
        "desc": "Long granite quays run along the north shore of Valenholm, crowded with merchant cogs, fishing smacks and the island ferries.",
    },
    "verdant_holm_dock": {
        "dock": "verdant_holm_dock",
        "name": "Verdant Holm Ferry Dock",
        "island": "verdant_holm",
        "island_name": "Verdant Holm",
        "lodestone_dock_room": "verdant_holm_emerald_ferry_dock_outside",
        "area_pack": "verdant_holm",
        "area_room_key": "vh_landing",
        "landing_room": "verdant_holm:vh_landing",
        "landing_name": "Vine-Draped Landing",
        "desc": "A mossy pier juts from the jungle shore, with a curtain of flowering vines hanging over the landing.",
    },
    "ravenmoor_dock": {
        "dock": "ravenmoor_dock",
        "name": "Ravenmoor Wharf",
        "island": "ravenmoor",
        "island_name": "Ravenmoor",
        "lodestone_dock_room": "ravenmoor_docks_outside",
        "area_pack": "ravenmoor",
        "area_room_key": "rm_wharf",
        "landing_room": "ravenmoor:rm_wharf",
        "landing_name": "Ravenmoor Wharf",
        "desc": "A wharf of black timber, slick with weed, where iron bollards shaped like hunched ravens hold the mooring ropes.",
    },
    "sunward_cape_dock": {
        "dock": "sunward_cape_dock",
        "name": "Sunward Quay",
        "island": "sunward_cape",
        "island_name": "Sunward Cape",
        "lodestone_dock_room": "sunward_cape_docks_outside",
        "area_pack": "sunward_twinned",
        "area_room_key": "st_quay",
        "landing_room": "sunward_twinned:st_quay",
        "landing_name": "Sunward Quay",
        "desc": "A sun bleached quay below the pale cliffs of Sunward Cape, busy with tour boats and fish sellers.",
    },
    "north_twin_holm_dock": {
        "dock": "north_twin_holm_dock",
        "name": "North Holm Dock",
        "island": "north_twin_holm",
        "island_name": "North Twin Holm",
        "lodestone_dock_room": "north_twin_holm_dock_outside",
        "area_pack": "sunward_twinned",
        "area_room_key": "st_north_dock",
        "landing_room": "sunward_twinned:st_north_dock",
        "landing_name": "North Holm Dock",
        "desc": "A sturdy timber dock under the North Twin Holm lighthouse, where the tide bridge road begins.",
    },
    "south_twin_holm_dock": {
        "dock": "south_twin_holm_dock",
        "name": "South Holm Dock",
        "island": "south_twin_holm",
        "island_name": "South Twin Holm",
        "lodestone_dock_room": None,
        "area_pack": "sunward_twinned",
        "area_room_key": "st_south_dock",
        "landing_room": "sunward_twinned:st_south_dock",
        "landing_name": "South Holm Dock",
        "desc": "A low stone dock on South Twin Holm, with a corsair wreck rotting on the sand to the west.",
    },
    "frostmere_dock": {
        "dock": "frostmere_dock",
        "name": "Frostmere Anchorage",
        "island": "frostmere",
        "island_name": "Frostmere",
        "lodestone_dock_room": "frostmere_docks_outside",
        "area_pack": "frostmere",
        "area_room_key": "fm_anchorage",
        "landing_room": "frostmere:fm_anchorage",
        "landing_name": "Ice-Locked Anchorage",
        "desc": "An anchorage cut into the shore ice of Frostmere, where northern traders tie up beside the frozen supply pier.",
    },
    "gloomhollow_isle_dock": {
        "dock": "gloomhollow_isle_dock",
        "name": "Gloomhollow Ferry Landing",
        "island": "gloomhollow_isle",
        "island_name": "Gloomhollow Isle",
        "lodestone_dock_room": None,
        "area_pack": "coastlines",
        "area_room_key": "cl_smugglers_landing",
        "landing_room": "coastlines:cl_smugglers_landing",
        "landing_name": "Smugglers' Landing",
        "desc": "A shaded landing on the Gloomhollow Isle shore, where a worn path leads inland toward the dark caverns.",
    },
    "highmarch_dock": {
        "dock": "highmarch_dock",
        "name": "Highmarch Small Harbor",
        "island": "highmarch",
        "island_name": "Highmarch",
        "lodestone_dock_room": None,
        "area_pack": "frostmere",
        "area_room_key": "fm_pier",
        "landing_room": "frostmere:fm_pier",
        "landing_name": "Frozen Supply Pier",
        "desc": "A small harbor tucked into the wooded coast of Highmarch, quiet except for the slap of water on old pilings.",
    },
}

DOCK_ALIASES: Dict[str, str] = {
    "valenholm": "valenholm_docks",
    "valenholm docks": "valenholm_docks",
    "capital": "valenholm_docks",
    "verdant": "verdant_holm_dock",
    "verdant holm": "verdant_holm_dock",
    "emerald": "verdant_holm_dock",
    "ravenmoor": "ravenmoor_dock",
    "sunward": "sunward_cape_dock",
    "sunward cape": "sunward_cape_dock",
    "southcape": "sunward_cape_dock",
    "north twin holm": "north_twin_holm_dock",
    "north twin": "north_twin_holm_dock",
    "south twin holm": "south_twin_holm_dock",
    "south twin": "south_twin_holm_dock",
    "frostmere": "frostmere_dock",
    "gloomhollow": "gloomhollow_isle_dock",
    "gloomhollow isle": "gloomhollow_isle_dock",
    "highmarch": "highmarch_dock",
}


def resolve_dock(name: str) -> str:
    """Return the dock id for a dock id, island id or plain island name."""
    if name is None:
        raise KeyError("no dock given")
    key = str(name).strip().lower().replace("-", " ")
    slug = key.replace(" ", "_")
    if slug in FERRY_DOCKS:
        return slug
    if key in DOCK_ALIASES:
        return DOCK_ALIASES[key]
    for dock_id, dock in FERRY_DOCKS.items():
        if slug == dock["island"] or slug == dock["area_room_key"]:
            return dock_id
        if slug == dock.get("lodestone_dock_room"):
            return dock_id
    raise KeyError("unknown ferry dock: %s" % name)


# ======================================================================
# 2. Ferry routes (each pair is stored as two directed routes)
# ======================================================================

#: One entry per island: fare in copper, crossing time, and the crews on each leg.
_ISLAND_LINES = [
    # island dock, fare, seconds, captain out, vessel out, captain back, vessel back
    ("verdant_holm_dock", 40, 180, "Captain Marisol Quen", "the Green Heron",
     "Captain Tomas Reed", "the Mossy Gull"),
    ("ravenmoor_dock", 60, 240, "Captain Hollis Vane", "the Black Cormorant",
     "Captain Hollis Vane", "the Black Cormorant"),
    ("sunward_cape_dock", 50, 300, "Captain Petra Sallow", "the Sunward Lark",
     "Captain Petra Sallow", "the Sunward Lark"),
    ("north_twin_holm_dock", 55, 330, "Captain Bram Ostley", "the Twin Lantern",
     "Captain Bram Ostley", "the Twin Lantern"),
    ("south_twin_holm_dock", 55, 345, "Captain Ines Corrow", "the Southwind Ketch",
     "Captain Ines Corrow", "the Southwind Ketch"),
    ("frostmere_dock", 80, 420, "Captain Ysolde Marr", "the Icebreaker Tern",
     "Captain Ysolde Marr", "the Icebreaker Tern"),
    ("gloomhollow_isle_dock", 70, 390, "Captain Dace Hollowell", "the Lantern Eel",
     "Captain Dace Hollowell", "the Lantern Eel"),
    ("highmarch_dock", 75, 400, "Captain Oren Falk", "the Highmarch Stag",
     "Captain Oren Falk", "the Highmarch Stag"),
]

#: Short coastal hops between neighbouring islands, also two way.
_COASTAL_LINES = [
    ("sunward_cape_dock", "north_twin_holm_dock", 15, 60, "Ferryman Cobb", "the Rowing Skiff"),
    ("north_twin_holm_dock", "south_twin_holm_dock", 15, 75, "Ferryman Della Pruitt", "the Tide Bridge Barge"),
    ("verdant_holm_dock", "gloomhollow_isle_dock", 30, 150, "Captain Sefa Ondra", "the Reed Cutter"),
]


def _route(origin: str, dest: str, fare: int, seconds: int, captain: str,
           vessel: str, prose: str) -> Dict[str, Any]:
    dest_dock = FERRY_DOCKS[dest]
    return {
        "route_id": "%s_to_%s" % (origin, dest),
        "origin_dock": origin,
        "destination_dock": dest,
        "destination_island": dest_dock["island"],
        "destination_name": dest_dock["name"],
        "destination_room_key": dest_dock["landing_room"],
        "destination_lodestone_room": dest_dock["lodestone_dock_room"],
        "fare_copper": int(fare),
        "newbie_fare_copper": 0,
        "crossing_seconds": int(seconds),
        "captain_name": captain,
        "vessel_name": vessel,
        "prose": prose,
    }


def _build_routes() -> Dict[str, Dict[str, Any]]:
    routes: Dict[str, Dict[str, Any]] = {}
    hub = FERRY_DOCKS[VALENHOLM_DOCK]["name"]
    for dock, fare, secs, cap_out, ship_out, cap_back, ship_back in _ISLAND_LINES:
        island = FERRY_DOCKS[dock]["island_name"]
        landing = FERRY_DOCKS[dock]["landing_name"]
        out = _route(
            VALENHOLM_DOCK, dock, fare, secs, cap_out, ship_out,
            "%s casts off from the %s, and %s carries you out across open water toward %s. "
            "Gulls follow the wake until the harbour falls behind, and the crossing ends at %s."
            % (ship_out[0].upper() + ship_out[1:], hub, cap_out, island, landing),
        )
        back = _route(
            dock, VALENHOLM_DOCK, fare, secs, cap_back, ship_back,
            "%s takes on passengers at %s, and %s steers %s back toward Valenholm. "
            "The city walls and harbour light rise ahead as the ferry glides in to the %s."
            % (ship_back[0].upper() + ship_back[1:], landing, cap_back, ship_back, hub),
        )
        routes[out["route_id"]] = out
        routes[back["route_id"]] = back
    for a, b, fare, secs, captain, vessel in _COASTAL_LINES:
        for origin, dest in ((a, b), (b, a)):
            r = _route(
                origin, dest, fare, secs, captain, vessel,
                "%s poles %s along the coast from %s to %s, close enough to shore to hear the surf on the rocks."
                % (captain, vessel, FERRY_DOCKS[origin]["name"], FERRY_DOCKS[dest]["name"]),
            )
            routes[r["route_id"]] = r
    return routes


FERRY_ROUTES: Dict[str, Dict[str, Any]] = _build_routes()


def fare_for_level(route: Dict[str, Any], level: int) -> int:
    """Ferry fare in copper. Levels 1 to 5 ride free."""
    if int(level) <= NEWBIE_FREE_FARE_MAX_LEVEL:
        return 0
    return int(route["fare_copper"])


def get_ferry_departures(dock: str, level: int = 1) -> List[Dict[str, Any]]:
    """List every ferry leaving a dock, with the fare for this traveller's level."""
    dock_id = resolve_dock(dock)
    out = []
    for route in FERRY_ROUTES.values():
        if route["origin_dock"] != dock_id:
            continue
        item = dict(route)
        item["fare_due_copper"] = fare_for_level(route, level)
        fare_text = "free" if item["fare_due_copper"] == 0 else "%d copper" % item["fare_due_copper"]
        item["board_text"] = "%s, bound for %s under %s. Fare: %s. Crossing: %d seconds." % (
            route["vessel_name"][0].upper() + route["vessel_name"][1:],
            route["destination_name"], route["captain_name"], fare_text, route["crossing_seconds"])
        out.append(item)
    out.sort(key=lambda r: r["destination_dock"])
    return out


def find_route(origin: str, destination: str) -> Optional[Dict[str, Any]]:
    """Return the direct route from origin to destination, or None."""
    o = resolve_dock(origin)
    d = resolve_dock(destination)
    return FERRY_ROUTES.get("%s_to_%s" % (o, d))


def board_ferry(traveller: Dict[str, Any], destination: str,
                origin: Optional[str] = None) -> Dict[str, Any]:
    """
    Board a ferry. traveller is a dict with keys dock (or location), level and
    copper. On success the traveller is moved to the destination dock and the
    fare is taken. Returns a result dict; never raises for normal refusals.
    """
    here = origin or traveller.get("dock") or traveller.get("location")
    try:
        o = resolve_dock(here)
    except KeyError:
        return {"ok": False, "reason": "not_at_dock",
                "message": "There is no ferry here. Find a ferry dock first."}
    try:
        d = resolve_dock(destination)
    except KeyError:
        return {"ok": False, "reason": "unknown_destination",
                "message": "No ferry sails to %s." % destination}
    if o == d:
        return {"ok": False, "reason": "same_dock",
                "message": "You are already at %s." % FERRY_DOCKS[d]["name"]}
    route = FERRY_ROUTES.get("%s_to_%s" % (o, d))
    if route is None:
        return {"ok": False, "reason": "no_direct_route",
                "message": "No ferry sails straight from %s to %s." % (
                    FERRY_DOCKS[o]["name"], FERRY_DOCKS[d]["name"])}
    level = int(traveller.get("level", 1))
    fare = fare_for_level(route, level)
    purse = int(traveller.get("copper", 0))
    if purse < fare:
        return {"ok": False, "reason": "not_enough_copper", "fare_copper": fare,
                "message": "%s asks %d copper for the crossing, and you have %d." % (
                    route["captain_name"], fare, purse)}
    traveller["copper"] = purse - fare
    traveller["dock"] = d
    traveller["location"] = FERRY_DOCKS[d]["landing_room"]
    if fare == 0 and level <= NEWBIE_FREE_FARE_MAX_LEVEL:
        fare_line = "%s waves you aboard for free, as every young traveller rides free." % route["captain_name"]
    else:
        fare_line = "You pay %s %d copper for the crossing." % (route["captain_name"], fare)
    return {
        "ok": True,
        "route_id": route["route_id"],
        "origin_dock": o,
        "destination_dock": d,
        "arrival_room_key": route["destination_room_key"],
        "fare_paid_copper": fare,
        "crossing_seconds": route["crossing_seconds"],
        "captain_name": route["captain_name"],
        "vessel_name": route["vessel_name"],
        "message": "%s %s You step ashore at %s." % (fare_line, route["prose"], FERRY_DOCKS[d]["name"]),
    }


def ferry_graph() -> Dict[str, List[str]]:
    """Directed adjacency list of the ferry network."""
    graph: Dict[str, List[str]] = {d: [] for d in FERRY_DOCKS}
    for route in FERRY_ROUTES.values():
        graph[route["origin_dock"]].append(route["destination_dock"])
    return graph


def reachable_docks(start: str) -> List[str]:
    """All docks reachable from start by ferry, following directed routes."""
    start_id = resolve_dock(start)
    graph = ferry_graph()
    seen = {start_id}
    stack = [start_id]
    while stack:
        cur = stack.pop()
        for nxt in graph[cur]:
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return sorted(seen)


def verify_ferry_connectivity() -> Dict[str, Any]:
    """Check every dock is reachable from Valenholm and can sail back."""
    from_hub = set(reachable_docks(VALENHOLM_DOCK))
    all_docks = set(FERRY_DOCKS)
    missing_out = sorted(all_docks - from_hub)
    missing_back = sorted(d for d in all_docks if VALENHOLM_DOCK not in reachable_docks(d))
    asymmetric = sorted(
        r["route_id"] for r in FERRY_ROUTES.values()
        if "%s_to_%s" % (r["destination_dock"], r["origin_dock"]) not in FERRY_ROUTES
    )
    return {
        "ok": not missing_out and not missing_back and not asymmetric,
        "dock_count": len(all_docks),
        "route_count": len(FERRY_ROUTES),
        "directed_leg_count": len(FERRY_ROUTES),
        "bidirectional_route_count": len(FERRY_ROUTES) // 2,
        "unreachable_from_valenholm": missing_out,
        "cannot_return_to_valenholm": missing_back,
        "one_way_routes": asymmetric,
    }


# ======================================================================
# 3. Central Square Guild Master Training Plaza
# ======================================================================

def _master(slug, guild, holm_name, master, kind, trains, unlocks=None, services=None):
    return {
        "guild": slug,
        "guild_name": guild,
        "holm_name": holm_name,
        "master_name": master,
        "kind": kind,
        "room_key": CENTRAL_SQUARE_ROOM_KEY,
        "room_name": CENTRAL_SQUARE_NAME,
        "trains": list(trains),
        "unlocks": list(unlocks or []),
        "services": list(services or []),
    }


CENTRAL_SQUARE_GUILD_MASTERS: Dict[str, Dict[str, Any]] = {
    # The 14 Alpha Guilds (classic names, with the HOLM guild name beside them).
    "abjurer": _master("abjurer", "Abjurer", "Aegisweaver", "Master Orin Vale", "alpha",
                       ["warding", "mastery of abjuration"]),
    "acrobat": _master("acrobat", "Acrobat", "Gilded Troupe", "Master Julian Ferris", "alpha",
                       ["tumbling", "storytelling", "mastery of acrobatics"]),
    "druid": _master("druid", "Druid", "Grovekeeper", "Master Rowan Ash", "alpha",
                     ["nature lore", "focus crystals", "mastery of druidism"]),
    "elemental": _master("elemental", "Elemental", "Stormbinder", "Master Lyra Storm", "alpha",
                         ["elemental lore", "mastery of elements"]),
    "evoker": _master("evoker", "Evoker", "Arcane Evoker", "Master Veyra Quill", "alpha",
                      ["evocation", "mastery of evocation"]),
    "lurker": _master("lurker", "Lurker", "Nightblade", "Master Vex Harrow", "alpha",
                      ["stealth", "backstab", "mastery of shadows"]),
    "martial_artist": _master("martial_artist", "Martial Artist", "Ashen Fist", "Master Kaelen Rho", "alpha",
                              ["unarmed combat", "inner peace", "mastery of martial arts"]),
    "necromancer": _master("necromancer", "Necromancer", "Ossuary", "Master Morvane Sallow", "alpha",
                           ["necromancy", "familiar binding", "mastery of necromancy"]),
    "psychics": _master("psychics", "Psychics", "Coven of Mind", "Master Sylas Orne", "alpha",
                        ["psionics", "mastery of the mind"]),
    "shapeshifter": _master("shapeshifter", "Shapeshifter", "Shapeshifter", "Master Fenris Holt", "alpha",
                            ["shapeshifting", "mastery of forms"]),
    "unraveller": _master("unraveller", "Unraveller", "Inquisitor of Dusk", "Master Corvus Dey", "alpha",
                          ["unravelling", "mastery of curses"]),
    "warrior": _master("warrior", "Warrior", "Ironbound", "Master Aldric Stone", "alpha",
                       ["attack", "parry", "weaponmaster"]),
    "weaver": _master("weaver", "Weaver", "Dawnweaver", "Master Helena Bright", "alpha",
                      ["healing", "mastery of weaving"], services=["reincarnate", "reborn"]),
    "woodsman": _master("woodsman", "Woodsman", "Sylvan Warden", "Master Edda Thorn", "alpha",
                        ["tracking", "foraging", "mastery of the wilds"]),
    # Elemental subguild.
    "lava_mage": _master(
        "lava_mage", "Lava Mage", "Magma Shaper", "Master Brakka Cinder", "subguild",
        ["mold lava", "mastery of lava"],
        unlocks=[{
            "skill": "mastery of lava", "threshold": 70,
            "unlock": "reboot_bound_volcanic_armor",
            "text": "Congratulations! Your mastery of lava has reached 70 percent. You can now mold volcanic armor and weapons of hardened lava. They are among the finest gear in the realm, but they crumble to ash at the next reboot.",
        }]),
    # Side and crafting guilds.
    "blacksmith": _master(
        "blacksmith", "Blacksmith", "Blacksmith", "Master Hobb Anvil", "crafting",
        ["repair", "forging", "mastery of forging"],
        unlocks=[{
            "skill": "repair", "threshold": 40,
            "unlock": "field_repair",
            "text": "Congratulations! Your repair skill has reached 40 percent. You can now patch battered gear in the field without a forge.",
        }],
        services=["repair", "temper"]),
    "enchanter": _master(
        "enchanter", "Enchanter", "Enchanter", "Master Isolde Rune", "crafting",
        ["enchanting", "identify", "mastery of enchanting"],
        services=["identify", "enchant armor", "empower weapon"]),
    "navigator": _master(
        "navigator", "Navigator", "Navigators' Guild", "Master Cassia Wayfinder", "side",
        ["navigation", "mastery of navigation"],
        unlocks=[{
            "skill": "navigation", "threshold": 60,
            "unlock": "chalk_sigil_lodestone_anchor",
            "text": "Congratulations! Your navigation has reached 60 percent. You can now draw a chalk sigil, a circle, an X or a glyph, and bind a lodestone to it. The lodestone will carry you back to that chalk mark for the rest of the reboot, unless someone scuffs the mark away.",
        }],
        services=["lodestone craft"]),
    "traveler": _master("traveler", "Traveler", "Travelers' Guild", "Master Pell Wander", "side",
                        ["travel lore", "campfire"]),
    "cartographer": _master("cartographer", "Cartographer", "Cartographers' Guild", "Master Odile Chart", "side",
                            ["cartography", "map making"]),
    "bartender": _master(
        "bartender", "Bartender", "Tavern Keeper", "Master Bruno Keg", "crafting",
        ["brewing", "mixing"],
        unlocks=[{
            "skill": "mixing", "threshold": 50,
            "unlock": "spiked_round_spotting",
            "text": "Congratulations! Your mixing has reached 50 percent. You can now tell when a drink has been tampered with, and brew festival rounds that lift a Bard's crowd.",
        }],
        services=["festival round"]),
    "alchemist": _master(
        "alchemist", "Alchemist", "Alchemists' Guild", "Master Petra Vial", "crafting",
        ["alchemy", "mastery of alchemy"],
        unlocks=[{
            "skill": "alchemy", "threshold": 50,
            "unlock": "undead_bomb_grafting",
            "text": "Congratulations! Your alchemy has reached 50 percent. You can now graft a healing potion with sanctified salt or silver filings to make an Undead Bomb, which blasts every undead in the room with holy fire.",
        }],
        services=["alchemist identify", "brew potion"]),
    "poisoncraft": _master(
        "poisoncraft", "Poisoncraft", "Poisoncraft Guild", "Master Silas Draught", "crafting",
        ["poisoncraft", "mastery of poisons"],
        unlocks=[{
            "skill": "poisoncraft", "threshold": 55,
            "unlock": "gas_vial_crafting",
            "text": "Congratulations! Your poisoncraft has reached 55 percent. You can now distill gas vials that burst into a choking cloud.",
        }]),
    "trap_assassin": _master(
        "trap_assassin", "Order of the Trap Assassin", "Order of the Trap Assassin", "Master Nyx Snare", "side",
        ["trap making", "mastery of traps"],
        unlocks=[{
            "skill": "trap making", "threshold": 60,
            "unlock": "corrupted_trap_lodestone",
            "text": "Congratulations! Your trap making has reached 60 percent. You can now corrupt a bound lodestone into a trap lodestone. Plant it or hurl it at a target, and three seconds later it yanks them to the room the stone is bound to.",
        }]),
    "healer": _master(
        "healer", "Healer", "Sun Mender", "Master Sabel Dawn", "subguild",
        ["healing", "mastery of healing"], services=["reincarnate", "reborn"]),
}

GUILD_MASTER_ALIASES: Dict[str, str] = {
    "navigators' guild": "navigator", "navigators guild": "navigator", "navigators": "navigator",
    "travelers' guild": "traveler", "travelers guild": "traveler", "travellers": "traveler",
    "cartographers' guild": "cartographer", "cartographers guild": "cartographer", "cartographers": "cartographer",
    "cartographers_guild": "cartographer",
    "order of the trap assassin": "trap_assassin", "trap assassin": "trap_assassin",
    "order_of_the_trap_assassin": "trap_assassin",
    "alchemy": "alchemist", "alchemists' guild": "alchemist",
    "lava mage": "lava_mage", "martial artist": "martial_artist",
    "poison craft": "poisoncraft",
}

ALPHA_GUILD_SLUGS = (
    "abjurer", "acrobat", "druid", "elemental", "evoker", "lurker", "martial_artist",
    "necromancer", "psychics", "shapeshifter", "unraveller", "warrior", "weaver", "woodsman",
)
SIDE_GUILD_SLUGS = (
    "lava_mage", "blacksmith", "enchanter", "navigator", "traveler", "cartographer",
    "bartender", "alchemist", "poisoncraft", "trap_assassin",
)


def resolve_guild_master(guild: str) -> str:
    key = str(guild).strip().lower()
    if key in CENTRAL_SQUARE_GUILD_MASTERS:
        return key
    if key in GUILD_MASTER_ALIASES:
        return GUILD_MASTER_ALIASES[key]
    slug = key.replace(" ", "_").replace("'", "")
    if slug in CENTRAL_SQUARE_GUILD_MASTERS:
        return slug
    for g, m in CENTRAL_SQUARE_GUILD_MASTERS.items():
        if key in (m["guild_name"].lower(), m["holm_name"].lower(), m["master_name"].lower()):
            return g
    raise KeyError("unknown guild master: %s" % guild)


def list_central_square_masters() -> List[Dict[str, Any]]:
    """Every Guild Master standing at Valenholm Central Square."""
    return [dict(m) for m in CENTRAL_SQUARE_GUILD_MASTERS.values()]


def _norm_skill(skill: str) -> str:
    return str(skill).strip().lower().replace("_", " ")


#: Training cost in copper per skill point, before the level 1 to 5 free rule.
TRAIN_COST_COPPER_PER_POINT = 2
SKILL_CAP = 100.0


def train_at_guild_master(player: Dict[str, Any], guild: str, skill: str,
                          points: float = 5.0) -> Dict[str, Any]:
    """
    Train a skill with the Guild Master of a guild at Central Square.
    player holds level, copper and a skills dict (skill name to percent).
    Returns the new skill value and any unlock announcements crossed.
    """
    try:
        g = resolve_guild_master(guild)
    except KeyError:
        return {"ok": False, "reason": "unknown_guild",
                "message": "No Guild Master here teaches %s." % guild}
    master = CENTRAL_SQUARE_GUILD_MASTERS[g]
    skill_key = _norm_skill(skill)
    trainable = [_norm_skill(s) for s in master["trains"]]
    if skill_key not in trainable:
        return {"ok": False, "reason": "skill_not_taught",
                "message": "%s does not teach %s. Ask about: %s." % (
                    master["master_name"], skill, ", ".join(master["trains"]))}
    skills = player.setdefault("skills", {})
    before = float(skills.get(skill_key, 0.0))
    if before >= SKILL_CAP:
        return {"ok": False, "reason": "already_maxed", "skill": skill_key, "value": before,
                "message": "%s nods. 'Your %s is already at its peak.'" % (master["master_name"], skill_key)}
    gain = max(0.0, float(points))
    after = min(SKILL_CAP, before + gain)
    level = int(player.get("level", 1))
    cost = 0 if level <= NEWBIE_FREE_FARE_MAX_LEVEL else int(round((after - before) * TRAIN_COST_COPPER_PER_POINT))
    purse = int(player.get("copper", 0))
    if purse < cost:
        return {"ok": False, "reason": "not_enough_copper", "cost_copper": cost,
                "message": "%s asks %d copper for that lesson, and you have %d." % (
                    master["master_name"], cost, purse)}
    player["copper"] = purse - cost
    skills[skill_key] = after
    announcements = []
    for unlock in master["unlocks"]:
        if _norm_skill(unlock["skill"]) == skill_key and before < unlock["threshold"] <= after:
            announcements.append({
                "guild": g,
                "master_name": master["master_name"],
                "skill": skill_key,
                "threshold": unlock["threshold"],
                "unlock": unlock["unlock"],
                "message": "%s smiles. '%s'" % (master["master_name"], unlock["text"]),
            })
    learned = player.setdefault("unlocks", [])
    for a in announcements:
        if a["unlock"] not in learned:
            learned.append(a["unlock"])
    return {
        "ok": True,
        "guild": g,
        "master_name": master["master_name"],
        "room_key": CENTRAL_SQUARE_ROOM_KEY,
        "skill": skill_key,
        "before": before,
        "after": after,
        "cost_copper": cost,
        "announcements": announcements,
        "message": "%s drills you in %s. Your %s rises from %g to %g percent." % (
            master["master_name"], skill_key, skill_key, before, after),
    }


# ======================================================================
# 4. NPC Guild Master fallback services vs. live player services
# ======================================================================

GUILD_MASTER_SERVICES: Dict[str, Dict[str, Any]] = {
    "repair": {"name": "Equipment Repair", "guild": "blacksmith", "npc_fallback": True,
               "npc_copper": 1200, "player_copper": 450},
    "temper": {"name": "Weapon Steel Tempering", "guild": "blacksmith", "npc_fallback": True,
               "npc_copper": 2500, "player_copper": 900},
    "identify": {"name": "Arcane Item Identification", "guild": "enchanter", "npc_fallback": True,
                 "npc_copper": 800, "player_copper": 250},
    "enchant armor": {"name": "Armor Enchantment", "guild": "enchanter", "npc_fallback": True,
                      "npc_copper": 3800, "player_copper": 1400},
    "empower weapon": {"name": "Weapon Empowerment", "guild": "enchanter", "npc_fallback": True,
                       "npc_copper": 4200, "player_copper": 1600},
    "alchemist identify": {"name": "Potion and Reagent Identification", "guild": "alchemist",
                           "npc_fallback": True, "npc_copper": 750, "player_copper": 200},
    "brew potion": {"name": "Custom Potion Distillation", "guild": "alchemist", "npc_fallback": True,
                    "npc_copper": 1500, "player_copper": 550},
    "lodestone craft": {"name": "Lodestone Creation", "guild": "navigator", "npc_fallback": True,
                        "npc_copper": 3000, "player_copper": 1100},
    "festival round": {"name": "Festival Mead Round", "guild": "bartender", "npc_fallback": True,
                       "npc_copper": 900, "player_copper": 300},
    "reincarnate": {"name": "Reincarnate", "guild": "healer", "npc_fallback": False,
                    "npc_copper": None, "player_copper": 2000},
    "reborn": {"name": "Reborn", "guild": "healer", "npc_fallback": False,
               "npc_copper": None, "player_copper": 2500},
}

SERVICE_ALIASES = {
    "blacksmith_repair": "repair", "blacksmith repair": "repair",
    "blacksmith_temper": "temper", "tempering": "temper",
    "enchanter_identify": "identify", "identification": "identify",
    "enchant_armor": "enchant armor", "enchanter_armor_enchant": "enchant armor",
    "enchanter_weapon_empower": "empower weapon",
    "alchemist_identify": "alchemist identify",
    "alchemist_potion_brew": "brew potion",
    "navigator_lodestone_craft": "lodestone craft",
    "bartender_festival_round": "festival round",
    "healer_reincarnate": "reincarnate", "healer_reborn": "reborn",
}


def resolve_service(service: str) -> str:
    key = str(service).strip().lower()
    if key in GUILD_MASTER_SERVICES:
        return key
    if key in SERVICE_ALIASES:
        return SERVICE_ALIASES[key]
    spaced = key.replace("_", " ")
    if spaced in GUILD_MASTER_SERVICES:
        return spaced
    raise KeyError("unknown guild service: %s" % service)


def request_guild_master_service(service: str, provider: str = "npc",
                                 player: Optional[Dict[str, Any]] = None,
                                 friend: bool = False) -> Dict[str, Any]:
    """
    Ask for a guild service from an NPC Guild Master (provider "npc") or from a
    live player crafter (provider "player"). NPC fallback costs more than the
    player price. Reincarnate and reborn are refused by NPC Guild Masters.
    If player is given and can pay, the copper is taken.
    """
    try:
        s = resolve_service(service)
    except KeyError:
        return {"ok": False, "allowed": False, "reason": "unknown_service",
                "message": "No guild offers %s." % service}
    if provider not in ("npc", "player"):
        raise ValueError("provider must be 'npc' or 'player'")
    svc = GUILD_MASTER_SERVICES[s]
    master = CENTRAL_SQUARE_GUILD_MASTERS[svc["guild"]]
    if provider == "npc" and not svc["npc_fallback"]:
        return {
            "ok": False, "allowed": False, "service": s, "provider": "npc",
            "cost_copper": None, "reason": "live_healer_required",
            "message": "%s shakes their head. '%s can only be done by a living Healer. No Guild Master can perform that rite for you.'" % (
                master["master_name"], svc["name"]),
        }
    if provider == "npc":
        cost = int(svc["npc_copper"])
        who = master["master_name"]
    else:
        cost = 0 if friend else int(svc["player_copper"])
        who = "the player crafter"
    result = {
        "ok": True, "allowed": True, "service": s, "service_name": svc["name"],
        "provider": provider, "cost_copper": cost, "guild": svc["guild"],
        "npc_copper": svc["npc_copper"], "player_copper": svc["player_copper"],
    }
    if player is not None:
        purse = int(player.get("copper", 0))
        if purse < cost:
            result.update({"ok": False, "reason": "not_enough_copper",
                           "message": "%s asks %d copper for %s, and you have %d." % (
                               who[0].upper() + who[1:], cost, svc["name"].lower(), purse)})
            return result
        player["copper"] = purse - cost
    if cost == 0:
        result["message"] = "%s does %s for you as a favour, free of charge." % (
            who[0].upper() + who[1:], svc["name"].lower())
    else:
        result["message"] = "%s performs %s for %d copper." % (
            who[0].upper() + who[1:], svc["name"].lower(), cost)
    return result
