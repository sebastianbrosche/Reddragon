"""Reusable annual gifts for HOLM: Christmas at Santa's tree and posted birthday presents."""

import copy
import datetime
import functools
import math
import random
import re
import threading

from django.conf import settings
from django.db import transaction
from evennia.contrib.game_systems.cooldowns import CooldownHandler
from evennia.contrib.rpg.buffs import BaseBuff, BuffHandler
from evennia.scripts.scripts import DefaultScript

TAG = "holm_gifts"
SCRIPT_KEY = "holm_annual_gifts"
LIFE_KEY = "holm_ticket_of_life"
_LOCK = threading.RLock()

# New occasions can reuse the same prizes, annual ledger and delivery methods.
GIFTS = {
    "christmas": {
        "title": "Christmas",
        "window": ("12-25", "12-25"),
        "scope": "account",
        "delivery": "npc",
        "npc": "santa",
        "life": 1,
        "reincarnation": 1,
        "equipment": 5,
        "skill_cap_raise": 5,
        "enabled": True,
    },
    "birthday": {
        "title": "birthday",
        "window": None,
        "scope": "character",
        "delivery": "mail",
        "npc": "postmaster",
        "life": 1,
        "reincarnation": 1,
        "equipment": 3,
        "skill_cap_raise": 5,
        "enabled": True,
    },
}


def clean(text):
    return str(text or "").replace("\u2014", ",").replace("\u2013", ",")


def render(text):
    """One sentence per line. The phone client wraps long sentences itself."""
    out = []
    for para in clean(text).splitlines():
        para = para.strip()
        if para:
            out.extend(s for s in re.split(r'(?<=[.!?]) +(?=[A-Z|"])', para) if s)
    return "\n".join(out)


def tell(char, text):
    if char is not None:
        char.msg(render(text))


def warn(char, text):
    if char is not None:
        char.msg("|r%s|n" % render(text))


def today():
    """Server local date."""
    return datetime.datetime.now().date()


class GiftScript(DefaultScript):
    def at_script_creation(self):
        self.key = SCRIPT_KEY
        self.desc = "HOLM annual gifts and birthday mail."
        self.interval = 300
        self.persistent = True
        self.start_delay = True

    def at_repeat(self):
        from evennia.objects.models import ObjectDB
        from evennia.utils import logger

        for char in ObjectDB.objects.filter(
            db_typeclass_path="typeclasses.characters.Character", db_account__isnull=False
        ):
            try:
                created = check_birthday(char)
                if created:
                    char.msg(login_notice(char))
            except Exception:
                logger.log_trace()


def state(create=False):
    from evennia.scripts.models import ScriptDB
    from evennia.utils.create import create_script

    found = ScriptDB.objects.filter(db_key=SCRIPT_KEY).first()
    if found is None and create:
        found = create_script("world.gifts.GiftScript", key=SCRIPT_KEY, interval=300,
                              persistent=True, start_delay=True)
    return found


def parse_day(value):
    value = str(value).strip()
    if not re.fullmatch(r"\d{2}-\d{2}", value):
        raise ValueError("Use month and day as MM-DD.")
    month, day = map(int, value.split("-"))
    datetime.date(2000, month, day)
    return value


def window(event="christmas"):
    scr = state()
    saved = scr.attributes.get("window_" + event) if scr else None
    if saved:
        return tuple(saved)
    default = GIFTS[event]["window"]
    if event == "christmas":
        default = getattr(settings, "HOLM_CHRISTMAS_WINDOW", default)
    return tuple(parse_day(v) for v in default)


def set_window(event, start, end):
    start, end = parse_day(start), parse_day(end)
    state(create=True).attributes.add("window_" + event, [start, end])


def mode(event="christmas"):
    scr = state()
    return (scr.attributes.get("mode_" + event) if scr else None) or "auto"


def is_open(event="christmas", day=None):
    gift = GIFTS[event]
    if not gift.get("enabled", True):
        return False
    m = mode(event)
    if m == "open":
        return True
    if m == "closed":
        return False
    day = day or today()
    start, end = window(event)
    md = day.strftime("%m-%d")
    if start <= end:
        return start <= md <= end
    return md >= start or md <= end


def claim_year(event, day=None):
    day = day or today()
    if GIFTS[event].get("window"):
        start, end = window(event)
        if start > end and day.strftime("%m-%d") <= end:
            return day.year - 1
    return day.year


def life_minutes():
    scr = state()
    value = scr.db.life_minutes if scr else None
    if value is None:
        value = getattr(settings, "HOLM_LIFE_TICKET_MINUTES", 10)
    return max(1, int(value))


def spawned(prototype_key, typeclass, key, location, attrs=None, aliases=None, tags=None):
    from evennia.prototypes import spawner

    proto = {
        "prototype_key": prototype_key,
        "typeclass": typeclass,
        "key": key,
        "aliases": list(aliases or []),
        "attrs": list((attrs or {}).items()),
        "tags": list(tags or []),
    }
    if location is not None:
        proto["location"] = location
    obj = spawner.spawn(proto)[0]
    if location is not None and obj.location != location:
        obj.location = location
    return obj


def find(tag):
    from evennia.utils.search import search_object_by_tag
    found = search_object_by_tag(key=tag, category=TAG)
    return found[0] if found else None


def ensure_world():
    from evennia.utils.search import search_object_by_tag

    def room(tag):
        found = search_object_by_tag(key=tag, category="illium_id")
        return found[0] if found else None

    square, bank = room("i_15_26"), room("landmark_bk")
    specs = [
        ("tree", square, "typeclasses.objects.Object", "A Christmas tree", ["tree", "christmas tree"],
         "A tall fir stands in Tidebell Square, hung with wooden stars and strips of linen. Its lower branches have been tied back so that adventurers can reach the presents beneath them."),
        ("santa", square, "typeclasses.cityfolk.CityNPC", "Santa", ["santa", "saint nicholas"],
         "A broad, white bearded man in a red coat rests beside the Christmas tree. On Christmas Day, ask him for a present with: ask santa for a present."),
        ("postmaster", bank or square, "typeclasses.cityfolk.CityNPC", "The Postmaster", ["postmaster", "post office", "mailbox"],
         "The Postmaster keeps parcels beside the bank clerk's rack of letters. Type collect to pick up your birthday present on each anniversary of your character's arrival in HOLM."),
    ]
    result = {}
    for tag, loc, tc, key, aliases, desc in specs:
        obj = find(tag)
        if loc is None:
            result[tag] = obj
            continue
        if obj is None:
            obj = spawned("holm_gifts_" + tag, tc, key, loc, tags=[(tag, TAG)])
        if obj.location != loc:
            obj.location = loc
        obj.db.desc = render(desc)
        for alias in aliases:
            obj.aliases.add(alias)
        obj.locks.add("get:false()")
        obj.locks.add("puppet:false()")
        if tc == "typeclasses.cityfolk.CityNPC":
            obj.db.illium_npc = True
            obj.db.gear = []
        result[tag] = obj
    return result


def at_npc(char, tag):
    obj = find(tag)
    return bool(obj is not None and char.location is not None and obj.location == char.location)


def speak(char, tag):
    from world.gift_dialogue import POSTMASTER, SANTA

    pool = SANTA if tag == "santa" else POSTMASTER
    name = "Santa" if tag == "santa" else "The Postmaster"
    last = getattr(char.ndb, "holm_last_line_" + tag)
    choices = [line for line in pool if line != last]
    line = random.choice(choices)
    setattr(char.ndb, "holm_last_line_" + tag, line)
    tell(char, '%s says, "%s"' % (name, line))


def account_of(char):
    if char is None:
        return None
    acc = getattr(char, "db_account", None)
    if acc is not None:
        return acc
    saved = char.attributes.get("holm_gift_account")
    if saved is not None and getattr(saved, "pk", None):
        return saved
    creator = char.attributes.get("creator_id")
    from evennia.accounts.models import AccountDB
    if creator:
        acc = AccountDB.objects.filter(id=creator).first()
        if acc is not None:
            return acc
    return None


def eligible(char):
    if char is None or getattr(char, "db_typeclass_path", "") != "typeclasses.characters.Character":
        return False
    if char.db.is_monster:
        return False
    acc = account_of(char)
    if acc is None:
        return False
    if acc.is_typeclass("typeclasses.accounts.Guest", exact=False):
        return False
    if char.db.holm_gift_account != acc:
        char.db.holm_gift_account = acc
    return True


def ledger_owner(char, event):
    return account_of(char) if GIFTS[event]["scope"] == "account" else char


def claimed(char, event, year):
    owner = ledger_owner(char, event)
    if owner is None:
        return False
    ledger = owner.db.holm_gift_claims or {}
    return ("%s:%d" % (event, int(year))) in ledger


def record(char, event, year):
    owner = ledger_owner(char, event)
    ledger = dict(owner.db.holm_gift_claims or {})
    key = "%s:%d" % (event, int(year))
    ledger[key] = int(char.pk)
    owner.db.holm_gift_claims = ledger
    tomorrow = datetime.datetime(max(int(year) + 1, today().year), 12, 31)
    seconds = max(60, int((tomorrow - datetime.datetime.now()).total_seconds()))
    CooldownHandler(owner).add("holm_gift_" + key, seconds)


def reset_claim(char, event, year):
    owner = ledger_owner(char, event)
    if owner is None:
        return
    ledger = dict(owner.db.holm_gift_claims or {})
    key = "%s:%d" % (event, int(year))
    ledger.pop(key, None)
    owner.db.holm_gift_claims = ledger
    cooldowns = CooldownHandler(owner)
    if "holm_gift_" + key in cooldowns.all():
        cooldowns.reset("holm_gift_" + key)


@functools.lru_cache(maxsize=1)
def _dharan_catalog():
    from typeclasses.items import SLOT_CHOICES, SLOT_ORDER, normalize_slot_name
    from world.content.daran_equipment import DARAN_EQUIPMENT
    from world.dharan_equipment import get_all_dharan_items
    from world.monster_expansion import _item_level_target

    allowed = set(SLOT_ORDER) | set(SLOT_CHOICES) | {"shield"}
    result = []
    for key, item in get_all_dharan_items().items():
        if item["item_class"] != "ordinary":
            continue
        slot = normalize_slot_name(item["slot"].replace("_", " "))
        if slot not in allowed or item["slot"] in ("potion", "trinket", "multislot"):
            continue
        raw = DARAN_EQUIPMENT[key]
        if any(w in item["name"].lower() for w in ("artifact", "tiamat", "ticket")):
            continue
        stats = copy.deepcopy(dict(raw.get("stats") or {}))
        weapon = slot == "weapon"
        attrs = {
            "desc": clean(item["desc"]),
            "category": "weapon" if weapon else "armor",
            "slot": slot,
            "stats": stats,
            "weight": float(item["weight_kg"]),
            "value": max(1, int(item["value_silver"]) // 10),
            "catalog_key": key,
            "magic": True,
        }
        if weapon:
            attrs["weapon_type"] = {"piercing": "pierce", "blunt": "blunt"}.get(item["daran_section"], "slash")
            attrs["damage_bonus"] = max(1, min(50, int(stats.get("max_dmg", 0) or 0) // 4))
        shown = []
        for k, v in stats.items():
            if k in ("str", "dex", "con", "int", "wis", "cha", "hpr", "spr", "armor") and isinstance(v, (int, float)) and v:
                shown.append("%s %+d" % (k.upper(), int(v)))
        if shown:
            attrs["stats_text"] = "Stats: " + ", ".join(shown) + "."
        result.append({
            "id": "dharan_" + key,
            "level": _item_level_target({"daran_tier": item["level_tier"]}),
            "key": clean(item["name"]),
            "aliases": [item["name"].split()[-1].lower()],
            "attrs": attrs,
        })
    return tuple(result)


TIERS = (1, 10, 30, 60, 100, 200, 350, 500)


def tier_start(level):
    return max([t for t in TIERS if t <= max(1, int(level or 1))])


def equipment_pool(level):
    from world import jeweler, shop_economy as SE

    level = max(1, int(level or 1))
    start = tier_start(level)
    pool = []
    catalog = dict(SE.CATALOG)
    for name, spec in jeweler.JEWELRY.items():
        catalog.setdefault(name, spec)
    for name, spec in catalog.items():
        extra = copy.deepcopy(dict(spec.get("extra") or {}))
        if not extra.get("slot") or extra.get("category") not in ("weapon", "armor"):
            continue
        if extra.get("exclusive_shop") or not SE.can_randomly_stock(name):
            continue
        if extra.get("unique") or extra.get("artifact"):
            continue
        required = int(extra.get("shop_level") or extra.get("level_req") or 1)
        if required > level:
            continue
        if required < start and not extra.get("jewelry"):
            continue
        if extra.get("jewelry") and required == 1 and level >= 30:
            continue
        attrs = {
            "desc": clean(spec.get("desc", "")),
            "material": spec.get("material"),
            "weight": spec.get("weight", 0.1),
            "value": spec.get("value", max(1, int(spec.get("price", 1)))),
            "shop_good": name,
        }
        attrs.update(extra)
        if spec.get("price") is not None:
            attrs["shop_base_price"] = int(spec["price"])
        if spec.get("magic"):
            attrs["magic"] = True
        pool.append({"id": "shop_" + re.sub(r"[^a-z0-9]+", "_", name.lower()),
                     "level": required, "key": clean(spec["key"]),
                     "aliases": list(spec.get("aliases") or []), "attrs": attrs})
    if level >= 10:
        for item in _dharan_catalog():
            if start <= item["level"] <= level:
                pool.append(item)
    return pool


def roll_equipment(char, count, rng=None):
    rng = rng or random
    level = max(1, int(char.db.level or 1))
    pool = equipment_pool(level)
    chosen, names, slots = [], set(), set()

    def pick(candidates):
        available = [p for p in candidates if p["key"].lower() not in names
                     and all(p["id"] != c["id"] for c in chosen)]
        if not available:
            return False
        diverse = [p for p in available if p["attrs"].get("slot") not in slots]
        candidates2 = diverse or available
        # Balance the two existing catalogs so the large Dharan catalog does not crowd out shop gear.
        groups = {}
        for p in candidates2:
            groups.setdefault(p["id"].split("_", 1)[0], []).append(p)
        group = rng.choice(sorted(groups))
        item = rng.choice(groups[group])
        chosen.append(item)
        names.add(item["key"].lower())
        slots.add(item["attrs"].get("slot"))
        return True

    if count > 0:
        pick([p for p in pool if p["attrs"].get("category") == "weapon"])
    if count > 1:
        pick([p for p in pool if p["attrs"].get("category") == "armor" and not p["attrs"].get("jewelry")])
    while len(chosen) < count:
        armor = [p for p in pool if p["attrs"].get("category") == "armor"]
        candidates = armor if len(chosen) < count - 1 else pool
        if not pick(candidates) and not pick(pool):
            break
    return chosen


def item_name(item):
    from world.shop_economy import MAGIC_COLOR, is_magic_item
    name = clean(item.key)
    return "%s%s|n" % (MAGIC_COLOR, name) if is_magic_item(item) else name


def delete_quietly(objs):
    from evennia.utils import logger
    for obj in objs:
        try:
            if obj is not None and obj.pk:
                obj.delete()
        except Exception:
            logger.log_trace()


def award(char, event):
    """Create one complete present bundle. Prizes are rolled at the recipient's current level."""
    gift = GIFTS[event]
    gear = roll_equipment(char, int(gift["equipment"]))
    if len(gear) < int(gift["equipment"]):
        raise RuntimeError("Not enough level appropriate equipment for a gift.")
    made = []
    try:
        for _ in range(int(gift.get("life", 0))):
            made.append(spawned(
                "holm_ticket_of_life", "typeclasses.gifts.BoundGiftTicket", "Ticket of Life", char,
                aliases=["ticket of life", "life ticket"],
                attrs={"gift_ticket": "life", "gift_owner": char, "category": "ticket",
                       "magic": True, "value": 0, "weight": 0, "bound": True,
                       "desc": "When used, this ticket keeps you alive for %d minutes. Whenever your health falls to zero, it returns to full. Use it with: use ticket of life. This ticket cannot be traded or sold." % life_minutes()},
                tags=[("ticket", TAG)]))
        for _ in range(int(gift.get("reincarnation", 0))):
            made.append(spawned(
                "holm_free_reincarnation_ticket", "typeclasses.gifts.BoundGiftTicket", "Free Reincarnation Ticket", char,
                aliases=["reincarnation ticket", "free reincarnation ticket", "reinc ticket"],
                attrs={"gift_ticket": "reincarnation", "gift_owner": char, "category": "ticket",
                       "magic": True, "value": 0, "weight": 0, "bound": True,
                       "desc": "This ticket gives one free reincarnation at any level. You keep your level, experience, gold and belongings, and choose a new race and guilds. Use it with: use reincarnation ticket. This ticket cannot be traded or sold."},
                tags=[("ticket", TAG)]))
        for p in gear:
            attrs = copy.deepcopy(p["attrs"])
            attrs["holm_gift"] = event
            made.append(spawned("holm_gift_" + p["id"], "typeclasses.items.GameItem",
                                p["key"], char, attrs=attrs, aliases=p["aliases"],
                                tags=[("equipment", TAG)]))
    except Exception:
        delete_quietly(made)
        raise
    return made


def show_awards(char, event, made):
    tell(char, "You receive your %s present:" % GIFTS[event]["title"])
    char.msg("\n".join(item_name(item) for item in made))
    tell(char, "Type tickets to see your tickets and any remaining time.")


def claim(char, event="christmas", check_location=True, check_time=True):
    gift = GIFTS[event]
    with _LOCK:
        if not eligible(char):
            warn(char, "Only saved adventurer characters can receive presents.")
            return []
        if check_location and not at_npc(char, gift["npc"]):
            tell(char, location_hint(event))
            return []
        if check_time and not is_open(event):
            speak(char, gift["npc"])
            start, end = window(event)
            when = day_name(start) if start == end else "%s through %s" % (day_name(start), day_name(end))
            tell(char, "Santa is giving presents on %s." % when)
            return []
        year = claim_year(event)
        if claimed(char, event, year):
            speak(char, gift["npc"])
            tell(char, "Your account has already received its %s present for %d." % (gift["title"], year)
                 if gift["scope"] == "account" else
                 "You have already received your %s present for %d." % (gift["title"], year))
            return []
        with transaction.atomic():
            made = award(char, event)
            record(char, event, year)
        speak(char, gift["npc"])
        show_awards(char, event, made)
        return made


def day_name(md):
    month, day = map(int, md.split("-"))
    return "%d %s" % (day, datetime.date(2000, month, day).strftime("%B"))


def location_hint(event):
    if event == "christmas":
        return "Santa and his Christmas tree are in Tidebell Square, in Valenholm."
    post = find("postmaster")
    place = post.location.key if post is not None and post.location is not None else "Valenholm City Bank"
    return "The Postmaster is in %s, in Valenholm." % place


def created_date(char):
    dt = char.db_date_created
    if dt.tzinfo is not None:
        dt = dt.astimezone()
    return dt.date()


def anniversary(created, year):
    try:
        return created.replace(year=year)
    except ValueError:
        return datetime.date(year, 2, 28)


def pending(char):
    return [dict(p) for p in (char.db.holm_gift_mail or [])]


def queue_mail(char, event, year):
    """Record a nonexpiring parcel and send its notice through Evennia mail."""
    from evennia.utils.create import create_message

    with _LOCK:
        if claimed(char, event, year):
            return False
        post = find("postmaster")
        body = render("A %s present for %d is waiting for you. %s Type collect at the Postmaster. This present never expires."
                      % (GIFTS[event]["title"], year, location_hint(event)))
        msg = create_message(
            post if post is not None else "The Postmaster",
            body,
            receivers=char,
            header="%s present %d" % (GIFTS[event]["title"].capitalize(), year),
            tags=["new"],
        )
        # Use the native mail category so the existing mail command lists this letter.
        msg.tags.add("new", category="mail")
        msg.tags.remove("new")
        parcel = {"event": event, "year": int(year), "mail": int(msg.pk), "sent": today().isoformat()}
        parcels = pending(char)
        parcels.append(parcel)
        char.db.holm_gift_mail = parcels
        record(char, event, year)
        return True


def check_birthday(char, day=None):
    """Queue every due anniversary present, starting with the first anniversary."""
    if not GIFTS["birthday"].get("enabled", True) or not eligible(char):
        return 0
    day = day or today()
    created = created_date(char)
    count = 0
    for year in range(created.year + 1, day.year + 1):
        if anniversary(created, year) <= day and not claimed(char, "birthday", year):
            if queue_mail(char, "birthday", year):
                count += 1
    return count


def login_notice(char):
    count = len(pending(char))
    if not count:
        return ""
    post = find("postmaster")
    place = post.location.key if post is not None and post.location is not None else "Valenholm City Bank"
    if count == 1:
        return "A birthday present is waiting for you at the Postmaster in %s." % place
    return "%d presents are waiting for you at the Postmaster in %s." % (count, place)


def on_login(char, notify=True):
    install_hooks()
    if not eligible(char):
        return
    check_birthday(char)
    if notify:
        notice = login_notice(char)
        if notice:
            # Requested as a single short login notice.
            char.msg(notice)
        remaining = life_remaining(char)
        if remaining:
            tell(char, "Ticket of Life: %s remaining." % time_text(remaining))


def collect(char):
    if not eligible(char):
        warn(char, "Only saved adventurer characters can receive presents.")
        return []
    check_birthday(char)
    if not at_npc(char, "postmaster"):
        tell(char, location_hint("birthday"))
        return []
    from evennia.comms.models import Msg

    collected = []
    with _LOCK:
        parcels = pending(char)
        speak(char, "postmaster")
        if not parcels:
            tell(char, "There are no presents waiting for you.")
            return []
        while parcels:
            parcel = parcels[0]
            with transaction.atomic():
                made = award(char, parcel["event"])
                parcels = parcels[1:]
                char.db.holm_gift_mail = parcels
            collected.extend(made)
            msg = Msg.objects.filter(id=parcel.get("mail")).first()
            if msg is not None:
                msg.tags.remove("new", category="mail")
                msg.tags.add("read", category="mail")
            show_awards(char, parcel["event"], made)
    return collected


class TicketOfLifeBuff(BaseBuff):
    key = LIFE_KEY
    name = "Ticket of Life"
    flavor = "Death is waiting politely for this ticket to expire."
    duration = 600
    playtime = False
    refresh = False
    unique = True
    maxstacks = 1

    def at_expire(self, **kwargs):
        owner = self.owner
        if owner is not None:
            warn(owner, "Your Ticket of Life has expired. You can die again.")


def life_buff(char):
    return BuffHandler(char).get(LIFE_KEY)


def life_remaining(char):
    buffs = char.attributes.get("buffs") or {}
    data = buffs.get(LIFE_KEY)
    if not data:
        return 0
    import time
    return max(0, float(data.get("start", 0)) + float(data.get("duration", 0)) - time.time())


def time_text(seconds):
    seconds = max(0, int(math.ceil(seconds)))
    mins, secs = divmod(seconds, 60)
    if mins:
        return "%d min %d sec" % (mins, secs)
    return "%d sec" % secs


def tickets_of(char, kind=None):
    return [o for o in char.contents
            if getattr(o, "db_typeclass_path", "") == "typeclasses.gifts.BoundGiftTicket"
            and (kind is None or o.db.gift_ticket == kind)]


def prevent_death(char):
    """Refill health if the Ticket of Life is active. Returns True when death was prevented."""
    try:
        if char is None or getattr(char, "db_typeclass_path", "") != "typeclasses.characters.Character":
            return False
        remaining = life_remaining(char)
    except Exception:
        return False
    if not remaining:
        return False
    return True


def refill_notice(char, full):
    try:
        tell(char, "Your Ticket of Life restores you to full health (%d HP). %s remaining."
             % (full, time_text(life_remaining(char))))
    except Exception:
        pass


def save_from_death(char):
    if not prevent_death(char):
        return False
    if char.db.hp is None or int(char.db.hp) <= 0:
        full = max(1, int(char.db.max_hp or 1))
        char.db.hp = full
        refill_notice(char, full)
    return True


def is_bound(item):
    return getattr(item, "db_typeclass_path", "") == "typeclasses.gifts.BoundGiftTicket"


def install_hooks():
    """Refill protected players at the native attribute write, covering all damage sources."""
    from evennia.typeclasses.attributes import AttributeHandler

    if not getattr(AttributeHandler.add, "_holm_gifts", False):
        original = AttributeHandler.add

        @functools.wraps(original)
        def add(self, key, value, *args, **kwargs):
            if key == "hp" and isinstance(value, (int, float)) and value <= 0 and not (args and args[0]):
                obj = self.obj
                if prevent_death(obj):
                    full = max(1, int(obj.db.max_hp or 1))
                    result = original(self, key, full, *args, **kwargs)
                    refill_notice(obj, full)
                    return result
            return original(self, key, value, *args, **kwargs)

        add._holm_gifts = True
        AttributeHandler.add = add

    try:
        from evennia.contrib.game_systems.barter import barter
    except Exception:
        return
    for cls in vars(barter).values():
        if isinstance(cls, type) and "finish" in cls.__dict__ and "offer" in cls.__dict__:
            if getattr(cls.finish, "_holm_gifts", False):
                continue
            original_finish = cls.finish

            def make(original_finish):
                @functools.wraps(original_finish)
                def finish(self, force=False):
                    offers = list(getattr(self, "part_a_offers", None) or []) + list(getattr(self, "part_b_offers", None) or [])
                    if not force and any(is_bound(o) for o in offers):
                        for party in (getattr(self, "part_a", None), getattr(self, "part_b", None)):
                            if party is not None:
                                warn(party, "Gift tickets cannot be traded.")
                        # Evennia exchanges items before forced cleanup if both sides accepted.
                        self.part_a_accepted = self.part_b_accepted = False
                        original_finish(self, force=True)
                        return False
                    return original_finish(self, force=force)
                finish._holm_gifts = True
                return finish

            cls.finish = make(original_finish)


def use_life(char, ticket):
    with _LOCK:
        remaining = life_remaining(char)
        if remaining:
            warn(char, "Your Ticket of Life is already active, with %s remaining. You keep the unused ticket." % time_text(remaining))
            return False
        if char.db.in_hell:
            warn(char, "Leave Hell before using your Ticket of Life.")
            return False
        install_hooks()
        handler = BuffHandler(char)
        if handler.get(LIFE_KEY):
            handler.remove(LIFE_KEY, loud=False)
        minutes = life_minutes()
        handler.add(TicketOfLifeBuff, duration=minutes * 60)
        ticket.delete()
        if char.db.hp is None or int(char.db.hp) <= 0:
            char.db.hp = max(1, int(char.db.max_hp or 1))
        tell(char, "You use your Ticket of Life. For %d minutes, your health returns to full whenever it reaches zero." % minutes)
        tell(char, "Time remaining: %s." % time_text(life_remaining(char)))
        return True


def use_reincarnation(char, ticket, confirm=False):
    from world import combat, reincarnation_portal

    if combat.in_combat(char):
        warn(char, "Finish your fight before reincarnating.")
        return False
    if char.db.in_hell:
        warn(char, "Leave Hell before reincarnating.")
        return False
    if char.db.character_creation_pending:
        warn(char, "Finish choosing your current race before reincarnating.")
        return False
    from world.room_lock import get_room_lock_state
    if get_room_lock_state(char.location, char).get("locked"):
        warn(char, "Escape this locked room before reincarnating.")
        return False
    if not confirm:
        tell(char, "This ticket resets your race and guilds and returns all experience spent on training, with no tax.")
        tell(char, "You keep your level, experience, gold and belongings.")
        warn(char, "To reincarnate now, type: use reincarnation ticket confirm")
        return False
    with _LOCK:
        if not reincarnation_portal.redeem_ticket(char):
            return False
        ticket.delete()
        return True


LIFE_WORDS = {"ticket of life", "life ticket", "life", "the ticket of life"}
REINC_WORDS = {"reincarnation ticket", "free reincarnation ticket", "reinc ticket", "reincarnation", "the free reincarnation ticket"}


def try_use(char, raw):
    words = " ".join(str(raw or "").lower().split())
    confirm = words.endswith(" confirm")
    if confirm:
        words = words[:-len(" confirm")].strip()
    if words in LIFE_WORDS:
        kind = "life"
    elif words in REINC_WORDS:
        kind = "reincarnation"
    else:
        return False
    found = tickets_of(char, kind)
    if not found:
        if words in ("life", "reincarnation"):
            return False
        tell(char, "You are not carrying that ticket.")
        return True
    ticket = found[0]
    if ticket.db.gift_owner != char:
        warn(char, "This ticket belongs to another character.")
        return True
    if kind == "life":
        use_life(char, ticket)
    else:
        use_reincarnation(char, ticket, confirm=confirm)
    return True


def show_tickets(char):
    lines = []
    remaining = life_remaining(char)
    if remaining:
        lines.append("Ticket of Life is active: %s remaining." % time_text(remaining))
    else:
        lines.append("No Ticket of Life is active.")
    life = len(tickets_of(char, "life"))
    reinc = len(tickets_of(char, "reincarnation"))
    lines.append("Unused Tickets of Life: %d." % life)
    lines.append("Unused reincarnation tickets: %d." % reinc)
    char.msg("\n".join(lines))


def startup():
    install_hooks()
    state(create=True)
    ensure_world()
