"""
HOLM area content modules.

Each module in this package is a self-contained content pack (rooms, exits,
monsters, loot, quests and hooks) that describes one playable area. Modules
hold plain Python data plus small helper functions and never touch the
Evennia database on import, so they can be validated offline. Wiring an area
into the live world is a separate, deliberate step done by the integrator.

The shared schema, discovery and validation live in loader.py:

    from world.areas.loader import load_pack, load_all, validate_pack

    pack = load_pack("coastlines")      # normalized and validated
    packs = load_all()                  # every pack in this folder

manifest.json in this folder lists every classic Islands of Myth zone found
in the offline archives, with a recommended HOLM island name, level band and
monster theme, so each island can be built as its own pack.
"""
