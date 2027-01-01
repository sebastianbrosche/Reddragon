"""Keep ordinary monster respawns within five minutes, including saved timers.

Full area bosses (720 seconds) and hidden equipment boss lairs (1800 seconds)
keep their existing deliberately long timers. Minibosses and lair guards do
not have an exception.
"""

import importlib
import time

CAP = 300
_last_species = 0.0


def _specs(script, path):
    modname = path.rsplit(".", 1)[0]
    mod = importlib.import_module(modname)
    cls = path.rsplit(".", 1)[1]
    if cls == "MidHighRespawnScript":
        area = script.db.area_module
        if not area:
            return {}, "due", "mid"
        return importlib.import_module(area).MONSTER_SPECS, "due", "mid"
    if cls == "BossLairRespawnScript":
        return mod.MONSTER_SPECS, "at", "lair"
    return mod.MONSTER_SPECS, "at", "mid"


def exempt(spec, kind):
    if kind == "lair":
        return spec.get("role") == "boss"
    return bool(spec.get("is_boss"))


def limit_queue(script, specs, field, kind, now=None):
    now = time.time() if now is None else now
    queue = list(script.db.queue or [])
    changed = False
    out = []
    due = False
    for entry in queue:
        item = dict(entry)
        at = float(item.get(field, 0) or 0)
        spec = specs.get(item.get("mob_id"), {})
        if at > now + CAP and not exempt(spec, kind):
            # Legacy timers did not record when the monster died.
            at = now + 240
            item[field] = at
            changed = True
        if at <= now:
            due = True
        out.append(item)
    if changed:
        script.db.queue = out
    return due


def tick(now=None):
    global _last_species
    from evennia.scripts.models import ScriptDB
    from evennia.utils import logger

    now = time.time() if now is None else now
    classes = (
        "MidHighRespawnScript",
        "GossamerSwampRespawnScript",
        "BossLairRespawnScript",
        "BlackspireAbyssRespawnScript",
        "ShatteredAstralRespawnScript",
        "StormTitanCrownRespawnScript",
    )
    paths = {
        "world.midhigh_engine.MidHighRespawnScript",
        "world.gossamer_swamp.GossamerSwampRespawnScript",
        "world.boss_lairs.BossLairRespawnScript",
        "world.area_blackspire_abyss.BlackspireAbyssRespawnScript",
        "world.area_shattered_astral_wastes.ShatteredAstralRespawnScript",
        "world.area_storm_titan_crown.StormTitanCrownRespawnScript",
    }
    for script in ScriptDB.objects.filter(db_typeclass_path__in=paths):
        try:
            if not script.db.queue:
                continue
            path = script.db_typeclass_path
            if path.rsplit(".", 1)[1] not in classes:
                continue
            specs, field, kind = _specs(script, path)
            if limit_queue(script, specs, field, kind, now):
                # Poll from the five second maintenance tick so the area
                # script's own 30 or 60 second interval cannot exceed the cap.
                script.at_repeat()
        except Exception:
            logger.log_trace()

    if now - _last_species >= 60:
        _last_species = now
        for script in ScriptDB.objects.filter(
                db_typeclass_path="world.island_species_runtime.SpeciesHomeRespawnScript"):
            try:
                script.restore_due(now)
            except Exception:
                logger.log_trace()
