"""Unit tests for HOLM audio cues (world/audio_cues.py) and the web client plugin."""

import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
if GAME not in sys.path:
    sys.path.insert(0, GAME)

from world import audio_cues as AC  # noqa: E402

MODULE_PATH = os.path.join(GAME, "world", "audio_cues.py")
TEST_PATH = os.path.abspath(__file__)
JS_PATH = os.path.join(GAME, "web", "static", "webclient", "js", "plugins", "holm_audio.js")

REQUIRED_ZONES = [
    "valenholm_hub", "valenholm_pub_bardcore", "old_sewers", "sunken_ossuary",
    "emerald_forests", "misty_marshes", "highland_hills", "sky_castles",
    "volcanic_rifts", "hell_underworld", "last_night_flood", "boss_arena",
]
REQUIRED_SFX = [
    "sword_hit", "heavy_crit", "shield_block", "dodge_whoosh", "parry_ring",
    "monster_grunt", "monster_death", "ogre_clobber_tinnitus", "boss_telegraph_ping",
    "volatile_crystal_crackle", "volatile_misfire_warning", "volatile_backfire_boom",
    "cast_stop_snap", "coin_clink", "moon_crystal_ping", "level_up_chime",
    "bardcore_chord", "room_footstep",
]
EM_DASH = "\u2014"
EN_DASH = "\u2013"


def _read(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


class SoundtrackZoneTests(unittest.TestCase):
    def test_at_least_twelve_required_zones(self):
        self.assertGreaterEqual(len(AC.SOUNDTRACK_ZONES), 12)
        for zone in REQUIRED_ZONES:
            self.assertIn(zone, AC.SOUNDTRACK_ZONES)

    def test_zone_fields_paths_and_prompts(self):
        for zone_id, track in AC.SOUNDTRACK_ZONES.items():
            self.assertEqual(track["track_id"], zone_id)
            self.assertTrue(track["label"].strip())
            self.assertEqual(track["file_path"], "/static/audio/music/%s.mp3" % zone_id)
            self.assertTrue(track["ogg_path"].endswith(".ogg"))
            self.assertIs(track["loop"], True)
            self.assertTrue(0.0 < track["default_volume"] <= 1.0)
            self.assertTrue(500 <= track["crossfade_ms"] <= 8000)
            self.assertGreaterEqual(len(track["suno_prompt"]), 60, zone_id)
            self.assertIn("loop", track["suno_prompt"].lower(), zone_id)

    def test_bardcore_pub_prompt(self):
        prompt = AC.SOUNDTRACK_ZONES["valenholm_pub_bardcore"]["suno_prompt"].lower()
        self.assertIn("bardcore", prompt)


class SfxCueTests(unittest.TestCase):
    def test_at_least_sixteen_required_cues(self):
        self.assertGreaterEqual(len(AC.SFX_CUES), 16)
        for cue in REQUIRED_SFX:
            self.assertIn(cue, AC.SFX_CUES)

    def test_cue_fields_paths_prompts_and_synth(self):
        for cue_id, cue in AC.SFX_CUES.items():
            self.assertEqual(cue["cue_id"], cue_id)
            self.assertEqual(cue["file_path"], "/static/audio/sfx/%s.mp3" % cue_id)
            self.assertGreater(cue["cooldown_s"], 0.0, cue_id)
            self.assertTrue(0.0 < cue["default_volume"] <= 1.0, cue_id)
            self.assertTrue(0.0 <= cue["duck_music"] <= 1.0, cue_id)
            self.assertGreaterEqual(len(cue["suno_prompt"]), 30, cue_id)
            synth = cue["synth_profile"]
            self.assertIsInstance(synth, dict, cue_id)
            for key in ("kind", "freqs_hz", "duration_s", "wave"):
                self.assertIn(key, synth, cue_id)
            self.assertTrue(synth["freqs_hz"], cue_id)
            self.assertTrue(all(20 <= f <= 20000 for f in synth["freqs_hz"]), cue_id)
            self.assertTrue(0.0 < synth["duration_s"] <= 3.0, cue_id)
            json.dumps(cue)  # payload-safe

    def test_grounded_prompts_no_screams(self):
        for cue_id, cue in AC.SFX_CUES.items():
            prompt = cue["suno_prompt"].lower()
            self.assertNotIn("cartoon", prompt, cue_id)
            if "scream" in prompt:
                self.assertTrue("no scream" in prompt or "not a scream" in prompt, cue_id)

    def test_monster_grunt_is_rare(self):
        self.assertGreaterEqual(AC.SFX_CUES["monster_grunt"]["cooldown_s"], 6.0)

    def test_urgent_cues_flagged(self):
        for cue in ("boss_telegraph_ping", "volatile_misfire_warning", "cast_stop_snap"):
            self.assertTrue(AC.SFX_CUES[cue]["urgent"], cue)
            self.assertIn(cue, AC.URGENT_CUES)


class ThrottleTests(unittest.TestCase):
    def setUp(self):
        self.d = AC.AudioCueDispatcher()
        self.prefs = AC.AudioPreferences()

    def test_monster_grunt_spam_blocked_for_six_seconds(self):
        self.assertIsNotNone(self.d.emit_sfx("monster_grunt", self.prefs, 0.0))
        for t in (0.5, 1.0, 2.0, 3.0, 5.9):
            self.assertIsNone(self.d.emit_sfx("monster_grunt", self.prefs, t), t)
        self.assertIsNotNone(self.d.emit_sfx("monster_grunt", self.prefs, 6.0))
        self.assertEqual(self.d.suppressed_counts["monster_grunt"], 5)

    def test_sword_hit_rapid_spam_blocked(self):
        played = sum(1 for i in range(20) if self.d.emit_sfx("sword_hit", self.prefs, i * 0.1))
        self.assertLessEqual(played, 4)  # 2 seconds of hits at 10 per second
        self.assertGreaterEqual(played, 2)

    def test_urgent_warnings_stay_responsive(self):
        for cue in ("volatile_misfire_warning", "boss_telegraph_ping"):
            d = AC.AudioCueDispatcher()
            self.assertIsNotNone(d.emit_sfx(cue, self.prefs, 0.0))
            self.assertIsNotNone(d.emit_sfx(cue, self.prefs, 1.0), cue)
            self.assertLessEqual(d.effective_cooldown(cue, self.prefs), 1.0, cue)
        d = AC.AudioCueDispatcher()
        self.assertIsNotNone(d.emit_sfx("volatile_misfire_warning", self.prefs, 0.0))
        self.assertIsNotNone(d.emit_sfx("volatile_misfire_warning", self.prefs, 0.3))

    def test_urgent_faster_than_grunt(self):
        grunt = self.d.effective_cooldown("monster_grunt", self.prefs)
        for cue in AC.URGENT_CUES:
            self.assertLess(self.d.effective_cooldown(cue, self.prefs), grunt)

    def test_spouse_safe_floor_for_non_urgent(self):
        safe = AC.AudioPreferences(spouse_safe_mode=True)
        self.assertGreaterEqual(self.d.effective_cooldown("room_footstep", safe), AC.SPOUSE_SAFE_MIN_COOLDOWN_S)
        self.assertLessEqual(self.d.effective_cooldown("volatile_misfire_warning", safe), 0.25)

    def test_sfx_payload_shape(self):
        p = self.d.emit_sfx("coin_clink", self.prefs, 0.0)
        self.assertEqual(p["type"], "audio_cue")
        self.assertEqual(p["kind"], "sfx")
        self.assertEqual(p["cue_id"], "coin_clink")
        self.assertEqual(p["file_path"], "/static/audio/sfx/coin_clink.mp3")
        self.assertIn("synth_profile", p)
        self.assertTrue(0.0 < p["volume"] <= 1.0)
        json.dumps(p)
        p["synth_profile"]["kind"] = "changed"
        self.assertNotEqual(AC.SFX_CUES["coin_clink"]["synth_profile"]["kind"], "changed")

    def test_unknown_cue_returns_none(self):
        self.assertIsNone(self.d.emit_sfx("no_such_cue", self.prefs, 0.0))

    def test_clock_going_backwards_does_not_lock_cue(self):
        self.assertIsNotNone(self.d.emit_sfx("coin_clink", self.prefs, 100.0))
        self.assertIsNotNone(self.d.emit_sfx("coin_clink", self.prefs, 1.0))


class PreferencesTests(unittest.TestCase):
    def test_defaults(self):
        p = AC.AudioPreferences()
        self.assertTrue(p.enabled)
        self.assertTrue(p.spouse_safe_mode)
        self.assertFalse(p.muted)

    def test_volume_clamping(self):
        p = AC.AudioPreferences(master_volume=5, music_volume=-2, sfx_volume="loud")
        self.assertEqual(p.master_volume, 1.0)
        self.assertEqual(p.music_volume, 0.0)
        self.assertEqual(p.sfx_volume, 0.8)
        self.assertEqual(AC.clamp_volume(float("nan")), 1.0)
        self.assertEqual(AC.clamp_volume(None, 0.3), 0.3)
        p.sfx_volume = 9
        p.normalize()
        self.assertEqual(p.sfx_volume, 1.0)

    def test_mute_and_disable_silence_sfx(self):
        for prefs in (AC.AudioPreferences(muted=True), AC.AudioPreferences(enabled=False),
                      AC.AudioPreferences(master_volume=0), AC.AudioPreferences(sfx_volume=0)):
            d = AC.AudioCueDispatcher()
            self.assertIsNone(d.emit_sfx("level_up_chime", prefs, 0.0))

    def test_music_mute_and_volume(self):
        d = AC.AudioCueDispatcher()
        p = d.emit_music("sky_castles", AC.AudioPreferences())
        self.assertEqual(p["type"], "audio_cue")
        self.assertEqual(p["kind"], "music")
        self.assertEqual(p["action"], "play")
        self.assertEqual(p["file_path"], "/static/audio/music/sky_castles.mp3")
        loud = AC.AudioCueDispatcher().emit_music("sky_castles", AC.AudioPreferences(master_volume=1, music_volume=1))
        quiet = AC.AudioCueDispatcher().emit_music("sky_castles", AC.AudioPreferences(master_volume=1, music_volume=0.25))
        self.assertLess(quiet["volume"], loud["volume"])
        self.assertIsNone(AC.AudioCueDispatcher().emit_music("sky_castles", AC.AudioPreferences(muted=True)))
        stop = AC.AudioCueDispatcher().emit_music("sky_castles", AC.AudioPreferences(muted=True), force=True)
        self.assertEqual(stop["action"], "stop")

    def test_same_track_not_resent(self):
        d = AC.AudioCueDispatcher()
        self.assertIsNotNone(d.emit_music("old_sewers", AC.AudioPreferences()))
        self.assertIsNone(d.emit_music("sewer", AC.AudioPreferences()))
        self.assertIsNotNone(d.emit_music("emerald_forests", AC.AudioPreferences()))

    def test_settings_payload(self):
        p = AC.AudioCueDispatcher.emit_settings(AC.AudioPreferences(music_volume=0.4))
        self.assertEqual(p["kind"], "settings")
        self.assertEqual(p["prefs"]["music_volume"], 0.4)


class ZoneResolveTests(unittest.TestCase):
    def test_exact_zones(self):
        for zone in AC.SOUNDTRACK_ZONES:
            self.assertEqual(AC.resolve_zone_track(zone), zone)

    def test_low_mid_domains(self):
        expected = {
            "valenholm_outskirts_sewers": "old_sewers",
            "emerald_forests": "emerald_forests",
            "highland_hills": "highland_hills",
            "misty_marshes_swamps": "misty_marshes",
            "coastal_beaches_coves": "coastal_coves",
            "subterranean_caverns": "deep_caverns",
            "goblin_warrens": "old_sewers",
            "ancient_crypts": "sunken_ossuary",
            "spider_hollows": "spider_hollows",
            "bandit_highways": "highland_hills",
            "mountain_passes": "highland_hills",
        }
        for domain, zone in expected.items():
            self.assertEqual(AC.resolve_zone_track(domain), zone, domain)

    def test_high_domains(self):
        expected = {
            "sky_castles": "sky_castles",
            "astral_spires": "sky_castles",
            "volcanic_rifts": "volcanic_rifts",
            "sunken_vaults": "sunken_ossuary",
            "shadow_keeps": "shadow_keeps",
            "ancient_temples": "sky_castles",
            "dragon_crags": "highland_hills",
            "exposed_seabed": "last_night_flood",
        }
        for domain, zone in expected.items():
            self.assertEqual(AC.resolve_zone_track(domain), zone, domain)

    def test_flagship_dungeons_and_flags(self):
        self.assertEqual(AC.resolve_zone_track("Sunken Ossuary of Valenholm"), "sunken_ossuary")
        self.assertEqual(AC.resolve_zone_track("The Cloud-Spire of Aethelgard"), "sky_castles")
        self.assertEqual(AC.resolve_zone_track("Crucible of the First Tide"), "volcanic_rifts")
        self.assertEqual(AC.resolve_zone_track("Weeping Spider-Halls of Korvath"), "spider_hollows")
        self.assertEqual(AC.resolve_zone_track("The Drowned Lantern pub"), "valenholm_pub_bardcore")
        self.assertEqual(AC.resolve_zone_track("hell"), "hell_underworld")
        self.assertEqual(AC.resolve_zone_track("boss_room"), "boss_arena")
        self.assertEqual(AC.resolve_zone_track(["sunken_ossuary", "boss"]), "boss_arena")
        self.assertEqual(AC.resolve_zone_track(["unknown_tag", "misty_marshes"]), "misty_marshes")

    def test_unknown_and_empty_fall_back_to_hub(self):
        self.assertEqual(AC.resolve_zone_track("somewhere_else"), "valenholm_hub")
        self.assertEqual(AC.resolve_zone_track(""), "valenholm_hub")
        self.assertEqual(AC.resolve_zone_track(None), "valenholm_hub")

    def test_all_resolved_zones_exist(self):
        for alias, zone in AC.ZONE_ALIASES.items():
            self.assertIn(zone, AC.SOUNDTRACK_ZONES, alias)


class ManifestTests(unittest.TestCase):
    def test_manifest_lists_everything(self):
        m = AC.export_suno_manifest()
        self.assertEqual(len(m), len(AC.SOUNDTRACK_ZONES) + len(AC.SFX_CUES))
        music = [e for e in m if e["kind"] == "music"]
        sfx = [e for e in m if e["kind"] == "sfx"]
        self.assertEqual(len(music), len(AC.SOUNDTRACK_ZONES))
        self.assertEqual(len(sfx), len(AC.SFX_CUES))
        for entry in m:
            self.assertTrue(entry["target_file"].startswith("/static/audio/"))
            self.assertTrue(entry["suno_prompt"].strip())
        json.dumps(m)

    def test_client_catalog(self):
        c = AC.client_catalog()
        self.assertEqual(len(c["music"]), len(AC.SOUNDTRACK_ZONES))
        self.assertEqual(len(c["sfx"]), len(AC.SFX_CUES))


class NoEvenniaImportTests(unittest.TestCase):
    def test_pure_python(self):
        src = _read(MODULE_PATH)
        self.assertNotIn("import evennia", src)
        self.assertNotIn("from evennia", src)


class WebClientPluginTests(unittest.TestCase):
    def test_js_exists_and_non_empty(self):
        self.assertTrue(os.path.isfile(JS_PATH))
        self.assertGreater(os.path.getsize(JS_PATH), 2000)

    def test_js_hooks_and_features(self):
        src = _read(JS_PATH)
        for needle in (
            'Evennia.emitter.on("audio_cue"', "AudioContext", "synth_profile",
            "crossfade", "HEAD", "pointerdown", "keydown",
            "localStorage", ".ogg",
        ):
            self.assertIn(needle, src, needle)

    def test_js_has_no_audio_bar(self):
        src = _read(JS_PATH)
        self.assertNotIn("holm-audio-bar", src)
        self.assertNotIn("buildBar", src)
        self.assertNotIn("createElement", src)

    def test_hard_locks_all_files(self):
        for path in (MODULE_PATH, TEST_PATH, JS_PATH):
            src = _read(path)
            self.assertNotIn(EM_DASH, src, path)
            self.assertNotIn(EN_DASH, src, path)
            self.assertNotIn("Ill" + "ium", src, path)
            self.assertNotIn("0.9" + " m", src, path)
            self.assertNotIn("crev" + "ice", src.lower(), path)


if __name__ == "__main__":
    unittest.main()
