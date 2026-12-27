"""
HOLM audio cues: zone soundtracks, grounded sound effects, and the Suno manifest.

Pure Python with no Evennia imports, so it can be unit tested on its own and
imported later by the live command layer.

The server decides WHAT should be heard and WHEN. It sends small out-of-band
payloads of the form {"type": "audio_cue", ...} to the web client, for example
with caller.msg(audio_cue=payload). The browser plugin
(web/static/webclient/js/plugins/holm_audio.js) decides HOW to play it: it uses
the Suno MP3 or OGG file when one has been dropped into /static/audio/, and
otherwise falls back to restrained Web Audio synthesis for sound effects.

Design rules carried over from Sebastian's music notes:
- Diablo II grade dark fantasy zone music, plus Bardcore (medieval rock) for
  live Bard gigs in the Valenholm pub.
- Grounded, spouse-safe sound effects. No cartoon screams and no noise spam.
- Rare monster grunts, crisp steel and block hits, coin clinks, level-up
  chimes, and clear warning pings for boss telegraphs and volatile misfires.
- Every cue has a cooldown so repeated events never turn into a wall of noise.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

MUSIC_DIR = "/static/audio/music/"
SFX_DIR = "/static/audio/sfx/"

# Urgent cues must stay responsive even in spouse-safe mode, because the
# player needs them in time to react (dodge, block, or type cs).
URGENT_CUES = frozenset({"boss_telegraph_ping", "volatile_misfire_warning", "cast_stop_snap"})

# Spouse-safe mode never lets a non-urgent cue repeat faster than this.
SPOUSE_SAFE_MIN_COOLDOWN_S = 0.35
# Monster grunts are rare by design.
MONSTER_GRUNT_MIN_COOLDOWN_S = 6.0


def _music(track_id, label, volume, crossfade_ms, prompt, mood):
    return {
        "track_id": track_id,
        "label": label,
        "file_path": MUSIC_DIR + track_id + ".mp3",
        "ogg_path": MUSIC_DIR + track_id + ".ogg",
        "loop": True,
        "default_volume": volume,
        "crossfade_ms": crossfade_ms,
        "mood": mood,
        "suno_prompt": prompt,
    }


SOUNDTRACK_ZONES: Dict[str, dict] = {
    "valenholm_hub": _music(
        "valenholm_hub", "Valenholm, Last City Above the Tide", 0.55, 3000,
        "Dark fantasy town theme, instrumental, slow hurdy-gurdy and lute over warm low strings, "
        "distant harbour bells, hopeful but weary, a last city on high ground above a drowned world, "
        "Diablo II town music feel, seamless loop, no vocals",
        "safe, weary hope",
    ),
    "valenholm_pub_bardcore": _music(
        "valenholm_pub_bardcore", "The Drowned Lantern, Live Bard Gig", 0.6, 2000,
        "Bardcore medieval rock, live tavern gig, driving frame drums, fiddle, lute and bagpipes with "
        "crunchy distorted lute riffs, music with rocks in it, rowdy crowd claps kept low in the mix, "
        "festive and swaggering, seamless loop",
        "rowdy, festive",
    ),
    "old_sewers": _music(
        "old_sewers", "The Old Sewers of Valenholm", 0.45, 3500,
        "Dark ambient dungeon, instrumental, dripping water echoes, low bowed contrabass, sparse "
        "damp stone percussion, uneasy and claustrophobic but quiet, Diablo II sewer atmosphere, "
        "seamless loop, no vocals",
        "damp, uneasy",
    ),
    "sunken_ossuary": _music(
        "sunken_ossuary", "The Sunken Ossuary of Valenholm", 0.45, 4000,
        "Gothic dark fantasy, instrumental, distant boys choir pad, bone chimes, slow pipe organ "
        "pedal notes, candlelit crypt under black water, mournful and sacred, seamless loop",
        "mournful, sacred",
    ),
    "emerald_forests": _music(
        "emerald_forests", "The Emerald Forests", 0.5, 3500,
        "Dark fantasy forest, instrumental, wooden flute and harp over soft strings, light hand "
        "drums, birdsong faint and far, ancient and watchful, gentle exploration mood, seamless loop",
        "ancient, watchful",
    ),
    "misty_marshes": _music(
        "misty_marshes", "The Misty Marshes", 0.45, 4000,
        "Swamp ambient, instrumental, slow duduk melody, croaking frogs low in the mix, bowed saw, "
        "murky drones, fog rolling over still water, mysterious and heavy, seamless loop",
        "murky, mysterious",
    ),
    "highland_hills": _music(
        "highland_hills", "The Highland Hills", 0.5, 3500,
        "Celtic dark folk, instrumental, uilleann pipes and bodhran, open wind, wide strings, "
        "lonely highland ridges under grey sky, proud and windswept, seamless loop",
        "windswept, proud",
    ),
    "sky_castles": _music(
        "sky_castles", "The Sky Castles of Aethelgard", 0.55, 4000,
        "Ethereal high fantasy, instrumental, soaring choir pad, glass harmonica, harp arpeggios, "
        "high strings, floating marble castles above a sea of cloud, awe and quiet danger, seamless loop",
        "awe, high altitude",
    ),
    "volcanic_rifts": _music(
        "volcanic_rifts", "The Volcanic Rifts", 0.55, 3000,
        "Heavy dark fantasy, instrumental, deep taiko drums, grinding low brass, crackling embers, "
        "distorted cello, molten rifts and heat haze, oppressive and driving, seamless loop",
        "oppressive, driving",
    ),
    "hell_underworld": _music(
        "hell_underworld", "The Underworld Below the Flood", 0.55, 4000,
        "Infernal dark ambient, instrumental, detuned choir, chains and iron groans, sub bass drones, "
        "slow ritual drums, dread without jump scares, Diablo II hell atmosphere, seamless loop",
        "dread, ritual",
    ),
    "last_night_flood": _music(
        "last_night_flood", "The Last Night Flood", 0.5, 5000,
        "Cataclysm ambient, instrumental, rising dark water, deep swelling strings, tolling bell, "
        "distant thunder, the night the sea swallowed the old kingdoms, solemn and vast, seamless loop",
        "solemn, vast",
    ),
    "boss_arena": _music(
        "boss_arena", "Boss Arena", 0.65, 1500,
        "Epic boss battle, instrumental, pounding war drums, staccato strings, brass stabs, dark "
        "choir hits, relentless tension with clear rhythmic pulse, Diablo II boss fight energy, "
        "seamless loop",
        "tense, relentless",
    ),
    "coastal_coves": _music(
        "coastal_coves", "The Coastal Beaches and Coves", 0.45, 4000,
        "Coastal dark folk, instrumental, slow surf, nylon guitar and tin whistle, soft strings, "
        "salt wind over rocky coves, calm with a hint of loss, seamless loop",
        "calm, salt wind",
    ),
    "deep_caverns": _music(
        "deep_caverns", "The Subterranean Caverns", 0.45, 4000,
        "Cavern ambient, instrumental, echoing water drops, low crystal tones, bowed bass, distant "
        "rumble, vast darkness under the mountains, hushed and tense, seamless loop",
        "hushed, tense",
    ),
    "spider_hollows": _music(
        "spider_hollows", "The Weeping Spider-Hollows", 0.45, 3500,
        "Creeping dark fantasy, instrumental, plucked pizzicato strings like silk threads, high "
        "tremolo violin, soft wet percussion, webs trembling in the dark, nervous and quiet, seamless loop",
        "nervous, creeping",
    ),
    "shadow_keeps": _music(
        "shadow_keeps", "The Shadow Keeps", 0.5, 3500,
        "Brooding gothic, instrumental, cold pipe organ, slow military snare, low male choir hum, "
        "black stone keeps under a starless sky, stern and menacing, seamless loop",
        "stern, menacing",
    ),
}


def _sfx(cue_id, label, cooldown_s, volume, duck_music, synth, prompt, category, urgent=False):
    return {
        "cue_id": cue_id,
        "label": label,
        "category": category,
        "file_path": SFX_DIR + cue_id + ".mp3",
        "ogg_path": SFX_DIR + cue_id + ".ogg",
        "cooldown_s": cooldown_s,
        "default_volume": volume,
        "duck_music": duck_music,
        "urgent": urgent,
        "synth_profile": synth,
        "suno_prompt": prompt,
    }


def _tone(kind, freqs, duration_s, wave="sine", attack_s=0.005, noise=0.0, sweep_to=None, **extra):
    profile = {
        "kind": kind,
        "freqs_hz": list(freqs),
        "duration_s": duration_s,
        "wave": wave,
        "attack_s": attack_s,
        "noise": noise,
    }
    if sweep_to is not None:
        profile["sweep_to_hz"] = sweep_to
    profile.update(extra)
    return profile


SFX_CUES: Dict[str, dict] = {
    "sword_hit": _sfx(
        "sword_hit", "Sword Hit", 0.6, 0.55, 0.0,
        _tone("impact", [1800, 2600], 0.12, wave="triangle", noise=0.55, sweep_to=900),
        "Single realistic sword strike on leather and mail, short crisp steel contact, dry, no voice, under 1 second",
        "combat",
    ),
    "heavy_crit": _sfx(
        "heavy_crit", "Heavy Critical Hit", 1.2, 0.7, 0.25,
        _tone("impact", [120, 900, 2400], 0.35, wave="triangle", noise=0.7, sweep_to=60),
        "Heavy critical weapon blow, deep thud with a sharp steel crack, weighty and grounded, no voice, under 1 second",
        "combat",
    ),
    "shield_block": _sfx(
        "shield_block", "Shield Block", 0.6, 0.6, 0.0,
        _tone("impact", [420, 1150, 2300], 0.22, wave="square", noise=0.35, sweep_to=300),
        "Sword striking a wooden shield with iron rim, solid dull knock with short metallic ring, no voice",
        "combat",
    ),
    "dodge_whoosh": _sfx(
        "dodge_whoosh", "Dodge", 0.6, 0.4, 0.0,
        _tone("whoosh", [600], 0.25, noise=1.0, sweep_to=2400, filter="bandpass"),
        "Quick cloth and air whoosh of a fighter sidestepping, soft and short, no voice",
        "combat",
    ),
    "parry_ring": _sfx(
        "parry_ring", "Parry", 0.6, 0.55, 0.0,
        _tone("ring", [3100, 4650, 6200], 0.45, wave="sine", noise=0.15),
        "Two steel blades sliding and ringing off each other in a clean parry, bright short ring, no voice",
        "combat",
    ),
    "monster_grunt": _sfx(
        "monster_grunt", "Monster Grunt", 6.0, 0.4, 0.0,
        _tone("grunt", [95, 140], 0.3, wave="sawtooth", attack_s=0.03, noise=0.25, sweep_to=70),
        "Low realistic creature grunt of effort, short and guttural, natural animal sound, not a scream, under 1 second",
        "combat",
    ),
    "monster_death": _sfx(
        "monster_death", "Monster Falls", 1.0, 0.55, 0.15,
        _tone("thud", [70, 110], 0.5, wave="sine", noise=0.4, sweep_to=40),
        "Body collapsing onto stone floor, heavy muffled thud with light armour rattle, no scream, under 2 seconds",
        "combat",
    ),
    "ogre_clobber_tinnitus": _sfx(
        "ogre_clobber_tinnitus", "Ogre Clobber, Ringing Ears", 4.0, 0.5, 0.5,
        _tone("tinnitus", [6200], 1.6, wave="sine", attack_s=0.02, muffled=True),
        "Heavy blunt club impact followed by a brief high ringing in the ears that fades out, stunned feeling, no voice, about 2 seconds",
        "combat",
    ),
    "boss_telegraph_ping": _sfx(
        "boss_telegraph_ping", "Boss Telegraph Warning", 1.0, 0.7, 0.35,
        _tone("ping", [880, 1320], 0.5, wave="sine", repeat=2, repeat_gap_s=0.18),
        "Clear distinct warning ping, two rising bell tones, alerts the player that a boss is winding up a big attack, no voice",
        "combat", urgent=True,
    ),
    "volatile_crystal_crackle": _sfx(
        "volatile_crystal_crackle", "Volatile Crystal Crackle", 2.0, 0.4, 0.0,
        _tone("crackle", [2400, 3600], 0.6, noise=0.8, filter="highpass", pops=6),
        "Unstable magic crystal crackling with energy, small sharp electrical ticks, tense but quiet, no voice",
        "combat",
    ),
    "volatile_misfire_warning": _sfx(
        "volatile_misfire_warning", "Misfire Warning, Type cs", 0.25, 0.75, 0.45,
        _tone("alarm", [1500, 1500, 1900], 0.45, wave="square", repeat=3, repeat_gap_s=0.1),
        "Urgent short alarm ping, three fast pulsing tones, warns a spell is about to misfire so the caster can stop it, no voice",
        "combat", urgent=True,
    ),
    "volatile_backfire_boom": _sfx(
        "volatile_backfire_boom", "Volatile Backfire", 1.5, 0.75, 0.5,
        _tone("boom", [55, 90], 0.9, wave="sine", noise=0.6, sweep_to=30),
        "Magic crystal backfire, deep concussive boom with crackling shards, powerful but not distorted, no voice, under 2 seconds",
        "combat",
    ),
    "cast_stop_snap": _sfx(
        "cast_stop_snap", "Cast Stop", 0.3, 0.55, 0.1,
        _tone("snap", [1200, 1800], 0.15, wave="triangle", noise=0.3, sweep_to=400),
        "Crisp snap of a spell being cut off, like a taut string released, short relief feeling, no voice",
        "combat", urgent=True,
    ),
    "coin_clink": _sfx(
        "coin_clink", "Coins Picked Up", 0.5, 0.45, 0.0,
        _tone("clink", [4200, 5600, 7100], 0.3, wave="sine", noise=0.05),
        "A few silver coins clinking into a leather purse, light and pleasant, no voice",
        "world",
    ),
    "moon_crystal_ping": _sfx(
        "moon_crystal_ping", "Moon Crystal Found", 1.0, 0.5, 0.1,
        _tone("chime", [1568, 2093, 3136], 0.9, wave="sine", attack_s=0.01),
        "Delicate glassy crystal chime, soft shimmering ping with long gentle tail, magical and calm, no voice",
        "world",
    ),
    "level_up_chime": _sfx(
        "level_up_chime", "Level Up", 3.0, 0.65, 0.4,
        _tone("chime", [523, 659, 784, 1047], 1.4, wave="triangle", attack_s=0.01, arpeggio=True),
        "Rewarding level up chime, warm rising harp and bell arpeggio, triumphant but tasteful, no voice, about 2 seconds",
        "world",
    ),
    "bardcore_chord": _sfx(
        "bardcore_chord", "Bard Chord", 2.0, 0.5, 0.2,
        _tone("chord", [147, 220, 294, 370], 1.2, wave="sawtooth", attack_s=0.02),
        "Single strummed medieval rock power chord on lute with frame drum hit, bardcore flourish, no voice",
        "world",
    ),
    "room_footstep": _sfx(
        "room_footstep", "Footsteps", 1.5, 0.25, 0.0,
        _tone("step", [160, 320], 0.12, wave="sine", noise=0.5, steps=2, repeat_gap_s=0.22),
        "Two quiet leather boot footsteps on stone, subtle, no voice",
        "world",
    ),
}


def clamp_volume(value, default=1.0) -> float:
    """Return value clamped to 0.0 to 1.0. Bad input falls back to default."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        v = float(default)
    if v != v:  # NaN
        v = float(default)
    return max(0.0, min(1.0, v))


@dataclass
class AudioPreferences:
    """Per-player audio settings. Volumes are clamped to 0.0 to 1.0."""

    enabled: bool = True
    master_volume: float = 0.8
    music_volume: float = 0.7
    sfx_volume: float = 0.8
    spouse_safe_mode: bool = True
    muted: bool = False

    def __post_init__(self):
        self.normalize()

    def normalize(self) -> "AudioPreferences":
        self.enabled = bool(self.enabled)
        self.spouse_safe_mode = bool(self.spouse_safe_mode)
        self.muted = bool(self.muted)
        self.master_volume = clamp_volume(self.master_volume, 0.8)
        self.music_volume = clamp_volume(self.music_volume, 0.7)
        self.sfx_volume = clamp_volume(self.sfx_volume, 0.8)
        return self

    @property
    def silent(self) -> bool:
        return (not self.enabled) or self.muted or self.master_volume <= 0.0

    def effective_music_volume(self, track_default: float) -> float:
        if self.silent:
            return 0.0
        return round(clamp_volume(self.master_volume * self.music_volume * clamp_volume(track_default)), 4)

    def effective_sfx_volume(self, cue_default: float) -> float:
        if self.silent or self.sfx_volume <= 0.0:
            return 0.0
        return round(clamp_volume(self.master_volume * self.sfx_volume * clamp_volume(cue_default)), 4)

    def to_dict(self) -> dict:
        return {
            "enabled": self.enabled,
            "muted": self.muted,
            "master_volume": self.master_volume,
            "music_volume": self.music_volume,
            "sfx_volume": self.sfx_volume,
            "spouse_safe_mode": self.spouse_safe_mode,
        }


def _norm_tag(tag) -> str:
    text = str(tag or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


# Exact domain and tag names used across HOLM content.
ZONE_ALIASES: Dict[str, str] = {
    # Hub and town
    "valenholm": "valenholm_hub",
    "valenholm_hub": "valenholm_hub",
    "hub": "valenholm_hub",
    "town": "valenholm_hub",
    "sanctuary": "valenholm_hub",
    "market": "valenholm_hub",
    # Pub and Bards
    "valenholm_pub_bardcore": "valenholm_pub_bardcore",
    "pub": "valenholm_pub_bardcore",
    "tavern": "valenholm_pub_bardcore",
    "inn": "valenholm_pub_bardcore",
    "bard": "valenholm_pub_bardcore",
    "bardcore": "valenholm_pub_bardcore",
    "bard_gig": "valenholm_pub_bardcore",
    "drowned_lantern": "valenholm_pub_bardcore",
    # Sewers and newbie outskirts
    "old_sewers": "old_sewers",
    "sewer": "old_sewers",
    "sewers": "old_sewers",
    "valenholm_outskirts_sewers": "old_sewers",
    "outskirts": "old_sewers",
    "goblin_warrens": "old_sewers",
    "warren": "old_sewers",
    # Crypts and ossuary
    "sunken_ossuary": "sunken_ossuary",
    "ossuary": "sunken_ossuary",
    "sunken_ossuary_of_valenholm": "sunken_ossuary",
    "ancient_crypts": "sunken_ossuary",
    "crypt": "sunken_ossuary",
    "sunken_vaults": "sunken_ossuary",
    # Forests
    "emerald_forests": "emerald_forests",
    "forest": "emerald_forests",
    "pinewood": "emerald_forests",
    # Marshes
    "misty_marshes": "misty_marshes",
    "misty_marshes_swamps": "misty_marshes",
    "swamp": "misty_marshes",
    "marsh": "misty_marshes",
    # Highlands, roads, mountains
    "highland_hills": "highland_hills",
    "hills": "highland_hills",
    "bandit_highways": "highland_hills",
    "road": "highland_hills",
    "mountain_passes": "highland_hills",
    "mountain": "highland_hills",
    "dragon_crags": "highland_hills",
    "northern_mountain_peaks": "highland_hills",
    # Sky
    "sky_castles": "sky_castles",
    "cloud_spire_of_aethelgard": "sky_castles",
    "aethelgard": "sky_castles",
    "astral_spires": "sky_castles",
    "ancient_temples": "sky_castles",
    # Fire
    "volcanic_rifts": "volcanic_rifts",
    "volcanic": "volcanic_rifts",
    "crucible_of_the_first_tide": "volcanic_rifts",
    # Underworld
    "hell_underworld": "hell_underworld",
    "hell": "hell_underworld",
    "underworld": "hell_underworld",
    "underhell": "hell_underworld",
    # Flood
    "last_night_flood": "last_night_flood",
    "last_night": "last_night_flood",
    "flood": "last_night_flood",
    "submersion": "last_night_flood",
    "exposed_seabed": "last_night_flood",
    # Boss
    "boss_arena": "boss_arena",
    "boss": "boss_arena",
    "boss_room": "boss_arena",
    "lair": "boss_arena",
    # Extra mapped zones
    "coastal_coves": "coastal_coves",
    "coastal_beaches_coves": "coastal_coves",
    "coast": "coastal_coves",
    "beach": "coastal_coves",
    "deep_caverns": "deep_caverns",
    "subterranean_caverns": "deep_caverns",
    "cavern": "deep_caverns",
    "undercroft": "deep_caverns",
    "spider_hollows": "spider_hollows",
    "hollow": "spider_hollows",
    "weeping_spider_halls_of_korvath": "spider_hollows",
    "korvath": "spider_hollows",
    "shadow_keeps": "shadow_keeps",
    "shadow_keep": "shadow_keeps",
}

DEFAULT_ZONE = "valenholm_hub"

# Keyword fallback, checked in order, for tags that are not exact aliases.
_KEYWORD_ORDER = (
    ("boss", "boss_arena"),
    ("pub", "valenholm_pub_bardcore"),
    ("tavern", "valenholm_pub_bardcore"),
    ("bard", "valenholm_pub_bardcore"),
    ("flood", "last_night_flood"),
    ("seabed", "last_night_flood"),
    ("hell", "hell_underworld"),
    ("underworld", "hell_underworld"),
    ("volcan", "volcanic_rifts"),
    ("crucible", "volcanic_rifts"),
    ("sky", "sky_castles"),
    ("cloud", "sky_castles"),
    ("astral", "sky_castles"),
    ("spider", "spider_hollows"),
    ("korvath", "spider_hollows"),
    ("ossuary", "sunken_ossuary"),
    ("crypt", "sunken_ossuary"),
    ("shadow", "shadow_keeps"),
    ("sewer", "old_sewers"),
    ("goblin", "old_sewers"),
    ("cavern", "deep_caverns"),
    ("marsh", "misty_marshes"),
    ("swamp", "misty_marshes"),
    ("forest", "emerald_forests"),
    ("coast", "coastal_coves"),
    ("beach", "coastal_coves"),
    ("highland", "highland_hills"),
    ("hill", "highland_hills"),
    ("mountain", "highland_hills"),
    ("valenholm", "valenholm_hub"),
)


def resolve_zone_track(domain_or_room_tag) -> str:
    """Map any HOLM domain, dungeon name, biome, or room tag to a soundtrack zone id.

    Boss flags win over everything else, so a boss room inside the ossuary
    still plays the boss arena track. Unknown tags fall back to the hub.
    Accepts a string or an iterable of tags.
    """
    if isinstance(domain_or_room_tag, (list, tuple, set, frozenset)):
        tags = [_norm_tag(t) for t in domain_or_room_tag]
        for t in tags:
            if "boss" in t:
                return "boss_arena"
        for t in tags:
            zone = resolve_zone_track(t)
            if zone != DEFAULT_ZONE or "valenholm" in t or t in ("hub", "town"):
                return zone
        return DEFAULT_ZONE

    tag = _norm_tag(domain_or_room_tag)
    if not tag:
        return DEFAULT_ZONE
    if "boss" in tag:
        return "boss_arena"
    if tag in ZONE_ALIASES:
        return ZONE_ALIASES[tag]
    if tag in SOUNDTRACK_ZONES:
        return tag
    for keyword, zone in _KEYWORD_ORDER:
        if keyword in tag:
            return zone
    return DEFAULT_ZONE


class AudioCueDispatcher:
    """Builds Evennia OOB audio payloads and throttles repeated sound effects.

    Cooldowns are tracked per dispatcher, so create one dispatcher per player
    session (or keep one and pass a player key through a dict of dispatchers).
    """

    def __init__(self):
        self._last_played: Dict[str, float] = {}
        self._current_zone: Optional[str] = None
        self.suppressed_counts: Dict[str, int] = {}

    def reset(self) -> None:
        self._last_played.clear()
        self._current_zone = None
        self.suppressed_counts.clear()

    @staticmethod
    def effective_cooldown(cue_id: str, prefs: Optional[AudioPreferences] = None) -> float:
        cue = SFX_CUES[cue_id]
        cooldown = float(cue["cooldown_s"])
        if cue_id == "monster_grunt":
            cooldown = max(cooldown, MONSTER_GRUNT_MIN_COOLDOWN_S)
        spouse_safe = True if prefs is None else bool(prefs.spouse_safe_mode)
        if spouse_safe and cue_id not in URGENT_CUES:
            cooldown = max(cooldown, SPOUSE_SAFE_MIN_COOLDOWN_S)
        return cooldown

    def emit_sfx(self, cue_id: str, prefs: Optional[AudioPreferences] = None, now: float = 0.0) -> Optional[dict]:
        """Return an OOB payload for a sound effect, or None if throttled, muted, or unknown."""
        if cue_id not in SFX_CUES:
            return None
        prefs = (prefs or AudioPreferences()).normalize()
        if prefs.silent or prefs.sfx_volume <= 0.0:
            return None
        now = float(now)
        cooldown = self.effective_cooldown(cue_id, prefs)
        last = self._last_played.get(cue_id)
        if last is not None and (now - last) < cooldown and now >= last:
            self.suppressed_counts[cue_id] = self.suppressed_counts.get(cue_id, 0) + 1
            return None
        self._last_played[cue_id] = now
        cue = SFX_CUES[cue_id]
        return {
            "type": "audio_cue",
            "kind": "sfx",
            "action": "play",
            "cue_id": cue_id,
            "label": cue["label"],
            "file_path": cue["file_path"],
            "ogg_path": cue["ogg_path"],
            "volume": prefs.effective_sfx_volume(cue["default_volume"]),
            "duck_music": cue["duck_music"],
            "cooldown_s": cooldown,
            "urgent": cue["urgent"],
            "synth_profile": copy.deepcopy(cue["synth_profile"]),
        }

    def emit_music(self, zone_id: str, prefs: Optional[AudioPreferences] = None, force: bool = False) -> Optional[dict]:
        """Return an OOB payload to crossfade into a zone soundtrack.

        zone_id may be a soundtrack zone or any domain or room tag. Returns
        None when the same track is already playing (unless force) or audio is
        muted or disabled.
        """
        prefs = (prefs or AudioPreferences()).normalize()
        zone = zone_id if zone_id in SOUNDTRACK_ZONES else resolve_zone_track(zone_id)
        if prefs.silent:
            return {
                "type": "audio_cue",
                "kind": "music",
                "action": "stop",
                "zone_id": zone,
                "fade_ms": 800,
            } if force else None
        if zone == self._current_zone and not force:
            return None
        self._current_zone = zone
        track = SOUNDTRACK_ZONES[zone]
        return {
            "type": "audio_cue",
            "kind": "music",
            "action": "play",
            "zone_id": zone,
            "track_id": track["track_id"],
            "label": track["label"],
            "file_path": track["file_path"],
            "ogg_path": track["ogg_path"],
            "loop": track["loop"],
            "volume": prefs.effective_music_volume(track["default_volume"]),
            "crossfade_ms": track["crossfade_ms"],
        }

    @staticmethod
    def emit_settings(prefs: Optional[AudioPreferences] = None) -> dict:
        """Return an OOB payload that syncs server-side preferences to the client."""
        prefs = (prefs or AudioPreferences()).normalize()
        return {"type": "audio_cue", "kind": "settings", "action": "apply", "prefs": prefs.to_dict()}


def export_suno_manifest() -> List[dict]:
    """Return every soundtrack and sound effect as a flat list ready for Suno batch generation."""
    manifest: List[dict] = []
    for zone_id, track in SOUNDTRACK_ZONES.items():
        manifest.append({
            "kind": "music",
            "id": track["track_id"],
            "zone_id": zone_id,
            "label": track["label"],
            "target_file": track["file_path"],
            "loop": track["loop"],
            "instrumental": True,
            "suno_prompt": track["suno_prompt"],
        })
    for cue_id, cue in SFX_CUES.items():
        manifest.append({
            "kind": "sfx",
            "id": cue_id,
            "category": cue["category"],
            "label": cue["label"],
            "target_file": cue["file_path"],
            "loop": False,
            "instrumental": True,
            "suno_prompt": cue["suno_prompt"],
        })
    return manifest


def client_catalog() -> dict:
    """Return a compact catalog the web client can use if a payload lacks synth data."""
    return {
        "music": {z: {"label": t["label"], "file_path": t["file_path"]} for z, t in SOUNDTRACK_ZONES.items()},
        "sfx": {
            c: {
                "file_path": s["file_path"],
                "cooldown_s": s["cooldown_s"],
                "synth_profile": copy.deepcopy(s["synth_profile"]),
            }
            for c, s in SFX_CUES.items()
        },
    }
