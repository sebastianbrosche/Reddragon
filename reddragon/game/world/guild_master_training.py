"""Location and guild checks for training past 100% at HOLM guild masters."""
from collections.abc import Mapping

TRAINING_LINE = "You can train this guild's skills and spells past 100% here."
CAP_WISHES = {
    "lesser_skill_max": False,
    "greater_skill_max": False,
    "lesser_spell_max": True,
    "greater_spell_max": True,
}
ELEMENTAL = {
    "Firemage": "fire_mage",
    "Air Mage": "air_mage",
    "Water Mage": "water_mage",
}


def mapping(value):
    return dict(value) if isinstance(value, Mapping) else {}


def norm(value):
    return " ".join(str(value or "").lower().replace("_", " ").split())


def canonical(char_guild):
    from world import guilds as G
    return G.guild_display_name(char_guild)


def master_guild(npc):
    if npc is None or not hasattr(npc, "db"):
        return None
    from world import guild_menu as GM
    sub = npc.db.sub_guild_master
    if sub in ELEMENTAL:
        return sub
    if GM.guild_master_guild(npc):
        return canonical(GM.guild_master_guild(npc))
    return None


def in_own_hall(npc, guild=None):
    guild = guild or master_guild(npc)
    room = getattr(npc, "location", None)
    if not guild or room is None:
        return False
    if guild in ELEMENTAL:
        return room.db.subguild_key == guild and room.tags.has(guild, category="sub_guild_hall")
    recorded = room.db.guild_hall_for
    if recorded:
        return canonical(recorded) == canonical(guild)
    from world import guild_menu as GM
    return norm(room.key) == norm(GM._hall_key(guild))


def masters_here(char):
    room = getattr(char, "location", None)
    out = []
    if room is None:
        return out
    for obj in room.contents:
        if not hasattr(obj, "db"):
            continue
        guild = master_guild(obj)
        if guild and in_own_hall(obj, guild):
            out.append((obj, guild))
    return out


def members(char):
    from world import guild_menu as GM
    return [canonical(g) for g in GM.main_guilds_of(char)]


def member(char, guild):
    from world import guild_menu as GM
    if guild in ELEMENTAL:
        key = ELEMENTAL[guild]
        subs = list(getattr(char.db, "sub_guilds", None) or [])
        return guild in subs or key in subs or int(mapping(char.db.sub_guild_levels).get(key, 0) or 0) > 0
    return GM.member_of(char, guild)


_CACHE = {}


def _add(out, ability, level=1):
    from world import prestige as P
    n = norm(ability)
    if not n:
        return
    out[n] = min(int(level), out.get(n, int(level)))
    # Only exact aliases, never prefix matches to another ability.
    key = getattr(P, "ALIASES", {}).get(n)
    if isinstance(key, str):
        k = norm(key)
        out[k] = min(int(level), out.get(k, int(level)))


def guild_teachings(guild):
    """Return (base teachings, branch teachings keyed by branch)."""
    if guild in _CACHE:
        return _CACHE[guild]
    from world import guilds as G
    from world import guild_menu as GM
    base = {}
    branches = {}
    if guild in ELEMENTAL:
        from world import mage_guild
        for lvl, ab, _kind in mage_guild.IOM_ORDER.get(ELEMENTAL[guild], []):
            _add(base, ab, lvl)
    else:
        for ab, lvl in GM.guild_abilities(guild):
            _add(base, ab, lvl)
        data = G.GUILDS.get(guild) or {}
        if guild in ("Ironbound", "Paladin"):
            from world import way_of_steel as S
            if guild == "Ironbound":
                for lvl, ab in S.BASE_ORDER:
                    _add(base, ab, lvl)
            for key, spec in S.BRANCHES.items():
                b = branches.setdefault(("steel", key), {})
                for lvl, ab in spec["skills"]:
                    _add(b, ab, lvl)
        if guild in ("Arcane Evoker", "Stormbinder"):
            from world import mage_guild as M
            tree = "evoker" if guild == "Arcane Evoker" else "elemental"
            for lvl, ab, _kind in M.IOM_ORDER.get(tree, []):
                _add(base, ab, lvl)
            for key, spec in M.BRANCHES.items():
                if spec[1] == tree:
                    b = branches.setdefault(("sub", key), {})
                    for lvl, ab, _kind in M.IOM_ORDER.get(key, []):
                        _add(b, ab, lvl)
        if guild in ("Ashen Fist", "Nightblade"):
            from world import ashen_nightblade_skills as A
            tree = "ashen_fist" if guild == "Ashen Fist" else "nightblade"
            iom = "martial_artist" if guild == "Ashen Fist" else "lurker"
            for lvl, ab, _kind in A.IOM_ORDER.get(iom, []):
                _add(base, ab, lvl)
            for key, spec in A.BRANCHES.items():
                if spec[1] == tree:
                    b = branches.setdefault(("sub", key), {})
                    for lvl, ab, _kind in A.IOM_ORDER.get(key, []):
                        _add(b, ab, lvl)
        if guild in ("Dawnweaver", "Aegisweaver"):
            from world import dawnweaver as D
            path = "healer" if guild == "Dawnweaver" else "abjurer"
            for key, spec in D.BRANCHES.items():
                if spec[1] == path:
                    b = branches.setdefault(("sub", key), {})
                    for ab, lvl in D.BRANCH_ORDERS.get(key, []):
                        _add(b, ab, lvl)
        # Combined guilds retain the abilities listed on their own tree tiers.
        # A higher initial guild level keeps these from bypassing progression.
        for tier in data.get("tree") or []:
            t = int(tier.get("tier", 1) or 1)
            for ab in tier.get("grants") or []:
                if norm(ab) not in base:
                    _add(base, ab, GM.TIER_LEVELS.get(t, 20))
    _CACHE[guild] = (base, branches)
    return _CACHE[guild]


def branch_level(char, kind, key):
    if kind == "steel":
        from world import way_of_steel
        return int(way_of_steel.branch_level(char, key) or 0)
    levels = mapping(getattr(char.db, "sub_guild_levels", None))
    level = int(levels.get(key, 0) or 0)
    if not level:
        from world import mage_guild
        for name in list(getattr(char.db, "sub_guilds", None) or []):
            for guild, ek in ELEMENTAL.items():
                if ek == key and name == guild:
                    level = 1
    return level


def teaches(char, guild, key, require_member=True):
    if require_member and not member(char, guild):
        return False
    from world import guild_menu as GM
    base, branches = guild_teachings(guild)
    n = norm(key)
    if guild in ELEMENTAL:
        gl = 20 if member(char, guild) else 0
    else:
        gl = GM.guild_level_of(char, guild) if member(char, guild) else 0
    if n in base and (not require_member or base[n] <= gl):
        return True
    for (kind, bkey), abilities in branches.items():
        if n in abilities:
            if not require_member or branch_level(char, kind, bkey) >= abilities[n]:
                return True
    if require_member:
        learned = GM.learned_set(char, guild)
        if n in {norm(a) for a in learned} and (n in base or any(n in b for b in branches.values())):
            return True
    return False


def master_for(char, key):
    for npc, guild in masters_here(char):
        if teaches(char, guild, key):
            return npc
    return None


def location_check(char, key):
    if master_for(char, key) is not None:
        return True, ""
    from world import guilds as G
    from world import guild_lineup as GL
    candidates = list(members(char))
    try:
        from world import prestige as P
        fg = P.freestanding_guild(char)
        if fg:
            candidates.append(fg)
    except Exception:
        pass
    owners = []
    for guild in list(dict.fromkeys(candidates + list(ELEMENTAL))):
        if not guild or guild == "Adventurer":
            continue
        if teaches(char, guild, key):
            owners.append(guild)
    if owners:
        names = ", ".join(GL.display(g) for g in owners)
        return False, "Train %s past 100%% with the Guild Master in the %s Guild Hall." % (key, names)
    return False, "Train %s past 100%% with your own Guild Master, in the hall of the guild that teaches it." % key


def wish_check(char, spell):
    from world import guild_menu as GM
    here = [(n, g) for n, g in masters_here(char) if member(char, g)]
    for npc, guild in here:
        base, branches = guild_teachings(guild)
        abilities = list(base)
        for b in branches.values():
            abilities.extend(b)
        if any((GM.ability_kind(a) == "spell") == bool(spell) and teaches(char, guild, a) for a in abilities):
            return True, ""
    what = "spells" if spell else "skills"
    return False, "Buy this wish from your own Guild Master in a guild hall that teaches %s." % what


def speech(npc, text):
    return "|250%s says, '%s'|n" % (str(npc.key).split(",")[0], text)


def show_training(char, npc):
    guild = master_guild(npc)
    if not guild:
        return False
    char.msg(speech(npc, TRAINING_LINE))
    char.msg("\n".join([
        "train <skill or spell>",
        "overcap <skill or spell>",
        "overcap buy <skill or spell>",
        "overcap deed <skill or spell>",
        "overcap finish <skill or spell>",
        "wish <skill or spell max wish>",
    ]))
    return True


def apply_elixir(char, levels_info):
    """Record an elixir's raised ceiling on the character's trainable cap."""
    from world import overcap_play as OC
    from world import prestige as P
    target = levels_info.get("target")
    key = P.normalize(target or "") or norm(target)
    kind = levels_info.get("kind", "skill")
    bonus = int(levels_info.get("overcap_bonus_pct", 0) or 0)
    data = mapping(getattr(char.db, "guild_elixir_caps", None))
    entry = mapping(data.get(norm(key)))
    entry[kind] = {
        "bonus": bonus,
        "duration": levels_info.get("duration", "permanent"),
        "reboot": _reboot(),
    }
    data[norm(key)] = entry
    char.db.guild_elixir_caps = data


def _reboot():
    try:
        from world import reboot_meta
        return reboot_meta.reboot_id()
    except Exception:
        return None


def elixir_bonus(char, key):
    data = mapping(getattr(char.db, "guild_elixir_caps", None))
    entry = mapping(data.get(norm(key)))
    total = 0
    for value in entry.values():
        if isinstance(value, Mapping):
            if value.get("duration") == "permanent" or value.get("reboot") == _reboot():
                total += int(value.get("bonus", 0) or 0)
    return total
