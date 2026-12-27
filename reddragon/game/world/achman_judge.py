"""
Achman the Judge (level-aware solo guide and Valenholm lorekeeper) and universal
'help' renderer for HOLM (pure Python, no Evennia runtime required).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

try:
    from world.newbie_onboarding import (
        FEATURED_RACE_KEYS,
        PLAYABLE_RACES,
        newbie_route_for_level,
    )
except Exception:  # pragma: no cover
    from .newbie_onboarding import (
        FEATURED_RACE_KEYS,
        PLAYABLE_RACES,
        newbie_route_for_level,
    )


MUD_WIDTH = 78

ACHMAN_PROFILE: Dict[str, Any] = {
    "key": "achman_the_judge",
    "name": "Achman the Judge",
    "title": "Magistrate of Levels and Lorekeeper of Valenholm",
    "location": "Level Room, east of Valenholm's Adventurers' Guild Entrance",
    "aliases": ("achman", "judge", "achman the judge"),
    "voice": (
        "Warm, sharp, authoritative old-world magistrate. Respects a solo novice's "
        "time, speaks plainly without lecturing, and knows every stone of Valenholm."
    ),
    "description": (
        "Silver-haired and erect upon a tall dark-wood dais, Achman keeps the "
        "ledgers of every blow struck and every level earned in Valenholm."
    ),
}


def _norm_state(player_state: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    st = dict(player_state or {})
    return {
        "name": (st.get("name") or "Traveler").strip() or "Traveler",
        "level": max(0, int(st.get("level", 1) or 0)),
        "race": (st.get("race") or "Ghost").strip() or "Ghost",
        "guild": (st.get("guild") or "").strip(),
        "copper": int(st.get("copper", 25) if st.get("copper") is not None else 25),
        "has_weapon": bool(st.get("has_weapon", True)),
        "hp": st.get("hp"),
        "max_hp": st.get("max_hp"),
    }


def greet_player(player_state: Optional[Dict[str, Any]] = None) -> str:
    """Return a concise, level-aware greeting from Achman the Judge."""
    st = _norm_state(player_state)
    lvl = st["level"]
    name = st["name"]
    guild_tag = f", {st['guild']}" if st["guild"] else ""

    if lvl <= 2:
        return (
            f"Achman looks up from his ledger. 'Well met, {name} ({st['race']}, Level {lvl}). "
            "Your blade is fresh and the Outskirts lie just outside.'\n"
            "'Ask me where to hunt, what to prioritize, or how combat works. "
            "Return here and type advance the moment you earn Level 2.'"
        )
    if lvl <= 10:
        return (
            f"Achman nods in recognition. 'Back again, {name} (Level {lvl}{guild_tag}). "
            "The Sunken Ossuary and deeper sewers will test your footing soon.'\n"
            "'Ask me where to hunt next, about Volatile skills, Moon-Crystals, or the lore of Valenholm.'"
        )
    return (
        f"Achman taps his ledger with a dry smile. 'Level {lvl}{guild_tag}, {name}. "
        "You have outgrown the Outskirts, yet the realm still keeps its teeth.'\n"
        "'Ask me about high routes, Bosses, Outlaw law, or the Three Moons whenever you need counsel.'"
    )


def _format_where_hunt(st: Dict[str, Any]) -> str:
    lvl = st["level"]
    route = newbie_route_for_level(lvl)
    if route.get("graduated"):
        return (
            f"Achman checks your standing (Level {lvl}). '{route['graduation_note']}'\n"
            f"'Keep {route['escape_command']} ready if a pull goes sour, and read the "
            "Valenholm Chronicle before crossing the Exposed Seabed.'"
        )

    mobs = ", ".join(f"{t['name']} (Lv {t['level']})" for t in route["targets"])
    lines = [
        f"Achman marks your band (Levels {route['band']}). 'Head to {route['hunting_ground']}.'",
        f"'Hunt: {mobs}.'",
        f"'Next focus: {route['priority']}'",
        f"'Economy: {route['moon_crystal_note']}'",
    ]
    if route.get("dungeon_entry"):
        de = route["dungeon_entry"]
        lines.append(
            f"'Dungeon gate: {de['name']} (Floor {de['floor']}). {de['tip']}'"
        )
    lines.append(f"'If a fight turns ugly, type {route['escape_command']} to pull straight back to Valenholm.'")
    return "\n".join(lines)


def _format_prioritize(st: Dict[str, Any]) -> str:
    lvl = st["level"]
    guild = st["guild"]
    copper = st["copper"]
    has_weapon = st["has_weapon"]

    items: List[str] = []
    if not has_weapon:
        items.append("1. Arm yourself immediately: grab a starter weapon at the Guild Entrance before stepping out.")
    elif lvl <= 2:
        items.append("1. Fight right away: step into Valenholm Outskirts or Old Sewers, 'kill <mob>', and 'loot corpse' to hit Level 2 in about 5 minutes.")
    elif lvl <= 4:
        items.append("1. Push to Level 5 in the Old Sewers and Highland Edge, replacing your starter weapon from drops.")
    elif lvl <= 10:
        items.append("1. Delve The Sunken Ossuary of Valenholm (Floor 1), lighting wall sconces to weaken shadow-undead.")
    else:
        items.append("1. Move beyond Valenholm Outskirts into mid-tier domains and hunt Named Elites or Champion Packs.")

    if not guild:
        items.append("2. Visit the Hall of Guild Masters (southwest of the Guild Entrance) by Level 3 to pick a Guild and train a Stable core skill.")
    else:
        items.append(f"2. Sharpen your {guild} kit: rely on Stable skills for steady grinds, and practice Volatile skills with 'cs' ('cast stop') ready.")

    if copper < 15:
        items.append("3. Loot every corpse and bank Moon-Crystals (Lv 1 to 15) or Moon-Silt (15 silver floor) to fund gear and repairs.")
    elif lvl <= 15:
        items.append("3. Check stat rolls on dropped gear ('look <item>'), save Moon-Crystals for player trades, and keep 'warp' ready if HP runs low.")
    else:
        items.append("3. Bring unidentified finds to a Sage ('appraise'), hold your weapon's range band ('advance'/'stepback'), and respect room-wide Volatile splash.")

    header = f"Achman counts off three priorities for Level {lvl}:"
    return "\n".join([header] + items)


def _format_races(st: Dict[str, Any]) -> str:
    picks = [PLAYABLE_RACES[k] for k in FEATURED_RACE_KEYS[:6] if k in PLAYABLE_RACES]
    sample = "; ".join(f"{r['name']} ({r['stat_profile']}, {r['affinity']})" for r in picks)
    return (
        f"Achman opens the lineage ledger. 'Every newcomer begins as a Ghost until you choose one of "
        f"{len(PLAYABLE_RACES)} starter races. Type races for the quick table, or races all for the full list.'\n"
        f"'Examples: {sample}.'\n"
        "'Pick what fits your taste. Human has zero drawbacks; Dwarves and Trolls take heavy blows; "
        "Elves, Drow, and Mindflayers shine at magic and mind-craft; Hobbits and Goblins move fast.'"
    )


def _format_guilds(st: Dict[str, Any]) -> str:
    return (
        "Achman gestures southwest toward the Hall of Guild Masters. 'Eight core guilds shape how you fight:'\n"
        "  Evoker (elemental/void spells), Fighter (raw weapon mastery), Knight (armor & parry),\n"
        "  Rogue (angles & bleeds), Martial Artist (speed & stance), Psychic (mind & monster assess),\n"
        "  Healer (mending & Reincarnate/Reborn), Ranger (wildcraft & range).\n"
        "'Every guild offers Stable abilities for chill, predictable play (~50% ceiling) and "
        "Volatile abilities that reward timing, upkeep, and footwork for peak output.'"
    )


def _format_combat_basics(st: Dict[str, Any]) -> str:
    return (
        "Achman taps the pommel of an old magistrate's cane. 'Combat starts with kill <mob>. "
        "Loot corpses afterward with loot corpse, and type rest in a quiet room to recover.'\n"
        "'Tough elites and bosses announce lethal strikes with a 6-second telegraph: answer with "
        "dodge or block before it lands. Only Psychics can assess a monster's exact stats and resistances.'"
    )


def _format_stable_volatile(st: Dict[str, Any]) -> str:
    return (
        "Achman leans forward. 'Stable skills have steady cost and fixed rhythm: ideal when learning "
        "or playing relaxed (~50% of peak output).'\n"
        "'Volatile skills hit far harder, but demand upkeep (like Void Charge), sweet-spot range, or "
        "timing. Drop upkeep and a Volatile cast can whiff, backfire, or splash everyone in a "
        "Level 16+ dungeon or wilderness room (towns and Level 1 to 15 newbie zones stay safe).'\n"
        "'When you see a misfire or Berserker target-slip warning, type cs (cast stop) to abort in time.'"
    )


def _format_range_distance(st: Dict[str, Any]) -> str:
    return (
        "Achman draws three chalk marks across his desk. 'Every fight plays across three distance "
        "bands: close, mid, and far. Monsters lunge in, recoil, or stalk back as they fight.'\n"
        "'Use advance to close distance and stepback to open space. Holding your skill's sweet-spot "
        "band lands full damage; fighting out of range weakens or whiffs Volatile strikes.'"
    )


def _format_loot_economy(st: Dict[str, Any]) -> str:
    return (
        "Achman weighs a silver coin. 'Equipment rolls random stats on drop, just like old dungeon "
        "forges: Tight items vary little, Medium items vary more, and Wide chase items (Antiques and "
        "Legendaries) can roll wildly high or low. No player skill alters a drop roll.'\n"
        "'Inspect gear with look <item>. Unidentified finds go to a Sage (appraise) to reveal their "
        "true stats and roll ranges. Coins run copper to silver to gold, with gear repairs keeping gold honest.'"
    )


def _format_crystals_silt(st: Dict[str, Any]) -> str:
    return (
        "Achman holds up a pale shard. 'Moon-Crystals drop only for Level 1 to 15 hunters (and stop "
        "dropping if a high-level Mentor joins your party). Veterans and crafters prize them, so trade "
        "with players rather than vendoring them cheap.'\n"
        "'Moon-Silt carries a 15 silver NPC floor, and washes away when the Great Submersion hits. "
        "Newbies are the lifeblood of Valenholm's trade.'"
    )


def _format_death_hell(st: Dict[str, Any]) -> str:
    return (
        "Achman's voice drops a register. 'Fall in battle and your spirit wakes in Hell, not on a "
        "soft pillow. You have three roads back to the living:'\n"
        "  1. Standard Resurrection at the altar (costs a sting of XP, keeps you moving).\n"
        "  2. The Cinder Ferry across the dark river (costs coin or Brine Pearls).\n"
        "  3. A living Healer casting Reincarnate or Reborn (only Healers hold that gift)."
    )


def _format_moons_submersion(st: Dict[str, Any]) -> str:
    return (
        "Achman points toward the vaulted window. 'Three moons govern our sea: the Silver Moon "
        "(9-hour orbit), the Crimson Moon (15-hour orbit), and the Umbral Moon (26-hour orbit).'\n"
        "'Every 7 days they align and the Great Submersion floods the islands for a clean world reboot. "
        "During the final Last Night, waters climb high; yet once a day when Silver and Crimson stand "
        "opposite, Abyssal Low Tide dries the Exposed Seabed for roughly 2 hours of rare crossings.'"
    )


def _format_valenholm_lore(st: Dict[str, Any]) -> str:
    return (
        "Achman rests a hand on his oldest ledger. 'Valenholm is the high-stone capital that outlived "
        "a thousand tides. Living Roads shift and breathe between the eleven domains, while the "
        "Valenholm Chronicle prints the names of every elite slain and every outlaw crowned.'\n"
        "'Even the Throne-Room Monarch can be challenged through Player Usurpation by legends who "
        "climb the long road toward the summit.'"
    )


def _format_pk_outlaw(st: Dict[str, Any]) -> str:
    return (
        "Achman's gaze sharpens. 'Player killing is opt-in: swear the Blood-Oath at the Oath-Keeper "
        "to become hunter and hunted (with a cooldown before renouncing).'\n"
        "'Beware the Volatile loophole: in Level 16+ dungeon or wilderness rooms, an unstable crystal "
        "misfire can kill a bystander. Killing a non-PK player counts as manslaughter: you are flagged "
        "Outlaw (open PK), printed on Page 1 of the Chronicle, a bounty opens, and town guards hunt you "
        "on sight. Towns and Level 1 to 15 newbie zones stay immune to Volatile splash.'"
    )


def _format_survival_warp(st: Dict[str, Any]) -> str:
    return (
        "Achman gives practical counsel. 'Keep your Brass Oil Lantern lit in sewers and crypts. "
        "After a hard fight, type rest in a quiet room to recover HP and mana.'\n"
        "'If a pull overwhelms you, type flee to break off, or warp to extract straight back to "
        "Valenholm sanctuary before you end up in Hell.'"
    )


def _format_solo_party(st: Dict[str, Any]) -> str:
    return (
        "Achman smiles. 'Most newcomers walk Valenholm alone at first, and the realm is built for it. "
        "You can hunt solo cleanly from Level 1 through 100.'\n"
        "'When you do group up, boss HP caps at 2.5x so fights stay brisk, and the party roster flags "
        "anyone running Volatile skills so nobody catches a surprise splash.'"
    )


def _format_dungeons_bosses(st: Dict[str, Any]) -> str:
    return (
        "Achman unfolds a parchment map. 'Four flagship mega-dungeons anchor the realm:'\n"
        "  1. The Sunken Ossuary of Valenholm (Levels 1 to 15, Candlelight Wards, Boss: The Marrow-Cantor).\n"
        "  2. The Weeping Spider-Halls of Korvath (Levels 15 to 35, Silk Vibrations).\n"
        "  3. The Cloud-Spire of Aethelgard (Levels 35 to 65, 620 m to 810 m above the flood crest).\n"
        "  4. The Crucible of the First Tide (Levels 65 to 100, Elemental Shift Chambers).\n"
        "'From Level 10 onward, also watch for Champion Packs (groups of 2 to 5 worth 3x to 4x XP) "
        "and Named Elites who leave successors in world memory.'"
    )


def _format_advance_levels(st: Dict[str, Any]) -> str:
    return (
        "Achman pats his podium. 'When your experience fills, return to my hall east of the Guild "
        "Entrance and type advance. Level 1 to 2 takes about 5 minutes, Level 15 about 2 hours, "
        "Level 50 around 65 to 70 hours, and Level 100 over 300 hours of real play.'\n"
        "'There is no fake XP bonus for clicking fast; active mastery naturally doubles idle output "
        "through Volatile timing, footwork, and guild upkeep. True Prestige awaits at the summit.'"
    )


def _format_commands_help(st: Dict[str, Any]) -> str:
    return (
        "Achman recites the essentials cleanly: 'Type help anywhere for the full index, or help <topic>.'\n"
        "'Starter commands: look, kill <mob>, loot corpse, rest, advance, warp, advance/stepback "
        "(combat range), dodge/block (boss telegraphs), cs (cast stop), and ask achman <question>.'"
    )


# Ordered intent registry: (topic_id, phrases, single_keywords, handler)
_ACHMAN_TOPICS: Tuple[Tuple[str, Tuple[str, ...], Tuple[str, ...], Any], ...] = (
    (
        "where_hunt",
        ("where to hunt", "where should i go", "where do i go", "go next", "next zone", "hunting ground"),
        ("where", "hunt", "grind", "route", "zone", "area", "sewer", "outskirts", "xp", "exp"),
        _format_where_hunt,
    ),
    (
        "prioritize",
        ("what should i do", "what to do", "what to prioritize", "getting started", "first steps"),
        ("prioritize", "priority", "priorities", "tips", "start", "beginner", "newbie", "advice"),
        _format_prioritize,
    ),
    (
        "races",
        ("which race", "best race", "pick a race", "choose race"),
        ("race", "races", "ghost", "human", "dwarf", "elf", "drow", "troll", "hobbit", "mindflayer", "minotaur", "vampire", "phoenix"),
        _format_races,
    ),
    (
        "guilds",
        ("which guild", "join a guild", "guild master", "martial artist"),
        ("guild", "guilds", "evoker", "fighter", "knight", "rogue", "psychic", "healer", "ranger", "martial", "class"),
        _format_guilds,
    ),
    (
        "stable_volatile",
        ("cast stop", "friendly fire", "void charge", "volatile skill", "stable skill", "berserker rage"),
        ("volatile", "stable", "cs", "misfire", "backfire", "splash", "void", "berserker", "upkeep"),
        _format_stable_volatile,
    ),
    (
        "range_distance",
        ("combat range", "distance band", "sweet spot", "step back"),
        ("range", "distance", "close", "mid", "far", "stepback", "footwork", "position", "positioning"),
        _format_range_distance,
    ),
    (
        "combat_basics",
        ("how to fight", "boss telegraph"),
        ("combat", "fight", "fighting", "attack", "kill", "dodge", "block", "parry", "telegraph", "assess"),
        _format_combat_basics,
    ),
    (
        "crystals_silt",
        ("moon crystal", "moon-crystal", "moon silt", "moon-silt"),
        ("crystal", "crystals", "silt", "mentor"),
        _format_crystals_silt,
    ),
    (
        "loot_economy",
        ("stat roll", "item roll", "diablo roll", "unidentified"),
        ("loot", "gold", "silver", "copper", "gear", "roll", "rolls", "appraise", "sage", "antique", "perfect", "weapon", "armor", "item"),
        _format_loot_economy,
    ),
    (
        "death_hell",
        ("when i die", "cinder ferry"),
        ("death", "hell", "die", "dead", "resurrect", "resurrection", "reincarnate", "reborn", "ferry", "corpse"),
        _format_death_hell,
    ),
    (
        "moons_submersion",
        ("three moons", "last night", "great submersion", "exposed seabed", "low tide", "silver moon", "crimson moon", "umbral moon"),
        ("moons", "moon", "submersion", "reboot", "tide", "seabed", "flood"),
        _format_moons_submersion,
    ),
    (
        "valenholm_lore",
        ("valenholm chronicle", "living roads", "throne room", "player usurpation"),
        ("valenholm", "lore", "world", "history", "chronicle", "king", "throne", "usurp", "usurpation", "sovereign"),
        _format_valenholm_lore,
    ),
    (
        "pk_outlaw",
        ("player kill", "player killer", "blood oath", "blood-oath", "town guards", "hunter and hunted"),
        ("pk", "pvp", "outlaw", "guards", "guard", "manslaughter", "bounty", "hunter", "hunted"),
        _format_pk_outlaw,
    ),
    (
        "survival_warp",
        ("get stuck", "low hp", "out of mana", "too dark"),
        ("warp", "stuck", "escape", "flee", "heal", "rest", "hp", "mana", "lantern", "torch", "dark"),
        _format_survival_warp,
    ),
    (
        "solo_party",
        ("play solo", "by myself", "find a party"),
        ("solo", "alone", "party", "group", "friends", "multiplayer"),
        _format_solo_party,
    ),
    (
        "dungeons_bosses",
        ("sunken ossuary", "champion pack", "spider halls", "cloud spire", "first tide", "named elite"),
        ("dungeon", "dungeons", "ossuary", "boss", "bosses", "champion", "pack", "elite", "elites", "marrow"),
        _format_dungeons_bosses,
    ),
    (
        "advance_levels",
        ("level up", "how to level", "leveling curve", "true prestige"),
        ("advance", "level", "leveling", "curve", "prestige", "hours"),
        _format_advance_levels,
    ),
    (
        "commands_help",
        ("how to play", "basic commands"),
        ("command", "commands", "help", "controls"),
        _format_commands_help,
    ),
)


def _fallback_suggestions(level: int) -> List[str]:
    if level <= 4:
        return [
            "ask achman where to hunt",
            "ask achman what should I prioritize",
            "ask achman how do guilds work",
            "ask achman how does combat work",
            "ask achman how do loot rolls and Moon-Crystals work",
        ]
    if level <= 10:
        return [
            "ask achman where to hunt next",
            "ask achman about The Sunken Ossuary",
            "ask achman about Volatile skills and cast stop",
            "ask achman about Moon-Crystals and Moon-Silt",
            "ask achman what happens on death in Hell",
        ]
    return [
        "ask achman where to hunt next",
        "ask achman about combat range and Volatile splash",
        "ask achman about Champion Packs and Bosses",
        "ask achman about PK, Outlaws, and town guards",
        "ask achman about the Three Moons and Submersion",
    ]


def ask_achman(
    question: str,
    player_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Answer a solo player's question in Achman's voice with level-aware context."""
    st = _norm_state(player_state)
    raw = (question or "").strip().lower()

    if raw:
        tokens = set(re.findall(r"[a-z0-9]+", raw))
        best_score = 0
        best_handler = None
        for _tid, phrases, keywords, handler in _ACHMAN_TOPICS:
            score = 0
            for ph in phrases:
                if ph in raw:
                    score += 5
            for kw in keywords:
                if kw in tokens:
                    score += 2
            if score > best_score:
                best_score = score
                best_handler = handler
        if best_handler is not None and best_score > 0:
            return best_handler(st)

    suggestions = _fallback_suggestions(st["level"])
    lines = [
        (
            f"Achman tilts his head, quill poised. 'That question lies outside my current ledger, "
            f"{st['name']}. At Level {st['level']}, try asking me one of these:'"
        )
    ]
    for idx, q in enumerate(suggestions, 1):
        lines.append(f"  {idx}. {q}")
    lines.append("'You can also type help from any room for a quick topic index.'")
    return "\n".join(lines)


# Universal 'help' system usable from any room (all lines <= 78 chars).
HELP_TOPICS: Dict[str, Dict[str, Any]] = {
    "newbie": {
        "summary": "First 10 minutes: race, gear, first kills, Lv 0 to 10 path",
        "body": [
            "HELP: NEWBIE (Levels 0 to 10)",
            "-" * MUD_WIDTH,
            "1. Pick a race ('races', then 'choose <race>'). Starter gear is equipped.",
            "2. Step into Valenholm Outskirts or Old Sewers and type 'kill <mob>'.",
            "3. After each kill: 'loot corpse', and 'rest' in a quiet room if wounded.",
            "4. At Level 2 (~5 min), visit Achman east of the Entrance and type 'advance'.",
            "5. By Level 3, pick a Guild southwest of the Entrance. At Level 5, enter",
            "   The Sunken Ossuary (Floor 1). Save Moon-Crystals (Lv 1 to 15) to trade.",
            "Emergency exit: type 'warp' from anywhere outside boss locks to return home.",
        ],
    },
    "achman": {
        "summary": "Consult Achman the Judge for routes, priorities, and lore",
        "body": [
            "HELP: ACHMAN THE JUDGE",
            "-" * MUD_WIDTH,
            "Location: Level Room, east of Valenholm's Adventurers' Guild Entrance.",
            "Commands:",
            "  advance                 Spend earned XP to gain your next level.",
            "  ask achman <question>   Get tailored advice for your exact level and gear.",
            "Good first questions:",
            "  ask achman where to hunt      |  ask achman what to prioritize",
            "  ask achman about volatile     |  ask achman about the three moons",
        ],
    },
    "commands": {
        "summary": "Everyday movement, combat, and survival commands",
        "body": [
            "HELP: COMMANDS",
            "-" * MUD_WIDTH,
            "  look / look <item>    Inspect your room, a monster, or item stat rolls.",
            "  n, s, e, w, u, d      Move between rooms and dungeon floors.",
            "  kill <mob>            Begin combat with a target in your room.",
            "  loot corpse           Claim copper, gear, and Moon-Crystals from a kill.",
            "  rest                  Recover HP and mana in a quiet room.",
            "  advance / stepback    Shift combat distance (close, mid, far).",
            "  dodge / block         Answer a 6-second boss telegraph.",
            "  cs (cast stop)        Abort a misfiring Volatile cast or target-slip.",
            "  warp                  Emergency return to Valenholm sanctuary.",
            "  help / help <topic>   Read this guide from any room in the world.",
        ],
    },
    "combat": {
        "summary": "Core fighting, telegraphs, footwork, and Psychic assessment",
        "body": [
            "HELP: COMBAT",
            "-" * MUD_WIDTH,
            "Start fights with 'kill <mob>'. Combat runs across three distance bands",
            "(close, mid, far); see 'help range'.",
            "Stable abilities offer steady, predictable output (~50% ceiling) for chill",
            "play. Volatile skills spike damage via upkeep and timing (help volatile).",
            "Elites and bosses announce heavy blows with a 6-second telegraph: react with",
            "'dodge' or 'block'. Only Psychics can 'assess' exact monster stats.",
        ],
    },
    "range": {
        "summary": "Combat distance bands (close, mid, far) and footwork",
        "body": [
            "HELP: RANGE BANDS",
            "-" * MUD_WIDTH,
            "Every fight tracks distance in three bands: close, mid, and far.",
            "Monsters actively lunge in, recoil, or stalk back between rounds.",
            "  advance     Move one band closer (far -> mid -> close).",
            "  stepback    Move one band back (close -> mid -> far).",
            "Stable skills work reliably off-band with minor drop-off. Volatile skills",
            "hit peak damage in their sweet-spot band and can whiff if out of position.",
        ],
    },
    "volatile": {
        "summary": "Volatile skills, upkeep, room splash, and cs (cast stop)",
        "body": [
            "HELP: VOLATILE COMBAT & CAST STOP",
            "-" * MUD_WIDTH,
            "Volatile skills trade safety for peak damage. Examples: Void Charge crystal",
            "upkeep (Evoker), Berserker rage swings, and sweet-spot range strikes.",
            "  cs / cast stop   Abort an incoming misfire or ally target-slip in time.",
            "In Level 16+ dungeon and wilderness rooms, an uncaught Volatile misfire can",
            "splash anyone in the room (party or strangers). Town sanctuaries and Level 1",
            "to 15 newbie zones are protected. Killing a non-PK player by misfire flags",
            "you Outlaw (open PK, Chronicle Page 1, bounty, and town guards chase you).",
        ],
    },
    "guilds": {
        "summary": "The eight guilds and Stable vs. Volatile playstyles",
        "body": [
            "HELP: GUILDS",
            "-" * MUD_WIDTH,
            "Visit the Hall of Guild Masters southwest of the Adventurers' Guild Entrance:",
            "  Evoker          Elemental & Void spells (Void Charge upkeep)",
            "  Fighter         Heavy weapons, stances, and Berserker bursts",
            "  Knight          Armor, timed parry/block, and riposte windows",
            "  Rogue           Guard-angle swaps, bleeds, and swift strikes",
            "  Martial Artist  Tempo chains, footwork, and posture breaks",
            "  Psychic         Mind lances, polarity flips, and monster 'assess'",
            "  Healer          Mending, wards, and sole access to Reincarnate/Reborn",
            "  Ranger          Wildcraft, traps, and mid/far range mastery",
        ],
    },
    "loot": {
        "summary": "Item stat rolls, Sage appraisal, and Moon-Crystals",
        "body": [
            "HELP: LOOT & ECONOMY",
            "-" * MUD_WIDTH,
            "Every dropped item rolls random stats around its baseline (no skill alters",
            "drop RNG). Tight items vary little; Medium vary more; Wide chase items",
            "(Antiques and Legendaries) can roll wildly high or rare Perfect trophies.",
            "  look <item>     Inspect rolled stats.",
            "  appraise        Have a Sage identify unknown finds and show roll ranges.",
            "Moon-Crystals drop for Level 1 to 15 newbies (no high-level Mentor in party);",
            "trade them to veterans. Moon-Silt has a 15s NPC floor until Submersion.",
        ],
    },
    "death": {
        "summary": "What happens when you die in Hell and how to return",
        "body": [
            "HELP: DEATH & HELL",
            "-" * MUD_WIDTH,
            "Falling in battle sends your spirit to Hell. Three ways return you:",
            "  1. Standard Resurrection   Available at the Hell altar (small XP sting).",
            "  2. The Cinder Ferry        Cross the river for coin or Brine Pearls.",
            "  3. Reincarnate / Reborn    Cast only by a living Healer.",
            "Tip: Keep 'warp' ready in solo delves to pull home before a fatal blow.",
        ],
    },
    "moons": {
        "summary": "Three Moons, 7-day Great Submersion, and Exposed Seabed",
        "body": [
            "HELP: THE THREE MOONS & SUBMERSION",
            "-" * MUD_WIDTH,
            "Three moons orbit HOLM: Silver (9h), Crimson (15h), and Umbral (26h).",
            "  Abyssal Low Tide    ~2-hour daily windows when Silver and Crimson oppose;",
            "                      the Exposed Seabed dries for rare island crossings.",
            "  Last Night          Final 12 hours before alignment; waters climb high.",
            "  Great Submersion    Every 7 days (168h), all three align and flood the",
            "                      world for a clean reboot. Check the Valenholm Chronicle.",
        ],
    },
}

_HELP_ALIASES: Dict[str, str] = {
    "start": "newbie",
    "beginner": "newbie",
    "hunt": "newbie",
    "judge": "achman",
    "ask": "achman",
    "cmd": "commands",
    "fight": "combat",
    "distance": "range",
    "band": "range",
    "bands": "range",
    "footwork": "range",
    "cs": "volatile",
    "cast stop": "volatile",
    "misfire": "volatile",
    "pk": "volatile",
    "outlaw": "volatile",
    "guild": "guilds",
    "class": "guilds",
    "gear": "loot",
    "gold": "loot",
    "crystal": "loot",
    "crystals": "loot",
    "silt": "loot",
    "rolls": "loot",
    "hell": "death",
    "die": "death",
    "resurrect": "death",
    "submersion": "moons",
    "tide": "moons",
    "seabed": "moons",
    "reboot": "moons",
}


def render_help(topic: Optional[str] = None) -> str:
    """Render the universal skim-friendly help index or a focused 78-char topic page."""
    raw = (topic or "").strip().lower()
    if not raw:
        lines = [
            "HOLM HELP INDEX (usable from any room)",
            "-" * MUD_WIDTH,
        ]
        for key in (
            "newbie",
            "achman",
            "commands",
            "combat",
            "range",
            "volatile",
            "guilds",
            "loot",
            "death",
            "moons",
        ):
            summary = HELP_TOPICS[key]["summary"]
            lines.append(f"  help {key:<10} {summary}")
        lines.append("-" * MUD_WIDTH)
        lines.append("Tailored advice: visit Achman east of the Entrance (ask achman ...)")
        return "\n".join(lines)

    resolved = raw if raw in HELP_TOPICS else _HELP_ALIASES.get(raw)
    if resolved and resolved in HELP_TOPICS:
        return "\n".join(HELP_TOPICS[resolved]["body"])

    available = ", ".join(sorted(HELP_TOPICS.keys()))
    return (
        f"No help page for '{topic}'.\n"
        f"Available topics: {available}.\n"
        "Type 'help' for the full index, or 'ask achman <question>' in Valenholm."
    )
