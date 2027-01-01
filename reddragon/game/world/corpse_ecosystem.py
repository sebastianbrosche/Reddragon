"""
Living corpse ecosystem for HOLM (Valenholm).

Handles:
- Corpse metadata stamping (mob_level, mob_key, is_undead, is_evil,
  necro_reagent_ready, can_animate_zombie) for Necromancers and Reavers.
- Safe loot spilling so consuming, burying, scavenging, or purifying a corpse
  never destroys unlooted coins or items.
- Race-gated corpse eating (restoring HP, EP, and SP scaled by mob level).
- Grave digging / corpse burial (modest XP, piety/respect, temporary grave mound).
- Paladin corpse purification (silver-gold flame, SP/EP restore, Righteous Fervor
  combat buff doubled for undead or evil corpses).
- Scavenger mob feeding during periodic ticks (rats, cats, stray dogs, goblins, ghouls).
"""

import random
import time

from evennia.objects.models import ObjectDB
from evennia.utils.create import create_object

UNDEAD_KEYWORDS = (
    "skeleton", "zombie", "ghoul", "wraith", "lich", "vampire", "ghost",
    "specter", "spectre", "wight", "revenant", "banshee", "mummy", "undead",
    "shade", "necromancer", "bone",
)

EVIL_KEYWORDS = (
    "demon", "devil", "fiend", "imp", "hellhound", "cultist", "dark",
    "blood", "shadow", "goblin", "orc", "gnoll", "ghoul", "vampire",
    "lich", "undead", "wraith", "necromancer", "bandit", "assassin",
    "warlock", "reaver",
)

SCAVENGER_KEYWORDS = (
    "rat", "alley cat", "stray cat", "cat", "mongrel", "stray dog",
    "street dog", "dog", "hound", "goblin", "cobble goblin", "ghoul",
    "hyena", "gnoll", "crow", "vulture", "jackal", "weasel", "ferret",
    "boar", "pig", "cockroach", "beetle",
)

SCAVENGE_COOLDOWN_SECONDS = 20.0
CORPSE_SCAVENGE_MIN_AGE = 30.0
SCAVENGE_WAIT_MIN = 20.0  # Sebastian 29 Dec: players get 20 to 30 s to eat first
SCAVENGE_WAIT_MAX = 30.0
GRAVE_MOUND_DECAY_SECONDS = 180.0
RIGHTEOUS_FERVOR_SECONDS = 75.0


def _text_of(obj):
    parts = [
        getattr(obj, "key", "") or "",
        getattr(obj.db, "short_name", "") or "",
        getattr(obj.db, "monster_id", "") or "",
        getattr(obj.db, "mob_key", "") or "",
        getattr(obj.db, "source_desc", "") or "",
        getattr(obj.db, "desc", "") or "",
    ]
    return " ".join(str(p) for p in parts).lower().replace("_", " ")


def is_undead_monster(obj):
    """Return True if monster or corpse represents an undead creature."""
    if obj is None:
        return False
    if getattr(obj.db, "is_undead", False):
        return True
    try:
        if obj.tags.has("undead"):
            return True
    except Exception:
        pass
    text = _text_of(obj)
    words = set(text.split())
    return any((kw in words) or (" " in kw and kw in text) for kw in UNDEAD_KEYWORDS)


def is_evil_monster(obj):
    """Return True if monster or corpse represents an evil or unholy creature."""
    if obj is None:
        return False
    if getattr(obj.db, "is_evil", False):
        return True
    align = getattr(obj.db, "alignment", None)
    if isinstance(align, (int, float)) and align < 0:
        return True
    if isinstance(align, str) and align.strip().lower() in ("evil", "unholy", "chaotic evil", "lawful evil"):
        return True
    try:
        if obj.tags.has("evil"):
            return True
    except Exception:
        pass
    text = _text_of(obj)
    words = set(text.split())
    return any((kw in words) or (" " in kw and kw in text) for kw in EVIL_KEYWORDS)


def is_scavenger(monster):
    """Return True if monster is a scavenger that feeds on unburied corpses."""
    if monster is None or not getattr(monster.db, "is_monster", False):
        return False
    if getattr(monster.db, "is_scavenger", False):
        return True
    if getattr(monster.db, "is_scavenger", None) is False:
        return False
    text = " ".join(
        str(x or "") for x in (
            getattr(monster, "key", ""),
            getattr(monster.db, "short_name", ""),
            getattr(monster.db, "monster_id", ""),
        )
    ).lower().replace("_", " ")
    words = set(text.split())
    return any((kw in words) or (" " in kw and kw in text) for kw in SCAVENGER_KEYWORDS)


def stamp_corpse_metadata(corpse, monster):
    """Attach rich ecosystem and Necromancer/Reaver metadata onto a newly dropped corpse."""
    if corpse is None or monster is None:
        return corpse
    level = max(1, int(getattr(monster.db, "level", 1) or 1))
    mob_key = str(getattr(monster.db, "monster_id", None) or getattr(monster, "key", "unknown"))
    corpse.db.mob_level = level
    corpse.db.mob_key = mob_key
    corpse.db.is_undead = is_undead_monster(monster)
    corpse.db.is_evil = is_evil_monster(monster)
    corpse.db.necro_reagent_ready = True
    corpse.db.can_animate_zombie = True
    corpse.db.created_at = time.time()
    if getattr(monster.db, "no_corpse", False) or getattr(monster.db, "is_reanimated", False):
        corpse.db.no_reanimation = True
    try:
        from world.undercroft import is_dungeon_monster
        if is_dungeon_monster(monster):
            corpse.db.no_reanimation = True
    except Exception:
        pass
    return corpse


def spill_corpse_loot(corpse, room=None):
    """Move any carried items and unlooted coins from corpse onto the room floor.

    Ensures consuming, burying, scavenging, or purifying a corpse never destroys loot.
    """
    room = room or getattr(corpse, "location", None)
    moved_items = []
    if room is not None:
        for item in list(getattr(corpse, "contents", []) or []):
            item.move_to(room, quiet=True)
            moved_items.append(item)

    gold = 0
    silver = 0
    bronze = 0
    coin_pile = None
    if not getattr(corpse.db, "looted", False):
        gold = int(getattr(corpse.db, "gold", 0) or 0)
        silver = int(getattr(corpse.db, "silver", 0) or 0)
        bronze = int(getattr(corpse.db, "bronze", 0) or 0)
        if room is not None and (gold > 0 or silver > 0 or bronze > 0):
            parts = []
            if gold:
                parts.append("%d gold" % gold)
            if silver:
                parts.append("%d silver" % silver)
            if bronze:
                parts.append("%d bronze" % bronze)
            label = ", ".join(parts)
            coin_pile = create_object(
                "typeclasses.objects.Object",
                key="pile of coins (%s)" % label,
                location=room,
            )
            coin_pile.aliases.add("coins")
            coin_pile.aliases.add("pile")
            coin_pile.aliases.add("pile of coins")
            coin_pile.db.is_coin_pile = True
            coin_pile.db.gold = gold
            coin_pile.db.silver = silver
            coin_pile.db.bronze = bronze
            coin_pile.db.desc = "A scattered pile of %s coins spilled from %s." % (label, corpse.key)
        corpse.db.gold = 0
        corpse.db.silver = 0
        corpse.db.bronze = 0
        corpse.db.looted = True

    return {
        "items": moved_items,
        "gold": gold,
        "silver": silver,
        "bronze": bronze,
        "coin_pile": coin_pile,
    }


def _loot_spill_note(spill):
    bits = []
    coins = []
    if spill["gold"]:
        coins.append("%d gold" % spill["gold"])
    if spill["silver"]:
        coins.append("%d silver" % spill["silver"])
    if spill["bronze"]:
        coins.append("%d bronze" % spill["bronze"])
    if coins:
        bits.append("spilled coins (%s)" % ", ".join(coins))
    if spill["items"]:
        bits.append(", ".join(i.key for i in spill["items"]))
    if not bits:
        return ""
    return " Remaining loot drops onto the ground: %s." % "; ".join(bits)


def ensure_ep(char):
    """Ensure endurance points (ep / max_ep) exist on a character."""
    if getattr(char.db, "max_ep", None) is None:
        level = max(1, int(getattr(char.db, "level", 1) or 1))
        char.db.max_ep = 100 + (level - 1) * 5
    if getattr(char.db, "ep", None) is None:
        char.db.ep = int(char.db.max_ep)
    return int(char.db.ep), int(char.db.max_ep)


ORGANS = (
    "liver", "spleen", "kidney", "ear", "heart", "tongue", "eyeball",
    "marrow", "gizzard", "sweetbread", "lung", "brain",
)

# Dry, snarky, literary remarks. {o} is the organ, {c} is the corpse name.
ORGAN_COMMENTS = (
    "You pluck the {o} from the {c} with the care of a surgeon and the manners of a gull.",
    "You select the {o} of the {c}. The rest may keep its dignity.",
    "One {o}, neatly removed. Somewhere a butcher nods in quiet approval.",
    "You consider the {c} in its entirety, then settle for its {o}. Restraint is a virtue.",
    "The {o} comes free with a small, wet sigh. You pretend not to hear it.",
    "You eat the {o} of the {c}. It tastes of poor decisions and old copper.",
    "A connoisseur would choose the {o}. You are not a connoisseur, but you choose it anyway.",
    "You hold the {o} up to the light, judge it acceptable, and swallow.",
    "The {c} will not be needing its {o}. You make sure of that.",
    "You worry the {o} loose and eat it slowly, like a noble at a very bad banquet.",
    "Nothing improves a dull afternoon like the {o} of a {c}. Almost nothing.",
    "You take the {o} and leave the rest for the crows, who have standards too.",
    "The {o} is chewy, faintly resentful, and oddly restorative.",
    "You extract the {o} with two fingers and no apology.",
    "Historians will not record this meal. The {o} of a {c} rarely makes the chronicles.",
    "You chew the {o} thoughtfully, as if it might explain something.",
    "A small bite of {o}. Your ancestors would be proud, or at least unsurprised.",
    "You pry out the {o}. It is, against all reason, the best part.",
    "The {o} goes down. Your stomach files a formal complaint, then reconsiders.",
    "You dine on the {o} of the {c} with the solemnity of a minor funeral.",
    "One {o}, no garnish. The kitchen regrets to inform you there is no kitchen.",
    "You sample the {o}. It is an acquired taste, and you appear to have acquired it.",
    "The {c} lies still. Its {o} does not, for long.",
    "You remove the {o} as a scholar removes a footnote: precisely, and with some distaste.",
)


def corpse_eat_heal(char, corpse):
    """Small HP restored by one plucked organ: 5 to 10 at Level 1, modest growth."""
    lvl = max(1, int(getattr(corpse.db, "mob_level", 1) or 1))
    clvl = max(1, int(getattr(char.db, "level", 1) or 1))
    heal = 5 + min(3, (lvl - 1) // 3) + min(4, (clvl - 1) // 5)
    weight = getattr(corpse.db, "weight_kg", None)
    try:
        if weight is not None and float(weight) >= 150:
            heal += 1
    except (TypeError, ValueError):
        pass
    # Never more than a typical fight costs: cap at 15 percent of max HP, at least 5.
    try:
        mx = int(char.db.max_hp or 60)
    except Exception:
        mx = 60
    cap = max(5, int(round(mx * 0.15)))
    return max(3, min(heal, cap, 14))


def eat_corpse(char, corpse, rng=None):
    """Race-gated corpse eating: pluck one organ for a small heal. Returns (ok, message)."""
    from world import combat, races, spells

    rng = rng or random
    if corpse is None or not getattr(corpse.db, "is_corpse", False):
        return False, "There is no corpse here to eat."

    if not races.can_eat_corpse(char):
        return False, (
            "Your stomach turns at the thought. Only feral or monstrous races "
            "can feast on raw corpses."
        )

    room = getattr(corpse, "location", None) or getattr(char, "location", None)
    corpse_name = corpse.key
    lvl = max(1, int(getattr(corpse.db, "mob_level", 1) or 1))

    spill = spill_corpse_loot(corpse, room)
    combat.ensure_player_stats(char)
    spells.ensure_sp(char)
    ep, max_ep = ensure_ep(char)

    hp = int(char.db.hp or 0)
    max_hp = int(char.db.max_hp or 1)
    sp = int(char.db.sp or 0)
    max_sp = int(char.db.max_sp or 1)

    hp_raw = corpse_eat_heal(char, corpse)
    ep_raw = 3 + min(4, lvl // 3)
    sp_raw = 2 + min(3, lvl // 4)

    new_hp = min(max_hp, hp + hp_raw)
    new_ep = min(max_ep, ep + ep_raw)
    new_sp = min(max_sp, sp + sp_raw)

    hp_gain = new_hp - hp
    ep_gain = new_ep - ep
    sp_gain = new_sp - sp

    char.db.hp = new_hp
    char.db.ep = new_ep
    char.db.sp = new_sp

    from world import anatomy, corpse_buffs

    weird = corpse_buffs.is_weird_corpse(corpse)
    if weird and not anatomy.is_amorphous(corpse):
        organ = "remains"
        comment = corpse_buffs.pick_weird_dining_line(rng=rng)
    else:
        organ, comment = anatomy.eat_organ_and_comment(
            corpse, corpse_name, ORGANS, ORGAN_COMMENTS, rng=rng
        )
        last = getattr(char.ndb, "last_organ_comment", None)
        tries = 0
        while comment == last and tries < 5:
            organ, comment = anatomy.eat_organ_and_comment(
                corpse, corpse_name, ORGANS, ORGAN_COMMENTS, rng=rng
            )
            tries += 1
        char.ndb.last_organ_comment = comment

    corpse.db.eaten = True
    corpse.delete()

    if room is not None:
        room.msg_contents(
            "%s crouches over the %s and plucks out something unpleasant." % (char.key, corpse_name),
            exclude=[char],
        )

    note = _loot_spill_note(spill)
    gains = []
    if hp_gain:
        gains.append("+%d HP" % hp_gain)
    if ep_gain:
        gains.append("+%d EP" % ep_gain)
    if sp_gain:
        gains.append("+%d SP" % sp_gain)
    gain_text = ", ".join(gains) if gains else "nothing, you are already hale"
    msg = "|g%s|n\nYou devour the %s: %s.%s" % (comment, organ, gain_text, note)
    if weird:
        buff_label, _ = corpse_buffs.apply_weird_corpse_buff(char, rng=rng)
        if buff_label:
            msg += "\n|mStatus: %s (2 min)|n" % buff_label
    return True, msg


DIG_GRAVE_EP = 3  # endurance cost of digging a grave


def bury_corpse(char, corpse):
    """Dig a grave and bury a corpse. Returns (ok, message)."""
    from world import combat

    if corpse is None or not getattr(corpse.db, "is_corpse", False):
        return False, "There is no corpse here to bury."

    room = getattr(corpse, "location", None) or getattr(char, "location", None)
    corpse_name = corpse.key
    short_name = getattr(corpse.db, "short_name", None) or corpse_name
    lvl = max(1, int(getattr(corpse.db, "mob_level", 1) or 1))
    try:
        combat.spend_ep(char, DIG_GRAVE_EP)
    except Exception:
        pass

    spill = spill_corpse_loot(corpse, room)
    combat.ensure_player_stats(char)

    xp_gain = 5 + lvl * 2
    from world.character_creation import rewards_allowed
    if not rewards_allowed(char):
        xp_gain = 0
    char.db.xp = int(char.db.xp or 0) + xp_gain
    char.db.piety = int(getattr(char.db, "piety", 0) or 0) + 1
    char.db.graves_dug = int(getattr(char.db, "graves_dug", 0) or 0) + 1

    if room is not None:
        mound = create_object(
            "typeclasses.objects.Object",
            key="fresh grave mound",
            location=room,
        )
        mound.aliases.add("grave")
        mound.aliases.add("mound")
        mound.locks.add("get:false()")
        mound.db.is_grave_mound = True
        mound.db.buried_name = short_name
        mound.db.decay_at = time.time() + GRAVE_MOUND_DECAY_SECONDS
        mound.db.desc = "A neatly turned mound of fresh earth marking the resting place of %s." % short_name

    corpse.delete()

    if room is not None:
        room.msg_contents(
            "%s digs a shallow grave and lays the %s to rest." % (char.key, corpse_name),
            exclude=[char],
        )

    note = _loot_spill_note(spill)
    msg = (
        "|cYou dig a grave and lay the %s to rest, shielding it from scavengers and dark rites. "
        "(+%d XP, +1 piety)|n%s"
        % (corpse_name, xp_gain, note)
    )
    return True, msg


def is_paladin(char):
    """Return True if char is a sworn Paladin or has learned Purify Corpse."""
    if char is None:
        return False
    cls = str(getattr(char.db, "char_class", "") or "").strip().lower()
    if cls in ("paladin", "crusader", "oathkeeper", "high crusader"):
        return True
    fg = str(getattr(char.db, "freestanding_guild", "") or "").strip().lower()
    if "paladin" in fg:
        return True
    skills = getattr(char.db, "skills", None) or {}
    if hasattr(skills, "get") and float(skills.get("purify_corpse", 0) or 0) > 0:
        return True
    return False


def righteous_fervor_bonuses(char, now=None):
    """Return active Righteous Fervor combat bonuses for char."""
    now = time.time() if now is None else float(now)
    rec = getattr(char.db, "righteous_fervor", None)
    if not hasattr(rec, "get"):
        return {"active": False, "damage_mult": 1.0, "hit_bonus": 0.0, "holy_power": 0, "doubled": False, "remaining": 0.0}
    exp = float(rec.get("expires_at", 0) or 0)
    if exp <= now:
        return {"active": False, "damage_mult": 1.0, "hit_bonus": 0.0, "holy_power": 0, "doubled": False, "remaining": 0.0}
    return {
        "active": True,
        "damage_mult": float(rec.get("damage_mult", 1.15) or 1.15),
        "hit_bonus": float(rec.get("hit_bonus", 0.05) or 0.05),
        "holy_power": int(rec.get("holy_power", 10) or 10),
        "doubled": bool(rec.get("doubled", False)),
        "remaining": round(exp - now, 1),
    }


def purify_corpse(char, corpse):
    """Paladin cleansing pyre rite. Consumes corpse, restores SP/EP, grants Righteous Fervor."""
    from world import combat, spells

    if not is_paladin(char):
        return False, "Only sworn Paladins know the rite of the cleansing pyre."

    if corpse is None or not getattr(corpse.db, "is_corpse", False):
        return False, "There is no corpse here to purify."

    room = getattr(corpse, "location", None) or getattr(char, "location", None)
    corpse_name = corpse.key
    lvl = max(1, int(getattr(corpse.db, "mob_level", 1) or 1))
    is_unholy = bool(
        getattr(corpse.db, "is_undead", False)
        or getattr(corpse.db, "is_evil", False)
        or is_undead_monster(corpse)
        or is_evil_monster(corpse)
    )
    mult = 2 if is_unholy else 1

    spill = spill_corpse_loot(corpse, room)
    combat.ensure_player_stats(char)
    spells.ensure_sp(char)
    ep, max_ep = ensure_ep(char)
    sp = int(char.db.sp or 0)
    max_sp = int(char.db.max_sp or 1)

    sp_raw = (8 + lvl * 3) * mult
    ep_raw = (12 + lvl * 4) * mult
    new_sp = min(max_sp, sp + sp_raw)
    new_ep = min(max_ep, ep + ep_raw)
    sp_gain = new_sp - sp
    ep_gain = new_ep - ep
    char.db.sp = new_sp
    char.db.ep = new_ep

    duration = RIGHTEOUS_FERVOR_SECONDS
    dmg_mult = 1.30 if is_unholy else 1.15
    hit_bonus = 0.10 if is_unholy else 0.05
    holy_power = 20 if is_unholy else 10

    # First Paladin server-first boon amplifies purification fervor slightly.
    try:
        from world import achievements
        if "first_paladin" in achievements.equipped_legendaries(char):
            dmg_mult = round(dmg_mult + 0.05, 2)
            duration += 15.0
    except Exception:
        pass

    char.db.righteous_fervor = {
        "expires_at": time.time() + duration,
        "damage_mult": dmg_mult,
        "hit_bonus": hit_bonus,
        "holy_power": holy_power,
        "doubled": is_unholy,
    }

    corpse.delete()

    if room is not None:
        room.msg_contents(
            "|Y%s raises a hand over the %s, reducing it to clean ash in sacred silver-gold flame!|n"
            % (char.key, corpse_name),
            exclude=[char],
        )

    note = _loot_spill_note(spill)
    bonus_tag = " (DOUBLED against unholy remains!)" if is_unholy else ""
    pct = int(round((dmg_mult - 1.0) * 100))
    msg = (
        "|YSacred silver-gold flame engulfs the %s, reducing it to clean ash.|n\n"
        "|gYou restore %d SP and %d EP and gain Righteous Fervor (+%d%% damage, +%d%% hit, +%d holy power for %ds)%s.|n%s"
        % (
            corpse_name,
            sp_gain,
            ep_gain,
            pct,
            int(round(hit_bonus * 100)),
            holy_power,
            int(duration),
            bonus_tag,
            note,
        )
    )
    return True, msg


def can_animate_corpse(corpse):
    """Hook for Necromancers/Reavers checking whether an unburied corpse can be animated."""
    if corpse is None or not getattr(corpse.db, "is_corpse", False):
        return False
    return bool(getattr(corpse.db, "can_animate_zombie", True))


def harvest_necro_reagent(char, corpse):
    """Hook for Necromancers/Reavers harvesting a reagent from an unburied corpse."""
    if corpse is None or not getattr(corpse.db, "is_corpse", False):
        return False, "There is no corpse here to harvest."
    if not getattr(corpse.db, "necro_reagent_ready", False):
        return False, "This corpse has already been stripped of reagents."
    corpse.db.necro_reagent_ready = False
    lvl = max(1, int(getattr(corpse.db, "mob_level", 1) or 1))
    reagents = dict(getattr(char.db, "necro_reagents", None) or {})
    reagents["bone_essence"] = int(reagents.get("bone_essence", 0)) + max(1, lvl // 2)
    char.db.necro_reagents = reagents
    return True, "You harvest %d bone essence from the %s." % (max(1, lvl // 2), corpse.key)


def _safe_float(val, default=0.0):
    """Coerce a db attribute to float safely, ignoring corrupted SaverList/SaverDict values."""
    if val is None or isinstance(val, (bool, list, dict, tuple, set)):
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def scavenger_feed_tick(now=None, force=False):
    """Periodic tick: scavenger monsters in the same room as an unburied corpse feed on it."""
    from world import combat, monsters

    now = time.time() if now is None else float(now)
    fed_count = 0

    from world import dog_companion
    from world.dog_companion import is_companion
    for corpse in list(monsters.corpses()):
        room = getattr(corpse, "location", None)
        if room is None:
            continue
        created = _safe_float(getattr(corpse.db, "created_at", 0), 0.0)
        if not created:
            corpse.db.created_at = now
            continue
        wait = _safe_float(getattr(corpse.db, "scavenge_wait", None), -1.0)
        if wait < 0.0:
            import random as _r
            wait = corpse.db.scavenge_wait = _r.uniform(SCAVENGE_WAIT_MIN, SCAVENGE_WAIT_MAX)
        if not force and (now - created) < wait:
            continue

        scavengers = []
        for obj in list(room.contents):
            companion = is_companion(obj)
            if not is_scavenger(obj) and not companion:
                continue
            if companion:
                if not corpse.pk or corpse.db.eaten or corpse.db.buried or corpse.db.is_buried:
                    continue
                if room.location is not None:
                    continue
                if dog_companion.companion_busy(obj):
                    continue
            if int(getattr(obj.db, "hp", 0) or 0) <= 0:
                continue
            if combat.in_combat(obj):
                continue
            last_feed = _safe_float(getattr(obj.db, "last_scavenge_at", 0), 0.0)
            if not force and (now - last_feed) < SCAVENGE_COOLDOWN_SECONDS:
                continue
            scavengers.append(obj)

        if not scavengers:
            continue

        mon = scavengers[0]
        lvl = max(1, int(getattr(corpse.db, "mob_level", 1) or 1))
        corpse_name = corpse.key
        spill_corpse_loot(corpse, room)

        max_hp = max(1, int(getattr(mon.db, "max_hp", 10) or 10))
        hp = int(getattr(mon.db, "hp", max_hp) or 0)
        heal = max(5, int(round(max_hp * 0.25)) + lvl * 3)
        mon.db.hp = min(max_hp, hp + heal)
        mon.db.last_scavenge_at = now
        if is_companion(mon):
            from world.dog_collar import mark_fed
            mark_fed(mon)

        try:
            mon_label = mon.tier_name()
        except Exception:
            mon_label = getattr(mon.db, "short_name", None) or mon.key
        if mon_label:
            mon_label = mon_label[0].upper() + mon_label[1:]

        if is_companion(mon):
            room.msg_contents(dog_companion.corpse_line(mon, corpse_name, int(mon.db.hp or 0) - hp))
            if int(mon.db.hp or 0) >= max_hp and mon.db.wound:
                mon.db.wound = None
        else:
            room.msg_contents(
                "%s tears into the %s, bolstering its strength." % (mon_label, corpse_name)
            )
        corpse.db.eaten = True
        corpse.delete()
        fed_count += 1
        try:
            from world.puke import maybe_puke
            maybe_puke(mon, corpse_name)
        except Exception:
            pass

    return fed_count


def cleanup_grave_mounds(now=None):
    """Remove expired decorative grave mounds cleanly."""
    now = time.time() if now is None else float(now)
    removed = 0
    for obj in ObjectDB.objects.filter(db_key="fresh grave mound"):
        if not getattr(obj.db, "is_grave_mound", False):
            continue
        decay_at = getattr(obj.db, "decay_at", None)
        if decay_at and now >= float(decay_at):
            obj.delete()
            removed += 1
    return removed


# ------------------------------------------------------------ autoloot / autodig
RISE_MIN_SECONDS = 90.0
RISE_MAX_SECONDS = 150.0
RISEN_XP_CAP = 350


def loot_corpse_quietly(char, corpse):
    """Loot coins and carried items from a corpse. Returns (gold, silver, bronze, items)."""
    from world import combat

    if corpse is None or getattr(corpse.db, "looted", False):
        return 0, 0, 0, []
    gold = int(getattr(corpse.db, "gold", 0) or 0)
    silver = int(getattr(corpse.db, "silver", 0) or 0)
    bronze = int(getattr(corpse.db, "bronze", 0) or 0)
    combat.ensure_player_stats(char)
    # Gold-only economy: every coin on a corpse is gold.
    total = gold + silver + bronze
    if total:
        from world import shop_economy
        shop_economy.add_purse(char, total)
    gold, silver, bronze = total, 0, 0
    items = []
    for item in list(getattr(corpse, "contents", []) or []):
        if item.move_to(char, quiet=True):
            items.append(item)
    corpse.db.looted = True
    corpse.db.gold = 0
    corpse.db.silver = 0
    corpse.db.bronze = 0
    return gold, silver, bronze, items


def _coin_words(gold, silver, bronze):
    parts = []
    if gold:
        parts.append("%d gold" % gold)
    if silver:
        parts.append("%d silver" % silver)
    if bronze:
        parts.append("%d bronze" % bronze)
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def after_kill(char, corpse):
    """Run autoloot and autodig for a freshly slain corpse."""
    if char is None or corpse is None or corpse.location is None:
        return
    if getattr(char.db, "autoloot", False):
        gold, silver, bronze, items = loot_corpse_quietly(char, corpse)
        coins = _coin_words(gold, silver, bronze)
        if coins:
            char.msg("You loot %s." % coins)
        for item in items:
            char.msg("You take %s." % item.key)
        if not coins and not items:
            char.msg("The corpse holds nothing to loot.")
    if getattr(char.db, "autodig", False) and corpse.pk is not None and corpse.location is not None:
        ok, msg = bury_corpse(char, corpse)
        char.msg(msg)


# ------------------------------------------------------------ reanimation
def schedule_rise(corpse, rng=None):
    """Mark when an unattended corpse may rise again."""
    import random
    rng = rng or random
    corpse.db.rise_at = time.time() + rng.uniform(RISE_MIN_SECONDS, RISE_MAX_SECONDS)
    corpse.db.risen_checked = False
    return corpse.db.rise_at


UNDEAD_REANIMATE_PREFIXES = ("zombie", "ghoul", "ghostly", "skeletal", "undead")


def _risen_name(corpse, rng=None):
    rng = rng or random
    short = str(getattr(corpse.db, "short_name", None) or corpse.key or "corpse")
    short = short.replace("corpse of ", "").strip()
    words = short.split()
    noun = words[-1].lower() if words else "corpse"
    if noun in ("zombie", "skeleton", "undead", "ghoul", "ghost"):
        return rng.choice(("shambling zombie", "restless ghoul", "skeletal husk"))
    prefix = rng.choice(UNDEAD_REANIMATE_PREFIXES)
    return "%s %s" % (prefix, noun)


def risen_undead_xp(level):
    """XP for any risen undead: 115 + 15 per level of the corpse, capped."""
    level = max(1, int(level or 1))
    return max(115, min(RISEN_XP_CAP, 115 + 15 * level))


def is_risen_undead(mob):
    """True for undead that rose from a corpse (zombie, ghoul, skeletal, undead, ghostly)."""
    if mob is None:
        return False
    if getattr(mob.db, "is_reanimated", False):
        return True
    if not getattr(mob.db, "is_undead", False):
        return False
    first = str(mob.key or "").strip().lower().split()
    return bool(first) and first[0] in UNDEAD_REANIMATE_PREFIXES + ("shambling", "restless")


def sync_risen_undead_xp():
    """Raise every live risen undead below the 115 + 15 * level formula. Returns count fixed."""
    from evennia.objects.models import ObjectDB

    fixed = 0
    for mob in ObjectDB.objects.filter(db_typeclass_path__iendswith="Monster"):
        try:
            if not is_risen_undead(mob):
                continue
            want = risen_undead_xp(getattr(mob.db, "level", 1) or 1)
            if int(getattr(mob.db, "xp_reward", 0) or 0) < want:
                mob.db.xp_reward = want
                mob.db.xp = want
                mob.db.exp_value = want
                fixed += 1
        except Exception:
            continue
    return fixed


def reanimate_corpse(corpse):
    """Turn an unattended corpse into a small aggro undead. Returns the undead or None."""
    room = getattr(corpse, "location", None)
    if room is None or not getattr(corpse.db, "is_corpse", False) or corpse.db.eaten:
        return None
    spill_corpse_loot(corpse, room)
    name = _risen_name(corpse)
    level = max(1, int(getattr(corpse.db, "mob_level", 1) or 1))
    xp = risen_undead_xp(level)
    hp = max(8, min(60, 10 + 4 * level))
    mob = create_object("typeclasses.monsters.Monster", key=name, location=room)
    prefix_word = name.split()[0].lower()
    mob.aliases.add(prefix_word)
    mob.aliases.add("zombie")
    mob.aliases.add("undead")
    mob.aliases.add(name.split()[-1])
    mob.db.short_name = name
    mob.db.desc = "A %s, dragged back to its feet by dark hunger. Its eyes are dull and cold." % name
    mob.db.is_monster = True
    mob.db.is_undead = True
    mob.db.is_reanimated = True
    mob.db.no_corpse = True
    mob.db.aggro = True
    mob.db.aggressive = True
    mob.db.level = 1
    mob.db.max_hp = hp
    mob.db.hp = hp
    from world.monster_grading import grade_starter_hp
    grade_starter_hp(mob)
    mob.db.dmg_min = 1
    from world.monster_grading import clamp_damage_range
    mob.db.dmg_min, mob.db.dmg_max = clamp_damage_range(mob.db.level, 1, max(2, min(6, 1 + level)))
    mob.db.xp_reward = xp
    mob.db.exp_value = xp
    mob.db.xp = xp
    mob.db.attack_verb = "claws"
    mob.db.bronze = 0
    mob.db.silver = 0
    mob.db.gold = 0
    mob.locks.add("puppet:false()")
    corpse.delete()
    room.msg_contents("The corpse twitches and rises as a %s!" % name)
    for obj in list(room.contents):
        is_player = (not getattr(obj.db, "is_monster", False)) and (
            bool(getattr(obj, "has_account", False))
            or bool(getattr(obj, "account", None))
            or (
                hasattr(obj, "is_typeclass")
                and obj.is_typeclass("typeclasses.characters.Character")
            )
        )
        if is_player and obj.location == room:
            if aggro_attack(mob, obj):
                break
    return mob


def aggro_attack(mob, char):
    """A reanimated undead immediately attacks a player (joining combat if they are already fighting)."""
    from world import combat

    if mob is None or char is None or mob.location != char.location:
        return False
    if int(getattr(mob.db, "hp", 0) or 0) <= 0:
        return False
    from world.dog_companion import is_companion
    if is_companion(mob):
        return False
    if getattr(mob.db, "is_reanimated", False):
        char.msg("|rThe %s lurches at you!|n" % (mob.db.short_name or mob.key))
    else:
        char.msg(battle_cry(mob))
    if getattr(char.ndb, "combat_target", None) is not None:
        if hasattr(combat, "engage_additional_mob"):
            combat.engage_additional_mob(char, mob)
        return True
    combat.start_combat(char, mob, announce=False)
    return True


def check_aggro_on_enter(char, room):
    """Called when a player enters a room: reanimated undead attack on sight."""
    if room is None or char is None:
        return False
    if getattr(char.db, "is_monster", False):
        return False
    try:
        from typeclasses.rooms import _is_aggro_monster
    except Exception:
        _is_aggro_monster = None
    attacked = False
    for obj in list(room.contents):
        if obj is char:
            continue
        undead = getattr(obj.db, "is_reanimated", False) and getattr(obj.db, "aggro", False)
        generic = bool(_is_aggro_monster and _is_aggro_monster(obj))
        if undead or generic:
            if aggro_attack(obj, char):
                attacked = True
    return attacked


BATTLE_CRIES = (
    "{N} yells: RAH!",
    "{N} roars: RAH! and charges you.",
    "{N} spots you. RAH!",
    "{N} screams RAH! and attacks on sight.",
    "RAH! {N} lunges at you.",
    "{N} bellows RAH! No small talk.",
    "{N} howls: RAAAH!",
    "{N} shrieks and goes straight for you.",
    "{N} sees you. RAH! Here it comes.",
    "{N} snarls RAH! and attacks.",
    "{N} hollers RAH! Manners optional.",
    "RAH! {N} has decided you are lunch.",
    "{N} roars RAH! and rushes in.",
    "{N} yells RAH! like it means it.",
    "{N} lets out a war cry. RAH!",
    "{N} growls: RAH! Get over here.",
    "RAH! {N} skips the introductions.",
    "{N} bellows RAH! and swings first.",
    "{N} spots you and loses it. RAH!",
    "{N} screeches RAH! and comes at you.",
    "{N} yells RAH! Nobody invited you.",
    "{N} rolls toward you. RAH!",
)


def battle_cry(mob):
    """Plain on-sight battle cry for an aggro monster."""
    import random as _r
    n = str(getattr(mob.db, "short_name", None) or mob.key or "Something").strip()
    if n[:1].islower() and not n.lower().startswith(("the ", "a ", "an ")):
        n = "the " + n
    n = n[:1].upper() + n[1:]
    return _r.choice(BATTLE_CRIES).format(N=n)


CORPSE_FATES = ("rot", "roaches", "undead")
CORPSE_ROACH_COUNT = 5
CORPSE_ROACH_ROOM_CAP = 10
CORPSE_ROACH_SECONDS = 600.0


def corpse_can_transform(corpse):
    """Whether an unattended corpse may turn into undead or cockroaches."""
    from world import monsters

    room = getattr(corpse, "location", None)
    if room is None:
        return False
    if room.location is not None:
        return False
    if corpse.db.eaten or corpse.db.no_corpse or corpse.db.no_reanimation:
        return False
    if monsters.is_safe_room(room):
        return False
    for flag in ("safe", "is_safe", "is_peaceful", "peaceful", "no_combat",
                 "no_corpse", "no_corpses", "undercroft_room", "is_dungeon", "dungeon"):
        if getattr(room.db, flag, False):
            return False
    try:
        if room.tags.has(category="undercroft_id"):
            return False
    except Exception:
        pass
    return True


def rot_corpse(corpse):
    """Only player corpses retain their previous rotting behaviour."""
    from world import corpse_cockroaches
    if not corpse_cockroaches.is_player_corpse(corpse):
        return None
    room = corpse.location
    spill = spill_corpse_loot(corpse, room)
    name = corpse.key
    corpse.delete()
    if room is not None:
        room.msg_contents("The %s rots away.%s" % (name, _loot_spill_note(spill)))


def burst_corpse_roaches(corpse, now=None):
    from world import corpse_cockroaches

    if corpse is None or corpse.location is None or corpse_cockroaches.is_player_corpse(corpse):
        return []
    return corpse_cockroaches.arrive(corpse, now=now)


def resolve_corpse_fate(corpse, now=None, rng=None):
    """Player corpses keep their old fate. Monster corpses attract cockroaches."""
    from world import corpse_cockroaches

    if corpse is None or corpse.pk is None or corpse.location is None:
        return None
    if not corpse.db.is_corpse or corpse.db.eaten:
        return None
    if not corpse_cockroaches.is_player_corpse(corpse):
        corpse.db.risen_checked = True
        corpse_cockroaches.arrive(corpse, now=now, rng=rng)
        return "roaches"
    if not corpse_can_transform(corpse):
        corpse.db.risen_checked = True
        return None
    rng = rng or random
    fate = rng.choice(CORPSE_FATES)
    corpse.db.risen_checked = True
    if fate == "rot":
        rot_corpse(corpse)
    elif fate == "roaches":
        pass
    else:
        reanimate_corpse(corpse)
    return fate


def expire_corpse_roaches(now=None):
    """Remove temporary corpse roaches after ten minutes."""
    now = time.time() if now is None else now
    expired = 0
    for roach in list(ObjectDB.objects.filter(db_tags__db_category="corpse_roach",
                                              db_tags__db_key="corpse_roach")):
        try:
            until = roach.db.corpse_roach_expires_at
            if not until or now < float(until):
                continue
            from world import corpse_cockroaches
            if roach.db.corpse_cleanup or roach.db.corpse_roach_leaving:
                if corpse_cockroaches.scatter_expired(roach):
                    expired += 1
                continue
            room = roach.location
            if room is not None:
                from world import combat
                for obj in list(room.contents):
                    if getattr(obj.ndb, "combat_target", None) == roach:
                        rest = [m for m in list(getattr(obj.ndb, "engaged_mobs", None) or [])
                                if m != roach and combat._alive_foe(obj, m)]
                        if rest:
                            obj.ndb.combat_target = rest[0]
                            obj.ndb.engaged_mobs = rest
                        else:
                            combat.stop_combat(obj, "The cockroach scuttles away.")
                    else:
                        engaged = list(getattr(obj.ndb, "engaged_mobs", None) or [])
                        if roach in engaged:
                            obj.ndb.engaged_mobs = [m for m in engaged if m != roach]
            roach.delete()
            expired += 1
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    return expired


def reanimation_tick(now=None):
    """Resolve uneaten corpses whose existing corpse timer has passed."""
    from evennia.objects.models import ObjectDB

    from world import corpse_cockroaches

    now = now or time.time()
    corpse_cockroaches.tick(now)
    risen = 0
    for corpse in ObjectDB.objects.filter(db_typeclass_path="typeclasses.monsters.Corpse"):
        try:
            from world import corpse_cockroaches
            if not corpse_cockroaches.is_player_corpse(corpse):
                continue
            if corpse.location is None or not getattr(corpse.db, "is_corpse", False):
                continue
            if corpse.db.eaten or corpse.db.risen_checked:
                continue
            rise_at = _safe_float(getattr(corpse.db, "rise_at", None), 0.0)
            if rise_at <= 0.0:
                # Corpses from before this feature, or corrupted/lost timers: give them a timer now.
                schedule_rise(corpse)
                continue
            if now < rise_at:
                continue
            if resolve_corpse_fate(corpse, now=now) == "undead":
                risen += 1
        except Exception:
            from evennia.utils import logger
            logger.log_trace()
    return risen
