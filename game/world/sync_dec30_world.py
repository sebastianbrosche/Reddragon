"""
HOLM Idempotent Master Live World Sync (30 Dec 2026).

Safely populates the live Evennia DB with:
1. 7-Island Archipelago (Gnosis, Aethelgard, Ironcoast Isle, Ashenreach
   Archipelago, Stormveil Atoll, Obsidian Expanse, Shattered Wyrmspire) plus
   Misty Islands waystone dock, ferry connections, and all 64 noob/early-mid
   10k-100k XP equipment mobs (world/noob_eq_mobs_and_islands.py).
2. Elf Forest of Misty Islands (world/area_elf_forest.py): 68 rooms, exits
   connected to Misty Islands, 14 gold-dropping mob species, and 2 merchants.
3. 7 Mid-High & L500+ Apex Endgame Zones (Shattered Astral Wastes, Blackspire
   Abyss, Crown of the Storm Titans, Obsidian Rift, Void-Torn Citadel,
   Throne of Fallen Stars, and Primordial Maw L380-L520).
4. All 224 Monster Expansion mobs (world/monster_expansion.py) across all 14
   zones with proper mob_type and room_lock (engaged/sealed) tags.
5. All 5 hidden Boss Lairs including Tiamat (world/boss_lairs.py) and
   room_lock backfill on all pre-existing live equipment bosses.
6. Strict verification that ZERO equipment bosses exist in Gnosis.

Idempotent: safe to re-run without duplicating rooms, exits, or mobs.
Zero em dashes or en dashes.
"""

from __future__ import annotations

import os
import sys
from typing import Any

if __name__ == "__main__":
    if "/workspace/reddragon/game" not in sys.path:
        sys.path.insert(0, "/workspace/reddragon/game")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.conf.settings")
    import django
    django.setup()
    import evennia
    evennia._init()
    from django.conf import settings
    from django.db import connection
    settings.DATABASES["default"].setdefault("OPTIONS", {})["timeout"] = 60
    connection.close()
    with connection.cursor() as cur:
        cur.execute("PRAGMA busy_timeout = 60000;")

from django.db import transaction
from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

ISLAND_ROOM_CAT = "island_dock_room"
ISLAND_ZONE_CAT = "island_zone"
ISLAND_EXIT_CAT = "island_dock_exit"
NOOB_MOB_CAT = "noob_eq_mob"
EXPANDED_MOB_CAT = "expanded_mob"

FERRY_SHORT_NAMES = {
    "gnosis": "gnosis",
    "aethelgard": "valenholm",
    "ironcoast_isle": "ironcoast",
    "ashenreach_archipelago": "ashenreach",
    "stormveil_atoll": "stormveil",
    "obsidian_expanse": "obsidian",
    "shattered_wyrmspire": "wyrmspire",
    "misty_islands": "misty",
}


def _is_gnosis_room(room) -> bool:
    if room is None:
        return False
    area_s = " ".join(
        str(getattr(room.db, k, "") or "")
        for k in ("area_id", "zone", "zone_id", "island_id", "region")
    ).lower()
    rkey = (getattr(room, "key", "") or "").lower()
    return "gnosis" in area_s or "gnosis" in rkey


def _upsert_exit(src, dst, key: str, tag_key: str, aliases: list[str] | None = None) -> bool:
    if src is None or dst is None or src.id == dst.id:
        return False
    hits = search_object_by_tag(tag_key, category=ISLAND_EXIT_CAT)
    if hits:
        ex = hits[0]
        if ex.location != src:
            ex.location = src
        if ex.destination != dst:
            ex.destination = dst
        return False
    for ex in getattr(src, "exits", []) or []:
        if (ex.key or "").lower() == key.lower():
            if ex.destination != dst:
                ex.destination = dst
            ex.tags.add(tag_key, category=ISLAND_EXIT_CAT)
            return False
    ex = create_object(
        "typeclasses.exits.Exit",
        key=key,
        aliases=aliases or [],
        location=src,
        destination=dst,
    )
    ex.tags.add(tag_key, category=ISLAND_EXIT_CAT)
    return True


def _get_or_create_island_room(
    rid: str,
    title: str,
    island_key: str,
    desc: str,
    steps_from_dock: int = 0,
    boss_room: bool = False,
    existing_room=None,
) -> tuple[Any, bool]:
    hits = search_object_by_tag(rid, category=ISLAND_ROOM_CAT)
    if hits:
        room = hits[0]
        created = False
    elif existing_room is not None:
        room = existing_room
        room.tags.add(rid, category=ISLAND_ROOM_CAT)
        room.tags.add(island_key, category=ISLAND_ZONE_CAT)
        created = False
    else:
        room = create_object("typeclasses.rooms.Room", key=title)
        room.tags.add(rid, category=ISLAND_ROOM_CAT)
        room.tags.add(island_key, category=ISLAND_ZONE_CAT)
        room.db.desc = desc
        created = True
    room.db.island_id = island_key
    room.db.room_id = rid
    if not getattr(room.db, "area_id", None):
        room.db.area_id = island_key
    room.db.steps_from_dock = int(steps_from_dock)
    room.db.boss_room = bool(boss_room)
    return room, created


def sync_islands_and_noob_mobs() -> dict[str, Any]:
    """Build 7-island docks, Misty Islands waystone, ferry exits, and 64 noob eq mobs."""
    from world import noob_eq_mobs_and_islands as N

    rooms_created = 0
    exits_created = 0
    room_map: dict[str, Any] = {}
    island_rooms: dict[str, list[Any]] = {}

    # Anchor Aethelgard dock to existing Valenholm Harbor Quays if present
    valenholm_dock = ObjectDB.objects.filter(
        db_typeclass_path__icontains="Room",
        db_key__iexact="Valenholm Harbor Quays",
    ).first()

    if True:
        for island_key, ispec in N.ISLAND_GEOGRAPHY.items():
            layout = ispec.get("dock_layout") or {}
            rooms_spec = layout.get("rooms") or {}
            island_rooms[island_key] = []
            for rid, rspec in rooms_spec.items():
                existing = valenholm_dock if rid == "valenholm_harbor_quays" else None
                desc = (
                    f"{rspec['name']} on {ispec['name']}. {ispec['summary']}"
                )
                room, created = _get_or_create_island_room(
                    rid=rid,
                    title=rspec["name"],
                    island_key=island_key,
                    desc=desc,
                    steps_from_dock=rspec.get("steps_from_dock", 0),
                    boss_room=rspec.get("boss_room", False),
                    existing_room=existing,
                )
                if created:
                    rooms_created += 1
                room_map[rid] = room
                island_rooms[island_key].append(room)

        # Intra-island exits
        for island_key, ispec in N.ISLAND_GEOGRAPHY.items():
            rooms_spec = (ispec.get("dock_layout") or {}).get("rooms") or {}
            for rid, rspec in rooms_spec.items():
                src = room_map.get(rid)
                for direction, target_rid in (rspec.get("exits") or {}).items():
                    dst = room_map.get(target_rid)
                    if src and dst:
                        if _upsert_exit(src, dst, direction, f"isl_{rid}_{direction}_{target_rid}"):
                            exits_created += 1

        # Inter-island ferry exits
        for island_key, ispec in N.ISLAND_GEOGRAPHY.items():
            src_dock = room_map.get(ispec["dock_room"])
            for dest_island in ispec.get("ferry_links") or []:
                dspec = N.ISLAND_GEOGRAPHY.get(dest_island)
                if not dspec:
                    continue
                dst_dock = room_map.get(dspec["dock_room"])
                short = FERRY_SHORT_NAMES.get(dest_island, dest_island)
                if _upsert_exit(
                    src_dock,
                    dst_dock,
                    f"ferry {short}",
                    f"ferry_{island_key}_to_{dest_island}",
                    aliases=[f"board {short}", short],
                ):
                    exits_created += 1

        # Misty Islands waystone dock (anchor for Elf Forest EXTERNAL_ENTRY_ROOM_ID = 'mis_overworld')
        misty_room, created = _get_or_create_island_room(
            rid="mis_overworld",
            title="Mists Waystone Clearing",
            island_key="misty_islands",
            desc=(
                "Silver mist curls across a mossy stone clearing beside the Misty Islands "
                "landing. A weathered waystone marks the ferry berth to Valenholm and the "
                "eastern birch trail leading into the Elf Forest."
            ),
            steps_from_dock=0,
            boss_room=False,
        )
        misty_room.db.room_id = "mis_overworld"
        if created:
            rooms_created += 1
        room_map["mis_overworld"] = misty_room

        val_dock = room_map.get("valenholm_harbor_quays")
        if val_dock:
            if _upsert_exit(
                val_dock,
                misty_room,
                "ferry misty",
                "ferry_aethelgard_to_misty",
                aliases=["board misty", "misty"],
            ):
                exits_created += 1
            if _upsert_exit(
                misty_room,
                val_dock,
                "ferry valenholm",
                "ferry_misty_to_aethelgard",
                aliases=["board valenholm", "valenholm"],
            ):
                exits_created += 1

    # Gather non-dock placement pools for 64 noob eq mobs (STRICTLY outside Gnosis)
    aethelgard_pool = [
        r for rid, r in room_map.items()
        if getattr(r.db, "island_id", None) == "aethelgard"
        and rid != "valenholm_harbor_quays"
        and not _is_gnosis_room(r)
    ]
    # Add Gossamer Swamp & Illium outskirts rooms so 54 mobs are well spread (1-2 per room)
    extra_aeth_ids = list(
        ObjectDB.objects.filter(
            db_typeclass_path__icontains="Room",
            db_attributes__db_key="area_id",
            db_attributes__db_value__in=["gossamer_swamp", "illium_outskirts", "ravenmoor", "verdant_holm"],
        ).values_list("id", flat=True)[:60]
    )
    if extra_aeth_ids:
        for r in ObjectDB.objects.filter(id__in=extra_aeth_ids):
            if not _is_gnosis_room(r) and r.id not in {x.id for x in aethelgard_pool}:
                aethelgard_pool.append(r)

    ironcoast_pool = [
        r for rid, r in room_map.items()
        if getattr(r.db, "island_id", None) == "ironcoast_isle"
        and rid != "ironcoast_landing_pier"
        and not _is_gnosis_room(r)
    ]

    mobs_created = 0
    mobs_updated = 0
    aeth_idx = 0
    iron_idx = 0

    if True:
        for mob_key, spec in sorted(N.NOOB_EQ_MOBS.items()):
            isl = spec["island"]
            if isl == "gnosis":
                raise RuntimeError(f"Refusing to place noob eq mob {mob_key} in Gnosis!")
            if isl == "ironcoast_isle" and ironcoast_pool:
                target_room = ironcoast_pool[iron_idx % len(ironcoast_pool)]
                iron_idx += 1
            else:
                target_room = aethelgard_pool[aeth_idx % len(aethelgard_pool)]
                aeth_idx += 1

            if _is_gnosis_room(target_room):
                raise RuntimeError(f"Target room {target_room} for {mob_key} is in Gnosis!")

            existing = search_object_by_tag(mob_key, category=NOOB_MOB_CAT)
            if existing:
                mob = existing[0]
                if mob.location is None or _is_gnosis_room(mob.location):
                    mob.location = target_room
                mobs_updated += 1
            else:
                mob = create_object(
                    "typeclasses.monsters.Monster",
                    key=spec["name"],
                    location=target_room,
                )
                mob.tags.add(mob_key, category=NOOB_MOB_CAT)
                mobs_created += 1

            mob.key = spec["name"]
            mob.db.is_monster = True
            mob.db.noob_eq_mob = True
            mob.db.noob_mob_key = mob_key
            mob.db.is_equipment_mob = True
            mob.db.title = spec.get("title", "")
            mob.db.level = int(spec["level"])
            mob.db.xp_reward = int(spec["xp"])
            mob.db.hp = int(spec["hp"])
            mob.db.max_hp = int(spec["hp"])
            mob.db.damage_min = int(spec["damage_min"])
            mob.db.damage_max = int(spec["damage_max"])
            mob.db.dmg_min = int(spec["damage_min"])
            mob.db.dmg_max = int(spec["damage_max"])
            mob.db.armor = int(spec["armor"])
            mob.db.fixed_custom_stats = True
            mob.db.island_id = spec["island"]
            mob.db.zone_id = spec["zone"]
            mob.db.room_lock = spec.get("room_lock", "none")
            mob.db.signature_drops = list(spec.get("signature_drops") or [])
            mob.db.dharan_drops = list(spec.get("dharan_drops") or [])
            mob.db.dharan_tier_pool = list(spec.get("dharan_tier_pool") or [])
            mob.db.desc = spec.get("desc") or f"{spec['name']}, {spec.get('title', 'an equipment-bearing foe')}."

    return {
        "rooms_created": rooms_created,
        "exits_created": exits_created,
        "noob_mobs_created": mobs_created,
        "noob_mobs_updated": mobs_updated,
        "room_map": room_map,
    }


def sync_elf_forest() -> dict[str, Any]:
    """Sync Elf Forest of Misty Islands (68 rooms, 14 mob species, 2 merchants)."""
    from world import area_elf_forest
    return area_elf_forest.sync_world(batch_size=40, spawn_mobs=True, spawn_npcs=True)


def sync_endgame_and_l500_areas(room_map: dict[str, Any]) -> dict[str, Any]:
    """Sync all 7 mid-high and L500+ apex endgame areas and link them to outer islands."""
    results: dict[str, Any] = {}

    stormveil_dock = room_map.get("stormveil_reef_mooring")
    ashenreach_dock = room_map.get("ashenreach_basalt_quay")
    obsidian_dock = room_map.get("obsidian_glass_wharf")
    wyrmspire_dock = room_map.get("wyrmspire_chain_anchorage")

    from world import (
        area_shattered_astral_wastes,
        area_blackspire_abyss,
        area_storm_titan_crown,
        area_obsidian_rift,
        area_void_citadel,
        area_fallen_stars,
        area_primordial_maw,
    )

    results["shattered_astral_wastes"] = area_shattered_astral_wastes.ensure_shattered_astral_wastes_area(
        anchor_room=stormveil_dock, spawn_mobs=True, spawn_npcs=True
    )
    results["blackspire_abyss"] = area_blackspire_abyss.ensure_blackspire_abyss_area(
        anchor_room=ashenreach_dock, spawn_mobs=True, spawn_npcs=True
    )
    results["storm_titan_crown"] = area_storm_titan_crown.ensure_storm_titan_crown_area(
        anchor_room=stormveil_dock, spawn_mobs=True, spawn_npcs=True
    )
    results["obsidian_rift"] = area_obsidian_rift.ensure_obsidian_rift_area(spawn_mobs=True)
    results["void_citadel"] = area_void_citadel.ensure_void_citadel_area(spawn_mobs=True)
    results["fallen_stars"] = area_fallen_stars.ensure_fallen_stars_area(spawn_mobs=True)
    results["primordial_maw"] = area_primordial_maw.ensure_primordial_maw_area(spawn_mobs=True)

    # Link the 4 L80-L520 endgame zones to outer-island docks cleanly
    portal_links = [
        (obsidian_dock, area_obsidian_rift.ENTRY_ROOM_ID, "obsidian_rift_room", "obsidian rift", "wharf", "link_obsidian_rift"),
        (obsidian_dock, area_void_citadel.ENTRY_ROOM_ID, "void_citadel_room", "void citadel", "wharf", "link_void_citadel"),
        (wyrmspire_dock, area_fallen_stars.ENTRY_ROOM_ID, "fallen_stars_room", "fallen stars", "anchorage", "link_fallen_stars"),
        (wyrmspire_dock, area_primordial_maw.ENTRY_ROOM_ID, "primordial_maw_room", "primordial maw", "anchorage", "link_primordial_maw"),
    ]
    for dock, entry_rid, room_cat, dir_in, dir_out, tag_prefix in portal_links:
        if dock is None:
            continue
        hits = search_object_by_tag(entry_rid, category=room_cat)
        if not hits:
            # Fallback by area_id
            hits = list(
                ObjectDB.objects.filter(
                    db_typeclass_path__icontains="Room",
                    db_attributes__db_key="area_id",
                    db_attributes__db_value=room_cat.replace("_room", ""),
                )[:1]
            )
        if hits:
            entry_room = hits[0]
            _upsert_exit(dock, entry_room, dir_in, f"{tag_prefix}_in", aliases=[dir_in.split()[0]])
            _upsert_exit(entry_room, dock, dir_out, f"{tag_prefix}_out", aliases=["out", "dock"])

    # Tag primordial_maw rooms explicitly with l500_zone = True for fast queries
    for r in ObjectDB.objects.filter(
        db_typeclass_path__icontains="Room",
        db_attributes__db_key="area_id",
        db_attributes__db_value="primordial_maw",
    ):
        r.db.l500_zone = True

    return results


def sync_monster_expansion(room_map: dict[str, Any]) -> dict[str, Any]:
    """Idempotently spawn all 224 Monster Expansion mobs across their 14 zones."""
    from world import monster_expansion as E

    # Map each expansion zone_id to live rooms (strictly outside Gnosis)
    zone_area_aliases = {
        "valenholm_wilds": ["illium_outskirts", "ravenmoor", "verdant_holm", "aethelgard"],
        "gossamer_swamp": ["gossamer_swamp"],
        "ashfall_citadel": ["ashfall_citadel"],
        "drowned_reliquary": ["drowned_reliquary"],
        "frostspire_crags": ["frostspire_crags"],
        "shattered_astral_wastes": ["shattered_astral_wastes"],
        "blackspire_abyss": ["blackspire_abyss"],
        "storm_titan_crown": ["storm_titan_crown"],
        "hell_depths": ["hell"],
        "sunken_sanctum": ["drowned_reliquary", "stormveil_atoll"],
        "obsidian_rift": ["obsidian_rift"],
        "void_citadel": ["void_citadel"],
        "fallen_stars": ["fallen_stars"],
        "primordial_maw": ["primordial_maw"],
    }

    zone_rooms: dict[str, list[Any]] = {}
    for zid, area_names in zone_area_aliases.items():
        rids = list(
            ObjectDB.objects.filter(
                db_typeclass_path__icontains="Room",
                db_attributes__db_key="area_id",
                db_attributes__db_value__in=area_names,
            ).values_list("id", flat=True)[:80]
        )
        rooms = [
            r for r in ObjectDB.objects.filter(id__in=rids)
            if not _is_gnosis_room(r) and not getattr(r.db, "is_safe_room", False)
        ]
        if not rooms:
            # Fallback to outer island non-dock rooms
            rooms = [
                r for rid, r in room_map.items()
                if not _is_gnosis_room(r) and getattr(r.db, "steps_from_dock", 0) >= 1
            ]
        zone_rooms[zid] = rooms

    created = 0
    updated = 0
    zone_cursor: dict[str, int] = {}

    if True:
        for mob_key, spec in sorted(E.EXPANDED_MONSTERS.items()):
            zid = spec["zone_id"]
            pool = zone_rooms.get(zid) or []
            if not pool:
                raise RuntimeError(f"No live rooms found for expansion zone {zid!r}")
            idx = zone_cursor.get(zid, 0)
            target_room = pool[idx % len(pool)]
            zone_cursor[zid] = idx + 1

            if _is_gnosis_room(target_room):
                raise RuntimeError(f"Refusing to place expansion mob {mob_key} in Gnosis!")

            existing = search_object_by_tag(mob_key, category=EXPANDED_MOB_CAT)
            if existing:
                mob = existing[0]
                if mob.location is None or _is_gnosis_room(mob.location):
                    mob.location = target_room
                updated += 1
            else:
                mob = E.spawn_expanded_mob(mob_key, location=target_room)
                mob.tags.add(mob_key, category=EXPANDED_MOB_CAT)
                created += 1

            mob.db.is_monster = True
            mob.db.expansion_mob = True
            mob.db.expanded_mob_key = mob_key
            mob.db.mob_type = spec["mob_type"]
            mob.db.room_lock = spec["room_lock"]
            mob.db.dmg_min = int(spec["damage_min"])
            mob.db.dmg_max = int(spec["damage_max"])

    return {"expanded_mobs_created": created, "expanded_mobs_updated": updated}


def sync_boss_lairs_and_room_locks(room_map: dict[str, Any]) -> dict[str, Any]:
    """Build all 5 hidden boss lairs (including Tiamat) and backfill room_lock on all live bosses."""
    from world import boss_lairs as B

    # Pre-anchor the 5 hidden lair anchors to real non-Gnosis island/zone rooms
    gossamer_rooms = list(
        ObjectDB.objects.filter(
            db_typeclass_path__icontains="Room",
            db_attributes__db_key="area_id",
            db_attributes__db_value="gossamer_swamp",
        )[:5]
    )
    anchor_links = [
        ("gs_drowned_shrine_steps", "gossamer_swamp_room", gossamer_rooms[0] if len(gossamer_rooms) > 0 else room_map.get("gossamer_causeway"), "shrine", "back"),
        ("gs_reedwatch_crypt", "gossamer_swamp_room", gossamer_rooms[1] if len(gossamer_rooms) > 1 else room_map.get("gossamer_causeway"), "crypt", "back"),
        ("cinder_ridge_fissure", "world_anchor", room_map.get("ashenreach_caldera_rim") or room_map.get("ashenreach_basalt_quay"), "fissure", "caldera"),
        ("star_scarred_monolith", "world_anchor", room_map.get("stormveil_reef_mooring"), "monolith", "mooring"),
        ("wyrm_tooth_precipice", "world_anchor", room_map.get("wyrmspire_chain_anchorage"), "precipice", "anchorage"),
    ]

    lair_results = B.build_all_lairs()
    B.ensure_respawn_script()

    anchors_linked = 0
    for tag_key, tag_cat, parent_room, dir_in, dir_out in anchor_links:
        if parent_room is None or _is_gnosis_room(parent_room):
            continue
        hits = search_object_by_tag(tag_key, category=tag_cat)
        if hits:
            anchor = hits[0]
            if anchor.id != parent_room.id:
                _upsert_exit(parent_room, anchor, dir_in, f"lair_anchor_{tag_key}_in")
                _upsert_exit(anchor, parent_room, dir_out, f"lair_anchor_{tag_key}_out")
                anchors_linked += 1

    # Backfill room_lock on ALL live equipment bosses (including the 4 pre-existing live bosses!)
    backfilled = []
    boss_ids = set(
        ObjectDB.objects.filter(
            db_location__isnull=False,
            db_attributes__db_key="is_boss",
        ).values_list("id", flat=True)
    )
    for b in ObjectDB.objects.filter(id__in=boss_ids, db_location__isnull=False).select_related("db_location"):
        if not getattr(b.db, "is_boss", False):
            continue
        if _is_gnosis_room(b.location):
            continue
        cur_lock = getattr(b.db, "room_lock", None)
        if cur_lock not in ("engaged", "sealed"):
            xp = int(getattr(b.db, "xp_reward", 0) or 0)
            new_lock = "sealed" if xp >= 150_000 else "engaged"
            b.db.room_lock = new_lock
            backfilled.append((b.id, b.key, new_lock, xp))

    return {
        "lairs_built": len(lair_results),
        "anchors_linked": anchors_linked,
        "room_lock_backfilled": backfilled,
    }


def verify_zero_gnosis_eq_bosses() -> dict[str, Any]:
    """Strict audit: assert 0 equipment bosses / room_lock mobs exist in Gnosis."""
    offenders = []
    mob_ids = list(
        ObjectDB.objects.filter(
            db_location__isnull=False,
            db_attributes__db_key="is_monster",
        ).values_list("id", flat=True)
    )
    for m in ObjectDB.objects.filter(id__in=mob_ids, db_location__isnull=False).select_related("db_location"):
        if not getattr(m.db, "is_monster", False):
            continue
        if _is_gnosis_room(m.location):
            if (
                getattr(m.db, "is_boss", False)
                or getattr(m.db, "room_lock", None) in ("engaged", "sealed")
                or getattr(m.db, "is_equipment_mob", False)
                or getattr(m.db, "noob_eq_mob", False)
                or int(getattr(m.db, "xp_reward", 0) or 0) >= 50_000
            ):
                offenders.append((m.id, m.key, m.location.key))
    if offenders:
        raise RuntimeError(f"STRICT CHECK FAILED: Found {len(offenders)} eq bosses in Gnosis: {offenders[:5]}")
    return {"gnosis_eq_bosses": 0, "clean": True}


def _run_with_lock_retry(fn, *args, retries: int = 4, **kwargs):
    import time
    from django.db.utils import OperationalError
    from django.db import connection
    for attempt in range(1, retries + 1):
        try:
            with connection.cursor() as cur:
                cur.execute("PRAGMA busy_timeout = 60000;")
            return fn(*args, **kwargs)
        except OperationalError as exc:
            if "locked" not in str(exc).lower() or attempt == retries:
                raise
            time.sleep(2.0 * attempt)


def sync_all() -> dict[str, Any]:
    """Run the full idempotent Dec 30 HOLM live world sync."""
    from django.conf import settings
    from django.db import connection
    settings.DATABASES["default"].setdefault("OPTIONS", {})["timeout"] = 60
    connection.close()
    out: dict[str, Any] = {}
    isl_res = _run_with_lock_retry(sync_islands_and_noob_mobs)
    room_map = isl_res.pop("room_map")
    out["islands_and_noob_mobs"] = isl_res
    out["elf_forest"] = _run_with_lock_retry(sync_elf_forest)
    out["endgame_and_l500_areas"] = _run_with_lock_retry(sync_endgame_and_l500_areas, room_map)
    out["monster_expansion"] = _run_with_lock_retry(sync_monster_expansion, room_map)
    out["boss_lairs"] = _run_with_lock_retry(sync_boss_lairs_and_room_locks, room_map)
    out["gnosis_check"] = _run_with_lock_retry(verify_zero_gnosis_eq_bosses)
    return out


if __name__ == "__main__":
    import json
    summary = sync_all()
    print(json.dumps(summary, indent=2, default=str))
