"""Collect one combat round and send each recipient a compressed report."""

import functools
import re
from collections import Counter

WIDTH = 38
_capture = None
_frames = []
_COLOR = re.compile(r"\|(?:\[[^\]]*\]|\|)|(?:\|[0-9]{3})|(?:\|[A-Za-z])|\x1b\[[0-9;]*m")
_PROTECTED = re.compile(
    r"\bDEAD\b|CRITICAL|\bcrit(?:ical)?\b|\bstun(?:s|ned)?\b|You receive |Spell effectiveness:|"
    r"New Round|^HP:|^\[.*\]:|level up|You are about to|record|dies\b|you died",
    re.I,
)
_GEAR_DAMAGE = re.compile(r"^Your [A-Za-z]+ deals (\d+) damage\.$")
_RECOVER = re.compile(r"^You recover (\d+) (HP|SP|EP)\.$")


def plain(text):
    return _COLOR.sub("", str(text or ""))


class Line(str):
    def __new__(cls, value, **meta):
        obj = str.__new__(cls, value)
        obj.meta = meta
        return obj


class Bundle(str):
    pass


def split(value):
    if isinstance(value, Bundle):
        return list(value.lines)
    if isinstance(value, Line):
        parts = str(value).split("\n")
        if len(parts) == 1:
            return [value]
        return [Line(parts[0], **value.meta)] + parts[1:]
    return str(value).split("\n")


def join(lines, sep="\n"):
    lines = list(lines)
    if _capture is None:
        return sep.join(str(x) for x in lines)
    b = Bundle(sep.join(str(x) for x in lines))
    b.lines = []
    for x in lines:
        b.lines.extend(split(x))
    return b


def wrap(text, width=WIDTH):
    text = str(text)
    if len(plain(text)) <= width:
        return [text]
    words = text.split(" ")
    out = []
    cur = ""
    active = ""

    def track(s):
        nonlocal active
        for m in _COLOR.finditer(s):
            code = m.group(0)
            active = "" if code in ("|n", "\x1b[0m") else code

    for word in words:
        if not word:
            continue
        candidate = (cur + " " + word) if cur else (active + word)
        if cur and len(plain(candidate)) > width:
            # active was tracked as words were added
            out.append(cur + ("|n" if active else ""))
            cur = active + word
        else:
            cur = candidate
        track(word)
    if cur:
        out.append(cur)
    return out


def _name(obj):
    if obj is None:
        return "Foe"
    try:
        from world import ashen_martial
        if not obj.db.is_monster:
            return str(obj.key or "Someone")
        return ashen_martial.name(obj)
    except Exception:
        return str(getattr(obj, "key", "Foe"))


def _id(obj):
    if obj is None:
        return None
    return getattr(obj, "pk", None) or id(obj)


class Frame:
    def __init__(self, attacker, defender, player):
        self.attacker = attacker
        self.defender = defender
        self.player = player
        self.events = {"own": [], "room": []}


def note(kind, own, room=None):
    if _capture is None or not _frames:
        return
    f = _frames[-1]
    base = {
        "kind": kind,
        "pair": (_id(f.attacker), _id(f.defender)),
        "attacker": _name(f.attacker),
        "defender": _name(f.defender),
    }
    if own is not None:
        m = dict(base)
        m["view_defender"] = f.defender.key if not f.player else "You"
        if f.player:
            m["own_defender"] = _name(f.defender)
            m["attacker"] = "You"
        else:
            m["own_defender"] = "You"
        f.events["own"].append((str(own), m))
    if room is not None:
        m = dict(base)
        m["own_defender"] = _name(f.defender)
        f.events["room"].append((str(room), m))


def annotate(lines, frame, side="own"):
    events = list(frame.events[side])
    result = []
    for value in list(lines or []):
        if isinstance(value, (Line, Bundle)):
            result.append(value)
            continue
        if not isinstance(value, str):
            result.append(value)
            continue
        parts = value.split("\n")
        changed = False
        tagged = []
        for part in parts:
            found = None
            for i, (text, meta) in enumerate(events):
                for j, ep in enumerate(text.split("\n")):
                    if part == ep:
                        # A critical hit has a separate protected banner.
                        if meta["kind"] == "hit" and "CRITICAL" in plain(part):
                            continue
                        found = i
                        break
                if found is not None:
                    break
            if found is None:
                for i, (text, meta) in enumerate(events):
                    if meta["kind"] == "hit":
                        first = text.split("\n")[-1]
                        if first and part.startswith(first + " "):
                            found = i
                            break
            if found is None:
                tagged.append(part)
            else:
                text, meta = events.pop(found)
                tagged.append(Line(part, **meta))
                changed = True
        if not changed:
            result.append(value)
        elif len(tagged) == 1:
            result.append(tagged[0])
        else:
            result.extend(tagged)
    return result


def attacks(player):
    def decorate(fn):
        @functools.wraps(fn)
        def wrapped(char, target, s, *args, **kwargs):
            if _capture is None:
                return fn(char, target, s, *args, **kwargs)
            f = Frame(char, target, True) if player else Frame(target, char, False)
            room = kwargs.get("room_out")
            if room is None and args and isinstance(args[0], list):
                room = args[0]
            start = len(room) if room is not None else 0
            _frames.append(f)
            try:
                result = fn(char, target, s, *args, **kwargs)
            finally:
                _frames.pop()
            lines, hits = result
            key = (_id(f.attacker), _id(f.defender))
            _capture.hits[key] = _capture.hits.get(key, 0) + int(hits or 0)
            if room is not None:
                room[start:] = annotate(room[start:], f, "room")
            return annotate(lines, f, "own"), hits
        return wrapped
    return decorate


def gear_line(key, short, long_text):
    return Line(long_text, kind="gear", key=str(key), short=str(short))


def gear_detail(text):
    return Line(text, kind="detail")


def emit(char, key, short, long_text):
    line = gear_line(key, short, long_text)
    if _capture is not None:
        char.msg(line)
        return
    for out in compress([line], char):
        char.msg(out)


def _counted(line, count, meta):
    suffix = " x%d" % count
    text = str(line)
    # Put the count before trailing colour resets.
    m = re.search(r"((?:\|n|\x1b\[0m)+)$", text)
    tail = m.group(1) if m else ""
    body = text[:-len(tail)] if tail else text
    if body.endswith((".", "!")):
        body = body[:-1]
    result = body + suffix + tail
    if len(plain(result)) <= WIDTH:
        return result
    if meta.get("kind") == "hit":
        p = plain(text)
        prefix = re.match(r"^(\[[^\]]+\]\s*(?:[^\s/]+/[^\s]+\s*)?(?:\(\s*\d+%\))?\s*)", p)
        pre = prefix.group(1).strip() if prefix else ""
        candidates = []
        if meta.get("attacker") and meta.get("defender"):
            verb = "hit" if meta["attacker"] == "You" else "hits"
            defender = "you" if meta["defender"] == "You" else meta["defender"]
            candidates.append("%s %s %s%s" % (meta["attacker"], verb, defender, suffix))
        if pre:
            candidates.append(pre + suffix)
        candidates.append("Repeated hit" + suffix)
        # Keep the damage tier whenever it fits.
        if pre:
            tier = re.match(r"\[[^\]]+\]", pre)
            if tier:
                candidates.insert(0, tier.group(0) + " " + candidates[0])
        for c in candidates:
            if len(plain(c)) <= WIDTH:
                return c
    # Preserve unusually long existing text rather than cutting a word.
    return result


def _avoid_summary(group, hits, ambiguous):
    count = len(group)
    meta = group[0].meta
    defender = meta.get("own_defender") or "Foe"
    attacker = meta.get("attacker") or "Foe"
    all_missed = not hits
    if all_missed:
        candidates = []
        if ambiguous:
            candidates += [
                "%s dodges every blow from %s." % (defender, attacker),
                "%s dodges all of %s's blows." % (defender, attacker),
            ]
        candidates += ["%s dodges every attack." % defender, "Foe dodges every attack."]
    else:
        candidates = []
        if ambiguous:
            candidates += [
                "%s evades %d of %s's blows." % (defender, count, attacker),
                "%s misses %s %d times." % (attacker, defender.lower() if defender == "You" else defender, count),
            ]
        candidates += [
            "%s evades %d attacks." % (defender, count),
            "Foe evades %d attacks." % count,
        ]
    line = next(c for c in candidates if len(c) <= WIDTH or c == candidates[-1])
    if defender == "You":
        line = line.replace("You dodges ", "You dodge ").replace("You evades ", "You evade ")
    return line


class Capture:
    def __init__(self, owner):
        self.owner = owner
        self.buffers = {}
        self.hits = {}


def _compress(lines, char=None, hits=None):
    hits = hits or {}
    lines = list(lines)
    avoids = {}
    hit_counts = Counter()
    repeats = Counter()
    gear_damage = []
    recoveries = {}

    for i, line in enumerate(lines):
        meta = getattr(line, "meta", {}) or {}
        kind = meta.get("kind")
        p = plain(line).strip()
        if kind == "avoid":
            avoids.setdefault(meta["pair"], []).append(line)
        elif kind == "hit":
            hit_counts[meta["pair"]] += 1
        gd = _GEAR_DAMAGE.match(p)
        if gd:
            gear_damage.append((i, int(gd.group(1))))
            continue
        rc = _RECOVER.match(p)
        if rc:
            recoveries.setdefault(rc.group(2), []).append((i, int(rc.group(1))))
        if kind != "gear" and p and not _PROTECTED.search(p):
            repeats[(p, meta.get("pair"))] += 1

    defenders = Counter()
    for pair, group in avoids.items():
        defenders[group[0].meta.get("own_defender")] += 1

    seen = set()
    if char is not None:
        seen = set(char.ndb.holm_seen_procs or [])

    gear = [line for line in lines if (getattr(line, "meta", {}) or {}).get("kind") == "gear"]
    first_gear = []
    compact = Counter()
    for g in gear:
        key = g.meta["key"]
        if key not in seen:
            seen.add(key)
            for part in str(g).split("\n"):
                first_gear.extend(wrap(part))
        else:
            compact[g.meta["short"]] += 1
    if char is not None and gear:
        char.ndb.holm_seen_procs = list(sorted(seen))

    gear_out = list(first_gear)
    if compact:
        tokens = [name if n == 1 else "%s x%d" % (name, n) for name, n in compact.items()]
        cur = "Gear: "
        for token in tokens:
            candidate = cur + token if cur == "Gear: " else cur + ", " + token
            if len(candidate) + 1 > WIDTH and cur != "Gear: ":
                gear_out.append(cur + ",")
                cur = "Gear: " + token
            else:
                cur = candidate
        gear_out.append(cur + ".")

    out = []
    done = set()
    for i, line in enumerate(lines):
        meta = getattr(line, "meta", {}) or {}
        kind = meta.get("kind")
        p = plain(line).strip()
        if kind == "gear":
            if "gear" not in done:
                done.add("gear")
                out.extend(gear_out)
                if len(gear_damage) > 1:
                    out.append("Gear damage: %d." % sum(n for _, n in gear_damage))
            continue
        gd = _GEAR_DAMAGE.match(p)
        if gd and len(gear_damage) > 1:
            if gear:
                continue
            if "gear_damage" not in done:
                done.add("gear_damage")
                out.append("Gear damage: %d." % sum(n for _, n in gear_damage))
            continue
        rc = _RECOVER.match(p)
        if rc and len(recoveries[rc.group(2)]) > 1:
            pool = rc.group(2)
            key = ("recover", pool)
            if key not in done:
                done.add(key)
                out.append("You recover %d %s." % (sum(n for _, n in recoveries[pool]), pool))
            continue
        if kind == "avoid":
            pair = meta["pair"]
            group = avoids[pair]
            if len(group) == 1:
                out.append(str(line))
            else:
                key = ("avoid", pair)
                if key not in done:
                    done.add(key)
                    landed = max(int(hits.get(pair, 0)), int(hit_counts.get(pair, 0)))
                    out.append(_avoid_summary(group, landed, defenders[meta.get("own_defender")] > 1))
            continue
        if p and not _PROTECTED.search(p):
            key = ("repeat", p, meta.get("pair"))
            count = repeats[(p, meta.get("pair"))]
            # Room descriptions can repeat an ordinary hit. Only plain repeated
            # prose, tagged hits and combat flavour are collapsed.
            if count > 1 and not p.startswith(("HP:", "|")):
                if key not in done:
                    done.add(key)
                    out.append(_counted(line, count, meta))
                continue
        out.append(str(line))

    # Direct gear messages can arrive before the normal round report.
    for i, line in enumerate(out):
        if "--------|| New Round ||--------" in str(line):
            if i > 0:
                header = out.pop(i)
                while out and out[0] == "":
                    out.pop(0)
                out.insert(0, header)
                out.insert(0, "")
            break
    return out


def compress(lines, char=None, hits=None):
    return _compress(lines, char, hits)


def capture(char, text=None, from_obj=None, session=None, options=None, sender=None, **kwargs):
    c = _capture
    if c is None or text is None:
        return False
    if from_obj is not None and from_obj != char:
        return False
    if session is not None or options or kwargs:
        return False
    if isinstance(text, tuple):
        if not text or not isinstance(text[0], str):
            return False
        meta = text[1] if len(text) > 1 else None
        kind = meta.get("type") if isinstance(meta, dict) else meta
        if kind not in (None, "text"):
            return False
        text = text[0]
    if not isinstance(text, str):
        return False
    key = id(char)
    if key not in c.buffers:
        c.buffers[key] = {"char": char, "sender": sender or char.msg, "lines": []}
    c.buffers[key]["lines"].extend(split(text))
    return True


def round_output(fn):
    @functools.wraps(fn)
    def wrapped(char, *args, **kwargs):
        global _capture
        if _capture is not None:
            return fn(char, *args, **kwargs)
        c = Capture(char)
        _capture = c
        overridden = False
        original = None
        had_instance = False
        try:
            from typeclasses.characters import Character
            original = char.msg
            overridden = getattr(original, "__func__", None) is not Character.msg
            if overridden:
                had_instance = "msg" in getattr(char, "__dict__", {})

                def owner_msg(text=None, from_obj=None, session=None, options=None, **kw):
                    if capture(char, text, from_obj, session, options, sender=original, **kw):
                        return None
                    extra = dict(kw)
                    if from_obj is not None:
                        extra["from_obj"] = from_obj
                    if session is not None:
                        extra["session"] = session
                    if options is not None:
                        extra["options"] = options
                    return original(text, **extra)

                char.msg = owner_msg
            return fn(char, *args, **kwargs)
        finally:
            _capture = None
            if overridden:
                try:
                    if had_instance:
                        char.msg = original
                    else:
                        del char.msg
                except Exception:
                    char.msg = original
            for buf in c.buffers.values():
                recipient = buf["char"]
                try:
                    result = compress(buf["lines"], recipient, c.hits)
                except Exception:
                    from evennia.utils import logger
                    logger.log_trace()
                    result = [str(x) for x in buf["lines"]]
                if result:
                    try:
                        sender = buf["sender"]
                        # Do not call a stale wrapper; the owner's original sender was restored.
                        sender("\n".join(result))
                    except Exception:
                        from evennia.utils import logger
                        logger.log_trace()
    return wrapped


def install():
    from world import combat_prose as P
    for fname, kind in (
        ("format_player_miss", "avoid"),
        ("format_monster_miss", "avoid"),
        ("format_player_dodge", "avoid"),
        ("format_mob_dodge", "avoid"),
        ("format_player_parry", "avoid"),
    ):
        original = getattr(P, fname)
        if getattr(original, "_holm_output", False):
            continue

        def make(original, kind):
            @functools.wraps(original)
            def wrapped(*args, **kwargs):
                result = original(*args, **kwargs)
                note(kind, result[0], result[1])
                return result
            wrapped._holm_output = True
            return wrapped
        setattr(P, fname, make(original, kind))
