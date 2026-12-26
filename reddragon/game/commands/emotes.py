"""
Soul emotes for Reddragon, built from the Islands of Myth emote lists that
were captured earlier and saved locally in data/emotes.json.

Each emote has rules describing its arguments:
  ""            untargeted            smile
  "LIV"         at a living target    smile achman
  "STR"         with an adverb        smile happily
  "LIV STR"     target and adverb     smile achman happily
  "STR LIV"     adverb and target     smile happily at achman
  "OBJ"         at a thing            laugh plaque

Unknown commands are checked here by the no-match handler, so emotes never
shadow real commands.
"""

import json
import os

from evennia import Command

EMOTES_PATH = os.environ.get("REDDRAGON_EMOTES_JSON", "/workspace/reddragon/data/emotes.json")

_CACHE = {"mtime": None, "data": {}}

# preposition used before a target, when the captured rule does not say
PREPOSITIONS = {
    "bow": "to",
    "wave": "to",
    "wave2": "to",
    "nod": "to",
    "kneel": "before",
    "curtsey": "to",
    "salute": "",
    "hug": "",
    "kiss": "",
    "lick": "",
    "poke": "",
    "kick": "",
    "pat": "",
    "tickle": "",
    "tackle": "",
    "comfort": "",
    "thank": "",
    "greet": "",
    "welcome": "",
    "applaud": "",
    "cheer": "",
    "congratulate": "",
    "worship": "",
    "admire": "",
    "respect": "",
}

IRREGULAR_S = {"be": "is"}


def load_emotes():
    try:
        mtime = os.path.getmtime(EMOTES_PATH)
    except OSError:
        return {}
    if _CACHE["mtime"] != mtime:
        with open(EMOTES_PATH, encoding="utf-8") as f:
            _CACHE["data"] = json.load(f)
        _CACHE["mtime"] = mtime
    return _CACHE["data"]


def third_person(verb):
    verb = verb.lower()
    if verb in IRREGULAR_S:
        return IRREGULAR_S[verb]
    if verb.endswith(("s", "sh", "ch", "x", "z", "o")):
        return verb + "es"
    if len(verb) > 1 and verb.endswith("y") and verb[-2] not in "aeiou":
        return verb[:-1] + "ies"
    return verb + "s"


def _rule_parts(rule):
    toks = rule.split()
    prep = None
    types = []
    for t in toks:
        if t in ("at", "to", "with"):
            prep = t
        else:
            types.append(t)
    return types, prep


def _visible_targets(caller):
    location = caller.location
    if not location:
        return []
    return [o for o in location.contents if o != caller and o.access(caller, "view")]


def _match_target(caller, text):
    from commands.look import find_target

    text = text.strip()
    if not text:
        return None
    if text.lower() in ("me", "myself"):
        return caller
    obj, error = find_target(caller, text)
    if error:
        return "ambiguous"
    return obj


def _is_living(obj):
    return bool(getattr(obj, "has_account", False)) or obj.is_typeclass(
        "evennia.objects.objects.DefaultCharacter", exact=False
    )


def _prep_for(name, prep):
    if prep:
        return prep
    return PREPOSITIONS.get(name, "at")


def _join_prep(prep, target):
    return (prep + " " + target) if prep else target


def try_emote(caller, raw_string):
    """Try to run raw_string as an emote. Return True if it was an emote."""
    raw = (raw_string or "").strip()
    if not raw:
        return False
    parts = raw.split(None, 1)
    name = parts[0].lower()
    rest = parts[1].strip() if len(parts) > 1 else ""
    emotes = load_emotes()
    if name not in emotes:
        return False
    rules = [_rule_parts(r) for r in emotes[name]]
    available = {tuple(types) for types, _ in rules}
    preps = {tuple(types): prep for types, prep in rules if prep}

    actor = caller.key
    verb1 = name
    verb3 = third_person(name)

    def emit(self_msg, others_msg, target=None, target_msg=None):
        caller.msg(self_msg)
        location = caller.location
        if not location:
            return
        for obj in location.contents:
            if obj == caller:
                continue
            if target is not None and obj == target and target_msg:
                obj.msg(target_msg)
            elif hasattr(obj, "msg") and (obj.has_account or _is_living(obj)):
                if obj.has_account:
                    obj.msg(others_msg)

    if not rest:
        if () in available or not available:
            emit("You %s." % verb1, "%s %s." % (actor, verb3))
            return True
        # emote that always needs a target: fall back to untargeted text anyway
        emit("You %s." % verb1, "%s %s." % (actor, verb3))
        return True

    words = rest.split()
    # "grin at achman": drop a leading preposition before the target
    if len(words) > 1 and words[0].lower() in ("at", "to"):
        words = words[1:]
        rest = " ".join(words)

    # target first, optional adverb after: "smile achman happily"
    for split in range(len(words), 0, -1):
        target_text = " ".join(words[:split])
        adverb = " ".join(words[split:])
        target = _match_target(caller, target_text)
        if target and target != "ambiguous":
            if adverb and ("LIV", "STR") not in available and ("OBJ",) not in available:
                continue
            prep = _prep_for(name, preps.get(("LIV",)) or preps.get(("LIV", "STR")))
            tname = target.key
            tail = (" " + adverb) if adverb else ""
            if target == caller:
                emit(
                    "You %s %s%s." % (verb1, _join_prep(prep, "yourself"), tail),
                    "%s %s %s%s." % (actor, verb3, _join_prep(prep, "himself"), tail),
                )
            else:
                emit(
                    "You %s %s%s." % (verb1, _join_prep(prep, tname), tail),
                    "%s %s %s%s." % (actor, verb3, _join_prep(prep, tname), tail),
                    target=target,
                    target_msg="%s %s %s%s." % (actor, verb3, _join_prep(prep, "you"), tail),
                )
            return True

    # adverb first, optional target after: "smile happily" / "smile happily at achman"
    adverb = words[0]
    remainder = " ".join(words[1:])
    if remainder.lower().startswith(("at ", "to ")):
        remainder = remainder.split(None, 1)[1]
    if not remainder:
        emit("You %s %s." % (verb1, adverb), "%s %s %s." % (actor, verb3, adverb))
        return True
    target = _match_target(caller, remainder)
    if target and target != "ambiguous":
        prep = _prep_for(name, preps.get(("STR", "LIV")) or preps.get(("LIV",)))
        tail = " " + adverb
        if target == caller:
            emit(
                "You %s%s %s." % (verb1, tail, _join_prep(prep, "yourself")),
                "%s %s%s %s." % (actor, verb3, tail, _join_prep(prep, "himself")),
            )
        else:
            emit(
                "You %s%s %s." % (verb1, tail, _join_prep(prep, target.key)),
                "%s %s%s %s." % (actor, verb3, tail, _join_prep(prep, target.key)),
                target=target,
                target_msg="%s %s%s %s." % (actor, verb3, tail, _join_prep(prep, "you")),
            )
        return True

    caller.msg("There is no %s here." % rest)
    return True


class CmdEmoteApropos(Command):
    """
    List emotes.

    Usage:
      emoteapropos
      emoteapropos <filter>
      ea <filter>

    Shows emote names whose name contains the filter, with the argument
    forms each emote accepts (LIV = someone, STR = adverb, OBJ = thing).
    """

    key = "emoteapropos"
    aliases = ["ea", "emotes"]
    locks = "cmd:all()"
    help_category = "Roleplaying"

    def func(self):
        emotes = load_emotes()
        flt = self.args.strip().lower()
        names = [n for n in sorted(emotes) if flt in n] if flt else sorted(emotes)
        if not names:
            self.caller.msg("No emotes contain: %s" % flt)
            return
        header = "Souls that contain: %s" % flt if flt else "All souls (%d emotes)" % len(names)
        lines = [header]
        for n in names:
            forms = ", ".join(r if r else "(alone)" for r in emotes[n])
            lines.append("%-20s %s" % (n, forms))
        lines.append("%d emote%s." % (len(names), "" if len(names) == 1 else "s"))
        self.caller.msg("\n".join(lines))


class CmdShowEmote(Command):
    """
    Show the argument forms of one emote.

    Usage:
      showemote <emote>
    """

    key = "showemote"
    locks = "cmd:all()"
    help_category = "Roleplaying"

    def func(self):
        emotes = load_emotes()
        name = self.args.strip().lower()
        if not name or name not in emotes:
            self.caller.msg("No such emote.")
            return
        lines = []
        for rule in emotes[name]:
            lines.append('"%s"' % rule)
        self.caller.msg("%s: %s" % (name, ", ".join(lines)))
