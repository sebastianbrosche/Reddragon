"""Tests for persistent HOLM audio commands."""

from unittest import mock

from evennia.utils.test_resources import EvenniaTest

from commands.v5_commands import CmdAudio
from world.audio_cues import AudioPreferences


class TestCmdAudio(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.char = self.char1
        self.char.db.v5_audio_prefs = None
        self.char.ndb.v5_audio_prefs = None

    def run_audio(self, line):
        name, _, args = line.partition(" ")
        cmd = CmdAudio()
        cmd.caller = self.char
        cmd.cmdname = name
        cmd.args = args
        with mock.patch.object(self.char, "msg") as msg:
            cmd.func()
        self.assertTrue(msg.called, line)
        return msg.call_args

    def cues(self, result):
        payload = result.kwargs.get("audio_cue")
        self.assertIsInstance(payload, dict)
        self.assertEqual(payload["kind"], "settings")
        self.assertEqual(payload["prefs"], dict(self.char.db.v5_audio_prefs))
        return payload

    def test_music_on(self):
        self.run_audio("music off")
        payload = self.cues(self.run_audio("music on"))
        self.assertTrue(payload["prefs"]["music_enabled"])
        self.assertFalse(payload["prefs"]["muted"])
        self.assertEqual(payload["music"]["action"], "play")

    def test_music_off(self):
        payload = self.cues(self.run_audio("music off"))
        self.assertFalse(payload["prefs"]["music_enabled"])
        self.assertTrue(payload["prefs"]["sfx_enabled"])
        self.assertFalse(payload["prefs"]["muted"])

    def test_music_volume(self):
        payload = self.cues(self.run_audio("music 50"))
        self.assertAlmostEqual(payload["prefs"]["music_volume"], 0.5)
        payload = self.cues(self.run_audio("audio music 25"))
        self.assertAlmostEqual(payload["prefs"]["music_volume"], 0.25)
        payload = self.cues(self.run_audio("sfx 30"))
        self.assertAlmostEqual(payload["prefs"]["sfx_volume"], 0.3)
        payload = self.cues(self.run_audio("audio sfx 0"))
        self.assertEqual(payload["prefs"]["sfx_volume"], 0)

    def test_sound_off_and_global_controls(self):
        for command in ("sound off", "audio off", "audio mute"):
            with self.subTest(command=command):
                payload = self.cues(self.run_audio(command))
                self.assertTrue(payload["prefs"]["muted"])
                self.assertFalse(payload["prefs"]["enabled"])
        for command in ("sound on", "audio on"):
            with self.subTest(command=command):
                payload = self.cues(self.run_audio(command))
                self.assertFalse(payload["prefs"]["muted"])
                self.assertTrue(payload["prefs"]["music_enabled"])
                self.assertTrue(payload["prefs"]["sfx_enabled"])

    def test_audio_status_preserves_preferences(self):
        self.run_audio("music 40")
        self.run_audio("sound off")
        before = dict(self.char.db.v5_audio_prefs)
        result = self.run_audio("audio status")
        payload = self.cues(result)
        self.assertEqual(payload["prefs"], before)
        self.assertIn("muted", result.kwargs["text"])

    def test_preferences_persist_in_database(self):
        self.run_audio("music 50")
        self.assertFalse(self.char.ndb.v5_audio_prefs)
        attr = self.char.attributes.get("v5_audio_prefs", return_obj=True)
        self.assertIsNotNone(attr)
        attr.refresh_from_db()
        self.assertAlmostEqual(attr.value["music_volume"], 0.5)

    def test_migrates_legacy_session_preferences(self):
        self.char.ndb.v5_audio_prefs = AudioPreferences(music_volume=0.2)
        payload = self.cues(self.run_audio("audio status"))
        self.assertAlmostEqual(payload["prefs"]["music_volume"], 0.2)
        self.assertFalse(self.char.ndb.v5_audio_prefs)

    def test_invalid_input_does_not_change_preferences(self):
        self.run_audio("music 50")
        before = dict(self.char.db.v5_audio_prefs)
        for command in ("music loud", "music nan", "audio sfx", "music 10 20"):
            self.run_audio(command)
            self.assertEqual(dict(self.char.db.v5_audio_prefs), before)

    def test_login_restores_saved_preferences(self):
        from typeclasses.characters import Character

        self.run_audio("music off")
        with mock.patch.object(self.char, "msg") as msg:
            Character.at_post_puppet(self.char)
        cues = [c.kwargs["audio_cue"] for c in msg.call_args_list if "audio_cue" in c.kwargs]
        self.assertEqual(len(cues), 1)
        self.assertFalse(cues[0]["prefs"]["music_enabled"])
