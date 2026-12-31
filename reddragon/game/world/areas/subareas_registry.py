"""
Lazy registry of HOLM area packs for Wave 2, Hell and the Wildchild sub-areas.

Indexed here:
  * the 5 Wave 2 island packs: illium_outskirts, ravenmoor, verdant_holm,
    frostmere, sunward_twinned
  * hell (the death realm)
  * the 220 sub-area packs under world/areas/subareas/:
      137 packs stored one per module (blackavar, emerald, everrest,
      hyboria_caverns, southcape_twin), plus 83 Outer Realms sub-areas
      (gossamer, mists, oddworld, sombre, underwater) stored inside 5 domain modules.

Nothing is imported at module import time. The index is built from folder
listings only, and each pack module is imported the first time it is asked
for, then cached. That keeps "evennia reload" instant.

Keys:
  "ravenmoor"                  a Wave 2 island pack or hell
  "emerald/newbie_forest"      a sub-area pack module
  "gossamer/aviary"            one Outer Realms sub-area
"""

from __future__ import annotations

import importlib
import os
from typing import Any, Dict, List, Optional

AREAS_DIR = os.path.dirname(os.path.abspath(__file__))
SUBAREAS_DIR = os.path.join(AREAS_DIR, "subareas")

WAVE2_ISLAND_PACKS = ("illium_outskirts", "ravenmoor", "verdant_holm", "frostmere", "sunward_twinned")
HELL_PACKS = ("hell",)
OUTER_REALM_DOMAINS = ("gossamer", "mists", "oddworld", "sombre", "underwater")

_INDEX: Optional[Dict[str, Dict[str, Any]]] = None
_MODULE_CACHE: Dict[str, Any] = {}
_PACK_CACHE: Dict[str, Dict[str, Any]] = {}


def _module_names(folder: str) -> List[str]:
    if not os.path.isdir(folder):
        return []
    return sorted(
        fn[:-3] for fn in os.listdir(folder)
        if fn.endswith(".py") and not fn.startswith("_")
    )


def _import(module_path: str):
    mod = _MODULE_CACHE.get(module_path)
    if mod is None:
        mod = importlib.import_module(module_path)
        _MODULE_CACHE[module_path] = mod
    return mod


def _build_index() -> Dict[str, Dict[str, Any]]:
    idx: Dict[str, Dict[str, Any]] = {}
    for name in WAVE2_ISLAND_PACKS + HELL_PACKS:
        if os.path.exists(os.path.join(AREAS_DIR, name + ".py")):
            idx[name] = {"key": name, "kind": "hell" if name in HELL_PACKS else "wave2_island",
                         "module": "world.areas.%s" % name, "slug": None}
    for island in sorted(os.listdir(SUBAREAS_DIR)) if os.path.isdir(SUBAREAS_DIR) else []:
        folder = os.path.join(SUBAREAS_DIR, island)
        if not os.path.isdir(folder) or island.startswith("_"):
            continue
        for name in _module_names(folder):
            module_path = "world.areas.subareas.%s.%s" % (island, name)
            if island == "outer_realms":
                # Domain modules hold many sub-areas. Read the slug list lazily.
                mod = _import(module_path)
                domain = str(getattr(mod, "ISLAND", name))
                for slug in sorted(getattr(mod, "SUBAREAS", {}) or {}):
                    key = "%s/%s" % (domain, slug)
                    idx[key] = {"key": key, "kind": "subarea", "module": module_path,
                                "slug": slug, "island": domain}
            else:
                key = "%s/%s" % (island, name)
                idx[key] = {"key": key, "kind": "subarea", "module": module_path,
                            "slug": None, "island": island}
    return idx


def index() -> Dict[str, Dict[str, Any]]:
    """All registry entries (metadata only, packs not loaded)."""
    global _INDEX
    if _INDEX is None:
        _INDEX = _build_index()
    return _INDEX


def list_keys(kind: Optional[str] = None) -> List[str]:
    return sorted(k for k, v in index().items() if kind is None or v["kind"] == kind)


def counts() -> Dict[str, int]:
    idx = index()
    out = {"wave2_islands": 0, "hell": 0, "subareas": 0}
    for v in idx.values():
        if v["kind"] == "wave2_island":
            out["wave2_islands"] += 1
        elif v["kind"] == "hell":
            out["hell"] += 1
        else:
            out["subareas"] += 1
    out["total"] = len(idx)
    return out


def _pack_from_module(mod) -> Optional[Dict[str, Any]]:
    pack = getattr(mod, "AREA_PACK", None)
    if isinstance(pack, dict):
        return pack
    rooms = getattr(mod, "ROOMS", None)
    if rooms is None:
        return None
    return {
        "pack_id": getattr(mod, "AREA_ID", None),
        "name": getattr(mod, "AREA_NAME", None),
        "island": getattr(mod, "ISLAND", None),
        "zone": getattr(mod, "ZONE", None),
        "level_band": getattr(mod, "LEVEL_BAND", None),
        "rooms": rooms,
        "monsters": getattr(mod, "MONSTERS", []),
        "entrances": getattr(mod, "ENTRANCES", []),
    }


def find_key(area_key: str) -> Optional[str]:
    """Resolve a loose area name to a registry key."""
    if not area_key:
        return None
    idx = index()
    k = str(area_key).strip().lower().replace(" ", "_")
    if k in idx:
        return k
    k2 = k.replace(":", "/")
    if k2 in idx:
        return k2
    tail = k2.split("/")[-1]
    hits = [key for key in idx if key.split("/")[-1] == tail]
    if len(hits) == 1:
        return hits[0]
    for key, v in idx.items():
        if v["kind"] != "subarea" and v["slug"] is None and key == tail:
            return key
    return None


def load_pack(area_key: str) -> Optional[Dict[str, Any]]:
    """Load one pack on demand. Returns the pack dict or None."""
    key = find_key(area_key)
    if key is None:
        return None
    if key in _PACK_CACHE:
        return _PACK_CACHE[key]
    entry = index()[key]
    mod = _import(entry["module"])
    if entry.get("slug"):
        pack = mod.get_subarea_pack(entry["slug"])
    else:
        pack = _pack_from_module(mod)
    if pack is not None:
        from world.island_species import normalize_area_pack
        pack = normalize_area_pack(pack)
        _PACK_CACHE[key] = pack
    return pack


def room_log_slot(area_key: str, room: Dict[str, Any]) -> str:
    slot = room.get("log_slot")
    if slot:
        return str(slot)
    return "%s/%s" % (area_key, room.get("key") or room.get("id"))
