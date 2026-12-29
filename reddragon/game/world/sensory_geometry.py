"""
Standalone Sensory Combat and Room Geometry engine for HOLM.

This module is pure Python (standard library only) and does not import
Evennia, so it can be unit tested on its own and wired into combat,
spells and movement later by an integration pass.

Two ideas live here:

1. Room Geometry. Every room carries three metric tags: width_m (how
   wide the fighting space is, in meters), ceiling_m (how high the
   ceiling is, in meters) and enclosure (one of open, semi_enclosed,
   enclosed, tunnel). Wide sweeping attacks need room to swing,
   thrusting and ranged weapons shine in narrow choke points, and
   explosive area spells rebound off the walls in enclosed spaces
   (Enclosed Backblast).

2. Sensory Combat. Every room carries a sound_mask (one of quiet,
   surf_roar, thunderstorm, screams, market_din) and a sight_mask (one
   of clear, fog, smoke, darkness, blinding_spray). Noise drowns
   footsteps and room entry sounds, so stealthy arrivals go unheard.
   Poor sight hides occupants and spoils ranged aim until a counter
   sense, spell or light source reveals them.

All lengths are metric. Player facing text uses no em dashes or en dashes.
"""

from dataclasses import dataclass, field, replace
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# Vocabulary
# ---------------------------------------------------------------------------

ENCLOSURES: Tuple[str, ...] = ("open", "semi_enclosed", "enclosed", "tunnel")
SOUND_MASKS: Tuple[str, ...] = ("quiet", "surf_roar", "thunderstorm", "screams", "market_din")
SIGHT_MASKS: Tuple[str, ...] = ("clear", "fog", "smoke", "darkness", "blinding_spray")

# Wide sweeping attacks need at least this much width (meters).
WIDE_ARC_MIN_WIDTH_M = 2.0
# Wide overhead or spinning attacks need at least this much headroom (meters).
WIDE_ARC_MIN_CEILING_M = 2.2
# Below this width a wide arc is fully blocked instead of merely penalized.
WIDE_ARC_BLOCK_WIDTH_M = 1.0
# Below this ceiling a wide arc is fully blocked instead of merely penalized.
WIDE_ARC_BLOCK_CEILING_M = 1.8
# Damage multiplier applied when a wide arc is penalized but still lands.
WIDE_ARC_PENALTY_MULTIPLIER = 0.5

# Piercing and ranged weapons gain a bonus at or below this width (meters).
NARROW_BONUS_MAX_WIDTH_M = 1.5
NARROW_ACCURACY_BONUS = 0.15
NARROW_CRIT_BONUS = 0.10
# Tunnels are true choke points, so the narrow bonus is stronger there.
TUNNEL_ACCURACY_BONUS = 0.20
TUNNEL_CRIT_BONUS = 0.15

# Fraction of the spell's normal damage that rebounds in each enclosure.
BACKBLAST_FRACTION: Dict[str, float] = {"enclosed": 0.5, "tunnel": 0.75}

WIDE_ARC_SKILLS = frozenset({
    "whirlwind", "cleave", "sweep", "blade dance", "whirling boughs",
    "great cleave", "spinning slash", "reaping sweep",
})
WIDE_ARC_WEAPONS = frozenset({
    "greatsword", "great sword", "two-handed sword", "two handed sword",
    "halberd", "poleaxe", "bardiche", "glaive", "battleaxe", "great axe",
    "greataxe", "scythe", "flail",
})
PIERCING_RANGED = frozenset({
    "bow", "shortbow", "short bow", "longbow", "long bow", "crossbow",
    "wand", "dagger", "knife", "spear", "pike", "rapier", "estoc", "lance",
    "thrust", "stab", "javelin", "throwing knife", "bolt", "arrow",
})
EXPLOSIVE_SPELLS = frozenset({
    "fireball", "meteor", "detonate", "fire wave", "corpse burst",
    "magma boulder", "starfall", "explosion",
})


def _norm(name: Optional[str]) -> str:
    """Lowercase, trim and turn underscores into spaces for lookups."""
    if not name:
        return ""
    return " ".join(str(name).replace("_", " ").strip().lower().split())


# ---------------------------------------------------------------------------
# Room geometry
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RoomGeometry:
    """Metric fighting space plus sensory masks for one room.

    width_m and ceiling_m are meters. enclosure is one of ENCLOSURES.
    sound_mask and sight_mask default to the unmasked values quiet and clear.
    ceiling_m may be None for outdoor rooms under open sky. Open sky never
    limits overhead or wide swinging attacks.
    """

    width_m: float
    ceiling_m: Optional[float]
    enclosure: str = "open"
    sound_mask: str = "quiet"
    sight_mask: str = "clear"
    name: str = ""

    def __post_init__(self) -> None:
        if self.width_m <= 0:
            raise ValueError("width_m must be greater than 0 meters")
        if self.ceiling_m is not None and self.ceiling_m <= 0:
            raise ValueError("ceiling_m must be greater than 0 meters, or None for open sky")
        if self.enclosure not in ENCLOSURES:
            raise ValueError("unknown enclosure %r, expected one of %s" % (self.enclosure, ", ".join(ENCLOSURES)))
        if self.sound_mask not in SOUND_MASKS:
            raise ValueError("unknown sound_mask %r, expected one of %s" % (self.sound_mask, ", ".join(SOUND_MASKS)))
        if self.sight_mask not in SIGHT_MASKS:
            raise ValueError("unknown sight_mask %r, expected one of %s" % (self.sight_mask, ", ".join(SIGHT_MASKS)))

    @property
    def open_sky(self) -> bool:
        """True when the room has no ceiling (outdoor, open sky)."""
        return self.ceiling_m is None

    @property
    def is_narrow(self) -> bool:
        """True when the room is a choke point (width at or below 1.5 m)."""
        return self.width_m <= NARROW_BONUS_MAX_WIDTH_M

    @property
    def is_confined_blast_space(self) -> bool:
        """True when an explosive spell rebounds off the walls."""
        return self.enclosure in BACKBLAST_FRACTION

    def with_masks(self, sound_mask: Optional[str] = None, sight_mask: Optional[str] = None) -> "RoomGeometry":
        """Return a copy of this room with new sensory masks."""
        return replace(
            self,
            sound_mask=self.sound_mask if sound_mask is None else sound_mask,
            sight_mask=self.sight_mask if sight_mask is None else sight_mask,
        )

    def to_tags(self) -> Dict[str, object]:
        """Plain dict suitable for storing on a room's attributes."""
        return {
            "width_m": float(self.width_m),
            "ceiling_m": None if self.ceiling_m is None else float(self.ceiling_m),
            "enclosure": self.enclosure,
            "sound_mask": self.sound_mask,
            "sight_mask": self.sight_mask,
        }


# Named presets. Copy one with RoomGeometry.with_masks to add weather.
PRESETS: Dict[str, RoomGeometry] = {
    "open_plaza": RoomGeometry(30.0, 50.0, "open", name="Open Plaza"),
    "street": RoomGeometry(6.0, 20.0, "semi_enclosed", name="Street"),
    "tavern_hall": RoomGeometry(9.0, 3.5, "enclosed", name="Tavern Hall"),
    "narrow_corridor": RoomGeometry(1.2, 2.4, "enclosed", name="Narrow Corridor"),
    "cockroach_tunnel": RoomGeometry(0.9, 1.6, "tunnel", name="Maggot-Lair Cockroach Tunnel"),
}

OPEN_PLAZA = PRESETS["open_plaza"]
STREET = PRESETS["street"]
TAVERN_HALL = PRESETS["tavern_hall"]
NARROW_CORRIDOR = PRESETS["narrow_corridor"]
COCKROACH_TUNNEL = PRESETS["cockroach_tunnel"]


def preset(key: str) -> RoomGeometry:
    """Look up a preset by key (open_plaza, street, tavern_hall,
    narrow_corridor, cockroach_tunnel) or by display name."""
    k = _norm(key).replace(" ", "_").replace("-", "_")
    if k in PRESETS:
        return PRESETS[k]
    for p in PRESETS.values():
        if _norm(p.name).replace(" ", "_").replace("-", "_") == k:
            return p
    raise KeyError("unknown room geometry preset %r" % (key,))


def geometry_from_tags(tags: Optional[Dict[str, object]], default: RoomGeometry = OPEN_PLAZA) -> RoomGeometry:
    """Build a RoomGeometry from room attributes.

    Missing keys fall back to default, so rooms that have not been tagged
    yet behave like an open plaza. An explicit ceiling_m of None means open
    sky and is kept as None.
    """
    tags = tags or {}
    raw_ceiling = tags.get("ceiling_m", default.ceiling_m)
    return RoomGeometry(
        width_m=float(tags.get("width_m", default.width_m)),
        ceiling_m=None if raw_ceiling is None else float(raw_ceiling),
        enclosure=str(tags.get("enclosure", default.enclosure)),
        sound_mask=str(tags.get("sound_mask", default.sound_mask)),
        sight_mask=str(tags.get("sight_mask", default.sight_mask)),
        name=str(tags.get("name", default.name)),
    )


# ---------------------------------------------------------------------------
# Weapon and skill geometry rules
# ---------------------------------------------------------------------------

def classify_attack(skill: Optional[str] = None, weapon: Optional[str] = None) -> str:
    """Return wide_arc, piercing_ranged, explosive or normal.

    The skill is checked first, then the weapon, so a whirlwind swung with
    a dagger still counts as a wide arc.
    """
    s, w = _norm(skill), _norm(weapon)
    if s in EXPLOSIVE_SPELLS:
        return "explosive"
    if s in WIDE_ARC_SKILLS or w in WIDE_ARC_WEAPONS:
        return "wide_arc"
    if s in PIERCING_RANGED or w in PIERCING_RANGED:
        return "piercing_ranged"
    return "normal"


@dataclass
class GeometryResult:
    """Outcome of checking one attack against a room's geometry."""

    category: str
    allowed: bool = True
    blocked: bool = False
    penalized: bool = False
    damage_multiplier: float = 1.0
    accuracy_bonus: float = 0.0
    crit_bonus: float = 0.0
    backblast: bool = False
    backblast_fraction: float = 0.0
    backblast_hits: List[str] = field(default_factory=list)
    message: str = ""


def _ceiling_below(room: RoomGeometry, limit_m: float) -> bool:
    """True when the ceiling is lower than limit_m. Open sky (None) never is."""
    ceiling = room.ceiling_m
    if ceiling is None:
        return False
    return float(ceiling) < limit_m


def _wide_arc_message(room: RoomGeometry, blocked: bool, label: str) -> str:
    tight_ceiling = _ceiling_below(room, WIDE_ARC_MIN_CEILING_M)
    tight_width = room.width_m < WIDE_ARC_MIN_WIDTH_M
    if room.enclosure == "tunnel":
        place = "The tunnel"
    elif room.enclosure == "enclosed":
        place = "The passage"
    else:
        place = "The space"
    if blocked:
        if tight_width and tight_ceiling:
            return ("%s is barely %.1f m wide and the ceiling hangs only %.1f m overhead. "
                    "Your %s slams into stone before the arc can begin, showering grit and "
                    "sparks, and the blow dies against the wall.") % (place, room.width_m, room.ceiling_m, label)
        if tight_ceiling:
            return ("The ceiling presses down at %.1f m. Your %s cracks against the stone "
                    "overhead and the swing collapses before it can reach anyone.") % (room.ceiling_m, label)
        return ("%s narrows to %.1f m. Your %s scrapes along the stone on both sides with a "
                "shriek of steel, and the swing jams uselessly against the walls.") % (place, room.width_m, label)
    if tight_width and tight_ceiling:
        return ("There is too little room here (%.1f m wide, %.1f m high). Your %s grates "
                "against stone and loses most of its force.") % (room.width_m, room.ceiling_m, label)
    if tight_ceiling:
        return ("The low ceiling (%.1f m) catches your %s mid swing. Stone chips rain down "
                "and the blow lands weak and awkward.") % (room.ceiling_m, label)
    return ("The walls close in to %.1f m. Your %s scrapes stone on the backswing, "
            "and only half the force reaches your foe.") % (room.width_m, label)


def _join_names(names: Sequence[str]) -> str:
    names = list(names)
    if not names:
        return "no one"
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " and " + names[-1]


def resolve_geometry(
    room: RoomGeometry,
    skill: Optional[str] = None,
    weapon: Optional[str] = None,
    caster: str = "you",
    allies: Sequence[str] = (),
    warded: Iterable[str] = (),
) -> GeometryResult:
    """Check a skill or weapon against a room's geometry.

    * Wide arc attacks are blocked below 1.0 m width or 1.8 m ceiling, and
      penalized (half damage) below 2.0 m width or 2.2 m ceiling.
    * Piercing and ranged attacks gain accuracy and crit bonuses at or
      below 1.5 m width (stronger in tunnels).
    * Explosive area spells in enclosed or tunnel rooms trigger Enclosed
      Backblast against the caster and allies, unless warded.

    allies are names of party members in the room. warded lists names
    protected by a ward (the caster may be listed too).
    """
    category = classify_attack(skill, weapon)
    label = _norm(skill) or _norm(weapon) or "attack"
    result = GeometryResult(category=category)

    if category == "wide_arc":
        too_narrow = room.width_m < WIDE_ARC_MIN_WIDTH_M
        too_low = _ceiling_below(room, WIDE_ARC_MIN_CEILING_M)
        if too_narrow or too_low:
            blocked = room.width_m < WIDE_ARC_BLOCK_WIDTH_M or _ceiling_below(room, WIDE_ARC_BLOCK_CEILING_M)
            result.penalized = not blocked
            result.blocked = blocked
            result.allowed = not blocked
            result.damage_multiplier = 0.0 if blocked else WIDE_ARC_PENALTY_MULTIPLIER
            result.message = _wide_arc_message(room, blocked, label)
        else:
            result.message = "You have room to swing freely."
        return result

    if category == "piercing_ranged":
        if room.is_narrow:
            if room.enclosure == "tunnel":
                result.accuracy_bonus = TUNNEL_ACCURACY_BONUS
                result.crit_bonus = TUNNEL_CRIT_BONUS
            else:
                result.accuracy_bonus = NARROW_ACCURACY_BONUS
                result.crit_bonus = NARROW_CRIT_BONUS
            result.message = ("The %.1f m choke leaves your foe nowhere to dodge. "
                              "Your %s finds the line straight and true.") % (room.width_m, label)
        else:
            result.message = "Your %s has room to miss, as always." % label
        return result

    if category == "explosive":
        if room.is_confined_blast_space:
            frac = BACKBLAST_FRACTION[room.enclosure]
            protected = {_norm(n) for n in warded}
            victims = [caster] + [a for a in allies if _norm(a) != _norm(caster)]
            hit = [v for v in victims if _norm(v) not in protected]
            result.backblast = True
            result.backblast_fraction = frac
            result.backblast_hits = hit
            where = "tunnel" if room.enclosure == "tunnel" else "chamber"
            if hit:
                result.message = ("ENCLOSED BACKBLAST! Your %s bursts in the cramped %s and the blast "
                                  "rebounds off the walls and ceiling, roaring back over %s.") % (
                    label, where, _join_names(hit))
            else:
                result.message = ("Your %s bursts in the cramped %s and the blast rebounds off the "
                                  "walls, but the wards hold and turn the returning fire aside.") % (label, where)
        else:
            result.message = "Your %s blooms outward and spends itself in open air." % label
        return result

    result.message = "The room does not hinder this attack."
    return result


def backblast_damage(base_damage: float, result: GeometryResult) -> float:
    """Damage each backblast victim takes, rounded to a whole number."""
    if not result.backblast:
        return 0.0
    return float(round(base_damage * result.backblast_fraction))


# ---------------------------------------------------------------------------
# Sensory combat masking
# ---------------------------------------------------------------------------

SOUND_DESCRIPTIONS: Dict[str, str] = {
    "quiet": "The air is still enough to hear a footfall.",
    "surf_roar": "The surf roars against the shore, swallowing every smaller sound.",
    "thunderstorm": "Thunder rolls and rain drums down, drowning out footsteps.",
    "screams": "Screams echo from nearby, and nothing quieter can be heard.",
    "market_din": "The market din of hawkers, carts and crowds covers every footstep.",
}

SIGHT_DESCRIPTIONS: Dict[str, str] = {
    "clear": "You can see clearly.",
    "fog": "Thick fog hangs in the air, blurring every shape.",
    "smoke": "Smoke curls through the room, stinging your eyes.",
    "darkness": "Darkness fills the room. Shapes are only guesses.",
    "blinding_spray": "Blinding spray lashes across your vision.",
}

# Which sight masks each counter can pierce.
SIGHT_COUNTERS: Dict[str, frozenset] = {
    "echolocation": frozenset({"fog", "smoke", "darkness", "blinding_spray"}),
    "tremorsense": frozenset({"fog", "smoke", "darkness", "blinding_spray"}),
    "true_sight": frozenset({"fog", "smoke", "darkness", "blinding_spray"}),
    "flare": frozenset({"darkness", "smoke"}),
    "gust_of_wind": frozenset({"fog", "smoke", "blinding_spray"}),
    "torch": frozenset({"darkness"}),
    "lantern": frozenset({"darkness"}),
    "arcane_light": frozenset({"darkness"}),
}

# Counters that rely on hearing and so fail while sound is masked.
HEARING_COUNTERS = frozenset({"echolocation"})

# Accuracy penalty for ranged attacks under each sight mask.
SIGHT_RANGED_PENALTY: Dict[str, float] = {
    "clear": 0.0,
    "fog": 0.20,
    "smoke": 0.25,
    "darkness": 0.35,
    "blinding_spray": 0.30,
}


def normalize_counter(name: str) -> str:
    """Normalize counter names such as 'Gust of Wind' to 'gust_of_wind'."""
    return _norm(name).replace(" ", "_").replace("-", "_")


def sound_masked(room: RoomGeometry) -> bool:
    """True when noise drowns footsteps and entry sounds."""
    return room.sound_mask != "quiet"


def sight_masked(room: RoomGeometry) -> bool:
    """True when something impairs vision in the room."""
    return room.sight_mask != "clear"


def effective_counters(room: RoomGeometry, counters: Iterable[str] = ()) -> List[str]:
    """Counters from the given list that actually pierce this room's sight mask."""
    out: List[str] = []
    for c in counters:
        key = normalize_counter(c)
        masks = SIGHT_COUNTERS.get(key)
        if not masks or room.sight_mask not in masks:
            continue
        if key in HEARING_COUNTERS and sound_masked(room):
            continue
        out.append(key)
    return out


def sight_revealed(room: RoomGeometry, counters: Iterable[str] = ()) -> bool:
    """True when occupants can be seen: sight is clear, or a counter works."""
    return (not sight_masked(room)) or bool(effective_counters(room, counters))


@dataclass
class ArrivalResult:
    """What an observer notices when someone (or something) enters the room."""

    heard: bool
    seen: bool
    detected: bool
    silent: bool
    message: str


def arrival_perception(
    room: RoomGeometry,
    observer_counters: Iterable[str] = (),
    arrival_is_stealthy: bool = False,
    arriver: str = "Someone",
) -> ArrivalResult:
    """Decide whether an arrival is noticed.

    Sound: a normal arrival is heard unless the room is sound masked. A
    stealthy arrival (sneaking player or ambush monster) is never heard.

    Sight: an arrival is seen only if sight is revealed (clear, or a
    working counter). Under a sound mask, stealthy approaches and ambush
    monsters therefore enter silently unless spotted visually.
    """
    counters = list(observer_counters)
    heard = (not arrival_is_stealthy) and (not sound_masked(room))
    seen = sight_revealed(room, counters)
    detected = heard or seen
    silent = not heard
    if detected and seen and heard:
        msg = "%s enters, and you both see and hear the arrival." % arriver
    elif detected and seen:
        if arrival_is_stealthy:
            msg = "%s slips in without a sound, but you catch the movement." % arriver
        else:
            msg = "%s enters. %s You see the arrival, though you hear nothing." % (
                arriver, SOUND_DESCRIPTIONS[room.sound_mask])
    elif detected and heard:
        desc = SIGHT_DESCRIPTIONS[room.sight_mask]
        msg = "%s enters. You hear footsteps, but %s" % (arriver, desc[0].lower() + desc[1:])
    else:
        if sound_masked(room) and sight_masked(room):
            msg = "%s %s Something may have entered, but you neither hear nor see it." % (
                SOUND_DESCRIPTIONS[room.sound_mask], SIGHT_DESCRIPTIONS[room.sight_mask])
        elif sight_masked(room):
            msg = "%s Something moves unseen." % SIGHT_DESCRIPTIONS[room.sight_mask]
        else:
            msg = "%s moves in silence." % arriver
    return ArrivalResult(heard=heard, seen=seen, detected=detected, silent=silent, message=msg)


def footsteps_audible(room: RoomGeometry, mover_is_stealthy: bool = False) -> bool:
    """Whether footsteps or room entry sounds can be heard."""
    return (not mover_is_stealthy) and (not sound_masked(room))


def verbal_cues_audible(room: RoomGeometry) -> bool:
    """Whether a caster's chant or a shout carries across the room."""
    return not sound_masked(room)


def visible_occupants(
    room: RoomGeometry,
    occupants: Sequence[str],
    observer_counters: Iterable[str] = (),
    observer: Optional[str] = None,
) -> List[str]:
    """Occupants the observer can perceive.

    Hidden when sight is masked and no counter works. The observer always
    perceives themselves.
    """
    if sight_revealed(room, observer_counters):
        return list(occupants)
    if observer is not None and observer in occupants:
        return [observer]
    return []


@dataclass
class RangedAim:
    """Ranged targeting modifiers under the current sight mask."""

    impaired: bool
    accuracy_penalty: float
    countered_by: List[str]
    message: str


def ranged_targeting(room: RoomGeometry, observer_counters: Iterable[str] = ()) -> RangedAim:
    """Accuracy penalty for bows, crossbows and aimed spells under poor sight."""
    if not sight_masked(room):
        return RangedAim(False, 0.0, [], "Your target stands clear in view.")
    working = effective_counters(room, observer_counters)
    if working:
        return RangedAim(
            False, 0.0, working,
            "Your %s cuts through the gloom and your target is revealed." % working[0].replace("_", " "),
        )
    penalty = SIGHT_RANGED_PENALTY[room.sight_mask]
    return RangedAim(
        True, penalty, [],
        "%s Your shot goes wide more often than it should." % SIGHT_DESCRIPTIONS[room.sight_mask],
    )


def room_sense_lines(room: RoomGeometry) -> List[str]:
    """Short sensory lines a room can append to its description."""
    lines = []
    if sound_masked(room):
        lines.append(SOUND_DESCRIPTIONS[room.sound_mask])
    if sight_masked(room):
        lines.append(SIGHT_DESCRIPTIONS[room.sight_mask])
    return lines


# ---------------------------------------------------------------------------
# Evennia room integration helpers
# ---------------------------------------------------------------------------

_ENCLOSURE_ALIASES = {
    "open": "open",
    "semi_enclosed": "semi_enclosed",
    "semi-enclosed": "semi_enclosed",
    "enclosed": "enclosed",
    "tight": "enclosed",
    "confined": "tunnel",
    "tunnel": "tunnel",
}


def geometry_from_room(room) -> Optional[RoomGeometry]:
    """Build a RoomGeometry from an Evennia room's db attributes, or None if untagged."""
    if room is None:
        return None
    db = getattr(room, "db", None)
    if db is None:
        return None
    width_m = getattr(db, "width_m", None)
    ceiling_m = getattr(db, "ceiling_m", None)
    raw_enc = getattr(db, "enclosure", None)
    sound_mask = getattr(db, "sound_mask", None)
    sight_mask = getattr(db, "sight_mask", None)
    open_sky_tag = getattr(db, "open_sky", None)
    if all(v is None for v in (width_m, ceiling_m, raw_enc, sound_mask, sight_mask)) and not open_sky_tag:
        return None
    enc = _ENCLOSURE_ALIASES.get(str(raw_enc or "open").strip().lower(), "open")
    if width_m is not None and float(width_m) <= 1.0 and enc == "enclosed":
        enc = "tunnel"
    if ceiling_m is None and enc == "open":
        # Outdoor room with no ceiling: open sky.
        ceiling_val = None
    elif ceiling_m is None:
        ceiling_val = OPEN_PLAZA.ceiling_m
    else:
        ceiling_val = float(ceiling_m)
    tags = {
        "width_m": float(width_m) if width_m is not None else OPEN_PLAZA.width_m,
        "ceiling_m": ceiling_val,
        "enclosure": enc,
        "sound_mask": str(sound_mask or "quiet").strip().lower(),
        "sight_mask": str(sight_mask or "clear").strip().lower(),
        "name": getattr(room, "key", "") or "room",
    }
    if tags["sound_mask"] not in SOUND_MASKS:
        tags["sound_mask"] = "quiet"
    if tags["sight_mask"] not in SIGHT_MASKS:
        tags["sight_mask"] = "clear"
    return geometry_from_tags(tags)


def room_geometry_hint(room) -> List[str]:
    """Return subtle look-command lines for tight spaces or active sensory masks."""
    if room is None:
        return []
    db = getattr(room, "db", None)
    if db is None:
        return []
    raw_enc = str(getattr(db, "enclosure", "") or "").strip().lower()
    sound_mask = str(getattr(db, "sound_mask", "") or "").strip().lower()
    sight_mask = str(getattr(db, "sight_mask", "") or "").strip().lower()
    has_tight = raw_enc in ("tunnel", "enclosed", "tight", "confined")
    has_sound = sound_mask not in ("", "quiet")
    has_sight = sight_mask not in ("", "clear")
    if not (has_tight or has_sound or has_sight):
        return []
    geom = geometry_from_room(room)
    if geom is None:
        return []
    lines = []
    if has_tight:
        if geom.ceiling_m is None:
            lines.append("|x[Space: %s, %.1f m wide, open sky]|n" % (raw_enc, geom.width_m))
        else:
            lines.append(
                "|x[Space: %s, %.1f m wide, %.1f m ceiling]|n"
                % (raw_enc, geom.width_m, geom.ceiling_m)
            )
    for sline in room_sense_lines(geom):
        lines.append("|c%s|n" % sline)
    return lines
