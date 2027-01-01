"""
Shared runtime engine for HOLM mid-to-high level non-grid areas (L15 to L30).

Provides:
- Bidirectional non-grid graph builder and strict verifier (reachability, paired
  exits, zero 2x2 cardinal grid squares, zero em/en dashes, phone-friendly prose).
- Monster spawner with explicit elemental vulnerabilities/resistances and
  fixed_custom_stats protection.
- Classic stolen combat mechanics from World of Warcraft, Diablo 2, Path of
  Exile, Dark Souls, and classic MUDs.
- Non-Gnosis magic loot drops, quest NPCs/progression, achievement registration,
  native Evennia DefaultScript respawner, and short-batch idempotent DB sync.

Zero em dashes or en dashes. Metric units.
"""

from __future__ import annotations

import random
import time
from typing import Any

from django.db import transaction
from evennia.objects.models import ObjectDB
from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_object, create_script
from evennia.utils.search import search_object_by_tag

VALID_ELEMENTS = (
    "fire",
    "cold",
    "lightning",
    "acid",
    "poison",
    "holy",
    "psionic",
    "physical",
)

OPPOSITE_DIR = {
    "north": "south",
    "south": "north",
    "east": "west",
    "west": "east",
    "northeast": "southwest",
    "southwest": "northeast",
    "northwest": "southeast",
    "southeast": "northwest",
    "up": "down",
    "down": "up",
    "in": "out",
    "out": "in",
    "enter": "out",
}

CARDINAL_DIRS = ("north", "south", "east", "west")
ORTHOGONAL_PAIRS = (
    ("north", "east"),
    ("north", "west"),
    ("south", "east"),
    ("south", "west"),
)

DEFAULT_RESPAWN_SECONDS = 240
MINIBOSS_RESPAWN_SECONDS = 300
BOSS_RESPAWN_SECONDS = 720


def make_room(
    rid: str,
    title: str,
    region: str,
    desc: str,
    examine: str = "",
    mobs: list[str] | None = None,
    safe_camp: bool = False,
    landmark: str = "",
    hazard: str = "",
    elevation: int = 0,
) -> dict[str, Any]:
    return {
        "id": rid,
        "title": title,
        "region": region,
        "desc": desc,
        "examine": examine or desc,
        "mobs": list(mobs or []),
        "exits": {},
        "safe_camp": safe_camp,
        "landmark": landmark,
        "hazard": hazard,
        "elevation": elevation,
    }


def link_rooms(rooms: dict[str, dict[str, Any]], src: str, direction: str, dst: str) -> None:
    """Create a paired bidirectional exit between two rooms."""
    if src not in rooms or dst not in rooms:
        raise KeyError(f"Cannot link unknown rooms: {src} -> {dst}")
    opp = OPPOSITE_DIR.get(direction)
    if not opp:
        raise ValueError(f"Unknown direction: {direction}")
    if direction in rooms[src]["exits"] and rooms[src]["exits"][direction] != dst:
        raise ValueError(f"Duplicate exit {direction} on {src}: {rooms[src]['exits'][direction]} vs {dst}")
    if opp in rooms[dst]["exits"] and rooms[dst]["exits"][opp] != src:
        raise ValueError(f"Duplicate return exit {opp} on {dst}: {rooms[dst]['exits'][opp]} vs {src}")
    rooms[src]["exits"][direction] = dst
    rooms[dst]["exits"][opp] = src


def find_2x2_grid_blocks(rooms: dict[str, dict[str, Any]]) -> list[tuple[str, str, str, str]]:
    """Detect any 2x2 open cardinal grid square (r -d1-> a -d2-> d and r -d2-> b -d1-> d)."""
    squares: list[tuple[str, str, str, str]] = []
    seen: set[frozenset[str]] = set()
    for rid, spec in rooms.items():
        ex = spec["exits"]
        for d1, d2 in ORTHOGONAL_PAIRS:
            a = ex.get(d1)
            b = ex.get(d2)
            if not a or not b or a == b:
                continue
            d_from_a = rooms[a]["exits"].get(d2)
            d_from_b = rooms[b]["exits"].get(d1)
            if d_from_a and d_from_a == d_from_b and d_from_a not in (rid, a, b):
                key = frozenset((rid, a, b, d_from_a))
                if key not in seen:
                    seen.add(key)
                    squares.append((rid, a, b, d_from_a))
    return squares


def verify_area_graph(area_mod) -> dict[str, Any]:
    """Verify reachability, paired exits, zero 2x2 grid blocks, and prose rules."""
    rooms = area_mod.ROOMS
    entry = area_mod.ENTRY_ROOM_ID
    problems: list[str] = []

    if entry not in rooms:
        problems.append(f"Missing entry room {entry}")

    # BFS reachability
    visited: set[str] = set()
    queue = [entry] if entry in rooms else []
    while queue:
        cur = queue.pop(0)
        if cur in visited:
            continue
        visited.add(cur)
        for d, dst in rooms[cur]["exits"].items():
            if dst not in rooms:
                problems.append(f"Broken exit {cur} --{d}--> {dst}")
                continue
            opp = OPPOSITE_DIR.get(d)
            if not opp or rooms[dst]["exits"].get(opp) != cur:
                problems.append(f"Unpaired exit {cur} --{d}--> {dst}")
            if dst not in visited:
                queue.append(dst)

    unreachable = set(rooms.keys()) - visited
    if unreachable:
        problems.append(f"Unreachable rooms: {sorted(unreachable)[:10]}")

    grid_blocks = find_2x2_grid_blocks(rooms)
    if grid_blocks:
        problems.append(f"2x2 grid blocks found: {grid_blocks[:5]}")

    by_region: dict[str, int] = {}
    for rid, spec in rooms.items():
        reg = spec["region"]
        by_region[reg] = by_region.get(reg, 0) + 1
        for field in ("title", "desc", "examine"):
            txt = str(spec.get(field, ""))
            if "\u2014" in txt or "\u2013" in txt:
                problems.append(f"Em/en dash in {rid}.{field}")
            if "\n" in txt:
                problems.append(f"Hard line wrap in {rid}.{field}")
            low = txt.lower()
            if "0.9 m" in low or "tight crevice" in low:
                problems.append(f"Banned cliche in {rid}.{field}")
        for mid in spec.get("mobs", []):
            if mid not in area_mod.MONSTER_SPECS:
                problems.append(f"Unknown mob {mid} in room {rid}")

    return {
        "area_id": area_mod.AREA_ID,
        "total_rooms": len(rooms),
        "reachable": len(visited),
        "grid_blocks": len(grid_blocks),
        "by_region": by_region,
        "problems": problems,
    }


# ---------------------------------------------------------------------------
# Monster Spawning, Elemental Probing, and Stolen Classic Mechanics
# ---------------------------------------------------------------------------

def elemental_damage_multiplier(monster, dmg_type: str) -> float:
    """Return damage multiplier from explicit vulnerabilities/resistances."""
    elem = str(dmg_type or "physical").lower()
    vulns = [str(v).lower() for v in (getattr(monster.db, "vulnerabilities", None) or [])]
    resists = [str(r).lower() for r in (getattr(monster.db, "resistances", None) or [])]
    if elem in vulns:
        return 1.35
    if elem in resists:
        return 0.65
    return 1.0


def probe_monster(monster) -> dict[str, Any]:
    """Structured Witch-probing snapshot of a mid-high area monster."""
    return {
        "name": getattr(monster.db, "short_name", None) or monster.key,
        "level": int(getattr(monster.db, "level", 1) or 1),
        "xp_reward": int(getattr(monster.db, "xp_reward", 0) or 0),
        "vulnerabilities": list(getattr(monster.db, "vulnerabilities", None) or []),
        "resistances": list(getattr(monster.db, "resistances", None) or []),
        "mechanics": list(getattr(monster.db, "midhigh_mechanics", None) or []),
    }


def spawn_area_monster(area_mod, mob_id: str, location, slot_id: str | None = None):
    """Spawn a mid-to-high level monster with fixed stats and elemental traits."""
    spec = area_mod.MONSTER_SPECS[mob_id]
    mob = create_object(
        "typeclasses.monsters.Monster",
        key=spec["key"],
        location=location,
        aliases=list(spec.get("aliases", [])),
    )
    mob.tags.add(mob_id, category=f"{area_mod.AREA_ID}_mob")
    if slot_id:
        mob.tags.add(slot_id, category=f"{area_mod.AREA_ID}_slot")

    mob.db.short_name = spec["short_name"]
    mob.db.desc = spec["desc"]
    mob.db.level = int(spec["level"])
    mob.db.hp = int(spec["max_hp"])
    mob.db.max_hp = int(spec["max_hp"])
    mob.db.dmg_min = int(spec["dmg_min"])
    mob.db.dmg_max = int(spec["dmg_max"])
    mob.db.xp_reward = int(spec["xp_reward"])
    mob.db.gold_min = int(spec.get("gold_min", 60))
    mob.db.gold_max = int(spec.get("gold_max", 120))
    mob.db.aggro = bool(spec.get("aggro", True))
    mob.db.attack_verb = spec.get("attack_verb", "strikes")
    mob.db.fixed_custom_stats = True
    mob.db.is_gnosis = False
    mob.db.area_id = area_mod.AREA_ID
    mob.db.midhigh_area_id = area_mod.AREA_ID
    mob.db.midhigh_mob_id = mob_id
    mob.db.midhigh_home_room_id = getattr(getattr(location, "db", None), "room_id", None)
    mob.db.midhigh_mechanics = list(spec.get("mechanics", []))
    mob.db.vulnerabilities = list(spec.get("vulnerabilities", []))
    mob.db.resistances = list(spec.get("resistances", []))
    mob.db.is_miniboss = bool(spec.get("is_miniboss", False))
    mob.db.is_boss = bool(spec.get("is_boss", False))
    mob.db.aoe_name = spec.get("aoe_name", "Elemental Nova")
    mob.db.aoe_element = spec.get("aoe_element", "fire")
    mob.db.revive_mob_id = spec.get("revive_mob_id", "")

    if "poise_break" in mob.db.midhigh_mechanics:
        max_poise = int(spec.get("max_poise", 100))
        mob.db.max_poise = max_poise
        mob.db.poise = max_poise

    return mob


def is_midhigh_monster(obj) -> bool:
    return bool(obj is not None and getattr(getattr(obj, "db", None), "midhigh_area_id", None))


def _party_allies_in_room(char, room) -> list[Any]:
    if room is None:
        return []
    out = []
    for obj in room.contents:
        if obj == char:
            continue
        if getattr(obj.db, "is_monster", False) or getattr(obj.db, "is_npc", False):
            continue
        if getattr(obj.db, "hp", None) is not None and int(obj.db.hp or 0) > 0:
            out.append(obj)
    return out


def interrupt_monster_channel(target) -> bool:
    """Interrupt a WoW-style telegraphed AoE channel. Returns True if interrupted."""
    if getattr(target.ndb, "channeling_aoe", False):
        target.ndb.channeling_aoe = False
        return True
    return False


def on_midhigh_monster_struck(
    char,
    target,
    dmg: int,
    dmg_type: str = "physical",
    is_crit: bool = False,
    rng=None,
) -> list[str]:
    """Reactive mechanics when a player strikes a mid-high monster."""
    if not is_midhigh_monster(target) or int(getattr(char.db, "hp", 0) or 0) <= 0:
        return []
    r = rng or random
    lines: list[str] = []
    mechs = list(getattr(target.db, "midhigh_mechanics", None) or [])
    name = target.db.short_name or target.key
    cap_name = name[0].upper() + name[1:]

    # Diablo 2: Lightning Enchanted (releases static bolts when struck)
    if "lightning_enchanted" in mechs and r.random() < 0.45:
        bolt = r.randint(12, 24)
        char.db.hp = max(0, int(char.db.hp or 0) - bolt)
        lines.append(
            f"|Y[Lightning Enchanted]|n {cap_name} discharges crackling static bolts for {bolt} lightning damage!"
        )

    # Diablo 2: Thorns Aura (reflects melee/physical damage)
    if "thorns_aura" in mechs and str(dmg_type).lower() == "physical" and dmg > 0:
        thorns = max(6, int(dmg * 0.25))
        char.db.hp = max(0, int(char.db.hp or 0) - thorns)
        lines.append(
            f"|r[Thorns Aura]|n {cap_name}'s jagged hide tears back at you for {thorns} reflected damage!"
        )

    # Dark Souls: Poise-Break Heavy Knight
    if "poise_break" in mechs and dmg > 0:
        cur_poise = int(getattr(target.db, "poise", 100) or 0)
        max_poise = int(getattr(target.db, "max_poise", 100) or 100)
        if cur_poise > 0:
            chip = max(15, int(dmg * (1.8 if is_crit else 1.0)))
            new_poise = max(0, cur_poise - chip)
            target.db.poise = new_poise
            if new_poise == 0:
                target.ndb.poise_broken_rounds = 2
                lines.append(
                    f"|c[Poise Broken!]|n {cap_name} staggers off balance! Follow-up strikes deal bonus damage!"
                )
        elif int(getattr(target.ndb, "poise_broken_rounds", 0) or 0) > 0:
            bonus = max(8, int(dmg * 0.35))
            target.db.hp = max(0, int(target.db.hp or 0) - bonus)
            lines.append(
                f"|c[Stagger Punish]|n You drive an extra {bonus} damage into {cap_name}'s broken guard!"
            )

    return lines


def on_midhigh_monster_round(
    char,
    target,
    room_out=None,
    all_engaged=None,
    rng=None,
    area_mod=None,
) -> list[str]:
    """Proactive per-round classic mechanics for L15-30 monsters."""
    if not is_midhigh_monster(target) or int(getattr(char.db, "hp", 0) or 0) <= 0:
        return []
    r = rng or random
    lines: list[str] = []
    mechs = list(getattr(target.db, "midhigh_mechanics", None) or [])
    room = getattr(char, "location", None)
    allies = _party_allies_in_room(char, room)
    name = target.db.short_name or target.key
    cap_name = name[0].upper() + name[1:]

    # Poise recovery tick
    if int(getattr(target.ndb, "poise_broken_rounds", 0) or 0) > 0:
        target.ndb.poise_broken_rounds -= 1
        if target.ndb.poise_broken_rounds == 0:
            target.db.poise = int(getattr(target.db, "max_poise", 100) or 100)
            lines.append(f"{cap_name} regains its footing and raises its heavy guard.")

    # Dark Souls: Ambush Gargoyle (first-round swoop)
    if "ambush_gargoyle" in mechs and not getattr(target.ndb, "ambush_done", False):
        target.ndb.ambush_done = True
        ambush = r.randint(24, 40)
        char.db.hp = max(0, int(char.db.hp or 0) - ambush)
        lines.append(
            f"|r[Stone Ambush]|n {cap_name} drops from the masonry in a blur of wings and claws for {ambush} damage!"
        )

    # WoW: Telegraphed AoE (2-round windup -> discharge)
    if "telegraphed_aoe" in mechs:
        aoe_name = getattr(target.db, "aoe_name", "Firestorm")
        if getattr(target.ndb, "channeling_aoe", False):
            target.ndb.channeling_aoe = False
            aoe_dmg = r.randint(28, 48)
            victims = [char] + allies
            for v in victims:
                v.db.hp = max(0, int(v.db.hp or 0) - aoe_dmg)
            lines.append(
                f"|r[{aoe_name}]|n {cap_name} unleashes {aoe_name} across the chamber for {aoe_dmg} damage to everyone!"
            )
        elif r.random() < 0.32:
            target.ndb.channeling_aoe = True
            lines.append(
                f"|Y[Telegraph]|n {cap_name} begins channeling {aoe_name}! {aoe_name} incoming next round!"
            )

    # WoW: Ally Heal (heals wounded monster ally in room)
    if "ally_heal" in mechs and room is not None and r.random() < 0.35:
        wounded = [
            o for o in room.contents
            if o != target
            and getattr(o.db, "is_monster", False)
            and int(getattr(o.db, "hp", 0) or 0) > 0
            and int(getattr(o.db, "hp", 0) or 0) < int(getattr(o.db, "max_hp", 1) or 1)
        ]
        if wounded:
            patient = min(wounded, key=lambda m: int(m.db.hp or 0))
            heal_amt = r.randint(45, 85)
            patient.db.hp = min(int(patient.db.max_hp), int(patient.db.hp) + heal_amt)
            p_name = patient.db.short_name or patient.key
            lines.append(
                f"|g[Ally Heal]|n {cap_name} weaves a mending chant, restoring {heal_amt} HP to {p_name}!"
            )

    # Diablo 2: Fallen Shaman Reviver
    if "fallen_reviver" in mechs and room is not None and area_mod is not None and r.random() < 0.25:
        rev_id = getattr(target.db, "revive_mob_id", "")
        if rev_id and rev_id in area_mod.MONSTER_SPECS:
            existing_adds = [
                o for o in room.contents
                if getattr(o.db, "midhigh_mob_id", None) == rev_id
                and int(getattr(o.db, "hp", 0) or 0) > 0
            ]
            if len(existing_adds) < 2:
                add = spawn_area_monster(area_mod, rev_id, room)
                lines.append(
                    f"|Y[Reviver]|n {cap_name} rattles a bone fetish and raises {add.key} back into the fight!"
                )

    # Diablo 2: Corpse Exploder
    if "corpse_exploder" in mechs and room is not None and r.random() < 0.38:
        corpses = [
            o for o in room.contents
            if getattr(o.db, "is_corpse", False) or "corpse" in (o.key or "").lower()
        ]
        if corpses:
            corpse = corpses[0]
            blast = r.randint(24, 42)
            for v in [char] + allies:
                v.db.hp = max(0, int(v.db.hp or 0) - blast)
            cname = corpse.key
            corpse.delete()
            lines.append(
                f"|r[Corpse Explosion]|n {cap_name} detonates {cname} in a blistering shockwave for {blast} damage!"
            )

    # WoW: Pack Patrol / Assist
    if "pack_patrol" in mechs and room is not None and r.random() < 0.35:
        packmates = [
            o for o in room.contents
            if o != target
            and getattr(o.db, "midhigh_area_id", None) == getattr(target.db, "midhigh_area_id", None)
            and int(getattr(o.db, "hp", 0) or 0) > 0
            and not getattr(o.ndb, "pack_assisted", False)
        ]
        if packmates:
            mate = packmates[0]
            mate.ndb.pack_assisted = True
            snap = r.randint(14, 24)
            char.db.hp = max(0, int(char.db.hp or 0) - snap)
            mname = mate.db.short_name or mate.key
            lines.append(
                f"|Y[Pack Assist]|n {cap_name} howls, and {mname} lunges into your flank for {snap} damage!"
            )

    # WoW: Fear / Silence
    if "fear_silence" in mechs and r.random() < 0.28:
        char.ndb.silenced_until = time.time() + 4.0
        lines.append(
            f"|Y[Silence]|n {cap_name}'s dread cry rattles your focus, silencing spellcasting for a round!"
        )

    # Dark Souls: Poison-Spitting Basilisk
    if "poison_basilisk" in mechs and r.random() < 0.34:
        pdmg = r.randint(14, 26)
        char.db.hp = max(0, int(char.db.hp or 0) - pdmg)
        char.ndb.basilisk_weaken_until = time.time() + 8.0
        lines.append(
            f"|g[Basilisk Spit]|n {cap_name} sprays caustic venom for {pdmg} poison damage, corroding your guard!"
        )

    return lines


def spawn_area_item(area_mod, item_slug: str, location):
    """Spawn a non-Gnosis thematic magic item or quest item."""
    spec = area_mod.LOOT_ITEMS.get(item_slug)
    if not spec:
        return None
    item = create_object(
        spec.get("typeclass", "typeclasses.items.GameItem"),
        key=spec["key"],
        location=location,
        aliases=list(spec.get("aliases", [])),
    )
    item.tags.add(item_slug, category=f"{area_mod.AREA_ID}_item")
    item.db.item_slug = item_slug
    item.db.area_id = area_mod.AREA_ID
    item.db.is_gnosis = False
    for k, v in spec.get("attrs", {}).items():
        setattr(item.db, k, v)
    return item


def on_midhigh_monster_death(area_mod, char, target, room, corpse=None, rng=None) -> dict[str, Any]:
    """Handle PoE Volatile Blood death burst, non-Gnosis loot, quests, achievements, and respawn."""
    r = rng or random
    drop_loc = corpse if corpse is not None else room
    mob_id = getattr(target.db, "midhigh_mob_id", None)
    spec = area_mod.MONSTER_SPECS.get(mob_id, {})
    mechs = list(getattr(target.db, "midhigh_mechanics", None) or [])
    lines: list[str] = []
    dropped: list[Any] = []

    # Path of Exile: Volatile Blood death explosion
    if "volatile_blood" in mechs and char is not None and int(getattr(char.db, "hp", 0) or 0) > 0:
        blast = r.randint(20, 36)
        allies = _party_allies_in_room(char, room)
        for v in [char] + allies:
            v.db.hp = max(0, int(v.db.hp or 0) - blast)
        name = target.db.short_name or target.key
        cap_name = name[0].upper() + name[1:]
        msg = f"|r[Volatile Blood]|n {cap_name} ruptures on death in a violent burst for {blast} damage!"
        lines.append(msg)
        char.msg(msg)

    # Non-Gnosis magic loot drops
    if drop_loc is not None:
        guaranteed = spec.get("guaranteed_loot") or []
        if guaranteed:
            chosen = r.choice(guaranteed)
            it = spawn_area_item(area_mod, chosen, drop_loc)
            if it:
                dropped.append(it)
                if char is not None:
                    char.msg(f"|c[Treasure]|n {target.key} drops {it.key}.")
        else:
            pool = spec.get("loot_pool") or []
            chance = float(spec.get("loot_chance", 0.22))
            if pool and r.random() < chance:
                chosen = r.choice(pool)
                it = spawn_area_item(area_mod, chosen, drop_loc)
                if it:
                    dropped.append(it)
                    if char is not None:
                        char.msg(f"|c[Loot]|n {target.key} leaves behind {it.key}.")

        qdrop = spec.get("quest_drop")
        if qdrop:
            qslug, qchance = qdrop
            if r.random() < float(qchance):
                qit = spawn_area_item(area_mod, qslug, drop_loc)
                if qit:
                    dropped.append(qit)

    # Quest & achievement progress
    if char is not None and mob_id:
        on_area_mob_killed(area_mod, char, mob_id, target)

    # Native DefaultScript respawn queue
    home_rid = getattr(target.db, "midhigh_home_room_id", None) or (
        getattr(getattr(room, "db", None), "room_id", None)
    )
    if mob_id and home_rid:
        queue_area_respawn(area_mod, mob_id, home_rid)

    return {"lines": lines, "dropped": dropped}


# ---------------------------------------------------------------------------
# Quests, NPCs, and Achievements
# ---------------------------------------------------------------------------

def register_area_achievements(area_mod) -> int:
    """Register this area's achievements into world.achievements.ACHIEVEMENTS."""
    from world import achievements

    added = 0
    for slug, spec in area_mod.AREA_ACHIEVEMENTS.items():
        if slug not in achievements.ACHIEVEMENTS:
            achievements.ACHIEVEMENTS[slug] = spec
            added += 1
    return added


def _quest_state(char, area_id: str) -> dict[str, Any]:
    store = dict(getattr(char.db, "midhigh_quests", None) or {})
    if area_id not in store:
        store[area_id] = {"accepted": [], "completed": [], "kills": {}}
        char.db.midhigh_quests = store
    return store


def accept_area_quest(area_mod, char, quest_id: str) -> tuple[bool, str]:
    q = area_mod.AREA_QUESTS.get(quest_id)
    if not q:
        return False, "Unknown quest."
    store = _quest_state(char, area_mod.AREA_ID)
    st = store[area_mod.AREA_ID]
    if quest_id in st["completed"]:
        return False, f"You have already completed {q['title']}."
    if quest_id not in st["accepted"]:
        st["accepted"].append(quest_id)
        char.db.midhigh_quests = store
    return True, f"Quest accepted: {q['title']}. {q['summary']}"


def on_area_mob_killed(area_mod, char, mob_id: str, target=None) -> list[str]:
    """Track kills for area quests and award slay achievements."""
    from world import achievements

    register_area_achievements(area_mod)
    store = _quest_state(char, area_mod.AREA_ID)
    st = store[area_mod.AREA_ID]
    kills = st["kills"]
    kills[mob_id] = int(kills.get(mob_id, 0)) + 1
    st["total_kills"] = int(st.get("total_kills", 0)) + 1
    char.db.midhigh_quests = store

    unlocked: list[str] = []
    # Check kill-count and boss achievements defined by the area
    for slug, trigger in area_mod.ACHIEVEMENT_TRIGGERS.items():
        ttype = trigger.get("type")
        if ttype == "kill_mob" and mob_id == trigger.get("mob_id"):
            if achievements.award(char, slug, foe=getattr(target, "key", mob_id)):
                unlocked.append(slug)
        elif ttype == "kill_set":
            req = trigger.get("mob_ids", ())
            if req and all(int(kills.get(m, 0)) >= 1 for m in req):
                if achievements.award(char, slug):
                    unlocked.append(slug)
        elif ttype == "total_kills" and int(st["total_kills"]) >= int(trigger.get("count", 10)):
            if achievements.award(char, slug):
                unlocked.append(slug)
    return unlocked


def check_and_complete_area_quest(area_mod, char, quest_id: str) -> tuple[bool, str]:
    """Complete an area quest if kill/item objectives are met."""
    from world import achievements

    register_area_achievements(area_mod)
    q = area_mod.AREA_QUESTS.get(quest_id)
    if not q:
        return False, "Unknown quest."
    store = _quest_state(char, area_mod.AREA_ID)
    st = store[area_mod.AREA_ID]
    if quest_id in st["completed"]:
        return False, f"{q['title']} is already complete."
    if quest_id not in st["accepted"]:
        st["accepted"].append(quest_id)

    kills = st["kills"]
    for req_mob, req_cnt in q.get("required_kills", {}).items():
        if int(kills.get(req_mob, 0)) < int(req_cnt):
            have = int(kills.get(req_mob, 0))
            return False, f"{q['title']}: need {req_cnt} {req_mob} kills (have {have})."

    # Check required quest items in inventory
    to_consume: list[Any] = []
    for req_slug, req_cnt in q.get("required_items", {}).items():
        matching = [
            o for o in char.contents
            if getattr(o.db, "item_slug", None) == req_slug
        ]
        if len(matching) < int(req_cnt):
            return False, f"{q['title']}: need {req_cnt}x {req_slug} (have {len(matching)})."
        to_consume.extend(matching[: int(req_cnt)])

    for item in to_consume:
        item.delete()

    st["completed"].append(quest_id)
    char.db.midhigh_quests = store

    xp_rew = int(q.get("xp_reward", 0))
    gold_rew = int(q.get("gold_reward", 0))
    char.db.xp = int(getattr(char.db, "xp", 0) or 0) + xp_rew
    char.db.gold = int(getattr(char.db, "gold", 0) or 0) + gold_rew

    reward_slug = q.get("reward_item")
    if reward_slug:
        spawn_area_item(area_mod, reward_slug, char)

    # Check quest-completion achievement
    for slug, trigger in area_mod.ACHIEVEMENT_TRIGGERS.items():
        if trigger.get("type") == "complete_all_quests":
            if all(qid in st["completed"] for qid in area_mod.AREA_QUESTS):
                achievements.award(char, slug)

    return True, f"Completed {q['title']}! Awarded {xp_rew} XP and {gold_rew} gold."


def ensure_area_npcs(area_mod, room_objs: dict[str, Any] | None = None) -> int:
    """Idempotently spawn quest NPCs for this area."""
    created = 0
    npc_cat = f"{area_mod.AREA_ID}_npc"
    room_cat = f"{area_mod.AREA_ID}_room"
    with transaction.atomic():
        for slug, spec in area_mod.NPC_SPECS.items():
            rid = spec["room_id"]
            room = (room_objs or {}).get(rid)
            if room is None:
                found = search_object_by_tag(rid, category=room_cat)
                room = found[0] if found else None
            if room is None:
                continue
            existing = search_object_by_tag(slug, category=npc_cat)
            if existing:
                npc = existing[0]
                if npc.location != room:
                    npc.location = room
                npc.db.desc = spec["desc"]
                continue
            npc = create_object(
                "typeclasses.cityfolk.CityNPC",
                key=spec["key"],
                location=room,
                aliases=list(spec.get("aliases", [])),
            )
            npc.tags.add(slug, category=npc_cat)
            npc.db.desc = spec["desc"]
            npc.db.is_npc = True
            npc.db.area_id = area_mod.AREA_ID
            npc.db.quest_npc_slug = slug
            created += 1
    return created


# ---------------------------------------------------------------------------
# Native Evennia DefaultScript Respawner & Idempotent World Sync
# ---------------------------------------------------------------------------

class MidHighRespawnScript(DefaultScript):
    """Native Evennia DefaultScript respawner for mid-to-high level areas."""

    def at_script_creation(self):
        self.interval = 30
        self.persistent = True
        self.db.queue = []

    def at_repeat(self):
        area_mod_path = getattr(self.db, "area_module", "")
        if not area_mod_path:
            return
        import importlib
        area_mod = importlib.import_module(area_mod_path)
        now = time.time()
        queue = list(self.db.queue or [])
        remaining = []
        room_cat = f"{area_mod.AREA_ID}_room"
        for entry in queue:
            if float(entry.get("due", 0)) > now:
                remaining.append(entry)
                continue
            rooms = search_object_by_tag(entry["room_id"], category=room_cat)
            if rooms:
                spawn_area_monster(area_mod, entry["mob_id"], rooms[0])
        self.db.queue = remaining


def ensure_area_respawn_script(area_mod):
    script_key = f"{area_mod.AREA_ID}_respawner"
    from evennia.scripts.models import ScriptDB
    found = ScriptDB.objects.filter(db_key=script_key).first()
    if found:
        return found
    sc = create_script(MidHighRespawnScript, key=script_key)
    sc.db.area_module = area_mod.__name__
    return sc


def queue_area_respawn(area_mod, mob_id: str, room_id: str) -> None:
    sc = ensure_area_respawn_script(area_mod)
    spec = area_mod.MONSTER_SPECS.get(mob_id, {})
    if spec.get("is_boss"):
        delay = BOSS_RESPAWN_SECONDS
    elif spec.get("is_miniboss"):
        delay = MINIBOSS_RESPAWN_SECONDS
    else:
        delay = DEFAULT_RESPAWN_SECONDS
    queue = list(sc.db.queue or [])
    queue.append({"mob_id": mob_id, "room_id": room_id, "due": time.time() + delay})
    sc.db.queue = queue


def _find_room(rid: str, room_cat: str):
    matches = search_object_by_tag(rid, category=room_cat)
    return matches[0] if matches else None


def _find_external_entry(area_mod):
    target_rid = area_mod.EXTERNAL_ENTRY_ROOM_ID
    for r in ObjectDB.objects.filter(db_typeclass_path__contains="Room"):
        if getattr(r.db, "room_id", None) == target_rid:
            return r
    fallback = getattr(area_mod, "EXTERNAL_ENTRY_KEY", "Bandit Camp")
    return ObjectDB.objects.filter(db_key__iexact=fallback).first()


def _upsert_exit(direction: str, source, dest, tag_key: str, exit_cat: str):
    for ex in source.exits:
        if ex.key.lower() == direction.lower():
            if ex.destination != dest:
                ex.destination = dest
            return ex
    ex = create_object(
        "typeclasses.exits.Exit",
        key=direction,
        location=source,
        destination=dest,
    )
    ex.tags.add(tag_key, category=exit_cat)
    return ex


def sync_area_world(
    area_mod,
    batch_size: int = 40,
    spawn_mobs: bool = True,
    spawn_npcs: bool = True,
) -> dict[str, Any]:
    """Idempotently create or update all rooms, exits, mobs, NPCs, and external entry."""
    register_area_achievements(area_mod)
    rooms = area_mod.ROOMS
    room_ids = list(rooms.keys())
    room_cat = f"{area_mod.AREA_ID}_room"
    exit_cat = f"{area_mod.AREA_ID}_exit"
    room_objs: dict[str, Any] = {}
    created_rooms = 0
    updated_rooms = 0

    for i in range(0, len(room_ids), batch_size):
        chunk = room_ids[i : i + batch_size]
        with transaction.atomic():
            for rid in chunk:
                spec = rooms[rid]
                rm = _find_room(rid, room_cat)
                if rm is None:
                    rm = create_object("typeclasses.rooms.Room", key=spec["title"])
                    rm.tags.add(rid, category=room_cat)
                    rm.tags.add(area_mod.AREA_ID, category="area")
                    created_rooms += 1
                else:
                    if rm.key != spec["title"]:
                        rm.key = spec["title"]
                    updated_rooms += 1
                rm.db.desc = spec["desc"]
                rm.db.short_desc = spec["desc"]
                rm.db.examine_desc = spec["examine"]
                rm.db.room_id = rid
                rm.db.area = area_mod.AREA_ID
                rm.db.area_id = area_mod.AREA_ID
                rm.db.is_gnosis = False
                rm.db.region = spec["region"]
                rm.db.safe_camp = bool(spec.get("safe_camp", False))
                rm.db.landmark = spec.get("landmark", "")
                rm.db.hazard = spec.get("hazard", "")
                rm.db.elevation = int(spec.get("elevation", 0))
                room_objs[rid] = rm

    created_exits = 0
    for i in range(0, len(room_ids), batch_size):
        chunk = room_ids[i : i + batch_size]
        with transaction.atomic():
            for rid in chunk:
                src = room_objs[rid]
                for direction, dst_rid in rooms[rid]["exits"].items():
                    dst = room_objs[dst_rid]
                    _upsert_exit(direction, src, dst, f"{rid}__{direction}", exit_cat)
                    created_exits += 1

    ext = _find_external_entry(area_mod)
    entry_linked = False
    if ext is not None:
        with transaction.atomic():
            head = room_objs[area_mod.ENTRY_ROOM_ID]
            _upsert_exit(
                area_mod.EXTERNAL_ENTRY_DIR,
                ext,
                head,
                f"ext_to_{area_mod.AREA_ID}",
                exit_cat,
            )
            _upsert_exit(
                area_mod.EXTERNAL_RETURN_DIR,
                head,
                ext,
                f"ext_from_{area_mod.AREA_ID}",
                exit_cat,
            )
            entry_linked = True

    spawned_mobs = 0
    if spawn_mobs:
        for i in range(0, len(room_ids), batch_size):
            chunk = room_ids[i : i + batch_size]
            with transaction.atomic():
                for rid in chunk:
                    rm = room_objs[rid]
                    want_list = rooms[rid].get("mobs", [])
                    if not want_list:
                        continue
                    existing_counts: dict[str, int] = {}
                    for o in rm.contents:
                        mid = getattr(o.db, "midhigh_mob_id", None)
                        if mid:
                            existing_counts[mid] = existing_counts.get(mid, 0) + 1
                    needed: dict[str, int] = {}
                    for mid in want_list:
                        needed[mid] = needed.get(mid, 0) + 1
                    for mid, cnt in needed.items():
                        have = existing_counts.get(mid, 0)
                        for _ in range(max(0, cnt - have)):
                            spawn_area_monster(area_mod, mid, rm)
                            spawned_mobs += 1

    npcs_spawned = ensure_area_npcs(area_mod, room_objs) if spawn_npcs else 0
    ensure_area_respawn_script(area_mod)

    return {
        "area_id": area_mod.AREA_ID,
        "total_rooms": len(room_objs),
        "created_rooms": created_rooms,
        "updated_rooms": updated_rooms,
        "exits_checked": created_exits,
        "entry_linked": entry_linked,
        "entry_from": ext.key if ext else None,
        "spawned_mobs": spawned_mobs,
        "npcs_spawned": npcs_spawned,
    }
