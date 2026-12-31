"""
Nemesis Monster System for HOLM.

When a monster kills a player (or survives an encounter after wounding one),
promote_nemesis(monster, victim) elevates it into a named Nemesis with a
deadpan epithet, a victim ledger, a growing gold bounty, and a modest adaptive
resistance to the victim's last damage type.

When a Nemesis is finally brought down, on_nemesis_slain(monster, slayer) pays
out the accumulated bounty, drops a named trophy with provenance, and records
the deed in the Reboot Chronicle.
"""

from collections.abc import Mapping
import hashlib
import json
import time

NEMESIS_CONF_KEY = "reddragon_nemesis_ledger"
MAX_NEMESIS_RANK = 10
RESIST_STEP = 0.08
MAX_NEMESIS_RESIST = 0.35
HP_BONUS_PER_RANK = 0.10
MAX_HP_BONUS = 0.50

# Deadpan, literary epithets matching HOLM's tone (22 entries).
NEMESIS_EPITHETS = (
    "the Unapologetic",
    "the Debt Collector",
    "of the Short Memory",
    "the Second Opinion",
    "the Punctual",
    "the Gravemaker",
    "the Quiet Lesson",
    "of the Cold Floor",
    "the Unimpressed",
    "the Final Argument",
    "the Patient",
    "the Uninvited",
    "the Ledger-Keeper",
    "the Grim Reminder",
    "the Last Word",
    "of the Broken Shield",
    "the Indifferent",
    "the Taxman",
    "the Inevitable",
    "the Careful",
    "the Heavy Hand",
    "the Bad Habit",
)


def _load_ledger():
    try:
        from evennia.server.models import ServerConfig
        raw = ServerConfig.objects.conf(NEMESIS_CONF_KEY, default="")
        if raw:
            data = json.loads(raw)
            if isinstance(data, dict):
                data.setdefault("active", {})
                data.setdefault("slain", [])
                return data
    except Exception:
        pass
    return {"active": {}, "slain": []}


def _save_ledger(data):
    try:
        from evennia.server.models import ServerConfig
        ServerConfig.objects.conf(NEMESIS_CONF_KEY, value=json.dumps(data))
    except Exception:
        pass


def clear_ledger():
    """Test helper: reset the persistent Nemesis ledger."""
    _save_ledger({"active": {}, "slain": []})


def is_nemesis(monster):
    if monster is None:
        return False
    db = getattr(monster, "db", None)
    return bool(db is not None and getattr(db, "is_nemesis", False))


def _strip_article(text):
    text = str(text or "").strip()
    low = text.lower()
    for prefix in ("the ", "an ", "a "):
        if low.startswith(prefix):
            return text[len(prefix):].strip()
    return text


def _pick_epithet(monster, victim_name):
    seed = "%s:%s:%s" % (
        getattr(monster, "id", 0) or 0,
        _strip_article(getattr(monster, "key", "beast")),
        victim_name,
    )
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    idx = int.from_bytes(digest[:4], "big") % len(NEMESIS_EPITHETS)
    return NEMESIS_EPITHETS[idx]


def _base_title_name(monster):
    db = getattr(monster, "db", None)
    raw = (
        (getattr(db, "original_key", None) if db else None)
        or (getattr(db, "short_name", None) if db else None)
        or getattr(monster, "key", "creature")
    )
    cleaned = _strip_article(raw)
    if not cleaned:
        cleaned = "Creature"
    return " ".join(w.capitalize() for w in cleaned.split())


def _is_eligible_monster(monster):
    if monster is None or isinstance(monster, str):
        return False
    db = getattr(monster, "db", None)
    if db is None:
        return False
    if getattr(db, "city_guard", False):
        return False
    if getattr(db, "is_monster", False):
        return True
    path = str(getattr(monster, "db_typeclass_path", "") or "")
    return path.endswith("monsters.Monster") or hasattr(monster, "tier_name")


def promote_nemesis(monster, victim, damage_type=None, survived_only=False):
    """Promote a monster to Nemesis (or raise its Nemesis rank) after downing or surviving a player.

    Returns a summary dict, or None if the monster is not eligible.
    """
    if not _is_eligible_monster(monster):
        return None

    db = monster.db
    victim_name = (
        victim.strip() if isinstance(victim, str)
        else str(getattr(victim, "key", "") or "").strip()
    )
    if not victim_name:
        victim_name = "an unnamed adventurer"

    prev_rank = int(getattr(db, "nemesis_rank", 0) or 0)
    new_rank = min(MAX_NEMESIS_RANK, prev_rank + 1)

    victims = list(getattr(db, "nemesis_victims", None) or [])
    victims.append(victim_name)

    if not getattr(db, "is_nemesis", False):
        db.original_key = getattr(db, "original_key", None) or monster.key
        epithet = _pick_epithet(monster, victim_name)
        base_name = _base_title_name(monster)
        nemesis_name = "%s, %s" % (base_name, epithet)
        nid = "nem_%s_%d" % (getattr(monster, "id", 0) or int(time.time()), int(time.time()))
        db.is_nemesis = True
        db.nemesis_id = nid
        db.nemesis_epithet = epithet
        db.nemesis_name = nemesis_name
        db.proper_name = True
        monster.key = nemesis_name
        db.short_name = nemesis_name
    else:
        epithet = getattr(db, "nemesis_epithet", "the Unapologetic")
        nemesis_name = getattr(db, "nemesis_name", monster.key)
        nid = getattr(db, "nemesis_id", None) or ("nem_%s" % (getattr(monster, "id", 0) or 0))
        db.nemesis_id = nid

    db.nemesis_rank = new_rank
    db.nemesis_victims = victims

    # Accumulate bounty gold cleanly (smaller bump if it only survived a wounding encounter).
    level = max(1, int(getattr(db, "level", 1) or 1))
    gain = max(50, level * 25) + 75 * new_rank
    if survived_only:
        gain = max(25, gain // 2)
    bounty = int(getattr(db, "nemesis_bounty_gold", 0) or 0) + gain
    db.nemesis_bounty_gold = bounty

    # Adaptive resistance to the victim's last damage type.
    if not damage_type:
        vdb = getattr(victim, "db", None) if not isinstance(victim, str) else None
        damage_type = (
            (getattr(vdb, "last_damage_type", None) if vdb else None)
            or getattr(db, "last_damage_type", None)
            or "physical"
        )
    dtype = str(damage_type).strip().lower() or "physical"
    nem_res = dict(getattr(db, "nemesis_resistances", None) or {})
    new_res = round(min(MAX_NEMESIS_RESIST, float(nem_res.get(dtype, 0.0)) + RESIST_STEP), 4)
    nem_res[dtype] = new_res
    db.nemesis_resistances = nem_res

    # Merge into db.resistances if the monster uses a resistance dict.
    existing_res = getattr(db, "resistances", None)
    if isinstance(existing_res, Mapping):
        merged = dict(existing_res)
        merged[dtype] = max(float(merged.get(dtype, 0.0)), new_res)
        db.resistances = merged
    else:
        db.resistances = dict(nem_res)

    # Modest, bounded HP bump (capped at +50% over base max_hp).
    base_max_hp = int(getattr(db, "nemesis_base_max_hp", 0) or getattr(db, "max_hp", 0) or 0)
    if base_max_hp > 0:
        db.nemesis_base_max_hp = base_max_hp
        bonus = min(MAX_HP_BONUS, HP_BONUS_PER_RANK * new_rank)
        new_max = max(base_max_hp, int(round(base_max_hp * (1.0 + bonus))))
        db.max_hp = new_max
        db.hp = new_max

    loc = getattr(monster, "location", None)
    loc_name = getattr(loc, "key", "unknown grounds") if loc is not None else "unknown grounds"

    ledger = _load_ledger()
    ledger["active"][nid] = {
        "nemesis_id": nid,
        "monster_dbref": getattr(monster, "id", None),
        "name": nemesis_name,
        "epithet": epithet,
        "rank": new_rank,
        "victims": list(victims),
        "bounty_gold": bounty,
        "resistances": dict(nem_res),
        "location": loc_name,
        "updated_at": int(time.time()),
    }
    _save_ledger(ledger)

    return {
        "nemesis_id": nid,
        "name": nemesis_name,
        "epithet": epithet,
        "rank": new_rank,
        "victims": list(victims),
        "bounty_gold": bounty,
        "resistance_added": {dtype: new_res},
        "location": loc_name,
    }


def _create_trophy(nemesis_name, victims, slayer, kill_room):
    """Spawn a named trophy GameItem with provenance."""
    from evennia.utils.create import create_object
    from world import item_history

    dest = slayer if slayer is not None else kill_room
    trophy_key = "trophy of %s" % nemesis_name
    trophy = create_object("typeclasses.items.GameItem", key=trophy_key, location=dest)
    trophy.db.category = "trophy"
    trophy.db.rarity = "rare"
    trophy.db.nemesis_trophy = True
    trophy.db.weight = 0.8
    trophy.db.desc = (
        "A grim keepsake taken from %s. It still smells faintly of bad odds and unfinished business."
        % nemesis_name
    )
    if victims:
        note = "Claimed from %s (%d fallen: %s)." % (
            nemesis_name,
            len(victims),
            ", ".join(victims[:5]),
        )
    else:
        note = "Claimed from %s." % nemesis_name
    item_history.set_origin_note(trophy, note)
    if slayer is not None:
        item_history.record_owner(trophy, slayer, force=True)
    return trophy


def on_nemesis_slain(monster, slayer=None):
    """Pay bounty, drop named trophy, update ledger, and record in Chronicle.

    Returns a summary dict, or None if monster is not a Nemesis.
    """
    if not is_nemesis(monster):
        return None
    db = monster.db
    if getattr(db, "nemesis_settled", False):
        return None
    db.nemesis_settled = True

    nemesis_name = getattr(db, "nemesis_name", None) or monster.key
    nid = getattr(db, "nemesis_id", None)
    bounty = int(getattr(db, "nemesis_bounty_gold", 0) or 0)
    rank = int(getattr(db, "nemesis_rank", 1) or 1)
    victims = list(getattr(db, "nemesis_victims", None) or [])
    slayer_name = (
        slayer.strip() if isinstance(slayer, str)
        else str(getattr(slayer, "key", "") or "an unknown hand").strip()
    ) if slayer is not None else "an unknown hand"

    # Pay gold bounty to slayer if it is a character object.
    if slayer is not None and not isinstance(slayer, str) and getattr(slayer, "db", None) is not None:
        slayer.db.gold = int(getattr(slayer.db, "gold", 0) or 0) + bounty
        try:
            slayer.msg(
                "|y[Bounty]|n You brought down %s (Rank %d) and collected %d gold."
                % (nemesis_name, rank, bounty)
            )
        except Exception:
            pass

    kill_room = getattr(monster, "location", None)
    trophy = None
    try:
        trophy = _create_trophy(
            nemesis_name,
            victims,
            slayer if (slayer is not None and not isinstance(slayer, str)) else None,
            kill_room,
        )
    except Exception:
        trophy = None

    # Update persistent ledger.
    ledger = _load_ledger()
    if nid and nid in ledger["active"]:
        ledger["active"].pop(nid, None)
    else:
        for k, entry in list(ledger["active"].items()):
            if entry.get("name") == nemesis_name:
                ledger["active"].pop(k, None)
    ledger["slain"].append({
        "nemesis_id": nid,
        "name": nemesis_name,
        "rank": rank,
        "victims": victims,
        "bounty_gold": bounty,
        "slayer": slayer_name,
        "slain_at": int(time.time()),
    })
    ledger["slain"] = ledger["slain"][-30:]
    _save_ledger(ledger)

    # Record in the Reboot Chronicle.
    try:
        from world import chronicle
        chronicle.record_nemesis_slain(
            slayer_name=slayer_name,
            nemesis_name=nemesis_name,
            bounty_gold=bounty,
            victim_count=len(victims),
        )
    except Exception:
        pass

    return {
        "nemesis_id": nid,
        "nemesis_name": nemesis_name,
        "slayer_name": slayer_name,
        "bounty_gold": bounty,
        "rank": rank,
        "victims": victims,
        "trophy": trophy,
    }


def active_nemeses():
    """Return active Nemesis entries sorted by bounty descending."""
    ledger = _load_ledger()
    items = list((ledger.get("active") or {}).values())
    items.sort(key=lambda e: (-int(e.get("bounty_gold", 0)), -int(e.get("rank", 1)), e.get("name", "")))
    return items


def slain_nemeses(limit=10):
    """Return most recently slain Nemesis entries, newest first."""
    ledger = _load_ledger()
    items = list(ledger.get("slain") or [])
    items.reverse()
    return items[: max(1, int(limit))]


def render_nemesis_board():
    """Format the active and recently slain Nemesis bounty board."""
    active = active_nemeses()
    slain = slain_nemeses(limit=5)
    lines = ["|yActive Nemesis Bounties|n"]
    if not active:
        lines.append("No active Nemeses are currently on the ledger. Either everyone is being careful, or nobody is exploring.")
    else:
        for entry in active:
            victims = entry.get("victims") or []
            vtext = ", ".join(victims[-3:]) if victims else "none recorded"
            res = entry.get("resistances") or {}
            rtext = ", ".join("%s %d%%" % (k, int(round(v * 100))) for k, v in sorted(res.items()))
            extra = (" | resists: " + rtext) if rtext else ""
            lines.append(
                "  %s (Rank %d) | Bounty: %d gold | Seen: %s | Fallen: %s%s"
                % (
                    entry.get("name", "Unknown"),
                    int(entry.get("rank", 1)),
                    int(entry.get("bounty_gold", 0)),
                    entry.get("location", "unknown"),
                    vtext,
                    extra,
                )
            )
    if slain:
        lines.append("")
        lines.append("Recently Settled:")
        for entry in slain:
            lines.append(
                "  %s (Rank %d) fell to %s for %d gold."
                % (
                    entry.get("name", "Unknown"),
                    int(entry.get("rank", 1)),
                    entry.get("slayer", "someone"),
                    int(entry.get("bounty_gold", 0)),
                )
            )
    return "\n".join(lines)
