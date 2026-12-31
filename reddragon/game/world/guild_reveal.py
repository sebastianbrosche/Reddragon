"""
Six base guilds reveal for HOLM (Sebastian, 31 Dec 2026).

New players see exactly six base guilds plus a teaser line:
  Ironbound, Ashen Fist, Arcane Evoker, Dawnweaver, Nightblade, Shapeshifter.
Every other guild branches off one of those six and is revealed as the player
progresses (guild level in the parent branch, character level, second tree).
Secret guilds never appear in any list until the player discovers them
(investigate a marked place, carry a marked item, or meet a marked NPC).

Existing characters keep any guild they already have: a guild you belong to
is always visible to you.

Storage uses plain Evennia Attributes:
  char.db.guild_discoveries     list of discovered secret guild keys
  char.db.guild_reveal_seen     list of branch guilds already announced
  char.db.guild_reveal_started  True once the first guilds list was shown
  room.db.guild_discovery       secret guild key found by investigating here
  obj.db.guild_discovery        secret guild key carried by an item or NPC

No em dashes or en dashes.
"""

TEASER = "Others exist. They are not taking walk-ins."

from world.guild_lineup import (  # noqa: E402
    BASE_GUILDS, BASE_STYLE, BRANCH_ROOTS as _LINEUP_BRANCH_ROOTS,
    LOCKED_GUILDS, RANGER_CLOSED, SUPPORT_BASE_NAME, display,
)


# Main guild (world.guilds display name) -> tree key in guild_trees_200.
MAIN_TREE = {
    "Ironbound": "warrior",
    "Ashen Fist": "martial_artist",
    "Sylvan Warden": "woodsman",
    "Stormbinder": "elemental",
    "Grovekeeper": "druid",
    "Shapeshifter": "shapeshifter",
    "Arcane Evoker": "evoker",
    "Cosmologist": "cosmologist",
    "Aegisweaver": "abjurer",
    "Paladin": "paladin",
    "Dawnweaver": "weaver",
    "Ossuary": "necromancer",
    "Inquisitor of Dusk": "unraveller",
    "Coven of Mind": "psychics",
    "Gilded Troupe": "acrobat",
    "Nightblade": "lurker",
}
TREE_MAIN = {v: k for k, v in MAIN_TREE.items()}

# Branch roots: which base guild a non-base main guild hangs from, and the
# parent guild level (in that branch) plus character level needed to see it.
# (parent display name, parent guild level, character level)
BRANCH_ROOTS = dict(_LINEUP_BRANCH_ROOTS)

# Freestanding side guilds: revealed once you belong to any guild and reach
# the character level.
SIDE_GUILDS = {
    "Travelers' Guild": 3,
    "Cartographers' Guild": 5,
    "Navigators' Guild": 8,
}

# Secret guilds: key -> spec. Keys for tree guilds are guild_trees_200 keys.
SECRET_GUILDS = {
    "mist_mage": {
        "name": "Mist Mage",
        "base": "Arcane Evoker",
        "hint": "Investigate the fog valleys of the Mists.",
    },
    "dragon_lord": {
        "name": "Dragon Lord",
        "base": "Shapeshifter",
        "hint": "Investigate the Dragon Lord Guild Hall in the Hyboria caverns.",
    },
    "sorcerer": {
        "name": "Sorcerer",
        "base": "Arcane Evoker",
        "hint": "Investigate a place where storm and arcana meet.",
    },
    "Order of the Trap Assassin": {
        "name": "Order of the Trap Assassin",
        "base": "Ashen Fist",
        "hint": "Investigate a room where the floor is the weapon.",
    },
    "secret_polytheist": {
        "name": "Secret Polytheist",
        "base": "Ironbound",
        "hint": "Investigate a shrine that honours more than one god.",
    },
    "bloodmancer": {
        "name": "Bloodmancer",
        "base": "Heathen",
        "hint": "Investigate the Crimson Altar.",
    },
}

# Room key fragments (lowercase) that hold a secret guild, found by investigate.
SECRET_ROOM_HINTS = {
    "mist_mage": ("mist house", "verge of the mist"),
    "dragon_lord": ("dragonslayer's recess",),
    "sorcerer": ("altar of the storm sovereign",),
    "Order of the Trap Assassin": ("trapmaker's yard",),
    "secret_polytheist": ("secret root shrine",),
    "bloodmancer": ("scarlet altar terrace",),
}

SECOND_TREE_LEVEL = 20


def _norm(text):
    return " ".join(str(text or "").strip().lower().replace("_", " ").split())


def _int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default


def canonical_main(name):
    """Resolve a main or freestanding guild name or alias to its display name."""
    if not name:
        return None
    try:
        from world import guilds as G
        hit = G.resolve_guild(str(name))
        if hit:
            return G.guild_display_name(hit)
    except Exception:
        pass
    low = _norm(name)
    for key, spec in SECRET_GUILDS.items():
        if low in (_norm(key), _norm(spec["name"])):
            return key
    if low in ("bloodmancer",):
        return "bloodmancer"
    return None


WILD_TREE_ALIAS = {
    "crimson_moon_path": "crimson_moon",
    "silver_moon_path": "silver_moon",
    "umbral_moon_path": "dark_umbral_moon",
    "master_navigator": "master_navigators",
    "cartographers_guild": "cartographers",
    "order_of_the_trap_assassin": "trap_assassin",
}


def _wildchild_root(name):
    """(root key, tier) for a wildchild guild slug, or None."""
    try:
        from world import wildchild_guild_tree as W
        low = str(name or "").strip().lower().replace(" ", "_")
        g = W.WILDCHILD_GUILDS.get(low)
        if not g:
            return None
        return low, g.get("alpha_root"), int(g.get("tier") or 1)
    except Exception:
        return None


def tree_key_for(name):
    """Canonical tree guild key for any guild name, alias, or tree guild slug."""
    low = str(name or "").strip().lower().replace(" ", "_")
    if low in ("boring_old_fighter", "boring_old_fighters", "steel_dancer"):
        return "blade_dancer"
    if low == "sorcerer":
        return "sorcerer"
    w = _wildchild_root(low)
    if w:
        slug = WILD_TREE_ALIAS.get(w[0], w[0])
        try:
            from world import guild_trees_200 as T
            if slug in T.GUILDS_200:
                return slug
        except Exception:
            pass
        return "wild:" + w[0]
    main = canonical_main(name)
    if main in MAIN_TREE:
        return MAIN_TREE[main]
    try:
        from world import guild_trees_200 as T
        return T.resolve_guild_key(name)
    except Exception:
        return None


def is_staff(char):
    try:
        return bool(char.locks.check_lockstring(char, "perm(Builder)"))
    except Exception:
        return False


def member_guilds(char):
    """Display names and tree keys of every guild this character belongs to."""
    out = set()
    if char is None or not hasattr(char, "db"):
        return out
    db = char.db
    cur = db.char_class
    if cur and cur != "Adventurer":
        out.add(cur)
    for attr in ("main_guilds", "sub_guilds"):
        try:
            for g in list(getattr(db, attr, None) or []):
                if g:
                    out.add(g)
        except Exception:
            pass
    for attr in ("freestanding_guild", "subguild"):
        g = getattr(db, attr, None)
        if g:
            out.add(g)
    try:
        for g in dict(db.freestanding_levels or {}):
            out.add(g)
    except Exception:
        pass
    try:
        for g in dict(db.sub_guild_levels or {}):
            out.add(g)
    except Exception:
        pass
    if "Travelers' Guild" not in out:
        try:
            from world import traveler_guild
            if traveler_guild.is_member(char):
                out.add("Travelers' Guild")
        except Exception:
            pass
    norm = set()
    for g in out:
        norm.add(g)
        c = canonical_main(g)
        if c:
            norm.add(c)
        k = tree_key_for(g)
        if k:
            norm.add(k)
    return norm


def _guild_level_in(char, guild):
    """Best known guild level of char in a main guild."""
    best = 0
    db = char.db
    try:
        levels = dict(db.main_guild_levels or {})
    except Exception:
        levels = {}
    for k, v in levels.items():
        if canonical_main(k) == guild:
            best = max(best, _int(v))
    if canonical_main(db.char_class) == guild:
        best = max(best, _int(db.guild_level, 1), 1)
    key = MAIN_TREE.get(guild)
    if key:
        try:
            best = max(best, _int(dict(db.sub_guild_levels or {}).get(key)))
        except Exception:
            pass
    return best


def _tree_maxed(char, guild):
    key = MAIN_TREE.get(guild)
    if not key:
        return False
    try:
        from world import guild_trees_200 as T
        return bool(T.is_tree_maxed(char, key))
    except Exception:
        return False


def discoveries(char):
    try:
        return set(char.db.guild_discoveries or [])
    except Exception:
        return set()


def has_any_guild(char):
    cur = getattr(char.db, "char_class", None)
    if cur and cur != "Adventurer":
        return True
    return bool(member_guilds(char) - {"Adventurer"})


def branch_chain(guild):
    """[(parent, parent_gl, char_level), ...] from guild up to its base."""
    chain = []
    cur = guild
    seen = set()
    while cur in BRANCH_ROOTS and cur not in seen:
        seen.add(cur)
        parent, gl, lvl = BRANCH_ROOTS[cur]
        chain.append((parent, gl, lvl))
        cur = parent
    return chain


def branch_base(guild):
    chain = branch_chain(guild)
    return chain[-1][0] if chain else guild


def _branch_open(char, guild, members):
    """A branch root is open when its parent is open and the parent level is met,
    or when the player stands in the parent guild at the needed guild level."""
    parent, need_gl, need_lvl = BRANCH_ROOTS[guild]
    if _int(char.db.level, 1) < need_lvl:
        return False
    if parent not in BASE_GUILDS and parent not in members:
        if not _branch_open(char, parent, members):
            return False
    if _guild_level_in(char, parent) >= need_gl:
        return True
    # Second tree: after finishing a whole tree, the other branches open.
    if _int(char.db.level, 1) >= SECOND_TREE_LEVEL:
        for m in BASE_GUILDS:
            if m in members and _tree_maxed(char, m):
                return True
    return False


def visible_main_guilds(char):
    """Main and freestanding guild display names this character may see, in roster order."""
    from world import guilds as G
    members = member_guilds(char)
    visible = []
    for g in G.GUILD_ORDER:
        if g == "Adventurer":
            continue
        if g in LOCKED_GUILDS and g not in members:
            continue
        if g in BASE_GUILDS or g in members:
            visible.append(g)
            continue
        if g in SIDE_GUILDS:
            if has_any_guild(char) and _int(char.db.level, 1) >= SIDE_GUILDS[g]:
                visible.append(g)
            continue
        if g in SECRET_GUILDS:
            if g in discoveries(char):
                visible.append(g)
            continue
        if g in BRANCH_ROOTS and _branch_open(char, g, members):
            visible.append(g)
    for g in G.GUILD_ORDER:
        if g != "Adventurer" and g not in visible and g in members:
            visible.append(g)
    return visible


def can_see_guild(char, name):
    """True when this character may see the named guild in lists and details."""
    if char is None:
        return True
    low = str(name or "").strip().lower().replace(" ", "_")
    members = member_guilds(char)
    from world import guild_lineup as _GL
    if _GL.is_locked(name):
        return "Sylvan Warden" in members or is_staff(char)
    if low == "sorcerer":
        return "sorcerer" in discoveries(char) or "sorcerer" in members
    key = tree_key_for(name)
    if key and key.startswith("wild:"):
        return _can_see_wild(char, key[5:], members)
    if key:
        return can_see_tree_guild(char, key)
    main = canonical_main(name)
    if main == "Adventurer":
        return True
    from world import guilds as G
    if main in G.GUILD_ORDER:
        return main in visible_main_guilds(char)
    if low in ("bloodmancer",):
        return "bloodmancer" in discoveries(char) or "Bloodmancer" in members
    return False


def _can_see_wild(char, slug, members):
    """Wildchild-only guilds (Blacksmith, Alchemist, Poisoncraft, High Lich...)."""
    if slug in members or slug in discoveries(char):
        return True
    for _sk, _spec in SECRET_GUILDS.items():
        if _sk in discoveries(char) and str(_spec["name"]).lower().replace(" ", "_") == slug:
            return True
    w = _wildchild_root(slug)
    if not w:
        return False
    root, tier = w[1], w[2]
    if root == "freestanding":
        return has_any_guild(char) and _int(char.db.level, 1) >= 5
    base = TREE_MAIN.get(root)
    if not base or not can_see_guild(char, base):
        return False
    if base not in members and branch_base(base) not in members and base not in BASE_GUILDS:
        pass
    if tier <= 2:
        return base in members or any(m in members for m in members if TREE_MAIN.get(tree_key_for(m) or "") == base)
    gl = _guild_level_in(char, base)
    return gl >= (10 if tier == 3 else 15)


def _tree_guild_base(key):
    try:
        from world import guild_trees_200 as T
        g = T.GUILDS_200.get(key) or {}
        for tk in g.get("trees") or []:
            if tk in TREE_MAIN:
                return TREE_MAIN[tk], tk
        if key == "sorcerer":
            return "Arcane Evoker", "omega_sorcerer"
        return None, None
    except Exception:
        return None, None


def _in_tree(members, base):
    """True if the character belongs to the base guild or any guild of its tree."""
    if base in members:
        return True
    bkey = MAIN_TREE.get(base)
    try:
        from world import guild_trees_200 as T
        tree = set(T.TREES_200.get(bkey, {}).get("guilds") or [])
    except Exception:
        tree = set()
    return bool(tree & set(members))


def can_see_tree_guild(char, key):
    members = member_guilds(char)
    if key in members:
        return True
    if key in SECRET_GUILDS:
        return key in discoveries(char)
    main = TREE_MAIN.get(key)
    if main:
        return main in visible_main_guilds(char)
    side = {
        "traveler": "Travelers' Guild",
        "navigator": "Navigators' Guild",
        "master_navigators": "Navigators' Guild",
        "cartographers": "Cartographers' Guild",
    }
    if key in side:
        return side[key] in visible_main_guilds(char)
    if key == "trap_assassin":
        return "Order of the Trap Assassin" in discoveries(char)
    base, tk = _tree_guild_base(key)
    if base is None:
        return has_any_guild(char) and _int(char.db.level, 1) >= 5
    if not can_see_guild(char, base):
        return False
    try:
        from world import guild_trees_200 as T
        tier = (T.GUILDS_200.get(key) or {}).get("tier")
    except Exception:
        tier = None
    if not _in_tree(members, base):
        return False
    if tier == "gamma":
        return True
    gl = _guild_level_in(char, base)
    if tier == "bravo":
        return gl >= 10
    if tier in ("omicron", "omega"):
        return gl >= 15
    return True


def join_refusal(char, name):
    """None if the character may try to join this guild, else a refusal line."""
    if char is None:
        return None
    from world import guild_lineup as GL
    main = canonical_main(name)
    members = member_guilds(char)
    if main in members:
        return None
    if GL.is_locked(name) or main in GL.LOCKED_GUILDS:
        return GL.RANGER_CLOSED
    race_no = GL.race_bar(char, main or name)
    if race_no:
        return race_no
    if main in BASE_GUILDS:
        return None
    if can_see_guild(char, name):
        return None
    if main in SECRET_GUILDS or tree_key_for(name) in SECRET_GUILDS:
        return "No guild by that name takes walk-ins here."
    if not has_any_guild(char):
        return ("That door is not open to newcomers. Start with one of the seven: "
                + ", ".join(display(g) for g in BASE_GUILDS) + ". " + TEASER)
    return "That guild has not opened its door to you yet. Keep rising in your guild."


def discover(char, key, announce=True):
    """Mark a secret guild discovered. Returns the one-line message or None."""
    if key not in SECRET_GUILDS:
        return None
    found = list(char.db.guild_discoveries or [])
    if key in found:
        return None
    found.append(key)
    char.db.guild_discoveries = found
    try:
        char.tags.add(key, category="guild_discovery")
    except Exception:
        pass
    msg = "You discovered a secret guild: %s." % SECRET_GUILDS[key]["name"]
    if announce:
        char.msg(msg)
    return msg


def _secret_for_object(obj):
    if obj is None:
        return None
    key = getattr(obj.db, "guild_discovery", None)
    if key in SECRET_GUILDS:
        return key
    low = (obj.key or "").lower()
    for k, frags in SECRET_ROOM_HINTS.items():
        if any(f in low for f in frags):
            return k
    return None


def check_discovery(char, room=None):
    """Called by investigate: reveal a secret guild tied to this room, its NPCs, or carried items."""
    room = room if room is not None else getattr(char, "location", None)
    msgs = []
    key = _secret_for_object(room)
    if key:
        m = discover(char, key, announce=False)
        if m:
            msgs.append(m)
    try:
        objs = list(room.contents) if room else []
    except Exception:
        objs = []
    try:
        objs += list(char.contents)
    except Exception:
        pass
    for obj in objs:
        k = getattr(obj.db, "guild_discovery", None)
        if k in SECRET_GUILDS:
            m = discover(char, k, announce=False)
            if m:
                msgs.append(m)
    return msgs


def announce_unlocks(char):
    """One-line discovery messages for branches newly opened to this character."""
    if char is None or not hasattr(char, "db"):
        return []
    visible = [g for g in visible_main_guilds(char) if g not in BASE_GUILDS]
    seen = char.db.guild_reveal_seen
    if seen is None:
        # First contact: remember what is already open without a fanfare,
        # except for branches, which deserve their line.
        seen = []
    seen = list(seen)
    msgs = []
    for g in visible:
        if g in seen:
            continue
        seen.append(g)
        if g in SECRET_GUILDS:
            continue
        msgs.append("A new guild branch opens to you: %s." % ("Traveler Guild" if g == "Travelers' Guild" else g))
    char.db.guild_reveal_seen = seen
    return msgs


def roster_text(char):
    """The guilds list as this character may see it."""
    from world import guilds as G
    visible = visible_main_guilds(char)
    lines = ["The Seven Base Guilds of HOLM", ""]
    from world import guild_lineup as _lineup
    for g in BASE_GUILDS:
        spec = G.GUILDS.get(g) or {}
        lines.append("  %-14s %s" % (display(g), BASE_STYLE.get(g, "")))
        for race_line in _lineup.guild_race_lines(g):
            lines.append(race_line)
    try:
        from world import guild_lineup as GL
        race = GL.race_name(char)
        if race and race.lower() not in ("unchosen", "ghost", "none"):
            lines.append("")
            lines.extend(GL.race_lines(race))
    except Exception:
        pass
    extra = [g for g in visible if g not in BASE_GUILDS]
    members = member_guilds(char)
    kept = [g for g in extra if g in members]
    opened = [g for g in extra if g not in members]
    if opened:
        lines.append("")
        lines.append("Branches open to you:")
        for g in opened:
            tag = " (secret)" if g in SECRET_GUILDS else ""
            lines.append("  %s%s" % (g, tag))
    if kept:
        lines.append("")
        lines.append("Your guilds:")
        for g in kept:
            lines.append("  %s" % g)
    secrets = [k for k in discoveries(char) if k in SECRET_GUILDS and SECRET_GUILDS[k]["name"] not in extra and k not in extra]
    if secrets:
        lines.append("")
        lines.append("Secrets you uncovered:")
        for k in secrets:
            lines.append("  %s" % SECRET_GUILDS[k]["name"])
    lines.append("")
    lines.append("Many guilds branch off these seven")
    lines.append("as you rise. " + TEASER)
    lines.append("")
    lines.append("Inspect one with: guild <name>")
    lines.append("Join one with: join <name>")
    return "\n".join(lines)


def portal_visible_exit(char, exit_obj):
    """Portal Room doorway visibility for one looker."""
    guild = getattr(exit_obj.db, "guild_reveal_for", None)
    if not guild or char is None:
        return True
    return can_see_guild(char, guild)


# Race sheets name "guild fits". Map every poster guild to the base guild it
# branches from, so character creation never names a guild a newcomer cannot see.
from world.guild_lineup import POSTER_TO_BASE  # noqa: E402
_OLD_POSTER_TO_BASE = {
    "Ironbound": "Ironbound",
    "Ashen Fist": "Ashen Fist",
    "Grovekeeper": "Shapeshifter",
    "Sylvan Warden": "Ironbound",
    "Shapeshifter": "Shapeshifter",
    "Dawnweaver": "Dawnweaver",
    "Inquisitor of Dusk": "Dawnweaver",
    "Gilded Troupe": "Nightblade",
    "Stormbinder": "Arcane Evoker",
    "Arcane Evoker": "Arcane Evoker",
    "Aegisweaver": "Arcane Evoker",
    "Coven of Mind": "Dawnweaver",
    "Ossuary": "Dawnweaver",
    "Nightblade": "Nightblade",
    "Paladin": "Ironbound",
    "Cosmologist": "Arcane Evoker",
}


def base_fits(names, char=None):
    """Map guild fit names to base guilds unless the character can already see them."""
    out = []
    for n in names or []:
        shown = n
        if char is None or not can_see_guild(char, n):
            shown = POSTER_TO_BASE.get(n, n)
            if shown not in BASE_GUILDS and (char is None or not can_see_guild(char, shown)):
                continue
        try:
            from world import guild_lineup as _GL
            _race = None
            if char is not None:
                _race = _GL.race_name(char)
            if _race and _GL._race_blocked_from(_race, shown):
                continue
        except Exception:
            pass
        if shown not in out:
            out.append(shown)
    return out


def door_refusal(char, guild):
    """Plain line when someone tries a doorway that is not open to them."""
    main = canonical_main(guild) or guild
    if main in SECRET_GUILDS or guild in SECRET_GUILDS:
        return "That doorway is dark. Nothing answers."
    if not has_any_guild(char):
        return "That doorway is dark for now. Start with one of the seven base guilds."
    return "That doorway is dark for now. It may open as you rise in your guild."
