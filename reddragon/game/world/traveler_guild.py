"""
Travelers' Guild as a standalone guild (29 Dec 2026).

Sebastian: the guild master must be reachable from the portal southwest of
warp (warp -> Adventurers' Guild Entrance, sw -> Portal Room, traveler ->
Travelers' Guild). Anyone may join at any level, beside their main guild.
Every Travelers' Guild skill and spell works and gains from use.

Skills and spells (offline Islands of Myth archives and HOLM bible):
  light           spell, a mote of light that lasts a while
  find firewood   scavenge dry wood for a campfire (IoM 'scavenge wood')
  campfire        build a campfire; its healing adds to normal regen
  forage          find wild food outdoors
  herb gathering  find one of four healing herbs outdoors
  cook            cook foraged food over a campfire
  trail rations   pack a meal into rations that keep
  track           read tracks of creatures that passed here
  camp lore       passive, campfires burn longer and heal more
  forced march    push on, recovering energy
  weather endurance passive, shrug off harsh weather
  haggle          passive, better shop prices
  autowalk        guild level 10 reward (world.traveler_autowalk)
"""

import random
import time

from evennia.utils.create import create_object

GUILD = "Travelers' Guild"
MASTER_KEY = "Master Corin Vale, Travelers' Guild Master"
HALL_KEY = "Travelers' Guild"  # Persistent key; players see "Traveler Guild".

SKILL_LEVELS = {
    "light": 1,
    "tinning": 1,
    "find firewood": 1,
    "torch making": 2,
    "campfire": 1,
    "forage": 1,
    "herb gathering": 2,
    "cook": 3,
    "skinning": 4,
    "trail rations": 4,
    "fishing": 5,
    "track": 5,
    "camp lore": 6,
    "forced march": 7,
    "weather endurance": 8,
    "herb preservation": 9,
    "haggle": 9,
    "awareness": 10,
}

SKILL_ORDER = list(SKILL_LEVELS)

ALIASES = {
    "scavenge wood": "find firewood",
    "scavenge": "find firewood",
    "gather wood": "find firewood",
    "firewood": "find firewood",
    "find wood": "find firewood",
    "build campfire": "campfire",
    "fire building": "campfire",
    "make camp": "campfire",
    "gather herbs": "herb gathering",
    "herbs": "herb gathering",
    "rations": "trail rations",
    "tracking": "track",
    "hunting": "forage",
    "camping": "camp lore",
    "tin": "tinning",
    "make torch": "torch making",
    "skin": "skinning",
    "fish": "fishing",
    "preserve herbs": "herb preservation",
    "aware": "awareness",
}

LIGHT_COST = 3
FIRE_SECONDS = 480
FIRE_TAG = "traveler_campfire"

HERBS = {
    "silverleaf": ("a silverleaf sprig", "hp", 12),
    "bitterroot": ("a bitterroot", "sp", 10),
    "sunmoss": ("a tuft of sunmoss", "hp", 8),
    "feverfew": ("a feverfew bloom", "sp", 6),
}

FOODS = {
    "berries": ("a handful of wild berries", 5, 2),
    "mushrooms": ("a clutch of mushrooms", 4, 5),
    "roots": ("a bundle of edible roots", 6, 1),
    "fish": ("a fresh fish", 7, 2),
    "game": ("a dressed hare", 9, 2),
}

COOKED = {
    "berries": "berry mash",
    "mushrooms": "pan mushrooms",
    "roots": "ash-roasted roots",
    "fish": "salt-grilled fish",
    "game": "spit-roast game",
}

INDOOR_WORDS = (
    "guild", "shop", "store", "hall", "bank", "entrance", "shrine", "inn",
    "tavern", "smith", "armorer", "armourer", "apothecary", "jeweler",
    "pawnshop", "auction", "museum", "cathedral", "portal room", "level room",
    "plaque", "cellar", "chamber", "crypt", "vault", "tower",
)


def wrap(text, width=38):
    """Wrap each line to the phone width, keeping existing breaks."""
    import textwrap

    # No hard wrapping (Sebastian 29 Dec 20:28): the phone client wraps by
    # itself, and our breaks left single words dangling on their own line.
    return str(text)
    out = []
    for line in str(text).split("\n"):
        if len(line) <= width:
            out.append(line)
        else:
            out.extend(textwrap.wrap(line, width=width, break_long_words=False) or [""])
    return "\n".join(out)


# ------------------------------------------------------------ membership


def is_member(char):
    try:
        from world import guild_menu as GM

        return bool(GM.member_of(char, GUILD))
    except Exception:
        return getattr(char.db, "freestanding_guild", None) == GUILD


def guild_level(char):
    try:
        from world import guild_menu as GM

        return int(GM.guild_level_of(char, GUILD) or 0)
    except Exception:
        return 0


def canon(name):
    text = " ".join((name or "").strip().lower().replace("_", " ").split())
    if text in SKILL_LEVELS:
        return text
    return ALIASES.get(text)


def knows_skill(char, skill):
    skill = canon(skill) or skill
    if not is_member(char):
        return False
    return guild_level(char) >= SKILL_LEVELS.get(skill, 99)


def mastery(char, skill):
    try:
        from world import prestige as P

        return int(P.mastery(char, canon(skill) or skill))
    except Exception:
        return 0


def practice(char, skill):
    try:
        from world import prestige as P

        P.practice(char, canon(skill) or skill)
    except Exception:
        pass


def need_skill(char, skill):
    """Return an error line if the character cannot use the skill, else None."""
    skill = canon(skill) or skill
    if not is_member(char):
        return ("Only members of the Travelers' Guild\n"
                "know %s. Join with: join traveler\n"
                "(warp, sw, traveler)" % skill)
    lvl = SKILL_LEVELS.get(skill, 1)
    if guild_level(char) < lvl:
        return "%s opens at Travelers' guild level %d." % (skill, lvl)
    return None


# ------------------------------------------------------------ rooms


def is_outdoors(room):
    if room is None:
        return False
    if getattr(room.db, "indoors", False):
        return False
    if getattr(room.db, "guild_hall_for", None):
        return False
    try:
        from world import environment

        if environment.is_dark_cave(room):
            return False
    except Exception:
        pass
    enc = str(getattr(room.db, "enclosure", "") or "").lower()
    if enc == "open":
        return True
    if enc in ("confined", "tunnel", "enclosed", "hall", "covered", "cavernous", "low"):
        return False
    key = (room.key or "").lower()
    if any(w in key for w in INDOOR_WORDS):
        return False
    if getattr(room.db, "illium_id", None):
        return True
    if getattr(room.db, "is_underwater", False):
        return False
    return True


def _is_fire(obj):
    if not (getattr(obj.db, "is_campfire", False)):
        return False
    exp = getattr(obj.db, "traveler_fire_until", None)
    if exp and time.time() >= float(exp):
        try:
            obj.delete()
        except Exception:
            pass
        return False
    return True


def fire_here(room):
    if room is None:
        return None
    for obj in list(room.contents):
        if obj.destination is None and _is_fire(obj):
            return obj
    return None


# ------------------------------------------------------------ items


def _make_item(char, key, **attrs):
    item = create_object("typeclasses.items.GameItem", key=key, location=char)
    for k, v in attrs.items():
        item.attributes.add(k, v)
    item.locks.add("get:all()")
    return item


def _carried(char, pred):
    return [o for o in char.contents if o.destination is None and pred(o)]


def firewood_count(char):
    return len(_carried(char, lambda o: getattr(o.db, "traveler_firewood", False)))


def _chance(char, skill, base):
    chance = min(0.95, base + 0.35 * mastery(char, skill) / 100.0)
    from world.guild_weapons import has_traveler_staff

    if has_traveler_staff(char):
        chance = min(1.0, chance + 0.10)
    return round(chance, 4)


# ------------------------------------------------------------ skills


def do_light(char):
    err = need_skill(char, "light")
    if err:
        return err
    sp = int(char.db.sp or 0)
    if sp < LIGHT_COST:
        return "You need %d SP to cast light." % LIGHT_COST
    char.db.sp = sp - LIGHT_COST
    m = mastery(char, "light")
    secs = 600 + int(1200 * m / 100.0)
    char.attributes.add("arcane_light_until", time.time() + secs)
    practice(char, "light")
    if char.location:
        char.location.msg_contents("A warm mote of light gathers above %s." % char.key, exclude=[char])
    return ("You cup your hands and whisper, and a\n"
            "warm mote of light settles above you.\n"
            "It lasts about %d minutes. (%d SP)" % (secs // 60, LIGHT_COST))


def do_find_firewood(char):
    err = need_skill(char, "find firewood")
    if err:
        return err
    if not is_outdoors(char.location):
        return "You need to be outside to find firewood."
    if firewood_count(char) >= 10:
        return "Your arms are full of firewood already."
    practice(char, "find firewood")
    if random.random() > _chance(char, "find firewood", 0.7):
        return "You poke about but find no dry wood here."
    n = 1 + (1 if random.random() < mastery(char, "find firewood") / 150.0 else 0)
    for _ in range(n):
        item = _make_item(char, "a bundle of firewood", traveler_firewood=True)
        item.aliases.add("firewood")
        item.aliases.add("wood")
        item.db.desc = "Dry sticks and split branches, ready for a campfire."
    return "You find some firewood." if n == 1 else "You find some firewood (%d bundles)." % n


def do_campfire(char):
    err = need_skill(char, "campfire")
    if err:
        return err
    room = char.location
    if fire_here(room):
        return "A campfire already crackles here."
    if not is_outdoors(room):
        return "A campfire needs open sky. Go outside."
    wood = _carried(char, lambda o: getattr(o.db, "traveler_firewood", False))
    if not wood:
        return "You need firewood. Try: find firewood"
    wood[0].delete()
    lore = mastery(char, "camp lore") if knows_skill(char, "camp lore") else 0
    m = mastery(char, "campfire")
    secs = int(FIRE_SECONDS * (1 + 0.5 * m / 100.0 + 0.5 * lore / 100.0))
    fire = create_object("typeclasses.objects.Object", key="a crackling campfire", location=room)
    fire.db.is_campfire = True
    fire.db.traveler_fire_until = time.time() + secs
    fire.db.traveler_fire_owner = char.key
    fire.db.traveler_fire_lore = lore
    fire.locks.add("get:false()")
    fire.aliases.add("campfire")
    fire.aliases.add("fire")
    fire.db.desc = ("A neat ring of stones holds a steady fire.\n"
                    "Resting here heals faster than normal.")
    practice(char, "campfire")
    if lore:
        practice(char, "camp lore")
    try:
        from evennia.utils.utils import delay
        delay(secs, _burn_out_campfire, fire.id)
    except Exception:
        pass
    room.msg_contents("%s lays stones, stacks wood and lights a campfire." % char.key, exclude=[char])
    return ("You lay stones, stack the wood and\n"
            "strike a spark. A campfire crackles.\n"
            "It burns for about %d minutes." % max(1, secs // 60))


def _burn_out_campfire(fire_id):
    """Burn out a player-built campfire when its timer expires (re-schedules if stoked)."""
    try:
        from evennia.objects.models import ObjectDB
        from evennia.utils.utils import delay

        fire = ObjectDB.objects.filter(id=fire_id).first()
        if fire is None:
            return
        until = getattr(fire.db, "traveler_fire_until", None)
        if not until:
            return
        rem = float(until) - time.time()
        if rem > 2.0:
            delay(rem, _burn_out_campfire, fire.id)
            return
        room = fire.location
        if room is not None:
            room.msg_contents("The campfire crackles down to cold grey ash and goes out.")
        fire.delete()
    except Exception:
        pass


def do_forage(char):
    err = need_skill(char, "forage")
    if err:
        return err
    if not is_outdoors(char.location):
        return "You need to be outside to forage."
    practice(char, "forage")
    if random.random() > _chance(char, "forage", 0.65):
        return "You forage about but find nothing edible."
    kind = random.choice(list(FOODS))
    name, hp, sp = FOODS[kind]
    item = _make_item(char, name, traveler_food=kind, food_hp=hp, food_sp=sp)
    item.aliases.add(kind)
    item.db.desc = "Raw food from the wild. Better cooked over a campfire."
    return "You forage and find %s." % name


def do_herb_gathering(char):
    err = need_skill(char, "herb gathering")
    if err:
        return err
    if not is_outdoors(char.location):
        return "You need to be outside to gather herbs."
    practice(char, "herb gathering")
    if random.random() > _chance(char, "herb gathering", 0.6):
        return "You search around but fail to find any useful herb."
    kind = random.choice(list(HERBS))
    name, stat, amount = HERBS[kind]
    item = _make_item(char, name, traveler_herb=kind, herb_stat=stat, herb_amount=amount)
    item.aliases.add(kind)
    item.aliases.add("herb")
    item.db.desc = "A healing herb. Eat it to restore %s." % ("hit points" if stat == "hp" else "spell points")
    return "You spend some time examining the floor and finally pick up %s." % name


def _raw_food(char, query):
    q = (query or "").strip().lower()
    foods = _carried(char, lambda o: getattr(o.db, "traveler_food", None) and not getattr(o.db, "traveler_cooked", False))
    if not q:
        return foods[0] if foods else None
    for o in foods:
        if q in (o.key or "").lower() or q == o.db.traveler_food or any(q == a.lower() for a in o.aliases.all()):
            return o
    return None


def do_cook(char, query=""):
    err = need_skill(char, "cook")
    if err:
        return err
    if not fire_here(char.location):
        return "You need a campfire to cook."
    item = _raw_food(char, query)
    if item is None:
        return "You have nothing raw to cook. Try: forage"
    kind = item.db.traveler_food
    m = mastery(char, "cook")
    meal = COOKED.get(kind, "camp meal")
    hp = int(round(int(item.db.food_hp or 4) * (2.0 + m / 100.0)))
    sp = int(round(int(item.db.food_sp or 2) * (2.0 + m / 100.0)))
    item.key = "a plate of %s" % meal
    item.db.traveler_cooked = True
    item.db.food_hp = hp
    item.db.food_sp = sp
    item.db.desc = "A hot meal. Eat it to recover %d HP and %d SP." % (hp, sp)
    item.aliases.add(meal)
    practice(char, "cook")
    return "You cook %s over the campfire." % item.key


def do_trail_rations(char):
    err = need_skill(char, "trail rations")
    if err:
        return err
    meals = _carried(char, lambda o: getattr(o.db, "traveler_cooked", False) and not getattr(o.db, "traveler_rations", False))
    if not meals:
        return "Cook a meal first, then pack it."
    meal = meals[0]
    m = mastery(char, "trail rations")
    portions = 2 + (1 if m >= 50 else 0)
    meal.key = "trail rations"
    meal.db.traveler_rations = True
    meal.db.ration_portions = portions
    meal.db.food_hp = max(1, int(round(int(meal.db.food_hp or 4) * 0.7)))
    meal.db.food_sp = max(0, int(round(int(meal.db.food_sp or 0) * 0.7)))
    meal.aliases.add("rations")
    meal.db.desc = "Dried rations that keep for days. %d portions left." % portions
    practice(char, "trail rations")
    return "You pack the meal into trail rations (%d portions)." % portions


def do_track(char, query=""):
    err = need_skill(char, "track")
    if err:
        return err
    room = char.location
    practice(char, "track")
    found = []
    for ex in (room.exits if room else []):
        dest = ex.destination
        if dest is None or getattr(ex.db, "hidden_shop", None):
            continue
        names = [o.key for o in dest.contents if getattr(o.db, "is_monster", False)]
        if names:
            found.append((ex.key, names))
    here = [o.key for o in (room.contents if room else []) if getattr(o.db, "is_monster", False)]
    lines = []
    if here:
        lines.append("Tracks circle here: %s." % ", ".join(sorted(set(here))[:3]))
    for direction, names in found[:5]:
        lines.append("%s: tracks of %s" % (direction, ", ".join(sorted(set(names))[:2])))
    if not lines:
        return "You study the ground but find no fresh tracks."
    return "\n".join(lines)


def do_forced_march(char):
    err = need_skill(char, "forced march")
    if err:
        return err
    until = float(getattr(char.db, "forced_march_until", 0) or 0)
    if time.time() < until:
        return "You are already marching hard. Rest a moment."
    m = mastery(char, "forced march")
    gained = 0
    if char.db.max_ep is not None and char.db.ep is not None:
        mx = int(char.db.max_ep)
        gain = int(round(mx * (0.15 + 0.15 * m / 100.0)))
        before = int(char.db.ep)
        char.db.ep = min(mx, before + gain)
        gained = int(char.db.ep) - before
    char.db.forced_march_until = time.time() + 300
    practice(char, "forced march")
    if gained:
        return "You settle into a forced march and recover %d energy." % gained
    return "You settle into a forced march. Your legs remember the road."


def do_weather(char):
    err = need_skill(char, "weather endurance")
    if err:
        return err
    m = mastery(char, "weather endurance")
    return ("Weather endurance is passive.\n"
            "You shrug off harsh weather.\n"
            "Mastery: %d%%." % m)


def do_camp_lore(char):
    err = need_skill(char, "camp lore")
    if err:
        return err
    return ("Camp lore is passive.\n"
            "Your campfires burn longer and heal more.\n"
            "Mastery: %d%%." % mastery(char, "camp lore"))


def eat_traveler_item(char, query):
    """Eat a carried herb, food or ration. Returns message or None if not ours."""
    q = (query or "").strip().lower()
    if not q:
        return None
    for o in list(char.contents):
        if o.destination is not None:
            continue
        names = [(o.key or "").lower()] + [a.lower() for a in o.aliases.all()]
        if not any(q == n or q in n for n in names):
            continue
        if getattr(o.db, "traveler_herb", None):
            stat = o.db.herb_stat
            amount = int(o.db.herb_amount or 5)
            name = o.key
            if stat == "hp":
                mx = int(char.db.max_hp or 1)
                char.db.hp = min(mx, int(char.db.hp or 0) + amount)
                msg = "You eat %s and recover %d HP." % (name, amount)
            else:
                mx = int(char.db.max_sp or 0)
                char.db.sp = min(mx, int(char.db.sp or 0) + amount)
                msg = "You eat %s and recover %d SP." % (name, amount)
            o.delete()
            return msg
        if getattr(o.db, "traveler_food", None):
            hp = int(o.db.food_hp or 3)
            sp = int(o.db.food_sp or 0)
            name = o.key
            char.db.hp = min(int(char.db.max_hp or 1), int(char.db.hp or 0) + hp)
            if char.db.max_sp is not None:
                char.db.sp = min(int(char.db.max_sp), int(char.db.sp or 0) + sp)
            if getattr(o.db, "traveler_rations", False):
                left = int(o.db.ration_portions or 1) - 1
                if left > 0:
                    o.db.ration_portions = left
                    o.db.desc = "Dried rations that keep for days. %d portions left." % left
                else:
                    o.delete()
            else:
                o.delete()
            return "You eat %s: +%d HP, +%d SP." % (name, hp, sp)
    return None


def camp_lore_bonus(room):
    """Extra HP per regen tick from the camp lore of the fire's builder."""
    fire = fire_here(room)
    if fire is None:
        return 0
    lore = int(getattr(fire.db, "traveler_fire_lore", 0) or 0)
    return int(round(4 * lore / 100.0))


# ------------------------------------------------------------ guild hall and master


def hall():
    from evennia.objects.models import ObjectDB

    return ObjectDB.objects.filter(db_key__iexact=HALL_KEY, db_location__isnull=True).first()


def ensure_guild_master():
    """Put Master Corin Vale in the Travelers' Guild hall and remove duplicates."""
    from evennia.objects.models import ObjectDB

    room = hall()
    if room is None:
        return None
    masters = [o for o in ObjectDB.objects.filter(db_key__icontains="Travelers' Guild Master") if o.destination is None]
    corin = None
    for o in masters:
        if "Corin" in (o.key or ""):
            corin = o
            break
    if corin is None:
        corin = create_object("typeclasses.cityfolk.CityNPC", key=MASTER_KEY, location=room)
    if corin.location != room:
        corin.location = room
    corin.key = MASTER_KEY
    corin.db.guild_master_for = GUILD
    corin.db.travelers_master_newbie = True
    corin.tags.add("guild_master", category="playground_npc")
    for a in ("corin", "vale", "master corin", "travelers master", "traveler master",
              "travellers master", "guild master", "master", "wayfarer master"):
        corin.aliases.add(a)
    corin.db.desc = (
        "Master Corin Vale of the Travelers' Guild leans on a walking staff worn "
        "pale by a thousand roads. A rolled map sticks out of his pack, and his "
        "boots have outlived several owners. Anyone may join the Travelers, at "
        "any level, beside their own guild. Type talk corin, or join traveler."
    )
    for o in masters:
        if o.id != corin.id:
            o.delete()
    room.db.guild_hall_for = GUILD
    return corin


def master_text(char):
    from world import guild_menu as GM

    lines = [
        'Corin Vale says: "The Travelers walk',
        'every road. Light, firewood,',
        'campfires, herbs and a hot meal.',
        'Anyone may join, at any level,',
        'and keep their own guild."',
    ]
    if is_member(char):
        gl = guild_level(char)
        lines.append("You walk with the Travelers (GL %d)." % gl)
        lines.append("List skills: list skills")
        if gl < 10:
            lines.append("Advance here: advance")
        else:
            lines.append("Guild level 10: autowalk <area>")
    else:
        lines.append("Join with: join traveler")
    lines.append("Skills:")
    for s in SKILL_ORDER:
        lines.append("  GL%-2d %s" % (SKILL_LEVELS[s], s))
    lines.append("  GL10 autowalk")
    return wrap("\n".join(lines))


def is_hall(room):
    if room is None:
        return False
    g = room.db.guild_hall_for
    return g == GUILD or (not g and (room.key or "") == HALL_KEY)


def advancement_status(char):
    """Return (can advance, next guild level, XP cost, reason)."""
    from world import playground as PG

    gl = max(1, guild_level(char))
    nxt = gl + 1
    if gl >= 10:
        return False, nxt, 0, ("No open Traveler guild level.\n"
                               "You are already at the maximum, 10.\n"
                               "Reward: autowalk <area>")
    need = PG.guild_xp_to_next(gl)
    xp = int(char.db.xp or 0)
    level = int(char.db.level or 1)
    needs = []
    if level < nxt:
        needs.append("Reach Character Level %d (you are %d)." % (nxt, level))
    if xp < need:
        needs.append("Guild level %d costs %d XP.\nYou have %d XP (need %d more)." % (nxt, need, xp, need - xp))
    if needs:
        return False, nxt, need, "No open Traveler guild level.\n" + "\n".join(needs)
    return True, nxt, need, ""


def advance_travelers(char):
    from world import guild_menu as GM

    if not is_member(char):
        return "You are not a Traveler.\nJoin with: join guild"
    loc = char.location
    in_hall = bool(loc) and (is_hall(loc) or GM.in_guild_halls(char))
    if not in_hall:
        return "Advance with Corin Vale in his hall:\nwarp, sw, traveler"
    ok, nxt, need, reason = advancement_status(char)
    if not ok:
        return reason
    char.db.xp = int(char.db.xp or 0) - need
    GM.set_guild_level(char, GUILD, nxt)
    fresh = [s for s in SKILL_ORDER if SKILL_LEVELS[s] == nxt]
    lines = ["You are now Traveler guild level %d." % nxt,
             "Spent %d XP (left: %d)." % (need, int(char.db.xp))]
    for skill in fresh:
        GM.mark_learned(char, GUILD, [skill])
        lines.append("|cYou learned a new skill: %s!|n" % skill)
        lines.append("Corin Vale taught you %s." % skill)
        lines.append(LESSONS[skill])
    if nxt == 10:
        GM.mark_learned(char, GUILD, ["autowalk"])
        lines.append("|cYou learned a new skill: autowalk!|n")
        lines.append("Corin Vale taught you autowalk.")
        lines.append("Follow a simple route through an area. Use: autowalk <area>")
    return "\n".join(lines)


LESSONS = {
    "herb gathering": "Find healing herbs outdoors. Use: herb gathering.",
    "cook": "Cook foraged food over a campfire. Use: cook <food>.",
    "trail rations": "Pack cooked food for the road. Use: trail rations.",
    "track": "Read tracks left by passing creatures. Use: track [target].",
    "camp lore": "Passive: your campfires burn longer and heal more.",
    "forced march": "Recover energy on the road. Use: forced march.",
    "weather endurance": "Passive: harsh weather troubles you less.",
    "haggle": "Passive: shopkeepers give you better prices.",
}


def welcome_text(char):
    return wrap(
        'Corin Vale says: "Welcome to the Traveler Guild. Here you will learn to '
        'light the dark, find firewood, build a campfire, forage, cook and track. '
        'The road is a strict teacher, and it charges in blisters. '
        'You already know light, find firewood, campfire and forage. '
        'Type advance whenever you have an open guild level."'
    )


def greet_on_enter(char, source_location):
    """Corin Vale greets a returning member once, after the room description."""
    loc = char.location
    if loc is None or loc == source_location:
        return
    if (loc.key or "") != HALL_KEY and loc.db.guild_hall_for != GUILD:
        return
    if not is_hall(loc):
        return
    if char.db.is_monster or char.is_typeclass("typeclasses.cityfolk.CityNPC"):
        return
    if not (char.db_account_id or char.has_account):
        return
    if not is_member(char):
        return
    if not any(o.db.guild_master_for == GUILD and "Corin" in (o.key or "") for o in loc.contents):
        return
    ok = advancement_status(char)[0]
    if ok:
        text = ('Corin Vale says: "Hey %s, welcome back. I see you have an open '
                'guild level. Ready to advance and learn a new skill? Type advance."') % char.key
    else:
        text = 'Corin Vale says: "Hey %s, welcome back."' % char.key
    char.msg(wrap(text))


# ------------------------------------------------------------------ IoM Traveler skills sweep (31 Dec 2026)

def do_tinning(char, query=""):
    """Preserve cooked or foraged food into a tin that keeps and heals more."""
    err = need_skill(char, "tinning")
    if err:
        return err
    food = _raw_food(char, query)
    if food is None:
        cooked = _carried(char, lambda o: bool(getattr(o.db, "traveler_cooked", False)))
        food = cooked[0] if cooked else None
    if food is None:
        return "You have no food to tin. Forage or cook something first."
    hp = int(getattr(food.db, "heal_hp", 8) or 8)
    sp = int(getattr(food.db, "heal_sp", 4) or 4)
    key = "a tin of %s" % food.key.replace("a ", "").replace("an ", "")
    food.delete()
    tin = _make_item(
        char, key,
        traveler_food=True,
        traveler_tinned=True,
        heal_hp=max(6, int(round(hp * 1.4))),
        heal_sp=max(3, int(round(sp * 1.4))),
        value=12,
        desc="Neatly sealed travel food. It will outlast the journey.",
    )
    practice(char, "tinning")
    return "You pack and seal %s. It keeps forever and restores more." % tin.key


def do_torch_making(char):
    """Craft a burning torch from a bundle of firewood."""
    err = need_skill(char, "torch making")
    if err:
        return err
    wood = _carried(char, lambda o: bool(getattr(o.db, "traveler_firewood", False)))
    if not wood:
        return "You need firewood first. Use find firewood outdoors."
    wood[0].delete()
    torch = _make_item(
        char, "a pitch torch",
        traveler_torch=True,
        provides_light=True,
        value=6,
        desc="A sturdy wooden torch bound with resinous rags.",
    )
    char.db.light_until = max(float(getattr(char.db, "light_until", 0) or 0), time.time() + 900)
    practice(char, "torch making")
    return "You bind %s from dry wood and resin. It casts steady light." % torch.key


def do_skinning(char, query=""):
    """Skin a corpse in the room for hides and pelts."""
    err = need_skill(char, "skinning")
    if err:
        return err
    loc = getattr(char, "location", None)
    if not loc:
        return "There is nothing here to skin."
    q = (query or "").strip().lower()
    corpse = None
    for obj in loc.contents:
        k = str(getattr(obj, "key", "") or "").lower()
        if "corpse" in k or getattr(obj.db, "is_corpse", False):
            if not q or q in k:
                corpse = obj
                break
    if corpse is None:
        return "There is no corpse here to skin."
    if getattr(corpse.db, "skinned", False):
        return "%s has already been skinned." % corpse.key.capitalize()
    corpse.db.skinned = True
    val = 10 + int(mastery(char, "skinning") // 5)
    hide = _make_item(
        char, "a rough hide",
        traveler_hide=True,
        value=val,
        desc="A freshly skinned hide, worth coin to a tanner or smith.",
    )
    practice(char, "skinning")
    return "You skin %s and roll up %s (worth about %d gold)." % (corpse.key, hide.key, val)


def do_fishing(char):
    """Catch fresh fish outdoors or near water."""
    err = need_skill(char, "fishing")
    if err:
        return err
    if not is_outdoors(getattr(char, "location", None)):
        return "You cannot fish indoors. Find a shore, river, or open road."
    if random.random() > _chance(char, "fishing", 0.72):
        practice(char, "fishing")
        return "The line twitches once, then goes slack. Nothing hooked."
    fish = _make_item(
        char, "a fresh fish",
        traveler_food=True,
        food_kind="fish",
        heal_hp=9,
        heal_sp=4,
        value=5,
        desc="A silver-scaled fish, still smelling of cold water.",
    )
    practice(char, "fishing")
    return "You pull in %s. Cook it over a campfire or tin it for the road." % fish.key


def do_herb_preservation(char):
    """Bundle carried herbs into preserved salves with stronger healing."""
    err = need_skill(char, "herb preservation")
    if err:
        return err
    herbs = _carried(char, lambda o: bool(getattr(o.db, "traveler_herb", False)))
    if not herbs:
        return "You carry no fresh herbs to preserve. Use herb gathering outdoors."
    herb = herbs[0]
    kind = str(getattr(herb.db, "herb_stat", "hp") or "hp")
    amt = max(10, int(round(int(getattr(herb.db, "herb_amount", 10) or 10) * 1.35)))
    herb.delete()
    salve = _make_item(
        char, "a preserved herb salve",
        traveler_herb=True,
        traveler_food=True,
        herb_stat=kind,
        herb_amount=amt,
        heal_hp=amt if kind == "hp" else 4,
        heal_sp=amt if kind == "sp" else 4,
        value=14,
        desc="Dried and pressed traveler herbs that keep their potency.",
    )
    practice(char, "herb preservation")
    return "You dry and wrap %s (+%d %s when used)." % (salve.key, amt, kind.upper())


def do_awareness(char):
    """Active and passive scout awareness: reveal traps, stealthy foes, and threats."""
    err = need_skill(char, "awareness")
    if err:
        return err
    loc = getattr(char, "location", None)
    if not loc:
        return "Nothing to survey."
    traps = list(getattr(loc.db, "active_traps", None) or [])
    mobs = [o for o in loc.contents if getattr(o.db, "is_monster", False) and int(getattr(o.db, "hp", 0) or 0) > 0]
    hidden = [o for o in loc.contents if o is not char and getattr(o.db, "hidden", False)]
    parts = ["Awareness sweep of %s:" % loc.key]
    parts.append("  Traps armed: %d." % len(traps))
    parts.append("  Hostiles here: %d." % len(mobs))
    if hidden:
        parts.append("  Hidden figures spotted: %s." % ", ".join(o.key for o in hidden))
    else:
        parts.append("  No hidden figures spotted.")
    practice(char, "awareness")
    return "\n".join(parts)


TRAVELER_SKILL_DESCS = {
    "tinning": "Seal cooked or foraged food into tins that keep and heal more.",
    "find firewood": "Scavenge dry wood outdoors for campfires and torches.",
    "torch making": "Bind firewood into a burning pitch torch for dark rooms.",
    "campfire": "Build a warm campfire that speeds party recovery.",
    "skinning": "Skin slain monsters for hides worth gold.",
    "forage": "Hunt and forage for wild food outdoors.",
    "fishing": "Catch fresh fish near shores, rivers, or open ground.",
    "camp lore": "Campfires burn longer and restore more health.",
    "herb gathering": "Gather wild healing herbs outdoors.",
    "herb preservation": "Press fresh herbs into stronger preserved salves.",
    "awareness": "Spot armed traps, hidden figures, and nearby threats.",
    "cook": "Cook raw food over a campfire.",
    "trail rations": "Pack cooked food into light trail rations.",
    "track": "Read tracks of creatures that passed through.",
    "forced march": "Push through fatigue and recover endurance.",
    "weather endurance": "Shrug off harsh weather penalties.",
    "haggle": "Get better prices from merchants.",
}


def register_abilities(guilds_mod=None):
    """Register Travelers' Guild skills and IoM aliases into guilds.ALL_ABILITIES."""
    if guilds_mod is None:
        from world import guilds as guilds_mod
    passive = {"camp lore", "weather endurance", "haggle"}
    for name in SKILL_ORDER:
        if name not in guilds_mod.ALL_ABILITIES:
            entry = {
                "kind": "spell" if name == "light" else "skill",
                "origin": "freestanding",
                "style": "passive" if name in passive else "utility",
                "cost": 0,
                "power": 1.0,
                "desc": TRAVELER_SKILL_DESCS.get(name, name.capitalize() + "."),
            }
            guilds_mod.ABILITIES.setdefault(name, dict(entry))
            guilds_mod.ALL_ABILITIES[name] = dict(entry)
            if name not in guilds_mod.ALL_ABILITY_ORDER:
                guilds_mod.ALL_ABILITY_ORDER.append(name)
        guilds_mod.ABILITY_ALIASES.setdefault(name.replace(" ", "_"), name)
    for alias, target in ALIASES.items():
        guilds_mod.ABILITY_ALIASES.setdefault(alias, target)
        guilds_mod.ABILITY_ALIASES.setdefault(alias.replace(" ", "_"), target)


def try_use_skill(char, key, target_text=""):
    """Execute a Travelers' Guild skill via use <skill>."""
    k = canon(key)
    if k not in SKILL_LEVELS:
        return False, ""
    if not is_member(char):
        return False, ""
    dispatch = {
        "light": lambda: do_light(char),
        "tinning": lambda: do_tinning(char, target_text),
        "find firewood": lambda: do_find_firewood(char),
        "torch making": lambda: do_torch_making(char),
        "campfire": lambda: do_campfire(char),
        "skinning": lambda: do_skinning(char, target_text),
        "forage": lambda: do_forage(char),
        "fishing": lambda: do_fishing(char),
        "camp lore": lambda: do_camp_lore(char),
        "herb gathering": lambda: do_herb_gathering(char),
        "herb preservation": lambda: do_herb_preservation(char),
        "awareness": lambda: do_awareness(char),
        "cook": lambda: do_cook(char, target_text),
        "trail rations": lambda: do_trail_rations(char),
        "track": lambda: do_track(char, target_text),
        "forced march": lambda: do_forced_march(char),
        "weather endurance": lambda: do_weather(char),
    }
    fn = dispatch.get(k)
    if fn is None:
        return False, ""
    return True, fn()
