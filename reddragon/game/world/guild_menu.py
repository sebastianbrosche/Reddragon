"""
Classic interactive Guild Master menu and the Portal Room guild halls for HOLM.

Modelled on Sebastian's Islands of Myth log (reference/iom_log_20261227_guild_menu.txt):

  sw from the Adventurer Guild Entrance -> Portal Room with named guild exits
  <guild exit>                          -> that guild's Guild Hall and its Guild Master
  talk to <guildmaster>                 -> the classic letter menu (a to p, id, q)

Menu options:
  a) Guild description        b) Guild information (unlocks per guild level)
  c) List skills              d) List spells
  e) Join the guild           f) Advance a level
  g) Train a skill            h) Study a spell
  i) Train skill as far as you can   j) Study spell as far as you can
  k) Estimate a skill         l) Estimate a spell
  m) Get help on a skill      n) Get help on a spell
  o) Get new skill            p) Get new spell
  id) Id guild item           q) Quit

Training spends real unspent experience (db.xp) and real coins (db.silver and
db.bronze, 1 silver = 100 bronze) and writes db.mastery. Racial ceilings come
from potions_and_scrolls.RACIAL_TRAINING_CAPS through prestige.racial_mastery_cap.

No em dashes or en dashes.
"""

import textwrap

RULE = "=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-"
MAX_GUILD_LEVEL = 20


def max_level_for(guild):
    """Wayfarer runs to 100 guild levels; every other guild caps at 20."""
    try:
        from world.guild_lineup import max_guild_level
        return max_guild_level(guild)
    except Exception:
        return MAX_GUILD_LEVEL
MAX_MAIN_GUILD_TREES = 2
GUILD_LEVEL_GATE = 1

# The 6 Foundation Guild Trunks linked from the Portal Room (sw from Adventurer Guild Entrance).
FOUNDATION_TRUNKS = (
    ("Order of Steel", ("Ironbound", "Ashen Fist", "Sylvan Warden")),
    ("Order of Matter", ("Stormbinder", "Grovekeeper", "Shapeshifter")),
    ("Order of the Void", ("Arcane Evoker", "Cosmologist")),
    ("Order of the Protectors", ("Aegisweaver", "Paladin", "Dawnweaver")),
    ("Order of Blood", ("Ossuary", "Inquisitor of Dusk", "Coven of Mind")),
    ("Order of Shadows", ("Gilded Troupe", "Nightblade")),
)
ID_FEE_BRONZE = 5000  # 50 silver, the classic "costs 50k" guild item identification
HALL_TAG_CATEGORY = "guild_hall"
PORTAL_TAG = "portal_room"

MENU_CHOICES = "abcdefghijklmnopidq"

# Portal Room exit key (classic IoM name) -> canonical HOLM guild.
PORTAL_EXITS = [
    ("warrior", "Ironbound"),
    ("martial_artist", "Ashen Fist"),
    ("woodsman", "Sylvan Warden"),
    ("elemental", "Stormbinder"),
    ("thornblade", "Grovekeeper"), ("druid", "Shapeshifter"),
    # shifter stays as an alias on the druid door (one door, no multimatch).
    ("evoker", "Arcane Evoker"),
    ("cosmologist", "Cosmologist"),
    ("abjurer", "Aegisweaver"),
    ("paladin", "Paladin"),
    ("weaver", "Dawnweaver"),
    ("necromancer", "Ossuary"),
    ("unraveller", "Inquisitor of Dusk"),
    ("psychics", "Coven of Mind"),
    ("acrobat", "Gilded Troupe"),
    ("lurker", "Nightblade"),
    ("cartographers", "Cartographers' Guild"),
    ("traveler", "Travelers' Guild"),
    ("navigators", "Navigators' Guild"),
    ("trap_assassin", "Order of the Trap Assassin"),
    ("heathen", "Heathen"),
    ("wayfarer", "Wayfarer"),
]

# Guild Level at which each tree tier first opens.
TIER_LEVELS = {1: 1, 2: 5, 3: 12, 4: 18}

STYLE_DAMAGE = {
    "attack": "arcane",
    "aoe": "fire or elemental",
    "strike": "physical",
    "heal": "healing",
    "ward": "protective ward",
    "buff": "enhancement",
    "debuff": "curse",
    "light": "light",
    "passive": "none (passive)",
    "summon": "summoning",
    "utility": "none (utility)",
}


# ------------------------------------------------------------------ lookups
def _G():
    from world import guilds
    return guilds


def _P():
    from world import prestige
    return prestige


def canonical_guild(name):
    try:
        return _G().resolve_guild(name)
    except Exception:
        return None


def is_freestanding(guild):
    try:
        return bool(_G().is_freestanding(guild))
    except Exception:
        return False


def guild_master_guild(npc):
    """Canonical guild taught by this NPC, or None if it is not a Guild Master."""
    if npc is None:
        return None
    gname = getattr(npc.db, "guild_master_for", None)
    if not gname:
        try:
            tagged = npc.tags.get("guild_master", category="playground_npc")
        except Exception:
            tagged = None
        if not tagged:
            return None
    guild = canonical_guild(gname) if gname else None
    return guild or gname


def ability_kind(key):
    spec = _G().ALL_ABILITIES.get(key) or {}
    kind = str(spec.get("kind", "skill")).lower()
    return "spell" if kind == "spell" else "skill"


# Guilds with pinned unlock levels (levels as they were before flurry and
# whirlwind were added, 29 Dec 2026).
GUILD_LEVEL_OVERRIDES = {
    "Travelers' Guild": {
        "light": 1, "find firewood": 1, "campfire": 1, "forage": 1,
        "herb gathering": 2, "cook": 3, "trail rations": 4, "track": 5,
        "camp lore": 6, "forced march": 7, "weather endurance": 8, "haggle": 9,
    },
    "Nightblade": {
        "attack": 1, "dodge": 2, "backstab": 4, "shadowstep": 5,
        "flurry": 6, "venom coat": 7, "honed eye": 8, "throat strike": 10,
        "fan of knives": 15,
    },
    "Ashen Fist": {
        "attack": 1, "dodge": 2, "unarmed strike": 3, "focus breath": 4, "tiger claw": 5,
        "whirlwind": 6, "iron palm": 7, "inner calm": 8, "wyrm palm": 10,
        "shockwave palm": 15,
    },
}

# Primary attack spells unlocked early so every caster and cleric solos well from Lv 1.
EARLY_ATTACK_UNLOCKS = {
    "Dawnweaver": {"dawn judgment": 1},
    "Paladin": {"dawn judgment": 2},
    "Coven of Mind": {"mind lance": 1},
    "Aegisweaver": {"disrupt arcana": 1},
    "Grovekeeper": {"hurl boulder": 1},
    "Cosmologist": {"starlight bolt": 1},
    "Inquisitor of Dusk": {"dusk brand": 1},
}


def _distributed_guild_abilities(guild, kind=None):
    """[(ability, guild_level_required)] spread progressively across Guild Levels 1 to 10.

    Joining a guild at Guild Level 1 grants only 1 to 2 basic starter abilities.
    Remaining abilities unlock progressively across Guild Levels 2 through 10.
    """
    G = _G()
    guild = G.guild_display_name(guild)
    data = G.GUILDS.get(guild) or {}
    # Openings is inserted later, so it never shifts existing unlock levels.
    from world.combat_support import ABILITIES as _added_support
    raw_skills = [ab for ab in (data.get("skills") or []) if ab not in ("quick chant", "openings") and ab not in _added_support]
    skills = []
    for ab in raw_skills:
        if ab not in skills:
            skills.append(ab)
    if not skills:
        return []
    if guild == "Adventurer":
        out = [(ab, 1) for ab in skills]
        if kind is not None:
            out = [(ab, lvl) for ab, lvl in out if ability_kind(ab) == kind]
        return out

    # Pick 1 to 2 starter basics at Guild Level 1.
    n = len(skills)
    starters = [skills[0]]
    if n >= 7:
        first_kind = ability_kind(skills[0])
        other = next((ab for ab in skills[1:3] if ability_kind(ab) != first_kind), None)
        if other:
            starters.append(other)
        elif n >= 10:
            starters.append(skills[1])

    try:
        from world import guild_kit_expansion as _gke
        plan = _gke.GUILD_LEVEL_PLANS.get(guild)
    except Exception:
        plan = None
    fixed = plan or GUILD_LEVEL_OVERRIDES.get(guild)
    if fixed:
        # Fixed unlock levels, so adding a skill never shifts the others.
        out = [(ab, int(fixed.get(ab, 1))) for ab in skills]
        if kind is not None:
            out = [(ab, lvl) for ab, lvl in out if ability_kind(ab) == kind]
        out.sort(key=lambda x: (x[1], skills.index(x[0])))
        return out

    l15_aoe = getattr(G, "GUILD_L15_AOE", {}).get(guild)
    early_map = EARLY_ATTACK_UNLOCKS.get(guild, {})
    for ab, req in early_map.items():
        if ab in skills and req == 1 and ab not in starters:
            starters.append(ab)
    rest = [ab for ab in skills if ab not in starters and ab != l15_aoe]
    r = len(rest)
    out = [(ab, 1) for ab in starters]
    for idx, ab in enumerate(rest):
        if ab in early_map:
            lvl = int(early_map[ab])
        elif r == 1:
            lvl = 2
        else:
            lvl = int(round(2 + idx * 8.0 / float(r - 1)))
        lvl = max(2, min(10, lvl))
        out.append((ab, lvl))
    if l15_aoe and l15_aoe in skills:
        out.append((l15_aoe, 15))

    if kind is not None:
        out = [(ab, lvl) for ab, lvl in out if ability_kind(ab) == kind]
    out.sort(key=lambda x: (x[1], skills.index(x[0])))
    return out


def guild_abilities(guild, kind=None):
    """Guild abilities, with quick chant pinned so existing unlock levels stay put."""
    out = _distributed_guild_abilities(guild, kind)
    try:
        from world import heathen_witch_unraveler as _hwu

        _plan = _hwu.ordered_plan(_G().guild_display_name(guild))
        if _plan is not None:
            out = list(_plan)
            if kind is not None:
                out = [(ab, lvl) for ab, lvl in out if ability_kind(ab) == kind]
            from world import openings as _openings
            return _openings.with_openings(_G().guild_display_name(guild), out, kind)
    except Exception:
        pass
    try:
        if _G().guild_display_name(guild) == "Wayfarer":
            # Wayfarer follows the Islands of Myth listed order (Acrobat, Bard,
            # Bannerman, Bartender; Cosmologist borrows Navigator and Enchanter).
            from world import wayfarer as _wf
            rows = _wf.unlock_table()
            if kind is not None:
                rows = [(ab, lvl) for ab, lvl in rows if ability_kind(ab) == kind]
            return rows
    except Exception:
        pass
    out = _mage_listed_order(_G().guild_display_name(guild), out)
    G = _G()
    name = G.guild_display_name(guild)
    data = G.GUILDS.get(name) or {}
    if name in getattr(G, "QUICK_CHANT_GUILDS", ()) and "quick chant" in (data.get("skills") or []):
        if kind is None or kind == "skill":
            out = list(out)
            out.append(("quick chant", G.QUICK_CHANT_LEVEL))
            out.sort(key=lambda item: item[1])
    from world import openings as _openings
    return _openings.with_openings(name, out, kind)


# Pinned additions: existing abilities keep their unlock levels.
_guild_abilities_before_pinned = guild_abilities


def guild_abilities(guild, kind=None):
    out = _guild_abilities_before_pinned(guild, kind)
    name = _G().guild_display_name(guild)
    if name in ("Stormbinder", "Elemental") and kind in (None, "spell"):
        if not any(ab == "lava golem" for ab, _ in out):
            out = list(out) + [("lava golem", 45)]
            out.sort(key=lambda item: item[1])
    from world import caster_focus as _focus
    if name in _focus.GUILDS and kind in (None, "skill"):
        if not any(ab == _focus.INSIGHT for ab, _ in out):
            out = list(out) + [(_focus.INSIGHT, _focus.INSIGHT_LEVEL)]
            out.sort(key=lambda item: item[1])
    if name == "Wayfarer" and kind in (None, "skill"):
        if not any(ab == "chorus" for ab, _ in out):
            out = list(out) + [("chorus", 5)]
            out.sort(key=lambda item: item[1])
    return out


# Islands of Myth listed order for the Mage base guilds (skill_order.md).
MAGE_IOM_SEQUENCE = {
    "Arcane Evoker": ["arcane light", "darkness", "magic dart", "ceremony", "mind sponge",
                       "essence eye", "spectral push", "magical economy", "honor of the gods",
                       "magic blast", "fire dart", "determine effectiveness", "ice dart",
                       "floating disc", "casting", "evocation", "magic wind", "channel energy"],
    "Stormbinder": ["arcane light", "darkness", "magic dart", "ceremony", "mind sponge",
                     "essence eye", "spectral push", "magical economy", "honor of the gods",
                     "magic blast", "stone fist", "flame tongue", "determine effectiveness",
                     "floating disc", "cold flesh", "casting", "stone rain", "stun shield"],
}


def _mage_listed_order(guild, out):
    """Keep the Islands of Myth listed order among Mage abilities at the same level."""
    seq = MAGE_IOM_SEQUENCE.get(guild)
    if not seq:
        return out
    out = list(out)
    slots = [i for i, (ab, lvl) in enumerate(out) if ab in seq]
    picked = sorted((out[i] for i in slots), key=lambda x: (x[1], seq.index(x[0])))
    for i, item in zip(slots, picked):
        out[i] = item
    return out


def unlock_level(guild, ability):
    for ab, lvl in guild_abilities(guild):
        if ab == ability:
            return lvl
    return None


# ------------------------------------------------------------------ player state
def main_guilds_of(char):
    """Return ordered list of main guild trees sworn by char (up to 2 under Two-Tree Mastery)."""
    P = _P()
    stored = [_G().guild_display_name(g) for g in list(getattr(char.db, "main_guilds", None) or [])]
    cur = P.char_class(char)
    if cur and cur != "Adventurer" and cur not in stored:
        stored.insert(0, cur)
    return stored


def tree_roots(char):
    """Distinct combined trees a character belongs to, in joining order."""
    from world.guild_lineup import BRANCH_ROOTS
    members = main_guilds_of(char)
    roots = []
    for guild in members:
        cur = guild
        seen = set()
        while cur in BRANCH_ROOTS and cur not in seen:
            seen.add(cur)
            parent = BRANCH_ROOTS[cur][0]
            if parent not in members:
                break
            cur = parent
        if cur not in roots:
            roots.append(cur)
    return roots


def has_maxed_tree(char, guild):
    """True when char has mastered the capstone (MAX_GUILD_LEVEL) of `guild`."""
    return guild_level_of(char, guild) >= max_level_for(guild)


def member_of(char, guild):
    P = _P()
    if is_freestanding(guild):
        levels = getattr(char.db, "freestanding_levels", None) or {}
        if P.freestanding_guild(char) == guild:
            return True
        return guild in levels
    return guild in main_guilds_of(char)


def guild_level_of(char, guild):
    if not member_of(char, guild):
        return 0
    if is_freestanding(guild):
        levels = char.db.freestanding_levels
        if isinstance(levels, dict) or hasattr(levels, "get"):
            return max(1, int(levels.get(guild, 1) or 1))
        return 1
    mlevels = getattr(char.db, "main_guild_levels", None)
    if isinstance(mlevels, dict) or hasattr(mlevels, "get"):
        if guild in mlevels:
            return max(1, int(mlevels.get(guild, 1) or 1))
    return max(1, int(char.db.guild_level or 1))


def set_guild_level(char, guild, level):
    lvl = int(level)
    if is_freestanding(guild):
        levels = dict(char.db.freestanding_levels or {})
        levels[guild] = lvl
        char.db.freestanding_levels = levels
    else:
        mlevels = dict(getattr(char.db, "main_guild_levels", None) or {})
        mlevels[guild] = lvl
        char.db.main_guild_levels = mlevels
        char.db.guild_level = lvl


def guild_xp_to_next(level):
    from world.canonical_levels import xp_to_next_guild

    return int(xp_to_next_guild(max(0, int(level or 0))))


def guild_level_price(char, guild, gl):
    """XP to advance guild from gl to gl + 1, including the guild's multiplier."""
    need = guild_xp_to_next(gl)
    if guild == "Wayfarer":
        # Wayfarer levels past 20 stay cheap: the level 20 price, scaled down.
        from world.guild_lineup import WAYFARER_XP_MULT
        return max(1, int(round(guild_xp_to_next(min(gl, 19)) * WAYFARER_XP_MULT)))
    from world.guild_lineup import guild_cost_mult

    mult = guild_cost_mult(char, guild, next_level=int(gl) + 1)
    if mult != 1.0:
        need = max(1, int(round(need * mult)))
    return need


def guild_advance_cost(next_level):
    from world.canonical_levels import guild_xp_for_level

    return int(guild_xp_for_level(max(1, int(next_level or 1))))


def raw_mastery(char, ability):
    P = _P()
    P.ensure(char)
    if ability in P.legacies(char):
        if ability == "quick chant":
            return P.mastery(char, ability)
        return 100
    try:
        return max(0, int(char.db.mastery.get(ability, 0) or 0))
    except Exception:
        return 0


def set_mastery(char, ability, value):
    m = dict(char.db.mastery or {})
    m[ability] = int(value)
    char.db.mastery = m


def racial_cap(char, ability):
    try:
        return int(_P().racial_mastery_cap(char, ability))
    except Exception:
        return 95


def step_xp(pct, char=None, ability=None):
    """XP for one 5% mastery step. With char, INT learning efficiency adjusts it."""
    return int(_P().step_cost_5pct(int(pct), ability=ability, char=char))


def step_coins(pct):
    """Coin price (bronze) of raising mastery from pct to pct + 1."""
    return 2 + int(pct) // 5


def purse_bronze(char):
    # Legacy db.gold also counts, like the shared shop purse.
    legacy = int(getattr(char.db, "gold", 0) or 0)
    return (int(char.db.silver or 0) + legacy) * 100 + int(char.db.bronze or 0)


def spend_bronze(char, amount):
    total = purse_bronze(char) - int(amount)
    total = max(0, total)
    char.db.silver = total // 100
    char.db.bronze = total % 100
    if int(getattr(char.db, "gold", 0) or 0):
        char.db.gold = 0


def guild_training_cost(char, cur, nxt, ability=None):
    """Training price in hundredths of a gold, matching the classic train command."""
    P = _P()
    cur, nxt = int(cur), int(nxt)
    if nxt <= cur:
        return 0
    cost = P.training_gold_cost(cur, nxt, ability=ability, char=char) * 100
    # Beginners keep the small guild fee for basic training.
    if int(char.db.level or 1) < 5 and cur < P.GOLD_TRAINING_THRESHOLD:
        low_end = min(nxt, P.GOLD_TRAINING_THRESHOLD)
        cost += step_coins(cur) * (low_end - cur)
    return cost


def coins_text(bronze):
    bronze = int(bronze)
    whole, part = divmod(bronze, 100)
    if not part:
        return "%s gold" % format(whole, ",")
    return "%s.%02d gold" % (format(whole, ","), part)


def learned_set(char, guild):
    data = char.db.guild_menu_learned
    if not (isinstance(data, dict) or hasattr(data, "get")):
        return set()
    return set(data.get(guild, []) or [])


def mark_learned(char, guild, abilities):
    data = dict(char.db.guild_menu_learned or {})
    cur = list(data.get(guild, []) or [])
    for ab in abilities:
        if ab not in cur:
            cur.append(ab)
    data[guild] = cur
    char.db.guild_menu_learned = data


def _open_for(char, ab, lvl, gl):
    if ab == "lava golem":
        from world import lava_golem
        return lava_golem.eligible(char)
    return lvl <= gl


def _unlock_label(ab, lvl):
    if ab == "lava golem":
        return "Character Level %d" % lvl
    return "Guild Level %d" % lvl


def available_now(char, guild, kind):
    gl = guild_level_of(char, guild)
    return [(ab, lvl) for ab, lvl in guild_abilities(guild, kind) if _open_for(char, ab, lvl, gl)]


def unclaimed(char, guild, kind):
    known = learned_set(char, guild)
    # Abilities the character already has mastery in count as learned.
    return [(ab, lvl) for ab, lvl in available_now(char, guild, kind)
            if ab not in known and raw_mastery(char, ab) <= 0]


def is_trainable(char, guild, ability):
    if not member_of(char, guild):
        return False
    lvl = unlock_level(guild, ability)
    return lvl is not None and _open_for(char, ability, lvl, guild_level_of(char, guild))


def in_guild_halls(char):
    loc = getattr(char, "location", None)
    if not loc:
        return False
    try:
        from world import playground as PG
        if PG.is_in_guild_masters_hall(char):
            return True
    except Exception:
        pass
    try:
        if loc.tags.get(category=HALL_TAG_CATEGORY):
            return True
    except Exception:
        pass
    key = (loc.key or "").strip().lower()
    return key in ("portal room", "hall of guild masters") or key.endswith("guild hall")


# ------------------------------------------------------------------ formatting
def _short(n):
    n = int(n)
    if n >= 1000000:
        return "%.1fM" % (n / 1000000.0)
    if n >= 10000:
        return "%.1fK" % (n / 1000.0)
    return str(n)


def menu_text(guild):
    title = "Welcome to the %s guild Hall." % guild
    rows = [
        ("a)", "Guild description", "b)", "Guild information"),
        ("c)", "List skills", "d)", "List spells"),
        ("e)", "Join the guild", "f)", "Advance a level"),
        ("g)", "Train a skill", "h)", "Study a spell"),
        ("i)", "Train skill as far as you can", "j)", "Study spell as far as you can"),
        ("k)", "Estimate a skill", "l)", "Estimate a spell"),
        ("m)", "Get help on a skill", "n)", "Get help on a spell"),
        ("o)", "Get new skill", "p)", "Get new spell"),
        ("id)", "Id guild item (costs 50 gold)", "q)", "Quit"),
    ]
    lines = [RULE, title, RULE]
    for k1, t1, k2, t2 in rows:
        lines.append("%4s  %-32s%4s  %s" % (k1, t1, k2, t2))
    from world.guild_lineup import guild_race_lines
    lines.append(RULE)
    lines.append("You can train this guild's skills and spells past 100% here.")
    lines.append("Use g or h, or type overcap <skill or spell> to raise its ceiling.")
    lines.extend(guild_race_lines(guild))
    lines.append(RULE)
    lines.append("")
    lines.append("[%s]" % MENU_CHOICES)
    return "\n".join(lines)


def description_text(guild):
    G = _G()
    data = G.GUILDS.get(guild) or {}
    lines = []
    desc = data.get("desc") or "This order trains dedicated adventurers."
    lines.extend(textwrap.wrap(desc, 74))
    role = data.get("role")
    if role and role != desc:
        lines.append("")
        lines.extend(textwrap.wrap(role, 74))
    order = data.get("order")
    if order:
        lines.append("")
        lines.append("Order: %s" % order)
    try:
        from world import guild_mastery as GM
        spec = GM.BOUND_GUILD_ITEMS.get(guild)
    except Exception:
        spec = None
    if spec:
        lines.append("")
        lines.extend(textwrap.wrap(
            "Guild symbol: %s. %s" % (spec.get("name", "guild emblem"), spec.get("desc", "")), 74))
    tree = data.get("tree") or []
    branches = [n.get("name") for n in tree if int(n.get("tier", 1) or 1) > 1 and n.get("name")]
    if branches:
        lines.append("")
        lines.extend(textwrap.wrap("Paths of advancement: %s." % "; ".join(branches), 74))
    if guild == "Shapeshifter":
        lines.append("")
        lines.append("Branches: Thornblade, Adept of the Stones.")
        lines.append("Beast forms: Shapeshifter.")
    from world.guild_lineup import guild_race_lines
    lines.append("")
    lines.extend(guild_race_lines(guild))
    lines.append("")
    lines.append("[Hit enter to return to menu]")
    return "\n".join(lines)


def _box(lines, width=72):
    inner = width - 4
    out = ["   " + "-" * width + "   "]
    for ln in lines:
        if ln is None:
            out.append("   |" + " " * (width - 2) + "|   ")
            continue
        out.append("   | " + ln.center(inner) + " |   ")
    out.append("   " + "-" * width + "   ")
    return out


def information_text(char, guild):
    G = _G()
    data = G.GUILDS.get(guild) or {}
    kind_word = "freestanding" if is_freestanding(guild) else "alpha level"
    head = "Guild info on %s. A %s guild of %s." % (
        guild.lower(), kind_word, data.get("order", "HOLM"))
    body = [head, "-" * 45]
    by_level = {}
    for kind in ("skill", "spell"):
        for ab, lvl in guild_abilities(guild, kind):
            by_level.setdefault(lvl, {"skill": [], "spell": []})[kind].append(ab)
    for lvl in sorted(by_level):
        for kind, label in (("skill", "New Skills"), ("spell", "New Spells")):
            names = by_level[lvl][kind]
            if not names:
                continue
            if "lava golem" in names:
                names = [n for n in names if n != "lava golem"]
                body.append("[Character Level 45]")
                body.append("New Spells: lava golem")
                if not names:
                    continue
            body.append("[Level %02d]" % lvl)
            text = _join_names(names)
            for piece in textwrap.wrap("%s: %s" % (label, text), 66):
                body.append(piece)
    gl = guild_level_of(char, guild)
    from world.guild_lineup import guild_race_lines
    from world import openings as _openings
    _teaser = _openings.master_teaser(char, guild)
    if _teaser:
        body.append(None)
        body.extend(textwrap.wrap(_teaser, 66))
    if _G().guild_display_name(guild) in ("Stormbinder", "Elemental") and char is not None:
        current = int(char.db.level or 1)
        if current < 45:
            body.append(None)
            body.extend(textwrap.wrap(
                "At character level 45 you get lava golem, which pulls monsters away from you and soaks up their attacks.", 66))
    body.append(None)
    body.extend(guild_race_lines(guild))
    body.append(None)
    if gl:
        body.append("You stand at Guild Level %d." % gl)
    else:
        body.append("You are not yet a member of this guild.")
    body.append("-" * 45)
    lines = _box(body)
    lines.append("")
    lines.append("[Hit enter to return to menu]")
    return "\n".join(lines)


def _join_names(names):
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def list_text(char, guild, kind):
    label = "Skills" if kind == "skill" else "Spells"
    width = 70
    top = "." + "-" * width + "."
    sep = "+" + "-" * width + "+"
    head = "| %-32s | %-3s | %-3s | %-3s | %-6s | %-6s |" % (label, "Lvl", "%", "Max", "Exp:", "$")
    lines = [top, head, sep]
    rows = guild_abilities(guild, kind)
    cap_default = None
    for ab, lvl in rows:
        cap = racial_cap(char, ab)
        cap_default = cap
        if is_trainable(char, guild, ab):
            cur = raw_mastery(char, ab)
            if cur >= cap:
                pct, xp, coins = str(cur), "max", "max"
            else:
                pct, xp, coins = str(cur), _short(step_xp(cur, char, ability=ab)), _short(int(round(guild_training_cost(char, cur, min(cap, cur + 1), ab) / 100.0)))
        else:
            pct, xp, coins = "-", "unaval", "unaval"
        lines.append("| %-32s | %-3d | %3s | %-3d | %-6s | %-6s |" % (
            ab[:32], lvl, pct, cap, xp, coins))
    lines.append(sep)
    lines.append("| %-68s |" % ("Total: %d" % len(rows)))
    lines.append("'" + "-" * 17 + "'")
    lines.append("")
    lines.append("[Hit enter to return to menu]")
    return "\n".join(lines)


def help_card(char, guild, ability):
    spec = _G().ALL_ABILITIES.get(ability) or {}
    kind = ability_kind(ability)
    style = str(spec.get("style", "passive"))
    lvl = unlock_level(guild, ability)
    rule = "-" * 70
    lines = [rule, "%s  (%s)" % (ability, guild), rule]
    if ability == "lava golem":
        lines.append("Character Level  : 45")
    else:
        lines.append("Guild Level      : %s" % (lvl if lvl is not None else "?"))
    lines.append("Type             : %s, %s" % (kind, style))
    lines.append("Damage type      : %s" % STYLE_DAMAGE.get(style, style))
    if kind == "spell":
        cost_shown = int(round(int(spec.get("cost", 0) or 0) * _P().offensive_cost_mult(ability, char)))
        lines.append("SP Cost          : %s" % cost_shown)
        if spec.get("instant"):
            lines.append("Casting time     : instant")
        else:
            lines.append("Casting time     : two combat rounds (quick chant may make it one)")
        if spec.get("chant"):
            from world import chant_data
            lines.append("Chant            : %s" % chant_data.words(ability))
    else:
        lines.append("SP Cost          : none")
        lines.append("Use time         : one combat round" if style != "passive" else "Use time         : passive, always active")
    lines.append("Affecting skills : %s mastery, your level" % ability)
    cur = raw_mastery(char, ability)
    lines.append("Base XP cost     : %d experience and %s for the next step" % (
        step_xp(cur, char), coins_text(guild_training_cost(char, cur, min(racial_cap(char, ability), cur + _P().TRAIN_STEP) if cur < racial_cap(char, ability) else cur + 1, ability))))
    lines.append("Racial maximum   : %d%%" % racial_cap(char, ability))
    lines.append(rule)
    lines.extend(textwrap.wrap(spec.get("desc") or "No description is recorded.", 70))
    lines.append(rule)
    lines.append("")
    lines.append("[Hit enter to return to menu]")
    return "\n".join(lines)


# ------------------------------------------------------------------ actions
def _master_name(master, guild):
    if master is not None:
        try:
            from world.playground import GUILD_MASTER_NAMES
            return GUILD_MASTER_NAMES.get(guild, master.key)
        except Exception:
            return master.key
    return "The Guild Master"


MOBILE_RULE = "-" * 36


def format_join_guild(guild, order="", desc="", unlocked=None, legacies_txt=None):
    """Mobile-first <= 36-col announcement for joining a guild."""
    article = "an" if guild and guild[0].upper() in "AEIOU" else "a"
    lines = [
        MOBILE_RULE,
        "|wYou are now %s %s.|n" % (article, guild),
    ]
    if order:
        lines.append("|c%s|n" % str(order)[:36])
    if desc:
        lines.append("")
        first_sent = str(desc).strip().split(".")[0].strip() + "."
        wrapped = textwrap.wrap(first_sent, 36)
        lines.extend(wrapped[:2])
    if unlocked:
        lines.append("")
        u_lines = textwrap.wrap("Unlocked: " + ", ".join(unlocked), 36)
        for i, ul in enumerate(u_lines):
            if i == 0 and ul.startswith("Unlocked: "):
                lines.append("|gUnlocked:|n " + ul[len("Unlocked: "):])
            else:
                lines.append(ul)
    if legacies_txt:
        lines.append("")
        lines.extend(textwrap.wrap("Legacies: " + str(legacies_txt), 36))
    try:
        from world import guild_lineup as _GL
        _rl = _GL.guild_race_lines(guild)
        if _rl:
            lines.append("")
            for _line in _rl:
                lines.extend(textwrap.wrap(_line, 36))
    except Exception:
        pass
    if guild in ("Shapeshifter", "Grovekeeper"):
        lines.append("")
        lines.extend(textwrap.wrap(
            "Gather roots and leaves in forests to craft druid gear.", 36))
    lines.extend([
        "",
        "|250Try:|n |wskills|n, |wspells|n, |wlist skills|n,",
        "     |wadvance guild|n",
        MOBILE_RULE,
    ])
    return "\n".join(lines)


def format_advance_level(new_level, spent, remaining, max_hp, hp_gain, max_sp=None, stat_gains=None):
    """Mobile-first <= 36-col announcement for Character Level advancement."""
    lines = [
        MOBILE_RULE,
        "|wYou are now Level %d!|n" % int(new_level),
        "",
        "Spent: %d XP (Left: %d)" % (int(spent), int(remaining)),
    ]
    if max_sp is not None:
        lines.append("HP: %d (+%d)  SP: %d" % (int(max_hp), int(hp_gain), int(max_sp)))
    else:
        lines.append("HP: %d (+%d)" % (int(max_hp), int(hp_gain)))
    if stat_gains:
        try:
            from world.races import STAT_NAMES, STATS
        except Exception:
            STAT_NAMES, STATS = {}, list(stat_gains)
        lines.append("")
        for key in sorted(stat_gains, key=lambda k: (-int(stat_gains[k]), STATS.index(k) if k in STATS else 99)):
            name = STAT_NAMES.get(key, key)
            lines.append("|g+%d to %s|n" % (int(stat_gains[key]), name.lower()))
    lines.append("Vitals fully restored.")
    lines.append(MOBILE_RULE)
    return "\n".join(lines)


def format_advance_guild(guild, new_gl, spent, remaining, unlocked=None):
    """Mobile-first <= 36-col announcement for Guild Level advancement."""
    title = "%s Guild Level %d!" % (guild, int(new_gl))
    lines = [
        MOBILE_RULE,
        "|w%s|n" % title[:36],
        "",
        "Spent: %d XP (Left: %d)" % (int(spent), int(remaining)),
        "Bonus: +5 max HP, +8 max SP",
    ]
    if unlocked:
        lines.append("")
        for ab in unlocked:
            lines.append("|cYou learned a new %s: %s!|n" % (ability_kind(ab), ab))
    lines.append(MOBILE_RULE)
    return "\n".join(lines)


def list_mobile_text(char, guild, kind):
    """Mobile-first <= 36-col list skills / list spells at a Guild Master."""
    P = _P()
    P.ensure(char)
    label = "Skills" if kind == "skill" else "Spells"
    rows = guild_abilities(guild, kind)
    is_mem = member_of(char, guild)
    gl = guild_level_of(char, guild) if is_mem else 0
    hdr = "|w%s %s|n" % (guild[:24], label)
    if is_mem:
        hdr = "|w%s %s|n (GL %d)" % (guild[:18], label, gl)
    lines = [
        hdr,
        MOBILE_RULE,
        "%-17s %4s %6s %6s" % (label[:-1], "Now", "Next5%", "XP"),
        MOBILE_RULE,
    ]
    unlocked_rows = []
    locked_rows = []
    for ab, lvl in rows:
        if is_mem and _open_for(char, ab, lvl, gl):
            unlocked_rows.append((ab, lvl))
        else:
            locked_rows.append((ab, lvl))

    if unlocked_rows:
        for ab, lvl in unlocked_rows:
            cur = raw_mastery(char, ab)
            cap = racial_cap(char, ab)
            if cur >= cap:
                nxt_s, xp_s = "MAX", "-"
            else:
                nxt = min(cap, cur + P.TRAIN_STEP)
                nxt_s = "%d%%" % nxt
                xp_s = _short(P.cost_between(cur, nxt, ability=ab, char=char))
            lines.append("%-17s %3d%% %6s %6s" % (ab[:17], cur, nxt_s, xp_s))
    else:
        if is_mem:
            lines.append("None unlocked at GL %d." % gl)
        else:
            lines.append("Join %s to train." % guild[:20])

    if locked_rows:
        lines.append(MOBILE_RULE)
        lines.append("|yLocked (by Guild Level):|n")
        for ab, lvl in locked_rows:
            if ab == "lava golem":
                lines.append("Character level %d: %s" % (lvl, ab))
            else:
                lines.append("GL%-2d %s" % (lvl, ab[:31]))

    lines.append(MOBILE_RULE)
    xp = int(getattr(char.db, "xp", 0) or 0)
    lines.append("XP: %d  Use: train <%s>" % (xp, label[:-1].lower()))
    return "\n".join(lines)


def join_guild(char, guild, master=None):
    P = _P()
    P.ensure(char)
    try:
        from world import race_quirks
        r_refusal = race_quirks.guild_refusal(char, guild)
        if r_refusal:
            return r_refusal
    except Exception:
        pass
    try:
        from world import guild_reveal
        refusal = guild_reveal.join_refusal(char, guild)
        if refusal:
            return refusal
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    name = _master_name(master, guild)
    if member_of(char, guild):
        if not is_freestanding(guild) and char.db.char_class != guild:
            levels = dict(char.db.main_guild_levels or {})
            previous = P.char_class(char)
            if previous and previous != "Adventurer" and previous not in levels:
                levels[previous] = guild_level_of(char, previous)
            gl = guild_level_of(char, guild)
            levels[guild] = gl
            char.db.main_guild_levels = levels
            char.db.char_class = guild
            char.db.guild_level = gl
            return "You return to %s (GL %d)." % (guild, gl)
        return "You are already in %s (GL %d)." % (guild, guild_level_of(char, guild))
    if is_freestanding(guild):
        from world import freestanding_guilds as FG
        current = P.char_class(char)
        ok, reason = FG.can_join(
            guild,
            None if current == "Adventurer" else current,
            alpha_level=int(char.db.level or 1),
            current_freestanding=P.freestanding_guild(char),
        )
        if not ok:
            return "%s\n%s shakes their head at you." % (reason, name)
        char.db.freestanding_guild = guild
        levels = dict(char.db.freestanding_levels or {})
        levels.setdefault(guild, 1)
        char.db.freestanding_levels = levels
        starters = [ab for ab, lvl in guild_abilities(guild) if lvl <= 1]
        mark_learned(char, guild, starters)
        spec = _G().GUILDS.get(guild) or {}
        if guild == "Travelers' Guild":
            from world import traveler_guild
            return traveler_guild.welcome_text(char)
        return format_join_guild(guild, spec.get("order", "Freestanding"), spec.get("desc", ""), unlocked=starters)
    level = int(char.db.level or 1)
    if level < GUILD_LEVEL_GATE:
        return ("Reach Level %d before joining %s." % (GUILD_LEVEL_GATE, guild))
    trees = main_guilds_of(char)
    from world import guild_lineup as _GL
    parent_spec = _GL.BRANCH_ROOTS.get(guild)
    if parent_spec and member_of(char, parent_spec[0]):
        parent, need_gl, need_lvl = parent_spec
        current_gl = guild_level_of(char, parent)
        if current_gl < need_gl or level < need_lvl:
            return "Max %s (Guild Level %d / %d) before joining %s." % (
                _GL.display(parent), current_gl, need_gl, _GL.display(guild))
    elif parent_spec:
        parent, need_gl, _need_lvl = parent_spec
        return "Start with %s and max it before joining %s." % (
            _GL.display(parent), _GL.display(guild))

    if parent_spec:
        # Advancing within the same combined tree does not use the second tree slot.
        mlevels = dict(getattr(char.db, "main_guild_levels", None) or {})
        for previous in trees:
            if previous not in mlevels:
                mlevels[previous] = guild_level_of(char, previous)
        trees.append(guild)
        mlevels[guild] = 1
        char.db.main_guilds = trees
        char.db.main_guild_levels = mlevels
        char.db.char_class = guild
        char.db.guild_level = 1
    elif len(tree_roots(char)) >= MAX_MAIN_GUILD_TREES:
        return (
            "Two-Tree Mastery allows at most %d main guild trees (%s).\n"
            "Standalone guilds (Traveler, Navigator, Blacksmith, Enchanter) remain freely joinable.\n"
            "Use: reincarnate %s"
            % (MAX_MAIN_GUILD_TREES, ", ".join(trees), guild.lower())
        )
    elif len(trees) >= 1:
        first_tree = trees[-1]
        if not has_maxed_tree(char, first_tree):
            return (
                "You must max out your first guild tree (%s, Guild Level %d / %d) "
                "before joining a second main guild tree.\n"
                "Standalone guilds remain freely joinable."
                % (first_tree, guild_level_of(char, first_tree), max_level_for(first_tree))
            )
        trees.append(guild)
        char.db.main_guilds = trees
        mlevels = dict(getattr(char.db, "main_guild_levels", None) or {})
        mlevels.setdefault(first_tree, guild_level_of(char, first_tree))
        mlevels[guild] = 1
        char.db.main_guild_levels = mlevels
        char.db.char_class = guild
        char.db.guild_level = 1
    else:
        char.db.main_guilds = [guild]
        char.db.main_guild_levels = {guild: 1}
        char.db.char_class = guild
        char.db.guild_level = 1
    try:
        from world import achievements
        achievements.on_join_guild(char, guild)
    except Exception:
        pass
    starters = [ab for ab, lvl in guild_abilities(guild) if lvl <= 1]
    mark_learned(char, guild, starters)
    spec = _G().GUILDS.get(guild) or {}
    leg = P.legacy_summary(char) if P.legacies(char) else None
    return format_join_guild(guild, spec.get("order", ""), spec.get("desc", ""), unlocked=starters, legacies_txt=leg)


def advance_guild(char, guild, master=None):
    if guild == "Travelers' Guild":
        from world import traveler_guild
        return traveler_guild.wrap(traveler_guild.advance_travelers(char))
    name = _master_name(master, guild)
    if not member_of(char, guild):
        return ("You are not a member of %s.\nJoin the guild first." % guild)
    gl = guild_level_of(char, guild)
    if gl >= max_level_for(guild):
        return "You are already Guild Level %d in %s." % (gl, guild)
    next_gl = gl + 1
    char_level = int(char.db.level or 1)
    if char_level < next_gl:
        return ("Reach Character Level %d before\nadvancing to Guild Level %d." % (next_gl, next_gl))
    need = guild_level_price(char, guild, gl)
    xp = int(char.db.xp or 0)
    if xp < need:
        return ("You still need %d more experience\nto advance to Guild Level %d." % (need - xp, next_gl))
    char.db.xp = xp - need
    set_guild_level(char, guild, next_gl)
    try:
        from world import plaques
        plaques.on_advance(char)
    except Exception:
        pass
    char.db.max_hp = int(char.db.max_hp or 0) + 5
    char.db.hp = int(char.db.max_hp)
    if char.db.max_sp is not None:
        char.db.max_sp = int(char.db.max_sp) + 8
        char.db.sp = int(char.db.max_sp)
    fresh = [ab for ab, lvl in guild_abilities(guild) if lvl == next_gl and ab != "lava golem"]
    if fresh:
        mark_learned(char, guild, fresh)
    return format_advance_guild(guild, next_gl, need, int(char.db.xp), unlocked=fresh)


def resolve_ability(guild, text, kind):
    text = " ".join((text or "").strip().lower().replace("_", " ").split())
    if not text:
        return None
    options = [ab for ab, lvl in guild_abilities(guild, kind)]
    from world import guild_master_training as MT
    base, branches = MT.guild_teachings(guild)
    for abilities in branches.values():
        for ab in abilities:
            if ab not in options and ability_kind(ab) == kind:
                options.append(ab)
    if text in options:
        return text
    norm = _P().normalize(text)
    if norm in options:
        return norm
    hits = [ab for ab in options if ab.startswith(text)]
    if len(hits) == 1:
        return hits[0]
    hits = [ab for ab in options if text in ab]
    if len(hits) == 1:
        return hits[0]
    return None


def _train_guard(char, guild, ability, kind):
    word = "skill" if kind == "skill" else "spell"
    if not member_of(char, guild):
        return "You are not a member of %s, so you cannot train its %ss here." % (guild, word)
    from world import guild_master_training as MT
    if not is_trainable(char, guild, ability) and not MT.teaches(char, guild, ability):
        if ability == "lava golem":
            return "Lava golem opens at character level 45."
        return "%s opens at Guild Level %d. You are Guild Level %d." % (
            ability, unlock_level(guild, ability), guild_level_of(char, guild))
    return None


def training_ceiling(char, ability):
    from world import overcap_play as OC
    return max(racial_cap(char, ability), OC.skill_cap(char, ability))


def train_once(char, guild, ability, kind):
    """Train one 5% step (clamped to racial cap). Returns (ok, message, xp_spent, coins_spent, gained)."""
    P = _P()
    guard = _train_guard(char, guild, ability, kind)
    if guard:
        return False, guard, 0, 0, 0
    cur = raw_mastery(char, ability)
    cap = training_ceiling(char, ability)
    if cur >= cap:
        return False, ("Your %s is at your ceiling (%d%%). You can train past 100%% here "
                       "after raising its ceiling with overcap buy %s or overcap deed %s."
                       % (ability, cap, ability, ability)), 0, 0, 0
    nxt = min(cap, cur + P.TRAIN_STEP)
    if cur >= min(100, racial_cap(char, ability)) or nxt > 100:
        from world import guild_master_training as MT
        here = any(g == guild and MT.teaches(char, g, ability) for _n, g in MT.masters_here(char))
        if not here:
            ordinary = min(100, racial_cap(char, ability))
            if cur >= ordinary:
                return False, MT.location_check(char, ability)[1], 0, 0, 0
            nxt = min(nxt, ordinary)
    gained = nxt - cur
    if nxt > 100:
        from world import overcap_play as OC
        xp_cost = OC.xp_cost_step(char, ability, cur, nxt)
    else:
        xp_cost = P.cost_between(cur, nxt, ability=ability, char=char)
    coin_cost = guild_training_cost(char, cur, nxt, ability)
    xp = int(char.db.xp or 0)
    verb = "train" if kind == "skill" else "study"
    if xp < xp_cost:
        shortfall = max(1, xp_cost - xp)
        return False, ("You need %d more experience to %s %s. (%d%%->%d%% costs %d XP, you have %d XP.)"
                       % (shortfall, verb, ability, cur, nxt, xp_cost, xp)), 0, 0, 0
    if purse_bronze(char) < coin_cost:
        coin_short = max(1, coin_cost - purse_bronze(char))
        return False, ("You need %s more to %s %s. (%d%%->%d%% costs %s, you carry %s.)"
                       % (coins_text(coin_short), verb, ability, cur, nxt, coins_text(coin_cost), coins_text(purse_bronze(char)))), 0, 0, 0
    char.db.xp = xp - xp_cost
    spend_bronze(char, coin_cost)
    set_mastery(char, ability, nxt)
    s = dict(char.db.mastery_spent or {})
    s[ability] = int(s.get(ability, 0) or 0) + xp_cost
    char.db.mastery_spent = s
    mark_learned(char, guild, [ability])
    verb = "train" if kind == "skill" else "study"
    return True, ("You %s %s: %d%% -> %d%%\nSpent %d XP and %s."
                  % (verb, ability, cur, nxt, xp_cost, coins_text(coin_cost))), xp_cost, coin_cost, gained


def train_far(char, guild, ability, kind):
    guard = _train_guard(char, guild, ability, kind)
    if guard:
        return guard
    start = raw_mastery(char, ability)
    cap = training_ceiling(char, ability)
    if start >= cap:
        return ("Your %s is already at your ceiling of %d%%. You can train past 100%% here "
                "after raising its ceiling with overcap buy %s or overcap deed %s."
                % (ability, cap, ability, ability))
    total_xp = 0
    total_coins = 0
    steps = 0
    stop = ""
    while True:
        ok, msg, xp, coins, gained = train_once(char, guild, ability, kind)
        if not ok:
            stop = msg
            break
        total_xp += xp
        total_coins += coins
        steps += 1
    end = raw_mastery(char, ability)
    lines = []
    if steps:
        lines.append("Trained %s: %d%% -> %d%% (%d steps)" % (ability, start, end, steps))
        lines.append("Spent: %d XP, %s" % (total_xp, coins_text(total_coins)))
    if end >= cap:
        lines.append("Reached your ceiling (%d%%). You can train past 100%% here." % cap)
    elif stop:
        lines.append(stop)
    lines.append("Left: %d XP, %s." % (int(char.db.xp or 0), coins_text(purse_bronze(char))))
    return "\n".join(lines)


def estimate(char, guild, ability, kind):
    P = _P()
    cur = raw_mastery(char, ability)
    cap = training_ceiling(char, ability)
    lvl = unlock_level(guild, ability)
    if cur >= cap:
        return "%s is already at your racial maximum of %d%%." % (ability, cap)
    nxt = min(cap, cur + P.TRAIN_STEP)
    xp = P.cost_between(cur, cap, ability=ability, char=char)
    coins = guild_training_cost(char, cur, cap, ability)
    nxt_xp = P.cost_between(cur, nxt, ability=ability, char=char)
    nxt_coins = guild_training_cost(char, cur, nxt, ability)
    lines = [
        "%s (%s, %s)" % (ability, kind, _unlock_label(ability, lvl)),
        "  Current mastery : %d%%" % cur,
        "  Racial maximum  : %d%%" % cap,
        "  Next %d%% step   : %d XP, %s" % (nxt - cur, nxt_xp, coins_text(nxt_coins)),
        "  To reach %d%%    : %d XP, %s" % (cap, xp, coins_text(coins)),
        "  You hold        : %d XP, %s" % (int(char.db.xp or 0), coins_text(purse_bronze(char))),
    ]
    if not is_trainable(char, guild, ability):
        if ability == "lava golem":
            lines.append("  Not available until character level 45.")
        else:
            lines.append("  Not available yet at your guild level.")
    lines.append("")
    lines.append("[Hit enter to return to menu]")
    return "\n".join(lines)


def get_new(char, guild, kind, master=None):
    word = "skill" if kind == "skill" else "spell"
    name = _master_name(master, guild)
    if not member_of(char, guild):
        return "You are not a member of %s.\n%s shakes their head at you." % (guild, name)
    fresh = unclaimed(char, guild, kind)
    if not fresh:
        avail = available_now(char, guild, kind)
        later = [(ab, lvl) for ab, lvl in guild_abilities(guild, kind) if not _open_for(char, ab, lvl, guild_level_of(char, guild)) and (ab == "lava golem" or lvl > guild_level_of(char, guild))]
        msg = "%s says: 'You already know every %s open to you at Guild Level %d.'" % (
            name, word, guild_level_of(char, guild))
        if later:
            msg += "\nNext %s: %s at %s." % (word, later[0][0], _unlock_label(later[0][0], later[0][1]))
        elif not avail:
            msg += ""
        return msg
    mark_learned(char, guild, [ab for ab, lvl in fresh])
    for ab, lvl in fresh:
        if raw_mastery(char, ab) <= 0:
            set_mastery(char, ab, 1)
    return "|g%s teaches you %s: %s.|n" % (
        name, "a new skill" if kind == "skill" and len(fresh) == 1 else
        ("new skills" if kind == "skill" else ("a new spell" if len(fresh) == 1 else "new spells")),
        ", ".join(ab for ab, lvl in fresh))


def identify_guild_item(char, guild, master=None):
    name = _master_name(master, guild)
    try:
        from world import guild_mastery as GM
        spec = GM.BOUND_GUILD_ITEMS.get(guild)
    except Exception:
        spec = None
    if not member_of(char, guild):
        return "You carry no guild item of %s.\n%s shakes their head at you." % (guild, name)
    if purse_bronze(char) < ID_FEE_BRONZE:
        return ("%s asks %s to identify your guild item, and you carry %s." % (
            name, coins_text(ID_FEE_BRONZE), coins_text(purse_bronze(char))))
    spend_bronze(char, ID_FEE_BRONZE)
    if not spec:
        return "%s studies your guild item and finds it genuine. (%s paid.)" % (name, coins_text(ID_FEE_BRONZE))
    lines = [
        "%s turns your guild item over in the light. (%s paid.)" % (name, coins_text(ID_FEE_BRONZE)),
        "  Item       : %s" % spec.get("name"),
        "  Guild      : %s" % guild,
        "  Slot       : %s" % str(spec.get("slot", "guild emblem")).replace("_", " "),
        "  Bound      : yes, it cannot be dropped, sold or unequipped",
    ]
    if spec.get("desc"):
        lines.extend(textwrap.wrap("  Lore       : " + spec["desc"], 74))
    if spec.get("perk"):
        lines.extend(textwrap.wrap("  Perk       : " + spec["perk"], 74))
    lines.append("  Guild Level: %d" % guild_level_of(char, guild))
    return "\n".join(lines)


# ------------------------------------------------------------------ EvMenu
PROMPTS = {
    "g": ("skill", "train"),
    "h": ("spell", "study"),
    "i": ("skill", "trainfar"),
    "j": ("spell", "studyfar"),
    "k": ("skill", "estimate"),
    "l": ("spell", "estimate"),
    "m": ("skill", "help"),
    "n": ("spell", "help"),
}


def _state(caller):
    st = caller.ndb.guild_menu
    if not isinstance(st, dict):
        st = {"mode": "menu", "guild": None, "master": None, "page": ""}
        caller.ndb.guild_menu = st
    return st


def _node(caller, raw_string, **kwargs):
    st = _state(caller)
    if st.get("mode") == "page":
        text = st.get("page", "") + "\n\n" + menu_text(st["guild"])
    elif st.get("mode") == "prompt":
        kind, action = st["prompt"]
        text = menu_text(st["guild"]) + "\nWhich %s? (press enter to go back)" % kind
    else:
        text = menu_text(st["guild"])
        if st.get("notice"):
            text = st["notice"] + "\n" + text
    st["notice"] = ""
    options = ({"key": "_default", "goto": _handle},)
    return text, options


def _handle(caller, raw_string, **kwargs):
    st = _state(caller)
    guild = st["guild"]
    master = st.get("master")
    cmd = (raw_string or "").strip()
    low = cmd.lower()

    if st.get("mode") == "page":
        st["mode"] = "menu"
        if low in ("q", "quit"):
            return _quit(caller)
        return "main"

    if st.get("mode") == "prompt":
        kind, action = st["prompt"]
        st["mode"] = "menu"
        if not cmd:
            return "main"
        ability = resolve_ability(guild, cmd, kind)
        if ability is None:
            st["notice"] = "The %s guild teaches no %s called '%s'." % (guild, kind, cmd)
            return "main"
        if action in ("train", "study"):
            ok, msg, xp, coins, gained = train_once(caller, guild, ability, kind)
            st["notice"] = msg
            return "main"
        if action in ("trainfar", "studyfar"):
            st["notice"] = train_far(caller, guild, ability, kind)
            return "main"
        if action == "estimate":
            st["mode"] = "page"
            st["page"] = estimate(caller, guild, ability, kind)
            return "main"
        if action == "help":
            st["mode"] = "page"
            st["page"] = help_card(caller, guild, ability)
            return "main"
        return "main"

    if low in ("q", "quit", "exit") and st.get("mode") != "prompt":
        return _quit(caller)
    if low == "a":
        st["mode"] = "page"
        st["page"] = description_text(guild)
    elif low == "b":
        st["mode"] = "page"
        st["page"] = information_text(caller, guild)
    elif low == "c":
        st["mode"] = "page"
        st["page"] = list_text(caller, guild, "skill")
    elif low == "d":
        st["mode"] = "page"
        st["page"] = list_text(caller, guild, "spell")
    elif low == "e":
        was_member = member_of(caller, guild)
        st["notice"] = join_guild(caller, guild, master)
        if not was_member and master is not None and member_of(caller, guild):
            # Let the join notice appear before the master offers a spare.
            from evennia.utils.utils import delay
            from world import guild_weapons

            delay(0.2, guild_weapons.after_join, caller, master, persistent=False)
    elif low == "f":
        st["notice"] = advance_guild(caller, guild, master)
    elif low in PROMPTS:
        st["mode"] = "prompt"
        st["prompt"] = PROMPTS[low]
    elif low == "o":
        st["notice"] = get_new(caller, guild, "skill", master)
    elif low == "p":
        st["notice"] = get_new(caller, guild, "spell", master)
    elif low == "id":
        st["notice"] = identify_guild_item(caller, guild, master)
    elif low == "":
        pass
    else:
        st["notice"] = "'%s' is not a menu choice. Pick a letter from the list, or q to quit." % cmd
    return "main"


def _quit(caller):
    from evennia.utils.evmenu import EvMenuGotoAbortMessage
    menu = caller.ndb._evmenu
    master = (caller.ndb.guild_menu or {}).get("master")
    caller.ndb.guild_menu = None
    if menu:
        menu.close_menu()
    name = master.key if master is not None else "The Guild Master"
    raise EvMenuGotoAbortMessage("You thank %s and step away from the guild menu." % name)


def _plain_menu_class():
    from evennia.utils.evmenu import EvMenu

    class PlainGuildMenu(EvMenu):
        """EvMenu without the underscore border lines around each node."""

        def nodetext_formatter(self, nodetext):
            return nodetext.strip(chr(10))

        def node_formatter(self, nodetext, optionstext):
            return nodetext + ((chr(10) + optionstext) if optionstext else "")

    return PlainGuildMenu


def open_guild_menu(caller, master):
    """Open the classic guild menu for the guild this master teaches."""
    EvMenu = _plain_menu_class()

    guild = guild_master_guild(master)
    if not guild:
        return False
    caller.ndb.guild_menu = {"mode": "menu", "guild": guild, "master": master, "page": "", "notice": ""}
    EvMenu(
        caller,
        {"main": _node},
        startnode="main",
        auto_quit=False,
        auto_look=False,
        auto_help=False,
        cmd_on_exit=None,
        persistent=False,
    )
    return True


def try_guild_master_talk(caller, target, topic=""):
    """Hook for the talk command. Returns True when the guild menu was opened."""
    if target is not None:
        try:
            from world import subguilds
            reply = subguilds.talk_sub_master(caller, target, topic)
            if reply is not None:
                caller.msg(reply)
                return True
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    if target is None or guild_master_guild(target) is None:
        return False
    try:
        return open_guild_menu(caller, target)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
        return False


# ------------------------------------------------------------------ Portal Room and guild halls
def _portal_room():
    from world import playground as PG
    return PG.guild_masters_room()


def _hall_key(guild):
    if guild in ("Shapeshifter", "Grovekeeper"):
        guild = {"Shapeshifter": "Druid", "Grovekeeper": "Thornblade"}[guild]
    return guild if guild.endswith("Guild") else "%s Guild Hall" % guild


def _find_hall(guild):
    from evennia.objects.models import ObjectDB
    for obj in ObjectDB.objects.filter(db_tags__db_category=HALL_TAG_CATEGORY).order_by("id"):
        if _G().guild_display_name(obj.db.guild_hall_for) == _G().guild_display_name(guild):
            return obj
    return ObjectDB.objects.filter(db_key__iexact=_hall_key(guild), db_location__isnull=True).first()


def _ensure_exit(location, key, destination, aliases=()):
    from evennia.utils.create import create_object
    for ex in location.exits:
        if ex.key.lower() == key.lower():
            if ex.destination != destination:
                ex.destination = destination
            for al in aliases:
                ex.aliases.add(al)
            if ex.is_typeclass("typeclasses.exits.BoundaryExit", exact=True):
                # Old placeholder exits in the Portal Room refused to move players.
                ex.swap_typeclass("typeclasses.exits.Exit", clean_attributes=False)
                ex.attributes.remove("boundary_dest")
            return ex
    ex = create_object("typeclasses.exits.Exit", key=key, location=location, destination=destination)
    for al in aliases:
        ex.aliases.add(al)
    return ex


def ensure_portal_room():
    """Turn the room southwest of the Adventurer Guild Entrance into the Portal Room
    and give every guild its own Guild Hall with its Guild Master."""
    from evennia.utils.create import create_object
    from world import playground as PG

    portal = _portal_room()
    if not portal:
        return {"portal": None, "halls": 0}
    portal.key = "Portal Room"
    portal.aliases.add("Hall of Guild Masters")
    portal.aliases.add("guild masters")
    portal.aliases.add("portal room")
    portal.tags.add(PORTAL_TAG, category=HALL_TAG_CATEGORY)
    portal.db.desc = (
        "A round chamber of pale stone lies beneath a domed ceiling painted with the seven "
        "base guilds. Arched doorways ring the walls, each carved with the name of a guild "
        "and shimmering faintly with the colour of its banner. Some doorways are dark; "
        "others exist, and they are not taking walk-ins. Step through an open doorway "
        "to enter that guild's hall and speak with its Guild Master "
        "(|wtalk <guildmaster>|n). Type |wguilds|n to see the guilds open to you. "
        "Northeast returns to the Adventurer Guild Entrance."
    )
    portal.db.short_desc = (
        "A round chamber of pale stone under a dome painted with the seven base guilds. "
        "Others exist. They are not taking walk-ins."
    )
    ge = PG.guild_entrance()
    if ge:
        _ensure_exit(ge, "southwest", portal, aliases=("sw",))
        _ensure_exit(portal, "northeast", ge, aliases=("ne",))

    catalog = PG._guild_catalog()
    halls = 0
    moved = 0
    for exit_key, guild in PORTAL_EXITS:
        hall = _find_hall(guild)
        if hall is None:
            hall = create_object("typeclasses.rooms.Room", key=_hall_key(guild))
        hall.key = _hall_key(guild)
        hall.tags.add(guild, category=HALL_TAG_CATEGORY)
        hall.db.guild_hall_for = guild
        hall.aliases.add(guild.lower() + " guild hall")
        if guild in ("Shapeshifter", "Grovekeeper"):
            hall.aliases.add(_hall_key(guild).lower())
        gdata = catalog.get(guild) or _G().GUILDS.get(guild) or {}
        shown_guild = {"Travelers' Guild": "Traveler Guild",
                       "Shapeshifter": "Druid", "Grovekeeper": "Thornblade"}.get(guild, guild)
        hall.db.desc = (
            "The hall of %s (%s). %s Tall banners hang between carved pillars, and a "
            "stone plaque by the door lists the guild's lessons. The Guild Master waits "
            "here to teach. Speak with them (|wtalk <guildmaster>|n) to open the guild "
            "menu. The doorway marked portal leads back to the Portal Room."
            % (shown_guild,
               gdata.get("order", "HOLM"), gdata.get("desc", ""))
        )
        aliases = [guild.lower(), guild.lower().replace(" ", "_")]
        for al in gdata.get("aliases") or []:
            if al.lower() not in aliases:
                aliases.append(al.lower())
        if guild == "Travelers' Guild":
            # Rename the existing exit in place so its commands and destination survive.
            for old in portal.exits:
                if old.destination == hall and old.key.lower() in ("travelers", "travellers", "traveller"):
                    old.key = "traveler"
                    old.save()
            aliases += ["travelers", "travellers", "traveller", "traveler guild"]
            for ex in portal.exits:
                if ex.key.lower() == "traveler" and "traveler" in ex.aliases.all():
                    ex.aliases.remove("traveler")
        pex = _ensure_exit(portal, exit_key, hall, aliases=[a for a in aliases if a != exit_key])
        try:
            pex.db.guild_reveal_for = guild
            for acc in ("view", "traverse"):
                if not pex.locks.get(acc) or "guild_revealed" not in pex.locks.get(acc):
                    pex.locks.add("%s:guild_revealed()" % acc)
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
        _ensure_exit(hall, "portal", portal, aliases=("out", "leave"))
        halls += 1

        # Move this guild's master from the Portal Room into its hall.
        master = None
        for obj in list(hall.contents):
            if _G().guild_display_name(obj.db.guild_master_for) == guild:
                master = obj
                break
        if master is None:
            for obj in list(portal.contents):
                if obj.destination is None and _G().guild_display_name(obj.db.guild_master_for) == guild:
                    obj.location = hall
                    master = obj
                    moved += 1
                    break
        clean_key = PG.guild_master_title(guild)
        if master is None:
            master = create_object("typeclasses.cityfolk.CityNPC",
                                   key=clean_key, location=hall)
        elif "Guild Master of " in (master.key or "") or (master.key or "").startswith("Master of "):
            master.key = clean_key
        master.tags.add(PG.GUILD_MASTER_TAG, category="playground_npc")
        master.db.guild_master_for = guild
        # Delete any duplicate masters of this guild in the portal or hall.
        for obj in list(portal.contents) + list(hall.contents):
            if obj is not master and obj.destination is None and _G().guild_display_name(obj.db.guild_master_for) == guild:
                obj.delete()
    try:
        from world import subguilds
        subguilds.ensure_ether()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    try:
        from world import plaques
        plaques.ensure_plaques()
        plaques.check_rank_changes(announce=False)
        plaques.ensure_plaque_script()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    return {"portal": portal.key, "halls": halls, "masters_moved": moved}
