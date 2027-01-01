"""Kindled focus: a trainable caster skill that sometimes strengthens a whole cast."""

import functools
import importlib
import random

SKILL = "kindled focus"
GUILDS = ("Stormbinder", "Grovekeeper", "Arcane Evoker", "Cosmologist", "Aegisweaver",
          "Dawnweaver", "Ossuary", "Inquisitor of Dusk", "Coven of Mind", "Heathen", "Wayfarer")
LEVEL = 5
LINES = (
    "You make the air |YSNAP|n with embers.",
    "You make the air |YTHUNDER|n with magic.",
    "You make the air |YSHAKE|n with magic.",
    "You make the air |YCLAP|n with magic.",
    "You make the air |YCRACKLE|n loudly.",
    "You make the air |YHUM|n with magic.",
)
INSIGHT = "rune sight"
INSIGHT_LEVEL = 2
_usage = {"rolls": 0, "triggered": 0}
_adaptive = {"value": 1.0}


def percent(char):
    from world import prestige
    try:
        if not prestige.knows(char, SKILL):
            return 0
        return max(0, int(prestige.mastery(char, SKILL) or 0))
    except Exception:
        return 0


def chance(pct):
    return max(0.0, min(0.75, 0.50 * float(pct) / 100.0))


def multiplier(char, key):
    state = char.ndb.holm_focus_cast
    if not state or state.get("key") != key:
        return 1.0
    if state.get("mult") is None:
        state = dict(state)
        state["mult"] = 1.0
        pct = percent(char)
        if pct > 0:
            _usage["rolls"] += 1
            if random.random() < chance(pct):
                bonus = 0.25 + 0.15 * min(pct, 150) / 100.0
                state["mult"] = 1.0 + bonus * float(_adaptive["value"])
                _usage["triggered"] += 1
                char.msg(random.choice(LINES))
                charge_gear(char)
        char.ndb.holm_focus_cast = state
    return float(state["mult"])


def charge_gear(char):
    from world import caster_procs as C
    for item in char.contents:
        if C.is_caster_gear(item) and C.kind_of(item) == "charge":
            charge = int(item.db.caster_charge or 0)
            if charge < 2:
                item.db.caster_charge = min(2, charge + 1)
                word = C._word(item)
                from world import combat_output
                text = "Your %s stores your focus." % word
                combat_output.emit(char, "ring charge:%s" % word, "%s charge" % word,
                                   text if len(text) <= 38 else "Your gear stores your focus.")
            return


def discharge(char):
    # A later cast releases the stored charge into that spell.
    state = char.ndb.holm_focus_cast
    if not state:
        return 1.0
    if "discharge" in state:
        return float(state["discharge"])
    state = dict(state)
    state["discharge"] = 1.0
    char.ndb.holm_focus_cast = state
    from world import caster_procs as C
    for item in char.contents:
        if C.is_caster_gear(item) and C.kind_of(item) == "charge" and int(item.db.caster_charge or 0) >= 2:
            item.db.caster_charge = 0
            state["discharge"] = 1.25
            char.ndb.holm_focus_cast = state
            word = C._word(item)
            from world import combat_output
            text = "Your %s pours into your spell." % word
            combat_output.emit(char, "caster:release:%s" % word, "%s release" % word,
                               text if len(text) <= 38 else "Stored power joins your spell.")
            break
    return float(state["discharge"])


def insight_skill(char):
    """Return the learned insight skill with the highest mastery."""
    from world import prestige
    best, value = None, 0
    try:
        known = prestige.available(char)
        for key in (INSIGHT, "determine effectiveness"):
            if key in known:
                pct = max(0, int(prestige.mastery(char, key) or 0))
                if best is None or pct > value:
                    best, value = key, pct
    except Exception:
        pass
    return best, value


def insight_chance(pct):
    pct = max(0.0, min(100.0, float(pct or 0)))
    return 0.02 + 0.93 * (pct / 100.0) ** 1.25


def show_effectiveness(char):
    state = char.ndb.holm_focus_cast
    if state and state.get("reported"):
        return False
    key, pct = insight_skill(char)
    if state:
        state = dict(state)
        state["reported"] = True
        char.ndb.holm_focus_cast = state
    if key is None:
        return False
    return random.random() < insight_chance(pct)


def practice_insight(char):
    from world import prestige
    try:
        if prestige.knows(char, INSIGHT):
            prestige.practice(char, INSIGHT)
    except Exception:
        pass


def per_cast(fn):
    @functools.wraps(fn)
    def wrapped(char, key, spec, *args, **kwargs):
        from world import combat_output
        if combat_output._capture is None and isinstance(spec, dict) and spec.get("kind") in ("attack", "drain", "aoe"):
            return combat_output.round_output(cast)(char, key, spec, *args, **kwargs)
        return cast(char, key, spec, *args, **kwargs)

    def cast(char, key, spec, *args, **kwargs):
        previous = char.ndb.holm_focus_cast
        char.ndb.holm_focus_cast = {"key": key, "mult": None, "reported": False}
        try:
            return fn(char, key, spec, *args, **kwargs)
        finally:
            state = char.ndb.holm_focus_cast
            char.ndb.holm_focus_cast = previous
            if state and state.get("insight_pending"):
                practice_insight(char)
            if state and state.get("mult") is not None:
                try:
                    from world import prestige
                    prestige.practice(char, SKILL)
                except Exception:
                    pass
    return wrapped


def _lever(value=None):
    if value is not None:
        _adaptive["value"] = max(0.5, min(1.5, float(value)))
    return _adaptive["value"]


def register_adaptive():
    try:
        director = importlib.import_module("world.adaptive_world")
    except ModuleNotFoundError as exc:
        if exc.name != "world.adaptive_world":
            raise
        return
    director.register_signal("caster_focus_usage", lambda: dict(_usage), description="Kindled focus rolls and triggers.")
    director.register_lever("caster_focus_bonus", _lever,
                            reset_handler=lambda: _adaptive.update(value=1.0),
                            description="Bonus damage from kindled focus.")


ADAPTIVE_FEATURES = {
    "caster_focus": {
        "signal": lambda: dict(_usage),
        "lever": _lever,
        "description": "Kindled focus rolls and spell bonus.",
    }
}
