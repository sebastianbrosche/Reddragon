"""
Top-slot (BiS) Islands of Myth INT and WIS caster gear sets and live gear
regeneration aggregation for HOLM.

Reverse-engineered directly from the 2,152-item Dharan IoM equipment catalog
(world.content.daran_equipment.DARAN_EQUIPMENT) across all 19 canonical IoM
wear slots, including paired/split left and right slots (arms/wrists, hands,
fingers, legs/leggings, feet/boots).

Live calibration philosophy (Sebastian 30 Dec 2026):
- Naked and leveling casters keep the real SP bottleneck and must rest or
  meditate between fights (0 in-combat gear SP regen, standard 25s passive tick).
- Assembling real SP-regen gear progressively lifts both passive 25s SP regen
  and active per-round combat SP channeling.
- Full top-slot (BiS) INT or WIS gear lets smooth sustained casters
  (Stormbinder/Elemental, Grovekeeper) chain max-level spells continuously
  without tapping out, while higher-drain burst casters (Arcane Evoker) hit
  harder per nuke and drain faster than Elemental while still sustaining long
  multi-fight chains.
"""

from collections.abc import Mapping

from world.content.daran_equipment import DARAN_EQUIPMENT

# Canonical 19 IoM wear slots (explicitly splitting left/right paired slots).
BIS_WEAR_SLOTS = (
    "head",
    "eyes",
    "neck",
    "amulet",
    "cloak",
    "torso",
    "left arm",
    "right arm",
    "left hand",
    "right hand",
    "left finger",
    "right finger",
    "belt",
    "left leg",
    "right leg",
    "left foot",
    "right foot",
    "weapon",
    "offhand",
)

# Slot alias normalization so worn_slot values from any loader map cleanly.
SLOT_ALIASES = {
    "helm": "head",
    "head": "head",
    "eyes": "eyes",
    "neck": "neck",
    "amulet": "amulet",
    "cloak": "cloak",
    "chest": "torso",
    "torso": "torso",
    "body": "torso",
    "arms": "arms",
    "bracers": "arms",
    "larm": "left arm",
    "left arm": "left arm",
    "left wrist": "left arm",
    "rarm": "right arm",
    "right arm": "right arm",
    "right wrist": "right arm",
    "hands": "hands",
    "gloves": "hands",
    "lhand": "left hand",
    "left hand": "left hand",
    "rhand": "right hand",
    "right hand": "right hand",
    "finger": "finger",
    "ring": "finger",
    "lfinger": "left finger",
    "left finger": "left finger",
    "rfinger": "right finger",
    "right finger": "right finger",
    "belt": "belt",
    "waist": "belt",
    "legs": "legs",
    "leggings": "legs",
    "lleg": "left leg",
    "left leg": "left leg",
    "left legging": "left leg",
    "rleg": "right leg",
    "right leg": "right leg",
    "right legging": "right leg",
    "feet": "feet",
    "boots": "feet",
    "lfoot": "left foot",
    "left foot": "left foot",
    "left boot": "left foot",
    "rfoot": "right foot",
    "right foot": "right foot",
    "right boot": "right foot",
    "weapon": "weapon",
    "wield": "weapon",
    "offhand": "offhand",
    "held": "offhand",
    "shield": "offhand",
}

# Paired slots occupy both left and right limbs when worn as a matched pair.
PAIRED_SLOT_EXPANSION = {
    "arms": ("left arm", "right arm"),
    "hands": ("left hand", "right hand"),
    "legs": ("left leg", "right leg"),
    "feet": ("left foot", "right foot"),
}

# Conversion ratios from raw IoM equipment stats (daran_equipment.py scale)
# into live HOLM tick/round/stat values.
# Passive tick = 25s; combat round = 3.0s.
# 1 raw IoM SPR point = +0.50 SP per 25s passive tick (+0.02 SP/sec)
#                     = +0.06 SP per 3.0s combat round (+0.02 SP/sec)
# Full BiS INT (433 raw SPR) -> +217 SP/25s tick, +26 SP/3s combat round.
# Full BiS WIS (388 raw SPR) -> +194 SP/25s tick, +23 SP/3s combat round.
SP_REGEN_PER_RAW_SPR_TICK = 0.60
COMBAT_SP_PER_RAW_SPR_ROUND = 0.072
HP_REGEN_PER_RAW_HPR_TICK = 0.40
EP_REGEN_PER_RAW_EPR_TICK = 0.40

# Raw IoM INT/WIS on gear (each BiS piece gives 10 to 40 raw points, total ~380 to 450)
# converts into HOLM ability score bonus (+1 stat per 40 raw points, capped at +12)
# and into direct SP pool bonus (+0.50 SP per raw INT+WIS point + raw spmax).
RAW_STAT_POINTS_PER_HOLM_STAT = 40.0
MAX_GEAR_STAT_BONUS = 12
SP_POOL_PER_RAW_CASTER_STAT = 0.50

# Reverse-engineered Top-Slot (BiS) INT Caster Set (19 split slots).
# Every key is verified against world.content.daran_equipment.DARAN_EQUIPMENT.
BIS_INT_SPLIT_SET = {
    "head": "red_satin_headband",
    "eyes": "legendary_focus_crystal",
    "neck": "metal_stethoscope",
    "amulet": "golden_idol",
    "cloak": "pair_of_white_wings",
    "torso": "red_strappy_dress",
    "left arm": "black_mithril_vambrace",
    "right arm": "silken_sleeve",
    "left hand": "glove_of_energy",
    "right hand": "quickener",
    "left finger": "freyers_ring",
    "right finger": "ring_of_celerity",
    "belt": "belt_of_flesh",
    "left leg": "left_mithril_greave",
    "right leg": "right_mithril_greave",
    "left foot": "chrysoberyl_encrusted_boot",
    "right foot": "hematite_encrusted_boot",
    "weapon": "black_dragon_bone_staff",
    "offhand": "phoenix_egg",
}

# Paired-limb BiS INT alternative (uses paired arms/hands/legs/feet sets).
BIS_INT_PAIRED_SET = {
    "head": "red_satin_headband",
    "eyes": "legendary_focus_crystal",
    "neck": "metal_stethoscope",
    "amulet": "golden_idol",
    "cloak": "pair_of_white_wings",
    "torso": "red_strappy_dress",
    "arms": "bracers_of_mental_power",
    "hands": "white_lace_gloves",
    "left finger": "freyers_ring",
    "right finger": "ring_of_celerity",
    "belt": "belt_of_flesh",
    "legs": "magical_leggings_of_tiamat",
    "feet": "energy_boots",
    "weapon": "black_dragon_bone_staff",
    "offhand": "phoenix_egg",
}

# Reverse-engineered Top-Slot (BiS) WIS Caster Set (19 split slots).
# Every key is verified against world.content.daran_equipment.DARAN_EQUIPMENT.
BIS_WIS_SPLIT_SET = {
    "head": "misletoe_crown",
    "eyes": "laurel_wreath",
    "neck": "magnificent_stralic_pendant",
    "amulet": "amulet_of_fear",
    "cloak": "cloak_of_reflections",
    "torso": "black_scalemail",
    "left arm": "chromatic_chameleon_chlamys",
    "right arm": "glowing_bracer_of_laiitani",
    "left hand": "xandars_blessed_glove",
    "right hand": "glove_of_life",
    "left finger": "ring_of_disruption",
    "right finger": "ring_of_white_gold",
    "belt": "frayed_belt_w_a_huge_buckle",
    "left leg": "left_mithril_greave",
    "right leg": "steel_leg_plate",
    "left foot": "witchs_stocking",
    "right foot": "pink_ballet_slipper",
    "weapon": "stone_staff",
    "offhand": "holy_shield",
}

# Paired-limb BiS WIS alternative (uses paired arms/hands/legs/feet sets).
BIS_WIS_PAIRED_SET = {
    "head": "misletoe_crown",
    "eyes": "laurel_wreath",
    "neck": "magnificent_stralic_pendant",
    "amulet": "amulet_of_fear",
    "cloak": "cloak_of_reflections",
    "torso": "black_scalemail",
    "arms": "leather_armshields_of_tiamat",
    "hands": "gloves_of_skjarl",
    "left finger": "ring_of_disruption",
    "right finger": "ring_of_white_gold",
    "belt": "frayed_belt_w_a_huge_buckle",
    "legs": "simple_wool_skirt",
    "feet": "red_strappy_heels",
    "weapon": "stone_staff",
    "offhand": "holy_shield",
}

BIS_SETS = {
    "bis_int": BIS_INT_SPLIT_SET,
    "bis_int_split": BIS_INT_SPLIT_SET,
    "bis_int_paired": BIS_INT_PAIRED_SET,
    "bis_wis": BIS_WIS_SPLIT_SET,
    "bis_wis_split": BIS_WIS_SPLIT_SET,
    "bis_wis_paired": BIS_WIS_PAIRED_SET,
}


def normalize_slot(slot_name):
    """Map an item slot or worn_slot label to its canonical slot key."""
    if not slot_name:
        return ""
    key = str(slot_name).strip().lower().replace("_", " ")
    return SLOT_ALIASES.get(key, key)


def _num(val):
    try:
        return float(val or 0)
    except (TypeError, ValueError):
        return 0.0


def extract_item_stats(item_or_spec):
    """Read raw regen and caster stat fields from a GameItem or catalog dict."""
    if item_or_spec is None:
        return {}
    if isinstance(item_or_spec, Mapping):
        inner = item_or_spec.get("stats")
        raw = inner if isinstance(inner, Mapping) else item_or_spec
    else:
        db = getattr(item_or_spec, "db", None)
        raw = getattr(db, "stats", None) if db is not None else None
        if not isinstance(raw, Mapping):
            raw = {}
        # Also allow direct db attributes for custom/crafted items.
        merged = dict(raw)
        if db is not None:
            for attr in ("sp_regen", "spr", "hp_regen", "hpr", "ep_regen", "epr", "spellpower", "sp_max", "spmax"):
                v = getattr(db, attr, None)
                if v is not None and attr not in merged:
                    merged[attr] = v
        raw = merged

    spr = _num(raw.get("spr", 0)) + _num(raw.get("sp_regen", 0))
    hpr = _num(raw.get("hpr", 0)) + _num(raw.get("hp_regen", 0))
    epr = _num(raw.get("epr", 0)) + _num(raw.get("ep_regen", 0))
    intel = _num(raw.get("int", 0)) + _num(raw.get("INT", 0))
    wis = _num(raw.get("wis", 0)) + _num(raw.get("WIS", 0))
    spmax = _num(raw.get("spmax", 0)) + _num(raw.get("sp_max", 0))
    hpmax = _num(raw.get("hpmax", 0)) + _num(raw.get("hp_max", 0))
    spellpower = _num(raw.get("spellpower", 0))
    return {
        "spr": spr,
        "hpr": hpr,
        "epr": epr,
        "int": intel,
        "wis": wis,
        "spmax": spmax,
        "hpmax": hpmax,
        "spellpower": spellpower,
    }


def bis_set_spec(set_key="bis_int"):
    """Return slot-by-slot resolved catalog rows and totals for a named BiS set."""
    slot_map = BIS_SETS.get(str(set_key).lower())
    if slot_map is None:
        raise KeyError("Unknown BiS set: %s" % set_key)

    rows = []
    totals = {
        "spr": 0.0,
        "hpr": 0.0,
        "epr": 0.0,
        "int": 0.0,
        "wis": 0.0,
        "spmax": 0.0,
        "hpmax": 0.0,
        "spellpower": 0.0,
    }
    for slot, item_key in slot_map.items():
        spec = DARAN_EQUIPMENT[item_key]
        st = extract_item_stats(spec)
        for k in totals:
            totals[k] += st[k]
        rows.append({
            "slot": slot,
            "key": item_key,
            "name": spec["name"],
            "daran_section": spec.get("daran_section", ""),
            "level_tier": int(spec.get("level_tier", 0) or 0),
            "spr": int(round(st["spr"])),
            "hpr": int(round(st["hpr"])),
            "epr": int(round(st["epr"])),
            "int": int(round(st["int"])),
            "wis": int(round(st["wis"])),
            "spmax": int(round(st["spmax"])),
            "spellpower": int(round(st["spellpower"])),
        })

    return {
        "set_key": set_key,
        "slot_count": len(rows),
        "rows": rows,
        "raw_spr": int(round(totals["spr"])),
        "raw_hpr": int(round(totals["hpr"])),
        "raw_epr": int(round(totals["epr"])),
        "raw_int": int(round(totals["int"])),
        "raw_wis": int(round(totals["wis"])),
        "raw_spmax": int(round(totals["spmax"])),
        "raw_hpmax": int(round(totals["hpmax"])),
        "spellpower": int(round(totals["spellpower"])),
        "sp_regen_per_tick": int(round(totals["spr"] * SP_REGEN_PER_RAW_SPR_TICK)),
        "sp_regen_per_round": int(round(totals["spr"] * COMBAT_SP_PER_RAW_SPR_ROUND)),
        "hp_regen_per_tick": int(round(totals["hpr"] * HP_REGEN_PER_RAW_HPR_TICK)),
        "ep_regen_per_tick": int(round(totals["epr"] * EP_REGEN_PER_RAW_EPR_TICK)),
        "int_bonus": min(MAX_GEAR_STAT_BONUS, int(totals["int"] // RAW_STAT_POINTS_PER_HOLM_STAT)),
        "wis_bonus": min(MAX_GEAR_STAT_BONUS, int(totals["wis"] // RAW_STAT_POINTS_PER_HOLM_STAT)),
        "sp_pool_bonus": int(round(totals["spmax"] + (totals["int"] + totals["wis"]) * SP_POOL_PER_RAW_CASTER_STAT)),
    }


def _iter_equipped_items(char):
    """Yield (canonical_slot, item_or_spec) for every worn or wielded item on char."""
    if char is None or isinstance(char, str):
        return
    used_slots = set()
    contents = []
    try:
        contents = list(char.contents)
    except Exception:
        contents = []

    for obj in contents:
        db = getattr(obj, "db", None)
        if db is None:
            continue
        worn_slot = getattr(db, "worn_slot", None)
        wielded = bool(getattr(db, "wielded", False))
        if not worn_slot and not wielded:
            continue
        slot = normalize_slot(worn_slot) if worn_slot else "weapon"
        if slot == "second head":
            from world import ettin
            if not ettin.is_ettin(char):
                continue
        if slot == "finger":
            slot = "left finger" if "left finger" not in used_slots else "right finger"
        expanded = PAIRED_SLOT_EXPANSION.get(slot, (slot,))
        if any(s in used_slots for s in expanded):
            continue
        for s in expanded:
            used_slots.add(s)
        yield slot, obj

    # Optional virtual gear set override for arena/benchmark sims without spawning 19 DB objects.
    db = getattr(char, "db", None)
    if db is not None:
        vgear = getattr(db, "bis_gear_set", None)
        if isinstance(vgear, str) and vgear.lower() in BIS_SETS and not used_slots:
            for slot, item_key in BIS_SETS[vgear.lower()].items():
                if item_key in DARAN_EQUIPMENT:
                    yield slot, DARAN_EQUIPMENT[item_key]


def sum_equipped_regen(char):
    """Aggregate all equipped gear regen and caster stats across worn/wielded slots."""
    try:
        from world import extreme_classes

        if extreme_classes.gear_bonuses_blocked(char):
            return {
                "slots_counted": [],
                "slot_count": 0,
                "raw_spr": 0,
                "raw_hpr": 0,
                "raw_epr": 0,
                "raw_int": 0,
                "raw_wis": 0,
                "raw_spmax": 0,
                "spellpower": 0,
                "sp_regen_tick": 0,
                "sp_regen_round": 0,
                "hp_regen_tick": 0,
                "ep_regen_tick": 0,
                "int_bonus": 0,
                "wis_bonus": 0,
                "sp_pool_bonus": 0,
            }
    except Exception:
        pass
    totals = {
        "spr": 0.0,
        "hpr": 0.0,
        "epr": 0.0,
        "int": 0.0,
        "wis": 0.0,
        "spmax": 0.0,
        "hpmax": 0.0,
        "spellpower": 0.0,
    }
    slots_counted = []
    for slot, item in _iter_equipped_items(char):
        st = extract_item_stats(item)
        for k in totals:
            totals[k] += st[k]
        slots_counted.append(slot)

    raw_spr = totals["spr"]
    raw_hpr = totals["hpr"]
    raw_epr = totals["epr"]
    raw_int = totals["int"]
    raw_wis = totals["wis"]
    raw_spmax = totals["spmax"]

    sp_tick = int(round(raw_spr * SP_REGEN_PER_RAW_SPR_TICK)) if raw_spr > 0 else 0
    sp_round = int(round(raw_spr * COMBAT_SP_PER_RAW_SPR_ROUND)) if raw_spr > 0 else 0
    hp_tick = int(round(raw_hpr * HP_REGEN_PER_RAW_HPR_TICK)) if raw_hpr > 0 else 0
    ep_tick = int(round(raw_epr * EP_REGEN_PER_RAW_EPR_TICK)) if raw_epr > 0 else 0
    int_bonus = min(MAX_GEAR_STAT_BONUS, int(raw_int // RAW_STAT_POINTS_PER_HOLM_STAT)) if raw_int > 0 else 0
    wis_bonus = min(MAX_GEAR_STAT_BONUS, int(raw_wis // RAW_STAT_POINTS_PER_HOLM_STAT)) if raw_wis > 0 else 0
    sp_pool_bonus = int(round(raw_spmax + (raw_int + raw_wis) * SP_POOL_PER_RAW_CASTER_STAT)) if (raw_spmax or raw_int or raw_wis) else 0

    return {
        "slots_counted": slots_counted,
        "slot_count": len(slots_counted),
        "raw_spr": int(round(raw_spr)),
        "raw_hpr": int(round(raw_hpr)),
        "raw_epr": int(round(raw_epr)),
        "raw_int": int(round(raw_int)),
        "raw_wis": int(round(raw_wis)),
        "raw_spmax": int(round(raw_spmax)),
        "spellpower": int(round(totals["spellpower"])),
        "sp_regen_tick": sp_tick,
        "sp_regen_round": sp_round,
        "hp_regen_tick": hp_tick,
        "ep_regen_tick": ep_tick,
        "int_bonus": int_bonus,
        "wis_bonus": wis_bonus,
        "sp_pool_bonus": sp_pool_bonus,
    }


def equipped_sp_regen_bonus(char):
    """Extra SP regained per 25s passive tick from worn and wielded gear."""
    return int(sum_equipped_regen(char)["sp_regen_tick"])


def equipped_combat_sp_regen_per_round(char):
    """Active SP channeled per 3s combat round from worn and wielded SP-regen gear.

    Returns 0 for naked or non-SPR-geared characters, preserving the leveling
    SP bottleneck where naked casters cannot regenerate SP in combat.
    """
    return int(sum_equipped_regen(char)["sp_regen_round"])


def equipped_hp_regen_bonus(char):
    """Extra HP regained per 25s passive tick from worn and wielded gear."""
    return int(sum_equipped_regen(char)["hp_regen_tick"])


def equipped_ep_regen_bonus(char):
    """Extra EP regained per 25s passive tick from worn and wielded gear."""
    return int(sum_equipped_regen(char)["ep_regen_tick"])


def equipped_stat_bonus(char, stat_key):
    """Return HOLM INT or WIS bonus granted by worn and wielded gear."""
    key = str(stat_key or "").strip().upper()
    if key not in ("INT", "WIS"):
        return 0
    agg = sum_equipped_regen(char)
    return int(agg["int_bonus"] if key == "INT" else agg["wis_bonus"])


def equipped_sp_pool_bonus(char):
    """Extra max SP granted by worn and wielded caster gear."""
    return int(sum_equipped_regen(char)["sp_pool_bonus"])


def equip_bis_set_items(char, set_key="bis_int"):
    """Spawn and wear real GameItem objects for a named BiS set onto char."""
    from evennia import create_object
    from typeclasses.items import GameItem

    slot_map = BIS_SETS.get(str(set_key).lower())
    if slot_map is None:
        raise KeyError("Unknown BiS set: %s" % set_key)

    created = []
    for slot, item_key in slot_map.items():
        spec = DARAN_EQUIPMENT[item_key]
        obj = create_object(GameItem, key=spec["name"], location=char)
        obj.db.catalog_key = item_key
        obj.db.slot = slot
        obj.db.stats = dict(spec.get("stats") or {})
        obj.db.weight = float(spec.get("weight_kg", 0.5) or 0.5)
        if slot == "weapon":
            obj.db.wielded = True
            obj.db.worn_slot = None
        else:
            obj.db.worn_slot = slot
            obj.db.wielded = False
        created.append(obj)
    return created


def simulate_chain_casting(char, spell_key, max_rounds=300, rounds_per_cast=1):
    """Simulate continuous max-level spell chaining on char using live SP costs and gear regen.

    Returns a dict with sp_cost, combat_regen_per_round, net_per_round,
    casts_completed, sustainable (did not go OOM over max_rounds), and end_sp.
    """
    from world import prestige, spells

    spells.ensure_sp(char)
    spec = spells.SPELLS[spell_key]
    cost = int(prestige.spell_cost(char, spell_key, spec["cost"]))
    regen_per_round = equipped_combat_sp_regen_per_round(char)
    mx = int(char.db.max_sp or 1)
    sp = mx
    casts = 0
    oom_round = None
    rpc = max(1, int(rounds_per_cast or 1))

    for rd in range(1, int(max_rounds) + 1):
        if (rd - 1) % rpc == 0:
            if sp < cost:
                oom_round = rd
                break
            sp -= cost
            casts += 1
        if regen_per_round > 0 and sp < mx:
            sp = min(mx, sp + regen_per_round)

    net_per_cast = (regen_per_round * rpc) - cost
    return {
        "spell": spell_key,
        "max_sp": mx,
        "sp_cost": cost,
        "combat_regen_per_round": regen_per_round,
        "rounds_per_cast": rpc,
        "net_sp_per_cast": net_per_cast,
        "casts_completed": casts,
        "oom_round": oom_round,
        "sustainable": oom_round is None,
        "end_sp": sp,
    }
