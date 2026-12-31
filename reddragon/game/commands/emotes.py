"""
Soul emotes for HOLM, built from the Islands of Myth emote lists that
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
    "nudge": "",
    "kick": "",
    "slap": "",
    "pet": "",
    "spit": "at",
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


# Built-in playful socials guaranteed available even if absent from emotes.json.
BUILTIN_SOCIALS = {
    "kick": ["", "LIV", "LIV STR", "OBJ"],
    "nudge": ["", "LIV", "LIV STR", "OBJ"],
    "poke": ["", "LIV", "LIV STR", "OBJ"],
    "nod": ["", "LIV", "LIV STR", "STR"],
    "bow": ["", "LIV", "STR", "STR LIV"],
    "cheer": ["", "LIV", "LIV STR", "STR"],
    "laugh": ["", "LIV", "LIV STR", "OBJ", "STR"],
    "slap": ["", "LIV", "LIV STR", "OBJ"],
    "spit": ["", "LIV", "LIV STR", "OBJ"],
    "pet": ["", "LIV", "LIV STR", "OBJ"],
}


def load_emotes():
    try:
        mtime = os.path.getmtime(EMOTES_PATH)
    except OSError:
        return dict(BUILTIN_SOCIALS)
    if _CACHE["mtime"] != mtime:
        with open(EMOTES_PATH, encoding="utf-8") as f:
            data = json.load(f)
        for k, rules in BUILTIN_SOCIALS.items():
            existing = list(data.get(k) or [])
            for r in rules:
                if r not in existing:
                    existing.append(r)
            data[k] = existing
        _CACHE["data"] = data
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


DOG_LOVE_VERBS = ("pet", "pat", "stroke", "scratch", "hug", "cuddle", "snuggle", "tickle", "ruffle")

DOG_PET_LINES = (
    '{d} wags its tail and licks your hand.',
    '{d} thumps its tail on the ground and licks your fingers.',
    '{d} leans into your hand and wags so hard its whole back end wiggles.',
    '{d} licks your hand, then your sleeve, then your hand again.',
    '{d} rolls onto its back and demands belly rubs.',
    '{d} wags its tail and gives your palm a sloppy lick.',
    '{d} closes its eyes and leans against your leg, tail going.',
    '{d} licks your hand. It tastes faintly of corpse. Yours or its, unclear.',
    '{d} wags its tail like you just invented food.',
    '{d} gives a happy little whine and licks your hand.',
    '{d} sneezes with joy and licks your wrist.',
    '{d} wags its tail and nudges your hand for more.',
    '{d} licks your hand and looks at you like you hung the moon.',
    '{d} does a full body wag and licks your knuckles.',
    '{d} pants happily and licks your hand twice for good measure.',
    '{d} presses its head into your palm, tail wagging.',
    '{d} licks your hand. Then it licks the air, just in case.',
    '{d} wags so hard it nearly falls over, then licks your hand.',
    '{d} licks your hand and sighs contentedly.',
    '{d} wags its tail and grins the way only dogs can.',
    '{d} licks your hand and immediately forgives you for everything.',
)


def _dog_reacts(caller, target):
    try:
        from world.dog_companion import is_companion, _dog_name
    except Exception:
        return
    if not is_companion(target):
        return
    import random
    from evennia.utils import delay
    name = _dog_name(target)
    name = name[:1].upper() + name[1:]
    delay(0.3, caller.msg, random.choice(DOG_PET_LINES).format(d=name))


def _soul(text):
    """Prefix a soul emote line with '*' (once)."""
    if text is None:
        return text
    text = str(text)
    return text if text.startswith("*") else "*" + text


def _hi(caller, rest):
    """IOM 'hi <target>' is a friendly wave: '*You wave Hi! to Zlame.'"""
    actor = caller.key
    rest = (rest or "").strip()
    words = rest.split()
    if words and words[0].lower() in ("at", "to"):
        words = words[1:]
    target = None
    if words:
        target = _match_target(caller, " ".join(words))
        if target is None or target == "ambiguous":
            caller.msg("There is no %s here." % " ".join(words))
            return True
    caller_line = "*You wave Hi!"
    others_line = "%s waves Hi!" % actor
    target_line = None
    if target is not None and target != caller:
        tname = target.key
        caller_line += " to %s" % tname
        others_line += " to %s" % tname
        target_line = "%s waves Hi! to you." % actor
    elif target == caller:
        caller_line += " to yourself"
        others_line += " to themselves"
    caller.msg(caller_line + ".")
    location = caller.location
    if location:
        for obj in location.contents:
            if obj == caller or not (getattr(obj, "has_account", False) or _is_living(obj)):
                continue
            if target is not None and obj == target and target_line:
                obj.msg(target_line)
            else:
                obj.msg(others_line + ".")
    return True


def try_emote(caller, raw_string):
    """Try to run raw_string as an emote. Return True if it was an emote."""
    raw = (raw_string or "").strip()
    if not raw:
        return False
    parts = raw.split(None, 1)
    name = parts[0].lower()
    rest = parts[1].strip() if len(parts) > 1 else ""
    if not name or not name[0].isalpha():
        return False
    if name == "hi":
        return _hi(caller, rest)
    emotes = load_emotes()
    if name not in emotes and name == "wave":
        return _hi(caller, rest)
    if name not in emotes:
        return False
    rules = [_rule_parts(r) for r in emotes[name]]
    available = {tuple(types) for types, _ in rules}
    preps = {tuple(types): prep for types, prep in rules if prep}

    actor = caller.key
    verb1 = name
    verb3 = third_person(name)

    def emit(self_msg, others_msg, target=None, target_msg=None):
        # Sebastian 29 Dec: no asterisk in the same room; * is only for emotes at a distance.
        caller.msg(self_msg)
        if target is not None and verb1 in DOG_LOVE_VERBS:
            _dog_reacts(caller, target)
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

    # Universal 'all' / 'mobs' targeting across every emote (never "There is no all here.").
    if rest:
        _rwords = rest.split()
        if len(_rwords) > 1 and _rwords[0].lower() in ("at", "to"):
            _rwords = _rwords[1:]
        _head = _rwords[0].lower() if _rwords else ""
        _tail_adv = (" " + " ".join(_rwords[1:])) if len(_rwords) > 1 else ""
        if _head in ("all", "everything", "everyone"):
            prep = _prep_for(name, preps.get(("LIV",)) or preps.get(("LIV", "STR")))
            phrase = _join_prep(prep, "everything and everyone in here")
            emit(
                "You %s %s%s." % (verb1, phrase, _tail_adv),
                "%s %s %s%s." % (actor, verb3, phrase, _tail_adv),
            )
            try:
                from world import consequences
                if name in consequences.HOSTILE_EMOTES and caller.location:
                    orig_room = caller.location
                    for _obj in list(orig_room.contents):
                        if _obj == caller or caller.location != orig_room:
                            continue
                        if getattr(_obj.db, "is_monster", False) or _is_living(_obj) or consequences.is_service_npc(_obj) or consequences.is_guard_or_big_npc(_obj):
                            res = consequences.handle_hostile_emote(caller, name, _obj)
                            if res == "banned":
                                break
            except Exception:
                pass
            return True
        if _head in ("mobs", "monsters", "enemies"):
            from world import combat as _cb
            room_mobs = [
                o for o in (caller.location.contents if caller.location else [])
                if _cb.is_monster(o) and int(getattr(o.db, "hp", 1) or 0) > 0
            ]
            if not room_mobs:
                caller.msg("There are no monsters here to %s." % verb1)
                return True
            prep = _prep_for(name, preps.get(("LIV",)) or preps.get(("LIV", "STR")))
            phrase = _join_prep(prep, "every monster in the room")
            emit(
                "You %s %s%s." % (verb1, phrase, _tail_adv),
                "%s %s %s%s." % (actor, verb3, phrase, _tail_adv),
            )
            try:
                from world import consequences
                if name in consequences.HOSTILE_EMOTES:
                    for _mob in list(room_mobs):
                        consequences.handle_hostile_emote(caller, name, _mob)
            except Exception:
                pass
            return True

    # Playful custom social flavor for kick, nudge, and poke.
    if name in ("nudge", "kick", "poke"):
        if not rest:
            if name == "nudge":
                emit("You nudge the air beside you, looking for trouble.",
                     "%s nudges the air playfully." % actor)
            elif name == "kick":
                emit("You kick at a loose cobblestone.",
                     "%s kicks at a loose cobblestone." % actor)
            else:
                emit("You poke at the empty air.",
                     "%s pokes at the empty air." % actor)
            return True

        words = rest.split()
        if len(words) > 1 and words[0].lower() in ("at", "to"):
            words = words[1:]
        target = None
        adverb = ""
        for split in range(len(words), 0, -1):
            t = _match_target(caller, " ".join(words[:split]))
            if t and t != "ambiguous":
                target = t
                adverb = " ".join(words[split:])
                break
        if target is None:
            caller.msg("There is no %s here." % rest)
            return True

        tail = (" " + adverb) if adverb else ""
        tname = target.tier_name() if hasattr(target, "tier_name") else target.key
        is_mon = bool(getattr(target.db, "is_monster", False))
        is_liv = _is_living(target)

        if target == caller:
            if name == "nudge":
                emit("You nudge yourself in the ribs%s." % tail,
                     "%s nudges themselves in the ribs%s." % (actor, tail))
            elif name == "kick":
                emit("You kick yourself in the shin%s. Ouch." % tail,
                     "%s kicks themselves in the shin%s." % (actor, tail))
            else:
                emit("You poke yourself thoughtfully%s." % tail,
                     "%s pokes themselves thoughtfully%s." % (actor, tail))
            return True

        if name == "nudge":
            emit(
                "You nudge %s in the ribs%s." % (tname, tail),
                "%s nudges %s in the ribs%s." % (actor, tname, tail),
                target=target,
                target_msg="%s nudges you in the ribs%s." % (actor, tail),
            )
            return True

        if name == "kick":
            if is_mon:
                emit(
                    "You give %s a sharp boot to the flank%s." % (tname, tail),
                    "%s gives %s a sharp boot to the flank%s." % (actor, tname, tail),
                )
            elif is_liv:
                emit(
                    "You give %s a playful kick in the shin%s." % (tname, tail),
                    "%s gives %s a playful kick in the shin%s." % (actor, tname, tail),
                    target=target,
                    target_msg="%s gives you a playful kick in the shin%s." % (actor, tail),
                )
            else:
                emit(
                    "You kick %s with the toe of your boot%s." % (tname, tail),
                    "%s kicks %s with the toe of their boot%s." % (actor, tname, tail),
                )
            try:
                from world import consequences
                consequences.handle_hostile_emote(caller, "kick", target)
            except Exception:
                pass
            return True

        if name == "poke":
            emit(
                "You poke %s playfully%s." % (tname, tail),
                "%s pokes %s playfully%s." % (actor, tname, tail),
                target=target,
                target_msg="%s pokes you playfully%s." % (actor, tail),
            )
            return True

    if not rest:
        if () in available or not available:
            emit("You %s." % verb1, "%s %s." % (actor, verb3))
            return True
        # emote that always needs a target: fall back to untargeted text anyway
        emit("You %s." % verb1, "%s %s." % (actor, verb3))
        return True

    if available and available == {()}:
        return False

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
                try:
                    from world import consequences
                    consequences.handle_hostile_emote(caller, name, target)
                except Exception:
                    pass
            return True

    # adverb first, optional target after: "smile happily" / "smile happily at achman"
    adverb = words[0]
    remainder = " ".join(words[1:])
    if remainder.lower().startswith(("at ", "to ")):
        remainder = remainder.split(None, 1)[1]
    if not remainder:
        if ("STR",) not in available:
            return False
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

    if not (available & {("LIV",), ("OBJ",), ("LIV", "STR"), ("STR", "LIV")}):
        return False
    caller.msg("There is no %s here." % rest)
    return True


class CmdEmoteApropos(Command):
    """
    List emotes.

    Usage:
      emoteapropos
      emoteapropos <filter>
      ea <filter>
      socials [filter]

    Shows emote names whose name contains the filter, with the argument
    forms each emote accepts (LIV = someone, STR = adverb, OBJ = thing).
    """

    key = "emoteapropos"
    aliases = ["ea", "emotes", "socials", "social"]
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
