"""Signature guild weapons and the Guild Master's one-time spare (Sebastian 29 Dec 2026)."""

import random
import re

from django.db import transaction
from evennia.utils.create import create_object

# Fist weapons count as unarmed combat for Ashen Fist.
GUILD_WEAPONS = {
    "Ironbound": "sword",
    "Ashen Fist": "knuckles",
    "Aegisweaver": "staff",
    "Stormbinder": "wand",
    "Arcane Evoker": "wand",
    "Ossuary": "staff",
    "Coven of Mind": "staff",
    "Paladin": "mace",
    "Dawnweaver": "staff",
    "Inquisitor of Dusk": "mace",
    "Gilded Troupe": "dagger",
    "Nightblade": "dagger",
    "Grovekeeper": "mace",
    "Shapeshifter": "spear",
    "Sylvan Warden": "bow",
    "Cosmologist": "staff",
    "Cartographers' Guild": "dagger",
    "Travelers' Guild": "staff",
    "Navigators' Guild": "sword",
    "Order of the Trap Assassin": "dagger",
}

# Weapon family: damage type, length, basic / better / magic slot names, plural.
WEAPONS = {
    "mace": ("blunt", "55 cm", ("Iron mace", "Flanged steel mace", "Glowing runic mace"), "maces"),
    "sword": ("slash", "60 cm", ("Iron shortsword", "Iron longsword", "Glowing runesword"), "swords"),
    "dagger": ("pierce", "30 cm", ("Iron dagger", "Steel dagger", "Glowing runic dagger"), "daggers"),
    "staff": ("blunt", "120 cm", ("Ash staff", "Oak staff", "Glowing runic staff"), "staves"),
    "wand": ("pierce", "30 cm", ("Ash wand", "Birch wand", "Glowing runic wand"), "wands"),
    "spear": ("pierce", "150 cm", ("Iron hunting spear", "Steel hunting spear", "Glowing runic spear"), "spears"),
    "bow": ("pierce", "100 cm", ("Ash shortbow", "Yew shortbow", "Glowing runic shortbow"), "bows"),
    "knuckles": ("blunt", "12 cm", ("Brass knuckles", "Polished brass knuckles", "Glowing runic brass knuckles"), "pairs of brass knuckles"),
}

FAMILY_PATTERNS = {
    "mace": r"mace|hammer|club|cudgel|flail|morningstar|maul",
    "sword": r"sword|sabre|saber|cutlass|rapier|scimitar|claymore|katana|short blade",
    "dagger": r"dagger|knife|knives|dirk|stiletto|shiv",
    "staff": r"staff|staves|quarterstaff",
    "wand": r"\bwands?\b",
    "spear": r"spear|lance|pike|javelin|halberd|trident|polearm",
    "bow": r"\b(?:short|long|hunting)?bows?\b|crossbow",
    "knuckles": r"knuckle|cestus",
}

PLURALS = {
    "Ironbound": "Ironbound fighters",
    "Ossuary": "Ossuary necromancers",
    "Coven of Mind": "Members of the Coven of Mind",
    "Inquisitor of Dusk": "Inquisitors of Dusk",
    "Gilded Troupe": "Gilded Troupe performers",
}

REMINDER_SECONDS = 600
COOLDOWN = "guild_weapon_remark"

WRONG_WEAPON = (
    "I see you're wielding the wrong weapon. {guild} should use a {weapon}.",
    "What is that thing in your hand? {guild} should use a {weapon}.",
    "I won't ask where you found that. {guild} should use a {weapon}.",
    "Interesting choice. Wrong, but interesting. {guild} should use a {weapon}.",
    "Were you planning to fight with that, or just confuse the enemy? {guild} should use a {weapon}.",
    "You walked in here holding that, past everyone. {guild} should use a {weapon}.",
    "Did you attend any of my lessons? {guild} should use a {weapon}.",
    "Please put that away before the other students copy you. {guild} should use a {weapon}.",
    "I see confidence is no substitute for reading the guild manual. {guild} should use a {weapon}.",
    "That weapon has clearly never heard of this guild. {guild} should use a {weapon}.",
    "I'll pretend I didn't see you come in with that. No, actually, I saw it. {guild} should use a {weapon}.",
    "Is that a family heirloom? Then leave it with the family. {guild} should use a {weapon}.",
    "The training dummies would be laughing, if they had faces. {guild} should use a {weapon}.",
    "I suppose loyalty to a bad weapon is still loyalty. {guild} should use a {weapon}.",
    "You and that weapon are having a disagreement. The weapon is winning. {guild} should use a {weapon}.",
    "Even the janitor carries something more appropriate than that. {guild} should use a {weapon}.",
    "Let me save us both some paperwork. {guild} should use a {weapon}.",
    "I see you've chosen to make your enemies' lives easier. {guild} should use a {weapon}.",
    "Who sold you that? I'd like a word. A long one. {guild} should use a {weapon}.",
    "That would look lovely above a fireplace. Somewhere far from here. {guild} should use a {weapon}.",
    "I've taught for thirty years, and this is still a new kind of disappointment. {guild} should use a {weapon}.",
    "Let's correct this before it becomes a habit. {guild} should use a {weapon}.",
)

NO_WEAPON = (
    "I see that you don't have a weapon yet. {guild} should use a {weapon}.",
    "Empty hands. Bold strategy, terrible plan. {guild} should use a {weapon}.",
    "You're not wielding anything. Were you going to reason with the monsters? {guild} should use a {weapon}.",
    "I see you've brought enthusiasm and nothing else. {guild} should use a {weapon}.",
    "Your hands appear to be available for work. {guild} should use a {weapon}.",
    "Did you forget something, or are the goblins meant to surrender out of pity? {guild} should use a {weapon}.",
    "I don't see a weapon. Tell me you didn't lose it already. {guild} should use a {weapon}.",
    "Unarmed visitors usually leave as patients. {guild} should use a {weapon}.",
    "You can't defeat much by pointing angrily at it. {guild} should use a {weapon}.",
    "Let me guess. Your weapon is invisible. {guild} should use a {weapon}.",
    "A fine pair of hands. It would be a shame to fight with just those. {guild} should use a {weapon}.",
    "No weapon in hand. I'll add that to today's list of preventable problems. {guild} should use a {weapon}.",
    "Standing there with nothing to fight with is a choice. Not a good one. {guild} should use a {weapon}.",
    "Are you waiting for a weapon to introduce itself? {guild} should use a {weapon}.",
    "The monsters won't be impressed by your empty hands. Trust me. {guild} should use a {weapon}.",
    "I admire minimalism in furniture, not in combat. {guild} should use a {weapon}.",
    "Before you march off to glory, notice the absence of a weapon. {guild} should use a {weapon}.",
    "I see you came without a weapon. The graveyard is already quite full. {guild} should use a {weapon}.",
    "Nothing drawn? Then consider this the most useful lesson you've had today. {guild} should use a {weapon}.",
    "I've seen braver people. I've also seen better equipped scarecrows. {guild} should use a {weapon}.",
    "Waving hello doesn't count as arming yourself. {guild} should use a {weapon}.",
    "You're missing the part of adventuring that hits things. {guild} should use a {weapon}.",
)

GIFT_LINES = (
    "Here, take one of my spares.",
    "Take a spare from my rack. Try to bring it back.",
    "Here. It's an old spare, and it has earned a rest, but so have I.",
)

REMINDERS = (
    "I already gave you a spare. {guild} should use a {weapon}.",
    "Still the wrong thing in your hands. Wield a {weapon}.",
    "My cupboard of spares is closed to you now. Use a {weapon}.",
    "Don't look at my weapon rack. You had your spare. Use a {weapon}.",
    "I believe we discussed this. {guild} should use a {weapon}.",
    "The spare I gave you isn't a souvenir. Wield a {weapon}.",
    "One free weapon per adventurer. Yours was a {weapon}.",
    "Are you testing my memory? {guild} should use a {weapon}.",
    "I can sigh louder, if that helps. Use a {weapon}.",
    "This again. {guild} should use a {weapon}.",
    "Whatever happened to being a quick learner? Wield a {weapon}.",
    "I'm not handing out another one. {guild} should use a {weapon}.",
    "You know where the right weapon is. Probably. Use a {weapon}.",
    "I'll say it slowly this time. Wield. A. {Weapon}.",
    "Some advice improves with repetition. Apparently mine doesn't. Use a {weapon}.",
    "The last adventurer who ignored me became a cautionary tale. Use a {weapon}.",
    "I taught you this. Briefly, but I did. {guild} should use a {weapon}.",
    "If you keep coming in like this, I'll start charging for advice. Use a {weapon}.",
    "Look down at your hands. Now imagine a {weapon}. Now make it happen.",
    "My patience and my spare weapons ran out at about the same time. Use a {weapon}.",
    "We've established the rules. {guild} should use a {weapon}.",
)


def canonical(name):
    from world import guilds as G

    if not name:
        return None
    text = str(name).strip()
    if text in G.GUILDS:
        return text
    low = text.lower()
    for guild, data in G.GUILDS.items():
        if low == guild.lower() or low in data.get("aliases", []):
            return guild
    return None


def signature_weapon(guild):
    """Weapon family for a guild. Explicit weapon mastery in the guild data wins."""
    from world import guilds as G

    guild = canonical(guild)
    if not guild or guild == "Adventurer":
        return None
    data = G.GUILDS[guild]
    skills = list(data.get("skills") or [])
    for tier in data.get("tree") or []:
        skills.extend(tier.get("grants") or [])
    for skill in skills:
        skill = str(skill).lower()
        if skill.endswith(" mastery"):
            family = skill[:-len(" mastery")]
            if family in WEAPONS:
                return family
    return GUILD_WEAPONS.get(guild)


def main_guild(char):
    guild = canonical(char.db.char_class)
    return None if guild == "Adventurer" else guild


def slot_weapon(char):
    guild = main_guild(char)
    if not guild:
        guild = canonical(char.db.freestanding_guild)
    if not guild:
        return None
    return signature_weapon(guild)


def is_family(item, family):
    """Recognize typed guild weapons and older items by their names."""
    if item is None:
        return False
    db = item.db
    if db.weapon_family:
        return db.weapon_family == family
    category = str(db.category or "").lower()
    if category and category != "weapon":
        return False
    name = str(item.key or "").lower() + " " + str(db.weapon_type or "").lower()
    return bool(re.search(FAMILY_PATTERNS[family], name))


def has_traveler_staff(char):
    if char is None:
        return False
    try:
        return any(o.db.wielded and o.db.traveler_staff for o in char.contents)
    except Exception:
        return False


def counts_as_unarmed(char):
    """Bare hands or fist weapons only."""
    return all(is_family(o, "knuckles") for o in char.contents if getattr(o.db, "wielded", False))


def fits(item, family):
    db = item.db
    if db.weapon_family:
        return db.weapon_family == family or (
            family == "mace" and db.weapon_family == "staff"
        )
    pattern = FAMILY_PATTERNS[family]
    # Mace mastery already gives its full bonus to every blunt weapon prestige.wields_blunt knows.
    if family == "mace":
        pattern += r"|staff"
    name = str(item.key or "").lower()
    if re.search(pattern, name):
        return True
    # A named weapon of another family should not become right through a stray alias.
    if any(re.search(p, name) for other, p in FAMILY_PATTERNS.items() if other != family):
        return False
    extra = [str(db.weapon_type or "").lower()]
    try:
        extra.extend(str(a).lower() for a in item.aliases.all())
    except Exception:
        pass
    return any(re.search(pattern, text) for text in extra)


def wielded_weapons(char):
    result = []
    for obj in char.contents:
        if not obj.db.wielded:
            continue
        category = str(obj.db.category or "").lower()
        if category in ("armor", "armour", "clothing", "jewelry", "ring"):
            continue
        result.append(obj)
    return result


def article(weapon):
    return ("an " if weapon[:1] in "aeiou" else "a ") + weapon


def plural(guild):
    from world import guilds as G

    if guild in PLURALS:
        return PLURALS[guild]
    if G.is_freestanding(guild):
        return "Members of the " + guild
    return guild + "s"


def _player(char):
    if char is None or not char.is_typeclass("typeclasses.characters.Character", exact=False):
        return False
    if char.is_typeclass("typeclasses.monsters.Monster", exact=False):
        return False
    if char.is_typeclass("typeclasses.cityfolk.CityNPC", exact=False):
        return False
    return not (char.db.is_monster or char.db.is_npc or char.db.illium_npc or char.db.is_dog)


def make_spare(char, family, guild):
    damage, length, _, _ = WEAPONS[family]
    obj = create_object("typeclasses.items.GameItem", key="Spare iron " + family if family not in ("staff", "bow")
                        else "Spare ash " + family, location=char)
    attrs = {
        "category": "weapon",
        "slot": "weapon",
        "weight": 0.8,
        "value": 4,
        "material": "ash and leather" if family in ("staff", "bow") else "iron and leather",
        "weapon_type": damage,
        "weapon_family": family,
        "damage_type": damage,
        "length": length,
        "two_handed": False,
        "damage_bonus": 1,
        "stats_text": "Stats: damage bonus 1.",
        "valid_verbs": ["wield"],
        "preferred_verb": "wield",
        "guild_spare": guild,
        "desc": "A plain spare from the guild's weapon rack. It has been cleaned, which is more than most adventurers can say for their gear.",
    }
    if family == "wand":
        obj.key = "Spare ash wand"
        attrs.update(
            weight=0.15,
            material="ash",
            damage_bonus=0,
            stats_text="Stats: damage bonus 0.",
            desc="A light, slender wand for channeling spells. It is a poor choice for striking anyone, but better than arguing.",
        )
    elif family == "knuckles":
        obj.key = "Brass knuckles"
        attrs.update(
            weight=0.5,
            material="brass",
            fist_weapon=True,
            desc="A solid pair of brass knuckles from the guild's weapon rack. Your unarmed training works just as well with these on.",
        )
    elif guild == "Travelers' Guild":
        obj.key = "Traveler's staff"
        attrs.update(
            traveler_staff=True,
            desc="A well-worn walking staff, polished by many hands on long roads. Walking with it, you find your way a little more easily.",
        )
    for key, value in attrs.items():
        setattr(obj.db, key, value)
    for alias in (family, "spare", "spare " + family, "guild " + family, "weapon"):
        obj.aliases.add(alias)
    if family == "knuckles":
        for alias in ("brass knuckles", "knuckle", "spare brass knuckles"):
            obj.aliases.add(alias)
    elif guild == "Travelers' Guild":
        for alias in ("traveler's staff", "traveler staff", "travellers staff", "traveler's walking staff"):
            obj.aliases.add(alias)
    return obj


def dialogue(template, values, family):
    if family == "knuckles":
        template = template.replace("a {weapon}", "{weapon}").replace("Wield. A. {Weapon}.", "Wield. Your. {Weapon}.")
        values = dict(values, weapon="brass knuckles")
    return template.format(**values)


def check(char, master):
    """Guild master comments on the member's weapon and gives one spare per character."""
    from world import guild_menu as GM

    if master is None or not _player(char):
        return None
    guild = canonical(GM.guild_master_guild(master))
    if not guild or not GM.member_of(char, guild):
        return None
    from world import guilds as G

    # A secondary freestanding guild must not spend the spare meant for the main class.
    if G.is_freestanding(guild) and main_guild(char):
        return None
    family = signature_weapon(guild)
    if not family:
        return None
    weapons = wielded_weapons(char)
    if any(fits(obj, family) for obj in weapons):
        return None

    word = "pair of brass knuckles" if family == "knuckles" else family
    values = {"guild": plural(guild), "weapon": word, "Weapon": "brass knuckles" if family == "knuckles" else family.capitalize()}
    name = GM._master_name(master, guild)
    gift = None
    with transaction.atomic():
        if not char.db.guild_spare_weapon:
            gift = make_spare(char, family, guild)
            pool = WRONG_WEAPON if weapons else NO_WEAPON
            line = dialogue(random.choice(pool), values, family) + " " + random.choice(GIFT_LINES)
            char.db.guild_spare_weapon = family
        else:
            if not char.cooldowns.ready(COOLDOWN):
                return None
            line = dialogue(random.choice(REMINDERS), values, family)
        char.cooldowns.add(COOLDOWN, REMINDER_SECONDS)
    char.msg('%s says: "%s"' % (name, line))
    if gift is not None:
        given = gift.key.lower() if family == "knuckles" else "a " + gift.key.lower()
        char.msg("%s gives you %s. Type wield %s to use it." % (name, given, family))
    return line


def on_enter(char):
    from world import guild_menu as GM

    room = getattr(char, "location", None)
    if room is None:
        return None
    for obj in room.contents:
        if obj.destination is not None:
            continue
        if obj.db.guild_master_for and GM.guild_master_guild(obj):
            guild = canonical(obj.db.guild_master_for)
            if guild and _player(char):
                result = check(char, obj)
                if result:
                    return result
    return None


def safe(char, master=None):
    try:
        if master is None:
            return on_enter(char)
        return check(char, master)
    except Exception:
        from evennia.utils import logger

        logger.log_trace()
        return None


def after_join(char, master):
    if char.pk and master is not None and master.pk and char.location == master.location:
        return safe(char, master)
