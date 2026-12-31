"""
Plaques of HOLM: global rankings in the Plaque Rooms and guild rankings on the
huge white marble plaque in every Guild Hall, plus the live [plaque]: broadcasts.

  west of Adventurer Guild Entrance -> Plaque Rooms
  plaques / read plaque             -> global top players (in the Plaque Rooms)
  look plaque / read plaque         -> guild top players (in a Guild Hall)

Broadcast lines, sent to every connected player when a rank changes:
  [plaque]: Beginning plaque update.
  [plaque]: <Name> has moved from position #X to position #Y.
  [plaque]: Updating guild plaques.

Rank changes are checked after a level-up or guild advance (on-advance hook)
and by a slow in-game plaque script (periodic hook).

No em dashes or en dashes.
"""

from evennia.server.models import ServerConfig

PLAQUE_TAG_CATEGORY = "holm_plaque"
GLOBAL_CONFIG = "holm_plaque_global_ranks"
GUILD_CONFIG = "holm_plaque_guild_ranks"
TOP_N = 20
SCRIPT_KEY = "holm_plaque_update"
SCRIPT_INTERVAL = 900  # seconds

BOT_PREFIXES = ("playbot", "mapbot", "testbot", "bot_")


# ------------------------------------------------------------------ players
def _account_character_ids():
    ids = set()
    try:
        from evennia.accounts.models import AccountDB
        for acct in AccountDB.objects.all():
            try:
                for c in acct.characters.all():
                    ids.add(c.id)
            except Exception:
                pass
    except Exception:
        pass
    return ids


def _is_player(obj, account_ids=None):
    path = getattr(obj, "db_typeclass_path", "") or ""
    if "characters.Character" not in path and not path.endswith("characters.Character"):
        if "characters" not in path:
            return False
    key = (obj.key or "").lower()
    if key.startswith(BOT_PREFIXES):
        return False
    if getattr(obj.db, "is_bot", False):
        return False
    if obj.db.level is None:
        return False
    try:
        if obj.account is None and not key.startswith("wanderer") and not obj.db_account_id:
            if account_ids is None:
                account_ids = _account_character_ids()
            if obj.id not in account_ids:
                return False
    except Exception:
        pass
    return True


def all_players():
    from evennia.objects.models import ObjectDB
    out = []
    account_ids = _account_character_ids()
    for obj in ObjectDB.objects.filter(db_typeclass_path__icontains="characters"):
        try:
            if _is_player(obj, account_ids):
                out.append(obj)
        except Exception:
            continue
    return out


def _lifetime_xp(char):
    try:
        from world import prestige as P
        return int(P.total_xp(char))
    except Exception:
        return int(char.db.xp or 0)


def global_ranking(players=None):
    """[(name, level, guild, guild_level, xp)] best first."""
    players = all_players() if players is None else players
    rows = []
    for c in players:
        from world.guilds import guild_display_name

        guild = guild_display_name(c.db.char_class or "Adventurer")
        rows.append((c.key, int(c.db.level or 1), guild, int(c.db.guild_level or 0), _lifetime_xp(c)))
    rows.sort(key=lambda r: (-r[1], -r[4], r[0].lower()))
    return rows


def guild_ranking(guild, players=None):
    players = all_players() if players is None else players
    rows = []
    from world.guilds import guild_display_name

    guild = guild_display_name(guild)
    for c in players:
        member = guild_display_name(c.db.char_class or "") == guild
        if not member:
            try:
                member = (c.db.freestanding_guild or "") == guild
            except Exception:
                member = False
        if not member:
            subs = c.db.sub_guilds
            if subs and guild in list(subs):
                member = True
        if member:
            rows.append((c.key, int(c.db.guild_level or 1), int(c.db.level or 1), _lifetime_xp(c)))
    rows.sort(key=lambda r: (-r[1], -r[2], -r[3], r[0].lower()))
    return rows


# ------------------------------------------------------------------ text
def _table(title, header, rows):
    width = 64
    lines = [title, "", header, "=" * width]
    if not rows:
        lines.append("  No names are carved here yet.")
    for i, row in enumerate(rows[:TOP_N], 1):
        lines.append("%4d  %s" % (i, row))
    return "\n".join(lines)


def global_plaque_text():
    rows = []
    for name, level, guild, gl, xp in global_ranking():
        rows.append("%-18s Level %4d  %-22s %12s XP" % (name[:18], level, guild[:22], "{:,}".format(xp)))
    return _table(
        "The great white marble plaques of HOLM. The finest adventurers of the realm:",
        "Pos  Name               Level       Guild                             Experience",
        rows,
    )


def guild_plaque_text(guild):
    from world.guilds import guild_display_name

    guild = guild_display_name(guild)
    shown = {"Shapeshifter": "Druid", "Grovekeeper": "Thornblade"}.get(guild, guild)
    rows = []
    for name, gl, level, xp in guild_ranking(guild):
        rows.append("%-18s Guild Level %3d  Level %4d  %12s XP" % (name[:18], gl, level, "{:,}".format(xp)))
    return _table(
        "A huge white marble plaque. The highest ranked members of %s:" % shown,
        "Pos  Name               Guild Level      Level          Experience",
        rows,
    )


# ------------------------------------------------------------------ placement
def plaque_rooms():
    from evennia.objects.models import ObjectDB
    return ObjectDB.objects.filter(db_key__iexact="Plaque Rooms").first()


def _make_plaque(location, key, aliases, tag):
    from evennia.utils.create import create_object
    from evennia.objects.models import ObjectDB
    found = None
    for cand in ObjectDB.objects.filter(db_tags__db_category=PLAQUE_TAG_CATEGORY).order_by("id"):
        if cand.db.holm_plaque == tag:
            if found is None:
                found = cand
            elif cand.db_location_id == location.id:
                cand.delete()  # remove duplicates from earlier lookups
    if found is None:
        found = create_object("typeclasses.items.GameItem", key=key, location=location)
        found.tags.add(tag, category=PLAQUE_TAG_CATEGORY)
    found.key = key
    found.location = location
    for al in aliases:
        found.aliases.add(al)
    found.locks.add("get:false()")
    found.db.holm_plaque = tag
    return found


def ensure_plaques():
    """Place the global plaque and one guild plaque in every Guild Hall."""
    from evennia.objects.models import ObjectDB
    placed = 0
    room = plaque_rooms()
    if room:
        p = _make_plaque(room, "a huge white marble plaque",
                         ["plaque", "plaques", "marble plaque", "white marble plaque", "huge white marble plaque",
                          "guild plaque"],
                         "global")
        p.db.desc = global_plaque_text()
        placed += 1
    for hall in ObjectDB.objects.filter(db_tags__db_category="guild_hall"):
        from world.guilds import guild_display_name

        guild = guild_display_name(hall.db.guild_hall_for)
        if not guild or guild == "portal_room":
            continue
        p = _make_plaque(hall, "a huge white marble plaque",
                         ["plaque", "marble plaque", "white marble plaque", "huge white marble plaque",
                          "guild plaque"],
                         "guild:%s" % guild)
        p.db.plaque_guild = guild
        p.db.desc = guild_plaque_text(guild)
        placed += 1
    return placed


def refresh_plaque_text():
    from evennia.objects.models import ObjectDB
    for p in ObjectDB.objects.filter(db_tags__db_category=PLAQUE_TAG_CATEGORY):
        guild = p.db.plaque_guild
        p.db.desc = guild_plaque_text(guild) if guild else global_plaque_text()


def plaque_here(caller, query=""):
    loc = caller.location
    if not loc:
        return None
    q = (query or "").strip().lower()
    for obj in loc.contents:
        if obj.destination is not None:
            continue
        if not obj.db.holm_plaque:
            continue
        names = [obj.key.lower()] + [a.lower() for a in obj.aliases.all()]
        if not q or any(q == n or q in n or n.endswith(q) for n in names):
            return obj
    return None


def read_plaque(caller, query=""):
    """Text of the plaque here, refreshed live. None if there is no plaque."""
    p = plaque_here(caller, query)
    if p is None:
        return None
    guild = p.db.plaque_guild
    text = guild_plaque_text(guild) if guild else global_plaque_text()
    p.db.desc = text
    return text


# ------------------------------------------------------------------ broadcasts
def _positions(rows):
    return {row[0]: i for i, row in enumerate(rows, 1)}


def _load(key):
    val = ServerConfig.objects.conf(key)
    return dict(val) if val else None


def _save(key, value):
    ServerConfig.objects.conf(key, value=value)


def broadcast(lines):
    if not lines:
        return 0
    from evennia.objects.models import ObjectDB
    text = "\n".join(lines)
    sent = 0
    for c in ObjectDB.objects.filter(db_typeclass_path__icontains="characters"):
        try:
            if c.has_account and c.sessions.count():
                c.msg(text)
                sent += 1
        except Exception:
            continue
    return sent


def _guild_positions(players):
    from world import guilds as G
    out = {}
    for guild in G.GUILD_ORDER:
        if guild == "Adventurer":
            continue
        pos = _positions(guild_ranking(guild, players))
        if pos:
            out[guild] = pos
    return out


def check_rank_changes(announce=True, players=None):
    """Compare current rankings with the stored snapshot and broadcast moves.

    Returns the list of broadcast lines (empty when nothing changed).
    """
    players = all_players() if players is None else players
    new_global = _positions(global_ranking(players))
    new_guilds = _guild_positions(players)
    old_global = _load(GLOBAL_CONFIG)
    old_guilds = _load(GUILD_CONFIG)
    lines = []
    if old_global is not None:
        moves = []
        for name, pos in sorted(new_global.items(), key=lambda kv: kv[1]):
            before = old_global.get(name)
            if before is not None and pos < int(before):
                moves.append("[plaque]: %s has moved from position #%d to position #%d." % (name, int(before), pos))
        guild_moves = []
        if old_guilds is not None:
            for guild, posmap in new_guilds.items():
                before_map = old_guilds.get(guild) or {}
                for name, pos in sorted(posmap.items(), key=lambda kv: kv[1]):
                    before = before_map.get(name)
                    if before is not None and pos < int(before):
                        guild_moves.append("[plaque]: %s has moved from position #%d to position #%d on the %s plaque." % (
                            name, int(before), pos, guild))
        if moves or guild_moves:
            lines.append("[plaque]: Beginning plaque update.")
            lines.extend(moves)
            if guild_moves:
                lines.append("[plaque]: Updating guild plaques.")
                lines.extend(guild_moves)
    _save(GLOBAL_CONFIG, new_global)
    _save(GUILD_CONFIG, new_guilds)
    refresh_plaque_text()
    if announce and lines:
        broadcast(lines)
    return lines


def on_advance(char=None):
    """Hook called after a level-up or guild advance. Never raises."""
    try:
        return check_rank_changes(announce=True)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
        return []


def ensure_plaque_script():
    from evennia.scripts.models import ScriptDB
    from evennia.utils.create import create_script
    if ScriptDB.objects.filter(db_key=SCRIPT_KEY).exists():
        return False
    create_script("world.plaques.PlaqueUpdateScript", key=SCRIPT_KEY, interval=SCRIPT_INTERVAL,
                  persistent=True, repeats=0)
    return True


from evennia.scripts.scripts import DefaultScript  # noqa: E402


class PlaqueUpdateScript(DefaultScript):
    """Periodic plaque refresh (every 15 minutes of server time)."""

    def at_script_creation(self):
        self.key = SCRIPT_KEY
        self.interval = SCRIPT_INTERVAL
        self.persistent = True

    def at_repeat(self):
        try:
            ensure_plaques()
            check_rank_changes(announce=True)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
