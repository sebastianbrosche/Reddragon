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


def at_server_init():
    """
    This is called first as the server is starting up, regardless of how.
    """
    pass


def at_server_start():
    """
    This is called every time the server starts up, regardless of
    how it was shut down.
    """
    # Keep the daily world reboot scheduler (04:00 Lisbon time) running.
    try:
        from world.reboot import ensure_reboot_script

        ensure_reboot_script()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Place the Illium shop and craft folk and give players the systems commands.
    try:
        from world.evennia_systems import setup_systems

        setup_systems()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Make sure the Illium town monsters are spawned and their timers restored.
    try:
        from world.monsters import ensure_slots

        ensure_slots()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure starter newbie weapons, Achman, and the Hall of Guild Masters are ready.
    try:
        from world.playground import ensure_playground

        ensure_playground()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Seed the Illium city food chain (stray cats, street dogs, butcher scraps).
    try:
        from world.ecosystem import ensure_ecosystem

        ensure_ecosystem()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure Wave 1 areas (Coastlines and Cockroach Lair) are spawned and linked.
    try:
        from world.areas.loader import spawn_wave1_areas

        spawn_wave1_areas()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure the Wave 2 island packs and Hell are spawned and linked.
    try:
        from world.areas.loader import spawn_wave3_areas

        spawn_wave3_areas()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure the Sovereign Antechamber, Throne Room, and sitting Monarch are ready.
    try:
        from world.throne import ensure_throne_room

        ensure_throne_room()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    # Ensure Wave F systems: Sovereign Whim, Contraption Workshop, Shifting Secret Entrances, KoL Puzzles.
    try:
        from world import kings_grace, hexing, secret_entrances, puzzles_kol

        kings_grace.ensure_active_whim()
        hexing.ensure_workshop_room()
        secret_entrances.ensure_secret_entrances()
        puzzles_kol.ensure_kol_puzzles()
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
    # Ensure Gnosis's Shrine (warp -> se -> e) and all 12 classic Wildchild newbie areas.
    try:
        from world.gnosis import ensure_gnosis_and_newbie_areas

        ensure_gnosis_and_newbie_areas()
    except Exception:
        from evennia.utils import logger

        logger.log_trace()


def at_server_stop():
    """
    This is called just before the server is shut down, regardless
    of it is for a reload, reset or shutdown.
    """
    pass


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


def at_server_reload_start():
    """
    This is called only when server starts back up after a reload.
    """
    try:
        from world.gnosis import ensure_gnosis_and_newbie_areas

        ensure_gnosis_and_newbie_areas()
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
    _broadcast_system("|G[System] The realm stirs back to life.|n")


def at_server_reload_stop():
    """
    This is called only time the server stops before a reload.
    """
    _broadcast_system("|Y[System] The world freezes for a moment. Hold on...|n")


def at_server_cold_start():
    """
    This is called only when the server starts "cold", i.e. after a
    shutdown or a reset.
    """
    pass


def at_server_cold_stop():
    """
    This is called only when the server goes down due to a shutdown or
    reset.
    """
    pass
