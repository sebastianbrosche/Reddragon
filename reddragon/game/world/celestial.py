"""
Live multi-moon celestial clock for Reddragon.

The sky is computed on demand from the server clock, so there is no polling
script and no background cost. Every call is deterministic for a given moment.

The heavens of Reddragon:
  - A day and night cycle of dawn, day, dusk and starlit night. One full cycle
    lasts DAY_SECONDS of real time (two hours), so every play session sees the
    sky turn.
  - Three moons on separate orbits:
      Silver Moon  (fast inner moon):   time, mana, wards and scrying
      Crimson Moon (middle moon):       offense, blood-tide and gravity
      Umbral Moon  (slow outer moon):   eclipses, void and silence
    Each moon passes through eight phases: New, Waxing Crescent, First Quarter,
    Waxing Gibbous, Full, Waning Gibbous, Last Quarter, Waning Crescent.
  - Alignments: conjunctions of two moons, the rare Triple Conjunction of all
    three, and eclipses (a solar eclipse when a New moon crosses the sun by
    day, a lunar eclipse when a Full moon stands opposite the sun by night).

Cosmologists and Druids (Grovekeeper) draw power from the sky. Their spells
grow stronger under starlight, bright moons, conjunctions and eclipses.
"""

import math
import time

HOUR = 3600.0
DAY_SECONDS = 2 * HOUR          # one dawn to dawn cycle
DAY_EPOCH = 1767225600.0        # 2026-01-01 00:00 UTC, dawn begins here

PHASES = [
    "New", "Waxing Crescent", "First Quarter", "Waxing Gibbous",
    "Full", "Waning Gibbous", "Last Quarter", "Waning Crescent",
]

# Each moon: name, synodic period in real seconds, epoch offset in seconds,
# orbital tilt used for eclipse windows, and its Cosmologist path theme.
MOONS = [
    {"key": "silver", "name": "Silver Moon", "period": 9 * HOUR, "offset": 1.3 * HOUR,
     "tilt": 0.21, "theme": "time, mana, wards and scrying"},
    {"key": "crimson", "name": "Crimson Moon", "period": 15 * HOUR, "offset": 6.1 * HOUR,
     "tilt": 0.34, "theme": "offense, blood-tide and gravity"},
    {"key": "umbral", "name": "Umbral Moon", "period": 26 * HOUR, "offset": 11.7 * HOUR,
     "tilt": 0.13, "theme": "eclipses, void and silence"},
]

CONJUNCTION_DEGREES = 14.0
ECLIPSE_NODE_LIMIT = 0.16

# Guilds that draw power from the sky.
SKY_ATTUNED = {
    "Cosmologist": 1.0,
    "Grovekeeper": 0.6,   # Druids feel the sky, though less keenly than Cosmologists
}

# Phase-gated spells: the sky must satisfy the gate, or the spell refuses.
PHASE_GATES = {
    "starfall": "stars",
    "umbral eclipse": "eclipse",
}


def _now(when=None):
    return float(time.time() if when is None else when)


def _wrap_deg(d):
    d = d % 360.0
    return d + 360.0 if d < 0 else d


def _sep(a, b):
    d = abs(_wrap_deg(a) - _wrap_deg(b)) % 360.0
    return min(d, 360.0 - d)


def day_fraction(when=None):
    """Position in the day cycle, 0.0 at dawn, 0.25 at noon, 0.5 at dusk."""
    return ((_now(when) - DAY_EPOCH) % DAY_SECONDS) / DAY_SECONDS


def sun_longitude(when=None):
    """The sun's place on the sky circle. The sun sits at 270 degrees at dawn."""
    return _wrap_deg(270.0 + 360.0 * day_fraction(when))


def time_of_day(when=None):
    f = day_fraction(when)
    if f < 0.07 or f >= 0.97:
        return "dawn"
    if f < 0.45:
        return "day"
    if f < 0.53:
        return "dusk"
    return "starlit night"


def stars_visible(when=None):
    return time_of_day(when) in ("starlit night", "dusk", "dawn")


def moon_state(moon, when=None):
    t = _now(when)
    frac = ((t - DAY_EPOCH + moon["offset"]) % moon["period"]) / moon["period"]
    lon = _wrap_deg(sun_longitude(t) + 360.0 * frac)
    idx = int((frac + 1.0 / 16.0) % 1.0 * 8)
    phase = PHASES[idx]
    illumination = (1.0 - math.cos(2.0 * math.pi * frac)) / 2.0
    # Distance from the orbital node decides whether a New or Full moon eclipses.
    node = math.sin(2.0 * math.pi * ((t - DAY_EPOCH) / (moon["period"] * 2.37) + moon["tilt"]))
    return {
        "key": moon["key"],
        "name": moon["name"],
        "theme": moon["theme"],
        "fraction": frac,
        "phase": phase,
        "longitude": lon,
        "illumination": illumination,
        "waxing": frac < 0.5,
        "node": node,
        "eclipse": None,
    }


def sky_state(when=None):
    """Full snapshot of the sky at a given moment (default: now)."""
    t = _now(when)
    tod = time_of_day(t)
    sun = sun_longitude(t)
    moons = [moon_state(m, t) for m in MOONS]

    alignments = []
    for i in range(len(moons)):
        for j in range(i + 1, len(moons)):
            if _sep(moons[i]["longitude"], moons[j]["longitude"]) <= CONJUNCTION_DEGREES:
                alignments.append({
                    "kind": "conjunction",
                    "moons": [moons[i]["name"], moons[j]["name"]],
                    "text": "Conjunction of the %s and the %s" % (moons[i]["name"], moons[j]["name"]),
                })
    triple = all(
        _sep(moons[a]["longitude"], moons[b]["longitude"]) <= CONJUNCTION_DEGREES + 4.0
        for a, b in ((0, 1), (0, 2), (1, 2))
    )
    if triple:
        alignments = [{
            "kind": "triple",
            "moons": [m["name"] for m in moons],
            "text": "Triple Conjunction of the Silver, Crimson and Umbral Moons",
        }]

    eclipses = []
    for m in moons:
        if abs(m["node"]) > ECLIPSE_NODE_LIMIT:
            continue
        if m["phase"] == "New" and tod in ("day", "dawn", "dusk"):
            m["eclipse"] = "solar"
            eclipses.append("Solar eclipse: the %s crosses the face of the sun" % m["name"])
        elif m["phase"] == "Full" and tod in ("starlit night", "dusk", "dawn"):
            m["eclipse"] = "lunar"
            eclipses.append("Lunar eclipse: the %s turns dark in the earth's shadow" % m["name"])

    state = {
        "time": t,
        "time_of_day": tod,
        "stars": stars_visible(t),
        "sun_longitude": sun,
        "moons": moons,
        "alignments": alignments,
        "triple": triple,
        "eclipses": eclipses,
    }
    state["cosmologist_bonus"], state["cosmologist_reasons"] = celestial_bonus("Cosmologist", state)
    state["druid_bonus"], state["druid_reasons"] = celestial_bonus("Grovekeeper", state)
    return state


def celestial_bonus(guild, state=None):
    """Spell power bonus (fraction, e.g. 0.25) and reasons for a sky-attuned guild."""
    factor = SKY_ATTUNED.get(guild)
    if not factor:
        return 0.0, []
    if state is None:
        state = sky_state()
    bonus = 0.0
    reasons = []
    if state["time_of_day"] == "starlit night":
        bonus += 0.10
        reasons.append("starlight +10%")
    elif state["stars"]:
        bonus += 0.04
        reasons.append("twilight stars +4%")
    bright = [m for m in state["moons"] if m["illumination"] >= 0.5]
    if bright:
        add = 0.04 * len(bright)
        bonus += add
        reasons.append("%d bright moon%s +%d%%" % (len(bright), "s" if len(bright) > 1 else "", int(round(add * 100))))
    full = [m for m in state["moons"] if m["phase"] == "Full"]
    if full:
        add = 0.06 * len(full)
        bonus += add
        reasons.append("full %s +%d%%" % (" and ".join(m["name"] for m in full), int(round(add * 100))))
    if state["triple"]:
        bonus += 0.40
        reasons.append("Triple Conjunction +40%")
    elif state["alignments"]:
        add = 0.18 * len(state["alignments"])
        bonus += add
        reasons.append("%s +%d%%" % (state["alignments"][0]["text"] if len(state["alignments"]) == 1 else "%d conjunctions" % len(state["alignments"]), int(round(add * 100))))
    if state["eclipses"]:
        bonus += 0.30
        reasons.append("eclipse +30%")
    bonus = min(0.90, bonus) * factor
    if factor != 1.0 and reasons:
        reasons.append("Druid attunement at %d%% of the Cosmologist measure" % int(round(factor * 100)))
    return bonus, reasons


def char_guild(char):
    try:
        return char.db.char_class or "Adventurer"
    except Exception:
        return "Adventurer"


def spell_bonus_for(char, state=None):
    return celestial_bonus(char_guild(char), state)


def gate_check(spell_key, state=None):
    """Return (allowed, message). message explains the refusal or the empowered sky."""
    gate = PHASE_GATES.get(spell_key)
    if not gate:
        return True, ""
    if state is None:
        state = sky_state()
    if gate == "stars":
        if state["time_of_day"] == "starlit night":
            return True, ""
        if state["stars"]:
            return True, ""
        return False, (
            "You lift your face to the heavens, but the sun still rules the sky and the stars are hidden. "
            "Starfall answers only when the stars are out, from dusk through the starlit night until dawn. "
            "Read the heavens with: sky"
        )
    if gate == "eclipse":
        if state["eclipses"]:
            return True, ""
        umbral = [m for m in state["moons"] if m["key"] == "umbral"][0]
        if umbral["phase"] == "New":
            return True, ""
        return False, (
            "The Umbral Moon hangs %s, and its silence is closed to you. Umbral Eclipse can be woven only "
            "while the Umbral Moon is New, or during any eclipse. Read the heavens with: sky"
            % umbral["phase"].lower()
        )
    return True, ""


def sky_empowers(spell_key, state=None):
    """Extra multiplier for phase-gated spells under their strongest sky."""
    if state is None:
        state = sky_state()
    if spell_key == "starfall" and (state["triple"] or state["alignments"] or any(m["phase"] == "Full" for m in state["moons"])):
        return 1.5, "The aligned or full moons swell your Starfall to half again its fury!"
    if spell_key == "umbral eclipse" and state["eclipses"]:
        return 1.75, "The eclipse opens the void wide, and your Umbral Eclipse strikes with terrible force!"
    return 1.0, ""


def _phase_glyph(m):
    table = {
        "New": "( )", "Waxing Crescent": "( |", "First Quarter": "( |", "Waxing Gibbous": "(O|",
        "Full": "(O)", "Waning Gibbous": "|O)", "Last Quarter": "| )", "Waning Crescent": "| )",
    }
    return table.get(m["phase"], "( )")


def sky_text(char=None, when=None):
    s = sky_state(when)
    tod = s["time_of_day"]
    openings = {
        "dawn": "Dawn spills pale gold along the horizon, and the last stars fade one by one into the brightening air.",
        "day": "The sun rides high and bright. The moons, if any linger above, are wan ghosts against the blue, and the stars are hidden.",
        "dusk": "Dusk gathers in violet veils. The first stars prick through the fading light, and the moons grow bold.",
        "starlit night": "A starlit night spreads overhead, a vast dark vault strewn with cold and glittering stars.",
    }
    lines = ["The Heavens over Reddragon", "=" * 72, openings[tod]]
    lines.append("Time of day: %s. Stars: %s." % (tod, "visible" if s["stars"] else "hidden by daylight"))
    lines.append("")
    lines.append("The Three Moons:")
    for m in s["moons"]:
        above = ""
        if tod == "day" and m["illumination"] < 0.5:
            above = ", faint in the daylight"
        ecl = " [%s eclipse]" % m["eclipse"] if m["eclipse"] else ""
        lines.append("  %-13s %-4s %-17s %3d%% lit   (%s)%s%s" % (
            m["name"], _phase_glyph(m), m["phase"], int(round(m["illumination"] * 100)), m["theme"], above, ecl))
    lines.append("")
    if s["alignments"] or s["eclipses"]:
        lines.append("Alignments:")
        for a in s["alignments"]:
            lines.append("  * %s" % a["text"])
        for e in s["eclipses"]:
            lines.append("  * %s" % e)
    else:
        lines.append("Alignments: none at this hour. The moons walk their separate roads.")
    lines.append("")
    cb, cr = s["cosmologist_bonus"], s["cosmologist_reasons"]
    db_, dr = s["druid_bonus"], s["druid_reasons"]
    lines.append("Celestial power:")
    lines.append("  Cosmologists: +%d%% spell power%s" % (int(round(cb * 100)), (" (" + ", ".join(cr) + ")") if cr else " (the sky is quiet)"))
    lines.append("  Druids:       +%d%% spell power%s" % (int(round(db_ * 100)), (" (" + ", ".join(dr) + ")") if dr else " (the sky is quiet)"))
    if char is not None:
        guild = char_guild(char)
        if guild in SKY_ATTUNED:
            b, _ = celestial_bonus(guild, s)
            lines.append("  You are attuned to the sky as %s: your spells currently gain +%d%%." % (
                "a Druid" if guild == "Grovekeeper" else "a Cosmologist", int(round(b * 100))))
        ok_star, _ = gate_check("starfall", s)
        ok_umb, _ = gate_check("umbral eclipse", s)
        lines.append("")
        lines.append("Phase-gated Cosmologist spells:")
        lines.append("  starfall        %s (needs stars: dusk, starlit night or dawn)" % ("open" if ok_star else "closed"))
        lines.append("  umbral eclipse  %s (needs a New Umbral Moon or any eclipse)" % ("open" if ok_umb else "closed"))
    return "\n".join(lines)
