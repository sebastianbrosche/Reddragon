"""
Sisong, Gnosis's sister: buyer of beast and vermin body parts (29 Dec 2026).

Sisong stands in the Newbie Guild Entrance (southeast of the Adventurers'
Guild Entrance, west of Gnosis's Shrine). She buys beast parts such as rat
tails, cat whiskers, wolf pelts and spider fangs for the same 40 to 60 gold
a normal character gets at any shop.

  sell <part>      sell one part to Sisong
  sell all         sell every unkept part (other goods stay in your pack)
  list             see which parts you carry and what she pays for each
  value <part>     ask what she would pay for a part

Parts still sell at the General Store and the other shops too.
"""

import random

from evennia.utils.create import create_object
from evennia.utils.search import search_object_by_tag

SISONG_TAG = "sisong_part_buyer"
SISONG_KEY = "Sisong"
ROOM_KEY = "Newbie Guild Entrance"
STOP_ID = "sisong_newbie_guild"

SISONG_DESC = (
    "Sisong is Gnosis's elder sister, though she will tell you she is the "
    "younger one and dares you to check. She sits behind a scarred trestle "
    "table piled with rat tails, pelts, fangs and whiskers, sorted into jars "
    "labelled in a handwriting nobody else can read. A brass scale and a "
    "cash box sit at her elbow. She buys beast parts from anyone, pays fair "
    "gold, and has opinions about her brother, all of them free. She adores dogs far "
    "more than she adores most people, and keeps leather collars under the "
    "table for anyone who arrives with a loyal one."
)

# 20+ deadpan buy remarks in HOLM voice. {part} is the part name, {gold} the gold paid.
BUY_REMARKS = (
    'Sisong weighs {part} on her brass scale. "Gnosis would have paid you in advice. I pay {gold}."',
    'Sisong sniffs {part}. "Fresh enough. {gold}, and do not tell my brother I smiled."',
    'Sisong drops {gold} into your hand. "{part}. Gnosis calls this trash. Gnosis also lost to a goose."',
    'Sisong nods slowly. "Good {part}. My brother sends rookies to fight rats. I just buy the tails."',
    'Sisong says: "{gold} for {part}. Honest price. Do not spend it all on Gnosis\'s tour."',
    'Sisong holds {part} up to the light. "Acceptable. {gold}. Next."',
    'Sisong says: "Another {part}. The jar is getting full and Gnosis is still giving directions."',
    'Sisong counts {gold} without looking. "I have counted tails since before Gnosis learned to count portals."',
    'Sisong says: "{part}, {gold}. Pleasure doing business with someone who actually kills things."',
    'Sisong tucks {part} into a jar. "Gnosis thinks newbies should feel brave. I think they should feel rich."',
    'Sisong says: "Sold. {gold}. If Gnosis asks, I paid you in wisdom."',
    'Sisong squints at {part}. "Hm. Worth {gold}. Worth more than my brother\'s pep talks, anyway."',
    'Sisong says: "{gold}. Take it before Gnosis wanders in and explains the economy to us."',
    'Sisong sighs contentedly. "{part}. Lovely. Some families trade in secrets. We trade in tails."',
    'Sisong says: "Fair deal, {gold}. Tell Gnosis his sister says hello, and that he still owes me a broom."',
    'Sisong flips {part} into a basket. "{gold}. You are learning. Slowly, but learning."',
    'Sisong says: "I pay {gold} for {part}. Gnosis pays in tips on a channel. Guess who is more useful."',
    'Sisong polishes a coin and hands over {gold}. "Good hunting. Try not to become a risen ghoul yourself."',
    'Sisong says: "{part}. Yes. {gold}. No haggling, no speeches, no portals. Refreshing, is it not?"',
    'Sisong says: "Sold for {gold}. Come back with more. The rats are not going to tail themselves."',
    'Sisong says: "{gold} for {part}. My brother would call that generous. My brother calls rain wet."',
    'Sisong writes something in her ledger. "{part}, {gold}. You are now officially a supplier. Congratulations, I suppose."',
    'Sisong says: "Thank you. {gold}. And yes, Gnosis and I are related. We do not talk about it at festivals."',
    'Sisong says: "{gold}. Spend it wisely, or unwisely. Just do not ask Gnosis which."',
)


def buy_remark(part_name, gold, rng=None):
    rng = rng or random
    return rng.choice(BUY_REMARKS).format(part=part_name, gold="%d gold" % int(gold))


def is_sisong(obj):
    if obj is None:
        return False
    try:
        if obj.tags.has(SISONG_TAG, category="systems_id"):
            return True
    except Exception:
        pass
    return bool(getattr(obj.db, "is_sisong", False))


def sisong_here(caller):
    room = getattr(caller, "location", None)
    if room is None:
        return None
    for obj in room.contents:
        if is_sisong(obj):
            return obj
    return None


def is_beast_part(item):
    return bool(item is not None and getattr(item.db, "beast_part", False))


def find_room():
    from evennia.objects.models import ObjectDB

    return ObjectDB.objects.filter(db_key__iexact=ROOM_KEY).first()


def ensure_sisong():
    """Place Sisong in the Newbie Guild Entrance (idempotent)."""
    room = find_room()
    if room is None:
        return None
    found = search_object_by_tag(key=SISONG_TAG, category="systems_id")
    npc = found[0] if found else None
    if npc is None:
        npc = create_object("typeclasses.cityfolk.CityNPC", key=SISONG_KEY, location=room)
        npc.tags.add(SISONG_TAG, category="systems_id")
    npc.key = SISONG_KEY
    if npc.location != room:
        npc.location = room
    npc.db.desc = SISONG_DESC
    for alias in ("sisong", "seesong", "sister", "gnosis's sister", "gnosis sister", "part buyer", "buyer"):
        npc.aliases.add(alias)
    npc.db.is_sisong = True
    npc.db.illium_npc = True
    npc.db.system_role = "merchant"
    npc.db.system_id = SISONG_TAG
    npc.db.buys = True
    npc.db.sells = []
    npc.db.is_peaceful = True
    npc.locks.add("get:false()")
    npc.locks.add("puppet:false()")
    return npc


def carried_parts(char):
    return [o for o in char.contents if is_beast_part(o)]


def list_text(char):
    """Mobile list of the parts the player carries and what Sisong pays."""
    from world import shop_economy as SE

    lines = ["Sisong buys beast parts:"]
    parts = carried_parts(char)
    if not parts:
        lines.append(" You carry no beast parts.")
        lines.append(" Kill beasts and vermin, then")
        lines.append(" loot their corpses.")
    else:
        rows = []
        for item in parts:
            rows.append({
                "name": item.key, "label": item.key, "base": SE.base_value(item),
                "price": SE.sell_price(char, SE.base_value(item)), "qty": 1, "magic": False,
            })
        # group identical parts
        grouped = []
        for row in rows:
            for g in grouped:
                if g["label"] == row["label"] and g["price"] == row["price"]:
                    g["qty"] += 1
                    break
            else:
                grouped.append(row)
        lines.append(" # %-*s %6s %3s" % (SE.NAME_WIDTH, "Your part", "Gold", "Qty"))
        for i, row in enumerate(grouped, 1):
            label = SE._fit_name(str(row["label"]), SE.NAME_WIDTH)
            lines.append("%2d %-*s %6d %3s" % (i, SE.NAME_WIDTH, label, int(row["price"]), "x%d" % row["qty"]))
    lines.append("Sell: sell <part> or sell all")
    lines.append("Price: value <part>")
    lines.append("You carry %s." % SE.gold_text(SE.purse(char)))
    return "\n".join(lines)


def value_text(char, text):
    from world import shop_economy as SE

    text = (text or "").strip()
    if not text:
        return "Value what? Type value <part>, for example value rat tail."
    item = char.search(text, location=char, quiet=True)
    if not item:
        return "You are not carrying '%s'." % text
    item = item[0]
    if not is_beast_part(item):
        return 'Sisong glances at %s. "I only buy beast parts. Try the General Store for that."' % item.key
    price = SE.sell_price(char, SE.base_value(item))
    return 'Sisong says: "%s? I would pay %s. Sell it with sell %s."' % (
        item.key[0].upper() + item.key[1:], SE.gold_text(price), item.key.split()[-1])


# ------------------------------------------------------ greeting and healing
# Sisong speaks first when a player walks into her room, and patches up
# anyone who arrives badly hurt (below 50% HP). One greeting per visit,
# and at most one per GREET_COOLDOWN seconds per player.

GREET_COOLDOWN = 300
HEAL_BELOW_PCT = 50

GREET_LINES = (
    'Sisong looks up from her scale. "Back again? I can heal you if you need it."',
    'Sisong says: "Welcome. Parts on the table, please. I can heal you if you need it."',
    'Sisong says: "Ah, a customer. Or a patient. I can heal you if you need it."',
    'Sisong says: "You look like you fought a goose and lost. I can heal you if you need it."',
    'Sisong says: "Tails, pelts, fangs, I buy them all. I can heal you if you need it."',
    'Sisong says: "Mind the jars. I can heal you if you need it."',
    'Sisong says: "Gnosis sent you? Of course he did. I can heal you if you need it."',
    'Sisong says: "Sit if you must. I can heal you if you need it."',
    'Sisong waves you over. "I can heal you if you need it."',
    'Sisong says: "Fresh parts get better prices. I can heal you if you need it."',
    'Sisong says: "You smell of slime. I can heal you if you need it."',
    'Sisong says: "Good day, rookie. I can heal you if you need it."',
    'Sisong says: "Sell all works fine. I can heal you if you need it."',
    'Sisong says: "Do not bleed on the ledger. I can heal you if you need it."',
    'Sisong says: "Another brave soul. I can heal you if you need it."',
    'Sisong says: "I buy beast parts for good gold. I can heal you if you need it."',
    'Sisong says: "You came back in one piece. Mostly. I can heal you if you need it."',
    'Sisong says: "Hello there. I can heal you if you need it."',
    'Sisong says: "Put the tails here. I can heal you if you need it."',
    'Sisong says: "My brother talks too much. I can heal you if you need it."',
    'Sisong says: "Welcome to the Newbie Guild. I can heal you if you need it."',
    'Sisong says: "Let me look at you. I can heal you if you need it."',
)

HEAL_LINES = (
    'Sisong tuts, dabs a sharp-smelling salve on your wounds, and you feel whole again.',
    'Sisong says: "Hold still." A warm sting, and your wounds close.',
    'Sisong presses a cool cloth to your cuts. The pain fades.',
    'Sisong says: "You are leaking. Stop that." She heals you.',
    'Sisong mutters about rookies and mends you anyway.',
    'Sisong wraps your arm in clean linen. You feel strong again.',
    'Sisong says: "On the house. Tell nobody, especially Gnosis." You are healed.',
    'Sisong traces a small sign in the air. Your wounds knit shut.',
    'Sisong says: "There. Good as new. Try to stay that way."',
    'Sisong pours a drop of green tonic on your worst cut. You are healed.',
    'Sisong says: "Breathe." Warmth spreads through you, and you are whole.',
    'Sisong patches you up with quick, practised hands.',
    'Sisong says: "I have seen worse. Not often." She heals you.',
    'Sisong clicks her tongue and closes your wounds.',
    'Sisong says: "Free today. Do not make it a habit." You are healed.',
    'Sisong lays a hand on your shoulder. Your strength returns.',
    'Sisong says: "Fixed. Now sell me something."',
    'Sisong binds your wounds neatly. You feel ready again.',
    'Sisong says: "You would not last a day without me." She heals you.',
    'Sisong hums while she works, and your hurts disappear.',
    'Sisong says: "All mended. Go on, then."',
    'Sisong brushes herb dust over your cuts. They close at once.',
)


def greet_on_enter(char, room=None, now=None, rng=None):
    """Sisong greets a player entering her room and heals low HP. Returns text or None."""
    import time

    room = room or getattr(char, "location", None)
    if char is None or room is None or sisong_here(char) is None:
        return None
    if getattr(char.db, "is_monster", False):
        return None
    try:
        if not char.is_typeclass("typeclasses.characters.Character", exact=False):
            return None
    except Exception:
        return None
    rng = rng or random
    now = time.time() if now is None else now
    out = []
    try:
        hp = int(char.db.hp or 0)
        mx = int(char.db.max_hp or 0)
    except Exception:
        hp, mx = 0, 0
    if mx > 0 and 0 < hp * 100 < HEAL_BELOW_PCT * mx:
        char.db.hp = mx
        line = rng.choice(HEAL_LINES)
        char.msg(line)
        char.msg("Sisong heals you to %d/%d HP." % (mx, mx))
        out.append(line)
    last = float(getattr(char.db, "sisong_greet_at", 0) or 0)
    if now - last >= GREET_COOLDOWN:
        char.db.sisong_greet_at = now
        line = rng.choice(GREET_LINES)
        char.msg(line)
        out.append(line)
    return "\n".join(out) if out else None


def talk_reply(char, topic=""):
    from world import dog_collar

    if "collar" in str(topic or "").lower() or "dog" in str(topic or "").lower().split():
        dog_collar.request_collar(char)
        return None
    text = ('Sisong says: "I buy beast parts. Type list to see what\n'
            'yours are worth, then sell all.\n'
            'I can heal you if you need it."')
    dogs = dog_collar.loyal_dogs(char)
    if dogs and not char.db.sisong_collar_given:
        text += '\nSisong adds: "Your dog is adorable.\nNeed a collar? Type collar."'
    elif dogs and not any(d.db.companion_name for d in dogs) and dog_collar.carried_collar(char):
        text += '\nSisong frowns. "And that collar I gave you?\nName the dog: write <name> on collar."'
    return text


HEAL_FULL_LINES = (
    'Sisong squints at you. "You look fine. Annoyingly fine."',
    'Sisong says: "Nothing to heal. Go get hurt first."',
    'Sisong pokes your arm. "Healthy. Next."',
    'Sisong says: "You are whole. I do not do cosmetic work."',
    'Sisong sighs. "Not a scratch. Why are you wasting my salve?"',
)


def wants_heal(text):
    return "heal" in (text or "").lower()


def request_heal(char, rng=None):
    """Heal on request when Sisong is here. Returns True if Sisong answered."""
    rng = rng or random
    if char is None or sisong_here(char) is None:
        return False
    try:
        hp = int(char.db.hp or 0)
        mx = int(char.db.max_hp or 0)
    except Exception:
        hp, mx = 0, 0
    if mx <= 0 or hp >= mx:
        char.msg(rng.choice(HEAL_FULL_LINES))
        return True
    char.db.hp = mx
    char.msg(rng.choice(HEAL_LINES))
    char.msg("Sisong heals you to %d/%d HP." % (mx, mx))
    return True
