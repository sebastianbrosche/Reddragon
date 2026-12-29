"""Southcape and Twin Islands sub-area packs built from the local Wildchild maps."""

PACK_MODULES = ['southcape_ancient_tree',
 'southcape_bee_hive',
 'southcape_catacombs',
 'southcape_docks_heavenly_smiles_hotel',
 'southcape_heracleion',
 'southcape_icy_peaks',
 'southcape_mountain_passage_mines',
 'southcape_mountain_tunnel',
 'southcape_pygmy_tribe',
 'southcape_shifting_sands',
 'southcape_swamp_village',
 'southcape_dangar_forest',
 'southcape_city_of_gerroa',
 'twin_islands_north_dock',
 'twin_islands_south_dock',
 'twin_islands_lighthouse',
 'twin_islands_beach_hut',
 'twin_islands_animal_nursery',
 'twin_islands_city_of_hefnoin',
 'twin_islands_seahorse_city',
 'twin_islands_correctional_facility',
 'twin_islands_demon_cave',
 'twin_islands_desert',
 'twin_islands_chromatic_dragons',
 'twin_islands_safari_camp',
 'twin_islands_slime_cave',
 'twin_islands_tunnels',
 'twin_islands_volcano',
 'twin_islands_xillions_tower']


def load_all():
    """Import every sub-area module and return {pack_id: AREA_PACK}."""
    import importlib
    out = {}
    for name in PACK_MODULES:
        mod = importlib.import_module(__name__ + "." + name)
        out[mod.AREA_PACK["pack_id"]] = mod.AREA_PACK
    return out
