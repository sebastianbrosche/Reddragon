"""
Data-Driven Hexing, Dwarf & Troll Contraption Workshops, Mechanical Blender,
Oddworld Ingredients, Snarky Alchemical Duds, Telemetry Logger, and Alchemy
Journal for HOLM (Wave F).

Catalog lives in data/hexing_catalog.json (structured to scale to hundreds).
Every weird or unrecognized player experiment logs a JSON line to
data/hex_experiments.jsonl so player ideas can become real recipes later.
"""

import hashlib
import json
import os
import time

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

GAME_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(GAME_ROOT, "data", "hexing_catalog.json")
TELEMETRY_PATH = os.path.join(GAME_ROOT, "data", "hex_experiments.jsonl")

WORKSHOP_TAG = "wavef_workshop_id"
WORKSHOP_ROOM_ID = "dwarf_troll_contraption_workshop"

_CATALOG_CACHE = None


def load_catalog(force=False):
    global _CATALOG_CACHE
    if _CATALOG_CACHE is not None and not force:
        return _CATALOG_CACHE
    try:
        with open(CATALOG_PATH, "r", encoding="utf-8") as fh:
            _CATALOG_CACHE = json.load(fh)
    except Exception:
        _CATALOG_CACHE = {"version": 1, "duds": {}, "recipes": [], "workshop_items": []}
    return _CATALOG_CACHE


def log_hex_experiment(char, command, args_text, result_tag="unrecognized", extra=None):
    """Append a structured JSON line to data/hex_experiments.jsonl."""
    try:
        os.makedirs(os.path.dirname(TELEMETRY_PATH), exist_ok=True)
        entry = {
            "ts": int(time.time()),
            "character": getattr(char, "key", "unknown") if char else "unknown",
            "command": str(command or ""),
            "args": str(args_text or ""),
            "room": getattr(getattr(char, "location", None), "key", "") if char else "",
            "result": str(result_tag or ""),
        }
        if isinstance(extra, dict):
            entry.update(extra)
        with open(TELEMETRY_PATH, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=True) + "\n")
        return True
    except Exception:
        return False


def get_alchemy_mastery(char):
    """Return raw Alchemy Mastery (0..100) for char."""
    if char is None:
        return 0
    best = 0
    try:
        from world import prestige
        for key in ("alchemy", "mastery of alchemy", "mastery_of_alchemy", "brewing"):
            val = int(prestige.mastery(char, key) or 0)
            if val > best:
                best = val
    except Exception:
        pass
    try:
        raw = int(getattr(char.db, "alchemy_mastery", 0) or 0)
        if raw > best:
            best = raw
    except Exception:
        pass
    return max(0, min(100, best))


def dud_tooltip_text(obj, looker):
    """
    Return progressive snarky tooltip for an Alchemical Dud item based on
    looker's Alchemy Mastery + King's Grace discount.
    Returns None if obj is not an Alchemical Dud.
    """
    dud_id = getattr(obj.db, "alchemical_dud_id", None)
    if not dud_id:
        return None
    duds = load_catalog().get("duds", {})
    spec = duds.get(dud_id)
    if not spec:
        return None

    raw_pct = get_alchemy_mastery(looker)
    grace_bonus = 0
    whisper = ""
    if looker is not None:
        try:
            from world import kings_grace
            grace_bonus = kings_grace.effective_mastery_bonus(looker)
            if grace_bonus > 0:
                whisper = kings_grace.sovereign_whisper(looker, context_kind="tooltip")
        except Exception:
            pass

    eff_pct = min(100, raw_pct + grace_bonus)

    if eff_pct >= 80:
        body = spec.get("master_desc", spec.get("low_desc", ""))
        tier_label = "Master"
    elif eff_pct >= 40:
        body = spec.get("mid_desc", spec.get("low_desc", ""))
        tier_label = "Mid"
    else:
        body = spec.get("low_desc", "")
        tier_label = "Low"

    lines = [
        "|c%s|n" % obj.key,
        body,
    ]
    if eff_pct >= 80 and raw_pct < 80 and whisper:
        lines.append(whisper)
    if grace_bonus > 0:
        lines.append(
            "|w[Alchemy Appraisal: %s tier | Raw %d%% + King's Grace %d%% = %d%%]|n"
            % (tier_label, raw_pct, grace_bonus, eff_pct)
        )
    else:
        lines.append("|w[Alchemy Appraisal: %s tier | Alchemy Mastery %d%%]|n" % (tier_label, raw_pct))
    return "\n".join(lines)


def create_dud_object(dud_id, location):
    duds = load_catalog().get("duds", {})
    spec = duds.get(dud_id)
    if not spec:
        # Fallback to first dud
        dud_id, spec = next(iter(duds.items()))
    obj = create_object(
        "typeclasses.objects.Object",
        key=spec["key"],
        aliases=list(spec.get("aliases", [])) + [dud_id],
        location=location,
    )
    obj.db.alchemical_dud_id = dud_id
    obj.db.desc = spec.get("low_desc", "A suspicious alchemical dud.")
    return obj


def spawn_workshop_item(item_query, location):
    """Create a workshop item by key or alias into location. Returns (obj, spec) or (None, None)."""
    q = str(item_query or "").strip().lower()
    for spec in load_catalog().get("workshop_items", []):
        names = [spec["key"].lower()] + [a.lower() for a in spec.get("aliases", [])]
        if q in names or any(q in n for n in names):
            obj = create_object(
                "typeclasses.objects.Object",
                key=spec["key"],
                aliases=list(spec.get("aliases", [])),
                location=location,
            )
            obj.db.desc = spec.get("desc", "")
            obj.db.maker = spec.get("maker", "Workshop")
            if spec.get("tool_type"):
                obj.db.tool_type = spec["tool_type"]
            if spec.get("reagent_key"):
                obj.db.reagent_key = spec["reagent_key"]
            if spec.get("hex_item"):
                obj.db.hex_item = spec["hex_item"]
            if spec.get("insulated"):
                obj.db.insulated = True
                obj.db.slot = spec.get("slot", "feet")
                obj.db.armor = int(spec.get("armor", 2))
                obj.db.item_type = "armor"
            return obj, spec
    return None, None


def ensure_workshop_room():
    """Ensure the Dwarf & Troll Contraption Workshop exists and is linked from Valenholm."""
    found = search_object_by_tag(key=WORKSHOP_ROOM_ID, category=WORKSHOP_TAG)
    room = found[0] if found else None
    if room is None:
        room = create_object("typeclasses.rooms.Room", key="Dwarf & Troll Contraption Workshop")
        room.tags.add(WORKSHOP_ROOM_ID, category=WORKSHOP_TAG)
    room.db.desc = (
        "Brass gears tick beside crude iron bone-grinders in this noisy Valenholm workshop. "
        "Thrain Ironcog, a Dwarf tinker in vulcanized rubber boots, argues loudly with Grulk "
        "Slagthumb, a Troll welder stirring a pot of volatile catalyst. Shelves hold mechanical "
        "blenders, insulated boots, and preserved Oddworld curios. Type 'workshop' to browse or "
        "'buy <item>' to purchase."
    )
    room.db.is_contraption_workshop = True

    # Anchor off Tidebell Square (or Longship Row / Adventurers' Guild entrance)
    anchor = None
    for tag_key, cat in (("I_15_26", "illium_id"), ("adv_guild_entrance", "iom_id")):
        res = search_object_by_tag(key=tag_key, category=cat)
        if res:
            anchor = res[0]
            break
    if anchor is not None and anchor != room:
        ex_in = search_object_by_tag(key="exit_to_workshop", category=WORKSHOP_TAG)
        if not ex_in:
            ex = create_object(
                "typeclasses.exits.Exit",
                key="workshop",
                aliases=["contraption workshop", "tinker", "dwarf workshop"],
                location=anchor,
                destination=room,
            )
            ex.tags.add("exit_to_workshop", category=WORKSHOP_TAG)
        ex_out = search_object_by_tag(key="exit_from_workshop", category=WORKSHOP_TAG)
        if not ex_out:
            ex2 = create_object(
                "typeclasses.exits.Exit",
                key="out",
                aliases=["leave", "square", "back"],
                location=room,
                destination=anchor,
            )
            ex2.tags.add("exit_from_workshop", category=WORKSHOP_TAG)
    return room


def render_workshop_catalog():
    lines = ["|Y=== Dwarf & Troll Contraption Workshop ===|n"]
    for spec in load_catalog().get("workshop_items", []):
        lines.append(
            "  |w%-28s|n  |y%3d copper|n  [%s] %s"
            % (spec["key"], int(spec["cost"]), spec.get("maker", ""), spec.get("kind", ""))
        )
    lines.append("Type |wbuy <item>|n while inside the workshop to purchase.")
    return "\n".join(lines)


def buy_workshop_item(char, query):
    if char is None or char.location is None:
        return False, "You are nowhere.", None
    if not getattr(char.location.db, "is_contraption_workshop", False):
        return False, "Visit the Dwarf & Troll Contraption Workshop ('workshop' from Tidebell Square) to buy contraptions.", None

    q = str(query or "").strip().lower()
    matched = None
    for spec in load_catalog().get("workshop_items", []):
        names = [spec["key"].lower()] + [a.lower() for a in spec.get("aliases", [])]
        if q in names or any(q in n for n in names):
            matched = spec
            break
    if not matched:
        return False, "Thrain squints at you. 'Never heard of %s. Type workshop to see the shelves.'" % query, None

    cost = int(matched.get("cost", 10))
    coins = int(getattr(char.db, "coins", 0) or 0)
    if coins < cost:
        return False, "You need %d copper for %s (you have %d)." % (cost, matched["key"], coins), None
    char.db.coins = coins - cost
    obj, _ = spawn_workshop_item(matched["key"], char)
    return True, "Thrain hands you |c%s|n for %d copper." % (obj.key, cost), obj


# ---------------------------------------------------------------------------
# PERSISTENT ALCHEMY JOURNAL
# ---------------------------------------------------------------------------

def record_journal(char, result_key, ingredients=None, discovered_use=False):
    if char is None or not result_key:
        return
    journal = dict(getattr(char.db, "alchemy_journal", None) or {})
    entry = dict(journal.get(result_key) or {
        "times_made": 0,
        "ingredients": [],
        "discovered_use": False,
    })
    if ingredients:
        entry["times_made"] = int(entry.get("times_made", 0)) + 1
        entry["ingredients"] = list(ingredients)
    if discovered_use:
        entry["discovered_use"] = True
    journal[result_key] = entry
    char.db.alchemy_journal = journal


def render_alchemy_journal(char):
    journal = dict(getattr(char.db, "alchemy_journal", None) or {})
    if not journal:
        return (
            "|C=== Alchemy & Hexing Journal ===|n\n"
            "No experiments recorded yet. Grab a mechanical blender and try 'blend <item>' or 'hex <anything>'!"
        )
    duds = load_catalog().get("duds", {})
    lines = ["|C=== Alchemy & Hexing Journal (%d discoveries) ===|n" % len(journal)]
    for k, info in sorted(journal.items()):
        label = duds[k]["key"] if k in duds else k.replace("_", " ")
        used = "|g[Secret Use Discovered]|n" if info.get("discovered_use") else "|w[Use Undiscovered]|n"
        ing = ", ".join(info.get("ingredients") or [])
        lines.append("  |c%-26s|n (made x%d%s) %s" % (
            label, int(info.get("times_made", 0)),
            (": " + ing) if ing else "",
            used,
        ))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# BLENDING (MECHANICAL BLENDER)
# ---------------------------------------------------------------------------

def _has_blender(char):
    if char is None:
        return False
    for obj in char.contents:
        if getattr(obj.db, "tool_type", None) == "blender" or "blender" in (obj.key or "").lower() or "grinder" in (obj.key or "").lower():
            return True
    if char.location:
        for obj in char.location.contents:
            if getattr(obj.db, "tool_type", None) == "blender":
                return True
    return False


def _find_inv_item(char, query):
    q = str(query or "").strip().lower()
    if not q or char is None:
        return None
    for obj in char.contents:
        if obj.key.lower() == q or q in obj.key.lower():
            return obj
        for al in obj.aliases.all():
            if q == str(al).lower() or q in str(al).lower():
                return obj
    return None


def _reagent_token(obj):
    rk = getattr(obj.db, "reagent_key", None)
    if rk:
        return str(rk).strip().lower()
    if getattr(obj.db, "blood_tier", None):
        return "blood"
    return (obj.key or "").strip().lower()


def blend_items(char, item1_query, item2_query=None):
    """Blend 1 or 2 items in a mechanical blender. Always yields a recipe item or named dud."""
    if not _has_blender(char):
        return False, (
            "You need a Dwarven mechanical blender or Troll bone grinder first! "
            "Visit the Dwarf & Troll Contraption Workshop."
        ), None

    obj1 = _find_inv_item(char, item1_query)
    if obj1 is None:
        return False, "You are not carrying '%s'." % item1_query, None

    objs = [obj1]
    if item2_query:
        obj2 = _find_inv_item(char, item2_query)
        if obj2 is None or obj2 is obj1:
            return False, "You are not carrying a second item matching '%s'." % item2_query, None
        objs.append(obj2)

    tokens = sorted(_reagent_token(o) for o in objs)
    names = [o.key for o in objs]

    cat = load_catalog()
    matched_recipe = None
    for rec in cat.get("recipes", []):
        if sorted(str(x).lower() for x in rec.get("ingredients", [])) == tokens:
            matched_recipe = rec
            break

    for o in objs:
        o.delete()

    if matched_recipe:
        rtype = matched_recipe.get("result_type", "dud")
        rkey = matched_recipe["result_key"]
        if rtype == "item":
            out_obj, _ = spawn_workshop_item(rkey.replace("_", " "), char)
            record_journal(char, rkey, ingredients=names)
            log_hex_experiment(char, "blend", " + ".join(names), result_tag="recipe:" + rkey)
            return True, (
                "|gThe mechanical blender whirs, rattles, and produces |c%s|g!|n" % out_obj.key
            ), out_obj
        else:
            dud = create_dud_object(rkey, char)
            record_journal(char, rkey, ingredients=names)
            log_hex_experiment(char, "blend", " + ".join(names), result_tag="dud:" + rkey)
            return True, (
                "|yThe mechanical blender groans violently and spits out a failed concoction: |c%s|y.|n "
                "(Type 'look %s' to inspect it.)" % (dud.key, dud.key)
            ), dud

    # Never "nothing happened": deterministic named dud fallback
    dud_ids = sorted(cat.get("duds", {}).keys())
    digest = int(hashlib.md5(("|".join(tokens)).encode("utf-8")).hexdigest(), 16)
    chosen_id = dud_ids[digest % len(dud_ids)]
    dud = create_dud_object(chosen_id, char)
    record_journal(char, chosen_id, ingredients=names)
    log_hex_experiment(char, "blend", " + ".join(names), result_tag="fallback_dud:" + chosen_id)
    return True, (
        "|yThe gears shriek and cough out an unholy dud: |c%s|y!|n "
        "(Logged to your Alchemy Journal. Type 'look %s' to appraise it.)" % (dud.key, dud.key)
    ), dud


# ---------------------------------------------------------------------------
# HEXING INTERACTIONS (POUR / SMEAR / FEED / HEX)
# ---------------------------------------------------------------------------

def _target_matches(expected, target_text, room, char):
    t = str(target_text or "").strip().lower()
    if expected == "grave":
        if "grave" in t or "mound" in t or "tomb" in t:
            return True
        if room:
            for o in room.contents:
                if "grave" in (o.key or "").lower() or getattr(o.db, "is_grave", False):
                    if not t or t in (o.key or "").lower():
                        return True
        return False
    if expected == "weapon":
        if any(k in t for k in ("blade", "sword", "dagger", "axe", "weapon", "edge", "arrow")):
            return True
        if char:
            for o in char.contents:
                if getattr(o.db, "wielded", False) and t and t in (o.key or "").lower():
                    return True
        return False
    if expected == "cat":
        return "cat" in t or "feline" in t
    if expected == "blood":
        return any(k in t for k in ("blood", "curse", "rune", "sigil", "mark", "chalk"))
    if expected == "ground":
        return any(k in t for k in ("ground", "floor", "puddle", "stone", "water", "room"))
    if expected == "floor":
        return any(k in t for k in ("floor", "ground", "doorway", "threshold", "stone"))
    if expected == "wall":
        return any(k in t for k in ("wall", "stone", "cave", "rock"))
    if expected == "wound":
        return any(k in t for k in ("wound", "self", "me", "arm", "cut"))
    if expected == "corpse":
        return "corpse" in t or "body" in t
    if expected == "door":
        return any(k in t for k in ("door", "lock", "hinge", "iron", "chest"))
    if expected == "key":
        return any(k in t for k in ("key", "seal", "signet"))
    if expected == "mob":
        return bool(t)
    return expected in t


def apply_hex_interaction(char, verb, item_query, target_query):
    """
    Execute pour / smear / feed / hex interactions.
    Always logs to data/hex_experiments.jsonl and checks King's Grace whims.
    """
    room = getattr(char, "location", None)
    obj = _find_inv_item(char, item_query)
    if obj is None:
        log_hex_experiment(char, verb, "%s -> %s" % (item_query, target_query), result_tag="missing_item")
        return False, "You pat your pockets for '%s', but find only lint and misplaced optimism." % item_query

    # Special case: Hydra Potion poured on a corpse!
    if getattr(obj.db, "hex_item", None) == "hydra_potion" or "hydra potion" in (obj.key or "").lower():
        from world import bloodmancer
        corpse = bloodmancer._find_corpse(room, target_query if "corpse" not in target_query.lower() else None)
        if corpse is None:
            log_hex_experiment(char, verb, "%s -> %s" % (obj.key, target_query), result_tag="hydra_no_corpse")
            return False, "Pour the Hydra Potion onto a fallen corpse in the room."
        ok, msg = bloodmancer.pour_hydra_potion(char, obj, corpse)
        log_hex_experiment(char, verb, "%s -> %s" % (obj.key, target_query), result_tag="hydra_planted")
        return ok, msg

    # Special case: Sanguine Elixir drunk
    if verb == "drink" and getattr(obj.db, "is_sanguine_elixir", False):
        from world import bloodmancer
        return bloodmancer.drink_sanguine_elixir(char, obj)

    dud_id = getattr(obj.db, "alchemical_dud_id", None)
    if dud_id:
        spec = load_catalog().get("duds", {}).get(dud_id)
        if verb == "drink":
            obj.delete()
            char.db.hp = max(1, int(getattr(char.db, "hp", 10) or 10) - 1)
            log_hex_experiment(char, "drink", obj.key, result_tag="drank_dud:" + dud_id)
            try:
                from world import kings_grace
                kings_grace.record_whim_action(char, "drink_dud")
            except Exception:
                pass
            return True, (
                "You swallow the %s anyway. Your stomach files a formal complaint (-1 HP), "
                "and somewhere far away the Sovereign laughs." % spec["key"]
            )

        if spec and _target_matches(spec.get("hint_target", ""), target_query, room, char):
            effect = spec.get("payoff_effect", "")
            msg = spec.get("payoff_msg", "Something bizarre happens!")
            obj.delete()
            record_journal(char, dud_id, discovered_use=True)
            log_hex_experiment(char, verb, "%s -> %s" % (spec["key"], target_query), result_tag="payoff:" + effect)

            # Apply real world payoff
            if effect == "summon_grave_spider" and room is not None:
                spider = create_object("typeclasses.characters.Character", key="bound grave-spider", location=room)
                spider.db.is_monster = True
                spider.db.is_ally = True
                spider.db.owner_id = char.id
                spider.db.hp = 45
                spider.db.max_hp = 45
                spider.db.desc = "A pale eight-legged grave-spider woken by alchemical spider sludge."
                try:
                    from world import kings_grace
                    kings_grace.record_whim_action(char, "pour_sludge_grave")
                except Exception:
                    pass
            elif effect in ("coat_weapon_fire", "coat_weapon_venom"):
                char.db.weapon_hex_coat = effect
                char.db.weapon_hex_until = time.time() + 180.0
            elif effect == "cat_reveals_stash":
                char.db.coins = int(getattr(char.db, "coins", 0) or 0) + 25
                try:
                    from world import kings_grace
                    kings_grace.record_whim_action(char, "feed_cat_milk")
                except Exception:
                    pass
            elif effect == "cleanse_blood_mark":
                from world import bloodmancer
                bloodmancer.purify_blood_curse(char)
            elif effect == "charge_wet_ground" and room is not None:
                room.db.wet_until = time.time() + 120.0
            elif effect == "troll_regen_heal":
                max_hp = int(getattr(char.db, "max_hp", 50) or 50)
                char.db.hp = min(max_hp, int(getattr(char.db, "hp", 10) or 10) + 18)
            elif effect == "reveal_uv_markings" and room is not None:
                clue = getattr(room.db, "uv_clue", None)
                if clue:
                    msg += "\n|m[Revealed UV Marking]|n %s" % clue
            return True, "|g%s|n" % msg

    # Unrecognized weird experiment: log telemetry + King's Grace hex whim!
    log_hex_experiment(char, verb, "%s -> %s" % (obj.key, target_query), result_tag="unrecognized_hex")
    try:
        from world import kings_grace
        kings_grace.record_whim_action(char, "hex_experiment")
    except Exception:
        pass
    return False, (
        "You try to %s %s on %s. It fizzles politely and achieves nothing obvious, "
        "though the witches of Valenholm respect the spirit of reckless hexing."
        % (verb, obj.key, target_query or "thin air")
    )
