"""
The Last Night and Deterministic Submersion Transition Contract for HOLM.

The Last Night turns the final 15 minutes before the weekly 7-day Great
Submersion into a shared realm climax:
  * Weekly reset hour rotates by +8 hours each reboot so every time zone gets
    prime-time turns (and low-tide windows shift with it).
  * Water climbs 9 m per wave across room elevation tiers:
    seabed -> beaches/docks -> low streets -> hills -> towers/peaks/sky castles.
  * High-ground rooms host Summit Bonfires where survivors invoke
    name_deed(player, deed_text) to record one deed for the front page of the
    next unified Valenholm Chronicle (alongside the rhyming weekly verse).
  * A Tide-Risen Final Boss scales dynamically to the exact party size (1 to 15
    players) and average level of high-ground survivors.
  * Anyone caught by the rising water wakes safely in Hell (The Ashen
    Crossroads) with 0% XP penalty and hears every Summit Bonfire broadcast.

SubmersionContract executes deterministic, verifiable cleanup for all 7
transition edge cases (combat, dungeons, inventories + unused Moon-Silt wash,
ground loot, active quests, offline players, and seabed characters) and exposes
the 4-chapter weekly narrative rhythm without mandatory XP sprints.

Pure Python. Does not import Evennia or edit existing Wave 1-3 modules.
All heights are in meters (m) and weights in kilograms (kg).
"""

from __future__ import annotations

import copy
import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple


# ---------------------------------------------------------------- constants

LAST_NIGHT_DURATION_MINUTES = 15.0
# Canonical Three-Moon cycle is 176 hours (7 days and 8 hours) so 176 % 24 == 8,
# naturally shifting each Great Submersion +8 hours UTC (18:00 -> 02:00 -> 10:00 -> 18:00).
CYCLE_HOURS = 176.0
LAST_NIGHT_START_HOUR = 175.75

# Water climbs 9 m per wave across the 15-minute climax.
WAVE_RISE_M = 9.0
WAVE_INTERVAL_MINUTES = 3.0
MAX_WAVES = 5

# Weekly reset hour rotation (+8 hours per reboot mod 24 covers all time zones).
BASE_RESET_HOUR_UTC = 18
RESET_HOUR_SHIFT_PER_REBOOT = 8

# Safe destinations.
VALENHOLM_HIGH_PLAZA = "valenholm_high_plaza"
HELL_ASHEN_CROSSROADS = "hell_ashen_crossroads"

# Elevation tiers (meters above normal waterline) with explicit names and flood effects.
ELEVATION_TIERS: Tuple[Dict[str, Any], ...] = (
    {
        "key": "seabed",
        "label": "Exposed Seabed",
        "min_m": -10.0,
        "max_m": 0.0,
        "flood_wave": 0,
        "bonfire_safe": False,
        "effect_summary": "Submerged immediately at Wave 0; players are rescued to Hell with 0% XP penalty.",
    },
    {
        "key": "beaches_docks",
        "label": "Beaches and Docks",
        "min_m": 0.0,
        "max_m": 9.0,
        "flood_wave": 1,
        "bonfire_safe": False,
        "effect_summary": "First coastal surf at Wave 1 (9 m); slowed wading then submerged to Hell (0% XP penalty).",
    },
    {
        "key": "low_streets",
        "label": "Low Streets",
        "min_m": 9.0,
        "max_m": 18.0,
        "flood_wave": 2,
        "bonfire_safe": False,
        "effect_summary": "Floods at Wave 2 (18 m); ankle-deep slow and waist-deep stamina drain before submersion.",
    },
    {
        "key": "hills",
        "label": "Hills and Ridges",
        "min_m": 18.0,
        "max_m": 27.0,
        "flood_wave": 3,
        "bonfire_safe": False,
        "effect_summary": "Mid-ground refuge until Wave 3 (27 m); heavy surge combat penalty as water nears crest.",
    },
    {
        "key": "towers_peaks",
        "label": "Towers and Lower Peaks",
        "min_m": 27.0,
        "max_m": 36.0,
        "flood_wave": 4,
        "bonfire_safe": False,
        "effect_summary": "Upper refuge until Wave 4 (36 m); final staging climb toward Summit Bonfires.",
    },
    {
        "key": "sky_castles",
        "label": "High Peaks and Sky Castles",
        "min_m": 36.0,
        "max_m": 120.0,
        "flood_wave": 5,
        "bonfire_safe": True,
        "effect_summary": "Summit Bonfire and Chronicle safe zone; hosts the Tide-Risen Final Boss showdown.",
    },
)

# Depth-relative flood band effects during The Last Night climbing flood.
FLOOD_BAND_EFFECTS: Dict[str, Dict[str, Any]] = {
    "summit_safe": {
        "band": "summit_safe",
        "name": "Summit Bonfire Safe Zone",
        "movement_mult": 1.0,
        "stamina_drain_per_round": 0,
        "combat_penalty_pct": 0,
        "rescue_to_hell": False,
        "xp_penalty_pct": 0,
        "bonfire_safe": True,
        "effect": "Dry summit ground; Summit Bonfire active for Chronicle deeds and Final Boss battle.",
    },
    "dry_ground": {
        "band": "dry_ground",
        "name": "Dry Ground",
        "movement_mult": 1.0,
        "stamina_drain_per_round": 0,
        "combat_penalty_pct": 0,
        "rescue_to_hell": False,
        "xp_penalty_pct": 0,
        "bonfire_safe": False,
        "effect": "Normal movement and combat; climb higher before the next 9 m wave.",
    },
    "ankle_deep": {
        "band": "ankle_deep",
        "name": "Ankle-Deep Surge",
        "movement_mult": 0.75,
        "stamina_drain_per_round": 2,
        "combat_penalty_pct": 5,
        "rescue_to_hell": False,
        "xp_penalty_pct": 0,
        "bonfire_safe": False,
        "effect": "Rising surf slows movement by 25% and drains 2 stamina per round.",
    },
    "waist_deep": {
        "band": "waist_deep",
        "name": "Waist-Deep Torrent",
        "movement_mult": 0.50,
        "stamina_drain_per_round": 6,
        "combat_penalty_pct": 15,
        "rescue_to_hell": False,
        "xp_penalty_pct": 0,
        "bonfire_safe": False,
        "effect": "Heavy current halves movement, drains 6 stamina per round, and imposes -15% combat accuracy.",
    },
    "submerged": {
        "band": "submerged",
        "name": "Submerged",
        "movement_mult": 0.0,
        "stamina_drain_per_round": 0,
        "combat_penalty_pct": 100,
        "rescue_to_hell": True,
        "xp_penalty_pct": 0,
        "bonfire_safe": False,
        "effect": "Room drowned; player wakes safely at The Ashen Crossroads in Hell with 0% XP penalty and hears all Summit Bonfire broadcasts.",
    },
}

SUMMIT_MIN_ELEVATION_M = 36.0

# Deed validation limits.
MIN_DEED_CHARS = 8
MAX_DEED_CHARS = 180

# Boss scaling clamps.
MIN_BOSS_PARTY = 1
MAX_BOSS_PARTY = 15

# Tide-Risen Final Boss roster (rotates deterministically by reboot number).
TIDE_RISEN_BOSSES: Tuple[Dict[str, Any], ...] = (
    {
        "key": "silt_crowned_leviathan",
        "name": "The Silt-Crowned Leviathan",
        "title": "Dread Sovereign of the Rising Deep",
        "base_level": 50,
        "summit_zone": "sky_citadel_beacon",
        "mass_kg": 18500,
        "telegraph_seconds": 6,
        "signature_cue": "The Leviathan draws a wall of black brine across the summit ridge.",
        "signature_mechanic": {
            "name": "Black Brine Undertow",
            "effect": "6 s telegraphed ridge-wide wave dealing heavy blunt/water damage and knocking unbraced defenders back one band.",
            "counter": "brace or block",
        },
        "loot_rewards": ("silt_crowned_scale", "moon_silt_cache", "chronicle_slayer_ribbon"),
        "chronicle_hook": "Front-page Chronicle headline naming every surviving defender who dealt damage.",
        "chronicle_epithet": "whose salt-armoured hide cracked beneath the summit fires",
    },
    {
        "key": "maelstrom_herald",
        "name": "Vaelor, the Maelstrom Herald",
        "title": "Voice of the Three Aligned Moons",
        "base_level": 55,
        "summit_zone": "aethelgard_cloud_spire",
        "mass_kg": 420,
        "telegraph_seconds": 6,
        "signature_cue": "Three lunar rings flare above Vaelor as thunder coils around the peak.",
        "signature_mechanic": {
            "name": "Tri-Moon Storm Chorus",
            "effect": "6 s telegraphed lightning burst across the summit; deals amplified shock damage to casters mid-chant unless dodged or warded.",
            "counter": "dodge or ward",
        },
        "loot_rewards": ("lunar_tuning_shard", "moon_silt_cache", "chronicle_slayer_ribbon"),
        "chronicle_hook": "Front-page Chronicle verse line commemorating the silencing of the flood-hymn.",
        "chronicle_epithet": "who sang the flood-hymn until blades silenced the storm",
    },
    {
        "key": "abyssal_tide_warden",
        "name": "The Abyssal Tide-Warden",
        "title": "Keeper of Drowned Harbours",
        "base_level": 52,
        "summit_zone": "mt_olympus_summit_watch",
        "mass_kg": 3400,
        "telegraph_seconds": 6,
        "signature_cue": "Anchor chains rattle upward as the Tide-Warden swings its rusted fluke.",
        "signature_mechanic": {
            "name": "Harbour Chain Sweep",
            "effect": "6 s telegraphed wide anchor-fluke sweep hitting all front-rank fighters and applying a 1-round stagger if unparried.",
            "counter": "parry or duck",
        },
        "loot_rewards": ("drowned_harbour_link", "moon_silt_cache", "chronicle_slayer_ribbon"),
        "chronicle_hook": "Front-page Chronicle tally of defenders who broke the Tide-Warden's iron chains.",
        "chronicle_epithet": "who dragged harbour iron up the mountain slopes",
    },
    {
        "key": "brine_forged_colossus",
        "name": "The Brine-Forged Colossus",
        "title": "Wreck-Built Titan of the Outer Shelf",
        "base_level": 58,
        "summit_zone": "highland_keep_belfry",
        "mass_kg": 12200,
        "telegraph_seconds": 6,
        "signature_cue": "Oak ribs groan as the Colossus lifts a ship-mast like a club.",
        "signature_mechanic": {
            "name": "Mast-Breaker Slam",
            "effect": "6 s telegraphed overhead mast slam that splinters ground cover and deals heavy physical damage to the primary tank.",
            "counter": "block or stepback",
        },
        "loot_rewards": ("salt_petrified_oak_core", "moon_silt_cache", "chronicle_slayer_ribbon"),
        "chronicle_hook": "Front-page Chronicle banner noting the bonfire fuel harvested from the Colossus.",
        "chronicle_epithet": "whose splintered hull fed the last bonfires of the cycle",
    },
)

# 4-Chapter Weekly Narrative Rhythm (zero mandatory XP sprints).
WEEKLY_CHAPTERS: Tuple[Dict[str, Any], ...] = (
    {
        "chapter": 1,
        "key": "the_awakening",
        "name": "The Awakening",
        "days": (1, 2),
        "start_hour": 0.0,
        "end_hour": 48.0,
        "mandatory_xp_sprint": False,
        "mood": "Freshly drained shores, clear roads, salvage, and early discoveries.",
        "world_cue": "Receding salt pools glisten on the cobbles of Valenholm as merchants unbar their shutters.",
    },
    {
        "chapter": 2,
        "key": "the_unsettling",
        "name": "The Unsettling",
        "days": (3, 4),
        "start_hour": 48.0,
        "end_hour": 96.0,
        "mandatory_xp_sprint": False,
        "mood": "Opposing moons bare the seabed crossings, pack leaders stir, and tavern rumours thicken.",
        "world_cue": "The Silver and Crimson Moons tug against each other, exposing drowned causeways between islands.",
    },
    {
        "chapter": 3,
        "key": "the_reckoning",
        "name": "The Reckoning",
        "days": (5, 6),
        "start_hour": 96.0,
        "end_hour": 144.0,
        "mandatory_xp_sprint": False,
        "mood": "Local pressure peaks, rival factions clash, and Anchor Bosses prowl contested ground.",
        "world_cue": "Watchfires burn along the ridgelines as veteran warbands march toward the deeper holds.",
    },
    {
        "chapter": 4,
        "key": "the_gathering_waters",
        "name": "The Gathering Waters",
        "days": (7,),
        "start_hour": 144.0,
        "end_hour": 176.0,
        "mandatory_xp_sprint": False,
        "mood": "Harbour bells ring without hands, surf climbs the seawalls, and survivors prepare for The Last Night.",
        "world_cue": "All three moons climb toward alignment while scouts haul dry timber up to the summit bonfires.",
    },
)

# Permanent item/landmark kinds that survive ground-loot sweep.
PERMANENT_GROUND_KINDS = frozenset({"landmark", "cairn", "waystone", "shrine", "bonfire", "portal"})


# ---------------------------------------------------------------- text helpers

def _clean_text(text: str) -> str:
    """Normalize whitespace and strip any em/en dashes."""
    raw = str(text or "")
    raw = raw.replace("\u2014", ", ").replace("\u2013", ", ")
    return " ".join(raw.split())


def _deterministic_pick(items: Tuple[Any, ...], seed_key: str) -> Any:
    digest = hashlib.sha256(seed_key.encode("utf-8")).digest()
    idx = int.from_bytes(digest[:4], "big") % len(items)
    return items[idx]


# ---------------------------------------------------------------- schedule and chapters

def get_weekly_reset_hour_utc(reboot_number: int, base_hour_utc: int = BASE_RESET_HOUR_UTC) -> int:
    """Return the UTC hour (0..23) of the Great Submersion for a given reboot.

    Rotates by +8 hours every reboot so Americas, Europe/Africa, and
    Asia/Pacific players all receive prime-time Last Night climaxes.
    """
    if reboot_number < 0:
        raise ValueError("reboot_number must be non-negative")
    return (int(base_hour_utc) + int(reboot_number) * RESET_HOUR_SHIFT_PER_REBOOT) % 24


def get_cycle_reset_schedule(count: int = 6, base_hour_utc: int = BASE_RESET_HOUR_UTC) -> List[Dict[str, Any]]:
    """Return aligned reboot schedules for reboots 0..(count-1) on the 176h cycle."""
    rows: List[Dict[str, Any]] = []
    for n in range(int(count)):
        reset_h = get_weekly_reset_hour_utc(n, base_hour_utc=base_hour_utc)
        rows.append({
            "reboot_number": n,
            "cycle_index_1based": n + 1,
            "elapsed_total_hours": int(n * CYCLE_HOURS),
            "reset_hour_utc": reset_h,
            "submersion_utc": f"{reset_h:02d}:00 UTC",
        })
    return rows


def get_submersion_schedule(reboot_number: int, base_hour_utc: int = BASE_RESET_HOUR_UTC) -> Dict[str, Any]:
    """Full weekly Submersion schedule metadata for a reboot."""
    reset_hour = get_weekly_reset_hour_utc(reboot_number, base_hour_utc=base_hour_utc)
    last_night_hour = (reset_hour - 1) % 24
    return {
        "reboot_number": int(reboot_number),
        "reset_hour_utc": reset_hour,
        "last_night_start_utc": f"{last_night_hour:02d}:45 UTC",
        "submersion_utc": f"{reset_hour:02d}:00 UTC",
        "low_tide_phase_shift_hours": (int(reboot_number) * RESET_HOUR_SHIFT_PER_REBOOT) % 24,
        "duration_minutes": LAST_NIGHT_DURATION_MINUTES,
    }


def get_weekly_chapter(cycle_elapsed_hours: float) -> Dict[str, Any]:
    """Return the 4-chapter weekly narrative rhythm entry for an elapsed hour (0..168)."""
    h = float(cycle_elapsed_hours) % CYCLE_HOURS
    day_index = int(h // 24.0) + 1
    for ch in WEEKLY_CHAPTERS:
        if ch["start_hour"] <= h < ch["end_hour"]:
            result = copy.deepcopy(ch)
            result["current_day"] = day_index
            result["cycle_elapsed_hours"] = round(h, 4)
            return result
    fallback = copy.deepcopy(WEEKLY_CHAPTERS[-1])
    fallback["current_day"] = 7
    fallback["cycle_elapsed_hours"] = round(h, 4)
    return fallback


def classify_elevation_tier(elevation_m: float) -> Dict[str, Any]:
    """Classify a room's elevation (m) into one of the climbing-flood tiers."""
    elev = float(elevation_m)
    for tier in ELEVATION_TIERS:
        if elev < tier["max_m"]:
            return copy.deepcopy(tier)
    return copy.deepcopy(ELEVATION_TIERS[-1])


def evaluate_flood_band(elevation_m: float, water_level_m: float) -> Dict[str, Any]:
    """Return the active flood band and mechanical effects for a room at elevation_m."""
    elev = float(elevation_m)
    water = float(water_level_m)
    if elev <= water:
        band_key = "submerged"
    elif elev >= SUMMIT_MIN_ELEVATION_M:
        band_key = "summit_safe"
    else:
        clearance = elev - water
        if clearance <= 0.25:
            band_key = "waist_deep"
        elif clearance <= 1.0:
            band_key = "ankle_deep"
        else:
            band_key = "dry_ground"
    out = copy.deepcopy(FLOOD_BAND_EFFECTS[band_key])
    out["elevation_m"] = elev
    out["water_level_m"] = water
    out["clearance_m"] = round(elev - water, 2)
    out["tier"] = classify_elevation_tier(elev)["key"]
    return out


# ---------------------------------------------------------------- data models

@dataclass
class BonfireDeed:
    player_id: str
    player_name: str
    deed_text: str
    summit_room: str
    wave_number: int
    reboot_number: int


@dataclass
class TideRisenBoss:
    boss_key: str
    name: str
    title: str
    reboot_number: int
    summit_room: str
    party_size: int
    average_level: float
    max_hp: int
    current_hp: int
    attack_power: int
    defense: int
    telegraph_damage: int
    telegraph_seconds: int
    mass_kg: int
    signature_cue: str
    chronicle_epithet: str
    reward_silver_pool: int
    base_level: int = 50
    summit_zone: str = "sky_citadel_beacon"
    signature_mechanic: Dict[str, Any] = field(default_factory=dict)
    loot_rewards: Tuple[str, ...] = ()
    chronicle_hook: str = ""
    defeated: bool = False
    damage_by_player: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "boss_key": self.boss_key,
            "name": self.name,
            "title": self.title,
            "reboot_number": self.reboot_number,
            "summit_room": self.summit_room,
            "party_size": self.party_size,
            "average_level": self.average_level,
            "max_hp": self.max_hp,
            "current_hp": self.current_hp,
            "attack_power": self.attack_power,
            "defense": self.defense,
            "telegraph_damage": self.telegraph_damage,
            "telegraph_seconds": self.telegraph_seconds,
            "mass_kg": self.mass_kg,
            "base_level": self.base_level,
            "summit_zone": self.summit_zone,
            "signature_cue": self.signature_cue,
            "signature_mechanic": copy.deepcopy(self.signature_mechanic),
            "loot_rewards": list(self.loot_rewards),
            "chronicle_hook": self.chronicle_hook,
            "chronicle_epithet": self.chronicle_epithet,
            "reward_silver_pool": self.reward_silver_pool,
            "defeated": self.defeated,
            "damage_by_player": dict(self.damage_by_player),
        }


def build_scaled_boss(
    reboot_number: int,
    summit_room: str,
    survivor_levels: Iterable[int],
) -> TideRisenBoss:
    """Create a Tide-Risen Final Boss dynamically scaled to 1..15 survivors."""
    levels = [max(1, int(lv)) for lv in survivor_levels]
    raw_count = len(levels)
    effective_party = max(MIN_BOSS_PARTY, min(MAX_BOSS_PARTY, raw_count if raw_count > 0 else 1))
    avg_level = round(sum(levels) / len(levels), 2) if levels else 10.0

    template = TIDE_RISEN_BOSSES[int(reboot_number) % len(TIDE_RISEN_BOSSES)]

    # Smooth scaling: solo players face a challenging 1-player duel;
    # larger parties scale sub-linearly in damage and super-linearly in HP.
    hp_per_player = 240 + int(avg_level * 38)
    party_hp_factor = 1.0 + (effective_party - 1) * 0.85
    max_hp = int(round(hp_per_player * party_hp_factor))

    attack_power = int(round(14 + avg_level * 2.1 + (effective_party - 1) * 1.2))
    defense = int(round(8 + avg_level * 1.3 + (effective_party - 1) * 0.6))
    telegraph_damage = int(round(attack_power * 1.75))
    reward_silver_pool = int(round((120 + avg_level * 18) * (1.0 + (effective_party - 1) * 0.55)))

    return TideRisenBoss(
        boss_key=template["key"],
        name=template["name"],
        title=template["title"],
        reboot_number=int(reboot_number),
        summit_room=summit_room,
        party_size=effective_party,
        average_level=avg_level,
        max_hp=max_hp,
        current_hp=max_hp,
        attack_power=attack_power,
        defense=defense,
        telegraph_damage=telegraph_damage,
        telegraph_seconds=template["telegraph_seconds"],
        mass_kg=template["mass_kg"],
        signature_cue=template["signature_cue"],
        chronicle_epithet=template["chronicle_epithet"],
        reward_silver_pool=reward_silver_pool,
        base_level=int(template["base_level"]),
        summit_zone=str(template["summit_zone"]),
        signature_mechanic=copy.deepcopy(template["signature_mechanic"]),
        loot_rewards=tuple(template["loot_rewards"]),
        chronicle_hook=str(template["chronicle_hook"]),
    )


# ---------------------------------------------------------------- LastNightDirector

class LastNightDirector:
    """Orchestrates the 15-minute climbing-flood climax before Great Submersion."""

    def __init__(self, reboot_number: int, rooms: Optional[Dict[str, Dict[str, Any]]] = None):
        self.reboot_number = int(reboot_number)
        self.rooms: Dict[str, Dict[str, Any]] = copy.deepcopy(rooms) if rooms else {}
        self.active: bool = False
        self.elapsed_minutes: float = 0.0
        self.current_wave: int = 0
        self.water_level_m: float = 0.0
        self.deeds: Dict[str, BonfireDeed] = {}
        self.hell_listeners: Dict[str, Dict[str, Any]] = {}
        self.broadcast_log: List[Dict[str, Any]] = []
        self.boss: Optional[TideRisenBoss] = None
        self.schedule: Dict[str, Any] = get_submersion_schedule(self.reboot_number)

    @staticmethod
    def should_trigger(cycle_elapsed_hours: float) -> bool:
        """True during the final 15 minutes of the 7-day cycle."""
        h = float(cycle_elapsed_hours) % CYCLE_HOURS
        return h >= LAST_NIGHT_START_HOUR

    @staticmethod
    def compute_water_level_m(elapsed_minutes: float) -> Tuple[int, float]:
        """Compute (wave_number, water_level_m) climbing 9 m per 3-minute wave."""
        mins = max(0.0, min(LAST_NIGHT_DURATION_MINUTES, float(elapsed_minutes)))
        wave = min(MAX_WAVES, int(mins // WAVE_INTERVAL_MINUTES))
        water_m = round(wave * WAVE_RISE_M, 2)
        return wave, water_m

    def start(self) -> Dict[str, Any]:
        """Begin The Last Night climax."""
        self.active = True
        self.elapsed_minutes = 0.0
        self.current_wave = 0
        self.water_level_m = 0.0
        msg = (
            "The three moons lock into alignment above Valenholm. "
            "Harbour bells toll on their own as the sea begins its 15-minute climb. "
            "Make for the high peaks, towers, and sky castles!"
        )
        self._record_broadcast("last_night_start", msg, recipients="all")
        return {
            "active": True,
            "reboot_number": self.reboot_number,
            "water_level_m": self.water_level_m,
            "wave": self.current_wave,
            "announcement": msg,
        }

    def is_room_flooded(self, room_key: str) -> bool:
        """Return True if a room's elevation is at or below the current water line."""
        room = self.rooms.get(room_key)
        if room is None:
            return False
        return float(room.get("elevation_m", 0.0)) <= self.water_level_m

    def is_summit_room(self, room_key: str) -> bool:
        """Return True if a room hosts a Summit Bonfire (high ground)."""
        room = self.rooms.get(room_key)
        if room is None:
            return False
        return bool(room.get("is_summit", False)) or float(room.get("elevation_m", 0.0)) >= SUMMIT_MIN_ELEVATION_M

    def advance_to_minute(
        self,
        elapsed_minutes: float,
        players: Dict[str, Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Advance the climbing flood, rescue caught players with 0% XP penalty."""
        if not self.active:
            self.start()
        self.elapsed_minutes = max(0.0, min(LAST_NIGHT_DURATION_MINUTES, float(elapsed_minutes)))
        new_wave, new_water_m = self.compute_water_level_m(self.elapsed_minutes)
        self.current_wave = new_wave
        self.water_level_m = new_water_m

        flooded_rooms: List[str] = []
        for rkey, rdata in self.rooms.items():
            if float(rdata.get("elevation_m", 0.0)) <= self.water_level_m:
                if not rdata.get("flooded"):
                    rdata["flooded"] = True
                    flooded_rooms.append(rkey)

        rescued: List[Dict[str, Any]] = []
        for pid, pdata in players.items():
            if pdata.get("in_hell_last_night"):
                continue
            rkey = pdata.get("room")
            if rkey and self.is_room_flooded(rkey):
                rescue_rec = self._rescue_player_to_hell(pid, pdata)
                rescued.append(rescue_rec)

        wave_msg = (
            f"Wave {self.current_wave}: black tide surges to {self.water_level_m:.0f} m. "
            "Low ground disappears under foam while the Summit Bonfires flare brighter overhead."
        )
        self._record_broadcast("flood_wave", wave_msg, recipients="all")

        return {
            "wave": self.current_wave,
            "elapsed_minutes": self.elapsed_minutes,
            "water_level_m": self.water_level_m,
            "newly_flooded_rooms": sorted(flooded_rooms),
            "rescued_players": rescued,
            "announcement": wave_msg,
        }

    def _rescue_player_to_hell(self, player_id: str, player_data: Dict[str, Any]) -> Dict[str, Any]:
        """Move a flood-caught player to Hell with 0% XP penalty and live bonfire audio."""
        previous_room = player_data.get("room")
        player_data["room"] = HELL_ASHEN_CROSSROADS
        player_data["in_combat"] = False
        player_data["combat_target"] = None
        player_data["in_hell_last_night"] = True
        player_data["last_xp_penalty_pct"] = 0.0

        listener = {
            "player_id": player_id,
            "player_name": player_data.get("name", player_id),
            "rescued_from": previous_room,
            "rescued_at_wave": self.current_wave,
            "xp_penalty_pct": 0.0,
            "heard_stories": [],
        }
        # Catch the player up on any bonfire deeds already spoken tonight.
        for deed in self.deeds.values():
            listener["heard_stories"].append(self._format_bonfire_story(deed))
        self.hell_listeners[player_id] = listener
        return {
            "player_id": player_id,
            "player_name": listener["player_name"],
            "destination": HELL_ASHEN_CROSSROADS,
            "xp_penalty_pct": 0.0,
            "message": (
                "The climbing sea lifts you clean off the stone. You wake dry at "
                "The Ashen Crossroads with zero XP lost, and the warm voices of "
                "the Summit Bonfires carry down through the embers."
            ),
        }

    def name_deed(
        self,
        player: Dict[str, Any],
        deed_text: str,
    ) -> Dict[str, Any]:
        """Record one memorable deed at a Summit Bonfire for the Chronicle front page."""
        player_id = str(player.get("id") or player.get("player_id") or "")
        player_name = str(player.get("name") or player_id)
        room_key = str(player.get("room") or "")

        if not player_id:
            return {"ok": False, "reason": "missing_player_id"}
        if not self.is_summit_room(room_key):
            return {"ok": False, "reason": "not_at_summit_bonfire"}
        if player_id in self.deeds:
            return {"ok": False, "reason": "deed_already_named"}

        cleaned = _clean_text(deed_text)
        if len(cleaned) < MIN_DEED_CHARS:
            return {"ok": False, "reason": "deed_too_short"}
        if len(cleaned) > MAX_DEED_CHARS:
            cleaned = cleaned[:MAX_DEED_CHARS].rstrip()

        deed = BonfireDeed(
            player_id=player_id,
            player_name=player_name,
            deed_text=cleaned,
            summit_room=room_key,
            wave_number=self.current_wave,
            reboot_number=self.reboot_number,
        )
        self.deeds[player_id] = deed

        story_line = self._format_bonfire_story(deed)
        self._record_broadcast("summit_deed", story_line, recipients="summit_and_hell")
        for listener in self.hell_listeners.values():
            listener["heard_stories"].append(story_line)

        return {
            "ok": True,
            "deed": {
                "player_id": deed.player_id,
                "player_name": deed.player_name,
                "deed_text": deed.deed_text,
                "summit_room": deed.summit_room,
                "wave_number": deed.wave_number,
            },
            "broadcast": story_line,
            "hell_listeners_notified": len(self.hell_listeners),
        }

    def spawn_final_boss(
        self,
        summit_room: str,
        players: Dict[str, Dict[str, Any]],
    ) -> TideRisenBoss:
        """Spawn the Tide-Risen Final Boss scaled to survivors on high ground."""
        survivor_levels = [
            int(pdata.get("level", 10))
            for pdata in players.values()
            if not pdata.get("in_hell_last_night")
            and self.is_summit_room(str(pdata.get("room", "")))
        ]
        self.boss = build_scaled_boss(
            reboot_number=self.reboot_number,
            summit_room=summit_room,
            survivor_levels=survivor_levels,
        )
        msg = (
            f"Out of the churning surf rises {self.boss.name}, {self.boss.title}! "
            f"(Scaled for {self.boss.party_size} defenders, avg Lv {self.boss.average_level:.1f}, "
            f"{self.boss.max_hp} HP.)"
        )
        self._record_broadcast("boss_spawn", msg, recipients="summit_and_hell")
        for listener in self.hell_listeners.values():
            listener["heard_stories"].append(msg)
        return self.boss

    def record_boss_damage(self, player_id: str, amount: int) -> Dict[str, Any]:
        """Apply damage to the Tide-Risen Final Boss and track contributions."""
        if self.boss is None:
            return {"ok": False, "reason": "no_active_boss"}
        if self.boss.defeated:
            return {"ok": False, "reason": "boss_already_defeated"}
        dmg = max(0, int(amount))
        self.boss.current_hp = max(0, self.boss.current_hp - dmg)
        self.boss.damage_by_player[player_id] = self.boss.damage_by_player.get(player_id, 0) + dmg
        just_defeated = False
        if self.boss.current_hp == 0:
            self.boss.defeated = True
            just_defeated = True
            msg = (
                f"{self.boss.name} crashes back into the foaming abyss! "
                "Cheers ring from the Summit Bonfires down to The Ashen Crossroads."
            )
            self._record_broadcast("boss_defeated", msg, recipients="summit_and_hell")
            for listener in self.hell_listeners.values():
                listener["heard_stories"].append(msg)
        return {
            "ok": True,
            "damage": dmg,
            "remaining_hp": self.boss.current_hp,
            "defeated": self.boss.defeated,
            "just_defeated": just_defeated,
        }

    def build_chronicle_front_page(self) -> Dict[str, Any]:
        """Build the front-page bundle for the next unified Valenholm Chronicle.

        Includes both the Summit Bonfire deeds and the rhyming weekly verse on
        page 1.
        """
        deed_entries = [
            {
                "player_id": d.player_id,
                "player_name": d.player_name,
                "deed_text": d.deed_text,
                "summit_room": d.summit_room,
            }
            for d in self.deeds.values()
        ]
        verse_lines = self._compose_rhyming_verse(deed_entries)
        headline = (
            f"THE VALENHOLM CHRONICLE: REBOOT {self.reboot_number + 1} DAWNS"
        )
        return {
            "publication": "The Valenholm Chronicle",
            "page": 1,
            "reboot_number": self.reboot_number + 1,
            "headline": headline,
            "rhyming_verse": verse_lines,
            "summit_deeds": deed_entries,
            "boss_outcome": self.boss.to_dict() if self.boss else None,
            "hell_listeners_count": len(self.hell_listeners),
        }

    def _compose_rhyming_verse(self, deed_entries: List[Dict[str, Any]]) -> List[str]:
        """Deterministic 4-line AABB rhyming verse for Chronicle page 1."""
        if self.boss and self.boss.defeated:
            line1 = f"Three moons aligned and drove the tide up past the harbour wall,"
            line2 = f"Yet {self.boss.name} broke beneath the defenders' call."
        elif self.boss:
            line1 = f"Three moons aligned and drove the tide up past the harbour wall,"
            line2 = f"While {self.boss.name} howled above the rising squall."
        else:
            line1 = "Three moons aligned and drove the tide up past the harbour wall,"
            line2 = "While lantern-bearers climbed the crags to answer Valenholm's call."

        if deed_entries:
            lead = deed_entries[0]["player_name"]
            line3 = f"Around the Summit Bonfires bright, {lead} spoke the week's proud lore,"
            line4 = "And as the salt retreats today, new roads open on the shore."
        else:
            line3 = "Around the Summit Bonfires bright, the watchers kept the flame,"
            line4 = "And as the salt retreats today, fresh footprints stake their claim."

        return [line1, line2, line3, line4]

    @staticmethod
    def _format_bonfire_story(deed: BonfireDeed) -> str:
        return f"[Summit Bonfire] {deed.player_name} names a deed: {deed.deed_text}"

    def _record_broadcast(self, kind: str, message: str, recipients: str) -> None:
        self.broadcast_log.append({
            "kind": kind,
            "wave": self.current_wave,
            "water_level_m": self.water_level_m,
            "recipients": recipients,
            "message": message,
        })


# ---------------------------------------------------------------- SubmersionContract

class SubmersionContract:
    """Deterministic Submersion Transition Contract covering all 7 edge cases.

    Edge cases handled cleanly and verifiably:
      1. Players currently in combat (cleanly disengaged, no phantom combat lock)
      2. Players inside dungeons (evacuated safely to Valenholm High Plaza or Summit)
      3. Items in inventories (equipped/carried preserved; unused Moon-Silt washes away)
      4. Ground loot (swept clean except permanent landmarks/Cairns/Waystones)
      5. Active quests (repeatable skeletons reset; permanent discoveries preserved)
      6. Offline players (tagged for safe relocate on next login if in flooded/seabed/dungeon)
      7. Characters caught on the seabed (moved to nearest dry room or zero-penalty Hell)
    """

    def execute_transition(
        self,
        world_state: Dict[str, Any],
        reboot_number: int,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Run the full deterministic transition on a copy of world_state.

        Returns (new_world_state, audit_report).
        """
        state = copy.deepcopy(world_state)
        rooms: Dict[str, Dict[str, Any]] = state.setdefault("rooms", {})
        players: Dict[str, Dict[str, Any]] = state.setdefault("players", {})
        ground_items: List[Dict[str, Any]] = state.setdefault("ground_items", [])
        quests: Dict[str, Dict[str, Any]] = state.setdefault("quests", {})

        audit: Dict[str, Any] = {
            "reboot_from": int(reboot_number),
            "reboot_to": int(reboot_number) + 1,
            "combat_disengaged": [],
            "dungeon_evacuated": [],
            "moon_silt_washed": {},
            "items_preserved_count": 0,
            "ground_loot_swept": 0,
            "permanent_landmarks_kept": 0,
            "quests_reset": [],
            "discoveries_preserved": [],
            "offline_relocations_queued": [],
            "seabed_rescues": [],
        }

        # Precompute dry rooms for nearest-dry-room fallback.
        dry_rooms = [
            rkey for rkey, rdata in rooms.items()
            if float(rdata.get("elevation_m", 0.0)) >= 9.0
            and rdata.get("terrain") != "seabed"
            and not rdata.get("is_dungeon", False)
        ]

        # 1, 2, 3, 6, 7: Player transitions.
        for pid, pdata in players.items():
            room_key = str(pdata.get("room", ""))
            room_meta = rooms.get(room_key, {})
            is_online = bool(pdata.get("online", True))

            # Edge case 1: Players currently in combat -> clean disengage.
            if pdata.get("in_combat") or pdata.get("combat_target") or pdata.get("combat_lock"):
                pdata["in_combat"] = False
                pdata["combat_target"] = None
                pdata["combat_lock"] = None
                audit["combat_disengaged"].append(pid)

            # Edge case 3: Inventories -> preserve gear/items, wash away unused Moon-Silt.
            silt_amt = int(pdata.get("moon_silt", 0))
            inv = list(pdata.get("inventory", []))
            kept_inv = []
            for item in inv:
                if isinstance(item, dict) and item.get("kind") == "moon_silt":
                    silt_amt += int(item.get("qty", 1))
                else:
                    kept_inv.append(item)
            pdata["inventory"] = kept_inv
            pdata["moon_silt"] = 0
            if silt_amt > 0:
                audit["moon_silt_washed"][pid] = silt_amt
            audit["items_preserved_count"] += len(kept_inv) + len(pdata.get("equipped", []))

            # Check room hazards.
            in_seabed = (
                room_meta.get("terrain") == "seabed"
                or float(room_meta.get("elevation_m", 0.0)) < 0.0
                or bool(pdata.get("on_seabed", False))
            )
            in_dungeon = bool(pdata.get("in_dungeon", False)) or bool(room_meta.get("is_dungeon", False))
            is_flooded = bool(room_meta.get("flooded", False))

            # Edge case 6: Offline players in hazardous rooms -> safe relocate on next login.
            if not is_online:
                if in_seabed or in_dungeon or is_flooded:
                    pdata["relocate_on_login"] = VALENHOLM_HIGH_PLAZA
                    pdata["in_dungeon"] = False
                    pdata["on_seabed"] = False
                    audit["offline_relocations_queued"].append({
                        "player_id": pid,
                        "previous_room": room_key,
                        "target_room": VALENHOLM_HIGH_PLAZA,
                    })
                continue

            # Edge case 7: Online characters caught on the seabed.
            if in_seabed:
                nearest_dry = room_meta.get("nearest_dry_room")
                if nearest_dry and nearest_dry in rooms and not rooms[nearest_dry].get("flooded"):
                    dest = nearest_dry
                elif dry_rooms:
                    dest = dry_rooms[0]
                else:
                    dest = HELL_ASHEN_CROSSROADS
                pdata["room"] = dest
                pdata["on_seabed"] = False
                pdata["in_dungeon"] = False
                pdata["last_xp_penalty_pct"] = 0.0
                audit["seabed_rescues"].append({
                    "player_id": pid,
                    "from_room": room_key,
                    "destination": dest,
                    "xp_penalty_pct": 0.0,
                })
                continue

            # Edge case 2: Online players inside dungeons -> safe evacuation.
            if in_dungeon:
                dest = VALENHOLM_HIGH_PLAZA
                pdata["room"] = dest
                pdata["in_dungeon"] = False
                audit["dungeon_evacuated"].append({
                    "player_id": pid,
                    "from_room": room_key,
                    "destination": dest,
                })

            # Clear temporary Last Night Hell flag as the new cycle opens.
            pdata["in_hell_last_night"] = False

        # Edge case 4: Ground loot swept clean except permanent landmarks/Cairns/Waystones.
        kept_ground: List[Dict[str, Any]] = []
        for gitem in ground_items:
            kind = str(gitem.get("kind", "loot")).lower()
            if kind in PERMANENT_GROUND_KINDS or gitem.get("permanent", False):
                kept_ground.append(gitem)
                audit["permanent_landmarks_kept"] += 1
            else:
                audit["ground_loot_swept"] += 1
        state["ground_items"] = kept_ground

        # Edge case 5: Active quests reset cleanly; permanent discoveries preserved.
        for qid, qdata in quests.items():
            if qdata.get("permanent_discovery", False):
                audit["discoveries_preserved"].append(qid)
            else:
                qdata["status"] = "available"
                qdata["progress"] = 0
                qdata["active_players"] = []
                audit["quests_reset"].append(qid)

        # Reset room flood flags for the fresh cycle.
        for rdata in rooms.values():
            rdata["flooded"] = False

        state["reboot_number"] = int(reboot_number) + 1
        state["cycle_elapsed_hours"] = 0.0
        return state, audit

    @staticmethod
    def verify_contract(post_state: Dict[str, Any]) -> Dict[str, Any]:
        """Verify all post-Submersion invariants hold with zero violations."""
        violations: List[str] = []
        rooms = post_state.get("rooms", {})
        for pid, pdata in post_state.get("players", {}).items():
            if pdata.get("in_combat") or pdata.get("combat_target") or pdata.get("combat_lock"):
                violations.append(f"phantom_combat_lock:{pid}")
            if int(pdata.get("moon_silt", 0)) != 0:
                violations.append(f"unwashed_moon_silt:{pid}")
            for item in pdata.get("inventory", []):
                if isinstance(item, dict) and item.get("kind") == "moon_silt":
                    violations.append(f"inventory_moon_silt:{pid}")
            if pdata.get("online", True):
                if pdata.get("in_dungeon"):
                    violations.append(f"stranded_in_dungeon:{pid}")
                if pdata.get("on_seabed"):
                    violations.append(f"stranded_on_seabed:{pid}")
                rmeta = rooms.get(pdata.get("room", ""), {})
                if rmeta.get("terrain") == "seabed" or float(rmeta.get("elevation_m", 0.0)) < 0.0:
                    violations.append(f"online_on_seabed_room:{pid}")
        for gitem in post_state.get("ground_items", []):
            kind = str(gitem.get("kind", "loot")).lower()
            if kind not in PERMANENT_GROUND_KINDS and not gitem.get("permanent", False):
                violations.append(f"unswept_ground_loot:{gitem.get('name', kind)}")
        return {"ok": len(violations) == 0, "violations": violations}
