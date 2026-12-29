"""Hyboria and Darkcaverns sub-area packs (Wildchild ? sub-areas).

Each module holds one AREA_PACK dict that matches game/world/areas/loader.py.
PACK_MODULES lists the pack modules in this folder.
"""

PACK_MODULES = [
    "aquilonia", "tarantia_city", "arenjun_mines", "convent", "fire_world",
    "ice_world", "kozaki_desert", "lizardman_temple", "lorien_forest",
    "mordulaks_realm", "mountain_temple", "mountain_trolls",
    "prehistoric_hunters", "strawberry_fields", "triangle", "valley_fortress",
    "veldt_lost_vale",
    "main_path", "draconne_village", "dragon_caves", "dragon_lord",
    "el_tajin_pyramid", "kobold_cave", "netherworld", "orc_fort", "pales",
    "rifts", "swamp",
]


def load_all_packs():
    """Import every pack module and return {pack_id: AREA_PACK}."""
    import importlib
    out = {}
    for name in PACK_MODULES:
        mod = importlib.import_module(__name__ + "." + name)
        out[mod.AREA_PACK["pack_id"]] = mod.AREA_PACK
    return out
