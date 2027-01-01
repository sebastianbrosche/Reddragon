"""
Equipment, inventory, keep and consumable commands for HOLM.

  get / take        pick items up from the ground
  drop              put items down (kept items are protected)
  keep / unkeep     mark items so they cannot be dropped
  wear / remove     put on and take off armor
  wield / unwield   ready and put away weapons
  eq / equipment    framed equipment box
  i / inv           grouped inventory with weights in kg
  drink, quaff, sip, use, apply, rub, eat, hold
                    consumable verbs. A wrong verb answers with the right one.

All weights are metric (kg), all weapon lengths metric (m).
"""

from evennia import Command

from commands.targeting import parse_query, resolve, visible_candidates, match_candidates
from typeclasses.items import PAIRED_SLOT_CONFLICTS, SLOT_ORDER, is_game_item, normalize_slot_name
from commands.targeting import is_food
from world import equipment_display

BODY_WEIGHT_KG = 49
MAX_TOTAL_KG = 178  # about 393 lbs, keeps the old 43% capacity feel

WEAR_SLOTS_MULTI = {
    "finger": ["left finger", "right finger"],
    "foot": ["left foot", "right foot"],
}

CONSUMABLE_VERBS = {
    "potion": ["drink", "quaff", "sip"],
    "flask": ["drink", "sip", "quaff"],
    "balm": ["apply", "use", "rub"],
}

NUMBER_WORDS = {
    1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six",
    7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten",
}


# ---------------------------------------------------------------- helpers
def carried(caller):
    return [o for o in caller.contents if is_game_item(o)]


def room_items(caller):
    if not caller.location:
        return []
    return [o for o in caller.location.contents if is_game_item(o)]


def is_takeable(obj, caller):
    if obj.destination is not None:
        return False
    if obj.has_account:
        return False
    if obj.is_typeclass("typeclasses.characters.Character", exact=False):
        return False
    # Check the get lock directly. Builders and superusers bypass access()
    # checks, but fixed scenery (get:false()) must stay on the ground for them too.
    try:
        if any(str(lock).replace(" ", "").lower() == "get:false()" for lock in obj.locks.all()):
            return False
    except Exception:
        pass
    return obj.access(caller, "get")


def takeable_in_room(caller):
    if not caller.location:
        return []
    return [o for o in caller.location.contents if is_takeable(o, caller)]


def fmt_kg(value):
    value = round(float(value or 0), 1)
    return ("%g" % value)


def item_weight(obj):
    try:
        return float(obj.db.weight or 0) if is_game_item(obj) else 0.0
    except Exception:
        return 0.0


def _join_or(options):
    quoted = ["'%s'" % o for o in options]
    if len(quoted) <= 1:
        return "".join(quoted)
    if len(quoted) == 2:
        return " or ".join(quoted)
    return ", ".join(quoted[:-1]) + " or " + quoted[-1]


def proper_verbs(item):
    """Verbs that make sense for this item, preferred first."""
    ctype = item.db.consumable_type
    if ctype == "food":
        return ["eat"]
    if ctype == "balm":
        return ["apply", "use"]
    if ctype in CONSUMABLE_VERBS:
        return [CONSUMABLE_VERBS[ctype][0]]
    if item.db.category == "weapon":
        return ["wield"]
    if item.db.category == "armor":
        if (item.db.slot or "") == "held":
            return ["wear"]
        return ["wear"]
    return ["la"]


def wrong_verb_message(verb, typed, item):
    options = ["%s %s" % (v, typed) for v in proper_verbs(item)]
    return "'%s %s' is not a proper command. Try %s instead." % (verb, typed, _join_or(options))


def not_found(caller, typed, where):
    caller.msg("You %s no %s." % (where, typed))


def resolve_one(caller, typed, pool):
    obj, err, q = resolve(caller, typed, pool)
    if q.all:
        return None, q
    return obj, q


def resolve_targets(caller, typed, pool):
    """Return (list, query). Handles all / all <noun> / ordinals / articles."""
    q = parse_query(typed)
    if q.all:
        if not q.all_noun:
            return list(pool), q
        return match_candidates(pool, q.all_noun), q
    obj, err, q = resolve(caller, typed, pool)
    return ([obj] if obj else []), q


def announce(caller, me, others):
    caller.msg(me)
    if caller.location:
        caller.location.msg_contents(others, exclude=[caller])



def coin_phrase(gold, silver, bronze):
    parts = []
    if gold:
        parts.append("%d gold" % gold)
    if silver:
        parts.append("%d silver" % silver)
    if bronze or not parts:
        parts.append("%d bronze" % bronze)
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def take_coin_piles(caller, piles):
    """Pick up one or more coin piles and add them to the purse in one line."""
    from world import combat

    combat.ensure_player_stats(caller)
    gold = silver = bronze = 0
    for pile in piles:
        gold += int(getattr(pile.db, "gold", 0) or 0)
        silver += int(getattr(pile.db, "silver", 0) or 0)
        bronze += int(getattr(pile.db, "bronze", 0) or 0)
        pile.delete()
    from world import shop_economy
    gold = gold + silver + bronze
    shop_economy.add_purse(caller, gold)
    announce(caller, "You pick up %d gold." % gold,
             "%s picks up some coins." % caller.key)

EMPTY_GET_ALL_LINES = (
    "There is nothing here to pick up.",
    "Nothing here worth grabbing.",
    "The floor is disappointingly empty.",
    "You reach for everything. There is nothing here.",
    "Nothing to take. Just dust and your ambitions.",
    "You sweep the ground and come up with air.",
    "Not a single loose copper or scrap in sight.",
    "Someone beat you to the loot. The floor is bare.",
    "You grab at nothing with impressive enthusiasm.",
    "Empty floor. Not even a respectable pebble.",
    "There is nothing lying around to pocket.",
    "Your pockets remain tragically unweighted.",
    "Nothing here is loose enough to steal.",
    "The room offers zero freebies today.",
    "You pat the ground hopefully. Still nothing.",
    "No loot here. Just cold stone and silence.",
    "You scoop up a generous handful of empty air.",
    "Nothing pickable here. Try slaying something first.",
    "The local floor is aggressively tidy.",
    "Not a crumb, coin, or trinket to be found.",
    "You search for anything portable. No luck.",
    "Everything here is either bolted down or absent.",
    "Nothing left to grab. Move along, scavenger.",
    "You bend down for loot and find only floor.",
)


def _next_empty_get_line(caller):
    prev = getattr(caller.ndb, "_empty_get_idx", None)
    idx = 0 if prev is None else (int(prev) + 1) % len(EMPTY_GET_ALL_LINES)
    caller.ndb._empty_get_idx = idx
    return EMPTY_GET_ALL_LINES[idx]


# ---------------------------------------------------------------- get/drop
class CmdGet(Command):
    """
    Pick something up.

    Usage:
      get <item>
      get 2nd <item>
      get all
      get all <item>
    """

    key = "get"
    aliases = ["take", "grab", "ga"]
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        caller = self.caller
        try:
            from world import druid_arts as _da
            if _da.carry_blocked(caller):
                caller.msg("Your current animal form cannot carry items. Shift back first.")
                return
        except Exception:
            pass
        typed = self.args.strip()
        if (self.cmdstring or "").lower() == "ga" and not typed:
            typed = "all"
        if not typed:
            caller.msg("Get what?")
            return
        # Support 'get all from <container>' / 'get <item> from <container>'
        container = None
        low_typed = typed.lower()
        if " from " in low_typed:
            cut = low_typed.index(" from ")
            item_part = typed[:cut].strip()
            cont_part = typed[cut + 6:].strip()
            if item_part and cont_part:
                search_pool = list(caller.contents) + [
                    o for o in (caller.location.contents if caller.location else [])
                    if o.destination is None and o != caller
                ]
                container, _, _ = resolve(caller, cont_part, search_pool)
                if container is None:
                    caller.msg("You see no %s here." % cont_part)
                    return
                pool = [o for o in container.contents if o != caller and not getattr(o.db, "is_monster", False)]
                typed = item_part
            else:
                pool = takeable_in_room(caller)
        else:
            pool = takeable_in_room(caller)

        targets, q = resolve_targets(caller, typed, pool)
        if not targets:
            if q.all or typed.strip().lower() == "all":
                caller.msg(_next_empty_get_line(caller))
                return
            if container is not None:
                caller.msg("You see no %s in %s." % (q.all_noun or typed, container.key))
                return
            # maybe it is fixed scenery
            everything = [o for o in (caller.location.contents if caller.location else [])
                          if o.destination is None and o != caller]
            other, _, _ = resolve(caller, typed, everything)
            if other is not None and not q.all:
                caller.msg("You cannot take %s." % other.key)
                return
            caller.msg("You see no %s here." % (q.all_noun or typed))
            return
        coins = [o for o in targets if getattr(o.db, "is_coin_pile", False)]
        rest = [o for o in targets if not getattr(o.db, "is_coin_pile", False)]
        for obj in rest:
            if is_game_item(obj):
                try:
                    from world import stat_engine

                    w = item_weight(obj)
                    if w > 0 and not stat_engine.can_carry(caller, w):
                        caller.msg("%s is too heavy for you." % obj.key.capitalize())
                        caller.msg(stat_engine.load_line(caller) + ", item %s kg" % fmt_kg(w))
                        continue
                except Exception:
                    pass
            obj.location = caller
            if is_game_item(obj):
                obj.db.worn_slot = None
                obj.db.wielded = False
            announce(caller, "You pick up %s." % obj.key,
                     "%s picks up %s." % (caller.key, obj.key))
        if coins:
            take_coin_piles(caller, coins)


class CmdDrop(Command):
    """
    Drop something on the ground.

    Usage:
      drop <item>
      drop all
    """

    key = "drop"
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        caller = self.caller
        typed = self.args.strip()
        if not typed:
            caller.msg("Drop what?")
            return
        pool = list(caller.contents)
        targets, q = resolve_targets(caller, typed, pool)
        if not targets:
            caller.msg("You are not carrying %s." % (q.all_noun or typed))
            return
        kept_targets = []
        for obj in targets:
            if getattr(obj, "db_typeclass_path", "") == "typeclasses.gifts.BoundGiftTicket":
                if not q.all:
                    from world.gifts import warn
                    warn(caller, "%s is bound to you and stays in your inventory." % obj.key)
                continue
            kept_targets.append(obj)
        targets = kept_targets
        if not targets:
            return
        skipped_kept = 0
        skipped_equipped = 0
        for obj in targets:
            game = is_game_item(obj)
            if game and obj.is_kept:
                if q.all:
                    skipped_kept += 1
                else:
                    caller.msg("You cannot drop %s because it is marked as 'Kept'. Use 'unkeep %s' first."
                               % (obj.key, obj.key))
                continue
            if game and obj.is_equipped:
                if q.all:
                    skipped_equipped += 1
                else:
                    verb = "wielding" if obj.is_wielded else "wearing"
                    fix = "unwield" if obj.is_wielded else "remove"
                    caller.msg("You are %s %s. Use '%s %s' first." % (verb, obj.key, fix, obj.key))
                continue
            obj.location = caller.location
            announce(caller, "You drop %s." % obj.key, "%s drops %s." % (caller.key, obj.key))
            try:
                from world import ecosystem
                ecosystem.on_drop_item(caller, obj)
            except Exception:
                pass
        if q.all and (skipped_kept or skipped_equipped):
            notes = []
            if skipped_kept:
                notes.append("%d marked as 'Kept'" % skipped_kept)
            if skipped_equipped:
                notes.append("%d worn or wielded" % skipped_equipped)
            caller.msg("You kept hold of %s." % " and ".join(notes))


# ---------------------------------------------------------------- keep
class CmdKeep(Command):
    """
    Mark items as 'Kept' so they cannot be dropped.

    Usage:
      keep <item>
      keep all
    """

    key = "keep"
    locks = "cmd:all()"
    help_category = "Equipment"
    mark = True

    def func(self):
        caller = self.caller
        typed = self.args.strip()
        if not typed:
            if self.mark:
                kept = [o for o in carried(caller) if is_game_item(o) and o.is_kept]
                if not kept:
                    caller.msg("No items are marked as kept. Type keep <item> to protect one from sell all and drop.")
                else:
                    caller.msg("Kept items:\n" + "\n".join("  %s [kept]" % o.key for o in kept))
            else:
                caller.msg("Unkeep what?")
            return
        pool = carried(caller)
        targets, q = resolve_targets(caller, typed, pool)
        targets = [t for t in targets if is_game_item(t)]
        if not targets:
            caller.msg("You are not carrying %s." % (q.all_noun or typed))
            return
        for obj in targets:
            if self.mark:
                obj.db.kept = True
                caller.msg(equipment_display.bracket(obj, "Marked kept"))
            else:
                obj.db.kept = False
                caller.msg(equipment_display.bracket(obj, "No longer kept"))


class CmdUnkeep(CmdKeep):
    """
    Remove the 'Kept' mark so an item can be dropped again.

    Usage:
      unkeep <item>
      unkeep all
    """

    key = "unkeep"
    aliases = ["unkee"]
    mark = False


# ---------------------------------------------------------------- wear
def _item_covered_slots(item, primary_slot=None):
    """Return normalized tuple of all slots occupied by an item."""
    slots = []
    raw_covers = getattr(getattr(item, "db", None), "covers_slots", None)
    if isinstance(raw_covers, (list, tuple, set)):
        for s in raw_covers:
            ns = normalize_slot_name(s)
            # A helmet on an Ettin's second head covers only that head.
            if primary_slot and normalize_slot_name(primary_slot) == "second head":
                if ns in ("head", "second head"):
                    ns = "second head"
                elif ns == "eyes":
                    ns = "second eyes"
            if ns and ns not in slots:
                slots.append(ns)
    if primary_slot:
        ps = normalize_slot_name(primary_slot)
        if ps and ps not in slots:
            slots.insert(0, ps)
    return tuple(slots)


def worn_map(caller):
    result = {}
    for obj in carried(caller):
        raw = getattr(obj.db, "worn_slot", None)
        if raw:
            norm = normalize_slot_name(raw)
            if norm:
                result.setdefault(norm, obj)
    return result


def _occupied_slot_map(caller):
    """Map every occupied canonical slot (including multislot coverage) to its item."""
    occupied = {}
    for obj in carried(caller):
        raw = getattr(obj.db, "worn_slot", None)
        if not raw:
            continue
        norm = normalize_slot_name(raw)
        if not norm:
            continue
        for s in _item_covered_slots(obj, primary_slot=norm):
            occupied.setdefault(s, obj)
    return occupied


def wielded_items(caller):
    return [o for o in carried(caller) if o.db.wielded]


def _slot_blocker(candidate_slots, occupied):
    """Return the first worn item conflicting with candidate_slots, or None."""
    for s in candidate_slots:
        if s in occupied:
            return occupied[s]
        for conflict in PAIRED_SLOT_CONFLICTS.get(s, ()):
            if conflict in occupied:
                return occupied[conflict]
    return None


def free_slot_for(caller, item):
    slot = normalize_slot_name(getattr(item.db, "slot", None))
    if not slot:
        return None, None
    occupied = _occupied_slot_map(caller)
    choices = WEAR_SLOTS_MULTI.get(slot, [slot])
    if slot in ("head", "helm", "helmet", "second head"):
        from world import ettin
        if ettin.is_ettin(caller):
            choices = ["second head"] if slot == "second head" else ["head", "second head"]
        elif slot == "second head":
            return None, None
    first_blocker = None
    for choice in choices:
        if not choice:
            continue
        needed = _item_covered_slots(item, primary_slot=choice)
        blocker = _slot_blocker(needed, occupied)
        if blocker is None:
            return choice, None
        if first_blocker is None:
            first_blocker = blocker
    return None, first_blocker


def do_wear(caller, item, quiet_if_worn=False, summary=True):
    required = int(item.db.shop_level or 0)
    if required:
        from world.economy_balance import level_block
        blocked = level_block(caller, required, item.key)
        if blocked:
            caller.msg(blocked)
            return False
    try:
        from world import extreme_classes

        allowed, reason = extreme_classes.can_equip_item(caller, item)
        if not allowed:
            caller.msg(reason)
            return False
    except Exception:
        pass
    if item.is_worn:
        if not quiet_if_worn:
            caller.msg("You are already wearing %s." % item.key)
        return False
    slot, occupant = free_slot_for(caller, item)
    if not slot:
        if occupant is None:
            caller.msg("You cannot wear %s." % item.key)
        else:
            occ_slot = normalize_slot_name(getattr(occupant.db, "worn_slot", None)) or "that slot"
            caller.msg("You are already wearing %s on your %s. Use 'remove %s' first."
                       % (occupant.key, occ_slot, occupant.key))
        return False
    if slot == "shield" and hands_used(caller) >= 2:
        caller.msg("Your hands are full for a shield.")
        return False
    item.db.worn_slot = slot
    try:
        from world import kings_grace
        kings_grace.note_equipment_change(caller, item, "equipped")
    except Exception:
        pass
    announce(caller, equipment_display.equip_text(item), "%s wears %s." % (caller.key, item.key))
    if summary:
        equipment_display.summarize(caller, [item])
    if slot in ("head", "second head"):
        from world import ettin
        if ettin.is_ettin(caller):
            ettin.on_wear(caller)
    return True


def hands_used(caller):
    total = 0
    for w in wielded_items(caller):
        wh = getattr(w.db, "wield_hands", None)
        if wh is None:
            wh = 2 if getattr(w.db, "two_handed", False) else 1
        total += int(wh)
    worn = worn_map(caller)
    if "shield" in worn:
        total += 1
    return total


def do_wield(caller, item, quiet_if_wielded=False, summary=True):
    required = int(item.db.shop_level or 0)
    if required:
        from world.economy_balance import level_block
        blocked = level_block(caller, required, item.key)
        if blocked:
            caller.msg(blocked)
            return False
    try:
        from world import extreme_classes

        allowed, reason = extreme_classes.can_equip_item(caller, item)
        if not allowed:
            caller.msg(reason)
            return False
    except Exception:
        pass
    if item.is_wielded:
        if not quiet_if_wielded:
            caller.msg("You are already wielding %s." % item.key)
        return False
    from world import stat_engine
    grip = stat_engine.weapon_handedness(caller, item)
    if not grip["can_wield"]:
        caller.msg(grip["reason"] or "You cannot wield that weapon.")
        return False
    needed = int(grip["hands"])
    used = hands_used(caller)
    if used + needed > 2:
        current = wielded_items(caller)
        if current:
            caller.msg("Hands full. Unwield %s first." % current[0].key[:16])
        else:
            caller.msg("Hands full. Remove shield first.")
        return False
    item.db.wielded = True
    item.db.wield_hands = needed
    try:
        from world import kings_grace
        kings_grace.note_equipment_change(caller, item, "equipped")
    except Exception:
        pass
    announce(caller, equipment_display.equip_text(item, wield=True),
             "%s wields %s." % (caller.key, item.key))
    if summary:
        equipment_display.summarize(caller, [item])
    return True


class CmdWear(Command):
    """
    Wear armor.

    Usage:
      wear <item>
      wear all
    """

    key = "wear"
    aliases = ["equip", "don"]
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        caller = self.caller
        try:
            from world import druid_arts as _da
            if _da.carry_blocked(caller):
                caller.msg("Your current animal form cannot wear gear. Shift back first.")
                return
        except Exception:
            pass
        verb = self.cmdstring.lower()
        typed = self.args.strip()
        if not typed:
            caller.msg("Wear what?")
            return
        pool = carried(caller)
        targets, q = resolve_targets(caller, typed, pool)
        if not targets:
            if q.all and not pool:
                caller.msg("You are not carrying anything you can wear. Armor, clothing and jewelry can be worn; weapons are wielded instead.")
            else:
                caller.msg("You are not carrying %s." % (q.all_noun or typed))
            return
        if q.all:
            worn = []
            for item in targets:
                if not is_game_item(item) or item.db.category != "armor" or item.is_worn:
                    continue
                slot, _ = free_slot_for(caller, item)
                if not slot:
                    continue
                if do_wear(caller, item, summary=False):
                    worn.append(item)
            equipment_display.summarize(caller, worn)
            if not worn:
                if any(is_game_item(o) and o.db.category == "armor" for o in pool):
                    caller.msg("You have nothing more to wear.")
                else:
                    caller.msg("You are not carrying anything you can wear. Armor, clothing and jewelry can be worn; weapons are wielded instead.")
            return
        item = targets[0]
        if not is_game_item(item):
            caller.msg("You cannot wear %s." % item.key)
            return
        if verb == "hold" and (item.db.slot or "") != "held":
            caller.msg(wrong_verb_message(verb, typed, item))
            return
        if item.db.category != "armor":
            caller.msg(wrong_verb_message("wear" if verb == "wear" else verb, typed, item))
            return
        do_wear(caller, item)


class CmdWield(Command):
    """
    Wield a weapon.

    Usage:
      wield <item>
      wield all
    """

    key = "wield"
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        caller = self.caller
        try:
            from world import druid_arts as _da
            if _da.carry_blocked(caller):
                caller.msg("Your current animal form cannot wield weapons. Shift back first.")
                return
        except Exception:
            pass
        typed = self.args.strip()
        if not typed:
            caller.msg("Wield what?")
            return
        pool = carried(caller)
        if typed.lower() in ("weapon", "a weapon", "any weapon", "my weapon"):
            weapons = [o for o in pool if is_game_item(o) and o.db.category == "weapon"]
            if not weapons:
                caller.msg("You are not carrying a weapon.")
                return
            unwielded = [o for o in weapons if not o.is_wielded]
            do_wield(caller, unwielded[0] if unwielded else weapons[0])
            return
        targets, q = resolve_targets(caller, typed, pool)
        if not targets:
            caller.msg("You are not carrying %s." % (q.all_noun or typed))
            return
        if q.all:
            for item in targets:
                if is_game_item(item) and item.db.category == "weapon" and not item.is_wielded:
                    if not wielded_items(caller):
                        do_wield(caller, item)
                    break
            else:
                caller.msg("You have no weapon to wield.")
            return
        item = targets[0]
        if not is_game_item(item) or item.db.category != "weapon":
            if is_game_item(item):
                caller.msg(wrong_verb_message("wield", typed, item))
            else:
                caller.msg("You cannot wield %s." % item.key)
            return
        do_wield(caller, item)


class CmdRemove(Command):
    """
    Take off worn armor.

    Usage:
      remove <item>
      remove all
    """

    key = "remove"
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        caller = self.caller
        typed = self.args.strip()
        if not typed:
            caller.msg("Remove what?")
            return
        pool = [o for o in carried(caller) if o.is_worn or o.is_wielded]
        targets, q = resolve_targets(caller, typed, pool)
        if not targets:
            caller.msg("You are not wearing %s." % (q.all_noun or typed))
            return
        for item in targets:
            if item.is_wielded:
                item.db.wielded = False
                try:
                    from world import kings_grace
                    kings_grace.note_equipment_change(caller, item, "unequipped")
                except Exception:
                    pass
                announce(caller, equipment_display.remove_text(item, "You unwield %s." % item.key), "%s unwields %s." % (caller.key, item.key))
            elif item.is_worn:
                item.db.worn_slot = None
                try:
                    from world import kings_grace
                    kings_grace.note_equipment_change(caller, item, "unequipped")
                except Exception:
                    pass
                announce(caller, equipment_display.remove_text(item, "You remove %s." % item.key), "%s removes %s." % (caller.key, item.key))


class CmdUnwield(Command):
    """
    Put away a wielded weapon.

    Usage:
      unwield <item>
      unwield all
    """

    key = "unwield"
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        caller = self.caller
        typed = self.args.strip()
        pool = wielded_items(caller)
        if not typed:
            typed = "all"
        targets, q = resolve_targets(caller, typed, pool)
        if not targets:
            caller.msg("You are not wielding %s." % (q.all_noun or typed))
            return
        for item in targets:
            item.db.wielded = False
            item.db.wield_hands = None
            try:
                from world import kings_grace
                kings_grace.note_equipment_change(caller, item, "unequipped")
            except Exception:
                pass
            announce(caller, equipment_display.remove_text(item, "You unwield %s." % item.key),
                     "%s unwields %s." % (caller.key, item.key))


# ---------------------------------------------------------------- eq box
def equipment_box(character):
    from world.formatting import screen_width
    worn = worn_map(character)
    rows = []
    for slot in SLOT_ORDER:
        if slot == "weapon":
            for w in wielded_items(character):
                wh = getattr(w.db, "wield_hands", None)
                if wh is None:
                    wh = 2 if getattr(w.db, "two_handed", False) else 1
                tag = "2H" if int(wh) == 2 else "1H"
                rows.append("%s [%s]" % (w.key, tag))
            continue
        item = worn.get(slot)
        if item:
            rows.append("%s [%s]" % (item.key, slot))
    for slot, item in worn.items():
        if slot not in SLOT_ORDER:
            rows.append("%s [%s]" % (item.key, slot))
    if not rows:
        rows = ["(nothing equipped)"]
    sw = screen_width(character)
    if sw < 64:
        w = max(30, min(36, sw))
        border = "-" * w
        lines = ["|cEquipment|n", border]
        for row in rows:
            lines.append(("  " + row)[:w])
        lines.append(border)
        return "\n".join(lines)
    inner = 70
    border = "   " + "o" * inner
    lines = [border]
    for row in rows:
        lines.append("   o" + row.center(inner - 2) + "o")
    lines.append(border)
    return "\n".join(lines)


class CmdEquipment(Command):
    """
    Show what you are wearing and wielding.

    Usage:
      eq
      equipment
    """

    key = "equipment"
    aliases = ["eq"]
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        self.caller.msg(equipment_box(self.caller))


# ---------------------------------------------------------------- inventory
def inventory_text(caller):
    items = carried(caller)
    eq_weight = sum(item_weight(o) for o in caller.contents)
    try:
        from world import stat_engine

        cap = stat_engine.carry_capacity_kg(caller)
        pct = int(round(eq_weight * 100.0 / cap)) if cap else 0
        lines = ["Gear: %s/%s kg (%d%%)" % (fmt_kg(eq_weight), fmt_kg(cap), pct),
                 "Size: %s, body %s kg" % (stat_engine.body_size(caller), fmt_kg(stat_engine.body_weight_kg(caller)))]
        if eq_weight > cap:
            lines.append("|rYou are overloaded and clumsy.|n")
    except Exception:
        total = BODY_WEIGHT_KG + eq_weight
        lines = ["Gear: %s kg, total %s kg" % (fmt_kg(eq_weight), fmt_kg(total))]
    if not items:
        lines.append("You are not carrying anything.")
        return "\n".join(lines)
    groups = [("general", "[+-+ General items +-+]"),
              ("weapon", "[+-+ Weapons +-+]"),
              ("armor", "[+-+ Armors +-+]")]
    for category, header in groups:
        members = [o for o in items if (o.db.category or "general") == category]
        if not members:
            continue
        lines.append("    " + header)
        stacks = []
        index = {}
        for obj in members:
            label = obj.inventory_label()
            if label in index:
                stacks[index[label]][1] += 1
            else:
                index[label] = len(stacks)
                stacks.append([label, 1])
        for label, count in stacks:
            lines.append("(%d)  %s" % (count, label))
    return "\n".join(lines)


class CmdInventory(Command):
    """
    Show what you are carrying.

    Usage:
      i
      inv
      inventory
    """

    key = "inventory"
    aliases = ["i", "inv"]
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        self.caller.msg(inventory_text(self.caller))


# ---------------------------------------------------------------- consumables
def wands_is_wand(item):
    try:
        return bool(item.attributes.get("is_wand"))
    except Exception:
        return False


def consume_message(item, verb):
    ctype = item.db.consumable_type
    if ctype == "balm":
        return ("You open %s and rub the soothing salve gently into your skin. A cool warmth spreads "
                "through you as old aches fade and your wounds begin to mend." % item.key)
    effect = item.db.effect or {}
    if "heal_ep" in effect:
        result = "Fresh strength flows back into your tired limbs."
    elif "boost_cha" in effect:
        result = "A warm, winning charm settles over you."
    elif "boost_wis" in effect:
        result = "Your thoughts grow calm, clear and sharp."
    else:
        result = "A soothing warmth spreads through your body as your wounds begin to mend."
    action = "sip from" if verb == "sip" else "drink"
    return "You %s %s. %s" % (action, item.key, result)


class CmdConsumeVerb(Command):
    """
    Use an item with a consumable verb.

    Usage:
      drink <item>
      quaff <item>
      sip <item>
      use <item>
      apply <item>
      rub <item>
      eat <item>
    """

    key = "drink"
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        caller = self.caller
        verb = self.cmdstring.lower()
        typed = self.args.strip()
        try:
            from world import onboarding

            if onboarding.in_fountain_room(caller) and onboarding.is_fountain_phrase(verb, typed):
                onboarding.drink_fountain(caller)
                return
        except Exception:
            from evennia.utils import logger

            logger.log_trace()
        if not typed:
            caller.msg("%s what?" % verb.capitalize())
            return
        pool = carried(caller)
        from world import combat_support
        selected = getattr(self, "selected_item", None)
        if selected is None and verb in ("drink", "quaff") and not getattr(self, "potion_checked", False):
            selected, ambiguous, _rest = combat_support.potion_choice(caller, typed)
            if ambiguous:
                return
        if selected is not None and selected in pool:
            from types import SimpleNamespace
            item, q = selected, SimpleNamespace(all=False)
        else:
            item, q = resolve_one(caller, typed, pool)
        if q.all:
            caller.msg("You can only %s one thing at a time." % verb)
            return
        if item is None or not is_game_item(item):
            caller.msg("You are not carrying %s." % typed)
            return
        ctype = item.db.consumable_type
        allowed = CONSUMABLE_VERBS.get(ctype, [])
        if ctype == "food":
            allowed = ["eat", "consume", "devour", "bite"]
        if verb not in allowed:
            caller.msg(wrong_verb_message(verb, typed, item))
            return
        if ctype == "food":
            eat_food(caller, item)
            return
        if item.attributes.get("witch_potion"):
            caller.msg("Cauldron potions are thrown, not drunk. Try: throw %s <monster>." % item.key)
            return
        if ctype == "potion" and item.attributes.get("shop_potion"):
            from world import wands

            _note = (item.key, item.db.consumable_id)
            if wands.drink_shop_potion(caller, item, verb):
                combat_support.mana_potion_text(caller, *_note)
            return
        if verb == "use" and wands_is_wand(item):
            from world import wands

            wands.zap(caller, item.key)
            return
        if getattr(item.db, "wayfarer_drink", None):
            from world import wayfarer as _wf

            _msg = _wf.drink_item(caller, item)
            if _msg:
                caller.msg(_msg)
                return
        if ctype == "flask":
            if item.db.empty or not item.db.uses_left:
                caller.msg("You tip the %s to your lips, but it is empty." % item.key)
                return
            item.db.uses_left -= 1
            if item.db.uses_left <= 0:
                item.db.empty = True
            caller.msg("You take a drink from the %s." % item.key)
            return
        caller.msg(consume_message(item, verb))
        if ctype == "potion":
            combat_support.mana_potion(caller, item)
        if caller.location:
            caller.location.msg_contents("%s %ss %s." % (caller.key, verb, item.key), exclude=[caller])
        item.delete()


def eat_food(caller, item):
    """Eat a food item. Quest food keeps the eater full until the next daily reboot."""
    from world.reboot import next_reboot_text

    if caller.attributes.get("full_until_reboot"):
        caller.msg("You are already completely full until the next reboot (%s). You could not "
                   "manage another bite of %s." % (next_reboot_text(), item.key))
        return
    if item.attributes.get("quest_food"):
        from world.reboot import reboot_count

        caller.db.full_until_reboot = True
        caller.db.full_reboot_count = reboot_count()
        caller.db.quest_illium_eaten = True
        caller.msg(
            "You tear off a piece of %s and bite into its crackling, honey glazed crust. Warm "
            "spice and sweetness bloom across your tongue, and each mouthful seems more "
            "satisfying than the last. By the time the final crumb is gone, a deep and "
            "contented warmth has settled through you from head to toe.\nYou are completely "
            "satiated and will stay full until the next daily reboot (%s)."
            % (item.key, next_reboot_text()))
    else:
        caller.msg("You eat %s." % item.key)
    if caller.location:
        caller.location.msg_contents("%s eats %s." % (caller.key, item.key), exclude=[caller])
    item.delete()


class CmdZap(Command):
    """
    Use one charge of a wand.

    Usage:
      zap <wand> [target]
      use <wand> [target]
    """

    key = "zap"
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        from world import wands

        if not self.args.strip():
            self.caller.msg("Zap what? Usage: zap <wand> [target]")
            return
        wands.zap(self.caller, self.args.strip())


def consumable_commands():
    commands = [CmdZap()]
    for verb, aliases in (("drink", []), ("quaff", []), ("sip", []), ("use", []),
                          ("apply", []), ("rub", []), ("eat", ["consume", "devour", "bite"])):
        cmd = CmdConsumeVerb(key=verb, aliases=aliases)
        commands.append(cmd)
    return commands



# ---------------------------------------------------------------- give / feed
def _split_to(text):
    low = text.lower()
    for sep in (" to ", " = "):
        idx = low.find(sep)
        if idx != -1:
            return text[:idx].strip(), text[idx + len(sep):].strip()
    if "=" in text:
        lhs, rhs = text.split("=", 1)
        return lhs.strip(), rhs.strip()
    return text.strip(), ""


def room_receivers(caller):
    if not caller.location:
        return []
    out = []
    for o in caller.location.contents:
        if o == caller or o.destination is not None:
            continue
        if getattr(o.db, "is_corpse", False):
            continue
        out.append(o)
    return out


def is_dog(obj):
    if getattr(obj.db, "eco_species", None) == "dog":
        return True
    blob = " ".join([obj.key or ""] + list(obj.aliases.all())).lower()
    return any(w in blob.split() for w in ("dog", "mongrel", "hound"))


def give_item(caller, item, target):
    """Hand one carried item to a target. Dogs eat food and bond instead."""
    if is_dog(target) and is_food(item) and int(getattr(target.db, "hp", 1) or 0) > 0:
        from world import ecosystem
        if not getattr(item.db, "is_food_scrap", False):
            item.db.is_food_scrap = True
        caller.msg(ecosystem.feed_dog(caller, target))
        return
    if not item.at_pre_give(caller, target):
        return
    if item.move_to(target, quiet=True, move_type="give"):
        item.at_give(caller, target)
        if getattr(caller.db, "holm_party_id", None) is not None and getattr(item.db, "party_boss_loot", None):
            from world import party_hints

            party_hints.safe(party_hints.learn, caller, ["party_dice"])
        caller.msg("You give %s to %s." % (item.key, target.get_display_name(caller)))
        if hasattr(target, "msg") and target.has_account:
            target.msg("%s gives you %s." % (caller.get_display_name(target), item.key))
        elif caller.location:
            caller.location.msg_contents("%s gives %s to %s." % (caller.key, item.key, target.key),
                                         exclude=[caller])
    else:
        caller.msg("You could not give that to %s." % target.get_display_name(caller))


class CmdGive(Command):
    """
    Give something you carry to someone.

    Usage:
      give <item> to <target>
      give <item> = <target>

    Plain names pick the first match ('give scrap to dog'). Use 'dog 2',
    '2.dog' or a fuller name ('stray mongrel') to pick a specific one.
    """

    key = "give"
    locks = "cmd:all()"
    help_category = "Equipment"

    def func(self):
        caller = self.caller
        lhs, rhs = _split_to((self.args or "").strip())
        if not lhs or not rhs:
            caller.msg("Give what to whom? Try: give <item> to <target>")
            return
        pool = [o for o in caller.contents if o.destination is None]
        items, q = resolve_targets(caller, lhs, pool)
        if not items:
            caller.msg("You aren't carrying %s." % (q.all_noun or lhs))
            return
        bound = [i for i in items if getattr(i, "db_typeclass_path", "") == "typeclasses.gifts.BoundGiftTicket"]
        if bound:
            from world.gifts import warn
            warn(caller, "Gift tickets are bound to you. They cannot be traded or sold.")
            items = [i for i in items if i not in bound]
            if not items:
                return
        target, _, _ = resolve(caller, rhs, room_receivers(caller))
        if target is None:
            caller.msg("You see no %s here." % rhs)
            return
        if target == caller:
            caller.msg("You keep %s to yourself." % items[0].key)
            return
        from world import newbie_quests
        for item in list(items):
            if item.location != caller:
                continue
            if newbie_quests.try_newbie_quest_give(caller, item, target):
                continue
            from world import gossamer_swamp_quests
            if gossamer_swamp_quests.try_give(caller, item, target):
                continue
            give_item(caller, item, target)


class CmdFeed(Command):
    """
    Feed food to a creature. With no food named, the first food you carry is used.

    Usage:
      feed <target>
      feed <food> to <target>
    """

    key = "feed"
    locks = "cmd:all()"
    help_category = "World"

    def func(self):
        caller = self.caller
        raw = (self.args or "").strip()
        if "fire" in raw.lower():
            from world import campfire as CF
            from commands.campfire import try_stoke_from_args
            if CF.has_campfire(caller.location):
                try_stoke_from_args(caller, raw)
                return
        if not raw:
            caller.msg("Feed whom? Try: feed dog")
            return
        item_q, target_q = _split_to(raw)
        if not target_q:
            target_q, item_q = item_q, ""
        from world import newbie_quests
        if newbie_quests.try_newbie_quest_feed(caller, target_q, item_q):
            return
        carried_pool = [o for o in caller.contents if o.destination is None]
        if item_q:
            item, _, _ = resolve(caller, item_q, carried_pool)
            if item is None:
                caller.msg("You aren't carrying %s." % item_q)
                return
            # Hexing concoctions and duds keep their experimental feed behaviour.
            if getattr(item.db, "alchemical_dud_id", None) or getattr(item.db, "hex_item", None):
                from world import hexing
                _, msg = hexing.apply_hex_interaction(caller, "feed", item_q, target_q)
                caller.msg(msg)
                return
        else:
            foods = [o for o in carried_pool if is_food(o)]
            if not foods:
                caller.msg("You have no food to feed %s." % target_q)
                return
            item = foods[0]
        target, _, _ = resolve(caller, target_q, room_receivers(caller))
        if target is None:
            caller.msg("You see no %s here." % target_q)
            return
        if not is_food(item):
            caller.msg("%s is not food." % item.key)
            return
        if is_dog(target):
            give_item(caller, item, target)
            return
        item.delete()
        announce(caller, "You feed %s to %s." % (item.key, target.get_display_name(caller)),
                 "%s feeds %s to %s." % (caller.key, item.key, target.key))

# ---------------------------------------------------------------- sync
class CmdSyncEq(Command):
    """
    Spawn the starter equipment and consumables in the Adventurer Guild Entrance.

    Usage:
      @synceq
      @synceq reset

    Never duplicates items that already exist. With reset, every starter item
    is moved back to the guild entrance floor, kept, worn and wielded marks
    are cleared, and used consumables are replaced.
    """

    key = "@synceq"
    aliases = ["synceq"]
    locks = "cmd:perm(Builder)"
    help_category = "Building"

    def func(self):
        from world.equipment import sync_equipment

        reset = self.args.strip().lower() == "reset"
        stats = sync_equipment(reset=reset)
        if stats.get("error"):
            self.caller.msg(stats["error"])
            return
        self.caller.msg(
            "Starter equipment synced. Created %d, updated %d, moved %d, removed extra %d. "
            "%d starter items lie in %s." % (
                stats["created"], stats["updated"], stats["moved"], stats["removed_extra"],
                stats["total"], stats["room"],
            )
        )
