"""
The Reboot Chronicle for HOLM (Classical Rhyming Verse).

Two parts, rendered in epic-ballad rhyming couplets with the Dungeon Master's
snarky bite by the chronicle command:
  1. Last Reboot's Record: rhyming ballad summarising real events from the
     previous reboot (First Blood, ecosystem fallout, top Darwinistic adaptation,
     notable deaths), with a vivid inaugural ballad on the first reboot.
  2. Omens of This Reboot: Dungeon Crawler Carl floor-preview style rhyming
     omens hinting at the active Dungeon Master personality and hidden world
     mutators, never written as plain spreadsheet numbers.
"""

import json

PERSONA_OMEN_COUPLETS = {
    "butcher": (
        "A cleaver rings above the clouded street,",
        "The Throne demands its tribute raw and sweet.",
    ),
    "starseed": (
        "Pale quartz is laid in spirals on the stone;",
        "A barefoot sage holds court upon the Throne.",
    ),
    "bureaucrat": (
        "Fresh ordinances flutter from the eaves,",
        "A clerk counts every copper and grieves.",
    ),
    "jester": (
        "Brass bells are chiming where no jester stands,",
        "The crooked dice leap laughing from your hands.",
    ),
    "astronomer": (
        "Three moons lean low above the watchman's spire,",
        "Cold charts foretell who rises in the choir.",
    ),
    "warlord": (
        "Iron drums beat heavy on the outer wall,",
        "Strike stronger foes, or do not strike at all.",
    ),
    "gossip": (
        "Wide shutters creak along the tavern lane,",
        "Your every deed is whispered through the rain.",
    ),
}

MUTATOR_OMEN_COUPLETS = {
    "heavy_iron": (
        "The smithies swear the iron bites more deep,",
        "While sharpened steel refuses now to sleep.",
    ),
    "thin_veil": (
        "The veil grows brittle round each muttered spell,",
        "And casters draw from a more generous well.",
    ),
    "restless_moons": (
        "The seawall shudders under restless skies,",
        "Where three bright moons pull magic as they rise.",
    ),
    "hungry_steel": (
        "Old blades are humming softly in the sheath,",
        "Impatient for the softer flesh beneath.",
    ),
    "trailblazers_grace": (
        "Stale hunting grounds yield meagre coin and praise,",
        "While fresh-trod prey repays the bold who blaze.",
    ),
    "thick_hides": (
        "Even the gutter beasts wear tougher hide,",
        "And shrug off blows that used to turn the tide.",
    ),
}


def _conf(key, default=None, value=None, set_=False):
    from evennia.server.models import ServerConfig
    if set_:
        ServerConfig.objects.conf(key, value=value)
        return value
    return ServerConfig.objects.conf(key, default=default)


def _load_json(key, default):
    raw = _conf(key, "")
    if not raw:
        return dict(default)
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return dict(default)


def _save_json(key, data):
    _conf(key, value=json.dumps(data), set_=True)


def _blank_record(rid="", persona_name=""):
    return {
        "reboot_id": rid,
        "persona": persona_name,
        "first_blood": "",
        "ecosystem_events": [],
        "notable_deaths": [],
        "top_adapted": None,
        "total_kills": 0,
        "regicide": None,
        "deicides": [],
        "nemeses_slain": [],
        "discoveries": [],
    }


def current_record():
    try:
        from world import reboot_meta, dm_persona
        rid = reboot_meta.reboot_id()
        pname = dm_persona.active_persona()["name"]
    except Exception:
        rid, pname = "R1", "The Dungeon Master"
    rec = _load_json("reddragon_chronicle_current", _blank_record(rid, pname))
    if not rec.get("reboot_id"):
        rec["reboot_id"] = rid
    if not rec.get("persona"):
        rec["persona"] = pname
    return rec


def record_nemesis_slain(slayer_name, nemesis_name, bounty_gold=0, victim_count=0):
    rec = current_record()
    entries = list(rec.get("nemeses_slain") or [])
    entries.append({
        "slayer": str(slayer_name or "A hunter"),
        "nemesis": str(nemesis_name or "a Nemesis"),
        "bounty_gold": int(bounty_gold or 0),
        "victims": int(victim_count or 0),
    })
    rec["nemeses_slain"] = entries[-20:]
    _save_json("reddragon_chronicle_current", rec)


def record_discovery(discoverer_name, discovery_title, area_name=""):
    rec = current_record()
    entries = list(rec.get("discoveries") or [])
    entries.append({
        "discoverer": str(discoverer_name or "An explorer"),
        "title": str(discovery_title or "a hidden secret"),
        "area": str(area_name or ""),
    })
    rec["discoveries"] = entries[-30:]
    _save_json("reddragon_chronicle_current", rec)


def record_first_blood(player_name, foe_name):
    rec = current_record()
    if not rec.get("first_blood"):
        rec["first_blood"] = "%s drew First Blood against %s" % (player_name, foe_name)
        _save_json("reddragon_chronicle_current", rec)


def record_kill():
    rec = current_record()
    rec["total_kills"] = int(rec.get("total_kills") or 0) + 1
    _save_json("reddragon_chronicle_current", rec)


def record_ecosystem_event(text):
    rec = current_record()
    events = list(rec.get("ecosystem_events") or [])
    if text not in events:
        events.append(text)
    rec["ecosystem_events"] = events[-8:]
    _save_json("reddragon_chronicle_current", rec)


def record_notable_death(player_name, foe_name):
    rec = current_record()
    deaths = list(rec.get("notable_deaths") or [])
    entry = "%s was felled by %s" % (player_name, foe_name)
    deaths.append(entry)
    rec["notable_deaths"] = deaths[-6:]
    _save_json("reddragon_chronicle_current", rec)


def record_adaptation(monster_name, dmg_type, pct, kills):
    rec = current_record()
    top = rec.get("top_adapted")
    if not top or int(kills) >= int(top.get("kills") or 0):
        rec["top_adapted"] = {
            "name": monster_name,
            "damage_type": dmg_type,
            "pct": int(pct),
            "kills": int(kills),
        }
        _save_json("reddragon_chronicle_current", rec)


def record_regicide(killer_name, monarch_name, backlash_name, death_verse=None):
    rec = current_record()
    rec["regicide"] = {
        "killer": killer_name,
        "monarch": monarch_name,
        "backlash": backlash_name,
        "verse": list(death_verse) if death_verse else [],
    }
    _save_json("reddragon_chronicle_current", rec)


def record_deicide(killer_name, god_name):
    rec = current_record()
    deicides = list(rec.get("deicides") or [])
    entry = "%s slew the Avatar of %s" % (killer_name, god_name)
    if entry not in deicides:
        deicides.append(entry)
    rec["deicides"] = deicides[-4:]
    _save_json("reddragon_chronicle_current", rec)


def archive_on_rotate(new_rid, new_persona_name):
    """Seal the outgoing reboot into Last Reboot's Record and open a fresh ledger."""
    old = current_record()
    _save_json("reddragon_chronicle_last", old)
    _save_json("reddragon_chronicle_current", _blank_record(new_rid, new_persona_name))


def _format_last_record(rec):
    if not rec or not rec.get("reboot_id"):
        return [
            "  Before the bell, wet mortar held the town,",
            "  No rat had bled, no fool had tumbled down.",
            "  The Master stood with chalk above the slate,",
            "  And grinned to see what folly would tempt fate.",
        ]
    rid = rec.get("reboot_id")
    pname = rec.get("persona") or "the System"
    kills = int(rec.get("total_kills") or 0)
    lines = [
        "  In %s, %s sat high in state," % (rid, pname),
        "  And tallied %d slain beasts upon the gate." % kills,
    ]
    if rec.get("first_blood"):
        lines.append("  First to stain the cobbles with a crimson sign:")
        lines.append("    %s, before the bells could chime." % rec["first_blood"])
    top = rec.get("top_adapted")
    if top:
        lines.append("  Hardened by %d deaths, %s learned the art," % (int(top["kills"]), top["name"]))
        lines.append("  To laugh at %s and break a stubborn heart." % top["damage_type"])
    for ev in (rec.get("ecosystem_events") or [])[:3]:
        lines.append("  The alleys shifted as the food chain bent:")
        lines.append("    %s" % ev)
    reg = rec.get("regicide")
    if reg:
        lines.append("  Then bold %s climbed the Citadel stair," % reg.get("killer", "a hero"))
        lines.append("  And struck %s down from the Sovereign chair!" % reg.get("monarch", "the Monarch"))
        for vline in (reg.get("verse") or [])[:2]:
            lines.append("    %s" % vline)
        lines.append("  So %s swept through street and gate," % reg.get("backlash", "Chaos"))
        lines.append("  While bards sang loud of a Monarch's fate.")
    for dc in (rec.get("deicides") or [])[:2]:
        lines.append("  Even the heavens bled beneath mortal steel:")
        lines.append("    %s, and made the altars kneel." % dc)
    if rec.get("notable_deaths"):
        lines.append("  And on the guild-house floor, bruised and red:")
        lines.append("    %s, so the tavern jesters said." % rec["notable_deaths"][-1])
    return lines


def chronicle_text(char=None):
    from world import reboot_meta, dm_persona

    rid = reboot_meta.reboot_id()
    pslug = dm_persona.active_slug()
    muts = reboot_meta.mutators()
    last = _load_json("reddragon_chronicle_last", {})
    cur = current_record()

    bar = "=" * 66
    lines = [
        bar,
        " THE REBOOT CHRONICLE".center(66),
        bar,
        "",
        "|YLast Reboot's Record|n",
    ]
    lines.extend(_format_last_record(last))
    lines.append("")
    lines.append("|YOmens of This Reboot|n  (reboot %s)" % rid)
    a, b = PERSONA_OMEN_COUPLETS.get(
        pslug,
        ("A nameless watcher leans above the town,", "And weighs each hero's blunder with a frown."),
    )
    lines.append("  " + a)
    lines.append("  " + b)
    for slug in muts:
        pair = MUTATOR_OMEN_COUPLETS.get(slug)
        if pair:
            lines.append("  " + pair[0])
            lines.append("  " + pair[1])
    lines.append("")
    lines.append("|YWhispers So Far This Reboot|n")
    if cur.get("first_blood"):
        lines.append("  Already blood has kissed the flagstones bright:")
        lines.append("    %s." % cur["first_blood"])
    else:
        lines.append("  No blade has claimed the first blood of the age,")
        lines.append("  The Master taps a quill upon the page.")
    if cur.get("ecosystem_events"):
        lines.append("  The city's beasts remember every slight:")
        lines.append("    %s" % cur["ecosystem_events"][-1])
    else:
        lines.append("  Rats, cats, and street dogs keep an uneasy peace,")
        lines.append("  Until some reckless hand bids mercy cease.")
    reg = cur.get("regicide")
    if reg:
        lines.append("  The Sovereign Throne stands broken, red, and bare:")
        lines.append("    %s slew %s upon the Citadel stair!" % (reg.get("killer", "A hero"), reg.get("monarch", "the Monarch")))
        lines.append("  Now %s walks the cobbles unrestrained," % reg.get("backlash", "Chaos"))
        lines.append("  Till the next Ascendancy is fought and gained.")
    for dc in (cur.get("deicides") or [])[:2]:
        lines.append("  A God came down and learned how mortals bite:")
        lines.append("    %s beneath the watching night." % dc)
    for nem in (cur.get("nemeses_slain") or [])[-2:]:
        lines.append("  A crowned grudge met its overdue receipt:")
        lines.append("    %s felled %s for %d gold in the street." % (
            nem.get("slayer", "A hunter"),
            nem.get("nemesis", "a Nemesis"),
            int(nem.get("bounty_gold", 0)),
        ))
    for disc in (cur.get("discoveries") or [])[-2:]:
        lines.append("  Sharp eyes pried secrets from the quiet stone:")
        lines.append("    %s claimed '%s' where none had known." % (
            disc.get("discoverer", "An explorer"),
            disc.get("title", "a hidden secret"),
        ))
    lines.append(bar)
    return "\n".join(lines)
