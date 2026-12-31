"""
XP refund perk: unlearn (Sebastian, 31 Dec 2026, 11:50).

Some guilds, not all, earn the right to pull experience back out of a skill
or spell they trained and no longer use, and spend it on something new,
without reincarnating.

Who and when (stored guild keys):
  Wayfarer       Guild Level 10 (the flexible support base)
  Arcane Evoker  Guild Level 12 (shown to players as Mage)
  Heathen        Guild Level 12
Every other guild keeps its choices. A character qualifies through any
guild it belongs to, at that guild's own level.

Rules that stop abuse:
  * Only XP recorded in db.mastery_spent comes back, so free gains from use
    in combat never turn into XP.
  * 75 percent comes back. The other 25 percent is lost for good, so
    training and unlearning the same skill over and over bleeds XP.
  * Gold tuition is never refunded.
  * One refund every 7 days of real time, kept by the Evennia cooldowns
    contrib (character.cooldowns).
  * A guild skill or spell never drops below 1 percent, the level the guild
    grants when it teaches it, so the guild requirement stays met. Other
    abilities drop to 0 percent.
  * Prestige legacies and quest, item or unique powers cannot be unlearned.
  * unlearn <skill> only shows the offer. unlearn <skill> confirm does it.

No em dashes or en dashes.
"""

import random
import time

REFUND_SHARE = 0.75
COOLDOWN_SECONDS = 7 * 24 * 60 * 60
COOLDOWN_KEY = "unlearn_refund"
GUILD_FLOOR = 1

# Stored guild key -> guild level that grants the perk.
PERK_GUILDS = {
    "Wayfarer": 10,
    "Arcane Evoker": 12,
    "Heathen": 12,
}

SHOWN = {
    "Wayfarer": "Wayfarer",
    "Arcane Evoker": "Mage",
    "Heathen": "Heathen",
}

# Deadpan lines spoken when a refund goes through. Flavour stays uncoloured.
UNLEARN_LINES = [
    "You forget %s with surprising ease. It was never really listening.",
    "The knowledge of %s leaves quietly, and takes a quarter of its XP with it.",
    "%s packs its bags. It does not say where it is going.",
    "You set %s down somewhere and walk away. Nobody claims it.",
    "%s is returned to the guild library, slightly used.",
    "Your head feels lighter. That is %s leaving, not wisdom arriving.",
    "You unlearn %s. The guild notes it, and charges you for the privilege.",
    "%s thanks you for the years and keeps a quarter of the fee.",
    "The memory of %s is filed under things you meant to use.",
    "You let %s go. It was mostly theory anyway.",
    "%s drifts out of your mind like a guest who was never offered tea.",
    "A clerk scratches %s off your record and keeps the change.",
    "You trade %s for experience and a small sense of loss.",
    "%s is gone. Your hands remember it a little, out of politeness.",
    "The guild takes %s back. It has been returned before.",
    "You forget %s on purpose, which is harder than forgetting it by accident.",
    "%s leaves through the back of your mind and does not close the door.",
    "Somewhere, a trainer sighs and writes %s down again.",
    "You give %s back. The guild gives most of the XP back. Most.",
    "%s is struck from your memory with a very small ceremony.",
    "You no longer know %s. You do know where the XP went.",
    "%s departs, and the guild keeps its quarter as a handling fee.",
    "The lesson of %s is returned, opened, and partly refunded.",
    "You forget %s. It will be there if you ever want to pay for it again.",
]


def _menu():
    from world import guild_menu
    return guild_menu


def perk_status(char):
    """Return (guild, needed_level, current_level) for the best perk guild.

    guild is None when the character belongs to no perk guild. Otherwise the
    tuple for a guild that qualifies, or the closest one if none does.
    """
    GM = _menu()
    best = None
    for guild, need in PERK_GUILDS.items():
        try:
            if not GM.member_of(char, guild):
                continue
            level = int(GM.guild_level_of(char, guild) or 0)
        except Exception:
            continue
        if level >= need:
            return guild, need, level
        if best is None or level - need > best[2] - best[1]:
            best = (guild, need, level)
    if best is None:
        return None, 0, 0
    return best


def has_perk(char):
    guild, need, level = perk_status(char)
    return bool(guild) and level >= need


def _cooldowns(char):
    cds = getattr(char, "cooldowns", None)
    if cds is not None:
        return cds
    from world.evennia_systems import cooldowns_of
    return cooldowns_of(char)


def cooldown_left(char):
    try:
        return int(_cooldowns(char).time_left(COOLDOWN_KEY, use_int=True) or 0)
    except Exception:
        return 0


def _fmt_wait(seconds):
    seconds = max(0, int(seconds))
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    parts = []
    if days:
        parts.append("%d day%s" % (days, "" if days == 1 else "s"))
    if hours:
        parts.append("%d hour%s" % (hours, "" if hours == 1 else "s"))
    if not parts:
        parts.append("%d minute%s" % (max(1, minutes), "" if minutes == 1 else "s"))
    return " ".join(parts)


def resolve(char, text):
    from world import prestige as P
    text = " ".join((text or "").lower().replace("_", " ").split())
    if not text:
        return None
    key = P.normalize(text)
    if key:
        return key
    spent = dict(getattr(char.db, "mastery_spent", None) or {})
    mastery = dict(getattr(char.db, "mastery", None) or {})
    pool = set(spent) | set(mastery)
    hits = [k for k in pool if k.startswith(text)]
    if len(hits) == 1:
        return hits[0]
    return None


def floor_for(char, key):
    """Lowest mastery an unlearn may leave: 1 percent for guild taught arts."""
    GM = _menu()
    try:
        learned = dict(getattr(char.db, "guild_menu_learned", None) or {})
        for guild, abs_ in learned.items():
            if key in list(abs_ or []):
                return GUILD_FLOOR
    except Exception:
        pass
    try:
        for guild in GM.main_guilds_of(char):
            if GM.unlock_level(guild, key) is not None:
                return GUILD_FLOOR
    except Exception:
        pass
    try:
        from world import prestige as P
        if key in P.available(char) and getattr(char.db, "char_class", None) not in (None, "Adventurer"):
            from world import guilds as G
            data = G.GUILDS.get(getattr(char.db, "char_class", None)) or {}
            if key in (data.get("skills") or []):
                return GUILD_FLOOR
    except Exception:
        pass
    return 0


def _blocked_reason(char, key):
    from world import prestige as P
    try:
        if key in P.legacies(char):
            return "%s is a Prestige Legacy. It stays with you." % key
    except Exception:
        pass
    try:
        if P.ability_origin(key) in ("quest", "item", "unique"):
            return "%s was not learned from a guild trainer, so there is nothing to refund." % key
    except Exception:
        pass
    return None


def quote(char, key):
    """Work out a refund without changing anything.

    Returns dict(ok, message, key, before, after, spent, refund).
    """
    GM = _menu()
    out = {"ok": False, "key": key, "before": 0, "after": 0, "spent": 0, "refund": 0}
    guild, need, level = perk_status(char)
    if not guild:
        names = ", ".join("%s (Guild Level %d)" % (SHOWN[g], n) for g, n in PERK_GUILDS.items())
        out["message"] = "Only some guilds teach unlearning: %s." % names
        return out
    if level < need:
        out["message"] = ("Unlearning opens at %s Guild Level %d. You are Guild Level %d."
                          % (SHOWN[guild], need, level))
        return out
    if not key:
        out["message"] = "No skill or spell by that name."
        return out
    blocked = _blocked_reason(char, key)
    if blocked:
        out["message"] = blocked
        return out
    before = int(GM.raw_mastery(char, key) or 0)
    floor = floor_for(char, key)
    spent = int((dict(getattr(char.db, "mastery_spent", None) or {})).get(key, 0) or 0)
    out.update(before=before, after=floor, spent=spent)
    if before <= floor:
        out["message"] = ("%s is already at %d%%, the lowest your guild allows. Nothing to unlearn."
                          % (key, before))
        return out
    if spent <= 0:
        out["message"] = ("You never spent experience on %s. It came from practice, so there is nothing to refund."
                          % key)
        return out
    refund = int(spent * REFUND_SHARE)
    if refund <= 0:
        out["message"] = "There is too little experience in %s to refund." % key
        return out
    out["refund"] = refund
    left = cooldown_left(char)
    if left > 0:
        out["message"] = "You unlearned something recently. You can unlearn again in %s." % _fmt_wait(left)
        out["cooldown"] = left
        return out
    out["ok"] = True
    out["message"] = ""
    return out


def apply(char, key):
    """Do the refund. Returns the quote dict, with ok False if refused."""
    q = quote(char, key)
    if not q["ok"]:
        return q
    GM = _menu()
    spent_map = dict(getattr(char.db, "mastery_spent", None) or {})
    spent_map.pop(key, None)
    char.db.mastery_spent = spent_map
    GM.set_mastery(char, key, q["after"])
    char.db.xp = int(char.db.xp or 0) + q["refund"]
    try:
        _cooldowns(char).add(COOLDOWN_KEY, COOLDOWN_SECONDS)
    except Exception:
        char.db.unlearn_last = time.time()
    q["line"] = random.choice(UNLEARN_LINES) % key
    return q


def status_text(char):
    guild, need, level = perk_status(char)
    lines = ["Unlearn: take XP back from a skill or spell you trained."]
    if not guild:
        names = ", ".join("%s at Guild Level %d" % (SHOWN[g], n) for g, n in PERK_GUILDS.items())
        lines.append("Taught by: %s." % names)
        lines.append("Your guilds do not teach it.")
        return "\n".join(lines)
    if level < need:
        lines.append("Opens at %s Guild Level %d. You are Guild Level %d." % (SHOWN[guild], need, level))
        return "\n".join(lines)
    lines.append("Your %s perk is open. Refund: %d%% of XP spent." % (SHOWN[guild], int(REFUND_SHARE * 100)))
    left = cooldown_left(char)
    lines.append("Ready now." if left <= 0 else "Ready again in %s." % _fmt_wait(left))
    spent = dict(getattr(char.db, "mastery_spent", None) or {})
    rows = []
    for key, value in sorted(spent.items()):
        value = int(value or 0)
        if value > 0:
            rows.append("  %s: %d XP spent, %d back" % (key, value, int(value * REFUND_SHARE)))
    if rows:
        lines.append("You spent XP on:")
        lines.extend(rows[:20])
    else:
        lines.append("You have not spent XP on any skill yet.")
    lines.append("Use: unlearn <skill>, then unlearn <skill> confirm.")
    return "\n".join(lines)
