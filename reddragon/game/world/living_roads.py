"""
Living Roads, Sub-Area Leak Engine, Player Cairns, 3-Part Organic Unlocks,
and Chronicle Fact/Rumour/Prediction + Event-Tagged NPC Chatter for HOLM.

Solves the boring overworld problem with lightweight, deterministic systems:
  1. SubAreaLeakEngine: Each '?' sub-area leaks webs, tracks, smells, broken
     branches, and stray hunters onto adjacent overworld road rooms, reusing
     existing sub-area metadata without creating hundreds of empty rooms.
  2. LivingRoadTracker: Busy roads grow safer and attract travelling merchants
     or roadside shrines; quiet roads grow wilder with rarer finds,
     environmental storytelling clues, and named beasts; every Great Submersion
     applies one deterministic post-flood road twist per stretch.
  3. TravellingEncounterDirector: 6-category weighted encounter evaluator
     (wildlife, discovery, social, threat, environmental, story) modulated by
     region, time of day, dominant moon (Silver, Crimson, Umbral), local
     pressure, and reboot law, with cooldowns for controlled surprise.
  4. CairnRegistry: Any player can stack a 1-line Cairn on a road (persists
     across floods until weathered); Cartographers can read old cairns and
     elevate them into permanent Waystones granting discovery/mapping bonuses.
  5. OrganicUnlockTracker: Every new race, guild, guildmaster, or area unlocks
     in 3 stages: FIND -> PROVE -> STRIKE (on a Last Night), with collective
     realm scaling (solo-completable on quiet servers), single-account stage
     limits on busy servers, permanent Founder recognition, and a 2-week
     auto-open fallback so the roadmap never stalls.
  6. ChronicleEditorialBoard & NpcChatterDirector: Strict FACT / RUMOUR /
     PREDICTION split (player submissions start as unverified RUMOUR) plus
     authored event-tagged NPC chatter with per-player cooldowns (1 story per
     NPC per Chronicle issue, zero LLM calls).

Pure Python. Does not import Evennia or edit existing Wave 1-3 modules.
All distances/sizes use metric units (m, cm, kg).
"""

from __future__ import annotations

import copy
import hashlib
import random
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple


# ---------------------------------------------------------------- constants

ENCOUNTER_CATEGORIES: Tuple[str, ...] = (
    "wildlife",
    "discovery",
    "social",
    "threat",
    "environmental",
    "story",
)

VALID_MOONS = ("silver", "crimson", "umbral")
VALID_TIMES_OF_DAY = ("dawn", "day", "dusk", "night")

ROAD_STATE_QUIET = "quiet"
ROAD_STATE_MODERATE = "moderate"
ROAD_STATE_BUSY = "busy"

UNLOCK_STAGE_FIND = "FIND"
UNLOCK_STAGE_PROVE = "PROVE"
UNLOCK_STAGE_STRIKE = "STRIKE"
UNLOCK_STAGE_OPEN = "OPEN"
UNLOCK_STAGES = (UNLOCK_STAGE_FIND, UNLOCK_STAGE_PROVE, UNLOCK_STAGE_STRIKE)

UNLOCK_KINDS = ("race", "guild", "guildmaster", "area")

ENTRY_FACT = "FACT"
ENTRY_RUMOUR = "RUMOUR"
ENTRY_PREDICTION = "PREDICTION"
CHRONICLE_ENTRY_TYPES = (ENTRY_FACT, ENTRY_RUMOUR, ENTRY_PREDICTION)

MIN_CAIRN_CHARS = 5
MAX_CAIRN_CHARS = 120
DEFAULT_CAIRN_FLOOD_DURABILITY = 3

AUTO_OPEN_DAYS = 14
AUTO_OPEN_REBOOTS = 2

SLOP_MARKERS = (
    "delve", "tapestry", "testament to", "nestled", "in conclusion",
    "it's worth noting", "as an ai", "lorem ipsum",
)


def _clean_text(text: str) -> str:
    raw = str(text or "")
    raw = raw.replace("\u2014", ", ").replace("\u2013", ", ")
    return " ".join(raw.split())


def _hash_int(seed_key: str) -> int:
    digest = hashlib.sha256(seed_key.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


# ---------------------------------------------------------------- 1. Sub-Area Leak Engine

BIOME_LEAK_TEMPLATES: Dict[str, Tuple[Dict[str, str], ...]] = {
    "cave": (
        {"cue_type": "webs", "text": "Thick silk strands stretch across the wayside scrub, dusted with pale cave chalk."},
        {"cue_type": "smell", "text": "A damp mineral draft drifts off the hillside, smelling of wet limestone and bat guano."},
        {"cue_type": "tracks", "text": "Clawed prints press deep into the verge, leading back toward a shadowed hollow."},
    ),
    "forest": (
        {"cue_type": "broken_branches", "text": "Freshly snapped boughs hang two meters off the ground where something heavy pushed through."},
        {"cue_type": "tracks", "text": "Muddy paw marks cross the wheel ruts and vanish into the fern brake."},
        {"cue_type": "smell", "text": "Crushed pine resin and wet musk hang along the treeline beside the road."},
    ),
    "swamp": (
        {"cue_type": "smell", "text": "Stagnant peat gas and bitter reed-rot seep onto the road verge."},
        {"cue_type": "tracks", "text": "Webbed footprints glisten in the ditch water before disappearing into the reeds."},
        {"cue_type": "stray_hunter", "text": "A pale marsh-stalker crouches by a culvert, watching travellers before slipping under the moss."},
    ),
    "ruins": (
        {"cue_type": "tracks", "text": "Chipped masonry dust and dragged boot-heels mark the grass beside the milestone."},
        {"cue_type": "smell", "text": "Cold ash and tarnished bronze scent the breeze blowing from the broken walls."},
        {"cue_type": "stray_hunter", "text": "A lone tomb-prowler skirts the ditch, clutching a rusted blade."},
    ),
    "mountain": (
        {"cue_type": "broken_branches", "text": "Loose scree and sheared gorse tumble down the bank from a high ledge."},
        {"cue_type": "tracks", "text": "Wide, split-hoofed tracks score the gravel along the cliff edge."},
        {"cue_type": "stray_hunter", "text": "A ridge-drake circles high above the pass, its shadow sweeping the road."},
    ),
    "desert": (
        {"cue_type": "tracks", "text": "Wind-blown sand reveals serpentine ridges sliding away toward the dunes."},
        {"cue_type": "smell", "text": "Dry sulfur and scorched bone drift across the sunlit stones."},
        {"cue_type": "stray_hunter", "text": "A sand-runner darts between boulders on the road shoulder."},
    ),
    "default": (
        {"cue_type": "tracks", "text": "Unfamiliar tracks cut across the road dust toward the nearby wilds."},
        {"cue_type": "smell", "text": "A sharp, wild scent rides the crosswind from the unmapped ground nearby."},
        {"cue_type": "broken_branches", "text": "Trampled grass and splintered brush show recent passage off the main track."},
    ),
}


class SubAreaLeakEngine:
    """Projects sensory cues and stray scouts from '?' sub-areas onto adjacent roads."""

    def __init__(self) -> None:
        self._subareas: Dict[str, Dict[str, Any]] = {}
        self._road_links: Dict[str, List[str]] = {}

    def register_subarea(
        self,
        subarea_key: str,
        name: str,
        adjacent_roads: Iterable[str],
        biome: str = "default",
        monster_families: Optional[Iterable[str]] = None,
        level_band: Tuple[int, int] = (1, 15),
    ) -> Dict[str, Any]:
        roads = sorted({str(r) for r in adjacent_roads if r})
        entry = {
            "subarea_key": str(subarea_key),
            "name": _clean_text(name),
            "adjacent_roads": roads,
            "biome": str(biome or "default").lower(),
            "monster_families": [str(m) for m in (monster_families or [])],
            "level_band": (int(level_band[0]), int(level_band[1])),
        }
        self._subareas[entry["subarea_key"]] = entry
        for road in roads:
            bucket = self._road_links.setdefault(road, [])
            if entry["subarea_key"] not in bucket:
                bucket.append(entry["subarea_key"])
        return copy.deepcopy(entry)

    def register_from_area_pack(
        self,
        area_pack: Dict[str, Any],
        adjacent_roads: Iterable[str],
    ) -> Dict[str, Any]:
        """Register a '?' sub-area directly from an existing AREA_PACK dictionary."""
        pack_id = str(area_pack.get("pack_id") or area_pack.get("zone") or area_pack.get("name", "unknown"))
        name = str(area_pack.get("name") or pack_id)
        rooms = area_pack.get("rooms") or []
        biome = "default"
        monsters: List[str] = []
        for rm in rooms:
            if biome == "default" and rm.get("terrain"):
                biome = str(rm["terrain"]).lower()
            for m in rm.get("monsters") or []:
                mname = m.get("name") if isinstance(m, dict) else str(m)
                if mname and mname not in monsters:
                    monsters.append(mname)
        band = area_pack.get("level_band") or [1, 15]
        return self.register_subarea(
            subarea_key=pack_id,
            name=name,
            adjacent_roads=adjacent_roads,
            biome=biome,
            monster_families=monsters[:6],
            level_band=(int(band[0]), int(band[1])),
        )

    def get_road_leaks(
        self,
        road_room_key: str,
        reboot_number: int = 1,
        time_of_day: str = "day",
        local_pressure: float = 0.0,
    ) -> List[Dict[str, Any]]:
        """Return deterministic sensory leak cues for an overworld road room."""
        linked = self._road_links.get(str(road_room_key), [])
        leaks: List[Dict[str, Any]] = []
        pressure = max(0.0, min(1.0, float(local_pressure)))

        for skey in linked:
            meta = self._subareas[skey]
            templates = BIOME_LEAK_TEMPLATES.get(meta["biome"], BIOME_LEAK_TEMPLATES["default"])
            seed = f"leak:{road_room_key}:{skey}:{reboot_number}:{time_of_day}"
            chosen = templates[_hash_int(seed) % len(templates)]

            stray_hunter = None
            if meta["monster_families"] and (pressure >= 0.55 or time_of_day == "night"):
                m_idx = _hash_int(seed + ":stray") % len(meta["monster_families"])
                stray_hunter = meta["monster_families"][m_idx]

            cue_text = chosen["text"]
            if stray_hunter:
                cue_text = f"{cue_text} A stray {stray_hunter} prowls the verge near {meta['name']}."

            leaks.append({
                "subarea_key": skey,
                "subarea_name": meta["name"],
                "biome": meta["biome"],
                "level_band": meta["level_band"],
                "cue_type": chosen["cue_type"],
                "text": cue_text,
                "stray_hunter": stray_hunter,
            })
        return leaks


# ---------------------------------------------------------------- 2. Living Roads Tracker

POST_FLOOD_ROAD_TWISTS: Tuple[Dict[str, Any], ...] = (
    {
        "key": "washed_out_bridge",
        "title": "Washed-Out Footbridge",
        "desc": "Floodwaters tore away the timber planks; travellers ford the shallow gravel bar instead.",
        "travel_delay_seconds": 3,
    },
    {
        "key": "fresh_mud_tracks",
        "title": "Fresh Silt and Deep Tracks",
        "desc": "Wet grey silt coats the ruts, preserving crisp tracks of whatever crossed at dawn.",
        "travel_delay_seconds": 1,
    },
    {
        "key": "stranded_beast",
        "title": "Stranded Tide-Beast",
        "desc": "A salt-blinded reef predator lies wedged in the roadside ditch, snapping at passers-by.",
        "travel_delay_seconds": 0,
    },
    {
        "key": "fallen_timber",
        "title": "Fallen Storm Timber",
        "desc": "A storm-felled oak lies across the lane, turning the verge into a narrow detour.",
        "travel_delay_seconds": 2,
    },
    {
        "key": "exposed_cobbles",
        "title": "Exposed Old Cobbles",
        "desc": "The receding flood stripped away the turf to uncover an older Valenholm paving stone with a carved sigil.",
        "travel_delay_seconds": 0,
    },
    {
        "key": "salt_crusted_shrine",
        "title": "Salt-Crusted Wayside Shrine",
        "desc": "Kelp drapes a small stone shrine beside the road, leaving a handful of washed-up copper coins.",
        "travel_delay_seconds": 0,
    },
)

QUIET_ROAD_NAMED_BEASTS: Tuple[str, ...] = (
    "Old Redback the Briar-Boar",
    "Mirejaw the Ditch-Stalker",
    "Ash-Pelt the Lone Wolf",
    "Thornhorn the Road-Stag",
    "Siltback the Wayward Drake",
)

BUSY_ROAD_AMENITIES: Tuple[Dict[str, str], ...] = (
    {"kind": "travelling_merchant", "name": "Bram's Salt-Cart Peddler", "service": "torches, rations, and repair oil"},
    {"kind": "roadside_shrine", "name": "Wayfarer's Lantern Shrine", "service": "brief stamina blessing for travellers"},
    {"kind": "travelling_merchant", "name": "Tessa the Tinker", "service": "whetstones, bandages, and road maps"},
)


class LivingRoadTracker:
    """Tracks road traveler counts, traffic states, and post-flood road twists."""

    def __init__(
        self,
        window_seconds: float = 86400.0,
        quiet_threshold: int = 3,
        busy_threshold: int = 12,
    ) -> None:
        self.window_seconds = float(window_seconds)
        self.quiet_threshold = int(quiet_threshold)
        self.busy_threshold = int(busy_threshold)
        self._visits: Dict[str, List[Tuple[float, str]]] = {}
        self._twists: Dict[str, Dict[str, Any]] = {}

    def record_travel(self, road_id: str, player_id: str, timestamp: float) -> Dict[str, Any]:
        """Record a traveler passing along a road stretch."""
        rid = str(road_id)
        bucket = self._visits.setdefault(rid, [])
        bucket.append((float(timestamp), str(player_id)))
        self._prune(rid, float(timestamp))
        return self.get_road_status(rid, now=float(timestamp))

    def _prune(self, road_id: str, now: float) -> None:
        cutoff = float(now) - self.window_seconds
        bucket = self._visits.get(road_id, [])
        self._visits[road_id] = [(ts, pid) for ts, pid in bucket if ts >= cutoff]

    def get_road_status(self, road_id: str, now: Optional[float] = None) -> Dict[str, Any]:
        """Return traffic state, safety modifier, amenity, or quiet-road spawns."""
        rid = str(road_id)
        if now is not None:
            self._prune(rid, float(now))
        visits = self._visits.get(rid, [])
        traveler_count = len(visits)
        unique_travelers = len({pid for _, pid in visits})

        if traveler_count >= self.busy_threshold:
            state = ROAD_STATE_BUSY
            danger_modifier = 0.65
            amenity = copy.deepcopy(BUSY_ROAD_AMENITIES[_hash_int(f"amenity:{rid}") % len(BUSY_ROAD_AMENITIES)])
            named_beast = None
            rare_find_bonus = 0.0
        elif traveler_count <= self.quiet_threshold:
            state = ROAD_STATE_QUIET
            danger_modifier = 1.35
            amenity = None
            named_beast = QUIET_ROAD_NAMED_BEASTS[_hash_int(f"beast:{rid}") % len(QUIET_ROAD_NAMED_BEASTS)]
            rare_find_bonus = 0.30
        else:
            state = ROAD_STATE_MODERATE
            danger_modifier = 1.0
            amenity = None
            named_beast = None
            rare_find_bonus = 0.10

        return {
            "road_id": rid,
            "state": state,
            "traveler_count": traveler_count,
            "unique_travelers": unique_travelers,
            "danger_modifier": danger_modifier,
            "amenity": amenity,
            "named_beast": named_beast,
            "rare_find_bonus": rare_find_bonus,
            "post_flood_twist": copy.deepcopy(self._twists.get(rid)),
        }

    def apply_post_flood_twist(self, road_id: str, reboot_number: int) -> Dict[str, Any]:
        """Deterministically apply one post-flood twist per road after Submersion."""
        rid = str(road_id)
        idx = _hash_int(f"twist:{rid}:{int(reboot_number)}") % len(POST_FLOOD_ROAD_TWISTS)
        twist = copy.deepcopy(POST_FLOOD_ROAD_TWISTS[idx])
        twist["road_id"] = rid
        twist["reboot_number"] = int(reboot_number)
        self._twists[rid] = twist
        return copy.deepcopy(twist)


# ---------------------------------------------------------------- 3. 6-Category Travelling Encounter Director

ENCOUNTER_POOL: Dict[str, Tuple[Dict[str, str], ...]] = {
    "wildlife": (
        {"title": "Grazing Ridge-Elk", "text": "A pair of antlered elk lift their heads from the clover and bound into the mist."},
        {"title": "Creek-Bank Heron", "text": "A slate-blue heron spears a silver minnow in the roadside ditch."},
    ),
    "discovery": (
        {"title": "Half-Buried Milestone", "text": "Rain has uncovered a carved distance stone pointing toward an old smuggler's track."},
        {"title": "Lost Courier Satchel", "text": "A salt-stained leather pouch hangs from a thorn bush, still buckled shut."},
    ),
    "social": (
        {"title": "Wandering Tinker", "text": "A whistling tinker pauses by the verge, offering trail gossip for a handful of copper."},
        {"title": "Off-Duty Watch Patrol", "text": "Two Valenholm wardens share dried apples and warn of movement up the ridge."},
    ),
    "threat": (
        {"title": "Roadside Ambushers", "text": "Shadowed shapes step from behind a boulder, steel glinting across the lane."},
        {"title": "Territorial Stalker", "text": "A low growl rumbles from the scrub as a hungry predator blocks the ford."},
    ),
    "environmental": (
        {"title": "Sudden Salt-Squall", "text": "A brisk sea gust drives stinging spray across the road, cutting visibility for a minute."},
        {"title": "Sinking Wheel-Rut", "text": "Soft mud gives way beneath your boots, revealing a cold spring bubbling under the lane."},
    ),
    "story": (
        {"title": "Weathered Banner Rag", "text": "A torn strip of guild cloth flutters from a fence post, stitched with an old crest."},
        {"title": "Chalked Traveller's Sign", "text": "Three neat chalk marks on a culvert stone warn of a pack leader's new territory."},
    ),
}


class TravellingEncounterDirector:
    """Lightweight 6-category weighted encounter evaluator with cooldown pacing."""

    def __init__(
        self,
        base_trigger_chance: float = 0.22,
        cooldown_seconds: float = 180.0,
    ) -> None:
        self.base_trigger_chance = max(0.0, min(1.0, float(base_trigger_chance)))
        self.cooldown_seconds = float(cooldown_seconds)
        self._last_trigger: Dict[str, float] = {}

    def compute_weights(
        self,
        region: str = "valenholm",
        time_of_day: str = "day",
        dominant_moon: str = "silver",
        local_pressure: float = 0.0,
        reboot_law: str = "none",
        road_state: str = ROAD_STATE_MODERATE,
    ) -> Dict[str, float]:
        """Compute category weights across all 6 encounter categories."""
        weights: Dict[str, float] = {cat: 1.0 for cat in ENCOUNTER_CATEGORIES}
        pressure = max(0.0, min(1.0, float(local_pressure)))
        tod = str(time_of_day).lower()
        moon = str(dominant_moon).lower()
        law = str(reboot_law).lower()
        rstate = str(road_state).lower()
        reg = str(region).lower()

        # Time of day modulation.
        if tod == "night":
            weights["threat"] += 0.9
            weights["story"] += 0.4
            weights["social"] *= 0.5
        elif tod in ("dawn", "dusk"):
            weights["wildlife"] += 0.6
            weights["environmental"] += 0.4
        else:
            weights["social"] += 0.5
            weights["discovery"] += 0.3

        # Dominant moon modulation (Silver, Crimson, Umbral).
        if moon == "silver":
            weights["discovery"] += 0.7
            weights["social"] += 0.4
        elif moon == "crimson":
            weights["threat"] += 1.0
            weights["wildlife"] += 0.4
        elif moon == "umbral":
            weights["story"] += 0.9
            weights["environmental"] += 0.6

        # Local pressure modulation.
        weights["threat"] += pressure * 1.2
        weights["story"] += pressure * 0.5

        # Reboot law modulation.
        if law == "blood_tide":
            weights["threat"] += 0.8
        elif law == "merchants_peace":
            weights["social"] += 0.9
            weights["threat"] *= 0.7
        elif law == "umbral_veil":
            weights["story"] += 0.8
            weights["discovery"] += 0.5

        # Road traffic state modulation.
        if rstate == ROAD_STATE_BUSY:
            weights["social"] += 1.0
            weights["threat"] *= 0.6
        elif rstate == ROAD_STATE_QUIET:
            weights["discovery"] += 0.8
            weights["wildlife"] += 0.6
            weights["threat"] += 0.5
            weights["social"] *= 0.4

        # Subtle region flavor.
        if "frost" in reg or "peak" in reg:
            weights["environmental"] += 0.5
        elif "swamp" in reg or "marsh" in reg:
            weights["wildlife"] += 0.5

        return {k: round(max(0.05, v), 4) for k, v in weights.items()}

    def evaluate(
        self,
        player_id: str,
        road_id: str,
        now: float,
        region: str = "valenholm",
        time_of_day: str = "day",
        dominant_moon: str = "silver",
        local_pressure: float = 0.0,
        reboot_law: str = "none",
        road_state: str = ROAD_STATE_MODERATE,
        rng: Optional[random.Random] = None,
    ) -> Dict[str, Any]:
        """Evaluate whether a travelling encounter fires (controlled surprise)."""
        pid = str(player_id)
        last = self._last_trigger.get(pid)
        if last is not None and (float(now) - last) < self.cooldown_seconds:
            return {"triggered": False, "reason": "cooldown"}

        generator = rng if rng is not None else random.Random(_hash_int(f"enc:{pid}:{road_id}:{int(now)}"))
        pressure = max(0.0, min(1.0, float(local_pressure)))
        trigger_chance = min(0.55, self.base_trigger_chance + pressure * 0.12)
        if road_state == ROAD_STATE_QUIET:
            trigger_chance = min(0.60, trigger_chance + 0.06)

        roll = generator.random()
        if roll >= trigger_chance:
            return {"triggered": False, "reason": "quiet_stretch", "roll": round(roll, 4)}

        weights = self.compute_weights(
            region=region,
            time_of_day=time_of_day,
            dominant_moon=dominant_moon,
            local_pressure=pressure,
            reboot_law=reboot_law,
            road_state=road_state,
        )
        total = sum(weights.values())
        pick = generator.random() * total
        chosen_cat = ENCOUNTER_CATEGORIES[-1]
        running = 0.0
        for cat in ENCOUNTER_CATEGORIES:
            running += weights[cat]
            if pick <= running:
                chosen_cat = cat
                break

        pool = ENCOUNTER_POOL[chosen_cat]
        template = pool[int(generator.random() * len(pool)) % len(pool)]
        self._last_trigger[pid] = float(now)

        return {
            "triggered": True,
            "category": chosen_cat,
            "title": template["title"],
            "text": template["text"],
            "road_id": str(road_id),
            "dominant_moon": dominant_moon,
            "weights": weights,
        }


# ---------------------------------------------------------------- 4. Player Cairns & Cartographer Waystones

@dataclass
class RoadCairn:
    cairn_id: str
    road_id: str
    author: str
    line_text: str
    created_reboot: int
    durability_floods: int = DEFAULT_CAIRN_FLOOD_DURABILITY
    is_waystone: bool = False
    elevated_by: Optional[str] = None
    elevated_reboot: Optional[int] = None
    discovery_bonus_pct: int = 0
    mapping_bonus_xp: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cairn_id": self.cairn_id,
            "road_id": self.road_id,
            "author": self.author,
            "line_text": self.line_text,
            "created_reboot": self.created_reboot,
            "durability_floods": self.durability_floods,
            "is_waystone": self.is_waystone,
            "elevated_by": self.elevated_by,
            "elevated_reboot": self.elevated_reboot,
            "discovery_bonus_pct": self.discovery_bonus_pct,
            "mapping_bonus_xp": self.mapping_bonus_xp,
        }


class CairnRegistry:
    """Manages player-stacked road Cairns and permanent Cartographer Waystones."""

    def __init__(self) -> None:
        self._cairns: Dict[str, RoadCairn] = {}
        self._counter: int = 0

    def stack_cairn(
        self,
        road_id: str,
        author: str,
        line_text: str,
        reboot_number: int,
    ) -> Dict[str, Any]:
        """Stack a Cairn with one short line of text."""
        if "\n" in str(line_text or "") or "\r" in str(line_text or ""):
            return {"ok": False, "reason": "must_be_single_line"}
        cleaned = _clean_text(line_text)
        if len(cleaned) < MIN_CAIRN_CHARS:
            return {"ok": False, "reason": "too_short"}
        if len(cleaned) > MAX_CAIRN_CHARS:
            return {"ok": False, "reason": "too_long"}
        lower = cleaned.lower()
        for marker in SLOP_MARKERS:
            if marker in lower:
                return {"ok": False, "reason": "rejected_filler"}

        self._counter += 1
        cid = f"cairn_{self._counter}"
        cairn = RoadCairn(
            cairn_id=cid,
            road_id=str(road_id),
            author=_clean_text(author),
            line_text=cleaned,
            created_reboot=int(reboot_number),
        )
        self._cairns[cid] = cairn
        return {"ok": True, "cairn": cairn.to_dict()}

    def elevate_to_waystone(
        self,
        cairn_id: str,
        cartographer_name: str,
        reboot_number: int,
        is_cartographer: bool = True,
    ) -> Dict[str, Any]:
        """Cartographer elevates a Cairn into a permanent Waystone."""
        if not is_cartographer:
            return {"ok": False, "reason": "cartographer_required"}
        cairn = self._cairns.get(cairn_id)
        if cairn is None:
            return {"ok": False, "reason": "cairn_not_found"}
        if cairn.is_waystone:
            return {"ok": False, "reason": "already_waystone"}

        cairn.is_waystone = True
        cairn.elevated_by = _clean_text(cartographer_name)
        cairn.elevated_reboot = int(reboot_number)
        cairn.durability_floods = 999999
        cairn.discovery_bonus_pct = 10
        cairn.mapping_bonus_xp = 250
        return {"ok": True, "waystone": cairn.to_dict()}

    def apply_flood_weathering(self, reboot_number: int) -> Dict[str, Any]:
        """Weather ordinary Cairns after a Great Submersion; Waystones endure forever."""
        weathered_away: List[str] = []
        survived: List[str] = []
        waystones: List[str] = []

        for cid in list(self._cairns.keys()):
            cairn = self._cairns[cid]
            if cairn.is_waystone:
                waystones.append(cid)
                continue
            cairn.durability_floods -= 1
            if cairn.durability_floods <= 0:
                del self._cairns[cid]
                weathered_away.append(cid)
            else:
                survived.append(cid)

        return {
            "reboot_number": int(reboot_number),
            "weathered_away": weathered_away,
            "survived_cairns": survived,
            "permanent_waystones": waystones,
        }

    def read_cairns(
        self,
        road_id: str,
        reader_is_cartographer: bool = False,
        current_reboot: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """List readable Cairns and Waystones on a road."""
        out: List[Dict[str, Any]] = []
        for cairn in self._cairns.values():
            if cairn.road_id != str(road_id):
                continue
            item = cairn.to_dict()
            if reader_is_cartographer:
                age = (int(current_reboot) - cairn.created_reboot) if current_reboot is not None else 0
                item["cartographer_note"] = (
                    f"Stacked in Reboot {cairn.created_reboot} (age: {max(0, age)} floods). "
                    + ("Permanent Waystone." if cairn.is_waystone else f"{cairn.durability_floods} floods before weathering.")
                )
            out.append(item)
        return out


# ---------------------------------------------------------------- 5. 3-Part Organic World Unlocks

@dataclass
class OrganicUnlock:
    unlock_id: str
    name: str
    kind: str  # race, guild, guildmaster, area
    stage: str = UNLOCK_STAGE_FIND
    stage_progress: int = 0
    base_threshold: int = 10
    opened_day: int = 0
    opened_reboot: int = 0
    unlocked: bool = False
    unlocked_via: Optional[str] = None
    stage_completers: Dict[str, str] = field(default_factory=dict)
    contributors: Dict[str, int] = field(default_factory=dict)
    founders: List[str] = field(default_factory=list)
    founder_title: str = ""
    reward_silver: int = 1000
    reward_task_points: int = 50

    def to_dict(self) -> Dict[str, Any]:
        return {
            "unlock_id": self.unlock_id,
            "name": self.name,
            "kind": self.kind,
            "stage": self.stage,
            "stage_progress": self.stage_progress,
            "base_threshold": self.base_threshold,
            "unlocked": self.unlocked,
            "unlocked_via": self.unlocked_via,
            "stage_completers": dict(self.stage_completers),
            "contributors": dict(self.contributors),
            "founders": list(self.founders),
            "founder_title": self.founder_title,
            "reward_silver": self.reward_silver,
            "reward_task_points": self.reward_task_points,
        }


class OrganicUnlockTracker:
    """Manages 3-part organic unlocks: FIND -> PROVE -> STRIKE (on a Last Night)."""

    def __init__(self) -> None:
        self._unlocks: Dict[str, OrganicUnlock] = {}

    def register_unlock(
        self,
        unlock_id: str,
        name: str,
        kind: str,
        base_threshold: int = 10,
        opened_day: int = 0,
        opened_reboot: int = 0,
        reward_silver: int = 1000,
        reward_task_points: int = 50,
    ) -> Dict[str, Any]:
        k = str(kind).lower()
        if k not in UNLOCK_KINDS:
            raise ValueError(f"Unsupported unlock kind: {kind}")
        clean_name = _clean_text(name)
        entry = OrganicUnlock(
            unlock_id=str(unlock_id),
            name=clean_name,
            kind=k,
            base_threshold=max(1, int(base_threshold)),
            opened_day=int(opened_day),
            opened_reboot=int(opened_reboot),
            founder_title=f"Founder of {clean_name}",
            reward_silver=int(reward_silver),
            reward_task_points=int(reward_task_points),
        )
        self._unlocks[entry.unlock_id] = entry
        return entry.to_dict()

    @staticmethod
    def scaled_threshold(base_threshold: int, active_player_count: int) -> int:
        """Scale stage threshold so a solo player can finish on a quiet server."""
        players = max(1, int(active_player_count))
        if players == 1:
            return max(1, int(round(base_threshold * 0.2)))
        if players <= 5:
            return max(2, int(round(base_threshold * (0.35 + 0.13 * (players - 1)))))
        return int(round(base_threshold * (1.0 + (players - 5) * 0.12)))

    def contribute(
        self,
        unlock_id: str,
        account_id: str,
        amount: int = 1,
        active_player_count: int = 1,
        is_last_night: bool = False,
    ) -> Dict[str, Any]:
        """Record progress on the current stage of an Organic Unlock."""
        u = self._unlocks.get(unlock_id)
        if u is None:
            return {"ok": False, "reason": "unlock_not_found"}
        if u.unlocked:
            return {"ok": False, "reason": "already_unlocked"}

        acct = str(account_id)
        amt = max(1, int(amount))
        threshold = self.scaled_threshold(u.base_threshold, active_player_count)

        # Stage 3 (STRIKE) requires The Last Night.
        if u.stage == UNLOCK_STAGE_STRIKE and not is_last_night:
            return {
                "ok": False,
                "reason": "requires_last_night",
                "stage": u.stage,
                "threshold": threshold,
            }

        # On multi-player servers, no single account can finish more than one stage alone.
        if int(active_player_count) >= 2:
            would_complete = (u.stage_progress + amt) >= threshold
            already_completed_stages = [
                st for st, completer in u.stage_completers.items() if completer == acct
            ]
            if would_complete and len(already_completed_stages) >= 1:
                return {
                    "ok": False,
                    "reason": "single_account_stage_limit",
                    "completed_stages": already_completed_stages,
                    "stage": u.stage,
                }

        u.stage_progress += amt
        u.contributors[acct] = u.contributors.get(acct, 0) + amt
        if acct not in u.founders:
            u.founders.append(acct)

        stage_completed = False
        if u.stage_progress >= threshold:
            stage_completed = True
            u.stage_completers[u.stage] = acct
            u.stage_progress = 0
            if u.stage == UNLOCK_STAGE_FIND:
                u.stage = UNLOCK_STAGE_PROVE
            elif u.stage == UNLOCK_STAGE_PROVE:
                u.stage = UNLOCK_STAGE_STRIKE
            elif u.stage == UNLOCK_STAGE_STRIKE:
                u.stage = UNLOCK_STAGE_OPEN
                u.unlocked = True
                u.unlocked_via = "organic_three_stage"

        return {
            "ok": True,
            "unlock_id": u.unlock_id,
            "stage": u.stage,
            "stage_progress": u.stage_progress,
            "threshold": threshold,
            "stage_completed": stage_completed,
            "unlocked": u.unlocked,
            "unlocked_via": u.unlocked_via,
            "founders": list(u.founders),
            "rewards": (
                {
                    "founder_title": u.founder_title,
                    "reward_silver": u.reward_silver,
                    "reward_task_points": u.reward_task_points,
                }
                if u.unlocked
                else None
            ),
        }

    def check_auto_open(
        self,
        unlock_id: str,
        current_day: int,
        current_reboot: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Auto-open an unlock after 2 weeks (14 days or 2 reboots) so the roadmap never stalls."""
        u = self._unlocks.get(unlock_id)
        if u is None:
            return {"ok": False, "reason": "unlock_not_found"}
        if u.unlocked:
            return {"ok": True, "auto_opened": False, "unlocked": True, "unlocked_via": u.unlocked_via}

        days_elapsed = int(current_day) - u.opened_day
        reboots_elapsed = (int(current_reboot) - u.opened_reboot) if current_reboot is not None else 0

        if days_elapsed >= AUTO_OPEN_DAYS or reboots_elapsed >= AUTO_OPEN_REBOOTS:
            u.stage = UNLOCK_STAGE_OPEN
            u.unlocked = True
            u.unlocked_via = "auto_open_fallback"
            return {
                "ok": True,
                "auto_opened": True,
                "unlocked": True,
                "unlocked_via": u.unlocked_via,
                "days_elapsed": days_elapsed,
                "reboots_elapsed": reboots_elapsed,
            }
        return {
            "ok": True,
            "auto_opened": False,
            "unlocked": False,
            "days_remaining": max(0, AUTO_OPEN_DAYS - days_elapsed),
        }

    def get_unlock(self, unlock_id: str) -> Optional[Dict[str, Any]]:
        u = self._unlocks.get(unlock_id)
        return u.to_dict() if u else None


# ---------------------------------------------------------------- 6. Chronicle Fact/Rumour/Prediction & Event-Tagged NPC Chatter

class ChronicleEditorialBoard:
    """Separates Valenholm Chronicle entries into FACT, RUMOUR, and PREDICTION."""

    def __init__(self, issue_number: int = 1) -> None:
        self.issue_number = int(issue_number)
        self._entries: List[Dict[str, Any]] = []
        self._counter: int = 0

    def add_fact(self, headline: str, body: str, event_tag: str = "world_event") -> Dict[str, Any]:
        return self._add_entry(ENTRY_FACT, headline, body, author="Valenholm Editors", verified=True, event_tag=event_tag)

    def add_prediction(self, headline: str, body: str, event_tag: str = "forecast") -> Dict[str, Any]:
        return self._add_entry(ENTRY_PREDICTION, headline, body, author="Harbour Alchemists", verified=False, event_tag=event_tag)

    def submit_player_rumour(self, player_name: str, text: str, event_tag: str = "player_tip") -> Dict[str, Any]:
        """Player submissions ALWAYS begin as unverified RUMOUR."""
        cleaned = _clean_text(text)
        if len(cleaned) < 10:
            return {"ok": False, "reason": "rumour_too_short"}
        lower = cleaned.lower()
        for marker in SLOP_MARKERS:
            if marker in lower:
                return {"ok": False, "reason": "rejected_filler"}
        entry = self._add_entry(
            ENTRY_RUMOUR,
            headline=f"Word from {_clean_text(player_name)}",
            body=cleaned,
            author=_clean_text(player_name),
            verified=False,
            event_tag=event_tag,
        )
        return {"ok": True, "entry": entry}

    def verify_rumour(self, entry_id: str, editor_note: str = "") -> Dict[str, Any]:
        """Promote an unverified RUMOUR to a verified FACT."""
        for entry in self._entries:
            if entry["entry_id"] == entry_id:
                entry["entry_type"] = ENTRY_FACT
                entry["verified"] = True
                if editor_note:
                    entry["editor_note"] = _clean_text(editor_note)
                return {"ok": True, "entry": copy.deepcopy(entry)}
        return {"ok": False, "reason": "entry_not_found"}

    def list_by_type(self, entry_type: str) -> List[Dict[str, Any]]:
        etype = str(entry_type).upper()
        if etype not in CHRONICLE_ENTRY_TYPES:
            raise ValueError(f"Invalid entry_type: {entry_type}")
        return [copy.deepcopy(e) for e in self._entries if e["entry_type"] == etype]

    def build_issue_sections(self) -> Dict[str, Any]:
        return {
            "issue_number": self.issue_number,
            "publication": "The Valenholm Chronicle",
            ENTRY_FACT: self.list_by_type(ENTRY_FACT),
            ENTRY_RUMOUR: self.list_by_type(ENTRY_RUMOUR),
            ENTRY_PREDICTION: self.list_by_type(ENTRY_PREDICTION),
        }

    def _add_entry(
        self,
        entry_type: str,
        headline: str,
        body: str,
        author: str,
        verified: bool,
        event_tag: str,
    ) -> Dict[str, Any]:
        self._counter += 1
        rec = {
            "entry_id": f"chron_{self.issue_number}_{self._counter}",
            "issue_number": self.issue_number,
            "entry_type": entry_type,
            "headline": _clean_text(headline),
            "body": _clean_text(body),
            "author": _clean_text(author),
            "verified": bool(verified),
            "event_tag": str(event_tag),
        }
        self._entries.append(rec)
        return copy.deepcopy(rec)


AUTHORED_NPC_CHATTER: Dict[str, Dict[str, str]] = {
    "last_night_approaching": {
        "innkeeper": "Finish your mug and pack dry boots. The bells are ringing early and the summit trail fills fast.",
        "guard": "Keep moving uphill if the surf tops the quay. Nobody gets left behind if they make the ridge.",
        "default": "Three moons rising together means the sea will climb before midnight.",
    },
    "boss_slain": {
        "innkeeper": "Half the taproom still smells of brine from the summit fight. First round is on the house for the survivors.",
        "guard": "Word from the peak says the Tide-Risen beast broke before dawn. Good steel held the line.",
        "default": "Folk are still singing about the beast that fell on the high crags.",
    },
    "waystone_raised": {
        "innkeeper": "A Cartographer set a fresh Waystone out on the highway. Travellers come in dry-shod and smiling now.",
        "guard": "That new Waystone saves our scouts half an hour in fog.",
        "default": "Someone turned an old pile of stones into a proper Waystone along the road.",
    },
    "quiet_road_beast": {
        "innkeeper": "Nobody walked the north lane all week, and now a named beast claims the bridge.",
        "guard": "Quiet roads breed bold predators. Take a lantern and a partner if you head out there.",
        "default": "The quiet stretch outside town has grown wilder since the last flood.",
    },
    "organic_unlock_opened": {
        "innkeeper": "Did you hear? The realm finally cracked the seal on a new path. Founders are drinking free tonight.",
        "guard": "New banners are already marching through Valenholm's gate.",
        "default": "A long-shut door in the realm finally swung open.",
    },
    "post_flood_twist": {
        "innkeeper": "The tide moved half the timber off the south ford again. Check your footing out there.",
        "guard": "Every flood rearranges one stretch of road. Our patrol maps are fresh off the ink.",
        "default": "The receding water left the roads looking different than yesterday.",
    },
}

DEFAULT_SHORT_GREETINGS: Dict[str, str] = {
    "innkeeper": "Stew is hot and the hearth is dry.",
    "guard": "Stay alert on the cobbles, traveller.",
    "default": "Safe roads to you.",
}


class NpcChatterDirector:
    """Authored event-tagged NPC chatter with 1-story-per-NPC-per-issue cooldown.

    Zero LLM calls: purely deterministic authored variants.
    """

    def __init__(self, chatter_bank: Optional[Dict[str, Dict[str, str]]] = None) -> None:
        self._bank = copy.deepcopy(chatter_bank) if chatter_bank else copy.deepcopy(AUTHORED_NPC_CHATTER)
        self._heard: set[Tuple[str, str, int]] = set()

    def speak(
        self,
        npc_id: str,
        npc_role: str,
        player_id: str,
        issue_number: int,
        active_event_tags: Iterable[str],
    ) -> Dict[str, Any]:
        """Return one authored event story per NPC per player per Chronicle issue."""
        key = (str(npc_id), str(player_id), int(issue_number))
        role = str(npc_role or "default").lower()

        if key in self._heard:
            greeting = DEFAULT_SHORT_GREETINGS.get(role, DEFAULT_SHORT_GREETINGS["default"])
            return {
                "told_story": False,
                "reason": "issue_cooldown",
                "npc_id": str(npc_id),
                "issue_number": int(issue_number),
                "line": greeting,
            }

        matching_tags = [t for t in active_event_tags if t in self._bank]
        if not matching_tags:
            greeting = DEFAULT_SHORT_GREETINGS.get(role, DEFAULT_SHORT_GREETINGS["default"])
            return {
                "told_story": False,
                "reason": "no_matching_event",
                "npc_id": str(npc_id),
                "issue_number": int(issue_number),
                "line": greeting,
            }

        chosen_tag = matching_tags[_hash_int(f"npc:{npc_id}:{issue_number}") % len(matching_tags)]
        variants = self._bank[chosen_tag]
        line = variants.get(role, variants.get("default", DEFAULT_SHORT_GREETINGS["default"]))
        self._heard.add(key)

        return {
            "told_story": True,
            "event_tag": chosen_tag,
            "npc_id": str(npc_id),
            "issue_number": int(issue_number),
            "line": line,
        }
