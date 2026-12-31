"""
Canonical Islands of Myth boxed `score` sheet for HOLM.

Matches the 78-column IOM score card Sebastian pasted (see
reference/iom_score_reference.txt), with two HOLM changes:
  * Size and Weight are metric (cm or m, and kg).
  * A Reputation row sits under Charisma.

Every line is exactly 78 visible characters after ANSI is stripped.

No em dashes or en dashes.
"""

import time

WIDTH = 78
INNER = WIDTH - 2
ROOMS_PER_TASK_REWARD = 2000

TIER_LABELS = {1: "alpha", 2: "bravo", 3: "gamma", 4: "omicron"}
TIER_DISPLAY_ORDER = ("alpha", "gamma", "bravo", "omicron")
# Freestanding crafting guilds sit in the bravo tier on the IOM score card.
BRAVO_FREESTANDING = ("enchanter", "master enchanter", "blacksmith")

_WORLD_ROOM_CACHE = {"at": 0.0, "count": 0}
_WORLD_ROOM_TTL = 60.0


# ------------------------------------------------------------------ helpers
def _int(value, default=0):
    try:
        if value is None:
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def _comma(n):
    return "{:,}".format(_int(n))


def _is_room(obj):
    if obj is None:
        return False
    try:
        return obj.is_typeclass("typeclasses.rooms.Room", exact=False)
    except Exception:
        return False


def _plain_len(text):
    from world.formatting import visible_len

    return visible_len(text)


# ------------------------------------------------------------------ exploration
def _explored_ids(char):
    ids = set()
    for attr in ("rooms_explored", "visited_rooms"):
        data = getattr(char.db, attr, None)
        if not data:
            continue
        try:
            for x in data:
                try:
                    ids.add(int(x))
                except (TypeError, ValueError):
                    pass
        except TypeError:
            pass
    return ids


def record_room_explored(char, room=None):
    """Remember the room the character is standing in (unique room ids)."""
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        return False
    room = room or getattr(char, "location", None)
    if not _is_room(room):
        return False
    if getattr(room.db, "hidden_shop", None):
        return False
    ids = _explored_ids(char)
    new = room.id not in ids
    if new:
        ids.add(room.id)
    stored = getattr(char.db, "rooms_explored", None)
    if new or stored is None or len(stored) != len(ids):
        char.db.rooms_explored = sorted(ids)
    return new


def world_room_count():
    """Total number of rooms in the world (cached for a minute)."""
    now = time.time()
    if _WORLD_ROOM_CACHE["count"] and now - _WORLD_ROOM_CACHE["at"] < _WORLD_ROOM_TTL:
        return _WORLD_ROOM_CACHE["count"]
    count = 0
    try:
        from evennia.objects.models import ObjectDB

        paths = list(
            ObjectDB.objects.filter(db_location__isnull=True)
            .values_list("db_typeclass_path", flat=True)
        )
        count = sum(1 for p in paths if p and ".rooms." in p and p.rsplit(".", 1)[-1] in ("Room",))
        if not count:
            count = sum(1 for p in paths if p and p.endswith(".Room"))
    except Exception:
        count = 0
    _WORLD_ROOM_CACHE["at"] = now
    _WORLD_ROOM_CACHE["count"] = count
    return count


def exploration_stats(char):
    """Return (rooms_explored, world_pct, reward_progress_pct, best_pct)."""
    record_room_explored(char)
    ids = _explored_ids(char)
    n = len(ids)
    total = max(world_room_count(), n, 1)
    pct = min(100.0, 100.0 * n / float(total))
    best = float(getattr(char.db, "max_rooms_explored_pct", 0.0) or 0.0)
    if pct > best:
        best = pct
        char.db.max_rooms_explored_pct = round(best, 4)
    if n <= 0:
        reward = 0.0
    elif n % ROOMS_PER_TASK_REWARD == 0:
        reward = 100.0
    else:
        reward = 100.0 * (n % ROOMS_PER_TASK_REWARD) / float(ROOMS_PER_TASK_REWARD)
    return n, pct, reward, best


# ------------------------------------------------------------------ field readers
def race_label(char):
    try:
        from world import races

        if races.is_unchosen(char):
            return "Unchosen"
        name = str(races.current_race(char))
        try:
            spec = races.find_race(name)
            if spec and spec.get("name"):
                return str(spec["name"])
        except Exception:
            pass
        return name[:1].upper() + name[1:]
    except Exception:
        return str(getattr(char.db, "race", None) or "Unchosen")


def affiliation(char):
    for attr in ("clan", "clan_name", "order"):
        val = getattr(char.db, attr, None)
        if val:
            return str(val)
    return "Unaffiliated"


def _stats(char):
    try:
        from world import stat_engine

        stats = dict(stat_engine.stats_of(char))
    except Exception:
        stats = dict(getattr(char.db, "stats", None) or {})
    raw = getattr(char.db, "stats", None) or {}
    sta = getattr(char.db, "stamina", None)
    if sta is None:
        try:
            sta = raw.get("STA")
        except Exception:
            sta = None
    if sta is None:
        # Stamina is not rolled separately yet: mirror Constitution until it is.
        sta = stats.get("CON", 10)
    stats["STA"] = _int(sta, 10)
    try:
        from world import stat_engine

        stats["CON"] = stat_engine.stat(char, "CON")
    except Exception:
        pass
    return stats


def guild_memberships(char):
    """List of (guild_name, guild_level) the character belongs to."""
    out = []
    cls = str(getattr(char.db, "char_class", None) or "Adventurer")
    if cls and cls != "Adventurer":
        out.append((cls, max(1, _int(getattr(char.db, "guild_level", None), 1))))
    fg = getattr(char.db, "freestanding_guild", None)
    if fg and fg not in [g for g, _ in out]:
        levels = getattr(char.db, "freestanding_levels", None) or {}
        lvl = 1
        try:
            lvl = max(1, _int(levels.get(fg, 1), 1))
        except Exception:
            lvl = 1
        out.append((str(fg), lvl))
    subs = getattr(char.db, "sub_guilds", None) or []
    sub_levels = getattr(char.db, "sub_guild_levels", None) or {}
    for s in subs:
        if s in [g for g, _ in out]:
            continue
        lvl = 1
        try:
            lvl = max(1, _int(sub_levels.get(s, 1), 1))
        except Exception:
            lvl = 1
        out.append((str(s), lvl))
    extra = getattr(char.db, "guild_memberships", None) or {}
    try:
        items = extra.items()
    except AttributeError:
        items = []
    for g, lvl in items:
        if g not in [x for x, _ in out]:
            out.append((str(g), max(1, _int(lvl, 1))))
    return out


def _tier_for(guild_name):
    low = str(guild_name).strip().lower()
    try:
        from world import wildchild_guild_tree as W

        squash = lambda t: str(t).lower().replace(" ", "").replace("'", "")
        for key, spec in W.WILDCHILD_GUILDS.items():
            names = {squash(key.replace("_", " ")), squash(spec.get("name", "")),
                     squash(spec.get("holm_name", ""))}
            if squash(low) in names:
                if spec.get("freestanding"):
                    if low in BRAVO_FREESTANDING or str(spec.get("name", "")).lower() in BRAVO_FREESTANDING:
                        return "bravo"
                    return "gamma"
                return TIER_LABELS.get(_int(spec.get("tier"), 1), "alpha")
    except Exception:
        pass
    try:
        from world import guilds

        if guilds.is_freestanding(guild_name):
            return "bravo" if low in BRAVO_FREESTANDING else "gamma"
    except Exception:
        pass
    return "alpha"


def guild_tier_lines(char):
    groups = {t: [] for t in TIER_DISPLAY_ORDER}
    for name, lvl in guild_memberships(char):
        groups[_tier_for(name)].append("%s (%d)" % (str(name).lower(), lvl))
    return groups


def gold_on_hand(char):
    gold = _int(getattr(char.db, "gold", None), 0)
    silver = _int(getattr(char.db, "silver", None), 0)
    bronze = _int(getattr(char.db, "bronze", None), 0)
    return gold + silver // 100 + bronze // 10000


def gold_in_bank(char):
    for attr in ("bank_gold", "gold_in_bank", "bank_balance"):
        val = getattr(char.db, attr, None)
        if val is not None:
            return _int(val, 0)
    return 0


def guild_level_cost(char, total_guild_levels):
    try:
        from world.canonical_levels import xp_to_next_guild

        return _int(xp_to_next_guild(max(0, int(total_guild_levels or 0))), 0)
    except Exception:
        return 9


def hunger_label(char):
    try:
        from world import combat

        full = combat.fullness_text(char)
    except Exception:
        full = None
    pct = getattr(char.db, "hunger_pct", None)
    if pct is not None:
        try:
            from world.core_scales_and_artifacts import get_hunger_tier

            return get_hunger_tier(float(pct))["tier"]
        except Exception:
            pass
    if not full:
        return "Full"
    low = str(full).lower()
    for word in ("stuffed", "full", "content", "peckish", "hungry", "craving", "starved"):
        if word in low:
            return word.capitalize()
    return str(full)


def growth_label(char):
    try:
        from world import stat_engine

        lbl = stat_engine.maturity_label(char)
    except Exception:
        return "Full"
    return "Full" if lbl == "Adult" else "Growing"


def alignment_label(char):
    raw = getattr(char.db, "alignment", None)
    try:
        from world.core_scales_and_artifacts import get_alignment_label

        if isinstance(raw, str) and raw.strip():
            return raw.strip()
        if raw is not None:
            return get_alignment_label(float(raw))
        from world import ecosystem

        return get_alignment_label(ecosystem.soul_score(char) * 10)
    except Exception:
        return "Neutral"


def reputation_label(char):
    raw = getattr(char.db, "reputation", None)
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    civic = _int(getattr(char.db, "civic_reputation", None), 0)
    if raw is not None:
        civic += _int(raw, 0)
    try:
        from world import ecosystem

        base = ecosystem.soul_text(char)
    except Exception:
        base = "Balanced"
    if civic:
        return "%s %+d" % (base, civic)
    return base


def ac_label(char):
    try:
        from world import combat

        pts = _int(combat.armor_reduction(char), 0)
    except Exception:
        pts = 0
    if pts <= 0:
        return "None"
    if pts == 1:
        return "VLow"
    try:
        from world.core_scales_and_artifacts import get_armor_class_label

        label = get_armor_class_label(pts * 5)
        return "Average" if label in ("None", "Low") else label
    except Exception:
        return "Low"


def size_label(char):
    try:
        from world import stat_engine

        cm = _int(stat_engine.body_height_cm(char), 0)
    except Exception:
        cm = 0
    if cm >= 200:
        return "%.2f m" % (cm / 100.0)
    return "%d cm" % cm


def weight_label(char):
    try:
        from world import stat_engine

        kg = float(stat_engine.body_weight_kg(char))
    except Exception:
        kg = 0.0
    if kg >= 100:
        return "%d kg" % int(round(kg))
    return "%d kg" % int(round(kg))


def stealth_label(char):
    """Stealth percent from db.stealth when a stealth skill sets it, else 0%."""
    val = getattr(char.db, "stealth", None)
    return "%d%%" % max(0, min(100, _int(val, 0)))


def _yesno(flag):
    return "Yes" if flag else "No"


def hiding_label(char):
    return _yesno(getattr(char.db, "hiding", None) or getattr(char.db, "hidden", None)
                  or getattr(char.ndb, "hiding", None))


def poisoned_label(char):
    if getattr(char.db, "poisoned", None) or getattr(char.db, "poison", None):
        return "Yes"
    try:
        handler = getattr(char, "buffs", None)
        if handler is not None:
            for b in handler.all:
                key = str(getattr(b, "db_key", "") or getattr(b, "key", "") or "").lower()
                if "poison" in key:
                    return "Yes"
    except Exception:
        pass
    return "No"


def task_points(char):
    tp = _int(getattr(char.db, "task_points", None), 0)
    state = getattr(char.db, "guild_mastery_state", None)
    try:
        tp += _int(state["exploration"].get("task_points", 0), 0)
    except Exception:
        pass
    return tp


def mail_counts(char):
    try:
        from evennia.comms.models import Msg

        qs = Msg.objects.get_by_tag(category="mail").filter(db_receivers_objects=char)
        total = qs.count()
        new = qs.filter(db_tags__db_key="new", db_tags__db_category="mail").distinct().count()
        return new, total
    except Exception:
        return 0, 0


def wimpy_label(char):
    try:
        from world import hell_overhaul

        return "%d%%" % _int(hell_overhaul.get_wimpy(char), 0)
    except Exception:
        return "%d%%" % _int(getattr(char.db, "wimpy", None), 0)


def endurance(char):
    try:
        from world.corpse_ecosystem import ensure_ep

        ensure_ep(char)
    except Exception:
        pass
    mx = getattr(char.db, "max_ep", None)
    ep = getattr(char.db, "ep", None)
    if mx is None:
        mx = 0
    if ep is None:
        ep = mx
    return _int(ep, 0), _int(mx, 0)


# ------------------------------------------------------------------ layout
def _fit(text, width):
    text = str(text)
    if len(text) > width:
        text = text[:width]
    return text


def _line(inner):
    inner = _fit(inner, INNER)
    return "|" + inner + " " * (INNER - len(inner)) + "|"


def _top_row(left_label, left_value, right_label="", right_value="",
             left_align=False, right_align=False, right_start=59):
    """Top block row. Values are right aligned (left ends col 33, right ends col 71)
    unless left_align/right_align place them just after the colon, as IOM does for
    Level and Open Guild Levels."""
    inner = [" "] * INNER

    def put(col, text):
        # col is absolute column in the 78-char line
        for i, ch in enumerate(text):
            if 1 <= col + i <= INNER:
                inner[col + i - 1] = ch
    if left_label is not None:
        put(2, "%-15s:" % left_label)
        lv = str(left_value)
        put(20 if left_align else 34 - len(lv), lv)
    if right_label:
        put(39, "%-18s:" % right_label)
        rv = str(right_value)
        if right_align:
            put(right_start, rv)
        else:
            put(72 - len(rv), rv)
    return "|" + "".join(inner) + "|"


def _mid_row(c1, c2, c3):
    def cell(label, value, width, label_w):
        if label is None:
            return " " * width
        val = str(value)
        body = " %-*s: %s" % (label_w, label, val)
        return (body + " " * width)[:width]
    left = cell(c1[0], c1[1], 21, 13)
    # numeric stats are right aligned in a 5 wide field
    if c1[0] is not None and c1[2] == "num":
        left = (" %-13s: %4s  " % (c1[0], c1[1]))[:21]
    mid = cell(c2[0], c2[1], 32, 15)
    if c2[0] is not None and c2[2] == "pool":
        cur, mx = c2[1]
        mid = (" %-15s: %5s (%5s) " % (c2[0], cur, mx))[:32]
    right = cell(c3[0], c3[1], 21, 9)
    return "|" + left + "|" + mid + "|" + right + "|"


def _wrap_items(items, width):
    lines = []
    cur = ""
    for it in items:
        piece = it + ","
        cand = piece if not cur else cur + " " + piece
        if len(cand) <= width:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = piece
    if cur:
        lines.append(cur)
    if lines:
        lines[-1] = lines[-1].rstrip(",")
    return lines


def _guild_block(char, mail_new, mail_total, kills):
    groups = guild_tier_lines(char)
    left_rows = []  # (text, )
    any_guild = any(groups[t] for t in TIER_DISPLAY_ORDER)
    if not any_guild:
        left_rows.append(" (None yet)")
    for tier in TIER_DISPLAY_ORDER:
        items = groups[tier]
        if not items:
            continue
        prefix = " %-7s : " % tier
        cont = " " * len(prefix)
        first = True
        # width depends on whether the row shares space with the mail box
        pending = items
        while pending:
            row_index = len(left_rows)
            avail = 44 if row_index < 3 else INNER
            width = avail - len(prefix)
            chunk = []
            cur = ""
            while pending:
                piece = pending[0] + ","
                cand = piece if not cur else cur + " " + piece
                if len(cand) <= width or not cur:
                    cur = cand
                    chunk.append(pending.pop(0))
                else:
                    break
            if not pending:
                cur = cur.rstrip(",")
            text = (prefix if first else cont) + cur
            left_rows.append(text)
            first = False
    while len(left_rows) < 3:
        left_rows.append("")
    out = []
    for i, text in enumerate(left_rows):
        if i == 0:
            right = "| %-14s: %-14s" % ("Mail", "%d/%d" % (mail_new, mail_total))
            out.append("|" + _fit(text, 44).ljust(44) + right + "|")
        elif i == 1:
            right = "| %-14s: %-14s" % ("Kills", _comma(kills))
            out.append("|" + _fit(text, 44).ljust(44) + right + "|")
        elif i == 2:
            right = "`" + "-" * 31
            out.append("|" + _fit(text, 44).ljust(44) + right + "|")
        else:
            out.append(_line(text))
    return out


def _escape_pipes(lines):
    """Evennia treats a lone | as a color marker, so literal box pipes become ||."""
    return [ln.replace("|", "||") for ln in lines]


def _colorize(lines, char):
    try:
        from commands.preferences import color_enabled

        on = color_enabled(char)
    except Exception:
        on = True
    if not on:
        return _escape_pipes(lines)
    out = []
    for idx, line in enumerate(lines):
        if set(line) <= set(",.'`-|"):
            out.append("|c" + line.replace("|", "||") + "|n")
            continue
        parts = line.split("|")
        # parts[0] is '' because the line starts with a pipe
        body = "|c|||n".join(
            ("|w" + p + "|n") if idx == 1 and p.strip() else p for p in parts
        )
        out.append(body)
    return out


def render_score(char):
    from world import combat, spells, prestige

    combat.ensure_player_stats(char)
    try:
        spells.ensure_sp(char)
    except Exception:
        pass
    try:
        prestige.ensure(char)
    except Exception:
        pass

    level = _int(char.db.level, 1)
    xp = _int(char.db.xp, 0)
    next_cost = _int(combat.xp_to_next(level), 0)
    members = guild_memberships(char)
    total_gl = sum(l for _, l in members)
    open_gl = max(0, level - total_gl)
    gl_cost = guild_level_cost(char, total_gl)
    rooms, pct, reward, best = exploration_stats(char)

    lines = []
    lines.append("," + "-" * INNER + ".")
    lines.append(_line(" %s the %s   (%s)" % (char.key, race_label(char), affiliation(char))))
    lines.append(_top_row("Level", _comma(level), "Open Guild Levels", _comma(open_gl),
                         left_align=True, right_align=True, right_start=61))
    lines.append(_line(""))
    lines.append(_top_row("Experience", _comma(xp), "Explored", "%.2f%% (%.2f%%)" % (pct, reward),
                         right_align=True, right_start=59))
    lines.append(_top_row("Next level", _comma(next_cost), "Rooms Explored", _comma(rooms)))
    lines.append(_top_row("Guild Level", _comma(gl_cost), "Gold on hand", _comma(gold_on_hand(char))))
    lines.append(_top_row("To Next Level", _comma(max(0, next_cost - xp)), "Gold in bank", _comma(gold_in_bank(char))))
    lines.append(_top_row("To Guild Level", _comma(max(0, gl_cost - xp))))
    lines.append("|" + "-" * INNER + "|")

    st = _stats(char)
    hp = (_int(char.db.hp, 0), _int(char.db.max_hp, 0))
    sp = (_int(getattr(char.db, "sp", 0), 0), _int(getattr(char.db, "max_sp", 0), 0))
    ep = endurance(char)
    rows = [
        (("Strength", _int(st.get("STR"), 10), "num"), ("Hit Points", hp, "pool"), ("AC", ac_label(char), "txt")),
        (("Dexterity", _int(st.get("DEX"), 10), "num"), ("Spell Points", sp, "pool"), ("Size", size_label(char), "txt")),
        (("Constitution", _int(st.get("CON"), 10), "num"), ("Endurance Pts.", ep, "pool"), ("Weight", weight_label(char), "txt")),
        (("Stamina", _int(st.get("STA"), 10), "num"), ("Hunger", hunger_label(char), "txt"), ("Stealth", stealth_label(char), "txt")),
        (("Intelligence", _int(st.get("INT"), 10), "num"), ("Wimpy", wimpy_label(char), "txt"), ("Hiding", hiding_label(char), "txt")),
        (("Wisdom", _int(st.get("WIS"), 10), "num"), ("Growth", growth_label(char), "txt"), ("Poisoned", poisoned_label(char), "txt")),
        (("Charisma", _int(st.get("CHA"), 10), "num"), ("Alignment", alignment_label(char), "txt"), ("TaskPts.", _comma(task_points(char)), "txt")),
        (("Reputation", reputation_label(char), "txt"), (None, "", "txt"), (None, "", "txt")),
    ]
    for r in rows[:-1]:
        lines.append(_mid_row(*r))
    # Reputation spans the first two columns so long tier names fit.
    rep = " %-13s: %s" % ("Reputation", reputation_label(char))
    lines.append("|" + _fit(rep, 54).ljust(54) + "|" + " " * 21 + "|")
    lines.append("|" + "-" * INNER + "|")

    new, total = mail_counts(char)
    lines.extend(_guild_block(char, new, total, _int(char.db.kills, 0)))
    try:
        from world import onboarding

        scar_lines = onboarding.score_scar_lines(char)
        if scar_lines:
            lines.append("|" + "-" * INNER + "|")
            for sl in scar_lines:
                lines.append(_line(sl[:INNER]))
    except Exception:
        pass
    lines.append("`" + "-" * INNER + "'")
    return "\n".join(_colorize(lines, char))
