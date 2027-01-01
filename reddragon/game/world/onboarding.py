"""
Newbie onboarding logic for HOLM (29 Dec 2026).

  where <place>     comma speedwalk path to shops, guilds, Gnosis and more
  newbie            checklist of the guided Gnosis quest chain
  fountain          drink from the Fountain of Healing
  warp              level limit and warnings
  scars             death scars, score display, healer removal
  gnosis potions    free healing potion requests and scar advice
"""

import random
import re
import time

# ------------------------------------------------------------------ helpers


def is_player(char):
    if char is None or getattr(char.db, "is_monster", False):
        return False
    try:
        return char.is_typeclass("typeclasses.characters.Character", exact=False)
    except Exception:
        return False


def level_of(char):
    try:
        return max(1, int(getattr(char.db, "level", 1) or 1))
    except (TypeError, ValueError):
        return 1


def _plain(text):
    return re.sub(r"\|.", "", text or "")


def mark_step(char, step):
    try:
        from world import onboarding_quests

        return onboarding_quests.mark_step(char, step)
    except Exception:
        return False


# ------------------------------------------------------------------ where

DIR_SHORT = {
    "north": "n", "south": "s", "east": "e", "west": "w",
    "northeast": "ne", "northwest": "nw", "southeast": "se", "southwest": "sw",
    "up": "u", "down": "d",
}

# name -> (label, finder spec)
# finder spec: ("tag", key, category) or ("key", room key) or ("onboarding", tag)
PLACES = (
    (("guild", "adventurers guild", "adventurer guild", "adventurers' guild", "start", "valen", "maren"),
     "Adventurers' Guild Entrance", ("key", "Adventurer Guild Entrance")),
    (("achman", "level", "level room", "judge"), "Achman in the Level Room", ("key", "Level Room")),
    (("weapons", "weapon", "weaponsmith", "weapon shop", "weaponshop"), "Valenholm Weaponsmith", ("tag", "landmark_wea", "illium_id")),
    (("plaques", "plaque", "plaque rooms"), "Plaque Rooms", ("key", "Plaque Rooms")),
    (("armor", "armour", "armorer", "armourer", "armor shop", "armour shop"), "Valenholm Armorer", ("tag", "landmark_ar", "illium_id")),
    (("gnosis", "shrine", "gnosis shrine", "gnosis's shrine", "portals", "newbie areas"), "Gnosis's Shrine", ("key", "Gnosis's Shrine")),
    (("sisong", "newbie guild", "parts", "buyer"), "Sisong in the Newbie Guild Entrance", ("key", "Newbie Guild Entrance")),
    (("fountain", "healing fountain", "fountain of healing", "heal"), "Fountain of Healing", ("onboarding", "fountain_of_healing")),
    (("slot", "slot machine", "slots", "gamble", "lucky lever"), "Lucky Lever Room (slot machine)", ("onboarding", "slot_machine_room")),
    (("reincarnation", "reincarnate", "reincarnation portal", "reinc", "free reincarnation",
      "mirrored portal", "soft glow", "small room bathed in a soft glow"),
     "Small Room Bathed in a Soft Glow", ("onboarding", "reincarnation_portal_room")),
    (("traveler", "travellers", "travelers", "traveller", "traveler guild", "travelers guild", "travellers guild", "travelers' guild", "corin"),
     "Master Corin Vale in the Traveler Guild (warp, sw, traveler)", ("key", "Travelers' Guild")),
    (("healer", "scars", "scar", "aldith", "scar healer"), "Sister Aldith, Scar Healer, in the Newbie Guild Entrance", ("key", "Newbie Guild Entrance")),
    (("general", "general store", "store", "lodestone"), "Valenholm General Store", ("tag", "landmark_gen", "illium_id")),
    (("apothecary", "potions", "potion"), "Valenholm Apothecary", ("tag", "landmark_ap", "illium_id")),
    (("jeweler", "jeweller", "jewelry"), "Valenholm Jeweler", ("tag", "landmark_rs", "illium_id")),
    (("wand", "wand shop", "wands"), "Valenholm Wand Shop", ("tag", "landmark_toy", "illium_id")),
    (("blacksmith", "smith"), "Valenholm Blacksmith", ("tag", "landmark_blk", "illium_id")),
    (("pawnshop", "pawn"), "Valenholm Pawnshop", ("tag", "landmark_p", "illium_id")),
    (("bank",), "Valenholm City Bank", ("tag", "landmark_bk", "illium_id")),
    (("food", "food shop"), "Valenholm Food Shop", ("tag", "landmark_fd", "illium_id")),
    (("magic", "magic shop"), "Valenholm Magic Shop", ("tag", "landmark_ms", "illium_id")),
    (("portal room", "hall of guild masters", "guild masters", "portal"), "Portal Room (Hall of Guild Masters)", ("key", "Portal Room")),
    (("square", "tidebell square", "central square"), "Tidebell Square", ("key", "Tidebell Square")),
)

WHERE_LIST_ORDER = ("guild", "achman", "weapons", "armor", "gnosis", "sisong", "fountain",
                    "traveler", "healer", "slot", "reincarnation", "general", "apothecary", "jeweler", "wand",
                    "blacksmith", "bank", "portal room")


def find_place(query):
    q = (query or "").strip().lower()
    q = re.sub(r"^(the|to|is|at)\s+", "", q).strip()
    q = q.replace("?", "")
    if not q:
        return None
    for names, label, spec in PLACES:
        if q in names:
            return label, spec
    for names, label, spec in PLACES:
        if any(q in n or n in q for n in names):
            return label, spec
    # guild halls by guild name, e.g. where paladin
    try:
        from evennia.objects.models import ObjectDB

        for room in ObjectDB.objects.filter(db_key__iendswith="Guild Hall"):
            if q in (room.key or "").lower():
                return room.key, ("room", room.id)
        for room in ObjectDB.objects.filter(db_key__iendswith="Guild"):
            if q in (room.key or "").lower():
                return room.key, ("room", room.id)
    except Exception:
        pass
    # Gnosis newbie areas
    try:
        from world import gnosis

        area = gnosis.resolve_area(q)
        if area is not None:
            return area.get("name") or q, ("area", area.get("id"))
    except Exception:
        pass
    return None


def resolve_room(spec):
    from evennia.objects.models import ObjectDB
    from evennia.utils.search import search_object_by_tag

    kind = spec[0]
    if kind == "key":
        return ObjectDB.objects.filter(db_key__iexact=spec[1]).first()
    if kind in ("tag", "onboarding"):
        if kind == "tag":
            found = search_object_by_tag(key=spec[1], category=spec[2])
        else:
            found = search_object_by_tag(key=spec[1], category="onboarding")
        return found[0] if found else None
    if kind == "room":
        return ObjectDB.objects.filter(id=spec[1]).first()
    return None


def _direction_of(exit_obj):
    names = [(exit_obj.key or "").lower()] + [a.lower() for a in exit_obj.aliases.all()]
    for n in names:
        if n in DIR_SHORT:
            return DIR_SHORT[n]
    return None


def bfs_path(start, goal, max_depth=60):
    """Shortest path of direction steps from start to goal.

    Returns a list of (short_direction or None, exit_key) or None.
    Named exits (such as guild portals) are allowed and shown by name.
    """
    if start is None or goal is None:
        return None
    if start == goal:
        return []
    seen = {start.id}
    frontier = [(start, [])]
    depth = 0
    while frontier and depth < max_depth:
        nxt = []
        for room, path in frontier:
            for ex in room.exits:
                dest = ex.destination
                if dest is None or dest.id in seen:
                    continue
                if getattr(ex.db, "hidden_shop", None) or getattr(dest.db, "hidden_shop", None):
                    continue
                if ex.is_typeclass("typeclasses.exits.BoundaryExit", exact=True):
                    continue
                from world import newbie_rotation as nr
                if getattr(dest.db, "area_id", None) and nr.blocked_entry(room, dest):
                    continue
                step = (_direction_of(ex), (ex.key or "").lower())
                new_path = path + [step]
                if dest.id == goal.id:
                    return new_path
                seen.add(dest.id)
                nxt.append((dest, new_path))
        frontier = nxt
        depth += 1
    return None


def format_path(path):
    """Turn steps into a comma speedwalk string, with named exits split out."""
    parts = []
    run = []

    def flush():
        if not run:
            return
        i = 0
        chunks = []
        while i < len(run):
            j = i
            while j < len(run) and run[j] == run[i]:
                j += 1
            count = j - i
            chunks.append(run[i] if count == 1 else "%d%s" % (count, run[i]))
            i = j
        parts.append(("walk", ", ".join(chunks)))
        run.clear()

    for short, key in path:
        if short is None:
            flush()
            parts.append(("named", key))
        else:
            run.append(short)
    flush()
    out = []
    for kind, text in parts:
        if kind == "walk":
            out.append(text)
        else:
            out.append("then type %s" % key_text(text))
    return "; ".join(out)


def key_text(text):
    return text


def where_text(char, query):
    q = (query or "").strip()
    if not q:
        lines = ["Where to? Try where <place>, for example:", "  where weapons, where gnosis"]
        lines.append("Places: " + ", ".join(WHERE_LIST_ORDER))
        return "\n".join(lines)
    found = find_place(q)
    start = char.location
    from world import island_shops

    iid, town = island_shops.town_for(start)
    if town is not None and q.lower() in ("town", "shops", "shop", "market", "merchant", "merchants", "trading post"):
        if start == town:
            return "You are already at %s.\n%s" % (town.key, island_shops.public_map(start))
        path = bfs_path(start, town)
        if path is not None:
            return "%s:\n  %s" % (town.key, format_path(path))
        return island_shops.public_map(town)
    if town is not None and found is not None and found[1][0] == "tag":
        local_kinds = {
            "landmark_wea": "weapons", "landmark_ar": "armour", "landmark_gen": "general",
            "landmark_ap": "potions", "landmark_rs": "jewellery", "landmark_toy": "wands",
            "landmark_blk": "blacksmith", "landmark_p": "pawn", "landmark_fd": "food",
            "landmark_ms": "magic",
        }
        kind = local_kinds.get(found[1][1])
        if kind:
            for ex in town.exits:
                dst = ex.destination
                if dst is None or island_shops.is_hidden_exit(ex) or island_shops.is_hidden_room(dst):
                    continue
                for npc in dst.contents:
                    if kind in list(npc.attributes.get("shop_kinds") or []):
                        if start == dst:
                            return "You are already at %s." % dst.key
                        path = bfs_path(start, dst)
                        if path is not None:
                            return "%s:\n  %s" % (dst.key, format_path(path))
    if found is None:
        return "No place called '%s'. Try where to see the list." % q
    label, spec = found
    start = char.location
    prefix = []
    if spec[0] == "area":
        from world import newbie_rotation as nr
        if not nr.is_open(spec[1]):
            if start is not None and getattr(start.db, "area_id", None) == spec[1]:
                return "You are already in %s." % label
            return nr.CLOSED_MESSAGE
        goal = resolve_room(("key", "Gnosis's Shrine"))
        if start is not None and getattr(start.db, "area_id", None) == spec[1]:
            return "You are already in %s." % label
        path = bfs_path(start, goal)
        if path is None:
            return ("%s is a Gnosis portal area.\n"
                    "Go to Gnosis's Shrine (warp, se, e),\n"
                    "then type say %s." % (label, spec[1].replace("_", " ")))
        if path:
            prefix.append("%s: %s" % ("Gnosis's Shrine", format_path(path)))
        return "\n".join(prefix + ["Then type say %s to enter %s." % (spec[1].replace("_", " "), label)])
    goal = resolve_room(spec)
    if goal is None:
        return "%s could not be found." % label
    if start == goal:
        return "You are already at %s." % label
    path = bfs_path(start, goal)
    if path is None:
        guild = resolve_room(("key", "Adventurer Guild Entrance"))
        from_guild = bfs_path(guild, goal)
        if from_guild:
            return ("%s cannot be walked to from here.\n"
                    "From the Adventurers' Guild (warp):\n"
                    "  %s" % (label, format_path(from_guild)))
        return "No walking path to %s from here." % label
    return "%s:\n  %s" % (label, format_path(path))


def path_from_here(char, spec):
    goal = resolve_room(spec)
    path = bfs_path(getattr(char, "location", None), goal)
    if path is None:
        return None
    return format_path(path)


# ------------------------------------------------------------------ warp

WARP_MAX_LEVEL = 25


def warp_gate(char):
    """Return (allowed, message)."""
    level = level_of(char)
    if level > WARP_MAX_LEVEL:
        return False, ("[Realm] Warp faded away after level 25.\n"
                       "Buy a lodestone at the General Store\n"
                       "and rub lodestone to return to the guild.")
    if level in (24, 25):
        return True, "[Realm] Warning: warp vanishes after level 25."
    return True, None


# ------------------------------------------------------------------ fountain

FOUNTAIN_COOLDOWN = 300
FOUNTAIN_CD_KEY = "healing_fountain"

FOUNTAIN_LINES = (
    "The water is cold enough to insult you, and kind enough to mend you.",
    "You drink deeply. Your bruises pack their bags.",
    "The spring tastes of mint, stone and second chances.",
    "Warmth spreads from your stomach to your toes. Even your toes feel smug.",
    "You drink. Somewhere, a healer nods without knowing why.",
    "The water hums a little. Or that is your ears recovering.",
    "Cold water, closed wounds. The fountain does not ask questions.",
    "You sip, and the ache in your ribs quietly resigns.",
    "The basin ripples once, as if pleased to be useful.",
    "You drink until your knees stop complaining.",
    "A clean, cold shock runs through you. Everything works again.",
    "The fountain has seen worse than you. It helps anyway.",
    "You taste rain from deep underground. Your strength follows it up.",
    "Your breath steadies. The world looks slightly less hungry.",
    "The water is clear, cold and entirely unimpressed by your injuries.",
    "You drink, and the ringing in your head packs up and leaves.",
    "Old prayers in the stone seem to approve. Your wounds close.",
    "You splash your face, drink, and feel ready to be foolish again.",
    "The spring fills you back up like a kettle. A heroic kettle.",
    "You drink. The fountain charges nothing and judges a little.",
    "Cool water, warm relief. Your spell-weary mind clears.",
    "You rise from the rim feeling new, or at least recently repaired.",
)

FOUNTAIN_WAIT_LINES = (
    "The fountain needs time to gather its strength. Wait %s.",
    "The water is still settling from your last drink. Wait %s.",
    "Not yet. Even magic springs need a rest. Wait %s.",
    "The basin ripples: come back in %s.",
)

_FOUNTAIN_WORDS = ("fountain", "basin", "spring")


def in_fountain_room(char):
    room = getattr(char, "location", None)
    return bool(room is not None and getattr(room.db, "healing_fountain", False))


def is_fountain_phrase(verb, args):
    """True for natural fountain drinking phrases."""
    text = (args or "").strip().lower()
    text = re.sub(r"\s+", " ", text)
    if verb not in ("drink", "sip", "quaff"):
        return False
    if not text:
        return True  # bare 'drink' at the fountain
    words = set(re.findall(r"[a-z']+", text))
    if words & set(_FOUNTAIN_WORDS):
        return True
    if text in ("water", "from water", "the water", "from the water", "some water"):
        return True
    return False


def _fmt_wait(seconds):
    seconds = int(max(1, round(seconds)))
    if seconds >= 60:
        m, s = divmod(seconds, 60)
        return "%d min %d s" % (m, s) if s else "%d min" % m
    return "%d s" % seconds


def drink_fountain(char, rng=None):
    if not in_fountain_room(char):
        char.msg("There is no fountain here. The Fountain of Healing is south of the Newbie Guild Entrance.")
        return False
    cds = getattr(char, "cooldowns", None)
    if cds is not None and not cds.ready(FOUNTAIN_CD_KEY):
        left = cds.time_left(FOUNTAIN_CD_KEY)
        char.msg(random.choice(FOUNTAIN_WAIT_LINES) % _fmt_wait(left))
        return False
    from world import combat, spells

    combat.ensure_player_stats(char)
    spells.ensure_sp(char)
    combat.ensure_ep(char)
    char.db.hp = int(char.db.max_hp)
    char.db.sp = int(char.db.max_sp)
    char.db.ep = int(char.db.max_ep)
    if cds is not None:
        cds.add(FOUNTAIN_CD_KEY, FOUNTAIN_COOLDOWN)
    rng = rng or random
    char.msg(rng.choice(FOUNTAIN_LINES))
    char.msg("You are fully restored: %d/%d HP, %d/%d SP, %d/%d EP." % (
        char.db.hp, char.db.max_hp, char.db.sp, char.db.max_sp, char.db.ep, char.db.max_ep))
    mark_step(char, "fountain")
    return True


# ------------------------------------------------------------------ scars

SCAR_PRICE_BASE = 50
SCAR_PRICE_PER_LEVEL = 10

SCAR_REMOVED_LINES = (
    "Sister Aldith lays a warm cloth on the scar. It fades like a bad memory.",
    "She hums one note, and the scar forgets it was ever there.",
    "Aldith traces the scar with two fingers. The skin smooths, slightly smug.",
    "A dab of salve, a short prayer, and the scar gives up.",
    "The scar fades. Aldith pockets your gold without ceremony.",
    "She presses a cool stone to the wound. It leaves only ordinary skin.",
    "Aldith nods at the scar as if dismissing a servant. It goes.",
    "Warm light gathers under her palm. The scar loosens and is gone.",
    "She stitches nothing, yet the old wound finally closes for good.",
    "The scar resists for a moment, then decides it has lost.",
    "Aldith mutters about careless adventurers. The scar fades anyway.",
    "A smell of rosemary, a sting, and the mark is gone.",
    "She wipes the scar away like chalk from a slate.",
    "The skin knits clean. Aldith looks faintly proud of it.",
    "One scar fewer. Aldith notes it in a ledger nobody else may read.",
    "The mark pales, thins and vanishes. You feel oddly lighter.",
    "Aldith taps the scar twice. It takes the hint.",
    "She breathes on the scar. It disappears out of embarrassment.",
    "The old wound sighs and lets go. Aldith smiles, briefly.",
    "A thread of gold light pulls the scar closed and away.",
    "Aldith says the scar was poorly made. She removes it on principle.",
    "The mark fades, leaving skin that looks like it never lost a fight.",
)


def scar_list(char):
    raw = getattr(char.db, "scar_log", None)
    return [dict(s) for s in raw] if raw else []


def scar_count(char):
    return len(scar_list(char))


def add_scar(char, killer=None, place=None):
    if not is_player(char):
        return None
    kname = "misadventure"
    if killer is not None:
        try:
            kname = killer.tier_name() if hasattr(killer, "tier_name") else killer.key
        except Exception:
            kname = getattr(killer, "key", None) or "misadventure"
    if place is None:
        place = getattr(getattr(char, "location", None), "key", None) or "unknown"
    scars = scar_list(char)
    entry = {"by": str(kname), "where": str(place), "at": time.time(), "level": level_of(char)}
    scars.append(entry)
    char.db.scar_log = scars
    char.db.scars = len(scars)
    char.db.scar_deaths = int(getattr(char.db, "scar_deaths", 0) or 0) + 1
    char.db.gnosis_free_potion_due = True
    try:
        from world import gnosis_voice

        char.db.gnosis_death_pending = bool(gnosis_voice.in_realm(char))
    except Exception:
        pass
    return entry


def scar_price(char):
    return SCAR_PRICE_BASE + SCAR_PRICE_PER_LEVEL * level_of(char)


def score_scar_lines(char):
    scars = scar_list(char)
    if not scars and getattr(char.db, "scar_log", None) is None:
        return []
    n = len(scars)
    lines = [" Scars: %d" % n]
    for s in scars[-3:]:
        lines.append("   slain by %s at %s" % (s.get("by", "?"), s.get("where", "?")))
    return lines


def healer_here(char):
    room = getattr(char, "location", None)
    if room is None:
        return None
    for obj in room.contents:
        if getattr(obj.db, "scar_healer", False):
            return obj
    return None


def heal_scar(char, rng=None):
    healer = healer_here(char)
    if healer is None:
        char.msg("No scar healer is here.\nSister Aldith waits by the\nFountain of Healing (warp, se, s).")
        return False
    scars = scar_list(char)
    if not scars:
        char.msg('Sister Aldith looks you over. "No scars. Try to keep it that way."')
        return False
    from world import shop_economy

    price = scar_price(char)
    if shop_economy.purse(char) < price:
        char.msg("Sister Aldith asks %s to remove a scar.\nYou carry %s." % (
            shop_economy.gold_text(price), shop_economy.gold_text(shop_economy.purse(char))))
        return False
    shop_economy.add_purse(char, -price)
    gone = scars.pop()
    char.db.scar_log = scars
    char.db.scars = len(scars)
    rng = rng or random
    char.msg(rng.choice(SCAR_REMOVED_LINES))
    char.msg("Removed the scar from %s at %s for %s.\nScars left: %d. You carry %s." % (
        gone.get("by", "?"), gone.get("where", "?"), shop_economy.gold_text(price),
        len(scars), shop_economy.gold_text(shop_economy.purse(char))))
    return True


def scars_text(char):
    scars = scar_list(char)
    if not scars:
        return "You have no scars."
    lines = ["You have %d scar%s:" % (len(scars), "" if len(scars) == 1 else "s")]
    for s in scars[-10:]:
        lines.append("  slain by %s" % s.get("by", "?"))
        lines.append("    at %s" % s.get("where", "?"))
    lines.append("Sister Aldith removes one for %d gold." % scar_price(char))
    lines.append("She is in the Newbie Guild Entrance.")
    return "\n".join(lines)
