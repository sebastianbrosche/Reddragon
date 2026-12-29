"""Private native Evennia wizard channel and signed webhook bridge to Builder."""

import hashlib
import hmac
import json
import os
import stat
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from django.conf import settings
from twisted.internet import threads

from evennia.accounts.models import AccountDB
from evennia.comms.models import ChannelDB
from evennia.scripts.scripts import DefaultScript
from evennia.utils import ansi, logger
from evennia.utils.create import create_channel, create_script
from evennia.utils.search import search_script

WEBHOOK_URL = "https://api2.cursor.sh/automations/webhook/623792d7-4cc1-5135-9585-12909f81875e"
SECRET_PATH = Path("/workspace/reddragon/.secrets/holm_wizard_webhook_secret")
OUTBOX = Path(settings.GAME_DIR) / "server" / "wiz_outbox"
TIMEOUT = 8
SCRIPT_KEY = "holm_wizard_outbox"
FAILURE_MESSAGE = "The wizard did not hear that. Try again."
MEMBER_ACCOUNTS = ("sebtroll", "builder")
CHANNEL_TYPECLASS = "typeclasses.channels.WizardChannel"

_post_lock = threading.Lock()
_reported_outbox_errors = set()


class WebhookError(Exception):
    """Safe error containing only an HTTP status code."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def plain(text):
    text = str(text or "")
    return ansi.strip_raw_ansi(ansi.parse_ansi(text, strip_ansi=True))


def format_line(sender_name, text):
    return "|n%s [|Mwizard|n]: %s|n" % (ansi.raw(plain(sender_name)), ansi.raw(plain(text)))


def subscriber(obj):
    if obj is None:
        return None
    account = getattr(obj, "account", None)
    return account if account is not None else obj


def get_wizard_channel():
    for chan in ChannelDB.objects.filter(db_key__iexact="wizard"):
        return chan
    return None


def wizard_access():
    """Native permission locks plus account-specific locks for the two named accounts."""
    parts = ["perm(Admin)", "perm(Developer)"]
    for name in MEMBER_ACCOUNTS:
        account = AccountDB.objects.filter(username__iexact=name).first()
        if account is not None:
            parts.append("pid(%d)" % account.id)
    return " or ".join(parts)


def subscribe(obj, chan=None):
    chan = chan if chan is not None else get_wizard_channel()
    target = subscriber(obj)
    if chan is None or target is None:
        return False
    if not chan.access(target, "listen"):
        return False
    if not chan.has_connection(target):
        return bool(chan.connect(target))
    return True


def sync_subscriptions(chan):
    for sub in list(chan.subscriptions.all()):
        if not chan.access(sub, "listen"):
            chan.disconnect(sub)
    for account in AccountDB.objects.filter(is_active=True):
        subscribe(account, chan)


def ensure_wizard_channel():
    """Create or verify the private channel. Separate from the public channels."""
    access = wizard_access()
    locks = "listen:%s;send:%s;control:perm(Admin);view:%s;read:%s" % (
        access, access, access, access
    )
    chan = get_wizard_channel()
    if chan is None:
        chan = create_channel(
            key="wizard",
            aliases=["wiz"],
            desc="Private channel for talking to Builder.",
            locks=locks,
            typeclass=CHANNEL_TYPECLASS,
        )
    else:
        if not chan.is_typeclass(CHANNEL_TYPECLASS, exact=True):
            chan = chan.swap_typeclass(CHANNEL_TYPECLASS, clean_attributes=False) or get_wizard_channel()
        if "wiz" not in [a.lower() for a in chan.aliases.all()]:
            chan.aliases.add("wiz")
    if chan.db_lock_storage != locks and chan.locks.get() != locks:
        chan.locks.clear()
        chan.locks.add(locks)
    sync_subscriptions(chan)
    return chan


def build_request(sender, text, secret=None, now=None):
    """Return the exact JSON body and signed headers for one webhook POST."""
    if secret is None:
        secret = SECRET_PATH.read_bytes()
    if not secret:
        raise ValueError("Webhook secret is empty")
    if isinstance(secret, str):
        secret = secret.encode("utf-8")
    instant = time.time() if now is None else now
    payload = {
        "sender": str(sender),
        "text": str(text),
        "ts": datetime.fromtimestamp(instant, ZoneInfo("Europe/Lisbon")).isoformat(timespec="seconds"),
    }
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    t = str(int(instant))
    signature = hmac.new(secret, t.encode("ascii") + b"." + body, hashlib.sha256).hexdigest()
    headers = {
        "Content-Type": "application/json",
        "X-HOLM-Signature": "t=%s,v1=%s" % (t, signature),
        "User-Agent": "HOLM-Wizard-Channel/1.0",
    }
    return body, headers


def post_webhook(sender, text):
    """Blocking POST. Only call from a worker thread or a standalone test."""
    body, headers = build_request(sender, text)
    request = urllib.request.Request(WEBHOOK_URL, data=body, headers=headers, method="POST")
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=TIMEOUT) as response:
            status = response.getcode()
    except urllib.error.HTTPError as err:
        code = err.code
        err.close()
        raise WebhookError(code) from None
    if not 200 <= status < 300:
        raise WebhookError(status)
    return status


def _ordered_post(sender, text):
    with _post_lock:
        return post_webhook(sender, text)


def notify_failure(sender):
    target = subscriber(sender)
    if target is not None:
        try:
            target.msg("|n%s|n" % FAILURE_MESSAGE if isinstance(target, AccountDB) else FAILURE_MESSAGE)
        except Exception:
            logger.log_err("Wizard channel could not notify the sender about a webhook failure.")


def forward(sender, sender_name, text):
    """Queue a signed POST without blocking the game reactor."""

    def failed(error):
        if hasattr(error, "value") and hasattr(error, "type"):
            error = error.value
        if isinstance(error, WebhookError):
            detail = "HTTP %s" % error.args[0]
        else:
            detail = type(error).__name__
        logger.log_err("Wizard channel webhook failed: %s" % detail)
        notify_failure(sender)
        return None

    try:
        deferred = threads.deferToThread(_ordered_post, str(sender_name), str(text))
        deferred.addErrback(failed)
        return deferred
    except Exception as err:
        failed(err)
        return None


def sender_name(sender):
    if isinstance(sender, AccountDB):
        puppets = sender.get_all_puppets()
        if len(puppets) == 1:
            return puppets[0].key
        last = sender.db._last_puppet
        if last is not None and (not puppets or last in puppets):
            return last.key
        if puppets:
            return puppets[0].key
    return str(getattr(sender, "key", sender))


def deliver_outbox(directory=None):
    """Broadcast queued Builder replies in order and remove delivered files."""
    directory = Path(directory) if directory is not None else OUTBOX
    if not directory.is_dir():
        return 0
    paths = sorted(directory.glob("*.json"))
    if not paths:
        return 0
    chan = get_wizard_channel()
    if chan is None or not chan.is_typeclass(CHANNEL_TYPECLASS, exact=True):
        chan = ensure_wizard_channel()
    delivered = 0
    for path in paths:
        try:
            fd = os.open(str(path), os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(fd, "r", encoding="utf-8") as handle:
                if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                    raise ValueError("Not a regular file")
                data = json.load(handle)
            text = data.get("text") if isinstance(data, dict) else None
            if not isinstance(text, str) or not text.strip():
                raise ValueError("Empty or invalid reply")
        except FileNotFoundError:
            continue
        except (OSError, ValueError, UnicodeError) as err:
            logger.log_err("Discarding invalid wizard reply %s (%s)." % (path.name, type(err).__name__))
            path.unlink(missing_ok=True)
            continue
        try:
            sync_subscriptions(chan)
            chan.msg(text, wizard_bridge=True, bypass_mute=False)
        except Exception as err:
            if path.name not in _reported_outbox_errors:
                logger.log_err("Could not deliver wizard reply %s (%s)." % (path.name, type(err).__name__))
                _reported_outbox_errors.add(path.name)
            break
        path.unlink(missing_ok=True)
        _reported_outbox_errors.discard(path.name)
        delivered += 1
        logger.log_msg("Wizard channel delivered Builder reply %s." % path.name)
    return delivered


class WizardOutboxScript(DefaultScript):
    def at_script_creation(self):
        self.key = SCRIPT_KEY
        self.desc = "Delivers Builder replies to the private wizard channel."
        self.interval = 2
        # Evennia stops non-persistent scripts after at_server_start,
        # once the portal has finished syncing sessions.
        self.persistent = True
        self.start_delay = True

    def at_repeat(self, **kwargs):
        deliver_outbox()


def start_wizard_bridge():
    chan = ensure_wizard_channel()
    OUTBOX.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(str(OUTBOX), 0o700)
    existing = list(search_script(SCRIPT_KEY))
    if existing:
        script = existing[0]
        for extra in existing[1:]:
            extra.delete()
        if not script.is_typeclass("world.wizard_channel.WizardOutboxScript", exact=True):
            script.delete()
            script = None
        else:
            if not script.db_persistent:
                script.db_persistent = True
                script.save(update_fields=["db_persistent"])
            task = script.ndb._task
            if int(script.interval or 0) != 2 or not script.is_active or not task or not task.running:
                script.start(interval=2, start_delay=True)
            return chan
    create_script(
        WizardOutboxScript,
        key=SCRIPT_KEY,
        interval=2,
        persistent=True,
        start_delay=True,
        autostart=True,
    )
    return chan
