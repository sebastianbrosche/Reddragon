
"""
Typing and English progress for HOLM.

Backs the marketing promise that playing HOLM improves typing and English.

Typing stats, per character:
  commands typed, characters typed, chat speed (words per minute measured
  only on longer typed lines, timed from the previous prompt, so reading
  and thinking pauses are included), accuracy (share of commands the game
  understood), and a weekly trend.

English stats, per character:
  distinct words read in room, item and mob descriptions, distinct words
  the player wrote in say, tell, chat and emotes, and recently met
  less-common words.

Storage: one Attribute per character (literacy). Counters live in memory
(ndb) and are written to the database every FLUSH_EVERY commands, when the
player shows the stats, and when the character is unpuppeted.

Hooks are installed at runtime by install(), which wraps
evennia cmdhandler, Character.at_post_unpuppet, the
no-match command and the return_appearance methods of rooms, items and
creatures. The only shared edit is the cmdset registration.

Glossary hook for the define command:

    from world import literacy_stats
    literacy_stats.recent_uncommon_words(character, limit=5)

No em dashes or en dashes.
"""

import re
import time
from datetime import datetime

FLUSH_EVERY = 20  # two updates per command: input and result
ATTR = "literacy"

SPEED_MIN_CHARS = 15
SPEED_MIN_WORDS = 3
SPEED_MIN_SECONDS = 1.0
SPEED_MAX_SECONDS = 90.0
SPEED_MAX_WPM = 160.0
SPEED_WINDOW = 40

SPEECH_VERBS = {
    "say", "'", '"', "sayto", "tell", "whisper", "page", "reply", "pemote",
    "emote", "pose", ":", ";", "ooc", "chat", "holm", "public", "pub",
    "newbie", "new", "newb", "trade", "tr", "channel", "gchat", "yell",
    "shout", "gsay", "party", "p", "to",
}
TARGETED_VERBS = {"tell", "whisper", "page", "sayto", "to"}

_WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
_MARKUP_RE = re.compile(r"\|\[?[0-9a-zA-Z]?|\x1b\[[0-9;]*[A-Za-z]")

COMMON_WORDS = frozenset("""
the be to of and a in that have i it for not on with he as you do at this but his by from they we say her she or an will my one all would there their what so up out if about who get which go me when make can like time no just him know take people into year your good some could them see other than then now look only come its over think also back after use two how our work first well way even new want because any these give day most us is are was were been has had did said says am does done being having shall should may might must cannot cant dont youre thats theres heres whats lets
man men woman women child children boy girl person life world hand hands eye eyes head face place thing things part parts case point group number week month night home house room rooms door doors water fire air light dark darkness ground land sea river road way side end name line word story fact kind lot right left small large big little long short high low old young great bad early late hard easy strong weak full empty open closed close near far next last own same different few many much more less least such very too still even ever never always often sometimes again once twice here where why while until before above below under between through around against without within along across behind beside upon off down away
goes went gone going comes came coming gets got getting makes made making takes took taken seeing sees saw seen knows knew known thinks thought looks looked wants wanted used uses using finds found gives gave given tells told works worked calls called tries tried asks asked needs needed feels felt becomes became leaves put puts means meant keeps kept lets begins began seems seemed helps helped talks talked turns turned starts started shows showed shown hears heard plays played runs ran moves moved lives lived believes holds held brings brought happens happened writes wrote written sits sat stands stood loses lost pays paid meets met includes included continues sets learns learned changes changed leads led understands watches watched follows followed stops stopped creates speaks spoke reads walks walked wins won teaches taught offers offered remembers considers appears buys bought waits waited serves dies died sends sent builds built stays stayed falls fell cuts reaches reached kills killed remains
north south east west northeast northwest southeast southwest upstairs downstairs exit exits you your yours yourself something nothing someone anything everything nobody somebody please thank thanks hello yes yeah okay sure sorry
""".split())


def _plain(text):
    if text is None:
        return ""
    if isinstance(text, tuple) and text:
        text = text[0]
    if isinstance(text, (list, tuple)):
        text = " ".join(str(t) for t in text)
    if not isinstance(text, str):
        text = str(text)
    return _MARKUP_RE.sub(" ", text)


def words_in(text):
    """Lower-case word tokens in a piece of text (markup stripped)."""
    return [w.lower().strip("'") for w in _WORD_RE.findall(_plain(text)) if w.strip("'")]


def is_uncommon(word):
    w = (word or "").lower()
    return len(w) >= 5 and w not in COMMON_WORDS and "'" not in w


def _is_player(char):
    try:
        if char is None or not hasattr(char, "attributes"):
            return False
        # Monsters and town NPCs also inherit from Character. Only track
        # characters controlled by a player account.
        return bool(getattr(char, "db_account_id", None) or getattr(char, "has_account", False))
    except Exception:
        return False


def week_key(now=None):
    dt = datetime.fromtimestamp(now if now is not None else time.time())
    iso = dt.isocalendar()
    return "%04d-W%02d" % (iso[0], iso[1])


def _prev_week(wk):
    year, num = wk.split("-W")
    year, num = int(year), int(num)
    if num > 1:
        return "%04d-W%02d" % (year, num - 1)
    last = datetime(year - 1, 12, 28).isocalendar()
    return "%04d-W%02d" % (last[0], last[1])


def _blank():
    return {
        "commands": 0,
        "chars": 0,
        "ok": 0,
        "bad": 0,
        "speed": [],
        "weeks": {},
        "read": [],
        "used": [],
        "recent": [],
        "read_weeks": {},
    }


def _load(char):
    data = char.attributes.get(ATTR)
    base = _blank()
    # Evennia returns _SaverDict, which is not a dict subclass.
    if hasattr(data, "items"):
        for k, v in data.items():
            base[k] = v
    return base


def _pending(char):
    pend = getattr(char.ndb, "literacy_pending", None)
    if pend is None:
        pend = {
            "commands": 0, "chars": 0, "ok": 0, "bad": 0,
            "speed": [], "weeks": {}, "read": [], "used": [], "recent": [],
            "read_weeks": {}, "dirty": 0,
        }
        char.ndb.literacy_pending = pend
    return pend


def _week_bucket(weeks, wk):
    b = weeks.get(wk)
    if b is None:
        b = {"commands": 0, "chars": 0, "ok": 0, "bad": 0, "speed": []}
        weeks[wk] = b
    return b


def _merge_counts(data, pend):
    for k in ("commands", "chars", "ok", "bad"):
        data[k] = int(data.get(k) or 0) + int(pend.get(k) or 0)
    data["speed"] = (list(data.get("speed") or []) + list(pend["speed"]))[-SPEED_WINDOW:]
    weeks = {wk: dict(b) for wk, b in (data.get("weeks") or {}).items()}
    for wk, b in pend["weeks"].items():
        tgt = _week_bucket(weeks, wk)
        for k in ("commands", "chars", "ok", "bad"):
            tgt[k] = int(tgt.get(k) or 0) + int(b.get(k) or 0)
        tgt["speed"] = (list(tgt.get("speed") or []) + list(b.get("speed") or []))[-SPEED_WINDOW:]
    for wk in sorted(weeks)[:-12]:
        weeks.pop(wk, None)
    data["weeks"] = weeks

    read = list(data.get("read") or [])
    seen = set(read)
    read_weeks = dict(data.get("read_weeks") or {})
    for w, wk in pend["read"]:
        if w not in seen:
            seen.add(w)
            read.append(w)
            read_weeks[wk] = int(read_weeks.get(wk) or 0) + 1
    for wk in sorted(read_weeks)[:-12]:
        read_weeks.pop(wk, None)
    data["read"] = read
    data["read_weeks"] = read_weeks

    used = list(data.get("used") or [])
    used_set = set(used)
    for w in pend["used"]:
        if w not in used_set:
            used_set.add(w)
            used.append(w)
    data["used"] = used

    recent = list(data.get("recent") or [])
    for w in pend["recent"]:
        if w in recent:
            recent.remove(w)
        recent.append(w)
    data["recent"] = recent[-40:]
    return data


def flush(char):
    """Write pending counters to the database Attribute."""
    pend = getattr(char.ndb, "literacy_pending", None)
    if not pend or not pend.get("dirty"):
        return False
    data = _merge_counts(_load(char), pend)
    char.attributes.add(ATTR, data)
    char.ndb.literacy_pending = None
    return True


def snapshot(char):
    """Stored data merged with anything still pending in memory."""
    data = _load(char)
    pend = getattr(char.ndb, "literacy_pending", None)
    if pend and pend.get("dirty"):
        data = _merge_counts(data, pend)
    return data


def _split(raw):
    text = (raw or "").strip()
    if not text:
        return "", ""
    if text[0] in ("'", '"', ":", ";"):
        return text[0], text[1:].strip()
    parts = text.split(None, 1)
    return parts[0].lower(), (parts[1].strip() if len(parts) > 1 else "")


def speech_text(raw):
    """The message part of a say/tell/chat/emote line, or None."""
    verb, rest = _split(raw)
    if verb not in SPEECH_VERBS or not rest:
        return None
    if verb in TARGETED_VERBS:
        if "=" in rest:
            rest = rest.split("=", 1)[1]
        else:
            bits = rest.split(None, 1)
            rest = bits[1] if len(bits) > 1 else ""
    rest = rest.strip()
    if not rest or rest.lower() in ("on", "off", "last"):
        return None
    return rest


def note_input(char, raw, now=None):
    """Record one typed line. Called before the command runs."""
    if not _is_player(char):
        return
    stripped = (raw or "").replace("\r", "").replace("\n", "").strip()
    if not stripped:
        return
    now = now if now is not None else time.time()
    pend = _pending(char)
    wb = _week_bucket(pend["weeks"], week_key(now))
    pend["commands"] += 1
    pend["chars"] += len(stripped)
    wb["commands"] += 1
    wb["chars"] += len(stripped)

    prev = getattr(char.ndb, "literacy_prompt_at", None)
    spoken = speech_text(stripped)
    qualifies = len(stripped) >= SPEED_MIN_CHARS and (
        spoken is not None or len(stripped.split()) >= SPEED_MIN_WORDS
    )
    if qualifies and prev:
        elapsed = now - prev
        if SPEED_MIN_SECONDS <= elapsed <= SPEED_MAX_SECONDS:
            wpm = (len(stripped) / 5.0) / (elapsed / 60.0)
            if 1.0 <= wpm <= SPEED_MAX_WPM:
                wpm = round(wpm, 1)
                pend["speed"].append(wpm)
                wb["speed"].append(wpm)
    char.ndb.literacy_spoken = spoken
    pend["dirty"] += 1
    if pend["dirty"] >= FLUSH_EVERY:
        flush(char)


def note_prompt(char, now=None):
    """Output went to the player; start timing the next typed line."""
    try:
        char.ndb.literacy_prompt_at = now if now is not None else time.time()
    except Exception:
        pass


def note_result(char, failed):
    """Record whether the typed line was understood."""
    if not _is_player(char):
        return
    pend = _pending(char)
    wb = _week_bucket(pend["weeks"], week_key())
    spoken = getattr(char.ndb, "literacy_spoken", None)
    if failed:
        pend["bad"] += 1
        wb["bad"] += 1
    else:
        pend["ok"] += 1
        wb["ok"] += 1
        if spoken:
            for w in words_in(spoken):
                if len(w) >= 2 or w in ("a", "i"):
                    pend["used"].append(w)
                    if is_uncommon(w):
                        pend["recent"].append(w)
    char.ndb.literacy_spoken = None
    pend["dirty"] += 1
    if pend["dirty"] >= FLUSH_EVERY:
        flush(char)


def note_read(looker, text):
    """Record words in a description shown to a player."""
    if not _is_player(looker) or not text:
        return
    ws = [w for w in words_in(text) if len(w) >= 2 or w in ("a", "i")]
    if not ws:
        return
    pend = _pending(looker)
    wk = week_key()
    queued = {w for w, _ in pend["read"]}
    stored = set(_load(looker).get("read") or [])
    for w in dict.fromkeys(ws):
        if w not in queued and w not in stored:
            pend["read"].append((w, wk))
            queued.add(w)
            if is_uncommon(w):
                pend["recent"].append(w)
    if pend["read"]:
        pend["dirty"] = max(pend["dirty"], 1)


_DEFINED = {}


def _in_glossary(word):
    try:
        from world import glossary
    except ImportError:
        return True
    if word not in _DEFINED:
        try:
            found = bool(glossary.lookup(word))
        except Exception:
            return True
        if len(_DEFINED) > 5000:
            _DEFINED.clear()
        _DEFINED[word] = found
    return _DEFINED[word]


def recent_uncommon_words(character, limit=5):
    """Glossary hook: recently met less-common words, newest first.

    Prefer words that the existing define command can explain.
    """
    recent = list(snapshot(character).get("recent") or [])
    recent.reverse()
    limit = max(0, int(limit))
    chosen = []
    rest = []
    for w in recent:
        if w.startswith("playbot") or w.startswith("mapbot"):
            continue
        if _in_glossary(w):
            chosen.append(w)
            if len(chosen) >= limit:
                return chosen
        else:
            rest.append(w)
    return (chosen + rest)[:limit]


def _avg(samples):
    samples = list(samples or [])
    return sum(samples) / len(samples) if samples else None


def _accuracy(ok, bad):
    total = int(ok or 0) + int(bad or 0)
    return 100.0 * int(ok or 0) / total if total else None


def _num(n):
    return "{:,}".format(int(n or 0))


def _trend(cs, ps, ca, pa):
    bits = []
    if cs is not None and ps is not None:
        if cs - ps >= 2:
            bits.append("faster")
        elif ps - cs >= 2:
            bits.append("slower")
    if ca is not None and pa is not None:
        if ca - pa >= 2:
            bits.append("fewer typos")
        elif pa - ca >= 2:
            bits.append("more typos")
    if bits:
        return "Trend: " + " and ".join(bits) + " than last week"
    return "Trend: steady, much the same"


def format_typing(char, now=None):
    data = snapshot(char)
    lines = ["Typing practice, measured quietly"]
    lines.append("Commands typed: %s" % _num(data.get("commands")))
    lines.append("Characters typed: %s" % _num(data.get("chars")))
    avg = _avg(data.get("speed"))
    lines.append("Chat speed: no long lines yet" if avg is None else "Chat speed: %d wpm" % round(avg))
    lines.append("(long lines, timed from the")
    lines.append("last prompt, pauses included)")
    acc = _accuracy(data.get("ok"), data.get("bad"))
    if acc is None:
        lines.append("Accuracy: nothing typed yet")
    else:
        lines.append("Accuracy: %d%% understood" % round(acc))
        lines.append("(%s typos or unknown commands)" % _num(data.get("bad")))
    wk = week_key(now)
    weeks = data.get("weeks") or {}
    cur = weeks.get(wk) or {}
    prev = weeks.get(_prev_week(wk)) or {}
    lines.append("This week: %s commands" % _num(cur.get("commands")))
    cs, ps = _avg(cur.get("speed")), _avg(prev.get("speed"))
    ca = _accuracy(cur.get("ok"), cur.get("bad"))
    pa = _accuracy(prev.get("ok"), prev.get("bad"))
    if cs is not None:
        lines.append("  chat speed %d wpm" % round(cs))
    if ca is not None:
        lines.append("  accuracy %d%%" % round(ca))
    if not prev:
        lines.append("Last week: no record yet")
    else:
        lines.append("Last week: %s commands" % _num(prev.get("commands")))
        if ps is not None:
            lines.append("  chat speed %d wpm" % round(ps))
        if pa is not None:
            lines.append("  accuracy %d%%" % round(pa))
        lines.append(_trend(cs, ps, ca, pa))
    return "\n".join(lines)


def format_words(char, now=None):
    data = snapshot(char)
    lines = ["English, gathered one room at a time"]
    lines.append("Distinct words read: %s" % _num(len(data.get("read") or [])))
    lines.append("Distinct words you wrote: %s" % _num(len(data.get("used") or [])))
    new = int((data.get("read_weeks") or {}).get(week_key(now)) or 0)
    lines.append("New words read this week: %s" % _num(new))
    recent = recent_uncommon_words(char, 5)
    saved = set()
    try:
        from world import glossary

        saved = {str(w).lower() for w in glossary.saved(char)}
    except Exception:
        pass
    if recent:
        lines.append("Recently met, less common:")
        for w in recent:
            mark = " *" if w in saved else ""
            lines.append("  " + w + mark)
        if saved.intersection(recent):
            lines.append("(* saved to mywords)")
        hint = "define %s: meaning" % recent[0]
        lines.append(hint if len(hint) <= 38 else "define <word>: meaning")
        lines.append("define <word> save: keep it")
    else:
        lines.append("No rare words met yet. Go look")
        lines.append("at something old and dusty.")
    return "\n".join(lines)


def _chain_has(fn):
    """True if our wrapper is this function or nested inside later wrappers."""
    seen = set()
    todo = [fn]
    while todo and len(seen) < 30:
        f = todo.pop()
        if f is None or id(f) in seen:
            continue
        seen.add(id(f))
        if getattr(f, "_literacy_hook", False):
            return True
        for d in list(getattr(f, "__defaults__", None) or ()):
            if callable(d):
                todo.append(d)
        for cell in list(getattr(f, "__closure__", None) or ()):
            try:
                d = cell.cell_contents
            except ValueError:
                continue
            if callable(d) and getattr(d, "__module__", "") in (
                "world.first_steps", "world.literacy_stats", "world.gear_wear", "world.glossary"
            ):
                todo.append(d)
    return False


def _wrap(cls, name, factory):
    orig = getattr(cls, name, None)
    if orig is None or _chain_has(orig):
        return
    new = factory(orig)
    new._literacy_hook = True
    setattr(cls, name, new)


_TRACKED = {}


def flush_all():
    """Save every character's pending counters, for a reload or shutdown."""
    for char in list(_TRACKED.values()):
        try:
            if char.pk:
                flush(char)
        except Exception:
            pass


def _character_for_call(called_by, callertype, session):
    try:
        if callertype == "session":
            return getattr(called_by, "puppet", None)
        if callertype == "account":
            return called_by.get_puppet(session) if session is not None else None
        return called_by
    except Exception:
        return None


def _install_cmdhandler():
    """Track commands in Evennia's central handler.

    Live telnet and web clients call cmdhandler directly from the input
    function; only bot calls go through Character.execute_cmd.
    """
    import functools

    from evennia.commands import cmdhandler as handler_mod
    from evennia.server import inputfuncs
    from evennia.objects import objects as evennia_objects
    from evennia.accounts import accounts as evennia_accounts

    def factory(orig):
        @functools.wraps(orig)
        def cmdhandler(called_by, raw_string, *args, **kwargs):
            char = None
            testing = kwargs.get("_testing", args[0] if args else False)
            try:
                if not testing and isinstance(raw_string, str) and raw_string.strip():
                    callertype = kwargs.get("callertype", args[1] if len(args) > 1 else "session")
                    session = kwargs.get("session", args[2] if len(args) > 2 else None)
                    candidate = _character_for_call(called_by, callertype, session)
                    if _is_player(candidate) and not getattr(candidate.ndb, "_literacy_depth", 0):
                        char = candidate
            except Exception:
                char = None
            if char is None:
                return orig(called_by, raw_string, *args, **kwargs)

            char.ndb._literacy_depth = 1
            char.ndb.literacy_failed = False
            _TRACKED[char.pk] = char
            try:
                note_input(char, raw_string)
            except Exception:
                pass

            done = [False]

            def finish(result=None):
                if not done[0]:
                    done[0] = True
                    try:
                        note_result(char, bool(getattr(char.ndb, "literacy_failed", False)))
                        note_prompt(char)
                        if char.pk and not getattr(char, "db_account_id", None):
                            flush(char)
                    except Exception:
                        pass
                    finally:
                        char.ndb._literacy_depth = 0
                return result

            try:
                result = orig(called_by, raw_string, *args, **kwargs)
            except Exception:
                finish()
                raise
            from twisted.internet.defer import Deferred

            if isinstance(result, Deferred):
                result.addBoth(finish)
            else:
                finish()
            return result

        return cmdhandler

    _wrap(handler_mod, "cmdhandler", factory)
    for mod, name in (
        (inputfuncs, "cmdhandler"),
        (evennia_objects, "_CMDHANDLER"),
        (evennia_accounts, "_CMDHANDLER"),
    ):
        _wrap(mod, name, factory)


_shutdown_registered = False


def install():
    """Install tracking hooks once per process. Safe to call often."""
    global _shutdown_registered
    from typeclasses.characters import Character

    _install_cmdhandler()

    def mk_unpuppet(orig):
        def at_post_unpuppet(self, *a, **kw):
            res = orig(self, *a, **kw)
            try:
                flush(self)
            except Exception:
                pass
            return res
        return at_post_unpuppet

    _wrap(Character, "at_post_unpuppet", mk_unpuppet)

    try:
        from commands.nomatch import CmdReddragonNoMatch

        def mk_nomatch(orig):
            def func(self):
                caller = self.caller
                character = caller if hasattr(caller, "contents_get") else (
                    getattr(self, "character", None) or caller
                )
                try:
                    if _is_player(character):
                        character.ndb.cmd_failed = False
                except Exception:
                    pass
                res = orig(self)
                try:
                    if getattr(character.ndb, "cmd_failed", False):
                        character.ndb.literacy_failed = True
                except Exception:
                    pass
                return res
            return func

        _wrap(CmdReddragonNoMatch, "func", mk_nomatch)
    except Exception:
        pass

    _install_appearance()

    if not _shutdown_registered:
        _shutdown_registered = True
        try:
            from twisted.internet import reactor

            reactor.addSystemEventTrigger("before", "shutdown", flush_all)
        except Exception:
            pass


def _install_appearance():
    import importlib

    def mk(orig):
        def return_appearance(self, looker, *a, **kw):
            if not _is_player(looker):
                return orig(self, looker, *a, **kw)
            ndb = getattr(looker, "ndb", None)
            nested = bool(ndb is not None and getattr(ndb, "_literacy_app", False))
            if ndb is not None and not nested:
                ndb._literacy_app = True
            try:
                text = orig(self, looker, *a, **kw)
            finally:
                if ndb is not None and not nested:
                    ndb._literacy_app = False
            if not nested:
                try:
                    note_read(looker, text)
                except Exception:
                    pass
            return text
        return return_appearance

    for modname, clsname in (
        ("typeclasses.rooms", "Room"),
        ("typeclasses.objects", "Object"),
        ("typeclasses.items", "GameItem"),
        ("typeclasses.monsters", "Monster"),
        ("typeclasses.monsters", "Corpse"),
        ("typeclasses.characters", "Character"),
        ("typeclasses.cityfolk", "CityNPC"),
        ("typeclasses.cityfolk", "Cityfolk"),
    ):
        try:
            cls = getattr(importlib.import_module(modname), clsname, None)
            if isinstance(cls, type) and (
                clsname == "Object" or "return_appearance" in cls.__dict__
            ):
                _wrap(cls, "return_appearance", mk)
        except Exception:
            pass
