"""
HOLM Hidden Equipment-Boss Lairs (5 tiers, 50,000 XP to 20,000,000 XP).

Five hidden, non-grid raid lairs tucked behind secret passages, puzzles,
and tough guard gauntlets outside Gnosis:
  1. Tier 1 (50,000 XP, L18-20, 2-3 players):
     The Sunken Vault of the Iron Warden -> Iron Warden Vaelor
  2. Tier 2 (250,000 XP, L22-25, 3-4 players):
     The Whispering Ossuary -> Arch-Lich Malakor
  3. Tier 3 (1,500,000 XP, L28-32, 4-5 players):
     The Molten Forge of Surtur -> Ignis the World-Forger
  4. Tier 4 (6,000,000 XP, L35-40, 5 players):
     The Astral Spire of the Mind-Eater -> Xylaroth, Sovereign of Echoes
  5. Tier 5 (20,000,000 XP, L50+, 15+ maxed players or 10 Dragons):
     The Five-Fold Sanctum of Tiamat -> Tiamat, Queen of Chromatic Chaos

Built on Evennia native DefaultExit, DefaultScript, and prototypes.spawner.
No em dashes or en dashes. Gold-only currency. Plain uncolored flavor text;
color reserved strictly for boss warnings, telegraphs, and rare loot.
"""

from __future__ import annotations

import random
import time
from collections import deque
from typing import Any

from evennia.objects.objects import DefaultExit
from evennia.prototypes import spawner
from evennia.scripts.scripts import DefaultScript
from evennia.utils.create import create_object, create_script
from evennia.utils.search import search_object_by_tag

from world import raid_mechanics as RM

ROOM_TAG_CAT = "boss_lair_room"
EXIT_TAG_CAT = "boss_lair_exit"
MOB_TAG_CAT = "boss_lair_mob"
LAIR_TAG_CAT = "boss_lair_id"
ITEM_TAG_CAT = "boss_lair_item"
RESPAWN_SCRIPT_KEY = "boss_lair_respawner"

GUARD_RESPAWN_SECONDS = 240    # 4 minutes
BOSS_RESPAWN_SECONDS = 1800    # 30 minutes


# ---------------------------------------------------------------------------
# 1. Secret Passage & Guard-Sealed Exit Typeclasses (Evennia Native DefaultExit)
# ---------------------------------------------------------------------------

class SecretLairExit(DefaultExit):
    """
    Hidden exit that stays invisible in room exit lists and untraversable
    until discovered via search, examine clue, or lever pull.
    Optionally requires a fire ward to cross (Surtur's lava tube).
    """

    def at_object_creation(self):
        super().at_object_creation()
        self.db.is_secret_exit = True
        self.db.discovered = False
        self.db.discovery_method = "search"
        self.db.requires_fire_ward = False
        self.locks.add("view:false();traverse:false()")

    def reveal(self, actor=None, announce: bool = True) -> bool:
        already = bool(self.db.discovered)
        self.db.discovered = True
        self.locks.add("view:all();traverse:all()")
        if announce and not already:
            msg = str(
                self.db.discovery_msg
                or f"A hidden passage ({self.key}) grinds open."
            )
            if self.location and hasattr(self.location, "msg_contents"):
                self.location.msg_contents(msg)
            elif actor and hasattr(actor, "msg"):
                actor.msg(msg)
        return not already

    def conceal(self) -> None:
        self.db.discovered = False
        self.locks.add("view:false();traverse:false()")

    def at_traverse(self, traversing_object, target_location, **kwargs):
        if not bool(self.db.discovered):
            if hasattr(traversing_object, "msg"):
                traversing_object.msg("You find no clear way through there.")
            return
        if bool(self.db.requires_fire_ward) and not getattr(traversing_object.db, "is_monster", False):
            if not RM.has_fire_ward(traversing_object):
                if hasattr(traversing_object, "msg"):
                    traversing_object.msg(
                        "|rWhite-hot air blasts out of the lava tube! "
                        "You need a fire ward or Abjurer ward to cross.|n"
                    )
                hp = getattr(traversing_object.db, "hp", None)
                if hp is not None and int(hp) > 1:
                    dmg = min(25, int(hp) - 1)
                    traversing_object.db.hp = int(hp) - dmg
                    if hasattr(traversing_object, "msg"):
                        traversing_object.msg(f"The heat blisters your skin (-{dmg} HP) and drives you back.")
                return
        super().at_traverse(traversing_object, target_location, **kwargs)


class GuardSealedExit(DefaultExit):
    """
    Boss sanctum gate that remains sealed while any of the lair's named
    guards are still alive, giving crisp deadpan feedback naming the
    surviving seal-holders.
    """

    def at_object_creation(self):
        super().at_object_creation()
        self.db.is_guard_gate = True
        self.db.lair_id = ""
        self.db.required_guard_ids = []
        self.db.seal_broken = False

    def living_guards(self) -> list[Any]:
        lair_id = str(self.db.lair_id or "")
        req_ids = list(self.db.required_guard_ids or [])
        return get_living_guards_for_lair(lair_id, req_ids)

    def is_unsealed(self) -> bool:
        return len(self.living_guards()) == 0

    def at_traverse(self, traversing_object, target_location, **kwargs):
        if getattr(traversing_object.db, "is_monster", False):
            return super().at_traverse(traversing_object, target_location, **kwargs)
        alive = self.living_guards()
        if alive:
            names = [str(g.key) for g in alive]
            count = len(names)
            noun = "seal" if count == 1 else "seals"
            verb = "holds" if count == 1 else "hold"
            msg = (
                f"|YThe sanctum gate refuses to budge. {count} {noun} still {verb}: "
                f"{', '.join(names)}.|n"
            )
            if hasattr(traversing_object, "msg"):
                traversing_object.msg(msg)
            return
        if not bool(self.db.seal_broken):
            self.db.seal_broken = True
            if self.location and hasattr(self.location, "msg_contents"):
                self.location.msg_contents(
                    "|cWith the last guard fallen, the sanctum seal shatters and the gate swings open.|n"
                )
        super().at_traverse(traversing_object, target_location, **kwargs)


def discover_secret_passage(room, actor=None, method: str = "search") -> tuple[bool, str]:
    """
    Search, examine, or pull a lever in a room to reveal any matching
    SecretLairExit. Returns (found_bool, feedback_message).
    """
    if room is None:
        return False, "There is nothing here to search."
    method = str(method or "search").strip().lower()
    revealed = []
    already_open = []
    needs_lever = []
    for ex in getattr(room, "exits", []) or []:
        if not getattr(ex.db, "is_secret_exit", False):
            continue
        req = str(getattr(ex.db, "discovery_method", "search") or "search").lower()
        if bool(getattr(ex.db, "discovered", False)):
            already_open.append(ex)
            continue
        if req == "lever" and method == "search":
            needs_lever.append(ex)
            continue
        if req in (method, "any") or method in ("search", "examine", "lever"):
            ex.reveal(actor=actor, announce=True)
            revealed.append(ex)
    if revealed:
        keys = ", ".join(ex.key for ex in revealed)
        return True, f"You uncover a hidden passage: {keys}."
    if needs_lever:
        clue = str(getattr(needs_lever[0].db, "clue_msg", "") or "You spot a concealed stone lever waiting to be pulled.")
        return True, clue
    if already_open:
        keys = ", ".join(ex.key for ex in already_open)
        return False, f"The hidden passage ({keys}) is already open."
    return False, "You search the masonry and find nothing unusual."


def get_living_guards_for_lair(lair_id: str, required_guard_ids: list[str] | None = None) -> list[Any]:
    """Return all living guard Monster objects currently guarding the given lair."""
    if required_guard_ids is None:
        spec = LAIRS.get(lair_id)
        required_guard_ids = list(spec["guard_mob_ids"]) if spec else []
    alive = []
    for gid in required_guard_ids:
        matches = search_object_by_tag(gid, category=MOB_TAG_CAT)
        for mob in matches:
            if getattr(mob.db, "lair_id", None) != lair_id:
                continue
            if mob.location is None:
                continue
            hp = int(getattr(mob.db, "hp", 0) or 0)
            if hp > 0:
                alive.append(mob)
    return alive


# ---------------------------------------------------------------------------
# 2. Iconic Equipment & Raid Boss Loot Table (Gold-Only, GameItem Prototypes)
# ---------------------------------------------------------------------------

LAIR_ITEMS: dict[str, dict[str, Any]] = {
    # Tier 1: Iron Warden Vaelor (50,000 XP)
    "vaelors_sundered_bulwark": {
        "key": "Vaelor's Sundered Bulwark",
        "aliases": ["bulwark", "shield", "vaelor shield"],
        "rarity": "rare",
        "attrs": {
            "category": "armor",
            "slot": "held",
            "ac": 14,
            "stat_bonuses": {"con": 3, "str": 2},
            "weight": 5.5,
            "value": 4500,
            "material": "drowned vault-iron",
            "glow": "A dull silver ward hums along the shield boss.",
            "desc": "A heavy tower shield scarred by centuries of floodwater and axe blows.",
            "rarity": "rare",
        },
    },
    "iron_wardens_greaves": {
        "key": "Iron Warden's Greaves",
        "aliases": ["greaves", "warden greaves"],
        "rarity": "rare",
        "attrs": {
            "category": "armor",
            "slot": "legs",
            "ac": 12,
            "stat_bonuses": {"con": 2, "str": 2},
            "weight": 4.2,
            "value": 3800,
            "material": "riveted bog-steel",
            "desc": "Thick articulated leg plates stamped with the vault's drowned sigil.",
            "rarity": "rare",
        },
    },
    "signet_of_the_flooded_vault": {
        "key": "Signet of the Flooded Vault",
        "aliases": ["signet", "vault ring", "ring"],
        "rarity": "rare",
        "attrs": {
            "category": "armor",
            "slot": "finger",
            "ac": 4,
            "stat_bonuses": {"con": 2, "wis": 2},
            "weight": 0.1,
            "value": 3200,
            "material": "tarnished silver",
            "desc": "A heavy seal ring once used to lock the fen sluice gates.",
            "rarity": "rare",
        },
    },

    # Tier 2: Arch-Lich Malakor (250,000 XP)
    "phylactery_of_endless_winter": {
        "key": "Phylactery of Endless Winter",
        "aliases": ["phylactery", "winter amulet", "amulet"],
        "rarity": "epic",
        "attrs": {
            "category": "armor",
            "slot": "amulet",
            "ac": 8,
            "stat_bonuses": {"int": 5, "wis": 4},
            "spell_power": 18,
            "weight": 0.4,
            "value": 16000,
            "material": "rime-etched silver",
            "glow": "Pale frost curls silently off the clasp.",
            "desc": "An emptied lich-vessel whose cold resonance still sharpens spellcraft.",
            "rarity": "epic",
        },
    },
    "malakors_frostbone_staff": {
        "key": "Malakor's Frostbone Staff",
        "aliases": ["frostbone staff", "staff", "malakor staff"],
        "rarity": "epic",
        "attrs": {
            "category": "weapon",
            "slot": "weapon",
            "weapon_type": "staff",
            "length": "1.8 m",
            "damage_min": 24,
            "damage_max": 38,
            "stat_bonuses": {"int": 6, "wis": 3},
            "spell_power": 24,
            "weight": 2.4,
            "value": 21000,
            "material": "carved frostbone",
            "glow": "Blue chill gathers around the crooked rib-crown.",
            "desc": "A tall staff bound in grave-iron wire and crowned with hoarfrost.",
            "rarity": "epic",
        },
    },
    "shroud_of_the_whispering_ossuary": {
        "key": "Shroud of the Whispering Ossuary",
        "aliases": ["shroud", "ossuary cloak", "cloak"],
        "rarity": "epic",
        "attrs": {
            "category": "armor",
            "slot": "cloak",
            "ac": 13,
            "stat_bonuses": {"wis": 4, "dex": 3},
            "weight": 1.3,
            "value": 14500,
            "material": "ash-woven linen",
            "desc": "A dry burial mantle that drinks cold drafts and muffles footsteps.",
            "rarity": "epic",
        },
    },

    # Tier 3: Ignis the World-Forger (1,500,000 XP)
    "world_forgers_slaghammer": {
        "key": "World-Forger's Slaghammer",
        "aliases": ["slaghammer", "hammer", "ignis hammer"],
        "rarity": "epic",
        "attrs": {
            "category": "weapon",
            "slot": "weapon",
            "weapon_type": "blunt",
            "length": "1.4 m",
            "damage_min": 42,
            "damage_max": 66,
            "stat_bonuses": {"str": 8, "con": 5},
            "weight": 7.8,
            "value": 68000,
            "material": "quenched obsidian-iron",
            "glow": "Ember veins pulse deep inside the hammer head.",
            "desc": "A massive forge maul still radiating the furnace heat of Surtur's anvil.",
            "rarity": "epic",
        },
    },
    "cinderplate_gauntlets_of_surtur": {
        "key": "Cinderplate Gauntlets of Surtur",
        "aliases": ["cinderplate gauntlets", "gauntlets", "surtur gauntlets"],
        "rarity": "epic",
        "attrs": {
            "category": "armor",
            "slot": "hands",
            "ac": 18,
            "stat_bonuses": {"str": 6, "con": 4},
            "fire_ward": True,
            "weight": 2.6,
            "value": 52000,
            "material": "cinder-tempered steel",
            "glow": "Heat shimmer dances across the knuckle plates.",
            "desc": "Heavy forge gauntlets lined with fireproof salamander hide.",
            "rarity": "epic",
        },
    },
    "emberheart_band": {
        "key": "Emberheart Band",
        "aliases": ["emberheart", "ember ring", "band"],
        "rarity": "epic",
        "attrs": {
            "category": "armor",
            "slot": "finger",
            "ac": 7,
            "stat_bonuses": {"con": 5, "int": 4},
            "fire_ward": True,
            "weight": 0.1,
            "value": 44000,
            "material": "volcanic gold",
            "desc": "A warm band set with a captive coal that shields the wearer from fire.",
            "rarity": "epic",
        },
    },

    # Tier 4: Xylaroth, Sovereign of Echoes (6,000,000 XP)
    "crown_of_fractured_echoes": {
        "key": "Crown of Fractured Echoes",
        "aliases": ["echo crown", "fractured crown", "crown"],
        "rarity": "legendary",
        "attrs": {
            "category": "armor",
            "slot": "head",
            "ac": 19,
            "stat_bonuses": {"int": 10, "wis": 8},
            "spell_power": 45,
            "weight": 0.9,
            "value": 165000,
            "material": "star-glass and platinum",
            "glow": "Faint harmonic rings orbit the broken tines.",
            "desc": "A jagged astral circlet that amplifies focus and dampens mental assault.",
            "rarity": "legendary",
        },
    },
    "astral_mantle_of_the_void": {
        "key": "Astral Mantle of the Void",
        "aliases": ["astral mantle", "void cloak", "mantle"],
        "rarity": "legendary",
        "attrs": {
            "category": "armor",
            "slot": "cloak",
            "ac": 21,
            "stat_bonuses": {"wis": 9, "dex": 6, "int": 6},
            "weight": 1.1,
            "value": 150000,
            "material": "woven starlight silk",
            "glow": "Tiny points of pale starlight drift across its hem.",
            "desc": "A weightless cloak cut from the boundary of the Astral Spire.",
            "rarity": "legendary",
        },
    },
    "mind_eaters_focusing_rod": {
        "key": "Mind-Eater's Focusing Rod",
        "aliases": ["focusing rod", "rod", "xylaroth rod"],
        "rarity": "legendary",
        "attrs": {
            "category": "weapon",
            "slot": "weapon",
            "weapon_type": "wand",
            "length": "0.7 m",
            "damage_min": 50,
            "damage_max": 78,
            "stat_bonuses": {"int": 11, "wis": 7},
            "spell_power": 55,
            "weight": 1.0,
            "value": 190000,
            "material": "void-etched quartz",
            "glow": "Violet arcs snap between the twin tuning prongs.",
            "desc": "A crystalline rod that channels raw spell energy with brutal precision.",
            "rarity": "legendary",
        },
    },

    # Tier 5: Tiamat, Queen of Chromatic Chaos (20,000,000 XP)
    "leggings_of_tiamat": {
        "key": "Leggings of Tiamat",
        "aliases": ["leggings", "tiamat leggings", "leggings of tiamat"],
        "rarity": "legendary",
        "attrs": {
            "category": "armor",
            "slot": "legs",
            "ac": 28,
            "stat_bonuses": {"str": 10, "con": 10, "dex": 8},
            "chromatic_resist": True,
            "fire_ward": True,
            "weight": 3.8,
            "value": 500000,
            "material": "five-fold chromatic dragonscale",
            "glow": "Scales of crimson, cobalt, emerald, onyx, and frost shift in the light.",
            "desc": "Legendary greaves stitched from the shed scales of all five chromatic flights.",
            "rarity": "legendary",
        },
    },
    "crown_of_five_breaths": {
        "key": "Crown of Five Breaths",
        "aliases": ["crown of five breaths", "five breaths", "tiamat crown"],
        "rarity": "legendary",
        "attrs": {
            "category": "armor",
            "slot": "head",
            "ac": 24,
            "stat_bonuses": {"int": 12, "wis": 12, "con": 8},
            "spell_power": 75,
            "chromatic_resist": True,
            "weight": 1.4,
            "value": 550000,
            "material": "chromatic dragon-horn and gold",
            "glow": "Five gemmed crests burn with alternating elemental fire.",
            "desc": "A sovereign helm set with five wyrm-gems that temper every breath weapon.",
            "rarity": "legendary",
        },
    },
    "scaleplate_of_the_wyrm_queen": {
        "key": "Scaleplate of the Wyrm Queen",
        "aliases": ["scaleplate", "wyrm queen armor", "tiamat scaleplate"],
        "rarity": "legendary",
        "attrs": {
            "category": "armor",
            "slot": "torso",
            "ac": 42,
            "stat_bonuses": {"str": 12, "con": 14, "wis": 6},
            "chromatic_resist": True,
            "fire_ward": True,
            "weight": 9.5,
            "value": 750000,
            "material": "interlocking wyrm-queen scales",
            "glow": "Iridescent dragon-scales ripple with five-colored radiance.",
            "desc": "The pinnacle breastplate of the Five-Fold Sanctum, near impervious to blade and breath.",
            "rarity": "legendary",
        },
    },
    "claw_of_chromatic_ruin": {
        "key": "Claw of Chromatic Ruin",
        "aliases": ["chromatic claw", "claw", "tiamat weapon"],
        "rarity": "legendary",
        "attrs": {
            "category": "weapon",
            "slot": "weapon",
            "weapon_type": "blade",
            "length": "1.3 m",
            "damage_min": 75,
            "damage_max": 115,
            "stat_bonuses": {"str": 12, "dex": 10},
            "weight": 3.4,
            "value": 620000,
            "material": "honed wyrm-talon",
            "glow": "Prismatic lightning crawls along the serrated edge.",
            "desc": "A curved blade hewn from a dragon talon that bites through any ward.",
            "rarity": "legendary",
        },
    },
    "tiamats_sovereign_signet": {
        "key": "Tiamat's Sovereign Signet",
        "aliases": ["sovereign signet", "tiamat ring", "tiamat signet"],
        "rarity": "legendary",
        "attrs": {
            "category": "armor",
            "slot": "finger",
            "ac": 12,
            "stat_bonuses": {"str": 6, "dex": 6, "con": 6, "int": 6, "wis": 6},
            "chromatic_resist": True,
            "weight": 0.1,
            "value": 450000,
            "material": "five-metal alloy",
            "desc": "Five braided wyrm-tails loop around a prismatic core.",
            "rarity": "legendary",
        },
    },
}


def spawn_lair_item(slug: str, location) -> Any:
    """Spawn a boss lair equipment item via Evennia's native spawner."""
    spec = LAIR_ITEMS.get(slug)
    if not spec:
        raise KeyError(f"Unknown lair item slug: {slug}")
    proto = {
        "prototype_key": f"boss_lair_item_{slug}",
        "typeclass": "typeclasses.items.GameItem",
        "key": spec["key"],
        "aliases": list(spec.get("aliases") or []),
        "location": location,
        "attrs": [(k, v) for k, v in spec["attrs"].items()] + [("lair_item_slug", slug)],
        "tags": [(slug, ITEM_TAG_CAT)],
    }
    objs = spawner.spawn(proto)
    return objs[0] if objs else None


def drop_boss_loot(
    boss,
    location,
    guaranteed_all: bool = False,
    rng: random.Random | None = None,
) -> list[Any]:
    """
    Spawn equipment drops for a slain raid boss into location.
    For Tiamat, guaranteed_all=True (or default legendary table) ensures
    iconic gear like Leggings of Tiamat drops reliably.
    """
    rng = rng or random.Random()
    mob_id = getattr(boss.db, "lair_mob_id", None) if hasattr(boss, "db") else None
    spec = MONSTER_SPECS.get(mob_id or "")
    if not spec:
        return []
    table = list(spec.get("drop_table") or [])
    if not table:
        return []
    if guaranteed_all:
        chosen = table
    else:
        # Always drop guaranteed_drops plus 1 additional roll from the rest
        guaranteed = list(spec.get("guaranteed_drops") or [])
        rest = [s for s in table if s not in guaranteed]
        chosen = list(guaranteed)
        if rest:
            chosen.append(rng.choice(rest))
    spawned = []
    for slug in chosen:
        item = spawn_lair_item(slug, location)
        if item is not None:
            spawned.append(item)
    if spawned and location and hasattr(location, "msg_contents"):
        names = ", ".join(f"|Y{it.key}|n" for it in spawned)
        location.msg_contents(f"Rare spoils spill across the stone: {names}.")
    return spawned


# ---------------------------------------------------------------------------
# 3. Guards, Adds & Boss Monster Specifications (50,000 XP to 20,000,000 XP)
# ---------------------------------------------------------------------------

MONSTER_SPECS: dict[str, dict[str, Any]] = {
    # --- Tier 1 Guards & Boss (50,000 XP) ---
    "iron_shield_bearer_west": {
        "key": "Iron Shield-Bearer (West)",
        "short_name": "Iron Shield-Bearer",
        "aliases": ["shield-bearer", "west guard", "warden guard", "guard"],
        "lair_id": "lair_iron_warden",
        "role": "guard",
        "level": 18,
        "max_hp": 1200,
        "dmg_min": 28,
        "dmg_max": 44,
        "xp_reward": 12000,
        "gold_min": 180,
        "gold_max": 320,
        "vulnerabilities": ["lightning", "acid"],
        "resistances": ["physical"],
        "immunities": [],
        "desc": "A waterlogged automaton in rusted plate holding a bolted iron door-shield.",
    },
    "iron_shield_bearer_east": {
        "key": "Iron Shield-Bearer (East)",
        "short_name": "Iron Shield-Bearer",
        "aliases": ["shield-bearer", "east guard", "warden guard", "guard"],
        "lair_id": "lair_iron_warden",
        "role": "guard",
        "level": 18,
        "max_hp": 1200,
        "dmg_min": 28,
        "dmg_max": 44,
        "xp_reward": 12000,
        "gold_min": 180,
        "gold_max": 320,
        "vulnerabilities": ["lightning", "acid"],
        "resistances": ["physical"],
        "immunities": [],
        "desc": "A grim vault sentinel chained to the eastern sluice pillar, spear leveled.",
    },
    "iron_warden_vaelor": {
        "key": "Iron Warden Vaelor",
        "short_name": "Iron Warden Vaelor",
        "aliases": ["vaelor", "iron warden", "warden", "boss"],
        "lair_id": "lair_iron_warden",
        "role": "boss",
        "room_lock": "engaged",
        "raid_kit_id": "iron_warden_vaelor",
        "proper_name": True,
        "level": 20,
        "max_hp": 3800,
        "dmg_min": 42,
        "dmg_max": 64,
        "xp_reward": 50000,
        "gold_min": 1200,
        "gold_max": 2000,
        "vulnerabilities": ["lightning", "acid"],
        "resistances": ["physical"],
        "immunities": ["poison"],
        "guaranteed_drops": ["vaelors_sundered_bulwark"],
        "drop_table": [
            "vaelors_sundered_bulwark",
            "iron_wardens_greaves",
            "signet_of_the_flooded_vault",
        ],
        "desc": "A towering knight sealed inside drowned iron plate, gripping a notched halberd and vault-door shield.",
    },

    # --- Tier 2 Guards, Adds & Boss (250,000 XP) ---
    "deathbound_sentinel_north": {
        "key": "Deathbound Sentinel (North)",
        "short_name": "Deathbound Sentinel",
        "aliases": ["sentinel", "north sentinel", "guard"],
        "lair_id": "lair_whispering_ossuary",
        "role": "guard",
        "level": 23,
        "max_hp": 2600,
        "dmg_min": 44,
        "dmg_max": 66,
        "xp_reward": 35000,
        "gold_min": 420,
        "gold_max": 680,
        "vulnerabilities": ["holy", "fire"],
        "resistances": ["cold", "shadow"],
        "immunities": ["poison"],
        "desc": "An armored bone knight bound by pale frost-runes guarding the northern reliquary.",
    },
    "deathbound_sentinel_south": {
        "key": "Deathbound Sentinel (South)",
        "short_name": "Deathbound Sentinel",
        "aliases": ["sentinel", "south sentinel", "guard"],
        "lair_id": "lair_whispering_ossuary",
        "role": "guard",
        "level": 23,
        "max_hp": 2600,
        "dmg_min": 44,
        "dmg_max": 66,
        "xp_reward": 35000,
        "gold_min": 420,
        "gold_max": 680,
        "vulnerabilities": ["holy", "fire"],
        "resistances": ["cold", "shadow"],
        "immunities": ["poison"],
        "desc": "A silent undead halberdier standing watch over the southern bone archway.",
    },
    "bone_cantor": {
        "key": "The Bone Cantor",
        "short_name": "Bone Cantor",
        "aliases": ["cantor", "bone cantor", "healer", "guard"],
        "lair_id": "lair_whispering_ossuary",
        "role": "guard",
        "is_healer_add": True,
        "level": 24,
        "max_hp": 2100,
        "dmg_min": 38,
        "dmg_max": 58,
        "xp_reward": 45000,
        "gold_min": 550,
        "gold_max": 850,
        "vulnerabilities": ["holy"],
        "resistances": ["shadow", "cold"],
        "immunities": ["poison"],
        "desc": "A desiccated choir-priest rattling rib-chimes that knit broken bone back together.",
    },
    "risen_phalanx_skeleton": {
        "key": "a risen phalanx skeleton",
        "short_name": "risen phalanx skeleton",
        "aliases": ["skeleton", "phalanx", "add"],
        "lair_id": "lair_whispering_ossuary",
        "role": "add",
        "level": 22,
        "max_hp": 850,
        "dmg_min": 28,
        "dmg_max": 42,
        "xp_reward": 8000,
        "gold_min": 60,
        "gold_max": 120,
        "vulnerabilities": ["holy"],
        "resistances": ["cold"],
        "immunities": ["poison"],
        "desc": "A freshly raised ossuary spearman clattering forward in tight formation.",
    },
    "arch_lich_malakor": {
        "key": "Arch-Lich Malakor",
        "short_name": "Arch-Lich Malakor",
        "aliases": ["malakor", "arch-lich", "lich", "boss"],
        "lair_id": "lair_whispering_ossuary",
        "role": "boss",
        "room_lock": "engaged",
        "raid_kit_id": "arch_lich_malakor",
        "proper_name": True,
        "level": 25,
        "max_hp": 9500,
        "dmg_min": 65,
        "dmg_max": 98,
        "xp_reward": 250000,
        "gold_min": 4500,
        "gold_max": 7500,
        "vulnerabilities": ["holy"],
        "resistances": ["cold", "shadow"],
        "immunities": ["poison"],
        "guaranteed_drops": ["phylactery_of_endless_winter"],
        "drop_table": [
            "phylactery_of_endless_winter",
            "malakors_frostbone_staff",
            "shroud_of_the_whispering_ossuary",
        ],
        "desc": "A frost-crowned sovereign of dry bone wrapped in tattered burial silk, frost mist coiling around his staff.",
    },

    # --- Tier 3 Guards & Boss (1,500,000 XP) ---
    "obsidian_drake_guard_alpha": {
        "key": "Obsidian Drake Guard (West)",
        "short_name": "Obsidian Drake Guard",
        "aliases": ["drake", "obsidian drake", "west drake", "guard"],
        "lair_id": "lair_molten_forge",
        "role": "guard",
        "level": 30,
        "max_hp": 7200,
        "dmg_min": 82,
        "dmg_max": 120,
        "xp_reward": 180000,
        "gold_min": 1800,
        "gold_max": 2800,
        "vulnerabilities": ["cold"],
        "resistances": ["physical"],
        "immunities": ["fire"],
        "desc": "A wingless slag-scaled drake breathing orange sparks along the western crucible.",
    },
    "obsidian_drake_guard_beta": {
        "key": "Obsidian Drake Guard (East)",
        "short_name": "Obsidian Drake Guard",
        "aliases": ["drake", "obsidian drake", "east drake", "guard"],
        "lair_id": "lair_molten_forge",
        "role": "guard",
        "level": 30,
        "max_hp": 7200,
        "dmg_min": 82,
        "dmg_max": 120,
        "xp_reward": 180000,
        "gold_min": 1800,
        "gold_max": 2800,
        "vulnerabilities": ["cold"],
        "resistances": ["physical"],
        "immunities": ["fire"],
        "desc": "A volcanic drake coiled around the eastern bellows chain, jaws dripping magma.",
    },
    "cinder_iron_forgemaster": {
        "key": "Cinder-Iron Forgemaster",
        "short_name": "Cinder-Iron Forgemaster",
        "aliases": ["forgemaster", "smith", "guard"],
        "lair_id": "lair_molten_forge",
        "role": "guard",
        "level": 31,
        "max_hp": 8400,
        "dmg_min": 90,
        "dmg_max": 132,
        "xp_reward": 220000,
        "gold_min": 2400,
        "gold_max": 3600,
        "vulnerabilities": ["cold"],
        "resistances": ["physical"],
        "immunities": ["fire"],
        "desc": "A giant fire-forged smith swinging tongs glowing cherry-red.",
    },
    "ignis_world_forger": {
        "key": "Ignis the World-Forger",
        "short_name": "Ignis the World-Forger",
        "aliases": ["ignis", "world-forger", "forger", "surtur", "boss"],
        "lair_id": "lair_molten_forge",
        "role": "boss",
        "room_lock": "sealed",
        "raid_kit_id": "ignis_world_forger",
        "proper_name": True,
        "level": 32,
        "max_hp": 28000,
        "dmg_min": 115,
        "dmg_max": 165,
        "xp_reward": 1500000,
        "gold_min": 18000,
        "gold_max": 28000,
        "vulnerabilities": ["cold"],
        "resistances": ["physical"],
        "immunities": ["fire"],
        "guaranteed_drops": ["world_forgers_slaghammer"],
        "drop_table": [
            "world_forgers_slaghammer",
            "cinderplate_gauntlets_of_surtur",
            "emberheart_band",
        ],
        "desc": "A colossus of living slag and black iron standing beside an anvil the size of a longboat.",
    },

    # --- Tier 4 Guards & Boss (6,000,000 XP) ---
    "void_warden_alpha": {
        "key": "Void Warden of the First Anchor",
        "short_name": "Void Warden",
        "aliases": ["void warden", "first warden", "warden", "guard"],
        "lair_id": "lair_astral_spire",
        "role": "guard",
        "level": 37,
        "max_hp": 18500,
        "dmg_min": 135,
        "dmg_max": 195,
        "xp_reward": 650000,
        "gold_min": 5500,
        "gold_max": 8500,
        "vulnerabilities": ["holy", "fire"],
        "resistances": ["shadow"],
        "immunities": ["psionic"],
        "desc": "A floating pillar of starless armor tethered to the first runic anchor.",
    },
    "void_warden_beta": {
        "key": "Void Warden of the Second Anchor",
        "short_name": "Void Warden",
        "aliases": ["void warden", "second warden", "warden", "guard"],
        "lair_id": "lair_astral_spire",
        "role": "guard",
        "level": 37,
        "max_hp": 18500,
        "dmg_min": 135,
        "dmg_max": 195,
        "xp_reward": 650000,
        "gold_min": 5500,
        "gold_max": 8500,
        "vulnerabilities": ["cold", "holy"],
        "resistances": ["shadow"],
        "immunities": ["psionic"],
        "desc": "A faceted astral guardian humming in dissonance beside the second runic anchor.",
    },
    "void_warden_gamma": {
        "key": "Void Warden of the Third Anchor",
        "short_name": "Void Warden",
        "aliases": ["void warden", "third warden", "warden", "guard"],
        "lair_id": "lair_astral_spire",
        "role": "guard",
        "level": 38,
        "max_hp": 19500,
        "dmg_min": 145,
        "dmg_max": 205,
        "xp_reward": 650000,
        "gold_min": 6000,
        "gold_max": 9000,
        "vulnerabilities": ["lightning", "holy"],
        "resistances": ["shadow"],
        "immunities": ["psionic"],
        "desc": "A mirrored void sentinel projecting psychic static around the third runic anchor.",
    },
    "xylaroth_sovereign": {
        "key": "Xylaroth, Sovereign of Echoes",
        "short_name": "Xylaroth",
        "aliases": ["xylaroth", "sovereign", "mind-eater", "boss"],
        "lair_id": "lair_astral_spire",
        "role": "boss",
        "room_lock": "sealed",
        "raid_kit_id": "xylaroth_sovereign",
        "proper_name": True,
        "level": 40,
        "max_hp": 72000,
        "dmg_min": 165,
        "dmg_max": 230,
        "xp_reward": 6000000,
        "gold_min": 65000,
        "gold_max": 95000,
        "vulnerabilities": ["fire"],
        "resistances": ["shadow"],
        "immunities": ["psionic"],
        "guaranteed_drops": ["crown_of_fractured_echoes"],
        "drop_table": [
            "crown_of_fractured_echoes",
            "astral_mantle_of_the_void",
            "mind_eaters_focusing_rod",
        ],
        "desc": "A towering psionic sovereign suspended inside concentric rings of fractured star-glass.",
    },

    # --- Tier 5 Guards, Adds & Boss (20,000,000 XP) ---
    "chromatic_guard_red": {
        "key": "Crimson Scale-Captain",
        "short_name": "Crimson Scale-Captain",
        "aliases": ["crimson", "red guard", "dragonkin", "guard"],
        "lair_id": "lair_tiamat_sanctum",
        "role": "guard",
        "level": 43,
        "max_hp": 36000,
        "dmg_min": 195,
        "dmg_max": 275,
        "xp_reward": 1600000,
        "gold_min": 14000,
        "gold_max": 22000,
        "vulnerabilities": ["cold"],
        "resistances": ["physical"],
        "immunities": ["fire"],
        "desc": "A red-scaled dragonkin commander wielding a blazing greatsword before the Ruby Seal.",
    },
    "chromatic_guard_blue": {
        "key": "Sapphire Storm-Lancer",
        "short_name": "Sapphire Storm-Lancer",
        "aliases": ["sapphire", "blue guard", "dragonkin", "guard"],
        "lair_id": "lair_tiamat_sanctum",
        "role": "guard",
        "level": 43,
        "max_hp": 36000,
        "dmg_min": 195,
        "dmg_max": 275,
        "xp_reward": 1600000,
        "gold_min": 14000,
        "gold_max": 22000,
        "vulnerabilities": ["acid"],
        "resistances": ["cold"],
        "immunities": ["lightning"],
        "desc": "A blue-scaled draconian knight whose storm-pike crackles with chained arcs.",
    },
    "chromatic_guard_green": {
        "key": "Emerald Venom-Stalker",
        "short_name": "Emerald Venom-Stalker",
        "aliases": ["emerald", "green guard", "dragonkin", "guard"],
        "lair_id": "lair_tiamat_sanctum",
        "role": "guard",
        "level": 44,
        "max_hp": 38000,
        "dmg_min": 205,
        "dmg_max": 285,
        "xp_reward": 1700000,
        "gold_min": 15000,
        "gold_max": 24000,
        "vulnerabilities": ["fire"],
        "resistances": ["acid"],
        "immunities": ["poison"],
        "desc": "A lithe green dragonkin assassin shrouded in biting emerald vapor.",
    },
    "chromatic_guard_black": {
        "key": "Obsidian Acid-Reaver",
        "short_name": "Obsidian Acid-Reaver",
        "aliases": ["obsidian", "black guard", "dragonkin", "guard"],
        "lair_id": "lair_tiamat_sanctum",
        "role": "guard",
        "level": 44,
        "max_hp": 38000,
        "dmg_min": 205,
        "dmg_max": 285,
        "xp_reward": 1700000,
        "gold_min": 15000,
        "gold_max": 24000,
        "vulnerabilities": ["lightning"],
        "resistances": ["shadow"],
        "immunities": ["acid"],
        "desc": "A black-scaled brute swinging twin pitted cleavers slick with hissing vitriol.",
    },
    "chromatic_guard_white": {
        "key": "Alabaster Frost-Vanguard",
        "short_name": "Alabaster Frost-Vanguard",
        "aliases": ["alabaster", "white guard", "dragonkin", "guard"],
        "lair_id": "lair_tiamat_sanctum",
        "role": "guard",
        "level": 45,
        "max_hp": 40000,
        "dmg_min": 215,
        "dmg_max": 295,
        "xp_reward": 1800000,
        "gold_min": 16000,
        "gold_max": 26000,
        "vulnerabilities": ["fire"],
        "resistances": ["lightning"],
        "immunities": ["cold"],
        "desc": "A glacier-scaled draconian champion clad in hoarfrost plate before the Diamond Seal.",
    },
    "chromatic_whelp": {
        "key": "a chromatic whelp",
        "short_name": "chromatic whelp",
        "aliases": ["whelp", "dragon whelp", "add"],
        "lair_id": "lair_tiamat_sanctum",
        "role": "add",
        "level": 42,
        "max_hp": 6500,
        "dmg_min": 95,
        "dmg_max": 140,
        "xp_reward": 150000,
        "gold_min": 1200,
        "gold_max": 2200,
        "vulnerabilities": ["holy"],
        "resistances": [],
        "immunities": [],
        "desc": "A fierce young chromatic wyrm snapping with needle teeth and spitting sparks.",
    },
    "tiamat_wyrm_queen": {
        "key": "Tiamat, Queen of Chromatic Chaos",
        "short_name": "Tiamat",
        "aliases": ["tiamat", "wyrm queen", "queen", "dragon", "boss"],
        "lair_id": "lair_tiamat_sanctum",
        "role": "boss",
        "room_lock": "sealed",
        "raid_kit_id": "tiamat_wyrm_queen",
        "proper_name": True,
        "level": 50,
        "max_hp": 1450000,
        "dmg_min": 540,
        "dmg_max": 780,
        "xp_reward": 20000000,
        "gold_min": 250000,
        "gold_max": 400000,
        "vulnerabilities": ["cold"],
        "resistances": ["poison"],
        "immunities": ["fire"],
        "guaranteed_drops": [
            "leggings_of_tiamat",
            "crown_of_five_breaths",
            "scaleplate_of_the_wyrm_queen",
        ],
        "drop_table": [
            "leggings_of_tiamat",
            "crown_of_five_breaths",
            "scaleplate_of_the_wyrm_queen",
            "claw_of_chromatic_ruin",
            "tiamats_sovereign_signet",
        ],
        "desc": "A mountain of shimmering scales crowned by five distinct dragon heads (Red, Blue, Green, Black, White), each hissing with its own elemental fury.",
    },
}


def spawn_lair_monster(mob_id: str, room) -> Any:
    """Spawn a lair guard, add, or boss via Evennia's native spawner."""
    spec = MONSTER_SPECS[mob_id]
    proto = {
        "prototype_key": f"boss_lair_mob_{mob_id}",
        "typeclass": "typeclasses.monsters.Monster",
        "key": spec["key"],
        "aliases": list(spec.get("aliases") or []),
        "location": room,
        "tags": [(mob_id, MOB_TAG_CAT), (spec["lair_id"], LAIR_TAG_CAT)],
        "attrs": [
            ("desc", spec["desc"]),
            ("short_name", spec["short_name"]),
            ("proper_name", bool(spec.get("proper_name", False))),
            ("level", int(spec["level"])),
            ("max_hp", int(spec["max_hp"])),
            ("hp", int(spec["max_hp"])),
            ("dmg_min", int(spec["dmg_min"])),
            ("dmg_max", int(spec["dmg_max"])),
            ("damage_min", int(spec["dmg_min"])),
            ("damage_max", int(spec["dmg_max"])),
            ("xp_reward", int(spec["xp_reward"])),
            ("gold_min", int(spec["gold_min"])),
            ("gold_max", int(spec["gold_max"])),
            ("fixed_custom_stats", True),
            ("lair_mob_id", mob_id),
            ("lair_id", spec["lair_id"]),
            ("lair_role", spec["role"]),
            ("raid_kit_id", spec.get("raid_kit_id")),
            ("is_boss", spec["role"] == "boss"),
            ("room_lock", spec.get("room_lock", "none")),
            ("is_healer_add", bool(spec.get("is_healer_add", False))),
            ("vulnerabilities", list(spec.get("vulnerabilities") or [])),
            ("resistances", list(spec.get("resistances") or [])),
            ("immunities", list(spec.get("immunities") or [])),
        ],
    }
    objs = spawner.spawn(proto)
    return objs[0] if objs else None


# ---------------------------------------------------------------------------
# 4. The 5 Non-Grid Hidden Lair Maps (8 to 14 rooms each)
# ---------------------------------------------------------------------------

def _room(
    rid: str,
    title: str,
    desc: str,
    exits: dict[str, str],
    mobs: list[str] | None = None,
    staging: bool = False,
    sanctum: bool = False,
    sealed_exit: str | None = None,
) -> dict[str, Any]:
    return {
        "id": rid,
        "title": title,
        "desc": desc,
        "exits": exits,
        "mobs": list(mobs or []),
        "is_staging_alcove": staging,
        "is_boss_sanctum": sanctum,
        "sealed_exit": sealed_exit,
    }


LAIRS: dict[str, dict[str, Any]] = {
    # =========================================================================
    # TIER 1: The Sunken Vault of the Iron Warden (50,000 XP, L18-20, 10 rooms)
    # =========================================================================
    "lair_iron_warden": {
        "name": "The Sunken Vault of the Iron Warden",
        "tier": 1,
        "level_range": "18-20",
        "party_size": "2-3",
        "boss_mob_id": "iron_warden_vaelor",
        "boss_xp": 50000,
        "guard_mob_ids": ["iron_shield_bearer_west", "iron_shield_bearer_east"],
        "world_anchor_tag": "gs_drowned_shrine_steps",
        "world_anchor_cat": "gossamer_swamp_room",
        "world_anchor_fallback_title": "Flooded Shrine Causeway (Gossamer Fen)",
        "secret_exit_key": "seam",
        "secret_exit_aliases": ["crack", "masonry", "down"],
        "secret_method": "search",
        "requires_fire_ward": False,
        "secret_clue": "Water sucks steadily into a hairline masonry seam beneath the drowned steps.",
        "secret_discovery_msg": "You pry loose a rusted sluice pin; the flooded masonry seam slides open, revealing a stairwell down.",
        "entry_room_id": "iw_sluice_drop",
        "staging_room_id": "iw_staging_alcove",
        "sanctum_room_id": "iw_vaelor_vault",
        "rooms": {
            "iw_sluice_drop": _room(
                "iw_sluice_drop",
                "Sluice Drop Landing",
                "Cold swamp water sheets down green stone steps into a low vaulted cistern. A rusted ladder climbs back to the fen.",
                {"south": "iw_drain_gallery", "east": "iw_cistern_ledge"},
            ),
            "iw_cistern_ledge": _room(
                "iw_cistern_ledge",
                "Barnacled Cistern Ledge",
                "A narrow dry catwalk skirts a black sump where drowned iron gears glint below the waterline.",
                {"west": "iw_sluice_drop", "southeast": "iw_pump_room"},
            ),
            "iw_drain_gallery": _room(
                "iw_drain_gallery",
                "Echoing Drain Gallery",
                "Iron flood-grates line both walls. An old brass warning plaque reads: Two shields lock the vault; break both.",
                {"north": "iw_sluice_drop", "west": "iw_west_sluice", "east": "iw_pump_room", "south": "iw_chain_hall"},
            ),
            "iw_pump_room": _room(
                "iw_pump_room",
                "Collapsed Bilge Pump",
                "A snapped bronze flywheel leans against cracked masonry. Oil slicks rainbow across the puddles.",
                {"northwest": "iw_cistern_ledge", "west": "iw_drain_gallery", "south": "iw_east_sluice"},
            ),
            "iw_west_sluice": _room(
                "iw_west_sluice",
                "Western Sluice Guardhouse",
                "Heavy anchor chains run from a wall capstan toward the southern vault gate, humming with dull tension.",
                {"east": "iw_drain_gallery", "southeast": "iw_chain_hall"},
                mobs=["iron_shield_bearer_west"],
            ),
            "iw_east_sluice": _room(
                "iw_east_sluice",
                "Eastern Sluice Guardhouse",
                "Dented bucklers hang on iron pegs beside a twin capstan whose chain disappears into the vault masonry.",
                {"north": "iw_pump_room", "southwest": "iw_chain_hall"},
                mobs=["iron_shield_bearer_east"],
            ),
            "iw_chain_hall": _room(
                "iw_chain_hall",
                "Hall of Drowned Chains",
                "Two thick iron chains converge above a bolted archway. Wet footprints stop well short of the threshold.",
                {"north": "iw_drain_gallery", "northwest": "iw_west_sluice", "northeast": "iw_east_sluice", "south": "iw_staging_alcove", "west": "iw_armory_nook"},
            ),
            "iw_armory_nook": _room(
                "iw_armory_nook",
                "Flooded Quartermaster Nook",
                "Rotted weapon racks lean over a stone ledger table. Someone scratched 'Lightning bites his iron' into the slate.",
                {"east": "iw_chain_hall"},
            ),
            "iw_staging_alcove": _room(
                "iw_staging_alcove",
                "Dry Staging Alcove",
                "A raised stone recess above the floodline where a party can regroup, buff, and set its tank before the vault gate.",
                {"north": "iw_chain_hall", "vault": "iw_vaelor_vault"},
                staging=True,
                sealed_exit="vault",
            ),
            "iw_vaelor_vault": _room(
                "iw_vaelor_vault",
                "The Sunken Vault of Iron Warden Vaelor",
                "A circular strongroom ringed by submerged pillars. In the dry center stands Iron Warden Vaelor, halberd braced.",
                {"out": "iw_staging_alcove"},
                mobs=["iron_warden_vaelor"],
                sanctum=True,
            ),
        },
    },

    # =========================================================================
    # TIER 2: The Whispering Ossuary (250,000 XP, L22-25, 11 rooms)
    # =========================================================================
    "lair_whispering_ossuary": {
        "name": "The Whispering Ossuary",
        "tier": 2,
        "level_range": "22-25",
        "party_size": "3-4",
        "boss_mob_id": "arch_lich_malakor",
        "boss_xp": 250000,
        "guard_mob_ids": ["deathbound_sentinel_north", "deathbound_sentinel_south", "bone_cantor"],
        "world_anchor_tag": "gs_reedwatch_crypt",
        "world_anchor_cat": "gossamer_swamp_room",
        "world_anchor_fallback_title": "Sunken Crypt Wall (Eastern Barrows)",
        "secret_exit_key": "crypt",
        "secret_exit_aliases": ["wall", "ossuary", "in"],
        "secret_method": "lever",
        "requires_fire_ward": False,
        "secret_clue": "Behind a hollow skull in the false crypt wall sits a cold iron lever. Pull the lever to open the passage.",
        "secret_discovery_msg": "The iron skull-lever clicks downward; the false crypt wall pivots inward, exhaling freezing dust.",
        "entry_room_id": "wo_vestibule",
        "staging_room_id": "wo_staging_alcove",
        "sanctum_room_id": "wo_malakor_sanctum",
        "rooms": {
            "wo_vestibule": _room(
                "wo_vestibule",
                "Frost-Bitten Vestibule",
                "Stacked femurs form pale ribs across the low ceiling. Faint whispers drift from deeper in the catacomb.",
                {"east": "wo_rib_nave", "south": "wo_scriptorium"},
            ),
            "wo_scriptorium": _room(
                "wo_scriptorium",
                "Crumbling Funerary Scriptorium",
                "Dry vellum scrolls warn in faded ink: Burn the Cantor first, then bring holy light to Malakor's frost.",
                {"north": "wo_vestibule", "east": "wo_ash_cloister"},
            ),
            "wo_rib_nave": _room(
                "wo_rib_nave",
                "Nave of Whispering Ribs",
                "Tall ossuary arches branch north and south toward guarded reliquaries. Rime coats every stone joint.",
                {"west": "wo_vestibule", "north": "wo_north_reliquary", "south": "wo_ash_cloister", "east": "wo_choir_loft"},
            ),
            "wo_north_reliquary": _room(
                "wo_north_reliquary",
                "Northern Reliquary",
                "Glass urns hold frozen ash around a blue rune-pillar tethered to the inner sanctum door.",
                {"south": "wo_rib_nave", "southeast": "wo_choir_loft"},
                mobs=["deathbound_sentinel_north"],
            ),
            "wo_ash_cloister": _room(
                "wo_ash_cloister",
                "Ash-Strewn Cloister",
                "Footprints in grey dust circle a cracked font filled with black ice.",
                {"west": "wo_scriptorium", "north": "wo_rib_nave", "south": "wo_south_reliquary", "east": "wo_bone_well"},
            ),
            "wo_south_reliquary": _room(
                "wo_south_reliquary",
                "Southern Reliquary",
                "Rows of skull alcoves stare down at a second frost-pillar pulsing with necromantic ward light.",
                {"north": "wo_ash_cloister", "northeast": "wo_bone_well"},
                mobs=["deathbound_sentinel_south"],
            ),
            "wo_choir_loft": _room(
                "wo_choir_loft",
                "The Bone Choir Loft",
                "Hollow tibiae hang from iron wire like wind-chimes, vibrating whenever the Cantor hums.",
                {"west": "wo_rib_nave", "northwest": "wo_north_reliquary", "south": "wo_bone_well", "east": "wo_charnel_bridge"},
                mobs=["bone_cantor"],
            ),
            "wo_bone_well": _room(
                "wo_bone_well",
                "Dry Bone Well",
                "A deep shaft packed with ancient shields drops into darkness beneath a narrow stone parapet.",
                {"west": "wo_ash_cloister", "southwest": "wo_south_reliquary", "north": "wo_choir_loft", "east": "wo_charnel_bridge"},
            ),
            "wo_charnel_bridge": _room(
                "wo_charnel_bridge",
                "Charnel Bridge",
                "A single-span arch crosses a freezing chasm toward a frost-sealed iron portal.",
                {"west": "wo_choir_loft", "southwest": "wo_bone_well", "east": "wo_staging_alcove"},
            ),
            "wo_staging_alcove": _room(
                "wo_staging_alcove",
                "Brazier Staging Alcove",
                "A sheltered alcove where a stubborn tallow brazier holds back the lich's chill while parties prepare.",
                {"west": "wo_charnel_bridge", "sanctum": "wo_malakor_sanctum"},
                staging=True,
                sealed_exit="sanctum",
            ),
            "wo_malakor_sanctum": _room(
                "wo_malakor_sanctum",
                "Throne of Arch-Lich Malakor",
                "A domed bone cathedral glittering with black hoarfrost. Arch-Lich Malakor rises from a dais of stacked skulls.",
                {"out": "wo_staging_alcove"},
                mobs=["arch_lich_malakor"],
                sanctum=True,
            ),
        },
    },

    # =========================================================================
    # TIER 3: The Molten Forge of Surtur (1,500,000 XP, L28-32, 12 rooms)
    # =========================================================================
    "lair_molten_forge": {
        "name": "The Molten Forge of Surtur",
        "tier": 3,
        "level_range": "28-32",
        "party_size": "4-5",
        "boss_mob_id": "ignis_world_forger",
        "boss_xp": 1500000,
        "guard_mob_ids": [
            "obsidian_drake_guard_alpha",
            "obsidian_drake_guard_beta",
            "cinder_iron_forgemaster",
        ],
        "world_anchor_tag": "cinder_ridge_fissure",
        "world_anchor_cat": "world_anchor",
        "world_anchor_fallback_title": "Cinder Ridge Basalt Fissure",
        "secret_exit_key": "lavatube",
        "secret_exit_aliases": ["tube", "fissure", "down"],
        "secret_method": "search",
        "requires_fire_ward": True,
        "secret_clue": "Waves of furnace heat ripple from a basalt crust hiding a fire-warded lava tube.",
        "secret_discovery_msg": "You kick away brittle pumice to expose a glowing lava tube. Only fire-warded travelers can cross.",
        "entry_room_id": "mf_basalt_throat",
        "staging_room_id": "mf_staging_alcove",
        "sanctum_room_id": "mf_ignis_anvil",
        "rooms": {
            "mf_basalt_throat": _room(
                "mf_basalt_throat",
                "Basalt Throat",
                "Cooled obsidian ribs curve overhead while sluggish orange magma crawls beneath iron grating.",
                {"south": "mf_slag_sluice", "east": "mf_bellows_duct"},
            ),
            "mf_bellows_duct": _room(
                "mf_bellows_duct",
                "Thunderous Bellows Duct",
                "Each distant strike of a giant hammer sends a hot gust roaring through this iron-ribbed tunnel.",
                {"west": "mf_basalt_throat", "south": "mf_quenching_trough"},
            ),
            "mf_slag_sluice": _room(
                "mf_slag_sluice",
                "Slag Sluice Crossing",
                "Stepping stones span a slow molten channel. A cracked copper plate warns: Frost splits Ignis; guard against his final fury.",
                {"north": "mf_basalt_throat", "west": "mf_west_crucible", "east": "mf_quenching_trough", "south": "mf_chain_foundry"},
            ),
            "mf_quenching_trough": _room(
                "mf_quenching_trough",
                "Boiling Quenching Trough",
                "Steam hisses off a cistern of mineral oil big enough to quench siege beams.",
                {"north": "mf_bellows_duct", "west": "mf_slag_sluice", "east": "mf_east_crucible", "south": "mf_ingot_vault"},
            ),
            "mf_west_crucible": _room(
                "mf_west_crucible",
                "Western Crucible Ledge",
                "A glowing vat of molten bronze feeds a runic conduit leading south toward the Anvil Sanctum.",
                {"east": "mf_slag_sluice", "southeast": "mf_chain_foundry"},
                mobs=["obsidian_drake_guard_alpha"],
            ),
            "mf_east_crucible": _room(
                "mf_east_crucible",
                "Eastern Crucible Ledge",
                "Chains thick as a man's thigh rattle above a pool of liquid slag.",
                {"west": "mf_quenching_trough", "southwest": "mf_ingot_vault"},
                mobs=["obsidian_drake_guard_beta"],
            ),
            "mf_chain_foundry": _room(
                "mf_chain_foundry",
                "The Chain Foundry",
                "Half-forged anchor links hang from iron cranes over a scorched stone floor.",
                {"north": "mf_slag_sluice", "northwest": "mf_west_crucible", "east": "mf_ingot_vault", "south": "mf_smiths_gallery"},
            ),
            "mf_ingot_vault": _room(
                "mf_ingot_vault",
                "Black Ingot Gallery",
                "Stacks of dull volcanic iron bricks radiate enough heat to blister ungloved palms.",
                {"north": "mf_quenching_trough", "northeast": "mf_east_crucible", "west": "mf_chain_foundry", "south": "mf_smiths_gallery"},
            ),
            "mf_smiths_gallery": _room(
                "mf_smiths_gallery",
                "Forgemaster's Gallery",
                "A roaring furnace mouth illuminates racks of tongs and the massive seal-anvil barring the inner chamber.",
                {"north": "mf_chain_foundry", "northeast": "mf_ingot_vault", "west": "mf_cooling_chimney", "south": "mf_staging_alcove"},
                mobs=["cinder_iron_forgemaster"],
            ),
            "mf_cooling_chimney": _room(
                "mf_cooling_chimney",
                "Drafty Cooling Chimney",
                "A vertical shaft pulls cool mountain air down past soot-blackened basalt.",
                {"east": "mf_smiths_gallery"},
            ),
            "mf_staging_alcove": _room(
                "mf_staging_alcove",
                "Obsidian Staging Alcove",
                "A basalt windbreak shielding adventurers from the furnace glare while wards and songs are refreshed.",
                {"north": "mf_smiths_gallery", "anvil": "mf_ignis_anvil"},
                staging=True,
                sealed_exit="anvil",
            ),
            "mf_ignis_anvil": _room(
                "mf_ignis_anvil",
                "The World-Anvil of Ignis",
                "Cracked flagstones glow orange over a sea of magma. Ignis the World-Forger lifts a slaghammer taller than a horse.",
                {"out": "mf_staging_alcove"},
                mobs=["ignis_world_forger"],
                sanctum=True,
            ),
        },
    },

    # =========================================================================
    # TIER 4: The Astral Spire of the Mind-Eater (6,000,000 XP, L35-40, 12 rooms)
    # =========================================================================
    "lair_astral_spire": {
        "name": "The Astral Spire of the Mind-Eater",
        "tier": 4,
        "level_range": "35-40",
        "party_size": "5",
        "boss_mob_id": "xylaroth_sovereign",
        "boss_xp": 6000000,
        "guard_mob_ids": ["void_warden_alpha", "void_warden_beta", "void_warden_gamma"],
        "world_anchor_tag": "star_scarred_monolith",
        "world_anchor_cat": "world_anchor",
        "world_anchor_fallback_title": "Star-Scarred Monolith (Outer Wastes)",
        "secret_exit_key": "rift",
        "secret_exit_aliases": ["planar", "spire", "portal"],
        "secret_method": "search",
        "requires_fire_ward": False,
        "secret_clue": "Hairline silver fractures hang in mid-air beside the monolith, humming softly when examined.",
        "secret_discovery_msg": "Your fingers brush a silver crease in the air; a planar rift tears wide into the Astral Spire.",
        "entry_room_id": "as_threshold",
        "staging_room_id": "as_staging_alcove",
        "sanctum_room_id": "as_xylaroth_crown",
        "rooms": {
            "as_threshold": _room(
                "as_threshold",
                "Threshold of Glass Stars",
                "Gravity tilts slightly beneath translucent obsidian steps suspended over a quiet indigo gulf.",
                {"up": "as_prism_landing", "east": "as_echo_archive"},
            ),
            "as_echo_archive": _room(
                "as_echo_archive",
                "Archive of Stolen Voices",
                "Crystalline prisms whisper fragments of advice: Bring a Witch to probe each phase, and guard your mana.",
                {"west": "as_threshold", "up": "as_prism_landing"},
            ),
            "as_prism_landing": _room(
                "as_prism_landing",
                "First Prism Landing",
                "Three narrow bridges radiate toward floating runic anchor platforms while a spiral stair climbs higher.",
                {"down": "as_threshold", "west": "as_anchor_one", "east": "as_anchor_two", "up": "as_mirror_gallery"},
            ),
            "as_anchor_one": _room(
                "as_anchor_one",
                "First Runic Anchor",
                "A violet obelisk locks a beam of astral light onto the spire crown far above.",
                {"east": "as_prism_landing", "northeast": "as_mirror_gallery"},
                mobs=["void_warden_alpha"],
            ),
            "as_anchor_two": _room(
                "as_anchor_two",
                "Second Runic Anchor",
                "Silver filaments spin around a floating quartz monolith humming with cold static.",
                {"west": "as_prism_landing", "northwest": "as_mirror_gallery"},
                mobs=["void_warden_beta"],
            ),
            "as_mirror_gallery": _room(
                "as_mirror_gallery",
                "Gallery of Fractured Mirrors",
                "Every mirrored wall shows your party half a second behind your real movements.",
                {"down": "as_prism_landing", "southwest": "as_anchor_one", "southeast": "as_anchor_two", "north": "as_anchor_three", "up": "as_null_walk"},
            ),
            "as_anchor_three": _room(
                "as_anchor_three",
                "Third Runic Anchor",
                "The final anchor obelisk hovers above a whirlpool of silent blue sparks.",
                {"south": "as_mirror_gallery", "up": "as_null_walk"},
                mobs=["void_warden_gamma"],
            ),
            "as_null_walk": _room(
                "as_null_walk",
                "The Null-Sound Walk",
                "Footsteps make no sound on this star-glass causeway. Mana feels thin and fragile in the air.",
                {"down": "as_mirror_gallery", "south": "as_anchor_three", "east": "as_observatory_nook", "northeast": "as_echo_balcony", "up": "as_staging_alcove"},
            ),
            "as_observatory_nook": _room(
                "as_observatory_nook",
                "Broken Orrery Nook",
                "Brass planetary rings spin slowly around an empty socket, casting calm starlight across the floor.",
                {"west": "as_null_walk"},
            ),
            "as_staging_alcove": _room(
                "as_staging_alcove",
                "Quiet-Mind Staging Alcove",
                "A warded crystal alcove insulated from Xylaroth's psychic static so the party can restore mana and buff.",
                {"down": "as_null_walk", "crown": "as_xylaroth_crown"},
                staging=True,
                sealed_exit="crown",
            ),
            "as_xylaroth_crown": _room(
                "as_xylaroth_crown",
                "Crown of the Mind-Eater",
                "An open-air astral spire ringed by orbiting monoliths. Xylaroth, Sovereign of Echoes, turns five glowing eyes toward you.",
                {"out": "as_staging_alcove"},
                mobs=["xylaroth_sovereign"],
                sanctum=True,
            ),
            "as_echo_balcony": _room(
                "as_echo_balcony",
                "Star-Rim Balcony",
                "A precarious overlook above the infinite astral gulf, linked back to the Null-Sound Walk.",
                {"west": "as_null_walk"},
            ),
        },
    },

    # =========================================================================
    # TIER 5: The Five-Fold Sanctum of Tiamat (20,000,000 XP, L45+, 14 rooms)
    # =========================================================================
    "lair_tiamat_sanctum": {
        "name": "The Five-Fold Sanctum of Tiamat",
        "tier": 5,
        "level_range": "50+",
        "party_size": "15+ (or 10 Dragons)",
        "boss_mob_id": "tiamat_wyrm_queen",
        "boss_xp": 20000000,
        "guard_mob_ids": [
            "chromatic_guard_red",
            "chromatic_guard_blue",
            "chromatic_guard_green",
            "chromatic_guard_black",
            "chromatic_guard_white",
        ],
        "world_anchor_tag": "wyrm_tooth_precipice",
        "world_anchor_cat": "world_anchor",
        "world_anchor_fallback_title": "Wyrm-Tooth Precipice (Deep Crags)",
        "secret_exit_key": "wyrmgate",
        "secret_exit_aliases": ["gate", "citadel", "in"],
        "secret_method": "search",
        "requires_fire_ward": False,
        "secret_clue": "Five interlocking dragon-scale reliefs sit flush in the cliff face, hiding a colossal wyrm-gate.",
        "secret_discovery_msg": "Pressing the five chromatic scales in order parts the cliff face, unveiling the secret wyrm-gate.",
        "entry_room_id": "ts_wyrm_causeway",
        "staging_room_id": "ts_staging_alcove",
        "sanctum_room_id": "ts_tiamat_sanctum",
        "rooms": {
            "ts_wyrm_causeway": _room(
                "ts_wyrm_causeway",
                "Causeway of Five Wyrms",
                "Five colossal dragon statues flank a basalt bridge lit by red, blue, green, black, and white braziers.",
                {"north": "ts_pentagon_rotunda", "east": "ts_tribute_vault"},
            ),
            "ts_tribute_vault": _room(
                "ts_tribute_vault",
                "Plundered Tribute Alcove",
                "Shattered shields of fallen heroes line the wall beside a carved warning: Slay all five Scale-Guards to break the Wyrm Seal.",
                {"west": "ts_wyrm_causeway", "northwest": "ts_pentagon_rotunda"},
            ),
            "ts_pentagon_rotunda": _room(
                "ts_pentagon_rotunda",
                "The Five-Fold Rotunda",
                "A vast pentagonal hub. Five chromatic corridors branch outward, each feeding a colored beam into the northern sanctum gate.",
                {
                    "south": "ts_wyrm_causeway",
                    "southeast": "ts_tribute_vault",
                    "west": "ts_red_wing",
                    "northwest": "ts_blue_wing",
                    "east": "ts_green_wing",
                    "northeast": "ts_black_wing",
                    "north": "ts_scale_promenade",
                },
            ),
            "ts_red_wing": _room(
                "ts_red_wing",
                "Ruby Flame Gallery",
                "Scorched pillars frame a crimson seal blazing with furnace heat.",
                {"east": "ts_pentagon_rotunda", "north": "ts_blue_wing"},
                mobs=["chromatic_guard_red"],
            ),
            "ts_blue_wing": _room(
                "ts_blue_wing",
                "Sapphire Storm Gallery",
                "Static lifts the hair on your neck as copper lightning rods arc toward a cobalt seal.",
                {"southeast": "ts_pentagon_rotunda", "south": "ts_red_wing", "east": "ts_scale_promenade"},
                mobs=["chromatic_guard_blue"],
            ),
            "ts_green_wing": _room(
                "ts_green_wing",
                "Emerald Venom Gallery",
                "Thick green mist clings to carved dragon jaws dripping corrosive poison.",
                {"west": "ts_pentagon_rotunda", "north": "ts_black_wing"},
                mobs=["chromatic_guard_green"],
            ),
            "ts_black_wing": _room(
                "ts_black_wing",
                "Obsidian Vitriol Gallery",
                "Pitted black stone gutters carry hissing acid around a sunken onyx seal.",
                {"southwest": "ts_pentagon_rotunda", "south": "ts_green_wing", "west": "ts_scale_promenade"},
                mobs=["chromatic_guard_black"],
            ),
            "ts_scale_promenade": _room(
                "ts_scale_promenade",
                "Promenade of the Five Seals",
                "Four colored beams converge here from the side galleries while a fifth blinding white beam drops from the northern dais.",
                {"south": "ts_pentagon_rotunda", "west": "ts_blue_wing", "east": "ts_black_wing", "north": "ts_white_wing", "northwest": "ts_armory_recess"},
            ),
            "ts_armory_recess": _room(
                "ts_armory_recess",
                "Dragonslayer's Recess",
                "An ancient tactical chart etched in brass notes: Watch each head's breath, keep Abjurer ward up, probe every shift.",
                {"southeast": "ts_scale_promenade"},
            ),
            "ts_white_wing": _room(
                "ts_white_wing",
                "Alabaster Frost Dais",
                "Jagged ice stalactites hang over the fifth and final chromatic seal before the sanctum approach.",
                {"south": "ts_scale_promenade", "north": "ts_hoard_antechamber"},
                mobs=["chromatic_guard_white"],
            ),
            "ts_hoard_antechamber": _room(
                "ts_hoard_antechamber",
                "Spilled Hoard Antechamber",
                "Loose gold coins and melted crowns crunch underfoot outside the inner dragon doors.",
                {"south": "ts_white_wing", "east": "ts_whisper_niche", "north": "ts_staging_alcove"},
            ),
            "ts_whisper_niche": _room(
                "ts_whisper_niche",
                "Quiet Ash Niche",
                "A narrow cleft behind a toppled pillar where scouts once counted Tiamat's breath cycle.",
                {"west": "ts_hoard_antechamber"},
            ),
            "ts_staging_alcove": _room(
                "ts_staging_alcove",
                "Sovereign Staging Alcove",
                "A fortified obsidian bastion directly outside the Five-Fold Sanctum. Songs, wards, and Position 1 tank order are set here.",
                {"south": "ts_hoard_antechamber", "sanctum": "ts_tiamat_sanctum"},
                staging=True,
                sealed_exit="sanctum",
            ),
            "ts_tiamat_sanctum": _room(
                "ts_tiamat_sanctum",
                "The Five-Fold Sanctum of Tiamat",
                "A cathedral cavern heaped with mountain-high gold. Coiled atop the central spire rises Tiamat, Queen of Chromatic Chaos.",
                {"out": "ts_staging_alcove"},
                mobs=["tiamat_wyrm_queen"],
                sanctum=True,
            ),
        },
    },
}


# ---------------------------------------------------------------------------
# 5. Graph Verification, Builder & Native Evennia DefaultScript Respawner
# ---------------------------------------------------------------------------

def verify_lair_graphs() -> dict[str, Any]:
    """Verify every lair is connected, has 8 to 15 rooms, staging alcove, and sealed sanctum."""
    report: dict[str, Any] = {"ok": True, "lairs": {}, "problems": []}
    for lair_id, spec in LAIRS.items():
        rooms = spec["rooms"]
        entry = spec["entry_room_id"]
        visited = set()
        q = deque([entry])
        while q:
            cur = q.popleft()
            if cur in visited or cur not in rooms:
                continue
            visited.add(cur)
            for _ex, dest in rooms[cur]["exits"].items():
                if dest not in visited:
                    q.append(dest)
        lair_problems = []
        if len(rooms) < 8 or len(rooms) > 15:
            lair_problems.append(f"room count {len(rooms)} outside 8..15")
        if len(visited) != len(rooms):
            missing = sorted(set(rooms.keys()) - visited)
            lair_problems.append(f"unreachable rooms: {missing}")
        if spec["staging_room_id"] not in rooms or not rooms[spec["staging_room_id"]]["is_staging_alcove"]:
            lair_problems.append("missing staging alcove")
        if spec["sanctum_room_id"] not in rooms or not rooms[spec["sanctum_room_id"]]["is_boss_sanctum"]:
            lair_problems.append("missing boss sanctum")
        if not rooms[spec["staging_room_id"]].get("sealed_exit"):
            lair_problems.append("staging alcove missing guard-sealed exit")
        report["lairs"][lair_id] = {
            "rooms": len(rooms),
            "reachable": len(visited),
            "boss_xp": spec["boss_xp"],
            "guards": len(spec["guard_mob_ids"]),
            "problems": lair_problems,
        }
        if lair_problems:
            report["ok"] = False
            report["problems"].extend(f"{lair_id}: {p}" for p in lair_problems)
    return report


def _get_or_create_room(rid: str, title: str, desc: str, lair_id: str, extra_attrs: dict[str, Any] | None = None):
    hits = search_object_by_tag(rid, category=ROOM_TAG_CAT)
    if hits:
        room = hits[0]
    else:
        room = create_object("typeclasses.rooms.Room", key=title)
        room.tags.add(rid, category=ROOM_TAG_CAT)
        room.tags.add(lair_id, category=LAIR_TAG_CAT)
    room.key = title
    room.db.desc = desc
    room.db.lair_id = lair_id
    room.db.lair_room_id = rid
    for k, v in (extra_attrs or {}).items():
        setattr(room.db, k, v)
    return room


def _get_or_create_exit(
    src,
    dst,
    key: str,
    tag_key: str,
    typeclass: str = "typeclasses.exits.Exit",
    aliases: list[str] | None = None,
    attrs: dict[str, Any] | None = None,
):
    hits = search_object_by_tag(tag_key, category=EXIT_TAG_CAT)
    if hits:
        ex = hits[0]
        ex.location = src
        ex.destination = dst
    else:
        ex = create_object(typeclass, key=key, aliases=aliases or [], location=src, destination=dst)
        ex.tags.add(tag_key, category=EXIT_TAG_CAT)
    for k, v in (attrs or {}).items():
        setattr(ex.db, k, v)
    return ex


def build_lair(lair_id: str, anchor_room=None) -> dict[str, Any]:
    """
    Build or sync one hidden boss lair, its secret entrance from an outside-Gnosis
    anchor room, its guard-sealed sanctum exit, its guards, and its boss.
    Idempotent by tags.
    """
    if lair_id not in LAIRS:
        raise KeyError(f"Unknown lair_id: {lair_id}")
    spec = LAIRS[lair_id]

    # 1. Resolve or create outside-Gnosis world anchor room
    if anchor_room is None and lair_id == "lair_tiamat_sanctum":
        from world.island_species_runtime import home_room
        anchor_room = home_room("dc_dragon_deep")
    if anchor_room is None:
        anchor_hits = search_object_by_tag(spec["world_anchor_tag"], category=spec["world_anchor_cat"])
        if anchor_hits:
            anchor_room = anchor_hits[0]
        else:
            anchor_room = create_object(
                "typeclasses.rooms.Room",
                key=spec["world_anchor_fallback_title"],
            )
            anchor_room.tags.add(spec["world_anchor_tag"], category=spec["world_anchor_cat"])
            anchor_room.db.desc = spec["secret_clue"]

    # 2. Create all rooms in the lair
    room_objs: dict[str, Any] = {}
    for rid, rspec in spec["rooms"].items():
        extra = {
            "is_staging_alcove": bool(rspec["is_staging_alcove"]),
            "is_safe_room": bool(rspec["is_staging_alcove"]),
            "is_boss_sanctum": bool(rspec["is_boss_sanctum"]),
        }
        room_objs[rid] = _get_or_create_room(rid, rspec["title"], rspec["desc"], lair_id, extra)

    # 3. Wire SecretLairExit from anchor_room -> entry_room (plus return exit)
    entry_room = room_objs[spec["entry_room_id"]]
    secret_exit = _get_or_create_exit(
        src=anchor_room,
        dst=entry_room,
        key=spec["secret_exit_key"],
        tag_key=f"{lair_id}_secret_in",
        typeclass="world.boss_lairs.SecretLairExit",
        aliases=list(spec.get("secret_exit_aliases") or []),
        attrs={
            "lair_id": lair_id,
            "is_secret_exit": True,
            "discovery_method": spec["secret_method"],
            "requires_fire_ward": bool(spec.get("requires_fire_ward", False)),
            "clue_msg": spec["secret_clue"],
            "discovery_msg": spec["secret_discovery_msg"],
        },
    )
    _get_or_create_exit(
        src=entry_room,
        dst=anchor_room,
        key="out",
        tag_key=f"{lair_id}_secret_out",
    )

    # 4. Wire internal room exits, using GuardSealedExit on the boss sanctum door
    sealed_exit_obj = None
    for rid, rspec in spec["rooms"].items():
        src = room_objs[rid]
        sealed_key = rspec.get("sealed_exit")
        for ex_key, dest_rid in rspec["exits"].items():
            dst = room_objs[dest_rid]
            tag_key = f"{lair_id}_{rid}_{ex_key}"
            if sealed_key and ex_key == sealed_key:
                sealed_exit_obj = _get_or_create_exit(
                    src=src,
                    dst=dst,
                    key=ex_key,
                    tag_key=tag_key,
                    typeclass="world.boss_lairs.GuardSealedExit",
                    attrs={
                        "lair_id": lair_id,
                        "required_guard_ids": list(spec["guard_mob_ids"]),
                        "is_guard_gate": True,
                    },
                )
            else:
                _get_or_create_exit(src=src, dst=dst, key=ex_key, tag_key=tag_key)

    # 5. Spawn guards and boss if not already present
    spawned_mobs = []
    for rid, rspec in spec["rooms"].items():
        room = room_objs[rid]
        for mob_id in rspec["mobs"]:
            existing = [
                o for o in room.contents
                if getattr(o.db, "lair_mob_id", None) == mob_id and int(getattr(o.db, "hp", 0) or 0) > 0
            ]
            if not existing:
                mob = spawn_lair_monster(mob_id, room)
                if mob is not None:
                    spawned_mobs.append(mob)

    return {
        "lair_id": lair_id,
        "anchor_room": anchor_room,
        "secret_exit": secret_exit,
        "sealed_exit": sealed_exit_obj,
        "rooms": room_objs,
        "spawned_mobs": spawned_mobs,
    }


def build_all_lairs() -> dict[str, dict[str, Any]]:
    """Build or sync all 5 hidden boss lairs."""
    return {lair_id: build_lair(lair_id) for lair_id in LAIRS}


class BossLairRespawnScript(DefaultScript):
    """Native Evennia DefaultScript that respawns slain lair guards and bosses."""

    def at_script_creation(self):
        self.key = RESPAWN_SCRIPT_KEY
        self.desc = "Respawns slain hidden boss lair guards and raid bosses."
        self.interval = 60
        self.persistent = True
        self.db.queue = []

    def at_repeat(self):
        now = time.time()
        queue = list(self.db.queue or [])
        if not queue:
            return
        remaining = []
        for entry in queue:
            if float(entry.get("at", 0)) > now:
                remaining.append(entry)
                continue
            mob_id = entry.get("mob_id")
            rid = entry.get("room_id")
            if mob_id not in MONSTER_SPECS or not rid:
                continue
            hits = search_object_by_tag(rid, category=ROOM_TAG_CAT)
            room = hits[0] if hits else None
            if room is None:
                continue
            have = sum(
                1 for o in room.contents
                if getattr(o.db, "lair_mob_id", None) == mob_id and int(getattr(o.db, "hp", 0) or 0) > 0
            )
            if have == 0:
                spawn_lair_monster(mob_id, room)
        self.db.queue = remaining


def ensure_respawn_script():
    from evennia.scripts.models import ScriptDB

    existing = ScriptDB.objects.filter(db_key=RESPAWN_SCRIPT_KEY).first()
    if existing:
        if not existing.is_active:
            existing.start()
        return existing
    return create_script(BossLairRespawnScript, key=RESPAWN_SCRIPT_KEY)


def queue_lair_respawn(mob_id: str, room_id: str, delay_seconds: int | None = None) -> int:
    spec = MONSTER_SPECS.get(mob_id, {})
    if delay_seconds is None:
        delay_seconds = BOSS_RESPAWN_SECONDS if spec.get("role") == "boss" else GUARD_RESPAWN_SECONDS
    if spec.get("role") != "boss":
        delay_seconds = min(300, delay_seconds)
    script = ensure_respawn_script()
    queue = list(script.db.queue or [])
    queue.append({"mob_id": mob_id, "room_id": room_id, "at": time.time() + int(delay_seconds)})
    script.db.queue = queue
    return int(delay_seconds)
