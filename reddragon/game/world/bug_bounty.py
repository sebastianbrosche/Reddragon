"""Friendly bug reports with a bug bounty (Sebastian 29 Dec 2026).

Players never see raw tracebacks. Evennia still logs the full trace to
server.log, and every bug is also appended to server/logs/bug_reports.log.
The first time a character hits a given bug they get a bounty in XP.
"""
import hashlib
import random
import time
import traceback

BOUNTY_XP = 1000
BUG_LOG = "server/logs/bug_reports.log"

BOUNTY_LINES = (
    "You have triggered a bug. Well done, here is %d experience. We are working on it.",
    "You found a bug. The realm thanks you with %d experience. We are on it.",
    'Congratulations, you broke something. Have %d experience while we fix this shit.',
    'Well, that broke. Take %d experience and pretend you did not see it.',
    'You found a crack in the world. Here is %d experience for your trouble.',
    'Something just fell over. Have %d experience while we sweep it up.',
    'The code tripped on its own shoelaces. %d experience for you.',
    'You broke it. Nobody is mad. Have %d experience.',
    'Somewhere a programmer just screamed. Have %d experience.',
    'That was not supposed to happen. %d experience, and our apologies.',
    'You found a bug before the bug found you. %d experience.',
    'The world hiccupped. Have %d experience while we slap its back.',
    'Great, now it is on fire. Have %d experience while we find the bucket.',
    'The gods of code are embarrassed. Have %d experience as hush money.',
    'You poked a hole in reality. %d experience while we patch it.',
    'Bug spotted. Bonus earned. %d experience while we clean up this mess.',
    'Something exploded behind the curtain. Have %d experience and keep playing.',
    'Oops. Not your fault. Here is %d experience while we fix it.',
    "A bug crawls out of the code. You squash it for %d experience. We are fixing it.",
    "You poked the world and it squeaked. Here is %d experience. We are working on it.",
)
REPEAT_LINES = (
    "A bug was found and has been reported.",
    "That bug again. It has been reported, and we are working on it.",
    "Still broken, sorry. The bug has been reported.",
)


def _character(receiver):
    """Resolve a Character from a session, account or object receiver."""
    for attr in ("puppet", "character"):
        obj = getattr(receiver, attr, None)
        if obj is not None and hasattr(obj, "db"):
            return obj
    try:
        puppets = receiver.get_all_puppets() if hasattr(receiver, "get_all_puppets") else None
        if puppets:
            return puppets[0]
    except Exception:
        pass
    if hasattr(receiver, "db") and hasattr(receiver, "location"):
        return receiver
    return None


def _signature(tb_text):
    frames = [ln.strip() for ln in tb_text.splitlines() if ln.strip().startswith("File ")]
    last = tb_text.strip().splitlines()[-1] if tb_text.strip() else "unknown"
    key = (frames[-1] if frames else "") + "|" + last.split(":")[0]
    return hashlib.sha1(key.encode("utf-8", "ignore")).hexdigest()[:12], last


def report(receiver, stringtuple=None, cmdid=None):
    """Drop-in replacement for evennia.commands.cmdhandler._msg_err."""
    from evennia.utils import logger

    tb_text = traceback.format_exc()
    logger.log_trace()
    sig, last = _signature(tb_text)
    char = _character(receiver)
    who = getattr(char, "key", None) or getattr(receiver, "key", "unknown")
    try:
        with open(BUG_LOG, "a", encoding="utf-8") as fh:
            fh.write("%s | %s | %s | %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), sig, who, last))
    except Exception:
        pass
    line = random.choice(REPEAT_LINES)
    from world.character_creation import rewards_allowed
    if char is not None and rewards_allowed(char):
        seen = list(char.db.bugs_found or [])
        if sig not in seen:
            seen.append(sig)
            char.db.bugs_found = seen[-200:]
            char.db.xp = int(char.db.xp or 0) + BOUNTY_XP
            line = random.choice(BOUNTY_LINES) % BOUNTY_XP
    try:
        receiver.msg(line)
    except Exception:
        pass


def install():
    """Route Evennia's untrapped-error message through the friendly reporter."""
    from evennia.commands import cmdhandler

    cmdhandler._msg_err = report
