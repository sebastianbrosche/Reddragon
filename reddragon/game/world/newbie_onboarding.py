"""
Level 0 to 10 newbie onboarding, fast race picker, solo progression routes,
and contextual post-kill hint engine for HOLM (pure Python, no Evennia runtime).
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Tuple

try:
    from world.races import STARTER_RACES as _CANONICAL_STARTER_RACES
except Exception:  # pragma: no cover
    try:
        from .races import STARTER_RACES as _CANONICAL_STARTER_RACES
    except Exception:
        _CANONICAL_STARTER_RACES = []


MUD_WIDTH = 78

# Curated 12 flagship starter races shown in the default quick-pick table.
# All 27 canonical starter races remain selectable via choose_race() and races all.
FEATURED_RACE_KEYS: Tuple[str, ...] = (
    "human",
    "dwarf",
    "elf",
    "drow",
    "troll",
    "giant",
    "hobbit",
    "goblin",
    "mindflayer",
    "minotaur",
    "phoenix",
    "vampire",
)

# Concise 1-line identity and natural affinity for every canonical starter race.
_RACE_META: Dict[str, Tuple[str, str, str]] = {
    "cromagnon": ("Iron-boned primal brawler, shrugs off blows.", "Fighter / Knight", "bruiser"),
    "drow": ("Underworld blade and spellcaster; heals in dark.", "Rogue / Evoker", "caster"),
    "dwarf": ("Stout tunnel-fighter, poison-hardy and steady.", "Knight / Fighter", "bruiser"),
    "elf": ("Ageless forest-born with keen wisdom and grace.", "Healer / Ranger", "caster"),
    "ent": ("Slow-striding barkskin elder of deep roots.", "Healer / Knight", "balanced"),
    "faerie": ("Quicksilver sylph, fragile frame, bright magic.", "Evoker / Healer", "caster"),
    "gargoyle": ("Stone-winged scholar of storm and arcane craft.", "Evoker / Psychic", "caster"),
    "giant": ("Towering colossus built to crush front lines.", "Fighter / Knight", "bruiser"),
    "gnome": ("Sharp-witted tinkerer with deep spiritual focus.", "Healer / Psychic", "caster"),
    "goblin": ("Wiry scrapper, quick feet and fast leveling.", "Martial / Rogue", "nimble"),
    "grorrark": ("Fanged pack-stalker with ruthless melee tempo.", "Martial / Fighter", "nimble"),
    "halfelf": ("Versatile wanderer bridging steel and wildcraft.", "Ranger / Rogue", "balanced"),
    "hobbit": ("Nimble burrow-folk with unmatched reflexes.", "Rogue / Martial", "nimble"),
    "human": ("Adaptable all-rounder with zero stat drawbacks.", "Any Guild", "balanced"),
    "kobold": ("Scrappy tunnel-runner with the fastest XP rate.", "Rogue / Ranger", "nimble"),
    "leprechaun": ("Lucky trickster who levels faster than peers.", "Rogue / Evoker", "balanced"),
    "lizardman": ("Scaled marsh-hunter with tough hide and poise.", "Ranger / Knight", "balanced"),
    "mindflayer": ("Psionic abyss-scholar of unmatched mental power.", "Psychic / Evoker", "caster"),
    "minotaur": ("Horned labyrinth-charger with heavy muscle.", "Fighter / Knight", "bruiser"),
    "ogier": ("Swift-footed giantkin built for relentless strikes.", "Martial / Fighter", "nimble"),
    "phoenix": ("Ash-born flame-singer attuned to arcane surge.", "Evoker / Psychic", "caster"),
    "snakeman": ("Cold-blooded arcane striker of ancient vaults.", "Evoker / Psychic", "caster"),
    "thrikhren": ("Four-armed chitin savant of mind and spell.", "Evoker / Psychic", "caster"),
    "troll": ("Hulking brute with fearsome strength and grit.", "Fighter / Knight", "bruiser"),
    "vampire": ("Night-blooded aristocrat of shadow and intellect.", "Evoker / Rogue", "caster"),
    "vinnipier": ("Silver-tongued duelist with razor-fast hands.", "Rogue / Martial", "nimble"),
    "xorn": ("Earth-born juggernaut with stone-dense muscle.", "Fighter / Knight", "bruiser"),
    "ettin": ("Two-headed giant that wears two helmets.", "Fighter / Knight", "bruiser"),
}

_FALLBACK_STATS: Dict[str, Dict[str, int]] = {
    "human": {"STR": 10, "DEX": 10, "CON": 10, "INT": 10, "WIS": 10, "CHA": 10},
    "dwarf": {"STR": 12, "DEX": 11, "CON": 12, "INT": 8, "WIS": 11, "CHA": 10},
    "elf": {"STR": 10, "DEX": 11, "CON": 10, "INT": 10, "WIS": 13, "CHA": 13},
    "drow": {"STR": 11, "DEX": 12, "CON": 10, "INT": 11, "WIS": 12, "CHA": 13},
    "troll": {"STR": 14, "DEX": 10, "CON": 14, "INT": 6, "WIS": 6, "CHA": 8},
    "giant": {"STR": 14, "DEX": 10, "CON": 14, "INT": 7, "WIS": 6, "CHA": 9},
    "hobbit": {"STR": 9, "DEX": 14, "CON": 11, "INT": 10, "WIS": 9, "CHA": 10},
    "goblin": {"STR": 10, "DEX": 12, "CON": 10, "INT": 9, "WIS": 9, "CHA": 9},
    "mindflayer": {"STR": 8, "DEX": 9, "CON": 8, "INT": 14, "WIS": 14, "CHA": 7},
    "minotaur": {"STR": 13, "DEX": 12, "CON": 13, "INT": 7, "WIS": 7, "CHA": 9},
    "phoenix": {"STR": 9, "DEX": 10, "CON": 9, "INT": 12, "WIS": 10, "CHA": 12},
    "vampire": {"STR": 10, "DEX": 10, "CON": 12, "INT": 14, "WIS": 12, "CHA": 9},
}


def _stat_profile_tag(stats: Dict[str, int]) -> str:
    """Build a compact stat summary highlighting highest stats."""
    ranked = sorted(stats.items(), key=lambda kv: (-kv[1], kv[0]))
    top = [f"{k}{v}" for k, v in ranked[:3] if v > 10]
    if not top:
        return "Balanced 10"
    return " ".join(top[:2])


def _build_playable_races() -> Dict[str, Dict[str, Any]]:
    races: Dict[str, Dict[str, Any]] = {}
    if _CANONICAL_STARTER_RACES:
        for entry in _CANONICAL_STARTER_RACES:
            key = entry["name"].strip().lower()
            identity, affinity, kit_style = _RACE_META.get(
                key,
                ("Hardy wanderer of the Valenholm islands.", "Any Guild", "balanced"),
            )
            stats = dict(entry["stats"])
            iom = dict(entry.get("iom") or {})
            races[key] = {
                "key": key,
                "name": entry["name"],
                "stats": stats,
                "stat_profile": _stat_profile_tag(stats),
                "identity": identity,
                "affinity": affinity,
                "kit_style": kit_style,
                "exp_rate": int(iom.get("exp", 100)),
                "darkvision": bool(iom.get("dark", False)),
                "best_guilds": list(entry.get("best_guilds") or []),
            }
    else:  # pragma: no cover
        for key, stats in _FALLBACK_STATS.items():
            identity, affinity, kit_style = _RACE_META[key]
            races[key] = {
                "key": key,
                "name": key.capitalize(),
                "stats": dict(stats),
                "stat_profile": _stat_profile_tag(stats),
                "identity": identity,
                "affinity": affinity,
                "kit_style": kit_style,
                "exp_rate": 100,
                "darkvision": key in ("dwarf", "elf", "drow", "goblin", "troll", "vampire"),
                "best_guilds": [],
            }
    return races


PLAYABLE_RACES: Dict[str, Dict[str, Any]] = _build_playable_races()


def _resolve_race_key(race_key: str) -> str:
    raw = (race_key or "").strip().lower()
    if not raw:
        raise ValueError("Specify a race name. Type 'races' to see starter options.")
    if raw in PLAYABLE_RACES:
        return raw
    matches = [k for k in sorted(PLAYABLE_RACES) if k.startswith(raw)]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        names = ", ".join(PLAYABLE_RACES[k]["name"] for k in matches[:5])
        raise ValueError(f"Ambiguous race '{race_key}'. Matches: {names}.")
    raise ValueError(f"Unknown race '{race_key}'. Type 'races' to see starter options.")


def format_race_menu(show_all: bool = False) -> str:
    """Render a tight, scannable 78-char race selection table."""
    if show_all:
        keys = sorted(PLAYABLE_RACES.keys())
        title = f"CHOOSE YOUR RACE ({len(keys)} Starter Races)"
    else:
        keys = [k for k in FEATURED_RACE_KEYS if k in PLAYABLE_RACES]
        title = f"CHOOSE YOUR RACE ({len(keys)} Quick Picks of {len(PLAYABLE_RACES)})"

    lines = [
        title,
        "-" * MUD_WIDTH,
        f"{'Race':<11} {'Stats':<11} {'Affinity':<17} {'Identity'}",
        "-" * MUD_WIDTH,
    ]
    for key in keys:
        r = PLAYABLE_RACES[key]
        name = r["name"][:11]
        prof = r["stat_profile"][:11]
        aff = r["affinity"][:17]
        ident = r["identity"]
        max_ident = MUD_WIDTH - 42
        if len(ident) > max_ident:
            ident = ident[: max_ident - 3].rstrip() + "..."
        lines.append(f"{name:<11} {prof:<11} {aff:<17} {ident}")

    lines.append("-" * MUD_WIDTH)
    if show_all:
        lines.append("Type: choose <race>   (example: choose human)")
    else:
        lines.append(
            f"Type: choose <race>   |   'races all' for all {len(PLAYABLE_RACES)} starter races"
        )
    return "\n".join(lines)


def starter_kit_for_race(race_key: str) -> Dict[str, Any]:
    """Return a zero-friction Level 1 starter kit ready for immediate combat."""
    key = _resolve_race_key(race_key)
    race = PLAYABLE_RACES[key]
    style = race["kit_style"]

    weapons = {
        "bruiser": {
            "key": "starter_iron_handaxe",
            "name": "Iron Handaxe",
            "damage": (4, 8),
            "weight_kg": 1.6,
            "range_band": "close",
        },
        "nimble": {
            "key": "starter_shortblade",
            "name": "Balanced Shortblade",
            "damage": (3, 7),
            "weight_kg": 0.9,
            "range_band": "close",
        },
        "caster": {
            "key": "starter_ash_staff",
            "name": "Ashwood Focus Staff",
            "damage": (3, 6),
            "weight_kg": 1.2,
            "range_band": "mid",
        },
        "balanced": {
            "key": "starter_longsword",
            "name": "Well-Worn Longsword",
            "damage": (4, 7),
            "weight_kg": 1.4,
            "range_band": "close",
        },
    }
    armors = {
        "caster": {
            "key": "starter_travel_tunic",
            "name": "Weathered Travel Tunic",
            "armor_value": 3,
            "weight_kg": 1.5,
        },
        "default": {
            "key": "starter_leather_jerkin",
            "name": "Patched Leather Jerkin",
            "armor_value": 5,
            "weight_kg": 2.8,
        },
    }

    weapon = dict(weapons.get(style, weapons["balanced"]))
    armor = dict(armors["caster"] if style == "caster" else armors["default"])
    light = {
        "key": "starter_brass_lantern",
        "name": "Brass Oil Lantern",
        "weight_kg": 0.6,
        "lit": True,
    }
    return {
        "race_key": key,
        "race_name": race["name"],
        "level": 1,
        "start_room": "Valenholm, Adventurers' Guild Entrance",
        "copper": 25,
        "weapon": weapon,
        "armor": armor,
        "light": light,
        "supplies": [
            {"key": "starter_waterskin", "name": "Leather Waterskin", "weight_kg": 1.0},
            {"key": "starter_bread", "name": "Ration Bread", "weight_kg": 0.3},
        ],
    }


def choose_race(race_key: str) -> Dict[str, Any]:
    """Select a starter race and return the ready-to-play character bundle."""
    key = _resolve_race_key(race_key)
    race = PLAYABLE_RACES[key]
    kit = starter_kit_for_race(key)
    return {
        "race_key": key,
        "race_name": race["name"],
        "stats": dict(race["stats"]),
        "stat_profile": race["stat_profile"],
        "identity": race["identity"],
        "affinity": race["affinity"],
        "exp_rate": race["exp_rate"],
        "darkvision": race["darkvision"],
        "starter_kit": kit,
        "confirmation": (
            f"You take form as a {race['name']} ({race['stat_profile']}, affinity: {race['affinity']}). "
            f"Equipped: {kit['weapon']['name']}, {kit['armor']['name']}, {kit['light']['name']}, 25 copper."
        ),
    }


def format_arrival_brief(player_name: str, race_key: str) -> str:
    """Return a crisp 4-line arrival brief so a brand-new player fights within 2 minutes."""
    name = (player_name or "Traveler").strip() or "Traveler"
    kit = starter_kit_for_race(race_key)
    lines = [
        (
            f"Welcome to Valenholm, {name} the {kit['race_name']}. "
            f"You stand at the Adventurers' Guild Entrance with your "
            f"{kit['weapon']['name']}, {kit['armor']['name']}, {kit['light']['name']}, and {kit['copper']} copper."
        ),
        "1. Achman the Judge sits east of here: type 'ask achman ...' for routes, gear, or lore.",
        "2. Type 'help' from any room for commands, combat, and survival basics.",
        "3. Step out into Valenholm Outskirts or Old Sewers and type 'kill <mob>' to fight right away.",
    ]
    return "\n".join(lines)


# Level 0 to 10 solo progression roadmap using real monsters from bestiary_low_mid.py
# and The Sunken Ossuary of Valenholm (Floor 1) from dungeons_flagship.py.
NEWBIE_ROUTES: Tuple[Dict[str, Any], ...] = (
    {
        "band": "0-2",
        "min_level": 0,
        "max_level": 2,
        "hunting_ground": "Valenholm Outskirts & Old Sewers (Upper Grates)",
        "dungeon_entry": None,
        "targets": [
            {"key": "gutter_vole", "name": "Gutter Vole", "level": 1},
            {"key": "mossback_hare", "name": "Mossback Hare", "level": 1},
            {"key": "dockyard_wharf_rat", "name": "Dockyard Wharf Rat", "level": 2},
        ],
        "priority": (
            "Practice 'kill <mob>', 'loot corpse', and 'rest'. Visit Achman east of "
            "the Guild Entrance and type 'advance' as soon as you earn Level 2 (about 5 minutes)."
        ),
        "moon_crystal_note": (
            "Newbies (Levels 1 to 15) can find Moon-Crystals here. Keep them to trade "
            "with veterans and crafters rather than selling them cheap."
        ),
        "escape_command": "warp",
    },
    {
        "band": "3-4",
        "min_level": 3,
        "max_level": 4,
        "hunting_ground": "Old Sewers & Highland Edge",
        "dungeon_entry": None,
        "targets": [
            {"key": "drain_slimelet", "name": "Drain Slimelet", "level": 3},
            {"key": "alley_mongrel", "name": "Alley Mongrel", "level": 4},
            {"key": "barrow_bone_rat", "name": "Barrow Bone Rat", "level": 4},
        ],
        "priority": (
            "Visit the Hall of Guild Masters (southwest of the Guild Entrance), join a Guild, "
            "train one Stable core ability, and replace your starter weapon from drops."
        ),
        "moon_crystal_note": (
            "Hunt solo or with other Level 1 to 15 peers for steady Moon-Crystal drops. "
            "High-level Mentors in your party suppress crystal drops."
        ),
        "escape_command": "warp",
    },
    {
        "band": "5-6",
        "min_level": 5,
        "max_level": 6,
        "hunting_ground": "The Sunken Ossuary of Valenholm (Floor 1) & Deep Cisterns",
        "dungeon_entry": {
            "id": "sunken_ossuary",
            "name": "The Sunken Ossuary of Valenholm",
            "floor": 1,
            "entrance_key": "ossuary_f1_01_catacomb_gate",
            "tip": "Light wall sconces (Candlelight Wards) to weaken shadow-undead.",
        },
        "targets": [
            {"key": "cistern_centipede", "name": "Cistern Centipede", "level": 5},
            {"key": "crypt_marrow_skeleton", "name": "Crypt Marrow Skeleton", "level": 6},
            {"key": "hedgerow_poacher", "name": "Hedgerow Poacher", "level": 6},
        ],
        "priority": (
            "Compare Diablo-style stat rolls on dropped gear ('look <item>'), bring "
            "unidentified finds to a Sage ('appraise'), and watch your range band (close, mid, far)."
        ),
        "moon_crystal_note": (
            "The Sunken Ossuary is a Level 1 to 15 Moon-Crystal zone. Solo delves and "
            "peer-level groups farm crystals cleanly on Floor 1."
        ),
        "escape_command": "warp",
    },
    {
        "band": "7-8",
        "min_level": 7,
        "max_level": 8,
        "hunting_ground": "The Sunken Ossuary (Floor 1 to 2) & Valenholm Tannery Sump",
        "dungeon_entry": {
            "id": "sunken_ossuary",
            "name": "The Sunken Ossuary of Valenholm",
            "floor": 1,
            "entrance_key": "ossuary_f1_01_catacomb_gate",
            "tip": "Explore bone-alcoves lit by wall sconces for early rare drops.",
        },
        "targets": [
            {"key": "tannery_skulk", "name": "Tannery Skulk", "level": 7},
            {"key": "sewer_sump_toad", "name": "Sewer Sump Toad", "level": 8},
            {"key": "pine_wolf_scout", "name": "Pine Wolf Scout", "level": 8},
        ],
        "priority": (
            "Use 'advance' and 'stepback' footwork to hold your weapon's sweet spot, "
            "and test your guild's first Volatile skill with 'cs' ('cast stop') ready."
        ),
        "moon_crystal_note": (
            "Bank Moon-Crystals and Moon-Silt (15 silver NPC floor) to cover armor "
            "upgrades and repair sinks before pushing deeper."
        ),
        "escape_command": "warp",
    },
    {
        "band": "9-10",
        "min_level": 9,
        "max_level": 10,
        "hunting_ground": "Sunken Ossuary Lower Catacombs & Ancient Crypts",
        "dungeon_entry": {
            "id": "sunken_ossuary",
            "name": "The Sunken Ossuary of Valenholm",
            "floor": 1,
            "entrance_key": "ossuary_f1_01_catacomb_gate",
            "tip": "Push toward Floor 2 to 4 as you approach Level 12 to 15 (Boss: The Marrow-Cantor).",
        },
        "targets": [
            {"key": "grave_robber_cutpurse", "name": "Grave-Robber Cutpurse", "level": 9},
            {"key": "nightsoil_goblin", "name": "Nightsoil Goblin", "level": 10},
            {"key": "hobgoblin_pit_driver", "name": "Hobgoblin Pit-Driver", "level": 10},
        ],
        "priority": (
            "React to 6-second boss telegraphs with 'dodge' or 'block', test your "
            "build against Level 10 Champion Packs, and read the Valenholm Chronicle for tide news."
        ),
        "moon_crystal_note": (
            "Moon-Crystals keep dropping through Level 15. Stock up now before "
            "entering Level 16+ wilderness where volatile misfires splash openly."
        ),
        "escape_command": "warp",
    },
)


def newbie_route_for_level(level: int) -> Dict[str, Any]:
    """Return the matching Level 0 to 10 solo route (or graduation guidance above Lv 10)."""
    lvl = max(0, int(level))
    for route in NEWBIE_ROUTES:
        if route["min_level"] <= lvl <= route["max_level"]:
            return dict(route)

    # Levels 11+ receive the 9-10 capstone route plus a graduation note.
    grad = dict(NEWBIE_ROUTES[-1])
    grad["graduated"] = True
    if lvl <= 15:
        grad["graduation_note"] = (
            f"At Level {lvl}, push deeper into The Sunken Ossuary of Valenholm "
            "(Floors 2 to 4, Boss: The Marrow-Cantor) while Moon-Crystals still drop."
        )
    elif lvl <= 35:
        grad["graduation_note"] = (
            f"At Level {lvl}, you have outgrown the newbie grounds. Hunt mid-tier "
            "domains and The Weeping Spider-Halls of Korvath (Levels 15 to 35)."
        )
    elif lvl <= 65:
        grad["graduation_note"] = (
            f"At Level {lvl}, challenge high domains and The Cloud-Spire of Aethelgard "
            "(Levels 35 to 65, 620 m to 810 m above the flood crest)."
        )
    else:
        grad["graduation_note"] = (
            f"At Level {lvl}, hunt Named Elites, Anchor Bosses, and The Crucible of "
            "the First Tide (Levels 65 to 100)."
        )
    return grad


# Contextual Post-Kill Hint & Newbie Achievement Engine
# Ordered by priority: AT MOST ONE unseen hint or milestone triggers per kill.
POST_KILL_HINTS: Tuple[Dict[str, str], ...] = (
    {
        "id": "first_kill",
        "kind": "hint",
        "text": "[Hint] Type 'loot corpse' to claim coins and gear before the body cools.",
    },
    {
        "id": "low_hp_after_kill",
        "kind": "hint",
        "text": "[Hint] Wounds run deep. Type 'rest' in a quiet room to recover, or 'warp' to return to Valenholm.",
    },
    {
        "id": "reached_level_2",
        "kind": "milestone",
        "text": "[Milestone] First Blood Earned (Level 2). Visit Achman east of the Entrance to 'advance', or 'ask achman where to hunt'.",
    },
    {
        "id": "reached_level_5",
        "kind": "milestone",
        "text": "[Milestone] Seasoned Novice (Level 5). Join a Guild southwest of the Entrance, then test The Sunken Ossuary Floor 1.",
    },
    {
        "id": "first_gear_drop",
        "kind": "hint",
        "text": "[Hint] Dropped gear rolls variable stats. Inspect with 'look <item>', and take unidentified finds to a Sage ('appraise').",
    },
    {
        "id": "first_moon_crystal",
        "kind": "milestone",
        "text": "[Milestone] Moon-Crystal Claimed. Rare to Level 1 to 15 hunters; trade with veterans or crafters instead of selling cheap.",
    },
    {
        "id": "first_volatile_skill",
        "kind": "hint",
        "text": "[Hint] Volatile skills hit harder but can misfire or splash. Watch the warning and type 'cs' ('cast stop') to abort.",
    },
    {
        "id": "first_champion_or_boss",
        "kind": "milestone",
        "text": "[Milestone] Named Foe Felled. Answer 6-second boss telegraphs with 'dodge' or 'block', and ask a Psychic to 'assess' tough targets.",
    },
    {
        "id": "reached_level_10",
        "kind": "milestone",
        "text": "[Milestone] Outskirts Graduate (Level 10). Deeper Ossuary vaults and Level 10 Champion Packs await; 'ask achman where to hunt'.",
    },
)

_HINT_BY_ID: Dict[str, Dict[str, str]] = {h["id"]: h for h in POST_KILL_HINTS}


def _hint_matches(
    hint_id: str,
    player_state: Dict[str, Any],
    event_context: Dict[str, Any],
) -> bool:
    level = int(player_state.get("level", 1) or 1)
    kills = int(player_state.get("kills", 0) or 0)
    hp = player_state.get("hp")
    max_hp = player_state.get("max_hp")
    leveled_up = bool(event_context.get("leveled_up"))
    leveled_up_to = event_context.get("leveled_up_to")

    if hint_id == "first_kill":
        return bool(event_context.get("first_kill")) or kills == 1
    if hint_id == "low_hp_after_kill":
        if event_context.get("low_hp_after_kill"):
            return True
        if hp is not None and max_hp and float(max_hp) > 0:
            return (float(hp) / float(max_hp)) <= 0.30
        return False
    if hint_id == "reached_level_2":
        return (
            bool(event_context.get("reached_level_2"))
            or leveled_up_to == 2
            or (leveled_up and level == 2)
        )
    if hint_id == "reached_level_5":
        return (
            bool(event_context.get("reached_level_5"))
            or leveled_up_to == 5
            or (leveled_up and level == 5)
        )
    if hint_id == "first_gear_drop":
        return bool(event_context.get("first_gear_drop") or event_context.get("gear_dropped"))
    if hint_id == "first_moon_crystal":
        return bool(
            event_context.get("first_moon_crystal") or event_context.get("moon_crystal_dropped")
        )
    if hint_id == "first_volatile_skill":
        return bool(
            event_context.get("first_volatile_skill") or event_context.get("used_volatile_skill")
        )
    if hint_id == "first_champion_or_boss":
        return bool(
            event_context.get("first_champion_or_boss")
            or event_context.get("is_champion")
            or event_context.get("is_boss")
        )
    if hint_id == "reached_level_10":
        return (
            bool(event_context.get("reached_level_10"))
            or leveled_up_to == 10
            or (leveled_up and level == 10)
        )
    return False


def select_post_kill_hint(
    player_state: Optional[Dict[str, Any]],
    event_context: Optional[Dict[str, Any]],
    seen_hint_ids: Optional[Iterable[str]],
) -> Tuple[Optional[str], Optional[str]]:
    """Return (hint_id, hint_text) for the single highest-priority unseen matching event."""
    pstate = dict(player_state or {})
    ectx = dict(event_context or {})
    seen = set(seen_hint_ids or ())

    for spec in POST_KILL_HINTS:
        hid = spec["id"]
        if hid in seen:
            continue
        if _hint_matches(hid, pstate, ectx):
            return hid, spec["text"]
    return None, None


def post_kill_feedback(
    monster_name: str,
    player_state: Optional[Dict[str, Any]] = None,
    event_context: Optional[Dict[str, Any]] = None,
    seen_hint_ids: Optional[Any] = None,
) -> str:
    """
    Build the post-kill combat line plus AT MOST ONE unseen contextual hint or milestone.

    Always opens with '<monster_name> falls to the ground dead.'.
    When seen_hint_ids is a mutable set or list, the shown hint ID is recorded in place
    so no tip ever repeats for that character. Once all matching hints are seen, returns
    only the death line.
    """
    mob = (monster_name or "The creature").strip() or "The creature"
    death_line = f"{mob} falls to the ground dead."

    hint_id, hint_text = select_post_kill_hint(player_state, event_context, seen_hint_ids)
    if not hint_id or not hint_text:
        return death_line

    if isinstance(seen_hint_ids, set):
        seen_hint_ids.add(hint_id)
    elif isinstance(seen_hint_ids, list):
        if hint_id not in seen_hint_ids:
            seen_hint_ids.append(hint_id)

    return f"{death_line}\n{hint_text}"
