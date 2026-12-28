"""
Elemental terrain, altitude, darkness, and lightning conductivity for HOLM.

Governs:
  - Wet ground detection (swamp, marsh, water, shore, sewer, harbor, or Druid Drenching Squall)
  - High-altitude detection (mountain, peak, ridge, cliff, highland, watchtower)
  - Dark cave/crypt detection (cave, cavern, crypt, dungeon, underdark, barrow, or db.dark)
  - Electric/lightning spell boosts (+35% wet ground, +30% high altitude, +40% Thunderhead)
  - Wet-ground lightning backfire scaled inversely with Lightning Mastery, countered by
    100% mastery, insulated boots (item.db.insulated = True), or dry ground.
"""

import random
import time

WET_TERRAINS = frozenset({
    "swamp", "marsh", "water", "shore", "sewer", "wet",
    "quay", "wharf", "dock", "pier", "breakwater", "bog",
    "fen", "flooded", "river", "stream", "cinder quay", "wooden pier",
})

HIGH_ALTITUDE_TERRAINS = frozenset({
    "mountain", "peak", "ridge", "cliff", "highland",
    "cliff path", "battlements", "summit", "spire",
})

DARK_CAVE_TERRAINS = frozenset({
    "cave", "cavern", "crypt", "dungeon", "underdark",
    "barrow", "tunnel", "mine", "catacomb", "undercroft",
})

WET_TITLE_CUES = (
    "harbor", "wharf", "sewer", "swamp", "marsh",
    "dock", "pier", "quay", "bog", "shore",
)

HIGH_TITLE_CUES = (
    "mountain", "peak", "ridge", "cliff", "watchtower",
    "battlements", "highland", "summit", "lamp room", "belltower",
)

DARK_TITLE_CUES = (
    "cave", "cavern", "crypt", "dungeon", "underdark",
    "barrow", "catacomb", "undercroft",
)

WET_LIGHTNING_MULT = 1.35
HIGH_ALTITUDE_LIGHTNING_MULT = 1.30
THUNDERHEAD_LIGHTNING_MULT = 1.40

LIGHTNING_SPELL_KEYS = frozenset({
    "lightning bolt", "chain lightning", "shocking grasp", "call lightning",
    "spark", "chain tempest", "call tempest", "thunderous infusion",
    "electrocution", "infuse_lightning_power",
})


def _terrain_str(room):
    if room is None:
        return ""
    try:
        return str(getattr(room.db, "terrain", "") or "").strip().lower()
    except Exception:
        return ""


def _title_str(room):
    if room is None:
        return ""
    return str(getattr(room, "key", "") or "").strip().lower()


def is_wet_room(room, now=None):
    """Return True if the room has water on the ground (terrain, active squall, tag, or cue)."""
    if room is None:
        return False
    ts = time.time() if now is None else float(now)
    try:
        wet_until = float(getattr(room.db, "wet_until", 0) or 0)
        if wet_until > ts:
            return True
    except Exception:
        pass
    if _terrain_str(room) in WET_TERRAINS:
        return True
    try:
        if room.tags.has("wet", category="environment"):
            return True
    except Exception:
        pass
    title = _title_str(room)
    return any(cue in title for cue in WET_TITLE_CUES)


def is_high_altitude(room):
    """Return True if the room is on a mountain, peak, ridge, cliff, highland, or high tower."""
    if room is None:
        return False
    try:
        if str(getattr(room.db, "altitude", "") or "").strip().lower() == "high":
            return True
    except Exception:
        pass
    if _terrain_str(room) in HIGH_ALTITUDE_TERRAINS:
        return True
    try:
        if room.tags.has("high_altitude", category="environment"):
            return True
    except Exception:
        pass
    title = _title_str(room)
    return any(cue in title for cue in HIGH_TITLE_CUES)


def is_dark_cave(room):
    """Return True if the room is a dark cave, cavern, crypt, dungeon, or underdark room."""
    if room is None:
        return False
    try:
        if bool(getattr(room.db, "dark", False)):
            return True
    except Exception:
        pass
    if _terrain_str(room) in DARK_CAVE_TERRAINS:
        return True
    try:
        if room.tags.has("dark_cave", category="environment"):
            return True
    except Exception:
        pass
    title = _title_str(room)
    return any(cue in title for cue in DARK_TITLE_CUES)


def is_lightning_spell(spell_key, spec=None):
    """Return True if a spell is electric/lightning by element metadata or name."""
    if spec and str(spec.get("element", "")).lower() in ("lightning", "electric"):
        return True
    name = str(spell_key or "").strip().lower()
    if name in LIGHTNING_SPELL_KEYS:
        return True
    return any(w in name for w in ("lightning", "spark", "thunder", "shock", "electro", "storm"))


def has_insulated_boots(char):
    """Return True if the character is wearing insulated/rubber boots (or has insulated flag)."""
    if char is None:
        return False
    try:
        if bool(getattr(char.db, "insulated_boots", False)):
            return True
    except Exception:
        pass
    for item in getattr(char, "contents", []) or []:
        try:
            if not bool(getattr(item.db, "insulated", False)):
                continue
            worn = item.attributes.get("worn", default=None)
            if worn is False:
                continue
            return True
        except Exception:
            continue
    return False


def get_lightning_mastery(char, spell_key=None):
    """Return the character's effective Lightning Mastery (0 to 100)."""
    if char is None:
        return 0
    best = 0
    try:
        from world import prestige

        candidates = ["lightning", "lightning mastery", "lightning_mastery", "electric_focus"]
        if spell_key:
            candidates.insert(0, str(spell_key).strip().lower())
        for key in candidates:
            val = int(prestige.mastery(char, key) or 0)
            if val > best:
                best = val
    except Exception:
        pass
    try:
        v5 = getattr(char.db, "v5_skills", None)
        if isinstance(v5, dict):
            for key in ("lightning", "lightning_mastery", "electric_focus", "electrocution"):
                val = int(v5.get(key, 0) or 0)
                if val > best:
                    best = val
            if spell_key:
                slug = str(spell_key).strip().lower().replace(" ", "_")
                val = int(v5.get(slug, 0) or 0)
                if val > best:
                    best = val
    except Exception:
        pass
    return max(0, min(100, best))


def wet_backfire_chance(char, room=None, spell_key=None, now=None):
    """
    Calculate wet-ground lightning backfire probability (0.0 to 1.0).

    - Dry ground: 0.0
    - Wearing insulated boots: 0.0
    - 100% Lightning Mastery: 0.0
    - Below 100% mastery on wet ground: max(0.05, (100 - mastery) * 0.0055)
    """
    loc = room if room is not None else getattr(char, "location", None)
    if not is_wet_room(loc, now=now):
        return 0.0
    if has_insulated_boots(char):
        return 0.0
    mastery = get_lightning_mastery(char, spell_key=spell_key)
    if mastery >= 100:
        return 0.0
    return max(0.05, round((100 - mastery) * 0.0055, 4))


def resolve_lightning_environment(char, room, base_dmg, spell_key=None, rng=None, now=None):
    """
    Apply wet-ground, high-altitude, and Thunderhead cloud modifiers to a lightning spell.

    Returns a dict with:
      damage, messages, wet, high_altitude, thunderhead, extra_arc_target,
      backfire_chance, backfired, backfire_damage, insulated
    """
    from world import druid_clouds

    loc = room if room is not None else getattr(char, "location", None)
    gen = rng if rng is not None else random
    dmg = float(max(1, int(base_dmg)))
    messages = []

    wet = is_wet_room(loc, now=now)
    high_alt = is_high_altitude(loc)
    cloud = druid_clouds.get_active_cloud(loc, now=now)
    thunderhead = bool(cloud and cloud.get("type") == "thunderhead")
    insulated = has_insulated_boots(char)

    if wet:
        dmg *= WET_LIGHTNING_MULT
        messages.append("|cStatic arcs violently across the waterlogged ground!|n")
    if high_alt:
        dmg *= HIGH_ALTITUDE_LIGHTNING_MULT
        messages.append("|CThe thin mountain air supercharges your lightning!|n")
    if thunderhead:
        dmg *= THUNDERHEAD_LIGHTNING_MULT
        messages.append("|CThe overhead thunderhead supercharges your lightning and forks an extra arc!|n")

    final_dmg = max(1, int(round(dmg)))
    bf_chance = wet_backfire_chance(char, room=loc, spell_key=spell_key, now=now)
    backfired = False
    backfire_dmg = 0
    if bf_chance > 0.0 and gen.random() < bf_chance:
        backfired = True
        backfire_dmg = max(2, int(round(final_dmg * 0.30)))

    return {
        "damage": final_dmg,
        "messages": messages,
        "wet": wet,
        "high_altitude": high_alt,
        "thunderhead": thunderhead,
        "extra_arc_target": thunderhead,
        "backfire_chance": bf_chance,
        "backfired": backfired,
        "backfire_damage": backfire_dmg,
        "insulated": insulated,
    }


def apply_wet_backfire(char, room, backfire_dmg):
    """
    Apply wet-ground lightning backfire shock to the caster and any nearby wet
    party members or player roommates who are not wearing insulated boots.
    Returns list of affected characters (excluding caster).
    """
    loc = room if room is not None else getattr(char, "location", None)
    dmg = max(1, int(backfire_dmg))
    cur_hp = int(getattr(char.db, "hp", 10) or 10)
    char.db.hp = max(1, cur_hp - dmg)
    char.msg(
        "|R[Wet-Ground Backfire!]|n The conductive water snaps a jagged return current up your legs! (-%d HP)"
        % dmg
    )

    splashed = []
    if loc is None:
        return splashed

    ally_dmg = max(1, int(round(dmg * 0.60)))
    for obj in getattr(loc, "contents", []) or []:
        if obj is char:
            continue
        is_player = bool(getattr(obj, "has_account", False)) or (
            hasattr(obj, "is_typeclass")
            and obj.is_typeclass("typeclasses.characters.Character", exact=False)
            and not getattr(obj.db, "is_monster", False)
        )
        if not is_player:
            continue
        if has_insulated_boots(obj):
            obj.msg("|cYour insulated boots ground the stray lightning arcing across the wet floor.|n")
            continue
        ally_hp = int(getattr(obj.db, "hp", 10) or 10)
        obj.db.hp = max(1, ally_hp - ally_dmg)
        obj.msg(
            "|R[Wet-Ground Backfire!]|n %s's lightning arcs through the water and jolts you! (-%d HP)"
            % (char.key, ally_dmg)
        )
        splashed.append(obj)
    return splashed


def environment_look_lines(room, looker=None, colored=True, now=None):
    """Return environmental telegraph lines for a room's look output."""
    if room is None:
        return []
    lines = []
    ts = time.time() if now is None else float(now)
    wet_until = 0.0
    try:
        wet_until = float(getattr(room.db, "wet_until", 0) or 0)
    except Exception:
        wet_until = 0.0

    if wet_until > ts:
        txt = "Water pools across the soaked ground, crackling faintly with static."
        lines.append("|c%s|n" % txt if colored else txt)
    elif is_wet_room(room, now=ts):
        txt = "Waterlogged ground glistens underfoot; electric magic feels volatile here."
        lines.append("|c%s|n" % txt if colored else txt)

    if is_high_altitude(room):
        txt = "Thin mountain air crackles with high-altitude static."
        lines.append("|C%s|n" % txt if colored else txt)

    return lines


def seed_wave_e_rooms():
    """
    Tag and seed live Valenholm rooms with Wave E terrain, altitude, dark cave,
    UV clues, and IR test details so players can test every system right away.
    Returns a summary dict of seeded room names.
    """
    from evennia.objects.models import ObjectDB

    seeded = {"wet": [], "high_altitude": [], "dark_cave": [], "uv_clues": []}

    def _find_rooms(exact_keys):
        out = []
        for k in exact_keys:
            for r in ObjectDB.objects.filter(db_key__iexact=k):
                if r.is_typeclass("typeclasses.rooms.Room", exact=False):
                    out.append(r)
        return out

    # 1. Wet rooms
    for r in _find_rooms(["Valenholm Harbor Quays", "Ravenmoor Wharf"]):
        r.db.terrain = "wharf" if "wharf" in r.key.lower() else "quay"
        r.tags.add("wet", category="environment")
        if not r.db.uv_clue:
            r.db.uv_clue = (
                "Smuggler chalk marks glow faintly along the wet pilings: "
                "'High tide opens the cellar grate beneath the third mooring ring.'"
            )
            seeded["uv_clues"].append(r.key)
        seeded["wet"].append(r.key)

    # 2. High-altitude rooms
    for r in _find_rooms(["Wind-Scoured Ridge", "Watchtower Battlements", "Lamp Room of the Harbor Light"]):
        r.db.altitude = "high"
        if "ridge" in r.key.lower():
            r.db.terrain = "ridge"
        r.tags.add("high_altitude", category="environment")
        seeded["high_altitude"].append(r.key)

    # 3. Dark cave/crypt rooms with UV & IR clues
    crypt_clues = {
        "Crypt of the Wailing Choir": (
            "Phosphorescent Mind Flayer glyphs etched into the damp arch: "
            "'The choir sings only to the warm-blooded; walk cold to pass the inner seal.'",
            "Pressure plate wired to a silent frost-ward beside the choir lectern.",
            "Dried crimson circle near the altar, pulsing with faint necromantic afterglow.",
        ),
        "Crypt of Unlit Lamps": (
            "Faint violet runes trace a hidden alcove behind the third unlit brazier: "
            "'Speak the lamp-keeper's oath in total darkness.'",
            None,
            None,
        ),
        "Barrow King's Crypt": (
            "Ancient ultraviolet sigils ring the stone sarcophagus, naming the three barrow keys.",
            None,
            "Old blood-chalk ward scraped across the threshold.",
        ),
    }
    for name, (uv_clue, trap, residue) in crypt_clues.items():
        for r in _find_rooms([name]):
            r.db.dark = True
            r.db.terrain = "crypt"
            r.tags.add("dark_cave", category="environment")
            r.db.uv_clue = uv_clue
            if trap:
                r.db.hidden_trap = trap
            if residue:
                r.db.blood_curse_residue = residue
            seeded["dark_cave"].append(r.key)
            seeded["uv_clues"].append(r.key)

    return seeded
