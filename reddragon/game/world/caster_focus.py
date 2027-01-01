"""Kindled focus: a trainable caster skill that sometimes strengthens a whole cast."""

import functools
import importlib
import random

SKILL = "kindled focus"
GUILDS = ("Stormbinder", "Grovekeeper", "Arcane Evoker", "Cosmologist", "Aegisweaver",
          "Dawnweaver", "Ossuary", "Inquisitor of Dusk", "Coven of Mind", "Heathen", "Wayfarer")
LEVEL = 5
LINES = (
    "|CYour magic cracks like winter ice.|n",
    "|YA bright note rings through the air.|n",
    "|mYour spell lands with a deep hum.|n",
    "|CThe air shivers around your spell.|n",
)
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
                text = "Your %s stores your focus." % word
                char.msg("|m%s|n" % (text if len(text) <= 36 else "Your gear stores your focus."))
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
            text = "Your %s pours into your spell." % word
            char.msg("|m%s|n" % (text if len(text) <= 36 else "Stored power joins your spell."))
            break
    return float(state["discharge"])


def show_effectiveness(char):
    state = char.ndb.holm_focus_cast
    if state:
        if state.get("reported"):
            return False
        state = dict(state)
        state["reported"] = True
        char.ndb.holm_focus_cast = state
    return True


def per_cast(fn):
    @functools.wraps(fn)
    def wrapped(char, key, spec, *args, **kwargs):
        previous = char.ndb.holm_focus_cast
        char.ndb.holm_focus_cast = {"key": key, "mult": None, "reported": False}
        try:
            return fn(char, key, spec, *args, **kwargs)
        finally:
            state = char.ndb.holm_focus_cast
            char.ndb.holm_focus_cast = previous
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
