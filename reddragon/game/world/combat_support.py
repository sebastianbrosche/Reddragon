"""Ranged party songs, support healing, regeneration trance and potion choice."""

import importlib
import random
import re
import time
from collections import deque

from world import equipment_display

RANGE = 3

# command: (guilds, level, description)
# Wayfarer levels are five times the old 20 level guilds.
SONGS = {
    # key: (level in Wayfarer terms, title, stats, pool, fraction)
    "ox": (5, "March of the Stubborn Ox", ("str", "con"), None, 0),
    "mountain": (10, "Hymn of the Sleeping Mountain", ("size", "hp"), "hp", 1.00),
    "bellows": (15, "Ballad of the Broken Bellows", ("ep", "sta"), "ep", 0.45),
    "lantern": (20, "Tune of the Last Lantern", ("crit", "attack"), None, 0),
    "hearth": (5, "Chime by the Hearth", ("hpr", "spr"), None, 0),
    "scholar": (5, "Song of the Old Librarian", ("int", "wis"), None, 0),
}
SONG_GUILDS = ("Wayfarer", "Gilded Troupe")
SUPPORT_GUILDS = ("Dawnweaver", "Wayfarer", "Aegisweaver", "Grovekeeper")
TRANCE_GUILDS = ("Ashen Fist", "Dawnweaver", "Grovekeeper", "Wayfarer")

ABILITIES = {
    "chorus": (SONG_GUILDS, 5, "Sing a party song that reaches members up to 3 rooms away: ox, mountain, bellows, lantern, hearth."),
    "mending warmth": (SUPPORT_GUILDS, 4, "Surround yourself or an ally with warmth that restores health over 5 rounds."),
    "kindle vigor": (SUPPORT_GUILDS, 6, "Restore spell points and endurance to yourself or an ally, then keep restoring them."),
    "kindled focus": (("Stormbinder", "Grovekeeper", "Arcane Evoker", "Cosmologist", "Aegisweaver",
                      "Dawnweaver", "Ossuary", "Inquisitor of Dusk", "Coven of Mind", "Heathen", "Wayfarer"),
                     5, "Trainable passive: some offensive casts deal more damage. Better training triggers it more often."),
    "rune sight": (("Stormbinder", "Grovekeeper", "Arcane Evoker", "Cosmologist", "Aegisweaver",
                   "Dawnweaver", "Ossuary", "Inquisitor of Dusk", "Coven of Mind", "Heathen", "Wayfarer"),
                  2, "Trainable passive: sometimes reveals the exact effectiveness of a spell. Higher training reveals it more often."),
    "stillwater trance": (TRANCE_GUILDS, 8, "Settle for 2 rounds, then regenerate health, spell points and endurance out of combat."),
}

_usage = {}
_adaptive = {"value": 1.0}


def _i(v):
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def guilds_of(char):
    out = []
    try:
        from world import guild_menu
        out.extend(list(guild_menu.main_guilds_of(char) or []))
    except Exception:
        pass
    for g in [getattr(char.db, "char_class", None)] + list(getattr(char.db, "main_guilds", None) or []):
        if g and g not in out:
            out.append(g)
    return out


def level_in(char, guild):
    if guild not in guilds_of(char):
        return 0
    from world import guild_menu
    try:
        lv = int(guild_menu.guild_level_of(char, guild) or 0)
    except Exception:
        lv = 0
    if not lv:
        levels = char.db.main_guild_levels or {}
        lv = _i(levels.get(guild)) if hasattr(levels, "get") else 0
        lv = lv or _i(char.db.guild_level) or 1
    return lv


def bard_level(char):
    best = 0
    for g in SONG_GUILDS:
        lv = level_in(char, g)
        if g == "Wayfarer":
            if char.db.wayfarer_path == "cosmologist":
                continue
            best = max(best, lv)
        else:
            best = max(best, lv * 5)
    return best


def available(char, ability):
    if ability == "chorus":
        return bard_level(char) >= 5
    gs, need, _ = ABILITIES[ability]
    return any(level_in(char, g) >= need for g in gs)


def stat_line(stat, rising=True):
    key = equipment_display._canonical(stat) or stat
    pair = equipment_display.MESSAGES.get(key)
    if not pair:
        return None
    return pair[0 if rising else 1]


def stat_lines(stats, rising=True):
    out = []
    for s in stats or ():
        line = stat_line(s, rising)
        if line and line not in out:
            out.append(line)
    return out


def _state(char):
    raw = getattr(char.db, "holm_support", None)
    out = {}
    if raw:
        for k, v in dict(raw).items():
            d = dict(v)
            d["stats"] = list(d.get("stats") or [])
            out[k] = d
    return out


def _save(char, state):
    char.db.holm_support = state if state else None


def active(char, key=None):
    if char is None or not hasattr(char, "db"):
        return False if key else {}
    # Fast path: only buffed characters store this attribute.
    if not char.db.holm_support:
        return False if key else {}
    now = time.time()
    st = _state(char)
    if key:
        b = st.get(key)
        return bool(b and float(b.get("until", 0)) > now)
    return {k: v for k, v in st.items() if float(v.get("until", 0)) > now}


def restore(char, pool, amount):
    cur = _i(getattr(char.db, pool))
    mx = _i(getattr(char.db, "max_" + pool))
    if pool == "hp" and cur <= 0:
        return 0
    if mx <= 0 or amount <= 0:
        return 0
    new = max(cur, min(mx, cur + int(amount)))
    setattr(char.db, pool, new)
    return new - cur


def _share(char, pool, pct):
    return max(1, int(round(_i(getattr(char.db, "max_" + pool)) * pct)))


def apply(char, key, stats, seconds, pool=None, fraction=0, tick=None, ticks=0, announce=True):
    update(char)
    st = _state(char)
    now = time.time()
    old = st.get(key)
    if old:
        old["until"] = now + seconds
        if tick:
            old["ticks"] = ticks
            old["tick"] = dict(tick)
        st[key] = old
    else:
        b = {"until": now + seconds, "stats": list(stats), "pool": pool, "added": 0,
             "tick": dict(tick or {}), "ticks": int(ticks), "next": now + 3}
        if pool:
            mx = _i(getattr(char.db, "max_" + pool))
            base_max = mx
            for other in st.values():
                if other.get("pool") == pool:
                    base_max -= _i(other.get("added"))
            added = max(1, int(round(max(1, base_max) * fraction)))
            setattr(char.db, "max_" + pool, mx + added)
            if pool != "hp" or _i(char.db.hp) > 0:
                setattr(char.db, pool, _i(getattr(char.db, pool)) + added)
            b["added"] = added
        st[key] = b
    _save(char, st)
    if announce:
        for line in stat_lines(stats, True):
            char.msg(line)
    _ensure_timer(char)
    return bool(old)


def remove(char, key, notify=True):
    st = _state(char)
    b = st.pop(key, None)
    if not b:
        return
    pool = b.get("pool")
    added = _i(b.get("added"))
    if pool and added:
        mx = max(1, _i(getattr(char.db, "max_" + pool)) - added)
        setattr(char.db, "max_" + pool, mx)
        cur = _i(getattr(char.db, pool))
        if pool == "hp":
            if cur > 0:
                setattr(char.db, pool, max(1, min(mx, cur - added)))
        else:
            setattr(char.db, pool, max(0, min(mx, cur)))
    _save(char, st)
    if notify:
        remaining = set()
        for other in st.values():
            remaining.update(other.get("stats") or [])
        for line in stat_lines([s for s in b.get("stats", []) if s not in remaining], False):
            char.msg(line)


def update(char, now=None):
    if char is None or getattr(char, "pk", None) is None or not char.db.holm_support:
        return
    now = time.time() if now is None else now
    st = _state(char)
    changed = False
    for key, b in list(st.items()):
        tick = b.get("tick") or {}
        while tick and _i(b.get("ticks")) > 0 and now + 0.01 >= float(b.get("next", 0)):
            if key == "trance":
                from world import combat
                if combat.in_combat(char):
                    break
            if _i(char.db.hp) > 0:
                for pool, pct in tick.items():
                    restore(char, pool, _share(char, pool, float(pct) * float(_adaptive["value"])))
            b["ticks"] = _i(b.get("ticks")) - 1
            b["next"] = float(b.get("next", now)) + 3
            changed = True
        if changed:
            cur = _state(char)
            cur[key] = b
            _save(char, cur)
        if now + 0.01 >= float(b.get("until", 0)):
            remove(char, key)
        elif key == "trance":
            from world import combat
            if combat.in_combat(char):
                remove(char, key)


def _ensure_timer(char):
    if char.ndb.holm_support_timer:
        return
    st = _state(char)
    if not st:
        return
    now = time.time()
    waits = []
    for b in st.values():
        waits.append(float(b["until"]) - now)
        if b.get("tick") and _i(b.get("ticks")) > 0:
            waits.append(float(b["next"]) - now)
    wait = max(0.1, min(waits))
    try:
        from evennia.utils import delay

        def run():
            char.ndb.holm_support_timer = False
            if getattr(char, "pk", None) is None:
                return
            try:
                update(char)
                _ensure_timer(char)
            except Exception:
                from evennia.utils import logger
                logger.log_trace()

        char.ndb.holm_support_timer = True
        delay(wait + 0.02, run)
    except Exception:
        char.ndb.holm_support_timer = False
        from evennia.utils import logger
        logger.log_trace()


def resume(char):
    try:
        if char is not None and char.db.holm_support:
            update(char)
            _ensure_timer(char)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()


def party(char):
    out = [char]
    try:
        from world import party_system
        p = party_system.party_of(char)
        if p:
            for m in party_system.members_of(p):
                if m not in out:
                    out.append(m)
    except Exception:
        pass
    return out


def distances(room, limit=RANGE, wanted=None):
    """Breadth first walk through exits, stopping early once every target is found."""
    if room is None:
        return {}
    seen = {room.pk: 0}
    todo = deque([(room, 0)])
    remaining = set(wanted or [])
    remaining.discard(room.pk)
    while todo:
        here, d = todo.popleft()
        if d >= limit:
            continue
        for ex in here.exits:
            dest = ex.destination
            if dest is None or dest.pk in seen:
                continue
            seen[dest.pk] = d + 1
            remaining.discard(dest.pk)
            todo.append((dest, d + 1))
            if wanted is not None and not remaining:
                return seen
    return seen


def _pay(char, sp=0, ep=0):
    if sp > _i(char.db.sp) and sp:
        char.msg("You need %d spell points." % sp)
        return False
    if ep > _i(char.db.ep) and ep:
        char.msg("You are too tired for that.")
        return False
    if sp:
        char.db.sp = _i(char.db.sp) - sp
    if ep:
        char.db.ep = _i(char.db.ep) - ep
    return True


def _count(key):
    _usage[key] = _usage.get(key, 0) + 1


def controlled(char):
    return bool(_i(char.ndb.holm_frozen) or _i(char.ndb.stunned_rounds))


def chorus(char, args):
    args = " ".join((args or "").lower().split())
    bl = bard_level(char)
    if args == "scholar" and "Ashen Fist" in guilds_of(char):
        bl = max(bl, level_in(char, "Ashen Fist"))
    if bl < 5:
        return "You need a Wayfarer or Gilded Troupe level."
    if not args or args == "list":
        lines = ["Songs: chorus <song>"]
        for k, (need, title, stats, _p, _f) in SONGS.items():
            if bl >= need:
                lines.append("%s: %s" % (k, title))
            else:
                lines.append("%s: Wayfarer level %d" % (k, need))
        return "\n".join(lines)
    if args not in SONGS:
        return "Unknown song. Try: chorus list"
    need, title, stats, pool, fraction = SONGS[args]
    if bl < need:
        return "You learn that at Wayfarer level %d." % need
    if controlled(char) or _i(char.db.hp) <= 0:
        return "You cannot sing right now."
    if not _pay(char, sp=10):
        return None
    listeners = [char] if args in ("hearth", "scholar") else party(char)
    wanted = [m.location.pk for m in listeners if m.location is not None]
    dist = distances(char.location, RANGE, wanted)
    char.msg("You sing: %s." % title)
    for m in listeners:
        if _i(m.db.hp) <= 0:
            continue
        d = dist.get(m.location.pk) if m.location is not None else None
        if d is None:
            m.msg("You hear %s faintly, too far away." % char.key)
            char.msg("%s is too far to hear you." % m.key)
            continue
        if d > 0:
            m.msg("You hear %s singing from afar." % char.key)
        tick = {"hp": 0.02, "sp": 0.02} if args == "hearth" else None
        seconds = 120 if args != "hearth" else 30
        apply(m, "song_" + args, stats, seconds, pool=pool, fraction=fraction,
              tick=tick, ticks=10 if tick else 0)
    _count("chorus")
    return None


def support(char, ability, args=""):
    if not available(char, ability):
        return "You have not learned %s." % ability
    if controlled(char) or _i(char.db.hp) <= 0:
        return "You cannot do that right now."
    text = (args or "").strip()
    target = char
    if text and text.lower() not in ("me", "self"):
        members = [m for m in party(char) if m.location == char.location]
        hits = [m for m in members if (m.key or "").lower().startswith(text.lower())]
        if not hits:
            hits = [o for o in (char.location.contents if char.location else [])
                    if (o.key or "").lower() == text.lower() and o != char
                    and not o.db.is_monster and hasattr(o, "has_account") and o.has_account]
        if not hits:
            return "No ally by that name here."
        target = hits[0]
    if _i(target.db.hp) <= 0:
        return "That ally is beyond a song."
    if not _pay(char, sp=8):
        return None
    if ability == "mending warmth":
        if target != char:
            char.msg("Warmth gathers around %s." % target.key)
        target.msg("A warm glow settles over you.")
        apply(target, "warmth", ("hpr",), 15, tick={"hp": 0.06}, ticks=5)
    else:
        if target != char:
            char.msg("You snap, and %s wakes up." % target.key)
        target.msg("Energy fizzes through your fingers.")
        restore(target, "sp", _share(target, "sp", 0.20))
        restore(target, "ep", _share(target, "ep", 0.20))
        apply(target, "vigor", ("spr", "epr"), 15, tick={"sp": 0.05, "ep": 0.05}, ticks=5)
    _count(ability)
    return None


def trance(char, args=""):
    from world import combat
    if (args or "").strip().lower() in ("stop", "end"):
        char.ndb.holm_trance_prep = None
        if active(char, "trance"):
            remove(char, "trance")
        return "You open your eyes."
    if not available(char, "stillwater trance"):
        return "You have not learned stillwater trance."
    if combat.in_combat(char):
        return "You cannot trance during a fight."
    if controlled(char) or _i(char.db.hp) <= 0:
        return "You cannot trance right now."
    if char.ndb.holm_trance_prep or active(char, "trance"):
        return "You are already settling inward."
    if not _pay(char, ep=3):
        return None
    token = time.time()
    room = char.location
    char.ndb.holm_trance_prep = token

    def step(n):
        if getattr(char, "pk", None) is None or char.ndb.holm_trance_prep != token:
            return
        if char.location != room or combat.in_combat(char) or controlled(char) or _i(char.db.hp) <= 0:
            char.ndb.holm_trance_prep = None
            char.msg("Your trance is interrupted.")
            return
        if n == 1:
            char.msg("Your breathing slows.")
            from evennia.utils import delay
            delay(combat.ROUND_SECONDS, step, 2)
            return
        char.ndb.holm_trance_prep = None
        char.msg("You drift into a still trance.")
        apply(char, "trance", ("hpr", "spr", "epr"), 15,
              tick={"hp": 0.10, "sp": 0.08, "ep": 0.08}, ticks=5)
        _count("trance")

    from evennia.utils import delay
    delay(combat.ROUND_SECONDS, step, 1)
    return "You close your eyes to meditate."


def wake(char):
    if char is None or not hasattr(char, "ndb"):
        return
    if char.ndb.holm_trance_prep:
        char.ndb.holm_trance_prep = None
        char.msg("Your trance is interrupted.")
    if char.db.holm_support and "trance" in _state(char):
        remove(char, "trance")


def physical_bonus(char, target, dmg, crit=False):
    """Support buffs, darkness drawback and physical vulnerability."""
    dmg = dmg
    mult = 1.0
    notes = []
    if char.db.holm_support:
        st = active(char)
        if "song_ox" in st:
            mult *= 1.10
        if "song_lantern" in st:
            mult *= 1.05
    if char.ndb.holm_darkness:
        char.ndb.holm_darkness = 0
        mult *= 0.85
        notes.append("You squint through the darkness.")
    if target is not None and float(target.ndb.holm_physical_vuln or 0) > time.time():
        mult *= 1.15
    if mult != 1.0 and dmg > 0:
        dmg = max(1, int(round(dmg * mult)))
    if target is not None and dmg > 0:
        from world import ashen_martial
        dmg, pain = ashen_martial.numb_damage(char, target, dmg)
        if pain:
            notes.append(pain)
    return dmg, notes


# ---------------------------------------------------------------- potions
def _drinkable(item):
    db = item.db
    cid = str(db.consumable_id or "").lower()
    ctype = str(db.consumable_type or "").lower()
    try:
        from commands.v5_commands import ALL_CONSUMABLES
        if cid and cid in ALL_CONSUMABLES:
            return ctype not in ("food", "scroll")
    except Exception:
        pass
    if ctype in ("potion", "drink", "beverage", "flask", "elixir"):
        return True
    return bool(db.wayfarer_drink) or "potion" in (item.key or "").lower()


def _is_potion(item):
    db = item.db
    text = " ".join(str(x or "") for x in (item.key, db.consumable_type, db.consumable_id)).lower()
    return "potion" in text or "elixir" in text or "vial" in text


def potion_choice(char, raw):
    """Return (chosen item or None, handled ambiguity, remaining arguments)."""
    raw = " ".join((raw or "").split())
    if not raw:
        return None, False, ""
    pool = [o for o in char.contents if _drinkable(o)]
    low = raw.lower()
    numbered = re.match(r"^(?:#(\d+)|(\d+)\.potion(?:\s.*)?|potion\s+(\d+))$", low)
    if numbered:
        if low.startswith("#"):
            hits = [o for o in pool if str(o.id) == numbered.group(1)]
        else:
            idx = int(numbered.group(2) or numbered.group(3))
            potions = [o for o in pool if _is_potion(o)]
            hits = [potions[idx - 1]] if 1 <= idx <= len(potions) else []
        if not hits:
            char.msg("No such potion in your pack.")
            return None, True, ""
        return hits[0], False, ""

    words = low.split()
    article = words[0] in ("a", "an")
    if article:
        words = words[1:]
    elif words and words[0] == "the":
        words = words[1:]
    if not words:
        return None, False, ""
    q = " ".join(words)

    def matches(query):
        found = []
        for o in pool:
            names = [(o.key or "").lower()]
            try:
                names += [str(a).lower() for a in o.aliases.all()]
            except Exception:
                pass
            cid = str(o.db.consumable_id or "").lower().replace("_", " ")
            if cid:
                names.append(cid)
            if any(query == n or query in n for n in names):
                found.append(o)
            elif query in ("potion", "potions") and _is_potion(o):
                found.append(o)
        return found

    rest = ""
    found = matches(q)
    if not found and len(words) > 1:
        # Preserve quaff <elixir> <skill> syntax.
        for n in range(len(words) - 1, 0, -1):
            part = " ".join(words[:n])
            found = matches(part)
            if found:
                q, rest = part, " ".join(raw.split()[- (len(words) - n):])
                break
    if not found:
        return None, False, ""
    if article:
        potions = [o for o in found if _is_potion(o)]
        return (potions or found)[0], False, rest
    exact = [o for o in found if (o.key or "").lower() == q]
    if exact:
        found = exact
    if rest and not any(o.db.consumable_id for o in found):
        return None, False, ""

    # Identical stacks of the same potion need no question.
    distinct = {}
    for o in found:
        sig = ((o.key or "").lower(), str(o.db.consumable_id or ""))
        distinct.setdefault(sig, o)
    if len(distinct) > 1:
        potions = [o for o in pool if _is_potion(o)]
        lines = ["Which one do you drink?"]
        for o in distinct.values():
            if o in potions:
                lines.append("%d.potion: %s" % (potions.index(o) + 1, o.key))
            else:
                lines.append("#%d: %s" % (o.id, o.key))
        lines.append("Try: drink a %s" % q)
        char.msg("\n".join(lines))
        return None, True, ""
    chosen = found[0]
    # Only redirect potion related input; keep other drink behaviour as before.
    if not _is_potion(chosen):
        return None, False, ""
    return chosen, False, rest


def mana_potion(char, item):
    text = " ".join(str(x or "") for x in (item.key, item.db.consumable_id)).lower()
    effects = {}
    try:
        from commands.v5_commands import ALL_CONSUMABLES, _slugify
        effects = (ALL_CONSUMABLES.get(_slugify(str(item.db.consumable_id or ""))) or {}).get("effects") or {}
    except Exception:
        pass
    regen = any(k in effects for k in ("spr", "sp_regen", "mana_regen"))
    if regen or any(w in text for w in ("mana regen", "mana_regen", "sp regen", "sp_regen")):
        char.msg(stat_line("spr", True))


def register_into(guilds_mod):
    for key, (gs, need, desc) in ABILITIES.items():
        spec = {"kind": "skill", "origin": "main", "style": "passive" if key in ("kindled focus", "rune sight") else "buff", "desc": desc,
                "aliases": [], "max_pct": 100, "cost": 0}
        guilds_mod.ABILITIES.setdefault(key, spec)
        guilds_mod.ALL_ABILITIES.setdefault(key, spec)
        for order in (guilds_mod.ABILITY_ORDER, guilds_mod.ALL_ABILITY_ORDER):
            if key not in order:
                order.append(key)
        for g in gs:
            if key == "rune sight":
                continue
            guild = guilds_mod.GUILDS.get(g)
            if guild is not None and key not in guild.setdefault("skills", []):
                guild["skills"].append(key)
            try:
                from world import guild_kit_expansion as gke
                plan = gke.GUILD_LEVEL_PLANS.get(g)
                if plan is not None:
                    plan.setdefault(key, need)
            except Exception:
                pass
    register_adaptive()
    from world import caster_focus
    caster_focus.register_adaptive()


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
    director.register_signal("combat_support_usage", lambda: dict(_usage), description="Songs and support skills.")
    director.register_lever("combat_support_recovery", _lever,
                            reset_handler=lambda: _adaptive.update(value=1.0),
                            description="Recovery from songs and support healing.")


ADAPTIVE_FEATURES = {
    "combat_support": {
        "signal": lambda: dict(_usage),
        "lever": _lever,
        "description": "Songs, support healing and regeneration.",
    }
}


def mana_potion_text(char, key, cid):
    from types import SimpleNamespace
    item = SimpleNamespace(key=key, db=SimpleNamespace(consumable_id=cid))
    mana_potion(char, item)


def expire_existing_buff(buff):
    """One fade line per known stat when an existing Evennia buff expires."""
    try:
        owner = buff.owner
        if owner is None or getattr(owner.db, "is_monster", False):
            return
        stats = []
        for mod in list(getattr(buff, "mods", None) or []):
            stat = getattr(mod, "stat", None)
            if stat:
                stats.append(str(stat).lower())
        extra = getattr(buff, "fade_stats", None)
        if extra:
            stats.extend(extra)
        cache = getattr(buff, "cache", None) or {}
        if hasattr(cache, "get"):
            for key in ("stats", "buff_stats"):
                value = cache.get(key)
                if isinstance(value, (dict,)) or hasattr(value, "keys"):
                    stats.extend(str(k).lower() for k in value.keys())
                elif isinstance(value, (list, tuple)):
                    stats.extend(str(k).lower() for k in value)
        if buff.__class__.__name__ == "WayfarerSongBuff":
            from world import wayfarer
            spec = wayfarer.SONGS.get(cache.get("song", ""))
            if spec:
                stats.extend({
                    "blades": ("attack",),
                    "iron": ("armor",),
                    "clarity": ("spr",),
                    "vigor": ("hpr",),
                    "stats": ("str", "dex"),
                }.get(spec[2], ()))
        for line in stat_lines(stats, False):
            owner.msg(line)
    except Exception:
        pass


def install_buff_hooks():
    from evennia.contrib.rpg.buffs.buff import BuffHandler
    if getattr(BuffHandler.remove, "_holm_fade_hook", False):
        return
    original = BuffHandler.remove

    def remove(self, key, stacks=0, loud=True, dispel=False, expire=False, context=None):
        buff = None
        if expire and loud:
            try:
                entry = self.buffcache.get(key)
                if entry:
                    buff = entry["ref"](self, key, entry)
            except Exception:
                buff = None
        before = dict(self.buffcache)
        result = original(self, key, stacks=stacks, loud=loud, dispel=dispel, expire=expire, context=context)
        if buff is not None and key in before:
            # Only announce when this expiry actually removed the buff.
            if key not in self.buffcache:
                expire_existing_buff(buff)
        return result

    remove._holm_fade_hook = True
    BuffHandler.remove = remove
