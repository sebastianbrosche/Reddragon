"""
Live player session transcript logging for HOLM.

Records every command a player executes and every output text line sent to
them (ANSI-stripped, box-local timestamped) in real time to:
  - server/logs/live_playtest.log           (combined rolling log)
  - server/logs/sessions/<safe_char>.log    (per-character log)

Defensive try/except everywhere so logging never disrupts gameplay or tests.
During evennia test runs, logging is skipped unless HOLM_LIVE_LOG_DIR is set.

No em dashes or en dashes.
"""

import os
import re
import sys
import time

MAX_LOG_BYTES = 2 * 1024 * 1024  # ~2 MB rolling cap

_ANSI_ESC_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_SAFE_KEY_RE = re.compile(r"[^A-Za-z0-9_.-]+")


def _in_test_mode():
    if os.environ.get("HOLM_LIVE_LOG_DIR"):
        return False
    argv = " ".join(str(a) for a in (sys.argv or []))
    return " test" in (" " + argv) or "pytest" in argv or "unittest" in argv


def log_dir():
    override = os.environ.get("HOLM_LIVE_LOG_DIR")
    if override:
        return override
    here = os.path.dirname(os.path.abspath(__file__))
    game_root = os.path.dirname(here)
    return os.path.join(game_root, "server", "logs")


def combined_log_path():
    return os.path.join(log_dir(), "live_playtest.log")


def session_log_path(char_key):
    safe = _SAFE_KEY_RE.sub("_", str(char_key or "unknown").strip().lower()).strip("_.")
    if not safe:
        safe = "unknown"
    return os.path.join(log_dir(), "sessions", "%s.log" % safe)


def strip_all_ansi(text):
    if text is None:
        return ""
    if isinstance(text, tuple) and len(text) >= 1:
        text = text[0]
    if not isinstance(text, str):
        text = str(text)
    try:
        from commands.preferences import strip_ansi_markup

        text = strip_ansi_markup(text)
    except Exception:
        pass
    try:
        from evennia.utils.ansi import strip_ansi

        text = strip_ansi(text)
    except Exception:
        pass
    text = _ANSI_ESC_RE.sub("", text)
    return text


def _rotate_if_needed(path):
    try:
        if os.path.exists(path) and os.path.getsize(path) >= MAX_LOG_BYTES:
            backup = path + ".1"
            if os.path.exists(backup):
                os.remove(backup)
            os.replace(path, backup)
    except Exception:
        pass


def _append_lines(path, lines):
    if not lines:
        return
    try:
        parent = os.path.dirname(path)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent, exist_ok=True)
        _rotate_if_needed(path)
        with open(path, "a", encoding="utf-8") as fh:
            for ln in lines:
                fh.write(ln + "\n")
    except Exception:
        pass


def _is_loggable_char(char):
    if char is None:
        return False
    try:
        if getattr(getattr(char, "ndb", None), "_force_live_log", False):
            return True
        if os.environ.get("HOLM_LIVE_LOG_DIR"):
            return True
        if getattr(char, "has_account", False):
            return True
        sess = getattr(char, "sessions", None)
        if sess is not None and sess.count() > 0:
            return True
    except Exception:
        return False
    return False


def _timestamp():
    return time.strftime("%H:%M:%S", time.localtime())


def log_command(char, raw_cmd):
    """Record a command string executed by a player character."""
    if _in_test_mode() or not _is_loggable_char(char):
        return
    try:
        cmd = strip_all_ansi(raw_cmd).replace("\r", "").strip()
        if not cmd:
            return
        ts = _timestamp()
        key = str(getattr(char, "key", "unknown") or "unknown")
        _append_lines(combined_log_path(), ["[%s] [%s] > %s" % (ts, key, cmd)])
        _append_lines(session_log_path(key), ["[%s] > %s" % (ts, cmd)])
    except Exception:
        pass


def log_output(char, text):
    """Record ANSI-stripped output text lines sent to a player character."""
    if _in_test_mode() or not _is_loggable_char(char):
        return
    try:
        clean = strip_all_ansi(text)
        if not clean:
            return
        ts = _timestamp()
        key = str(getattr(char, "key", "unknown") or "unknown")
        raw_lines = clean.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        comb = []
        indiv = []
        for ln in raw_lines:
            comb.append("[%s] [%s] < %s" % (ts, key, ln))
            indiv.append("[%s] < %s" % (ts, ln))
        _append_lines(combined_log_path(), comb)
        _append_lines(session_log_path(key), indiv)
    except Exception:
        pass
