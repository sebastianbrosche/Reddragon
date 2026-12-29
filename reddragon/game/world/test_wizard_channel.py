"""Offline tests for the HOLM wizard channel, open to every player."""

import hashlib
import hmac
import io
import json
import sys
import tempfile
import threading
import urllib.error
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from twisted.internet.defer import Deferred, succeed

from evennia.comms.comms import DefaultChannel
from evennia.comms.models import ChannelDB
from evennia.utils import create
from evennia.utils.search import search_script
from evennia.utils.test_resources import EvenniaCommandTest

from commands.chat import CmdChannels, CmdWizard
from world import channels
from world import wizard_channel as wiz

TOOLS = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS))
import wiz_reply

FAKE_SECRET = b"0123456789abcdef" * 4


class _Response:
    def __init__(self, status=204):
        self.status = status

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def text_of(call):
    value = call.kwargs.get("text", call.args[0] if call.args else "")
    if isinstance(value, tuple):
        value = value[0]
    return str(value)


class WizardChannelTests(EvenniaCommandTest):
    def setUp(self):
        super().setUp()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.outbox = Path(self.tmp.name) / "wiz_outbox"
        self.secret = Path(self.tmp.name) / "secret"
        self.secret.write_bytes(FAKE_SECRET)
        for name, value in (("OUTBOX", self.outbox), ("SECRET_PATH", self.secret)):
            p = patch.object(wiz, name, value)
            p.start()
            self.addCleanup(p.stop)

        for p in (
            patch("evennia.comms.comms.DefaultChannel.get_log_filename", return_value=None),
            patch("evennia.comms.comms.logger.rotate_log_file"),
        ):
            p.start()
            self.addCleanup(p.stop)

        for chan in ChannelDB.objects.filter(db_key__iexact="wizard"):
            chan.delete()

        def account(name, permissions, character=None):
            acc = create.create_account(
                name, email=name + "@example.com", password="fake-test-password",
                permissions=list(permissions),
            )
            char = create.create_object(
                "typeclasses.characters.Character",
                key=character or name + "Char",
                location=self.room1,
            )
            char.account = acc
            char.permissions.clear()
            char.permissions.add(permissions[0])
            return acc, char

        self.owner, self.halvar = account("sebtroll", ["Player"], "Halvar")
        self.bot, self.botchar = account("builder", ["Builder"], "BuilderBot")
        self.player, self.playerchar = account("regular", ["Player"], "sebtroll")
        self.admin, self.adminchar = account("wizadmin", ["Admin"])
        self.dev, self.devchar = account("wizdev", ["Developer"])
        self.chan = wiz.ensure_wizard_channel()

        self.delivered = []

        def record(acc, message, channel, senders=None, **kwargs):
            if channel.key.lower() == "wizard":
                self.delivered.append((acc.key, message))

        p = patch("evennia.accounts.accounts.DefaultAccount.channel_msg", side_effect=record, autospec=True)
        p.start()
        self.addCleanup(p.stop)

        self.requests = []

        def fake_open(request, timeout=None):
            self.requests.append((request, timeout, threading.get_ident()))
            return _Response(202)

        p = patch.object(wiz.urllib.request, "build_opener")
        self.opener = p.start().return_value
        self.addCleanup(p.stop)
        self.opener.open.side_effect = fake_open

        # Run the worker inline in most tests; one test checks real threading.
        def inline(fn, *args):
            try:
                return succeed(fn(*args))
            except Exception as err:
                d = Deferred()
                d.errback(err)
                return d

        p = patch.object(wiz.threads, "deferToThread", side_effect=inline)
        self.thread = p.start()
        self.addCleanup(p.stop)

    def test_signature_format(self):
        instant = int(datetime(2026, 12, 29, 20, 0, tzinfo=ZoneInfo("UTC")).timestamp())
        text = "Add a fountain near Gnosis, please. Blåbær |r"
        body, headers = wiz.build_request("Halvar", text, secret=FAKE_SECRET, now=instant)
        self.assertEqual(json.loads(body), {
            "sender": "Halvar",
            "text": text,
            "ts": "2026-12-29T20:00:00+00:00",
        })
        parts = dict(part.split("=", 1) for part in headers["X-HOLM-Signature"].split(","))
        self.assertEqual(set(parts), {"t", "v1"})
        self.assertEqual(parts["t"], str(instant))
        expected = hmac.new(FAKE_SECRET, str(instant).encode() + b"." + body, hashlib.sha256).hexdigest()
        self.assertEqual(parts["v1"], expected)
        self.assertRegex(parts["v1"], r"^[0-9a-f]{64}$")
        self.assertEqual(headers["Content-Type"], "application/json")

        summer = datetime(2026, 7, 1, 12, 0, tzinfo=ZoneInfo("UTC")).timestamp()
        body, _ = wiz.build_request("Halvar", "summer", secret=FAKE_SECRET, now=summer)
        self.assertEqual(json.loads(body)["ts"], "2026-07-01T13:00:00+01:00")

    def test_channel_creation_is_idempotent(self):
        again = wiz.ensure_wizard_channel()
        self.assertEqual(again.pk, self.chan.pk)
        self.assertIsInstance(again, DefaultChannel)
        self.assertIn("wiz", list(again.aliases.all()))
        self.assertEqual(ChannelDB.objects.filter(db_key__iexact="wizard").count(), 1)

        s1 = wiz.start_wizard_bridge()
        s2 = wiz.start_wizard_bridge()
        self.assertEqual(s1.pk, s2.pk)
        scripts = list(search_script(wiz.SCRIPT_KEY))
        self.assertEqual(len(scripts), 1)
        self.assertEqual(scripts[0].interval, 2)
        self.assertTrue(scripts[0].is_active)
        self.assertTrue(scripts[0].db_persistent)

        # Simulate Evennia's later startup step, which stops non-persistent scripts.
        from evennia.scripts.models import ScriptDB

        script = scripts[0]
        script.stop()
        script.db_persistent = False
        script.save(update_fields=["db_persistent"])
        wiz.start_wizard_bridge()
        script = ScriptDB.objects.get(pk=script.pk)
        self.assertTrue(script.db_persistent)

        for other in ScriptDB.objects.filter(db_is_active=True, db_persistent=False):
            other._stop_task()
        ScriptDB.objects.update_scripts_after_server_start()
        script = ScriptDB.objects.get(pk=script.pk)
        self.assertTrue(script.is_active)
        self.assertTrue(script.ndb._task.running)

        queued = wiz_reply.queue_reply("After portal sync.", self.outbox)
        script.at_repeat()
        self.assertFalse(queued.exists())

    def test_server_start_creates_missing_channel(self):
        self.chan.delete()
        self.assertIsNone(wiz.get_wizard_channel())
        import ast
        import inspect
        from server.conf import at_server_startstop

        # Check the startup hook calls the bridge without running unrelated world builders.
        tree = ast.parse(inspect.getsource(at_server_startstop.at_server_start))
        calls = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "start_wizard_bridge"
        ]
        self.assertEqual(len(calls), 1)
        wiz.start_wizard_bridge()
        self.assertIsNotNone(wiz.get_wizard_channel())

    def test_locks_and_visibility(self):
        for acc, char in (
            (self.owner, self.halvar),
            (self.bot, self.botchar),
            (self.admin, self.adminchar),
            (self.dev, self.devchar),
        ):
            for obj in (acc, char):
                self.assertTrue(self.chan.access(obj, "listen"), obj)
                self.assertTrue(self.chan.access(obj, "send"), obj)
                self.assertTrue(CmdWizard().access(obj, "cmd"), obj)
            self.assertTrue(self.chan.has_connection(acc))

        for obj in (self.player, self.playerchar):
            self.assertTrue(self.chan.access(obj, "listen"))
            self.assertTrue(self.chan.access(obj, "send"))
            self.assertTrue(CmdWizard().access(obj, "cmd"))

        channels.subscribe_to_default_channels(self.playerchar)
        self.assertTrue(self.chan.has_connection(self.player))
        self.assertFalse(self.chan.access(self.player, "control"))

        listing = self.call(CmdChannels(), "", caller=self.playerchar)
        self.assertIn("wizard", listing.lower())
        listing = self.call(CmdChannels(), "", caller=self.halvar)
        self.assertIn("wizard", listing.lower())

        self.call(CmdWizard(), " let me in", caller=self.playerchar)
        payloads = [json.loads(r.data) for r, _, _ in self.requests]
        self.assertEqual([p["text"] for p in payloads], ["let me in"])

    def test_both_commands_post_and_forward(self):
        from commands.default_cmdsets import AccountCmdSet, CharacterCmdSet

        cmdset = CharacterCmdSet()
        account_cmdset = AccountCmdSet()
        for name in ("wizard", "wiz"):
            for cs in (cmdset, account_cmdset):
                matches = [c for c in cs if c.key == name or name in c.aliases]
                self.assertTrue(any(isinstance(c, CmdWizard) for c in matches), name)

        self.call(CmdWizard(), " build a |rbridge|n", caller=self.halvar, cmdstring="wizard")
        self.call(CmdWizard(), " and a tower", caller=self.halvar, cmdstring="wiz")
        self.assertEqual(len(self.requests), 2)
        payloads = []
        for request, timeout, _ in self.requests:
            self.assertEqual(request.get_method(), "POST")
            self.assertEqual(request.full_url, wiz.WEBHOOK_URL)
            self.assertLessEqual(timeout, 10)
            t, sig = [p.split("=", 1)[1] for p in request.get_header("X-holm-signature").split(",")]
            self.assertEqual(sig, hmac.new(FAKE_SECRET, t.encode() + b"." + request.data, hashlib.sha256).hexdigest())
            payloads.append(json.loads(request.data))
        self.assertEqual([p["sender"] for p in payloads], ["Halvar", "Halvar"])
        self.assertEqual([p["text"] for p in payloads], ["build a |rbridge|n", "and a tower"])
        owner_lines = [m for who, m in self.delivered if who == "sebtroll"]
        self.assertEqual(owner_lines[0], "|nHalvar [|Mwizard|n]: build a bridge|n")
        self.assertIn("regular", [who for who, _ in self.delivered])

    def test_native_channel_command_is_forwarded(self):
        self.chan.msg("hello from account", senders=self.admin)
        self.assertEqual(json.loads(self.requests[0][0].data)["text"], "hello from account")

    def test_outbox_delivery_does_not_loop(self):
        first = wiz_reply.queue_reply("First reply.", self.outbox)
        second = wiz_reply.queue_reply("Second |greply|n here.", self.outbox)
        temp = self.outbox / ".reply-unfinished.tmp"
        temp.write_text("partial")
        bad = self.outbox / "99999999999999999999-bad.json"
        bad.write_text("not json")

        self.assertTrue(first.exists() and second.exists())
        wiz.start_wizard_bridge()
        script = list(search_script(wiz.SCRIPT_KEY))[0]
        with patch.object(wiz.logger, "log_err") as log:
            script.at_repeat()
        self.assertTrue(log.called)
        self.assertFalse(first.exists())
        self.assertFalse(second.exists())
        self.assertFalse(bad.exists())
        self.assertTrue(temp.exists())
        owner_lines = [m for who, m in self.delivered if who == "sebtroll"]
        self.assertEqual(owner_lines[0], "|nBuilder [|Mwizard|n]: First reply.|n")
        self.assertEqual(len(owner_lines), 2)
        self.assertIn("Builder [|Mwizard|n]", owner_lines[1])
        self.assertNotIn("|g", owner_lines[1])
        self.assertIn("regular", [who for who, _ in self.delivered])
        self.assertEqual(self.requests, [])
        self.thread.assert_not_called()
        self.assertEqual(wiz.deliver_outbox(), 0)

    def test_post_is_dispatched_off_reactor_thread(self):
        from twisted.internet import reactor
        from twisted.internet.threads import deferToThreadPool
        from twisted.python.threadpool import ThreadPool

        pool = ThreadPool(minthreads=1, maxthreads=2)
        pool.start()
        self.addCleanup(pool.stop)
        self.thread.side_effect = lambda fn, *args: deferToThreadPool(reactor, pool, fn, *args)
        done = threading.Event()
        release = threading.Event()
        workers = []

        def fake_open(request, timeout=None):
            workers.append(threading.get_ident())
            release.wait(3)
            done.set()
            return _Response(200)

        self.opener.open.side_effect = fake_open
        deferred = wiz.forward(self.halvar, "Halvar", "background")
        try:
            self.assertFalse(deferred.called)
        finally:
            release.set()
        self.assertTrue(done.wait(3))
        self.assertNotEqual(workers[0], threading.get_ident())
        # Prevent later callback activity from touching this test.
        deferred.addErrback(lambda failure: None)

    def test_failure_logs_safely_and_notifies_sender(self):
        self.opener.open.side_effect = urllib.error.HTTPError(
            wiz.WEBHOOK_URL, 401, FAKE_SECRET.decode(), {}, io_none()
        )
        with patch.object(wiz.logger, "log_err") as log, patch.object(type(self.owner), "msg") as msg:
            self.chan.msg("hello", wizard_sender=self.halvar)
        self.assertTrue(log.called)
        logged = " ".join(str(c) for c in log.call_args_list)
        self.assertIn("401", logged)
        self.assertNotIn(FAKE_SECRET.decode(), logged)
        texts = [text_of(c) for c in msg.call_args_list]
        self.assertTrue(any(wiz.plain(t) == wiz.FAILURE_MESSAGE for t in texts), texts)

        self.secret.unlink()
        with patch.object(wiz.logger, "log_err") as log, patch.object(type(self.owner), "msg") as msg:
            self.chan.msg("hello again", wizard_sender=self.halvar)
        self.assertIn("FileNotFoundError", str(log.call_args_list))
        self.assertTrue(msg.called)

    def test_unsubscribed_player_can_disconnect(self):
        self.chan.disconnect(self.player)
        self.delivered.clear()
        self.chan.msg("hello", wizard_bridge=True)
        self.assertNotIn("regular", [who for who, _ in self.delivered])
        self.assertFalse(self.chan.has_connection(self.player))
        self.assertEqual(self.requests, [])

    def test_cli_queues_atomic_file(self):
        # Exercise the standalone parser without touching the live server outbox.
        with patch.object(wiz_reply, "OUTBOX", self.outbox), patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(wiz_reply.main(["--", "-a message"]), 0)
        files = list(self.outbox.iterdir())
        self.assertEqual(len(files), 1)
        self.assertEqual(json.loads(files[0].read_text()), {"text": "-a message"})
        self.assertEqual(files[0].stat().st_mode & 0o777, 0o600)


    def test_command_parser_routes_name_and_alias(self):
        from evennia.commands.cmdhandler import cmdhandler
        from commands.default_cmdsets import CharacterCmdSet

        cmdset = CharacterCmdSet()
        for char in (self.halvar, self.playerchar, self.botchar):
            char.cmdset.add_default(cmdset, persistent=False)

        for char, line in (
            (self.halvar, "wizard add a fountain"),
            (self.halvar, "wiz add a lantern"),
            (self.botchar, "wizard hello from builder"),
            (self.playerchar, "wiz unauthorized message"),
        ):
            cmdhandler(char, line, testmode=True, session=None)

        payloads = [json.loads(r.data) for r, _, _ in self.requests]
        self.assertEqual(
            [(p["sender"], p["text"]) for p in payloads],
            [
                ("Halvar", "add a fountain"),
                ("Halvar", "add a lantern"),
                ("BuilderBot", "hello from builder"),
                ("sebtroll", "unauthorized message"),
            ],
        )

def io_none():
    return io.BytesIO(b"")
