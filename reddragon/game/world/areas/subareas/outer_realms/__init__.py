"""
HOLM Outer Realms Sub-Area Packs (Gossamer, Mists, Oddworld, Sombre, Underwater).

Covers all 83 offline sub-area maps across the five Outer Realms domains
(74 Wildchild/Silvanthalas maps plus 9 DaranMadrox maps including Madesco City),
preserving 1-to-1 ASCII map topology and exposing source_map + log_slot hooks
on every sub-area and room for manual MUD log enrichment.
"""

from __future__ import annotations

from typing import Any, Dict

from . import gossamer, mists, oddworld, sombre, underwater

DOMAIN_MODULES = {
    "gossamer": gossamer,
    "mists": mists,
    "oddworld": oddworld,
    "sombre": sombre,
    "underwater": underwater,
}

ALL_PACKS: Dict[str, Dict[str, Any]] = {
    mod.AREA_ID: mod.AREA_PACK for mod in DOMAIN_MODULES.values()
}

SUBAREA_INDEX: Dict[str, Dict[str, Any]] = {
    f"{domain}/{slug}": info
    for domain, mod in DOMAIN_MODULES.items()
    for slug, info in mod.SUBAREAS.items()
}


def get_subarea_pack(domain: str, slug: str) -> Dict[str, Any]:
    """Return a standalone loader-compatible AREA_PACK dict for one sub-area."""
    if domain not in DOMAIN_MODULES:
        raise KeyError(f"Unknown Outer Realms domain: {domain}")
    return DOMAIN_MODULES[domain].get_subarea_pack(slug)


__all__ = [
    "gossamer",
    "mists",
    "oddworld",
    "sombre",
    "underwater",
    "DOMAIN_MODULES",
    "ALL_PACKS",
    "SUBAREA_INDEX",
    "get_subarea_pack",
]
