#!/usr/bin/env python3
"""
Queue a reply from Builder to the private HOLM wizard channel.

Usage (from /workspace/reddragon/game):
    python tools/wiz_reply.py "text"

Use -- before text that starts with a dash, or pass - to read the text from stdin:
    python tools/wiz_reply.py -- "-first point"

The running Evennia server checks server/wiz_outbox/ every 2 seconds, broadcasts
each queued message to the wizard channel as "Builder", and deletes the file.
These replies never trigger the webhook. Replies queued while the server is down
are delivered after it starts.
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

OUTBOX = Path(__file__).resolve().parent.parent / "server" / "wiz_outbox"


def normalize_dashes(text):
    for code in (0x2014, 0x2013):
        dash = chr(code)
        text = text.replace(" " + dash + " ", ", ").replace(dash, ", ")
    return text


def queue_reply(text, directory=None):
    text = normalize_dashes(str(text)).strip()
    if not text:
        raise ValueError("The reply text is empty.")
    directory = Path(directory) if directory is not None else OUTBOX
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(str(directory), 0o700)
    fd, tmp = tempfile.mkstemp(prefix=".reply-", suffix=".tmp", dir=str(directory))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"text": text}, handle, ensure_ascii=False)
            handle.write("\n")
        suffix = Path(tmp).name[len(".reply-"):-len(".tmp")]
        target = directory / ("%020d-%s.json" % (time.time_ns(), suffix))
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise
    return target


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args in (["-h"], ["--help"]):
        print(__doc__.strip())
        return 0 if args else 2
    if args == ["-"]:
        text = sys.stdin.read()
    else:
        if args[0] == "--":
            args = args[1:]
        text = " ".join(args)
    try:
        queue_reply(text)
    except (OSError, ValueError) as err:
        print("Could not queue wizard reply: %s" % err, file=sys.stderr)
        return 1
    print("Queued Builder reply for the wizard channel.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
