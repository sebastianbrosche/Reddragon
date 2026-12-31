"""
The Ascendancy Games, the Sovereign Throne Room, and Thematic Regicide Backlash.

Each reboot, one of the Seven Great Ones emerges victorious from the Ascendancy
Games and takes the Sovereign Throne above Tidebell Square in Valenholm. The sitting
Monarch physically manifests as a near-unkillable endgame raid boss with
personality-specific combat mechanics.

If a late-reboot raid party (or a Level 1,000 test hero) actually slays the
Monarch, Regicide triggers a thematic realm-wide Backlash tailored to that
Monarch, etches the slayers into the rhyming Reboot Chronicle, and awards the
rare Legendary Achievement: Regicide.
"""

import json
import random

from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

THRONE_TAG = "throne_id"
ANTECHAMBER_ID = "sovereign_antechamber"
THRONE_ROOM_ID = "sovereign_throne_room"
BOSS_ID = "sovereign_monarch_boss"

SOVEREIGN_MAX_HP = 18000
SOVEREIGN_LEVEL = 100
SOVEREIGN_DMG_MIN = 45
SOVEREIGN_DMG_MAX = 95
SOVEREIGN_XP = 250000


def _conf(key, default=None, value=None, set_=False):
    from evennia.server.models import ServerConfig
    if set_:
        ServerConfig.objects.conf(key, value=value)
        return value
    return ServerConfig.objects.conf(key, default=default)


def _reboot_id():
    try:
        from world import reboot_meta
        return reboot_meta.reboot_id()
    except Exception:
        return "R1"


def _find(tid, category=THRONE_TAG):
    found = search_object_by_tag(key=tid, category=category)
    return found[0] if found else None


def _central_square():
    found = search_object_by_tag(key="I_15_26", category="illium_id")
    if found:
        return found[0]
    from evennia.objects.models import ObjectDB
    return ObjectDB.objects.filter(db_key__iexact="Tidebell Square").first()


def _upsert_exit(eid, key, aliases, source, dest):
    ex = _find(eid)
    if ex is None:
        ex = create_object("typeclasses.exits.Exit", key=key, location=source, destination=dest)
        ex.tags.add(eid, category=THRONE_TAG)
    else:
        ex.key = key
        ex.location = source
        ex.destination = dest
    ex.aliases.clear()
    for al in aliases:
        ex.aliases.add(al)
    return ex


def regicide_state():
    """Return dict describing Regicide in the current reboot, or {} if the Monarch lives."""
    raw = _conf("reddragon_regicide_state", "")
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        if isinstance(data, dict) and data.get("reboot_id") == _reboot_id():
            return data
    except Exception:
        pass
    return {}


def is_monarch_slain():
    return bool(regicide_state().get("slain"))


def active_backlash():
    """Return the active backlash slug if Regicide occurred this reboot, else ''."""
    st = regicide_state()
    if st.get("slain"):
        return st.get("backlash_slug") or ""
    return ""


def clear_regicide_state():
    _conf("reddragon_regicide_state", value="", set_=True)


def ensure_throne_room(force_respawn=False):
    """Idempotently build the Sovereign Antechamber, Throne Room, exits, and sitting Monarch."""
    from world import dm_persona

    square = _central_square()
    ante = _find(ANTECHAMBER_ID)
    if ante is None:
        ante = create_object("typeclasses.rooms.Room", key="The Sovereign Antechamber")
        ante.tags.add(ANTECHAMBER_ID, category=THRONE_TAG)
    ante.db.desc = (
        "Broad steps of veined granite climb ten metres above the clamour of Tidebell "
        "Square into a hushed pillared gallery. Seven tall plinths line the nave, "
        "six bearing shattered marble busts from the latest Ascendancy Games while "
        "the seventh stands crowned in fresh laurel. Double doors of riveted bronze "
        "rise to the north, leading directly into the Sovereign Throne Room. A "
        "brass plaque beside the arch warns: 'Only fools and legends challenge the "
        "Monarch alone.'"
    )

    troom = _find(THRONE_ROOM_ID)
    if troom is None:
        troom = create_object("typeclasses.rooms.Room", key="The Sovereign Throne Room")
        troom.tags.add(THRONE_ROOM_ID, category=THRONE_TAG)

    persona = dm_persona.active_persona()
    troom.db.desc = (
        "A vast circular hall thirty metres across rises beneath a ribbed dome of "
        "smoked glass. At the far end, atop seven steps of dark basalt, stands the "
        "Sovereign Throne, forged from the melted crowns of six fallen Great Ones. "
        "Today the hall reflects the reign of %s (%s). Banners hang heavy in the "
        "still air, and the stones themselves seem to hold their breath."
        % (persona["name"], persona["monarch_title"])
    )

    if square is not None:
        _upsert_exit(
            "exit:square:citadel",
            "citadel",
            ["up", "u", "throne", "ascend"],
            square,
            ante,
        )
        _upsert_exit(
            "exit:ante:out",
            "out",
            ["down", "d", "south", "s", "square"],
            ante,
            square,
        )

    _upsert_exit("exit:ante:north", "north", ["n", "throne", "in"], ante, troom)
    _upsert_exit("exit:troom:south", "south", ["s", "out"], troom, ante)

    # Place a clear signpost plaque in Tidebell Square so explorers and rule-followers find the Citadel.
    if square is not None:
        plaque = _find("square_citadel_sign")
        if plaque is None:
            plaque = create_object("typeclasses.items.GameItem", key="a gilded Ascendancy signpost", location=square)
            plaque.tags.add("square_citadel_sign", category=THRONE_TAG)
        plaque.location = square
        plaque.locks.add("get:false()")
        plaque.aliases.clear()
        for al in ("sign", "signpost", "plaque", "ascendancy sign"):
            plaque.aliases.add(al)
        plaque.db.desc = (
            "Freshly hammered letters gleam on the brass signpost:\n"
            "  UP / CITADEL : The Sovereign Citadel and Throne Room (Endgame Raid Boss)\n"
            "  SOUTH / EAST : The Cathedral of Valenholm (Pantheon Altars: pantheon, worship, tithe)\n"
            "  TAVERN       : The Drowned Dragon (NPC Loyalties and Tavern Fare: list, buy)"
        )

    if force_respawn:
        clear_regicide_state()

    if not is_monarch_slain():
        spawn_or_sync_monarch(troom, force_reset=force_respawn)
    return troom


def spawn_or_sync_monarch(troom=None, force_reset=False):
    """Ensure the sitting Sovereign Monarch boss stands in the Throne Room."""
    from world import dm_persona

    troom = troom or _find(THRONE_ROOM_ID)
    if troom is None:
        return None
    persona = dm_persona.active_persona()
    slug = persona["slug"]
    boss = _find(BOSS_ID)
    if boss is None:
        boss = create_object("typeclasses.monsters.Monster", key=persona["name"], location=troom)
        boss.tags.add(BOSS_ID, category=THRONE_TAG)
        force_reset = True
    boss.key = persona["name"]
    boss.location = troom
    boss.aliases.clear()
    for al in (slug, persona["name"].lower(), "monarch", "sovereign", "king", "queen", "boss", "throne boss"):
        boss.aliases.add(al)
    boss.db.short_name = persona["name"]
    boss.db.desc = persona["court_desc"]
    boss.db.level = SOVEREIGN_LEVEL
    boss.db.max_hp = SOVEREIGN_MAX_HP
    if force_reset or boss.db.hp is None or int(boss.db.hp) <= 0 or boss.db.sovereign_slug != slug:
        boss.db.hp = SOVEREIGN_MAX_HP
    boss.db.dmg_min = SOVEREIGN_DMG_MIN
    boss.db.dmg_max = SOVEREIGN_DMG_MAX
    boss.db.xp_reward = SOVEREIGN_XP
    boss.db.is_sovereign_boss = True
    boss.db.sovereign_slug = slug
    boss.db.sovereign_blood_stacks = 0
    boss.db.attack_verb = "smites"
    return boss


def is_sovereign_boss(target):
    return bool(getattr(target, "db", None) and target.db.is_sovereign_boss)


def on_sovereign_round(char, boss):
    """
    Personality-specific Sovereign Boss combat mechanic executed each combat round.
    Returns list of extra combat log lines.
    """
    from world import dm_persona

    if not is_sovereign_boss(boss):
        return []
    slug = boss.db.sovereign_slug or dm_persona.active_slug()
    persona = dm_persona.PERSONAS.get(slug, dm_persona.active_persona())
    lines = []

    # Periodic literary battle taunt.
    if random.random() < 0.35:
        taunts = persona.get("battle_taunts") or []
        if taunts:
            lines.append("|Y%s|n" % random.choice(taunts))

    if slug == "bureaucrat":
        # Audits your buffs/inventory and fines silver per swing!
        fine = random.randint(2, 6)
        try:
            from world import evennia_systems as sysmod
            have = sysmod.silver(char)
            actual = min(have, fine)
            if actual > 0:
                sysmod.add_silver(char, -actual)
                lines.append(
                    "|yPresident Halden audits your combat stance and fines you %d silver on the spot!|n"
                    % actual
                )
            else:
                extra = random.randint(10, 22)
                char.db.hp = max(1, int(char.db.hp) - extra)
                lines.append(
                    "|yFinding your purse empty, President Halden garnishes %d HP as statutory interest!|n"
                    % extra
                )
        except Exception:
            pass

    elif slug == "starseed":
        # Reflects hatred and summons furious stray hound spirits.
        if random.random() < 0.45:
            reflect = random.randint(12, 28)
            char.db.hp = max(1, int(char.db.hp) - reflect)
            lines.append(
                "|mQueen Maren aligns her quartz halo, reflecting %d karmic damage and "
                "calling a furious stray hound spirit to snap at your heels!|n" % reflect
            )

    elif slug == "butcher":
        # Gains Blood Stacks every round, escalating carnage.
        stacks = int(boss.db.sovereign_blood_stacks or 0) + 1
        boss.db.sovereign_blood_stacks = stacks
        bonus = min(60, stacks * 4)
        char.db.hp = max(1, int(char.db.hp) - bonus)
        lines.append(
            "|rKing Aldric's Blood Ledger climbs to %d stacks, carving an extra %d gore damage!|n"
            % (stacks, bonus)
        )

    elif slug == "warlord":
        # Rallies iron citadel guards for a disciplined volley.
        if random.random() < 0.50:
            volley = random.randint(18, 35)
            char.db.hp = max(1, int(char.db.hp) - volley)
            lines.append(
                "|rDictator Kael barks a single syllable and phantom Citadel Guards loose an "
                "iron volley for %d damage!|n" % volley
            )

    elif slug == "jester":
        # Scrambles your stance with a palindrome riddle.
        if random.random() < 0.45:
            riddle_dmg = random.randint(8, 30)
            char.db.hp = max(1, int(char.db.hp) - riddle_dmg)
            lines.append(
                "|cLord Torin spins a palindrome ('A man, a plan, a canal, Panama!') and "
                "twists your own momentum back for %d damage!|n" % riddle_dmg
            )

    elif slug == "astronomer":
        # Channels triple-moon lunar beams through the glass dome.
        if random.random() < 0.45:
            beam = random.randint(16, 34)
            char.db.hp = max(1, int(char.db.hp) - beam)
            lines.append(
                "|CThree lunar beams converge through the smoked glass dome, searing you for %d arcane damage!|n"
                % beam
            )

    elif slug == "gossip":
        # Exposes a humiliating armor flaw.
        if random.random() < 0.45:
            sting = random.randint(14, 30)
            char.db.hp = max(1, int(char.db.hp) - sting)
            lines.append(
                "|mCountess Vespera whispers a mortifying secret about your guard, exposing a flaw for %d damage!|n"
                % sting
            )

    return lines


def on_sovereign_slain(killer, boss):
    """Trigger Thematic Regicide Backlash, Chronicle verse, and Legendary Achievement."""
    from world import dm_persona

    slug = getattr(boss.db, "sovereign_slug", None) or dm_persona.active_slug()
    persona = dm_persona.PERSONAS.get(slug, dm_persona.active_persona())
    rid = _reboot_id()

    state = {
        "reboot_id": rid,
        "slain": True,
        "killer": killer.key,
        "monarch_slug": slug,
        "monarch_name": persona["name"],
        "backlash_slug": persona["backlash_slug"],
        "backlash_name": persona["backlash_name"],
        "backlash_desc": persona["backlash_desc"],
    }
    _conf("reddragon_regicide_state", value=json.dumps(state), set_=True)

    # Realm-wide rhyming verse announcement.
    v1, v2 = persona.get("death_verse", ("The Sovereign fell upon the stone,", "And left an empty iron throne."))
    banner = "\n".join([
        "",
        "|R" + "=" * 68 + "|n",
        "|Y  REGICIDE IN VALENHOLM!  %s HAS SLAIN %s!|n" % (killer.key.upper(), persona["name"].upper()),
        "|w  %s|n" % v1,
        "|w  %s|n" % v2,
        "|r  BACKLASH ACTIVE: %s|n" % persona["backlash_name"],
        "  %s" % persona["backlash_announcement"],
        "|R" + "=" * 68 + "|n",
    ])
    try:
        from evennia.server.sessionhandler import SESSIONS
        SESSIONS.announce_all(banner)
    except Exception:
        killer.msg(banner)

    # Record in the rhyming Reboot Chronicle.
    try:
        from world import chronicle
        chronicle.record_regicide(
            killer.key,
            persona["name"],
            persona["backlash_name"],
            persona.get("death_verse"),
        )
    except Exception:
        from evennia.utils import logger
        logger.log_trace()

    # Award rare Legendary Achievement: Regicide.
    try:
        from world import achievements
        achievements.award(killer, "regicide", foe=persona["name"])
    except Exception:
        from evennia.utils import logger
        logger.log_trace()

    # Remove the fallen boss cleanly so the throne stands empty until next reboot.
    try:
        boss.delete()
    except Exception:
        pass


def throne_status_text(char=None):
    """Render the full court overview for the throne command."""
    from world import dm_persona

    persona = dm_persona.active_persona()
    st = regicide_state()
    bar = "=" * 68
    lines = [
        bar,
        " THE SOVEREIGN THRONE AND THE ASCENDANCY GAMES".center(68),
        bar,
        "  Sitting Monarch : %s (%s)" % (persona["name"], persona["monarch_title"]),
        "  World Influence : %s" % persona["nudge_desc"],
        "",
        "|YCourt Portrait|n",
        "  " + persona["court_desc"],
        "",
    ]
    if st.get("slain"):
        lines.append("|RStatus: SLAIN BY REGICIDE|n")
        lines.append("  Regicide Slayer : %s" % st.get("killer", "Unknown"))
        lines.append("  Active Backlash : |r%s|n" % st.get("backlash_name", "Chaos"))
        lines.append("  Effect          : %s" % st.get("backlash_desc", ""))
    else:
        lines.append("|GStatus: ALIVE UPON THE SOVEREIGN THRONE|n")
        lines.append("  Location : The Sovereign Throne Room (go 'citadel' from Tidebell Square, then 'north')")
        lines.append("  Warning  : Endgame Raid Boss (Level %d, %d HP). Bring a party or legendary might." % (
            SOVEREIGN_LEVEL, SOVEREIGN_MAX_HP))
    lines.append("")
    lines.append("|YThe Seven Contenders of the Ascendancy Games|n")
    for slug in dm_persona.PERSONA_ORDER:
        p = dm_persona.PERSONAS[slug]
        marker = " [CROWNS THE THRONE]" if slug == persona["slug"] and not st.get("slain") else (
            " [SLAIN THIS REBOOT]" if slug == persona["slug"] and st.get("slain") else ""
        )
        lines.append("  - %-16s %s%s" % (p["name"], p["monarch_title"], marker))
    lines.append(bar)
    return "\n".join(lines)
