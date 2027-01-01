"""
Daily world reboot for HOLM.

Once every day at 04:00 Europe/Lisbon (Lisbon local time) the world reboots:
  1. Everyone online sees a reboot announcement.
  2. The reboot counter and the time of the last reboot are recorded.
  3. Loose items lying on the ground are cleared, and missing starter
     equipment and the two formulas are respawned in the Adventurers' Guild
     Entrance. Items carried, worn or kept by characters are never touched.
  4. Killed or missing Valenholm NPCs (Watchmen, City Guards, Maren Vale) are
     respawned and restored to their home rooms and healthy state.
  5. Town monster respawn escalation is reset to tier 1 (hook for the
     monster system, see reset_monster_escalation).
  6. Per reboot character flags such as full_until_reboot are cleared.
     Completed quests, experience and inventories are preserved.
Floating moonflower vines are never restored.

The scheduler is a persistent Evennia script (daily_world_reboot) that checks
the clock once a minute, so it survives reloads and catches up if the server
was down at 04:00.
"""

import datetime
import importlib

from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_script
from evennia.utils.search import search_script

try:
    from zoneinfo import ZoneInfo
    LISBON = ZoneInfo("Europe/Lisbon")
except Exception:  # pragma: no cover
    LISBON = None

REBOOT_HOUR = 4
REBOOT_MINUTE = 0
SCRIPT_KEY = "daily_world_reboot"
STATE_CATEGORY = "reddragon_reboot"

STARTER_TAG = "starter_eq"


# ---------------------------------------------------------------- state
def _server():
    from evennia.server.models import ServerConfig
    return ServerConfig


def get_state(key, default=None):
    return _server().objects.conf(key, default=default)


def set_state(key, value):
    _server().objects.conf(key, value=value)


def reboot_count():
    return int(get_state("reboot_count", 0) or 0)


def now_lisbon():
    return datetime.datetime.now(LISBON) if LISBON else datetime.datetime.now()


def _slot_before(moment):
    """The most recent scheduled reboot time at or before moment."""
    slot = moment.replace(hour=REBOOT_HOUR, minute=REBOOT_MINUTE, second=0, microsecond=0)
    if slot > moment:
        slot -= datetime.timedelta(days=1)
    return slot


def next_reboot_at(moment=None):
    moment = moment or now_lisbon()
    return _slot_before(moment) + datetime.timedelta(days=1)


def _fmt(dt):
    if dt is None:
        return "never"
    if LISBON and dt.tzinfo:
        dt = dt.astimezone(LISBON)
    return dt.strftime("%d %b %Y at %H:%M") + " Lisbon time"


def _countdown(delta):
    total = max(0, int(delta.total_seconds()))
    hours, rem = divmod(total, 3600)
    minutes = rem // 60
    parts = []
    if hours:
        parts.append("%d hour%s" % (hours, "" if hours == 1 else "s"))
    parts.append("%d minute%s" % (minutes, "" if minutes == 1 else "s"))
    return " and ".join(parts)


def next_reboot_text():
    nxt = next_reboot_at()
    return "next reboot %s, in %s" % (_fmt(nxt), _countdown(nxt - now_lisbon()))


# ---------------------------------------------------------------- helpers
def _is_exit(obj):
    return obj.destination is not None


def _is_character(obj):
    return bool(obj.has_account) or obj.is_typeclass(
        "typeclasses.characters.Character", exact=False)


def _is_room(obj):
    return (obj is not None and obj.location is None and not _is_exit(obj)
            and not _is_character(obj))


def _fixed_scenery(obj):
    try:
        return any(str(lock).replace(" ", "").lower() == "get:false()" for lock in obj.locks.all())
    except Exception:
        return False


def _broadcast(text):
    from evennia.server.sessionhandler import SESSIONS

    count = 0
    for session in SESSIONS.get_sessions():
        try:
            session.msg(text)
            count += 1
        except Exception:
            pass
    return count


def clear_ground_items():
    """Remove loose items on the ground. Returns (clutter removed, starter items removed)."""
    from evennia.objects.models import ObjectDB

    clutter = 0
    starter = 0
    for obj in list(ObjectDB.objects.all()):
        try:
            if obj.pk is None or _is_exit(obj) or _is_character(obj):
                continue
            if not _is_room(obj.location):
                continue  # carried, worn or kept by someone, or nowhere
            if obj.contents and any(_is_character(c) for c in obj.contents):
                continue
            if obj.tags.get(category=STARTER_TAG):
                obj.delete()
                starter += 1
                continue
            if _fixed_scenery(obj):
                continue
            if obj.tags.get(category="illium_id") or obj.tags.get(category="iom_id"):
                continue
            obj.delete()
            clutter += 1
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    return clutter, starter


def restore_illium_npcs():
    """Respawn missing Valenholm NPCs and restore home, health and condition."""
    from evennia.utils.search import search_object_by_tag
    from world.illium import load_data, sync_illium

    data = load_data()
    before = {}
    for spec in data["npcs"]:
        found = search_object_by_tag(key=spec["id"], category="illium_id")
        before[spec["id"]] = bool(found)
    stats = sync_illium()
    restored = 0
    for spec in data["npcs"]:
        found = search_object_by_tag(key=spec["id"], category="illium_id")
        if not found:
            continue
        npc = found[0]
        for attr in ("hp", "health"):
            if npc.attributes.has(attr) and npc.attributes.has(attr + "_max"):
                setattr(npc.db, attr, npc.attributes.get(attr + "_max"))
        if npc.attributes.has("dead") and npc.db.dead:
            npc.db.dead = False
            restored += 1
        if npc.attributes.has("respawn_tier"):
            npc.db.respawn_tier = 1
        if npc.attributes.has("kill_count"):
            npc.db.kill_count = 0
    missing_before = sum(1 for v in before.values() if not v)
    return {"npcs_respawned": missing_before, "npcs_total": len(data["npcs"]),
            "npcs_created": stats.get("npcs_created", 0), "revived": restored}


def reset_monster_escalation():
    """Reset town monster respawn escalation back to tier 1.

    If a monster manager module exists (world.monsters, world.town_monsters or
    world.illium_monsters) and offers reset_escalation, reset_respawn_tiers or
    reset_monster_tiers, that function is called. Independently, every object
    or script carrying respawn_tier or kill_count is reset to 1 and 0.
    """
    result = {"manager_called": None, "objects_reset": 0}
    for modname in ("world.monsters", "world.town_monsters", "world.illium_monsters"):
        try:
            mod = importlib.import_module(modname)
        except ImportError:
            continue
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
            continue
        for fn in ("reset_escalation", "reset_respawn_tiers", "reset_monster_tiers"):
            if hasattr(mod, fn):
                try:
                    getattr(mod, fn)()
                    result["manager_called"] = "%s.%s" % (modname, fn)
                except Exception:
                    from evennia.utils import logger
                    logger.log_trace()
                break
        if result["manager_called"]:
            break

    from evennia.objects.models import ObjectDB
    from evennia.scripts.models import ScriptDB

    for store in (ObjectDB, ScriptDB):
        for obj in store.objects.all():
            try:
                changed = False
                if obj.attributes.has("respawn_tier") and obj.db.respawn_tier != 1:
                    obj.db.respawn_tier = 1
                    changed = True
                if obj.attributes.has("kill_count") and obj.db.kill_count:
                    obj.db.kill_count = 0
                    changed = True
                if changed:
                    result["objects_reset"] += 1
            except Exception:
                pass
    return result


def clear_character_flags():
    from evennia.objects.models import ObjectDB

    cleared = 0
    for obj in ObjectDB.objects.all():
        try:
            if not _is_character(obj):
                continue
            if obj.attributes.get("full_until_reboot"):
                cleared += 1
            obj.db.full_until_reboot = False
            obj.attributes.remove("full_reboot_count")
        except Exception:
            pass
    return cleared


# ---------------------------------------------------------------- reboot
def perform_reboot(reason="scheduled"):
    """Run a full daily world reboot. Returns a stats dict."""
    from world.equipment import sync_equipment

    number = reboot_count() + 1
    _broadcast("|yThe bells of Valenholm toll across the city. The world shudders softly and renews "
               "itself: the streets are swept clean, the fallen rise again, and every hearth is "
               "laid fresh for a new day.|n")

    clutter, starter_ground = clear_ground_items()
    eq = sync_equipment(reset=False)
    npcs = restore_illium_npcs()
    monsters = reset_monster_escalation()
    # reset_all_monsters deletes every illium_monster tagged monster, and the
    # Gnosis newbie area monsters carry that tag too. Put them back through the
    # normal spawn paths, otherwise the daily reboot empties all 24 Gnosis areas
    # (this happened on 29 Dec 2026 at 05:50 Lisbon time).
    respawned = {}
    try:
        from world.gnosis import ensure_gnosis_and_newbie_areas

        respawned["gnosis"] = ensure_gnosis_and_newbie_areas()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world.build_onboarding import build_onboarding

        build_onboarding()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world.areas.loader import spawn_wave1_areas, spawn_wave3_areas

        respawned["wave1"] = spawn_wave1_areas()
        respawned["wave3"] = spawn_wave3_areas()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world.ecosystem import ensure_ecosystem

        ensure_ecosystem()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    monsters["respawned_areas"] = respawned
    try:
        from world.undercroft import reset_undercroft

        dungeon = reset_undercroft()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        dungeon = {}
    try:
        from world.city_quests import apply_venue_identity

        apply_venue_identity()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    hunger = clear_character_flags()
    try:
        from world import newbie_rotation
        # A missed daily reboot during startup shares the startup rotation.
        if not newbie_rotation.startup_in_progress:
            newbie_rotation.rotate(reason="daily world reboot")
    except Exception:
        from evennia.utils import logger
        logger.log_trace()

    moment = now_lisbon()
    set_state("reboot_count", number)
    try:
        from world import secret_entrances, kings_grace
        secret_entrances.shift_secret_entrances()
        kings_grace.rotate_active_whim()
    except Exception:
        pass
    set_state("last_reboot_at", moment.isoformat())
    try:
        from world import reboot_meta

        stats_meta = reboot_meta.rotate(reason="daily reboot")
        from world import ecosystem
        ecosystem.reset_ecosystem()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    set_state("last_reboot_reason", reason)
    if reason == "scheduled":
        set_state("last_reboot_slot", _slot_before(moment).isoformat())
    elif get_state("last_reboot_slot") is None:
        set_state("last_reboot_slot", _slot_before(moment).isoformat())

    stats = {
        "reboot_count": number,
        "reason": reason,
        "at": moment.isoformat(),
        "ground_clutter_removed": clutter,
        "starter_items_cleared_from_ground": starter_ground,
        "starter_items_respawned": eq.get("created", 0),
        "starter_items_on_guild_floor": eq.get("on_floor", 0),
        "fullness_cleared": hunger,
    }
    stats.update(npcs)
    stats["monster_manager"] = monsters["manager_called"]
    stats["monster_tiers_reset"] = monsters["objects_reset"]
    stats.update(dungeon)

    _broadcast("|yThe world has rebooted (reboot %d). You may feel hungry again. The next daily "
               "reboot is %s.|n" % (number, _fmt(next_reboot_at())))
    return stats


def check_schedule():
    """Called every minute by the scheduler script."""
    moment = now_lisbon()
    slot = _slot_before(moment)
    last_slot = get_state("last_reboot_slot")
    if last_slot is None:
        # First run: remember the current slot without rebooting right away.
        set_state("last_reboot_slot", slot.isoformat())
        if get_state("last_reboot_at") is None:
            set_state("last_reboot_at", moment.isoformat())
        return None
    try:
        last = datetime.datetime.fromisoformat(last_slot)
    except Exception:
        last = None
    if last is None or last < slot:
        # Record the slot first so an interrupted reboot never loops on restart.
        set_state("last_reboot_slot", slot.isoformat())
        return perform_reboot(reason="scheduled")
    return None


class DailyRebootScript(DefaultScript):
    """Checks once a minute whether the 04:00 Lisbon daily reboot is due."""

    def at_script_creation(self):
        self.key = SCRIPT_KEY
        self.desc = "HOLM daily world reboot at 04:00 Lisbon time"
        self.interval = 60
        self.persistent = True
        self.start_delay = True

    def at_repeat(self):
        check_schedule()


def skip_missed_reboot():
    """At server start, mark any missed reboot slot as done instead of running a full
    world reboot inside startup (that froze boots for 15+ minutes)."""
    slot = _slot_before(now_lisbon())
    set_state("last_reboot_slot", slot.isoformat())


def ensure_reboot_script():
    existing = search_script(SCRIPT_KEY)
    if existing:
        scr = existing[0]
        if not scr.is_active:
            scr.start()
        skip_missed_reboot()
        return scr
    scr = create_script("world.reboot.DailyRebootScript", key=SCRIPT_KEY, persistent=True, interval=60)
    skip_missed_reboot()
    return scr


def reboot_status(char=None):
    lines = ["Daily reboot"]
    count = reboot_count()
    last = get_state("last_reboot_at")
    try:
        last_dt = datetime.datetime.fromisoformat(last) if last else None
    except Exception:
        last_dt = None
    lines.append("Reboots so far: %d." % count)
    if last_dt:
        ago = now_lisbon() - last_dt
        lines.append("Last reboot: %s (%s ago)." % (_fmt(last_dt), _countdown(ago)))
    else:
        lines.append("Last reboot: none yet.")
    nxt = next_reboot_at()
    lines.append("Next daily reboot: %s, in %s." % (_fmt(nxt), _countdown(nxt - now_lisbon())))
    lines.append("Each reboot clears loose items from the ground, restores the guild's starter "
                 "equipment, respawns fallen creatures and makes everyone hungry again.")
    if char is not None:
        from world.quests import fullness_line
        lines.append(fullness_line(char))
    return "\n".join(lines)
