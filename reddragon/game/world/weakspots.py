"""
Infrared + Witch/Psychic Weak-Spot Targeting and Living World Memory Adaptation (Wave F).

Design:
- Living monster species have an anatomical weak spot (belly, throat, flank,
  carapace seam, wing joint, etc.). Undead have no heat signature and no IR weak spot.
- Characters with Infrared Sight active AND Witch/Psychic attunement (Coven of Mind,
  Bloodmancer, or trained weakspot_sense) see the overheated weak spot in 'look <mob>'
  or 'scan <mob>'.
- Using 'aim <part>' in combat deals +40% damage and +25% crit chance during the
  species' Golden Age window (first GOLDEN_AGE_KILLS global kills on that species/part).
- Once farmed past GOLDEN_AGE_KILLS, World Memory adapts that species globally:
  new spawns develop calcified plating, heat-baffling scales, or thick scar-callus
  over that body part, causing aimed strikes to glance off and pushing players to
  hunt new exploits.
"""

import json

CONF_WEAKSPOT_MEMORY = "wavef_weakspot_memory"
GOLDEN_AGE_KILLS = 15

WEAKSPOT_GUILDS = frozenset({
    "coven of mind", "witch", "psychic", "bloodmancer", "nightblade",
    "inquisitor of dusk", "ossuary",
})

SPECIES_WEAKSPOTS = (
    ("rat", ("belly", "thick scar-callus")),
    ("goblin", ("throat", "riveted iron gorget")),
    ("cat", ("flank", "matted bone-fur")),
    ("dog", ("throat", "spiked leather collar")),
    ("mongrel", ("throat", "scarred hide-fold")),
    ("hound", ("throat", "calcified neck-ridges")),
    ("spider", ("carapace seam", "hardened chitin plating")),
    ("slime", ("core seam", "dense mineral crust")),
    ("troll", ("knee joint", "ossified stone-knuckles")),
    ("orc", ("flank", "bolted scrap-plate")),
    ("kobold", ("belly", "heat-baffling scales")),
    ("dragon", ("wing joint", "tempered ember-scales")),
    ("demon", ("heart fissure", "blackened brimstone plates")),
    ("wolf", ("flank", "thickened winter pelt")),
    ("boar", ("belly", "mud-baked bristle armor")),
    ("beetle", ("carapace seam", "fused iron-shell")),
    ("cockroach", ("carapace seam", "waxed shell-plates")),
    ("snake", ("throat", "heat-baffling scales")),
)

DEFAULT_WEAKSPOT = ("flank", "thick scar-callus")


def _conf(key, default=None, value=None, set_=False):
    try:
        from evennia.server.models import ServerConfig
        if set_:
            ServerConfig.objects.conf(key, value=value)
            return value
        return ServerConfig.objects.conf(key, default=default)
    except Exception:
        return value if set_ else default


def load_world_memory():
    raw = _conf(CONF_WEAKSPOT_MEMORY, default=None)
    if isinstance(raw, dict):
        return dict(raw)
    if isinstance(raw, str) and raw.strip():
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_world_memory(data):
    _conf(CONF_WEAKSPOT_MEMORY, value=json.dumps(data), set_=True)


def reset_world_memory():
    save_world_memory({})


def species_key(mob):
    if mob is None:
        return ""
    raw = (
        getattr(mob.db, "monster_id", None)
        or getattr(mob.db, "mob_key", None)
        or getattr(mob, "key", "")
        or ""
    )
    text = str(raw).strip().lower()
    for token, _ in SPECIES_WEAKSPOTS:
        if token in text:
            return token
    return text


def get_weakspot_info(mob):
    """
    Return dict {species, part, plating, adapted, kills, golden_age_remaining}
    or None if mob is undead/cold or not a monster.
    """
    if mob is None:
        return None
    try:
        from world import vision
        if vision.is_undead_or_cold(mob):
            return None
    except Exception:
        pass

    sp = species_key(mob)
    if not sp:
        return None

    custom_part = getattr(mob.db, "weakspot_part", None)
    part, plating = DEFAULT_WEAKSPOT
    for token, info in SPECIES_WEAKSPOTS:
        if token in sp:
            part, plating = info
            break
    if custom_part:
        part = str(custom_part).strip().lower()

    mem = load_world_memory()
    mem_key = "%s:%s" % (sp, part)
    kills = int(mem.get(mem_key, 0) or 0)
    adapted = kills >= GOLDEN_AGE_KILLS
    return {
        "species": sp,
        "part": part,
        "plating": plating,
        "kills": kills,
        "adapted": adapted,
        "golden_age_remaining": max(0, GOLDEN_AGE_KILLS - kills),
    }


def can_sense_weakspot(char):
    """True if char has Infrared Sight active AND Witch/Psychic or weakspot_sense."""
    if char is None:
        return False
    try:
        from world import vision, prestige
        if not vision.ir_active(char):
            return False
        if bool(getattr(char.db, "weakspot_sense", False)):
            return True
        if prestige.mastery(char, "weakspot_sense") > 0 or prestige.mastery(char, "weakspot sense") > 0:
            return True
        cls = (prestige.char_class(char) or "").strip().lower()
        sub = str(getattr(char.db, "subguild", "") or "").strip().lower()
        if cls in WEAKSPOT_GUILDS or sub in WEAKSPOT_GUILDS:
            return True
        if char.locks.check_lockstring(char, "perm(Builder)"):
            return True
    except Exception:
        pass
    return False


def inspect_weakspot_line(mob, looker):
    """Return an infrared weak-spot line for look/scan, or empty string."""
    if mob is None or looker is None or mob is looker:
        return ""
    if not getattr(mob.db, "is_monster", False):
        return ""
    if not can_sense_weakspot(looker):
        return ""
    info = get_weakspot_info(mob)
    if info is None:
        return "|c[Infrared Scan]|n Cold thermal profile: no overheated living weak spot detected."
    mob_name = getattr(mob, "key", "creature")
    if info["adapted"]:
        return (
            "|y[Infrared Adaptation]|n The %s's |w%s|n is armored in %s (%d exploited kills). "
            "That vulnerability has closed."
            % (mob_name, info["part"], info["plating"], info["kills"])
        )
    return (
        "|R[Infrared Weak Spot]|n Overheated seam at the |w%s|n (+40%% damage, +25%% crit with 'aim %s')."
        % (info["part"], info["part"])
    )


CALLED_SHOT_MIN_DEX = 14


def _char_dex(char):
    """Return effective DEX for char."""
    stats = getattr(getattr(char, "db", None), "stats", None)
    if hasattr(stats, "get"):
        for k in ("DEX", "dex"):
            val = stats.get(k)
            if val is not None:
                try:
                    return int(val)
                except (TypeError, ValueError):
                    pass
    try:
        from world import stat_engine
        if hasattr(stat_engine, "stat"):
            return int(stat_engine.stat(char, "DEX"))
        if hasattr(stat_engine, "get_stat"):
            return int(stat_engine.get_stat(char, "DEX"))
    except Exception:
        pass
    return 10


def can_call_shot(char):
    """Return (allowed: bool, refusal_reason: str) for target/aim <bodypart>."""
    if char is None:
        return False, "No character."
    from world import combat_prose
    trained = combat_prose.has_find_weakness(char) or can_sense_weakspot(char)
    if not trained:
        return (
            False,
            "You miss broadsides already. Train 'find weakness' before calling shots.",
        )
    dex = _char_dex(char)
    # IR-attuned Coven/Bloodmancer specialists using active IR can aim via thermal lock;
    # standard called shots require DEX >= 14.
    if dex < CALLED_SHOT_MIN_DEX and not can_sense_weakspot(char):
        return (
            False,
            "Your hands are not steady enough for called shots (need DEX %d, you have %d)."
            % (CALLED_SHOT_MIN_DEX, dex),
        )
    return True, ""


def set_aim(char, part):
    if char is None:
        return False, "No character."
    cleaned = str(part or "").strip().lower()
    if not cleaned or cleaned in ("clear", "none", "off", "reset"):
        char.db.aimed_weakspot = None
        return True, "You stop aiming at a specific body part and return to general strikes."
    ok, reason = can_call_shot(char)
    if not ok:
        return False, reason
    char.db.aimed_weakspot = cleaned
    return True, "You focus your strikes on the target's |w%s|n." % cleaned


def get_aim(char):
    if char is None:
        return None
    val = getattr(char.db, "aimed_weakspot", None)
    return str(val).strip().lower() if val else None


def resolve_aimed_attack(char, target, dmg):
    """
    Apply weak-spot targeting math during a player attack.
    Returns dict: {dmg, crit_bonus, notice, hit_weakspot, adapted_glance, part}
    """
    aimed = get_aim(char)
    result = {
        "dmg": dmg,
        "crit_bonus": 0.0,
        "notice": "",
        "hit_weakspot": False,
        "adapted_glance": False,
        "part": aimed,
    }
    if not aimed or target is None:
        return result
    from world import combat_prose
    if not can_sense_weakspot(char) and not combat_prose.has_find_weakness(char):
        return result
    info = get_weakspot_info(target)
    if info is None:
        return result
    if aimed != info["part"] and aimed not in info["part"]:
        return result

    mob_name = getattr(target, "key", "creature")
    if info["adapted"]:
        result["dmg"] = max(1, int(round(dmg * 0.75)))
        result["adapted_glance"] = True
        result["notice"] = (
            "|yThe %s's %s is plated in %s; your aimed strike glances off!|n"
            % (mob_name, info["part"], info["plating"])
        )
        return result

    result["dmg"] = max(1, int(round(dmg * 1.40)))
    result["crit_bonus"] = 0.25
    result["hit_weakspot"] = True
    result["notice"] = (
        "|RYou drive your strike straight into %s's overheated %s!|n"
        % (mob_name, info["part"])
    )
    return result


def record_weakspot_kill(char, target):
    """
    Record an exploited weak-spot kill in World Memory.
    Returns (xp_bonus_mult: float, adapted_just_now: bool, kills: int).
    """
    aimed = get_aim(char)
    if not aimed or target is None or not can_sense_weakspot(char):
        return 1.0, False, 0
    info = get_weakspot_info(target)
    if info is None or (aimed != info["part"] and aimed not in info["part"]):
        return 1.0, False, 0
    if info["adapted"]:
        return 1.0, False, info["kills"]

    mem = load_world_memory()
    mem_key = "%s:%s" % (info["species"], info["part"])
    new_kills = int(mem.get(mem_key, 0) or 0) + 1
    mem[mem_key] = new_kills
    save_world_memory(mem)

    adapted_now = new_kills >= GOLDEN_AGE_KILLS
    if adapted_now and hasattr(char, "msg"):
        char.msg(
            "|Y[World Memory Adaptation]|n Word spreads through the wilds: %s have begun growing "
            "%s over their %s! The golden age of this exploit has ended."
            % (info["species"], info["plating"], info["part"])
        )
    try:
        from world import kings_grace
        kings_grace.record_whim_action(char, "weakspot_kill")
    except Exception:
        pass
    return 1.20, adapted_now, new_kills
