"""
HOLM Guild Balance Arena Gauntlet (test-only repeatable benchmark).

Provides:
  1. A parameterized linear corridor of identical neutral-resistance benchmark
     monsters from Level 1 to max_level (default 40, scales cleanly to 500+).
  2. An adjacent Safe Rest Room off every tier so bots can retreat when low
     on HP or SP, rest or meditate to regenerate, and bounce back into combat.
  3. An automated smart-bot runner that spawns one test character per main
     guild (playbot_arena_<guild>), equips an average weapon for the level
     with no armor, maxes all unlocked guild abilities, and runs checkpoints
     at L5, L10, L15, and L20.
  4. Metrics aggregation and Markdown report formatting for rebalance analysis.

No em dashes or en dashes appear in this file.
"""

from __future__ import annotations

import random
from contextlib import contextmanager
import re
from typing import Dict, List, Optional, Sequence, Tuple

def _parallel_main():
    """Run an isolated parallel benchmark using Evennia's test database.

    From reddragon/game:
      ../venv/bin/python -m world.benchmark_arena --out /tmp/arena_human.json
    """
    import argparse
    import json
    import os
    import subprocess
    import sys
    import tempfile
    import time
    from concurrent.futures import ThreadPoolExecutor
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Run the HOLM arena benchmark in parallel.")
    parser.add_argument("--race", default="Human")
    parser.add_argument("--checkpoints", default="5,10,15,20")
    parser.add_argument("--kills", type=int, default=2)
    parser.add_argument("--max-tier", type=int, default=40)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", default="/tmp/arena_human_pass1.json")
    args = parser.parse_args()
    game = Path(__file__).resolve().parents[1]
    evennia = Path(sys.executable).parent / "evennia"
    checkpoints = [int(c) for c in args.checkpoints.split(",") if c.strip()]
    jobs = []
    for cp in checkpoints:
        shards = 3 if cp <= 5 else (2 if cp <= 10 else 1)
        for index in range(shards):
            jobs.append((cp, index, shards))

    started = time.time()
    with tempfile.TemporaryDirectory(prefix="holm_arena_") as tmp:
        def run(job):
            cp, index, shards = job
            out = Path(tmp) / ("%d_%d.json" % (cp, index))
            env = dict(os.environ)
            env.update({
                "HOLM_RUN_ARENA_PASS1": "1",
                "HOLM_ARENA_RACE": args.race,
                "HOLM_ARENA_CP": str(cp),
                "HOLM_ARENA_KPT": str(args.kills),
                "HOLM_ARENA_MAX_TIER": str(args.max_tier),
                "HOLM_ARENA_SHARD": "%d/%d" % (index, shards),
                "HOLM_ARENA_OUT": str(out),
            })
            proc = subprocess.run(
                [str(evennia), "test", "--settings", "settings.py",
                 "world.test_benchmark_arena.TestBenchmarkArena.test_optional_full_pass1_export"],
                cwd=str(game), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, timeout=300,
            )
            if proc.returncode or not out.exists():
                raise RuntimeError("Arena shard L%d %d/%d failed: %s" % (
                    cp, index, shards, proc.stdout[-6000:]))
            return json.loads(out.read_text())

        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
            rows = [row for batch in executor.map(run, jobs) for row in batch]
    order = {g: i for i, g in enumerate(["Ironbound","Ashen Fist","Nightblade","Shapeshifter","Sylvan Warden","Paladin","Gilded Troupe","Stormbinder","Grovekeeper","Arcane Evoker","Cosmologist","Ossuary","Inquisitor of Dusk","Coven of Mind","Dawnweaver","Aegisweaver"])}
    rows.sort(key=lambda r: (checkpoints.index(r["checkpoint"]), order.get(r["guild"], 99)))
    Path(args.out).write_text(json.dumps(rows, indent=2))
    print("Saved %d rows to %s in %.1fs" % (len(rows), args.out, time.time() - started))


if __name__ == "__main__":
    _parallel_main()
    import sys
    sys.exit(0)


from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object

from commands import prestige as cmd_prestige
from world import (
    celestial,
    combat,
    guild_menu as GM,
    guild_weapons as GW,
    guilds as G,
    monster_grading as MG,
    prestige as P,
    races,
    spell_chant as SC,
    spells as S,
)

ARENA_TAG_CATEGORY = "benchmark_arena"
DEFAULT_MAX_LEVEL = 40
DEFAULT_CHECKPOINTS = (5, 10, 15, 20)

SUPPORT_GUILDS = ("Dawnweaver", "Aegisweaver")

GUILD_ROLE_GROUP = {
    "Ironbound": "fighter",
    "Ashen Fist": "fighter",
    "Nightblade": "fighter",
    "Shapeshifter": "hybrid",
    "Sylvan Warden": "hybrid",
    "Paladin": "hybrid",
    "Gilded Troupe": "hybrid",
    "Stormbinder": "caster",
    "Grovekeeper": "caster",
    "Arcane Evoker": "caster",
    "Cosmologist": "caster",
    "Ossuary": "caster",
    "Inquisitor of Dusk": "caster",
    "Coven of Mind": "caster",
    "Dawnweaver": "support",
    "Aegisweaver": "support",
}


def guild_slug(guild: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(guild).lower()).strip("_")


def arena_monster_stats(level: int) -> Dict[str, object]:
    """Standardized neutral-resistance monster stats for any level (1 to 500+).

    HP matches HOLM's real area progression (Starter L1-5, Farm ~L12, Swamp ~L18)
    and scales smoothly up to L500+ with zero elemental bias.
    XP uses HOLM's canonical monster_grading curve.
    Damage uses monster_grading for L1-10 and scales smoothly above L10
    (live combat._monster_attacks still enforces HOLM's real hit cap).
    """
    lvl = max(1, int(level or 1))
    if lvl in MG.STARTER_HP:
        hp = int(MG.STARTER_HP[lvl])
    else:
        delta = lvl - 5
        hp = int(round(49 + 10.0 * delta + 1.15 * (delta ** 2)))

    if lvl <= 10:
        dmg_min, dmg_max = MG.monster_damage_for_level(lvl, "standard")
    else:
        lo_base, hi_base = MG.monster_damage_for_level(lvl, "standard")
        scale_hi = max(hi_base, int(round(12 + (lvl - 10) * 1.15)))
        scale_lo = max(lo_base, int(round(scale_hi * 0.65)))
        dmg_min, dmg_max = scale_lo, scale_hi

    xp = int(MG.monster_xp_for_level(lvl, "standard"))
    return {
        "level": lvl,
        "hp": hp,
        "max_hp": hp,
        "dmg_min": dmg_min,
        "dmg_max": dmg_max,
        "xp": xp,
        "resistances": {},
        "vulnerabilities": {},
        "immunities": [],
        "damage_resists": {},
        "magic_resist": 0,
        "armor": 0,
        "area_favor": "neutral",
        "surge_tier": "standard",
        "fixed_custom_stats": True,
    }


def _link_rooms(room_a, room_b, dir_ab: str, dir_ba: str, created: list):
    ex_ab = create_object(
        "typeclasses.exits.Exit",
        key=dir_ab,
        location=room_a,
        destination=room_b,
    )
    ex_ab.tags.add("arena_exit", category=ARENA_TAG_CATEGORY)
    ex_ba = create_object(
        "typeclasses.exits.Exit",
        key=dir_ba,
        location=room_b,
        destination=room_a,
    )
    ex_ba.tags.add("arena_exit", category=ARENA_TAG_CATEGORY)
    created.extend([ex_ab, ex_ba])
    return ex_ab, ex_ba


def build_arena_corridor(max_level: int = DEFAULT_MAX_LEVEL, prefix: str = "Arena") -> Dict[str, object]:
    """Create a test-only linear corridor (L1..max_level) with adjacent Safe Rest Rooms."""
    max_lvl = max(1, int(max_level))
    created = []
    entry = create_object("typeclasses.rooms.Room", key="%s Entry Hall" % prefix)
    entry.db.desc = "A clean stone staging hall before the neutral benchmark corridor."
    entry.db.safe_room = True
    entry.db.arena_rest_room = True
    entry.db.outdoors = True
    entry.db.arena_tier = 0
    entry.tags.add("arena_entry", category=ARENA_TAG_CATEGORY)
    created.append(entry)

    tiers = {}
    rest_rooms = {}
    prev_room = entry

    for lvl in range(1, max_lvl + 1):
        tier_room = create_object("typeclasses.rooms.Room", key="%s Tier %d" % (prefix, lvl))
        tier_room.db.desc = (
            "Neutral stone testing pit for Level %d benchmark constructs. "
            "A quiet rest alcove lies east." % lvl
        )
        tier_room.db.outdoors = True
        tier_room.db.arena_tier = lvl
        tier_room.db.area_favor = "neutral"
        tier_room.db.safe_room = False
        tier_room.tags.add("arena_tier_%d" % lvl, category=ARENA_TAG_CATEGORY)
        created.append(tier_room)
        tiers[lvl] = tier_room

        rest_room = create_object("typeclasses.rooms.Room", key="%s Rest Alcove %d" % (prefix, lvl))
        rest_room.db.desc = (
            "A quiet, safe alcove beside Tier %d for resting and meditating." % lvl
        )
        rest_room.db.outdoors = True
        rest_room.db.safe_room = True
        rest_room.db.arena_rest_room = True
        rest_room.db.arena_tier = lvl
        rest_room.tags.add("arena_rest_%d" % lvl, category=ARENA_TAG_CATEGORY)
        created.append(rest_room)
        rest_rooms[lvl] = rest_room

        _link_rooms(prev_room, tier_room, "north", "south", created)
        _link_rooms(tier_room, rest_room, "east", "west", created)
        prev_room = tier_room

    return {
        "entry": entry,
        "tiers": tiers,
        "rest_rooms": rest_rooms,
        "max_level": max_lvl,
        "all_objects": created,
    }


def cleanup_arena(arena: Dict[str, object]) -> None:
    """Delete all rooms, exits, and lingering objects created by build_arena_corridor."""
    if not arena:
        return
    objs = list(arena.get("all_objects") or [])
    for obj in reversed(objs):
        try:
            if obj and obj.pk:
                for child in list(obj.contents):
                    try:
                        if child.pk:
                            child.delete()
                    except Exception:
                        pass
                obj.delete()
        except Exception:
            pass


def spawn_arena_monster(room, level: int):
    """Spawn one standardized neutral-resistance benchmark construct at the given level."""
    stats = arena_monster_stats(level)
    mob = create_object(
        "typeclasses.monsters.Monster",
        key="arena construct L%d" % stats["level"],
        location=room,
    )
    mob.tags.add("arena_monster", category=ARENA_TAG_CATEGORY)
    mob.db.level = stats["level"]
    mob.db.hp = stats["hp"]
    mob.db.max_hp = stats["max_hp"]
    mob.db.dmg_min = stats["dmg_min"]
    mob.db.dmg_max = stats["dmg_max"]
    mob.db.damage_min = stats["dmg_min"]
    mob.db.damage_max = stats["dmg_max"]
    mob.db.xp = stats["xp"]
    mob.db.resistances = {}
    mob.db.vulnerabilities = {}
    mob.db.immunities = []
    mob.db.damage_resists = {}
    mob.db.magic_resist = 0
    mob.db.armor = 0
    mob.db.area_favor = "neutral"
    mob.db.surge_tier = "standard"
    mob.db.fixed_custom_stats = True
    mob.db.short_name = "arena construct"
    mob.db.aggressive = False
    return mob




def reset_arena_monster(mob, room, level: int):
    """Reuse an existing arena monster if still in DB, else spawn a fresh one."""
    if mob is None or not getattr(mob, "pk", None):
        return spawn_arena_monster(room, level)
    stats = arena_monster_stats(level)
    mob.location = room
    mob.db.level = stats["level"]
    mob.db.hp = stats["hp"]
    mob.db.max_hp = stats["max_hp"]
    mob.db.dmg_min = stats["dmg_min"]
    mob.db.dmg_max = stats["dmg_max"]
    mob.db.damage_min = stats["dmg_min"]
    mob.db.damage_max = stats["dmg_max"]
    mob.db.xp = stats["xp"]
    mob.db.resistances = {}
    mob.db.vulnerabilities = {}
    mob.db.immunities = []
    mob.db.damage_resists = {}
    mob.db.magic_resist = 0
    mob.db.armor = 0
    mob.db.fixed_custom_stats = True
    return mob


_MISSING_CONFIG = object()


def _snapshot_arena_object(obj):
    return {(a.db_key, a.db_category): (a.db_value, a.db_strvalue) for a in obj.attributes.all()}


def _reset_arena_object(obj, baseline):
    """Restore a disposable arena object without deleting and recreating rows."""
    from evennia.utils.dbserialize import from_pickle
    current = {(a.db_key, a.db_category): a for a in obj.attributes.all()}
    for key, attr in current.items():
        if key in baseline:
            packed, string = baseline[key]
            attr.db_value = packed
            attr.db_strvalue = string
            attr.__dict__["_arena_inactive"] = False
        else:
            attr.__dict__["_arena_inactive"] = True
    for key, (packed, string) in baseline.items():
        if key not in current:
            value = string if string is not None else from_pickle(packed)
            obj.attributes.add(key[0], value, category=key[1], strattr=string is not None)
    obj.nattributes.clear()


@contextmanager
def _arena_attribute_visibility():
    """Hide attributes left over from an earlier pooled fight until reused."""
    from evennia.typeclasses.attributes import ModelAttributeBackend
    from evennia.utils.dbserialize import to_pickle

    orig_get = ModelAttributeBackend.get
    orig_create = ModelAttributeBackend.do_create_attribute

    def get(self, key=None, category=None):
        attrs = orig_get(self, key=key, category=category)
        if attrs and key is not None and attrs[0].__dict__.get("_arena_inactive", False):
            return []
        return attrs

    def create(self, key, category, lockstring, value, strvalue=False):
        attrs = orig_get(self, key=key, category=category)
        if attrs and attrs[0].__dict__.get("_arena_inactive", False):
            attr = attrs[0]
            attr.__dict__["_arena_inactive"] = False
            attr.db_value = None if strvalue else to_pickle(value)
            attr.db_strvalue = value if strvalue else None
            return attr
        return orig_create(self, key, category, lockstring, value, strvalue)

    from evennia.typeclasses import attributes as attr_module
    from evennia.contrib.rpg.buffs.buff import BuffHandler
    from evennia.server.manager import ServerConfigManager

    orig_from = attr_module.from_pickle
    orig_owner = BuffHandler.owner
    orig_conf = ServerConfigManager.conf
    owners = {}
    configs = {}

    def fast_from(data, db_obj=None):
        if data is None or type(data) in (str, int, float, bool, bytes):
            return data
        return orig_from(data, db_obj=db_obj)

    def fast_owner(self):
        ref = self.ownerref
        if ref in owners:
            obj = owners[ref]
            if obj is not None and obj.pk and obj.dbref == ref:
                return obj
        obj = orig_owner.fget(self)
        if obj is not None:
            owners[ref] = obj
        return obj

    def fast_conf(self, key=None, value=None, delete=False, default=None):
        if not key or value is not None or delete:
            configs.clear()
            return orig_conf(self, key=key, value=value, delete=delete, default=default)
        if key not in configs:
            missing = object()
            configs[key] = orig_conf(self, key=key, default=missing)
            if configs[key] is missing:
                configs[key] = _MISSING_CONFIG
        result = configs[key]
        if result is _MISSING_CONFIG:
            return default() if callable(default) else default
        return result

    ModelAttributeBackend.get = get
    ModelAttributeBackend.do_create_attribute = create
    attr_module.from_pickle = fast_from
    BuffHandler.owner = property(fast_owner)
    ServerConfigManager.conf = fast_conf
    try:
        yield
    finally:
        ModelAttributeBackend.get = orig_get
        ModelAttributeBackend.do_create_attribute = orig_create
        attr_module.from_pickle = orig_from
        BuffHandler.owner = orig_owner
        ServerConfigManager.conf = orig_conf


@contextmanager
def _fast_arena_mode(bot, state):
    """Defer disk writes for this checkpoint's disposable bot and reusable monster.

    Damage, spell selection, chanting and regeneration still run through HOLM.
    All temporary patches are restored even if a fight raises an exception.
    """
    from evennia.typeclasses.attributes import ModelAttributeBackend
    from evennia.utils.dbserialize import to_pickle
    from typeclasses.characters import Character
    from world import spell_chant

    backends = [bot.attributes.backend]
    dirty = {}
    orig_update = ModelAttributeBackend.do_update_attribute
    orig_died = combat.monster_died
    orig_msg = Character.msg
    orig_msg_contents = None
    from typeclasses.rooms import Room
    orig_msg_contents = Room.msg_contents

    def register(obj):
        backend = obj.attributes.backend
        if backend not in backends:
            backends.append(backend)

    state["register"] = register
    state["backends"] = backends

    def deferred_update(self, attr, value, strvalue=False):
        if not strvalue and any(self is b for b in backends):
            packed = to_pickle(value)
            attr.__dict__["db_value"] = packed
            attr.__dict__["db_strvalue"] = None
            dirty[attr.__dict__.get("id", attr.pk)] = attr
            return
        return orig_update(self, attr, value, strvalue)

    def retained_death(char, target, *args, **kwargs):
        mob = state.get("mob")
        if mob is not None and target is mob and char is bot:
            spell_chant.on_monster_death(target)
            combat.stop_combat(char)
            combat.apply_fighter_kill_sustain(char, target, via_spell=bool(kwargs.get("via_spell", False)))
            char.db.kills = int(char.db.kills or 0) + 1
            char.db.xp = int(char.db.xp or 0) + int(target.db.xp or 0)
            return 0, int(target.db.level or 1)
        return orig_died(char, target, *args, **kwargs)

    def quiet_msg(self, *args, **kwargs):
        if self is bot or (state.get("mob") is not None and self is state.get("mob")):
            return None
        return orig_msg(self, *args, **kwargs)

    def quiet_room(self, *args, **kwargs):
        if self.pk and self in state.get("rooms", ()):
            return None
        return orig_msg_contents(self, *args, **kwargs)

    ModelAttributeBackend.do_update_attribute = deferred_update
    combat.monster_died = retained_death
    Character.msg = quiet_msg
    Room.msg_contents = quiet_room
    try:
        yield
    finally:
        ModelAttributeBackend.do_update_attribute = orig_update
        combat.monster_died = orig_died
        Character.msg = orig_msg
        Room.msg_contents = orig_msg_contents
        # These objects are deleted at the end of the checkpoint. Persist only
        # when the caller explicitly asks to retain them (used by tests).
        if state.get("persist") and dirty:
            from evennia.typeclasses.attributes import Attribute
            live = [a for a in dirty.values() if a.pk]
            Attribute.objects.bulk_update(live, ["db_value", "db_strvalue"])


def _prepare_fast_monster(arena, bot, state, room, tier):
    mob = state.get("mob")
    if mob is not None and state.get("first_fight") is False:
        _reset_arena_object(mob, state["baseline_values"])
    if mob is None:
        raise RuntimeError("Fast arena monster was not initialized")
    state["first_fight"] = False

    # Set the fixed starter grade before moving so the construct keeps its
    # standardized HP when the monster movement hook grades starter monsters.
    stats = arena_monster_stats(tier)
    mob.db.fixed_custom_stats = True
    mob.db.level = tier
    mob.db.max_hp = stats["hp"]
    mob.db.hp = stats["hp"]
    if tier in MG.STARTER_HP_RANGES:
        mob.db.starter_hp_grade = [tier, stats["hp"]]
    mob.db.dmg_min = stats["dmg_min"]
    mob.db.dmg_max = stats["dmg_max"]
    mob.db.damage_min = stats["dmg_min"]
    mob.db.damage_max = stats["dmg_max"]
    mob.db.xp = stats["xp"]
    key = "arena construct L%d" % tier
    if mob.key != key:
        mob.key = key
    if mob.location != room:
        mob.location = room
    return mob


def _clear_room_corpses(room) -> None:
    for obj in list(room.contents):
        if getattr(obj.db, "is_corpse", False) or "corpse" in str(obj.key or "").lower():
            try:
                if obj.pk:
                    obj.delete()
            except Exception:
                pass


def average_weapon_bonus_for_level(level: int) -> int:
    """Average baseline weapon damage bonus for a given character level.

    L1 to L11 stay unchanged; from L12 upward weapons scale faster so mid-to-high
    level martial kits benefit meaningfully from upgraded gear.
    """
    lvl = max(1, int(level or 1))
    base = max(1, 1 + lvl // 4)
    if lvl >= 12:
        base += (lvl - 11) // 2
    return base


def spawn_arena_bot(guild: str, level: int, location, race: str = "Human", pool=None):
    """Spawn a test-only arena character (playbot_arena_<guild>) with standard loadout.

    Loadout:
      - Exact race (default Human)
      - Exact guild and level (L5, L10, L15, L20, etc.)
      - Maxed (100%) mastery on all guild abilities unlocked at req <= level
      - Average signature weapon for the level, wielded
      - Zero armor (pure baseline)
    """
    slug = guild_slug(guild)
    if pool is not None and pool.get("bot") is not None:
        bot = pool["bot"]
        if bot.key != "playbot_arena_%s" % slug:
            bot.key = "playbot_arena_%s" % slug
        if bot.location != location:
            bot.location = location
        _reset_arena_object(bot, pool["bot_baseline"])
    else:
        bot = create_object(
            "typeclasses.characters.Character",
            key="playbot_arena_%s" % slug,
            location=location,
        )
        bot.tags.add("arena_bot", category=ARENA_TAG_CATEGORY)
        bot.db.is_arena_bot = True
        if pool is not None:
            pool["bot"] = bot
            pool["bot_baseline"] = _snapshot_arena_object(bot)
    spec = races.find_race(race)
    if spec is None:
        if pool is None:
            bot.delete()
        raise ValueError("Unknown arena race: %s" % race)
    bot.db.race = spec["name"]
    # Use deterministic baseline stats so guild comparisons are repeatable.
    bot.db.stats = {stat: int(spec["stats"][stat]) for stat in races.STATS}

    bot.db.char_class = guild
    bot.db.main_guilds = [guild]
    bot.db.main_guild_levels = {guild: level}
    bot.db.guild_level = level
    bot.db.level = level
    bot.db.max_hp = None
    bot.db.hp = None
    bot.db.max_sp = None
    bot.db.sp = None
    bot.db.posture = "standing"
    bot.db.hunger_pct = 50.0

    P.ensure(bot)
    combat.ensure_player_stats(bot)
    S.ensure_sp(bot)
    races.apply_pools(bot)
    bot.db.hp = int(bot.db.max_hp)
    bot.db.sp = int(bot.db.max_sp)

    unlocked = [ab for ab, req in GM.guild_abilities(guild) if req <= level]
    GM.mark_learned(bot, guild, unlocked)
    mastery = dict(bot.db.mastery or {})
    for ab in unlocked:
        mastery[ab] = 100
    # Ensure core baseline combat passives are trained if present in prestige skills
    for passive in ("attack", "parry", "dodge"):
        if passive in P.SKILLS and passive in unlocked:
            mastery[passive] = 100
    bot.db.mastery = mastery

    # Equip average signature weapon for the guild and level (no armor)
    family = GW.GUILD_WEAPONS.get(guild, "sword")
    w_info = GW.WEAPONS.get(family, GW.WEAPONS["sword"])
    dmg_type, length, tier_names, _plural = w_info
    tier_idx = 0 if level < 10 else (1 if level < 18 else 2)
    if pool is not None and pool.get("weapon") is not None:
        weapon = pool["weapon"]
        _reset_arena_object(weapon, pool["weapon_baseline"])
        if weapon.key != tier_names[tier_idx]:
            weapon.key = tier_names[tier_idx]
        if weapon.location != bot:
            weapon.location = bot
    else:
        weapon = create_object(
            "typeclasses.items.GameItem",
            key=tier_names[tier_idx],
            location=bot,
        )
        weapon.tags.add("arena_weapon", category=ARENA_TAG_CATEGORY)
        if pool is not None:
            pool["weapon"] = weapon
            pool["weapon_baseline"] = _snapshot_arena_object(weapon)
    weapon.db.category = "weapon"
    weapon.db.slot = "weapon"
    weapon.db.weapon_family = family
    weapon.db.weapon_type = family
    weapon.db.damage_type = dmg_type
    weapon.db.length = length
    weapon.db.damage_bonus = average_weapon_bonus_for_level(level)
    weapon.db.stats = {}
    weapon.db.wielded = True
    return bot


def _is_castable(ab: str) -> bool:
    if ab in celestial.PHASE_GATES:
        return bool(celestial.gate_check(ab)[0])
    return True


def select_bot_kit(guild: str, level: int) -> Dict[str, Optional[str]]:
    """Select the guild's best unlocked offensive spell, strike skill, and heal spell."""
    unlocked = [ab for ab, req in GM.guild_abilities(guild) if req <= level]

    atk_spells = [
        ab for ab in unlocked
        if G.ALL_ABILITIES[ab]["kind"] == "spell"
        and G.ALL_ABILITIES[ab].get("style") in ("attack", "drain")
        and ab in S.SPELLS
        and _is_castable(ab)
    ]
    if not atk_spells:
        atk_spells = [
            ab for ab in unlocked
            if G.ALL_ABILITIES[ab]["kind"] == "spell"
            and G.ALL_ABILITIES[ab].get("style") == "aoe"
            and ab in S.SPELLS
            and _is_castable(ab)
        ]
    best_spell = (
        max(
            atk_spells,
            key=lambda ab: (
                S.SPELLS[ab].get("low", 0) + S.SPELLS[ab].get("high", 0),
                S.SPELLS[ab].get("cost", 0),
            ),
        )
        if atk_spells
        else None
    )

    strikes = [
        ab for ab in unlocked
        if G.ALL_ABILITIES[ab]["kind"] == "skill"
        and G.ALL_ABILITIES[ab].get("style") == "strike"
    ]
    best_strike = (
        max(strikes, key=lambda ab: float(G.ALL_ABILITIES[ab].get("power", 1.5)))
        if strikes
        else None
    )

    heals = [
        ab for ab in unlocked
        if G.ALL_ABILITIES[ab]["kind"] == "spell"
        and G.ALL_ABILITIES[ab].get("style") == "heal"
        and ab in S.SPELLS
        and _is_castable(ab)
    ]
    best_heal = (
        max(
            heals,
            key=lambda ab: (
                S.SPELLS[ab].get("low", 0) + S.SPELLS[ab].get("high", 0),
                S.SPELLS[ab].get("cost", 0),
            ),
        )
        if heals
        else None
    )

    return {
        "spell": best_spell,
        "strike": best_strike,
        "heal": best_heal,
        "has_quick_chant": "quick chant" in unlocked,
    }


def _clear_chants(char) -> None:
    for st in list(SC.ACTIVE.values()):
        if getattr(st, "caster", None) is char:
            SC._clear(st)


def _needs_retreat(char, uses_sp: bool, hp_thresh: float = 0.35, sp_thresh: float = 0.20) -> bool:
    max_hp = max(1, int(char.db.max_hp or 1))
    hp = int(char.db.hp or 0)
    if hp <= 0:
        return False
    if (hp / float(max_hp)) < hp_thresh:
        return True
    if uses_sp:
        max_sp = max(1, int(char.db.max_sp or 1))
        sp = int(char.db.sp or 0)
        if (sp / float(max_sp)) < sp_thresh:
            return True
    return False


def _rest_in_alcove(char, rest_room, uses_sp: bool, clock: float, account=None) -> Tuple[float, float]:
    """Move to Safe Rest Room, rest or meditate until HP and SP reach >= 95%, return (new_clock, secs)."""
    _clear_chants(char)
    combat.stop_combat(char)
    char.location = rest_room
    char.db.posture = "meditating" if uses_sp else "resting"
    char.ndb.last_combat_time = None

    max_hp = max(1, int(char.db.max_hp or 1))
    max_sp = max(1, int(char.db.max_sp or 1))
    target_hp = int(max_hp * 0.95)
    target_sp = int(max_sp * 0.95) if uses_sp else 0

    elapsed = 0.0
    ticks = 0
    while ticks < 80:
        hp_ok = int(char.db.hp or 0) >= target_hp
        sp_ok = (not uses_sp) or (int(char.db.sp or 0) >= target_sp)
        if hp_ok and sp_ok:
            break
        ticks += 1
        elapsed += float(combat.REGEN_TICK_SECONDS)
        if account is not None and not sp_ok:
            account["sp_rest_secs"] += float(combat.REGEN_TICK_SECONDS)
        now = clock + elapsed
        combat._regen_one(char, now)
        if uses_sp:
            S.regen_sp_one(char, now=now)

    char.db.posture = "standing"
    return clock + elapsed, elapsed


def _fight_one_monster(
    char,
    mob,
    tier_room,
    rest_room,
    kit: Dict[str, Optional[str]],
    clock: float,
    round_cap: int = 40,
    max_bounces: int = 5,
) -> Dict[str, object]:
    """Fight one arena construct with retreat-and-regen bounces until kill, death, or wall."""
    spell = kit["spell"]
    strike = kit["strike"]
    heal = kit["heal"]
    uses_sp = bool(spell)
    settings = combat.settings(char)

    rounds = 0
    combat_secs = 0.0
    rest_secs = 0.0
    account = {"sp_rest_secs": 0.0}
    retreats = 0
    bounces = 0
    died = False
    wall_reason = None

    if char.location != tier_room:
        char.location = tier_room
    if char.db.posture != "standing":
        char.db.posture = "standing"

    while int(mob.db.hp or 0) > 0:
        if rounds >= round_cap:
            wall_reason = "round_cap"
            break
        if _needs_retreat(char, uses_sp):
            if bounces >= max_bounces:
                wall_reason = "bounce_cap"
                break
            bounces += 1
            retreats += 1
            clock, waited = _rest_in_alcove(char, rest_room, uses_sp, clock, account=account)
            rest_secs += waited
            char.location = tier_room
            char.db.posture = "standing"

        rounds += 1
        combat_secs += float(combat.ROUND_SECONDS)
        clock += float(combat.ROUND_SECONDS)
        char.ndb.last_combat_time = clock

        # 1. Player action (chant continuation, heal, offensive spell, strike, or melee)
        st = SC.before_combat_round(char)
        if st is not None:
            SC.after_combat_round(char, st)
        else:
            acted = False
            max_hp = max(1, int(char.db.max_hp or 1))
            if (
                heal
                and (int(char.db.hp or 0) / float(max_hp)) < 0.48
                and int(char.db.sp or 0) >= P.spell_cost(char, heal, S.SPELLS[heal]["cost"])
            ):
                S.cast(char, "%s %s" % (heal, char.key))
                st2 = SC.before_combat_round(char)
                if st2 is not None:
                    SC.after_combat_round(char, st2)
                acted = True

            if not acted and spell and int(char.db.sp or 0) >= P.spell_cost(char, spell, S.SPELLS[spell]["cost"]):
                S.cast(char, "%s %s" % (spell, mob.key))
                st2 = SC.before_combat_round(char)
                if st2 is not None:
                    SC.after_combat_round(char, st2)
                acted = True

            if not acted and strike:
                m = P.mastery(char, strike)
                bp = float(G.ALL_ABILITIES[strike].get("power", 1.5))
                cmd_prestige._special_strike(
                    char,
                    mob,
                    strike,
                    bp + 1.0 * m / 100.0,
                    0.12 + 0.18 * m / 100.0,
                    False,
                )
                acted = True

            if not acted:
                combat._player_attacks(char, mob, settings)

        # 2. Monster counter-attack if still alive
        if int(mob.db.hp or 0) > 0:
            combat._monster_attacks(char, mob, settings)

        if int(char.db.hp or 0) <= 0:
            died = True
            wall_reason = "death"
            break

    _clear_chants(char)
    combat.stop_combat(char)

    # Post-fight recovery check before next pull
    if not died and int(mob.db.hp or 0) <= 0 and _needs_retreat(char, uses_sp):
        retreats += 1
        clock, waited = _rest_in_alcove(char, rest_room, uses_sp, clock, account=account)
        rest_secs += waited
        char.location = tier_room

    return {
        "won": (not died) and int(mob.db.hp or 0) <= 0,
        "died": died,
        "rounds": rounds,
        "combat_secs": combat_secs,
        "rest_secs": rest_secs,
        "sp_rest_secs": account["sp_rest_secs"],
        "retreats": retreats,
        "wall_reason": wall_reason,
        "clock": clock,
    }


def run_guild_checkpoint(
    arena: Dict[str, object],
    guild: str,
    checkpoint_level: int,
    race: str = "Human",
    max_tier: Optional[int] = None,
    kills_per_tier: int = 3,
    round_cap: int = 40,
    max_bounces: int = 5,
    seed: int = 42,
    start_tier: Optional[int] = None,
    fast: bool = False,
) -> Dict[str, object]:
    """Run one guild at one checkpoint level upward through the arena corridor."""
    rng_state = random.getstate()
    random.seed(seed + checkpoint_level * 100 + sum(ord(ch) for ch in guild))
    max_t = min(int(arena["max_level"]), int(max_tier or arena["max_level"]))
    from contextlib import ExitStack
    pool = arena.get("_pool") if fast else None
    owns_pool = fast and pool is None
    if owns_pool:
        pool = {}
    visibility = ExitStack()
    if owns_pool:
        visibility.enter_context(_arena_attribute_visibility())
    try:
        bot = spawn_arena_bot(guild, checkpoint_level, arena["entry"], race=race, pool=pool)
        race_exp_mult = round(float(races.exp_multiplier(bot)), 4)
        kit = select_bot_kit(guild, checkpoint_level)
    except Exception:
        if pool is not None:
            _delete_arena_pool(pool)
        visibility.close()
        raise
    stack = ExitStack()
    fast_state = {"rooms": set(arena["tiers"].values()) | set(arena["rest_rooms"].values())}
    if fast:
        if pool.get("mob") is None:
            mob = spawn_arena_monster(arena["entry"], max(1, int(start_tier or 1)))
            pool["mob"] = mob
            pool["mob_baseline"] = _snapshot_arena_object(mob)
            pool["mob_used"] = False
        fast_state["mob"] = pool["mob"]
        fast_state["baseline_values"] = pool["mob_baseline"]
        fast_state["first_fight"] = not pool["mob_used"]
        stack.enter_context(_fast_arena_mode(bot, fast_state))
        for item in bot.contents:
            fast_state["register"](item)
    first_tier = max(1, int(start_tier or 1))

    clock = 1_000_000.0
    highest_cleared = 0
    total_kills = 0
    total_rounds = 0
    total_combat_secs = 0.0
    total_rest_secs = 0.0
    total_xp = 0
    total_retreats = 0
    deaths = 0
    wall_reason = "cleared_cap"

    same_lvl_metrics = None
    total_sp_rest = 0.0
    total_won_rounds = 0
    tier_results = []

    try:
        for tier in range(first_tier, max_t + 1):
            tier_room = arena["tiers"][tier]
            rest_room = arena["rest_rooms"][tier]
            tier_kills = 0
            tier_rounds = 0
            tier_combat_secs = 0.0
            tier_rest_secs = 0.0
            tier_xp = 0
            tier_sp_rest = 0.0
            tier_won_rounds = 0
            tier_failed = False

            tier_target_kills = 1 if tier < max(1, checkpoint_level - 2) else kills_per_tier
            mob = None
            try:
                for _ in range(tier_target_kills):
                    mob = (_prepare_fast_monster(arena, bot, fast_state, tier_room, tier) if fast else reset_arena_monster(mob, tier_room, tier))
                    mob_xp = int(mob.db.xp or 0)
                    res = _fight_one_monster(
                        bot,
                        mob,
                        tier_room,
                        rest_room,
                        kit,
                        clock,
                        round_cap=round_cap,
                        max_bounces=max_bounces,
                    )
                    clock = float(res["clock"])

                    tier_rounds += int(res["rounds"])
                    tier_combat_secs += float(res["combat_secs"])
                    tier_rest_secs += float(res["rest_secs"])
                    tier_sp_rest += float(res["sp_rest_secs"])
                    total_retreats += int(res["retreats"])

                    if res["won"]:
                        tier_kills += 1
                        tier_won_rounds += int(res["rounds"])
                        tier_xp += mob_xp
                    else:
                        if res["died"]:
                            deaths += 1
                        wall_reason = str(res["wall_reason"] or "stalled")
                        tier_failed = True
                        break
            finally:
                try:
                    if not fast and mob is not None and mob.pk:
                        mob.delete()
                except Exception:
                    pass
                if not fast:
                    _clear_room_corpses(tier_room)

            total_sp_rest += tier_sp_rest
            total_won_rounds += tier_won_rounds
            total_kills += tier_kills
            total_rounds += tier_rounds
            total_combat_secs += tier_combat_secs
            total_rest_secs += tier_rest_secs
            total_xp += tier_xp

            t_all = max(1.0, tier_combat_secs + tier_rest_secs)
            tier_results.append({
                "tier": tier,
                "kills": tier_kills,
                "cleared": not tier_failed,
                "combat_secs": tier_combat_secs,
                "rest_secs": tier_rest_secs,
                "sp_rest_secs": tier_sp_rest,
                "xp": tier_xp,
                "rounds": tier_rounds,
                "kpm": round(60.0 * tier_kills / t_all, 2),
                "xp_per_min": round(60.0 * tier_xp / t_all, 1),
            })

            if tier == checkpoint_level and tier_kills > 0 and (not fast or not tier_failed):
                t_elapsed = max(1.0, tier_combat_secs + tier_rest_secs)
                same_lvl_metrics = {
                    "kills": tier_kills,
                    "avg_rounds": (tier_won_rounds if fast else tier_rounds) / float(tier_kills),
                    "kpm": 60.0 * tier_kills / t_elapsed,
                    "xp_per_min": 60.0 * tier_xp / t_elapsed,
                    "downtime_pct": 100.0 * tier_rest_secs / t_elapsed,
                    "sp_downtime_pct": 100.0 * tier_sp_rest / t_elapsed,
                }

            if tier_failed:
                break
            highest_cleared = tier
    finally:
        stack.close()
        random.setstate(rng_state)
        _clear_chants(bot)
        combat.stop_combat(bot)
        if fast:
            pool["mob_used"] = not fast_state.get("first_fight", True)
        if not fast:
            try:
                for item in list(bot.contents):
                    if item.pk:
                        item.delete()
                if bot.pk:
                    bot.delete()
            except Exception:
                pass
        elif owns_pool:
            _delete_arena_pool(pool)
        visibility.close()

    total_elapsed = max(1.0, total_combat_secs + total_rest_secs)
    if same_lvl_metrics is not None:
        avg_rounds = same_lvl_metrics["avg_rounds"]
        kpm = same_lvl_metrics["kpm"]
        xp_per_min = same_lvl_metrics["xp_per_min"]
        downtime_pct = same_lvl_metrics["downtime_pct"]
    else:
        avg_rounds = (total_rounds / float(total_kills)) if total_kills else 0.0
        kpm = 60.0 * total_kills / total_elapsed
        xp_per_min = 60.0 * total_xp / total_elapsed
        downtime_pct = 100.0 * total_rest_secs / total_elapsed

    sp_downtime_pct = (
        same_lvl_metrics["sp_downtime_pct"] if fast and same_lvl_metrics is not None
        else 100.0 * total_sp_rest / total_elapsed
    )

    if fast:
        avg_rounds = total_won_rounds / float(total_kills) if total_kills else 0.0
        kpm = 60.0 * total_kills / total_elapsed
        xp_per_min = 60.0 * total_xp / total_elapsed
        downtime_pct = 100.0 * total_rest_secs / total_elapsed
        sp_downtime_pct = 100.0 * total_sp_rest / total_elapsed

    return {
        "race": race,
        "guild": guild,
        "role": GUILD_ROLE_GROUP.get(guild, "other"),
        "checkpoint": checkpoint_level,
        "primary_kit": kit["spell"] or kit["strike"] or "melee",
        "heal_spell": kit["heal"],
        "has_quick_chant": kit["has_quick_chant"],
        "highest_tier_cleared": highest_cleared,
        "avg_rounds_per_kill": round(avg_rounds, 2),
        "kills_per_minute": round(kpm, 2),
        "race_exp_multiplier": race_exp_mult,
        "xp_per_minute": round(xp_per_min, 1),
        "effective_xp_per_minute": round(xp_per_min * race_exp_mult, 1),
        "sp_downtime_pct": round(sp_downtime_pct if fast else downtime_pct, 1),
        "rest_downtime_pct": round(downtime_pct, 1),
        "start_tier": first_tier,
        "total_xp": total_xp,
        "total_combat_secs": total_combat_secs,
        "total_rest_secs": total_rest_secs,
        "total_sp_rest_secs": total_sp_rest,
        "overall_kills_per_minute": round(60.0 * total_kills / total_elapsed, 2),
        "overall_xp_per_minute": round(60.0 * total_xp / total_elapsed, 1),
        "overall_effective_xp_per_minute": round((60.0 * total_xp / total_elapsed) * race_exp_mult, 1),
        "overall_sp_downtime_pct": round(100.0 * total_sp_rest / total_elapsed, 1),
        "metrics_tier": checkpoint_level if same_lvl_metrics is not None and not fast else None,
        "same_level_metrics": same_lvl_metrics,
        "tier_results": tier_results,
        "deaths": deaths,
        "retreats": total_retreats,
        "total_kills": total_kills,
        "wall_reason": wall_reason,
    }


def _delete_arena_object(obj):
    """Delete a disposable benchmark object, batching its attribute removal."""
    if obj is None or not obj.pk:
        return
    from evennia.typeclasses.attributes import Attribute
    attrs = list(obj.attributes.all())
    if attrs:
        Attribute.objects.filter(pk__in=[a.pk for a in attrs]).delete()
    obj.attributes.backend.reset_cache()
    for child in list(obj.contents):
        _delete_arena_object(child)
    if obj.pk:
        obj.delete()


def _delete_arena_pool(pool):
    for key in ("weapon", "mob", "bot"):
        obj = pool.pop(key, None)
        if obj is not None and obj.pk:
            _delete_arena_object(obj)
    pool.clear()


def run_race_benchmark(
    race: str = "Human",
    guilds: Optional[Sequence[str]] = None,
    checkpoints: Sequence[int] = DEFAULT_CHECKPOINTS,
    max_tier: int = DEFAULT_MAX_LEVEL,
    kills_per_tier: int = 3,
    round_cap: int = 40,
    max_bounces: int = 5,
    seed: int = 42,
    fast: bool = False,
) -> List[Dict[str, object]]:
    """Build a fresh arena, run all guilds across all checkpoints, clean up, and return rows."""
    target_guilds = list(guilds or G.PLAYABLE_GUILDS)
    arena = build_arena_corridor(max_level=max_tier)
    from contextlib import ExitStack
    pool_stack = ExitStack()
    if fast:
        arena["_pool"] = {}
        pool_stack.enter_context(_arena_attribute_visibility())
    rows = []
    try:
        for cp in checkpoints:
            for g in target_guilds:
                row = run_guild_checkpoint(
                    arena,
                    g,
                    int(cp),
                    race=race,
                    max_tier=max_tier,
                    kills_per_tier=kills_per_tier,
                    round_cap=round_cap,
                    max_bounces=max_bounces,
                    seed=seed,
                    start_tier=max(1, int(cp) - 3) if fast else 1,
                    fast=fast,
                )
                rows.append(row)
    finally:
        try:
            if fast:
                _delete_arena_pool(arena["_pool"])
        finally:
            pool_stack.close()
            cleanup_arena(arena)
    return rows


def format_checkpoint_table(rows: Sequence[Dict[str, object]], checkpoint: int) -> str:
    """Format a Markdown table for one checkpoint level sorted by XP/min descending."""
    sub = [r for r in rows if int(r["checkpoint"]) == int(checkpoint)]
    sub.sort(key=lambda r: (float(r["xp_per_minute"]), r["highest_tier_cleared"], r["kills_per_minute"]), reverse=True)
    lines = [
        "### Level %d Checkpoint" % checkpoint,
        "",
        "| Guild | Role | Primary Kit | Max Tier | Avg Rds/Kill | KPM (incl. regen) | XP/min | Eff. XP/min | SP Downtime % | Deaths | Wall |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for r in sub:
        eff_xpm = r.get("effective_xp_per_minute", r["xp_per_minute"])
        lines.append(
            "| %s | %s | %s | L%d | %.2f | %.2f | %s | %s | %.1f%% | %d | %s |"
            % (
                r["guild"],
                r["role"],
                r["primary_kit"],
                r["highest_tier_cleared"],
                r["avg_rounds_per_kill"],
                r["kills_per_minute"],
                r["xp_per_minute"],
                eff_xpm,
                r["sp_downtime_pct"],
                r["deaths"],
                r["wall_reason"],
            )
        )
    return "\n".join(lines)

