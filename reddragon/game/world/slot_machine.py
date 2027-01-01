"""
Lucky Lever slot machine, south of Gnosis's Shrine.
Each pull costs 10 gold and reveals three wheels over 5.5 seconds.
"""

import random
import time

from evennia.utils.utils import delay

COST = 10
SPIN_TIME = 5.5

DESCRIPTION = (
    "A brass slot machine with three wheels\n"
    "behind glass. A pull costs 10 gold.\n"
    "Type pull to play.\n"
    "Three of a kind gives that piece:\n"
    "swords, boots, gloves, helms,\n"
    "shields, vests or rings.\n"
    "Three gems: magic gear.\n"
    "Two or three coins: gold."
)

# Set entry: game slot, basic name, better name, magic name, aliases.
STARTER_SET = {
    "weapon": ("weapon", "Iron shortsword", "Iron longsword", "Glowing runesword", ["sword", "shortsword", "weapon"]),
    "shield": ("shield", "Small wooden shield", "Large wooden shield", "Moonlit shield", ["shield"]),
    "helm": ("head", "Leather helm", "Iron helm", "Starlit helm", ["helm", "helmet", "head"]),
    "body": ("torso", "Leather vest", "Iron chain shirt", "Enchanted leather vest", ["vest", "shirt", "armor", "armour"]),
    "boots": ("feet", "Leather boots", "Reinforced boots", "Softstep boots", ["boots", "boot"]),
    "gloves": ("hands", "Leather gloves", "Studded gloves", "Suregrip gloves", ["gloves", "glove"]),
    "ring": ("finger", "Copper ring", "Silver ring", "Moonstone ring", ["ring"]),
}

SLOT_ALIASES = {
    "weapon": "weapon", "weapons": "weapon", "mainhand": "weapon", "main hand": "weapon",
    "shield": "shield", "offhand": "shield", "off hand": "shield",
    "head": "helm", "helm": "helm", "helmet": "helm",
    "torso": "body", "body": "body", "chest": "body", "armor": "body",
    "feet": "boots", "foot": "boots", "boots": "boots",
    "hands": "gloves", "hand": "gloves", "left hand": "gloves", "right hand": "gloves",
    "gloves": "gloves",
    "finger": "ring", "left finger": "ring", "right finger": "ring",
    "ring": "ring", "rings": "ring",
}

CLINK_LINES = (
    "Clink... clink... clink...",
    "The brass wheels clatter to life...",
    "Gears grind behind the cloudy glass...",
    "The wheels whir with great confidence.",
    "Clunk... whir... clink...",
    "The machine ticks like a bored clock.",
)
WOBBLE_LINES = (
    "The third wheel wobbles... [%s]",
    "The last wheel hesitates... [%s]",
    "The third wheel creaks... [%s]",
    "The last wheel shivers... [%s]",
    "The third wheel ponders... [%s]",
)

JUNK_LINES = (
    "Your gold stays here. No comment.",
    "The prize tray remains disappointed.",
    "Your gold has found a new home.",
    "The lever returns. Your gold won't.",
    "Fortune shrugs and looks elsewhere.",
    "The machine hums. It sounds well fed.",
    "You support local brass. Admirable.",
    "The tray coughs up absolutely nothing.",
    "Luck was here earlier, apparently.",
    "The machine accepts your donation.",
    "That was educational. Slightly.",
    "The wheels decline to negotiate.",
    "You hear the cash drawer close.",
    "Brass: one. Adventurer: nothing.",
    "The machine seems quietly satisfied.",
    "No prize. The lantern looks away.",
    "Persistence noted. Not rewarded.",
    "The dust in the tray stays put.",
    "Another gift to the machinery.",
    "The machine would like to thank you.",
    "Close only counts in other buildings.",
    "Nothing. Even the floor is unmoved.",
)

WIN_LINES = (
    "The machine surrenders something.",
    "Luck has briefly remembered your name.",
    "The brass seems reluctant about this.",
    "Bells ring, mostly from surprise.",
    "The machine pays out under protest.",
    "A miracle of modest proportions.",
    "The lever bows to your determination.",
    "For once, the machinery behaves.",
    "The tray wakes up and does its job.",
    "Somewhere, a bookkeeper winces.",
    "The wheels have grown a conscience.",
    "Fortune tips its hat, barely.",
    "The machine pretends this was planned.",
    "Against its better judgment, it pays.",
    "Your luck is suspiciously adequate.",
    "The lantern approves by flickering.",
    "A rare moment of mechanical kindness.",
    "The brass opens a grudging pocket.",
    "The machine looks a little betrayed.",
    "Today, pulling things has paid off.",
    "Even a machine must lose occasionally.",
    "The wheels offer a small apology.",
)

FIFTH_HAND = (
    "Worn by probably hundreds of adventurers. Washed by none of them.",
    "Fifth hand at best. Watch out for ringworm.",
    "It smells like a goblin slept in it. A goblin did.",
    "Crusty in places that should never be crusty.",
    "Previous owners: many. Previous baths: zero.",
    "Faint stains tell the story of a dozen bad days.",
    "It has its own smell. The smell has its own smell.",
    "Staph infection, included at no extra cost.",
    "Something lives in the lining. It pays no rent.",
    "Stiff with old sweat and older regrets.",
    "Someone carved their initials inside. Then someone else did. Then six more.",
    "Hand-me-down from a hand-me-down from a corpse, probably.",
    "Even the moths gave up on this one.",
    "You could wring it out. Please do not.",
    "It squeaks. It should not squeak.",
    "The leather is more patch than leather.",
    "Smells of feet, fear and fried onions.",
    "The tag inside just says: Good luck.",
    "Certified pre-owned. Certified unwashed.",
    "A rash is waiting for you inside. It is patient.",
    "The machine was clearly glad to be rid of it.",
    "Still warm from the last owner. Nobody knows where he went.",
)


PLURALS = {"SKULL": "skulls", "BOOT": "boots", "SWORD": "swords", "COIN": "coins", "GEM": "gems",
           "GLOVE": "gloves", "HELM": "helms", "SHIELD": "shields", "VEST": "vests", "RING": "rings"}

# Each gear symbol pays out exactly its own piece (Sebastian 29 Dec: three boots must give boots).
ENTRY_SYMBOL = {"weapon": "SWORD", "boots": "BOOT", "gloves": "GLOVE", "helm": "HELM",
                "shield": "SHIELD", "body": "VEST", "ring": "RING"}
SYMBOL_ENTRY = {v: k for k, v in ENTRY_SYMBOL.items()}


def machine_here(char):
    room = getattr(char, "location", None)
    if room is None:
        return None
    for o in room.contents:
        if getattr(o.db, "slot_machine", False):
            return o
    return None


def item_slots(obj):
    """Return the starter-set entries covered by an item."""
    db = obj.db
    category = str(db.category or "").lower()
    if db.consumable_type:
        return set()
    found = set()
    if category == "weapon":
        found.add("weapon")
    if db.wielded and category != "armor":
        found.add("weapon")
    if str(db.jewelry_kind or "").lower() == "ring":
        found.add("ring")
    for value in (db.slot, db.worn_slot):
        key = str(value or "").lower().strip()
        if key in SLOT_ALIASES:
            entry = SLOT_ALIASES[key]
            if entry == "weapon" or category in ("armor", "armour", "clothing", "jewelry", "ring") or db.worn_slot or db.slot_starter:
                found.add(entry)
    if db.slot_starter in STARTER_SET:
        found.add(db.slot_starter)
    if not found and category in ("armor", "weapon"):
        import re
        name = str(obj.key or "").lower()
        for entry, words in (
            ("shield", r"shield|buckler"),
            ("helm", r"helm|helmet|cap|hood"),
            ("boots", r"boots?|shoes|sandals"),
            ("gloves", r"gloves?|gauntlets?"),
            ("ring", r"ring"),
            ("body", r"vest|shirt|breastplate|cuirass|robe|tunic|mail"),
        ):
            if re.search(r"\b(?:%s)\b" % words, name):
                found.add(entry)
                break
    return found


def owned_items(char):
    """Items the character carries or wears, including those in carried bags."""
    found = {entry: [] for entry in STARTER_SET}
    stack = list(char.contents)
    seen = set()
    while stack:
        obj = stack.pop()
        if obj.pk in seen:
            continue
        seen.add(obj.pk)
        # The Guild Master's spare does not take away the player's chance to win a slot weapon.
        if not obj.db.guild_spare:
            for entry in item_slots(obj):
                found[entry].append(obj)
        if obj.is_typeclass("typeclasses.items.GameItem", exact=False):
            stack.extend(obj.contents)
    return found


def is_complete(char, owned=None):
    owned = owned if owned is not None else owned_items(char)
    if char.db.slot_starter_complete:
        return True
    return all(owned[entry] for entry in STARTER_SET)


def compatible(symbol, missing):
    if symbol in SYMBOL_ENTRY:
        return [e for e in missing if e == SYMBOL_ENTRY[symbol]]
    if symbol == "GEM":
        return list(missing)
    return []


def _shuffle(items, rng):
    items = list(items)
    for i in range(len(items) - 1, 0, -1):
        j = int(rng.random() * (i + 1))
        if j > i:
            j = i
        items[i], items[j] = items[j], items[i]
    return items


def choose_entry(symbol, missing, rng):
    options = compatible(symbol, missing)
    if not options:
        return None
    if "weapon" in options and symbol == "SWORD":
        return "weapon"
    return rng.choice(options)


def spin_wheels(char, rng=None):
    """Choose weighted wheels suited to the character's missing equipment."""
    rng = rng or random
    owned = owned_items(char)
    complete = is_complete(char, owned)
    missing = [] if complete else [e for e in STARTER_SET if not owned[e]]
    roll = rng.random() * 100

    if not complete:
        # 35% gear: seven pieces take about 20 pulls on average.
        gear, magic, pair, triple = 34, 1, 38, 2
    else:
        # Keep the finished machine from becoming an endless source of gold.
        gear, magic, pair, triple = 12, 2, 35, 1

    entry = None
    tier = 0
    if roll < gear:
        tier = 1 if rng.random() < (5.0 / 34.0 if not complete else 0) else 0
        if complete:
            symbol = rng.choice(tuple(SYMBOL_ENTRY))
        else:
            if "weapon" in missing and rng.random() < 0.5:
                entry = "weapon"
            else:
                entry = rng.choice(missing)
            symbol = ENTRY_SYMBOL[entry]
        wheels = [symbol] * 3
    elif roll < gear + magic:
        tier = 2
        entry = rng.choice(missing) if missing else None
        wheels = ["GEM"] * 3
    elif roll < gear + magic + pair:
        other = rng.choice(("SKULL", "BOOT", "SWORD", "GEM"))
        wheels = _shuffle(["COIN", "COIN", other], rng)
    elif roll < gear + magic + pair + triple:
        wheels = ["COIN"] * 3
    else:
        kind = int(rng.random() * 2)
        if kind == 0:
            wheels = ["SKULL"] * 3
        else:
            # Distinct symbols, with at most one coin: never a paying combination.
            symbols = rng.choice((
                ("SKULL", "SWORD", "BOOT"),
                ("SKULL", "SWORD", "GEM"),
                ("SKULL", "BOOT", "GEM"),
                ("SKULL", "SWORD", "COIN"),
                ("SKULL", "BOOT", "COIN"),
                ("SKULL", "GEM", "COIN"),
                ("SWORD", "BOOT", "GEM"),
            ))
            wheels = _shuffle(symbols, rng)
    return wheels, entry, tier


def _adapted(char):
    from world.guild_weapons import slot_weapon

    family = slot_weapon(char)
    return family if family and family != "sword" else None


def display_symbol(char, symbol, plural=False):
    """Internal weapon symbol stays SWORD; show the weapon the player can win."""
    if symbol == "SWORD":
        family = _adapted(char)
        if family:
            from world.guild_weapons import WEAPONS

            if family == "knuckles":
                return WEAPONS[family][3].upper() if plural else "BRASS KNUCKLES"
            return WEAPONS[family][3].upper() if plural else family.upper()
    return PLURALS.get(symbol, symbol).upper() if plural else symbol


def evaluate(wheels):
    """Only the displayed wheels determine the kind of prize."""
    wheels = tuple(wheels)
    if len(wheels) != 3:
        raise ValueError("A spin needs three wheels")
    a, b, c = wheels
    if a == b == c:
        if a == "SKULL":
            return "junk"
        if a == "COIN":
            return "coins"
        if a == "GEM":
            return "jackpot"
        if a in SYMBOL_ENTRY:
            return "gear"
    if wheels.count("COIN") == 2:
        return "gold"
    return "junk"


def _give(char, entry, tier):
    from evennia.utils.create import create_object

    slot, *names, aliases = STARTER_SET[entry]
    family = None
    if entry == "weapon":
        from world import guild_weapons

        family = guild_weapons.slot_weapon(char)
        if family:
            damage, length, names, _ = guild_weapons.WEAPONS[family]
            aliases = [family, "weapon"]
            if family == "bow":
                aliases.append("shortbow")
            elif family == "knuckles":
                aliases.append("brass knuckles")
    name = names[tier]
    obj = create_object("typeclasses.items.GameItem", key=name, location=char)
    obj.db.slot_starter = entry
    obj.db.slot = slot
    obj.db.category = "weapon" if entry == "weapon" else "armor"
    obj.db.weight = 0.1 if entry == "ring" else 0.8
    obj.db.value = (4, 6, 8)[tier]
    obj.db.material = "leather and iron"
    for alias in aliases:
        obj.aliases.add(alias)
    if entry == "weapon":
        obj.db.weapon_type = "slash"
        obj.db.length = "60 cm"
        if family:
            obj.db.weapon_family = family
            obj.db.weapon_type = damage
            obj.db.length = length
            if family in ("staff", "bow"):
                obj.db.material = "wood and leather"
            elif family == "wand":
                obj.db.material = "wood"
                obj.db.weight = 0.15
            elif family == "knuckles":
                obj.db.material = "brass and leather"
                obj.db.fist_weapon = True
        obj.db.two_handed = False
        obj.db.damage_bonus = (1, 2, 4)[tier]
        if family == "wand":
            obj.db.damage_bonus = (0, 1, 2)[tier]
        stats = "Stats: damage bonus %d." % obj.db.damage_bonus
    elif entry == "ring":
        obj.db.jewelry = True
        obj.db.jewelry_kind = "ring"
        obj.db.jewel_bonuses = {"CON": (1, 2, 3)[tier]}
        obj.db.valid_verbs = ["wear"]
        stats = "Bonuses: +%d CON." % (tier + 1)
    else:
        obj.db.valid_verbs = ["wear"]
        bonus_amt = tier + 1
        atk_pct = 2 * (tier + 1)
        if entry in ("boots", "gloves"):
            obj.db.jewel_bonuses = {"DEX": bonus_amt}
            obj.db.attack_pct_bonus = atk_pct
            stats = "Bonuses: +%d DEX, +%d%% attack." % (bonus_amt, atk_pct)
        elif entry == "shield":
            obj.db.jewel_bonuses = {"STR": bonus_amt, "CON": bonus_amt}
            stats = "Bonuses: +%d STR, +%d CON." % (bonus_amt, bonus_amt)
        elif entry == "helm":
            obj.db.jewel_bonuses = {"INT": bonus_amt, "WIS": bonus_amt}
            stats = "Bonuses: +%d INT, +%d WIS." % (bonus_amt, bonus_amt)
        else:
            obj.db.jewel_bonuses = {"STR": bonus_amt, "DEX": bonus_amt}
            stats = "Bonuses: +%d STR, +%d DEX." % (bonus_amt, bonus_amt)
    obj.db.stats_text = stats
    if tier == 2:
        obj.db.magic = True
        obj.db.slot_upgraded = True
        obj.db.desc = "A faint shimmer runs over it. Magic, apparently, does not include laundry. " + random.choice(FIFTH_HAND)
    elif tier == 1:
        obj.db.desc = "Sturdy once, finely made once. " + random.choice(FIFTH_HAND)
    else:
        obj.db.desc = "Simple gear for a new adventurer. " + random.choice(FIFTH_HAND)
    return obj


def _upgrade(char):
    owned = owned_items(char)
    for entry in STARTER_SET:
        for obj in owned[entry]:
            if obj.db.slot_upgraded or obj.db.magic:
                continue
            db = obj.db
            db.slot_upgraded = True
            db.magic = True
            if entry == "weapon":
                db.damage_bonus = max(1, int(db.damage_bonus or 0)) + 2
                benefit = "+2 damage."
            elif entry == "ring":
                bonuses = dict(db.jewel_bonuses or {})
                bonuses["CON"] = int(bonuses.get("CON", 0) or 0) + 1
                db.jewelry = True
                db.jewelry_kind = "ring"
                db.jewel_bonuses = bonuses
                benefit = "+1 CON."
            else:
                bonuses = dict(db.jewel_bonuses or {})
                bonuses["STR"] = int(bonuses.get("STR", 0) or 0) + 1
                db.jewel_bonuses = bonuses
                db.attack_pct_bonus = int(db.attack_pct_bonus or 0) + 2
                benefit = "+1 STR, +2% attack."
            db.desc = (str(db.desc or "") + "\nA faint magical shimmer covers it. Lucky Lever enchantment: " + benefit).strip()
            return obj, benefit
    return None, ""


def _say(char, *lines):
    from world.formatting import wrap_plain

    out = []
    for line in lines:
        if line:
            out.extend(wrap_plain(line, 38))
    if out:
        char.msg("\n".join(out))


def _verdict(char, pool, rng):
    choices = [line for line in pool if line != char.db.slot_last_verdict]
    line = rng.choice(choices or list(pool))
    char.db.slot_last_verdict = line
    return line


def _complete_notice(char):
    if char.db.slot_starter_announced:
        return
    char.db.slot_starter_complete = True
    char.db.slot_starter_announced = True
    _say(char, "Your starter set is complete.", "Now go and disappoint some monsters.")


def _finish(char, state):
    from world import shop_economy

    rng = random
    wheels = list(state["wheels"])
    result = evaluate(wheels)
    lines = []
    owned = owned_items(char)
    complete = is_complete(char, owned)
    missing = [] if complete else [e for e in STARTER_SET if not owned[e]]
    tier = int(state.get("tier", 0))
    entry = state.get("entry")
    win = result != "junk"

    if result == "junk":
        _say(char, _verdict(char, JUNK_LINES, rng))
        if wheels == ["SKULL"] * 3:
            _say(char, "Three skulls: no prize.")
        else:
            _say(char, "No winning match: no prize.")
    elif result in ("gold", "coins"):
        if result == "gold":
            gold = 10
            label = "Two coins"
        else:
            gold = 200
            label = "Three coins"
        shop_economy.add_purse(char, gold)
        _say(char, _verdict(char, WIN_LINES, rng))
        _say(char, ("%s: you get back %d gold." if gold <= 10 else "%s: you win %d gold!") % (label, gold))
    else:
        symbol = wheels[0]
        plural = "Three " + PLURALS[symbol]
        if symbol == "SWORD" and _adapted(char):
            plural = "Three " + display_symbol(char, symbol, plural=True).lower()
        _say(char, _verdict(char, WIN_LINES, rng))
        if not complete:
            if entry not in compatible(symbol, missing):
                entry = choose_entry(symbol, missing, rng)
                # The inventory changed while the wheels turned. Use another missing
                # piece only if the displayed symbol cannot supply one.
                if entry is None:
                    entry = missing[0]
                    changed = True
                else:
                    changed = False
            else:
                changed = False
            obj = None
            if changed:
                shop_economy.add_purse(char, COST)
                _say(char, plural + ": you already have one.")
                _say(char, "Your 10 gold is returned.")
                result = "refund"
            else:
                obj = _give(char, entry, 2 if symbol == "GEM" else tier)
            if obj is not None:
                label = obj.key
                if symbol == "GEM":
                    label = "|c%s|n" % label
                kind = {0: "", 1: "fine ", 2: "magic "}[2 if symbol == "GEM" else tier]
                slot_name = {"weapon": "weapon", "shield": "shield", "helm": "helm",
                             "body": "body armor", "boots": "boots", "gloves": "gloves",
                             "ring": "ring"}[entry]
                _say(char, "%s: %s%s." % (plural, kind, slot_name))
                _say(char, "You win: " + label + ".")
                result = "jackpot" if symbol == "GEM" else ("better" if tier == 1 else "gear")
                now_owned = owned_items(char)
                count = sum(1 for e in STARTER_SET if now_owned[e])
                _say(char, "Starter set: %d of %d." % (count, len(STARTER_SET)))
                if count == len(STARTER_SET):
                    _complete_notice(char)
        else:
            _complete_notice(char)
            upgraded = None
            if symbol == "GEM":
                upgraded, benefit = _upgrade(char)
            if upgraded is not None:
                _say(char, "Three gems: magic enchantment.")
                _say(char, "|c%s|n" % upgraded.key)
                _say(char, benefit)
                result = "jackpot"
            else:
                shop_economy.add_purse(char, 25)
                _say(char, "%s: 25 gold for your full set." % plural)
                result = "gear_gold"

    try:
        from world import onboarding_quests

        onboarding_quests.mark_step(char, "slot")
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
    _say(char, "Gold left: %d." % shop_economy.purse(char))
    return result


def advance(char_id, token, stage):
    """Show the next stage of a paid spin."""
    from evennia.objects.models import ObjectDB

    char = ObjectDB.objects.filter(id=char_id).first()
    if char is None:
        return
    state = char.db.slot_spin
    if not state or state.get("token") != token or int(state.get("stage", -1)) != stage - 1:
        return
    state = dict(state)
    state["wheels"] = list(state["wheels"])
    state["stage"] = stage
    w = state["wheels"]
    if stage == 0:
        char.db.slot_spin = state
        _say(char, state["clink"])
    elif stage == 1:
        char.db.slot_spin = state
        _say(char, "The first wheel stops: [%s]" % display_symbol(char, w[0]))
    elif stage == 2:
        char.db.slot_spin = state
        _say(char, "The second wheel stops: [%s]" % display_symbol(char, w[1]))
    elif stage == 3:
        # Clear the lock before paying, so this spin can only settle once.
        char.attributes.remove("slot_spin")
        _say(char, state["wobble"] % display_symbol(char, w[2]))
        _say(char, " ".join("[%s]" % display_symbol(char, s) for s in w))
        return _finish(char, state)


def pull(char, rng=None):
    from world import shop_economy

    rng = rng or random
    pending = char.db.slot_spin
    if pending:
        if time.time() - float(pending.get("started", 0)) < 30:
            if not pending.get("warned"):
                state = dict(pending)
                state["wheels"] = list(pending["wheels"])
                state["warned"] = True
                char.db.slot_spin = state
                char.msg("The wheels are still turning.")
            return None
        # Recover a paid spin if an old server process lost its timer.
        char.attributes.remove("slot_spin")
        _finish(char, dict(pending))

    if machine_here(char) is None:
        _say(char, "There is no slot machine here.", "It is south of Gnosis's Shrine.")
        return None
    money = shop_economy.purse(char)
    if money < COST:
        _say(char, "A pull costs 10 gold; you have %d." % money)
        return None

    wheels, entry, tier = spin_wheels(char, rng)
    shop_economy.add_purse(char, -COST)
    char.db.slot_pulls = int(char.db.slot_pulls or 0) + 1
    if char.db.slot_pulls >= 100:
        try:
            from world.achievements import award
            award(char, "penny_slot_grandma")
        except Exception:
            pass
    token = "%s-%s" % (time.time_ns(), char.pk)
    char.db.slot_spin = {
        "token": token,
        "started": time.time(),
        "stage": -1,
        "wheels": list(wheels),
        "entry": entry,
        "tier": tier,
        "complete": is_complete(char),
        "clink": rng.choice(CLINK_LINES),
        "wobble": rng.choice(WOBBLE_LINES),
        "warned": False,
    }
    _say(char, "You drop 10 gold in", "and pull the lever.")
    for stage, seconds in enumerate((1.5, 3.0, 4.0, SPIN_TIME)):
        delay(seconds, advance, char.pk, token, stage, persistent=True)
    return "spinning"
