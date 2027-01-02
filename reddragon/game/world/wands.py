"""
Charged wands for the HOLM Wand Shop (formerly the Valenholm Toy Store).

  zap <wand> [target]      use one charge of a wand
  use <wand> [target]      same as zap

Wands: Wand of Spark, Wand of Frostbite and Wand of Ember (offensive),
Wand of Mending (healing), Wand of Light and Wand of Recall (utility).
Damage and death reuse the existing spell and combat helpers.
"""

import random
import time

LIGHT_SECONDS = 30 * 60


def is_wand(obj):
    try:
        return bool(obj.attributes.get("is_wand"))
    except Exception:
        return False


def find_wand(caller, text):
    """Return (wand, target_text) for 'wand of spark goblin' style input."""
    text = (text or "").strip()
    if not text:
        return None, ""
    low = text.lower()
    wands = [o for o in caller.contents if is_wand(o)]
    best = None
    best_len = 0
    for wand in wands:
        names = [wand.key.lower()] + [a.lower() for a in wand.aliases.all()]
        for n in names:
            if (low == n or low.startswith(n + " ")) and len(n) > best_len:
                best, best_len = wand, len(n)
    if best is None:
        # loose match: first word
        for wand in wands:
            names = [wand.key.lower()] + [a.lower() for a in wand.aliases.all()]
            if any(low.split()[0] in n.split() for n in names) and low.split()[0] not in ("wand", "of"):
                best = wand
                best_len = len(low.split()[0])
                break
        if best is None:
            return None, text
        rest = " ".join(low.split()[1:])
        if rest.startswith("wand"):
            rest = rest[4:].strip()
        return best, rest
    rest = text[best_len:].strip()
    for prep in ("at ", "on "):
        if rest.lower().startswith(prep):
            rest = rest[len(prep):].strip()
    return best, rest


def charges_left(wand):
    return int(wand.attributes.get("charges") or 0)


def _guild_entrance():
    from evennia.utils.search import search_object_by_tag

    found = search_object_by_tag(key="adv_guild_entrance", category="iom_id")
    return found[0] if found else None


def zap(caller, text):
    """Use one charge. Returns the message lines (also sent to caller)."""
    from world import combat, spells

    wand, target_text = find_wand(caller, text)
    if wand is None:
        caller.msg("You are not carrying a wand like that. Usage: zap <wand> [target]")
        return False
    left = charges_left(wand)
    if left <= 0:
        caller.msg("The %s is spent. Not a single spark comes out." % wand.key)
        return False
    effect = dict(wand.db.wand_effect or {})
    kind = effect.get("kind", "damage")

    if kind == "damage":
        target, err, pool = spells._resolve_monster(caller, target_text)
        if err:
            caller.msg(err)
            return False
        if target_text and target is None:
            caller.msg("You see no %s here to zap." % target_text)
            return False
        if target is None:
            current = caller.ndb.combat_target
            if current is not None and combat.is_monster(current) and current.location == caller.location:
                target = current
            elif len(pool) == 1:
                target = pool[0]
            elif len(pool) > 1:
                caller.msg("Zap which monster? Try: zap %s %s" % (wand.key.lower(), pool[0].db.short_name or pool[0].key))
                return False
            else:
                caller.msg("There is no monster here to zap.")
                return False
        wand.db.charges = left - 1
        dmg = random.randint(int(effect.get("low", 3)), int(effect.get("high", 6)))
        caller.msg("You point the %s and a %s leaps from its tip." % (wand.key, effect.get("verb", "spark")))
        if caller.location:
            caller.location.msg_contents("%s zaps %s with a %s." % (caller.key, target.db.short_name or target.key, wand.key),
                                         exclude=[caller])
        died = spells._hit(caller, target, dmg, wand.key)
        caller.msg("The %s has %d charge%s left." % (wand.key, left - 1, "" if left - 1 == 1 else "s"))
        if not died:
            spells._engage(caller, target)
        return True

    if kind == "heal":
        combat.ensure_player_stats(caller)
        hp, mx = int(caller.db.hp or 0), int(caller.db.max_hp or 1)
        if hp >= mx:
            caller.msg("You are already at full health. You save the charge.")
            return False
        wand.db.charges = left - 1
        gain = min(mx - hp, random.randint(int(effect.get("low", 10)), int(effect.get("high", 20))))
        caller.db.hp = hp + gain
        caller.msg("A warm glow flows from the %s and closes your wounds. (+%d HP, %d/%d)" % (
            wand.key, gain, int(caller.db.hp), mx))
        caller.msg("The %s has %d charge%s left." % (wand.key, left - 1, "" if left - 1 == 1 else "s"))
        return True

    if kind == "light":
        wand.db.charges = left - 1
        caller.attributes.add("arcane_light_until", time.time() + LIGHT_SECONDS)
        caller.msg("The %s kindles a pale mote of light that floats beside you." % wand.key)
        caller.msg("The %s has %d charge%s left." % (wand.key, left - 1, "" if left - 1 == 1 else "s"))
        return True

    if kind == "recall":
        from world import travel_eligibility

        if not travel_eligibility.travel_allowed(caller):
            return False
        dest = _guild_entrance()
        if dest is None:
            caller.msg("The %s sputters. It cannot find the Adventurers' Guild from here." % wand.key)
            return False
        if combat.in_combat(caller):
            caller.msg("You cannot recall while you are fighting.")
            return False
        wand.db.charges = left - 1
        caller.msg("The %s folds the air around you, and you step out at the Adventurers' Guild." % wand.key)
        caller.move_to(dest, quiet=True)
        caller.msg("The %s has %d charge%s left." % (wand.key, left - 1, "" if left - 1 == 1 else "s"))
        caller.execute_cmd("look")
        return True

    caller.msg("Nothing happens.")
    return False


STAT_POTION_DURATION = 300  # 5 minutes
STAT_POTION_BONUS = 2


def _minutes_seconds(seconds):
    seconds = max(0, int(seconds))
    mins, secs = divmod(seconds, 60)
    if mins and secs:
        return "%d min %d s" % (mins, secs)
    if mins:
        return "%d minute%s" % (mins, "" if mins == 1 else "s")
    return "%d s" % secs


def stat_potion_duration(item):
    """Effect duration of a stat potion in seconds. The cooldown equals this."""
    val = item.attributes.get("buff_duration")
    return int(val) if val else STAT_POTION_DURATION


from evennia.contrib.rpg.buffs import BaseBuff


class PotionBuffSTR(BaseBuff):
    key = "potion_str"
    name = "Potion of Strength"
    duration = STAT_POTION_DURATION


class PotionBuffDEX(BaseBuff):
    key = "potion_dex"
    name = "Potion of Dexterity"
    duration = STAT_POTION_DURATION


class PotionBuffCON(BaseBuff):
    key = "potion_con"
    name = "Potion of Constitution"
    duration = STAT_POTION_DURATION


class PotionBuffINT(BaseBuff):
    key = "potion_int"
    name = "Potion of Intelligence"
    duration = STAT_POTION_DURATION


class PotionBuffWIS(BaseBuff):
    key = "potion_wis"
    name = "Potion of Wisdom"
    duration = STAT_POTION_DURATION


class PotionBuffSTA(BaseBuff):
    key = "potion_sta"
    name = "Potion of Stamina"
    duration = STAT_POTION_DURATION


STAT_POTION_BUFFS = {"STR": PotionBuffSTR, "DEX": PotionBuffDEX, "CON": PotionBuffCON,
                     "INT": PotionBuffINT, "WIS": PotionBuffWIS, "STA": PotionBuffSTA}


def potion_stat_bonus(char, stat):
    """Bonus from active stat potions and paid guild rites (Evennia contrib buffs)."""
    total = 0
    try:
        from world import evennia_systems as sysmod

        handler = sysmod.buffs_of(char)
        key = str(stat).upper()
        buff = handler.get("potion_%s" % key.lower())
        if buff and buff.timeleft > 0:
            total += int((buff.cache or {}).get("potion_amount", STAT_POTION_BONUS))
        for guild_key in ("guild_rite_martial", "guild_rite_arcane"):
            rite = handler.get(guild_key)
            if rite and rite.timeleft > 0:
                cache = rite.cache or {}
                if key in cache.get("rite_stats", ()):
                    total += int(cache.get("rite_amount", 0))
    except Exception:
        pass
    return total


def drink_shop_potion(caller, item, verb="drink"):
    """Apply a shop potion bought at the Apothecary. Returns True if handled."""
    if not item.attributes.get("shop_potion"):
        return False
    from world import combat

    effect = dict(item.db.effect or {})
    combat.ensure_player_stats(caller)
    if item.db.shop_level:
        from world.economy_balance import level_block
        blocked = level_block(caller, item.db.shop_level, item.key)
        if blocked:
            caller.msg(blocked)
            return False
        if "heal_hp" in effect and int(caller.db.hp or 0) >= int(caller.db.max_hp or 1):
            caller.msg("You are already at full health.")
            return False
        if "heal_sp" in effect:
            from world import spells
            spells.ensure_sp(caller)
            if int(caller.db.sp or 0) >= int(caller.db.max_sp or 1):
                caller.msg("Your spell points are already full.")
                return False
        if effect.get("hp_percent"):
            effect["heal_hp"] = max(int(effect["heal_hp"]), int(int(caller.db.max_hp or 1) * int(effect["hp_percent"]) / 100))
        if effect.get("sp_percent"):
            effect["heal_sp"] = max(int(effect["heal_sp"]), int(int(caller.db.max_sp or 1) * int(effect["sp_percent"]) / 100))
    if "buff_stats" in effect:
        from world import evennia_systems as _sysmod
        cds = _sysmod.cooldowns_of(caller)
        stats = list(effect["buff_stats"])
        for stat in stats:
            cd_key = "potion_%s" % stat.lower()
            if not cds.ready(cd_key):
                left = int(cds.time_left(cd_key, use_int=True) or 0)
                caller.msg("Your %s elixir or potion is still active. You can drink another in %s." % (stat, _minutes_seconds(left)))
                return False
        duration = stat_potion_duration(item)
        amount = int(effect.get("buff_amount", STAT_POTION_BONUS))
        for stat in stats:
            _sysmod.buffs_of(caller).add(STAT_POTION_BUFFS[stat], duration=duration, to_cache={"potion_amount": amount})
            _sysmod.cooldowns_of(caller).add("potion_%s" % stat.lower(), duration)
        caller.msg("You drink the %s. Your %s rise by %d for %s." % (item.key, " and ".join(stats), amount, _minutes_seconds(duration)))
        if caller.location:
            caller.location.msg_contents("%s drinks a %s." % (caller.key, item.key), exclude=[caller])
        item.delete()
        return True
    if "buff_stat" in effect:
        stat_check = str(effect["buff_stat"])
        from world import evennia_systems as _sysmod

        _cds = _sysmod.cooldowns_of(caller)
        _cd_key = "potion_%s" % stat_check.lower()
        if not _cds.ready(_cd_key):
            left = int(_cds.time_left(_cd_key, use_int=True) or 0)
            caller.msg("You drank a %s too recently. You can drink another in %s." % (
                item.key, _minutes_seconds(left)))
            return False
    notes = []
    if "heal_hp" in effect:
        mx = int(caller.db.max_hp or 1)
        before = int(caller.db.hp or 0)
        caller.db.hp = min(mx, before + int(effect["heal_hp"]))
        notes.append("You recover %d HP (%d/%d)." % (int(caller.db.hp) - before, int(caller.db.hp), mx))
    if "heal_sp" in effect:
        from world import spells

        spells.ensure_sp(caller)
        mx = int(caller.db.max_sp or 1)
        before = int(caller.db.sp or 0)
        caller.db.sp = min(mx, before + int(effect["heal_sp"]))
        notes.append("You recover %d SP (%d/%d)." % (int(caller.db.sp) - before, int(caller.db.sp), mx))
    if "heal_ep" in effect:
        mx = int(caller.db.max_ep or 100)
        caller.db.max_ep = mx
        before = int(caller.db.ep if caller.db.ep is not None else mx)
        caller.db.ep = min(mx, before + int(effect["heal_ep"]))
        notes.append("You recover %d EP (%d/%d)." % (int(caller.db.ep) - before, int(caller.db.ep), mx))
    if "buff_stat" in effect:
        stat = str(effect["buff_stat"])
        duration = stat_potion_duration(item)
        from world import evennia_systems as sysmod

        cds = sysmod.cooldowns_of(caller)
        cd_key = "potion_%s" % stat.lower()
        if not cds.ready(cd_key):
            left = int(cds.time_left(cd_key, use_int=True) or 0)
            caller.msg("You drank a %s too recently. You can drink another in %s." % (
                item.key, _minutes_seconds(left)))
            return False
        sysmod.buffs_of(caller).add(STAT_POTION_BUFFS[stat], duration=duration)
        cds.add(cd_key, duration)
        notes.append("Your %s rises by %d for %s. You can drink another %s in %s." % (
            stat, STAT_POTION_BONUS, _minutes_seconds(duration), item.key, _minutes_seconds(duration)))
    caller.msg("You %s the %s. %s" % ("sip from" if verb == "sip" else "drink", item.key, " ".join(notes)))
    if caller.location:
        caller.location.msg_contents("%s drinks a %s." % (caller.key, item.key), exclude=[caller])
    item.delete()
    return True


