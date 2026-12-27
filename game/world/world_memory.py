"""
Selective Persistent World Memory for HOLM.

Smart and consistent, never chaotic. The world remembers what matters and
keeps every zone predictable.

Three-Layer Persistence Model
-----------------------------
1. weekly_ephemeral
   Wiped at every Great Submersion (the Three-Moon alignment that ends a
   reboot). Holds this reboot's kills, quest progress, ground loot and
   temporary flags.
2. carried_consequences
   Survives the Great Submersion with controlled evolution. Holds pack and
   boss leader succession, politics and Monarch loyalties, and the history
   of rare and Living weapons.
3. permanent_legacy
   Never wiped. Holds True Prestige, Task Points and Wishes, Antique gear,
   and the First-Discoverer Chronicle.

Rules that keep the world predictable
------------------------------------
* A slain pack or area leader never removes the pack. Next reboot the pack
  still roams its exact usual territory, led by a named successor who
  remembers the fallen leader, with a subtle combat and loot tweak.
* Politics and Monarch loyalties carry over from reboot N to reboot N+1.
* Rare weapons remember their owners and earn a permanent Historical Trait
  after slaying an Anchor Boss.
* Repeatable quests keep an exact recognizable skeleton. Only the specific
  particular (reagent, witness, hiding room) rotates, deterministically by
  reboot number.

This module is pure Python and keeps its data in plain dictionaries, so it
can be stored in an Evennia Script attribute or a ServerConfig later. It
does not import Evennia and does not touch any existing shared file.
"""

import copy
import hashlib

# ---------------------------------------------------------------- layers

LAYER_WEEKLY = "weekly_ephemeral"
LAYER_CARRIED = "carried_consequences"
LAYER_LEGACY = "permanent_legacy"

PERSISTENCE_LAYERS = {
    LAYER_WEEKLY: {
        "survives_submersion": False,
        "description": "Wiped when the Three Moons align and the Great Submersion ends the reboot.",
        "contents": [
            "leader kills of the current reboot",
            "quest progress of the current reboot",
            "loose ground loot",
            "temporary character flags",
        ],
    },
    LAYER_CARRIED: {
        "survives_submersion": True,
        "description": "Carried across reboots with controlled, bounded evolution.",
        "contents": [
            "pack and boss leader succession",
            "politics and Monarch loyalties",
            "rare and Living weapon history",
        ],
    },
    LAYER_LEGACY: {
        "survives_submersion": True,
        "description": "Never wiped.",
        "contents": [
            "True Prestige",
            "Task Points and Wishes",
            "Antique gear",
            "First-Discoverer Chronicle",
        ],
    },
}


def layer_of(kind):
    """Return the persistence layer name for a kind of data."""
    table = {
        "leader_kill_this_reboot": LAYER_WEEKLY,
        "quest_progress": LAYER_WEEKLY,
        "ground_loot": LAYER_WEEKLY,
        "temporary_flags": LAYER_WEEKLY,
        "pack_succession": LAYER_CARRIED,
        "politics": LAYER_CARRIED,
        "weapon_history": LAYER_CARRIED,
        "true_prestige": LAYER_LEGACY,
        "task_points": LAYER_LEGACY,
        "wishes": LAYER_LEGACY,
        "antique_gear": LAYER_LEGACY,
        "first_discoverers": LAYER_LEGACY,
    }
    if kind not in table:
        raise KeyError("Unknown memory kind: %s" % kind)
    return table[kind]


def new_state(reboot_number=1):
    """Create a fresh world memory state with the three layers separated."""
    return {
        "reboot_number": int(reboot_number),
        LAYER_WEEKLY: {
            "leader_kills": {},
            "quest_progress": {},
            "ground_loot": [],
            "temporary_flags": {},
        },
        LAYER_CARRIED: {
            "packs": {},
            "politics": {},
            "weapons": {},
            "history": [],
        },
        LAYER_LEGACY: {
            "true_prestige": {},
            "task_points": {},
            "wishes": {},
            "antique_gear": {},
            "first_discoverers": {},
        },
    }


def _weekly(state):
    return state.setdefault(LAYER_WEEKLY, {}).setdefault("leader_kills", {})


# ---------------------------------------------------------------- packs

# Each pack has a fixed territory and an ordered line of named successors.
# The line loops with a generation epithet, so a zone is never emptied.
PACKS = {
    "pinewood_pack": {
        "pack_name": "the Pinewood Pack",
        "territory": "the Pinewood",
        "territory_rooms": ["Pinewood Edge", "Pinewood Hollow", "Old Wolf Den"],
        "family": "wolf",
        "founding_leader": "Greyfang, Alpha of the Pinewood Pack",
        "successors": [
            {
                "name": "Scar-Ear, Heir of Greyfang",
                "tweak": {"dodge_pct": 5, "loot_bonus": "a notched hunting knife"},
            },
            {
                "name": "Mossback, the Patient Hunter",
                "tweak": {"ambush_pct": 5, "loot_bonus": "a bundle of pine resin"},
            },
            {
                "name": "Whitepaw, the Silent Alpha",
                "tweak": {"stealth_pct": 5, "loot_bonus": "a pale wolf pelt"},
            },
        ],
    },
    "saltmarsh_brood": {
        "pack_name": "the Saltmarsh Brood",
        "territory": "the Saltmarsh Reeds",
        "territory_rooms": ["Reed Shallows", "Sunken Causeway", "Brood Mound"],
        "family": "lizard",
        "founding_leader": "Old Snapjaw, Matriarch of the Saltmarsh Brood",
        "successors": [
            {
                "name": "Reed-Eye, Daughter of Snapjaw",
                "tweak": {"poison_pct": 4, "loot_bonus": "a clutch of marsh pearls"},
            },
            {
                "name": "Bogmaw, the Reed Lurker",
                "tweak": {"grapple_pct": 4, "loot_bonus": "a scaled hide"},
            },
        ],
    },
    "ashen_ridge_band": {
        "pack_name": "the Ashen Ridge Band",
        "territory": "the Ashen Ridge",
        "territory_rooms": ["Ridge Footpath", "Cinder Ledge", "Bandit Watchtower"],
        "family": "bandit",
        "founding_leader": "Captain Harrow, Chief of the Ashen Ridge Band",
        "successors": [
            {
                "name": "Red Tamsin, Harrow's Lieutenant",
                "tweak": {"parry_pct": 5, "loot_bonus": "a purse of stolen silver"},
            },
            {
                "name": "Cole the Quiet, Keeper of the Watchtower",
                "tweak": {"ranged_pct": 5, "loot_bonus": "a ridge-forged shortbow"},
            },
        ],
    },
}

GENERATION_EPITHETS = [
    "",
    "of the Second Litter",
    "of the Third Litter",
    "of the Fourth Litter",
    "of the Fifth Litter",
]


def register_pack(pack_id, pack_name, territory, founding_leader, successors,
                  territory_rooms=None, family="beast"):
    """Add or replace a pack definition at runtime (used by area builders)."""
    if not successors:
        raise ValueError("A pack needs at least one named successor.")
    PACKS[pack_id] = {
        "pack_name": pack_name,
        "territory": territory,
        "territory_rooms": list(territory_rooms or []),
        "family": family,
        "founding_leader": founding_leader,
        "successors": copy.deepcopy(list(successors)),
    }
    return PACKS[pack_id]


def _pack_def(pack_id):
    if pack_id not in PACKS:
        raise KeyError("Unknown pack: %s" % pack_id)
    return PACKS[pack_id]


def _short_name(full_name):
    """'Greyfang, Alpha of the Pinewood Pack' becomes 'Greyfang'."""
    return str(full_name).split(",")[0].strip()


def _leader_for_generation(pack_id, generation):
    """Leader record for a pack after it has lost (generation) leaders."""
    pdef = _pack_def(pack_id)
    if generation <= 0:
        return {
            "name": pdef["founding_leader"],
            "generation": 0,
            "memory": "",
            "tweak": {},
            "predecessor": None,
        }
    line = pdef["successors"]
    index = (generation - 1) % len(line)
    cycle = (generation - 1) // len(line)
    entry = line[index]
    name = entry["name"]
    if cycle > 0:
        if cycle < len(GENERATION_EPITHETS):
            epithet = GENERATION_EPITHETS[cycle]
        else:
            epithet = "of the %dth Litter" % (cycle + 1)
        name = "%s, %s" % (name, epithet)
    return {
        "name": name,
        "generation": generation,
        "tweak": copy.deepcopy(entry.get("tweak", {})),
        "predecessor": None,
    }


def _pack_record(state, pack_id):
    pdef = _pack_def(pack_id)
    packs = state.setdefault(LAYER_CARRIED, {}).setdefault("packs", {})
    if pack_id not in packs:
        packs[pack_id] = {
            "pack_id": pack_id,
            "pack_name": pdef["pack_name"],
            "territory": pdef["territory"],
            "generation": 0,
            "leader": pdef["founding_leader"],
            "predecessor": None,
            "memory": "",
            "tweak": {},
            "fallen": [],
        }
    return packs[pack_id]


def current_leader(state, pack_id):
    """Leader record for the pack in the current reboot."""
    rec = _pack_record(state, pack_id)
    return {
        "pack_id": pack_id,
        "pack_name": rec["pack_name"],
        "territory": rec["territory"],
        "leader": rec["leader"],
        "generation": rec["generation"],
        "predecessor": rec["predecessor"],
        "memory": rec["memory"],
        "tweak": copy.deepcopy(rec["tweak"]),
        "slain_this_reboot": pack_id in _weekly(state),
    }


def record_leader_kill(state, pack_id, killer=None, reboot_number=None):
    """Record that the current leader of a pack was slain this reboot.

    The pack itself stays in place for the rest of this reboot. The
    succession is resolved at the next Great Submersion. A second kill of
    the same leader in the same reboot does not stack.
    """
    rec = _pack_record(state, pack_id)
    kills = _weekly(state)
    if pack_id in kills:
        return dict(kills[pack_id], already_recorded=True)
    entry = {
        "pack_id": pack_id,
        "leader": rec["leader"],
        "generation": rec["generation"],
        "killer": killer,
        "reboot_number": int(reboot_number if reboot_number is not None
                             else state.get("reboot_number", 1)),
        "territory": rec["territory"],
    }
    kills[pack_id] = entry
    return dict(entry, already_recorded=False)


def resolve_next_reboot_leader(state, pack_id):
    """Return who leads the pack in the next reboot, without changing state.

    If the current leader was not slain, the same leader returns to the same
    territory. If the leader was slain, a named successor takes over in the
    exact same territory and remembers the fallen leader.
    """
    rec = _pack_record(state, pack_id)
    pdef = _pack_def(pack_id)
    kills = _weekly(state)
    if pack_id not in kills:
        return {
            "pack_id": pack_id,
            "pack_name": rec["pack_name"],
            "territory": pdef["territory"],
            "territory_rooms": list(pdef["territory_rooms"]),
            "leader": rec["leader"],
            "generation": rec["generation"],
            "predecessor": rec["predecessor"],
            "memory": rec["memory"],
            "tweak": copy.deepcopy(rec["tweak"]),
            "succession": False,
        }
    fallen = rec["leader"]
    generation = rec["generation"] + 1
    nxt = _leader_for_generation(pack_id, generation)
    memory = "%s remembers the blades that felled %s." % (
        _short_name(nxt["name"]), _short_name(fallen))
    return {
        "pack_id": pack_id,
        "pack_name": rec["pack_name"],
        "territory": pdef["territory"],
        "territory_rooms": list(pdef["territory_rooms"]),
        "leader": nxt["name"],
        "generation": generation,
        "predecessor": fallen,
        "memory": memory,
        "tweak": nxt["tweak"],
        "succession": True,
        "killer": kills[pack_id].get("killer"),
    }


def pack_watch_lines(state, upcoming=True):
    """Short lines for the newspaper Wilderness and Pack Watch section.

    With upcoming=True, lines describe the leaders that will rule after the
    next submersion, including pending successions.
    """
    lines = []
    for pack_id in sorted(PACKS):
        if upcoming:
            info = resolve_next_reboot_leader(state, pack_id)
            changed = info["succession"]
        else:
            info = current_leader(state, pack_id)
            changed = bool(info.get("predecessor"))
        pack = info["pack_name"]
        pack_cap = pack[0].upper() + pack[1:]
        if changed:
            line = "%s now follows %s, in %s. %s" % (
                pack_cap, info["leader"], info["territory"], info["memory"])
        else:
            line = "%s still answers to %s, in %s." % (
                pack_cap, info["leader"], info["territory"])
        lines.append(line)
    return lines


# ---------------------------------------------------------------- politics

MONARCHS = {
    "valenholm_crown": "the Crown of Valenholm",
    "exiled_king": "the Exiled King",
    "salt_queen": "the Salt Queen of the Tide Courts",
}

DEED_EFFECTS = {
    "helped": {"reputation": 10, "standing": "ally"},
    "saved": {"reputation": 20, "standing": "ally"},
    "swore_fealty": {"reputation": 15, "standing": "ally"},
    "betrayed": {"reputation": -20, "standing": "traitor"},
    "insulted": {"reputation": -5, "standing": "slighted"},
}

DYNASTY_STEP = 25


def _standing_for(reputation, last_standing):
    if last_standing == "traitor" and reputation < DYNASTY_STEP:
        return "traitor"
    if reputation >= DYNASTY_STEP:
        return "ally"
    if reputation <= -DYNASTY_STEP:
        return "traitor"
    if reputation < 0:
        return "wary"
    return "neutral" if reputation == 0 else "friendly"


def record_political_deed(state, actor, monarch, deed, note=None, reboot_number=None):
    """Record that an actor helped, betrayed or otherwise dealt with a power.

    actor may be a player name or a dynasty name. The deed is stored in
    carried_consequences and survives the Great Submersion.
    """
    if deed not in DEED_EFFECTS:
        raise ValueError("Unknown political deed: %s" % deed)
    politics = state.setdefault(LAYER_CARRIED, {}).setdefault("politics", {})
    key = "%s|%s" % (actor, monarch)
    rec = politics.setdefault(key, {
        "actor": actor,
        "monarch": monarch,
        "reputation": 0,
        "standing": "neutral",
        "deeds": [],
    })
    effect = DEED_EFFECTS[deed]
    rec["reputation"] += effect["reputation"]
    rec["deeds"].append({
        "deed": deed,
        "note": note,
        "reboot_number": int(reboot_number if reboot_number is not None
                             else state.get("reboot_number", 1)),
    })
    if effect["standing"] == "traitor":
        rec["standing"] = "traitor"
    elif effect["standing"] == "ally" and rec["standing"] != "traitor":
        rec["standing"] = _standing_for(rec["reputation"], None)
    else:
        rec["standing"] = _standing_for(rec["reputation"], rec["standing"])
    if effect["standing"] == "ally" and rec["standing"] == "traitor" and rec["reputation"] >= 0:
        # Helping again can slowly redeem a traitor, but only once reputation recovers.
        rec["standing"] = "wary"
    rec["dynasty_bonus_pct"] = dynasty_bonus_pct(rec["reputation"])
    return copy.deepcopy(rec)


def dynasty_bonus_pct(reputation):
    """Bounded Dynasty bonus: 1 percent per 25 reputation, capped at 5."""
    if reputation <= 0:
        return 0
    return min(5, reputation // DYNASTY_STEP)


def carry_over_politics(state):
    """Return the political memory that carries into the next reboot.

    Nothing is erased. Each record gets a memory line the court will speak
    in the next reboot.
    """
    politics = state.setdefault(LAYER_CARRIED, {}).setdefault("politics", {})
    out = {}
    for key, rec in politics.items():
        monarch_name = MONARCHS.get(rec["monarch"], rec["monarch"])
        last = rec["deeds"][-1]["deed"] if rec["deeds"] else None
        if rec["standing"] == "traitor":
            memory = "The court of %s remembers that %s betrayed them." % (monarch_name, rec["actor"])
        elif rec["standing"] in ("ally", "friendly"):
            memory = "The court of %s remembers %s as a friend." % (monarch_name, rec["actor"])
        elif rec["standing"] == "wary":
            memory = "The court of %s watches %s with care." % (monarch_name, rec["actor"])
        else:
            memory = "The court of %s has taken little note of %s." % (monarch_name, rec["actor"])
        carried = copy.deepcopy(rec)
        carried["memory"] = memory
        carried["last_deed"] = last
        carried["dynasty_bonus_pct"] = dynasty_bonus_pct(rec["reputation"])
        out[key] = carried
    return out


def politics_headlines(state):
    """Headline candidates from carried politics, strongest standing first."""
    carried = carry_over_politics(state)
    ranked = sorted(carried.values(), key=lambda r: (-abs(r["reputation"]), r["actor"]))
    lines = []
    for rec in ranked:
        monarch_name = MONARCHS.get(rec["monarch"], rec["monarch"])
        if rec["standing"] == "traitor":
            lines.append("%s Named Traitor by %s" % (rec["actor"], _title(monarch_name)))
        elif rec["standing"] == "ally":
            lines.append("%s Honoured by %s" % (rec["actor"], _title(monarch_name)))
    return lines


def _title(name):
    return " ".join(w if w in ("of", "the") and i else w[:1].upper() + w[1:]
                    for i, w in enumerate(str(name).split()))


# ---------------------------------------------------------------- weapons

HISTORICAL_TRAIT_BONUS_PCT = 3


def _weapon_record(state, weapon_id, weapon_name=None, antique=False):
    weapons = state.setdefault(LAYER_CARRIED, {}).setdefault("weapons", {})
    if weapon_id not in weapons:
        weapons[weapon_id] = {
            "weapon_id": weapon_id,
            "name": weapon_name or weapon_id,
            "antique": bool(antique),
            "owners": [],
            "boss_kills": [],
            "traits": [],
        }
    elif weapon_name:
        weapons[weapon_id]["name"] = weapon_name
    if antique:
        weapons[weapon_id]["antique"] = True
    rec = weapons[weapon_id]
    if rec["antique"]:
        # Antique gear is permanent legacy and is mirrored there.
        state.setdefault(LAYER_LEGACY, {}).setdefault("antique_gear", {})[weapon_id] = rec
    return rec


def record_weapon_owner(state, weapon_id, owner, weapon_name=None, antique=False,
                        reboot_number=None):
    """Record that a rare or Living weapon passed to a new owner."""
    rec = _weapon_record(state, weapon_id, weapon_name, antique)
    if rec["owners"] and rec["owners"][-1]["owner"] == owner:
        return copy.deepcopy(rec)
    rec["owners"].append({
        "owner": owner,
        "reboot_number": int(reboot_number if reboot_number is not None
                             else state.get("reboot_number", 1)),
    })
    return copy.deepcopy(rec)


def _family_label(family):
    words = str(family).replace("_", " ").split()
    return "-".join(w[:1].upper() + w[1:] for w in words)


def record_weapon_boss_kill(state, weapon_id, boss_name, family=None, wielder=None,
                            weapon_name=None, antique=False, reboot_number=None):
    """Record an Anchor Boss slain with this weapon.

    The first kill of a boss family grants a permanent Historical Trait,
    for example 'Bane of the Ash-Wyrm' (+3 percent damage vs that family).
    """
    rec = _weapon_record(state, weapon_id, weapon_name, antique)
    family = family or boss_name
    rec["boss_kills"].append({
        "boss": boss_name,
        "family": family,
        "wielder": wielder,
        "reboot_number": int(reboot_number if reboot_number is not None
                             else state.get("reboot_number", 1)),
    })
    trait_name = "Bane of the %s" % _family_label(family)
    if not any(t["name"] == trait_name for t in rec["traits"]):
        rec["traits"].append({
            "name": trait_name,
            "family": family,
            "damage_bonus_pct": HISTORICAL_TRAIT_BONUS_PCT,
            "earned_from": boss_name,
        })
    return copy.deepcopy(rec)


def weapon_damage_bonus_pct(state, weapon_id, target_family):
    """Total Historical Trait bonus of a weapon against a target family."""
    weapons = state.get(LAYER_CARRIED, {}).get("weapons", {})
    rec = weapons.get(weapon_id)
    if not rec:
        return 0
    return sum(t["damage_bonus_pct"] for t in rec["traits"] if t["family"] == target_family)


def format_weapon_pedigree(state, weapon_id):
    """Human readable pedigree of a weapon, one fact per line."""
    weapons = state.get(LAYER_CARRIED, {}).get("weapons", {})
    rec = weapons.get(weapon_id)
    if not rec:
        return "%s has no recorded history." % weapon_id
    lines = [rec["name"]]
    if rec["antique"]:
        lines.append("An Antique. Its history is never washed away.")
    if rec["owners"]:
        names = [o["owner"] for o in rec["owners"]]
        lines.append("Borne by: %s." % ", ".join(names))
    else:
        lines.append("No bearer has yet carved a name into its history.")
    if rec["boss_kills"]:
        for kill in rec["boss_kills"]:
            who = (" by %s" % kill["wielder"]) if kill.get("wielder") else ""
            lines.append("Slew %s%s in reboot %d." % (kill["boss"], who, kill["reboot_number"]))
    for trait in rec["traits"]:
        lines.append("Historical Trait: %s (+%d%% damage vs %s)." % (
            trait["name"], trait["damage_bonus_pct"],
            str(trait["family"]).replace("_", " ")))
    return "\n".join(lines)


# ---------------------------------------------------------------- quests

# Skeletons are fixed. Particulars rotate deterministically by reboot number.
QUEST_SKELETONS = {
    "shrine_offering": {
        "title": "The Shrine Offering",
        "contact": "Sister Alenne at the Wayside Chapel",
        "steps": [
            "Talk to {contact}.",
            "Find {particular} and bring it back.",
            "Combine the offering and deliver it at {shrine}.",
        ],
        "shrine": "the Moon Shrine",
        "particular_kind": "reagent",
        "particulars": [
            "three sprigs of silverleaf",
            "a vial of tide-salt",
            "a bundle of dried moor-heather",
            "a bowl of pine resin",
            "a string of marsh pearls",
        ],
    },
    "missing_witness": {
        "title": "The Missing Witness",
        "contact": "Magistrate Orrel in the Valenholm Hall of Pleas",
        "steps": [
            "Talk to {contact}.",
            "Find {particular} and hear what they saw.",
            "Bring the testimony to {shrine} and seal it.",
        ],
        "shrine": "the Hall of Pleas",
        "particular_kind": "witness",
        "particulars": [
            "the lamplighter of Cooper Street",
            "the eel-seller at the harbour steps",
            "the old stablehand by the north gate",
            "the washerwoman at the river stones",
        ],
    },
    "chapel_key": {
        "title": "The Lost Chapel Key",
        "contact": "Brother Osric, keeper of the chapel door",
        "steps": [
            "Talk to {contact}.",
            "Search {particular} for the lost key.",
            "Return the key to {shrine} and open the reliquary.",
        ],
        "shrine": "the chapel reliquary",
        "particular_kind": "hiding_room",
        "particulars": [
            "the bell tower",
            "the crypt stair",
            "the herb garden shed",
            "the choir loft",
            "the old well house",
        ],
    },
}


def register_quest_skeleton(quest_id, title, contact, steps, particulars,
                            shrine, particular_kind="particular"):
    """Add a repeatable quest skeleton. Steps must be exactly three."""
    if len(steps) != 3:
        raise ValueError("A quest skeleton has exactly three steps.")
    if not particulars:
        raise ValueError("A quest skeleton needs at least one particular.")
    QUEST_SKELETONS[quest_id] = {
        "title": title,
        "contact": contact,
        "steps": list(steps),
        "shrine": shrine,
        "particular_kind": particular_kind,
        "particulars": list(particulars),
    }
    return QUEST_SKELETONS[quest_id]


def _rotation_index(quest_id, reboot_number, count):
    digest = hashlib.sha256(("%s:%d" % (quest_id, int(reboot_number))).encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % count


def generate_cycle_quest_instance(quest_id, reboot_number):
    """Build the quest instance for a reboot.

    The three steps are always the same skeleton. Only the particular
    changes, and it is fixed for a given quest and reboot number.
    """
    if quest_id not in QUEST_SKELETONS:
        raise KeyError("Unknown quest skeleton: %s" % quest_id)
    skel = QUEST_SKELETONS[quest_id]
    reboot_number = int(reboot_number)
    idx = _rotation_index(quest_id, reboot_number, len(skel["particulars"]))
    particular = skel["particulars"][idx]
    fields = {
        "contact": skel["contact"],
        "particular": particular,
        "shrine": skel["shrine"],
    }
    steps = [s.format(**fields) for s in skel["steps"]]
    return {
        "quest_id": quest_id,
        "title": skel["title"],
        "reboot_number": reboot_number,
        "skeleton": ["talk", "find", "deliver"],
        "steps": steps,
        "particular_kind": skel["particular_kind"],
        "particular": particular,
        "contact": skel["contact"],
        "shrine": skel["shrine"],
    }


# ---------------------------------------------------------------- legacy

def record_legacy(state, kind, key, value):
    """Store a permanent legacy entry (never wiped)."""
    if layer_of(kind) != LAYER_LEGACY:
        raise ValueError("%s is not permanent legacy." % kind)
    state.setdefault(LAYER_LEGACY, {}).setdefault(kind, {})[key] = copy.deepcopy(value)
    return state[LAYER_LEGACY][kind][key]


def record_first_discovery(state, discovery_key, discoverer, reboot_number=None):
    """Record the first discoverer. Later claims never overwrite the first."""
    chronicle = state.setdefault(LAYER_LEGACY, {}).setdefault("first_discoverers", {})
    if discovery_key in chronicle:
        return dict(chronicle[discovery_key], already_claimed=True)
    chronicle[discovery_key] = {
        "discoverer": discoverer,
        "reboot_number": int(reboot_number if reboot_number is not None
                             else state.get("reboot_number", 1)),
    }
    return dict(chronicle[discovery_key], already_claimed=False)


# ---------------------------------------------------------------- submersion

def apply_great_submersion(state):
    """End the reboot: wipe weekly data, evolve carried data, keep legacy.

    Returns a summary dictionary describing what changed.
    """
    old_reboot = int(state.get("reboot_number", 1))
    successions = []
    for pack_id in sorted(set(PACKS) | set(state.get(LAYER_CARRIED, {}).get("packs", {}))):
        if pack_id not in PACKS:
            continue
        nxt = resolve_next_reboot_leader(state, pack_id)
        rec = _pack_record(state, pack_id)
        if nxt["succession"]:
            rec["fallen"].append({
                "leader": rec["leader"],
                "killer": nxt.get("killer"),
                "reboot_number": old_reboot,
            })
            successions.append({
                "pack_id": pack_id,
                "fallen": rec["leader"],
                "successor": nxt["leader"],
                "territory": nxt["territory"],
            })
        rec["leader"] = nxt["leader"]
        rec["generation"] = nxt["generation"]
        rec["predecessor"] = nxt["predecessor"]
        rec["memory"] = nxt["memory"]
        rec["tweak"] = copy.deepcopy(nxt["tweak"])
        rec["territory"] = nxt["territory"]

    carried = state.setdefault(LAYER_CARRIED, {})
    carried["politics"] = {
        k: {kk: vv for kk, vv in v.items()}
        for k, v in carry_over_politics(state).items()
    }
    carried.setdefault("history", []).append({
        "reboot_number": old_reboot,
        "successions": copy.deepcopy(successions),
    })

    wiped = sorted(state.get(LAYER_WEEKLY, {}).keys())
    state[LAYER_WEEKLY] = {
        "leader_kills": {},
        "quest_progress": {},
        "ground_loot": [],
        "temporary_flags": {},
    }
    state["reboot_number"] = old_reboot + 1
    return {
        "ended_reboot": old_reboot,
        "new_reboot": old_reboot + 1,
        "wiped": wiped,
        "successions": successions,
    }


def memory_summary(state):
    """Plain overview of the three layers, for builders and wizards."""
    return {
        "reboot_number": state.get("reboot_number", 1),
        LAYER_WEEKLY: sorted(state.get(LAYER_WEEKLY, {}).keys()),
        LAYER_CARRIED: sorted(state.get(LAYER_CARRIED, {}).keys()),
        LAYER_LEGACY: sorted(state.get(LAYER_LEGACY, {}).keys()),
    }
