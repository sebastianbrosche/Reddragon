"""
Hidden World Discoveries for HOLM.

Eighteen handcrafted secrets, shrines, and hidden caches tied to real named
areas and landmarks across Valenholm, Gnosis, the Misty Islands, and the outer
high-level realms.

The first character to uncover a secret is permanently recorded in the
discovery ledger and the Reboot Chronicle, earning a unique discovery title,
task points, and gold. Later explorers who investigate the same landmark still
receive a modest XP/gold reward and a note crediting the first discoverer.
"""

import json
import time
from datetime import datetime, timezone

DISCOVERY_CONF_KEY = "reddragon_world_discoveries"

DISCOVERIES = {
    "cloud_road_mason_mark": {
        "id": "cloud_road_mason_mark",
        "name": "The Longship Row Mason's Tally",
        "title": "Keeper of the Longship Row Ledger",
        "area": "Valenholm",
        "room_match": ("longship row",),
        "clue": "One loose kerbstone along Longship Row sits a fraction too level to be accidental.",
        "first_text": (
            "You pry up a suspiciously level kerbstone on Longship Row and uncover a brass mason's "
            "tally box. Inside are three tarnished coins and a list of every street watchman who "
            "owed the guild hall a drink in the first century."
        ),
        "repeat_text": (
            "You lift the loose kerbstone on Longship Row and find the empty brass tally box, "
            "already signed on the lid by {first}."
        ),
        "first_task_points": 5,
        "first_gold": 60,
        "repeat_gold": 20,
        "repeat_xp": 250,
    },
    "adventurer_guild_chalk_vault": {
        "id": "adventurer_guild_chalk_vault",
        "name": "The Guildmaster's Chalked Niche",
        "title": "Reader of the Guild Threshold",
        "area": "Valenholm",
        "room_match": ("adventurer guild entrance",),
        "clue": "Behind the notice board at the Adventurer Guild Entrance, old chalk marks point downward.",
        "first_text": (
            "Following a row of chalked arrows behind the notice board, you slide back a hollow "
            "oak panel. Inside lies a forgotten recruitment purse and a dry note reading: "
            "'For whoever actually checks behind the signs.'"
        ),
        "repeat_text": (
            "You find the hollow oak panel behind the notice board, though {first} already "
            "claimed the old recruitment purse."
        ),
        "first_task_points": 5,
        "first_gold": 75,
        "repeat_gold": 25,
        "repeat_xp": 300,
    },
    "gnosis_shrine_offering_bowl": {
        "id": "gnosis_shrine_offering_bowl",
        "name": "Gnosis's False-Bottomed Bowl",
        "title": "Curious Student of Gnosis",
        "area": "Gnosis",
        "room_match": ("gnosis's shrine", "gnosis shrine"),
        "clue": "The bronze offering bowl at Gnosis's Shrine rings hollow when tapped.",
        "first_text": (
            "You twist the rim of the bronze offering bowl at Gnosis's Shrine and the false bottom "
            "clicks free. Beneath it sits a neatly folded primer on surviving bad decisions, "
            "weighted down with starter gold."
        ),
        "repeat_text": (
            "You twist the false bottom of Gnosis's offering bowl. {first} already took the primer, "
            "leaving a few spare coins for the next attentive newcomer."
        ),
        "first_task_points": 5,
        "first_gold": 80,
        "repeat_gold": 25,
        "repeat_xp": 350,
    },
    "misty_dock_smuggler_ring": {
        "id": "misty_dock_smuggler_ring",
        "name": "The Tide-Ring Under Misty Islands Dock",
        "title": "Smuggler of the Misty Quay",
        "area": "Elf Forest of Misty Islands",
        "room_match": ("misty islands dock",),
        "clue": "An iron mooring ring beneath the planks of Misty Islands Dock is tied to a waxed cord.",
        "first_text": (
            "Hauling up the waxed cord beneath Misty Islands Dock brings a salt-sealed satchel "
            "out of the surf. Its elven ferry stamps are centuries out of date, but the gold "
            "inside spends just fine."
        ),
        "repeat_text": (
            "You haul up the waxed cord beneath Misty Islands Dock. The satchel was already "
            "opened by {first}, though a stray elven token still clings to the lining."
        ),
        "first_task_points": 8,
        "first_gold": 150,
        "repeat_gold": 45,
        "repeat_xp": 900,
    },
    "elven_watchtower_star_chart": {
        "id": "elven_watchtower_star_chart",
        "name": "The Ruined Watchtower Star-Plate",
        "title": "Watcher of the Canopy",
        "area": "Elf Forest of Misty Islands",
        "room_match": ("ruined elven watchtower",),
        "clue": "Silver leaf glints inside a split beam at the Ruined Elven Watchtower.",
        "first_text": (
            "Wedged inside a split cedar beam of the Ruined Elven Watchtower you find an etched "
            "silver star-plate aligning all three moons over the Misty Islands. The craftsmanship "
            "is absurdly fine for a tower nobody bothered to roof."
        ),
        "repeat_text": (
            "You inspect the silver star-plate in the Ruined Elven Watchtower, its margin "
            "already initialed by {first}."
        ),
        "first_task_points": 10,
        "first_gold": 200,
        "repeat_gold": 60,
        "repeat_xp": 1500,
    },
    "moonwell_clearing_reflection": {
        "id": "moonwell_clearing_reflection",
        "name": "The Sunken Sigil of the Moonwell",
        "title": "Witness of the Moonwell",
        "area": "Elf Forest of Misty Islands",
        "room_match": ("moonwell clearing",),
        "clue": "A pale sigil gleams below the waterline of The Moonwell Clearing.",
        "first_text": (
            "Reaching into the cold basin of The Moonwell Clearing, your fingers trace an unbroken "
            "ward-sigil carved into the bedstone. A quiet chime answers from the trees, and a "
            "weightless shimmer settles over your pack."
        ),
        "repeat_text": (
            "You trace the submerged ward-sigil in The Moonwell Clearing. The water remembers "
            "{first}'s touch, yet still offers a quiet measure of clarity."
        ),
        "first_task_points": 10,
        "first_gold": 220,
        "repeat_gold": 70,
        "repeat_xp": 1800,
    },
    "obsidian_charred_wayshrine": {
        "id": "obsidian_charred_wayshrine",
        "name": "The Ash-Sealed Reliquary of the Wayshrine",
        "title": "Pilgrim of the Charred Wayshrine",
        "area": "The Obsidian Rift",
        "room_match": ("charred wayshrine",),
        "clue": "The prayer alcove of the Charred Wayshrine smells faintly of unburned cedar.",
        "first_text": (
            "Brushing away fused volcanic glass inside the Charred Wayshrine reveals an intact "
            "cedar lockbox. Inside sit offerings left by miners who wisely decided not to walk "
            "any further into the Rift."
        ),
        "repeat_text": (
            "You uncover the cedar lockbox inside the Charred Wayshrine, already catalogued "
            "by {first}."
        ),
        "first_task_points": 12,
        "first_gold": 320,
        "repeat_gold": 90,
        "repeat_xp": 3500,
    },
    "obsidian_prism_alcove": {
        "id": "obsidian_prism_alcove",
        "name": "The Refracted Cache of Prism Alcove",
        "title": "Breaker of the Glass Cipher",
        "area": "The Obsidian Rift",
        "room_match": ("prism alcove",),
        "clue": "One obsidian facet in Prism Alcove throws a shadow where light should fall.",
        "first_text": (
            "You angle a loose basalt shard against the dark facet in Prism Alcove. A seam parts "
            "with a glassy snap, spilling vitrified coins and a surveyor's map of Karak's forge."
        ),
        "repeat_text": (
            "You trigger the glassy seam in Prism Alcove. {first} already lifted the surveyor's "
            "map, leaving behind a handful of vitrified coins."
        ),
        "first_task_points": 12,
        "first_gold": 350,
        "repeat_gold": 100,
        "repeat_xp": 4000,
    },
    "ashfall_blackened_obelisks": {
        "id": "ashfall_blackened_obelisks",
        "name": "The Unburnt Inscription of Ashfall",
        "title": "Scribe of the Blackened Obelisks",
        "area": "Ashfall Citadel",
        "room_match": ("blackened obelisks",),
        "clue": "Between two Blackened obelisks in Ashfall Citadel, the ash refuses to settle.",
        "first_text": (
            "Kneeling in the ash-free strip between the Blackened obelisks, you uncover a bronze "
            "plaque listing the Citadel's original defenders. Someone paid good gold to have their "
            "names outlast the fire."
        ),
        "repeat_text": (
            "You read the bronze defenders' plaque between the Blackened obelisks, first "
            "recorded for the Chronicle by {first}."
        ),
        "first_task_points": 14,
        "first_gold": 400,
        "repeat_gold": 110,
        "repeat_xp": 5000,
    },
    "ashfall_overlook_brazier": {
        "id": "ashfall_overlook_brazier",
        "name": "The Cold Cinder Stash at the Brazier",
        "title": "Keeper of the Overlook Flame",
        "area": "Ashfall Citadel",
        "room_match": ("overlook brazier",),
        "clue": "The iron pedestal of the Overlook brazier hides a recessed ash-drawer.",
        "first_text": (
            "You wrench open the jammed ash-drawer beneath the Overlook brazier. Inside rests a "
            "signal-warden's purse and a slate ordering the garrison never to light the third beacon."
        ),
        "repeat_text": (
            "You open the ash-drawer beneath the Overlook brazier, where {first} already took "
            "the warden's slate."
        ),
        "first_task_points": 14,
        "first_gold": 420,
        "repeat_gold": 120,
        "repeat_xp": 5500,
    },
    "frostspire_prayer_cairn": {
        "id": "frostspire_prayer_cairn",
        "name": "The Frozen Vows of the Prayer-Ribbon Cairn",
        "title": "Listener of the Frostspire Cairn",
        "area": "Frostspire Crags",
        "room_match": ("prayer-ribbon cairn", "prayer ribbon cairn"),
        "clue": "A waxed bone tube is knotted deep inside the Prayer-ribbon cairn.",
        "first_text": (
            "Working frozen knots loose from the Prayer-ribbon cairn, you draw out a bone tube "
            "packed with mountaineers' vows and stamped silver-gold trade bars."
        ),
        "repeat_text": (
            "You inspect the bone tube inside the Prayer-ribbon cairn, its vows already "
            "transcribed by {first}."
        ),
        "first_task_points": 15,
        "first_gold": 480,
        "repeat_gold": 130,
        "repeat_xp": 6500,
    },
    "drowned_emerald_rose_window": {
        "id": "drowned_emerald_rose_window",
        "name": "The Lead-Sealed Chalice of the Rose Window",
        "title": "Diver of the Emerald Rose",
        "area": "The Drowned Reliquary",
        "room_match": ("emerald rose window",),
        "clue": "Behind the lowest mullion of the Emerald rose window, a leaden cap gleams dry.",
        "first_text": (
            "Prying free the leaden cap behind the Emerald rose window uncovers an air-tight "
            "niche holding a dry velvet pouch and a choir-ledger from before the sea claimed the nave."
        ),
        "repeat_text": (
            "You check the dry niche behind the Emerald rose window, already opened by {first}."
        ),
        "first_task_points": 16,
        "first_gold": 550,
        "repeat_gold": 150,
        "repeat_xp": 8000,
    },
    "drowned_mussel_columns": {
        "id": "drowned_mussel_columns",
        "name": "The Tidal Vault of the Mussel Columns",
        "title": "Archivist of the Drowned Nave",
        "area": "The Drowned Reliquary",
        "room_match": ("mussel-choked columns", "mussel choked columns"),
        "clue": "One column in the Mussel-choked columns carries carved numbers beneath the shells.",
        "first_text": (
            "Scraping mussels from the numbered column exposes a brass turn-key. Turning it pops "
            "a sunken floor tile concealing dry reliquary coins."
        ),
        "repeat_text": (
            "You turn the brass key in the Mussel-choked columns; {first} already cleared the "
            "main stash, leaving a modest tithe behind."
        ),
        "first_task_points": 16,
        "first_gold": 580,
        "repeat_gold": 160,
        "repeat_xp": 8500,
    },
    "fallen_stars_astral_cairn": {
        "id": "fallen_stars_astral_cairn",
        "name": "The Meteorite Core of the Astral Cairn",
        "title": "Cartographer of Fallen Stars",
        "area": "Throne of Fallen Stars",
        "room_match": ("astral cairn",),
        "clue": "The stones of the Astral Cairn lean inward toward a humming iron core.",
        "first_text": (
            "Lifting the capstone of the Astral Cairn reveals a warm meteorite core engraved with "
            "the orbits of four moons, not three. Whoever carved it knew something the current sky "
            "refuses to admit."
        ),
        "repeat_text": (
            "You study the four-moon meteorite core inside the Astral Cairn, first charted by {first}."
        ),
        "first_task_points": 20,
        "first_gold": 800,
        "repeat_gold": 220,
        "repeat_xp": 15000,
    },
    "fallen_stars_navigators_crypt": {
        "id": "fallen_stars_navigators_crypt",
        "name": "The Sextant of the Navigator's Crypt",
        "title": "Heir to the Star-Navigator",
        "area": "Throne of Fallen Stars",
        "room_match": ("navigator's crypt", "navigators crypt"),
        "clue": "An unmarked plinth in the Navigator's Crypt holds a brass indentation shaped like a sextant.",
        "first_text": (
            "Pressing the brass indentation in the Navigator's Crypt slides open a velvet-lined "
            "drawer filled with celestial bearings and a navigator's stipend."
        ),
        "repeat_text": (
            "You open the hidden drawer in the Navigator's Crypt, already entered into the "
            "Chronicle by {first}."
        ),
        "first_task_points": 20,
        "first_gold": 850,
        "repeat_gold": 240,
        "repeat_xp": 16000,
    },
    "void_citadel_inverted_foyer": {
        "id": "void_citadel_inverted_foyer",
        "name": "The Ceiling-Key of the Inverted Foyer",
        "title": "Walker of the Upside-Down Hall",
        "area": "The Void-Torn Citadel",
        "room_match": ("inverted foyer",),
        "clue": "A chandelier bolt in the Inverted Foyer hangs upward instead of down.",
        "first_text": (
            "You reach up and twist the inverted chandelier bolt. A pocket of folded space unzips "
            "at your boots, dropping an intact steward's coffer that forgot which century it belonged to."
        ),
        "repeat_text": (
            "You twist the inverted bolt in the Inverted Foyer. {first} already emptied the "
            "steward's coffer, though the residual planar static still sharpens your senses."
        ),
        "first_task_points": 22,
        "first_gold": 1000,
        "repeat_gold": 280,
        "repeat_xp": 22000,
    },
    "primordial_first_tide_shrine": {
        "id": "primordial_first_tide_shrine",
        "name": "The Salt-Glass Tablet of the First Tide",
        "title": "Witness of the First Tide",
        "area": "The Primordial Maw",
        "room_match": ("first tide shrine",),
        "clue": "Beneath the altar of the First Tide Shrine, salt crystals have grown around a tablet.",
        "first_text": (
            "Chipping away ancient salt-glass beneath the First Tide Shrine frees a pristine "
            "slate recording the day the ocean first filled the Maw. The Chronicle will want "
            "every word of this."
        ),
        "repeat_text": (
            "You read the salt-glass tablet at the First Tide Shrine, already claimed for "
            "history by {first}."
        ),
        "first_task_points": 25,
        "first_gold": 1400,
        "repeat_gold": 350,
        "repeat_xp": 35000,
    },
    "primordial_genesis_reliquary": {
        "id": "primordial_genesis_reliquary",
        "name": "The Unfinished Seal of the Genesis Reliquary",
        "title": "Keeper of the Genesis Seal",
        "area": "The Primordial Maw",
        "room_match": ("genesis reliquary",),
        "clue": "One brass gear in the Genesis Reliquary turns against the current of the rest.",
        "first_text": (
            "Halting the counter-turning gear in the Genesis Reliquary pops open a blueprint "
            "cylinder etched with the World-Engine's tolerance notes and a cache of antique gold."
        ),
        "repeat_text": (
            "You inspect the blueprint cylinder in the Genesis Reliquary, first unlocked by {first}."
        ),
        "first_task_points": 25,
        "first_gold": 1500,
        "repeat_gold": 400,
        "repeat_xp": 40000,
    },
}


def _load_ledger():
    try:
        from evennia.server.models import ServerConfig
        raw = ServerConfig.objects.conf(DISCOVERY_CONF_KEY, default="")
        if raw:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def _save_ledger(data):
    try:
        from evennia.server.models import ServerConfig
        ServerConfig.objects.conf(DISCOVERY_CONF_KEY, value=json.dumps(data))
    except Exception:
        pass


def clear_ledger():
    """Test helper: wipe the persistent discovery ledger."""
    _save_ledger({})


def _moon_stamp():
    try:
        from world import celestial
        st = celestial.sky_state()
        moons = st.get("moons") or []
        if moons:
            m = max(moons, key=lambda x: float(x.get("illumination", 0.0)))
            return "%s %s" % (m.get("phase", "Waxing"), m.get("name", "Silver Moon"))
    except Exception:
        pass
    return "quiet sky"


def match_room_discovery(room):
    """Return the discovery spec matching room, or None."""
    if room is None:
        return None
    db = getattr(room, "db", None)
    explicit = getattr(db, "discovery_id", None) if db else None
    if explicit and explicit in DISCOVERIES:
        return DISCOVERIES[explicit]

    haystack = " ".join(
        str(x or "").lower()
        for x in (
            getattr(room, "key", ""),
            getattr(db, "landmark", "") if db else "",
            getattr(db, "short_name", "") if db else "",
        )
    )
    for spec in DISCOVERIES.values():
        for needle in spec["room_match"]:
            if needle in haystack:
                return spec
    return None


def _area_hint(room, ledger):
    """If the room's area has undiscovered secrets elsewhere, return one subtle clue."""
    db = getattr(room, "db", None)
    area = str(getattr(db, "area_name", "") or "").strip().lower() if db else ""
    if not area:
        return ""
    for did, spec in DISCOVERIES.items():
        if spec["area"].lower() == area and did not in ledger:
            return "Word says something in %s still waits to be noticed: %s" % (spec["area"], spec["clue"])
    return ""


def investigate_room(character, room=None):
    """Investigate a room for hidden discoveries.

    Returns a dict with status in ('none', 'already', 'first', 'repeat') and message.
    """
    room = room if room is not None else getattr(character, "location", None)
    if room is None:
        return {"status": "none", "message": "You investigate the void. The void declines to cooperate."}

    ledger = _load_ledger()
    spec = match_room_discovery(room)
    if spec is None:
        hint = _area_hint(room, ledger)
        msg = "You search every seam and shadow here, but find nothing hidden."
        if hint:
            msg += "\n" + hint
        return {"status": "none", "message": msg}

    did = spec["id"]
    char_name = str(getattr(character, "key", "an explorer") or "an explorer").strip()
    existing = ledger.get(did)

    if existing is None:
        # First discoverer ever!
        today = datetime.fromtimestamp(time.time(), tz=timezone.utc).strftime("%Y-%m-%d")
        moon = _moon_stamp()
        ledger[did] = {
            "id": did,
            "name": spec["name"],
            "title": spec["title"],
            "area": spec["area"],
            "first_discoverer": char_name,
            "discovered_at": today,
            "moon": moon,
            "discoverers": [char_name],
        }
        _save_ledger(ledger)

        tp = int(spec["first_task_points"])
        gold = int(spec["first_gold"])
        cdb = getattr(character, "db", None)
        if cdb is not None:
            cdb.task_points = int(getattr(cdb, "task_points", 0) or 0) + tp
            cdb.gold = int(getattr(cdb, "gold", 0) or 0) + gold
            dtitles = list(getattr(cdb, "discovery_titles", None) or [])
            if spec["title"] not in dtitles:
                dtitles.append(spec["title"])
            cdb.discovery_titles = dtitles
            # Also add to general titles list if the character uses one.
            titles = getattr(cdb, "titles", None)
            if isinstance(titles, list) and spec["title"] not in titles:
                titles.append(spec["title"])
                cdb.titles = titles

        try:
            from world import chronicle
            chronicle.record_discovery(char_name, spec["name"], spec["area"])
        except Exception:
            pass

        msg = (
            "|y[First Discovery]|n %s\n%s\n"
            "You are the first to uncover this secret. Earned title '%s', +%d task points, and +%d gold."
            % (spec["name"], spec["first_text"], spec["title"], tp, gold)
        )
        return {
            "status": "first",
            "discovery_id": did,
            "name": spec["name"],
            "title": spec["title"],
            "task_points": tp,
            "gold": gold,
            "message": msg,
        }

    # Already discovered by someone.
    discoverers = list(existing.get("discoverers") or [])
    if char_name in discoverers:
        return {
            "status": "already",
            "discovery_id": did,
            "name": spec["name"],
            "first_discoverer": existing.get("first_discoverer"),
            "message": "You have already logged '%s' here. Nothing else hides in the stonework." % spec["name"],
        }

    discoverers.append(char_name)
    existing["discoverers"] = discoverers
    ledger[did] = existing
    _save_ledger(ledger)

    gold = int(spec["repeat_gold"])
    xp = int(spec["repeat_xp"])
    cdb = getattr(character, "db", None)
    if cdb is not None:
        cdb.gold = int(getattr(cdb, "gold", 0) or 0) + gold
        cdb.xp = int(getattr(cdb, "xp", 0) or 0) + xp

    first_name = existing.get("first_discoverer") or "an earlier explorer"
    body = spec["repeat_text"].format(first=first_name)
    msg = (
        "|c[Discovery]|n %s\n%s\n"
        "First uncovered by %s. You gain +%d XP and +%d gold."
        % (spec["name"], body, first_name, xp, gold)
    )
    return {
        "status": "repeat",
        "discovery_id": did,
        "name": spec["name"],
        "first_discoverer": first_name,
        "xp": xp,
        "gold": gold,
        "message": msg,
    }


def render_discovery_log():
    """Render the world's discovery ledger without spoiling undiscovered locations."""
    ledger = _load_ledger()
    total = len(DISCOVERIES)
    found = len(ledger)
    lines = ["|yWorld Discoveries|n (%d of %d uncovered)" % (found, total)]
    if not ledger:
        lines.append("No hidden secrets have been claimed yet. Use 'investigate' at landmarks worth a second look.")
    else:
        for did, entry in sorted(ledger.items(), key=lambda kv: kv[1].get("discovered_at", "")):
            lines.append(
                "  %s (%s) | First found by %s on %s (%d total)"
                % (
                    entry.get("name", did),
                    entry.get("area", ""),
                    entry.get("first_discoverer", "unknown"),
                    entry.get("discovered_at", ""),
                    len(entry.get("discoverers") or []),
                )
            )
    remaining = total - found
    if remaining > 0:
        lines.append("%d secrets still wait across HOLM." % remaining)
    return "\n".join(lines)
