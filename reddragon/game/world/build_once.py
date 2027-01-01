"""Build world content once, the way Evennia intends.

The world lives in the database and is loaded on every start, so the startup
builders only need to run again when their source content changes. Each builder
gets one ServerConfig key (holm_built_<name>) holding a hash of its source
files. When the hash is unchanged the builder is skipped. When the source
changes (new rooms, exits, monsters or shop folk after a deploy) the builder
runs once and the new hash is stored.

Dead monsters are not rebuilt here. Their normal respawn timers bring them back.
"""

import hashlib
import os
import time

GAME_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(os.path.dirname(GAME_DIR), "data")
KEY_PREFIX = "holm_built_"
_SUFFIXES = (".py", ".json")


def _files(paths):
    for rel in paths:
        path = rel if os.path.isabs(rel) else os.path.normpath(os.path.join(GAME_DIR, rel))
        if os.path.isdir(path):
            for root, dirs, files in os.walk(path):
                dirs[:] = sorted(d for d in dirs if d != "__pycache__")
                for name in sorted(files):
                    if name.endswith(_SUFFIXES):
                        yield os.path.join(root, name)
        elif os.path.exists(path):
            yield path


def content_hash(paths):
    digest = hashlib.sha1()
    for path in sorted(set(_files(paths))):
        digest.update(os.path.relpath(path, GAME_DIR).encode("utf-8"))
        with open(path, "rb") as fh:
            digest.update(fh.read())
    return digest.hexdigest()


def _conf():
    from evennia.server.models import ServerConfig
    return ServerConfig.objects


def needs_build(name, paths, world_built=None):
    """True when this builder has never been recorded or its source changed.

    On the first start after this gating is deployed nothing is recorded yet.
    If world_built() shows the content is already in the database, record the
    current hash and skip, so that first start is fast too.
    """
    stored = _conf().conf(KEY_PREFIX + name)
    if stored is None and world_built is not None and world_built():
        mark_built(name, paths)
        return False
    return stored != content_hash(paths)


def world_exists():
    """True when the world is already in the database (not a fresh install)."""
    from evennia.objects.models import ObjectDB
    return ObjectDB.objects.count() > 100


def mark_built(name, paths):
    _conf().conf(KEY_PREFIX + name, value=content_hash(paths))


def run_if_changed(name, paths, func, *args, world_built=None, **kwargs):
    """Run func only when the builder's source content changed. Returns True if it ran."""
    from evennia.utils import logger

    started = time.time()
    try:
        if not needs_build(name, paths, world_built or world_exists):
            return False
    except Exception:
        logger.log_trace()
    try:
        func(*args, **kwargs)
    except Exception:
        logger.log_trace()
        logger.log_info("HOLM startup: %s failed after %.1fs, will retry next start."
                        % (name, time.time() - started))
        return True
    try:
        mark_built(name, paths)
    except Exception:
        logger.log_trace()
    logger.log_info("HOLM startup: built %s in %.1fs." % (name, time.time() - started))
    return True
