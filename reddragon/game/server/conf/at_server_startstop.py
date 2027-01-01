"""
Server startstop hooks

This module contains functions called by Evennia at various
points during its startup, reload and shutdown sequence. It
allows for customizing the server operation as desired.

This module must contain at least these global functions:

at_server_init()
at_server_start()
at_server_stop()
at_server_reload_start()
at_server_reload_stop()
at_server_cold_start()
at_server_cold_stop()

"""


_GNOSIS_SOURCES = ["world/gnosis.py", "world/gnosis_extra.py", "world/gnosis_maps",
                   "world/newbie_quests.py", "world/sisong.py"]

_STEP_TIMES = []


def _step(label, func, *args, **kwargs):
    """Run one startup step, log how long it took, and never let it stop startup."""
    import time
    from evennia.utils import logger

    started = time.time()
    try:
        return func(*args, **kwargs)
    except Exception:
        logger.log_trace()
    finally:
        took = time.time() - started
        _STEP_TIMES.append((label, took))
        if took >= 0.5:
            logger.log_info("HOLM startup step %s took %.1fs." % (label, took))


def _once(name, paths, func, *args, **kwargs):
    """Run a world builder only when its source content changed (world.build_once)."""
    from world.build_once import run_if_changed

    return _step(name, run_if_changed, name, paths, func, *args, **kwargs)


def _log_startup_times():
    from evennia.utils import logger

    total = sum(t for _, t in _STEP_TIMES)
    slow = ", ".join("%s %.1fs" % (n, t) for n, t in _STEP_TIMES if t >= 0.5) or "none over 0.5s"
    logger.log_info("HOLM startup steps finished in %.1fs. Slow steps: %s." % (total, slow))
    del _STEP_TIMES[:]


def at_server_init():
    """
    This is called first as the server is starting up, regardless of how.
    """
    # Runs before reload and startup builders, which look up rooms by name.
    try:
        from world.valenholm_rename import safe_migrate_all as migrate_valenholm

        migrate_valenholm()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()


def at_server_start():
    """
    This is called every time the server starts up, regardless of
    how it was shut down.
    """
    from world import newbie_rotation
    newbie_rotation.startup_in_progress = True
    try:
        from world import lava_golem
        lava_golem.restore()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    # Dawnweaver paths: shields, reflections and vulnerability hooks.
    try:
        from world import dawnweaver

        dawnweaver.install()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Protect active Ticket of Life users from the beginning of startup.
    try:
        from world.gifts import install_hooks
        install_hooks()
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    # Beginner hint timer and level-up congratulations.
    try:
        from world import first_steps, first_steps_pacing

        first_steps.install()
        first_steps_pacing.ensure_ticker(force=True)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Overcap mastery belongs to each Guild Master (world.overcap_play).
    try:
        from world.overcap_play import ensure_trainer

        _once("guild_master_overcap", ["world/overcap_play.py", "world/guild_master_training.py"], ensure_trainer)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Gear wear and smith repair hooks (world.gear_wear).
    try:
        from world.gear_wear import install_hooks as install_gear_wear

        install_gear_wear()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # The potion rename module was never committed. Run it only if it exists.
    try:
        import importlib.util

        if importlib.util.find_spec("world.potion_rename") is not None:
            from world.potion_rename import safe_migrate_all as migrate_potion_names

            _step("potion_rename", migrate_potion_names)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world.guild_rename import safe_migrate_all

        safe_migrate_all()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        # Druid / Thornblade display rename and Portal Room doors.
        from world.druid_rename import safe_migrate_all as migrate_druid_names

        _once("druid_rename", ["world/druid_rename.py"], migrate_druid_names)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Private wizard channel and Builder reply outbox.
    try:
        from world.wizard_channel import start_wizard_bridge

        start_wizard_bridge()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Friendly bug reports with an XP bounty instead of raw tracebacks.
    try:
        from world import bug_bounty

        bug_bounty.install()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Keep the daily world reboot scheduler (04:00 Lisbon time) running.
    try:
        from world.reboot import ensure_reboot_script

        ensure_reboot_script()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world.interlude_events import ensure_interlude_ticker

        ensure_interlude_ticker()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Hourly Sovereign plots.
    try:
        from world.llm_ruler import ensure_ruler_ticker

        ensure_ruler_ticker()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Rotate per-reboot monster guild kits and special effects seed.
    try:
        from world import mob_reboot_kits

        mob_reboot_kits.rotate_reboot_seed()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Place the Valenholm shop and craft folk and give players the systems commands.
    try:
        from world.evennia_systems import setup_systems

        _once("systems", ["world/evennia_systems.py"], setup_systems)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Make sure the Valenholm town monsters are spawned and their timers restored.
    try:
        from world.monsters import ensure_slots, ensure_maintenance_script

        _once("town_monsters", ["world/monsters.py", "../data/illium_monsters.json"], ensure_slots)
        _step("monster_maintenance_script", ensure_maintenance_script)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure starter newbie weapons, Achman, and the Hall of Guild Masters are ready.
    try:
        from world.playground import ensure_playground

        _once("playground", ["world/playground.py"], ensure_playground)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Seed the Valenholm food chain (stray cats, street dogs, butcher scraps).
    try:
        from world.ecosystem import ensure_ecosystem

        _once("ecosystem", ["world/ecosystem.py"], ensure_ecosystem)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure Wave 1 areas (Coastlines and Cockroach Lair) are spawned and linked.
    try:
        from world.areas.loader import spawn_wave1_areas

        _once("wave1_areas", ["world/areas", "world/island_species.py"], spawn_wave1_areas)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure the Wave 2 island packs and Hell are spawned and linked.
    try:
        from world.areas.loader import spawn_wave3_areas

        _once("wave3_areas", ["world/areas", "world/island_species.py"], spawn_wave3_areas)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Grade all live monsters to the canonical XP/HP/damage curve and area tags.
    try:
        from world import monster_grading

        _once("monster_grading", ["world/monster_grading.py", "world/high_combat.py"], monster_grading.sync_all_monsters)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure the Sovereign Antechamber, Throne Room, and sitting Monarch are ready.
    try:
        from world.throne import ensure_throne_room

        _once("throne", ["world/throne.py"], ensure_throne_room)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure Wave F systems: Sovereign Whim, Contraption Workshop, Shifting Secret Entrances, KoL Puzzles.
    try:
        from world import kings_grace, hexing, secret_entrances, puzzles_kol

        kings_grace.ensure_active_whim()
        _once("hexing_workshop", ["world/hexing.py"], hexing.ensure_workshop_room)
        _once("secret_entrances", ["world/secret_entrances.py"], secret_entrances.ensure_secret_entrances)
        _once("kol_puzzles", ["world/puzzles_kol.py"], puzzles_kol.ensure_kol_puzzles)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Keep The Gossamer Fen (far southeast party swamp) respawn script active.
    try:
        from world import gossamer_swamp

        gossamer_swamp.ensure_respawn_script()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure native Evennia DefaultChannels and the 2-minute Gnosis Newbie tip broadcaster.
    try:
        from world.channels import ensure_default_channels, ensure_gnosis_tip_script

        ensure_default_channels()
        ensure_gnosis_tip_script()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Native read-only [Death] channel, and prune orphaned ghost parties.
    try:
        from world.death_channel import ensure_death_channel

        ensure_death_channel()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world.party_system import prune_stale_parties

        prune_stale_parties()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure timed global events and Grand Ticket Lottery scheduler script is active.
    try:
        from world.global_events import ensure_global_event_script

        ensure_global_event_script()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure ruler ascendancy political state machine script is active.
    try:
        from world.ruler_ascendancy import ensure_ascendancy_script

        ensure_ascendancy_script()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure Gnosis's Shrine (warp -> se -> e) and all 12 classic Wildchild newbie areas.
    try:
        from world.gnosis import ensure_gnosis_and_newbie_areas

        _once("gnosis_newbie_areas", _GNOSIS_SOURCES, ensure_gnosis_and_newbie_areas)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Trading towns and hidden shops on every island.
    try:
        from world.island_shops import safe_setup as setup_island_shops

        _once("island_shops", ["world/island_shops.py"], setup_island_shops)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    global _cold_start_pending
    if _cold_start_pending:
        _cold_start_pending = False
        try:
            from world.build_onboarding import build_onboarding

            _once("onboarding", ["world/build_onboarding.py", "world/illium.py", "../data/illium_city.json"], build_onboarding)
        except Exception:
            from evennia.utils import logger

            logger.log_trace()


    from world import newbie_rotation
    try:
        # Evennia calls at_server_start on cold starts, resets and reloads.
        newbie_rotation.rotate(reason="server start")
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    finally:
        newbie_rotation.startup_in_progress = False

    # Scent trails and tracking hunter packs (world.tracking).
    try:
        from world import tracking

        tracking.install()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()

    # Island ferry service (world.ferry_service): scheduled ferries,
    # destination docks on the main island, and safe landing after reloads.
    try:
        from world import ferry_service

        ferry_service.startup()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Barbarian longship raids (world.barbarian_raids): ticker and kill hooks.
    try:
        from world import barbarian_raids

        barbarian_raids.startup()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # One-time migration of monsters and species home regions.
    try:
        from world.island_species_runtime import safe_migrate as migrate_island_species

        migrate_island_species()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Annual Christmas and birthday presents.
    try:
        from world import gifts

        gifts.startup()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Lore plaques and books in libraries and temples (world.lore).
    try:
        from world import lore

        _once("lore", ["world/lore.py"], lore.safe_setup)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world import player_homage
        _step("player_homage", player_homage.setup)
    except Exception:
        from evennia.utils import logger
        logger.log_trace()
    _log_startup_times()


def at_server_stop():
    """
    This is called just before the server is shut down, regardless
    of it is for a reload, reset or shutdown.
    """
    try:
        from world.llm_ruler import stop_ruler

        stop_ruler()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()


def _broadcast_system(text):
    try:
        from evennia.server.sessionhandler import SESSION_HANDLER

        for session in SESSION_HANDLER.get_sessions():
            try:
                session.msg(text=text)
            except Exception:
                pass
    except Exception:
        from evennia.utils import logger

        logger.log_trace()


import random

from server.conf.realm_back_lines import REALM_BACK_LINES  # noqa: E402

REALM_FREEZE_LINES = (
    "The world freezes for a moment. Hold on...",
    "The world freezes. Cue elevator music.",
    "Hold on. The elevator music is loading.",
    "The world freezes for a moment. Do not panic.",
    "Time stops. Hold that swing.",
    "The world holds its breath. Back shortly.",
    "Everything freezes. Even the monsters are confused.",
    "A brief pause while the gods fix something.",
    "The realm blinks. Hold on...",
    "The world freezes. Stay where you are.",
    "Hold on. The gods are rearranging the furniture.",
    "The sky stops moving. Back in a moment.",
    "The world freezes. Your enemy waits politely.",
    "A pause in the weave. Hold tight.",
    "The world stalls. Do not wander off.",
    "Everything stops. Even Gnosis shuts up.",
    "The world freezes for a moment. Breathe.",
    "Hold on. Someone tripped over the realm.",
    "The world freezes. This is fine.",
    "A short freeze. The gods swear it is routine.",
    "Time hiccups. Hold on...",
    "The world freezes. Back before your ale warms.",
    "HODL on. Some shit just happened.",
    "HODL on. The realm has a calf cramp.",
    "Time freezes. HODL on.",
    "Calf cramp!! HODL on.",
    "Ouch! Calf cramp. Nobody move.",
    "HODL on, fam. Realm pulled sumtn.",
    "Yo, HODL on. Realm tweakin rn.",
    "Ouch! Realm stubbed its toe. HODL.",
    "Realm got a cramp. Stretch it out.",
    "HODL on. Sumtn went crunch.",
    "Realm frozen. HODL on.",
    "Ouch!! Calf cramp. Gimme a sec.",
    "Time freezes. The realm sprained an ankle.",
    "Ouch! Realm stepped on a Lego. HODL on.",
    "AAAH. Lego. Barefoot. HODL on.",
    "Realm stepped on a Lego. Give it a sec.",
    "Time freezes. Realm pulled a hamstring.",
    "Realm twisted its knee. Ice incoming.",
    "Time stops. Realm stepped on a Lego.",
)


def at_server_reload_start():
    """
    This is called only when server starts back up after a reload.
    """
    # Gear wear and smith repair hooks (world.gear_wear).
    try:
        from world.gear_wear import install_hooks as install_gear_wear

        install_gear_wear()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world.gnosis import ensure_gnosis_and_newbie_areas

        _once("gnosis_newbie_areas", _GNOSIS_SOURCES, ensure_gnosis_and_newbie_areas)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Newbie onboarding: shops on Longship Row, fountain, Travelers master, healer, lodestone.
    try:
        from world.build_onboarding import build_onboarding

        _once("onboarding", ["world/build_onboarding.py", "world/illium.py", "../data/illium_city.json"], build_onboarding)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure native Evennia DefaultChannels and the 2-minute Gnosis Newbie tip broadcaster.
    try:
        from world.channels import ensure_default_channels, ensure_gnosis_tip_script

        ensure_default_channels()
        ensure_gnosis_tip_script()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure The Long Fields Farmland (level 10 to 20, southeast of Valenholm) is wired.
    try:
        from world.farmland import ensure_farmland

        _once("farmland", ["world/farmland.py", "world/farmland_quests.py"], ensure_farmland)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    try:
        from world.llm_ruler import ensure_ruler_ticker

        ensure_ruler_ticker()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # The comeback line now rides on Evennia's SERVER_RESTART_MSG (settings.py).
    _log_startup_times()


def at_server_reload_stop():
    """
    This is called only time the server stops before a reload.
    """
    from server.conf.realm_back_lines import pick_freeze

    _broadcast_system(pick_freeze())


_cold_start_pending = False


def at_server_cold_start():
    """
    This is called only when the server starts "cold", i.e. after a
    shutdown or a reset.
    """
    global _cold_start_pending
    _cold_start_pending = True


def at_server_cold_stop():
    """
    This is called only when the server goes down due to a shutdown or
    reset.
    """
    pass
