"""HOLM combat depth: three-band range, volatile upkeep, and consequences.

Sebastian (27 Dec 2026): newer players lean on Stable skills, while players
who chase peak damage pick Volatile skills that demand reading distance,
timing, and upkeep. A Volatile skill only pays out when the player holds its
sweet-spot range band and keeps its secondary resource charged. When that
upkeep is neglected, the skill can whiff, backfire on the caster, or splash
across the room. Stable skills stay reliable in every band and never
backfire or splash, so a player who wants to play shielded (or half idle)
simply picks Stable.

Sebastian design update (27 Dec 2026): a neglected volatile misfire in a
wilderness or dungeon combat room can hit ANYONE in the room, party members
and strangers who wandered in while a volatile caster is running hot. Safe
town sanctuary rooms block volatile casts entirely, so AFK newbies in town
are never blown up.

Pure Python. No Evennia runtime imports are required.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

MUD_WIDTH: int = 78


# ===========================================================================
# 1. Three-band combat distance
# ===========================================================================


class RangeBand(str, Enum):
    """The three combat distance bands."""

    CLOSE = "close"
    MID = "mid"
    FAR = "far"


BAND_ORDER: Tuple[RangeBand, ...] = (RangeBand.CLOSE, RangeBand.MID, RangeBand.FAR)

# Metric flavor for each band.
BAND_FLAVOR: Dict[RangeBand, Dict[str, Any]] = {
    RangeBand.CLOSE: {"min_m": 1, "max_m": 2, "prose": "within arm's reach, 1 to 2 m"},
    RangeBand.MID: {"min_m": 3, "max_m": 7, "prose": "a few strides apart, 3 to 7 m"},
    RangeBand.FAR: {"min_m": 8, "max_m": 20, "prose": "across the chamber, 8 to 20 m"},
}


def normalize_band(band: Union[RangeBand, str]) -> RangeBand:
    """Accept a RangeBand or a string like 'close' and return a RangeBand."""
    if isinstance(band, RangeBand):
        return band
    key = str(band).strip().lower()
    for b in BAND_ORDER:
        if b.value == key:
            return b
    raise ValueError(f"Unknown range band: {band}")


def band_distance_m(band: Union[RangeBand, str]) -> Tuple[int, int]:
    """Return the (min, max) distance in metres for a band."""
    info = BAND_FLAVOR[normalize_band(band)]
    return int(info["min_m"]), int(info["max_m"])


def describe_band(band: Union[RangeBand, str]) -> str:
    """Short MUD prose for the current distance."""
    b = normalize_band(band)
    return f"You are at {b.value} range ({BAND_FLAVOR[b]['prose']})."


def band_gap(a: Union[RangeBand, str], b: Union[RangeBand, str]) -> int:
    """Number of bands between two bands (0, 1, or 2)."""
    return abs(BAND_ORDER.index(normalize_band(a)) - BAND_ORDER.index(normalize_band(b)))


@dataclass
class CombatDistance:
    """Relative distance between a player and the foe they are fighting."""

    band: RangeBand = RangeBand.MID
    steady: bool = False
    foe_name: str = "the beast"

    def __post_init__(self) -> None:
        self.band = normalize_band(self.band)


def advance(distance: CombatDistance) -> str:
    """Footwork: move one band closer to the foe."""
    idx = BAND_ORDER.index(distance.band)
    distance.steady = False
    if idx == 0:
        return f"You are already pressed in close to {distance.foe_name}; there is no closer ground."
    distance.band = BAND_ORDER[idx - 1]
    return f"You step in toward {distance.foe_name}. {describe_band(distance.band)}"


def stepback(distance: CombatDistance) -> str:
    """Footwork: move one band further from the foe."""
    idx = BAND_ORDER.index(distance.band)
    distance.steady = False
    if idx == len(BAND_ORDER) - 1:
        return f"You are already as far from {distance.foe_name} as the fight allows."
    distance.band = BAND_ORDER[idx + 1]
    return f"You give ground from {distance.foe_name}. {describe_band(distance.band)}"


def hold(distance: CombatDistance) -> str:
    """Footwork: steady the stance. The next monster shift is resisted once."""
    distance.steady = True
    return f"You plant your feet and hold your ground. {describe_band(distance.band)}"


class MonsterIntent(str, Enum):
    """What a beast is trying to do with the distance."""

    LUNGE = "lunge"
    CIRCLE = "circle"
    STALK = "stalk"
    RETREAT = "retreat"


# Per-archetype weights for (lunge, circle, stalk or retreat).
MONSTER_RANGE_PROFILES: Dict[str, Tuple[float, float, float]] = {
    "beast": (0.45, 0.35, 0.20),
    "brute": (0.65, 0.25, 0.10),
    "skirmisher": (0.30, 0.40, 0.30),
    "caster": (0.10, 0.30, 0.60),
    "boss": (0.35, 0.30, 0.35),
}


@dataclass
class MonsterRangeAI:
    """Beasts actively change the distance, so range-sensitive skills need reading."""

    archetype: str = "beast"
    name: str = "the beast"
    last_intent: Optional[MonsterIntent] = None
    shifts: int = 0

    def choose_intent(self, current: Union[RangeBand, str], rng: random.Random) -> MonsterIntent:
        """Pick an intent that changes the band, so the fight keeps moving."""
        band = normalize_band(current)
        lunge, circle, stalk = MONSTER_RANGE_PROFILES.get(
            self.archetype, MONSTER_RANGE_PROFILES["beast"])
        options: List[Tuple[MonsterIntent, float]] = []
        if band != RangeBand.CLOSE:
            options.append((MonsterIntent.LUNGE, lunge))
        if band != RangeBand.MID:
            options.append((MonsterIntent.CIRCLE, circle))
        if band != RangeBand.FAR:
            intent = MonsterIntent.RETREAT if band == RangeBand.MID else MonsterIntent.STALK
            options.append((intent, stalk))
        total = sum(w for _, w in options)
        roll = rng.random() * total
        for intent, w in options:
            roll -= w
            if roll <= 0:
                return intent
        return options[-1][0]

    @staticmethod
    def target_band(intent: MonsterIntent) -> RangeBand:
        if intent == MonsterIntent.LUNGE:
            return RangeBand.CLOSE
        if intent == MonsterIntent.CIRCLE:
            return RangeBand.MID
        return RangeBand.FAR

    def shift(self, distance: CombatDistance, rng: random.Random) -> Dict[str, Any]:
        """Move the fight one band toward the chosen intent.

        A player who used ``hold`` resists the first shift: the stance holds
        and the steady flag is spent.
        """
        before = distance.band
        intent = self.choose_intent(before, rng)
        self.last_intent = intent
        target = self.target_band(intent)
        verb = {
            MonsterIntent.LUNGE: "lunges in",
            MonsterIntent.CIRCLE: "circles back to striking distance",
            MonsterIntent.STALK: "stalks backward",
            MonsterIntent.RETREAT: "recoils and opens the gap",
        }[intent]
        foe = self.name[:1].upper() + self.name[1:]
        if distance.steady:
            distance.steady = False
            return {
                "intent": intent.value,
                "before": before.value,
                "after": before.value,
                "moved": False,
                "resisted": True,
                "message": f"{foe} {verb}, but your steady stance holds the distance.",
            }
        idx = BAND_ORDER.index(before)
        t_idx = BAND_ORDER.index(target)
        if t_idx > idx:
            distance.band = BAND_ORDER[idx + 1]
        elif t_idx < idx:
            distance.band = BAND_ORDER[idx - 1]
        moved = distance.band != before
        if moved:
            self.shifts += 1
        return {
            "intent": intent.value,
            "before": before.value,
            "after": distance.band.value,
            "moved": moved,
            "resisted": False,
            "message": f"{foe} {verb}. {describe_band(distance.band)}",
        }


# Range fit tuning.
VOLATILE_SWEET_MIN: float = 1.35
VOLATILE_SWEET_MAX: float = 1.60
VOLATILE_OFF_ONE: float = 0.55
VOLATILE_OFF_TWO: float = 0.35
STABLE_EXACT: float = 1.00
STABLE_OFF_ONE: float = 0.95
STABLE_OFF_TWO: float = 0.90
VOLATILE_WHIFF_ONE: float = 0.25
VOLATILE_WHIFF_TWO: float = 0.50


def evaluate_range_fit(
    ability_preferred_band: Union[RangeBand, str],
    current_band: Union[RangeBand, str],
    is_volatile: bool,
    charge_ratio: float = 0.5,
) -> Dict[str, Any]:
    """Score how well the current distance suits an ability.

    Volatile skills surge from 1.35x (barely charged) to 1.6x (fully charged)
    in their exact band, and drop to 0.55x one band off or 0.35x two bands
    off, with a real whiff risk. Stable skills stay reliable everywhere.
    """
    preferred = normalize_band(ability_preferred_band)
    current = normalize_band(current_band)
    gap = band_gap(preferred, current)
    ratio = max(0.0, min(1.0, float(charge_ratio)))
    if is_volatile:
        if gap == 0:
            mult = VOLATILE_SWEET_MIN + (VOLATILE_SWEET_MAX - VOLATILE_SWEET_MIN) * ratio
            whiff = 0.0
        elif gap == 1:
            mult, whiff = VOLATILE_OFF_ONE, VOLATILE_WHIFF_ONE
        else:
            mult, whiff = VOLATILE_OFF_TWO, VOLATILE_WHIFF_TWO
    else:
        mult = (STABLE_EXACT, STABLE_OFF_ONE, STABLE_OFF_TWO)[gap]
        whiff = 0.0
    if gap == 0:
        note = f"You are at the perfect {preferred.value} distance."
    else:
        note = (f"You are at {current.value} range, but this skill wants "
                f"{preferred.value} range.")
    return {
        "preferred": preferred.value,
        "current": current.value,
        "bands_off": gap,
        "sweet_spot": gap == 0,
        "multiplier": round(mult, 4),
        "whiff_risk": whiff,
        "message": note,
    }


# ===========================================================================
# 2. Secondary volatile resource upkeep
# ===========================================================================


@dataclass(frozen=True)
class VolatileResourceSpec:
    """Guild-specific secondary volatile resource definition."""

    guild: str
    resource: str
    label: str
    refill_commands: Tuple[str, ...]
    flicker_chance: float
    dropout_chance: float
    decay_per_round: float
    refill_amount: float
    mana_cost: float = 0.0


VOLATILE_RESOURCE_SPECS: Dict[str, VolatileResourceSpec] = {
    "void_evoker": VolatileResourceSpec(
        "void_evoker", "void_charge", "Void Charge",
        ("channel_void", "stabilize_crystal"), 0.22, 0.10, 6.0, 45.0, 12.0),
    "knight": VolatileResourceSpec(
        "knight", "battle_momentum", "Battle Momentum",
        ("brace",), 0.12, 0.05, 10.0, 35.0),
    "fighter": VolatileResourceSpec(
        "fighter", "battle_momentum", "Battle Momentum",
        ("brace",), 0.12, 0.05, 10.0, 35.0),
    "rogue": VolatileResourceSpec(
        "rogue", "shadow_rhythm", "Shadow Rhythm",
        ("shift_guard",), 0.15, 0.06, 8.0, 40.0),
    "martial_artist": VolatileResourceSpec(
        "martial_artist", "shadow_rhythm", "Shadow Rhythm",
        ("shift_guard",), 0.15, 0.06, 8.0, 40.0),
    "psychic": VolatileResourceSpec(
        "psychic", "mental_polarity", "Mental Polarity",
        ("attune",), 0.18, 0.08, 5.0, 40.0),
    "evoker": VolatileResourceSpec(
        "evoker", "elemental_surge", "Elemental Surge",
        ("attune",), 0.16, 0.07, 6.0, 40.0, 8.0),
    "healer": VolatileResourceSpec(
        "healer", "grace_focus", "Grace Focus",
        ("attune",), 0.12, 0.05, 6.0, 40.0, 8.0),
    "ranger": VolatileResourceSpec(
        "ranger", "hunter_focus", "Hunter Focus",
        ("attune",), 0.12, 0.05, 6.0, 40.0),
}

GUILD_ALIASES: Dict[str, str] = {
    "evoker of the void": "void_evoker",
    "evoker_of_the_void": "void_evoker",
    "void": "void_evoker",
    "void evoker": "void_evoker",
    "martial artist": "martial_artist",
}

POLARITIES: Tuple[str, ...] = ("push", "pull")

RESOURCE_MAX: float = 100.0
CHARGED_THRESHOLD: float = 30.0


def normalize_guild(guild: str) -> str:
    key = str(guild).strip().lower().replace("-", "_")
    key = GUILD_ALIASES.get(key, key)
    key = key.replace(" ", "_")
    if key not in VOLATILE_RESOURCE_SPECS:
        raise ValueError(f"Unknown guild for volatile resource: {guild}")
    return key


@dataclass
class VolatileResourceState:
    """A player's secondary volatile resource during a fight."""

    guild: str
    charge: float = 100.0
    max_charge: float = RESOURCE_MAX
    crystal_stable: bool = True
    flickering: bool = False
    dropped_out: bool = False
    polarity: str = "push"
    target_polarity: str = "push"
    idle_rounds: int = 0
    mana: float = 100.0
    log: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.guild = normalize_guild(self.guild)

    @property
    def spec(self) -> VolatileResourceSpec:
        return VOLATILE_RESOURCE_SPECS[self.guild]

    @property
    def charge_ratio(self) -> float:
        if not self.max_charge:
            return 0.0
        return max(0.0, min(1.0, self.charge / self.max_charge))

    def is_maintained(self) -> bool:
        """True when the resource is charged, not dropped, and aligned."""
        if self.dropped_out or self.charge < CHARGED_THRESHOLD:
            return False
        if self.guild == "void_evoker" and not self.crystal_stable:
            return False
        if self.guild == "psychic" and self.polarity != self.target_polarity:
            return False
        return True

    def is_hot(self) -> bool:
        """A volatile caster is running hot while their resource is live."""
        return not self.dropped_out and self.charge > 0.0

    def warning(self) -> str:
        """Short warning text for party inspection, or 'steady'."""
        label = self.spec.label
        if self.dropped_out:
            return f"{label} DROPPED"
        if self.guild == "void_evoker" and not self.crystal_stable:
            return "Focus Crystal dark"
        if self.guild == "psychic" and self.polarity != self.target_polarity:
            return "polarity misaligned"
        if self.flickering:
            return f"{label} flickering"
        if self.charge < CHARGED_THRESHOLD:
            return f"{label} low"
        return "steady"


def new_volatile_state(guild: str, charge: float = 100.0) -> VolatileResourceState:
    """Create a fresh, fully charged volatile resource for a guild."""
    return VolatileResourceState(guild=guild, charge=charge)


def tick_volatile_upkeep(
    state: VolatileResourceState,
    rng: random.Random,
    acted: bool = False,
    boss_polarity: Optional[str] = None,
) -> Dict[str, Any]:
    """Advance the volatile resource one round, with unpredictable flicker.

    Returns a dict with ``event`` (steady, decay, flicker, dropout, shift) and
    clear MUD ``messages`` when the player needs to react.
    """
    spec = state.spec
    label = spec.label
    messages: List[str] = []
    event = "steady"

    if not acted:
        state.idle_rounds += 1
        state.charge = max(0.0, state.charge - spec.decay_per_round)
        if state.charge < CHARGED_THRESHOLD and not state.dropped_out:
            event = "decay"
            messages.append(
                f"Your {label} is fading ({int(state.charge)} of {int(state.max_charge)}). "
                f"Keep it up or it will fail.")
    else:
        state.idle_rounds = 0

    if state.guild == "psychic" and boss_polarity is not None:
        if boss_polarity not in POLARITIES:
            raise ValueError(f"Unknown polarity: {boss_polarity}")
        if boss_polarity != state.target_polarity:
            state.target_polarity = boss_polarity
            event = "shift"
            messages.append(
                f"The foe's resistance flips to {boss_polarity}. "
                f"Your Mental Polarity is out of tune; use attune.")

    if not state.dropped_out:
        roll = rng.random()
        if roll < spec.dropout_chance:
            state.dropped_out = True
            state.flickering = False
            state.charge = 0.0
            event = "dropout"
            if state.guild == "void_evoker":
                state.crystal_stable = False
                messages.append(
                    "Your Focus Crystal gutters and goes dark. Void Charge is gone. "
                    "Use channel_void or stabilize_crystal now.")
            else:
                messages.append(
                    f"Your {label} collapses to nothing. Rebuild it with "
                    f"{spec.refill_commands[0]} before your next volatile skill.")
        elif roll < spec.dropout_chance + spec.flicker_chance:
            state.flickering = True
            state.charge = max(0.0, state.charge - 15.0)
            if event == "steady":
                event = "flicker"
            if state.guild == "void_evoker":
                messages.append(
                    "Your Focus Crystal flickers, and Void Charge stutters. Stabilize it soon.")
            else:
                messages.append(
                    f"Your {label} flickers and slips. Shore it up with {spec.refill_commands[0]}.")
        elif state.flickering and state.charge >= CHARGED_THRESHOLD:
            state.flickering = False

    if state.charge <= 0.0 and not state.dropped_out:
        state.dropped_out = True
        if state.guild == "void_evoker":
            state.crystal_stable = False
        event = "dropout"
        messages.append(
            f"Your {label} has run dry. Use {spec.refill_commands[0]} to bring it back.")

    state.log.extend(messages)
    return {
        "event": event,
        "charge": round(state.charge, 2),
        "dropped_out": state.dropped_out,
        "flickering": state.flickering,
        "maintained": state.is_maintained(),
        "messages": messages,
    }


def refill_volatile(
    state: VolatileResourceState,
    command: str = "",
    polarity: Optional[str] = None,
) -> Dict[str, Any]:
    """Fast refill: channel_void, stabilize_crystal, brace, shift_guard, attune."""
    spec = state.spec
    cmd = (command or spec.refill_commands[0]).strip().lower().replace(" ", "_")
    if cmd not in spec.refill_commands:
        return {"ok": False,
                "message": f"{spec.label} is not restored by {cmd}. Use {spec.refill_commands[0]}."}
    if spec.mana_cost:
        if state.mana < spec.mana_cost:
            return {"ok": False, "message": f"You lack the mana to restore your {spec.label}."}
        state.mana -= spec.mana_cost
    state.charge = min(state.max_charge, state.charge + spec.refill_amount)
    state.dropped_out = state.charge < CHARGED_THRESHOLD
    state.flickering = False
    state.idle_rounds = 0
    if state.guild == "void_evoker":
        state.crystal_stable = not state.dropped_out
        if cmd == "channel_void":
            msg = (f"You turn mana into Void Charge. Your Focus Crystal brightens "
                   f"({int(state.charge)} of {int(state.max_charge)}).")
        else:
            msg = (f"You steady your Focus Crystal. Void Charge holds at "
                   f"{int(state.charge)} of {int(state.max_charge)}.")
    elif state.guild == "psychic":
        if polarity is not None:
            if polarity not in POLARITIES:
                raise ValueError(f"Unknown polarity: {polarity}")
            state.polarity = polarity
        else:
            state.polarity = state.target_polarity
        msg = (f"You attune your mind to {state.polarity}. Mental Polarity sits at "
               f"{int(state.charge)} of {int(state.max_charge)}.")
    else:
        msg = f"You rebuild your {spec.label} ({int(state.charge)} of {int(state.max_charge)})."
    return {"ok": True, "charge": round(state.charge, 2),
            "maintained": state.is_maintained(), "message": msg}


def channel_void(state: VolatileResourceState) -> Dict[str, Any]:
    """Void Evoker: convert mana into Void Charge."""
    return refill_volatile(state, "channel_void")


def stabilize_crystal(state: VolatileResourceState) -> Dict[str, Any]:
    """Void Evoker: steady a flickering or dark Focus Crystal."""
    return refill_volatile(state, "stabilize_crystal")


def build_momentum(state: VolatileResourceState) -> Dict[str, Any]:
    """Knight or Fighter: a timed stance override builds Battle Momentum."""
    return refill_volatile(state, "brace")


# ===========================================================================
# 3. Consequence resolver
# ===========================================================================


class CastOutcome(str, Enum):
    CLEAN_HIT = "CLEAN_HIT"
    SWEET_SPOT_SURGE = "SWEET_SPOT_SURGE"
    WHIFF = "WHIFF"
    SELF_BACKFIRE = "SELF_BACKFIRE"
    ROOM_SPLASH_BACKFIRE = "ROOM_SPLASH_BACKFIRE"
    BLOCKED_SANCTUARY = "BLOCKED_SANCTUARY"
    ABORTED_BY_CAST_STOP = "ABORTED_BY_CAST_STOP"
    BERSERKER_ALLY_HIT = "BERSERKER_ALLY_HIT"


class CombatStyle(str, Enum):
    STABLE = "STABLE"
    VOLATILE = "VOLATILE"


@dataclass(frozen=True)
class DepthAbility:
    """An ability as seen by the combat depth layer."""

    key: str
    guild: str
    style: CombatStyle
    preferred_band: RangeBand
    base_damage: float
    name: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "preferred_band", normalize_band(self.preferred_band))
        if not isinstance(self.style, CombatStyle):
            object.__setattr__(self, "style", CombatStyle(str(self.style).upper()))


DEPTH_ABILITIES: Dict[str, DepthAbility] = {
    "firebolt": DepthAbility("firebolt", "evoker", CombatStyle.STABLE, RangeBand.FAR, 50.0, "Firebolt"),
    "void_lance": DepthAbility("void_lance", "void_evoker", CombatStyle.VOLATILE, RangeBand.FAR, 70.0, "Void Lance"),
    "void_nova": DepthAbility("void_nova", "void_evoker", CombatStyle.VOLATILE, RangeBand.MID, 75.0, "Void Nova"),
    "steady_slash": DepthAbility("steady_slash", "knight", CombatStyle.STABLE, RangeBand.CLOSE, 50.0, "Steady Slash"),
    "telegraph_riposte": DepthAbility("telegraph_riposte", "knight", CombatStyle.VOLATILE, RangeBand.CLOSE, 80.0, "Telegraph Riposte"),
    "measured_strike": DepthAbility("measured_strike", "fighter", CombatStyle.STABLE, RangeBand.CLOSE, 50.0, "Measured Strike"),
    "driving_lunge": DepthAbility("driving_lunge", "fighter", CombatStyle.VOLATILE, RangeBand.MID, 80.0, "Driving Lunge"),
    "quick_stab": DepthAbility("quick_stab", "rogue", CombatStyle.STABLE, RangeBand.CLOSE, 50.0, "Quick Stab"),
    "shadow_flurry": DepthAbility("shadow_flurry", "rogue", CombatStyle.VOLATILE, RangeBand.CLOSE, 72.0, "Shadow Flurry"),
    "palm_strike": DepthAbility("palm_strike", "martial_artist", CombatStyle.STABLE, RangeBand.CLOSE, 50.0, "Palm Strike"),
    "flowing_combo": DepthAbility("flowing_combo", "martial_artist", CombatStyle.VOLATILE, RangeBand.CLOSE, 72.0, "Flowing Combo"),
    "mind_lance": DepthAbility("mind_lance", "psychic", CombatStyle.STABLE, RangeBand.MID, 50.0, "Mind Lance"),
    "polarity_shatter": DepthAbility("polarity_shatter", "psychic", CombatStyle.VOLATILE, RangeBand.MID, 74.0, "Polarity Shatter"),
    "calm_smite": DepthAbility("calm_smite", "healer", CombatStyle.STABLE, RangeBand.MID, 50.0, "Calm Smite"),
    "steady_shot": DepthAbility("steady_shot", "ranger", CombatStyle.STABLE, RangeBand.FAR, 50.0, "Steady Shot"),
    "long_volley": DepthAbility("long_volley", "ranger", CombatStyle.VOLATILE, RangeBand.FAR, 76.0, "Long Volley"),
}


def normalize_style(style: Union[CombatStyle, str, bool]) -> CombatStyle:
    if isinstance(style, CombatStyle):
        return style
    if isinstance(style, bool):
        return CombatStyle.VOLATILE if style else CombatStyle.STABLE
    key = str(style).strip().upper()
    if key in ("VOLATILE", "VOLATILE_UPKEEP"):
        return CombatStyle.VOLATILE
    if key in ("STABLE", "PREDICTABLE"):
        return CombatStyle.STABLE
    raise ValueError(f"Unknown combat style: {style}")


# Neglected volatile consequence weights.
NEGLECT_WEIGHTS: Dict[str, float] = {"WHIFF": 0.40, "SELF_BACKFIRE": 0.30, "ROOM_SPLASH_BACKFIRE": 0.30}
BACKFIRE_FRACTION: float = 0.50
ROOM_SPLASH_FRACTION: float = 0.40


@dataclass
class PartyMember:
    """A member of the caster's party, with their stance for the loadout table."""

    member_id: str
    name: str = ""
    style: CombatStyle = CombatStyle.STABLE
    resource: Optional[VolatileResourceState] = None

    def __post_init__(self) -> None:
        self.style = normalize_style(self.style)
        if not self.name:
            self.name = self.member_id


def _ids(seq: Optional[Sequence[Any]]) -> List[str]:
    out: List[str] = []
    for m in seq or ():
        if isinstance(m, PartyMember):
            out.append(m.member_id)
        elif isinstance(m, dict):
            out.append(str(m.get("member_id") or m.get("id") or m.get("name")))
        else:
            out.append(str(m))
    return out


def room_splash_candidates(
    caster_id: str,
    party_member_ids: Optional[Sequence[Any]] = None,
    room_bystander_ids: Optional[Sequence[Any]] = None,
) -> List[str]:
    """Everyone else in the room: party members AND strangers, caster excluded."""
    seen: List[str] = []
    for i in _ids(party_member_ids) + _ids(room_bystander_ids):
        if i != caster_id and i not in seen:
            seen.append(i)
    return seen


def resolve_ability_cast(
    ability: Union[DepthAbility, str],
    current_band: Union[RangeBand, str] = RangeBand.MID,
    resource_state: Optional[VolatileResourceState] = None,
    rng: Optional[random.Random] = None,
    party_member_ids: Optional[Sequence[Any]] = None,
    room_bystander_ids: Optional[Sequence[Any]] = None,
    caster_id: str = "caster",
    blind_spam: bool = False,
    style: Optional[Union[CombatStyle, str]] = None,
    is_sanctuary: bool = False,
) -> Dict[str, Any]:
    """Resolve one ability use into damage, outcome, and MUD prose.

    Stable abilities always land a clean, predictable hit and never backfire
    or splash. They are allowed in sanctuary rooms.

    Volatile abilities surge when the resource is maintained and the player
    stands in the sweet-spot band. A neglected volatile cast (dropped
    resource, blind spam, or wrong band) rolls WHIFF, SELF_BACKFIRE, or
    ROOM_SPLASH_BACKFIRE. Room splash picks a random victim from everyone
    else in the room: party members and strangers alike.

    In a sanctuary room (safe town, is_sanctuary=True) volatile casts are
    blocked outright, so AFK newbies in town are never blown up.
    """
    rng = rng or random.Random()
    if isinstance(ability, str):
        if ability not in DEPTH_ABILITIES:
            raise ValueError(f"Unknown ability: {ability}")
        ability = DEPTH_ABILITIES[ability]
    cast_style = normalize_style(style) if style is not None else ability.style
    band = normalize_band(current_band)
    name = ability.name or ability.key

    result: Dict[str, Any] = {
        "ability": ability.key,
        "style": cast_style.value,
        "band": band.value,
        "target_damage": 0.0,
        "caster_damage": 0.0,
        "splash_damage": {},
        "hit_ids": [],
        "is_sanctuary": bool(is_sanctuary),
    }

    if cast_style == CombatStyle.STABLE:
        fit = evaluate_range_fit(ability.preferred_band, band, False)
        dmg = ability.base_damage * fit["multiplier"]
        result.update({
            "outcome": CastOutcome.CLEAN_HIT.value,
            "target_damage": round(dmg, 2),
            "multiplier": fit["multiplier"],
            "neglected": False,
            "message": f"Your {name} lands cleanly for {int(round(dmg))} damage.",
        })
        return result

    if is_sanctuary:
        result.update({
            "outcome": CastOutcome.BLOCKED_SANCTUARY.value,
            "multiplier": 0.0,
            "neglected": False,
            "message": (f"The peace of this sanctuary smothers your {name}. "
                        f"Volatile skills cannot be cast in a safe town."),
        })
        return result

    ratio = resource_state.charge_ratio if resource_state is not None else 0.0
    fit = evaluate_range_fit(ability.preferred_band, band, True, ratio)
    maintained = resource_state is not None and resource_state.is_maintained()
    neglected = blind_spam or not maintained or not fit["sweet_spot"]
    result["multiplier"] = fit["multiplier"]
    result["neglected"] = neglected

    if not neglected:
        outcome = CastOutcome.SWEET_SPOT_SURGE if ratio >= 0.75 else CastOutcome.CLEAN_HIT
        dmg = ability.base_damage * fit["multiplier"]
        if outcome == CastOutcome.SWEET_SPOT_SURGE:
            msg = f"Your {name} surges at the perfect {band.value} distance for {int(round(dmg))} damage!"
        else:
            msg = f"Your {name} strikes true at {band.value} range for {int(round(dmg))} damage."
        result.update({"outcome": outcome.value, "target_damage": round(dmg, 2), "message": msg})
        return result

    victims = room_splash_candidates(caster_id, party_member_ids, room_bystander_ids)
    weights = dict(NEGLECT_WEIGHTS)
    if not victims:
        weights["SELF_BACKFIRE"] += weights.pop("ROOM_SPLASH_BACKFIRE")
    total = sum(weights.values())
    roll = rng.random() * total
    chosen = "WHIFF"
    for key, w in weights.items():
        roll -= w
        if roll <= 0:
            chosen = key
            break
    if (chosen == "ROOM_SPLASH_BACKFIRE" and fit["bands_off"] > 0
            and rng.random() < fit["whiff_risk"] * 0.5):
        chosen = "WHIFF"

    reasons: List[str] = []
    if not maintained:
        reasons.append("your upkeep has slipped")
    if not fit["sweet_spot"]:
        reasons.append(f"you are at {band.value} range instead of {ability.preferred_band.value}")
    if blind_spam:
        reasons.append("you cast without reading the fight")
    reason = "; ".join(reasons) if reasons else "your timing is off"

    if chosen == "WHIFF":
        result.update({
            "outcome": CastOutcome.WHIFF.value,
            "message": f"Your {name} goes wide: {reason}.",
        })
    elif chosen == "SELF_BACKFIRE":
        dmg = ability.base_damage * BACKFIRE_FRACTION
        result.update({
            "outcome": CastOutcome.SELF_BACKFIRE.value,
            "caster_damage": round(dmg, 2),
            "hit_ids": [caster_id],
            "message": (f"Your {name} backfires because {reason}, and "
                        f"{int(round(dmg))} damage lashes back into you."),
        })
    else:
        victim = victims[rng.randrange(len(victims))]
        dmg = ability.base_damage * ROOM_SPLASH_FRACTION
        party_set = set(_ids(party_member_ids))
        result.update({
            "outcome": CastOutcome.ROOM_SPLASH_BACKFIRE.value,
            "splash_damage": {victim: round(dmg, 2)},
            "hit_ids": [victim],
            "splash_victim_is_party": victim in party_set,
            "message": (f"Your {name} bursts loose because {reason}, and {int(round(dmg))} "
                        f"damage crackles across the room into {victim}."),
        })
    return result


# ===========================================================================
# 4. Party loadout inspector and room-entry warning
# ===========================================================================


def _fit(text: str, width: int) -> str:
    text = str(text)
    if len(text) > width:
        return text[: max(0, width - 1)] + "."
    return text.ljust(width)


def format_party_loadout_status(members: Sequence[Any]) -> str:
    """78-character MUD table of each party member's stance and warnings."""
    w_name, w_stance, w_res = 20, 9, 20
    w_warn = MUD_WIDTH - (w_name + w_stance + w_res + 9)
    rule = "-" * MUD_WIDTH
    lines = [
        "Party loadout before the pull",
        rule,
        (f"{_fit('Member', w_name)} | {_fit('Stance', w_stance)} | "
         f"{_fit('Volatile resource', w_res)} | {_fit('Warning', w_warn)}"),
        rule,
    ]
    volatile_count = 0
    warn_count = 0
    for m in members:
        if isinstance(m, PartyMember):
            pm = m
        elif isinstance(m, dict):
            pm = PartyMember(
                member_id=str(m.get("member_id") or m.get("name")),
                name=str(m.get("name") or m.get("member_id")),
                style=m.get("style", "STABLE"),
                resource=m.get("resource"),
            )
        else:
            raise TypeError("Party members must be PartyMember or dict")
        res_text = "none"
        warn = "ready"
        if pm.style == CombatStyle.VOLATILE:
            volatile_count += 1
            if pm.resource is not None:
                res_text = (f"{pm.resource.spec.label} {int(pm.resource.charge)}"
                            f"/{int(pm.resource.max_charge)}")
                warn = pm.resource.warning()
            else:
                res_text = "untracked"
                warn = "check upkeep"
        if warn not in ("ready", "steady"):
            warn_count += 1
        lines.append(
            f"{_fit(pm.name, w_name)} | {_fit(pm.style.value, w_stance)} | "
            f"{_fit(res_text, w_res)} | {_fit(warn, w_warn)}"
        )
    lines.append(rule)
    if volatile_count:
        summary = (f"{volatile_count} volatile, {warn_count} need attention. "
                   f"Neglected volatile misfires splash the room.")
    else:
        summary = "All stable. Steady and predictable for a shielded pull."
    lines.append(summary if len(summary) <= MUD_WIDTH else summary[:MUD_WIDTH])
    return "\n".join(lines)


def stance_for_style(style: Union[CombatStyle, str]) -> str:
    """STABLE or VOLATILE label for a party flag."""
    return normalize_style(style).value


def format_volatile_room_warning(
    caster_name: str,
    resource_name: str,
    is_sanctuary: bool = False,
) -> str:
    """Room-entry warning shown to anyone stepping into a room with a hot volatile caster."""
    if is_sanctuary:
        return ""
    lines = [
        f"! WARNING: {caster_name} is running hot with {resource_name} crackling in the air.",
        "  Volatile power is loose here. A misfire can strike anyone in this room.",
        "  Step back out if you do not want to be caught in the splash.",
    ]
    return "\n".join(lines)


def room_entry_warning(
    occupants: Sequence[Any],
    is_sanctuary: bool = False,
) -> str:
    """Build entry warnings for every hot volatile occupant of a room.

    Each occupant may be a dict with name, style, and resource (a
    VolatileResourceState), or a PartyMember. Stable occupants never warn.
    """
    if is_sanctuary:
        return ""
    out: List[str] = []
    for o in occupants or ():
        if isinstance(o, PartyMember):
            style, nm, res = o.style, o.name, o.resource
        elif isinstance(o, dict):
            style = normalize_style(o.get("style", "STABLE"))
            nm = str(o.get("name") or o.get("member_id"))
            res = o.get("resource")
        else:
            continue
        if style != CombatStyle.VOLATILE:
            continue
        if res is not None and not res.is_hot():
            continue
        label = res.spec.label if res is not None else "volatile power"
        out.append(format_volatile_room_warning(nm, label))
    return "\n".join(out)


# ===========================================================================
# 5. Imminent Misfire & Berserker Target-Slip Counterplay (cs / cast stop)
# ===========================================================================

CAST_STOP_RECOVERY_COST: float = 8.0
DEFAULT_ABORT_WINDOW_SECONDS: float = 3.0
BERSERKER_ALLY_DAMAGE_FRACTION: float = 0.85
VALID_HAZARD_KINDS: Tuple[str, ...] = ("misfire", "berserker_slip")


@dataclass
class PendingVolatileHazard:
    """Brief telegraphed abort window before a misfire or berserker target-slip."""

    caster_id: str
    caster_name: str
    kind: str
    ability_key: str
    ability_name: str
    base_damage: float
    unintended_target: Optional[str] = None
    party_member_ids: Tuple[str, ...] = ()
    room_bystander_ids: Tuple[str, ...] = ()
    opened_at: float = 0.0
    window_seconds: float = DEFAULT_ABORT_WINDOW_SECONDS
    active: bool = True
    aborted: bool = False
    resolved: bool = False
    warning: str = ""


def _caster_identity(caster: Any) -> Tuple[str, str]:
    if isinstance(caster, dict):
        cid = str(caster.get("id") or caster.get("member_id") or caster.get("name") or "caster")
        cname = str(caster.get("name") or cid)
        return cid, cname
    if isinstance(caster, str):
        return caster, caster
    cid = str(getattr(caster, "member_id", None) or getattr(caster, "id", None) or getattr(caster, "key", None) or getattr(caster, "name", "caster"))
    cname = str(getattr(caster, "name", None) or getattr(caster, "key", None) or cid)
    return cid, cname


def _get_hazard(caster: Any) -> Optional[PendingVolatileHazard]:
    if isinstance(caster, PendingVolatileHazard):
        return caster
    if isinstance(caster, dict):
        h = caster.get("imminent_hazard")
        return h if isinstance(h, PendingVolatileHazard) else None
    h = getattr(caster, "imminent_hazard", None)
    return h if isinstance(h, PendingVolatileHazard) else None


def _set_hazard(caster: Any, hazard: Optional[PendingVolatileHazard]) -> None:
    if isinstance(caster, PendingVolatileHazard) or isinstance(caster, str):
        return
    if isinstance(caster, dict):
        caster["imminent_hazard"] = hazard
        return
    try:
        setattr(caster, "imminent_hazard", hazard)
    except Exception:
        pass


def trigger_imminent_hazard(
    caster: Any,
    kind: str = "misfire",
    unintended_target: Optional[str] = None,
    ability: Optional[Union[DepthAbility, str]] = None,
    base_damage: float = 70.0,
    party_member_ids: Optional[Sequence[Any]] = None,
    room_bystander_ids: Optional[Sequence[Any]] = None,
    now: Optional[float] = None,
    window_seconds: float = DEFAULT_ABORT_WINDOW_SECONDS,
) -> PendingVolatileHazard:
    """Open a telegraphed abort window for a volatile misfire or berserker slip.

    An attentive player who types 'cs' (cast stop) before resolution snaps out
    of the cast with zero ally or room splash damage. An AFK player or script
    who misses the window suffers the full consequence on resolve_imminent_hazard.
    """
    norm_kind = str(kind).strip().lower()
    if norm_kind not in VALID_HAZARD_KINDS:
        raise ValueError(f"Unknown hazard kind: {kind}")

    cid, cname = _caster_identity(caster)
    if isinstance(ability, DepthAbility):
        ab_key = ability.key
        ab_name = ability.name or ability.key
        dmg = float(ability.base_damage)
    elif isinstance(ability, str) and ability in DEPTH_ABILITIES:
        ab = DEPTH_ABILITIES[ability]
        ab_key = ab.key
        ab_name = ab.name or ab.key
        dmg = float(ab.base_damage)
    else:
        ab_key = str(ability or ("death_blow" if norm_kind == "berserker_slip" else "void_lance"))
        ab_name = ab_key.replace("_", " ").title()
        dmg = float(base_damage)

    target_label = str(unintended_target or "your healer") if norm_kind == "berserker_slip" else unintended_target
    if norm_kind == "berserker_slip":
        warning = (
            f"ALERT: Your berserker rage slips! Your {ab_name} is swinging "
            f"straight at {target_label}! Type 'cs' (cast stop) NOW to snap out of it!"
        )
    else:
        warning = (
            f"ALERT: Your {ab_name} is destabilizing and about to misfire into "
            f"the room! Type 'cs' (cast stop) NOW to abort!"
        )

    hazard = PendingVolatileHazard(
        caster_id=cid,
        caster_name=cname,
        kind=norm_kind,
        ability_key=ab_key,
        ability_name=ab_name,
        base_damage=dmg,
        unintended_target=target_label,
        party_member_ids=tuple(_ids(party_member_ids)),
        room_bystander_ids=tuple(_ids(room_bystander_ids)),
        opened_at=float(now) if now is not None else 0.0,
        window_seconds=max(0.5, float(window_seconds)),
        active=True,
        aborted=False,
        resolved=False,
        warning=warning,
    )
    _set_hazard(caster, hazard)
    return hazard


def cast_stop(
    caster: Any,
    now: Optional[float] = None,
    resource_state: Optional[VolatileResourceState] = None,
) -> Dict[str, Any]:
    """Snap out of an imminent volatile misfire or berserker target-slip ('cs')."""
    hazard = _get_hazard(caster)
    if hazard is None or not hazard.active or hazard.resolved:
        return {
            "aborted": False,
            "outcome": "NO_ACTIVE_HAZARD",
            "ally_damage": 0.0,
            "splash_damage": 0.0,
            "self_damage": 0.0,
            "recovery_cost": 0.0,
            "message": "Nothing is destabilizing right now. No cast to stop.",
        }

    if now is not None and hazard.opened_at > 0.0 and (float(now) - hazard.opened_at) > hazard.window_seconds:
        return {
            "aborted": False,
            "outcome": "WINDOW_EXPIRED",
            "kind": hazard.kind,
            "ally_damage": 0.0,
            "splash_damage": 0.0,
            "self_damage": 0.0,
            "recovery_cost": 0.0,
            "message": "Too late! The abort window already closed.",
        }

    hazard.active = False
    hazard.aborted = True
    hazard.resolved = True
    _set_hazard(caster, None)

    if resource_state is not None:
        resource_state.charge = max(0.0, round(resource_state.charge - CAST_STOP_RECOVERY_COST, 2))

    if hazard.kind == "berserker_slip":
        msg = (
            f"Cast stop! You wrench your weapon aside just in time, snapping out "
            f"of your berserker rage before {hazard.ability_name} hits {hazard.unintended_target}."
        )
    else:
        msg = (
            f"Cast stop! You ground the unstable surge of {hazard.ability_name} "
            f"before it can misfire across the room."
        )

    return {
        "aborted": True,
        "outcome": CastOutcome.ABORTED_BY_CAST_STOP,
        "kind": hazard.kind,
        "ability_key": hazard.ability_key,
        "ability_name": hazard.ability_name,
        "unintended_target": hazard.unintended_target,
        "ally_damage": 0.0,
        "splash_damage": 0.0,
        "self_damage": 0.0,
        "recovery_cost": CAST_STOP_RECOVERY_COST,
        "message": msg,
    }


cs = cast_stop


def resolve_imminent_hazard(
    caster: Any,
    rng: Optional[random.Random] = None,
    is_sanctuary: bool = False,
) -> Dict[str, Any]:
    """Resolve an unaborted imminent hazard when the player misses the 'cs' window."""
    hazard = _get_hazard(caster)
    if hazard is None:
        return {
            "resolved": False,
            "outcome": "NO_ACTIVE_HAZARD",
            "ally_damage": 0.0,
            "splash_damage": 0.0,
            "self_damage": 0.0,
            "target_hit": None,
            "message": "No pending hazard to resolve.",
        }

    if hazard.aborted or not hazard.active or hazard.resolved:
        return {
            "resolved": False,
            "outcome": CastOutcome.ABORTED_BY_CAST_STOP if hazard.aborted else "ALREADY_RESOLVED",
            "ally_damage": 0.0,
            "splash_damage": 0.0,
            "self_damage": 0.0,
            "target_hit": None,
            "message": "The hazard was already stopped.",
        }

    hazard.active = False
    hazard.resolved = True
    _set_hazard(caster, None)

    if is_sanctuary:
        return {
            "resolved": True,
            "outcome": CastOutcome.BLOCKED_SANCTUARY,
            "ally_damage": 0.0,
            "splash_damage": 0.0,
            "self_damage": 0.0,
            "target_hit": None,
            "message": "Sanctuary wards swallow the unstable surge before anyone is hurt.",
        }

    if hazard.kind == "berserker_slip":
        ally_dmg = round(hazard.base_damage * BERSERKER_ALLY_DAMAGE_FRACTION, 2)
        victim = hazard.unintended_target or "your healer"
        return {
            "resolved": True,
            "outcome": CastOutcome.BERSERKER_ALLY_HIT,
            "kind": hazard.kind,
            "ally_damage": ally_dmg,
            "splash_damage": ally_dmg,
            "self_damage": 0.0,
            "target_hit": victim,
            "message": (
                f"Missed cast stop! Blinded by berserker rage, your {hazard.ability_name} "
                f"crashes into {victim} for {ally_dmg:.0f} damage!"
            ),
        }

    rng = rng or random.Random()
    candidates = room_splash_candidates(
        hazard.caster_id,
        party_member_ids=hazard.party_member_ids,
        room_bystander_ids=hazard.room_bystander_ids,
    )
    if candidates:
        victim = rng.choice(candidates)
        splash = round(hazard.base_damage * ROOM_SPLASH_FRACTION, 2)
        return {
            "resolved": True,
            "outcome": CastOutcome.ROOM_SPLASH_BACKFIRE,
            "kind": hazard.kind,
            "ally_damage": splash if victim in hazard.party_member_ids else 0.0,
            "splash_damage": splash,
            "self_damage": 0.0,
            "target_hit": victim,
            "message": (
                f"Missed cast stop! Your unstable {hazard.ability_name} misfires "
                f"across the room and blasts {victim} for {splash:.0f} damage!"
            ),
        }

    backfire = round(hazard.base_damage * BACKFIRE_FRACTION, 2)
    return {
        "resolved": True,
        "outcome": CastOutcome.SELF_BACKFIRE,
        "kind": hazard.kind,
        "ally_damage": 0.0,
        "splash_damage": 0.0,
        "self_damage": backfire,
        "target_hit": hazard.caster_id,
        "message": (
            f"Missed cast stop! Your {hazard.ability_name} detonates in your own "
            f"hands for {backfire:.0f} damage!"
        ),
    }
