"""Tests for build-once startup gating and the two startup import fixes."""

import os
import tempfile
from unittest import mock

from evennia.server.models import ServerConfig
from evennia.utils.test_resources import EvenniaTest

from world import build_once


class BuildOnceTests(EvenniaTest):
    def setUp(self):
        super().setUp()
        self.tmp = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.tmp.name, "content.py")
        with open(self.src, "w") as fh:
            fh.write("ROOMS = 1\n")
        self.paths = [self.src]
        ServerConfig.objects.conf(build_once.KEY_PREFIX + "demo", value=None)
        try:
            from evennia.server.models import ServerConfig as SC
            SC.objects.filter(db_key=build_once.KEY_PREFIX + "demo").delete()
        except Exception:
            pass

    def tearDown(self):
        self.tmp.cleanup()
        super().tearDown()

    def test_builds_once_then_skips_until_source_changes(self):
        calls = []
        with mock.patch.object(build_once, "world_exists", return_value=False):
            self.assertTrue(build_once.run_if_changed("demo", self.paths, lambda: calls.append(1)))
            self.assertFalse(build_once.run_if_changed("demo", self.paths, lambda: calls.append(1)))
        self.assertEqual(len(calls), 1)
        with open(self.src, "w") as fh:
            fh.write("ROOMS = 2\n")
        self.assertTrue(build_once.run_if_changed("demo", self.paths, lambda: calls.append(1)))
        self.assertEqual(len(calls), 2)
        self.assertFalse(build_once.run_if_changed("demo", self.paths, lambda: calls.append(1)))

    def test_first_start_on_existing_world_records_and_skips(self):
        calls = []
        with mock.patch.object(build_once, "world_exists", return_value=True):
            self.assertFalse(build_once.run_if_changed("demo", self.paths, lambda: calls.append(1)))
        self.assertEqual(calls, [])
        self.assertEqual(ServerConfig.objects.conf(build_once.KEY_PREFIX + "demo"),
                         build_once.content_hash(self.paths))

    def test_failed_build_is_retried_next_start(self):
        def boom():
            raise RuntimeError("builder failed")

        with mock.patch.object(build_once, "world_exists", return_value=False):
            self.assertTrue(build_once.run_if_changed("demo", self.paths, boom))
            self.assertTrue(build_once.needs_build("demo", self.paths))

    def test_one_serverconfig_key_per_builder(self):
        build_once.mark_built("demo", self.paths)
        keys = list(ServerConfig.objects.filter(db_key__startswith=build_once.KEY_PREFIX + "demo")
                    .values_list("db_key", flat=True))
        self.assertEqual(keys, ["holm_built_demo"])


class StartupImportTests(EvenniaTest):
    def test_nomatch_does_not_import_cmdhandler_at_module_level(self):
        import commands.nomatch as nomatch
        from evennia.commands.cmdhandler import CMD_NOMATCH

        self.assertEqual(nomatch.CmdReddragonNoMatch.key, CMD_NOMATCH)
        with open(nomatch.__file__) as fh:
            top = [line for line in fh.read().splitlines() if line.startswith("from evennia.commands.cmdhandler")]
        self.assertEqual(top, [])

    def test_missing_potion_rename_is_optional(self):
        import importlib.util
        import server.conf.at_server_startstop as hooks

        with open(hooks.__file__) as fh:
            src = fh.read()
        self.assertIn('find_spec("world.potion_rename")', src)
        # Either the module exists or the guarded call is skipped; neither raises.
        importlib.util.find_spec("world.potion_rename")

    def test_startup_builders_are_gated(self):
        import server.conf.at_server_startstop as hooks

        with open(hooks.__file__) as fh:
            src = fh.read()
        self.assertNotIn("\n        ensure_gnosis_and_newbie_areas()\n", src)
        self.assertIn('_once("gnosis_newbie_areas"', src)
