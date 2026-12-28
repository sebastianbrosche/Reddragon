"""
Spectrum Vision Layer for HOLM: Ultraviolet Sight & Infrared Sight.

1. Ultraviolet Sight (uv / ultraviolet):
   - Innate / low-cost trainable skill for Mind Flayers (race == "Mindflayer")
     and learnable by high-mastery Arcane/Illusionist casters.
   - When active, 'look' reveals room.db.uv_clue, hidden magical traps
     (room.db.hidden_trap), and faded blood-curse residue (room.db.blood_curse_residue)
     in a distinct violet-colored line invisible to normal vision.

2. Infrared Sight (ir / infrared):
   - Available to specific races (Drow / Dark Elf, Dwarf, Vampire, Lizardman, Gnoll)
     and Ranger / Assassin guild combos (Sylvan Warden, Nightblade, Ranger, Assassin).
   - When active, 'look' reveals warm-blooded living creatures even in dark caves or
     while sneaking/hiding, AND explicitly flags undead mobs and corpses with a
     cold-signature tell (no heat signature).
"""

from world import environment as env

UV_INNATE_RACES = frozenset({"mindflayer", "mind flayer"})
UV_ARCANE_GUILDS = frozenset({
    "arcane evoker", "coven of mind", "elementalist", "stormbinder", "ossuary", "illusionist",
})

IR_RACES = frozenset({
    "drow", "dark elf", "dwarf", "vampire", "lizardman", "snakeman", "snake man", "gnoll",
})
IR_GUILDS = frozenset({
    "sylvan warden", "nightblade", "ranger", "assassin", "lurker",
})

UNDEAD_KEYWORDS = (
    "skeleton", "skeletal", "zombie", "wraith", "ghoul", "lich", "specter", "spectre",
    "ghost", "corpse", "barrow", "wailing", "undead", "vampire", "mummy",
    "revenant", "banshee", "shade",
)


def _char_race(char):
    if char is None:
        return ""
    return str(getattr(char.db, "race", "") or "").strip().lower()


def _char_guilds(char):
    out = set()
    if char is None:
        return out
    try:
        from world import prestige

        cls = (prestige.char_class(char) or "").strip().lower()
        if cls:
            out.add(cls)
        fg = (prestige.freestanding_guild(char) or "").strip().lower()
        if fg:
            out.add(fg)
    except Exception:
        pass
    return out


def _is_staff(char):
    if char is None:
        return False
    try:
        return bool(char.locks.check_lockstring(char, "perm(Builder)"))
    except Exception:
        return False


def can_use_uv(char):
    """Return (allowed: bool, reason: str) for Ultraviolet Sight."""
    if char is None:
        return False, "No character."
    race = _char_race(char)
    if race in UV_INNATE_RACES:
        return True, "Mind Flayer innate spectrum sight"
    if bool(getattr(char.db, "uv_learned", False)):
        return True, "Trained Ultraviolet Sight"
    try:
        from world import prestige

        if prestige.mastery(char, "ultraviolet sight") > 0 or prestige.mastery(char, "ultraviolet_sight") > 0:
            return True, "Trained Ultraviolet Sight"
        if _char_guilds(char) & UV_ARCANE_GUILDS and prestige.mastery(char, "spellcraft") >= 60:
            return True, "High-mastery Arcane spectrum attunement"
    except Exception:
        pass
    if _is_staff(char):
        return True, "Staff vision"
    return False, (
        "Ultraviolet Sight is innate to Mind Flayers (type 'uv train') or available to "
        "Arcane/Illusionist casters with 60%+ Spellcraft."
    )


def train_uv(char):
    """Train Ultraviolet Sight if eligible. Returns (ok: bool, message: str)."""
    if char is None:
        return False, "No character."
    race = _char_race(char)
    if race in UV_INNATE_RACES or (_char_guilds(char) & UV_ARCANE_GUILDS) or _is_staff(char):
        char.db.uv_learned = True
        try:
            from world import prestige

            prestige.ensure(char)
            cur = int(char.db.mastery.get("ultraviolet sight", 0) or 0)
            step = 25 if race in UV_INNATE_RACES else 15
            char.db.mastery["ultraviolet sight"] = min(100, max(cur + step, step))
            pct = char.db.mastery["ultraviolet sight"]
        except Exception:
            pct = 25
        return True, (
            "|mYou attune your optic nerves to the ultraviolet band!|n "
            "(Ultraviolet Sight mastery: %d%%. Type |wuv on|n to activate.)" % pct
        )
    return False, (
        "Only Mind Flayers or Arcane/Illusionist casters can train Ultraviolet Sight."
    )


def uv_active(char):
    if char is None:
        return False
    if not bool(getattr(char.db, "uv_active", False)):
        return False
    ok, _ = can_use_uv(char)
    return ok


def toggle_uv(char, mode=None):
    ok, reason = can_use_uv(char)
    if not ok:
        return False, reason
    m = str(mode or "").strip().lower()
    if m == "on":
        char.db.uv_active = True
    elif m == "off":
        char.db.uv_active = False
    else:
        char.db.uv_active = not bool(getattr(char.db, "uv_active", False))
    if char.db.uv_active:
        return True, "|mUltraviolet Sight ON.|n Faint runes, magical traps, and curse residue now stand out in violet."
    return True, "Ultraviolet Sight OFF. Your eyes return to normal light."


def can_use_ir(char):
    """Return (allowed: bool, reason: str) for Infrared Sight."""
    if char is None:
        return False, "No character."
    race = _char_race(char)
    if race in IR_RACES:
        return True, "Racial infrared vision (%s)" % race.title()
    if _char_guilds(char) & IR_GUILDS:
        return True, "Guild heat-tracking training"
    if bool(getattr(char.db, "ir_learned", False)):
        return True, "Trained Infrared Sight"
    try:
        from world import prestige

        if prestige.mastery(char, "infrared sight") > 0 or prestige.mastery(char, "infrared_sight") > 0:
            return True, "Trained Infrared Sight"
    except Exception:
        pass
    if _is_staff(char):
        return True, "Staff vision"
    return False, (
        "Infrared Sight is available to Drow, Dwarves, Vampires, Lizardmen, Gnolls, "
        "or Ranger/Assassin guilds (Sylvan Warden, Nightblade)."
    )


def train_ir(char):
    """Train Infrared Sight if eligible. Returns (ok: bool, message: str)."""
    ok, reason = can_use_ir(char)
    if not ok:
        return False, reason
    char.db.ir_learned = True
    try:
        from world import prestige

        prestige.ensure(char)
        cur = int(char.db.mastery.get("infrared sight", 0) or 0)
        char.db.mastery["infrared sight"] = min(100, max(cur + 25, 25))
        pct = char.db.mastery["infrared sight"]
    except Exception:
        pct = 25
    return True, (
        "|rYou sharpen your heat-sense across the infrared spectrum!|n "
        "(Infrared Sight mastery: %d%%. Type |wir on|n to activate.)" % pct
    )


def ir_active(char):
    if char is None:
        return False
    if not bool(getattr(char.db, "ir_active", False)):
        return False
    ok, _ = can_use_ir(char)
    return ok


def toggle_ir(char, mode=None):
    ok, reason = can_use_ir(char)
    if not ok:
        return False, reason
    m = str(mode or "").strip().lower()
    if m == "on":
        char.db.ir_active = True
    elif m == "off":
        char.db.ir_active = False
    else:
        char.db.ir_active = not bool(getattr(char.db, "ir_active", False))
    if char.db.ir_active:
        return True, "|rInfrared Sight ON.|n Warm-blooded silhouettes glow crimson; undead register dead cold."
    return True, "Infrared Sight OFF. Your vision returns to normal light."


def is_undead_or_cold(obj):
    """Return True if obj is undead, a corpse, or has no warm-blooded heat signature."""
    if obj is None:
        return False
    try:
        if bool(getattr(obj.db, "is_undead", False)):
            return True
        if bool(getattr(obj.db, "is_corpse", False)):
            return True
        if bool(getattr(obj.db, "cold_blooded", False)):
            return True
        mtype = str(getattr(obj.db, "monster_type", "") or "").strip().lower()
        if mtype in ("undead", "construct", "skeleton", "ghost", "wraith", "lich", "zombie", "vampire"):
            return True
        race = str(getattr(obj.db, "race", "") or "").strip().lower()
        if race in ("vampire", "gargoyle", "xorn"):
            return True
    except Exception:
        pass
    name = str(getattr(obj, "key", "") or "").strip().lower()
    return any(w in name for w in UNDEAD_KEYWORDS)


def _is_creature_or_corpse(obj):
    if getattr(obj, "destination", None) is not None:
        return False
    try:
        if getattr(obj.db, "is_corpse", False) or "corpse" in (obj.key or "").lower():
            return True
        if getattr(obj.db, "is_monster", False):
            return True
        if getattr(obj, "has_account", False):
            return True
        if obj.is_typeclass("typeclasses.characters.Character", exact=False):
            return True
        if obj.is_typeclass("typeclasses.monsters.Monster", exact=False):
            return True
    except Exception:
        pass
    return False


def uv_room_lines(room, looker, colored=True):
    """Return ultraviolet spectrum lines for room look output."""
    if room is None or not uv_active(looker):
        return []
    lines = []
    prefix = "|m[Ultraviolet]|n " if colored else "[Ultraviolet] "
    clue = getattr(room.db, "uv_clue", None)
    if clue:
        lines.append(prefix + str(clue))
    trap = getattr(room.db, "hidden_trap", None)
    if trap:
        lines.append(prefix + "Faint arcane snare detected: " + str(trap))
    residue = getattr(room.db, "blood_curse_residue", None)
    if residue:
        lines.append(prefix + "Faded blood-curse residue: " + str(residue))
    return lines


def ir_room_lines(room, looker, colored=True):
    """Return infrared heat-signature lines for room look output."""
    if room is None or not ir_active(looker):
        return []
    lines = []
    dark = env.is_dark_cave(room)
    warm_prefix = "|r[Infrared]|n " if colored else "[Infrared] "
    cold_prefix = "|c[Infrared]|n " if colored else "[Infrared] "

    for obj in getattr(room, "contents", []) or []:
        if obj is looker:
            continue
        if not _is_creature_or_corpse(obj):
            continue
        name = obj.key
        hidden = bool(getattr(obj.db, "hiding", False) or getattr(obj.db, "sneaking", False))
        if is_undead_or_cold(obj):
            lines.append(cold_prefix + "%s: No heat signature (undead/cold)" % name)
        else:
            tags = []
            if hidden:
                tags.append("hidden")
            if dark:
                tags.append("in the dark")
            suffix = (" (%s)" % ", ".join(tags)) if tags else ""
            lines.append(warm_prefix + "Warm silhouette: %s%s" % (name, suffix))
    return lines
